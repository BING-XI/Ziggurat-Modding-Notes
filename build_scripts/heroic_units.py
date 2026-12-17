#!/usr/bin/env python3
r"""
heroic_units.py -- what the heroic-option generator needs to know about each unit type that the
data does not say: its FAMILY, its ROLE and the THEMES of its kit.  Written by the session on the
owner's word (2026-12-15: "I think you can write [the unit descriptions] yourself now"), for him to
correct line by line.  Not a build script: it patches nothing and writes nothing.

    python build_scripts/heroic_units.py             the table, sheet by sheet in review order
    python build_scripts/heroic_units.py --check     the same, and exit 1 on any mismatch

What --check holds the table to: every type in the live Unitres.pfs is in it under the name the
file gives it, and nothing else is; every family, role and theme is from the lists below; the
machine and ship families agree with the file's unit-type tag; every type is on exactly one
review sheet; and two rules keep a role honest against the kit (base abilities and medals): a
caster holds Spell Casting, a shooter holds a ranged attack (RANGED below).

FAMILY  what a unit's body and mind can take.  It decides the exclusions.
    folk     living people: anything on offer, leadership and spell casting included.
    fey      magical woodland and water beings, the dark ones too: as folk, and the supernatural
             protections are theirs by nature.
    beast    animals and monsters of flesh: no leadership and nothing social (Rally, Drillmaster,
             Bard's Skills), and no spell casting unless the creature already casts.
    undead   the living dead: no Lucky, no Entangle, and nothing that heals living flesh.
    spirit   beings not of flesh (elementals, shades, fiends, angels, a god's avatar): no biology,
             no poison, and no terrain training.
    machine  built things: no biology, no morale, no mind; what moves them is wheels, water or a
             tunnel.  A war engine on a living carrier is a beast that already carries one.
    ship     a machine that carries: as machine, with the sea or the sky for its terrain.

ROLE  which column patterns apply.  Up to two, the first is the trade.
    line      holds a line: armour and defence first.
    shock     hits hard in melee: attack and the strike enhancements first.
    cavalry   mounted or charging: speed and the charge.
    shooter   its main attack is ranged: the Marksmanship progression is one of its options.
    scout     eyes, speed and hidden movement.
    caster    its trade is spell casting: the Spell Casting progression is one of its options.
    leader    leads others: Rally and Drillmaster are its own.
    trickster lives by stealth, charm or trickery.
    brute     a big creature of strength and endurance.
    predator  a creature that hunts by stealth and speed.
    siege     a war machine.
    transport carries others.
    support   builds, mines, heals or supplies rather than fights.

THEME  words naming what the kit already does.  The generator offers an ability that shares a
word with the unit before any other, so a theme is "extends what the unit does", never a name.
    weapons   bow, crossbow, firearm, thrown, sling, sword, axe, polearm, boulder, breath, gaze, web
    elements  fire, frost, poison, storm, holy, death, nature, shadow, earth, air, water, arcane,
              mind
    terrain   forest, plains, desert, snow, mountain, cave, swamp, sea
    callings  knight, priest, shaman, druid, bard, assassin, legion, berserk, tribal, engineer,
              fey, giant, elemental, dragon, demon, angel
    creatures animal, bird, canine, insect, serpent, spider

SHEETS  the review sheets in the order the owner reviews them (Goblins, the dead and the Humans
        are done); the generator prints its proposals sheet by sheet.

Each line: record id -> (name as the data has it, family, (roles), (themes)).
"""
import os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))

FAMILIES = ("folk", "fey", "beast", "undead", "spirit", "machine", "ship")
ROLES = ("line", "shock", "cavalry", "shooter", "scout", "caster", "leader", "trickster", "brute",
         "predator", "siege", "transport", "support")
THEMES = ("bow", "crossbow", "firearm", "thrown", "sling", "sword", "axe", "polearm", "boulder",
          "breath", "gaze", "web",
          "fire", "frost", "poison", "storm", "holy", "death", "nature", "shadow", "earth", "air",
          "water", "arcane", "mind",
          "forest", "plains", "desert", "snow", "mountain", "cave", "swamp", "sea",
          "knight", "priest", "shaman", "druid", "bard", "assassin", "legion", "berserk", "tribal",
          "engineer", "fey", "giant", "elemental", "dragon", "demon", "angel",
          "animal", "bird", "canine", "insect", "serpent", "spider")
