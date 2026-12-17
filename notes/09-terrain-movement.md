# Terrain & Movement

Everything about the strategic-map hex/terrain system and strategic movement: terrain and overlay
ids, the movement-cost matrix, how a terrain change propagates into rendering (transitions, water
shores, roads, bridges, mountains), the two new flying/floating-only terrains (Chasm and Sky),
every terrain-changing spell, the Raise/Level Terrain pair, terrain-triggered unit effects
(elemental healing, fire healing fire units), the movement-predictor fix, and the Path-ability
terraform-on-move system. It does **not** cover: the general per-hex ring-detection RE technique
(used here by the Path outer-ring feature, but written up as a reusable technique in
`12-re-toolchain.md`); Grip of Winter's own cooling-ladder design (`05-spells-added.md` — this file
covers only the terrain-side coupling with Raise Terrain's underground-Earth feature); tactical
combat damage/terrain rendering; or unit-stacking/army mechanics.

## Status table

| Feature | Status | Owning script | Binary |
|---|---|---|---|
| Tactical group move — plan front-first, cluster around the clicked hex | applied 2026-09-24, v2 2026-10-15, v3 2026-11-29, v4 2026-12-04, v5 2026-12-07 | `build_group_move_tc.py` | AoWTCPCK.dpl |
| World-map group move — plan front-first, pass over parties that are leaving | 🔨 APPLIED, UNTESTED (2026-09-25) | `build_group_move_map.py` | AoWEPACK.dpl |
| Chasm & Sky — movement rows + Coast water-filter | 🔨 APPLIED, UNTESTED (v1 2026-07-24) · ✅ **v2 rows CONFIRMED WORKING (2026-09-21)** — Fly row fully open, Bridge column opened in the 5 walking-family tables | `build_chasm_sky_movement.py` | AoWEPACK.dpl |
| Roads on Dirt; bridges on Chasm and Sky (5 new resources) | ✅ CONFIRMED WORKING (2026-09-21) — 1131 children | `build_hss_addresource.py` | Release/Release.hss |
| Sky/Chasm bridges need land at both ends (the water rule), no chaining | 🔨 APPLIED, UNTESTED (2026-10-01) | `build_bridge_skychasm.py` | AoWEPACK.dpl |
| AoWx battlefields for Sky, Clear Sky and Chasm (step 11) | applied 2026-11-21 | `build_skychasm_combat_art.py`, `build_skychasm_combat_tc.py`, `build_aowx_sky_render.py` | comb_res.pfs, Images, TCMaps, AoWTCPCK.dpl, AoWEPACK.dpl |
| Chasm & Sky — editor palette (brushes + cross-level) | ✅ CONFIRMED WORKING (2026-07-24) | `build_deved_terrainpal.py` | AoWDevEd.exe |
| Chasm & Sky — tile art, v2 grade | 🔨 APPLIED, UNTESTED (2026-07-30) | `build_chasm_sky_art.py` | Release/Release.hss |
| Chasm & Sky — dense Sky variant 7 retired (barred pixels; owner: too busy) | applied 2026-10-03, editor loads it | `build_sky_dense_retire.py` | Release/Release.hss |
| Chasm & Sky — edges v3: water/ice and CaveWater dissolve into the void, long cliff under land | applied 2026-10-03; rendered live in AoWzEd | `build_skychasm_edges.py` | AoWEPACK.dpl + `Images/` HEXTRANS, Waterhex, IceHex and their `_` twins |
| Chasm & Sky — cliff transitions, v2 remap | ✅ CONFIRMED WORKING (2026-07-27) | `build_chasm_sky_transitions.py` | AoWEPACK.dpl |
| Chasm & Sky — spell/ability guards (7 sites) | 🔨 APPLIED, UNTESTED (2026-07-27) | `build_chasm_sky_spellguard.py` | AoWEPACK.dpl |
| Chasm & Sky — per-hex animation | SPECULATIVE — fully designed 2026-07-30, declined by the user | none written | — |
| Chasm & Sky — structures: Sky reads as Chasm at the pad | ✅ CONFIRMED WORKING (2026-09-20) | `build_pad_skyalias.py` | AoWEPACK.dpl |
| Chasm & Sky — structures: no ground under a pad on Water/Lava/CaveWater/Chasm | ✅ CONFIRMED WORKING (2026-09-20) | `build_pad_transparent.py` | Release/Release.hss + 6 ILBs |
| **Firmament map level** — a 4th map level (index 3) filled with SKY terrain `0x0E`; surface-like vision, global-target spells, storm spells and Bird's View, `TCave.PlaceHX` guarded. Full record in `11-engine-internals.md` §"Firmament map level" | 🔨 APPLIED, UNTESTED (2026-09-06, v2) | `build_maplevel4.py` (+ in-place re-tunes of `build_shipyard_income.py`, `build_waterheal.py` v6; UI half `build_skylevel_ui.py`) | AoWEPACK.dpl + AoWz.exe |
| **Abyss map level** — a 5th map level (index 4), an ordinary cave level below Depths; caves link Depths↔Abyss through the level order instead of level±1. Full record in `11-engine-internals.md` §"Abyss map level" | 🔨 APPLIED, UNTESTED (2026-09-27) | `build_maplevel4.py` v3 (+ in-place re-tunes of `build_skylevel_ui.py` v4, `build_deved_levelnav.py` v2, `build_shipyard_income.py`, `build_townquake_retune.py`) | AoWEPACK.dpl + AoWz.exe + AoWDevEd.exe → AoWzEd.exe |
| Flying between map levels — click Flying to fly the party up/down; Sky/Chasm rule, all movement spent; clickable only when a flight is possible | 🔨 APPLIED (2026-09-26) · broke in game (AV on click), fixed 2026-10-13 | `build_fly_levels.py` | AoWEPACK.dpl |
| Spectral Wings flies up/down as Flying does | applied 2026-10-27 | `build_wings_fly.py` | AoWEPACK.dpl |
| Falling — a unit that loses flight over Sky/Chasm falls to the level below ((size+1)×2d10 physical per level); an airship's passengers fall when it is destroyed there, in battle or on the map; landing on enemies starts a battle (no retreat, inside the walls); losing footing on water / lava / mountain / Earth / Rock is 3d10 / 4d10 fire / 2d10 and a shunt, passengers of sunk ships included | applied 2026-10-27; battle and hazards 2026-10-28 | `build_flight_fall.py` | AoWEPACK.dpl + AoWTCPCK.dpl |
| Terrain rolls draw from the synced RNG (3 sites) | 🔨 APPLIED, UNTESTED (2026-08-31) | `build_rng_lockstep.py` (owned by the RNG/core-engine doc; two of the three sites are caves this file covers) | AoWEPACK.dpl |
| Ice Storm: Lava → Wasteland + per-proc gate | 🔨 APPLIED, UNTESTED — base redirect + 50% skip ✅ confirmed 2026-07-07. Since 2026-09-25 each proc **takes effect** 25% of the time (owner ruling; one byte, `0x5580DB4E` `je`→`jne`) | `build_icestorm_lava.py` — **⚠ never run `--apply` again**, see below; the rate flip is `build_icestorm_gate25.py` | AoWEPACK.dpl |
| Fire Storm: desert hills (and other decor) burn and turn to lava; half of each cast's lava shimmers and reverts to desert, 25 % a turn | applied 2026-11-05 | `build_firestorm_lava.py` | AoWEPACK.dpl |
| Raise Terrain: lava → 50% dirt, no mountain (surface) | ✅ CONFIRMED WORKING (2026-07-08) | `build_raiseterrain_lavadirt.py` | AoWEPACK.dpl |
| Raise Terrain: mountain art matches underlying terrain | 🔨 BUILT, NOT APPLIED (2026-07-07) — premise disproved in-game the same day; cave address now foreign, see below | `build_raiseterrain_mtn.py` — shelved, do not apply as written | AoWEPACK.dpl (would-be) |
| Raise Terrain underground → temporary Earth | 🔨 APPLIED, UNTESTED (2026-09-03) | `build_raiseterrain_ug_earth.py` | AoWEPACK.dpl |
| Elemental terrain heal (Water/Air/Earth/Fire) | ✅ CONFIRMED WORKING (2026-08-30, v4) · 🔨 v6 Firmament (Earth excluded, Air included) APPLIED, UNTESTED (2026-09-06) | `build_waterheal.py` | AoWEPACK.dpl |
| Fire heals fire units (226/228) | ✅ CONFIRMED WORKING (v1 2026-07-07, v2 2026-08-29) | `build_firefeed.py` | AoWEPACK.dpl + AoWz.exe |
| Movement predictor fix (v1→v4) | 🔨 APPLIED, UNTESTED (2026-07-05) | `build_patch.py` — **⚠ never run `--apply`**, see below | AoWEPACK.dpl |
| Party movement above 50: the Party panel, later turns of a planned path and the AI no longer read 50 | applied 2026-11-29 | `build_army_mp_cap.py` | AoWEPACK.dpl |
| Path abilities: radius +1, 25% outer-ring proc | ✅ CONFIRMED WORKING (2026-07-08) | `build_path_outerring.py` | AoWEPACK.dpl |
| Move-cost: Sandworm/tunneler faster on desert | SPECULATIVE — feasible (85%/75%), not built | none written | — |
| Earth/Rock block sight; v6 snapshot keeps fog counts balanced across terrain edits | v6 applied 2026-10-04 | `build_los_terrain.py` | AoWEPACK.dpl |
| Earth/Rock brush on surface Water/Ice replaces the water hexagon (was a crash) | applied 2026-10-04 | `build_isohex_replace.py` | HSEPack.dpl |
| Move-cost: Snow/Desert +1 for walkers; Frostlings and Snow Concealment on Snow, Azracs and Desert Concealment on Desert at the Grass cost | 🔨 APPLIED, UNTESTED (2026-09-27; Concealments 2026-11-09) | `build_race_terrain_move.py` | AoWEPACK.dpl |
| Haste: +8 maximum movement points; its 1-off-each-hex block is skipped | applied 2026-10-19 | `build_haste_moves.py` (record: `04-spells-modded.md`, "Haste") | AoWEPACK.dpl |
| Wheeled (`0xC0`): a road hex costs 2, not 3; no stacking with Enchanted Roads | applied 2026-10-19 | `build_wheeled.py` (record: `03-abilities-added.md`, "Wheeled") | AoWEPACK.dpl |
| A bridge over water is bare water to the Undead while Sanctify Rivers stands | applied 2026-12-15 | `build_sanctify_rivers.py` (record: `05-spells-added.md`, "Life/Water: Sanctify Rivers — as built") | AoWEPACK.dpl |

## Reference: terrain, overlay and hex geometry

### Terrain ids — the row of every movement/transition table (`field+0x14`)

| id | name | id | name |
|---|---|---|---|
| 0 | Water | 8 | RockWall (Rock) |
| 1 | Grass | 9 | Lava |
| 2 | Desert | A | CaveWater (uWater) |
| 3 | Snow | **B** | uWasteland → **CHASM** |
| 4 | Steppe | C | Dirt (uDirt) |
| 5 | Wasteland | D | CaveIce (uIce) |
| 6 | Ice | **E** | Coast → **SKY** |
| 7 | EarthWall (Earth) | F | Border (impassable to everyone; excluded from transitions) |

All 16 rows are allocated. A 17th terrain id would mean rewriting every 16-stride table, the
`terrain*16` transition-image-id scheme, resource registries and the editor palette — a rewrite,
not a patch. **B and E were free only because nothing shipped ever used them**: `B` (uWasteland) is
a byte-clone of the underground-wasteland pattern with no placed instances, and `E` (Coast) is a
byte-clone of the Water row (Swim 4, Fly 4, bridge-crossable, land-impassable, plus a
`TerrainChanged` special-case that renders it as plain Water — see Chasm & Sky below) that nothing
in the verified spell/terrain-write map ever writes to. Triumph's own editor terrain dropdown
labels `0xB` **"Reserved"**, confirming it was never given a real identity.

### Overlay ids — the column (`field+0x15`, signed, −1 = none)

None(−1), Mountain(0), Forest(1), Hill(2), Vegetation(3), Road(4), Bridge(5), Rubble(6),
Structure(7), Obstacle(8), L.Veg(9), Solid(A), Ooze(B), Res(C), Res(D), Res(E).

⭐ **Mountain is an overlay, not a terrain.** `TMountainMO.GetOverlay @0x557A2DC8` clamps any
declared value to 0, so "is this a mountain hex" is one compare — `[field+0x15]==0` — that works
identically on every terrain row and every map level (surface or underground). Plain hexes carry
`0xFF` (none), never `0`; adversarial proof: `TMoveControl.DefaultMoveOnMovePointProc
@0x557454D8` indexes `table[terrain*16 + overlay + 1]`, and if plain ground carried overlay `0` it
would resolve into the (mostly-impassable) Mountain column — the whole map would be unwalkable.

Columns entirely `0xFF` in every one of the 8 tables — free for new mechanics: **Solid (0xA)**,
**Res-D**, **Res-E**. **Res-C (0xC) is a vanilla flying-only column** (only the Fly/Float table has
costs there: 4 surface / 5 underground in the installed DLL) that nothing currently places.

### Movement cost — the (terrain × overlay) matrix

`TMoveControl.DefaultMoveOnMovePointProc @0x557454D8`: `cost = table[0x31 + terrain*16 + overlay]`
(row = terrain, column = overlay+1; `0xFF` = impassable, sign-extended). Eight 256-byte (16×16)
base tables, one per movement **ability**, static data in `AoWEPACK.dpl` — directly file-patchable:

| # | VA | Ability |
|---|---|---|
| 0 | `558E84FC` | Walking |
| 1 | `558E85FC` | Swimming / Water Walking / Liquid Form |
| 2 | `558E86FC` | **Flying / Floating / Wind Walking — one shared table** |
| 3 | `558E87FC` | Forestry |
| 4 | `558E88FC` | Cave Crawling |
| 5 | `558E89FC` | Mountaineering |
| 6 | `558E8AFC` | Fire Immunity / Fire Halo |
| 7 | `558E8BFC` | Tunneling |

At startup `SUB_L55744B2C @0x55744B2C` combines the 8 base tables (element-wise MIN) into all 256
move-type-bitmask combinations, `MovePointTables @0x558EA040` (BSS, 64 KB). **Patching the base
tables in the file changes movement for every unit, the AI, and the path preview at once** — no
code cave needed for a pure cost edit; the startup generator propagates it.

`TAbstractUnit.CreateMovePointTable @0x5577FDC4` is the single authoritative **per-unit** builder:
it copies `MovePointTables[moveTypes*0x100]` into a stack buffer, then applies, in order:

- Wheeled `0xC0`: Road cells (column 5) of exactly 3 → 2, every owner (`build_wheeled.py`).
- Owner ≤ 0 (independents) skips everything below. The player flags are
  `[GetPlayers(owner)+0x54]+0x44`, set by the global enchantments' `Activate`.
- Enchanted Roads (`+0x44` bit 2): Road cells of exactly 3 → 2, so flyers' 4s are untouched.
- Flying `0x01`, Sailing `0x17`, Wind Walking `0xA5`: every cost above 2 −1 under Air Mastery
  (`+0x44` bit 4), every positive cost +2 under `+0x45` bit 4.
- Haste `0x98`: −1, floor 2 — skipped since `build_haste_moves.py` (`je`→`jmp` at `0x5577FF54`).
- Slow `0x84`: +2 to positive costs — skipped since `build_lethargy.py` (`0x5577FF9E`).

Every cost reader calls it: the real MP deduction (`TAbstractUnit.MovedTo` → `MovePointCost
@0x55780848`, `buf[1+terrain*0x10+road]`), the move-predictor cave (below), `TArmy`'s tables, the
strategic AI (`TAIGroupControl.UpdateGroupChanges`, `TAIMoveTargetSelector.ProcessStates`) and
AoWTCPCK by import (`TCAI.EvalBattle`, `TCombatUnitSelectionControl.CalculateMovePath`/`.Update`)
— **anything hooked here is consistent between executed movement, the on-screen prediction and
both AIs for free**. One exception: the AI costs a transport's leg (`TAIMoveControl.Initialize`,
`[group+0x130]`) on the raw combined table. Its entry is hooked by `build_race_terrain_move.py`
(below), which copies the Grass row over Snow/Desert after the whole body.

⚠ **Terrain, road/overlay and cost bytes in these tables are all `MOVSX`'d — signed chars, not
unsigned.** Road/overlay `−1` = no road; that is why every lookup adds `+1` (column 0 = the
no-road column) and `MaximizeMovePointTable`'s 13-column sweep covers `−1..11`. A cave that reads
these with `MOVZX` instead of `MOVSX` reads 256 bytes past a 256-byte buffer on the no-road column
and gets deterministic garbage that differs by call depth — see the Movement Predictor v2→v3 bug
below.

Consequences: Flying and Floating cannot be costed separately without splitting their shared table
(a 9th table + move-type-byte surgery). "Impassable to unit class X on terrain Y" mods are pure
data edits to the 8 base tables; combined tables live in BSS and can be poked live for
experimentation, but file-persistent changes belong in the 8 base tables.

⚠ **The installed tables are Ziggurat-rebalanced, not vanilla — 277 of 2048 cells differ from a
pristine reference copy of the DLL** (verified by byte-diff 2026-07-24). Broad strokes: Walking/
Forestry Ooze 8→12; Swimming water 4→3, gains land-Ooze swimming; Flying mountains 8→6, gains
Obstacle crossings; **Mountaineering gutted** from "walks normal land" to a pure mountains/hills
bonus table (6, incl. underground); Fire Immunity lava 4→3; **Tunneling massively expanded** from
EarthWall-only (10) to real overland movement (6–8) plus cheaper underground (EarthWall 10→8).
**Any script touching these tables must verify-before-write against the installed values, not
vanilla**, and any balance reasoning must state which baseline it uses.

### Hex geometry and where tile art lives

`px = hx*32 + 8`, `py = hy*32 + (hx&1)*16` (`HSEngine.HXtoHP`, HSEPack `0x5560E3B4`) — pitch 32,
odd columns pushed down 16. The hexagon's own drawn area (1056 px, rows widen 18→48 and back)
slightly overlaps the 32×32 lattice cell (1024 px) — that overlap is the engine's actual geometry,
not a bug; do not "correct" the pitch to 33 to make the areas match — it renders hairline gaps the
game never shows.

Static surface tiles (Grass, Desert, Snow, Steppe, wall, Border, uWasteland, Coast) are **embedded
in `Release/Release.hss`** as self-contained mini-ILBs (`\x04ILB\x00` header, ~3.4 KB each, one
8-bit hex bitmap per variant resource) — these tiles exist nowhere else. Animated or multi-image
sets are external `Images/*.ILB` by filename: `Waterhex.ILB`/`IceHex.ILB` (animation frames + shore
transitions, shared across every water/ice hex), `EARTHHEX.ILB`/`ROCKHEX.ILB` (underground solid
tiles), `HexTrans.ILB` (the shared transition-blend library, filename hard-coded in HSEPack),
`MOUNTAIN.ILB`. ⚠ `Images/BORDER.ILB` is a decoy — despite the name it holds *structure ownership
border* sprites, not the map-edge terrain; hexagon Border tiles are the embedded-in-.hss kind.

⚠ **`Release.hss` ends with a CRC-32 of everything before it.** `HSEngine.THSEngine.LoadHSS`
(HSEPack `5560F75C`) compares a stored trailing `u32` against `Engine.GetCRC32(file, size-4)`
(EngineP `5550E608`, table built at runtime — invisible to a static-table scan) and raises an
**unhandled** `Exception('Invalid HSSET')` on mismatch, so a patched-but-not-repaired `.hss` makes
**both AoWzEd.exe and AoWz.exe vanish at startup with no dialog**. Repair with
`re_tools/hss_crc.py <file> --fix` (the Chasm/Sky art script does this automatically). Not the same
container as `TEngine.ReadFromFileCRC` (EngineP `5551C084`, first-dword CRC over `file[4:]`, used by
other file types) — `.hsm`/`.csm` maps use neither (they start with the `"CFS\0"` magic).

⚠ **RLE row records inside a hex tile are 4-byte aligned**: the next record starts at
`align4(record_start + reclen)` (`ImageLib.TRLESprite16.RemapToPixelFormat`, ILPACK `55210AC7`).
Most tiles have a reclen already divisible by 4 so the padding never shows, but an odd-width tile
(e.g. 47px: `reclen=4+47*2=98`) does pad, and a decoder that misses this desyncs mid-tile and looks
exactly like corruption — **when a shipped asset looks corrupt, suspect the reader first.** Drive
the codec with `clipw`/`cliph`, not `w`/`h`. Tooling: `re_tools/ilb.py` (ILB parser),
`re_tools/ilb_rle16.py` (codec; `reskin()` rewrites only literal pixel words, payload length
can't change), `re_tools/hss_crc.py`. Facts: 48×32, RGB565, image type 17, transparent `0x594A`.

### Transition image-id space

`Images/HexTrans.ILB`, indexed by **image id = terrain*16 + k** (a 16-image block per terrain
type `T`):

| block | meaning |
|---|---|
| `T*16 + 0..2` | edge `d`, terrain `T` is the **neighbour** (drawn in place) |
| `T*16 + 3..5` | edge `d`, terrain `T` is **this hex** (drawn displaced onto the neighbour, flag bit `d+3`) |
| `T*16 + 6..14` | generic land-land edge: `+6+d+3·RandInt(3)` — 3 random variants per direction |

Cliff faces are special-cased ahead of the generic scheme: **`0xA0–0xA5` = the CaveWater edge = the
cliff** (`tu_xx-wa.BMP`; underground water sits below the floor, so its edge is a drop-off),
`0x90–0x95` = the lava edge (`tu_xx-la.BMP`, same idea). **`0xB6–0xBE` is only the underground-
wasteland *soft* blend (`tu_wl.BMP`), not a cliff** — conflating the two cost real time once, see
Chasm & Sky transitions v1 below. To give any terrain cliff edges, make the rule table treat it as
CaveWater (0xA).

## How terrain changes propagate

Every terrain edit — spell, storm, Raise/Level Terrain, this file's own features — goes through one
of two producer idioms into one shared consumer chain. Get the idiom right, or transitions, shores,
roads and bridges go stale.

### The two producer idioms

**A. `TAoWHSMap.ChangeTerrain` — map VMT `+0xD0`, `@0x55778D84`.** Single-hex direct set: `ret 0x10`
(`EAX=map, EDX=requester-or-0, ECX=x`; stack: `terrain, 0, level, y`). First reseeds
`System.RandSeed` from the synced game RNG (`AoWHSMap.Random(map, 0xFFFFFF)` at `0x55778D9A`), so
any cosmetic `RandInt()` the redraw does (resource-variant picks) stays deterministic across
multiplayer clients; then forwards into `HSEngine.THSMap.ChangeTerrain` (HSEPack `0x5560C688`), the
same three passes as B over a spiral whose radius is the stack's `0` (one hex): write, the
`CanChangeTerrain` veto poll (`0x5560C76C`; the requester in EDX is excluded) with roll-back, then
commit and `TMapField.TerrainChanged`. So `TArmyHS.CanChangeTerrain` vetoes a single-hex change its
army cannot stand on, exactly as in B (verified 2026-10-25; an earlier note here said there was no
veto pass). Used by: the `MovedTo` EarthWall→Dirt collapse, Level Terrain's EarthWall→Dirt, Raise Terrain
underground's Dirt→Earth flip and its Grip-of-Winter-owned melt-back.

**B. `TAoWHSMap.ChangeTerrainEx` — map VMT `+0xD4`, `@0x55778DCC`.** Area+callback transactional
version: `ret 0x1C` (`EAX=map, EDX=requester-or-0, ECX=x`; stack: `changedCb, changedData, changeCb,
changeData, radius, level, y`). Also reseeds `RandSeed` first. Three passes over a hex spiral of the
given radius, under `LockTerrainChangedEvent`:
1. **Mutate** — save each hex's old `{terrain, overlay}`, run the caller's `changeCb(data, field,
   terrainBytePtr)` on a local copy, write the result raw into `field+0x14/+0x15`.
2. **Validate/rollback** — every HS on each field votes via virtual `+0x98 CanChangeTerrain`
   (overridden by `TStructure @0x5575EC1C` and `TArmyHS @0x55790DAC` — both veto; the
   terrain-adaptive MO family `TILTerrainMO`/`TFixedILTerrainMO` also votes — see Mountains below);
   any veto rolls that hex's bytes back. **`TMountainMO.CanChangeTerrain @0x557A2DDC` is
   `mov al,1; ret` — mountains explicitly allow terrain changes under them** (they re-skin or
   self-delete afterwards instead of vetoing). Validation runs with the whole disk already mutated,
   so a veto sees the new neighbourhood.
3. **Commit/notify** — surviving hexes get their new bytes re-written, `TMapField.TerrainChanged`
   fires (re-cache + 6-neighbour notify), and the caller's `changedCb(data, field, oldTerrain)`
   runs (post-work — e.g. Freeze Water spawning `TFrozenWaterHS` from the pre-change value).

`changeCb`/`changedCb` mutate the terrain byte **in place through a pointer** (`ECX`), exactly like
each storm's own `ChangeStormTerrain`. Used by: the storms (Ice/Death/Divine/Blast Storm, radius
growing 1→4 across four frames — see `TBlastStorm.UpdateStorm @0x557CCAC0`, which Ice/Death/Divine
Storm all inherit), the three Path abilities (radius hard-coded 1 at each call site, now 2 on the
outer-ring build below), and Freeze Water/Grip of Winter (radius 1).

