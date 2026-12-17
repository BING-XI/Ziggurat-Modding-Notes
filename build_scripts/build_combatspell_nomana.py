#!/usr/bin/env python
r"""
build_combatspell_nomana.py -- a spell castable only in combat costs casting points, not mana.
AoWEPACK.dpl.   (owner, 2026-11-09)

WHY  The auto-combat AI casts combat spells freely and drained the player's mana reserve.  A spell
     that can only be cast in battle now spends only its caster's casting points; the reserve is
     neither charged nor tested.  Spells castable on the world map as well (unit enchantments, which
     have the combat bit too) and world-map spells keep their mana cost.

THE TEST  [spell+0xC] == 2.  [spell+0xC] is the set of places a spell can be cast: bit 0 world map,
     bit 1 combat.  TSpell.Create writes 1, the unit-spell Creates 3, TCombatSpell.Create 2 (from the
     byte at 0x557F7254); no other Create and no build script writes it.  The exe's spellbook filters
     on the same bits (AoWz.exe 0x42EB4B `test [spell+0xC],1` world map, 0x42EB69 `test ...,2`
     combat).  Every battle spell the mod adds is built through a TCombatSpell subclass's Create
     (TDeathRay, TFireBall, TEntangle, TTremors, TSlow instances), so it carries 2 as well.  Meteor
     Storm (a TFireStormSpell instance) and Rejuvenate (41) carry 1 and keep their cost.

THE CHARGE  THero.CastingDone 0x557893E8 (eax=caster, edx=spell id, ecx=cost; the caster is a THero
     or a Spellcasting TUnit) does SetMana(mana - cost) and then `sub byte [caster+0x80], al` with
     al = the cost.  It has two callers: TSpell.CastingDone (world map) and TSpell.CombatCastingDone
     (every battle cast: manual combat, the tactical AI and auto-resolve's CAs).
  H1  0x5577951F  CombatCastingDone's `call THero.CastingDone` (5 B, rel32) -> call cave_flag.
      esi = the spell here.  For a combat-only spell cave_flag sets bit 31 of the cost and tail-jumps
      to THero.CastingDone, which keeps the cost in esi.  Costs are never negative, so bit 31 is free.
      build_caster_wallet.py's cave_ccd resumes AT this call; the rewrite keeps its length, so that
      resume still lands on an instruction start, and either script can be undone alone.
  H2  0x5578947B  THero.CastingDone `mov eax,[eax+0x24]; sub eax,esi; push eax` (6 B) -> cave_mana:
      with bit 31 set it jumps to 0x5578949E, past GetPlayers and SetMana (nothing is pushed yet at
      0x5578947B, so the stack is balanced); the points subtraction there reads only al, which the
      flag does not reach.  Otherwise the displaced bytes run as before.

THE GATES  Without them a spell that costs no mana would still need the mana in reserve.
  H3  0x55789AD9  THero.CanCastCombatSpell `cmp edi,eax; jge 0x55789AFD; movsx edx,byte [ebx+0x24]`
      (8 B) -> cave_ccs; esi = spell, edi = mana, eax = CastingMana.  Manual combat's own cast
      (THero.CastCombatSpell) and TSpellCastingAbility.CanCastBreachWallSpell.
  H4  0x55789773  THero.CanCastSpell `pop edx; cmp edx,eax; jge 0x55789798` (5 B) -> cave_cs;
      esi = spell (every path to 0x55789753 sets it: vanilla's own mov, build_spellcast_herotier.py's
      0x55846024, the unit caves 0x558B634B / 0x5580D95E).  Battle casts reach it through
      CanCastSpellInstantly: auto-resolve's fcPrefetchCombatCommands (TSpellCastingAbility and
      TCombatSpell), the tactical AI (AoWTCPCK, imported), the combat spellbook (AoWz.exe 0x42EB8E)
      and CanCastCombatSpell's channelling branch.  World-map callers never pass a combat-only spell.
  The casting-point tests (CanCastCombatSpell 0x55789A8E, CanCastSpellInstantly 0x55789685) are
  untouched.  The cheat path is unchanged.  No other code on the battle paths reads the reserve
  (scan of [pmc+0x24] reads across AoWEPACK and AoWTCPCK, 2026-11-09).

RNG: none -- the caves make no draw.

COUPLING  build_combatlog_actions.py v4 prints "spends N casting points on X" for the same test and
     aborts its dry run while this is not installed: undo that script (or re-apply it without its
     casting-points branch) before undoing this one.

Slot 0x558E4000-0x558E40FF, exclusive (12-re-toolchain.md 6.1).  No .reloc under any hook or the
slot; rel32 and short jumps only.

USAGE
    python build_combatspell_nomana.py            verify / dry run (writes nothing)
    python build_combatspell_nomana.py --dis
    python build_combatspell_nomana.py --apply
    python build_combatspell_nomana.py --undo     surgical: hooks restored, slot zeroed
"""
import struct, sys
sys.dont_write_bytecode = True
from aowepack_patch import asm, jmp_to, run

