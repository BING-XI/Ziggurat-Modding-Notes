# Abilities added from scratch

This file covers abilities that did not exist before this project minted them — **Path of Sand**,
**Assassin** (plus the ranged-slayer extension it justified), **Drillmaster**, **Magebane**, the four
**Caster Cost abilities** (Evoker / Conjurer / Enchanter / Ritualist), and **Copper Medal**'s fourth
ability-owner slot — plus the general *mechanics* of adding an ability at all: the id budget, the
registration recipe, the tactical-AI/UI ceilings, and the two places a level-up cost can live.

**Not here:** changes to pre-existing abilities (Slayer/Champion re-grades, the Invisibility penalty,
Turn Undead, morale, etc.) are `02-abilities-modded.md`. Spell registration, the spell-id budget and
the `SpellTypes[0..130]` ceiling are `05-spells-added.md` — the ability and spell id-ceiling stories
share one investigation (the 2026-09-01 crash) but are otherwise independent mechanisms, and the ~4
spell rows of the ceiling census live there, not here. Shield's combat maths (the protected arc, the
auto-resolve roll, the ranged-penalty magnitude) is `01-combat-maths.md`; this file records only the
one fact about Shield that matters here — its ability id and the cave it shares with Magebane. The
canonical cross-project cave-ownership map is `12-re-toolchain.md`.

## Status table

| feature | status | owning script | binary |
|---|---|---|---|
| Path of Sand — new terrain-drying passive (`0x9F`) | ✅ CONFIRMED WORKING (2026-07-08) | `build_path_sand.py` | AoWEPACK.dpl |
| Assassin / Hero Slaying, melee (`0x38`) | ✅ CONFIRMED WORKING (2026-07-08) | `build_assassin.py` | AoWEPACK.dpl |
| **Wall-target AV fix — shared `TCombatUnit` guard for Assassin + Magebane** | 🔨 APPLIED, UNTESTED (2026-09-11) | `combatunitguard.py` + `build_assassin.py` + `build_magebane.py` | AoWEPACK.dpl |
| Ranged slayer support — Assassin, Monster Slaying, Holy/Unholy Champion | ✅ CONFIRMED WORKING (2026-07-08) | `build_ranged_slayers.py` | AoWEPACK.dpl |
| Drillmaster — per-stack XP aura (`0xAB`) | ✅ CONFIRMED WORKING (2026-08-08, v4) | `build_drillmaster.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Magebane — enchantment-scaling ATK/DMG (`0xAA`) | 🔨 APPLIED, UNTESTED (2026-08-29 re-tune) | `build_magebane.py` | AoWEPACK.dpl |
| Magebane description text (record 180) | 🔨 APPLIED, UNTESTED (2026-08-29) | `build_magebane_desc.py` | `Release/Ability.pfs` |
| Evoker / Conjurer / Enchanter / Ritualist — casting-cost discount (`0xAC`–`0xAF`) | ✅ CONFIRMED WORKING (2026-08-27, at 50%) | `build_caster_cost.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Caster Cost discount 50% → 40% (`DISCOUNT_MUL = 0x999A`, ×0.6 truncating) | 🔨 APPLIED, UNTESTED (2026-09-25) | `build_caster_cost.py` | AoWEPACK.dpl |
| Manual: "Caster" row on every spell card (from tag `0x12`), ability texts at 40% | 🔨 BUILT, NOT PUBLISHED (2026-09-25) | `build_ziggurat_manual.py` | manual |
| Caster Cost — family as data (`Spells.pfs` tag `0x12` → `[spell+0x23]`), data classifier | 🔨 APPLIED, UNTESTED (2026-09-25) | `build_spell_family.py` + `build_caster_cost.py` | AoWEPACK.dpl + `Release/Spells.pfs` |
| Caster wallet — instant gate and every hero charge use `CastingMana` | 🔨 APPLIED, UNTESTED (2026-09-25) | `build_caster_wallet.py` | AoWEPACK.dpl |
| Seven Weakness abilities — Fire/Cold/Lightning/Magic/Poison/Death/Holy (`0xB3`–`0xB9`) | 🔨 APPLIED, UNTESTED (2026-09-25) | `build_weakness.py` + `build_weakness_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Liquid Body — Swimming + Physical Protection + no Burning (`0xBA`) | 🔨 APPLIED, UNTESTED (2026-09-25) | `build_liquidbody.py` + `build_liquidbody_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Bound (`0xBB`) and Commanding (`0xBC`) — the command-ability bond and its RES cost; design and checklist in `02-abilities-modded.md` "Command abilities — bound thralls" | 🔨 APPLIED, UNTESTED (2026-09-25) | `build_command_bond.py` + `build_command_bond_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Razor Plate — melee strikes that land cut the striker for d5 (`0xBD`) | applied 2026-10-09, v2 2026-10-10 | `build_razorplate.py` + `build_razorplate_pfs.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` |
| Shoot Bane Javelin — Shoot Bolt with physical and death damage (`0xBE`) | applied 2026-10-19 | `build_banejavelin.py` + `build_banejavelin_pfs.py` + `build_shredderbolt_banejavelin.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` + `Release/Unitres.pfs` |
| Hurl Flaming Skull — Hurl Boulder with physical, fire, death and wall damage (`0xBF`) | applied 2026-10-19 | `build_flamingskull.py` + `build_flamingskull_pfs.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` |
| Wheeled — a road hex costs 2, not 3 (`0xC0`) | applied 2026-10-19 | `build_wheeled.py` + `build_wheeled_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Extra Shots — each missile shot 25 % for another, chaining (`0xC1`) | applied 2026-10-21 | `build_extrashots.py` + `build_extrashots_pfs.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` |
| Rally — no-target battle ability: cures panic 50 %, +30 morale, radius 6 (`0xC2`, status `0xC3`); v2 once per battle and per unit | applied 2026-10-21; v2 once per battle applied 2026-12-13 | `build_rally.py` + `build_rally_pfs.py` | AoWEPACK.dpl + AoWTCPCK.dpl + AoWz.exe + `Release/Ability.pfs` |
| Skirmisher — an attack costs 12 moves, once per round (`0xC4`) | applied 2026-10-21 | `build_skirmisher.py` + `build_skirmisher_pfs.py` (+ `build_combatunit_slot.py`) | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` |
| Searing Aura — enemies within 2 hexes roll to catch fire each turn (`0xC5`) | applied 2026-10-21 | `build_searingaura.py` + `build_searingaura_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Mirror Image — multi-level I–XX; each image makes one strike or shot miss (`0xC6`) | applied 2026-10-21 | `build_mirrorimage.py` + `build_mirrorimage_pfs.py` (+ `build_combatunit_slot.py`) | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` |
| Mental Discipline — immune to the command trio, Possess and Turn Undead (`0xC7`) | applied 2026-10-22 | `build_mentaldiscipline.py` + `build_mentaldiscipline_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Rime Aura — enemies within 2 hexes roll to be frozen each turn (`0xC8`) | applied 2026-10-22 | `build_rimeaura.py` + `build_rimeaura_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Smoky Haze — enemies within 2 hexes roll to be poisoned each turn (`0xCA`) | applied 2026-10-22 | `build_smokyhaze.py` + `build_smokyhaze_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Stone Gaze — a facing enemy within 6 hexes may be petrified at its turn start (`0xCB`, status Petrified `0xCC`) | applied 2026-10-22 | `build_stonegaze.py` + `build_stonegaze_pfs.py` + `build_stonegaze_holders.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` + `Release/Unitres.pfs` |
| Lucky — once per battle lethal damage leaves it at 1 HP (`0xC9`) | applied 2026-10-22 | `build_lucky.py` + `build_lucky_pfs.py` (+ `build_combatunit_slot.py`) | AoWEPACK.dpl + `Release/Ability.pfs` |
| Thaumaturgy — multi-level I–VIII; +1 attack per level on every effect it inflicts (`0xCD`) | applied 2026-11-01 | `build_thaumaturgy.py` + `build_thaumaturgy_pfs.py` + `build_thaumaturgy_holders.py` (+ `thaum_chain.py`) | AoWEPACK.dpl + `Release/Ability.pfs` + `Release/Unitres.pfs` |
| Channeling — multi-level I–IV; +10 casting points per level on a unit with Spell Casting (`0xCE`) | applied 2026-12-13 | `build_channeling.py` + `build_channeling_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` + AoWz.exe (offers, column) |
| Dread Aura — enemies within 3 hexes may panic at its turn start, attack 8/6/4 by distance (`0xCF`) | applied 2026-12-13 | `build_dreadaura.py` + `build_dreadaura_pfs.py` + `build_dreadaura_holders.py` | AoWEPACK.dpl + `Release/Ability.pfs` + `Release/Unitres.pfs` + AoWz.exe (column) |
| Horror Shriek — a breath that deals no damage; each unit in the cone may panic, 15 vs RES (`0xD0`) | applied 2026-12-13; own art 2026-12-16 | `build_horrorshriek.py` + `build_horrorshriek_pfs.py` + `build_horrorshriek_fx.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` + `Images/TCombat/Objects/Shriek.ILB` + AoWz.exe + AoWzEd.exe (offers, column) |
| Void Sickness — −3 maximum HP and −3 maximum MV per level (floors 1 and 5), each level 3 turns, at most 10; from Warp Party, Town Gate, Eldritch Strike (`0x66`–`0x68`, one per turn left) | applied 2026-11-02 | `build_voidsickness.py` + `build_voidsickness_pfs.py` (+ `build_pfs_typos.py` rows for the two spell cards) | AoWEPACK.dpl + `Release/Ability.pfs` + `Release/Spells.pfs` |
| Eldritch Strike — a melee strike that lands adds a Void Sickness level unless resisted against attack 10 (`0x69`) | applied 2026-11-02 | `build_eldritch.py` + `build_eldritch_pfs.py` + `build_eldritch_holders.py` + `build_zigail_eldritch.py` (+ `build_heroic_options.py` for the Valkyrie) | AoWEPACK.dpl + `Release/Ability.pfs` + `Release/Unitres.pfs` + `User/Zig.ail` + AoWz.exe (offers, column) |
| Mentor — held at 200 XP; a world-map click gives a party member 30 XP for 40 XP and all movement, and spends it (`0x86`) | applied 2026-11-05 | `build_mentor.py` + `build_mentor_pfs.py` | AoWEPACK.dpl + `Release/Ability.pfs` |
| Thunderstrike — 13/10 lightning at 12 hexes, no flight; lands within 2 of its aim (10/7/4 % per hex), half damage around where it lands (`0x21`) | applied 2026-11-20 | `build_thunderstrike.py` + `build_thunderstrike_tc.py` + `build_thunderstrike_pfs.py` + `build_thunderstrike_units.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` + `Release/Unitres.pfs` |
| Liberated — a thrall freed by its master's death carries a broken-chain status for the rest of the battle (`0x6E`) | applied 2026-11-27 | `build_liberated.py` + `build_liberated_pfs.py` + `build_liberated_art.py`; granted by `build_combatlog_breakfree.py`; overlay entry in `build_ankh_battlefield.py` | AoWEPACK.dpl + AoWTCPCK.dpl + `Release/Ability.pfs` + `Images/Combat.ILB` + `Images/_Combat.ILB` |
| Ritualist speeds altars — each day an altar recharges, 50 % to advance 2 days instead of 1 while its owner's army on it holds a Ritualist (`0xAF`) | applied 2026-11-21 | `build_ritualist_altars.py` (+ `build_pfs_typos.py` card) | AoWEPACK.dpl + `Release/Ability.pfs` |
| Copper Medal — rank ladder, stat bonus, icon | ✅ CONFIRMED WORKING (2026-07-30) | `build_copper_medal.py` | AoWEPACK.dpl + `Images/*Combat.ILB` |
| Copper Medal — 4th ability-owner slot (copper bonus abilities) | 🔨 APPLIED, UNTESTED (2026-07-30) | `build_copper_medal.py` (`COPPER_GRANTS_ABILITIES=True`) | AoWEPACK.dpl + `AoWDevEd.exe` |
| Heroic medal — tier×30, bluish-violet icon (id 9), ATK +4 DEF +2 DAM +3 RES +4 HP +10 MV +4 | applied 2026-10-20 | `build_copper_medal.py` (`HEROIC = 30`) + `build_heroicchoice.py` (`HEROIC_TOTALS`) | AoWEPACK.dpl + `Images/*Combat.ILB` |
| Heroic choices — per-type options (≤3 abilities + 6 stat deltas), Heroic 1–3 tabs, AI draw, heroic window | applied 2026-10-20, window re-laid 2026-11-01; the column layout and the grant are unproven in game (below) | `build_heroicchoice_data.py` + `build_deved_heroicchoice.py` + `build_heroicchoice.py` | AoWEPACK.dpl + AoWz.exe + `AoWDevEd.exe` |
| Ability-id ceiling — 4× `TCAI.EvalBattle` scans + item/hover banner popups | 🔨 APPLIED, UNTESTED (ladder at `0xD2`, 2026-12-15) | `build_abilityid_ceilings.py` | AoWTCPCK.dpl + AoWz.exe |
| Ability-id ceiling — in-combat unit panel (`CreateTCAbList`) | 🔨 APPLIED, UNTESTED (ladder at `0xD2`, 2026-12-15) | `build_tcablist_ceiling.py` | AoWTCPCK.dpl |
| `AbilTypes` relocation — 170→256-entry table, bound `{0,169}`→`{0,255}` | ✅ CONFIRMED WORKING (2026-09-02) | `build_abiltypes_relocate.py` | AoWTCPCK.dpl |

The two id-ceiling scripts are QA-verified byte-for-byte and their triggering symptom ("Shield absent
from the hover popup", "Error during Create Unit List") no longer reproduces, but no session has
recorded an explicit user in-game confirmation of the AI actually *scoring* a high-id ability in
battle — hence `APPLIED, UNTESTED` rather than confirmed, per the status ladder's own rule that only
the user's play earns the green tag.

---

## Adding a new ability — the mechanics

Everything in this section is engine-side and reusable by any future ability, not specific to any one
feature below.

### The registration recipe

Abilities are compiled Delphi flyweight singletons in one global registry: `TAbilityControl` at
`AoWHSSet+0x80` (spells parallel it via `TSpellControl` at `AoWHSSet+0x84`). `RegisterAbility
@0x55750238` parks the object at `TList[id]`, nil-padding as needed, so **the list index *is* the
ability id** and the `Ability.pfs` record id is `id + 10`. A duplicate id raises `'Ability already
registered ('` (string `@0x55750390`), which Delphi surfaces as a bare, unhelpful **`Runtime error
217`** before the main window — nothing in the message names the ability system.

Every shipped ability of this kind is created the same way, and the recipe is small enough to quote
whole (the exact shape every feature below uses, modulo the id/name/mask):

```asm
; entry: EBX = the ability control (true at every splice site inside RegisterPassiveAbilities)
call 0x55750238        ; replay the vanilla call this cave displaced
call $+5                ; PIC anchor -- see the keystone trap below
pop  eax                 ; EAX = this instruction's own runtime address
lea  edx, [eax + (name_blob - anchor)]   ; -> the AnsiString bytes
mov  cx, 0x03FF          ; TAbilitySelectionTypes -- see "the selection-mask trap"
mov  eax, <id>
call 0x5576601C          ; AoWE.CreateEnhancementAbility -> EAX = the ability object
mov  edx, eax
mov  eax, ebx
call 0x55750238          ; TAbilityControl.RegisterAbility
ret
; then the AnsiString literal: FF FF FF FF <u32 len> <bytes> NUL   (refcount -1, LStrAsg shares it)
```

`AoWE.CreateEnhancementAbility @0x5576601C` (byte-identical live and pristine): `EAX` = id →
`[ability+0x0C]`; `EDX` = name AnsiString → `LStrAsg` into `[ability+0x08]`; **`CX`** (the low word of
what's loaded into `ECX`) = the selection mask → stored as a **word** at `[ability+0x20]`; returns
`EAX` = the ability object. This is the *same* field the selection-mask trap below decodes bit by
bit — some sources call it a "category word" because `ListAbilities` also filters enumeration
requests by ANDing a caller-supplied mask against it (e.g. the vanilla Paths all pass `0x37` at
`[0x557BCFC0]`, which is why cloning that value makes a new ability list wherever the Paths already
do), but it is the one `TAbilitySelectionType` set, not two mechanisms. **Do not confuse either of
these with the unrelated `AbilTypes` tactical-AI category *byte*** described further down — that one
lives in a completely different table, in a different binary, and only matters for a *selectable*
ability minted above id 169.

**Splice site.** `PassiveAb.RegisterPassiveAbilities @0x557BC1CC` sets `EBX := Self` in its prologue
and contains roughly 90–149 vanilla `call RegisterAbility` sites (the exact count drops by one per
feature that claims one), every one immediately preceded by `mov eax,ebx` — so `EBX` liveness is
total across the window `0x557BC000`–`0x557BD200`, and any free site works. **Sites already consumed
and never to be reused:** `0x557675C4` (Assassin — outside the window, a *different* registration
function, see below), and 23 repointed sites inside it (measured 2026-10-09, plus Wheeled, Extra Shots, Rally, Skirmisher, Searing Aura, Mirror Image, Mental Discipline, Rime Aura, Lucky, Smoky Haze and Stone Gaze): `0x557BC9E9` (Path of
Sand), `0x557BCB9E` (Mentor, 2026-11-05), `0x557BCBB5` (Eldritch Strike, 2026-11-02), `0x557BCBCC` (the three Void Sickness stacks, 2026-11-02), `0x557BCC9B` (Stone Gaze + Petrified), `0x557BCCB2` (Smoky Haze), `0x557BCCC9` (Lucky), `0x557BCCE0` (Rime Aura), `0x557BCCF7` (Mental Discipline), `0x557BCD0E` (Mirror Image), `0x557BCD25` (Searing Aura), `0x557BCD3C` (Skirmisher), `0x557BCD53` (Rally + Rallied, 2026-10-21), `0x557BCD6A` (Extra Shots, 2026-10-21), `0x557BCD81` (Wheeled, 2026-10-19), `0x557BCD98` (Razor Plate), `0x557BCDAF`, `0x557BCDC6` (Liquid Body), `0x557BCDFB`,
`0x557BCE30`, `0x557BCE65`, `0x557BCE9A`, `0x557BCECF` (Shield), `0x557BCF04` (Caster Cost, all four),
`0x557BCF39` (Drillmaster), `0x557BCF6E` (Magebane). Ranged attacks register in a different routine,
`0x5576F2EC` (EBX = the control there too); its `call RegisterAbility` sites `0x5576F7E2` and
`0x5576F6A7` are Shoot Bane Javelin's and Hurl Flaming Skull's. Each build script's `check_id_free()`-style scan prints which sites are already repointed;
clone that check into any new script rather than trusting a stale address list, this one included.

**⚠ Two ability-construction factories exist, and only one is usable for a combat-facing passive.**
`CreateEnhancementAbility @0x5576601C` builds a `TEnhancementAbility`, whose raw ability-bit
`GetAbilityEnabled` check is what every combat cave (`CreateStrikeCA`, `CreateRangedAttackCA`, …)
actually tests. The other factory, the strike-factory `FUN_5576727C` (→
`TStrikeEnhancementAbility`), looked like the natural choice for a new strike-conditional bonus
(Assassin was meant to sit alongside Monster Slaying) — but an ability registered through it shows
correctly everywhere in the UI and on the unit card, and its combat-side `GetAbilityEnabled(id)`
call **always returns FALSE**, proven with a `--diag` build that dropped the gate and watched
nothing fire. Register a new combat-facing ability through `CreateEnhancementAbility`, not the
strike factory, unless there is a specific reason to do otherwise (found and fixed during the
Assassin/Slayer work — see Failed approaches).

**Keystone gotcha, load-bearing:** `call $+5` written as *source* assembles to **nothing** — keystone
silently emits zero bytes for it, and the PIC-anchor search then finds whatever earlier `E8` happens
to sit five bytes before a matching `pop` and zeroes **that** instruction's rel32 instead (in one
case, the just-replayed `call RegisterAbility`, which would have called into the middle of the new
cave — a startup crash from an instruction that looks correct in the source). Always emit the raw
bytes `E8 00 00 00 00`, and disassemble every cave with capstone before writing; that is the only way
this class of bug has ever been caught.

**Four registrations in one cave (e.g. the Caster Cost abilities) must recompute the anchor per
ability**, not reuse one value: `mov eax, <id>` destroys `EAX` between registrations, and
`RegisterPassiveAbilities`'s prologue pushes only `EBX`, so `ESI`/`EDI` are not safe parking either.
Six bytes of anchor per ability, zero cross-registration register-lifetime assumptions.

### Picking a free id — measure it, never quote it

**⚠ Any documented "free band" goes stale the moment another feature registers an id**, and it has
gone stale repeatedly and silently in this project's own history: `0xAA`, then `0xAB`, were each in
turn documented as "the first free id" and each was wrong within days once the next feature landed;
`0xB0` (Shield), `0xB1` (Reforming Flesh) and `0xB2` (Embrittled) — none of them owned by this file —
kept shrinking the same band further still, one of them (`0xB0`) appearing mid-session during this
file's own Caster Cost work with no advance notice in any doc. A stale id collides, and a collision
is a bare `Runtime error 217` before the main window, with nothing naming the ability system.
**The only safe procedure is dynamic, on every run, from at least
two independent sources**, exactly what `build_scripts/build_drillmaster.py`'s `check_id_free()`
does — clone it into every new script rather than trusting a number written in any doc, this one
included:

1. Scan the DLL for `mov eax,<id>; call CreateEnhancementAbility` (catches every
   `TEnhancementAbility`-style registration, including all of the features in this file).
2. Scan `Release/Ability.pfs` record keys (`key = id + 10`).
3. Cross-check with `re_tools/ability_names.py`'s **constructor** scan, which catches
   **class-based** registrations the `mov eax,<id>` idiom above misses entirely (66 ctor-derived
   ids as of the last count) — this is the one the other two scans cannot see, so skipping it has
   previously undercounted usage.

**The abort tests collision, never order:** abort only when an idiom outside the script's own slot
registers exactly its id, or `ability_names` gives the id another name. "Nothing at or above my id"
stopped `build_razorplate.py`, `build_liquidbody.py` and `build_weakness.py` (dry run, re-tune and
`--undo`) once `0xBE`/`0xBF` shipped; all three were changed to collision checks on 2026-10-19.

**Why a "static sweep of apparent gaps" is fiction, not a shortcut.** A sweep of constructor
immediates plus `CreateEnhancementAbility` call-site arguments recovers ids `0x01`–`0xA9` and *looks*
like it proves ~116 free slots below the hard ceiling. It is a **lower bound only**: it provably
missed real vanilla ids (Tunneling `0x2A`, Monster Slaying `0x70`, Life Stealing `0x76`, and the
mod-added Path of Sand `0x9F`), and it produces false positives too (`0xFA` matches the constructor
byte pattern but is unrelated city-AI code, not an ability). **The only trustworthy test for an
apparent gap is dynamic** — register it and watch for the `"Ability already registered"` assert.
`0x38` (Assassin) and `0x9F` (Path of Sand) were claimed exactly this way.

**Measured 2026-10-21, for orientation only — re-derive before trusting it:** highest id in use
`0xCC` (Petrified). Verified remaining nil slots below the vanilla top (`0xA9`): `0x21, 0x4E`–`0x55, 0x5B,
0x66`–`0x69, 0x6E, 0x85`–`0x87, 0x97` (19 gaps; a nil registry slot is necessary but not sufficient —
per-id verification means scanning both binaries for `mov edx,<id>` / `push <id>` feeding an ability
call, since cut content can still reference an id that nothing currently registers). **2026-10-22:
`0x52` (Living Flame) and `0x53` (the Regeneration enchantment) taken from this list** — the first
gap ids claimed. A crude scan of all three modules (`mov edx,imm32` / `mov dl,imm8` / `push imm8`
followed by any call) found code for most gaps but none for `0x52`, `0x53`, `0x5B`, `0x85`; neither
claimed id has an `Ability.pfs` record or an `AbilTypes` byte. **2026-10-25: `0x5B` (Enmity of Nine
Hells' enchantment), `0x4E` and `0x4F` (Dwarven Satchels' enchantment and its flask) taken**;
`re_tools/idladder.py` found `0x4E`/`0x4F` only inside generic range ladders, and `0x4F` now has an
`AbilTypes` byte (2). **2026-11-02: `0x66`–`0x68` (the three Void Sickness stacks) and `0x69`
(Eldritch Strike) taken**: `re_tools/abquery.py` finds no ability query for them in any of the three
modules, the immediates that do feed calls are spell ids 102–105, and their `AbilTypes` bytes are 0.
`idladder.py` hits for them in AoWTCPCK are spell-id switches (`TCAI.EvalAll`, the Death/Water spell
aliases at `0x0043E8xx`). **2026-11-05: `0x86` (Mentor) taken**: no ability query in any of the
three modules, `AbilTypes` 0 in both tables; `idladder.py` against `0x85`/`0x87` hits only bytes
inside class-info blocks (`TRefugeAG`, `TChangeSongMoveOnEvent`). `0x97` went to Spectral Wings
(2026-10-27). **2026-11-09: `0x85` (Inspiration's enchantment) taken**: no `Ability.pfs` record, no
registration, no ability query in any of the three modules; its `idladder.py` hits are the same range
switches `0x86` hit. **2026-11-17: `0x87` (Martyr's Flame's enchantment) taken**: no `Ability.pfs` record, no registration, no ability query in any of the three modules, its `idladder.py` hits the same range ladders, and the launch raised no collision. **2026-11-20: `0x21` (Thunderstrike) taken**: no `Ability.pfs` record, no registration, no ability query in any of the three modules (`abquery.py`), `idladder.py` hits only generic range ladders, and the launch raised no collision. **2026-11-27: `0x6E` (Liberated) taken**: `abquery.py` finds only its own two queries (`0x558A70D6`, `0x558A74CD`), `idladder.py` hits only generic range ladders and an AI switch over listed attack abilities (`TCAI.CheckUnit+0x846`, fed by `AbilTypes`, where `0x6E` is 0), and the launch raised no collision. **No gap id is left below `0xCD`.** A gap
id needs no loop-ceiling bump. New ids now go above the top: `0xCE` Channeling, `0xCF` Dread Aura and `0xD0` Horror Shriek
(2026-12-13), and `0xD1` Spirit Sight (2026-12-15), so the next is `0xD2`, and every new top id needs both LADDERs bumped (next section).

**No save-tag ceiling (corrected 2026-12-13).** Earlier notes put a hard ceiling at `0xCD` for
abilities with a per-owner data record (the multi-level ones), because `TAbilityOwner.ReadWrite
@0x5574F318` files that record under property tag `0x32 + id` (`add eax, 0x32 @0x5574F484`). The tag is
never a byte: ReadWrite passes it as a dword to the stream's `rwCreateEObject` (VMT `+8`);
`Engine.TPropertyTable.Add @0x5550FEBC` and `FindOffset @0x5550FE70` keep dwords; `SaveToStream
@0x5550FD0C` writes a wide `(u32 tag, u32 offset)` entry when `tag > 0x7F` or `offset > 0xFF`
(`0x5550FD32`, record header `or al, 0x80`); `LoadFromStream @0x5550FC3C` reads wide entries back.
`Release/Unitres.pfs` already holds wide keys past `0x11D`. Channeling (`0xCE`, tag `0x100`) is the
first multi-level ability above `0xCD`. Unproven: no save holding a Channeling level has been loaded
back in game, nor one holding Spirit Sight's `0xD1` enchantment data. The tag layout, checked on a real owner in `Release/Unitres.pfs` (file offset `0x87C`):
`05 | 02 00 | 03 04 | 31 0a | 52 1a | 60 26` is `count, (tag, offset) × 5`, tag `0x52` = id `0x20`
(Marksmanship), `0x60` = id `0x2E` (Leadership).

**What is NOT the limit — everything else auto-grows:** the registry itself (`GetAbility
@0x557501C0` is a bounds-checked `TList`, `RegisterAbility` grows it and nil-pads); the per-owner
ability *bitset* (`SetAbSet @0x5574E0BC` auto-grows on `id >= count`, asserting only against
`0x7FFFFFF`); the bitset's own serialisation (count under tag 2, bits under tag 3 as raw
`(count+7)/8` bytes, width scales with the highest id set). Dread Aura (`0xCF`, 2026-12-13) is the
first bit-only passive above `0xCD`; its holders' bitsets grow to `0xD0` bits. Horror Shriek (`0xD0`,
2026-12-13) is bit-only too (an active ability with no data record); its holders' bitsets grow to
`0xD1` bits. Spirit Sight (`0xD1`, 2026-12-15) is an enchantment ability with data; its holders'
bitsets grow to `0xD2` bits.

