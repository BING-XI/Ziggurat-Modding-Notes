#!/usr/bin/env python
r"""
build_hero_battle_xp.py -- heroes gain 25% of their side's battle XP per Leadership level.
AoWEPACK.dpl.  Owner's design, 2026-12-16; retuned the same day.

THE RULE
    Each hero on a side that fought in the battle gains 25% of that side's gross battle XP per
    level of their own Leadership: 0% at level 0, 25/50/75/100% at I/II/III/IV.  The XP is not
    divided among heroes -- every hero with Leadership earns their own share -- and there is no
    25% pool.  The gross is all XP the side's units actually gained in the battle, both sides, win
    or lose.  The hero's normal XP and the fame calculation are untouched; the share is additional
    and is paid after the fame calculation, directly into the hero's strategic XP.  AI heroes are
    paid too.

    Integer arithmetic, one floor per hero:
        hero_xp = gross_side * L / 4
    L is the hero's own/inherent Leadership level, clamped to 0..4.  At L = IV the hero gets 100%
    of the gross; at L = 0, none.

LEADERSHIP SOURCE
    THero.GetInherentAbilityLevel (VMT +0xBC), ability id 0x2E.  This is the hero's own level, not
    the effective +0x144 that includes a borrowed Leadership aura.  "Their Leadership level" is
    read as their own; if the borrowed aura should count, set LEADERSHIP_SLOT to 0x144 and
    re-apply.

HEROES AND SIDES
    A hero is a TCombatUnit whose strategic unit [obj+0x4C] passes IsClass(THero), which covers
    TLeader.  Sides come from TCombatObject.GetSide; only 0 and 1 are paid.  The XP source is the
    side's whole battle gross (all allied units that fought, including the hero); every hero on
    that side that is in the battle is a recipient, including allied players' heroes, and they do
    not divide one pool.  Both sides pay, with no winner test.  The list is every hero still in
    the battle's TCombatData at Finalize -- dead heroes are not filtered out.  There is no
    player-type test, so AI heroes are included.  The ATK/DEF part of Leadership remains
    stack-only; this XP share is side-wide.

HOW THE GROSS IS MEASURED
    Hook 0x55725509, the `call [ecx+0x160]` (strategic unit SetExperience) inside
    TCombatUnit.SetExperience 0x55725504, which is build_fame.py's entry-cave resume target.
    C_SETXP performs that call itself between two GetExperience (+0x15C) reads, so the gain is the
    actual post-clamp gain.  It finds the side by matching the strategic unit in the current map
    battle's TCombatData: map[0x558FA040]+0x120 -> [combat+0xC] -> GetCount/GetObjects, then
    IsClass(TCombatUnit), [obj+0x4C] == strategic, GetSide(obj).  That is the same current-battle
    gate build_fame applies through the combat unit's owning combat, except it is keyed on the
    strategic object: a non-map combat that reused the same strategic object would be counted.

    The two gross totals live in BSS 0x558FA240 (side 0) and 0x558FA244 (side 1), cleared at the
    end of each Finalize.  They are not saved fields and are not part of the save format.

PAYMENT
    Hook 0x55727E87, the two instructions after build_fame.py's Finalize hook 0x55727E81 and its
    cave's resume target.  C_FINAL scans the same TCombatData once: each TCombatUnit whose
    strategic unit is a THero/TLeader is paid its own share.  It reads the hero's own Leadership
    through its VMT+0xBC, clamps it to 0..4, skips 0, computes floor(gross_side * L / 4), and
    *adds* that to the hero's current XP: GetExperience (VMT +0x15C), plus the share, then
    SetExperience (VMT +0x160).  Both BSS totals are zeroed afterwards.  The displaced bytes
    `mov eax,[eax+0x2C]; mov ebx,[eax+8]` are re-executed and the code resumes at 0x55727E8D.

    The hero SetExperience calls here do not pass through TCombatUnit.SetExperience, so the share
    is not counted as gross and does not feed the fame balance.  No RNG is used or affected.

LEADERSHIP CARD
    The in-game card is Ability.pfs record 56, owned by build_pfs_typos.py.  It reads:
        "Other units in the party gain +1 Attack and +1 Defense per level. The hero also gains
        25% of their side's battle XP per Leadership level."
    This script does not own that text; the PFS row is a separate undo.  The four hand-written
    manual passages were not changed for this XP sentence.

HOOKS AND build_fame.py
    build_fame.py keeps the entry hooks at 0x55725504 and 0x55727E81 and their caves.  This script
    owns only the two resume sites.  With or without build_fame applied, the original or fame-cave
    flow reaches them because build_fame's caves end by jumping to 0x55725509 and 0x55727E87.  If
    those cave tails are re-pointed, this feature must be re-pointed too.  This script's --undo
    restores only its two sites and leaves build_fame intact.

CAVE / BSS OWNERSHIP
    Cave slot 0x558B0400..0x558B0FFF, exclusive.  C_SETXP 0x558B0400 (237 B), C_FINAL 0x558B0800
    (322 B).  BSS 0x558FA240..0x558FA247 (the two gross dwords).  PIC: call/pop deltas for the
    map, BSS and class VMTs; rel32 for the engine calls.  No .reloc, no save change.

UNDO
    --undo restores the 6 original bytes at 0x55725509 (`ff 91 60 01 00 00`, the strategic call)
    and the 6 at 0x55727E87 (`8b 40 2c 8b 58 08`), and zeroes the cave slot.  build_fame.py's hooks
    and caves are untouched.  The Leadership card text is owned by build_pfs_typos.py and is
    reverted separately.

BUG FOUND IN GAME (Broken Bow turn 30, 2026-12-17)
    THero.SetExperience (VMT +0x160) is an absolute setter, not an add: it does
    `mov [hero+0x48], edx` and then clamps.  The first pass and the retuned rule called it with
    the share alone, so after a battle the hero's raw XP was replaced by that battle's share (the
    reported leader ended with 6 XP).  Fixed by GetExperience (+0x15C), adding the share, then
    setting.  A save written by the broken build keeps the overwritten value; the save's level
    cache (THero tag 0x16) is the last level the engine computed and is the best anchor for a
    repair, not the lost XP itself.

UNPROVEN / ASSUMPTIONS
    * Inherent (own) Leadership is assumed; the effective +0x144 (borrowed aura) is the alternative.
    * Dead heroes are counted if the engine still has their combat unit in TCombatData.
    * The gross is in BSS, so a mid-battle save/reload does not carry it.  A process restart starts
      it at zero.
    * A non-map combat that reused the map's strategic object would count as gross.
"""
from aowepack_patch import asm, jmp_to, run

