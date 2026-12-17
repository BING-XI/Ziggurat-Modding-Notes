#!/usr/bin/env python
r"""
build_roads_underground.py -- a unit with Construct can build roads on every map level, and on cave
Dirt.  AoWEPACK.dpl.  From Inioch's AoWx 1.37.431 ("Construct now allows roads to be built
underground"); owner ruling 2026-11-21: every level, as AoWx, the Firmament included.

THE TWO GATES (vanilla, unchanged in Ziggurat until now)
  1. Level.  TBuildRoadsControl.CanConstruct (VMT 0x55770AE0 +0x50 = 0x55770EAC) asks the
     builder's GetLocation and refuses any level but 0 with "Cannot build Roads underground":
         55770EE5  80 7D FD 00   cmp byte [ebp-3], 0
         55770EE9  75 0F         jne 0x55770EFA            ; the refusal
     Every slot but the Surface failed: Caverns, Depths, the Firmament, the Abyss, Dungeons.
  2. Terrain.  The per-hex test at 0x55770FF0 (no export; called by the road builder 0x55771068
     from TMoveArmyTE.ExecuteMove, and by the cost sum 0x55771138 from CalculateMovePath,
     TSelectedArmy.ExecuteMove and TMoveArmyTE.Validate) accepts a hex when it is unowned or the
     builder's, has no TStructure, its overlay is not Mountain 0, Hill 2, Road 4 or Bridge 5, and
     its terrain is 1..5 (Grass, Desert, Snow, Steppe, Wasteland):
         55771018  8A 46 14 48 2C 05 72 04   mov al,[esi+0x14] / dec eax / sub al,5 / jb ok
     Cave floor is Dirt (0xC), so with gate 1 open alone a builder underground would pay nothing
     and lay nothing.

AoWx 1.37.434 (AoWEPACK.dll, read 2026-11-21; his VAs equal ours here): 0x55770EE9 is 90 90, and
0x55771018 jumps to a cave at his 0x558E0E04 that adds `cmp al,0xC / je ok` before the 1..5 test.

THE PATCH -- two in-place edits, no cave
  A. 0x55770EE9  75 0F -> 90 90.  The compare still runs; its result goes nowhere (AoWx's bytes).
  B. 0x55771016..0x55771025 (16 B), the terrain test as a bitmask:
         55771016  74 0E                je 0x55771026        ; was je 0x55771020 (the 0 arm)
         55771018  8A 4E 14             mov cl, [esi+0x14]   ; terrain
         5577101B  B8 3E 10 00 00       mov eax, 0x103E      ; bits 1-5 and 0xC
         55771020  0F A3 C8             bt eax, ecx
         55771023  0F 92 C0             setc al
         55771026  8B D8                mov ebx, eax         ; vanilla resumes here
     The early-out jump lands on `mov ebx,eax` directly: it is taken only when bl = al = 0, which is
     the value the removed `xor eax,eax` arm produced.  Only bl is read afterwards.  ECX is free
     (Delphi register convention; neither caller keeps a value in ECX across the call).  bt takes
     the bit index mod 32, so a terrain byte 0x10..0x1F reads a zero bit of 0x103E; terrain ids
     stop at 0xF.

WHAT FOLLOWS
  * Roads can be built on Grass, Desert, Snow, Steppe, Wasteland and Dirt on every level a unit can
    stand on: the Surface, Caverns, Depths, the Firmament (its land hexes; Sky has no road), the
    Abyss, Dungeons I-XXIV.  Dirt on the Surface counts too, as in AoWx.
  * Each road hex is laid by TMoveArmyTE.ExecuteMove (a synchronised move TE): THSMap.ClearTerrain
    clears the hex's overlay (forest, vegetation), then the road resource list at
    [AoWHSSet+0x1C] VMT +0x50 places the road resource whose terrain list matches the hex; nil
    raises "Build Road Failure".  Dirt's road is the clone added by build_hss_addresource.py
    (Release.hss, 2026-09-21).  Cost per hex is unchanged: 5 gold (live immediates 0x55771195 and
    0x557710F3, vanilla 10).
  * The AI never builds roads: its moves go through AoWE.MoveArmy (0x5574A478), which passes move
    flags 1; the road bit is 2, set only by TSelectedArmy.ExecuteMove (flags 3) after the human's
    Construct > Build Roads order.  Nothing AI-side reads either gate.
  * The editor never reaches either function (no Construct orders); its road brush picks
    resources by terrain in HSEPack (TMORTerrainControl.Place).

COUPLINGS
  * build_hss_addresource.py adds the Dirt road record.  Undo this script before that one: without
    the record a Dirt hex on a road path raises "Build Road Failure" inside the move TE.
  * The 5-gold immediates (0x55771195, 0x557710F3) sit outside both sites.

Played through 2026-11-21 in a hidden copy of Test 2.hsm: Build Roads on Caverns Dirt laid four road
hexes for 20 gold with the road art; a Surface Desert/Grass road cost 15; the AI played its turn.
Not seen in play: the Firmament and the Dungeons (the same nop admits them).

Rolls: none.  PIC: no absolute operand, no .reloc under either site.  No cave, no BSS.
--undo restores both sites to the vanilla bytes.
"""
import os, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run

LEVEL_JNE = 0x55770EE9                      # TBuildRoadsControl.CanConstruct: jne refusal
LEVEL_VAN = bytes.fromhex("750f")
LEVEL_NEW = b"\x90\x90"
CANCON_FN = (0x55770EAC, 0x55770F86)

TERR_SITE = 0x55771016                      # road-hex test: early-out je + terrain test
TERR_VAN = bytes.fromhex("74088a4614482c05720433c0eb02b001")
TERR_RESUME = 0x55771026                    # mov ebx, eax
HEXTEST_FN = (0x55770FF0, 0x55771067)

ROAD_TERRAINS = (1, 2, 3, 4, 5, 0x0C)       # Grass, Desert, Snow, Steppe, Wasteland, Dirt
MASK = sum(1 << t for t in ROAD_TERRAINS)


def build_terr():
    b = asm(f"""
        je   {TERR_RESUME:#x}
        mov  cl, byte ptr [esi + 0x14]
        mov  eax, {MASK:#x}
        bt   eax, ecx
        setc al
    """, TERR_SITE)
    assert len(b) == len(TERR_VAN), "terrain rewrite is %d B, site is %d" % (len(b), len(TERR_VAN))
    return b


hooks = [(LEVEL_JNE, LEVEL_VAN, LEVEL_NEW),
         (TERR_SITE, TERR_VAN, build_terr())]
interior = [(LEVEL_JNE, LEVEL_JNE + len(LEVEL_VAN)) + CANCON_FN,
            (TERR_SITE, TERR_SITE + len(TERR_VAN)) + HEXTEST_FN]


if __name__ == "__main__":
    assert MASK == 0x103E
    if os.environ.get("AOW_GAME_DIR"):          # a scratch copy: leave every running game alone
        P.kill_aow = lambda: print("  (scratch target: no running game is stopped)")
    if "--dis" in sys.argv:
        from aowepack_patch import show
        show([("CanConstruct level gate", LEVEL_JNE, LEVEL_NEW),
              ("road-hex terrain test", TERR_SITE, hooks[1][2])])
    run("build_roads_underground", hooks, [], (TERR_SITE, TERR_SITE), interior)
