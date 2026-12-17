#!/usr/bin/env python3
r"""
AoW1 mod -- Shipyard gold income from adjacent water: THE FLOOD RULE (2026-11-16), with
THE LAND WEIGHTING (2026-12-15; Lava and Border made neither land nor water 2026-12-17).

Every finished shipyard floods the water around it, one hex at a time, always taking the
nearest free hex it can reach through water it already holds; a flood stops at water any
other shipyard holds. Each of your other shipyards within FLOOD_RADIUS (6) hexes slows a
shipyard's flood: one to 2/3 speed, two to 1/2, k to 2/(2+k). When no flood can move, a
shipyard earns 1 gold per HEXES_PER_GOLD (25) of value it holds, plus the idle bonus -- and
a held hex is worth VALUE_BASE (1) plus one for each land hex beside it.

  seeds         = the free water among the yard's own hex and its six neighbours, dist 0
  cost(yard)    = COST_BASE (2) + your other shipyards on its level within 6 hexes
                  (independents -- owner 0 or 0xFF -- slow nobody and are slowed by none)
  each tick     every yard gains TICK_CREDIT (2); then rounds: every yard whose credit
                covers its cost proposes the head of its queue (FIFO by distance, held
                hexes skipped); a hex wanted by several goes to the smallest key
                (dist * 8 + seeds beside the yard) * m + ((slot - tick) mod m); the winner
                pays its cost and queues the hex's free water neighbours at dist + 1
  value(hex)    = VALUE_BASE (1) + its in-bounds neighbours that are land
                  (neither water nor Ice, Cave Ice, Chasm, Sky, Lava or Border, which
                  are neither land nor water; off-map is nothing)
  gold(yard)    = value held div HEXES_PER_GOLD
  paid(yard)    = gold + Round(gold / 4)  when the yard is idle, else gold

Owner rulings, 2026-11-16, in a design session on corner spam (spec:
shipyard-income-spec.md in the side-session notes): each hex controlled by one shipyard;
a flood that runs faster through narrow water ("it's fine for this to completely cut off
shipyards if you build loads in a narrow river"); allied shipyards inconveniencing each
other when placed close. The tie key's "fewer seeds first" term keeps a yard wedged between
two others on a straight shore -- it touches one water hex, which both neighbours also touch
-- from being shut out at the first tick. This rule replaced two earlier ones the same day:
the push rule (hexes shared in proportion to pushes that halved every 20 hexes) and the
2026-08-26 rule (each body's area div 12, split evenly per shipyard).

The last line is vanilla's merchandise bonus, TProductionPlace.GetIncome 0x557BE51C..
0x557BE54A, reproduced in `entry` (see THE IDLE BONUS below).

The knobs, each defined once: HEXES_PER_GOLD (25; 10 as shipped, 5 from 2026-08-26, 12
from 2026-10-14, 15 from 2026-12-02, 25 from 2026-12-15 with the land weighting), FLOOD_RADIUS,
COST_BASE and TICK_CREDIT. verify_cave check 8 reads
HEXES_PER_GOLD back off `entry`'s one divide and check 11 reads the other three off
flood_build; --sim derives its checks from them, except the owner's examples, pinned at
12, 6, 2 and 2.

RULES (all user-decided; do not "improve" them in this cave):
  * independent shipyards flood like any other and slow nobody. Independent is owner 0,
    the neutral player (type 4 at setup, first in the turn order, race unset; what maps
    give their derelicts), or 0xFF, no owner. An 0xFF yard keeps nothing (`entry` pays
    it 0); an owner-0 yard's gold goes to the neutral player, as under every earlier
    revision;
  * razed and under-construction shipyards neither flood nor earn;
  * a captured yard changes who slows whom at once (owner is in the signature);
  * water is terrain [field+0x14] in {0x00 Water, 0x0A CaveWater} EXACTLY -- overlay
    ignored (so a bridged hex still counts), Ice(6) is NOT water, and on this install
    0x0E is SKY / 0x0B is CHASM (build_chasm_sky_movement.py), so the historical
    "water family" {0,6,0x0A,0x0E} would be catastrophically wrong;
  * LAND (2026-12-15) is every other terrain but {Ice 6, Cave Ice 0x0D, Chasm 0x0B, Sky
    0x0E, Lava 9, Border 0x0F}: it adds 1 to each water hex beside it. Those six are
    neither land nor water (owner, 2026-12-17). See THE LAND WEIGHTING below;
  * floods never cross map levels (the engine's HN walk record has no L field);
  * at most MAX_LMEM (256) yards flood per level, the first by sub-list order; the rest
    neither flood nor earn (documented degradation, never reached in practice);
  * zero income shows nothing (all four vanilla display gates hide at 0) -- accepted.

================================================================================
THE HOOK -- two 4-byte data writes, both in TShipyard's VMT (0x557C715C)
================================================================================
  0x557C7350   TShipyard VMT +0x1F4  GetIncome   0x557BE500 -> CAVE entry
  0x557C7158   TShipyard VMT -0x04   Destroy     0x557BE1A8 -> CAVE on_destroy
               (TProductionPlace.Destroy, inherited; see THE DESTRUCTOR WRAPPER)

  *** 0x557C7388 (VMT +0x22C GetBaseIncome, = 0x557C75D0 `xor eax,eax; ret`) IS NOT
      TOUCHED, AND MUST NOT BE. *** Twelve `call [reg+0x22C]` consumers change
  GAMEPLAY on a non-zero base income: AoW.exe 0x00440AD3 adds a Merchandise item to
  the shipyard's production queue, 0x0043F33F enables a production-screen control,
  TProductionPlace.GetCurrentActivityText 0x557BE8AD flips the Realm column to
  "Producing Merchandise", and TProductionPlace.ListIncomeInfo 0x557BE59C opens a
  latent nil-deref at 0x557BE643. Hooking GetIncome instead leaves every one of them
  reading 0. Replacing GetIncome also replaces its +25%-when-idle branch, so `entry`
  re-implements that branch on the water income.
  The two display surfaces this costs -- the map structure-info panel's gold row and the
  Realm window's income list -- are fixed exe-side by build_shipyard_income_display.py.
  Nothing in this script needs to change for them.

Contract of the replaced virtual: IN eax = Self, no args. OUT eax = gold (>= 0).
Preserves ebx/esi/edi/ebp/esp/DF. Terminates with a bare `ret` (never `ret n`).

================================================================================
THE IDLE BONUS -- vanilla's, applied to the water income (2026-10-14)
================================================================================
Vanilla TProductionPlace.GetIncome (byte-identical live and pristine):

  557BE516  call [edx+0x230]        GetMagicSphere -- TShipyard inherits 0x557BE228
                                    `mov al,8`, so the test below always passes; the
                                    cave does not repeat it
  557BE520  mov  edi,[ebx+0x44]     the TProductionControl
  557BE523  cmp  byte [edi+0x20],2  status: 0 pcsIdle, 1 pcsWaiting, 2 pcsProducing
  557BE527  jne  bonus              (RTTI TProductionControlStatus 0x5570A42C)
  557BE529  GetItem([edi+0x14], 0)  TProductionQueue.GetItem 0x5575C80C, nil out of range
  557BE533  cmp  dword [eax+8],0xA  item 0 is Merchandise -> bonus, else none
  557BE539  bonus: esi += Round(base * 0.25)   (float at 0x557BE554 = 0x3E800000)

`entry` does the same on the water income, after its divide: bonus unless the
status is pcsProducing with a non-Merchandise item at the head of the queue. Two
guards vanilla lacks, both resolving to "no bonus": a nil production control, and a
nil GetItem result while producing (vanilla would dereference it).
Round is done in integers, not on the FPU: q = g shr 2, r = g and 3, +1 when r = 3 or
(r = 2 and q odd). That is System.@ROUND's round-half-to-even at the default control
word, without depending on the control word. Consequence at small incomes:
g = 1..2 get +0, g = 3..5 get +1, g = 6 gets +2 (1.5 rounds to 2), g = 10 gets +2.
A shipyard building a ship therefore shows less than an idle one, as in vanilla.

================================================================================
THE LAND WEIGHTING (2026-12-15) -- a hex is worth more beside land
================================================================================
Owner: "I'd like water hexes to be more lucrative for each land hex they have adjacent to
them. For example, a 1-hex island would double the value of all water hexes around it,
while a thin 1-hex river's hexes would be 5x value -- the 1x base value, plus 4x for the
four adjacent land tiles." Asked what counts as land: "exclude chasm, sky, and ice. And
change the rate from 1/15 to 1/25. You would also change the manual in full." The flood
itself is untouched ("the existing flood fill is fine"): who holds what is decided exactly
as before; only what a held hex is WORTH changed, and the rate.

  value(hex) = VALUE_BASE (1) + the number of its in-bounds neighbours that are land
  land       = any terrain that is neither water {0x00, 0x0A} nor NOT_LAND
               {Ice 6, Cave Ice 0x0D, Chasm 0x0B, Sky 0x0E, Lava 9, Border 0x0F}
  gold       = value held div HEXES_PER_GOLD (25)

So the owner's two examples: the six water hexes round a one-hex island are worth 2 each
(1 before); a hex of a one-hex-wide river has land at two hexes on each side and is worth
5 (and 6 at the river's two ends, where the hex beyond the end is land too). Open sea
stays at 1.

TWO POINTS THE RULING LEFT TO READING -- settled by the owner, 2026-12-17: "Cave Ice
counts as ice, lava and border don't count as land, but also don't count as water."
  * Cave Ice (0x0D) is ice: excluded, as first built.
  * Lava (9) and Border (0x0F, the ring at a map's edge) are NEITHER. As first built
    (2026-12-15 to 2026-12-17) both counted as land, so a lava shore and the map's edge
    raised the value of the water beside them. Now they add nothing to it and no flood
    crosses them, exactly like ice and chasm. The whole change is their two entries in
    NOT_LAND: two more compares in the marking loop, ten bytes. To count either as land
    again, remove it from NOT_LAND and --apply.
  An off-map neighbour is nothing (not land).
  The manual states the same rule (build_ziggurat_manual.py, NEWMECH_SHIPYARD).

HOW IT IS BUILT -- through the label array, so the flood never reads terrain:
  * build_t1's marking loop, which already reads every cell's terrain once a day, stores
    LAND_MARK (0xFFFE) on every land cell. Water is still 0xFFFF; ice, cave ice, chasm,
    sky, lava and border stay 0, which now means "neither".
  * fb_ring (page 2), the one neighbour walk, counts a LAND_MARK neighbour into a new
    frame slot [ebp+0x100] instead of queueing it; FRAME grew 0x100 -> 0x110 (it was full).
  * the claim step adds that count to the yard's PH_ACC right after fb_ring, on top of
    the 1 it books for the hex.
  * MAX_REGION_ID dropped 0xFFFE -> 0xFFFD so that no water region can ever carry the land
    marker's value (it could in the degenerate limit: 30 levels x 0x8000 cells).
  The alternative -- reading each neighbour's terrain byte in fb_ring -- costs a stride walk
  per claimed hex and needs the level's field base and stride in the flood frame. It was
  not taken. One more reason: the labels are the DAY's view. A hex frozen at noon is still
    water to the flood until the next labelling, and with labels its neighbours' weights
  come from the same morning's picture; with live terrain reads they would not.
  Consequence, checked in --sim and --emulate: a terrain change reaches the WEIGHT at the
  next day's labelling, exactly as it reaches the water test today.
  The overlay (build_shipyard_overlay.py) reads only the owner arrays, so it is untouched.
  In play nothing shows a hex's value; the gold simply follows.

Sizes: page 1 +48 B over the build before the weighting (build_t1 1096 -> 1130 on
2026-12-15, -> 1140 on 2026-12-17; build_t2, harvest and on_destroy move up by two 0x10
steps, on_destroy 0x558228B0 -> 0x558228D0 -> 0x558228E0, so the VMT's vmtDestroy slot
changes with --apply), page 2 +59 B (flood_build 2395 -> 2454; the 2026-12-17 change
leaves page 2 as it was, byte for byte). Page 2's jump table and the addresses before
build_t1 are unchanged. Nothing outside the cave refers to the blocks that move: the
module was scanned for rel32 and absolute references into them, and only the VMT slot
holds one.

NOT TESTED IN GAME (the launch test is all that is run here). The risks: the emulator runs
the same bytes on a fake engine, so what it cannot see is the real one -- e.g. a level
whose terrain byte holds something outside 0..0x0F (it would count as land, as anything
unnamed does), and the per-day cost of six more compares per land cell in build_t1
(unmeasured; the pass is already a full sweep of every hex).

================================================================================
THE CAVE -- two pages
================================================================================
Page 1, 0x55822000..0x55822FFF (exclusive since 2026-08-26):
  0x55822000  table      0x80  the engine's OWN per-parity neighbour deltas, dumped
                               from HSEPack.dpl 0x5562E250/0x5562E290 at build time
                               and asserted byte-for-byte (never referenced across
                               DPLs by absolute address -- both modules rebase)
  entry        the GetIncome replacement: guards, `ensure`, this yard's units by pointer
               lookup in the sub-list, the one divide, the idle bonus
  ensure       two-tier cache validation, calls the builders
  build_t1     water and land marking (THE LAND WEIGHTING) + iterative BFS labelling
               (expensive, once per game day)
  build_t2     GetCount, the harvest when needed, THE SIGNATURE CHECK, flood_build when
               it fails
  harvest      the ONLY registry sweep: TStructureControl -> an array of TShipyard*,
               re-run only when GetCount moves or the tier-1 key changes
  on_destroy   TShipyard's destructor wrapper (THE DESTRUCTOR WRAPPER)

Page 2, 0x558A8000..0x558A9FFF (exclusive since 2026-11-16, measured zero, no .reloc):
  0x558A8000  jtab   0x20  the fixed jump table other scripts call (ebx = load delta):
                           +00 jmp ensure; the rest int3
  sig_of       a yard's signature: owner byte while it floods, else SIG_OUT / SIG_NIL
  lvl_of       the level a yard floods on, or -1
  flood_build  THE FLOOD PASS (counts, layout, member records, per level: costs, seeds,
               ticks of rounds; then the signature)

  Page 1 neighbours BELOW, as of 2026-08-26 -- re-derive rather than trust: build_los_terrain.py
  0x55820000..0x55820800, build_caster_cost.py 0x55820800..0x55820FFF,
  build_dispelmagic5.py 0x55821000..0x558213FF. Page 2 sits in the free run between
  build_wheeled.py (to 0x558A02FF) and build_heroicchoice_data.py (from 0x558B0000).
  NOT 0x55880000: that is zero but inside build_sky_parallax.py's exclusive
  0x55852200..0x55899FFF -- read the ownership table, not the bytes.

Mutable state: BSS page slack header at 0x558FAB00, all 0x100 bytes of the window
0x558FAB00..0x558FABFF (the three per-level arrays have 30 slots since 2026-11-01, W
and H as bytes; H_PUSH took the last dword on 2026-11-16). BSS has no file backing
(raw size 0), so nothing is written to disk for it and it is zero at load. The window
stops at 0x558FAC00, build_terror_oncepercombat.py's F_SIDE. THE HEADER IS FULL: new
state goes in the flood block.

  BSS NEIGHBOUR SURVEY (re-measured 2026-08-26 by grepping BOTH patch trees; the
  earlier version of this block understated Inioch's claims).
    ours (build_scripts/): 0x558FA040/44/48 are the engine's own globals, then
      0x558FA800..0x558FA870, 0x558FA900, 0x558FA940..0x558FA960, 0x558FAA00,
      0x558FAA01 (build_los_terrain, PENDING).  Highest claim below us: 0x558FAA01.
    Inioch's tree:
      0x558FA800..0x558FAA00   32 x 16 B retaliation mark table (an earlier revision
                               was 32 x 12 B ending at 0x558FA980, and its phase-2
                               scratch sat AT 0x558FA980 -- both are claimed)
      0x558FA810               weakness-ability id table (inside the above)
      0x558FA8F0               spring-of-life diagnostics (inside the above)
      0x558FAA00 (+0x20)       scratch, counter at +0x20 -> ends 0x558FAA24
      0x558FAF20..0x558FAF24   per-combat AI-spell flags + the two damage flags
      0x558FAF40               abilitydata guard recorder
      0x558FAF60 (+0x24)       diagnostic recorder, 14 dwords -> ends ~0x558FAF98
      0x558FAFA0..0x558FB000   12 x 12 B mark table, runs to the BSS page end
  So the occupied spans are 0x558FA800..0x558FAA24 and 0x558FAF20..0x558FB000, and
  our window 0x558FAB00..0x558FABFF sits in the clear gap between them either way.

Bulk storage is the Delphi heap, TWO blocks, each grown on demand and never freed:
  * build_t1's block (H_HEAP): labels[] (2 B/cell, per level: 0 neither, 0xFFFF water
    unlabelled, 1..MAX_REGION_ID water region, LAND_MARK land), the BFS queue, area[],
    count[] (no longer read since 2026-11-16), and the cached shipyard sub-list
    (MAX_YARDS dwords). Worst case ~1.1 MB at the 0x8000-cells-per-level ceiling; a
    real 127x127x3 map is ~550 KB.
  * the flood block (H_PUSH): a header (PH_CAP, PH_VALID, PH_KEY, PH_N, two dwords
    reserved for build_shipyard_overlay.py, PH_NMEM, PH_GEN -- +1 at the end of every
    flood pass, the overlay's cache key -- and the per-level table PH_LT: owner-array
    offset, first member, member count), then yards[] as last built (PH_PPTR), the
    signatures (PH_SIG), the value per yard (PH_ACC, the land weighting included), the
    member records per level in
    sub-list order (PH_MEM), the per-member queue, credit, cost and seed arrays, and from
    PFIXED one u16 owner array per level that has members (slot + 1, 0 = free) -- what
    the overlay draws -- then scratch: 8 B per cell (round stamp, best key) and the
    queue pool, 16 B per entry, 6 per cell plus 7 per member. About 1.3 MB on a 127x127
    level.

POSITION INDEPENDENCE (mandatory -- AoWEPACK.dpl never loads at its preferred base):
every block starts `push.. / call $+5 / pop ebx / sub ebx, <link-time VA>` so ebx is
the load delta, and every global is reached as [ebx + <link-time VA>]. There is not
one bare absolute memory operand in the cave; asserted at build time by scanning the
capstone listing. Every call/jmp is rel32 inside the module.

================================================================================
CACHING -- two tiers, and why the tiers are split
================================================================================
Naive recompute-per-call is catastrophic. TPlayer.UpdateIncome 0x55751F88 calls
Income() on EVERY registered source it holds (the loop 0x55751FA9-0x55751FC4,
`call [vmt+0x50]` per entry), so ONE UpdateIncome already costs Y shipyard
evaluations. Multiply that by however many UpdateIncome calls an event drives and
by the per-evaluation cost, and the shape is O(N * Y * <per-evaluation>).

  HOW BAD IS THE REGISTRATION STORM, REALLY -- measured statically 2026-08-26.
  RegisterIncomeSource 0x55752068 only calls UpdateIncome when the player's update
  lock [player+8] is zero (0x5575208B `cmp dword ptr [ebx+8],0` / `jne`), and
  TPlayer.EndUpdate 0x55751EC8 calls UpdateIncome once at +0x22 when the lock drops
  back to zero. So the question is whether map load holds that lock. IT DOES:

      TAoWHSMap.MsgProc 0x55778498, message 0x20000008 (the activate message)
        557784C1  call TPlayerList.BeginUpdate   -- +1 on EVERY player's [+8]
        55778500  call HSEngine.THSMap.MsgProc   -- dispatches the activate down to
                                                    every map object, i.e. this is
                                                    where TProductionPlace.Activate
                                                    0x557BEE9C -> RegisterIncomeSource
                                                    fires, once per structure
        55778522  call TPlayerList.EndUpdate     -- one UpdateIncome per player

  (TAoWHSMap.Activate 0x55778000 runs inside that window too, and its own
  BeginUpdate/EndUpdate pair at +0x109/+0x114 is EMPTY -- two adjacent calls with
  nothing between them, so it is a refresh trigger, not a second wrapper.)
  => the map-load registration storm collapses on its own: ONE UpdateIncome per
  player, not one per structure. The O(N*Y*S) map-load catastrophe is not real.

  It is NOT dead scope, though. A brute E8 scan of the whole CODE section (run
  against the live DLL and against Modding Resources/AoWEPACK_original_backup.dpl --
  identical six hits in both) finds SIX direct callers of TPlayer.UpdateIncome
  0x55751F88, of which THREE have no lock gate at all:

      site       enclosing function                             lock-gated?
      5574B6FD   AoWE.TDisbandUnitTE.Execute           +0x269   NO
      55751EEA   AoWE.TPlayer.EndUpdate                +0x22    n/a: this IS the
                                                                lock-release path
      55752093   AoWE.TPlayer.RegisterIncomeSource     +0x2B    yes -- 5575208B
                                                                cmp [ebx+8],0 / jne
      557520BA   AoWE.TPlayer.UnregisterIncomeSource   +0x1E    yes -- 557520B2
                                                                cmp [ebx+8],0 / jne
      557A61AB   Crops.TPlayerCropStructure.SetIncome  +0x2F    NO
      557BED10   PrdPlace.TProductionPlace.Update      +0x2C    NO

  So the ungated set is exactly {TProductionPlace.Update, TDisbandUnitTE.Execute,
  TPlayerCropStructure.SetIncome}. The tests guarding the Crops and Disband sites are
  on structure state and owner (SetIncome: 557A6180 `cmp dl,[esi+0x3c]`, 557A6191
  `cmp bl,0xFF`), never on the update lock [player+8].

  *** TProductionPlace.SetPlayer 0x557BF0BC IS NOT ONE OF THEM. *** An earlier
  version of this block named it as the second ungated direct caller. It is neither
  direct nor ungated: the bytes at 0x557BF0BC are `E8 A7 2F F9 FF` -> 0x55752068
  TPlayer.RegisterIncomeSource, which is itself gated at 0x5575208B. Recorded because
  it is a tempting re-derivation (a method called SetPlayer plainly does touch income
  registration on capture) and because designing around a gate that does not exist
  there, while missing the two real ungated drivers, is the concrete cost.

  TProductionPlace.Update remains the live one: S structures each driving one
  UpdateIncome, each sweeping Y income sources, is O(S * Y * <per-evaluation>). With
  a full registry walk per evaluation that is O(S^2 * Y). Hence the cached sub-list
  below. The tier split and the sub-list are BOTH worth having, and the corrected
  inventory strengthens that case rather than weakening it -- three ungated drivers,
  not two. Only the specific "map load performs O(S^2) Income calls" claim in the
  first version of this header was wrong, and it is deleted rather than left
  standing.

  TIER 1 (the flood fill, expensive):  key = map ptr, [map+0x174] day counter,
      [container+0x14] level count, [level0+0x14] W*H, [level0+0x2C] field-array base.
      TPlayerControl.NewDay 0x55754DCB does `inc [map+0x174]` immediately before
      TPlayerList.BeginUpdate 0x55754DDC drives the income sweep, so the day key is
      already fresh when the sweep runs. Lazy rebuild on first miss covers save-load
      and map change for free.
  TIER 2 (build_t2, cheap):  NOT KEYED -- it runs on EVERY call: GetCount, the
      harvest when needed, then THE SIGNATURE CHECK. The flood block is reused only
      while its stored tier-1 key, its yard count, every yards[] pointer and every
      yard's sig_of() still match; sig_of re-reads [s+0x48] razed, [s+0x24] building,
      [s+0x04] field and [s+0x30] OWNER off the cached pointer. Any difference runs
      flood_build in the same evaluation. Membership must never be cached on a
      GetCount key: completing construction does not move the registry count --

          5575F13F  call dword ptr [ecx + 0x14C]   TStructure.SetRazed(false)
          5575F145  mov  byte ptr [ebx + 0x24], 0xFF   builder cleared IN PLACE

      -- there is no TStructureControl call anywhere in TStructure.BuildingDone. The
      2026-08-26 cave keyed its count pass on GetCount and paid a body twice its pot
      until the next day; the signature is what keeps completion, razing and capture
      live now.
  THE FLOOD PASS (flood_build): runs only when the signature check fails -- a new
      day, a map change, a yard built, finished, razed, captured or destroyed.
      Measured under --emulate on a 127x127 level with 14,383 water hexes and 40
      yards: about 10.5 million instructions (a few ms on a real CPU), against about
      1,000 for an evaluation that reuses the block.

  THE SHIPYARD SUB-LIST (what the tier-2 pass actually walks)
      The pass stays unconditional, but it no longer walks the whole structure
      registry. A full registry step is not cheap-and-flat:

          TStructureControl.GetStructure 0x55762364
            5576236E  mov eax,ebx / call 0x55762390   GetCount, on EVERY index
            55762379  mov eax,[ebx+8] / [eax+8] / [eax+4] / [eax+esi*4]
          TStructureControl.GetCount 0x55762390
            55762390  mov eax,[eax+8] / mov edx,[eax] / call [edx+0x54]   -- virtual

      i.e. 2 indirect calls + ~10 loads per registry entry, plus the ClassID virtual
      call the filter needs. So `harvest` does that walk ONCE and caches the
      resulting TShipyard* array in the heap block; the signature check then walks Y
      entries instead of S. O(S*Y*<walk>) becomes O(S*Y*Y).

      *** THE HARVEST CACHES POINTERS ONLY. *** Every membership byte is re-read on
      EVERY evaluation, off the cached pointers, by sig_of:
          [s+0x48] razed   [s+0x24] building   [s+0x04] map field   [s+0x30] owner
      The flood block caches the RESULT of a membership, and only for as long as the
      signature says nothing moved.

      Invalidation, in the order the cave tests it:
        * build_t1 clears H_YVALID (and H_YN) on entry, so ANY tier-1 key move (new
          map, new day, reallocated field array) forces a re-harvest before the
          sub-list is read again. This is mandatory, not belt-and-braces: build_t1 can
          ReallocMem the heap block, which moves the array the pointers live in.
          That is not left to this sentence -- verify_cave check 7 asserts on the
          ASSEMBLED BYTES that both stores exist in build_t1 and that both execute
          BEFORE the ReallocMem call site.
        * build_t2 calls GetCount exactly once per evaluation and re-harvests if it
          differs from H_YCOUNT, BEFORE anything in the sub-list is dereferenced. A
          structure entering or leaving the registry always moves that count by
          exactly one (TStructureControl.Register 0x5576244C does one list Add,
          Unregister 0x557624F8 one Remove), so any SINGLE lifecycle event landing
          between two evaluations is caught. GetCount alone does NOT catch a removal
          and an addition in the same gap -- see the next bullet.
        * on_destroy clears H_YVALID after every TShipyard is freed, so no evaluation
          can read a freed shipyard through yards[]. See THE DESTRUCTOR WRAPPER.
        * the list is capped at MAX_YARDS entries; on overflow the harvest stops
          scanning and caches the truncated list (documented degradation, not a
          crash). 1024 shipyards on one map is not reachable in practice.
        * a negative GetCount aborts the pass outright.

      Cost per evaluation: 1 GetCount (2 indirect calls) + O(Y) pointer and byte
      loads (the signature) + O(Y) for `entry`'s lookup; NO registry walk, NO flood,
      NO flood pass. The registry walk only happens on a registry-size change.

  *** GetCount -- OR ANYTHING ELSE THAT MOVES PER STRUCTURE -- MUST NEVER ENTER THE
  TIER-1 KEY. *** The structure registry grows one entry at a time during map load
  and shifts whenever a structure is created or destroyed in play; a label cache
  keyed on it would run a full flood pass per registry change -- the O(S * flood)
  catastrophe the tier split exists to avoid. Only TIER 2, the harvest and the flood
  pass (through the signature) may be eager; tier 1 stays keyed on exactly (map ptr, [map+0x174], [container+0x14],
  [level0+0x14], [level0+0x2C]).

  This is NOT enforced by this paragraph. It is enforced twice, mechanically:
    * `--sim` runs a MAP-LOAD STORM scenario (run_sim, `def storm`) that grows the
      yard list one registration at a time, evaluates every yard after each one, and
      asserts t1_runs == 1 across all 21 evaluations. The completion and razing
      scenarios CANNOT catch this regression -- they hold the yard list fixed and
      only flip membership bytes, so GetCount never moves and a per-structure key
      term never fires. QA demonstrated exactly that on 2026-08-26: a subclass with
      `len(self.yards)` in the tier-1 key passed all 35 of the old checks.
      `--sim` therefore also runs the storm against that exact regressed subclass
      (`_RegressedEngine`) and asserts it FAILS -- a guard nobody has watched fail is
      not a guard.
    * verify_cave asserts on the ASSEMBLED BYTES that GETCOUNT 0x55762390 is called
      zero times inside `ensure` and exactly once inside `build_t2` (and nowhere
      else in the cave), and that GETSTRUCT 0x55762364 appears only in `harvest`.
      Prose in a docstring stops nobody; a build-time abort does.
      (These count DECODED DIRECT-CALL TARGETS, not source strings, which is the
      right technique and stronger than a text match -- but it means an indirect call
      such as `mov edi, 0x55762390 / call edi` would pass unseen. There is none in
      this cave and none is wanted; the limit is recorded so nobody mistakes the
      assertion for a total ban on reaching those routines.)
    * verify_cave check 7 asserts, again on the assembled bytes, that build_t1 zeroes
      BOTH H_YVALID and H_YN and that both stores precede the single ReallocMem call
      site. That ordering is the use-after-free guard for the cached sub-list.

[level0+0x2C] is a deliberate strengthening beyond the spec's four key terms: the
field array is reallocated by TMapLevel.CreateMapFieldList on every new map / map
load, so it catches "File > New Map in AoWDevEd reuses the same map pointer with day 0
and identical dimensions". It cannot introduce an MP divergence -- it only makes
invalidation MORE eager, and only at map (re)creation, which every peer performs.

================================================================================
THE DESTRUCTOR WRAPPER -- the editor's Cut + Paste crash (fixed 2026-10-31)
================================================================================
Owner report 2026-10-31: cutting and pasting a shipyard in AoWzEd ends the editor with
"Oh dear, it's the end....". That is TMainForm's Application.OnException handler
(AoWzEd.exe 0x004281EC) for an EAccessViolation: ShowMessage, then Terminate.
Reproduced live on a Firmament shipyard on Snow beside Sky and on a Surface shipyard on
Grass beside Water, so terrain and level play no part: cutting and pasting any
player-owned shipyard crashes.

  Captured with re_tools/veh_capture.py --attach --census: AV reading 0x136 at
  0x558222A7, `movsx edx, byte ptr [ecx+0x12]` in regions_of (a block of the
  2026-08-26 layout, gone since 2026-11-16), with ecx = [s+0x04] =
  0x124. Chain: PasteHS -> THSMap.Place -> TProductionPlace.Activate (0x557BEF31) ->
  TPlayer.RegisterIncomeSource -> UpdateIncome -> Income -> entry -> ensure ->
  build_t2 -> regions_of. s was the CUT shipyard, already freed: its first dwords were
  Delphi free-list links and a block size.

  Why GetCount missed it: Cut frees the shipyard (registry N -> N-1), Paste registers a
  new one (back to N), and nothing evaluates income in between, so build_t2 saw
  GetCount == H_YCOUNT, skipped the harvest and walked the stale pointer.

  The fix: TShipyard's vmtDestroy slot (VMT -4, 0x557C7158) points at on_destroy.
  TShipyard has no subclasses and inherits TProductionPlace.Destroy 0x557BE1A8;
  on_destroy calls it and THEN clears H_YVALID. Every free of a TShipyard goes through
  that slot (TObject.Free, and a constructor's failure path), so the next evaluation
  re-harvests and yards[] never holds a freed shipyard. The clear comes after the call
  because the destructor deactivates the shipyard: if anything in it evaluates income,
  that evaluation may re-harvest while the dying yard is still registered, and a clear
  made before the call would leave that harvest valid. Cost: one re-harvest after any
  shipyard is destroyed. on_destroy returns the destructor's eax and preserves
  ebx/esi/edi/ebp. verify_cave check 10 pins its shape; --sim's cut-and-paste
  scenario fails against an engine without it.

================================================================================
GUARDS -- every one returns `xor eax,eax; ret`, which is exactly vanilla
================================================================================
G1  self nil                       G9   level count < 1 or > MAX_LEVELS
G2  [self+0x48] == 1  razed        G10  registry [map+0x100] nil
G3  [self+0x24] != 0xFF  building  G11  per level: level nil, [+0x2C] nil, [+0x28] < 4,
G4  [self+0x30] == 0xFF  unowned        W < 1, H < 1, W or H > 255, W*H > 0x8000,
      (PAYEE ONLY -- see below)         [+0x14] != W*H -> that level is treated as
G5  [self+0x04] == 0  no map field      EMPTY (lvl_of refuses it), the pass goes on
G6  busy latch                     G12  lvl_of: movsx L, reject L < 0, L >= nlevels,
G7  map global 0x558FA040 nil           an empty level
G8  container [map+0x10] nil       G13  flood_build: every seed and neighbour clamped
G16 ReallocMem nil -> no income         to the level before any index
    (t1: "built and empty";        G14  a yard not found in the sub-list earns 0
    flood_build: PH_VALID stays 0) G15  flood_build: pool appends stop at its capacity
                                        (6 per cell + 7 per member, which it never
                                        reaches); ticks stop at TICK_LIMIT
G17 sub-list: GetCount < 0 aborts the pass; H_YVALID == 0 or GetCount != H_YCOUNT
    forces a re-harvest BEFORE any cached pointer is read; a nil entry is skipped;
    the harvest stops at MAX_YARDS
G18 flood block: PH_VALID != 1 -> `entry` pays 0; per level at most MAX_LMEM members

  *** THE TWO MEMBERSHIP TESTS ARE DIFFERENT AND CONFLATING THEM IS THE PREDICTED BUG.
      flooder  = [s+0x48] != 1  &&  [s+0x24] == 0xFF  &&  field      (NO +0x30 test)
      payee    = that, PLUS [s+0x30] != 0xFF
  An unowned shipyard is never registered as an income source (TProductionPlace.Activate
  gates at 0x557BEEB1 on `cmp byte [ebx+0x30],0xFF`), so it floods and collects
  nothing. Ruled behaviour.

  *** DO NOT copy PrdPlace.TProductionPlace.GetPower's ownership idiom. *** Its gate is
  `cmp byte [ebx+0x30],0; jle` -- a SIGNED test that also excludes player 0. Ours is
  `cmp byte [.. +0x30],0xFF; je`, the idiom TProductionPlace.Activate uses.

Reentrancy: `ensure` sets busy=1 around the builders and clears it at the end. If an
exception ever escapes a BUILDER, busy latches at 1 and every SUBSEQUENT call returns 0
-- permanent, silent degradation to vanilla, which is the intended steady state.

  *** THE BUSY LATCH DOES NOT COVER THE WHOLE CAVE. *** busy is set only inside
  `ensure`, and only around the two builder calls (build_t1 and build_t2, the latter
  of which owns `harvest` and `flood_build`). Everything else runs OUTSIDE the busy
  window: `entry`'s guard set, its sub-list lookup and its payout. An exception
  escaping THERE would not latch anything -- the dialog would come back on every
  subsequent evaluation, not once. Only a builder escape degrades to quiet vanilla.

  *** The FIRST escape is NOT silent. *** Nothing in this cave installs an SEH frame,
  so that first exception propagates out of GetIncome through
  TPlayerStructureIncomeSource.Income 0x55761AF8 --

      55761AF8  mov  eax, dword ptr [eax + 8]
      55761AFB  mov  edx, dword ptr [eax]
      55761AFD  call dword ptr [edx + 0x1f4]
      55761B03  ret

  -- and into TPlayer.UpdateIncome: four instructions, no SEH frame, no `ret n`, so
  nothing on that path catches or rewrites the exception. The user sees a Delphi
  exception dialog mid-turn, once, and quiet-vanilla behaviour from then on. Do not
  describe this as graceful. Wrapping the builders in an SEH frame would make it
  graceful; that is deliberately not done here (it is scope this round does not own).

  Related: System.@ReallocMem RAISES EOutOfMemory rather than returning nil, so the
  t1_nomem path is largely unreachable in practice -- an allocation failure takes the
  dialog route above. G16/t1_nomem is kept as a belt-and-braces guard for a nil that
  arrives by some other route (e.g. a zero-byte request), not as the expected OOM path.

================================================================================
CORRECTION TO THE SPEC -- x/y come from the MAP FIELD, not from the structure
================================================================================
The spec's G13 said `movsx [s+0x10] / [s+0x11]`. Measured this session, that is WRONG:
TStructure descends from HSEngine.TMapObject, whose own accessors read the coordinates
out of the map field, not out of the object --

  TMapObject.GetXhx 0x556094CC   ...  mov eax,[ebx+4] / mov al,[eax+0x10]
  TMapObject.GetYhx 0x55609538   ...  mov eax,[ebx+4] / mov al,[eax+0x11]
  TMapObject.GetLhx 0x556095A4   ...  mov eax,[ebx+4] / mov al,[eax+0x12]

TMapObject's own +0x04 is the field and +0x08 is the resource id (TMapObject.ReadWrite
0x5560987E streams `lea edx,[ebx+8]`); +0x10 belongs to a descendant and is not x.
TMapLevel.CreateMapFieldList 0x55608853-0x55608862 is the positive proof for the field
side: it writes x -> [field+0x10], y -> [field+0x11], L -> [field+0x12] as it builds the
array. So this cave reads all three from [s+0x04], keeps the four-test clamp, and is
self-consistent (L and x/y come from one source).

================================================================================
THE FIELD ARRAY IS CONTIGUOUS -- no GetField calls anywhere in this cave
================================================================================
TMapLevel.CreateMapFieldList 0x556087CC allocates [level+0x2C] as one GetMem block of
[level+0x30] bytes and fills it outer-y / inner-x with a constant stride [level+0x28]
(= TMapField.InstanceSize, read at RUNTIME, never assumed):

    field(x, y) = [level+0x2C] + (y * W + x) * [level+0x28]

so the water sweep is a linear stride walk and the BFS indexes an array. This also
sidesteps TMapLevel.GetField 0x556087B8, which has NO bounds check.

================================================================================
RECORDED FAILED APPROACHES -- DO NOT RE-TRY
================================================================================
1. ANY terrain-changed notification as the cache-invalidation trigger.
   build_los_terrain v1 repointed TAoWHSMap VMT+0x94 (TriggerTerrainChangedEvent
   0x557724EC) and got unbounded recursion: MapChanged 0x55772538 calls the slot,
   InvalidateMap 0x557725C0 calls MapChanged per level, and UpdateVisibility ends in
   InvalidateMap. It FROZE THE EDITOR ON MAP OPEN. AoWEPACK has NO terrain-change-only
   notification -- the byte writer lives in HSEPack. The day-keyed cache IS the
   invalidation mechanism. Full stop.
2. Hooking GetBaseIncome (+0x22C) -- see the header block above. Not even as a "flat 1
   sentinel".
3. HSEngine.LocationsConnected 0x5560E754 as the fill. Its marker at 0x5560E6B0 is
   DIRECTLY RECURSIVE with depth = component size, and its inner loop rescans a
   TXYLList through the linear TXYLList.IndexOf. Quadratic AND a stack overflow.
   Algorithmic template only.
4. Recursion of any kind. Explicit heap queue, always.
5. TFloodControl.Setup 0x557F1384's bounds strategy -- latent OOB read on the last row.
   Only its heap-side-array pattern was borrowed.
6. Byte-copying TStructureAIPA.Activate 0x55762594's registry walk -- it uses absolute
   `mov eax,[0x558FA040]` loads and is NOT position-independent. Its *shape* is copied,
   its bytes are not.
7. The water family {0, 6, 0x0A, 0x0E}. See the rules block.
8. A NewDay hook at 0x55754DCB. Buys nothing over the lazy rebuild and adds displaced-
   byte risk inside an SEH frame.
9. `[s+0x30] <= 0` as "owned" (signed; excludes player 0).
10. Restoring a .pre-* backup as the revert path. --undo is surgical.

================================================================================
THREE UNDOCUMENTED LIVE-vs-VANILLA EDITS IN/NEAR THIS UNIT
================================================================================
No build script and no doc owns any of them, so this script verifies against the LIVE
file and asserts they are present (a vanilla-based verify would abort):

  0x557C7605   live 0A (10)  vanilla 19 (25)   shipyard rebuild cost, gold
  0x557C7609   live 01       vanilla 02        shipyard rebuild time, turns
  0x557BE4CC   live 90 90 6B C0 06 83 C0 06    vanilla 74 08 8D 04 80 83 C0 0A
               (PrdPlace.TProductionPlace.GetPower)

--------------------------------------------------------------------------------
Dry-run by default. --apply (rewrites its caves IN PLACE, never needs a revert),
--undo (surgical: restores both VMT slots and zeroes exactly this build's emitted
lengths in both pages, touching no backup), --dis (full capstone listing), --sim
(the rule in Python -- flood_level, step for step as flood_build runs it -- with the
cave's caches, harvest and member cap mirrored around it in SimEngine; checked against
the owner's pinned examples, on 300 random maps against flood_reference (straight from
terrain, no caches), for "every reachable water hex held exactly once" and for every
level's value being the sum of hex_value over the hexes held; since 2026-12-15 also THE
LAND WEIGHTING's examples: the one-hex island, the river, the edge of the map, each of
the six terrains that are neither land nor water, and a terrain change that reaches the
weight at the next day's labelling), --emulate
(the assembled cave itself under unicorn against SimEngine: value per yard and every
cell's owner on random maps, the 40x30 sea, mid-turn changes, the registry storm, cut
and paste, the idle bonus, the member cap, and the land weighting through the real
marking loop and ring (island, ice, chasm, lava, border, river, a mid-day freeze); esp
and ebx/esi/edi/ebp checked after every
call). Backup AoWEPACK.dpl.pre-shipyardincome is minted ONLY from a
positively-verified original state.

  *** THIS SCRIPT OWNS 0x55822000..0x55822FFF AND 0x558A8000..0x558A9FFF OUTRIGHT. ***
  --apply writes both reservations whole (payload + zero fill), so there is no such
  thing as a co-tenant in an unused tail. --undo writes back only the emitted lengths
  because that is the smallest provably-correct write, not because a zone is shared.
  build_shipyard_overlay.py calls into page 2 through the jump table and reads the
  flood block; it owns nothing here.
"""

