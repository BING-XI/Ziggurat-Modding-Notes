#!/usr/bin/env python
r"""
build_dispel_touch.py -- the Dispel Magic ability can touch an enemy in manual combat: the touch
lands when its ATK-vs-DEF roll hits, then each enchantment rolls its dispel chance as before.
AoWEPACK.dpl.  A vanilla defect; owner's ruling 2026-11-03 (hit roll only, auto-combat unchanged).

THE DEFECT (vanilla bytes)
    TDispelMagicAbility.CreateCA @0x5576D52C rolls the touch only on an enemy (sides differ):
    VMT +0x110 = TTouchAbility.CombatTouchRole @0x557681B0, and on a miss it clears the CA's
    enchantment list.  CombatTouchRole rolls ATK - DEF (HitRole), then GetTouchAttack (VMT +0x10C)
    vs RES.  Dispel Magic does not override GetTouchAttack, so it gets TTouchAbility's -10
    (0x557680CC, `mov al,0xF6`), and -10 jumps straight to the failure exit 0x55768229.  Every
    Dispel Magic touch on an enemy therefore failed, dispelled nothing and drew the touched unit's
    strike back (CombatTE.TCAbTouchMoveTE.LastMove, AoWTCPCK 0x40AB20).  build_command_bond.py's
    thrall roll (E2) was cleared by the same miss, so the ability could never take an enemy-held
    thrall in manual combat.  Auto-combat (TDispelMagicAbility.fcExecuteCombatCommand @0x5576D40C)
    makes no touch roll at all and was never affected.

THE FIX -- for ability 0x3C with touch attack -10 only, the RES stage is skipped
    R  0x557681F3  CombatTouchRole, `movsx eax,al / mov esi,eax` after GetTouchAttack (5 B; AL = the
                   touch attack, ESI = the ability, BL = the ATK-vs-DEF hit) -> jmp cave_role:
                   Dispel with -10 -> 0x5576822B (`mov eax,ebx`): the hit decides.  Else the two
                   displaced instructions and back to 0x557681F8.
    C  0x55768276  CombatTouchRoleProbability (battle AI and odds), `movsx eax,al / mov ebx,eax`
                   (5 B; EBX = the ability, [ESP] = P(hit)) -> jmp cave_cprob: Dispel with -10 ->
                   0x557682A3 (`fld [esp]`): P(hit) alone.  Else back to 0x5576827B.
    T  0x55768177  TouchRoleProbability (strategic estimate), same shape -> jmp cave_tprob:
                   Dispel with -10 -> 0x557681A7, else back to 0x5576817C.
    Every other ability is untouched, so the -10 sentinel keeps meaning "fails" for evil Turn
    Undead's hidden controller 0x88 (build_turnundead_evilcommand.py relies on it).

    The three sites sit directly after build_command_resroll.py's GetTouchAttack call retargets
    (0x557681ED, 0x55768270, 0x55768171, 6 B each) and before build_thaumaturgy.py's RES sites
    (0x55768205, 0x55768280, 0x55768181); none overlaps.  build_combatlog_dll.py's roll 2 hook
    (0x55768216) is simply not reached for Dispel, and its entry wrapper resets the roll-2 record
    to -1 first, so the log prints no RES roll.

RNG: P2 COMBAT RAW (HitRole's RandInt), no draw added or removed: the -10 branch never reached the
RES draw in vanilla either.  What follows a landed touch changes deterministically on every peer:
no strike back, so LastMove's synced re-anchor before CreateStrikeCA (0x40AB97) is not drawn.

Slot 0x558D1500-0x558D15FF, exclusive.  PIC: rel32 jumps only.  Surgical --undo.

Proved: --emulate (each cave: Dispel with -10 takes the new exit; Dispel with another attack and
another ability with -10 run the displaced code and return with the register set; stack and
callee-saved registers intact); --undo/--apply round trip byte-identical; build_relocfix.py
--audit 0; rng_audit.py --owners lists no new site; AoWz.exe
starts and stays up (launch_proof.py).

Unproven risk: the battle AI now sees non-zero odds for Dispel on an enemy and may aim it at
enemies' enchantments; its target value (GetDamageValue, 0x5576D2B8) does not read the odds.

    python build_scripts/build_dispel_touch.py            dry run + state
    python build_scripts/build_dispel_touch.py --emulate  run the caves under unicorn
    python build_scripts/build_dispel_touch.py --apply
    python build_scripts/build_dispel_touch.py --undo
    python build_scripts/build_dispel_touch.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run

DISPEL, NO_TOUCH = 0x3C, 0xF6        # ability id; GetTouchAttack's -10 as a byte
SLOT = (0x558D1500, 0x558D1600)
DISPLACED = {"esi": bytes.fromhex("0fbec08bf0"), "ebx": bytes.fromhex("0fbec08bd8")}

# name: (site, register holding the ability / receiving the touch attack, exit for Dispel,
#        resume, function lo, hi)
SITES = {
    "cave_role":  (0x557681F3, "esi", 0x5576822B, 0x557681F8, 0x557681B0, 0x55768234),
    "cave_cprob": (0x55768276, "ebx", 0x557682A3, 0x5576827B, 0x55768234, 0x557682AC),
    "cave_tprob": (0x55768177, "ebx", 0x557681A7, 0x5576817C, 0x55768130, 0x557681B0),
}
ORDER = ("cave_role", "cave_cprob", "cave_tprob")


def cave(name, va):
    _site, reg, out, back, _lo, _hi = SITES[name]
    return asm(f"""
        cmp  al, {NO_TOUCH:#x}
        jne  c_go
        cmp  dword ptr [{reg} + 0xc], {DISPEL:#x}
        jne  c_go
        jmp  {out:#x}
    c_go:
        movsx eax, al
        mov  {reg}, eax
        jmp  {back:#x}
    """, va)


CAVES = [(n, SLOT[0] + 0x20 * i, cave(n, SLOT[0] + 0x20 * i)) for i, n in enumerate(ORDER)]
CAVE_VA = {n: va for n, va, _b in CAVES}
HOOKS = [(SITES[n][0], DISPLACED[SITES[n][1]], jmp_to(SITES[n][0], CAVE_VA[n], 5)) for n in ORDER]
INTERIOR = [(SITES[n][0], SITES[n][0] + 5, SITES[n][4], SITES[n][5]) for n in ORDER]


def emulate():
    """Each cave under unicorn, rebased by 0x00EC0000: three inputs, the exit it takes and the
    register it leaves."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                                   UC_X86_REG_EBP, UC_X86_REG_ESP)
    DELTA = 0x00EC0000 - 0x00400000      # any 64 KB multiple; the caves hold no absolute
    REG = {"esi": UC_X86_REG_ESI, "ebx": UC_X86_REG_EBX}
    HEAP, STACK = 0x20000000, 0x30000000
    failures = []
    for name, va, blob in CAVES:
        _site, reg, out, back, _lo, _hi = SITES[name]
        for label, ab_id, attack, want_exit in (("Dispel, -10", DISPEL, -10, out),
                                                ("Dispel, attack 5", DISPEL, 5, back),
                                                ("ability 0x88, -10", 0x88, -10, back)):
            uc = Uc(UC_ARCH_X86, UC_MODE_32)
            for p in {(a + DELTA) & ~0xFFF for a in (va, out, back)}:
                uc.mem_map(p, 0x2000)
            uc.mem_map(HEAP, 0x1000)
            uc.mem_map(STACK - 0x1000, 0x1000)
            uc.mem_write(va + DELTA, blob)
            ability = HEAP + 0x100
            uc.mem_write(ability + 0xC, struct.pack("<I", ab_id))
            regs = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222,
                    UC_X86_REG_EDI: 0x33333333, UC_X86_REG_EBP: STACK - 0x100,
                    UC_X86_REG_ESP: STACK - 0x200}
            regs[REG[reg]] = ability
            for r, v in regs.items():
                uc.reg_write(r, v)
            uc.reg_write(UC_X86_REG_EAX, 0xABCDEF00 | (attack & 0xFF))
            exits = {out + DELTA: out, back + DELTA: back}
            got = []

            def on_code(u, addr, size, _ud):
                if addr in exits:
                    got.append(exits[addr])
                    u.emu_stop()
            uc.hook_add(UC_HOOK_CODE, on_code)
            uc.emu_start(va + DELTA, 0, count=50)
            ok = got == [want_exit]
            want_reg = ability if want_exit == out else attack & 0xFFFFFFFF
            ok = ok and uc.reg_read(REG[reg]) == want_reg
            for r, v in regs.items():
                if r != REG[reg] and uc.reg_read(r) != v:
                    ok = False
            print("  %-10s %-20s -> %s %s" % (name, label, "%08X" % got[0] if got else "none",
                                               "ok" if ok else "FAIL"))
            if not ok:
                failures.append("%s / %s" % (name, label))
    if failures:
        sys.exit("EMULATION FAILED: " + ", ".join(failures))
    print("all scenarios ok")


if __name__ == "__main__":
    if "--emulate" in sys.argv[1:]:
        emulate()
    else:
        run("build_dispel_touch", HOOKS, CAVES, SLOT, INTERIOR, sys.argv[1:])
