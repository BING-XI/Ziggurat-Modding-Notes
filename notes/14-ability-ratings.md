# Ability reference and power ratings

What every ability a unit can hold does in the live game, and what it is worth. Written
2026-12-12 as the reference for rebalancing the heroic options: `13-heroic-options-standard.md`
is the design standard, this file is the weighing scales.

**The ratings are a first proposal.** They follow the owner's three rulings of 2026-12-12 —
experience already gives a unit plenty of hit points, so HP gains count for little; a concealment
barely counts; Defence matters far more than Resistance — and they are his to correct. On 2026-12-13
he had Round Attack down-rated and Lifestealing up-rated; each moved one point, a step the session
chose until he says otherwise.

## The scale

0 to 5, half points allowed. **1 is the worth of +1 ATK or +1 DEF**: one point of difference in
the to-hit roll, which is 5 percentage points (`01-combat-maths.md` §1). So +10% damage dealt, or
−10% taken, in the middle of the band is worth 1.

| rating | means |
|---|---|
| 0 | no measurable value in play |
| 1 | small: a movement saving on one terrain, a point of sight |
| 2 | modest: helps in some battles |
| 3 | solid: a third more output, or a status on every strike |
| 4 | strong: changes how the unit is used |
| 5 | top: an immunity, a kill, actions lost for a battle |

A rating is for a typical unit in a typical battle. Where the worth depends on the unit, the entry
says so. A levelled ability is rated per level gained. A negative rating is a liability.

**Sources.** The live `Ability.pfs` cards; these notes for everything the mod changed; the live
`AoWEPACK.dpl` for Bard's Skills, the damage type of an elemental strike and every attack figure
(`re_tools/ranged_stats.py`). A count of types is over base and medals in the live `Unitres.pfs`
(and, from 2026-10-20 until the owner ruled it out on 2026-12-15, the Always set). The hero level-up prices in `Ability.pfs` are no guide: the notes call several of
the new abilities' prices placeholders.

## Stat points

Rating per +1, on a heroic unit. A malus is the same figure negative.

| stat | a point | why |
|---|---|---|
| Attack | 1 | +5% to hit on every strike. More than 8 over the target's DEF adds nothing to the chance (90% cap); it only raises the minimum damage of a landed blow |
| Defense | 1 | −5% on every physical strike against the unit (owner 2026-12-12: far more important than RES) |
| Damage | 1 | The damage roll runs from 1 to DAM, so a point adds 1 in (DAM + 1): 1.5 on a weak attack (DAM 5), 0.75 on a strong one (DAM 13) |
| Resistance | 0.5 | −5% on effect rolls only: status on strikes, touches, spells. 0 on a unit that already has RES 18, where every 10-ATK effect is at the 10% floor |
| Hits | 0.125 | Experience adds +10 to +20 HP by Heroic (+15 to +25 until 2026-12-17, when the owner slowed it), so an option's +4 is 5–13% of the unit's HP then (owner 2026-12-12) |
| Moves | 0.125 | Experience adds +5 to +10 by Heroic (+7 to +12 until 2026-12-17), so +4 is about a tenth of a heroic unit's move |

In the deltas the drafts use: DEF +2 = 2, RES +2 = 1, DAM +1 = 1, HP +4 = 0.5, MV +4 = 0.5,
MV −4 = −0.5, DEF −1 with MV −2 = −1.25.

## Wayfaring

