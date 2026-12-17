#!/usr/bin/env python3
r"""
build_sky_waterfalls.py -- water pours over the edge into Sky and Chasm (2026-11-26; v3 2026-11-27).
AoWEPACK.dpl + Waterhex/IceHex/HEXTRANS.ILB and their `_` twins.  Dry run by default; --apply;
--undo; --dis; --preview DIR.

Owner (2026-11-26): rivers and lakes across the sky looked unfinished where they met it (a soft, dark,
jagged outline: build_aowx_sky_edges.py's wedges and second render pass for Water,
build_skychasm_edges.py's dissolves for Ice).  An earth rim like the islands' was ruled out ("water
and ice shouldn't get an earth rim, they need to either fade or get a waterfall.  I favour
waterfall"), then: "make it fade for cave water into sky (as present), and waterfall for surface
water into sky.  Both should waterfall into Chasm".
v1 (applied 2026-11-27): "water edge way too blatantly hexagonal", "waterfall too pixel-art", "it's
fundamentally solid apart from that though".  v2 (a prototype that filled the notches between hex
edges): "doesn't look hexagonal enough.  You need to imitate how the base game does terrain hex
transitions more."  v3: the edges below, approved on previews ("Edges look right"); the falls "could
do with an animation, can be slow, misty and understated", then approved ("Falls are right").

WHAT IT DOES
  1. SURFACE WATER AND ICE beside a void (TAoWWaterHexagon, drawn every frame in ShowDynamic):
     * EDGES, as vanilla's land-land transitions (HEXTRANS T*16+6+d+3r; measured over the middle of
       each edge: the lower hex's terrain reaches 1-4 px past the edge, then a stipple of single
       pixels to about +6, wrapping round the vertices; three variants per side).  On each side facing
       a void the water reaches W0 +- WA px past the hex edge (distance to the edge segment, so the
       convex corners round off), then a stipple fringe FR px wide; a light rim (RIM_A) is baked in
       just inside the ragged outline so the edge reads against the sky.  Opaque water texture
       (Waterhex/IceHex image 0x8C).  Variant v = (r + d) mod 3, r = ShowDynamic's own per-hex
       variant ((self >> 8) & 3, 3 -> 0), d = 1..6.  Not toward a floating clump on an upper side
       (shore code CLUMP): that hex is drawn before the water and the piece would cut across it.
     * FALLS under each LOWER side (SE, S, SW) facing a void: translucent (Sprite16 alpha layers),
       slow, misty and understated -- a glassy sheet at ~26-40 % with soft broad streaks that
       breaks into mist and fades out by ~50 px; NF frames, 1 px of fall per frame, one every
       FRAME_MS (timeGetTime).  Ice: still icicles.  One colour set for every void (the layers are
       colour-corrected over the Sky's mean).  The falls are drawn before the edge pieces, which
       cover their top, so they hang from the hex's own lower outline and serve every variant.
     * Each pixel column has one owner (FSPANS: tiles overlap by a column, so SE stops at 46 and SW
       starts at 1).  A fall is cut into slices by conditions on hexes: VOID (Sky, Chasm or a
       clump; every hex the slice's pixels lie in or cross), and for SE's last SIDE_N columns and
       SW's first, WATER / DRY on the NE / NW neighbour: water there carries the curtain on with
       its own S fall, so the end stays hard; otherwise it fades out over SIDE px.
     * Land sides keep vanilla's piece selection: on entry the void bits leave the land mask
       [hex+0x14] (saved in ShowDynamic's unused frame byte [ebp-0x20]), vanilla draws the pieces for
       the land-only mask, and at the epilogue the bits go back and the falls, then the edges, are
       drawn.  So no wedge, dissolve or sand piece is drawn on a void side.
     * AoWx's second render pass over Water hexes beside a void (which blended the hex's edge into
       the void per pixel) is switched off: the call at 0x55778A6A goes back to build_los_terrain.py's
       dds.
  2. FLOATING CLUMPS.  Decor on a Sky hex (Groll's floating clumps) publishes its land terrain into the
     field, so a water hex beside one drew a sand or snow bank into the clump's hex.  In
     TAoWWaterHexagon.UpdateTransitions a land neighbour whose own hexagon is Sky or Chasm (ClassID
     0x20152, TMapObject.GetTerrain) now gets shore code CLUMP (0xA1, a void code: >= 0xA0), so that
     side is a void side; the falls treat such hexes as void, and the clump, drawn later, covers
     them; no edge piece is drawn into a clump above.
  3. CAVE WATER INTO CHASM.  Cave Water is a static hexagon, drawn once into the map's background, so
     its fall cannot animate: frame 0 of the same fall.  The Chasm hex below Cave Water draws the
     water's edge piece on the water's lower side (HexTrans CW_BRINK_ID0+d, displaced, in place of
     build_skychasm_edges.py's dissolve 0xB3+d; one variant), and every Chasm hex draws its slices of
     the falls reaching it (alpha layers through the image's own Show), after
     build_skychasm_edges.py's CAVE S (TAoWHexagon's VMT Show slot points at SHOWCW, which calls
     CAVE S first).  The fall leaves out the edge piece's pixels (the slices are drawn after it).
     Cave Water into Sky keeps its dissolve; Cave Water's upper edges toward Chasm keep theirs; Cave
     Ice is unchanged.

SITES (AoWEPACK.dpl; each hook replaces another script's bytes, which --undo puts back)
  0x5579AE30 (8 B)  water UpdateTransitions: `jmp shore` (build_aowx_sky_edges.py) -> jmp SHORE2
  0x5579B1C1 (5 B)  water ShowDynamic: `jmp wedge` (build_aowx_sky_edges.py) -> jmp SD_IN, which
                    replays vanilla's `mov al,[esi+0x14]; test al,al` and resumes 0x5579B1C6
  0x5579B546 (5 B)  water ShowDynamic epilogue `pop edi; pop esi; pop ebx; mov esp,ebp` (vanilla) ->
                    jmp SD_OUT, which ends with `lea esp,[ebp-0x2c]`, the same pops and 0x5579B54B
  0x55778A6A (5 B)  `call pass2` (build_aowx_sky_edges.py) -> `call 0x558520A0` (build_los_terrain.py)
  0x5579AA92 (5 B)  TAoWHexagon.UpdateTransition: `jmp twin` (build_aowx_sky_edges.py) -> jmp UT_CW,
                    which emits the Cave Water piece for (this Chasm, upper neighbour Cave Water) and
                    otherwise jumps on to twin
  0x5579A278 (4 B)  TAoWHexagon VMT +0xA8 Show: CAVE S 0x5581A040 (build_skychasm_edges.py) -> SHOWCW.
                    .reloc-covered (kept): SHOWCW is in this module, so the rebase still applies.
  Slot 0x558E2500..0x558E2FFF, exclusive: SHORE2, FVOID, SD_IN, SD_OUT, UT_CW, SHOWCW (+ its table),
  SD_TBL (SD_OUT's slice table).  PIC: rel32, call/pop delta for the tables and for timeGetTime
  (through AoWEPACK's IAT slot for HSEPack's GetMapLevel, as build_aowx_sky_render.py's glue does).
  No BSS.  v1 -> v3 is a re-tune: same hook bytes, the slot and the images rewritten.

DATA FILES (Images; appended after the directory and pixel data, stripped by --undo)
  Waterhex.ILB  edge pieces PIECE_ID0 + (d-1)*3 + v (RLESprite16); falls FALL_ID0 + s*NF*NL + f*NL + l
                (Sprite16, draw mode 0x102 at LEVELS[l] percent; s = slice, f = frame, l = level;
                empty levels are absent, ImageExist skips them)
  IceHex.ILB    the same ids, frame 0 only (the icicles are still)
  HEXTRANS.ILB  Cave Water edge pieces CW_BRINK_ID0 + d (d = 0 SE, 1 S, 2 SW of the water hex); Cave
                Water fall slices CWF_ID0 + i (Sprite16 alpha, one per slice and level)
  The `_` twins: the same ids, halved (build_skychasm_edges.halve), same blend.
  re_tools/hexfield.py reads and writes type 22 (Sprite16) since v3.

Rolls: none (display only; timeGetTime drives the animation; the variant is vanilla's address bits).
COUPLINGS (forward hazards)
  * Undo THIS script before undoing or re-running build_aowx_sky_edges.py, build_skychasm_edges.py,
    build_chasm_sky_transitions.py, build_los_terrain.py or build_stygia_tint.py: our hooks sit on
    their sites (their dry runs report FOREIGN) and our images follow theirs at the ILB tails (their
    ilb_strip refuses).  Re-apply this one after.
  * SHOWCW calls CAVE S (0x5581A040) and copies its walk: re-laying out build_skychasm_edges.py's
    caves needs this script undone first.
  * The colours come from Waterhex/IceHex image 0x8C and the Sky, Clear Sky, Chasm and Cave Water
    pictures in Release.hss: re-skinning those needs a re-run.
UNPROVEN RISK: not seen in the game or the editor (owner's testing rule, 2026-11-22); judged on
  offline renders (--preview), which follow the engine's draw order but not AoWx's per-frame
  renderer.  Alpha layers in the static scene (Cave Water's fall over Chasm) under AoWx's per-pixel
  Chasm renderer.  The per-frame cost of the slice checks on a screen full of water beside Sky.

    python3 -B build_scripts/build_sky_waterfalls.py          dry run + state
    python3 -B build_scripts/build_sky_waterfalls.py --apply
    python3 -B build_scripts/build_sky_waterfalls.py --undo
    python3 -B build_scripts/build_sky_waterfalls.py --preview DIR
"""
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run, kill_aow

