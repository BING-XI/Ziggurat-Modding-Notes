#!/usr/bin/env python
r"""
ai_diplomacy_emulate.py -- runs build_ai_diplomacy.py's caves under unicorn against a Python model of
the rules, before or after they are applied.  Not a build script; patches nothing.  The live
AoWEPACK.dpl is mapped at its preferred base with the caves and hooks written in; every function a
cave calls is replaced by a `ret`/`ret 4` whose effect a code hook supplies, and System.@RandInt is
Delphi's own generator over a RandSeed cell in the emulator's heap.

    python3 -B build_scripts/ai_diplomacy_emulate.py              all tests
    python3 -B build_scripts/ai_diplomacy_emulate.py --trials N   random worlds per test (default 20000)

Tests
  decide   random worlds (3..9 players, humans and AIs, live/dead/unplaced, states, relations, treasuries,
           days, salts): vanilla ExecuteDiplomacy is called once with (self, idx); what is sent (type,
           target, Y, gold, mana) equals the model's, on the same RandInt stream; RandSeed is restored;
           ESP and EBX/ESI/EDI/EBP survive.
  defer    the AI busy after vanilla's step: nothing sent, index byte -1, key (target+1, day) in the
           padding; the revisit skips vanilla, sends the model's action and clears the key; a key from
           another day or another target is ignored.
  gift     H2 on every action type: types 1/2 get the model's sweetener, others are untouched; the
           replayed instructions leave EDX = EBP-0x30, EAX = the action, ECX = its VMT; every other
           register and RandSeed survive.
  rates    measured frequencies against the rules (tribute at peace rel/10 %, allied rel/5 %, windfall,
           suggestion 5 %/10 %, sweetener rel/2 %).
"""
import argparse, os, random, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP)
import aowepack_patch as P
import build_ai_diplomacy as B

EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                                          UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                                          UC_X86_REG_EBP, UC_X86_REG_ESP)
HEAP, STUBS, STACK = 0x10000000, 0x20000000, 0x30000000
STOP = STUBS + 0xF00
U32 = 0xFFFFFFFF


def randint(seed, n):
    seed = (seed * 0x08088405 + 1) & U32
    return seed, (seed * n) >> 32


class World:
    """A random game: players 0..n-1 (0 = independents), states, race relations, treasuries."""
    def __init__(self, rng):
        self.n = rng.randint(3, 9)
        self.ai = rng.randint(1, self.n - 1)
        self.idx = rng.choice([i for i in range(1, self.n) if i != self.ai])
        self.players = {}
        for i in range(self.n):
            if i and rng.random() < 0.05:
                continue                                  # GetPlayers -> nil
            typ = 4 if i == 0 else (0 if rng.random() < 0.5 else rng.randint(1, 3))
            if i == self.idx and rng.random() < 0.85:
                typ = 0
            status = 1 if rng.random() < 0.9 else rng.choice([0, 2])
            gold = rng.choice([rng.randint(0, 600), rng.randint(-50, 20), 1, 0])
            mana = rng.choice([rng.randint(0, 600), rng.randint(-50, 20), 1, 0])
            self.players[i] = dict(type=typ, status=status, race=rng.randint(0, 11), gold=gold, mana=mana)
        self.players.setdefault(self.ai, dict(type=1, status=1, race=3, gold=300, mana=300))
        if rng.random() < 0.02:
            self.players[self.ai]["race"] = 0xFF
        self.state = {}
        for a in range(self.n):
            for b in range(a, self.n):
                s = rng.choice([0, 0, 0, 1, 2, 2, 3])
                self.state[(a, b)] = self.state[(b, a)] = s
        self.rel = {(r, p): rng.choice([rng.randint(0, 100), rng.choice([29, 30, 49, 50, 69, 70, 89, 90, 100, 0])])
                    for r in range(12) for p in range(self.n)}
        self.day = rng.randint(1, 400)
        self.salt = rng.getrandbits(32)
        self.seed = rng.getrandbits(32)