# The abilities with a ranged attack (re_tools/ranged_stats.py, read from the live DLL): what a
# shooter's kit has to hold.
RANGED = ("Archery", "Black Bolts", "Black Breath", "Call Flames", "Cold Breath", "Divine Breath",
          "Doom Gaze", "Fire Breath", "Fire Cannon", "Fire Musket", "Flame Throwing", "Frost Bolts",
          "Holy Bolts", "Hurl Boulder", "Hurl Flaming Skull", "Hurl Stones", "Lightning Bolts",
          "Magic Bolts", "Poison Breath", "Poison Darts", "Poison Spit", "Self Destruct",
          "Shoot Bane Javelin", "Shoot Bolt", "Throw Explosive Flask", "Throw Javelin",
          "Thunderstrike")
MEDALS = (0x19, 0x20, 0x1E, 0x1F)      # base abilities and the three medals

UNITS = {
    # ---- Humans: the owner's own standard, from his edits of 2026-10-30 ---------------------------------
    0: ("Human Crossbowman", "folk", ("shooter",), ("crossbow",)),
    1: ("Human Priest", "folk", ("caster",), ("holy", "priest")),
    2: ("Human Lancer", "folk", ("cavalry", "scout"), ("polearm", "plains")),
    3: ("Human Man-at-Arms", "folk", ("line",), ("sword",)),
    4: ("Human Pikeman", "folk", ("line",), ("polearm",)),
    5: ("Human Charlatan", "folk", ("trickster", "caster"), ("bard", "shadow", "arcane")),
    6: ("Human Cavalier", "folk", ("leader", "cavalry"), ("knight",)),
    7: ("Air Galley", "ship", ("transport", "shooter"), ("air", "firearm")),
    8: ("Human Musketeer", "folk", ("shooter",), ("firearm",)),
    9: ("Human Zweihander", "folk", ("shock",), ("sword",)),
    10: ("Human Archer", "folk", ("shooter",), ("bow",)),

    # ---- Azracs: desert, fire, the javelin and the bow of Yaka ------------------------------------------
    18: ("Azrac Bowman", "folk", ("shooter",), ("bow", "desert")),
    19: ("Azrac Yakamajal", "folk", ("caster",), ("priest", "fire", "holy", "desert")),
    20: ("Azrac Rider", "folk", ("cavalry", "scout"), ("desert",)),
    21: ("Azrac Swordsman", "folk", ("line",), ("sword", "desert")),
    22: ("Azrac Yaka Avatar", "spirit", ("caster", "leader"), ("fire", "holy", "desert")),
    274: ("Azrac Scorpion Man", "folk", ("shock",), ("poison", "desert")),

    # ---- Desert and jungle creatures -------------------------------------------------------------------
    23: ("Elephant", "beast", ("brute",), ("plains",)),
    24: ("Beholder", "beast", ("caster",), ("gaze", "mind", "shadow")),
    25: ("Djinn", "spirit", ("caster",), ("fire", "storm", "air")),
    26: ("Sandworm", "beast", ("predator",), ("desert", "cave")),
    27: ("Scorpion", "beast", ("predator",), ("desert", "poison", "cave")),
    28: ("Azrac Javelineer", "folk", ("shooter",), ("thrown", "desert")),
    29: ("Azrac Chariot", "folk", ("cavalry", "shooter"), ("thrown", "desert")),
    30: ("Azrac Howdah", "beast", ("shooter", "brute"), ("bow", "desert")),

    # ---- Frostlings: snow, the hunt, the cold -----------------------------------------------------------
    36: ("Frostling Archer", "folk", ("shooter",), ("bow", "snow")),
    37: ("Frostling Shaman", "folk", ("caster",), ("shaman", "frost", "snow")),
    38: ("Frostling Wolf Rider", "folk", ("cavalry", "scout"), ("snow", "forest")),
    39: ("Frostling Swordsman", "folk", ("line",), ("sword", "snow")),
    40: ("Dire Penguin", "beast", ("predator",), ("snow", "water")),
    41: ("Yeti", "beast", ("brute",), ("snow", "mountain", "forest")),
    42: ("Frost Queen", "fey", ("caster", "leader"), ("frost", "snow", "fey")),
    43: ("Glacier Drake", "beast", ("brute", "caster"), ("dragon", "frost")),
    44: ("Frostling Nordic Glow", "spirit", ("shock",), ("frost", "holy", "air")),
    45: ("Frostling Frakkaman", "folk", ("shooter",), ("thrown", "snow")),
    46: ("Frostling Mammoth Rider", "folk", ("cavalry", "shooter"), ("snow", "thrown")),
    47: ("Frostling Sherpa", "folk", ("scout",), ("snow", "mountain", "cave")),

    # ---- Lizardmen and the swamp -------------------------------------------------------------------------
    54: ("Lizardman Archer", "folk", ("shooter",), ("bow", "water", "swamp")),
    55: ("Lizardman Shaman", "folk", ("caster",), ("shaman", "water", "nature", "swamp")),
    56: ("Lizardman Frog Rider", "folk", ("cavalry", "shooter"), ("water", "swamp", "poison")),
    57: ("Lizardman Club-Sword", "folk", ("line",), ("sword", "water", "swamp")),
    58: ("Salamander", "folk", ("shock", "caster"), ("fire",)),
    59: ("Lurker", "beast", ("predator",), ("water", "cave")),
    60: ("Giant Slug", "beast", ("shooter",), ("poison", "cave", "swamp")),
    61: ("Swamp Wyvern", "beast", ("predator",), ("poison", "swamp", "dragon")),
    62: ("Turtle Catapult", "beast", ("siege",), ("water", "swamp", "boulder")),
    63: ("Turtle Ballista", "beast", ("siege",), ("water", "swamp", "crossbow")),
    64: ("Turtle Ram", "machine", ("siege",), ("water", "swamp")),
    65: ("Basilisk", "beast", ("brute",), ("gaze", "poison", "cave", "earth")),
    66: ("Lizardman Javelineer", "folk", ("shooter",), ("thrown", "water", "swamp")),

    # ---- Elves and the forest ----------------------------------------------------------------------------
    72: ("Elf Longbowman", "folk", ("shooter",), ("bow", "forest")),
    73: ("Elf Cleric", "folk", ("caster",), ("priest", "nature", "forest")),
    74: ("Elven Dragoon", "folk", ("cavalry", "shooter"), ("bow", "forest")),
    75: ("Elf Longswordsman", "folk", ("line",), ("sword", "forest")),
    76: ("Fairy", "fey", ("trickster",), ("fey", "nature", "forest", "air")),
    77: ("Nymph", "fey", ("trickster",), ("fey", "mind", "forest", "water")),
    78: ("Elf Ranger", "folk", ("scout", "shooter"), ("forest", "bow", "mountain")),
    79: ("Unicorn", "fey", ("cavalry", "caster"), ("fey", "nature", "forest", "holy")),
    80: ("Nature Elemental", "spirit", ("caster", "brute"), ("elemental", "nature", "forest")),
    81: ("Elf Sergeant", "folk", ("line", "leader"), ("sword", "forest")),
    82: ("Elf Druidess", "folk", ("caster",), ("druid", "nature", "forest")),
    83: ("Ent", "beast", ("shooter", "brute"), ("nature", "forest", "boulder")),

    # ---- Halflings and their meadow ----------------------------------------------------------------------
    90: ("Halfling Slinger", "folk", ("shooter",), ("sling", "plains")),
    91: ("Halfling Cleric", "folk", ("caster",), ("priest", "plains")),
    92: ("Halfling Pony Rider", "folk", ("cavalry",), ("plains",)),
    93: ("Halfling Swordsman", "folk", ("line",), ("sword", "plains")),
    94: ("Halfling Rogue", "folk", ("trickster", "shooter"), ("shadow", "thrown", "plains")),
    95: ("Halfling Eagle Rider", "folk", ("cavalry", "scout"), ("air", "bird")),
    99: ("Halfling Cockatrice Hussar", "folk", ("cavalry", "shock"), ("plains", "poison", "gaze")),

    # ---- Woodland beings ---------------------------------------------------------------------------------
    96: ("Satyr", "fey", ("trickster",), ("fey", "bard", "mind", "forest")),
    97: ("Leprechaun", "fey", ("trickster", "caster"), ("fey", "shadow", "fire")),
    98: ("Centaur", "beast", ("cavalry", "shooter"), ("forest", "thrown")),
    101: ("Leshy", "spirit", ("caster", "brute"), ("nature", "forest", "shadow", "cave")),
    271: ("Fairy Dragon", "fey", ("trickster",), ("dragon", "fey", "forest", "poison")),

    # ---- Dwarves: stone, fire, the forge -----------------------------------------------------------------
    108: ("Dwarf Archer", "folk", ("shooter",), ("bow", "mountain", "cave")),
    109: ("Dwarf Cleric", "folk", ("caster",), ("priest", "earth", "cave", "fire")),
    110: ("Dwarf Boar Rider", "folk", ("cavalry",), ("axe", "mountain")),
    111: ("Dwarf Axeman", "folk", ("line",), ("axe", "cave")),
    112: ("Dwarf Berserker", "folk", ("shock",), ("berserk",)),
    113: ("Giant", "folk", ("brute", "shooter"), ("giant", "mountain", "boulder")),
    114: ("Dwarven Balloon", "ship", ("transport",), ("air", "engineer", "firearm")),
    115: ("Dwarf First Born", "folk", ("leader", "shock"), ("fire", "earth", "mountain")),
    116: ("Dwarf Mole", "beast", ("scout",), ("cave", "mountain", "earth")),
    117: ("Dwarf Arbalest", "folk", ("shooter",), ("crossbow", "cave")),
    118: ("Dwarf Miner", "folk", ("support",), ("cave", "engineer", "mountain")),

    # ---- Highmen and the heavens -------------------------------------------------------------------------
    126: ("Highman Archer", "folk", ("shooter",), ("bow", "holy")),
    127: ("Highman Chanter", "folk", ("caster", "leader"), ("holy", "bard", "priest", "legion")),
    128: ("Highman Paladin", "folk", ("cavalry", "leader"), ("holy", "knight", "priest")),
    129: ("Highman Legionary", "folk", ("line",), ("holy", "legion", "sword")),
    130: ("Spirit Puppet", "spirit", ("shooter",), ("holy", "air")),
    131: ("Titan", "spirit", ("brute",), ("giant",)),
    132: ("Valkyrie", "spirit", ("cavalry",), ("holy", "death", "air")),
    133: ("Astra", "spirit", ("caster", "leader"), ("holy", "angel", "air")),
    134: ("Highman Avenger", "folk", ("shock", "scout"), ("holy", "assassin")),
    135: ("Highman Legionary", "folk", ("line",), ("holy", "legion")),
    136: ("Highman Chariot", "folk", ("shooter", "cavalry"), ("holy", "bow")),

    # ---- Dark Elves and the dark -------------------------------------------------------------------------
    144: ("Dark Elf Longbowman", "folk", ("shooter",), ("bow", "cave", "shadow")),
    145: ("Dark Elf Storm Priest", "folk", ("caster",), ("priest", "storm", "cave")),
    146: ("Dark Elf Mounted Sergeant", "folk", ("cavalry", "scout"), ("storm", "cave")),
    147: ("Dark Elf Longswordman", "folk", ("line",), ("sword", "cave")),
    148: ("Lady of Pain", "fey", ("trickster",), ("shadow", "mind")),
    149: ("Dark Elf Executioner", "folk", ("shock", "trickster"), ("death", "assassin", "shadow")),
    150: ("Spider Queen", "fey", ("caster", "trickster"), ("spider", "poison", "shadow", "cave")),
    151: ("Shadow", "spirit", ("predator",), ("shadow", "death", "mind")),
    152: ("Incarnate", "spirit", ("caster", "brute"), ("death", "shadow", "mind")),
    153: ("Dark Elf Sergeant", "folk", ("line", "leader"), ("polearm", "cave")),
    154: ("Dark Elf Spider Thane", "folk", ("line", "scout"), ("spider", "cave", "forest")),

    # ---- Orcs and their beasts ---------------------------------------------------------------------------
    162: ("Orc Archer", "folk", ("shooter",), ("bow",)),
    163: ("Orc Shaman", "folk", ("caster",), ("shaman", "tribal")),
    164: ("Orc Heavy Cavalry", "folk", ("cavalry",), ("tribal",)),
    165: ("Orc Swordsman", "folk", ("line",), ("sword", "tribal")),
    166: ("Orc Warlord", "folk", ("leader", "shock"), ("tribal",)),
    167: ("Kobold", "folk", ("scout", "trickster"), ("cave", "poison", "mountain")),
    168: ("Doom Bat", "beast", ("predator",), ("cave", "shadow", "mind", "poison")),
    169: ("Orc Assassin", "folk", ("trickster", "shooter"), ("poison", "assassin", "shadow")),
    170: ("Red Dragon", "beast", ("brute", "caster"), ("dragon", "fire")),
    171: ("Orc Axeman", "folk", ("line",), ("axe", "tribal")),
    172: ("Orc Javelineer", "folk", ("shooter",), ("thrown", "tribal")),
    173: ("Minotaur", "beast", ("shock",), ("berserk", "cave")),

    # ---- Goblins and the underground --------------------------------------------------------------------
    180: ("Goblin Darter", "folk", ("shooter",), ("poison", "thrown", "cave")),
    181: ("Goblin Shaman", "folk", ("caster",), ("shaman", "poison")),
    182: ("Goblin Wolf Rider", "folk", ("cavalry", "scout"), ("forest", "canine")),
    183: ("Goblin Spearman", "folk", ("line",), ("polearm", "poison", "cave")),
    184: ("Troll", "beast", ("brute", "shooter"), ("cave", "boulder")),
    185: ("Goblin Wyvern Rider", "folk", ("cavalry", "scout"), ("poison", "dragon", "air")),
    186: ("Goblin Bomber", "folk", ("shock",), ("fire", "engineer")),
    187: ("Karagh", "beast", ("brute",), ("cave",)),
    188: ("Goblin Big Beetle", "beast", ("brute",), ("insect", "poison", "cave", "mountain")),
    189: ("Goblin Butcher", "folk", ("shock",), ("polearm", "death", "poison")),
    190: ("Werewolf", "beast", ("shock", "scout"), ("forest", "canine")),

    # ---- The dead and the fiends -------------------------------------------------------------------------
    198: ("Undead Archer", "undead", ("shooter",), ("bow", "death")),
    199: ("Undead Doom Priest", "undead", ("caster",), ("priest", "death", "shadow")),
    200: ("Undead Knight", "undead", ("cavalry",), ("death", "knight")),
    201: ("Undead Swordsman", "undead", ("line",), ("sword", "death")),
    202: ("Hell Hound", "undead", ("predator",), ("fire", "canine", "death")),
    203: ("Undead Reaper", "undead", ("caster", "brute"), ("death", "shadow", "air")),
    204: ("Undead Bone Horror", "undead", ("brute",), ("death", "cave")),
    205: ("Demon", "spirit", ("caster", "shock"), ("demon", "fire", "death", "air")),
    206: ("Undead Wraith", "undead", ("shock",), ("death", "shadow", "frost")),
    220: ("Undead Mummy", "undead", ("brute",), ("death", "desert")),
    239: ("Necromancer", "folk", ("caster",), ("death",)),

    # ---- Dragons and beings of legend -------------------------------------------------------------------
    216: ("Gold Dragon", "beast", ("brute", "caster"), ("dragon", "holy")),
    217: ("Black Dragon", "beast", ("brute", "caster"), ("dragon", "poison", "death")),
    218: ("Mermaid", "fey", ("trickster",), ("fey", "water", "sea", "mind")),
    219: ("Sea Serpent", "beast", ("brute",), ("serpent", "sea", "water")),
    221: ("Syron", "spirit", ("shock",), ("arcane",)),
    222: ("Black Spider", "beast", ("predator",), ("spider", "poison", "cave", "forest")),
    230: ("Mercury Dragon", "beast", ("brute",), ("dragon", "poison", "arcane")),

    # ---- Elementals --------------------------------------------------------------------------------------
    224: ("Air Elemental", "spirit", ("shock",), ("elemental", "air", "storm")),
    225: ("Earth Elemental", "spirit", ("brute", "shooter"), ("elemental", "earth", "boulder", "cave")),
    226: ("Fire Elemental", "spirit", ("shooter", "shock"), ("elemental", "fire")),
    227: ("Water Elemental", "spirit", ("shock",), ("elemental", "water")),
    228: ("Fire Sprite", "spirit", ("shooter",), ("elemental", "fire")),

    # ---- Wild things -------------------------------------------------------------------------------------
    234: ("Great Eagle", "beast", ("scout", "shock"), ("air", "bird", "mountain")),
    235: ("Wild Boar", "beast", ("cavalry",), ("forest", "animal")),
    236: ("Giant Frog", "beast", ("shooter", "transport"), ("water", "poison", "swamp")),
    237: ("Wolf", "beast", ("scout",), ("forest", "canine")),
    238: ("Druid", "folk", ("caster",), ("druid", "nature", "forest", "storm")),
    240: ("Hydra", "beast", ("brute",), ("serpent", "swamp", "poison")),

    # ---- Machines and ships ------------------------------------------------------------------------------
    246: ("Bombard", "machine", ("siege",), ("firearm", "fire", "boulder")),
    247: ("Flame Thrower", "machine", ("siege",), ("fire", "breath")),
    248: ("Undead Skull Thrower", "machine", ("siege",), ("death", "fire", "boulder")),
    249: ("Undead Bone Ram", "machine", ("siege",), ("death",)),
    250: ("Battering Ram", "machine", ("siege",), ()),
    251: ("Catapult", "machine", ("siege",), ("boulder",)),
    252: ("Frost Blower", "machine", ("siege",), ("frost", "breath")),
    253: ("Drill", "machine", ("siege", "support"), ("earth", "engineer", "cave")),
    254: ("Ballista", "machine", ("siege",), ("crossbow",)),
    255: ("Builder", "machine", ("support",), ("engineer",)),
    256: ("Shredder Bolt", "machine", ("siege",), ("crossbow",)),
    257: ("Filth Spreader", "machine", ("siege",), ("poison", "engineer")),
    258: ("Dragon Ship", "ship", ("shooter", "transport"), ("sea", "bow")),
    259: ("Cog", "ship", ("transport",), ("sea",)),
    260: ("Galley", "ship", ("transport", "shock"), ("sea",)),
    261: ("Carrack", "ship", ("transport", "shooter"), ("sea", "firearm")),
    263: ("Guild Zeppelin", "ship", ("transport", "shooter"), ("air", "firearm", "engineer")),
    270: ("Plated Ram", "machine", ("siege",), ()),
    285: ("Supply Caravan", "machine", ("transport", "support"), ("plains",)),
    231: ("Aether Barge", "ship", ("transport", "caster"), ("air", "arcane", "shadow")),
}

