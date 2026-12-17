# Spells modded, and the spell research/economy systems

This file covers changes to spells that **already existed in vanilla** AoW1 — the sphere-tier
research rework, the Sphere Mastery casting-cost rework, the Crusade spawn-table rework, and the
storm/poison-plant debuff protection fix — plus the underlying spell-registry mechanics and ID
budget that any spell mod (old or new) has to work within. It does **not** cover: brand-new spells
(`05-spells-added.md`), abilities (`03-abilities-added.md`), or the separate unit-spellcasting
feature (`06-unit-spellcasting.md`, built from `06-unit-spellcasting.md` and its linked docs —
do not duplicate that material here).

All addresses are `AoWEPACK.dpl` preferred-base VAs (base `0x55700000`) unless a section says
otherwise; `AoWz.exe` addresses are fixed-base `0x400000` absolutes. The DPL never
loads at its preferred base at runtime, so every DLL cave below is position-independent (rel32
jumps/calls, or the `call $+5; pop; sub` load-delta idiom for absolute data).

## Status table

| Feature | Status | Owning script(s) | Binary/file |
|---|---|---|---|
| Sphere-tier spell research (grant-whole-tier, flat cost, grouped picker UI) | ✅ **CONFIRMED WORKING (2026-07-18)** | `build_tierresearch_dll.py`, `build_tierresearch_exe.py`, `build_glowilb.py` | `AoWEPACK.dpl`, `AoWz.exe`, `Int\Scenes\BookWin.ILB` |
| Magic tab + Power Distribution name the tier group, not the representative spell | applied 2026-09-27; numeral outline 2026-10-18 | `build_magictab_tiername.py` | `AoWz.exe` |
| Magic tab hides "No spell is being researched" while a research is set | applied 2026-10-18 | `build_magictab_nonepnl.py` | `AoWz.exe` |
| Research Book: "Currently Researching" row repaints cleanly when the research changes | applied 2026-10-18; owner confirmed in game | `build_research_redraw.py` | `AoWz.exe` |
| Research Book: entries always drawn normal and clickable — no longer inherit grey text and a hidden button from the last spell-book view | applied 2026-10-18 | `build_research_slotstate.py` | `AoWz.exe` |
| Spellbook hover-glow 2× boost (double-composite redraw) | 🛑 **WITHDRAWN (2026-07-18) — do not apply** | `build_glowboost.py` (script still on disk, never run) | `aowInt.dpl` |
| Sphere Mastery casting-cost rework (opposed ×1.50 / own ×0.75) | 🔨 APPLIED, UNTESTED (2026-07-30) | `build_mastery_cost.py` | `AoWEPACK.dpl` |
| Vanilla instant-cast raw-cost bug (coupled to Mastery, see below) | ✅ CONFIRMED WORKING (2026-08-27), per its own doc — owned elsewhere | `build_caster_cost.py` — **not one of this file's scripts**; full spec in `03-abilities-added.md` | `AoWEPACK.dpl` |
| Crusade spawn-table rework (mixed-tier rosters, 3 weighted outcomes) | 🔨 APPLIED, UNTESTED (2026-07-29) | `build_crusade_spawns.py` | `AoWEPACK.dpl` |
| Storm / Poison Plant debuff — roll vs Resistance | 🔨 APPLIED, UNTESTED (2026-07-30) | `build_stormeffectroll.py` | `AoWEPACK.dpl` |
| Storm debuff hard protection-block (design not shipped) | superseded pre-build by the roll-vs-RES design | — never built — | — |
| Animate Dead — permanent undead (`0x82` grant nop-ed) + Archer/Swordsman unit-type cave | 🔨 APPLIED, UNTESTED (recorded 2026-09-04) — **pre-convention hand-edit, no owning script, no `--undo`** | *(none)* — cave `0x5580C290` | `AoWEPACK.dpl` |
| Astral Ward (ex Spell Ward) — rescoped to block Town Gate + Warp Party only, and renamed | ✅ **CONFIRMED WORKING (2026-09-07)** (rename applied same day, untested) | `build_spellward_rescope.py` (+ `build_resstr_names.py`, `build_pfs_typos.py`, `build_ziggurat_manual.py`) | `AoWEPACK.dpl`, `Dict\ResStr.mld`+`.txt`, `Release\Spells.pfs` |
| Power Leech (ex Power Leak) — steal 25% of rival Power-node power | 🔨 APPLIED, UNTESTED (2026-09-07; income row 2026-09-09) | `build_powerleech.py`, `build_powerleech_ui.py` (+ `build_resstr_names.py`, `build_pfs_typos.py`, `build_ziggurat_manual.py`) | `AoWEPACK.dpl`, `AoWz.exe`, `Dict\ResStr.mld`+`.txt`, `Release\Spells.pfs` |
| Terror — spell ATK 16 → 12 (five immediates, all move together) | 🔨 APPLIED, UNTESTED (2026-09-09) | `build_terror_atk12.py` | `AoWEPACK.dpl` |
| Haste — +8 maximum movement points, no hex-cost change | applied 2026-10-19 | `build_haste_moves.py` (+ `build_pfs_typos.py`, `build_ziggurat_manual.py`) | `AoWEPACK.dpl`, `Release\Spells.pfs`, `Release\Ability.pfs` |
| Global enchantments stay cancellable and dispellable after a reload | applied 2026-10-21 | `build_globalench_active.py` | `AoWEPACK.dpl` |
| Spellbook: "cast now" or the casting page decided on the charged cost | applied 2026-10-21 | `build_spellbook_castpage.py` | `AoWz.exe` |
| Lethargy (ex Slow) — halved movement, 50% chance of one strike fewer, AI value in both combat modes (Embrittle too); Haste 50% chance of +1 strike each way; 3 combat rounds, range 4, power 15 | 🔨 APPLIED, UNTESTED (2026-09-25; 50% roll 2026-10-14; rounds and range 2026-11-03; power 2026-11-21) | `build_lethargy.py`, `build_lethargy_rounds_range.py` (+ `build_resstr_names.py`, `build_pfs_typos.py`, `build_ziggurat_manual.py`) | `AoWEPACK.dpl`, `Dict\ResStr.mld`+`.txt`, `Release\Spells.pfs`, `Release\Ability.pfs` |
| Warp Party ban — per-map "Disable Warp Party" switch (cast only; research untouched) | 🔨 APPLIED 2026-09-27; editor half driven live | `build_warpban.py` (+ `build_zigeditor.py`) | `AoWEPACK.dpl`, `AoWDevEd.exe` → `AoWzEd.exe` |
| Living Flame (ex Fire Halo) — fire heals the enchanted unit, map and battle | applied 2026-10-22, launch-proved | `build_livingflame.py`, `build_firefeed.py` v3 (+ `build_resstr_names.py`, `build_pfs_typos.py`) | `AoWEPACK.dpl`, `Dict/ResStr`, `Release\Spells.pfs`, `Release\Ability.pfs` |
| Tremors — ×4 damage to walls and gates, manual and auto-combat | applied 2026-10-27 | `build_tremors_walls.py` | `AoWTCPCK.dpl`, `AoWEPACK.dpl` |
| Warp Party and Town Gate give every unit moved a level of Void Sickness (`03-abilities-added.md`, "Void Sickness"); both cards say so | applied 2026-11-02 | `build_voidsickness.py` (+ `build_pfs_typos.py`, `Spells.pfs` 44 and 48) | `AoWEPACK.dpl`, `Release/Spells.pfs` |
| Turn Undead (spell) — each strike lands on 7 hexes in manual battles, with Mind Decay's 7-hex aim outline; 3 extra auto-combat targets; damage 6 → 2 per strike; mana 11 → 12 | applied 2026-11-05, launch-proved | `build_turnundead_area.py`, `build_turnundead_area_tc.py`, `build_turnundead_area_pfs.py` (+ `manual_data.json`) | `AoWEPACK.dpl`, `AoWTCPCK.dpl`, `Release/Spells.pfs` |
| Combat-only spells (`[spell+0xC] == 2`) cost casting points, not mana | applied 2026-11-09 | `build_combatspell_nomana.py` | `AoWEPACK.dpl` |
| Friendly spells and Healing reach an allied player's units in manual combat | applied 2026-11-21 | `build_ally_spells_tc.py` | `AoWTCPCK.dpl` |
| Pyre of Vitality: a red sparkle on every hex of an enchanted city (AoWx's Fountain of Life sparkle) | applied 2026-11-22 | `build_pyre_sparkle.py` | `AoWEPACK.dpl`, `Release\Spells.pfs`, `Images\Effects\PYRESPRK.ILB` |
| Card texts brought in line with the engine: the six Masteries, Warmonger, Stoning, Desiccate, and the Sailing and Burning cards; second pass, 34 more (Vertigo's and Frozen's durations, the Champions' bonus at range, Shield, Dark Gift, typos, the manual's vocabulary) | applied 2026-12-17 | `build_card_texts_2026_12_17.py` (+ rows in `build_pfs_typos.py`, the description constants of ten `_pfs` builders, `build_dual_moves_pfs.py`'s pin) | `Release\Spells.pfs`, `Release\Ability.pfs` |
| British spelling in spell, ability and unit texts (60 words in 51 records; "Defense" stays, the stat's name on screen) | applied 2026-12-17 | `build_british_spelling.py` (+ rows in `build_pfs_typos.py`, `build_dual_moves_pfs.py`, `build_blazing_moon_pfs.py`) | `Release\Spells.pfs`, `Release\Ability.pfs`, `Release\Unitres.pfs` |
| Per-unit intrinsic spellbook | SPECULATIVE (feasible/hard, 72%) | none | `AoWEPACK.dpl` + `AoWz.exe` |
| HP/MV casting cost (extra sacrifice on top of points) | SPECULATIVE (85% "in addition", 60% "instead of") | none | `AoWEPACK.dpl` |
| Unit-enchantment cost/upkeep scaled by target level | SPECULATIVE (85% upkeep, 55% cast-cost) | none | `AoWEPACK.dpl` |

Spell-registry mechanics and the spell-ID budget (below) are infrastructure reference, not a
feature with a status of its own — every row above depends on them.

---

## Sphere-tier spell research

**One entry per (sphere, tier)** in the research book — sphere icon, title "**Fire II**"
(sphere name + Roman numeral), member spells listed in the memo — and researching it grants
**every** unresearched spell of that sphere+tier at once, for a flat per-tier cost. User-approved
design, iterated v1→v7.9 across eight rounds of in-game feedback, **✅ CONFIRMED WORKING
(2026-07-18)**.

### Design decisions (resolved by the user, 2026-07-18)
1. Cost model: **flat per-tier ladder 100/200/400/800** (not summed member costs).
2. Cosmos included as its own tier ladder; day-1 grant avoids it when the leader has other picks.
3. Tomes still grant a single spell.
4. Title = sphere name + **Roman numeral** ("Fire I"), built from the RStr table so non-English
   installs stay correct.
5. Day-1 freebies: instead of 3 random spells, **one full tier-1 sphere** (random among picked
   spheres; Cosmos only if the leader has no picks at all).

### Vanilla mechanics this sits on top of

**`TSpell` registry entry** (via `TSpellControl.GetSpell(*(AoWHSSet+0x84), id)` @`0x55779AC8`):

| Offset | Type | Meaning |
|---|---|---|
| +0x10 | int | spell ID |
| +0x14 | int | base mana cost |
| +0x18 | int | research cost (points) |
| +0x20 | byte | sphere (0 Cosmos, 1 Life, 2 Death, 3 Earth, 4 Air, 5 Fire, 6 Water) |
| +0x21 | byte | research tier 1–4 (0 = not researchable) |
| +0x22 | byte | category (research uses categories 0,1,2) |
| +0x30 | int | AI research-weight value |
| vmt+0x64 | fn | enabled/valid predicate |

**`TPlayerMagicControl`** (`player+0x54`): `+0x24` mana pool, `+0x2c` research % of power
income, `+0x30` `TIntegerList` of researched spell IDs, `+0x34` current research spell ID (0 =
none), `+0x38` research points remaining. **`TLeader+0xa0`** = sphere-pick list (byte per pick);
`GetSpherePicks(sphere)` @`0x5578B17C` hard-returns **4** for Cosmos, otherwise counts picks.

`ValidResearchSpell(spell)` @`0x5577CFF0` — a spell is researchable iff **all** of: (1) picks
gate `tier ≤ GetSpherePicks(sphere)`; (2) not already researched; (3) tier-ladder gate — per
sphere, 2 researched spells of tier N unlock tier N+1 of *that sphere* (Cosmos has its own
ladder); (4) `AoWEngine+0x6e` quirk forces the ladder to a flat 2 when set (demo/unregistered-
version cap machinery, irrelevant on a registered install). Opposed-sphere restrictions live
entirely in sphere **picking** (`TLeader.CanAddSphere` @`0x5578B1F8`), never in research.

`NewTurn` @`0x5577CC2C`: on **day 1** only, grants one random tier-1 spell per category (0,1,2)
from spheres the leader has ≥1 pick in (direct list `Add`, bypassing `ExecuteSpellResearched`).
Every other turn: `+0x38 -= GetNetPowerToResearch()`; on completion, overshoot refunds to mana, an
event-log entry fires, then `ExecuteSpellResearched(id)` @call site `0x5577CDC4`.

**The cast picker and research picker are the same form**, `TSpellBook` (AoW.exe, VMT
`0x42DDA8`). Mode byte `book+0x220`: 0 cast-global, 1 cast-combat, **2/3 research**, ≥4 info.
Candidate list `book+0x224`. 8 slots/spread; population @`0x42EF14` → research branch @`0x42EF63`
calls `ListResearchSpells(mask=0x07)` @`0x42EF9D` → `SortOnLevel` @`0x42EFA8`; per-slot fill is
`FillSlot` @`0x42E8E0`; icon draw is `SpellIconDraw` @`0x4304C8`; select dispatches to
`ResearchSpell(id)` @`0x4307EF` with **no confirm dialog**. Sphere icons live in
`IntGfxMod.GenericI`: Life=27, Death=30, Earth=33, Air=36, Fire=42, Water=39 (+1 down/+2 lit);
Cosmos has none.

### As built — DLL layer (`build_tierresearch_dll.py`, `AoWEPACK.dpl`, backup `.pre-tierresearch`)

| Cave | VA | Hook | Behaviour |
|---|---|---|---|
| `cave_grant` | `0x5580ED80` (136 B) | `call` @**`0x5577CDC4`** (NewTurn completion site only) | runs `ExecuteSpellResearched`, then grants every registry spell with the same sphere+tier word (`+0x20`/`+0x21`), category ≤ 2, `vmt+0x64` true. Tomes and day-1 use other paths and stay single-spell. |
| `cave_cost` | `0x5580EE10` (28 B) | 6 B @**`0x5577D569`** → call+nop | `+0x38 = 100 << clamp(tier-1, 0..3)` → 100/200/400/800 |
| `cave_day1` | `0x5580EE30` (186 B; v2 182 B + 4 zero) | 7 B @**`0x5577CC72`** → jmp+2nop, exits `jmp 0x5577CD4A`. **v2 (2026-09-24)**: `call`+2nop, the routine ends `add esp,8 ; ret`, and `0x5577CC79` → `jmp 0x5577CD4A`; `build_pbem_leadersetup.py`'s `C_APPLY` calls it for a PBEM leader's deferred turn-1 grant (`07-ui.md` §10.6) | picked spheres (`GetSpherePicks>0`, s=1..6) → `Map.Random` picks one (Cosmos if none) → adds ALL its tier-1, category ≤2, enabled, unresearched spells directly to the researched list |
| `cave_evtext` | `0x5580EEF0`+ | 6 B @**`0x5577C4B4`** in `TPlayerMagicEventLog.GetText` → call+nop | research popups/log read "**Death I** researched" (sphere RStr + Roman) instead of the representative spell's name |

Caves end `0x5580EEEA` (zone limit `0x5580F400`). Globals (`[0x558FA044]` AoWHSSet,
`[0x558FA040]` AoWHSMap) reached via the call/pop rebase-delta idiom; in-module calls rel32.

### As built — EXE layer (`build_tierresearch_exe.py`, backup `.pre-tierresearch`)

New section **`.tres`** @ VA `0x611000` (9th section, RVA `0x211000`, `SizeOfImage`
`0x211000→0x212000`, `NumberOfSections` 8→9). Blob `0x390` B: ROMTAB (8 ptrs) @`0x611000`,
Roman-numeral literals @`0x611020`+, ICONTAB @`0x61105C` (`0,27,30,33,36,42,39,0`).

| Cave | VA | Hook | Behaviour |
|---|---|---|---|
| `cave_group` | `0x611070` | call @`0x42EFA8` (research `SortOnLevel`) | snapshots enabled candidates to a BSS side buffer (`0x45B330`/count `0x45B320`, cap 500), replicates the vanilla `id≥100` SpellTypes filter, then arranges representatives into a **nil-padded list of 8-slot spreads** (sphere 0..6 × tier 1..4 order), written back into the same `TSpellList` object |
| `cave_title` | `0x611110` | call @`0x42E926` (name `SetGText`) | modes 2/3: "{SphereRStr} {roman}" |
| `cave_class` | `0x611170` | 13 B @`0x42E991` → jmp+8nop | modes 2/3: blank the class label (was a duplicate of the title) |
| `cave_memo` | `0x611190` | call @`0x42EAAC` (memo `SetFStrings`) | modes 2/3: Clear the memo's `TStringList` (`+0x118`, vmt`+0x40`), then `Add` (vmt`+0x34`) member names from the side buffer, greedy ", "-joined, flush ≥30 chars |
| `cave_turns` | `0x611290` | 5 B @`0x42ED93` → call | `ecx = 100<<(tier-1)` (edx=perTurn preserved) so the displayed turn count matches the DLL flat cost |
| `cave_icon` (v2) | `0x6112C0` (~236 B) | 5 B @`0x4304C8` → jmp | modes 2/3: no left icon; draws **tier-count sphere icons side by side** under the entry text at full opacity (v5 dropped the earlier 40%-blend watermark idea — see version history); Cosmos draws nothing |
| `cave_costskip` | `0x611AD0` (live) | 7 B @`0x42EAB1` → jmp+2nop | modes 2/3: jump to `0x42ECB1`, past the "Cost:"/"Upkeep:" mana sections **and past `FillSlot`'s colour/enable block between them** — `build_research_slotstate.py` puts that state back (see "Greyed, unclickable research entries" below) |
| nil-pushes | — | 4 byte patches @`0x42EDA7`/`AD`/`0x42EE0D`/`13` | research turns label reads just "Turns: N" |

### A spell added to a tier comes with it (`build_dual_sphere.py`'s `cave_catchup`, 2026-10-26)

Owner's ruling: a spell Ziggurat adds to a (sphere, tier) belongs to that tier.  Tier research and
the day-1 grant walk the whole registry, so a tier completed after the spell existed includes it.
A tier completed BEFORE did not: every Water I granted before 2026-10-22 lacked Regeneration, which
then showed as a lone "Water I" entry in the research book (the owner's report; the raw research
lists in `Save/autosave.asg` and every game in `EmailIn/` showed it).  At every player's turn
start `cave_catchup` grants each spell in `ADDED` (ids 79-99, 109 and, since 2026-11-03, 131-511)
to a player who knows every vanilla member of its group, with a "Spell learned" line; before the
first turn of this build it would have reached Regeneration in all ten games and Weight of the World
in five.  Cosmos groups count since 2026-11-03: the group test took `sphere - 1` and dropped sphere
0, so Reborn Dragon (Cosmos IV) would never have reached a game that already had Cosmos IV; the grid
is 28 groups now, and the cave fills its 384 bytes exactly.

**A spell moved INTO a dual tier strands research in progress** (2026-10-27, the owner's report).
Research stores the entry's representative spell id.  Games that chose Earth II with Entangle as
its representative kept researching spell 111 after it became Life/Earth dual tier 1; the book
showed "Secret I" with every dual tier-1 spell, and the completion grant would have given them all
(two players in Nathyazik 2026, one in Swolterwood 1v1, due next turn).  `build_dual_sphere.py`'s
`cave_rstep` (NewTurn's research step, before the points are taken) moves research of a spell in
its `MOVED` table to a researchable spell of the old group, keeping the points spent.  Moving
another vanilla spell into a dual tier needs a `MOVED` row.

### Magic tab + Power Distribution name the group (`build_magictab_tiername.py`, 2026-09-27)

Four `call TAOWLabel.SetGText` operands retargeted (nothing displaced) plus one 5-byte `jmp` in
`TMagicWin.SpellIcnDraw`; caves in `.hcol` `0x0062A520..0x0062A9FF`.

| Site | Label | Now shows |
|---|---|---|
| `0x42D0AD` | `TMagicWin` SpellName `[win+0xBC]` | "Cosmos II" (sphere RStr + Roman) |
| `0x42D119` | SpellClass `[win+0xD0]` (was "Cosmos, Level 2") | member names, line 1 |
| `0x42D185` | SpellCost `[win+0xD8]` (was "Casting Cost: N Mana") | member names, the rest |
| `0x42BDFC` | `TPowerDlg` `[dlg+0x70]` | "Cosmos II" |
| `0x42D8F5` | SpellIcn (40×35), `mov edx,0xA` → `jmp cave_mw_icon` | the sphere's spell-icon background disc + Roman tier numeral (AoW15WhiteGrey, white inside a 1-px black outline drawn in AoW15BlackBrown at the eight 1-px offsets; v2 2026-10-18 — v1's single `SetColor`-black shadow in AoW15WhiteGrey showed as plain white) |

Members are the registry spells with the representative's `+0x20/+0x21` word, category ≤ 2,
`vmt+0x64` true, passing the `id≥100` SpellTypes filter and **absent from `[magic+0x30]`** — what
completing the research adds. Line 1 wraps at `(SpellPnl.+0x7C − label.WinLeft − 6) / 6`
characters (floor 16); the overflow goes on line 2, which the panel clips.

Icon: `Images/SpellIcn.ILB` entries are composites (`TImageNode`, ClassID `0x100`, layers at
`[img+0x40]`, header first): layer 0 is the 40×35 sphere-coloured disc, layer 1 the monochrome
stamp. The cave draws layer 0 only, from the library in the representative spell's own icon
sequence (`[spell+0x2C]`, sequence 10, `[seq+0x10]`), at a fixed entry per sphere whose disc is
that sphere's majority over every installed spell: Cosmos 120, Life 80, Death 20, Earth 40, Air 0,
Fire 60, Water 100. A sphere-button icon (GenericI 27…42) was tried first and looked wrong in the
box. A nil anywhere resumes the vanilla spell icon.

Unproven: the numeral's position `NUM_CX, NUM_Y = 20, 10` assumes AoW15WhiteGrey is ~15 px tall. 6 px per Age8 character is estimated from the book memos' 30- and 44-character flushes
at 260 px; if names clip or wrap early, re-tune `CHAR_PX`.

**"No spell is being researched" under the research** (`build_magictab_nonepnl.py`, 2026-10-18).
`TMagicWin` has `SpellPnl [win+0xD4]` and `NonePnl [win+0xF8]` (label `NoneMsg [win+0xFC]`, the
message is DFM text). The overview `0x42CDE8` toggles only `SpellPnl.Visible` (vcall `+0x6C`) and
never touches `NonePnl`, which relied on being painted over. The `call 0x42CA38` at `0x42D240`, where
both branches join, is retargeted to `cave_nonepnl 0x0062AD40` (35 B): `NonePnl.SetVisible(not
SpellPnl[+0x75])`, then the vanilla call. Surgical `--undo`.

**Stale "Currently Researching" row** (`build_research_redraw.py`, 2026-10-18, confirmed in game).
With a research running, the second blue ribbon opens the grid in mode 2 and a click switches the
research (`ResearchSpell` has no in-progress test; measured `[magic+0x34]` 73 → 39). `cave_ricon`
then drew the new group's row over the old one: it paints a transparent 262 px strip that nothing
restores. A full window repaint clears it — `DrawSurface` redraws everything while `[window+0xA4]`
is 0 and sets it to 1 at the end of its own draw (`0x59807ED2`), so the request has to come from
outside the draw. `TSpellBook.DlgUpdate`'s published-method dword (VA `0x42E666`) points at
`cave_resredraw 0x0062AD90`: in modes 2/3, when `[magic+0x34]` or `[book+0x234]` differs from the
last tick, it clears `Dlg[+0xA4]`, then runs `0x431270` (where `cave_dlgupd` hooks). The dword has
its own `.reloc` entry, harmless in the never-rebased exe (`exe_patch.run(reloc_ok=...)`). Takes
effect from the next launch: the form copies method pointers at creation.

**Revert:** each script's own `--undo` (surgical, zeroes its cave and restores the displaced
bytes, touches no backup). The exe presentation layer only makes sense with the DLL mechanics
layer active (grant-on-complete + flat cost) — undo the exe half first, or both together; don't
leave the exe grouping cave live against a reverted DLL.

### ⚠ Do not apply `build_glowboost.py` — WITHDRAWN, still on disk

A separate, earlier attempt at the same "make the hover-glow stronger" goal, targeting
`aowInt.dpl` (backup `.pre-glowboost`): it drew the BookWin lit strip **twice** per hover
(translucent double-composite) via two caves on `TAOWBaseButton`'s lit-draw sites
(`DrawILLh`/`DrawILI`). **The book never repaints the parchment under a button between paints**,
so any extra translucent layer accumulates — the double-draw caused unbounded ghost buildup
("whack-a-mole" brightening of unhovered entries). It was applied, tested, found broken, and
**reverted** on 2026-07-18; `.pre-glowboost` was restored *at that time*. **Do not restore that
backup now** — `.pre-bltprobe` has since been layered onto `aowInt.dpl`, so `.pre-glowboost` is no
longer the newest layer and restoring it would undo the Blt-error probe work. The **correct**
fix — one-time data edits to the stored ILB image, no extra compositing — is what actually
shipped: `build_glowilb.py` below.

### Glow art — `build_glowilb.py`, `Int\Scenes\BookWin.ILB`, backup `.pre-glowilb`

Two idempotent data edits to image 26 ("SBBtn.BMP", class `0x16 TSprite16`, the hover lit strip),
verified against the current script: **intensity 20% → 70%** (`img+0x3C` percent byte, mode
`02 03` = INTENSITY blend), **height 82px → 100px** (raw 16-bit pixel data, `254×NEW_H`, built by
duplicating a middle row and appending the new data at EOF; every other image's offset is
untouched). `NEW_H=100` in the live script and `HILITE_H=100` in `build_tierresearch_exe.py`
agree — this is the confirmed final value; the version history below documents intermediate
values (82→96) that a mid-iteration doc snapshot can show but that are **not** the shipped state.

Record layout (image 26's record @ file offset `0xA50`): `+0x16` idx, `+0x1A` classid, `+0x1E`
ver(3), namelen+name, `w1@0xA66`/`h1@0xA6A`, `size@0xA7B`, `dataoff@0xA7F`, `w2@0xA83`/`h2@0xA87`,
`showinfo@0xA8B` (mode bytes) + `pct@0xA8F`, `pixfmt@0xA93` (`0x56509310`), `w3@0xA97`/`h3@0xA9B`,
…, terminator `FFFFFFFF`. The taller sprite only shows if the slot panel/button rects allow it —
`build_tierresearch_exe.py` sets both to `HILITE_H` in research mode (cast mode keeps vanilla).

### Version history (v1 → v7.9)

Compressed; the full reasoning for each fix is preserved in `_old/` if ever
needed again.

- **v1→v2** (first in-game screenshot feedback): dropped the initial `ShowClipped` left-icon
  approach — Cosmos had no icon and fell back to a spell icon, inconsistent with every other
  sphere. Removed slot Cost/Upkeep text (Turns only); added a blended tier-icon row instead.
- **v3** (2nd feedback round): "Currently Researching" page still named the individual spell —
  tier-ified via 4 hook-reused caves (title/class/cost/memo/icon). Watermark was invisible
  because the test wizard had only Cosmos entries (no Cosmos sphere icon exists) — fixed with a
  **Cosmos icon = mana crystal** fallback (`IntGfxMod.UnitIcons+0x80`, index 5, the unit-window
  ManaIcon). Also decoded and fixed **clip inflation**: the draw context's clip rect was being
  left at the icon control's small size, clipping the watermark away — caves now overwrite their
  stack copy of `ctx+0x10..0x1C` to the full panel area.
- **v4** (user clarification): v3 **misread the intent** — the watermark was meant to be each
  *member spell's own icon* side by side, not sphere icons. Replaced both icon caves' row logic
  with a shared fragment walking each member's `TImageSequenceList` (sequence 10 = book icon),
  static frames only, blended blit per layer.
- **v5** (3rd feedback round): dropped the 40%-blend "watermark" framing entirely — full-opacity
  icons in their own space, cost/turns balanced across pages. Introduced the **slot-arranged
  nil-padded list** compaction (see Reusable machinery). Required **19 DFM byte patches** moving
  the S-slot memos down/taller (`WinTop`/`WinHeight`, both exes) — **this broke the CAST book**
  in v7 (see below), because the S-slots are shared between cast and research modes.
  - **v5.1** (crash fix): vanilla's `id≥100` SpellTypes filter loop @`0x42F2D1` ran *after*
    `cave_group`'s now-nil-padded list and read `[spell+0x10]` unguarded → AV. Fixed with a
    nil-guard hook @`0x42F2F1` that redirects nil/`id<100` entries past the filter.
- **v6** (4th feedback round): names were invisible — the memo at y84 was **clipped by its 80px
  parent panel** (child controls clip to panel bounds; cave-blitted icons bypass that, which is
  why *they* showed). Panels grown 80→127px (the vaInt8 DFM ceiling). Added "Turns: N Research
  Points: C" text and **per-icon names drawn under each icon** using `TImageLibraryFont` (see
  Reusable machinery) — memos became redundant and were reduced to a `Clear` only.
- **v7** (5th feedback round): v6's *static* DFM patches broke the cast book (taller panels +
  moved memos overlapped cast entries, since the S-slots are shared). **v7 removes all DFM
  patches** — cast view goes back to byte-exact vanilla — and handles research geometry **at
  runtime** instead: `cave_layout` writes each slot panel's `WinTop` directly (inlined
  `TAoWComponent.SetWinTop`) once per population, 3 entries/page at 112px pitch for research,
  vanilla spacing otherwise.
  - **v7.1** (6th feedback round): mixed/overlapping layout, and hovering one entry erased the
    row above's names. Root causes: (a) the panels have alignment **NONE**, so v7's
    relative-write-then-realign approach was a no-op — fixed by writing **final absolute** `Y`
    directly; (b) partial redraws only re-fire a control's `OnDraw` if the **control's own rect**
    intersects the dirty region, and the icons/names extended past the tiny 40×35 icon box — fixed
    by also writing the icon control's size fields so its rect covers the whole entry.
  - **v7.2** (crash fix): AV in `cave_layout` reading `nil+0x88`. Cause: **panels are
    window-class objects whose parent lives at `[obj+0xCC]`**, not the `+0x10C` control-level
    parent field that worked for `TAoWImage` — a genuine aliasing trap between sibling classes.
    Fixed with nil guards on the correct field.
  - **v7.3** (first-open pitch bug): vanilla pitch on the very first book open only. The S-panels
    have `Alignment ahTop` with `TopOffset` stored at `[pnl+0xD4]+0x20`; the first `Show` runs
    `ReAlign`, which recomputes from `TopOffset` and clobbers the population-time value. Fix:
    `cave_layout` writes **both** the alignment object's `TopOffset` (so any future `ReAlign`
    recomputes to the new layout) and the absolute `[pnl+0x88]`.
  - **v7.4** (first-open *offset* bug — self-healing fix): the very first population still ran
    before the page panel was absolutized, so titles landed ~14px high. Fixed with
    `cave_dlgupd`, an entry-hook on `TSpellBook.DlgUpdate` @`0x431270` (the dialog's per-tick
    update) that re-runs the population function whenever a panel's position doesn't match the
    expected value — converges to a no-op check and self-heals any future external disturbance
    within one tick (see Reusable machinery).
  - **v7.5** (7th feedback round): **glow-boost reverted** (see the warning box above — this is
    where that revert happened chronologically). Also restored the icon controls' size fields
    per-mode (research 262×104, cast back to vanilla 40×35) — the huge research rects had leaked
    into cast mode, amplifying the ghosting further. Added `cave_evtext` (research popups/log
    now name the tier, not the representative spell).
  - **v7.6** (8th feedback round): `cave_evtext` had a bug — `TMagicSphereRStr` holds loaded
    string **values**, not resourcestring records, but v7.5's cave `LoadResString`'d them anyway,
    reading record fields from a plain string → AV inside a try-frame → the popup silently
    disappeared. Fixed by passing the values straight to `TranslateRStr`. Also tier-ified the
    "Researched:" completion view (4 more hook-reused caves) and shipped the **glow ILB edit**
    (intensity 20%→40% at that point).
  - **v7.7**: the "Researched:" view showed only the tier name with no icons/names, because the
    completed tier's members are (by definition) researched and absent from the *candidate* side
    buffer. Fixed with a fallback: when the buffer has no matches, rebuild it directly from the
    **spell registry** (ids 0..511) instead of the candidate list.
  - **v7.8**: 40% intensity "seemed unchanged" — on bright parchment a 40% **intensity**
    (brightening) blend is nearly invisible. Raised to **70%**.
  - **v7.9** (taller highlight): wrapped two-line names ("Disease Cloud") spilled outside the
    lit strip, because `TInterfaceIL.DrawILI` draws it **unscaled** at its stored pixel size
    (254×82). Rebuilt the ILB image to 254×96 (documented at the time as 96px; the script's
    current, confirmed-applied value is **100px** — see the ILB section above) by duplicating a
    middle row, and made `cave_layout` also drive the **panel and button heights** per mode
    (`HILITE_H`), captured against a one-time BSS snapshot of the vanilla cast-mode values so cast
    mode is unaffected.

