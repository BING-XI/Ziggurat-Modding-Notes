# 15 — New-session brief

**Orientation for a fresh chat (and a reminder for an old one) on the Ziggurat modding project.**
This is not the rulebook: the root `CLAUDE.md` is, and it wins if the two disagree. The live file wins
over any note. Last reviewed 2026-12-15. Keep it short: orientation, not a reference; update it when the
reading order changes, not for every feature.

Paths below are relative to `Ziggurat/` unless noted; the root vanilla install is one level above
it. The map and the feature notes are in `Modding Resources/Zig notes/`, the patches in
`Modding Resources/build_scripts/`, the RE toolkit in `Modding Resources/re_tools/`.

## First five minutes

1. Read this file.
2. Read the root `CLAUDE.md` — the rules.
3. Read the top of `Modding Resources/Zig notes/00-INDEX.md` (the map, the file table, the booby
   traps), then grep it for the task.
4. Read the owning feature's note section and its `build_*.py` docstring.
5. Treat `Modding Resources/Zig notes/12-re-toolchain.md` as a reference: start with its status
   table and headings and read the sections you need. It is large; no one reads it end to end.

## The project in 30 seconds

- Age of Wonders 1 (1999, GOG), no source: Delphi 3 modules and packages. Ziggurat is an overlay:
  binary patches plus data, art and installers. `Ziggurat/` is the patch target; the **root**
  vanilla install is the reference and must never be patched.
- `AoWz.exe` is the game, `AoWzEd.exe` the editor. `AoWEPACK.dpl` is the engine (and auto-combat);
  `AoWTCPCK.dpl` is manual combat. Most features patch one or both; some also patch the exe, the
  editor or `Network.dpl`. All 33 packages must stay in the folder.
- The game's data is under `Release/` (`*.pfs`, `*.hss`, `*.ahl`, `*.ail`); art and sound libraries
  are in `Images/`, `Sfx/`. The install folder is the registry's
  `HKCU\Software\Triumph Studios\Age of Wonders Z\Startup Directory`. A copied install with the old
  key loads the old folder and reports missing files. `Ziggurat release/` is staging, not a patch
  source.
- The record of a patch is its `build_*.py` docstring (addresses, cave, why, `--undo`), the matching
  note section and the live bytes. There is no source tree to read.

## The engine model you need

- **Abilities are shared objects; per-unit state is separate.** `TAbilityControl.GetAbility` returns
  the shared `TAbility` from the registry (`[AoWHSSet + 0x80]` in AoWEPACK). A unit holds an enabled
  bitset and a separate list of ability data records; the level getters read the records, the
  enable tests read the bitset, and the two can disagree. A per-unit rule hooks a site where the
  unit is an argument — e.g. `TAbstractUnit.GetAbilityEnabled` VMT `+0x148`, which THero overrides
  for items — not the shared object.
- **Ability and spell ids are indexes; PFS records are id + 10.** `Ability.pfs` and `Spells.pfs` hold
  the data, and once a record exists the data file wins for its tags. Names live in
  `re_tools/ability_names.py` (and `build_scripts/herodlg_cats.py` for the hero level-up dialog);
  an id missing there prints as `?`. The PFS records are owned by `build_*_pfs.py` and, for shared
  card text, `build_pfs_typos.py`.
- **Two combat engines, two answers.** Manual combat is in AoWTCPCK; auto-resolve (TFastCombat) in
  AoWEPACK. A combat feature usually needs both halves plus the AI (TCAI in AoWTCPCK). The same stat
  can be encoded in several places; find all of them before changing one.
- **Ranges are bands.** `TRangedAttackAbility` stores the band at +0x28 (`GetRangeRA`, VMT +0x10C);
  bands 1/2/3 are 4/8/12 hexes. Manual converts the band to a mode (`GetCombatMode`) at four gates;
  auto-resolve has `fcValidRoundDistance`, which adds 1/2/4 rounds of closing. A range request is
  "find every consumer of the getter", not "change a constant".
- **Caves and hooks.** New code lives in an owned slot in a DPL (or the exe). `.dpl` caves are
  position-independent: reach globals through a call/pop anchor, and respect `.reloc` entries
  rather than overwriting an absolute operand. Exe caves may use absolute addresses. Hooks are
  usually a 5- or 6-byte jump/call over verified vanilla bytes. The cave ownership table is in 12;
  one slot has one owner, and a hook inside another script's cave has a chain to respect. The owning
  script's dry run is the quickest "is this installed?" check.
- **Two RNGs, and a closed set of patterns.** `TAoWHSMap.Random` is the replicated draw;
  `System.RandInt` is the per-process raw one, correct inside tactical combat after the combat
  reseed. Use the selection test in 12 §4.10: P1 synced draw, P2 combat raw, P3 cosmetic raw,
  P5 reseed-from-state (the preferred vanilla idiom), P4 derived hash. Name the pattern in the
  script's docstring and run `rng_audit.py`.