Freeze a chosen id before shipping: ids are serialised into saves as bitset indices and every MP
peer must run byte-identical binaries.

### The tactical-AI / UI ceiling — a second, independent constraint

This is a separate constraint; it governs whether an id is *visible and
usable in tactical combat*, and it bit this project in-game on 2026-09-01.

Vanilla's highest ability id was `0xA9`, so every "iterate ids 1..N, ask `GetAbilityEnabled`" loop
in `AoWTCPCK.dpl` and `AoWz.exe` was written with the terminator `cmp <counter>, 0xAA` — exactly big
enough, never revisited. Seven such loops exist across the two binaries: four `TCAI.EvalBattle` battle-scoring scans, the in-combat unit
panel (`CreateTCAbList`), and the item-banner and unit-hover popups. **`build_tcablist_ceiling.py`**
raised the panel's terminator alone (diagnosed 2026-08-27 from the user's report that Shield was
missing from the embedded in-combat card while present in the full Unit dialog);
**`build_abilityid_ceilings.py`** raised the other six. Both recompute "highest registered id + 1"
from the live data on every run and abort if their target has drifted, so **append** to each
script's `LADDER`, never replace the prior value — the ladder is also the verify-before-write
whitelist that makes a bump an in-place rewrite instead of a revert-and-reapply this project
deliberately does not have. *Both scripts' `LADDER`s must move together and stay on the same value.*

**The symptom when this ceiling is missed, so it is never re-diagnosed from scratch:** the ability
**works perfectly** — it registers, it fires its effect, it appears in the full Unit dialog and the
hero level-up dialog (both derive their bound from `GetCount`, not from a hard-coded immediate) —
and is simply **absent from the in-combat panel, the banner popups, and invisible to the tactical
AI's battle scoring.** "Works but is listed nowhere" is this ceiling, every time, and it is silent —
no crash, no error.

**⚠⚠ The crash this project actually shipped was the opposite failure mode, and the two must not be
conflated.** `AoWTCPCK.dpl`'s `AoWTC.AbilTypes @0x00467248` is a genuinely bounds-checked 170-byte
table (hardware `BOUND eax,(0,169)` at 15 sites) holding one AI-category byte per ability id
0–169. `build_abilityid_ceilings.py` raised the four `EvalBattle` scan-loop terminators to `0xB3`
on the theory that "our ids are safe above the vanilla bound because they are `TEnhancementAbility`
and so never become *selectable*". **That reasoning is true of the map-click selection path and
false of these four AI scan loops** — there is no `GetControlType` gate anywhere between the
enabled-test and the `bound` inside `TCAI.EvalBattle`:

```
0041870D  mov  edx, [ebp-0x14]      ; the ability id, the raised counter
00418715  call [ecx+0xA8]           ; GetAbilityEnabled(id)
0041871B  test al,al / je next      ; not enabled -> skip
00418723  cmp  [ebp-0x14], 0x34     ; the ONLY other test on the path
...
004188E9  bound eax, [0x41B03C]     ; {0,169} -- reached by ANY enabled id
004188EF  cmp  byte [eax+0x467248], 0
```

So any unit carrying an enabled ability with id 170–178 (Magebane `0xAA` through Embrittled `0xB2`)
crashed the scan with `#BR`, which Delphi turns into a range-check error and the caller swallows
into the modal **"Error during Create Unit List"** — observed in game 2026-09-01, on an AI turn
with priest heroes present, and reproduced with an unrelated same-day feature reverted to rule it
out as the cause.

**The fix, `build_abiltypes_relocate.py` (✅ CONFIRMED WORKING 2026-09-02):** copies `AbilTypes` to a
new **256-entry table at `0x00469440`** (ids 0–169 verbatim, 170–255 zeroed), repoints all **13**
references (12 direct `[reg+disp32]` displacements plus one pointer cell, all `.reloc`-covered, plus
the DLL's own `.edata` export entry, which carries no `.reloc`), and widens all **nine** distinct
`{0,169}` limit words to `{0,255}`. The old table at `0x00467248` is left byte-identical and simply
unreferenced, so the change stays reversible and anything a census might have missed keeps vanilla
behaviour. **Chosen over a widen-in-place fix deliberately**: `AbilTypes` ends at `0x004672F1` and
`AoWTC.SpellTypes` begins at `0x004672F4`, with two bytes of `8B C0` alignment padding between them.
A widen-only fix reads straight through that padding and into `SpellTypes`: measured against the
pre-patch file, id `0xAA` (Magebane) would have read padding byte `0x8B` (139) and `0xAB`
(Drillmaster) `0xC0` (192) as its AI category — both **nonzero**, i.e. both would have cleared every
`cmp cat,0` gate in the engine and been scored as attack actions of an undefined kind, and `0xB6`
would have reached real `SpellTypes` data. Relocating was necessary, not tidy.

**⚠⚠ The relocation and the ladder raise are an atomic, ordered pair, in both directions.** Raising
the AI-scan ladder *without* the relocation is strictly worse than the crash it removes — it drives
ids straight into six `BOUND` sites instead of failing safe. `build_abilityid_ceilings.py --undo`
therefore refuses while `build_abiltypes_relocate.py` is not applied (it would restore ladder terminators past `0xAA`
with the table still at 170 entries), and `build_abiltypes_relocate.py --undo` refuses while the AI
ladder still scans past `0xAA` (it would restore the 170-entry table under loops still reaching
`0xB2`). **Apply order: relocate `AbilTypes` first, then raise the ladders. Undo order: lower the
ladders first, then the relocation.**

**⚠⚠ "The bound no longer blocks the id" is only half of "the ability works above 169".** Every
entry from 170 up in the new table is category **0**, which is **inert at every one of the fifteen
consumers** — deliberate (it reproduces pre-crash behaviour for the passives that exist today) but
not a blank cheque for a *new* selectable ability. A selectable ability minted at id ≥ 170 would be
admitted everywhere and then do nothing usable: the AI still skips it in every `EvalBattle` read,
`TRangedPathHS.Show` draws no path, and clicking it on the map calls `SelectAbility(-1)` and
**deselects it on the spot**:

```
0041EC66  mov  al, [eax+0x469440]   ; the category byte
0041EC72  sub  al, 1
0041EC74  jb   0x41EC7F             ; CF set <=> category == 0
0041EC7F  or   edx, 0xFFFFFFFF      ; -1
0041EC85  call 0x00422F0C           ; TTacticalCombatUnitHS.SelectAbility(-1) = DESELECT
```

⇒ **After minting a selectable ability at any id ≥ 170, set `[0x00469440 + id]` to its real
category** — the live table uses `1/2/3/5/7/11` for the various attack categories and `4` for
touch/command (decoded from the consumer's own test shape: `sub al,1; jb` ⇒ 0, then `sub al,3; je`
⇒ 4). None of the features in this file need this — Path of Sand, Assassin, Drillmaster, Magebane
and the four Caster Cost abilities are all plain `TEnhancementAbility` passives whose
`GetControlType` returns 0, so they were never selectable and never reached this bound at all, on
either side of the relocation. It applies only to a *future* selectable ability above id 169.

**If a new ability should draw a persistent overhead status icon** (the crossed-swords/skull-style
marker over a unit, not the level-up dialog or the unit card), that is a *third*, unrelated
mechanism, and it has TWO consumers. ⚠ The manual-combat battlefield never calls `ShowEx`:
`TTacticalCombatUnitHS.Show` (AoWTCPCK, loop `0x004227AA`) draws from a fixed id list, since
2026-10-22 the 15-entry copy at `0x0043C400` owned by `build_ankh_battlefield.py` (vanilla's 14 at
`0x004675B8` + `0x89`); append a new id there, raising the count `0x004228A1` and the bound
`0x00422BD0` with it. `TAbstractUnit.ShowEx @0x557812EC`, used by auto-resolve and the unit panel,
draws status icons only for a **hard-coded chain** of
explicit `if GetAbilityEnabled(unit,id) then ShowLooped(...)` blocks, in this fixed order: `0x60,
0x62, 0x5D, 0x91, 0x04, 0x30` (Seduced), `0x96` (Dominated), `0x95` (Charmed), `0x61, 0x5C, 0x5F,
0x5E, 0x7F, 0x6B` (Possessed), `0x22` (Turned Undead), `0x46`. An ability absent from this chain
draws no overhead icon, however good its data or its `Ability.pfs` record — the `.pfs` tag-8 image
sequence is only the *supply*, this chain is the sole *consumer*. Adding a slot means a `call
rel32`-retarget cave hooked at the function's epilogue (`0x55781A2E`); the worked example is a
different feature's `cave_ankh` (`build_turnundead_evilcommand.py`, not owned in this file).

**So: beyond a free id and registration, a new ability may additionally cost** an `Ability.pfs`
record (minted by a DevEd assign-and-save round trip, key = id + 10 — no build script can create
one, see the level-up-cost section below); if it is selectable and minted above id 169, a category
byte in the relocated `AbilTypes` table; and if it should draw a persistent status icon, its own
block in the `ShowEx` chain and an entry in the battlefield list. None of these apply to a plain passive below id 170.

⭐ **Owner's rule (2026-10-10): every new ability goes into the Ziggurat Manual's Hero Offers grid
at 0 % for every race**, unless the owner rules it unofferable (a status such as Embrittled or
Bound; the editor-only Weaknesses). The grid lists exactly `heroskill_races.offered_ids()`, so the
ability has to become offerable at level-up, which takes five steps:

1. `Ability.pfs` tag 9 carries `0x100 | 0x200` — `0x03FF` is the vanilla norm — and the
   registration cave passes the same mask.
2. A tag 6 level-up cost; without one the ability is offered free.
3. A row of 0 for each of the 12 races in `build_scripts/heroskill_races.json`, written through
   `heroskill_races.json_text()`. ⚠ A missing row is `TABLE_DEFAULT` = 100 %: every race is
   offered it every time.
4. A column in `build_scripts/herodlg_cats.py`; without one it lands under Magic.
5. `build_heroskill_race.py --apply` and `build_herodlg_columns.py --apply` (both bake into
   `AoWz.exe`), then rebuild the manual.
6. For the editor's ability columns: `build_deved_abcolumns.py --apply` (its dry run reads OLDER TABLE
   and names the id), then `build_zigeditor.py --apply`. Without it the editor lists the ability
   under Magic (`08-editor.md` §19).

Worked example: Razor Plate (`build_razorplate_pfs.py`).

### Ability *levels* are a different resource from ability *ids*

A recurring scoping question: does raising a multi-level ability's cap (Leadership I→IV, Dispel
Magic III→V) eat into the id budget above? **No — a level is a byte inside the ability's existing
per-owner data record, not a new id.** `TMultiLevelAbility.Expand @0x55765378` is the whole model:
the first time an owner gets the ability, a data object is created holding the ability id at
`+0x0E` and the level (starting at 1) at `+0x0C`; on a later level-up the level byte is simply
incremented in place. No extra registry slot, no extra bitset bit, no extra save property tag
(§ above's `0x32+id` is per *id*, not per level) — the level serialises as tag 10 of
`TMultiLevelAbilityData.ReadWrite @0x55765124`, inside the record that already exists, so raising a
cap is save-compatible by construction.

What a level costs is local to the one ability: the **cap** lives at `ability[+0x28]`, a dword set
in that ability's own `Create` (base `TMultiLevelAbility.Create @0x55765168` defaults it to 4) — but
**not every levelled ability uses this field**: Dispel Magic ignores `[+0x28]` entirely and
hard-codes a `cmp` against 3 in *both* `CanExpand @0x5576D163` and `Expand @0x5576D1D0`, keeping its
own level at `+0x0D` rather than the base class's `+0x0C` (which on that class is a per-turn enabled
toggle instead). **Always find the real cap by reading `CanExpand`/`Expand`, never by assuming the
base-class field is honoured.** The **per-level skill-point cost** lives at `ability[+0x2C]`, a
`TIntegerList` read by `ExpandCost @0x557652E4` as `costList[currentLevel+1]` — it must be populated
up to the new cap or levelling reads past the end. The **per-level effect data** (e.g. Leadership's
atk/def bonus tables) is usually the real constraint in practice, since such tables are often
fixed-size in DATA; relocating them to fresh DATA space is the standard fix. Two confirmed worked
examples: Leadership's cap raised 1→4, and (Inioch's) Dispel Magic 3→5 — the fact that Leadership's
feature worked with only `Create` changed is the empirical proof that **the code-side cap is
authoritative** and `Ability.pfs` does not override it the way it overrides the selection mask below.

### Level-up cost — two sources, decided by the ability's kind

This is a distinct number from the per-level skill-point cost above: it is the **hero level-up
dialog's point cost to acquire the ability at all** (or its first level), and which mechanism sets
it depends entirely on what kind of ability it is:

| kind | level-up cost lives in |
|---|---|
| **multi-level** (Leadership, Marksmanship, Dispel Magic, Spellcasting, …) | **code** — the class overrides `ExpandCost`. `TDispelMagicAbility.ExpandCost @0x5576D130` is literally `return 5`; `Ability.pfs` tag 6 is not even read for these. |
| **single-level / bit-only** (every feature in this file) | **`Ability.pfs` tag 6.** They all inherit the base `TAbility.ExpandCost @0x5574E908` = `return [ability+0x14]`. |

**For a bit-only ability, the registration cave's `mov dword ptr [ability+0x14], N` cannot set the
in-game cost, and this was found the hard way**: the four Caster Cost abilities shipped with their
cave writing 20/40/40/40 into `+0x14` at registration, and all four read as **0** (i.e. free) in
game until tag 6 was authored by hand in DevEd afterwards. The mechanism: `TAbility.ReadWrite
@0x5574F07C` hands the property reader the **address** of `[ability+0x14]` for tag 6 —

```c
(**(code **)(*tbl + 0x2c))(tbl, ability + 0x14, 6);   // reads INTO [ability+0x14]
```

— and that read runs **after** registration, on **every registered ability, whether or not the file
holds a record for it**. `TAbilityControl.ReadWrite @0x55750164` walks the ability list by index and
calls `rwEObject(ability, tag = index + 10)`; `TEReadStorageStream.rwEObject @0x555116B0` finds no
such tag, skips only the sub-stream open, and **still** calls `MainReadWrite → [VMT+0x18] =
TAbility.ReadWrite`. So `rwInteger` runs for tag 6 with nothing to read:

```
55510F08  cmp esi,-1              ; TPropertyTable.FindOffset(tag 6) said "absent"
55510F0B  je  0x55510F39
55510F39  xor eax,eax
55510F3B  mov dword ptr [edi],eax ; *** THE FIELD IS EXPLICITLY ZEROED ***
```

⚠⚠ **A MISSING TAG IS NOT "LEAVE THE FIELD ALONE" — FOR TAG 6 IT IS "WRITE THE DEFAULT", AND THE
DEFAULT IS 0.** The data file therefore wins **unconditionally**, not merely once a record exists,
and **no registration-time store of `[ability+0x14]` can ever survive**. `THero.UsedSkillPoints
@0x55786CC8` sums `ExpandCost` across an owner's abilities, so this is not a display glitch: the
ability is **permanently free** to take.

⚠ **THE TWO ADJACENT TAGS BEHAVE OPPOSITELY, WHICH IS WHY THIS LOOKS IMPOSSIBLE FROM THE SYMPTOM.**

| tag | primitive | missing tag does |
|---|---|---|
| 6 — `FExpandCost` | `rwInteger @0x55510EF4` | **zeroes the field** |
| 9 — selection mask | `rwData @0x5551128C` | `je` to the epilogue, **buffer untouched** |
| 5 — description | `rwStrings @0x555111F4` | passed by value; constructor's default stands |

So a record-less ability keeps the mask its cave registered — it *is* offered at hero level-up —
and loses the cost its cave registered. Offered, and free. That is exactly what Reforming Flesh
(`0xB1`) did for ten days; see its section below for the fix, which is a hook in
`TAbility.ReadWrite` **after** the tag-6 read, not a bigger store at registration.

**A build script CAN mint an `Ability.pfs` record** — `build_commandedundead_pfs.py` mints records
146 and 147 (abilities `0x88`/`0x89`) and removes them again on `--undo`, and `build_vision9.py`
does the same class of length-changing write. It is the riskiest data operation in this project
(every later record offset shifts and the CRC must be repaired), so it is not the default answer;
`build_drillmaster.py`'s abort message still describes the cheap route: *"ABORT: Ability.pfs has no
record %d for ability %#04x. Assign the ability to something in AoWDevEd and save, so the editor
creates one."*

