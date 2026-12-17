#!/usr/bin/env python
r"""
build_sand_storm_haze.py -- Sand Storm's look in manual combat: while the storm blows, a sandy haze
drifts across the battlefield (owner's pick 2026-11-19, "Lasting dust overlay").  AoWTCPCK only;
display only.  The storm: build_sand_storm_tc.py (manual combat), build_sand_storm.py (AoWEPACK).

HOOK  0x0041BFE4  TAoWCombatMap.DrawDynamicScene after the scene and the fog (`mov eax,[ebp-4] /
  cmp byte [eax+0xCA],0`, 10 B; the target of the fog test's `je` and the return address of
  build_tactical_los.py's drawfog call at 0x0041BFDF) -> jmp cave_hook: the haze, then the two
  instructions replayed and on to the grid test's `je` 0x0041BFEE.  So the haze lies over the
  ground, every unit, wall and effect and the fog, and under the grid, the move route and the
  selection rectangle.  [ebp-4] = the combat map, [ebp-8] = the locked surface descriptor
  (+0x0C pitch, +0x10..+0x1C the clip rectangle, +0x20 the pixels, +0x28 the format;
  build_wotw_anim.py's reading of it).
WHEN  [map+0xE4] is the battle (TTacticalCombat); its block (build_sand_storm_tc.py: size >= 0x60)
  has the storm byte +0x50 set.  The first frame drawn stores the map's frame counter [map+0x40]
  (30 a second) + 1 in the block's +0x58, and e = frames since then picks a strength 0..SMAX from
  the envelope (owner 2026-11-19: "less intense and more intermittent after the initial cast"):
  the cast's burst rises over FADE_IN frames (while the cast's 100-frame effect runs), holds to
  HOLD and dies away by DIE; then GUSTS repeat every LOOP frames, each a (4u(1-u))^2 bell, with
  clear spells between them.  Strength 0 draws nothing (no pixel is touched that frame).
EACH FRAME  every pixel of the clip rectangle is blended towards sand (214, 180, 120) by a = LUT[n]
  / 32, n = T1[((Y >> S1Y) + d1y) & 127][((X >> S1X) + d1x) & 127] + T2[((Y >> S2) + d2y) & 127]
  [((X >> S2) + d2x) & 127], X = x + sx, Y = y + sy: T1 horizontal streaks at half x resolution,
  T2 billows at quarter resolution, both 128 x 128 tileable value noise; sx, sy = the map's
  scroll ([map+0x80], [map+0x84]) so the haze sits on the battlefield; d = -(t V >> 4), t the
  frame counter, so it drifts (the wind blows left to right).
  LUT: a = 32 (A0 + A1 smoothstep(LO, HI, n/510)) scaled by strength / SMAX, so at full strength
  6 % to 50 % sand, patchy; the gusts reach 53 % to 80 % of that.  RGB565 or RGB555 (anything else draws nothing), blended as (e (32 - a) + C a) >> 5 on
  the expanded pixel e = (p | p << 16) & M: every field keeps its gap, so the 32-bit sum is exact.
Display only: nothing here changes game state or draws a random number; the tiles come from a fixed
integer hash at build time.  ⚠ Cost: about 30 instructions a pixel on every frame the haze shows.
Slot 0x00453000-0x0045BFFF, exclusive (code, then the two 16 KB tiles, the 511-byte LUT and the
615-byte envelope).  PIC.
Surgical --undo.  Coupling: build_sand_storm_tc.py's block (+0x50, +0x58); without it the size
test fails and nothing is drawn.

    python build_scripts/build_sand_storm_haze.py            dry run + state
    python build_scripts/build_sand_storm_haze.py --apply
    python build_scripts/build_sand_storm_haze.py --undo
    python build_scripts/build_sand_storm_haze.py --dis
    python build_scripts/build_sand_storm_haze.py --preview <out.gif>   the same maths, off-line
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run
from piccave import pic

SLOT = (0x00453000, 0x0045C000)
HOOK, HOOK_VAN, RESUME = 0x0041BFE4, bytes.fromhex("8b45fc80b8ca00000000"), 0x0041BFEE
SIZE_NEW, STORM, START = 0x60, 0x50, 0x58
FMT565, FMT555 = 0x56509310, 0x55509310
M565, M555 = 0x07E0F81F, 0x03E07C1F
COLOUR = (214, 180, 120)
SMAX = 60                                   # the strength envelope's full scale
FADE_IN, HOLD, DIE = 60, 150, 270           # frames after the first: up 2 s, full until 5 s, gone at 9 s
LOOP = 960                                  # then gusts, repeating every 32 s
GUSTS = [(90, 120, 42), (330, 75, 32), (480, 150, 48), (760, 90, 36)]   # (start, length, peak of SMAX) in LOOP
A0, A1, LO, HI = 0.06, 0.44, 0.35, 0.90     # base opacity, its swing, the smoothstep band
S1X, S1Y, S2 = 1, 0, 2                      # streaks at half x resolution, billows at quarter
V1X, V1Y, V2X, V2Y = 24, 2, 4, -1           # drift in 1/16 of a layer's texel a frame
TILE = 128


def expand(p, m):
    return (p | (p << 16)) & m


def colour(fmt):
    r, g, b = COLOUR
    return ((r >> 3) << 11 | (g >> 2) << 5 | b >> 3) if fmt == 565 else ((r >> 3) << 10 | (g >> 3) << 5 | b >> 3)


def _hash(x, y, salt):
    h = (x * 374761393 + y * 668265263 + salt * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) & 0xFFFF


def _smooth(t):
    return t * t * (3 - 2 * t)


def value_noise(cx, cy, salt):
    """A TILE x TILE tileable value noise of cx x cy cells, 0.0..1.0."""
    out = []
    cw, ch = TILE / cx, TILE / cy
    for y in range(TILE):
        gy, fy = divmod(y / ch, 1)
        gy = int(gy)
        wy = _smooth(fy)
        row = []
        for x in range(TILE):
            gx, fx = divmod(x / cw, 1)
            gx = int(gx)
            wx = _smooth(fx)
            v = [[_hash((gx + i) % cx, (gy + j) % cy, salt) / 65535 for i in (0, 1)] for j in (0, 1)]
            top = v[0][0] + (v[0][1] - v[0][0]) * wx
            bot = v[1][0] + (v[1][1] - v[1][0]) * wx
            row.append(top + (bot - top) * wy)
        out.append(row)
    return out


def tiles():
    def mix(octaves):
        grids = [(value_noise(cx, cy, s), w) for cx, cy, s, w in octaves]
        flat = [sum(g[y][x] * w for g, w in grids) for y in range(TILE) for x in range(TILE)]
        lo, hi = min(flat), max(flat)
        return bytes(int(round(255 * (v - lo) / (hi - lo))) for v in flat)
    t1 = mix([(2, 16, 11, 0.55), (4, 32, 12, 0.3), (8, 64, 13, 0.15)])   # streaks: 128 x 8 px cells on screen
    t2 = mix([(2, 2, 21, 0.5), (4, 4, 22, 0.3), (8, 8, 23, 0.2)])        # billows: 256 px cells on screen
    return t1, t2


def base_lut():
    out = bytearray()
    for n in range(511):
        d = n / 510
        s = 0.0 if d <= LO else 1.0 if d >= HI else _smooth((d - LO) / (HI - LO))
        out.append(min(32, int(round(32 * (A0 + A1 * s)))))
    return bytes(out)


def envelope():
    """Strength 0..SMAX, one byte per two frames: DIE frames of the cast's burst, then LOOP of gusts."""
    def burst(e):
        if e < FADE_IN:
            return SMAX * e / FADE_IN
        if e < HOLD:
            return SMAX
        return SMAX * (1 - _smooth((e - HOLD) / (DIE - HOLD)))
    def gust(e):
        for start, length, peak in GUSTS:
            if start <= e < start + length:
                u = (e - start) / length
                return peak * (4 * u * (1 - u)) ** 2
        return 0
    return bytes(int(round(burst(e))) for e in range(0, DIE, 2)) + bytes(int(round(gust(e))) for e in range(0, LOOP, 2))