import os
import sys
import shutil
import struct
import argparse
import subprocess
from aowepack_patch import write_atomic

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DLL = os.path.join(GAME, "AoWEPACK.dpl")
HSE = os.path.join(GAME, "HSEPack.dpl")
BACKUP_DIR = os.path.join(GAME, "backups")   # rule 2026-09-03: never the game root
BAK = os.path.join(BACKUP_DIR, os.path.basename(DLL) + ".pre-shipyardincome")

CODE_VA_BASE = 0x55700C00       # AoWEPACK CODE: file off = VA - this  (PER SECTION!)

# ---- THE BALANCE KNOB -----------------------------------------------------
# Value per 1 gold of water income:  gold(yard) = value(yard) div HEXES_PER_GOLD.
# This is THE ONLY place the rate is written down. It drives
#   * the `mov ecx, N` immediately before the one `div ecx` in `entry`,
#   * the Python mirror and therefore every --sim expectation, the manual's text and
#     its simulator (build_ziggurat_manual.py reads this line by name), and
#   * verify_cave check 8, which reads the immediate back off the ASSEMBLED BYTES and
#     aborts if the cave and this constant have drifted apart.
# Re-tuning the rate is this one line. Do NOT restate the number anywhere else --
# not in a check() `want`, not in a comment that says "-> pot 10". Derive it.
#   2026-08-26: 10 -> 5 (income doubled, user-requested balance re-tune).
#   2026-10-14: 5 -> 12 (user-requested, with the idle bonus restored).
#   2026-12-02: 12 -> 15 (user-requested).
#   2026-12-15: 15 -> 25 (owner-requested, with THE LAND WEIGHTING: since that day a
#               held hex is VALUE_BASE + its adjacent land hexes, so the name is
#               historical -- it is value points per gold, and a hex is 1 to 7 of them).
# Below 1 the cave would divide by zero; the assertion is right here.
HEXES_PER_GOLD = 25
assert HEXES_PER_GOLD >= 1, "HEXES_PER_GOLD < 1 would make `div ecx` fault"

# ---- the hook -------------------------------------------------------------
VMT_GETINCOME = 0x557C7350      # TShipyard VMT +0x1F4
VMT_ORIG      = 0x557BE500      # TProductionPlace.GetIncome
VMT_DESTROY   = 0x557C7158      # TShipyard VMT -0x04 (vmtDestroy)
DESTROY_ORIG  = 0x557BE1A8      # TProductionPlace.Destroy (TShipyard inherits it)

# slots that must NOT move -- asserted on every run
UNTOUCHED = [
    (0x557C7388, 0x557C75D0, "VMT+0x22C GetBaseIncome (the zero stub)"),
    (0x557C7310, 0x557BE828, "VMT+0x1B4 GetCurrentActivityText"),
    (0x557C7398, 0x557BE59C, "VMT+0x23C ListIncomeInfo"),
]

# ---- cave / state ---------------------------------------------------------
CAVE_VA    = 0x55822000
CAVE_LIMIT = 0x1000             # the reservation, owned ENTIRELY by this script:
                                # --apply writes all 0x1000 (payload + zero fill).
                                # --undo writes back only the emitted length because
                                # that is the smallest provably-correct write, NOT
                                # because the tail is shared with anyone.
TABLE_VA   = CAVE_VA            # 0x80 bytes of neighbour deltas

# MAX_LEVELS is the ONE place the level ceiling lives. It must track the engine's
# own cap byte at TAoWHSMap.AddMapLevel 0x5577768E, which build_maplevel4.py raised
# from 3 to 4 on 2026-09-06 for the Firmament (index 3) and to 5 on 2026-09-27 for
# the Abyss (index 4). A map with more levels than MAX_LEVELS fails entry's sanity
# guard and earns no water income at all. Since 2026-09-27 it is 8, the most the header
# window holds (HDR_END 0xA8 of 0x100) and above anything the engine can create (the
# editor's own ceiling is z <= 7), so it no longer has to follow the cap byte. Everything
# below derives from it: the three per-level arrays in the BSS header AND the four
# `cmp edx, MAX_LEVELS` loop/guard bounds in the cave (entry's sanity check, and
# build_t1's dim / mark / bfs loops). Do not write the number anywhere else --
# a header that is 4 slots wide while a loop still stops at 3 silently drops the
# Sky level's water from every region.
# 2026-11-01 (the shared numbering, Inioch/Shared_Level_Numbering.md): 30, every slot
# 0..29.  To fit the 0x100 window, W and H became BYTE arrays (a map is at most 127 x 127;
# build_t1 refuses a level wider or taller than 255) and only the label offsets stay
# dwords: 0x48 + 30 * (4 + 1 + 1) = 0xFC.
MAX_LEVELS = 30

HDR = 0x558FAB00                # BSS page slack, 0x100-byte window
H_MAP      = HDR + 0x00         # cached map ptr (0 => cache invalid)
H_DAY      = HDR + 0x04         # cached [map+0x174]
H_NLEV     = HDR + 0x08         # cached [container+0x14]
H_L0CNT    = HDR + 0x0C         # cached [level0+0x14]
H_L0BASE   = HDR + 0x10         # cached [level0+0x2C]
# NOTE: there is deliberately NO tier-2 key field. The count pass is unconditional --
# see the CACHING block. A GetCount cache field here is what made a mid-turn
# construction completion over-pay for one turn; do not reintroduce one.
H_BUSY     = HDR + 0x14
H_NLEVELS  = HDR + 0x18         # levels actually usable (0 after an alloc failure)
H_HEAP     = HDR + 0x1C
H_CAP      = HDR + 0x20
# ---- three [MAX_LEVELS] dword arrays; every field after them shifts with the
#      ceiling, which is why they are derived and not spelled out.
H_LABOFF   = HDR + 0x24                    # [MAX_LEVELS] dword heap byte offsets
H_W        = H_LABOFF + 4 * MAX_LEVELS     # [MAX_LEVELS] BYTES
H_H        = H_W      + MAX_LEVELS         # [MAX_LEVELS] BYTES
H_QOFF     = (H_H + MAX_LEVELS + 3) & ~3
H_AOFF     = H_QOFF + 0x04
H_COFF     = H_QOFF + 0x08
H_NREG     = H_QOFF + 0x0C      # highest region id assigned
H_NRSLOTS  = H_QOFF + 0x10      # slot count of area[]/count[]
# ---- the cached shipyard sub-list (see THE SHIPYARD SUB-LIST above) -------
# Only the HARVEST is cached -- never a membership decision, never count[].
H_YOFF     = H_QOFF + 0x14      # byte offset into the heap block of yards[]
H_YN       = H_QOFF + 0x18      # entries actually cached, 0..MAX_YARDS
H_YCOUNT   = H_QOFF + 0x1C      # TStructureControl.GetCount at the last harvest
H_YVALID   = H_QOFF + 0x20      # 1 = yards[] is usable; build_t1 clears it
H_PUSH     = H_QOFF + 0x24      # the flood block's heap pointer (THE FLOOD RULE)
HDR_END    = H_QOFF + 0x28
HDR_WINDOW = 0x100

# ---- THE FLOOD RULE (2026-11-16) ------------------------------------------
# A second page holds the flood pass; its state is ONE heap block (the flood block,
# pointer at H_PUSH -- the name is from the push rule it replaced), because the BSS
# header has no room left.
PUSH_VA    = 0x558A8000         # exclusive reservation 0x558A8000..0x558A9FFF
PUSH_LIMIT = 0x2000
JTAB_VA    = PUSH_VA            # fixed jump table, the contract other scripts call:
JT_ENSURE  = JTAB_VA + 0x00     #   ebx = load delta; OUT eax = 1 when the flood block
                                #   is fresh for this map/day/membership, else 0
CODE2_VA   = PUSH_VA + 0x20     # page 2's code starts here
FLOOD_RADIUS = 6                # your shipyards within this many hexes slow each other
TICK_CREDIT = 2                 # each tick a yard gains 2 credits; a hex costs 2 + k,
COST_BASE   = 2                 #   k = your other shipyards within FLOOD_RADIUS, so the
                                #   flood runs at 1, 2/3, 1/2, 2/5 ... speed (owner rule)
TICK_LIMIT  = 0x01000000        # a guard only: every flood ends long before this
OVERLAY_HOOK_CELL, OVERLAY_VA, OVERLAY_LIMIT = 0x5570E910, 0x558AA000, 0x2000
                                # build_shipyard_overlay.py: its hook and cave (undo order)
MAX_LMEM   = 256                # flooding yards per level; the rest (by registry order)
                                # neither flood nor earn -- documented degradation


# ---- engine entry points (all live-verified this session) -----------------
MAPGLOBAL = 0x558FA040          # AoWE.AoWHSMap
GETLVL    = 0x557020EC          # thunk -> HSEngine.TMapContainer.GetMapLevel
                                #   eax=container edx=index -> eax=level.  NO bounds
                                #   check (mov eax,[eax+8]/[eax+4]/[eax+edx*4]) and it
                                #   clobbers ONLY eax.
GETCOUNT  = 0x55762390          # TStructureControl.GetCount    eax=registry -> eax=n
GETSTRUCT = 0x55762364          # TStructureControl.GetStructure eax=registry edx=i
                                #   -> eax=obj (bounds-checked, nil out of range)
REALLOC   = 0x55701018          # thunk -> System.@ReallocMem   eax=&ptr edx=bytes
FILLCHAR  = 0x55701078          # thunk -> System.@FillChar     eax=ptr edx=n cl=value
GETITEM   = 0x5575C80C          # TProductionQueue.GetItem      eax=queue edx=i
                                #   -> eax=item (bounds-checked, nil out of range)

# ---- the idle bonus (THE IDLE BONUS in the docstring) ---------------------
S_PRODCTL       = 0x44          # TProductionPlace -> TProductionControl
PC_QUEUE        = 0x14          # TProductionControl -> TProductionQueue
PC_STATUS       = 0x20          # TProductionControlStatus byte
PCS_PRODUCING   = 2
ITEM_KIND       = 0x08          # TProductionItem kind dword
KIND_MERCHANDISE = 0x0A

CLASSID_SHIPYARD = 0x000204BE   # TShipyard.ClassID 0x557C75C8, unique, no subclasses

# ---- structure / level / field offsets ------------------------------------
S_FIELD = 0x04                  # TMapObject.Owner: the TMapField*
S_BUILD = 0x24                  # builder byte; 0xFF = not building (GetBuilding 0x5575F008)
S_OWNER = 0x30                  # owner byte;   0xFF = unowned
S_RAZED = 0x48                  # razed flag;   1 = razed (GetRazed 0x557BE558)
F_X, F_Y, F_L, F_TERR = 0x10, 0x11, 0x12, 0x14
L_W, L_H, L_COUNT, L_STRIDE, L_FIELDS = 0x0C, 0x10, 0x14, 0x28, 0x2C
MAP_CONTAINER, MAP_REGISTRY, MAP_DAY = 0x10, 0x100, 0x174
CONT_NLEV = 0x14

MAX_CELLS_PER_LEVEL = 0x8000    # G11 sanity ceiling (127*127 = 16129)
MAX_REGION_ID = 0xFFFD          # 0xFFFF is "water, unlabelled", 0xFFFE is LAND_MARK, so
                                # a region id can never equal the land marker (it could
                                # in the degenerate limit: 30 levels x 0x8000 cells)
MAX_YARDS = 1024                # cap on the cached shipyard sub-list (4 KB of heap).
                                # On overflow the harvest stops and caches the
                                # truncated list -- degradation, not a crash.

WATER = (0x00, 0x0A)            # EXACTLY these. Not 6 (Ice), not 0x0E (SKY here).

# ---- THE LAND WEIGHTING (2026-12-15) ----------------------------------------
# Owner: "water hexes to be more lucrative for each land hex they have adjacent to them ...
# a 1-hex island would double the value of all water hexes around it, while a thin 1-hex
# river's hexes would be 5x value -- the 1x base value, plus 4x for the four adjacent land
# tiles", and "exclude chasm, sky, and ice". So a hex a yard holds is worth
#   VALUE_BASE + the number of its IN-BOUNDS neighbours that are land
# and gold = value div HEXES_PER_GOLD. Land is any terrain that is neither water nor in
# NOT_LAND; an off-map neighbour is nothing. The two points the ruling left to reading
# were put to the owner and are settled (2026-12-17): "Cave Ice counts as ice, lava and
# border don't count as land, but also don't count as water." So a NOT_LAND hex is
# NEITHER: it adds nothing to the water beside it, and no flood passes through it. Until
# that ruling Border (0x0F) and Lava (9) counted as land.
#   The label array carries it: build_t1 (which already reads every cell's terrain once
# a day) stores LAND_MARK on every land cell, and fb_ring counts LAND_MARK neighbours
# of a hex when the yard takes it. Nothing in the flood reads terrain again, so a hex
# and its neighbours' weights always come from the same day's labelling.
ICE, CAVE_ICE, CHASM, SKY, LAVA, BORDER = 0x06, 0x0D, 0x0B, 0x0E, 0x09, 0x0F
NOT_LAND = (ICE, CAVE_ICE, CHASM, SKY, LAVA, BORDER)
VALUE_BASE = 1                  # every held hex, before its land neighbours
LAND_MARK = 0xFFFE              # build_t1's label for a land cell; 0 stays "neither"
assert MAX_REGION_ID < LAND_MARK < 0xFFFF, "the land marker must sit above every region id"