SLOT = (0x558E4000, 0x558E4100)
CASTINGDONE = 0x557893E8
COMBAT_ONLY = 2                     # [spell+0xC]: 1 world map, 2 combat, 3 both

H1, H1_VAN = 0x5577951F, bytes.fromhex("e8c4fe0000")                     # call THero.CastingDone
H2, H2_VAN, H2_RESUME, H2_SKIP = 0x5578947B, bytes.fromhex("8b40242bc650"), 0x55789481, 0x5578949E
H3, H3_VAN, H3_FAIL, H3_OK = 0x55789AD9, bytes.fromhex("3bf87d200fbe5324"), 0x55789AE1, 0x55789AFD
H4, H4_VAN, H4_FAIL, H4_OK = 0x55789773, bytes.fromhex("5a3bd07d20"), 0x55789778, 0x55789798

FLAG_CAVE, MANA_CAVE, CCS_CAVE, CS_CAVE = 0x558E4000, 0x558E4020, 0x558E4040, 0x558E4060

FLAG_SRC = f"""
    cmp byte ptr [esi+0xc], {COMBAT_ONLY}
    jne cf_go
    or ecx, 0x80000000
cf_go:
    jmp {CASTINGDONE:#x}
"""

MANA_SRC = f"""
    test esi, esi
    js cm_skip
    mov eax, dword ptr [eax+0x24]
    sub eax, esi
    push eax
    jmp {H2_RESUME:#x}
cm_skip:
    jmp {H2_SKIP:#x}
"""

CCS_SRC = f"""
    cmp byte ptr [esi+0xc], {COMBAT_ONLY}
    je ccs_ok
    cmp edi, eax
    jge ccs_ok
    movsx edx, byte ptr [ebx+0x24]
    jmp {H3_FAIL:#x}
ccs_ok:
    jmp {H3_OK:#x}
"""

CS_SRC = f"""
    pop edx
    cmp byte ptr [esi+0xc], {COMBAT_ONLY}
    je cs_ok
    cmp edx, eax
    jge cs_ok
    jmp {H4_FAIL:#x}
cs_ok:
    jmp {H4_OK:#x}
"""

caves = [("cave_flag", FLAG_CAVE, asm(FLAG_SRC, FLAG_CAVE)),
         ("cave_mana", MANA_CAVE, asm(MANA_SRC, MANA_CAVE)),
         ("cave_ccs", CCS_CAVE, asm(CCS_SRC, CCS_CAVE)),
         ("cave_cs", CS_CAVE, asm(CS_SRC, CS_CAVE))]
assert struct.unpack_from("<i", H1_VAN, 1)[0] == CASTINGDONE - (H1 + 5)
hooks = [(H1, H1_VAN, b"\xE8" + struct.pack("<i", FLAG_CAVE - (H1 + 5))),
         (H2, H2_VAN, jmp_to(H2, MANA_CAVE, len(H2_VAN))),
         (H3, H3_VAN, jmp_to(H3, CCS_CAVE, len(H3_VAN))),
         (H4, H4_VAN, jmp_to(H4, CS_CAVE, len(H4_VAN)))]
interior = [(H1, H1 + len(H1_VAN), 0x557794E8, 0x55779549),     # TSpell.CombatCastingDone
            (H2, H2 + len(H2_VAN), 0x557893E8, 0x557894A9),     # THero.CastingDone
            (H3, H3 + len(H3_VAN), 0x55789A3C, 0x55789BC8),     # THero.CanCastCombatSpell
            (H4, H4 + len(H4_VAN), 0x55789710, 0x55789854)]     # THero.CanCastSpell

if __name__ == "__main__":
    run("build_combatspell_nomana", hooks, caves, SLOT, interior)