def model_decide(w):
    """-> (type, Y, gold, mana) or None, and the number of draws."""
    T = w.players.get(w.idx)
    if T is None or T["type"] != 0 or T["status"] != 1:
        return None
    st = w.state[(w.ai, w.idx)]
    if st in (1, 3):
        return None
    AI = w.players[w.ai]
    if AI["race"] == 0xFF:
        return None
    race = AI["race"]
    rel = w.rel[(race, w.idx)]
    seed = (w.salt + w.day * 0x9E37 + w.ai * 0x101 + w.idx * 0x1F + B.SALT_DECIDE) & U32

    def rnd(n):
        nonlocal seed
        seed, r = randint(seed, n)
        return r

    def cap(g, m):
        gc = max(0, AI["gold"] >> 1)
        mc = max(0, AI["mana"] >> 1)
        return min(g, gc), min(m, mc)

    def amounts(mode, lo, span):
        g = rnd(span) + lo if mode != 1 else 0
        m = rnd(span) + lo if mode != 0 else 0
        return g, m

    if rel >= 70:
        got = None
        if st == 2 and rel >= 90 and rnd(100) < 5:
            got = amounts(rnd(3), 100, 151)
        if got is None and rnd(1000) < (2 * rel if st == 2 else rel):
            if st == 2:
                lo, span = (50, 51) if rel >= 90 else (25, 51)
                got = amounts(rnd(3), lo, span)
            else:
                lo, span = (10, 41) if rel >= 90 else (5, 21)
                got = amounts(rnd(2), lo, span)
        if got is not None:
            g, m = cap(*got)
            if g or m:
                return (5, -1, g, m)
    for y in range(1, w.n):
        if y in (w.ai, w.idx):
            continue
        Y = w.players.get(y)
        if Y is None or Y["status"] != 1:
            continue
        ry = w.rel[(race, y)]
        if ry >= 50:
            continue
        if w.state[(w.ai, y)] == 2:
            continue
        sy = w.state[(w.idx, y)]
        if sy in (1, 3):
            continue
        typ = 8 if sy == 2 else 9
        if rnd(100) >= (10 if ry <= 29 else 5):
            continue
        amt = max(0, rel - ry)
        if ry <= 29:
            amt = (amt * 3) >> 1
        mode = rnd(3)
        g, m = (amt, 0) if mode == 0 else (0, amt) if mode == 1 else (amt - (amt >> 1), amt >> 1)
        g, m = cap(g, m)
        return (typ, y, g, m)
    return None


def model_gift(w, typ, to):
    """-> (gold, mana) written into the action, or None when the action is left alone."""
    if typ not in (1, 2):
        return None
    AI = w.players[w.ai]
    if AI["race"] == 0xFF:
        return None
    rel = w.rel[(AI["race"], to)]
    seed = (w.salt + w.day * 0x9E37 + w.ai * 0x101 + to * 0x1F + B.SALT_GIFT) & U32

    def rnd(n):
        nonlocal seed
        seed, r = randint(seed, n)
        return r
    if rnd(200) >= rel:
        return None
    mode = rnd(3)
    g = rnd(50) + 1 if mode != 1 else 0
    m = rnd(50) + 1 if mode != 0 else 0
    return min(g, max(0, AI["gold"] >> 1)), min(m, max(0, AI["mana"] >> 1))