# ---- the flood block (THE FLOOD RULE) ---------------------------------------
# flood block layout (byte offsets from the block)
PH_CAP, PH_VALID, PH_KEY, PH_N = 0x00, 0x04, 0x08, 0x1C   # PH_KEY: 5 dwords
PH_OVL0, PH_OVL1 = 0x20, 0x24   # reserved for build_shipyard_overlay.py, zeroed on the
                                # block's first allocation and never touched here again
PH_NMEM    = 0x28
PH_GEN     = 0x2C               # +1 at the end of every flood pass: the overlay's cache key
PH_LT      = 0x30               # [MAX_LEVELS] x 12 B: +0 owner-array offset, +4 first
LT_SIZE    = 12                 #                      member, +8 member count
assert PH_LT + LT_SIZE * MAX_LEVELS <= 0x200
PH_PPTR    = 0x200              # [MAX_YARDS] yards[] as it was at the last build
PH_SIG     = PH_PPTR + 4 * MAX_YARDS   # [MAX_YARDS] sig_of() at the last build
PH_ACC     = PH_SIG + 4 * MAX_YARDS    # [MAX_YARDS] value each yard holds, the land
                                       #   weighting included (1 + land neighbours per
                                       #   hex); `entry` divides this by HEXES_PER_GOLD
PH_MEM     = PH_ACC + 4 * MAX_YARDS    # [MAX_YARDS] x 8 B member records, per level,
                                       #   in sub-list order:
                                       #   +0 yard index (u16) +2 group (u16)
                                       #   +4 x (u8) +5 y (u8) +6 level (u8)
PH_MHEAD   = PH_MEM + 8 * MAX_YARDS    # [MAX_LMEM] per member of the level being
PH_MTAIL   = PH_MHEAD + 4 * MAX_LMEM   #   flooded: its queue's first and last pool
PH_MCRED   = PH_MTAIL + 4 * MAX_LMEM   #   entry (-1 = empty), its credit and its
PH_MCOST   = PH_MCRED + 4 * MAX_LMEM   #   cost per hex
PH_MSEED   = PH_MCOST + 4 * MAX_LMEM   # [MAX_LMEM] water hexes beside each member (0..7)
PFIXED     = PH_MSEED + 4 * MAX_LMEM   # the per-level owner arrays start here: u16 per
                                       # cell, the member slot + 1 that holds it, 0 = free;
                                       # then the scratch: 8 B per cell (round stamp, best
                                       # key) and the queue pool, 16 B per entry
POOL_E     = 16                 # pool entry: +0 next (-1 = none) +4 cell +8 dist +C x|y<<16
GROUP_INDEP = 0x100             # independent yard i is group GROUP_INDEP + i
INDEPENDENT = (0x00, 0xFF)      # owner 0, the neutral player (type 4 at setup, first in
                                # the turn order, race unset), and 0xFF, no owner at all
SIG_OUT, SIG_NIL = 0x100, 0x200 # sig_of(): owner byte when it floods, else these

# ---- the game's own ring-walk neighbour deltas ----------------------------
# HSEPack.dpl 0x5562E250 (even x) / 0x5562E290 (odd x); parity = x & 1.
# Layout mirrors the engine: parity*0x40 + side*8 -> (dx dword, dy dword).
# Slots 6 and 7 are (0,0) pads -- slot 6 is reused here as "the shipyard's own hex",
# which is what makes "adjacent" and "connected" structurally unable to disagree.
DELTA_EVEN_VA = 0x5562E250
DELTA_ODD_VA  = 0x5562E290
DELTAS_EVEN = [(1, 0), (0, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (0, 0), (0, 0)]
DELTAS_ODD  = [(1, 1), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, 0), (0, 0), (0, 0)]

# ---- the three undocumented live edits (verify against LIVE, never vanilla) -
# The shipyard build cost (0x557C774A) is build_shipyard_cost.py's since 2026-11-16.
LIVE_EDITS = [
    (0x557C7605, bytes([0x0A]), bytes([0x19]), "shipyard rebuild cost 25->10 gold"),
    (0x557C7609, bytes([0x01]), bytes([0x02]), "shipyard rebuild time 2->1 turns"),
    (0x557BE4CC, bytes.fromhex("90906BC00683C006"),
                 bytes.fromhex("74088D048083C00A"), "TProductionPlace.GetPower"),
]


# ============================================================================
# PE plumbing
# ============================================================================
def pe_sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
    sec0 = pe + 24 + opt
    out = []
    for i in range(nsec):
        s = sec0 + i * 40
        name = data[s:s + 8].rstrip(b"\0").decode(errors="replace")
        vsize, vaddr, sraw, praw = struct.unpack_from("<IIII", data, s + 8)
        out.append((name, vaddr, vsize, praw, sraw))
    return base, out


def va_to_off(data, va):
    """Resolve VA -> file offset THROUGH THE SECTION TABLE. Never a flat delta:
    in AoWEPACK.dpl CODE is off+0x55700C00 but DATA is off+0x55701200."""
    base, secs = pe_sections(data)
    rva = va - base
    for name, vaddr, vsize, praw, sraw in secs:
        if vaddr <= rva < vaddr + max(vsize, sraw):
            d = rva - vaddr
            if d >= sraw:
                return None                     # BSS / beyond raw data
            return praw + d
    return None


def off(va):
    """AoWEPACK CODE section only -- every VA this script writes to lives there."""
    assert 0x55701000 <= va < 0x558E7918, "VA 0x%08X is not in CODE" % va
    return va - CODE_VA_BASE


# ============================================================================
# build the cave
# ============================================================================
def dump_deltas():
    """Re-dump the engine's neighbour tables from HSEPack.dpl and assert our copy
    matches byte-for-byte. The cave embeds the copy; it never references HSEPack by
    absolute address (both DPLs rebase independently)."""
    if not os.path.isfile(HSE):
        sys.exit("ERROR: not found: %s" % HSE)
    h = open(HSE, "rb").read()
    tab = bytearray(0x80)
    for p, dl in ((0, DELTAS_EVEN), (1, DELTAS_ODD)):
        for s, (dx, dy) in enumerate(dl):
            struct.pack_into("<ii", tab, p * 0x40 + s * 8, dx, dy)
    for p, va in ((0, DELTA_EVEN_VA), (1, DELTA_ODD_VA)):
        o = va_to_off(h, va)
        if o is None:
            sys.exit("ABORT: cannot resolve HSEPack VA 0x%08X" % va)
        live = h[o:o + 0x40]
        ours = bytes(tab[p * 0x40:(p + 1) * 0x40])
        if live != ours:
            sys.exit("ABORT: HSEPack delta table @0x%08X differs from the built-in "
                     "copy.\n  live %s\n  ours %s" % (va, live.hex(), ours.hex()))
    # slot 6 must be the (0,0) pad -- the cave uses it as "the shipyard's own hex"
    for p, dl in ((0, DELTAS_EVEN), (1, DELTAS_ODD)):
        assert dl[6] == (0, 0), "slot 6 of parity %d is not the (0,0) pad" % p
    return bytes(tab)