**C. Raw write + `TMapField.TerrainChanged @0x55607CB4`.** No transaction, no veto pass — the caller
owns the consequences. What Flood/Restore (`TFloodControl.Flood/.Restore
@0x557F13D0`/`0x557F15CC`) and each storm's own per-hex loop do. Flood skips structures and
un-registers road HSes itself, but has **no army check** — unlike Freeze Water and the storms it
happily floods under a land army.

⚠ **Writing `field+0x14` without going through `TerrainChanged` is the stale-cache bug idiom.**
`TAoWHexagon.UpdateTransition` (the rule table below) reads the **neighbour field's cached** `+0x14`
byte, not the neighbour hexagon's live state — so a raw write that skips `TerrainChanged` leaves
stale edges until the next unrelated change kicks that neighbour.

### The consumer chain (why an edit redraws correctly)

`TMapField.TerrainChanged @0x55607CB4`: re-entrancy guard bit in `field+0x0F`; calls virtual `+0x9C`
on every HS on the field; re-derives the cached `field+0x14`/`+0x15` from the HSes' own
`GetTerrain`(+0x4C)/+0x58 (0xFF = ask the next HS); calls virtual `+0xA0` on every HS; then
`UpdateNeighbourTerrain @0x55607F9C` walks the 6 neighbours and calls
`TMapField.NeighbourTerrainChanged @0x55607F34` → virtual `+0xA4` on each HS there.

**Hex edge ownership — each hex owns only 3 of its 6 edges.** `THexagon.UpdateTransitions`
(HSEPack `55611DEC`) loops `UpdateTransition(d)` for `d=0,1,2` only; edge `d` looks at the neighbour
in HN direction `{6,1,2}[d]` (table `558E8DD8`) — the other three edges belong to the neighbouring
hexes, so no shared edge is computed twice. When a hex's terrain changes,
`THexagon.NeighbourTerrainChanged` (HSEPack `55611DAC`) reacts only for HN slot 0 and only for
incoming directions 1/2/6, remapping `1→edge0, 2→edge1, 6→edge2` and re-running that one edge.

**The rule table — `TAoWHexagon.UpdateTransition`, AoWEPACK `5579A9E0`.** Per edge `d`: clear the
slot, find the neighbour field, read `N`=neighbour terrain (`field+0x14` cache) and `O`=own terrain
(virtual `+0x4C`). No transition when: off-map, `N==O`, either negative, `N∈{7 EarthWall,
8 RockWall, F Border}`, `O==F`; also (generic tail) when `N∈{0 Water, 6 Ice}` — those edges are
handled by the water hex itself. Special-case order (first match wins): Lava↔CaveWater/CaveIce
(`0xB6+d`, shared soft block) or Lava↔Rock/Earth (none) else Lava edge (`0x90+d`/`0x93+d`);
CaveIce↔CaveWater pairing (`0xD0+d`/`0xD3+d`) else CaveIce generic (`0xD6+d`/`0xD9+d`);
CaveWater edge (`0xA0+d`/`0xA3+d` — **the cliff**); `N∈{Water,Ice}` → none; `O==Ice` vs Water
(`0x60+d`) or generic; `O==Water` (`0x03+d`); default → `O*16+6+d+3·RandInt(3)`. If the computed
index is out of range or `ImageLib.Get` returns null, **no transition is drawn at all** — adding a
new terrain means supplying its full 16-image block or its edges just don't blend.

Object layout (`TAoWHexagon`/`THexagon`): `+0x04`→owning `TMapField`; `+0x08`→hexagon resource
(`+0x20`=base-tile ILB, `+0x34`=transition ILB); `+0x10..+0x12`=per-edge transition image index
(byte, `0xFF`=none); `+0x13`=flags (bits 0–2 "edge has a transition", bits 3–5 "draw it displaced").
Drawing (`THexagonResource.Show`, HSEPack `55611FA4`) draws the base tile then, per set flag bit,
the transition image at a fixed pixel offset from the hex's own position — the displaced offsets
are exactly the delta to that edge's neighbour, which is how a flagged "terrain T is me" image
straddles onto the neighbour's tile.

**Water/shore (`TAoWWaterHexagon.UpdateTransitions`, AoWEPACK `5579AD98`)** ignores the 3-edge
scheme and walks all 6 neighbours itself: `hex+0x14` = 6-bit open-water mask (bit set when the
neighbour has no land hex and no border hex), `hex+0x15` low bits = coast mask, `hex+0x19+dir` =
per-direction shore tint (0x28 Snow-neighbour, 0x50 Wasteland-neighbour, else 0).

### Roads and bridges

Roads keep a 1-byte **connection mask** (`road+0x10`, bit `d−1` = HN direction `d` connected)
rather than blending terrain. `TAoWRoad.UpdateTransitions` (AoWEPACK `5579B84C`, **message
`0x1131`**) extends the base engine rule (`TRoad.UpdateTransitions`, HSEPack `55616F8C`, connects
to anything `FindOwnedHS`-matching `TAbstractRoad`, which also covers engine bridges): a neighbour
also connects if its field answers map-field message `0x1131` ("do you connect roads?") non-zero —
how city/structure hexes join the road net with **no road HS needed**. Composite codes: dirs 2+6
both set → `0x80`, dirs 3+5 both set → `0x40` (straight-through pieces). Drawing
(`TRoadResource.Show`, HSEPack `5561713C`): image = `1+code`; an **empty mask draws image 7** — an
isolated road hex still renders as a straight piece.

**Engine bridges** (`Bridge.TBridge`, HSEPack, road-carrying, multi-sprite): a 2-bit-per-direction
word (`0`=nothing, `1`=deck, `2`=bank ramp); `TBridge.UpdateTransitions @55617B60` classifies each
direction then keeps only the single farthest bank direction per shore group as the ramp.

**AoW hexagon bridges** (`HxBridge.THexagonBridge`, AoWEPACK — one-hex span over water):
orientation byte `+0x11` (axis 0/1/2 = opposite-pair 1↔4/2↔5/3↔6, `0xFF`=no valid span);
`DirectionValid @55799C04` requires **both** opposite neighbours to be land — the bridge sits on
water, its ends must be land. `NeighbourTerrainChanged @5579A054` recomputes and, if the
orientation ends `0xFF`, the bridge **frees itself** — terraforming away a bank is a legitimate
object-deletion path for a bridge, not a leak; don't be surprised by a bridge vanishing after a
nearby terrain-mod change.

### Mountains and terrain-adaptive map objects

Mountains are neither hexagons nor terrain bytes — they are map objects (`TMapObject`/`TMultiHexMO`
family) that publish a value into a footprint of fields' `+0x14`/`+0x15` caches and interact with
the terrain system through field caches, the `CanChangeTerrain` veto pass (above), and per-terrain
re-skinning.