sys.path.insert(0, os.path.join(P.GAME, "Modding Resources", "re_tools"))
import hexfield as hf  # noqa: E402
import build_skychasm_edges as SK  # noqa: E402

IMG = os.path.join(P.GAME, "Images")
HSS = os.path.join(P.GAME, "Release", "Release.hss")
SKY, CHASM, CAVEWATER = 0x0E, 0x0B, 0x0A

# ---------------------------------------------------------------- tunables (re-run to re-tune)
# edges (vanilla HEXTRANS profile)
W0, WA = 2.3, 1.5                # solid reach past the hex edge: mean, wobble (px)
FR, FR_P = 4.0, 0.75             # stipple fringe: width past the solid reach, density at its start
NVAR = 3                         # SD_OUT's `lea eax,[ebx+ebx*2]` assumes 3
RIM_A, RIM_W = 0.30, 1.6         # light rim inside the ragged outline: strength, width (px)
FOAM = {'water': (232, 242, 248), 'ice': (246, 250, 255), 'cave': (226, 236, 242)}
# falls: slow, misty, understated
NF, FRAME_MS = 16, 120           # frames (a power of two dividing 16: 1 px of fall per frame), ms each
FALL = dict(A_TOP=0.26, A_PEAK=0.40, RISE=8, FADE0=16, FADE1=50, END=56, STREAK=0.16)
GLASS = (150, 180, 205)          # tint of the glassy lip
LIGHT = (196, 218, 234)          # the streaks' light
MISTC = (200, 216, 232)          # the mist
LEVELS = {'water': (10, 20, 30, 40, 50), 'ice': (17, 33, 50, 67, 83, 100)}   # alpha layers, percent
NL = 6                           # level slots per (slice, frame)
SIDE, SIDE_N = 4.0, 5            # an open fall side fades over SIDE px; the end columns that may
FSPANS = {3: (33, 47), 4: (15, 33), 5: (1, 15)}   # fall columns per lower side (one owner each)
LOWER = (3, 4, 5)
VOID, WATER, DRY = 0, 1, 2       # slice conditions on a hex
CLUMP = 0xA1                     # shore code of a floating-clump side (void: >= 0xA0)

# ---------------------------------------------------------------- engine
GETFIELD = 0x557020DC            # thunk HSEPack!TMapLevel.GetField(eax level, edx x, ecx y)
IMAGELIB_GET = 0x55702934        # thunk ILPACK!TCustomImageLibrary.Get(eax lib, edx id)
IMAGE_EXIST = 0x55702944         # thunk ILPACK!TCustomImageLibrary.ImageExist(eax lib, edx id)
HXTOHP = 0x557026B4
W_NEXT = 0x5579AE7B              # water UpdateTransitions: next direction
SD_RESUME = 0x5579B1C6           # water ShowDynamic after `mov al,[esi+0x14]; test al,al`
SD_TAIL = 0x5579B54B             # `pop ebp; ret 4`
UT_TAIL = 0x5579AC88             # TAoWHexagon.UpdateTransition: after the id is chosen
CLASS_HEX = 0x20152              # ClassID of a land/void hexagon (build_aowx_sky_edges.py's hfind)
IAT_HSE_GETLVL = 0x558FBEA8      # AoWEPACK IAT: HSEPack!TMapContainer.GetMapLevel
HSE_GETLVL_VA = 0x55608D48       # HSEPack's own TMapContainer.GetMapLevel
HSE_TIMEGETTIME = 0x55630988     # HSEPack IAT: winmm!timeGetTime

# ---------------------------------------------------------------- the caves we chain behind
SHORE, WEDGE, PASS2, TWIN = 0x558E22F0, 0x558E2330, 0x558E2430, 0x558E2100
LOS_DDS = 0x558520A0
CAVE_S = SK.CAVE_S               # 0x5581A040
VMT_SHOW = SK.VMT_SHOW           # 0x5579A278
H_WUT, H_SD, H_EPI, H_DDS, H_UT = 0x5579AE30, 0x5579B1C1, 0x5579B546, 0x55778A6A, 0x5579AA92

# ---------------------------------------------------------------- layout
SLOT = (0x558E2500, 0x558E3000)
SHORE2, FVOID, SD_IN, SD_OUT, UT_CW, SHOWCW = (0x558E2500, 0x558E2540, 0x558E25C0, 0x558E2600,
                                               0x558E2880, 0x558E28C0)
SHOWCW_TBL = SHOWCW + 0x1C0      # 0x558E2A80
ORDER = [("shore2", SHORE2), ("fvoid", FVOID), ("sd_in", SD_IN), ("sd_out", SD_OUT),
         ("ut_cw", UT_CW), ("showcw", SHOWCW)]

# ---------------------------------------------------------------- images
PIECE_ID0 = 0x260                # Waterhex ends at 607 (build_aowx_sky_edges.py), IceHex at 255
FALL_ID0 = 0x280
CW_BRINK_ID0 = 0xDC              # HEXTRANS: a byte id (UpdateTransition stores bytes); 0xDC-0xDF
                                 # are free and no rule asks for them
CWF_ID0 = 0x200                  # HEXTRANS: after the curtain block 0x100..0x1FF
STRIP = dict(water=set(range(0x260, 0x4000)), ice=set(range(0x260, 0x4000)),
             hextrans=set(range(CW_BRINK_ID0, CW_BRINK_ID0 + 3)) | set(range(CWF_ID0, CWF_ID0 + 0x200)))


# ================================================================= art: helpers
def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


smooth = SK.smooth


