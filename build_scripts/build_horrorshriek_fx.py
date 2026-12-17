#!/usr/bin/env python3
r"""
build_horrorshriek_fx.py -- Images\TCombat\Objects\Shriek.ILB, Horror Shriek's cone art
(build_horrorshriek_pfs.py, Ability.pfs key 218, tag 8).  A new file; no vanilla library is touched.
Owner's look, 2026-12-13: "a sonic wave graphic (can be very understated and mostly transparent,
maybe it would just be a rippling visual distortion)".

    python build_scripts/build_horrorshriek_fx.py                 state (absent / current / STALE)
    python build_scripts/build_horrorshriek_fx.py --apply         write it
    python build_scripts/build_horrorshriek_fx.py --undo          delete it (refused while the record uses it)
    python build_scripts/build_horrorshriek_fx.py --preview DIR   the frames over battle hexes, PNG + GIF

HOW IT SHOWS  As the five breaths' art: the landing effect 0x31012 plays the record's one sequence
  (mode 4, frames 0-7, offset -32 / -33) on every hex of the cone.  Black Breath's is BOLTS.ILB
  80-87, a dark puff at 20 % multiply; Fire, Cold, Gas and Holy are 25-35 % additive puffs.

FRAMES  ids 0-7, 64 x 64, centred on (32, 33) like the breaths' puffs.  On each hex a ripple
  spreads from the centre: a ring from radius 6 to 34 px over the 8 frames, flattened to 0.72 high
  (the battle hexes are 48 x 32), and a second ring 2 frames behind it at 0.55 strength.  The
  strength rises in frame 1 and fades to 0.11 by frame 7.  Each ring is a pale crest with a
  darker trough just inside it, so the ground looks bent rather than painted; the rings wobble
  and vary in strength around the circle.  Nothing else is drawn: every pixel off a ring is clear.
  Each frame is a composite of two Sprite16 layers (raw RGB565 of the clip rectangle, key 0xF81F,
  blend 100), the layout build_map_clouds_art.py writes:
    layer 1  draw mode 0x402 (bmShadow, multiply): the trough, at most 36 % darker, a little warm
    layer 2  draw mode 0x302 (bmIntensity, additive): the crest, at most +72, a little cool
Deterministic: no randomness.  The pixels come from math.exp / sin / cos; another libm may round
a pixel differently, and the state then reads STALE until --apply rewrites it.

WRITING  A new file is created; a STALE one is replaced whole, by rename (write_atomic), so a running
  game keeps the library it loaded.

COUPLINGS  build_horrorshriek_pfs.py points key 218 at this file and refuses --apply while it is
  missing; this script's --undo refuses while the record points here.  Undo the record first.

UNPROVEN  The look was judged on --preview renders, which model the two draw modes as plain
  multiply and add; no breath has been seen drawing a composite (AoWx's storm clouds are composites
  drawn through the same image-library code).
"""
import math, os, struct, sys, importlib.util

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
assert os.path.isdir(os.path.join(GAME, "Release")), "GAME does not hold Release/: %s" % GAME
OBJ = os.path.join(GAME, "Images", "TCombat", "Objects")
OUT = os.path.join(OBJ, "Shriek.ILB")
LIB = b"TCOMBAT\\OBJECTS\\SHRIEK.ILB"           # the name Ability.pfs tag 8 carries (Images\ relative)
TOOLS = os.path.join(HERE, "..", "re_tools")