| id | ability | what it does | rating |
|---|---|---|---|
| `00` | Walking | The movement every land unit has | — |
| `01` | Flying | Crosses terrain and walls; ground melee cannot reach it. 4 MP a hex, 6 on mountains, 5 underground; can fly one map level up or down for all its moves | 5 |
| `3B` | Floating | Moves on Flying's table: water, obstacles, Chasm and Sky. Cannot scale walls | 4 |
| `36` | Invisibility | Attackers without True Seeing lose 2 ATK in melee and 5 at range. On the map the stack is hidden only if every unit in it is concealed | 4 |
| `42` | Wall Passage | Walks through solid walls | 2 |
| `1A` | Mantle of Gloom | Darkens the land within 6 hexes: enemies see through it at half range, and the unit's wake is forgotten | 2 |
| `02` | Swimming | Water at 3 MP | 1.5 |
| `05` | Mountaineering | Mountains at 6 MP | 1.5 |
| `24` | Wall Climbing | Scales defensive walls | 1.5 |
| `27` | Night Vision | Sees in dark places: no −4 ATK on its ranged attacks underground, and a flyer with it loses no morale underground | 1.5; 2.5 for a ranged unit fought underground |
| `29` | True Seeing | Sees invisible and concealed units in sight, and its own attacks lose nothing against Invisibility (33 types hold it) | 1.5; a magical ability, not mundane sight (owner 2026-12-13) |
| `03` | Forestry | Forest 6 → 4 MP | 1 |
| `04` | Cave Crawling | Caves 4 → 3 MP, rubble 6 → 4 | 1 |
| `2A` | Tunneling | Burrows through subterranean earth at 8 MP | 1 |
| `2B` | Ignition | Sets fire to the ground beneath it as it moves in battle; burns wooden walls it can climb | 1 |
| `7D` | Construct/Builder | Repairs razed sites; builds Shipyards, Roads and Towers | 1 |
| `40` | Vision | +1 sight a level (sight is 3 + level), to IX | 0.5 a level |
| `C0` | Wheeled | Roads cost 2 MP instead of 3 | 0.5 |
| `91` | Concealment, `8A`–`90` the seven terrain concealments | Unseen on vegetated terrain, or on its own terrain. True Seeing sees it, and so does a unit standing next to it | 0.5 |
| `44` `45` `6D` `9F` | Paths of Decay, Life, Frost, Sand | Leaves wasteland, grassland, snow (water freezes, which makes a crossing) or desert behind it | 0.5 |
| `17` `32` `3F` | Sailing, Transport, Dragon | A ship's movement; carry capacity, and a carrier that flies or floats takes its whole stack through Holy Ground, Unholy Ground and Poison Plants unharmed; the marker that makes a unit a monster for Monster Slaying | — |

## Resistances

| id | ability | what it does | rating |
|---|---|---|---|
| `0D` | Physical Immunity | No damage and no effect from physical attacks | 5 |
| `4D` | Physical Protection | Half damage from physical attacks | 5 |
| `BA` | Liquid Body | Swimming, Physical Protection, and it cannot burn | 5 |
| `06` | Magic Immunity | No damage and no effect from magic attacks: Magic Strike, magic bolts, magic spells | 4 |
| `B1` | Reforming Flesh | +4 HP a combat round; heals fully after a battle, after map damage and at the start of each turn. Nothing while Cursed | 4 |
| `52` | Living Flame | Fire heals it instead of harming it | 3.5 |
| `C6` | Mirror Image | One image a level. Every strike or shot aimed at it misses and spends an image; spells, touches and Burning pass | 3.5 at III |
| `07` `08` | Fire and Cold Immunity | No damage and no effect from that element | 2.5 |
| `43` | Fearless | Cannot be panicked. 32 types carry Cause Fear; a panicked unit is at −4 ATK and −6 RES and cannot start a melee until it recovers | 2.5 |
| `31` | Regeneration | Heals fully overnight | 2.5 |
| `0B` `0A` `09` `0C` | Death, Poison, Lightning, Holy Immunity | The same for that element | 2 |
| `4B` | Magic Protection | Half damage from magic attacks | 2 |
| `C9` | Lucky | Once a battle, damage that would kill it leaves it at 1 HP | 2 |
| `C7` | Mental Discipline | Cannot be charmed, seduced, dominated, possessed or turned (13 types carry one of these) | 1.5; 4 for an undead unit, which Turn Undead then cannot harm or seize |
| `46`–`4C` | the six Protections | Half damage from that element, and +4 RES against its effects | 1.5 |
| `B0` | Shield | +5 DEF against missiles from the front and front-left | 1.5 |
| `B3`–`B9` | the seven Weaknesses | ×1.5 damage from that element, and −4 RES against its effects | −1.5 |

An elemental strike is physical damage as well as its element (live `TStrikeAbility.GetDamageTypes`
ORs the element in), so by the roll's rule an immunity to the element stops the strike's status,
not its damage.

## Melee

A strike enhancement rolls on each landed melee strike: the six elemental strikes (`0E`–`13`) and
Eldritch Strike at 10 against the target's RES, which is 50% at RES 10, 70% at 6 and 30% at 14;
Entangle Strike at 14. The elemental strikes also make the strike deal their element's damage.
A unit immune to the element takes no status.

