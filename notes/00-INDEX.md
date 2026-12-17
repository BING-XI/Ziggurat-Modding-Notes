# Ziggurat — the map

**New here? Read `15-session-brief.md` first.** This is the index to the Ziggurat modding record for Age of
Wonders 1: what has been built, what is waiting to be tested, what will hurt you, and where the
detail lives.

**Consolidated 2026-09-03** from 110 separate documents.

---

## Where knowledge lives

| | holds |
|---|---|
| `build_scripts/build_*.py` | the patch, and in its module docstring the addresses, cave assembly, and reasoning. **For an atomic single-cave feature the script IS the record.** |
| these `NN-*.md` files | cross-feature knowledge, engine mechanics, multi-stage design history, and every outstanding in-game checklist |
| the live binaries | the truth. Everything else can be stale — byte-diff before quoting a number. |

## The files

| file | covers |
|---|---|
| `15-session-brief.md` | **start here** — orientation for a new chat: the 30-second model, task router, truth order and traps |
| `01-combat-maths.md` | to-hit, damage, the 5 % conversion, the DAM/HP doubling, stat clamps, facing, missiles |
| `02-abilities-modded.md` | changes to vanilla abilities — Invisibility, Turn Undead, Vision, Panic, Leadership, Dispel, lifesteal, enchantment re-grade |
| `03-abilities-added.md` | abilities minted from scratch, plus id budget, registration, ceilings and costs |
| `04-spells-modded.md` | changes to vanilla spells, tier research, mastery cost, spell-id budget |
| `05-spells-added.md` | Embrittle, Grip of Winter, Regeneration, Reborn Dragon, the dual-sphere spells (Death/Fire built), two-offer Wizard's Towers, and the recipe for a new spell |
| `06-unit-spellcasting.md` | the Spellcasting ability on ordinary units — the largest multi-binary feature |
| `07-ui.md` | the game's UI: combat log, hero level-up dialog, unit window, cursor |
| `08-editor.md` | the map editor: performance, autosave, palette, toolbar, validation, party generator |
| `09-terrain-movement.md` | hexes, terrain change, transitions, movement tables, the move predictor |
| `10-ai-and-structures.md` | AI behaviour, raze, the raze combat predictor, Arena, shipyards, sites |
| `11-engine-internals.md` | items, file formats, serialization, and shelved analyses worth keeping |
| `13-heroic-options-standard.md` | how heroic options are designed — the owner's standard, from his Human edits |
| `14-ability-ratings.md` | what every unit ability does in the live game with a 0–5 power rating, and the rating of a stat point — the reference heroic options are balanced against |
| `12-re-toolchain.md` | **how to work on this project** — Ghidra (§1a: on Linux, `ghidra_shim.py`), capstone, the RNG rule, cave ownership, keystone traps, **§13 how a release is cut** (§13.3c: on Linux), **§14 the Ziggurat Manual's failure modes** |
| `Map_Generator.md` | **the Ziggurat Map Generator** — the pipeline, terrain allocation, mountains, hills, Sky, and the scope ruling that governs it |
| `ILB_Editor.md` | **the Ziggurat ILB Editor** — the companion PyQt6 image-library reader/writer and paint editor in `Zig Modding Tools`; 16-bit art, composites, the `_Name.ILB` twin, and its format notes |
| `Inioch.md` | material from the fellow modder, and what we adopted from it; `Inioch/AoWx_Feature_Gap.md` lists what AoWx has that we lack |
| `AoW_Net.md` | **AoW Net**, another author's online-multiplayer build of Ziggurat: what its setup program installs, how the game and `aownet.dll` are built, its server, reports and self-update, and running it on Linux (`run-aow.sh net`) |
| `Cut_Content.md` | what Triumph cut from vanilla AoW1 (the Inn, mage guilds, Valley of Storms, hidden debug windows…), ranked, with evidence, what Ziggurat already restored or reused, and what restoring the rest would take; picture sheets in `Graphic_resources/cut_content/` |
| `CLAUDE.md` (repo root) | the conventions. Read it before patching anything. |

**If you are new, read `15-session-brief.md` first, then this table and only the sections of
`12-re-toolchain.md` you need.** 12 carries the method that makes everything else safe, and the
traps that have cost this project the most time.

## Conventions — not features, so not on the status ladder

| convention | where | adopted |
|---|---|---|
| **Randomness: five patterns, one selection test.** P1 SYNCED DRAW / P2 COMBAT RAW / P3 COSMETIC RAW / **P5 RESEED-FROM-STATE** (vanilla's own reproducibility idiom — prefer it) / P4 DERIVED HASH (**this project's invention**, only when the decided set can shrink so draw order is unstable) — the set is **closed**; name the pattern in the build script's docstring rather than designing a roll from scratch. P4 makes no draw: `build_scripts/rngstd.py` emits FNV-1a → `fmix32` → multiply-shift as literal bytes, salted from the per-game constant `map[+0x22C]`. ⚠ P4 sites are invisible to `rng_audit.py --owners` by construction — check them with `--hash`. | `12-re-toolchain.md` §4.10 (test, salt evidence, 9 anti-patterns); repo-root `CLAUDE.md` | 2026-09-09 |
| ⚠⚠ **A moved install keeps loading from the OLD folder.** The engine takes its data root from `HKCU\…\Age of Wonders Z\General\Startup Directory`, not from the exe's location, so copying an installed `Ziggurat\` elsewhere gives hundreds of `Error loading:` dialogs for files that are all present. ⭐ **The tell is that the path in the dialog is not the folder the exe was launched from** — same-folder means missing files, different-folder means stale registry. Caused by `createvalueifdoesntexist` on the installer's two `[Registry]` lines, which meant re-running it could never update the path; **removed 2026-09-15**, so re-running now fixes it. Installers before that need the key deleted by hand. ⭐ Open: an exe-relative data root would remove the class entirely — `TAoWRegistry` in `AoWEPACK.dpl` is the single choke point (`Get/SetStartupDirectory` `0x55705298`/`0x55705248`, rw helper `0x55703D08`). | `12-re-toolchain.md` §13.3 | 2026-09-15 |
| **The public repo carries a HANDLE.** `BING-XI/Ziggurat-Engine-Mod` commits as **`Ziggurat Mason <156740625+BING-XI@users.noreply.github.com>`** (set globally), never the owner's real name. **Commit messages are player-facing: interesting gameplay changes only, or nothing — no bugfixes, no RE detail, no attribution trailers.** ⚠ GitHub's "Keep my email address private" does **not** stop `git push` exposing an address — the separate "Block command line pushes that expose my email" does, and it is off. ⚠⚠ Force-pushing does not remove a commit from GitHub; get it right before the first push. ⚠⚠ The `$USERNAME` leak scans **miss the git identity** (`<user>` ≠ `<git name>` ≠ the lowercase gmail) — it hid in `gh-repo/.git/logs/`; clear with `git reflog expire --expire=now --all && git gc --prune=now`. | repo-root `CLAUDE.md`; `12-re-toolchain.md` §13.1a step 6 | 2026-09-14 |
| **One game exe: `AoWz.exe`.** `AoWzCompat.exe` is retired: deleted, `zigexe.EXES == [GAME_EXE]`, lockstep checks removed, and the installer's `[InstallDelete]` clears old copies. Its one differing byte (`0x3BB7C`) was the city Upgrade relation display (+5 against the engine's +15), not an MP build number. The root `AoWCompat.exe` is GOG's Windows-shim copy of `AoW.exe` (compatibility layers are keyed by path). From 2026-10-15 the installer writes GOG's layers (`NT4SP5 DISABLEDWM HIGHDPIAWARE`) for `AoWz.exe`, never overwriting a player's own. | `12-re-toolchain.md` §11.2 | 2026-10-15 |

---

## ⚠⚠ Booby traps — read before running any build script

| script | what happens |
|---|---|
| **`build_patch.py --apply`** | line 284 `shutil.copyfile(DPL, BACKUP)` **overwrites `Modding Resources/AoWEPACK_original_backup.dpl`** — the pristine vanilla reference — with the live patched DLL. It is the movement-predictor script; the feature is real, the backup line is not. |
| **`build_scroll_gfx.py`** | retyping `ITEMGFX.PFS` 316–319 breaks the image system wholesale — blank hero portrait, no spell icons. Applied, tested, **confirmed harmful in-game 2026-08-01**. |
| **`build_hero_attrpool.py --undo`** | refuses while anything calls into its slot. Undo order: `build_library_attrpool.py`, `build_attrpool_labels.py`, `build_ai_levelup_split.py`, `build_heroskill_keep.py`, `build_hero_turn1_upgrade.py`, then it. The last two `--undo`s remove their whole feature; to keep them without the pools, re-tune them to call `UsedSkillPoints` / `GetSkillPoints` again first. `build_heroskill_spend.py` and `build_levelup_costs.py --undo` wait for `build_library_attrpool.py --undo`. |
| **`build_herodlg_tall.py`** | superseded same-day by `build_herodlg_columns.py`, which now owns the dialog. Use `build_herodlg_columns.py --undo`. |
| **Wall HP** | never "restore" it to a ×2 — there are THREE independent tables, unified to 40 stone / 10 wood by owner ruling. |
| **`build_razediag.py --want-open`** | **test-map use only** — it sets `TAIGroupRazeControl`'s mode bit `0x04`, which makes the AI raze **everything** it stands on, cities of its own race included. It shipped live for two months undetected (`10-ai-and-structures.md` §3.6). ⚠ **A diagnostic that changes game behaviour needs a status row** — this one had none anywhere, which is exactly why nobody looked. Run `python build_razediag.py` (no args) before any playtest; all three levers must read `STOCK`. |
| **`build_pbem_leadersetup.py`** (PBEM turn-1 leader customisation, ✅ confirmed 2026-09-24, `07-ui.md` §10) | its `C_APPLY` **calls** `build_tierresearch_dll.py`'s `cave_day1` v2 routine and relies on `build_hero_turn1_upgrade.py`'s leader guard (guard 4): **undo this script before changing either**. `build_tierresearch_dll.py` has no `--undo`. Undoing `build_heroskill_race.py` empties the PBEM window's ability list (it reads that table); this script's dry run then says `chain: BROKEN`. ⚠ Never ship its `AoWEPACK.dpl` half without the exe half: the event queue stalls on every PBEM day 1. |
| **`build_spellcast_book_exe.py`** | **retired — it no longer owns its own cave**, so a dry run reports `MISMATCH cave @ 0060C0A8` **permanently, and that is the correct output**, not a broken state: `build_scroll_spellbook.py` rewrote `cave_bookfilter@0x0060C0A8` in place (130 → 344 B) and owns the live bytes. ⚠ Do not "repair" the mismatch by relaxing the check or re-deriving the cave — that destroys the scroll feature and the hero-tier exemption. `--apply` is safe by accident only: the verify gate aborts before writing (`:174`). Re-tune the filter in `build_scroll_spellbook.py`'s `_loop`. Full record: `06-unit-spellcasting.md` §"The cave's second owner". |

**Retired 2026-09-03:** the standing "never run `build_magebane.py --apply`" warning. That hazard was
real between 2026-08-26 and 2026-08-29 and was fixed by `ranged_tail()` (`build_magebane.py:207`),
which detects whether Shield's cave is present and chains into it. Re-applying is now safe in both
states. Re-running `build_assassin.py`, `build_ranged_slayers.py` or `build_invis_penalty.py`
keeps whatever exit jump is installed, so the Magebane chain survives (all three re-applied
2026-09-26; `build_magebane.py` still reported every chain link intact).

## ⚠ A third of the scripts cannot be reverted

**48 of 148 `build_*.py` have no `--undo` and no `--revert`**, and for several no `.pre-*` snapshot
survives either. Those features are **permanent in practice**. Several older docs promised a revert
path that does not exist.

Check before promising one:

```bash
grep -l -- '--undo\|--revert' "Modding Resources/build_scripts/build_X.py"
```

⚠ Not every `--revert` is surgical — `build_mapcursor_fix.py --revert` merely restores a snapshot,
which is as destructive as a manual copy. Read the implementation.

Notable scripts with **no** revert path: all six foundational unit-spellcasting scripts,
`build_razebattle_tower.py` (the largest feature), `build_combatlog_dll.py`, `build_copper_medal.py`,
`build_tierresearch_dll/exe.py`, and both `build_trueseeing.py` and `build_invis_penalty.py` — which
is the convention's own worked example for in-place cave rewriting, one-way at both ends.

---

## 🔨 Awaiting your in-game test

Everything below is written to a live binary and statically verified. **Nobody has played it.** Each
file carries the specific checklist for its own rows.

### Combat maths — `01-combat-maths.md`
- **Hero level-up pace** (`build_hero_levelup_pace.py`, 2026-12-16): the `HeroExperienceTable` at
  `0x558E84B4` drops its thresholds from 20/30/40/50/60/70 to **20/25/30/40/50/60** (level 30 at
  1105 XP, was 1330; a same-day first pass at 15/20/25/30/35/40 is superseded) and its per-turn
  trickle from 2 to **1**; player type 2 keeps its vanilla extra point. `build_heroskill_spend.py`'s
  XP-table guard moves with it. The table is below the pre table from level 6 up, so a saved hero
  whose XP already passes a new threshold gets the normal cache-lag level-up dialog. The 50 library
  heroes were re-spent under the two pools the same day (entries below). `01-combat-maths.md` §5.
- **Hero battle-XP share** (`build_hero_battle_xp.py`, 2026-12-16): each hero on a side that fought
  gains 25% of that side's gross battle XP per level of their own/inherent Leadership (0% at 0,
  25/50/75/100% at I–IV); no split between heroes, no 25% pool. The source is all allied units in
  the battle (including the hero); every hero on that side in the battle is paid. Paid at
  `TCombat.Finalize` after the fame settlement, added to the strategic hero's current XP (the
  2026-12-17 fix; the first build passed the share as the whole XP), additional (not siphoned);
  AI heroes included, both sides paid. Gross is two BSS dwords (no save-format
  change); the two hooks are the resume targets of `build_fame.py`'s battle caves. The Leadership
  card now says so (`Ability.pfs` record 56, `build_pfs_typos.py`). `01-combat-maths.md` §5, "Hero
  battle-XP share".
- **Heroes have two point pools** (`build_hero_attrpool.py`, `build_ai_levelup_split.py`,
  `build_attrpool_labels.py`; 2026-12-16): 10 skill points (abilities) and 10 attribute points
  (ATK/DEF/DAM/RES/HP/MV) a level, prices kept, both derived from what the hero owns, so no save or
  `.ahl` format change. The AI spends each pool separately (stats by weight, abilities by rating ×
  race tier); the level-up dialog, leader setup and the editor's hero properties show the attribute
  figure; the day-1 offer (`build_hero_turn1_upgrade.py` v5) opens for either pool, and a kept offer
  (`build_heroskill_keep.py`) survives a stats-only level-up. `AoWz.exe`'s `.hcol` has no free bytes
  left. `01-combat-maths.md` §5, "Two pools"; `07-ui.md` §2.8d.
- **The level-up dialog's two-pool layout** (owner's design, 2026-12-17; `build_herodlg_columns.py`
  form + `build_attrpool_labels.py` text): "Skill Points c/o" in the stonework bar that read "Assign
  Skill Points"; "Attribute Points a/b" in a matching bar, the third of five slots in the header row
  (Remove, Add, it, Done, Cancel); "N experience points to next level" under "<hero> made a level!",
  none from level 30. "Points left to spend" and the old figure are gone. `07-ui.md` §2.8d.
- **The hero library re-spent under the two pools** (`build_library_attrpool.py`, DATA edit,
  2026-12-16): levels lowered by `min(skill, attr) // 10` (170 → 128), the rest spent on stats in
  turn and on abilities in the AI's order; 904 skill + 1288 attribute → 0 + 16 unspent; file 8670 →
  8960 bytes, `Ziggurat release/User/` in lockstep, snapshot `backups/Ziggurat Heroes.ahl.pre-attrpool`.
  `01-combat-maths.md` §5, "Re-spent under the two pools".
- **A hero holding unspent skill points is offered them** (`build_hero_turn1_upgrade.py`) —
  🔨 APPLIED, UNTESTED (2026-09-22, v2). ⭐⭐ The defect is **not** the day-1 confiscation: it is that
  a level **set** in the editor can never open the spend UI. `THero.SetLevel @0x55787750` writes XP
  and the level cache together, and `ValidateHeroUpgrade @0x55787D54` fires only on a **lag**
  (`cache < GetLevel()`), so an authored level-8 leader sits on 44/90 unspent points forever —
  measured live. v2 retargets `call ValidateHeroUpgrade` at `THero.NewTurn 0x55787FE7` to
  `C_TURN1 0x5584B000` (46 B, PIC), which creates the lag when `GetSkillPoints() > 0` and tail-calls
  the original; `0x55786CB3` is nop-ed so vanilla's confiscation stays disarmed. ⚠⚠ The cache is
  **persisted** — the `GetLevel() >= cache` guard is what stops an unrestored decrement writing a
  permanent 10-point budget loss into the save. ⚠⚠ **v1 hooked `NewDay`'s day-1 block and never
  fired**, passing every static check: *three guards passing is not evidence the code ran*. §5 of
  `01-combat-maths.md` holds the mechanism, the guards, the live-instrument recipe and the checklist.
  **v3 (2026-09-24)**: a fourth guard skips the lag for a PBEM human player's leader on day 1 — that
  leader gets the turn-1 leader window instead (`07-ui.md` §10.6); `C_TURN1` 46 → 129 B, span grown to
  `0x5584B000..0x5584B0FF`, re-tuned in place. **v4 (2026-10-04)**: day 1 only (guard 0 tests
  `[map+0x174] == 1`); v3 re-offered every turn while points were unspent. 140 B.
- **Walls have DEF 0 in manual combat, as in auto-resolve** (`build_walldef0.py`, AoWTCPCK
  immediate `0x405AD8`, −4 → 0) — 2026-10-18. Gates share the getter; the combat log follows. §4.
- HP ceiling 120 → 100 (four places that must move together) — 2026-08-31
- Morale moves Attack and Resistance alike, −4 / −2 / 0 / +1 / +2 by band from Terrible to High, for units and heroes (`build_morale_scale.py` for the tables and the unit rungs, `build_morale_hero_atk.py` for the hero Attack cave; the two Attack copies are kept in step by hand) — re-scaled 2026-08-26, hero Attack 2026-08-27, both re-tuned 2026-12-13, when the Cause Fear, Holy Fear and Panicked descriptions (`build_pfs_typos.py`) and the unit window's Morale tooltip (`build_morale_tooltip.py`) moved with the figures. Okay morale is neutral; ceilings apply after the bonus. §4.
- Flyers lose morale underground (−5 Caverns / −10 Depths / −15 Abyss, units only, Cave Crawling and Night Vision exempt) — 2026-09-27; Night Vision 2026-10-21
- Auto-resolve ends after round 200; the attackers retreat (`build_autocombat_roundcap.py`) — 2026-09-27
- **Ranks in auto-combat** (`build_autocombat_ranks.py` + `_ai`, 2026-12-10): heroes, shooters and spellcasters start in the back rank and step forward for the rest of the battle when they melee or touch; each round a side's front line engages enemy front-rank melee units whose movement points fit in its own front rank's total, and engaged units may only melee the front rank (flyers neither engage nor are engaged); the window's log prints "steps forward to fight" and "front line breaks"; the AI's battle estimate follows. §15.
- **The auto-combat window shows the Burning ticks the battle rolled** (`build_replay_turnseed.py`,
  2026-10-27, vanilla bug): the window re-ran each turn start and re-rolled Burning, so units died
  there, kept acting and ended alive. Each turn-start action now keeps the battle's seed. §14.
- **No "Invalid AoWHSMap.Random use" in manual-battle replays** (`build_replay_turnseed.py`,
  2026-11-05): Panic recovery, the three auras and Stone Gaze drew a synced anchor per roll, which
  the replay re-ran unsynchronised. One anchor per manual turn start, recorded; the five roll raw. §14.