- **New state is a layout change.** A new per-unit or per-battle field must grow the class and be
  streamed in `ReadWrite`; changing an instance size can break scripts that tell classes apart by
  size. Check the note for the class and its size before adding a field.

## What is true, and in what order

- **Behavior now:** the live file in `Ziggurat/` (read it with `re_tools/dasm.py`), and the owning
  script's dry run for "is it installed?". Ghidra holds the pristine vanilla `AoWEPACK.dpl` only;
  the live game is not vanilla (the 5 % / doubled-stat scale). Never quote a slope, clamp or number
  from a decompile without a byte-diff; a missing `[LIVE-PATCH]` comment is not evidence. If the
  Ghidra MCP is down, tell the owner rather than carrying on without it.
- **The patch's intent:** the owning `build_*.py` docstring, then the matching `NN-*.md` section,
  then `00-INDEX.md` (the map; it can lag).
- **How to work:** the root `CLAUDE.md`. It wins over this brief.
- **Never evidence:** the `.xlsx` workbooks, a `.pre-*` snapshot as a revert path, a previous chat's
  memory, an unverified code comment.

## Task router

| if the ask is... | read first | then / also check |
|---|---|---|
| a new unit ability, attack or passive | `03-abilities-added.md` | the closest existing ability's `build_*.py` + `_pfs.py`; id ladder; `Ability.pfs` record (id + 10); `ability_names.py` / `herodlg_cats.py`; card text (`build_*_pfs.py` or `build_pfs_typos.py`); any manual-combat half |
| changing an existing ability's numbers or behaviour | its line in `00-INDEX.md` and owning script | the engine immediate(s), the `Ability.pfs` card, any granting `Spells.pfs` record; both combat halves; the AI estimate |
| a new spell or enchantment | `05-spells-added.md` or `04-spells-modded.md` | `Spells.pfs` record, registration, icon; manual text if the spell is reworked |
| AI behaviour | `10-ai-and-structures.md` | `01-combat-maths.md`; both AIs; both engines; the value functions |
| UI or editor | `07-ui.md`, `08-editor.md` | generated GUIs carry data and controls only; test the editor by launching it |
| terrain, movement, map levels | `09-terrain-movement.md` | path search, both AIs, the movement tables |
| items, file formats, saves, arena | `11-engine-internals.md` | item records, class sizes, `ReadWrite` |
| heroic options or ratings | `13-heroic-options-standard.md`, `14-ability-ratings.md` | the choice scripts and data |
| release, manual, public repo | `12-re-toolchain.md` §13–14 and the root `CLAUDE.md` | notes repo, manual rebuild, privacy scans |
| a player suggestion | the feature's line in `00-INDEX.md` | find the owning script, then every consumer: manual gate, AI, auto, preview, card, UI, text |

## Finding a feature fast

- **By name:** grep `00-INDEX.md`; it lists the feature with its scripts and note. Then read the
  owning script's docstring.
- **By ability id or name:** `re_tools/ability_names.py`, `build_scripts/herodlg_cats.py`,
  `heroskill_races.py`, the registration in a `build_*.py`, and `Ability.pfs` record = id + 10.
- **By spell id:** the `04`/`05` notes and `Spells.pfs` record = id + 10.
- **By address:** the cave ownership table in 12, then grep `build_scripts/*.py`; disassemble with
  `re_tools/dasm.py`.
- **Is it installed?** The owning script's dry run. A permanently reported `MISMATCH cave` can be
  the correct state when another script owns that cave (see the booby-trap table in `00-INDEX.md`).
  A script that hooks at package init is only proved by launching.
- **Who owns these bytes?** Grep every build script and the ownership table; do not add a second
  hook on the same site without chaining.

## The default loop

1. State the rule in one line. For a player suggestion, find the choke point and take the narrow
   reading; say what you assumed.
2. Find the feature: index → note → owning script; read the docstring and the note section.
3. Check couplings: grep every record, script and note naming what you change. For a stat: engine
   immediates, the `Ability.pfs` card, any `Spells.pfs` grant. For an ability: id ceilings,
   registration, VMT, both combat halves, AI, card, save. For new state: class size and `ReadWrite`.
4. Verify the live bytes against the root vanilla; choose data or code; for code, claim a free cave
   slot from the table and respect `.reloc` and PIC.
5. One `build_*.py` per feature (plus its `_pfs` / `_tc` / `_exe` halves): dry run by default,
   `--apply`, surgical `--undo`, verify-before-write, idempotent. Re-tune an owned cave in place;
   do not fight its owner. A script with its own writer of a binary writes through
   `aowepack_patch.write_atomic`.
