#!/usr/bin/env python
r"""
thunderstrike_emulate.py -- runs Thunderstrike's caves under unicorn against Python models, before
or after they are applied.  Not a build script; patches nothing.  The caves are taken from
build_thunderstrike.py / build_thunderstrike_tc.py and written into an in-memory copy of the live
module (load delta 0).  HSEPack.dpl's CenterHNtoHX, dHXtoRad and HXtoHP run for real; every other
call a cave makes lands on a `ret N` stub whose effect a code hook supplies.  After every run the
stack pointer and the callee-saved registers are checked.

    python build_scripts/thunderstrike_emulate.py            all tests
    python build_scripts/thunderstrike_emulate.py --trials N  auto-combat trials (default 4000)

Tests
  geometry   HSEPack's ring numbering (HN 1-6 ring 1, 7-18 ring 2, 19-36 ring 3) and dHXtoRad
             against an odd-q cube-distance model.
  scatter    every r in 0..99 lands where the 10/7/4 table says; invalid hexes keep the aim.
  odds       the 19 numbers drawn, their hexes and their sum (100), next to column 0 too.
  splash     the six neighbours: only standing units struck, the damage byte 5 at each call and
             10 after, one synced reseed per struck unit, each CA executed and freed.
  ai         the weight of every hex within 3 against the model (sum 800 half-units).
  auto       the auto-combat ladder against a Python model on the same RandInt stream, on random
             battles (units of both sides, fallen units, walls, the shooter); then the rates.
"""
import importlib.util, os, random, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EFLAGS)
import aowepack_patch as P


