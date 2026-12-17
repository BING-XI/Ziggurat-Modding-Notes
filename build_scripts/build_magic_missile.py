#!/usr/bin/env python
r"""
build_magic_missile.py -- the AoWEPACK half of Magic Missile (id 139), the Cosmos tier-2 battle spell
ported from Inioch's AoWx (spell 228 there) to the owner's spec of 2026-11-21 (05-spells-added.md,
"Cosmos: Magic Missile -- agreed design").  AoWTCPCK half (manual combat: the curved flight and its
blocking): build_magic_missile_tc.py.  Data: build_magic_missile_pfs.py.  Art: build_magic_missile_fx.py.

THE SPELL  a TFlamingArrow instance (TFlamingArrow overrides only Create: it is a plain TCombatSpell
  with Flaming Arrow's numbers), registered at 0x557FA759 (RegisterCombatSpells' last direct
  `call RegisterSpell`, replayed first; 0x557FA770 onward are taken).  Name "Magic Missile", mana 9
  (combat-only, so build_combatspell_nomana.py charges casting points), research 100, upkeep 0,
  sphere 0 (Cosmos), tier 2, caster family 1 (Flaming Arrow's).  Spell fields: ATK 15, DMG 3, Magic
  (0x0008), 1 shot (replaced per caster, below), range 12, no extra targets, Flaming Arrow's side
  byte, [+0x3C] 0: each missile rolls 15 against the target's Defence.
THE COUNT  one missile per 3 points of the caster's Resistance, rounded down, at least 1 (owner,
  2026-11-21: "no cap").  Every reader of a combat spell's shot byte [spell+0x38] goes through one of
  five VMT slots, and each slot receives the caster: TCombatSpell.GetCombatInfo (+0x7C; the manual
  battle reads the shot count from it at TCAbRangedTE.Execute 0x0040B5EF, the AI and the UI too),
  GetCombatDamageValue (+0x80), GetCombatDamageValueEx (+0x84; +0x88 tcGetDamageValueEx calls it),
  fcExecuteCombatCommand (+0x94, auto-combat's shot loop) and fcGetDamageValueEx (+0x98; +0x90
  prefetch calls it).  The spell's RUN-TIME VMT copy (VMT-0x40..+0x9C, GetMem at registration,
  parent link kept) points those five slots at wrappers: each sets [spell+0x38] from the caster,
  calls TFlamingArrow's own slot (through its VMT, so any later slot hook is honoured) with the
  same registers and stack arguments, and puts the old byte back.  The caster is EDX in all five:
  a combat object (TCombatObject.GetResistance, VMT +0x74; TCombatUnit's asks its strategic
  unit) or a strategic unit (TAbstractUnit VMT +0xCC); anything else, or nil, leaves the byte
  alone.  Resistance is the live value: items, enchantments and morale included.
NO RNG of its own.  Each missile is one TCombatSpellCA, whose Generate rolls the hit as every
combat spell does (auto-combat: P2 COMBAT RAW after TCombat.Execute's anchor; manual: the synced
reseed before CreateCA at the landing).  Nothing is drawn inside an Execute.
Slot 0x558D9000-0x558D97FF, exclusive.  PIC.  Surgical --undo.  The registration runs at package
init: proved only by launching the exe.

    python build_scripts/build_magic_missile.py            dry run + state
    python build_scripts/build_magic_missile.py --apply
    python build_scripts/build_magic_missile.py --undo
    python build_scripts/build_magic_missile.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 139, "Magic Missile"
MANA, RESEARCH, SPHERE, TIER, FAMILY = 9, 100, 0, 2, 1
ATK, DMG, TYPES, SHOTS, RANGE, EXTRAS = 15, 3, 0x0008, 1, 12, 1
RES_PER_MISSILE = 3
SLOT = (0x558D9000, 0x558D9800)

REGISTER_SPELL, LSTRASG, GETMEM, ISCLASS = 0x55779B40, 0x55701150, 0x55701008, 0x557010C0
FA_CELL, FA_CREATE, FA_VMT = 0x557F5B6C, 0x557F94D8, 0x557F5BAC      # TFlamingArrow
CO_CELL, CO_VMT = 0x557158AC, 0x557158EC                            # TCombatObject
AU_CELL, AU_VMT = 0x55710700, 0x55710740                            # TAbstractUnit
VMT_NEG, VMT_SLOTS = 0x40, 0x9C
CO_GETRES, AU_GETRES = 0x74, 0xCC

H_REG = 0x557FA759
# slot: (stack dwords, the TCombatSpell method the donor's VMT holds there)
WRAPPED = {0x7C: (0, 0x557F7258), 0x80: (0, 0x557F7268), 0x84: (1, 0x557F7324),
           0x94: (0, 0x557F7838), 0x98: (2, 0x557F7464)}
A = {}


def u32(d, va):
    return struct.unpack_from("<I", d, P.va2off(d, va))[0]


def c_count(va):
    """eax = the caster (combat object, strategic unit or nil) -> eax = missiles, or -1 when it is
    neither.  Preserves ebx, esi, edi, ebp."""
    src = f"""
        push ebx
        push esi
        mov  ebx, eax
        test ebx, ebx
        je   n_none
        {{ANC}}
        mov  eax, ebx
        mov  edx, dword ptr [esi + {{COCELL}}]
        call {ISCLASS:#x}
        test al, al
        je   n_unit
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + {CO_GETRES:#x}]
        jmp  n_have
    n_unit:
        mov  eax, ebx
        mov  edx, dword ptr [esi + {{AUCELL}}]
        call {ISCLASS:#x}
        test al, al
        je   n_none
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + {AU_GETRES:#x}]
    n_have:
        movsx eax, al
        cmp  eax, {RES_PER_MISSILE}
        jge  n_div
        mov  eax, 1
        jmp  n_out
    n_div:
        xor  edx, edx
        mov  ecx, {RES_PER_MISSILE}
        div  ecx
        jmp  n_out
    n_none:
        or   eax, -1
    n_out:
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "esi", {"COCELL": CO_CELL, "AUCELL": AU_CELL})


def c_wrap(va, slot):
    """A VMT slot: eax spell, edx caster, ecx third argument, `k` stack dwords."""
    k = WRAPPED[slot][0]
    repush = "\n".join("        push dword ptr [esp + %#x]" % (0x18 + 4 * (k - 1)) for _ in range(k))
    src = f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  ebx, eax
        mov  esi, edx
        mov  edi, ecx
        mov  eax, esi
        call {A['count']:#x}
        movzx ebp, byte ptr [ebx + 0x38]
        test eax, eax
        js   w_keep
        mov  byte ptr [ebx + 0x38], al
    w_keep:
        {{ANC}}
        mov  ecx, dword ptr [ecx + {{FACELL}}]
        push dword ptr [ecx + {slot:#x}]
{repush}
        mov  eax, ebx
        mov  edx, esi
        mov  ecx, edi
        call dword ptr [esp + {4 * k:#x}]
        add  esp, 4
        mov  edx, ebp
        mov  byte ptr [ebx + 0x38], dl
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret  {4 * k:#x}
    """
    return pic(src, va, "ecx", {"FACELL": FA_CELL})


def c_reg(va):
    patch = "\n".join(f"""        lea  eax, [esi + {{W{s:X}}}]
        mov  dword ptr [edx + {s:#x}], eax""" for s in WRAPPED)
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [esi + {{FACELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {FA_CREATE:#x}
        mov  edi, eax
        lea  eax, [edi + 8]
        lea  edx, [esi + {{NAME}}]
        call {LSTRASG:#x}
        mov  dword ptr [edi + 0x10], {SPELL_ID}
        mov  dword ptr [edi + 0x14], {MANA}
        mov  dword ptr [edi + 0x18], {RESEARCH}
        mov  dword ptr [edi + 0x1c], 0
        mov  byte ptr [edi + 0x20], {SPHERE}
        mov  byte ptr [edi + 0x21], {TIER}
        mov  byte ptr [edi + 0x23], {FAMILY}
        mov  byte ptr [edi + 0x34], {ATK}
        mov  byte ptr [edi + 0x35], {DMG}
        mov  word ptr [edi + 0x36], {TYPES:#x}
        mov  byte ptr [edi + 0x38], {SHOTS}
        mov  byte ptr [edi + 0x39], {RANGE:#x}
        mov  byte ptr [edi + 0x3a], {EXTRAS}
        mov  byte ptr [edi + 0x3c], 0
        mov  eax, {VMT_NEG + VMT_SLOTS:#x}
        call {GETMEM:#x}
        mov  edx, eax
        push esi
        push edi
        mov  esi, dword ptr [edi]
        sub  esi, {VMT_NEG:#x}
        mov  edi, edx
        mov  ecx, {(VMT_NEG + VMT_SLOTS) // 4:#x}
        cld
        rep movsd dword ptr es:[edi], dword ptr [esi]
        pop  edi
        pop  esi
        add  edx, {VMT_NEG:#x}
{patch}
        mov  dword ptr [edi], edx
        mov  edx, edi
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """
    fields = {"FACELL": FA_CELL, "NAME": ("TAIL", 8)}
    for s in WRAPPED:
        fields["W%X" % s] = A["w%X" % s]
    return pic(src, va, "esi", fields, ansistr(SPELL_NAME))


BUILDERS = [("count", c_count)] + [("w%X" % s, (lambda s: lambda va: c_wrap(va, s))(s)) for s in WRAPPED] \
    + [("reg", c_reg)]


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x400)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            A[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "layout"
    return blobs


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    for cell, vmt, name in ((FA_CELL, FA_VMT, b"TFlamingArrow"), (CO_CELL, CO_VMT, b"TCombatObject"),
                            (AU_CELL, AU_VMT, b"TAbstractUnit")):
        if u32(d, cell) != vmt or rb(u32(d, vmt - 0x20), len(name) + 1) != bytes([len(name)]) + name:
            sys.exit("ABORT: %s's VMT cell moved" % name.decode())
        if cell not in P.relocs_in(d, cell, cell + 4):
            sys.exit("ABORT: %s's self-pointer has no .reloc entry" % name.decode())
    if u32(d, FA_VMT - 0x20) - FA_VMT != VMT_SLOTS:
        sys.exit("ABORT: TFlamingArrow's VMT is not 0x9C long")
    if u32(d, FA_VMT + 0x20) != FA_CREATE:
        sys.exit("ABORT: TFlamingArrow's Create moved")
    for s, (_k, meth) in WRAPPED.items():
        if u32(d, FA_VMT + s) != meth:
            sys.exit("ABORT: TFlamingArrow VMT +%#x is %08X, not TCombatSpell's %08X"
                     % (s, u32(d, FA_VMT + s), meth))
    if rb(H_REG - 2, 2) != b"\x8b\xc3" or rb(H_REG, 1) != b"\xE8":
        sys.exit("ABORT: %08X is not `mov eax,ebx / call`" % H_REG)
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:                    # nobody else creates spell 139
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48) and d[i + 2] == 0x10 \
                    and struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))


def main():
    d = open(P.TARGET, "rb").read()
    checks(d)
    blobs = layout()
    rel = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
    hooks = [(H_REG, rel(H_REG, REGISTER_SPELL), rel(H_REG, A["reg"]))]
    print("  layout: %s" % ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_magic_missile -- Magic Missile (AoWEPACK)", hooks, blobs, SLOT, [])


if __name__ == "__main__":
    main()
