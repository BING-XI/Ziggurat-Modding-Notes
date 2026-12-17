#!/usr/bin/env python3
r"""
AoW1 mod -- the shipyard water overlay (2026-11-16). AoWEPACK.dpl only.

While any shipyard is selected on the world map (the game or the editor, any owner), every water
hex is tinted in the colour of the player whose shipyard holds it under the flood rule
(build_shipyard_income.py), the selected shipyard's own water stronger; lines separate one
shipyard's water from the next. Owner rulings 2026-11-16: "This would NEED to be accompanied by
some kind of indicator overlay showing who (and which shipyard) is drawing income from which
water hex that would show when a shipyard (any shipyard) is selected", and later "Just show
who/which shipyard draws from each hex". Under the flood rule every hex has exactly one shipyard.
Then "Make that overlay more subtle, good grief! Maybe even go back to normal blue for humans":
the first build tinted 40/64 with solid lines and Humans cyan.

  fill   every held hex on the selected yard's level: its holder's colour, ALPHA_OTHER (5)/64;
         the selected yard's hexes ALPHA_SEL (12)/64
  lines  between two hexes held by different shipyards, ALPHA_EDGE (24)/64 over the fill: of
         different players, one pixel on each side in that side's colour (two pixels, two
         colours); of the same player, one pixel, drawn by the hex whose holder has the lower
         slot. Only where both hexes are explored by the viewer.
  colour a player's race ([player+0xA5]) indexes AoWE.RaceColors 0x558E8294 (13 TColor dwords,
         $00BBGGRR; Human blue); independents and unknown races take entry 12, grey.

================================================================================
THE HOOK -- one VMT cell, .reloc-covered
================================================================================
  0x5570E910   TAoWHSMap VMT +0x9C DrawDynamicHS   0x55702644 (thunk) -> ovl_hook
               (TAoWCombatMap has its own VMT, so no battle map reaches it)

  HSEngine.THSMap.DrawDynamicScene calls +0x9C (the dynamic objects) then +0xA4. ovl_hook draws
  first and then jumps to the original with eax/edx/ebx as they came, so the tint lies on the
  terrain and under every dynamic object (the water's shore pass, the shipyard, armies) and under
  the fog DrawFog lays afterwards. The frame starts from a fresh copy of the cached static scene
  (THSMapViewer.ShowScene 5560F000), so nothing accumulates and nothing needs invalidating when
  the selection changes. Drawn only when eax is the live map [AoWHSMap 0x558FA040] and the dynamic
  scene is valid ([map+0x31] == 0).

================================================================================
THE SELECTION -- polled, nothing latched
================================================================================
  sel = [[AoWHSMap] + 0x18]   HSEngine.THexagonSpriteSelection
  [sel+0x08]                  TList of every selected object: items [+4], count [+8]
  The first item whose VMT is TShipyard's (0x557C715C + load delta) is the selected shipyard.
  Hooking TShipyard's Select/Unselect slots was not used: the editor's PasteHS empties the lists
  without calling Unselect, and a latched pointer could outlive a map load. TStructure.CanSelect
  refuses a fully fogged structure, so a rival's yard can only be selected while seen.

================================================================================
THE DATA -- build_shipyard_income.py's flood block, through its jump table
================================================================================
  Each frame with a shipyard selected: JT_ENSURE (0x558A8000; brings the flood block up to date,
  cheap when nothing moved -- and the only call that floods a map whose shipyards are all
  unowned, since their GetIncome returns before it), then ovl_cache: the selected yard's level,
  its member slot, the level's owner-array offset in the flood block, and per member slot a
  colour index and a group. Rebuilt only when the selected yard or PH_GEN changes. Each frame
  then reads the flood block's owner array (u16 per cell, slot + 1) for the cells in view, so the
  overlay draws exactly what the income pays for. The overlay block is a heap block whose pointer
  is the flood block's reserved PH_OVL0 (O_SIZE bytes, allocated once); PH_OVL1 is the overlay's
  latch (set while it draws: an exception that escapes leaves it set and the overlay off for the
  rest of the session). O_FRAMES, O_FMT and O_HEXES are diagnostics: frames drawn, the surface's
  format, hexes filled in the last frame.

  Not shown: a yard that does not flood (razed, building), a level other than the one in view,
  hexes the viewer has not explored ([field+0x18] bit seated-1, when exploration is on and a
  player is seated and the editor is not in edit mode). The fog drawn afterwards shrouds the
  tint on explored hexes not currently seen.

================================================================================
THE DRAW
================================================================================
  Tile position of hex (hx, hy): x = hx*32 - [map+0x80], y = hy*32 + (hx&1)*16 - [map+0x84]
  (HXtoHP minus the view origin, as TAoWWaterHexagon.Show). The game's 48x32 silhouette (row r
  spans [15-r, 33+r) for r < 16, [r-16, 64-r) after) shares its last pixel on every slanted edge
  with the next hex, which blended twice shows as a grid; the overlay drops that pixel, so row r
  is [15-r, 32+r) and [r-16, 63-r) and the hexes partition the plane. Rows and spans are clipped to the
  surface record's clip rectangle (+0x10 left, +0x14 top inclusive; +0x18 right, +0x1C bottom
  exclusive, as build_sky_parallax.py). Visible cells: [map+0x94] first column, [map+0x9C]
  count, [map+0x98] first row, [map+0xA0] count (THSMap.SetViewPort). Pixel formats RGB565
  (0x56509310) and RGB555 (0x55509310) only; anything else draws nothing. Each channel moves
  ALPHA/64 of the way to the tint (sar: towards the original when brightening, away from it when
  darkening). Fill and lines share one blend (od_blend). Edge pixels: N row 0 and S row 31 over
  [15, 32); NE the right end of rows 0-15, SE of rows 16-31; NW/SW the left ends.

RNG: none. Drawing only: no game state is written outside the overlay block and the flood block's
two reserved dwords, so every multiplayer peer stays in step.

Cave 0x558AA000..0x558ABFFF, exclusive (12-re-toolchain.md §6.1). PIC: every global through the
load delta in ebx. Couplings:
  * needs build_shipyard_income.py applied (its page 2 jump table and flood block layout); this
    script refuses to apply without it, and build_shipyard_income.py --undo refuses while the
    hook is installed. Undo this script first.
  * TAoWHSMap's +0xE0/+0xE4 belong to build_stygia_tint.py and DrawDynamicScene's body to three
    other scripts; +0x9C was unclaimed. While Blessing of Stygia is active the water itself is
    drawn from Stygia's twins; the overlay is unaffected (it draws no library image).

    python build_scripts/build_shipyard_overlay.py            dry run + state
    python build_scripts/build_shipyard_overlay.py --apply
    python build_scripts/build_shipyard_overlay.py --undo
    python build_scripts/build_shipyard_overlay.py --dis
    python build_scripts/build_shipyard_overlay.py --emulate  the cave under unicorn on fake maps
"""

import os
import sys
import struct
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_shipyard_income as INC                         # noqa: E402
from aowepack_patch import write_atomic

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DLL = os.path.join(GAME, "AoWEPACK.dpl")

