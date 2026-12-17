#!/usr/bin/env python
r"""
build_lethargy_rounds_range.py -- Lethargy (spell 110, status 0x84) lasts 3 combat rounds and has
range 4 (owner, 2026-11-03) and power 15 (owner, 2026-11-21).  AoWEPACK.dpl.  Was: the whole
battle, range 12, power 18.  The effects are build_lethargy.py's; this script only bounds them.

DURATION -- Entangle's timer, on Lethargy
    0x84 is a TSlowEnchantmentAbility, a unit enchantment whose GetDurationMode (VMT +0x10C) is
    TUnitEnchantmentAbility's 0 (no timer); its own CombatDone removed it at battle end.
    TEntangledAbility, the same family and the same CreateEnchantment override, answers mode 2
    (combat turns) and GetTotalDuration (+0x118) 2.  Lethargy now answers 2 and 3:
        Expand @0x55765894 puts GetTotalDuration in data[+0xE] when the status lands;
        TUnitEnchantmentAbility.NewCombatTurn @0x55765AAC, which TNewCombatTurnCA.Execute runs on
        every combat object at every turn change, decrements it when the starting side CL equals
        data[+0xF] and removes the status at 0.
    data[+0xF] is the tick player, a combat player index ([obj+0x45]; TCombat.NewTurn @0x5572743C
    stamps the same index into the turn action, and TFastCombat's VMT uses that NewTurn too).
    TUnitEnchantmentAbilityData.Create sets it 0xFF, which no player matches, so it must be
    written: Entangle writes the caster's [obj+0x45] in TEntangleSpellCA.Execute (0x557F8A5B);
    cave_tick does the same in TSlowCA.Execute, which reaches 0x557F886D only when the status was
    newly added.  Cast in the caster's turn T, the count drops at the caster's
    turns T+1, T+2 and T+3 and the status goes at the start of T+3: the target spends 3 of its own
    turns lethargic.  A re-cast on a lethargic unit fizzles (build_embrittle.py's cave_createca), so
    the count is never refreshed.  The unit card reads "(n/3 turns)" (GetName's mode-2 branch,
    DurationCombatTurnRStr), and build_combatlog_ticks.py's hook on the expiry call (0x55765AFC)
    logs "is no longer Lethargy".  The halved movement and the strike roll test the status, so
    they end with it; CombatDone still removes it if the battle ends first.
RANGE
    TSlow.Create @0x557F8890 writes [spell+0x39] = 12 (0x557F8905).  Embrittle (spell 109,
    build_embrittle.py) is built from the same constructor and keeps that 12, so the constructor
    is not touched: RegisterCombatSpells' call of it for Slow is retargeted to cave_reg, which
    calls it and writes 4.
POWER
    TSlow.Create writes [spell+0x34] = 18 (0x557F88EF; vanilla 9, doubled by build_statdouble.py).
    TSlow.CreateCA rolls HitRole(power - target RES), the live clamp(50 + 5d, 10, 90) %.
    cave_reg writes 15 after the constructor, so the constructor's 18 stays as build_statdouble.py
    left it.  Embrittle sets its own (build_embrittle.py SPELL_POWER, also 15).  Not serialised:
    TSpell.ReadWrite skips it.  build_lethargy.py's AI value reads [spell+0x34], so it follows.

SITES
    0x557B9804  TSlowEnchantmentAbility VMT +0x10C GetDurationMode  0x55765A28 -> cave_mode
    0x557B9810  TSlowEnchantmentAbility VMT +0x118 GetTotalDuration 0x55765A4C -> cave_total
                (.reloc kept: each new value is another address in this image)
                Both caves answer for id [self+0xC] == 0x84 only; Embrittled 0xB2, the class's
                other instance, jumps to the original.
    0x557F886D  TSlowCA.Execute `mov ebx,[eax+0x10] / xor edx,edx` (5 B) -> call cave_tick:
                the displaced bytes, and for data id 0x84 data[+0xF] := caster [esi+0x45].
                EAX = the ability data (build_lethargy.py's cave_cur at 0x557F8868 returns it here),
                ESI = the caster (FindID([CA+0xC]) at 0x557F884A), as in Entangle's.
    0x557FA66A  RegisterCombatSpells `call TSlow.Create` -> call cave_reg (package init).
                cave_reg grew by one `mov byte [eax+0x34]` on 2026-11-21; it is the slot's last
                cave and the slot is exclusive, so --apply rewrites it in place.

RNG: none.  Slot 0x558D0C00-0x558D0CFF, exclusive.  PIC (rel32 only).  Surgical --undo.
cave_reg runs at package init: proved only by launching the exe.
COUPLINGS: three adjacent hooks in TSlowCA.Execute -- build_embrittle.py 0x557F8863 (5 B),
build_lethargy.py 0x557F8868 (5 B), this script 0x557F886D (5 B); none overlaps.

    python build_scripts/build_lethargy_rounds_range.py            dry run + state
    python build_scripts/build_lethargy_rounds_range.py --apply
    python build_scripts/build_lethargy_rounds_range.py --undo
    python build_scripts/build_lethargy_rounds_range.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run

LETHARGY, MODE, DURATION, RANGE, POWER = 0x84, 2, 3, 4, 15
SLOT = (0x558D0C00, 0x558D0D00)
CAVE_MODE, CAVE_TOTAL, CAVE_TICK, CAVE_REG = 0x558D0C00, 0x558D0C20, 0x558D0C40, 0x558D0C60

SLOWENCH_VMT = 0x557B96F8
S_MODE, S_TOTAL = SLOWENCH_VMT + 0x10C, SLOWENCH_VMT + 0x118
MODE_ORIG, TOTAL_ORIG = 0x55765A28, 0x55765A4C      # TUnitEnchantmentAbility's
TICK_SITE, TICK_VAN = 0x557F886D, bytes.fromhex("8b581033d2")
EXEC_LO, EXEC_HI = 0x557F8818, 0x557F888D           # TSlowCA.Execute
REG_SITE, TSLOW_CREATE = 0x557FA66A, 0x557F8890
RANGE_IMM = 0x557F8905                              # TSlow.Create `mov byte [eax+5],0xC` (12)


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


BLOB_MODE = asm(f"""
    cmp  dword ptr [eax + 0xc], {LETHARGY:#x}
    jne  {MODE_ORIG:#x}
    mov  eax, {MODE}
    ret
""", CAVE_MODE)
BLOB_TOTAL = asm(f"""
    cmp  dword ptr [eax + 0xc], {LETHARGY:#x}
    jne  {TOTAL_ORIG:#x}
    mov  eax, {DURATION}
    ret
""", CAVE_TOTAL)
BLOB_TICK = asm(f"""
    mov  ebx, dword ptr [eax + 0x10]
    cmp  word ptr [eax + 0xc], {LETHARGY:#x}
    jne  out
    mov  dl, byte ptr [esi + 0x45]
    mov  byte ptr [eax + 0xf], dl
out:
    xor  edx, edx
    ret
""", CAVE_TICK)
BLOB_REG = asm(f"""
    call {TSLOW_CREATE:#x}
    mov  byte ptr [eax + 0x39], {RANGE}
    mov  byte ptr [eax + 0x34], {POWER}
    ret
""", CAVE_REG)


def checks(d):
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    p = P.va2off(d, u(SLOWENCH_VMT - 0x20))
    if u(SLOWENCH_VMT - 0x40) != SLOWENCH_VMT or d[p + 1:p + 1 + d[p]] != b"TSlowEnchantmentAbility":
        sys.exit("ABORT: TSlowEnchantmentAbility's VMT moved")
    o = P.va2off(d, RANGE_IMM)
    if d[o:o + 3] != bytes.fromhex("c64005"):
        sys.exit("ABORT: %08X is no longer TSlow.Create's `mov byte [eax+5],imm`" % RANGE_IMM)
    rng = d[o + 3]
    o = P.va2off(d, REG_SITE - 5)
    if d[o:o + 5] != bytes.fromhex("a1c04d7f55"):
        sys.exit("ABORT: %08X is not preceded by `mov eax,[TSlow classref]`" % REG_SITE)
    print("  TSlow.Create range %d (Embrittle's); Slow's registration at %08X" % (rng, REG_SITE))


def main():
    d = open(P.TARGET, "rb").read()
    checks(d)
    pk = lambda v: struct.pack("<I", v)
    hooks = [(S_MODE, pk(MODE_ORIG), pk(CAVE_MODE)),
             (S_TOTAL, pk(TOTAL_ORIG), pk(CAVE_TOTAL)),
             (TICK_SITE, TICK_VAN, call_to(TICK_SITE, CAVE_TICK)),
             (REG_SITE, call_to(REG_SITE, TSLOW_CREATE), call_to(REG_SITE, CAVE_REG))]
    caves = [("cave_mode", CAVE_MODE, BLOB_MODE), ("cave_total", CAVE_TOTAL, BLOB_TOTAL),
             ("cave_tick", CAVE_TICK, BLOB_TICK), ("cave_reg", CAVE_REG, BLOB_REG)]
    run("build_lethargy_rounds_range -- Lethargy: 3 combat rounds, range 4, power 15 (AoWEPACK)",
        hooks, caves, SLOT, [(TICK_SITE, TICK_SITE + 5, EXEC_LO, EXEC_HI)],
        reloc_ok=(S_MODE, S_TOTAL))


if __name__ == "__main__":
    main()