# The review sheets, in the order the owner reviews them: Goblins, the dead (2026-12-13) and the
# Humans (2026-12-17, done first at the owner's word) are done.  A type with a race of its own
# (Elephant, Djinn, Shadow, ...) sits on the sheet of the country or the kind it belongs to.  Every
# type is on exactly one sheet.
SHEETS = (
    ("Goblins and the underground", (180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 167)),
    ("The dead and the fiends", (198, 199, 200, 201, 202, 203, 204, 205, 206, 220, 239)),
    ("Humans", (0, 1, 2, 3, 4, 5, 6, 8, 9, 10)),
    ("Frostlings and the snow", (36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47)),
    ("Lizardmen and the swamp", (54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 240)),
    ("Elves and the forest", (72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 96, 97, 98, 101, 238, 271)),
    ("Halflings and the meadow", (90, 91, 92, 93, 94, 95, 99)),
    ("Dwarves and the mountains", (108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118)),
    ("Highmen and the heavens", (126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136)),
    ("Dark Elves and the dark", (144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154)),
    ("Orcs and their beasts", (162, 163, 164, 165, 166, 168, 169, 170, 171, 172, 173)),
    ("Azracs and the desert", (18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 274)),
    ("Dragons and beings of legend", (216, 217, 218, 219, 221, 222, 230)),
    ("Elementals", (224, 225, 226, 227, 228)),
    ("Wild things", (234, 235, 236, 237)),
    ("Machines and ships", (7, 231, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257,
                            258, 259, 260, 261, 263, 270, 285)),
)