OVL_VA, OVL_LIMIT = 0x558AA000, 0x2000
VMT_DDHS = 0x5570E910             # TAoWHSMap VMT +0x9C DrawDynamicHS
DDHS_ORIG = 0x55702644            # its value: the thunk to HSEngine.THSMap.DrawDynamicHS
YARD_VMT = 0x557C715C             # TShipyard
GETPLAYERS = 0x557544D0           # TPlayerList.GetPlayers(eax=list, edx=id) -> player or nil
RACECOLORS = 0x558E8294           # AoWE.RaceColors, 13 TColor dwords ($00BBGGRR)
RACECOLOR_VALUES = [0xE03430, 0x66A4FF, 0xAFCB2C, 0xFEDA87, 0x60EF41, 0x15FDFD, 0xA5C1E4,
                    0xF7FFFD, 0xB370BC, 0x5050E9, 0x4266BB, 0x797898, 0xA8A8A8]
NCOLOURS = 13
GREY = 12
FMT565, FMT555 = 0x56509310, 0x55509310
# strength out of 64: the selected shipyard's water, every other shipyard's, the lines
ALPHA_SEL, ALPHA_OTHER, ALPHA_EDGE = 12, 5, 24

MAP_SEL, MAP_SCENE_BAD, MAP_PLAYERS = 0x18, 0x31, 0x140
MAP_EDIT, MAP_SEATED, MAP_EXPLORE = 0x3C, 0xA5, 0xC9
MAP_VX, MAP_VY, MAP_LEVEL = 0x80, 0x84, 0x88
MAP_X0, MAP_Y0, MAP_NX, MAP_NY = 0x94, 0x98, 0x9C, 0xA0
SF_LEFT, SF_TOP, SF_RIGHT, SF_BOTTOM = 0x10, 0x14, 0x18, 0x1C
SF_PITCH, SF_PIX, SF_FMT = 0x0C, 0x20, 0x28
P_RACE = 0xA5
F_EXPL = 0x18

# overlay block (heap; pointer at flood block + PH_OVL0)
O_CAP, O_YARD, O_GEN, O_LEVEL, O_M, O_OK, O_SEL, O_OWNOFF = (0x00, 0x04, 0x08, 0x0C, 0x10,
                                                           0x14, 0x18, 0x1C)
O_FRAMES, O_FMT, O_HEXES = 0x20, 0x24, 0x28   # diagnostics: frames drawn, the surface's
                                               # format, hexes filled in the last frame
O_COLS = 0x40                     # [MAX_LMEM] colour index per member slot of the level
O_GRPS = O_COLS + INC.MAX_LMEM    # [MAX_LMEM] u16 group per member slot
O_SIZE = O_GRPS + 2 * INC.MAX_LMEM