def mean_rgb(ims):
    px = [im.getpixel((x, y))[:3] for im in ims for x in range(im.size[0]) for y in range(im.size[1])
          if im.getpixel((x, y))[3]]
    return tuple(sum(c[i] for c in px) // len(px) for i in range(3))


def stipple(x, y, k):
    """per-pixel hash in [0, 1), periodic on the hex lattice"""
    return SK.hnoise(x % 64, (y - (16 if (x // 32) & 1 else 0)) % 32, k)


def frame_img(pix, ox, oy, W, H, alpha=False):
    """{(x, y): rgb} in the water hex frame -> RGBA image of the W x H frame with the hex at (ox, oy)"""
    from PIL import Image
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = im.load()
    for (x, y), c in pix.items():
        X, Y = x + ox, y + oy
        assert 0 <= X < W and 0 <= Y < H, "pixel (%d, %d) outside its %dx%d frame" % (x, y, W, H)
        p[X, Y] = c + (255,)
    return im


def layerise(pix, bg, levels):
    """{q: (rgb, alpha)} -> {level index: {q: rgb}}: each pixel on the nearest alpha level, its colour
    corrected so that over the background colour bg(q) it gives what its own alpha would have"""
    out = {}
    for q, (rgb, a) in pix.items():
        a = max(0.0, min(1.0, a))
        if a < levels[0] / 200:
            continue
        li = min(range(len(levels)), key=lambda i: abs(levels[i] / 100 - a))
        B, be = bg(q), levels[li] / 100
        c = tuple(max(0, min(255, int(round((a * rgb[i] + (be - a) * B[i]) / be)))) for i in range(3))
        out.setdefault(li, {})[q] = c
    return out


# ================================================================= art: edges
def wob(d, v, t, L):
    """the reach's wobble in [-1, 1] at edge parameter t (0..1 along the edge; past the ends in the
    wrap round a vertex, where it dies away so pieces of any variants meet near W0)"""
    u = t * L
    a, b = SK.hnoise(d, v, 1) * 6.283, SK.hnoise(d, v, 2) * 6.283
    k1 = 2 * math.pi / (7.0 + 3 * SK.hnoise(d, v, 3))
    k2 = 2 * math.pi / (3.6 + 1.2 * SK.hnoise(d, v, 4))
    n = 0.65 * math.sin(k1 * u + a) + 0.35 * math.sin(k2 * u + b)
    return n * (1.0 if 0.0 <= t <= 1.0 else max(0.0, 1 - 4 * (abs(t - 0.5) - 0.5)))


def piece(d, v):
    """water side d (1..6), variant v -> ({q: depth inside the ragged outline}, {stipple q}); q in the
    water hex frame, every q in the void neighbour's tile.  On a lower side the tile-overlap column
    is ours too (the void tile, drawn later, paints over it)."""
    (ax, ay), (bx, by) = hf.edge_seg(d)
    L = math.hypot(bx - ax, by - ay)
    vx, vy = hf.DIRV[d]
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux
    if nx * (24 + vx - ax) + ny * (16 + vy - ay) < 0:
        nx, ny = -nx, -ny
    solid, fringe = {}, set()
    for y in range(-32, 92):
        for x in range(-19, 67):
            if not hf.in_tile(x - vx, y - vy):
                continue
            inA = hf.in_tile(x, y)
            if inA and d not in LOWER:
                continue
            if (x + .5 - ax) * nx + (y + .5 - ay) * ny < -1.0:
                continue
            dist, t = hf.seg_dist(x + .5, y + .5, (ax, ay), (bx, by))
            w = W0 + WA * wob(d, v, t, L)
            if inA or dist < w:
                solid[(x, y)] = w - dist
            elif dist < w + FR and stipple(x, y, 77 + v) < FR_P * (1 - (dist - w) / FR) ** 1.3:
                fringe.add((x, y))
    return solid, fringe


def piece_px(d, v, tex, foam, sample_at):
    """the piece's pixels: the liquid's texture, lightened toward foam just inside the outline and on
    the stipple"""
    solid, fringe = piece(d, v)
    out = {}
    for q, depth in solid.items():
        c = sample_at(tex, d, *q)
        out[q] = mix(c, foam, RIM_A * (1 - depth / RIM_W) + 0.08) if depth < RIM_W else c
    for q in fringe:
        out[q] = mix(sample_at(tex, d, *q), foam, RIM_A * 0.8)
    return out


def sample_at(tex, d, x, y):
    """the liquid's 48x32 picture at q: in the water hex's frame on its own tile, else in the void
    neighbour's frame (as if it were water)"""
    vx, vy = hf.DIRV[d]
    return tex.getpixel((x, y) if hf.in_tile(x, y) else (x - vx, y - vy))[:3]


# ================================================================= art: falls
def lat_noise(x, y, modes):
    """smooth noise in [-1, 1] with f(x + 32, y + 16) = f(x, y + 16) = f(x, y): the fall texture is
    the same in every hex and joins across them"""
    s = sum(a * math.sin(2 * math.pi * (kx * x / 32 + ky * y / 16) + ph) for (kx, ky), a, ph in modes)
    return s / sum(a for _m, a, _p in modes)


STREAKS = [((1, 1), 1.0, 0.4), ((2, 1), 0.8, 2.1), ((3, 1), 0.7, 4.4), ((4, 1), 0.45, 1.3),
           ((-1, 1), 0.6, 5.0), ((5, 1), 0.25, 3.7), ((3, 2), 0.3, 0.8)]
MISTS = [((1, 1), 1.0, 1.9), ((0, 1), 0.7, 0.2), ((2, 1), 0.5, 3.1), ((1, 2), 0.3, 4.6)]


def water_fall(x, y, t, f, water):
    """the falling sheet at (x, y), t px below the hex's lower outline, frame f -> (rgb, alpha)"""
    F = FALL
    yy = y - f * (16 // NF)                       # the texture slides down 1 px a frame
    st = 0.5 + 0.5 * lat_noise(x, yy, STREAKS)    # soft broad streaks
    mi = 0.5 + 0.5 * lat_noise(x, yy, MISTS)      # mist patches
    rgb = mix(mix(water, GLASS, 0.45), MISTC, smooth(2, 26, t))
    rgb = mix(rgb, LIGHT, F['STREAK'] * st)
    a = F['A_TOP'] + (F['A_PEAK'] - F['A_TOP']) * smooth(0, F['RISE'], t)
    a *= 0.8 + 0.2 * st
    a *= 1 - 0.35 * smooth(12, 30, t) * (1 - mi)  # the lower sheet breaks into mist
    a *= 1 - smooth(F['FADE0'], F['FADE1'], t + 4 * (SK.hnoise(x % 32, 7) - 0.5) + 12 * (mi - 0.5))
    return (rgb, a) if a > 0.04 else None


def make_icicles():
    out, x = [], 0
    while x < 32:
        hw = 1 + int(SK.hnoise(x, 11) * 2.4)
        r = SK.hnoise(x, 12)
        ln = 5 + int(r * 9) if r < 0.65 else 14 + int((r - 0.65) / 0.35 * 18)
        out.append((x + hw, hw, ln))
        x += 2 * hw + 1 + int(SK.hnoise(x, 13) * 3)
    return out


ICICLES = make_icicles()


def ice_fall(x, y, t, ice):
    """a short frozen sheet with icicles under it (mostly short, a few long), lit from the left"""
    c = x % 32
    best = None
    for cx, hw, ln in ICICLES:
        dx = (c - cx + 16) % 32 - 16
        if abs(dx) > hw:
            continue
        reach = ln * (1 - (abs(dx) / (hw + 0.6)) ** 1.5)
        if t < reach and (best is None or reach > best[3]):
            best = (dx, hw, ln, reach)
    base = mix(ice, (236, 244, 252), 0.35)
    if best is None:
        return (mix(base, (240, 248, 255), 0.3), 1.0) if t < 2 + int(SK.hnoise(c, 21) * 2.5) else None
    dx, hw, ln, reach = best
    side = dx / (hw + 0.5)
    rgb = mix(base, (250, 253, 255), max(0.0, -side) * 0.5)
    rgb = mix(rgb, (96, 120, 160), max(0.0, side) * 0.45)
    if dx == 0 or (hw >= 2 and dx == -1):
        rgb = mix(rgb, (252, 254, 255), 0.4)
    return rgb, 1.0 - 0.75 * smooth(reach * 0.45, reach + 0.5, t)


def fall_cols(d):
    """{(x, y): t} -- the fall's pixels under lower side d, t px below the hex's lower outline"""
    a0, a1 = FSPANS[d]
    return {(x, SK.lower_y(x) + 1 + t): t for x in range(a0, a1) for t in range(FALL['END'] + 1)}


def hexes_for(x, y):
    """the hexes (pixel offsets) fall pixel (x, y) lies in or its column crosses below the water hex;
    None if it lies in the water hex only"""
    hs = [q for q in hf.hex_at(x, y) if q != (0, 0)]
    if not hs:
        return None
    path = {hf.primary(x, yy) for yy in range(SK.lower_y(x) + 1, y)} - {(0, 0)}
    return {hf.origin(*q) for q in set(hs) | path}


def fall_slices(d):
    """-> [(conds, soft, {q})] for lower side d; conds = ((dx, dy, kind), ...) in pixel offsets"""
    a0, a1 = FSPANS[d]
    if d == 3:
        ends, nb = set(range(a1 - SIDE_N, a1)), (32, -16)
    elif d == 5:
        ends, nb = set(range(a0, a0 + SIDE_N)), (-32, -16)
    else:
        ends, nb = set(), None
    groups = {}
    for q in fall_cols(d):
        k = hexes_for(*q)
        if k is None:
            continue
        conds = tuple(sorted((ox, oy, VOID) for ox, oy in k))
        if q[0] in ends:
            groups.setdefault((conds + ((nb[0], nb[1], WATER),), False), set()).add(q)
            groups.setdefault((conds + ((nb[0], nb[1], DRY),), True), set()).add(q)
        else:
            groups.setdefault((conds, False), set()).add(q)
    return [(conds, soft, qs) for (conds, soft), qs in sorted(groups.items())]


def side_k(d, q):
    """an open fall side's fade at q (SE: its right end, SW: its left end)"""
    a0, a1 = FSPANS[d]
    s = (a1 - 1 - q[0]) if d == 3 else (q[0] - a0)
    return smooth(-0.5, SIDE, s + 1.5 * (stipple(0, q[1], 9) - 0.5))


# ================================================================= art: assembly
def colours():
    tiles = hf.hss_tiles(HSS)
    assert len(tiles[SKY]) == 12, "expected 8 Sky + 4 Clear Sky pictures"
    wl, il = hf.Lib(SK.WATERHEX), hf.Lib(SK.ICEHEX)
    for lib in (wl, il):
        assert lib.recs.get(0x8C), "water/ice picture 0x8C missing"
    return dict(water=mean_rgb([wl.get(0x8C)]), ice=mean_rgb([il.get(0x8C)]),
                cave=mean_rgb(tiles[CAVEWATER]),
                voids=[mean_rgb(tiles[SKY][:8]), mean_rgb(tiles[CHASM]), mean_rgb(tiles[SKY][8:12])],
                tex=dict(water=wl.get(0x8C), ice=il.get(0x8C), cave=tiles[CAVEWATER][0]))


def build_art():
    """-> dict(water={id: (img, pct|None)}, ice=..., hextrans=..., sd_table=bytes, cw_table=bytes,
    slices={d: [(conds, soft, qs)]}, colours).  pct None = opaque RLESprite16, else Sprite16 alpha."""
    col = colours()
    tex = col['tex']
    water, ice = {}, {}
    for d in range(1, 7):
        for v in range(NVAR):
            iid = PIECE_ID0 + (d - 1) * NVAR + v
            water[iid] = (frame_img(piece_px(d, v, tex['water'], FOAM['water'], sample_at), 19, 32, 86, 84),
                          None)
            ice[iid] = (frame_img(piece_px(d, v, tex['ice'], FOAM['ice'], sample_at), 19, 32, 86, 84), None)
    sky = lambda q: col['voids'][0]
    slices, s = {}, 0
    tbl = []
    for d in LOWER:
        slices[d] = fall_slices(d)
        cols = fall_cols(d)
        ent = bytearray([len(slices[d])])
        for conds, soft, qs in slices[d]:
            base = FALL_ID0 + s * NF * NL
            ent += struct.pack("<HB", base, len(conds))
            for ox, oy, kind in conds:
                assert ox % 32 == 0 and oy % 16 == 0
                ent += struct.pack("<bbB", ox // 32, oy // 16, kind)
            for f in range(NF):
                pix = {}
                for q in qs:
                    c = water_fall(q[0], q[1], cols[q], f, col['water'])
                    if c is not None:
                        pix[q] = (c[0], c[1] * side_k(d, q)) if soft else c
                for li, px in layerise(pix, sky, LEVELS['water']).items():
                    water[base + f * NL + li] = (frame_img(px, 19, 32, 86, 124), LEVELS['water'][li])
            pix = {}
            for q in qs:
                c = ice_fall(q[0], q[1], cols[q], col['ice'])
                if c is not None:
                    pix[q] = (c[0], c[1] * side_k(d, q)) if soft else c
            for li, px in layerise(pix, sky, LEVELS['ice']).items():
                ice[base + li] = (frame_img(px, 19, 32, 86, 124), LEVELS['ice'][li])
            s += 1
        tbl.append(bytes(ent))
    assert FALL_ID0 + s * NF * NL <= 0x4000, "fall ids run past the strip range"
    off, sd_table = 12, bytearray()
    for b in tbl:
        sd_table += struct.pack("<I", off)
        off += len(b)
    sd_table = bytes(sd_table) + b"".join(tbl)
    hextrans, cw_table = cave_water_art(col)
    return dict(water=water, ice=ice, hextrans=hextrans, sd_table=sd_table, cw_table=cw_table,
                slices=slices, nslices=s, colours=col)


def cave_water_art(col):
    """Cave Water over Chasm: edge pieces (drawn displaced by the Chasm hex below; frame = water origin
    + (-6,-9), variant 0) and the still fall's alpha slices, cut per drawing hex q -- each pixel goes to
    the LAST-drawn hex whose tile holds it (a later tile would paint over it) -- keyed by (q, the
    hexes besides q that must be Chasm).  Table as SK.slice_table: groups by the water hex's offset
    from q, [dx, oy16, n] then n x [u16 id, nvoid, (dx, oy16) * nvoid]; 0x7F ends."""
    chasm = col['voids'][1]
    out = {}
    cover = set()
    for i, d in enumerate(LOWER):                                  # SE, S, SW of the water hex
        px = piece_px(d, 0, col['tex']['cave'], FOAM['cave'], sample_at)
        out[CW_BRINK_ID0 + i] = (frame_img(px, 6, 9, 60, 50), None)
        cover |= set(px)
    keys = {}
    for d in LOWER:
        for (x, y), t in fall_cols(d).items():
            if (x, y) in cover:
                continue
            c = water_fall(x, y, t, 0, col['cave'])
            if c is None:
                continue
            hs = [q for q in hf.hex_at(x, y) if q != (0, 0)]
            if not hs:
                continue
            q = max(hs, key=lambda h: (hf.origin(*h)[1], hf.origin(*h)[0]))
            path = {hf.primary(x, yy) for yy in range(SK.lower_y(x) + 1, y)} - {(0, 0)}
            qx, qy = hf.origin(*q)
            need = {(hf.origin(*h)[0] - qx, hf.origin(*h)[1] - qy) for h in (set(hs) | path) - {q}}
            keys.setdefault((q, tuple(sorted(need))), {})[(x, y)] = c
    groups, i = {}, 0
    for (q, need), px in sorted(keys.items()):
        qx, qy = hf.origin(*q)
        for li, lp in sorted(layerise(px, lambda _q: chasm, LEVELS['water']).items()):
            out[CWF_ID0 + i] = (frame_img({(x - qx, y - qy): c for (x, y), c in lp.items()}, 0, 0, 48, 32),
                                LEVELS['water'][li])
            groups.setdefault((-qx, -qy), []).append((CWF_ID0 + i, need))
            i += 1
    assert CWF_ID0 + i <= CWF_ID0 + 0x200, "Cave Water fall ids run past the strip range"
    enc = lambda o: struct.pack("<bb", o[0] // 32, o[1] // 16)
    t = bytearray()
    for land, items in sorted(groups.items()):
        assert len(items) < 256
        t += enc(land) + bytes([len(items)])
        for iid, need in items:
            t += struct.pack("<HB", iid, len(need)) + b"".join(enc(v) for v in need)
    t += b"\x7F\x00\x00"
    return out, bytes(t)


# ================================================================= code
def caves(art):
    out = [("shore2", SHORE2, asm(f"""
        movsx eax, byte ptr [edi + 0x14]
        cmp   eax, 0xe
        je    s_go
        cmp   eax, 0xb
        je    s_go
        mov   eax, edi
        call  {FVOID:#x}
        test  eax, eax
        je    s_go
        mov   eax, dword ptr [esp + 8]
        mov   byte ptr [ebx + eax + 0x19], {CLUMP:#x}
        jmp   {W_NEXT:#x}
    s_go:
        jmp   {SHORE:#x}
    """, SHORE2)), ("fvoid", FVOID, asm(f"""
        movsx edx, byte ptr [eax + 0x14]
        cmp   edx, 0xe
        je    v_yes
        cmp   edx, 0xb
        je    v_yes
        push  esi
        push  edi
        movzx edi, byte ptr [eax + 0xd]
        mov   esi, dword ptr [eax + 8]
    v_loop:
        dec   edi
        js    v_no
        mov   eax, dword ptr [esi + edi*4]
        cmp   eax, 0x10000
        jb    v_loop
        push  eax
        mov   edx, dword ptr [eax]
        call  dword ptr [edx + 0x24]
        cmp   eax, {CLASS_HEX:#x}
        pop   eax
        jne   v_loop
        xor   edx, edx
        mov   ecx, dword ptr [eax]
        call  dword ptr [ecx + 0x4c]
        movsx eax, al
        cmp   eax, 0xe
        je    v_yes2
        cmp   eax, 0xb
        je    v_yes2
        jmp   v_loop
    v_no:
        pop   edi
        pop   esi
        xor   eax, eax
        ret
    v_yes2:
        pop   edi
        pop   esi
    v_yes:
        mov   eax, 1
        ret
    """, FVOID)), ("sd_in", SD_IN, asm(f"""
        movzx eax, byte ptr [esi + 0x14]
        xor   edx, edx
        xor   ecx, ecx
    i_loop:
        bt    eax, ecx
        jae   i_next
        cmp   byte ptr [esi + ecx + 0x1a], 0xa0
        jb    i_next
        bts   edx, ecx
    i_next:
        inc   ecx
        cmp   ecx, 6
        jb    i_loop
        mov   byte ptr [ebp - 0x20], dl
        not   edx
        and   byte ptr [esi + 0x14], dl
        mov   al, byte ptr [esi + 0x14]
        test  al, al
        jmp   {SD_RESUME:#x}
    """, SD_IN))]
    # SD_OUT: locals [ebp-0x30] delta, -0x34 frame*NL, -0x38 hx, -0x3c hy, -0x40 level, -0x48 slices
    # left, -0x4c entry, -0x50 conds left, -0x54 cond ptr, -0x58 image id, -0x5c variant r, -0x60
    # levels left.  Pass 1: falls of the lower void sides; pass 2: the edge pieces.
    sd_src = f"""
        movzx edi, byte ptr [ebp - 0x20]
        test  edi, edi
        je    o_end
        mov   eax, edi
        or    byte ptr [esi + 0x14], al
        sub   esp, 0x40
        call  o_pc
    o_pc:
        pop   eax
        sub   eax, PCLINK
        mov   dword ptr [ebp - 0x30], eax
        mov   ecx, dword ptr [esi + 4]
        mov   edx, dword ptr [ecx + 4]
        mov   dword ptr [ebp - 0x40], edx
        movsx edx, byte ptr [ecx + 0x10]
        mov   dword ptr [ebp - 0x38], edx
        movsx edx, byte ptr [ecx + 0x11]
        mov   dword ptr [ebp - 0x3c], edx
        xor   edx, edx
        cmp   byte ptr [ecx + 0x14], 0
        jne   o_fr
        mov   ecx, dword ptr [eax + {IAT_HSE_GETLVL:#x}]
        sub   ecx, {HSE_GETLVL_VA:#x}
        call  dword ptr [ecx + {HSE_TIMEGETTIME:#x}]
        xor   edx, edx
        mov   ecx, {FRAME_MS}
        div   ecx
        and   eax, {NF - 1}
        imul  edx, eax, {NL}
    o_fr:
        mov   dword ptr [ebp - 0x34], edx
        mov   eax, esi
        shr   eax, 8
        and   eax, 3
        cmp   eax, 3
        jne   o_r
        xor   eax, eax
    o_r:
        mov   dword ptr [ebp - 0x5c], eax
        mov   ebx, 2
    o_fdir:
        bt    edi, ebx
        jae   o_fnext
        mov   eax, dword ptr [ebp - 0x30]
        lea   edx, [eax + TBL]
        add   edx, dword ptr [edx + ebx*4 - 8]
        movzx ecx, byte ptr [edx]
        mov   dword ptr [ebp - 0x48], ecx
        inc   edx
        mov   dword ptr [ebp - 0x4c], edx
    o_slice:
        cmp   dword ptr [ebp - 0x48], 0
        je    o_fnext
        dec   dword ptr [ebp - 0x48]
        mov   edx, dword ptr [ebp - 0x4c]
        movzx eax, word ptr [edx]
        add   eax, dword ptr [ebp - 0x34]
        mov   dword ptr [ebp - 0x58], eax
        movzx ecx, byte ptr [edx + 2]
        mov   dword ptr [ebp - 0x50], ecx
        lea   eax, [edx + 3]
        mov   dword ptr [ebp - 0x54], eax
        lea   ecx, [ecx + ecx*2]
        add   eax, ecx
        mov   dword ptr [ebp - 0x4c], eax
    o_cond:
        cmp   dword ptr [ebp - 0x50], 0
        je    o_show
        dec   dword ptr [ebp - 0x50]
        mov   edx, dword ptr [ebp - 0x54]
        add   dword ptr [ebp - 0x54], 3
        call  o_test
        test  eax, eax
        jne   o_cond
        jmp   o_slice
    o_show:
        mov   dword ptr [ebp - 0x60], {NL}
    o_lvl:
        mov   edx, dword ptr [ebp - 0x58]
        call  o_draw
        inc   dword ptr [ebp - 0x58]
        dec   dword ptr [ebp - 0x60]
        jne   o_lvl
        jmp   o_slice
    o_fnext:
        inc   ebx
        cmp   ebx, 4
        jbe   o_fdir
        xor   ebx, ebx
    o_pdir:
        bt    edi, ebx
        jae   o_pnext
        cmp   ebx, 2
        jb    o_up
        cmp   ebx, 5
        jb    o_piece
    o_up:
        cmp   byte ptr [esi + ebx + 0x1a], {CLUMP:#x}
        je    o_pnext
    o_piece:
        lea   eax, [ebx + 1]
        add   eax, dword ptr [ebp - 0x5c]
        xor   edx, edx
        mov   ecx, {NVAR}
        div   ecx
        lea   eax, [ebx + ebx*2]
        lea   edx, [edx + eax + {PIECE_ID0:#x}]
        call  o_draw
    o_pnext:
        inc   ebx
        cmp   ebx, 6
        jb    o_pdir
    o_end:
        lea   esp, [ebp - 0x2c]
        pop   edi
        pop   esi
        pop   ebx
        mov   esp, ebp
        jmp   {SD_TAIL:#x}

    o_test:
        push  edx
        movsx eax, byte ptr [edx]
        movsx ecx, byte ptr [edx + 1]
        call  o_field
        pop   edx
        movzx edx, byte ptr [edx + 2]
        test  edx, edx
        jne   t_wet
        test  eax, eax
        je    t_ret
        jmp   {FVOID:#x}
    t_wet:
        xor   ecx, ecx
        test  eax, eax
        je    t_k
        movsx eax, byte ptr [eax + 0x14]
        test  eax, eax
        je    t_w
        cmp   eax, 6
        jne   t_k
    t_w:
        mov   ecx, 1
    t_k:
        xor   eax, eax
        cmp   edx, {WATER}
        sete  al
        cmp   eax, ecx
        sete  al
    t_ret:
        ret

    o_field:
        add   eax, dword ptr [ebp - 0x38]
        js    f_no
        mov   edx, dword ptr [ebp - 0x40]
        cmp   eax, dword ptr [edx + 0xc]
        jge   f_no
        shl   ecx, 4
        mov   edx, dword ptr [ebp - 0x3c]
        shl   edx, 5
        add   ecx, edx
        mov   edx, dword ptr [ebp - 0x38]
        and   edx, 1
        shl   edx, 4
        add   ecx, edx
        mov   edx, eax
        and   edx, 1
        shl   edx, 4
        sub   ecx, edx
        sar   ecx, 5
        js    f_no
        mov   edx, dword ptr [ebp - 0x40]
        cmp   ecx, dword ptr [edx + 0x10]
        jge   f_no
        mov   edx, eax
        mov   eax, dword ptr [ebp - 0x40]
        call  {GETFIELD:#x}
        ret
    f_no:
        xor   eax, eax
        ret

    o_draw:
        mov   eax, dword ptr [ebp - 0x1c]
        test  eax, eax
        je    d_ret
        push  edx
        call  {IMAGE_EXIST:#x}
        pop   edx
        test  al, al
        je    d_ret
        mov   eax, dword ptr [ebp - 0x1c]
        call  {IMAGELIB_GET:#x}
        test  eax, eax
        je    d_ret
        push  esi
        push  dword ptr [ebp + 8]
        mov   ecx, dword ptr [ebp - 0x10]
        sub   ecx, 0x20
        mov   edx, dword ptr [ebp - 0xc]
        sub   edx, 0x13
        mov   esi, dword ptr [eax]
        call  dword ptr [esi + 0x84]
        pop   esi
    d_ret:
        ret
    """
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    cw_blob, cw_n = showcw(art['cw_table'])
    sd_tbl_at = (SHOWCW + len(cw_blob) + 15) & ~15
    code = asm(sd_src.replace("PCLINK", "0").replace("TBL", hex(sd_tbl_at)), SD_OUT)
    for _ in range(3):                                   # settle the PC link
        pc = next(i.address for i in md.disasm(code, SD_OUT) if i.mnemonic == "pop" and i.op_str == "eax")
        code = asm(sd_src.replace("PCLINK", hex(pc)).replace("TBL", hex(sd_tbl_at)), SD_OUT)
    assert next(i.address for i in md.disasm(code, SD_OUT)
                if i.mnemonic == "pop" and i.op_str == "eax") == pc
    out.append(("sd_out", SD_OUT, code))
    out.append(("ut_cw", UT_CW, asm(f"""
        movsx ebp, al
        cmp   ebp, 0xb
        jne   c_twin
        cmp   edi, 0xa
        jne   c_twin
        mov   al, {CW_BRINK_ID0:#x}
        add   al, bl
        movzx edx, bl
        mov   byte ptr [esi + edx + 0x10], al
        mov   byte ptr [esp], 1
        jmp   {UT_TAIL:#x}
    c_twin:
        jmp   {TWIN:#x}
    """, UT_CW)))
    out.append(("showcw", SHOWCW, cw_blob))
    out.append(("sd_tbl", sd_tbl_at, art['sd_table']))
    order = ORDER + [("sd_tbl", sd_tbl_at)]
    for (n, va, b), (_n2, nxt) in zip(out, order[1:] + [(None, SLOT[1])]):
        assert va + len(b) <= nxt, "%s (%d B) runs into the next cave" % (n, len(b))
    check_code(out, {SHOWCW: cw_n})
    return out


def showcw(table):
    """build_skychasm_edges.py's CAVE S walk, for Cave Water falls into a Chasm: calls CAVE S (which
    calls THexagon.Show and hangs the curtains), then, if this hex is Chasm, draws every slice whose
    Cave Water hex is there and whose other listed hexes are Chasm."""
    tbl_at = SHOWCW_TBL
    pc_at = SHOWCW + 14
    src = f"""
        push ebp
        mov ebp, esp
        sub esp, 0x40
        push ebx
        push esi
        push edi
        call _pc
    _pc:
        pop edi
        add edi, {tbl_at - pc_at}
        mov ebx, eax
        mov dword ptr [ebp-4], edx
        mov dword ptr [ebp-8], ecx
        push dword ptr [ebp+8]
        mov eax, ebx
        mov edx, dword ptr [ebp-4]
        mov ecx, dword ptr [ebp-8]
        call 0x{CAVE_S:X}
        mov esi, dword ptr [ebx+4]
        movsx eax, byte ptr [esi+0x14]
        cmp eax, {CHASM}
        jne _out
        lea eax, [ebp-0xC]
        push eax
        lea ecx, [ebp-0x10]
        movsx edx, byte ptr [esi+0x11]
        movsx eax, byte ptr [esi+0x10]
        call 0x{HXTOHP:X}
        mov eax, dword ptr [ebp-0x10]
        sub eax, dword ptr [ebp-4]
        sub eax, 8
        mov dword ptr [ebp-0x14], eax
        mov eax, dword ptr [ebp-0xC]
        sub eax, dword ptr [ebp-8]
        mov dword ptr [ebp-0x18], eax
        mov eax, dword ptr [ebx+8]
        test eax, eax
        je _out
        mov eax, dword ptr [eax+0x34]
        test eax, eax
        je _out
        mov dword ptr [ebp-0x1C], eax
        mov eax, dword ptr [esi+4]
        mov dword ptr [ebp-0x20], eax
        movsx eax, byte ptr [esi+0x10]
        mov dword ptr [ebp-0x24], eax
    _group:
        mov cx, word ptr [edi]
        cmp cl, 0x7F
        je _out
        movzx eax, byte ptr [edi+2]
        mov dword ptr [ebp-0x28], eax
        add edi, 3
        call _ter
        cmp eax, {CAVEWATER}
        jne _skipgrp
    _slice:
        cmp dword ptr [ebp-0x28], 0
        je _group
        movzx eax, byte ptr [edi+2]
        mov dword ptr [ebp-0x30], eax
        lea eax, [edi+eax*2+3]
        mov dword ptr [ebp-0x38], eax
        lea esi, [edi+3]
    _vloop:
        cmp dword ptr [ebp-0x30], 0
        je _draw
        mov cx, word ptr [esi]
        call _ter
        cmp eax, {CHASM}
        jne _next
        add esi, 2
        dec dword ptr [ebp-0x30]
        jmp _vloop
    _draw:
        movzx edx, word ptr [edi]
        mov eax, dword ptr [ebp-0x1C]
        cmp edx, dword ptr [eax+0x44]
        jge _next
        call 0x{IMAGELIB_GET:X}
        test eax, eax
        je _next
        push dword ptr [ebp+8]
        mov edx, dword ptr [ebp-0x14]
        mov ecx, dword ptr [ebp-0x18]
        mov esi, dword ptr [eax]
        call dword ptr [esi+0x84]
    _next:
        mov edi, dword ptr [ebp-0x38]
        dec dword ptr [ebp-0x28]
        jmp _slice
    _skipgrp:
        mov ecx, dword ptr [ebp-0x28]
    _sk:
        test ecx, ecx
        je _group
        movzx eax, byte ptr [edi+2]
        lea edi, [edi+eax*2+3]
        dec ecx
        jmp _sk
    _out:
        lea esp, [ebp-0x4C]
        pop edi
        pop esi
        pop ebx
        mov esp, ebp
        pop ebp
        ret 4

    _ter:
        movsx eax, cl
        add eax, dword ptr [ebp-0x24]
        js _oob
        mov edx, dword ptr [ebp-0x20]
        cmp eax, dword ptr [edx+0xC]
        jge _oob
        movsx edx, ch
        shl edx, 4
        add edx, dword ptr [ebp-0xC]
        mov ecx, eax
        and ecx, 1
        shl ecx, 4
        sub edx, ecx
        sar edx, 5
        js _oob
        mov ecx, dword ptr [ebp-0x20]
        cmp edx, dword ptr [ecx+0x10]
        jge _oob
        mov ecx, edx
        mov edx, eax
        mov eax, dword ptr [ebp-0x20]
        call 0x{GETFIELD:X}
        movsx eax, byte ptr [eax+0x14]
        ret
    _oob:
        or eax, -1
        ret
    """
    code = asm(src, SHOWCW)
    assert code[14] == 0x5F, "PC fetch is not at SHOWCW+14"
    assert SHOWCW + len(code) <= tbl_at, "SHOWCW overruns its table"
    return code + b"\x00" * (tbl_at - SHOWCW - len(code)) + table, len(code)


def check_code(out, code_len):
    """every branch lands on an instruction of its own cave or on a known outside target"""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    outside = {GETFIELD, IMAGELIB_GET, IMAGE_EXIST, HXTOHP, W_NEXT, SD_RESUME, SD_TAIL, UT_TAIL,
               SHORE, TWIN, CAVE_S, FVOID}
    for n, va, b in out:
        if n == "sd_tbl":
            continue
        b = b[:code_len.get(va, len(b))]
        ins = list(md.disasm(b, va))
        assert sum(i.size for i in ins) == len(b), "%s: disassembly stops early" % n
        starts = {i.address for i in ins}
        for i in ins:
            if i.mnemonic == "call" or i.mnemonic.startswith("j"):
                try:
                    t = int(i.op_str, 16)
                except ValueError:
                    continue
                assert t in starts or t in outside, "%s %08X: branch to %08X" % (n, i.address, t)


def hooks():
    call = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
    return [
        (H_WUT, P.jmp_to(H_WUT, SHORE, 8), P.jmp_to(H_WUT, SHORE2, 8)),
        (H_SD, P.jmp_to(H_SD, WEDGE, 5), P.jmp_to(H_SD, SD_IN, 5)),
        (H_EPI, bytes.fromhex("5f5e5b8be5"), P.jmp_to(H_EPI, SD_OUT, 5)),
        (H_DDS, call(H_DDS, PASS2), call(H_DDS, LOS_DDS)),
        (H_UT, P.jmp_to(H_UT, TWIN, 5), P.jmp_to(H_UT, UT_CW, 5)),
        (VMT_SHOW, struct.pack("<I", CAVE_S), struct.pack("<I", SHOWCW)),
    ]


INTERIOR = [(H_WUT, H_WUT + 8, 0x5579AD98, 0x5579AEAC),
            (H_SD, H_SD + 5, 0x5579AFB4, 0x5579B54F),
            (H_EPI, H_EPI + 5, 0x5579AFB4, 0x5579B54F),
            (H_DDS, H_DDS + 5, 0x55778A66, 0x55778A8A),
            (H_UT, H_UT + 5, 0x5579A9E0, 0x5579AD98)]


# ================================================================= images
FILES = [("Waterhex.ILB", 'water'), ("IceHex.ILB", 'ice'), ("HEXTRANS.ILB", 'hextrans')]


def ilb_plan(art, undo):
    plan = []
    for fname, key in FILES:
        for half in (False, True):
            name = ("_" if half else "") + fname
            path = os.path.join(IMG, name)
            d = open(path, "rb").read()
            try:
                base = hf.ilb_strip(d, STRIP[key])
            except ValueError as e:
                sys.exit("ABORT: %s: %s" % (name, e))
            R0 = hf.read_records(base)
            clash = [r['id'] for r in R0['recs'] if r['id'] in STRIP[key]]
            if clash:
                sys.exit("ABORT: %s already uses ids %s" % (name, clash[:6]))
            if undo:
                plan.append((path, d, base))
                continue
            tpl = R0['recs'][-1]
            assert tpl['type'] in (17, 18), "%s: the template must be a shipped RLE image" % name
            want = {i: ((SK.halve(im) if half else im), pct) for i, (im, pct) in art[key].items()}
            label = "zsky_waterfall.BMP"
            items = [hf.image_record(tpl, i, label, want[i][0], tpl['tr']) if want[i][1] is None else
                     hf.alpha_record(tpl, i, label, want[i][0], want[i][1]) for i in sorted(want)]
            new = hf.ilb_append(base, items)
            R1 = hf.read_records(new)
            f = lambda r: {k: v for k, v in r.items() if k not in ('start', 'raw')}
            m1 = {r['id']: r for r in R1['recs']}
            for r in R0['recs']:
                assert f(m1[r['id']]) == f(r), "%s: shipped record %d changed" % (name, r['id'])
                a = base[R0['imgdir'] + r['offset']:][:r['size']]
                b = new[R1['imgdir'] + r['offset']:][:r['size']]
                assert a == b, "%s: shipped pixels %d changed" % (name, r['id'])
            assert set(m1) - set(r['id'] for r in R0['recs']) == set(want)
            mask = lambda i: bytes(v > 0 for v in i.getchannel("A").tobytes())
            for i, (im, pct) in want.items():
                r = m1[i]
                assert (r['type'], r.get('blend')) == ((22, pct) if pct else (r['type'], r.get('blend')))
                assert mask(hf.decode_image(new, r, R1['imgdir'])) == mask(im), \
                    "%s: image %d did not round-trip" % (name, i)
            plan.append((path, d, new))
    return plan


# ================================================================= preview
def scaled(im, pct):
    """an alpha layer as the engine blends it: the image's mask scaled to pct"""
    if pct is None or pct == 100:
        return im
    out = im.copy()
    out.putalpha(im.getchannel("A").point(lambda a: a * pct // 100))
    return out


def sd_slices(tbl):
    """decode SD_OUT's table -> {d: [(idbase, [(dx, dy, kind)])]}"""
    out = {}
    for e, d in enumerate(LOWER):
        o = struct.unpack_from("<I", tbl, 4 * e)[0]
        n, o = tbl[o], o + 1
        for _ in range(n):
            base, k = struct.unpack_from("<HB", tbl, o)
            conds = [struct.unpack_from("<bbB", tbl, o + 3 + 3 * j) for j in range(k)]
            out.setdefault(d, []).append((base, [(a * 32, b * 16, c) for a, b, c in conds]))
            o += 3 + 3 * k
    return out


def cw_slices(table):
    out, o = [], 0
    while table[o] != 0x7F:
        lx, ly, n = struct.unpack_from("<bbB", table, o)
        o += 3
        for _ in range(n):
            iid, k = struct.unpack_from("<HB", table, o)
            need = [struct.unpack_from("<bb", table, o + 3 + 2 * j) for j in range(k)]
            out.append(((lx * 32, ly * 16), iid, [(a * 32, b * 16) for a, b in need]))
            o += 3 + 2 * k
    return out


def render(M, art, libs, tiles, skart, frame=0, margin=40, clumps=()):
    """the static scene as live plus this script's Cave Water pieces and falls, then the water pass as
    patched: vanilla pieces for land sides, then for the void sides the fall slices whose conditions
    hold, then the edge pieces (none toward a clump above; `clumps`: Sky hexes holding one, whose
    decor this preview does not draw)"""
    ht, wl, il = libs
    VO = SK.VOIDS
    cw = cw_slices(art['cw_table'])

    def rule(O, N, d, r):
        if O == CHASM and N == CAVEWATER:
            return (CW_BRINK_ID0 + d, True)
        return SK.new_rule(O, N, d, r)

    def after(T, hx, hy):
        if T(hx, hy) not in VO:
            return []
        qx, qy = hf.origin(hx, hy)
        ter = lambda o: T(*hf.px2hex(qx + o[0], qy + o[1]))
        out = []
        for s in skart['slices']:                       # build_skychasm_edges.py's curtains
            if ter(s['land']) in SK.CLIFFLAND and all(ter(v) in VO for v in s['void']):
                lx, ly = hf.px2hex(qx + s['land'][0], qy + s['land'][1])
                im = s['imgs'].get((1 if T(hx, hy) == CHASM else 0, (2 * lx + ly) % SK.VARIANTS))
                if im is not None:
                    out.append((im, 0, 0))
        if T(hx, hy) == CHASM:                          # SHOWCW
            for land, iid, need in cw:
                if ter(land) == CAVEWATER and all(ter(v) == CHASM for v in need):
                    out.append((scaled(*art['hextrans'][iid]), 0, 0))
        return out
    img = hf.render(M, ht, wl, il, tiles, rule=rule, after_hex=after, margin=margin,
                    shore_base=lambda N: 0x10000)
    T = lambda hx, hy: M.get((hx, hy), -1)

    def blit(im, x, y):
        if im is not None:
            img.paste(im, (x + margin, y + margin), im)
    sl = sd_slices(art['sd_table'])
    key = lambda k: (hf.origin(*k)[1], hf.origin(*k)[0])
    for hx, hy in sorted([k for k in M if M[k] in (0, 6)], key=key):
        t = M[(hx, hy)]
        x, y = hf.origin(hx, hy)
        lib, imgs = (wl, art['water']) if t == 0 else (il, art['ice'])
        m, base, void = 0, {}, set()
        for d in range(1, 7):
            N = T(*hf.neighbour(hx, hy, d))
            if N < 0 or N in (0, 6) or N == 15:
                continue
            if N in VO:
                void.add(d)
                continue
            m |= 1 << (d - 1)
            base[d] = 0x28 if N == 3 else 0x50 if N == 5 else 0
        r = hf._h('rr', hx, hy) % 4                    # stands in for the address bits
        r = 0 if r == 3 else r
        for k, dy in hf.shore_pieces(m, r):
            blit(lib.get(base[hf.PIECE_BASEDIR[k]] + k), x - 19, y - 32 + dy)

        def holds(ox, oy, kind):
            N = T(*hf.px2hex(x + ox, y + oy))
            return N in VO if kind == VOID else (N in (0, 6)) == (kind == WATER)
        f = frame if t == 0 else 0
        for d in sorted(void & set(LOWER)):
            for idb, conds in sl[d]:
                if all(holds(*c) for c in conds):
                    for li in range(NL):
                        e = imgs.get(idb + f * NL + li)
                        if e:
                            blit(scaled(*e), x - 19, y - 32)
        for d in sorted(void):
            if d not in LOWER and hf.neighbour(hx, hy, d) in clumps:
                continue
            blit(imgs[PIECE_ID0 + (d - 1) * NVAR + (r + d) % NVAR][0], x - 19, y - 32)
    return img


def scenes():
    S = SKY

    def rivers(void):
        M = {(hx, hy): void for hx in range(22) for hy in range(16)}
        for hy in range(1, 14):
            for hx in (1, 2, 3, 17, 18, 19):
                M[(hx, hy)] = 3                         # two snow islands
        for hx in range(4, 17):
            for hy in (2, 3, 4):
                M[(hx, hy)] = 0                         # a Water river 3 hexes wide
            for hy in (8, 9):
                M[(hx, hy)] = 6                         # an Ice river 2 wide
            M[(hx, 12)] = 0                             # a one-hex Water channel
        for k in [(9, 5), (10, 5), (9, 6)]:
            M[k] = 1                                    # a grass spit
        return M
    B = {(hx, hy): S for hx in range(20) for hy in range(16)}   # a lake as on the Firmament
    for hx in range(4, 16):
        for hy in range(0, 7):
            B[(hx, hy)] = 0
    for hx in range(4, 9):
        for hy in range(7, 15):
            B[(hx, hy)] = 0
    for k, n in zip(range(9, 16), range(7, 0, -1)):
        for hy in range(7, 7 + n // 2):
            B[(k, hy)] = 0
    for k in [(11, 3), (12, 3), (11, 4)]:
        B[k] = S                                        # a hole in the lake
    C = {(hx, hy): (SKY if hy < 8 else CHASM) for hx in range(16) for hy in range(16)}
    for hy in range(16):
        for hx in (1, 2, 13, 14):
            C[(hx, hy)] = 1 if hy < 8 else 0xC
    for hx in range(3, 13):
        C[(hx, 2)] = C[(hx, 3)] = CAVEWATER             # Cave Water across Sky (top) and Chasm
        C[(hx, 10)] = C[(hx, 11)] = CAVEWATER
    return dict(rivers_sky=rivers(S), rivers_chasm=rivers(CHASM), lake=B, cave_water=C)


def gif(frames, path, ms):
    """frames -> an animated GIF on one shared palette"""
    from PIL import Image
    pal = frames[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=False)


def preview(out_dir, art):
    os.makedirs(out_dir, exist_ok=True)
    libs = (hf.Lib(SK.HEXTRANS), hf.Lib(SK.WATERHEX), hf.Lib(SK.ICEHEX))
    skart, tiles = SK.build_art()
    tiles[SKY] = tiles[SKY][:8]
    for lib, k in zip(libs, ('hextrans', 'water', 'ice')):
        lib.cache.update(skart[k])
        lib.recs.update({i: True for i in skart[k]})
    libs[0].cache.update({i: im for i, (im, pct) in art['hextrans'].items() if pct is None})
    libs[0].recs.update({i: True for i, (im, pct) in art['hextrans'].items() if pct is None})
    names = []
    for name, M in scenes().items():
        if name == "cave_water":
            render(M, art, libs, tiles, skart).save(os.path.join(out_dir, name + ".png"))
            names.append(name + ".png")
            continue
        frames = [render(M, art, libs, tiles, skart, f).convert("RGB") for f in range(NF)]
        frames[0].save(os.path.join(out_dir, name + ".png"))
        gif(frames, os.path.join(out_dir, name + ".gif"), FRAME_MS)
        names += [name + ".png", name + ".gif"]
    print("preview -> %s: %s" % (out_dir, ", ".join(names)))


# ================================================================= main
def main():
    argv = sys.argv[1:]
    out_dir = None
    if "--preview" in argv:
        k = argv.index("--preview")
        out_dir = argv[k + 1]
        del argv[k:k + 2]
    apply_, undo = "--apply" in argv, "--undo" in argv
    art = build_art()
    cv = caves(art)
    hk = hooks()
    n = lambda k, alpha: sum(1 for _im, pct in art[k].values() if (pct is not None) == alpha)
    print("art: Waterhex %d pieces + %d fall layers, IceHex %d + %d, HEXTRANS %d + %d; %d fall slices; "
          "SD table %d B, Cave Water table %d B; colours %s"
          % (n('water', False), n('water', True), n('ice', False), n('ice', True), n('hextrans', False),
             n('hextrans', True), art['nslices'], len(art['sd_table']), len(art['cw_table']),
             {k: v for k, v in art['colours'].items() if k != 'tex'}))
    if out_dir:
        preview(out_dir, art)
    plan = ilb_plan(art, undo)
    for path, old, new in plan:
        print("  %-15s %s" % (os.path.basename(path), "current" if old == new else
                               "%d -> %d B" % (len(old), len(new))))
    title = "build_sky_waterfalls (AoWEPACK.dpl)"
    if undo:
        run(title, hk, cv, SLOT, INTERIOR, argv, reloc_ok=(VMT_SHOW,))
    if (apply_ or undo) and any(old != new for _p, old, new in plan):
        kill_aow()
        for path, old, new in plan:
            if old != new:
                open(path, "wb").write(new)
                assert open(path, "rb").read() == new
                print("    %s %s" % ("RESTORED" if undo else "WRITTEN", os.path.basename(path)))
    if not undo:
        run(title, hk, cv, SLOT, INTERIOR, argv, reloc_ok=(VMT_SHOW,))


if __name__ == "__main__":
    main()