W = H = 64
CX, CY = 32.0, 33.0
N = 8
IDS = list(range(N))
SS = 4                                          # 4 x 4 samples a pixel
FLAT = 0.72
R0, STEP, LAG, ECHO = 6.0, 4.0, 2, 0.55
SIG_CREST, SIG_TROUGH, GAP = 1.35, 1.9, 2.7
ENV = (0.70, 1.0, 0.95, 0.82, 0.64, 0.45, 0.27, 0.11)
CREST, CREST_RGB = 72.0, (0.90, 0.95, 1.0)
DARK, DARK_RGB = 0.36, (1.0, 1.0, 0.88)
MUL, ADD, BLEND, PIXFMT, KEY = 0x402, 0x302, 100, 0x56509310, 0xF81F


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ripple(k):
    """frame k -> (crest, trough) strengths, H rows of W floats in 0..1"""
    rings = [(R0 + STEP * k, ENV[k], 0.0)]
    if k >= LAG:
        rings.append((R0 + STEP * (k - LAG), ECHO * ENV[k], 1.7))
    crest = [[0.0] * W for _ in range(H)]
    trough = [[0.0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            a = m = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    px = x + (sx + 0.5) / SS - CX
                    py = (y + (sy + 0.5) / SS - CY) / FLAT
                    rr, th = math.hypot(px, py), math.atan2(py, px)
                    for r0, e, ph in rings:
                        f = min(1.0, r0 / 24.0)
                        wob = f * (0.55 * math.sin(2 * th + 0.8 * k + ph) + 0.35 * math.sin(3 * th - 1.1 * k + ph))
                        mod = 0.78 + 0.22 * math.sin(2 * th + 1.7 * k + 2 * ph) * math.cos(th - 0.6 * k)
                        dd = rr - (r0 + wob)
                        a += e * mod * math.exp(-(dd / SIG_CREST) ** 2)
                        m += e * mod * math.exp(-((dd + GAP) / SIG_TROUGH) ** 2)
            crest[y][x] = min(1.0, a / (SS * SS))
            trough[y][x] = min(1.0, m / (SS * SS))
    return crest, trough


def p565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def layers(k):
    """frame k -> (multiply, additive) as H rows of W RGB565 values; 0xFFFF / 0 change nothing"""
    crest, trough = ripple(k)
    mul = [[p565(*(int(255 * (1 - DARK * trough[y][x] * c) + 0.5) for c in DARK_RGB)) for x in range(W)]
           for y in range(H)]
    add = [[p565(*(int(CREST * crest[y][x] * c + 0.5) for c in CREST_RGB)) for x in range(W)]
           for y in range(H)]
    return mul, add


def layer(v, clear, dm, name):
    pts = [(x, y) for y in range(H) for x in range(W) if v[y][x] != clear]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts) + 1
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts) + 1
    rows = [[KEY if v[y][x] == clear else v[y][x] for x in range(x0, x1)] for y in range(y0, y1)]
    if sum(r.count(KEY) for r in rows) != sum(1 for y in range(y0, y1) for x in range(x0, x1) if v[y][x] == clear):
        sys.exit("ABORT: a drawn pixel encodes as the key")
    px = b"".join(struct.pack("<%dH" % len(r), *r) for r in rows)
    return dict(name=name, dm=dm, clip=(x1 - x0, y1 - y0, x0, y0), px=px)


def frames():
    out = []
    for k in IDS:
        mul, add = layers(k)
        name = "Shriek%02d.bmp" % k
        out.append((k, [layer(mul, 0xFFFF, MUL, name), layer(add, 0, ADD, name)]))
    return out


def serialise(recs):
    """build_map_clouds_art.serialise's layout: id, 256, per layer a Sprite16 entry, then 0, -1"""
    dirb, data = bytearray(), bytearray()
    for iid, ls in recs:
        dirb += struct.pack("<ii", iid, 256)
        for L in ls:
            cw, ch, cx, cy = L["clip"]
            nm = L["name"].encode("latin1")
            dirb += struct.pack("<iBi", 22, 3, len(nm)) + nm
            dirb += struct.pack("<5i", W, H, 0, 0, 0) + b"\x01"
            dirb += struct.pack("<4i", len(L["px"]), len(data), W, H)
            dirb += struct.pack("<8i", L["dm"], BLEND, PIXFMT, cw, ch, cx, cy, KEY)
            data += L["px"]
        dirb += struct.pack("<ii", 0, -1)
    dirb += struct.pack("<i", -1)
    imgdir = 28 + len(dirb)
    hdr = b"\x04ILB" + struct.pack("<IfIIII", 0x40F000, 4.0, 24, imgdir, imgdir + len(data), 0)
    return hdr + bytes(dirb) + bytes(data)


def build():
    recs = frames()
    out = serialise(recs)
    mc = _load(os.path.join(HERE, "build_map_clouds_art.py"), "_mc")
    back = mc.parse(out)                         # an independent walk of the directory
    assert [r["id"] for r in back] == IDS and all(r["comp"] and len(r["layers"]) == 2 for r in back)
    for r, (_iid, ls) in zip(back, recs):
        for a, b in zip(r["layers"], ls):
            assert (a["dm"], a["blend"], a["key"], a["clip"], a["px"]) == (b["dm"], BLEND, KEY, b["clip"], b["px"])
    return out, recs


def record_uses_it():
    """True when Ability.pfs key 218's tag 8 names this library"""
    pfs = _load(os.path.join(HERE, "build_horrorshriek_pfs.py"), "_hsp")
    C = pfs.C
    d = C.read(C.ABILS)
    base, _e, _w, span = C.records(d)
    if pfs.KEY not in span:
        return False
    f = dict(C.fields_of(C.body_of(d, base, span, pfs.KEY)))
    return LIB in f.get(C.TAG_IMG, b"")


