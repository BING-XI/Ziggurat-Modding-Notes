#!/usr/bin/env python
r"""
build_magic_missile_fx.py -- Images\Effects\MMISSILE.ILB, Magic Missile's flying missile
(build_magic_missile_pfs.py, image slots 0 and 1).  A new file; no vanilla library is touched.
Owner's look, 2026-11-21: "small white orbs with a purple-pink glow around the edges".

    python build_scripts/build_magic_missile_fx.py                 state (absent / current / STALE)
    python build_scripts/build_magic_missile_fx.py --apply         write it
    python build_scripts/build_magic_missile_fx.py --undo          delete it
    python build_scripts/build_magic_missile_fx.py --preview DIR   missiles on their curves, PNG + GIF

FRAMES  32 x 32, the orb's centre at (16, 18) so slot offsets (-16, -18) put it on the path point.
   0-7   the HEAD, slot 0: a white core in a pink rim fading to violet, a slow shimmer (the glow
         breathes 10 % over the 8-frame loop); TfxHS draws slot 0 looped at the current point
         (frame = map clock + self >> 2, as for Flaming Arrow's TwinkGr sparkle).
  10-17  the TRAIL, slot 1: frame j is drawn behind the head (Flaming Arrow's BOLTS slot: frame 0
         newest, frame 7 oldest): a pink puff shrinking and cooling to violet with age.
  Sprite16 (uncompressed RGB565 of the clip rectangle, key 0), draw mode 0x202 at blend 100 --
  additive, as EXPLBIG.ILB, DESTR.ILB and METEOR.ILB draw -- so black adds nothing.
Deterministic: no randomness, so the file is the same on every run.
"""
import math, os, struct, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
FX = os.path.join(GAME, "Images", "Effects")
OUT = os.path.join(FX, "MMISSILE.ILB")
TOOLS = os.path.join(HERE, "..", "re_tools")

W = H = 32
CX, CY = 16.0, 18.0
XS, YS = -16, -18                       # the slot offsets that put (CX, CY) on the path point
N = 8
HEAD_IDS, TRAIL_IDS = list(range(0, 8)), list(range(10, 18))
WHITE, PINK, VIOLET = (255, 250, 255), (250, 90, 215), (150, 60, 235)
DRAWMODE, BLEND, PIXFMT = 0x202, 100, 0x56509310


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _canvas():
    return [[[0.0, 0.0, 0.0] for _x in range(W)] for _y in range(H)]


def _blob(img, cx, cy, sigma, amp, col):
    k = 1.0 / (2 * sigma * sigma)
    for y in range(H):
        for x in range(W):
            g = math.exp(-((x - cx) ** 2 + (y - cy) ** 2) * k) * amp
            px = img[y][x]
            for c in range(3):
                px[c] += g * col[c]


def _clip(img):
    return [[tuple(min(255, max(0, int(round(v)))) for v in px) for px in row] for row in img]


def head(k):
    img = _canvas()
    br = 1.0 + 0.10 * math.cos(2 * math.pi * k / N)
    _blob(img, CX, CY, 5.2 * br, 0.38, VIOLET)
    _blob(img, CX, CY, 3.2 * br, 0.75, PINK)
    _blob(img, CX, CY, 1.55, 1.15, WHITE)
    return _clip(img)


def trail(j):
    img = _canvas()
    u = j / (N - 1.0)
    col = tuple(PINK[c] * (1 - u) + VIOLET[c] * u for c in range(3))
    _blob(img, CX, CY, 3.0 - 1.4 * u, 0.55 * (1 - u) ** 1.4 + 0.04, col)
    _blob(img, CX, CY, 1.0, 0.35 * (1 - u) ** 2, WHITE)
    return _clip(img)


def frames():
    return [(i, head(k)) for k, i in enumerate(HEAD_IDS)] + [(i, trail(j)) for j, i in enumerate(TRAIL_IDS)]


def to565(img):
    return [[((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3) for r, g, b in row] for row in img]


def to_pil(img):
    from PIL import Image
    im = Image.new("RGB", (W, H))
    im.putdata([px for row in img for px in row])
    return im


def build():
    ilb = _load(os.path.join(TOOLS, "ilb.py"), "ilb")
    tmpl = open(os.path.join(FX, "ExplBig.ILB"), "rb").read()
    p = ilb.parse(tmpl)
    r = p["images"][1]
    o = r["dir_off"] + 4 + 4 + 1 + 4 + len(r["name"]) + 20
    unknown_a = tmpl[o]
    header = bytearray(tmpl[:28])
    dir_bytes, data = bytearray(), bytearray()
    for iid, img in frames():
        v = to565(img)
        pts = [(x, y) for y in range(H) for x in range(W) if v[y][x]]
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts) + 1
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts) + 1
        clip = b"".join(struct.pack("<H", v[y][x]) for y in range(y0, y1) for x in range(x0, x1))
        h, w = H, W
        name = b"MMissile%02d.bmp" % iid
        dir_bytes += struct.pack("<ii", iid, 22) + b"\x03" + struct.pack("<i", len(name)) + name
        dir_bytes += struct.pack("<5i", w, h, 0, 0, 0) + bytes([unknown_a])
        dir_bytes += struct.pack("<ii", len(clip), len(data)) + struct.pack("<ii", w, h)
        dir_bytes += struct.pack("<iiI", DRAWMODE, BLEND, PIXFMT)
        dir_bytes += struct.pack("<5i", x1 - x0, y1 - y0, x0, y0, 0) + struct.pack("<i", -1)
        data += clip
    dir_bytes += struct.pack("<i", -1)
    imgdir = 28 + len(dir_bytes)
    struct.pack_into("<III", header, 16, imgdir, imgdir + len(data), 0)
    out = bytes(header + dir_bytes + data)
    q = ilb.parse(out)
    assert q["dir_consumed"] == q["dir_end"] == imgdir and all(x["trailer_ok"] for x in q["images"])
    assert [x["id"] for x in q["images"]] == [i for i, _ in frames()]
    return out


