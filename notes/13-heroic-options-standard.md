# Heroic options — the standard

How a unit type's heroic options are designed. Derived from the owner's edits of the Human options
(saved in AoWzEd, 2026-10-30) and his rulings of 2026-10-21/22; his edits are the examples. A heroic
unit takes one of its type's options: up to three per type, each up to three abilities (a levelled
one counts once) plus six stat deltas, −10..+10 (`build_scripts/heroicchoice.py`). The owner authors
and fine-tunes options in the editor; `build_heroic_options.py` only writes first drafts into empty
slots.

## Shape of an option

- One clear direction per option, and three different directions per type.
- Two or three abilities that work together are the norm: Throw Javelin + Marksmanship 4 +
  Skirmisher (Lancer); Magic Immunity + Magic Strike + Magebane (Pikeman); Mantle of Gloom +
  Invisibility (Priest).
- Small stat deltas, +1 or +2, season most options and follow the direction: the Lancer's
  monster-hunter option is Fearless + Monster Slaying with DAM +1, MV +4, RES +1. A bare-stat option
  is rare.
- No padding: an ability that adds little to the direction comes off (Night Vision was dropped from
  the Musketeer's Marksmanship 8).
- One ability may appear in two options of the same type (Mental Discipline in two of the
  Zweihander's).

## What the stats and protections mean

- **Armour is Defense.** Heavy armour = DEF up, Moves down: Man-at-Arms DEF +2, MV −4.
- **Physical Protection is not armour.** It means flesh that mundane weapons barely hurt — the mark of
  a supernatural creature. Never give it to mundane troops.
- **Shield is a baseline ability only** (2026-12-10): whether a unit carries a shield follows its
  concept and graphic, so Shield goes in no heroic option and no medal set.
- **An ability must fit the unit's weapon** (2026-12-10): a javelin neither parries nor is a
  shield, so no Parry for a javelin thrower. The Azrac and Lizardman Javelineers' option 3 lost
  Parry that day (now Assassin + Marksmanship 6, and Marksmanship 8).
- **No Lucky for the undead** (2026-12-10): too positive for the already dead. Reforming Flesh
  carries the "will not stay down" idea for them.
- Physical Immunity: never. Elemental Protections: never; use the elemental Immunities. Magic
  Protection: fine. Magic Immunity: fine inside a mage-hunter package (Pikeman: Magic Immunity +
  Magic Strike + Magebane, RES +2).

## Maluses

- A strong gain carries a cost. Extra Shots comes with DEF −1, MV −2 (Musketeer) or MV −4 (Air
  Galley); heavy armour with MV −4; Flying with DEF and MV down.
- Nothing else takes a malus.

## Roles

- **A first ranged attack is allowed**, bundled with enough Marksmanship to land and a way to use it:
  Lancer Throw Javelin + Marksmanship 4 + Skirmisher, DEF +1. A shooter may gain a second ranged attack
  (Air Galley: True Seeing + Magic Bolts).
- **Skirmisher** works after melee and ranged attacks alike (the attack costs 12 moves instead of the
  turn, once per round); pair it with mobility or terrain (Musketeer: Wall Climbing + Skirmisher).
  Only a unit with a ranged attack takes it (2026-12-13), and the attack may be the option's own, as
  the Lancer's Throw Javelin is.
- **Shooters:** Extra Shots with its malus; a top Marksmanship on its own; or Skirmisher with a
  movement or terrain ability.
- **Scouts:** Vision above the base, ATK +1, MV +4 (Lancer: base IV, option VIII; the ten scouts of
  `build_vision_levels.py`: base + 3). Mundane vision rises only here, never on the medals.
- **Leaders and line troops:** Rally, Drillmaster, Bard's Skills, Mental Discipline (Cavalier: Bard's
  Skills + Drillmaster + Rally, RES +2; Man-at-Arms: Rally + Mental Discipline, RES +4).
- **A non-caster** can take Spell Casting 1 as a battle-mage option (Zweihander, RES +1).
- **Machines and ships:** a shooter takes Extra Shots with MV −4, Marksmanship 8 (with HP +4 on a
  ship, as the Air Galley) and one more direction; a machine or ship without Strike takes two
  options, Razor Plate with DEF +2, MV −4 and Lucky with MV +4 (Turtle Ram, 2026-12-10).
- **A holy unit can turn dark:** Priest Cause Fear + Round Attack, ATK +2; Mantle of Gloom +
  Invisibility, MV +2.

## Which abilities

- Existing abilities, plus the new ones the owner has endorsed: Extra Shots, Rally, Skirmisher,
  Searing Aura, Mirror Image, Mental Discipline, Rime Aura, Lucky, Smoky Haze, Stone Gaze, Eldritch
  Strike (2026-11-02: the Charlatan's option 3, the Valkyrie's option 1). Proposals he has not
  endorsed stay out.
- Dispel Magic and Leadership stay out: `build_heroic_options.py` cannot write their data classes.

## The review against the ratings (from 2026-12-12)

The owner asked for every type's options to be reviewed against `14-ability-ratings.md`, race by
race and on his word. Races keep the shape above. What the review added is the "Rules for an option"
list in that file: no HP delta, Defence before Resistance, Rally only for a unit that leads others,
and a Marksmanship option set by the level the unit already holds. The Goblins were first
(`build_heroic_rebalance.py`, 2026-12-13); the Undead followed the same evening, sorted by the
rulings below. That script rewrites a filled slot, where
`build_heroic_options.py` only fills an empty one.

## Rulings of 2026-12-13

- **No named sets.** The owner finds naming a heroic option dubious: the theme has to come from the
  abilities and stats it grants.
- **A trichotomy for most units: martial, rogue, magic** (the owner's proposal, made on the Undead).
  How the abilities sort into the three is the session's reading, for him to correct:
  - *Martial*, how it fights and takes hits: ATK, DEF, DAM; armour; Extra Strike, Round Attack,
    Charge, Parry; what its weapon does on a strike (Death Strike, Poison Strike, the elemental
    strikes, Lifestealing); Marksmanship, Extra Shots and the other ranged attacks; the slaying
    abilities; Fearless; Rally, Drillmaster.
  - *Rogue*, how it moves and stays unseen: Moves; Skirmisher; the terrain movements, Wall Climbing,
    Wall Passage; Night Vision, Vision; Concealment, Invisibility, Mantle of Gloom;
    Assassin; Lucky.
  - *Magic*, what it casts and what wards it: Spell Casting, Channeling, Thaumaturgy and the caster
    abilities; Healing, Turn Undead, Dominate, Invoke Death, Dispel Magic; the auras; the bolts and
    breaths; the immunities and protections, Mental Discipline; Regeneration, Reforming Flesh;
    Mirror Image; Physical Protection; True Seeing; Entangle and Entangle Strike, which are
    Life-themed.

  Casters, beings of pure magic and machines need not fit it ("most units").
- **First Strike is a baseline ability of the unit's weapon**, as Shield is: it belongs on the base
  of a unit with a spear or the like, never on a medal or in an option. Parry may still sit in an
  option (the owner kept it on the Goblin Spearman the same day).
- **Skirmisher only for a unit with a ranged attack.** A skirmisher is a shooter who moves. The
  attack may come with the option (the Lancer's Throw Javelin); a unit that only strikes in melee
  does not take it. The rule came on a proposed Skirmisher option for the Undead Swordsman, which
  has no ranged attack.
- **Entangle and Entangle Strike are Life-themed.** They stay with the living and off the undead.
  The session had sorted Entangle Strike under rogue; it sits under magic.
- **True Seeing is a magical ability**, not part of a unit's mundane sight (the owner, later the
  same day, on two options proposed as Night Vision + True Seeing). It goes in no option beside
  Night Vision, Vision or the terrain abilities. His own hold it with Magic Bolts (the Air Galley)
  and with Magebane (the Zweihänder). The session had sorted it under rogue; it sits under magic.

## Ruling of 2026-12-15: the Always set is out

- **Guaranteed progression stops at Gold.** The owner: "the 'Always' levelup — what a unit always
  gets for reaching Heroic — was a mistake ... it's okay to get rid of it, so that guaranteed
  progression stops at gold. Instead, progression of multi-level abilities will be one of the heroic
  options, making it easier to fill out three good options per unit."
- What it was: from 2026-10-20 every type carried an Always set, one level past Gold of each
  multi-level ability that rose on its medals (Spell Casting excepted), granted to every heroic unit
  besides its option. Three sets were the owner's own: the Human Charlatan's, the Kobold's, the
  Demon's.
- What changed the same day, at his word (`build_heroic_always_off.py`; the grant out of
  `build_heroicchoice.py`, the editor's Always tab out of `build_deved_heroicchoice.py`,
  `build_heroic_progressions.py` retired): 87 sets came off, and 41 Marksmanship options on 41 types
  went down one level, because each had been costed against the Always level and so keeps its worth
  — the same levels over Gold as before. Two stayed: the Azrac Yaka Avatar's options 2 and 3 hold
  Marksmanship VI, which its Always set already gave; they granted nothing, and grant one level over
  Gold now.
- **For the review: a levelled ability in an option is read against Gold**, the highest level the
  type reaches on its ranks (the editor's Powerlevel readout counts the same). The next level of an
  ability that grows on the medals is an ordinary option, rated as such. The owner left it to the
  review to make such progression one of the three options where a type wants it.
- Old saves: a unit that is already heroic keeps what it was granted ("a bit scuffed", the owner).
- Seen on the way, left for the race passes: the Doom Bat has three empty options and now nothing at
  all at Heroic; 30 types carry one or two options only; the Demon's option 1 holds Spell Casting II,
  which it already has at Gold.

## Ruling of 2026-12-17: the band, and the Humans

- **The band.** Shown the Humans' thirty options with their ratings (1.5 to 8.0; the Goblins and the
  Undead, rebalanced, sit at 3 to 5.5), the owner ruled "Sure, go ahead" on this: an option sits at
  **3.0 to 5.5**, and a type's three within about 2.5 of each other; **a stat delta comes off before
  an ability does**; and **a two-ability option that is the type's signature may stand at 6.0** (the
  Priest's Cause Fear + Round Attack and its Mantle of Gloom + Invisibility). The figures are the
  session's, from the two passes before; the ruling makes them the owner's.
- **Channeling may sit beside the Spell Casting progression** ("Nah, we can totally add channeling,
  that's fine"), where that option alone, at 2.5, sits under the band: the Priest's and the
  Charlatan's option 1. It is the first heroic option to hold Channeling.
- **The Humans were rebalanced on that word** (`build_heroic_rebalance.py`, records 0-6 and 8-10):
  18 of the 30 options change and 12 stay; the Air Galley was in the band already. Seven changes
  follow rulings later than his edits of 2026-10-30: the Crossbowman's and the Archer's Marksmanship
  options; four HP +4 deltas (Pikeman 1, Cavalier 2 and 3, Charlatan 3); Magic Immunity outside a
  mage-hunter package (Charlatan 1). Eleven are the band, eight of them a stat change alone. The
  rows and their reasons are in the script. Launch-tested only.
- **How the pass was drafted**, the first go at the process the generator is for: the session wrote a
  brief (the rulings, the open points as stated assumptions, the band) and a read-only checker
  (`zigtool.py`, in scratch: the editor's Powerlevel figure plus the rulings as checks), and two
  subagents drafted five types each against it. The session scored every option again, differed
  with the drafts on the Priest's signature pair, and put the table to the owner. Every option came
  back inside the band on the first complete draft.
- **Defaults the session took, each one row to change:** the Archer's Extra Shots seat went to the
  Marksmanship progression, as on the Undead Archer; every progression is two levels over Gold, as
  on the Musketeer; the Cavalier's armour option took the heavy-armour pattern, Razor Plate with
  DEF +2 and MV −4; the Charlatan's Thaumaturgy IV was drafted on the session's recommendation that
  a Thaumaturgy progression is offered to casters holding it, and he ruled for it that evening
  ("The generator", below). Still open with him, his
  own options untouched meanwhile: Rally on the Man-at-Arms and the Zweihander, both holding
  Leadership on their medals (the session would rule "holds Leadership" as leading others).

## The generator (from 2026-12-15)

The owner: "We need to design a process for automatically filling out all units' heroic abilities."
Until it exists the race passes go on by hand, as the Goblins and the Undead did. His rulings for it
so far:

- **The Marksmanship progression is one of the options** of every type that holds Marksmanship
  (81 of the 179 types, all of them below the cap of 8 at Gold).
- **Martial, rogue, magic** is the trichotomy the three options of most types follow; the sorting
  of the abilities is the one under "Rulings of 2026-12-13".
- **No Dispel Magic or Leadership progressions** for now ("We don't need more dispel magic or
  leadership progressions atm").
- **Family templates are fine**: the types of one family may take fixed patterns.
- **A Thaumaturgy progression is an option for spellcasters and for units with debuffs or touch
  attacks** (owner 2026-12-17, asked whether it may be offered to casters that hold it: "Yes,
  Thaumaturgy is fine on both spellcasters and those with debuffs/touch attacks (ie lightning
  strike and charm)"). The holders on base and medals are his ruling of 2026-11-02
  (`build_thaumaturgy_holders.py`). The session's reading of "debuffs and touch attacks", for the
  generator and for him to correct on the review sheets: a kit that holds an ability whose effect
  roll Thaumaturgy itself raises (`build_thaumaturgy.py`'s windows) — a strike that carries an
  effect (Lightning Strike and the other elemental and status strikes, Entangle Strike, Eldritch
  Strike), a touch ability (Charm, Seduce, Dominate, Web, Turn Undead), a gaze, an aura or a shriek
  (Stone Gaze, Doom Gaze, Dread Aura, Horror Shriek, the three auras), or a bolt, breath or dart of
  a kind that carries a status (the five Breaths, Frost, Lightning, Holy and Black Bolts, Poison
  Darts, Call Flames; Magic Bolts carry none and do not count). By that reading 96 of the 179 types
  qualify today: the 38 casters and 58 more with an effect attack.
- **A Vision progression is an option for scouts** (owner 2026-12-17, "Yes to all three"): a type
  whose role is scout. 13 types hold Vision and scout: the Human Lancer (IV at Gold), the Azrac
  Rider, both Wolf Riders, the Frostling Sherpa, the Elf Ranger, the Halfling Eagle Rider (VII), the
  Highman Avenger, the Dark Elf Mounted Sergeant, the Kobold, the Goblin Wyvern Rider, the Great
  Eagle (VII) and the Wolf. The cap is IX. His own Lancer option, Vision IV to VIII, is the pattern.
- **A Turn Undead progression is an option for holy units that still rise on it** (the same word):
  a type holding Turn Undead below IV at Gold. Four do: the Azrac Yakamajal (II), the Frost Queen
  (III), the Highman Paladin (III) and the Dark Elf Storm Priest (III). Six already stand at IV and
  have nothing to gain: the Human Priest, the Elf, Halfling and Dwarf Clerics, the Highman Chanter
  and the Valkyrie.
- **No Mirror Image progression** (the same word): no option takes Mirror Image further up a
  ladder. No type holds it on its base or medals. Mirror Image granted whole in an option, as the
  Azrac Rider's Mirror Image 3 (the owner's own), is an ordinary option and stays.

**The unit descriptions** are the generator's hand-written input, `build_scripts/heroic_units.py`
(written by the session on the owner's word, "I think you can write [them] yourself now", from each
type's kit and description text, for him to correct line by line; it patches nothing):

- a *family*, which decides the exclusions: folk, fey, beast, undead, spirit, machine, ship;
- up to two *roles*, the first being the trade, which decide the column patterns: line, shock,
  cavalry, shooter, scout, caster, leader, trickster, brute, predator, siege, transport, support;
- *theme* words from a closed list (weapons, elements, terrain, callings, creatures), naming what
  the kit already does; the generator is to offer an ability that shares a word with the type
  before any other, so a theme extends what the unit does and is never a name;
- the review sheets and their order (16; Goblins, the dead and the Humans first because they are
  done), a type with a race of its own sitting on the sheet of the country or the kind it belongs
  to. The owner may move any of them.

`python build_scripts/heroic_units.py --check` holds the table to the live `Unitres.pfs`: every type
present under the name the file gives it, the vocabularies closed, machine and ship agreeing with
the file's unit-type tag, every type on exactly one sheet, and a caster holding Spell Casting and a
shooter a ranged attack. Nothing in the mod depends on the table yet.

Ruled since (see "Ruling of 2026-12-17"): **the band**, 3.0 to 5.5 with a signature two-ability
option at 6.0, a stat delta off before an ability; **Channeling** beside the Spell Casting
progression; and the progressions: **Thaumaturgy** for spellcasters and units with debuffs or touch
attacks, **Vision** for scouts, **Turn Undead** for holy units still rising on it, **Mirror Image**
none. The Humans are done by that band.

Still open with the owner: what a type with little to give gets; Rally on a unit that is no leader
by role; the session's readings above (which attacks count for Thaumaturgy, which types are
scouts), for him to correct on the review sheets.