def _load(fn, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


GAME = P.GAME
R = {"eax": UC_X86_REG_EAX, "ebx": UC_X86_REG_EBX, "ecx": UC_X86_REG_ECX, "edx": UC_X86_REG_EDX,
     "esi": UC_X86_REG_ESI, "edi": UC_X86_REG_EDI, "ebp": UC_X86_REG_EBP, "esp": UC_X86_REG_ESP}
HEAP, STUBS, STACK = 0x10000000, 0x20000000, 0x30000000


class Emu:
    def __init__(self, modules):
        self.mu = Uc(UC_ARCH_X86, UC_MODE_32)
        for path in modules:
            d = open(path, "rb").read()
            e = struct.unpack_from("<I", d, 0x3C)[0]
            base, size = struct.unpack_from("<I", d, e + 0x34)[0], struct.unpack_from("<I", d, e + 0x50)[0]
            self.mu.mem_map(base, (size + 0xFFF) & ~0xFFF)
            P.IMAGE_BASE = base
            for vsize, vaddr, rsize, raw in P.sections(d)[1]:
                self.mu.mem_write(base + vaddr, d[raw:raw + min(rsize, vsize or rsize)])
        self.mu.mem_map(HEAP, 0x400000)
        self.mu.mem_map(STUBS, 0x10000)
        self.mu.mem_map(STACK, 0x10000)
        self.heap, self.stub_at, self.effects = HEAP, STUBS, {}
        self.mu.hook_add(UC_HOOK_CODE, self._hook, begin=STUBS, end=STUBS + 0xFFFF)

    def _hook(self, mu, addr, size, _u):
        if addr in self.effects:
            self.effects[addr](self)

    def alloc(self, n):
        a = self.heap
        self.heap += (n + 15) & ~15
        return a

    def w32(self, a, v): self.mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
    def r32(self, a): return struct.unpack("<I", self.mu.mem_read(a, 4))[0]
    def w16(self, a, v): self.mu.mem_write(a, struct.pack("<H", v & 0xFFFF))
    def r16(self, a): return struct.unpack("<H", self.mu.mem_read(a, 2))[0]
    def w8(self, a, v): self.mu.mem_write(a, bytes([v & 0xFF]))
    def r8(self, a): return self.mu.mem_read(a, 1)[0]
    def reg(self, n): return self.mu.reg_read(R[n])
    def setreg(self, n, v): self.mu.reg_write(R[n], v & 0xFFFFFFFF)
    def arg(self, k): return self.r32(self.reg("esp") + 4 + 4 * k)          # stack argument k

    def stub(self, effect=None, pops=0):
        """A `ret pops` at a fresh address; `effect(emu)` runs before it."""
        a = self.stub_at
        self.mu.mem_write(a, b"\xC3" if not pops else b"\xC2" + struct.pack("<H", pops))
        self.stub_at += 16
        if effect:
            self.effects[a] = effect
        return a

    def thunk_to(self, thunk, target):
        """Point a `jmp [cell]` thunk's cell at target."""
        b = self.mu.mem_read(thunk, 6)
        assert b[:2] == b"\xFF\x25", "%08X is not a thunk" % thunk
        self.w32(struct.unpack_from("<I", b, 2)[0], target)

    def patch_jmp(self, at, target):
        self.mu.mem_write(at, b"\xE9" + struct.pack("<i", target - (at + 5)))

    def run(self, start, until, regs, stack=()):
        """Run from `start` until `until` with `regs`; `stack` words at [esp], [esp+4], ...  Returns
        the register file; asserts the callee-saved registers and esp the caller expects."""
        sp = STACK + 0x8000
        for k, v in enumerate(stack):
            self.w32(sp + 4 * k, v)
        regs = dict(regs)
        regs.setdefault("esp", sp)
        for n, v in regs.items():
            self.setreg(n, v)
        self.mu.emu_start(start, until, count=20_000_000)
        return {n: self.reg(n) for n in R} | {"eflags": self.mu.reg_read(UC_X86_REG_EFLAGS)}


# ----------------------------------------------------------------- hex model (odd-q, HXtoHP's layout)
def cube(x, y):
    q = x
    r = y - (x - (x & 1)) // 2
    return q, r


def hexdist(a, b):
    (q1, r1), (q2, r2) = cube(*a), cube(*b)
    dq, dr = q1 - q2, r1 - r2
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def tc_emu():
    T = _load("build_thunderstrike_tc.py", "_tstc")
    em = Emu([os.path.join(GAME, "AoWTCPCK.dpl"), os.path.join(GAME, "HSEPack.dpl")])
    for _n, va, blob in T.layout():
        em.mu.mem_write(va, blob)
    trunc = em.alloc(64)
    em.mu.mem_write(trunc, P.asm("""
        sub  esp, 12
        fnstcw word ptr [esp]
        mov  ax, word ptr [esp]
        or   ax, 0xc00
        mov  word ptr [esp + 2], ax
        fldcw word ptr [esp + 2]
        fistp qword ptr [esp + 4]
        fldcw word ptr [esp]
        mov  eax, dword ptr [esp + 4]
        mov  edx, dword ptr [esp + 8]
        add  esp, 12
        ret""", trunc))
    em.w32(0x55630508, trunc)                                  # HSEPack's System.@TRUNC import cell
    em.thunk_to(T.CENTERHN, 0x5560E17C)
    em.thunk_to(T.DHXTORAD, 0x5560DCF4)
    em.thunk_to(T.HXTOHP, 0x5560E3B4)
    return T, em


def geometry(em, T):
    """Ring numbering of CenterHNtoHX and dHXtoRad against the odd-q model."""
    cx, cy = 20, 20
    out = em.alloc(16)
    for hn in range(37):
        em.run(T.CENTERHN, STUBS + 0xFF00, {"eax": cx, "edx": cy, "ecx": hn},
               stack=(STUBS + 0xFF00, out + 4, out))
        x, y = em.r32(out), em.r32(out + 4)
        ring = 0 if hn == 0 else 1 if hn <= 6 else 2 if hn <= 18 else 3
        assert hexdist((cx, cy), (x, y)) == ring, "HN %d -> (%d,%d) ring %d" % (hn, x, y, hexdist((cx, cy), (x, y)))
    for cx, cy in ((20, 20), (21, 20)):
        seen = set()
        for hn in range(37):
            em.run(T.CENTERHN, STUBS + 0xFF00, {"eax": cx, "edx": cy, "ecx": hn},
                   stack=(STUBS + 0xFF00, out + 4, out))
            seen.add((em.r32(out), em.r32(out + 4)))
        assert len(seen) == 37, "HN 0..36 do not give 37 distinct hexes"
    rnd = random.Random(1)
    for _ in range(400):
        a = (rnd.randrange(1, 60), rnd.randrange(1, 50))
        b = (a[0] + rnd.randrange(-6, 7), a[1] + rnd.randrange(-6, 7))
        r = em.run(T.DHXTORAD, STUBS + 0xFF00, {"eax": a[0], "edx": a[1], "ecx": b[0]},
                   stack=(STUBS + 0xFF00, b[1]))
        assert r["eax"] == hexdist(a, b), "dHXtoRad%r%r = %d, model %d" % (a, b, r["eax"], hexdist(a, b))
    print("  geometry: HN rings 0/1-6/7-18/19-36 and dHXtoRad match the odd-q model")


class Battlefield:
    """A level, its fields and the globals the TC caves read."""
    def __init__(self, em, T, W=30, H=24):
        self.em, self.T, self.W, self.H = em, T, W, H
        self.level = em.alloc(0x40)
        em.w32(self.level + T.L_W, W)
        em.w32(self.level + T.L_H, H)
        self.fields = em.alloc(W * H * 0x40)
        self.units = {}
        fvmt = em.alloc(0x100)
        em.w32(fvmt + 0x80, em.stub(self._field_hs))
        for i in range(W * H):
            em.w32(self.fields + 0x40 * i, fvmt)
        cont_obj = em.alloc(0x200)
        cont_cell = em.alloc(8)
        em.w32(cont_cell, cont_obj)
        em.w32(T.VAR_CONTAINER, cont_cell)
        self.combat = em.alloc(0x40)
        em.w32(cont_obj + 0xE4, self.combat)
        em.w32(T.VAR_AIMAP, cont_obj)
        em.thunk_to(T.GETMAPLEVEL, em.stub(lambda e: e.setreg("eax", self.level)))
        em.thunk_to(T.GETFIELD, em.stub(self._getfield))
        self.rand_log, self.rand_next = [], []
        mapcell, mapobj = em.alloc(8), em.alloc(0x40)
        em.w32(mapcell, mapobj)
        em.w32(T.VAR_MAP, mapcell)
        em.thunk_to(T.RANDOM, em.stub(self._random))
        self.seed = em.alloc(8)
        em.w32(T.VAR_SEED, self.seed)

    def field(self, x, y):
        return self.fields + 0x40 * (y * self.W + x)

    def terrain(self, x, y, t):
        self.em.w8(self.field(x, y) + 0x14, t)

    def _getfield(self, e):
        x, y = e.reg("edx"), e.reg("ecx")
        assert e.reg("eax") == self.level and x < self.W and y < self.H, "GetField(%d,%d) off the level" % (x, y)
        e.setreg("eax", self.field(x, y))

    def _field_hs(self, e):
        assert e.reg("edx") == self.T.UNIT_HS
        f = e.reg("eax")
        i = (f - self.fields) // 0x40
        u = self.units.get((i % self.W, i // self.W))
        e.setreg("eax", u["hs"] if u else 0)

    def _random(self, e):
        n = e.reg("edx")
        v = self.rand_next.pop(0) if self.rand_next else 0
        assert 0 <= v < n
        self.rand_log.append(n)
        e.setreg("eax", v)

    def add_unit(self, x, y, standing=True):
        em = self.em
        vmt = em.alloc(0x100)
        obj = em.alloc(0x80)
        em.w32(obj, vmt)
        em.w32(vmt + 0x60, em.stub(lambda e, o=obj: e.setreg("eax", e.r8(o + 0x70))))
        em.w8(obj + 0x70, 1 if standing else 0)
        hs = em.alloc(0x40)
        em.w32(hs + 0x1C, obj)
        em.w32(obj + 0x60, em.alloc(0x40))                        # the unit's TC HS (SetAction)
        self.units[(x, y)] = {"obj": obj, "hs": hs}
        return obj


def scatter(em, T):
    bf = Battlefield(em, T)
    te = em.alloc(0x40)
    em.w32(te + 0x14, T.ID)
    em.w8(te + 0x24, 7)
    frame = STACK + 0x4000

    def strike(aim, shooter, r):
        em.w16(te + 0x1C, shooter[0]); em.w16(te + 0x1E, shooter[1])
        em.w16(te + 0x20, aim[0]); em.w16(te + 0x22, aim[1])
        em.w32(frame - 4, te)
        bf.rand_next = [r]
        bf.rand_log = []
        regs = em.run(T.A["cave_scatter"], T.S_NEXT, {"ebp": frame, "ebx": 0x1111, "esi": 0x2222, "edi": 0x3333})
        assert (regs["ebx"], regs["esi"], regs["edi"], regs["ebp"]) == (0x1111, 0x2222, 0x3333, frame)
        assert regs["esp"] == STACK + 0x8000, "esp moved"
        assert bf.rand_log == [100], "draws %r" % bf.rand_log
        assert regs["eflags"] & 0x40 == 0, "the replayed cmp (kind 7 vs 0x17) left ZF set"
        return em.r16(te + 0x20), em.r16(te + 0x22)

    for aim, shooter, bad in (((12, 10), (2, 2), set()), ((1, 10), (8, 8), None), ((12, 10), (12, 9), None)):
        if bad is None:
            bad = set()
        counts = {}
        for r in range(100):
            h = strike(aim, shooter, r)
            counts[h] = counts.get(h, 0) + 1
        want = {}
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                h = (aim[0] + dx, aim[1] + dy)
                d = hexdist(aim, h)
                if d > 2:
                    continue
                p = (10, 7, 4)[d]
                ok = h[0] > 0 and h != shooter
                want[h if ok else aim] = want.get(h if ok else aim, 0) + p
        assert counts == want, "aim %r shooter %r: %r vs model %r" % (aim, shooter, counts, want)
        print("  scatter: aim %r, shooter %r -> aimed hex %d %%, %d hexes hit (model agrees)"
              % (aim, shooter, counts[aim], len(counts)))
    # Border terrain on a neighbour keeps the aim
    aim = (12, 10)
    for dx, dy in ((0, 1),):
        bf.terrain(aim[0] + dx, aim[1] + dy, 0xF)
    counts = {}
    for r in range(100):
        h = strike(aim, (2, 2), r)
        counts[h] = counts.get(h, 0) + 1
    assert counts[aim] == 17 and (12, 11) not in counts, counts
    bf.terrain(12, 11, 0)
    # another ability is not scattered and draws nothing
    em.w32(te + 0x14, 0x1F)
    bf.rand_next, bf.rand_log = [55], []
    em.w16(te + 0x20, 12); em.w16(te + 0x22, 10); em.w32(frame - 4, te)
    em.run(T.A["cave_scatter"], T.S_NEXT, {"ebp": frame})
    assert bf.rand_log == [] and (em.r16(te + 0x20), em.r16(te + 0x22)) == (12, 10)
    print("  scatter: Border terrain keeps the aim (17 %); Call Flames is untouched, no draw")


def odds(em, T):
    bf = Battlefield(em, T)
    prev, ctrl, tcu = em.alloc(0x40), em.alloc(0x60), em.alloc(0x60)
    em.w32(prev + 0x18, ctrl)
    path = em.alloc(16)
    em.w32(ctrl + 0x34, path)
    em.thunk_to(T.XYZ_COUNT, em.stub(lambda e: e.setreg("eax", 1)))
    tvmt = em.alloc(0x100)
    em.w32(tcu, tvmt)
    em.w32(tcu + 0x34, T.ID)
    shooter = [5, 5]
    em.w32(tvmt + 0x74, em.stub(lambda e: e.setreg("eax", shooter[0])))
    em.w32(tvmt + 0x78, em.stub(lambda e: e.setreg("eax", shooter[1])))
    em.patch_jmp(T.GET_TCU, em.stub(lambda e: e.setreg("eax", tcu)))
    img, ivmt = em.alloc(16), em.alloc(0x100)
    em.w32(img, ivmt)
    signs = []
    em.w32(ivmt + 0x84, em.stub(lambda e: signs.append((e.reg("edx"), e.reg("ecx"))), pops=4))
    em.thunk_to(T.LIB_IMAGE, em.stub(lambda e: e.setreg("eax", img)))
    eng, engcell = em.alloc(0x80), em.alloc(8)
    em.w32(engcell, eng)
    em.w32(eng + 0x68, 0x7777)
    em.w32(T.VAR_ENGINE, engcell)
    em.thunk_to(T.FONT_COLOUR, em.stub())
    vals, texts = [], []
    em.thunk_to(T.INTTOSTR, em.stub(lambda e: vals.append(e.reg("eax"))))
    em.thunk_to(T.FONT_TEXT, em.stub(lambda e: texts.append((e.reg("edx"), e.reg("ecx"))), pops=8))
    frame = STACK + 0x4000
    for aim, sh in (((12, 10), (5, 5)), ((1, 6), (2, 9))):
        shooter[:] = sh
        em.w32(ctrl + 0x24, aim[0]); em.w32(ctrl + 0x28, aim[1])
        em.w32(frame - 4, prev); em.w32(frame - 8, 100); em.w32(frame - 0xC, 50)
        em.w32(frame + 8, 0x5555)
        vals.clear(); texts.clear(); signs.clear()
        regs = em.run(T.A["cave_odds"], T.P_NEXT, {"ebp": frame, "ebx": 0x1111, "esi": 0x2222, "edi": 0x3333})
        assert (regs["ebx"], regs["esi"], regs["edi"]) == (0x1111, 0x2222, 0x3333)
        assert regs["esp"] == STACK + 0x8000 and regs["eflags"] & 0x40 == 0
        assert sum(vals) == 100, "numbers %r sum to %d" % (vals, sum(vals))
        drawn = {}
        for (tx, ty), v in zip(texts, vals):
            hx = (tx - 0x10 + 100 - 8) // 32
            drawn[hx, ty] = v
        n_valid = sum(1 for dx in range(-3, 4) for dy in range(-3, 4)
                      if hexdist(aim, (aim[0] + dx, aim[1] + dy)) <= 2 and aim[0] + dx > 0
                      and (aim[0] + dx, aim[1] + dy) != sh)
        assert len(vals) == len(texts) == len(signs) == n_valid
        print("  odds: aim %r -> %d numbers, aimed hex %d, sum 100" % (aim, len(vals), vals[0]))


def splash(em, T):
    bf = Battlefield(em, T)
    te, fx = em.alloc(0x40), em.alloc(0x40)
    shooter = em.alloc(0x40)
    em.w32(te + 0x10, shooter)
    em.w32(fx + 0x14, T.ID)
    em.w32(fx + 0x30, 0)
    ab = em.alloc(0x40)
    em.w8(ab + T.AB_DAM, 10)
    hsset, hscell, ctl = em.alloc(0x100), em.alloc(8), em.alloc(0x40)
    em.w32(hscell, hsset)
    em.w32(hsset + 0x80, ctl)
    em.w32(T.VAR_HSSET, hscell)
    em.thunk_to(T.GETABILITY, em.stub(lambda e: (e.reg("edx") == T.ID) and e.setreg("eax", ab)))
    log = []

    def create(e):
        assert e.arg(0) == 0 and e.reg("eax") == ab and e.reg("edx") == shooter
        log.append(("ca", e.reg("ecx"), e.r8(ab + T.AB_DAM), e.r32(bf.seed)))
        ca, cvmt = e.alloc(0x40), e.alloc(0x40)
        e.w32(ca, cvmt)
        e.w32(cvmt + 0x2C, e.stub(lambda e2, c=ca: log.append(("free", c))))
        e.w8(ca + 0x10, 3)
        e.w16(ca + 0x11, 4)
        e.w16(ca + 0x13, 0)
        log.append(("new", ca))
        e.setreg("eax", ca)
    em.thunk_to(T.CREATE_RA_CA, em.stub(create, pops=4))
    em.thunk_to(T.EXEC_CA, em.stub(lambda e: log.append(("exec", e.reg("edx"), e.reg("eax")))))
    em.patch_jmp(T.DAMAGE_ICONS, em.stub(lambda e: log.append(("icons",)), pops=4))
    em.patch_jmp(T.SET_ACTION, em.stub(lambda e: log.append(("act",))))
    em.patch_jmp(T.HIT_BLOOD, em.stub(lambda e: log.append(("blood",))))
    land = (12, 10)
    near = []
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            h = (land[0] + dx, land[1] + dy)
            if hexdist(land, h) == 1:
                near.append(h)
    assert len(near) == 6
    standing = {near[0]: True, near[2]: True, near[3]: False, near[5]: True}
    for h, s in standing.items():
        bf.add_unit(*h, standing=s)
    bf.add_unit(*land)
    bf.add_unit(land[0] + 2, land[1])                         # two away: not splashed
    frame = STACK + 0x4000
    em.w32(frame - 4, te); em.w32(frame - 0x20, fx)
    em.w32(frame - 0x28, land[0]); em.w32(frame - 0x2C, land[1])
    bf.rand_next = [0x123456, 0x234567, 0x345678]
    bf.rand_log = []
    regs = em.run(T.A["cave_splash"], T.L_NEXT, {"ebp": frame, "ebx": 0x1111, "esi": 0x2222, "edi": 0x3333})
    assert (regs["ebx"], regs["esi"], regs["edi"]) == (0x1111, 0x2222, 0x3333)
    assert regs["esp"] == STACK + 0x8000 and regs["eflags"] & 0x40, "ZF must be set: [fx+0x30] == 0"
    struck = [x[1] for x in log if x[0] == "ca"]
    want = [bf.units[h]["obj"] for h in near if standing.get(h)]
    assert sorted(struck) == sorted(want), "struck %r, want %r" % (struck, want)
    assert all(x[2] == 5 for x in log if x[0] == "ca"), "damage byte at the call: %r" % log
    assert em.r8(ab + T.AB_DAM) == 10, "damage byte not restored"
    assert bf.rand_log == [0xFFFFFF] * len(want)
    seeds = [x[3] for x in log if x[0] == "ca"]
    assert seeds == [0x123456, 0x234567, 0x345678][:len(want)], "each CA follows its own reseed"
    news = [x[1] for x in log if x[0] == "new"]
    assert [x[1] for x in log if x[0] == "exec"] == news == [x[1] for x in log if x[0] == "free"]
    assert all(x[2] == bf.combat for x in log if x[0] == "exec")
    # other abilities: untouched
    log.clear(); em.w32(fx + 0x14, 0x1F); bf.rand_log = []
    em.run(T.A["cave_splash"], T.L_NEXT, {"ebp": frame})
    assert not log and not bf.rand_log
    print("  splash: %d standing neighbours struck at DAM 5 (byte restored to 10), one reseed each, "
          "fallen, centre and ring-2 units untouched" % len(want))


def ai(em, T):
    bf = Battlefield(em, T)
    vals = {}
    calls = []

    def evalhex(e):
        out, y, x = e.arg(4), e.arg(5), e.arg(6)
        assert e.reg("ecx") == T.ID and e.reg("edx") == 0 and e.arg(3) == 0 and e.arg(2) == 1
        calls.append((x, y))
        e.w32(out, e.r32(out) + vals.get((x, y), 0))
    em.patch_jmp(T.EVALHEX, em.stub(evalhex, pops=0x20))
    frame = STACK + 0x4000
    aim = (12, 10)
    em.w32(frame - 8, aim[0]); em.w32(frame - 0xC, aim[1])
    em.w32(frame - 0x5C, T.ID); em.w32(frame - 0x60, 0)
    em.w32(frame - 0x58, 77); em.w32(frame - 0x64, 0)

    def weight(u):
        def p(h):
            d = hexdist(aim, h)
            return (10, 7, 4)[d] if d <= 2 else 0
        nb = [(u[0] + dx, u[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if hexdist(u, (u[0] + dx, u[1] + dy)) == 1]
        assert len(nb) == 6
        return 2 * p(u) + sum(p(h) for h in nb)
    hexes = [(aim[0] + dx, aim[1] + dy) for dx in range(-3, 4) for dy in range(-4, 5)
             if hexdist(aim, (aim[0] + dx, aim[1] + dy)) <= 3]
    assert len(hexes) == 37
    total = 0
    for u in hexes:
        vals.clear(); calls.clear()
        vals[u] = 1000
        em.w32(frame - 0x64, 0)
        regs = em.run(T.A["cave_ai"], T.I_DONE, {"ebp": frame, "ebx": 0x1111, "esi": 0x2222, "edi": 0x3333})
        assert (regs["ebx"], regs["esi"], regs["edi"]) == (0x1111, 0x2222, 0x3333) and regs["esp"] == STACK + 0x8000
        w = weight(u)
        assert em.r32(frame - 0x64) == (w * 1000) // 200, "hex %r: %d, model %d" % (u, em.r32(frame - 0x64), w * 5)
        assert em.r32(frame - 0x58) == 0
        total += w
    assert total == 800, total
    assert len(set(calls)) == len(calls) == sum(1 for u in hexes if weight(u))
    # near the edge: hexes off the level are skipped, no off-level GetField
    em.w32(frame - 8, 1); em.w32(frame - 0xC, 1)
    em.run(T.A["cave_ai"], T.I_DONE, {"ebp": frame})
    print("  ai: weights of the 37 hexes match the model (aim 62, ring 1 50, ring 2 30/23, ring 3 8/4; "
          "sum 800); off-level hexes skipped")


# ------------------------------------------------------------------------------- auto-combat (EPACK)
def auto(trials):
    E = _load("build_thunderstrike.py", "_tse")
    em = Emu([os.path.join(GAME, "AoWEPACK.dpl")])
    for _n, va, blob in E.layout():
        em.mu.mem_write(va, blob)
    uvmt, wvmt = em.alloc(0x100), em.alloc(0x100)
    em.w32(E.TCU_CELL, uvmt)
    for v in (uvmt, wvmt):
        em.w32(v + 0x60, em.stub(lambda e: e.setreg("eax", e.r8(e.reg("eax") + 0x70))))
    st = {"objs": [], "rng": None, "draws": 0, "log": []}
    cdata = em.alloc(0x40)
    em.patch_jmp(E.CD_COUNT, em.stub(lambda e: e.setreg("eax", len(st["objs"]))))
    em.patch_jmp(E.CD_GET, em.stub(lambda e: e.setreg("eax", st["objs"][e.reg("edx")])))
    em.thunk_to(E.ISCLASS, em.stub(lambda e: e.setreg("eax", 1 if e.r32(e.reg("eax")) == e.reg("edx") else 0)))

    def randint(e):
        n = e.reg("eax")
        assert n > 0
        st["draws"] += 1
        e.setreg("eax", st["rng"].randrange(n))
    em.thunk_to(E.RANDINT, em.stub(randint))
    em.patch_jmp(E.WALLSIT, em.stub(lambda e: e.setreg("eax", 2 if e.r8(e.reg("ecx") + 0x71) else 0)))
    ab = em.alloc(0x40)
    em.w32(ab + 0xC, E.ABIL_ID)
    em.w8(ab + E.AB_DAM, 10)
    combat = em.alloc(0x40)
    em.w32(combat + 0xC, cdata)
    shooter = em.alloc(0x80)
    em.w32(shooter, uvmt)
    em.w32(shooter + 8, combat)
    em.w8(shooter + 0x70, 1)

    cavmt = em.alloc(0x40)
    em.w32(cavmt + 0x2C, em.stub())
    ca = em.alloc(0x20)
    em.w32(ca, cavmt)

    def create(e):
        assert e.reg("eax") == ab and e.reg("edx") == shooter
        tgt = e.reg("ecx")
        st["log"].append((tgt, e.r8(ab + E.AB_DAM), e.arg(0)))
        e.setreg("eax", ca)
        # the strike may kill: a third of struck units fall
        if st["kill"].random() < 0.33:
            e.w8(tgt + 0x70, 0)
    em.patch_jmp(E.CREATE_RA_CA, em.stub(create, pops=4))
    def execca(e):
        assert e.reg("eax") == combat, "ExecuteCombatAction on the wrong combat"
    em.patch_jmp(E.EXEC_CA, em.stub(execca))

    def model(objs, target, rng, kill):
        """The owner's rule, as build_thunderstrike.py's docstring states it."""
        alive = {o["id"]: o["standing"] for o in objs}
        struck, checked, out = [], [], []
        full = False

        def elig(o, mode):
            return (o["unit"] and o["id"] != "shooter" and alive[o["id"]] and o["id"] not in struck
                    and (mode == 0 or o["id"] not in checked))

        def strike(o, half):
            out.append((o["id"], 5 if half else 10, 2 if o["walled"] else 0))
            if kill.random() < 0.33:
                alive[o["id"]] = False
            struck.append(o["id"])

        def pick(mode):
            c = [o for o in objs if elig(o, mode)]
            if not c:
                return None
            return c[rng.randrange(len(c))]
        for g, ch in enumerate(E.CHANCES):
            if not full:
                o = target if g == 0 else pick(1)
                if o is not None:
                    checked.append(o["id"])
                    if rng.randrange(100) < ch:
                        full = True
                        strike(o, False)
            for _h in range(E.HALVES):
                if not [o for o in objs if elig(o, 0)]:
                    continue
                if rng.randrange(100) < ch:
                    o = pick(0)
                    if o is not None:
                        strike(o, True)
        return out

    rates = {"full_target": 0, "full_other": 0, "dud": 0, "halves": 0, "self": 0}
    master = random.Random(7)
    mark = em.heap
    for t in range(trials):
        em.heap = mark
        n = master.randrange(1, 14)
        objs = []
        for i in range(n):
            objs.append({"id": i, "unit": master.random() > 0.1, "standing": master.random() > 0.15,
                         "walled": master.random() < 0.2})
        target = next((o for o in objs if o["unit"]), None)
        if target is None:
            continue
        ran = rates.setdefault("ran", 0) + 1
        rates["ran"] = ran
        target["standing"] = True
        objs.insert(master.randrange(len(objs) + 1), {"id": "shooter", "unit": True, "standing": True, "walled": False})
        mem = {}
        st["objs"] = []
        for o in objs:
            if o["id"] == "shooter":
                st["objs"].append(shooter)
                mem[shooter] = "shooter"
                continue
            a = em.alloc(0x80)
            em.w32(a, uvmt if o["unit"] else wvmt)
            em.w8(a + 0x70, 1 if o["standing"] else 0)
            em.w8(a + 0x71, 1 if o["walled"] else 0)
            st["objs"].append(a)
            mem[a] = o["id"]
        tgt_addr = next(a for a, i in mem.items() if i == target["id"])
        seed = master.randrange(1 << 30)
        st["rng"], st["kill"], st["log"], st["draws"] = random.Random(seed), random.Random(seed ^ 0x5A5A), [], 0
        sp = STACK + 0x8000
        regs = em.run(E.PINNED["cave_auto"], E.U_NEXT,
                      {"ebx": shooter, "ebp": tgt_addr, "edi": 0, "esi": 0x2222, "esp": sp},
                      stack=(0x99, ab, 0))
        assert regs["esp"] == sp + 4, "esp %08X, want %08X" % (regs["esp"], sp + 4)
        assert (regs["ebx"], regs["ebp"], regs["edi"]) == (shooter, tgt_addr, 0)
        got = [(mem[a], dam, cover) for a, dam, cover in st["log"]]
        want = model(objs, target, random.Random(seed), random.Random(seed ^ 0x5A5A))
        assert got == want, "trial %d:\n  cave  %r\n  model %r" % (t, got, want)
        assert em.r8(ab + E.AB_DAM) == 10
        fulls = [g for g in got if g[1] == 10]
        if not got:
            rates["dud"] += 1
        if fulls:
            rates["full_target" if fulls[0][0] == target["id"] else "full_other"] += 1
        rates["halves"] += sum(1 for g in got if g[1] == 5)
    # a non-Thunderstrike ability takes the vanilla path untouched
    em.w32(ab + 0xC, 0x1F)
    regs = em.run(E.PINNED["cave_auto"], E.U_CALL, {"ebx": shooter, "ebp": 0x4444, "edi": 0},
                  stack=(0x99, ab, 0))
    assert (regs["eax"], regs["ecx"], regs["edx"]) == (ab, 0x4444, shooter)
    print("  auto: %d random battles, cave == model on every strike (unit, DAM 10/5, cover); "
          "full strike on the target %.1f %%, on another unit %.1f %%, duds %.1f %%, %.2f half strikes "
          "per attack; other abilities fall through to the vanilla call"
          % (rates["ran"], 100.0 * rates["full_target"] / rates["ran"], 100.0 * rates["full_other"] / rates["ran"],
             100.0 * rates["dud"] / rates["ran"], rates["halves"] / rates["ran"]))


def main():
    trials = int(sys.argv[sys.argv.index("--trials") + 1]) if "--trials" in sys.argv else 4000
    T, em = tc_emu()
    geometry(em, T)
    scatter(em, T)
    T, em = tc_emu()
    odds(em, T)
    T, em = tc_emu()
    splash(em, T)
    T, em = tc_emu()
    ai(em, T)
    auto(trials)
    print("all emulation tests passed")


if __name__ == "__main__":
    main()
