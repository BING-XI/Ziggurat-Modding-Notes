#!/usr/bin/env python3
r"""
AoW1 mod -- strategic-map terrain LOS blocking + fog-refcount rebuild on terrain change
            + Mantle of Gloom (v4, 2026-09-26): enemy Trail of Darkness armies thicken the fog.
            + sight snapshot (v6, 2026-10-04): terrain edits can no longer unbalance fog counts.
            + combat parties in the rebuild (v7, 2026-10-31): a battle no longer corrupts fog.
            + the straight line (v8, 2026-11-27): sight follows the straight line, as in battle.

Terrain 7 (Earth) and 8 (Rock) block strategic line of sight. Every area fill in
TAoWMapLevel (fog on, fog off, explore, unfog+explore) is filtered per hex: a hex is only
fogged/unfogged/explored if the straight line from the walk centre to it crosses no blocking
terrain. Both endpoints are excluded, so the first blocking hex itself stays visible.

================================================================================
PART 1 -- the LOS filter (four fill hooks + one shared cave)
================================================================================
All four fills iterate hexes with HSEngine.InitHNWalk/WalkToNextHN (ring spiral); walk
state at [ebp-0x24] in every fill:  +0x10/+0x14 current x,y ([ebp-0x14]/[ebp-0x10]),
+0x18/+0x1C centre x,y ([ebp-0x0C]/[ebp-0x08]).  ebx = TAoWMapLevel in all four.

Hooked immediately after the field pointer is computed; on "blocked" the hook jumps to
that fill's WalkToNextHN tail, so the walk still advances and ONLY the mutation is
skipped:

  fill                       hook VA      displaced bytes          resume       skip->tail
  FogArea                    0x55771F36   8A501A80FA01 (6)         0x55771F3C   0x55771F48
  UnFogArea                  0x55771FA6   8A501A84D2   (5)         0x55771FAB   0x55771FB7
  UnFogExploreArea           0x5577204D   807E1A00750B (6)         53/5E split  0x557720B6
  ExploreArea                0x55772170   0FBE7D0C8BD7 (6)         0x55772176   0x557721B6

SYMMETRY (correctness-critical): FogArea and UnFogArea stubs call the SAME los_core
entry -- fog is a refcount at [field+0x1A]; any asymmetry corrupts it permanently.
Asserted at build time, every run.

los_core (v8, 2026-11-27, owner's approval after the model's before/after picture): the
straight line between the two hex centres, as battle sight's `los` in build_tactical_los.py
(2026-11-26). Grid is odd-q offset, parity on x. In axial coordinates (q = x, r = y -
(x - (x & 1)) / 2) step i of N (the hex distance) is the point c + (t - c) i / N, nudged by
s (1, 2, -3) / 8N and rounded to the nearest hex: cube rounding in integers, numerators
over T = 8N (`lround`, `point`). Step N is the target itself. The hex is visible if the line
nudged one way (s = 1) or the other (s = -1) is clear. The nudge breaks every rounding tie,
so each line is an adjacent chain of N - 1 intermediates (a shortest path) and the set of
the two lines is the same both ways; at distance 2 "through a vertex" the two nudges take
the two common neighbours (the watch-tower case: either clear is enough). The line is a
pure function of centre and target, so fog-on and fog-off agree and refcount symmetry
holds. Intermediate hexes with terrain [field+0x14] in {7,8} (fog: the snapshot bit, v6)
=> blocked. Off-map intermediates are skipped (non-blocking). A distance over STEP_CAP
(64) fails open (visible). Returns ZF=1 blocked / ZF=0 clear; preserves all registers
(pushad).
Before v8 two greedy walks with opposite tie-breaks (the two extreme shortest paths) were
tested and either counted. Even the closer one strays from the line by up to distance/4,
so a lone Earth/Rock hex off the grid's six lines hid nothing, and the view through a gap
ran in straight columns. Measured on 20 cave levels (150 random armies each): at sight 4,
5.7 % of the hexes in range went from seen to hidden and 1.5 % from hidden to seen; at
sight 6, 6.8 % and 1.9 %.

⚠ ExploreArea hosts a HAND EDIT at 0x557721BE (E8 7D B4 09 00 90 -> hand cave
0x5580D640, explore = sight+2, no owning script). Our hook at 0x55772170 does not touch
it; verify/apply/undo all byte-check it and refuse to run if it is missing.

================================================================================
PART 2 -- the rebuild path (terrain changes desync fog refcounts)
================================================================================
Observers (TArmy +0x17, TPlayerStructure +0x38, TReflectingPool +0x38, TWatcherHS +0x0D
-- the complete caller set of TAbstractAoWHSMap.FogArea/UnFogArea) cache their unfog
radius and later fog-off with CURRENT terrain. If terrain changed in between, the
subtraction no longer matches the recorded addition -> permanent refcount leak.

⚠ FAILED APPROACH -- DO NOT RE-TRY: v1 repointed TAoWHSMap VMT+0x94 (@0x5570E908,
"TriggerTerrainChangedEvent") to a cave that set PENDING and called UpdateVisibility,
on the theory that the slot is a terrain-change funnel. It is NOT: slot +0x94 is the
generic map-changed/redraw notification, invoked by TAbstractAoWHSMap.MapChanged
(@0x5577251C, `call [vmt+0x94]` @0x55772538), which is called per level by
InvalidateMap (@0x557725C0) -- and UpdateVisibility itself ends with `call
InvalidateMap` (@0x5577844D). MapChangedRad (@0x55772544) is likewise called by the
Fog/UnFog/Explore AREA wrappers on every fill. Result: UpdateVisibility -> InvalidateMap
-> slot -> cave -> UpdateVisibility, unbounded recursion. Measured live 2026-08-21
(hang_stack + ESP scan of frozen AoWDevEd): repeating frames 0x55778452 (ret after
InvalidateMap) / 0x557725FA (MapChanged loop) / 0x5577253E (ret after `call [vmt+0x94]`)
/ 0x558203F1 (v1 cave_tc ret after its UpdateVisibility call). Froze the editor on map
open and the game on the first unit move (fill -> area wrapper -> MapChangedRad -> slot).
There is NO terrain-change-only notification in AoWEPACK; the byte writer is
HSEngine.TMapField.UpdateTerrainType over in HSEPack.dpl.

v2 trigger (this script): the VMT slot stays VANILLA. Instead, four vanilla
`call InvalidateMap` sites are retargeted to cave `trig`, which calls InvalidateMap,
sets PENDING and calls TAoWHSMap.UpdateVisibility (@0x55778408; eax = the map at every
site, live-verified):
  TTurnPlayerControl.NewTurn          0x55756A27   (per turn -- the standing heal)
  TTurnPlayerControl.SetSeatedPlayer  0x55756D3C   (game load / every seat change)
  TFloodControl.Flood                 0x557F15BE   (mass terrain change: immediate heal)
  TFloodControl.Restore               0x557F1851   (mass terrain change: immediate heal)
No recursion: with the slot vanilla, UpdateVisibility's own InvalidateMap call and the
fills' MapChangedRad path are vanilla-equivalent. Before v6 a mid-turn terrain change
(and every editor brush stroke) could unbalance the counts until the next trigger; the
editor has no NewTurn, so there the damage was permanent. v6 (PART 4) closes both.
If visibility is locked ([map+0x1F4]) UpdateVisibility defers and re-fires at unlock;
PENDING waits for the first unlocked run.

uv_hook (@0x5577841E in UpdateVisibility, after both early-out gates): when PENDING:
  1. FLAG=1; broadcast msg 0x20020008 -- each observer's hooked UpdateUnfog entry sees
     FLAG and just zeroes its cached radius byte and returns (no fog math). TArmy's
     MsgProc gate `[map+0xA5]==0xFF -> skip UpdateUnfog` (@0x5578F92D) is bypassed while
     FLAG is set so army caches are zeroed even seatless (AI turns in hotseat).
  2. FLAG=0.
  3. ResetFog (@0x557721D4, zero callers in vanilla) on every map level -- all fog
     counts to 0. (Explored bits untouched -- explored is monotone by design.)
  4. fall through into the original UpdateVisibility broadcast: every observer sees
     cache 0, skips fog-off, re-unfogs fresh through the LOS-filtered fills.
Invariant after: count == sum of live contributions, all recorded under current terrain.

Serialization (measured): TAoWMapField.ReadWrite serializes the whole dword at
[field+0x18] (explored bits + fog count), so fog counts DO live in saves. Covered by
trig_seat: loading a game runs TTurnPlayerControl.SetSeatedPlayer, whose retargeted
call fires a full rebuild, so pre-patch saves self-heal on load.

Observer entry hooks (jmp-style; FLAG path zeroes the cache byte and rets):
  TArmy.UpdateUnfog            0x5578E228  5356578BF8      (5)  cache +0x17  resume 0x5578E22D
  TPlayerStructure.UpdateUnfog 0x55761228  5356575583C4F8  (7)  cache +0x38  resume 0x5576122F
  TReflectingPool.UpdateUnfog  0x557D50FC  5356575583C4F8  (7)  cache +0x38  resume 0x557D5103
  TWatcherHS.UpdateUnfog       0x5579FCB4  5356578BF8      (5)  cache +0x0D  resume 0x5579FCB9
  TArmy.MsgProc 0xA5-gate      0x5578F92D  80B8A5000000FF  (7)  call-style, returns flags
  UpdateVisibility             0x5577841E  8BC3E847A0FFFF  (7)  jmp-style wipe hook
  4x trig sites (above)        E8 rel32 retarget only (5) -- no displaced code, no reloc

Known gap (accepted): during a hotseat AI turn with no seated player ([map+0xA5]==0xFF)
step 4's army re-unfog is vanilla-gated off, so the spectator display goes dark until
the next seat change (0x20020006 re-unfogs from the clean zero state). Counts stay
correct throughout; single-player keeps the human seated during AI turns.

================================================================================
PART 3 -- Mantle of Gloom (v4, 2026-09-26, APPLIED, UNTESTED)
================================================================================
Every hex within GLOOM_R (6) of an army that (a) is at war with the LOCAL SEATED player
(owner's GetDiplomaticRelation(seated) == 1, the vanilla trail's own test) and (b) holds a
unit answering GetAbilityEnabled(0x1A Trail of Darkness) costs 2 sight instead of 1.
los_core charges each line 1 per step plus 1 per gloom hex stepped onto (target included,
observer's own hex not); a terrain-clear line whose cost exceeds the fill radius [ebp+8]
is "gloom-hidden". los_core now answers ZF=1 terrain-blocked / CF=1 gloom-hidden / neither
visible. Cost is measured along the two nudged straight lines (v8; before, the two walks),
never a detour around the aura.

  FOG honours gloom: stub_fog and stub_unfog skip on ZF or CF (same flags, same skip);
  stub_ue does the unfog half only when visible, the explore half whenever terrain-clear.
  EXPLORATION ignores gloom (stub_ex branches on ZF only). Reason: explored bits are per
  player and computed on every machine, while the gloom list is relative to the local
  seat -- gloomed exploration would diverge between multiplayer peers. Fog is already
  per-seat display state in vanilla, so gloom there is as safe as vanilla's own fog.

Source list (BSS, runtime only): G_CNT 0x558FAD40, G_OVF 0x558FAD44, G_INUV 0x558FAD45,
G_ENT 0x558FAD50 = 32 x {army ptr, TAoWMapLevel ptr, cube x (word), cube z (word)}, ends
0x558FAED0. SYMMETRY: the list is written ONLY inside the rebuild's zeroing pass
(stub_army, FLAG set: `qualify` the army, append), after uv_hook has cleared it and
before ResetFog + the fresh re-unfog. Between rebuilds it is constant, so every fog-off
filters through the same gloom as its fog-on. Overflow (> 32 sources) sets G_OVF and
ignores the extras. Exploration during the zeroing pass sees a partial list -- harmless,
exploration never reads gloom.

Following a moving unit: stub_army's normal path (FLAG clear) re-qualifies the army on
every TArmy.UpdateUnfog (TArmy.Update, SetPlayer, PlaceOnMap, the 0x20020006/8
broadcasts). If its source status, level or position differs from its recorded entry
(or it newly qualifies and the list has room) it sets PEND and calls UpdateVisibility --
a full rebuild per step of an enemy Trail of Darkness army. Guards: never while PEND is
already set (a locked UpdateVisibility defers to UnLockUpdateVisibility), never while
G_INUV is set -- uv_hook sets it at the top of UpdateVisibility's body and `uv_end`
(retargeted closing `call InvalidateMap` @0x5577844D) clears it, so no rebuild can start
inside another. Vanilla UpdateUnfog only compares radius with its cache, so an outer
broadcast that resumes after a nested rebuild finds every cache current and does nothing.
A destroyed army's entry lingers until the next rebuild (dangling pointer is compared,
never dereferenced). `trig_dipl` retargets SetDiplomaticRelation's `call UpdateVisibility`
(@0x5575433E) through `trig_uv` (PEND=1) so war/peace changes re-qualify everyone.

TRUE SEEING PIERCES THE GLOOM (v5, 2026-09-26, APPLIED, UNTESTED). Owner ruling: an observer
army holding a True Seeing (0x29) unit ignores the gloom surcharge out to its TRUE range, the
high nibble of [army+0x29] (= the holder's own sight; every non-holder's TrueVisionRange is 1).
Beyond that range the army's wider sight is gloomed as before; Earth/Rock still block.
  los_core: a terrain-clear line is visible if cost <= radius OR steps (N) <= true range.
  The fill does not know its observer, so the true range comes from a second BSS list,
  T_ENT 0x558FAC20 = 28 x {TAoWMapLevel ptr, x | y<<8 | radius<<16 | true range<<24}, T_CNT
  0x558FAC10, T_OVF 0x558FAC14, looked up by the fill's own (level, centre, radius) -- `tslook`.
  SYMMETRY: the list is written only in the rebuild's zeroing pass (stub_army rec -> `tsrec`)
  and cleared by uv_hook with the gloom list, so between rebuilds a (level, centre, radius)
  always gets the same answer and fog-off matches its fog-on. Observer = TArmy.UpdateUnfog's
  own test (own army, or owner allied (relation 2) to the seated player) -- `tsqual`.
  Following changes: stub_army's normal path calls `tscheck` when the gloom check wants no
  rebuild. While any gloom source sits on the army's level within radius + GLOOM_R (a sight
  line never leaves `radius` of its centre, so farther away the answer cannot change what is
  seen), it compares the list's answer for the army's current key with the range it holds now
  and requests a rebuild on a mismatch -- moving, gaining or losing True Seeing, radius change.
  A full list (T_OVF) suppresses the "missing entry" rebuild, so overflow cannot loop.
  Cost: a rebuild per step of a friendly True Seeing army moving within reach of the gloom.
  Cave 2 0x5584F480..0x5584F77F (EXCLUSIVE, asserted zero-or-ours): tsqual, tslook, tsrec,
  tscheck. Cave 1 grew by the lookup in los_core, the walkclear test, stub_army's tsck/tsr.

================================================================================
PART 4 -- the sight snapshot (v6, 2026-10-04, APPLIED, UNTESTED)
================================================================================
Bug (owner report, editor with Fog of War on): painting Earth/Rock left hexes permanently
inverted, and signs and towers became unselectable (TStructure.CanSelect @0x5575E994 refuses
a structure while fog is on and its cached hidden byte +0x2C is set; that byte follows the
fog counts of its hexes). Cause: an observer's fog-on and its later fog-off each ran LOS
against the terrain of their own moment, so an Earth/Rock edit between them unbalanced
[field+0x1A]. Owner ruling: fogged structures stay unselectable in the editor (vanilla);
only the counts are fixed.

  Snapshot bit: [field+0x1B] & 0x80 (dword bit 31 of [field+0x18]; engine flags reach bit
  27, every vanilla writer ORs into the dword or masks only bits 12..15; the one exception,
  TAoWBorderHexagon.UpdateMapField's `and 0xFFFFF000`, also zeroes the fog count there).
  1 = this hex was Earth/Rock when the last rebuild ran. Written ONLY by `snapreset`, which
  uv_hook's wipe now calls in place of ResetFog (snapshot every field, then ResetFog).
  Serialized with the dword, so a saved map/game carries snapshot and counts that match.

  los_core has two entries. a_los (FOG: FogArea, UnFogArea, UnFogExploreArea's unfog half)
  tests the snapshot bit; a_live (EXPLORATION: ExploreArea, UnFogExploreArea's explore half)
  tests the live terrain byte as before, so explored bits are unchanged from v5. Mode lives
  in the frame at [esp+0x3C]. Between rebuilds the fog answer is a pure function of the
  snapshot, so every fog-off matches its fog-on whatever the terrain did.
  stub_ue: fog-visible + live-clear -> vanilla path; fog-visible + live-blocked -> unfog
  only (vanilla's count lines, replayed in the stub); fog-hidden + live-clear -> explore
  only; both blocked -> skip.

  Refresh: `tc_mark` (call retarget @0x557724FB, TriggerTerrainChangedEvent's inherited
  call) sets G_CHK 0x558FAD46. Every terrain change reaches it -- the editor brush via
  TMapObject.PlaceOnMap -> TerrainChangedRad, spells via ChangeTerrain/Ex -- and so does
  every map-changed notification, so it only marks. `dds` (call retarget @0x55778A6A,
  TAoWHSMap.DrawDynamicScene's inherited draw) runs before each frame: when G_CHK is set,
  this is the live map and no rebuild is running (G_INUV), it clears G_CHK and `scan`s every
  level; any field whose snapshot bit disagrees with its terrain -> PEND=1 + UpdateVisibility.
  The rebuild's own fills set G_CHK again, so the next frame scans once more and finds
  nothing. A scan costs one pass over the fields (byte compare each); it runs only on frames
  after a map change, and a rebuild only when an Earth/Rock hex actually appeared or vanished.
  Flood/Restore write terrain raw and keep their own trig sites.

  Old maps and saves carry bit 0 everywhere: the first frame after load scans, finds every
  Earth/Rock hex unsnapshotted and rebuilds.
  Unproven: a rebuild runs inside the drawing path (before the inherited draw); a frame
  drawn with half-invalidated static scene would show for one frame only.
  Cave 3 0x55852000..0x558521FF (EXCLUSIVE, asserted zero-or-ours): snapreset, scan, dds,
  tc_mark (265 B).
  ⚠ FORWARD HAZARD (2026-11-19): build_aowx_sky_edges.py retargets the dds call at 0x55778A6A to
  its `pass2`, which calls dds at 0x558520A0 and then the Sky renderer's water pass.  Undo it
  before re-running or undoing this script (dds reports FOREIGN), and keep dds at 0x558520A0 or
  re-apply it after.
  ⚠ FORWARD HAZARD (2026-11-26): build_sky_waterfalls.py points that call back at dds (AoWx's water
  pass off); undo it before build_aowx_sky_edges.py, and keep dds at 0x558520A0.

================================================================================
PART 5 -- combat parties in the rebuild (v7, 2026-10-31)
================================================================================
Bug (owner report, world map, PBEM): after the owner's army killed an enemy Lady of Pain with
Mantle of Gloom, the fog around the battle was left in blotches -- own units stood in fog and
could not be selected, hexes further out were clear, and later moves fogged the hex a unit
stood on and cleared the one it left.

Cause: a battle moves its units into combat parties. TCombatPartyList.CreateParty @0x55728684
gives each party a fresh TArmy at [party+8] (SetXYL to the party's hex, SetPlayer,
TArmy.Activate), and TCombatUnit.SetParty @0x55725094 reparents the strategic unit into it. That
army is a fog observer (cache +0x17; TCombatParty.Destroy -> TArmy.Deactivate @0x5578D364 fogs off
with the cache), but no map broadcast reaches it: only TArmyHS.MsgProc @0x55791BEC forwards to a
TArmy, TPlayer.MsgProc @0x55752F08 does not forward its army list [+0x28], and TCombatParty runs
TEObject.MsgProc, which handles message 1 only. A rebuild during a battle therefore wiped the
party's counts while its cache kept the radius, and Deactivate subtracted them again: every hex
the party saw lost 1 -- count 1 -> 0 (own units fogged; TArmyHS.CanSelect refuses), 0 -> 0xFF
(seen, and the next unit to arrive takes it to 0). FogArea does not clamp at 0.
Vanilla never rebuilds mid-battle. Mantle of Gloom does: the enemy party army holding the Mantle
unit qualifies as a source, the zeroing pass could never record it, so each UpdateUnfog of that
army (every unit change in it) requested another rebuild; the unit leaving its strategic army
requests one as well. A war/peace change or True Seeing near gloom mid-battle did the same.

Fix: `nohs` (cave 1) calls TArmy.UpdateUnfog on every active army in every player's TArmyList
([player+0x28]; items [[list+8]+4], count [[list+8]+8]) whose [army+0x20] is nil. TArmyHS.Activate
@0x55790CF0 stores the TArmyHS there (the data half of the army's OnUpdate method pointer), so
these are exactly the armies the broadcast misses. uv_hook runs nohs after the zero-cache
broadcast (FLAG set: stub_army records the army as a gloom source or True Seeing observer and
zeroes its cache) and again after ResetFog (FLAG clear, G_INUV set: the vanilla body unfogs it).
The enemy party army is now recorded, so its rebuild requests stop after the first. Armies a
TArmyHS carries stay with the broadcast: one taken off the map (RemoveFromMap -> TurnUnFogOff,
XYL kept) must not be unfogged at its old hex. Exploration-site defenders and dungeon prisoners
are TArmies without a TArmyHS too; SetXYL's only callers are CreateParty and TArmyHS
PlaceOnMap/Activate, so they stay off the map and neither unfog nor qualify.
Saves: fog counts are saved, but a load rebuilds (trig_seat) and so does every new turn, so a
corrupted view clears by itself.
Unproven: no battle has been fought on v7; --emulate runs uv_hook and nohs under unicorn.

Trail of Darkness itself: ExecuteTrailOfDarkness's ring bound `cmp dword [esp+0x14], N`
@0x5578016C is TRAIL_R = 6 (vanilla 1; an unowned hand edit had made it 5 -- --undo
restores the 5).

Engine: GetPlayers 0x557544D0, GetDiplomaticRelation 0x55750A10 (1 = war, per the AI's
attack-target mask), unit VMT +0x148 GetAbilityEnabled, army +0x08 unit list (count
[+8], items [+4]), +0x10 bit0 active, +0x12 owner, +0x13/14/15 x/y/level (0xFF = off map),
+0x17 fog cache; map +0xA5 seated player, +0x140 player list, +0x10 level container.

The strategic AI reads no fog at all (no TAI* function calls VisibleForPlayer, Visible,
Watching, GetExplored or FoggedForPlayer, nor reads [field+0x1A]), so gloom -- like
Earth/Rock -- hides enemy AI units from a human, never a human's units from the AI.

.reloc: measured -- none of the displaced code runs carries a reloc entry; the VMT slot
does (kept valid: we only change the dword value, same-image VA). Re-verified on every
apply/undo.

Cave: 0x55820000..0x55820800 (CODE, file-backed, measured zero; above every claimed
zone -- vision9/marksmanship8 reserve ends at 0x55820000, statdouble marker 0x55818000).
Mutable state: BSS page slack FLAG=0x558FAA00, PENDING=0x558FAA01 (runtime-only, zero at
load, no file backing -- nothing written for them). Position-independent throughout:
call/pop delta for every global; rel32 for every call/jmp.

Backup: AoWEPACK.dpl.pre-losterrain -- taken ONLY when every hook site byte-matches the
original bytes (never minted from a patched state; the undo/re-tune paths take none).
Dry-run by default; --apply / --undo (surgical) / --verify / --dis / --test / --emulate.
Cave 1 runs to 0x558207B8 (1977 of 2048 B). v8 layout: los_fog 0x55820000, los_core
0x55820010 (711 B, the walk's delta table gone); STUBS_VA pins stub_fog at 0x55820310, where
v7 had it, so the v8 re-tune rewrote only 0x55820000..0x558203A1 and no hook site.
"""

