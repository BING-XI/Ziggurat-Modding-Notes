#!/usr/bin/env python3
r"""
build_heroic_rebalance.py -- heroic options rewritten slot by slot on the owner's word.  Data only:
Ziggurat/Release/Unitres.pfs.  build_heroic_options.py fills EMPTY slots and leaves every filled
one alone, so an approved change to a filled slot goes through this script.  It is the writer of the
review begun 2026-12-12 against Zig notes/14-ability-ratings.md; a race joins CHANGES below once the
owner has approved that race's options.

    python build_scripts/build_heroic_rebalance.py                  dry run (prints every slot)
    python build_scripts/build_heroic_rebalance.py --only 180-189   dry run, those record ids only
    python build_scripts/build_heroic_rebalance.py --apply [--only ...]
    python build_scripts/build_heroic_rebalance.py --undo [--only ...]          restores BEFORE (dry run)
    python build_scripts/build_heroic_rebalance.py --undo --apply [--only ...]

THE GUARD  A slot is rewritten only while its CONTENT still equals what it held when the owner
approved the change: the set of (ability, level) and the six deltas, read back from the file and
compared with BEFORE.  Never the bytes: AoWzEd re-saves a levelled owner in a wider directory form
with the same content (23 slots between 2026-12-12 23:10 and 2026-12-13 01:10), which is why
build_heroic_options.py's byte-exact slot_is reports a few of its own slots as "kept".  A slot edited
since the approval is reported as kept and left alone; one already in the target state is "same".
--undo is the same guard the other way round: it restores BEFORE only in a slot that still holds
AFTER or an EARLIER content, so an edit made after the change survives an undo.  A BEFORE owner
that AoWzEd had saved comes back in the editor's form (EDITOR_SAVED), so the undo gives the file
back byte for byte.  A row's fourth element, EARLIER, is for a slot changed twice: every content it
lists was approved in its turn.  Forward takes any of them to AFTER and undo takes any of them back
to BEFORE, so a slot is one row however often it changed, and BEFORE stays what it held before this
script first touched it.

Each new content passes build_heroic_options.py's writer rules before it is written (a single-level
ability not already held on the ranks; a levelled one above the level held there
and under its cap; at most three abilities; deltas in -10..+10), is built with its owner_bytes, and
the record's heroic tail is written in the editor's order (heroic_record).  Zero deltas are not
written.  build_heroic_options.py's OPTIONS rows for a rebalanced type are kept equal to AFTER, so
that script reads the slot as its own ("same") and never refills it.

Whole-file rebuild (build_heroic_spellcasting.py's codec): the index and every directory are
re-derived each run, the unmodified file must rebuild byte for byte before anything is written, every
record but the changed ones is proved identical, a changed record keeps every tag outside the heroic
tail byte for byte and every option it does not name by content, each written slot is read back from
the new bytes, a second pass must find nothing to do, and the file on disk must still be the bytes
that were read when it is written (then read back once more).  On --apply a running game or editor is
closed first (aowepack_patch.kill_aow: they lock the file).

A unit that is already heroic keeps the option it took: a Unitres edit reaches the units that turn
heroic from now on.

Goblins (records 180-189), applied 2026-12-13 at the owner's word ("implement these Goblin options")
after the worked sample: 13 of the race's 30 options change and 17 stay as drafted on 2026-12-11.
Every HP +4 and every Resistance delta of the race came off, both bare-armour options were replaced,
and Rally stays only on the Shaman, the tribe's leader-figure.  By the ratings as the owner moved
them that day (Round Attack 3, Lifestealing 3.5) the gap between a type's best and worst option
falls from 2.1 to 1.3 on average.  Unitres.pfs went from 192374 B (md5 5254e6ee9bd12df2efa833ec2f99997e)
to 192370 B (42071a15c5248072dbd8b8bc9b1e05e3); a dry run of --undo on the applied file reproduces
the first byte for byte (until he edited four of the slots himself, at 11:14).  Not tested in game.

Later the same day, at the owner's word, on two rulings of his that are in 13-heroic-options-standard.md
(Skirmisher only for a unit with a ranged attack; Entangle and Entangle Strike are Life-themed):
- Two Goblin options that broke the first.  The Wolf Rider's option 3 is back at its draft, so 12 of
  the race's 30 options differ from the draft; the Wyvern Rider takes True Seeing + Concealment with
  MV +4 in option 1 and Skirmisher with its Poison Darts in option 3.  By the ratings the race's gap
  between a type's best and worst option is 1.4 after this (1.3 before it): the Wyvern Rider 2.5 /
  5.0 / 5.0 and the Wolf Rider 5.0 / 3.0 / 3.0 are the wide ones.
- The Undead (198-206, 220, 248, 249; the Demon 205 is the owner's own data and has no row): 17 of
  the race's 32 options change and 15 stay, the three columns martial, rogue, magic where the type
  fits it.  The Doom Priest, the Wraith and the Bone Ram stay as drafted.
20 slots on 10 unit types.  Unitres.pfs went from 192564 B (md5 64c7dd87e6795ca741360f30129b707f)
to 192546 B (624dc5b875c57fcb64376fb95d625c30).  A dry run of --undo plans 27 slots, leaves the four
Goblin options the owner edited alone, and gives the same bytes from the file as it was before this
second apply and from the file as written.  Not tested in game.

The same evening, on his ruling that Skirmisher is for a unit with a ranged attack, the ten options
of other types that broke it were changed at his word ("go ahead and change all 10"): one option
each, Skirmisher off and what replaces it keeping the option's direction (the rows below).  He
ruled at the same time that True Seeing is a magical ability, not mundane sight -- it had been
proposed beside Night Vision on the Swamp Wyvern and the Great Eagle -- and that the Fairy Dragon
has Lucky from its base, not in an option (build_base_abilities.py).  Unitres.pfs went from 192546 B
(md5 624dc5b875c57fcb64376fb95d625c30) to 192542 B (cd00f1e3ab85c8fe928aa1fdfccefa48); ten records
differ, heroic tags only, and an audit of the written file finds no option left that gives
Skirmisher to a unit without a ranged attack.  Not tested in game.

2026-12-15, the ALWAYS SET REMOVED on the owner's ruling (build_heroic_always_off.py; Zig
notes/13-heroic-options-standard.md): a Marksmanship option had been costed against the type's
Always level, one above gold, so five rows' Marksmanship went down one level with the data and each
still stands as many levels over gold -- by the ratings the same worth as the day it was approved.
Each row's former AFTER is its EARLIER now: the Goblin Darter's option 3, the Troll's option 3, the
Goblin Wyvern Rider's option 3, the Undead Archer's option 1 and the Undead Skull Thrower's option
2.  The Darter's option 3 was the owner's own by then (Concealment added) and is read as kept, as
before; build_heroic_always_off.py took its level down.

2026-12-17, THE HUMANS (records 0-6 and 8-10), on the owner's word.  Shown the race's thirty
options with their ratings, he ruled the band ("Sure, go ahead") and that Channeling may sit beside
the Spell Casting progression ("we can totally add channeling").  18 of the 30 change and 12 stay;
the Air Galley (7) was in the band already.  THE BAND: 3.0 to 5.5 by the ratings, a type's three
within about 2.5 of each other; a stat delta comes off before an ability does, and a two-ability
option that is the type's signature may stand at 6.0 (the Priest's two dark options).  Seven
changes follow rulings later than his edits: the Crossbowman's and the Archer's Marksmanship
options (owner 2026-12-15); no HP delta on the Pikeman's 1, the Cavalier's 2 and 3 and the
Charlatan's 3; Magic Immunity outside a mage-hunter package off the Charlatan's 1.  Eleven are the
band.  Defaults the session took, each one row to change: the Archer's Extra Shots seat goes to
the progression, as on the Undead Archer; every progression is two levels over Gold, as on the
owner's Musketeer; his Rally options on the Man-at-Arms and the Zweihander are untouched, both
holding Leadership on their medals, though heroic_units.py does not call either a leader.
Unitres.pfs went from 187727 B (md5 7ad732562b3d4c2e35416e9181cfbd80) to 187790 B
(d5e4b1082b460e64d4d706daf55846c9), rehearsed on a copy first, where --undo gives the first file
back byte for byte; it plans the same eighteen on the live file.  Seven BEFORE owners are AoWzEd's
own form (SAVED below): without them the undo came back 66 bytes short, the same content in this
script's form.  Launch test only: the main window at 2.3 s from a hidden copy.  One of the day's
eleven launches with this file did not reach it (spinning before the main form, its log the same
as the others'); the other ten did, six of them first launches in new prefixes, and the cause is
not known.
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names
import heroicchoice as G
import build_heroic_options as HO
from aowepack_patch import kill_aow
from build_heroic_spellcasting import TARGET, GAME, decode_dir, encode_dir, split, join

# (record id, name) -> [(option slot 1..3, BEFORE, AFTER [, EARLIER])].  A content is ([ability or
# (ability, level)], {stat: delta}) in build_heroic_options.py's row form: no abilities with deltas
# set is a stat-only option.  BEFORE is what the slot held when the owner approved the change and is
# the guard; AFTER is what it is to hold, and what --undo takes off again.  EARLIER lists the
# contents the slot held between the two, each approved in its turn.  No option is named here
# (owner 2026-12-13): a comment gives its rating before and after, and the reason.
CHANGES = {
    # ---- Goblins (the owner's word 2026-12-13; totals by Zig notes/14-ability-ratings.md) -----------
    (180, "Goblin Darter"): [
        # 7.0 -> 4.5: it reached Marksmanship IV in its Always set, so 6 was two levels
        # (2026-12-15: the Always set is gone and the level went 5 -> 4 with it; still 4.5)
        (3, (["Assassin", ("Marksmanship", 6)], {}),
            (["Assassin", ("Marksmanship", 4)], {}),
            [(["Assassin", ("Marksmanship", 5)], {})]),
    ],
    (181, "Goblin Shaman"): [
        # 3.5 -> 4.0: Mantle of Gloom is the Priest's stealth theme; the poison miasma is its own
        (2, (["Mantle of Gloom", ("Thaumaturgy", 3)], {"Resistance": 1}),
            (["Smoky Haze", ("Thaumaturgy", 3)], {"Defense": 1})),
        # 4.0 -> 3.5: Rally stays, and the RES +1 came off
        (3, (["Rally", "Lucky"], {"Resistance": 1}), (["Rally", "Lucky"], {})),
    ],
    (182, "Goblin Wolf Rider"): [
        # 3.0 -> 3.0, by way of 4.5: Poison Strike with Attack +1 is the draft again.  Skirmisher
        # was added at the first apply and came off the same evening: the owner ruled Skirmisher for
        # a unit with a ranged attack only, and the Wolf Rider has none.
        (3, (["Poison Strike"], {"Attack": 1}), (["Poison Strike"], {"Attack": 1}),
            [(["Poison Strike", "Skirmisher"], {})]),
    ],
    (183, "Goblin Spearman"): [
        # 3.0 -> 3.5: HP +4 off
        (1, (["Monster Slaying"], {"Hits": 4}), (["Monster Slaying"], {"Damage": 1})),
        # 1.5 -> 3.5: bare armour was the weak option, and a spear parries
        (2, ([], {"Defense": 2, "Moves": -4}), (["Parry"], {"Defense": 1})),
        # 5.0 -> 4.5: Rally out for Assassin, as the owner said on 2026-12-12
        (3, (["Fearless", "Rally"], {"Resistance": 2}), (["Assassin", "Fearless"], {})),
    ],
    (184, "Troll"): [
        # 4.0 -> 4.5: HP +4 off
        (1, (["Lifestealing"], {"Hits": 4}), (["Lifestealing"], {"Attack": 1})),
        # 2.25 -> 4.0: one boulder is a quarter chance of a second, for a malus; its medals
        # are all Marksmanship, and it held IV in its Always set (gone 2026-12-15: 6 -> 5)
        (3, (["Extra Shots"], {"Defense": -1, "Moves": -2}), ([("Marksmanship", 5)], {}),
            [([("Marksmanship", 6)], {})]),
    ],
    (185, "Goblin Wyvern Rider"): [
        # 3.0 -> 2.5: Skirmisher came off, by the owner's rule of 2026-12-13 (the rider holds no
        # ranged attack); it sees what hides, and is not seen itself
        (1, (["Skirmisher"], {"Moves": 4}), (["True Seeing", "Concealment"], {"Moves": 4})),
        # 3.5 -> 5.0: Skirmisher moves in with the darts, the one option that brings a ranged
        # attack; the Defence +1 came off for it.  (2026-12-15: the Always set is gone and
        # Marksmanship went 5 -> 4 with it; still 5.0)
        (3, (["Poison Darts", ("Marksmanship", 5)], {"Defense": 1}),
            (["Poison Darts", ("Marksmanship", 4), "Skirmisher"], {}),
            [(["Poison Darts", ("Marksmanship", 5), "Skirmisher"], {})]),
    ],
    (187, "Karagh"): [
        # 4.0 -> 3.5: HP +4 off
        (2, (["Lifestealing"], {"Hits": 4}), (["Lifestealing"], {})),
        # 4.5 -> 4.5: Defence for Resistance
        (3, (["Magic Protection", "Mental Discipline"], {"Resistance": 2}),
            (["Magic Protection", "Mental Discipline"], {"Defense": 1})),
    ],
    (188, "Goblin Big Beetle"): [
        # 1.5 -> 4.0: bare armour was the weak option
        (1, ([], {"Defense": 2, "Moves": -4}), (["Razor Plate"], {"Defense": 2, "Moves": -4})),
    ],
    (189, "Goblin Butcher"): [
        # 3.5 -> 4.0: HP +4 off
        (2, (["Cause Fear"], {"Hits": 4}), (["Cause Fear"], {"Attack": 1})),
    ],

    # ---- Undead (the owner's word 2026-12-13; the Demon 205 is his own data and has no row).  Where
    # the type fits it the three columns are martial, rogue, magic (13-heroic-options-standard.md,
    # "Rulings of 2026-12-13").  Mental Discipline is 4 on these: 14-ability-ratings.md.
    (198, "Undead Archer"): [
        # 2.25 -> 5.0: Extra Shots on a two-shot bow, for DEF -1 and MV -2, was the weak option;
        # VI was two levels over the IV of its Always set (gone 2026-12-15: 6 -> 5; still 5.0)
        (1, (["Extra Shots"], {"Defense": -1, "Moves": -2}), ([("Marksmanship", 5)], {}),
            [([("Marksmanship", 6)], {})]),
        # 10.0 -> 4.0: VIII was four levels over IV; a way over walls and the move after the shot,
        # which its Archery allows (owner 2026-12-13)
        (2, ([("Marksmanship", 8)], {}), (["Wall Climbing", "Skirmisher"], {})),
    ],
    (200, "Undead Knight"): [
        # 1.5 -> 3.0: bare armour was the weak option
        (2, ([], {"Defense": 2, "Moves": -4}), (["Mantle of Gloom", "Concealment"], {"Moves": 4})),
        # 2.5 -> 4.0: Mantle of Gloom moved up to option 2, with Concealment
        (3, (["Mantle of Gloom"], {"Moves": 4}), (["Dread Aura"], {})),
    ],
    (201, "Undead Swordsman"): [
        # 1.5 -> 4.0: bare armour was the weak option; Death Strike moved up from option 2
        (1, ([], {"Defense": 2, "Moves": -4}), (["Death Strike"], {"Attack": 1})),
        # 4.0 -> 3.0: a proposed Skirmisher was withdrawn, the unit having no ranged attack
        (2, (["Death Strike"], {"Attack": 1}), (["Assassin", "Concealment"], {"Moves": 4})),
        # 6.5 -> 5.0: Rally is for a unit that leads others
        (3, (["Rally", "Mental Discipline"], {"Resistance": 2}), (["Mental Discipline"], {"Resistance": 2})),
    ],
    (202, "Hell Hound"): [
        # 3.5 -> 4.5: Charge in the first column; Searing Aura is the Demon's option 2, the owner's
        (1, (["Searing Aura"], {"Attack": 1}), (["Charge"], {"Attack": 1})),
    ],
    (203, "Undead Reaper"): [
        # 3.5 -> 4.0: Death Strike in the first column; Thaumaturgy 3 moved down to option 3
        (1, ([("Thaumaturgy", 3)], {"Resistance": 1}), (["Death Strike"], {"Attack": 1})),
        # 6.25 -> 4.25: Mantle of Gloom came off; Invisibility alone, with its Moves
        (2, (["Mantle of Gloom", "Invisibility"], {"Moves": 2}), (["Invisibility"], {"Moves": 2})),
        # 2.5 -> 3.0: Conjurer came off for the Thaumaturgy 3 of option 1
        (3, (["Conjurer"], {"Resistance": 2}), ([("Thaumaturgy", 3)], {})),
    ],
    (204, "Undead Bone Horror"): [
        # 3.5 -> 4.0: HP +4 off
        (1, (["Round Attack"], {"Hits": 4}), (["Round Attack"], {"Attack": 1})),
        # 2.0 -> 3.0: Smoky Haze moved down to option 3.  It holds Black Breath, so Skirmisher is
        # the owner's to give, with Moves; a proposed Entangle Strike was withdrawn, Life-themed
        (2, (["Smoky Haze"], {}), (["Skirmisher"], {"Moves": 4})),
        # 4.0 -> 4.0: Smoky Haze with two levels of Thaumaturgy, for its breath and its Death Strike
        (3, (["Razor Plate"], {"Defense": 2, "Moves": -4}), (["Smoky Haze", ("Thaumaturgy", 2)], {})),
    ],
    (220, "Undead Mummy"): [
        # 2.5 -> 3.0: Defence for Resistance
        (1, (["Smoky Haze"], {"Resistance": 1}), (["Smoky Haze"], {"Defense": 1})),
        # 4.0 -> 3.5: HP +4 off.  It has no second column: no ranged attack for Skirmisher, and
        # Entangle Strike is Life-themed (the owner, 2026-12-13)
        (2, (["Lifestealing"], {"Hits": 4}), (["Lifestealing"], {})),
    ],
    (248, "Undead Skull Thrower"): [
        # 8.0 -> 4.0: VI was two levels over the IV of its Always set (gone 2026-12-15: 6 -> 5;
        # still 4.0)
        (2, ([("Marksmanship", 8)], {}), ([("Marksmanship", 5)], {}),
            [([("Marksmanship", 6)], {})]),
    ],

    # ---- Skirmisher without a ranged attack: one option each, of ten other types (the owner's ruling
    # of 2026-12-13, applied that evening on his word to all ten at once).  Skirmisher comes off and
    # what replaces it keeps the option's own direction.  True Seeing is a magical ability (the owner,
    # the same day), so it is not put beside mundane sight here.  The Vision options of the Frostling
    # Sherpa and the Halfling Cockatrice Hussar are written here, not by build_vision_levels.py.
    (47, "Frostling Sherpa"): [
        # 3.75 -> 3.0: its fourth terrain, and the sight of a guide
        (1, (["Forestry", "Skirmisher"], {"Moves": 2}), (["Forestry", ("Vision", 5)], {"Moves": 4})),
    ],
    (61, "Swamp Wyvern"): [
        # 3.0 -> 2.5: a night hunter of the swamp, unseen in it
        (1, (["Skirmisher"], {"Moves": 4}), (["Night Vision", "Concealment"], {"Moves": 4})),
    ],
    (79, "Unicorn"): [
        # 6.75 -> 4.25: Skirmisher off; Invisibility alone, with its Moves
        (3, (["Invisibility", "Skirmisher"], {"Moves": 2}), (["Invisibility"], {"Moves": 2})),
    ],
    (99, "Halfling Cockatrice Hussar"): [
        # 3.0 -> 3.0: the scout option, Vision three levels over its base
        (1, (["Skirmisher"], {"Moves": 4}), ([("Vision", 5)], {"Attack": 1, "Moves": 4})),
    ],
    (132, "Valkyrie"): [
        # 3.0 -> 3.5: a ward, of body and of mind
        (2, (["Skirmisher"], {"Moves": 4}), (["Magic Protection", "Mental Discipline"], {})),
    ],
    (222, "Black Spider"): [
        # 2.75 -> 2.75: an ambush predator
        (1, (["Skirmisher"], {"Moves": 2}), (["Assassin", "Concealment"], {"Moves": 2})),
    ],
    (227, "Water Elemental"): [
        # 4.25 -> 4.5: Skirmisher off, and with it a Swimming that granted nothing (Liquid Body swims)
        (3, (["Swimming", "Skirmisher"], {"Moves": 2}), (["Fearless", "Magic Protection"], {})),
    ],
    (234, "Great Eagle"): [
        # 3.0 -> 3.0: the keenest sight there is, by night as by day
        (2, (["Skirmisher"], {"Moves": 4}), (["Night Vision", ("Vision", 9)], {"Moves": 4})),
    ],
    (271, "Fairy Dragon"): [
        # 3.0 -> 3.0: Skirmisher off.  Lucky, first proposed here, is the type's from the start
        # instead (build_base_abilities.py, the owner's word); Thaumaturgy is for its poison and web
        (3, (["Skirmisher"], {"Moves": 4}), ([("Thaumaturgy", 3)], {})),
    ],
    (274, "Azrac Scorpion Man"): [
        # 3.0 -> 3.0: a lurker in the desert
        (2, (["Skirmisher"], {"Moves": 4}), (["Assassin", "Concealment"], {"Moves": 4})),
    ],

    # ---- Humans (records 0-6, 8-10; the owner's word 2026-12-17, "Sure, go ahead" on the band).  His
    # own options of 2026-10-30, the standard's examples, read against 14-ability-ratings.md: 18 of
    # the 30 change, 12 stay.  THE BAND (owner, that day): 3.0 to 5.5, a type's three within about
    # 2.5 of each other; a stat delta comes off before an ability does, and a two-ability option that
    # is the type's signature may stand at 6.0.  The Air Galley (7) is in the band already.
    (0, "Human Crossbowman"): [
        # 7.0 -> 5.5: the band; RES +3 off before an ability
        (1, (["Magic Immunity", "Magebane"], {"Resistance": 3}), (["Magic Immunity", "Magebane"], {})),
        # 2.5 -> 4.0: a bare Fearless, and the type holds Marksmanship: its progression is one of the
        # options (owner 2026-12-15), two levels over the III of its gold medal as on the Musketeer
        (3, (["Fearless"], {}), ([("Marksmanship", 5)], {})),
    ],
    (10, "Human Archer"): [
        # 3.5 -> 5.0: the Marksmanship progression takes Extra Shots' seat, as on the Undead Archer;
        # the weak bow rates it 2.5 a level
        (1, (["Extra Shots"], {}), ([("Marksmanship", 5)], {})),
    ],
    (4, "Human Pikeman"): [
        # 3.0 -> 3.5: no HP delta (owner 2026-12-12); Damage +1, as on the Goblin Spearman
        (1, (["Monster Slaying"], {"Hits": 4}), (["Monster Slaying"], {"Damage": 1})),
        # 8.0 -> 5.5: the band; RES +2 off first, then Magebane: the three abilities alone are 7.0
        (2, (["Magic Immunity", "Magic Strike", "Magebane"], {"Resistance": 2}),
            (["Magic Immunity", "Magic Strike"], {})),
        # 2.5 -> 3.5: lifted into the band; Defence for a line troop
        (3, (["Drillmaster"], {"Defense": 1}), (["Drillmaster"], {"Defense": 2})),
    ],
    (3, "Human Man-at-Arms"): [
        # 1.5 -> 3.5: lifted into the band; the bare armour stays bare as the owner shaped it (the
        # Parry that lifted the Goblin Spearman's is held at Gold here)
        (1, ([], {"Defense": 2, "Moves": -4}), ([], {"Defense": 4, "Moves": -4})),
        # 2.5 -> 3.5: lifted into the band
        (2, (["Razor Plate"], {}), (["Razor Plate"], {"Defense": 1})),
    ],
    (2, "Human Lancer"): [
        # 7.0 -> 5.5: the band; DAM +1 and RES +1 off, the cavalry's MV +4 stays
        (2, (["Fearless", "Monster Slaying"], {"Damage": 1, "Moves": 4, "Resistance": 1}),
            (["Fearless", "Monster Slaying"], {"Moves": 4})),
        # 6.0 -> 5.0: the band; DEF +1 off the first-ranged-attack bundle, as on the Wyvern Rider
        (3, (["Throw Javelin", ("Marksmanship", 4), "Skirmisher"], {"Defense": 1}),
            (["Throw Javelin", ("Marksmanship", 4), "Skirmisher"], {})),
    ],
    (8, "Human Musketeer"): [
        # 2.25 -> 3.25: lifted into the band with the shot's weight; the named malus stays
        (1, (["Extra Shots"], {"Defense": -1, "Moves": -2}),
            (["Extra Shots"], {"Defense": -1, "Moves": -2, "Damage": 1})),
    ],
    (1, "Human Priest"): [
        # 2.5 -> 4.0: lifted into the band; Channeling is the owner's word (2026-12-17)
        (1, ([("Spell Casting", 2)], {}), ([("Spell Casting", 2), ("Channeling", 1)], {"Resistance": 1})),
        # 8.0 -> 6.0: the band's exception for a two-ability signature option (owner 2026-12-17):
        # both abilities stay, the stat delta comes off
        (2, (["Cause Fear", "Round Attack"], {"Attack": 2}), (["Cause Fear", "Round Attack"], {})),
        # 6.25 -> 6.0: as option 2
        (3, (["Mantle of Gloom", "Invisibility"], {"Moves": 2}), (["Mantle of Gloom", "Invisibility"], {})),
    ],
    (5, "Human Charlatan"): [
        # 6.5 -> 4.0: Magic Immunity outside a mage-hunter package came off and the option fell under
        # the band; Channeling 1 and RES +1 lift it (Channeling: the owner's word, 2026-12-17)
        (1, (["Magic Immunity", ("Spell Casting", 3)], {}),
            ([("Spell Casting", 3), ("Channeling", 1)], {"Resistance": 1})),
        # 4.5 -> 4.0: no HP delta (owner 2026-12-12), and the type's own progression: Thaumaturgy IV
        # over the III of its gold medal, with the Eldritch Strike it strengthens (owner-endorsed
        # 2026-11-02, on this type)
        (3, (["Swimming", "Eldritch Strike"], {"Hits": 4, "Moves": 4}),
            ([("Thaumaturgy", 4), "Eldritch Strike"], {"Attack": 1})),
    ],
    (6, "Human Cavalier"): [
        # 3.0 -> 4.0: no HP delta (owner 2026-12-12); Damage +1 and RES +1 season the hunt
        (2, (["Monster Slaying"], {"Hits": 4}), (["Monster Slaying"], {"Damage": 1, "Resistance": 1})),
        # 3.0 -> 4.0: no HP delta; the heavy-armour pattern in its place
        (3, (["Razor Plate"], {"Hits": 4}), (["Razor Plate"], {"Defense": 2, "Moves": -4})),
    ],
}

# Slots whose BEFORE owner AoWzEd had saved.  It writes a level record's tag above 0x7F as a wide
# directory entry, where build_heroic_options.owner_bytes writes it small (the engine reads both);
# --undo restores such an owner in the editor's form, so the file comes back byte for byte.
EDITOR_SAVED = {(181, 2), (203, 1)}   # the Goblin Shaman's option 2 and the Reaper's option 1:
                                      # a levelled ability whose level record tag is above 0x7F

# BEFORE owners kept as the editor saved them, for an undo that is byte for byte.  The owner
# authored the Humans in AoWzEd, whose owner form is no rule: its bitset has grown by the slot's
# own editing history (sizes 195, 197, 200 where this script writes 172, 113, 112), so editor_form
# cannot derive it.  --undo writes these back; forward and the content guard read them by content.
# For a slot the owner authored in the editor, take its live owner's hex before the first apply.
SAVED = {
    (1, 2): ("02020003049300000000000000000008000000000000000400000000"),   # Human Priest, 28 B
    (1, 3): ("0202000304c30000000000000400004000000000000000000000000000000000"
            "0000"),   # Human Priest, 34 B
    (2, 2): ("0202000304c50000000000000000000000080000000000010000000000000000"
            "0000"),   # Human Lancer, 34 B
    (3, 1): ("02020003044e00000000000000000000000000"),   # Human Man-at-Arms, 19 B
    (4, 3): ("0202000304c30000000000000000000000000000000000000000000000000800"
            "0000"),   # Human Pikeman, 34 B
    (5, 1): ("0402000304310e661a4c00000040000000000010000000000000000100000034"
            "00000001200200020a000b01033400"),   # Human Charlatan, 47 B
    (6, 2): ("0202000304c80000000000000000000000000000000000010000000000000000"
            "0000"),   # Human Cavalier, 34 B
}


def editor_form(owner):
    """The same owner with every tag above 0x7F written as a wide entry, as AoWzEd saves it."""
    prefix, fields = decode_dir(owner, top=False)
    small, wide, off = [], [], 0
    for t, b in fields:
        if t > 0x7F or wide or off > 0xFF:
            wide.append(struct.pack("<II", t, off))
        else:
            small.append(bytes([t, off]))
        off += len(b)
    head = bytes([len(small) | (0x80 if wide else 0)])
    if wide:
        head += struct.pack("<I", len(wide))
    return prefix + head + b"".join(small) + b"".join(wide) + b"".join(b for _, b in fields)


def content(F, k):
    """A slot by content: ([(id, level or None)] ascending, {stat index: delta}).  A level is read
    from its TMultiLevelAbilityData record inside the owner, as build_heroic_options.held does."""
    owner = F.get(G.OWNER_TAGS[k])
    abil = []
    if owner not in (None, b"\0"):
        f = pfs.parse_dir(owner, top=False)
        for a in pfs.abilities_of(f):
            lv = None
            if a + 0x32 in f:
                rec = pfs.parse_dir(f[a + 0x32], top=True)
                if struct.unpack_from("<I", f[a + 0x32])[0] == HO.MULTILEVEL_DATA and 0x0A in rec:
                    lv = rec[0x0A][0]
            abil.append((a, lv))
    deltas = {i: struct.unpack("b", F[G.stat_tag(k, i)])[0] for i in range(G.NSTATS)
              if G.stat_tag(k, i) in F and F[G.stat_tag(k, i)] != b"\0"}
    return sorted(abil), deltas


def spec(abil, deltas):
    """A BEFORE or AFTER pair in the form content() returns."""
    return HO.normalise(abil), {HO.STAT[s]: v for s, v in deltas.items() if v}


def chain(row):
    """The contents a slot has held with the owner's approval, in order: BEFORE, each EARLIER one,
    AFTER."""
    return [spec(*c) for c in [row[1]] + list(row[3] if len(row) > 3 else []) + [row[2]]]


def check(name, slot, abil, deltas, have, caps, names, rules):
    """The writer's limits, always; the writer's rules against what the type holds, for a new content."""
    assert len(abil) <= G.MAX_ABILITIES and all(
        G.DELTA_MIN <= v <= G.DELTA_MAX for v in deltas.values()), (name, slot)
    assert abil or deltas, f"{name} option {slot}: an empty slot is not this script's to write"
    if not rules:
        return
    for a, lv in abil:
        if lv is None:
            assert a not in have, f"{name} option {slot}: already holds {names[a]}"
        else:
            assert lv > have.get(a, 0) and lv <= caps.get(a, lv), \
                f"{name} option {slot}: {names[a]} {lv} vs held {have.get(a, 0)}, cap {caps.get(a)}"


ONLY = None                                      # --only: the record ids to touch (None = all)


def plan(rid, body, undo, caps, names):
    """(the record with this script's changes, or None; [(status, line)])."""
    if ONLY is not None and rid not in ONLY:
        return None, []
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    F = dict(fields)
    name = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    rows = CHANGES.get((rid, name))
    if rows is None:
        if any(r == rid for r, _ in CHANGES):
            raise SystemExit(f"[ERR] record {rid} is {name!r}, not the type CHANGES names")
        return None, []
    have, lines, newF, written = HO.held(F), [], dict(F), set()
    for row in rows:
        slot, states = row[0], chain(row)
        abil, deltas = states[0] if undo else states[-1]      # where the slot is going
        check(name, slot, abil, deltas, have, caps, names, rules=not undo)
        text = HO.describe(abil, deltas, names)
        got = content(F, slot - 1)
        if got == (abil, deltas):
            lines.append(("same", f"option {slot} already {text}"))
        elif got not in (states[1:] if undo else states):     # a state this script never wrote
            lines.append(("kept", f"option {slot} edited since the approval "
                                 f"({HO.describe(*got, names)}), not touched"))
        else:
            k = slot - 1
            if undo and (rid, slot) in SAVED:
                newF[G.OWNER_TAGS[k]] = bytes.fromhex(SAVED[(rid, slot)])
            else:
                newF[G.OWNER_TAGS[k]] = HO.owner_bytes(abil)
                if undo and (rid, slot) in EDITOR_SAVED:
                    newF[G.OWNER_TAGS[k]] = editor_form(newF[G.OWNER_TAGS[k]])
            for i in range(G.NSTATS):
                newF.pop(G.stat_tag(k, i), None)
                if deltas.get(i):
                    newF[G.stat_tag(k, i)] = struct.pack("b", deltas[i])
            written.add(slot)
            lines.append(("ok", f"option {slot} {HO.describe(*got, names)} -> {text}"
                                 + ("   (undo)" if undo else "")))
    out = [(st, f"{rid:4d} {name:<20} {ln}") for st, ln in lines]
    if newF == F:
        return None, out
    new = HO.heroic_record(prefix, fields, newF, rid)
    after_F = dict(decode_dir(new, top=True)[1])
    for k in range(3):                          # a written slot reads back as planned, and no
        got = content(after_F, k)               # other option moved
        if k + 1 in written:
            dst = next(chain(row)[0 if undo else -1] for row in rows if row[0] == k + 1)
            assert got == dst, f"{name} option {k + 1}: does not read back as written"
        else:
            assert got == content(F, k), f"{name} option {k + 1}: changed"
    assert F.get(G.ALWAYS_TAG) == after_F.get(G.ALWAYS_TAG), f"{name}: the Always set changed"
    for t in set(F) | set(after_F):             # nor anything outside the heroic tail
        if t not in HO.HEROIC_TAGS:
            assert F.get(t) == after_F.get(t), f"record {rid}: non-heroic tag {t:#x} changed"
    return new, out


def run(d, undo, caps, names, quiet=False):
    """({rid: new body}, the new file, how many slots change)."""
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, seen, moved = list(bodies), {}, set(), 0
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        new, lines = plan(rid, body, undo, caps, names)
        if lines:
            seen.add(rid)
        for st, ln in lines:
            moved += st == "ok"
            if not quiet:
                print(f"[{st:<4}] {ln}")
        if new is not None:
            out[k], changed[rid] = new, new
    missing = {r for r, _ in CHANGES if ONLY is None or r in ONLY} - seen
    if missing:
        raise SystemExit(f"[ERR] CHANGES names records that are not in the file: {sorted(missing)}")
    return changed, join(d, base, ent, out), moved


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="restore what each slot held before this script")
    ap.add_argument("--only", help="record ids to touch, e.g. 180-189 or 180,183 (default: all)")
    a = ap.parse_args()
    global ONLY
    ONLY = HO.parse_ids(a.only) if a.only else None
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    caps, names = ability_names.levels(), ability_names.names()
    d = open(TARGET, "rb").read()
    changed, out, moved = run(d, a.undo, caps, names)
    if not changed:
        print("[i   ] nothing to do -- already in the target state")
        return
    _, ent0, before = split(d)
    _, ent1, after = split(out)
    assert [e[0] for e in ent0] == [e[0] for e in ent1]
    for (rid, *_), b0, b1 in zip(ent0, before, after):
        assert b1 == changed.get(rid, b0), f"record {rid} is not what was planned"
        if rid in changed:
            f = pfs.parse_dir(b1, top=True)
            for t in G.OWNER_TAGS:
                if f.get(t) not in (None, b"\0"):
                    pfs.abilities_of(pfs.parse_dir(f[t], top=False))
    again, _, _ = run(out, a.undo, caps, names, quiet=True)
    assert not again, "a second pass would change the file again"
    print(f"[i   ] {moved} options on {len(changed)} unit types, file {len(d)} -> {len(out)} B")
    if not a.apply:
        print("[i   ] dry run -- re-run with --apply to write")
        return
    if open(TARGET, "rb").read() != d:
        raise SystemExit("[ERR] Unitres.pfs changed since it was read -- nothing written; run again")
    kill_aow()
    with open(TARGET, "wb") as fh:
        fh.write(out)
    if open(TARGET, "rb").read() != out:
        raise SystemExit(f"[ERR] {TARGET} does not read back as written")
    print(f"[i   ] wrote {TARGET}")


if __name__ == "__main__":
    main()
