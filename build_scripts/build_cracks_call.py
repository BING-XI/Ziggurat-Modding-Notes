#!/usr/bin/env python
r"""
build_cracks_call.py -- the AoWEPACK half of Cracks Call (id 99), a Death/Earth tier-3 battle spell:
an irresistible strike of 15 + d15 physical damage on one enemy unit that is not flying, floating or
physically immune.  Manual-combat class and target refusal: build_cracks_call_tc.py.  Data:
build_cracks_call_pfs.py.  Owner's design 2026-11-03 (05-spells-added.md, "Death/Earth: Cracks Call").

THE SPELL  a TDeathRay instance (a plain TCombatSpell, Vaporize's kind: one enemy unit, one strike
  through TCombatSpell.CreateCA), registered at 0x557FA7B5 (Ooze's `call RegisterSpell`, the last
  direct one in RegisterCombatSpells, EBX = the control, replayed first).  Mana 9, research 240 (the
  dual tier-3 figure), upkeep 0, sphere 7 (dual; build_dual_sphere.py's TABLE row (99, DEATH,
  EARTH)), tier 3, caster family 1 (Evoker) at +0x23; damage types 0x0080 (Physical) at +0x36,
  1 shot, range 8 (the project's battle-spell range), +0x3A 1 (one target in auto-combat), side 2,
  +0x3C 0.  ATK 100 / DMG 26 at +0x34/+0x35 feed only the AI estimators (DMDCtoDV gives 22-24
  against DEF 0-60, the true mean being 23); the strike itself never reads them.
  Its RUN-TIME VMT copy (VMT-0x40..+0x9C; parent stays TCombatSpell):
    +0x78 CreateCA           cave_createca: FORCE_X := 2 around TCombatSpell.CreateCA, then 0
    +0x80 GetCombatDamageValue    0 for a refused target, else TCombatSpell's
    +0x84 GetCombatDamageValueEx  the out record zeroed for a refused target, else TCombatSpell's
                                  (TSpell.tcGetDamageValueEx forwards here: the battle AI's
                                  TCAI.CheckUnit skips a target valued 0)
    +0x98 fcGetDamageValueEx      the same (fcPrefetchCombatCommands skips a target valued 0)
  A refused target (cave_bad): the combat object answers Flying (0x01), Floating (0x3B) or Wind
  Walking (0xA5) through its VMT +0xA8, or its immunity types (+0x7C) hold Physical.  +0xA8 is
  TCombatUnit's, forwarding to the unit's +0x148 (build_airwater_ench.py's Q: Spectral Wings answer
  Flying, Mistform answers Floating), and in manual combat TTacticalCombatUnit's, where
  build_wotw_field_tc.py's g_air grounds a flyer inside Weight of the World's field -- a grounded
  flyer is a valid target.  Walls answer no to all three (TCombatObject's stubs).
THE STRIKE  TCombatSpell.CreateCA -> TDamageCA.GenerateEx -> the target's ExecuteDamageRoleEx, whose
  core roll is forced:
    X   0x55726AC8  TCombatObject.ExecuteDamageRoleEx's `call AoWE.ExecuteDamageRole` (5 B) -> call
        cave_force: FORCE_X (BSS byte 0x558FAEF6) zero -> the vanilla roll, EAX/EDX untouched.
        Set -> cleared, and the roll returns 0 for a refused target (EBX = the object), else
        16 + RandInt(15) = 15 + d15, with no to-hit roll.  build_combatlog_dll.py's recorded roll
        (SCRATCH_R 0x558FA810) is set to -1, so its line says "hits", never "CRITS" or "fumble".
  Everything around the roll is the generic handler's: full Physical Immunity returns 0 before the
  roll (no draw), then Embrittled / Spectral Wings / the Weaknesses (x1.5) and the Physical
  Protection halve, Mirror Image (spells pass), Mistform's absorb, Lucky, Asleep's wake.  The
  damage lands in the CA at Generate time, so the battle replay shows the rolled number.
RNG  P2 COMBAT RAW: the draw replaces the core roll's own RandInt(20) inside
  ExecuteDamageRoleEx (RAW list), reached from CreateCA straight after the tactical re-anchor
  (TCAbRangedTE.Execute 0x0040C358) or inside auto-resolve.  At most one draw per strike, as vanilla:
  none for a fully immune or a refused target.
Slot 0x558D3000-0x558D33FF, exclusive.  BSS 0x558FAEF6.  PIC.  Surgical --undo.  The registration
runs at package init: proved only by launching the exe.

    python build_scripts/build_cracks_call.py            dry run + state
    python build_scripts/build_cracks_call.py --apply
    python build_scripts/build_cracks_call.py --undo
    python build_scripts/build_cracks_call.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 99, "Cracks Call"
MANA, RESEARCH, SPHERE, TIER, FAMILY = 9, 240, 7, 3, 1
ATK, DMG, TYPES, SHOTS, RANGE = 100, 26, 0x0080, 1, 8
FLAT, DIE = 15, 15                       # damage = FLAT + 1 + RandInt(DIE): 16..30
AIR_IDS = (0x01, 0x3B, 0xA5)             # Flying, Floating, Wind Walking
PHYS = 0x80
SLOT = (0x558D3000, 0x558D3400)
FORCE_X = 0x558FAEF6                     # BSS byte: 2 while CreateCA builds a Cracks Call strike
SCRATCH_R = 0x558FA810                   # build_combatlog_dll.py's recorded roll (-1 = none)
REGISTER_SPELL, LSTRASG, GETMEM, RANDINT = 0x55779B40, 0x55701150, 0x55701008, 0x55701080
DEATHRAY_CELL, DEATHRAY_CREATE, DEATHRAY_VMT = 0x557F46A0, 0x557F82B0, 0x557F46E0
CREATECA, VAL, VALEX, FCVAL = 0x557F72C0, 0x557F7268, 0x557F7324, 0x557F7464
CORE_ROLL = 0x55725EAC                   # AoWE.ExecuteDamageRole (EAX = M, EDX = d)
VMT_NEG, VMT_SLOTS = 0x40, 0x9C
H_REG = 0x557FA7B5
H_ROLL = 0x55726AC8
A = {}


def c_bad(va):
    """EAX = a combat object (or nil) -> EAX = 1 when Cracks Call refuses it, else 0.  Keeps EBX,
    ESI, EDI, EBP."""
    tests = "".join(f"""
        mov  eax, ebx
        mov  edx, {ab:#x}
        mov  ecx, dword ptr [ebx]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  b_yes
""" for ab in AIR_IDS)
    return asm(f"""
        push ebx
        mov  ebx, eax
        test ebx, ebx
        je   b_yes
{tests}
        mov  eax, ebx
        mov  ecx, dword ptr [ebx]
        call dword ptr [ecx + 0x7c]
        test al, {PHYS:#x}
        jne  b_yes
        xor  eax, eax
        pop  ebx
        ret
    b_yes:
        mov  eax, 1
        pop  ebx
        ret
    """, va)


def c_force(va):
    src = f"""
        push eax
        {{ANC}}
        movzx eax, byte ptr [ecx + {{FX}}]
        test eax, eax
        jne  f_on
        pop  eax
        jmp  {CORE_ROLL:#x}
    f_on:
        mov  byte ptr [ecx + {{FX}}], 0
        mov  dword ptr [ecx + {{SR}}], -1
        pop  eax
        mov  eax, ebx
        call {A['bad']:#x}
        test al, al
        jne  f_zero
        mov  eax, {DIE}
        call {RANDINT:#x}
        add  eax, {FLAT + 1}
        ret
    f_zero:
        xor  eax, eax
        ret
    """
    return pic(src, va, "ecx", {"FX": FORCE_X, "SR": SCRATCH_R})


def c_createca(va):
    src = f"""
        push ebx
        {{ANC}}
        mov  byte ptr [ebx + {{FX}}], 2
        push dword ptr [esp + 8]
        call {CREATECA:#x}
        mov  byte ptr [ebx + {{FX}}], 0
        pop  ebx
        ret  4
    """
    return pic(src, va, "ebx", {"FX": FORCE_X})


def c_gate(target, popn, out_at):
    """A value method (EAX spell, EDX, ECX target): a refused target gets 0 (popn == 0) or its out
    record [esp+out_at] zeroed; anything else goes on to TCombatSpell's own method."""
    def b(va):
        if popn == 0:
            zero = """
        xor  eax, eax
        ret
"""
        else:
            zero = f"""
        push edi
        mov  edi, dword ptr [esp + {out_at + 4:#x}]
        xor  eax, eax
        mov  dword ptr [edi], eax
        mov  dword ptr [edi + 4], eax
        mov  dword ptr [edi + 8], eax
        mov  dword ptr [edi + 0xc], eax
        mov  dword ptr [edi + 0x10], eax
        pop  edi
        ret  {popn:#x}
"""
        return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, ecx
        call {A['bad']:#x}
        test al, al
        pop  ecx
        pop  edx
        pop  eax
        jne  g_zero
        jmp  {target:#x}
    g_zero:
{zero}
        """, va)
    return b


def c_reg(va):
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [esi + {{DRCELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {DEATHRAY_CREATE:#x}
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
        mov  byte ptr [edi + 0x39], {RANGE}
        mov  byte ptr [edi + 0x3a], 1
        mov  byte ptr [edi + 0x3b], 2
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
        lea  eax, [esi + {{CCA}}]
        mov  dword ptr [edx + 0x78], eax
        lea  eax, [esi + {{VAL}}]
        mov  dword ptr [edx + 0x80], eax
        lea  eax, [esi + {{VALEX}}]
        mov  dword ptr [edx + 0x84], eax
        lea  eax, [esi + {{FCVAL}}]
        mov  dword ptr [edx + 0x98], eax
        mov  dword ptr [edi], edx
        mov  edx, edi
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "esi", {"DRCELL": DEATHRAY_CELL, "CCA": A["createca"], "VAL": A["val"],
                                "VALEX": A["valex"], "FCVAL": A["fcval"],
                                "NAME": ("TAIL", 8)}, ansistr(SPELL_NAME))


BUILDERS = [("bad", c_bad), ("force", c_force), ("createca", c_createca),
            ("val", c_gate(VAL, 0, 0)), ("valex", c_gate(VALEX, 4, 4)),
            ("fcval", c_gate(FCVAL, 8, 4)), ("reg", c_reg)]


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x300)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            A[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def checks(d):
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    if u(DEATHRAY_CELL) != DEATHRAY_VMT or u(DEATHRAY_VMT - 0x20) - DEATHRAY_VMT != VMT_SLOTS:
        sys.exit("ABORT: TDeathRay's class cell or VMT size moved")
    for off, want in ((0x78, CREATECA), (0x80, VAL), (0x84, VALEX), (0x98, FCVAL)):
        if u(DEATHRAY_VMT + off) != want:
            sys.exit("ABORT: TDeathRay's VMT +%#x is not TCombatSpell's method" % off)
    if rb(H_REG - 2, 2) != b"\x8b\xc3":
        sys.exit("ABORT: `mov eax,ebx` is not before %08X" % H_REG)
    if rb(H_ROLL - 3, 3) != b"\x8b\x45\xf8":
        sys.exit("ABORT: `mov eax,[ebp-8]` is not before %08X" % H_ROLL)
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else creates spell 99
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48) and d[i + 2] == 0x10 \
                    and struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    rel = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
    hooks = [(H_REG, rel(H_REG, REGISTER_SPELL), rel(H_REG, A["reg"])),
             (H_ROLL, rel(H_ROLL, CORE_ROLL), rel(H_ROLL, A["force"]))]
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_cracks_call -- Cracks Call (AoWEPACK)", hooks, blobs, SLOT, [])


if __name__ == "__main__":
    main()