| class | VA | role |
|---|---|---|
| `TMountainMO` / `TMountainMOR` | `557A27B0` / `557A28A0` | the vanilla mountain object/resource |
| `TMountainMO.CanChangeTerrain` = **always allow** | `557A2DDC` | mountains re-skin or die, never veto |
| `TMountainMO.GetOverlay` (clamps to 0) | `557A2DC8` | publishes overlay 0 |
| `TILTerrainMO` (generic terrain-adaptive base) | HSEPack `55618334` | `+0x18`=current terrain, `+0x14`=image index |
| `TILTerrainMO.TerrainChanged` (re-skin or self-free) | HSEPack `55618888` | image exists for new terrain → adopt it; else **frees itself** |
| `TFixedILTerrainMO.CanChangeTerrain` (the veto variant) | HSEPack `55618CA8` | non-mountain terrain-adaptive MOs *can* refuse a change they can't display |
| `TRaisedMountain : TILTerrainMO` (Raise Terrain's MO) | AoWEPACK `557A2A8C` | owner-turn countdown `+0x1E`; `RestoreTerrain @557A302C` frees it, re-places the field's *current* terrain |

**"One resource renders per-underlying-terrain"** — resolved 2026-07-24: the resource holds an
image per terrain type and the MO switches `+0x14`/`+0x18` on `TerrainChanged`, no per-terrain
lookup needed. **Terrain changes under a mountain re-skin or die, never veto** — vanilla leaks its
mountain object on a no-image failure (Raise Terrain underground's own marker does not, see below).
**Mountains do not split** on a partial-footprint clear, unlike the decoration/vegetation
`TTerrainMO` family (which has a single-cell-variant split mechanism) — the inherited
`TMapObject.MapFieldMsgProc` response to a footprint-clear message is "free the whole mountain."

## Chasm & Sky — flying/floating-only terrains

Two appropriated terrain ids, passable only by Flying/Floating, with their own art and cliff-edge
borders: **Chasm = `0xB`** (ex-uWasteland, an underground-flavoured row) and **Sky = `0xE`**
(ex-Coast, a surface row whose water-variant config gets overwritten). Chosen 2026-07-24 over an
"overlay terrain" alternative (mountain-pattern MO decoration, kept below as a fallback) because it
gets real hexagon art, native transition-system participation, normal editor placement, and lets
spells/storms exclude it by terrain id. Graphics source: the user's `Zigmod/Chasm.bmp`/`Sky.bmp`
(256×256 RGBA PNGs, despite the `.bmp` name).

All five build steps are applied; only the editor palette and v2 cliff transitions have an in-game
confirmation on record (see the status table). ⚠ `AoWEPACK.dpl` carries **four separate layers**
from this feature (movement, transitions, spellguard, plus whatever else has landed since) and none
of these five scripts has an automated `--undo`. ⚠ **There is no snapshot restore available** — every
`.exe`/`.dpl` `.pre-*` snapshot has been deleted, in three passes (2026-08-08, 2026-09-03, and
`<root>/backups/` on 2026-09-10), and `Ziggurat/backups/` is empty until a script mints into it.
(Only 10 *data-file* snapshots survive — `.ILB`, `.pfs`, `.ail`; no binary has one.) Use the
surgical byte-level reverts below; they are the only revert path.

### 1. Movement rows + Coast water-filter — `build_chasm_sky_movement.py`

Rewrote rows `0xB`/`0xE` in all 8 base tables (`558E84FC..558E8BFC`). **v2 (2026-09-20) is what is
live:**

| table | row `0xB` / `0xE` |
|---|---|
| Fly/Float (`558E86FC`) | **`04` × 16** — flyers cross whatever the hex carries |
| Walking, Forestry, CaveCrawl, Mountaineer, FireImm | `FF` × 16 except **column 6 (overlay 5, Bridge) = 3** |
| Swim (`558E85FC`), Tunnel (`558E8BFC`) | `FF` × 16 — ships do not sail a void, tunnellers do not burrow one |

⚠⚠ **v1's Fly row was `04 FF FF …` — 4 MP with NO overlay and every overlay column blocked**, which
this file used to describe as "every overlay combination is 4". It was not, and the difference was
load-bearing: `TStructure.GetOverlay @0x5575EBF0` returns **7**, so a structure standing on Chasm or
Sky could not be reached by anything, and razing one (overlay 6 Rubble) left a permanent hole. The
column, not the terrain, was the blocker. Bridges and roads were blocked the same way. Also carries an unrelated one-byte filter fix (`75→EB` at `0x5579A962`, see item 2 below).
Backup `AoWEPACK.dpl.pre-chasmsky`. Applied 2026-07-24; not itself in-game validated (placement and
rendering were tested, movement blocking was not — see status table).

**Neutralising the Coast water special-case.** `TAoWHexagon.TerrainChanged @0x5579A94C` fires only
for new terrain ∈ `{0, 6, 0xE}` and swaps the land hexagon for a `TAoWWaterHexagon`; the `0xE`
branch (`0x5579A9A6`) pushed terrain **0** instead of `0xE` — vanilla Coast was wired to render as
plain Water. Fix: (a) the `75→EB` filter patch above makes `0xE` fall through the family-filter
instead of taking the water-replacement branch, and (b) Sky hexagon resources are registered for
`0xE` in the land terrain control so the ordinary `TAoWHexagon.ChangeTerrain` relink path
(`GetRndResource(0xE)` → link → transitions → invalidate) handles Sky like any land terrain.

⚠ **Trap: `TAoWHexagon.TerrainChanged` treats terrain `{0, 6, 0xE}` as water-family** — anything
that ever reuses `0xE` for something else must re-neutralise this filter, and anything that reuses
`0x0` or `0x6` inherits the same trap.

### 2. Editor palette — `build_deved_terrainpal.py`, AoWDevEd.exe only

**✅ Confirmed in-game: terrain places from the palette.**

Adds Sky/Chasm brush buttons and makes the whole palette **cross-level** (every cave terrain also
gets a Surface-tab button and vice versa — a pure UI gap; `TMORTerrainControl.GetRndResource` keys
resources by terrain id only, the engine never had a level restriction). Cross-level buttons need
no new code (DFM `OnClick` handlers resolve by name against the form's published method table).
Sky/Chasm get two new handlers assembled from the shared 43-byte `TMainForm.<Terrain>BtnClick` stub
template (verified byte-identical to `uWaterBtnClick` at build time) and are named into the DFM by
**relocating** `TMainForm`'s published method table to a new PE section (`.ctp`) and repointing the
VMT's `vmtMethodTable` slot (`VMT-0x28`). Glyphs: the user's art masked to an existing terrain
glyph's hexagon silhouette; Chasm darkened (`CHASM_DARKEN`) so the two read as distinguishable. Full
DFM/VMT mechanism (reusable for any future editor button): `08-editor.md`.

⚠ **Layers on top of `build_dlgdirs.py` and `build_editor_toolbar.py`** — must run **after** them;
it reads whatever DFM the `TMAINFORM` resource entry currently points at. No automated `--undo`, and
⚠ **no `.pre-terrainpal` snapshot survives** — the `.pre-*` stack is gone (see §"four separate
layers" above). Revert surgically: the `.ctp` section + the `TMAINFORM` resource repoint.

### 3. Tile art — `build_chasm_sky_art.py`, target `Release/Release.hss`

**Applied, v2 grade (2026-07-30), untested at the current grade** — a v1 rendering pass was seen
in-game ("tiles render") but has since been entirely superseded by v2 in the same `.hss` layer
(v2 reused the v1-era backup, so the file carries exactly one art layer). All **23 tiles** re-skinned
in place (15 `Hu_wl`=Chasm, 8 `H_co`=Sky), file size unchanged, CRC repaired, re-run is a
byte-identical no-op. Backup `Release/Release.hss.pre-chasmskyart` — ⚠ does not currently exist.

⚠ **This script is BROKEN and cannot be run at all** (measured 2026-09-10). It dies before touching
anything: `FileNotFoundError: Ziggurat\Zigmod\Sky.bmp` — its source artwork directory is missing, and
`Ziggurat/Zigmod/` holds no `Sky.bmp`. This is **not** the 2026-09-09 exe rename; it is a missing
non-exe asset, and the failure is loud and reaches no binary. The **art is already installed** in
`Release/Release.hss`, so nothing is lost unless the `.hss` needs rebuilding. Open: locate or
re-create the source `.bmp` set before this script can ever be re-run.

**v1 was rejected by the user** ("the stars are too high-frequency") — a structural fault, not a
tuning knob: max-pooling the 256×256 source by 2 still packed ~33 stars per hex and flattened the
artwork's 4-point diffraction sparkles into shapeless 2×2 blocks.

**Sky's v2 starfield pictures were replaced by AoWx's on 2026-11-19** (§9 below; the v2 tiles are embedded in `build_aowx_sky_art.py` for its `--undo`). Chasm (`0xB`) is **no longer a
starfield** (user: it should read as *a very deeply darkened sea*): the 16 shipped surface-water
tiles (`H_Wa2.BMP`, ids 140–155 of `Waterhex.ILB`) are copied 1:1 with no resampling, then
re-graded around a very low base that **expands** detail rather than the v1 `floor+slope·V` form,
which would have quantised the wave crests/troughs into the same RGB565 step at this darkness and
read as flat felt — a reusable lesson for any "make it very dark" re-skin in this game.

**Judging frequency needs a rendered hex field, not a tile strip** — the "too busy" complaint that
drove v2 was only visible once tiles were mosaiced at the engine's own `HXtoHP` placement (see hex
geometry above); `--preview` renders that mosaic in addition to a strip. Colour targets were
measured against the user's live map (deep water V≈0.37, land S 0.41–0.48, vanilla pixel-grain
contrast ~10–13; saturated colour is reserved for small magical accents, never field scale) —
the raw starfield failed on every one of those axes before the regrade.

### 4. Cliff transitions — `build_chasm_sky_transitions.py`, v2 applied 2026-07-27

**✅ Confirmed in-game: cliff edges render** (this reading refers to the current v2 remap — v1 was
tested and found wrong first, see below). Cave `0x55812000`, backup `AoWEPACK.dpl.pre-skytrans2`.

Inside `TAoWHexagon.UpdateTransition`, remap the working terrain values **O (EBP) and N (EDI) from
`0xB`/`0xE` to `0xA` (CaveWater)** — hook `0x5579AA92` (`movsx ebp,al` + `cmp ebp,edi`, 5 bytes) →
cave → back to `0x5579AA97` (a `jmp` leaves the flags the following `je` reads). The vanilla rule
table then does the rest for free on both sides: `O==CaveWater → 0xA3+d` (the void hex draws its own
displaced cliff lip), `N==CaveWater → 0xA0+d` (the land neighbour draws the cliff face in place).
Lava beside a Chasm still hits the shared `0xB6` lava↔cave-liquid block; CaveIce beside one hits
`0xD0+d`; Chasm next to Sky compares equal after the remap so no edge is drawn between them (both
are void — correct). The remap touches only edge *selection*; each hex's own base tile still comes
from its real terrain byte via `GetRndResource`.

**v1 was wrong** — it pointed Sky at the `0xB6` underground-wasteland *soft blend* instead of the
`0xA` CaveWater *cliff*, so edges rendered as a soft dark band instead of a drop-off (confirmed
wrong by the user's screenshot). v2's hook **reverted v1's hook at `0x5579AC74`** as part of landing
— v1 had jumped into the same cave address v2 reuses, so leaving it in place would have run v2's
code with v1's stale resume target.

### 5. Spell/ability guards — `build_chasm_sky_spellguard.py`, applied 2026-07-27

Seven effects made to leave terrain `0xB`/`0xE` alone. Caves at `0x55812100`+ (clear of the
transitions cave at `0x55812000`), backup `AoWEPACK.dpl.pre-spellguard`.

| # | effect | site | vanilla catch-all it was carved from |
|---|---|---|---|
| 1 | Death Storm | `TDeathStorm.ChangeStormTerrain @557CD304` | any land except 0/6 → Wasteland |
| 2 | Divine Storm | `TDivineStorm.ChangeStormTerrain @557CD6DC` | any land except 0/6 → Grass |
| 3 | Ice Storm | `TIceStorm.ChangeStormTerrain @557CCEF0` | catch-all `else` → Snow |
| 4 | Flood | `TFloodControl.Flood @557F1474` | floodable unless terrain∈{0,6,F} or overlay∈{0,2,7} |
| 5 | Raise Terrain | `TRaiseTerrainTE.ValidTargetMapF @557A35CB` | rejects only 0/6/A/D — a mountain could otherwise be raised on one |
| 6 | Path of Life (movement-triggered) | `PathOfLifeTerrainChange @557801A4` | any land except 0/6, surface only → Grass |
| 7 | Path of Decay (movement-triggered) | `PathOfDecayTerrainChange @557801C4` | any land except 0/6, surface only → Wasteland |

The two Path abilities are the likeliest to quietly eat a Chasm/Sky field during ordinary play (they
rewrite terrain as a carrying unit walks). Both are additionally gated to map level 0 in vanilla, but
the palette can place either terrain on any level, so both ids are excluded regardless. Death/Divine
Storm are tiny enough that their cave is the whole rewritten function (`jmp` in, `jmp` out); the
other five are 5-byte guards that re-do the displaced instructions, test for `0xB`/`0xE`, then either
take the "leave it alone" target or fall back into the original flow.

⚠⚠ **`build_icestorm_lava.py` — do not re-run `--apply`.** Ice Storm's `else`-site (`0x557CCEF0`)
was originally owned by `build_icestorm_lava.py` (lava→wasteland, below); this spellguard feature
**takes over that redirect and chains**: not Chasm/Sky → `jmp 0x5580DB20` (icestorm's own cave,
which still runs untouched); Chasm/Sky → the spellguard's own epilogue jump. Re-applying
`build_icestorm_lava.py` would rebuild the original redirect and **silently unlink the spellguard
chain** — the exact `build_magebane.py`-vs-`build_shield.py` failure mode already known from the
ability side of this project. `build_icestorm_lava.py`'s own docstring now carries this warning.

**Audited clean, deliberately not patched** (each tests specific ids and never matches `0xB`/`0xE`,
byte-diff-verified unchanged after applying): Fire Storm helper (6/D/2 only), Healing Showers
(2/4/5/9), Rejuvenate/Desiccate (1/3/4/5/C), Blast Storm (empty), Freeze Water (0→6, A→D, plus a
frozen-marker refresh), Level Terrain (EarthWall 7→Dirt only), Path of Frost (0→6/A→D, surface
1/2/4/5→3, plus the same refresh) and Path of Sand (1/3/4/5/C). **The single distinction that predicted every hit and
miss in this audit: dangerous spells use a catch-all `else`; safe ones enumerate their source
terrains explicitly.**

### 6. Structures — the PAD is the gate and the mound, ✅ CONFIRMED WORKING (2026-09-20)

`build_pad_skyalias.py` (AoWEPACK.dpl) + `build_pad_transparent.py` (`Release/Release.hss` + 6 ILBs).

⭐⭐ **A structure's own per-terrain art does not decide where it can stand — its PAD does.**
`AoWE.TStructureResource.Create @0x5576046C` sets `res[0x44] = 1` unconditionally, so *every*
structure routes through the pad system: `TStructure.CanPlace @0x5575ECC8` → `TPadControl.CanPlacePad
@0x5574B958`, `TStructure.PlaceHX @0x5575ED10` → `TPadControl.PlacePad @0x5574B9B0`. A `TPad` is a
real map object placed underneath, with its own terrain-indexed art — **the raised lump of ground
under a tower is the pad, not part of the structure's sprite.** The Teleporter's own layer 1 is just
the stone circle; rendering `STR_TELE.ILB` 0/1/2 proved it.

Four pad resources live in `Release.hss` (class `0x20107` = `TPadResource`, ids 17/18/19/20), one per
footprint size, registered at index = hexes covered (`TStructureResource.CalculatePadIndex
@0x55760524` counts the resource's own `TTerrainList`). Vanilla fills slots **{1,2,3,4,5,11,12}**
with `Pad_Gr / Pad_De / Pad_sn / Pad_st / Pad_Wl / Padu_wl / padu_ca`, drawn lifted ~30 px — that
lift is the mound. ⚠ Terrain `0xB` was appropriated as **Chasm**, so `Padu_wl` (a wasteland mound)
was still being drawn under every structure standing over a void.

⭐ **Terrain validity is "does an image sequence exist at index == terrain id".**
`ILTer.TILTerrainMO.ValidTerrainType` (HSEPack `0x5561873C`) asks `GetImageSequence(VMT[0x12C]
GetTerrainTypeImage(t))`, and the base mapping (HSEPack `0x5561883C`) is literally `mov eax,edx /
ret`. When it fails, `GetValidTerrainType @0x55618780` tries `ForceTerrainType`, then **scans terrain
ids upward from 0 and takes the first that exists** — which is why a structure dropped on an invalid
hex silently converts the terrain. Vanilla stopped at 1 (Grass); once PAD1 gained a Water entry it
stopped at 0, so Sky hexes turned to Water.

**Sky (`0x0E`) cannot be authored in the editor at all**: a pad's slot list is 13 long (0..12) and
AoWzEd's index list is driven by that stored count, so there is no row 14. Hence the alias rather
than more data:

| what | where |
|---|---|
| cave `0x55819100`, 10 B | `cmp dl,0x0E / jne +2 / mov dl,0x0B / mov eax,edx / ret` — register-only, PIC |
| `Pad.TPad` VMT `0x557FE6C8` slot `+0x12C` | `0x5570353C` (HSEPack identity thunk) → `0x55819100` |

The slot already carried a `.reloc` entry and the new value is another in-module VA, so the
relocation stays correct (`build_relocfix.py --audit` clean). Because `ValidTerrainType` routes
*through* `GetTerrainTypeImage`, that one slot fixes validity and drawing together.

⚠ **`TStructure.GetTerrainTypeImage @0x5575E6A0` is deliberately NOT aliased.** The Teleporter has an
authored index-14 complex of its own; aliasing structure-side would discard it and hand Sky placement
to every structure carrying Chasm art. Structures without a slot 14 keep converting the hex — the
only difference is that they now land on Grass rather than Water.

`build_pad_transparent.py` then makes slots **0 Water, 9 Lava, 10 CaveWater, 11 Chasm** draw nothing,
across all four pads. It appends a fully transparent `RLESprite16` (named `ZIG_BLANK.BMP`) to
whichever ILB each slot already names — `PAD1..PAD4.ILB`, `TCOMBAT\BASE_HEX\H_ugWa.ILB`, `H_La.ILB` —
and repoints the slot's image index. ⭐ **The image index is a bare i32 inside the layer record, so
the `.hss` edit does not change length**: no directory offset moves, only the trailing CRC32 is
recomputed. `--undo` restored `Release.hss` byte-identical to its backup and every ILB to its vanilla
hash.

⚠ **A slot must keep an image; deleting it makes the terrain illegal again.** The slot existing is
the validity test, so "nothing drawn" has to be a transparent image, not an absent one.

⭐ **A fully transparent RLESprite16 is `cliph` rows of `08 00 00 00 <transparent u16> <clipw*2
u16>`.** No shipped tile uses that encoding, so the blitter was read rather than assumed: ILPACK
`0x55210B54` (from `TRLESprite16.ShowOpaque @0x55210310`) holds the transparent colour in **ESP** and
treats a `[transparent][skip-bytes]` pair as "advance the destination, write nothing" — including on
the `ecx < 8` tail path at `0x55210D0F`, which handles a marker as the only content of a row.

**The `.hss` image-sequence codec** (tag 10 of a `TMapObjectResource`): `u32 count`, then per slot a
marker byte — `1` empty, `0` present followed by layer records. A layer is `u32 namelen + name`,
`u8 layer`, `u8 flag`, `u8 mode`, then `mode 4`: `i32 image, i32 dx, i32 dy, i32 z, u32 nframes,
i32 frames[]`; **any other mode: `i32 image, i32 dx, i32 dy` and nothing else**, then `u8 more`
(1 = another layer, 0 = end of slot). ⚠ Missing the short mode-0 form desyncs the walk several slots
later and reports used slots as empty — it hid an authored Sky complex during this very
investigation. Cross-check: Teleport slot 12 layer 1 reads back the `Frame Table: 2` the editor's
Complex tab shows. Indices 20/21 are the destroy effect and smoke, 22–24 razed, 25–27 under
construction, 30–32 the `BORDER.ILB` ownership borders.

Confirmed in-game 2026-09-20: a teleporter on Sky keeps the hex as Sky, and Chasm/Water/Lava draw
stones with no ground underneath. Not separately observed, and cheap to glance at next time a map
calls for them: razed and under-construction teleporters on those four terrains, and an ordinary
structure dropped on Sky (expected to convert the hex to Grass rather than Water).

### 7. Roads and bridges on Dirt, Chasm and Sky — ✅ CONFIRMED WORKING (2026-09-21)

`build_chasm_sky_movement.py` v2 (the rows above) + `build_hss_addresource.py` (`Release/Release.hss`).

⭐⭐ **One road or bridge resource serves exactly ONE terrain.** `HSEngine.TAbstractRoad.CanPlace
@0x5560A820` compares `field[0x14]` against **entry 0 of the resource's own `TTerrainList`**
(`res[0x28]`, tag 7) and refuses on mismatch. `HxBridge.THexagonBridge.CanPlace @0x55799AE0` calls
that same function before its own axis test, so all three classes obey it:

| class | id | shipped terrains |
|---|---|---|
| `Road.TRoadResource` | `0x20165` | Grass, Desert, Snow, Steppe, Wasteland |
| `Bridge.TBridgeResource` (engine, road-carrying) | `0x20175` | Water, Lava, CaveWater, CaveIce, + Ice (Ziggurat) |
| `HxBridge.THexagonBridgeResource` (1-hex span) | `0x2087B` | Water, Ice, Lava, CaveWater, CaveIce |

So "roads on dirt" was never a movement problem — **Dirt already carried `Road=3` in vanilla** in
Walking, Forestry, CaveCrawl, Mountaineer and Tunnel. There was simply no road resource for terrain
`0xC`. Five records were cloned (donors chosen by the owner): Wasteland road → **Dirt road**;
CaveWater engine + hexagon bridges → **Chasm**; Water engine + hexagon bridges → **Sky**. Each new
record gets a fresh resource id (tag 1, the guid maps store), so no existing map is touched.
Since 2026-11-21 Construct's Build Roads lays the Dirt road too, on every level (`build_roads_underground.py`,
`10-ai-and-structures.md` §20): removing the Dirt record would make that order raise "Build Road Failure".

⚠ **Road and bridge art is embedded in the resource, not in `Images/`.** Tag 8 is a whole ILB
(`\x04ILB`, ~6.6 KB); the Desert road record is 6724 bytes and is almost entirely art. There is no
`ROAD*.ILB` on disk at all. That is why cloning a donor is the only cheap way to get art that fits —
and why each new record costs 6.7–11.4 KB.

⭐ **Bridges over Sky and Chasm follow the water rule** — a one-hex span with land at both ends of
one axis — since `build_bridge_skychasm.py` (2026-10-01, owner request). `AoWE.Land @0x5575AEA4`
returned *not land* only for {0 Water, 6 Ice, 9 Lava, 10 CaveWater, 13 CaveIce}, so a Sky or Chasm
hex beside a bridge counted as its bank and bridges chained without end. `Land` is rewritten in
place as a bitmask test (`0x6E41`: those five plus Chasm 11 and Sky 14). Its 14 callers are all in
`HxBridge` (`DirectionValid` ×2, `UpdateExclusiveMoves` ×12) and no other module imports it.
- Only the hexagon bridge is involved: the road brush (`TMORTerrainControl.Place`, HSEPack
  `0x5560EA94`) picks among resources registered by terrain, and `Bridge.TBridgeResource.MsgProc`
  (HSEPack `0x55618138`) swallows the registration message `0x10014`, so engine bridges are never
  offered.
- Bridges already chained on a map stay placed (`Activate` re-runs only `UpdateExclusiveMoves`),
  but no longer link into their Sky/Chasm neighbours, so walkers cannot cross them. Delete them by
  hand.

#### ⛔ The "1128-resource ceiling" was WRONG — it was a grid-slot collision (corrected 2026-09-21)

⚠⚠ **Do not trust any earlier note claiming `Release.hss` holds at most 1128 resources.** It does
not. The live file now carries **1131** children, loads in AoWzEd and runs in the game. What looked
like a count ceiling was an artefact of how the clones were built.

**The real fault.** `Engine.TEResource.ReadWrite @EngineP 0x5551B064` reads three fields:

| tag | field | meaning |
|---|---|---|
| 1 | `[res+0x0C]` | resource guid (what `zig_hsm.py` calls the guid) |
| 2 | `[res+0x10]` | **edit id** — which editor grid/tab the resource belongs to |
| 3 | `[res+0x14]` | **grid slot** — its position within that grid |

`EResGrid.TECustomResourceGrid.GenerateResourceEditList @0x5551FF14` walks the resource list,
filters on `[res+0x10] == [grid+0x240]`, and calls
`SetResource(grid, index = [res+0x14], resource)`. And `SetResource @0x5551FBB8` **destroys whatever
already occupies that slot**:

```
5551FBF7  call TList.Get          ; the current occupant
5551FBFC  mov dl,1
5551FBFE  mov ecx,[eax]
5551FC00  call dword ptr [ecx-4]  ; <-- its destructor
```

⭐⭐⭐ **So a cloned record that keeps its donor's tag 3 claims the donor's grid slot and FREES the
donor.** Every other reference to that object then dangles, and the first dereference is
`SetResource`'s own `call dword ptr [ecx+8]` on a heap-garbage VMT — the `EAccessViolation` with
fault address == read address.

The "any 2 pass, any 3 fail" pattern was counting **collisions**, not resources: every test clone was
taken from a donor and inherited its slot. Three freed objects was simply where one got dereferenced
before the run ended. The apparent count threshold, the file-size independence and the id
independence are all explained by that and needed no capacity limit at all.

⭐ **The fix is one i32 per clone**: allocate a fresh `[res+0x14]` within the donor's edit id.
`build_hss_addresource.py` now tracks the highest slot per edit id and hands each clone the next one.
Every road and bridge lives in **edit id 6**, whose slots ran 1..28 with a high-water mark of 36, so
the five new records took 37..41. Verified: no duplicate slot remains in edit id 6.

⚠ A donor with **no tag 3** cannot be cloned safely — its slot defaults to 0 and the clone would
collide there. The Desert road (`cid 121`) is such a record; the script aborts rather than clone one.

⚠⚠ **The debugging lesson is bigger than the bug.** Three independent, carefully-measured properties
(count threshold, not size, not content) all pointed at a capacity limit, and all three were
consistent with a completely different cause. Bisection localised *when* it broke and proved several
things it was not — but it could not say *what*, and the confident "1128 ceiling, editor-only"
conclusion drawn from it was wrong. Only the live stack trace settled it.

#### ⭐⭐ The faulting call, caught live (2026-09-21)

Caught with the standalone debugger server (see `12-re-toolchain.md`). Stack at the AV, on a
1129-child file:

```
0  0x0000180C                                             <- EIP, garbage
1  Enginep!EResGrid.TECustomResourceGrid.SetResource+0xa1
2  Enginep!EResGrid.TECustomResourceGrid.Activate+0x93
3  Enginep!EResGrid.TEResourceGridControl.MsgProc+0x57
4  Enginep!Engine.TENode.SendMsg+0x220
5  Enginep!Engine.TECustomNode.MsgProc+0x2c
6  HSEPack!HSSEdit.THSSEdit.Activate+0xa3
7  HSEPack!HSSEdit.THSSEdit.LoadHSSFile+0x6e
8  HSEPack!HSSEdit.THSSEdit.Load+0x93
```

Registers: `EAX 09780CE4  ECX 0977D8A8  ESI 00000003  EIP 0000180C`.

**The faulting instruction is `0x5551FC56  call dword ptr [ecx+8]`** in
`EResGrid.TECustomResourceGrid.SetResource @0x5551FBB8`, where `eax = [esp]` is the resource being
set and `ecx = [eax]` is its **VMT pointer**. `[0x0977D8A8+8]` held `0x180C`. So the grid is handed a
pointer that is not a valid object, and calls VMT slot `+8` on it.

Where the pointer comes from: `Activate+0x93` is the call to
`GenerateResourceEditList @0x5551FF14`, which walks the resource list at `[grid+0x264]` —
`VMT[0x54]` = count, `VMT[0x4C]` = get-by-index — filters on `[res+0x10] == [grid+0x240]` (the edit
id) and calls `SetResource` per hit.

⭐ **`ESI = 3` is the grid slot, and it is the whole story**: grid slot 3 belongs to the Wasteland
road (`cid 124`), which is exactly the donor the failing road clone was copied from. The clone stole
the slot and the grid destroyed the donor.

**Eliminated along the way, so nobody re-treads it:** `EngineP`'s `TPropertyTable` — `Add
@0x5550FEBC` grows through `SetCapacity @0x5550FB8C` (round up to a multiple of 32, `ReallocMem
capacity*8`) with no bound, and `LoadFromStream @0x5550FC3C`'s wide-entry loop counts in 16 bits,
topping out at 65535. `TENode.GetCount`/`GetChild` (`0x55519B40` / `0x55519ADC`) are
`[[self+8]+8]` and `[[[self+8]+4]+i*4]` over an ordinary Delphi `TList`, which has no such bound
either. Nothing in the container or the loader caps the resource count.


### 8. Edges v3 — dissolves and the long cliff — `build_skychasm_edges.py` (2026-10-03)

Owner's brief: surface Water/Ice beside a void showed the sandy coast; CaveWater beside one was a
hard line; the CaveWater cliff under land was right but should drop about four times as far and
fade. CaveIce beside a void already looked right (it hits the `0xD0/0xD3` ice↔cave-water blend)
and is untouched. Everything was verified in the live editor on the owner's Firmament map.

- **Water/Ice → a cross-fade.** `TAoWWaterHexagon.UpdateTransitions` picks a shore
  base per land direction (grass 0, snow 0x28, wasteland 0x50); hook `0x5579AE30` adds Sky 0xA0 /
  Chasm 0xC0, backed by two 32-image fade sets in `Waterhex.ILB` and `IceHex.ILB`. Each fade piece
  stands for the same run of edges as the sand piece it replaces — the edge-set model
  (`re_tools/hexfield.py` `PIECE_EDGES`) is checked against the `ShowDynamic` transcription for
  all 63 land masks. Each pixel is drawn solid in a MIX of the liquid and void textures by its
  distance from the edge; only where the mix is within `FADE_EPS` of what lies underneath is it
  dithered. ⚠ v1 drew pure liquid or pure void pixels thinned by dither alone — at this contrast
  the owner read every dot ("spray paint"). Colours sample one tile of each texture on the
  lattice period, so stars inside the band are covered. CaveWater↔void uses the same function.
  The six lone-edge pieces (13, 17, 15, 23, 14, 16 — one land edge, liquid on both sides) fade
  only 7 px into the void (`WATER_FADE_SINGLE`): a one-hex Sky hole in a lake gets one from each
  of its six neighbours, and at the full 14 px they met mid-hex and squeezed the sky into a dark
  star with marks at its corners. A global cut instead shrank the lakes the owner had approved.
  ⚠⚠ **The shore is drawn TWICE in vanilla.** `TAoWWaterHexagon.ShowDynamic` first calls the parent
  `TLowerIsometricHexagon.ShowDynamic` (HSEPack `5561A400`), which draws the identical selection
  from the fixed grass-sand ids, then draws its own per-direction set on top. Opaque snow sand hides
  the first pass; a dithered fade does not, and the lakes showed speckled sand. The `call` at
  `0x5579B19A` now goes through a cave that skips the parent pass on any hex with a void neighbour.
  Only the live editor showed this.
  Vanilla gap kept: land at SE and SW with water at S draws no SW piece (masks `{3,5}`, `{1,3,5}`).
- **CaveWater ↔ void → the same dissolve, static.** The v2 remap cave (`0x55812000`, owned by
  `build_chasm_sky_transitions.py`, rewritten in place) emits HexTrans `0xE0/0xE3+d` (Sky) and
  `0xB0/0xB3+d` (Chasm), displaced. It also stops a void hex drawing the `0xA3+d` cliff lip onto a
  Water/Ice neighbour.
- **The long cliff.** Hexes paint top to bottom (`GetShowPriority` = `py<<13 + px`), so a tall
  sprite from the land hex would be painted over by the void hexes below. Instead TAoWHexagon's VMT
  `Show` slot (`0x5579A278`, `.reloc`-covered) points at a cave that, after the normal draw, makes
  each void hex paint its own slice of every curtain reaching it. Slices are split by the exact set
  of hexes their columns cross, and drawn only when the land is cliff-land `{1,2,3,4,5,0xC}` and
  every crossed hex is void; land in between occludes the curtain. HexTrans ids `0x100..`.
  **The curtain's art (v3, after two rounds of owner review the same day)** hangs the game's own
  Earth-wall faces under the land: the pieces `TUpperIsometricHexagon.ShowDynamic` (HSEPack
  `55619F18`) draws for an Earth wall with S, SE and SW open — `EARTHHEX.ILB` r+3 at (−51,−16),
  r at (13,−16), `0xD` at (−19,0), r = 0..2 — lowered 16 px (walls are drawn raised) so the strand
  roots sit just behind the rim, split by column into the three edges. **The rim** is the
  CaveWater lip (`0xA3+d` below, `0xA0+d` above), a flat dirt ring lying on the terrain — the
  owner's intended look. With its blue-grey face removed the ring stopped ~3 px short of the hex
  edge and terrain showed outside it, so each edge's lip moves out by ONE shift (the 80th
  percentile of what its columns need to reach `RIM_DELTA` = 1 px past the outline) and the few
  short columns repeat their bottom pixel down to it; `RIM_WIDEN` = 3 extra columns close the
  corners. ⚠ Shifting each pixel column by its own amount shears pixel art into vertical
  streaks (the lip's lower edge is ragged) — the owner saw them as spikes on a snow coast. Settled after four rounds the same day: an 8 px band read as separating the
  terrain (it was the gap, not the band); removing it lost the transition; a rim fully outside,
  or overlapping by 3 px, left the hexagon readable. The ring hides the hexagon outline because
  its speckled inner edge rounds the terrain off.
  It must be drawn by a hex painted after the land, as vanilla's lip was: lower
  rims `0xE9..0xEB` by the void hex below, upper rims `0xE6..0xE8` by the land hex, both emitted
  by CAVE R displaced; the curtain slices repeat the lower rim outside the land hex. ⚠ Along a
  slanted edge the void hex below, painted later, covers the land tile's outermost pixel (tiles
  overlap by 1 px) — never drop curtain pixels merely for lying inside the land tile, or a 1-px
  sky line opens. Recoloured: cracks
  deepened, darker with depth, faded into the Sky or Chasm tile's mean colour (set chosen by the
  drawing hex), tips and side roots dissolved by dither so a faded root never paints over a
  neighbour's strands. Variant = (2X + Y) mod 3 of the land hex.
  Upper-hex mask (`TUpperIsometricHexagon.UpdateTransitions @55619CF0`): bit d−1 set when the
  neighbour in direction d is NOT a wall (not a `TUpperIsometricHexagon`, not a border).
  Failed approaches, both judged by the owner: v1 procedural face with a lighter ledge every
  7.5 px — countable bands; v2 texture synthesis from the lip's own pixels — no faults, but below
  the base game's art quality. Reuse the game's own art before generating any.
- **`_` twins.** The editor reads both `NAME.ILB` and `_NAME.ILB` at startup (access-time test);
  only the full files were seen drawing. The same ids go into the twins at half size so no lookup
  can index past a table's end — the shore code dereferences `ImageLib.Get` with no nil check.

Reusable: `re_tools/hexfield.py` renders a hex field in the engine's draw order and rule table, and
`--preview OUT.png` uses it to show current vs new before applying. Tunables (fade radii, curtain
length) sit at the top of the script; re-running re-tunes in place.
Dry run under later scripts (2026-11-29): hook W holds `build_sky_waterfalls.py`'s `jmp SHORE2` (→ `build_aowx_sky_edges.py`'s SHORE → CAVE W) and the VMT slot its SHOWCW (→ CAVE S); the verifier follows those links and strips the later images (including `build_stygia_tint.py`'s) in memory, so it reports every site and ILB "same", and `--apply`/`--undo` refuse until those scripts are undone.

### 9. AoWx's animated Sky, Clear Sky and Chasm (2026-11-19)

Owner: "pull in AoWx's graphics for sky and chasm terrains" — Sky takes AoWx 1.37.433's night look,
Clear Sky comes in as a second Sky, Chasm takes AoWx's look toned to "just a dark black pit" with its
lightning less frequent, and the Firmament follows AoWx's method. Rendered live in AoWzEd and in
AoWz.exe on a hidden display (test copy, then the live files compared byte for byte).

| script | target | what |
|---|---|---|
| `build_aowx_sky_art.py` | `Release.hss` | the 8 Sky hexagons get AoWx's pictures (tile library swapped whole, same length); AoWx's 4 Clear Sky hexagons appended verbatim (terrain 0x0E, guids `0x5A1B0001..4`, edit id 11, grid slots 74–77) |
| `build_aowx_sky_render.py` | `AoWEPACK.dpl` | AoWx's renderer, relocated into `build_sky_parallax.py`'s slot (replaces it) |
| `build_clear_sky_brush.py` | `HSEPack.dpl` + `AoWEPACK.dpl` | Sky and Clear Sky kept apart by the variant pick, the editor flag and the same-terrain repaint |
| `build_deved_clearsky_btn.py` | `AoWDevEd.exe` → `AoWzEd.exe` | a Clear Sky palette button (Surface and Underground tabs, after Chasm) |
| `zig_hsm.py` (Zig Modding Tools) | map generator | `Registry` keeps Clear Sky out of Sky's variants; `variants(CLEAR_SKY)` (0x8E) lists them |

AoWx's own data and code come from `Modding Resources/Inioch/aowx_sky/` (`re_tools/aowx_sky_extract.py`,
sha256 manifest), not published.

**How AoWx draws them.** The tiles are keys. AoWx hooks `TAoWHSMap.DrawDynamicScene`'s entry (as
the parallax did) and, for every visible terrain-0x0E / 0x0B hex, repaints each pixel that still equals
one of its 27 key pictures at that position (8 Sky, 4 Clear Sky, 15 Chasm; the match decides the type,
not the guid):
- base = the key pixel; Sky's bright pixels twinkle (a table at a hashed per-pixel phase; Ziggurat
  slowed it, "Star twinkle" below);
- the level below blended in at 48/256 (Sky), 160/256 (Clear Sky), 0 (Chasm);
- clouds: two octaves of a 256×256 tileable noise, each drifting its own way (time from
  `winmm!timeGetTime` through HSEPack's import slot `0x55630988`), alpha from a per-type curve, cached
  per 4×2 px block;
- Chasm instead: pulled toward a nebula colour where the noise is low, darkened where it is high, and
  two crack layers from a second 256×256 texture gated by a flicker table (the lightning).
Pixels that are not keys are left: Ziggurat's curtains, fades and rims. AoWx's boundary handlers (Sky
beside Chasm or Clear Sky; water shores beside a void) unmix a fade pixel into its two key colours and
re-render both; they act on AoWx's transition pictures (step 10).

**The level below** is the parallax machinery AoWx took over: level L shows `twin_strict(L, down)`
rendered through the engine's own scene path in 15×15-hex chunks at 0.6 size (no armies, no map
border), folded into a tile that wraps in x and y and scrolls at 1/4 of the view. While the level below
holds Sky, the one below that is rendered first and shows through its Sky, up to 3 deep. No haze. The
cache is rebuilt on a level change, a map or format change, and after any 2 s without a frame. Facts
carried over from the parallax (2026-10-15): the sprite clipper drops a few rows of any sprite that
starts above the clip top, so off-screen chunks render with a 64 px border that is thrown away; a hand-
built 0x3C-byte surface record (`GFXE.TDIB16Surface.Lock`'s layout) over any buffer works with
`DrawStaticHS` and every `Show`; flat terrain is in the static list (`[map+0x1C]`), mountains, forests,
structures and the water's shore pass in the dynamic one (`[map+0x20]`); after the off-screen render the
seven view fields are restored and `UpdateStaticScene` / `UpdateDynamicScene` (map vmt `+0xD8` / `+0xDC`)
rebuild both lists.

**The port.** AoWx's renderer (`SKY2` cave, boundary handlers, a hexagon test) is AoWx's machine code,
relocated: capstone walks every instruction and rewrites each rel32 branch, `[ebp+VA]` displacement and
PIC anchor that points into a moved block; any other absolute in cave space must be on a keep list (the
map global, one IAT slot) or the build aborts (224 operands rewritten, each checked against the
disassembly). The glue (level choice, cache, driver, tick) and the rebuild (the parallax's, with AoWx's
three changes) are Ziggurat's. Ziggurat's changes to AoWx's data: Chasm nebula colour (11,8,17) →
(3,6,4), crack flash (24,30,31) → (16,32,18), crack glow (18,24,27) → (12,25,14) (RGB565 channels), flicker
baseline 30 → 10, flicker table 64 → 128 entries with one flash (AoWx: two), so a crack flashes half as
often; the owner approved this look. Tunables at the top of `build_aowx_sky_render.py`.

**Star twinkle** (owner, 2026-12-06: too many stars lit at once; "cycle four times as slowly, with
twice as long of the cycle spent in the dimmed/invisible state"). A Sky star pixel (565 `r + g/2 + b`
≥ 44) is scaled by a table at index `((x>>1)*7 + (y>>1)*13 + t/60 ms) & 63`. AoWx's 64 entries are 255
with one cosine dip to 65 (half-width 9 entries): a 3.84 s cycle, dimmed for 27 % of it (below half
brightness 11 %). Ziggurat's 256-entry table (tables `+0x800`, `0x55856800`) at the same 60 ms step:
15.36 s, dip half-width 72 entries, dimmed 54 % (below half 22 %), same depth. The phase multipliers
become 28 and 52, so each star keeps AoWx's phase and the pattern runs four times as slowly with
smooth 60 ms steps; `and eax,0x3F` becomes `movzx eax,al` (`0x558548AF..0x558548C9`, same lengths,
7 bytes differ). Clear Sky never twinkles (map or battle); a battle on Sky does (pass 1). `--apply`
rewrites the earlier builds in place and only up to `0x55886000`, the end of the renderer's code.

**Clear Sky** is not a terrain id. It is terrain 0x0E (Sky's movement, rules and transitions) with its
own 4 pictures. The engine's variant pick (`TMORTerrainControl.GetRndResource`, `Place`'s fallback) chooses
among all of a terrain's resources, so `build_clear_sky_brush.py` filters terrain 0x0E by a flag the
editor sets: the Clear Sky button sends pseudo-terrain 0x8E, `THSMEdit.SelectChangeTerrain` /
`SelectClearTerrain` turn it into 0x0E with the flag on, any other button clears it. Painting 0x0E over
0x0E normally does nothing; while the editor places terrain, a hex whose kind differs from the brush is
repainted — in HSEPack's `TAbstractHexagon.ChangeTerrain` and in AoWEPACK's `TAoWHexagon.ChangeTerrain`
override (vmt `+0x9C`), which is the one land hexagons run (found when only the HSEPack hook was in:
the Sky brush left Clear Sky alone). In the game nothing sets the flag. Checked in the test copy:
73 hexes painted with the Sky brush got only Sky pictures; a Clear Sky patch half repainted with Sky
came back 32 Sky / 42 Clear Sky as painted.

Couplings and order (also in each docstring):
- after the Sky pictures change, `build_stygia_tint.py --undo`, `build_skychasm_edges.py --apply`
  (its fades and curtain tips take the first Sky tile's colours), `build_stygia_tint.py --apply`;
- `build_sky_dense_retire.py` owned Sky variant 7: while the AoWx pictures are in, its dry run reports "retired (superseded)" (it finds the variants by guid 0x18–0x1F, since the Clear Sky hexagons are terrain 0x0E too, and checks that `build_aowx_sky_art.py --undo` would leave its tile) and its `--undo` refuses (2026-11-29);
- `build_deved_newmapgen.py`'s re-apply truncates `AoWDevEd.exe` at `.nmg`: undo the button first;
- the parallax returns with `build_aowx_sky_render.py --undo` then `build_sky_parallax.py --apply`.
Unproven: the per-frame cost on a full-screen Sky view in a long game; the game's view was checked on
the Surface only (the Firmament in the editor).

### 10. AoWx's soft edges between voids and on water shores (2026-11-19)

Owner: "Yes, port the edges". `build_aowx_sky_edges.py` (`AoWEPACK.dpl` + `HEXTRANS` / `Waterhex` /
`IceHex.ILB` and their `_` twins). Rendered in AoWzEd and AoWz.exe on a hidden display (test copy, then
live compared byte for byte); the second pass checked by switching its call off in the copy.

- **Void edges.** Sky, Clear Sky and Chasm used to compare equal in CAVE R's remap and meet in a hard
  zigzag. A cave in front of CAVE R (hook `0x5579AA92`) now emits a transition where two different
  void kinds meet: base by (this, neighbour) Sky>Clear `0x7F`, Sky>Chasm `0x70`, Clear>Sky `0x7C`,
  Clear>Chasm `0x76`, Chasm>Sky `0x73`, Chasm>Clear `0x79`, + edge 0..2; +`0x7C` (the second set,
  HEXTRANS 236–253) when one of four hexes around the neighbour is cliff-land, where step 8's rims and
  curtains hang. The pictures (HEXTRANS 112–129, 236–253) are AoWx's, blends of the two tiles' key
  colours, so the renderer unmixes and animates both sides. A hex's own kind comes from its resource
  guid, a neighbour's from the hexagon object on its field (Clear Sky = guid `0x5A1B….` or
  `0x00AA0E02`).
- **Water shores.** A Clear Sky side gets its own shore base `0xE0` (hook `0x5579AE30` in front of
  CAVE W). A Water hex with any void side draws AoWx's wedges instead of step 7's dissolves (hook
  `0x5579B1C1`): per void side d, Waterhex `0x140 + 0x30·d + 0x10·(k−1) + 4·left + right` (k, left,
  right = the kinds 1 Sky / 2 Chasm / 3 Clear Sky of side d and its two neighbouring sides), land sides
  their lone-edge piece. Then the renderer runs a second pass over Water hexes with a void side
  (`0x55778A6A` → call `build_los_terrain.py`'s `dds`, then the core with pass 2), which blends the
  hex's edge into the void per pixel. Without it a water hex inside Sky kept a hard hexagon outline.
- Since 2026-11-26 Water and Ice sides toward a void draw step 12's edges and waterfalls instead of the
  wedges, the second pass and the dissolves below.
- **Ice** keeps vanilla's piece draw and step 7's dissolves toward Sky and Chasm; toward Clear Sky it
  draws AoWx's ice shelf pieces (IceHex 224–255). A dissolve into the Clear Sky tile was tried first and
  showed a bright cyan band: Ice hexes are drawn after the renderer's first pass and the second skips
  them, so the tile's flat light blue stayed beside the see-through Clear Sky.
- Left out: AoWx's cross-level water/ice pairs ("ztwin": hook `0x5579AE6A`, HEXTRANS 130–168,
  Waterhex/IceHex 544–591). Moved: AoWx's wedges 256–543 sit at 320–607 (256–307 are
  `build_stygia_tint.py`'s twins). Zoomed out, the halved pictures draw static (the renderer keys on
  full-size pixels).

Couplings: undo `build_aowx_sky_edges.py` before undoing or re-running `build_chasm_sky_transitions.py`,
`build_skychasm_edges.py`, `build_los_terrain.py`, `build_stygia_tint.py` or `build_aowx_sky_render.py`
(their hook sites hold its jumps; its images follow theirs at the ILB tails), and re-apply it after.
Unproven: the second pass's per-frame cost on a map with many water hexes beside Sky; under Blessing
of Stygia the tinted water is not blended into the void (the pass keys on untinted water).

### 11. AoWx's battlefields for Sky, Clear Sky and Chasm (2026-11-21)

Owner: port AoWx 1.37.426's "new combat maps for sky/clear sky/chasm"; Clear Sky battles look like
Clear Sky; AoWx's bridge maps too; layout "Per-region". Launch-proved in a hidden test copy.

| script | target | what |
|---|---|---|
| `build_skychasm_combat_art.py` | `Images/`, `comb_res.pfs`, `TCMaps/` | AoWx's `SKYHEX00` / `CHSHEX00` / `SKYANM00` / `CHSANM00.ILB`; `comb_res.pfs` records `0x245` Sky / `0x246` Chasm (water-hexagon resources, class `0x220598`, guids `0x00AA0E01` / `0x00AA0B01`, terrain `0x0E` / `0x0B`); `TCMaps/BrSk?000.hsm`, `BrCh?000.hsm` |
| `build_skychasm_combat_tc.py` | `AoWTCPCK.dpl` | the renderer called from the combat map's draw (pass 1, or 3 on Clear Sky), the Clear Sky test at `RandomMap`, the bridge template name |
| `build_aowx_sky_render.py` | `AoWEPACK.dpl` | 7 bytes in place: AoWx's Clear Sky flag test reads the pass instead (`0x558546AB`) |

- **How a battle gets them.** `TRndTacHsm.RandomMap` paints each of the seven world hexes' terrain onto
  its region; the combat map then places the water-hexagon resource registered for that terrain
  (tag 7). Vanilla `comb_res.pfs` had none for `0x0B` / `0x0E`; with the two records, Sky and Chasm
  regions get them with no code change. Their base frames 140–155 are the world-map renderer's key
  pictures (Sky keys 0–7, Chasm keys 12–26), so the renderer, called once per frame from
  `TAoWCombatMap.DrawDynamicScene`'s prologue, animates them as on the world map (Ziggurat's toned
  Chasm). In combat it has no level below (`glue_below` returns nothing for a non-zero pass).
- **Clear Sky** is terrain `0x0E` too. At `RandomMap` the centre hex's hexagons are searched for a Clear
  Sky guid (`0x5A1Bxxxx` or `0x00AA0E02`); the answer goes to AoWTCPCK BSS `0x46CD00` and the draw
  call passes 3 instead of 1, which shows Sky key pixels as the Clear Sky pictures. AoWx keeps that
  flag in AoWEPACK BSS `0x558FAF30`, which is `build_shipyard_income.py`'s here.
- **Layout.** AoWx also turns every region Sky/Chasm when the centre is Sky/Chasm, and a Sky/Chasm
  neighbour of a land battle into the centre's land (hooks `0x42477A` / `0x424818`, as vanilla does for
  Water). Not ported: each region keeps its own terrain, and only flyers move on a Sky/Chasm region.
- **Bridges.** A bridge over Sky/Chasm used the water bridge map (`Br` + `Wa`); it now loads `BrSk` /
  `BrCh`, which are the `BrWa` maps with the water hexagon's guid swapped (AoWx's are exactly that).
- Seams between a Sky/Chasm region and land use AoWx's shore pictures in those libraries; they are not
  keys, so they stay as drawn. On Clear Sky the seam is Sky-coloured (purple-blue), and the battlefield's
  outer border shows dark specks from the same pictures; AoWx's own Clear Sky battles show the same.

Couplings: `build_skychasm_combat_tc.py` calls `build_aowx_sky_render.py`'s `SKY2_CORE` `0x5585402A`
(checked at run time by the core's prologue): undo it before re-laying out the renderer. The six bridge
maps ship through `mod_manifest.py`'s `SHIP_ALSO`. Unproven: the renderer's per-frame cost in a long
battle.

### 12. Waterfalls into Sky and Chasm (2026-11-26; v3 2026-11-27)

Owner: rivers and lakes across the sky looked unfinished where they met it (step 10's wedges and second
pass for Water, step 8's dissolves for Ice: a soft, dark, jagged outline). An earth rim like the islands'
was built offline and ruled out ("water and ice shouldn't get an earth rim, they need to either fade or
get a waterfall. I favour waterfall"), then: "make it fade for cave water into sky (as present), and
waterfall for surface water into sky. Both should waterfall into Chasm". `build_sky_waterfalls.py`
(`AoWEPACK.dpl` + `Waterhex` / `IceHex` / `HEXTRANS.ILB` and their `_` twins). Not seen in game: judged on
its `--preview` renders. v1 (foam brinks tracing the hex sides, opaque white falls) drew "water edge way
too blatantly hexagonal" and "waterfall too pixel-art"; a v2 prototype that filled the notches between
hex edges "doesn't look hexagonal enough. You need to imitate how the base game does terrain hex
transitions more". v3 was approved on previews ("Edges look right", "Falls are right") and applied
2026-11-28 over v1 (same hooks; slot and images rewritten).

- **Edges as vanilla's land-land transitions.** HEXTRANS `T*16+6+d+3r`, measured over the middle of each
  edge: the lower hex's terrain reaches 1–4 px past the edge, then a stipple of single pixels to about
  +6, wrapping round the vertices; three variants per side. On each side of a Water or Ice hex facing a
  void, the water now reaches 2.3 ± 1.5 px past the edge (distance to the edge segment, so convex corners
  round off), then a 4 px stipple fringe, with a light rim baked in just inside the ragged outline.
  Opaque texture (image `0x8C`), Waterhex/IceHex `0x260 + 3·(d−1) + v`, v = (r + d) mod 3 with r
  ShowDynamic's own per-hex variant (`(self >> 8) & 3`, 3 → 0).
- **Falls** under each lower side (SE, S, SW) facing a void: translucent Sprite16 layers (type 22, draw
  mode `0x102` at 10–50 %; ice 17–100 %), "slow, misty and understated": a glassy sheet at 26–40 % with
  soft broad streaks that breaks into mist and fades by about 50 px. Water's is animated, 16 frames, 1 px
  of fall per frame, one every 120 ms (`timeGetTime`); Ice's is still (icicles). One colour set for every
  void (colour-corrected over the Sky's mean). Drawn before the edges, which cover their top, so one fall
  set serves every variant. Each pixel column has one owner (SE columns 33–46, S 15–32, SW 1–14): the
  tile-overlap columns drawn twice showed as bright lines. A fall is cut into 32 slices by conditions on
  hexes: void (Sky, Chasm or a clump) for every hex a slice's pixels lie in or cross, and for SE's last
  five columns and SW's first, water / not water on the NE / NW neighbour: a water neighbour carries the
  curtain on with its own S fall, so the end stays hard; otherwise it fades out over 4 px.
- **Land sides keep vanilla's pieces.** On entry the void bits leave the land mask `[hex+0x14]` (saved in
  ShowDynamic's unused frame byte `[ebp-0x20]`), vanilla draws the pieces for the land-only mask, and the
  epilogue (`0x5579B546`) puts the bits back and draws falls, then edges. No wedge, dissolve or sand piece
  is drawn on a void side; step 10's wedge cave and second pass stay in the file, unreached.
- **Floating clumps.** Decor on a Sky hex publishes its land terrain into the field, so water beside one
  drew a sand or snow bank into the clump's hex (the beige and grey arcs under Groll's clumps). A land
  neighbour whose own hexagon is Sky or Chasm (`ClassID` `0x20152`, `TMapObject.GetTerrain`) now gets shore
  code `0xA1` (a void code) in `UpdateTransitions`; the fall slices count such hexes as void, and no edge
  is drawn into a clump above (that hex is drawn before the water, so the edge would cut across it).
- **Cave Water** is a static hexagon, drawn once into the background, so its fall into Chasm is frame 0 of
  the same fall: the Chasm hex below draws the water's edge on its lower side (HEXTRANS `0xDC+d`, one
  variant, in place of step 8's dissolve `0xB3+d`) and every Chasm hex draws its alpha slices of the
  falls reaching it, after CAVE S (TAoWHexagon's VMT `Show` slot points at `SHOWCW`, which calls CAVE S
  first); a pixel in two tiles goes to the later-drawn hex, and the fall leaves out the edge's pixels.
  Cave Water into Sky keeps step 8's dissolve, its upper edges toward Chasm keep theirs, and Cave Ice is
  unchanged.
- `re_tools/hexfield.py` reads, writes and decodes type-22 records since v3 (`alpha_record`).

Couplings: undo `build_sky_waterfalls.py` before undoing or re-running `build_aowx_sky_edges.py`,
`build_skychasm_edges.py`, `build_chasm_sky_transitions.py`, `build_los_terrain.py` or
`build_stygia_tint.py` (its hooks sit on their sites, its images follow theirs at the ILB tails); re-apply
it after. Unproven: the per-frame cost of the slice checks on a screen full of water beside Sky; the alpha
layers of Cave Water's fall in the static scene under AoWx's per-pixel Chasm renderer.

#### Raise Terrain: lava → 50% dirt, no mountain — `build_raiseterrain_lavadirt.py`

**✅ Confirmed working in-game (2026-07-08).** Lava is already a valid Raise Terrain target, but
mountain placement silently fails on it in vanilla, wasting the cast. Now each **lava** hex in the
area has a 50% chance to become **dirt (0xC)** with the normal green raise-glow but no mountain;
non-lava hexes keep normal mountain behaviour. Backup `AoWEPACK.dpl.pre-rtlavadirt`.

**Two patches, because of an animation-timing fix.** Vanilla places the mountain hidden immediately
and reveals it at glow **frame 9** (`NewFrameRaiseTerrainAnimation @557A31B0`); the first cut
changed terrain up front so dirt appeared before the glow peaked, so the flip was **deferred** into
that same frame-9 callback:
- **`cave_lavadirt`** (redirect at the per-hex loop `0x557A333E`, 5 B): if the hex is lava, roll —
  50% nothing, 50% set up the vanilla raise-glow block with no terrain change yet; non-lava replays
  the displaced instructions and takes the normal mountain path.
- **`cave_dirtdelay`** (redirect at `0x557A31E9`, augments the frame callback, currently
  `@0x5580DC20` — relocated once, see below): on frame 9, if the hex is still lava, flip it to dirt
  via the **lower-level** `HSEngine.THSMap.ChangeTerrainEx @0x557025D4` directly (not the
  `TAoWHSMap` VMT wrapper — see the RNG-guard note next), then replays the displaced instructions.
  Shared harmlessly with real mountains, whose hex is never lava.

⚠ **Failed approach, do not retry: calling the AoW-level `ChangeTerrain` wrapper (map VMT `+0xD0`)
from inside the frame-9 render callback.** That wrapper reseeds `RandSeed` via
`AoWHSMap.Random`, whose guard raises **"Invalid AoWHSMap.Random use"** when called from a
render/animation context rather than a synchronised one. A first attempt tried dodging this by
calling `HSEngine.THSMap.ChangeTerrainEx` at the wrong low-level address — **wrong**: that function
takes 7 stack params (`ret 0x1C`) versus the correct low-level call's 4, so the 4-arg call corrupted
the stack and produced **"Exception during AoWHSMap.NewFrame"** with no change at all. The fix that
shipped calls the correct lower-level function directly, which uses the raw (non-guarded)
`System.RandInt` and needs no flag juggling.

`cave_dirtdelay` was relocated from its original `0x5580DBD0` to `0x5580DC20` as part of that fix;
both the second lavadirt hook (`0x557A31E9`) and this cave are byte-identical and untouched by every
later feature that shares this cave neighbourhood.

⭐ **RNG note:** the 50% roll at `0x5580DB72` was also retargeted to the synced stub `0x55827000` by
`build_rng_lockstep.py` (2026-08-31) — live-verified 2026-09-03 (`call 0x55827000`, not the raw
thunk `0x55701080` this script's own docstring still describes; the docstring predates the retarget
and was never updated). Same undo-ordering coupling as Ice Storm above applies.

⚠⚠ **Coupling: `build_raiseterrain_ug_earth.py` has rewritten the head of this cave in place.**
Live-verified 2026-09-03 — `cave_lavadirt`'s first five bytes at `0x5580DB6C` now read
`cmp eax,9; jne 0x5580DB93; jmp 0x5583E180` (the underground-lava gate, `C_LAVAGATE`) where the
original was a plain `jne`+`mov eax,2`. **This script's own `--apply` can never succeed while Raise
Terrain UG Earth is installed** — its verify-before-write checks the range `0x5580DB60..0x5580DB93`
against its own recorded originals, which no longer match, and correctly aborts
("originals mismatch — not written") rather than overwriting the newer feature. See Raise Terrain
underground below for the full coupling and the required undo order. No automated `--undo`, and no
`.pre-rtlavadirt` snapshot survives — surgical revert only, and only *after*
Raise Terrain UG Earth has been undone first (same ordering rule).

## Fire Storm: hills burn, half the lava is temporary

`build_scripts/build_firestorm_lava.py`, applied 2026-11-05 (owner's design the same day).
Addresses, caves and `--undo` are in its docstring.

- Fire Storm's terrain step (`TFireStorm.UpdateStorm` frame `0x14`, `ChangeTerrainEx` radius 2) still
  runs the orphan helper `0x5580BE74`: Ice → Water, CaveIce → CaveWater, Desert → Lava at 75 % where
  no army stands.
- **Why hills blocked it:** a hill is a `TTerrainMO` (overlay 2). `TTerrainMO.CanChangeTerrain`
  (HSEPack `0x556167D4`) refuses a terrain it has no resource for, and no hill has lava art, so the
  validate pass rolled the hex back to desert.
- **Now:** a desert hex that rolled lava and was refused, with no army, no structure and no mountain
  (overlay 0, which `ClearTerrain`'s message `0x10` would free), has its decor burnt by
  `THSMap.ClearTerrain` (terrain −1), then becomes lava through map VMT `+0xD0` — Level Terrain's two
  steps. Hills, the Large Skeleton and any other refusing decor burn. Roads never refuse
  (`THexagonSprite.CanChangeTerrain`). The hill does not return when the lava reverts.
- **Temporary lava:** each hex the cast turned to lava rolls d2; on 0 it gets a `TFrozenWaterHS`
  marker, `+0x0D` the caster (`[storm+0x3C]`), `+0x0E`/`+0x0F` = Desert/Lava. The marker has no
  duration: at each of the caster's turn starts (`NewTurn`, hooked at `0x55764B98`) it rolls d4 and
  on 0 Grip of Winter's `C_MELT` restores Desert. Anything else that changes the hex frees the marker
  through `C_HSTC`, which makes that change permanent. Every other marker keeps vanilla's countdown.
- **The shimmer:** Grip of Winter's Show gate hides land markers, so `E_SHOW` is chained into the
  `TFrozenWaterHS` Show slot in front of Awaken Volcano's entry and draws vanilla's shimmer for 2/9
  markers only. 2/9 is unique to this feature.
- **RNG:** P1 SYNCED through `rng_sync` (d2 `0x558E013F`, d4 `0x558E01C3`).
- **Couplings (undo order):** undo this before `build_awaken_volcano.py` (whose `--undo` refuses while
  the Show chain is there) and before `build_gripofwinter.py` (its melt, free and save caves do the
  revert).
- Unproven: the redraw of a 2-hex hill's surviving half, and the shimmer drawn over lava. A defeated
  caster has no turn, so that player's temporary lava stays for good.
- Side fix: the orphan wrapper at `0x557CD4F0` ended in a plain `ret`, leaving one dword per hex on
  `ChangeTerrainEx`'s stack (harmless only because its frame resets `esp`). `E_CB` ends in `ret 4`.

## Raise Terrain underground: Dirt → temporary Earth

**🔨 APPLIED, UNTESTED (2026-09-03).** Written to the live `AoWEPACK.dpl`; every static and
round-trip check passes; nobody has played it. First applied 2026-09-02, then re-tuned in place
2026-09-03 with a sparkle fix (see §3 below). Script `build_raiseterrain_ug_earth.py`, backup
`AoWEPACK.dpl.pre-rtugearth` (taken 2026-09-02 from a file proved free of this feature).

```
underground (level != 0) + Dirt(0x0C)  ->  Earth(0x07) for 2-4 of the caster's turns,
                                            then back to Dirt, with the green raise glow
                                            AND the Freeze Water shimmer
```

Surface behaviour is completely untouched; no mountain placement changes anywhere. Revert:
`python build_scripts/build_raiseterrain_ug_earth.py --undo` — surgical, writes immediately, no
backup touched. **⚠ Revert order: undo this before `build_gripofwinter.py`** (§2 below).

### 1. Why underground casting was blocked, and the fix

`TGlobalTargetSpell`'s target-error routine (`@0x5579E73C`) tests a **surface-only flag byte** —
`TRaiseTerrain.Create` sets it at `0x557A3579` (`mov byte [esi+0x39],1`). **Fix: flip the immediate
at `0x557A357C` from `0x01` to `0x00`.** The script pins the three opcode bytes as context and
refuses to write if they don't match — a bare `01→00` at the wrong address would otherwise be
silent. Diagnosed originally by a third-party modder (Inioch) working from his own independently
patched copy, then re-verified here against both the live and pristine DLL. Neither
`ValidTargetMapF @557A35B8` nor `ValidTargetSelectionMapF @557A3610` has a level gate of its own —
see the open item on the overlay-non-zero requirement below.

### 2. The conversion cave, and where it hooks into the shared lava-dirt cave

`C_UGDIRT @0x5583E000` (267 B, part of a 512 B exclusive reservation `0x5583E000..0x5583E200`) is
reached by a `jmp` from inside `cave_lavadirt`'s non-lava branch (see the coupling note above) — for
hexes already past Raise Terrain's own per-hex validity check, stack layout unchanged from the
vanilla per-hex site. Gate: `field+0x14==Dirt(0xC)` and map level `!=0`; with the shipped
`EXCLUDE_ROAD_OVERLAY` knob (below) also `field+0x15 ∉ {4 Road, 5 Bridge}`. On a pass: find-or-create
a `TFrozenWaterHS` marker (same class Grip of Winter already extended), roll a duration via
**`AoWE.TAoWHSMap.Random @0x5577827C`** (`rng_audit.py` confirms `RaiseTerrain` is SYNC — 2..4 owner
turns, same formula shape as the vanilla mountain countdown), stamp `hs+0x0E=0x0C` (restore Dirt)
and `hs+0x0F=0x07` (set Earth), then flip via map VMT `+0xD0` = `TAoWHSMap.ChangeTerrain` (the
single-hex setter — **not** the 7-arg `ChangeTerrainEx`) with the vanilla raise-glow block still
running over it, no mountain placed. A failed marker create (`PlaceHX` fails — HS array full) frees
the orphan and leaves the hex untouched; **vanilla leaks its mountain object in the equivalent
case, this cave does not.**

⭐ **Marker/flip ordering is deliberate: stamp `+0x0E`/`+0x0F` before flipping the terrain.** The
flip's own `TerrainChanged` notification reaches Grip of Winter's `C_HSTC` cave, which keeps a
marker only if the hex's new terrain matches `+0x0F` — stamping afterwards would let `C_HSTC`
destroy the marker it needs to keep.

⚠ **QA-caught bug, fixed: the `ChangeTerrain` call's `EDX` (requester) argument is excluded from the
`CanChangeTerrain` veto poll.** Vanilla's `MeltIce` and Grip's own `C_MELT` both pass the marker
object there (not 0) — passing 0 only happened to work because `TArmyHS.CanChangeTerrain` nil-checks
it. Fixed to match vanilla, and done before the register holding it gets clobbered.

### 3. Grip of Winter dependency — hard, and mutual

`build_gripofwinter.py` already extended `TFrozenWaterHS` (instance size `[VMT−0x1C]=0x10`) with the
exact two padding bytes this feature needs, and its four caves are the *only* consumers:

| Grip cave | hook | does |
|---|---|---|
| `C_RW @0x5582A320` | `0x55764ACB` | persists `+0x0E` as property id `0x20`, `+0x0F` as `0x21` — save/load |
| `C_MELT @0x5582A3A0` | `0x55764AE0` | `+0x0E!=0` and terrain still `+0x0F` → `ChangeTerrain` back to `+0x0E`, else free — **the revert** |
| `C_HSTC @0x5582A460` | `0x55764B8B` | keep the marker only while the hex still holds `+0x0F` |
| `C_SHOW @0x5582A4E0` | `0x55764BD0` | `+0x0E!=0` → draw nothing — **the sparkle gate, see §4** |

This feature writes **none** of those — it only mints a marker saying "restore Dirt, I set Earth."
**⚠⚠ `build_gripofwinter.py` must stay applied — without its four hooks the raised earth is
permanent.** `build_raiseterrain_ug_earth.py --apply` refuses to run at all if any of the four hook
sites isn't a live `E9` redirect, or if `C_SHOW`'s body isn't one of the two images it recognises.
Property tables are id-indexed, so a save from before either feature simply lacks ids `0x20`/`0x21`
and loads both as 0 — a vanilla ice marker, harmlessly.

**The dependency runs both ways once both are installed**, because this feature also rewrites six
bytes inside Grip's `C_SHOW` cave (§4) and five bytes inside `cave_lavadirt` (above). Both of those
scripts now byte-compare against images that no longer exist, so **both abort cleanly before
writing anything**: `build_gripofwinter.py --apply`/`--undo` print `cave 0x5582A4E0 is foreign` /
`state: MIXED`; `build_raiseterrain_lavadirt.py --apply` prints an originals-mismatch abort.

```
*** UNDO build_raiseterrain_ug_earth.py BEFORE build_gripofwinter.py OR build_raiseterrain_lavadirt.py ***
```

Undoing this feature restores `C_SHOW` and `cave_lavadirt`'s original heads byte-exactly, handing
both other scripts their own `--apply`/`--undo` back. Nothing is corrupted by the wrong order —
every script aborts safely before writing — it just will not proceed until this one is undone first.

**Why rewrite someone else's cave at all:** `build_raiseterrain_lavadirt.py` owns the only usable
post-validity injection point in the per-hex loop (the instruction before it carries a `.reloc`
entry and must not move); that script has no `--undo` and no trustworthy backup, so it could not be
reverted first. Same in-place cave-rewrite pattern as `build_invis_penalty.py` over
`build_trueseeing.py`'s caves: built by copying the *installed* image and editing the copy, so the
unrelated lava-roll logic can never drift.

### 4. The sparkle — a correction to `05-spells-added.md`

First in-game-adjacent read of the design surfaced a misreading: `C_SHOW`'s gate (`+0x0E!=0` →
"draw nothing") was documented there as suppressing an "ice sprite." **It does not — there is no
separate ice sprite.** `TFrozenWaterHS.Show` makes exactly one call,
`ImageLib.TImageSequenceList.ShowLoopedEx` (a looped animation driven by a global tick and a
per-hex phase so neighbouring hexes don't pulse in sync) — that call **is** the shimmer, full stop;
the ice *look* comes from the terrain byte itself via the ordinary terrain renderer. So `C_SHOW`'s
gate is all-or-nothing on precisely the thing this feature's raised earth needed, and since this
feature's markers set `+0x0E=Dirt` (non-zero), they were being caught by it — raised earth converted
and reverted correctly but never shimmered.

**Fix — `C_SHOWGATE @0x5583E140`** (22 B, inside the same exclusive reservation): replace `C_SHOW`'s
first six bytes with a jump into a re-implemented predicate carrying one extra clause — `+0x0E==0`
(plain ice) **or** `+0x0F==7` (our raised-earth marker) → play the shimmer; anything else (Grip's own
cooled-land markers) → stay hidden. Both outcomes jump back into `build_gripofwinter.py`'s own
remaining bytes, which are otherwise completely untouched — proved by the fact that Grip's two other
marker states (vanilla ice `0/0`, cooled land `{2,4,1}/{4,1,3}`) both still resolve to exactly the
branch they took before this patch existed.

⚠ **`+0x0F==7` is a safe discriminator only while Earth stays off Grip's own cooling ladder**
(Desert→Steppe→Steppe→Grass→Grass→Snow, values `{1,3,4}`; its ice arm only ever writes `{0}`). If
Earth is ever added to that ladder, Grip's cooled land would start shimmering too — the fix at that
point is to also require `+0x0E==Dirt`. The shimmer has no tint parameter (fixed sequence index
`0x46`), so raised earth shimmers identically to Freeze Water ice.

### 5. Knobs (both shipped ON)

| knob | shipped | effect |
|---|---|---|
| `EXCLUDE_ROAD_OVERLAY` | `True` | Skips hexes with a road/bridge overlay. **This is data-loss avoidance, not a style choice** — converting terrain under a road/bridge deletes it permanently (the restore puts the terrain back but not the overlay), a real bug independently found by a third-party modder using the same underlying machinery. Do not turn this off. |
| `LAVA_SURFACE_ONLY` | `True` | The lava→50%-dirt arm stays surface-only underground lava was unreachable before this feature existed, so there was no defined vanilla answer for "what should underground lava do" — ruled 2026-09-02 that unlocking underground casting must not silently invent new lava behaviour. `False` would extend the 50% roll underground too. |

### 6. Design decision: converts up front, not at the lava arm's glow-frame-9

Unlike the lava-dirt arm (flips at frame 9 to match its glow reveal), this feature converts
**immediately**, in the synchronised terraforming call, letting the glow be purely cosmetic:
(1) touches nothing at the second lava-dirt hook, so the blast radius over that script is one jump
displacement, not two caves; (2) marker spawn, duration roll, owner and terrain change all happen
in one fixed synchronised order, so MP peers cannot diverge (the frame-9 route is already a known
MP residual for the lava arm — no reason for a second one); (3) no RNG-guard flag juggling, since
the variant roll from inside the synchronised TE draws SYNCED already; (4) robust to a
culled/skipped animation — an up-front flip has already committed, where a frame-9 flip would leave
a marker promising to restore terrain that was never set. Cost: the earth appears the instant the
spell resolves rather than at the glow's peak, and there is deliberately no knob for the other
timing (it would mean rewriting `cave_dirtdelay`, the whole thing this choice avoids).

### 7. Declined fix: countdown underflow

`TFrozenWaterHS.NewTurn @0x55764B98` decrements the countdown **before** checking it (unlike
`TRaisedMountain.NewTurn`, which checks first) — if something vetoes the terrain change, the marker
survives and the counter runs past zero. **Measured, not assumed:** the compare is signed, so
`0→0xFF` (−1) still calls `MeltIce` every subsequent turn — 129 turns of retrying, then one 127-turn
dormancy, then retrying resumes. Never permanently stuck. **Declined**: the fix means editing
vanilla `NewTurn`, shared with plain Freeze-Water ice and Grip's cooled land, for a case needing 129
consecutive vetoed turns first — and `ValidTargetMapF` already rejects any hex with a `TStructure`,
so this feature's own markers can never be created under one. If ever wanted, the fix (saturate
instead of wrap) belongs in `build_gripofwinter.py`, which owns the class.

### 8. Still needs the user's in-game test

1. Casting underground at all — cursor highlights underground hexes, cast goes through, no "must be
   cast on the surface" message. If it refuses, check the overlay-non-zero open item below first.
2. Underground Dirt → Earth, green raise glow, no mountain placed.
3. The Freeze Water shimmer plays on the raised earth (the whole point of the §4 re-tune).
4. Reverts to Dirt after 2–4 of the caster's turns.
5. Roads/bridges under the target hex are skipped, not destroyed.
6. Underground lava is unaffected (vanilla mountain path, no 50% dirt roll).
7. Surface behaviour is completely unchanged (lava still rolls 50% dirt at glow frame 9, Raise
   Terrain still raises mountains everywhere else).
8. Grip of Winter still looks right: plain ice still shimmers, cooled Desert/Steppe/Grass does not.
9. Save/load with a raised-earth hex standing — must reload and still revert on schedule; a
   pre-feature save must still load with its ice markers melting normally.
10. Re-casting on an already-raised hex keeps the marker's original restore terrain.
11. No "Invalid AoWHSMap.Random use" popup at any point.

## Elemental terrain heal

**✅ CONFIRMED WORKING (2026-08-30, v4)**, user in-game test · **🔨 v6 Firmament APPLIED,
UNTESTED (2026-09-06)**. Script `build_waterheal.py` (filename kept from v1 for continuity;
output/log label "elemheal"). Patches `AoWEPACK.dpl` only — no exe patch, no `.pfs` edit. Backup
`AoWEPACK.dpl.pre-waterheal` (taken only from a byte-proven vanilla state, never overwritten again
— it functions as a second vanilla reference for this one hook site). **Revert: `python
build_waterheal.py --undo`** — surgical, restores the 8 hook bytes at `0x557803BA` and zeroes the
full **v6** cave (`LEN6` = 360 B — **not** the v5 length of 354 B or the v4 length of 344 B),
touches no backup. No `.pre-*` snapshot is a revert path for it.

Once per hex **entered** during strategic movement, on the moving unit's **own** movement only
(HP amounts are the displayed, post-DAM/HP-doubling values):

| elemental | Unitres id | heals on | HP/hex | chime volume |
|---|---|---|---|---|
| Water | 227 (0xE3) | terrain Water(0) or cave water(0xA), any level — Ice(6) does **not** count | +2 | 50/100 |
| Air | 224 (0xE0) | any terrain, surface only (`level==0`) — **v6 (2026-09-06): the Firmament (level 3) too** | +1 | 25/100 |
| Earth | 225 (0xE1) | any underground level, **or** a Mountain-overlay hex on any level — **v5 (2026-09-06): excluded outright on the Firmament (level 3), including the Mountain-overlay case** | +1 | 25/100 |
| Fire | 226 (0xE2) | terrain Lava(9) | +4 | 50/100 |

**In-game check for v5/v6 (2026-09-06):** Earth elemental on the Firmament (level 3) — no heal, no chime.
Earth elemental on any underground level, and on a Mountain-overlay hex on any *other* level — still
+1 with the quarter-volume chime (only the Firmament case is now excluded). **Air** elemental on the
Firmament — +1 with the quarter-volume chime, exactly as on the surface; still +1 on the surface,
still nothing on Caverns or Depths.

**v6 (2026-09-06), the Air row.** The air arm at `0x5582407E` was `cmp byte [esi+0x12],0 / jne _out`
(surface index only); it becomes `cmp 0 / je _airok / cmp 3 / jne _out`, +6 B, cave 354 → **360 B**.
Rewritten in place over the installed v5, with the growth zone asserted zero — never revert-and-
reapply. So the two arms deliberately disagree about level 3: the Firmament is open sky, which is
air's element and is not earth's underground.

Shared rules: **own movement only** — an elemental riding in a transport doesn't heal, mirroring the
Path abilities' own gate; the check is army-level (a transported elemental counts as carried unless
it IS the transporter, even if it could self-propel). Heals only if `hp<max` (the setter clamps
anyway). The Healing ability's chime plays **iff a heal actually happened** and the hex is visible to
the local player — **the heal itself is never fog-gated** (multiplayer determinism: fog only gates
presentation). Nature Elemental (80) is excluded by ruling; tactical-combat movement is out of scope
(a separate exe-side system).

**Hook: `0x557803BA`**, inside `TAbstractUnit.MovedTo @0x55780328` (the per-hex-entered chokepoint —
EBX=unit, ESI=entered field). Replaces 8 bytes (`movsx eax,[esi+0x14]; cmp ax,7`, the vanilla
EarthWall/tunnel test) with a jump to `cave @0x55824000` (360 B at v6, verified all-zero
`0x55823E00..0x55825200` before install); the cave replays the displaced pair last so their flags
feed the following `jne`, then resumes at `0x557803C2`.

⚠ **Trap: predict the vanilla bytes to match from the file, never from disassembler mnemonic text.**
Two encodings of `cmp ax,7` exist (imm16 vs imm8 form); the planning pass guessed the wrong one,
caught only by byte-diffing the live file before patching. Do NOT hook the `MovedTo` epilogue at
`0x5578051B` — that belongs to `build_ai_itempickup.py` (the Magebane/Shield tail-chain lesson
applies to any epilogue hook in a function this many features share).

### Cave structure and dispatch

Fully PIC (no absolute memory operand; globals via `call $+5; pop` anchors, all calls rel32).
Sequence: fetch terrain/precondition, one shared 4-register-pop epilogue for every exit;
**transport gate** replicating the Path-ability transport wrapper's truth table *inline*, calling
vanilla `TArmy.Transporter` directly so the two features stay independently undoable either order
(verified both ways); **unit identity** via the same idiom Fire Heals Fire Units uses
(`unit+0x40`→resource→list→`UnitResourceIndex`; heroes cannot misfire, max hero-resource id 55);
**dispatch** on index `0xE0..0xE3` into four condition blocks reading terrain `[esi+0x14]`, level
`[esi+0x12]` (0=surface), overlay `[esi+0x15]` (0=mountain, 0xFF=none); each block packs
`EBP=(chime_volume<<16)|heal` into the one free callee-saved register, surviving every intervening
call; **HP gate** — `GetHitPoints`/`GetHits` are raw bytes that must be `movsx`'d before the 32-bit
compare (the DAM/HP dirty-upper-bits lesson); `hp>=max` skips both heal and sound; heal via vcall
`SetHitPoints` (clamps `[0,GetHits]`); **fog gate, sound only, deliberately after the heal** —
`TAoWHSMap.WatchingTerrain @0x55775ABC`, false skips only the chime; chime via `PlayEx` (below);
epilogue, tail-replay, resume.

### ⭐ Reusable machinery found here

**`PlayEx` — play any ability's sound effect at a per-call volume.** Thunk
`Sound.TSFXLibrary.PlayEx @0x55702CFC` (impl SoundP.dpl `0x5540605C`, `ret 0x14`): `EAX`=SFX library,
`EDX`=sound index within it, **`ECX`=volume on a 0–100 scale** (engine callers pass `0x64`/`−1` for
default; `0x32`=half, `0x19`=quarter — both ear-validated in-game). Five stack args, first-pushed =
loop flag (0=one-shot), then delay, `1, 0, 0`. To get an ability's library: `[GetAbility(id)+0x18]`.
**Do not use `Sound.SetSFXVolume` for a per-sound volume — it is process-global** and ducks
everything else playing.

**Mountain is an overlay, not a terrain** — restated here with the adversarial movement-table proof;
see the Reference section above for the full statement.

### Version history (all in-place rewrites — never revert-and-reapply)

v1 (2026-08-29): Water Elemental +2 on water, 50% chime. v2: + transport gate. v3 (2026-08-30):
per-elemental dispatch, Air/Earth/Fire added. v4: per-elemental chime volume via the EBP pack. The
script recognises vanilla/v1/v2/v3/v4 by regenerating each version's exact cave bytes and rewrites
in place from any older recognised state (the growth zone must verify zero); a corrupt/foreign state
refuses dry-run, apply and undo alike.

**Co-residents in `TAbstractUnit.MovedTo`, all verified untouched both ways:**
`build_path_transportgate.py` (retargets the `Transporter` call at `0x55780407` to a wrapper),
`build_ai_itempickup.py` (epilogue hook `0x5578051B`), `build_path_outerring.py`'s centre-stash hook
(`0x5578041E`, see Path abilities below). No undo ordering needed — this feature chains with none of
them.

**Failed/rejected approaches — do not retry:**
- Delivering the heal via `ExecuteDamageRole` (the fire-heal route below) — imports a to-hit roll
  and a Defence dependency; this heal is a plain `SetHitPoints` write and should stay one.
- `Sound.SetSFXVolume` for the half-volume chime — process-global, ducks everything.
- Fog-gating the heal itself — never; multiplayer determinism requires the heal to happen
  identically regardless of who can see the hex. Only the sound may consult visibility.

## Fire heals fire units (226 Fire Elemental / 228 Fire Sprite)

**✅ CONFIRMED WORKING** — v1 (heal + "+N" popup) validated in-game 2026-07-07 for both Firestorm and
map-hex fire/Fire Barrier; **v2 (no to-hit roll) validated 2026-08-29.** Script `build_firefeed.py`
patches **three** files: `AoWEPACK.dpl` (3 caves + 3 redirects),
`AoWz.exe` (1 five-byte patch each, byte-identical site). No automated `--undo`;
surgical revert restores the 3 `AoWEPACK.dpl` redirects, the 1-byte patch at `0x436BFF` in each exe,
and zeroes the 3 caves (`cave_fireheal@0x5580DA20` 89 B, `cave_plusnum@0x5580DA80` 68 B,
`cave_mapfire_gate@0x5580DAD0` 71 B). ⚠ **No `.pre-firefeed` snapshot exists any more** — every
binary `.pre-*` was deleted (2026-08-08, 2026-09-03, and `<root>/backups/` on 2026-09-10). The
surgical path above is the only revert.

Fire damage **heals** unit resource-index 226/228 instead of doing nothing (they carry vanilla fire
immunity). Sources: Firestorm, map-hex fire, Fire Barrier. Tactical-combat fire (fireball/breath/
aura, a different code path — `TCombatObject.ExecuteDamage @0x55726C58`) is out of scope. Design
decisions (2026-07-06/07): heal amount = the would-be fire damage; popup shows the heal as `+N`.

### The one chokepoint: `TAbstractUnit.ExecuteDamageRole @0x55781AC4`

The shared resistance calculator for all environmental/"role" damage (fire, poison, holy, storms).
`EAX`=unit, `EDX`=strength, `ECX`=role/dice-type, `[EBP+8]`=16-bit damage-type set, returns damage in
`EAX`, `RET 4`. Body: if immune to every bit in the damage-type set → **return 0 without
computing** (this is why 226/228 needed a dedicated cave rather than a display fix — they never
reach the roll at all); otherwise roll `ExecuteDamageRole_500B4C01(damage, strength−GetDefense)` at
`0x55725EAC` (stat is **Defence**, `vtable+0xC4` on `TAbstractUnit @0x55710740` — a 2026-08-03 doc
edit briefly mis-recorded this as Resistance `+0xCC`; it never was), then halve if fully protected.

**Map-hex fire needed a second fix.** `TArmy.TriggerFireDamage @0x55790110` pre-gates its per-unit
loop on immunity and never calls `ExecuteDamageRole` for a fire-immune unit at all — so originally
only Firestorm (whose own `ExecuteStormDamage` has no such pre-gate) could heal 226/228.
`cave_mapfire_gate` redirects the 5-byte immunity test at `0x5579020C`: non-immune units are
unaffected; fire-immune units now check the unit index too — 226/228 still reach the damage path,
every other fire-immune unit still shows "immune."

**Unit identity, position-independent:** `unit+0x40`→`TUnitResource`, `+4`→owning list, vcall the
list's `UnitResourceIndex` slot (`+0x84`) → index; compare `0xE2`/`0xE4`. Heroes store their resource
at the same `+0x40` offset but from a different owning list, so the lookup returns a small hero
index and safely falls through — a null-resource guard is added as extra insurance regardless.
`TUnit.SetHitPoints` clamps to `[0, GetMaxHP]`, so the heal cannot overflow the HP byte
(`TAdjustableUnit.SetHitPoints` does *not* clamp, but that class is never the in-play map unit).

### Mechanism: return the negated roll

Every fire caller does `dmg = ExecuteDamageRole(...); if HP<dmg then dmg=HP; SetHP(HP-dmg)` and logs
`dmg` into the event-log the Party-Damage popup renders. For 226/228, `cave_fireheal` returns
**`-roll`**: the `HP<dmg` clamp is skipped (negative never exceeds HP), `SetHP(HP-(-x))` heals, and a
storm's `if 0<dmg` secondary-effect guard is false (no burn). The logged byte is negative, so the
display patch renders it as `+N`. (Two earlier iterations were rejected before this shipped:
return-positive-but-uncapped showed `254`/`255`; heal-internally-and-return-0 showed a bare `0` and
risked the paint routine skipping `damage==0` entries entirely.)

**Popup display — two edits, both needed.** `ShowDamageIcon(x,y,font,type,VALUE)`
(AoWEPACK-exported, `@0x5575A8CC`) does `IntToStr(VALUE)` + font draw. (1) **EXE `@0x436BFF`**:
`and eax,0xFF`→`movsx eax,al`, so the popup's owner-draw call passes the *signed* byte (e.g. −2) at
this one call site — both exes, byte-identical patch. (2) **`cave_plusnum`** redirects
`ShowDamageIcon`'s `IntToStr` setup: `VALUE<0` → render `"+"+IntToStr(-VALUE)` via `@LStrCat3
@0x55701190` and an embedded `"+"` literal addressed by call/pop delta; `VALUE>=0` unchanged. Only a
fire-heal ever produces a negative value here.

### v2 — keep the damage roll, remove the to-hit roll (✅ confirmed 2026-08-29)

v1 replicated `ExecuteDamageRole`'s non-immune branch verbatim before negating, so the *heal*
inherited the engine's full to-hit mechanic: `AoWE.ExecuteDamageRole @0x55725EAC` rolls
`RandInt(20)`, misses flat on ≤1 (~10%), auto-maxes on ≥18 (~10%), else scales against a threshold
`10-(attack-defence)`. Map fire passes attack 12 / damage 6 (already-doubled, constants at
`0x5580DB01`/`0x5580DB06` inside `cave_mapfire_gate`). v1 measured out to Fire Elemental healing 0
twenty percent of the time (mean 2.95 of 6), Fire Sprite 10% (mean 3.30) — **and the margin ran off
the target's own Defence, so a Defence buff on the fire unit made its own healing *worse*.**

**v2's `_heal` block** (27 B replacing v1's 30 B, live at `0x5580DA4D`) keeps the magnitude roll but
sets `strength=8` unconditionally (`NOMISS_MARGIN`, the lowest value that empties the miss band)
instead of `attack-defence`, discarding the to-hit term, and forces a flat-fumble roll of 1 instead
of 0 so the unlucky case still heals. Result at damage 6, identical for both units and never zero:
mean 3.40 (1–6, weighted 4/3/3/4/3/3 of 20). ✅ Confirmed in-game 2026-08-29: every tick heals, no
misses. Revert = flip `HEAL_TAKES_TOHIT_ROLL` back to `True` and re-run — both bodies are registered
pre-states, so this re-tunes in place with no backup touched (round-trip verified).

⭐⚠ **The reusable lesson.** v1 read as the conservative, faithful choice — "replicate the engine's
own non-immune branch, then negate" — which is exactly why the defect survived unnoticed: nothing in
the cave said the word "roll," so nobody thought to check for one. **Reusing an engine damage path
for a non-damage purpose silently imports everything that path decides, not just what it returns** —
a to-hit check, a stat dependency, whatever else lives inside it. When a cave borrows an engine
routine, enumerate what that routine *decides*, not only what it *returns*, before trusting the
borrow. (Restated from `aow1-item-hp-mv-bonuses`-adjacent lessons for terrain/movement context —
this exact trap is why the elemental heal above was built as a plain `SetHitPoints` write instead of
reusing this same path.)

Cosmetic, not fixed: `TriggerFireDamage` still logs the (now negative) damage byte into the same
event-log a structure's other messages use, so a map-fire heal can occasionally show a stray garbage
number elsewhere in that log. Harmless.

## Tactical group move — plan front-first, cluster around the clicked hex

Applied 2026-09-24; v2 (clustering) 2026-10-15. Script `build_group_move_tc.py`, AoWTCPCK.dpl. Its
docstring is the full record: sites, the vanilla mechanism, and the design.

**Owner's complaint:** when several units are box-selected and sent to one hex, each is planned as
if its group-mates stand still. So three units sent down a one-hex corridor detour, because "the
guy in front is blocking me".

**Vanilla, and why it does that:**
- **Shape copy.** The preview sorts the selection by distance to the target and paths the nearest
  unit to it. Every other unit is sent to the offset it had from that unit at the start, so the
  group's shape is copied onto the target. A column survives a straight corridor but lands in the
  walls at a bend.
- **Markers.** Group-mates' starting hexes are marked "being vacated", but only the may-I-END-here
  test honours that mark. The walk-THROUGH test ignores it.
- **0-cost bug.** A vacated starting hex costs 0, which bends routes.
- **Frozen paths.** The click executes the preview's paths unchanged, in a different order.

**Ours** (owner rulings 2026-09-24):
- **Order and planning:** the front of the column goes first, and every unit is planned against the
  state the earlier movers leave behind.
- **The cluster (v2, 2026-10-15):** the first unit that can reach the target takes it. Each later
  unit tries the hexes within 3 of the target, nearest to the target first and, within a ring,
  nearest to itself; it skips hexes already taken, hexes of units yet to move, and hexes held by a
  unit outside the selection (so no move turns into an attack). Off-map hexes are never tried
  (`TMapLevel.GetField` has no bounds check). The fallback is vanilla's shape-copy slot, and failing
  that, the unit stays. v1 walked back along the previous mover's route and lined the group up
  behind the leader; the owner reported that as the bug it was. The target is the clicked hex;
  a first unit that cannot take it joins the cluster search too.
- **One stuck unit no longer cancels the order (v2, 2026-10-15):** vanilla executes a group click
  only when every selected unit has a path (`0x41E32C`, the nested confirm test of
  `ExecuteMoveSelection`), so one unit with no route turned every confirming click into another
  preview and nobody moved. The preview now stores its target (`G_T`, AoWTCPCK BSS `0x46CA00`) and
  the click at `0x41E43A` confirms when it lands on that hex and at least one unit has a path; the
  others stay. With no stored preview the vanilla test still applies. Execution already skips an
  empty path (`GetMoveLoc` and `TXYLList.Get` are bounds-checked).
- **Reach:** a unit that can't reach its hex this round is re-planned to the farthest hex it can,
  using an inline copy of `MovePointsToPos`.
- **A unit that cannot step stays, and blocks (v3, 2026-11-29):** owner's report: "Sometimes about
  3 units will get left out and end up not moving." A box selection keeps units with no movement
  left, or too little for the first hex of their route. v2 planned them like any other unit, so
  vanilla's `CalculateMovePath` marked each one's hex "being vacated" for every later unit, and the
  pass-through cave let later routes cross it. The engine never moves such a unit
  (`SetupMultiTCUnitMove` skips it, `TCombatMoveTE.Setup` refuses it). Every unit routed through its
  hex stopped behind it, before its first step when `stepchk` saw the hex ahead, and the units
  routed through those units' hexes stopped too. `c_reach`, now its own cave, answers whether the
  unit moves: not with movement ≤ 0, not when `MovePointsToPos` stops at the start, not when the
  re-plan to its farthest reachable hex finds no route. Such a unit gets an empty path and its hex
  counts as taken. Later units route around it and never end on it, and a stuck first unit leaves
  the clicked hex to the next one. Vanilla never had the chain: there nobody walked through a
  group-mate's hex. The group preview no longer draws a path for a unit that will not move.
- **Execution order:** the click reorders the selection to the plan order and skips vanilla's
  re-sort.
- **Inioch's two fixes, re-caved:** a hex a group-mate is leaving can be walked through, while a
  reserved destination blocks transit. A starting hex costs its real terrain cost, within vanilla's
  bounds (terrain 0–15, overlay −1–14).
- **Reserved destinations bar routes (v5, 2026-12-07):** owner's reports: "The bug also happens
  when all units have movement points available" (v4) and, after v4, "Group movement orders are
  still bugged in combat with some not moving". Watched read-only in his PBEM battle (Broken Bow,
  eight Halflings at 24–27 movement): the executed plan sent two units to the clicked hex and two
  each to two others, and the last five routes crossed or ended on an earlier unit's destination.
  Two units with full movement stood still, because an earlier unit already stood on their route
  when their turn came (`stepchk` stopped them before their first step). The rule "a reserved
  destination blocks transit" had never worked on an empty hex since v1: the pathfinder
  (`ProcessHexagon` `0x5574570A`, `CalculatePathEx` `0x55746210`) asks a hex's objects only when
  its movement flag `0x2000` (`[field+0x19]` bit `0x20`) is set, and a hex holding only a marker
  never has it. Reach cuts then landed on reserved hexes, which gave the duplicate destinations.
  v4 pointed the marker's `UpdateMapField` (VMT `+0xEC`, `0x43122C`) at a cave that sets the flag,
  but that cave never runs: the engine recomputes a hex's flags only at map set-up and for multi-hex
  objects, and placing or freeing a marker (`TSingleHS.PlaceHX`, `TMapField.AddHS`/`RemoveHS`) calls
  neither. v5 restores that slot and adds `c_calc`, which wraps both of the planner's
  `CalculateMovePath` calls: it sets `0x2000` on every destination hex recorded so far that lacks
  it, calls, and clears the bit again. Hidden-copy test (Igor's Folly, five Dwarves): with the old
  call sites poked back, 8 of 10 targets gave a crossing route and 4 a duplicate destination; with
  v5, none of the 10. Two executed v5 moves put every unit on its planned hex. A later unit walled
  in by earlier units' destinations gets no route to that hex and tries the next; with none left
  it stays.
- **Blocked at execution:** "stop where blocked" is vanilla's own step code: `TCombatMoveTE.DefaultMove`
  ends a move when its next hex is occupied (`TAoWMapField.GetPlayer` at `0x408E5A`). Since
  2026-10-25 `build_tactical_los.py`'s `stepchk` holds that call and also ends a plain move when the
  mover sees its route blocked further on, its destination excepted (`11-engine-internals.md`).

**Sites:** hooks `0x41E7F7` (preview), `0x41E2B0` (click) and `0x41E43A` (confirm), the last two call-retargets; sort byte `0x40F81C`;
VMT slots `0x412DDC` and `0x431214` (`.reloc` kept; v4 also held `0x43122C`, which v5 restores to vanilla); starting-hex cost `0x42083A`. Zone
`0x439800`–`0x43A3FF`, every cave at a fixed address since v3 (core 1,657 B at `0x439800`, six small
caves from `0x439ED0`, `c_reach` 182 B at `0x43A060`, `c_calc` 140 B at `0x43A120` (v5); free from
`0x43A1AC`); BSS dword `0x46CA00` (`G_T`). Surgical `--undo` restores all eight sites and zeroes the zone. Multiplayer-safe: the paths
travel inside the tokens. AI pathing is untouched. `build_tactical_los.py`'s `canover` holds
`0x412DDC` and chains to `cave_unit` (`0x439F90`); since v3 this script reads that slot as chained,
re-tunes its caves in place, and refuses `--undo` until `build_tactical_los.py --undo` has run.

Unproven: hover lag with 8 units selected (each later unit computes up to 49 hex distances twice,
plus one path per candidate it tries; v5 adds up to 64 field look-ups around each path). The v3
stuck-unit rule was seen working in the 2026-12-04 hidden-copy test (units out of movement got no
path).

## Movement predictor fix (v1 → v4)

**🔨 APPLIED, UNTESTED (2026-07-05).** Script `build_patch.py`. No in-game confirmation is recorded
anywhere in the source material — only a test plan. **No automated `--undo` exists.**

### ⚠⚠ Never run `build_patch.py --apply` — it overwrites the pristine vanilla reference

Live-verified in the script itself: on `--apply`, line 284 unconditionally runs
`shutil.copyfile(DPL, BACKUP)` where `BACKUP = AoWEPACK_original_backup.dpl` — **the pristine
pre-modding reference this entire project uses for every "is this vanilla?" byte-diff.** This
happens even when every patch site is already applied and the run is a functional no-op — there is
no branch that skips it. Running `--apply` at this point in the project's life would overwrite that
reference with the current live DLL, which by now carries roughly 145 other features — silently and
irrecoverably destroying the one file every other feature's verification depends on.

The doc this feature was written up in independently recorded an equally dangerous "revert"
instruction — **"copy `AoWEPACK_original_backup.dpl` over `AoWEPACK.dpl`"** — which must never be
carried out either: it would wipe every one of the ~145 later features applied since 2026-07-05.
**Both directions of copying between these two files are now forbidden.** This is recorded as a
standing booby trap for the same reason `build_magebane.py --apply` is: the failure is silent,
total, and affects far more than the feature the script's name suggests.

**Running the script with no arguments (a plain dry run) is safe** — it only verifies bytes and
reports `ALREADY PATCHED` or a mismatch, and exits before the backup-copy line, which is gated
behind the `--apply` check. Use a plain run to check whether the v4 fix is still installed; never
pass `--apply`.

**No safe automated revert path exists.** If this feature is ever removed, it needs a hand-written
surgical undo: restore the three call-site originals below and zero the 419-byte cave
`0x5580D700..0x5580D89F`, verify-before-write. Original bytes (from the script's own `patches`
table, so a future session does not have to re-derive them): `TMoveArmyTE.Setup @0x55747B01` and
`MoveArmyEx @0x5574A36E` were both `E8 <rel32 to 0x557638D8>` (a call to
`TMovepath.MovePointsToPos`); `TSelectedArmy.Update @0x557936A3` (13 bytes) was
`8B D6 8B 43 08 E8 <rel32 to 0x557639DC> 89 68 14`.

### What it fixes, and the v1→v4 debugging history

The old (pre-2026-07-05) session summary claimed *"per-hex execution is correct — only the UI
prediction is wrong."* **This is false, and is not to be re-derived or repeated**: the *executed*
path is truncated by the identical pessimistic MIN(MP) math before movement even starts
(`TMoveArmyTE.Setup` copies only `MovePointsToPos(path, TArmy.MovePoints(army,mask))` hexes into the
move token), so a display-only fix (the previous approach, hooking the X-marker call inside
`ShowMovePaths`) could never have worked — the arrows would show more hexes than the army actually
moved. Both sides needed fixing together; the arrow colour logic itself needed no changes.

**The fix: `TrueReachPos(army, mask, path)`**, a cave at `0x5580D75A`. For the transporter (if any)
or each selected unit, build that unit's own cost table via the game's own
`TAbstractUnit.CreateMovePointTable` (the single authoritative builder, see Movement cost above),
then walk the path deducting that unit's own per-hex cost from that unit's own remaining MP; the
stack's true reach is the worst per-unit stop position. Three hooks replace the previous
`MovePointsToPos` calls/budget-store:

| site | VA | fixes |
|---|---|---|
| `TMoveArmyTE.Setup` | `55747B01` | execution truncation — armies actually move the full distance |
| `MoveArmyEx` | `5574A36E` | destination-reached check — attack/negotiate/combine trigger at true range |
| `TSelectedArmy.Update` | `557936A3` | UI: stores a synthetic budget into `TMoveSettings+0x14` so every vanilla consumer (arrows, X marker, turn numbers, gold estimate) lands on the true boundary hex with no changes to the ~730-line `ShowMovePaths` |

A fourth hook was needed later (v4): `TSelectedArmy.CalculateMovePath`'s
`PosToMovePoints(path,0)` call at `55792A18`, because `TSelectedArmy.Update` turned out to be
**event-driven, not per-frame** (its callers are `FinishMove`/`SendMsg`/`SetArmyHS`/`SetSelection`/
selection events) — it fires at selection time, before the path exists, so it kept storing the stale
vanilla budget forever; `CalculateMovePath` built the path but never refreshed it. `cave_calcpath
@0x5580D87F` now refreshes `+0x14` at the exact moment the path is (re)built, with the side benefit
that the not-enough-MP road-gold estimate right below it also uses the correct per-unit budget.

**v2→v3 (2026-07-05, same day): terrain/road/cost bytes are signed.** v2 used `MOVZX` where the
game uses `MOVSX`; on every no-road hex (road byte `−1`) the lookup indexed 256 bytes past the table
buffer into stack memory, and the resulting garbage was deterministic per terrain row and call
depth — land rows in the execution hook happened to read plausible small numbers (moves "worked"),
water rows read huge/negative garbage (blocked), and the *display* hook read different garbage at a
different stack depth (arrows pessimistic while execution ran full length) — the kind of
inconsistency that looks like two unrelated bugs but is one signedness mistake. Fixed by changing
exactly two opcodes; instruction lengths were unchanged so no cave labels moved. **Rule for any
future cave touching these tables: terrain, road and cost bytes are signed chars, and the road
column always needs the `+1` shift** (see Reference above).

**v1→v2 (same day): the rebase lesson.** v1 crashed in the real game ("Access violation ... read of
558FA040") because the DLL does not load at its preferred base in the live process — the loader
relocates the game's own absolute references via `.reloc`, but v1's cave had one bare
`mov eax,[558FA040]` with no reloc entry, so it read unmapped memory or garbage post-relocation.
Fixed with the standard `call $+5; pop eax; sub eax,preferred_VA; mov eax,[eax+558FA040]`
position-independent idiom. **Rule: never embed an absolute VA in a file-patched cave without either
a `.reloc` entry or the call/pop delta — runtime-only patches don't hit this because they apply
post-relocation, file patches always do.**

Deliberately left vanilla: AI move-planning keeps pessimistic planning (AI-issued moves still
benefit from the Setup fix once executed); multi-day tail prediction still uses merged/MIN costs.

### Test plan (never run, still the checklist)

Forestry case (a mixed-MP stack with Forestry through forest should predict and move 6 hexes, not
stop short); Floating case (a Floating + a Walking unit next to a road hex predict and execute
together correctly); regressions — single-unit moves, transporter/boarded stacks, attack at
exactly max range (combat must trigger), combining into a friendly stack at max range, multi-turn
arrows, hasted/slowed units, underground/cave paths.

## Party movement above 50 (2026-11-29)

`build_army_mp_cap.py` (`AoWEPACK.dpl`, four in-place edits, no cave); its docstring has every
address. Owner's report: the movement boxes in the Party panel and the planned move path stopped at
50.

- **Cause (vanilla).** `TArmy.MovePoints` (movement left), `TArmy.Moves` (maximum) and the AI
  groups' `TAIGroup.GetMovePointsMin` / `GetMovesMin` take the minimum over the units starting from
  50. Vanilla's hero ceiling (`THero.GetMoves`) was 50 too, so it never showed. Ziggurat's hero
  ceiling is 80 (an unrecorded early edit), Haste adds 8 (clamp 127), and medals and items add more.
- **What read it.** The Party panel (`AoWz.exe` calls `TArmy.MovePoints` for the two totals and the
  eight portrait boxes); every turn after the first in the planned path (`TMoveSettings +0x18`, from
  `TArmy.Moves`; `ShowMovePaths` numbers the turns with it); the first turn after a selection change,
  until the path is planned again; `build_chasm_climb.py`'s climb pricing; the road-gold check in
  `TMoveArmyTE.Validate`; the AI.
- **Real movement was never capped.** Each unit refills to its own maximum, and the move a player
  orders is cut to `build_patch.py`'s per-unit `TrueReachPos`. The path search never reads an
  army's movement.
- **Fix.** The `TArmy` pair starts at 127, the most a unit's movement byte holds; asking for no
  units now answers 127 instead of 50, and no caller checked does. The AI pair keeps 50 for an empty
  group (the AI divides distances by it) and starts at 127 once the group has a unit.
- Unproven: a three-digit number in a portrait box has not been seen in the game.
- `build_chasm_climb.py`'s wait-out climb cost `r + M` (r < 4) could reach 128–130 once `M` can be
  127, past a path step's signed byte; that script caps it at 127 since 2026-12-06.

## Path abilities and movement-cost — investigation + one built feature

Two systems share one trigger, `TAbstractUnit.MovedTo @0x55780328` (once per hex **entered**):
the **move-cost path** (`MovePointCost`/`CreateMovePointTable`, deducts MP — see Reference above) and
the **Path-ability terraform path** (Path of Life/Decay/Frost rewrite terrain as a carrying unit
walks). `param3` (the entered field) feeds the cost path; `param2` (the field the walk is centred
on, `[EBP-4]`) feeds every Path effect, using ability checks `GetAbilityEnabled` = unit VMT `+0x148`.
Path of Life (ability `0x45`, surface-only) and Path of Decay (`0x44`, surface-only) are mutually
exclusive by level; Path of Frost (`0x6D`) is independent, no level gate; Trail of Darkness
(`0x1A`) is a separate un-exploring mechanism, not a terrain change. None of these three fire while
the unit is being transported.

Each Path ability calls map VMT **+0xD4** (`TAoWHSMap.ChangeTerrainEx`, area+callback — see How
terrain changes propagate above) with **radius hard-coded to 1** at each call site and a leaf
`changeCb`: Path of Life/Decay `*tPtr = (terrain≠6,0 ∧ field.level==0) ? 1 : unchanged` /
`...5:unchanged`. Path of Frost's `changeCb` (`PathOfFrostTerrainChange @0x557801E4`) does water→ice
(0→6), A→D, and on the surface only 1/2/4/5→snow 3. It spawns/refreshes a `TFrozenWaterHS` from its
separate `changedCb`.

**Path of Frost leaves lava alone** — `build_pathoffrost_nolava.py`, 🔨 APPLIED, UNTESTED
(2026-09-24).
- **What was live:** an unowned hand-edit replaced the land arm at `0x55780231` with
  `call 0x5580BFA0` + 16 NOPs. That cave (31 B) replays the arm and adds lava 9 → wasteland 5 on
  every level.
- **Owner ruling 2026-09-24:** only the relevant spells and altars turn lava into wasteland, not
  Path of Frost.
- **The fix:** the script restores the 21 vanilla bytes, so the function is byte-identical to the
  root reference again. The cave is left in place with no caller, so `--undo` can re-link it.

**Paths of Life and Decay leave lava alone too** (owner, 2026-10-22, AoWx's rule from Inioch's
share9). Their whole-function caves in `build_chasm_sky_spellguard.py` (`0x558121C0` Life → Grass,
`0x558121F0` Decay → Wasteland) skipped only 6, 0, `0xB` and `0xE`, so surface lava became grass or
wasteland. They now skip 9 as well; each cave fills its 48-byte step, so nothing moved. All four
Paths now leave lava alone: Frost by the 2026-09-24 fix, and Sand and Desiccate by their mappings.

In-game checklist:
1. A Path of Frost unit walking past lava leaves it lava, on every level.
2. On the surface it still turns grassland-type terrain to snow, and water to ice.
3. Ice Storm and the Altar of Ice still turn lava into wasteland.

### Built: radius +1, 25% proc on the outer ring only — `build_path_outerring.py`

**✅ CONFIRMED WORKING IN-GAME (2026-07-08).** Not a uniform proc: the original radius-1 disk stays
100%, a new outer ring (hex-distance 2) rolls 25%. Backup `AoWEPACK.dpl.pre-pathring`.

1. **Radius**: three 1-byte edits, `6A 01`→`6A 02` at each Path call's pushed radius argument
   (`0x5578044E` Life, `0x55780495` Decay, `0x557804DA` Frost).
2. **Centre stash**: `cave_stash` hooks `MovedTo @0x5578041E` (just after the not-transported gate)
   and writes the centre hex's x/y into a 2-byte scratch, then replays the displaced instructions.
3. **Proc gate**: the three per-hex terrain callbacks are re-pointed (their pushed pointers carry
   `.reloc` entries, so writing the cave's preferred VA rebases correctly) to caves that compute
   `HN = dHXtoHN(centre, field)` and classify `HN<7` = inner (100%) vs `HN 7..18` = outer ring
   (roll `AoWHSMap.Random(map,4)==0`, 25%, **synced RNG — correct for MP determinism during move
   execution**). Frost's separate spawn-notify self-gates on the ice check already having happened,
   so it needs no gate of its own.

⚠ **Bug fixed during build: the centre-stash scratch must live in writable memory.** The first cut
put the 2-byte scratch inside the cave region itself (CODE), but **AoWEPACK's CODE section is
read-only at runtime** (section flags `0x60000020`) — the write faulted
("Exception occurred during TArmyDefaultMoveTE"; the move completed but the terraform aborted).
Fixed by moving the scratch into **BSS slack at `0x558FA800`** (flags `0xC0000000`=WRITE, reachable
from the caves via the same call/pop-delta anchor since BSS and CODE share one rebase delta).
**General rule, not specific to this feature: caves may EXECUTE from CODE but must never WRITE to
it — any static mutable scratch belongs in DATA/BSS.**

⭐ **`dHXtoHN` + a ring/distance threshold is a reusable primitive** for any ring, fading-edge, or
distance-keyed mechanic — write-up of the RE technique itself (not repeated here) is in
`12-re-toolchain.md`.

### Built: Snow/Desert +1, Frostlings and Azracs at home — `build_race_terrain_move.py`

🔨 APPLIED, UNTESTED (2026-09-27). Owner rulings the same day: +1 for walking only (not the Flying
table); the home race pays the Grass cost (Frostling 3 on Snow, Azrac 1 on Desert); Road and
Structure hexes exempt. Owner ruling 2026-11-09: Snow Concealment `0x8D` exempts Snow and Desert
Concealment `0x8E` exempts Desert, for any race. Their cards (`Ability.pfs` 151/152) say so, via
`build_pfs_typos.py`.

- **Tables:** Desert and Snow rows of the five walking-family tables (Walking, Forestry, Cave
  Crawling, Mountaineering, Tunneling) get +1 on every passable cell except the Road and Structure
  columns. All five, because `SUB_55744B2C` takes the MIN over a unit's tables: a penalty on
  Walking alone is lifted by any second walking ability. Plain Snow/Desert is 5 for a walker, 6
  for Cave Crawling, 7 for Tunneling.
- **Race cave** `0x55851880`, from a 6-byte entry hook on `CreateMovePointTable` (`0x5577FDC4`,
  prologue replayed, the function's `ret` returns into the cave). After the function has applied
  every modifier, the cave calls VMT `+0xA4` `GetRace` (AL only); per terrain, the home race or
  else `GetAbilityEnabled` (VMT `+0x148`, item-aware) on that terrain's Concealment copies the
  Grass row over the row. The terrains are tested separately (a Frostling with Desert Concealment
  is exempt on both). Snow Concealment is on the Hero Offers grid for every race (5 %, always for
  Frostlings, `heroskill_races.py`), so any hero can pick up the Snow exemption. It hooks the entry, not the epilogue, because the dormant ability-`0x84` loop reuses
  ESI and would lose the unit if `build_lethargy.py`'s jmp were undone.
- **Tactical combat is covered too, with no AoWTCPCK patch.** AoWTCPCK builds every combat move
  table through the imported `CreateMovePointTable` on the strategic unit `[TCombatUnit+0x4C]`
  (player path `0x41FEE5`/`0x41D926`, six sites in `TCAI.EvalBattle`), and
  `TTacticalCombatUnitHS.CanMoveOn` reads it at `0x420B0C` with the world-map layout. Combat hexes
  use the world-map terrain ids (`TCombatHexagon.TerrainChanged` special-cases the same
  `{0,6,0xE}`).
- **Coupling:** the copy assumes Grass is the pre-penalty cost of Snow and Desert (checked on all
  eight live tables 2026-11-09). A future edit
  to the Grass row alone moves Frostling snow and Azrac desert costs with it.
- Unproven: an army's cost is the MAX over its units, so one non-Frostling in the stack pays the
  +1 for everyone. `TAIMoveControl.Initialize` (`+0x130` object) and
  `TFortifyAGC.GetSurroundingEnemyStrength` read the raw per-move-type tables, so those AI
  estimates see the +1 for the home race too. Deterministic, so MP is unaffected.

### Built: a bridge over water is bare water to the Undead — `build_sanctify_rivers.py`

Applied 2026-12-15, with the spell (record: `05-spells-added.md`, "Life/Water: Sanctify Rivers — as
built"). While an active record of type 0x59 is in the global magic list, a unit of race 0x0B
(`GetRace`, VMT `+0xA4`) has the Bridge cell (overlay 5, column 6) of its Water and Cave Water rows
set to its bare cell (column 1), at two places:

- **The table:** `CreateMovePointTable`'s epilogue, `0x5577FFC5` (5 B), after the body and before
  `build_race_terrain_move.py`'s cave, which rewrites other rows. ESI is the unit and `[esp]` the
  table there because `build_lethargy.py`'s short jmp at `0x5577FF9E` keeps the loop at `0x5577FFA0`
  (which reuses ESI for the table) dead; the script checks for that jmp and refuses without it.
- **Placements:** `TAbstractUnit.ValidTerrain`, `0x55780035` (8 B). Warps and placements do not read
  the per-unit table: this test reads the static `MovePointTables` row for the unit's move types.
  Its callers are `TArmy.CanPlace` (PlaceHX, PlaceEx, `TTornado.ValidWarpLocation`,
  `TWarpParty.ValidTarget` and `.CalculateWarpLocation`), `TTeleport.CanTeleportArmy`,
  `TArmyHS.CanChangeTerrain`, `TTownGate.ValidTeleportLocation` (through `ValidTerrainEx`),
  `ValidateTerrain` (a terrain change, and the end of Water Walking, Wind Walking, Liquid Form and
  Fire Halo) and `TVortexTE.Process`.

Two facts of the engine the rule rests on:
- **A stack with a carrier uses the carrier's table alone.** `TArmy.CreateMovePointTable
  0x5578DC40`: when `TArmy.Transporter 0x5578E00C` names a carrier, only that unit's table is built
  and the passengers' are never read; without one the stack's cell is the worst of its units.
  `TArmy.ValidTerrain 0x5578DD64` and `ValidTerrainEx 0x5578DCEC` test the carrier alone, else every
  unit. So any carrier carries the undead across a bridge.
- **A water cost is kept, not the bridge's.** The bare cell goes into the bridge cell, so a
  water-walker, a swimmer or a flyer pays on the bridge what it pays beside it, and is refused only
  when that is more than its moves.

Deterministic: every test is game state, so MP is unaffected. `rng_audit.py --owners`: no site.

### Speculative, not built: Sandworm move-cost

Would hook `TAbstractUnit.CreateMovePointTable @0x5577FDC4` like the feature above (chain onto
`build_race_terrain_move.py`'s entry cave rather than hooking the prologue again).

**Sandworm/tunneler faster through desert** (SPECULATIVE, feasible 85% tunneling-keyed / 75%
exact-id-keyed): after the table is built, subtract N from the copied Desert row
(`buf[1+2*0x10+col]`, cols 0..12, clamped to a floor). Two ways to identify "a Sandworm": (A) the
unit-type index via `[[unit+0x40]+0x18]` — but **the Sandworm's numeric id is not in the DLL** and
must be read once from live game data; (B) gate on the Tunneling move-type bit (`0x80`, ability
`0x2A`) instead, no lookup needed — in vanilla the Sandworm is the archetypal tunneler, so "all
tunnelers move faster on desert" is nearly equivalent.

## World-map group move — plan front-first, pass over parties that are leaving

**🔨 APPLIED, UNTESTED (2026-09-25).** Script `build_group_move_map.py`, AoWEPACK.dpl. Its
docstring is the full record. It is the second half of the owner's 2026-09-24 group-move ruling;
the tactical half is above.

**What vanilla already did.** Merging on arrival and partial moves were never missing:
- `CalculateMovePositions` sends each party as far as its movement reaches.
- The settle callback `0x5574AAA4` merges parties on the target while the stack stays within
  8 units, and backs the others off one hex at a time.
- The move TEs are created in move-list order.

**What was wrong.** `TSelectedArmy.SelectPath 0x55792B6C` planned each party with the others
standing still. `TArmyHS.CanMoveOver 0x55790E48` lets an army pass an own army's hex only if
`TArmy.CanCombine` says both fit in one stack, so a column in a corridor detoured or found no
route.

**The fix.**
- **Order:** a first pass plans every party as vanilla does. The move list is then
  insertion-sorted by route length (no route last), so the front of the column is index 0 for
  both the re-plan and the execution.
- **Pass-over:** while the re-plan loop runs (`G_SEL`/`G_IDX` in BSS `0x558FAD10`/`14`),
  `CanMoveOver` returns 1 for a selected party of the same player, planned earlier, whose route
  leaves its hex this turn.
- **Stop where blocked:** that is vanilla's per-step check at execution.
- **Scope:** AI pathing is untouched, because `G_SEL` is set only inside the human's multi-party
  loop.

⚠ **Not Inioch's "dropped-party fix".** His `0x55792A6C` `7D 35 → EB 35` sits in a branch taken
only when `[sel+0x18] == 1`, which only `TSelectedArmy.SelectBuildRoad` sets. It is the road-building
check that a road must be finishable this turn; applying it would let a road order run past the
party's movement.

**In-game checklist:**
1. Box-select three parties queued in a one-hex corridor, too big to share a hex, and send them
   down it: they go single file, the front one first, with no detour.
2. Send two parties to one hex with room for both: they merge. With 8+ units between them, the
   second stops next to it.
3. A party with too little movement goes as far as it can and keeps its destination for next turn.
4. If the front party is stopped short (a hidden enemy), the one behind stops where it is blocked.
5. Road building still refuses a road the party cannot finish this turn.

## Flying between map levels

Owner's design, applied 2026-09-26. `build_fly_levels.py` (its docstring holds the addresses,
cave layout and both engine gates). `AoWEPACK.dpl` only; no exe patch.

⚠ **Broke in game until 2026-10-13:** `fly_dir` called `TMapContainer.GetField` with the target
level index still in EAX instead of the container `[map+0x10]`, so every click that found a
reachable level died in `HSEPack.dpl` at `0x55608D88` reading *level + 8* (Caverns: address 9).
The move half (path, `MoveArmyEx`, prompt, ValidPath widening, MP drain) first runs with that fix.

- **Click Flying** (unit banner icon or unit window Use button) to fly the whole party one level up
  or down at the same x,y. **Flying is clickable only when the flight would succeed now** (owner
  ruling 2026-10-13): pale row, Use button and front of the banner only then; otherwise it is
  listed like a passive ability. `cave_gct` reads the owning unit that every `GetControlType`
  caller passes in EDX and runs the same `fly_check` as the click. Level order, top to bottom:
  Firmament 3, Surface 0, Caverns 1, Depths 2, a future Abyss 4 (table rows already present; inert
  until the map has a fifth level).
- **Up** needs Sky or Chasm on the hex above. **Down** needs Sky or Chasm on the hex you stand on
  and anything but Earth, Rock or the border ring below, so every down-flight reverses an allowed
  up-flight.
- **Only the selected units fly** (owner ruling 2026-09-26); each needs Flying (ability id 1) and
  at least **4 MP**. Unselected units stay behind, as in a split move. The target hex must be
  empty or hold something of the mover's own. The flight costs **all** remaining movement and
  plays the Winds of Fury wind gust (`SFX\ATTACK\WIND.WAV`, spell `0x7E`'s sound 0) for the mover,
  at half volume (`0x32`; owner ruling 2026-09-27).
- **A flying transport carries its passengers** (owner ruling 2026-09-27). When the selection holds
  a transport (`TArmy.Transporter(army, mask)` @`0x5578E00C`, capacity > 0), only the transport
  needs Flying and 4 MP — vanilla's own rule, since `TArmy.MoveTypes` / `MovePoints` /
  `ValidTerrainEx` consult only that unit when there is one. Flying transports in the data: Air
  Galley (7), Dwarven Balloon (5), Guild Zeppelin (7). A transport cannot strand passengers on
  Sky: `TSelectedArmy.SetSelection` already drops it from a selection that leaves carried units
  behind (`TArmy.ValidateMoveSelection`), so the non-flyers left selected are refused. Capacity is
  not re-checked at the flight, as vanilla does not re-check it at a move. Passengers end at 0 MP
  too (owner ruling 2026-09-27; `cave_mv` drains every unit on the vertical move, although vanilla
  transport moves charge passengers nothing).
- Card text: `Ability.pfs` record 11 tag 5 gains "Click to fly one map level up or down (needs 4
  MP, spends all)." — a row in `build_pfs_typos.py`. The record's last field now sits at offset
  246 of the u8 ceiling 255, so that text can grow by only 9 more bytes.
- One valid direction → it flies at once. Both → a Yes/No/Cancel prompt ("Fly up to the X? Choose
  No to fly down to the Y."). Double-clicking a Flying row that is not clickable still runs
  `Activate` (`TUnitWindow.UseAbility` has no clickability gate), which puts the refusal in the unit
  window.
- The move is vanilla cave travel: a two-node path through `MoveArmyEx`, so multiplayer sync,
  animation, fog and merging are the engine's. `TMoveControl.ValidPath` is widened to accept a
  two-node vertical path that obeys the terrain rule, and `TAbstractUnit.MovedTo` charges 127
  (→ 0 movement) for a vertical move touching Sky or Chasm.
- ⚠ A cave entrance on a Sky or Chasm hex would drain all movement too. None exist today.
- ⚠ **`0x20217` is the `TArmyHS` class id, asked of a MAP FIELD** (`[hsobj+4] → vmt+0x80`, i.e.
  `TAoWMapField.GetArmyHS`), not a "selected army" control on the map. v1 sent it to the map
  object and the click only played its sound. Get the army from a unit as
  `TSelectedArmy.SelectBuildRoad` does (`[unit+4]` → `IsClass(TArmy)` → `TArmy.GetArmyHS`), or the
  selection from `TSelectedArmy.GetArmyHS([map+0xD8])`.
- The AI never uses it; its pathfinder has no vertical links outside caves.
- Revert: `build_fly_levels.py --undo` (surgical).
- Spectral Wings (enchantment `0x97`) flies up and down the same way since 2026-10-27
  (`build_wings_fly.py`): its row is clickable through the same two caves, and `fly_check` already
  counts a winged unit (the query widening in `build_airwater_ench.py` answers Flying for it).

## Falling, and losing footing elsewhere (2026-10-27/28)

Owner's design 2026-10-27; `build_flight_fall.py` (its docstring holds the hook and the rules).
Before it, a unit that lost flight over Sky or Chasm died there ("crushed").
- It falls to the same x, y on the next level down (Firmament → Surface → Caverns → Depths → Abyss,
  disabled levels skipped), and on through Sky or Chasm below; with no level below it dies as before.
- Damage: (size + 1) × 2d10 per level fallen (size 0–3; heroes 1), physical since 2026-10-28: no to-hit
  roll, but immunity, protection and weakness apply (see the hazard bullet).
- A unit that cannot stand on the landing terrain takes that terrain's hazard too (below; until
  2026-10-28 it died) and, if it lives, is shunted alone first. The survivors land together as a new party on
  an empty, unowned hex without a structure, or join their own party there; otherwise each is shunted
  as Awaken Volcano shunts (a neighbour on the landing level, synced shuffled order) or dies.
- Hook: `TArmy.ValidateTerrainEx` before its kill loop (`0x5578CD44`), so every loss of flight that
  validates terrain falls: a dispel, unpaid upkeep, a caster's death, Mistform's absorb.
- **An airship's passengers fall too when it is destroyed over Sky or Chasm** (owner, 2026-10-27):
  - In battle, cargo (`[cu+0x54]`, a unit riding a transporter that cannot stand on the battle
    terrain, never a conquer object) used to be destroyed with its transport. Since 2026-10-28 it
    stays aboard on every terrain (`TCombatUnit.ObjectDestroyed`'s destroy call at `0x557252DB` is
    skipped). Fleeing, the first version over Sky/Chasm, turned result 4 into 9 ("Battle Drawn").
  - After the battle, `TCombatUnit.Finalize` puts survivors back with `TAbstractUnit.Place` on their
    party's hex in two passes; a pass-1 refusal (a pass-0 refusal can be a passenger placed before
    its ship) of a unit that cannot stand there now falls over Sky or Chasm (same levels and damage,
    the hazard if it cannot stand below, then `Place` on the hex below or a neighbour), or elsewhere
    takes the hazard (below) and is placed on a neighbour (`0x55724E25`). Since 2026-12-07 an
    attacker of a battle the attackers won (`[combat+0x14]` = 3) is put back without the terrain test
    instead (`fbwin`), and `cex` no longer re-checks it there (`cx_won`): `CombatExecuted` moves the
    winners into the conquered hex and that move validates them. Before, a winner that lost its
    float in the battle drowned on the hex it attacked from (Queen Tulthera, Mistform, Seshedut).
  - On the world map, vanilla re-checks nobody when a transport dies (a storm, map fire, Meteor
    Storm): only terrain changes, Vortex and the removal of Water Walking, Wind Walking, Liquid Form
    or Fire Aura call `TArmy.ValidateTerrain`. At the end of `TArmy.Validate` (`0x5578D028`) a party
    with units that cannot stand on its hex and no transporter that can now runs
    `TArmy.ValidateTerrain` (on Sky/Chasm always, elsewhere unless the party is moving: boarding
    validates mid-step), so a sunk ship's passengers fall or take the hazard.
- **Hazards: losing footing on water, lava, a mountain, Earth or Rock** (owner's rulings 2026-10-28).
  Vanilla's `ValidateTerrainEx` set every unit that cannot stand to 0 HP and sent "Units drowned"
  (Water, Cave Water), "burned" (Lava) or "crushed" (anything else), listing each unit's remaining HP
  as damage. Now each takes Water 3d10 physical, Lava 4d10 fire, anything else (mountain, Earth,
  Rock, border) 2d10 physical, not size-dependent; survivors are shunted as falls are (a neighbour on
  the same level), else they die. The same message lists the real damage. Typed through
  `TAbstractUnit.ExecuteDamageRole` with its core roll forced to the dice total (`0x55781B0D`), so
  immunity, protection, Physical/Fire Weakness, Embrittled, Spectral Wings and Mistform apply.
  Awaken Volcano keeps its own d20 lava handling first; a unit it cannot move then takes this too.
  Since 2026-10-29 the volcano's d20 goes through the same forced roll (it sets `FORCE` itself), so
  ⚠ undo `build_awaken_volcano.py` before `build_flight_fall.py`.
- **Landing on enemies starts a battle** (owner's rulings 2026-10-27/28; built 2026-10-28, same
  script, plus an `AoWTCPCK.dpl` half). Enemy = the landing hex's owner (army, city or structure) is
  independent or at war with the faller (`TArmyCombatMoveTE.Setup`'s own test); an independent faller
  never attacks (vanilla would end its TE in `CanMoveNext`), so it is shunted as before.
  - The fallers take their damage, then attack the hex below from the hex above, as through a cave
    entrance: a vanilla `TArmyCombatMoveTE` with the two-node path [landing, above], queued with
    `TTokenExecuter.AddSystemEvent` (vanilla's own way of queuing a winner's move-in).
    `build_fly_levels.py`'s `cave_vp` validates the vertical path. The TE is filled by a copy of
    `TMoveArmyTE.Setup` without its MP cut (`build_patch.py`'s TrueReachPos refuses a faller with no
    MP). A one-level fall waits in its own party; a longer one forms a party on the last Sky/Chasm
    hex above, which must be empty. A pending table (heap, 8 entries, each lapses after 8 completed
    token events) stops a re-validation dropping a waiting party.
  - From there vanilla decides auto / manual / ask (Combat Resolve Mode), the hot-seat "You are being
    attacked" hand-over, network seats, a walkover and capture of an empty city or structure. Auto is
    forced in a network game and for a human faller who is not the local seat (another human's turn
    in hot-seat or PBEM). A cancelled choice fights in auto-combat. In single-player a human fights
    manually whenever they are on either side, also during an AI's turn.
  - A fall battle is recognised by geometry: the attacker stands on Sky/Chasm at the defender's x, y
    on another level. `TCombat.InitDefaultArmies` keeps it combat kind 0 (kind 2 would load the
    cave-entrance map variant), so a city gets its siege map.
  - No retreat: auto-combat's attacker flee gate is shut with `build_razebattle_tower.py`'s
    `FLAG_RAZENOFLEE`; manually the flee-hex test (class `0x220528`) finds nothing and Surrender
    returns at once. The flee hexes are still drawn.
  - Inside the walls: auto-combat already puts no wall between a party at position 7 and anyone.
    Manually, when the battle has walls (`[cd+0x50]`), each faller takes the defender formation's
    slot for direction 4 (`0x467024`/`0x4670E4`, index 24 + slot) — inside the city, on the far side
    from the defenders — facing them. Without walls they deploy at edge 1, as vanilla does.
  - Afterwards `TCombatUnit.Finalize` puts the fallers back on the hex above without a terrain test.
    A winner moves in (auto-combat: the same TE; manual: `CombatExecuted`'s path-found move-in is
    replaced by the two-node move with `[te+0x3A]` = 1, so a city is entered and captured). A draw or
    a loss drops the survivors again with NOBATTLE: no second damage, the enemy counts as blocked.
  - An attacker's airship passenger over enemies is put back on its party's hex and falls into a
    battle after that one; a defender's passenger keeps the step-one rule.
- Unproven: a fall in game; how a new party on another level is drawn and revealed; no event-log or
  combat-log line is written for a fall or for a passenger that stays aboard; every hazard in game;
  every step-two path in game (the queued TE, the dialog, the manual battle, the inside-the-walls
  deployment, a draw's drop), and none of hot-seat, PBEM or network.

## Mountaineering climbs chasm edges (path links)

`build_chasm_climb.py` (AoWEPACK.dpl, 2026-10-25, owner's design in `05-spells-added.md`, "Earth/Fire
— agreed design"). A party whose every unit has Mountaineering (move-type bit `0x20`; with a
transport, only the transport) paths between levels through chasm edges. With C a chasm hex, C′ the
hex beneath it, A a land hex beside C and X′ a hex whose overhead hex X is land beside a chasm, the
links are A ↔ C′ and X′ ↔ X. Above and beneath follow the flight chain with disabled levels skipped.
The landing is priced with the party's own movement table and is never a chasm or the border. A
climb needs 4 movement points and uses all that are left. The AI climbs too.

**How the path search links hexes** (reusable for any "move from here to there" mechanic):
- `TMoveControl` is a flood of accumulated costs (cost so far, not movement left).
- A hex is asked for its links at exactly three places, each the 15-byte block `test [esi+0x19],0x80 /
  je / mov edx,ebx / mov eax,esi / call TMapField.MoveExclusive`, with ESI = the hex and EBX = the
  move control:
  - `ProcessHexagon` `0x557458CE`: every hex a line reaches;
  - `ExecuteExternalMove` `0x55745A88`: a link's landing;
  - `SetupMove` `0x55745CA4`: the start hex.
- Bit `0x80` of `[field+0x19]` (word `0x8000`) is set by a link object's `UpdateMapField`: caves,
  teleporters and one-hex bridges. Their `MoveExclusive` (VMT `+0xD8`) calls
  `ExecuteExternalMove(mc, src, dst, cost)` `0x55745928`. That call queues a sub-move, so path
  reconstruction, `ValidPath`'s re-run and the AI all see the link.
- The move control carries the mover: the cost table at `[mc+0x30]` (cost =
  `[mc+0x31+terrain*16+overlay]`), the army HS at `[mc+0x134]` and the unit mask at `[mc+0x138]`,
  copied from the settings by `Activate` `0x5574646C`. The neighbour pointer offsets are
  `[mc+0x148+(x&1)*0x20+dir*4]`, with dir 1..6.
- Executing a path: `MoveArmyEx` keeps only the hexes `build_patch.py`'s TrueReachPos lets each unit
  reach. Its per-unit walk re-prices every step from the unit's own table and ignores the path's
  stored costs. So a mechanic that charges something unusual has to teach that walk too, as
  `cave_walk` does at `0x5580D86D`.
- `TMoveArmyTE.ExecuteMove` runs each step on every peer: `MoveTo` (VMT `+0x10C`), then the field's
  `+0x84`.

**The three hooks:**
- `cave_links` replays the vanilla link call, then adds the climbs for a mover that may climb
  (filter: `[mc+0x41]`, grass × mountain, passable only to Mountaineering and Flying; then every
  mover's move types). It only does so in a search on the world map (`[mc+4]` = `AoWHSMap`).
- `cave_walk`: a step between levels whose source has no link object (no bit `0x80`) needs 4
  points and costs all of them, so the march stops after a climb. Flights meet the same rule,
  which matches theirs.
- `cave_drain`, after the step's `MoveTo`: the same test sets every unit of the moving army to 0
  movement (SetMovePoints, VMT `+0xDC`). Warp Party moves armies through `TArmyHS.MoveTo` directly,
  outside the move transaction, so it keeps its movement.

**The cost a climb is given in the search:** r is what is left of the turn at the hex, `m0 − d` or
`M − ((d − m0) mod M)` (d = cost so far, m0 = `TArmy.MovePoints`, M = `TArmy.Moves`). The cost is r
when r ≥ 4, otherwise r + M. A climb therefore ends a turn, and turn markers after it are right.
r + M is capped at 127 (2026-12-06): a path keeps each step's cost in one signed byte
(`TMoveControl.CalculatePathEx` `0x5574631A`), and since `build_army_mp_cap.py` M can be 127. A
capped landing still falls in the right turn, 1–3 points short of its end; only a party whose every
unit has 125–127 maximum movement meets the cap.

**Battles share the path search** (world-map gate added 2026-10-26):
- Every combat path search runs the same `ProcessHexagon`. It runs on `TAoWCombatMap`'s
  `TCombatMoveControl`, built with the combat map at `0x41B428`, so its `[mc+4]` is the combat map.
- The combat map descends from `TAbstractAoWHSMap`, not `TAoWHSMap`. `TAoWEngine.SetHSMap`'s
  `IsClass` test therefore leaves the `AoWHSMap` global on the world map for the whole battle.
- In a battle, `[mc+0x134]` is the unit's `TCUnitHS` and `[mc+0x138]` is 0. The only writer is
  `CalculateMovePath` `0x41D8F3`; settings are zero-filled at creation. So no climb was ever
  emitted.
- Before the gate, the cave still read the world map at combat coordinates, using the combat map's
  neighbour offsets. It did so whenever a combat hex bordered terrain `0xB`, and on every hex a
  flyer or climber searched when the map has Firmament. `TMapContainer.GetField` has no bounds
  check. On a world map narrower or shorter than the 59 × 53 battlefield grid, it returns a wild
  pointer.
- **Combat maps do carry Chasm.** `TRndTacHsm.RandomMap` paints each world hex's terrain onto its
  region (`0x4261CD`, from `[rnd+0x9F0+i]`). It replaces only Water, Lava, CaveWater and Border
  neighbours with the centre's terrain, so `0xB` and `0xE` reach the battlefield. Any tactical
  code that reads terrain ids meets them.

Surgical `--undo`. Unproven: what the player's view does when a pathed climb takes the selected army
to another level, and the climbers' cost in AI searches.

## Earth and Rock block sight

`build_los_terrain.py` (AoWEPACK.dpl). Earth (7) and Rock (8) block strategic line of sight; the
first blocking hex stays visible. The script docstring holds every address; Mantle of Gloom and
True Seeing are in `02-abilities-modded.md`.

**The straight line (v8, 2026-11-27).** A hex is seen, and explored, when the straight line
between the two hex centres, nudged a hair to either side, crosses no Earth or Rock. `los_core`
is battle sight's `los` from `build_tactical_los.py` (2026-11-26), with Mantle of Gloom charged
along the line and the target charged gloom but never blocking. Before v8, two greedy walks with
opposite tie-breaks were tested and either counted. They strayed from the line by up to a
quarter of the distance, so a lone Earth or Rock hex off the grid's six lines hid nothing and an
army saw round corners in cave tunnels. The owner approved the change after a before/after
picture from the model. Measured on 20 cave levels before the change: at sight 4, 5.7 % of the
hexes in range went from seen to hidden and 1.5 % from hidden to seen; at sight 6, 6.8 % and
1.9 %. Unproven: the cave was checked against the model only by reading its disassembly (no
emulator run, per the testing rule); a launch to the main menu passed.

**Fog is a per-hex counter** (`[field+0x1A]`): each observer adds 1 over what it sees and later
subtracts 1 over the same area. The full rebuild (`uv_hook`) zeroes every counter and re-adds
every live observer; it runs on new turn, seat change, Flood/Restore, war/peace changes and Mantle
of Gloom moves. The map broadcast reaches an army only through its map figure (`TArmyHS`), so a
battle's combat-party armies need their own pass (`nohs`, v7 2026-10-31); before v7 a rebuild
mid-battle left each party's sight subtracted twice (`02-abilities-modded.md`, Mantle of Gloom).

**v6 sight snapshot (2026-10-04).** Before v6 the add and the subtract each ran the sight check
against the terrain of their own moment, so an Earth/Rock edit in between left counters too high
(stuck visible) or wrapped below zero. The editor has no new turn, so painting Earth/Rock left hexes
permanently inverted. It also made signs and towers unselectable: vanilla `TStructure.CanSelect`
`@0x5575E994` refuses a structure while fog is on and all its hexes count 0. Owner ruling
2026-10-04: that rule stays, in the editor too; only the counters are fixed.
- Fog add/subtract read bit `0x80` of `[field+0x1B]`, a snapshot of "Earth/Rock" that only the
  rebuild writes. Between rebuilds every subtract sees what its add saw.
- Exploration reads live terrain, unchanged, so multiplayer exploration is as before v6.
- Tactical combat no longer explores through these fills: `build_tactical_los.py` replaces both
  `ExploreArea` calls in `AoWTCPCK.dpl`, so neither this filter nor the sight+2 hand edit
  (`0x557721BE`) reaches a combat map. Re-tune combat sight in that script.
- `TriggerTerrainChangedEvent` (every terrain change, editor brush included, plus every
  map-changed notification) marks the map; before the next frame, `DrawDynamicScene` scans the
  fields and rebuilds only if some hex's Earth/Rock status no longer matches its snapshot.
- Old maps and saves have no snapshot, so any map holding Earth/Rock rebuilds on the first frame
  after load, which also replaces counters corrupted before v6. A pre-v6 map whose bad counters
  sit on a map with no Earth/Rock left keeps them until a game's seat change.
- Unproven: the rebuild runs inside the draw path, before the inherited draw; the worst case
  expected is one frame drawn against a half-invalidated scene.
- Vanilla `TAoWBorderHexagon.UpdateMapField` zeroes bits 12–31 of `[field+0x18]` on border hexes,
  fog counter included; a later subtract there wraps to 255. Not touched.

## Earth/Rock brush on surface Water/Ice replaces the water hexagon

`build_isohex_replace.py` (HSEPack.dpl), applied 2026-10-04. Painting Rock on surface water crashed
the editor in `TAoWWaterHexagon.Show` (`0x5579AF2D`, read of an invalid image pointer). Caught with
`veh_capture.py`: the water hexagon carried the Rock wall resource. Earth/Rock brushes place through
`TIsometricHexagonResource.PlaceResourceUser` (`0x55619BF8`), which re-skins any isometric hexagon
already on the field; `TAoWWaterHexagon` is one (lower isometric). Vanilla offered Earth/Rock only
underground, where no water hexagon exists; the cross-level palette (`build_deved_terrainpal.py`)
exposed it. The hook at `0x55619C30` re-skins only when the hexagon's `ClassID` equals the
resource's `ResourceUserClassID`; anything else goes down the create path, whose
`TAbstractHexagon.PlaceHX` destroys the old hexagon first, as Grass over water always did. Water/Ice
painted over Earth/Rock now replaces as well instead of re-skinning the wall.

## Firmament Sky over the Surface — parallax, 2026-10-15, replaced 2026-11-19

`build_sky_parallax.py` showed a hazed 0.6-size wrapping image of the Surface through Firmament Sky at 1/4 scroll speed. AoWx 1.37.433 took the machinery over and `build_aowx_sky_render.py` replaced this script in place (Chasm & Sky §9, which keeps the reusable facts). Withdrawn by the owner the same day it was built: 1/2 size; corners pinned to the screen with a straight crop; edges meeting the Firmament border at the view limits. ⚠ The first haze build chained its mixes as masked halvings over a haze stored in 5 bits and tinted the Surface teal on the RGB555 screen: mix every layer in one step at 5 bits per channel.

## Cloud mosaic Sky — trial, reverted 2026-10-15

`build_sky_mosaic.py` (AoWEPACK.dpl + Release.hss). Reverted the same day: the owner did not like it as terrain and may reuse it later as an overlay; `--undo` restored both files to their earlier hashes, so the starry Sky is live. The owner's 64 tiles in
`Graphic_resources/mosaic_8x8` (`sky_c<C>_r<R>.png`) form one seamless picture when hex (hx, hy)
shows tile C = hx mod 8, R = hy mod 8; it repeats every 8 hexes. `GetRndResource` cannot place by
position, so the script reuses the animated trial's dynamic-pass overlay below with the frame
choice replaced by `(hy&7)*8 + (hx&7)`; the 8 Sky tiles in `Release.hss` become `c0_r0`, the
pixel the overlay keys on. Graded to the game's palette (owner, same day): the terrain art is
16-bit, so the target is the vanilla hex tiles' colours — cloud luminance (contrast ×1.3) looked
up in a ramp of vanilla Water/Ice/cave ice/Coast/Snow colours, giving Ice-blue shadows and Snow's
lavender-white highlights. Snapping pixels to colours that occur in vanilla terrain posterises:
only ~25–40 exist in this range. Live, the owner found it too blurry: fine detail (luminance sd
after removing a σ1 blur) was 0.5 against vanilla Water 3.4, Ice 5, Snow 8.4, Grass 16. Now an
unsharp mask ×2.5 runs over the whole picture as one wrapping 256×256 canvas (per tile it drew
faint hex outlines), plus the high-pass of a vanilla Snow tile at sd 6. Grain alone read as noise
over blur. Then made to drift left to right like the old trial (owner, same day): the graded picture is stored once as the periodic 256×256 canvas, and hex pixel (x, y) shows `canvas[(wy+y)&255][(wx+x−s)&255]` with s = (tick ms / 100) mod 256 — 1 px per 100 ms, a 25.6 s loop; overlapping hexes sample the same world pixel, so no seams at any drift. Not yet driven live. Temporary by the owner's choice: the starry Sky is kept, and `--undo`
restores both files byte for byte (round-trip checked). Mutually exclusive with
`build_sky_anim.py` (same hook, slot, tiles). The water dissolves and cliff curtains
(`build_skychasm_edges.py`) still blend toward the starry tile.
Unproven: whether AoWz.exe redraws the dynamic layer each frame (if not, Sky shows one still tile everywhere).

## Animated cloud Sky — trial, reverted 2026-10-05

`build_sky_anim.py` (AoWEPACK.dpl + Release.hss). Worked live in AoWzEd; the owner reverted it
because the cloud art did not fit the game's style (`--undo` restored both files to their exact
earlier hashes). Land hexagons cannot animate, so the trial drew the frames over Sky hexes from
`TAoWHSMap.DrawDynamicScene` (hook at the entry `0x55778A60`), replacing only pixels that still held
the static tile's frame 0, so curtains, fades, bridges and pads stayed. Reusable facts:
- The editor copies the whole static scene to the back buffer every frame before the dynamic
  draw, so a dynamic-pass overlay needs no dirty-rect bookkeeping.
- AoWzEd's surface is **RGB555** (`0x55509310`); RLE16 tiles are remapped from 565 by
  `((p>>1)&0xFFE0)|(p&0x1F)`, +`0x400` on a transparent-colour collision (ILPACK `0x55210A68`).
- Surface descriptor: `+0x0C` pitch, `+0x10..+0x1C` clip, `+0x20` pixels, `+0x28` format.
- Untested in AoWz.exe: whether the game's view redraws the dynamic layer every frame.

## Open items

- **Sandworm's numeric unit-type id** — not derivable from the DLL. Read `[[unit+0x40]+0x18]`
  (GFX-resource index) off a placed Sandworm, or the editor's unit list, before building the
  exact-id variant.
- **Raise Terrain underground: does the overlay-non-zero gate actually block casting on a Dirt
  floor hex?** `ValidTargetMapF`/`ValidTargetSelectionMapF` both require `field+0x15 != 0` on top of
  rejecting terrain 0/6/A/D. A third-party modder's unpatched install passed this, but that is his
  install's data, not a byte fact about this one — **first thing to check** if underground casting
  refuses with no visible reason.
- **Chasm/Sky in existing maps.** Scanned 2026-11-19: several AoWHeaven community maps in `1Scenario/`
  (The City, Grand Bazaar of Hakkari, Mind-Forges of Phrapilad, Three Kingdoms, Fields of Khaldir, …)
  carry 1–148 hexes of the old uWasteland hexagons on the Surface, which Ziggurat draws and moves as
  Chasm (flying only). No `0xE` outside the owner's own Laboratory maps.
- **Chasm/Sky: transport/boarding regressions near ex-Coast hexes** — unverified, check in-game.
  (Their combat maps: §"Chasm & Sky" step 11.)
- **Ice Storm's gate now takes effect 25% of the time** (`build_icestorm_gate25.py`, 2026-09-25):
  a centre hex gets four procs (68% chance of at least one change), an edge hex one (25%). Only the
  mechanism and the old 50% value are in-game confirmed. Check it still reads as an ice storm.
- **Movement predictor v4** — the test plan above has never been run once, on any version.

## Failed approaches — do not retry

- **Chasm/Sky tile art v1** (max-pool the source by `shrink=2`, grade per pixel) — rejected as "too
  high-frequency": packs ~33 stars per hex and flattens the artwork's sparkles into 2×2 blocks.
  Superseded by v2's two-pipeline approach.
- **Chasm/Sky cliff transitions v1** (point Sky/Chasm at the `0xB6` underground-wasteland block) —
  that is the *soft blend*, not the CaveWater cliff (`0xA0`); confirmed wrong by the user's
  screenshot. Superseded by remapping the working terrain values to CaveWater in the rule table.
- **Raise Terrain lava-dirt: calling the AoW-level `ChangeTerrain` wrapper (map VMT `+0xD0`) from
  inside the frame-9 render callback** — trips "Invalid AoWHSMap.Random use". The follow-up attempt
  to dodge it by calling the *wrong* low-level HSEngine function corrupted the stack (mismatched arg
  count): "Exception during AoWHSMap.NewFrame", no change. Fixed by calling the *correct*
  lower-level `ChangeTerrainEx` (unguarded raw RNG) with the right argument count.
- **Elemental terrain heal via `ExecuteDamageRole`** — would import a to-hit roll and a Defence
  dependency into what should be an unconditional heal; built instead as a plain `SetHitPoints`
  write. Same trap as Fire Heals Fire Units v1, avoided instead of un-made.
- **Fire Heals Fire Units v1's heal magnitude** (replicate `ExecuteDamageRole`'s non-immune branch
  including its to-hit roll, then negate) — silently rolled the heal to hit against the healed
  unit's own Defence, so a Defence buff made its healing *worse*. Superseded by v2.
- **Movement predictor: a UI-only fix** (hooking the X-marker call inside `ShowMovePaths`, prior
  session) — built on the false belief that execution was correct and only the display was wrong.
  It is not: `TMoveArmyTE.Setup` truncates the *executed* path with the same pessimistic math before
  movement starts. Do not re-derive "only the UI needs fixing" for this feature.
- **`map.VMT[0xd4]` mis-identified as `UpdateStaticScene`/a thin wrapper** — sibling map-class
  vtables (`0x5570e8xx`, `0x5590d5xx`) share method addresses at a glance; the strategic map's
  vtable base is `0x5590d4b8`, confirmed by the EarthWall (`+0xD0`) vs Path (`+0xD4`) call sites.
- **Path outer-ring: mutable scratch inside the CODE-section cave** — AoWEPACK's CODE is read-only
  at runtime; the write faulted. Moved to BSS slack.
- **Raise Terrain "always places a grass mountain"** — an unverified inference from the
  terrain-blind resource-selection loop; a user in-game test of vanilla proved mountains already
  match their terrain. The speculative fix (`build_raiseterrain_mtn.py`) was never applied, and its
  target cave address has since been claimed by Ice Storm's skip gate anyway.
