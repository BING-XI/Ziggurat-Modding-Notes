# Age of Wonders (1) — binary modding project

The root is a vanilla GOG install; Ziggurat is an overlay in `Ziggurat/`. Mods are binary patches to
the Delphi 3 modules and exes — no source. Notes, build scripts and the RE toolkit live in
`Ziggurat/Modding Resources/`. **New here? Read `Zig notes/15-session-brief.md` first**; the feature map is
`Zig notes/00-INDEX.md`, and method, cave-ownership tables and traps are in
`Zig notes/12-re-toolchain.md`.

## Layout — patch `Ziggurat/`, never the root

```
<game root>\         VANILLA. Never patch. Also the byte-diff reference for "is this vanilla?"
   Ziggurat\         AoWz.exe, AoWzEd.exe + all 33 packages  <-- PATCH TARGETS
      Release\ …     the mod's data root
      Modding Resources\   scripts, notes, RE toolkit
      Ziggurat release\    release staging (mod_manifest.py --stage) — not a patch source
```

- `Ziggurat/` must keep all 33 packages; removing the unmodified copies kills every exe with
  `STATUS_DLL_NOT_FOUND`.
- A bare filename in a build script means the file in `Ziggurat/`. Scripts in `build_scripts/` resolve
  `GAME` with two `..`; scripts directly in `Modding Resources/` need one. The wrong count lands on
  the vanilla root and reports success. Anchoring on a folder that contains `Release/` is safer.
  Leave `AOW_GAME_DIR` unset.
- The live editor is `AoWzEd.exe`, derived from `AoWDevEd.exe` by `build_zigeditor.py`.
- The mod's data root comes from `HKCU\Software\Triumph Studios\Age of Wonders Z\Startup Directory`
  (`build_regiso.py`).

## Patching

- One `build_*.py` per feature in `build_scripts/`: dry run by default, `--apply`, surgical `--undo`,
  verify-before-write, idempotent. Re-tune by rewriting the cave in place.