def build():
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)

    table = dump_deltas()
    T = TABLE_VA

    # ---------------- block sources -------------------------------------
    # Every block opens with the PIC preamble: N one-byte pushes, then
    # `call $+5` (E8 00000000, 5 bytes) and `pop ebx`, so ebx = load delta.
    # pop_at = block + N + 5, which is asserted byte-exactly after assembly.

    def src_entry(A, ensure_va):
        # The PIC preamble MUST be the first thing in the block so that pop_at is a
        # hand-verifiable constant (entry + 3 one-byte pushes + 5-byte `call $+5`).
        # That is why the guards run after the frame is up and exit through e_zero_f.
        #
        # THE PAYOUT (the flood rule): after `ensure` the flood block holds acc[i], the
        # hexes yard i holds, for every i in the cached sub-list. This yard's index is
        # found by pointer, and its gold is acc div HEXES_PER_GOLD -- the ONE `div ecx`
        # in this block, checked by verify_cave check 8.
        pop_at = A["entry"] + 3 + 5
        return f"""
        push ebx
        push esi
        push edi
        call 0x{pop_at:X}
        pop  ebx
        sub  ebx, 0x{pop_at:X}
        sub  esp, 0x20
        test eax, eax
        je   e_zero_f
        cmp  byte ptr [eax+0x{S_RAZED:X}], 1
        je   e_zero_f
        cmp  byte ptr [eax+0x{S_BUILD:X}], 0xFF
        jne  e_zero_f
        cmp  byte ptr [eax+0x{S_OWNER:X}], 0xFF
        je   e_zero_f
        cmp  dword ptr [eax+0x{S_FIELD:X}], 0
        je   e_zero_f
        mov  [esp+0x14], eax
        call 0x{ensure_va:X}
        test eax, eax
        je   e_zero_f
        mov  ecx, [ebx + 0x{H_PUSH:X}]
        test ecx, ecx
        je   e_zero_f
        cmp  dword ptr [ecx + 0x{PH_VALID:X}], 1
        jne  e_zero_f
        mov  edx, [ebx + 0x{H_HEAP:X}]
        test edx, edx
        je   e_zero_f
        add  edx, [ebx + 0x{H_YOFF:X}]
        mov  esi, [ebx + 0x{H_YN:X}]
        mov  eax, [esp+0x14]
        xor  edi, edi
    e_find:
        cmp  edi, esi
        jge  e_zero_f
        cmp  [edx + edi*4], eax
        je   e_found
        inc  edi
        jmp  e_find
    e_found:
        mov  eax, [ecx + edi*4 + 0x{PH_ACC:X}]
        xor  edx, edx
        mov  ecx, {HEXES_PER_GOLD}
        div  ecx
        mov  [esp+0x18], eax
    e_done:
        mov  eax, [esp+0x18]
        test eax, eax
        je   e_ret
        mov  ecx, [esp+0x14]
        mov  ecx, [ecx+0x{S_PRODCTL:X}]
        test ecx, ecx
        je   e_ret
        cmp  byte ptr [ecx+0x{PC_STATUS:X}], {PCS_PRODUCING}
        jne  e_bonus
        mov  eax, [ecx+0x{PC_QUEUE:X}]
        test eax, eax
        je   e_plain
        xor  edx, edx
        call 0x{GETITEM:X}
        test eax, eax
        je   e_plain
        cmp  dword ptr [eax+0x{ITEM_KIND:X}], 0x{KIND_MERCHANDISE:X}
        jne  e_plain
    e_bonus:
        mov  eax, [esp+0x18]
        mov  ecx, eax
        shr  ecx, 2
        mov  edx, eax
        and  edx, 3
        cmp  edx, 2
        jb   e_add
        ja   e_up
        test ecx, 1
        je   e_add
    e_up:
        inc  ecx
    e_add:
        add  eax, ecx
        jmp  e_ret
    e_plain:
        mov  eax, [esp+0x18]
    e_ret:
        add  esp, 0x20
        pop  edi
        pop  esi
        pop  ebx
        ret
    e_zero_f:
        xor  eax, eax
        add  esp, 0x20
        pop  edi
        pop  esi
        pop  ebx
        ret
        """

    def src_ensure(A, t1_va, t2_va):
        # TIER 1 is keyed (map ptr, day, nlev, level0 cell count, level0 field base)
        # and NOTHING per-structure may ever join that key.
        # TIER 2 is NOT keyed -- build_t2 runs on every call.
        #
        # *** `ensure` MUST NOT CALL GetCount 0x55762390. *** It only tests
        # [map+0x100] for nil (guard G10) and discards the pointer. Any GetCount here
        # is a per-structure term one edit away from the tier-1 key, and it cannot buy
        # anything anyway: a GetCount key cannot see a shipyard finishing construction
        # (BuildingDone clears [s+0x24] in place and makes no TStructureControl call),
        # which is what made the body over-pay for the rest of that turn. The single
        # permitted GetCount lives in build_t2, and verify_cave asserts that on the
        # assembled bytes. See the CACHING block.
        return f"""
        push esi
        push edi
        cmp  dword ptr [ebx + 0x{H_BUSY:X}], 0
        jne  en_fail
        mov  esi, [ebx + 0x{MAPGLOBAL:X}]
        test esi, esi
        je   en_fail
        mov  ecx, [esi + 0x{MAP_CONTAINER:X}]
        test ecx, ecx
        je   en_fail
        mov  edx, [ecx + 0x{CONT_NLEV:X}]
        cmp  edx, 1
        jl   en_fail
        cmp  edx, {MAX_LEVELS}
        jg   en_fail
        cmp  dword ptr [esi + 0x{MAP_REGISTRY:X}], 0
        je   en_fail
        cmp  esi, [ebx + 0x{H_MAP:X}]
        jne  en_rebuild
        mov  eax, [esi + 0x{MAP_DAY:X}]
        cmp  eax, [ebx + 0x{H_DAY:X}]
        jne  en_rebuild
        cmp  edx, [ebx + 0x{H_NLEV:X}]
        jne  en_rebuild
        mov  eax, ecx
        xor  edx, edx
        call 0x{GETLVL:X}
        test eax, eax
        je   en_rebuild
        mov  ecx, [eax + 0x{L_COUNT:X}]
        cmp  ecx, [ebx + 0x{H_L0CNT:X}]
        jne  en_rebuild
        mov  ecx, [eax + 0x{L_FIELDS:X}]
        cmp  ecx, [ebx + 0x{H_L0BASE:X}]
        jne  en_rebuild
        jmp  en_tier2
    en_rebuild:
        mov  dword ptr [ebx + 0x{H_BUSY:X}], 1
        call 0x{t1_va:X}
        mov  dword ptr [ebx + 0x{H_BUSY:X}], 0
        cmp  dword ptr [ebx + 0x{H_MAP:X}], 0
        je   en_fail
    en_tier2:
        mov  eax, [ebx + 0x{MAPGLOBAL:X}]
        test eax, eax
        je   en_fail
        mov  eax, [eax + 0x{MAP_REGISTRY:X}]
        test eax, eax
        je   en_fail
        mov  dword ptr [ebx + 0x{H_BUSY:X}], 1
        call 0x{t2_va:X}
        mov  dword ptr [ebx + 0x{H_BUSY:X}], 0
        mov  eax, 1
        pop  edi
        pop  esi
        ret
    en_fail:
        xor  eax, eax
        pop  edi
        pop  esi
        ret
        """

    def src_t1(A):
        # frame (0x60):
        #  +00 container  +04 map      +08 nlev     +0C li      +10 total  +14 max
        #  +18 labels/scr +1C need     +20 nextid   +24 qhead   +28 qtail  +2C curid
        #  +30 (spare)    +34 n cells  +38 W        +3C H       +40 x      +44 y
        #  +48 side       +4C nx       +50 saved load delta
        return f"""
        push esi
        push edi
        sub  esp, 0x60
        mov  [esp+0x50], ebx
        mov  dword ptr [ebx + 0x{H_MAP:X}], 0
        mov  dword ptr [ebx + 0x{H_YVALID:X}], 0
        mov  dword ptr [ebx + 0x{H_YN:X}], 0
        mov  esi, [ebx + 0x{MAPGLOBAL:X}]
        mov  [esp+4], esi
        mov  ecx, [esi + 0x{MAP_CONTAINER:X}]
        mov  [esp], ecx
        mov  edx, [ecx + 0x{CONT_NLEV:X}]
        mov  [esp+8], edx
        xor  eax, eax
        mov  [esp+0x10], eax
        mov  [esp+0x14], eax
        mov  [esp+0x0C], eax
    t1_dim:
        mov  edx, [esp+0x0C]
        cmp  edx, {MAX_LEVELS}
        jge  t1_dimdone
        xor  esi, esi
        xor  edi, edi
        cmp  edx, [esp+8]
        jge  t1_store
        mov  eax, [esp]
        call 0x{GETLVL:X}
        test eax, eax
        je   t1_store
        cmp  dword ptr [eax + 0x{L_FIELDS:X}], 0
        je   t1_store
        cmp  dword ptr [eax + 0x{L_STRIDE:X}], 4
        jl   t1_store
        mov  esi, [eax + 0x{L_W:X}]
        test esi, esi
        jle  t1_bad
        cmp  esi, 0xFF
        jg   t1_bad
        mov  edi, [eax + 0x{L_H:X}]
        test edi, edi
        jle  t1_bad
        cmp  edi, 0xFF
        jg   t1_bad
        mov  ecx, esi
        imul ecx, edi
        cmp  ecx, 0x{MAX_CELLS_PER_LEVEL:X}
        jg   t1_bad
        cmp  ecx, [eax + 0x{L_COUNT:X}]
        je   t1_store
    t1_bad:
        xor  esi, esi
        xor  edi, edi
    t1_store:
        mov  edx, [esp+0x0C]
        mov  eax, esi
        mov  byte ptr [ebx + edx + 0x{H_W:X}], al
        mov  eax, edi
        mov  byte ptr [ebx + edx + 0x{H_H:X}], al
        mov  eax, [esp+0x10]
        add  eax, eax
        mov  [ebx + edx*4 + 0x{H_LABOFF:X}], eax
        mov  ecx, esi
        imul ecx, edi
        mov  eax, [esp+0x10]
        add  eax, ecx
        mov  [esp+0x10], eax
        cmp  ecx, [esp+0x14]
        jle  t1_dimnext
        mov  [esp+0x14], ecx
    t1_dimnext:
        inc  dword ptr [esp+0x0C]
        jmp  t1_dim
    t1_dimdone:
        mov  eax, [esp+0x10]
        inc  eax
        mov  [ebx + 0x{H_NRSLOTS:X}], eax
        mov  ecx, [esp+0x10]
        add  ecx, ecx
        add  ecx, 3
        and  ecx, -4
        mov  [ebx + 0x{H_QOFF:X}], ecx
        mov  edx, [esp+0x14]
        shl  edx, 2
        add  ecx, edx
        mov  [ebx + 0x{H_AOFF:X}], ecx
        mov  edx, eax
        shl  edx, 2
        add  ecx, edx
        mov  [ebx + 0x{H_COFF:X}], ecx
        add  ecx, edx
        mov  [ebx + 0x{H_YOFF:X}], ecx
        add  ecx, 0x{MAX_YARDS * 4:X}
        mov  [esp+0x1C], ecx
        cmp  ecx, [ebx + 0x{H_CAP:X}]
        jle  t1_haveheap
        lea  eax, [ebx + 0x{H_HEAP:X}]
        mov  edx, ecx
        call 0x{REALLOC:X}
        mov  ebx, [esp+0x50]
        cmp  dword ptr [ebx + 0x{H_HEAP:X}], 0
        je   t1_nomem
        mov  ecx, [esp+0x1C]
        mov  [ebx + 0x{H_CAP:X}], ecx
    t1_haveheap:
        mov  eax, [ebx + 0x{H_HEAP:X}]
        test eax, eax
        je   t1_nomem
        mov  edx, [esp+0x1C]
        xor  ecx, ecx
        call 0x{FILLCHAR:X}
        mov  ebx, [esp+0x50]
        mov  dword ptr [esp+0x0C], 0
    t1_mark:
        mov  edx, [esp+0x0C]
        cmp  edx, {MAX_LEVELS}
        jge  t1_markdone
        movzx eax, byte ptr [ebx + edx + 0x{H_W:X}]
        test eax, eax
        jle  t1_marknext
        movzx ecx, byte ptr [ebx + edx + 0x{H_H:X}]
        imul eax, ecx
        mov  [esp+0x34], eax
        mov  eax, [esp]
        call 0x{GETLVL:X}
        test eax, eax
        je   t1_marknext
        mov  esi, [eax + 0x{L_FIELDS:X}]
        mov  edi, [eax + 0x{L_STRIDE:X}]
        mov  edx, [esp+0x0C]
        mov  eax, [ebx + 0x{H_HEAP:X}]
        add  eax, [ebx + edx*4 + 0x{H_LABOFF:X}]
        mov  ecx, [esp+0x34]
        ; THE LAND WEIGHTING: water -> 0xFFFF, land (not water, not NOT_LAND) -> LAND_MARK,
        ; the rest (NOT_LAND) stays 0, which is "neither" to the flood's fb_ring: neither
        ; land nor water (ice, cave ice, chasm, sky, lava, border -- owner, 2026-12-17)
    t1_m1:
        test ecx, ecx
        jle  t1_marknext
        mov  dl, byte ptr [esi + 0x{F_TERR:X}]
        test dl, dl
        je   t1_mwater
        cmp  dl, 0x0A
        je   t1_mwater
""" + "".join("        cmp  dl, 0x%X\n        je   t1_mnext\n" % t for t in NOT_LAND) + f"""        mov  word ptr [eax], 0x{LAND_MARK:X}
        jmp  t1_mnext
    t1_mwater:
        mov  word ptr [eax], 0xFFFF
    t1_mnext:
        add  esi, edi
        add  eax, 2
        dec  ecx
        jmp  t1_m1
    t1_marknext:
        inc  dword ptr [esp+0x0C]
        jmp  t1_mark
    t1_markdone:
        mov  dword ptr [esp+0x20], 1
        mov  dword ptr [esp+0x0C], 0
    t1_bfs:
        mov  edx, [esp+0x0C]
        cmp  edx, {MAX_LEVELS}
        jge  t1_bfsdone
        movzx eax, byte ptr [ebx + edx + 0x{H_W:X}]
        mov  [esp+0x38], eax
        test eax, eax
        jle  t1_bfsnext
        movzx ecx, byte ptr [ebx + edx + 0x{H_H:X}]
        mov  [esp+0x3C], ecx
        imul eax, ecx
        mov  [esp+0x34], eax
        mov  eax, [ebx + 0x{H_HEAP:X}]
        add  eax, [ebx + edx*4 + 0x{H_LABOFF:X}]
        mov  [esp+0x18], eax
        xor  esi, esi
    t1_seed:
        cmp  esi, [esp+0x34]
        jge  t1_bfsnext
        mov  eax, [esp+0x18]
        movzx ecx, word ptr [eax + esi*2]
        cmp  ecx, 0xFFFF
        jne  t1_seednext
        mov  ecx, [esp+0x20]
        cmp  ecx, 0x{MAX_REGION_ID:X}
        jg   t1_bfsdone
        mov  [esp+0x2C], ecx
        inc  dword ptr [esp+0x20]
        mov  word ptr [eax + esi*2], cx
        mov  dword ptr [esp+0x24], 0
        mov  dword ptr [esp+0x28], 1
        mov  eax, esi
        xor  edx, edx
        div  dword ptr [esp+0x38]
        shl  eax, 16
        or   eax, edx
        mov  ecx, [ebx + 0x{H_HEAP:X}]
        add  ecx, [ebx + 0x{H_QOFF:X}]
        mov  [ecx], eax
    t1_pop:
        mov  eax, [esp+0x24]
        cmp  eax, [esp+0x28]
        jge  t1_compdone
        mov  ecx, [ebx + 0x{H_HEAP:X}]
        add  ecx, [ebx + 0x{H_QOFF:X}]
        mov  eax, [ecx + eax*4]
        inc  dword ptr [esp+0x24]
        mov  edi, eax
        shr  edi, 16
        and  eax, 0xFFFF
        mov  [esp+0x40], eax
        mov  [esp+0x44], edi
        mov  dword ptr [esp+0x48], 0
    t1_side:
        cmp  dword ptr [esp+0x48], 6
        jge  t1_pop
        mov  eax, [esp+0x40]
        and  eax, 1
        shl  eax, 6
        mov  ecx, [esp+0x48]
        lea  eax, [eax + ecx*8]
        add  eax, ebx
        mov  edx, [eax + 0x{T + 4:X}]
        mov  eax, [eax + 0x{T:X}]
        add  eax, [esp+0x40]
        add  edx, [esp+0x44]
        test eax, eax
        jl   t1_sidenext
        cmp  eax, [esp+0x38]
        jge  t1_sidenext
        test edx, edx
        jl   t1_sidenext
        cmp  edx, [esp+0x3C]
        jge  t1_sidenext
        mov  [esp+0x4C], eax
        mov  edi, edx
        imul edi, [esp+0x38]
        add  edi, eax
        mov  ecx, [esp+0x18]
        movzx eax, word ptr [ecx + edi*2]
        cmp  eax, 0xFFFF
        jne  t1_sidenext
        mov  eax, [esp+0x2C]
        mov  word ptr [ecx + edi*2], ax
        shl  edx, 16
        or   edx, [esp+0x4C]
        mov  ecx, [ebx + 0x{H_HEAP:X}]
        add  ecx, [ebx + 0x{H_QOFF:X}]
        mov  eax, [esp+0x28]
        mov  [ecx + eax*4], edx
        inc  dword ptr [esp+0x28]
    t1_sidenext:
        inc  dword ptr [esp+0x48]
        jmp  t1_side
    t1_compdone:
        mov  ecx, [ebx + 0x{H_HEAP:X}]
        add  ecx, [ebx + 0x{H_AOFF:X}]
        mov  eax, [esp+0x2C]
        mov  edx, [esp+0x28]
        mov  [ecx + eax*4], edx
    t1_seednext:
        inc  esi
        jmp  t1_seed
    t1_bfsnext:
        inc  dword ptr [esp+0x0C]
        jmp  t1_bfs
    t1_bfsdone:
        mov  eax, [esp+0x20]
        dec  eax
        mov  [ebx + 0x{H_NREG:X}], eax
        mov  eax, [esp+8]
        mov  [ebx + 0x{H_NLEVELS:X}], eax
        jmp  t1_key
    t1_nomem:
        xor  eax, eax
        mov  [ebx + 0x{H_HEAP:X}], eax
        mov  [ebx + 0x{H_CAP:X}], eax
        mov  [ebx + 0x{H_NREG:X}], eax
        mov  [ebx + 0x{H_NLEVELS:X}], eax
        mov  [ebx + 0x{H_YOFF:X}], eax
        mov  [ebx + 0x{H_YN:X}], eax
    t1_key:
        mov  esi, [esp+4]
        mov  eax, [esi + 0x{MAP_DAY:X}]
        mov  [ebx + 0x{H_DAY:X}], eax
        mov  eax, [esp+8]
        mov  [ebx + 0x{H_NLEV:X}], eax
        mov  eax, [esp]
        test eax, eax
        je   t1_key2
        xor  edx, edx
        call 0x{GETLVL:X}
        test eax, eax
        je   t1_key2
        mov  ecx, [eax + 0x{L_COUNT:X}]
        mov  [ebx + 0x{H_L0CNT:X}], ecx
        mov  ecx, [eax + 0x{L_FIELDS:X}]
        mov  [ebx + 0x{H_L0BASE:X}], ecx
        jmp  t1_key3
    t1_key2:
        xor  ecx, ecx
        mov  [ebx + 0x{H_L0CNT:X}], ecx
        mov  [ebx + 0x{H_L0BASE:X}], ecx
    t1_key3:
        mov  [ebx + 0x{H_MAP:X}], esi
        mov  eax, 1
        add  esp, 0x60
        pop  edi
        pop  esi
        ret
        """

    def src_harvest(A):
        # THE ONLY REGISTRY WALK IN THE CAVE. Runs only when GetCount has moved or
        # build_t1 has invalidated the sub-list.
        #   IN  eax = registry count (>= 0), edx = registry, ebx = load delta
        #   OUT H_YN / H_YCOUNT / H_YVALID written; nothing returned
        # frame (0x14): +00 n  +04 registry  +08 yards[]  +0C i  +10 saved delta
        #
        # It caches POINTERS ONLY. Not one membership byte is looked at here -- the
        # razed / building / field tests belong to build_t2, which re-reads them on
        # every evaluation off these pointers. Caching them here would put the
        # over-pay bug straight back.
        return f"""
        push esi
        push edi
        sub  esp, 0x14
        mov  [esp+0x10], ebx
        mov  [esp], eax
        mov  [esp+4], edx
        mov  dword ptr [ebx + 0x{H_YVALID:X}], 0
        mov  dword ptr [ebx + 0x{H_YN:X}], 0
        mov  eax, [ebx + 0x{H_HEAP:X}]
        test eax, eax
        je   hv_done
        add  eax, [ebx + 0x{H_YOFF:X}]
        mov  [esp+8], eax
        mov  dword ptr [esp+0x0C], 0
    hv_loop:
        mov  edx, [esp+0x0C]
        cmp  edx, [esp]
        jge  hv_ok
        mov  eax, [esp+4]
        call 0x{GETSTRUCT:X}
        mov  ebx, [esp+0x10]
        test eax, eax
        je   hv_next
        mov  esi, eax
        mov  eax, [esi]
        call dword ptr [eax + 0x24]
        mov  ebx, [esp+0x10]
        cmp  eax, 0x{CLASSID_SHIPYARD:X}
        jne  hv_next
        mov  ecx, [ebx + 0x{H_YN:X}]
        cmp  ecx, 0x{MAX_YARDS:X}
        jge  hv_ok
        mov  edx, [esp+8]
        mov  [edx + ecx*4], esi
        inc  ecx
        mov  [ebx + 0x{H_YN:X}], ecx
    hv_next:
        inc  dword ptr [esp+0x0C]
        jmp  hv_loop
    hv_ok:
        mov  eax, [esp]
        mov  [ebx + 0x{H_YCOUNT:X}], eax
        mov  dword ptr [ebx + 0x{H_YVALID:X}], 1
    hv_done:
        add  esp, 0x14
        pop  edi
        pop  esi
        ret
        """

    def src_t2(A, harvest_va, sig_va, build_va):
        # frame (0x20): +10 i  +14 n  +18 registry  +1C delta
        #
        # GETCOUNT is called EXACTLY ONCE here and nowhere else in the cave -- that is
        # asserted on the assembled bytes in verify_cave. GETSTRUCT does not appear
        # here at all; the registry walk lives in `harvest`.
        #
        # THE SIGNATURE CHECK runs on EVERY call and is O(Y): the flood block is fresh
        # only while its stored tier-1 key, yard count, yards[] pointers and every
        # yard's sig_of() (razed / building / field / OWNER, re-read off the cached
        # pointers) all still match. Any difference -- a yard finishing construction,
        # razed, captured, built, destroyed, a new day -- re-runs flood_build in this
        # same evaluation. Owner is part of the signature because a capture moves a
        # yard to another group, which changes everybody's split.
        return f"""
        push esi
        push edi
        sub  esp, 0x20
        mov  [esp+0x1C], ebx
        mov  eax, [ebx + 0x{MAPGLOBAL:X}]
        test eax, eax
        je   t2_done
        mov  eax, [eax + 0x{MAP_REGISTRY:X}]
        test eax, eax
        je   t2_done
        mov  [esp+0x18], eax
        call 0x{GETCOUNT:X}
        mov  ebx, [esp+0x1C]
        mov  [esp+0x14], eax
        test eax, eax
        js   t2_done
        cmp  dword ptr [ebx + 0x{H_YVALID:X}], 0
        je   t2_harvest
        cmp  eax, [ebx + 0x{H_YCOUNT:X}]
        je   t2_check
    t2_harvest:
        mov  eax, [esp+0x14]
        mov  edx, [esp+0x18]
        call 0x{harvest_va:X}
        mov  ebx, [esp+0x1C]
        cmp  dword ptr [ebx + 0x{H_YVALID:X}], 0
        je   t2_done
    t2_check:
        mov  esi, [ebx + 0x{H_PUSH:X}]
        test esi, esi
        je   t2_build
        cmp  dword ptr [esi + 0x{PH_VALID:X}], 1
        jne  t2_build
        mov  eax, [ebx + 0x{H_MAP:X}]
        cmp  eax, [esi + 0x{PH_KEY:X}]
        jne  t2_build
        mov  eax, [ebx + 0x{H_DAY:X}]
        cmp  eax, [esi + 0x{PH_KEY + 4:X}]
        jne  t2_build
        mov  eax, [ebx + 0x{H_NLEV:X}]
        cmp  eax, [esi + 0x{PH_KEY + 8:X}]
        jne  t2_build
        mov  eax, [ebx + 0x{H_L0CNT:X}]
        cmp  eax, [esi + 0x{PH_KEY + 0xC:X}]
        jne  t2_build
        mov  eax, [ebx + 0x{H_L0BASE:X}]
        cmp  eax, [esi + 0x{PH_KEY + 0x10:X}]
        jne  t2_build
        mov  eax, [ebx + 0x{H_YN:X}]
        cmp  eax, [esi + 0x{PH_N:X}]
        jne  t2_build
        mov  [esp+0x14], eax
        mov  edi, [ebx + 0x{H_HEAP:X}]
        add  edi, [ebx + 0x{H_YOFF:X}]
        mov  dword ptr [esp+0x10], 0
    t2_loop:
        mov  edx, [esp+0x10]
        cmp  edx, [esp+0x14]
        jge  t2_done
        mov  eax, [edi + edx*4]
        cmp  eax, [esi + edx*4 + 0x{PH_PPTR:X}]
        jne  t2_build
        call 0x{sig_va:X}
        mov  edx, [esp+0x10]
        cmp  eax, [esi + edx*4 + 0x{PH_SIG:X}]
        jne  t2_build
        inc  dword ptr [esp+0x10]
        jmp  t2_loop
    t2_build:
        call 0x{build_va:X}
        mov  ebx, [esp+0x1C]
    t2_done:
        add  esp, 0x20
        pop  edi
        pop  esi
        ret
        """

    def src_sig(A):
        # IN eax = yard (may be nil), ebx = load delta. OUT eax = its signature: the
        # owner byte while it floods, SIG_OUT while razed / building / fieldless,
        # SIG_NIL for a nil entry. Touches eax only.
        return f"""
        test eax, eax
        je   so_nil
        cmp  byte ptr [eax + 0x{S_RAZED:X}], 1
        je   so_out
        cmp  byte ptr [eax + 0x{S_BUILD:X}], 0xFF
        jne  so_out
        cmp  dword ptr [eax + 0x{S_FIELD:X}], 0
        je   so_out
        movzx eax, byte ptr [eax + 0x{S_OWNER:X}]
        ret
    so_out:
        mov  eax, 0x{SIG_OUT:X}
        ret
    so_nil:
        mov  eax, 0x{SIG_NIL:X}
        ret
        """

    def src_lvl(A):
        # IN eax = yard, ebx = load delta. OUT eax = the level it floods on, or -1 when
        # it does not flood (nil, razed, building, fieldless, or a level build_t1 left
        # empty). Clobbers ecx.
        return f"""
        test eax, eax
        je   lo_no
        cmp  byte ptr [eax + 0x{S_RAZED:X}], 1
        je   lo_no
        cmp  byte ptr [eax + 0x{S_BUILD:X}], 0xFF
        jne  lo_no
        mov  ecx, [eax + 0x{S_FIELD:X}]
        test ecx, ecx
        je   lo_no
        movsx eax, byte ptr [ecx + 0x{F_L:X}]
        test eax, eax
        jl   lo_no
        cmp  eax, [ebx + 0x{H_NLEVELS:X}]
        jge  lo_no
        cmp  eax, {MAX_LEVELS}
        jge  lo_no
        movzx ecx, byte ptr [ebx + eax + 0x{H_W:X}]
        test ecx, ecx
        je   lo_no
        ret
    lo_no:
        xor  eax, eax
        dec  eax
        ret
        """

    def src_flood(A, sig_va, lvl_va):
        # flood_build -- THE FLOOD PASS. Runs only when build_t2's signature check fails.
        # ebp is the frame pointer (the local calls move esp).
        #   A  count the flooding yards per level (first MAX_LMEM per level by sub-list
        #      order), size the flood block, ReallocMem it if it is too small.
        #   B  member records per level in sub-list order.
        #   C  per level: owner array and scratch cleared; per member its cost
        #      (COST_BASE + same-group members within FLOOD_RADIUS) and its seeds; then
        #      ticks of rounds of passes A and B, exactly as flood_level in --sim.
        #   E  store the signature, PH_GEN += 1, PH_VALID = 1.
        F = dict(YN=0x78, YARDS=0x7C, I=0x80, NEED=0x84, L=0x88, CELLS=0x8C, K=0x90, M=0x94,
                 OWN=0x98, LAB=0x9C, W=0xA0, H=0xA4, STAMP=0xA8, POOL=0xAC, NP=0xB0,
                 PCAP=0xB4, TURN=0xB8, ROT=0xBC, ROUND=0xC0, CLAIMED=0xC4, DELTA=0xC8,
                 RECS=0xCC, OLDP=0xD0, RUN=0xD4, TMP=0xD8, MAXC=0xDC, SCR=0xE0, X=0xE4,
                 Y=0xE8, D=0xEC, SIDE=0xF0, KEY=0xF4, C=0xF8, J=0xFC,
                 LAND=0x100)        # land neighbours of the hex being taken (fb_ring counts)
        FRAME = 0x110               # full at 0x100 until 2026-12-15; LAND is the slot after J
        assert 4 * MAX_LEVELS <= F["YN"]
        f = {k: "0x%X" % v for k, v in F.items()}
        return f"""
        push ebp
        push esi
        push edi
        sub  esp, 0x{FRAME:X}
        mov  ebp, esp
        mov  [ebp + {f['DELTA']}], ebx
        xor  eax, eax
        xor  ecx, ecx
    fb_z:
        cmp  ecx, {MAX_LEVELS}
        jge  fb_zd
        mov  [ebp + ecx*4], eax
        inc  ecx
        jmp  fb_z
    fb_zd:
        mov  eax, [ebx + 0x{H_YN:X}]
        mov  [ebp + {f['YN']}], eax
        mov  eax, [ebx + 0x{H_HEAP:X}]
        test eax, eax
        je   fb_fail
        add  eax, [ebx + 0x{H_YOFF:X}]
        mov  [ebp + {f['YARDS']}], eax
        mov  dword ptr [ebp + {f['I']}], 0
    fb_cnt:
        mov  ecx, [ebp + {f['I']}]
        cmp  ecx, [ebp + {f['YN']}]
        jge  fb_cntd
        mov  eax, [ebp + {f['YARDS']}]
        mov  eax, [eax + ecx*4]
        call 0x{lvl_va:X}
        test eax, eax
        js   fb_cntn
        cmp  dword ptr [ebp + eax*4], {MAX_LMEM}
        jge  fb_cntn
        inc  dword ptr [ebp + eax*4]
    fb_cntn:
        inc  dword ptr [ebp + {f['I']}]
        jmp  fb_cnt
    fb_cntd:
        mov  dword ptr [ebp + {f['NEED']}], 0x{PFIXED:X}
        mov  dword ptr [ebp + {f['MAXC']}], 0
        xor  ecx, ecx
    fb_nd:
        cmp  ecx, {MAX_LEVELS}
        jge  fb_ndd
        cmp  dword ptr [ebp + ecx*4], 0
        je   fb_ndn
        movzx eax, byte ptr [ebx + ecx + 0x{H_W:X}]
        movzx edx, byte ptr [ebx + ecx + 0x{H_H:X}]
        imul eax, edx
        cmp  eax, [ebp + {f['MAXC']}]
        jbe  fb_ndm
        mov  [ebp + {f['MAXC']}], eax
    fb_ndm:
        add  eax, eax
        add  [ebp + {f['NEED']}], eax
    fb_ndn:
        inc  ecx
        jmp  fb_nd
    fb_ndd:
        mov  eax, [ebp + {f['NEED']}]
        mov  [ebp + {f['SCR']}], eax
        mov  eax, [ebp + {f['MAXC']}]
        imul ecx, eax, 6
        add  ecx, {7 * MAX_LMEM + 1}
        mov  [ebp + {f['PCAP']}], ecx
        shl  ecx, 4
        lea  eax, [ecx + eax*8]
        add  [ebp + {f['NEED']}], eax
        mov  eax, [ebx + 0x{H_PUSH:X}]
        mov  [ebp + {f['OLDP']}], eax
        test eax, eax
        je   fb_grow
        mov  ecx, [ebp + {f['NEED']}]
        cmp  ecx, [eax + 0x{PH_CAP:X}]
        jbe  fb_have
    fb_grow:
        lea  eax, [ebx + 0x{H_PUSH:X}]
        mov  edx, [ebp + {f['NEED']}]
        call 0x{REALLOC:X}
        mov  ebx, [ebp + {f['DELTA']}]
        mov  esi, [ebx + 0x{H_PUSH:X}]
        test esi, esi
        je   fb_fail
        cmp  dword ptr [ebp + {f['OLDP']}], 0
        jne  fb_setcap
        mov  eax, esi
        mov  edx, 0x{PH_PPTR:X}
        xor  ecx, ecx
        call 0x{FILLCHAR:X}
        mov  ebx, [ebp + {f['DELTA']}]
        mov  esi, [ebx + 0x{H_PUSH:X}]
    fb_setcap:
        mov  eax, [ebp + {f['NEED']}]
        mov  [esi + 0x{PH_CAP:X}], eax
    fb_have:
        mov  esi, [ebx + 0x{H_PUSH:X}]
        mov  dword ptr [esi + 0x{PH_VALID:X}], 0
        lea  eax, [esi + 0x{PH_ACC:X}]
        mov  edx, [ebp + {f['YN']}]
        shl  edx, 2
        xor  ecx, ecx
        call 0x{FILLCHAR:X}
        mov  ebx, [ebp + {f['DELTA']}]
        mov  dword ptr [ebp + {f['NEED']}], 0x{PFIXED:X}
        mov  dword ptr [ebp + {f['RUN']}], 0
        xor  ecx, ecx
    fb_lt:
        cmp  ecx, {MAX_LEVELS}
        jge  fb_ltd
        lea  edi, [ecx + ecx*2]
        lea  edi, [esi + edi*4 + 0x{PH_LT:X}]
        mov  eax, [ebp + {f['NEED']}]
        mov  [edi], eax
        mov  eax, [ebp + {f['RUN']}]
        mov  [edi + 4], eax
        mov  eax, [ebp + ecx*4]
        mov  [edi + 8], eax
        add  [ebp + {f['RUN']}], eax
        test eax, eax
        je   fb_ltz
        movzx edx, byte ptr [ebx + ecx + 0x{H_W:X}]
        movzx eax, byte ptr [ebx + ecx + 0x{H_H:X}]
        imul edx, eax
        add  edx, edx
        add  [ebp + {f['NEED']}], edx
    fb_ltz:
        mov  dword ptr [ebp + ecx*4], 0
        inc  ecx
        jmp  fb_lt
    fb_ltd:
        mov  eax, [ebp + {f['RUN']}]
        mov  [esi + 0x{PH_NMEM:X}], eax
        mov  eax, [ebp + {f['SCR']}]
        add  eax, esi
        mov  [ebp + {f['STAMP']}], eax
        mov  ecx, [ebp + {f['MAXC']}]
        lea  eax, [eax + ecx*8]
        mov  [ebp + {f['POOL']}], eax
        mov  dword ptr [ebp + {f['I']}], 0
    fb_mb:
        mov  ecx, [ebp + {f['I']}]
        cmp  ecx, [ebp + {f['YN']}]
        jge  fb_mbd
        mov  eax, [ebp + {f['YARDS']}]
        mov  eax, [eax + ecx*4]
        mov  [ebp + {f['TMP']}], eax
        call 0x{lvl_va:X}
        test eax, eax
        js   fb_mbn
        mov  [ebp + {f['L']}], eax
        lea  edi, [eax + eax*2]
        lea  edi, [esi + edi*4 + 0x{PH_LT:X}]
        mov  edx, [ebp + eax*4]
        cmp  edx, [edi + 8]
        jge  fb_mbn
        add  edx, [edi + 4]
        lea  edi, [esi + edx*8 + 0x{PH_MEM:X}]
        mov  eax, [ebp + {f['TMP']}]
        movzx ecx, byte ptr [eax + 0x{S_OWNER:X}]
        test ecx, ecx
        je   fb_indep
        cmp  ecx, 0xFF
        jne  fb_grpok
    fb_indep:
        mov  ecx, [ebp + {f['I']}]
        add  ecx, 0x{GROUP_INDEP:X}
    fb_grpok:
        mov  word ptr [edi + 2], cx
        mov  ecx, [ebp + {f['I']}]
        mov  word ptr [edi], cx
        mov  eax, [eax + 0x{S_FIELD:X}]
        mov  cl, byte ptr [eax + 0x{F_X:X}]
        mov  byte ptr [edi + 4], cl
        mov  cl, byte ptr [eax + 0x{F_Y:X}]
        mov  byte ptr [edi + 5], cl
        mov  cl, byte ptr [eax + 0x{F_L:X}]
        mov  byte ptr [edi + 6], cl
        mov  byte ptr [edi + 7], 0
        mov  eax, [ebp + {f['L']}]
        inc  dword ptr [ebp + eax*4]
    fb_mbn:
        inc  dword ptr [ebp + {f['I']}]
        jmp  fb_mb
    fb_mbd:
        mov  dword ptr [ebp + {f['L']}], 0
    fb_lv:
        mov  eax, [ebp + {f['L']}]
        cmp  eax, {MAX_LEVELS}
        jge  fb_lvd
        lea  edi, [eax + eax*2]
        lea  edi, [esi + edi*4 + 0x{PH_LT:X}]
        mov  ecx, [edi + 8]
        test ecx, ecx
        je   fb_lvn
        mov  [ebp + {f['M']}], ecx
        mov  ecx, [edi + 4]
        lea  ecx, [esi + ecx*8 + 0x{PH_MEM:X}]
        mov  [ebp + {f['RECS']}], ecx
        mov  ecx, [edi]
        add  ecx, esi
        mov  [ebp + {f['OWN']}], ecx
        movzx ecx, byte ptr [ebx + eax + 0x{H_W:X}]
        mov  [ebp + {f['W']}], ecx
        movzx edx, byte ptr [ebx + eax + 0x{H_H:X}]
        mov  [ebp + {f['H']}], edx
        imul ecx, edx
        mov  [ebp + {f['CELLS']}], ecx
        mov  ecx, [ebx + 0x{H_HEAP:X}]
        add  ecx, [ebx + eax*4 + 0x{H_LABOFF:X}]
        mov  [ebp + {f['LAB']}], ecx
        mov  eax, [ebp + {f['OWN']}]
        mov  edx, [ebp + {f['CELLS']}]
        add  edx, edx
        xor  ecx, ecx
        call 0x{FILLCHAR:X}
        mov  ebx, [ebp + {f['DELTA']}]
        mov  eax, [ebp + {f['STAMP']}]
        mov  edx, [ebp + {f['CELLS']}]
        shl  edx, 3
        xor  ecx, ecx
        call 0x{FILLCHAR:X}
        mov  ebx, [ebp + {f['DELTA']}]
        mov  dword ptr [ebp + {f['ROUND']}], 0
        mov  dword ptr [ebp + {f['NP']}], 0
        mov  dword ptr [ebp + {f['K']}], 0
    fb_mk:
        mov  ecx, [ebp + {f['K']}]
        cmp  ecx, [ebp + {f['M']}]
        jge  fb_mkd
        mov  dword ptr [esi + ecx*4 + 0x{PH_MHEAD:X}], 0xFFFFFFFF
        mov  dword ptr [esi + ecx*4 + 0x{PH_MTAIL:X}], 0xFFFFFFFF
        mov  dword ptr [esi + ecx*4 + 0x{PH_MCRED:X}], 0
        call fb_cost
        mov  ecx, [ebp + {f['K']}]
        mov  [esi + ecx*4 + 0x{PH_MCOST:X}], eax
        mov  edx, [ebp + {f['RECS']}]
        movzx eax, byte ptr [edx + ecx*8 + 4]
        mov  [ebp + {f['X']}], eax
        movzx eax, byte ptr [edx + ecx*8 + 5]
        mov  [ebp + {f['Y']}], eax
        mov  dword ptr [ebp + {f['D']}], 0
        mov  dword ptr [ebp + {f['C']}], 7
        call fb_ring
        mov  ecx, [ebp + {f['K']}]
        mov  [esi + ecx*4 + 0x{PH_MSEED:X}], eax
        inc  dword ptr [ebp + {f['K']}]
        jmp  fb_mk
    fb_mkd:
        mov  dword ptr [ebp + {f['TURN']}], 0
    fb_tick:
        inc  dword ptr [ebp + {f['TURN']}]
        cmp  dword ptr [ebp + {f['TURN']}], 0x{TICK_LIMIT:X}
        ja   fb_lvn
        xor  ecx, ecx
    fb_cr:
        cmp  ecx, [ebp + {f['M']}]
        jge  fb_crd
        add  dword ptr [esi + ecx*4 + 0x{PH_MCRED:X}], {TICK_CREDIT}
        inc  ecx
        jmp  fb_cr
    fb_crd:
        mov  eax, [ebp + {f['TURN']}]
        xor  edx, edx
        div  dword ptr [ebp + {f['M']}]
        mov  [ebp + {f['ROT']}], edx
    fb_round:
        inc  dword ptr [ebp + {f['ROUND']}]
        mov  dword ptr [ebp + {f['CLAIMED']}], 0
        mov  dword ptr [ebp + {f['K']}], 0
    fb_pa:
        mov  ecx, [ebp + {f['K']}]
        cmp  ecx, [ebp + {f['M']}]
        jge  fb_pad
        call fb_skip
        test eax, eax
        js   fb_pan
        mov  ecx, [ebp + {f['K']}]
        mov  edx, [esi + ecx*4 + 0x{PH_MCRED:X}]
        cmp  edx, [esi + ecx*4 + 0x{PH_MCOST:X}]
        jl   fb_pan
        call fb_key
        mov  edx, [ebp + {f['STAMP']}]
        mov  ecx, [ebp + {f['C']}]
        lea  edx, [edx + ecx*8]
        mov  ecx, [ebp + {f['ROUND']}]
        cmp  [edx], ecx
        jne  fb_paset
        cmp  eax, [edx + 4]
        jae  fb_pan
    fb_paset:
        mov  [edx], ecx
        mov  [edx + 4], eax
    fb_pan:
        inc  dword ptr [ebp + {f['K']}]
        jmp  fb_pa
    fb_pad:
        mov  dword ptr [ebp + {f['K']}], 0
    fb_pb:
        mov  ecx, [ebp + {f['K']}]
        cmp  ecx, [ebp + {f['M']}]
        jge  fb_pbd
        mov  eax, [esi + ecx*4 + 0x{PH_MHEAD:X}]
        test eax, eax
        js   fb_pbn
        mov  edx, [esi + ecx*4 + 0x{PH_MCRED:X}]
        cmp  edx, [esi + ecx*4 + 0x{PH_MCOST:X}]
        jl   fb_pbn
        call fb_key
        mov  edx, [ebp + {f['STAMP']}]
        mov  ecx, [ebp + {f['C']}]
        lea  edx, [edx + ecx*8]
        mov  ecx, [ebp + {f['ROUND']}]
        cmp  [edx], ecx
        jne  fb_pbn
        cmp  eax, [edx + 4]
        jne  fb_pbn
        mov  edx, [ebp + {f['OWN']}]
        mov  ecx, [ebp + {f['C']}]
        movzx eax, word ptr [edx + ecx*2]
        test eax, eax
        jne  fb_pbn
        mov  eax, [ebp + {f['K']}]
        inc  eax
        mov  word ptr [edx + ecx*2], ax
        dec  eax
        mov  edx, [ebp + {f['RECS']}]
        movzx edx, word ptr [edx + eax*8]
        inc  dword ptr [esi + edx*4 + 0x{PH_ACC:X}]
        mov  edx, [esi + eax*4 + 0x{PH_MCOST:X}]
        sub  [esi + eax*4 + 0x{PH_MCRED:X}], edx
        mov  edi, [esi + eax*4 + 0x{PH_MHEAD:X}]
        shl  edi, 4
        add  edi, [ebp + {f['POOL']}]
        mov  edx, [edi]
        mov  [esi + eax*4 + 0x{PH_MHEAD:X}], edx
        test edx, edx
        jns  fb_pbh
        mov  dword ptr [esi + eax*4 + 0x{PH_MTAIL:X}], 0xFFFFFFFF
    fb_pbh:
        mov  edx, [edi + 8]
        inc  edx
        mov  [ebp + {f['D']}], edx
        movzx edx, word ptr [edi + 0xC]
        mov  [ebp + {f['X']}], edx
        movzx edx, word ptr [edi + 0xE]
        mov  [ebp + {f['Y']}], edx
        mov  dword ptr [ebp + {f['C']}], 6
        call fb_ring
        ; THE LAND WEIGHTING: fb_ring counted this hex's land neighbours; add them to the
        ; 1 booked above (fb_ring clobbers eax/ecx/edx, so the yard is found again)
        mov  eax, [ebp + {f['K']}]
        mov  edx, [ebp + {f['RECS']}]
        movzx edx, word ptr [edx + eax*8]
        mov  ecx, [ebp + {f['LAND']}]
        add  dword ptr [esi + edx*4 + 0x{PH_ACC:X}], ecx
        inc  dword ptr [ebp + {f['CLAIMED']}]
    fb_pbn:
        inc  dword ptr [ebp + {f['K']}]
        jmp  fb_pb
    fb_pbd:
        cmp  dword ptr [ebp + {f['CLAIMED']}], 0
        jne  fb_round
        mov  dword ptr [ebp + {f['K']}], 0
    fb_left:
        mov  ecx, [ebp + {f['K']}]
        cmp  ecx, [ebp + {f['M']}]
        jge  fb_lvn
        call fb_skip
        test eax, eax
        jns  fb_tick
        inc  dword ptr [ebp + {f['K']}]
        jmp  fb_left
    fb_lvn:
        inc  dword ptr [ebp + {f['L']}]
        jmp  fb_lv
    fb_lvd:
        mov  eax, [ebx + 0x{H_MAP:X}]
        mov  [esi + 0x{PH_KEY:X}], eax
        mov  eax, [ebx + 0x{H_DAY:X}]
        mov  [esi + 0x{PH_KEY + 4:X}], eax
        mov  eax, [ebx + 0x{H_NLEV:X}]
        mov  [esi + 0x{PH_KEY + 8:X}], eax
        mov  eax, [ebx + 0x{H_L0CNT:X}]
        mov  [esi + 0x{PH_KEY + 0xC:X}], eax
        mov  eax, [ebx + 0x{H_L0BASE:X}]
        mov  [esi + 0x{PH_KEY + 0x10:X}], eax
        mov  eax, [ebp + {f['YN']}]
        mov  [esi + 0x{PH_N:X}], eax
        mov  dword ptr [ebp + {f['I']}], 0
    fb_sg:
        mov  ecx, [ebp + {f['I']}]
        cmp  ecx, [ebp + {f['YN']}]
        jge  fb_sgd
        mov  eax, [ebp + {f['YARDS']}]
        mov  eax, [eax + ecx*4]
        mov  [esi + ecx*4 + 0x{PH_PPTR:X}], eax
        call 0x{sig_va:X}
        mov  ecx, [ebp + {f['I']}]
        mov  [esi + ecx*4 + 0x{PH_SIG:X}], eax
        inc  dword ptr [ebp + {f['I']}]
        jmp  fb_sg
    fb_sgd:
        inc  dword ptr [esi + 0x{PH_GEN:X}]
        mov  dword ptr [esi + 0x{PH_VALID:X}], 1
    fb_fail:
        add  esp, 0x{FRAME:X}
        pop  edi
        pop  esi
        pop  ebp
        ret

    fb_skip:
        ; ecx = member: drop held hexes off the head of its queue. OUT eax = head or -1.
        ; Clobbers edx, edi.
        mov  eax, [esi + ecx*4 + 0x{PH_MHEAD:X}]
    fs_loop:
        test eax, eax
        js   fs_empty
        mov  edi, eax
        shl  edi, 4
        add  edi, [ebp + {f['POOL']}]
        mov  edx, [edi + 4]
        push ecx
        mov  ecx, [ebp + {f['OWN']}]
        movzx edx, word ptr [ecx + edx*2]
        pop  ecx
        test edx, edx
        je   fs_done
        mov  eax, [edi]
        mov  [esi + ecx*4 + 0x{PH_MHEAD:X}], eax
        jmp  fs_loop
    fs_empty:
        mov  dword ptr [esi + ecx*4 + 0x{PH_MHEAD:X}], 0xFFFFFFFF
        mov  dword ptr [esi + ecx*4 + 0x{PH_MTAIL:X}], 0xFFFFFFFF
    fs_done:
        ret

    fb_key:
        ; ecx = member with a non-empty queue. OUT eax = its key
        ; (dist * 8 + seeds) * m + ((k - rot) mod m), [ebp+C] = its head cell.
        mov  edi, [esi + ecx*4 + 0x{PH_MHEAD:X}]
        shl  edi, 4
        add  edi, [ebp + {f['POOL']}]
        mov  eax, [edi + 4]
        mov  [ebp + {f['C']}], eax
        mov  eax, [edi + 8]
        shl  eax, 3
        add  eax, [esi + ecx*4 + 0x{PH_MSEED:X}]
        imul eax, [ebp + {f['M']}]
        mov  edx, ecx
        sub  edx, [ebp + {f['ROT']}]
        jns  fk_pos
        add  edx, [ebp + {f['M']}]
    fk_pos:
        add  eax, edx
        ret

    fb_cost:
        ; member [ebp+K] -> eax = COST_BASE + the same-group members within FLOOD_RADIUS
        mov  ecx, [ebp + {f['K']}]
        mov  edx, [ebp + {f['RECS']}]
        movzx eax, word ptr [edx + ecx*8 + 2]
        mov  [ebp + {f['KEY']}], eax
        mov  dword ptr [ebp + {f['TMP']}], {COST_BASE}
        cmp  eax, 0x{GROUP_INDEP:X}
        jae  fc_done
        movzx eax, byte ptr [edx + ecx*8 + 4]
        mov  [ebp + {f['X']}], eax
        movzx eax, byte ptr [edx + ecx*8 + 5]
        mov  ecx, [ebp + {f['X']}]
        and  ecx, 1
        neg  ecx
        add  ecx, [ebp + {f['X']}]
        sar  ecx, 1
        sub  eax, ecx
        mov  [ebp + {f['Y']}], eax
        mov  dword ptr [ebp + {f['J']}], 0
    fc_loop:
        mov  ecx, [ebp + {f['J']}]
        cmp  ecx, [ebp + {f['M']}]
        jge  fc_done
        cmp  ecx, [ebp + {f['K']}]
        je   fc_next
        movzx eax, word ptr [edx + ecx*8 + 2]
        cmp  eax, [ebp + {f['KEY']}]
        jne  fc_next
        movzx eax, byte ptr [edx + ecx*8 + 4]
        movzx edi, byte ptr [edx + ecx*8 + 5]
        mov  ecx, eax
        and  ecx, 1
        neg  ecx
        add  ecx, eax
        sar  ecx, 1
        sub  edi, ecx
        sub  eax, [ebp + {f['X']}]
        sub  edi, [ebp + {f['Y']}]
        mov  ecx, eax
        add  ecx, edi
        test eax, eax
        jns  fc_a1
        neg  eax
    fc_a1:
        test edi, edi
        jns  fc_a2
        neg  edi
    fc_a2:
        test ecx, ecx
        jns  fc_a3
        neg  ecx
    fc_a3:
        cmp  eax, edi
        jge  fc_m1
        mov  eax, edi
    fc_m1:
        cmp  eax, ecx
        jge  fc_m2
        mov  eax, ecx
    fc_m2:
        cmp  eax, {FLOOD_RADIUS}
        jg   fc_next
        inc  dword ptr [ebp + {f['TMP']}]
    fc_next:
        inc  dword ptr [ebp + {f['J']}]
        jmp  fc_loop
    fc_done:
        mov  eax, [ebp + {f['TMP']}]
        ret

    fb_ring:
        ; member [ebp+K], around ([ebp+X], [ebp+Y]): sides 0..[ebp+C]-1 of the engine's
        ; table; each in-bounds, water (label not 0 and not LAND_MARK), free cell is queued
        ; at distance [ebp+D]. OUT eax = how many were queued; [ebp+LAND] = how many of the
        ; sides are land (THE LAND WEIGHTING; the seeds call ignores it).
        mov  dword ptr [ebp + {f['LAND']}], 0
        mov  dword ptr [ebp + {f['SIDE']}], 0
        mov  dword ptr [ebp + {f['J']}], 0
    fr_loop:
        mov  ecx, [ebp + {f['SIDE']}]
        cmp  ecx, [ebp + {f['C']}]
        jge  fr_done
        mov  eax, [ebp + {f['X']}]
        and  eax, 1
        shl  eax, 6
        lea  eax, [eax + ecx*8]
        add  eax, ebx
        mov  edx, [eax + 0x{TABLE_VA + 4:X}]
        mov  eax, [eax + 0x{TABLE_VA:X}]
        add  eax, [ebp + {f['X']}]
        add  edx, [ebp + {f['Y']}]
        test eax, eax
        jl   fr_next
        cmp  eax, [ebp + {f['W']}]
        jge  fr_next
        test edx, edx
        jl   fr_next
        cmp  edx, [ebp + {f['H']}]
        jge  fr_next
        mov  ecx, edx
        shl  ecx, 16
        or   ecx, eax
        mov  [ebp + {f['TMP']}], ecx
        imul edx, [ebp + {f['W']}]
        add  eax, edx
        mov  ecx, [ebp + {f['LAB']}]
        movzx edx, word ptr [ecx + eax*2]
        test edx, edx
        je   fr_next
        cmp  edx, 0x{LAND_MARK:X}
        jne  fr_water
        inc  dword ptr [ebp + {f['LAND']}]
        jmp  fr_next
    fr_water:
        mov  ecx, [ebp + {f['OWN']}]
        movzx edx, word ptr [ecx + eax*2]
        test edx, edx
        jne  fr_next
        mov  edx, [ebp + {f['NP']}]
        cmp  edx, [ebp + {f['PCAP']}]
        jae  fr_next
        inc  dword ptr [ebp + {f['NP']}]
        mov  edi, edx
        shl  edi, 4
        add  edi, [ebp + {f['POOL']}]
        mov  dword ptr [edi], 0xFFFFFFFF
        mov  [edi + 4], eax
        mov  eax, [ebp + {f['D']}]
        mov  [edi + 8], eax
        mov  eax, [ebp + {f['TMP']}]
        mov  [edi + 0xC], eax
        mov  ecx, [ebp + {f['K']}]
        mov  eax, [esi + ecx*4 + 0x{PH_MTAIL:X}]
        test eax, eax
        jns  fr_link
        mov  [esi + ecx*4 + 0x{PH_MHEAD:X}], edx
        jmp  fr_tail
    fr_link:
        shl  eax, 4
        add  eax, [ebp + {f['POOL']}]
        mov  [eax], edx
    fr_tail:
        mov  [esi + ecx*4 + 0x{PH_MTAIL:X}], edx
        inc  dword ptr [ebp + {f['J']}]
    fr_next:
        inc  dword ptr [ebp + {f['SIDE']}]
        jmp  fr_loop
    fr_done:
        mov  eax, [ebp + {f['J']}]
        ret
        """

    def src_destroy(A):
        # TShipyard's vmtDestroy (THE DESTRUCTOR WRAPPER). IN eax = Self, dl = the
        # destructor flag, both passed through untouched. The original destructor
        # preserves ebx, so the load delta survives the call; its eax (Self) is
        # returned as is. H_YVALID is cleared AFTER the call, never before.
        pop_at = A["on_destroy"] + 1 + 5
        return f"""
        push ebx
        call 0x{pop_at:X}
        pop  ebx
        sub  ebx, 0x{pop_at:X}
        call 0x{DESTROY_ORIG:X}
        mov  dword ptr [ebx + 0x{H_YVALID:X}], 0
        pop  ebx
        ret
        """

    # ---------------- layout to a fixed point ---------------------------
    # Zone 1 is the original page; zone 2 is the flood page. It opens with the fixed
    # jump table (JTAB_VA); its code follows from CODE2_VA.
    ORDER1 = ["entry", "ensure", "build_t1", "build_t2", "harvest", "on_destroy"]
    ORDER2 = ["sig_of", "lvl_of", "flood_build"]
    ORDER = ORDER1 + ORDER2

    def asm1(src, va):
        # this keystone build treats ';' as a syntax error -- strip end-of-line
        # comments before assembling
        s = "\n".join(ln.split(";")[0] for ln in src.splitlines())
        return bytes(ks.asm(s, va)[0])

    def jtab_bytes(A):
        out = bytearray(b"\xCC" * (CODE2_VA - JTAB_VA))
        for slot, tgt in ((JT_ENSURE, A["ensure"]),):
            b = asm1("jmp 0x%X" % tgt, slot)
            assert len(b) <= 8, "jump-table entry over 8 bytes"
            out[slot - JTAB_VA:slot - JTAB_VA + len(b)] = b
        return bytes(out)


    def assemble(A):
        srcs = {
            "entry":      src_entry(A, A["ensure"]),
            "ensure":     src_ensure(A, A["build_t1"], A["build_t2"]),
            "build_t1":   src_t1(A),
            "build_t2":   src_t2(A, A["harvest"], A["sig_of"], A["flood_build"]),
            "harvest":    src_harvest(A),
            "on_destroy": src_destroy(A),
            "sig_of":     src_sig(A),
            "lvl_of":     src_lvl(A),
            "flood_build": src_flood(A, A["sig_of"], A["lvl_of"]),
        }
        return {k: asm1(srcs[k], A[k]) for k in ORDER}

    def layout(blobs):
        nxt = {}
        for start, order in ((TABLE_VA + 0x80, ORDER1), (CODE2_VA, ORDER2)):
            cur = start
            for k in order:
                cur = (cur + 0xF) & ~0xF
                nxt[k] = cur
                cur += len(blobs[k])
        return nxt

    A = {}
    for start, order in ((TABLE_VA + 0x80, ORDER1), (CODE2_VA, ORDER2)):
        for i, k in enumerate(order):
            A[k] = start + i * 0x300
    blobs = None
    for _ in range(8):
        blobs = assemble(A)
        nxt = layout(blobs)
        if nxt == A:
            break
        A = nxt
    else:
        sys.exit("ABORT: cave layout did not reach a fixed point")
    blobs = assemble(A)                 # final, at the settled addresses

    cave = {"table": (TABLE_VA, table)}
    for k in ORDER1:
        cave[k] = (A[k], blobs[k])
    cave["_end"] = A[ORDER1[-1]] + len(blobs[ORDER1[-1]])
    cave["jtab"] = (JTAB_VA, jtab_bytes(A))
    for k in ORDER2:
        cave[k] = (A[k], blobs[k])
    cave["_end2"] = A[ORDER2[-1]] + len(blobs[ORDER2[-1]])
    cave["_order"] = ["table"] + ORDER1 + ["jtab"] + ORDER2
    cave["_zone1"] = ["table"] + ORDER1
    cave["_zone2"] = ["jtab"] + ORDER2

    verify_cave(cave)
    return cave