| id | ability | what it does | rating |
|---|---|---|---|
| `15` | Strike | The melee attack every melee unit has; the enhancements and Round Attack do nothing without it | — |
| `73` | Extra Strike | A third strike when it attacks in melee, with no extra retaliation | 4 |
| `C8` | Rime Aura | At the start of each of its turns, every enemy within 2 hexes rolls as against a Cold Strike hit and may freeze | 4 |
| `CF` | Dread Aura | At the start of each of its turns, every enemy within 3 hexes may panic for the battle: 8 vs RES adjacent, 6 at 2 hexes, 4 at 3. Fearless units are immune | 4 |
| `0F` | Cold Strike | May freeze: the target cannot act for three turns and gains 3 DEF | 4 |
| `6F` | Charge | +8 DAM on its first strike when it attacks | 3.5 |
| `76` | Lifestealing | Heals 4 HP for each landed strike; nothing on a machine | 3.5 (owner 2026-12-13: up from 2.5) |
| `77` | Entangle Strike | May entangle (14 vs RES): the target cannot act and loses 4 DEF | 3 (Life-themed: owner 2026-12-13) |
| `10` | Lightning Strike | May stun: the target cannot act and loses 4 DEF | 3 |
| `12` | Death Strike | May curse: the target loses 4 DEF and 4 RES, and nothing heals it | 3 |
| `33` | Cause Fear | May panic the target (10 vs RES). 66 types are Fearless | 3 |
| `72` | Round Attack | Strikes every unit around it, friend or foe, without retaliation. Needs Strike | 3 (owner 2026-12-13: down from 4) |
| `74` | First Strike | Strikes first when defending; cancels the attacker's Charge | 2.5 |
| `71` | Parry | −8 ATK on the enemy's first strike against it | 2.5 |
| `70` | Monster Slaying | Against monsters (39 types): +5 DAM on its strikes and +5 DEF against theirs; +2 and +2 at range | 2.5 |
| `92` `93` | Holy and Unholy Champion | Against evil and good units: +5 ATK and +5 DAM in melee, +2 and +2 at range | 2.5 |
| `0E` | Fire Strike | May set Burning: 20 ATK against Resistance, 4 DAM, for two rounds | 2.5 |
| `13` | Holy Strike | May inflict vertigo: the target loses 3 ATK and 3 DEF for the rest of the day | 2.5 |
| `BD` | Razor Plate | A melee attacker that lands a hit takes 1–5 physical damage | 2.5 |
| `C5` | Searing Aura | As Rime Aura, with fire | 2.5 |
| `69` | Eldritch Strike | May add a level of Void Sickness: −3 max HP and −3 MV for three turns, to ten levels. Magic Immunity stops it | 2 |
| `CA` | Smoky Haze | As Rime Aura, with poison | 2 |
| `11` | Poison Strike | May poison: the target loses 3 ATK and 3 DAM. 67 types are immune to poison | 2 |
| `38` | Assassin | Against heroes: +5 ATK and +5 DAM in melee, +2 and +2 at range | 2 |
| `14` | Magic Strike | The strike also deals magic damage | 1.5 |
| `75` | Wall Crushing | Damages walls, for its own DAM | 1.5 |

## Ranged

ATK / DAM, shots an attack, range in hexes, from the live DLL. Every ranged attack loses 4 ATK
underground without Night Vision.

| id | ability | what it does | rating |
|---|---|---|---|
| `56`–`5A` | the five Breaths | 14/11 in a cone, range 4, each of its own damage type | 4 |
| `2C` | Fire Cannon | 8/25, 1 shot, range 12 | 4 |
| `2D` | Fire Musket | 10/9, 2 shots, range 12 | 4 |
| `BE` | Shoot Bane Javelin | 14/11, 1 shot, range 12, physical and death | 4 |
| `D0` | Horror Shriek | No damage. Each unit in a cone, range 4, may panic for the battle: 15 vs RES. Fearless units, machines, structures and its own holders are immune | 4 (provisional: the rebalance has not ruled on it) |
| `39` | Shoot Bolt | 14/7, 1 shot, range 12 | 3.5 |
| `16` | Archery | 6/5, 2 shots, range 8 | 3.5 |
| `18` | Hurl Boulder | 8/13, 1 shot, range 12; damages walls | 3.5 |
| `79` | Magic Bolts | 14/7, 1 shot, range 8 | 3.5 |
| `BF` | Hurl Flaming Skull | 8/11, 1 shot, range 12: physical, fire and death; breaks walls | 3.5 |
| `C1` | Extra Shots | Each shot has a 25% chance to grant another, extras included, so a third more shots. Not on breaths, Flame Throwing or Call Flames | 3.5 |
| `78` `7A` `7B` `7C` | Black, Frost, Lightning, Holy Bolts | 12/7, 1 shot, range 8, each of its own damage type | 3 |
| `21` | Thunderstrike | 13/10, range 12, lightning. It lands on its aim 10%, one hex off 7% and two off 4%, with half damage to every unit around where it lands | 3 |
| `37` | Doom Gaze | 6/9, 3 shots, range 12 | 3 |
| `1F` | Call Flames | 10/5, 2 shots, range 4, fire | 3 |
| `3E` | Poison Spit | 12/7, 1 shot, range 4, poison | 3 |
| `1E` | Flame Throwing | 14/4 in a cone, range 4: lightning, poison and death damage | 3 |
| `19` | Hurl Stones | 4/3, 4 shots, range 8 | 2.5 |
| `3D` | Poison Darts | 6/3, 3 shots, range 8, poison | 2.5 |
| `3A` | Throw Javelin | 8/9, 1 shot, range 4 | 2.5 |
| `C4` | Skirmisher | An attack costs 12 moves instead of the turn, once a round. Manual combat only | 2.5; only on a unit with a ranged attack (owner 2026-12-13) |
| `20` | Marksmanship | +1 ATK a level and +1 DAM every two levels, on the unit's ranged attacks, breaths and bolts included: the breath and bolt classes use the ranged attack's own two getters (read in the live DLL, 2026-12-17); to VIII | 2.5 a level on a weak attack (Archery, Hurl Stones, Poison Darts); 2 on the bolts and the rest |
| `41` | Self Destruct | 16/12 to every unit nearby, fire and wall damage; the unit dies | — |

