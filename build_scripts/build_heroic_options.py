#!/usr/bin/env python3
r"""
build_heroic_options.py -- heroic options for unit types whose option slots are empty.  Data only:
Ziggurat/Release/Unitres.pfs.  Owner's request 2026-10-21 ("fill out the empty level up choices
for human units at the heroic level"); OPTIONS below is the design, one row per unit type.

Humans (ids 1-10): applied 2026-10-30, then edited by the owner in the editor -- his data now, no
rows here.  Azracs (ids 18-30, 274): redrafted to the standard and applied 2026-10-30 for him to
edit.  The Valkyrie (132): applied 2026-11-02 at his word.  Lizardmen (ids 54-66) and Undead (ids
198-206, 220, 248, 249): redrafted to the standard and applied 2026-12-10 at his word, race by race,
with their gold-medal additions (build_gold_medals.py).  Every other race, the Independents, the
war machines and the ships: redrafted to Zig notes/13-heroic-options-standard.md and applied
2026-12-11, when the owner asked for every empty slot filled without per-race drafts.  A machine
or ship without Strike has two options, as the Turtle Ram.  Ten types' scout option
(Vision) belongs to build_vision_levels.py (2026-11-05); its slot carries a comment, not a row.

A filled slot is never rewritten here.  On 2026-12-13 the owner approved new contents for filled
options of the first two races of the review against Zig notes/14-ability-ratings.md -- the Goblins
and the Undead -- and, for his rule that Skirmisher needs a ranged attack, one option of each of ten
other types, and build_heroic_rebalance.py wrote them; the rows of those types below are that
design, so this script reads those slots as its own.  A slot he edited himself in the editor is his
data: where his content differs from the row, the slot is taken and is reported and skipped.

    python build_scripts/build_heroic_options.py              dry run (prints every option)
    python build_scripts/build_heroic_options.py --only 1-10  dry run, those record ids only
    python build_scripts/build_heroic_options.py --only 1-10 --apply
    python build_scripts/build_heroic_options.py --only 1-10 --undo [--apply]

An option is one ability owner (at most heroicchoice.MAX_ABILITIES distinct abilities; a levelled
one carries its level) plus six signed stat deltas in heroicchoice.STAT_FIELDS order.  The owner is
built the way the engine writes one: tag 2 = highest id + 1, tag 3 the bitset, tag 0x31 the id
list (ascending) and per levelled ability a TMultiLevelAbilityData record (Marksmanship, Vision;
the families this table uses).  A delta is a one-byte tag 0x24 + 6*k + i, written only when non-zero.

A slot is filled only when it is EMPTY -- owner absent or `00`, and none of its six deltas set -- so
the owner's own options and build_heroic_spellcasting.py's Spell Casting option 1 stay as they are,
and a row whose slot is already taken is reported and skipped.  A levelled ability must exceed the
highest level the type reaches on its ranks, and a single-level one must not be held there already:
both are checked, so an option never grants nothing.

The heroic tail of a changed record is written in the editor's order: 0x21, 0x22, 0x23, the non-zero
delta tags ascending, 0x36.  --undo empties every slot that still equals this script's row and drops
0x21..0x23 when no other heroic data remains (no deltas; 0x36 empty or absent), which restores the
original bytes.  It cannot tell such a slot from an identical one authored in the editor.

THE ALWAYS SET IS GONE (owner, 2026-12-15; build_heroic_always_off.py took the sets off Unitres.pfs).
Until then this script counted a type's Always set as held, like the ranks, and 37 rows below were
costed against it -- Marksmanship one level above the Always level, one above gold.  Those rows went
down one level with the data (each still the same number of levels over gold), the five of them that
build_heroic_rebalance.py rewrote together with that script's AFTER.  The rules read the ranks only.

Shares build_heroic_spellcasting.py's whole-file rebuild (the editor rewrites Unitres.pfs whole on
save): the index and every directory are re-derived each run, and the unmodified file must rebuild
byte for byte before anything is written.
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names
import heroicchoice as G
from build_heroic_spellcasting import TARGET, GAME, decode_dir, encode_dir, split, join

MULTILEVEL_DATA = 0x00022001
RANKS = (0x19, 0x20, 0x1E, 0x1F)                 # base, Copper, Silver, Gold
HEROIC_TAGS = set(G.OWNER_TAGS) | {G.stat_tag(k, i) for k in range(3) for i in range(G.NSTATS)} \
    | {G.ALWAYS_TAG}
STAT = {n: i for i, n in enumerate(G.STAT_FIELDS)}

# (record id, name) -> [(option slot 1..3, [ability or (ability, level)], {stat: delta})]
#
# Design to Zig notes/13-heroic-options-standard.md (the owner's standard, from his Human edits of
# 2026-10-30).  Every row follows it; the drafts of 2026-10-22 were replaced on 2026-12-11.
OPTIONS = {
    # ---- Humans: written 2026-10-30, then edited by the owner in the editor.  The data is his now,
    # so no rows here: --undo could otherwise empty a slot he kept unchanged.

    # ---- Frostlings (redrafted 2026-12-11 to the standard; applied that day: the owner asked for
    # every empty slot filled without per-race drafts).  Race theme: snow, cold and the north.
    (36, "Frostling Archer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [("Marksmanship", 7)], {}),
    ],
    (45, "Frostling Frakkaman"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [("Marksmanship", 7)], {}),                       # owner 2026-12-10: no Shield, no Parry
    ],
    (39, "Frostling Swordsman"): [
        (1, [], {"Defense": 2, "Moves": -4}),                # heavy armour, as the Man-at-Arms
        (2, ["Rime Aura"], {"Attack": 1}),
        (3, ["Rally", "Mental Discipline"], {"Resistance": 2}),
    ],
    (38, "Frostling Wolf Rider"): [
        (1, ["Extra Strike"], {"Damage": 1}),                # wolf and rider both strike
        (2, ["Cause Fear"], {"Attack": 1, "Hits": 4}),       # the howling pack
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (47, "Frostling Sherpa"): [
        (1, ["Forestry", ("Vision", 5)], {"Moves": 4}),      # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
        (2, ["Cold Immunity"], {"Hits": 4}),
        (3, ["Assassin", "Night Vision"], {"Moves": 2}),     # the ambush in the snow
    ],
    (40, "Dire Penguin"): [
        (1, ["Charge"], {"Moves": 4}),                       # the belly slide
        (2, ["Round Attack"], {"Hits": 4}),
        (3, ["Cold Immunity", "Cold Strike"], {"Damage": 1}),
    ],
    (46, "Frostling Mammoth Rider"): [
        (1, ["Charge", "Round Attack"], {"Attack": 1}),      # the trampling tusks, as the Elephant
        (2, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more javelins from the howdah
        (3, ["Cause Fear"], {"Hits": 4}),
    ],
    (41, "Yeti"): [
        (1, ["Cause Fear", "Round Attack"], {"Attack": 1}),
        (2, ["Rime Aura"], {"Hits": 4}),
        (3, ["Hurl Boulder", ("Marksmanship", 4)], {"Attack": 1}),   # hurled ice blocks
    ],
    (37, "Frostling Shaman"): [                      # option 1 = Spell Casting 2
        (2, ["Rime Aura", ("Thaumaturgy", 3)], {"Resistance": 1}),
        (3, ["Extra Shots", ("Marksmanship", 3)], {"Defense": -1, "Moves": -2}),   # more Frost Bolts
    ],
    (44, "Frostling Nordic Glow"): [                 # option 1 = Spell Casting 2
        (2, [("Mirror Image", 3)], {"Resistance": 1}),       # shimmering lights
        (3, ["Healing", "Rally"], {"Resistance": 1}),
    ],
    (42, "Frost Queen"): [                           # option 1 = Spell Casting 5
        (2, ["Rime Aura", ("Mirror Image", 3)], {}),         # ice mirrors
        (3, ["Rally", "Drillmaster"], {"Resistance": 2}),    # the queen leads her people
    ],
    (43, "Glacier Drake"): [                         # option 1 = Spell Casting 4
        (2, ["Rime Aura"], {"Hits": 4}),
        (3, ["Round Attack"], {"Attack": 1}),                # tail and claws
    ],

    # ---- Lizardmen (redrafted 2026-12-10 to the standard; applied that day at the owner's word) 
    # Race theme: swamp, poison, monster hunters.  Gold adds (build_gold_medals.py): Archer and
    # Javelineer Monster Slaying, Lurker First Strike, Slug Fearless, the turtles and the Basilisk
    # Regeneration -- so no option below repeats them.
    (54, "Lizardman Archer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [("Marksmanship", 7)], {}),
    ],
    (66, "Lizardman Javelineer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [("Marksmanship", 7)], {}),                       # owner 2026-12-10: a javelin does not parry
    ],
    (57, "Lizardman Club-Sword"): [
        (1, [], {"Defense": 2, "Moves": -4}),                # heavy armour, as the Man-at-Arms
        (2, ["Poison Strike", "Smoky Haze"], {}),            # swamp miasma
        (3, ["Rally", "Fearless"], {"Resistance": 2}),       # the one who holds when others break
    ],
    (56, "Lizardman Frog Rider"): [
        (1, ["Skirmisher", "Wall Climbing"], {"Moves": 2}),  # throw and hop away, over walls too
        (2, ["Entangle Strike"], {"Attack": 1}),             # the tongue snares
        (3, ["Fearless", "Monster Slaying"], {"Damage": 1, "Moves": 2}),
    ],
    (59, "Lurker"): [
        (1, ["Invisibility"], {"Attack": 1}),
        (2, ["Round Attack"], {"Hits": 4}),                  # thrashing coils
        (3, ["Mantle of Gloom", "Smoky Haze"], {}),          # swamp fog and miasma
    ],
    (60, "Giant Slug"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more spit
        (2, ["Web"], {"Hits": 4}),                           # slime snares
        (3, ["Reforming Flesh"], {}),
    ],
    (61, "Swamp Wyvern"): [
        (1, ["Night Vision", "Concealment"], {"Moves": 4}),  # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
        (2, ["Charge"], {"Attack": 1}),                      # the dive
        (3, ["Extra Strike"], {"Damage": 1}),                # more poisoned strikes
    ],
    (65, "Basilisk"): [
        (1, [("Thaumaturgy", 3)], {"Resistance": 1}),        # gaze, venom and fear land more often
        (2, ["Poison Breath", ("Marksmanship", 5)], {}),
        (3, ["Mental Discipline", "Magic Protection"], {"Resistance": 2}),
    ],
    (55, "Lizardman Shaman"): [                      # option 1 = Spell Casting 2
        (2, ["Smoky Haze", ("Thaumaturgy", 4)], {"Resistance": 1}),
        (3, ["Rally", "Drillmaster"], {"Resistance": 1}),   # the tribal elder
    ],
    (58, "Salamander"): [                            # option 1 = Spell Casting 3
        (2, ["Searing Aura"], {"Attack": 1}),
        (3, ["Fire Breath", ("Marksmanship", 5)], {}),
    ],
    (62, "Turtle Catapult"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),  # spiked shell
    ],
    (63, "Turtle Ballista"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Monster Slaying"], {"Damage": 1}),            # bolts for big game
    ],
    (64, "Turtle Ram"): [                            # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Moves": 4}),
    ],
    # ---- Elves (redrafted 2026-12-11 to the standard; applied that day) -------------------------
    # Race theme: forest, archery and magic.
    (72, "Elf Longbowman"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [("Marksmanship", 7)], {}),
    ],
    (74, "Elven Dragoon"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 2}),                   # shoot and ride on
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (75, "Elf Longswordsman"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Magic Strike"], {"Attack": 1}),                # an elven blade
        (3, ["Rally", "Mental Discipline"], {"Resistance": 2}),
    ],
    (81, "Elf Sergeant"): [
        (1, ["Drillmaster", "Rally"], {"Resistance": 1}),
        (2, ["Monster Slaying"], {"Hits": 4}),               # spears against the big ones
        (3, [], {"Defense": 2, "Moves": -4}),
    ],
    (78, "Elf Ranger"): [
        (1, ["Skirmisher"], {"Moves": 2}),                   # with all its terrain abilities
        (2, [("Marksmanship", 7)], {}),
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (76, "Fairy"): [
        (1, ["Invisibility"], {"Moves": 4}),
        (2, [("Mirror Image", 3)], {"Defense": 1}),          # glamour
        (3, [("Spell Casting", 1), "Healing"], {"Resistance": 1}),
    ],
    (77, "Nymph"): [
        (1, ["Invisibility"], {"Moves": 2}),
        (2, ["Healing", "Rally"], {"Resistance": 1}),
        (3, ["Entangle Strike"], {"Attack": 1}),             # vines and weeds
    ],
    (83, "Ent"): [
        (1, ["Regeneration"], {"Hits": 4}),                  # wood regrows
        (2, ["Wall Crushing", "Round Attack"], {"Damage": 1}),
        (3, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more boulders
    ],
    (73, "Elf Cleric"): [                            # option 1 = Spell Casting 2
        (2, ["Bard's Skills", "Rally"], {"Resistance": 2}),  # the hymn
        (3, [("Marksmanship", 5), "Skirmisher"], {"Moves": 2}),   # Magic Bolts on the move
    ],
    (79, "Unicorn"): [                               # option 1 = Spell Casting 2
        (2, ["Holy Strike", ("Turn Undead", 2)], {"Attack": 1}),
        (3, ["Invisibility"], {"Moves": 2}),                  # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
    ],
    (80, "Nature Elemental"): [                      # option 1 = Spell Casting 4
        (2, ["Entangle", "Round Attack"], {"Hits": 4}),
        (3, ["Extra Strike"], {"Damage": 1}),                # more lashing vines
    ],
    (82, "Elf Druidess"): [                          # option 1 = Spell Casting 3
        (2, ["Entangle", ("Thaumaturgy", 3)], {"Resistance": 1}),
        (3, ["Healing", "Rally"], {"Resistance": 1}),
    ],

    # ---- Halflings (redrafted 2026-12-11 to the standard; applied that day) ---------------------
    # Race theme: luck, grassland and nimble small folk; Lucky suits them best of all.
    (90, "Halfling Slinger"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, ["Lucky", ("Marksmanship", 5)], {}),             # the lucky shot
    ],
    (92, "Halfling Pony Rider"): [
        (1, ["Lucky"], {"Attack": 1}),
        (2, ["Hurl Stones", ("Marksmanship", 4), "Skirmisher"], {"Defense": 1}),   # as the Lancer
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (93, "Halfling Swordsman"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Attack": 1}),
        (3, ["Rally", "Mental Discipline"], {"Resistance": 2}),
    ],
    (94, "Halfling Rogue"): [
        (1, ["Skirmisher"], {"Moves": 4}),                   # with its Wall Climbing
        (2, ["Invisibility"], {"Attack": 1}),
        (3, ["Lucky", ("Marksmanship", 7)], {}),
    ],
    (95, "Halfling Eagle Rider"): [
        (1, ["Hurl Stones", ("Marksmanship", 4), "Skirmisher"], {"Defense": 1}),   # stones from above
        (2, ["Lucky"], {"Moves": 4}),
        (3, ["Extra Strike"], {"Attack": 1}),                # the eagle's talons
    ],
    (96, "Satyr"): [
        (1, ["Charge"], {"Attack": 1}),                      # horns
        (2, ["Cause Fear", "Round Attack"], {}),             # panic
        (3, ["Invisibility"], {"Moves": 2}),                 # gone into the woods
    ],
    (98, "Centaur"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        # option 2: the scout option (Vision), build_vision_levels.py
        (3, ["Charge", "Monster Slaying"], {"Damage": 1}),   # the hunter's charge
    ],
    (99, "Halfling Cockatrice Hussar"): [
        (1, [("Vision", 5)], {"Attack": 1, "Moves": 4}),     # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
        (2, ["Lucky", "Extra Strike"], {}),                  # beak and lance
        (3, [("Thaumaturgy", 3)], {"Resistance": 1}),        # gaze and venom land more often
    ],
    (91, "Halfling Cleric"): [                       # option 1 = Spell Casting 2
        (2, ["Lucky", "Rally"], {"Resistance": 1}),          # a blessing of luck
        (3, ["Bard's Skills", "Drillmaster"], {"Resistance": 1}),
    ],
    (97, "Leprechaun"): [                            # option 1 = Spell Casting 3
        (2, ["Lucky", ("Mirror Image", 3)], {}),             # tricks
        (3, ["Extra Shots", ("Marksmanship", 5)], {"Defense": -1, "Moves": -2}),   # more Flame Throwing
    ],
    (101, "Leshy"): [                                # option 1 = Spell Casting 5
        (2, ["Entangle", "Entangle Strike"], {"Hits": 4}),   # the forest grips
        (3, ["Round Attack", "Wall Crushing"], {"Damage": 1}),
    ],

    # ---- Dwarves (redrafted 2026-12-11 to the standard; applied that day) -----------------------
    # Race theme: mountains, fire and stubbornness.  No armour for the Berserker.
    (108, "Dwarf Archer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Mental Discipline", "Magic Protection"], {"Resistance": 2}),   # dwarven stubbornness
    ],
    (117, "Dwarf Arbalest"): [
        (1, [("Marksmanship", 7)], {}),
        (2, ["Monster Slaying", "Fearless"], {"Damage": 1}), # bolts for big game
        (3, ["Mental Discipline", "Magic Protection"], {"Resistance": 2}),
    ],
    (111, "Dwarf Axeman"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Round Attack"], {"Attack": 1}),                # the axe sweep
        (3, ["Rally", "Mental Discipline"], {"Resistance": 2}),
    ],
    (112, "Dwarf Berserker"): [
        (1, ["Extra Strike"], {"Attack": 1}),                # frenzy
        (2, ["Charge"], {"Attack": 1, "Moves": 2}),
        (3, ["Fire Immunity", "Mental Discipline"], {"Resistance": 1}),   # the trance
    ],
    (110, "Dwarf Boar Rider"): [
        (1, ["Extra Strike"], {"Damage": 1}),                # boar and rider both strike
        (2, [], {"Defense": 2, "Moves": -4}),
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (116, "Dwarf Mole"): [
        (1, ["Round Attack"], {"Hits": 4}),                  # claws all round
        (2, ["First Strike"], {"Attack": 1}),                # up from below
        (3, [], {"Defense": 2, "Moves": -4}),
    ],
    (118, "Dwarf Miner"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Extra Strike"], {"Attack": 1}),                # the pick
        (3, ["Night Vision", "Lucky"], {"Moves": 2}),        # the lucky strike
    ],
    (113, "Giant"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # boulder after boulder
        (2, ["Round Attack", "Wall Crushing"], {"Damage": 1}),
        (3, ["Cause Fear"], {"Hits": 4}),
    ],
    (114, "Dwarven Balloon"): [                      # its gold Fire Musket is the gunner's weapon
        (1, [("Marksmanship", 6)], {}),
        (2, [], {"Defense": 2, "Moves": -4}),                # an armoured gondola
        (3, ["Lucky"], {"Moves": 4}),
    ],
    (109, "Dwarf Cleric"): [                         # option 1 = Spell Casting 2
        (2, ["Mental Discipline", "Magebane"], {"Resistance": 2}),
        (3, ["Fire Strike", "Searing Aura"], {"Attack": 1}), # the forge priest
    ],
    (115, "Dwarf First Born"): [                     # option 1 = Spell Casting 4
        (2, ["Rally", "Drillmaster"], {"Resistance": 2}),
        (3, ["Searing Aura"], {"Attack": 1}),
    ],

    # ---- Highmen (redrafted 2026-12-11 to the standard; applied that day) -----------------------
    # Race theme: holy light and discipline.
    (126, "Highman Archer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, ["Holy Bolts"], {"Attack": 1}),                  # a second ranged attack
    ],
    (136, "Highman Chariot"): [
        (1, ["Extra Shots"], {"Moves": -4}),                 # as the Azrac Chariot
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),   # scythed wheels
    ],
    (128, "Highman Paladin"): [
        (1, ["Holy Strike", "Holy Champion"], {"Attack": 1}),
        (2, ["Rally", "Mental Discipline"], {"Resistance": 2}),
        (3, ["Monster Slaying"], {"Hits": 4}),               # as the Cavalier
    ],
    (129, "Highman Legionary"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Rally", "Mental Discipline"], {"Resistance": 2}),
        (3, ["Throw Javelin", ("Marksmanship", 4)], {"Attack": 1}),   # the pilum
    ],
    (135, "Highman Legionary"): [                    # a second record of the same name
        (1, ["Drillmaster"], {"Defense": 1}),                # as the Pikeman
        (2, ["Monster Slaying"], {"Hits": 4}),
        (3, ["Rally", "Mental Discipline"], {"Resistance": 2}),
    ],
    (130, "Spirit Puppet"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more Holy Bolts
        (2, [("Mirror Image", 3)], {"Defense": 1}),
        (3, ["Healing"], {"Resistance": 1}),
    ],
    (131, "Titan"): [
        (1, ["Hurl Boulder", ("Marksmanship", 4)], {"Attack": 1}),
        (2, ["Cause Fear"], {"Hits": 4}),
        (3, ["Holy Strike", "Fearless"], {"Damage": 1}),     # heaven-born
    ],
    (132, "Valkyrie"): [                             # applied 2026-11-02 at the owner's word
        (1, ["Eldritch Strike"], {}),                # owner 2026-11-02 (was a stand-in for Martyr)
        (2, ["Magic Protection", "Mental Discipline"], {}),   # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
        (3, ["Holy Champion"], {"Attack": 2}),
    ],
    (127, "Highman Chanter"): [                      # option 1 = Spell Casting 2
        (2, ["Rally", "Mental Discipline"], {"Resistance": 2}),
        (3, ["Holy Bolts", ("Marksmanship", 4)], {}),        # the chant that strikes
    ],
    (133, "Astra"): [                                # option 1 = Spell Casting 4
        (2, ["Bard's Skills", "Rally"], {"Resistance": 2}),  # the hymn
        (3, ["Holy Bolts", ("Marksmanship", 4)], {}),        # rays of light
    ],
    (134, "Highman Avenger"): [                      # option 1 = Spell Casting 3
        (2, ["Round Attack"], {"Attack": 1}),
        (3, ["Magebane", "Mental Discipline"], {"Resistance": 2}),   # the witch hunter
    ],

    # ---- Dark Elves (redrafted 2026-12-11 to the standard; applied that day) --------------------
    # Race theme: night, lightning and cruelty.
    (144, "Dark Elf Longbowman"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Assassin", "Skirmisher"], {"Moves": 2}),       # with its Night Vision
        (3, [("Marksmanship", 7)], {}),
    ],
    (146, "Dark Elf Mounted Sergeant"): [
        (1, ["Skirmisher"], {"Attack": 1}),                  # the night raid
        (2, ["Cause Fear"], {"Hits": 4}),
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (147, "Dark Elf Longswordman"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Lightning Strike"], {"Attack": 1}),            # storm-forged blades
        (3, ["Rally", "Mental Discipline"], {"Resistance": 2}),
    ],
    (153, "Dark Elf Sergeant"): [
        (1, ["Cause Fear", "Drillmaster"], {"Attack": 1}),   # the harsh drill
        (2, ["Monster Slaying"], {"Hits": 4}),
        (3, [], {"Defense": 2, "Moves": -4}),
    ],
    (154, "Dark Elf Spider Thane"): [
        (1, ["Poison Strike"], {"Attack": 1}),               # the spider's fangs
        (2, ["Skirmisher"], {"Moves": 2}),                   # with its Wall Climbing and Web
        (3, ["Extra Strike"], {"Hits": 4}),                  # spider and rider both strike
    ],
    (148, "Lady of Pain"): [
        (1, ["Lifestealing"], {"Attack": 1}),
        (2, ["Invisibility"], {"Moves": 2}),                 # with its Mantle of Gloom
        (3, ["Death Strike"], {"Damage": 1}),                # the barbed whip
    ],
    (149, "Dark Elf Executioner"): [
        (1, ["Cause Fear", "Round Attack"], {"Attack": 1}),
        (2, [], {"Defense": 2, "Moves": -4}),
        (3, ["Assassin", "Monster Slaying"], {"Damage": 1}),
    ],
    (151, "Shadow"): [
        (1, ["Death Strike"], {"Attack": 1}),
        (2, ["Mantle of Gloom"], {"Moves": 4}),
        (3, ["Lifestealing"], {"Hits": 4}),
    ],
    (145, "Dark Elf Storm Priest"): [                # option 1 = Spell Casting 2
        (2, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more Lightning Bolts
        (3, ["Cause Fear", "Mantle of Gloom"], {"Resistance": 1}),
    ],
    (150, "Spider Queen"): [                         # option 1 = Spell Casting 3
        (2, [("Thaumaturgy", 4)], {"Resistance": 2}),        # webs and venom land more often
        (3, ["Lifestealing", "Round Attack"], {}),           # eight legs
    ],
    (152, "Incarnate"): [                            # option 1 = Spell Casting 4
        (2, [("Mirror Image", 3)], {"Resistance": 1}),
        (3, ["Cause Fear", "Lifestealing"], {"Attack": 1}),
    ],

    # ---- Orcs (redrafted 2026-12-11 to the standard; applied that day) --------------------------
    # Race theme: brutality and terror.  Their gold Razor Plate is in no option.
    (162, "Orc Archer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, ["Fearless", "Monster Slaying"], {"Damage": 1}), # as the Human Archer
    ],
    (172, "Orc Javelineer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [("Marksmanship", 7)], {}),                       # owner 2026-12-10: no Shield, no Parry
    ],
    (165, "Orc Swordsman"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Extra Strike"], {"Attack": 1}),
        (3, ["Cause Fear", "Fearless"], {"Resistance": 1}),
    ],
    (171, "Orc Axeman"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Round Attack"], {"Attack": 1}),
        (3, ["Rally", "Fearless"], {"Resistance": 2}),
    ],
    (164, "Orc Heavy Cavalry"): [
        (1, ["Cause Fear"], {"Attack": 1}),                  # the charge of the horde
        (2, ["Monster Slaying"], {"Hits": 4}),
        (3, ["Round Attack"], {"Damage": 1}),                # trampling
    ],
    (166, "Orc Warlord"): [
        (1, ["Rally", "Mental Discipline"], {"Resistance": 2}),
        (2, ["Extra Strike"], {"Attack": 1}),
        (3, [], {"Defense": 2, "Moves": -4}),
    ],
    (167, "Kobold"): [
        (1, ["Skirmisher", "Wall Climbing"], {"Moves": 2}),  # the ambush
        (2, ["Hurl Stones", ("Marksmanship", 4)], {"Defense": 1}),
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (168, "Doom Bat"): [
        (1, ["Extra Strike"], {"Attack": 1}),
        (2, ["Mantle of Gloom"], {"Defense": 1}),
        (3, ["Skirmisher"], {"Moves": 4}),                   # bite and fly off
    ],
    (169, "Orc Assassin"): [
        (1, ["Invisibility"], {"Attack": 1}),
        (2, ["Skirmisher"], {"Moves": 2}),                   # with its Wall Climbing
        (3, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more Poison Darts
    ],
    (173, "Minotaur"): [
        (1, ["Cause Fear"], {"Attack": 1}),
        (2, ["Extra Strike"], {"Hits": 4}),
        (3, ["Wall Crushing", "Fearless"], {"Damage": 1}),   # the bull at the gate
    ],
    (163, "Orc Shaman"): [                           # option 1 = Spell Casting 2
        (2, ["Rally", "Fearless"], {"Resistance": 2}),       # war drums
        (3, [("Thaumaturgy", 4)], {"Resistance": 1}),
    ],
    (170, "Red Dragon"): [                           # option 1 = Spell Casting 4
        (2, ["Searing Aura"], {"Hits": 4}),
        (3, ["Round Attack"], {"Attack": 1}),                # tail and claws
    ],

    # ---- Goblins (redrafted 2026-12-11 to the standard; applied that day; 13 options rebalanced at
    # the owner's word 2026-12-13 and written by build_heroic_rebalance.py -- these rows are that design)
    # Race theme: caves, poison and cunning.
    (180, "Goblin Darter"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher", "Wall Climbing"], {"Moves": 2}),
        (3, ["Assassin", ("Marksmanship", 4)], {}),          # one level over gold (V over an Always IV until 2026-12-15)
    ],
    (182, "Goblin Wolf Rider"): [
        (1, ["Extra Strike"], {"Damage": 1}),                # wolf and rider both strike
        # option 2: the scout option (Vision), build_vision_levels.py
        (3, ["Poison Strike"], {"Attack": 1}),               # no Skirmisher: no ranged attack (owner 2026-12-13)
    ],
    (183, "Goblin Spearman"): [
        (1, ["Monster Slaying"], {"Damage": 1}),             # HP +4 came off in the rebalance
        (2, ["Parry"], {"Defense": 1}),                      # a spear parries; bare armour came off
        (3, ["Assassin", "Fearless"], {}),                   # no Rally (owner 2026-12-12)
    ],
    (186, "Goblin Bomber"): [
        (1, ["Lucky"], {"Moves": 4}),                        # lives to reach the wall
        (2, ["Smoky Haze"], {"Defense": 1}),
        (3, ["Searing Aura"], {"Damage": 1}),                # the lit fuse
    ],
    (189, "Goblin Butcher"): [
        (1, ["Round Attack"], {"Attack": 1}),                # the cleaver
        (2, ["Cause Fear"], {"Attack": 1}),                  # the horror
        (3, ["Extra Strike"], {"Damage": 1}),
    ],
    (185, "Goblin Wyvern Rider"): [
        (1, ["True Seeing", "Concealment"], {"Moves": 4}),    # Skirmisher came off: no ranged attack held
        (2, ["Extra Strike"], {"Damage": 1}),                # wyvern and rider both strike
        # its first ranged attack, with Skirmisher: the option that brings a ranged attack carries it
        (3, ["Poison Darts", ("Marksmanship", 4), "Skirmisher"], {}),
    ],
    (188, "Goblin Big Beetle"): [
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),  # a spiny shell
        (2, ["Round Attack"], {"Attack": 1}),                # mandibles
        (3, ["Poison Spit", ("Marksmanship", 4)], {}),
    ],
    (184, "Troll"): [
        (1, ["Lifestealing"], {"Attack": 1}),                # it eats
        (2, ["Round Attack"], {"Attack": 1}),
        (3, [("Marksmanship", 5)], {}),                      # its aim: two levels over gold
    ],
    (187, "Karagh"): [
        (1, ["Round Attack"], {"Attack": 1}),
        (2, ["Lifestealing"], {}),                           # it devours
        (3, ["Mental Discipline", "Magic Protection"], {"Defense": 1}),    # thick hide, dull mind
    ],
    (190, "Werewolf"): [
        (1, ["Lifestealing"], {"Attack": 1}),                # it devours
        (2, ["Night Vision", "Assassin"], {"Moves": 2}),     # the ambush
        (3, ["Charge"], {"Moves": 4}),                       # the pounce
    ],
    (181, "Goblin Shaman"): [                        # option 1 = Spell Casting 2
        (2, ["Smoky Haze", ("Thaumaturgy", 3)], {"Defense": 1}),   # the poison miasma is the Shaman's own
        (3, ["Rally", "Lucky"], {}),                        # Rally for the tribe's leader-figure
    ],

    # ---- Independents (drafted 2026-12-11 to the standard; applied that day) --------------------
    # The Gold and Black Dragons' option 1 is Spell Casting 3 (build_heroic_spellcasting.py).
    (216, "Gold Dragon"): [
        (2, ["Round Attack"], {"Attack": 1}),
        (3, [("Turn Undead", 3), "Healing"], {"Resistance": 1}),
    ],
    (217, "Black Dragon"): [
        (2, ["Round Attack"], {"Attack": 1}),
        (3, ["Mantle of Gloom", "Lifestealing"], {}),
    ],
    (230, "Mercury Dragon"): [
        (1, ["Round Attack"], {"Attack": 1}),
        (2, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more Poison Breath
        (3, ["Magebane"], {"Resistance": 2}),                # completes its Magic Immunity + Magic Strike
    ],
    (218, "Mermaid"): [
        (1, ["Healing", "Rally"], {"Resistance": 1}),        # the sea song
        (2, ["Entangle Strike"], {"Attack": 1}),             # dragged under
        (3, [("Mirror Image", 3)], {"Defense": 1}),
    ],
    (219, "Sea Serpent"): [
        (1, ["Round Attack"], {"Hits": 4}),                  # coils
        (2, ["Cause Fear"], {"Attack": 1}),
        (3, ["Entangle Strike"], {"Damage": 1}),             # constriction
    ],
    (221, "Syron"): [
        (1, ["Extra Strike"], {"Attack": 1}),
        (2, ["Rally", "Mental Discipline"], {"Resistance": 2}),
        (3, ["Round Attack"], {"Damage": 1}),
    ],
    (222, "Black Spider"): [
        (1, ["Assassin", "Concealment"], {"Moves": 2}),      # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
        (2, ["Extra Strike"], {"Attack": 1}),
        (3, ["Lifestealing"], {"Hits": 4}),
    ],
    (224, "Air Elemental"): [
        (1, ["Skirmisher"], {"Moves": 4}),
        (2, ["Lightning Bolts", ("Marksmanship", 4)], {}),   # its first ranged attack
        (3, ["Round Attack"], {"Attack": 1}),                # the whirlwind
    ],
    (225, "Earth Elemental"): [
        (1, ["Physical Protection"], {"Hits": 4}),           # living stone (a supernatural creature)
        (2, ["Round Attack"], {"Damage": 1}),
        (3, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more boulders (gold Hurl Boulder)
    ],
    (226, "Fire Elemental"): [
        (1, ["Searing Aura"], {"Attack": 1}),
        (2, [("Marksmanship", 5)], {"Damage": 1}),
        (3, ["Round Attack"], {"Hits": 4}),
    ],
    (227, "Water Elemental"): [
        (1, ["Cold Strike"], {"Attack": 1}),                 # icy water
        (2, ["Entangle Strike"], {"Hits": 4}),               # the undertow
        (3, ["Fearless", "Magic Protection"], {}),            # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
    ],
    (228, "Fire Sprite"): [
        (1, ["Searing Aura"], {"Attack": 1}),
        (2, [("Mirror Image", 3)], {"Defense": 1}),          # flicker
        (3, ["Flame Throwing", ("Marksmanship", 4)], {}),    # its first ranged attack
    ],
    (231, "Aether Barge"): [                         # Spell Casting 5 is the cap: all three free
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, [("Mirror Image", 3)], {"Resistance": 1}),
    ],
    (234, "Great Eagle"): [
        (1, ["Extra Strike"], {"Attack": 1}),                # talons
        (2, ["Night Vision", ("Vision", 9)], {"Moves": 4}),  # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
        (3, ["Charge"], {"Damage": 1}),                      # the dive
    ],
    (236, "Giant Frog"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),  # more Poison Spit
        (2, ["Entangle Strike"], {"Attack": 1}),             # the tongue
        (3, ["Skirmisher"], {"Moves": 4}),                   # hop away
    ],
    (237, "Wolf"): [
        (1, ["Charge"], {"Attack": 1}),                      # the pounce
        (2, ["Cause Fear"], {"Hits": 4}),                    # the howl
        # option 3: the scout option (Vision), build_vision_levels.py
    ],
    (240, "Hydra"): [
        (1, ["Poison Breath", ("Marksmanship", 4)], {}),     # its first ranged attack
        (2, ["Cause Fear"], {"Hits": 4}),
        (3, ["Poison Strike"], {"Attack": 1}),
    ],
    (271, "Fairy Dragon"): [
        (1, [("Mirror Image", 3)], {"Defense": 1}),
        (2, [("Spell Casting", 1)], {"Resistance": 1}),      # the battle-mage option
        (3, [("Thaumaturgy", 3)], {}),                       # rebalanced 2026-12-13; its Lucky is a base ability (build_base_abilities.py)
    ],
    (238, "Druid"): [                                # option 1 = Spell Casting 4
        (2, [("Thaumaturgy", 3)], {"Resistance": 2}),        # Entangle and Thunderstrike land more often
        (3, ["Extra Shots", ("Marksmanship", 4)], {"Defense": -1, "Moves": -2}),   # more Lightning Bolts
    ],
    (239, "Necromancer"): [                          # option 1 = Spell Casting 4
        (2, [("Turn Undead", 2), "Mantle of Gloom"], {"Resistance": 1}),   # an evil unit's Turn Undead seizes
        (3, ["Cause Fear", ("Thaumaturgy", 3)], {"Resistance": 1}),
    ],

    # ---- Undead (redrafted 2026-12-10 to the standard; applied that day at the owner's word; 17
    # options rebalanced at his word 2026-12-13 and written by build_heroic_rebalance.py -- the rows
    # of the eight rebalanced types are that design) ---
    # Race theme: death, dread and bodies that will not stay down; no Lucky (owner 2026-12-10: too
    # positive for the already dead).  Gold adds (build_gold_medals.py):
    # Mental Discipline for the non-melee types (Archer, Doom Priest, Reaper, Skull Thrower, Bone
    # Ram), Extra Strike for the Bone Horror, Cold Strike for the Wraith, Cause Fear for the Mummy --
    # so no option below repeats them.  Where a type fits it, its three options are martial, rogue,
    # magic (the owner, 2026-12-13); Skirmisher only where the type holds a ranged attack.
    (198, "Undead Archer"): [
        (1, [("Marksmanship", 5)], {}),                     # two levels over the gold III
        (2, ["Wall Climbing", "Skirmisher"], {}),
        (3, ["Reforming Flesh"], {}),                       # bones that pull back together
    ],
    (201, "Undead Swordsman"): [
        (1, ["Death Strike"], {"Attack": 1}),
        (2, ["Assassin", "Concealment"], {"Moves": 4}),      # no Skirmisher: it holds no ranged attack
        (3, ["Mental Discipline"], {"Resistance": 2}),       # no Rally: it leads no one
    ],
    (200, "Undead Knight"): [
        (1, ["Unholy Champion"], {"Damage": 1}),
        (2, ["Mantle of Gloom", "Concealment"], {"Moves": 4}),
        (3, ["Dread Aura"], {}),
    ],
    (202, "Hell Hound"): [
        (1, ["Charge"], {"Attack": 1}),
        (2, ["Skirmisher"], {"Moves": 4}),                  # it holds Call Flames on its gold medal
        (3, ["Fire Breath", ("Marksmanship", 3)], {}),
    ],
    (204, "Undead Bone Horror"): [
        (1, ["Round Attack"], {"Attack": 1}),
        (2, ["Skirmisher"], {"Moves": 4}),                  # it holds Black Breath
        (3, ["Smoky Haze", ("Thaumaturgy", 2)], {}),
    ],
    (206, "Undead Wraith"): [
        (1, ["Invisibility"], {"Moves": 2}),
        (2, ["Rime Aura"], {}),                             # the chill of the grave
        (3, [("Thaumaturgy", 3)], {"Resistance": 1}),       # its many curses land more often
    ],
    (220, "Undead Mummy"): [
        (1, ["Smoky Haze"], {"Defense": 1}),                # choking grave dust
        (2, ["Lifestealing"], {}),
        (3, ["Reforming Flesh"], {}),                       # the wrappings bind it whole again
    ],
    (203, "Undead Reaper"): [                        # Spell Casting 5 is the cap: all three free
        (1, ["Death Strike"], {"Attack": 1}),
        (2, ["Invisibility"], {"Moves": 2}),
        (3, [("Thaumaturgy", 3)], {}),                      # Invoke Death lands more often
    ],
    (248, "Undead Skull Thrower"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 5)], {}),                     # two levels over the gold III
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),  # a frame of bone spikes
    ],
    (249, "Undead Bone Ram"): [                      # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Reforming Flesh"], {"Moves": 2}),             # its bones pull back together as it closes
    ],
    (199, "Undead Doom Priest"): [                   # option 1 = Spell Casting 2
        (2, [("Thaumaturgy", 3)], {"Resistance": 1}),       # its curses land more often
        (3, [("Turn Undead", 2)], {"Resistance": 1}),       # an evil caster's Turn Undead seizes undead
    ],
    (205, "Demon"): [                                # option 1 = Spell Casting 3
        (2, ["Searing Aura"], {"Attack": 1}),
        (3, ["Possess"], {"Resistance": 1}),
    ],

    # ---- Azracs (redrafted 2026-10-30 to Zig notes/13-heroic-options-standard.md; APPLIED that day
    # for the owner to edit.  Yaka Avatar, Djinn and Scorpion are owner-authored.)
    (18, "Azrac Bowman"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [("Mirror Image", 3)], {"Attack": 1}),
    ],
    (28, "Azrac Javelineer"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, ["Assassin", ("Marksmanship", 5)], {}),   # was Parry + Shield; owner 2026-12-10: a javelin
                                                      # neither parries nor is a shield
    ],
    (21, "Azrac Swordsman"): [
        (1, [], {"Defense": 2, "Moves": -4}),
        (2, ["Searing Aura"], {"Attack": 1}),
        (3, ["Rally", "Mental Discipline"], {"Resistance": 2}),
    ],
    (274, "Azrac Scorpion Man"): [
        (1, ["Smoky Haze"], {"Resistance": 1}),
        (2, ["Assassin", "Concealment"], {"Moves": 4}),      # rebalanced 2026-12-13: no Skirmisher (no ranged attack)
        (3, ["Death Strike"], {"Attack": 1}),
    ],
    (20, "Azrac Rider"): [
        (1, ["Archery", ("Marksmanship", 4), "Skirmisher"], {"Defense": 1}),
        (2, [("Mirror Image", 3)], {"Moves": 4}),
        (3, ["Cause Fear"], {"Attack": 1, "Moves": 2}),
    ],
    (29, "Azrac Chariot"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, ["Skirmisher"], {"Moves": 4}),
        (3, [], {"Defense": 2, "Hits": 4, "Moves": -4}),
    ],
    (30, "Azrac Howdah"): [
        (1, ["Extra Shots"], {"Defense": -1, "Moves": -2}),
        (2, ["Cause Fear"], {"Hits": 4}),
        (3, [], {"Defense": 2, "Moves": -4}),
    ],
    (23, "Elephant"): [
        (1, ["Charge", "Round Attack"], {"Attack": 1}),
        (2, ["Cause Fear"], {"Hits": 4}),
        (3, [], {"Defense": 2, "Moves": -4}),
    ],
    (26, "Sandworm"): [
        (1, ["Round Attack"], {"Hits": 4}),
        (2, ["Cause Fear"], {"Attack": 2}),
        (3, ["Regeneration"], {"Hits": 4}),
    ],
    (19, "Azrac Yakamajal"): [                       # option 1 = Spell Casting 2
        (2, ["Searing Aura"], {"Resistance": 1}),
        (3, ["Rally", "Bard's Skills"], {"Resistance": 2}),
    ],
    (24, "Beholder"): [                              # option 1 = Spell Casting 4
        (2, ["Extra Shots"], {"Moves": -4}),
        (3, ["Regeneration"], {"Hits": 4}),
    ],

    # ---- Shared war machines (redrafted 2026-12-11 to the standard; applied that day) ----------
    # As the Lizardman turtles: a shooter gets Extra Shots (MV -4), Marksmanship 8 and a third
    # direction; a machine without Strike gets two options, armour and Lucky, as the Turtle Ram.
    (246, "Bombard"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
    ],
    (247, "Flame Thrower"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Searing Aura"], {"Hits": 4}),                  # the heat of the tanks
    ],
    (252, "Frost Blower"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Rime Aura"], {"Hits": 4}),
    ],
    (257, "Filth Spreader"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Smoky Haze"], {"Hits": 4}),                    # the fumes
    ],
    (251, "Catapult"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
    ],
    (254, "Ballista"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Monster Slaying"], {"Damage": 1}),             # bolts for big game
    ],
    (256, "Shredder Bolt"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {}),
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
    ],
    (250, "Battering Ram"): [                        # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Moves": 4}),
    ],
    (270, "Plated Ram"): [                           # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Moves": 4}),
    ],
    (253, "Drill"): [                                # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Moves": 4}),
    ],
    (255, "Builder"): [                              # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Moves": 4}),
    ],
    (285, "Supply Caravan"): [                       # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Moves": 4}),
    ],

    # ---- Ships (redrafted 2026-12-11 to the standard; applied that day) -------------------------
    # As the owner's Air Galley: Extra Shots MV -4, Marksmanship 8 with HP +4.
    (258, "Dragon Ship"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {"Hits": 4}),
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),   # the ram at the prow
    ],
    (261, "Carrack"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {"Hits": 4}),
        (3, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
    ],
    (263, "Guild Zeppelin"): [
        (1, ["Extra Shots"], {"Moves": -4}),
        (2, [("Marksmanship", 7)], {"Hits": 4}),
        (3, [], {"Defense": 2, "Hits": 4, "Moves": -4}),     # an armoured hull, as the Azrac Chariot
    ],
    (260, "Galley"): [
        (1, ["Extra Strike"], {"Attack": 1}),                # the boarders
        (2, ["Razor Plate"], {"Defense": 2, "Moves": -4}),   # the ram at the prow
        (3, ["Archery", ("Marksmanship", 4)], {"Defense": 1}),   # archers aboard: its first ranged attack
    ],
    (259, "Cog"): [                                  # no Strike, so no third direction
        (1, ["Razor Plate"], {"Defense": 2, "Moves": -4}),
        (2, ["Lucky"], {"Moves": 4}),
    ],
}

# Rows the build does not write yet: an ability that is only proposed, or one this writer cannot
# encode (Leadership and Dispel Magic have their own data classes, 0x202CE and 0x202CD).  Same shape
# as OPTIONS; the dry run lists them.  Empty since 2026-12-11, when every remaining slot was filled
# from existing abilities at the owner's word.  The proposals it held, none endorsed (owner,
# 2026-10-22: "not fully formed ideas"): Venomous Missiles, Piercing Shots, Forest Cover, Hymn,
# Spellward, Martyr, Demoralise, Ambush, Devour, Undying, Bloodrage.
PENDING = {}

PREFER = {"Regeneration": 0x31}                 # 0x53 is the Regeneration spell's enchantment
_BY_NAME = {}
for _a, _n in ability_names.names().items():
    _BY_NAME.setdefault(_n, []).append(_a)


def ability_id(name):
    ids = [PREFER[name]] if name in PREFER else _BY_NAME.get(name, [])
    assert len(ids) == 1, "ability name %r resolves to %r" % (name, ids)
    return ids[0]


def normalise(abilities):
    """[(id, level or None)] ascending by id."""
    out = [(ability_id(a), None) if isinstance(a, str) else (ability_id(a[0]), a[1]) for a in abilities]
    return sorted(out)


def owner_bytes(abilities):
    if not abilities:
        return b"\0"
    ids = [a for a, _ in abilities]
    count = max(ids) + 1
    bitset = bytearray((count + 7) // 8)
    for a in ids:
        bitset[a // 8] |= 1 << (a % 8)
    fields = [(2, struct.pack("<I", count)), (3, bytes(bitset))]
    levelled = [(a, lv) for a, lv in abilities if lv is not None]
    if levelled:
        fields.append((0x31, struct.pack("<II", 0, len(levelled)) +
                       b"".join(struct.pack("<I", a) for a, _ in levelled)))
        for a, lv in levelled:
            fields.append((a + 0x32, encode_dir(struct.pack("<I", MULTILEVEL_DATA),
                                                [(0x0A, bytes([lv])), (0x0B, struct.pack("<H", a))])))
    return encode_dir(b"", fields)


def held(F):
    """{ability id: highest level (0 for single-level)} over the ranks.  (The Always set was
    counted here until 2026-12-15, when build_heroic_always_off.py took the sets off.)"""
    out = {}
    for tag in RANKS:
        if F.get(tag) in (None, b"\0"):
            continue
        f = pfs.parse_dir(F[tag], top=False)
        for a in pfs.abilities_of(f):
            lv = 0
            if a + 0x32 in f:
                rec = pfs.parse_dir(f[a + 0x32], top=True)
                if struct.unpack_from("<I", f[a + 0x32])[0] == MULTILEVEL_DATA and 0x0A in rec:
                    lv = rec[0x0A][0]
            out[a] = max(out.get(a, 0), lv)
    return out


def slot_empty(F, k):
    return F.get(G.OWNER_TAGS[k]) in (None, b"\0") and not any(
        F.get(G.stat_tag(k, i), b"\0") != b"\0" for i in range(G.NSTATS))


def slot_is(F, k, owner, deltas):
    return F.get(G.OWNER_TAGS[k]) == owner and all(
        F.get(G.stat_tag(k, i), b"\0") == struct.pack("<b", deltas.get(i, 0)) for i in range(G.NSTATS))


def describe(abilities, deltas, names):
    a = ", ".join(names[x] + ("" if lv is None else " %d" % lv) for x, lv in abilities) or "-"
    d = " ".join("%s %+d" % (G.STAT_FIELDS[i], v) for i, v in sorted(deltas.items()))
    return a + ("   " + d if d else "")


ONLY = None                                      # --only: the record ids to touch (None = all)


def parse_ids(text):
    out = set()
    for part in text.split(","):
        lo, _, hi = part.strip().partition("-")
        out |= set(range(int(lo), int(hi or lo) + 1))
    return out


def plan(rid, body, undo, caps, names):
    if ONLY is not None and rid not in ONLY:
        return None, []
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    F = dict(fields)
    name = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    rows = OPTIONS.get((rid, name))
    if rows is None:
        if any(r == rid for r, _ in OPTIONS):
            raise SystemExit(f"[ERR] record {rid} is {name!r}, not the type OPTIONS names")
        return None, []
    have = held(F)
    lines, newF = [], dict(F)
    for slot, abil, stats in rows:
        k = slot - 1
        abilities = normalise(abil)
        deltas = {STAT[s]: v for s, v in stats.items() if v}
        assert len(abilities) <= G.MAX_ABILITIES and all(
            G.DELTA_MIN <= v <= G.DELTA_MAX for v in deltas.values()), (name, slot)
        for a, lv in abilities:
            if lv is None:
                assert a not in have, f"{name} option {slot}: already holds {names[a]}"
            else:
                assert lv > have.get(a, 0) and lv <= caps.get(a, lv), \
                    f"{name} option {slot}: {names[a]} {lv} vs held {have.get(a, 0)}, cap {caps.get(a)}"
        owner = owner_bytes(abilities)
        text = describe(abilities, deltas, names)
        if undo:
            if slot_is(F, k, owner, deltas):
                newF[G.OWNER_TAGS[k]] = b"\0"
                for i in range(G.NSTATS):
                    newF.pop(G.stat_tag(k, i), None)
                lines.append(("ok", f"option {slot} emptied ({text})"))
            else:
                lines.append(("same", f"option {slot} is not this script's ({text})"))
        elif slot_is(F, k, owner, deltas):
            lines.append(("same", f"option {slot} already {text}"))
        elif slot_empty(F, k):
            newF[G.OWNER_TAGS[k]] = owner
            for i in range(G.NSTATS):
                newF.pop(G.stat_tag(k, i), None)
                if deltas.get(i):
                    newF[G.stat_tag(k, i)] = struct.pack("<b", deltas[i])
            lines.append(("ok", f"option {slot} -> {text}"))
        else:
            lines.append(("kept", f"option {slot} already authored, not touched"))
    if newF == F:
        return None, [(st, f"{rid:4d} {name:<20} {ln}") for st, ln in lines]
    return heroic_record(prefix, fields, newF, rid), \
        [(st, f"{rid:4d} {name:<20} {ln}") for st, ln in lines]


def heroic_record(prefix, fields, newF, rid):
    """The record with its heroic tags taken from newF, in the editor's order: 0x21, 0x22, 0x23, the
    non-zero delta tags ascending, 0x36.  0x21..0x23 are dropped when no other heroic data remains.
    Every other tag keeps its value from newF and its place from fields.  Also used by
    build_vision_levels.py."""
    newF = dict(newF)
    for t in G.OWNER_TAGS:
        newF.setdefault(t, b"\0")
    bare = (all(newF[t] == b"\0" for t in G.OWNER_TAGS) and G.ALWAYS_TAG not in newF
            and not any(G.stat_tag(k, i) in newF for k in range(3) for i in range(G.NSTATS)))
    head = [(t, newF[t]) for t, _b in fields if t not in HEROIC_TAGS]
    tail = [] if bare else [(t, newF[t]) for t in G.OWNER_TAGS]
    tail += sorted((t, b) for t, b in newF.items() if t in HEROIC_TAGS and t not in G.OWNER_TAGS
                   and t != G.ALWAYS_TAG)
    if G.ALWAYS_TAG in newF:
        tail.append((G.ALWAYS_TAG, newF[G.ALWAYS_TAG]))
    assert max(t for t, _ in head) < min(G.OWNER_TAGS), f"record {rid}: a tag sorts after 0x21"
    return encode_dir(prefix, head + tail)


def run(d, undo, caps, names, quiet=False):
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, seen = list(bodies), {}, set()
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        new, lines = plan(rid, body, undo, caps, names)
        if lines:
            seen.add(rid)
        for st, ln in lines:
            if not quiet:
                print(f"[{st:<4}] {ln}")
        if new is not None:
            out[k] = new
            changed[rid] = new
    missing = {r for r, _ in OPTIONS if ONLY is None or r in ONLY} - seen
    if missing:
        raise SystemExit(f"[ERR] OPTIONS names records that are not in the file: {sorted(missing)}")
    return changed, join(d, base, ent, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="empty the options this script wrote")
    ap.add_argument("--only", help="record ids to touch, e.g. 1-10 or 1,4,7-9 (default: all)")
    a = ap.parse_args()
    global ONLY
    ONLY = parse_ids(a.only) if a.only else None
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    caps, names = ability_names.levels(), ability_names.names()
    d = open(TARGET, "rb").read()
    changed, out = run(d, a.undo, caps, names)
    for (rid, name), rows in PENDING.items():
        if ONLY is not None and rid not in ONLY:
            continue
        for slot, abil, stats in rows:
            print(f"[pend] {rid:4d} {name:<20} option {slot} -> "
                  + ", ".join(x if isinstance(x, str) else "%s %d" % x for x in abil)
                  + "".join(f"   {k} {v:+d}" for k, v in stats.items()))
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
    again, _ = run(out, a.undo, caps, names, quiet=True)
    assert not again, "a second pass would change the file again"
    print(f"[i   ] {len(changed)} unit types, file {len(d)} -> {len(out)} B")
    if a.apply:
        with open(TARGET, "wb") as fh:
            fh.write(out)
        print(f"[i   ] wrote {TARGET}")
    else:
        print("[i   ] dry run -- re-run with --apply to write")


if __name__ == "__main__":
    main()