import os
import sys
import shutil
import struct
import argparse
from aowepack_patch import write_atomic

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BACKUP_DIR = os.path.join(GAME, "backups")   # rule 2026-09-03: snapshots live here, never the game root
DLL = os.path.join(GAME, "AoWEPACK.dpl")
BAK = os.path.join(BACKUP_DIR, os.path.basename(DLL) + ".pre-losterrain")

VA_BASE = 0x55700C00            # CODE section: file off = VA - VA_BASE
CAVE_VA = 0x55820000
CAVE_LIMIT = 0x800
STUBS_VA = 0x55820310            # v8: stub_fog onwards stay where v7 put them

# ---- tuning ----------------------------------------------------------------
BLOCKING = (7, 8)               # Earth, Rock -- the only blocking terrain ids
STEP_CAP = 64                   # a target farther than this is visible (fail open)
GLOOM = True                    # False: no army ever qualifies -> v3 behaviour, same hooks
GLOOM_R = 6                     # Mantle of Gloom radius around an enemy Trail of Darkness army
TRAIL_R = 6                     # Trail of Darkness un-explore radius (vanilla 1, hand edit 5)
# ----------------------------------------------------------------------------

# mutable state (BSS page slack; runtime-only, no file backing)
FLAG = 0x558FAA00               # 1 while the zero-cache broadcast runs
PEND = 0x558FAA01               # 1 = rebuild requested
# Mantle of Gloom source list -- BSS clear gap 0x558FAC04..0x558FAF1F (FAD00..FAD23 taken)
G_CNT  = 0x558FAD40             # dword: entries recorded by the last rebuild
G_OVF  = 0x558FAD44             # byte: 1 = more sources than G_MAX (extras ignored)
G_INUV = 0x558FAD45             # byte: 1 while UpdateVisibility's body runs
G_ENT  = 0x558FAD50             # G_MAX x 12 B: army ptr, level ptr, cube x (w), cube z (w)
G_MAX  = 32
G_END  = G_ENT + G_MAX * 12     # 0x558FAED0 -- must stay below 0x558FAF20
assert G_END <= 0x558FAF20
# v5 True Seeing list -- same clear gap, below the Town Quake dword at 0x558FAD00
T_CNT  = 0x558FAC10             # dword: entries recorded by the last rebuild
T_OVF  = 0x558FAC14             # byte: 1 = more True Seeing observers than T_MAX
T_ENT  = 0x558FAC20             # T_MAX x 8 B: level ptr, x | y<<8 | radius<<16 | true range<<24
T_MAX  = 28
assert T_ENT + T_MAX * 8 <= 0x558FAD00

# v5 second cave: the True Seeing helpers (the 0x800 reservation above is nearly full and
# 0x55820800 belongs to build_caster_cost.py). EXCLUSIVE, asserted zero-or-ours.
CAVE2_VA = 0x5584F480
CAVE2_LIMIT = 0x300

# v6 third cave: the sight-snapshot helpers. EXCLUSIVE, asserted zero-or-ours.
CAVE3_VA = 0x55852000
CAVE3_LIMIT = 0x200
G_CHK    = 0x558FAD46           # byte: 1 = terrain may have changed since the last scan
SNAP_OFF = 0x1B                 # field byte holding the snapshot bit (bits 24..27 are engine flags)
SNAP_BIT = 0x80                 # 1 = this hex blocked sight when the last rebuild ran

# engine entry points (all AoWEPACK.dpl, live-verified this session)
UPDVIS    = 0x55778408          # TAoWHSMap.UpdateVisibility
ARMYUNF   = 0x5578E228          # TArmy.UpdateUnfog (entry hooked -> stub_army)
LOCKMCE   = 0x5577246C          # TAbstractAoWHSMap.LockMapChangedEvent
INITMSG   = 0x5570347C          # thunk EngineP!Engine.InitMsg
GETLVL    = 0x557020EC          # thunk HSEPack!TMapContainer.GetMapLevel
RESETFOG  = 0x557721D4          # TAoWMapLevel.ResetFog (zero callers in vanilla)
SETFOG    = 0x55771C64          # TAoWMapField.SetFogCount (eax=field, dl=count)
HSTTCE    = 0x5570257C          # thunk HSEPack!THSMap.TriggerTerrainChangedEvent
HSDDS     = 0x55702654          # thunk HSEPack!THSMap.DrawDynamicScene
INVMAP    = 0x557725C0          # TAbstractAoWHSMap.InvalidateMap
GETPLAYERS = 0x557544D0         # TPlayerList.GetPlayers (eax=list, edx=idx -> player|nil)
GETREL    = 0x55750A10          # TPlayerDiplomaticRelations.GetDiplomaticRelation (dl=other)
MAPVAR    = 0x558FA040          # AoWE.AoWHSMap global (read via load delta)
ABIL_TOD  = 0x1A                # Trail of Darkness; unit VMT +0x148 = GetAbilityEnabled
REL_WAR   = 1                   # the relation value the vanilla trail tests
REL_ALLY  = 2                   # the relation TArmy.UpdateUnfog unfogs for (0x5578E27E)
VMT_SLOT  = 0x5570E908          # TAoWHSMap VMT +0x94 -- VANILLA in v2 (v1 repointed it)
VMT_ORIG  = bytes.fromhex("EC247755")           # -> 0x557724EC TriggerTerrainChangedEvent
LEGACY_VMT = bytes.fromhex("D0038255")          # v1 cave_tc @0x558203D0 -- migrated away

# v2 trigger sites: vanilla `call InvalidateMap` (E8 rel32) retargeted to cave `trig`.
TRIG_SITES = [
    ("trig_newturn", 0x55756A27),   # TTurnPlayerControl.NewTurn
    ("trig_seat",    0x55756D3C),   # TTurnPlayerControl.SetSeatedPlayer
    ("trig_flood",   0x557F15BE),   # TFloodControl.Flood
    ("trig_restore", 0x557F1851),   # TFloodControl.Restore
]