DELTAS = {0: [(0, -1), (1, -1), (1, 0), (0, 1), (-1, 0), (-1, -1)],    # N NE SE S SW NW, even hx
          1: [(0, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]}     # odd hx


def build():
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    I = INC
    # direction table: parity*0x30 + dir*8 -> dx, dy (dwords)
    dtab = b"".join(struct.pack("<ii", dx, dy) for p in (0, 1) for dx, dy in DELTAS[p])
    DTAB_VA = OVL_VA + 0x10
    CODE0 = (DTAB_VA + len(dtab) + 0xF) & ~0xF

    def src_hook(A):
        pop_at = A["ovl_hook"] + 1 + 5
        return f"""
        push ebx
        call 0x{pop_at:X}
        pop  ebx
        sub  ebx, 0x{pop_at:X}
        push eax
        push edx
        call 0x{A['ovl_main']:X}
        pop  edx
        pop  eax
        pop  ebx
        jmp  0x{DDHS_ORIG:X}
        """

    def src_colour(A):
        # IN eax = group key, ebx = delta. OUT eax = colour index 0..12. Clobbers ecx, edx.
        return f"""
        cmp  eax, 0x{I.GROUP_INDEP:X}
        jae  co_grey
        mov  edx, eax
        mov  eax, [ebx + 0x{I.MAPGLOBAL:X}]
        test eax, eax
        je   co_grey
        mov  eax, [eax + 0x{MAP_PLAYERS:X}]
        test eax, eax
        je   co_grey
        call 0x{GETPLAYERS:X}
        test eax, eax
        je   co_grey
        movzx eax, byte ptr [eax + 0x{P_RACE:X}]
        cmp  eax, {GREY}
        jae  co_grey
        ret
    co_grey:
        mov  eax, {GREY}
        ret
        """

    def src_main(A):
        # ovl_main(eax = map, edx = surface record), ebx = delta. Preserves esi edi ebp.
        # frame: +00 map  +04 surface  +08 yard
        return f"""
        push ebp
        push esi
        push edi
        sub  esp, 0x10
        mov  ebp, esp
        mov  [ebp], eax
        mov  [ebp+4], edx
        cmp  eax, [ebx + 0x{I.MAPGLOBAL:X}]
        jne  om_out
        test eax, eax
        je   om_out
        cmp  byte ptr [eax + 0x{MAP_SCENE_BAD:X}], 0
        jne  om_out
        mov  ecx, [eax + 0x{MAP_SEL:X}]
        test ecx, ecx
        je   om_out
        mov  ecx, [ecx + 8]
        test ecx, ecx
        je   om_out
        mov  edx, [ecx + 8]
        mov  ecx, [ecx + 4]
        test ecx, ecx
        je   om_out
        lea  edi, [ebx + 0x{YARD_VMT:X}]
        xor  esi, esi
    om_find:
        cmp  esi, edx
        jge  om_out
        mov  eax, [ecx + esi*4]
        test eax, eax
        je   om_fnext
        cmp  [eax], edi
        je   om_found
    om_fnext:
        inc  esi
        jmp  om_find
    om_found:
        mov  [ebp+8], eax
        call 0x{I.JT_ENSURE:X}
        test eax, eax
        je   om_out
        mov  esi, [ebx + 0x{I.H_PUSH:X}]
        test esi, esi
        je   om_out
        cmp  dword ptr [esi + 0x{I.PH_VALID:X}], 1
        jne  om_out
        cmp  dword ptr [esi + 0x{I.PH_OVL1:X}], 0
        jne  om_out
        mov  dword ptr [esi + 0x{I.PH_OVL1:X}], 1
        mov  eax, [ebp+8]
        call 0x{A['ovl_cache']:X}
        test eax, eax
        je   om_unlatch
        mov  eax, [ebp]
        mov  edx, [ebp+4]
        call 0x{A['ovl_draw']:X}
    om_unlatch:
        mov  esi, [ebx + 0x{I.H_PUSH:X}]
        mov  dword ptr [esi + 0x{I.PH_OVL1:X}], 0
    om_out:
        add  esp, 0x10
        pop  edi
        pop  esi
        pop  ebp
        ret
        """

    def src_cache(A):
        # ovl_cache(eax = yard), ebx = delta, flood block fresh. OUT eax = 1 when the
        # overlay block describes this yard's level for the current PH_GEN (O_OK): its
        # member slot (O_SEL = slot + 1), the level's owner-array offset (O_OWNOFF), and
        # per member slot its colour (O_COLS) and group (O_GRPS). Else 0.
        # frame: +00 yard +04 P +08 index +0C level +10 member count +14 records +18 j
        FR = 0x20
        return f"""
        push ebp
        push esi
        push edi
        sub  esp, 0x{FR:X}
        mov  ebp, esp
        mov  [ebp], eax
        mov  esi, [ebx + 0x{I.H_PUSH:X}]
        mov  [ebp+4], esi
        mov  edi, [esi + 0x{I.PH_OVL0:X}]
        test edi, edi
        je   oc_grow
        cmp  [edi + 0x{O_YARD:X}], eax
        jne  oc_build
        mov  ecx, [esi + 0x{I.PH_GEN:X}]
        cmp  [edi + 0x{O_GEN:X}], ecx
        jne  oc_build
        mov  eax, [edi + 0x{O_OK:X}]
        jmp  oc_ret
    oc_grow:
        lea  eax, [esi + 0x{I.PH_OVL0:X}]
        mov  edx, 0x{O_SIZE:X}
        call 0x{I.REALLOC:X}
        mov  esi, [ebx + 0x{I.H_PUSH:X}]
        mov  [ebp+4], esi
        mov  edi, [esi + 0x{I.PH_OVL0:X}]
        test edi, edi
        je   oc_fail
        mov  dword ptr [edi + 0x{O_CAP:X}], 0x{O_SIZE:X}
        mov  dword ptr [edi + 0x{O_FRAMES:X}], 0
    oc_build:
        mov  eax, [ebp]
        mov  [edi + 0x{O_YARD:X}], eax
        mov  ecx, [esi + 0x{I.PH_GEN:X}]
        mov  [edi + 0x{O_GEN:X}], ecx
        mov  dword ptr [edi + 0x{O_OK:X}], 0
        mov  edx, [ebx + 0x{I.H_HEAP:X}]
        add  edx, [ebx + 0x{I.H_YOFF:X}]
        mov  ecx, [ebx + 0x{I.H_YN:X}]
        xor  edi, edi
    oc_fy:
        cmp  edi, ecx
        jge  oc_fail
        cmp  [edx + edi*4], eax
        je   oc_fyok
        inc  edi
        jmp  oc_fy
    oc_fyok:
        mov  [ebp+8], edi
        mov  ecx, [eax + 0x{I.S_FIELD:X}]
        test ecx, ecx
        je   oc_fail
        movsx eax, byte ptr [ecx + 0x{I.F_L:X}]
        test eax, eax
        jl   oc_fail
        cmp  eax, [ebx + 0x{I.H_NLEVELS:X}]
        jge  oc_fail
        cmp  eax, {I.MAX_LEVELS}
        jge  oc_fail
        mov  [ebp+0xC], eax
        lea  ecx, [eax + eax*2]
        lea  ecx, [esi + ecx*4 + 0x{I.PH_LT:X}]
        mov  edx, [ecx + 8]
        mov  [ebp+0x10], edx
        mov  edx, [ecx + 4]
        lea  edx, [esi + edx*8 + 0x{I.PH_MEM:X}]
        mov  [ebp+0x14], edx
        mov  edi, [esi + 0x{I.PH_OVL0:X}]
        mov  ecx, [ecx]
        mov  [edi + 0x{O_OWNOFF:X}], ecx
        mov  eax, [ebp+0xC]
        mov  [edi + 0x{O_LEVEL:X}], eax
        mov  eax, [ebp+0x10]
        mov  [edi + 0x{O_M:X}], eax
        mov  dword ptr [edi + 0x{O_SEL:X}], 0
        mov  dword ptr [ebp+0x18], 0
    oc_mem:
        mov  ecx, [ebp+0x18]
        cmp  ecx, [ebp+0x10]
        jge  oc_memd
        mov  edx, [ebp+0x14]
        movzx eax, word ptr [edx + ecx*8]
        cmp  eax, [ebp+8]
        jne  oc_notsel
        lea  eax, [ecx + 1]
        mov  [edi + 0x{O_SEL:X}], eax
    oc_notsel:
        movzx eax, word ptr [edx + ecx*8 + 2]
        mov  word ptr [edi + ecx*2 + 0x{O_GRPS:X}], ax
        call 0x{A['ovl_colour']:X}
        mov  esi, [ebx + 0x{I.H_PUSH:X}]
        mov  edi, [esi + 0x{I.PH_OVL0:X}]
        mov  ecx, [ebp+0x18]
        mov  byte ptr [edi + ecx + 0x{O_COLS:X}], al
        inc  dword ptr [ebp+0x18]
        jmp  oc_mem
    oc_memd:
        cmp  dword ptr [edi + 0x{O_SEL:X}], 0
        je   oc_fail
        mov  dword ptr [edi + 0x{O_OK:X}], 1
        mov  eax, 1
        jmp  oc_ret
    oc_fail:
        xor  eax, eax
    oc_ret:
        add  esp, 0x{FR:X}
        pop  edi
        pop  esi
        pop  ebp
        ret
        """

    def src_draw(A):
        # ovl_draw(eax = map, edx = surface), ebx = delta, overlay block O_OK for the yard.
        # frame (ebp):
        #  +00 map +04 surf +08 O +0C W +10 H +14 fields +18 stride +1C viewer bit (0 = all)
        #  +20 hx +24 hy +28 x1 +2C y1 +30 sx +34 sy +38 cell byte +3C dir
        #  +40 rshift +44 gmask +48 gshift-down (3 or 2) +4C alpha
        #  +50 tint r +54 tint g +58 tint b +60 row +64 left +68 right
        #  +6C cell +70 parity +78 owner array +7C this cell's slot
        FR = 0x80
        return f"""
        push ebp
        push esi
        push edi
        sub  esp, 0x{FR:X}
        mov  ebp, esp
        mov  [ebp], eax
        mov  [ebp+4], edx
        mov  esi, [ebx + 0x{I.H_PUSH:X}]
        mov  esi, [esi + 0x{I.PH_OVL0:X}]
        mov  [ebp+8], esi
        inc  dword ptr [esi + 0x{O_FRAMES:X}]
        mov  dword ptr [esi + 0x{O_HEXES:X}], 0
        mov  ecx, [edx + 0x{SF_FMT:X}]
        mov  [esi + 0x{O_FMT:X}], ecx
        mov  ecx, [eax + 0x{MAP_LEVEL:X}]
        cmp  ecx, [esi + 0x{O_LEVEL:X}]
        jne  od_out
        mov  ecx, [ebx + 0x{I.H_PUSH:X}]
        add  ecx, [esi + 0x{O_OWNOFF:X}]
        mov  [ebp+0x78], ecx
        mov  ecx, [edx + 0x{SF_FMT:X}]
        mov  dword ptr [ebp+0x40], 11
        mov  dword ptr [ebp+0x44], 63
        mov  dword ptr [ebp+0x48], 2
        cmp  ecx, 0x{FMT565:X}
        je   od_fmt
        mov  dword ptr [ebp+0x40], 10
        mov  dword ptr [ebp+0x44], 31
        mov  dword ptr [ebp+0x48], 3
        cmp  ecx, 0x{FMT555:X}
        jne  od_out
    od_fmt:
        mov  edx, [esi + 0x{O_LEVEL:X}]
        movzx ecx, byte ptr [ebx + edx + 0x{I.H_W:X}]
        mov  [ebp+0xC], ecx
        movzx ecx, byte ptr [ebx + edx + 0x{I.H_H:X}]
        mov  [ebp+0x10], ecx
        mov  eax, [eax + 0x{I.MAP_CONTAINER:X}]
        call 0x{I.GETLVL:X}
        test eax, eax
        je   od_out
        mov  ecx, [eax + 0x{I.L_FIELDS:X}]
        mov  [ebp+0x14], ecx
        mov  ecx, [eax + 0x{I.L_STRIDE:X}]
        mov  [ebp+0x18], ecx
        mov  dword ptr [ebp+0x1C], 0
        mov  eax, [ebp]
        test byte ptr [eax + 0x{MAP_EDIT:X}], 2
        jne  od_vis
        cmp  byte ptr [eax + 0x{MAP_EXPLORE:X}], 0
        je   od_vis
        movzx ecx, byte ptr [eax + 0x{MAP_SEATED:X}]
        test ecx, ecx
        je   od_vis
        cmp  ecx, 0xFF
        je   od_vis
        dec  ecx
        mov  eax, 1
        shl  eax, cl
        mov  [ebp+0x1C], eax
    od_vis:
        mov  eax, [ebp]
        mov  ecx, [eax + 0x{MAP_X0:X}]
        mov  [ebp+0x20], ecx
        add  ecx, [eax + 0x{MAP_NX:X}]
        cmp  ecx, [ebp+0xC]
        jle  od_x1
        mov  ecx, [ebp+0xC]
    od_x1:
        mov  [ebp+0x28], ecx
        mov  ecx, [eax + 0x{MAP_Y0:X}]
        add  ecx, [eax + 0x{MAP_NY:X}]
        cmp  ecx, [ebp+0x10]
        jle  od_y1
        mov  ecx, [ebp+0x10]
    od_y1:
        mov  [ebp+0x2C], ecx
        cmp  dword ptr [ebp+0x20], 0
        jge  od_col
        mov  dword ptr [ebp+0x20], 0
    od_col:
        mov  ecx, [ebp+0x20]
        cmp  ecx, [ebp+0x28]
        jge  od_out
        mov  eax, [ebp]
        mov  edx, [eax + 0x{MAP_Y0:X}]
        test edx, edx
        jge  od_y0ok
        xor  edx, edx
    od_y0ok:
        mov  [ebp+0x24], edx
    od_row:
        mov  edx, [ebp+0x24]
        cmp  edx, [ebp+0x2C]
        jge  od_colnext
        mov  eax, edx
        imul eax, [ebp+0xC]
        add  eax, [ebp+0x20]
        mov  [ebp+0x6C], eax
        mov  esi, [ebp+0x78]
        movzx ecx, word ptr [esi + eax*2]
        test ecx, ecx
        je   od_rownext
        mov  [ebp+0x7C], ecx
        call od_seen
        test eax, eax
        je   od_rownext
        mov  eax, [ebp+0x20]
        shl  eax, 5
        mov  ecx, [ebp]
        sub  eax, [ecx + 0x{MAP_VX:X}]
        mov  [ebp+0x30], eax
        mov  eax, [ebp+0x24]
        shl  eax, 5
        mov  edx, [ebp+0x20]
        and  edx, 1
        mov  [ebp+0x70], edx
        shl  edx, 4
        add  eax, edx
        sub  eax, [ecx + 0x{MAP_VY:X}]
        mov  [ebp+0x34], eax
        mov  esi, [ebp+8]
        inc  dword ptr [esi + 0x{O_HEXES:X}]
        mov  dword ptr [ebp+0x4C], {ALPHA_OTHER}
        mov  eax, [ebp+0x7C]
        cmp  eax, [esi + 0x{O_SEL:X}]
        jne  od_alpha
        mov  dword ptr [ebp+0x4C], {ALPHA_SEL}
    od_alpha:
        movzx eax, byte ptr [esi + eax + 0x{O_COLS - 1:X}]
        call od_tint
        call od_fill
        mov  dword ptr [ebp+0x4C], {ALPHA_EDGE}
        mov  dword ptr [ebp+0x3C], 0
    od_dir:
        mov  ecx, [ebp+0x3C]
        cmp  ecx, 6
        jge  od_rownext
        mov  eax, [ebp+0x70]
        imul eax, eax, 0x30
        lea  eax, [eax + ecx*8]
        add  eax, ebx
        mov  edx, [eax + 0x{DTAB_VA + 4:X}]
        mov  eax, [eax + 0x{DTAB_VA:X}]
        add  eax, [ebp+0x20]
        add  edx, [ebp+0x24]
        test eax, eax
        jl   od_dnext
        cmp  eax, [ebp+0xC]
        jge  od_dnext
        test edx, edx
        jl   od_dnext
        cmp  edx, [ebp+0x10]
        jge  od_dnext
        imul edx, [ebp+0xC]
        add  eax, edx
        mov  esi, [ebp+0x78]
        movzx edx, word ptr [esi + eax*2]
        test edx, edx
        je   od_dnext
        cmp  edx, [ebp+0x7C]
        je   od_dnext
        mov  [ebp+0x6C], edx
        mov  ecx, [ebp+0x1C]
        test ecx, ecx
        je   od_dseen
        imul eax, [ebp+0x18]
        add  eax, [ebp+0x14]
        test [eax + 0x{F_EXPL:X}], ecx
        je   od_dnext
    od_dseen:
        mov  esi, [ebp+8]
        mov  ecx, [ebp+0x7C]
        mov  edx, [ebp+0x6C]
        movzx eax, word ptr [esi + ecx*2 + 0x{O_GRPS - 2:X}]
        cmp  ax, word ptr [esi + edx*2 + 0x{O_GRPS - 2:X}]
        jne  od_dline
        cmp  ecx, edx
        jae  od_dnext
    od_dline:
        call od_edge
    od_dnext:
        inc  dword ptr [ebp+0x3C]
        jmp  od_dir
    od_rownext:
        inc  dword ptr [ebp+0x24]
        jmp  od_row
    od_colnext:
        inc  dword ptr [ebp+0x20]
        jmp  od_col
    od_out:
        add  esp, 0x{FR:X}
        pop  edi
        pop  esi
        pop  ebp
        ret

    od_seen:
        ; eax = cell -> eax = 1 when the viewer has explored it (or no viewer test)
        mov  ecx, [ebp+0x1C]
        test ecx, ecx
        je   od_seen1
        imul eax, [ebp+0x18]
        add  eax, [ebp+0x14]
        test [eax + 0x{F_EXPL:X}], ecx
        je   od_seen0
    od_seen1:
        mov  eax, 1
        ret
    od_seen0:
        xor  eax, eax
        ret

    od_tint:
        ; eax = colour index -> +50/+54/+58 channel values in the surface's depths
        cmp  eax, {NCOLOURS}
        jb   ot_ok
        mov  eax, {GREY}
    ot_ok:
        mov  eax, [ebx + eax*4 + 0x{RACECOLORS:X}]
        mov  edx, eax
        and  edx, 0xFF
        shr  edx, 3
        mov  [ebp+0x50], edx
        mov  edx, eax
        shr  edx, 8
        and  edx, 0xFF
        mov  ecx, [ebp+0x48]
        shr  edx, cl
        mov  [ebp+0x54], edx
        shr  eax, 16
        and  eax, 0xFF
        shr  eax, 3
        mov  [ebp+0x58], eax
        ret

    od_rowptr:
        ; eax = tile row r (0..31) -> eax = pointer to x = 0 of that screen row, or 0
        ; when the row is outside the clip rectangle. Clobbers edx.
        add  eax, [ebp+0x34]
        mov  edx, [ebp+4]
        cmp  eax, [edx + 0x{SF_TOP:X}]
        jl   orp_no
        cmp  eax, [edx + 0x{SF_BOTTOM:X}]
        jge  orp_no
        imul eax, [edx + 0x{SF_PITCH:X}]
        add  eax, [edx + 0x{SF_PIX:X}]
        ret
    orp_no:
        xor  eax, eax
        ret

    od_fill:
        mov  dword ptr [ebp+0x60], 0
    of_row:
        mov  eax, [ebp+0x60]
        cmp  eax, 32
        jge  of_done
        mov  ecx, 15
        sub  ecx, eax
        lea  edx, [eax + 32]
        cmp  eax, 16
        jl   of_span
        lea  ecx, [eax - 16]
        mov  edx, 63
        sub  edx, eax
    of_span:
        add  ecx, [ebp+0x30]
        add  edx, [ebp+0x30]
        mov  esi, [ebp+4]
        cmp  ecx, [esi + 0x{SF_LEFT:X}]
        jge  of_l
        mov  ecx, [esi + 0x{SF_LEFT:X}]
    of_l:
        cmp  edx, [esi + 0x{SF_RIGHT:X}]
        jle  of_r
        mov  edx, [esi + 0x{SF_RIGHT:X}]
    of_r:
        cmp  ecx, edx
        jge  of_next
        mov  [ebp+0x64], ecx
        mov  [ebp+0x68], edx
        call od_rowptr
        test eax, eax
        je   of_next
        mov  ecx, [ebp+0x64]
        lea  edi, [eax + ecx*2]
        mov  esi, [ebp+0x68]
        sub  esi, ecx
        call od_blend
    of_next:
        inc  dword ptr [ebp+0x60]
        jmp  of_row
    of_done:
        ret

    od_blend:
        ; edi = first pixel, esi = count (> 0): each channel moves alpha +4C /64 of the way
        ; to the tint +50/+54/+58. Clobbers eax, ecx, edx, esi, edi and +64.
    ob_px:
        movzx eax, word ptr [edi]
        mov  ecx, [ebp+0x40]
        mov  edx, eax
        shr  edx, cl
        and  edx, 31
        mov  ecx, [ebp+0x50]
        sub  ecx, edx
        imul ecx, [ebp+0x4C]
        sar  ecx, 6
        add  edx, ecx
        mov  ecx, [ebp+0x40]
        shl  edx, cl
        mov  [ebp+0x64], edx
        mov  edx, eax
        shr  edx, 5
        and  edx, [ebp+0x44]
        mov  ecx, [ebp+0x54]
        sub  ecx, edx
        imul ecx, [ebp+0x4C]
        sar  ecx, 6
        add  edx, ecx
        shl  edx, 5
        or   [ebp+0x64], edx
        and  eax, 31
        mov  ecx, [ebp+0x58]
        sub  ecx, eax
        imul ecx, [ebp+0x4C]
        sar  ecx, 6
        add  eax, ecx
        or   eax, [ebp+0x64]
        mov  word ptr [edi], ax
        add  edi, 2
        dec  esi
        jne  ob_px
        ret

    od_edge:
        ; one side of the hex, [ebp+0x3C] = direction 0..5 (N NE SE S SW NW), blended as the
        ; fill. N/S: rows 0/31, x in [15, 32). NE/NW: rows 0..15, x = 31+r / 15-r.
        ; SE/SW: rows 16..31, x = 62-r / r-16.
        mov  ecx, [ebp+0x3C]
        test ecx, ecx
        je   oe_n
        cmp  ecx, 3
        je   oe_s
        mov  dword ptr [ebp+0x60], 0
        cmp  ecx, 2
        je   oe_lo
        cmp  ecx, 4
        je   oe_lo
        jmp  oe_pt
    oe_lo:
        mov  dword ptr [ebp+0x60], 16
    oe_pt:
        mov  eax, [ebp+0x60]
        mov  ecx, [ebp+0x3C]
        cmp  ecx, 1
        je   oe_ne
        cmp  ecx, 2
        je   oe_se
        cmp  ecx, 4
        je   oe_sw
        mov  ecx, 15
        sub  ecx, eax
        jmp  oe_x
    oe_ne:
        lea  ecx, [eax + 31]
        jmp  oe_x
    oe_se:
        mov  ecx, 62
        sub  ecx, eax
        jmp  oe_x
    oe_sw:
        lea  ecx, [eax - 16]
    oe_x:
        mov  [ebp+0x64], ecx
        lea  ecx, [ecx + 1]
        mov  [ebp+0x68], ecx
        call oe_span
        inc  dword ptr [ebp+0x60]
        mov  eax, [ebp+0x60]
        test eax, 15
        jne  oe_pt
        ret
    oe_n:
        mov  dword ptr [ebp+0x60], 0
        jmp  oe_ns
    oe_s:
        mov  dword ptr [ebp+0x60], 31
    oe_ns:
        mov  dword ptr [ebp+0x64], 15
        mov  dword ptr [ebp+0x68], 32
    oe_span:
        ; row [ebp+0x60], tile-relative x in [+64, +68) -> od_blend, clipped
        mov  ecx, [ebp+0x64]
        add  ecx, [ebp+0x30]
        mov  edx, [ebp+0x68]
        add  edx, [ebp+0x30]
        mov  esi, [ebp+4]
        cmp  ecx, [esi + 0x{SF_LEFT:X}]
        jge  os_l
        mov  ecx, [esi + 0x{SF_LEFT:X}]
    os_l:
        cmp  edx, [esi + 0x{SF_RIGHT:X}]
        jle  os_r
        mov  edx, [esi + 0x{SF_RIGHT:X}]
    os_r:
        cmp  ecx, edx
        jge  os_done
        mov  esi, edx
        sub  esi, ecx
        push ecx
        mov  eax, [ebp+0x60]
        call od_rowptr
        pop  ecx
        test eax, eax
        je   os_done
        lea  edi, [eax + ecx*2]
        call od_blend
    os_done:
        ret
        """

    ORDER = ["ovl_hook", "ovl_main", "ovl_colour", "ovl_cache", "ovl_draw"]
    srcf = {"ovl_hook": src_hook, "ovl_main": src_main, "ovl_colour": src_colour,
            "ovl_cache": src_cache, "ovl_draw": src_draw}

    def asm(src, va):
        s = "\n".join(ln.split(";")[0] for ln in src.splitlines())
        return bytes(ks.asm(s, va)[0])

    A = {k: CODE0 + i * 0x400 for i, k in enumerate(ORDER)}
    for _ in range(8):
        blobs = {k: asm(srcf[k](A), A[k]) for k in ORDER}
        nxt, cur = {}, CODE0
        for k in ORDER:
            cur = (cur + 0xF) & ~0xF
            nxt[k] = cur
            cur += len(blobs[k])
        if nxt == A:
            break
        A = nxt
    else:
        sys.exit("ABORT: overlay layout did not reach a fixed point")
    blobs = {k: asm(srcf[k](A), A[k]) for k in ORDER}
    cave = {"dtab": (DTAB_VA, dtab)}
    for k in ORDER:
        cave[k] = (A[k], blobs[k])
    cave["_order"] = ["dtab"] + ORDER
    cave["_end"] = A[ORDER[-1]] + len(blobs[ORDER[-1]])
    verify(cave)
    return cave


def verify(cave):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    if cave["_end"] - OVL_VA > OVL_LIMIT:
        sys.exit("ABORT: the overlay cave is over its reservation")
    for k in cave["_order"]:
        if k == "dtab":
            continue
        va, b = cave[k]
        n = 0
        for ins in md.disasm(b, va):
            n += len(ins.bytes)
            if "[0x" in ins.op_str:
                sys.exit("ABORT: %s 0x%08X has an absolute operand: %s %s"
                         % (k, ins.address, ins.mnemonic, ins.op_str))
            if ins.mnemonic == "ret" and ins.op_str:
                sys.exit("ABORT: %s 0x%08X is a ret n" % (k, ins.address))
            if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
                t = int(ins.op_str, 16)
                if not (0x55701000 <= t < 0x558E7918):
                    sys.exit("ABORT: %s 0x%08X targets 0x%08X outside CODE" % (k, ins.address, t))
        if n != len(b):
            sys.exit("ABORT: %s did not fully disassemble" % k)
    # the hook: preamble, the call, and the tail jump to the original with eax/edx/ebx restored
    va, b = cave["ovl_hook"]
    got = ["%s %s" % (i.mnemonic, i.op_str) for i in md.disasm(b, va)]
    want_tail = ["pop edx", "pop eax", "pop ebx", "jmp 0x%x" % DDHS_ORIG]
    if got[-4:] != want_tail:
        sys.exit("ABORT: ovl_hook does not end with the restore and the tail jump: %s" % got)
    # every pixel write goes through od_blend behind a clipped row pointer: one store
    writes = 0
    va, b = cave["ovl_draw"]
    for ins in md.disasm(b, va):
        if ins.mnemonic == "mov" and ins.op_str == "word ptr [edi], ax":
            writes += 1
    if writes != 1:
        sys.exit("ABORT: ovl_draw has %d pixel stores, expected 1 (od_blend)" % writes)


def pe_reloc_cells(data):
    base, secs = INC.pe_sections(data)
    for name, vaddr, vsize, praw, sraw in secs:
        if name == ".reloc":
            rd = data[praw:praw + vsize]
    out, i = set(), 0
    while i + 8 <= len(rd):
        page, size = struct.unpack_from("<II", rd, i)
        if size < 8:
            break
        for j in range(i + 8, min(i + size, len(rd)), 2):
            e = struct.unpack_from("<H", rd, j)[0]
            if e >> 12 == 3:
                out.add(base + page + (e & 0xFFF))
        i += size
    return out


def income_installed(data):
    """build_shipyard_income.py's flood page is in place: its jump-table slot decodes to a jmp
    into its page 2 code."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for slot in (INC.JT_ENSURE,):
        b = bytes(data[INC.off(slot):INC.off(slot) + 8])
        ins = next(md.disasm(b, slot), None)
        if ins is None or ins.mnemonic != "jmp":
            return False
    return True


def main():
    ap = argparse.ArgumentParser(description="Shipyard water overlay (AoWEPACK.dpl)")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--undo", action="store_true")
    ap.add_argument("--dis", action="store_true")
    ap.add_argument("--emulate", action="store_true")
    args = ap.parse_args()

    data = bytearray(open(DLL, "rb").read())
    cave = build()
    used = cave["_end"] - OVL_VA
    print("build_shipyard_overlay   cave 0x%08X..0x%08X (%d B of %d)"
          % (OVL_VA, cave["_end"] - 1, used, OVL_LIMIT))
    for k in cave["_order"]:
        va, b = cave[k]
        print("    %-11s 0x%08X  %4d B" % (k, va, len(b)))
    if args.dis:
        for k in cave["_order"][1:]:
            va, b = cave[k]
            INC.disasm(b, va, k)
    if args.emulate:
        sys.exit(run_emulate(data, cave))

    o = INC.va_to_off(data, RACECOLORS)
    if list(struct.unpack_from("<13I", data, o)) != RACECOLOR_VALUES:
        sys.exit("ABORT: AoWE.RaceColors 0x%08X does not hold the 13 race colours; "
                 "re-derive it" % RACECOLORS)
    if VMT_DDHS not in pe_reloc_cells(data):
        sys.exit("ABORT: 0x%08X has no .reloc entry" % VMT_DDHS)
    cell = struct.unpack_from("<I", data, INC.off(VMT_DDHS))[0]
    hook = cave["ovl_hook"][0]
    zone = bytes(data[INC.off(OVL_VA):INC.off(OVL_VA) + OVL_LIMIT])
    payload = bytearray(OVL_LIMIT)
    for k in cave["_order"]:
        va, b = cave[k]
        payload[va - OVL_VA:va - OVL_VA + len(b)] = b
    payload = bytes(payload)
    zero, ours = zone == b"\x00" * OVL_LIMIT, zone == payload
    cell_orig, cell_ours = cell == DDHS_ORIG, OVL_VA <= cell < OVL_VA + OVL_LIMIT
    if not (cell_orig or cell_ours):
        sys.exit("ABORT: TAoWHSMap VMT +0x9C @0x%08X holds 0x%08X -- neither the original "
                 "0x%08X nor this cave. Inspect." % (VMT_DDHS, cell, DDHS_ORIG))
    if cell_orig and not zero:
        sys.exit("ABORT: the hook is original but the cave zone is not zero")
    if not (zero or ours or cell_ours):
        sys.exit("ABORT: the cave zone holds foreign bytes")

    if not args.apply and not args.undo:
        print("\n  vmt+0x9C    0x%08X  0x%08X  %s" % (VMT_DDHS, cell,
              "original" if cell_orig else ("-> ovl_hook" if cell == hook else "-> stale")))
        print("  cave zone   %s" % ("all zero" if zero else ("matches" if ours else "differs")))
        print("  income      %s" % ("flood page installed" if income_installed(data)
                                    else "NOT installed -- apply build_shipyard_income.py first"))
        ok = cell == hook and ours
        print("\nSTATUS: %s" % ("APPLIED and up to date" if ok else
                                ("NOT applied" if cell_orig else "applied but STALE")))
        return
    if args.undo:
        if cell_orig and zero:
            print("Not applied -- nothing to undo.")
            return
        if not (zero or ours):
            sys.exit("ABORT undo: the zone was not written by this revision; --apply first")
        struct.pack_into("<I", data, INC.off(VMT_DDHS), DDHS_ORIG)
        data[INC.off(OVL_VA):INC.off(OVL_VA) + used] = b"\x00" * used
        write_atomic(DLL, data)
        print("UNDO: vmt+0x9C -> 0x%08X, zeroed 0x%08X..0x%08X (%d B)"
              % (DDHS_ORIG, OVL_VA, OVL_VA + used - 1, used))
        return
    if not income_installed(data):
        sys.exit("ABORT: build_shipyard_income.py's flood page is not installed")
    if cell == hook and ours:
        print("Already applied and up to date.")
        return
    data[INC.off(OVL_VA):INC.off(OVL_VA) + OVL_LIMIT] = payload
    struct.pack_into("<I", data, INC.off(VMT_DDHS), hook)
    try:
        write_atomic(DLL, data)
    except PermissionError:
        sys.exit("ERROR: %s is locked" % DLL)
    print("APPLIED: vmt+0x9C @0x%08X -> 0x%08X, cave %d B" % (VMT_DDHS, hook, used))


# ============================================================================
# --emulate
# ============================================================================
def py_cache(eng, yard):
    """What ovl_cache should hold for `yard`, from the income mirror (SimEngine after
    ensure): (level, member count, selected slot + 1, colours, groups). The fake players of
    --emulate have race = player id, so a group's colour is its owner below 12, else grey."""
    i = eng.ylist.index(yard)
    run = eng.P["runs"][yard.L]
    sel = [r[0] for r in run].index(i) + 1
    cols = [GREY if g >= INC.GROUP_INDEP or g >= 12 else g for (_i, g, _x, _y) in run]
    return (yard.L, len(run), sel, cols, [g for (_i, g, _x, _y) in run])


def py_draw(px, pitch, clip, fmt, vx, vy, W, H, owners, cols, grps, sel, seen):
    """What ovl_draw does to px (16-bit pixels, row-major, `pitch` a row) when the view covers
    the whole level: per held, explored cell the fill, then each line, blended as od_blend."""
    rs, gm, gd = (11, 63, 2) if fmt == FMT565 else (10, 31, 3)
    cl, ct, cr, cb = clip

    def blend(y, x0, x1, t, a):
        if not ct <= y < cb:
            return
        for x in range(max(x0, cl), min(x1, cr)):
            v = px[y * pitch + x]
            ch = [(v >> rs) & 31, (v >> 5) & gm, v & 31]
            ch = [c + (((tc - c) * a) >> 6) for c, tc in zip(ch, t)]
            px[y * pitch + x] = ((ch[0] << rs) | (ch[1] << 5) | ch[2]) & 0xFFFF

    for hx in range(W):
        for hy in range(H):
            v = owners[hy * W + hx]
            if not v or not seen(hx, hy):
                continue
            sx, sy = hx * 32 - vx, hy * 32 + (hx & 1) * 16 - vy
            if sx >= cr or sx + 64 <= cl or sy >= cb or sy + 32 <= ct:
                continue
            c = RACECOLOR_VALUES[cols[v - 1] if cols[v - 1] < NCOLOURS else GREY]
            t = ((c & 0xFF) >> 3, ((c >> 8) & 0xFF) >> gd, ((c >> 16) & 0xFF) >> 3)
            a = ALPHA_SEL if v == sel else ALPHA_OTHER
            for r in range(32):
                x0, x1 = (15 - r, 32 + r) if r < 16 else (r - 16, 63 - r)
                blend(sy + r, sx + x0, sx + x1, t, a)
            for d, (dx, dy) in enumerate(DELTAS[hx & 1]):
                nx, ny = hx + dx, hy + dy
                if not (0 <= nx < W and 0 <= ny < H):
                    continue
                nv = owners[ny * W + nx]
                if not nv or nv == v or not seen(nx, ny):
                    continue
                if grps[v - 1] == grps[nv - 1] and v >= nv:
                    continue
                if d in (0, 3):
                    blend(sy + (0 if d == 0 else 31), sx + 15, sx + 32, t, ALPHA_EDGE)
                    continue
                for r in (range(16) if d in (1, 5) else range(16, 32)):
                    x = {1: 31 + r, 2: 62 - r, 4: r - 16, 5: 15 - r}[d]
                    blend(sy + r, sx + x, sx + x + 1, t, ALPHA_EDGE)


def run_emulate(data, cave):
    """Both caves under unicorn: build_shipyard_income's run_emulate world, plus a fake
    selection, a player list whose race is the player id, and a 565 surface with guard bytes.
    Checks the overlay cache against py_cache and that every pixel write lands inside the clip
    rectangle."""
    import random
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                                   UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                                   UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP)
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    icave = INC.build()
    base, secs = INC.pe_sections(data)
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
    for c in (icave, cave):
        for k in c["_order"]:
            va, b = c[k]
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

    def h_realloc(uc, a, s, u):
        pp, n = reg(UC_X86_REG_EAX), reg(UC_X86_REG_EDX)
        old = r32(pp)
        new = alloc(n)
        mu.mem_write(new, b"\xA5" * n)
        if old:
            mu.mem_write(new, bytes(mu.mem_read(old, min(sizes.get(old, 0), n))))
        sizes[new] = n
        w32(pp, new)
        ret_now()

    def h_fill(uc, a, s, u):
        p, n, c = reg(UC_X86_REG_EAX), reg(UC_X86_REG_EDX), reg(UC_X86_REG_ECX) & 0xFF
        if n:
            mu.mem_write(p, bytes([c]) * n)
        ret_now()

    def hook(at, fn):
        mu.mem_write(at, b"\xCC")
        mu.hook_add(UC_HOOK_CODE, fn, begin=at, end=at)

    def stub(src, at):
        mu.mem_write(at, bytes(ks.asm(src, at)[0]))

    hook(INC.REALLOC, h_realloc)
    hook(INC.FILLCHAR, h_fill)
    stub("mov eax, dword ptr [eax + edx*4 + 0x40]\nret", INC.GETLVL)
    stub("mov eax, dword ptr [eax + 4]\nret", INC.GETCOUNT)
    stub("cmp edx, dword ptr [eax + 4]\njae n\nmov eax, dword ptr [eax + 8]\n"
         "mov eax, dword ptr [eax + edx*4]\nret\nn:\nxor eax, eax\nret", INC.GETSTRUCT)
    # players: a list whose entry id is a fake player with race = id
    stub("cmp edx, 16\njae n\nmov eax, dword ptr [eax + edx*4]\nret\nn:\nxor eax, eax\nret",
         GETPLAYERS)
    # harvest's ClassID call runs TShipyard's own VMT slot from the loaded image
    STACK_TOP = STK + 0xF0000
    fails = []

    def call(addr, eax=0, edx=0, ebx=0):
        """ebx is the load delta the hook would have set: 0, the image is at its link base."""
        sp = STACK_TOP - 4
        w32(sp, MAGIC)
        regs = {UC_X86_REG_EAX: eax, UC_X86_REG_EDX: edx, UC_X86_REG_ECX: 0xC1C1C1C1,
                UC_X86_REG_EBX: ebx, UC_X86_REG_ESI: 0x51515151,
                UC_X86_REG_EDI: 0xD1D1D1D1, UC_X86_REG_EBP: 0xB9B9B9B9, UC_X86_REG_ESP: sp}
        for r, v in regs.items():
            mu.reg_write(r, v)
        try:
            mu.emu_start(addr, MAGIC, count=400_000_000)
        except Exception as e:
            print("     fault %s at EIP %08X eax %08X ecx %08X edx %08X esi %08X edi %08X ebp %08X"
                  % (e, reg(UC_X86_REG_EIP), reg(UC_X86_REG_EAX), reg(UC_X86_REG_ECX),
                     reg(UC_X86_REG_EDX), reg(UC_X86_REG_ESI), reg(UC_X86_REG_EDI),
                     reg(UC_X86_REG_EBP)))
            fails.append("%08X: fault" % addr)
            return 0
        if reg(UC_X86_REG_ESP) != STACK_TOP:
            fails.append("%08X: esp off" % addr)
        for r, nm in ((UC_X86_REG_EBX, "ebx"), (UC_X86_REG_ESI, "esi"),
                      (UC_X86_REG_EDI, "edi"), (UC_X86_REG_EBP, "ebp")):
            if reg(r) != regs[r]:
                fails.append("%08X: %s not preserved" % (addr, nm))
        return reg(UC_X86_REG_EAX)

    def check(name, cond):
        print("  [%s] %s" % ("ok" if cond else "FAIL", name))
        if not cond:
            fails.append(name)

    # surface: 640 x 400, 565, with 4 KB guard regions either side; clip 40..600 x 30..370
    SW_, SH_ = 640, 400
    SURF_BUF = alloc(SW_ * SH_ * 2 + 0x2000) + 0x1000
    SURF = alloc(0x40)
    w32(SURF + 0, SW_); w32(SURF + 4, SH_); w32(SURF + 8, 16); w32(SURF + SF_PITCH, SW_ * 2)
    w32(SURF + SF_LEFT, 40); w32(SURF + SF_TOP, 30); w32(SURF + SF_RIGHT, 600)
    w32(SURF + SF_BOTTOM, 370); w32(SURF + SF_PIX, SURF_BUF); w32(SURF + SF_FMT, FMT565)
    bad_writes = []

    def h_write(uc, access, addr, size, value, ud):
        if SURF_BUF - 0x1000 <= addr < SURF_BUF + SW_ * SH_ * 2 + 0x1000:
            off = addr - SURF_BUF
            y, x = divmod(off, SW_ * 2)
            x //= 2
            if off < 0 or not (40 <= x < 600 and 30 <= y < 370):
                bad_writes.append((x, y))
    mu.hook_add(UC_HOOK_MEM_WRITE, h_write)

    rng = random.Random(1116)
    drawn, changed = [0], [0]
    print("--emulate: build_shipyard_overlay under unicorn\n")
    ncase = 0
    for case in range(40):
        levels, yards = INC._random_case(rng)
        yards = [y for y in yards]
        if not yards:
            continue
        for y in yards:
            if y.owner not in (0xFF,):
                y.owner = y.owner % 4
        M_ = alloc(0x200)
        C_ = alloc(0x100)
        w32(M_ + INC.MAP_CONTAINER, C_)
        w32(C_ + INC.CONT_NLEV, len(levels))
        fields = []
        for L, lv in enumerate(levels):
            LV = alloc(0x40)
            F = alloc(lv.W * lv.H * 0x20)
            w32(LV + INC.L_W, lv.W); w32(LV + INC.L_H, lv.H); w32(LV + INC.L_COUNT, lv.W * lv.H)
            w32(LV + INC.L_STRIDE, 0x20); w32(LV + INC.L_FIELDS, F)
            for yy in range(lv.H):
                for xx in range(lv.W):
                    f = F + 0x20 * (yy * lv.W + xx)
                    w8(f + 0x10, xx); w8(f + 0x11, yy); w8(f + 0x12, L)
                    w8(f + 0x14, lv.t[yy * lv.W + xx])
                    w32(f + F_EXPL, 0xFFFFFFFF if rng.random() < 0.9 else 0)
            w32(C_ + 0x40 + 4 * L, LV)
            fields.append(F)
        R_ = alloc(0x10)
        arr = alloc(4 * len(yards))
        w32(M_ + INC.MAP_REGISTRY, R_)
        w32(R_ + 4, len(yards)); w32(R_ + 8, arr)
        objs = []
        for i, y in enumerate(yards):
            o = alloc(0x60)
            w32(o, YARD_VMT)
            lv = levels[y.L]
            w32(o + INC.S_FIELD, fields[y.L] + 0x20 * (y.y * lv.W + y.x))
            w8(o + INC.S_BUILD, 0 if y.building else 0xFF)
            w8(o + INC.S_OWNER, y.owner)
            w8(o + INC.S_RAZED, 1 if y.razed else 0)
            w32(arr + 4 * i, o)
            objs.append(o)
        PL = alloc(0x80)
        for pid in range(16):
            p = alloc(0x100)
            w8(p + P_RACE, pid if pid < 12 else 0xFF)
            w32(PL + 4 * pid, p)
        w32(M_ + MAP_PLAYERS, PL)
        w32(M_ + INC.MAP_DAY, case)
        w32(INC.MAPGLOBAL, M_)
        w32(INC.H_BUSY, 0)
        # select a pushing yard
        pushers = [i for i, y in enumerate(yards) if not (y.razed or y.building)]
        if not pushers:
            continue
        si = rng.choice(pushers)
        sel, lst, items = alloc(0x20), alloc(0x10), alloc(0x10)
        w32(M_ + MAP_SEL, sel); w32(sel + 8, lst); w32(lst + 4, items); w32(lst + 8, 1)
        w32(items, objs[si])
        lv = levels[yards[si].L]
        w32(M_ + MAP_LEVEL, yards[si].L)
        w8(M_ + MAP_SCENE_BAD, 0)
        w32(M_ + MAP_VX, rng.randrange(-40, 200)); w32(M_ + MAP_VY, rng.randrange(-40, 200))
        w32(M_ + MAP_X0, 0); w32(M_ + MAP_Y0, 0)
        w32(M_ + MAP_NX, lv.W); w32(M_ + MAP_NY, lv.H)
        w8(M_ + MAP_EXPLORE, 1); w8(M_ + MAP_SEATED, 1); w8(M_ + MAP_EDIT, 0)
        fmt = FMT555 if case % 2 else FMT565
        w32(SURF + SF_FMT, fmt)
        before = [rng.randrange(0x10000) for _ in range(SW_ * SH_)]
        mu.mem_write(SURF_BUF, struct.pack("<%dH" % len(before), *before))
        call(cave["ovl_main"][0], M_, SURF)
        eng = INC.SimEngine(levels, yards)
        eng.ensure()
        want = py_cache(eng, yards[si])
        P = r32(INC.H_PUSH)
        O = r32(P + INC.PH_OVL0)
        got = None
        if O:
            m = r32(O + O_M)
            got = (r32(O + O_LEVEL), m, r32(O + O_SEL), list(mu.mem_read(O + O_COLS, m)),
                   list(struct.unpack("<%dH" % m, mu.mem_read(O + O_GRPS, 2 * m))))
            lt_off = r32(P + INC.PH_LT + INC.LT_SIZE * yards[si].L)
            if r32(O + O_OWNOFF) != lt_off:
                got = None
        if got != want:
            print("     case %d: cache %s want %s" % (case, got, want))
            fails.append("cache case %d" % case)
        drawn[0] += r32(O + O_HEXES) if O else 0
        if got == want:
            L = yards[si].L
            owners = struct.unpack("<%dH" % (lv.W * lv.H),
                                   mu.mem_read(P + lt_off, 2 * lv.W * lv.H))
            seen = lambda hx, hy: r32(fields[L] + 0x20 * (hy * lv.W + hx) + F_EXPL) & 1
            exp = list(before)
            vx, vy = struct.unpack("<ii", mu.mem_read(M_ + MAP_VX, 8))
            py_draw(exp, SW_, (40, 30, 600, 370), fmt, vx, vy, lv.W, lv.H, owners,
                    got[3], got[4], got[2], seen)
            out = struct.unpack("<%dH" % (SW_ * SH_), mu.mem_read(SURF_BUF, 2 * SW_ * SH_))
            nd = sum(1 for u, v in zip(out, exp) if u != v)
            changed[0] += sum(1 for u, v in zip(out, before) if u != v)
            if nd:
                print("     case %d (%s): %d pixels differ from py_draw"
                      % (case, "555" if fmt == FMT555 else "565", nd))
                fails.append("pixels case %d" % case)
        ncase += 1
    check("overlay cache equals the mirror on %d random maps" % ncase, not any(
        f.startswith("cache") for f in fails))
    check("no pixel written outside the clip rectangle (%d bad)" % len(bad_writes),
          not bad_writes)
    check("hexes were drawn (%d over all cases)" % drawn[0], drawn[0] > 0)
    check("every pixel equals py_draw, 565 and 555 (%d changed over all cases)" % changed[0],
          changed[0] > 0 and not any(f.startswith("pixels") for f in fails))
    for f in fails[:8]:
        print("     " + f)
    print("\n--emulate: %s" % ("ALL PASS" if not fails else "%d FAILURE(S)" % len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    main()