### Greyed, unclickable research entries — inherited spell-book state (fixed 2026-10-18)

Reported 2026-07-18, 2026-09-03 and 2026-10-18 (a player: "X out of the research pick, open it
later: every entry grey, none clickable; reloading fixed it"). The first two were put down to
vanilla's research lock, which never runs in the mod (below).

**Cause.** `cave_costskip` sends modes 2/3 from `0x42EAB1` straight to `0x42ECB1`. The range it
jumps over also holds `FillSlot`'s colour/enable block `0x42EB42`–`0x42EC4F`, the only code that
sets a slot's four label colours (vcall `+0x70`) and shows or hides its click button (vcall
`+0x6C`). The cast book and the research book are one `TSpellBook`, created once per process
(`Application.CreateForm` at `0x459D81`), sharing the eight slots, so a research entry kept
whatever the last cast-mode population left in that slot. Cast mode greys a slot (text
`0x4C4C4C`, button hidden, icon `Tag |= 0x10`) when:

| where | the slot is greyed if |
|---|---|
| map (mode 0) | the spell has no global flag (`[spell+0xC]` bit 0) — every entry under the Combat ribbon; or the leader is casting (`THero.Casting`, `[hero+0x84] ≠ 0`) — every entry |
| combat (mode 1) | the spell has no combat flag (bit 1); the leader is casting; or `CanCastSpellInstantly` fails (no mana, already cast this round) |

The state survived turns and reloads; a restart, or a cast view that put a castable spell in that
slot, cleared it. The X was incidental: what mattered was a spell-book view between the two
research openings. In the player's screenshot the titles and turns lines were grey while the
member names (cave-drawn in a fixed brown) stayed brown, and the hovered entry did not glow — the
button was hidden, not clipped as in the case below.

**Fix — `build_research_slotstate.py`** (`AoWz.exe`, applied 2026-10-18). Hook `0x42ED55`, 6 B
`8A 86 20 02 00 00` (`mov al,[esi+0x220]`): the head of `FillSlot`'s mode ≥ 2 tail, reached only
from `0x42ECB9`, no `.reloc` entry. `cave_slotstate` (`.hcol` `0x0062AF80`, 97 B) runs vanilla's
own normal-state block (`0x42EC0F`–`0x42EC4F`, byte-identical but for one `mov eax,edi` encoding)
in modes 2/3: name and memo `0x13243C`, class (the research turns line) and cost `0x5A2734`,
button visible, icon `Tag &= 0xF`. It then replays the displaced `mov` and jumps to `0x42ED5B`.
Modes ≥ 4 never skip vanilla's block and pass straight through. Surgical `--undo`; the SHA-1
round trip was verified. Unproven: not run in the game. The bug's repro, on an exe without the
fix: map spell book → Combat ribbon → close → open the research book.

**Vanilla's research lock is not in the mod.** In vanilla, mode 2 greys every entry and hides
every button while `magic+0x34 ≠ 0` (`0x42EB97`–`0x42EC0D`), because `TPlayerMagicControl` keeps
one progress counter (`+0x38`; `ReadWrite @0x5577C748` emits only ids `0x14` mana / `0x16`
researched list / `0x17` current / `0x18` points) and `ExecuteResearchSpell` overwrites it on a
switch. That code sits in the skipped block, so the mod has always let a research be switched
mid-way, forfeiting its points — `build_research_redraw.py` relies on that. **✅ Owner ruling
2026-10-18: entries stay clickable while a research runs; do not restore the lock.** It replaces
the 2026-09-03 ruling ("leave the lock as vanilla"), which assumed the lock was active.

⭐⭐ **Ask this first on any future research complaint — there are THREE cases, not two:**

| symptom | path to audit |
|---|---|
| entry **ABSENT** | the list path — `ListResearchSpells` → `ValidResearchSpell` (picks gate `tier ≤ GetSpherePicks`, the per-sphere ladder, already-researched) → `cave_group`. ⚠ Also check pagination: >6 open tier entries spill to the next spread. |
| entry **PRESENT but GREYED** | the slot state — in modes 2/3 only `cave_slotstate` sets it; check `build_research_slotstate.py` reads `INSTALLED`. Greying is per slot and has nothing to do with research progress. |
| entry **PRESENT, normal-looking, but the CLICK DOES NOTHING** | the **click path** — see below. This is a *silent* failure with no sound, no dialog and no state change. |

For the first case, `re_tools/save_research.py` decodes every player's researched list, current
research and points from a `.asg`/`.acg`.

### ⭐ ROOT CAUSE — the slot BUTTONS were never moved with their panels (fixed 2026-09-06)

**Reported as "some sphere researches were selectable and others were not."** A *simultaneous
mix* rules out `GetBusy` (per-player, kills every click at once). Inherited greying (above) is per
slot too, but it greys the text and kills the hover glow; a dead entry that still glows is
per-slot **geometry**.

⚠⚠ **The DFM lies about the hierarchy — measure this, never infer it.** The DFM lists `SxPnl` and
`SxBtn` as *flat siblings of the form* with identical Tops. **At runtime each `SxBtn` is
re-parented to become a CHILD of its own `SxPnl`.** A live dump
(`re_tools/spellbook_geom.py`, written for exactly this) proves it — every button reports
`parent = its own panel`:

```
slot 0  pnl T=27  H=100 TopOff=16    btn T=27  H=100 TopOff=16   parent=THIS-PANEL
slot 1  pnl T=131 H=100 TopOff=120   btn T=131 H=100 TopOff=120  parent=THIS-PANEL
slot 2  pnl T=235 H=100 TopOff=224   btn T=235 H=100 TopOff=224  parent=THIS-PANEL
```

So a button's `Top`/`TopOffset` are **relative to its panel**, and the panel is only **100 px
tall** (`HILITE_H`). The values actually stored there are **page-level Ys** — the vanilla
`30/110/190/270` pitch, or the research `16/120/224/328` pitch. Any row whose value is ≥ the panel
height is clipped entirely outside its parent and can never be hit:

| row | stored TopOffset | vs panel H=100 | result |
|---|---|---|---|
| 0 | 16 (or 30) | inside | **clickable** |
| 1 | 120 (or 110) | outside | dead |
| 2 | 224 (or 190) | outside | dead |

Slots 0 and 4 are row 0 of the left and right page, so exactly two entries survive — reported
first as "some selectable, others not" and then as "only the first row is selectable". Those are
the *same* defect described twice. `cave_layout` never touches `SLOT_BTNS` positions at all
(`_height_stores()` sets their **height** only), so the wrong page-level value simply persists.

⭐ **The hover "bake" is the tell.** An unresponsive entry still lights up and grows progressively
whiter on repeated mouse-over, because the panel *is* under the cursor and the book never repaints
the parchment between paints, so the translucent lit strip accumulates. Glow without response
means the **panel** is live and the **button** is clipped — not that the control is missing.

⚠⚠ **FAILED FIX — do not retry: `btn.Top = pnl.Top`.** It is the obvious move if you trust the
DFM's sibling hierarchy, and it is precisely wrong: it writes a page-level Y into a panel-relative
field. Measured result — identical symptom, row 0 only. The button must be positioned relative to
its **panel**, i.e. `Top = 0`.

**Fixed by `build_tierresearch_btnfix.py`** 🔨 APPLIED, UNTESTED (2026-09-08), `AoWz.exe` . 6-byte hook at **`0x0042F2DC`** (`mov esi,eax / dec esi / cmp esi,0`,
`.reloc`-free) → cave at **`0x00611F00`** with a slot table at `0x00611EE0`, both in the `.tres`
section's 288-byte slack. In research modes only, it makes each button exactly fill its own panel
— `Top = 0`, `TopOffset = 0`, `Height = panel height` — then replays the three displaced
instructions (`cmp` **last**, and `jmp` does not touch flags) and returns to `0x0042F2E2`. Zero is
unambiguously right: the button already has `L=0, W=254` inside a `W=262` panel. `--undo` restores
the 6 bytes and zeroes the cave.

### Cast book dead on reopen — zero-height slot buttons (fixed 2026-10-03, btnfix v2)

Reported as "the first open casts fine; reopen the book and the entries look normal but neither
glow nor click", intermittent. Measured live (`Heulax 26`, global tab, book open): every slot
button visible, **height 0**, sized flag `[btn+0x2E]` = 1; `BSS_BTNH` `0x45BC18` = 0,
`BSS_PNLH` = 80.

`cave_layout` captures the cast-mode button height once per session, on the first population, which
runs before the book's first `Show`. A `TAOWBaseButton` has no height until `Setup` runs its
`SetSize` (VMT `+0x30`, `aowInt` `0x59810FFC`: the Up image's height, BookWin #25 = 82 px), so the
capture is 0. The first `Show` sizes the buttons; any later cast-mode population (a reopen, or
`cave_dlgupd`'s self-heal re-run) stores the 0 back raw, the sized flag stays set, and `Setup`
(`0x598033D0`, runs `SetSize` only when `[+0x2E] == 0`) never re-sizes them. Text is drawn by the
panel's labels, so the entry still looks normal.

**Fix:** `build_tierresearch_btnfix.py` v2 — in every non-research mode its cave now calls each slot
button's own `SetSize` when the button has validated (`[+0x2C] != 0`). Unvalidated buttons are left
to `Setup`, whose `Validate` clears the sized flag. Cave `0x611F00`, 151 B. ⚠ `cave_layout` still
stores 0 into the cast buttons; **`btnfix --undo` re-breaks the cast book on every reopen.**

Unproven: the book was not reopened after the fix.

⚠⚠ **Do NOT "simplify" this by retargeting the `call cave_layout` at `0x42F2D7`.** That call is
one of `build_tierresearch_exe.py`'s verified HOOKS; retargeting it was tried and reverted,
because the tier script then fails its own "already applied" check and **ABORTS** — and it has no
`--undo`. `0x42F2DC` sits between its two verified sites in this function (`0x42F2D7` and the
`0x42F2F1` nilguard) and is claimed by neither, so **both scripts verify clean**.

⚠ `build_tierresearch_exe.py` cannot re-apply over changed content at all (it aborts on any blob
or hook difference). If it is ever rebuilt, re-run `build_tierresearch_btnfix.py` afterwards.

### ⚠ Two further silent no-ops on the click path (vanilla — not this bug, but real)

Both were found while chasing the above and are genuine silent-failure modes worth knowing.
`ExecuteSpellResearched @0x5577CBF8` zeroes **both** `+0x38` (points) and `+0x34` (current) on
completion, and `cave_grant` calls it first before granting the rest of the tier. Neither of these
explains a per-entry mix.

1. **`TPlayerMagicControl.ResearchSpell @0x5577D588` bails on `TPlayer.GetBusy @0x557516D0`.**
   Busy = the player does not hold the turn-event **token** (`TokenManager` vmt `+0x14`), or
   `player+0x48` busy-lock is set, or it is not their active turn, or the turn timer expired.
   On busy it returns false having done nothing. The exe's click handler tests it —
   `0x004307F4 test al,al / 0x004307F6 je 0x00430925` — and jumps to the handler's exit with **no
   feedback of any kind**. The spellbook never calls `GetBusy` (its only four call sites in
   `AoW.exe` are `0x40A376`, `0x40A755`, `0x4472DB`, `0x452BB0` — none in the book), so the entry
   still looks perfectly selectable. **Research completion is peak token traffic** (it happens
   inside `NewTurn` and fires a `TPlayerMagicEventLog` that is itself distributed as a TE), which
   is why clicking immediately after the "research complete" popup is the reliable repro.
2. **`ExecuteResearchSpell @0x5577D538` returns 0** if the chosen spell is already in the
   researched list. With tier grants adding a whole tier at once, a book populated *before* a
   grant can still offer an entry that is now already researched — clicking it does nothing.

⚠ **A stalled TE pipeline makes case 1 permanent.** Anything that leaves turn processing frozen
(e.g. the Death-altar exception holding `TArmy.IncommingStorm`'s change-notify lock — see the
storm section above) means the token is never released, so research can never be selected again
for the rest of that session. If research selection goes *permanently* dead, suspect a stalled TE,
not the spellbook.

**Left as-is.** The busy gate must stay — it enforces turn/token ordering and bypassing it would
dispatch TEs out of order in multiplayer. If the silence ever needs fixing, the cheap option is to
hook `0x004307F4` so a false return plays the standard denial sample (`Sound.PlaySample` is
already imported and called in this same unit at `0x0042E7D0`) before falling through to
`0x00430925`. Not built — the geometry fix above was the actual defect.

**Pagination is real** (>6 open tier entries page via `cave_group`'s `ceil(R/6)*8` arrangement,
sphere-major Cosmos→Water) — do not mistake a later sphere sitting on page 2 for a missing entry.

### Reusable machinery from this build

- **ILB image edit recipe** (from `build_glowilb.py`): raw 16-bit pixel data can be resized by
  duplicating a middle row N times (keeps soft top/bottom edges), appending the new data at EOF,
  and repointing just that record's `dataoff`/`size`/three `w,h` pairs — every other image's
  offset is untouched. Fits any ILB image edit, not just this one.
- **Blend machinery**: exe imports `GFXE.AlphaBlendTable` @`0x45D6A8` (100 per-percent 5-bit
  LUTs) and `IntensityBlendTable` @`0x45D6A4`; `TLookupBlendTableCollection100.GetLookupTables`
  thunk @`0x4018DC` (eax=collection, edx=pct) → a `TBlendTable`; any `TLibraryImage` then draws
  translucently via `[vmt+0x94]` (eax=img, edx=x, ecx=y, clip-ctx pushed first, table second,
  callee `ret 8`). `TLibraryImage.Show` @`0x5520E468` dispatches on `img+0x38` (0 opaque, 1
  transparent, 2 → jumptable on `img+0x39`: 0 explicit table, 1 Alpha, 3 Intensity, 4 Shadow, 5
  LinearAlpha, percent at `img+0x3C`). `TSprite16.ShowTransparent` is a hardcoded 50% alpha blend.
- **Drawing text from a cave**: `FontModule.Age8 = [[0x45A210]]+0x44`; thunks `SetColor 0x401A84`,
  `SetTextCentered(font,cx,y,[str],[ctx]) 0x401A94` — the idiom is copied from the vanilla
  unit-banner number draw @`0x40D2D8`. String manipulation via imported `@LStrCopy`
  (eax=src, edx=index, ecx=count, [&dest], thunk `0x401148`) into BSS `LStr` scratch slots that
  are **always `LStrClr`'d** first — the leak-free pattern for building strings in a cave.
- **Runtime control layout**: `TAoWComponent.SetWinTop` inlines to `[pnl+0x88]=y; [pnl+0xA4]=0`
  (from `aowInt @0x59802FCC`) — the control's own align pass recomputes children's absolutes from
  that. `Alignment ahTop`'s `TopOffset` lives at `[pnl+0xD4]+0x20`; `ReAlign @0x59803274`
  computes `Y = parent.h × TopOffPct/100 + TopOffset` — write **both** the relative `TopOffset`
  and the absolute position if a future `ReAlign` might fire (first-open races this).
- **⚠ Panel parent-field trap**: a *control*'s parent lives at `+0x10C`, but a **panel** (a
  window-class object) has its parent at `[obj+0xCC]` instead — the same aliasing-by-sibling-class
  hazard the project sees repeatedly; verify the concrete class before trusting an offset.
- **Self-healing layout via a dialog's per-tick update hook**: entry-hook the dialog's own
  `DlgUpdate`/`OnUpdate` method; if a live geometry field doesn't match its expected post-
  population value, re-run the population function. Converges to a no-op check and recovers from
  any future external disturbance (e.g. an unrelated event repainting mid-display) within one
  tick — general-purpose for any dialog whose first-open population races its own layout pass.
- **Slot-arranged nil-padded list compaction**: reshape a vanilla list into fixed-size groups by
  padding with nils and writing the result back into the **same list object** every downstream
  consumer already reads (`page*8+k` indexing, `FillSlot`, `SelectSpellBtnClick`,
  `SpellIconDraw`, paging by `GetCount`) — nil slots become hidden/unclickable panels for free,
  and every one of those call sites needs zero changes. Reusable whenever a UI list needs
  regrouping without touching its consumers.
- **Self-refreshing `TStringList` control**: `Clear` (`vmt+0x40`) then `Add` per line
  (`vmt+0x34`) on a control's own backing `TStringList` (e.g. a memo's `+0x118`) redraws it with
  no extra invalidation call — proven first in the combat-log work, reused here for the research
  memo.

### Behaviour notes / limitations
- `TMagicWin`'s research panel (title, members, sphere disc + numeral) and the Power
  Distribution dialog name the group since `build_magictab_tiername.py` (section after the
  EXE-layer table). Turn counts are correct everywhere because every display reads `magic+0x38`.
- The NewTurn event-log/popup **is** tier-ified (`cave_evtext`, v7.5/v7.6 — see the AS-BUILT DLL
  table and version history above): it names "Death I researched", not the individual spell.
  What's still silent is the *rest* of the tier's members — only the popup's own headline names
  the tier, each additional grant fires no announcement of its own.
- AI research is mechanically unchanged (its weighted single-spell pick just now completes the
  whole tier as a side effect); its internal turns *estimate* still reads the old per-spell cost —
  cosmetic only.
- Tomes still grant a single spell (`TItem.ExecuteUse` path untouched).
- MP: peers need the patched DLL; the exe layer is per-client cosmetic.

---

## Sphere Mastery casting-cost rework

**Status: 🔨 APPLIED, UNTESTED (2026-07-30).** `build_mastery_cost.py` · `AoWEPACK.dpl` ·
backup `AoWEPACK.dpl.pre-masterycost`. (`VA = file_offset + 0x55700C00`.)