# v4 call retargets with their own vanilla targets: (name, site, vanilla target, cave)
CALL_SITES = [
    ("uv_end",    0x5577844D, INVMAP, "uv_end"),    # UpdateVisibility's closing call
    ("trig_dipl", 0x5575433E, UPDVIS, "trig_uv"),   # TPlayerList.SetDiplomaticRelation
    # v6: TAbstractAoWHSMap.TriggerTerrainChangedEvent's inherited call -> mark G_CHK
    ("tc_mark",   0x557724FB, HSTTCE, "tc_mark"),
    # v6: TAoWHSMap.DrawDynamicScene's inherited call -> scan + rebuild before the frame
    ("dds",       0x55778A6A, HSDDS,  "dds"),
]

# v4 raw byte edits: (name, va, pre-script bytes, new bytes)
# ExecuteTrailOfDarkness ring bound `cmp dword [esp+0x14], N`. Vanilla N=1; an unowned
# hand edit made it 5 before this script took the byte over. --undo restores the 5.
RAW_SITES = [
    ("trail_r", 0x5578016C, bytes.fromhex("837C241405"),
     bytes.fromhex("837C2414") + bytes([TRAIL_R])),
]

HAND_EDIT_VA = 0x557721BE
HAND_EDIT    = bytes.fromhex("E87DB4090090")    # call 0x5580D640 ; nop (sight+2 cave)

