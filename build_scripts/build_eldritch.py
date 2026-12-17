#!/usr/bin/env python
r"""
build_eldritch.py -- Eldritch Strike (ability 0x69): each melee strike that lands rolls the target's
Resistance against attack 10, as Holy Strike's Vertigo, and a pass adds one level of Void Sickness
(build_voidsickness.py).  Single level.  AoWEPACK.dpl only, both combat systems.  Owner's design
2026-11-02: "a check of +10 resistance" read as an effect attack of 10, confirmed.

WHAT IS A STRIKE  every weapon blow is a TStrikeCA built by TStrikeCA.Generate (attack, retaliation,
    Round Attack, free swings, the swing a touched unit makes back; build_staticshield.py's list).
    Shots, breath, spells and touch abilities are other CAs and never roll it.
THE ROLL  at TStrikeCA.Generate's exit, after vanilla's Cause Fear and Entangle Strike rolls: when
    the strike landed ([CA+0x10] > 0), the striker holds 0x69 (combat VMT +0xA8, item-aware), the
    struck object is a TCombatUnit (IsClass: never a wall) and has no Magic Immunity (0x06):
    HitRole(10 - RES) = clamp(100 - 5*RES, 10, 90) %.  A pass sets VOID_BIT (0x8000) in the effect
    word [CA+0x13]; TStrikeCA.Execute hands the word to the target's ExecuteDamageEffects, where
    build_voidsickness.py's landing adds the level.  The word is streamed with the action, so the
    battle viewer replays the level as rolled.  A blow Mistform absorbs drops it with its other
    effects; a blow a Mirror Image takes deals no damage and rolls nothing.
THAUMATURGY  the RES read is the 7 bytes `mov eax,ebx / mov edx,[eax] / call [edx+0x74]` at ROLL_SITE
    with the target in EBX and the striker in ESI: thaum_chain.SITES names it, and
    build_thaumaturgy.py replaces it with a call to its res_ebx_esi window, so each Thaumaturgy level
    of the striker adds 1 to the attack.  This script accepts that call as applied and refuses
    --undo or a re-tune while it is there (undo build_thaumaturgy.py first).

HOOKS (bytes asserted, none under .reloc)
    R  0x557BCBB5  RegisterPassiveAbilities' `call RegisterAbility` (TTurnedUndeadAbility's) -> e_reg:
       replay, then CreateEnhancementAbility(0x69, "Eldritch Strike", mask 0x03FF) + RegisterAbility.
       Record: build_eldritch_pfs.py (key 115, cost 16).  Melee column; Hero Offers 10 % for Dark
       Elves and High Men, 0 for the other races (owner).
    S  0x55766969  TStrikeCA.Generate's exit `pop edi / pop esi / pop ebx / pop ebp / ret 0xc` (7 B)
       -> jmp e_roll + 2 nop; every path out of the function passes it.  EBX = the CA, ESI = the
       struck object, EDI = the striker (Generate's own prologue, asserted).
       build_combatlog_dll.py's docstring names this exit as where a strike-flag log hook would go;
       such a hook must chain from cave_roll's exit instead.
    Pinned: e_reg 0x558D0800, e_roll 0x558D0808, cave_roll 0x558D0840 (so ROLL_SITE stays put).

RNG  P2 COMBAT RAW: HitRole is in the RAW list (rng_audit.py --functions); the host is
    TStrikeCA.Generate, whose vanilla Cause Fear and Entangle Strike rolls are HitRoles too.
    Manual combat's strike builders follow a synced re-anchor; auto-resolve rides
    TCombat.Execute's.  Every gate is replicated state (the strike's damage, the two
    units' abilities), so every peer draws the same number of times.  The draw is HitRole's, a
    caller: rng_audit.py --owners cannot see it.
COMBAT LOG  the strike line prints effect bits 0..7 only; the Void Sickness level is not printed.
Couplings: needs build_voidsickness.py applied (refuses --apply without its landing hook);
    build_voidsickness.py --undo refuses while this script is applied.

Slot 0x558D0800-0x558D0BFF, exclusive.  PIC.  Surgical --undo.  R runs at package init: proved only
by launching the exe.

    python build_scripts/build_eldritch.py            dry run + state
    python build_scripts/build_eldritch.py --apply
    python build_scripts/build_eldritch.py --undo
    python build_scripts/build_eldritch.py --dis
    python build_scripts/build_eldritch.py --emulate  run the roll under unicorn
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, enhancement_reg
import thaum_chain as TC
import build_voidsickness as VS

ELDRITCH, NAME, MASK = 0x69, "Eldritch Strike", 0x03FF
ATTACK, MAGIC_IMMUNITY = 10, 0x06
VOID_BIT = VS.VOID_BIT

SLOT = (0x558D0800, 0x558D0C00)
ENTRY = {"reg": 0x558D0800, "roll": 0x558D0808}
ROLL_VA = 0x558D0840
REGISTER, CEA, ISCLASS, HITROLE = 0x55750238, 0x5576601C, 0x557010C0, 0x55725D98
VMT_TCU = 0x55715A94
R_SITE = 0x557BCBB5
S_SITE, S_VAN = VS.ELDRITCH_SITE, VS.ELDRITCH_VAN
GENERATE = (0x557668B4, 0x55766970)
RES_READ = bytes.fromhex("89d88b10ff5274")      # mov eax,ebx / mov edx,[eax] / call [edx+0x74]

call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))


def b_roll(va):
    src = f"""
        cmp  byte ptr [ebx + 0x10], 0
        je   r_out
        test esi, esi
        je   r_out
        test edi, edi
        je   r_out
        mov  eax, edi
        mov  edx, {ELDRITCH:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        je   r_out
        {{ANC}}
        lea  edx, [edx + {{TCU}}]
        mov  eax, esi
        call {ISCLASS:#x}
        test al, al
        je   r_out
        mov  eax, esi
        mov  edx, {MAGIC_IMMUNITY:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  r_out
        push ebx
        push esi
        mov  ebx, esi
        mov  esi, edi
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        pop  esi
        pop  ebx
        movsx edx, al
        mov  eax, {ATTACK}
        sub  eax, edx
        call {HITROLE:#x}
        test al, al
        je   r_out
        or   word ptr [ebx + 0x13], {VOID_BIT:#x}
    r_out:
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret  0xc
    """
    return pic(src, va, "edx", {"TCU": VMT_TCU})


ROLL = b_roll(ROLL_VA)
_k = ROLL.find(RES_READ)
assert _k > 0 and ROLL.find(RES_READ, _k + 1) < 0, "the RES read is not in cave_roll exactly once"
ROLL_SITE = ROLL_VA + _k
assert TC.SITES.get(ROLL_SITE) == ("build_eldritch.py", RES_READ, "res_ebx_esi"), \
    "thaum_chain.SITES does not name the RES read at %08X" % ROLL_SITE
REG_VA = 0x558D0900
REG = enhancement_reg(REG_VA, REGISTER, CEA, ELDRITCH, NAME, MASK)

CAVES = [("cave_roll", ROLL_VA, ROLL), ("cave_reg", REG_VA, REG),
         ("e_reg", ENTRY["reg"], P.jmp_to(ENTRY["reg"], REG_VA, 5)),
         ("e_roll", ENTRY["roll"], P.jmp_to(ENTRY["roll"], ROLL_VA, 5))]
assert ROLL_VA + len(ROLL) <= REG_VA and REG_VA + len(REG) <= SLOT[1]


def hooks():
    return [(R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, ENTRY["reg"])),
            (S_SITE, S_VAN, P.jmp_to(S_SITE, ENTRY["roll"], len(S_VAN)))]


PREMISES = [
    (0x557BCBB1, bytes.fromhex("8bd08bc3"), "R: EDX = TTurnedUndeadAbility, EAX = EBX = the control"),
    (0x557668BA, bytes.fromhex("8bf18bfa8bd8"), "S: ESI = struck, EDI = striker, EBX = the CA"),
]


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    for va, want, what in PREMISES:
        if rb(va, len(want)) != want:
            sys.exit("ABORT: %s -- %08X is %s, not %s" % (what, va, rb(va, len(want)).hex(" "),
                                                         want.hex(" ")))
    # HitRole draws once, unconditionally (12-re-toolchain.md section 4.5)
    if rb(HITROLE, 0x34).count(b"\xE8") != 1 or call_to(0x55725DC0, 0x55701080) not in rb(HITROLE, 0x34):
        sys.exit("ABORT: HitRole is not the one-draw routine this relies on")
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        blob = d[ra:ra + rs]
        for pat in [b"\xb8" + struct.pack("<I", ELDRITCH) + b"\xe8"] + \
                [bytes([0xC7, m, 0x0C]) + struct.pack("<I", ELDRITCH)
                 for m in (0x40, 0x41, 0x42, 0x43, 0x45, 0x46, 0x47)]:
            k = blob.find(pat)
            while k >= 0:
                src = P.IMAGE_BASE + sva + k
                if not SLOT[0] <= src < SLOT[1]:
                    sys.exit("ABORT: %08X also registers or stores id %#x" % (src, ELDRITCH))
                k = blob.find(pat, k + 1)
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    if ability_names.names().get(ELDRITCH) != NAME:
        sys.exit("ABORT: ability_names does not give %#x the name %s" % (ELDRITCH, NAME))


def go(argv):
    d = open(P.TARGET, "rb").read()
    checks(d)
    o = P.va2off(d, VS.L_SITE)
    if "--apply" in argv and bytes(d[o:o + len(VS.L_VAN)]) == VS.L_VAN:
        sys.exit("ABORT: build_voidsickness.py is not applied; nothing would land the effect bit")
    caves = TC.accept(CAVES, "build_eldritch.py", argv)
    inner = [(S_SITE, S_SITE + len(S_VAN)) + GENERATE]
    run("build_eldritch", hooks(), caves, SLOT, inner, argv)


# ---------------------------------------------------------------- emulation
def emulate():
    """cave_roll from the hook site inside TStrikeCA.Generate's frame, on stub combat objects:
    the gates, the chance at several RES values against RandInt, and the Thaumaturgy window as
    build_thaumaturgy.py installs it (the live caves, PENDING subtracted by the RES stub)."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
    REG_ = dict(eax=X.UC_X86_REG_EAX, ebx=X.UC_X86_REG_EBX, ecx=X.UC_X86_REG_ECX,
                edx=X.UC_X86_REG_EDX, esi=X.UC_X86_REG_ESI, edi=X.UC_X86_REG_EDI,
                ebp=X.UC_X86_REG_EBP, esp=X.UC_X86_REG_ESP)
    from build_thaumaturgy import PENDING       # Thaumaturgy's BSS byte; that script owns the name
    base = bytearray(open(P.TARGET, "rb").read())
    ok = [True]

    def check(name, cond, detail=""):
        ok[0] = ok[0] and bool(cond)
        print("  %-66s %s%s" % (name, "PASS" if cond else "FAIL", ("  " + detail) if detail else ""))

    for thaum in (False, True):
        d = bytearray(base)
        for _n, va, blob in CAVES:
            o = P.va2off(d, va)
            d[o:o + len(blob)] = blob
        for va, _van, new in hooks():
            o = P.va2off(d, va)
            d[o:o + len(new)] = new
        if thaum:
            o = P.va2off(d, ROLL_SITE)
            d[o:o + len(RES_READ)] = TC.installed(ROLL_SITE)
        mu = Uc(UC_ARCH_X86, UC_MODE_32)
        _e, secs = P.sections(d)
        top = max(va0 + max(vs, rs) for vs, va0, rs, _raw in secs)
        mu.mem_map(P.IMAGE_BASE, (top + 0xFFF) & ~0xFFF)
        for vs, va0, rs, raw in secs:
            if rs:
                mu.mem_write(P.IMAGE_BASE + va0, bytes(d[raw:raw + rs]))
        HEAP, STK, STUB = 0x10000000, 0x30000000, 0x20000000
        for a in (HEAP, STK, STUB):
            mu.mem_map(a, 0x10000)
        w32 = lambda a, v: mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
        r32 = lambda a: struct.unpack("<I", mu.mem_read(a, 4))[0]
        rg = lambda k: mu.reg_read(REG_[k])
        sg = lambda k, v: mu.reg_write(REG_[k], v & 0xFFFFFFFF)
        state = {}

        def py(addr, fn):
            mu.mem_write(addr, b"\xC3")
            mu.hook_add(UC_HOOK_CODE, lambda m, a, s, u: fn(), begin=addr, end=addr)

        FAKE_TCU, FAKE_WALL = HEAP + 0x1000, HEAP + 0x2000
        TH = 0xCD

        def enabled():
            o, aid = rg("eax"), rg("edx")
            sg("eax", 0x12345600 | int(aid in state.get(o, {}).get("ab", ())))
            sg("ecx", 0x7C7C7C7C)
            sg("edx", 0x7D7D7D7D)

        def level():
            o, aid = rg("eax"), rg("edx")
            sg("eax", 0x12345600 | state.get(o, {}).get("lv", {}).get(aid, 0))

        def res():
            o = rg("eax")
            pend = mu.mem_read(PENDING, 1)[0]
            sg("eax", 0x99999900 | ((state[o]["res"] - pend) & 0xFF))
            sg("edx", 0x5D5D5D5D)

        def isclass():
            sg("eax", 0xABCDEF00 | int(r32(rg("eax")) == FAKE_TCU and rg("edx") == VMT_TCU))
            sg("edx", 0x6E6E6E6E)

        rand = [0]
        py(STUB + 0x100, enabled)
        py(STUB + 0x200, res)
        py(STUB + 0x300, level)
        py(ISCLASS, isclass)
        py(0x55701080, lambda: sg("eax", rand[0]))
        for vmt in (FAKE_TCU, FAKE_WALL):
            w32(vmt + 0xA8, STUB + 0x100)
            w32(vmt + 0x74, STUB + 0x200)
            w32(vmt + 0xB0, STUB + 0x300)
        nxt = [HEAP + 0x4000]

        def obj(vmt, ab=(), res_=0, lv=None):
            a = nxt[0]
            nxt[0] += 0x80
            w32(a, vmt)
            state[a] = {"ab": set(ab), "res": res_, "lv": lv or {}}
            return a

        SENT = STUB + 0xFF00
        mu.mem_write(SENT, b"\x90")

        def strike(striker, struck, dmg=5, word=0x0040, r=0):
            ca = obj(FAKE_TCU)
            mu.mem_write(ca + 0x10, bytes([dmg]))
            mu.mem_write(ca + 0x13, struct.pack("<H", word))
            rand[0] = r
            sp = STK + 0x8000 - 4 * 8
            for k, v in enumerate((0xD1D1D1D1, 0x51515151, 0xB0B0B0B0, 0xBEBEBEBE, SENT, 1, 2, 3)):
                w32(sp + 4 * k, v)              # edi, esi, ebx, ebp, return, three args
            for k, v in dict(eax=0, ebx=ca, ecx=0, edx=0, esi=struck, edi=striker, ebp=0x12345678,
                             esp=sp).items():
                sg(k, v)
            mu.mem_write(PENDING, b"\0")
            h = mu.hook_add(UC_HOOK_CODE, lambda m, a, s, u: m.emu_stop(), begin=SENT, end=SENT)
            mu.emu_start(S_SITE, SENT, count=100000)
            mu.hook_del(h)
            unwound = (rg("edi"), rg("esi"), rg("ebx"), rg("ebp"), rg("esp")) == \
                (0xD1D1D1D1, 0x51515151, 0xB0B0B0B0, 0xBEBEBEBE, STK + 0x8000 - 4 * 8 + 4 * 5 + 0xC)
            pend = mu.mem_read(PENDING, 1)[0]
            return struct.unpack("<H", mu.mem_read(ca + 0x13, 2))[0], unwound and pend == 0

        tag = " [Thaumaturgy window]" if thaum else ""
        es = obj(FAKE_TCU, ab=(ELDRITCH,))
        plain = obj(FAKE_TCU)
        for res_, r, hit in ((0, 89, True), (0, 90, False), (10, 49, True), (10, 50, False),
                             (20, 9, True), (20, 10, False), (-4, 89, True)):
            t = obj(FAKE_TCU, res_=res_)
            w, kept = strike(es, t, r=r)
            check("RES %d, RandInt %d -> %s%s" % (res_, r, "level" if hit else "none", tag),
                  w == (0x0040 | (VOID_BIT if hit else 0)) and kept, "word %04X" % w)
        t = obj(FAKE_TCU, res_=0)
        for name, args in (("no damage", dict(striker=es, struck=t, dmg=0, r=0)),
                           ("striker without Eldritch Strike", dict(striker=plain, struck=t, r=0)),
                           ("a wall", dict(striker=es, struck=obj(FAKE_WALL), r=0)),
                           ("Magic Immunity", dict(striker=es, struck=obj(FAKE_TCU, ab=(MAGIC_IMMUNITY,)), r=0)),
                           ("nil target", dict(striker=es, struck=0, r=0))):
            w, kept = strike(**args)
            check("%s -> no roll, word kept%s" % (name, tag), w == 0x0040 and kept, "word %04X" % w)
        if thaum:
            th = obj(FAKE_TCU, ab=(ELDRITCH, TH), lv={TH: 4})
            t = obj(FAKE_TCU, res_=10)
            w, kept = strike(th, t, r=69)
            check("Thaumaturgy IV striker, RES 10: 70 percent (RandInt 69 passes)", w & VOID_BIT and kept)
            w, kept = strike(th, t, r=70)
            check("Thaumaturgy IV striker, RES 10: RandInt 70 fails, PENDING back to 0",
                  not (w & VOID_BIT) and kept)
    print("\nemulation: %s" % ("ALL PASS" if ok[0] else "FAILURES"))
    return ok[0]


if __name__ == "__main__":
    print("  cave_roll %08X (%d B), RES read %08X; cave_reg %08X (%d B)"
          % (ROLL_VA, len(ROLL), ROLL_SITE, REG_VA, len(REG)))
    argv = sys.argv[1:]
    if "--emulate" in argv:
        sys.exit(0 if emulate() else 1)
    go(argv)