| | opposed sphere | same sphere |
|---|---|---|
| vanilla | ×2.00 | ×1.00 (no effect) |
| now | **×1.50** | **×0.75** |

Doubling the opposed sphere is a hard lockout rather than a cost; +50% still stings without being
anti-fun, and the same-sphere discount makes casting a Mastery feel like *your* sphere's mastery
instead of purely a denial tool.

### The mechanic

`TGlobalMagicControl` lives at **`[[0x558FA040]+0x188]`**, holding a per-sphere counter array at
`mc+0x18+sphere*4`. `GetSphereManaDoubled @0x5577E230` is just `counter != 0`;
`Inc/DecDoubleSphereManaCount @0x5577E220`/`0x5577E228` adjust it.

**The discount needs no new state.** The *only* callers of `IncDoubleSphereManaCount` are the six
Mastery enchantments' `Activate` methods, and each flags **its own opposite**:

| Mastery | own sphere | flags |
|---|---|---|
| `TLifeMasteryEnchantment.Activate` @`0x557F2043` | Life (1) | Death (2) |
| `TDeathMasteryEnchantment.Activate` @`0x557F2499` | Death (2) | Life (1) |
| `TEarthMasteryEnchantment.Activate` @`0x557F338B` | Earth (3) | Air (4) |
| `TAirMasteryEnchantment.Activate` @`0x557F03DF` | Air (4) | Earth (3) |
| `TFireMasteryEnchantment.Activate` @`0x557F2BA7` | Fire (5) | Water (6) |
| `TWaterMasteryEnchantment.Activate` @`0x557F08DB` | Water (6) | Fire (5) |

So for a spell of sphere `S`: an opposed Mastery is active ⟺ `doubled[S] != 0` (vanilla's own
test); a Mastery of `S` itself is active ⟺ `doubled[opposite(S)] != 0`, where
`opposite(s) = s+1` if odd else `s-1` (Cosmos 0 has none) — fully derivable from state vanilla
already keeps.

### The chokepoint and the patch

`THero.CastingMana @0x557894EC` (vanilla):
```
557894EC  push ebx ; push esi
557894EE  mov  esi, edx                  ; esi = spell
557894F0  mov  ebx, [esi+0x14]           ; ebx = base cost
557894F3  mov  eax, [0x558FA040]         ; map        <-- the function's ONLY .reloc
557894F8  mov  eax, [eax+0x188]          ; TGlobalMagicControl
557894FE  mov  dl, [esi+0x20]            ; spell sphere
55789501  call GetSphereManaDoubled
55789506  test al,al ; je 0x55789510
5578950A  mov eax,ebx ; add eax,eax ; mov ebx,eax    ; cost *= 2
55789510  mov eax,ebx ; pop esi ; pop ebx ; ret
```
Single chokepoint, **20+ callers** — `CanCastSpell`, `CanCastCombatSpell`, `CastSpell`,
`ExecuteStartCasting`, `CastingTurns`, `TSpell.CombatSpellCast`, `TCombatSpell.CreateCA`,
`TUnitSpellCaster.GetRequiredMana`, every combat-spell `CreateCA` — so one patch covers every
cost preview, AI affordability check and actual charge (unit-casting is covered for free).

**Hook `0x557894F8`** (`mov eax,[eax+0x188]`, 6 B → jmp+1 nop), **cave `0x55812880`** (61 B),
returning to `0x55789510`. Hooked *after*, not at, `0x557894F3` because that instruction carries
the function's only base-relocation — hooking earlier would need a PIC anchor; hooking after
means `eax` already holds the correctly-relocated map pointer, so the cave is register/rel32 only:
```
mov   eax,[eax+0x188]              ; replay displaced -> mc
movzx edx, byte [esi+0x20]         ; S = spell sphere
cmp   [eax+edx*4+0x18], 0
jne   opposed
test  edx, edx                     ; Cosmos has no opposite
jz    done
ecx = (S odd) ? S+1 : S-1          ; opposite(S)
cmp   [eax+ecx*4+0x18], 0
je    done
ebx = ebx*3 >> 2                   ; own Mastery -> x0.75
jmp   done
opposed:
ebx = ebx*3 >> 1                   ; opposed -> x1.50
done: jmp 0x55789510
```
Vanilla's now-unreachable `×2` block (`0x557894FE`–`0x5578950F`) is left in place; `--undo`
restores it.

### Retuning, semantics, revert

Edit the constants and re-run `--apply` (rewrites the cave in place): `OPPOSED_MUL,
OPPOSED_SHIFT = 3, 1` (×1.50), `OWN_MUL, OWN_SHIFT = 3, 2` (×0.75), `ROUND_UP = False`. Any
mul/shift pair works (×1.25=`(5,2)`, ×0.5=`(1,1)`, ×2=`(2,0)`).

- **Precedence:** if a sphere *and* its opposite both have Masteries up, the opposed penalty wins
  (tested first) — the discount is skipped.
- **No compounding:** the engine stores a count but tests `!= 0`, so stacking the same Mastery
  twice does nothing extra, same as vanilla.
- **Rounding** truncates (favours the caster both directions: a 5-mana spell → 7 opposed, 3
  same-sphere). `ROUND_UP=True` biases the other way.
- **Cosmos (0)** is unaffected in both directions.
- **⚠ GLOBAL, not per-caster.** `TGlobalMagicControl` has no owner dimension — this is vanilla's
  own design. Casting Fire Mastery makes fire spells 25% cheaper for **every** wizard on the map,
  not just the caster. Making it caster-only would need new per-player state the engine doesn't
  have — a materially bigger feature.

**In-game checklist (not yet run):** with a Mastery active, compare spellbook costs against base:
(1) an opposed-sphere spell reads **+50%** (12→18), not double; (2) a same-sphere spell reads
**−25%** (12→9); (3) an unrelated sphere and any Cosmos spell are unchanged; (4) the mana actually
charged matches the displayed cost for both a hero cast and a unit-caster cast.

**Revert:** `build_mastery_cost.py --undo` — restores the 6 displaced bytes and zeroes the cave,
touching no backup.

### Coupling — the vanilla instant-cast raw-cost bug

**Vanilla bug, byte-proven against `AoWEPACK_original_backup.dpl`; fixed and confirmed 2026-08-27
by a different feature's script** (`build_caster_cost.py`, full write-up in
`03-abilities-added.md` §6) — not this file's script, but the coupling to Sphere Mastery
is direct and belongs here.

`THero.CastSpell` takes an **instant** branch when `CastingMana(caster,spell) ≤ [hero+0x80]`
(casting points). On that branch, three sites **re-read the cost raw** (`[spell+0x14]`), bypassing
`CastingMana` — and the Mastery multiplier with it — entirely: `TSummonSpell.Activate
@0x557E44F8`, `TGlobalEnchantmentSpell.Activate @0x557EFA7C`, `TSummonSpellTE.Process
@0x557E4353`. All three are byte-identical live vs pristine — original 1999 behaviour. Nothing
rescues it: the sphere penalty is applied *inline inside* `CastingMana` (`call
GetSphereManaDoubled @0x55789501`), and `GetSphereManaDoubled @0x5577E230` has **exactly one
code caller** — that site.

**Why it was never noticed:** `TSpellTE.Validate` re-checks the **raw** cost while `CastSpell`'s
instant-branch test uses whichever cost function actually ran — so the sign of the modifier
decides the symptom:

| | vanilla ×2 penalty | Mastery's ×0.75/×1.50 (before the fix) |
|---|---|---|
| instant branch entered when | `2R ≤ P` | `0.75R ≤ P` (own-sphere case) |
| `Validate` re-check (`R ≤ P`) | implied by `2R ≤ P` — cannot fail | fails when `0.75R ≤ P < R` |
| symptom | pays `R`, not `2R` — penalty silently waived | **spell does nothing at all** |

A penalty makes the gate *stricter* than the re-check, so it degrades gracefully; a discount
loosens the gate *below* the re-check and opens a hard silent-failure band. **⭐ Generalise:
whenever a gate and a later re-check read different versions of the same number, check which
direction the modifier pushes the gate relative to the re-check** — invisible until looked for.

In vanilla only the cheap summons escaped (Boar 9, Black Spider 12, Frog 18) — Syron (240) and
the dragons (120) are too expensive to cast instantly, so they channel through
`ExecuteStartCasting` and were always correctly doubled. **Fixed 2026-08-27** (Sites A/B/C,
`build_caster_cost.py`): instant summons/global enchantments now route through `CastingMana`, so
**Sphere Mastery reaches them for the first time**, and its own silent-fail band closes too — at
casting level 5 this newly scales 9/13 summons and 2/12 global enchantments, and un-breaks 2
summons + 4 global enchantments that previously did nothing when cast at a discount.

**Closed at the wallet, 2026-09-25 (🔨 APPLIED, UNTESTED)** — `build_caster_wallet.py`. The
remaining raw-cost paths are not fixed site by site; the three places every one of them funnels
through now turn a cost **equal to** `[spell+0x14]` into `CastingMana(hero, spell)`:

| hook | site | covers |
|---|---|---|
| F | `THero.CanCastSpellInstantly` `0x5578964A` → cave `0x5584D300` (78 B) | the `TSpellTE.Validate` re-check, the combat spellbook (`AoWz.exe 0x42EB82`), the TCAI gate (`AoWTCPCK 0x4187BB`), all five AI `AIExecuteCastSpellAction` gates |
| CD | `TSpell.CastingDone` hero branch `0x557794D6` → cave `0x5584D360` (28 B) | every world-map charge (43 callers), incl. the ~30 own-sphere-Mastery spells, Cosmagic Scrying `0x557E85F9` and the AI paths |
| CCD | `TSpell.CombatCastingDone` hero branch `0x55779517` → cave `0x5584D3A0` (30 B) | auto-resolve `TCombatSpellCA` / `TExclusiveCombatSpellCA` / `TMultiTargetCombatSpellCA` / `TUnitSpell.ExecuteCA` |

Exact, not `min()`: the ×1.5 opposed-sphere surcharge is now charged on instant casts too. Callers
that already pass `CastingMana` (tactical `TSpell.CombatSpellCast`, Sites A–C) are unaffected —
their cost is either ≠ raw or equal to `CastingMana`. Safe because every gate ahead of a charge
ends in `THero.CanCastSpell`'s mana ≥ `CastingMana` test (`0x5578976E`). `--undo` is surgical.

**The strategic spellbook's page follows the wallet** (2026-10-21, `build_spellbook_castpage.py`,
`AoWz.exe`). The click handler (fn `0x430788`) chose "cast and close" or the casting page by comparing
casting points with the raw `[spell+0x14]` at `0x430844`, so a discount that made a spell instant
still opened the casting page, and the ×1.5 surcharge closed the book on a spell that had only
started. `0x430833–0x430852` now calls `CanCastSpellInstantly` (thunk `0x4027A4`; EAX hero, EDX spell
id, ECX raw cost — hook F turns it into `CastingMana` — and the handler's message local on the
stack, `ret 4`) and takes `0x430871` or `0x4308AC` on its answer. In place, no cave; from Inioch's
share9.

**⚠ Forward hazard:** `build_caster_cost.py`'s Sites A–C are what makes instantly-cast
summons/global enchantments visible to `build_mastery_cost.py` at all — **undoing Sites A–C
silently re-exempts those spells from the Mastery multiplier**, reverting to the vanilla
silent-waive behaviour above. Not a bug in `build_mastery_cost.py` itself; expensive to re-derive.

---

## Crusade spawn-table rework

**Status: 🔨 APPLIED, UNTESTED (2026-07-29).** `build_crusade_spawns.py` · `AoWEPACK.dpl` ·
backup `AoWEPACK.dpl.pre-crusadespawns`. (`VA = file_offset + 0x55700C00` (CODE); DATA
`off = VA − 0x55701200`.)

> **Not the same defect family as the exploration-site rosters.** Crusade routes every roll
> through `AoWE.TAoWHSMap.Random @0x5577827C`, correctly advancing the map's persistent RNG state
> — two casts genuinely differ. The repetitiveness is **hardcoded table size**, design, not a
> seeding bug. (The seeding-bug family is `10-ai-and-structures.md`, out of scope
> here.)

### The class

`GlobalSpells.TCrusade` — spell id **`0x22`**. `Create @0x557ED148`, `PlaceParty @0x557ED1EC`,
`ExecuteTE @0x557ED340`, `Activate @0x557ED664`. Every summoned unit is granted ability **`0x65`**
(`PassiveAb.TCrusaderAbility`, a `TDurationAbility` — crusaders are temporary). `PlaceParty` only
*places* an already-built army (random hex within radius 20 of the caster, `TArmyHS.PlaceEx`,
behaviour `10`) — it never chooses units.

### Why it felt repetitive — three independent causes (vanilla)

```
roll = Random(100)
if roll < 20:                                   # 20% branch
    1 army, 1 unit, type = TABLE_A[Random(1)]    # Random(1) is a DEAD ROLL — always index 0
else:                                            # 80% branch
    2 armies of Random(3)+4 units, each unit TABLE_B[Random(2)]     # only 2 types, rolled per-unit
    1 army of 2-3 units, all TABLE_C[Random(3)]                     # rolled ONCE -> homogeneous
```
1. The bulk of every cast (8–12 of ~10–15 units) is drawn from `TABLE_B`'s **2 entries**
   (Legionary/Archer).
2. `Random(1)` in the 20% branch can only ever be 0 — that branch is *always* a single Astra.
3. The third army's type is rolled **once, outside** the per-unit loop — always homogeneous
   (2 Valkyries, 2 Avengers, or 3 Paladins, never mixed).

Six contiguous dwords at `0x558E8E98` hold `TABLE_A`(1)/`TABLE_C`(3)/`TABLE_B`(2) — **the tables
overlap in address space by construction**; anything written into that region touches more than
one table. Unit ids resolve against `Unitres.pfs`, which is Ziggurat data — the names below
describe this install, not a generic one.

### The rework

Replaces the entire spawn section with one table-driven cave; reproduces vanilla's per-unit
sequence exactly (`TAbstractUnit.Create` → `GetUnitResource` → `SetUnitResource` → grant `0x65` →
army `+0xAC` → post-init `+0x2C`) and reuses vanilla's own `PlaceParty`. Only *which* units appear
changes.

- **Hook `0x557ED3CC`** (`mov edx,0x64`, the `Random(100)` opening the spawn section), 5 B →
  exact 5-byte `jmp`, no padding. **Resume `0x557ED611`** (the `CastingDone` + SFX tail). The
  581 bytes of vanilla spawn code between are unreachable and left in place.
- **Cave `0x55812500`**, 768 B reserved (82 B data + 353 B code, code entry `0x55812560`).

**Data format** (offsets from cave base): `THRESH[3]` cumulative % thresholds (20, 40, 100);
`LISTOFF[6]`/`LISTLEN[6]` per-pool offset/length; `LISTS[13]` concatenated unit-id bytes;
`OUTCOMES[54]` = 3 outcomes × 3 stacks × 3 entries × (pool, count). A one-element pool is just
"always this unit"; counts of 0 are skipped.

**Pools** (installed Ziggurat unit ids): `a` tier1 `[126 Archer,127 Chanter,129 Legionary,135
Legionary]` · `b` tier2 `[128 Paladin,130 Spirit Puppet,136 Chariot]` · `c` tier3 `[131 Titan,132
Valkyrie,134 Avenger]` · `astra [133]` · `d` catapult `[251]` · `valkyrie [132]`.

**Outcomes:**

| chance | composition |
|---|---|
| 20% | Astra; 8×a; 8×a |
| 20% | 3×Valkyrie; 4b+4a; 4b+4a |
| 60% | 3b+4a+1d; 2c+5b+1d; 1c+3b+4a |

The pool index re-rolls **per unit**, so `8a` is eight units mixed across the four tier-1 types,
the opposite of vanilla's homogeneous third army. ⚠ The 60% branch's last stack was originally
specified as `1c3b5a` (9 units) — exceeds AoW1's 8-unit army cap; trimmed to `1c3b4a` at the
user's instruction. `TArmy.AddUnit @0x5578E86C` has **no explicit capacity check** (delegates to
the unit's own vtable `+8`), so an over-cap stack would most likely lose a unit silently rather
than crash — the build script validates every stack at build time and warns.

**Safety:** `EBX`/`ESI`/`EDI` are pushed by the function prologue and unread by the tail, so the
cave owns them; its own 0x18-byte frame is balanced before the resume jmp; `EBP` untouched
(`[ebp-4]`=Self/spell, `[ebp-8]`=caster, both needed by `PlaceParty`). Every global is reached via
the call/pop rebase-delta idiom (kept in the stack frame because `Random()` clobbers
`EAX/EDX/ECX`); no absolute data reference is emitted. Every roll still goes through
`TAoWHSMap.Random`, so the map RNG state advances correctly and MP peers stay in lockstep.
Verified by an image-wide rel32 scan that nothing outside jumps into the bypassed
`0x557ED3D1..0x557ED610` range (the one scan hit was a data byte whose "target" lands
mid-instruction — a false positive, not a real control-flow edge).

**In-game checklist (not yet run):** cast Crusade several times; expect the 60% outcome to
dominate; confirm tier-1 stacks are visibly mixed (not eight of one type); catapults should
appear in two of the three 60%-branch stacks; the rare Astra outcome should still yield exactly
one Astra; no stack should ever show 9 units.

**Retuning:** edit `SPEC`/`LISTS` at the top of the script, re-run `--apply` (rewrites in place).
**Revert:** `--undo` restores the vanilla 5 bytes and zeroes the cave, touching no backup — the
vanilla spawn tables at `0x558E8E98` and the vanilla spawn code are left in place and are
restored to service.

### Cave-space map for the shared free-CODE region (local excerpt)

Per this project's convention, the canonical project-wide cave-ownership table belongs in
`12-re-toolchain.md` — add to it there when allocating a new cave. This is the slice covering
this file's own four features, in the free CODE run `0x55812219..0x558E7918` (~874 KB); no single
source doc showed all four together, so this excerpt is consolidated here from each script's own
constants:

| range | owner | size |
|---|---|---|
| `0x55812400`–`0x5581247F` | `build_sitedefender_vary.py` (not in this file — AI/sites topic) | 128 B |
| `0x55812500`–`0x558127FF` | `build_crusade_spawns.py` | 768 B reserved (449 B used) |
| `0x55812800`–`0x5581283F` | `build_stormeffectroll.py` | 64 B |
| `0x55812840`–`0x5581287F` | *free* | 64 B |
| `0x55812880`–~`0x558128BD` | `build_mastery_cost.py` | 61 B |

Next free cave in this region: **`0x558128C0`** upward (or the `0x55812840` gap, if small
enough). Different free zone from tier research's `0x5580ED80..0x5580F400`.

---

## Storm & Poison Plant debuff protection — roll vs Resistance

**Status: 🔨 APPLIED, UNTESTED (2026-07-30).** `build_stormeffectroll.py` · `AoWEPACK.dpl` ·
backup `AoWEPACK.dpl.pre-stormeffectroll`.

### The pipeline (per unit)

`TArmy.IncommingStorm(army, stormIdx, caster) @0x557904b4` → for each unit,
`TAbstractUnit.ExecuteStormDamage(unit, stormIdx) @0x55780668` does two separable things:

1. **Base damage** (already respects immunity/protection): builds a damage-type set from
   `StormDamageType[stormIdx]` (`0x558e8330`) and calls `ExecuteDamageRole @0x55781ac4` — 0
   damage if immune (`GetImmunityTypes`, vmt`+0xEC`), half if protected (`GetProtectionTypes`,
   vmt`+0xF0`).
2. **The debuff** — *only if* clamped base damage `> 0`, selects a per-storm effect mask and
   calls **`ExecuteDamageEffects(unit, mask) @0x55781e28`** — the per-unit debuff applier,
   distinct from the terrain change and the raw damage above.

| idx | Storm | base dmg type | effect mask | debuff (ability id) |
|---|---|---|---|---|
| 0 | Blast | `0x200` | — | none |
| 1 | Fire | `0x01` | — | none |
| 2 | **Death** | `0x20` | `0x20` | **Cursed** (`0x5d`) |
| 3 | **Divine** | `0x40` | `0x40` | **Vertigo** (`0x62`) |
| 4 | Ice | `0x02` | — | none |
| 5 | Lightning | `0x04` | — | none |
| 6 | **Pestilence** | `0x10` | `0x10` | **Poisoned** (`0x60`) |
| 7 | Acid (`build_acid_storm.py`, 2026-11-16) | Physical (byte 7 at `0x558E8337`) | — | none |

**A unit at sea takes four times the storm's damage rating** (corrected 2026-12-17; this note called
it a terrain bonus). Before the storm switch `bl` is set for a unit with Sailing
(`GetAbilityEnabled(0x17)` at `0x55780682`) or, without it, for a swimmer (`GetMoveTypes & 2`) on a
hex its other movement types cannot enter (`0x5578069B`..`0x5578071B`). After the switch
(`ebp` = attack, `esi` = damage) `0x5578079A` holds `imul esi,esi,2` twice where vanilla has one
doubling (`mov eax,esi / add eax,eax / mov esi,eax`, same 6 bytes): damage ×4 live, ×2 vanilla; the
attack is not changed. A hand edit with no owning script and no `--undo`; treat
`ExecuteStormDamage`'s tail as already modded when layering. The Sailing card states it since
2026-12-17 ("Card texts brought in line with the engine" below).
**Open, for the owner (2026-12-17):** no script or dated record sets ×4 (this note said only that
the install held ×8 before an earlier patch lowered it), and until 2026-12-17 the Sailing card said
"double damage from Storms". Is ×4 the value meant, or should the engine go back to ×2?

The **only** callers of `ExecuteDamageEffects` are
`ExecuteStormDamage` and `PoisonP.TPoisonPlant.TriggerArmyDamage @0x557C41D2` — xref-verified.
⚠ Holy/Unholy Ground's own `TriggerArmyDamage` only ever call `ExecuteDamageRole` for typed
damage; their `0x40`/`0x20` constants are **damage types**, not effect masks — they never apply a
debuff at all, despite an older note in the source material implying the "ground damager" column
meant the debuff applier.

### The vanilla gap this feature closes

`ExecuteDamageEffects @0x55781e28` masks the effect set with `~GetImmunityTypes` but **never
reads `GetProtectionTypes`**:
```
55781e3d  call [edx+0xEC]           ; GetImmunityTypes(unit)
55781e45  not ebx ; and bx,[esp]    ; mask &= ~immunity   <-- respected
55781e56  test bl,0x10 ; ... -> ExpandAbility(0x60) Poisoned
55781e79  test bl,0x20 ; ... -> ExpandAbility(0x5d) Cursed
55781e9c  test bl,0x40 ; ... -> ExpandAbility(0x62) Vertigo
```
**Immunity already fully blocked the debuff, twice over** — 0 base damage means the `dmg>0` guard
never dispatches the effect call at all, and even if it did, `~immunity` clears the bit. **But a
merely-protected unit takes half damage (`>0`) → the debuff dispatches → gets applied at full
strength, because protection is never consulted.** That is the gap.

The richer sibling `ExecuteDamageEffectsRole @0x55781ba4` *does* check protection (per-bit
`GetAbilityEnabled` immunity-ability + `GetProtectionTypes` + a resisted `HitRole`) but only
**rolls** which effects pass — it never applies them — and vanilla calls it **only** from the
tactical-combat path (`TCombatUnit.ExecuteDamageEffectsRole @0x55724c3c`). The strategic-map
storms/plants use the simpler immunity-only function. **The pattern to copy** (from Holy/Unholy
Ground's own damage-gating, which is the same shape as `ExecuteDamageRole`'s own imm/prot check):
alignment/ability-1 blanket gate first, then the type-specific imm/prot check inside the shared
damage function.

Effect-type bits: `0x10` poison, `0x20` death, `0x40` holy (plus `0x01/0x02/0x04` fire/cold/
lightning and `0x80/0x100/0x200` physical/wall/none, unused here). Immunity/Protection ability
ids (from `RegisterPassiveAbilities @0x557bc1cc`): poison `0xa`/`0x49`, death `0xb`/`0x46`, holy
`0xc`/`0x48`. **Vertigo note:** Divine Storm's Vertigo is dispatched through the **holy** bit only
— there is no dedicated vertigo resist; holy immunity/protection is what gates it, thematically
odd but how the engine models it.

### Design considered but not built — hard protection block

An earlier, simpler design (documented, never applied) would have hooked the storm debuff call
site directly (`0x5578080f`, `mov eax,edi; call ExecuteDamageEffects` → cave) and cleared each
unit's *protected* bits out of the effect mask before the call — a **hard, deterministic block**:
protection fully prevents that storm's debuff, base damage unchanged. It was **superseded before
being built** by the roll-vs-Resistance design actually shipped (§ below), which (a) covers
`TPoisonPlant` too by hooking the shared function instead of one call site, and (b) matches how
tactical combat already treats the identical mask — a probabilistic resist via `HitRole`, not a
boolean gate. The hard-block variant remains a valid fallback if probabilistic behaviour is ever
unwanted: hook the same call site, `AND` the mask with `~GetProtectionTypes(unit)` before the
`ExecuteDamageEffects` call — a handful of register-only instructions, trivial to rebuild.

### The shipped fix — roll against Resistance

**Hook `0x55781E28`** (`ExecuteDamageEffects` entry, 8 B `53 56 57 51 66 89 14 24` →
`E9 <rel32> 90 90 90`), **cave `0x55812800`** (27 B, shares the free-CODE region — see the
consolidated cave map in the Crusade section above), resume `0x55781E30`:
```
and  dx, 0x70              ; only poison/death/holy exist here
push eax                   ; preserve Self across the roll
call 0x55781BA4            ; ExecuteDamageEffectsRole(Self, mask) -> AX = survivors
mov  dx, ax
pop  eax
push ebx / esi / edi / ecx ; replay the displaced prologue
mov  word ptr [esp], dx    ; ...with the ROLLED mask
jmp  0x55781E30
```
Chains directly because `ExecuteDamageEffectsRole`'s result bits are the **same bit values** as
its input mask (verified: poison `0x10`, death `0x20`, holy `0x40`, etc.). `and dx,0x70` is the
guarantee that nothing strategic ever receives a combat-only status: `ExecuteDamageEffects`
implements *only* the three branches above, and masking to `0x70` makes that explicit and
caller-independent regardless of what a future caller might pass.