def kit_abilities(F):
    """The ability ids a unit type holds at base and on its medals (not in an option)."""
    import pfs
    out = set()
    for tag in MEDALS:
        if F.get(tag) not in (None, b"\0"):
            out |= set(pfs.abilities_of(pfs.parse_dir(F[tag], top=False)))
    return out


def check(d=None):
    """([(rid, name, family, roles, themes, what the data says)], [problems])."""
    import pfs
    import ability_names
    from build_heroic_spellcasting import TARGET, decode_dir, split
    names = ability_names.names()
    SC_ID = [a for a in names if names[a] == "Spell Casting"]
    problems = []
    if not UNITS:
        problems.append("the table is empty")
    on_sheets = [rid for _sheet, rids in SHEETS for rid in rids]
    for rid in sorted(set(UNITS) - set(on_sheets)):
        problems.append("%d %s is on no sheet" % (rid, UNITS[rid][0]))
    for rid in sorted(set(on_sheets) - set(UNITS)):
        problems.append("%d is on a sheet and not in the table" % rid)
    for rid in sorted(set(r for r in on_sheets if on_sheets.count(r) > 1)):
        problems.append("%d %s is on two sheets" % (rid, UNITS.get(rid, ("?",))[0]))
    for rid, (name, fam, roles, themes) in sorted(UNITS.items()):
        if fam not in FAMILIES:
            problems.append("%d %s: family %r is not one of %s" % (rid, name, fam, FAMILIES))
        if not roles or len(roles) > 2 or len(set(roles)) != len(roles) or any(r not in ROLES for r in roles):
            problems.append("%d %s: roles %r" % (rid, name, roles))
        if len(set(themes)) != len(themes) or any(t not in THEMES for t in themes):
            problems.append("%d %s: themes %r" % (rid, name, themes))
    rows = []
    if d is None:
        if not os.path.isfile(TARGET):
            return rows, problems + ["%s not found" % TARGET]
        d = open(TARGET, "rb").read()
    _base, ent, bodies = split(d)
    seen = set()
    for (rid, *_), body in zip(ent, bodies):
        F = dict(decode_dir(body, top=True)[1])
        name = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
        race = pfs.pstr(F[0x0A]).strip() if 0x0A in F else ""
        utype = F[0x15][0] if 0x15 in F else -1
        seen.add(rid)
        if rid not in UNITS:
            problems.append("%d %s is in the file and not in the table" % (rid, name))
            rows.append((rid, name, "", (), (), (race, utype)))
            continue
        tname, fam, roles, themes = UNITS[rid]
        if tname != name:
            problems.append("%d: the file names it %r, the table %r" % (rid, name, tname))
        if (fam in ("machine", "ship")) != (utype == 2):
            problems.append("%d %s: family %s, but the file's unit type is %d (%s)"
                            % (rid, name, fam, utype, {0: "humanoid", 1: "creature", 2: "machine"}.get(utype, "?")))
        if "caster" in roles and not any(a in SC_ID for a in kit_abilities(F)):
            problems.append("%d %s: role caster, but no Spell Casting in its kit" % (rid, name))
        if "shooter" in roles and not any(names.get(a) in RANGED for a in kit_abilities(F)):
            problems.append("%d %s: role shooter, but no ranged attack in its kit" % (rid, name))
        rows.append((rid, name, fam, roles, themes, (race, utype)))
    for rid in sorted(set(UNITS) - seen):
        problems.append("%d %s is in the table and not in the file" % (rid, UNITS[rid][0]))
    return rows, problems