# The game's ring-walk neighbour deltas, HSEPack @0x5562E250 (dumped this session).
# parity = x & 1. Used by --test only since v8 (the cave no longer walks).
DELTAS_EVEN = [(1, 0), (0, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
DELTAS_ODD  = [(1, 1), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, 0)]

# hook sites: (name, va, original bytes, kind)
# kind: 'jmp' = jmp cave (+nop pad), 'call' = call cave (+nop pad)
SITES = [
    ("fill_fog",     0x55771F36, bytes.fromhex("8A501A80FA01"),   "jmp"),
    ("fill_unfog",   0x55771FA6, bytes.fromhex("8A501A84D2"),     "jmp"),
    ("fill_ue",      0x5577204D, bytes.fromhex("807E1A00750B"),   "jmp"),
    ("fill_ex",      0x55772170, bytes.fromhex("0FBE7D0C8BD7"),   "jmp"),
    ("army_unfog",   0x5578E228, bytes.fromhex("5356578BF8"),     "jmp"),
    ("ps_unfog",     0x55761228, bytes.fromhex("5356575583C4F8"), "jmp"),
    ("pool_unfog",   0x557D50FC, bytes.fromhex("5356575583C4F8"), "jmp"),
    ("watch_unfog",  0x5579FCB4, bytes.fromhex("5356578BF8"),     "jmp"),
    ("army_gate",    0x5578F92D, bytes.fromhex("80B8A5000000FF"), "call"),
    ("uv_hook",      0x5577841E, bytes.fromhex("8BC3E847A0FFFF"), "jmp"),
]


def off(va):
    return va - VA_BASE


def hook_bytes(kind, src, dst, length):
    op = b"\xE9" if kind == "jmp" else b"\xE8"
    b = op + struct.pack("<i", dst - (src + 5))
    return b + b"\x90" * (length - 5)


def is_ours_hook(kind, va, c, length):
    """A hook whose rel32 target lands inside THIS script's exclusive cave
    reservation (a stale layout from an earlier version of this script). Ownership
    of 0x55820000..+0x800 is exclusive -- nothing else may point there. Used only
    to recognise our own previous output for re-tune/undo; the BACKUP gate never
    accepts this (backups are minted from positively-original bytes only)."""
    if kind == "raw":
        return False
    op = 0xE9 if kind == "jmp" else 0xE8
    if len(c) != length or c[0] != op or c[5:] != b"\x90" * (length - 5):
        return False
    tgt = va + 5 + struct.unpack("<i", c[1:5])[0]
    return any(lo <= tgt < lo + n for lo, n in
               ((CAVE_VA, CAVE_LIMIT), (CAVE2_VA, CAVE2_LIMIT), (CAVE3_VA, CAVE3_LIMIT)))


def build():
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    out = {}

    def align(x):
        return (x + 0xF) & ~0xF

    def asm(name, addr, src):
        # this keystone build treats ';' as a syntax error (and can hang on it) --
        # strip end-of-line comments before assembling
        src = "\n".join(ln.split(";")[0] for ln in src.splitlines())
        b = bytes(ks.asm(src, addr)[0])
        out[name] = (addr, b)
        return addr + len(b)

    # ======== CAVE 3 (v6): the sight snapshot ========
    # --- snapreset: eax = TAoWMapLevel. Copies "terrain is Earth/Rock" into every field's
    # snapshot bit, then tail-jumps into ResetFog. Called only from uv_hook's wipe, so the
    # snapshot changes only while every fog count is being rebuilt from zero.
    a3 = CAVE3_VA
    a_snap = a3
    blk_cmp = "\n".join("        cmp  al, %d\n        je   sset" % t for t in BLOCKING)
    nxt3 = asm("snapreset", a3, f"""
        push ebx
        push edi
        push eax
        mov  ebx, eax
        mov  edx, [eax]
        call dword ptr [edx+0x54]       ; field count (as ResetFog)
        mov  ecx, eax
        mov  edi, [ebx+0x2C]            ; first field
        test ecx, ecx
        jle  sdone
    sl:
        and  byte ptr [edi+0x{SNAP_OFF:X}], 0x{0xFF ^ SNAP_BIT:X}
        mov  al, [edi+0x14]
{blk_cmp}
        jmp  snext
    sset:
        or   byte ptr [edi+0x{SNAP_OFF:X}], 0x{SNAP_BIT:X}
    snext:
        add  edi, [ebx+0x28]            ; field stride
        dec  ecx
        jnz  sl
    sdone:
        pop  eax
        pop  edi
        pop  ebx
        jmp  0x{RESETFOG:X}
    """)

    # --- scan: eax = map -> eax = 1 when some field's snapshot bit disagrees with its live
    # terrain on any level, else 0. Preserves ebx/esi/edi/ebp.
    a3 = align(nxt3)
    a_scan = a3
    blk_cmp2 = "\n".join("        cmp  al, %d\n        je   blk" % t for t in BLOCKING)
    nxt3 = asm("scan", a3, f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  ebp, eax
        xor  esi, esi
    lv:
        mov  eax, [ebp+0x10]            ; level container
        test eax, eax
        jz   same
        cmp  esi, [eax+0x14]
        jge  same
        mov  edx, esi
        call 0x{GETLVL:X}
        test eax, eax
        jz   nextlv
        mov  ebx, eax
        mov  edx, [eax]
        call dword ptr [edx+0x54]
        mov  ecx, eax
        mov  edi, [ebx+0x2C]
        test ecx, ecx
        jle  nextlv
    fl:
        mov  al, [edi+0x14]
{blk_cmp2}
        test byte ptr [edi+0x{SNAP_OFF:X}], 0x{SNAP_BIT:X}
        jnz  diff                       ; snapshot blocks, terrain no longer does
        jmp  fn
    blk:
        test byte ptr [edi+0x{SNAP_OFF:X}], 0x{SNAP_BIT:X}
        jz   diff                       ; terrain blocks, snapshot does not
    fn:
        add  edi, [ebx+0x28]
        dec  ecx
        jnz  fl
    nextlv:
        inc  esi
        jmp  lv
    diff:
        mov  eax, 1
        jmp  sout
    same:
        xor  eax, eax
    sout:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """)

    # --- dds: TAoWHSMap.DrawDynamicScene's first call (inherited draw), retargeted. eax =
    # map, edx = surface. When terrain may have changed (G_CHK) and this is the live map,
    # scan; on any snapshot mismatch request a rebuild and run UpdateVisibility now, so the
    # frame about to be drawn already shows the new sight lines. Never inside a rebuild
    # (G_INUV): G_CHK then stays set for the next frame.
    a3 = align(nxt3)
    pop_at = a3 + 6                 # pushad(1) + call(5)
    nxt3 = asm("dds", a3, f"""
        pushad
        call 0x{pop_at:X}
        pop  ebp
        sub  ebp, 0x{pop_at:X}          ; ebp = load delta
        cmp  byte ptr [ebp + 0x{G_CHK:X}], 0
        je   dout
        cmp  byte ptr [ebp + 0x{G_INUV:X}], 0
        jne  dout
        mov  esi, eax
        cmp  esi, [ebp + 0x{MAPVAR:X}]
        jne  dout
        mov  byte ptr [ebp + 0x{G_CHK:X}], 0
        call 0x{a_scan:X}
        test eax, eax
        jz   dout
        mov  byte ptr [ebp + 0x{PEND:X}], 1
        mov  eax, esi
        call 0x{UPDVIS:X}
    dout:
        popad
        jmp  0x{HSDDS:X}
    """)

    # --- tc_mark: TAbstractAoWHSMap.TriggerTerrainChangedEvent's inherited call, retargeted.
    # Every terrain change (editor brush, ChangeTerrain/Ex, object place/remove) reaches it,
    # and so does every map-changed notification -- so it only marks; dds decides.
    a3 = align(nxt3)
    pop_at = a3 + 6                 # push eax(1) + call(5)
    nxt3 = asm("tc_mark", a3, f"""
        push eax
        call 0x{pop_at:X}
        pop  eax
        sub  eax, 0x{pop_at:X}
        mov  byte ptr [eax + 0x{G_CHK:X}], 1
        pop  eax
        jmp  0x{HSTTCE:X}
    """)
    out["_end3"] = nxt3

    # ======== CAVE 2 (v5): True Seeing sees through the Mantle of Gloom ========
    # --- tsqual: eax = army -> eax = TAoWMapLevel (0 = not an observer for the seated
    # player), edx = x | y<<8 | radius<<16 | true range<<24. Observer = the exact test
    # TArmy.UpdateUnfog uses to unfog at all: active, on the map, seated player present,
    # owner == seated or owner's relation to seated == ally. radius / true range are the
    # nibble pair [army+0x29] -- radius is what UpdateUnfog passes to the fills.
    # Preserves ebx/esi/edi/ebp.
    a2 = CAVE2_VA
    a_tsq = a2
    pop_at = a2 + 9                 # 4 x push(1) + call(5)
    nxt2 = asm("tsqual", a2, f"""
        push ebx
        push esi
        push edi
        push ebp
        call 0x{pop_at:X}
        pop  ebp
        sub  ebp, 0x{pop_at:X}          ; ebp = load delta
        mov  ebx, eax
        test byte ptr [ebx+0x10], 1
        jz   tqno
        cmp  byte ptr [ebx+0x13], 0xFF
        je   tqno
        cmp  byte ptr [ebx+0x15], 0xFF
        je   tqno
        mov  esi, [ebp + 0x{MAPVAR:X}]
        test esi, esi
        jz   tqno
        mov  al, [esi+0xA5]             ; seated player
        cmp  al, 0xFF
        je   tqno
        cmp  al, [ebx+0x12]
        je   tqobs                        ; own army
        movsx edx, byte ptr [ebx+0x12]
        mov  eax, [esi+0x140]
        test eax, eax
        jz   tqno
        call 0x{GETPLAYERS:X}
        test eax, eax
        jz   tqno
        mov  eax, [eax+0x40]
        test eax, eax
        jz   tqno
        mov  dl, [esi+0xA5]
        call 0x{GETREL:X}
        cmp  al, {REL_ALLY}
        jne  tqno
    tqobs:
        movsx edx, byte ptr [ebx+0x15]
        mov  eax, [esi+0x10]
        call 0x{GETLVL:X}
        test eax, eax
        jz   tqno
        movzx ecx, byte ptr [ebx+0x29]  ; true range << 4 | radius
        mov  edx, ecx
        and  edx, 0x0F
        shr  ecx, 4
        shl  ecx, 8
        or   ecx, edx
        shl  ecx, 8
        mov  cl, [ebx+0x14]             ; y
        shl  ecx, 8
        mov  cl, [ebx+0x13]             ; x
        mov  edx, ecx
        jmp  tqout
    tqno:
        xor  eax, eax
        xor  edx, edx
    tqout:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """)

    # --- tslook: eax = key (x | y<<8 | radius<<16), ebx = TAoWMapLevel, edx = load delta
    # -> eax = recorded true range | 0x100 when an entry matches, else 0. Clobbers ecx/edx.
    a2 = align(nxt2)
    a_tsl = a2
    nxt2 = asm("tslook", a2, f"""
        push esi
        push edi
        mov  ecx, [edx + 0x{T_CNT:X}]
        cmp  ecx, {T_MAX}
        jbe  l0
        mov  ecx, {T_MAX}
    l0:
        lea  edx, [edx + 0x{T_ENT:X}]
    l1:
        dec  ecx
        js   lno
        cmp  [edx], ebx
        jne  l2
        mov  esi, [edx+4]
        mov  edi, esi
        and  esi, 0xFFFFFF
        cmp  esi, eax
        je   lhit
    l2:
        add  edx, 8
        jmp  l1
    lhit:
        shr  edi, 24
        lea  eax, [edi + 0x100]
        jmp  lout
    lno:
        xor  eax, eax
    lout:
        pop  edi
        pop  esi
        ret
    """)

    # --- tsrec: the rebuild's zeroing pass (FLAG set). ebx = army, ebp = load delta.
    # Records the army if it is an observer holding True Seeing (true range > 1 -- every
    # other unit's TrueVisionRange is 1). Clobbers eax/ecx/edx.
    a2 = align(nxt2)
    a_tsr = a2
    nxt2 = asm("tsrec", a2, f"""
        mov  eax, ebx
        call 0x{a_tsq:X}
        test eax, eax
        jz   rdone
        mov  ecx, edx
        shr  ecx, 24
        cmp  ecx, 1
        jbe  rdone
        mov  ecx, [ebp + 0x{T_CNT:X}]
        cmp  ecx, {T_MAX}
        jb   rstore
        mov  byte ptr [ebp + 0x{T_OVF:X}], 1
        jmp  rdone
    rstore:
        lea  ecx, [ebp + ecx*8 + 0x{T_ENT:X}]
        mov  [ecx], eax
        mov  [ecx+4], edx
        inc  dword ptr [ebp + 0x{T_CNT:X}]
    rdone:
        ret
    """)

    # --- tscheck: stub_army's normal path. ebx = army, ebp = load delta -> eax = 1 when
    # a rebuild is needed because what the list says for this army's (level, hex, radius)
    # is not what it now holds. Only consulted while some gloom source is on this level
    # within radius + GLOOM_R of the army (a sight line never leaves radius of its centre,
    # so outside that the answer cannot change what is seen). Preserves ebx/ebp.
    a2 = align(nxt2)
    a_tsc = a2
    nxt2 = asm("tscheck", a2, f"""
        cmp  dword ptr [ebp + 0x{G_CNT:X}], 0
        je   tzero                      ; no gloom anywhere
        mov  eax, ebx
        call 0x{a_tsq:X}
        test eax, eax
        jz   tzero                      ; not an observer: it fills nothing
        push ebx
        push ebp
        mov  esi, eax                   ; level
        mov  edi, edx                   ; packed
        movzx eax, dl                   ; x
        movzx ecx, dh                   ; y
        mov  edx, eax
        and  edx, 1
        mov  ebx, eax
        sub  ebx, edx
        sar  ebx, 1
        sub  ecx, ebx                   ; ecx = cube z, eax = cube x
        mov  ebx, edi
        shr  ebx, 16
        and  ebx, 0xFF
        add  ebx, {GLOOM_R}
        add  ebx, ebx                   ; 2 x (radius + GLOOM_R)
        mov  edx, [ebp + 0x{G_CNT:X}]
        cmp  edx, {G_MAX}
        jbe  r0
        mov  edx, {G_MAX}
    r0:
        push edx                        ; [esp] = sources left
        lea  ebp, [ebp + 0x{G_ENT:X}]
    rl:
        dec  dword ptr [esp]
        js   rno
        cmp  [ebp+4], esi
        jne  rn
        push eax
        push ecx
        movsx edx, word ptr [ebp+8]
        sub  edx, eax                   ; dx
        movsx eax, word ptr [ebp+10]
        sub  eax, ecx                   ; dz
        lea  ecx, [eax+edx]
        test edx, edx
        jns  ta1
        neg  edx
    ta1:
        test eax, eax
        jns  ta2
        neg  eax
    ta2:
        test ecx, ecx
        jns  ta3
        neg  ecx
    ta3:
        add  eax, edx
        add  eax, ecx                   ; 2 x hex distance
        cmp  eax, ebx
        pop  ecx
        pop  eax
        jbe  ryes
    rn:
        add  ebp, 12
        jmp  rl
    rno:
        pop  edx
        pop  ebp
        pop  ebx
    tzero:
        xor  eax, eax
        ret
    ryes:
        pop  edx
        pop  ebp                        ; load delta again
        mov  eax, edi
        and  eax, 0xFFFFFF              ; key
        mov  ebx, esi
        mov  edx, ebp
        call 0x{a_tsl:X}                ; eax = listed range | 0x100 found
        mov  ecx, edi
        shr  ecx, 24                    ; wanted range
        cmp  ecx, 1
        ja   w1
        xor  ecx, ecx                   ; no True Seeing: wants no entry
    w1:
        movzx edx, al
        cmp  ecx, edx
        je   tsame
        test ecx, ecx
        jz   tneed                      ; lost True Seeing (or moved): stale entry
        test eax, 0x100
        jnz  tneed                      ; listed with a different range
        cmp  byte ptr [ebp + 0x{T_OVF:X}], 0
        jne  tsame                      ; list full: a rebuild could not record it
    tneed:
        mov  eax, 1
        pop  ebx
        ret
    tsame:
        xor  eax, eax
        pop  ebx
        ret
    """)
    out["_end2"] = nxt2

    # ======== CAVE 1 ========
    # --- los_core (v8): the shared per-hex filter. Preserves every register; answers in flags:
    #   ZF=1          terrain-blocked: the straight line is blocked nudged either way
    #   ZF=0, CF=1    gloom-hidden: a nudged line is terrain-clear, but every clear one costs
    #                 more than the fill radius (1 per step, +1 more per Mantle of Gloom hex)
    #   ZF=0, CF=0    visible
    # Reads the fill's frame via ebp (identical layout in all four fills):
    #   [ebp-0x0C]/[ebp-0x08] centre x,y   [ebp-0x14]/[ebp-0x10] target x,y   [ebp+8] radius
    # ebx = TAoWMapLevel on entry; nothing below changes it (tslook, lround and gloom keep it).
    # The straight line between the two hex centres (owner, 2026-11-27; battle sight's `los`
    # in build_tactical_los.py since 2026-11-26): in axial coordinates (q = x, r = y - (x -
    # (x & 1)) / 2) step i of N (the hex distance) is the point c + (t - c) i / N, nudged by
    # s (1, 2, -3) / 8N and rounded to the nearest hex (cube rounding, all integer: numerators
    # over T = 8N, `lround`).  Step N is the target itself.  Seen if the line nudged one way
    # (s = 1) or the other (s = -1) is clear.  model_line mirrors it.
    # Frame: [esp+0x00] load delta  +0x04 s  +0x08 i  +0x0C N  +0x10 T  +0x14 8dq  +0x18 8dr
    #        +0x1C/+0x20 centre q,r  +0x24/+0x28 numerators Xq,Xr  +0x2C radius  +0x30 line cost
    #        +0x34 1 = some line was terrain-clear  +0x38 True Seeing range
    #        +0x3C v6 mode (0 = fog: snapshot bit, 1 = live terrain)  +0x40/+0x44 |error| q,r
#        (written by `point`, which sees every offset 4 higher)
    #        pushad frame from +0x50 (saved ebx at +0x60).
    # v6: two entries. a_los (FOG) tests each intermediate's snapshot bit, which only the
    # rebuild writes, so a fog-on and its later fog-off always see the same blockers however
    # the terrain changed in between. a_live (EXPLORATION) tests the live terrain byte, as
    # every version before v6 did for everything -- explored bits stay exactly as they were.
    a_los = CAVE_VA
    nxt = asm("los_fog", a_los, f"""
        pushad
        sub  esp, 0x50
        mov  dword ptr [esp+0x3C], 0
        jmp  0x{a_los + 0x1C:X}
    """)
    assert nxt <= a_los + 0x10, "los_fog entry outgrew its 16-byte slot"
    out["los_fog"] = (a_los, out["los_fog"][1].ljust(0x10, b"\x90"))
    a_live = a_los + 0x10
    pop_at = a_live + 17        # pushad(1) + sub esp,0x50(3) + mov [esp+0x3C],1(8) + call(5)
    src_los = f"""
        pushad
        sub  esp, 0x50
        mov  dword ptr [esp+0x3C], 1
        call 0x{pop_at:X}
        pop  eax
        sub  eax, 0x{pop_at:X}
        mov  [esp], eax                 ; [esp+0x00] load delta
        mov  eax, [ebp+8]
        mov  [esp+0x2C], eax            ; fill radius
        movzx eax, byte ptr [ebp+8]     ; v5: key = x | y<<8 | radius<<16 of this fill
        shl  eax, 8
        mov  al, byte ptr [ebp-0x08]
        shl  eax, 8
        mov  al, byte ptr [ebp-0x0C]
        mov  edx, [esp]
        call 0x{a_tsl:X}                ; ebx = the fill's level
        movzx eax, al
        mov  [esp+0x38], eax            ; True Seeing range of this observer, 0 = none
        mov  dword ptr [esp+0x34], 0    ; no terrain-clear line yet
        mov  eax, [ebp-0x0C]            ; centre x = q
        mov  [esp+0x1C], eax
        mov  ecx, eax
        and  ecx, 1
        sub  eax, ecx
        sar  eax, 1
        mov  edx, [ebp-0x08]
        sub  edx, eax
        mov  [esp+0x20], edx            ; centre r
        mov  eax, [ebp-0x14]            ; target x = q
        mov  ecx, eax
        and  ecx, 1
        mov  esi, eax
        sub  esi, ecx
        sar  esi, 1
        mov  edx, [ebp-0x10]
        sub  edx, esi                   ; target r
        sub  eax, [esp+0x1C]            ; dq
        sub  edx, [esp+0x20]            ; dr
        lea  ecx, [eax*8]
        mov  [esp+0x14], ecx            ; 8 dq
        lea  ecx, [edx*8]
        mov  [esp+0x18], ecx            ; 8 dr
        lea  ecx, [eax+edx]
        mov  esi, eax
        sar  esi, 31
        xor  eax, esi
        sub  eax, esi
        mov  esi, edx
        sar  esi, 31
        xor  edx, esi
        sub  edx, esi
        mov  esi, ecx
        sar  esi, 31
        xor  ecx, esi
        sub  ecx, esi
        add  eax, edx
        add  eax, ecx
        shr  eax, 1                     ; N = hex distance
        cmp  eax, {STEP_CAP}
        jg   visible                    ; beyond the cap: fail open
        mov  [esp+0x0C], eax
        shl  eax, 3
        mov  [esp+0x10], eax            ; T = 8N
        mov  dword ptr [esp+4], 1       ; s = 1 first
    pass:
        mov  eax, [esp+4]
        mov  [esp+0x24], eax            ; Xq = s
        add  eax, eax
        mov  [esp+0x28], eax            ; Xr = 2s
        mov  dword ptr [esp+8], 0       ; i
        mov  dword ptr [esp+0x30], 0    ; cost
    step:
        mov  eax, [esp+8]
        cmp  eax, [esp+0x0C]
        jge  walkclear                  ; all N steps taken with no blocking hex
        inc  eax
        mov  [esp+8], eax
        inc  dword ptr [esp+0x30]       ; one step of sight
        mov  esi, [ebp-0x14]
        mov  edi, [ebp-0x10]
        cmp  eax, [esp+0x0C]
        je   chk                        ; step N is the target itself
        call point                      ; esi, edi = x, y of the line's hex at step i
    chk:
        test esi, esi
        js   step                       ; off-map hex: no gloom, no terrain
        test edi, edi
        js   step
        cmp  esi, [ebx+0x0C]
        jge  step
        cmp  edi, [ebx+0x10]
        jge  step
        mov  eax, [esp]
        call gloom
        add  [esp+0x30], eax            ; a Mantle of Gloom hex costs one more
        mov  eax, [esp+8]
        cmp  eax, [esp+0x0C]
        je   step                       ; the target: gloom counts, terrain never blocks
        mov  eax, [ebx+0x74]
        mov  eax, [eax + esi*4]
        mov  edx, [ebx+0x78]
        add  eax, [edx + edi*4]         ; field
        cmp  dword ptr [esp+0x3C], 0
        jne  live
        test byte ptr [eax+0x{SNAP_OFF:X}], 0x{SNAP_BIT:X}  ; v6 fog: the rebuild's snapshot
        jnz  walkfail
        jmp  step
    live:
        mov  dl, [eax+0x14]             ; terrain
        cmp  dl, {BLOCKING[0]}
        je   walkfail
        cmp  dl, {BLOCKING[1]}
        je   walkfail
        jmp  step
    walkclear:                          ; this line crossed no blocking terrain
        mov  dword ptr [esp+0x34], 1
        mov  eax, [esp+0x30]
        cmp  eax, [esp+0x2C]
        jle  visible
        mov  eax, [esp+0x0C]            ; v5: steps taken (N), gloom not charged
        cmp  eax, [esp+0x38]
        jle  visible                    ; within the True Seeing range: gloom ignored
    walkfail:                           ; blocked, or clear but too costly
        cmp  dword ptr [esp+4], 1
        jne  decide
        mov  dword ptr [esp+4], -1      ; retry nudged the other way
        jmp  pass
    decide:
        cmp  dword ptr [esp+0x34], 0
        je   blocked
        add  esp, 0x50                  ; gloom-hidden: ZF=0 CF=1
        popad
        test esp, esp
        stc
        ret
    blocked:
        add  esp, 0x50
        popad
        cmp  eax, eax                   ; ZF=1 CF=0
        ret
    visible:
        add  esp, 0x50
        popad
        test esp, esp                   ; ZF=0 CF=0 (esp never 0)
        ret
    point:                              ; frame offsets +4 below (the return address)
        mov  eax, [esp+0x18]
        add  [esp+0x28], eax            ; Xq = 8 dq i + s
        mov  eax, [esp+0x1C]
        add  [esp+0x2C], eax            ; Xr = 8 dr i + 2s
        mov  ecx, [esp+0x14]            ; T
        mov  eax, [esp+0x28]
        call lround
        mov  esi, eax
        mov  [esp+0x44], edx            ; |error q|
        mov  eax, [esp+0x2C]
        call lround
        mov  edi, eax
        mov  [esp+0x48], edx            ; |error r|
        mov  eax, [esp+0x28]
        add  eax, [esp+0x2C]
        neg  eax                        ; Xs = -(Xq + Xr)
        call lround
        mov  ecx, [esp+0x44]            ; cube rounding: redo the coordinate that erred most
        cmp  ecx, [esp+0x48]
        jle  r2
        cmp  ecx, edx
        jle  r2
        mov  esi, edi
        add  esi, eax
        neg  esi
        jmp  hx
    r2:
        cmp  [esp+0x48], edx
        jle  hx
        mov  edi, esi
        add  edi, eax
        neg  edi
    hx:
        add  esi, [esp+0x20]            ; x = q = centre q + rounded dq
        add  edi, [esp+0x24]            ; r = centre r + rounded dr
        mov  eax, esi
        and  eax, 1
        mov  ecx, esi
        sub  ecx, eax
        sar  ecx, 1
        add  edi, ecx                   ; y = r + (x - (x & 1)) / 2
        ret
    lround:                             ; eax = X, ecx = T (> 0, |X| < 128 T) -> eax =
        push esi                        ; round(X / T) (halves up), edx = |eax T - X|;
        push edi                        ; keeps every other register (build_tactical_los)
        mov  esi, eax
        lea  edi, [ecx + ecx]
        lea  eax, [ecx + esi*2]
        mov  edx, ecx
        shl  edx, 8
        add  eax, edx
        xor  edx, edx
        div  edi
        sub  eax, 128
        mov  edx, eax
        imul edx, ecx
        sub  edx, esi
        mov  esi, edx
        sar  esi, 31
        xor  edx, esi
        sub  edx, esi
        pop  edi
        pop  esi
        ret
    gloom:                              ; eax=delta esi=x edi=y ebx=level -> eax 1|0
        push ebp                        ; clobbers ecx/edx only
        push esi
        push edi
        mov  ecx, esi
        and  ecx, 1
        mov  edx, esi
        sub  edx, ecx
        sar  edx, 1
        sub  edi, edx                   ; edi = cube z, esi = cube x
        mov  ecx, [eax + 0x{G_CNT:X}]
        cmp  ecx, {G_MAX}
        jbe  gcnt
        mov  ecx, {G_MAX}
    gcnt:
        lea  ebp, [eax + 0x{G_ENT:X}]
    gloop:
        test ecx, ecx
        jz   gno
        cmp  [ebp+4], ebx               ; same map level?
        jne  gnext
        movsx eax, word ptr [ebp+8]
        movsx edx, word ptr [ebp+10]
        sub  eax, esi                   ; dx
        sub  edx, edi                   ; dz
        push ecx
        lea  ecx, [eax+edx]             ; -(dy)
        test eax, eax
        jns  ga
        neg  eax
    ga:
        test edx, edx
        jns  gb
        neg  edx
    gb:
        test ecx, ecx
        jns  gc
        neg  ecx
    gc:
        add  eax, edx
        add  eax, ecx                   ; = 2 x hex distance
        pop  ecx
        cmp  eax, {2 * GLOOM_R}
        jbe  gyes
    gnext:
        add  ebp, 12
        dec  ecx
        jmp  gloop
    gno:
        xor  eax, eax
        jmp  gout
    gyes:
        mov  eax, 1
    gout:
        pop  edi
        pop  esi
        pop  ebp
        ret
    """
    nxt = asm("los_core", a_live, src_los)
    # the fog entry's jmp lands on the shared body, just past the live entry's mode store
    assert out["los_core"][1][:12] == bytes.fromhex("6083EC50C744243C01000000"), \
        "live entry is not the expected 12-byte prologue -- the fog jmp would land wrong"
    # v8: the stubs keep the addresses they had before v8, so no hook site changes
    assert nxt <= STUBS_VA, "los_core runs into the stubs at 0x%08X" % STUBS_VA

    # --- fill stubs (jmp'd into; jmp back). All four call the SAME los_core.
    # Fog counts (FogArea, UnFogArea, UnFogExploreArea's unfog) honour gloom; EXPLORATION
    # never does (ExploreArea, UnFogExploreArea's explore half) -- explored bits are per
    # player on every machine, and the gloom list is relative to the local seated player.
    a = STUBS_VA
    nxt = asm("stub_fog", a, f"""
        call 0x{a_los:X}
        jz   skip
        jc   skip
        mov  dl, [eax+0x1A]
        cmp  dl, 1
        jmp  0x55771F3C
    skip:
        jmp  0x55771F48
    """)
    a = align(nxt)
    nxt = asm("stub_unfog", a, f"""
        call 0x{a_los:X}
        jz   skip
        jc   skip
        mov  dl, [eax+0x1A]
        test dl, dl
        jmp  0x55771FAB
    skip:
        jmp  0x55771FB7
    """)
    # stub_ue (v6): the unfog half asks the fog entry, the explore half the live entry.
    # They differ only between a terrain change and the next rebuild.
    a = align(nxt)
    nxt = asm("stub_ue", a, f"""
        call 0x{a_los:X}
        jz   fogno
        jc   fogno
        call 0x{a_live:X}
        jz   unfogonly
        cmp  byte ptr [esi+0x1A], 0
        jne  taken
        jmp  0x55772053
    taken:
        jmp  0x5577205E
    unfogonly:                          ; vanilla's unfog lines, then skip the explore half
        cmp  byte ptr [esi+0x1A], 0
        jne  uo1
        or   byte ptr [ebp-1], 1
    uo1:
        mov  dl, [esi+0x1A]
        inc  edx
        mov  eax, esi
        call 0x{SETFOG:X}
        jmp  0x557720B6
    fogno:
        call 0x{a_live:X}
        jz   skip
        jmp  0x55772069                 ; explore only
    skip:
        jmp  0x557720B6
    """)
    a = align(nxt)
    nxt = asm("stub_ex", a, f"""
        call 0x{a_live:X}
        jz   skip
        movsx edi, byte ptr [ebp+0x0C]
        mov  edx, edi
        jmp  0x55772176
    skip:
        jmp  0x557721B6
    """)

    # --- observer UpdateUnfog entry stubs: FLAG set -> zero cache byte, ret.
    def unfog_stub(name, addr, cache_off, displaced, resume):
        pop_at = addr + 6       # push ecx(1) + call(5)
        return asm(name, addr, f"""
        push ecx
        call 0x{pop_at:X}
        pop  ecx
        sub  ecx, 0x{pop_at:X}
        cmp  byte ptr [ecx + 0x{FLAG:X}], 0
        pop  ecx
        jne  fz
        {displaced}
        jmp  0x{resume:X}
    fz:
        mov  byte ptr [eax + 0x{cache_off:X}], 0
        ret
    """)

    d5 = "push ebx\npush esi\npush edi\nmov edi, eax"
    d7 = "push ebx\npush esi\npush edi\npush ebp\nadd esp, -8"
    # --- qualify: is this army a Mantle of Gloom source for the local seated player?
    # eax = army -> eax = TAoWMapLevel (0 = not a source), edx = cube x | cube z << 16.
    # Source = active, on the map, owner != seated, owner's relation to seated == war,
    # and some unit answers GetAbilityEnabled(Trail of Darkness) -- the vanilla trail's
    # own query (TAbstractUnit.MovedTo @0x55780507). Preserves ebx/esi/edi/ebp.
    a = align(nxt)
    a_qual = a
    pop_at = a + 9 + (0 if GLOOM else 5)    # [off-switch 5] + 4 x push(1) + call(5)
    nxt = asm("qualify", a, ("" if GLOOM else """
        xor  eax, eax
        xor  edx, edx
        ret
    """) + f"""
        push ebx
        push esi
        push edi
        push ebp
        call 0x{pop_at:X}
        pop  ebp
        sub  ebp, 0x{pop_at:X}          ; ebp = load delta
        mov  ebx, eax                   ; army
        test byte ptr [ebx+0x10], 1
        jz   qno
        cmp  byte ptr [ebx+0x13], 0xFF
        je   qno
        cmp  byte ptr [ebx+0x15], 0xFF
        je   qno
        mov  esi, [ebp + 0x{MAPVAR:X}]  ; map
        test esi, esi
        jz   qno
        mov  al, [esi+0xA5]             ; seated player
        cmp  al, 0xFF
        je   qno
        cmp  al, [ebx+0x12]
        je   qno
        movsx edx, byte ptr [ebx+0x12]
        mov  eax, [esi+0x140]
        test eax, eax
        jz   qno
        call 0x{GETPLAYERS:X}
        test eax, eax
        jz   qno
        mov  eax, [eax+0x40]            ; the owner's diplomatic relations
        test eax, eax
        jz   qno
        mov  dl, [esi+0xA5]
        call 0x{GETREL:X}
        cmp  al, {REL_WAR}
        jne  qno
        mov  eax, [ebx+8]               ; unit list
        test eax, eax
        jz   qno
        mov  edi, [eax+8]               ; count
    qunit:
        dec  edi
        js   qno
        mov  eax, [ebx+8]
        mov  eax, [eax+4]
        mov  eax, [eax + edi*4]
        test eax, eax
        jz   qunit
        mov  edx, {ABIL_TOD}
        mov  ecx, [eax]
        call dword ptr [ecx+0x148]      ; GetAbilityEnabled
        test al, al
        jz   qunit
        movsx edx, byte ptr [ebx+0x15]
        mov  eax, [esi+0x10]
        call 0x{GETLVL:X}
        test eax, eax
        jz   qno
        movsx edx, byte ptr [ebx+0x14]  ; y
        movsx ecx, byte ptr [ebx+0x13]  ; x
        mov  edi, ecx
        and  edi, 1
        mov  esi, ecx
        sub  esi, edi
        sar  esi, 1
        sub  edx, esi                   ; cube z
        shl  edx, 16
        and  ecx, 0xFFFF
        or   edx, ecx
        jmp  qout
    qno:
        xor  eax, eax
        xor  edx, edx
    qout:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """)

    # --- stub_army: TArmy.UpdateUnfog entry (eax = army).
    #   FLAG (rebuild zeroing pass): record the army if it is a source, zero cache, ret.
    #   otherwise: if the army's source status or position no longer matches what the
    #   last rebuild recorded, request a rebuild (PEND) and run UpdateVisibility -- that
    #   is what makes the aura follow a moving unit. Never from inside UpdateVisibility
    #   (G_INUV) or while a rebuild is already pending.
    a = align(nxt)
    pop_at = a + 6              # pushad(1) + call(5)
    nxt = asm("stub_army", a, f"""
        pushad
        call 0x{pop_at:X}
        pop  ebp
        sub  ebp, 0x{pop_at:X}          ; ebp = load delta
        mov  ebx, eax                   ; army
        cmp  byte ptr [ebp + 0x{FLAG:X}], 0
        jne  rec
        cmp  byte ptr [ebp + 0x{PEND:X}], 0
        jne  go
        cmp  byte ptr [ebp + 0x{G_INUV:X}], 0
        jne  go
        call 0x{a_qual:X}
        mov  esi, eax                   ; level | 0
        mov  edi, edx                   ; packed cube
        mov  ecx, [ebp + 0x{G_CNT:X}]
        cmp  ecx, {G_MAX}
        jbe  fcnt
        mov  ecx, {G_MAX}
    fcnt:
        lea  edx, [ebp + 0x{G_ENT:X}]
    find:
        test ecx, ecx
        jz   notrec
        cmp  [edx], ebx
        je   isrec
        add  edx, 12
        dec  ecx
        jmp  find
    isrec:
        test esi, esi
        jz   need                       ; recorded, no longer a source
        cmp  [edx+4], esi
        jne  need                       ; changed level
        cmp  [edx+8], edi
        jne  need                       ; moved
        jmp  tsck
    notrec:
        test esi, esi
        jz   tsck                       ; not a source, never was
        cmp  byte ptr [ebp + 0x{G_OVF:X}], 0
        jne  tsck                       ; list full: cannot record it anyway
    need:
        mov  byte ptr [ebp + 0x{PEND:X}], 1
        mov  eax, [ebp + 0x{MAPVAR:X}]
        call 0x{UPDVIS:X}
        jmp  go
    tsck:                               ; v5: is its True Seeing entry still right?
        call 0x{a_tsc:X}
        test eax, eax
        jnz  need
    go:
        popad
        push ebx
        push esi
        push edi
        mov  edi, eax
        jmp  0x5578E22D
    rec:
        call 0x{a_qual:X}
        test eax, eax
        jz   tsr
        mov  ecx, [ebp + 0x{G_CNT:X}]
        cmp  ecx, {G_MAX}
        jb   store
        mov  byte ptr [ebp + 0x{G_OVF:X}], 1
        jmp  tsr
    store:
        lea  ecx, [ecx + ecx*2]
        lea  ecx, [ebp + ecx*4 + 0x{G_ENT:X}]
        mov  [ecx], ebx
        mov  [ecx+4], eax
        mov  [ecx+8], edx
        inc  dword ptr [ebp + 0x{G_CNT:X}]
    tsr:
        call 0x{a_tsr:X}                ; v5: record a True Seeing observer
    zero:
        popad
        mov  byte ptr [eax + 0x17], 0
        ret
    """)
    a = align(nxt); nxt = unfog_stub("stub_ps",    a, 0x38, d7, 0x5576122F)
    a = align(nxt); nxt = unfog_stub("stub_pool",  a, 0x38, d7, 0x557D5103)
    a = align(nxt); nxt = unfog_stub("stub_watch", a, 0x0D, d5, 0x5579FCB9)

    # --- TArmy.MsgProc 0xA5-gate (call-style; returns comparison flags).
    a = align(nxt)
    pop_at = a + 6
    nxt = asm("stub_gate", a, f"""
        push ecx
        call 0x{pop_at:X}
        pop  ecx
        sub  ecx, 0x{pop_at:X}
        cmp  byte ptr [ecx + 0x{FLAG:X}], 0
        pop  ecx
        jne  fz
        cmp  byte ptr [eax + 0xA5], 0xFF
        ret
    fz:
        test esp, esp                   ; ZF=0 -> the je falls through -> UpdateUnfog runs
        ret
    """)

    # --- nohs (v7): TArmy.UpdateUnfog on every active army that no TArmyHS carries
    # ([army+0x20] = the TArmyHS, set by TArmyHS.Activate) -- in practice the battle's combat
    # party armies, which the map broadcast never reaches. ebx = map; preserves everything.
    # uv_hook calls it twice: in the zeroing pass (FLAG set: stub_army records and zeroes)
    # and after ResetFog (FLAG clear, G_INUV set: the vanilla body unfogs afresh).
    a = align(nxt)
    a_nohs = a
    nxt = asm("nohs", a, f"""
        pushad
        xor  edi, edi                   ; player index
    np:
        mov  eax, [ebx + 0x140]         ; TPlayerList
        test eax, eax
        jz   ndone
        mov  eax, [eax + 8]             ; its TList
        cmp  edi, [eax + 8]
        jge  ndone
        mov  eax, [eax + 4]
        mov  eax, [eax + edi*4]         ; player
        inc  edi
        test eax, eax
        jz   np
        mov  eax, [eax + 0x28]          ; TArmyList (TArmy.Activate adds, Deactivate removes)
        test eax, eax
        jz   np
        mov  ebp, [eax + 8]             ; its TList
        test ebp, ebp
        jz   np
        mov  esi, [ebp + 8]
    na:
        dec  esi
        js   np
        cmp  esi, [ebp + 8]
        jge  na                         ; the list shrank under us
        mov  eax, [ebp + 4]
        mov  eax, [eax + esi*4]
        test eax, eax
        jz   na
        test byte ptr [eax + 0x10], 1
        jz   na                         ; inactive: Deactivate already fogged off, cache 0
        cmp  dword ptr [eax + 0x20], 0
        jne  na                         ; a TArmyHS carries it: the broadcast reaches it
        call 0x{ARMYUNF:X}              ; TArmy.UpdateUnfog (its entry is stub_army)
        jmp  na
    ndone:
        popad
        ret
    """)

    # --- uv_hook: the wipe, run inside UpdateVisibility when PENDING.
    a = align(nxt)
    pop_at = a + 5
    nxt = asm("uv_hook", a, f"""
        call 0x{pop_at:X}
        pop  eax
        sub  eax, 0x{pop_at:X}
        mov  byte ptr [eax + 0x{G_INUV:X}], 1   ; cleared by uv_end at the body's end
        cmp  byte ptr [eax + 0x{PEND:X}], 0
        jne  wipe
    orig:
        mov  eax, ebx
        call 0x{LOCKMCE:X}
        jmp  0x55778425
    wipe:
        mov  byte ptr [eax + 0x{PEND:X}], 0
        mov  dword ptr [eax + 0x{G_CNT:X}], 0   ; the zeroing pass re-records sources
        mov  byte ptr [eax + 0x{G_OVF:X}], 0
        mov  dword ptr [eax + 0x{T_CNT:X}], 0   ; v5: True Seeing list re-recorded too
        mov  byte ptr [eax + 0x{T_OVF:X}], 0
        mov  byte ptr [eax + 0x{FLAG:X}], 1
        push eax                        ; save load delta
        sub  esp, 0x30
        mov  eax, esp
        mov  ecx, ebx
        mov  edx, 0x20020008
        call 0x{INITMSG:X}
        mov  edx, esp
        mov  ecx, ebx
        mov  eax, ebx
        mov  esi, [eax]
        call dword ptr [esi + 0x68]     ; zero-cache broadcast (FLAG short-circuits)
        add  esp, 0x30
        call 0x{a_nohs:X}               ; v7: and the armies the broadcast misses
        pop  eax
        mov  byte ptr [eax + 0x{FLAG:X}], 0
        xor  esi, esi
    lvl:
        mov  eax, [ebx + 0x10]
        test eax, eax
        jz   fresh
        cmp  esi, [eax + 0x14]
        jge  fresh
        mov  edx, esi
        call 0x{GETLVL:X}
        test eax, eax
        jz   nxt
        call 0x{a_snap:X}               ; v6: snapshot Earth/Rock, then ResetFog
    nxt:
        inc  esi
        jmp  lvl
    fresh:
        call 0x{a_nohs:X}               ; v7: unfog them afresh
        jmp  orig                       ; -> the original (fresh broadcast)
    """)

    # --- trig: shared target of the four retargeted `call InvalidateMap` sites.
    # eax = the map at every site (live-verified). InvalidateMap first (the vanilla
    # behaviour the sites paid for), then PENDING=1 and one UpdateVisibility -- whose
    # uv_hook consumes PENDING. No recursion: the VMT slot is vanilla in v2.
    a = align(nxt)
    pop_at = a + 11             # push eax(1) + call INVMAP(5) + call $+5(5)
    nxt = asm("trig", a, f"""
        push eax                        ; save the map
        call 0x{INVMAP:X}
        call 0x{pop_at:X}
        pop  eax
        sub  eax, 0x{pop_at:X}
        mov  byte ptr [eax + 0x{PEND:X}], 1
        pop  eax                        ; the map
        call 0x{UPDVIS:X}
        ret
    """)

    # --- uv_end: UpdateVisibility's closing `call InvalidateMap` (@0x5577844D), retargeted.
    # Reached by both the wipe and the plain path; clears G_INUV. eax = the map.
    a = align(nxt)
    pop_at = a + 6              # push eax(1) + call(5)
    nxt = asm("uv_end", a, f"""
        push eax
        call 0x{pop_at:X}
        pop  eax
        sub  eax, 0x{pop_at:X}
        mov  byte ptr [eax + 0x{G_INUV:X}], 0
        pop  eax
        jmp  0x{INVMAP:X}
    """)

    # --- trig_uv: TPlayerList.SetDiplomaticRelation's `call UpdateVisibility`, retargeted:
    # a change of war/peace changes who is a gloom source, so ask for a rebuild.
    a = align(nxt)
    pop_at = a + 6
    nxt = asm("trig_uv", a, f"""
        push eax
        call 0x{pop_at:X}
        pop  eax
        sub  eax, 0x{pop_at:X}
        mov  byte ptr [eax + 0x{PEND:X}], 1
        pop  eax
        jmp  0x{UPDVIS:X}
    """)

    out["_end"] = nxt

    # SYMMETRY ASSERTION: fog and unfog filter through one byte-identical code path -- the
    # fog entry (snapshot); exploration through the live entry.
    for k, want in (("stub_fog", a_los), ("stub_unfog", a_los), ("stub_ue", a_los),
                    ("stub_ex", a_live)):
        va, b = out[k]
        assert b[0] == 0xE8, k
        tgt = va + 5 + struct.unpack("<i", b[1:5])[0]
        assert tgt == want, f"{k} does not call the expected los_core entry"
    # ...and fog-on and fog-off both skip on ZF (jz) and then on CF (jc).
    for k in ("stub_fog", "stub_unfog"):
        b = out[k][1]
        assert b[5] == 0x74 and b[7] == 0x72, f"{k}: expected jz rel8 ; jc rel8 after the call"
    return out


CAVE_ORDER = ("los_fog", "los_core", "stub_fog", "stub_unfog", "stub_ue", "stub_ex",
              "qualify", "stub_army", "stub_ps", "stub_pool", "stub_watch", "stub_gate",
              "nohs", "uv_hook", "trig", "uv_end", "trig_uv")
CAVE2_ORDER = ("tsqual", "tslook", "tsrec", "tscheck")
CAVE3_ORDER = ("snapreset", "scan", "dds", "tc_mark")
ALL_ORDER = CAVE_ORDER + CAVE2_ORDER + CAVE3_ORDER

STUB_FOR_SITE = {
    "fill_fog": "stub_fog", "fill_unfog": "stub_unfog", "fill_ue": "stub_ue",
    "fill_ex": "stub_ex", "army_unfog": "stub_army", "ps_unfog": "stub_ps",
    "pool_unfog": "stub_pool", "watch_unfog": "stub_watch",
    "army_gate": "stub_gate", "uv_hook": "uv_hook",
    "trig_newturn": "trig", "trig_seat": "trig",
    "trig_flood": "trig", "trig_restore": "trig",
}


def reloc_check(data):
    """Assert no displaced code run carries a reloc entry (VMT slot is data: allowed)."""
    # section table walk (PE headers)
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe_off + 6)[0]
    opt = struct.unpack_from("<H", data, pe_off + 20)[0]
    sec0 = pe_off + 24 + opt
    reloc = None
    for i in range(nsec):
        s = sec0 + i * 40
        name = data[s:s + 8].rstrip(b"\0").decode()
        vsize, vaddr, sraw, praw = struct.unpack_from("<IIII", data, s + 8)
        if name == ".reloc":
            reloc = (vaddr, vsize, praw, sraw)
    assert reloc, "no .reloc section?"
    vaddr, vsize, praw, sraw = reloc
    rd = data[praw:praw + vsize]
    ranges = [(va, va + len(ob)) for _, va, ob, _ in SITES]
    ranges += [(va, va + 5) for _, va in TRIG_SITES]
    ranges += [(va, va + 5) for _, va, _, _ in CALL_SITES]
    ranges += [(va, va + len(ob)) for _, va, ob, _ in RAW_SITES]
    ranges.append((CAVE_VA, CAVE_VA + CAVE_LIMIT))
    ranges.append((CAVE2_VA, CAVE2_VA + CAVE2_LIMIT))
    ranges.append((CAVE3_VA, CAVE3_VA + CAVE3_LIMIT))
    base = 0x55700000
    i = 0
    while i + 8 <= len(rd):
        page, size = struct.unpack_from("<II", rd, i)
        if size < 8:
            break
        for j in range(i + 8, min(i + size, len(rd)), 2):
            e = struct.unpack_from("<H", rd, j)[0]
            if e >> 12 == 3:
                va = base + page + (e & 0xFFF)
                for lo, hi in ranges:
                    if lo <= va < hi:
                        sys.exit("ABORT: reloc entry at 0x%08X inside displaced/cave "
                                 "range 0x%08X..0x%08X" % (va, lo, hi))
        i += size
    # the VMT slot must STILL carry its reloc (we rely on it for rebasing)
    # cheap positive check: it was measured present; re-find it
    found = False
    i = 0
    while i + 8 <= len(rd):
        page, size = struct.unpack_from("<II", rd, i)
        if size < 8:
            break
        if base + page <= VMT_SLOT < base + page + 0x1000:
            for j in range(i + 8, min(i + size, len(rd)), 2):
                e = struct.unpack_from("<H", rd, j)[0]
                if e >> 12 == 3 and base + page + (e & 0xFFF) == VMT_SLOT:
                    found = True
        i += size
    if not found:
        sys.exit("ABORT: VMT slot 0x%08X has lost its .reloc entry" % VMT_SLOT)


# ============================================================================
# --test: pure-Python model vs an independent cube-space reference
# ============================================================================
def _to_cube(x, y):
    return x, y - ((x - (x & 1)) >> 1)


def _dist(a, b):
    ax, az = _to_cube(*a)
    bx, bz = _to_cube(*b)
    dx, dz = ax - bx, az - bz
    dy = -dx - dz
    return (abs(dx) + abs(dy) + abs(dz)) // 2


def model_line(c, t, s):
    """Mirror of los_core v8: the hexes strictly between c and t on the straight line, nudged
    by s (1 or -1). Identical to build_tactical_los.py's model_line."""
    aq, ar = c[0], c[1] - (c[0] - (c[0] & 1)) // 2
    bq, br = t[0], t[1] - (t[0] - (t[0] & 1)) // 2
    dq, dr = bq - aq, br - ar
    n = (abs(dq) + abs(dr) + abs(dq + dr)) // 2
    T = 8 * n

    def rnd(x):
        v = (2 * x + T + 256 * T) // (2 * T) - 128
        return v, abs(v * T - x)
    out = []
    for i in range(1, n):
        xq, xr = 8 * dq * i + s, 8 * dr * i + 2 * s
        (rq, eq), (rr, er), (rs, es) = rnd(xq), rnd(xr), rnd(-xq - xr)
        if eq > er and eq > es:
            rq = -rr - rs
        elif er > es:
            rr = -rq - rs
        q, r = aq + rq, ar + rr
        out.append((q, r + (q - (q & 1)) // 2))
    return out


def model_visible(terrain, centre, target):
    """The cave's rule: visible if the straight line nudged either way is clear."""
    if _dist(centre, target) > STEP_CAP:
        return True
    return any(all(terrain.get(h) not in BLOCKING for h in model_line(centre, target, s))
               for s in (1, -1))


def model_classify(terrain, sources, centre, target, radius, t_range=0):
    """Mirror of los_core v8: 'blocked' (ZF), 'gloom' (CF) or 'visible'. A line costs 1 per
    step plus 1 per step onto a hex within GLOOM_R of any source (the target included);
    visible if some terrain-clear line costs <= radius, or takes <= t_range steps (the
    observer's True Seeing range, 0 = none)."""
    def gloomy(h):
        return any(_dist(h, s) <= GLOOM_R for s in sources)
    if _dist(centre, target) > STEP_CAP:
        return "visible"
    any_clear = False
    for s in (1, -1):
        inter = model_line(centre, target, s)
        if any(terrain.get(h) in BLOCKING for h in inter):
            continue
        any_clear = True
        steps = inter + ([target] if target != centre else [])
        cost = len(steps) + sum(1 for h in steps if gloomy(h))
        if cost <= radius or len(steps) <= t_range:
            return "visible"
    return "gloom" if any_clear else "blocked"


def ref_visible(terrain, centre, target):
    """Genuine 'exists ANY clear shortest hex path' check: layered BFS constrained
    to hexes h with dist(c,h) + dist(h,t) == dist(c,t); intermediates only (both
    endpoints excluded, so a blocking endpoint stays visible)."""
    D = _dist(centre, target)
    if D <= 1:
        return True
    frontier = {centre}
    for layer in range(1, D):
        nxt = set()
        for cur in frontier:
            deltas = DELTAS_ODD if cur[0] & 1 else DELTAS_EVEN
            for dx, dy in deltas:
                n = (cur[0] + dx, cur[1] + dy)
                if (_dist(centre, n) == layer and _dist(n, target) == D - layer
                        and terrain.get(n) not in BLOCKING):
                    nxt.add(n)
        frontier = nxt
        if not frontier:
            return False
    return True


def run_test():
    from collections import deque
    fails = 0

    # 1. cube distance == BFS shortest path over the game's own delta tables
    for centre in ((20, 20), (21, 20), (20, 21), (21, 21)):
        dist = {centre: 0}
        q = deque([centre])
        while q:
            cur = q.popleft()
            if dist[cur] >= 13:
                continue
            deltas = DELTAS_ODD if cur[0] & 1 else DELTAS_EVEN
            for dx, dy in deltas:
                n = (cur[0] + dx, cur[1] + dy)
                if n not in dist:
                    dist[n] = dist[cur] + 1
                    q.append(n)
        for h, d in dist.items():
            if _dist(centre, h) != d:
                print("  FAIL dist(%s,%s): cube=%d bfs=%d" % (centre, h, _dist(centre, h), d))
                fails += 1
    print("  [1] cube distance == BFS over game deltas (4 parities, r<=13): %s"
          % ("ok" if not fails else "FAIL"))

    # 2. the straight line: N-1 hexes, each adjacent to the last (so every one lies on a
    #    shortest path), the same set of lines both ways, and equal to the floating-point
    #    line nudged the same way.
    def fline(c, t, s):
        def cube(h):
            return h[0], h[1] - (h[0] - (h[0] & 1)) // 2
        (aq, ar), (bq, br), n = cube(c), cube(t), _dist(c, t)
        out = []
        for i in range(1, n):
            q = aq + (bq - aq) * i / n + s * 1e-7
            r = ar + (br - ar) * i / n + 2 * s * 1e-7
            z = -q - r
            rq, rr, rz = round(q), round(r), round(z)
            if abs(rq - q) > abs(rr - r) and abs(rq - q) > abs(rz - z):
                rq = -rr - rz
            elif abs(rr - r) > abs(rz - z):
                rr = -rq - rz
            out.append((int(rq), int(rr) + (int(rq) - (int(rq) & 1)) // 2))
        return out
    n2 = 0
    for centre in ((20, 20), (21, 21), (20, 21), (21, 20)):
        for tx in range(centre[0] - 20, centre[0] + 21):
            for ty in range(centre[1] - 21, centre[1] + 22):
                t = (tx, ty)
                D = _dist(centre, t)
                if D > 20 or t == centre:
                    continue
                for s in (1, -1):
                    p = model_line(centre, t, s)
                    if len(p) != D - 1 or p != fline(centre, t, s):
                        print("  FAIL line %s->%s (s=%d): %s" % (centre, t, s, p))
                        fails += 1
                        continue
                    prev = centre
                    for h in p + [t]:
                        if _dist(prev, h) != 1:
                            print("  FAIL step %s->%s in %s->%s" % (prev, h, centre, t))
                            fails += 1
                        prev = h
                if ({tuple(model_line(centre, t, s)) for s in (1, -1)}
                        != {tuple(reversed(model_line(t, centre, s))) for s in (1, -1)}):
                    print("  FAIL symmetry %s<->%s" % (centre, t))
                    fails += 1
                n2 += 1
    print("  [2] straight lines: adjacent steps, right length, symmetric, == floating-point "
          "line (%d pairs x 2): %s" % (n2, "ok" if not fails else "FAIL"))

    # 3. blocking semantics on a synthetic grid: wall of Earth at x=25
    terrain = {}
    for y in range(64):
        terrain[(25, y)] = 7
    c = (20, 20)
    checks = [
        ((25, 20), True,  "first blocking hex itself visible (endpoint excluded)"),
        ((26, 20), False, "hex immediately behind the wall hidden"),
        ((30, 20), False, "hex far behind the wall hidden"),
        ((24, 20), True,  "hex in front of the wall visible"),
        ((20, 28), True,  "hex on a clear line visible"),
    ]
    for t, want, why in checks:
        got = model_visible(terrain, c, t)
        ok = got == want
        if not ok:
            fails += 1
        print("  [3] %-52s %s" % (why, "ok" if ok else "FAIL (got %s)" % got))
    # Rock blocks too; grass does not
    rock = {(22, y): 8 for y in range(64)}
    if model_visible(rock, c, (24, 20)):
        fails += 1
        print("  [3] rock wall FAILED to block")
    else:
        print("  [3] terrain 8 (Rock) blocks: ok")
    if not model_visible({(22, y): 3 for y in range(64)}, c, (24, 20)):
        fails += 1
        print("  [3] non-blocking terrain wrongly blocked")
    else:
        print("  [3] non-blocking terrain stays transparent: ok")

    # 4. the user's watch-tower fixture: target 2 hexes east ("straight through a
    #    vertex" -- exactly two shortest paths, one intermediate each). Blocking
    #    either single intermediate must leave the target visible; blocking both
    #    hides it. Both column parities (odd-q deltas differ per parity).
    for centre in ((20, 20), (21, 20)):
        target = (centre[0] + 2, centre[1])
        deltas_c = DELTAS_ODD if centre[0] & 1 else DELTAS_EVEN
        deltas_t = DELTAS_ODD if target[0] & 1 else DELTAS_EVEN
        nc = {(centre[0] + dx, centre[1] + dy) for dx, dy in deltas_c}
        nt = {(target[0] + dx, target[1] + dy) for dx, dy in deltas_t}
        inter = sorted(nc & nt)
        if len(inter) != 2:
            print("  FAIL fixture %s->%s: expected 2 common neighbours, got %s"
                  % (centre, target, inter))
            fails += 1
            continue
        la, lb = model_line(centre, target, 1), model_line(centre, target, -1)
        if sorted(la + lb) != inter:
            print("  FAIL fixture %s->%s: the two nudged lines are %s and %s, not one "
                  "intermediate each" % (centre, target, la, lb))
            fails += 1
        for blocked in inter:
            for tid in BLOCKING:
                terr = {blocked: tid}
                if not model_visible(terr, centre, target):
                    print("  FAIL fixture %s->%s: hidden with only %s blocked (terrain %d)"
                          % (centre, target, blocked, tid))
                    fails += 1
                if not ref_visible(terr, centre, target):
                    print("  FAIL fixture reference disagrees (single block %s)" % (blocked,))
                    fails += 1
        both = {h: 7 for h in inter}
        if model_visible(both, centre, target):
            print("  FAIL fixture %s->%s: visible with both intermediates blocked"
                  % (centre, target))
            fails += 1
        if ref_visible(both, centre, target):
            print("  FAIL fixture reference: visible with both intermediates blocked")
            fails += 1
        print("  [4] watch-tower fixture, centre %s (parity %d), intermediates %s: %s"
              % (centre, centre[0] & 1, inter, "ok" if not fails else "see FAILs"))

    # 5. random grids: the straight line vs the any-shortest-path reference. Soundness is
    #    absolute (never visible where no clear shortest path exists); at dist <= 2 the two
    #    nudged lines cover EVERY shortest path, so exact equality is required there. At
    #    dist >= 3 other shortest paths stray from the line; the pairs one of them would
    #    show are counted, not failed.
    import random
    rng = random.Random(0xA011)
    n5 = gap = 0
    for trial in range(120):
        centre = (20 + rng.randrange(2), 20 + rng.randrange(2))
        terrain = {}
        for x in range(centre[0] - 9, centre[0] + 10):
            for y in range(centre[1] - 9, centre[1] + 10):
                if (x, y) != centre and rng.random() < 0.22:
                    terrain[(x, y)] = rng.choice(BLOCKING)
        for tx in range(centre[0] - 7, centre[0] + 8):
            for ty in range(centre[1] - 7, centre[1] + 8):
                t = (tx, ty)
                D = _dist(centre, t)
                if D > 7:
                    continue
                m = model_visible(terrain, centre, t)
                r = ref_visible(terrain, centre, t)
                if m and not r:
                    print("  FAIL soundness: model visible, no clear shortest path "
                          "%s->%s" % (centre, t))
                    fails += 1
                if D <= 2 and m != r:
                    print("  FAIL dist<=2 equality: %s->%s model=%s ref=%s"
                          % (centre, t, m, r))
                    fails += 1
                if r and not m:
                    gap += 1
                n5 += 1
    print("  [5] random grids (%d pairs): soundness + dist<=2 equality ok; "
          "hidden although a bent shortest path is clear: %d pair(s)" % (n5, gap)
          if not fails else "  [5] random grids: FAIL (see above)")

    # 7. Mantle of Gloom: each hex within GLOOM_R of a source costs 2 sight instead of 1.
    c = (20, 20)
    g_checks = [
        # (sources, target, radius, want, why)
        ([], (28, 20), 8, "visible", "no sources: distance 8 at radius 8 is visible"),
        ([(22, 20)], (22, 20), 4, "visible", "source 2 away, radius 4: cost 4 -> visible"),
        ([(24, 20)], (24, 20), 4, "gloom", "source 4 away, radius 4: cost 8 -> hidden"),
        ([(24, 20)], (24, 20), 8, "visible", "source 4 away, radius 8: cost 8 -> visible"),
        ([(40, 20)], (28, 20), 8, "visible", "aura 12+ away from the line: untouched"),
        ([(34, 20)], (28, 20), 8, "gloom", "line enters the aura at step 8: cost 9 > 8"),
        ([(34, 20)], (28, 20), 9, "visible", "same line at radius 9: cost 9 -> visible"),
    ]
    for srcs, t, r, want, why in g_checks:
        got = model_classify({}, srcs, c, t, r)
        ok = got == want
        if not ok:
            fails += 1
        print("  [7] %-58s %s" % (why, "ok" if ok else "FAIL (got %s)" % got))
    # own hex always visible, even standing in the aura; terrain beats gloom
    if model_classify({}, [c], c, c, 0) != "visible":
        fails += 1
        print("  [7] FAIL: observer's own hex hidden")
    wall = {(22, y): 7 for y in range(64)}
    if model_classify(wall, [(24, 20)], c, (24, 20), 20) != "blocked":
        fails += 1
        print("  [7] FAIL: terrain block reported as gloom")
    # no sources => gloom never appears and visible == the terrain rule
    rng = random.Random(0x6100)
    for trial in range(40):
        terrain = {(x, y): rng.choice(BLOCKING) for x in range(12, 29) for y in range(12, 29)
                   if rng.random() < 0.2 and (x, y) != c}
        for tx in range(13, 28):
            for ty in range(13, 28):
                t = (tx, ty)
                D = _dist(c, t)
                k = model_classify(terrain, [], c, t, D)
                if k == "gloom" or (k == "visible") != model_visible(terrain, c, t):
                    fails += 1
                    print("  [7] FAIL: no-source classify %s != terrain rule at %s" % (k, t))
    # fog-on and fog-off see the same answer: classify is a pure function of the
    # source list, which only changes inside the rebuild (asserted at build time too).
    print("  [7] gloom semantics + no-source equivalence to the terrain rule: %s"
          % ("ok" if not fails else "see FAILs"))

    # 8. v5 True Seeing: within the observer's true range the gloom surcharge is not paid;
    #    beyond it the army's wider sight is gloomed as before; terrain still blocks.
    t_checks = [
        # (sources, target, radius, t_range, want, why)
        ([(24, 20)], (24, 20), 4, 4, "visible", "gloomed hex at 4, True Seeing 4: visible"),
        ([(24, 20)], (24, 20), 4, 3, "gloom", "same hex, True Seeing 3: still hidden"),
        ([(24, 20)], (26, 20), 8, 4, "gloom", "6 away in the aura, radius 8, TS 4: hidden"),
        ([(24, 20)], (26, 20), 8, 6, "visible", "same hex, True Seeing 6: visible"),
        ([], (28, 20), 8, 0, "visible", "no sources, no True Seeing: unchanged"),
    ]
    for srcs, t, r, tr, want, why in t_checks:
        got = model_classify({}, srcs, c, t, r, tr)
        ok = got == want
        if not ok:
            fails += 1
        print("  [8] %-58s %s" % (why, "ok" if ok else "FAIL (got %s)" % got))
    if model_classify(wall, [(24, 20)], c, (24, 20), 20, 20) != "blocked":
        fails += 1
        print("  [8] FAIL: True Seeing saw through Earth")
    else:
        print("  [8] True Seeing does not see through Earth/Rock: ok")

    # 9. v6 sight snapshot: observers fog-on and fog-off through the snapshot, and terrain is
    #    edited between the two (the editor brush, Raise/Level Terrain). The counts must
    #    always equal the sum of the live observers' contributions under the snapshot, so
    #    nothing leaks before the next rebuild. The pre-v6 rule (live terrain both ways) runs
    #    alongside and must leak somewhere -- otherwise this test proves nothing.
    def fill(counts, terr, obs, delta):
        (cx, cy), r = obs
        for x in range(cx - r, cx + r + 1):
            for y in range(cy - r - 1, cy + r + 2):
                t = (x, y)
                if _dist((cx, cy), t) <= r and model_visible(terr, (cx, cy), t):
                    counts[t] = counts.get(t, 0) + delta

    def nonzero(counts):
        return {k: v for k, v in counts.items() if v}

    rng = random.Random(0x5EE6)
    bad_snap = leaks_live = 0
    for trial in range(25):
        terrain = {(x, y): rng.choice(BLOCKING) for x in range(8, 33) for y in range(8, 33)
                   if rng.random() < 0.18}
        snap = dict(terrain)
        observers = [((rng.randrange(14, 27), rng.randrange(14, 27)), rng.randrange(2, 6))
                     for _ in range(3)]
        c_live, c_snap = {}, {}
        for o in observers:
            fill(c_live, terrain, o, +1)
            fill(c_snap, snap, o, +1)
        for step in range(25):
            h = (rng.randrange(10, 31), rng.randrange(10, 31))
            if h in terrain:
                del terrain[h]                  # dug out to Dirt
            else:
                terrain[h] = rng.choice(BLOCKING)
            i = rng.randrange(len(observers))
            old = observers[i]
            new = ((old[0][0] + rng.choice((-1, 0, 1)), old[0][1] + rng.choice((-1, 0, 1))),
                   old[1])
            fill(c_live, terrain, old, -1)
            fill(c_live, terrain, new, +1)
            fill(c_snap, snap, old, -1)
            fill(c_snap, snap, new, +1)
            observers[i] = new
        want_snap, want_live = {}, {}
        for o in observers:
            fill(want_snap, snap, o, +1)
            fill(want_live, terrain, o, +1)
        if nonzero(c_snap) != nonzero(want_snap) or any(v < 0 for v in c_snap.values()):
            bad_snap += 1
        if nonzero(c_live) != nonzero(want_live):
            leaks_live += 1
    if bad_snap:
        fails += 1
        print("  [9] FAIL: snapshot counts drifted in %d of 25 trials" % bad_snap)
    elif not leaks_live:
        fails += 1
        print("  [9] FAIL: the pre-v6 live rule never leaked -- the fixture is too weak")
    else:
        print("  [9] snapshot keeps fog counts balanced across terrain edits (25 trials); "
              "the pre-v6 live rule leaked in %d: ok" % leaks_live)

    # 10. v8: a lone Rock hex off the grid's six lines casts a shadow that widens with
    #     distance (the two bent walks before v8 went round it and hid nothing).
    c, rock = (20, 20), (22, 20)
    hid = [(x, y) for x in range(12, 29) for y in range(12, 29)
           if 0 < _dist(c, (x, y)) <= 6 and not model_visible({rock: 8}, c, (x, y))]
    by_d = {d: sum(1 for h in hid if _dist(c, h) == d) for d in range(1, 7)}
    ok10 = (len(hid) == 8 and by_d[1] == by_d[2] == 0 and by_d[6] > by_d[3] > 0
            and model_visible({rock: 8}, c, rock))
    if not ok10:
        fails += 1
    print("  [10] lone off-line Rock hex at distance 2 hides %d hexes within 6 (by distance %s): %s"
          % (len(hid), by_d, "ok" if ok10 else "FAIL"))

    # 6. symmetry by construction: one function models both directions; the build
    #    asserts stub_fog/stub_unfog target the same cave entry (run it now).
    build()
    print("  [6] build-time symmetry assertion (shared los_core): ok")

    print("\n--test: %s" % ("ALL PASS" if not fails else "%d FAILURE(S)" % fails))
    sys.exit(1 if fails else 0)


# ============================================================================
def run_emulate():
    """v7: unicorn run of uv_hook (wipe and plain) + nohs against a fake map and player list.
    Engine calls are stubs that log the FLAG / G_INUV state they were reached with."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                                   UC_X86_REG_EDX, UC_X86_REG_ESP)
    cv = build()
    fails = []
    MAP, VMT, CONT, BCAST = 0x10000000, 0x10000E00, 0x10000100, 0x10000F00
    PL, PLT, PLI, STACK = 0x10001000, 0x10001100, 0x10001200, 0x55900F00

    def check(label, cond):
        print(("  ok   " if cond else "  FAIL ") + label)
        if not cond:
            fails.append(label)

    def run(pend, players):
        mu = Uc(UC_ARCH_X86, UC_MODE_32)
        for base, size in ((0x55700000, 0x200000), (0x55900000, 0x1000),
                           (0x10000000, 0x100000), (0x20000000, 0x10000)):
            mu.mem_map(base, size)
        for k in ALL_ORDER:
            mu.mem_write(cv[k][0], cv[k][1])
        stubs = {ARMYUNF: "unfog", INITMSG: "initmsg", GETLVL: "getlvl",
                 cv["snapreset"][0]: "reset", LOCKMCE: "lockmce", BCAST: "broadcast"}
        for va in stubs:
            mu.mem_write(va, b"\xC3")
        mu.mem_write(0x55778425, b"\xF4")           # back in vanilla: stop
        w32 = lambda va, v: mu.mem_write(va, struct.pack("<I", v))
        mu.mem_write(PEND, bytes([pend]))
        w32(G_CNT, 7)
        w32(T_CNT, 5)
        w32(MAP, VMT)
        w32(VMT + 0x68, BCAST)
        w32(MAP + 0x10, CONT)
        w32(CONT + 0x14, 2)                         # two map levels
        w32(MAP + 0x140, PL)
        w32(PL + 8, PLT)
        w32(PLT + 4, PLI)
        w32(PLT + 8, len(players))
        nxt = 0x10010000
        for i, armies in enumerate(players):
            if armies is None:
                continue                            # nil player slot
            P = nxt
            nxt += 0x1000
            w32(PLI + 4 * i, P)
            if armies == "nolist":
                continue
            w32(P + 0x28, P + 0x100)
            w32(P + 0x108, P + 0x200)
            w32(P + 0x204, P + 0x300)
            w32(P + 0x208, len(armies))
            for j, a in enumerate(armies):
                if a is not None:
                    addr, active, hs = a
                    w32(P + 0x300 + 4 * j, addr)
                    mu.mem_write(addr + 0x10, bytes([1 if active else 0]))
                    w32(addr + 0x20, hs)
        log = []

        def hook(uc, addr, size, _):
            name = stubs.get(addr)
            if name is None or name == "initmsg":
                return
            st = (uc.mem_read(FLAG, 1)[0], uc.mem_read(G_INUV, 1)[0])
            if name == "getlvl":
                uc.reg_write(UC_X86_REG_EAX, 0x20000000 + 0x100 * uc.reg_read(UC_X86_REG_EDX))
                return
            log.append((name, uc.reg_read(UC_X86_REG_EAX) if name in ("unfog", "reset") else 0)
                       + st)
            if name == "unfog":                     # a Delphi callee may trash these
                for r in (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX):
                    uc.reg_write(r, 0xDEAD0000)
        mu.hook_add(UC_HOOK_CODE, hook)
        mu.reg_write(UC_X86_REG_ESP, STACK)
        mu.reg_write(UC_X86_REG_EBX, MAP)
        mu.emu_start(cv["uv_hook"][0], 0x55778425, count=200000)
        rd = lambda va: mu.mem_read(va, 1)[0]
        state = dict(PEND=rd(PEND), FLAG=rd(FLAG), G_INUV=rd(G_INUV),
                     G_CNT=struct.unpack("<I", mu.mem_read(G_CNT, 4))[0],
                     T_CNT=struct.unpack("<I", mu.mem_read(T_CNT, 4))[0],
                     esp=mu.reg_read(UC_X86_REG_ESP), ebx=mu.reg_read(UC_X86_REG_EBX))
        return log, state

    PARTY, HSARMY, IDLE, PARTY2 = 0x10050000, 0x10051000, 0x10052000, 0x10053000
    players = [None,
               [(PARTY, True, 0), (HSARMY, True, 0x10060000), None, (IDLE, False, 0)],
               "nolist",
               [(PARTY2, True, 0)]]
    print("wipe (PEND=1):")
    log, st = run(1, players)
    check("broadcast, nohs, ResetFog x2, nohs, LockMapChangedEvent, back in vanilla",
          [e[0] for e in log] == ["broadcast", "unfog", "unfog", "reset", "reset",
                                  "unfog", "unfog", "lockmce"])
    check("zero-cache broadcast with FLAG=1", log[0][2] == 1)
    check("zeroing pass: only the active armies without a TArmyHS, FLAG=1",
          [(e[1], e[2]) for e in log[1:3]] == [(PARTY, 1), (PARTY2, 1)])
    check("ResetFog on levels 0 and 1 with FLAG=0",
          [(e[1], e[2]) for e in log[3:5]] == [(0x20000000, 0), (0x20000100, 0)])
    check("fresh pass: the same armies, FLAG=0 and G_INUV=1",
          [(e[1], e[2], e[3]) for e in log[5:7]] == [(PARTY, 0, 1), (PARTY2, 0, 1)])
    check("PEND consumed, FLAG clear, G_INUV left for uv_end",
          (st["PEND"], st["FLAG"], st["G_INUV"]) == (0, 0, 1))
    check("source and True Seeing lists cleared", (st["G_CNT"], st["T_CNT"]) == (0, 0))
    check("stack balanced, ebx still the map", (st["esp"], st["ebx"]) == (STACK, MAP))
    print("plain UpdateVisibility (PEND=0):")
    log, st = run(0, players)
    check("no wipe, no nohs", [e[0] for e in log] == ["lockmce"] and st["G_CNT"] == 7)
    print("no players:")
    log, st = run(1, [])
    check("wipe completes", [e[0] for e in log] == ["broadcast", "reset", "reset", "lockmce"])
    print("\n%s" % ("ALL OK" if not fails else "%d FAILED" % len(fails)))
    sys.exit(1 if fails else 0)


def disasm(data, va, title):
    try:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    except ImportError:
        return
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    print("   --- %s @0x%08X (%d B) ---" % (title, va, len(data)))
    for i in md.disasm(data, va):
        print("   %08X  %-7s %s" % (i.address, i.mnemonic, i.op_str))


def main():
    ap = argparse.ArgumentParser(
        description="Terrain LOS blocking (Earth/Rock) + fog rebuild on terrain change")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--undo", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--dis", "--show", action="store_true", dest="dis")
    ap.add_argument("--test", action="store_true",
                    help="pure-Python straight-line model vs the floating-point line and references")
    ap.add_argument("--emulate", action="store_true",
                    help="unicorn run of the rebuild's wipe and nohs (v7)")
    args = ap.parse_args()

    if args.test:
        run_test()
        return
    if args.emulate:
        run_emulate()
        return

    if not os.path.isfile(DLL):
        sys.exit("ERROR: not found: %s" % DLL)
    data = bytearray(open(DLL, "rb").read())
    cv = build()

    used = cv["_end"] - CAVE_VA
    print("build_los_terrain  blocking={%d,%d}  cave 0x%08X..0x%08X (%d B of %d)"
          % (BLOCKING[0], BLOCKING[1], CAVE_VA, cv["_end"] - 1, used, CAVE_LIMIT))
    used2 = cv["_end2"] - CAVE2_VA
    print("  cave 2 (True Seeing) 0x%08X..0x%08X (%d B of %d)"
          % (CAVE2_VA, cv["_end2"] - 1, used2, CAVE2_LIMIT))
    used3 = cv["_end3"] - CAVE3_VA
    print("  cave 3 (sight snapshot) 0x%08X..0x%08X (%d B of %d)"
          % (CAVE3_VA, cv["_end3"] - 1, used3, CAVE3_LIMIT))
    if used > CAVE_LIMIT or used2 > CAVE2_LIMIT or used3 > CAVE3_LIMIT:
        sys.exit("ERROR: cave overflows its reservation")
    for k in ALL_ORDER:
        va, b = cv[k]
        print("    %-10s 0x%08X  %4d B" % (k, va, len(b)))

    if args.dis:
        print()
        for k in ALL_ORDER:
            va, b = cv[k]
            disasm(b, va, k)
        print()

    # desired edits: (va, orig, new, label, kind)
    edits = []
    for name, va, ob, kind in SITES:
        nb = hook_bytes(kind, va, cv[STUB_FOR_SITE[name]][0], len(ob))
        edits.append((va, ob, nb, name, kind))
    for name, va in TRIG_SITES:
        ob = b"\xE8" + struct.pack("<i", INVMAP - (va + 5))
        nb = b"\xE8" + struct.pack("<i", cv["trig"][0] - (va + 5))
        edits.append((va, ob, nb, name, "call"))
    for name, va, vanilla_tgt, cave in CALL_SITES:
        ob = b"\xE8" + struct.pack("<i", vanilla_tgt - (va + 5))
        nb = b"\xE8" + struct.pack("<i", cv[cave][0] - (va + 5))
        edits.append((va, ob, nb, name, "call"))
    for name, va, ob, nb in RAW_SITES:
        edits.append((va, ob, nb, name, "raw"))

    def cur(va, n):
        return bytes(data[off(va):off(va) + n])

    # VMT+0x94 is handled apart from `edits`: v2 keeps it VANILLA. Recognised states:
    # VMT_ORIG (correct) and LEGACY_VMT (the v1 repoint -- both --apply and --undo
    # restore it to VMT_ORIG); anything else is foreign and aborts.
    vmt_cur = cur(VMT_SLOT, 4)
    if vmt_cur not in (VMT_ORIG, LEGACY_VMT):
        sys.exit("ABORT: VMT+0x94 slot @0x%08X is FOREIGN (%s) -- refusing to touch."
                 % (VMT_SLOT, vmt_cur.hex().upper()))

    # the hand edit at 0x557721BE must be intact whatever we do
    hand_ok = cur(HAND_EDIT_VA, len(HAND_EDIT)) == HAND_EDIT
    if not hand_ok:
        sys.exit("ABORT: the sight+2 hand edit @0x%08X is NOT the expected bytes (%s) -- "
                 "the ExploreArea region has changed; re-measure before touching it."
                 % (HAND_EDIT_VA, cur(HAND_EDIT_VA, 6).hex().upper()))

    if args.verify or (not args.apply and not args.undo):
        allok = True
        for va, ob, nb, lbl, kind in edits:
            c = cur(va, len(ob))
            if c == nb:
                st = "LOS"
            elif c == ob:
                st, allok = "original", False
            elif is_ours_hook(kind, va, c, len(ob)):
                st, allok = "LOS (stale layout -- run --apply)", False
            else:
                st, allok = "FOREIGN", False
            print("  %-20s 0x%08X  %-14s %s" % (lbl, va, c.hex().upper(), st))
        cave_ok = all(cur(cv[k][0], len(cv[k][1])) == cv[k][1]
                      for k in ALL_ORDER)
        vmt_ok = vmt_cur == VMT_ORIG
        print("  %-20s 0x%08X  %-14s %s" % ("vmt_slot", VMT_SLOT, vmt_cur.hex().upper(),
              "vanilla (correct)" if vmt_ok else "LEGACY v1 repoint -- run --apply"))
        print("  caves match: %s" % cave_ok)
        print("  hand edit @0x%08X intact: %s" % (HAND_EDIT_VA, hand_ok))
        print("\nSTATUS: %s" % ("APPLIED and intact" if (allok and cave_ok and vmt_ok)
                                else "NOT applied (or partial/legacy) -- run --apply"))
        return

    if args.undo:
        reloc_check(data)
        n = 0
        for va, ob, nb, lbl, kind in edits:
            c = cur(va, len(ob))
            if c == nb or is_ours_hook(kind, va, c, len(ob)):
                data[off(va):off(va) + len(ob)] = ob
                n += 1
            elif c == ob:
                pass                     # already original
            else:
                sys.exit("ABORT undo: %s @0x%08X is FOREIGN (%s) -- refusing to guess."
                         % (lbl, va, c.hex().upper()))
        data[off(VMT_SLOT):off(VMT_SLOT) + 4] = VMT_ORIG   # vanilla whichever state
        data[off(CAVE_VA):off(CAVE_VA) + CAVE_LIMIT] = b"\x00" * CAVE_LIMIT
        data[off(CAVE2_VA):off(CAVE2_VA) + CAVE2_LIMIT] = b"\x00" * CAVE2_LIMIT
        data[off(CAVE3_VA):off(CAVE3_VA) + CAVE3_LIMIT] = b"\x00" * CAVE3_LIMIT
        if cur(HAND_EDIT_VA, len(HAND_EDIT)) != HAND_EDIT:
            sys.exit("BUG: undo would damage the hand edit -- not writing.")
        write_atomic(DLL, data)
        print("UNDO: restored %d site(s) + VMT slot, zeroed 0x%08X..0x%08X. "
              "No backup touched; hand edit left intact." % (n, CAVE_VA, CAVE_VA + CAVE_LIMIT))
        return

    # ---- apply path ----
    # Verify-before-write: EVERY site must individually be original or ours (v1 or v2);
    # any foreign byte-run aborts. Mixed original/ours overall is the expected v1->v2
    # migration state (hooks ours, trig sites still original, VMT legacy).
    reloc_check(data)
    for va, ob, nb, lbl, kind in edits:
        c = cur(va, len(ob))
        if c not in (ob, nb) and not is_ours_hook(kind, va, c, len(ob)):
            sys.exit("ABORT: %s @0x%08X is FOREIGN (%s) -- inspect before writing."
                     % (lbl, va, c.hex().upper()))
    fresh = (all(cur(va, len(ob)) == ob for va, ob, nb, _, _ in edits)
             and vmt_cur == VMT_ORIG)
    done = (all(cur(va, len(ob)) == nb for va, ob, nb, _, _ in edits)
            and vmt_cur == VMT_ORIG)
    if fresh:
        zone = cur(CAVE_VA, CAVE_LIMIT)
        if zone != b"\x00" * CAVE_LIMIT:
            sys.exit("ABORT: cave zone 0x%08X is not zero -- someone else owns it" % CAVE_VA)
    # cave 2 (v5) is claimed on its first write, fresh or re-tune: zero or ours only.
    payload2 = bytearray(CAVE2_LIMIT)
    for k in CAVE2_ORDER:
        va, b = cv[k]
        payload2[va - CAVE2_VA: va - CAVE2_VA + len(b)] = b
    zone2 = cur(CAVE2_VA, CAVE2_LIMIT)
    if zone2 != b"\x00" * CAVE2_LIMIT and zone2 != bytes(payload2):
        sys.exit("ABORT: cave 2 zone 0x%08X is neither zero nor this script's payload -- "
                 "someone else owns it (or an older cave-2 layout: --undo first)" % CAVE2_VA)
    # cave 3 (v6): same rule.
    payload3 = bytearray(CAVE3_LIMIT)
    for k in CAVE3_ORDER:
        va, b = cv[k]
        payload3[va - CAVE3_VA: va - CAVE3_VA + len(b)] = b
    zone3 = cur(CAVE3_VA, CAVE3_LIMIT)
    if zone3 != b"\x00" * CAVE3_LIMIT and zone3 != bytes(payload3):
        sys.exit("ABORT: cave 3 zone 0x%08X is neither zero nor this script's payload -- "
                 "someone else owns it (or an older cave-3 layout: --undo first)" % CAVE3_VA)
    # non-fresh: the whole 0x800 reservation was claimed (zone-zero-verified) by the
    # first apply; the hook checks above prove the install is ours, so rewriting the
    # full reservation in place is safe (in-place re-tune convention).

    caves_ok = all(cur(cv[k][0], len(cv[k][1])) == cv[k][1]
                   for k in ALL_ORDER)
    if done and caves_ok:
        print("Already applied and up to date -- nothing to do.")
        return

    if not args.apply:
        print("DRY RUN (state: %s) -- re-run with --apply to commit."
              % ("original" if fresh else "applied, cave differs (re-tune)"))
        return

    # Backup ONLY from a positively-verified original state -- never from our own
    # output (undo and re-tune paths take none).
    # "fresh" only proves THIS script's sites are original -- after --undo that is exactly
    # the state this script produced over a DLL carrying every other feature. So the
    # snapshot also requires a byte-match against the vanilla root copy.
    vanilla = os.path.join(os.path.dirname(GAME), os.path.basename(DLL))
    if (fresh and not os.path.exists(BAK) and os.path.isfile(vanilla)
            and open(vanilla, "rb").read() == bytes(data)):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        shutil.copy2(DLL, BAK)
        print("backup -> %s" % os.path.basename(BAK))

    payload = bytearray(CAVE_LIMIT)
    for k in CAVE_ORDER:
        va, b = cv[k]
        payload[va - CAVE_VA: va - CAVE_VA + len(b)] = b
    data[off(CAVE_VA):off(CAVE_VA) + CAVE_LIMIT] = payload
    data[off(CAVE2_VA):off(CAVE2_VA) + CAVE2_LIMIT] = payload2
    data[off(CAVE3_VA):off(CAVE3_VA) + CAVE3_LIMIT] = payload3
    for va, ob, nb, _, _ in edits:
        data[off(va):off(va) + len(ob)] = nb
    data[off(VMT_SLOT):off(VMT_SLOT) + 4] = VMT_ORIG   # v2: slot stays vanilla
    if bytes(data[off(HAND_EDIT_VA):off(HAND_EDIT_VA) + len(HAND_EDIT)]) != HAND_EDIT:
        sys.exit("BUG: apply would damage the hand edit -- not writing.")
    try:
        write_atomic(DLL, data)
    except PermissionError:
        sys.exit("ERROR: %s is locked. Kill AoW/AoWCompat/AoWDevEd/AoWEd and retry."
                 % os.path.basename(DLL))
    print("APPLIED (%s). Revert with --undo (surgical)." % ("fresh" if fresh else "re-tune"))
    print("Status: applied, untested -- needs the user's in-game test.")


if __name__ == "__main__":
    main()