**Effect chance — corrected formula.** `clamp(50 + 5×(strength − effRES), 10, 90)` via
`HitRole @0x55725D98`. Per-type strengths in the rolled path: poison 3, death 4, holy 3 (fire 4,
cold 2, lightning 6 exist in the function but are masked out here). A matching *partial
protection* adds **+2 RES** against that type.

⚠ **This corrects the source investigation, which quotes `50 + 10×(...)`.** That was written
2026-07-30, before the project-wide 5%-scale conversion (`build_hitslope5.py`, applied
2026-08-24) halved every to-hit-family slope in the DLL, `HitRole` included — see the project
rule (`01-combat-maths.md`) that a slope, increment or clamp must be byte-diffed against the
pristine DLL before being quoted, never taken from a decompile or an older doc. Byte-verified:
`0x55725D9D` is vanilla `03 C0` (`add eax,eax`, the doubling) and is live `90 90` (nop'd) — the
same doubling-removal pattern `01-combat-maths.md` documents for `ExecuteDamageRole`.
Worked example with the corrected formula, Death Storm (strength 4): RES 4 → 50%, RES 0 → 70%,
RES 8 → 30%; the 10% floor is reached around RES 11–12 for all three types, and the 90% cap is
**not reachable** at RES ≥ 0 for poison/death/holy (max is 65–70% at RES 0) — the investigation
doc's "RES ≤ 4 → 90% cap / RES ≥ 9 → 10% floor" illustration was computed under the pre-conversion
10pp scale and no longer applies verbatim.

**Correction — `0x55725D9F` provenance.** The same investigation doc separately flags a second
live edit a few bytes later, `lea eax,[eax+eax*4]` → `imul eax,eax,5` at `0x55725D9F`
(`HitRoleProbability+0x05` mirrors it at `0x55725DD1`), as "provenance unknown... an undocumented
hand edit." **That is wrong — it is owned by `build_hitslope5.py`**, which patches the
immediately preceding byte `0x55725D9D` as part of the same 10pp→5pp edit: vanilla computed
`diff×2` (the now-nop'd doubling) then `×5` (the original `lea` idiom) = `×10`; live computes
just `diff` then `×5` (re-encoded as a tunable `imul` imm8, same value, same length) = `×5`. Both
addresses are one coherent edit, not two unrelated ones.

**Consequences (real behaviour changes, intended):** protection now matters (+2 RES against the
matching type, closing the original gap). Divine Storm Vertigo gains the rolled path's extra
`vmt[0x114]() != 2` gate — resolved: `vmt+0x114` = `TUnit.GetUnitType @0x55782808`, reading
`byte[[unit+0x40]+0x30]` = tag `0x15` in `Unitres.pfs` (0 humanoid/racial [96 units], 1
monster/creature [61], 2 machine [23: Battering Ram, Bombard, Catapult, Air Galley, Undead Bone
Ram, …]). `!= 2` means "is not a machine" — machines cannot be given Vertigo under this path,
consistent with the same gate blocking stunned (lightning) and lifesteal healing elsewhere.
Immunity is unchanged (already blocked twice over, see above).

### ⭐⭐ The Death-altar exception was a STALE `.reloc` ENTRY — not this feature, not the combat log

**Root cause, 2026-09-11.** The Death/Divine dispatch rewrite in `ExecuteStormDamage` replaced
vanilla's `mov dx,[0x55780840]` at `0x557807F8` (which carried a base-relocation at RVA `0x807FB`)
with `jmp 0x55780816` + `mov dx,0x20`, and **left the relocation entry in the table**. The Windows
loader therefore added the rebase delta to `0x557807FB`'s dword on every launch — in memory only —
smashing `0x557807FD/FE`, i.e. the `mov dx,0x20` that is the **Death** arm. Divine (`0x55780802`)
lies past the relocated dword and Pestilence (`0x55780808`) keeps its own valid entry, which is
exactly why only the Death Altar faulted. `EExternalException … at 000807FE / 80000003` decodes as
"the second corrupted byte became an `int 3`". Fixed by `build_relocfix.py` (entry type `3 → 0`);
full decode, the six other stale entries it found, and the standing `--audit` are in
`12-re-toolchain.md` §5.2c / §6.5a.

⚠⚠ **Nothing below this line was the cause.** The two paragraphs that follow record real, separate
defects that were fixed on the way; neither is known to have changed anything the player could see.

**Cross-feature interaction — the combat-log emitter ran off the tactical path.**
`build_effectroll.py` repointed all
six of `HitRole`'s call sites **inside** `ExecuteDamageEffectsRole` to combat-log stubs that call
`HitRole` and then run the shared emitter @`0x5580F605`, so storm/plant rolls now run those stubs
too. The emitter's `'CLG1'` magic guard is **NOT** a "combat is happening" gate — the `.clog`
section carries that magic permanently, so the guard passes on the strategic map, and the emitter
(Delphi string allocations + ring writes) ran for every Death/Divine/Pestilence storm and every
auto-resolve.
**`build_effectroll_tacticalgate.py` (🔨 APPLIED, UNTESTED 2026-09-06)** hooks the emitter entry and
requires `RING_TACTICAL` (`0x60D00C`) `== 1` (set only while the tactical combat map is active), so
off the tactical path the effect still lands/resists exactly as before but nothing is emitted; in
live tactical combat the log is unchanged. Cave `0x55810500`; SizeOfImage guard runs first so the
`0x60D00C` read is never reached in `AoWDevEd`. `--undo` restores the 5 displaced bytes and zeroes
the cave.

**PIC/safety:** no absolute data references — rel32 call/jmp and register ops only, rebase-safe
with no load-delta anchor needed. No recursion (`ExecuteDamageEffectsRole` never calls
`ExecuteDamageEffects`). Tactical combat is completely untouched — it reaches the Role function
directly via combat vmt `+0x118`, never through the hooked entry point.

**In-game checklist (not yet run):** cast Pestilence / Death Storm / Divine Storm on a stack with
mixed Resistance — high-RES units should still take damage but frequently shrug off the debuff;
low-RES units should usually still get it. Verify a Poison Plant behaves the same. Confirm no
unit ever comes out frozen/burning/stunned from a strategic-map source (should be structurally
impossible per the `and dx,0x70` mask).

**Revert:** `build_stormeffectroll.py --undo` — restores the 8-byte prologue and zeroes the cave,
touching no backup.

### ⚠ Open item — which RNG generator this cave actually draws from

This project's standing rule is that a cave draws from the generator its **host function**
already uses, and that replicated game state (damage, status effects) should be SYNCED while
tactical-combat rolls are correctly RAW — `HitRole` itself is a vanilla **RAW** drawer, and that
is correct *inside combat*, because `TCombat.Execute` re-anchors `System.RandSeed` from one
synced draw at the top of every battle before running the fight deterministically off raw draws.

This feature's cave calls straight into `ExecuteDamageEffectsRole` (→ `HitRole`, RAW) from
**`ExecuteStormDamage`/`TriggerArmyDamage` on the strategic map** — outside any combat
re-anchor, and with **no reseed bridge** of the kind `build_arena.py` uses before calling
`GenerateItem` (`System.RandSeed := TAoWHSMap.Random(map,$FFFFFF)` immediately before a RAW-
drawing engine call). Live client-side rendering callbacks (`*.Show`, `*.NewFrame`, …) are
documented in `12-re-toolchain.md` (the RNG rule's full derivation — see also its condensed
form in this project's `CLAUDE.md` and `01-combat-maths.md`'s "Two RNGs" summary) as **also**
drawing RAW, at rates that differ per peer — which is presumably exactly why combat needs its own
re-anchor in the first place. Whether that contamination can reach `System.RandSeed` between the
last synced draw and a NewTurn storm-damage roll is not established either way in the source
material.

`12-re-toolchain.md`'s own RNG-site audit table lists "storm effect roll" among 13 sites
"already SYNC" — but unlike every neighbouring row in that table, it gives no per-site VA or
reasoning for that classification, and that same document states explicitly that its audit tool
**cannot see** a cave that reaches the RNG only through a caller like `HitRole` (the identical
structural situation is flagged, in that same document, as an open, untested MP-safety question
for `build_minddecay_oos.py`). Reading the actual live script confirms no reseed bridge is present.

**This is flagged, not fixed — do not invent an answer.** The concrete check that would settle
it: an actual multiplayer session, casting these storms/the poison plant repeatedly across
several turns, watching for the out-of-sync dialog firing later on an unrelated synced draw (the
documented symptom of a silent raw-stream drift). If it turns out to be a real problem, the fix
is the same one-line bridge `build_arena.py` already uses, inserted immediately before the
`call 0x55781BA4` in this cave.

---

## Animate Dead — permanent undead (undocumented pre-convention change)

**Status: 🔨 APPLIED, UNTESTED (recorded 2026-09-04)** — the change is already in the live
`AoWEPACK.dpl` and predates the recording convention. **No owning build script, no `--undo`, no
prior notes entry.** Found while investigating a freeze Inioch reported in his own build. Whether it
has ever been exercised in play is unknown, so the checklist below stands. Same class as the
`0x5580C240` Marksmanship cave (see the cave table in `12-re-toolchain.md`): an author hand-edit,
not corruption — **ask the author rather than reverse-engineering intent.**

### What the live DLL does

`CombatSpells.TAnimateDeadCA.Execute @0x557FA2F4` differs from the pristine backup in exactly two
places. `CombatSpells.TRecallSpiritCA.Execute @0x557FA0D4` is **byte-identical vanilla** and still
raises battle-only spirits (it keeps its two `0x82` grants at `0x557FA126` / `0x557FA149`).

| VA | pristine | live | effect |
|---|---|---|---|
| `0x557FA346` | `ba c9 00 00 00 e8 00 ad f8 ff` — `mov edx,0xC9; call GetUnitResource` | `e8 45 1f 01 00` + 5×`90` | unit type chosen by a cave instead of hard-coded 201 |
| `0x557FA369` | `ba 82 00 00 00 8b c3 8b 08 ff 91 94 00 00 00` (15 B) — grant ability `0x82` | 15×`90` | **the raised unit no longer gets "Combat Resurrected"** |

Cave `0x5580C290`, 31 bytes:

```
push eax / mov eax,esi / shr eax,4 / and al,3 / cmp al,3 / pop eax
je   -> mov edx,0xC6          ; 198 Archer Undead
else    mov edx,0xC9          ; 201 Swordsman Undead
call AoWE.TUnitResourceList.GetUnitResource @0x55785050 / ret
```

### Why removing `0x82` is what makes them permanent

Ability `0x82` is **"Combat Resurrected"**. `AoWE.TCombatUnit.Finalize @0x55724D44` is the point at
which a combat unit either dies or becomes a strategic unit:

```
if (dead) || unit.Has(0x82) || unit.Has(0x83):   destroy the combat unit; RETURN
if (mode == 2):                                  TAbstractUnit.Place(unit, x, y, 1, player, level)
```

`0x82` means *do not promote this unit to the strategic map*. With the grant nop-ed, the raise falls
through to the ordinary survivor branch and is `Place`d — the same call the vanilla summon path
uses — so it becomes a properly registered strategic unit with a real id and the normal
lifecycle. This is a clean way to do it, not a special case.

**No `Summoned` (`0x9B`) enchantment is attached.** Those two deltas are the only changes in the
function, no build script touches `TSummonedAbility`, and `TSummonedAbility.Remove @0x557BB210`
byte-diffs identical to pristine. A Ziggurat-animated undead is therefore a **free, permanent,
upkeep-less ordinary unit**: no mana cost, no dispel-kill, and it goes independent with the rest of
the army when its owner is defeated.

### ⚠⚠ THE DANGER — never attach a persistent enchantment to these units

**Giving these permanent undead a player-registered enchantment — Summoned plus upkeep, the
obvious "make them cost something" change — buys a hard lock at game over.**

Inioch hit exactly this in his own build (changelog 2026-09-04): *"The game froze (hard lock, both
tactical and auto combat) when a player was defeated while still owning a unit spawned by Recall
Spirits or Animate Dead in an earlier combat ... the Summoned effect ... was not linked to its unit,
so the engine could never finish removing the defeated player's enchantments."*

The mechanism, verified against our own live and pristine bytes. **It is a vanilla defect, not one of
ours**: all four functions were byte-identical vanilla until 2026-09-24, when two gained the guard
below.

```
TPlayer.SetGameOverStatus @0x55751848              ; player status 2 = defeated
  |- TPlayerMagicControl.RemoveEnchantments @0x5577CB9C
        while (list.Count != 0)                    <- no index walk, no return-value check
            ExecuteDispelEnchantment(self, Count-1)     @0x5577D43C
              |- ench->vmt[0x68] = TUnitEnchantment.Dispel @0x55765E14
                     unit = TUnitControl.FindUnit(map[+0xFC], ench[+0x18])
                     if unit == NULL: return 0     <- nothing removed, Count never drops
```

`TUnitEnchantmentAbility.Expand @0x55765894` copies the id verbatim (`ench[+0x18] = unit[+0x18]`),
and `TAbstractUnit.Create` initialises `+0x18` to −1 — an id is only ever assigned by
`TUnitControl.RegisterUnit`, whose sole caller is `TAbstractUnit.Activate`. So an enchantment whose
unit is not resolvable spins that loop forever.

**The invariant, stated so it is not lost again:**

> Removal from the **unit side** (`RemoveAbility`, VMT `+0x98`) is **id-independent** and always
> works. Removal from the **player-list side** (`Dispel` -> `FindUnit`) needs a **resolvable id**.
> An orphan forms only when a *persistent* enchantment's unit-side removal never happens.

Combat-scoped enchantments are safe automatically, which is why Slow has never frozen a game:
`PassiveAb.TSlowEnchantmentAbility.CombatDone @0x557B9F24` (VMT `+0xFC`) does
`combatUnit.GetAbilityOwner().RemoveAbility(self[+0x0C])` at the end of every battle, reaching the
unit through the **combat object**, never through `FindUnit`. Embrittled `0xB2` is a second instance
of that same class (`build_embrittle.py`), so it inherits the identical id-driven cleanup. A
*persistent* enchantment gets neither `CombatDone` nor necessarily
`TAbstractUnit.Deactivate @0x5577FC20` — the other paired unregistration, which calls
`TUnitControl.UnRegisterUnit` **and** `TAbstractUnit.UnregisterEnchantments` together.

**If these undead are ever given an upkeep**, register the enchantment **after**
`TCombatUnit.Finalize` has `Place`d the unit, mirroring
`SummonSpells.TSummonSpellTE.Process @0x557E4353` — which calls `Place` first, checks the result
is non-nil, and only then does `SetUpkeep`/`SetSource`, discarding the unit outright if placement
failed. Inioch's fix is the same shape: link the effect when the unit joins the army, repair
affected saves on load, and add a backstop that drops any enchantment it cannot dispel instead of
spinning.

**The backstop is in: `build_defeat_enchant_guard.py`** — 🔨 APPLIED, UNTESTED (2026-09-24),
ported from Inioch's `build_defeat_enchant_hang.py`.
- **`RemoveEnchantments`** (its whole 37-byte body) → `cave_rem` `0x5584D100`. It runs the same
  loop, but when `Count` did not drop it removes that last element through the engine's own
  `UnregisterEnchantment 0x5577D394`. If even that does not shrink the list, it stops, so
  termination is guaranteed.
- **`Dispel`'s not-found test** at `0x55765E2A` (7 B, after the `FindUnit` call) → `cave_dis`
  `0x5584D180`. An orphan with a caster (`[ench+0xC] >= 0`) is unregistered from that caster's
  magic control, so it also vanishes when dispelled from the spell screen and stops costing upkeep.
  A found unit takes the vanilla path.
- **Unlike Inioch's hook**, ours displaces no relocated bytes: his took `Dispel`'s first 8 bytes,
  including the `.reloc`-covered `mov eax,[AoWHSMap]` imm32 at `0x55765E18`.
- Deterministic, no roll. Surgical `--undo`. Our possible trigger is `build_enchant_assert.py`
  (enchantments on never-activated hidden defenders, id −1); that is unproven, so this is defence
  in depth.

In-game checklist:
1. Defeat a player (kill the leader, and separately surrender) in tactical and in auto combat: the
   defeat processes and nothing freezes.
2. Casting and dispelling a unit enchantment works as before.
3. Killing an enchanted unit works as before.

⚠ Related non-termination in the same file, unreached, and now also ended by `cave_dis` (an orphan
that fails to dispel is removed):
`TPlayerMagicControl.OutOfMana @0x5577CA34` loops `while (deficit > 0 && Count != 0)`, picking the
**most expensive** enchantment and subtracting its upkeep. Vanilla picks the cheapest; Ziggurat flips
the selection compare at `0x5577CA8A` (`7D` `jge` → `7E` `jle`). That is a deliberate owner hand-edit,
confirmed 2026-09-24, with no owning script; revert by restoring `7D`. A zero-upkeep entry that also
fails to dispel makes no progress on either term.

### ⚠ Second hazard — the unit-type selector reads a POINTER, not a field

The cave's selector is `mov eax,esi / shr eax,4 / and al,3`, and `esi` at the call site is the
**target combat object's pointer** (set at `0x557FA32A` from `TCombatData.FindID`), not a field of
it — there is no dereference. So Archer-vs-Swordsman is decided by bits 4–5 of a heap
address.

Two readings, both worth resolving with the author:

- **a missing dereference** — the intent was presumably `mov eax,[esi+X]`, keying the raise off
  the corpse's own type or race (a dead archer raises an undead archer);
- **a deliberate ~25 % roll** — in which case it draws from neither of the project's two
  generators.

Either way it is **not reproducible and not replicated**: heap layout differs per process, so two
multiplayer peers can raise different undead from the same corpse. Per `12-re-toolchain.md`, a roll
whose subject is replicated game state must use the SYNCED generator; this uses neither. Not a
single-player correctness bug, so it is recorded rather than patched.

### Balance note

Permanent undead currently cost **nothing** — no gold, no mana upkeep. Inioch's equivalent
charges 2–15 mana/turn by unit type. Whether free permanent raises are intended is an open
design decision, not a defect.

### In-game checklist — outstanding

1. Cast Animate Dead in a tactical battle; confirm the raised undead **survives** the battle and
   appears on the strategic map afterwards.
2. Confirm it costs **no** mana upkeep on the magic panel.
3. Raise several; confirm both Swordsman Undead and Archer Undead occur, and note whether the mix
   looks random or effectively fixed — evidence for the selector reading above.
4. Cast **Recall Spirits**; confirm its spirit still **vanishes** at the end of the battle (it must
   — its `0x82` grants are untouched).
5. ⭐ Get the owning player defeated (leader killed) while holding permanent undead; confirm the
   game **does not freeze** and the undead go independent with the rest of the armies.
6. Cast Dispel Magic on a permanent undead; confirm nothing is stripped and it is **not** instantly
   killed — it carries no `Summoned`, so the dispel-kill branch must not fire.

---

## Spell registration mechanics & the ID budget

Reference material, not a feature — every spell mod (existing or new) depends on it. The
new-spell **creation recipe** (difficulty tiers, the companion-DLL option, ability registration)
belongs to `05-spells-added.md`/`03-abilities-added.md` and is not repeated here.

### How the registry works

Every spell is a **singleton object** in a global registry, `TSpellControl` at `AoWHSSet+0x84`.
Registration happens at **package init, at DLL load** — before any `.pfs` load — via per-unit
functions like `CitySpells.RegisterCitySpells @0x557B25EC`, reached from `AoWEReg.AoWEReg`. Each
registers its turn-event classes (`Engine.TEngine.RegisterEClasses`, the save/network
class-identity registry) then constructs the spell and calls `TSpellControl.RegisterSpell
@0x55779B40`: the spell's **own constructor** sets its ID at `spell+0x10` (not auto-assigned);
the registry is a `TList` indexed by ID that **grows on demand** (no fixed capacity), raising
"Spell already registered (n)" on collision; it also links the spell's graphics
(`TImageSequenceList.LinkToIL(spell+0x2C)`).

`TSpell.Create @0x55779178` sets up the fields already tabulated under "Vanilla mechanics" above
(`+0x10` ID … `+0x30` AI weight), plus three more: `+0x8` name (AnsiString), `+0xC` default byte,
`+0x1C` casting-point cost, `+0x24` description `TStringList`, `+0x28` `TSFXLibrary` node, `+0x2C`
`TImageSequenceList` (icons/animation — the field `RegisterSpell` links via `LinkToIL`, above). A
concrete spell is tiny — `CitySpells.TAnarchy.Create
@0x557B1EF8` in full is: inherited create, `name := Translate(LoadResString(...))`, `ID := 0x48`,
one payload byte. All heavy machinery (targeting UI, TE creation/validation, network sync,
animation, casting economics) lives in shared base classes.

**Everything downstream is registry-driven.** Research candidates
(`ListResearchSpells`/`ValidResearchSpell`), spellbooks (`ListSpells`), casting, saves and MP all
filter the registry by ID + metadata. A registered spell with valid metadata propagates into
research, the spellbook UI and multiplayer automatically — no UI patches needed for a simple
clone (unlike the unit-spellcasting feature, whose difficulty was entirely in gates/UI).

### The vanilla spell-ID map (measured 2026-07-30)

**Ids 1–78 = strategic spells** (11 registration units); **ids 100–130 = the CombatSpells unit**;
**109 is the only hole**. Total 108, reconciled three independent ways: 108 `RegisterSpell` call
sites, 108 ctor-sweep ids, 108 `Spells.pfs` records.

**No serialization-width ceiling**: every serialized spell-id reference is 32-bit — the researched list
(`TPlayerMagicControl+0x30`, tag `0x16`, via `TIntegerList.SaveToStream`), current research
(`+0x34`, tag `0x17`), the research/mana TE wire format (`TChangePlayerMagicTE+0x14`, tag `0x16`),
Tome items (`TItem+0x38`, tag `0x14`), hero cast state (`THero+0x84/0x88/0x8C/0x90`), and the
`.pfs` record key itself (= spell id + 10, directory supports wide u32 keys).

### ⭐ The real constraint — `AoWTC.SpellTypes`, moved to 512 entries (2026-11-03)

`AoWTC.SpellTypes` (AoWTCPCK.dpl, exported; `AoWz.exe` imports it at `0x45EBEC`) holds each
spell's tactical-combat class (0 = not castable in combat); the combat AI (`TCAI.CheckUnit`,
`EvalBattle`, `EvalPath`) and the combat targeting and path UI key off it. Vanilla declares it
byte[0..130] at DATA `0x4672F4`, followed by live data (`AoWTC.BreathHit @0x467378`, `BreathDir
@0x4673A8`), so ids 79–99 and 109 were the whole budget for new spells — all taken on 2026-11-03
(Cracks Call, 99, the last).

**`build_spelltypes_relocate.py` moved it to CODE `0x00460000`, ids 0..511**: the 12 code reads and
the DATA pointer `0x004693F8` repointed (`.reloc` kept), the 9 bound pairs `[0,130]` → `[0,511]` (13
`bound` instructions, each guarding one of those reads), and the export, so the exe's import binds
to the new table by name. The old table stays, unread. Proved live: AoWTCPCK loaded rebased at
`0x00F40000`, all 13 sites and the exe's import pointed at the new table, and the bounds read
`[0,511]`. `AoWzEd.exe` does not import it.
- **New spells take ids 131–511** (131: Insult Jormungandr, 2026-11-07; 132: Inspiration, 2026-11-09; 133: Thousand Threads, 134: Acid Storm, 135: Spontaneous Combustion, 2026-11-16; 136: Martyr's Flame, 2026-11-17; 137: Sand Storm, 2026-11-19; 138: Essence Shift, 139: Magic Missile, 2026-11-21; 140: Sulphur Haze, 2026-11-25; 141: Steam Veil, 2026-12-02). A combat spell sets its class byte (a donor's value); a world-map
  spell leaves it 0. `build_dual_sphere.py`'s `cave_catchup` already covers 131–511.
- **Never hard-code the table address.** Scripts resolve it through `spelltypes.py`, which reads the
  export entry; the eight that write class bytes (`build_battlecast_unitspells.py`,
  `build_cracks_call_tc.py`, `build_deathfire_tc.py`, `build_lethe_tc.py`, `build_mist_tc.py`,
  `build_vafur_flames_tc.py`, `build_wotw_tc.py`, `build_embrittle.py`) do.
- **The book's id ≥ 100 filter is gone.** It hid an id ≥ 100 spell whose byte is 0, in vanilla's
  book loop (`0x42F2F1`–`0x42F31B`) and in four copies: `build_tierresearch_exe.py`'s `cave_group`,
  both `row_asm` icon caves and `cave_nilguard`, and `build_magictab_tiername.py`'s member walk. Each
  now jumps past the test (`jl` → `jmp`). Only the empty slot 109 ever held a 0 there, so nothing
  visible changed. ⚠ The safeguard went with it: a combat spell left at 0 is listed and cannot be
  cast in battle, where it used to vanish from the book.
