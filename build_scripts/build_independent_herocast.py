#!/usr/bin/env python
r"""
build_independent_herocast.py -- independent heroes cast every tier 1 spell in battle: the
auto-combat half (AoWEPACK.dpl).  Manual-combat half: build_independent_herocast_tc.py.

Owner's design (2026-11-21, from AoWx 1.37.433's "independent heroes cast level 1 Cosmos spells",
widened to "any tier1 spell"): battle only (manual and auto-combat, never the world map); every
spell whose research tier [spell+0x21] is 1, the dual-sphere tier 1 spells (sphere 7) included, 38
spells today; mana as for any player, from the independents' own pool; only heroes, whose casting
points still come from Spellcasting.  06-unit-spellcasting.md, "Independent heroes cast tier 1".

WHY THEY CAST NOTHING BEFORE
  A hero casts from its owner's known-spell list, TPlayerMagicControl [+0x30].  Player 0, the
  independents (type 4), never gets one: NewTurn's day-1 grant skips player index 0, they research
  nothing, and build_dual_sphere.py's grant skips player 0 too.  Their pool [+0x24] does fill every
  turn (60 a turn on The First Conflict, measured 2026-11-21) and nothing spends it.
  Auto-combat: TSpellCastingAbility.fcPrefetchCombatCommands (0x5576E2BC) offers a caster the
  spells of that list only, so an independent hero is offered none.

THE HOOK
  F  0x5576E3C1  fcPrefetchCombatCommands, `call TPlayerMagicControl.GetCheatEnabled` (5 B, the
                 rel32 only) -> call cave_fc.  For a caster whose strategic unit ([[edi+4]+0x4C]) has
                 owner byte [+0x24] = 0 and is a THero (IsClass, so TLeader too), cave_fc does the
                 list loop's work over the whole spell registry: each spell with tier 1 and the
                 battle bit ([spell+0xC] & 2) that THero.CanCastSpellInstantly accepts (casting
                 points, then CanCastSpell: the independents' mana unless build_combatspell_nomana.py
                 waives it) goes to the spell's own fcPrefetch (VMT +0x90), as the vanilla loop does.
                 It then leaves through the function's exit 0x5576E499 (try-finally: the reason
                 string [ebp-8] is freed there).  Anyone else: tail-jump to GetCheatEnabled, vanilla.
                 The key is the hero's owner byte, the byte CanCastSpellInstantly charges mana by and
                 the manual-combat half tests, not the combat player.
  Independent non-hero casters (Spellcasting units) keep vanilla's empty list: they cast nothing.
  The world map is untouched: THero.ListSpells and TCastSpellAIPA still read player 0's empty list.

Slot 0x558E6000-0x558E63FF, exclusive.  PIC (call/pop anchor for 0x558FA044 AoWHSSet and
0x55711FAC the THero class cell; rel32 to in-module code).  No RNG: nothing is drawn.
Surgical --undo.

Couplings
  * The same function holds build_spellcast.py's G2 gate (0x5576E418, toggled by
    build_fastcast_gate.py); cave_fc does not pass it and tests IsClass(THero) itself.
  * CanCastSpellInstantly / CanCastSpell carry build_caster_wallet.py, build_combatspell_nomana.py,
    build_spellcast_herotier.py and build_dual_sphere.py hooks; cave_fc calls the function's entry
    and inherits all of them.

Proved: independent_herocast_emulate.py runs cave_fc under unicorn (stack, saved registers, every
call's arguments, each branch).  In a hidden copy, 2026-11-21 (Igor's Folly with Leaders on map off;
the emerged hero Menfir, Spellcasting I, stays independent once his offer is declined): the
auto-combat log reads "Menfir casts Death Ray" and "Menfir casts Ice Shards"; unpatched, the same
save has him only melee.  The game launches with the live modules (AoWEPACK rebased).
Unproven: how often the auto-combat AI casts in other battles.  A side with twice the enemy's
strength and morale 10 casts only through CanCastBreachWallSpell, which still reads the owner's
empty list, so a strong independent army assaulting walls does not cast.

    python build_scripts/build_independent_herocast.py            dry run + state
    python build_scripts/build_independent_herocast.py --apply
    python build_scripts/build_independent_herocast.py --undo
    python build_scripts/build_independent_herocast.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import run
from piccave import pic

SLOT = (0x558E6000, 0x558E6400)
CAVE_FC = 0x558E6000

HOOK = 0x5576E3C1                       # call TPlayerMagicControl.GetCheatEnabled
GETCHEAT = 0x5577C814
FN_LO, FN_HI = 0x5576E2BC, 0x5576E4BC   # fcPrefetchCombatCommands
EXIT = 0x5576E499                       # its try-finally exit
ISCLASS = 0x557010C0
SC_GETCOUNT, SC_GETSPELL = 0x55779AC0, 0x55779AC8
CANCAST_INSTANT = 0x55789640            # THero.CanCastSpellInstantly(eax hero, edx id, ecx cost, [str])
VAR_HSSET = 0x558FA044
THERO_CELL = 0x55711FAC
TIER = 1


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def c_fc(va):
    """EAX = the caster's player's magic control; EDI = the prefetch record ([+4] the combat unit);
    the host's EBX/ESI are dead past the hook (its epilogue restores them)."""
    src = f"""
        mov  ecx, dword ptr [edi + 4]
        mov  ecx, dword ptr [ecx + 0x4c]
        cmp  byte ptr [ecx + 0x24], 0
        jne  f_cheat
        push eax
        push ebx
        {{ANC}}
        mov  eax, ecx
        mov  edx, dword ptr [ebx + {{THERO}}]
        call {ISCLASS:#x}
        test al, al
        jne  f_hero
        pop  ebx
        pop  eax
    f_cheat:
        jmp  {GETCHEAT:#x}
    f_hero:
        add  esp, 12
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x84]
        call {SC_GETCOUNT:#x}
        mov  dword ptr [ebp - 0x10], eax
        xor  esi, esi
    f_loop:
        cmp  esi, dword ptr [ebp - 0x10]
        jge  f_done
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, esi
        call {SC_GETSPELL:#x}
        test eax, eax
        je   f_next
        cmp  byte ptr [eax + 0x21], {TIER}
        jne  f_next
        test byte ptr [eax + 0xc], 2
        je   f_next
        push eax
        lea  edx, [ebp - 8]
        push edx
        mov  ecx, dword ptr [eax + 0x14]
        mov  edx, dword ptr [eax + 0x10]
        mov  eax, dword ptr [edi + 4]
        mov  eax, dword ptr [eax + 0x4c]
        call {CANCAST_INSTANT:#x}
        pop  edx
        test al, al
        je   f_next
        mov  eax, edx
        mov  edx, edi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x90]
    f_next:
        inc  esi
        jmp  f_loop
    f_done:
        jmp  {EXIT:#x}
    """
    return pic(src, va, "ebx", {"HSSET": VAR_HSSET, "THERO": THERO_CELL})


CAVES = [("cave_fc", CAVE_FC, c_fc(CAVE_FC))]
HOOKS = [(HOOK, call_to(HOOK, GETCHEAT), call_to(HOOK, CAVE_FC))]

if __name__ == "__main__":
    run("build_independent_herocast", HOOKS, CAVES, SLOT, [(HOOK, HOOK + 5, FN_LO, FN_HI)])
