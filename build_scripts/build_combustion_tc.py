#!/usr/bin/env python
r"""
build_combustion_tc.py -- the AoWTCPCK half of Spontaneous Combustion (id 135).  AoWEPACK half:
build_combustion.py.  Data: build_combustion_pfs.py.  Owner's design: 05-spells-added.md,
"Air/Fire: Spontaneous Combustion -- agreed design".

SPONTANEOUS COMBUSTION rides High Prayer's class, as Taint the Flame does (build_deathfire_tc.py):
  SpellTypes 0x25, instant and without a target; NewFrame kind 0x25 spawns sparkles on the units it
  keeps, then one kind-0x26 aura per kept unit, whose landing applies the spell's CA
  (build_combustion.py's CreateCA: Burning on a unit that can catch fire).
  - SpellTypes[135] = 0x25.
  Every hook below sits on an instruction no other script holds, ahead of the hooks of
  build_wotw_tc.py, build_deathfire_tc.py, build_lethe_tc.py, build_mist_tc.py and
  build_vafur_flames_tc.py on the same paths, and handles 135 alone; every other spell runs the
  displaced bytes and goes on as before.
  N   0x0040F0C4  NextStrike's kind test (5 B `sub eax,0x1f / je 0x40F0D3`, where
      build_threads_tc.py's alias resumes) -> jmp cave_n: for a spell TE (kind 0x34) of spell 135,
      High Prayer's case 0x66 at 0x0040F13F (puts the caster in [fx+0x2C]; without it the aura
      loop faults).  Else on to 0x0040F0C9 (build_wotw_tc.py's hook).
  F1  0x0042DD27  the sparkle loop's `mov eax,[eax+0xE4]` (6 B, on the path of live units) ->
      jmp cave_f1: for 135 ([fx+0x14] = 0x34, [fx+0x18] = 135) the unit is kept (0x0042DD4A) when it
      can catch fire, else skipped (0x0042DE2C), either side, so the loop never reaches
      build_mist_tc.py's call at 0x0042DD33 or build_deathfire_tc.py's filter at 0x0042DD38.
  F2  0x0042DEBE  the aura loop's (6 B) -> jmp cave_f2: the same test, keep 0x0042DEE1, skip
      0x0042DFC7.
  AI  0x00415C25  TCAI.CheckUnit's mana gate `jg 0x4164C8` (6 B, where build_threads_tc.py's ai
      cave resumes) -> jmp cave_ai: the gate, then spell 135 goes straight to Sacred Wrath's case
      0x7D at 0x004163EB (EvalAll over the three unit groups: enemies minus own side), as
      build_deathfire_tc.py maps Taint.  build_combustion.py's value overrides make a unit that
      cannot catch fire worth 0.
  Can catch fire (the same test as build_combustion.py's, through the AoWEPACK objects' VMTs): not
  Magic Immune (0x06), not Burning (0x7F), not Liquid Body (0xBA), each item-aware (combat VMT
  +0xA8), and the unit's immunity mask (TAbstractUnit +0xEC) without the fire bit.  The loops
  already pass only live combat units.
Randomness: none.
Slot 0x00451000-0x004517FF, exclusive.  PIC (the package rebases).  Surgical --undo.

    python build_scripts/build_combustion_tc.py            dry run + state
    python build_scripts/build_combustion_tc.py --apply
    python build_scripts/build_combustion_tc.py --undo
    python build_scripts/build_combustion_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, run

COMBUSTION = 135
SLOT = (0x00451000, 0x00451800)
import spelltypes                                  # noqa: E402
SPELLTYPES = spelltypes.table_va()
HIGH_PRAYER_CLASS = 0x25
MAGIC_IMMUNITY, BURNING, LIQUID_BODY, FIRE_BIT = 0x06, 0x7F, 0xBA, 0x01
GETOBJECTS = 0x00402634                  # thunk: AoWE.TCombatData.GetObjects
SPELL_TE = 0x34

SITES = {   # name: (va, vanilla bytes, resume)
    "n":  (0x0040F0C4, "83e81f740a", 0x0040F0C9),
    "f1": (0x0042DD27, "8b80e4000000", 0x0042DD2D),
    "f2": (0x0042DEBE, "8b80e4000000", 0x0042DEC4),
    "ai": (0x00415C25, "0f8f9d080000", 0x00415C2B),
}
N_KIND1F, N_CASE66 = 0x0040F0D3, 0x0040F13F
F1_KEEP, F1_SKIP, F2_KEEP, F2_SKIP = 0x0042DD4A, 0x0042DE2C, 0x0042DEE1, 0x0042DFC7
AI_TAIL, AI_CASE7D = 0x004164C8, 0x004163EB
B = {}


def c_burnable(va):
    """eax = combat object -> eax 1 when it can catch fire."""
    return asm(f"""
        push ebx
        mov  ebx, eax
        test ebx, ebx
        je   b_no
        mov  eax, ebx
        mov  edx, {MAGIC_IMMUNITY:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  b_no
        mov  eax, ebx
        mov  edx, {BURNING:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  b_no
        mov  eax, ebx
        mov  edx, {LIQUID_BODY:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  b_no
        mov  eax, dword ptr [ebx + 0x4c]
        test eax, eax
        je   b_no
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xec]
        test al, {FIRE_BIT:#x}
        jne  b_no
        mov  eax, 1
        pop  ebx
        ret
    b_no:
        xor  eax, eax
        pop  ebx
        ret
    """, va)


def c_n(va):
    return asm(f"""
        sub  eax, 0x1f
        je   {N_KIND1F:#x}
        cmp  eax, {SPELL_TE - 0x1f:#x}
        jne  n_on
        push edx
        mov  edx, dword ptr [ebp - 4]
        cmp  dword ptr [edx + 0x18], {COMBUSTION}
        pop  edx
        jne  n_on
        jmp  {N_CASE66:#x}
    n_on:
        jmp  {SITES['n'][2]:#x}
    """, va)


def c_filter(va, site, keep, skip):
    """eax = the combat map ([0x46C064]); [ebp-8] = the effect, [ebp-0x10] = the loop index."""
    return asm(f"""
        mov  eax, dword ptr [eax + 0xe4]
        mov  edx, dword ptr [ebp - 8]
        cmp  dword ptr [edx + 0x14], {SPELL_TE:#x}
        jne  f_on
        cmp  dword ptr [edx + 0x18], {COMBUSTION}
        jne  f_on
        mov  eax, dword ptr [eax + 0xc]
        mov  edx, dword ptr [ebp - 0x10]
        call {GETOBJECTS:#x}
        call {B['burnable']:#x}
        test eax, eax
        je   {skip:#x}
        jmp  {keep:#x}
    f_on:
        jmp  {SITES[site][2]:#x}
    """, va)


def c_ai(va):
    return asm(f"""
        jg   {AI_TAIL:#x}
        cmp  dword ptr [ebp - 0x60], {COMBUSTION}
        je   a_ours
        jmp  {SITES['ai'][2]:#x}
    a_ours:
        jmp  {AI_CASE7D:#x}
    """, va)


BUILDERS = [
    ("burnable", c_burnable), ("n", c_n),
    ("f1", lambda va: c_filter(va, "f1", F1_KEEP, F1_SKIP)),
    ("f2", lambda va: c_filter(va, "f2", F2_KEEP, F2_SKIP)),
    ("ai", c_ai),
]


def layout():
    for name, _b in BUILDERS:
        B.setdefault(name, SLOT[0])
    for _ in range(2):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            B[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def checks(d):
    rb = lambda va, n: d[P.va2off(d, va):P.va2off(d, va) + n]
    u8 = lambda va: rb(va, 1)[0]
    u32 = lambda va: struct.unpack("<I", rb(va, 4))[0]
    for va, want, what in ((N_CASE66, "8b45fc8b40108b55f089422c", "High Prayer's NextStrike case"),
                           (N_KIND1F, "8b45f033d289502c", "NextStrike's kind-0x1F case"),
                           (AI_CASE7D, "8b4510508b45a050", "Sacred Wrath's AI case"),
                           (F1_KEEP, "b21f", "the sparkle loop's keep path"),
                           (F2_KEEP, "b226", "the aura loop's keep path"),
                           (0x0042DD22, "a164c04600", "the sparkle loop's map load"),
                           (0x0042DEB9, "a164c04600", "the aura loop's map load")):
        if rb(va, len(want) // 2).hex() != want:
            sys.exit("ABORT: %s is not at %08X" % (what, va))
    if u32(0x0040F11E + 4 * u8(0x0040F0FF + 0x66 - 0x64)) != N_CASE66:
        sys.exit("ABORT: NextStrike's table no longer sends 0x66 to %08X" % N_CASE66)
    if u32(0x00415C64 + 4 * u8(0x00415C47 + 0x7D - 0x64)) != AI_CASE7D:
        sys.exit("ABORT: CheckUnit's table no longer sends 0x7D to %08X" % AI_CASE7D)
    if u8(SPELLTYPES + 0x66) != HIGH_PRAYER_CLASS:
        sys.exit("ABORT: High Prayer's SpellTypes entry is not 0x25")


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    hooks = []
    for name, (va, van, _go) in SITES.items():
        van = bytes.fromhex(van)
        hooks.append((va, van, b"\xE9" + struct.pack("<i", B[name] - (va + 5)) + b"\x90" * (len(van) - 5)))
    hooks.append((SPELLTYPES + COMBUSTION, b"\x00", bytes([HIGH_PRAYER_CLASS])))
    from build_wotw_tc import interior_jumps
    bad = interior_jumps(d, [(va, va + len(bytes.fromhex(v))) for va, v, _g in SITES.values()])
    if bad:
        sys.exit("ABORT: jumps into a hook's interior: " + ", ".join("%08X->%08X" % x for x in bad))
    print("  interior sweep: no branch lands inside a displaced range")
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in B.items()))
    run("build_combustion_tc -- Spontaneous Combustion (AoWTCPCK)", hooks, blobs, SLOT, [])


if __name__ == "__main__":
    main()