6. Dry run until clean; run `build_relocfix.py --audit`, and `rng_audit.py` if you draw. No battles,
   dialogs, replays, memory reads or emulators.
7. Apply the code, then the data half; re-run the dry runs; do the launch test (12's "Launch test").
8. Record: docstring; a dated note section; a line in `00-INDEX.md`; the cave row and couplings;
   update the name, card or manual if the change makes them stale.
9. Report: what was applied, the launch result, one or two lines of unproven risk. No status ladder,
   no in-game checklist.

## Traps that have cost the most

- **Root vs Ziggurat.** Patch `Ziggurat/` (or the exe inside it); never the root. The root is the
  vanilla byte-diff reference.
- **Ghidra is vanilla only.** Do not trust a decompiled number; the live game is scaled. Byte-diff
  the live module with `re_tools/dasm.py`.
- **`build_patch.py --apply` is forbidden.** Its cave is not PIC, and it overwrites the pristine
  backup. Never run it.
- **A live binary is written whole, by rename.** Never truncate or patch an `.exe` or `.dpl` in
  place: on Linux a loaded module is not locked, and a truncate under a running game undoes the
  module's load-time fixups (2026-12-15, a crash on opening a city). A running game keeps the files
  it started with. A sandboxed command cannot see the game, so no check on processes can stand in
  for the rename. `12-re-toolchain.md` §3c.
- **A `.pre-*` snapshot is not a revert path.** Many scripts have no `--undo`; read the script
  before promising one. `--undo` is not a preview; never sweep it to "read state".
- **Package-init caves are only proved by launching.** The only game test is the launch to the main
  window; no battles, dialogs, replays, memory reads or emulators.
- **Two RNGs.** The wrong one desyncs multiplayer silently. Use the §4.10 selection test, name the
  pattern, audit.
- **The xlsx is historical.** Never cite it as evidence, never update it.
- **The owner's numbers are current scale.** Build them verbatim; do not ask which scale.
- **PFS record = id + 10; the enabled set and the data records can disagree.** Check both; the set
  is not the level.
- **`IsClass` is nil-safe, not garbage-safe.** Check the class before a `+0x4C` dereference; a wall
  reuses bytes that look like a unit.
- **A moved install loads its old folder.** The data root is the registry key; the tell is error
  dialogs showing a different folder. Keep all 33 packages.
- **No profile paths** in anything under `Modding Resources`, and no resolved path baked into a
  binary. Public commits: gameplay only, neutral, no attribution. `notes-repo/` is generated
  (`publish_notes.py`) and the manual is generated from the data; never hand-edit either.
- **Read the booby-trap table in `00-INDEX.md`** before running any `--apply` you did not write.

## How the owner works

- Applied is the default for a named change: build and apply, then report what was applied and the
  launch result; do not stop for permission again.
- Sessions do not playtest beyond the launch; the owner may report breakage later. "Not tested in
  game" is normal: record one or two lines of unproven risk and do not hold back an apply.
- No status ladder, no in-game checklist; record exceptions only.
- Generated GUIs carry data and controls only, never explanatory prose.
- "Update the mod" includes republishing the manual; publish the notes repo with its script when
  asked. Public commits use the handle and gameplay-only messages, with no attribution trailers.

## A worked example (2026-12-15)

"Make the alchemical flask get Hurl Boulder's range on units with Hurl Boulder." `00-INDEX.md` found
the flask (`0x4F`) under Earth/Fire; `05-spells-added.md` and `build_satchels*.py` pointed at its
range band; the range was read at two call sites of `TRangedAttackAbility.GetRangeRA` — one feeding
all four manual gates, one auto-combat's round distance. A small AoWEPACK cave (`build_flask_range.py`)
answers for id `0x4F` when the owner's `GetAbilityEnabled(0x18)` is true and returns Hurl Boulder's
own band; the card text moved in the owning `build_satchels_pfs.py`; the slot went into 12's table;
a note section and an index line followed; the launch test was the only game test. That is the shape
of a small feature: one choke point, every consumer, one script, a record, a launch.

## Where to go next

- `Modding Resources/Zig notes/00-INDEX.md` — the map and the booby traps.
- `Modding Resources/Zig notes/12-re-toolchain.md` — method; use its headings, not the whole file.
- `Modding Resources/build_scripts/` — the patches and their docstrings.
- `Modding Resources/re_tools/` — the toolkit (`dasm.py`, `ability_names.py`, `ranged_stats.py`,
  `idladder.py`, `rng_audit.py`); read a tool's docstring before you use it.
- The root `CLAUDE.md` — the rules.
- When a note and the live binary disagree, the live binary is the truth: byte-diff it and say so.