Marksmanship is worth what the attack lacks: a level adds most on a weak attack, and an option
gains only the levels above those the unit already holds on its medals. A level
fixed at VIII is worth 4 on a unit that holds VI and 10 on one that holds IV, so the level has to
follow the unit. A first ranged attack granted together with Marksmanship is one bundle: it is
worth the attack at the figures it arrives with, not the levels.

## Magic

| id | ability | what it does | rating |
|---|---|---|---|
| `CB` | Stone Gaze | At the start of an enemy's turn, an enemy within 6 hexes that faces it has a 50% chance to roll against 8, and on a failure is stone for the battle. Magic Immunity, machines and other Stone Gaze units are immune | 5 |
| `23` | Invoke Death | Touch, 18 vs RES: the target dies | 4.5 |
| `1C` | Dominate | Touch, RES vs RES: the target follows it, beasts and undead included | 3.5 |
| `2E` | Leadership | +1 ATK and +1 DEF to every other unit in the party, a level; IV also makes the party Fearless. The holder gains nothing from its own | 3 a level |
| `28` `1B` | Entangle, Web | Touch, 14 vs RES: the target cannot act and loses 4 DEF | 3; Entangle is Life-themed (owner 2026-12-13) |
| `6A` | Possess | Touch, 14 vs RES: it takes over the target's body and is spent | 3 |
| `34` | Spell Casting | 10/20/30/40/50 casting points at I–V, and the unit's spells of that tier | 2.5 a level |
| `CE` | Channeling | +10 casting points a level, I–IV, on a unit with Spell Casting | 1 a level; 0 without Spell Casting |
| `25` | Bard's Skills | +30 morale to every other unit in the stack; it stacks. One morale band is worth 2 ATK and 2 RES | 2 |
| `2F` | Healing | Restores up to 10 HP, once a day; in battle also heals an allied player's units | 2 |
| `1D` `94` | Seduce, Charm | Touch, 10 vs RES: the target follows it. Charm takes humanoids only | 2 |
| `26` | Turn Undead | Against undead, RES against RES; the damage is level × (its RES − the target's RES), at least 2 a level. An evil caster seizes the undead instead | 2 a level |
| `C2` | Rally | Once a battle and per unit (since 2026-12-13), when clicked, for the unit's action: every ally within 6 hexes, the user included, has a 50% chance to lose Panicked and gains +30 morale for the rest of the battle | 1 (owner 2026-12-13) |
| `AB` | Drillmaster | +1 XP a turn to every other unit in its stack, heroes and other Drillmasters excepted; it stacks | 1.5 |
| `AA` | Magebane | +2 ATK and +2 DAM for every enchantment on its target; +5 and +5 against summoned units | 1.5 |
| `AC`–`AF` | Evoker, Conjurer, Enchanter, Ritualist | One spell family costs 40% less. A caster only benefits | 1.5 each |
| `3C` | Dispel Magic | Removes enchantments; wrests a bound unit from its master | 1.5 |
| `CD` | Thaumaturgy | +1 attack on every special effect it inflicts, a level: strikes, shots, spells, abilities | 1 a level; 0.5 on a unit with a single effect |

## Rules for an option

From `13-heroic-options-standard.md` and the owner's rulings, with the ratings behind them:

- **The band** (owner 2026-12-17, "Sure, go ahead"): an option sits at 3.0 to 5.5 by these ratings,
  and a type's three within about 2.5 of each other. A stat delta comes off before an ability does,
  and a two-ability option that is the type's signature may stand at 6.0. The Spell Casting
  progression alone is 2.5, under the band; Channeling 1 beside it is the owner's ("we can totally
  add channeling"). The Humans were set to the band that day.
- A Thaumaturgy progression is an option for spellcasters and for units with debuffs or touch
  attacks (owner 2026-12-17: "ie lightning strike and charm"). Which abilities count is the
  session's reading, in `13-heroic-options-standard.md`, "The generator".
- A Vision progression is an option for scouts (owner 2026-12-17): a level is 0.5, so IV to VIII
  is 2.0, the Human Lancer's own option, seasoned to the band. A Turn Undead progression is an
  option for a holy unit still rising on it, below IV at Gold (the same word; four types). No
  Mirror Image progression (the same word).
- Never in an option: Shield (baseline only), First Strike (baseline only, by the unit's weapon:
  owner 2026-12-13), Physical Immunity, the elemental Protections (give the Immunity), Dispel Magic
  and Leadership (`build_heroic_options.py` cannot write their records).
- An option is its abilities and deltas; no name carries its theme (owner 2026-12-13). For most
  units the three options are martial, rogue, magic — the owner's proposal; the sort is in
  `13-heroic-options-standard.md`, "Rulings of 2026-12-13".
- Magic Immunity inside a mage-hunter package only. Physical Protection for a supernatural
  creature only. No Lucky for the undead.
- Concealment never carries an option: at 0.5 it is flavour (owner 2026-12-12: it need not count
  as powerful). It may ride in one: the owner added Concealment to the Goblin Spearman's and
  Darter's options himself (2026-12-13).
- No HP delta unless `13-heroic-options-standard.md` names it for that option: experience gave
  +15 to +25 HP by Heroic when he ruled, and gives +10 to +20 since 2026-12-17, so +4 is half a
  point (owner 2026-12-12; the Goblins were set so at his word 2026-12-13).
- Defence first: +1 DEF is worth +2 RES here and more in play (owner 2026-12-12). RES +1 or +2 as
  seasoning is still the owner's habit (Goblin Spearman 3 and Darter 2, his own edits of
  2026-12-13), so it is worth little, not banned — and nothing at all on a unit at RES 18 or more.