class Emu:
    def __init__(self):
        d = bytearray(open(P.TARGET, "rb").read())
        for _n, va, blob in B.CAVES:
            o = P.va2off(d, va)
            d[o:o + len(blob)] = blob
        for va, _van, new in B.HOOKS:
            o = P.va2off(d, va)
            d[o:o + len(new)] = new
        self.mu = mu = Uc(UC_ARCH_X86, UC_MODE_32)
        e = struct.unpack_from("<I", d, 0x3C)[0]
        size = struct.unpack_from("<I", d, e + 0x50)[0]
        mu.mem_map(P.IMAGE_BASE, (size + 0xFFF) & ~0xFFF)
        for vsize, vaddr, rsize, raw in P.sections(d)[1]:
            mu.mem_write(P.IMAGE_BASE + vaddr, bytes(d[raw:raw + min(rsize, vsize or rsize)]))
        mu.mem_map(HEAP, 0x100000)
        mu.mem_map(STUBS, 0x1000)
        mu.mem_map(STACK, 0x10000)
        mu.mem_write(STUBS, b"\xC3" * 0x1000)
        self.stub = {}
        for va, n in ((B.EXECDIP, 0), (B.GETPLAYER, 0), (B.RELSTATE, 0), (B.GETRACE, 0), (B.GETPRV, 0),
                      (B.CREATEDA, 4), (B.BUSY, 0), (B.RANDOM, 0), (B.LSTRCLR, 0)):
            mu.mem_write(va, b"\xC3" if n == 0 else b"\xC2" + struct.pack("<H", n))
        self.SEEDVAR = HEAP + 0x10
        mu.mem_write(B.SEEDCELL, struct.pack("<I", self.SEEDVAR))
        self.MAP, self.PLIST, self.RLIST = HEAP + 0x1000, HEAP + 0x2000, HEAP + 0x2100
        self.PL_VMT, self.DA_VMT = HEAP + 0x2200, HEAP + 0x2400
        self.COUNT, self.SEND, self.RELEASE = STUBS + 0x10, STUBS + 0x20, STUBS + 0x30
        mu.mem_write(B.GAMECELL, struct.pack("<I", self.MAP))
        self.SELF, self.CTL = HEAP + 0x3000, HEAP + 0x3100
        self.PLAYER0, self.RACE0, self.DA = HEAP + 0x4000, HEAP + 0x8000, HEAP + 0x9000
        mu.hook_add(UC_HOOK_CODE, self._hook, begin=P.IMAGE_BASE, end=STUBS + 0x1000)

    def r(self, reg):
        return self.mu.reg_read(reg)

    def u32(self, va):
        return struct.unpack("<I", self.mu.mem_read(va, 4))[0]

    def player(self, i):
        return self.PLAYER0 + i * 0x100

    def load(self, w, busy=False, aipa_dword=None):
        mu = self.mu
        self.w, self.busy = w, busy
        self.log = []
        mu.mem_write(HEAP, b"\0" * 0x10000)
        mu.mem_write(self.PLIST, struct.pack("<I", self.PL_VMT))
        mu.mem_write(self.PL_VMT + 0x54, struct.pack("<I", self.COUNT))
        mu.mem_write(self.DA_VMT + 0x60, struct.pack("<I", self.SEND))
        mu.mem_write(self.DA_VMT + 0x2C, struct.pack("<I", self.RELEASE))
        mu.mem_write(self.SEEDVAR, struct.pack("<I", w.seed))
        mu.mem_write(self.MAP + 0x22C, struct.pack("<I", w.salt))
        mu.mem_write(self.MAP + 0x174, struct.pack("<I", w.day))
        mu.mem_write(self.MAP + 0x140, struct.pack("<I", self.PLIST))
        mu.mem_write(self.MAP + 0x144, struct.pack("<I", self.RLIST))
        for i, p in w.players.items():
            a = self.player(i)
            mu.mem_write(a + 0x45, bytes([p["status"]]))
            mu.mem_write(a + 0xA5, bytes([p["race"], i, p["type"]]))
            mu.mem_write(a + 0xC4, struct.pack("<i", p["gold"]))
            mu.mem_write(a + 0x54, struct.pack("<I", a + 0xC8))
            mu.mem_write(a + 0xC8 + 0x24, struct.pack("<i", p["mana"]))
        mu.mem_write(self.SELF + 0xC, struct.pack("<I", self.CTL))
        mu.mem_write(self.CTL + 8, struct.pack("<I", self.player(w.ai)))
        dw = aipa_dword if aipa_dword is not None else w.idx
        mu.mem_write(self.SELF + 0x14, struct.pack("<I", dw))

    def _hook(self, mu, addr, size, _ud):
        w = self.w
        if addr == B.EXECDIP:
            self.log.append(("exec", self.r(EAX), self.r(EDX) & 0xFF))
        elif addr == B.GETPLAYER:
            assert self.r(EAX) == self.PLIST
            i = self.r(EDX)
            mu.reg_write(EAX, self.player(i) if i in w.players else 0)
        elif addr == B.RELSTATE:
            assert self.r(EAX) == self.PLIST
            a, b = self.r(EDX) & 0xFF, self.r(ECX) & 0xFF
            mu.reg_write(EAX, (self.r(EAX) & ~0xFF) | w.state[(a, b)])
        elif addr == B.GETRACE:
            assert self.r(EAX) == self.RLIST
            i = self.r(EDX)
            assert i < 12, "GetRace(%d)" % i
            mu.reg_write(EAX, self.RACE0 + i * 0x10)
        elif addr == B.GETPRV:
            race = (self.r(EAX) - self.RACE0) // 0x10
            mu.reg_write(EAX, w.rel[(race, self.r(EDX) & 0xFF)])
        elif addr == B.BUSY:
            assert self.r(EAX) == self.player(w.ai)
            mu.reg_write(EAX, int(self.busy))
        elif addr == B.RANDOM:
            seed, res = randint(self.u32(self.SEEDVAR), self.r(EAX))
            mu.mem_write(self.SEEDVAR, struct.pack("<I", seed))
            mu.reg_write(EAX, res)
        elif addr == B.CREATEDA:
            esp = self.r(ESP)
            y = struct.unpack("<i", mu.mem_read(esp + 4, 4))[0]
            assert self.r(EAX) == self.player(w.ai)
            mu.mem_write(self.DA, struct.pack("<I", self.DA_VMT) + b"\0" * 0x3C)
            mu.reg_write(EAX, self.DA)
            self.log.append(("create", self.r(EDX) & 0xFF, self.r(ECX) & 0xFF, y))
        elif addr == self.COUNT:
            assert self.r(EAX) == self.PLIST
            mu.reg_write(EAX, w.n)
        elif addr == self.SEND:
            assert self.r(EAX) == self.DA
            assert self.u32(self.r(EDX)) == 0, "error string not cleared before Send"
            self.log.append(("send", self.u32(self.DA + 0x18), self.u32(self.DA + 0x1C)))
            mu.reg_write(EAX, 1)
        elif addr == self.RELEASE:
            self.log.append(("release",))
        elif addr == B.LSTRCLR:
            pass

    def call_ed(self):
        mu = self.mu
        esp = STACK + 0x8000
        mu.mem_write(esp, struct.pack("<I", STOP))
        regs = {EBX: 0x11111111, ESI: 0x22222222, EDI: 0x33333333, EBP: 0x44444444}
        for k, v in regs.items():
            mu.reg_write(k, v)
        mu.reg_write(ESP, esp)
        mu.reg_write(EAX, self.SELF)
        mu.reg_write(EDX, 0xABCDEF00 | self.w.idx)
        mu.emu_start(B.CAVE_ED, STOP, count=200000)
        assert mu.reg_read(ESP) == esp + 4, "ESP"
        for k, v in regs.items():
            assert mu.reg_read(k) == v, "callee-saved register clobbered"

    def call_gift(self, typ, to):
        mu = self.mu
        ebp = STACK + 0x9000
        esp = ebp - 0x60
        mu.mem_write(self.DA, struct.pack("<I", self.DA_VMT) + b"\0" * 0x3C)
        mu.mem_write(self.DA + 0x10, bytes([self.w.ai, to & 0xFF, 0xFF, typ]))
        mu.mem_write(ebp - 0x2C, struct.pack("<I", self.DA))
        regs = {EBX: 0x11111111, ESI: 0x22222222, EDI: self.SELF, EBP: ebp, ESP: esp,
                EAX: 0x55555555, ECX: 0x66666666, EDX: 0x77777777}
        for k, v in regs.items():
            mu.reg_write(k, v)
        mu.emu_start(B.CAVE_GIFT, B.H2_BACK, count=20000)
        for k in (EBX, ESI, EDI, EBP, ESP):
            assert mu.reg_read(k) == regs[k], "register clobbered"
        assert mu.reg_read(EDX) == ebp - 0x30 and mu.reg_read(EAX) == self.DA
        assert mu.reg_read(ECX) == self.DA_VMT
        return self.u32(self.DA + 0x18), self.u32(self.DA + 0x1C)