- ⚠ Inioch's AoWx relocation (`Inioch/AoWx_to_Zig--But_wait_there_s_more/patch scripts/
  patch_spelltypes_relocate_v1.py`) lists 11 reads and misses the vanilla one at `0x004159EC`. His
  first attempt raised the bounds without moving the table and wrote ids 200 and 202 into
  `BreathDir`: never write a byte past 130 without the move.

### `Spells.pfs` record anatomy — why data-side edits reach further than expected

`TSpellControl.ReadWrite @0x55779A6C` streams every non-nil registered spell under **property
tag = spell id + 10**. `TSpell.ReadWrite @0x55779234`'s tag map:

| Tag | Field | Meaning |
|---|---|---|
| `0xA` | `+0x24` | description (spellbook memo text) |
| `0xB` | `+0x28` | SFX library node |
| `0xC` | `+0x2C` | icon/animation (sequence 10 = book icon) |
| `0xD` | `+0x14` | mana cost |
| `0xE` | `+0x1C` | casting-point cost |
| `0xF` | `+0x18` | research cost |
| `0x10` | `+0x20` | sphere (1-byte blob) |
| `0x11` | `+0x21` | research tier (0 = not researchable) |

So **cost, sphere, tier, description, sounds and icons are all data-side** — icons are a
spell-only concern (abilities never have icons; text-only ability rendering is normal AoW1
behaviour). **Not** in the record — must be set by the constructor/init cave: name `+0x8`, id
`+0x10`, category `+0x22` (base-class-determined), AI research weight `+0x30`. Because the
`ReadWrite` is symmetric, saving the development set from the editor writes a record for every
registered spell for free.

## Speculative: three unbuilt spellcasting extensions

**Status: SPECULATIVE — investigation only, nothing patched, no `--apply` run.** Extensions to
the (separately confirmed) unit-hero spellcasting mod in `06-unit-spellcasting.md`; builds on that
feature's cluster layout (`unit+0x7C..+0x93`) and the exe's `cave_bookfilter`, not reproduced here.

Shared primitives: `TUnit` `+0x18` unit id, `+0x24` owner, `+0x3d` current MV (byte), `+0x3e`
current HP (signed byte), `+0x40` `TUnitResource*`. `TUnitResource` (`unit+0x40`): `+0x04`
resource list (`list.vtable[0x84]()` = the **stable** per-species `UnitResourceIndex`, e.g. 226
Fire Elemental — the canonical species key, works identically from DLL or exe), `+0x2f` unit
level, `+0x30` unit type, `+0x44` base transport capacity. Vtable `+0xa0` `GetUnitLevel`, `+0xD0`
`GetMaxHP`, `+0xE4` `SetHitPoints`, `+0x144`/`+0x148` ability level/enabled.

### 1 — Per-unit intrinsic spellbook (cast regardless of research)

**Verdict: feasible but hard, 72%.** One non-trivial engineering problem (inserting into the
exe's spell list) plus a new data table, no fundamental blocker. **Key enabler:**
`THero.CanCastSpell @0x55789710` has **no "is this researched?" check at all** (only
not-already-casting, mana, `CanActivate`) — research gates only the *book*
(`TPlayerMagicControl.ListSpells @0x5577d148`, iterating `magic+0x30`), not casting. So a spell
made to *appear* will simply work, subject only to mana, target validity and the mod's own M2
tier gate (`level ≥ spell+0x21` @`0x5578974D`).

No per-unit spell field exists on `TUnitResource` — needs a new `{UnitResourceIndex → spellID
list}` table, looked up in an extended `cave_bookfilter` (it already has the caster, runs after
`ListSpells`). **The crux:** `AoW.exe` imports `TSpellList.GetCount/GetSpell/Clear/Delete/
Create/SortOnLevel` but **not `Add`**. Cleanest route: manual `TList` append in the cave when
`count < capacity` (Delphi over-allocates, usually true right after `ListSpells`) — accept
"hidden when exactly full" as a low-risk MVP; escalate to calling the DLL's own `TSpellList.Add
@0x5577a03c` via the rebase-delta trick (no import-table surgery) if that edge case matters.

**Risks:** the M2 gate still blocks an intrinsic spell above the caster's level; **the combat
book is not a separate form** — `TSpellBook`'s mode byte (`+0x222`) shares the same five
`ListSpells` sites, so `cave_bookfilter` already covers strategic *and* combat automatically; the
AI lists via `ListSpells` directly and won't see exe-side additions; the unit still needs the
Spellcasting ability itself (this augments a caster, doesn't create one).

### 2 — HP or MV cost for casting

**Verdict: 85% "in addition to" points, 60% "instead of."** Deduction sites: instant cast →
`THero.CastingDone @0x557893e8` (`SetMana(mana-cost); unit+0x80 -= cost`); multi-turn →
`ExecuteStartCasting @0x55789130`. HP (`unit+0x3e`, signed byte) must go through **`SetHitPoints`**
(vtable `+0xE4` — clamps `[0,GetMaxHP]`, recomputes defensive strength; never write it raw; gate
so `HP-cost ≥ 1` or accept 0-HP as "can't afford"). MV (`unit+0x3d`, byte) has no clamping
accessor — a guarded `sub` is fine.

**Recommended:** one cave after `CastingDone`'s existing deduction (mirrored in
`ExecuteStartCasting` for multi-turn, or accept "multi-turn charges points only"); gate to
units-only via `IsClass`, or apply uniformly by design choice. **"Instead of points" is harder**
— points also *gate* affordability (the instant-vs-multi-turn choice, `CanCastSpellInstantly`) at
several sites, multi-site and easy to desync from the display if redirected. Recommend "in
addition" (points stay the throttle).

### 3 — Enchantment cost/upkeep scaled by target attribute

**Verdict: upkeep 85%; cast-cost 55% (combat path needs more RE); SIZE is a dead axis** —
`GetUnitSize @0x5577f184` returns the constant **1** for every unit. Use **LEVEL**
(`vtable+0xa0` = `resource+0x2f`) — the proven template is
`TSummonedAbility.GetDefaultManaUpkeep @0x557bb1b8` = `(level+1)*2`; transport capacity is a
usable but niche second axis.

**Upkeep:** `TUnitEnchantmentAbility.Expand @0x55765894` creates the `TUnitEnchantment`
(`ench+0x18`=unit id, `+0x1c`=ability id); `TEnchantment.Create @0x5577beac` defaults
**`ench+0x10 = 1`** (the upkeep field, via `SetUpkeep @0x5577c10c`, which fires
`PlayerMagicControl.Update`); player-wide total `GetManaUpkeep @0x5577c964` sums `ench+0x10`
across `magic+0x3c` plus global enchantments. **Proposed:** a cave at the tail of `Expand`
computing `upkeep = base × f(level)` and calling `SetUpkeep` — scoped to unit enchantments only
by construction (it's `TUnitEnchantmentAbility`-specific).

**Cast-cost:** `CastingMana(spell)` never sees the target, but `TUnitSpellTE.Process
@0x5577ab24` has it in hand right before `CastingDone` — reachable **for strategic unit-target
spells only**; combat unit-enchants route through the untraced `TCombatSpellCaster` (Needs-more-RE).

**Risks:** confirm no shipped enchantment already overrides the default upkeep of 1 before
multiplying; store the *computed* upkeep on save rather than re-deriving it at load.

| Feature | Verdict | Confidence | Cleanest hook |
|---|---|---|---|
| 1 Per-unit spellbook | Feasible/Hard | 72% | extend exe `cave_bookfilter` @`0x60C0A8` + a species→spell table |
| 2 HP/MV cost | Feasible("+")/Harder("instead") | 85%/60% | cave after `THero.CastingDone @0x557893e8` (+ `ExecuteStartCasting @0x55789130`) |
| 3 Enchant upkeep/cost by attribute | Upkeep feasible; cast-cost harder | 85%/55% | upkeep: tail of `TUnitEnchantmentAbility.Expand @0x55765894` |

---

## Astral Ward (ex Spell Ward) — rescoped to Town Gate and Warp Party only

**✅ CONFIRMED WORKING (2026-09-07)** — rescope tested in-game by the user. **Renamed Spell Ward →
Astral Ward the same day** via `build_resstr_names.py` (NATIVE `Spell Ward`, `ResStr.txt:8764`);
the refusal text and the `.pfs` description were re-tuned to the new name in step, and the
rename itself is untested. The class, enchantment type code and spell id are unchanged; every
address below still applies. Owner: `build_scripts/build_spellward_rescope.py`.
Target: **`AoWEPACK.dpl` only** — `TSpell.CanActivate` is reached solely through the spell VMT
inside the DLL, and the exe's imported `THero.CastSpell` re-runs `CanActivate` at execution, so
the offer gate and the execution gate are the same function. No exe patch, so no
`AoWz.exe` lockstep concern.

### Vanilla mechanism

`TGlobalMagicControl` hangs off `[AoWHSMap + 0x188]`; `+0x10` is a **byte set of the
global-enchantment type codes currently active**, rebuilt by
`TGlobalMagicControl.UpdateActiveEnchantments @0x5577E46C`. `TSpellWardEnchantment.Create
@0x557F374C` declares type 6, so an active ward sets bit `0x40`.

Exactly **three** sites read that bit (byte pattern `F6 4x 10 40` across the module), and all
three were byte-identical to `AoWEPACK_original_backup.dpl` before this patch:

| # | site | function | role |
|---|---|---|---|
| 1 | `0x557792F9` | `AoWE.TSpell.CanActivate @0x557792D0` | master gate |
| 2 | `0x557EF97E` | `TGlobalEnchantmentSpell.CanActivate @0x557EF938` | redundant re-check |
| 3 | `0x557EBAFA` | `TDisjunctionSpellCaster.CanCast @0x557EBA94` | Disjunction gate |

The master gate opened with `cmp byte ptr [eax+0x22], 2` / `jne 0x55779329` — **category 2 is
*any* strategic-map spell** (24 constructors set it), so vanilla's ward blocked summons, storms,
city spells, global enchantments and Disjunction alike.

### The patch — one hook, two immediates

**Site 1** `0x557792E8`, 6 bytes, reloc-free: `80 78 22 02 75 3B` → `E9 13 DD 0C 00 90`.
The two `.reloc` entries in this function (`0x557792EF` = the `AoWHSMap` operand, `0x55779303` =
the refusal-string operand) sit **outside** the displaced window and do not move.

**`cave_spellward @ 0x55847000`, 22 bytes**, PIC (rel32 and register operands only):

```
55847000  83 78 10 22     cmp dword ptr [eax+0x10], 0x22   ; Warp Party
55847004  74 06           je  0x5584700C
55847006  83 78 10 26     cmp dword ptr [eax+0x10], 0x26   ; Town Gate
5584700A  75 05           jne 0x55847011
5584700C  E9 DD 22 F3 FF  jmp 0x557792EE   ; WARDED -> the host's AoWHSMap load, unchanged
55847011  E9 13 23 F3 FF  jmp 0x55779329   ; ALLOW  -> the host's own `mov bl,1`
```

`EAX` is the `TSpell*` self pointer (the displaced `cmp byte ptr [eax+0x22],2` proves it). The
spell id is a **dword** at `[spell+0x10]`, written by each constructor as a code constant —
`TWarpParty.Create @0x557EB0A0` writes `0x22` at `0x557EB0F3`, `TTownGate.Create @0x557B0BAC`
writes `0x26` at `0x557B0BFF`. Both immediates are asserted live by the script, not assumed.
Neither exit needs `EAX` preserved: `0x557792EE` reloads it from the global and `0x55779329` is
`mov bl,1`. The category test is dropped outright — the two ids are unique in the spell table, so
an id match already implies the strategic spell.

**Site 2** `0x557EF981`: `40` → `00`, the mask immediate of `test byte ptr [eax+0x10],0x40`
@`0x557EF97E`. Its `jne 0x557EF9C4` (the deny arm) is then never taken.

**Site 3** `0x557EBAFD`: `40` → `00`, same shape at `0x557EBAFA`; its `je 0x557EBB11` is then
**always** taken, skipping the "is the selected enchantment the ward itself" special case, so
Disjunction works on every global enchantment including the Astral Ward.

Zeroing the mask rather than NOP-ing the branch keeps instruction lengths identical, leaves the
neighbouring `.reloc` entries untouched, and makes `--undo` a one-byte write per site.

**Full-file diff vs the pre-apply snapshot: exactly 8 bytes plus one contiguous 22-byte cave
block** — `0x557792E8` (6), `0x557EBAFD` (1), `0x557EF981` (1), `0x55847000` (22).
`--undo --apply` then `--apply` round-trips SHA-256 exact in both directions.

### Deliberately not done

- **`TSpellTE.Validate`** — the mid-targeting window in which a spell is committed before the
  ward goes up — is **not** gated. User ruling 2026-09-06: leave it open.
- **Mana cost and upkeep are unchanged** (100 / 10 — the live `Spells.pfs` record 75 tags
  `0x0D`/`0x0E`; the `.pfs` overrides the code constant at `[spell+0x30]`). User ruling 2026-09-06.
- **AI**: both spells' VMT `+0x5C` `AIPrefetchCastSpellActions` is the `TSpell` stub
  `0x55779824` (a bare `ret`), so no AI player ever queues Town Gate or Warp Party. Nothing to do.
- **RNG**: no path here draws from either generator; `rng_audit.py --owners` gains no site.
- `Dict/ResStr` row "Cannot dispel when Spell Ward is active" (`ResStr.txt:2175`) is left in
  place — site 3 makes it unreachable, and a dead string costs nothing. The `Dict/Release.mld`
  row keyed on the old English description (`Release.txt:4242`) is orphaned by the `.pfs` edit;
  harmless, do not chase it.

### Text, in three other scripts

| what | where | value |
|---|---|---|
| spell name | `build_resstr_names.py` — NATIVE key `Spell Ward` (`ResStr.txt:8764`) | `[US]` = "Astral Ward" |
| refusal message | `build_resstr_names.py` — `Dict/ResStr.mld` + `.txt` in lockstep, NATIVE key `Spell Ward locks all global enchantments` (`ResStr.txt:8773`); re-tuned row, `old` is a tuple | `[US]` = "Astral Ward blocks Town Gate and Warp Party" |
| spell description | `build_pfs_typos.py` — `Release/Spells.pfs` record **75** (spell id 65 + 10), tag `0x0A`; length-changing write, 128 → 109 chars (tuple `old`: vanilla + the 2026-09-06 text), CRC recomputed | "Wards the paths of the arcane. While any Astral Ward is active, no player can cast Town Gate or Warp Party." |
| manual | `build_ziggurat_manual.py` — `NEWMECH_SPELLWARD` in `r_newmech()` | seven bullets under the heading "Astral Ward". ⚠ The spell **table** still says Spell Ward: names there come from the historical workbook, which is not edited (same as Grip of Winter / Freeze Water) |

Every manual spell card prints its record's tag `0x0A` text (`merge_spell_descs()`, 2026-10-26),
so the rewritten record-75 text shows on the Astral Ward card. The card's vanilla reading is the
same record in `Release - Vanilla/Spells.pfs`.

### Revert

`python build_scripts/build_spellward_rescope.py --undo --apply` — surgical, touches no backup:
restores `80 78 22 02 75 3B` at `0x557792E8`, `0x40` at `0x557EF981` and `0x557EBAFD`, and zeroes
`0x55847000..0x558470FF`. The text edits revert independently via each script's own `--undo`
(⚠ `build_resstr_names.py --undo` reverts **every** row in its table, not just this one).

### Still untested

- [ ] The spell book lists the spell as "Astral Ward" and its description names the Astral Ward.
- [ ] The refusal reads "Astral Ward blocks Town Gate and Warp Party".

## Power Leech (ex Power Leak) — 🔨 APPLIED, UNTESTED (2026-09-07)

**The design.** Power Leak's halving is gone; the caster now steals **25% of the power income of
every Power node owned by another player** — the owner loses exactly what the caster gains. The six
sphere nodes are not leeched (the owner's ruling of 2026-12-11, following the node test below). Only
one may be active map-wide, which was **already vanilla** and needed no code. Cost 100, upkeep 10,
unchanged.

Owner: `build_powerleech.py` (the mechanic, `AoWEPACK.dpl`) and `build_powerleech_ui.py` (the
Magic-window income row, `AoWz.exe`). Text: `build_resstr_names.py` (name),
`build_pfs_typos.py` (description), `build_ziggurat_manual.py` (`NEWMECH_POWERLEECH`).

### What was written

| site | vanilla | patched |
|---|---|---|
| `0x5577CEC5` (4 B) | `E8 37 FB FF FF` → `GetPower @0x5577CA00` | `E8 37 B1 0C 00` → `cave_powerleech @0x55848000` |
| `0x5577CED8` (1 B) | `F6 42 10 08` = `test byte ptr [edx+0x10], 8` | `F6 42 10 00` — ZF always set, the halving branch never runs |
| `0x55848000` | zero | `cave_powerleech`, 379 B in a `0x400` reservation |

The rel32 site is the **opening `call` of `AoWE.TPlayerMagicControl.GetNetPower @0x5577CEC4`**, so
the cave runs with **EAX = the `TPlayerMagicControl`**. A hook placed any later cannot recover it:
`GetPower` returns the sum in EAX and restores `ebx/esi/edi`. Nothing is displaced; the only
`.reloc` entry in `0x5577CEB0..0x5577CEF0` is `0x5577CECB` (the `mov edx,[0x558FA040]` operand),
four bytes past the end of the written window.

`--undo --apply` restores both host writes and zeroes `0x55848000..0x558483FF`; the round trip was
proved SHA-256 identical to the pre-apply file. It touches no backup.

The script asserts zero from the cave's end to `ZONE_END`, `0x55849000` since 2026-12-17. The bound
was `0x5584A000`, which took in `combatunitguard.py`'s cave at `0x55849000` (claimed 2026-09-11):
from then every run, the dry run included, aborted with "reservation 55848400..5584A000 is not
zero" although the patch was live. The bytes `--apply` and `--undo` write are unchanged; the dry
run reports "3 already applied".

### The power pipeline

```
TPlayerMagicControl.NewTurn @0x5577CC2C
  GetManaIncome @0x5577C95C -> jmp GetNetPowerToMana @0x5577CEE4
    GetNetPower @0x5577CEC4                      <-- the halving, and the leech hook
      GetPower @0x5577CA00    sums [pmc+0x40] TPowerSourceList
        TPlayerStructurePowerSource.Power @0x55761B54 -> call [[src+8] vmt +0x1F8]
            TPowerNode.GetPower       @0x557D03C8   Power nodes
            TProductionPlace.GetPower @0x557BE468   cities and the six sphere nodes
        THeroPowerSource.Power @0x557867D0          hero RES x Spellcasting
        TExternalPowerSource.Power @0x5577C2FC
```

`GetNetPower` has exactly two callers (`GetNetPowerToMana`, `GetNetPowerToResearch @0x5577CF80`)
and `GetPower` exactly one, so it is a genuine choke point. `GetNetPowerToResearch` is
`round(GetNetPower × [pmc+0x2C] × 0.01)`, so mana and research both follow the new value in the
caster's own proportion, and the AI budget with them.

⚠ **Power is NOT `GetIncome` (+0x1F4) or `GetBaseIncome` (+0x22C)** — it is the adjacent virtual
`TStructure.GetPower` = VMT **`+0x1F8`**. The shipyard finding transfers as a shape only.

Field map, all read out of live code: `[map+0x140]` TPlayerList, `[map+0x188]` TGlobalMagicControl;
`[gmc+0x10]` active-type byte-set, `[gmc+0x14]` TGlobalEnchantmentList; `[ench+0x18]` type code,
`[ench+0x19]` caster index; `[player+0x54]` pmc, `[player+0xA6]` index, `[player+0xA7]` type;
`[pmc+0x10]` TPlayer, `[pmc+0x2C]` research %, `[pmc+0x40]` TPowerSourceList; `[struct+0x30]` owner
byte (`0xFF` = none). A list's count is the virtual `[listvmt+0x54]`; items come from
`TPowerSourceList.GetItems @0x5577C2A0`, `TGlobalEnchantmentList.GetEnchantments @0x5577E13C` and
`TPlayerList.GetPlayers @0x557544D0`, all `(EAX = list, EDX = i)` — and **only GetPlayers is
bounds-checked**, so the count virtual is mandatory, not defensive.

### The cave

```
cave_powerleech(EAX = pmc) -> EAX                       @0x55848000
    base = GetPower(pmc)
    anchor: call $+5 ; pop ecx ; sub ecx, 0x77C50   -> EDI = runtime(TPowerNode.GetPower)
    map = [EDI + 0x129C78] ; gmc = [map+0x188]
    if (gmc[0x10] & 8) == 0                     -> return base
    caster = first e in [gmc+0x14] with [e+0x18]==3, take [e+0x19]; none -> return base
    if [[pmc+0x10]+0xA6] == caster              -> return base + SUM over every OTHER player of
                                                            nodepower(player) >> 2
    else                                        -> return base - nodepower(pmc) >> 2

nodepower(EAX = pmc, EDI = anchor) -> EAX               @0x5584810F
    for each source in [pmc+0x40]:
        if [srcvmt+0x50] != (EDI - 0x6E874)   continue    not a TPlayerStructurePowerSource
        s = [src+8] ; if [[s]+0x1F8] != EDI   continue    not a Power node
        sum += call EDI   (EAX = s)                       the node's own GetPower
```

**The node test matches Power nodes only.** `[[s]+0x1F8] == TPowerNode.GetPower` holds for
`TPowerNode` alone, a `TPlayerStructure` child; it is the only VMT in the live file whose `+0x1F8`
holds `0x557D03C8` (read 2026-12-13). The six sphere nodes are `TProductionPlace` children whose
`+0x1F8` is `TProductionPlace.GetPower @0x557BE468`, the slot cities use, so they are not leeched;
nor are cities or `TRandomNode`. `build_essence_shift.py` measured the split in game on 2026-11-21.

| node | VMT | ClassID | sphere | parent, `+0x1F8` |
|---|---|---|---|---|
| Power | `0x557CFFE4` | `0x2019A` | — | `TPlayerStructure`, `TPowerNode.GetPower` |
| Life / Death / Earth | `0x557C046C` / `0x557BFFA4` / `0x557BFAE0` | `0x20371` / `0x204AE` / `0x204CE` | 1 / 2 / 3 | `TProductionPlace`, `TProductionPlace.GetPower` |
| Air / Fire / Water | `0x557C0DF4` / `0x557BF624` / `0x557C092C` | `0x2094E` / `0x203DE` / `0x204B3` | 4 / 5 / 6 | `TProductionPlace`, `TProductionPlace.GetPower` |

The `+0x50` source-class test comes **first and is not optional**: a `TPowerSourceList` also holds
`THeroPowerSource` and `TExternalPowerSource`, whose `[src+8]` is not a `TStructure` at all.

Calling the node's own `GetPower` virtual (rather than assuming 12) is what makes a razed node, or
one carrying a building, yield nothing to leech — exactly as it yields nothing to its owner.

⚠ **Not a percentage of `GetPower`.** That sum also carries city production (`TProductionPlace`
registers a power source too) and hero mana generation, neither of which this design touches.

**No cache, deliberately.** Ownership changes mid-turn and `GetNetPower` runs on UI repaint, so a
day-keyed cache would be wrong. Worst case ~600 iterations, for one player.

Register safety is not an assumption: vanilla's own `GetPower` already runs the identical
`GetItems` → `[+0x50]` → `[+0x1F8]` chain with `esi`, `edi` and `ebx` live across it.

### PIC — anchor on a FUNCTION, so no `0x55xxxxxx` operand survives

`assemble_pic()` is lifted verbatim from `build_spellcast_herotier.py:132`, but the `sub` immediate
is chosen so **EDI ends up holding the runtime address of `TPowerNode.GetPower` itself**, not the
bare rebase delta. Two consequences: the node test is `cmp dword ptr [edx+0x1F8], edi` with no
immediate at all, and the other two absolutes become small signed offsets from EDI. The assembled
cave therefore contains **no `0x55xxxxxx` operand of any kind** and needs no `.reloc` entry.

All three resolved addresses are re-derived from the assembled bytes at build time and asserted:

```
anchor: pop ecx @55848018  -  sub ecx, 0x77C50  ->  EDI = 557D03C8   TPowerNode.GetPower
edi + 0x129C78 -> 558FA040   AoWE.AoWHSMap
edi - 0x06E874 -> 55761B54   TPlayerStructurePowerSource.Power
```

Guards G1..G6 in the script tie the assembled bytes back to the constants: G1 the anchor, G2 the
EDI-relative targets (**and that there are no others**), G3 no absolute operand, G4 the keystone
`push imm8` `-1` trap, G5 the sanctioned call targets, G6 both frames balance 2/2/2.

### ⚠ Node power is 12 on this install and NOTHING owns that edit

```
557D03E4  live  B8 0C 00 00 00   mov eax, 0xC   (12)
          van   B8 0A 00 00 00   mov eax, 0xA   (10)