# ------------------------------------------------------------------ preview
def preview(outdir, recs):
    from PIL import Image, ImageChops
    ilb = _load(os.path.join(TOOLS, "ilb.py"), "_ilb")
    rle = _load(os.path.join(TOOLS, "ilb_rle16.py"), "_rle")

    def rgb(v):
        return ((v >> 11) << 3, ((v >> 5) & 63) << 2, (v & 31) << 3)

    def full(L, clear):
        im = Image.new("RGB", (W, H), clear)
        cw, ch, cx, cy = L["clip"]
        vals = struct.unpack("<%dH" % (cw * ch), L["px"])
        for i, v in enumerate(vals):
            if v != KEY:
                im.putpixel((cx + i % cw, cy + i // cw), rgb(v))
        return im

    fr = [(full(ls[0], (255, 255, 255)), full(ls[1], (0, 0, 0))) for _iid, ls in recs]

    def tiles(name):
        d = open(os.path.join(GAME, "Images", "TCombat", "Base_hex", name + ".ILB"), "rb").read()
        p = ilb.parse(d)
        out = []
        for r in p["images"][:4]:
            o = p["hdr"]["imgdir"] + r["offset"]
            rows, _m = rle.decode(d[o:o + r["size"]], r["clipw"], r["cliph"], r["transparent"])
            im, mk = Image.new("RGB", (r["clipw"], r["cliph"])), Image.new("L", (r["clipw"], r["cliph"]))
            for y, row in enumerate(rows):
                for x, v in enumerate(row):
                    if v is not None:
                        im.putpixel((x, y), rgb(v))
                        mk.putpixel((x, y), 255)
            out.append((im, mk))
        return out

    def field(name, cols, rows):
        ts = tiles(name)
        B = Image.new("RGB", (cols * 32 - 48, rows * 32))
        for x in range(cols):
            for y in range(-1, rows + 1):
                im, mk = ts[(x * 7 + y * 3) % 4]
                B.paste(im, (x * 32 - 24, y * 32 + 16 * (x & 1) - 16), mk)
        return B

    def draw(B, cx, cy, k):
        box = (int(cx - CX), int(cy - CY), int(cx - CX) + W, int(cy - CY) + H)
        M, A = fr[k]
        B.paste(ImageChops.add(ImageChops.multiply(B.crop(box), M), A), box)

    terrains = ("H_Gr", "H_De", "H_St", "H_Sn")
    strip = Image.new("RGB", (W * N * 3, H * 3 * len(terrains)))
    for i, t in enumerate(terrains):
        B = field(t, 18, 3).crop((0, 16, W * N, 16 + H))
        for k in IDS:
            draw(B, k * W + CX, CY, k)
        strip.paste(B.resize((W * N * 3, H * 3), Image.NEAREST), (0, i * H * 3))
    strip.save(os.path.join(outdir, "horror_shriek_frames.png"))

    def centre(x, y):
        return x * 32 - 8, y * 32 + 16 * (x & 1)

    def cube(x, y):
        return x, y - (x - (x & 1)) // 2

    cols, rows, src = 10, 8, (1, 4)
    hexes = []
    for x in range(cols):
        for y in range(rows):
            (ax, az), (bx, bz) = cube(*src), cube(x, y)
            dist = max(abs(bx - ax), abs(bz - az), abs((bx - ax) + (bz - az)))
            (px0, py0), (px1, py1) = centre(*src), centre(x, y)
            if 1 <= dist <= 4 and abs(math.degrees(math.atan2(py1 - py0, px1 - px0))) <= 30:
                hexes.append(((x, y), dist))
    gif = []
    bases = [field(t, cols, rows) for t in ("H_Gr", "H_De")]
    T = 2 * 4 + N + 2
    for t in range(T):
        pair = []
        for base in bases:
            B = base.copy()
            for (x, y), dist in hexes:
                if 0 <= t - 2 * dist < N:
                    draw(B, *centre(x, y), t - 2 * dist)
            pair.append(B.resize((B.width * 2, B.height * 2), Image.NEAREST))
        im = Image.new("RGB", (pair[0].width * 2, pair[0].height))
        im.paste(pair[0], (0, 0))
        im.paste(pair[1], (pair[0].width, 0))
        gif.append(im)
    gif[0].save(os.path.join(outdir, "horror_shriek_cone.gif"), save_all=True, append_images=gif[1:],
                duration=90, loop=0)
    gif[7].save(os.path.join(outdir, "horror_shriek_cone.png"))
    print("  preview: %d hexes, %d ticks -> %s" % (len(hexes), T, outdir))


def main():
    built, recs = build()
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1], recs)
        return
    cur = open(OUT, "rb").read() if os.path.exists(OUT) else None
    state = "absent" if cur is None else "current" if cur == built else "STALE"
    print("build_horrorshriek_fx -- %s: %s (%d images, %d bytes)" % (OUT, state, N, len(built)))
    if "--apply" in sys.argv:
        if state != "current":
            sys.path.insert(0, HERE)
            from aowepack_patch import write_atomic
            os.makedirs(OBJ, exist_ok=True)
            if cur is None:
                open(OUT, "xb").write(built)
            else:
                write_atomic(OUT, built, expect=cur)
            print("    WRITTEN")
    elif "--undo" in sys.argv:
        if record_uses_it():
            sys.exit("REFUSED: Ability.pfs key 218 draws from this file -- undo build_horrorshriek_pfs.py first")
        if cur is not None:
            os.remove(OUT)
            print("    DELETED")
    else:
        print("\n(dry run -- nothing written.  --apply / --undo / --preview DIR)")


if __name__ == "__main__":
    main()
