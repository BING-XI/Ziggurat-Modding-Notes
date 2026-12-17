#!/usr/bin/env python3
r"""
build_card_texts_2026_12_17.py -- card texts that stated vanilla's rule or an older tuning, used a
former term or carried a typo (Release/Spells.pfs tag 10, Release/Ability.pfs tag 5): eleven in a
first pass, 34 more and one re-worded in a second pass the same day.  Found by the manual review
of 2026-12-17 (the manual prints the game's own card texts); owner's ruling the same day: apply
every fix.  Text only: no engine byte, no other field of any record.

    python3 -B build_scripts/build_card_texts_2026_12_17.py             dry run: each row's state, and
                                                                       the old and new text of a pending row
    python3 -B build_scripts/build_card_texts_2026_12_17.py --apply     write the pending rows
    python3 -B build_scripts/build_card_texts_2026_12_17.py --undo      put back the text each row replaced
    ... --game DIR     work on another folder that holds Release/ (a scratch copy of the two files)

THE ROWS, FIRST PASS  (old -> new, and the engine fact; every address is AoWEPACK.dpl, read live
and vanilla 2026-12-17.  Each text ends CR LF; "\" marks a text continued on the next line.)

Spells.pfs 70  Air Mastery
  old  Air shifts to the caster's favor. Ships and fliers move at double speed, movement for \
       similar enemies is halved. Earth spells cost double
  new  Air shifts to the caster's favour: ships and fliers pay 1 MP less per hex, enemy ones 2 \
       more. Earth spells cost 50% more, Air spells 25% less.
  why  Movement: TAbstractUnit.CreateMovePointTable, units with Flying, Sailing or Wind Walking.
       The caster's side: every hex cost above 2 is 1 lower, `add ecx,-1` at 0x5577FEF7 (vanilla
       `inc ecx / shr ecx,1`, halved).  The hostile side: every positive cost is 2 higher,
       `inc ecx / inc ecx` at 0x5577FF32 (vanilla `add ecx,ecx`, doubled).  A hand edit with no
       script (09-terrain-movement.md).  Cost: the Mastery rule below.
Spells.pfs 74  Earth Mastery
  old  Forces of Earth envelop the land, granting friendly units Stone Skin, and doubling the cost \
       of Air spells.
  new  Forces of Earth envelop the land, granting friendly units Stone Skin. Air spells cost 50% \
       more, Earth spells 25% less.
Spells.pfs 55  Water Mastery
  old  Forces of Water envelop the land. All Fire spells cost double. Thick mist halves vision for \
       all enemies.
  new  Forces of Water envelop the land. All Fire spells cost 50% more, Water spells 25% less. \
       Thick mist halves vision for all enemies.
Spells.pfs 73  Fire Mastery  (the old text has a space before its CR LF)
  old  Forces of fire sear the minds of all. Unaligned troops pillage and ransack their neighbors. \
       Water spells cost double.
  new  Forces of fire sear the minds of all. Unaligned troops pillage and ransack their \
       neighbours. Water spells cost 50% more, Fire spells 25% less.
Spells.pfs 71  Life Mastery
  old  All friendly units are Blessed, Enemy creatures of evil alignment must resist or suffer \
       Fear. Death spells cost double.
  new  All friendly units are Blessed, Enemy creatures of evil alignment must resist or suffer \
       Fear. Death spells cost 50% more, Life spells 25% less.
Spells.pfs 72  Death Mastery
  old  Forces of darkness envelop the land, unexploring terrain, cursing Good units, and doubling \
       the cost of Life spells.
  new  Forces of darkness envelop the land, unexploring terrain and cursing Good units. Life \
       spells cost 50% more, Death spells 25% less.
  why  (all six)  build_mastery_cost.py's cave 0x55812880, reached from THero.CastingMana's hook
       0x557894F8: a spell of the sphere a Mastery opposes costs x1.5 (`imul eax,ebx,3 / shr eax,1`
       at 0x558128B1; vanilla x2 at 0x5578950A), a spell of the Mastery's own sphere x0.75
       (`imul eax,ebx,3 / shr eax,2` at 0x558128A7; vanilla x1).  For every player, as in vanilla.
Spells.pfs 68  Warmonger
  old  Causes all units produced at a town to start at the veteran (silver medal) experience level.
  new  Causes all units produced in a city to start with 15 experience points: a gold medal at \
       tier 1, silver at tier 2, copper at tiers 3 and 4.
       (The first pass wrote "produced at a town"; the second pass's vocabulary row below.)
  why  build_copper_medal.py's cave 0x5580C029: `mov edx,0xF` at 0x5580C02D, then TUnit.AddXP
       0x557828B4.  The medals follow that script's ladder, tier x 2 / 6 / 15 for copper / silver /
       gold: 15 XP is gold at tier 1 (15), silver at tier 2 (12, gold 30), copper at tier 3 (6,
       silver 18) and tier 4 (8, silver 24).
Spells.pfs 132  Stoning
  old  Lobs five stones at a target each with 4 ATK and 4 DAM.
  new  Lobs eight stones at a target each with 4 ATK and 4 DAM.
  why  TStoning.Create: the shots byte, `c6 40 04 08` at 0x557F9491 (vanilla 6).
Spells.pfs 51  Desiccate
  old  Purges the land of both life and decay, leaving only desert.
  new  Purges the land of both life and decay, drying it one step: snow to grass, grass and dirt \
       to steppe, steppe and wasteland to desert.
  why  One cast changes each hex once: the per-hex cave 0x5580C001 reads the terrain and writes
       Grass 1 -> Steppe 4, Snow 3 -> Grass 1, Steppe 4 -> Desert 2, Wasteland 5 -> Desert 2,
       Dirt 0xC -> Steppe 4 (a hand edit with no script; 03-abilities-added.md, "Terrain
       progression").  Radius: `push 8` at 0x5579F4FD, 0x5579F410, 0x5579F428, 0x5579F4BA (vanilla 2).
Ability.pfs 33  Sailing (ability 0x17)
  old  Allows movement upon the seas (3 MP), but the unit takes double damage from Storms and the \
       Vortex spell.
  new  Allows movement upon the seas (3 MP), but the unit takes four times the damage from Storms, \
       and the Vortex spell hits it hardest.
  why  Storms: TAbstractUnit.ExecuteStormDamage tests Sailing at 0x55780682 and multiplies the
       damage at 0x5578079A with `imul esi,esi,2` twice (vanilla one doubling, `mov eax,esi /
       add eax,eax / mov esi,eax`).  Vortex: build_vortex_rebalance.py's cave 0x5584D780 gives
       damage 14 to a Sailing unit, 10 to a swimmer and 4 to any other unit that does not fly,
       so "double" matched no pair.
Ability.pfs 137  Burning (status 0x7F)
  old  For 2 rounds, the burning unit may be further injured by the flames (16 Atk 4 Dam).
  new  For 2 rounds, the burning unit may be further injured by the flames (20 Atk vs Res, 4 Dam).
  why  TBurningAbility.NewCombatTurn: `mov eax,0x14` at 0x557BA463 (vanilla 4), minus the unit's
       Resistance, into HitRole; `mov edx,4` at 0x557BA474 (vanilla 1); 2 turns at 0x557BA3CC
       (vanilla 3).  The 16 was the old text's 8 doubled as text (build_pfs_typos.py).

THE ROWS, SECOND PASS  (the texts the audits and the wording review of the manual listed; the
full old and new texts are in FIXES, and the dry run prints them for a pending row)

Stale or wrong against the engine
  Ability.pfs 108  Vertigo: "for an entire day" -> "for 3 turns".  TVertigoAbility: duration mode
       1 (world-map turns), GetTotalDuration `mov eax,3` at 0x557BAC54, the same in vanilla.
  Ability.pfs 105  Frozen: "for 3 turns" -> "for 3 rounds".  TFrozenAbility.GetDurationMode
       0x557BA0A0 answers 2 (combat turns), GetTotalDuration 0x557BA0A4 answers 3 (vanilla 2).
       The cards write "rounds" for combat turns (Burning, Lethargy) and "turns" for the
       world map's.  The old text's space before its CR LF went with it.
  Ability.pfs 156, 157, 170, 171  Holy Champion and Unholy Champion, ability and enchantment: the
       +2 Attack and +2 Damage at range were missing.  build_ranged_slayers.py's branch in
       TRangedAttackAbility.CreateRangedAttackCA 0x5576EAE4 (ranged attacks and breaths): 0x92 or
       0xA0 against an Evil target, 0x93 or 0xA1 against a Good one.  Melee stays +5 and +5.
       re_tools/enchant_mods.py combat_boosts() reads both from the live module.
  Ability.pfs 186  Shield: "against missiles coming from the front or front-left directions. 75%
       proc chance in auto combat." -> "against ranged attacks coming from the front or
       front-left. 75% chance per shot in auto-combat."  build_shield.py: -5 on the attack
       number of every blow CreateRangedAttackCA builds (shots and breaths), which the roll
       cannot tell from +5 Defense; relative bearing (D - F) mod 6 in {0, 5}, the front and one
       step anticlockwise in map coordinates, which is the front-left on screen: the owner
       confirmed front and front-left in game on 2026-08-27 (01-combat-maths.md, "Handedness").
       Auto-combat: 3 in 4, rolled for each shot.  EARLIER holds the wording this script wrote
       first that day, which named no side ("or from one of the two directions beside it").
  Spells.pfs 87, Ability.pfs 179  Dark Gift: "+3 lifestealing" -> "+3 Life Stealing", the name
       the game shows for that ability.  The heal is 3 hit points for each damaging offensive
       strike, `add eax,3` at 0x5580DCAF (build_lifesteal_roundattack.py, DG_HEAL); Life
       Stealing's own is 4, at 0x5580DC90.  The rest is the owner's sentence of 2026-09-14.
  Ability.pfs 136  Cosmagic Scrying (ability 0x7E): "Cosmagic surgery" -> "Cosmagic Scrying" in
       the text.  The spell and its enchantment share the string "Cosmagic Surgery", which
       Dict/ResStr.mld shows as "Cosmagic Scrying".  The spell's and the ability's code are
       vanilla's (0x557E851C..0x557E889F and 0x55765E40..0x55765FFF, byte for byte).
Typos
  Spells.pfs 12 Bird's View "Allows caster see" -> "Allows the caster to see"; 114 Disease Cloud
  "Envelopes" -> "Envelops"; 124 Fire Breath "could product" -> "could produce"; 133 Flaming
  Arrow "target ." -> "target."; Ability.pfs 128 Life Stealing "Hitpoints" -> "hit points".
A text that began with its own name
  Ability.pfs 90 Asleep, 91 Blessing of Stygia, 205 Rallied, 94 Mistform, 95 Static Shield, 161
  Spectral Wings: the "Name: " at the start is gone.  The card window prints the name itself: the
  card routine AoWz.exe 0x0040701C writes the ability's GetName (VMT +0x58, called at 0x0040AB9B
  for the unit window and 0x004349FC for the battle panel) to the form's HeaderLbl ([card+0x44],
  TAOWLabel.SetGText) and the text to InfoMemo ([card+0x48]).
One vocabulary, the manual's
  "auto-resolve" -> "auto-combat": Ability.pfs 207 Searing Aura, 210 Rime Aura, 212 Smoky Haze,
       213 Stone Gaze, 217 Dread Aura (and "auto combat" in Shield's row above).
  "manual combat" -> "a battle fought by hand": Ability.pfs 165 Summoned; 206 Skirmisher,
       "Manual combat only." -> "Only in battles fought by hand."
  "the stack" -> "the party": Ability.pfs 56 Leadership, 181 Drillmaster.
  "town", "settlement" -> "city": Spells.pfs 48 Town Gate, 57 Tranquility, 62 Pyre of Vitality
       ("in a settlement ... residing in the city" -> "in a city ... residing there"), 63 Gold
       Rush, 68 Warmonger ("produced at a town" -> "produced in a city").  Warmonger's row is the
       first pass's with a new `new`; EARLIER holds the first pass's text, so a file that still
       has it shows the row as pending and --undo takes it back to the text before the first pass.
Left as they are: Spells.pfs 137 Shock Wave ("In manual combat") and 81 Town Quake ("town").  With
  the manual's term Shock Wave's text is 152 characters and Town Quake's is 177 already, both
  past the spellbook's three lines (LENGTHS).

THE WRITE
  The record's directory, every later index offset and the trailing CRC move with the text
  (decode_dir, encode_dir, split and join of build_heroic_spellcasting.py, the codec
  build_british_spelling.py uses; build_pfs_typos.py's plan() gives the same bytes but refuses a
  new text that is part of the old one, as "Rallied: +30 morale ..." -> "+30 morale ..." is).
  Before a file is written it is rebuilt from its parts byte for byte, and the result is proved:
  the same record list, every other record byte-identical, in an edited record the same tags, the
  same directory shape and every other field identical, the size changed by exactly the texts'
  growth, the CRC residue right.  A row is recognised by its whole text: the record must hold
  exactly the old text, the new one or a text EARLIER names, and one row that holds none of them
  aborts the run before anything is written.  Each file is written whole through
  aowepack_patch.write_atomic (a temporary file, then a rename), so a running game or editor
  keeps the file it opened.  No snapshot; no process is looked for or stopped.
  --undo puts back each row's old text (the text the row replaced, not vanilla's) and leaves a row
  that already holds it alone.  --apply and --undo round-trip both files byte for byte.

LENGTHS
  The spellbook shows three wrapped lines of a spell text and clips the rest, near 146 characters
  (build_pfs_typos.py, Grip of Winter); vanilla's longest text is 142.  The eighteen spell texts
  here are 29 to 143 characters, and the script refuses a spell text of 146 or more.  The ability
  card's memo shows nine lines and scrolls (InfoMemoSB); the 27 ability texts here are 38 to 315
  characters, and the two past 200, Cosmagic Scrying (315) and Stone Gaze (302), are as long as
  they were.  A small directory offset may not pass 255: the directory would change shape, and
  the proof above refuses that.

COUPLINGS
  * build_pfs_typos.py: its Ability.pfs 137 row carries this script's text as its `new` (the two
    earlier texts are its accepted pre-states), and its Spells.pfs 132 row ('4 ATK and 4 DAM')
    still matches.  The second pass did the same for its rows of Spells.pfs 48 and 87 and
    Ability.pfs 56, 90, 105, 108, 128, 156, 157, 170, 171, 179 and 186.  Undo this script and
    those rows show as pending there.
  * The scripts that build a whole record carry the second pass's text as their description, so
    their dry runs still compare equal: build_lethe_pfs.py (Asleep), build_blessing_stygia_pfs.py,
    build_airwater_pfs.py (Mistform, Static Shield, Spectral Wings), build_rally_pfs.py,
    build_skirmisher_pfs.py, build_searingaura_pfs.py, build_rimeaura_pfs.py,
    build_smokyhaze_pfs.py, build_stonegaze_pfs.py, build_dreadaura_pfs.py.  Undo this script and
    each reports "PRESENT, differs" for its record.  build_dual_moves_pfs.py recognises Disease
    Cloud's record by the start of its text and accepts both spellings of the first word.
    build_hero_battle_xp.py's docstring quotes the Leadership card with "party".
  * A re-tune of what a text states makes the text stale: the Mastery multipliers
    (build_mastery_cost.py), Warmonger's 15 XP and the medal ladder (build_copper_medal.py), the
    Burning tick (build_damhp_gapfix.py owns 0x557BA474), Vortex's damage by movement type
    (build_vortex_rebalance.py), and the hand edits behind Air Mastery, Stoning, Desiccate and
    the storm multiplier.  The second pass's: the two durations, the Champions' bonuses
    (build_ranged_slayers.py and the melee blocks), Shield's arc and chance (build_shield.py),
    Dark Gift's heal (build_lifesteal_roundattack.py).  Change the row here, or add one, with
    the engine.
  * Dict/Release.mld holds translation rows keyed on vanilla's English text.  Six of the first
    pass's old texts were still vanilla's (Air, Earth, Water, Fire and Death Mastery, Warmonger)
    and five of the second pass's (Tranquility, Gold Rush, Disease Cloud, Flaming Arrow, and the
    Cosmagic card's first two sentences), so their rows are orphaned by this edit, as the others
    already were; harmless in an English game (04-spells-modded.md, Astral Ward: "do not chase
    it").  Release/release.txt and Dict/Release.txt, the text sources beside them, are untouched,
    as earlier text scripts left them.
  * `Ziggurat release/Release/` is restaged by mod_manifest.py --stage, not written here.
  * AoWzEd.exe saves these files whole: an editor that was opened before --apply and saves its
    resources afterwards writes the old texts back.  The dry run then shows the rows as pending.
  * The Ziggurat Manual reads both files, so it prints the new texts at its next build.

Not seen in game: the texts on the spellbook page and on the ability cards, and that the card's
header shows each of the six names whose "Name: " start was removed.
"""
import argparse
import os
import struct
import sys
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import aowepack_patch as P                                                     # noqa: E402  (write_atomic only)
import pfs                                                                     # noqa: E402
from build_heroic_spellcasting import decode_dir, encode_dir, split, join      # noqa: E402
from build_pfs_typos import PFS_RESIDUE                                        # noqa: E402

