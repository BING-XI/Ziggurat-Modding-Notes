#!/usr/bin/env python
r"""
build_sulphur_haze_cloud.py -- Sulphur Haze's look in manual combat: each cloud is a drifting
sulphur-yellow haze over its 61 hexes (owner's design 2026-11-25: "Sand Storm's drifting haze in
sulphur yellow, drawn only over the cloud's hexes").  AoWTCPCK only; display only.  The clouds:
build_sulphur_haze_tc.py (its records in the battle object), build_sulphur_haze.py (AoWEPACK).

HOOK  0x0041C001  TAoWCombatMap.DrawDynamicScene's `call DrawMoveRoute` (5 B; EAX = the combat map,
  EDX = the locked surface descriptor) -> call cave_hook: the clouds, then a tail-jump to
  DrawMoveRoute.  So the clouds lie over the ground, the units, the effects, the fog, Sand Storm's
  haze (build_sand_storm_haze.py, 0x0041BFE4) and the grid, and under the move route and the
  selection rectangle.  Descriptor: +0x0C pitch, +0x10..+0x1C the clip rectangle, +0x20 the
  pixels, +0x28 the format (build_sand_storm_haze.py's reading).
WHEN  [map+0xE4] is the battle (TTacticalCombat) with size >= 0xA0 (build_sulphur_haze_tc.py).
  For each of its four cloud records (+0x60 + 16 i): a live record (age +0 > 0) fades in over FADE
  frames of the map's frame counter [map+0x40] (30 a second) from the first frame it is drawn, then
  holds; a record the turn start freed fades out over FADE frames.  The cave keeps that in the
  record's display bytes only: +0x2 (0 not drawn yet, 1 shown, 2 fading out) and +0x8 (the frame
  it changed).  Nothing else in the game reads them; build_sulphur_haze_tc.py clears them when it
  reuses a record.
EACH CLOUD  centre = HXtoHP(x, y) + (24, 24) - the map's scroll ([map+0x80], [map+0x84]): HXtoHP is
  (32 x + 8, 32 y + 16 (x & 1)), and the hex centre on screen is 24 px right and down of it.  Hex
  steps are 32 px (0, +-32) and (+-32, +-16), so the hex distance of a pixel from the centre is
  h = max(|dx|, |dy| + |dx| / 2) / 32, and the cloud's 61 hexes are h <= 4.  Each pixel with
  h * 32 < 192 inside the clip rectangle samples noise n = T[(Y >> 1) + d1] + T[(Y >> 2) + d2]
  (X, Y the map pixel; T one 128 x 128 tileable value noise; d1, d2 drift with the frame counter),
  then
      edge  e = EDGE[clamp(h * 32 + n / 8 - 32)]: full to 120, a smoothstep to 0 at 160, so the
            rim billows about 16 px either side of the outer hexes' edge;
      a     = LUT[n] * e * strength >> 12, LUT = 32 (A0 + A1 smoothstep(LO, HI, n / 510)),
  and the pixel is blended towards sulphur (235, 212, 78) by a / 32, as Sand Storm's haze blends:
  e = (p | p << 16) & M, (e (32 - a) + C a) >> 5.  RGB565 or RGB555 (anything else draws nothing).
STEAM VEIL (2026-12-02)  after the clouds, cave_hook calls build_steam_veil_tc.py's E_DRAW
  (0x0045F010) with EAX = the map, EDX = the descriptor and ECX = this script's noise tile (its VA
  computed from the cloud cave's length, so the steam drifts on the same tile), only while that
  stub's first byte is E9.  cave_hook is position-independent (40 B) for that call.
Display only: nothing here changes game state or draws a random number; the tile comes from a fixed
integer hash at build time.  Cost: about 40 instructions a pixel, over about 0.1 MB of pixels a
cloud on screen.
Slot 0x00461C00-0x004667FF, exclusive (code, then the 16 KB tile, the 511-byte LUT and the 256-byte
EDGE).  PIC.  Surgical --undo.  Coupling: build_sulphur_haze_tc.py's records; without that script
the size test fails and nothing is drawn.

    python build_scripts/build_sulphur_haze_cloud.py            dry run + state
    python build_scripts/build_sulphur_haze_cloud.py --apply
    python build_scripts/build_sulphur_haze_cloud.py --undo
    python build_scripts/build_sulphur_haze_cloud.py --dis
    python build_scripts/build_sulphur_haze_cloud.py --preview <out.gif>   the same maths, off-line
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, run
from piccave import pic
from build_sand_storm_haze import value_noise, _smooth, _hash, expand, TILE

SLOT = (0x00461C00, 0x00466800)
HOOK, DRAWMOVEROUTE = 0x0041C001, 0x0041C040
STEAM_DRAW = 0x0045F010                     # build_steam_veil_tc.py's pinned E_DRAW (eax map, edx surface, ecx tile)
SIZE_NEW, CLOUDS, NREC, REC = 0xA0, 0x60, 4, 0x10
AGE, STATE, CX, CY, STAMP = 0x0, 0x2, 0x4, 0x6, 0x8
FMT565, FMT555 = 0x56509310, 0x55509310
M565, M555 = 0x07E0F81F, 0x03E07C1F
COLOUR = (235, 212, 78)
FADE = 45                                   # frames: 1.5 s in, 1.5 s out
SFULL = 64                                  # strength scale
A0, A1, LO, HI = 0.16, 0.44, 0.30, 0.85     # base opacity, its swing, the smoothstep band
E_FULL, E_ZERO = 120, 160                   # the edge's smoothstep, in px of hex distance x 32
REACH = 192                                 # no pixel past h * 32 = 192 can show (160 + 32)
OFF_X, OFF_Y = 24, 24                       # hex centre - HXtoHP
V1X, V1Y, V2X, V2Y = 5, 2, -3, 1            # drift in 1/16 of a layer's texel a frame


def colour(fmt):
    r, g, b = COLOUR
    return ((r >> 3) << 11 | (g >> 2) << 5 | b >> 3) if fmt == 565 else ((r >> 3) << 10 | (g >> 3) << 5 | b >> 3)


TABLES = []


def tables():
    if not TABLES:
        grids = [(value_noise(cx, cy, s), w) for cx, cy, s, w in
                 ((2, 2, 31, 0.5), (4, 4, 32, 0.3), (8, 8, 33, 0.2))]
        flat = [sum(g[y][x] * w for g, w in grids) for y in range(TILE) for x in range(TILE)]
        lo, hi = min(flat), max(flat)
        tile = bytes(int(round(255 * (v - lo) / (hi - lo))) for v in flat)
        lut = bytearray()
        for n in range(511):
            t = n / 510
            s = 0.0 if t <= LO else 1.0 if t >= HI else _smooth((t - LO) / (HI - LO))
            lut.append(min(32, int(round(32 * (A0 + A1 * s)))))
        edge = bytearray()
        for h in range(256):
            v = 1.0 if h <= E_FULL else 0.0 if h >= E_ZERO else 1 - _smooth((h - E_FULL) / (E_ZERO - E_FULL))
            edge.append(int(round(SFULL * v)))
        TABLES.extend([tile, bytes(lut), bytes(edge)])
    return TABLES


def strength_of(age, state, stamp, now):
    """The cave's record step (returns strength, new state, new stamp)."""
    if age:
        if state != 1:
            state, stamp = 1, now + 1
        e = now + 1 - stamp
        s = SFULL if e < 0 or e >= FADE else e * SFULL // FADE
        return s, state, stamp
    if state == 0:
        return 0, state, stamp
    if state == 1:
        state, stamp = 2, now + 1
    e = now + 1 - stamp
    if e < 0 or e >= FADE:
        return 0, 0, stamp
    return SFULL - e * SFULL // FADE, state, stamp