# ============================================================================
# build-time assertions on the ASSEMBLED bytes -- never trust the round trip
# ============================================================================
def verify_cave(cave):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)

    used = cave["_end"] - CAVE_VA
    if used > CAVE_LIMIT:
        sys.exit("ABORT: cave is %d B, over the 0x%X reservation" % (used, CAVE_LIMIT))
    used2 = cave["_end2"] - PUSH_VA
    if used2 > PUSH_LIMIT:
        sys.exit("ABORT: the flood page is %d B, over the 0x%X reservation"
                 % (used2, PUSH_LIMIT))
    DATA_BLOCKS = ("table",)
    if HDR_END > HDR + HDR_WINDOW:
        sys.exit("ABORT: BSS header overruns its 0x%X window" % HDR_WINDOW)

    # 1. PIC preamble of `entry`: exactly `push ebx/esi/edi`, `call $+5`, `pop ebx`,
    #    and it must be the FIRST thing in the block (that is what makes pop_at a
    #    hand-verifiable constant rather than a byte count).
    va, b = cave["entry"]
    i = b.find(b"\x53\x56\x57\xE8\x00\x00\x00\x00\x5B")
    if i != 0:
        sys.exit("ABORT: entry's PIC preamble is at offset %d, expected 0 "
                 "(bytes: %s)" % (i, b[:16].hex().upper()))
    pop_at = va + i + 3 + 5
    # the `sub ebx, imm32` right after the pop must subtract exactly pop_at
    if b[i + 9] != 0x81 or b[i + 10] != 0xEB:
        sys.exit("ABORT: PIC preamble is not followed by `sub ebx, imm32`")
    imm = struct.unpack_from("<I", b, i + 11)[0]
    if imm != pop_at:
        sys.exit("ABORT: PIC delta subtracts 0x%08X but the pop is at 0x%08X"
                 % (imm, pop_at))

    # 2. no bare absolute memory operand anywhere, and no `ret imm16`
    bad_abs, bad_ret, overlay = [], [], []
    for k in cave["_order"]:
        if k in DATA_BLOCKS:
            continue
        va, b = cave[k]
        n = 0
        for ins in md.disasm(b, va):
            n += len(ins.bytes)
            txt = "%s %s" % (ins.mnemonic, ins.op_str)
            # a bare absolute operand renders as `[0x55......]`; anything with a base
            # register renders as `[reg + 0x55......]` and is PIC via the load delta
            if "[0x" in ins.op_str:
                bad_abs.append((k, ins.address, txt))
            if ins.mnemonic == "ret" and ins.op_str:
                bad_ret.append((k, ins.address, txt))
            # the overlay byte [field+0x15] must never be read
            if "+ 0x15]" in ins.op_str:
                overlay.append((k, ins.address, txt))
        if n != len(b):
            sys.exit("ABORT: %s did not fully disassemble (%d of %d B)" % (k, n, len(b)))
    terr_reads = overlay
    if bad_abs:
        for k, a, t in bad_abs:
            print("  ABSOLUTE OPERAND  %s 0x%08X  %s" % (k, a, t))
        sys.exit("ABORT: the cave is NOT position-independent")
    if bad_ret:
        for k, a, t in bad_ret:
            print("  RET IMM16  %s 0x%08X  %s" % (k, a, t))
        sys.exit("ABORT: a `ret n` would corrupt the caller's stack")
    if terr_reads:
        for k, a, t in terr_reads:
            print("  OVERLAY READ  %s 0x%08X  %s" % (k, a, t))
        sys.exit("ABORT: the cave must ignore the overlay byte [field+0x15]")

    # 3. THE TERRAIN TESTS, instruction for instruction. Water is exactly {0x00, 0x0A},
    #    and both of those branches must land on the 0xFFFF store; every NOT_LAND terrain
    #    must branch PAST the LAND_MARK store; no other comparand may touch the terrain
    #    byte. (Until 2026-12-15 this check only said "no comparand 6 or 0x0E". Ice and
    #    sky are compared now: what keeps them out of the water is where the branch goes,
    #    so that is what is checked.)
    import re                                         # used from here to check 14

    def imm(v):
        return str(v) if v < 10 else "0x%x" % v       # capstone's rendering of an immediate

    va, b = cave["build_t1"]
    ins_list = list(md.disasm(b, va))
    txts = ["%s %s" % (i.mnemonic, i.op_str) for i in ins_list]
    reads = [n for n, t in enumerate(txts)
             if t == "mov dl, byte ptr [esi + 0x%x]" % F_TERR]
    if len(reads) != 1:
        sys.exit("ABORT: build_t1 reads the terrain byte [field+0x%x] %d time(s), expected "
                 "exactly 1" % (F_TERR, len(reads)))

    def target(at, mnemonic):
        """The address txts[at] branches to, if it is `mnemonic <addr>`."""
        t = txts[at]
        if not t.startswith(mnemonic + " 0x"):
            sys.exit("ABORT: build_t1's terrain test is `%s` where `%s <label>` was "
                     "expected (after `%s`)" % (t, mnemonic, txts[at - 1]))
        return int(t.split(" ", 1)[1], 16)

    n = reads[0] + 1
    if txts[n] != "test dl, dl":
        sys.exit("ABORT: the terrain byte is not tested for 0 (Water) first: `%s`" % txts[n])
    water_branches = [target(n + 1, "je")]
    if txts[n + 2] != "cmp dl, %s" % imm(0x0A):
        sys.exit("ABORT: CaveWater is not compared second: `%s`" % txts[n + 2])
    water_branches.append(target(n + 3, "je"))
    land_branches = []
    for k, t in enumerate(NOT_LAND):
        at = n + 4 + 2 * k
        if txts[at] != "cmp dl, %s" % imm(t):
            sys.exit("ABORT: terrain 0x%02X is not compared where NOT_LAND lists it: `%s`"
                     % (t, txts[at]))
        land_branches.append(target(at + 1, "je"))
    at = n + 4 + 2 * len(NOT_LAND)
    water_at = txts.index("mov word ptr [eax], 0xffff")
    advance_at = txts.index("add esi, edi")
    if (txts[at:at + 4] != ["mov word ptr [eax], 0x%x" % LAND_MARK,
                            "jmp 0x%x" % ins_list[advance_at].address,
                            "mov word ptr [eax], 0xffff",
                            "add esi, edi"]
            or water_at != at + 2 or advance_at != at + 3):
        sys.exit("ABORT: the marking loop is not: water tests, NOT_LAND tests, the LAND_MARK "
                 "store, a jump over the water store, the 0xFFFF store, the advance.\n  %s"
                 % "\n  ".join(txts[at - 8:at + 4]))
    if any(t != ins_list[water_at].address for t in water_branches):
        sys.exit("ABORT: a water terrain branches somewhere other than the 0xFFFF store")
    if any(t != ins_list[advance_at].address for t in land_branches):
        sys.exit("ABORT: a NOT_LAND terrain branches somewhere other than past the LAND_MARK "
                 "store (it would be marked as water or as land)")
    cmps = [t for t in txts if t.startswith("cmp dl,")]
    if cmps != ["cmp dl, %s" % imm(0x0A)] + ["cmp dl, %s" % imm(t) for t in NOT_LAND]:
        sys.exit("ABORT: the terrain byte is compared with something other than CaveWater "
                 "and NOT_LAND: %s" % cmps)
    # ...and the flood page never reads terrain (a byte at [field+0x14]; the block's own
    # dword stores at +0x14 are not that): its land test comes from the label array
    for k in ("sig_of", "lvl_of", "flood_build"):
        for ins in md.disasm(cave[k][1], cave[k][0]):
            if re.search(r"byte ptr \[\w+ \+ 0x%x\]$" % F_TERR, ins.op_str):
                sys.exit("ABORT: %s @0x%08X reads the terrain byte (%s %s) -- the land "
                         "weighting must come from build_t1's labels"
                         % (k, ins.address, ins.mnemonic, ins.op_str))

    # ...and no operand may reach 0xFFFF the OTHER way, through a sign-extended imm8
    # that capstone renders as `-1`. Every 0xFFFF in this cave must be written out.
    for k in cave["_order"]:
        if k in DATA_BLOCKS:
            continue
        va, b = cave[k]
        for ins in md.disasm(b, va):
            if ins.op_str.endswith(", -1") or ", -1," in ins.op_str:
                sys.exit("ABORT: %s @0x%08X uses a sign-extended -1 immediate (%s) -- "
                         "write the constant out so the listing is unambiguous"
                         % (k, ins.address, "%s %s" % (ins.mnemonic, ins.op_str)))

    # 5. every call target is inside AoWEPACK's CODE section
    for k in cave["_order"]:
        if k in DATA_BLOCKS:
            continue
        va, b = cave[k]
        for ins in md.disasm(b, va):
            if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
                tgt = int(ins.op_str, 16)
                if not (0x55701000 <= tgt < 0x558E7918):
                    sys.exit("ABORT: %s @0x%08X targets 0x%08X, outside CODE"
                             % (k, ins.address, tgt))

    # 6. THE TIER-1 CATASTROPHE GUARD, AT THE BYTE LEVEL.
    #    Up to now the only thing standing between this cave and an O(S * flood)
    #    map-load catastrophe was a paragraph in the docstring saying "GetCount must
    #    never enter the tier-1 key". Prose does not abort a build. These do.
    #
    #    GETCOUNT 0x55762390 must be called EXACTLY ONCE in the entire cave, and that
    #    one call must be in `build_t2` (the sub-list freshness test). If it ever
    #    appears in `ensure`, something per-structure has been wired into the tier-1
    #    key. GETSTRUCT 0x55762364 -- the registry walk -- must appear ONLY in
    #    `harvest`, exactly once, or the per-evaluation path is walking the registry
    #    again.
    def call_count(block, target):
        va, b = cave[block]
        n = 0
        for ins in md.disasm(b, va):
            if (ins.mnemonic == "call" and ins.op_str.startswith("0x")
                    and int(ins.op_str, 16) == target):
                n += 1
        return n

    expect = []
    for k in cave["_order"]:
        if k in DATA_BLOCKS or k == "jtab":
            continue
        expect.append((k, GETCOUNT, 1 if k == "build_t2" else 0))
        expect.append((k, GETSTRUCT, 1 if k == "harvest" else 0))
    names = {GETCOUNT: "TStructureControl.GetCount",
             GETSTRUCT: "TStructureControl.GetStructure"}
    for block, target, want_n in expect:
        got_n = call_count(block, target)
        if got_n != want_n:
            sys.exit("ABORT: %s calls %s 0x%08X %d time(s), expected %d.\n"
                     "  See the CACHING block: GetCount belongs in build_t2 only "
                     "(once), the registry walk in harvest only (once). A GetCount "
                     "reaching `ensure` is the tier-1 catastrophe."
                     % (block, names[target], target, got_n, want_n))
    total_gc = sum(call_count(k, GETCOUNT) for k in cave["_order"] if k not in DATA_BLOCKS)
    if total_gc != 1:
        sys.exit("ABORT: GetCount is called %d times across the cave, expected "
                 "exactly 1" % total_gc)

    # 7. THE USE-AFTER-FREE GUARD, AT THE BYTE LEVEL.
    #    build_t1 can ReallocMem the heap block, and yards[] lives INSIDE that block,
    #    so the realloc can move every pointer the sub-list holds. build_t1's clear of
    #    H_YVALID (and H_YN) is what forces build_t2 to re-harvest afterwards instead
    #    of dereferencing the moved array. It is mandatory, not belt-and-braces, and
    #    the ORDERING is the actual invariant: the clear must execute BEFORE the
    #    ReallocMem call, not merely exist somewhere in the block.
    #
    #    Until now this one line was protected by prose only. QA deleted it from a
    #    scratch copy on 2026-08-26: the build completed clean, verify_cave said
    #    nothing, and the only signal was an unexplained "cave zone differs". Prose in
    #    a docstring stops nobody; this abort does.
    va, b = cave["build_t1"]
    zeroed, realloc_at = {}, []
    for ins in md.disasm(b, va):
        if (ins.mnemonic == "mov" and ins.op_str.endswith(", 0")
                and ins.op_str.startswith("dword ptr [ebx + 0x")):
            disp = int(ins.op_str.split("[ebx + ", 1)[1].split("]", 1)[0], 16)
            zeroed.setdefault(disp, ins.address)
        if (ins.mnemonic == "call" and ins.op_str.startswith("0x")
                and int(ins.op_str, 16) == REALLOC):
            realloc_at.append(ins.address)
    if len(realloc_at) != 1:
        sys.exit("ABORT: build_t1 calls ReallocMem 0x%08X %d time(s), expected exactly "
                 "1. The sub-list invalidation ordering below has no single call site "
                 "to be tested against." % (REALLOC, len(realloc_at)))
    for nm, fld in (("H_YVALID", H_YVALID), ("H_YN", H_YN)):
        if fld not in zeroed:
            sys.exit("ABORT: build_t1 never zeroes %s (0x%08X). That clear is what "
                     "forces a re-harvest after a ReallocMem moves yards[]; without "
                     "it build_t2 dereferences pointers into freed memory. See THE "
                     "SHIPYARD SUB-LIST." % (nm, fld))
        if zeroed[fld] >= realloc_at[0]:
            sys.exit("ABORT: build_t1 zeroes %s (0x%08X) at 0x%08X, which is AT OR "
                     "AFTER the ReallocMem call at 0x%08X. The clear must precede the "
                     "realloc -- a sub-list left valid across a heap move is a "
                     "use-after-free." % (nm, fld, zeroed[fld], realloc_at[0]))

    # 8. THE BALANCE KNOB, READ BACK OFF THE ASSEMBLED BYTES.
    #    Under the flood rule `entry` performs exactly ONE divide: the value the yard
    #    holds by HEXES_PER_GOLD. The instruction before it must load exactly that
    #    immediate, so a re-tune of the rate cannot leave the cave and the --sim
    #    expectations on different numbers.
    va, b = cave["entry"]
    ins_list = list(md.disasm(b, va))
    divs = [i for i, ins in enumerate(ins_list)
            if ins.mnemonic == "div" and ins.op_str == "ecx"]
    if len(divs) != 1:
        sys.exit("ABORT: `entry` contains %d `div ecx` instruction(s), expected exactly "
                 "1 (the yard's hexes by HEXES_PER_GOLD)." % len(divs))
    ecx_imm = re.compile(r"^ecx, (0x[0-9a-fA-F]+|\d+)$")
    imm_movs = [ins for ins in ins_list
                if ins.mnemonic == "mov" and ecx_imm.match(ins.op_str)]
    if len(imm_movs) != 1 or ins_list[divs[0] - 1] is not imm_movs[0]:
        sys.exit("ABORT: the rate load `mov ecx, imm` must be the one instruction "
                 "before `entry`'s divide. Found: %s"
                 % (", ".join("%s %s" % (i.mnemonic, i.op_str) for i in imm_movs) or "none"))
    got_rate = int(imm_movs[0].op_str.split(", ", 1)[1], 0)
    if got_rate != HEXES_PER_GOLD:
        sys.exit("ABORT: the assembled divisor is %d but HEXES_PER_GOLD is %d -- the "
                 "cave and the --sim expectations disagree about the rate."
                 % (got_rate, HEXES_PER_GOLD))

    # 9. THE IDLE BONUS. GetItem is called once in the whole cave, from `entry`, after
    #    the divide (the bonus applies to the yard's gold), and the status test, the
    #    Merchandise test and the round-half-even ladder are all present.
    total_gi = sum(call_count(k, GETITEM) for k in cave["_order"]
                   if k not in DATA_BLOCKS)
    if total_gi != 1 or call_count("entry", GETITEM) != 1:
        sys.exit("ABORT: TProductionQueue.GetItem is called %d time(s) across the cave "
                 "and %d in `entry`; expected exactly 1, in `entry`."
                 % (total_gi, call_count("entry", GETITEM)))
    txts = ["%s %s" % (ins.mnemonic, ins.op_str) for ins in ins_list]
    gi_at = [i for i, ins in enumerate(ins_list) if ins.mnemonic == "call"
             and ins.op_str.startswith("0x") and int(ins.op_str, 16) == GETITEM][0]
    if gi_at < divs[0]:
        sys.exit("ABORT: the idle-bonus GetItem call precedes the payout divide.")
    for want in ("mov ecx, dword ptr [ecx + 0x%x]" % S_PRODCTL,
                 "cmp byte ptr [ecx + 0x%x], %d" % (PC_STATUS, PCS_PRODUCING),
                 "cmp dword ptr [eax + %d], 0x%x" % (ITEM_KIND, KIND_MERCHANDISE),
                 "shr ecx, 2", "and edx, 3", "cmp edx, 2"):
        if want not in txts:
            sys.exit("ABORT: `entry` is missing the idle-bonus instruction `%s`." % want)

    # 10. THE DESTRUCTOR WRAPPER, instruction for instruction: PIC preamble, the one
    #     call to the original destructor, THEN the H_YVALID clear, then a bare ret.
    #     Nothing may touch eax or edx before the call (they carry Self and the flag)
    #     or eax after it (the destructor's result is passed back).
    va, b = cave["on_destroy"]
    pop_at = va + 1 + 5
    want = ["push ebx",
            "call 0x%x" % pop_at,
            "pop ebx",
            "sub ebx, 0x%x" % pop_at,
            "call 0x%x" % DESTROY_ORIG,
            "mov dword ptr [ebx + 0x%x], 0" % H_YVALID,
            "pop ebx",
            "ret "]
    got = ["%s %s" % (ins.mnemonic, ins.op_str) for ins in md.disasm(b, va)]
    if got != want:
        sys.exit("ABORT: on_destroy is not the expected wrapper.\n  got  %s\n  want %s"
                 % (got, want))

    # 11. THE FLOOD'S KNOBS, READ BACK. flood_build adds TICK_CREDIT to every member's
    #     credit each tick, starts each cost at COST_BASE, and compares hex distances
    #     with FLOOD_RADIUS; each must appear as exactly that immediate.
    va, b = cave["flood_build"]
    st = ["%s %s" % (ins.mnemonic, ins.op_str) for ins in md.disasm(b, va)]
    wants = ["add dword ptr [esi + ecx*4 + 0x%x], %d" % (PH_MCRED, TICK_CREDIT),
             "cmp eax, %d" % FLOOD_RADIUS,
             "mov dword ptr [ebp + 0xd8], %d" % COST_BASE]
    for want in wants:
        if want not in st:
            sys.exit("ABORT: flood_build is missing `%s`" % want)

    # 12. THE FLOOD BLOCK'S ONE ALLOCATION. flood_build calls ReallocMem exactly once,
    #     on &H_PUSH, never on &H_HEAP (build_t1's block, which holds yards[]); and the
    #     cave calls ReallocMem in exactly two places, build_t1 and flood_build.
    va, b = cave["flood_build"]
    pl = list(md.disasm(b, va))
    rc = [i for i, ins in enumerate(pl) if ins.mnemonic == "call"
          and ins.op_str.startswith("0x") and int(ins.op_str, 16) == REALLOC]
    if len(rc) != 1:
        sys.exit("ABORT: flood_build calls ReallocMem %d time(s), expected 1" % len(rc))
    lea = [ins for ins in pl[:rc[0]] if ins.mnemonic == "lea" and ins.op_str.startswith("eax,")]
    if not lea or lea[-1].op_str != "eax, [ebx + 0x%x]" % H_PUSH:
        sys.exit("ABORT: flood_build's ReallocMem is not on &H_PUSH")
    total_rc = sum(call_count(k, REALLOC) for k in cave["_order"]
                   if k not in DATA_BLOCKS and k != "jtab")
    if total_rc != 2:
        sys.exit("ABORT: ReallocMem is called %d times across the cave, expected 2"
                 % total_rc)

    # 13. THE JUMP TABLE, the contract build_shipyard_overlay.py calls through.
    va, b = cave["jtab"]
    for slot, name in ((JT_ENSURE, "ensure"),):
        ins = next(md.disasm(b[slot - JTAB_VA:], slot))
        if ins.mnemonic != "jmp" or int(ins.op_str, 16) != cave[name][0]:
            sys.exit("ABORT: jump-table slot 0x%08X is `%s %s`, not jmp %s"
                     % (slot, ins.mnemonic, ins.op_str, name))

    # 14. THE LAND WEIGHTING, read back off the assembled bytes. The emulator is the proof
    #     that it behaves; this is the guard against the constants and the bytes drifting
    #     apart: a LAND_MARK neighbour is counted into one frame slot, that slot is zeroed
    #     at fb_ring's entry, the claim adds it to PH_ACC right after calling fb_ring, and
    #     no frame slot reaches past the `sub esp, FRAME` (the frame was full before it).
    va, b = cave["flood_build"]
    pl = list(md.disasm(b, va))
    st = ["%s %s" % (ins.mnemonic, ins.op_str) for ins in pl]

    def disp(t):
        m = re.search(r"\[ebp \+ (0x[0-9a-f]+)\]$", t)
        return int(m.group(1), 16) if m else None

    def one(lst, what):
        if len(lst) != 1:
            sys.exit("ABORT: flood_build has %d instruction(s) `%s`, expected exactly 1"
                     % (len(lst), what))
        return lst[0]

    i = one([n for n, t in enumerate(st) if t == "cmp edx, 0x%x" % LAND_MARK],
            "cmp edx, LAND_MARK")
    land_slot = disp(st[i + 2]) if st[i + 2].startswith("inc dword ptr [ebp + 0x") else None
    if (st[i + 1].split(" ")[0] != "jne"
            or int(st[i + 1].split(" ")[1], 16) != pl[i + 4].address
            or land_slot is None):
        sys.exit("ABORT: the LAND_MARK compare is not followed by `jne <past the jmp>`, "
                 "`inc dword ptr [ebp + LAND]`, `jmp`.\n  %s" % "\n  ".join(st[i:i + 5]))
    zero = "mov dword ptr [ebp + 0x%x], 0" % land_slot
    ring_at = one([n for n, t in enumerate(st) if t == zero], zero)
    j = one([n for n, t in enumerate(st)
             if t == "add dword ptr [esi + edx*4 + 0x%x], ecx" % PH_ACC],
            "add [PH_ACC], ecx")
    if (st[j - 5] != "call 0x%x" % pl[ring_at].address
            or st[j - 1] != "mov ecx, dword ptr [ebp + 0x%x]" % land_slot
            or not st[j + 1].startswith("inc dword ptr [ebp + 0x")):
        sys.exit("ABORT: the claim does not read [ebp + LAND] into ecx and add it to the "
                 "yard's PH_ACC straight after `call fb_ring`.\n  %s"
                 % "\n  ".join(st[j - 5:j + 2]))
    frame = one([int(t.split(", ")[1], 16) for t in st if t.startswith("sub esp, 0x")],
                "sub esp, FRAME")
    if st.count("add esp, 0x%x" % frame) != 1 or frame > land_slot + 0x10:
        sys.exit("ABORT: the flood frame is 0x%X with the land count at [ebp + 0x%X]: the "
                 "frame must close right after it" % (frame, land_slot))
    used = [d for d in (disp(t) for t in st) if d is not None]
    if max(used) >= frame:
        sys.exit("ABORT: flood_build uses [ebp + 0x%X] past its 0x%X frame"
                 % (max(used), frame))