- Rally is for a unit that leads others. The owner rejected it on the Goblin Spearman
  (2026-12-12, "something like assassin instead"); on his word the Shaman, the tribe's
  leader-figure, kept it (2026-12-13).
- Skirmisher only on a unit that has a ranged attack, its own or the option's (owner 2026-12-13,
  on a proposed Skirmisher option for the Undead Swordsman, which has none).
- Entangle and Entangle Strike are Life-themed: for the living, never the undead (owner
  2026-12-13).
- True Seeing is a magical ability, not mundane sight: it goes in no option beside Night Vision,
  Vision or the terrain abilities (owner 2026-12-13).
- A Marksmanship option is set by what the unit already holds on its medals, since
  only the levels gained are rated: VIII was worth 4 on the owner's Musketeer, which holds VI, and
  10 on a unit holding IV. His Musketeer takes two levels; a first ranged attack arrives with the
  levels it needs and is rated as one bundle. (Until 2026-12-15 the Always set, one level past Gold,
  was counted with the medals; the owner ruled it out that day, and the 41 Marksmanship options
  costed against it went down one level with the data, worth the same — `13-heroic-options-standard.md`.)
- An ability must fit the unit's weapon, and one that adds nothing to the option's direction comes
  off.
- A levelled ability in an option must stand above the level the unit reaches on its medals
  (Gold); its rating is for the levels gained.
- The strike enhancements need Strike in the unit's kit to do anything; Round Attack without
  Strike breaks the unit in game.

## Unproven in game

Per the notes: the Invisibility penalties, Extra Shots firing in manual combat, Rally's AI
valuations, the heroic option grant itself. The ratings take them as designed. Horror Shriek has
been launch-proved only; its 4 is the five Breaths', pending the rebalance.

Since 2026-12-17: a heroic option holding Channeling (the Human Priest's and Charlatan's option 1,
the first in the mod). Its record's tag is 256, the first above a byte in a unit owner. Read in the
engine's code that day: the property table's loader takes a wide entry's tag as 32 bits
(`Enginep.dpl` 0x5550FCCE), a level is looked up by a 32-bit key (`AoWEPACK.dpl` 0x557651D8,
0x5574F1C4), and the file holds it as a wide entry, so the grant should find the level; it has not
been seen in play. The same day one of eleven test launches with the rebalanced Humans did not reach
the main window and the other ten did; the cause is not known (`build_heroic_rebalance.py`).