def check_send(emu, w, want, exec_expected=True):
    log = emu.log
    execs = [e for e in log if e[0] == "exec"]
    if exec_expected:
        assert execs == [("exec", emu.SELF, w.idx)], execs
    else:
        assert not execs, execs
    creates = [e for e in log if e[0] == "create"]
    sends = [e for e in log if e[0] == "send"]
    if want is None:
        assert not creates and not sends, log
    else:
        typ, y, g, m = want
        assert creates == [("create", typ, w.idx, y)], (creates, want)
        assert sends == [("send", g & U32, m & U32)], (sends, want)
        assert ("release",) in log
    assert emu.u32(emu.SEEDVAR) == w.seed, "RandSeed not restored"


def t_decide(emu, trials, rng):
    kinds = {}
    for _ in range(trials):
        w = World(rng)
        emu.load(w)
        emu.call_ed()
        want = model_decide(w)
        check_send(emu, w, want)
        assert emu.u32(emu.SELF + 0x14) == w.idx, "padding touched without a deferral"
        k = "none" if want is None else {5: "tribute", 8: "break alliance with Y", 9: "war on Y"}[want[0]]
        kinds[k] = kinds.get(k, 0) + 1
    print("  decide: %d worlds, all match -- %s" % (trials, kinds))


def t_defer(emu, trials, rng):
    n = 0
    while n < trials:
        w = World(rng)
        want = model_decide(w)
        if want is None:
            continue
        n += 1
        emu.load(w, busy=True)
        emu.call_ed()
        check_send(emu, w, None)
        dw = emu.u32(emu.SELF + 0x14)
        key = ((w.day & 0xFFFF) << 16) | ((w.idx + 1) << 8)
        assert dw == key | ((w.idx - 1) & 0xFF), hex(dw)
        # revisit: Process re-increments the index byte, the key matches -> extras only
        emu.load(w, busy=False, aipa_dword=key | w.idx)
        emu.call_ed()
        check_send(emu, w, want, exec_expected=False)
        assert emu.u32(emu.SELF + 0x14) == w.idx, "key not cleared"
        # a stale key from another day, or for another target, is ignored
        for stale in (((w.day + 1) & 0xFFFF) << 16 | ((w.idx + 1) << 8), (w.day << 16) | ((w.idx + 2) << 8)):
            emu.load(w, busy=False, aipa_dword=stale | w.idx)
            emu.call_ed()
            check_send(emu, w, want)
            assert emu.u32(emu.SELF + 0x14) == stale | w.idx
    print("  defer: %d deferrals, revisits and stale keys, all match" % trials)


