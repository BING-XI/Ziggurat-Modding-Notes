#!/usr/bin/env python
r"""
build_ally_spells_tc.py -- in manual combat a friendly spell, or Healing, can be used on the units of
an allied player who fights on your side.  Enemies are still refused.  AoWTCPCK.dpl only.
Port of AoWx 1.37.420 (Inioch's patch_tc_ally_enchant_v1.py, share9, 2026-10-18; reference only,
never run).  Owner 2026-11-21: Healing reaches allies too; the battle AI stays as it is.

VANILLA
  TCombatUnitSelectionControl.MouseDownEvent 0x0041EE28, clicking a hex that holds a unit
  ([ebp-8] = its TTacticalCombatUnitHS, [ebp-4] = the selection control, GetTCUnitHS 0x0041D2E8 =
  the selected HS, +0x1C of either = the TCombatObject).  [ebp-0x15] is the action's side mask,
  bit 0 (1) own side, bit 1 (2) the other side: a spell's GetCombatInfo byte 7 (VMT +0x7C), an
  ability's GetCombatInfo byte 0 (VMT +0x104), 2 with no action (0x0041F6E4).  The gate compares
  PLAYERS (TCombatObject.GetPlayer, thunk 0x00402544):
    0x0041F5A6  same player, mask without 1  -> select that unit instead
    0x0041F5EF  same player, mask with 1     -> 0x0041F645, the cast (call ExecuteMoveSelection)
    0x0041F616  another player: mask with 2 -> 0x0041F645, else the exit 0x0041F6D4
  so an allied player's unit refuses every own-side action.  The hover cursor (UpdateMoveCursor
  0x0041F906 / 0x0041F9A8) compares SIDES (TCombatObject.GetSide, thunk 0x0040252C: the combat
  player's +0xA, 2 for an object with none), so it offers the cast that the click then refuses.
  WHO CARRIES MASK 1: TUnitSpell (byte 7 = 1): every unit enchantment castable in battle, vanilla's
  and build_battlecast_unitspells.py's.  Not Enmity of Nine Hells (82, build_demon_curse.py's
  cave_info makes it 2), Cosmetic Surgery (2) or Dispel Magic (3, already any side).  TCombatSpell
  is 2 (TCombatSpell.Create).  Abilities: THealingAbility (byte 0 = 1) is the only one; touch,
  ranged, Turn Undead, Self Destruct, Invoke Death 2, Dispel Magic 3, Wall Crushing 0.

THE GATE  G  0x0041F63B  `test byte [ebp-0x15],2 / je 0x0041F6D4` (10 B, no .reloc) ->
  jmp cave_gate + 5 nop.  Reached only from 0x0041F635, another player's unit:
    mask with 2                                  -> 0x0041F645 (vanilla)
    mask with 1 and GetSide(target) == GetSide(caster) -> 0x0041F645 (new: an ally)
    else                                         -> 0x0041F6D4 (vanilla: nothing)
  EBX (the target's player) is free here: 0x0041F645 does not read it and 0x0041F6D4 pops it.

DOWNSTREAM (checked 2026-11-21; nothing compares owners)
  ExecuteMoveSelection 0x0041E408 -> AbRangedTC 0x00423860 (the token of the CASTER's player) ->
  TCAbRangedTE -> TUnitSpell.ExecuteCA 0x5577B3B4 -> the spell's ExecuteSpell (VMT +0xB4), whose
  ValidTargetUnit (VMT +0x9C; TUnitSpell's is `mov al,1`) tests the target's abilities only.
  Healing: THealingAbility.CanTouch 0x5576C14C / TTouchAbility.CanTouch 0x557682AC test sides.
UPKEEP  A lasting enchantment is the caster's: ExecuteSpell (THaste 0x557E6B84 and the rest) passes
  the caster unit's player [unit+0x24] to the enchantment's +0x58, TEnchantment.SetSource
  0x5577C140, which registers it in that player's TPlayerMagicControl; +0x54 SetUpkeep is the
  spell's upkeep.  The caster pays it each turn, sees it in the Magic window and can end it there;
  unpaid upkeep or the caster's defeat (RemoveEnchantments; TUnitEnchantment.Dispel finds the unit
  map-wide, build_defeat_enchant_guard.py) removes it.  As Enmity of Nine Hells already is on
  another player's unit.  Inspiration and Martyr's Flame key on the unit's own owner.
THE AI  Unchanged (owner 2026-11-21).  TCAI's spell loop skips every spell without mask bit 2
  (0x004187F7), so it casts no friendly spell at all; its friendly-target loop (0x0041917A) visits
  cai[+8], its own player's units; allies sit in cai[+0xC] (build_unit_ai.py).
MULTIPLAYER / REPLAYS  Local input only: the cast is the ordinary event from the caster's player,
  run on every client.  No state, no RNG (no draw: no pattern applies).
COUPLINGS  Same handler, independent sites, each script undoes alone:
  build_spell_unit_target.py's 0x0041F59C (the empty-hex branch, before this one) and
  build_cracks_call_tc.py's 0x0041F648 (cave_k, after 0x0041F645: an ally is checked as an enemy).
Slot 0x0045D000-0x0045D0FF, exclusive.  PIC (rel32 only).  Surgical --undo.

    python build_scripts/build_ally_spells_tc.py            dry run + state
    python build_scripts/build_ally_spells_tc.py --apply
    python build_scripts/build_ally_spells_tc.py --undo
    python build_scripts/build_ally_spells_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run

SLOT = (0x0045D000, 0x0045D100)
CAVE = SLOT[0]
G_SITE = 0x0041F63B
G_VAN = bytes.fromhex("f645eb020f848f000000")     # test byte [ebp-0x15],2 / je 0x0041F6D4
CAST, NOTHING = 0x0041F645, 0x0041F6D4
GET_SIDE, GET_HS = 0x0040252C, 0x0041D2E8
MOUSEDOWN, CURSOR_FN = 0x0041EE28, 0x0041F6E8


def c_gate(va):
    return asm(f"""
        test byte ptr [ebp - 0x15], 2
        jne  g_cast
        test byte ptr [ebp - 0x15], 1
        je   g_none
        mov  eax, dword ptr [ebp - 8]
        mov  eax, dword ptr [eax + 0x1c]
        call {GET_SIDE:#x}
        mov  bl, al
        mov  eax, dword ptr [ebp - 4]
        call {GET_HS:#x}
        mov  eax, dword ptr [eax + 0x1c]
        call {GET_SIDE:#x}
        cmp  bl, al
        jne  g_none
    g_cast:
        jmp  {CAST:#x}
    g_none:
        jmp  {NOTHING:#x}
    """, va)


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])

    def calls(src, dst):
        b = rb(src, 5)
        return b[0] == 0xE8 and src + 5 + struct.unpack("<i", b[1:])[0] == dst

    # the vanilla code this gate stands in: another player's unit, after the player compare
    if rb(0x0041F633, 8) != bytes.fromhex("3ad80f8499000000"):
        sys.exit("ABORT: 0041F633 is not `cmp bl,al / je 0041F6D4`")
    if rb(CAST, 3) != b"\x8b\x45\xfc" or rb(NOTHING, 3) != b"\x5b\x8b\xe5":
        sys.exit("ABORT: 0041F645 / 0041F6D4 are not the cast and the exit")
    # GetSide and GetTCUnitHS, as the hover cursor's own side test calls them
    if not (calls(0x0041F912, GET_SIDE) and calls(0x0041F9B4, GET_SIDE)):
        sys.exit("ABORT: the cursor's side test does not call %08X" % GET_SIDE)
    if not calls(0x0041F626, GET_HS):
        sys.exit("ABORT: 0041F626 does not call GetTCUnitHS %08X" % GET_HS)


def main():
    blob = c_gate(CAVE)
    d = open(P.TARGET, "rb").read()
    checks(d)
    hooks = [(G_SITE, G_VAN, jmp_to(G_SITE, CAVE, len(G_VAN)))]
    interior = [(G_SITE, G_SITE + len(G_VAN), MOUSEDOWN, CURSOR_FN)]
    print("  cave_gate %08X (%d B)" % (CAVE, len(blob)))
    run("build_ally_spells_tc -- friendly spells and Healing on allied units (AoWTCPCK)",
        hooks, [("cave_gate", CAVE, blob)], SLOT, interior)


if __name__ == "__main__":
    main()