- Map-fire dead-code fix (was ~4× too weak) — 2026-08-26
- Burning / Decay / Turn-Undead-AI damage gap-fix — 2026-08-26
- Shield — ranged-only scope, magnitude −5 — 2026-08-27
- Shield — auto-resolve 75 % probabilistic rule — 2026-08-27
- **Hero library skill points spent down** (`build_heroskill_spend.py`, DATA edit — no binary
  patched) — 2026-09-08. All 50 heroes in `User/Ziggurat Heroes.ahl` carried unspent points (589
  total, up to 26 each); each hero's level was dropped by `left // 10` (both tag `0x16` and tag
  `0x18` written) and the residue spent on HP/ATK by the "alternate HP/ATK" rule. **589 → 3
  unspent**, file 8620 → 8662 bytes, `Ziggurat release/User/` written in lockstep. Surgical
  `--undo`; snapshot `backups\Ziggurat Heroes.ahl.pre-heroskill`. §5 of `01-combat-maths.md` now
  holds the price list, the `level*10+10` budget and its three sites, the live
  `HeroExperienceTable`, and the `.ahl` format. **In-game checklist:**
  0. **Launch `AoWz.exe`, quit, then `md5sum "Ziggurat/User/Ziggurat Heroes.ahl"`.** If it is no longer
     `ba6600c5c56eaf616c8c140f98cb36ff`, `WriteUserLibraries` re-serialised it in the engine's own
     layout — expected, not corruption. Re-run the script with no args: `state: installed` means the
     values survived and only the layout moved; `partial` means something changed the values.
  1. **Open a hero-recruitment screen** (or the editor's hero library) — no "not all skill points
     assigned" nag on any of the 50, and no error on load.
  2. Recruit **Borak the Brute** or **Forok the Bloated** (3 → 1; seven heroes drop two levels, but
     these two end lowest and are the only ones whose XP field is now 0, which is the one path
     `THero.ReadWrite`'s legacy fixup at `0x55788A48` takes) and confirm the level, XP-to-next-level
     and stat card all agree.
  3. Recruit **Acara the Spider**, **Atam the Righteous** or **Gorthak the Black** — these three are
     *meant* to show exactly **1** unspent point.
  4. Check a **Spell Casting** hero (Vn'nih the Odd, Meridon the Wise, Jiswyn Treesong) — the
     20-per-level price is the single biggest term in the sum; if their level looks wrong, the cost
     model is wrong.
  5. Level one up in-game and confirm the new point is spendable and the budget advances by 10.
  6. Save and reload a game containing a recruited library hero — stats and level must survive.
  ⚠ Nothing may be running when it is applied: the game and the editor rewrite this file on exit.
- **The Firmament is exempt from the underground ranged malus** (`build_firmament_rangedmalus.py`)
  — 🔨 APPLIED, UNTESTED (2026-09-24). The −4 ranged ATK without Night Vision fired on every level
  ≠ 0, the Firmament included. The fix is 4 bytes in the unowned cave `0x5580C240`: at
  `0x5580C27F`, `cmp al,0 / je` → `test al,al / jp`, so the malus applies on levels 1, 2 and 4 (the Abyss: `100`, odd parity).
  Surgical `--undo`. Checklist: `01-combat-maths.md`, "The malus skips the Firmament".
- **Units see 3 hexes further on the Firmament** (`build_firmament_vision.py`) — 🔨 APPLIED,
  UNTESTED (2026-09-26). Hook on `VisibilityRange`'s exit `0x55780F79` (6 B) → cave `0x5584F400`
  (26 B): level 3 → sight +3 after any halving, clamped to 15 (the army's sight nibble). True
  Seeing holders get it on true sight too. Surgical `--undo`. Checklist: `11-engine-internals.md`,
  "+3 sight on the Firmament".
- **Breath and Flame Throwing aim each strike at its own hex** (`build_breath_line.py`, 2026-09-24;
  drawn sweep 2026-10-22). Each damaging strike's obstruction line runs to the hex it damages, not
  along the spray angle, so corridors no longer eat strikes. The flame is drawn on vanilla's sweep,
  cut at the first obstacle or the blocking distance. Hooks `0x40D5F1`/`0x40F0B1` → caves
  `0x439400`/`0x4394E0` (AoWTCPCK). Surgical `--undo`. `01-combat-maths.md`, "Breath and Flame
  Throwing aim each strike at its own hex".
- **The AI hero level-up offers a stat whenever it can afford it** (`build_ai_levelup_gates.py`,
  2026-09-24) — retired 2026-12-16: `build_ai_levelup_split.py` retargets `ExecuteUpgradeHeroAI`'s
  only call, so the gates are dead code, left applied. `01-combat-maths.md` §5.

### Abilities — `02-abilities-modded.md`, `03-abilities-added.md`
- **A flying or floating carrier's passengers are unharmed by Holy Ground, Unholy Ground and
  Poison Plants** (2026-12-15; `build_transport_hazards.py`): each unit's own Flying was all the
  gate read, so a flying carrier's cargo burned and the floating Aether Barge with it, although the
  engine moves a stack as its carrier. The gate at the six sites (three damage passes, three
  `CanDoDamage`) now also asks whether the stack's carrier flies or floats; the carrier and its
  whole stack are skipped, routed through and may be warped in. Walking, tunnelling, swimming and
  sailing carriers and a floating unit that is not the carrier are unchanged. `02-abilities-modded.md`,
  "Transport — a flying or floating carrier's passengers".
- **Ritualist speeds altars** (`0xAF`, 2026-11-21; `build_ritualist_altars.py`, card in
  `build_pfs_typos.py`): each day an altar is recharging with at least 2 days left, one 50 % roll
  (P1) to advance it 2 days instead of 1, while the army standing on it belongs to its owner and holds
  a Ritualist. All six altars; hook `0x557CF1F4` in `TAltar.NewDay`, cave `0x558E6400`. Replaces
  AoWx's Dispel-on-altar rule. The live draw in a day pass is unseen. `03-abilities-added.md`,
  "Ritualist speeds altars".
- **Thunderstrike** (`0x21`, 2026-11-20; `build_thunderstrike.py`, `_tc.py`, `_pfs.py`, `_units.py`):
  13/10 lightning at 12 hexes, drawn at the target with the map Lightning Storm's bolt and sound;
  lands on the aimed hex 10 %, each neighbour 7 %, each hex two away 4 % (the chances shown while
  aiming), half damage to every unit around where it lands. Auto-combat: a 10/7/4 % check ladder
  over the battle's units. Storm Priest and Air Elemental at Gold, Druid at base, Djinn heroic
  option 3. `03-abilities-added.md`, "Thunderstrike".
- **Vision re-graded per unit type** (2026-11-05, `build_vision_levels.py`, data only): mundane
  vision flat at every rank (cavalry II–IV, ships III–VI, eagles and the Balloon VII), magical vision
  +1 per medal (clerics, Leshy, Leprechaun; not priests or shamans), and a heroic scout option of
  Vision base + 3, ATK +1, MV +4 on ten scouts. `02-abilities-modded.md`, Vision, "Unit levels".
- **Charge +8 damage, hero price 6** (2026-11-05; was +5 and 4): immediates in
  `build_buff_regrade.py`, card text `build_pfs_typos.py` rec 121, price `build_levelup_costs.py`
  (`Ability.pfs` rec 121 tag 6). Library hero Caspar the Pious, who bought Charge, is refunded one
  bought ATK by the same script. `02-abilities-modded.md`, "Charge +8".
- **Paths of Life and Decay leave lava alone** (2026-10-22, `build_chasm_sky_spellguard.py`
  re-tune): no Path turns lava into anything now. `09-terrain-movement.md`, after the Path of Frost
  lava fix.
- **Path of Sand does nothing on the cave levels** (2026-10-22, `build_path_sand.py` re-tune):
  Caverns, Depths and the Abyss are excluded; the surface and the Firmament keep it.
  `03-abilities-added.md`, "Path of Sand".
- **The Commanded Undead ankh shows on the manual-combat battlefield** (2026-10-22,
  `build_ankh_battlefield.py`): the battlefield draws status icons from a fixed id list, not
  `ShowEx`; `0x89` is now on it. A new status icon needs both. `02-abilities-modded.md` B9.
- **Shield no longer crashes auto-resolve** (2026-10-22, `build_shield.py`): its ranged cave told
  manual from auto by instance size, which `build_combatunit_slot.py` had changed the day before.
  It now identifies `TFastCombatUnit` by its VMT, and the 75 % roll works again.
  `01-combat-maths.md` §S2.
- **Units that join the winner in combat go to the next hex when its stack is full**
  (`build_overflow_army.py`, 2026-10-21): vanilla made them a second army on the winner's hex, which
  was wiped out the next turn if the winner could not move off. `02-abilities-modded.md`,
  "Side-switched units and a full winning stack".
- **High Prayer's blessing and the Blood Shrine's Bloodlust reach a unit's stats at once**
  (`build_blessing_cache.py`, 2026-10-21): three direct `Expand` calls (`0x557F7E0E`, `0x557F7EF1`,
  `0x557E2CB3`) now call `TUnit.Changed`, as `build_debuffcache.py` does for Web and Entangle.
  `02-abilities-modded.md`, "Three more sites".
- **Direct HP and Movement from XP slowed one more step** (2026-12-17, owner): HP + XP ÷ (tier + 2)
  and MV + XP ÷ (2 × (tier + 2)), whole numbers only, so +1 HP per 3/4/5/6 XP and +1 MV per
  6/8/10/12 XP at unit level 1–4 (was 2/3/4/5 and 4/6/8/10). The per-medal bonus and the HP cap
  are unchanged. `build_medal_hpmv.py` v5, four bytes in the cave pair at `0x5580BE00`;
  `--emulate` added (12,060 runs against the formula). Launch test only.
  `01-combat-maths.md`, "Direct HP and Movement from XP".
- **Heroic medal + heroic choices** (2026-10-20): Heroic at tier×30, bluish-violet, ATK +4 DEF +2
  DAM +3 RES +4 HP +10 MV +4 in place of gold's (`build_copper_medal.py` `HEROIC`;
  `build_heroicchoice.py` `HEROIC_TOTALS`, added over gold's figures read live; not a rank —
  "heroic" is `GetNextRankExperience == 0`). A
  heroic unit takes one of its type's ≤3 options (≤3 abilities + 6 stat deltas each), authored on
  the editor's Heroic 1–3 tabs; human: a reopenable logbook event + a cloned `TPartyJoinDlg`; AI: a
  P1 synced draw. `build_heroicchoice_data.py` + `build_deved_heroicchoice.py` +
  `build_heroicchoice.py` (DLL + exe, never one half alone). The window shows one column per
  option (ability rows, stat icons + numbers) since 2026-11-01; the grant is unproven in game.
  Option 1 of every Spell Casting unit = its level + 1 (`build_heroic_spellcasting.py`, data only).
  The other options: `build_heroic_options.py`, data only; Humans and Azracs applied 2026-10-30,
  Lizardmen and Undead 2026-12-10, every other empty slot 2026-12-11 (8 left on machines without Strike).
  **Rebalanced against the ratings** (`14-ability-ratings.md`; the owner's review from 2026-12-12):
  `build_heroic_rebalance.py`, data only, rewrites filled slots behind a content guard, with a
  byte-exact `--undo`; Goblins and Undead 2026-12-13 (12 and 17 options), and ten single options
  of other types that evening for the Skirmisher ruling. **The Humans 2026-12-17**, at his word on
  **the band** (3.0–5.5, a type's three within about 2.5; a stat delta off before an ability; a
  signature two-ability option to 6.0) and on **Channeling beside the Spell Casting progression**:
  18 of his own 30 options change, 12 stay; drafted by two subagents against a brief and a checker
  and checked by the session; seven BEFORE owners the editor had saved are kept as bytes so the
  undo is byte-exact. Launch-tested only (one of eleven test launches did not reach the main
  window, cause unknown). Design standard:
  `13-heroic-options-standard.md` (Shield baseline only, weapon fit, no Lucky for undead: 2026-12-10; the band: 2026-12-17). **Gold-medal abilities** (tag `0x1F`):
  `build_gold_medals.py`, data only, race by race; Lizardmen and Undead 2026-12-10.
  **Base-set abilities** (tag `0x19`): `build_base_abilities.py`, the same kind of writer for the
  base owner, content-guarded; Fairy Dragon Lucky 2026-12-13.
  **The Always set is gone** (owner, 2026-12-15: "guaranteed progression stops at gold"; from
  2026-10-20 every heroic unit also gained the next level of each multi-level ability that rises on
  its ranks, Spell Casting excepted): `build_heroic_always_off.py`, data only, took 87 sets off
  `Unitres.pfs` and 41 Marksmanship options down one level, worth the same (undo byte-exact); the
  grant left `build_heroicchoice.py`, the editor's Always tab `build_deved_heroicchoice.py`, and
  `build_heroic_progressions.py` is retired. Launch-tested only.
  **The generator's input** (2026-12-15): `build_scripts/heroic_units.py`, the unit descriptions —
  a family, up to two roles and theme words for each of the 179 types, with the review sheets in
  their order; written by the session for the owner to correct, `--check` holds the table to the
  live `Unitres.pfs`. His rulings for the generator so far (the Marksmanship progression is one
  option; martial/rogue/magic; no Dispel Magic or Leadership progressions; family templates):
  `13-heroic-options-standard.md`, "The generator".
  `03-abilities-added.md`, "Heroic medal and heroic choices"; `13-heroic-options-standard.md`.
- **Evoker / Conjurer / Enchanter / Ritualist cards say 40 %** (2026-10-20): `Ability.pfs` records
  182–185 read "Cuts 40% off the cost of …", matching `build_caster_cost.py`'s ×0.6.
  `build_pfs_typos.py`.
- **Reforming Flesh heals +4 HP per round** (2026-10-23, was +5): `build_reformingflesh.py` `HEAL`,
  the `add edx` imm8 at `0x5582609D`; card `Ability.pfs` 187 in `build_pfs_typos.py`.
- **Reforming Flesh heals fully after each battle, after world-map damage and at turn start; Cursed
  stops it** (2026-10-30, `build_reformingflesh.py` v5; cards 187 and Cursed 103 in
  `build_pfs_typos.py`) — `03-abilities-added.md`, "Reforming Flesh outside combat".
- **Shoot Bane Javelin** (`0xBE`): a 14/11 javelin, 1 shot, long range, physical and death damage,
  the black-javelin sprite and Shoot Bolt's sounds; Ranged column at level-up, 0 % for every race.
  The Orc Shredder Bolt carries it in place of Shoot Bolt. `build_banejavelin.py` (`AoWEPACK.dpl` +
  `AoWTCPCK.dpl`) + `build_banejavelin_pfs.py` + `build_shredderbolt_banejavelin.py` (Unitres),
  applied 2026-10-19. The section also holds the id census for any new
  ranged ability (`re_tools/idladder.py`) and the `Ability.pfs` tag-8 image-list format.
  Flies at Shoot Bolt's speed since 2026-10-21: hook S at the projectile-step switch `0x429FC1`,
  which the first census missed (`idladder.py` decodes that head since 2026-10-22).
- **Hurl Flaming Skull** (`0xBF`): Hurl Boulder's lob at 8/11, long range, with physical, fire, death and
  wall damage, flying the cut ability's own sprite (`Combat.ILB` 116); Ranged column, 0 % for every
  race; no unit carries it yet. ⭐ Wall damage needed four id-keyed hooks besides the type bit —
  breacher status is per unit by id, and manual combat damages walls through a map-field message
  priced off Hurl Boulder's id. `build_flamingskull.py` + `build_flamingskull_pfs.py`, applied
  2026-10-19. `03-abilities-added.md`, "Hurl Flaming Skull".
- **Skirmisher** (`0xC4`): an attack costs 12 movement points instead of the turn, once per round;
  manual combat. Moves kept at the two zeroing sites, three gates on a per-round mark in the new
  combat-unit slot (`build_combatunit_slot.py`). `build_skirmisher.py` + `_pfs`, applied 2026-10-21.
  `03-abilities-added.md`, "Skirmisher".
- **Searing Aura** (`0xC5`): at the holder's turn start every enemy within 2 hexes rolls Fire Strike's
  ignite roll; the ability's own NewCombatTurn, no hook site. `build_searingaura.py` + `_pfs`,
  applied 2026-10-21. `03-abilities-added.md`, "Searing Aura".
- **Mirror Image** (`0xC6`): multi-level I–XX, 4 points a level; each image makes one strike or
  shot miss and vanishes; the images return every battle and show as half-transparent copies in
  manual combat (Show wrapped, ILPACK's own blend). `build_mirrorimage.py` + `_pfs`, applied
  2026-10-21. `03-abilities-added.md`, "Mirror Image".
- **Mental Discipline** (`0xC7`): Charm, Seduce, Dominate, Possess and Turn Undead cannot target
  it (one hook in the shared `TTouchAbility.CanTouch`; the Turn Undead spell treats it as living);
  no fear effect (Fearless covers that). `build_mentaldiscipline.py` + `_pfs`, applied
  2026-10-22. `03-abilities-added.md`, "Mental Discipline".
- **Rime Aura** (`0xC8`): Searing Aura's cold twin — at the holder's turn start every enemy within
  2 hexes rolls Cold Strike's roll (Frozen). `build_rimeaura.py` + `_pfs`, applied 2026-10-22;
  `03-abilities-added.md`, "Rime Aura".
- **Lucky** (`0xC9`): once per battle, damage that would kill it leaves it at 1 HP — one clamp in
  `TCombatObject.ExecuteDamage`, both combat systems, every damage source; slot byte 3.
  `build_lucky.py` + `_pfs`, applied 2026-10-22. `03-abilities-added.md`, "Lucky".
- **Smoky Haze** (`0xCA`): the poison twin of Searing Aura and Rime Aura — at the holder's turn
  start every enemy within 2 hexes rolls Poison Strike's roll (Poisoned). `build_smokyhaze.py` +
  `_pfs`, applied 2026-10-22. `03-abilities-added.md`, "Smoky Haze".
- **Stone Gaze** (`0xCB`, status Petrified `0xCC`): at an enemy's turn start, a facing enemy
  within 6 hexes (mutual 120° arcs; auto-resolve: melee reach) may be petrified for the battle —
  stunned, +8 DEF, dead for the result; winners' statues revert, losers' die; Dispel Magic and
  Remedy remove it; drawn beige-grey through Mirror Image's draw hooks. Basilisk, Cockatrice
  Hussar (both in place of Doom Gaze) and Beholder. `build_stonegaze.py` + `_pfs` + `_holders`,
  applied 2026-10-22; LADDERs `0xCD`. `03-abilities-added.md`, "Stone Gaze".
- **Thaumaturgy** (`0xCD`): multi-level I–VIII, 6 points a level; Hero Offers 25 % Elves, Dark Elves, High Men and
  Undead, 10 % the rest. Each level adds 1 to
  the attack of every special effect the holder inflicts — strike and missile effects, fear,
  Entangle Strike, touch attacks, spells' own rolls, the auras, Static Shield, Stone Gaze. Done as a
  momentary RES penalty on the target: the RES getters' VMT cells subtract a BSS byte that each roll
  site sets for its one read. ⚠ Eight sites sit inside other features' caves (`thaum_chain.py`);
  those scripts refuse `--undo` or a re-tune until `build_thaumaturgy.py` is undone.
  `build_thaumaturgy.py` + `_pfs`, applied 2026-11-01; LADDERs `0xCE`. Holders (2026-11-02,
  `build_thaumaturgy_holders.py`): II for the Beholder, Spider Queen, the four Shamans, Elf Druidess,
  Frost Queen and Leshy; the Charlatan I/II/III on its medals and IV heroic. `03-abilities-added.md`,
  "Thaumaturgy".
- **Channeling** (`0xCE`): multi-level I–IV, 4 points a level; +10 casting points a level on a unit
  with Spell Casting (a call in `GetCastingPointsMax`, clamped to 127). Hero Offers 10 %, High Men
  and Undead 25 %, Elves and Dark Elves 60 %; Magic column; no holders. `build_channeling.py` +
  `_pfs`, applied 2026-12-13; LADDERs `0xD0`. The first multi-level ability above `0xCD` (its data
  tag `0x100` is written wide). `03-abilities-added.md`, "Channeling".
- **Dread Aura** (`0xCF`): at the holder's turn start every enemy within 3 hexes may panic for the
  battle, 8 vs RES adjacent, 6 at 2 hexes, 4 at 3 (auto-resolve: melee reach at 8); Panicked and
  Fearless enemies skipped; Thaumaturgy's tenth `thaum_chain.py` site. Shadow, Undead Reaper, Black
  Dragon, Minotaur. Cost 12 (placeholder), Melee column, 0 % offers. ⚠ Calls Cause Fear's log entry:
  undo it before `build_combatlog_strikes.py`. `build_dreadaura.py` + `_pfs` + `_holders`, applied
  2026-12-13. `03-abilities-added.md`, "Dread Aura".
- **Horror Shriek** (`0xD0`): a breath with no damage; each unit in the cone may panic for the
  battle, 15 vs RES; Fearless units, machines, structures and its own holders are immune;
  Thaumaturgy's eleventh `thaum_chain.py` site. Cost 8, Ranged column, 0 % offers, Undead 25 %; no
  holders yet. ⚠ Calls Cause Fear's log entry: undo it before `build_combatlog_strikes.py`, and
  undo `build_thaumaturgy.py` first. `build_horrorshriek.py` + `_pfs`, applied 2026-12-13; LADDERs
  `0xD1`. Its cone shows a faint ripple (`build_horrorshriek_fx.py`, `Images/TCombat/Objects/Shriek.ILB`,
  2026-12-16); undo the record before the art. `03-abilities-added.md`, "Horror Shriek".
- **Ideas kept for later, not built** (owner 2026-12-13): Pathfinder, Knockback, Reanimation; plus
  **Soul Guide** (Life/Air enchantment, owner 2026-12-17, design pending). `03-abilities-added.md`,
  "Ideas recorded for later".
- **Void Sickness** (`0x66`–`0x68`, one ability per turn left): −3 maximum HP and −3 maximum
  movement a level (never below 1 HP or 5 MV), each level 3 of the owner's turns, at most 10 (a new
  level at 10 replaces the oldest); current HP and MV untouched. Every unit Warp Party or Town Gate
  moves gains a level; a damage action's effect bit `0x8000` lands one in battle. Status, offered
  nowhere. ⚠ Its HP/MV wrappers hold `build_heroicchoice.py`'s and `build_haste_moves.py`'s VMT
  cells: undo it before either. `build_voidsickness.py` + `_pfs` + two Spells.pfs card rows in
  `build_pfs_typos.py`, applied 2026-11-02 (HP/MV v2 the same day). `03-abilities-added.md`, "Void
  Sickness".
- **Eldritch Strike** (`0x69`): a melee strike that lands adds a Void Sickness level unless resisted
  against attack 10; Thaumaturgy raises it (eighth `thaum_chain.py` site), Magic Immunity blocks.
  Cost 16, Melee column, Hero Offers 10 % Dark Elves and High Men. Nordic Glow, Leprechaun,
  Incarnate, Wraith; five Zig.ail weapons; the Charlatan's option 3 and the Valkyrie's option 1.
  `build_eldritch.py` + `_pfs` + `_holders` + `build_zigail_eldritch.py`, applied 2026-11-02;
  `--undo` order: Thaumaturgy, then Eldritch Strike, then Void Sickness. `03-abilities-added.md`,
  "Eldritch Strike".
- **Mentor** (`0x86`): a unit holds it while at 200 XP; clicked on the world map it opens Healing's
  picker on its party and gives the chosen unit (no hero, below 200) 30 XP for 40 XP, losing
  Mentor until it reaches 200 again; no movement cost since 2026-11-06. A flagged `THealingTE` carries the lesson.
  Mask 0, human-only. `build_mentor.py` + `_pfs`, applied 2026-11-05. `03-abilities-added.md`,
  "Mentor".
- **How invisible and Mistform units look**: an Invisibility unit dips to 40 % opacity for 1.2 s
  every 5 s, out of step with the others; a Mistform unit is drawn at 70 % opacity, 40 % of the way
  to a pale cloudy white. Manual combat and the world-map army figure; tuning constants at the top
  of `build_unit_vfx.py` (applied 2026-10-29; the combat half rides on Mirror Image's draw hooks).
  ⭐ 91 % of unit sprites are `TRLESprite08`, which ILPACK cannot draw transparent, blended or
  tinted. `02-abilities-modded.md`, "How invisible and Mistform units look".
- **Mirror Image copies and Stone Gaze statues on 8-bit sprites** (fixed 2026-10-29): both now
  draw through `build_unit_vfx.py`'s `vfx_core` (pinned `0x0044C800`, with a colour map for the
  statue tint). Before, 8-bit units' copies drew nothing and their statues drew untinted.
  `build_mirrorimage.py`'s dispatch + `build_stonegaze.py`'s pinned colour table; no undo order.
  `03-abilities-added.md`, "Mirror Image" and "Stone Gaze".
- **Rally** (`0xC2`, status Rallied `0xC3`): fires when clicked, no targeting (the no-target spell
  precedent: `AbRangedTC` at the user's own hex), spends the action; every ally within 6 hexes
  rolls 50 % to lose Panicked and gains +30 morale for the battle. Both AIs follow one rule (panic
  in range; else morale only when enemies are near and cannot panic). `build_rally.py` (three
  modules) + `build_rally_pfs.py`, applied 2026-10-21; LADDERs `0xC4`. **v2 (applied 2026-12-13):
  once per battle and per unit** — a mark bit in the combat-unit slot, read by three gates.
  `03-abilities-added.md`, "Rally".
- **Extra Shots** (`0xC1`): each missile shot has a 25 % chance to grant another, and an extra shot
  rolls again. Auto-resolve shot loop (P2 raw, one draw per shot) and manual combat's
  `NextStrike` (P1 synced); Ranged column, 0 % for every race. `build_extrashots.py` +
  `build_extrashots_pfs.py`, applied 2026-10-21; LADDERs `0xC2`. `03-abilities-added.md`,
  "Extra Shots".
- **Wheeled** (`0xC0`): a road hex costs 2 movement points instead of 3, in the one table builder
  the game, the path preview and both AIs read; no stacking with Enchanted Roads (owner). Wayfaring
  column, 0 % for every race; the owner assigns the units in the editor. `build_wheeled.py` (hook
  `0x5577FE13`, registration `0x557BCD81`) + `build_wheeled_pfs.py`, applied 2026-10-19;
  LADDERs `0xC1`. `03-abilities-added.md`, "Wheeled".
- **Razor Plate** (`0xBD`): every melee strike that lands on the unit costs the striker d5 physical
  damage — attack, retaliation, Round Attack, free swing, touch swing (Physical Protection halves,
  Immunity cancels, Embrittled ×1.5 as Embrittle itself). Flinch and blood, a combat-log line, the replay number and
  the AI's melee estimate all include it. Melee rounds now end when either combatant falls; ⚠ a unit
  dying in manual combat has its HS freed on the spot. `build_razorplate.py` (`AoWEPACK.dpl` +
  `AoWTCPCK.dpl`) + `build_razorplate_pfs.py`, applied 2026-10-09, v2 2026-10-10.
  Four `Zig.ail` items carry it (`build_zigail_razorplate.py`, 2026-10-10): Blacksteel
  Shield, Scale Mail, Sandworm Scales, Vine Shield. `03-abilities-added.md`, "Razor Plate".
- **Mantle of Gloom (was Trail of Darkness)** — 🔨 APPLIED, UNTESTED (2026-09-26): hexes within 6 of an
  enemy Trail of Darkness army cost double sight (fog only, not exploration); the aura follows the
  unit via a fog rebuild per step; the trail un-explores radius 6. **v5 (APPLIED, UNTESTED
  2026-09-26): True Seeing ignores the gloom out to its true-sight range.** `build_los_terrain.py` v5; name
  in `build_resstr_names.py`, card text `Ability.pfs` rec 36 in `build_pfs_typos.py`.
  Checklist: `02-abilities-modded.md`, "Mantle of Gloom (was Trail of Darkness)".
  **Fixed 2026-10-31 (v7): a battle against a Mantle unit no longer leaves fog blotches and
  unselectable units** — the fog rebuild now reaches combat-party armies (`nohs`).
- **Monster Slaying reworked** — 🔨 APPLIED, UNTESTED (2026-09-26; melee +5 from 2026-09-28): vs Monsters +5 DAM / +5 DEF in
  melee, +2 DAM / +2 DEF at range (breath included), no ATK. DEF is −ATK on the Monster's strike,
  on every melee strike. Shared test `ms_test 0x5584F300`; `build_monster_slaying.py` hooks
  `StrikeDV`/`CalculateUnitStrikes`, and `build_assassin.py`/`build_ranged_slayers.py` generate the
  other three sites from `monsterslay.py`. Card text `Ability.pfs` rec 122. Checklist:
  `02-abilities-modded.md`, "Monster Slaying".
- **Wall Crushing damage = the unit's DAM** — 🔨 APPLIED (2026-09-27): the flat 12 is gone from
  the info card, AI estimates, auto-resolve and manual combat; ATK stays 12. Rams are DAM 2.
  `build_wallcrush_dam.py`; card text `Ability.pfs` rec 127 in `build_pfs_typos.py` (2026-12-13);
  `02-abilities-modded.md`, "Wall Crushing — damage is the unit's DAM".
- **Evil Turn Undead never seizes a Leader** — applied 2026-10-14: an evil caster cannot pick a
  Leader as its target (manual click, both AIs), and a seize that reaches one fails.
  `build_turnundead_evilcommand.py` (`cave_touch`, VMT `0x5571FF18`); `02-abilities-modded.md` §B.
- **Turn Undead (touch) damage = level × (caster's Resistance − target's), at least 2/4/6/8**, at
  most 127; its Resistance roll uses ×1/1.25/1.5/1.75 for levels I–IV; the card text is a summary
  that points to the manual, whose Reworked abilities entry gives the full rules — applied
  2026-11-05, emulated and launch-proved. `build_turnundead_resdiff.py` (rewrites
  `build_turnundead_res.py`'s damage cave in place; `build_turnundead_double.py` refuses while it
  is applied), `build_turnundead_resroll.py` re-tuned, card text in `build_pfs_typos.py`, manual
  `ABIL.reworked.6` (also in `manual_text.json`); `02-abilities-modded.md` §A, §A′.
- **Command abilities limited** — 🔨 APPLIED, UNTESTED (2026-09-25): seized units stay **Bound**
  (`0xBB`) to their commander and turn independent when it dies, is disbanded or changes sides
  (at once if in the same battle); a thrall won back by the player it was taken from (master killed
  in a battle it fights in, re-seized, dispelled) is that player's again, free — 2026-11-04, after
  a PBM desertion; the commander carries **Commanding N** (`0xBC`), −2 RES per thrall (−1 until 2026-11-05);
  the count and the RES penalty drop at once when a thrall dies, is disbanded or changes side
  (hook in `TAbstractUnit.SetPlayer`, 2026-11-16, PBEM report; until then only at the next turn start);
  Seduce/Charm/Dominate roll the commander's RES against the target's; Dispel Magic can take a
  thrall. `build_command_bond.py`, `build_command_resroll.py`, `build_command_bond_pfs.py`, rows in
  `build_pfs_typos.py`. Checklist: `02-abilities-modded.md`, "Command abilities — bound thralls".
- **The combat log says when a thrall breaks free** (`build_combatlog_breakfree.py`, 2026-11-27, after the Hamardis PBEM report): "With the death of his master, Giant is mentally liberated!" after its master's death line, in manual battles and replays. Called from `build_command_bond.py`'s `c_death` and `build_combatlog_replays.py`; `07-ui.md` §1.11.
- **Liberated `0x6E`** (`build_liberated.py`, `_pfs`, `_art`, 2026-11-27; auto-combat half fixed 2026-11-29): a thrall freed by its master's death carries a broken-chain status for the rest of the battle, drawn over it in manual combat (`build_ankh_battlefield.py`'s list) and in the auto-combat window and unit panel (a block in `TAbstractUnit.ShowEx`'s chain). Seen in a replay of the Hamardis battle. Icon redrawn 2026-12-10 (diagonal 3D chain, 30 × 26 px; it was 55 × 30). The last gap id below `0xCD`. `03-abilities-added.md`.
- **Liquid Body** (`0xBA`, `build_liquidbody.py` + `build_liquidbody_pfs.py`) — 🔨 APPLIED, UNTESTED
  (2026-09-25). Swimming + Physical Protection + can't be set Burning, as a plain passive for units
  (Water Elementals). Package-init registration proved by launching the exe. Caves `0x5584E200`–
  `0x5584E28F`. Checklist: `03-abilities-added.md`, "Liquid Body".
- **Seven Weakness abilities** — Fire, Cold, Lightning, Magic, Poison, Death, Holy (`0xB3`–`0xB9`;
  no Physical by ruling) — 🔨 APPLIED, UNTESTED (2026-09-25): `build_weakness.py` +
  `build_weakness_pfs.py`. ×1.5 damage (rounded up, cap 126) and −4 on the effect Resistance check;
  the matching Protection cancels it, Immunity wins. Editor-assignable (mask `0x027F`), never offered
  at level-up. AoWEPACK zone `0x5584DB00`–`0x5584DEFF`; ceiling LADDERs now `0xBA`. Checklist:
  `03-abilities-added.md`, "Weakness abilities".
- **An aura whose owner is missing no longer freezes its army** (`build_formation_guard.py`) — 🔨
  APPLIED, UNTESTED (2026-09-25). `TArmy.UpdateFormation` skips a unit whose ability `0x2E` owner is
  nil (hook `0x5578D0DE`, cave `0x5584D8C0`). Checklist: `02-abilities-modded.md`.
- **Dark Gift — lifesteal heal 4 → 3, both texts rewritten to the owner's sentence** 🔨 APPLIED,
  UNTESTED (2026-09-14): `build_lifesteal_roundattack.py` (`DG_HEAL=3`, cave `0x5580DC80` imm byte
  `0x5580DCB1`, in-place rewrite — `LS_HEAL` stays **4**, `0x76` is a different ability) and
  `build_pfs_typos.py` (`Spells.pfs` rec 87 tag 10, `Ability.pfs` rec 179 tag 5, both now
  "Gives a single unit Death Strike, +3 Dam, and +3 lifestealing."; "Life Stealing" since
  2026-12-17, `build_card_texts_2026_12_17.py`). DAM was already +3 at
  `0x557BB731` and was **not** touched. ⚠ Both rows' declared vanilla baseline was fiction — true
  vanilla is "…Death Strike and +1 to damage." for both, now `old[0]`. ⚠ `Ability.pfs` writes are
  **still blocked** by two unrelated hand-edited rows (rec 103, rec 61); the Dark Gift card text was
  already correct on disk, so nothing is outstanding here. ⚠ The lifesteal script's backup gate was
  `if not exists` and minted a `.pre-lsround` from an already-patched DLL; deleted, gate replaced
  with a positive pre-patch test. `02-abilities-modded.md`
- ⚠⚠ **Attacking a WALL with an Assassin or Magebane carrier crashed the game — fixed** 🔨 APPLIED,
  UNTESTED (2026-09-11): `combatunitguard.py` (new shared cave `0x55849000`, 98 B, entries
  `guard_unit` `0x55849000` / `guard_hero` `0x55849040`) + `build_assassin.py` +
  `build_magebane.py`, all in `AoWEPACK.dpl`. **`[combatobject+0x4C]` exists only on `TCombatUnit`;
  `TCombatWall` is a SIBLING and reuses those bytes as wall type + wall HP**, so a Ziggurat stone
  wall reads back as `0x00002802` — non-zero, so a `test eax,eax` nil guard passes it and the next
  dereference AVs (`EAccessViolation in VCL30.dpl at 00003A18`). ⚠⚠ **`System.@IsClass` is nil-safe
  but NOT garbage-safe** — entry `0x41303A14` (export RVA 14868) is `test eax,eax / je`, so nil
  returns False; there is simply no validity test on a *non-nil* pointer before `mov eax,[eax]`.
  ⚠ `0x41303A18` is the **loop body**, not the entry — it is the back-edge target of the `jne` at
  `0x41303A23`, hence both the reported fault address and the reason hooking this function's entry
  once died with runtime 216. The gate must be `IsClass(obj, TCombatUnit)` **before** the `+0x4C`
  read; the shared guard nil-checks as well so callers test one result, matching the house pattern.
  Five sites carried it (assassin `0x5580E0B7`/`0x5580E160`, magebane `0x558129F3`/`0x55812A23`/
  `0x55812A5D`); a full sweep of mod cave space cleared the other 20 `[reg+0x4C]` hits. Assassin
  gained `--undo-wallguard` (surgical, SHA-1-identical round trip) and a chain-guarded `--undo`;
  both scripts' snapshot gates were minting `.pre-*` files from already-patched DLLs and now
  require virgin hooks. Full record: `03-abilities-added.md`, Assassin section
- **Per-race hero level-up offer gate** — each ability now has a race-dependent chance of appearing
  in the Upgrades columns (Turn Undead: High Men / Dark Elf / Undead at 60 %, Human / Azrac / Elf /
  Halfling / Dwarf and raceless at 25 %, Lizardman / Frostling / Orc / Goblin 0 %; Elves see Archery
  and Forestry at 60 % each; **15.6–22.1** of 104 offered per level-up on average, table `040b2cb1`,
  baked). 🔨 APPLIED, UNTESTED (2026-09-09):
  `build_heroskill_race.py` on `Ziggurat/AoWz.exe` (6 B displaced at `cf_gate`, today
  `0x00623E53` — **it moves on every `build_herodlg_columns.py --apply`**, so never hard-code it;
  cave `0x00628000..0x0062A000`, 201 B code + a 16×256 table at `0x00629000`;
  snapshots in `backups\`; surgical `--undo`). Percentages live in **`heroskill_races.py`, which is
  the user's file to edit** — editing it changes nothing until `--apply` is re-run. ⭐ The project's
  first **P4 derived-hash** site (`rngstd.py`): no draw at all, so the offer set survives a dialog
  reopen, an Add/Remove and a save/reload, and every peer computes the same one. ⚠⚠ **COUPLED to
  `build_herodlg_columns.py`**, whose `--apply` regenerates the cave the hook lives inside — it is
  now taught to re-chain and prints `re-chained` / `not installed` every run, **and aborts before
  `save()` if the re-chain fails** rather than shipping an exe with the gate unlinked (2026-09-09).
  ⚠⚠ **`Ability.pfs`
  record id = ability id + 10**; joining them directly produced a wrong analysis that survived two
  reviews. ⚠ Fail open: an ability with no table line is ALWAYS offered, deliberately —
  ⚠ and since the top rung dropped to 60 that makes an **unknown** ability more likely to appear
  than any deliberately-marked racial signature. Still the right fail-open (the alternative is a new
  ability silently never appearing), but it is a new asymmetry
- **The offer table's editor — Ziggurat Manual, "Hero Offers" tab** — 🔨 BUILT (2026-09-09), **no
  binary patched**. 103 abilities × 12 races, one dropdown per cell at **0/10/25/60** (0/15/40/100
  until the first retune of 2026-09-10, then 0/10/30/100 until the second; the tiers are
  colour-ramped), hover + `Q W E
  R`, live per-race expected-offer count. `build_scripts/heroskill_races.json` is now the table
  **whenever it exists** (the `OFFERS` shorthand can hold only three values per ability, so it
  cannot express the grid); absent → shorthand as before, corrupt → raises rather than falling back.
  Seed with `heroskill_races.py --seed` (quantises 5→0, 15→10, 25/30/40→25, 100→60). ⚠⚠ **Moving a
  rung migrates the JSON by TIER IDENTITY, never by re-quantising** — `07-ui.md` §2.8a. ⚠⚠ **The top
  rung is 60, so nothing is guaranteed to anyone**: every race's deterministic floor is **0** and a
  High Man sees Turn Undead 60 % of level-ups, not every one. Expected offers now run **15.6–22.1**
  (mean 18.2, sd 3.1–3.5); ten of thirteen rows sit under 20, **not** a defect; `report()` prints
  `low` in a `vs 20-30` column and gates nothing. ⚠ Editing it changes nothing until
  `build_heroskill_race.py --apply` is re-run — the exes carry `040b2cb1`, the JSON's current table
  (`table=True`, verified 2026-10-10 after Razor Plate's 0 % row was added to `818757b6`). ⚠ Raceless (row 15) is not in the grid and is **derived** —
  the per-ability mean of the 12, quantised onto the ladder (17.0 expected). It was
  left at `TABLE_DEFAULT` = all 102 offered until 2026-09-09, invisibly, because `report()` skipped
  the row. ⭐ Its three staleness mitigations (DOM-as-model, a `built`/`now` fingerprint pair,
  defeating Chromium's `<select>` restore) answer the 2026-08-14 export-reopen trap —
  `12-re-toolchain.md` §14.4, detail in `07-ui.md` §2.8. The second toolbar figure is the ladder
  distribution `430/357/248/201`, not an "authored cells" count (100 was both the default and a
  ladder value, so setting a cell to 100 % counted down)
- **Ziggurat Manual build cache** — 🔨 BUILT (2026-09-10), **no binary patched**. Opening the
  Manual when nothing has changed no longer rebuilds it: **8.3 s cold, 0.43 s warm**. Keyed on the
  **content** of 107 declared inputs plus whatever the last build actually opened; `--force`
  rebuilds anyway. ⚠⚠ This re-opens the **2026-08-14 staleness hazard** the always-rebuild design
  existed to close, so **any doubt rebuilds** — no/corrupt/wrong-version sidecar, an unresolvable
  input tag, an unreadable input, a missing / truncated / altered HTML. The sidecar
  `Ziggurat Manual.html.build.json` stores **root-relative tags, never absolute paths** (profile
  leak + the exe's `_MEIPASS` moves every launch), carries the build's warnings so a skipped run
  can reprint them, and the page stamps its key in `<meta name="zm-build">`. `07-ui.md` §2.9.
- **Ziggurat Manual `--public` — the Pages site no longer ships the authoring UI** — ✅ **LIVE
  (2026-09-13)**, **no binary patched**. Published and verified on the served page: 0 `<input>`,
  0 `<textarea>`, 0 real `<select>` (the one hit is inside a CSS comment), 0 `<form>`, 1 `<button>`,
  no `contenteditable`, no embedded `.pfs`. The 2026-09-11 upload was a byte copy of
  `Ziggurat Manual.html`, so **three** editors went public: the "Edit text" bar over 210
  `contentEditable` blocks, the ability editor with **the whole of `Unitres.pfs` embedded as 211 KB
  of base64**, and the Hero Offers grid as **1237 `<select>` dropdowns** with an Export button.
  None of it could persist (Pages is static; both save paths need pywebview or a local file) but the
  changelog read as anyone's to rewrite. `--public` omits all three and renders the offer cells as
  static spans — no `<input>`/`<textarea>`/`<select>`/`<form>` left, one `<button>` (the
  Ziggurat/vanilla toggle), 2,574,676 → 2,021,878 bytes. ⚠ Publish with
  `--public --out "Modding Resources/site/index.html"`, **never** by copying the authoring page.
  ⚠ `PUBLIC` is in the cache key (`CACHE_VERSION` 2). The runtime net is `window.zmCanAuthor()`,
  which must test `location.protocol === 'file:'` **first** — pywebview injects its api
  asynchronously. `12-re-toolchain.md` §14.6.
- **Ziggurat Manual page chrome after the AoWx manual** — built 2026-10-23, **no binary patched**:
  one-row colour-coded group nav (header 178 → 56 px at 1024), landing tiles with live counts,
  search, hover cards, game icons and native tile art (main-menu orbs, city vignettes, portraits),
  relation heat-map, medal colours, fold-out unit
  lists, `#units/<group>` and `#spells/<sphere>` sub-pages, the hotkey diagram, Uncial Antiqua
  (OFL) headings; spell-card labels no longer break mid-word. `07-ui.md` §2.10.
- **Ziggurat Manual: drag a spell to another tier** — built 2026-10-30, **no binary patched**. With
  Edit text ticked, a Spells card drags to another tier of its sphere or pair; Save writes the tier
  into `Release/Spells.pfs` (a dual record's research follows at 80 per tier). Cards now read their
  tier from `Spells.pfs`. ⚠ A single-sphere tier left with fewer than two spells locks the tiers
  above it. `07-ui.md` §2.11.
- **Ziggurat Manual: Statuses page** — built 2026-10-30, **no binary patched**: all 17 temporary
  statuses with modifiers, duration and card text, read from the DLLs and `Ability.pfs`
  (`enchant_mods.statuses()`). ⚠ A status a cave builds needs a row in `RUNTIME_STATUS_META` or
  `EXTRA_STATUSES`. ⚠ Its per-status DLL scans made a cold build 72 s (2026-12-15): the class
  scan in `enchant_mods.py` and `aowsyms.get_symbols` are memoised on file content and the scan
  is two passes now, 3.0 s. `07-ui.md` §2.12.
- **Reforming Flesh's level-up cost — 0 → 20** — 🔨 APPLIED, UNTESTED (2026-09-10):
  `build_reformingflesh.py` v3 on `AoWEPACK.dpl` alone. **A registration-time store of
  `[ability+0x14]` can never work**, which is why v2's `mov dword [eax+0x14], 50` left the ability
  free in game: `TAbilityControl.ReadWrite` walks the ability list by index and `rwEObject
  @0x555116B0` calls `TAbility.ReadWrite` for **every** registered ability, record or no record, so
  `rwInteger @0x55510EF4` reaches its `xor eax,eax / mov [edi],eax` tail and **zeroes the field when
  tag 6 is absent**. The two neighbouring tags disagree — `rwData` (tag 9, the selection mask)
  *skips* on a missing tag — so a record-less ability keeps its cave's mask and loses its cave's
  cost: **offered at level-up, and free.** Fix: `cave_cost` (32 B, appended to the same zone; at
  `0x558260C0` since v5) hooked into `TAbility.ReadWrite` at `0x5574F0AA` — `mov ecx,7`
  is exactly 5 bytes, no `.reloc` entry, `TAbility.ReadWrite` byte-identical to the pristine root
  DLL. It fills in a **zero only**, so a future tag 6 still wins. Cost lives in `EXPAND_COST`; a
  re-tune is an in-place rewrite (`retune` state) and never a revert-and-re-apply.
  ⚠ **The owner's DevEd edit went to `<root>\Release\Ability.pfs`** — no editor binary carries the
  regiso patch, so all of them read/write the **vanilla** data root while the game reads
  `Ziggurat\Release\`. That session minted all 13 mod-ability records there, including 187 with
  tag 6 = 20. The root's `Release/Ability.pfs` is consequently **no longer stock** (147 → 160
  records); `Modding Resources/Release - Vanilla/Ability.pfs` is the pristine copy if it should be
  put back. **In-game checklist:** (1) level a hero and confirm Reforming Flesh is offered and
  **costs 20**, not 0; (2) confirm the points are actually deducted and a hero with 19 left cannot
  take it; (3) confirm no other ability's cost moved — Leadership 10, Spell Casting 20, Vision 4,
  Marksmanship 6, Regeneration 8; (4) launch once and confirm no `Runtime error 217`/`216`, since
  the hook runs during the `Ability.pfs` load at startup. ⚠ Still offered to **every race at 100 %**:
  `offered_ids()` only sees abilities that *have* a record, so 177 falls through `TABLE_DEFAULT`.
  It is the **only** such ability — the live DLL registers 160, the Ziggurat tree has records for
  159, and 177 is the single gap.
- **Ziggurat Manual — Hero Offers cost column read the wrong number for two abilities** — 🔨 BUILT
  (2026-09-10), **no binary patched**. The grid took its Cost column straight from
  `heroskill_races.offered_costs()` = `Ability.pfs` tag 6, and **tag 6 is inert for a levelled
  ability**: every `TMultiLevelAbility` descendant overrides `ExpandCost` and charges out of its own
  per-level list. `read_heroskill_offers()` now applies the same precedence the Abilities page
  already used — levelled → `ability_names.costs()` (which follows the call hop out of the ctor into
  a mod cave), single-level → tag 6. Over the 102 offered ids exactly two moved:
  **Leadership 20 → 10** and **Spell Casting 15 → 20**; Vision 4, Marksmanship 6 and Turn Undead 5
  were already right. ⚠ The owner has been authoring offer probabilities against the two wrong
  figures. The grid's fingerprint is over the offer percentages only, so `d3892d5f` is unchanged.
- **Panic ends on a Resistance check at each own-side turn start** (power 10; damage does not end
  it) — applied 2026-11-03: `build_panic_cleardamage.py` on `AoWEPACK.dpl` alone (TPanickedAbility
  VMT `+0xF8` NewCombatTurn; slot `0x55829000`–`0x558291FF`; surgical `--undo`). Until 2026-11-03 a
  hook on `TCombatObject.ExecuteDamage`'s entry also rolled it on every landed hit; that entry is
  vanilla again. ⭐ **Panicked has no timer** — `TPanickedAbility.Create` writes duration mode 3
  ("entire combat"), which `NewTurn` (mode 1) and `NewCombatTurn` (mode 2) never tick. Coupled to
  `build_panic_nomelee.py` in play but not in code — separate hooks, separate caves, separate
  `--undo`s
- **Panic — the click-to-attack hard gate (6th hook)** — ✅ **CONFIRMED WORKING (2026-09-13)**:
  `build_panic_nomelee.py` gains site `meleemove` on `AoWTCPCK.dpl` (hook `0x00422CE8` in
  `TTacticalCombatUnitHS.MeleeMoveTC`, **6 B displaced** → `E9 rel32` + one `NOP`; cave `0x004383C0`,
  35 B; forbid `0x00422D60` = `Result := False`). Closes a user-reported hole: the panicked unit
  showed the "blocked" cursor but a left-click still attacked. ⭐ The reusable finding —
  **`UpdateMoveCursor` only picks a GLYPH; `MoveUnits`/`MoveSelectedRoute` never read its decision**,
  so any modded "may not initiate melee" rule must gate `MeleeMoveTC`, vanilla's single creation point
  for deliberate tactical melee, not just the cursor. Vanilla's cursor-only enforcement works for
  Flying purely because it never offers a legal-looking route to an illegal target. ⚠ Side effect,
  accepted: a panicked unit can no longer smash walls/gates (wall-smashing runs through `MeleeMoveTC`
  too). ⚠ `SITES` is now **append-only** — `cave_va()` indexes slots by position within the file.
  ⚠ The script's backup gate was fixed in the same edit: it snapshots only when **every** site in that
  file reads vanilla, otherwise `--apply` over a partly-installed feature mints a `.pre-` file holding
  patched bytes
- **Turn Undead / Dispel Magic levels above I apply again** — 🔨 APPLIED, UNTESTED (2026-09-10):
  `build_inherent_level_fix.py` on `AoWEPACK.dpl`, two VMT dwords (6 bytes), no cave, surgical
  `--undo`. Repairs a regression `build_leadership_fix.py` introduced: those two classes override
  `GetLevel` but inherit the base `GetInherentLevel` (`return 0`), so the grant compared 0 vs 0 and
  skipped the record copy — points deducted, no level. ⚠ Also changes the hero level-up dialog's
  Cost column and **Remove** button for these two, through four `GetInherentAbilityLevel` sites in
  `AoWz.exe` that a DLL-only scan missed — checklist item 3 in `02-abilities-modded.md`
  §B′ exists to close that. ⭐ `--audit` is the reusable sweep for the whole defect class
- Terror — one cast per combat, per side (v2) — 2026-08-31
- Leadership — aura instant-refresh on level-up — 2026-07-20
- Leadership IV grants Fearless — 2026-09-01
- Leadership buffs only the OTHER units in the party; card shows "own (+received)" — 2026-09-16
- Leadership: removing a received level no longer underflows (the 40 ATK / 0 DEF stacks); saves
  heal on load (`build_leadership_underflow.py`, vanilla defect) — 2026-10-20, `02-abilities-modded.md` §F
- Leadership: the level-up dialog names the next level from the hero's own level. A hero in another
  unit's Leadership I aura was offered "Leadership II" and got I; price and grant were already
  right (`build_expandname_inherent.py`, `TMultiLevelAbility.ExpandName` rewritten in place, vanilla
  defect; tested in a hidden copy) — 2026-12-05, `02-abilities-modded.md` §G
- Strike requirements: Monster Slaying and Parry no longer need Strike, Round Attack does
  (`build_strike_prereqs.py`) — 2026-10-20, `02-abilities-modded.md` "Strike requirements"
- Dispel Magic — level cap III → V — 2026-08-09
- **Dispel Magic can touch an enemy in manual combat** (2026-11-03, vanilla defect): its −10 touch
  attack made every touch on an enemy miss, dispel nothing and draw a strike back. The touch now lands
  on an ATK-vs-DEF hit, then each enchantment rolls; auto-combat unchanged (no roll). The thrall roll
  of `build_command_bond.py` now reaches enemy-held thralls too. `build_dispel_touch.py`.
  `02-abilities-modded.md`, "Touching an enemy in manual combat"
- Magebane — enchantment-scaling ATK/DMG (`0xAA`) re-tune, and its description text — 2026-08-29
- Item-granted HP / MV bonuses — 2026-08-31

### Spells — `04-spells-modded.md`, `05-spells-added.md`
- **The manual reviewed, corrected and republished** (2026-12-17; `build_ziggurat_manual.py`,
  `manual_data.json`, `re_tools/manual_refs.py`): twenty wrong values and the smaller findings
  corrected against live bytes; new pages for Items, Recruitable Heroes and Exploration Sites; rules
  that stood only on the home page given their own headings (raze, loot and rebellion, level-up
  offers, the Arena, the computer on the map); a drift check of hand-kept values against the engine
  at every build; one Ziggurat/Vanilla control, deep links, row headers and captions, a print
  stylesheet. No binary patched. `07-ui.md` §2.13, `12-re-toolchain.md` §14.7; the review and the
  fix records are in `Modding Resources/manual_review/`.
- **Card texts brought in line with the engine** (`build_card_texts_2026_12_17.py`, applied
  2026-12-17; `Spells.pfs` 70, 74, 55, 73, 71, 72, 68, 132, 51 and `Ability.pfs` 33, 137): the six
  Masteries say 50% more and 25% less, Air Mastery 1 MP less and 2 more per hex, Warmonger 15 XP,
  Stoning eight stones, Desiccate one step drier, Sailing four times storm damage, Burning 20 Atk
  vs Res. Second pass the same day, 34 more texts: Vertigo "3 turns", Frozen "3 rounds", the
  Champions' +2 and +2 at range, Shield ("ranged attacks coming from the front or front-left",
  "75% chance per shot in auto-combat"), Dark Gift "Life Stealing", five typos, six
  status texts without their own name at the start, and the manual's vocabulary ("auto-combat",
  "a battle fought by hand", "party", "city"). Text only, surgical `--undo`; not seen in game.
  `04-spells-modded.md`, "Card texts brought in line with the engine".
- **British spelling in spell, ability and unit texts** (`build_british_spelling.py`, applied
  2026-12-17): 60 words in 51 records of `Spells.pfs`, `Ability.pfs` and `Unitres.pfs` (41 unit
  descriptions). "Defense" stays: the game's own interface names the stat so. Surgical `--undo`;
  not seen in game. `04-spells-modded.md`, "British spelling in spell, ability and unit texts".
- **Combat-only spells cost casting points, not mana** (`build_combatspell_nomana.py`, applied
  2026-11-09): a spell whose castable set `[spell+0xC]` is 2 spends no mana and needs none in
  reserve; unit enchantments cast in battle and world-map spells keep their cost. Call retarget
  `0x5577951F`, hooks `0x5578947B` / `0x55789AD9` / `0x55789773`, cave `0x558E4000`. Surgical
  `--undo`. `04-spells-modded.md`, "Combat-only spells cost no mana".
- **Lethargy lasts 3 combat rounds and has range 4** (`build_lethargy_rounds_range.py`, applied
  2026-11-03; was the whole battle, range 12). Entangle's timer: `TSlowEnchantmentAbility` VMT
  `+0x10C`/`+0x118` answer mode 2 / 3 for id `0x84` (Embrittle unchanged), and `TSlowCA.Execute`
  `0x557F886D` writes the caster's player as the tick player. Range 4 is written at Slow's own
  registration call `0x557FA66A`, so Embrittle keeps 12. Cave `0x558D0C00`. Surgical `--undo`.
  `04-spells-modded.md`, "Lethargy". **Power 15** against Resistance, written by the same cave
  (owner, 2026-11-21; was 18, vanilla's 9 doubled); Embrittle's 9 raised to 15 the same day
  (`build_embrittle.py` v6). Launch-proved in a hidden copy; both read 15 in the running game.
- **Haste gives +8 maximum movement points** and no longer takes 1 off each hex cost
  (`build_haste_moves.py`, applied 2026-10-19). Cost block `je`→`jmp` at `0x5577FF54`; GetMoves VMT
  slots of `TUnit`/`THero`/`TLeader` → wrappers at `0x558A0000`. Texts in `build_pfs_typos.py`.
  Surgical `--undo`. `04-spells-modded.md`, "Haste".
- **Warp Party ban** (`build_warpban.py`) — 🔨 APPLIED 2026-09-27. Map Settings > Game "Disable Warp Party" stores id `0x61` (`map+0x193`) in the map/save; Warp Party then cannot be cast. ⚠ An editor re-save of a game `.asg` differs from the game's own save — unverified for live matches. `04-spells-modded.md`, "Warp Party ban".
- **Lethargy (ex Slow)** (`build_lethargy.py`) — 🔨 APPLIED, UNTESTED (2026-09-25). Movement halved
  (rounded up) while the status lasts, remaining movement halved on landing, one melee strike fewer
  attacking and defending (never below one); the +2 hex cost is gone. The AI now casts Lethargy and
  Embrittle, in auto-combat and by hand. Haste is the mirror: one melee strike more attacking and
  defending. Since 2026-10-14 each strike change is a 50% synced roll per side per real round (raw
  seed preserved); predictions take the full step and draw nothing. Caves (end-exclusive)
  `0x5584DF00`–`0x5584DF9C`, `0x5584DFA0`–`0x5584E1B6`, `0x5584E1C0`–`0x5584E1F7`. Surgical
  `--undo`. `04-spells-modded.md`, "Lethargy".
- **Single-unit spells refuse an empty hex, cursor included** (`build_spell_unit_target.py`,
  `AoWTCPCK.dpl`) — 2026-10-04. Vanilla casts any of them at bare ground. 22 unit spells are refused
  there; Call Flames only where a wooden wall, Combat Structure or Combat Terrain object stands.
  Click `0x41F59C`, cursor `0x41F8AF`, one shared predicate. `04-spells-modded.md`, "Lethargy".
- **Friendly spells and Healing reach an allied player's units in manual combat**
  (`build_ally_spells_tc.py`, `AoWTCPCK.dpl`, applied 2026-11-21; AoWx 1.37.420). Vanilla's click
  compared players while the cursor compared sides. Hook `0x41F63B`, cave `0x45D000`. Every unit
  enchantment castable in battle and the Healing ability; enemies still refused; the caster pays a
  lasting enchantment's upkeep; the AI unchanged. Surgical `--undo`. `04-spells-modded.md`,
  "Friendly spells and Healing on an allied player's units in battle".
- **Shock Wave pushes each unit it damages one hex away from the caster** in manual combat
  (`build_shockwave_push.py`, `AoWTCPCK.dpl`, applied 2026-11-21; AoWx 1.37.420). Hooks `0x40BD0B`
  (snapshot of hit points before ring 1) and `0x40BE50` (the push after ring 3), caves `0x45D100`,
  BSS `0x46CB00`. Blocked pushes stay; auto-combat damage only; no RNG. Surgical `--undo`.
  `04-spells-modded.md`, "Shock Wave pushes the units it damages".
- **Inioch's share8 spell changes** — 🔨 APPLIED, UNTESTED (2026-09-25), `04-spells-modded.md`
  "Inioch's share8 spell changes":
  - Holy Woods → Vertigo, Evil Woods → Cursed (`build_ground_debuffs.py`); their cards name
    non-good and non-evil units (`build_pfs_typos.py`, records 23 and 24).
  - Ooze puts out fires and Burning (`build_ooze_extinguish.py`, AoWTCPCK).
  - Level Terrain leaves rocks (`build_levelterrain_rocks.py`).
  - Town Quake by wall type and level (`build_townquake_retune.py`); the level is read from the
    city's hex since 2026-10-21 (it read an unrelated byte).
  - Vortex ATK 20, 14/10/4, movement drain (`build_vortex_rebalance.py`).
  - Spellbook texts in `build_pfs_typos.py`; manual lines in `SPELL_BEHAVIOUR`.
- **Ice Storm's terrain change takes effect 25% of the time**, was 75% (`build_icestorm_gate25.py`,
  one byte at `0x5580DB4E`) — 🔨 APPLIED, UNTESTED (2026-09-25). `09-terrain-movement.md`.
- **Instant casts charge and gate on the real cost** (`build_caster_wallet.py`) — 🔨 APPLIED,
  UNTESTED (2026-09-25). A cost equal to the raw `[spell+0x14]` becomes `CastingMana` at
  `CanCastSpellInstantly`, `TSpell.CastingDone` and `TSpell.CombatCastingDone`: an own-sphere
  Mastery spell no longer starts and does nothing, and the opposed ×1.5 is now charged on instant
  casts. Caves `0x5584D300`/`D360`/`D3A0`. Surgical `--undo`. Checklist: `03-abilities-added.md`,
  "Families are data, and the wallet".
- **The spellbook opens the casting page only for a spell that is charging**
  (`build_spellbook_castpage.py`, `AoWz.exe`, 2026-10-21): the click handler asks
  `CanCastSpellInstantly`, so it follows the wallet's discounted or surcharged cost. In place at
  `0x430833`. `04-spells-modded.md`, after the wallet table.
- **Global enchantments can be cancelled and dispelled after a reload**
  (`build_globalench_active.py`, 2026-10-21): the active bit, never saved, is restored for every
  listed enchantment. `04-spells-modded.md`, "Global enchantments after a reload".
- **Caster family is data: `Spells.pfs` tag `0x12`** (`build_spell_family.py`, then
  `build_caster_cost.py`'s data classifier) — 🔨 APPLIED, UNTESTED (2026-09-25). Evoker /
  Conjurer / Enchanter / Ritualist membership now reads spell byte `+0x23`, seeded from the class
  rule (31 / 13 / 18 / 12, 35 none). Hook `0x557792BB`, cave `0x5584D2C0`. ⚠ Order:
  `build_caster_cost.py --classic --apply` before `build_spell_family.py --undo`.
- **Defeat can no longer freeze the game on an enchantment whose unit can't be found**
  (`build_defeat_enchant_guard.py`) — 🔨 APPLIED, UNTESTED (2026-09-24). A vanilla livelock:
  `RemoveEnchantments` spun forever when `Dispel` could not find the unit. Its loop now
  force-unregisters a stuck entry, and `Dispel` unregisters an orphan from its caster. Caves
  `0x5584D100`/`0x5584D180`. Surgical `--undo`. Checklist: `04-spells-modded.md`, "The backstop is
  in".
- **Vortex: each cast rolls fresh damage** (`build_vortex_reseed.py`) — 🔨 APPLIED, UNTESTED
  (2026-09-24). The animation pinned the raw seed, so every cast repeated its rolls. The damage pass
  now re-anchors `System.RandSeed` from one synced draw, as the other storms do. Cave `0x5584D240`.
  Surgical `--undo`. Checklist: `04-spells-modded.md`, "Vortex".
- **Power Leech (ex Power Leak)** — the halving is gone; the caster steals 25% of the power of every Power node owned by another player, and that owner loses the same; the six sphere nodes are not leeched (node test re-read from live bytes and card corrected 2026-12-13). 🔨 APPLIED, UNTESTED (2026-09-07): `build_powerleech.py` on `AoWEPACK.dpl` (4 B at `0x5577CEC5`, 1 B at `0x5577CED8`, `cave_powerleech @0x55848000`), plus the rename, the `Spells.pfs` record 58 description and `NEWMECH_POWERLEECH` in the manual. One-at-a-time is **already vanilla** and was verified, not built. The **income row** is a separate patch: `build_powerleech_ui.py` on `Ziggurat/AoWz.exe` (7 B at `0x0042CFD9`, `cave_powerleech_ui @0x0062D100`) adds a "Power Leech (gained)" / "Power Leech (lost)" row to the Magic window's power breakdown — 🔨 APPLIED, UNTESTED (2026-09-09)
- **Terror — spell ATK 16 → 12** — 🔨 APPLIED, UNTESTED (2026-09-09): `build_terror_atk12.py` on `AoWEPACK.dpl`, pure immediate rewrite, no cave/hook (`0x557F9A81` w1, `0x557F9887`/`0x557F9A0B`/`0x557F9CA6`/`0x557F9D8F` w4; snapshot `backups\AoWEPACK.dpl.pre-terroratk12`; surgical `--undo` restores **16**, not vanilla 6). ⚠ **Terror's power is encoded FIVE times — a partial edit is silent** (different powers in tactical vs auto-resolve vs the AI estimate). ⚠ Vanilla was **6**: the recorded "8 → 16" doubled an undocumented pre-convention Ziggurat value, so **`live / 2` is not the vanilla number** — see the trap in `01-combat-maths.md` §3
- Embrittle — the whole spell — 2026-09-01 ⚠ **v1 broke startup; a cave that runs at package init must be proved by launching the exe**; the Embrittled constructor's owner (ECX) zeroed 2026-10-21 (v4); icon v3 (a smaller bone with a branching crack) and the half-res `_SpellIcn.ILB` twin 2026-10-27; power 15 (was 9) 2026-11-21
- Grip of Winter — the spell, its description, and its manual prose — 2026-09-01
- Regeneration — Water tier-1 enchantment (spell 79, ability `0x53`): the unit heals fully each turn — 2026-10-22, launch-proved — `05-spells-added.md`, "Regeneration"
- Reborn Dragon — Cosmos IV, 500 mana (spell 98): a hero casts it on itself, no targeting, once; it moves onto one of 26 Reborn chassis clones of the owner's record 56 (loses Walking; gains Flying, Witchfire, Monster and 56's stats as free base attributes; keeps race, alignment and its other abilities) and is offered its skill points again — 2026-11-03, launch-proved and read live (`build_reborn_dragon.py` + `_pfs` + `build_reborn_chassis.py`) — `05-spells-added.md`, "Reborn Dragon". ⭐ `[hero+0x44]` is a chassis id: the hero chassis list is sparse, keyed by id (`01-combat-maths.md` §5)
- **Spells can take ids 131–511** (2026-11-03, after Cracks Call took 99, the last free id): `AoWTC.SpellTypes` moved to a 512-entry table at AoWTCPCK `0x00460000` (`build_spelltypes_relocate.py`; 12 reads + 1 pointer + 9 bound pairs + the export), proved live on a rebased load; the book's id ≥ 100 filter dropped in vanilla's loop and its four copies (`build_tierresearch_exe.py`, `build_magictab_tiername.py`, `jl` → `jmp`); `cave_catchup` covers 131–511 and, newly, Cosmos tiers (`build_dual_sphere.py`). ⚠ Scripts resolve the table through `spelltypes.py`, never `0x004672F4`; a combat spell left at class 0 is now listed but not castable in battle — `04-spells-modded.md`, "The real constraint"
- Tremors does ×4 damage to walls and gates (not other city buildings), manual and auto-combat — 2026-10-27 — `04-spells-modded.md`, "Tremors — ×4 damage to walls and gates"
- Living Flame (ex Fire Halo) — fire heals the enchanted unit on the map and in battle; passive `0x52` on Fire Elemental, Fire Sprite and Salamander — 2026-10-22, launch-proved — `04-spells-modded.md`, "Living Flame"; ⚠ Fire Mastery grants the same enchantment
- Dual-sphere spells — owner's rule (tiers 1–3, never researched: tier N of both spheres researched grants the pair's tier N) 2026-10-24; Earth/Air and Fire/Water cannot reach tier 3 (the two spheres share at most 4 picks, and tier N needs N picks in each; owner, 2026-12-05); the six spheres may pair with Cosmos (2026-12-15); the manual's Planned Spells tab (Single and Dual sphere) is the planning page, Spells shows only the live game; Inioch's 54 as a review page `Inioch/dual_sphere_review.html` (`build_dual_review.py`), the owner's verdicts in `Inioch/dual_sphere_review.json` — `05-spells-added.md`, "Dual-sphere spells"
- Death/Fire, the first dual pair — Taint the Flame, Pillar of Banefire, Enmity of Nine Hells, plus the groundwork every pair uses (grant, unit gate, two-sphere Mastery) — 2026-10-25, launch-proved (game and editor) — `05-spells-added.md`, "Death/Fire — as built"
- Auto-resolved battles no longer crash ("Exception occured during TArmyCombatMoveTE", `AoWEPACK.dpl at 001B68D9`) when a hero's player knows Taint the Flame: its auto-combat override read the caster's side from the wrong field (`build_deathfire_combat.py`) — 2026-10-28 — `05-spells-added.md`, "Death/Fire — as built"; the override argument layouts are recipe step 9 there
- Earth/Fire — Surtr's Chasm, Mountaineering climbing chasm edges (path links) and Dwarven Satchels (an unwieldy thrown 7-hex fire flask: 40 % on the aimed hex, 10 % on each neighbour; `build_satchels.py` + `build_satchels_tc.py`) built 2026-10-25, launch-proved; Awaken Volcano (a 4- or 9-hex mountain becomes a volcano that spills lava for 10 turns, a global-magic ritual with upkeep; `build_awaken_volcano.py` + `_pfs`) built 2026-10-25, launch-proved — `05-spells-added.md`, "Earth/Fire — agreed design" and "as built so far"; climbing mechanics in `09-terrain-movement.md`
- **Throw Explosive Flask at Hurl Boulder's range** — a unit with Hurl Boulder (0x18) throws the flask 12 hexes (Hurl Boulder's band) instead of 4; manual combat's four range gates, the cursor and auto-combat's closing distance (`build_flask_range.py`, 2026-12-15); the card text is `build_satchels_pfs.py`'s — `05-spells-added.md`, "Throw Explosive Flask takes Hurl Boulder's range"
- Death/Water — Curse of Lethe (area sleep: Asleep `0x50`, a Stunned copy broken by damage; `build_lethe.py` + `_tc` + `_pfs`) and Blessing of Stygia (world-map Physical Protection by water: status `0x51`; `build_blessing_stygia.py` + `_pfs`; the slightly darker, purpler water: `build_stygia_tint.py`) built 2026-10-25, launch-proved; Plague not designed — `05-spells-added.md`, "Death/Water — agreed design" and "as built"
- Curse of Lethe to radius 2 (19 hexes), with vanilla Sacrificial Flame's 19-hex preview and AI area search (`build_lethe_tc.py`), 2026-11-03 — `05-spells-added.md`, "Death/Water — as built"
- Turn Undead (spell): each of its 3 strikes lands on the target hex and its six neighbours in manual battles (undead only, both sides), aimed with Mind Decay's 7-hex outline; 3 extra auto-combat targets; damage 6 → 2 per strike (39–42 % of the old expected damage, Turned odds unchanged); mana 11 → 12 (`build_turnundead_area.py` + `_tc` + `_pfs`), 2026-11-05, launch-proved; card text `Spells.pfs` rec 111 in `build_pfs_typos.py` (2026-12-13) — `04-spells-modded.md`, "Turn Undead (spell)"
- Air/Water — Mistform (Floating; the next landed damage ends it instead), Mist (enemies without True Seeing see 3 hexes less in battle) and Static Shield (Lightning Immunity; melee strikers may be stunned) built 2026-10-26 — `05-spells-added.md`, "Air/Water — as built"
- Entangle to Life/Earth tier 1; Weight of the World (Earth tier 2: an AoE 6 strike, then a battle-long field that doubles movement cost and grounds flyers, marked by amber contour lines) built 2026-10-26 — `05-spells-added.md`, "Entangle to Life/Earth, Weight of the World — as built"
- Vafur Flames (Fire tier 2, battle): a jagged wall of fire up to 6 hexes long whose flames strike 10/5 fire as they form, at the caster's turn start and when a unit steps in; built 2026-10-29 — `05-spells-added.md`, "Vafur Flames — as built"
- Cracks Call (Death/Earth tier 3, battle, spell 99): 15 + d15 physical on one enemy unit with no roll to hit; flying, floating, wind-walking and physically immune units refused (cursor, click, AI, auto-combat); its own fissure effect (`Images\Effects\CRACKS.ILB`) and icon 179, built 2026-11-03, launch-proved (game and editor) — `05-spells-added.md`, "Death/Earth: Cracks Call — as built". ⚠ It took spell id 99, the last safe one: the next new spell needs `SpellTypes` relocated (`04-spells-modded.md`)
- Insult Jormungandr (Earth/Water tier 3, world map, spell 131, 200 mana): cast once, every water hex on every map level has a 1/20 chance of raising an independent Sea Serpent on the engine's Raid order; the AI never casts it; icon 181, built 2026-11-07, launch-proved (game and editor), read live — `05-spells-added.md`, "Earth/Water: Insult Jormungandr — as built"
- Inspiration (Life/Air tier 1, unit enchantment, spell 132, 10 mana, upkeep 3): the unit gains 4 XP at the start of each of its owner's turns, a hero 8; refused on a unit at 200 XP or a hero at the maximum level; castable on the map and in battle; icon 182 (a star in a laurel wreath); built 2026-11-09, launch-proved (game and editor), read live; spell description reworded 2026-11-25, the enchantment's to the same text 2026-11-26 — `05-spells-added.md`, "Life/Air: Inspiration — as built"
- Thousand Threads (Death/Earth tier 1, battle, spell 133, 20 mana, range 8): every unit within 3 hexes of the target, both sides, rolls 10 against Resistance or is Webbed as by the Web touch, whose effect plays on each caught unit; Magic Immunity and Webbed units skipped; the AI casts it at net 2 enemies; Thaumaturgy adds to the roll; icon 183 (an orb web, the owner's pick of three); built 2026-11-16, launch-proved (game and editor), read live — `05-spells-added.md`, "Death/Earth: Thousand Threads — as built". Same day the Web touch's card was corrected to Defense (−4)
- Acid Storm (Fire/Water tier 2, world map, spell 134, 60 mana): cast as the storms; one Physical strike of 16/10 on every unit within 4 hexes, 16/20 on war machines; no terrain change; the Ice Storm animation recoloured acid green (`Images\Effects\STORMACD.ILB`, new); storm type 7, new in the type-indexed code; icon 184 (four acid drops over a gear eaten through, the owner's pick); built 2026-11-16, launch-proved (game and editor), read live — `05-spells-added.md`, "Fire/Water: Acid Storm — as built"
- Spontaneous Combustion (Air/Fire tier 1, battle, spell 135, 12 mana, no target): every unit on the field, both sides, that can catch fire is set Burning as a fire hit sets it, with no roll (Frozen thaws); Fire Immunity, Liquid Body, Magic Immunity and Burning units skipped; small flames on each; the AI casts it when more enemies than own would burn; icon 185 (two soldiers cut out of a wall of flame, the owner's pick of three); built 2026-11-16, launch-proved (game and editor), read live — `05-spells-added.md`, "Air/Fire: Spontaneous Combustion — as built"
- Martyr's Flame (Life/Fire tier 1, unit enchantment, spell 136, 8 mana, upkeep 0): when the enchanted unit dies in a battle it rises at once on its hex as a Fire Sprite for the same side, gone when the battle ends (nothing rises if its death ends the battle); enchantment `0x87`; icon 186 (a jagged black flame with two eyes, the owner's design); built 2026-11-17, launch-proved (game and editor), read live — `05-spells-added.md`, "Life/Fire: Martyr's Flame — as built"
- Sand Storm (Earth/Air tier 1, battle, spell 137, 20 mana, no target): for the rest of the battle every missile, both sides, has a 40% chance to come down on a random hex next to its target and strike whatever stands there (lost in auto-combat); Doom Gaze, breaths, Flame Throwing and other spells unaffected; Swarm fails 15% of the time; a drifting sandy haze over the field; the AI casts it when the enemy relies more on missiles; icon 187 (a dust devil); built 2026-11-19, launch-proved (game and editor), read live, caves run in an emulator — `05-spells-added.md`, "Earth/Air: Sand Storm — as built"
- Essence Shift (Cosmos tier 4, world map, spell 138, 100 mana, research 250; ported from AoWx, Inioch): one of the caster's own nodes, not razed, on any level, becomes the elemental node of the caster's sphere with the most picks (a synced random pick among ties) when that raises its power (an elemental node gives 6 + 6 × the owner's picks in its sphere, a Power node 12); Water node art stands only on water and the rest only on land, so the hex turns to water or dirt as needed, and with an army on the node such a shift is not offered; an elemental node changes class in place, a Power node is replaced (the old one detached, never freed); the click on an invalid hex no longer casts (TLevelTerrain VMT `+0xAC`; since 2026-11-21 also for Surtr's Chasm, Awaken Volcano and Imbue Altar/Spring, other ids pass through); the AI never casts it; icon 188 (Inioch's art); built 2026-11-21, launch-proved in a hidden game copy (casts, save and reload, editor start) — `05-spells-added.md`, "Cosmos: Essence Shift — as built"
- Magic Missile (Cosmos tier 2, battle, spell 139, 9 casting points, research 100, range 12; ported from AoWx, Inioch, to the owner's spec): one missile per 3 points of the caster's Resistance (at least 1), each 15 attack / 3 Magic damage against Defence; each flies a semicircle out to the side and back into the target, left then right in turn, and the first hex on its curve holding a unit (friend or foe, the caster's neighbours included), a standing wall or structure, an obstacle or Border terrain stops it (a unit there takes the hit); the aiming preview shows both curves; the AI casts it; new missile art, the owner's launch and hit sounds, icon 189; built 2026-11-21, launched to the main menu with the registration read live; not tested in game — `05-spells-added.md`, "Cosmos: Magic Missile — as built"
- Sulphur Haze (Air/Fire tier 2, battle, spell 140, 20 mana, range 8): a cloud over every hex within 4 of the target for 3 of the caster's turns; each unit in it, both sides, that can be poisoned makes Poison Strike's roll at the cast and at each of the caster's turn starts (once a turn under two clouds); auto-combat: the target and up to 4 extra enemies roll once; a drifting sulphur haze over the cloud's hexes; the AI casts it where the cloud holds at least 3 more poisonable enemies than own units under no cloud yet; icon 190 (a cloud with rising fumes); TTacticalCombat 0x60 -> 0xA0; built 2026-11-25, launched to the main menu, not tested in game — `05-spells-added.md`, "Air/Fire: Sulphur Haze — as built"
- Steam Veil (Fire/Water tier 1, battle, spell 141, 10 mana, research 80, range 8): a wall of steam two hexes deep, Vafur Flames' line from the target hex plus a second row one hex further from the caster (up to 12 hexes, open ground only); no one sees through it (a unit in it sees and is seen only from the hexes next to it), and a missile whose straight path enters it comes down in the first steam hex, striking the unit there or lost; from the caster's third turn after the cast each hex clears on 25 % at each of the caster's turn starts; never in auto-combat, never cast by the computer; drifting white steam over the wall; icon 191 (four plumes hanging from a double wave); TTacticalCombat 0xA0 -> 0x160; built 2026-12-02, launched to the main menu, not tested in game — `05-spells-added.md`, "Fire/Water: Steam Veil — as built"
- Pyre of Vitality's city sparkle (2026-11-22; from AoWx 1.37.420's Fountain of Life sparkle, recoloured red by the owner's ruling): every hex of a city under Pyre of Vitality sparkles on the world map for every player who can see it; `build_pyre_sparkle.py` (hooks `0x557A920A`, `0x557AA930`, cave `0x558D5800`; `Spells.pfs` record 62 slot 1; new `Images\Effects\PYRESPRK.ILB`); launched to the main menu, not seen in game — `04-spells-modded.md`, "Pyre of Vitality: the city sparkle"
- World-map click gate for Surtr's Chasm, Awaken Volcano, Imbue Altar and Imbue Spring (2026-11-21): a click on a hex their cursor marks red no longer casts the spell or spends its mana; `build_essence_shift.py`'s `+0xAC` gate, widened — `05-spells-added.md`, "Cosmos: Essence Shift — as built"
- Healing Showers to Life/Water tier 1, Ooze to Earth/Water tier 1, Disease Cloud to Death/Air tier 2, Pestilence to Death/Air tier 3, as they are, 2026-10-29; Healing Water to Life/Water tier 3 (icon 180), 2026-11-03, read live — `05-spells-added.md`, "Healing Showers, Ooze, Disease Cloud, Pestilence to dual tiers"
- Meteor Storm (Earth/Air tier 2, world map: lands at the caster's second turn start after the cast, 16/20 physical on every unit within 4; no warning but an event-log line) built 2026-10-26 — `05-spells-added.md`, "Earth/Air: Meteor Storm — as built"
- A spell Ziggurat adds to a tier comes with it: `cave_catchup` (`build_dual_sphere.py`) grants Regeneration, Weight of the World and Embrittle at turn start to players who completed their tier before the spell existed, 2026-10-26 — `04-spells-modded.md`, "A spell added to a tier comes with it"
- Research of Entangle chosen before it became dual ("Secret I" in the book) moves back to Earth II: `cave_rstep` (`build_dual_sphere.py`), 2026-10-27 — `04-spells-modded.md`, "A spell moved INTO a dual tier strands research"
- Falling: a unit that loses flight over Sky or Chasm falls to the level below, (size+1)×2d10 per level, landing or shunted or dead; an airship's passengers fall when it is destroyed there (in battle they stay aboard instead of dying, then fall after it); Spectral Wings flies up/down like Flying — 2026-10-27, launch-proved; landing on enemies starts a battle (vanilla cross-level attack TE; no retreat; fallers inside the walls; auto in network and for an off-turn human); losing footing on water / lava / mountain, Earth or Rock is 3d10 physical / 4d10 fire / 2d10 physical and a shunt, sunk ships' passengers included; fall damage physical — 2026-10-28, launch-proved — `09-terrain-movement.md`, "Falling, and losing footing elsewhere"
- Spectral Wings (Life/Air tier 3, a unit enchantment: Flying and Physical Weakness ×1.5, on the map and in battle) built 2026-10-27, launch-proved; Embrittled cut from ×2 to ×1.5 the same day — `05-spells-added.md`, "Life/Air: Spectral Wings — as built"
- Blazing Moon (Air/Fire tier 3, a global enchantment: each day surface and sky hexes may dry a step toward desert and ice may thaw; every female unit and hero +4 DAM; a warm light on the map) built 2026-10-27, launch-proved — `05-spells-added.md`, "Air/Fire: Blazing Moon — as built"
- Sanctify Rivers (Life/Water tier 2, a global enchantment, 70 mana, no upkeep: while it stands a bridge over water is bare water to an Undead unit, so a walker cannot cross and any carrier can; one per caster; the computer casts it only while its wizard race stands at 40 or less with the Undead race) built 2026-12-15, launch-proved — `05-spells-added.md`, "Life/Water: Sanctify Rivers — as built"; the movement rule `09-terrain-movement.md`, "a bridge over water is bare water to the Undead"
- Spirit Sight (Life/Cosmos tier 2, a unit enchantment, 20 mana / 5 upkeep, spell 143, ability 0xD1, LADDERs `0xD2`): True Seeing + two Vision levels in the sight calculation (before the underground/no-Night-Vision halving); built 2026-12-15, launch-proved; the book icon 193 is the AoWx Magic Sight eye on Ziggurat's Life/Cosmos yin-yang (Life left, Cosmos right); the cast overlay is AoWx's MSight.ILB; the side image is still Enchant Weapon's — `05-spells-added.md`, "Life/Cosmos: Spirit Sight — as built"; the Cosmos-pair groundwork in "Dual-sphere spells — the owner's tier rule"
- Imbue Altar (Death/Earth tier 2) and Imbue Spring (Life/Earth tier 2), world-map rituals that place the game's Blood Shrine and Spring of Life, built 2026-10-26 — `05-spells-added.md`, "Imbue Altar and Imbue Spring — as built"
- Regeneration, Enmity of Nine Hells and Dwarven Satchels are cast in battle (`build_battlecast_unitspells.py`, 2026-10-25) — `05-spells-added.md`, Death/Fire, "Changed after the build"
- Wizard's Towers offer two spells; Next button in the tower window; editor level checkboxes, Life/Death exclusive — 2026-10-25, launch-proved; the re-roll every d20 days with a terrain change removed 2026-11-07 (owner: a mistake) — `05-spells-added.md`, "Death/Fire — as built"
- A random Wizard's Tower sells a re-roll of its offers for 200 gold (Reroll button; drawn from the tower's own spheres and levels; a token event, charged and drawn P1 on every peer; the window reopens with the new offers) — `build_tower_reroll.py` + `_exe`, 2026-11-07, emulated and launch-proved — `05-spells-added.md`, "The paid re-roll — as built"
- Storm / Poison Plant debuff — roll vs Resistance — 2026-07-30
- Magic tab (Main) and the Power Distribution dialog name the research group — "Cosmos II" plus its unresearched members, and the sphere's spell-icon disc with a Roman tier numeral — instead of the representative spell (`build_magictab_tiername.py`, `.hcol` `0x0062A520`) — 2026-09-27; numeral white with a black outline 2026-10-18
- Magic tab hides "No spell is being researched" while a research is set (`build_magictab_nonepnl.py`, `.hcol` `0x0062AD40`) — 2026-10-18
- Research Book: switching research no longer leaves the old group's icons under the new ones (`build_research_redraw.py`, `.hcol` `0x0062AD80`) — 2026-10-18, confirmed
- Research Book entries are always normal and clickable: they no longer inherit grey text and a hidden button from the last spell-book view (`build_research_slotstate.py`, hook `0x42ED55`, `.hcol` `0x0062AF80`) — 2026-10-18. Vanilla's lock that greys the book while a research runs has never run in the mod; owner ruling: keep it that way. `04-spells-modded.md`, "Greyed, unclickable research entries"
- Fullscreen is drawn by cnc-ddraw, shipped from 2026-12-05 (owner ruling): AoWz.exe loads `ddraw.dll` at startup only when `Video\Display Mode` is fullscreen and `Video\cnc-ddraw` is not 0; Window mode keeps the game's renderer (`build_ddraw_preload.py` v2, `.hcol` `0x0062AE80`; licence file and README "FULLSCREEN") — 2026-10-18, v2 2026-12-05. `07-ui.md` §20
- Window mode zoom factor: the window stays resizable and the game is drawn at Z× (`Video\Window Zoom`, default Auto ≈ 1920×1080 game area, 0 = off), DPI-aware (`build_window_zoom.py`, `Dcpack.dpl` CODE tail + `.hcol` `0x0062B300`) — 2026-10-18, confirmed. `07-ui.md` §21
- **AoWzSetup.exe replaces AoWSetup.exe**: every AoWSetup setting plus window zoom; Play/Editor start AoWz.exe/AoWzEd.exe (`build_aowzsetup.py`, C# source in `Modding Resources/AoWzSetup/`; AoWSetup.exe withheld + `[InstallDelete]`) — 2026-10-18, confirmed. `07-ui.md` §22
- AoWzSetup: purple, mirrored dragon icon (as AoWz.exe's); **Updates** tab — Ask before installing / Install automatically / Off = `update.ps1`'s `Updater\Mode`; a change runs `update.ps1 -Register`, so Off removes the update task at once (`build_aowzsetup.py`) — 2026-10-19. ⚠ Not run where `Modding Resources` sits beside the exe: a task in the working tree would install a release over it. `07-ui.md` §22
- Update frequency: **Hourly** joins Daily / Weekly / Monthly (`Updater\Every`) in the update window and on AoWzSetup's Updates tab (Check for Updates); for Hourly the `Ziggurat updater` task repeats every hour, and `LastChecked` carries the time (`update.ps1`, `build_aowzsetup.py`, which now also builds on Linux) — 2026-11-26. **Hourly is the default from 2026-12-03** (was Daily); a stored choice is kept. `12-re-toolchain.md` §13.3b, `07-ui.md` §22
- Intro movie re-encoded from Indeo 3.2 to Cinepak, so it plays on Windows 11 25H2+ and under Wine, which have no Indeo 3.2 decoder (`build_intro_cinepak.py`, `Images\Scenes\Intro.avi`, 81 MB); the installers download it once from the `intro-cinepak` prerelease instead of shipping it — 2026-12-02. `07-ui.md` §29
- Fullscreen survives monitor sleep, minimise, Alt+Tab and screen lock: a DirectDraw Unlock that fails on a lost surface no longer leaves GFXE's lock flag set, and the present step's catch-all ("Exception occured during ExecuteBltSurface event") skips the frame instead of showing the box and ending the frame loop (`build_lost_display.py`, `Gfxepack.dpl` + `Dcpack.dpl`, in place) — 2026-10-31, from the code, not reproduced. v2 2026-11-04: a lock left on the fullscreen surfaces by an interrupted draw is released at the start of the next frame, so it no longer raises "Blt Error … DESTSURFACE IS LOCKED" on every redraw (`AoWz.exe` `0x452E59`, `.hcol` `0x0062BE00`). `07-ui.md` §24
- Research Book slot **buttons** now move with their panels (`build_tierresearch_btnfix.py`, hook `0x42F2DC`, cave `0x611F00` in the `.tres` slack, both exes) — 🔨 APPLIED, UNTESTED 2026-09-06 — fixes "some sphere-tiers selectable, others not": `cave_layout` re-pitched the panels for research mode but never moved the sibling `SxBtn` click targets. ⚠ Do **not** retarget the `call` at `0x42F2D7` instead — that is one of `build_tierresearch_exe.py`'s verified hooks and breaks its self-check
- Cast spell book dead on reopen (no glow, no click) — zero-height slot buttons from `cave_layout`'s pre-`Show` height capture; `build_tierresearch_btnfix.py` v2 re-sizes every validated slot button via its own `SetSize` in non-research modes — 2026-10-03. ⚠ its `--undo` re-breaks the cast book (`04-spells-modded.md`)
- ⭐⭐ **The Death Altar crash — a STALE `.reloc` ENTRY, not the combat log** (`build_relocfix.py`) — ✅ **CONFIRMED WORKING 2026-09-13** (applied 2026-09-11). The Death/Divine dispatch rewrite in `ExecuteStormDamage` overwrote `mov dx,[0x55780840]` but left its base-relocation at RVA `0x807FB`, so **the loader added the rebase delta to live code on every launch**, smashing `0x557807FD/FE` — the `mov dx,0x20` that is the **Death** arm, and only that arm. Reported as `EExternalException … at 000807FE / External exception 80000003`; `000807FE` is the second corrupted byte and the code varies with the load address. Fixed by flipping the entry type `3 → 0`, plus **ten more** found by the same sweep. ⚠⚠ **Invisible to every static check** — the file, `dasm.py`, the byte-diff and the owning script are all correct. ⚠ The `--audit` needs **all three** of its rules: "dword is not an in-image VA" alone has a systematic false-negative class (an operand at the *end* of the displaced range leaves a residual that still reads as a valid VA — it missed 4 of the 11), and the twin-diff rule that catches those is blind on the editor, which has no vanilla twin. Full decode + the rules in `12-re-toolchain.md` §5.2c; the register of all eleven, the reverse-coupling table and the release-staging caveat in §6.5a
- Combat-log effect-roll emitter gated to tactical combat only (`build_effectroll_tacticalgate.py`, cave `0x55810500`) — 🔨 APPLIED, UNTESTED 2026-09-06 — the emitter's `CLG1` guard is not a combat gate, so the tactical-only string/ring machinery also ran on the strategic map and in auto-resolve; this confines it. ⚠ It was applied believing it was the Death-altar fix. **It was not** — see the row above. Keep it (running that machinery off the tactical path is still wrong), but it is not known to have fixed anything observable
- Animate Dead — permanent undead, and the free-upkeep balance question — recorded 2026-09-04 ⚠ **pre-convention hand-edit; no script, no `--undo`; never attach a persistent enchantment to these units**

### Unit spellcasting — `06-unit-spellcasting.md`
- **Independent heroes cast every tier 1 spell in battle** (`build_independent_herocast.py` +
  `_tc.py`, applied 2026-11-21; AoWx 1.37.433 widened by the owner): an owner-0 THero knows all 38
  tier 1 spells, dual-sphere included, in auto-combat (call retarget `0x5576E3C1`, cave
  `0x558E6000`) and manual combat (`TCAI.EvalBattle`: three `jle`→`jl`, four `IndexOf` calls, cave
  `0x0045DD00`); mana from the independents' pool, casting points unchanged, never on the world map.
  Seen casting in a hidden copy, both combat modes. Surgical `--undo`, each half alone.
  `06-unit-spellcasting.md`, "Independent heroes cast tier 1".
- **Casting points back to vanilla's level × 10** (I=10 … V=50; were 10/20/40/60/90), owner
  2026-12-13: `build_spellcast_points.py` now owns the ladder cave `0x5580BF00`; record 62's card by
  `build_pfs_typos.py`; Channeling adds 10 a level on top. `06-unit-spellcasting.md`.
- Tier gate is **units only** (reverses the 2026-07-06 "units and heroes" decision) — 2026-09-03
- Scroll as a permanent per-hero spellbook grant — cave extended 2026-09-03

### UI — `07-ui.md`
- **The map and save browser lists a folder named Scenario first** (2026-12-05, owner's request;
  `build_scenario_pin.py`, `AoWz.exe` hook `0x0041F7CF` + `.ibnr` `0x0063CA00`). After
  `TFileDlgWindow.FindFiles` sorts the folders, `Scenario` (any case) moves to the top, in every
  folder the dialog shows, Load Game included. Depends on the map folder's name. §30.
- **Title screen: the Tutorial orb is Continue** (2026-11-22, the owner's design;
  `build_continue_button.py`, `AoWz.exe` `0x0062BF00` + `0x0062D220`, three 4–7 B hooks, and
  `Int\Scenes\title.ilb` ids 16–18 cleaned + new id 26). Loads the newest `.asg`/`.acg` in `Save\` by
  file time through Load Game's own Open; greyed (grey orb, no caption, click ignored) when there is
  none; caption "Continue"; the orb lost its question mark. The tutorial stays on the Scenario
  screen. §28.
- **Spellbook pages turn with Left/Right, the wheel tilt and the wheel** (2026-11-22, from Inioch's AoWx
  1.37.420; `build_spellbook_paging.py`, `AoWz.exe` `0x0062BE80` + DlgKeyDown's method dword `0x0042E676`;
  `build_wheel_vclpump.py` v2, `vcl30.dpl` KEYS `0x413A8D80`). Left = previous, Right = next, nothing at
  the ends; the tilt is the Left/Right arrow key in the whole game (scrolls the map sideways); the
  vertical wheel pages only while the book is open. World-map, battle and research books. §27.
- **Ability cards generate their stat lines, with icons** (2026-11-21, from Inioch's AoWx 1.37.426/434;
  `build_abilcard_lines.py`, `AoWz.exe` `0x0062DA00`/`0x0062DE00` + `aowInt.dpl` `0x59827000`). Ranged
  abilities: ATK, DAM, shots and damage-type splats (none for Physical, 2026-12-07), the clicked unit's values in the unit window and
  battle, base values elsewhere; status effects: their signed ATK/DEF/DAM/RES. 35 `Ability.pfs` texts
  lost their numbers (`build_pfs_typos.py`). §26.
- **Realm window, Heroes tab: Turn Met and Experience columns** (2026-11-21, from Inioch's AoWx
  1.37.422; `build_realm_herocols.py`, `AoWEPACK.dpl` `0x558DB000` + `AoWz.exe` `0x0062D600` and the
  `TREALMWIN` form slot). Join turn in THero's padding `+0x9A`, saved as property `0x10060`; old
  saves show "-". Also fixes vanilla's hero scrollbar scrolling the Places list. §25.
- **A hero who spends no points at a level-up is offered the same abilities at the next one**
  (`build_heroskill_keep.py`, `AoWEPACK.dpl` `0x558CE000`; `build_heroskill_race.py`'s gate hashes
  the kept level `[hero+0x4D]`, streamed as THero property `0x400`) — applied 2026-10-29. Any stat
  or ability bought → the next level-up rolls fresh. AI heroes excluded. §2.8c.
- **Combat log shows everything the 2026-10-14 survey found missing** — applied 2026-10-14: deaths,
  rounds, healing, life-steal, spell casts and outcomes, touch outcomes, Cause Fear / Entangle
  Strike rolls, burning/decay ticks, statuses wearing off, siege and missiles, flee, surrender,
  battle result, replays; the failed-touch counter-strike reads "back at". `build_combatlog_lib.py`
  + six `build_combatlog_*.py` packages. §1.11.
- **Tactical move cursor no longer runs away for units without Walking/Flying/Swimming**
  (`build_tc_movecursor.py`, AoWTCPCK call retarget `0x41FB1C`) — 2026-10-15; Big Beetle, Sandworm,
  Giant Slug and Dwarf Mole hovering a wall cycled every cursor, then errored. §19.
- **Combat log stays up ~10 s after a manual battle with its text** (`build_combatlog_linger.py`,
  AoWz.exe) - applied 2026-10-14; v2 2026-10-15: not after auto-combat or a replay. Cleared when the
  next battle starts. Lines state an outcome only once it
  happened; replays use the live wording; cast lines read "spends N mana on". §1.11-1.12.
- **Combat log effect lines print the real RES** (`build_effectroll_res10.py`, one byte) — applied
  2026-10-14; they read 5 too low since the stat doubling. §1.4.
- **Combat log: a landed battle cast of a mod unit spell reads "receives"**
  (`build_combatlog_actions.py` + `_replays.py` v3, a per-spell ability table) — applied 2026-11-03.
  Regeneration, Enmity of Nine Hells, Dwarven Satchels, Mistform, Static Shield and Spectral Wings
  were checked against their class's vanilla ability and read "is unaffected by". §1.11.
- **Combat log: casting points, and the status of Lethe, Threads and Combustion**
  (`build_combatlog_actions.py` + `_replays.py` v4) — applied 2026-11-16. A combat-only spell's cast
  line reads "spends N casting points on"; Curse of Lethe, Thousand Threads and Spontaneous
  Combustion print "falls asleep", "is webbed", "catches fire" instead of "is unaffected by". §1.11.
- **Combat log scrolls to its newest line** (`build_combatlog_autoscroll.py` on `AoWz.exe`, plus a
  flag store in `build_replaylog.py`) — applied 2026-10-14. The scroll now waits for the text
  re-wrap, so it no longer stops one batch short; the multiplayer chat gets the same fix. §1.9.
- **Combat log: manual-combat Wall Crushing hits on a wall** (`build_combatlog_wallcrush.py`,
  `AoWTCPCK.dpl` + `AoWEPACK.dpl`) — applied 2026-10-14. `<unit> crushes Wall for N damage (odds,
  ATK vs DEF)`; the inline roll in `TCAbTouchMoveTE.LastMove` built no combat action. §1.10.
- **"Unit AI": Space hands the selection to the combat AI; Q cycles the selected unit's
  abilities** (`build_unit_ai.py`, `AoWTCPCK.dpl` + `AoWz.exe`), v3 applied 2026-10-10: Q replaces
  v2's right-click (2026-10-03), which is vanilla again; migrates v1 or v2 in place. The AI's
  end-of-turn is diverted; v3.1 2026-10-18: a multi-unit selection is unselected when its run
  starts, so groups move and attack. §18.
- **Q on Spellcasting no longer raises "Invalid SpellID"** (`build_castcursor_guard.py`, AoWTCPCK
  hook `0x41F82F` → `0x43CC00`) — 2026-10-23. `UpdateMoveCursor` read the not-yet-chosen spell (−1)
  while the cursor was on the battlefield. §23.
- **The taskbar shows the hex under the cursor** (`build_taskbar_coords.py`) — 🔨 APPLIED,
  UNTESTED (2026-09-25). "X,Y,Z" at the right end of the message box. Grows `.ibnr` to `0xD000` as a
  tenant above `build_itembanner_hpmv.py`, whose `--undo` now refuses while it is there. §16.
- **The name typed at leader customisation becomes the player name** in network games
  (`build_customize_name.py`) — 🔨 APPLIED, UNTESTED (2026-09-25). Cave `0x0062A480`. §15.
- **The mouse wheel scrolls an open lobby dropdown** (`build_wheel_combo.py`, aowInt) — 🔨 APPLIED,
  UNTESTED (2026-09-25). Wheel helper slot 3, latch 7. §17.
- **The event tab stays put while the cursor is over it** (`build_eventlog_hover.py`, `AoWz.exe` ) — 🔨 APPLIED, UNTESTED (2026-09-25). Retargets the scroll-to-newest call at
  `0x0042336A` to a 22 B cave at `0x0062A400` that skips it when `build_wheel_aowint.py`'s hover
  latch holds this list. Checklist: `07-ui.md` §13.
- **The Magic tab's research line refreshes mid-turn** (`build_magictab_refresh.py`, `AoWz.exe` ) — 🔨 APPLIED, UNTESTED (2026-09-25). The refresh at `0x0042D2CC` also rebuilds
  the research overview (cave `0x0062A440`), and `0x0042D497`'s current-player gate is NOPed.
  Checklist: `07-ui.md` §14.
- **Resuming a multiplayer save with Customize Leaders ticked no longer hangs**
  (`build_mpresume_customize.py`) — 🔨 APPLIED, UNTESTED (2026-09-24). A vanilla barrier bug: the
  host waited for leader customisations that a resumed game never asks for. Hook `0x557E11AA` → cave
  `0x5584D200`. Surgical `--undo`. Checklist: `07-ui.md` §12.
- **Event log: right-clicking a hero level-up event centres on the level-up hex, not the hero** —
  🔨 APPLIED, UNTESTED (2026-09-24). Closes an MP/PBEM leak (vanilla `ViewLocation @0x557857E0`
  followed the hero). Ported from Inioch with two deviations: ⚠ `[event+0x20]` is **not** spare (it is
  the owner's turn stamp that `Execute @0x55785757` compares), so the class grows `0x24 → 0x28` with a
  new property `0x1D`; and the capture retargets `call DistributeLocationEventLog @0x55787F93` in
  `ValidateHeroUpgrade`, not `AddEvent`. VMT slots `+0x18`/`+0x74` repointed, `.reloc` kept; caves
  `0x5584D000` (85 B). `07-ui.md` §11 (checklist there). `build_levelup_eventloc.py` on
  `Ziggurat/AoWEPACK.dpl`.
- **Taskbar button icon** — 🔨 APPLIED, UNTESTED (2026-09-13). Win11 drew the grey placeholder on the
  button, which belongs to Delphi 3's hidden `TApplication` owner window. ⭐ **The defect is narrower
  than "no icon": a live probe found `ICON_BIG` already set and byte-identical to `MAINICON`, while
  `ICON_SMALL` and `GCL_HICONSM` were 0.** `Forms.TApplication.CreateHandle @0x4133ACB0` sends
  `WM_SETICON(ICON_BIG)` to the owner window itself at `0x4133ADC0..0x4133ADD3`, gated on
  `Controls.NewStyleControls` (`[0x413E2504]` → BSS `0x413E3738`), which is true at runtime. All three
  `TApplication` senders push wParam 1 — **D3 never sends `ICON_SMALL` at all** — and nothing imports
  `SetClassLongA`. The taskbar resolves `ICON_SMALL2 → ICON_SMALL → GCL_HICONSM`; the `ICON_SMALL`
  send is the change, `ICON_BIG` is belt-and-braces. Delivered by **retargeting the existing
  `call Forms.TApplication.Initialize`** (`0x004599DE` game, `0x0042EE52` editor — 4 bytes of operand,
  nothing displaced) to a 96 B cave that tail-jumps to the real thunk. ⭐ `user32!LoadIconA` and the
  `'MAINICON'` literal come from **vcl30.dpl** via the rebase delta `[<GetExeName IAT slot>] −
  0x4133C0F8` — `LoadIconA` is in no exe's IAT. (`SendMessageA` *is* in the editor's, 1 of 19 user32
  imports; it goes through vcl30 anyway to keep one cave body across all four files.) `07-ui.md` §8.
  `build_taskbar_icon.py` on `Ziggurat/AoWz.exe` + `AoWDevEd.exe`, then
  **`build_zigeditor.py --apply`**.
- **Hero level-up dialog: Add now acts on the column that actually holds the selection** — 2026-09-10.
  ⚠⚠ `cave_fill` (= `PopulateLists`, which Add **and** Remove call) reset the cached `activecol` to 0
  on every repopulate while leaving each list's published `Selected` alone, so after any Add the
  cache pointed at column 0 and `AddAbilityBtnClick` read a `Selected` of −1 and did nothing. It was
  unrepairable by re-clicking because `TAOWListBox.CheckMouseDown` fires `OnChange` **only when the
  clicked row differs from `Selected`**. Two symptoms, one bug: no second level of a multi-level
  ability (the only path to Vision III is a second Add on a row the hero already partly owns), and a
  dead Add after an Add+Remove. **Rule: derive the active column by scanning for `Selected ≠ −1`;
  never cache which column a button acts on.** ⚠ Not caused by the same day's `cave_setfmax` scroll
  sync, which was kept — byte-proved by diffing `.hcol` against the 2026-09-09 staged exe. `07-ui.md`
  §2.4a. `build_herodlg_columns.py` on `Ziggurat/AoWz.exe`.
- **Hero level-up dialog: 800×508 (7 rows/column); on a small screen box B loses rows from the
  bottom instead of sliding over box A** — 2026-10-02, player report at 640×480. ⚠ The engine's
  clamp is shift-then-pin (`TAOWWindow.SetSize 0x59808CE4`, `TAOWPanel.SetSize 0x5981D358`), not
  "reset to 0": a box that fits but sits too low is moved up over its neighbour. `cave_geom` now
  computes the dialog's clamped height and fits box B under its fixed top. Narrowed 960 → 800 wide on
  2026-10-04 (player report: Done off screen) so 800×600 is never clamped; at 640 the Magic column
  and Cancel are still off the dialog. `07-ui.md` §2.5. `build_herodlg_columns.py` on `Ziggurat/AoWz.exe`.
- **Hero level-up dialog: each column owns its own scrollbar** — 2026-09-10. ⚠⚠ One DFM ident fixed three bugs at once: the four cloned Cost lists carried the
  donor's `VScrollBar = AvailableAbilitiesSB`, so the wheel over any Cost column drove column 0,
  `TAOWListBox.Update` dragged those costs back on every repaint, and `AvailSB2..5` were never
  positioned or made visible (only the list that *references* a bar runs `TAOWListBox.SetSize`'s
  show/place/feed path). **When cloning a DFM component, audit its ident properties for references
  to the donor's siblings** — handler names are meant to be shared, control references are not.
  `07-ui.md` §2.2a. `build_herodlg_columns.py` on `Ziggurat/AoWz.exe`.
- Unit-window party arrows, every entry path — 2026-09-03. ⚠⚠ **v1 crashed on every arrow click
  for a unit of the map-selected army** (fixed 2026-10-21): the click caves resumed vanilla on the
  last byte of their own `jmp rel32`. `07-ui.md` §3; the trap and an all-binary sweep in
  `12-re-toolchain.md` §5.2d.
- Combat log — spell labelling (live tactical), touch attacks, effect-landing roll
- Mouse wheel — editor Win32 scrollbars — 2026-09-02
- 12 added hero faces moved into the right resolution set (`H_Faces` 79 @103×128, `_H_Faces` 79 @52×64) — 2026-09-04

### Editor — `08-editor.md`, `Map_Generator.md`
- **The editor's main window reworked** (`build_deved_layout.py`, applied 2026-11-26): one-row
  toolbar with an Unexplored toggle beside Fog of War, a 524-px sidebar whose grids show 6 columns
  instead of 4, and a top row with the Scanner (a 200-px square) at the left and the Tiles tab's
  tool buttons beside it; the File / Developer / Help labels are gone. `08-editor.md` §21.
- **Rank tabs offer only what the lower ranks do not give** (`build_deved_medalfilter.py`, applied
  2026-10-20): the Ability Editor on Copper/Silver/Gold/Heroic hides single-level abilities a lower
  tab holds and lists levelled ones at the next level up; Add grants that level; abilities that
  need Strike count Strike held by a lower tab. `08-editor.md` §18.
- **Ability lists in category columns** (`build_deved_abcolumns.py`, applied 2026-10-20): Ability
  Editor and Hero Properties split into Wayfaring/Resistances/Melee/Ranged/Magic(/Effects) columns;
  Settings > Abilities grouped under headings. Table = `herodlg_cats.py` + the script's EXTRA.
  After a table edit: dry run reads OLDER TABLE, `--apply` re-bakes it in place, then
  `build_zigeditor.py --apply` (2026-11-20: Thunderstrike `0x21` moved from Magic to Ranged). `08-editor.md` §19.
- **Settings > Spells under caster-family headings** (`build_deved_spellgroups.py`, applied
  2026-11-28): Enchanter / Ritualist / Conjurer / Evoker (/ None), alphabetical within each, from
  spell byte `+0x23`; a Caster change moves the spell to its new heading. `08-editor.md` §22.
- **Map Settings > Sphere picks takes any number from 0 to 7** (`build_deved_spherepicks.py`, applied
  2026-12-03): two DFM bytes (Increment 2 → 1, MinValue 3 → 0); the engine and the game already
  handle any cap, so neither was patched. `08-editor.md` §24.
- **A "Powerlevel" readout on Unit Properties' Heroic tabs** (`build_deved_powerlevel.py`, applied
  2026-12-13 at the owner's request): on Heroic 1–3 a label under the stat spinners, "Powerlevel:
  4.25", the option's worth by `14-ability-ratings.md` (whole twenty-fourths of a point; the file's
  Marksmanship, Thaumaturgy, Channeling and Mental Discipline cases carried), worked out again on
  every fill, spinner change and Ability Editor return. A readout only: nothing is saved. The
  script's table is read back against the ratings file on every run; `--apply` refuses while they
  differ. Form instance 0x30C → 0x310, so `build_deved_heroicchoice.py` reads its H1 as foreign
  while this is installed: undo this first. 2026-12-14: the owner's "External exception C000001D"
  on opening a unit was this script's first build (the hook had taken the fill's tail and left a
  return address on the stack); fixed by hooking the five-byte call alone, applied, and the open
  path proved in a hidden copy on both builds. The readout itself was seen working there the same
  day: right figures on Heroic 1–3 for four units, the label hiding on None, and the refresh on a
  spinner change and on the Ability Editor's return; only its painted pixels were not captured
  (`08-editor.md` §26, which also has the route to a unit editor). 2026-12-15: it counts the four
  rank owners only, the Always tab having left with the set (`build_heroic_always_off.py`).
- **Drop a picture on the editor to rebuild the level being viewed** (`build_deved_pngdrop.py` +
  `Zig Modding Tools\zig_pngmap.py` / `zig_pngcrop.py`) — applied 2026-10-07. Confirm, then a crop
  window with preview and Mountains / Hills / Desert sliders; terrain, mountains and hills are read
  from the picture's own colours and ruggedness. Hook `0x004280EB`, code in `.mtb`'s dead TMAINFORM
  master. `08-editor.md` §17.
- Editor **autosave**: every 5 min, if the map was edited since the last one, the open map goes to `Autosave\Autosave 1..3.hsm` in the map's own folder (v3, 2026-10-03; unsaved maps: `Scenario\Autosave\`) (oldest overwritten); the user's file, title and modified flag are untouched. Applied 2026-09-27: `build_editor_autosave.py` on `Ziggurat/HSEPack.dpl` only, §8. ⚠⚠ `THSEngine.SaveHSM` clears the modified bit itself (`TAoWHSMap.ReadWrite`), so any cave-made save must restore it.
- Editor **hex groups + area copy/paste**: Shift+right-click toggles a hex into a group (purple 3-D hex glow, `General.ilb` ids 60/61); Ctrl+C / Ctrl+V keep the group's shape; Esc clears everything, a plain left-click drops the group (vanilla's deselect key is Space, not Esc). Armies, cities and events stay behind. `build_editor_hexgroup.py` on `Ziggurat/HSEPack.dpl` (section `.hxg`), §7. ⚠ `.hxg` sits after `.rgt`: undo it before retuning the render gate.
  §7.1 adds a cursor-following paste ghost and 60°-per-notch wheel rotation (the wheel arrives via a
  `SetWindowLongA` subclass of the map window, which only works because nothing above `THSMEdit`
  has a scroll style). ⚠⚠ §7.2: the first build **double-freed** map objects — a group member that
  was also plain-clicked landed in the selection twice and Del/Ctrl+X freed it per entry, smashing
  the Delphi heap free-list (the AV lands in VCL30's allocator, far from the cause). Fixed by making
  `THexagonSpriteSelection.Select` idempotent.
- **Developer > Delete Unused Items; several editors at once; negative item stats; the validation
  circle** — 🔨 APPLIED, UNTESTED (2026-09-25): `build_deved_heroprune.py` (now both prune items),
  `build_deved_multi_instance.py`, `build_deved_itemneg.py` + `build_deved_itemhpmv.py` minima,
  `build_deved_valcircle.py`; `AoWzEd.exe` rebuilt. §16. ⚠ Heroprune's strip now stops at
  `0x0058F100` and no longer wipes the Game Settings tab. ⚠ A `build_deved_itemhpmv.py` re-apply zeroes
  `build_deved_goto_sites.py`'s cave: re-apply that after it.
- Editor **Go-to (Items / Heroes tabs) finds an item or hero inside an exploration site** and
  centres on the site. 🔨 APPLIED, UNTESTED (2026-09-25): `build_deved_goto_sites.py` on
  `AoWDevEd.exe`, which derives `AoWzEd.exe` itself, §15. The two "no location" tests (`0x0042CD44`,
  `0x0042CDE0`) become calls into a 247 B cave at `0x0059BB00` in `.nmg`'s top slack. ⚠ A
  `build_deved_newmapgen.py` rebuild would zero that cave: re-apply after one.
- Editor **Open/Save Mapset defaults to the engine's own data root** instead of the Windows folder
  MRU when `AoWEd_LastDirs.ini` has no `Set=` line. 🔨 APPLIED, UNTESTED (2026-09-11):
  `build_dlgdirs.py` v3 on `Ziggurat/HSEPack.dpl`, §2.2. ⚠⚠ **This closes a real data-loss route**:
  the mapset the Set dialog opens decides where all eleven `.pfs` files are written
  (`THSEngine.LoadHSS @0x5560F75C+0x2F` → `engine[+0x44]` → `ExtractFilePath`), and on 2026-09-10 the
  MRU fallback put an ability edit into the **vanilla** `<root>\Release\`. Data root =
  `[[THSSEdit+0x24]+0x2C]` = `Engine.TEngine.FStartupDirectory`, reached off the instance the hook
  already has because **HSEPack.dpl imports nothing from AoWEPACK.dpl**, so the usual IAT-delta trick
  has no anchor. Cave `engdir 0x5564E07D` + `DIRBUF 0x5564E520` in `.dlgd` page slack (VirtualSize
  `0x520 → 0x630`); 34 raw bytes left there. ⚠ `Map` must never reuse `[edi+0x24]` — `THSMEdit` is a
  different class. ⚠ `AoWDevEd.exe`'s half is byte-identical to v2 and was deliberately not rewritten,
  so **no `build_zigeditor.py` propagation is needed for v3** — but the script never mentions that
  two-step and any future exe-touching version does need it (§2). ⚠ Every `engdir` failure falls back
  to the **MRU**, i.e. into the trap; a missing `Ziggurat\Release\` is one such case and is
  undetectable from the cave, so the static pass is not a behaviour pass.
- Editor **Developer > Delete Unused Heroes** — prunes the open map's hero roster to
  (placed on the map) ∪ (leaders), with a counted Yes/No/Cancel confirmation. 🔨 APPLIED, UNTESTED
  (2026-09-08): `build_deved_heroprune.py` on `AoWDevEd.exe`, §10. The predicate is the engine's own
  — `hero[+0x04] == 0` (`TEObject.Owner`) and not `IsClass(TLeader)`; `Owner` covers tile armies,
  city garrisons and site defenders in one test. Cave `0x0058E3A0` in `.ctp`'s zero tail, no new
  section, file length unchanged; `TMainForm`'s method table relocated a second time (134 → 135).
  ⚠ `build_deved_terrainpal.py --apply` over this is a **safe no-op** (it guards on `.ctp` already
  existing). The hazard is *deleting* `.ctp` to re-run terrainpal — that destroys this **and**
  toolbar_trim. ⚠ `build_deved_toolbar_trim.py --undo` is refused while this is applied; undo
  heroprune first.
- Editor **Developer > Game Settings folded into Map Settings as a "Game" tab**, menu item hidden.
  🔨 APPLIED, UNTESTED (2026-09-12): `build_deved_gamesettings_tab.py` on `AoWDevEd.exe`, §11.
  ⭐ **The form is REPARENTED, not rebuilt** — `TGameSettingsDlg` is constructed as a never-shown
  form owned by Map Settings, a fresh `TTabSheet` goes into `MainPageControl`, and the embedded
  form's `ClientPnl` gets `Parent := sheet / Align := alClient`. No DFM grows, no RCDATA moves, no
  field table is touched; the whole patch is **four rewritten `call rel32` operands** (`0x004230E8`,
  `0x00423730`, `0x0042315F`, `0x004284B2`) into one 216-byte cave at `0x0058F280` in `.ctp` page
  slack, plus one dword `G_GSDLG 0x004E0520` in `.dlgd` page slack. ⚠ `sheet.Parent :=` is **not** a
  substitute for `SetPageControl` — `TTabSheet` does not override `SetParent`, and `FPages` is only
  touched by `InsertPage`, so Parent alone gives a panel with no tab; `SetPageControl` is not
  imported and is reached by the IAT-delta idiom (`[0x00432210] + 0x309C0`, **recomputed from
  `vcl30.dpl` and asserted on every run**). ⚠ A Delphi virtual constructor takes `AOwner` in **ECX**,
  not EDX — `DL` holds the alloc flag. ⚠⚠ `build_deved_heroprune.py` zeroes `.ctp`'s whole tail on
  **both `--apply` and `--undo`** (`--apply` strips in place first) and will destroy this cave
  silently — the editor then AVs at **startup**; `.ctp` apply order is now terrainpal →
  toolbar_trim → heroprune → gamesettings_tab. ⚠ Inherited vanilla defect made newly reachable (not fixed):
  `0x0042E052` uses `@LStrPos` (first `'.'`), and `[THSMEdit+0x1E4]` is a **full path**, so a map
  under a dotted directory is truncated on every Map Settings OK.
- Editor **Item Properties gains Hit Points / Movement spinners + their stat icons**, authoring
  `item+0x4A` / `+0x4B` (the bytes `build_item_hpmv.py` added). 🔨 APPLIED, UNTESTED (2026-09-13):
  `build_deved_itemhpmv.py` on `AoWDevEd.exe`, §12. **Controls are created at RUNTIME, not cloned
  in the DFM** — the RCDATA cannot grow (one pad byte to the next form), a DFM-named `OnChange`
  needs a published method or `TReader` rejects the whole form, and the load path is four unrolled
  sequences with no loop to extend. Three rewritten `call rel32` operands (`0x004137DC` and
  `0x0041389F` → `cave_enter`, `0x004133AE` → `cave_load`) into a 644-byte cave at `0x00599000` in
  `.nmg` page slack, plus a **length-neutral** DFM re-pitch of 16 Int8 values (32 px → 24 px row
  pitch, spin Height 26 → 22) that opens rows at y 112 and 136 inside the unchanged 161 px panel.
  ⚠ `TSpin.EditorEnabled` is **`+0x140`**, not `+0x120` (that is `AutoSelect`), and a fresh TSpin is
  **not** blank — `Create` sets `MaxValue := 0x0FFFFFFF`. ⚠ `SetValue` clamps via `CheckValue` and
  its `SetText` raises `EN_CHANGE`, so with `MinValue 0` a negative bonus can be clamped to 0 by the
  UI — identical to the four existing spinners, owner's call. ⚠ It does **not** fire merely on
  opening: `cave_enter` and the first `cave_load` run before `ShowModal`, so `FHandle = 0` routes
  WM_SETTEXT to `DefaultHandler` (no `EN_CHANGE`) and `TCustomEdit.CNCommand @0x4134FA54` also gates
  on `FCreating`. It needs a post-show `UpdateControls` or a spin click, and `Edit` Assigns back only
  on `mrOk`. ⚠ No "already built?" test on
  purpose: the form is `Create → (Edit XOR Execute) once → Free` at all eight construction sites, and
  a `G_FORM == form` skip would pass on a *new* form at a *recycled* address holding *freed* spin
  pointers. `ItemTypeBoxChange` is deliberately not a
  hook, so changing item type keeps HP/MV while resetting ATK/DEF/DAM/RES (`TItem.SetItemType`'s own
  asymmetry).
  The **icons** are `TImage`s cloned verbatim from `THEROEDITFORM`'s `Image11`/`Image12` — the art
  was already in the binary, so nothing was authored. Because the RCDATA cannot grow, the **whole
  `TITEMEDITFORM` resource was relocated** to `0x00599400` (9958 B) and its directory entry
  repointed; `.nmg` `0x6E00 → 0x8C00` (both sizes), SizeOfImage `0x19A000 → 0x19C000` (**RVA space —
  not `0x59C000`, which folds in ImageBase**), file `0x192200 → 0x194000`. No field-table or
  instsize change (40 entries / `0x284`): `Panel1` is already a DFM component with no published
  field, so `FieldAddress` returning nil is harmless. All six rows' geometry is now **derived** from
  `ROW_PITCH`/`SPIN_H`, icon Tops included (`spin + (22−height)//2` → 114 and 139; ⚠ `Image11` is the
  H17 control and `Image12` the H16 one, despite its 32×15 bitmap).
  ⚠⚠ `build_deved_newmapgen.py --apply` **rebuilds `.nmg` in place**, which now erases the cave *and*
  a **live resource** — Item Properties then fails to open with a `TReader` error. The script
  recognises that as a **damaged** state and `--apply` repairs it (`--undo` is reachable from it too);
  an earlier build asserted instead and was unrecoverable in both directions. The hazard is **latent**:
  newmapgen's `--apply` refuses while applied and its `--undo` is surgical and leaves `.nmg` alone.
  ⚠⚠ The old bytes stay in `.rsrc` at `0x0697A8` as the **master this script rebuilds from**, so an
  edit made only to the live `.nmg` copy is silently reverted on the next `--apply` — and the verify
  path prints `DRY RUN`, not a diagnosis. Dead-master register + scanner inventory in
  `12-re-toolchain.md`; `build_editor_spinners.py` now reports **18** sites because it scans the
  whole file and finds both copies.
- Editor **Settings > Abilities / Spells: UP/DOWN arrows move the list selection.** 🔨 APPLIED,
  UNTESTED (2026-09-14): `build_deved_listarrows.py` on `AoWDevEd.exe`, §13. ⭐ The root cause is a
  **reusable finding for any "keyboard does nothing in the editor" report**: `TMainForm.FormCreate`
  installs an `Application.OnMessage` filter (`[App+0x9c]` = Code `0x004280DC`, `[App+0xa0]` = Data,
  assigned at `0x00428630`) that accepts WM_KEYDOWN for VK `0x25` LEFT / `0x27` RIGHT / `0x26` UP /
  `0x28` DOWN, forwards them to `[TMainForm+0x22C]` (HSMEdit) as map scrolling and sets
  `Handled := True`. `TApplication.ProcessMessage` calls `OnMessage` **before** `IsKeyMsg` /
  `TranslateMessage` / `DispatchMessage`, so the focused control never receives the key — which is
  why clicking works and arrows are inert. Hook `0x0042812F` (5 B `3b 70 5c 75 23`,
  `cmp esi,[eax+0x5c]` = the `Screen.ActiveForm` test) → a 57 B cave at **`0x0052D640`** in `.mtb`
  page slack (453 B free at `0x0052D63B`; VirtualSize `0x4C63B → 0x4C800`, Characteristics
  `0x40000040 → 0x60000040` for MEM_EXECUTE). The cave passes the key through when `TMsg.hwnd`
  (`[ebx+0]`) equals `AbilityListBox`'s or `SpellListBox`'s `FHandle`, else runs vanilla.
  ⚠ **Do not hook `0x00428128`** — that 5-byte `mov eax,[0x432220]` is the obvious site and strands
  the type-3 `.reloc` fixup at `0x00428129` mid-rel32. ⭐ **No refresh code is needed**: the native
  LISTBOX sends LBN_SELCHANGE for keyboard moves as for clicks, and
  `StdCtrls.TCustomListBox.CNCommand @0x41352984` turns NotifyCode 1 into `TControl.Changed` +
  `@CallDynaInst bx=0xFFF0` = `Click` → `OnClick`, so one hook serves both lists. Offsets from
  `TMainForm`'s field table `0x00425D92` (305 entries): `+0x4A0` AbilityListBox, `+0x4DC`
  SpellListBox, `+0x22C` HSMEdit; `+0xCC` = `TWinControl.FHandle` — **a wrong one is silent.**
  Second, separate fix behind `--part guard`: `SpellListBoxClick @0x0042BF60` guarded on the wrong
  listbox (`0x0042BF92` read `[ebx+0x4a0]` then worked off `[ebx+0x4dc]`), so the Spells panel stayed
  blank until an ability had been selected — one byte at `0x0042BF94`, `A0 → DC`.
  ⚠⚠ Two-step: `build_deved_listarrows.py --apply` then **`build_zigeditor.py --apply`**.
- Editor **Settings > Spells gains a "Caster:" drop-down** (None / Evoker / Conjurer / Enchanter /
  Ritualist) authoring spell byte `+0x23`, the caster family that the AoWEPACK half streams as
  `Spells.pfs` tag `0x12`. 🔨 APPLIED, UNTESTED (2026-09-25): `build_deved_casterfamily.py` on
  `AoWDevEd.exe`, §14. The label and combo are runtime controls, built once on the first spell click.
  Hook `0x0042C0B8` (the tier `SetValue` `call rel32` in `SpellListBoxClick`) goes to a 341 B cave at
  `0x0052D6A0` in `.mtb` page slack. `G_COMBO`/`G_ID` sit at `0x004E0700`/`0x004E0704` in `.dlgd`
  page slack. The layout is four length-neutral Int16 values in the live TMAINFORM: GroupBox3
  H185→217, and GroupBox4 / GroupBox5 / SpellInfoGroup each down 32. ⚠⚠ The cave needs listarrows'
  `.mtb` VirtualSize and MEM_EXECUTE, so `build_deved_listarrows.py --undo` breaks it; undo this
  first. ⚠⚠ Two-step: `--apply` / `--undo`, then **`build_zigeditor.py --apply`**.
- In-game **item banner shows Hits / Moves bonuses** beside the four combat ones. 🔨 APPLIED,
  UNTESTED (2026-09-13): `build_itembanner_hpmv.py` on `AoWz.exe`, `07-ui.md` §9.
  `TItemBanner` lives **only in the game exe** — not in any `.dpl`, not in the editor.
  `IBannerPopupShow @0x00406AE8` renders the four bonuses as four **unrolled** ~0x7A-byte blocks on a
  2-column grid (`esi` from `0x1E`, `+0x32`, wrap at `0x82`; `y` from `0x64`, `+0x14` per row), so
  this is a cave, not a table edit. New RWX section `.ibnr`; `TITEMBANNER` grown 7411 → 9469 B by four
  components cloned from `TUnitBanner` and relocated into it; field table 13 → 17, instsize
  `0x78 → 0x88`. `cave_hpmv` 328 B @ `0x00632700` (hook `E9` at `0x00406D7D`), `cave_clamp` 40 B @
  `0x00632848` (hook at `0x00406E21`). **The icons already existed** — `Int\Icons.ILB` id 4 (Hits) and
  `Int\IconMove.ILB` id **16** (Moves, 32 px wide, so its icon sits at `esi+0x03`, not `esi+0x0A`).
  ⚠ `Int\Icons.ILB` id 5 is **Mana**, not Movement.
  ⚠⚠ **A new control is constructed VISIBLE** (`TAoWComponent.Create @0x59802318` writes
  `[esi+0x75]=1`) and `SetVisible` walks no child list — which is why vanilla opens with an
  eight-call `SetVisible(False)` sweep at `0x00406B39`. The first build omitted the four new controls
  from that reset and **every static check passed**; stale icons would have persisted between items.
  The four hides now sit at the head of `cave_hpmv`, proven equivalent to a third hook by a
  branch-target sweep (every edge into `[0x406B89, 0x406D82]` originates at ≥ `0x00406B9C`).
  ⚠ The popup height clamp was raised from a flat `0xC8` to `max(200, y+60)` — **bit-identical for
  every `y ≤ 140`**, but without it a 5-stat item left the ability list 6 px tall, i.e. zero rows.
  ⚠⚠ `.ibnr` consumed the **last free section-header slot** (table at `0x1F8`, 13 × 40 ends at
  `0x400` = SizeOfHeaders exactly). No 14th section is possible; a future exe feature must squat in a
  measured zero tail or `--undo` this first. `add_section()` asserts rather than corrupting CODE.
- Editor toolbar **trimmed to one captioned row** — `File |` New Open Save "Save As" · `Developer |`
  "Open Mapset" "Fog of War" · `Help |` About; 3 labels + 24 buttons deleted and the `MBRowB` panel
  removed, so the map view starts 31 px higher. 🔨 APPLIED, UNTESTED (2026-09-06):
  `build_deved_toolbar_trim.py` on `AoWDevEd.exe`. In-place shrink of the live `.ctp` `TMAINFORM`
  DFM (`0x6065C → 0x5F644`), resource-entry `Size` only, no section header touched; surgical
  `--undo` from `backups\AoWDevEd.TMAINFORM.pre-toolbartrim.dfm` — ⚠⚠ **that snapshot no longer
  exists** (it was in `<root>/backups/`, deleted 2026-09-10), so this `--undo` currently has nothing
  to restore from. ⚠ Its `--undo` is **refused while
  heroprune is applied** (the live DFM is `0x5F6A0`, not the trimmed `0x5F644`) — undo heroprune
  first. ⚠ Deleting `.ctp` to re-run `build_deved_terrainpal.py` resurrects the deleted buttons.
- Editor `File > New` → **New generated map** — the Ziggurat Map Generator behind a twelve-dial
  panel. 🔨 APPLIED, UNTESTED (rebuilt 2026-09-06 for the twelfth dial, Hills):
  `build_deved_newmapgen.py` on `AoWDevEd.exe`, cave section `.nmg` @ `0x00593000`. The 2026-09-05
  eleven-dial build was driven end-to-end by an automated click-through; this one has not been.
  ⚠ Its info box lost its last third whenever a map had been generated that session — fixed
  2026-09-06, and that specific regression is item 1 of §9.5's checklist.
- Map generator: **mountains bid on steepness rather than altitude, the Mountains dial is a share
  of the land (its old High and Very High were the same number), and hills are placed** — no binary
  patch, `Zig Modding Tools/zig_mapgen.py` + `zig_hsm.py`. 2026-09-06. Verified across 69 generated
  maps read back from the written `.hsm`; never opened in the editor.
- Map generator: **water gets a 1–3 hex flat shore, and mountains form thin sweeping ranges rather
  than clumps** — `zig_mapgen.py`, no binary patch. 2026-09-06. `shore_buffer()` bars every overlay
  from a varying-depth band beside sea, lake and river; the ranges follow a narrow corridor around
  the planned crest and are made LONGER (`extend_crest`) rather than wider when the dial asks for
  more. Measured with the new `--metrics` report over 5 seeds × 2 sizes: mean range width
  5.36 → 1.94 hexes, overlay within two hexes of water 21.8 % → 4.9 %, the dial's own share hit to
  0.01 pp. ⚠ At Very High (45 % of land) the corridor saturates and the ranges necessarily merge.
  Never opened in the editor.

### Terrain & movement — `09-terrain-movement.md`
- **Party movement is no longer shown or planned as at most 50** (`build_army_mp_cap.py`, applied
  2026-11-29). Vanilla's `TArmy.MovePoints` / `TArmy.Moves` and the AI groups' two minimum
  routines started their minimum at 50, which the Party panel, the later turns of a planned path,
  `build_chasm_climb.py` and the AI read; real movement was never capped. They now start at 127
  (an empty AI group still answers 50). Four in-place edits, surgical `--undo`.
  `build_chasm_climb.py` caps its wait-out climb cost at 127 to match (2026-12-06), since a path
  step's cost is a signed byte.
  `09-terrain-movement.md`, "Party movement above 50".
- **Fire Storm: desert hills burn to lava; half the lava is temporary** (`build_firestorm_lava.py`)
  — applied 2026-11-05. Hills (and any decor that refuses lava) burn and the hex becomes lava; each
  new lava hex is temporary on a d2, shimmering and reverting to desert on a 25 % roll at each of the
  caster's turns. Slot `0x558E0000`. Undo it before `build_awaken_volcano.py` and
  `build_gripofwinter.py`. Notes: `09-terrain-movement.md`, "Fire Storm: hills burn, half the lava
  is temporary".
- **Earth/Rock edits can no longer leave fog stuck** (`build_los_terrain.py` v6) — applied
  2026-10-04. Fog add/subtract read a per-hex "blocks sight" snapshot (`[field+0x1B]&0x80`) that
  only the full fog rebuild writes; a terrain change marks the map and the next frame rebuilds if
  any hex's Earth/Rock status changed. Exploration still reads live terrain. Fixes editor hexes
  stuck visible/fogged after painting Earth/Rock, and signs/towers that went unselectable with fog
  on (vanilla `CanSelect` refuses fogged structures — kept by ruling). Cave 3 `0x55852000`, call
  retargets `0x557724FB`/`0x55778A6A`. Whole-script `--undo`. Notes: `09-terrain-movement.md`,
  "Earth and Rock block sight".
- **World-map sight follows the straight line** (2026-11-27): a hex is seen and explored when the
  straight line from the army, city or tower to it crosses no Earth or Rock, as in battle sight
  since 2026-11-26. A lone Earth or Rock hex now hides a widening wedge behind it, and a gap in a
  wall shows a fan. Before, two bent hex paths were tested and either counted, so armies saw round
  corners in cave tunnels. Mantle of Gloom is charged along the line. `build_los_terrain.py` v8
  `los_core` (`AoWEPACK.dpl` `0x55820010`). Notes: `09-terrain-movement.md`, "Earth and Rock
  block sight".
- **Earth/Rock painted on surface Water/Ice no longer crashes the editor**
  (`build_isohex_replace.py`, HSEPack.dpl) — applied 2026-10-04. The isometric brush re-skinned the
  water hexagon with wall art; it now re-skins only a hexagon of its own class and otherwise
  replaces it. Hook `0x55619C30`, cave `0x5561C800`. Surgical `--undo`. Notes:
  `09-terrain-movement.md`, "Earth/Rock brush on surface Water/Ice".
- **Snow and Desert cost walkers +1; Frostlings and Snow Concealment walk Snow, Azracs and Desert
  Concealment walk Desert, at the Grass cost** (`build_race_terrain_move.py`) — 🔨 APPLIED, UNTESTED
  (2026-09-27; Concealments 2026-11-09). Five walking-family tables,
  Road and Structure exempt, Flying untouched; applies in tactical combat too (AoWTCPCK builds its
  tables through the same function); race cave `0x55851880` from the entry of
  `CreateMovePointTable` (`0x5577FDC4`, 6 B). Surgical `--undo`.
- **Flying between map levels** (`build_fly_levels.py`) — applied 2026-09-26; the click crashed until
  2026-10-13 (`fly_dir` passed a level index as the map container). Flying is clickable only when a
  flight is possible (2026-10-13). Clicking Flying flies the selected units one level up (Sky/Chasm
  above) or down (standing on Sky/Chasm, no Earth/Rock below); each needs 4 MP and spends all, with
  a wind gust; a
  Yes/No/Cancel prompt when both are valid. A flying transport (Air Galley, Dwarven Balloon, Guild
  Zeppelin) carries non-flyers: only the transport is checked (2026-09-27). Card text row in
  `build_pfs_typos.py`.
  VMT `+0x98`/`+0xB4` of `TMovementAbility`, `ValidPath` epilogue `0x55746979`, `MovedTo` clamp
  `0x55780343`; cave `0x5584F800`, BSS `0x558FAA30..0x558FAAF8`. Surgical `--undo`. Record:
  `09-terrain-movement.md`, "Flying between map levels".
- **World-map group move: plan front-first, pass over parties that are leaving**
  (`build_group_move_map.py`) — 🔨 APPLIED, UNTESTED (2026-09-25). Parties are planned in route-length
  order, and a later party may route through an earlier one that leaves its hex this turn. Merging
  on arrival and partial moves were already vanilla. Inioch's 1-byte "dropped-party" patch is the
  road-building check and was not applied. Checklist: `09-terrain-movement.md`.
- **Tactical group move: plan front-first, cluster around the clicked hex** (`build_group_move_tc.py`)
  — applied 2026-09-24, v2 2026-10-15, v3 2026-11-29, v4 2026-12-04, v5 2026-12-07. Box-selected units are planned one after another in the order
  they will move, so a column goes down a one-hex corridor instead of detouring. The first unit takes
  the clicked hex; later units take the free hex nearest it (within 3), nearest to themselves within a
  ring. v1 queued them back along the leader's route, which lined them up (owner's report
  2026-10-15). One unit with no route no longer cancels the whole order: vanilla's confirm test
  needed a path for every unit, now the click confirms when it lands on the previewed hex and the
  stuck units stay. A unit short of movement stops at its reach. v3: a selected unit that cannot
  take a step (no movement left, or too little for its first hex) stays and blocks; v2 let later
  units plan through its hex, so they stopped behind it and did not move (owner's report
  2026-11-29). v5: a reserved destination now really bars later routes. The pathfinder asks a hex's
  objects only when the hex carries movement flag `0x2000`, which a hex holding only a reservation
  marker never had, so later units were routed across (and, cut short by reach, onto) hexes earlier
  units would stand on, and stopped before their first step even with full movement (owner's
  reports 2026-12-04 and 2026-12-07, watched in his PBEM battle). v4's fix hooked the marker's
  `UpdateMapField`, which the engine never calls for a marker; v5 restores that slot, and `c_calc`
  sets the flag on the reserved hexes around each of the planner's path calls. Includes Inioch's
  walk-through-vacated-hexes and starting-hex-cost fixes. AoWTCPCK zone `0x439800`–`0x43A3FF`, eight
  sites, surgical `--undo`. `09-terrain-movement.md`, "Tactical group move".
- **Path of Frost leaves lava alone** (`build_pathoffrost_nolava.py`) — 🔨 APPLIED, UNTESTED
  (2026-09-24). An unowned hand-edit (`call 0x5580BFA0` at `0x55780231`) made the ability turn lava
  into wasteland on every level. The owner ruled that only spells and altars do that, so the script
  restores the vanilla land arm; `PathOfFrostTerrainChange` is byte-identical to vanilla again. The
  cave is dead but kept for `--undo`. Checklist: `09-terrain-movement.md`, "Path of Frost leaves
  lava alone".
- Chasm & Sky — movement rows, spell/ability guards, tile art v2
- ⭐ **Chasm & Sky edges v3 — dissolves and the long cliff** (`build_skychasm_edges.py`, `09-terrain-movement.md` §"Chasm & Sky" step 8), 2026-10-03, rendered live in AoWzEd. Water/Ice and CaveWater dissolve into the void instead of a sandy coast / a hard line; land hangs the game's own Earth-wall strands, recoloured into the void,, drawn slice by slice by the void hexes (VMT `Show` slot). ⚠⚠ The water shore is drawn twice in vanilla (parent `TLowerIsometricHexagon.ShowDynamic` draws grass sand first) — a dithered replacement needs the parent pass skipped. Toolkit: `re_tools/hexfield.py` (engine-order hex-field renderer, ILB record writer, multi-run RLE encoder).
- Dense Sky variant retired (`build_sky_dense_retire.py`, 2026-10-03) — barred pixels; the owner called it too busy. — superseded 2026-11-19 by AoWx's Sky pictures
- ⭐ **AoWx's animated Sky, Clear Sky and Chasm** (2026-11-19, `09-terrain-movement.md` §"Chasm & Sky" step 9) — Sky shows stars and drifting clouds over a faint 0.6-size wrapping image of the level below; Clear Sky (a second Sky: same terrain 0x0E, 4 pictures, its own editor button) shows the level below strongly; Chasm is a dark pit with occasional grey crack flashes. AoWx 1.37.433's renderer relocated into `build_sky_parallax.py`'s slot (`build_aowx_sky_render.py`), pictures in `Release.hss` (`build_aowx_sky_art.py`), brush in HSEPack + AoWEPACK (`build_clear_sky_brush.py`), button (`build_deved_clearsky_btn.py`); Ziggurat parallax (2026-10-15) replaced. Rendered in AoWzEd and AoWz.exe. Same day: AoWx's soft edges between Sky, Clear Sky and Chasm and its blended water shores (`build_aowx_sky_edges.py`, step 10).
- **Slower star twinkle on Sky** (2026-12-06, `09-terrain-movement.md` §"Chasm & Sky" step 9, "Star twinkle") — each star's cycle is four times as long (3.84 s → 15.36 s) and it is dimmed for 54 % of it instead of 27 %, so fewer stars are lit at once (owner: too many visible). `build_aowx_sky_render.py` TUNING `TWINKLE_LEN`, `TWINKLE_DIP`. Map and battles on Sky; Clear Sky does not twinkle.
- **AoWx's battlefields for Sky, Clear Sky and Chasm** (2026-11-21, `09-terrain-movement.md` §"Chasm & Sky" step 11) — a battle region on Sky or Chasm is drawn with AoWx's combat hexagons and animated by the world-map renderer (Clear Sky as Clear Sky); each region keeps its own terrain (owner: per-region); bridges over Sky/Chasm load their own bridge maps. `build_skychasm_combat_art.py` (comb_res.pfs 0x245/0x246, four ILBs, six TCMaps), `build_skychasm_combat_tc.py` (AoWTCPCK `0x45E400`), 7 bytes in `build_aowx_sky_render.py`. Credit Inioch.
- **Waterfalls into Sky and Chasm** (2026-11-26; v3 2026-11-27, `09-terrain-movement.md` §"Chasm & Sky" step 12) — Water and Ice edges toward Sky and Chasm keep the hex outline with a ragged rim like vanilla's land-land transitions; surface Water pours over its lower edges as a slow, misty, translucent animated fall, Ice hangs icicles; Cave Water keeps its fade into Sky and gets a still fall into Chasm; no more sand arcs under floating clumps beside water. `build_sky_waterfalls.py` (AoWEPACK slot `0x558E2500`, Waterhex/IceHex/HEXTRANS images incl. Sprite16 alpha layers). Not seen in game.
- Cloud mosaic Sky — trial, REVERTED 2026-10-15 (`build_sky_mosaic.py`, `09-terrain-movement.md`): 8×8 picture graded to vanilla colours, sharpened, drifting right. Owner may reuse it as an overlay.
- ⭐ **Structures on Chasm & Sky — the PAD is the gate and the mound** (`09-terrain-movement.md`
  §"Chasm & Sky" step 6). Every structure resource carries `res[0x44]=1`, so `TStructure.CanPlace`
  is `CanPlacePad` and a `TPad` map object — with its own terrain-indexed art — decides the terrain,
  not the structure's own sprite. Pad slot lists are 13 long, so Sky (`0x0E`) is unreachable in the
  editor: `build_pad_skyalias.py` maps it to Chasm in `TPad`'s VMT slot `+0x12C`;
  `build_pad_transparent.py` blanks Water/Lava/CaveWater/Chasm so nothing is drawn under the
  structure. ✅ CONFIRMED WORKING 2026-09-20
- ⚠⚠ **A Chasm/Sky hex carrying ANY overlay was impassable to everything, flyers included**
  (`09-terrain-movement.md` §1) — the Fly row was `04 FF FF …`, 4 MP only with no overlay, so a
  teleporter (`GetOverlay` = 7) on those terrains could not be reached at all. v2 opens the whole Fly
  row and the Bridge column of the five walking-family tables. ✅ CONFIRMED WORKING 2026-09-21
- ⛔⛔ **A cloned `.hss` resource MUST get a fresh tag 3** (`09-terrain-movement.md` §7). Tag 2 =
  edit id (which editor grid), **tag 3 = the slot within that grid** — and
  `TECustomResourceGrid.SetResource @0x5551FBB8` **destroys whatever already occupies the slot**. A
  clone that keeps its donor's tag 3 frees the donor, and the next dereference is an
  `EAccessViolation` on a heap-garbage VMT. ⚠⚠ **There is NO 1128-resource ceiling** — an earlier
  note claimed one; the live file carries 1131 and both exes are happy. The "any 2 pass, any 3 fail"
  bisection was counting collisions, not resources.
- ⭐⭐ **Roads on Dirt, bridges on Chasm and Sky** (`09-terrain-movement.md` §7) — one road/bridge
  resource serves exactly **one** terrain (`TAbstractRoad.CanPlace @0x5560A820` matches its own
  terrain list) and the art is embedded per resource, so it takes five cloned records.
  `build_hss_addresource.py`, the project's first length-changing `Release.hss` splice.
  ✅ CONFIRMED WORKING 2026-09-21
- ⭐⭐ [`re_tools/hss_loadtest.py`] — **the only honest way to test a `.hss` change.** ⚠⚠ AoWzEd
  stays alive, windowed, at 40 MB when a mapset fails to load; a "is the process up" check passed a
  broken file. Drives `Developer > Open Mapset` and watches for the modal `TMessageForm`.
- ⚠ **`build_hss_exception_detail.py` is APPLIED and is a DIAGNOSTIC** — `--undo` before any
  release. It makes "Error loading …hss" follow up with the real exception. On a 1129-child file:
  It turned "Error loading" into `EAccessViolation`, and the live debugger then named the call:
  `SetResource+0xa1`, `call [ecx+8]` on a freed resource. ⭐ Without it this was three wrong
  hypotheses deep.
- Raise Terrain underground → temporary Earth — 2026-09-03
- Ice Storm Lava → Wasteland — the 25 % skip rate was never retested after the confirmed 50 %
- Movement predictor fix (v1→v4) — 2026-07-05
- Terrain rolls draw from the synced RNG (3 sites) — 2026-08-31

### AI & structures — `10-ai-and-structures.md`
- **AI site raids measure real strength; the leader holds back; weak groups gather forces**
  (`build_ai_sitesearch.py` re-tune, 2026-10-21). Every strength call had passed damage kind 0 =
  Fire, so non-fire defenders read as undefended; all three numbers now use `GetStrengthMax` with
  `dtAll`. A group holding the leader is drawn only at ≥ 1.75× and the leader's army searches only
  at ≥ 2×, leader HP ≥ 75 % both times. A leaderless group below 1.5× answers 15, and the site's
  strength becomes the target's required strength, so the engine's own recruitment gathers forces
  (two finder hooks, a process-local tag table). §1.4.
- **Shipyards flood their water** (2026-11-16, owner design): `build_shipyard_income.py` rewritten.
  Every finished shipyard floods the water around it a hex at a time, taking the nearest free hex
  it reaches through its own water; floods block each other; each of your other shipyards within 6
  hexes slows it (1 → 2/3 → 1/2 speed). 1 gold per 15 hexes held (12 until 2026-12-02; land weighting
  and 25 since 2026-12-15). A lone yard takes its whole sea;
  stacks beat a single rival but lose to spacing; a narrow river can be cut off. The flood is a
  second page, `0x558A8000`, state in a heap block behind `H_PUSH`; checked against the Python model
  in the real editor and game. Replaced, the same day, the push rule (shares by pushes halving every 20 hexes). §6.
- **Selecting a shipyard shows who holds each hex** (2026-11-16): `build_shipyard_overlay.py` wraps
  `TAoWHSMap` VMT +0x9C (`0x5570E910`) and faintly tints every held water hex in its holder's race
  colour, the selected shipyard's water stronger, with thin lines between shipyards. Seen in the
  editor and the game (windowed); fullscreen RGB565 only under emulation. §6.10.
- **Shipyards: 1 gold per 12 hexes, and the idle bonus is back** (2026-10-14):
  `build_shipyard_income.py` re-tune, `HEXES_PER_GOLD` 5 → 12; `entry` re-implements vanilla's
  +25 % (rounded half-to-even) unless the shipyard is building a ship. §6, §6.7.
- **Shipyards: 1 gold per 15 hexes** (2026-12-02, owner): `build_shipyard_income.py` re-tune,
  `HEXES_PER_GOLD` 12 → 15; the manual's text and simulator follow. §6.
- **Shipyards: water beside land is worth more** (2026-12-15, owner): every held hex is worth
  1 + its adjacent land hexes (ice, cave ice, chasm and sky excluded, off-map nothing; lava and
  Border counted, until 2026-12-17), 1 gold per 25 of value; the flood is unchanged. Land is decided in the once-a-day
  labelling (`LAND_MARK` `0xFFFE`, `MAX_REGION_ID` now `0xFFFD`) and counted in the flood's ring
  walk. `on_destroy` moved to `0x558228D0`. Manual text and simulator follow.
  Launch test only. §6.12.
- **Shipyards: lava and the map's Border are neither land nor water** (2026-12-17, owner): the
  ruling on §6.12's two readings — "Cave Ice counts as ice, lava and border don't count as land,
  but also don't count as water." Two entries in `NOT_LAND` (`build_shipyard_income.py`), ten new
  bytes in the marking loop; `build_t1` 1130 → 1140 B, `on_destroy` `0x558228D0` → `0x558228E0`,
  page 2 unchanged byte for byte. Launch test only. The manual's sentence follows. §6.13.
- **A shipyard costs 50 gold to build, as in vanilla** (2026-11-17; was 20, then 100 on 2026-11-16): `build_shipyard_cost.py`,
  one immediate in `TShipyardConstructionControl.GetInfo` (`0x557C7748`). Repair unchanged. §6.9.
- **The manual has a shipyard simulator** (2026-11-21): build shipyards and paint water on three maps;
  the flood is `build_shipyard_income.py`'s own rule in JavaScript (equal on 800 random maps) and
  reads its constants from that script. `build_ziggurat_manual.py` `r_shipsim()`; §6.11.
- **Construct builds bridges** (2026-11-21, from Inioch's AoWx 1.37.420): "Build Bridge", 50 gold, 3 turns, on
  Water, Ice, Lava, Cave Water, Cave Ice, Chasm or Sky with land at both ends of an axis; the builder stands on the
  hex and is used up (as for every Construct structure); a hidden `TTower` carries the countdown, drawn as the
  crane alone with AoWx's side paintings; at completion an army that cannot stand on a bridge is moved off.
  `build_bridge_construct.py` (`AoWEPACK.dpl`, slot `0x558E5800`, BSS `0x558FA700`), `build_bridge_construct_art.py`
  (`BORDER.ILB` ids 199–204), `build_construct_dlg_tall.py` (`AoWz.exe`, five rows). Played through in a hidden
  copy on six terrains. §19.
- **Construct builds roads on every level and on Dirt** (2026-11-21, from Inioch's AoWx 1.37.431; owner: every
  level, the Firmament included): `build_roads_underground.py` (`AoWEPACK.dpl`, in place, no cave) nops
  `TBuildRoadsControl.CanConstruct`'s level-0 test (`0x55770EE9`) and adds Dirt `0xC` to the road-hex terrain test
  (`0x55771016`, bitmask `0x103E`). The AI never builds roads. Played through in a hidden copy on Caverns Dirt and
  surface Desert/Grass. §20.
- **AI diplomacy** (2026-11-21, from Inioch's AoWx 1.37.420; owner: AoWx's numbers, sweeteners to every player,
  never against the AI's own ally, no threats): once a turn per human it has met, an AI may pay a tribute (Polite
  or better, at peace or allied) or pay the human to declare war on, or break an alliance with, a third player its
  race dislikes; its peace and alliance offers to anyone may carry gold or mana. Payments capped at half its
  treasury. `build_ai_diplomacy.py` (`AoWEPACK.dpl`, slot `0x558D5000`, hooks `0x55730B6E`/`0x557307FE`, P5 RNG)
  and `build_ai_diplomacy_text.py` (`TEXT.pfs`: vanilla's war-request texts 158/159 were break-alliance copies).
  Each kind seen and accepted in a hidden copy. §21.
- **AI end-of-turn unit enchantments, also on units outside the caster's party** (2026-11-21, from Inioch's
  AoWx 1.37.420; owner: AoWx's enchantments plus Bless, Dwarven Satchels and Martyr's Flame, keep a quarter of
  the turn-start mana, AoWx's other limits, the spell's own range on any level): before ending its turn an AI
  leader or hero casts lasting unit enchantments on its own party, then on the player's other armies within
  the spell's range, leader first, then the strongest unit. `build_ai_end_enchant.py` (`AoWEPACK.dpl`, slot
  `0x558D8000`, `TEndTurnAIPA` VMT slots `+0x54`/`+0x60`, instance size `0x14` → `0x28`, no RNG). Seen in a
  hidden copy: Orc and Goblin leaders cast Fury on units in other armies, every AI turn ended. §22.
- **Map clouds: Dust Storm, Snowstorm, Holy Cloud, Death Cloud** (2026-11-22, from Inioch's AoWx 1.37.426/433;
  owner: AoWx's numbers doubled, Snowstorm spares Frostlings, AoWx's art, Sandstorm renamed Dust Storm): map
  structures of the Poison Cloud class, placeable on every level, striking armies in them each turn and on
  entering: Dust Storm 12 / 2 Physical (spares Azracs), Snowstorm 12 / 2 Cold (spares Frostlings), Holy Cloud
  10 / 4 Holy on Evil and Pure Evil (Vertigo), Death Cloud 10 / 4 Death on Good and Pure Good (Cursed). Paths
  route round a cloud that can hurt one of the army's units. `build_map_clouds.py` (`AoWEPACK.dpl`, slot
  `0x558E6800`, BSS `0x558FAC08`, storm type 6 with the kind beside it, no RNG), `build_map_clouds_hss.py`
  (8 `Release.hss` records on AoWx's guids), `build_map_clouds_art.py` (AoWx's four ILBs, restyled 2026-11-26: muted colours; Holy and Death Cloud mostly
  particles instead of glow; 39 MB). Not tested in
  game. §23.
- **Move-on map events: Change Song Event, Show Message Event, Play Sample** (2026-11-29, vanilla cut
  content): three map triggers that change the music, show a message or play a sound when a trigger
  player's army steps within the event's radius. Each fires once per player. The code and the editor
  dialogs were complete in vanilla; only the palette records were missing. `build_moveon_events_hss.py`
  (6 `Release.hss` records, Objects tab slots 13–15 on both palettes; data only). Launch-tested; placing
  and triggering not tested. `08-editor.md` §23.
- **Tiles ▸ AoWx page: AoWx's structures and decoration copies** (2026-12-06 to 2026-12-10): every
  resource guid in AoWx's maps (and the 112 in `Scenario/XMaps`) now resolves, without changing a
  Ziggurat guid. `build_aowx_structures_hss.py` adds his 27 new structures (guard-list units mapped to
  the nearest Ziggurat unit) and 9 clones of ours under his guids; `build_aowx_decor_hss.py` 426 clones
  of our decoration copies under his guids; `build_aowx_structures_art.py` his border strips, building
  sprites and four libraries with half-size twins; `build_deved_aowx_tab.py` the page (`AoWDevEd.exe`,
  then `build_zigeditor.py`). Launch-tested. `08-editor.md` §25.
- **AoWx unit ids load as the nearest Ziggurat unit** (2026-12-11): a map or save naming a unit id
  that is empty in Ziggurat loads the unit as its nearest Ziggurat unit (Succubus → Demon, Shadow
  Dragon → Black Dragon, ...) instead of failing with "unit resource missing". `build_aowx_unit_swap.py`
  (AoWEPACK hook `0x55782DA9`, cave `0x558AC000`). With the AoWx page, 18 of the 28 XMaps maps that did
  not load pass the static check. Launch-tested. `11-engine-internals.md` "AoWx unit ids".
- **AoWx's weakness abilities load as Ziggurat's** (2026-12-11): AoWx's Lightning, Magic, Poison and
  Death Weakness (`0x53`/`0x54`/`0x55`/`0x85`, Ziggurat enchantment ids) load as Ziggurat's
  `0xB5`–`0xB8` on units, heroes, leaders and items, and Physical Weakness (`0x87`) is dropped, so
  their maps no longer crash at `0x5577F2F2`. Registering an enchantment with no data record is
  skipped. `build_aowx_weaknesses.py` (AoWEPACK hooks `0x557820F3`, `0x557945D3`, `0x5577F2F0`,
  `0x5577F37C`, cave `0x558AD000`). All 28 XMaps maps that did not load now pass the static check.
  Launch-tested. `11-engine-internals.md` "AoWx's weakness abilities".
- **Cutting and pasting a shipyard no longer crashes the editor** (2026-10-31, "Oh dear, it's the
  end...."): the income cave kept a pointer to the cut, freed shipyard. `build_shipyard_income.py`
  now wraps `TShipyard`'s destructor (VMT −4 `0x557C7158` → `on_destroy`, `0x558228E0` since 2026-12-17) to drop its
  cached shipyard list. Any player-owned shipyard did it; level and terrain were irrelevant. §6.8.
- **Trampled crops cost 5 relation everywhere; city farmland charges the city's race** — 🔨 APPLIED,
  UNTESTED (2026-09-25): `build_crop_trample.py`, two instructions (`0x557A6157`, `0x557AA79F`).
  §12 also tabulates every city-action race-relation write site, vanilla vs live.
- **Migrate / Loot / Raze relation changes scale with the city** — 🔨 APPLIED, UNTESTED
  (2026-09-25): `build_cityrel_scale.py`, baselines −5 / −20 / −20 plus 10 per extra hex, 15 per
  upgrade, 5 per wall level; refunds and Migrate's new-race gain scale the same way. §12.2.
- **Tactical AI considers heroes every cycle, heals itself; the strategic AI re-plans at most 20
  times** — 🔨 APPLIED, UNTESTED (2026-09-25): `build_ai_hero_gate.py` (three NOPs),
  `build_ai_selfheal.py` (AoWTCPCK `0x43A500`), `build_ai_replan_cap.py` (AoWEPACK `0x5584D880`). §11.
- **Tactical AI: hero/leader touch moves valued ×1 → ×50** (§10.1). 🔨 APPLIED, UNTESTED
  (2026-09-24): `build_ai_touch_herovalue.py`, one byte `0x4171F5` `01`→`32` in
  `Ziggurat\AoWTCPCK.dpl`, the `MultDEV` multiplier of an adjacent hero/leader touch (units 100, hero
  melee 80 since §10.4). Ported from Inioch's share8. **In-game:** an AI hero/leader healer next to a wounded
  friend heals at least sometimes; Turn Undead next to an undead enemy likewise.
- **Tactical AI: rams stop being the favourite target once a wall falls** (§10.2). 🔨 APPLIED,
  UNTESTED (2026-09-24): `build_ai_ram_breach.py`, hook `0x413673` (target-value fetch in
  `tcDVtoDEV`) → PIC cave `0x438800` (204 B). After the breach flag `[TCombatData+0x4D]`, an enemy
  with Wall Crushing and no unit DV in its own target list is valued −100 %. Side test uses the AI's
  `[cai+4]`, not SELF's, so the AI's own rams' AoO pricing is untouched (his version inverted it).
  **In-game:** siege with rams — before a breach the AI hits rams as before; after a section falls it
  switches to real units and only finishes rams when nothing else is in reach.
- **Tactical AI: archers stop forfeiting a shot for a marginally clearer hex** (§10.3). 🔨 APPLIED,
  UNTESTED (2026-09-24): `build_ai_ranged_walkvalue.py` — H2 hook `0x4179CE` → PIC caves
  `0x438C00`/`0x438C40`/`0x438C80` (39/63/370 B): the walk is valued at DEV_best × 65/45/30 %
  (unit/hero/leader target; ×50 % in mortal danger, 0 when also low-value) instead of as a clean
  shot; H5 `0x417D1D` `03 45`→`EB 0D` and H6 `0x417E27` `E8`→`A8` in place make shoot = pct·DEV_cur
  and walk = pct·(X+pos). Vanilla bug fix only; Inioch's (b)-search, else-branch, walk-margin and
  heal hooks not ported. **In-game:** a partly obstructed archer shoots from where it stands; a
  fully blocked or out-of-range one still moves.
- **Tactical AI: heroes fear melee retaliation ×1 (was ×2), leaders ×2 (was ×4); hero melee valued
  80 % (was 50 %)** (§10.4, 2026-11-05): `build_hero_courage.py`, two bytes in `tcDVtoDEV` and
  `CheckUnit` (`0x41371B` `02`→`01`, `0x41572C` `32`→`50`). Inioch's AoWx 1.37.405 change. The SELF
  term reaches a score only in melee; the hero touch and self-heal stay ×50. No RNG.
- **Tactical AI: strike effects and lifesteal count in the melee score** (§16, 2026-11-05):
  `build_ai_strike_weight.py` raises each side's melee DV for Entangle (+50 %), Lightning (+30 %)
  and Cold Strike (+25 %), stunning shots ×1.5 and freezing ones ×1.25, and subtracts the expected
  Life Stealing / Dark Gift heal from the retaliation, which can go negative. AoWTCPCK `0x415535`,
  `0x417451` → `0x440800`; reads its heal amounts from `build_lifesteal_roundattack.py`'s cave. No
  RNG.
- **Tactical AI: a move that provokes free swings is priced by the swingers' strength, their number
  and the mover's HP** (§17, 2026-11-05): `build_ai_aoo_cost.py` replaces vanilla's own-hex AoO term
  in `MakeTerrainPath` (`0x413D42`, `0x413DB8`) with one HP-aware price over the enemies that would
  actually swing (Panicked ones never do), at vanilla's weight 10. After phase 4 (`0x41A3C0`) it adds
  the same price to the touch and regroup moves vanilla left unpriced. AoWTCPCK `0x440000`, PIC, no
  RNG.
- **Tactical AI: a ranged unit's one-step walk onto an occupied hex no longer stalls the battle**
  (§14, 2026-11-02): vanilla re-ordered it for ever and guarded only walls and gates;
  `build_ai_moveranged_guard.py` hooks that guard (`0x41A7E4`) and ends the unit's moves when
  `GetPlayer` of the destination ≠ `0xFF`. Cave `0x44B000` (74 B), PIC, no RNG.
- **Tactical AI: Turn Undead (the spell) is no longer cast at the living** (§15, 2026-11-03): vanilla
  gated the cast and the auto-resolve value but not the manual-combat scorers.
  `build_ai_turnundead_target.py` repoints `TTurnUndead` VMT `+0x88`/`+0x8C` to wrappers that return
  0 unless the cast's own undead test passes (Mental Discipline included). AoWEPACK `0x558D1400`, PIC,
  no RNG.
- ⭐ **The tactical-combat AI's pause between moves — half the AI turn, and it is not thinking time**
  (`10-ai-and-structures.md` §9). Measured live: 32 × **692 ms** stalls with the token queue empty and
  nothing animating = 50 % of a 42.6 s AI turn. `TCAI.EvalBattle`'s state-1 scan evaluates **one unit
  per rendered frame** (`cmp dword [cai+0x24], 1` at `0x419289`, and again at `0x419B2C`), and the
  whole scan restarts for every action — **quadratic in army size**. The engine's own third site
  already uses **50** (`0x419E78`), which is both the precedent and the script's sentinel.
  ✅ CONFIRMED WORKING (2026-09-12) — **0.5 s+ of the ~0.7 s stall gone**, no stutter, AI unchanged:
  `build_combat_ai_budget.py` on `Ziggurat\AoWTCPCK.dpl`, budget 1 → 16, two imm8 bytes inside
  existing instructions (nothing displaced, so no cave and no `.reloc` hazard), snapshot
  `backups\AoWTCPCK.dpl.pre-aibudget`, surgical `--undo`, `--budget N` re-tunes in place.
  ⭐ The ~0.2 s residue is the budget's floor: states 3/4/5/0 each cost one frame **per action**
  regardless. ⚠ Tactical combat imports **no clock** — every combat delay is frames, paced by
  `AoWz.exe`'s DFM `FrameRate` = 30 (value byte `0x12F8D4`); that is the second, global lever.
- ⚠⚠ **AI razed friendly and own-race cities — a diagnostic lever left live for two months**
  (`build_razediag.py --want-open`, byte `0x557D7414` = `05` instead of vanilla `01`). Bit `0x04` is
  `TAIGroupRazeControl`'s **unconditional** mode bit: `ValidateRazeCity` returns it verbatim on the
  `relation ≥ 2` path and `ValidateRazeStructure` seeds `true` from it, so **race relation stopped
  protecting any city** and the non-city scorched-earth want-gate vanished, for every behaviour AGC.
  Found by playtest (elves razing elven settlements, first Cult of Storms mission).
  🛑 REVERTED / 🔨 fix APPLIED, UNTESTED (2026-09-11) — one byte, staged copy refreshed in lockstep.
  ⚠⚠ **The revert does not rescue a save already in progress**: each city raze costs the razed city's
  race **−30** relation with the razer off a 50 baseline, and `< 41` is status `< 2` = hostile, so one
  razed elven city makes every later elven raze legitimate under vanilla's own rule. Restart the
  mission. ⭐ The 2026-07-21 sighting "an AI razed one of its own cities" (`10-ai-and-structures.md`
  §4.5.1) was this bug, mis-attributed to the dialog downstream of it. §3.6.
- **A rebellion fights every garrison stack in the city** (Stage 13, §4.4.7), applied 2026-11-03:
  `build_razebattle_tower.py`'s `cave_rebelstacks@0x558D1000` enters each other stack on the
  footprint as side 0 in its own party slot, so a rebel win leaves none of the owner's stacks in the
  city. The battle stays on the anchor, already a middle hex of the 4-hex city. `--undo-stage13`.
- **A rebellion also fights the occupier's adjacent stacks** (Stage 14, §4.4.7), applied 2026-12-15:
  `build_razebattle_tower.py`'s `cave_rebelstacks@0x558D1000` (334 B) now walks the six hexes around
  the city and enters the city owner's stacks there as side 0 too; another player's neighbour stays
  out. With all seven map parties occupied, the hidden rebel militia takes party 7 (the fall battle's
  index); rebellion is fast-only. `--undo-stage14` restores the Stage-13 cave; `--undo-stage13`
  removes both.
- **A manual raze of a city or a tower starts both sides inside the walls, on opposite sides of town,
  with every gate open to both** (§4.4.6a, 2026-11-04, player report: the razer was shut inside a gate
  only side 1 may use). `build_razemaps_tc.py`: ten generated raze maps in `TCMaps` (`*r000.hsm`,
  `TFortr00.hsm`) that `RandomMap` loads in a kind-1 battle, and the gate's three side tests pass
  side 0 there. Shipped through `mod_manifest.py`'s `SHIP_ALSO`. The wall-less version
  (`build_razebattle_nowalls_tc.py`) was reverted the same day.
- **Raze/rebellion battles Stage 12 — victorious city rebels are buyable, and the combat report
  reaches every witness.** 🔨 APPLIED, UNTESTED (2026-09-12) — `build_razebattle_tower.py` on
  `Ziggurat/AoWEPACK.dpl`, two caves rewritten in place (no `--undo` exists; §4.4.11).
  **12a** `cave_cityguard@0x5580D2B0` razeguard branch `jmp 0x5575FE0C` → `ret`
  (`0x5580D2CC`: `E9 3B 2B F5 FF` → `C3`+pad): **city** loss-garrisons now get **no AI group at all**,
  exact vanilla parity. A Guard AG (behaviour 2) made `TAbstractUnit.CanJoin@0x557821AC` refuse
  before any race logic, so `TCity.JoinAmount@0x557ACF98` → `GetCanJoinSelection@0x5578FA04` returned
  empty and no gold offer ever appeared. Structures keep Guard kind 2. ⚠ Not kind 5 `TRefugeAG` —
  `JoinAmount@0x55782324` special-cases behaviour 5 to cost **0**. ⚠ Do not patch `CanJoin`.
  **12b** the Stage-2 single-player event-log block (~109 B) → four instructions calling
  `AoWE.DistributeCombatEvent@0x5572928C` (EAX=`combat[+0x18]`, DL=`EVENTLOG_SHOW`=1), vanilla's own
  fast-combat form at `TArmyCombatMoveTE.ExecuteCombat+0x2b5@0x55749BD9`: reports now file for every
  player who **saw** or **fought in** the battle. Fixes rebellion, raze and loot alike — on the
  **fast** path; the tactical one is **12d** below.
  **12c** fixed cave reservations `TOWERRAZE_RESV=1152` / `CITYGUARD_RESV=33` — the writer emits only
  `len(new)` bytes, so a shrinking cave orphans its tail. ⚠ **That had already happened before Stage
  12**: an earlier stage shrank `cave_towerraze` 1152→1140 and left 12 bytes of live code at
  `0x5580CD84` falling straight into `cave_canraze`. Proved unreferenced (module-wide absolute-dword
  and `E8`/`E9` rel32 scan) and zeroed by the 1152 reservation; `cave_canraze` byte-unchanged after.
  **12d** the same report on the **TACTICAL (modal)** path, in `cave_razedone` — the `combat[+0x2C]`
  completion callback, which filed nothing for anybody. Traced, not assumed: `TCombat.Initialize`
  calls `LockExecuted` from its own `+0x8` (`0x55727C9C`, `inc combat[+0x28]`) and `TCombat.Finalize`
  unlocks at its tail, so on the tactical path that count goes
  `0→1→0` and the callback fires **inside `Finalize`** — after the `SetFinalData` call at
  `Finalize+0xa0` = `0x55727ED8` (the function is `TCombatLogbook.SetFinalData@0x55728E44`), before any
  `DestroyCombat`. ⚠⚠ **Two things differ from 12b and both are required.** `DL=0`
  (`EVENTLOG_SHOW_MODAL`), because the tactical raze is only ever reached by the local human, who
  just *watched* the fight — and because vanilla's own modal `combat[+0x2C]` callback
  (`TArmyCombatMoveTE.CombatExecuted@0x557496D4`, tail `0x557498F5`) uses `xor edx,edx`. And the call
  must be wrapped in `SynchroniseBegin`/`End` (`0x557755F8`/`0x55775600`, `inc`/`dec map[+0x234]`):
  `TEventLogbook.AddEvent@0x557FDB90` **asserts** `GetSynchronised@0x55775608`, which 12b satisfies
  only because its site runs inside the raze TE — this callback fires outside it. Omit the wrapper
  and the modal path raises an `EventLog.pas` assertion. No double-filing: a module-wide scan finds
  exactly three callers of `0x5572928C` before this stage (four after), no other module imports it,
  and vanilla's modal filer can
  never run for our combat because `cave_towerraze` owns `combat[+0x2C]`. ⚠ **`cave_razedone`
  RELOCATED `0x5580D3D0`→`0x5580D500`** (138→174 B, past the old slot's 144; `RAZEDONE_RESV=0x100`
  ends exactly on the seed reserve) and the vacated slot is **zero-filled**; `LOOTBATTLE_RESV=0x60`
  added. The two reservations absorb orphans 12c never reached — 23 B of pre-v2 `cave_lootbattle` at
  `0x5580D4E3` (starts mid-instruction) and a 55 B pre-Stage-10 copy of `cave_rebelchance` at
  `0x5580D550`; both proved unreferenced in every section, zero `.reloc` entries. §4.4.3a.
  Zero new RNG draws (`rng_audit --owners`: no new site); reloc audit 0. ⚠ The first apply minted a
  **fake** `backups\AoWEPACK.dpl.pre-razedlgfix` from the already-patched file; it was deleted and the
  backup line now gates positively on `VMT_ORIG` — so **no snapshot exists for this feature**, which
  is correct, because there was no unpatched file to take one from.
  **12e** (2026-09-12) the region is now **closed**: `CANRAZE_RESV=0x20` / `SKIPAVENGER_RESV=0x60` /
  `REHOME_RESV=0x100` absorb the last three orphans, which 12c and 12d both missed because each
  reserved only the caves it happened to be editing — an 11 B **complete, enterable** duplicate of
  `cave_canraze` at `0x5580CDA0`, the 27 B pre-relocation `cave_forcefail` at `0x5580CDE0`, and a 5 B
  `cave_rehome` tail at `0x5580D040`. Deadness re-proved at 12e rather than inherited (every `E8`/`E9`
  rel32, every literal dword in every section, all 63,880 `.reloc` entries: zero references).
  ⚠ **Both rel8 candidates a linear scan throws are false positives** — `0x5580CDEB` is the orphan's
  own internal `je`, and `0x5580CFEC` is byte 3 of a displacement, not an instruction boundary.
  12d's positive on-disk guard is generalised to all three (zeros, our own bytes, or *only* the named
  orphan — else abort), and ⭐ **the orphan exemption lapses after the apply**, so a re-run re-proves
  they are gone instead of whitelisting the addresses forever. Verified: "already applied"; all three
  spans and all three growth zones zero; all eleven caves **and** both foreign neighbours
  (`cave_valfix`, the seed cave) byte-unchanged; reloc audit 0; file size unchanged; ⭐ a sweep of
  `0x5580C910..0x5580D640` now finds **zero non-zero bytes outside a known cave span**. Byte hygiene
  only — no cave's code moved or changed, so **nothing new to test in-game**. §4.4.11.
  **In-game checklist:** (1) lose a city to a rebellion, then click the rebel garrison — a **gold
  join offer** must appear, at a **non-zero** price; (2) same for a garrison that beat a city raze and
  one that beat a city loot; (3) ⭐ over several turns, that city garrison must **stay on the city
  hex and still fight when attacked** — 12a removed its AI group, and Stage 11 had added the Guard AG
  precisely to stop `THuntAG` wandering, so drifting off would mean group-less is worse than what it
  replaced (vanilla parity is byte-verified for *placement* only); (4) confirm a **structure**
  loss-garrison (tower/mine/farm) still holds position — it keeps Guard kind 2 and must be unaffected;
  (5) fight a fast rebellion **against a defended city** as a third party who can see the hex, and
  confirm a combat report lands in **your** log and replays; (6) confirm the city's owner gets one
  too; (7) confirm a normal (non-raze) fast battle's report is unchanged; (8) confirm the avenger
  spawns after an ordinary raze still vary (the 1/8 raider flavour still rolls);
  **12d:** (9) Combat Resolve Mode = **Tactical**, raze a **defended** structure of your own, fight
  it out — the report must be **in your log** and must **not** auto-open (`DL=0` working, not a
  failure), and a third party who can see the hex must get one too; (10) ⚠⚠ **watch for a
  `D:\AoWDev\AoWE\EventLog.pas` assertion dialog as the combat screen closes** — that is
  `GetSynchronised` failing and is this stage's single most likely failure mode; (11) repeat for a
  tactical **loss** (result 4: the Guard loss-garrison with the literal survivors must still spawn —
  the report files *before* the garrison, so a regression shows as a missing garrison), a tactical
  **stalemate** (result 2), and a tactical **city** raze; (12) Ask mode → *quick* must behave exactly
  as 12b did. ⚠ **Rebellion and loot need no tactical test** — both pack choice = fast into the
  `ExecuteRaze` arg (`owner|0x50` / `owner|0x90`) and can never reach `L3_tactical`; 12b covers them.
  ⚠ **(5)/(6) must use a DEFENDED target.** A walkover sets result `6`, and
  `DistributeCombatEvent`'s replay gate is `cmp byte ptr [eax+0x30],6 / je` at `0x55729367` where
  `finaldata[+0x30]` is a verbatim copy of the result byte (`0x55727F77`) — so an undefended target
  files the report for every witness and deliberately never pops it up. Vanilla behaves identically
  for ordinary fast combats; testing on an undefended city produces a false failure.
  **12f** (2026-09-12) `L3_tactical` passed the **COMBAT** to `DestroyCombat`, which takes the **MAP**.
  Pre-existing (byte-identical in `backups\AoWEPACK.dpl.pre-panicnomelee`), found by QA on the 12d pass
  and given its own pass. `0x5580CC6A` `mov eax,[ebp-0x18]` → `mov eax,[ebp-0x14]`; one operand,
  `8b 45 e8`→`8b 45 ec`, size-neutral, both call sites keep their addresses. ⭐ **Vanilla settles it**:
  `TArmyCombatMoveTE.ExecuteCombat` has the byte-identical `cmp al,1 / je` at `0x55749BAB` and its
  `AL != 1` fall-through does `mov eax,[0x558fa040] / call 0x557787f8` at `0x55749D09` — the map.
  ⭐ **Reachability was proved, not assumed.** The tactical path does **not** run `TCombat.Execute`:
  `CreateCombat(0x220110)` builds a **`TTacticalCombat`** (`AoWTCPCK.dpl` VMT `0x00413314`, inst `0x50`
  — the only `TCombat` descendant outside `AoWEPACK.dpl`), whose slot `0x64` `@0x004295E8` returns 1 at
  **exactly one instruction**, `0x00429992`, and only after `TAoWCombatMap.NewTurn`, i.e. once the modal
  screen is actually up. Three earlier exits all return non-1: `8` (`ValidateWallCombat` — *not*
  reachable for a raze, the Stage-5 wall fix zeroes the `party0[+0x18]` it tests), `2`
  (`side1.GetCount() == side1[+0x18]` @`0x00429667` — **the only live exit**), and `6`
  (`side1.GetCount() == 0` @`0x004296B9` — **dead code**). ⭐ `side[+0x18]` is written only by
  `TCombatSide.UpdateSettings@0x55727038`, reached from `TCombat.Activate+0x8d`, which the cave calls
  before `Execute`; it counts objects with `[[obj+0x14]+8] > 0 && [obj+0x30] == 0`. Since it is zeroed
  and incremented at most once per entry of the list `GetCount()` counts, `GetCount()==0` forces
  `side[+0x18]==0` — so an empty militia side short-circuits with result **2**, never 6. ⚠ `Lempty`
  screens a militia **army** with no units, not a militia **side** that lands zero combat objects.
  ⚠⚠ **A flyer-vs-walkers standoff is NOT this branch** — that is a *fought* stalemate (`Execute`
  returned 1, screen opened, `UpdateStatus` wrote 2 later), finishing via `cave_razedone` at modal
  close. All three exits fire before `TRndTacHsm.RandomMap@0x004296DC` generates the tactical map.
  ⚠ No in-game recipe for exit 2 on a non-empty side is known — `[obj+0x14]`/`[obj+0x30]` are undecoded. Old behaviour: `TTacticalCombat` is
  `0x50` B, so `[combat+0x120]` read `0xD0` B **past the object** — zero ⇒ silent bail, `map[+0x120]`
  stuck, every later battle raises "Combat already created"; non-zero ⇒ a virtual call through a wild
  pointer. ⚠ **The Open-items claim that this also stranded `FLAG_RAZEASYNC` was wrong** and is deleted:
  `TTacticalCombat.Finalize` chains to `TCombat.Finalize` (`0x0042952D`), whose tail unlocks `1→0`, so
  `cave_razedone` **does** fire here and clears it — an extra clear would be dead code. Reloc audit 0;
  zero new RNG draws. **In-game:** (13) the modal path (`AL=1`) must be unregressed — a tactical
  raze fought to a result must still raze/garrison and file its report; (14) repeat for a tactical
  **city** raze. ⚠ **The fixed branch itself has no known repro** and (13)/(14) do not exercise it;
  its only observable is the *absence* of a later "Combat already created". Latent-defect fix, verified
  against vanilla's own `0x55749D09`. §4.4.3b.
  §4.4.3 / §4.4.7 / §4.4.9 / §4.4.11.
- AI paths to and searches exploration sites — 2026-09-03; strength metric, leader rule and site recruit 2026-10-21
- AI ignores a ground item a human hero/leader army could reach (anti-lure, from AoWx 1.37.420), and stashes up to 8 potions/wands at once — 2026-11-21, `build_ai_itemloot.py`, `10-ai-and-structures.md` §1.5a. ⚠ The AI's target search only asks about items on hexes an army has stood on (`TItemHS` never sets the field's AI-target flag), so a bag on a never-visited hex is invisible to it
- City raze as a real battle (Stage 9), and AI non-city scorched-earth allowance (v6)
- City loot gold multiplier: 10 × the city's income (3 a hex + 1 a crop); vanilla 3 × income, 9 × before the script — 2026-07-12 (corrected 2026-12-17: not "per city size", and ×9 was not vanilla)
- Arena — dialog re-layout, empty-state sprite
- Exploration-site and non-city raze defender roster variation

### Engine — `11-engine-internals.md`
- Registry isolation — `HKCU\Software\Triumph Studios\Age of Wonders` → `…\Age of Wonders Z`. ⭐ **The point is side-by-side installs, not settings**: `Startup Directory` is the data root, so before this, two copies of the folder both loaded `Release/`, `Dict/`, `Images/` from whichever one wrote the key last. 🔨 APPLIED, UNTESTED 2026-09-09: `build_regiso.py`, 9 in-place Delphi-const edits (6 in `AoWEPACK.dpl`, **3 in `AoWSetup.exe`** — Inioch's write-up misses those), no cave, no hook, surgical `--undo`. Registry seeded the same day. ⚠ 43-character ceiling on the path. ⚠ Which key a folder uses is a property of the FILES in it — a copied folder is a second `Z` install, not a vanilla one
- AoWSetup install check collapsed to Install/Exit after the above. Cured by `build_aowsetup_installcheck.py` — ✅ CONFIRMED WORKING 2026-09-09 — Inioch's `'.'` fallback: call-rel32 retarget at `0x004675A0`, cave `0x00469820` (31 B, **next free `0x00469840`**, R-X). ⚠ `0x0046719C` is `ret 8` — the cave re-pushes its own args. ⚠⚠ **The cause is still unknown, and the fix proves it is worse than it looked**: the fallback only fires on a nil read, so `TRegistry` really was failing in-process on a key that reads fine out-of-process. AoWEPACK reads the same tree — the isolation is unproven until the game's own settings are shown to persist there
- Mind Decay — MP determinism + nil-check — 2026-09-03
- **The diagnostic log** (2026-12-05, owner request after the Highpass stall): `AoWz.exe` always writes `Ziggurat\Logs\Ziggurat.log` (five older sessions kept as `.1`–`.5`): header (version, Windows, Video settings, cnc-ddraw), file loads, PBEM load path, turns, battles, the whole defeat chain, display changes, End Game menu, every exception raised, and a clean-shutdown line. `build_diaglog.py` (`AoWEPACK.dpl` slot `0x558A2000`, BSS `0x558FA400`; `AoWz.exe` slot `0x0063CA80`). How to read one: `12-re-toolchain.md` §3b
- **TE exception detail — ships with the mod since 2026-10-10.** The
  "Exception occured during `<TE>`" dialog now also names the real fault, in the same dialog:
  `Exception <class> in module <module> at <offset>.` v2 applied 2026-10-10 and part of the mod
  (one dialog, so no longer diagnostic): `build_te_exception_detail.py` on **`Ziggurat/Network.dpl`**
  (5 B at `0x55803DD2`, cave `0x55806210`, surgical `--undo`). ⭐ **DECODE: static VA = `<offset>` + the named module's preferred base** —
  `AoWEPACK.dpl 0x55700000`, `Network.dpl 0x55800000`, `HSEPack.dpl 0x55600000`,
  `aowInt.dpl 0x59800000`, `Dcpack.dpl 0x55100000`, `vcl30.dpl 0x41300000`,
  `AoWz.exe`/**`AoWTCPCK.dpl` both `0x00400000`**. Built for the walled-structure
  `TArmyCombatMoveTE` bug, but it locates **any** TE fault — the engine discards the exception
  object at `0x55803DD2`, so without this every turn-event crash in the game is unlocatable by
  design. Ported from Inioch's v2; full record + cave + RTL deltas in `12-re-toolchain.md` §3a.
- **The game's other catch-all error boxes name the real fault too** (`build_error_detail.py`,
  aowInt.dpl + AoWz.exe) — applied 2026-10-10. Every aowInt "Error - <window>" box and the
  fast-combat DrawSurface error add `Exception <class> in module <module> at <offset>` and the
  exception's message. Decode as for the TE dialog. `12-re-toolchain.md` §3a.
- Firmament map level — a 4th map level at index 3, filled with Sky terrain `0x0E`, surface-like vision, global-target spells, storm spells and Bird's View. 🔨 APPLIED, UNTESTED 2026-09-06 (v2): `build_maplevel4.py` (cap byte `0x5577768E` `03→04`, cave `0x55844000`, 250 B, 8 hooks) + in-place cave re-tunes of `build_shipyard_income.py` and `build_waterheal.py` (v6: earth elementals excluded from the Firmament, air elementals included); UI half `build_skylevel_ui.py` (v3, caption "Firmament") + editor Level Up/Down display order `build_deved_levelnav.py` (`AoWDevEd.exe`, `AoWEd.exe`). Target binaries: `Ziggurat/AoWEPACK.dpl` + `Ziggurat/AoWz.exe`, not the DLL alone. Editor New-Map dialog and the map-gen tools still to do
- **Abyss map level** — a 5th map level at index 4, a third cave level **below Depths** (order Firmament 3 / Surface 0 / Caverns 1 / Depths 2 / Abyss 4). 🔨 APPLIED, UNTESTED 2026-09-27. `build_maplevel4.py` **v3**: cap byte `04→05`; all twelve `TCave` level±1 sites (CanPlace, PlaceHX ×4, Destroy ×2, MoveExclusive ×2, EnterMovePoints, CanEnterSelection, EnterEx, ArmyPlaced) routed through one order helper at `0x55844100`, so caves link Depths↔Abyss and never touch the Firmament. In-place re-tunes: `build_skylevel_ui.py` v4 (strip "… \| Depths \| Abyss"), `build_deved_levelnav.py` v2 + `build_zigeditor.py` (Level Down reaches it; underground palette), `build_shipyard_income.py` (`MAX_LEVELS 5`, else no water income on a 5-level map), `build_townquake_retune.py` (Abyss counts as underground). Surgical `--undo` on each. **Checklist:** `11-engine-internals.md` "Abyss map level"
- **Disabled map levels + the editor's Map Levels popup** — any set of levels, Surface always on; a left-out level below the highest is a disabled placeholder (mask `[TAoWHSMap+0x41C]`, saved as id `0x60`). 🔨 APPLIED, UNTESTED in game 2026-09-27 (editor half driven live). `build_maplevel4.py` v4 (mask + caves skip disabled levels), `build_fly_levels.py` relaid out (`fly_next`), `build_levelset.py` (new: Options > Map Levels replaces Add/Remove Level; New Map level checkboxes), `build_deved_levelnav.py` v3 (Level Up/Down skip). Warp Party's destination levels follow the flying order (`build_fly_levels.py` `cave_warp`, hook `0x557EB2CE`). ⚠ Vanilla Remove Level deleted the *viewed* level and renumbered the rest; it is retired. **Checklist:** `11-engine-internals.md` "Disabled levels"
- **World Map level strip — a fixed two-row grid** (Surface · Firmament · Faery / Caverns · Depths · Abyss); a cell is a blank button unless its level exists, is switched on and has a hex explored by the seated player (the viewed level always shows); PgUp/PgDn skip blank levels. Applied 2026-10-21, `build_skylevel_ui.py` **v5** (`AoWz.exe`): the strip gets its own copy of the `TAOWTabPanel` VMT (Draw / CheckMouseDown / SetSize overridden; aowInt.dpl untouched), cave B `0x0062B600`, three form values (map bottom offset 32→47, window min/default height 216→231). Record: `11-engine-internals.md` "World Map level strip v5"
- **Firmament ↔ Surface caves** — a cave placed on the Firmament spawns its lower mouth on Surface; the cave chain is Firmament 3 → Surface 0 → Caverns 1 → Depths 2 → Abyss 4. 🔨 APPLIED 2026-09-30, `build_maplevel4.py` **v5** (`strict5` `0x55844308`, `strict4` zeroed, no hook site changed). Record: `11-engine-internals.md` "Firmament ↔ Surface caves"
- **Shared level numbering + hidden placeholders** (with Inioch's AoWx) — slots 0 Surface, 1 Caverns, 2 Depths, 3 Firmament, 4 Abyss, 5 Faery (reserved), 6–29 Dungeon I–XXIV; numbering marker property `0x63`, dword disabled mask (`0x10062` + byte `0x60`), cave chain to slot 29; a switched-off level holding only terrain shrinks to one field on load; Map Levels popup gains a Dungeon count 0–24. 2026-11-01: `build_maplevel4.py` **v6/v7**, `build_level_flyweight.py` (new, `0x558CC000`), `build_levelset.py` **v3**; slot 5+ rules: flying, falling, chasm climbing and Surtr's Chasm on the shared walk, Dungeon morale −10, ranged malus by slot (`build_firmament_rangedmalus.py` v2, `0x558CD000`), Path of Sand, shipyard income to 30 levels; editor: Level Up/Down on the shared walk (`build_deved_levelnav.py` v4), New Map Dungeon count (`build_levelset.py` v4), Teleport Properties level names (`build_deved_tpnames.py`, new, `0x558CD100`), picture drop and validation go-to to slot 29; World Map PgUp/PgDn through the Dungeons (`build_skylevel_ui.py` v6); cap 30 (`build_maplevel4.py` **v7**); AoWx maps in the old numbering open renumbered (`build_aowx_levels.py`, 2026-11-02, `0x558CD700`). Spec: `Inioch/Shared_Level_Numbering.md`. Record: `11-engine-internals.md` "Shared level numbering and hidden placeholders"
- **Firmament structure art** — cities (and every structure) on the Firmament use their surface art: `ForceTerrainType` ×2 falls back on Grass there instead of Dirt, and `GetCityImage`'s fallback treats level 3 as surface. 🔨 APPLIED 2026-10-01, `build_firmament_structart.py` (three in-place rewrites, no cave). Record: `11-engine-internals.md` "Structure art on the Firmament"
- **Sky/Chasm bridges obey the water rule** — one-hex span, land at both ends of an axis; no more chains. `AoWE.Land` rewritten in place so Sky and Chasm are not land (its only callers are the hexagon bridge). 🔨 APPLIED 2026-10-01, `build_bridge_skychasm.py`. Record: `09-terrain-movement.md` §7
- **Tactical line of sight and fog of war** — combat sight is triple the strategic sight, and in exploration sites 3 + Vision halved and rounded up without Night Vision (a raze battle counts as a world battle since 2026-11-25); every tactical combat starts unexplored, and in world battles each player's units flood-explore everything they can reach without crossing a blocker; units explore combat sight + 8 and see their combat sight, both through a clear straight line; cave rock blocks sight and exploration; houses, buildings, obstacles, trees and rocks block sight, and exploration only in exploration sites; city walls and gates block one way (units inside see out, units outside do not see in); walls, gates and buildings are explored whole; unseen hexes keep their terrain and decorations (walls, trees, corpses, fire…) under the shade but show no units or effects, and take no orders; no shared vision between allies; the AI stays omniscient, also when it plays your units (Space, Auto; since 2026-11-25). 🔨 APPLIED 2026-10-23, `build_tactical_los.py` (`AoWTCPCK.dpl`, zone `0x441000`, 33 sites; moves may target explored hexes, routes ignore unseen units, and a move halts when its unit sees its route blocked; `--emulate` runs the caves under unicorn). Record: `11-engine-internals.md` "Tactical line of sight and fog of war"
- **A battle no longer stalls on the AI's turn when it orders a move onto an occupied hex** (2026-10-29): the line-of-sight look-ahead stopped such a move before its first step and the AI re-issued it forever; the look-ahead now skips the destination (`build_tactical_los.py`, one byte, `0x442B28` since 2026-11-05). Record: `11-engine-internals.md` "Tactical line of sight and fog of war"
- **A seen wall is drawn whole over the fog behind it** (2026-11-05): the battle fog's shade and black are drawn inside the depth-sorted object pass, before every unit, wall, gate, house and tree on a seen hex; decorations on unseen hexes stay under it. `build_tactical_los.py` `ddhs` (`TAoWCombatMap` VMT `+0x9C`). Record: `11-engine-internals.md` "Tactical line of sight and fog of war"
- **Auto and Space know every enemy again** (2026-11-25): the battle AI playing your units no longer sees only what you see. With that limit, attackers outside standing walls found no target and walked off the map, because vanilla's AI gives every attacking unit without a target an exit move scored above every attack. `build_tactical_los.py` `aispot` (`AoWTCPCK.dpl` `0x441020`). Record: `11-engine-internals.md` "Tactical line of sight and fog of war"
- **Raze battles get world-battle vision** (2026-11-25): a manual raze of a city or tower no longer uses exploration-site vision. Units see 3 × (3 + Vision), so a Vision I leader sees 12 hexes instead of 2; the start flood explores what each side can reach, and the defenders act from the first turn. `build_tactical_los.py` `fogon` sets `O_RAZE` (`AoWTCPCK.dpl` BSS `0x46C741`) and four site tests read it. Record: `11-engine-internals.md` "Tactical line of sight and fog of war"
- **Battle sight follows the straight line** (2026-11-26): a hex is seen when the straight line from the unit to it crosses no blocker. Lone trees and houses now cast shadows that widen with distance, and the view through a gate fans out; before, two bent hex paths were tested and either counted, so lone blockers hid almost nothing and views ran in straight columns. `build_tactical_los.py` `los` and `lround` (`AoWTCPCK.dpl`). Record: `11-engine-internals.md` "Tactical line of sight and fog of war"
- **Cave walls stay drawn under the battle fog** (2026-12-08, <git-name>'s report of streaks and black holes along the cave walls of an underground battle): a lair map's rock hex next to open floor draws its black rock top and root walls through a dynamic `TDynamicIsometricHexagon` (HSEPack), which was not a fog decoration, so an explored rock hex nobody saw was not drawn at all and the shade lay over leftover screen pixels. It is now drawn under the fog of its own hex and of the six around it. `build_tactical_los.py` `decor` and `ddhs` (`kiso`). Record: `11-engine-internals.md` "Tactical line of sight and fog of war"
- **Units can board or join a stack after a manual battle fought from its hex** (2026-10-29, vanilla): the stack left on the attacker's hex kept the "moving" flag until the next load, so an arriving unit stayed a separate stack (e.g. a catapult back onto its ship). `build_combat_moveflag.py`. Record: `11-engine-internals.md` "Transport-boarding"
- **No more siege auto-resolve crash from Lethargy / Embrittle** (2026-10-29): the AI could cast them at a wall, and the effect read the wall as a unit (AV at `0x557F8854`, the battle's units vanished). Their value caves skip walls now (`build_lethargy.py` v4, shared guard `0x55849000`). Record: `04-spells-modded.md` "Lethargy"
- **Every spell and ability target pick checked for walls** (2026-10-29): no other cave can hand a wall to a unit-only routine; nothing written. Walls reach target picks only in auto-resolve (the manual-combat AI's lists are units only). Record: `07-ui.md` §1.7 "§7b"
- **A faulting manual-combat touch shows one error box and ends** (2026-11-03, vanilla): the touch token re-ran a faulting state every tick, so one error froze the battle behind repeated boxes (a player's "Error during Token ExeStrike / TCTouchToken 60", cause unknown). `build_touchtoken_errend.py` (`AoWTCPCK.dpl`). Record: `11-engine-internals.md` "A faulting touch shows one error and ends"
- **A defeated human's turn always ends** (2026-12-05, vanilla, Shizznitski's Hamardis and Highpass PBEM stalls): when the leader dies on the player's own turn and the defeat screen never closes, End Turn and Ctrl+E now hand the turn on instead of doing nothing, and loading such a turn file hands it on after "Your turn continues". `build_defeated_turn_end.py` (`AoWEPACK.dpl`, slot `0x558A1000`, BSS `0x558FAD18`/`0x558FAD1C`), tested with both Highpass files. Record: `11-engine-internals.md` "A defeated human's turn always ends"
- **The defeat screen keeps the display mode** (2026-12-05, owner's request after the same stalls): the burning defeat screen no longer switches a fullscreen game to 640×480 when Allow Resolution Switches is on; it stays at the game's size, as it already did with the switch off. `build_defeat_screen_mode.py` (`AoWz.exe`, one byte at `0x42931B`). Record: `07-ui.md` §20, "The defeat screen keeps the game's mode"
- **A breath or Witchfire kill no longer hits the attacker** (2026-11-16, vanilla): `TMapField.SendMapFieldMsg` cached the field's HN array once, so a handler that added a sprite to the field (the victim's corpse and blood) moved the array and later sprites read stale hex numbers -- the adjacent attacker's entry could read HN 0 and take the strike itself ("Dragon Golem hits Dragon Golem"). `build_fieldmsg_hn.py` rewrites the function in place (HSEPack.dpl `0x55607944`, 89 B, surgical `--undo`). `11-engine-internals.md`, "Map-field messages and the moving HN array".
- **A surrendering hero or leader already drops its items as on death** (2026-11-21, no patch): AoWx 1.37.434's "items survive surrender" was tested in a hidden copy and is already so in Ziggurat (manual surrender runs the death path; auto-combat has no surrender; cargo heroes are never surrendered). `11-engine-internals.md`, "Where a fallen or surrendering hero's items go".
- **Hero offers — how they work** (read 2026-12-03): each turn start, once the waiting period is over (6–18 days after the last hero came under the player), a 25 % synchronised roll; candidates are living, unowned, unplaced roster heroes of a race the player is Neutral or better with (`build_hero_neutral_join.py`, 2026-12-03; Polite or better before), at or under a level cap, costing less than the player's gold; pick weight chance²; the hero appears as an independent beside a random city of the player; price 9 × level + 9 gold; the cap is the map's "Player heroes" setting and counts the leader. Section "Hero offers" lists every formula, the hand-edited constants against vanilla, the generators, turn modes and what is not settled.

- **Fame** (`build_fame.py`, `build_fame_card.py`, `build_fame_pay.py`, 2026-12-03, owner's rulings): fame = the leader's level + earned fame (saved on `TPlayer`, never below 0). Each point pays 1 gold of upkeep; a hero needs fame ≥ his level; hero offers roll every turn at 10 % + 0.2 % per fame, divided by 1.5 + 0.5 per hero; heroes and the new **mercenary offers** (25 % + 0.5 % per fame, power rating up to fame / 4, price 100 / 75 / 50 % by race relation) appear at the player's largest cities; **item merchants** (2 % + 0.05 % per fame) offer one of the map's unowned items to a hero for its gold value. Every priced hire or purchase a human accepts (these three, independent parties and heroes met on the map, cities) is paid in gold, mana or both (1 mana = 2 gold; two pay buttons showing the price with a gold or mana glyph added to the Age10 font, the mana button added to the hero, party and city windows, whose rows are laid out at run time); hero and mercenary offers appear even when the player cannot pay, an unaffordable item offer is replaced by an affordable one the next turn. Earned in battle as (XP gained by your side − XP gained by the enemy) / 50, tenfold in the Arena, and by taking towns, razing as Evil, eliminating a player (+10); lost by the mirror cases. The leader's card shows the number under a new badge. Section "Fame".
- **Holy men cost more** (`build_holy_man_costs.py`, `Unitres.pfs` tag `0x1B`, 2026-12-10, owner's request): the Highman Chanter 25 → 30 and each race's tier-2 priest, cleric or shaman +10 (eleven units, 20–32 → 30–42). Upkeep does not change (2 × level); the AI's unit value and the mercenary price follow the cost. Undo it before `build_thunderstrike_units.py --undo` (record 145). `11-engine-internals.md`, "Unit gold cost".
---

## Open items — unresolved, with the check that would settle each

0b. ~~Turn Undead and Dispel Magic levels above I are never applied~~ **FIXED 2026-09-10, 🔨 APPLIED,
   UNTESTED** — `build_inherent_level_fix.py` on `AoWEPACK.dpl` (two VMT dwords, 6 bytes, no cave:
   `0x5571FE90` and `0x55721E0C` `+0x94` -> each class's own `GetLevel`; snapshot
   `backups\AoWEPACK.dpl.pre-inherentlevelfix`; surgical `--undo`, sha256 round-trip verified).
   `build_leadership_fix.py`'s `cave_abinherent` had made the grant compare `GetInherentLevel`, which
   `TTurnUndeadAbility` and `TDispelMagicAbility` inherit from the base as `return 0` — so buying
   either past level I deducted the points and applied nothing. ⚠ **The user's in-game checklist is
   outstanding** — see `02-abilities-modded.md` §B′, especially item 3: the fix also changes the hero
   level-up dialog's Cost column and Remove button for these two abilities, via four
   `GetInherentAbilityLevel` sites **in `AoWz.exe`** that a DLL-only scan missed.

1. **Storm effect roll's RNG generator.** It reaches `HitRole` (RAW) from a non-combat,
   non-re-anchored context with no sanctioned reseed bridge. `rng_audit.py` classifies it "already
   SYNC" with no per-site reasoning, and structurally cannot see this class of bug. **Settle with an
   in-game MP test across several turns**, watching for a late unrelated out-of-sync dialog.
2. **`build_turnundead_res.py`'s verifier is broken.** Running it reports `[x] cave zone 5580E2A0
   not free` against its own installed patch — a keystone encoding difference (`shr eax,1` assembles
   as 2 bytes where the installed form is 3). The feature works; the script cannot recognise its own
   state and hands a future session a false alarm.
3. **`build_magebane.py --undo`** zeroes its whole `0x200`-byte cave unconditionally
   (`build_magebane.py:499`). Its effect on Shield's chained cave has never been verified.
4. **Cave `0x5580DB40` is double-claimed.** `build_icestorm_lava.py`'s `CAVE2` occupies it live;
   `build_raiseterrain_mtn.py` declares the same address and expects zeros. That script is correctly
   shelved and its verify-before-write aborts cleanly, but it **can never be applied as written**,
   and neither script mentions the other.
5. Several strategic-map hazard DAM immediates (Town Quake, Poison Plant, both Grounds) are confirmed
   doubled only by a stage-count, not by an individual address. Byte-diff to confirm.
6. **Drill digs cave entrances — feasibility only, nothing built (2026-09-27).** Route: two new
   Construct-ability controls; the engine's structure build timer, gold check and exe build dialog
   already exist. Settled by five owner rulings listed in `10-ai-and-structures.md` §13 / Open items.
7. **FCWin "Blt Error": a battle replay jumped to `0xC08B5553`** (player report, 2026-11-13). The
   address is the tail of an `Enginep.dpl` import thunk, so some `call [reg+N]` used a pointer to
   Enginep code (a list class's VMT, or a freed object) as an object. Not reproduced on v2026.11.09b
   or the live build. Settle with the reporter's turn file or save, and whether re-watching from
   Event History repeats it. Evidence and decoding: `07-ui.md` Open items.

## Settled this session — do not re-litigate

| question | answer |
|---|---|
| Parry's attack penalty at `0x55767BE3` | **`0x08`** (live byte read). The `04` figure was wrong. |
| Is ability id `0xCD` a save-format ceiling? | **No.** `TAbilityOwner.ReadWrite` passes the data tag `0x32 + id` as a dword; `Engine.TPropertyTable.SaveToStream @0x5550FD0C` writes it wide when `tag > 0x7F` and `LoadFromStream @0x5550FC3C` reads it back. Channeling (`0xCE`) and Dread Aura (`0xCF`) are the first ids above it (2026-12-13); no save holding either has been loaded in game. `03-abilities-added.md`. |
| Ability `0x77` | **Entangle Strike**, applying Entangled `0x5E` — not "Death Strike". |
| Was Turn Undead's `GetTouchAttack` left un-doubled? | **No, it was doubled** — live bytes return 18/20/22/24/8. The long-standing claim that it kept vanilla's 9/10/11/12 was wrong. |
| Who owns `imul eax,eax,5` at `0x55725D9F`? | **`build_hitslope5.py`** — not an "undocumented hand edit". |
| Site-defender rosters | produced on **day 1**; `ExecuteSearch` only spawns what already exists. |
| Were the `Images/_*.ILB` faces "halved by a modding accident"? | **No — `_NAME.ILB` is AoW1's half-resolution twin of `NAME.ILB`, by design.** 86 pairs in `Images/`, 85 parse, **all 85 exact half-size**. Restoring a `_` set to full size destroys the low-res artwork. The real defect was 12 added hero faces sitting in `_H_Faces.ILB` at full size and missing from `H_Faces.ILB` — fixed by `build_faces_hires.py`, see `07-ui.md` §7. |
| `Modding Resources/backups/` | **deleted 2026-08-08.** It does not exist. 36 files referenced it. |
| `<root>/backups/` | **deleted 2026-09-10** (29 `.pre-*` snapshots, 52 MB, sitting inside the pristine vanilla install). `Ziggurat/backups/` is where scripts mint now, and it does not exist yet — it is created on demand. |
| Does any `.pre-*` binary snapshot survive? | **No.** Zero `*.exe.pre-*` and zero `*.dpl.pre-*` anywhere in the tree (measured 2026-09-10). Only 10 **data-file** snapshots remain — `.ILB`, `.pfs`, `.ail` — and each exists twice, once at the root and once in `Ziggurat/`. Revert is always the script's surgical `--undo`. |
| Zip or installer? | **Installer** — owner ruling 2026-09-11 supersedes the 2026-09-07 "plain zip" decision, which is now deleted from `12-re-toolchain.md` §13.3. Inno Setup 7, `installer/Ziggurat.iss`. A zip cannot copy the player's own vanilla data into `Ziggurat\` (that is what keeps the download 18 MB instead of 370) and cannot write the `Age of Wonders Z` registry key. |
| Offline or web installer? | **Both**, owner ruling 2026-09-27. `/DWeb` builds `Ziggurat Web Setup.exe`, which downloads and signature-checks `Ziggurat-payload.7z` from the latest release; `installer/build_installer.py <ver>` builds all five assets. ⚠⚠ Every release must carry the `.7z` + `.7z.issig` and, from 2026-10-22, `Ziggurat Setup <ver>.exe.issig` (`update.ps1` installs only a signed exe); the private key lives outside this tree. `12-re-toolchain.md` §13.3a. |
| What is the version number? | **The release date**, owner ruling 2026-09-28: `build_version_stamp.py <AppVer> --apply` writes `Version: Ziggurat <AppVer>` into `Dict/ResStr` before staging; `build_installer.py` refuses a mismatch. The engine's own 20.21.78 (`SetVersion` in `TAoWEngine.Create`) stays fixed for the MP handshake. `12-re-toolchain.md` §13.5. |
| Does an update rewrite every file? | **No, from the release after 2026-11-02**: the offline installer leaves a payload file alone when its installed SHA-256 already matches (`Check: PayloadFileNeeded`, hashes taken by ISPP at compile time). Inno replaces a file by deleting it before renaming its new copy into place, so an antivirus that quarantines the copy leaves the file missing (a player's `VCL30.dpl`, 2026-11-02); fewer writes, fewer chances. `12-re-toolchain.md` §13.3b. |
| Does the installer ship the manual? | **No** — the Pages site is the manual and the changelog. Nor its **builder**: `build_ziggurat_manual.py` + `Ziggurat Manual.html.build.json` joined `NEVER_SHIP` on 2026-09-13, payload 347 → 345. |