def preview(outdir, built):
    """Three missiles (left, right, left) from a caster to a target 8 hexes away, over grass, drawn
    with the curve of build_magic_missile_tc.py's model and the head / trail rule of TfxHS."""
    import random
    from PIL import Image, ImageDraw, ImageChops
    em = _load(os.path.join(HERE, "magic_missile_emulate.py"), "_mme")
    m = em.model()
    imgs = {i: to_pil(im) for i, im in frames()}
    Wp, Hp = 520, 420
    rnd = random.Random(7)
    bg = Image.new("RGB", (Wp, Hp), (62, 104, 46))
    bg.putdata([tuple(max(0, min(255, c + int(rnd.gauss(0, 7)))) for c in (62, 104, 46)) for _ in range(Wp * Hp)])
    d = ImageDraw.Draw(bg)
    ox, oy = -160, -320
    for x in range(5, 23):
        for y in range(10, 24):
            px, py = m.hx2hp(x, y)
            d.rectangle([px + ox, py + oy, px + ox + 31, py + oy + 31], outline=(80, 124, 64))
    src, aim = (8, 16), (16, 16)
    for h, colr in ((src, (40, 40, 200)), (aim, (200, 40, 40))):
        px, py = m.hx2hp(*h)
        d.ellipse([px + ox + 8, py + oy + 8, px + ox + 23, py + oy + 23], fill=colr)
    curves = [[(p[1], p[2], p[3]) for p in m.curve(src, aim, s)] for s in (1, -1)]
    shots = [(0, curves[0]), (6, curves[1]), (12, curves[0])]
    T = max(t0 + len(c) for t0, c in shots) + 2
    gif, stills = [], []
    for t in range(T):
        fr = bg.copy()
        for t0, c in shots:
            pos = t - t0
            if pos < 0 or pos >= len(c):
                continue
            todo = [(c[max(0, int(pos - 4 + (7 - j) / 2))], TRAIL_IDS[j]) for j in range(7, -1, -1)]
            todo.append((c[pos], HEAD_IDS[(t + t0) % N]))
            for (x, y, z), iid in todo:
                x0, y0 = int(x + ox + XS), int(y - z + oy + YS)
                box = (x0, y0, x0 + W, y0 + H)
                fr.paste(ImageChops.add(fr.crop(box), imgs[iid]), box)
        gif.append(fr)
        if t in (10, 18, 26):
            stills.append(fr)
    gif[0].save(os.path.join(outdir, "magic_missile_flight.gif"), save_all=True, append_images=gif[1:],
                duration=30, loop=0)
    S = Image.new("RGB", (Wp * len(stills), Hp))
    for i, im in enumerate(stills):
        S.paste(im, (i * Wp, 0))
    S.save(os.path.join(outdir, "magic_missile_flight.png"))
    sheet = Image.new("RGB", (W * 8 * 3, H * 2 * 3))
    for k, i in enumerate(HEAD_IDS):
        sheet.paste(imgs[i].resize((W * 3, H * 3), Image.NEAREST), (k * W * 3, 0))
    for k, i in enumerate(TRAIL_IDS):
        sheet.paste(imgs[i].resize((W * 3, H * 3), Image.NEAREST), (k * W * 3, H * 3))
    sheet.save(os.path.join(outdir, "magic_missile_frames.png"))
    print("  preview: %d ticks -> %s" % (T, outdir))


def main():
    built = build()
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1], built)
        return
    cur = open(OUT, "rb").read() if os.path.exists(OUT) else None
    state = "absent" if cur is None else "current" if cur == built else "STALE"
    print("build_magic_missile_fx -- %s: %s (%d images, %d bytes)" % (OUT, state, len(frames()), len(built)))
    if "--apply" in sys.argv:
        if state != "current":
            open(OUT, "wb").write(built)
            print("    WRITTEN")
    elif "--undo" in sys.argv:
        if cur is not None:
            os.remove(OUT)
            print("    DELETED")
    else:
        print("\n(dry run -- nothing written.  --apply / --undo / --preview DIR)")


if __name__ == "__main__":
    main()