SPELLBOOK_CLIP = 146        # characters the spellbook's three lines held of Grip of Winter's text
TAGS = {"Spells.pfs": 10, "Ability.pfs": 5}       # the text field of a record of each file

# (file, record) -> texts this script wrote for the row before its present `new`.  A record that
# holds one is pending for --apply and goes back to the row's `old` on --undo.
EARLIER = {
    ("Spells.pfs", 68): (
        "Causes all units produced at a town to start with 15 experience points: a gold medal at "
        "tier 1, silver at tier 2, copper at tiers 3 and 4.\r\n",),
    ("Ability.pfs", 186): (
        "Grants +5 Def against ranged attacks coming from the front or from one of the two "
        "directions beside it. 75% chance per shot in auto-combat.\r\n",),
}

# (file, record, tag, old, new, name).  Record = spell id + 10 / ability id + 10.
FIXES = [
    ("Spells.pfs", 70, 10,
     "Air shifts to the caster's favor. Ships and fliers move at double speed, movement for "
     "similar enemies is halved. Earth spells cost double\r\n",
     "Air shifts to the caster's favour: ships and fliers pay 1 MP less per hex, enemy ones 2 "
     "more. Earth spells cost 50% more, Air spells 25% less.\r\n",
     "Air Mastery"),
    ("Spells.pfs", 74, 10,
     "Forces of Earth envelop the land, granting friendly units Stone Skin, and doubling the cost "
     "of Air spells.\r\n",
     "Forces of Earth envelop the land, granting friendly units Stone Skin. Air spells cost 50% "
     "more, Earth spells 25% less.\r\n",
     "Earth Mastery"),
    ("Spells.pfs", 55, 10,
     "Forces of Water envelop the land. All Fire spells cost double. Thick mist halves vision for "
     "all enemies.\r\n",
     "Forces of Water envelop the land. All Fire spells cost 50% more, Water spells 25% less. "
     "Thick mist halves vision for all enemies.\r\n",
     "Water Mastery"),
    ("Spells.pfs", 73, 10,
     "Forces of fire sear the minds of all. Unaligned troops pillage and ransack their neighbors. "
     "Water spells cost double. \r\n",
     "Forces of fire sear the minds of all. Unaligned troops pillage and ransack their "
     "neighbours. Water spells cost 50% more, Fire spells 25% less.\r\n",
     "Fire Mastery"),
    ("Spells.pfs", 71, 10,
     "All friendly units are Blessed, Enemy creatures of evil alignment must resist or suffer "
     "Fear. Death spells cost double.\r\n",
     "All friendly units are Blessed, Enemy creatures of evil alignment must resist or suffer "
     "Fear. Death spells cost 50% more, Life spells 25% less.\r\n",
     "Life Mastery"),
    ("Spells.pfs", 72, 10,
     "Forces of darkness envelop the land, unexploring terrain, cursing Good units, and doubling "
     "the cost of Life spells.\r\n",
     "Forces of darkness envelop the land, unexploring terrain and cursing Good units. Life "
     "spells cost 50% more, Death spells 25% less.\r\n",
     "Death Mastery"),
    ("Spells.pfs", 68, 10,
     "Causes all units produced at a town to start at the veteran (silver medal) experience "
     "level.\r\n",
     "Causes all units produced in a city to start with 15 experience points: a gold medal at "
     "tier 1, silver at tier 2, copper at tiers 3 and 4.\r\n",
     "Warmonger"),
    ("Spells.pfs", 132, 10,
     "Lobs five stones at a target each with 4 ATK and 4 DAM.\r\n",
     "Lobs eight stones at a target each with 4 ATK and 4 DAM.\r\n",
     "Stoning"),
    ("Spells.pfs", 51, 10,
     "Purges the land of both life and decay, leaving only desert.\r\n",
     "Purges the land of both life and decay, drying it one step: snow to grass, grass and dirt "
     "to steppe, steppe and wasteland to desert.\r\n",
     "Desiccate"),
    ("Ability.pfs", 33, 5,
     "Allows movement upon the seas (3 MP), but the unit takes double damage from Storms and the "
     "Vortex spell.\r\n",
     "Allows movement upon the seas (3 MP), but the unit takes four times the damage from Storms, "
     "and the Vortex spell hits it hardest.\r\n",
     "Sailing"),
    ("Ability.pfs", 137, 5,
     "For 2 rounds, the burning unit may be further injured by the flames (16 Atk 4 Dam).\r\n",
     "For 2 rounds, the burning unit may be further injured by the flames (20 Atk vs Res, 4 "
     "Dam).\r\n",
     "Burning"),
    # ---- second pass (the same day): `old` is the text each record held after the first pass
    # and build_british_spelling.py
    ("Spells.pfs", 12, 10,
     'Allows caster see the lay of the land, but not units, for a massive range of 24 hexes.\r\n',
     'Allows the caster to see the lay of the land, but not units, for a massive range of 24 '
     'hexes.\r\n',
     "Bird's View"),
    ("Spells.pfs", 48, 10,
     "Instantly transports caster's party to a town under the player's control. Every unit in "
     'it gains a level of Void Sickness.\r\n',
     "Instantly transports caster's party to a city under the player's control. Every unit in "
     'it gains a level of Void Sickness.\r\n',
     "Town Gate"),
    ("Spells.pfs", 57, 10,
     'Envelops the land with a sense of harmony. Relations between races improve and unrest in'
     ' towns decreases.\r\n',
     'Envelops the land with a sense of harmony. Relations between races improve and unrest in'
     ' cities decreases.\r\n',
     "Tranquility"),
    ("Spells.pfs", 62, 10,
     'Creates a magical pyre in a settlement which heals units residing in the city at the end'
     ' of every turn.\r\n',
     'Creates a magical pyre in a city which heals units residing there at the end of every '
     'turn.\r\n',
     "Pyre of Vitality"),
    ("Spells.pfs", 63, 10,
     "Doubles a town's gold income!\r\n",
     "Doubles a city's gold income!\r\n",
     "Gold Rush"),
    ("Spells.pfs", 87, 10,
     'Gives a single unit Death Strike, +3 Dam, and +3 lifestealing.\r\n',
     'Gives a single unit Death Strike, +3 Dam, and +3 Life Stealing.\r\n',
     "Dark Gift"),
    ("Spells.pfs", 114, 10,
     'Envelopes the target area in a deadly cloud of disease.\r\n',
     'Envelops the target area in a deadly cloud of disease.\r\n',
     "Disease Cloud"),
    ("Spells.pfs", 124, 10,
     'Directs a torrent of fire more intense than even a dragon could product in an arc before'
     ' the caster.\r\n',
     'Directs a torrent of fire more intense than even a dragon could produce in an arc before'
     ' the caster.\r\n',
     "Fire Breath"),
    ("Spells.pfs", 133, 10,
     'Launches a flaming arrow with a solid core at a distant target .\r\n',
     'Launches a flaming arrow with a solid core at a distant target.\r\n',
     "Flaming Arrow"),
    ("Ability.pfs", 56, 5,
     'Other units in the stack gain +1 Attack and +1 Defense per level. The hero also gains '
     "25% of their side's battle XP per Leadership level.\r\n",
     'Other units in the party gain +1 Attack and +1 Defense per level. The hero also gains '
     "25% of their side's battle XP per Leadership level.\r\n",
     "Leadership"),
    ("Ability.pfs", 90, 5,
     'Asleep: the unit cannot act or retaliate and its Defense is lower. It wakes after four '
     'of its own turns, or as soon as it takes damage.\r\n',
     'The unit cannot act or retaliate and its Defense is lower. It wakes after four of its '
     'own turns, or as soon as it takes damage.\r\n',
     "Asleep"),
    ("Ability.pfs", 91, 5,
     'Blessing of Stygia: Physical Protection until the start of its next turn, renewed while '
     'the unit starts its turns on or beside water.\r\n',
     "Physical Protection until the start of the unit's next turn, renewed while it starts its"
     ' turns on or beside water.\r\n',
     "Blessing of Stygia"),
    ("Ability.pfs", 94, 5,
     'Mistform: the unit floats. The next damage it suffers ends Mistform instead of wounding '
     'it.\r\n',
     'The unit floats. The next damage it suffers ends Mistform instead of wounding it.\r\n',
     "Mistform"),
    ("Ability.pfs", 95, 5,
     'Static Shield: Lightning Immunity. A unit that strikes it in melee may be stunned.\r\n',
     'The unit has Lightning Immunity. A unit that strikes it in melee may be stunned.\r\n',
     "Static Shield"),
    ("Ability.pfs", 105, 5,
     'Unit is frozen in place for 3 turns, but the ice boosts Defense. \r\n',
     'Unit is frozen in place for 3 rounds, but the ice boosts Defense.\r\n',
     "Frozen"),
    ("Ability.pfs", 108, 5,
     'Renders the unit less able to Attack or Defend for an entire day.\r\n',
     'Renders the unit less able to Attack or Defend for 3 turns.\r\n',
     "Vertigo"),
    ("Ability.pfs", 128, 5,
     'Attacking strikes now absorb 4 Hitpoints.\r\n',
     'Attacking strikes now absorb 4 hit points.\r\n',
     "Life Stealing"),
    ("Ability.pfs", 136, 5,
     'Forget age spots and wrinkles, with the wonders of Cosmagic surgery you no longer need '
     'to worry about expensive creams and potions claiming to take years off your face.  No, '
     'act now and you can get this remarkable spell for only $9.99. When cast on enemies, this'
     ' spell can be used to track their movements remotely.\r\n',
     'Forget age spots and wrinkles, with the wonders of Cosmagic Scrying you no longer need '
     'to worry about expensive creams and potions claiming to take years off your face.  No, '
     'act now and you can get this remarkable spell for only $9.99. When cast on enemies, this'
     ' spell can be used to track their movements remotely.\r\n',
     "Cosmagic Scrying"),
    ("Ability.pfs", 156, 5,
     'Increases Attack (+5) and Damage (+5) of strikes against the forces of evil.\r\n',
     'Increases Attack and Damage against the forces of evil: +5 each in melee, +2 each at '
     'range.\r\n',
     "Holy Champion"),
    ("Ability.pfs", 157, 5,
     'Increases Attack (+5) and Damage (+5) of strikes against the forces of good.\r\n',
     'Increases Attack and Damage against the forces of good: +5 each in melee, +2 each at '
     'range.\r\n',
     "Unholy Champion"),
    ("Ability.pfs", 161, 5,
     'Spectral Wings: the unit flies. Physical damage against it is increased by half.\r\n',
     'The unit flies. Physical damage against it is increased by half.\r\n',
     "Spectral Wings"),
    ("Ability.pfs", 165, 5,
     'The unit has been summoned and requires mana to maintain. In manual combat, it may be '
     'banished by Dispel Magic.\r\n',
     'The unit has been summoned and requires mana to maintain. In a battle fought by hand, it'
     ' may be banished by Dispel Magic.\r\n',
     "Summoned"),
    ("Ability.pfs", 170, 5,
     'Increases Attack (+5) and Damage (+5) of strikes against the forces of evil.\r\n',
     'Increases Attack and Damage against the forces of evil: +5 each in melee, +2 each at '
     'range.\r\n',
     "Holy Champion (enchantment)"),
    ("Ability.pfs", 171, 5,
     'Increases Attack (+5) and Damage (+5) of strikes against the forces of good.\r\n',
     'Increases Attack and Damage against the forces of good: +5 each in melee, +2 each at '
     'range.\r\n',
     "Unholy Champion (enchantment)"),
    ("Ability.pfs", 179, 5,
     'Gives a single unit Death Strike, +3 Dam, and +3 lifestealing.\r\n',
     'Gives a single unit Death Strike, +3 Dam, and +3 Life Stealing.\r\n',
     "Dark Gift (enchantment)"),
    ("Ability.pfs", 181, 5,
     'Grants +1 xp per turn to units in the stack, other than heroes and Drillmasters.\r\n',
     'Grants +1 xp per turn to units in the party, other than heroes and Drillmasters.\r\n',
     "Drillmaster"),
    ("Ability.pfs", 186, 5,
     'Grants +5 Def against missiles coming from the front or front-left directions. 75% proc '
     'chance in auto combat.\r\n',
     'Grants +5 Def against ranged attacks coming from the front or front-left. 75% chance per '
     'shot in auto-combat.\r\n',
     "Shield"),
    ("Ability.pfs", 205, 5,
     'Rallied: +30 morale for the rest of the battle.\r\n',
     '+30 morale for the rest of the battle.\r\n',
     "Rallied"),
    ("Ability.pfs", 206, 5,
     'Attacking costs 12 movement points instead of ending the turn, and the unit keeps the '
     'rest, but it cannot attack again that round. Manual combat only.\r\n',
     'Attacking costs 12 movement points instead of ending the turn, and the unit keeps the '
     'rest, but it cannot attack again that round. Only in battles fought by hand.\r\n',
     "Skirmisher"),
    ("Ability.pfs", 207, 5,
     'At the start of each of its turns in battle, every enemy within 2 hexes may catch fire, '
     'with the same chance as a Fire Strike hit. In auto-resolve, every enemy in melee reach.\r\n',
     'At the start of each of its turns in battle, every enemy within 2 hexes may catch fire, '
     'with the same chance as a Fire Strike hit. In auto-combat, every enemy in melee reach.\r\n',
     "Searing Aura"),
    ("Ability.pfs", 210, 5,
     'At the start of each of its turns in battle, every enemy within 2 hexes may be frozen, '
     'with the same chance as a Cold Strike hit. In auto-resolve, every enemy in melee reach.\r\n',
     'At the start of each of its turns in battle, every enemy within 2 hexes may be frozen, '
     'with the same chance as a Cold Strike hit. In auto-combat, every enemy in melee reach.\r\n',
     "Rime Aura"),
    ("Ability.pfs", 212, 5,
     'At the start of each of its turns in battle, every enemy within 2 hexes may be poisoned,'
     ' with the same chance as a Poison Strike hit. In auto-resolve, every enemy in melee '
     'reach.\r\n',
     'At the start of each of its turns in battle, every enemy within 2 hexes may be poisoned,'
     ' with the same chance as a Poison Strike hit. In auto-combat, every enemy in melee '
     'reach.\r\n',
     "Smoky Haze"),
    ("Ability.pfs", 213, 5,
     "At the start of an enemy's turn in battle, if it is within 6 hexes and each stands in "
     "the other's front arc, it may be turned to stone: a 50% chance, then a resistance roll "
     'against attack 8. In auto-resolve, every enemy in melee reach. Magic Immunity, war '
     'machines and other Stone Gaze units are immune.\r\n',
     "At the start of an enemy's turn in battle, if it is within 6 hexes and each stands in "
     "the other's front arc, it may be turned to stone: a 50% chance, then a resistance roll "
     'against attack 8. In auto-combat, every enemy in melee reach. Magic Immunity, war '
     'machines and other Stone Gaze units are immune.\r\n',
     "Stone Gaze"),
    ("Ability.pfs", 217, 5,
     'At the start of each of its turns in battle, every enemy within 3 hexes may panic, '
     'rolling 8 against Resistance when adjacent, 6 at 2 hexes and 4 at 3 hexes. Fearless '
     'units are immune. In auto-resolve, every enemy in melee reach rolls at 8.\r\n',
     'At the start of each of its turns in battle, every enemy within 3 hexes may panic, '
     'rolling 8 against Resistance when adjacent, 6 at 2 hexes and 4 at 3 hexes. Fearless '
     'units are immune. In auto-combat, every enemy in melee reach rolls at 8.\r\n',
     "Dread Aura"),
]


