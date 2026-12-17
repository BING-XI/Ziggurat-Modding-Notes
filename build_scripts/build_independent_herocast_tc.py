#!/usr/bin/env python
r"""
build_independent_herocast_tc.py -- independent heroes cast every tier 1 spell in battle: the
manual-combat half (AoWTCPCK.dpl), the battle AI.  Auto-combat half and the owner's design:
build_independent_herocast.py; 06-unit-spellcasting.md, "Independent heroes cast tier 1".

WHY THE BATTLE AI CAST NOTHING FOR THEM
  TCAI.EvalBattle (0x00418170) has four spell loops over the ids in SpellTypes.  Loop 1 (0x0041874B)
  asks whether an enemy caster ([ebp-0x2C]) can strike the unit being weighed; loops 2-4 (0x00418B93,
  0x00418F7E, 0x004195E1) choose the AI unit's ([ebp-0x28]) own casts.  Each asks
  TIntegerList.IndexOf(owner's magic control [+0x30], id), and loops 1, 2 and 4 first skip a caster
  whose owner byte [+0x24] is <= 0 (`cmp byte [unit+0x24],0 / jle`), i.e. every independent.

THE HOOKS
  J1 0x00418756, J2 0x00418BA3, J4 0x004195EC  the three `jle` (0F 8E) become `jl` (0F 8C), one byte
                each: an owner byte of 0 goes on to the spell list, a negative one is still skipped.
  K1 0x00418796               loop 1's `call IndexOf` (rel32) -> call known_a (caster [ebp-0x2C])
  K2 0x00418BE3, K3 0x00418FBE, K4 0x00419631   loops 2-4's -> call known_b (caster [ebp-0x28])
  known_a / known_b load the caster's strategic unit ([caster+0x4C]).  Owner byte not 0: tail-jump
  to IndexOf, vanilla.  Owner 0 and IsClass(THero) (TLeader too): EAX = 0 ("found") when the spell's
  research tier [spell+0x21] is 1, any sphere, dual (7) included; else -1.  Owner 0 and not a hero
  (a Spellcasting unit): IndexOf on the independents' empty list, -1, as before the change.
  The loops then go on as for any caster: CanCastSpellInstantly (casting points, the independents'
  mana unless build_combatspell_nomana.py waives it), the spell's combat info and value.

Slot 0x0045DD00-0x0045E0FF, exclusive.  PIC (call/pop anchor for the import cells 0x0046E914 THero
and 0x0046E8D0 AoWHSSet; rel32 to the @IsClass 0x00401058, IndexOf 0x0040133C and GetSpell
0x004029B4 thunks).  No RNG: nothing is drawn.  Surgical --undo.

Couplings
  * build_spellcast_tcpck.py owns the four `call cave_iscaster` in these loops (0x00418739,
    0x00418B86, 0x00418F71, 0x004195D4); build_spelltypes_relocate.py owns the SpellTypes reads
    (0x00418766, 0x00418BB3, 0x00418F8E, 0x00419601).  No byte shared.
  * build_battlecast_unitspells.py: the AI still casts no friendly unit spell in battle (loop 1's
    combat-info test), so of the tier 1 spells the AI uses the hostile ones.

Proved: independent_herocast_emulate.py runs known_a / known_b under unicorn (each entry and branch,
stack, saved registers).  In a hidden copy, 2026-11-21 (Igor's Folly, the declined emerged hero
Menfir, Spellcasting I), manual combat with the attacker's side on Auto: his casting points went
10 -> 6 -> 0.  The game launches with the live modules (AoWTCPCK rebased).
Unproven: how often the battle AI casts in other battles, and with which spells.

    python build_scripts/build_independent_herocast_tc.py            dry run + state
    python build_scripts/build_independent_herocast_tc.py --apply
    python build_scripts/build_independent_herocast_tc.py --undo
    python build_scripts/build_independent_herocast_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import run
from piccave import pic

SLOT = (0x0045DD00, 0x0045E100)
CAVE = 0x0045DD00
ISCLASS, INDEXOF, GETSPELL = 0x00401058, 0x0040133C, 0x004029B4
CELL_THERO, CELL_HSSET = 0x0046E914, 0x0046E8D0
EVALBATTLE = (0x00418170, 0x0041B270)
TIER = 1

JLE = [0x00418756, 0x00418BA3, 0x004195EC]           # second byte of `0F 8E rel32`
CALLS = {0x00418796: "known_a", 0x00418BE3: "known_b", 0x00418FBE: "known_b", 0x00419631: "known_b"}


def c_known(va):
    """known_a at +0, known_b at +5.  EAX = the list, EDX = the spell id; returns the index or -1."""
    src = f"""
        mov  ecx, dword ptr [ebp - 0x2c]
        jmp  k_common
        mov  ecx, dword ptr [ebp - 0x28]
    k_common:
        mov  ecx, dword ptr [ecx + 0x4c]
        cmp  byte ptr [ecx + 0x24], 0
        jne  {INDEXOF:#x}
        push eax
        push edx
        push ebx
        {{ANC}}
        mov  eax, ecx
        mov  edx, dword ptr [ebx + {{THERO}}]
        call {ISCLASS:#x}
        test al, al
        jne  k_hero
        pop  ebx
        pop  edx
        pop  eax
        jmp  {INDEXOF:#x}
    k_hero:
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, dword ptr [esp + 4]
        call {GETSPELL:#x}
        test eax, eax
        je   k_no
        cmp  byte ptr [eax + 0x21], {TIER}
        jne  k_no
        xor  eax, eax
        jmp  k_out
    k_no:
        or   eax, -1
    k_out:
        pop  ebx
        pop  edx
        pop  ecx
        ret
    """
    code = pic(src, va, "ebx", {"THERO": CELL_THERO, "HSSET": CELL_HSSET})
    assert code[0:3] == bytes.fromhex("8b4dd4") and code[5:8] == bytes.fromhex("8b4dd8"), "entry layout"
    return code


ENTRY = {"known_a": CAVE, "known_b": CAVE + 5}


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


CAVES = [("known_a / known_b", CAVE, c_known(CAVE))]
HOOKS = [(va, b"\x8e", b"\x8c") for va in JLE] + \
        [(va, call_to(va, INDEXOF), call_to(va, ENTRY[n])) for va, n in CALLS.items()]
INTERIOR = [(va - 1, va + 5, *EVALBATTLE) for va in JLE] + \
           [(va, va + 5, *EVALBATTLE) for va in CALLS]

if __name__ == "__main__":
    run("build_independent_herocast_tc", HOOKS, CAVES, SLOT, INTERIOR)