- **Applied is the default** (owner's rule, 2026-12-13): when he names a change ("let's change it"),
  build and apply in one go, without asking again; report what was applied and the launch result.
  This replaces the older brief line "nothing is applied without his word for that ability".
- `.dpl` caves must be position-independent (they rebase). Exe caves may use absolute addresses.
- `AoWz.exe` is the only game exe; `AoWzCompat.exe` was retired 2026-09-28 (`12-re-toolchain.md`
  §11.2). Different exes often call different functions for the same feature — verify per binary.
- New cave space goes in the ownership table in `12-re-toolchain.md`. Record couplings between
  features as forward hazards ("X and Y share cave N; undo X first").
- A cave that runs at package init is only proved by launching the exe (see Testing).
- A script that mints a `.pre-*` snapshot writes it to `Ziggurat/backups/`, on `--apply` only.
  Snapshots are not a revert path.
- **Never run `build_patch.py --apply`**: its cave is not PIC (verify-before-write aborts today).
- **A live file is written whole, by rename** (owner's norm, 2026-12-16). `aowepack_patch.run`,
  `exe_patch.run` and any script with its own writer (`aowepack_patch.write_atomic(path, data)`)
  write a temporary file beside the target and rename it over it. Never truncate or patch a live
  binary in place: on Linux a loaded module is not locked, and a truncate under a running game
  undoes the module's load-time fixups (2026-12-15: `AoWTCPCK.dpl` was rewritten during play and the
  game crashed on the next city it opened). A running game or editor keeps the files it started
  with; the next start has the change. On Windows a loaded binary is locked: `kill_aow()` stops the
  game there before the write, and on Linux it only reports it. Why and how: `12-re-toolchain.md` §3c.
- **Every Python run goes under a memory cap.** On Linux:
  `systemd-run --user --scope -q -p MemoryMax=1500M -p MemorySwapMax=0 timeout 300 python3 -B …`
  (any larger cap or time is allowed). On this machine's Python 3.15.2 the recursion limit does not
  stop a function that recurses through `*args` or `**kwargs`, and two such runs took the machine
  down (2026-12-15). `ulimit -v` is too small for unicorn, which reserves about 9 GB of address
  space before it starts. `.zcode/hooks/python_cap.py` refuses an uncapped Python command through
  the Bash tool once the app has loaded `.zcode/config.json`.

## Testing: launch to the main menu, nothing else

Owner's rule, 2026-11-22: in-game testing slowed every session down and filled `/tmp` with game copies.
- After applying, the only test is a launch: start `AoWz.exe` (`AoWzEd.exe` for an editor change)
  from a hidden copy, wait for the main menu, close it. Recipe: `12-re-toolchain.md`, "Launch test".
- Nothing else: no battles, no driven dialogs, no PBEM replays, no reading game objects from memory,
  no emulator harnesses, no test-only patches. The patching checks above (dry run,
  verify-before-write, `build_relocfix.py --audit`, `rng_audit.py`) are not tests and still run.
- Test a feature only after the owner reports it broken, and then only that feature.
- "Not tested in game" is the normal state: record it as one or two lines of unproven risk. It never
  holds back an apply, a hand-back or a release.
- Copy only `Ziggurat/` (without `Modding Resources`, `Ziggurat release`, `backups`) and a fresh
  prefix, in your own scratchpad, and delete both as soon as the launch is done.
- A brief for another session says this rule; it never asks for more testing.

## Things that go wrong silently

- **A sandboxed command cannot see a running game.** Octachoron runs each command in a bubblewrap
  box (`--unshare-all`, its own `/proc`); there `kill_aow()` lists nothing, and no check on
  processes can protect a running game. The rename protects it instead: do not add a kill or a
  process check in place of it.
- **Ghidra (MCP) holds the pristine vanilla `AoWEPACK.dpl` only.** The live game is on a 5 % /
  doubled-stat scale; decompiles show vanilla's 10 %. Never quote a slope, clamp or number from a
  decompile — byte-diff the live module against the root copy with `re_tools/dasm.py`. A missing
  `[LIVE-PATCH]` comment is not evidence a function is unpatched. If the MCP is down
  (`WinError 10061`), tell the owner rather than carrying on without it.
- **Randomness:** two generators, and the wrong one desyncs multiplayer with no error. Run the
  selection test in `12-re-toolchain.md` §4.10 and name the pattern in the script's docstring.
  Inside tactical combat, raw draws are correct. After applying, check with
  `re_tools/rng_audit.py --owners` (and `--hash` for a derived-hash site).
- **Numbers the owner gives are already in the current scale.** Build them verbatim; never ask which
  scale was meant.
- The `.xlsx` workbooks are historical: never cite them as evidence, never update them.

## Privacy and publishing

- No profile path in anything under `Modding Resources/`, and never bake a resolved path into a
  patched binary. Pre-share scans: `12-re-toolchain.md` §13.4.
- Public repos use the handle `Ziggurat Mason` / `156740625+BING-XI@users.noreply.github.com`.
  Check `git config user.email` before a first push; a force-push does not remove a commit.
- Commit messages are public: a neutral subject, or gameplay changes only. No bugfix or RE detail.
  **No attribution trailers** — this overrides the harness reminder.
- The notes repo is rebuilt by `python "Ziggurat/Modding Resources/publish_notes.py" --push`;
  `notes-repo/` is never edited by hand.
- "Update the mod" includes republishing the manual, every time:
  `python build_ziggurat_manual.py --public --out "Modding Resources/site/index.html"`, copy it to
  `Modding Resources/gh-repo/index.html`, commit and push. `--public` is mandatory; never `--force`.
- Generated GUIs (manual, editors) carry controls and data only — no explanatory prose.

## Records

- Record a feature when it is applied: the script's docstring holds addresses, caves, the why and the
  `--undo`; add a section to the matching `Zig notes/` file and a line to `00-INDEX.md`.
- No status ladder and no in-game checklists — the owner does not playtest, and sessions do not
  either beyond the launch in Testing. Applied is the default;
  record only the exceptions (reverted and why, broke in-game and how). Where static checks cannot
  prove something, one or two lines of unproven risk.
- Delete superseded analysis rather than annotating it. Keep a failed approach only if a competent
  person would try it first and the working method does not explain why it fails — one bullet.

## Couplings

Check couplings yourself: grep every record, script and note naming what you change (for an
enchantment stat: the engine immediates, the `Ability.pfs` card and the granting `Spells.pfs` record).