def validate_table():
    seen = set()
    for fname, rec, tag, old, new, name in FIXES:
        key = (fname, rec)
        assert key not in seen, "%s: two rows for one record" % name
        seen.add(key)
        assert tag == TAGS[fname], "%s: tag %d is not the text field of %s" % (name, tag, fname)
        texts = (old, new) + EARLIER.get(key, ())
        assert len(set(texts)) == len(texts), "%s: two of the row's texts are the same" % name
        for t in texts:
            assert t.endswith("\r\n") and "\r\n" not in t[:-2], "%s: a text must end CR LF" % name
            t.encode("latin-1")
        if fname == "Spells.pfs":
            assert len(new) - 2 < SPELLBOOK_CLIP, "%s: %d characters, the spellbook clips near %d" % (
                name, len(new) - 2, SPELLBOOK_CLIP)
    assert set(EARLIER) <= seen, "EARLIER names a record that has no row"


def game_dir(arg):
    """The folder that holds Release/.  Default: two levels above build_scripts/, which must be the
    Ziggurat folder (AoWz.exe beside Release/; the vanilla root has no AoWz.exe)."""
    if arg:
        g = os.path.abspath(arg)
    else:
        g = os.path.abspath(os.path.join(HERE, "..", ".."))
        if not os.path.isfile(os.path.join(g, "AoWz.exe")):
            sys.exit("ABORT: the folder two levels above this script holds no AoWz.exe: not the Ziggurat folder")
    if not os.path.isdir(os.path.join(g, "Release")):
        sys.exit("ABORT: no Release folder in the target folder")
    return g