# ============================================================================
# --sim: pure-Python reference of the whole rule
# ============================================================================
class SimLevel(object):
    def __init__(self, W, H, fill=1):
        self.W, self.H = W, H
        self.t = [fill] * (W * H)      # terrain 1 = plain grass, i.e. not water

    def set(self, x, y, terr):
        self.t[y * self.W + x] = terr


class SimYard(object):
    def __init__(self, L, x, y, owner=1, razed=False, building=False):
        self.L, self.x, self.y = L, x, y
        self.owner, self.razed, self.building = owner, razed, building
        self.freed = False


class SimOther(object):
    """A non-shipyard entry in the structure registry. The harvest walks past it
    (ClassID != TShipyard) and it must never reach the sub-list."""
    pass


def is_land_t(t):
    """A terrain byte as THE LAND WEIGHTING sees it: land is neither water nor NOT_LAND."""
    return t not in WATER and t not in NOT_LAND


def sim_label(levels):
    """Mirrors build_t1 exactly: mark water 0xFFFF and land LAND_MARK (ice, cave ice,
    chasm and sky stay 0), then BFS in (level, y, x) seed order with globally increasing
    region ids, which never reach LAND_MARK."""
    labels, area, nextid = [], {0: 0}, 1
    stop = False
    for lv in levels:
        W, H = lv.W, lv.H
        lab = [0] * (W * H)
        for i in range(W * H):
            if lv.t[i] in WATER:
                lab[i] = 0xFFFF
            elif is_land_t(lv.t[i]):
                lab[i] = LAND_MARK
        if not stop:
            for seed in range(W * H):
                if lab[seed] != 0xFFFF:
                    continue
                if nextid > MAX_REGION_ID:
                    stop = True
                    break
                rid, nextid = nextid, nextid + 1
                lab[seed] = rid
                q = [(seed % W, seed // W)]
                head = 0
                while head < len(q):
                    x, y = q[head]
                    head += 1
                    for dx, dy in (DELTAS_ODD if (x & 1) else DELTAS_EVEN)[:6]:
                        nx, ny = x + dx, y + dy
                        if not (0 <= nx < W and 0 <= ny < H):
                            continue
                        ni = ny * W + nx
                        if lab[ni] != 0xFFFF:
                            continue
                        lab[ni] = rid
                        q.append((nx, ny))
                area[rid] = len(q)
        labels.append(lab)
    return labels, area


def hexdist(x1, y1, x2, y2):
    """Hex distance on the engine's grid (odd columns shifted down): to cube coordinates
    q = x, r = y - (x - (x & 1)) / 2, then max(|dq|, |dr|, |dq + dr|)."""
    r1 = y1 - ((x1 - (x1 & 1)) >> 1)
    r2 = y2 - ((x2 - (x2 & 1)) >> 1)
    dq, dr = x1 - x2, r1 - r2
    return max(abs(dq), abs(dr), abs(dq + dr))


def flood_costs(members):
    """members: [(yard index, group, x, y)] in slot order. A yard's cost per hex is
    COST_BASE + the number of OTHER members of its group within FLOOD_RADIUS; independents
    (group >= GROUP_INDEP) are alone in theirs."""
    out = []
    for k, (_i, g, x, y) in enumerate(members):
        n = 0
        if g < GROUP_INDEP:
            for j, (_j, g2, x2, y2) in enumerate(members):
                if j != k and g2 == g and hexdist(x, y, x2, y2) <= FLOOD_RADIUS:
                    n += 1
        out.append(COST_BASE + n)
    return out


# COUPLED: build_ziggurat_manual.py's ZSS_CORE_JS (the manual's shipyard simulator) is this
# function and flood_costs in JavaScript, checked equal on 800 random maps (2026-11-21; again
# 2026-12-15 with is_land). Change both. The manual reads FLOOD_RADIUS, COST_BASE, TICK_CREDIT,
# HEXES_PER_GOLD from here.
def flood_level(W, H, is_water, is_land, members):
    """THE FLOOD RULE on one level, exactly as flood_build runs it.
    Every tick each member gains TICK_CREDIT. Rounds: every member whose credit covers its
    cost proposes the head of its queue (the nearest free hex it reaches through water it
    holds, its queue being FIFO in distance order, held hexes skipped); a hex proposed by
    several goes to the smallest key = (dist * 8 + seeds) * m + ((slot - turn) mod m), so
    at equal distance the yard with fewer water hexes beside it wins (a yard beside two
    others on a straight shore touches one water hex, and losing it would shut that yard
    out for good), then a rotation by tick; the winner takes
    it, pays its cost and queues the hex's free water neighbours at dist + 1 (sides 0..5
    of the engine's delta table, in that order). Rounds repeat while someone claims; ticks
    repeat while any queue still holds a free hex. Seeds: the free water among the yard's
    own hex and six neighbours (sides 0..6), distance 0.
    THE LAND WEIGHTING: a hex taken is worth VALUE_BASE + its in-bounds neighbours that
    satisfy is_land (fb_ring's [ebp+LAND]).
    Returns (owner per cell: slot + 1, 0 = nobody; value per slot; hexes per slot)."""
    from collections import deque
    m = len(members)
    owner = [0] * (W * H)
    counts = [0] * m
    hexes = [0] * m
    if m == 0:
        return owner, counts, hexes
    cost = flood_costs(members)
    queues = [deque() for _ in range(m)]
    for k, (_i, _g, x, y) in enumerate(members):
        for dx, dy in (DELTAS_ODD if (x & 1) else DELTAS_EVEN)[:7]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and is_water(nx, ny):
                queues[k].append((ny * W + nx, 0, nx, ny))
    seeds = [len(q) for q in queues]          # 0..7: water beside the yard
    credit = [0] * m
    turn = 0
    while turn < TICK_LIMIT:
        turn += 1
        for k in range(m):
            credit[k] += TICK_CREDIT
        rot = turn % m
        while True:
            best, props = {}, []
            for k in range(m):
                q = queues[k]
                while q and owner[q[0][0]]:
                    q.popleft()
                if not q or credit[k] < cost[k]:
                    continue
                c, d = q[0][0], q[0][1]
                key = (d * 8 + seeds[k]) * m + ((k - rot) % m)
                props.append((k, c, key))
                if c not in best or key < best[c]:
                    best[c] = key
            claimed = 0
            for k, c, key in props:
                if best[c] == key and owner[c] == 0:
                    owner[c] = k + 1
                    _c, d, x, y = queues[k].popleft()
                    land = sum(1 for dx, dy in (DELTAS_ODD if (x & 1) else DELTAS_EVEN)[:6]
                               if 0 <= x + dx < W and 0 <= y + dy < H and is_land(x + dx, y + dy))
                    counts[k] += VALUE_BASE + land
                    hexes[k] += 1
                    credit[k] -= cost[k]
                    for dx, dy in (DELTAS_ODD if (x & 1) else DELTAS_EVEN)[:6]:
                        nx, ny = x + dx, y + dy
                        if (0 <= nx < W and 0 <= ny < H and is_water(nx, ny)
                                and not owner[ny * W + nx]):
                            queues[k].append((ny * W + nx, d + 1, nx, ny))
                    claimed += 1
            if not claimed:
                break
        left = False
        for k in range(m):
            q = queues[k]
            while q and owner[q[0][0]]:
                q.popleft()
            if q:
                left = True
        if not left:
            break
    return owner, counts, hexes


def _group(yards, i):
    return GROUP_INDEP + i if yards[i].owner in INDEPENDENT else yards[i].owner


def flood_reference(levels, yards):
    """The rule over a whole map, from terrain, without the cave's caches or its member cap:
    the value each yard holds (0 for one that does not flood)."""
    acc = [0] * len(yards)
    for L, lv in enumerate(levels):
        mem = [(i, _group(yards, i), y.x, y.y) for i, y in enumerate(yards)
               if y.L == L and not y.razed and not y.building]
        _own, counts, _hexes = flood_level(
            lv.W, lv.H, lambda a, b, lv=lv: lv.t[b * lv.W + a] in WATER,
            lambda a, b, lv=lv: is_land_t(lv.t[b * lv.W + a]), mem)
        for (i, _g, _x, _y), n in zip(mem, counts):
            acc[i] = n
    return acc


def ref_gold(levels, yards):
    """Gold per yard by the reference: value div HEXES_PER_GOLD, and 0 for an unowned
    (0xFF) yard (it floods but keeps nothing)."""
    return [0 if y.owner == 0xFF else a // HEXES_PER_GOLD
            for y, a in zip(yards, flood_reference(levels, yards))]


def _bfs_ring(lv, x, y, is_water):
    """Distances through water from the yard's seed ring (used by tests)."""
    from collections import deque
    d, q = {}, deque()
    for dx, dy in (DELTAS_ODD if (x & 1) else DELTAS_EVEN)[:7]:
        nx, ny = x + dx, y + dy
        if 0 <= nx < lv.W and 0 <= ny < lv.H and is_water(nx, ny) and (nx, ny) not in d:
            d[(nx, ny)] = 0
            q.append((nx, ny))
    while q:
        hx, hy = q.popleft()
        for dx, dy in (DELTAS_ODD if (hx & 1) else DELTAS_EVEN)[:6]:
            nx, ny = hx + dx, hy + dy
            if 0 <= nx < lv.W and 0 <= ny < lv.H and is_water(nx, ny) and (nx, ny) not in d:
                d[(nx, ny)] = d[(hx, hy)] + 1
                q.append((nx, ny))
    return d


class SimEngine(object):
    """Mirrors `ensure`: the two-tier cache, the cached shipyard sub-list, and the
    flood block with its signature.

    TIER 1 (sim_label, the flood): keyed on (map identity, day, level count, level-0
    cell count, level-0 field-array base). Rebuilt only when that key moves.
    THE HARVEST (self.yards -> self.ylist): rebuilt only when GetCount moves, tier 1
    ran, or on_destroy fired. Caches POINTERS ONLY.
    THE SIGNATURE (build_t2, every call): the flood block is reused only while its
    tier-1 key, yard count, yards[] pointers and every sig_of() match; otherwise
    flood_build runs in the same evaluation.

    `self.yards` is the STRUCTURE REGISTRY, not the yard list -- it may hold SimOther
    entries, and len(self.yards) is TStructureControl.GetCount.

    Counters: t1_runs (must not track evaluations), harvests (registry changes only),
    flood_runs (signature changes only), t2_runs (every evaluation)."""

    def __init__(self, levels, yards, mapid=1, day=0, fieldbase=0x1000):
        self.levels, self.yards = levels, yards
        self.mapid, self.day, self.fieldbase = mapid, day, fieldbase
        self.key = None
        self.labels = self.area = None
        self.t1_runs = self.t2_runs = self.harvests = self.flood_runs = 0
        self.ylist = []
        self.ycount = None
        self.yvalid = False
        self.P = None

    def _t1key(self):
        l0 = self.levels[0]
        return (self.mapid, self.day, len(self.levels), l0.W * l0.H, self.fieldbase)

    def _harvest(self, n):
        """Mirrors `harvest`: one registry walk, ClassID filter, capped at MAX_YARDS.
        Not one membership byte is read here."""
        self.ylist = [s for s in self.yards if isinstance(s, SimYard)][:MAX_YARDS]
        self.ycount = n
        self.yvalid = True
        self.harvests += 1

    def destroy(self, yard):
        """Mirrors `on_destroy`: the shipyard is freed, THEN the sub-list is
        invalidated. The caller removes it from the registry first, as Deactivate
        does."""
        yard.freed = True
        self.yvalid = False

    @staticmethod
    def sig_of(s):
        if s is None:
            return SIG_NIL
        if s.razed or s.building:
            return SIG_OUT
        return s.owner

    def lvl_of(self, s):
        if s is None or s.razed or s.building:
            return -1
        if not (0 <= s.L < len(self.levels)) or self.levels[s.L].W < 1:
            return -1
        return s.L

    def ensure(self):
        k = self._t1key()
        if k != self.key:                              # TIER 1 -- keyed
            self.labels, self.area = sim_label(self.levels)
            self.key = k
            self.t1_runs += 1
            self.yvalid = False                        # the heap block may have moved
        n = len(self.yards)                            # the ONE GetCount call
        if (not self.yvalid) or n != self.ycount:
            self._harvest(n)
        P = self.P
        fresh = (P is not None and P["valid"] and P["key"] == self.key
                 and P["n"] == len(self.ylist)
                 and all(P["pptr"][i] is s and P["sig"][i] == self.sig_of(s)
                         for i, s in enumerate(self.ylist)))
        if not fresh:
            self.flood_build()
        self.t2_runs += 1

    def flood_build(self):
        """Mirrors flood_build: members per level in sub-list order (the first MAX_LMEM
        per level), water = a label that is neither 0 nor LAND_MARK, land = LAND_MARK
        (all from the day's labelling, as in the cave), then flood_level."""
        ylist = self.ylist
        runs = {}
        for i, s in enumerate(ylist):
            L = self.lvl_of(s)
            if L < 0:
                continue
            run = runs.setdefault(L, [])
            if len(run) >= MAX_LMEM:
                continue
            g = GROUP_INDEP + i if s.owner in INDEPENDENT else s.owner
            run.append((i, g, s.x, s.y))
        acc = [0] * len(ylist)
        hacc = [0] * len(ylist)
        owners = {}
        for L, run in runs.items():
            lv, lab = self.levels[L], self.labels[L]
            own, counts, hexes = flood_level(
                lv.W, lv.H, lambda a, b: lab[b * lv.W + a] not in (0, LAND_MARK),
                lambda a, b: lab[b * lv.W + a] == LAND_MARK, run)
            owners[L] = own
            for (i, _g, _x, _y), n, h in zip(run, counts, hexes):
                acc[i] = n
                hacc[i] = h
        self.P = {"valid": True, "key": self.key, "n": len(ylist),
                  "pptr": list(ylist), "sig": [self.sig_of(s) for s in ylist],
                  "acc": acc, "hacc": hacc, "runs": runs, "owners": owners}
        self.flood_runs += 1

    def units(self, target):
        """The value target holds: VALUE_BASE per hex plus its land neighbours."""
        self.ensure()
        for i, s in enumerate(self.ylist):
            if s is target:
                return self.P["acc"][i]
        return 0

    def hexes(self, target):
        """How many hexes target holds (before the land weighting)."""
        self.ensure()
        for i, s in enumerate(self.ylist):
            if s is target:
                return self.P["hacc"][i]
        return 0

    def income(self, target):
        """`entry` without the idle bonus: the payee guards, then units div rate."""
        self.ensure()
        if target.razed or target.building or target.owner == 0xFF:
            return 0
        return self.units(target) // HEXES_PER_GOLD


def sim_income(levels, yards, target):
    """One-shot evaluation on a fresh cache."""
    return SimEngine(levels, yards).income(target)


def sim_paid(g, status, head_kind):
    """Mirrors `entry`'s idle-bonus tail on the water income g. head_kind is the kind
    dword of queue item 0, or None for a nil control / empty queue."""
    if g == 0 or status is None:
        return g
    if status == PCS_PRODUCING and head_kind != KIND_MERCHANDISE:
        return g
    q, r = g >> 2, g & 3
    if r == 3 or (r == 2 and q & 1):
        q += 1
    return g + q


def _sea_column(lv, x, y0, n, terr=0x00):
    """A vertical run in one column is connected under both parities (delta (0,1))
    and touches no other column, so it is a body of exactly n hexes."""
    for i in range(n):
        lv.set(x, y0 + i, terr)


def _rect_sea(W=40, H=30):
    """The spec's worked-example sea: water x 1..W, y 1..H, land all round."""
    lv = SimLevel(W + 2, H + 2)
    for y in range(1, H + 1):
        for x in range(1, W + 1):
            lv.set(x, y, 0x00)
    return lv


def _column(n, terr=0x00):
    """A vertical run of n water hexes in a 3-wide level: connected under both parities
    (delta (0, 1)) and touching no other column, so it is one body of exactly n hexes --
    the owner's one-hex river, each hex with land at two hexes left and two right."""
    lv = SimLevel(3, n + 4)
    _sea_column(lv, 1, 2, n, terr)
    return lv


def hex_value(lv, x, y):
    """THE LAND WEIGHTING straight from the owner's wording, for the checks: independent
    of build_t1's labels and of the flood. A hex is VALUE_BASE plus its in-bounds land
    neighbours; off-map is nothing."""
    return VALUE_BASE + sum(
        1 for dx, dy in (DELTAS_ODD if (x & 1) else DELTAS_EVEN)[:6]
        if 0 <= x + dx < lv.W and 0 <= y + dy < lv.H
        and is_land_t(lv.t[(y + dy) * lv.W + x + dx]))


def water_value(lv):
    """What a yard would hold if it took every water hex of the level."""
    return sum(hex_value(lv, x, y) for y in range(lv.H) for x in range(lv.W)
               if lv.t[y * lv.W + x] in WATER)


def _island(terr):
    """A 9x9 open sea, the yard's hex on (0, 0), and one hex of `terr` at (4, 4): the
    owner's 1-hex island. 79 water hexes, of which two touch the yard's hex."""
    lv = SimLevel(9, 9, fill=0x00)
    lv.set(0, 0, 1)
    lv.set(4, 4, terr)
    return lv


def _random_case(rng):
    """A random 1-3 level map with water blobs and 0-9 yards (owners 0, 1, 2 and
    independents; some razed or building), for the engine-vs-reference sweep."""
    levels = []
    for _ in range(rng.randint(1, 3)):
        W, H = rng.randint(6, 18), rng.randint(6, 16)
        lv = SimLevel(W, H)
        for _b in range(rng.randint(1, 4)):
            cx, cy = rng.randrange(W), rng.randrange(H)
            for _s in range(rng.randint(3, W * H // 2)):
                lv.set(cx, cy, rng.choice((0x00, 0x00, 0x0A)))
                dx, dy = rng.choice(DELTAS_ODD[:6] if cx & 1 else DELTAS_EVEN[:6])
                cx, cy = min(W - 1, max(0, cx + dx)), min(H - 1, max(0, cy + dy))
        for _ in range(rng.randint(0, 3)):
            # "neither" hexes: ice, and since 2026-12-15 cave ice, chasm and sky as well
            # -- not water, and no credit to the water beside them
            lv.set(rng.randrange(W), rng.randrange(H), rng.choice(NOT_LAND))
        levels.append(lv)
    yards = []
    for _ in range(rng.randint(0, 9)):
        L = rng.randrange(len(levels))
        lv = levels[L]
        yards.append(SimYard(L, rng.randrange(lv.W), rng.randrange(lv.H),
                             owner=rng.choice((0, 0, 1, 1, 2, 0xFF)),
                             razed=rng.random() < 0.1, building=rng.random() < 0.1))
    return levels, yards


def run_sim():
    import random
    fails = []
    ran = [0]          # assertions actually EXECUTED, counted at runtime

    def check(name, got, want):
        ran[0] += 1
        ok = got == want
        print("  %-62s %-10s %s" % (name, "got %s" % (got,) if len(str(got)) < 9 else "",
                                    "OK" if ok else "FAIL (got %s, want %s)" % (got, want)))
        if not ok:
            fails.append(name)

    def col(n, terr=0x00):
        """What a lone yard holds on _column(n): the whole river."""
        return water_value(_column(n, terr))

    print("--sim: pure-Python reference of the shipyard flood rule")
    print("       1 gold per %d value; a held hex is worth %d + its adjacent land hexes; "
          "your shipyards within %d hexes slow each other\n"
          % (HEXES_PER_GOLD, VALUE_BASE, FLOOD_RADIUS))

    # ---- the flood's speeds ---------------------------------------------------
    mem = [(0, 1, 20, 31), (1, 1, 21, 31), (2, 1, 30, 31), (3, 1, 26, 31), (4, 2, 22, 31),
           (5, GROUP_INDEP + 5, 23, 31), (6, GROUP_INDEP + 6, 24, 31)]
    check("costs: neighbours of one player within the radius count, rivals and "
          "independents never", flood_costs(mem), [4, 4, 3, 5, 2, 2, 2])
    check("hex distance is symmetric and 1 between neighbours",
          (hexdist(4, 4, 5, 4), hexdist(5, 4, 4, 5), hexdist(4, 4, 5, 3),
           hexdist(0, 0, 6, 0), hexdist(2, 7, 9, 1)),
          (1, 1, 1, 6, hexdist(9, 1, 2, 7)))

    # ---- THE LAND WEIGHTING: the owner's examples (2026-12-15) -----------------
    # "water hexes to be more lucrative for each land hex they have adjacent to them ...
    # a 1-hex island would double the value of all water hexes around it, while a thin
    # 1-hex river's hexes would be 5x value -- the 1x base value, plus 4x for the four
    # adjacent land tiles", and "exclude chasm, sky, and ice".
    y = SimYard(0, 0, 2)
    check("a 1-hex river of 100 hexes: 5 each, 6 at the two ends -> 502",
          flood_reference([_column(100)], [y]), [502])
    check("...5 per hex, the base plus four land neighbours, 6 where the river ends",
          [hex_value(_column(100), 1, r) for r in (2, 52, 101)], [6, 5, 6])
    check("Cave Water beside land counts the same",
          flood_reference([_column(100, 0x0A)], [y]), [502])
    y = SimYard(0, 0, 0)
    check("a 1-hex island doubles its ring: 79 hexes + 2 beside the yard + 6 -> 87",
          flood_reference([_island(1)], [y]), [87])
    # Owner, 2026-12-17: "Cave Ice counts as ice, lava and border don't count as land, but
    # also don't count as water" -- each of the six is neither: not water, and worth
    # nothing to the water beside it
    for terr, name in ((ICE, "Ice"), (CAVE_ICE, "Cave Ice"), (CHASM, "Chasm"), (SKY, "Sky"),
                       (LAVA, "Lava"), (BORDER, "Border")):
        check("...a hex of %s there instead is neither water nor land: 79 + 2 -> 81" % name,
              flood_reference([_island(terr)], [y]), [81])
    edge = SimLevel(1, 101)
    _sea_column(edge, 0, 1, 100)
    check("the edge of the map adds nothing: a river alone at the border is 100 + 1 -> 101",
          flood_reference([edge], [y]), [101])
    labs, area = sim_label([_island(ICE)])
    flat = labs[0]
    rid = flat[9]
    check("labels: the yard's hex is LAND_MARK, the ice hex 0, the water a region id",
          (flat[0], flat[4 * 9 + 4], 1 <= rid < LAND_MARK, flat.count(LAND_MARK), area[rid]),
          (LAND_MARK, 0, True, 1, 79))
    plain = SimLevel(5, 5)
    labs, area = sim_label([plain])
    check("labels: an all-land level is all LAND_MARK and gets no region",
          (labs[0].count(LAND_MARK), area), (25, {0: 0}))
    yy = SimYard(0, 2, 2)
    check("a yard on an all-land level holds nothing", sim_income([plain], [yy], yy), 0)
    check("a region id can never be the land marker", MAX_REGION_ID < LAND_MARK, True)
    sea = _rect_sea()
    mem = [(0, 1, 20, 31), (1, 2, 20, 0)]
    is_w = lambda a, b: sea.t[b * sea.W + a] in WATER
    own, val, nh = flood_level(sea.W, sea.H, is_w,
                               lambda a, b: is_land_t(sea.t[b * sea.W + a]), mem)
    own0, val0, nh0 = flood_level(sea.W, sea.H, is_w, lambda a, b: False, mem)
    held = [[i for i, o in enumerate(own) if o == k + 1] for k in range(2)]
    check("the weighting moves no border: same holders with and without land credit",
          (own == own0, val0 == nh0), (True, True))
    check("each yard's value is the sum of its hexes' values (40x30 sea, 1 v 1)",
          ([nh[k] for k in range(2)], val),
          ([len(h) for h in held],
           [sum(hex_value(sea, i % sea.W, i // sea.W) for i in h) for h in held]))
    check("...and more than its hex count", [v > h for v, h in zip(val, nh)], [True, True])

    # ---- a yard alone takes its whole body, however far it reaches ---------
    y = SimYard(0, 0, 2)
    for n in (200, 99, HEXES_PER_GOLD - 1, HEXES_PER_GOLD, 400):
        check("lone yard on a %d-hex river -> its value div %d" % (n, HEXES_PER_GOLD),
              sim_income([_column(n)], [y], y), col(n) // HEXES_PER_GOLD)
    lv = _column(400)
    a, b = SimYard(0, 0, 2), SimYard(0, 2, 401, owner=2)
    ha, hb = flood_reference([lv], [a, b])
    check("two rivals at the ends of a 400-hex river hold half each (+-2 hexes)",
          (abs(ha - hb) <= 2 * hex_value(lv, 1, 2), ha + hb), (True, col(400)))

    # ---- the owner's examples (2026-11-16), pinned at 12 hexes / radius 6 -------
    # (hex COUNTS, from before the land weighting: the rate alone can no longer bring
    # these numbers back, so the block stays skipped unless all four knobs return)
    if HEXES_PER_GOLD == 12 and FLOOD_RADIUS == 6 and COST_BASE == 2 and TICK_CREDIT == 2:
        N, S = 0, 31

        def paid(yards):
            out = {}
            for y, g in zip(yards, ref_gold([_rect_sea()], yards)):
                if y.owner not in INDEPENDENT:
                    out[y.owner] = out.get(y.owner, 0) + sim_paid(g, 0, None)
            return (out.get(1, 0), out.get(2, 0))

        def Y(x, y, o=1):                       # you are player 1, the rival player 2
            return SimYard(0, x, y, owner=o)
        R = Y(20, N, 2)
        spec = [
            ("one yard alone", [Y(20, S)], (125, 0)),
            ("1 v 1 opposite", [R, Y(20, S)], (62, 62)),
            ("2 side by side", [R, Y(20, S), Y(21, S)], (70, 54)),
            ("2, 20 apart", [R, Y(10, S), Y(30, S)], (82, 41)),
            ("3 side by side", [R, Y(19, S), Y(20, S), Y(21, S)], (74, 50)),
            ("3 in the corner", [R, Y(1, S), Y(2, S), Y(3, S)], (70, 52)),
            ("3, 13 apart", [R, Y(7, S), Y(20, S), Y(33, S)], (92, 31)),
            ("3 round the sea", [R, Y(20, S), Y(0, 15), Y(41, 15)], (92, 31)),
            ("crowding: 2 at the rival's +-3", [Y(20, S, 2), Y(17, S), Y(23, S)], (69, 54)),
            ("1 v 1 plus a neutral-player (owner 0) yard", [R, Y(20, S), Y(0, 15, 0)], (46, 46)),
            ("1 v 1 plus an unowned yard", [R, Y(20, S), Y(0, 15, 0xFF)], (46, 46)),
        ]
        for name, yards, want in spec:
            check("example: " + name + " (you, rival)", paid(yards), want)
        three = flood_reference([_rect_sea()], [R, Y(19, S), Y(20, S), Y(21, S)])
        check("3 side by side: the outer two are not shut out at the start",
              min(three[1], three[3]) > 100, True)
        two0 = flood_reference([_rect_sea()], [R, Y(20, S, 0), Y(21, S, 0)])
        two3 = flood_reference([_rect_sea()], [R, Y(20, S, 3), Y(21, S, 3)])
        check("two neutral yards side by side do not slow each other",
              sum(two0[1:]) > sum(two3[1:]), True)
    else:
        print("  (examples skipped: pinned at 12 hexes per gold, radius 6, cost 2 + k)")

    # ---- membership --------------------------------------------------------
    lv = _column(200)
    owned, indep = SimYard(0, 0, 2), SimYard(0, 2, 150, owner=0xFF)
    g = [sim_income([lv], [owned, indep], t) for t in (owned, indep)]
    acc = flood_reference([lv], [owned, indep])
    check("an unowned yard keeps nothing", g[1], 0)
    check("...but floods, which the owned yard does not get",
          (acc[1] > 0, g[0] < col(200) // HEXES_PER_GOLD), (True, True))
    for flag in ("building", "razed"):
        b = SimYard(0, 2, 150)
        setattr(b, flag, True)
        check("a %s yard neither floods nor earns" % flag,
              [sim_income([lv], [owned, b], t) for t in (owned, b)],
              [col(200) // HEXES_PER_GOLD, 0])

    # ---- the engine equals the reference ------------------------------------
    rng = random.Random(20261116)
    bad = 0
    over = 0
    wbad = 0
    for case in range(300):
        levels, yards = _random_case(rng)
        eng = SimEngine(levels, yards)
        got = [eng.units(y) for y in yards]
        got_h = [eng.hexes(y) for y in yards]
        eng.ensure()                       # a case with no yard has not run yet
        want = flood_reference(levels, yards)
        if got != want:
            bad += 1
            if bad <= 3:
                print("     case %d: engine %s reference %s" % (case, got, want))
        # every water hex a flooding yard can reach is held exactly once ...
        reach = set()
        for y in yards:
            if y.razed or y.building:
                continue
            lv = levels[y.L]
            for h in _bfs_ring(lv, y.x, y.y, lambda a, b, lv=lv: lv.t[b * lv.W + a] in WATER):
                reach.add((y.L,) + h)
        if sum(got_h) != len(reach):
            over += 1
        # ... and every level's value is the sum of hex_value over the hexes held there
        for L, own in eng.P["owners"].items():
            lv = levels[L]
            held_v = sum(hex_value(lv, i % lv.W, i // lv.W) for i, o in enumerate(own) if o)
            if held_v != sum(eng.units(y) for y in yards if y.L == L):
                wbad += 1
    check("engine == reference on 300 random maps (value per yard)", bad, 0)
    check("every reachable water hex is held exactly once", over, 0)
    check("every level's value is the sum of its held hexes' (1 + land)", wbad, 0)

    # ---- the member cap ------------------------------------------------------
    lv = SimLevel(2, MAX_LMEM + 4)
    _sea_column(lv, 1, 0, MAX_LMEM + 4)
    many = [SimYard(0, 0, y) for y in range(MAX_LMEM + 1)]
    eng = SimEngine([lv], many)
    check("the %dth yard on a level neither floods nor earns" % (MAX_LMEM + 1),
          eng.units(many[-1]), 0)
    check("...and the first %d split the water as if it were absent" % MAX_LMEM,
          [eng.units(y) for y in many[:-1]], flood_reference([lv], many[:-1]))

    # ---- MID-TURN STATE CHANGES RE-RUN THE FLOOD PASS, NOT THE LABELLING -----
    lv = _column(200)
    a, b = SimYard(0, 0, 2), SimYard(0, 2, 150, building=True)
    eng = SimEngine([lv], [a, b])
    check("t0: A alone (B still building)", eng.income(a), col(200) // HEXES_PER_GOLD)
    check("t0: B earns nothing while building", eng.income(b), 0)
    b.building = False
    check("completion, SAME day: A and B as the reference says",
          [eng.income(a), eng.income(b)], ref_gold([lv], [a, b]))
    check("...the labelling pass did NOT re-run", eng.t1_runs, 1)
    check("...the sub-list was harvested once", eng.harvests, 1)
    check("...the flood pass ran twice (before and after)", eng.flood_runs, 2)
    b.owner = 2
    check("capture, SAME day: the split follows the new owner",
          [eng.income(a), eng.income(b)], ref_gold([lv], [a, b]))
    check("...via one more flood pass and no labelling", (eng.flood_runs, eng.t1_runs), (3, 1))
    pr = eng.flood_runs
    eng.income(a)
    eng.income(b)
    check("unchanged evaluations reuse the flood block", eng.flood_runs, pr)
    b.razed = True
    check("razing, SAME day: A takes the whole body back",
          [eng.income(a), eng.income(b)], [col(200) // HEXES_PER_GOLD, 0])
    eng.day += 1
    eng.income(a)
    check("a day rollover re-runs the labelling pass", eng.t1_runs, 2)

    # ---- TERRAIN CHANGED MID-DAY REACHES THE WEIGHT AT THE NEXT LABELLING ----
    # The land test lives in the labels, so like the water test it follows the day:
    # a hex frozen at noon still credits its neighbours until the next labelling.
    lv = _island(1)
    y = SimYard(0, 0, 0)
    eng = SimEngine([lv], [y])
    check("island at dawn: 87", eng.units(y), 87)
    lv.set(4, 4, ICE)
    check("...the island freezes, SAME day: still 87 (no labelling)", 
          (eng.units(y), eng.t1_runs), (87, 1))
    eng.day += 1
    check("...next day: 81", (eng.units(y), eng.t1_runs), (81, 2))

    # ---- MAP-LOAD REGISTRATION STORM -----------------------------------------
    # The regression test for the tier-1 key: the registry GROWS one entry at a time
    # and every yard is evaluated after each registration.
    def storm(engine_cls):
        lv = _column(200)
        eng = engine_cls([lv], [])
        evals = 0
        for k in range(6):
            eng.yards.append(SimYard(0, 0, 3 + k * 30))
            for y in eng.yards:
                eng.income(y)
                evals += 1
        return eng, evals

    eng, evals = storm(SimEngine)
    check("storm: 6 registrations produce 21 evaluations", evals, 21)
    check("storm: the LABELLING PASS RAN ONCE across all of them", eng.t1_runs, 1)
    check("storm: one harvest and one flood pass per registration",
          (eng.harvests, eng.flood_runs), (6, 6))

    class _RegressedEngine(SimEngine):
        """The exact regression the CACHING block forbids -- a per-structure term in
        the TIER-1 key. Never make SimEngine look like this."""
        def _t1key(self):
            l0 = self.levels[0]
            return (self.mapid, self.day, len(self.levels), l0.W * l0.H,
                    self.fieldbase, len(self.yards))

    bad_eng, _ = storm(_RegressedEngine)
    check("storm DETECTS a per-structure tier-1 key (regressed t1_runs > 1)",
          bad_eng.t1_runs > 1, True)

    # ---- the cached shipyard sub-list tracks the registry -----------------------
    lv = _column(200)
    a, b = SimYard(0, 0, 2), SimYard(0, 2, 150)
    eng = SimEngine([lv], [a])
    eng.income(a)
    eng.yards.append(b)
    check("sub-list: a new yard is picked up in the same evaluation",
          eng.income(a), ref_gold([lv], [a, b])[0])
    eng.yards.remove(b)
    check("sub-list: a removed yard stops flooding at once",
          eng.income(a), col(200) // HEXES_PER_GOLD)
    eng2 = SimEngine([lv], [SimOther(), a, SimOther()])
    eng2.ensure()
    check("sub-list: non-shipyards are filtered out of the harvest", len(eng2.ylist), 1)
    many = [SimYard(0, 0, 3) for _ in range(MAX_YARDS + 5)]
    eng3 = SimEngine([lv], many)
    eng3._harvest(len(many))
    check("sub-list: the harvest stops at MAX_YARDS", len(eng3.ylist), MAX_YARDS)

    # ---- the editor's Cut + Paste: a free and a registration in one gap ---------
    def cut_paste(engine_cls):
        lv = _column(200)
        a, b = SimYard(0, 0, 2), SimYard(0, 2, 100)
        eng = engine_cls([lv], [a, b])
        eng.income(a)
        eng.yards.remove(b)
        eng.destroy(b)
        c = SimYard(0, 2, 180)
        eng.yards.append(c)
        return eng, eng.income(a), ref_gold([lv], [a, c])[0]

    eng, got, want = cut_paste(SimEngine)
    check("cut+paste: the sub-list holds no freed shipyard",
          any(s.freed for s in eng.ylist), False)
    check("cut+paste: the pasted yard floods at once", got, want)

    class _NoDestroyEngine(SimEngine):
        """The pre-2026-10-31 cave: nothing invalidates the sub-list on a free."""
        def destroy(self, yard):
            yard.freed = True

    bad_eng, _, _ = cut_paste(_NoDestroyEngine)
    check("cut+paste DETECTS a missing on_destroy (stale freed entry)",
          any(s.freed for s in bad_eng.ylist), True)

    # ---- water, levels, ice -----------------------------------------------------
    l0, l1 = _column(200), _column(100)
    y0, y1, y2 = SimYard(0, 0, 2), SimYard(1, 0, 2), SimYard(0, 2, 2, owner=1)
    check("levels never merge: a level-1 yard ignores level-0 rivals",
          sim_income([l0, l1], [y0, y1, y2], y1), col(100) // HEXES_PER_GOLD)
    for terr, name in ((ICE, "Ice(6)"), (CHASM, "Chasm(0x0B)"), (SKY, "Sky(0x0E)"),
                       (LAVA, "Lava(9)"), (BORDER, "Border(0x0F)")):
        lv = SimLevel(3, 104)
        _sea_column(lv, 1, 2, 100)
        y = SimYard(0, 0, 2)
        lv.set(1, 52, terr)
        check("%s cuts the body: the yard keeps only its half" % name,
              sim_income([lv], [y], y),
              sum(hex_value(lv, 1, r) for r in range(2, 52)) // HEXES_PER_GOLD)
    lv = SimLevel(3, 104)
    _sea_column(lv, 1, 2, 100, terr=0x0A)
    y = SimYard(0, 0, 2)
    check("CaveWater 0x0A is water", sim_income([lv], [y], y), col(100, 0x0A) // HEXES_PER_GOLD)
    lv = SimLevel(3, 104)
    _sea_column(lv, 1, 2, 100, terr=0x0E)
    check("terrain 0x0E (SKY) is NOT water", sim_income([lv], [y], y), 0)
    lv = SimLevel(5, 204)
    _sea_column(lv, 1, 2, 100)
    _sea_column(lv, 3, 2, 200)
    y = SimYard(0, 2, 10)
    check("a yard between two bodies takes both",
          sim_income([lv], [y], y), water_value(lv) // HEXES_PER_GOLD)

    # ---- the idle bonus -----------------------------------------------------------
    bad = [g for g in range(0, 5000) if sim_paid(g, 0, None) != g + round(g * 0.25)]
    check("idle: integer ladder == g + Round(g * 0.25) for g in 0..4999", bad, [])
    check("idle: g = 1, 2, 3, 6, 10 -> 1, 2, 4, 8, 12",
          [sim_paid(g, 0, None) for g in (1, 2, 3, 6, 10)], [1, 2, 4, 8, 12])
    check("producing a ship earns no bonus", sim_paid(8, PCS_PRODUCING, 0x01), 8)
    check("producing Merchandise earns the bonus",
          sim_paid(8, PCS_PRODUCING, KIND_MERCHANDISE), 10)
    check("a nil production control earns no bonus", sim_paid(8, None, None), 8)

    # dump_deltas() sys.exit()s on a mismatch: a real assertion outside the tally.
    dump_deltas()
    print("  %-62s %-10s OK" % ("HSEPack delta tables match the embedded copy", ""))

    print("\n--sim: %d checks, %s"
          % (ran[0], "ALL PASS" if not fails
             else "%d FAILURE(S): %s" % (len(fails), ", ".join(fails))))
    return 1 if fails else 0




# ============================================================================
# --emulate: the assembled cave itself, under unicorn, against the Python mirror
# ============================================================================
def run_emulate(data, cave):
    """Load AoWEPACK at its link base (load delta 0), write the caves, stub every
    engine routine the cave calls (GetMapLevel, GetCount, GetStructure, ReallocMem,
    FillChar, GetItem, the destructor, ClassID), build fake maps from the --sim cases,
    and compare what `entry` returns -- and the flood block's acc[] -- with SimEngine.
    Every call checks esp and the callee-saved registers."""
    import random
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                                   UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                                   UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP)
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    base, secs = pe_sections(data)
    IMG_END = 0x55900000
    HEAP, STUB, STK, MAGIC = 0x10000000, 0x20000000, 0x30000000, 0x40000000
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(base, IMG_END - base)
    mu.mem_map(HEAP, 0x4000000)
    mu.mem_map(STUB, 0x10000)
    mu.mem_map(STK, 0x100000)
    mu.mem_map(MAGIC, 0x1000)
    for name, vaddr, vsize, praw, sraw in secs:
        if sraw and base + vaddr < IMG_END:
            n = min(sraw, vsize or sraw, IMG_END - base - vaddr)
            mu.mem_write(base + vaddr, bytes(data[praw:praw + n]))
    for k in cave["_order"]:
        va, b = cave[k]
        mu.mem_write(va, b)
    w32 = lambda a, v: mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
    r32 = lambda a: struct.unpack("<I", mu.mem_read(a, 4))[0]
    w8 = lambda a, v: mu.mem_write(a, bytes([v & 0xFF]))
    reg = mu.reg_read

    heap = [HEAP]
    sizes = {}

    def alloc(n):
        a = heap[0]
        heap[0] += (n + 31) & ~15
        mu.mem_write(a, b"\x00" * n)
        return a

    def ret_now():
        sp = reg(UC_X86_REG_ESP)
        mu.reg_write(UC_X86_REG_EIP, r32(sp))
        mu.reg_write(UC_X86_REG_ESP, sp + 4)

    stats = {"realloc": 0, "destroy": 0}

    def h_realloc(uc, addr, size, ud):
        pp, n = reg(UC_X86_REG_EAX), reg(UC_X86_REG_EDX)
        old = r32(pp)
        new = alloc(n)
        mu.mem_write(new, b"\xA5" * n)          # garbage, as a fresh Delphi block is
        if old:
            keep = min(sizes.get(old, 0), n)
            mu.mem_write(new, bytes(mu.mem_read(old, keep)))
        sizes[new] = n
        w32(pp, new)
        stats["realloc"] += 1
        ret_now()

    def h_fill(uc, addr, size, ud):
        p, n, c = reg(UC_X86_REG_EAX), reg(UC_X86_REG_EDX), reg(UC_X86_REG_ECX) & 0xFF
        if n:
            mu.mem_write(p, bytes([c]) * n)
        ret_now()

    def h_destroy(uc, addr, size, ud):
        stats["destroy"] += 1
        ret_now()

    def hook(at, fn):
        mu.mem_write(at, b"\xCC")
        mu.hook_add(UC_HOOK_CODE, fn, begin=at, end=at)

    def stub(src, at):
        mu.mem_write(at, bytes(ks.asm(src, at)[0]))

    for thunk in (REALLOC, FILLCHAR):
        assert mu.mem_read(thunk, 2) == b"\xFF\x25", "%08X is not a jmp [iat] thunk" % thunk
    hook(REALLOC, h_realloc)
    hook(FILLCHAR, h_fill)
    hook(DESTROY_ORIG, h_destroy)
    stub("mov eax, dword ptr [eax + edx*4 + 0x40]\nret", GETLVL)
    stub("mov eax, dword ptr [eax + 4]\nret", GETCOUNT)
    stub("cmp edx, dword ptr [eax + 4]\njae n\nmov eax, dword ptr [eax + 8]\n"
         "mov eax, dword ptr [eax + edx*4]\nret\nn:\nxor eax, eax\nret", GETSTRUCT)
    stub("mov eax, dword ptr [eax + 4]\nret", GETITEM)        # queue -> its head item
    YVMT, OVMT = STUB + 0x100, STUB + 0x200
    w32(YVMT + 0x24, STUB + 0x400)
    w32(OVMT + 0x24, STUB + 0x410)
    stub("mov eax, 0x%X\nret" % CLASSID_SHIPYARD, STUB + 0x400)
    stub("mov eax, 0x12345\nret", STUB + 0x410)

    STACK_TOP = STK + 0xF0000
    fails = []

    def call(addr, eax=0, ebx=0xB1B1B1B1):
        """ebx: junk for `entry` (it finds its own load delta), 0 -- the delta at the link
        base -- for the jump table's entries, which expect it."""
        sp = STACK_TOP - 4
        w32(sp, MAGIC)
        regs = {UC_X86_REG_EAX: eax, UC_X86_REG_EDX: 0xEDEDEDED, UC_X86_REG_ECX: 0xC1C1C1C1,
                UC_X86_REG_EBX: ebx, UC_X86_REG_ESI: 0x51515151,
                UC_X86_REG_EDI: 0xD1D1D1D1, UC_X86_REG_EBP: 0xB9B9B9B9,
                UC_X86_REG_ESP: sp}
        for r, v in regs.items():
            mu.reg_write(r, v)
        mu.emu_start(addr, MAGIC, count=400_000_000)
        if reg(UC_X86_REG_ESP) != STACK_TOP:
            fails.append("%08X: esp off by %d" % (addr, reg(UC_X86_REG_ESP) - STACK_TOP))
        for r, nm in ((UC_X86_REG_EBX, "ebx"), (UC_X86_REG_ESI, "esi"),
                      (UC_X86_REG_EDI, "edi"), (UC_X86_REG_EBP, "ebp")):
            if reg(r) != regs[r]:
                fails.append("%08X: %s not preserved" % (addr, nm))
        return reg(UC_X86_REG_EAX)

    class World(object):
        """Fake engine objects for one SimEngine case. Rebuilt per case; the BSS
        header and the flood block persist across cases unless reset()."""
        def __init__(self, levels, registry, mapid):
            self.levels, self.mapid = levels, mapid
            self.M = alloc(0x200)
            self.C = alloc(0x100)
            w32(self.M + MAP_CONTAINER, self.C)
            w32(self.C + CONT_NLEV, len(levels))
            self.lvs, self.fields = [], []
            for L, lv in enumerate(levels):
                LV = alloc(0x40)
                F = alloc(lv.W * lv.H * 0x20)
                w32(LV + L_W, lv.W); w32(LV + L_H, lv.H); w32(LV + L_COUNT, lv.W * lv.H)
                w32(LV + L_STRIDE, 0x20); w32(LV + L_FIELDS, F)
                for y in range(lv.H):
                    for x in range(lv.W):
                        f = F + 0x20 * (y * lv.W + x)
                        w8(f + F_X, x); w8(f + F_Y, y); w8(f + F_L, L)
                        w8(f + F_TERR, lv.t[y * lv.W + x])
                w32(self.C + 0x40 + 4 * L, LV)
                self.lvs.append(LV)
                self.fields.append(F)
            self.R = alloc(0x10)
            self.arr = alloc(4 * (len(registry) + 64))
            w32(self.M + MAP_REGISTRY, self.R)
            self.obj = {}
            self.set_registry(registry)
            self.set_day(0)
            w32(MAPGLOBAL, self.M)

        def set_day(self, day):
            w32(self.M + MAP_DAY, day)

        def ptr(self, s):
            if id(s) not in self.obj:
                if isinstance(s, SimYard):
                    o = alloc(0x60)
                    w32(o, YVMT)
                else:
                    o = alloc(0x60)
                    w32(o, OVMT)
                self.obj[id(s)] = o
            return self.obj[id(s)]

        def sync(self, s):
            o = self.ptr(s)
            if isinstance(s, SimYard):
                lv = self.levels[s.L]
                w32(o + S_FIELD, self.fields[s.L] + 0x20 * (s.y * lv.W + s.x))
                w8(o + S_BUILD, 0 if s.building else 0xFF)
                w8(o + S_OWNER, s.owner)
                w8(o + S_RAZED, 1 if s.razed else 0)
                w32(o + S_PRODCTL, 0)
            return o

        def set_registry(self, registry):
            self.registry = list(registry)
            w32(self.R + 4, len(registry))
            w32(self.R + 8, self.arr)
            for i, s in enumerate(registry):
                w32(self.arr + 4 * i, self.sync(s))

        def income(self, s):
            return call(cave["entry"][0], self.sync(s))

        def acc_of(self, s):
            P = r32(H_PUSH)
            yards = r32(H_HEAP) + r32(H_YOFF)
            for i in range(r32(H_YN)):
                if r32(yards + 4 * i) == self.ptr(s):
                    return r32(P + PH_ACC + 4 * i)
            return 0

    print("--emulate: the assembled cave under unicorn vs the Python mirror\n")
    ran = [0]

    def check(name, cond):
        ran[0] += 1
        print("  [%s] %s" % ("ok" if cond else "FAIL", name))
        if not cond:
            fails.append(name)

    def compare(world, eng, yards, tag):
        bad = []
        for s in world.registry:
            world.sync(s)
        for s in yards:
            w32(H_BUSY, 0)
            g = world.income(s)
            want = eng.income(s)
            if g != want or (not (s.razed or s.building or s.owner == 0xFF)
                             and world.acc_of(s) != eng.units(s)):
                bad.append((g, want, world.acc_of(s), eng.units(s)))
        if bad:
            print("     %s: %s" % (tag, bad[:3]))
        return not bad

    # 1. random maps (fresh world per case: a new map pointer forces tier 1)
    rng = random.Random(20261116)
    nbad = 0
    nown = [0]
    for case in range(120):
        levels, yards = _random_case(rng)
        reg_ = list(yards)
        if rng.random() < 0.4:
            reg_.insert(rng.randrange(len(reg_) + 1), SimOther())
        world = World(levels, reg_, case + 1)
        eng = SimEngine(levels, reg_)
        if not compare(world, eng, yards, "case %d" % case):
            nbad += 1
        # the owner of every cell, level by level (what the overlay draws). The overlay
        # reaches it through JT_ENSURE, which also covers a map whose only flooding yards
        # are unowned (their GetIncome returns before `ensure`).
        if not yards:
            continue
        w32(H_BUSY, 0)
        if call(JT_ENSURE, 0, ebx=0) != 1:
            nown[0] += 1
            continue
        eng.ensure()
        P = r32(H_PUSH)
        for L, own in eng.P["owners"].items():
            off_, mstart, mcount = (r32(P + PH_LT + LT_SIZE * L + o) for o in (0, 4, 8))
            got = list(struct.unpack("<%dH" % len(own), mu.mem_read(P + off_, 2 * len(own))))
            if mcount != len(eng.P["runs"][L]) or got != own:
                nown[0] += 1
    check("120 random maps: entry's gold and acc[] equal the mirror's", nbad == 0)
    check("...and every cell's owner equals the mirror's, level by level", nown[0] == 0)

    # 2. the spec's sea
    yards = [SimYard(0, 20, 0, owner=1)] + [SimYard(0, 1 + i, 31) for i in range(3)] + \
            [SimYard(0, 0, 15, owner=0xFF)]
    levels = [_rect_sea()]
    world = World(levels, yards, 1000)
    eng = SimEngine(levels, yards)
    check("the spec's 40x30 sea with a corner cluster and an independent",
          compare(world, eng, yards, "spec"))
    realloc0 = stats["realloc"]

    # 3. mid-turn changes on the same world: the flood block follows, the labelling does not
    yards[1].building = True
    check("a yard starts building (no labelling, flood re-run)", compare(world, eng, yards, "b"))
    yards[1].building = False
    yards[2].owner = 1
    check("a capture moves the split", compare(world, eng, yards, "cap"))
    yards[3].razed = True
    check("a razing moves the split", compare(world, eng, yards, "raze"))
    world.set_day(1)
    eng.day = 1
    check("a new day", compare(world, eng, yards, "day"))
    check("the flood block was not reallocated for same-size rebuilds",
          stats["realloc"] == realloc0)

    # 4. the registry grows (map-load storm) and shrinks; cut + paste via on_destroy
    lv = SimLevel(3, 204)
    _sea_column(lv, 1, 2, 200)
    reg_ = []
    world = World([lv], reg_, 2000)
    eng = SimEngine([lv], reg_)
    ok = True
    for k in range(6):
        y = SimYard(0, 0, 3 + k * 30, owner=k % 2)
        reg_.append(y)
        world.set_registry(reg_)
        ok &= compare(world, eng, reg_, "storm %d" % k)
    check("storm: six registrations, every yard right after each", ok)
    gone = reg_.pop(2)
    world.set_registry(reg_)
    call(cave["on_destroy"][0], world.ptr(gone))
    eng.destroy(gone)
    pasted = SimYard(0, 2, 120, owner=1)
    reg_.append(pasted)
    world.set_registry(reg_)
    check("cut + paste: on_destroy forces the re-harvest", compare(world, eng, reg_, "cp"))
    check("on_destroy called the original destructor", stats["destroy"] == 1)

    # 5. the idle bonus through `entry` (a control with status and queue)
    lv = SimLevel(3, 104)
    _sea_column(lv, 1, 2, 100)
    y = SimYard(0, 0, 2)
    world = World([lv], [y], 3000)
    o = world.sync(y)
    ctl, q, item = alloc(0x30), alloc(0x10), alloc(0x10)
    w32(o + S_PRODCTL, ctl)
    w32(ctl + PC_QUEUE, q)
    w32(q + 4, item)
    g = water_value(lv) // HEXES_PER_GOLD
    for status, kind, want in ((0, 1, sim_paid(g, 0, None)),
                               (PCS_PRODUCING, 1, g),
                               (PCS_PRODUCING, KIND_MERCHANDISE, sim_paid(g, 0, None))):
        w8(ctl + PC_STATUS, status)
        w32(item + ITEM_KIND, kind)
        w32(H_BUSY, 0)
        got = call(cave["entry"][0], o)
        check("idle bonus: status %d, head kind %d -> %d" % (status, kind, want), got == want)

    # 6. the member cap, on a legal level (build_t1 refuses a side over 255): water in
    #    every even column, a yard on every odd-column hex until MAX_LMEM + 1
    lv = SimLevel(40, 20)
    for x in range(0, 40, 2):
        _sea_column(lv, x, 0, 20)
    many = [SimYard(0, x, y, owner=(x // 2) % 3) for x in range(1, 40, 2)
            for y in range(20)][:MAX_LMEM + 1]
    world = World([lv], many, 4000)
    eng = SimEngine([lv], many)
    w32(H_BUSY, 0)
    world.income(many[0])
    capbad = [(i, world.acc_of(s), eng.units(s)) for i, s in enumerate(many)
              if world.acc_of(s) != eng.units(s)]
    if capbad:
        print("     cap: %s" % capbad[:4])
    check("the member cap: acc[] equals the mirror for all %d yards" % len(many),
          all(world.acc_of(s) == eng.units(s) for s in many))

    # 7. THE LAND WEIGHTING through the assembled cave: the owner's two examples, the
    #    excluded terrains, and a terrain change that reaches the weight only at the next
    #    day's labelling (the land test lives in build_t1's labels, like the water test)
    def sea_case(terr, mapid):
        lv = _island(terr)
        y = SimYard(0, 0, 0)
        return lv, y, World([lv], [y], mapid), SimEngine([lv], [y])

    def held(world, y):
        w32(H_BUSY, 0)
        world.sync(y)
        call(JT_ENSURE, 0, ebx=0)
        return world.acc_of(y)

    def same(name, world, eng, y, want):
        """acc[] under the cave == the mirror == `want`."""
        check(name, (held(world, y), eng.units(y)) == (want, want))

    lv, y, world, eng = sea_case(1, 5000)
    same("1-hex island: the cave's acc[] is 87 (79 + 2 + 6), as the mirror's",
         world, eng, y, 87)
    lv, y, world, eng = sea_case(ICE, 5001)
    same("...that hex as Ice: 81, as the mirror's", world, eng, y, 81)
    lv, y, world, eng = sea_case(CHASM, 5003)
    same("...as Chasm: 81, as the mirror's", world, eng, y, 81)
    lv, y, world, eng = sea_case(LAVA, 5005)
    same("...as Lava: neither land nor water (owner, 2026-12-17): 81, as the mirror's",
         world, eng, y, 81)
    lv, y, world, eng = sea_case(BORDER, 5006)
    same("...as Border: neither land nor water (owner, 2026-12-17): 81, as the mirror's",
         world, eng, y, 81)
    lv = _column(100)
    y = SimYard(0, 0, 2)
    world = World([lv], [y], 5002)
    eng = SimEngine([lv], [y])
    same("a 1-hex river of 100 hexes: the cave's acc[] is 502, as the mirror's",
         world, eng, y, 502)
    check("...and entry pays %d for it" % (502 // HEXES_PER_GOLD),
          world.income(y) == 502 // HEXES_PER_GOLD)
    lv, y, world, eng = sea_case(1, 5004)
    check("island at dawn: cave == mirror (87)", compare(world, eng, [y], "dawn"))
    lv.set(4, 4, ICE)
    w8(world.fields[0] + 0x20 * (4 * 9 + 4) + F_TERR, ICE)
    check("the island freezes mid-day: both still read the morning's labels (87)",
          compare(world, eng, [y], "noon"))
    world.set_day(1)
    eng.day = 1
    check("...and the next day both give 81", compare(world, eng, [y], "day"))

    for f in fails[:10]:
        print("     " + f)
    print("\n--emulate: %d checks, %s" % (ran[0], "ALL PASS" if not fails
                                          else "%d FAILURE(S)" % len(fails)))
    return 1 if fails else 0


# ============================================================================
# .reloc
# ============================================================================
def reloc_check(data):
    base, secs = pe_sections(data)
    reloc = None
    for name, vaddr, vsize, praw, sraw in secs:
        if name == ".reloc":
            reloc = (vaddr, vsize, praw, sraw)
    if not reloc:
        sys.exit("ABORT: no .reloc section")
    vaddr, vsize, praw, sraw = reloc
    rd = data[praw:praw + vsize]
    has_reloc = set()
    i = 0
    while i + 8 <= len(rd):
        page, size = struct.unpack_from("<II", rd, i)
        if size < 8:
            break
        for j in range(i + 8, min(i + size, len(rd)), 2):
            e = struct.unpack_from("<H", rd, j)[0]
            if e >> 12 != 3:
                continue
            va = base + page + (e & 0xFFF)
            if CAVE_VA <= va < CAVE_VA + CAVE_LIMIT or PUSH_VA <= va < PUSH_VA + PUSH_LIMIT:
                sys.exit("ABORT: .reloc entry at 0x%08X is inside a cave zone" % va)
            if va in (VMT_GETINCOME, VMT_DESTROY):
                has_reloc.add(va)
        i += size
    for slot in (VMT_GETINCOME, VMT_DESTROY):
        if slot not in has_reloc:
            sys.exit("ABORT: VMT slot 0x%08X has lost its .reloc entry -- the DPL "
                     "rebases and the hook would point at a stale VA" % slot)


# ============================================================================
# live-file checks
# ============================================================================
def check_untouched(data):
    for va, want, label in UNTOUCHED:
        got = struct.unpack_from("<I", data, off(va))[0]
        if got != want:
            sys.exit("ABORT: %s @0x%08X is 0x%08X, expected 0x%08X -- refusing to "
                     "touch this VMT." % (label, va, got, want))


def check_live_edits(data):
    """The three undocumented live-vs-vanilla edits. Verify against LIVE, never vanilla."""
    for va, live, vanilla, label in LIVE_EDITS:
        got = bytes(data[off(va):off(va) + len(live)])
        if got == live:
            continue
        if got == vanilla:
            sys.exit("ABORT: 0x%08X (%s) holds the VANILLA bytes %s, not the live %s.\n"
                     "  This install is not the one this script was measured against."
                     % (va, label, got.hex().upper(), live.hex().upper()))
        sys.exit("ABORT: 0x%08X (%s) is %s -- neither live nor vanilla."
                 % (va, label, got.hex().upper()))


def kill_aow():
    # ⚠ SCRATCH GUARD (2026-09-03): AOW_GAME_DIR set => not the real install; never kill
    # the user's running game. See the note in build_minddecay_oos.py.
    if os.environ.get("AOW_GAME_DIR"):
        return
    ps = ("Get-Process | Where-Object { $_.ProcessName -match "
          "'^(AoW|AoWz|AoWCompat|AoWDevEd|AoWzEd|AoWEd|AoWSetup)$' } | Stop-Process -Force")
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, timeout=30)
    except Exception:
        pass


def disasm(b, va, title):
    try:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    except ImportError:
        print("   (capstone not installed -- cannot disassemble)")
        return
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    print("   --- %s @0x%08X (%d B) ---" % (title, va, len(b)))
    for ins in md.disasm(b, va):
        print("   %08X  %-14s %-7s %s"
              % (ins.address, ins.bytes.hex().upper(), ins.mnemonic, ins.op_str))


# ============================================================================
def main():
    ap = argparse.ArgumentParser(
        description="Shipyard gold income from contiguous adjacent water "
                    "(AoWEPACK.dpl only)")
    ap.add_argument("--apply", action="store_true", help="write (rewrites in place)")
    ap.add_argument("--undo", action="store_true",
                    help="surgical: restore both VMT slots, zero the cave, no backup")
    ap.add_argument("--dis", "--show", action="store_true", dest="dis",
                    help="full capstone listing of the cave")
    ap.add_argument("--sim", action="store_true",
                    help="pure-Python reference of the rule over synthetic maps")
    ap.add_argument("--emulate", action="store_true",
                    help="run the assembled cave under unicorn against the --sim mirror")
    args = ap.parse_args()

    if args.sim:
        sys.exit(run_sim())

    if not os.path.isfile(DLL):
        sys.exit("ERROR: not found: %s" % DLL)
    data = bytearray(open(DLL, "rb").read())
    cave = build()
    if args.emulate:
        sys.exit(run_emulate(data, cave))

    used = cave["_end"] - CAVE_VA
    used2 = cave["_end2"] - PUSH_VA
    print("build_shipyard_income   water={0x00,0x0A}   land = all but %s   1 gold per %d "
          "value (a hex: %d + land neighbours)   cave 0x%08X..0x%08X (%d B of %d), push "
          "page 0x%08X..0x%08X (%d B of %d)"
          % ("/".join("0x%02X" % t for t in NOT_LAND), HEXES_PER_GOLD, VALUE_BASE,
             CAVE_VA, cave["_end"] - 1, used, CAVE_LIMIT,
             PUSH_VA, cave["_end2"] - 1, used2, PUSH_LIMIT))
    for k in cave["_order"]:
        va, b = cave[k]
        print("    %-11s 0x%08X  %4d B" % (k, va, len(b)))
    print("    header      0x%08X  %4d B (BSS page slack, window 0x%X)"
          % (HDR, HDR_END - HDR, HDR_WINDOW))

    if args.dis:
        print()
        va, b = cave["table"]
        print("   --- table @0x%08X (%d B)  parity*0x40 + side*8 -> dx,dy ---"
              % (va, len(b)))
        for p, nm in ((0, "even x"), (1, "odd x")):
            row = []
            for s in range(8):
                dx, dy = struct.unpack_from("<ii", b, p * 0x40 + s * 8)
                row.append("(%d,%d)" % (dx, dy))
            print("       %-7s %s" % (nm, " ".join(row)))
        for k in cave["_order"][1:]:
            print()
            va, b = cave[k]
            disasm(b, va, k)
        print()

    reloc_check(data)
    check_untouched(data)
    check_live_edits(data)

    def cur(va, n):
        return bytes(data[off(va):off(va) + n])

    slot = struct.unpack_from("<I", data, off(VMT_GETINCOME))[0]
    entry_va = cave["entry"][0]
    slot_orig = slot == VMT_ORIG
    slot_ours = CAVE_VA <= slot < CAVE_VA + CAVE_LIMIT
    if not (slot_orig or slot_ours):
        sys.exit("ABORT: VMT+0x1F4 @0x%08X holds 0x%08X -- neither the vanilla "
                 "0x%08X nor an address inside this script's cave reservation. "
                 "Inspect before writing." % (VMT_GETINCOME, slot, VMT_ORIG))
    dslot = struct.unpack_from("<I", data, off(VMT_DESTROY))[0]
    destroy_va = cave["on_destroy"][0]
    dslot_orig = dslot == DESTROY_ORIG
    dslot_ours = CAVE_VA <= dslot < CAVE_VA + CAVE_LIMIT
    if not (dslot_orig or dslot_ours):
        sys.exit("ABORT: VMT-0x04 @0x%08X holds 0x%08X -- neither the original "
                 "0x%08X nor an address inside this script's cave reservation. "
                 "Inspect before writing." % (VMT_DESTROY, dslot, DESTROY_ORIG))
    if slot_orig and dslot_ours:
        sys.exit("ABORT: VMT+0x1F4 is vanilla but VMT-0x04 points into the cave -- "
                 "a half-applied state this script never writes. Inspect.")

    zone = cur(CAVE_VA, CAVE_LIMIT)
    payload = bytearray(CAVE_LIMIT)
    for k in cave["_zone1"]:
        va, b = cave[k]
        payload[va - CAVE_VA:va - CAVE_VA + len(b)] = b
    payload = bytes(payload)
    zone_zero = zone == b"\x00" * CAVE_LIMIT
    zone_ours = zone == payload
    zone2 = cur(PUSH_VA, PUSH_LIMIT)
    payload2 = bytearray(PUSH_LIMIT)
    for k in cave["_zone2"]:
        va, b = cave[k]
        payload2[va - PUSH_VA:va - PUSH_VA + len(b)] = b
    payload2 = bytes(payload2)
    zone2_zero = zone2 == b"\x00" * PUSH_LIMIT
    zone2_ours = zone2 == payload2
    # An earlier revision of this script's push page: its jump table (two E9 jumps at
    # +00 and +08, int3 padding) and the F table where this build puts it. Only then may a
    # re-tune rewrite the page in place; anything else there is somebody else's.
    # (the push rule's page: jumps at +00 and +08 and its F table from +20, which began
    #  65536 63304; the flood rule's page: a jump at +00 and int3 padding to +20)
    zone2_older = (zone2[0] == 0xE9 and zone2[5:8] == b"\xCC" * 3
                   and (zone2[8] == 0xE9 or zone2[8:0x20] == b"\xCC" * 0x18))
    if not (zone2_zero or zone2_ours or zone2_older):
        sys.exit("ABORT: push page 0x%08X..0x%08X is neither zero nor written by this "
                 "script. Refusing to write." % (PUSH_VA, PUSH_VA + PUSH_LIMIT - 1))

    fresh = slot_orig and zone_zero and zone2_zero
    if slot_orig and not (zone_zero and zone2_zero):
        sys.exit("ABORT: the VMT slot is vanilla but a cave zone is NOT zero -- "
                 "someone else owns it. Refusing to write.")

    # ---- report / dry run ----
    if not args.apply and not args.undo:
        print()
        print("  vmt+0x1F4   0x%08X  0x%08X  %s"
              % (VMT_GETINCOME, slot,
                 "vanilla (not applied)" if slot_orig else
                 ("-> cave entry 0x%08X" % entry_va if slot == entry_va
                  else "-> 0x%08X inside our cave (stale layout)" % slot)))
        print("  vmt-0x04    0x%08X  0x%08X  %s"
              % (VMT_DESTROY, dslot,
                 "TProductionPlace.Destroy (no wrapper)" if dslot_orig else
                 ("-> cave on_destroy 0x%08X" % destroy_va if dslot == destroy_va
                  else "-> 0x%08X inside our cave (stale layout)" % dslot)))
        for va, want, label in UNTOUCHED:
            print("  untouched   0x%08X  0x%08X  OK  %s" % (va, want, label))
        print("  cave zone   0x%08X  %s" % (CAVE_VA,
              "all zero" if zone_zero else ("matches this build" if zone_ours
                                            else "differs from this build")))
        print("  push page   0x%08X  %s" % (PUSH_VA,
              "all zero" if zone2_zero else ("matches this build" if zone2_ours
                                            else "an earlier build of this script")))
        ok = (slot == entry_va) and (dslot == destroy_va) and zone_ours and zone2_ours
        print("\nSTATUS: %s" % ("APPLIED and up to date" if ok else
                                ("NOT applied -- run --apply" if fresh else
                                 "applied but STALE (cave differs) -- run --apply")))
        if not ok:
            print("DRY RUN -- re-run with --apply to commit.")
        return

    # ---- undo ----
    if args.undo:
        if slot_orig and zone_zero:
            print("Not applied -- nothing to undo.")
            return
        # build_shipyard_overlay.py calls page 2's jump table every frame a shipyard is
        # selected: zeroing the page under it would crash the map draw.
        ovl = struct.unpack_from("<I", data, off(OVERLAY_HOOK_CELL))[0]
        if OVERLAY_VA <= ovl < OVERLAY_VA + OVERLAY_LIMIT:
            sys.exit("ABORT undo: build_shipyard_overlay.py is applied (TAoWHSMap VMT +0x9C "
                     "-> 0x%08X). Undo it first." % ovl)
        if not (slot_orig or slot_ours):
            sys.exit("ABORT undo: foreign VMT slot")
        # *** Zero ONLY the bytes this build emitted, and only from a zone this build
        # RECOGNISES. What this guard protects against is OUR OWN LAYOUT DRIFT: the
        # installed cave was emitted by a different revision of this script, so
        # `used` -- the length computed from the CURRENT build -- does not describe
        # it. Zeroing `used` bytes of a foreign layout either leaves a tail of live
        # code behind or wipes bytes this script cannot prove it wrote. Neither is
        # acceptable, so drift aborts and the remedy is `--apply` (rewrites the cave
        # in place, re-synchronising the layout) and then `--undo`.
        #
        # This is NOT co-tenant protection, and must not be described as such: --apply
        # writes the full 0x1000 reservation (payload + zero fill), so anything
        # sharing the unused tail is destroyed by the very command this abort tells
        # you to run. The reservation is owned outright -- see CAVE_LIMIT.
        if not (zone2_zero or zone2_ours):
            sys.exit("ABORT undo: the push page was not emitted by this revision; run "
                     "--apply to re-synchronise it, then --undo.")
        if not (zone_zero or zone_ours):
            sys.exit("ABORT undo: cave zone 0x%08X was not emitted by this revision "
                     "of the script (it is neither zero nor a byte-match for the "
                     "current build's payload), so this build's %d-byte length does "
                     "not describe it. Refusing to zero a layout it cannot account "
                     "for. Run --apply to re-synchronise the cave, then --undo."
                     % (CAVE_VA, used))
        struct.pack_into("<I", data, off(VMT_GETINCOME), VMT_ORIG)
        struct.pack_into("<I", data, off(VMT_DESTROY), DESTROY_ORIG)
        data[off(CAVE_VA):off(CAVE_VA) + used] = b"\x00" * used
        data[off(PUSH_VA):off(PUSH_VA) + used2] = b"\x00" * used2
        rest2 = bytes(data[off(PUSH_VA) + used2:off(PUSH_VA) + PUSH_LIMIT])
        if rest2 != b"\x00" * len(rest2):
            sys.exit("BUG: undo left non-zero bytes in the push page -- not writing.")
        # everything past our emitted length must already have been zero and stay so
        rest = bytes(data[off(CAVE_VA) + used:off(CAVE_VA) + CAVE_LIMIT])
        if rest != b"\x00" * len(rest):
            sys.exit("BUG: undo left non-zero bytes past 0x%08X -- not writing."
                     % cave["_end"])
        # build_los_terrain owns 0x55820000..0x558207FF -- prove we did not touch it
        keep = bytes(data[off(0x55820000):off(0x55820000) + 0x800])
        orig_keep = open(DLL, "rb").read()[off(0x55820000):off(0x55820000) + 0x800]
        if keep != orig_keep:
            sys.exit("BUG: undo would modify build_los_terrain's cave -- not writing.")
        check_untouched(data)
        check_live_edits(data)
        kill_aow()
        try:
            write_atomic(DLL, data)
        except PermissionError:
            sys.exit("ERROR: %s is locked (AoW/AoWCompat/AoWDevEd/AoWEd still "
                     "running?)" % os.path.basename(DLL))
        print("UNDO: VMT+0x1F4 @0x%08X -> 0x%08X, VMT-0x04 @0x%08X -> 0x%08X; zeroed "
              "0x%08X..0x%08X (%d B) and 0x%08X..0x%08X (%d B), exactly this build's "
              "emitted lengths. No backup touched."
              % (VMT_GETINCOME, VMT_ORIG, VMT_DESTROY, DESTROY_ORIG, CAVE_VA,
                 CAVE_VA + used - 1, used, PUSH_VA, PUSH_VA + used2 - 1, used2))
        return

    # ---- apply (rewrites in place; never needs a revert) ----
    if slot == entry_va and dslot == destroy_va and zone_ours and zone2_ours:
        print("\nAlready applied and up to date -- nothing to do.")
        return

    if fresh:
        os.makedirs(BACKUP_DIR, exist_ok=True)
    if fresh and not os.path.exists(BAK):
        # Backup ONLY from a positively-verified ORIGINAL state: the slot holds the
        # vanilla 0x557BE500 AND the cave zone is all zero. Never minted on the undo
        # path or on a re-tune -- both of those would snapshot our own output.
        shutil.copy2(DLL, BAK)
        print("backup -> %s" % os.path.basename(BAK))
    elif not fresh:
        print("re-tune: rewriting the cave in place (no backup taken, none needed)")

    data[off(CAVE_VA):off(CAVE_VA) + CAVE_LIMIT] = payload
    data[off(PUSH_VA):off(PUSH_VA) + PUSH_LIMIT] = payload2
    struct.pack_into("<I", data, off(VMT_GETINCOME), entry_va)
    struct.pack_into("<I", data, off(VMT_DESTROY), destroy_va)

    # the zone tail beyond the cave must still be zero
    tail = bytes(data[off(cave["_end"]):off(CAVE_VA) + CAVE_LIMIT])
    tail2 = bytes(data[off(cave["_end2"]):off(PUSH_VA) + PUSH_LIMIT])
    if tail != b"\x00" * len(tail) or tail2 != b"\x00" * len(tail2):
        sys.exit("BUG: a cave-zone tail is not zero -- not writing.")
    check_untouched(data)
    check_live_edits(data)

    kill_aow()
    try:
        write_atomic(DLL, data)
    except PermissionError:
        sys.exit("ERROR: %s is locked. Kill AoW/AoWCompat/AoWDevEd/AoWEd and retry."
                 % os.path.basename(DLL))
    print("APPLIED (%s): VMT+0x1F4 @0x%08X -> 0x%08X, VMT-0x04 @0x%08X -> 0x%08X, "
          "cave %d B, push page %d B." % ("fresh" if fresh else "re-tune", VMT_GETINCOME,
                                          entry_va, VMT_DESTROY, destroy_va, used, used2))
    print("Note: --apply wrote the full 0x%X reservation (%d B of payload + zero "
          "fill); this script owns 0x%08X..0x%08X outright."
          % (CAVE_LIMIT, used, CAVE_VA, CAVE_VA + CAVE_LIMIT - 1))
    print("Revert with --undo (surgical -- restores both slots and zeroes exactly these "
          "%d B, which is all this build wrote that is not already zero)." % used)
    print("Status: applied, untested -- needs the user's in-game test.")


if __name__ == "__main__":
    main()