⚠⚠ **AND THE DevEd ROUND TRIP CAN GO TO THE WRONG TREE, SILENTLY.** No editor binary in this
install carries the registry-isolation patch — neither `Ziggurat\AoWDevEd.exe` nor
`Ziggurat\AoWzEd.exe` contains the string `Age of Wonders Z` — so each resolves its startup
directory from `HKCU\Software\Triumph Studios\Age of Wonders` and reads/writes
**`<root>\Release\`**, while the game reads `Ziggurat\Release\`. Measured 2026-09-10: an editor
session minted all **13** mod-ability records (66, 146, 147, 169, 180–188), tag 6 and all, into
`<root>\Release\Ability.pfs` — the vanilla data root — where nothing loads them. The symptom is
"the editor silently refused my edit"; the reality is that it saved perfectly, somewhere else.
**Check the file's timestamp before believing an edit landed.**

### The selection-mask trap

`CreateEnhancementAbility(id, name, X)`'s third argument is **not an icon index** — every feature in
this file's own history got this wrong at least once before decoding it. It is a
`TAbilitySelectionType` **set**, stored as the word at `[ability+0x20]`, named from the live Delphi
RTTI enum (`tkEnumeration` at file offset `0x826C`/VA `~0x55708E6C`, members from file offset
`0x8291`):

| bit | | bit | |
|---|---|---|---|
| `0x001` astUnit | `0x002` astHeadItem | `0x004` astTorsoItem | `0x008` astAttackItem |
| `0x010` astDefenseItem | `0x020` astRingItem | `0x040` astUseItem | `0x080` astCustomizeLeader |
| `0x100` astHeroUpgrade | `0x200` astEditor | | |

**The hero level-up dialog demands *both* of the top two bits, tested in two different places** —
which is exactly why half a correct-looking mask still silently fails:

- `TAbility.CanExpand @0x5574E8B8` first checks the owner's **self-only** ability set
  (`owner->vmt[0x4C] GetAbSet(id)` — so a hero wearing an *item* that grants the ability is still
  offered it at level-up only if the item-aware bit is also considered further down), then ANDs
  `[ability+0x20]` against `owner->vmt[0x8C] GetAbilitySelectionTypes()`; `THero`'s override
  (`@0x55786B10`) returns the fixed word `0x0200` (**astEditor**).
- The dialog's own fill loop, separately, tests `astHeroUpgrade` (`0x100`) directly.

A mask with `astHeroUpgrade` set and `astEditor` clear (`0x0137`, an early Drillmaster build)
registers fine, is assignable in DevEd, shows correctly on the unit card, and grants its effect
correctly — and is **never offered at hero level-up**, because it fails the second, independent
gate. **Use `0x03FF`** (all ten bits — what 80 of the 101 vanilla level-up abilities carry, and what
every feature in this file ships with) unless an ability is deliberately meant to be unavailable in
some context.

⚠ **`Release/Ability.pfs` tag 9 overwrites whatever mask the cave passed, once a record exists** —
`TAbility.ReadWrite` loads tag 9 into `[ability+0x20]` *after* registration, and measured across all
21 vanilla `CreateEnhancementAbility` sites, **0 of 21 agree with their own data file**. For a
brand-new id with no record yet, the cave's mask stands (`TPropertyTable.FindOffset @0x5550FE70`
returns −1 and the reader skips); the moment a DevEd round trip creates the record, re-verify tag 9
survived as intended. A heuristic seen elsewhere in this project's tooling, `(mask & 0x80) and (mask
& 0x100)`, happens to select the same 96 vanilla abilities as the real test — because every stock
ability with `astHeroUpgrade` also happens to carry `astCustomizeLeader` — but the bit the engine
actually tests is `0x200`, so the heuristic silently mislabels any *new* ability that doesn't
happen to share that vanilla correlation. Test `0x100 | 0x200` directly, never the `0x80` proxy.

### Two ability-query APIs — check which one before hooking any consumer

Every unit/hero class exposes **two parallel families** of ability accessors, and picking the wrong
one is how an ability registers, assigns and displays correctly and then simply never fires:

| | self-only | item-aware |
|---|---|---|
| ability set | `+0x4C` GetAbSet | `+0x14C` GetAbilitySet |
| count | `+0x54` GetAbCount | `+0x158` GetAbilityCount |
| level | `+0x84` GetAbLevel | `+0x144` GetAbilityLevel `@0x5578831C` |
| enabled | `+0x88` GetAbEnabled | **`+0x148` GetAbilityEnabled `@0x5578827C`** |

`+0x148` on `THero` chains self (`TAbstractUnit.GetAbilityEnabled @0x5577F5E0`) → equipped items
(`THeroItems @0x55786674`) → the itUse inventory bag (`THeroInventory @0x55786154`) — so querying
through it means an ability-granting item works for free, with no extra code. **Use the item-aware
pair (`+0x144`/`+0x148`) for any strategic/hero-facing ability consumer** unless there is a specific
reason an item should not be able to grant the effect. `TAbstractUnit` and `TUnit` both hold
`0x5577F5E0` in the same `+0x148` slot, so it is equally safe for plain unit casters, not just
heroes.

**⚠ Never hand a `TCombatUnit` (or `TFastCombatUnit`) to `+0x148` directly** — their VMTs are
shorter and the read lands past the end, in class-name/RTTI data, not a function pointer:

| class | VMT | `+0x148` resolves to |
|---|---|---|
| `THero` | `0x55711FEC` | `0x5578827C` `THero.GetAbilityEnabled` |
| `TLeader` | `0x55712238` | `0x5578827C` |
| `TUnit` | `0x55710CAC` | `0x5577F5E0` `TAbstractUnit.GetAbilityEnabled` |
| `TAbstractUnit` | `0x55710740` | `0x5577F5E0` |
| `TAdjustableUnit` | `0x55712A54` | `0x5577F5E0` |
| `TWallUnit` | `0x55712C84` | `0x5577F5E0` |
| ⚠ `TCombatUnit` | `0x55715A94` | `0x55715BE0` — **past the end of the VMT, an RTTI blob** |
| ⚠ `TFastCombatUnit` | `0x5571D4BC` | `0x74696E55` — **the ASCII bytes `'Unit'`** |

On the combat side, the correct forwarder is `TCombatUnit.GetAbilityEnabled @0x55725004` at combat
`VMT+0xA8`, which internally bridges to the strategic unit via `[combatObject+0x4C]` (nil-guarded)
and lands on the item-aware query for you — every combat-facing cave in this file's features
(Assassin's melee/ranged blocks, Magebane's enchantment count) reaches enchantments and abilities
this way, never through `+0x148` directly. `GetAbilityEnabled` is also **not cheap** — two nested
virtual calls plus a linear registry search — so classify what you're checking first and query
once per evaluation, not once per candidate; a cost-cave or damage-cave that queries three times
where one classify-then-query would do is three times the cost inside a function the AI may hammer
in an affordability or scoring loop.

---

## Path of Sand — new terrain-drying passive (`0x9F`)

**✅ CONFIRMED WORKING in-game (2026-07-08).** `build_scripts/build_path_sand.py`. The first
from-scratch ability in this project, and the recipe every later one above was validated against.

A moving unit carrying Path of Sand dries the terrain it crosses toward Desert, using the same
progression as the user's Desiccate spell — a 4th Path alongside vanilla Life (`0x45`) / Decay
(`0x44`) / Frost (`0x6D`). Footprint: inner disk 100%, 25% proc on the outer ring (radius 2),
identical to the other three Paths. **Not on the cave levels** (owner, 2026-10-22): Caverns, Depths
and the Abyss are excluded; the surface and the Firmament keep it. The dispatch cave tests
`[field+0x12]` itself, because its hook (`0x557804B7`) sits past vanilla's surface-only gate for
Life and Decay (`0x55780421`). Until 2026-10-22 a Sand unit in the Caverns turned Dirt into Steppe. The move of `cave_sandreg` it
caused (package init) is proved: the game starts (owner, same day).

**Terrain progression** (read-once per proc, no cascade; Desert is terminal): `Grass(1)→Steppe(4)`,
`Snow(3)→Grass(1)`, `Steppe(4)→Desert(2)`, `Wasteland(5)→Desert(2)`, `Dirt(C)→Steppe(4)`. Cloned into
Sand's own `cave_sand_cb`, deliberately **not** calling Desiccate's original function
(`FUN_5580c001`), so that retuning or reverting Desiccate can never silently change what Sand does —
mirror any future Desiccate retune here by hand.

**Registration** repoints the Path-of-Frost `RegisterAbility` call `@0x557BC9E9` to `cave_sandreg`,
which replays Frost's own registration first, then creates and registers Sand with selection mask
`0x37` (the same word the vanilla Paths pass — this is what makes `ListAbilities` enumerate Sand
wherever the Paths are already listed, since `[ability+0x20]` is what that enumeration filters by;
see the selection-mask trap in the general mechanics section for the full bit decode).
**Behaviour** hooks `TAbstractUnit.MovedTo @0x55780328` at `0x557804B7` — the `mov edx,0x6D` that
starts the vanilla Frost check, reached for every non-transported move — so Sand becomes an
independent 4th branch that replays the displaced instruction and falls into Frost's own check
afterwards.

**Cave map:** `cave_sand_cb @0x5580DF00`, `proc_sand @0x5580DF40`, `cave_sanddispatch
@0x5580DFA0`, `cave_sandreg @0x5580E000` (name literal `@0x5580E02C`).

**⚠ Dependency, and the revert order it forces.** `proc_sand` reuses `build_path_outerring.py`'s
`cave_stash` (BSS scratch at `0x558FA800`, the move's centre x/y) and its outer-ring gate; the build
aborts if that mod's stash hook at `0x5578041E` is not present. **Revert order: undo Path of Sand
before undoing the outer-ring mod, never the other way round.** Separately, `build_path_sand.py`
does nothing to make Sand fire on transported units — that fix (a shared vanilla gate, see below) is
a different script's job and covers all four Paths at once.

**Icons: none, by design, not a gap.** Abilities have no icon anywhere in AoW1's UI (text only);
`RegisterAbility` does call `LinkToIL(ability+0x1C)` and build an empty image-sequence list, but
nothing ever draws it for an ability (contrast `TSpell+0x2C`, the mirror-shaped field that *is*
drawn). Don't chase icon binding for a new ability — there is nothing on the other end.

### Failed diagnosis, kept because the wrong theory is genuinely tempting

The very first build (id `0xB0`, before `0x9F` was chosen) registered, listed and was assignable in
DevEd — and then did **nothing** in-game. The width-checked unit ability bitset
(`TAbstractUnit.GetAbilitySet @0x5577F618` = `if id < unit+0xC: bit(id) else 0`) looked like a hard
cap at the vanilla-era count, and would be the obvious thing to blame. **It was not the cause, and
is not a cap at all** — the setter `SetAbSet @0x5574E0BC` auto-grows on any `id >= width`, so a high
id was never the problem; DevEd persists them fine. The two *real* causes, found with a `--diag`
build that dropped the ability-enabled gate entirely and watched every unit terraform: (1) the test
unit had the Transport ability, and `MovedTo` gates **every** Path — vanilla's Life/Decay/Frost
included — behind "does this unit's army have a transporter", vanilla behaviour Sand simply
inherited; (2) the test map was desert/lava-themed, and Desiccate's mapping is a no-op on
Desert/Lava/Water/Ice by design. Both had to be fixed (or ruled out as vanilla-consistent) before
the ability's actual effect was visible at all. **Fixed for all four Paths** (not just Sand) by a
separate script that zeroes the transport-block result specifically when the transporter found *is*
the moving unit itself, so the transporter leaves a trail while its passengers stay blocked —
confirmed working in-game the same day. Kept here because "assignable but does nothing" will look
like an id problem again to the next person who hits it, and it usually will not be one.

---

## Assassin (Hero Slaying) and the ranged slayer extension

**✅ CONFIRMED WORKING in-game (2026-07-08), both phases.** Idea credit: fellow modder Inioch.
Phase 1 — `build_scripts/build_assassin.py`. Phase 2 — `build_scripts/build_ranged_slayers.py`.

**Assassin (id `0x38`)** is a new melee/ranged bonus keyed on the target's built-in hero-ness rather
than a marker ability — the same "alignment-keyed" shape vanilla already uses for Holy/Unholy
Champion, just keyed on class instead of alignment. Hero detection needed no new marker:
`underlying = *(combatTarget+0x4C); IsClass(underlying, THero)`, which **must** be preceded by
`IsClass(combatTarget, TCombatUnit)` (`THero` classref cell `0x55711FAC`, `TCombatUnit` classref
cell `0x55715A54`, `IsClass @0x557010C0`).

**Registered via `CreateEnhancementAbility`, not the strike factory** — see the general mechanics
section above for why the other factory silently disables the combat check. Cave `cave_asnreg
@0x5580E0E0` repoints the last strike `RegisterAbility` call `@0x557675C4`.

**Melee bonus: +5 ATK / +5 DAM per matching bonus, uniform with the Champions** (a 2026-08-24
re-grade alongside the general DAM/HP doubling pass; live cave constants `MELEE_ATK_BONUS=5`,
`MELEE_DAM_BONUS=5`). **Ranged/breath bonus: +2 ATK / +2 DAM per matching bonus**, uniform across
Assassin, Holy Champion and Unholy Champion — live constants `RANGED_ATK_BONUS=2`,
`RANGED_DAM_BONUS=2`. Both stack per matching bonus and are uncapped. Monster Slaying shares these
caves but has its own rule since 2026-09-26 (DAM + DEF, no ATK; `02-abilities-modded.md`,
"Monster Slaying").

### KEY FINDING — melee has TWO parallel strike-creation tables, and a conditional-attack mod must hook both

The single most reusable piece of RE from this feature: AoW1's melee "vs-type" bonuses (Monster
Slaying, the Champions, now Assassin) are duplicated across **three** functions, and which one a
given attack reaches depends on *how the attack was delivered*, not on anything about the ability
itself:

| function | reached by | operates on | Assassin cave |
|---|---|---|---|
| global `CreateStrikeCA @0x557665E4` (block `@0x557666A1`) | Round Attack, attacks-of-opportunity, ability strikes (Possess/Web/…) | combat objects, `GetAbilityEnabled` at `VMT+0xA8` | `cave_melee @0x5580E070` |
| `TMeleeRound.CalculateStrikes @0x55767B24` (block `@0x55767C5C`) | the **deliberate** melee attack, both the attacker's strike and the defender's retaliation | combat objects, same `VMT+0xA8`, alignment `VMT+0x90` | `cave_melee3 @0x5580E120` |
| `TMeleeRound.CalculateUnitStrikes @0x557677CC` (block `@0x55767904`) | `CalculateFreeUnitSwing` / `CalculateUnit` — the opportunity/combat-*predictor* path only | **strategic** units, `VMT+0x148`, alignment `VMT+0xFC` | *not hooked — see below* |

Both hooked caves reach enchantments/abilities via the item-aware forwarder at combat `VMT+0xA8`
(never `+0x148` directly, per the general mechanics section), and reach the target hero through
`guard_hero` in the shared cave — `IsClass(target, TCombatUnit)` **first**, then `*(target+0x4C)`,
then `IsClass(·, THero)`. ⚠ A null guard alone is NOT enough; see the next subsection.

### ⚠⚠ KEY FINDING — `combat + 0x4C` on a WALL is garbage, not nil. Fixed 2026-09-11.

🔨 **APPLIED, UNTESTED (2026-09-11).** Root-caused from a live in-game capture, not from analysis.

**Symptom.** Attacking a walled enemy structure with any Assassin carrier (Orc Assassin, Shadow)
raised, via the `build_te_exception_detail.py` diagnostic:

```
Exception EAccessViolation in module VCL30.dpl at 00003A18. Read of address 00002802.
```

then, on the next combat attempt, `Exception in module AoWEPACK.dpl at 000787AE. Combat already
created.` ⚠ **The second dialog is fallout, not a second bug**: the AV aborts the turn execution,
the half-built combat is never torn down, and `TAoWHSMap.CreateCombat @0x557787AE` then trips its
own guard and the armies are lost. Do not chase it.

**Why `0x2802`.** The class tree, walked live from the VMTs:

| class | VMT | instsize | `+0x4C` is |
|---|---|---|---|
| `TCombatObject` | `0x557158EC` | `0x4C` | *nothing — the object ends here* |
| `TCombatUnit` | `0x55715A94` | `0x5C` | the strategic unit pointer |
| `TFastCombatUnit` | `0x5571D4BC` | `0x64` | inherited (auto-resolve) |
| `TCombatWall` | `0x55715C40` | `0x50` | **packed data**: `+0x4C` wall type, `+0x4D` wall HP |

`TCombatWall` is a **sibling** of `TCombatUnit`, not a descendant. A Ziggurat stone wall (type 2,
HP `0x28` = 40) therefore reads back as the dword `0x00002802` — small, non-zero, and so a
`test eax,eax` nil guard passes it straight through.

⚠⚠ **`System.@IsClass` is nil-safe but NOT garbage-safe — and its entry is `0x41303A14`, not the
`0x41303A18` the dialog names.** The export `System.@IsClass` resolves to RVA **14868 = `0x3A14`**,
and the `ret` at `0x41303A13` ends the previous function:

```
41303A14  85 c0      test eax,eax        <- ENTRY: nil test
41303A16  74 10      je  0x41303A28      ;  -> ret with EAX==0, so AL==0
41303A18  8b 00      mov eax,[eax]       ;  @@loop -- the reported fault address
41303A1A  39 d0      cmp eax,edx
41303A1C  74 08      je  0x41303A26
41303A1E  8b 40 e8   mov eax,[eax-0x18]  ;  vmtParent, a PPClass
41303A21  85 c0      test eax,eax
41303A23  75 f3      jne 0x41303A18      ;  back-edge into @@loop
41303A25  c3         ret                 ;  EAX==0 here, so AL==0
41303A26  b0 01      mov al,1
41303A28  c3         ret
```

So `IsClass(nil, C)` returns **False** safely. What it has no test for is a **non-nil pointer that
is not an object** — it goes straight to `mov eax,[eax]` to read the VMT. **The defect class here
is a garbage object pointer, not a nil one.** ⚠ `0x41303A18` is the **loop body** and the back-edge
target of the `jne` at `0x41303A23`, which is both why a fault gets reported there and why an
earlier attempt to hook this function's entry died with runtime 216 — the back-edge lands inside
the displaced bytes.

The shared guard still nil-checks before calling `@IsClass`, deliberately: it lets the caller test
one result instead of leaning on a convention that reads as undefined at the call site, and it is
the house pattern `build_replaylog.py` / `build_combatlog_dll.py` / `build_ranged_slayers.py`
already use. (vmtParent at `VMT-0x18` holds a *pointer to a classref cell*, which is why the walk
loops back onto `mov eax,[eax]`; class name `VMT-0x20`, instsize `VMT-0x1C`, selfptr `VMT-0x40`.)

**The false premise that caused it**, quoted from the script's own docstring and now deleted:
*"CreateStrikeCA's callers are all melee-strike commands … never walls, so combat+0x4c is a valid
unit-or-null; the null-check covers the rest."* **A wall is a legal melee AND ranged target.**

**The fix** is `build_scripts/combatunitguard.py`, a shared cave at **`0x55849000`** (98 B, exclusive
reservation `0x55849000`–`0x558490FF`) with two entry points:

| entry | contract |
|---|---|
| `guard_unit` `0x55849000` | EAX = combat object → EAX = `[obj+0x4C]` iff `IsClass(obj, TCombatUnit)`, else 0. Nil in, 0 out. |
| `guard_hero` `0x55849040` | EAX = combat object → AL = 1 iff that strategic unit is a `THero`, else 0. |

Both clobber **EAX and flags only** — a caller's ECX/EDX/EBX/ESI/EDI/EBP all survive, which
`cave_melee` (live PIC anchor in EDI, attack in BL) and `cave_melee3` (strike record in EBX) need.
Position-independent: both classrefs come through a `call $+5`/`pop` anchor.

**Five sites carried the defect; all five are fixed.**

| cave | site | owner | reached by |
|---|---|---|---|
| `cave_melee` | `0x5580E0B7` | `build_assassin.py` | `CreateStrikeCA` — round attack / opportunity |
| `cave_melee3` | `0x5580E160` | `build_assassin.py` | `CalculateStrikes` — deliberate melee |
| `melee1` | `0x558129F3` | `build_magebane.py` | `CreateStrikeCA` |
| `melee3` | `0x55812A23` | `build_magebane.py` | `CalculateStrikes` |
| `ranged` | `0x55812A5D` | `build_magebane.py` | `CreateRangedAttackCA` |

Magebane had never been seen to crash only because no Magebane carrier had yet swung at a wall; its
`cave_count` then dereferences the garbage directly (`mov ebp,eax / mov ecx,[eax] / call [ecx+0x148]`).

**Why a helper call rather than an in-place byte splice.** `mov eax,[reg+0x4c]; test eax,eax;
je skip` is 7 bytes and `mov eax,<reg>; call helper` is also 7, so a surgical splice would have
fitted. It was not used because the brief — and CLAUDE.md's re-tuning rule — require the **source**
to stop being able to emit the broken bytes, so the cave *generators* were fixed and the bodies
regenerated whole. That is what makes the next paragraph's layout work necessary.

⭐ **Where the guard goes is a layout decision, not a style one.** In Assassin the call replaced the
whole hero test and both caves got *shorter*; they are nop-padded back to 106 B / 104 B so
`cave_asnreg`, the name literal and `cave_melee3` keep the addresses `build_trueseeing.py` /
`build_invis_penalty.py` document. In Magebane a `call` at each of the three sites costs **4 bytes
more** than the `mov eax,[reg+0x4C]` it replaces, which pushed the ranged block past
`build_shield.py`'s `RNG_TAIL` pin `0x55812A7B` — so the guard went into **`cave_count`** instead
(which now takes the combat object, not the strategic unit), making every site *shorter*, and
`cave_count`'s 14 bytes of alignment slack absorbed the 10 bytes it added. Not one address moved.
⚠ `build_shield.py` also asserts on magebane's **melee1 tail** `M1_TAIL = 0x55812A09` and aborts
entirely when it is wrong — the first pass shortened melee1 by one byte and bricked it. Both melee
blocks are now length-pinned (`M1_LEN_PIN = 46`, `M3_LEN_PIN = 48`).

**Sibling sweep of all mod cave space** (`0x5580B000`–`0x558E7918`, every `mov r32,[r32+0x4C]` plus
every `call @IsClass`), verdicts for the 20 surviving hits:

- **Correct already** — `IsClass(TCombatUnit)` precedes the read: `build_ranged_slayers.py`
  `0x5580E272`, `build_replaylog.py` `0x5580F22A`/`0x5580F28B`, `build_combatlog_dll.py`
  `0x558110FF`/`0x5581115E`/`0x558116B4`/`0x55811715`, `build_razebattle_tower.py` `0x5580D003`,
  `build_minddecay_oos.py` `0x55842023`/`36`/`4A`/`5E` (its cave *is* vanilla's own gate, relocated —
  the cave's first instruction is the `call @IsClass` vanilla made at `0x557F8623`, and AL survives
  the PIC prologue to the `test al,al` at `0x5584201F`).
- **Vanilla parity, no mod-introduced exposure** — `build_debuffcache.py` `0x5580F906`/`26`/`46`:
  vanilla `TWebCA.Execute` itself does an unguarded `mov edx,[ebx+0x4c]` at `0x5576A09C`, one
  instruction before the hook, and the Entangle twins the same. If a wall could reach those CAs,
  vanilla would already fault. Same for `build_turnundead_evilcommand.py` `0x5583216B`/`0x55832176`/
  `0x5583224B`, which replays `TTurnUndeadCA.Execute`'s own unguarded `[ebx+0x4c]` reads at
  `0x5576AC4F`/`0x5576AC5A` with EBP/EDI substituted.
- **Not object fields** — none (both `[ebp+0x4c]` hits above are on a saved-register object, not a
  stack frame; adjudicated as vanilla parity instead).
- **Unreferenced** — `0x5580C050`, a hand-authored cave with **no caller at all**: no `call`/`jmp`
  rel32 in CODE reaches it and the dword `0x5580C050` appears nowhere in the file. Dead code that
  happens to contain the pattern. Left alone; worth tracing if anyone ever revives that pocket.

**Revert.** `build_assassin.py` had no `--undo` at all; it now has two, both surgical, neither
touching a backup:
- `--undo-wallguard` rewrites the two caves with their exact pre-fix bodies and drops the shared
  guard **only if `build_magebane.py` no longer calls it**. Round-tripped 2026-09-11: apply → undo →
  apply returns the DLL to the identical SHA-1.
- `--undo` removes the whole feature (three hook byte-runs restored, four caves + the name literal
  zeroed) and **refuses while a downstream cave is spliced into either exit jump**, naming it. With
  invisibility and Magebane installed it refuses today, which is the correct answer.

`build_magebane.py --undo` is unchanged apart from also dropping the shared guard when nothing else
calls it.

⚠ Both scripts' snapshot gates were wrong and are fixed: `if not os.path.exists(BACKUP)` would have
minted a `.pre-assassin` / `.pre-magebane` **from the already-patched DLL**. Both now require every
hook site to still hold its vanilla byte-run.

**Failed approaches, kept because both are exactly the shape a future conditional-attack mod will
reach for first:**

- **Hooking only the global `CreateStrikeCA`.** Assassin fired correctly on attacks-of-opportunity
  and Round Attacks but **never on an ordinary deliberate melee attack** — deliberate melee simply
  does not route through the global builder at all. Diagnosed by tracing the actual call chain
  (`fcExecuteCombatCommand → TMeleeRound.Calculate → CalculateStrikes`) rather than guessing which
  builder was "the" melee path.
- **Hooking `CalculateUnitStrikes` as a second, "strategic twin".** This changed nothing observable
  — that function serves the opportunity/predictor evaluation, not the actual strike that lands, and
  patching it was reverted once the real deliberate-attack path (`CalculateStrikes`, not
  `CalculateUnitStrikes` — note the very similar names) was found.

**Ranged has a single builder, no twin**, which is why Phase 2 needed only one hook. Both
`TRangedAttackAbility.fcExecuteCombatCommand @0x5576EB70` and
`TBreathAbility.fcExecuteCombatCommand @0x5576F182` call `CreateRangedAttackCA @0x5576EAE4` once
**per shot** (the outer loop runs `GetAttackRepeatRA` times), so one hook at `0x5576EB34` — the
`push eax` of the already-computed damage byte, with the attack byte already pushed just before it
— covers ranged and breath together, and the bonus lands per shot. `CA+0x18 = ability+0xC` is a red
herring worth flagging: it looks like it could be the damage field but is actually the ability id,
read only by `TRangedAttackCA.Play` to pick the attack sound — don't bump it.

**Composes cleanly with the user's existing ranged reworks.** Marksmanship scaling and the
Cave/Depths −2 no-Night-Vision malus both live *upstream*, inside `GetAttackRA @0x5576E65C`'s own
cave, before `CreateRangedAttackCA` is ever called — so base, Marksmanship, the terrain malus and
the slayer bonuses all simply add in sequence with no interaction to manage.

---

## Drillmaster — per-stack XP aura (id `0xAB`)

**✅ CONFIRMED WORKING (2026-08-08, v4).** `build_scripts/build_drillmaster.py` — AoWEPACK.dpl
**and** `Release/Ability.pfs`, both with a surgical `--undo`.

A stack containing a Drillmaster grants **+1 XP per turn to every other unit in the stack, and the
effect stacks** — N Drillmasters give +N to everyone else. Drillmasters do not train each other
(trainers don't train each other) and heroes are excluded (they already have their own XP trickle
and would otherwise double-dip). Both choices are one-line changes if ever wanted otherwise; the
tally is uncapped but self-limiting (a stack holds at most 8 units, so the ceiling is +7/turn for a
lone trainee among seven Drillmasters).

**Built from two already-existing patterns, nothing new engine-side:** the per-turn hook is
`TArmy.NewTurn @0x5578F79C` (one call per army per turn — and an army *is* the stack); the stack
walk mirrors the Leadership aura's own (`count = [[army+8]+8]`, `items = [[army+8]+4]`, `unit =
[items + i*4]` — **the count lives on the list at `+8`, not on the army itself**, the standing trap
for iterating any engine list this way). The ability test uses the **item-aware** accessor pair
(`+0x144`/`+0x148`), not the self-only pair — so a Drillmaster *item* already works with no further
code, for free.

**Cave layout:** `cave_reg @0x55816000` (42 B) + name literal, `cave_turn @0x55816040` (173 B),
claimed from the free run starting `0x5581546D`. Registration repoints the *last* vanilla
`RegisterAbility` call in `RegisterPassiveAbilities` (`0x557BCF39`) — deliberately not the same call
Path of Sand already owns (`0x557BC9E9`); any third ability sharing this function needs yet another
free call site, and the script prints which are already taken. `TArmy.NewTurn`'s entry (6 bytes,
`53 8B D8 3A 53 12`) is replaced with a `jmp` to `cave_turn`, which re-executes the displaced
`push ebx; mov ebx,eax; cmp dl,[ebx+0x12]` **last**, immediately before jumping back, because the
resume point's `jne` consumes that comparison's flags — the cave has to reproduce the state the
jump destination expects, not just "do its thing and return".

**Category:** `herodlg_cats.py` sends every id it doesn't explicitly list to `DEFAULT_CAT` = Magic,
and the live table byte for `0xAB` reads 4 — Drillmaster needed no dialog-category work at all.

### Version history — three bugs found by playing it, kept as the reusable lessons

- **v1 — id `0xAA` collided, `Runtime error 217` before the main window.** Built on the strength of
  a documented "guaranteed safe" band that had gone stale the moment `0xAA` was claimed by another
  feature first. Fixed by adopting the dynamic `check_id_free()` procedure described in the general
  mechanics section — this is the origin of that procedure, now cloned into every later script.
- **v2 — `TArmy.NewTurn` is called once per PLAYER, not once per turn**, and the cave's first
  version did its work *above* the function's own `cmp dl,[army+0x12]` player-filter guard. Result:
  every unit in a Drillmaster stack gained +1 XP per player per turn — +3 a turn in a three-player
  game. Fixed by repeating the same comparison before scanning and re-executing it for the host
  function's own benefit afterwards. **Any cave hooking a per-object `NewTurn`/`NewDay` entry point
  should assume the same per-player shape and check for it explicitly** — it is not visible from the
  function's name.
- **v3 — the ability never appeared at hero level-up**, despite registering, being assignable, and
  granting XP correctly once assigned. This is the selection-mask trap described in the general
  mechanics section (`0x0137`, missing `astEditor`) — Drillmaster is where that trap was first
  decoded, from first principles, by reading the live RTTI enum.

Two things considered and rejected along the way: **`call $+5` as a PIC anchor** — covered in the
general mechanics section, this is where the trap was first caught (it would have zeroed the just-
replayed `RegisterAbility` call's rel32 instead of the intended anchor, a startup crash from
source that looks correct). **Testing hero-ness by VMT instance size** (`[VMT-0x1C]`: `0x48` for
`TUnit` vs `0x9C` for `THero`) — rebase-free and tempting, but rejected because a class's instance
size has already grown once elsewhere in this project's history (Copper Medal's `TUnitResource`),
so a size check is one refactor away from silently breaking; `IsClass` costs one delta-trick and
handles `TLeader` for free, at negligible extra cost.

---

## Magebane — enchantment-scaling ATK/DMG (id `0xAA`)

**🔨 APPLIED, UNTESTED (2026-08-29 re-tune; first applied 2026-07-30).**
`build_scripts/build_magebane.py`, backup `AoWEPACK.dpl.pre-magebane`. Cave
`0x55812900`–`0x55812AB4` (437 of a 512-byte reservation).

A unit with Magebane gains **+2 ATK and +2 DMG for every enchantment currently sustained on its
target** (re-graded 2026-08-24 from an original +1/+1, one knob covering both the DAM/HP doubling
and the 5% slope conversion's missed ATK half — the bonus is a *count*, not a raw immediate, so
neither conversion pass could see it automatically), stacking and uncapped by default. Covers
deliberate melee, retaliation, round/opportunity/ability strikes, and ranged + breath per shot.

### ⚠⚠ BOOBY TRAP — Magebane's ranged cave and Shield's ranged penalty share one tail jump

**Treat `build_magebane.py` as unsafe to touch in either direction — apply or undo — without
checking Shield's state first, and undo Shield before touching Magebane's ranged cave.** The two
features are chained: Magebane's ranged block sits between the ranged-slayers/invisibility chain
and the engine, and **Shield hooks the END of Magebane's own ranged cave**, replacing its tail `jmp`
with one into Shield's own sub-cave, which then resumes at the original address itself. The full
chain is `ranged slayers → invisibility → Magebane's ranged block → Shield → engine`. A version of
`build_magebane.py` that emits its old, unconditional stock tail (`jmp 0x5576EB39`) **silently
unlinks Shield's ranged penalty with no error anywhere** — `caves match: False` on an otherwise
healthy-looking Magebane state means *look at the tail jump, not the body*. This is exactly the
kind of coupling this project's own convention warns is the single most expensive thing to
rediscover, and it has already made the script briefly un-runnable in practice between 2026-08-26
(when Shield's chain was built) and 2026-08-29 (when the mitigation below landed).

**The mitigation actually shipped, 2026-08-29:** the script no longer hard-codes either tail. It
inspects the fixed byte range where Shield's ranged sub-cave would live
(`SHIELD_RANGED_CAVE = 0x558230D0`) and, if any byte there is non-zero (Shield installed), chains
into it; if the range reads all-zero (Shield `--undo`ne), it emits the plain stock tail back to the
engine instead (`ranged_tail()` in the script). This is a detection heuristic over a fixed memory
window, not a hard invariant enforced by anything else — treat a green `--verify` after any Magebane
apply as necessary, not sufficient, exactly per this project's standing rule that static
verification is not proof (a cave that ran cleanly at package init and passed every static check
still broke startup elsewhere in this project's history). **The direction the mitigation does *not*
cover is `--undo`**: Magebane's `--undo` zeroes its *entire* cave unconditionally, which — if
Shield is still installed and chained through it — leaves Shield's own sub-cave at `0x558230D0`
with nothing calling it any more. This is silent, not a crash: Shield's ranged penalty simply stops
firing.

**The standing safe procedure, regardless of which direction you need:** undo Shield
(`build_shield.py --undo`) before applying, re-tuning, or undoing Magebane's ranged cave; re-apply
Shield afterwards if it should stay installed. `build_shield.py`'s own retune path re-detects a
moved Magebane sub-cave and re-points into it rather than aborting, so re-applying Shield after
Magebane is safe. Two pinned addresses make the coupling brittle in a way worth knowing about even
with the mitigation in place: `RNG_TAIL_PIN = 0x55812A7B` is the exact address `build_shield.py`
hard-codes as the 5-byte site it rewrites, so Magebane's own ranged block is padded to make its tail
land exactly there on every rebuild, with a hard error if it ever cannot; and `build_shield.py`'s
own retired-melee-site guard checks one of Magebane's melee tail addresses by value, so a future
Magebane re-tune that moves that tail must be cross-checked against Shield's script too, not just
verified in isolation.

### What counts as an "enchantment"

Exactly the abilities a unit carries whose class is `TUnitEnchantmentAbility` — the class that
creates a real `TEnchantment` object with an **owning player**, an **upkeep**, and a **dispel**
path (i.e. a sustained magical effect a caster pays for and Dispel Magic can strip). This is *not*
the same grouping as buff-vs-debuff or duration: `TDurationAbility` (Burning, Panicked, Poisoned,
Cursed, Vertigo, Crusader) is just a timer with no owner and never counts, even though some of those
are conventionally "magical". **Excluded by design despite technically qualifying:** Slow `0x84`,
Entangled `0x5E`, Frozen `0x5F`, Turned Undead `0x22` — enemy crowd control on the Magebane unit's
own target should not feed the Magebane unit's own damage. **Summoned `0x9B` counts, deliberately**
— it is a permanent `TUnitEnchantmentAbility` on every summoned creature (applied by
`TSummonSpellTE.Process`), so Magebane gets a bonus against summons "for free" via the same loop
that counts Bless or Haste.

`cave_count @0x55812920` mirrors `TAbstractUnit.RegisterEnchantments @0x5577F29C` exactly: walk the
global ability-type list (`[[HSSet+0x80]+0x1C]`), keep only `IsClass(ability, TUnitEnchantmentAbility)`
entries not on the exclusion list, and count those the item-aware `GetAbilityEnabled` confirms are
active on the target. The loop is O(all registered abilities) with two calls each — roughly 170
iterations — but only runs once the *attacker* is confirmed to have Magebane, so every other unit in
the game pays nothing.

### Injection — chained onto three existing caves, not new hook sites

Rather than rewrite the strike-creation bodies that Assassin/ranged-slayers/invisibility already own,
this feature repoints **each of those caves' final exit jump** into a small Magebane block that does
its work and then jumps to the original return address — 4 bytes of rel32 per site:

| site | exit jmp | returns to |
|---|---|---|
| `CreateStrikeCA` (round/opportunity/ability strikes) | `0x5580E399` | `0x557666CF` |
| `TMeleeRound.CalculateStrikes` (deliberate + retaliation) | `0x5580E3D9` | `0x55767C89` |
| `CreateRangedAttackCA` (ranged + breath, per shot) | `0x5580E298` | `0x5576EB39` (see the booby trap above) |

**⚠ Cross-script coupling, independent of the Shield trap above:** all three exit jumps live *inside
caves owned by other scripts* (`build_assassin.py`, `build_ranged_slayers.py`,
`build_invis_penalty.py`). **Re-running any of those three rewrites its own cave and silently drops
the Magebane chain** — `build_magebane.py --verify` reports the state of all three (plus the Shield
link) in one line; re-run `build_magebane.py --apply` after any of the other three to restore it.
Register liveness at each exit was read from the **live** binary, not any design doc: melee1/melee3
leave `EAX`/`ECX`/`EDX` dead at the resume point, but the ranged exit does not (`0x5576EB39` is
`call [edx+0xB8]`), so that block saves and restores `EAX`/`EDX` around its work and its three pushes
shift the two argument slots to `[esp+12]`/`[esp+16]`.

### Registration and the open id-risk this feature is the decisive test of

Hooks `0x557BCF6E`, the **last** vanilla `RegisterAbility` call in `RegisterPassiveAbilities`
(selection mask `0x37`, the same Path of Sand uses, confirmed to make an ability listable in the
editor). **Id `0xAA`** was the first free id above vanilla's own maximum (Dark Gift `0xA9`) at the
time this shipped; a third-party report of a `Localize.dpl` crash for ids above `0xA9` on a
different modder's build was unresolved when Magebane applied and remains so — both possible
failure modes (a duplicate-id assert, or the reported Localize crash) are loud and immediate at
startup, so simply launching the game once is the decisive test for this specific risk. If either
fires, `MAGEBANE_ID` is a top-of-script constant; change it to a verified free id and re-run — the
script rewrites its own cave in place, no revert needed for a re-tune. **The icon will be blank**,
expected for any brand-new id with no ILB entry.

### Summoned is worth +5/+5 on its own — a top-up, not a separate arm

User ruling, 2026-08-29: a target with Summoned should take **+5/+5** total from Magebane, not the
ordinary +2/+2. Implemented as a top-up rather than a duplicate code path, in `cave_count`'s tail:
after the ordinary count is multiplied by the per-enchantment bonus, a second, independent
`GetAbilityEnabled(target, 0x9B)` check adds the *difference* (`SUMMONED_BONUS − BONUS_PER = 3`) on
top. Because Summoned is *also* still counted by the ordinary loop, a bare summon with no other
enchantment reads exactly **+5/+5** (2 from the ordinary count, +3 top-up) and a hasted summon reads
**+7/+7** (5, plus one further ordinary +2 for Haste) — the arithmetic composes correctly without
double-applying. Moving the multiply itself from the three strike blocks into `cave_count` was
incidental to this change but is worth keeping in mind as the reason the cave sizes shifted: all
three strike sites now share one copy of the arithmetic and cannot drift apart from each other.

### Description text

`Ability.pfs` record 180 (id `0xAA + 10`), **🔨 APPLIED, UNTESTED (2026-08-29)**,
`build_scripts/build_magebane_desc.py` (backup `Release/Ability.pfs.pre-magebanedesc`, byte-exact
`--undo`): *"+2/2 ATK/DAM against units per enchantment they have, and +5/5 ATK/DAM against summoned
units"*. This could not go through the shared text-rewrite tool (`build_pfs_typos.py`), because that
tool only *replaces* text in a tag that already exists, and Magebane's record — as DevEd created it
— had no tag 5 at all (only 6/7/8/9). Adding a field that did not previously exist means growing the
record's directory by one small entry and appending the new u32-prefixed string to the payload,
which the description-writer script does directly, reusing (not reimplementing)
`build_pfs_typos.py`'s own field-layout and CRC-repair helpers. **Design points worth reusing for
any other field being added, not just edited, to a `.pfs` record:** append the new bytes at the very
end of the payload so every existing field keeps its offset unchanged; the small-directory-entry
offset is a single byte, so the new field's offset and every later field's offset must be checked
against that ceiling, not truncated; and the record's trailing 4-byte CRC must be stripped before any
"nothing else changed" comparison, or the CRC repair itself reads as unexplained collateral damage.

---

## Caster Cost abilities — Evoker / Conjurer / Enchanter / Ritualist (`0xAC`–`0xAF`)

**✅ CONFIRMED WORKING (2026-08-27), validated in-game by the user.**
`build_scripts/build_caster_cost.py`. Each ability **cuts the initial casting cost of one spell
family by 40%** (×0.6, `imul ebx,ebx,0x999A / shr ebx,16` = ⌊3x/5⌋ exactly for x < 32768;
owner ruling 2026-09-25, was `shr ebx,1` = 50%; 🔨 APPLIED, UNTESTED — in-game: a 60-mana
Conjurer spell costs 36, a 25-mana one 15) and does nothing else (Ritualist also speeds altars since 2026-11-21: "Ritualist speeds altars" below) — no damage change, no upkeep change, no research-cost change, no
icon, no level table, no per-owner data record (all four are plain bit-only passives).

| ability | id | family (spell classes) | count | intended cost (cave) | **live cost** (`Ability.pfs` tag 6) |
|---|---|---|---|---|---|
| Evoker | `0xAC` | `TCombatSpell` | 30 | 20 | **20** |
| Conjurer | `0xAD` | `TSummonSpell` | 13 | 40 | **40** |
| Enchanter | `0xAE` | `TUnitSpell` | 18 | 40 | **30** ⚠ |
| Ritualist | `0xAF` | `TGlobalEnchantmentSpell` | 12 | 40 | **30** ⚠ |

The family column above is the original class seed. Since 2026-09-25 the family is per-spell data
authored in AoWzEd (Settings > Spells > Caster), and the owner has assigned every spell. The
manual's spell cards show it as a "Caster" row. Evoker was
originally scoped as a spell-*damage* ability; the user rescoped all four to cost-only on
2026-08-26, before anything but the classification research had been built.

### Families are data, and the wallet (🔨 APPLIED, UNTESTED 2026-09-25)

**Family = data.** `build_spell_family.py` streams a new `Spells.pfs` byte tag `0x12` into spell
byte `+0x23` (alignment padding; `TSpell` instance size `0x34`, no method of the 117 classes
touches it): 0 none, 1 Evoker, 2 Conjurer, 3 Enchanter, 4 Ritualist, ability `0xAB + family`.
- Hook: `TSpell.ReadWrite` tail `0x557792BB` (8 B, `lea edx,[ebx+0x21]; mov ecx,0x11`) → `cave_rw`
  `0x5584D2C0` (34 B), which replays tag `0x11` and streams tag `0x12` through the same
  `[stream+0x30]` = `rwByte` (`TEReadStorageStream` VMT, `0x55510F44`). Shared by game load and
  editor save. A record without the tag loads **0** (`rwByte`'s not-found arm zeroes the byte).
- Data: all 109 records seeded from the class rule below — **31 Evoker (incl. Embrittle 109, a
  `TSlow` instance), 13 Conjurer, 18 Enchanter, 12 Ritualist, 35 none**. Wide entry appended after
  tag `0x11`, 9 B per record, file 80 475 → 81 456 B. `--apply` only adds a missing tag, never
  overwrites an authored one. Snapshot `<game dir>\backups\Spells.pfs.pre-spellfamily`.
- Classifier: `build_caster_cost.py`'s `cave_cost` (`0x55820800`) rewritten in place to
  `movzx edx,byte [esi+0x23]; dec edx; cmp edx,3; ja skip; add edx,0xAC; call [ecx+0x148]` —
  51 B inside the pinned 120-B slot, so `cave_floor`..`cave_reg` do not move. `--classic --apply`
  restores the class test.
- **Order:** `build_spell_family.py --apply` before the data classifier (the classifier's
  `--apply` aborts otherwise); `build_caster_cost.py --classic --apply` before
  `build_spell_family.py --undo` (which aborts otherwise).

**Wallet.** `build_caster_wallet.py` turns a cost equal to `[spell+0x14]` into
`CastingMana(hero, spell)` at `THero.CanCastSpellInstantly` `0x5578964A`, the hero branch of
`TSpell.CastingDone` `0x557794D6` and of `TSpell.CombatCastingDone` `0x55779517` (caves
`0x5584D300` 78 B / `0x5584D360` 28 B / `0x5584D3A0` 30 B). Exact, not `min()`, so the ×1.5
opposed-sphere surcharge now reaches instant casts. Full table in `04-spells-modded.md` (sphere
Mastery coupling section).

**In-game checklist:**
1. Fire Mastery hero, Cloud of Ashes, 4–5 casting points left: the spell now casts (it used to
   start and do nothing).
2. Opposed Mastery (e.g. Water Mastery hero casting a Fire spell instantly): the ×1.5 cost is
   charged, and matches the spellbook.
3. Evoker hero in tactical combat with casting points below a combat spell's raw cost but at or
   above the discounted (×0.6) cost: the spell is offered and casts.
4. Conjurer on a summon and Ritualist on a global enchantment: discount unchanged from before.
5. Launch `AoWzEd.exe`, save the spell set, and check every spell's family survives the round trip.

### The class rule — the seed of tag `0x12`, and `--classic`; a rebase-invariant idiom worth reusing anywhere a spell/ability's class matters

All four families are identified by a **VMT slot difference**, which needs no PIC anchor at all
because the load-address delta cancels out of the subtraction: `[VMT+0x6C] − [VMT+0x18]`, where
`VMT+0x18` is `TSpell.ReadWrite @0x55779234`, un-overridden across the entire 117-class spell
subtree (verified: exactly one distinct value across all of them). Constants: Summon
`0x0006B27C`, Global enchantment `0x000767E0`, Unit spell `0x00001FF4`, Combat (pre-filter, shared
with the never-registered abstract `TSpell` base) `0x00000120`, confirmed exclusively as combat by a
second slot difference `[VMT+0x80] − [VMT+0x18] == 0x0007E034`. The four branches are structurally
disjoint siblings directly under `TSpell` in a single-inheritance hierarchy, so no spell can match
two of them and the cave's test order cannot misclassify. **Do not use** any of: `[spell+0x22]==2`
(that is `stGlobal`, shared by 60 of 108 spells, not "global enchantment" — and on the companion
`*TE` classes the same offset is a hex map coordinate, not this field at all); `[spell+0x3C]==0`
(the "instantaneous" filter an earlier study proposed — it is simply the common default,
`TCombatSpell.Create` writes 0 there for every combat spell); instance size (unique inside the
subtree but not file-wide — 45 DLL-wide classes share the combat-spell instance size); or
`System.@IsClass` with a classref (needs a new `.reloc` entry or a much longer parent walk for no
benefit over the slot-difference test).

### The cost cave — two hooks, and why a floor cannot live in the prologue

**The one correction worth internalising from this feature, reusable anywhere a value needs a floor
applied downstream of another feature's own cave:** a floor enforced where the value first enters
the function does **not** survive the function if something else rescales it afterwards. Here,
`THero.CastingMana`'s entry hands control to `build_mastery_cost.py`'s own cave, which rescales the
cost by ×0.75 or ×1.5 and *then* jumps to the shared vanilla epilogue at `0x55789510`. A floor
applied at entry would already be baked into the pre-rescale value; `(1×3)>>2 = 0` still happens
downstream regardless. **So the floor hooks the function's single, five-byte, three-arrival
epilogue instead** (`0x55789510`: `mov eax,ebx; pop esi; pop ebx; ret` — confirmed the *only*
convergence point in the whole function via a full-file scan for anything branching into it), fully
orthogonal to the mastery cave: either feature can be undone without breaking the other, because
neither one's verify-before-write touches the other's bytes.

**HOOK 1** — the function's 7-byte entry (`0x557894EC`) — classifies the spell (see above), and, for
a matching family, queries the item-aware `GetAbilityEnabled` (VMT `+0x148`, per the general
mechanics section) exactly once and applies the discount (×0.6 since 2026-09-25), applying **no floor here on
purpose**. **HOOK 2** — the shared epilogue (`0x55789510`) — enforces the floor: cost 0 stays 0 only
if the spell's *base* cost was genuinely 0 (`Flaming Arrow`, id 123, is the one spell in the game
with no `Spells.pfs` mana-cost tag at all — an unconditional floor would turn its intentional free
cast into a nerf), otherwise any nonzero base cost that rounds down to 0 is floored to 1. **A zero
cost reaching the caller is not harmless**: `THero.CastingDone` then subtracts 0 from both mana and
casting points, i.e. genuinely unlimited casting, not merely a display of 0.

### Registration

Splices `0x557BCF04` (the highest still-free `RegisterAbility` call in the window used by every
feature in this file), replaying the displaced call, then registering all four abilities in one
cave using the general recipe — four repeats of the per-ability block, each **recomputing its own
PIC anchor** (see the general mechanics section's warning about why one shared anchor across
multiple registrations is unsafe). Mask `0x03FF` on all four.

### The wallet bug — a genuine pre-existing vanilla defect this feature's investigation surfaced and fixed

`THero.CastSpell` takes an **instant-cast** branch whenever `CastingMana ≤` the caster's casting
points. On that branch, three spell-family `Activate`/`Process` sites (`TSummonSpell.Activate
@0x557E44F8`, `TGlobalEnchantmentSpell.Activate @0x557EFA7C`, `TSummonSpellTE.Process
@0x557E4353`) re-read the spell's cost **raw**, from `[spell+0x14]`, instead of calling
`CastingMana` — skipping not just this feature's discount but vanilla's own sphere-Mastery ×2
penalty too (`GetSphereManaDoubled @0x5577E230` has exactly one code caller in the whole DLL, and it
is inside `CastingMana`). **This is original 1999 behaviour, proven vanilla**: all three sites are
byte-identical between the live DLL and the pristine backup.

**Why a 27-year-old bug never surfaced until a discount was added, and why the direction of the
modifier is what decides whether a gate/re-check mismatch is invisible or fatal — a generally
reusable diagnostic:** `TSpellTE.Validate` independently re-checks the same **raw** cost against the
same casting-points budget. Vanilla's ×2 penalty makes the *instant-branch* gate **stricter** than
that re-check (`2R ≤ P` implies `R ≤ P`), so the re-check can never fail — the only symptom is a
silently under-charged penalty on a handful of cheap summons, invisible unless someone is counting
mana closely. **A ×0.5 discount pushes the same gate the other way**, opening a band `D ≤ P < R`
where the instant branch is entered, the spell is accepted, and the independent raw re-check then
**rejects it** — the caster is charged nothing and nothing happens, with no error of any kind. At
casting level 5 (the top of the 10/20/40/60/90 ladder) this was not a corner case: 3 of 13 summons
and 4 of 12 global enchantments would have done nothing at all, including Summon Gold Dragon,
Summon Black Dragon, Craft Aether Barge, Enchanted Roads, Hatred, Power Leak and Spell Ward.
**Fixed with three sites** (two caves at the `Activate` calls, one pure in-place instruction
substitution at `TSummonSpellTE.Process` swapping a raw-field read for a use of the already-computed
discounted value) — all `.reloc`-free, all verified byte-identical to pristine before patching. User
sign-off, 2026-08-26: the fix also means `build_mastery_cost.py`'s own multiplier now reaches
instantly-cast summons and global enchantments for the first time, which is a real cost increase on
the opposed-sphere case as well as a real decrease on the matching-sphere one — a deliberate,
signed-off side effect, not a bug.

Water Mastery's raw charge (`TWaterMastery.ExecuteTE @0x557F0A88`) and Cosmagic Scrying's raw TE
cost (`0x557E85F9`) are closed by the wallet above (2026-09-25).

### Verified without the game, and the follow-ups that remain after confirmation

All six touched windows were `.reloc`-free and byte-identical to vanilla pre-patch; the diff against
the pre-apply backup was exactly the six sites plus one contiguous cave block, nothing else in the
2.7 MB file. `--undo` → `--apply` round-trips byte-exact by hash. `check_ids_free` on the patched
file reports no clash for `0xAC`–`0xAF`.

The cards (`Ability.pfs` records 182–185, tag 5) read "Cuts 40% off the cost of …"
(`build_pfs_typos.py`, 2026-10-20; the owner's DevEd text said "Halves"). One non-blocking
follow-up remains open: **Enchanter/Ritualist read a live level-up cost of 30, not the 40 the
design intended** (see the table above) — a DevEd edit, not a script bug, since the cave cannot set
it (per the general level-up-cost section). **A fifth ability, `0xB0`, appeared in the registry mid-way through this feature's own
build session, registered by unrelated concurrent work** — it turned out to be Shield (see the
Magebane section above for the cave it shares); noted here only because it is a concrete
demonstration of why the id-freshness procedure in the general mechanics section has to be run on
every single invocation, not cached from a prior session.

---

## Copper Medal — third unit rank, and a fourth ability-owner slot

Two independently-tracked pieces under one script, `build_scripts/build_copper_medal.py`
(AoWEPACK.dpl + `Images/*Combat.ILB`, plus `AoWDevEd.exe` for the ability-owner half): the rank
ladder/stat-bonus/icon (**✅ CONFIRMED WORKING, 2026-07-30**) and a genuinely new ability-mechanics
feature, a **fourth per-unit ability-owner slot** so Copper can grant its own bonus-ability set the
way Silver and Gold already do (**🔨 APPLIED, UNTESTED, 2026-07-30**). This section covers the
ability-mechanics half in depth and the ladder only as necessary context; the full stat-table
history and the icon art pipeline belong to the combat-maths / UI files.

Units rank None → Copper (1) → Silver (2) → Gold (3), inserted below the pre-existing Silver/Gold.
**Ladder:** copper = tier×2, silver = tier×6, gold = tier×15 XP; **all three ranks grant the same
flat +1 ATK / +1 RES** (Gold's old +2 is gone). Rank is *derived* from the XP byte on every call
(`TUnit.GetRank`), never cached or serialised, so old saves load unchanged and simply re-derive a
(possibly lower) medal against the new thresholds.

### The fourth ability-owner slot — what made it cheap, and the one blocker

Silver and Gold's bonus abilities are already per-unit data: `Unitres.pfs` tags `0x1E`/`0x1F`,
loaded into two of `TUnitResource`'s contiguous ability-owner slots at `type+0x38 + i*4`. Three
things made a fourth slot cheap rather than a rewrite: the **editor already indexes owners
generically** (`AoWDevEd.exe 0x00410F40` does `eax = [resource + tabIndex*4 + 0x38]` — not hard-coded
to three tabs, so adding a fourth DFM tab is enough for the editor side); `Unitres.pfs` tag `0x20`
was free (highest tag in use across all 180 unit records was `0x1F`); and the DLL's grant/create/
destroy loops are plain counted loops (`do {...} while (count != 3)`), not unrolled code, so raising
one loop bound in three places was the entire code-side change.

**The one real blocker:** the fourth contiguous slot (`type+0x44`) was already occupied — by the
**transport-capacity byte** (`Unitres.pfs` tag `0x18`). Confirmed by data (only 11 of 180 units carry
tag `0x18`, all transports) and by an exhaustive reference sweep
(`re_tools/fieldrefs.py`, written for this and validated against a field known to be read): capacity
is touched in exactly **three** places total, across both binaries — the accessor
`TUnitResource.GetTransportCapacity @0x55784D24` (`mov dl,[ebx+0x44]`), `TUnitResource.ReadWrite`'s
tag-`0x18` handler (`lea edx,[edi+0x44]`), and one `AoWDevEd.exe` spin-control write
(`mov [esi+0x44],al`) — and every one of the accessor's ten call-site xrefs goes through the
accessor, never the raw field. **Resolved by moving transport capacity to `type+0x32`**, a 6-byte
gap in `TUnitResource` (instance size `0x54`) that no pfs tag maps to and the constructor never
initialises — freeing `+0x44` for the fourth owner slot with the `.pfs` format for capacity
completely unchanged (still tag `0x18`, just a different in-memory offset).

⚠ **`ImageLib.TCustomImageLibrary.Get` has no bounds check** — worth stating plainly since it means
the copper medal's new icon (id 8, a disc-only recolour of Silver's id-5 sprite) was not cosmetic
polish but a correctness requirement: pointing the painter at an absent image id reads straight past
the image table.

### ⚠ Slot order IS rank order — the bug this got wrong once, and why it looked fine at first

Both the grant loops and the editor index owners as `[unitres + rank*4 + 0x38]`, so the four slots
must read, in order, base / copper / silver / gold. **The first build appended copper at the far
end (`+0x44`) instead and left silver/gold where they already were.** This compiles, applies, and
*looks* correct — but shifts every rank's data by one slot: in the editor, the Copper tab listed
Silver's abilities, Silver listed Gold's, and Gold was empty; in-game a copper-medal unit would have
received silver's ability set. Caught by the user in the editor before it ever reached a save file.
**Fixed by moving silver's serialisation offset to `+0x40`** (a one-byte change) so the layout
becomes base `+0x38` / copper `+0x3C` (new) / silver `+0x40` / gold `+0x44`, with the script now
deriving every offset from one ordered table and asserting rank order on every run so the two
representations (grant-loop cave, editor tab index) cannot drift apart again. Existing
`Unitres.pfs` data needed no migration: tag `0x1E` still means silver and `0x1F` still means gold —
only the in-memory slot each lands in changed.

**⚠ VA-to-file-offset is per PE *section*, not a single project-wide constant — the trap that caught
the very first build attempt on this feature.** `AoWEPACK.dpl` CODE resolves as `file_offset +
0x55700C00`, but the rank stat-bonus tables patched here are in **DATA**, which resolves as
`file_offset + 0x55701200` — a 0x600 difference. Using the CODE delta on a DATA address reads
0x600 bytes past the intended table; verify-before-write caught it immediately, but any future
script touching a DATA-section address (the rank stat tables and everything past them) must resolve
it through the PE section table, never assume one blanket delta for the whole file.

**Editor DFM constraint, reusable for any future dialog change:** the `TUNITRESOURCEEDITFORM`
resource is packed with zero padding against its neighbour, so the new fourth tab's caption had to
be paid for from *inside the same form* — found by deleting one now-redundant explicit
`TabOrder = 0` property (the control is already first in creation order, so the property was a
no-op) rather than by any resource-directory surgery.

### In-game checklist (this half only — the ladder/stat/icon half is already confirmed)

1. Add an ability under the new Copper tab in DevEd, save, reopen — confirm it persisted; then
   in-game confirm a copper-medal unit gains it and a rank-0 unit does not.
2. **Verify transport capacity survived the `+0x44` → `+0x32` move** — check a Galley (4) / Carrack
   (7) / Giant Frog (1) in the editor, and that a transport still carries the right capacity in-game.
   This is the one thing the field move could plausibly have broken.
3. Sanity-check that dropping `AbilityRankTabs.TabOrder` did not disturb keyboard tab order on the
   unit-resource form (expected: no change).

---

## Heroic medal and heroic choices (2026-10-20)

Owner's design: a fifth medal, **Heroic**, at twice gold's experience (tier×30), bluish-violet, with
its own stat totals in place of gold's — ATK +4, DEF +2, DAM +3, RES +4, HP +10, MV +4, every heroic
unit — and no medal abilities beyond gold's. A heroic unit takes **one of its type's options** — up to three per
unit type, each up to three abilities (a multi-level ability counts once) plus six signed stat deltas
(−10..+10). The prompt can be dismissed and reopens from the event log until an option is taken; the
AI picks uniformly at random; units placed on the map already heroic are offered it on day 1. The
docstrings of the four scripts hold every address, cave and undo; `build_scripts/heroicchoice.py` is
the one layout definition.

- **Heroic is not a rank.** `GetRank` stays 0..3, so the stat tables, the medal ability grants,
  `build_medal_hpmv.py` and the Arena all treat a heroic unit as gold; `build_heroicchoice.py` adds
  the difference between heroic's totals (`HEROIC_TOTALS`) and gold's, reading gold's at run time
  (the stat tables' entry 3; 3 × `build_medal_hpmv.py`'s per-rank multipliers), so re-tuning either
  medal script keeps the totals. `TUnit.SetExperience` calls `Changed` after every XP change, so the
  ATK/DEF/RES/DAM part lands as the unit crosses tier×30. `build_copper_medal.py`
  (`HEROIC = 30`, a re-tune in place) draws image id 9 for it and makes `GetNextRankExperience`
  count on to tier×30 at gold; **"heroic" everywhere else is `GetNextRankExperience == 0`**, so
  the ladder has one definition.
- **Data** (`build_heroicchoice_data.py`): `TUnitResource` grows `0x54 → 0x74` (nothing inherits
  it); three option owners at `+0x54/+0x58/+0x5C`, deltas at `+0x60..+0x71`, `Unitres.pfs` tags
  `0x21..0x35`, written only for types that have options, cleared before every read (Assign/Copy
  stream through ReadWrite, so an Assign of a type without options must not keep stale ones).
- **Editor** (`build_deved_heroicchoice.py`): Heroic 1/2/3 tabs added to the Rank Abilities strip
  at runtime; the four `[res + tab*4 + 0x38]` lookups resolve tabs 4–6 to the option owners, so the
  same Edit button and Ability Editor work unchanged; six stat spinners beside the list; the Ability
  Editor's Add refuses a fourth distinct ability while it is open for a Heroic tab.
- **Editor readout** (`build_deved_powerlevel.py`, 2026-12-13, the owner's request): on each Heroic
  tab a label under the spinners, "Powerlevel: 4.25", the option's worth by
  `14-ability-ratings.md` in whole twenty-fourths of a point, worked out again on every fill, on a
  spinner change and on the Ability Editor's return. A readout only: nothing is saved with the unit
  and the game does not read it. The script's table is read back against the ratings file on every
  run, and `--apply` refuses while they differ. `08-editor.md` §26. 2026-12-14: the first build
  raised C000001D on opening a unit (its hook had taken the tab fill's tail); fixed and the open
  path proved in a hidden copy, and the readout seen working there the same day: right figures on
  four units, the label hiding on None, the refresh on a spinner change and on the Ability Editor's
  return. Its paint was not captured (no pixel capture in that harness).
- **Unit state**: `TUnit +0x3F` (vanilla's dead byte) — option taken in bits 0–1, "announced" in
  bit 7 — saved as tag `0x24` from inside the vanilla `TUnit.ReadWrite` body.
- **Rules** (`build_heroicchoice.py`, DLL): at the owner's `NewTurn` a pending unit with one option
  is granted it; an AI owner draws `TAoWHSMap.Random(map, n)` (P1 SYNCED DRAW, `RNG_SITE
  0x558B14C4`); a human owner gets a `THeroUpgradeEventLog` marked `0xFF/0xFF` in its old/new level
  bytes, in its own logbook only, re-added quietly when the log trims it after three days. The pick
  travels as `THeroUpgradeTE` with `+0x15` = the option; its `Execute` has a unit branch that checks
  owner, alive, still pending and option present, then grants the bundle (`UpdateDefaultAbilities` +
  the Leadership-aura formation refresh), recomputes caches, and re-clamps current HP and moves.
  Stat deltas are read live from the unit type: ATK/DEF/RES/DAM into `TUnit.Changed`'s modifier
  cache (with the heroic bonus), HP and MV after their getters (heroic bonus + delta, then floor 1,
  ceilings 100 and 127, only when either moved the value). Day 1's ability rebuild
  re-grants a taken option.
- **Window** (`build_heroicchoice.py`, exe): a clone of `TPartyJoinDlg` that keeps the donor's class
  name, so it loads the donor's own DFM — no resource added — with its own method table. The
  marked event is routed there by retargeting `TheMapExecuteEventLog`'s `call THeroUpgradeDlg.Setup`
  at `0x0044F1F3`. The buttons are the options in order (two options: Left and Right); Close and
  Esc defer. Since 2026-11-01 (owner: icons and numbers for stats, words only for abilities, rows
  like the level-up dialog's) each option is a column above its button, painted in the donor's
  `U1PreDraw` on the unit-strip frames U1–U3: the level-up lists' striped texture (GenericT 19), one
  ability name per 17-px row, then each non-zero delta as its stat icon and a signed number, three
  to a row. The dialog is 303 high (vanilla 270), fixed, so a re-open while it is up never resizes
  it; the memo and U4–U8 are hidden. ⚠ The donor's own painters call the event's `vmt+0x78`,
  which on `THeroUpgradeEventLog` is the class-name text: the clone's face painter joins the
  donor's body after that call. ⚠ `TInterfaceIL.DrawILT` is not imported by the exe; the cave
  reaches it from the `TInterfaceIL` class import plus the fixed distance between the two
  `aowInt.dpl` exports (asserted by the script).
- **Authored data — Spell Casting option** (`build_heroic_spellcasting.py`, `Unitres.pfs` only,
  owner's rule 2026-10-20): every unit type with Spell Casting has option 1 = Spell Casting one level
  above its own (32 types; the Charlatan's was the owner's). Left empty at the cap of 5: Yaka Avatar,
  Undead Reaper, Aether Barge. `--undo` empties only a Spell-Casting-only option 1 and never touches
  the Charlatan.
- **Authored data — the other options** (`build_heroic_options.py`, `Unitres.pfs` only): one table
  for every race, applied race by race with `--only <ids>` when the owner says so. Humans (ids 1–10)
  applied 2026-10-30 and then edited by the owner, whose edits define the design standard
  (`13-heroic-options-standard.md`). Azracs (ids 18–30, 274) redrafted to that standard and applied
  2026-10-30 for the owner to edit. Lizardmen (ids 54–66) redrafted and applied 2026-12-10 at his
  word, with their gold-medal additions (below). The same day the Azrac Javelineer's option 3 went
  from Parry + Shield to Assassin + Marksmanship 6 and the Lizardman Javelineer's from Poison
  Strike + Parry (DEF +1) to Marksmanship 8 (owner: a javelin neither parries nor is a shield):
  `--undo --only 28,66` with the old rows, then `--apply` with the new. Undead (ids 198–206, 220,
  248, 249) redrafted and applied the same day; no Lucky for them (owner: too positive for the
  already dead), Reforming Flesh carries "will not stay down". On 2026-12-11 the owner asked for
  every remaining empty slot to be filled without per-race drafts: the Frostlings, Elves,
  Halflings, Dwarves, Highmen, Dark Elves, Orcs and Goblins, the Independents, the war machines and
  the ships were redrafted to the standard and applied (127 types, 339 slots), and the Gold and
  Black Dragons got their Spell Casting 3 option 1, which they lacked because they gained Spell
  Casting after that rule was applied. A machine or ship without Strike (Battering Ram, Plated
  Ram, Drill, Builder, Supply Caravan, Cog) has two options, Razor Plate with DEF +2 MV −4 and
  Lucky with MV +4, as the Turtle Ram; those 8 third slots, the two rams' included, are the only
  empty ones left. Dispel Magic and Leadership are in no option: their sub-records use their own
  data classes (`0x202CD`, `0x202CE`), which the script does not write. Only empty slots are filled;
  the owner's own options stay.
- **Rebalance against the ratings** (`build_heroic_rebalance.py`, `Unitres.pfs` only; the owner's
  review from 2026-12-12, race by race at his word). `14-ability-ratings.md` is the weighing scales.
  `build_heroic_options.py` fills empty slots only, so a change to a filled slot goes through this
  script: its table holds, per slot, what it held at the owner's approval (BEFORE, the guard) and
  what it is to hold (AFTER). The guard is by content — the (ability, level) set and the six deltas,
  read back from the file — never by bytes: AoWzEd re-saves an owner that holds Mirror Image or
  Thaumaturgy levels with the level record's tag above `0x7F` as a wide directory entry, where
  `owner_bytes` writes it small (23 slots by 2026-12-13; the engine reads both). A slot edited since
  the approval is reported and left alone. `--undo` is the same guard reversed, and byte exact: an
  owner the editor had saved is restored in its form (`EDITOR_SAVED`). A new content passes
  `build_heroic_options.py`'s writer rules first, and that script's `OPTIONS` rows are kept equal to
  AFTER, so it reads a rebalanced slot as its own. **Goblins (ids 180–189), applied 2026-12-13:**
  13 of the race's 30 options change, 17 stay. Spearman: Monster Slaying DAM +1 (HP +4 off); Parry
  DEF +1 (was bare armour); Assassin + Fearless (Rally out — owner 2026-12-12: not appropriate,
  "something like assassin instead"). Darter: Assassin + Marksmanship 5 (was 6; it reaches IV in its
  Always set). Shaman: Smoky Haze + Thaumaturgy 3, DEF +1 (was Mantle of Gloom, RES +1); Rally +
  Lucky without the RES. Wolf Rider: Poison Strike + Skirmisher. Troll: Lifestealing ATK +1;
  Marksmanship 6 (was Extra Shots with its malus). Karagh: Lifestealing alone; Magic Protection +
  Mental Discipline, DEF +1 (was RES +2). Big Beetle: Razor Plate, DEF +2, MV −4 (was bare armour).
  Butcher: Cause Fear ATK +1. Every HP +4 and every RES delta of the race came off; Rally stays only
  on the Shaman, the tribe's leader-figure. The same day the owner moved two ratings (Round Attack
  4 → 3, Lifestealing 2.5 → 3.5; one point each, the step the session's). Found the same day, not
  this change's: `build_thaumaturgy_holders.py`'s dry run ends `[ERR] an owner directory does not
  rebuild byte for byte`, its byte-exact round-trip meeting the editor's wide form on the
  Charlatan's and every shaman's rank owners. Unproven in game: the new contents in play (the
  option grant itself is still unproven, above).
  - **The same evening, at his word, on two rulings of his** (Skirmisher only for a unit with a
    ranged attack; Entangle and Entangle Strike are Life-themed — `13-heroic-options-standard.md`,
    "Rulings of 2026-12-13"): 20 options on 10 unit types, written 20:13. *Goblins, the two options
    that broke the first ruling:* Wolf Rider 3 is back at its draft, Poison Strike ATK +1 — the row
    keeps the content it held between the two as its fourth element (`EARLIER`), so a slot changed
    twice is one row and `--undo` still means "before this script touched it"; Wyvern Rider 1 True
    Seeing + Concealment, MV +4; Wyvern Rider 3 Poison Darts + Marksmanship 5 + Skirmisher, its
    DEF +1 off. *Undead, the three options martial, rogue, magic where the type fits it:* Archer
    Marksmanship 6 / Wall Climbing + Skirmisher / Reforming Flesh; Knight Unholy Champion, DAM +1 /
    Mantle of Gloom + Concealment, MV +4 / Dread Aura; Swordsman Death Strike, ATK +1 / Assassin +
    Concealment, MV +4 / Mental Discipline, RES +2; Hell Hound Charge, ATK +1 / Skirmisher, MV +4 /
    Fire Breath + Marksmanship 3; Reaper Death Strike, ATK +1 / Invisibility, MV +2 / Thaumaturgy 3;
    Bone Horror Round Attack, ATK +1 / Skirmisher, MV +4 / Smoky Haze + Thaumaturgy 2; Mummy Smoky
    Haze, DEF +1 / Lifestealing / Reforming Flesh; Skull Thrower Marksmanship 6. The Doom Priest,
    the Wraith and the Bone Ram stay as drafted, and the Demon is his own. Skirmisher after a breath
    is by the engine's own table: Black Breath is attack category 5, and the Skirmisher hook keeps
    the moves for every category but 0 and 4 (read from the live `AoWTCPCK.dpl`, `0x00469440`).
    `Unitres.pfs` 192564 B (md5 `64c7dd87e6795ca741360f30129b707f`) → 192546 B
    (`624dc5b875c57fcb64376fb95d625c30`); ten records differ, heroic tags only; `--undo` gives the
    same bytes from the file before and after. Not tested in game.
  - **The same evening, the ten options of other types that broke the Skirmisher ruling**, at his
    word to change all ten at once: Frostling Sherpa 1 Forestry + Vision 5, MV +4; Swamp Wyvern 1
    Night Vision + Concealment, MV +4; Unicorn 3 Invisibility, MV +2; Halfling Cockatrice Hussar 1
    Vision 5, ATK +1, MV +4; Valkyrie 2 Magic Protection + Mental Discipline; Black Spider 1
    Assassin + Concealment, MV +2; Water Elemental 3 Fearless + Magic Protection (its old Swimming
    granted nothing: Liquid Body swims); Great Eagle 2 Night Vision + Vision 9, MV +4; Fairy Dragon
    3 Thaumaturgy 3; Azrac Scorpion Man 2 Assassin + Concealment, MV +4. Two rulings came with his
    word and changed three of the proposals: True Seeing is a magical ability, not mundane sight,
    and the Fairy Dragon has Lucky from its base (`build_base_abilities.py`, next entry). The
    Sherpa's and the Hussar's Vision options are `build_heroic_rebalance.py`'s, not
    `build_vision_levels.py`'s. `Unitres.pfs` 192546 B (`624dc5b875c57fcb64376fb95d625c30`) →
    192542 B (`cd00f1e3ab85c8fe928aa1fdfccefa48`); an audit of the file then finds 35 Skirmisher
    options and none on a unit without a ranged attack. Still open at the end of the day: the Goblin
    Wyvern Rider's option 1 holds True Seeing beside Concealment, written earlier that evening
    before the ruling; four gold medals and the Dwarf Mole's option 2 carry First Strike. Not tested
    in game.
- **Authored data — base abilities** (`build_base_abilities.py`, `Unitres.pfs` only, from 2026-12-13;
  the sibling of `build_gold_medals.py` for the base owner, tag `0x19`). A row adds single-level
  abilities to what a unit has from the start, with `build_gold_medals.add_bits`: the bit is set
  and the size grows to fit, every other tag of the owner kept. Refused: a levelled ability; one
  the type already holds on base; one it gains on a medal or in its Always set; one a heroic option
  grants. The guard is by content, as `build_heroic_rebalance.py`'s, and `--undo` restores the
  original bytes. **Fairy Dragon: Lucky**, the owner's word the same day ("Fairy Dragon should get
  Lucky at base"), on a heroic option of its that had been proposed with Lucky in it.
  `Unitres.pfs` 192542 B (`cd00f1e3ab85c8fe928aa1fdfccefa48`) → 192549 B
  (`5c09f2ba4c69034afd0d62029b1d4efc`); only its base owner changed, 56 → 63 B. Units already on
  a map keep what they were created with. Not tested in game.
- **Authored data — gold medals** (`build_gold_medals.py`, `Unitres.pfs` only, from 2026-12-10;
  owner: many units' gold and heroic options were "empty or uninspired"). The gold owner (tag
  `0x1F`) is a delta over base, Copper and Silver. The script only adds single-level abilities to
  it, race by race with `--only`. It keeps every gold ability already there: the owner's racial
  signatures (Razor Plate on Orcs, Magic Bolts on Elves and Dark Elves, Wall Crushing on Dwarves,
  Cause Fear on Undead, True Seeing on Highmen, the terrain concealments) and the holder scripts'
  abilities. Rule (proposed with the Lizardmen, whose draft the owner approved): where gold adds nothing, or
  only a level step or a concealment, add one ability tied to the unit's role, smaller than a
  heroic option; no option repeats what gold gives; never Shield. `ORIG_GOLD` embeds each changed
  gold owner (`--capture`), so `--undo` is byte-exact and skips any record re-saved in the editor
  since. Lizardmen 2026-12-10: Archer and Javelineer Monster Slaying, Lurker First Strike, Giant
  Slug Fearless, the three turtles and the Basilisk Regeneration. Undead 2026-12-10: the melee
  undead keep the owner's Cause Fear; the five whose attack cannot carry it (Archer, Doom Priest,
  Reaper, Skull Thrower, Bone Ram) gain Mental Discipline, so from gold on Turn Undead, Possess and
  the command abilities do not touch them (owner chose this over leaving their gold as it was);
  Bone Horror Extra Strike, Wraith Cold Strike, Mummy Cause Fear. Unproven in game: Regeneration on
  the Turtle Ram, whose unit type is machine (the Undead Bone Ram, also a machine, has it on its
  base).
- **Audit, 2026-12-10**: 418 of 537 option slots were empty; 37 types gained nothing at gold and 62
  only a level step or a concealment. After the fill of 2026-12-11: 8 option slots empty (above);
  gold is unchanged since the Undead: 33 types with nothing at gold and 50 with only a level step
  or a concealment.
- ⚠⚠ **Every load wiped every option until 2026-10-20 (fixed).** Right after each load,
  `TAoWEngine.TranslateEObjectFromFile` streams every resource through a
  `TTranslateStorageStream` (StorageMode `0x15`, no data, strings only). `cave_rw` took bit 0 as
  "loading" and cleared the options before reading nothing back, so options lived only until the
  next load, and any save after a load wrote them out empty (the 16:39 save that day lost all 33
  Spell Casting options and the Charlatan's; the script restored them). Fix: clear only on a true
  load, `StorageMode & 0x45 == 1`, the engine's own test before `Clear` (`build_heroicchoice_data.py`
  `LOAD_MASK`). Proved by tracing the editor: a load reads each unit twice (the `.pfs`, then the
  translation pass); after the fix the options are in memory once loading ends. ⚠ Any `ReadWrite`
  override that resets state on "read" must use the same test.
- **The Always set** (owner's design, 2026-10-20): a fourth heroic ability set, not part of the
  choice — every heroic unit of the type gains it besides its option. `TUnitResource +0x74` (class
  `0x74 → 0x78`), `Unitres.pfs` tag `0x36`, no stat deltas. Editor: an **Always** tab after Heroic
  3 (tab 7), a plain list like a medal tab, no three-ability cap. Game: `cave_always_turn` wraps
  `cave_newturn` — at the owner's turn a heroic unit without state bit `0x40` gets
  `UpdateDefaultAbilities` + the option grant's refresh, then bit `0x40`; `cave_always_day`
  re-grants it after the day-1 rebuild. Both wrappers sit after `cave_rw`, so every pinned entry and
  `RNG_SITE` stayed put; no draw. The manual lists it as "Heroic (always)" with the options.
- **Authored data — Always** (`build_heroic_progressions.py`, owner's rule): one level past Gold of
  every multi-level ability except Spell Casting whose level rises over base → Copper → Silver →
  Gold, within its cap; flat abilities (a Shaman's Marksmanship) are not progressed. 84 types
  (2026-11-05): Marksmanship (80), Vision (13), Dispel Magic (10), Turn Undead (3 below the cap) and
  one Leadership (Human Archer 1 → 2). Records are copied from the unit's own highest rank, so Dispel
  Magic keeps its class (`0x202CD`, level in tag `0x0B`).
- Proved: all three scripts round-trip byte-identically from vanilla on scratch copies; relocfix
  audit 0; RNG audit unchanged. Unproven: the Always tab and the in-game grant (not run).
- **The Always set is gone** (owner, 2026-12-15: "the 'Always' levelup ... was a mistake ... it's
  okay to get rid of it, so that guaranteed progression stops at gold. Instead, progression of
  multi-level abilities will be one of the heroic options"; `13-heroic-options-standard.md`). The
  two bullets above stay as that feature's record. The same day, at his word ("Go ahead an delete
  'always'"):
  - Game: the grant, the day-1 re-grant and the two wrappers left `build_heroicchoice.py`; its
    NewDay / NewTurn hooks go to `cave_newday` / `cave_newturn` again and `0x558B16D0..0x558B17FF`
    is free. The cave layout moved, and `build_voidsickness.py` holds two of its hook cells, so it
    went down the chain and up: `build_thaumaturgy.py --undo`, `build_eldritch.py --undo`,
    `build_voidsickness.py --undo`, `build_heroicchoice.py --undo` (old source), `--apply` (new),
    then the three `--apply` in reverse, each INSTALLED after. AoWz.exe byte-identical; AoWEPACK.dpl
    `95c0de8a…` → `3f02cbdc…`, 268 bytes (the Always block zeroed, the two cells). Relocfix audit 0;
    RNG audit unchanged.
  - Data (`build_heroic_always_off.py`, new): 87 sets off (84 ladder; 3 authored: the Human
    Charlatan, the Kobold, the Demon) and 41 Marksmanship options on 41 types down one level, so
    that none changed worth — each had been costed against the Always level. The Yaka Avatar's
    options 2 and 3 stayed at VI, which its set already gave. `Unitres.pfs` 192549 → 187692 B, md5
    `5c09f2ba…` → `7757629e…`; `--undo` gives the first back byte for byte (dry run on the live
    file). `build_heroic_progressions.py` is retired (a forward run stops with RETIRED). Writers
    that counted the set stopped: `held()` in `build_heroic_options.py` (37 of its rows went down
    with the data), `build_heroic_rebalance.py`'s five rows, `build_vision_levels.py`,
    `build_thaumaturgy_holders.py`, `build_gold_medals.py`, `build_base_abilities.py`,
    `build_thunderstrike_units.py`. The data layer (`build_heroicchoice_data.py`) is unchanged: it
    still creates, loads and saves the fourth owner, and 92 records carry an empty tag `0x36`.
  - Editor: the Always tab left `build_deved_heroicchoice.py` (no caption is added; an index of 7
    or more gets the vanilla read) and the Powerlevel readout (`build_deved_powerlevel.py`) counts
    the four rank owners. Old `--undo`, new `--apply`, `build_zigeditor.py --apply`, for both.
    `AoWDevEd.exe` `fd016ce8…` → `b11dee7c…` (2222 bytes in the tab script's window, 1228 in the
    readout's, one displacement byte at each of ten hook sites); `AoWzEd.exe` `3cb1012d…` →
    `e6c74322…`. The tab script's `kill_aow` ran `taskkill` on every system, and its `--apply`
    stopped on Linux before writing (for about three minutes `AoWzEd.exe` was rebuilt from a source
    without the Heroic tabs and the readout); fixed to close by pid there, as the readout's does.
    The manual builder no longer makes a "Heroic (always)" line (republished with the next "update
    the mod").
  - Proved by launch only: `AoWz.exe` and `AoWzEd.exe` to the main window from a hidden copy.
    Unproven in play: that a unit turning Heroic gets its option alone. An old save keeps what its
    heroic units were granted (the owner: "a bit scuffed").

⚠ **Undo order:** `build_deved_powerlevel.py` while it is installed (2026-12-13: it grows the form
at `build_deved_heroicchoice.py`'s H1 site, which that script then reads as foreign) →
`build_heroicchoice.py` → `build_deved_heroicchoice.py` (then
`build_zigeditor.py --apply`) → `build_heroicchoice_data.py`, all before touching
`build_copper_medal.py`'s HEROIC, `build_haste_moves.py`, `build_spellcast_multiturn.py` or
`build_medal_hpmv.py` (all four are chained or read). The DLL and exe halves of
`build_heroicchoice.py` apply and undo together; never ship the DLL half alone — a marked event
under an unpatched exe opens the hero level-up dialog on a plain unit.

**Proved:** both `--undo`/`--apply` round trips byte-identical; `build_relocfix.py --audit` 0;
`rng_audit.py --owners` lists the draw as `ok`; the editor live-tested (seven tabs, per-option
spinners, the three-ability cap with levelling still allowed, OK/reopen keeps every option,
emptying them clears, Cancel discards); `AoWz.exe` starts and stays up. The event and the window
showed in the owner's game on 2026-11-01 (his screenshot of the text layout, which overflowed and
was replaced that day by the columns). **Unproven — needs the game played:** the column layout,
the token and the grant; the AI draw; the day-1 re-grant. First suspect if it misbehaves: the
event queue stalling if the window never fires the stored callback.

Driving the editor from a test (2026-10-20): `GetWindowText` on another process's edit returns a
cached caption — send `WM_GETTEXT`; a raw `WM_SETTEXT` on a `TSpin` fires no `OnChange` (its edit is
multi-line, so no `EN_CHANGE`) — follow it with `CM_TEXTCHANGED` (`0xB012`) as VCL's `SetText` does;
`PrintWindow` drops a `TTabControl`'s added tabs and its `TLabel` children — grab the screen
DPI-aware instead.

---

## Unowned caves on the spellcasting economy (context for Conjurer, and for future work)

Found incidentally during the Caster Cost investigation; **no script under `build_scripts/`
references any of these, none has a backup or an `--undo`, and none is currently documented
anywhere else.** Recorded here because they directly bound on this file's features (Conjurer
especially) and because "no script references this address" was already proven, elsewhere in this
project's history, to be a statement about a moment in time rather than a safe assumption:

| site | live behaviour |
|---|---|
| `SummonSpells.TSummonSpell.SetupSummonSpellTE @0x557E4484` | entirely replaced by `jmp 0x5580C500`; the cave makes summon unit id `0xE4` spawn `RandInt(5)+3` copies for one mana payment |
| `0x557885EC` (reached from `TLeader.GetPowerGeneration @0x5578B461`) | the Spellcasting mana-income ladder; owned since by `build_spellcast_manares.py` |
| `0x5580BF00` (reached from `THero.GetCastingPointsMax @0x55788639`, now through Channeling's cave) | the casting-points ladder; owned by `build_spellcast_points.py` since 2026-12-13, back to vanilla's level × 10 |

The summon multiplier is directly material to Conjurer: one summon spell already yields 3–7 units
for a single (now-halved) mana payment, so the discount compounds with an existing multiplier that
nothing currently owns or documents outside this paragraph. If either ladder is ever retuned,
whoever does it should claim these addresses with a proper script rather than hand-editing them.

---

## Weakness abilities — the inverse of the Protections (`0xB3`–`0xB9`)

**🔨 APPLIED, UNTESTED (2026-09-25).** Scripts `build_weakness.py` (mechanics and registration,
AoWEPACK slot `0x5584DB00`–`0x5584DEFF`) and `build_weakness_pfs.py` (records). The design is
Inioch's AoWx one (share8 `weakness-abilities-SHELVED.md`, done and confirmed in his game despite
the file name); every site was re-derived on ours. By owner's ruling there is no Physical
Weakness: Embrittled `0xB2` already doubles physical damage.

| id | name | damage bit | status effect |
|---|---|---|---|
| `0xB3` | Fire Weakness | `0x01` | Burning |
| `0xB4` | Cold Weakness | `0x02` | Frozen |
| `0xB5` | Lightning Weakness | `0x04` | Stunned |
| `0xB6` | Magic Weakness | `0x08` | — (Magic has none, as with its Protection) |
| `0xB7` | Poison Weakness | `0x10` | Poisoned |
| `0xB8` | Death Weakness | `0x20` | Cursed |
| `0xB9` | Holy Weakness | `0x40` | Vertigo |

**Effect.**
- **Damage:** ×1.5, rounded up ((3d+1)>>1, capped at 126 like Embrittled), when a hit carries a
  type the unit is weak to and not protected against.
- **Resistance:** −4 on the Resistance check against that type's status effect and on typed
  resistance rolls, the mirror of our Protection's +4.
- **Cancelling:**
  - Protection and Weakness of one type cancel. The halving is dropped, the ×1.5 is skipped, and
    the +4 and −4 sum to 0.
  - Immunity wins, because an immune type is stripped from the hit first.
  - All protection and immunity sources (items, enchantments, Fire Halo, Blessed, Liquid Form)
    arrive through the engine's own GetProtectionTypes / GetImmunityTypes, so all of them count.

**Sites.**
- **Damage, combat:** both `TCombatObject` strike funnels. The hooks are the 6 vanilla bytes right
  after `build_embrittle.py`'s `call 0x5582D130`, which returns the protection mask:
  `0x55726A43`, `0x55726AD8`. Abilities are tested through the combat object's GetAbilityEnabled
  (VMT +0xA8).
- **Damage, strategic:** `TAbstractUnit.ExecuteDamageRole`'s protection call `0x55781B14`.
- **Status effects:** the six `mov eax,0xA / sub eax,edi` in `ExecuteDamageEffectsRole`
  (`0x55781C30/C90/CE2/D34/D86/DE6`).
- **Typed resistance rolls:** `ExecuteResistanceRole` after its protection `sub edi,4`
  (`0x55781B84`).
- Strategic abilities are tested through VMT +0x148.

**Registration.**
- **Splice:** `0x557BCDFB`, a free `call RegisterAbility` in `RegisterPassiveAbilities`.
  Registration is seven `CreateEnhancementAbility` calls, one anchor each.
- **Mask:** `0x027F` = astUnit + item slots + astEditor. Weaknesses are assignable to units, items
  and heroes in the editor, and never offered at level-up or leader customisation.
- **Records:** keys 189–195, cloned from the matching Protection's record: SFX and empty image
  list kept, mask `7F 02`, no tag 6.
- **Ceiling LADDERs:** `build_abilityid_ceilings.py` / `build_tcablist_ceiling.py` → `0xBA`.
- **Names:** `re_tools/ability_names.py` `MODDED`.
- **AoWx's weaknesses:** `build_aowx_weaknesses.py` (2026-12-11) loads AoWx's Lightning, Magic,
  Poison and Death Weakness ids (`0x53`/`0x54`/`0x55`/`0x85`) as `0xB5`–`0xB8`. Undo it before this
  script (`11-engine-internals.md`, "AoWx's weakness abilities").

**MP:** no draw is added or moved; only amounts and thresholds change.

**In-game checklist** (assign weaknesses in the editor, then fight):
1. A Fire-Weak unit hit by fire takes about half as much again, and is set Burning more often.
2. With Fire Protection as well: normal damage and normal odds.
3. With Fire Immunity: no fire damage at all.
4. A Magic-Weak unit under Magic Bolts takes ×1.5 with no status effect.
5. The ability shows on the unit card and in the in-combat panel with its description.
6. It is not offered at hero level-up.
7. The AI's turn with such units raises no "Error during Create Unit List".
8. A strategic hit (a storm spell on the world map) on a weak unit is also ×1.5.
9. A save with weak units reloads with the abilities intact.

## Liquid Body — Swimming, Physical Protection and no Burning (`0xBA`)

**🔨 APPLIED, UNTESTED (2026-09-25).** Scripts `build_liquidbody.py` (AoWEPACK.dpl) and
`build_liquidbody_pfs.py` (`Release/Ability.pfs` key 196). The script docstring is the full record.
Owner's design: Water Elementals get Liquid Body in place of Swimming + Physical Protection, so they
can't be set Burning without the lava walking Fire Immunity brings. The owner assigns it in the editor.

**Why not Liquid Form (`0xA6`).** It already gives Swimming + Physical Protection, but it is a spell
enchantment: its mask is `0x0000` (the editor never offers it), `TUnitEnchantmentAbility.GetSourceName
@0x55765784` reads the cast record without a nil check, and a unit that merely starts with the
enchantment has no cast record. Magebane also counts it as an enchantment.

**What it does.**
- **Swimming and Physical Protection:** the `0xA6` queries in `GetAbMoveTypesAll` (`0x5574F80B`) and
  `GetAbProtectionTypesAll` (`0x5574F9A3`) become "`0xA6` or `0xBA`", through one shared cave.
- **No Burning:** `TAbstractUnit.ExecuteCombatDamageEffects @0x55781ED8` is the only place Burning
  (`0x7F`) is added: fire bit 0 of the effect mask, after `~immunity & mask`. A unit with `0xBA` skips
  that block. Fire damage is unchanged, the upstream fire roll still happens (draw count unchanged), and
  fire no longer thaws a Frozen Liquid Body unit, since vanilla only thaws when Burning lands.
- **Registration:** `CreateEnhancementAbility` spliced at the vanilla `call RegisterAbility`
  `0x557BCDC6` (the Crusader registration). Mask `0x0201` = astUnit | astEditor: units only, never
  items, level-up or leader customisation. **Proved by launching `AoWz.exe` to the main menu with no
  error dialog, 2026-09-25.**
- **Record:** cloned from Physical Protection's (key 87): SFX and empty image list kept, mask `01 02`,
  no tag 6.
- **Ceiling LADDERs:** `0xBB` in both scripts. **Names:** `re_tools/ability_names.py` `MODDED`
  (the ceiling scripts read the highest id from there).

Caves `0x5584E200` (`cave_or` 28 B), `0x5584E220` (`cave_burn` 37 B), `0x5584E250` (`cave_reg` 64 B
with the name). Surgical `--undo` on both scripts.

**In-game checklist** (give a Water Elemental Liquid Body in place of Swimming + Physical Protection):
1. It swims and enters water exactly as before, and cannot cross lava.
2. Physical hits do half damage, as with Physical Protection.
3. Fire hits damage it but never set it Burning (Fire Bolt, a fire-striking melee unit, fire hexes).
4. The same in auto-combat.
5. The ability shows on the unit card with its description, and the editor offers it for units but
   not items.
6. A save with the unit reloads with the ability intact.

## Razor Plate — melee strikes that land cut the striker (`0xBD`)

Scripts `build_razorplate.py` (AoWEPACK.dpl + AoWTCPCK.dpl) and `build_razorplate_pfs.py`
(`Release/Ability.pfs` key 199), applied 2026-10-09, v2 2026-10-10; the script docstring holds the
addresses, caves and `--undo`. Owner's design: d5 physical damage on melee attackers. Rulings: every
melee blow counts, attack and retaliation alike, once per strike that lands; a Round Attacker that
dies partway may stop there.

- **Items** (`build_zigail_razorplate.py`, `User/Zig.ail`, 2026-10-10, owner: 0–5 items where it
  fits): Blacksteel Shield (29), Scale Mail (235), Sandworm Scales (232), Vine Shield (311). Works
  from an item: the caves ask `TCombatUnit.GetAbilityEnabled`, which forwards to the hero's
  item-aware `+0x148`. Tag 2 is the set size in bits (190) and tag 3 grows to 24 bytes; the
  directory is shifted, never re-derived. Undo is byte-exact until the editor re-saves the file.
- **Scope:** strikes from all three builders — `TMeleeRound.CreateStrikeCA` (both sides) and
  `AoWE.CreateStrikeCA` (Round Attack, the free swing at a unit moving away, the touched unit's swing
  back at a failed touch), in both engines. Ranged attacks are another CA class. "Lands" is
  `CA+0x10 != 0`: manual combat never executes a missed strike.
- **Damage:** 1–5, no to-hit roll, physical, through the striker's own
  `TCombatObject.ExecuteDamageRole` with its core roll forced to the d5 (2026-10-29: hook
  `0x55726A33` → `cave_force`, BSS byte `0x558FAED1`, as `build_flight_fall.py` forces the strategic
  twin). Physical Immunity, Embrittled and Spectral Wings, the Weaknesses and Physical Protection
  therefore act on the cut as on any physical hit and follow their own re-tunes. Until then the
  cave applied a copy of those rules, whose Embrittled ×2 outlived Embrittle's ×1.5 by a day. Only
  the AI's E[cut] (below) is still a copy. The Razor Plate unit is the dealer (`DoDamage`),
  so a kill earns it kill XP; if the strike killed it, the cut still lands, with no dealer.
- **Storage:** the roll rides in bits `0xE0` of `CA+0x18`, the one strike-flag byte
  `TStrikeCA.ReadWrite` serialises, so the auto-resolve replay, which re-runs `Execute` from the
  recorded CAs, reproduces it; three bits cap the die at 7. `Execute` writes the cut that lands to
  `CA+0x16` (TDamageCA alignment padding), which the visuals, the replay number and the logs read.
- ⭐ **The invariant it breaks.** Vanilla never lets a striker fall to its own blow. Fixes:
  both melee-round loops end the round when either unit is down, through vanilla's own endings;
  auto-resolve Round Attack skips its follow-up blows for a fallen attacker. Manual Round Attack
  needed nothing: the sweep tests `GetEnabled` first every frame (`0x0040A3B4`).
- ⭐⚠ **A unit that dies in manual combat has its HS freed on the spot** —
  `TTacticalCombatUnit.ExecuteDamage` frees `[unit+0x60]` and nils it (`0x0042069D`). Any TE code that
  touches a dead unit's HS afterwards reads a nil pointer. The free swing did, twice (reset to idle,
  then a wait on `+0x25`), so `SetAction` now returns on a nil HS and the wait treats one as ready.
- **Visuals:** a surviving cut striker plays the engine's own flinch (`SetAction` 4) and
  `MakeHitBlood`; Round Attack gets blood only, since a flinch would reset the sweep. The auto-resolve
  replay draws the number over the striker.
- **Logs:** "<striker> is cut by Razor Plate for N damage" — into the combat log's ring in live manual
  combat, and into the log memo from a wrapper on `TStrikeCA`'s Play slot in a replay. Neither log
  script is modified; their wire constants are cross-checked at run time.
- **AI:** `TMeleeRound.CalculateDV` adds P(land) × E[cut] to the striker's side's "damage taken
  back", in both the combat and the prediction mode, so every melee estimate the AI reads includes
  it. Round Attack and touch estimates do not.
- **Hero level-up (2026-10-10):** mask `0x03FF` (units, items, leader customisation, level-up),
  cost 12 (the live record, which also carries the owner's longer card text), Melee column;
  per-race Hero Offers in `heroskill_races.json`.
- **Registration:** splice `0x557BCD98` (High Prayer Blessing), mask `0x03FF`. Proved by launching
  `AoWz.exe` to its main window, 2026-10-09 and again for v2 2026-10-10. LADDER `0xBE`;
  `ability_names.py` `MODDED`.

Unproven: the flinch's timing against the next strike's wind-up, and the replay number's placement
over the striker.

## Shoot Bane Javelin — Shoot Bolt with physical and death damage (`0xBE`)

Scripts `build_banejavelin.py` (AoWEPACK.dpl + AoWTCPCK.dpl) and `build_banejavelin_pfs.py`
(`Release/Ability.pfs` key 200), applied 2026-10-19; the docstrings hold the addresses, caves and
`--undo`. Owner's design: Shoot Bolt with physical and death damage, DAM 11 (ruling the same day).
The Orc Shredder Bolt carries it in place of Shoot Bolt (`build_shredderbolt_banejavelin.py`,
Unitres 256's base owner, "for now"), as vanilla gave that unit Shoot Black Javelin.

- **Numbers:** ATK 14, DAM 11, 1 shot, long range (12 hexes), damage-type word `0x00A0`
  (Physical | Death). Attack, shots and range are Shoot Bolt's, copied, not shared:
  `build_ranged_damage.py` retunes Shoot Bolt alone, and this script's dry run flags drift in them.
- **Vanilla's Shoot Black Javelin (`0x3A`)**, byte-diffed against the root install: Shoot Javelin's
  numbers (5/5, 2 shots, long) with the type word at `0x5576F814` = `0x00A0`, the black-javelin
  sprites (`ARROW.ILB` 300–323) and auto-resolve icon 123. One unit carried it, the Orc Shredder
  Bolt (Unitres 256). Ziggurat's Throw Javelin keeps the id and the sprites with type word `0x0080`
  (an unscripted hand edit); until 2026-10-19 the Shredder Bolt carried Shoot Bolt.
- **Damage resolution** (`TCombatObject.ExecuteDamageRole @0x557269F0`): immunity strips types first,
  and the hit is halved only when every remaining type is protected. A Bane Javelin hit is halved by
  Physical Protection only together with Death Protection; Physical Immunity leaves the death part,
  Death Immunity the physical part.
- **Carrier record:** the base owner's set grows from 77 to 191 bits (10 → 24 bytes) to hold bit
  `0xBE`; byte-exact `--undo` from the embedded original record. Shredder Bolts already on a map keep
  Shoot Bolt.
- **Record:** tag 5 "Fires a javelin tainted with death magic at long range." (numbers on the card's
  generated line since 2026-11-21, `build_abilcard_lines.py`), tag 6 = 4
  (Shoot Bolt's), tag 7 Shoot Bolt's sounds (record 67), tag 8 the black-javelin frames and icon 123
  (record 68), tag 9 `0x03FF`.
- **Hero level-up:** Ranged column (`herodlg_cats.py` 190), 0 % for every race in
  `heroskill_races.json`. **Ceilings:** LADDER `0xBF`; `ability_names.py` `MODDED`.
- **Registration:** `0x5576F7E2`, proved by launching `AoWz.exe` to the main menu, 2026-10-19.

### What a new ranged ability costs — the id census

Inioch's "Hurl Skull" (share8 `hurl-skull-SHELVED.md`, 2026-07-24) concluded that a new ranged id
cannot fire because hurling is hardcoded per id at ~29 sites. Two of its findings were misread. The
symptom — selectable, deselected on click — is the AbilTypes category byte, 0 for every id the
table never knew. The "group lists" `0x557505B8`/`0x55779E44` are `TAbilityControl.UnregisterAbilityID`
and its spell twin, called at package finalisation, which is why calling them from a registration
cave removed the ability from the editor.

`re_tools/idladder.py` runs every compiled `case` ladder in a module with the probe id and with
unregistered ids and lists the ladders where the probe takes its own exit. With `abquery.py` and an
immediate scan, Shoot Bolt's id is special in four places across AoWEPACK, AoWTCPCK and AoWz.exe,
none of them in auto-resolve:

| site | what it decides | an unknown id gets |
|---|---|---|
| `AoWTC.MakeAbilPath @0x004271EC` | arc 20 for `0x2C`/`0x2D`/`0x39`/`0x3A`/`0x7B` | arc 50 |
| `TCAI.CheckUnit @0x004175B0` | ranged ids → `EvalPath`, wall-breakers with the wall flag, breaths → `EvalBreath` | no score: the AI never shoots |
| `GetUnitIndexAIPriority @0x5575BB26` | +100 recruit priority for `0x39`/`0x3A` | nothing |
| projectile tick `0x00429FC1` | a second path step per tick (`0x429FDB`) for `0x2C`/`0x2D`/`0x39`/`0x3A`/`0x7B`, and `0x34` when `[+0x18]=0x75`; the tick itself advances once at `0x00429ED5` | half speed |

The 2026-10-19 census missed the fourth: `idladder.py`'s linear sweep read the jump table at
`0x00429EF7` as code and never decoded the switch head. Bane Javelin flew at half speed until hook S
(2026-10-21; found through Inioch's share9, where his javelin looked "slow and crooked"). Since
2026-10-22 the tool also decodes from jump-table entries and branch targets and reports the head
(in ours, hook S's cave `0x43B680`, rejoining at `0x429FC7`). Hurl Boulder (`0x18`) is not in the
switch, so Hurl Flaming Skull needs no entry.

Add the category byte `[0x00469440 + id]` (Shoot Bolt's is 1), the two ceiling LADDERs, and the
`Ability.pfs` record, which supplies sprites, sounds and the auto-combat picture. A wall breaker
costs more; Hurl Flaming Skull below lists its sites.

Unproven, static checks cannot reach it: that the tactical AI takes the shot, and the arc on screen.

### The image list — `Ability.pfs` tag 8

An `ImageLib.TImageSequenceList` (ILPACK `LoadFromStream @0x552190D8`): u32 slot count, then per
slot u8 0 + a sequence or a non-zero byte for an empty slot. A sequence: u32-length library name,
u8 layer, u8 speed, u8 mode, u32 image, i32 dx, i32 dy, a frame table when mode is 4 or 5 (u32
flags, u32 n, n frames), u8 child-follows. Ranged records carry 41 slots: 0–23 the flight sprite
per direction (javelins, arrows; slot 0 alone for a round missile), 40 the picture
`TRangedAttackCA.ShowObject @0x5576E550` draws in the auto-combat replay — the `Combat.ILB`
`HitIcon.BMP` entries 110–126. Those entries fly in manual combat too: Fire Cannon's list is one
slot, `Combat.ILB` 112.

## Hurl Flaming Skull — Hurl Boulder with physical, fire, death and wall damage (`0xBF`)

Scripts `build_flamingskull.py` (AoWEPACK.dpl + AoWTCPCK.dpl) and `build_flamingskull_pfs.py`
(`Release/Ability.pfs` key 201), applied 2026-10-19; the docstrings hold the addresses, caves and
`--undo`. Owner's design: the four damage types, the cut ability's own art; the owner assigns the
units (the Undead Skull Thrower, Unitres 248, carries Hurl Boulder today).

- **Numbers:** ATK 8, DAM 11, 1 shot, long range, type word `0x01A1` (Fire | Death | Physical |
  Wall). Attack, shots and range are Hurl Boulder's; damage is its 13 less two (owner, 2026-10-19).
  The dry run flags drift in the copied three.
- **Art:** `Combat.ILB` 116, a flaming skull, in slot 0 (flight, centred on the path as the boulder
  frames are) and slot 40 (auto-combat). Sounds: Hurl Boulder's (record 34). Cost 20, Ranged column,
  0 % in Hero Offers.
- **Name:** a literal. The cut ability's `AoWE.HurlFireSkullRStr` (`0x55709954`, "Hurl Fire Skull",
  also a row in `Dict/ResStr.mld`) is loaded by no code. The ranged ctor's fifth argument, read by
  nothing, is the icon number (Hurl Boulder `0x6E` = 110 … Shoot Black Javelin `0x7B` = 123); 116 =
  `0x74` sits between Poison Darts and the javelins, and the string sits between Doom Gaze and Shoot
  Javelin, so the skull was probably `0x38` (Ziggurat's Assassin). No vanilla sprite library holds a
  skull, no sound is named for it, and vanilla `Ability.pfs` has no record for it.
- **Fire** does not ignite the impact hex (Flame Throwing's and the breaths' `0x31012` message); it
  sets Burning through the damage types like any fire hit.
- **Registration:** `0x5576F6A7` (Hurl Boulder's), launch-proved 2026-10-19. LADDER `0xC0`.

### ⭐ Wall damage — the bit alone does nothing

`dtWall` (`0x100`) makes a hit able to damage a wall object (`TCombatWall.GetImmunityTypes
@0x55725C40` is everything but `dtWall`) and makes `TRangedAttackAbility.GetWallCombatFeatures
@0x5576E6D4` report `wcWallBreaching`, but nothing asks the ability:

- **Breacher status is per unit, by id.** `TAbstractUnit.GetWallCombatFeatures @0x5577ECCC` (VMT
  `+0x120`; enum `wcWallBreaching`/`wcWallPassing`/`wcParticipate`) grants breaching for Wall
  Crushing `0x75`, Hurl Boulder `0x18`, Self Destruct `0x41` and Fire Cannon `0x2C` only; combat
  units cache it at `[+0x55]`. Its readers: `TTacticalCombat.ValidateWallCombat @0x00429540` (a side
  behind walls with no breacher or passer has no fight), `TFastCombat.AttackerCanCrushWall
  @0x557446F4`, and the strategic `TCombatPredictor`.
- **Manual combat damages a wall by message, not by the shot.** `TCAbRangedTE.Execute` sends
  `0x31001` (Hurl Boulder) or `0x31002` (Fire Cannon) to the impact hex; the `TCityWall`,
  `TCombatTerrain` and `TCombatStructure` `MapFieldMsgProc` handlers price the hit off
  `GetAbility(0x18)` / `GetAbility(0x2C)` `.GetCombatInfo` with one synced draw each.
- **The AI** asks by id: `TCAI.CheckUnit`'s ladder (`EvalPath` with the wall flag) and its second
  `EvalPath` at `0x004178DE`; `GetUnitIndexAIPriority`'s +100 for breakers.

The skull is added to each: the breacher list, Hurl Boulder's `0x31001` case (the TE stores the
ability id in the message's unused `+0xC`, and the three handlers read it in place of `0x18`), the
two AI tests, the recruit bonus, plus `MakeAbilPath` (lob) and AbilTypes category 2.

Unproven, static checks cannot reach it: that the AI sieges with it, wall damage on screen, and the
skull's placement on its flight path.

## Wheeled — a road hex costs 2, not 3 (`0xC0`)

Scripts `build_wheeled.py` (AoWEPACK.dpl) and `build_wheeled_pfs.py` (`Release/Ability.pfs` key
202), applied 2026-10-19; the docstrings hold the addresses, caves and `--undo`. Owner's design: a
passive for machines that roll on wheels. The owner assigns the carriers in the editor.

- **Effect:** in `CreateMovePointTable`, right after the table copy and before the owner test,
  every Road cell (column 5) of exactly 3 becomes 2 while the unit holds `0xC0` (hook `0x5577FE13`,
  cave `0x558A0100`). Every cost reader goes through that builder, so the deduction, the path
  preview and both AIs agree (`09-terrain-movement.md`, movement-cost matrix). Independents get it
  too; they skip every other modifier. Bridges stay 3.
- **Enchanted Roads:** no stacking (owner, 2026-10-19). Its own block tests for exactly 3, so a road
  Wheeled has already made 2 is left alone. `STACK = True` in the script would make it 1 instead.
- **Record:** cloned from Forestry's (key 13): description, cost 4 (Forestry's and Cave Crawling's),
  SFX and empty image list kept, mask `0x03FF`. Wayfaring column, 0 % for every race in Hero Offers.
- **Registration:** `0x557BCD81` (Decay's `call RegisterAbility`), launch-proved 2026-10-19 (main
  window, no error dialog). LADDER `0xC1` in both ceiling scripts.
- ⚠ The AI plans a transport's leg (`TAIMoveControl.Initialize`, `[group+0x130]`) on the raw combined
  table, which has never seen Enchanted Roads either; a Supply Caravan carrying an AI group is
  costed at 3 a road hex there.

## Extra Shots — each missile shot may grant another (`0xC1`)

Scripts `build_extrashots.py` (AoWEPACK.dpl + AoWTCPCK.dpl) and `build_extrashots_pfs.py`
(`Release/Ability.pfs` key 203), applied 2026-10-21; the docstrings hold the addresses, caves and
`--undo`. Owner's design: 25 % per shot, an extra shot rolls again (runs are possible on purpose),
missiles only. A flat "+1 shot" was rejected because its worth depends on the attack's shot count.

- **Missiles:** every id the `TRangedAttackAbility` (`0x5576ED48`) and `TBoltsAbility` (`0x5576EDE8`)
  factories register, cave registrations included, minus Call Flames `0x1F`: Archery, Hurl Boulder,
  Hurl Stones, Fire Cannon, Fire Musket, Doom Gaze, Shoot Bolt, Throw Javelin, Poison Darts, Poison
  Spit, the five Bolts, Shoot Bane Javelin, Hurl Flaming Skull. The script derives the set by scan
  and bakes it as a 256-bit set in both caves. Breaths and Flame Throwing are other classes.
- **Auto-resolve:** the shot loop of `TRangedAttackAbility.fcExecuteCombatCommand` (`TBoltsAbility`
  inherits it) counts down in EDI; at `0x5576EBEF` a success jumps back to the loop top with the
  count unchanged. It also requires the target to be standing (VMT `+0x60`). P2 COMBAT RAW, one draw
  per shot for every shooter (§4.5 of `12-re-toolchain.md`).
- **Manual combat:** `TCAbRangedTE.NextStrike` counts the shot at `0x0040F436`; a success adds one to
  the attack's total `[TE+0x28]`, which `Execute`'s per-frame driver reads live (`0x0040CB29`), so it
  fires again and the event ends only when shots fired reaches the total. P1 SYNCED DRAW (raw draws
  in `NextStrike` are cosmetic), gated on replicated state only. No target test: an extra shot at a
  fallen target lands on its empty hex, as vanilla's remaining shots do.
- **Record:** cloned from Forestry's (key 13), cost 8 (Extra Strike's), mask `0x03FF`. Ranged
  column, 0 % for every race in Hero Offers.
- **Registration:** `0x557BCD6A`, launch-proved 2026-10-21 (alive, responding, no error window).
  LADDER `0xC2` in both ceiling scripts.
- Unproven without the game: the tactical event firing the extra shot (animation, sound, combat
  log). The AI's shot valuation ignores Extra Shots.

## Rally — a battle ability with no target (`0xC2`; status Rallied `0xC3`)

Scripts `build_rally.py` (AoWEPACK.dpl + AoWTCPCK.dpl + AoWz.exe) and `build_rally_pfs.py`
(`Release/Ability.pfs` keys 204/205), applied 2026-10-21; the docstrings hold the addresses, caves,
the AI rule and the `--undo`. Owner's design: fires when clicked, no targeting step, AoE around the
user; once per round (it spends the action); every ally within 6 hexes, the user included, rolls
50 % each to lose Panicked and gains Rallied, +30 morale for the rest of the battle. **v2 (applied 2026-12-13)
makes it once per battle and per unit**; the bullets below the launch line describe it, everything
above them is v1.

- **No vanilla ability fires from its button.** The precedent is `SelectSpell @0x00423270`: a combat
  spell whose `SpellTypes` kind is 9 / `0x17` / `0x1D` / `0x25` / `0x2C` is cast at once through
  `AbRangedTC(hs, 0, 0)`. Rally does the same from the panel: `AoWz.exe` calls `SelectAbility`
  through its import from `TTCUnit.UAbilLBMouseDown` (`0x0043498C`) and `TUnitWindow.UseAbility`
  (`0x00409FC5`); both calls are retargeted, and a Rally id goes to AoWTCPCK's `rally_click`, which
  re-checks `SelectAbility`'s gates and sends `AbRangedTC(hs, own hex)`. The Q and right-click
  cycles call `SelectAbility` from inside AoWTCPCK and stay plain selection.
- **The event:** `TCAbRangedTE.Execute`'s phase 0, right after `[TE+0x10]` = the user
  (`0x0040B3B0`): ability Rally runs `rally_effect`, zeroes the user's `[+0x5C]` (as a shot does),
  sets the done flag and leaves at `0x0040B70F`, the no-shooter exit. Every peer runs it.
- **Rallied** is a second `TPanickedAbility` instance (mode 3, "entire combat", so
  `TDurationAbility.CombatDone` removes it at battle end). Every panic effect keys on id `0x6C`, and
  nothing tests the class, so the instance carries none of them; its data record stores the id at
  `+0x0E`. `UpdateMoraleValue`'s `GetUnitMoraleValue` call (`0x5577F074`) adds +30 while a unit holds
  it; gaining it (`TPanickedAbility.Expand`) and losing panic (`RemoveAbility` + `Changed`, Healing's
  path) both recompute morale mid-battle.
- **Rally's class** is `TEnhancementAbility` with a run-time VMT copy (GetMem at registration,
  `VMT-0x40..VMT+0x10C`, parent link kept so `IsClass` still holds) whose `+0xA0`/`+0xA4` are the
  auto-resolve prefetch/execute: `TFastCombatUnit.fcExecute` asks every ability the unit holds.
- **The AI rule** (`rally_value`, both AIs): any panicked ally in range → rally (value 1000 per
  panicked ally + 300 per unbuffed); otherwise rally for the morale only when an enemy is within 6
  hexes and the enemy side cannot panic anyone — no Cause Fear unit, and no caster who could cast
  Terror (105): researched (or the engine's know-every-spell case) and a hero/leader with Spell
  Casting or a unit with Spell Casting ≥ Terror's tier (live `TSpell+0x21`). Manual combat: a
  type-1 move on itself after `build_ai_selfheal.py`'s proposal (`0x0041921A`), executed by that
  script's executor, which accepts Rally. Auto-resolve: one `TFastCombatCommand` per turn.
- **Distance:** `dHXtoHN < 127` from the units' HS positions (`[obj+0x60]`, VMT `+0x74`/`+0x78`).
  Auto-resolve has no positions (`+0x60` is a flag byte of `TFastCombatUnit`): every ally counts.
- **RNG:** one draw per ally in range, hoisted out of the panic test; P1 synced in the tactical event
  (RandSeed saved/restored), P2 raw in auto-resolve. `rng_audit.py --owners` names both sites.
- **Records:** Rally from Forestry's (cost 12, Healing's; mask `0x03FF`; Magic column; 0 % Hero
  Offers row); Rallied from Panicked's (mask 0, as Embrittled). LADDER `0xC4`.
- Launch-proved 2026-10-21. Unproven without a battle: the click, the event's early exit, the AI
  move values (DV 1000/300 through `DVtoDEV`/`tcDVtoDEV`) against real alternatives.
- **v2 — once per battle and per unit.** Owner 2026-12-13: "useable only once per battle - or per
  Day if that's easier". A day's limit needs a saved per-unit flag like Healing's
  (`THealingAbilityData` `+0xC`, re-armed by `NewTurn`; Healing and Dispel Magic are the only vanilla
  once-a-day pair, `11-engine-internals.md`); a per-battle mark was free, so that is what v2 is.
  - **The mark:** bit 3 (`RALLY_SPENT`) of byte 2 in the per-battle combat-unit slot
    (`combatunit_slot.py`) — `+0x6A` on a `TTacticalCombatUnit`, `+0x66` on a `TFastCombatUnit`.
    The slot is zero-filled when the object is built and is never saved, so the mark starts clear in
    every battle. The byte's other users (Mirror Image's draw marks, bits 0–2) touch it only with
    masks, and nothing clears bit 3. No instance size changed, no cave moved, the RNG sites are the
    same two.
  - **Three gates**, each the only way past for its callers:
    * the pinned stubs `0x558B2400` (rally_effect) and `0x558B2408` (rally_value) now jump to
      `rally_gate_effect` `0x558B2A10` and `rally_gate_value` `0x558B29F0`. The value gate returns
      0 for a spent unit, so `cave_fcpre` offers no command and `cave_aiprop` proposes no move. The
      effect gate sets the mark and runs `rally_effect`; a unit already marked gets nothing. EDX
      names the class (0 auto-resolve, 1 tactical), as every caller already passed it, and the
      object is the combat unit itself on every path — the command list's `+4` (its `Create` stores
      its ECX argument there), the event's user, TCAI's unit — checked against the vanilla bytes.
    * `rally_click`'s `HasAbility` call is `rally_gate_click` `0x0043BAA0`: holds Rally **and** has
      not rallied. A spent unit's click does nothing, like any other refused click.
  - **Per unit:** two Rally units in one army each keep their own. A unit that an ally's Rally
    buffed is not marked, so it may still use its own.
  - **Unchanged:** `rally_value`, `rally_effect`, `cave_te`, `cave_aiprop`, `cave_fcpre`,
    `cave_fcexec` and the AI rule; a unit now simply holds its one Rally for the battle.
  - **Card:** `build_rally_pfs.py` record 204 gains "Once per battle." A Rallied record already in
    the file keeps its own sound and sprite tags (`KEEP_LIVE`): they were retuned there after the
    first build (sprite at +14 against Panicked's +8), and a plain re-apply would have reset them.
  - **Proved without the game:** `--emulate` (unicorn) runs the three gates on stub objects; the
    apply changed only the two stub targets, four bytes of `rally_click` and the three gate caves.
  - **Applied 2026-12-13**, under the owner's rule of that day (`CLAUDE.md`: applied is the default
    when he names a change). Launch-proved the same day, game and editor. **Unproven:** the limit has
    not been seen in a battle, and Rally itself has never been run in one, in either form.

## The combat-unit slot — one dword of per-battle state on every combat unit

`build_combatunit_slot.py` (layout `combatunit_slot.py`), applied 2026-10-21: the two combat-unit
leaf classes each grow by one dword at their old instance end — `TTacticalCombatUnit` (AoWTCPCK, VMT
`0x00412B4C`) 0x68 → 0x6C, `TFastCombatUnit` (AoWEPACK, VMT `0x5571D4BC`) 0x64 → 0x68 — by rewriting
`[VMT-0x1C]`. ClassCreate zero-fills the whole instance and combat objects are rebuilt for every
battle, so the dword starts at 0 in each fight and is never saved. Byte 0 is Mirror Image's images
used, byte 1 Skirmisher's "attacked this round", byte 2 the draw marks of Mirror Image's Show wrapper (bit 0 the copies, bit 1 a Stone Gaze statue,
bit 2 `build_unit_vfx.py`'s header; every access masked),
byte 3 Lucky's "spent this battle" (2026-10-22). Byte 2's bit 3 is Rally v2's "has rallied this
battle" (2026-12-13), which leaves bits 4–7 of that byte as the only free
bits: the next feature needing a whole byte, or a per-round byte, grows the dword again. Neither
class has a subclass (scanned), so no inherited field can sit at the old end. Undo its users first.

## Skirmisher — an attack costs 12 moves instead of the turn (`0xC4`)

`build_skirmisher.py` (AoWEPACK registration + AoWTCPCK) and `build_skirmisher_pfs.py` (key 206),
applied 2026-10-21. Owner's design: after a melee or ranged attack the unit keeps its movement less
12 points, once per round. Manual combat only — auto-resolve has no movement.

- Vanilla ends a turn by zeroing `[unit+0x5C]`: `TCMeleeMoveTE.LastMove` `0x004097CA` and
  `TCAbRangedTE.Execute` phase 0 `0x0040B6F6`. For a Skirmisher both now store `max(0, moves − 12)`
  and set the slot's byte 1; a ranged use counts only for an attack category (not a spell, not
  `AbilTypes` 0 or 4 — Healing, Rally and other touches end the turn as before).
  `TTacticalCombatUnit.NewTurn` (`0x0041CF7D`) clears the mark with the refill.
- Once per round is three gates on the mark: `MeleeMoveTC`'s entry (the sole creator of the melee
  event, wall smashing included), `AbRangedTC`'s entry (attack categories only) and
  `TCAI.CheckUnit`'s entry (mover = `TList.Get([cai+8], [cai+0x20])`; it ends `ret 0x1C`, asserted
  with the other two epilogues). The cursor glyph is not gated: a marked unit still shows the attack
  cursor and the click does nothing.
- Record from Forestry's, cost 12, Wayfaring column, 0 % Hero Offers.

## Searing Aura — enemies within 2 hexes may catch fire each turn (`0xC5`)

`build_searingaura.py` (AoWEPACK) and `build_searingaura_pfs.py` (key 207), applied 2026-10-21.
Owner's design: at the start of the holder's own turn every enemy within 2 hexes rolls Fire
Strike's ignite roll (widened from adjacent the same day, `RADIUS` in the script).

- `TCombatUnit.NewTurn` → `TAbilityOwner.TriggerNewCombatTurn` calls every held ability's VMT
  `+0xF8` `NewCombatTurn(ability, unit, CL = player)` — Burning ticks the same way. The ability object
  gets a run-time VMT copy (as Rally's) with `+0xF8` → `cave_aura`; no hook site.
- The roll is the enemy's own `ExecuteDamageEffectsRole` (combat VMT `+0x118`) with mask 1 and, on
  success, `ExecuteDamageEffects` (`+0x128`): Fire Immunity, Fire Protection and the live roll
  tuning come for free. Reach: hex distance 1–2 (`dHXtoHN < 19`) in manual combat; `TAbility.fcValidRoundDistance`
  (fast combat's melee reach) in auto-resolve.
- RNG: the roll is HitRole, P2 COMBAT RAW in both combat systems. In manual combat the raw seed is
  the turn-start anchor `build_replay_turnseed.py` draws and records (`01-combat-maths.md` §14), so
  the battle replay rolls the same. The 24 B of `nop` at `0x558B3216` held a per-roll synced
  re-anchor until 2026-11-05; they keep Thaumaturgy's site `0x558B3237` in place.
- Record from Forestry's, cost 12, Melee column, 0 % Hero Offers.
- Launch-proved with Skirmisher 2026-10-21. Unproven without a battle: the timing against
  Burning's own tick, and how often it catches.

## Lucky — once per battle lethal damage leaves it at 1 HP (`0xC9`)

`build_lucky.py` (AoWEPACK) and `build_lucky_pfs.py` (key 211), applied 2026-10-22. Owner's idea
from the Good-race round. It covers every damage source, spells and Burning included (owner,
2026-10-22).

- One HP step for every damage source in both combat systems: `TCombatObject.ExecuteDamage` (VMT
  `+0x124`) takes dealt = min(damage, HP), writes HP − dealt and calls DestroyObject at 0. Strikes,
  shots and spells reach it through DoDamage (`+0x108`), Invoke Death too (DoDamage for the full
  HP), Burning through `+0x124` directly; manual combat's `TTacticalCombatUnit.ExecuteDamage` calls
  it inherited and only afterwards asks GetEnabled to pick the flinch or the death animation.
  Callers test "alive" after the call, so nothing treats the unit as dead first.
- Hook `0x55726C8A` (10 B, the min) → `cave_clamp`: a lethal hit on a combat unit holding `0xC9`
  whose slot byte 3 is still 0 sets the byte and deals HP − 1. A unit already at 1 HP takes 0.
- Self Destruct's own blast (`0x55768A05`, `call [ecx+0x124]` on the user) spends the luck first,
  so the blast still kills its user.
- Not covered, being no damage: a unit destroyed with the object it is bound to
  (`TCombatUnit.ObjectDestroyed`), a possessor consumed by Possess, Decay at battle end.
- No RNG. Record from Forestry's, cost 8 (a placeholder), Resistances column, 0 % Hero Offers.
  Heroic options: Halfling Slinger 3, Halfling Cleric 3, Halfling Swordsman 2, Halfling Rogue 3,
  Leprechaun 2 (`build_heroic_options.py`, not applied). Launch-proved 2026-10-22.

## Smoky Haze — enemies within 2 hexes may be poisoned each turn (`0xCA`)

`build_smokyhaze.py` (AoWEPACK) and `build_smokyhaze_pfs.py` (key 212), applied 2026-10-22. The
poison twin of Searing Aura and Rime Aura, owner's request (proposed as "Miasma", renamed because
that name suits a strategic spell): at the start of the holder's own turn every enemy within 2 hexes
rolls Poison Strike's roll.

- Rime Aura's script with effect mask `0x10`: `ExecuteDamageEffectsRole`'s poison branch (Poison
  Immunity `0xA` refuses, effect word `0x55781E18` = `0x10`); `ExecuteCombatDamageEffects` turns
  bit `0x10` into Poisoned (`0x60`).
- RNG as the other auras (padding at `0x558B4D16`).
- Record from Forestry's, cost 12 (a placeholder), Melee column, 0 % Hero Offers. Heroic options:
  Spider Queen 3, Doom Bat 2, Goblin Shaman 2, Goblin Wyvern Rider 2, Undead Reaper 2, Bone Horror 3,
  Mummy 1 (`build_heroic_options.py`, not applied). Launch-proved 2026-10-22.

## Rime Aura — enemies within 2 hexes may be frozen each turn (`0xC8`)

`build_rimeaura.py` (AoWEPACK) and `build_rimeaura_pfs.py` (key 210), applied 2026-10-22. The cold
twin of Searing Aura, owner-approved: at the start of the holder's own turn every enemy within 2
hexes rolls Cold Strike's roll.

- Searing Aura's machinery unchanged (run-time VMT copy, `+0xF8` NewCombatTurn → `cave_aura`; reach
  `dHXtoHN < 19` in manual combat, `fcValidRoundDistance` in auto-resolve) with effect mask 2
  instead of 1. Mask 2 is `ExecuteDamageEffectsRole`'s cold branch (Cold Immunity `8` refuses, Cold
  Protection raises the resistance, effect word `0x55781E24` = 2); `ExecuteCombatDamageEffects`
  turns bit 2 into Frozen (`0x5F`) and removes Burning.
- RNG as Searing Aura's (padding at `0x558B4516`).
- Record from Forestry's, cost 12 (Searing Aura's — a placeholder, the owner gave none), Melee
  column, 0 % Hero Offers. Heroic options: Yeti 3, Glacier Drake 2 (`build_heroic_options.py`,
  not applied). Launch-proved 2026-10-22.

## Mirror Image — each image absorbs one strike or shot (`0xC6`)

`build_mirrorimage.py` (AoWEPACK + AoWTCPCK) and `build_mirrorimage_pfs.py` (key 208), applied
2026-10-21. Owner's design: a multi-level ability, up to 20 levels at 4 points each; the holder
enters each battle with one image per level, every incoming strike and shot misses and deletes an
image, and the images return for the next battle.

- A plain `TMultiLevelAbility` (cap 20, `Put(1..20, 4)`) registered at `0x557BCD0E`, with a run-time
  copy of the class VMT whose `+0x10C` GetLevelName gives "Mirror Image I".."XX" (level 0 plain).
  The cap `[+0x28]` is a dword but the level is a byte (`movzx` in GetLevel, `inc byte` in Expand,
  streamed as tag `0x0A`): 255 is the hard limit for any multi-level ability.
- The miss: both damage-roll calls in `TDamageCA.Generate` / `GenerateEx` (`0x55729C4E`,
  `0x55729CCA`, `call [edi+0x110]` / `+0x114`) go through `cave_absorb`. A `TStrikeCA` or
  `TRangedAttackCA` against a combat unit with images left returns 0 damage and spends one (slot
  byte 0); zero damage also skips the effect roll. Spells (`TCombatSpellCA`), Turn Undead, Self
  Destruct, touch abilities and Burning are not attacks and pass. Both combat systems.
- The images: `TTacticalCombatUnitHS.Show` (VMT cell `0x00412DB0`) is wrapped. For each image left
  the original Show runs with a displaced origin while slot byte 2 is set; during those passes the
  six body draws go through `build_unit_vfx.py`'s `vfx_core` (`0x0044C800`) at opacity 128/256 and
  the overlays (status animations, health bar) are skipped (`0x0042274B` → the try block's exit
  `0x00422B00`). The unit itself is drawn last, on top; `ShowShadow` is separate, so images cast
  none. Offsets: three ellipses of 6, 6 and 8 positions (x radius 10/18/26 px, y half), outer ones
  lost first.
- Fixed 2026-10-29: the copies were drawn through image VMT `+0x9C` ShowTransparent (ILPACK's
  50 % blend). For `TRLESprite08`, 16 048 of the 17 676 unit sprites, that slot is
  `TLibraryImage`'s empty stub (`0x5520E85C`, `ret 4`), so most units' copies were not drawn.
  `vfx_core` lets the engine draw the image normally and blends the changed pixels half-way back,
  for every sprite class (`02-abilities-modded.md`, "How invisible and Mistform units look").
  Without `build_unit_vfx.py`'s header the copies fall back to `+0x9C`.
- A unit holding Petrified is marked a statue (slot byte 2 bit 1) while Stone Gaze's AoWTCPCK header
  is present; its body draws then get Stone Gaze's tint (see "Stone Gaze"), its copies at 128/256.
- While `build_unit_vfx.py`'s header is present every live unit is marked with bit 2, and a body
  draw that is neither a statue nor a copy goes to that script's Invisibility / Mistform draw
  (`02-abilities-modded.md`, "How invisible and Mistform units look"). `cave_show`, `cave_draw`
  and `cave_skip` are pinned and `cave_draw` jumps to the dispatch `cave_disp` (`0x43C170`:
  statue > copy > VFX > plain); the offsets are the data cave `cave_offs` (`0x43C200`).
- Undo order: none. `cave_disp` tests `build_unit_vfx.py`'s header before calling `vfx_core`, and
  no unit is marked without its script's header. `checks()` refuses to apply while a header is
  present but `vfx_core` or Stone Gaze's colour table (`0x0043CB00`) holds other bytes than those
  scripts build.
- RNG: no draw. An absorbed attack skips the defender's raw roll, decided from replicated state.
- Record from Forestry's, cost 4, Resistances column, 0 % Hero Offers. The editor's medal filter
  takes up to 20 levels per Add (`MAX_STEPS`, was 8).
- Launch-proved 2026-10-21. Unproven without a battle: how the copies look (the pixel offsets were
  chosen blind) and whether any partial redraw leaves traces outside the unit's own rectangle.

## Mental Discipline — no command, possession or turning (`0xC7`)

`build_mentaldiscipline.py` (AoWEPACK) and `build_mentaldiscipline_pfs.py` (key 209), applied
2026-10-22. Owner's design: the holder cannot be targeted by Charm, Seduce, Dominate (the command
trio), Possess or Turn Undead. No effect on fear: Fearless covers that (owner, 2026-10-22).

- Untargetable: every touch ability's CanTouch (VMT `+0x11C`) calls `TTouchAbility.CanTouch`
  `0x557682AC` first with the ability unchanged in EAX, and that is the target pick of the
  manual-combat click, the tactical AI and the auto-resolve AI. Its entry refuses a holder for ids
  `0x1C`, `0x1D`, `0x26`, `0x6A`, `0x94`. "Can Command Undead" (`0x88`) is not in the trio.
- The Turn Undead combat spell has no target filter in vanilla (a living target is accepted and
  nothing happens). Its two undead tests treat a holder as living: `TTurnUndead.CreateCA`
  `0x557F7CA0` (no damage CA) and `fcGetDamageValueEx` `0x557F7D25` (AI value 0). The spell can
  still be cast at a holder and does nothing.
- The fear rolls, for reference: Cause Fear `TStrikeCA.Generate` `0x55766908` (`HitRole(10 − RES)`),
  Terror `0x557F99FF` tactical and `0x557F987B` auto-resolve (`12 − RES`); each reads RES with a
  7-byte `mov eax,<target> / mov edx,[eax] / call [edx+0x74]`, a clean hook site.
- No RNG.
- Record from Forestry's, cost 8 (Parry's — a placeholder, the owner gave none), Resistances
  column, 0 % Hero Offers. Launch-proved 2026-10-22.

## Stone Gaze — a facing enemy may be turned to stone (`0xCB`; status Petrified `0xCC`)

`build_stonegaze.py` (AoWEPACK + AoWTCPCK), `build_stonegaze_pfs.py` (keys 213, 214) and
`build_stonegaze_holders.py` (`Unitres.pfs`), applied 2026-10-22. Owner's design 2026-10-22.

- **Trigger.** A `TEnhancementAbility` registered at `0x557BCC9B` with a run-time VMT copy whose
  `+0xF8` NewCombatTurn is `cave_gaze`. It runs for the holder at every turn start and acts when the
  turn is an enemy player's, on each of that player's units. A dead or locked gazer does not gaze.
  Immune: Magic Immunity (`0x06`), Stone Gaze holders, war machines (`GetUnitType` 2), the already
  petrified.
- **Reach.** Manual combat: hex distance 1–6 and mutual facing — the victim lies in the gazer's 120°
  arc and the gazer in the victim's, each centred on its `TUnitHS+0x14` facing. Auto-resolve has no
  facing: every enemy in melee reach (`fcValidRoundDistance`), as the auras.
- **The arc rule.** The arc's edges run along hex directions F−1 and F+1, so "half or more of the hex
  inside" is exactly "the cube vector lies in the closed cone of those two directions": two sign
  tests on (q, r, s), odd-q offset → cube `q = x, r = y − (x >> 1)`. Proof: exact polygon clipping
  of every hex within radius 6 for all six facings (756 hexes) agrees with the cone test with no
  mismatch; the hexes on an edge line are exactly 50 % inside and count.
- **Roll.** A 50 % proc (`RandInt(2) == 0`), then `HitRole(8 − RES)` = 90 − 5·RES %, clamped 10–90.
  RNG as the auras: proc `0x558B53D3`, HitRole call `0x558B53F1`, padding at `0x558B53B6`.
- **Petrified** is a second `TStunnedAbility` (mode 3, the whole battle) whose VMT copy's `+0x60`
  gives +8 DEF (Stunned's −4).
  - `TCombatUnit.GetLocked` (`0x55724BA4`) answers true for it, so in both combat systems the unit
    cannot act or retaliate and its turn passes, as a stunned unit's. It stays attackable.
  - Dead for the result: `GetUndestroyedConquerObjects` (`0x55726E5B`) skips it, and CheckTerminate,
    UpdateStatus, `TFastCombat.Execute` and the combat log all count with it. The gaze calls
    CheckTerminate after petrifying, so turning a side's last free unit to stone ends the battle.
  - After the battle: `TCombat.Terminate`'s entry (`0x557274B8`) destroys the statues of every side
    with no counted unit left, holding `[combat+0x34]` at 1 so the deaths' CheckTerminate calls
    return at once. Not at Finalize: `TTacticalCombat.Finalize` frees the combat map before
    `TCombat.Finalize` runs. The winners' statues lose Petrified in Finalize's CombatDone pass (mode
    3) and leave as flesh with the HP they had. A battle that ends with free units on both sides (a
    fallen leader, a flight) kills no statue. A losing side's petrified Leader dies, through the
    fallen-leader list.
  - Removal: Remedy (`TRemedy.ExecuteSpell`'s last RemoveAbility, `0x557E741E`) and Dispel Magic,
    ability and spell (`TDispelMagicCA.Execute` `0x5576CAD5`, unconditional), just past the 30
    bytes `build_combatlog_actions.py` asserts from `0x5576CAB7`.
- **The look.** Each statue pixel is drawn as the beige-grey for its 6-bit luminance, from Stone
  Gaze's colour table (AoWTCPCK `0x0043CB00`, pinned: 64 RGB565 then 64 RGB555 entries). Mirror
  Image's Show wrapper owns the six body-draw hooks; it marks a statue (slot byte 2 bit 1) only
  while Stone Gaze's header "SGZ1" (`0x0043C800`) is present, and its dispatch then draws it through
  `build_unit_vfx.py`'s `vfx_core` with the table as the colour map: opacity 256, 128 for the
  statue's Mirror Image copies. Any sprite class; a pixel format other than 565/555 draws normally.
  No overhead icon: neither status-icon list names `0xCC`.
- Fixed 2026-10-29: the tint was `tint_draw` (`0x0043C810`), a copy of ILPACK's RLE16 sprite draw
  that tints only `TRLESprite16`/`TTransparentRLESprite16`; 16 048 of the 17 676 unit sprites are
  `TRLESprite08` and 772 `TSprite16`, which drew untinted. `tint_draw` is kept as the fallback for
  when `build_unit_vfx.py`'s header is absent (16-bit RLE only, a statue's copies opaque).
- **Data.** Stone Gaze's record from Forestry's, cost 32 (Doom Gaze's), mask `0x3FF`, Magic column,
  0 % Hero Offers; Petrified's from Stunned's, mask 0, empty image list. Holders: the Basilisk (65)
  base set and the Halfling Cockatrice Hussar (99) gold set swap Doom Gaze for it; the Beholder (24)
  base set gains it. These three were every Doom Gaze holder; the Beholder is now the only one.
- Launch-proved (game and editor) 2026-10-22. Unproven without a battle: the gaze in play and the
  statue deaths inside Terminate.

## Living Flame — fire heals the unit (`0x52`)

`build_livingflame.py` (AoWEPACK; registration + the battle heal), `build_livingflame_pfs.py`
(key 92), `build_livingflame_holders.py` (Unitres), applied 2026-10-22. Owner's design: the Fire
Halo spell is renamed Living Flame and fire heals its target; the creatures whose life essence is
fire get the same as a passive. The spell side is `04-spells-modded.md`, "Living Flame".

- Two abilities, one name. The spell's enchantment `0xA3` cannot be innate (Liquid Body's reason:
  `GetSourceName` dereferences the cast record with no nil check; Dispel and Magebane count it), so
  Fire Elemental (226), Fire Sprite (228) and Salamander (58) carry the passive `0x52` on their
  base owner (tag `0x19`). All three already had Fire Immunity and Fire Strike.
- Effect: either id makes a hit that is fire and nothing else heal the holder instead of harming it
  — in battle `build_livingflame.py`, on the map `build_firefeed.py` v3. Mixed hits harm.
- Registration at `0x557BCC84` (the last direct `call RegisterAbility`), mask `0x03FF`. Record from
  Forestry's, cost 20, Resistances column, Hero Offers 0 % except Azracs 10 % (owner).
  Launch-proved 2026-10-22.

## Thaumaturgy — +1 attack per level on every effect it inflicts (`0xCD`)

`build_thaumaturgy.py` (AoWEPACK), `build_thaumaturgy_pfs.py` (key 215) and the shared site table
`thaum_chain.py`, applied 2026-11-01; the script docstring lists every site. Owner's design: each
level adds 1 to the attack of every special effect the holder inflicts (Holy Strike's Vertigo
10 → 11 at I, 18 at VIII). Damage and to-hit are untouched.

- **Mechanism (the owner's idea): a momentary RES penalty on the target.** The three strategic RES
  getters (`TUnit`, `THero`/`TLeader`, `TAdjustableUnit`) are reached only through four VMT cells
  (`+0xCC`; no direct caller in any module). The cells point at wrappers that subtract the BSS byte
  `0x558FAED2` after the getter's clamp. A roll site that holds both attacker and target writes the
  attacker's level there, makes the one RES read the roll needs, and writes 0.
- **The attacker is not in the roll itself.** The six damage-effect rolls run in the target's
  `ExecuteDamageEffectsRole`. Combat reaches it only as VMT `+0x118` from `TDamageCA.Generate` /
  `GenerateEx`, so those two calls are the window for every strike, missile, breath and damaging
  spell, in both combat systems.
- **Covered:** the six damage effects, Cause Fear, Entangle Strike, touch attacks (the roll and both
  AI odds functions), Slow, Entangle, Mind Decay, Terror, Curse of Lethe, Searing Aura, Rime Aura,
  Smoky Haze, Static Shield's stun, Stone Gaze, Eldritch Strike (2026-11-02), Thousand Threads (2026-11-16), Dread Aura (2026-12-13). Not storms, Holy/Evil
  Woods or poison plants: no attacking unit.
- **A real debuff status would cost more:** `TUnit` caches its ability RES bonus at `+0x46`
  (`TUnit.Changed`), so every roll would need two `Changed` calls, and a second stateful id.
- ⚠ **Ten windows sit inside other features' caves** (`thaum_chain.SITES`). Each owner accepts the
  call as applied and refuses `--undo` or a re-tune while it is there: undo `build_thaumaturgy.py`
  first, then re-apply it after the owner.
- Levels I–VIII at 6 points each (owner 2026-11-01: about Marksmanship's strength, far more with an
  effect such as Cold Strike's). Record from Forestry's, Magic column. Hero Offers 25 % for Elves,
  Dark Elves, High Men and Undead, 10 % for the other races (owner). LADDERs `0xCE`. The combat log prints RES − N, as it prints RES − 4
  for Weakness. No RNG.
- **Holders** (`build_thaumaturgy_holders.py`, `Unitres.pfs`, owner 2026-11-02): II on the base for
  the Beholder, Spider Queen, the Frostling, Lizardman, Orc and Goblin Shamans, Elf Druidess, Frost
  Queen and Leshy. The Human Charlatan has none on the base, I at Copper, II at Silver, III at Gold
  (and IV heroic in its Always set until that left, 2026-12-15). The Beholder's base owner is also Stone Gaze's: `build_stonegaze_holders.py` reads it
  "installed, re-saved since", and its `--undo` clears only its own bit.
- The level records sit under tag `0xFF` as small directory entries. The engine writes a tag above
  `0x7F` wide (`SaveToStream` `0x5550FD32`) but reads a small tag with `movzx` (`0x5550FCA9`), so
  both forms load.
- Launch-proved 2026-11-01. The wrapper and two windows were run under unicorn with stub objects.
- Unproven risk: the byte is not keyed to a unit, so a window that read another unit's RES would
  lower it too (every window was checked to read only its target's), and an exception inside a
  window would leave every RES lowered until the next window clears it.

## Void Sickness — −3 maximum HP and MV a level, each level 3 turns (`0x66`–`0x68`)

`build_voidsickness.py` (AoWEPACK), `build_voidsickness_pfs.py` (keys 112–114) and two
`build_pfs_typos.py` rows (`Spells.pfs` 44 Warp Party, 48 Town Gate), applied 2026-11-02; the
docstring holds the addresses. Owner's design 2026-11-02: each level gives −3 maximum HP and −3
maximum movement points, never below 1 HP or 5 movement, at most 10 levels, and each level keeps
its own duration. Every unit Warp Party or Town Gate moves gains a level, and so does a target of
Eldritch Strike. v1 (the same day) gave −1 Attack, Defence, Resistance and Damage instead; the
owner switched it.

- **One ability per turn left** (the owner's idea): `0x66` 1 turn, `0x67` 2, `0x68` 3, each a
  `TMultiLevelAbility` (cap 10, every level costs 0) on one run-time VMT copy. A new level joins
  `0x68`. The card reads "Void Sickness III (2 turns)". Mask 0, type byte 1: a status, offered and
  assignable nowhere.
- **The cap:** the three hold at most 10. A level gained at 10 takes one off `0x66`, else off `0x67`
  (owner); when all ten are in `0x68` the new one is lost.
- **The maxima:** the `GetHits`/`GetMoves` cells (VMT `+0xD0`/`+0xD4`) of `TUnit`, `THero`,
  `TLeader` and `TAdjustableUnit` point at wrappers that call what the cell held and take 3 per level
  of the three stacks together (one walk of `[unit+0x10]`): max(value − 3·levels, min(value,
  floor)), so a value already under the floor is not raised. No module calls these methods directly;
  combat units forward to them, so the card, the turn refill and heal, the HP and MV setters'
  clamps, both combat systems and both AIs see the lowered figure.
- **Current HP and MV are not touched** when a level arrives or fades (owner). A unit can show
  more HP than its maximum until it is next healed or hurt (both clamp); the next turn's move
  refill uses the new maximum.
- The VMT copy's `+0x5C`..`+0x68` return 0 (v1's stat penalty).
- **The tick:** VMT `+0xAC` NewTurn. `TPlayerControl.NewTurn` broadcasts message `0x20020002` with
  the player's id; `TAbstractUnit.MsgProc` runs `TriggerNewTurn`, which visits the held ids in
  ascending order. On the owner's own turn (`CL == [unit+0x24]`, `TAbstractUnit.NewTurn`'s test) a
  stack is removed and its levels are written into the next lower id, which the same pass has
  already emptied.
- **Sources:** Warp Party at `TWarpPartyTE.Process`'s `MoveTo` call (the army's units, before the
  move); Town Gate at `TTownGate.ExecuteTE`'s `ValidateSelection` call (the selected units, which
  all three of its branches move). In battle, bit `0x8000` of a damage action's effect word
  `[CA+0x13]` lands at the exit of `ExecuteCombatDamageEffects`; the word is rolled in `Generate`,
  saved with the action and replayed as rolled. `add_void` is pinned at `0x558D0000` for another
  source.
- ⚠ **Coupled:** the `TUnit` cells held `build_heroicchoice.py`'s `cave_hits`/`cave_moves`, the
  `THero`/`TLeader` move cells `build_haste_moves.py`'s `cave_hmoves`; their dry runs now read those
  cells FOREIGN and refuse `--apply`/`--undo`. Undo this script first, re-apply it after them.
- Emulated under unicorn (`--emulate`, 47 cases, the wrappers with their held targets stubbed).
  Launch-proved 2026-11-02, game and editor; the registry and the eight cells read from the running
  game (`AoWEPACK.dpl` rebased to `0x00E20000`).
- Unproven in a game: the turn shift, both spells, the wrappers over the real targets, the card text.

## Eldritch Strike — a strike that adds Void Sickness (`0x69`)

`build_eldritch.py` (AoWEPACK), `build_eldritch_pfs.py` (key 115), `build_eldritch_holders.py`
(`Unitres.pfs`), `build_zigail_eldritch.py` (`User/Zig.ail`) and the Valkyrie's row in
`build_heroic_options.py`, applied 2026-11-02. Owner's design 2026-11-02: as Cold Strike, each hit
that passes "a check of +10 resistance" (Vertigo's effect attack of 10, confirmed) adds one level
of Void Sickness. Single level.

- **The roll,** at `TStrikeCA.Generate`'s exit (`0x55766969`): the strike landed, the striker holds
  `0x69` (item-aware), the target is a `TCombatUnit` without Magic Immunity → `HitRole(10 − RES)`,
  100 − 5·RES %, clamped 10–90. A pass sets `VOID_BIT` in the effect word and
  `build_voidsickness.py` lands the level. A blow Mistform or a Mirror Image takes carries none.
- **Thaumaturgy:** the RES read is `thaum_chain.py`'s eighth site (`0x558D0891`, `res_ebx_esi`), so
  build_eldritch.py refuses `--undo` while `build_thaumaturgy.py` holds it.
- RNG: P2 COMBAT RAW (HitRole is in the RAW list; the host, `TStrikeCA.Generate`, makes vanilla's
  Cause Fear and Entangle Strike rolls the same way). Every gate is replicated state.
- **Data:** cost 16, mask `0x3FF`, Melee column; Hero Offers 10 % for Dark Elves and High Men, 0 for
  the rest. Base set: Frostling Nordic Glow, Leprechaun, Incarnate, Undead Wraith. Items: Eldritch
  Blade, Eldritch Trident, Blade of Erebus, Spectral Krisknife, Mind Flicker Blade. Heroic: the
  Charlatan's option 3 (the owner's Swimming, HP +4, MV +4) gains it; the Valkyrie's empty slots
  took option 1 Eldritch Strike, 2 Skirmisher MV +4, 3 Holy Champion ATK +2 (owner).
- **Open, for the owner (2026-12-17):** the live `Ability.pfs` record 115 holds cost 4 (tag 6 =
  `04 00 00 00`), not the 16 that this section, `build_eldritch_pfs.py` (`COST_POINTS = 16`),
  `herodlg_cats.py` and `00-INDEX.md` state. No build script writes 4;
  `build_eldritch_pfs.py`'s dry run reports the record as "PRESENT, differs", and its `--apply`
  would write 16 again. Which cost is meant?
- The combat log does not print the level: its effect loop reads bits 0..7.
- Couplings: `--apply` needs `build_voidsickness.py`, whose `--undo` refuses while this is applied.
- Emulated (26 cases, with and without the Thaumaturgy window); launch-proved, game and editor.
- Unproven in a game: the roll in battle, the item grant, the two heroic picks.

## Mentor — a capped unit trains a party member (`0x86`)

`build_mentor.py` (AoWEPACK) and `build_mentor_pfs.py` (key 144), applied 2026-11-05. Owner's
design 2026-11-05: a unit at the 200 XP cap may give another unit in its party 30 XP for 40 of its
own; it loses Mentor when it does and regains it on reaching 200 again. No movement is needed or
spent (owner, 2026-11-06: losing Mentor already limits it). The script's docstring holds the
addresses, caves and `--undo`.

- **Held exactly while XP = 200.** `TUnit.SetExperience`'s clamp (`0x557828C5`, live 200, vanilla
  255) jumps to `cave_xp`, which sets the bit at ≥ 200 and clears it below. Every XP source passes
  there and it runs on every peer, so gaining and losing need no event. `THero` has its own
  setter: heroes and leaders never hold it. A unit already at 200 when this was applied gains it
  at its next XP award.
- **The click** (unit window or banner): `GetControlType` answers 1 only on the world map, for the
  seat to move, with another `TUnit` below 200 in the party, and while the drop keeps
  the unit heroic (tier × `HEROIC`; never binds at tiers 1–4). `Activate` is
  `THealingAbility.Activate` minus the resource strings: Healing's generic picker ("Select unit
  for Mentor"), whose rows our `CanSelectUnit` limits to valid pupils.
- **The lesson is a `THealingTE`** with both owner bytes `| 0x40`; `cave_te` (on `Execute`'s
  `TTokenEvent.Execute` call, `0x5576C701`) sends a flagged event to `mentor_exec`, which re-checks
  everything, then mentor −40 (bit cleared), pupil +30 (clamped; at 200 it gains Mentor).
  Reusing the vanilla class keeps the wire, PBEM and replay formats.
- Mask 0, no cost: never offered, on items or in the editor. The AI never uses it, as it never uses
  Healing on the world map. RNG: none.
- Couplings: `THealingTE.Execute` also holds `build_abilityte_itemgrant.py`'s call at `0x5576C773`
  and `SetExperience` `build_copper_medal.py`'s at `0x557828F4` (separate bytes). `HEROIC` is
  baked from `build_copper_medal.py`'s `0x55813080`: after re-tuning it, re-run `--apply` here.
  The caves sit at pinned addresses (`PINNED`), so a shrunk cave is rewritten under the hooks.
- Hazard: the 2026-11-05 build zeroed the mentor's movement and refused one without movement.
  Every peer runs the lesson, so both sides of a game need the same build.
- Emulated (52 cases: the bit, the click gate, the picker, the event and its routing, the
  registration's two VMT copies); launch-proved, game and editor.
- Unproven in a game: the picker opening and closing, the event reaching other peers, the unit
  window refreshing after the lesson.

## Reforming Flesh outside combat, and Cursed (`0xB1`, 2026-10-30)

`build_reformingflesh.py` v5 (AoWEPACK), cards in `build_pfs_typos.py` (`Ability.pfs` 187 and
Cursed's 103). Owner's design: a unit that heals 4 HP a round should not leave a battle hurt.
Unless Cursed, a Reforming Flesh unit now heals fully when a battle ends, after any world-map
damage it survives, and at the start of each turn, besides +4 per combat round. Storms and hazards
still deal their damage and can still kill. Cursed (`0x5D`, a 3-day status) switches all of it off.

- One routine, `cave_full`, heals a unit that has `0xB1`, is not Cursed, is alive and is hurt.
- Battle end: `TCombatUnit.CombatDone` (`0x55724B67`), run by `TCombat.Finalize` for every combat
  object in both combat systems (`TTacticalCombatUnit`'s slot is an import thunk to it), after
  `TriggerCombatDone` has removed the battle-only statuses. A curse from that battle blocks it.
- World-map damage: the end of `TArmy.Validate` (`0x5578D01E`), which every map damage source
  calls once its dead are removed: storms, map fire, vortex, town quake, poison plants, holy and
  unholy ground, Awaken Volcano's lava, falls and hazards. Death Storm and Evil Woods curse before
  it, so their curse blocks their own heal. Units in a battle are out of their armies, so it never
  heals mid-battle.
- Turn start: NewTurn's `mov edx,0x31` (`0x55780D9D`) becomes a call that passes `0xB1` for these
  units, which takes the Regeneration branch.
- **Cursed already blocked Regeneration in vanilla:** `TAbstractUnit.NewTurn` tests `0x5D` at
  `0x55780D8A` and skips every turn heal (natural, Regeneration, the Regeneration enchantment).
  Regeneration does nothing in battle, so nothing was added for it; Cursed's card now says so.
- Combat rounds: `cave_round` tests `0x5D` after `0xB1`. Cursed in battle lands on the strategic
  unit (`ExecuteCombatDamageEffects`, `0x55781FEE`), which the combat object's query reaches.
- Death-immune carriers (Nordic Glow, Incarnate, Bone Horror) cannot be Cursed by Death damage. The
  one other curse, Death Mastery's (`ExecuteDeathMasteryCurseRole @0x55780C80`, 12 − RES), has no
  immunity test but skips a unit whose alignment (vmt `+0xFC`) is 2 or more.

Unproven: in game. The four caves were run under unicorn from their real hook sites
(`--emulate`, 15 cases), and `--undo` round-trips byte-exact.

## Thunderstrike — a lightning strike that lands near its aim (`0x21`)

Scripts `build_thunderstrike.py` (AoWEPACK: registration, auto-combat), `build_thunderstrike_tc.py`
(AoWTCPCK: manual combat), `build_thunderstrike_pfs.py` (`Ability.pfs` key 43) and
`build_thunderstrike_units.py` (`Unitres.pfs`), applied 2026-11-20; the docstrings hold the
addresses, caves and `--undo`. `build_scripts/thunderstrike_emulate.py` runs every cave under unicorn
against a Python model. Owner's design 2026-11-20 (his rulings, three rounds of questions):

- **Numbers:** ATK 13, DAM 10, 1 strike, range 12 (band 3), type word `0x0004` (Lightning). A
  `TRangedAttackAbility` from the ranged ctor, registered at Call Flames' `call RegisterAbility`
  `0x5576F725`. Id `0x21`, one of the two gap ids left (`0x6E` is the last); no ceiling bump.
- **No flight:** `AbilTypes[0x21]` = 7, Call Flames' category: the strike is drawn on the target
  hex and lands when its animation ends. `MakeAbilPath` gives it Call Flames' "no path" (the aiming
  preview shows no line and no interception signs).
- **Scatter (manual):** the aimed hex 10 %, each of its 6 neighbours 7 %, each of the 12 hexes two
  away 4 %; a hex off the level, in column 0, on Border terrain or under the shooter gives its share
  to the aimed hex. One synced draw in `NextStrike`'s kind-7 case (P1). Lightning is not blown off
  course by Sand Storm (its deviation covers kinds 1–3).
- **Splash (manual):** every standing unit on the 6 hexes next to where the strike lands, own units
  and the shooter included, is struck at DAM 5 (the ability's damage byte halved around
  `CreateRangedAttackCA`), ATK 13 against DEF, each after vanilla's synced reseed. An empty landing
  hex still splashes. Walls are untouched.
- **Aiming numbers:** the first click on a hex in range shows each landing chance on the vanilla
  interception sign over the 19 hexes, the aimed hex's number including the invalid hexes' shares.
- **Auto-combat** (no hexes; owner's rule): seven groups at 10, 7, 7, 7, 4, 4, 4 %. Each group makes
  one full-damage check (group 1 on the target, then each on a different random unit not yet
  checked) until one lands, then two half-damage checks, each on a random unit not yet struck.
  Either side; never the shooter. P2 COMBAT RAW in the command, so the replay re-runs the logged
  CAs. In 3961 emulated battles of 1–13 units: the full strike hit the target 9 % of the time (10 %
  by construction), another unit 17 %, nothing at all 28 %; 0.84 half strikes per attack.
- **AI (manual):** vanilla never scores Call Flames' category. Thunderstrike's value is the expected
  strike over the 37 hexes within 3 of the aim: each hex weighs 2·p + the p of its six neighbours
  (p = 10/7/4 by distance from the aim), times `TCAI.EvalHex` for the unit there, own units against.
  It shoots from where it stands when that is positive. It aims only at units.
- **Art and sound** (owner: "the same graphic and SFX the Lightning Storm uses"): slot 0 is the map
  storm's bolt, `Effects\Lightn.ILB` frames 0–11 (its own flicker: a bolt at frames 0 and 5, the
  big one at 8, drawn only where the library holds an image); the sound is `SFX\ATTACK\LIGHTNG.WAV`
  (6.7 s, with its rumble). Auto-combat picture: Lightning Bolts' `Combat.ILB` 124.
- **Card:** "Invokes a lightning strike at long range, that may land up to 2 hexes from where
  it is aimed. Units next to where it lands take half damage." (13/10 on the card's generated line,
  `build_abilcard_lines.py`, 2026-11-21.) Cost 16, mask `0x03FF`; Ranged
  column (`herodlg_cats.py` 33), 0 % for every race in Hero Offers.
- **Carriers:** Dark Elf Storm Priest (145) and Air Elemental (224) at Gold; Druid (238) at base
  (both priests keep Lightning Bolts); Djinn (25) heroic option 3, which was Flying with DEF −2 and
  MV −4, is now Thunderstrike + Marksmanship 5 with HP +4 and RES +2. Units already on a map keep
  their abilities.
- **Proved:** launched on a hidden display from a copy in a throwaway prefix, game and editor: no
  error window, and the live registry holds `0x21` as `TRangedAttackAbility` "Thunderstrike", 13/10,
  band 3, Lightning, cost 16, mask `0x03FF`. Every cave matches its model under unicorn with the
  real hex geometry (`HSEPack`'s `CenterHNtoHX`, `dHXtoRad`, `HXtoHP`). `--undo` of all four scripts
  round-trips byte-identically on a scratch tree.
- Unproven, static checks cannot reach it: the bolt's placement and the numbers on screen, the strike
  and splash in a battle, and how the AI's weighting plays.
- Not a missile: `build_extrashots.py` and `build_sand_storm.py` list `0x21` in `NOT_MISSILES`
  (their sets come from a scan of the ranged ctor's callers, which finds it), so it gets no extra
  shots and Sand Storm never blows it off course.

## Ritualist speeds altars (`0xAF`, 2026-11-21)

`build_scripts/build_ritualist_altars.py`, applied 2026-11-21; the docstring holds the addresses,
the cave and `--undo`. Owner's design 2026-11-21: "the Ritualist ability giving a 50% chance for an
altar structure's cooldown to progress 2 turns instead of 1, if the remaining cooldown is long
enough to accommodate it". His rulings the same day:

- **Where:** a unit or hero with Ritualist in the army standing on the altar, and that army belongs
  to the altar's owner. An altar has no garrison apart from the army on its hex. Item-granted
  Ritualist counts (`GetAbilityEnabled`, VMT `+0x148`, as the casting discount uses).
- **How many:** one roll a day however many Ritualists stand there.
- **Which:** all six altars (Fire, Ice, Lightning, Life, Death, Pestilence). They share
  `TAltar.NewDay`; the Blood Shrine that Imbue Altar places has no recharge.
- **When:** at the day tick, while the altar is recharging and at least 2 days remain (counter
  `[altar+0x41]` against `GetRechargeDays`, live 5). With 1 day left the day is a plain +1 and
  nothing is rolled. A charged altar is untouched.

It replaces AoWx 1.37.420's rule (a Dispel Magic unit on an altar cuts the recharge by its Dispel
level, and boosts nodes); nothing of that was ported.

Hook `0x557CF1F4` (`TAltar.NewDay`'s `cmp al,[ebx+0x41] / je`, 5 B) → cave `0x558E6400` (160 B), which
returns to vanilla's `inc` or skip. P1 SYNCED DRAW through `build_rng_lockstep.py`'s `rng_sync`
(`0x558E642F`): the host draws nothing, and `City.TCity.NewDay`, in the same VMT slot and the same day
message, is in the SYNC list.

- ⭐ **The day message reaches a structure through its own field.** `TStructure.NewDay` is a bare
  `ret`; message `0x20020001` goes through `TStructure.MsgProc` to slot `+0x174`, and an altar whose
  `[+4]` was pointed at another field in a test got no tick at all. To test anything that reads the
  army on a structure, move an army onto it.
- Proved: unicorn against a model (`--emulate`); the cave run on a snapshot of a running test game
  with the real field, army and units (+2 on roll 0, +1 on roll 1, one draw; no draw with 1 day left,
  without a Ritualist, for another owner); 20 test days in a hidden copy with the four altars ticking
  through the cave; `--undo` byte-identical on a scratch copy.
- Unproven: the roll's synced draw inside a live day pass; no army of an altar's owner stood on an
  altar in the test games. The same pass makes vanilla's synced draws on day 1.

## Liberated — the freed thrall's status (`0x6E`, 2026-11-27)

Owner's request after the Hamardis PBEM report, where Dark Elves attacked their own Giant and Dwarf
Mole after both changed sides when their Spider Queen masters died (`build_command_bond.py`'s rule
DT): an icon like the charm amulet and the dominate eyeball, for the rest of the battle, in manual
and fast combat; the picture is a chain snapped in the middle with whole links to each side (owner's
choice of four candidates, then "unbroken links to each side for the sake of clarity").

- **Status:** a second `TPanickedAbility` instance, id `0x6E`, name "Liberated", registered at
  `0x557BCB59` (`build_liberated.py`), as Rallied (`0xC3`). Mode 3, so `TDurationAbility.CombatDone`
  removes it at battle end; every Panic effect keys on `0x6C`, so it carries none. Card text (record
  120, `build_liberated_pfs.py`): "Its master died in this battle, so it broke free and changed sides."
- **Grant:** `build_combatlog_breakfree.py`'s `bf_note`, which `c_death` calls after each side change:
  strategic unit vmt `+0x94` with `0x6E`, when registered and missing. `c_death` runs in manual
  combat, auto-resolve and replays, so each view marks the same unit.
- **Picture:** `Combat.ILB` / `_Combat.ILB` 150–153 (`build_liberated_art.py`, drawn by the script,
  64 and 32 px cells). Redrawn 2026-12-10 (owner: the first chain, 55 × 30 px, was too large): on a
  diagonal, two whole links facing the viewer and the snapped link between them turned 90° to them,
  rendered from a 3D model; 30 × 26 px (16 × 14 in the half set), still (the four frames are
  identical; no spark, no bright break colour), its snap point at the cell's centre. Record 120's
  slot 0 is mode 4, placed as the charm amulet (dx −32, dy −52). Its `f20` byte is a start phase that an editor resource save re-randomises
  (2026-11-28: 5 → 2), after which `build_liberated_pfs.py` reads "PRESENT, differs"; harmless.
- **Manual combat:** `build_ankh_battlefield.py`'s overhead-status list (17th id).
- **Auto-combat window and unit panel:** `TAbstractUnit.ShowEx`'s hard-coded status chain (see "If a
  new ability should draw a persistent overhead status icon" above): `build_liberated.py` turns the
  head of Turned Undead's block (`0x5578196F`, `mov edx,0x22`) into a `call` to a `0x6E` block with
  the chain's own arguments. Seen 2026-11-29 in a hidden copy's replay of the Hamardis battle: the
  log line, and the chain on the Giant and the Dwarf Mole once their Spider Queens die. ⚠ The first
  build (2026-11-27) wrapped `TCombatViewer.ShowObject` on the false belief that the window draws no
  statuses; it drew nothing (owner) and was removed — the section above already said ShowEx.
- Where the cell lands relative to the unit: `ShowEx` draws the unit at its anchor + (`0x10`, `0x14`)
  and this block's cell at anchor + (`0x20`, `0x28`) − (32, 52), so the cell's centre is 30 px above
  the feet (measured on the replay); `TTacticalCombatUnitHS.Show` draws statuses at the unit's anchor
  + (15, 10) (`0x00422848`..`0x00422876`), 10 px higher relative to the unit, beside the health bar
  and shield, as every vanilla marker. In the auto-combat window the 30-px chain stays in its unit's
  slot but covers part of a rank medal, which sits at the same height.
- Unproven: the icon on the manual-combat battlefield, and the half-size set when zoomed out.

## Channeling — +10 casting points per level (`0xCE`)

`build_channeling.py` (AoWEPACK) and `build_channeling_pfs.py` (key 216), applied 2026-12-13. Owner's
design: levels I–IV add 10/20/30/40 casting points, 4 points a level; Hero Offers 10 % for every race,
25 % for High Men and Undead, 60 % for Elves and Dark Elves. Magic column. Held by no unit.

- **Effect:** `THero.GetCastingPointsMax @0x55788614` is the one getter (VMT `+0x128` of `TUnit`,
  `THero`, `TLeader` and `TAdjustableUnit`). It returns 0 without Spell Casting; with it, its call to
  the ladder `0x5580BF00` at `0x55788639` now goes to `cave_cpmax 0x558AE000`: the ladder (level × 10,
  `build_spellcast_points.py`), plus 10 × the item-aware Channeling level (`+0x148`/`+0x144`, clamped
  to 4), clamped to 127 because current points are the signed byte `[unit+0x80]`.
- **Registration:** `0x557BCB42` (TEntangledAbility's `call RegisterAbility`) → `cave_reg 0x558AE200`,
  Thaumaturgy's recipe: `TMultiLevelAbility`, mask `0x03FF`, cap 4, `Put(level, 4)`, a VMT copy whose
  `GetLevelName` gives "Channeling I"–"IV".
- Not gated on Spell Casting: a hero without it can be offered Channeling, which does nothing until
  Spell Casting arrives (as the Caster Cost abilities behave).
- No RNG. Launch-proved 2026-12-13, game and editor.

## Dread Aura — enemies within 3 hexes may panic each turn (`0xCF`)

`build_dreadaura.py` (AoWEPACK), `build_dreadaura_pfs.py` (key 217) and `build_dreadaura_holders.py`,
applied 2026-12-13. Owner's design: at the holder's turn start, every enemy rolls against Panic at
attack 8 when adjacent, 6 at 2 hexes and 4 at 3 hexes.

- Smoky Haze's machinery (a VMT copy whose NewCombatTurn is `cave_aura 0x558AE400`), radius 3:
  `dHXtoHN` 1–6 → 8, 7–18 → 6, 19–36 → 4. Auto-resolve has no hex positions, so an enemy in melee
  reach (`fcValidRoundDistance`) rolls at 8.
- Skips an enemy already Panicked (`0x6C`) and one the Fearless helper `0x5582C000` clears (Fearless,
  or Leadership IV in its army; `build_leadership_fearless.py`), as Cause Fear does.
- The roll is Cause Fear's log entry `0x5589B000` (`build_combatlog_strikes.py`): HitRole(attack −
  RES) and the "panicked N% vs res R" line in a manual battle. A landed roll applies Panicked through
  the strategic unit's `ExpandAbility` (VMT `+0x94`, which calls `Changed`). Panicked has no timer;
  `build_panic_cleardamage.py` gives the recovery roll at each of the victim's own turn starts.
- RNG: P2 COMBAT RAW, anchored as Smoky Haze's roll (`build_replay_turnseed.py`).
- Thaumaturgy's tenth window: the RES read at `0x558AE56B` (`res_ebx_esi`).
- ⚠ Couplings: undo this script before `build_combatlog_strikes.py` (its `--undo` refuses while the
  cave calls its entry table); undo `build_thaumaturgy.py` first, then this script, then re-apply it.
- Card from Forestry's, cost 12 (a placeholder: the owner gave none), Melee column, 0 % Hero Offers.
- **Holders** (as proposed, base owner `0x19`): Shadow, Undead Reaper, Black Dragon, Minotaur. The
  Shadow and Black Dragon keep Cause Fear.
- Launch-proved 2026-12-13, game and editor. Unproven: the rings and the auto-resolve reach in a
  real battle.

## Horror Shriek — a breath that panics and deals no damage (`0xD0`)

`build_horrorshriek.py` (AoWEPACK + AoWTCPCK) and `build_horrorshriek_pfs.py` (key 218), applied
2026-12-13. Owner's design: a breath weapon like the other breaths; it affects anything except
Fearless units, machines, structures and units that have Horror Shriek themselves; a successful roll
of 15 against RES applies Panicked; level-up cost 8; offers 0 % except Undead 25 %; the Ranged
column with Magic Bolts. Holders are the owner's to place in the editor; none yet.

- The breaths' machinery, untouched: a sixth `TBreathAbility` is registered at Gas Breath's
  `RegisterAbility` (`cave_reg 0x558AE880`: the breath ctor, then figures 15 / 0 / no damage type,
  then a run-time copy of the class VMT with five valuation slots repointed). Cone, range band 4,
  aiming path and sound are the breaths' own; the art is its own (below). With no damage type vanilla's code strikes nobody.
- The strike, at `CreateRangedAttackCA 0x5576EB54` (`cave_gen 0x558AE980`): an eligible target rolls
  one HitRole at 15 − RES through Cause Fear's log entry `0x5589B000` ("panicked N% vs res R"); on
  success the action's landings word takes bit `0x200`. `TDamageCA.Execute 0x55729D5F`
  (`cave_exec 0x558AEA00`) sees that bit alone and applies Panicked through the strategic unit's
  `ExpandAbility`, as Dread Aura does. No to-hit roll, no damage roll.
- Eligible (`cave_ok 0x558AE800`): a living TCombatUnit (so no wall or structure) that is not
  Panicked, not cleared by the Fearless helper `0x5582C000`, not a holder of `0xD0`, and not a
  machine (unit type 2).
- Auto-resolve: the breath's candidate filter (`0x5576F122`, `cave_filter 0x558AEA80`) takes
  `cave_ok` instead of the immunity test, so the 1–2 random units beside the aim are eligible ones.
- RNG: P2 COMBAT RAW, one HitRole per eligible unit in the cone. ReadWrite logs the landings word,
  so a replayed battle lands what the first one did.
- Thaumaturgy's eleventh window: the RES read at `0x558AE9B7` (`res_ebx_esi`), so a holder's level
  raises the 15, as it raises Cause Fear's and Dread Aura's rolls.
- ⚠ Couplings: undo `build_thaumaturgy.py` first, then this script, then re-apply it; undo this
  script before `build_combatlog_strikes.py`. Tactical `cave_vis` sits between `build_threads_tc.py`'s
  hook and `build_flamingskull.py`'s and needs neither applied.
- Tactical (`0x00466800`): `AbilTypes[0xD0]` = 5 (the breaths' kind) and four rungs, each to the
  breaths' own exit: `MakeAbilPath`, `TCAI.CheckUnit`, `CalculateRangedPath` and the landing-effect
  ladder at `0x40C71B`. Without the last a manual battle strikes and shows nothing.
- LADDERs `0xD1` (`build_abilityid_ceilings.py`, `build_tcablist_ceiling.py`). Card from Black
  Breath's (its sound, `DBREATH.WAV`), cost 8. Ranged column (`herodlg_cats.py`
  208), 0 % offers and Undead 25 % (`heroskill_races.json` 208). The card shows 15 attack, 0 damage.
- The AIs weigh it as a 14/11 fire breath: the VMT copy returns `TBreathAbility`'s own figures for a
  target `cave_ok` accepts and 0 for one it rejects. A 0-damage attack is worth 0 to vanilla's
  arithmetic, so this proxy is a choice.
- **Art** (owner, 2026-12-16: "a sonic wave graphic … very understated and mostly transparent,
  maybe … just a rippling visual distortion"): `build_horrorshriek_fx.py` writes
  `Images\TCombat\Objects\Shriek.ILB` (new), and key 218's tag 8 plays its frames 0–7 with the
  breaths' sequence header (mode 4, offset −32 / −33) on every hex of the cone. Each frame is a
  64 × 64 composite: a multiply layer (`0x402`, the trough, at most 36 % darker) under an additive
  one (`0x302`, the crest, at most +72), so a ring spreads from the hex centre, flattened to the
  48 × 32 hexes, with a weaker echo two frames behind, and fades out; nothing else is drawn. It
  replaced Black Breath's dark puff (`BOLTS.ILB` 80–87). Couplings: the record script refuses
  `--apply` while the file is missing or stale, and the art script's `--undo` refuses while the
  record points at it. Judged on `--preview` renders over the battle hex tiles.
- Launch-proved 2026-12-13, game and editor, and again 2026-12-16 with the art. Unproven: nothing of
  it has run in a battle (20 no-damage strikes as an animation, the ripple's strength over real
  terrain, the panic icon, how the AIs weigh it, auto-resolve's neighbours).

## Ideas recorded for later (not built)

The owner asked on 2026-12-13 to keep the first three for later; Soul Guide was added on
2026-12-17 with its design still to come.

- **Pathfinder.** On the world map, every unit in its stack crosses forest, mountains and caves as
  cheaply as the Pathfinder does. Units: Frostling Sherpa, Elf Ranger, Dwarf Miner. Work: medium; a
  new hook in the movement-type query, which the move predictor and the AI's path search also call,
  so it must stay fast and give the same result on every machine.
- **Knockback.** A melee strike that lands pushes the target one hex straight back, under Shock
  Wave's push rules (no push into walls, units or terrain the target cannot enter). Manual combat
  only. Units: Giant, Titan, Elephant, Mammoth Rider, Earth Elemental, Minotaur, Troll. Work: large;
  a new routine in the battle module that reuses Shock Wave's push code.
- **Reanimation** (proposed as Raise Dead). Each living enemy unit the holder kills in battle has a
  50 % chance to join its army after the battle as an Undead Swordsman, if the army has room. Units:
  Necromancer, Undead Doom Priest. Work: large; creating units after the battle, with a
  multiplayer-synced roll.
- **Soul Guide** (owner, 2026-12-17, design pending). A Life/Air enchantment: when a unit carrying
  it dies, its XP is passed on somehow. The owner will design the recipient and rule later; nothing
  is built.

## Open items

- **Every `🔨 APPLIED, UNTESTED` row in the status table** needs the user's in-game pass before it
  can move to confirmed — see each feature's own section for what specifically to check. Magebane
  and its description are the oldest untested pair in this file (first applied 2026-07-30).
- **Ids above `0xCD` are unproven in a saved game.** Channeling (`0xCE`, multi-level, wide data tag
  `0x100`) and Dread Aura (`0xCF`, bit-only) are the first; the format reads both, but no save holding
  either has been loaded back in game. Horror Shriek (`0xD0`, bit-only) has no holder yet (the
  owner's edit).
- **Whether the engine tolerates a registered ability with no `Ability.pfs` record at all**, on the
  very first launch after `--apply` and before any DevEd round trip, is asserted safe only by
  precedent (Path of Sand, Assassin, Magebane, Drillmaster and the four Caster Cost abilities all
  went through this state and none crashed) — nobody has actually recorded it as a targeted test.
- **Copper Medal's ability-owner slot**: no unit currently carries `Unitres.pfs` tag `0x20`, so the
  whole mechanism is exercised only by the editor round trip described in that section's checklist,
  never yet in a real battle.
- **Caster Cost's non-blocking follow-up** (Enchanter and Ritualist reading a live cost of 30
  instead of the intended 40) remains an open DevEd edit.
- **The summon-multiplier cave above (`0x5580C500`) is unowned.** Both ladders have owners now.
- **Whether the tactical AI actually *scores* a battle correctly with a high-id ability enabled**,
  post-`AbilTypes`-relocation, has not been explicitly re-confirmed in a real battle — only that the
  visual symptom that first found the gap (Shield missing from a popup) no longer reproduces. A
  battle where the AI controls a unit carrying Magebane, Drillmaster, or one of the four Caster Cost
  abilities would close this.

## Failed approaches — do not retry

- **Registering a combat-facing ability through the strike factory (`FUN_5576727C` →
  `TStrikeEnhancementAbility`) instead of `CreateEnhancementAbility`.** The ability registers, lists,
  and displays correctly everywhere in the UI — and its combat-side `GetAbilityEnabled` always
  returns FALSE, so no combat bonus can ever fire. Proven with a `--diag` build that dropped the
  gate and watched nothing happen. Always use `CreateEnhancementAbility` for a new combat-facing
  passive.
- **Hooking only the global `CreateStrikeCA` for a melee "vs-type" bonus.** Covers Round Attack,
  attacks-of-opportunity and ability strikes, but never a normal deliberate melee attack — that path
  routes through the separate `TMeleeRound.CalculateStrikes`. Both must be hooked; see Assassin's
  "two parallel tables" finding above for the full map of which of the three duplicate functions
  each kind of attack actually reaches.
- **Hooking `TMeleeRound.CalculateUnitStrikes` as a believed "strategic twin" of the deliberate-melee
  path.** Changed nothing observable — that function serves the opportunity/predictor evaluation
  only, operates on strategic rather than combat objects, and is not on the path a landed strike
  takes. Removed once the actually-correct function (`CalculateStrikes`, easily confused by name
  with `CalculateUnitStrikes`) was identified by tracing the real call chain.
- **Believing "our ids are safe above the vanilla tactical bound because they're all
  `TEnhancementAbility` and therefore never selectable."** True of the map-click selection path
  (`SelectAbility`), and false of the four `TCAI.EvalBattle` AI-scoring scan loops, which have no
  selectability gate of any kind between the enabled-test and the hardware `BOUND`. Acted on as if
  it were universally true, this shipped and crashed in a real game on 2026-09-01
  ("Error during Create Unit List"). Fixed by relocating `AbilTypes` to a wider table rather than by
  re-deriving a safety argument about selectability a second time — enumerate the actual *callers*
  of a bound, never generalise from one caller that happens to be safe.
- **Testing hero-ness by VMT instance size** (`0x48` vs `0x9C`) instead of `IsClass`. Rebase-free and
  tempting, but a class's instance size in this project has already grown once mid-project
  (`TUnitResource`, for the Copper Medal ability-owner slot above) — a size check is one future
  refactor away from silently misclassifying every unit. `IsClass` costs one extra delta-trick and
  is correct by construction.
- **Treating a static constructor/call-site sweep of ability ids as a reliable free-id list.** It is
  a lower bound only: it has provably missed real vanilla ids (Tunneling, Monster Slaying, Life
  Stealing, and the mod's own Path of Sand) and has produced at least one false positive from
  unrelated city-AI code matching the same byte pattern. Only a dynamic registration probe (attempt
  to register, watch for the duplicate-id assert) is trustworthy for an apparent gap.
- **Widening `AoWTCPCK.dpl`'s `AbilTypes` bound in place instead of relocating the table.** The two
  bytes of alignment padding immediately after the 170-byte table, and the whole of the adjacent
  `SpellTypes` table beyond that, would have been read as ability-AI-category data for any id ≥ 170
  — two specific ids in this project's own range would have read nonzero "fake" categories and been
  scored by the AI as attack actions of an undefined kind. Relocating to a fresh 256-entry table was
  necessary, not a tidiness preference.

## Asleep (`0x50`) and Blessing of Stygia (`0x51`) — the Death/Water statuses

Built 2026-10-25 with their spells (`05-spells-added.md`, "Death/Water").
- **Asleep** (`build_lethe.py`): a `TStunnedAbility` instance whose VMT copy returns 5 from
  GetTotalDuration; mode 2, Stunned's −4 Defence. Its tick player is the sleeper's own side, so it
  misses 4 of its own turns. Locked through `TCombatUnit.GetLocked` (`0x55724BF7`), drawn with
  Stunned's dazed stars (unit panel `0x557817F3`; the battlefield list of `build_ankh_battlefield.py`),
  removed by damage that lands (`0x55726CB3`), by Remedy (`0x557E740F`) and, without a roll, by
  Dispel Magic (`0x5576CAE7`). Record 90 from Stunned's (102), mask 0.
- **Blessing of Stygia** (`build_blessing_stygia.py`): a `TDurationAbility` instance (mode 1, type
  byte 4), VMT copy returning 1 from GetTotalDuration. It counts as Physical Protection in
  `TAbilityOwner.GetAbProtectionTypesAll` (`0x5574F990`), the one reader every protection query goes
  through. Record 91 from Nature's Blessing's (109), mask 0.

## Mistform (`0x54`) and Static Shield (`0x55`) — the Air/Water enchantments

Built 2026-10-26 with their spells (`05-spells-added.md`, "Air/Water"); both in
`build_airwater_ench.py`, registered at `0x557BCBFA`, records 94 and 95 from Wind Walking's
enchantment (175), mask 0.
- **Mistform**: a `TWindWalkingEnchantment` instance, so ending it runs Wind Walking's terrain check.
  It counts as Floating `0x3B` in `GetAbMoveTypesAll` (`0x5574F7B6`) and in `GetAbilityEnabled`
  (`0x5577F5E0`). Damage above 0 that lands on its holder in battle (`0x55726C7D`) or on the world
  map (`0x55781B37`) becomes 0 and removes it; the absorbed blow's effects are dropped
  (`0x55724C1C`); a self-destructing holder loses it first (`0x557689F4`). The terrain check after
  an absorb waits for the army's next `TArmy.Validate` (`0x5578CF7C`). Its holder is drawn misty
  (`build_unit_vfx.py`; `02-abilities-modded.md`, "How invisible and Mistform units look").
- **Static Shield**: a `TUnitEnchantmentAbility` instance. It counts as Lightning Immunity `0x09` in
  `GetAbImmunityTypesAll` (`0x5574FB7B`) and in `GetAbilityEnabled`. Its stun is
  `build_staticshield.py`'s.