# ---- engine addresses -------------------------------------------------------------------------
MAP = 0x558FA040                 # AoWE.AoWHSMap
GROSS = 0x558FA240               # BSS: side 0 gross at +0, side 1 gross at +4
VMT_COMBATUNIT = 0x55715A94      # the TCombatUnit VMT itself (cell 0x55715A54 holds it)
VMT_HERO = 0x55711FEC            # THero VMT (TLeader inherits it)
ISCLASS = 0x557010C0             # System.@IsClass: eax obj, edx classref -> al
GETSIDE = 0x55726660             # TCombatObject.GetSide: eax obj -> al
TCD_COUNT = 0x55728BEC          # TCombatData.GetCount: eax data -> eax
TCD_GET = 0x55728BF8            # TCombatData.GetObjects: eax data, edx i -> eax
LEADERSHIP_ID = 0x2E
LEADERSHIP_SLOT = 0xBC           # THero.GetInherentAbilityLevel; +0x144 is the effective level
XP_PCT_PER_LEVEL = 25            # % of the side's gross battle XP per Leadership level
XP_DENOM = 100 // XP_PCT_PER_LEVEL   # 100 / 25 = 4

# ---- hook sites -------------------------------------------------------------------------------
H_SETXP_CALL, SETXP_OLD = 0x55725509, bytes.fromhex("ff 91 60 01 00 00")
H_SETXP_RET = 0x5572550F         # the original function's `ret`
H_FINAL, FINAL_OLD = 0x55727E87, bytes.fromhex("8b 40 2c 8b 58 08")
H_FINAL_RESUME = 0x55727E8D

# ---- owned cave ------------------------------------------------------------------------------
SLOT = (0x558B0400, 0x558B1000)
C_SETXP = 0x558B0400
C_FINAL = 0x558B0800

S_SETXP = rf"""
    pushad
    sub  esp, 0x20
    call sx_anchor
sx_anchor:
    pop  edi
    sub  edi, sx_anchor
    mov  eax, dword ptr [esp+0x3C]
    test eax, eax
    jz   sx_done
    mov  dword ptr [esp+0x08], eax
    mov  edx, dword ptr [esp+0x34]
    mov  dword ptr [esp+0x0C], edx
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx+0x15C]
    mov  dword ptr [esp+0x00], eax
    mov  eax, dword ptr [esp+0x08]
    mov  ecx, dword ptr [eax]
    mov  edx, dword ptr [esp+0x0C]
    call dword ptr [ecx+0x160]
    mov  eax, dword ptr [esp+0x08]
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx+0x15C]
    sub  eax, dword ptr [esp+0x00]
    jle  sx_done
    mov  dword ptr [esp+0x10], eax
    mov  eax, dword ptr [esp+0x08]
    call find_side
    cmp  al, 1
    ja   sx_done
    movzx ecx, al
    mov  eax, dword ptr [esp+0x10]
    lea  edx, [edi+{GROSS:#x}]
    add  dword ptr [edx+ecx*4], eax
sx_done:
    add  esp, 0x20
    popad
    jmp  {H_SETXP_RET:#x}

find_side:
    push ebx
    push esi
    mov  esi, eax
    mov  eax, dword ptr [edi+{MAP:#x}]
    test eax, eax
    jz   fs_none
    mov  eax, dword ptr [eax+0x120]
    test eax, eax
    jz   fs_none
    mov  eax, dword ptr [eax+0xC]
    test eax, eax
    jz   fs_none
    mov  ebx, eax
    mov  eax, ebx
    call {TCD_COUNT:#x}
    push eax
    push 0
fs_loop:
    mov  eax, dword ptr [esp]
    cmp  eax, dword ptr [esp+4]
    jge  fs_done
    mov  edx, eax
    mov  eax, ebx
    call {TCD_GET:#x}
    test eax, eax
    jz   fs_next
    push eax
    lea  edx, [edi+{VMT_COMBATUNIT:#x}]
    call {ISCLASS:#x}
    test al, al
    pop  eax
    jz   fs_next
    cmp  dword ptr [eax+0x4C], esi
    jne  fs_next
    call {GETSIDE:#x}
    movzx eax, al
    add  esp, 8
    pop  esi
    pop  ebx
    ret
fs_next:
    add  dword ptr [esp], 1
    jmp  fs_loop
fs_done:
    add  esp, 8
fs_none:
    mov  al, 0xFF
    pop  esi
    pop  ebx
    ret
"""

