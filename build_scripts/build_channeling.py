#!/usr/bin/env python
r"""
build_channeling.py -- Channeling (ability 0xCE): a multi-level ability, levels I..IV.  Each level
adds 10 casting points to a unit that has Spell Casting.  AoWEPACK.dpl only.  Owner's design
2026-12-13: "grants +10/20/30/40 casting points (multilevel ability from Channeling I to
Channeling IV) -- Levelup cost 4, 10% chance for all races, except 25% for Undead and Highmen,
and 60% for Elves and Dark Elves".

EFFECT
    THero.GetCastingPointsMax 0x55788614 is the one getter: TUnit, THero, TLeader and
    TAdjustableUnit all hold it at VMT +0x128 (cells 0x55710DD4, 0x55712114, 0x55712360,
    0x55712B7C).  It returns 0 without Spell Casting (0x34); with it, it turns the item-aware
    level (+0x148 / +0x144) into points through the ladder 0x5580BF00 (build_spellcast_points.py,
    level x 10).  The ladder call at 0x55788639 is retargeted to cave_cpmax: call the ladder, then
    add 10 x the Channeling level (+0x148 / +0x144 for 0xCE, item-aware, clamped to 4), and clamp
    the total to 127, since current points are the signed byte [unit+0x80].  A unit without
    Spell Casting gains nothing.  EBX is the unit throughout the getter.

REGISTRATION (package init -- prove by launching the exe)
    0x557BCB42 `call RegisterAbility` (TEntangledAbility's) -> cave_reg: replay, then
    TMultiLevelAbility.Create, id 0xCE, mask 0x03FF, cap 4, Put(level, 4) for levels 1..4, and a
    run-time copy of TMultiLevelAbility's VMT whose +0x10C GetLevelName -> cave_lname
    ("Channeling I".."IV"), as build_thaumaturgy.py does.  Record: build_channeling_pfs.py (key 216).
    LADDERs 0xD0 (with Dread Aura 0xCF).  Magic column.  Hero Offers (owner 2026-12-13): 10 % for
    every race, 25 % for High Men and Undead, 60 % for Elves and Dark Elves.  Held by no unit.
    Not gated on Spell Casting: a hero without it can be offered Channeling, which then does
    nothing until Spell Casting arrives (as the Caster Cost abilities behave).

RNG  none.
COUPLING  build_spellcast_points.py owns the ladder this cave calls; its --undo restores the old
    ladder values and leaves this hook working.  Undo this script before the ladder only if the
    ladder is ever moved.

Slot 0x558AE000-0x558AE3FF, exclusive; cave_cpmax pinned at 0x558AE000 and cave_reg at
0x558AE200 (the hooks call them), so a re-tune rewrites the caves in place.  PIC.  Surgical --undo.

    python build_scripts/build_channeling.py            dry run + state
    python build_scripts/build_channeling.py --apply
    python build_scripts/build_channeling.py --undo
    python build_scripts/build_channeling.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

CHAN, NAME = 0xCE, "Channeling"
MASK, LEVELS, COST, PER_LEVEL = 0x03FF, 4, 4, 10
ROMAN = "I II III IV".split()
assert len(ROMAN) == LEVELS

SLOT = (0x558AE000, 0x558AE400)
PINNED = {"cpmax": 0x558AE000, "reg": 0x558AE200}
R_SITE = 0x557BCB42
CP_SITE, LADDER, GETTER = 0x55788639, 0x5580BF00, 0x55788614
REGISTER, ML_CREATE, GETMEM, PUT_FN = 0x55750238, 0x55765168, 0x55701008, 0x55702EB4
LSTRASG, LSTRCAT3 = 0x55701150, 0x55701190
VMT_ML = 0x5571DFD0
CELL_ML = VMT_ML - 0x40
VMT_NEG, ML_SLOTS, SLOT_LNAME = 0x40, 0x110, 0x10C
GETTER_CELLS = (0x55710DD4, 0x55712114, 0x55712360, 0x55712B7C)
# GetCastingPointsMax up to the ladder call (EBX = the unit, EAX = the Spell Casting level)
BODY_HEAD = bytes.fromhex("538bd8ba340000008bc38b08ff9148010000" "84c07416"
                          "ba340000008bc38b08ff9144010000")
BODY_TAIL = bytes.fromhex("5bc333c05bc3")
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))


def b_cpmax(va, A):
    """Replaces the ladder call: EAX = Spell Casting level in, casting points out; EBX = unit."""
    return asm(f"""
        call {LADDER:#x}
        push esi
        mov  esi, eax
        mov  eax, ebx
        mov  edx, {CHAN:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        je   c_clamp
        mov  eax, ebx
        mov  edx, {CHAN:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x144]
        movzx eax, al
        cmp  eax, {LEVELS}
        jbe  c_add
        mov  eax, {LEVELS}
    c_add:
        imul eax, eax, {PER_LEVEL}
        add  esi, eax
    c_clamp:
        cmp  esi, 0x7f
        jle  c_out
        mov  esi, 0x7f
    c_out:
        mov  eax, esi
        pop  esi
        ret
    """, va)


def lname_tail():
    t = ansistr(NAME)
    t += b"\0" * (32 - len(t))
    for r in ROMAN:
        s = ansistr(" " + r)
        assert len(s) <= 16
        t += s + b"\0" * (16 - len(s))
    return t


def b_lname(va, A):
    src = f"""
        push ebx
        push esi
        mov  esi, ecx
        mov  ebx, edx
        {{ANC}}
        lea  edx, [eax + {{NAME}}]
        test ebx, ebx
        je   l_plain
        cmp  ebx, {LEVELS}
        ja   l_plain
        shl  ebx, 4
        lea  ecx, [eax + ebx + {{SUF}}]
        mov  eax, esi
        call {LSTRCAT3:#x}
        jmp  l_out
    l_plain:
        mov  eax, esi
        call {LSTRASG:#x}
    l_out:
        pop  esi
        pop  ebx
        ret
    """
    # suffix k (level k+1) has its characters at tail 32 + 16k + 8; level L * 16 lands there from 24
    return pic(src, va, "eax", {"NAME": ("TAIL", 8), "SUF": ("TAIL", 32 + 8 - 16)}, lname_tail())


def b_reg(va, A):
    src = f"""
        call {REGISTER:#x}
        push ebp
        mov  ebp, esp
        push esi
        push edi
        {{ANC}}
        push eax
        lea  eax, [eax + {{MLVMT}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ML_CREATE:#x}
        mov  esi, eax
        mov  dword ptr [esi + 0xc], {CHAN:#x}
        mov  word ptr [esi + 0x20], {MASK:#x}
        mov  dword ptr [esi + 0x28], {LEVELS}
        lea  eax, [esi + 8]
        mov  edx, dword ptr [ebp - 0xc]
        lea  edx, [edx + {{NAME}}]
        call {LSTRASG:#x}
        mov  edi, 1
    c_put:
        mov  eax, dword ptr [esi + 0x2c]
        mov  edx, edi
        mov  ecx, {COST}
        call {PUT_FN:#x}
        inc  edi
        cmp  edi, {LEVELS}
        jle  c_put
        mov  eax, {VMT_NEG + ML_SLOTS:#x}
        call {GETMEM:#x}
        mov  edi, eax
        push esi
        mov  esi, dword ptr [esi]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + ML_SLOTS) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        pop  esi
        lea  edx, [eax + {VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        mov  ecx, dword ptr [ebp - 0xc]
        lea  edi, [ecx + {{LNAME}}]
        mov  dword ptr [edx + {SLOT_LNAME:#x}], edi
        lea  edi, [ecx + {{MLCELL}}]
        mov  dword ptr [edx - 0x18], edi
        mov  dword ptr [esi], edx
        mov  edx, esi
        mov  eax, ebx
        call {REGISTER:#x}
        pop  eax
        pop  edi
        pop  esi
        pop  ebp
        ret
    """
    return pic(src, va, "eax", {"MLVMT": VMT_ML, "NAME": ("TAIL", 8), "LNAME": A["lname"],
                                "MLCELL": CELL_ML}, ansistr(NAME))


ROUTINES = [("cpmax", b_cpmax), ("lname", b_lname), ("reg", b_reg)]


def layout():
    A, caves, va = {}, [], SLOT[0]
    for name, fn in ROUTINES:
        if name in PINNED:
            assert va <= PINNED[name], "%s overruns the pinned %s" % (caves[-1][0], name)
            va = PINNED[name]
        blob = fn(va, A)
        A[name] = va
        caves.append(("cave_" + name, va, blob))
        va = (va + len(blob) + 0xF) & ~0xF
    assert va <= SLOT[1], "the caves overrun the slot"
    return A, caves


A, CAVES = layout()
HOOKS = [(R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, A["reg"])),
         (CP_SITE, call_to(CP_SITE, LADDER), call_to(CP_SITE, A["cpmax"]))]


def checks(d):
    rd = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    cn = P.va2off(d, rd(VMT_ML - 0x20))
    if rd(VMT_ML - 0x40) != VMT_ML or d[cn + 1:cn + 1 + d[cn]] != b"TMultiLevelAbility":
        sys.exit("ABORT: TMultiLevelAbility VMT not at %08X" % VMT_ML)
    if rd(VMT_ML - 0x20) - VMT_ML != ML_SLOTS:
        sys.exit("ABORT: TMultiLevelAbility's VMT is not %#x bytes of slots" % ML_SLOTS)
    if rb(GETTER, len(BODY_HEAD)) != BODY_HEAD or rb(CP_SITE + 5, len(BODY_TAIL)) != BODY_TAIL:
        sys.exit("ABORT: GetCastingPointsMax %08X is not the expected body" % GETTER)
    for cell in GETTER_CELLS:
        if rd(cell) != GETTER:
            sys.exit("ABORT: VMT cell %08X no longer holds GetCastingPointsMax" % cell)
    # the id is ours alone
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        blob = d[ra:ra + rs]
        for pat in [b"\xb8" + struct.pack("<I", CHAN) + b"\xe8"] + \
                [bytes([0xC7, m, 0x0C]) + struct.pack("<I", CHAN) for m in (0x40, 0x41, 0x42, 0x43,
                                                                            0x45, 0x46, 0x47)]:
            k = blob.find(pat)
            while k >= 0:
                src = P.IMAGE_BASE + sva + k
                if not SLOT[0] <= src < SLOT[1]:
                    sys.exit("ABORT: %08X also registers or stores id %#x" % (src, CHAN))
                k = blob.find(pat, k + 1)
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    if ability_names.names().get(CHAN) != NAME:
        sys.exit("ABORT: ability_names does not give %#x the name %s" % (CHAN, NAME))


if __name__ == "__main__":
    print("  layout:", ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    print("  ends %08X of %08X" % (max(va + len(b) for _n, va, b in CAVES), SLOT[1]))
    checks(open(P.TARGET, "rb").read())
    run("build_channeling", HOOKS, CAVES, SLOT, [], sys.argv[1:])