def main():
    rows, problems = check()
    by_rid = {rid: (name, fam, roles, themes, (race, utype)) for rid, name, fam, roles, themes, (race, utype) in rows}
    for sheet, rids in SHEETS:
        print("\n== %s (%d)" % (sheet, len(rids)))
        for rid in rids:
            name, fam, roles, themes, (race, utype) = by_rid.get(rid, (UNITS.get(rid, ("?",))[0], "", (), (), ("", -1)))
            print("  %3d %-27s %-7s %-18s %s" % (rid, name, fam, "/".join(roles), ", ".join(themes)))
    unsheeted = [rid for rid in sorted(by_rid) if rid not in set(r for _s, rids in SHEETS for r in rids)]
    if unsheeted:
        print("\n== on no sheet")
        for rid in unsheeted:
            name, fam, roles, themes, (race, utype) = by_rid[rid]
            print("  %3d %-27s %-7s %-18s %s" % (rid, name, fam, "/".join(roles), ", ".join(themes)))
    fam_count, role_count = {}, {}
    for _rid, name, fam, roles, _themes, _f in rows:
        fam_count[fam] = fam_count.get(fam, 0) + 1
        if roles:
            role_count[roles[0]] = role_count.get(roles[0], 0) + 1
    print("\n%d unit types.  Families: %s." % (len(rows), ", ".join("%s %d" % kv for kv in sorted(fam_count.items()))))
    print("First roles: %s." % ", ".join("%s %d" % kv for kv in sorted(role_count.items(), key=lambda kv: -kv[1])))
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print("  " + p)
    if problems and "--check" in sys.argv:
        sys.exit(1)


if __name__ == "__main__":
    main()