def c_cloud(va):
    tile, lut, edge = tables()
    tail = tile + lut + edge
    ec565, ec555 = expand(colour(565), M565), expand(colour(555), M555)
    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x380
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], edx
        {{ANC}}
        mov  eax, dword ptr [eax + 0xe4]
        test eax, eax
        je   h_done
        mov  ecx, dword ptr [eax]
        cmp  dword ptr [ecx - 0x1c], {SIZE_NEW:#x}
        jb   h_done
        mov  dword ptr [ebp - 0xc], eax
        mov  ecx, dword ptr [edx + 0x28]
        cmp  ecx, {FMT565:#x}
        jne  h_555
        mov  dword ptr [ebp - 0x10], {M565:#x}
        mov  dword ptr [ebp - 0x14], {ec565:#x}
        jmp  h_fmt
    h_555:
        cmp  ecx, {FMT555:#x}
        jne  h_done
        mov  dword ptr [ebp - 0x10], {M555:#x}
        mov  dword ptr [ebp - 0x14], {ec555:#x}
    h_fmt:
        mov  eax, dword ptr [edx + 0x20]
        test eax, eax
        je   h_done
        mov  dword ptr [ebp - 0x1c], eax
        mov  eax, dword ptr [edx + 0xc]
        mov  dword ptr [ebp - 0x18], eax
        mov  eax, dword ptr [edx + 0x10]
        mov  dword ptr [ebp - 0x20], eax
        mov  eax, dword ptr [edx + 0x14]
        mov  dword ptr [ebp - 0x24], eax
        mov  eax, dword ptr [edx + 0x18]
        mov  dword ptr [ebp - 0x28], eax
        mov  eax, dword ptr [edx + 0x1c]
        mov  dword ptr [ebp - 0x2c], eax
        mov  esi, dword ptr [ebp - 4]
        mov  eax, dword ptr [esi + 0x40]
        mov  dword ptr [ebp - 0x30], eax
        mov  eax, dword ptr [esi + 0x80]
        mov  dword ptr [ebp - 0x48], eax
        mov  eax, dword ptr [esi + 0x84]
        mov  dword ptr [ebp - 0x4c], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V1X}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x38], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V1Y}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x3c], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V2X}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x40], eax
        mov  eax, dword ptr [ebp - 0x30]
        imul eax, eax, {V2Y}
        sar  eax, 4
        neg  eax
        mov  dword ptr [ebp - 0x44], eax
        xor  ecx, ecx
    h_ca:
        mov  eax, dword ptr [ebp - 0x14]
        imul eax, ecx
        mov  dword ptr [ebp + ecx*4 - 0x180], eax
        inc  ecx
        cmp  ecx, 32
        jbe  h_ca
        mov  dword ptr [ebp - 0x70], 0

    h_rec:
        mov  edi, dword ptr [ebp - 0x70]
        shl  edi, 4
        add  edi, dword ptr [ebp - 0xc]
        add  edi, {CLOUDS:#x}
        mov  eax, dword ptr [ebp - 0x30]
        inc  eax
        cmp  byte ptr [edi + {AGE}], 0
        je   s_dead
        cmp  byte ptr [edi + {STATE}], 1
        je   s_live
        mov  byte ptr [edi + {STATE}], 1
        mov  dword ptr [edi + {STAMP}], eax
    s_live:
        sub  eax, dword ptr [edi + {STAMP}]
        js   s_full
        cmp  eax, {FADE}
        jae  s_full
        imul eax, eax, {SFULL}
        xor  edx, edx
        mov  ecx, {FADE}
        div  ecx
        jmp  s_have
    s_full:
        mov  eax, {SFULL}
        jmp  s_have
    s_dead:
        cmp  byte ptr [edi + {STATE}], 0
        je   h_recnext
        cmp  byte ptr [edi + {STATE}], 2
        je   s_fading
        mov  byte ptr [edi + {STATE}], 2
        mov  dword ptr [edi + {STAMP}], eax
    s_fading:
        sub  eax, dword ptr [edi + {STAMP}]
        js   s_gone
        cmp  eax, {FADE}
        jae  s_gone
        imul eax, eax, {SFULL}
        xor  edx, edx
        mov  ecx, {FADE}
        div  ecx
        neg  eax
        add  eax, {SFULL}
        jmp  s_have
    s_gone:
        mov  byte ptr [edi + {STATE}], 0
        jmp  h_recnext
    s_have:
        test eax, eax
        je   h_recnext
        mov  dword ptr [ebp - 0x34], eax
        xor  ecx, ecx
    h_lut:
        movzx eax, byte ptr [ebx + ecx + {{LUT}}]
        imul eax, dword ptr [ebp - 0x34]
        add  eax, {SFULL // 2}
        shr  eax, 6
        mov  byte ptr [ebp + ecx - 0x380], al
        inc  ecx
        cmp  ecx, 511
        jb   h_lut
        movzx eax, word ptr [edi + {CX}]
        mov  edx, eax
        shl  eax, 5
        add  eax, {8 + OFF_X}
        sub  eax, dword ptr [ebp - 0x48]
        mov  dword ptr [ebp - 0x5c], eax
        and  edx, 1
        shl  edx, 4
        movzx eax, word ptr [edi + {CY}]
        shl  eax, 5
        add  eax, edx
        add  eax, {OFF_Y}
        sub  eax, dword ptr [ebp - 0x4c]
        mov  dword ptr [ebp - 0x60], eax
        sub  eax, {REACH - 1}
        cmp  eax, dword ptr [ebp - 0x24]
        jge  y0_ok
        mov  eax, dword ptr [ebp - 0x24]
    y0_ok:
        mov  ecx, eax
        mov  eax, dword ptr [ebp - 0x60]
        add  eax, {REACH}
        cmp  eax, dword ptr [ebp - 0x2c]
        jle  y1_ok
        mov  eax, dword ptr [ebp - 0x2c]
    y1_ok:
        mov  dword ptr [ebp - 0x6c], eax

    h_row:
        cmp  ecx, dword ptr [ebp - 0x6c]
        jge  h_recnext
        mov  dword ptr [ebp - 0x50], ecx
        mov  eax, ecx
        sub  eax, dword ptr [ebp - 0x60]
        cdq
        xor  eax, edx
        sub  eax, edx
        mov  dword ptr [ebp - 0x74], eax
        mov  edx, {REACH}
        sub  edx, eax
        jle  h_rownext
        add  edx, edx
        cmp  edx, {REACH}
        jle  w_ok
        mov  edx, {REACH}
    w_ok:
        mov  eax, dword ptr [ebp - 0x5c]
        sub  eax, edx
        inc  eax
        cmp  eax, dword ptr [ebp - 0x20]
        jge  x0_ok
        mov  eax, dword ptr [ebp - 0x20]
    x0_ok:
        mov  dword ptr [ebp - 0x64], eax
        mov  eax, dword ptr [ebp - 0x5c]
        add  eax, edx
        cmp  eax, dword ptr [ebp - 0x28]
        jle  x1_ok
        mov  eax, dword ptr [ebp - 0x28]
    x1_ok:
        mov  dword ptr [ebp - 0x68], eax
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x4c]
        sar  eax, 1
        add  eax, dword ptr [ebp - 0x3c]
        and  eax, 127
        shl  eax, 7
        mov  dword ptr [ebp - 0x54], eax
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x4c]
        sar  eax, 2
        add  eax, dword ptr [ebp - 0x44]
        and  eax, 127
        shl  eax, 7
        mov  dword ptr [ebp - 0x58], eax
        mov  esi, ecx
        imul esi, dword ptr [ebp - 0x18]
        add  esi, dword ptr [ebp - 0x1c]
        mov  ecx, dword ptr [ebp - 0x64]
        lea  esi, [esi + ecx*2]
    h_px:
        cmp  ecx, dword ptr [ebp - 0x68]
        jge  h_rownext
        mov  eax, ecx
        sub  eax, dword ptr [ebp - 0x5c]
        cdq
        xor  eax, edx
        sub  eax, edx
        mov  edi, eax
        shr  edi, 1
        add  edi, dword ptr [ebp - 0x74]
        cmp  edi, eax
        jge  h_hmax
        mov  edi, eax
    h_hmax:
        cmp  edi, {REACH}
        jge  h_next
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x48]
        sar  eax, 1
        add  eax, dword ptr [ebp - 0x38]
        and  eax, 127
        add  eax, dword ptr [ebp - 0x54]
        movzx edx, byte ptr [ebx + eax + {{T}}]
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x48]
        sar  eax, 2
        add  eax, dword ptr [ebp - 0x40]
        and  eax, 127
        add  eax, dword ptr [ebp - 0x58]
        movzx eax, byte ptr [ebx + eax + {{T}}]
        add  edx, eax
        mov  eax, edx
        shr  eax, 3
        lea  edi, [edi + eax - 32]
        test edi, edi
        jns  e_pos
        xor  edi, edi
    e_pos:
        cmp  edi, 255
        jle  e_in
        mov  edi, 255
    e_in:
        movzx edi, byte ptr [ebx + edi + {{EDGE}}]
        test edi, edi
        je   h_next
        movzx edx, byte ptr [ebp + edx - 0x380]
        imul edx, edi
        shr  edx, 6
        test edx, edx
        je   h_next
        movzx eax, word ptr [esi]
        mov  edi, eax
        shl  edi, 16
        or   edi, eax
        and  edi, dword ptr [ebp - 0x10]
        mov  eax, 32
        sub  eax, edx
        imul edi, eax
        add  edi, dword ptr [ebp + edx*4 - 0x180]
        shr  edi, 5
        and  edi, dword ptr [ebp - 0x10]
        mov  eax, edi
        shr  eax, 16
        or   eax, edi
        mov  word ptr [esi], ax
    h_next:
        add  esi, 2
        inc  ecx
        jmp  h_px
    h_rownext:
        mov  ecx, dword ptr [ebp - 0x50]
        inc  ecx
        jmp  h_row
    h_recnext:
        inc  dword ptr [ebp - 0x70]
        cmp  dword ptr [ebp - 0x70], {NREC}
        jne  h_rec
    h_done:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """
    return pic(src, va, "ebx", {"T": ("TAIL", 0), "LUT": ("TAIL", len(tile)),
                                "EDGE": ("TAIL", len(tile) + len(lut))}, tail)


def c_hook(va, cloud, tile_va):
    """call DrawMoveRoute retargeted: eax = the combat map, edx = the surface descriptor.  The clouds,
    then build_steam_veil_tc.py's walls (E_DRAW, while its stub holds the jmp) with this script's
    noise tile in ECX, then DrawMoveRoute."""
    src = f"""
        pushad
        call {cloud:#x}
        popad
        pushad
        {{ANC}}
        cmp  byte ptr [ebx + {{SDRAW}}], 0xe9
        jne  k_skip
        lea  ecx, [ebx + {{TILE}}]
        call {STEAM_DRAW:#x}
    k_skip:
        popad
        jmp  {DRAWMOVEROUTE:#x}
    """
    return pic(src, va, "ebx", {"SDRAW": STEAM_DRAW, "TILE": tile_va})


def layout():
    hook_va, cloud_va = SLOT[0], SLOT[0] + 0x40
    cloud = c_cloud(cloud_va)
    tile, lut, edge = tables()
    tile_va = cloud_va + len(cloud) - len(tile) - len(lut) - len(edge)
    hook = c_hook(hook_va, cloud_va, tile_va)
    assert len(hook) <= 0x40
    assert cloud_va + len(cloud) <= SLOT[1], "slot overflow"
    return [("cave_hook", hook_va, hook), ("cave_cloud", cloud_va, cloud)], hook_va


def render(pixels, W, H, recs, now, scroll, fmt_mask=M565):
    """The cave's integer maths on an RGB565 list `pixels` (W x H, the clip rectangle = the whole
    image).  recs: [age, state, stamp, x, y] lists, updated in place as the cave updates them."""
    tile, lut0, edge = tables()
    C = expand(colour(565), M565)
    sx, sy = scroll
    d1x, d1y = -((now * V1X) >> 4), -((now * V1Y) >> 4)
    d2x, d2y = -((now * V2X) >> 4), -((now * V2Y) >> 4)
    for r in recs:
        s, r[1], r[2] = strength_of(r[0], r[1], r[2], now)
        if not s:
            continue
        lut = [(v * s + SFULL // 2) >> 6 for v in lut0]
        cx = r[3] * 32 + 8 + OFF_X - sx
        cy = r[4] * 32 + 16 * (r[3] & 1) + OFF_Y - sy
        for y in range(max(0, cy - REACH + 1), min(H, cy + REACH)):
            ay = abs(y - cy)
            w = min(REACH, 2 * (REACH - ay))
            if w <= 0:
                continue
            r1 = (((((y + sy) >> 1) + d1y) & 127) << 7)
            r2 = (((((y + sy) >> 2) + d2y) & 127) << 7)
            for x in range(max(0, cx - w + 1), min(W, cx + w)):
                ax = abs(x - cx)
                h = max(ax, ay + (ax >> 1))
                if h >= REACH:
                    continue
                n = tile[r1 + ((((x + sx) >> 1) + d1x) & 127)] + tile[r2 + ((((x + sx) >> 2) + d2x) & 127)]
                e = edge[min(255, max(0, h + (n >> 3) - 32))]
                if not e:
                    continue
                a = (lut[n] * e) >> 6
                if not a:
                    continue
                p = pixels[y * W + x]
                q = expand(p, M565)
                q = ((q * (32 - a) + C * a) >> 5) & M565
                pixels[y * W + x] = (q | (q >> 16)) & 0xFFFF


def preview(path, seconds=12, step=4):
    """Two clouds over a mock battlefield with its hex grid (the hexes within 4 of each centre
    outlined): the cast fade-in, the hold, then the first cloud clearing at 8 s."""
    from PIL import Image, ImageDraw
    W, H = 640, 420
    base = Image.new("RGB", (W, H), (78, 104, 52))
    dr = ImageDraw.Draw(base)
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            hh = _hash(x, y, 5) & 31
            dr.rectangle([x, y, x + 1, y + 1], fill=(70 + hh, 96 + hh, 46 + hh // 2))
    centres = [(5, 5), (13, 6)]
    scroll = (0, 0)
    def hexdist(a, b):
        def cube(c):
            x, y = c
            z = y - (x + (x & 1)) // 2
            return x, z, -x - z
        (x1, z1, y1), (x2, z2, y2) = cube(a), cube(b)
        return max(abs(x1 - x2), abs(y1 - y2), abs(z1 - z2))
    for hx in range(0, 20):
        for hy in range(0, 13):
            cx = hx * 32 + 8 + OFF_X
            cy = hy * 32 + 16 * (hx & 1) + OFF_Y
            pts = [(cx - 21, cy), (cx - 11, cy - 16), (cx + 11, cy - 16), (cx + 21, cy), (cx + 11, cy + 16), (cx - 11, cy + 16)]
            inside = any(hexdist((hx, hy), c) <= 4 for c in centres)
            dr.line(pts + [pts[0]], fill=(110, 130, 70) if inside else (60, 82, 40))
    for (ux, uy, c) in ((5, 5, (40, 40, 140)), (7, 4, (150, 30, 30)), (3, 7, (150, 30, 30)), (13, 6, (40, 40, 140)), (15, 8, (150, 30, 30)), (10, 2, (90, 70, 40))):
        x0 = ux * 32 + 8 + OFF_X
        y0 = uy * 32 + 16 * (ux & 1) + OFF_Y
        dr.ellipse([x0 - 10, y0 - 18, x0 + 10, y0 + 10], fill=c)
        dr.ellipse([x0 - 6, y0 - 26, x0 + 6, y0 - 14], fill=(220, 190, 160))
    src = []
    for (r, g, b) in base.getdata():
        src.append((r >> 3) << 11 | (g >> 2) << 5 | b >> 3)
    recs = [[1, 0, 0, x, y] for x, y in centres]
    frames = []
    for e in range(0, seconds * 30, step):
        now = 5000 + e
        if e >= 8 * 30:
            recs[0][0] = 0
        px = list(src)
        render(px, W, H, recs, now, scroll)
        im = Image.new("RGB", (W, H + 14), (20, 20, 20))
        frame = Image.new("RGB", (W, H))
        frame.putdata([((p >> 11) << 3, ((p >> 5) & 63) << 2, (p & 31) << 3) for p in px])
        im.paste(frame, (0, 0))
        ImageDraw.Draw(im).text((W - 60, H + 1), "%4.1f s" % (e / 30), fill=(200, 200, 200))
        frames.append(im)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=133, loop=0)
    print("wrote %s (%d frames, %d s at real speed)" % (path, len(frames), seconds))


def main():
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1])
        return
    d = open(P.TARGET, "rb").read()
    blobs, hook_va = layout()
    call_van = b"\xE8" + struct.pack("<i", DRAWMOVEROUTE - (HOOK + 5))
    call_new = b"\xE8" + struct.pack("<i", hook_va - (HOOK + 5))
    o = P.va2off(d, HOOK)
    if d[o:o + 5] not in (call_van, call_new):
        sys.exit("ABORT: %08X is not `call DrawMoveRoute` (%s)" % (HOOK, d[o:o + 5].hex()))
    print("  cave_cloud %d B (code + tile + LUT + EDGE)" % len(blobs[1][2]))
    run("build_sulphur_haze_cloud -- Sulphur Haze's clouds (AoWTCPCK)", [(HOOK, call_van, call_new)], blobs, SLOT,
        [(HOOK, HOOK + 5, 0x0041BFB8, 0x0041C03E)])


if __name__ == "__main__":
    main()