S_FINAL = rf"""
    pushad
    sub  esp, 0x40
    call fin_anchor
fin_anchor:
    pop  edi
    sub  edi, fin_anchor
    mov  eax, dword ptr [esp+0x5C]
    mov  dword ptr [esp+0x08], eax
    test eax, eax
    jz   fin_done
    mov  eax, dword ptr [edi+{GROSS:#x}]
    or   eax, dword ptr [edi+{GROSS+4:#x}]
    jz   fin_done
    mov  ebx, dword ptr [esp+0x08]
    mov  eax, ebx
    call {TCD_COUNT:#x}
    mov  dword ptr [esp+0x0C], eax
    mov  dword ptr [esp+0x10], 0
fin_pay_loop:
    mov  eax, dword ptr [esp+0x10]
    cmp  eax, dword ptr [esp+0x0C]
    jge  fin_pay_done
    mov  edx, eax
    mov  eax, ebx
    call {TCD_GET:#x}
    test eax, eax
    jz   fin_pay_next
    mov  esi, eax
    mov  eax, esi
    lea  edx, [edi+{VMT_COMBATUNIT:#x}]
    call {ISCLASS:#x}
    test al, al
    jz   fin_pay_next
    mov  eax, dword ptr [esi+0x4C]
    test eax, eax
    jz   fin_pay_next
    mov  dword ptr [esp+0x14], eax
    push eax
    lea  edx, [edi+{VMT_HERO:#x}]
    call {ISCLASS:#x}
    test al, al
    pop  eax
    jz   fin_pay_next
    mov  eax, esi
    call {GETSIDE:#x}
    cmp  al, 1
    ja   fin_pay_next
    movzx eax, al
    mov  dword ptr [esp+0x28], eax
    mov  eax, dword ptr [esp+0x14]
    mov  edx, {LEADERSHIP_ID:#x}
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx+{LEADERSHIP_SLOT:#x}]
    test eax, eax
    jle  fin_pay_next
    cmp  eax, 4
    jle  fin_lvl_ok
    mov  eax, 4
fin_lvl_ok:
    mov  dword ptr [esp+0x2C], eax
    mov  eax, dword ptr [esp+0x28]
    lea  edx, [edi+{GROSS:#x}]
    mov  eax, dword ptr [edx+eax*4]
    imul eax, dword ptr [esp+0x2C]
    mov  ecx, {XP_DENOM}
    xor  edx, edx
    div  ecx
    test eax, eax
    jz   fin_pay_next
    mov  dword ptr [esp+0x30], eax
    mov  eax, dword ptr [esp+0x14]
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx+0x15C]
    add  eax, dword ptr [esp+0x30]
    mov  edx, eax
    mov  eax, dword ptr [esp+0x14]
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx+0x160]
fin_pay_next:
    add  dword ptr [esp+0x10], 1
    jmp  fin_pay_loop
fin_pay_done:
    mov  dword ptr [edi+{GROSS:#x}], 0
    mov  dword ptr [edi+{GROSS+4:#x}], 0
fin_done:
    add  esp, 0x40
    popad
    mov  eax, dword ptr [eax+0x2C]
    mov  ebx, dword ptr [eax+8]
    jmp  {H_FINAL_RESUME:#x}
"""

CAVE_SETXP = asm(S_SETXP, C_SETXP)
CAVE_FINAL = asm(S_FINAL, C_FINAL)
assert len(CAVE_SETXP) == 237, len(CAVE_SETXP)
assert len(CAVE_FINAL) == 322, len(CAVE_FINAL)

if __name__ == "__main__":
    run(
        "build_hero_battle_xp",
        [
            (H_SETXP_CALL, SETXP_OLD, jmp_to(H_SETXP_CALL, C_SETXP, 6)),
            (H_FINAL, FINAL_OLD, jmp_to(H_FINAL, C_FINAL, 6)),
        ],
        [
            ("cave_setxp", C_SETXP, CAVE_SETXP),
            ("cave_final", C_FINAL, CAVE_FINAL),
        ],
        SLOT,
        [
            (H_SETXP_CALL, H_SETXP_CALL + 6, 0x55725504, 0x55725510),
            (H_FINAL, H_FINAL + 6, 0x55727E38, 0x557280AC),
        ],
    )