```

`grep -rl "557D03"` over `build_scripts/` returns nothing — an undocumented pre-convention hand
edit. **`build_powerleech.py` aborts if that byte is not `0x0C`.** 25% of 12 is exactly 3, so
per-node and per-player rounding coincide today; they diverge the moment node power stops being a
multiple of 4, and the script must be re-read before that happens.

(Adjacent and owned: `TProductionPlace.GetPower @0x557BE4CC` is `picks*6 + 6` with the zero-pick
`je` nop-ed, so every city yields at least 6 — `build_shipyard_income.py:611`.)

### Requirement C — one at a time — is ALREADY VANILLA

`AoWE.TGlobalEnchantment.CanActivate @0x5577DAE8` reads `[ench+0x18]`, and for a type code in
`1..7` does `bt dword ptr [gmc+0x10], eax` and refuses if set. `[gmc+0x10]` is rebuilt from the
whole enchantment list by `UpdateActiveEnchantments @0x5577E46C` with **no per-player filter**, so
one Power Leech anywhere blocks every player including its caster. `TPowerLeakEnchantment` VMT
`+0x64` is `0x5577DAE8` — inherited, not overridden — and `+0x6C` is `TGlobalEnchantment.CanCast`
(`call [self+0x64]`), reached from `TGlobalEnchantmentSpell.CanActivate @0x557EF938`.

⚠ Type codes >= 8 are never recorded and never refused: `UpdateActiveEnchantments` writes only the
low byte of `[gmc+0x10]` while `CanActivate` guards the `bt` with `cmp al,7; ja`. Power Leech's 3 is
inside the working range — leave it.

Cast-time is sufficient: `TGlobalMagicControl.ReadWrite @0x5577E1D4` reloads the list and rebuilds
the set, so a load cannot smuggle in a second.

**The refusal string needed no work.** `%s is already active` (`ResStr.txt:465`) is formatted with
`[ench+0x1C]`, which `TPowerLeakEnchantment.Create @0x557F0FD8` loads from `AoWE.PowerLeakRStr` —
the **same ResStr row as the spell name** (`ResStr.txt:7495`). The one rename fixes all three
surfaces.

### Caster elimination ends the leech by itself — verified, not assumed

`TPlayer.SetGameOverStatus @0x55751848`, when `[player+0x44] == 2`, calls
`TGlobalMagicControl.RemovePlayerEnchantments @0x5577E37C` at `0x55751B03` with
`DL = [player+0xA6]`. That walks `[gmc+0x14]` backwards and, for every enchantment whose
`[e+0x19]` matches, calls `[evmt+0x80]`. A defeated caster's Power Leech is removed like any other
enchantment of his.

Cast and dispel already take effect immediately: `TPowerLeakEnchantment.Activate @0x557F1080` and
`Deactivate @0x557F10C8` loop every player calling `TPlayerMagicControl.Update`. ⚠ **Do not touch
them** — that loop is what makes the change visible the moment the spell lands.

`TPlayer` holds **no back-pointer to the map**: `TPlayer.Create @0x55750EA8` wires back-pointers
the other way (`pmc[+0x10] = player`, AI control `[+8] = player`, budget manager `[+8] = player`).
The map global is the only route to the player list, which is why the anchor exists at all.

### Neutral player 0 — what this build does

Player index 0 is a **real `TPlayer`**: `TPlayerList.SetNumberOfPlayers @0x557546B0` creates it like
any other (giving it `[+0xA7] = 4`), `TPlayer.Create` gives every player a `TPlayerMagicControl`
unconditionally, and `TPowerNode.SetPlayer @0x557D0584` registers a power source for any owner byte
`!= 0xFF`. The engine's own `GetNumberOfPlayers` returns `count-1` and `RaceToPlayer` starts at 1,
i.e. it treats index 0 as not-a-player.

**This cave walks the whole player list, index 0 included** — a node owned by the neutral player is
leeched like any other, and neutral's own net power drops by the same amount. The alternative would
have to skip index 0 in *both* branches or power would vanish, and uniformity is the simpler rule.
Truly ownerless nodes (`[struct+0x30] == 0xFF`) are in nobody's power-source list and give nothing,
which is the user's strict-transfer ruling. Whether any shipped or generated map actually assigns a
node to owner 0 is an in-game observable, in the checklist below.

### RNG and determinism

Nothing here draws. The result is a pure function of replicated state — the enchantment list,
`[ench+0x19]`, the player list, `[struct+0x30]` — with no draw and no cache, so it is identical on
every peer. `rng_audit.py --owners` gained **zero** sites (24 before, 24 after, none at
`0x5584xxxx`).

### AI

`AIPrefetchCastSpellActions @0x557EFBA8` and `AICanCastSpell @0x557EFB00` are real implementations,
not the `TSpell` `ret` stub, so the AI does cast this. Its budget reads `GetManaIncome`, so it
follows the new value automatically. `GetAIUpkeepPriority @0x557F1078` returns 750; left alone.

### The income row — 🔨 APPLIED, UNTESTED (2026-09-09)

Owner: `build_powerleech_ui.py`, on **`AoWz.exe`**. `AoWEPACK.dpl` is not
touched by it, and it knows nothing about magic nodes.

The Magic window's tab 4 gains **one row at the end** of the power breakdown:

| viewing player | label | value |
|---|---|---|
| the caster | `Power Leech (gained)` | `+N` |
| any player losing power | `Power Leech (lost)` | `-N` |
| neither | *(no row)* | |

A player is either the caster or a victim, never both — `cave_powerleech` skips the caster's own
nodes — so one row with a side-dependent label and sign covers every case. `Power Base`
(`[form+0xE8]`) still shows the **raw** un-leeched total; that is vanilla behaviour, deliberately
left alone, and this row is what makes the leech visible.

**The number needs no knowledge of the mechanic and no new import:**

```
delta = TPlayerMagicControl.GetNetPower(pmc) - TPlayerMagicControl.GetPower(pmc)
```

With the halving byte dead, `GetNetPower` *is* `cave_powerleech`, so the difference is the leech
exactly. AoW.exe already imports both (IAT `0x0045DD4C` / `0x0045DD50`, thunks `0x0040262C` /
`0x00402624`, 1 ref each). ⚠ **Forward hazard:** the row is driven purely by that difference, so
restoring the vanilla halving (`build_powerleech.py --undo`) would give a non-caster a
"Power Leech (lost)" row for the *halving* — though only in a game where the halving option bit
is set, since the restored `test byte ptr [gmc+0x10], 8` gates it. Undo the two together.

| site | vanilla | patched |
|---|---|---|
| `0x0042CFD9` (7 B) | `8B C3 E8 44 56 FD FF` = `mov eax,ebx ; call 0x00402624` | `E8 CA 01 20 00 90 90` = `call cave_powerleech_ui` |
| `0x0062D100` | zero | `cave_powerleech_ui` — 0xA8 B of data, then 107 B of code at `0x0062D1A8`, in a `0x200` reservation |

`0x0042CFD9` sits immediately after the value-column loop terminator at `0x0042CFD7`, so both
lists are fully populated when the cave runs. It **is** a branch target — `0x0042CF4F
jl 0x0042CFD9` skips the loop for a player with no power sources — but it is the *first* byte of
the displaced run, so the jump still lands on the `E8`; the script sweeps every rel8/rel32 branch
in CODE and aborts on any landing strictly inside `0x0042CFDA..0x0042CFDF`. Entered by `call`,
not `jmp`, so EBP is still the host's frame: `[ebp-4]` = the `TMagicWin`, `[ebp-0xC]` = the same
managed AnsiString temp the fill loop reuses (zeroed at `0x0042CDEB`, released by
`@LStrArrayClr` at `0x0042D27B`). `mov eax,ebx / call GetPower` is not re-emitted — the cave
calls `GetPower` itself for the delta and returns that same raw value in EAX, which is what
`0x0042CFE0` consumes for `Power Base`. Zero `.reloc` entries in the written window (nearest is
`0x0042D00C`, the operand of `push 0x42D298`).

The cave lives in **`.hcol`** (`0x00612000`, VirtualSize `0x1C000`, chars `0xE0000060` =
CODE|EXEC|READ|WRITE), at the next clear `0x100`-aligned slot above the highest existing occupant
(`build_savedate_format.py` ends `0x0062D07A`); `0x0062D0A0..0x0062DFFF` is verified all-zero.
**No new PE section** — AoWz.exe has exactly one free section-header slot left (`0x3D8..0x400`
inside `SizeOfHeaders 0x400`) and a display row is not what to spend it on. `.syd` is unusable
because `build_shipyard_income_display.py` rewrites that whole page on `--apply` and reports any
foreign byte as drift.

### The label text — a literal AnsiString, not a resourcestring

Every existing row's name comes from the power source's `Name` virtual (`[srcvmt+0x4C]`); the
surrounding labels are resourcestrings via `TranslateRStr`. Minting a new resourcestring means
growing `.rsrc`. Instead the cave carries two **compiler-shaped literal AnsiStrings**, the
representation read out of this very function rather than assumed: `0x0042D00B` is
`push 0x42D298`, and `0x0042D290` holds `FF FF FF FF | 01 00 00 00 | 2D 00` — refCnt −1,
length 1, then `"-"`. StrRec skew is **8** (`[-8]` refCnt, `[-4]` length, `[0]` chars) and the
pointer passed around is the address of the chars. **refCnt −1 is what makes it safe**: Delphi's
`_LStrAsg` copies a negative-refcount string instead of incrementing it, so nothing ever tries to
free or realloc a string that lives in a PE section. (`build_skylevel_ui.py` uses the same record
shape for its "Firmament" caption.)

### ⚠⚠ The AddObject object cannot be nil — that is a crash, not a nicety

The ABI is copied verbatim from `0x0042CF7D..0x0042CFD0`: the **name** column is
`TStrings.AddObject` at `[stringsvmt+0x38]` (EAX = `[[form+0x110]+0x114]`, EDX = the AnsiString,
ECX = the associated `TObject`); the **value** column is `TStrings.Add` at `[stringsvmt+0x34]`
(EAX = `[[form+0x108]+0x114]`, EDX = the string), fed by `IntToStr` (EAX = value, EDX = @result,
thunk `0x004013AC`).

`TMagicWin.PowerSourceListDoubleClick @0x0042D944` and `TMagicWin.PowerValueListMouseDown
@0x0042D988` (right button; it reads the **name** list's ItemIndex) both do

```
call [[strings]+0x18]   TStrings.GetObject(ItemIndex)
mov  edx, [eax]         <-- unconditional, NOT nil-checked
call [edx+0x5C]         TPlayerStructurePowerSource.Select      (double-click)
call [edx+0x58]         TPowerSource.CenterToLocation           (right-click)
```

Both are index-bounds-checked and **neither is nil-checked**, so a row added with a nil object
faults the moment the player selects it and double- or right-clicks. So the row is added with a
4-byte **fake object** pointing at a 24-slot **fake VMT** (`+0x00..+0x5C`, the full VMT of
`TPlayerStructurePowerSource` read from `0x55714250`, whose class-name string begins at `+0x60`)
whose every slot is `xor eax,eax ; ret`. Both reachable slots are argument-free procedures
(verified: `Select @0x55761B94`, `CenterToLocation @0x5577C248`, both plain `ret`), so a bare
`ret` is the correct stack discipline. Clicking the Power Leech row does nothing — right, since
it is not a map object. Negative VMT slots are left zero: nothing constructs, destroys or
class-queries these objects, and `TStrings.Clear` does not free them, which is why the live power
sources can be listed at all.

The **value** column needs none of this: every one of its rows already has a nil object (the host
uses plain `Add`), and `TAOWListBox`'s drawing never reads `Objects[]`.

### Why not the realm window

`TRealmWin`'s income panel is **gold, not power** — its rows are `ExternalIncomeRStr`,
`CitiesRStr`, `FarmsRStr`, `MinesRStr`, `BuildersGuildsRStr` (label IAT slots `0x45E108`,
`0x45E11C`, `0x45E114`, `0x45E118`, `0x45E0BC`) plus `.syd`'s Shipyards, and **no power figure
appears in `IncomePnl` at all** — and it is full at six label rows. `TAOWMemo.SetSize`
(aowInt.dpl `0x598189C0`) gives `IncomeMem` `(76−6)/12 = 5`, drawn as `[+0x124]+1` = 6 rows;
`IncomeSB` cannot rescue it because `TRealmWin.IncomeSBChange @0x0044B5C0` scrolls
`[self+0x184]` = **`IncomeValue`**, so the label column has no scroll path at all. Levers, if a
gold row is ever wanted there: `ItemHeight 12 → 10` on both memos (8 rows, tighter than
`UpkeepMem`), or grow `IncomePnl`, which is `ahBoth` inside `T1Pnl` and so needs the Realm window
itself to grow.

⚠ `TMagicWin` tab 4 has no such ceiling: arbitrary length, one row per power source, and only
`PowerValueList` declares `VScrollBar` in the DFM — the two lists are kept in step by
`TMagicWin.PowerSBChange @0x0042D9E4`, which calls `TAOWListBox.SetListOff` on **both**
`[self+0x110]` and `[self+0x108]`. Do not assume a shared DFM scrollbar; without that handler
this panel would desynchronise exactly as the Realm window does.

⚠ `build_shipyard_income_display.py` currently reports `mixed — .syd present but nsec=12` for
both exes and refuses to write. Its `EXP_NSEC` guard predates `.pyar`. The feature itself is
installed; only the script's self-check is stale.

### Undo — the income row

`build_powerleech_ui.py --undo --apply` is surgical and touches no backup: `0x0042CFD9` goes back
to `8B C3 E8 44 56 FD FF` and `0x0062D100..0x0062D2FF` is zeroed, in **both** exes. Round-tripped
2026-09-09 to files byte-identical to the pre-apply snapshots, and the re-apply reproduced the
same SHA-256 in both exes.

### Text and manual, as applied

| what | script | detail |
|---|---|---|
| name | `build_resstr_names.py` | NATIVE `Power Leak` (`ResStr.txt:7495`) → `[US]` `Power Leech`. One row covers the spell name, the enchantment name and the "already active" refusal |
| description | `build_pfs_typos.py` | `Spells.pfs` record **58** tag `0x0A`, 108 → 195 chars (2026-09-07), then 135 (2026-12-13): "every magic node" became "every Power node", and the text now fits the spellbook's ~146-character clip, which the 195-character text overran. ⚠ **Hard ceiling 205 characters**: this record's body directory is MIXED (tags 10/11/12 are u8 entries, 13..17 are u32) and tag 12 sits at offset 158, so `158 + (new − 112) ≤ 255`. Longer text aborts loudly with "exceeds the u8 directory ceiling" |
| manual | `build_ziggurat_manual.py` | `NEWMECH_POWERLEECH`, **10** bullets, beside `NEWMECH_SPELLWARD` in `r_newmech()`; the `NEWMECH_SPELLWARD` bullet that read "Power Leak and the rest" now reads Power Leech, and the tenth bullet (2026-09-09) names the two Magic-window row labels. Rebuild produced no new warnings |

Live `Spells.pfs` record 58: mana 100, upkeep 10, research 110, sphere 0, tier 4 — none changed.

### ⚠ Still untested — the user's in-game checklist

- [ ] Cast Power Leech. The spell book and the Magic window's global-enchantment list both name it
      **Power Leech**, and its description names 25%, "held by a rival" and the one-at-a-time rule.
- [ ] With a rival holding **N** Power nodes, the caster's power income rises by **3 × N** and the
      rival's falls by **3 × N**. Both numbers move on the turn the spell lands, not the next one.
- [ ] The caster's **own** nodes are not leeched — capture one of the rival's and the total moves
      by +9 net (3 stops being leeched, 12 joins the caster's own base), not by +12.
- [ ] A **razed** node, and one with a **building** on it, contribute nothing.
- [ ] Cities and heroes are untouched: a player with cities and no nodes loses nothing.
- [ ] Dispel it — both players' income returns to normal that same turn.
- [ ] **Defeat the caster** — the leech ends and the victims' income returns.
- [ ] A second player tries to cast it: refused with **"Power Leech is already active"**.
- [ ] ⭐ **Neutral-owned nodes** — find a map where a node belongs to the Independents (not merely
      unclaimed) and confirm whether it is leeched. This build says yes; nothing breaks either way,
      but the answer belongs in this section.
- [ ] Sanity: no "Invalid AoWHSMap.Random use" popup, and the Magic window's Power Base still shows
      the un-leeched raw total (vanilla behaviour, not a defect).

**The income row (`build_powerleech_ui.py`) — separate, and needs a fresh `AoWz.exe` launch:**

- [ ] ⭐ **Launch the game at all.** The cave runs on a UI repaint, not at package init, but it is
      the first thing to prove.
- [ ] Open the Magic window, tab 4 (the power breakdown), with **no** Power Leech active: the list
      ends with the last real power source and there is **no** Power Leech row.
- [ ] As the **caster**, with a rival holding N nodes: the last row reads **`Power Leech (gained)`**
      with **+3 × N**, and it lines up with its number in the right-hand column.
- [ ] As a **victim**: **`Power Leech (lost)`** with **−3 × N**, N being that player's own nodes.
- [ ] ⭐⭐ **Click the new row, then double-click it, then right-click it.** It should do nothing at
      all — no map jump, no crash. (Every other row selects and centres on its source; the new one
      carries a stub object precisely so this is inert. A nil object here would fault.)
- [ ] Scroll the list with enough power sources to overflow it — the label and value columns stay
      in step and the new row scrolls with them.
- [ ] `Power Base`, `Net Mana` and `Research` above the list still read as before.

---

## Terror — ATK 16 → 12 — 🔨 APPLIED, UNTESTED (2026-09-09)

`build_terror_atk12.py` on `AoWEPACK.dpl`. Pure immediate rewrite: five instruction immediates
change value in place, same widths. No cave, no hook, no keystone, nothing displaced, no `.reloc`
entry over any of the five (scanned). ⚠ The `backups\AoWEPACK.dpl.pre-terroratk12` snapshot was
minted into `<root>/backups/` and went with that directory on 2026-09-10 — **it no longer exists**.
Revert is the surgical `--undo`, which restores **16**, not vanilla 6.

**The number.** User decision: Terror's ATK is **12** in the current doubled scale.

| | value |
|---|---|
| vanilla (`AoWEPACK_original_backup.dpl`) | 6 |
| live before this patch | 16 |
| live now | **12** |

⚠ The `6 → 8` step was an **undocumented pre-convention Ziggurat change** already present in the
install; the hit-chance audit sampled the *installed* DLL, recorded 8, and the doubling pass took
8 → 16. So `_old/FivePct_Doubled_Sources_Inventory.md`'s "8 → 16" was doubling a Ziggurat value, not
a vanilla one — vanilla's 6 would have doubled to 12, which is what is now installed. Those `_old/`
files and `fivepct_manifest.json` are historical records of what the conversion did, are accurate as
such, and are deliberately **not** edited. Generalised as a standing trap in `01-combat-maths.md` §3
("the conversion's 'before' column is the installed DLL, not vanilla").

### The five sites — all must move together

⚠ **Terror's power is encoded FIVE times, not two or three.** Copies 4 and 5 were missed by the
original hit-chance audit and only caught by the 5% conversion sweep
(`_old/HitChance_Increment_Audit.md:222` records the correction). **A partial edit is silent** — the
spell would use different powers in tactical vs auto-resolve vs the AI's damage estimate, and
nothing would report it. The script's state machine is therefore all-or-nothing: any disagreement
between the five reads `MIXED` and aborts.

| # | immVA | file off | w | instruction | function |
|---|---|---|---|---|---|
| 1 | `0x557F9A81` | `0x0F8E81` | 1 | `mov byte ptr [eax], 0x0C` | `TTerror.Create` — spell ATK `[self+0x34]` |
| 2 | `0x557F9887` | `0x0F8C87` | 4 | `mov eax, 0x0C` | `TFastCombatTerrorCA.Generate` (auto-resolve) |
| 3 | `0x557F9A0B` | `0x0F8E0B` | 4 | `mov eax, 0x0C` | `TTacticalCombatTerrorCA.Generate` (tactical) |
| 4 | `0x557F9CA6` | `0x0F90A6` | 4 | `mov eax, 0x0C` | `TTerror.fcGetDamageValueEx` (AI value — **dead code**) |
| 5 | `0x557F9D8F` | `0x0F918F` | 4 | `mov eax, 0x0C` | `TTerror.tcGetDamageValueEx` (AI value, tactical) |

Sites 2–5 are the identical idiom — the power, minus the defender's stat, into the to-hit roll:

```
movsx eax, al          ; defender stat
push  eax
mov   eax, POWER       ; <-- the rewritten immediate
pop   edx
sub   eax, edx
call  HitRole            (sites 2,3 -- 0x55725D98)
call  HitRoleProbability (sites 4,5 -- 0x55725DCC)
```

Site 4 is dead for Terror (VMT `+0x98` is overridden but never called — `fcPrefetchCombatCommands`
accumulates the value inline; see `10-ai-and-structures.md`). Rewritten anyway so the five never
disagree: a session that revives that path must not find a stale 16.

⚠ **Do not touch `0x557F9A85`** (`mov byte ptr [eax+1], 0`, TTerror damage `[self+0x35]`) — 0 in
both live and pristine, not an ATK site.

Verify-before-write asserts each site's **opcode prefix** (`c6 00` / `b8`), not just the immediate,
so a wrong address aborts rather than mangling a neighbouring instruction. Re-tuning is a one-line
edit (`TARGET_ATK`, plus the superseded value appended to `ACCEPT`) — never revert-and-reapply.

### Cross-feature couplings — checked, none

Both are **forward hazards to respect, not problems found**: they share the function bodies, not the
bytes.

- `build_terror_oncepercombat.py` (applied) owns hooks `0x5572708C`(5) / `0x557F991E`(8) /
  `0x557F9B20`(7) / `0x557F9BE8`(5), VMT slot `0x557F625C`(4), caves `0x5582A000`–`0x5582A200`. Its
  `C_WRAPTC` **calls** `tcGetDamageValueEx @0x557F9D44` unchanged, and site 5 sits inside that
  function — but its verifier checks hook runs, slot value and cave bytes only, none of which
  include `0x557F9D8F`. Confirmed still `APPLIED` after this patch.
- `build_leadership_fearless.py` (applied) retargets four `call rel32` + nop runs at `0x557F9844`,
  `0x557F99C8`, `0x557F9B6B`, `0x557F9D55` (8 B each). No overlap. Confirmed still `APPLIED`.

Neighbouring immediates deliberately left alone — **not** sixth copies of Terror's power:
`TSacredWrath.Create @0x557F9717` (live 12) and `TWindsOfFury.Create @0x557F9E5F` (live 16, pristine
8 — a real doubling).

No cave and no draw, so the SYNCED/RAW rule does not apply; `rng_audit.py --owners` is unchanged at
24 modded sites. `.pfs` untouched — Terror's power is code-side only. Multiplayer: a constant baked
identically into every peer's DLL.

### Needs the user's in-game test

- [ ] Cast Terror in **tactical** combat against a stack whose units have known Resistance; the
      panic rate should drop noticeably versus before (power 12 against the same defender stat).
- [ ] **Auto-resolve** a battle where the AI casts Terror — same weakening, and no crash.
- [ ] Confirm the **once-per-combat** cap still holds (AI casts Terror at most once per battle, per
      side) — sites 4/5 sit inside that feature's functions, so this is the coupling to eyeball.
- [ ] Confirm **Leadership IV / Fearless** still blocks Terror.
- [ ] Terror's info card, if it quotes a number, still reads sensibly.

---

## Vortex — each cast rolls fresh damage — 🔨 APPLIED, UNTESTED (2026-09-24)

`build_vortex_reseed.py`, ported from Inioch's `patch_vortex_v1.py` site D. His sites A–C, the
rebalance, came in on 2026-09-25 as `build_vortex_rebalance.py` (next section).
- **The vanilla bug:** `TVortexTE.ShowAnimation 0x557A1178`, run every animation frame, sets
  `System.RandSeed := map[+0x22C]` (`0x557A11EA`), a per-game constant. The damage pass
  (`TVortexTE.Process` phase `0x50`) then draws raw in `ExecuteDamageRole 0x557A164B` without
  re-seeding. So every cast replayed the same rolls, and the first unit hit — the transporter, i.e.
  every ship — always took the same damage.
- **The fix:** hook `0x557A150C` (`mov ebx,[esi+0x2C] / test ebx,ebx`, 5 B) → cave `0x5584D240`
  (74 B, PIC). It does `System.RandSeed := TAoWHSMap.Random(map, $FFFFFF)`, then replays the two
  instructions and resumes at `0x557A1511`.
- **The guard** is `Random`'s own: raw-mode flag `[map+0x3C]&8` → draw; otherwise `GetSynchronised
  0x55775608` must allow it, or the re-seed is skipped.
- **RNG:** P1 synced draw re-anchoring P2 raw — the engine's own bridge (`IncommingStorm` et al.). One
  extra synced draw per cast on every peer. `rng_audit.py --owners` rates the site `ok`.
- `System.RandSeed` is reached through AoWEPACK's import slot `0x558FB720`. Surgical `--undo`.

In-game checklist:
1. Cast Vortex at the same ship several times: the damage varies between casts.
2. In multiplayer, no desync after a Vortex.

---

## Inioch's share8 spell changes — 🔨 APPLIED, UNTESTED (2026-09-25)

Owner's ruling: adopt his spell changes (catalogue §2.4) except Ice Storm, where ours stays but
now takes effect 25% of the time (`build_icestorm_gate25.py`, `09-terrain-movement.md`). All
AoWEPACK caves use `build_scripts/aowepack_patch.py`, and every one round-tripped `--undo` byte-exact.
The spellbook texts are in `build_pfs_typos.py` (records 23, 24, 28, 80, 81, 134), and the
manual's `SPELL_BEHAVIOUR` has one line each.

- **Holy Woods → Vertigo, Evil Woods → Cursed** (`build_ground_debuffs.py`; his
  `patch_storm_debuff_sources_v1.py` sites B/C).
  - The 6-byte SetHitPoints call in each ground's `TriggerArmyDamage` (`0x557C7F9E` /
    `0x557C910B`) goes to `cave_holy 0x5584D400` / `cave_unholy 0x5584D440` (36 B each).
  - The caves replay SetHitPoints, then, if the unit lives, call `ExecuteDamageEffects(unit, 0x40 /
    0x20)`. That is vanilla's Poison Plant idiom (`0x557C41BB`).
  - `build_stormeffectroll.py` rolls the effect against Resistance, so it never lands
    automatically. The draws are raw after each trigger's entry re-anchor.
- **Ooze puts out fires and Burning** (`build_ooze_extinguish.py`, AoWTCPCK; his
  `patch_ooze_extinguish_v1.py`).
  - Hook `0x40C93E` (`cmp byte [eax+0x14],0 / je`, 10 B, relocation-free; EAX = the target hex's
    field) → `cave_ooze 0x43A400` (134 B, PIC).
  - It frees every `TCombatFire` (ClassID `0x22054A`) on the hex; a burning wooden wall is one of
    those. It then calls `RemoveAbility(0x7F)` on a Burning unit there, reached via TCPCK's
    `TCombatUnit.SetUnit` import slot + a fixed distance.
  - His hook `0x40C922` sat on a type-3 `.reloc` he had to neutralise; ours is ten bytes later.
  - It runs in the tactical TE on every client; auto-resolve gives Ooze no strikes.
- **Level Terrain leaves rocks** (`build_levelterrain_rocks.py`; his
  `patch_level_terrain_rocks_v1.py`, cave bodies unchanged).
  - Hook `0x5579F109` (5 B) → `cave_lvl 0x5584D480` (170 B), which replays ClearTerrain and the
    earth→dirt branch.
  - For an ex-mountain, hill or earth wall it calls `cave_rocks 0x5584D530` (267 B). That is a
    `PlaceTerrain` clone picking a single-hex, no-overlay terrain object with decoration byte 1
    (rocks), or 0 on dirt. P1 synced pick.
  - ⚠ Shelved `build_raiseterrain_mtn.py` would hook `0x5579F14D`, inside the replayed span.
- **Town Quake retune** (`build_townquake_retune.py`; his `patch_town_quake_v1.py`, our scale).
  - Walls fall: wood 80%, stone 50%, +10% underground. The same single synced `Random(10)` is
    used, via `cave_walls 0x5584D700` (95 B) from `0x557B1E79`.
  - Underground garrisons with a wooden wall or none are hit at ATK 18 instead of 14, via
    `cave_atk 0x5584D760` (30 B) from `0x557B1CE7`, which reads BSS `G_ATK 0x558FAD00`.
  - "Underground" is every level except 0 and 3 (Caverns, Depths, the Abyss; re-tuned 2026-09-27 — it was `1 or 2`, which missed the Abyss). His `level != 0` would have counted the Firmament.
  - The level is `[[city+4]+0x12]`, a byte of the city's map hex (vanilla `TCity.UpdateImages`
    `0x557AC51F`; HSEPack `GetLhx 0x556095C1`). Until 2026-10-21 the cave read `[city+0x12]`, which
    is not the level, so the underground rules hung on an unrelated byte. Inioch's share9 found the
    same read in his own script; his mines read 0 on every level.
- **Vortex rebalance** (`build_vortex_rebalance.py`; his sites A–C ×2).
  - ATK 16 → 20 (`0x557A1645`, 1 byte).
  - Ratings: Sailing 14, Swimming 10, any other non-flier 4 (was 20 / 14 / 0), via
    `cave_rating 0x5584D780` (62 B) over the 54-byte classifier.
  - A unit that took damage loses `RandInt` 0–8 / 0–12 / 0–6 movement points, clamped, via
    `cave_drain 0x5584D7C0` (116 B) at `0x557A168C`. The draws are raw after
    `build_vortex_reseed.py`'s re-anchor.
  - ⚠ Overwrites `damhp_manifest.json` `0x557A1619`/`0x557A1633` and `fivepct_manifest.json`
    `0x557A1645`; those scripts list them as foreign, like their other retunes.

⚠ A trap this batch hit: `cave_walls` first came out 99 B and overran `cave_atk`'s fixed address by
3 bytes, corrupting the walls cave's final `jmp`. `aowepack_patch.run` and `exe_patch.run` now assert
that caves do not overlap; `cave_atk` is placed after `cave_walls` by computation.

In-game checklist:
1. Holy Woods over an evil stack: some burned units get Vertigo (never machines). Evil Woods over
   a good stack: some get Cursed. High-Resistance units resist more often.
2. Ooze on burning ground, on a burning wooden wall, and on a Burning unit: the fire goes out, the
   wall stops burning, and Burning is gone. Mud still spreads as before.
3. Level Terrain on a mountain or hill: rocks of that terrain appear. Underground on an Earth wall:
   dirt plus underground rocks. Forest or plain hexes stay bare.
4. Town Quake: wooden walls fall most of the time, stone ones about half. Underground,
   unwalled/wooden garrisons take noticeably more hits. The game doesn't crash when the quake
   lands.
5. Vortex: ships, swimmers and walkers in the water hex all take damage and lose movement; fliers
   are untouched.
6. Multiplayer: no desync after any of them.

---

## Lethargy (ex Slow) — 🔨 APPLIED, UNTESTED (2026-09-25)

Owner's design 2026-09-25. Script `build_lethargy.py` (`AoWEPACK.dpl`); its docstring is the full
record of sites and cave logic. Text: the `Slow` row in `build_resstr_names.py` (one row renames
the spell and the status, both read `AoWE.SlowRStr`), `Spells.pfs` record 120 and `Ability.pfs`
record 142 in `build_pfs_typos.py`, `NEWMECH_LETHARGY` in the manual, two `manual_data.json`
names (the Earth spell's `z` name and the `lvlup` "Handicaps" row), `enchant_mods.py`'s display
name. ⚠ A spell rename reaches the manual's spell list only through `manual_data.json`.

**Fixed 2026-10-29: a siege auto-resolve crash.** Auto-resolve (and the tactical AI) offer every enemy
combat object to the spell's value slot, walls included; the value caves scored a wall like a unit, so
the AI cast Lethargy or Embrittle at a wall and vanilla `TSlowCA.Execute` read the wall as a unit
(`[edi+0x4C]` = `0x2802`, AV at `0x557F8854`, "Exception occured during TArmyCombatMoveTE"; the
battle's units vanished). Both value caves now call the shared wall guard first (`build_lethargy.py`
v4, `combatunitguard.py` `0x55849000`) and score anything but a `TCombatUnit` 0.

**What vanilla Slow did.** One effect: `TAbstractUnit.CreateMovePointTable @0x5577FDC4` added +2
to every positive hex cost while the unit held `0x84`. Open ground 4 → 6 is ⅔ of the range, not
the half the text claimed, and the penalty shrinks on dearer terrain. Nothing in auto-combat, and
the auto-combat AI never cast it: `TCombatSpell.fcGetDamageValueEx` scores a spell through
`StatisticsToLimitedDV` with the spell's damage, Slow's is 0, and `fcPrefetchCombatCommands`
drops a zero-value target. Embrittle, a `TSlow` instance, inherited both.

**What Lethargy does.**
- **Movement halved, rounded up**, while the status lasts: `TCombatUnit.GetMoves @0x55724FE0`
  returns `(mv+1)>>1` while the source unit has `0x84`. That getter is what AoWTCPCK's
  `TTacticalCombatUnit.NewTurn` refills `[cu+0x5C]` from each turn, what the tactical AI reads,
  and what auto-resolve reads.
- **Remaining movement halved, rounded up, when the spell lands** (`TSlowCA.Execute`, only on a
  fresh application). Only a `TTacticalCombatUnit` (instance size `0x68`) keeps movement at
  `+0x5C`; `TFastCombatUnit`'s `+0x5C` is an auto-resolve weight (8 hero, 4 unit), so the cave
  requires instance size > `0x5C` and a VMT other than `TFastCombatUnit`'s `0x5571D4BC`.
  `TTacticalCombatUnit.NewTurn @0x41CF44` refills a unit from the halved getter at the start of its
  own player's turn (`cmp al,[cu+0x45]`), so this only shows if the unit moves again before then.
- **One melee strike fewer attacking and defending, never below one** (a side with 0 keeps 0), in
  `TMeleeRound.Calculate` (the real round, tactical and auto-resolve) and `CalculateUnit` (the
  prediction twin the AI and predictor use).
- **The +2 hex cost is gone** (the `je` over the `0x84` block is now a `jmp`).
- **Mana 5** (owner, 2026-10-27; was 1): `Spells.pfs` record 120, tag `0x0D`, edited in place with no
  script.
- **Haste (`0x98`) is the mirror: one melee strike more attacking and defending** (a side with 0
  keeps 0), in the same two caves, applied before Lethargy's. Its movement effect is the next
  section's. Texts: `Spells.pfs` record 25, `Ability.pfs` record 162 (`build_pfs_typos.py`).
  Added 2026-09-25 at the owner's request.
- **50% roll (v2, owner 2026-10-14).** In a real melee round Haste's +1 and Lethargy's −1 each land
  with a 50% chance: one roll per side per modifier per round, Haste first, Lethargy only while the
  count is still above one. Hasted and lethargic together roll independently (2 → 3, 2, 2 or 1).
  - *Real vs estimate.* `TMeleeRound.Calculate` has four callers: real rounds
    `TCMeleeMoveTE.LastMove` (AoWTCPCK `0x00409208`) and `TStrikeAbility.fcExecuteCombatCommand`
    (`0x55766FF8`); estimates `TCAI.CheckUnit` (AoWTCPCK `0x004154C6`) and
    `TStrikeAbility.fcGetDamageValueEx` (`0x55766D7A`). `cave_str` reads Calculate's return address
    and matches `E8` + the rel32 of the two real sites — rebase-invariant, so no AoWTCPCK base is
    needed. The script asserts all four call sites before writing.
  - *Prediction rule.* Estimates — those two callers and `CalculateUnit`'s `cave_stru` — draw
    nothing and apply the full ±1 (the v1 behaviour). An integer count cannot hold the expected half
    strike; the full step keeps the AI, the predictor at `0x5580C8E0` and auto-resolve's command
    scoring pointing the right way, where dropping it would erase the signal.
  - *RNG: P1 synced draw with raw-seed preservation*, `TAoWHSMap.Random(map, 2)` in `cave_roll`.
    Neither real host draws; their siblings in the same context are in the SYNC lists (AoWTCPCK
    `TCMeleeMoveTE.ExecuteStrike`, `TCAbTouchMoveTE.LastMove`; AoWEPACK `TBreathAbility`/
    `TRoundAttackAbility`/`TCombatSpell.fcExecuteCombatCommand`). Raw is wrong in the tactical half:
    the raw seed at `LastMove` has not been re-anchored since the per-frame cosmetic draws moved it on
    each machine (`ExecuteStrike @0x00409B39` re-anchors only before each strike). `Random` leaves
    `System.RandSeed` on the synced stream, which in auto-resolve would rewind the raw stream feeding
    `HitRole` after every rolled melee; `cave_roll` saves `[[0x558FB720]]` (the IAT cell for VCL30
    `System.RandSeed`) before the call and restores it after. `rng_audit.py --owners`:
    `0x5584E1EB ok <- build_lethargy.py`.
- **An AI value for Lethargy and Embrittle**, in auto-combat and in battles fought by hand:
  `TSlow`'s VMT slots `+0x98` (auto-resolve, `cave_fcval`) and `+0x84` (the manual-combat AI,
  reached through `TSpell.tcGetDamageValueEx @0x5577969C`, `cave_tcval`) both use Entangle's formula
  with a smaller weight:
  `ROUND(HitRoleProbability(power − RES) × HP × K)`, `K` = 33 Lethargy, 50 Embrittle (Entangle's
  full disable is 100). Zero, so not cast, when the target already has the status, and for
  Embrittle on a Physical Immunity target.

Vanilla's `+0x84` was `TSlow.GetCombatDamageValueEx @0x557F8948`, which returns zero, so the AI
never cast Slow by hand. `TEntangle` overrides the same slot, which is why it did cast Entangle.
Added the same day at the owner's request.

Caves `0x5584DF00`–`0x5584E1F7` exclusive (`cave_moves`, `cave_str` `0x5584DF20` 124 B, `cave_stru`,
`cave_cur`, `cave_fcval`, `cave_tcval`, `cave_roll` `0x5584E1C0` 55 B); the 2026-10-14 version pins
v1's addresses, so no hook moved. Hooks `0x55724FEE` (5 B jmp), `0x55767DE7` / `0x55767B15` /
`0x557F8868` (call retargets), `0x5577FF9E` (1 B), VMT slots `0x557F4E98` and `0x557F4E84` (their
`.reloc` entries are kept: the new values are inside the image). `--apply` rewrites in place after
checking the slot holds zero or exactly one known version. Surgical `--undo`, round-tripped to the
same hash (2026-09-25 and 2026-10-14).

Unproven: that `GetSynchronised` is true at `TCMeleeMoveTE.LastMove` in every tactical battle — the
sibling TE methods' synced draws say so; if wrong, each hasted or lethargic melee pops "Invalid
AoWHSMap.Random use" and the strike change always lands.

### 3 combat rounds, range 4, power 15 — `build_lethargy_rounds_range.py` (2026-11-03; power 2026-11-21)

Owner, 2026-11-03. Was: the whole battle, range 12. The script's docstring holds the sites.
- **Duration: Entangle's timer.** `0x84` is a `TSlowEnchantmentAbility`, a unit enchantment whose
  GetDurationMode (VMT `+0x10C`) was `TUnitEnchantmentAbility`'s 0 (no timer). `TEntangledAbility`,
  the same family with the same `CreateEnchantment` override, answers mode 2 (combat turns) and
  GetTotalDuration (`+0x118`) 2. Lethargy's slots now answer 2 and 3 for id `0x84`; Embrittled
  `0xB2`, the class's other instance, keeps the originals. `Expand` writes the count to
  `data[+0xE]`; `TUnitEnchantmentAbility.NewCombatTurn @0x55765AAC`, run on every combat object at
  every turn change, decrements it when the starting side equals `data[+0xF]` and removes the
  status at 0.
- **The tick side must be written.** `TUnitEnchantmentAbilityData.Create` sets `data[+0xF]` to
  `0xFF`, which no side matches. Entangle writes the caster's `[obj+0x45]`
  (`TEntangleSpellCA.Execute`, `0x557F8A5B`); `cave_tick` does the same in `TSlowCA.Execute` at
  `0x557F886D`, reached only on a fresh application. `[obj+0x45]` is the combat player index
  (`TCombatObject.GetSide` maps it to a side), the index `TCombat.NewTurn @0x5572743C` stamps into
  the turn action; `TFastCombat`'s VMT uses the same NewTurn, so auto-resolve ticks alike. Cast in
  the caster's turn T, the status goes at the start of T+3: the target spends 3 of its own turns
  lethargic. A re-cast on a lethargic unit
  fizzles, so the count is never refreshed. The card reads "(n/3 turns)", and
  `build_combatlog_ticks.py`'s expiry hook logs "is no longer Lethargy".
- **Range.** `TSlow.Create` writes `[spell+0x39]` = 12, and Embrittle is built from the same
  constructor, so Slow's own `call TSlow.Create` in `RegisterCombatSpells` (`0x557FA66A`) is
  retargeted to a cave that writes 4. Embrittle keeps 12. Proved at package init by
  `launch_proof.py`, 2026-11-03.
- **Power 15** (owner, 2026-11-21). `TSlow.CreateCA` rolls `HitRole(power − target RES)`, the live
  `clamp(50 + 5d, 10, 90)` %. `TSlow.Create` writes `[spell+0x34]` = 18 (`0x557F88EF`: vanilla 9,
  doubled by `build_statdouble.py`); the same cave writes 15 after the constructor, which stays at
  18. Embrittle's own `SPELL_POWER` went from 9 to 15 the same day (`05-spells-added.md`). The power
  is not serialised, and `build_lethargy.py`'s AI value reads `[spell+0x34]`, so nothing else
  changes. Proved by hand on Linux: a hidden copy launched normally and its live `TSlow` objects
  read id 110 power 15 range 4 and id 109 power 15 range 12 (instances found by scanning writable
  memory for the VMT that the class reference `0x557F4DC0` holds).
- Text: `Spells.pfs` record 120 in `build_pfs_typos.py`, `NEWMECH_LETHARGY` and `LATEST` in the
  manual, the Lethargy `z` range and ATK (`15/0`) in `manual_data.json`.

### Empty hexes are refused — `build_spell_unit_target.py` (2026-10-04)

Owner's report: Lethargy could be cast on an empty hex; a friendly hex refused it. Vanilla Slow did
the same, as does every single-unit spell. `TCombatUnitSelectionControl.MouseDownEvent`
(`AoWTCPCK.dpl`) tests the spell's target flags (`GetCombatInfo` byte +7 = `[spell+0x3B]`: 1 friendly,
2 enemy) only when the clicked hex holds a unit; an empty hex goes straight to `ExecuteMoveSelection
@0x41E408`, which casts at the hex for every `SpellTypes` class but 0 and 4. Neither the class (7
also holds Call Flames) nor `[spell+0x3B]` (2 for every `TCombatSpell`) separates unit-only spells,
so the rule is a spell-id list, in one predicate cave shared by the click (`0x41F59C`, call
retarget) and the cursor (`0x41F8AF`, `UpdateMoveCursor`'s empty-hex branch → frame `0x59`, the
cursor vanilla shows for a refused unit):

- **Refused on an empty hex** — the 22 combat-castable class-7 unit spells: Dispel Magic, Haste,
  Enchant Weapon, Stone Skin, Free Movement, Fury, Remedy, Holy/Unholy Champion, Concealment,
  Fire Halo, Water Walking, Wind Walking, Liquid Form, Healing Water, Bless, Dark Gift, Turn Undead,
  Embrittle, Lethargy, Entangle, Vaporize. Desiccate (class 7) is a world-map land spell, not listed.
- **Call Flames** — kept on a hex holding something it hurts: a standing **wooden** wall
  (`TCityWall` `[+0x2D] == 1`, HP `[+0x20] > 0`; message `0x3100B` damages only wood, and
  `CombatFire.CreateFire @0x406D64` ignites only wood), a Combat Structure or a Combat Terrain object
  (both damaged unconditionally). Refused on bare ground, even flammable ground it would have lit.
- **Vafur Flames** (2026-10-29) — refused on an empty hex that is not open ground, by calling
  `build_vafur_flames_tc.py`'s pinned `valid` (`0x449000`); pred skips the test while that byte is
  not `0x55`, so undoing Vafur Flames' tactical half cannot leave pred calling zeros.

---

## Haste — +8 maximum movement points (2026-10-19)

Owner's design 2026-10-19. `build_haste_moves.py` (`AoWEPACK.dpl`); its docstring holds every
address. The extra melee strike above is untouched.

- **Vanilla's effect is gone.** `CreateMovePointTable` took 1 off every hex cost above 2, never
  below 2. It did nothing on a road Enchanted Roads had already brought to 2 and swung with
  terrain. The `je` over its block at `0x5577FF54` is now a `jmp`. Every cost reader calls that
  builder (`09-terrain-movement.md`, movement-cost matrix), so the path preview and both AIs lose
  it with the game; `abquery.py`/`idladder.py --id 0x98` find no other movement test for Haste
  in AoWEPACK, AoWTCPCK or AoWz.exe.
- **+8 to the maximum.** GetMoves is VMT `+0xD4`; the slots of `TUnit` (`0x55710D80`), `THero`
  (`0x557120C0`) and `TLeader` (`0x5571230C`) point at wrappers (`0x558A0000`) that call the
  original getter and add 8 while the unit holds `0x98`, clamped at 127 (MP is a signed byte).
  Nothing calls either getter directly, so the refill, the clamp in `SetMovePoints`,
  `ValidTerrain`, the unit cards, the AI and combat (`TCombatUnit.GetMoves`) all see it. The
  bonus sits above the hero clamp of 80, so a hasted hero reaches 88. A hasted, lethargic unit
  has the raised total halved in battle.
- The maximum rises when Haste lands; the turn in progress is not topped up.

---

## Global enchantments after a reload (2026-10-21)

`build_globalench_active.py`, from Inioch's share9 (`patch_globalench_loadactive_v1.py`). Bit 0 of
`TGlobalEnchantment[+0x10]` is "active": `Activate 0x5577DBA0` sets it and lists the enchantment,
`Deactivate 0x5577DC3C` clears it and unlists (or destroys) it, so at run time listed = active. But
`ReadWrite 0x5577DA1C` streams `+8/+0x14/+0x18/+0x19/+0x1C/+0x20` and not `+0x10`, so after a load
every listed enchantment reads inactive. Vanilla's `Deactivate` overrides for city enchantments
(`0x557AE308`), Smoke Cloud (`0x5579C348`), the Watcher (`0x5579F7A8`) and `TWatcherHS`
(`0x5579FE6E`) return early on a clear bit, and Remove `0x5577E077` / Dispel `0x5577DED7` reach them
through VMT `+0x60`: cancelling or dispelling one after a reload did nothing, and its upkeep went on.

The fix sets the bit for every listed member inside `UpdateActiveEnchantments 0x5577E46C`, the
rebuild pass that `TGlobalMagicControl.ReadWrite` (`0x5577E215`) and `Update` (`0x5577E411`) run
after the list changes: `0x5577E493` (`mov dl,[eax+0x18] / mov eax,esp`, 5 B) → `call cave_lb
0x558B3900` (12 B). No RNG; every peer loads the same list.

---

## Warp Party ban — per-map switch — 🔨 APPLIED (2026-09-27)

Owner request 2026-09-27: forbid casting Warp Party in a given scenario, including a match
already in progress; research stays open. `build_warpban.py`'s docstring holds every address.

- **Storage:** `TAoWHSMap+0x193` (vanilla padding; no module addresses `+0x192/+0x193` on the
  map), streamed as property id `0x61` from a hook on the Demo Map property in
  `TAoWHSMap.ReadWrite`. rwByte zeroes an absent id, so every older map and save reads "allowed".
- **Gate:** Warp Party's own `CanActivate` VMT slot (`0x557E9634`) → `c_ban`, which refuses with
  "Warp Party is disabled on this map" or falls through to `TSpell.CanActivate` (Astral Ward
  still applies). Covers the cast book, the exe's execution re-check and unit spellcasting.
- **Editor:** "Disable Warp Party" checkbox under Demo Map on Map Settings > Game. The code is in
  the DLL; `AoWDevEd.exe` carries a 14-byte stub at `0x0042EFF0` (CODE VirtualSize raised to
  its raw size). ⚠ `TGameSettingsDlg.FormCreate` runs twice per dialog
  (`build_deved_gamesettings_tab.py`'s `cave_build` re-invokes it); the checkbox is built only
  when it is not already in the dialog's `Components` list.
- **Measured live (AoWzEd, copy of `Save/autosave.asg`):** one checkbox; tick → OK → Save →
  restart → reopen reads ticked. Ticked vs unticked editor re-saves differ only in the map's
  top-level count (`0x20` → `0x21`), so `0x61` is the only property added.

Unproven risk:
- ⚠ **An editor re-save of a game save is not the game's own save.** The same `.asg` saved by the
  game carries map count `0x22`; re-saved by the editor, `0x20`, with the rest of the payload
  shifted. Whether the editor drops game state that matters (candidates: `TAoWHSMap.ReadWrite`'s
  mode-gated ids `0x18`, `0x1D`, `0x3C`, `0x37`, `0x3A`) is not established. Do not route a live
  match through the editor until it is.
- Every player needs the patched DLL: an unpatched game re-saves without id `0x61`.

## Living Flame (ex Fire Halo) — fire heals the enchanted unit (2026-10-22)

Owner's design. The spell (id 40) and its enchantment `0xA3` are renamed by one `Dict/ResStr` row
(both load `AoWE.FireAuraRStr`); descriptions `Spells.pfs` record 50 and `Ability.pfs` record 173
(`build_pfs_typos.py`; ⚠ record 173's directory is u8, so its text may grow by at most 48 B). The
enchantment keeps fire immunity, fire strike and lava crossing. The creatures' passive is
`03-abilities-added.md`, "Living Flame" (`0x52`); either id heals.

- **In battle** (`build_livingflame.py`): `TCombatObject.ExecuteDamageRole` / `…Ex` return 0 with
  no roll when `~immunity & mask` is 0. The hook replays that computation; when it is 0, the mask
  carries fire and the target holds `0xA3` or `0x52` (combat VMT `+0xA8`; walls answer 0), it heals
  by `ExecuteDamageRole_500(damage, margin 8)`, minimum 1 — the map rule of fire-feed v2, no to-hit
  roll — summed in 32 bits and capped at max HP before the byte setter. Then 0 damage, as vanilla.
  A mixed hit (fire + physical) is not fully immune and harms as before. No "+N" is drawn in battle.
- **On the map** (`build_firefeed.py` v3): the two caves that tested unit index 226/228 test the
  item-aware ability query (`+0x148`) for `0xA3` then `0x52` — so a hero under the spell heals too.
- ⚠ **Fire Mastery hands out `0xA3`.** Ziggurat's patched `TAbstractUnit.SetFireMasteryProtection
  @0x55780A4C` adds `0xA3` (data `[+0xC]` = `0xFE`, which `ResetFireMasteryProtection` removes), so
  every unit Fire Mastery covers now heals from fire too. Not yet ruled on by the owner.
- RNG: P2 (12-re-toolchain §4.8). Unproven: the in-game heal itself in both systems.

## Tremors — ×4 damage to walls and gates (2026-10-27)

Owner's ruling after a manual siege log showed Tremors doing 2–4 a hit to walls. `build_tremors_walls.py`
(its docstring has the sites). The damage dealt is multiplied, not DMG: 0, 4, 8, 12 or 16 at DMG 4, the
to-hit roll unchanged. City buildings ("Structure") keep ×1 (owner).
- **Manual battles.** Tremors' landing sends map-field message `0x31004`, only for spell `0x70`.
  `TCityWall.MapFieldMsgProc @0x405D04` (walls and gates) reaches its case through a `msg − 0x31000`
  jump table, so a search for the literal finds only the unit handler. A call after the
  `ExecuteDamageRole` roll at `0x406274` shifts the result left by 2. `TCombatStructure` has its own
  handler and is untouched.
- **Auto-combat.** `TDamageCA.GenerateEx` stores the roll at `[CA+0x10]` (`0x55729CD0`); a
  `TCombatSpellCA` for spell `0x70` against a `TCombatWall` stores it ×4 (127 cap). Replays and both
  combat logs read the stored figure.
- Weight of the World (a `TTremors` instance) reaches neither: no `0x31004`, spell id 91, no `dtWall`.
- Unproven: the AI still values a Tremors hit on a wall at ×1.

## Turn Undead (spell) — radius 1, damage 2 per strike, mana 12 (2026-11-05)

Owner's rework. It was prompted by a Leader killed outright, first blamed on the spell; the touch
ability had done it, and the owner kept the rework. `build_turnundead_area.py` (AoWEPACK),
`build_turnundead_area_tc.py` (AoWTCPCK) and `build_turnundead_area_pfs.py` (`Spells.pfs` 111);
their docstrings have the sites.
- Before: one target; 3 strikes (vanilla 1; no script owns that byte), each power 24 against
  Resistance for 6 holy damage. Each landed strike rolls Vertigo from the holy damage
  (`HitRole(10 − RES)`) and, when it deals damage to a survivor, grants Turned (`0x22`: cannot act,
  3 of the unit's own combat turns). The touch ability grants the same two.
- Damage 6 → 2 per strike (1 for the first hours), 3 strikes kept: 39–42 % of the old expected
  damage at every power − RES gap from −4 to +12; maximum 6, was 18. The chance that a strike lands,
  which decides Turned and the Vertigo rolls, is unchanged. Mana 11 → 12.
- Manual battles: each strike lands on the target hex and its six neighbours. The single-target CA
  is skipped (`0x0040C32C`); at the landing (`0x0040C6DD`) each live unit there that the spell can
  affect (its own undead test, Mental Discipline included) gets a synced reseed and the spell's
  `CreateCA`. Both sides, the caster included. Living units get no CA, so the combat log shows no
  miss for them. The target is still an enemy unit, and the spell keeps its own effect and sound.
- Aiming shows the 7-hex outline that Mind Decay, Disease Cloud, Triple Fireball and four others use
  (`TRangedPathHS.Show`'s case `0x004283A4`): its per-spell switch covers ids 104–130 only, so 101 is
  sent there from the switch's default (`0x0042848B`).
- Auto-combat: 3 extra targets (`[spell+0x3A]`, vanilla Mind Decay's count), 4 in all, each struck 3
  times. Vanilla picks them at random from the target's side, so a living pick fizzles.
- Manual row (`manual_data.json`): mana 12, 24/2, 3/12 radius 1, 4 targets.
- Card (`Spells.pfs` 111 tag 10, `build_pfs_typos.py`, 2026-12-13; vanilla's flavour line until
  then): "Each of 3 strikes hits all undead, friend or foe, on the target hex and the 6 around it; in
  auto-combat, the target and up to 3 other enemies." 142 characters, under the spellbook's ~146
  clip; "friend or foe" covers the caster. `build_turnundead_area_pfs.py` finds the record by either
  opening (`DESC_START`).
- Unproven: not yet cast in a battle. The battle AI values only the unit it aims at, so it ignores
  the other six hexes, its own undead among them.

## Combat-only spells cost no mana (2026-11-09)

Owner's rule: a spell castable only in combat costs its caster's casting points and nothing from the
mana reserve, so auto-combat cannot drain the reserve. `build_combatspell_nomana.py` (AoWEPACK); its
docstring has the sites.
- The test is `[spell+0xC] == 2`, the set of places a spell can be cast (bit 0 world map, bit 1
  combat): `TCombatSpell.Create` writes 2, the unit-spell Creates 3, `TSpell.Create` 1. Every
  battle spell the mod adds is built through a `TCombatSpell` subclass, so the rule covers them; the
  Evoker family is not the test (8 of its 40 spells are world-map spells and keep their cost).
- Unit enchantments cast in battle (set 3) and world-map spells keep their mana cost.
- The charge: `TSpell.CombatCastingDone`'s call into `THero.CastingDone` marks a combat-only spell's
  cost, and `THero.CastingDone` then skips `SetMana` and subtracts only the casting points. The two
  mana tests on the battle paths (`CanCastCombatSpell`, `CanCastSpell`) pass a combat-only spell, so
  it casts with an empty reserve. Casting-point tests, the Evoker discount and Mastery multipliers
  are unchanged: the points charged are still `CastingMana`.
- The combat log's cast line says "spends N casting points on" for the same test
  (`build_combatlog_actions.py` v4, 2026-11-16; undo that first).
- Unproven: not yet cast in a battle.

## Friendly spells and Healing on an allied player's units in battle (2026-11-21)

Port of AoWx 1.37.420 (Inioch's `patch_tc_ally_enchant_v1.py`, share9; read, not run).
`build_ally_spells_tc.py` (AoWTCPCK); its docstring has the sites.
- Vanilla: an allied player's army next to a battle joins it on the side of the player it is allied
  with (`AoWE.GetCombatSide` `0x5575B6B0`), but clicking a friendly spell or Healing onto one of its
  units did nothing. `MouseDownEvent`'s unit-target gate (`0x0041F5A6`..`0x0041F645`) compares
  players; the hover cursor and everything after the click compare sides, so the cursor offered a
  cast that the click refused.
- Now, on another player's unit (hook `0x0041F63B`, cave `0x0045D000`, 55 B): an action whose side
  mask has the enemy bit casts as before; one with the own-side bit casts when the unit is on the
  caster's side. Enemies are still refused.
- What reaches allies: every unit enchantment castable in battle (`TUnitSpell`, side mask 1;
  vanilla's and the eight of `build_battlecast_unitspells.py`) and the Healing ability
  (`THealingAbility`, the only ability with mask 1; owner 2026-11-21: Healing too). Enmity of Nine
  Hells, Cosmetic Surgery and the battle spells (`TCombatSpell`, mask 2) are unchanged; Dispel Magic
  (mask 3) already reached any unit.
- Upkeep: a lasting enchantment belongs to the caster. `ExecuteSpell` passes the caster unit's
  player to `TEnchantment.SetSource` `0x5577C140`, which registers it with that player's magic
  control: the caster pays the upkeep each turn and can end the enchantment in the Magic window;
  unpaid upkeep or the caster's defeat removes it (`TUnitEnchantment.Dispel` finds the unit
  map-wide). Enmity of Nine Hells already works this way on another player's unit. If the alliance
  ends, the enchantment stays on the unit and its upkeep stays with the caster.
- The battle AI is unchanged (owner 2026-11-21). It casts no friendly spell in battle (its spell loop
  `0x004187F7` skips any spell without the enemy bit), and its Healing loop (`0x0041917A`) visits
  only its own player's units.
- Unproven: not tried in a battle with an allied army. The cave was run in an emulator over twelve
  mask and side cases.

## Shock Wave pushes the units it damages (2026-11-21)

Port of AoWx 1.37.420 (Inioch's `patch_tc_shockwave_push_v1.py`, share9; read, not run), with the
owner's rulings of 2026-11-21. `build_shockwave_push.py` (AoWTCPCK); its docstring has the sites.
- Manual battles: when the third ring has struck, each unit that took damage from this cast and
  still stands on its hex is moved one hex away from the caster. Both sides; the caster never.
  Farthest units first, so a line of units all move. The destination is the neighbour farthest from
  the caster (on a tie, either). A unit, a standing wall or gate, a flee hex, the map edge or ground
  the unit cannot enter (the engine's own move check, Weight of the World grounding included) blocks
  it, and the unit stays (owner). Rubble does not block.
- "Damaged" is measured, not rolled: hit points are recorded before ring 1 (tick 175) in AoWTCPCK BSS
  `0x46CB00` and compared after ring 3. A unit whose rolls all missed, an immune one, or one a Mirror
  Image copy covered stays (owner: damaged units only; AoWx pushes every survivor).
- The move is the engine's own one-step move (`TCombatMoveTE.ExecuteDefaultMove`) run directly, not
  submitted: no moves spent (the unit's `[+0x5C]` is restored), no free swing, no Vafur Flames step;
  a Fire Walker still lights the new hex. No animation: AoWx's hop needs his Gust carrier hooks.
- Auto-combat: damage only (owner).
- No randomness. The battle replay re-runs logged CAs, not TE code, so a replay shows no push.
- Card (`Spells.pfs` 137, `build_pfs_typos.py`) and the manual's behaviour list say so.
- Unproven: not cast in a battle. The caves ran under unicorn (`shockwave_push_emulate.py`: hand-set
  layouts and 3000 random battles against a model of the rules).

## Pyre of Vitality: the city sparkle (2026-11-22)

Port of AoWx 1.37.420's Fountain of Life sparkle (Inioch's `patch_city_enchant_ui_v1.py` v3, share9;
read, not run). Pyre of Vitality is vanilla's Fountain of Life renamed (spell 52, `TFountainOfLife`,
one city), so the cities that sparkle are AoWx's. `build_pyre_sparkle.py` (AoWEPACK, `Spells.pfs`,
`Images\Effects\PYRESPRK.ILB`); its docstring has the sites.
- A city under Pyre of Vitality shows a slow sparkle on every hex it covers, each hex out of step with
  the others. Vanilla drew nothing for this enchantment; its Gold Rush, Anti-Magic Shell and
  Warmonger overlays are drawn by the same `TCityOverlayHS.Show`.
- Who sees it: every player who can see the city, through the gate vanilla's overlays use
  (`[city+0x64]`).
- Art: AoWx's 12 frames (his `DUALDF.ILB` 1150–1161, 48×48, bmAlpha 90) with each pixel's hue set to
  the red-orange of Pyre's own cast twinkle (`TwinkRed`); owner's ruling 2026-11-22: red, not AoWx's
  blue. They sit in `Spells.pfs` record 62's image slot 1, which nothing else reads (the cast effect
  and `ShowFountain` use slot 0). The extracted AoWx frames are in
  `Modding Resources/Inioch/aowx_city_sparkle/` (not published).
- Detection: city enchantment bit `0x01` of `[city+0x5C]`. `TCity.MakeVisible` only adds the overlay
  to the scene for the bits in its mask byte `0x557AA930`, now `0x0F` (was `0x0E`).
- No randomness: the frame is the map tick over 6 plus 7 ticks per hex.
- The dry run and an editor save (2026-12-17): the script wrote slot 1 with start phase `f20` 9, and
  AoWzEd writes a new `f20` into every animated slot each time it saves `Spells.pfs` whole (live 1
  that day). The slot test compared every field, so every run aborted with "record 62 slot 1 holds
  something else" although the feature was live. The slot is now recognised with any `f20`
  (`ours()`): `--apply` leaves such a slot as it is, `--undo` removes it, an empty slot still gets
  `f20` 9. The cave never reads `f20`.
- Unproven: not seen on a city in game (look, placement, pace). Launched to the main menu.

## Card texts brought in line with the engine (2026-12-17)

`build_card_texts_2026_12_17.py` (`Release/Spells.pfs` tag 10, `Release/Ability.pfs` tag 5), applied
2026-12-17: the manual review of that day found eleven card texts that still stated vanilla's rule
or an older tuning; a second pass the same day took 34 more that the audits and the wording review
listed, and re-worded Warmonger's ("Second pass" below). Text only. The docstring holds each old and new text, the engine fact with its
address, and the `--undo` (it puts back the text each row replaced; apply and undo round-trip both
files byte for byte).

| record | card | the text said | it says now |
|---|---|---|---|
| `Spells.pfs` 70 | Air Mastery | ships and fliers "move at double speed", enemy ones halved; "Earth spells cost double" | "ships and fliers pay 1 MP less per hex, enemy ones 2 more. Earth spells cost 50% more, Air spells 25% less." |
| 74, 55, 73, 71, 72 | Earth, Water, Fire, Life, Death Mastery | the opposed sphere's spells "cost double" | "[opposed] spells cost 50% more, [own] spells 25% less." |
| 68 | Warmonger | "start at the veteran (silver medal) experience level" | "start with 15 experience points: a gold medal at tier 1, silver at tier 2, copper at tiers 3 and 4." |
| 132 | Stoning | "five stones" | "eight stones" |
| 51 | Desiccate | "leaving only desert" | "drying it one step: snow to grass, grass and dirt to steppe, steppe and wasteland to desert." |
| `Ability.pfs` 33 | Sailing | "double damage from Storms and the Vortex spell" | "four times the damage from Storms, and the Vortex spell hits it hardest." |
| 137 | Burning | "(16 Atk 4 Dam)" | "(20 Atk vs Res, 4 Dam)" |

- Engine side, read live and vanilla that day: Mastery cave `0x55812880` (opposed ×1.5, own ×0.75);
  Air Mastery's movement `0x5577FEF7` (−1 on a cost above 2) and `0x5577FF32` (+2); Warmonger
  `mov edx,0xF` at `0x5580C02D`; Stoning's shots byte 8 at `0x557F9491`; Desiccate's per-hex ladder
  cave `0x5580C001`; the storm multiplier `0x5578079A` (×4, the storm section above); Vortex's cave
  `0x5584D780` (damage 14 Sailing, 10 swimmers, 4 others); Burning `0x557BA463` (20) and
  `0x557BA474` (4).
- Files, first pass: `Spells.pfs` 118314 → 118538 B, `Ability.pfs` 42679 → 42712 B; every other
  record and field byte-identical, CRC repaired. "favor" and
  "neighbors" became "favour" and "neighbours" in the two texts that held them.
- Couplings: `build_pfs_typos.py`'s `Ability.pfs` 137 row carries the new Burning text as its `new`
  (keep the two tables in step). Each text goes stale with a re-tune of what it states: the Mastery
  multipliers (`build_mastery_cost.py`), Warmonger's 15 XP and the medal ladder tier × 2 / 6 / 15
  (`build_copper_medal.py`), Vortex's damage (`build_vortex_rebalance.py`), the Burning tick, and
  the hand edits behind Air Mastery, Stoning, Desiccate and the storm multiplier.
- `Dict/Release.mld`'s rows for five Masteries and Warmonger were keyed on the old texts and are
  orphaned, as the other five already were. `Ziggurat release/Release/` holds the old files until
  `mod_manifest.py --stage`. An editor opened before the apply writes the old texts back if it
  saves its resources; the script's dry run then shows the rows as pending.
- Unproven: not seen in game. The spellbook shows three wrapped lines and clipped Grip of Winter's
  text near 146 characters; four of the new spell texts are 138 to 143 (vanilla's longest is 142).

### Second pass (2026-12-17)

The same script: 34 more rows, and Warmonger's row re-worded. `FIXES` holds each old and new text.

| record | card | the text said | it says now |
|---|---|---|---|
| `Ability.pfs` 108 | Vertigo | "for an entire day" | "for 3 turns" |
| 105 | Frozen | "for 3 turns" | "for 3 rounds" |
| 156, 170, 157, 171 | Holy and Unholy Champion, ability and enchantment | "Increases Attack (+5) and Damage (+5) of strikes against the forces of evil." | "Increases Attack and Damage against the forces of evil: +5 each in melee, +2 each at range." ("good" for Unholy) |
| 186 | Shield | "against missiles coming from the front or front-left directions. 75% proc chance in auto combat." | "against ranged attacks coming from the front or front-left. 75% chance per shot in auto-combat." |
| `Spells.pfs` 87, `Ability.pfs` 179 | Dark Gift | "+3 lifestealing" | "+3 Life Stealing" |
| `Ability.pfs` 136 | Cosmagic Scrying | "Cosmagic surgery" | "Cosmagic Scrying" |
| `Spells.pfs` 12, 114, 124, 133, `Ability.pfs` 128 | Bird's View, Disease Cloud, Fire Breath, Flaming Arrow, Life Stealing | "Allows caster see", "Envelopes", "could product", "target .", "Hitpoints" | "Allows the caster to see", "Envelops", "could produce", "target.", "hit points" |
| `Ability.pfs` 90, 91, 205, 94, 95, 161 | Asleep, Blessing of Stygia, Rallied, Mistform, Static Shield, Spectral Wings | the text began with the card's own name ("Asleep: the unit ...") | the name is gone ("The unit cannot act ...", "+30 morale ...") |
| 207, 210, 212, 213, 217 | Searing Aura, Rime Aura, Smoky Haze, Stone Gaze, Dread Aura | "In auto-resolve" | "In auto-combat" |
| 165, 206 | Summoned, Skirmisher | "In manual combat, ...", "Manual combat only." | "In a battle fought by hand, ...", "Only in battles fought by hand." |
| 56, 181 | Leadership, Drillmaster | "in the stack" | "in the party" |
| `Spells.pfs` 48, 57, 62, 63, 68 | Town Gate, Tranquility, Pyre of Vitality, Gold Rush, Warmonger | "town", "settlement" | "city" |

- Engine side, read live and vanilla that day: Vertigo's duration mode 1 (world-map turns), length 3
  at `0x557BAC54` (vanilla's); Frozen's mode 2 (combat turns) at `0x557BA0A0`, length 3 at
  `0x557BA0A4` (vanilla 2); the Champions' +2 and +2 at range are `build_ranged_slayers.py`'s branch
  in `CreateRangedAttackCA` `0x5576EAE4` (abilities `0x92`, `0x93`, enchantments `0xA0`, `0xA1`);
  Dark Gift's heal `add eax,3` at `0x5580DCAF`; Shield as `build_shield.py` builds it (−5 on the
  attack number of ranged blows, bearings (D − F) mod 6 in {0, 5}, 3 in 4 for each shot in
  auto-combat). "Cosmagic Scrying" is what `Dict/ResStr.mld` shows for the string "Cosmagic
  Surgery"; the spell's and the ability's code are vanilla's.
- The card window prints the ability's name above its text: `AoWz.exe` `0x0040701C` writes GetName
  (VMT +0x58) to `HeaderLbl` and the text to `InfoMemo`, called at `0x0040AB9B` (unit window) and
  `0x004349FC` (battle panel). The six texts that began with their name lost it for that reason.
- Shield's card names the front and the front-left: the owner confirmed that side in game on
  2026-08-27 (`01-combat-maths.md`, "Handedness"), and `build_shield.py`'s comments now say so.
  `EARLIER` holds the row's first wording of that day, which named no side.
- Files: `Spells.pfs` 118542 → 118537 B, `Ability.pfs` 42712 → 42720 B. The script writes through
  `build_heroic_spellcasting.py`'s record codec (`plan()` refuses a new text that is part of the
  old one), recognises a row by its whole text and aborts when a record holds a text it does not
  know. `EARLIER` holds Warmonger's first-pass text, so `--undo` returns that row to the text
  before the first pass.
- Couplings: `build_pfs_typos.py`'s rows for `Spells.pfs` 48, 87 and `Ability.pfs` 56, 90, 105, 108,
  128, 156, 157, 170, 171, 179, 186 carry the new texts as `new`. The description constants of
  `build_lethe_pfs.py`, `build_blessing_stygia_pfs.py`, `build_airwater_pfs.py`,
  `build_rally_pfs.py`, `build_skirmisher_pfs.py`, `build_searingaura_pfs.py`,
  `build_rimeaura_pfs.py`, `build_smokyhaze_pfs.py`, `build_stonegaze_pfs.py` and
  `build_dreadaura_pfs.py` carry them too (their dry runs compare the whole record).
  `build_dual_moves_pfs.py` accepts both spellings of Disease Cloud's first word. `Dict/Release.mld`'s
  rows for Tranquility, Gold Rush, Disease Cloud, Flaming Arrow and the Cosmagic card are orphaned.
- Left as they were: `Spells.pfs` 137 Shock Wave ("In manual combat": 152 characters with the
  manual's term) and 81 Town Quake ("town": 177 characters already); every name (build scripts look
  records up by name); `Unitres.pfs`.
- Unproven: not seen in game. The card's header was read from the exe, not seen on a card.

## British spelling in spell, ability and unit texts (2026-12-17)

`build_british_spelling.py` (`Release/Spells.pfs` tag 10, `Release/Ability.pfs` tag 5,
`Release/Unitres.pfs` tag `0x1A`), applied 2026-12-17 on the owner's rule of British English
throughout. One word per row, nothing else in a text changes; the table in the script is the
record. 60 words in 51 records.

| file | records | words |
|---|---|---|
| `Spells.pfs` | 11 Conceal Area, 43 Fury, 54 Enchanted Roads, 77 Animate Hero, 79 Call Hero, 83 Healing Showers, 105 Blazing Moon, 115 Terror, 131 Vaporize | centred, Instils, travelling, favour, favourable, vigour, towards, paralysing, vapour |
| `Ability.pfs` | 125 Extra Strike | offence |
| `Unitres.pfs` | 41 unit descriptions | armour 7, armoured 7, honour 8, honoured 2, specialised 2, utilise 2, and one each of fuelled, sabres, instils, travelling, humour, organised, rivalling, ploughing, utilising, moulded, equalised, practise (the verb), manoeuvres, capitalise, neighbours, terrorising, travellers, favours, travelled, sulphur, civilised, wilfully |

- **"Defense" stays** (20 uses in spell and ability texts): it names the stat, and the game's own
  interface writes it so. `AoWz.exe`'s forms caption `DefLbl` "Defense" in `THeroUpgradeDlg` and
  `TLeaderSetupWin`, and the hint of `UDefense` in `TUnitWindow` and `TTCUnit` reads "Defense is
  the ability of a unit to avoid being hit by physical attacks." (`Dict/AoW.txt` lists the same
  strings). No live module and no dictionary holds "Defence". One card already says "Defence"
  (`Ability.pfs` 178, Bloodlust) and was left: the cards are 20 to 1, and unifying them either way
  is the owner's call (the manual's prose says "Defence").
- Names are not in these fields, so Channeling, Tunneling and Vaporize keep the game's spelling;
  the sound file names in `Spells.pfs` tag 11 (`VAPOR.WAV`) are untouched.
- The write is `build_heroic_spellcasting.py`'s whole-file writer (split / join, `decode_dir` /
  `encode_dir`). Each file must first rebuild byte for byte from its parts; an edited record keeps
  its tags, their order, every other field and its directory shape. For `Spells.pfs` and
  `Ability.pfs` the result is byte-identical to the same edits made with `build_pfs_typos.py`'s
  `plan()`. `--undo` puts the American words back; apply and undo round-trip the three files.
- Files: `Spells.pfs` 118538 → 118542 B, `Ability.pfs` 42712 → 42712 B, `Unitres.pfs`
  187692 → 187727 B.
- Couplings: `build_pfs_typos.py`'s rows for `Spells.pfs` 43 and 83 carry "Instils" and "vigour"
  as their `new`; `build_dual_moves_pfs.py` recognises record 83 by "Restores the vigo";
  `build_blazing_moon_pfs.py`'s `SPELL_DESC` says "towards". Fifteen dry runs of scripts that own
  parts of `Unitres.pfs` print the same before and after (none reads tag `0x1A`).
  `Dict/Release.mld`'s rows keyed on the old English texts are orphaned, as with any text edit.
- Not scanned for spelling: `TEXT.pfs` (20 American words: center, favor, toward, color ...) and
  `ITEMS.PFS` ("Armor" 6 times).
- Unproven: not seen in game.

## Open items

1. **Storm effect roll's RNG generator** (full reasoning above, under that feature) — reaches
   `HitRole` (RAW) from a non-combat, non-re-anchored context with no sanctioned reseed bridge;
   the project's own audit tool cannot see this class of bug, and the one summary table that does
   classify it gives no per-site reasoning unlike its neighbours. Settle with an in-game MP test
   across several turns, watching for a late, unrelated OOS dialog; fix (if needed) is
   `build_arena.py`'s one-line reseed bridge inserted before the cave's `call 0x55781BA4`.
2. **Enchantment upkeep scaling (§3 above):** confirm whether any shipped unit enchantment
   overrides the vanilla default upkeep of 1 before assuming a flat base to multiply — a quick
   sweep of enchantment `Create`/`Activate` methods for `SetUpkeep` calls would settle it.
3. **Combat-path cast-cost scaling (§3 above):** `TCombatSpellCaster`'s cost-commit site for
   combat-cast unit-enchantments is untraced — real gap for "more expensive to cast in tactical
   combat," Needs-more-RE.
4. **Cosmagic Scrying's raw-cost site** (`0x557E85F9`, part of the instant-cast bug's optional
   Tier 2/3 list, not fixed): its `.reloc` status is explicitly flagged unverified in
   `03-abilities-added.md` §6.4 — check before ever patching it.
5. **Per-unit intrinsic spellbook's list-insertion route (§1 above):** route (a)'s "hidden when
   the TSpellList is exactly at capacity" edge case is accepted as low-risk but untested; route
   (b) (call the DLL's `TSpellList.Add` via rebase-delta) removes it if it ever matters.

## Failed approaches — do not retry

- **Spellbook hover-glow via double-composite redraw** (`build_glowboost.py`, `aowInt.dpl`,
  targeting `TAOWBaseButton`'s lit-draw sites `DrawILLh`/`DrawILI`) — applied, tested, and
  **reverted** 2026-07-18. The book never repaints the parchment under a button between paints,
  so any extra translucent draw layer accumulates into unbounded "whack-a-mole" ghost brightening
  of unhovered entries. The correct fix edits the **stored** ILB image/blend data once
  (`build_glowilb.py`) instead of compositing extra draws at runtime.
- **v5's static DFM patches for taller research-book panels** (tier research) — the S-slot
  panels/memos are shared between the cast and research spellbook modes; moving them in the DFM
  resource leaked into the cast book too (overlapping entries). Replaced in v7 by handling all
  research-mode geometry **at runtime** in a cave, leaving the DFM (and the cast book) byte-exact
  vanilla.
- **"`SpellTypes` is bound-limited, not size-limited"** — refuted; don't re-derive. The table is
  genuinely sized to 131 bytes with live data (`BreathHit`/`BreathDir`) immediately after it, not
  merely bound-checked.
- **"The `.pfs` key ↔ spell id mapping isn't closed-form"** — refuted; don't re-derive.
  `key = id + 10` holds for all 108 spells and is code-derived, not empirical.