def t_gift(emu, trials, rng):
    given = 0
    for _ in range(trials):
        w = World(rng)
        typ = rng.randint(0, 9)
        to = rng.randint(1, w.n - 1)
        emu.load(w)
        g, m = emu.call_gift(typ, to)
        want = model_gift(w, typ, to)
        assert (g, m) == ((0, 0) if want is None else (want[0] & U32, want[1] & U32)), (typ, g, m, want)
        assert emu.u32(emu.SEEDVAR) == w.seed, "RandSeed not restored"
        given += want is not None
    print("  gift: %d actions, all match (%d sweetened)" % (trials, given))


def t_rates(emu, trials, rng):
    def world(rel, st, others=()):
        w = World(rng)
        w.n = 3 + len(others)
        w.ai, w.idx = 1, 2
        w.players = {i: dict(type=0 if i == 2 else 1, status=1, race=3, gold=10000, mana=10000)
                     for i in range(w.n)}
        w.players[0]["type"] = 4
        w.state = {(a, b): 0 for a in range(w.n) for b in range(w.n)}
        w.state[(1, 2)] = w.state[(2, 1)] = st
        w.rel = {(r, p): 50 for r in range(12) for p in range(w.n)}
        w.rel[(3, 2)] = rel
        for k, ry in enumerate(others):
            w.rel[(3, 3 + k)] = ry
        return w

    def rate(mk, pred):
        hit = 0
        for _ in range(trials):
            w = mk()
            emu.load(w)
            emu.call_ed()
            c = [e for e in emu.log if e[0] == "create"]
            hit += bool(c) and pred(c[0], [e for e in emu.log if e[0] == "send"][0])
        return 100.0 * hit / trials

    rows = [("tribute, peace, rel 80 (8 %)", lambda: world(80, 0), lambda c, s: c[1] == 5),
            ("tribute, allied, rel 80 (16 %)", lambda: world(80, 2), lambda c, s: c[1] == 5),
            ("windfall, allied, rel 95 (~5 %)", lambda: world(95, 2), lambda c, s: c[1] == 5 and max(s[1], s[2]) > 100),
            ("war on a Wary Y (5 %)", lambda: world(60, 0, (40,)), lambda c, s: c[1] == 9),
            ("war on a Hateful Y (10 %)", lambda: world(60, 0, (20,)), lambda c, s: c[1] == 9)]
    for name, mk, pred in rows:
        print("  rates: %-34s %5.2f %%" % (name, rate(mk, pred)))
    hit = 0
    for _ in range(trials):
        w = world(80, 0)
        emu.load(w)
        g, m = emu.call_gift(1, 2)
        hit += bool(g or m)
    print("  rates: %-34s %5.2f %%" % ("sweetener, rel 80 (40 %)", 100.0 * hit / trials))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=20261121)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    emu = Emu()
    t_decide(emu, a.trials, rng)
    t_defer(emu, max(1, a.trials // 10), rng)
    t_gift(emu, a.trials, rng)
    t_rates(emu, a.trials, rng)
    print("all tests pass")


if __name__ == "__main__":
    main()