def strength(env, e):
    """The cave's lookup: e = frames since the first drawn frame (negative after a counter wrap)."""
    if 0 <= e < DIE:
        return env[e >> 1]
    e = max(e, DIE)
    return env[DIE // 2 + ((e - DIE) >> 1) % (LOOP // 2)]


TABLES = []


def tables():
    if not TABLES:
        t1, t2 = tiles()
        TABLES.extend([t1, t2, base_lut(), envelope()])
    return TABLES


def c_haze(va):
    t1, t2, lut, env = tables()
    tail = t1 + t2 + lut + env
    ec565, ec555 = expand(colour(565), M565), expand(colour(555), M555)
    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x300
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
        cmp  byte ptr [eax + {STORM:#x}], 0
        je   h_done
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
        mov  ecx, dword ptr [ebp - 0xc]
        mov  edx, dword ptr [ecx + {START:#x}]
        test edx, edx
        jne  h_have
        lea  edx, [eax + 1]
        mov  dword ptr [ecx + {START:#x}], edx
    h_have:
        inc  eax
        sub  eax, edx
        js   h_wrap
        cmp  eax, {DIE}
        jae  h_loop
        shr  eax, 1
        movzx eax, byte ptr [ebx + eax + {{ENV}}]
        jmp  h_s
    h_wrap:
        mov  eax, {DIE}
    h_loop:
        sub  eax, {DIE}
        shr  eax, 1
        xor  edx, edx
        mov  ecx, {LOOP // 2}
        div  ecx
        lea  eax, [edx + {DIE // 2}]
        movzx eax, byte ptr [ebx + eax + {{ENV}}]
    h_s:
        test eax, eax
        je   h_done
        mov  dword ptr [ebp - 0x34], eax
        xor  ecx, ecx
    h_lut:
        movzx eax, byte ptr [ebx + ecx + {{LUT}}]
        imul eax, dword ptr [ebp - 0x34]
        add  eax, {SMAX // 2}
        xor  edx, edx
        mov  edi, {SMAX}
        div  edi
        mov  byte ptr [ebp + ecx - 0x300], al
        inc  ecx
        cmp  ecx, 511
        jb   h_lut
        xor  ecx, ecx
    h_ca:
        mov  eax, dword ptr [ebp - 0x14]
        imul eax, ecx
        mov  dword ptr [ebp + ecx*4 - 0xf0], eax
        inc  ecx
        cmp  ecx, 32
        jbe  h_ca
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
        mov  ecx, dword ptr [ebp - 0x24]
    h_row:
        cmp  ecx, dword ptr [ebp - 0x2c]
        jge  h_done
        mov  dword ptr [ebp - 0x50], ecx
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x4c]
        sar  eax, {S1Y}
        add  eax, dword ptr [ebp - 0x3c]
        and  eax, 127
        shl  eax, 7
        mov  dword ptr [ebp - 0x54], eax
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x4c]
        sar  eax, {S2}
        add  eax, dword ptr [ebp - 0x44]
        and  eax, 127
        shl  eax, 7
        mov  dword ptr [ebp - 0x58], eax
        mov  esi, ecx
        imul esi, dword ptr [ebp - 0x18]
        add  esi, dword ptr [ebp - 0x1c]
        mov  eax, dword ptr [ebp - 0x20]
        lea  esi, [esi + eax*2]
        mov  ecx, eax
    h_px:
        cmp  ecx, dword ptr [ebp - 0x28]
        jge  h_rownext
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x48]
        sar  eax, {S1X}
        add  eax, dword ptr [ebp - 0x38]
        and  eax, 127
        add  eax, dword ptr [ebp - 0x54]
        movzx edx, byte ptr [ebx + eax + {{T1}}]
        mov  eax, ecx
        add  eax, dword ptr [ebp - 0x48]
        sar  eax, {S2}
        add  eax, dword ptr [ebp - 0x40]
        and  eax, 127
        add  eax, dword ptr [ebp - 0x58]
        movzx eax, byte ptr [ebx + eax + {{T2}}]
        add  edx, eax
        movzx edx, byte ptr [ebp + edx - 0x300]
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
        add  edi, dword ptr [ebp + edx*4 - 0xf0]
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
    h_done:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """
    return pic(src, va, "ebx", {"T1": ("TAIL", 0), "T2": ("TAIL", len(t1)), "LUT": ("TAIL", len(t1) + len(t2)),
                                "ENV": ("TAIL", len(t1) + len(t2) + len(lut))}, tail)


def c_hook(va, haze):
    return asm(f"""
        pushad
        mov  eax, dword ptr [ebp - 4]
        mov  edx, dword ptr [ebp - 8]
        call {haze:#x}
        popad
        mov  eax, dword ptr [ebp - 4]
        cmp  byte ptr [eax + 0xca], 0
        jmp  {RESUME:#x}
    """, va)


def layout():
    hook_va = SLOT[0]
    haze_va = SLOT[0] + 0x40
    hook = c_hook(hook_va, haze_va)
    assert len(hook) <= 0x40
    haze = c_haze(haze_va)
    return [("cave_hook", hook_va, hook), ("cave_haze", haze_va, haze)], hook_va


def preview(path, seconds=40, step=8):
    """The cave's integer maths over a mock battlefield, as an animated GIF: `seconds` of battle from
    the cast, one GIF frame per `step` game frames (4x speed at 66 ms), a strength bar along the foot."""
    from PIL import Image, ImageDraw
    t1, t2, lut0, env = tables()
    W, H = 480, 300
    base = Image.new("RGB", (W, H), (78, 104, 52))
    dr = ImageDraw.Draw(base)
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            h = _hash(x, y, 5) & 31
            dr.rectangle([x, y, x + 1, y + 1], fill=(70 + h, 96 + h, 46 + h // 2))
    for hx in range(0, 16):
        for hy in range(0, 10):
            cx, cy = hx * 32 + 24, hy * 32 + (hx & 1) * 16 + 16
            pts = [(cx - 16, cy), (cx - 8, cy - 14), (cx + 8, cy - 14), (cx + 16, cy), (cx + 8, cy + 14), (cx - 8, cy + 14)]
            dr.line(pts + [pts[0]], fill=(60, 82, 40))
    for (ux, uy, c) in ((130, 110, (40, 40, 140)), (170, 160, (40, 40, 140)), (320, 120, (150, 30, 30)), (350, 180, (150, 30, 30)), (240, 230, (90, 70, 40))):
        dr.ellipse([ux - 12, uy - 22, ux + 12, uy + 14], fill=c)
        dr.ellipse([ux - 7, uy - 32, ux + 7, uy - 18], fill=(220, 190, 160))
    src = list(base.getdata())
    C = expand(colour(565), M565)
    t0 = 1000
    out_frames = []
    for e in range(0, seconds * 30, step):
        t = t0 + e
        s = strength(env, e)
        lut = [(v * s + SMAX // 2) // SMAX for v in lut0]
        sx, sy = 37, 11
        d1x, d1y = -((t * V1X) >> 4), -((t * V1Y) >> 4)
        d2x, d2y = -((t * V2X) >> 4), -((t * V2Y) >> 4)
        img = list(src)
        if s:
            for y in range(H):
                r1 = ((((y + sy) >> S1Y) + d1y) & 127) << 7
                r2 = ((((y + sy) >> S2) + d2y) & 127) << 7
                for x in range(W):
                    a = lut[t1[r1 + ((((x + sx) >> S1X) + d1x) & 127)] + t2[r2 + ((((x + sx) >> S2) + d2x) & 127)]]
                    if a:
                        r, g, b = src[y * W + x]
                        p = (r >> 3) << 11 | (g >> 2) << 5 | b >> 3
                        q = expand(p, M565)
                        q = ((q * (32 - a) + C * a) >> 5) & M565
                        p = (q | (q >> 16)) & 0xFFFF
                        img[y * W + x] = ((p >> 11) << 3, ((p >> 5) & 63) << 2, (p & 31) << 3)
        im = Image.new("RGB", (W, H + 14), (20, 20, 20))
        frame = Image.new("RGB", (W, H)); frame.putdata(img); im.paste(frame, (0, 0))
        d2 = ImageDraw.Draw(im)
        d2.rectangle([4, H + 4, 4 + int((W - 8) * s / SMAX), H + 10], fill=(214, 180, 120))
        d2.text((W - 60, H + 1), "%4.1f s" % (e / 30), fill=(200, 200, 200))
        out_frames.append(im)
    out_frames[0].save(path, save_all=True, append_images=out_frames[1:], duration=66, loop=0)
    print("wrote %s (%d frames, %d s of battle at 4x)" % (path, len(out_frames), seconds))


def main():
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1])
        return
    d = open(P.TARGET, "rb").read()
    if P.relocs_in(d, HOOK, HOOK + len(HOOK_VAN)):
        sys.exit("ABORT: a .reloc entry under the hook")
    blobs, hook_va = layout()
    hooks = [(HOOK, HOOK_VAN, jmp_to(HOOK, hook_va, len(HOOK_VAN)))]
    print("  cave_haze %d B (code + tiles + LUT)" % len(blobs[1][2]))
    run("build_sand_storm_haze -- Sand Storm's haze (AoWTCPCK)", hooks, blobs, SLOT,
        [(HOOK, HOOK + len(HOOK_VAN), 0x0041BFB8, 0x0041C03E)])


if __name__ == "__main__":
    main()