def text_field(fields, tag):
    """(index in fields, text) of the record's one text field: a u32 length, then the bytes."""
    at = [i for i, (t, _b) in enumerate(fields) if t == tag]
    if len(at) != 1:
        raise ValueError("the record has %d fields with tag %d" % (len(at), tag))
    v = fields[at[0]][1]
    if len(v) < 4 or struct.unpack_from("<I", v)[0] != len(v) - 4:
        raise ValueError("tag %d is not a length-prefixed text" % tag)
    return at[0], v[4:].decode("latin-1")


def dir_shape(body):
    """(small directory entries, wide directory entries) of a record body."""
    n = body[0]
    return n & 0x7F, struct.unpack_from("<I", body, 1)[0] if n & 0x80 else 0


def load(path):
    """(file bytes, base, index entries, record bodies); aborts unless the file rebuilds exactly."""
    d = open(path, "rb").read()
    base, ent, bodies = split(d)                         # refuses a file whose CRC is already wrong
    if any(encode_dir(*decode_dir(b, False)) != b for b in bodies) or join(d, base, ent, bodies) != d:
        sys.exit("ABORT: %s does not rebuild byte for byte from its parts; not rewritten" % os.path.basename(path))
    return d, base, ent, bodies


def main():
    ap = argparse.ArgumentParser(description="Card texts brought in line with the engine (2026-12-17)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="write the pending rows (default: dry run)")
    g.add_argument("--undo", action="store_true", help="put back the text each row replaced")
    ap.add_argument("--game", metavar="DIR", help="another folder that holds Release/ (a scratch copy)")
    a = ap.parse_args()
    validate_table()
    game = game_dir(a.game)
    print("build_card_texts_2026_12_17 -- %d card texts%s" % (len(FIXES), " (scratch copy)" if a.game else ""))

    loaded = {}
    for fname in TAGS:
        path = os.path.join(game, "Release", fname)
        if not os.path.isfile(path):
            sys.exit("ABORT: Release/%s not found" % fname)
        d, base, ent, bodies = load(path)
        loaded[fname] = (path, d, base, ent, bodies, {e[0]: i for i, e in enumerate(ent)})

    # each row's state, read from the file as it is now
    states, foreign = [], 0
    for fname, rec, tag, old, new, name in FIXES:
        _path, _d, _base, _ent, bodies, index = loaded[fname]
        try:
            if rec not in index:
                raise ValueError("no such record")
            cur = text_field(decode_dir(bodies[index[rec]], False)[1], tag)[1]
        except ValueError as e:
            cur = "<%s>" % e
        st = ("new" if cur == new else "old" if cur == old
              else "mid" if cur in EARLIER.get((fname, rec), ()) else "FOREIGN")
        states.append(st)
        mark = {"new": "[= ]", "old": "[  ]", "mid": "[- ]", "FOREIGN": "[x ]"}[st]
        word = {"new": "installed", "old": "holds the old text" if a.undo else "pending",
                "mid": "holds an earlier text of this script" + ("" if a.undo else ", pending"),
                "FOREIGN": "holds none of the row's texts"}[st]
        print("%s %-11s rec %3d tag %2d  %-29s %s" % (mark, fname, rec, tag, name, word))
        to = old if a.undo else new
        if st == "FOREIGN":
            foreign += 1
            print("       found %r" % cur)
        elif cur != to:
            print("       - (%3d) %r\n       + (%3d) %r" % (len(cur) - 2, cur, len(to) - 2, to))
    if foreign:
        sys.exit("ABORT: %d of %d texts were edited elsewhere; nothing written" % (foreign, len(FIXES)))
    n_new = states.count("new")
    print("state: %s" % ("INSTALLED" if n_new == len(FIXES) else "NOT INSTALLED" if n_new == 0
                         else "PARTLY INSTALLED (%d of %d)" % (n_new, len(FIXES))))
    if not (a.apply or a.undo):
        print("(dry run -- nothing written)")
        return 0

    # plan both files completely before either is written
    outs = []
    for fname, tag in TAGS.items():
        path, d, base, ent, bodies, index = loaded[fname]
        new_bodies, want, grow = list(bodies), {}, 0
        for _f, rec, _t, old, new, _name in (r for r in FIXES if r[0] == fname):
            to = old if a.undo else new
            i = index[rec]
            prefix, fields = decode_dir(new_bodies[i], False)
            at, cur = text_field(fields, tag)
            if cur == to:
                continue                                  # this row already holds the target text
            fields[at] = (tag, struct.pack("<I", len(to)) + to.encode("latin-1"))
            new_bodies[i] = encode_dir(prefix, fields)
            want[rec] = to
            grow += len(to) - len(cur)
        if not want:
            continue
        out = join(d, base, ent, new_bodies)
        # ---- verify before write
        if [r for r, _b in pfs.parse_index(out)] != [e[0] for e in ent]:
            sys.exit("ABORT: %s: the record list changed; nothing written" % fname)
        _b2, ent2, bodies2 = split(out)
        if len(out) - len(d) != grow or zlib.crc32(out[4:]) & 0xFFFFFFFF != PFS_RESIDUE:
            sys.exit("ABORT: %s: size or CRC is not what the rows give; nothing written" % fname)
        for (rid, *_r), was, now in zip(ent2, bodies, bodies2):
            if rid not in want:
                if was != now:
                    sys.exit("ABORT: %s: record %d changed and has no row; nothing written" % (fname, rid))
                continue
            (p0, f0), (p1, f1) = decode_dir(was, False), decode_dir(now, False)
            same = (p0 == p1 and [t for t, _v in f0] == [t for t, _v in f1]
                    and all(x == y for x, y in zip(f0, f1) if x[0] != tag)
                    and dir_shape(was) == dir_shape(now)
                    and encode_dir(p1, f1) == now and text_field(f1, tag)[1] == want[rid])
            if not same:
                sys.exit("ABORT: %s: record %d is not the planned edit (a directory offset past 255 "
                         "changes the directory's shape); nothing written" % (fname, rid))
        outs.append((fname, path, d, out, len(want)))
    if not outs:
        print("nothing to do")
        return 0
    for fname, path, d, out, n in outs:
        P.write_atomic(path, out, expect=d)
        print("%s Release/%s: %d text%s, %d -> %d B, every other record identical, CRC repaired"
              % ("UNDONE " if a.undo else "APPLIED", fname, n, "" if n == 1 else "s", len(d), len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
