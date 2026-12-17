#!/usr/bin/env python
r"""
independent_herocast_emulate.py -- runs the caves of build_independent_herocast.py (cave_fc) and
build_independent_herocast_tc.py (known_a / known_b) under unicorn.  Not a build script; patches
nothing.  The caves are taken from the two scripts and written at their own VAs (load delta 0, so a
call/pop anchor sees the preferred base).  Every engine call a cave makes lands on a `ret` / `ret 4`
stub whose result a code hook supplies; the cave's exits (the tail-jumps and the host's try-finally
exit) stop the run.  After each run: the stack pointer, EBX/ESI/EDI/EBP where they must hold, and
the arguments of every call.

    python build_scripts/independent_herocast_emulate.py

Cases
  fc   owner 1 hero; owner 0 unit; owner 0 hero over a registry with every combination of tier
       (1, 2, 7's dual tier 1), the battle bit, a nil hole and a CanCastSpellInstantly refusal.
  tc   known_a and known_b, each for owner 1, owner 0 unit, owner 0 hero with a tier 1 spell, a
       tier 2 spell, a dual (sphere 7) tier 1 spell and a nil spell.
"""
import importlib.util, os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                               UC_X86_REG_EIP)


def _load(fn, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


EP = _load("build_independent_herocast.py", "ihc")
TC = _load("build_independent_herocast_tc.py", "ihc_tc")

HEAP, STACK = 0x10000000, 0x20000000
HERO_VMT, UNIT_VMT, SPELL_VMT = HEAP + 0x100, HEAP + 0x200, HEAP + 0x300
SPELL_FCPREFETCH = HEAP + 0x900              # [SPELL_VMT+0x90] -> a `ret` stub
SENTINEL = 0x0BAD0000
REGS = {"eax": UC_X86_REG_EAX, "ebx": UC_X86_REG_EBX, "ecx": UC_X86_REG_ECX, "edx": UC_X86_REG_EDX,
        "esi": UC_X86_REG_ESI, "edi": UC_X86_REG_EDI, "ebp": UC_X86_REG_EBP, "esp": UC_X86_REG_ESP}
FAILS = []


def check(ok, what):
    print("  %-4s %s" % ("ok" if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


class Emu:
    def __init__(self, image_lo, image_size):
        self.u = Uc(UC_ARCH_X86, UC_MODE_32)
        for base, size in ((image_lo, image_size), (HEAP, 0x100000), (STACK - 0x10000, 0x20000),
                           (SENTINEL, 0x1000)):
            self.u.mem_map(base, size)
        self.stubs, self.stops, self.log = {}, set(), []
        self.u.hook_add(UC_HOOK_CODE, self._hook)
        self.next_obj = HEAP + 0x1000

    def w32(self, va, v):
        self.u.mem_write(va, struct.pack("<I", v & 0xFFFFFFFF))

    def r32(self, va):
        return struct.unpack("<I", self.u.mem_read(va, 4))[0]

    def reg(self, n, v=None):
        if v is None:
            return self.u.reg_read(REGS[n])
        self.u.reg_write(REGS[n], v & 0xFFFFFFFF)

    def obj(self, size, vmt=0):
        o = self.next_obj
        self.next_obj += (size + 0xF) & ~0xF
        self.u.mem_write(o, b"\0" * size)
        if vmt:
            self.w32(o, vmt)
        return o

    def stub(self, va, fn, pop=0):
        """At va: a `ret` / `ret pop` whose EAX the hook sets from fn(emu) first."""
        self.u.mem_write(va, b"\xC3" if not pop else b"\xC2" + struct.pack("<H", pop))
        self.stubs[va] = fn

    def _hook(self, u, addr, size, _):
        if addr in self.stops:
            self.log.append(("stop", addr, {n: self.reg(n) for n in REGS}))
            u.emu_stop()
        elif addr in self.stubs:
            r = self.stubs[addr](self)
            if r is not None:
                self.reg("eax", r)

    def run(self, start, regs, ret_addr=SENTINEL):
        esp = STACK - 0x100
        self.w32(esp, ret_addr)
        for n, v in regs.items():
            self.reg(n, v)
        self.reg("esp", esp)
        self.log = []
        self.u.emu_start(start, SENTINEL, count=20000)
        if not self.log:        # reached the `until` address, where no hook fires
            self.log.append(("stop", self.u.reg_read(UC_X86_REG_EIP),
                             {n: self.reg(n) for n in REGS}))
        return esp


def regs_of(e):
    return {n: e.reg(n) for n in REGS}


# --------------------------------------------------------------------------------------- fc
def test_fc():
    print("cave_fc (AoWEPACK, auto-combat)")
    e = Emu(0x55700000, 0x200000)
    for name, va, blob in EP.CAVES:
        e.u.mem_write(va, blob)
    hsset, sc = e.obj(0x100), e.obj(0x10)
    e.w32(EP.VAR_HSSET, hsset)
    e.w32(hsset + 0x84, sc)
    e.w32(EP.THERO_CELL, HERO_VMT)
    e.w32(SPELL_VMT + 0x90, SPELL_FCPREFETCH)
    e.u.mem_write(SPELL_FCPREFETCH, b"\xC3")
    # the registry: (tier, battle bit, sphere, CanCastSpellInstantly says yes)
    reg = {0: None,
           1: (1, 3, 0, True),      # Dispel Magic-like: tier 1, battle -> offered
           2: (1, 1, 3, True),      # tier 1, world map only -> not
           3: (2, 2, 1, True),      # tier 2 -> not
           4: (1, 2, 7, True),      # dual tier 1 (sphere 7) -> offered
           5: (1, 2, 5, False),     # refused by CanCastSpellInstantly -> not
           6: None,
           7: (1, 2, 4, True)}      # -> offered
    spells = {}
    for sid, d in reg.items():
        if d:
            s = e.obj(0x34, SPELL_VMT)
            tier, ctx, sph, ok = d
            e.u.mem_write(s + 0xC, bytes([ctx]))
            e.w32(s + 0x10, sid)
            e.w32(s + 0x14, 10 + sid)
            e.u.mem_write(s + 0x20, bytes([sph, tier]))
            spells[sid] = (s, ok)
    calls = {"cancast": [], "prefetch": [], "getspell": []}

    def is_class(em):
        return 1 if em.r32(em.reg("eax")) in (HERO_VMT,) and em.reg("edx") == HERO_VMT else 0

    def get_count(em):
        assert em.reg("eax") == sc
        return max(reg) + 1

    def get_spell(em):
        assert em.reg("eax") == sc
        calls["getspell"].append(em.reg("edx"))
        return spells.get(em.reg("edx"), (0, 0))[0]

    def can_cast(em):
        esp = em.reg("esp")
        sid = em.reg("edx")
        calls["cancast"].append((em.reg("eax"), sid, em.reg("ecx"), em.r32(esp + 4)))
        return 1 if spells[sid][1] else 0

    def prefetch(em):
        calls["prefetch"].append((em.reg("eax"), em.reg("edx")))

    e.stub(EP.ISCLASS, is_class)
    e.stub(EP.SC_GETCOUNT, get_count)
    e.stub(EP.SC_GETSPELL, get_spell)
    e.stub(EP.CANCAST_INSTANT, can_cast, pop=4)
    e.stubs[SPELL_FCPREFETCH] = prefetch
    e.stops = {EP.GETCHEAT, EP.EXIT}

    def setup(owner, vmt):
        unit = e.obj(0x9C, vmt)
        e.u.mem_write(unit + 0x24, bytes([owner]))
        cu = e.obj(0x5C)
        e.w32(cu + 0x4C, unit)
        rec = e.obj(0x20)
        e.w32(rec + 4, cu)
        frame = e.obj(0x40) + 0x40            # the host's ebp; locals below it
        magic = e.obj(0x40)
        return unit, rec, frame, magic

    for owner, vmt, label in ((1, HERO_VMT, "owner 1 hero"), (0, UNIT_VMT, "owner 0 unit")):
        unit, rec, frame, magic = setup(owner, vmt)
        for k in calls:
            calls[k].clear()
        regs = {"eax": magic, "ebx": 0x1111, "esi": 0x2222, "edi": rec, "ebp": frame}
        esp0 = e.run(EP.CAVE_FC, regs, ret_addr=EP.HOOK + 5)
        stop = e.log[-1] if e.log else None
        check(stop and stop[1] == EP.GETCHEAT, "%s: tail-jumps to GetCheatEnabled" % label)
        r = stop[2]
        check(r["esp"] == esp0 and e.r32(esp0) == EP.HOOK + 5, "%s: return address on top" % label)
        check((r["eax"], r["ebx"], r["esi"], r["edi"], r["ebp"]) == (magic, 0x1111, 0x2222, rec, frame),
              "%s: EAX (the magic control) and EBX/ESI/EDI/EBP as they came" % label)
        check(not calls["prefetch"] and not calls["cancast"], "%s: nothing offered" % label)

    unit, rec, frame, magic = setup(0, HERO_VMT)
    for k in calls:
        calls[k].clear()
    regs = {"eax": magic, "ebx": 0x1111, "esi": 0x2222, "edi": rec, "ebp": frame}
    esp0 = e.run(EP.CAVE_FC, regs, ret_addr=EP.HOOK + 5)
    stop = e.log[-1] if e.log else None
    check(stop and stop[1] == EP.EXIT, "owner 0 hero: leaves through the host's exit")
    r = stop[2]
    check(r["esp"] == esp0 + 4, "owner 0 hero: the return address dropped, nothing else left")
    check((r["edi"], r["ebp"]) == (rec, frame), "owner 0 hero: EDI and EBP as they came")
    check(calls["getspell"] == list(range(max(reg) + 1)), "owner 0 hero: every id 0..%d asked" % max(reg))
    check([c[1] for c in calls["cancast"]] == [1, 4, 5, 7],
          "owner 0 hero: CanCastSpellInstantly asked for tier 1 battle spells 1, 4, 5, 7 only")
    check(all(c[0] == unit and c[2] == 10 + c[1] and c[3] == frame - 8 for c in calls["cancast"]),
          "owner 0 hero: CanCast(hero, id, [spell+0x14], &[ebp-8])")
    check(calls["prefetch"] == [(spells[i][0], rec) for i in (1, 4, 7)],
          "owner 0 hero: the spell's fcPrefetch(spell, record) for 1, 4, 7 (5 refused)")
    check(e.r32(frame - 0x10) == max(reg) + 1, "owner 0 hero: [ebp-0x10] holds the count")


# --------------------------------------------------------------------------------------- tc
def test_tc():
    print("known_a / known_b (AoWTCPCK, the battle AI)")
    e = Emu(0x00400000, 0x80000)
    for name, va, blob in TC.CAVES:
        e.u.mem_write(va, blob)
    hsset_var, hsset, sc = e.obj(0x10), e.obj(0x100), e.obj(0x10)
    e.w32(TC.CELL_HSSET, hsset_var)
    e.w32(hsset_var, hsset)
    e.w32(hsset + 0x84, sc)
    e.w32(TC.CELL_THERO, HERO_VMT)
    spells = {}
    for sid, (tier, sph) in {11: (1, 2), 12: (2, 2), 13: (1, 7)}.items():
        s = e.obj(0x34, SPELL_VMT)
        e.u.mem_write(s + 0x20, bytes([sph, tier]))
        spells[sid] = s

    def is_class(em):
        return 1 if em.r32(em.reg("eax")) == HERO_VMT and em.reg("edx") == HERO_VMT else 0

    def get_spell(em):
        assert em.reg("eax") == sc
        return spells.get(em.reg("edx"), 0)

    e.stub(TC.ISCLASS, is_class)
    e.stub(TC.GETSPELL, get_spell)
    e.stops = {TC.INDEXOF, SENTINEL}
    LIST = 0x0C0FFEE0
    for entry, slot in (("known_a", 0x2C), ("known_b", 0x28)):
        for owner, vmt, sid, want, label in (
                (1, HERO_VMT, 11, "indexof", "owner 1 hero"),
                (0, UNIT_VMT, 11, "indexof", "owner 0 unit"),
                (0, HERO_VMT, 11, 0, "owner 0 hero, tier 1"),
                (0, HERO_VMT, 12, -1, "owner 0 hero, tier 2"),
                (0, HERO_VMT, 13, 0, "owner 0 hero, dual tier 1"),
                (0, HERO_VMT, 99, -1, "owner 0 hero, no such spell")):
            unit = e.obj(0x9C, vmt)
            e.u.mem_write(unit + 0x24, bytes([owner]))
            caster = e.obj(0x5C)
            e.w32(caster + 0x4C, unit)
            frame = e.obj(0x60) + 0x60
            e.w32(frame - slot, caster)
            e.w32(frame - (0x28 if slot == 0x2C else 0x2C), 0xDEAD0000)   # the other slot: never read
            regs = {"eax": LIST, "edx": sid, "ebx": 0x1111, "esi": 0x2222, "edi": 0x3333, "ebp": frame}
            esp0 = e.run(TC.ENTRY[entry], regs)
            stop = e.log[-1]
            r = stop[2]
            tag = "%s, %s" % (entry, label)
            if want == "indexof":
                check(stop[1] == TC.INDEXOF and r["esp"] == esp0 and (r["eax"], r["edx"]) == (LIST, sid),
                      "%s: tail-jumps to IndexOf with EAX/EDX and the stack as they came" % tag)
            else:
                check(stop[1] == SENTINEL and r["esp"] == esp0 + 4,
                      "%s: returns to the caller, stack balanced" % tag)
                got = r["eax"] - (1 << 32) if r["eax"] & 0x80000000 else r["eax"]
                check(got == want, "%s: EAX = %d" % (tag, want))
            check((r["ebx"], r["esi"], r["edi"], r["ebp"]) == (0x1111, 0x2222, 0x3333, frame),
                  "%s: EBX/ESI/EDI/EBP kept" % tag)


if __name__ == "__main__":
    test_fc()
    test_tc()
    print("\n%s" % ("ALL PASS" if not FAILS else "%d FAILED" % len(FAILS)))
    sys.exit(1 if FAILS else 0)
