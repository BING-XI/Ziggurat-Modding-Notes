#!/usr/bin/env python
r"""
build_cracks_fx.py -- Images\Effects\CRACKS.ILB, Cracks Call's cast effect (build_cracks_call_pfs.py,
slot 0 and its two chained sequences).  A new file; no vanilla library is touched.  The owner's pick
of the drafted fissure, 2026-11-03.

    python build_scripts/build_cracks_fx.py                 state (absent / current / STALE)
    python build_scripts/build_cracks_fx.py --apply         write it
    python build_scripts/build_cracks_fx.py --undo          delete it
    python build_scripts/build_cracks_fx.py --preview DIR   the cast over a unit as a GIF + a strip in DIR

FRAMES (Sprite16: uncompressed RGB565 of the clip rectangle, key 0; draw mode 0x302 -- drawn over
  what is behind at the record's blend, as SMOKE.ILB's building-collapse smoke draws)
   0-5   the fissure opening, 96 x 48, centred on the ground point under the unit: a jagged gap
         (dark core, an earth-brown far wall) along a shallow diagonal, five hairline branches and
         broken clods, revealed outward from the centre and widening; blend 100
   6-9   frame 5 again at blend 80 / 60 / 40 / 20: the crack fades
  20-29  the dust: SMOKE.ILB 40-49 (DstrSmk00-09, the dark smoke of a collapsing building) recoloured
         earth-brown by luminance and scaled to 62 %; blend 80
  40-49  seven clods thrown up from the gap and falling back, 96 x 84; blend 100
ANCHOR  the class-7 effect is drawn relative to the unit's anchor; the ground under the unit's feet is
  taken as anchor + (0, 20), where Entangle's tentacles (SEFFECT.ILB 80-87 at -32,-38) take root.
  Measured by reasoning, not seen.
Deterministic: fixed seeds, so the file is the same on every run.
"""
import math, os, random, struct, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
FX = os.path.join(GAME, "Images", "Effects")
OUT = os.path.join(FX, "CRACKS.ILB")
SMOKE = os.path.join(GAME, "Images", "SMOKE.ILB")
TOOLS = os.path.join(HERE, "..", "re_tools")

SS = 6                                   # supersampling for the fissure
CW, CH = 96, 48                          # fissure canvas, centred on the ground point
N_OPEN = 6
FADES = (80, 60, 40, 20)
DARK, WALL, SPECK = (26, 18, 10), (100, 72, 44), (134, 104, 72)
DUST_IDS, DUST_SCALE, DUST_BLEND = range(40, 50), 0.62, 80
DUST_TINT = (156, 122, 84)
ROCK_W, ROCK_H, ROCK_N = 96, 84, 10
DRAWMODE, PIXFMT = 0x302, 0x56509310
GROUND = (0, 20)                         # ground point relative to the class-7 anchor


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def jag(p0, p1, n, amp, rnd):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    pts = []
    for i in range(n + 1):
        o = 0 if i in (0, n) else amp * (rnd.random() * 2 - 1)
        pts.append((x0 + dx * i / n + nx * o, y0 + dy * i / n + ny * o))
    return pts


def network():
    rnd = random.Random(4)
    main = jag((-34, 7), (34, -6), 12, 2.4, rnd)
    segs = [(main, 1.0, 1.0)]
    for i0, ang, L, w in [(4, -2.2, 14, 1.6), (7, 1.0, 15, 1.8), (9, -0.9, 12, 1.4),
                          (3, 2.0, 11, 1.3), (6, -1.6, 10, 1.2)]:
        p0 = main[i0]
        p1 = (p0[0] + L * math.cos(ang), p0[1] + 0.5 * L * math.sin(ang))
        segs.append((jag(p0, p1, 4, 1.2, rnd), w, 0.5))
    return segs


def offset_poly(pts, widths):
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        left.append((x + nx * widths[i], y + ny * widths[i]))
        right.append((x - nx * widths[i], y - ny * widths[i]))
    return left, right


def fissure(k):
    """Frame k (0..N_OPEN-1) of the opening: float RGB (CH, CW, 3), 0 = transparent."""
    import numpy as np
    from PIL import Image, ImageDraw
    t = (k + 1) / N_OPEN
    R, open_w = 4 + 36 * t, 0.6 + 2.4 * t
    rgb = Image.new("RGB", (CW * SS, CH * SS), (0, 0, 0))
    mask = Image.new("L", (CW * SS, CH * SS), 0)
    d, dm = ImageDraw.Draw(rgb), ImageDraw.Draw(mask)

    def P(x, y):
        return ((CW / 2 + x) * SS, (CH / 2 + y) * SS)
    segs = network()
    main = segs[0][0]
    vis = [p for p in main if math.hypot(p[0], p[1] * 2) <= R]
    if len(vis) >= 2:
        widths = [0.35 + open_w * (1 - min(1, abs(p[0]) / 34)) ** 0.9 for p in vis]
        widths[0] = widths[-1] = 0.35
        lw, rw = offset_poly(vis, [w + 0.9 for w in widths])
        poly = [P(x, y - 0.5) for x, y in lw] + [P(x, y - 0.5) for x, y in rw[::-1]]
        d.polygon(poly, fill=WALL)
        dm.polygon(poly, fill=255)
        lg, rg = offset_poly(vis, widths)
        d.polygon([P(x, y + 0.35) for x, y in lg] + [P(x, y + 0.35) for x, y in rg[::-1]], fill=DARK)
    for pts, w0, w1 in segs[1:]:
        n = len(pts)
        for i in range(n - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            if math.hypot(x0, y0 * 2) > R:
                continue
            w = (w0 + (w1 - w0) * i / max(1, n - 2)) * (0.55 + 0.45 * t)
            wide = max(1, int((w + 0.7) * SS))
            dm.line([P(x0, y0 - 0.45), P(x1, y1 - 0.45)], fill=255, width=wide)
            d.line([P(x0, y0 - 0.45), P(x1, y1 - 0.45)], fill=WALL, width=wide)
            d.line([P(x0, y0), P(x1, y1)], fill=DARK, width=max(1, int(w * SS)))
    rnd = random.Random(99)
    for _ in range(int(26 * t)):
        p = main[rnd.randrange(2, len(main) - 2)]
        if math.hypot(p[0], p[1] * 2) > R:
            continue
        x, y = p[0] + rnd.uniform(-4, 4), p[1] + rnd.uniform(-4, 3)
        s = rnd.choice([0.7, 0.9, 1.2])
        col = rnd.choice([WALL, SPECK, DARK])
        d.ellipse([P(x - s, y - s * 0.7), P(x + s, y + s * 0.7)], fill=col)
        dm.ellipse([P(x - s, y - s * 0.7), P(x + s, y + s * 0.7)], fill=255)
    out = np.asarray(rgb.resize((CW, CH), Image.LANCZOS)).astype(np.float32)
    out[np.asarray(mask.resize((CW, CH), Image.LANCZOS)) < 110] = 0
    return out


def smoke_frame(ilb, d, imgdir, rec):
    """A SMOKE.ILB Sprite16 record -> float RGB (h, w, 3) with 0 where the key is."""
    import numpy as np
    cw, ch, cx, cy, key = rec["s16"]
    assert rec["type"] == 22 and rec["size"] == cw * ch * 2 and key == 0, "SMOKE.ILB %d moved" % rec["id"]
    o = imgdir + rec["offset"]
    v = np.frombuffer(d[o:o + rec["size"]], "<u2").reshape(ch, cw)
    full = np.zeros((rec["h"], rec["w"]), np.uint16)
    full[cy:cy + ch, cx:cx + cw] = v
    r = ((full >> 11) & 31) * 255 / 31
    g = ((full >> 5) & 63) * 255 / 63
    b = (full & 31) * 255 / 31
    img = np.stack([r, g, b], -1).astype(np.float32)
    img[full == 0] = 0
    return img, full != 0


def dust():
    import numpy as np
    from PIL import Image
    ilb = _load(os.path.join(TOOLS, "ilb.py"), "ilb")
    d = open(SMOKE, "rb").read()
    p = ilb.parse(d)
    recs = {r["id"]: r for r in p["images"]}
    tint = np.array(DUST_TINT, np.float32) / 255.0
    out = []
    for iid in DUST_IDS:
        img, solid = smoke_frame(ilb, d, p["hdr"]["imgdir"], recs[iid])
        lum = (0.3 * img[..., 0] + 0.59 * img[..., 1] + 0.11 * img[..., 2]) / 255.0
        col = np.clip((0.35 + 1.25 * lum[..., None]) * tint * 255, 8, 255)
        col[~solid] = 0
        h, w = col.shape[:2]
        im = Image.fromarray(col.astype(np.uint8), "RGB").resize(
            (int(w * DUST_SCALE), int(h * DUST_SCALE)), Image.NEAREST)
        out.append(np.asarray(im).astype(np.float32))
    return out


def rocks():
    import numpy as np
    from PIL import Image, ImageDraw
    rnd = random.Random(11)
    chunks = []
    for _ in range(7):
        ang = math.radians(rnd.uniform(-160, -20))
        v = rnd.uniform(3.0, 5.2)
        chunks.append((rnd.uniform(-10, 10), v * math.cos(ang) * 0.9, v * math.sin(ang) * 1.25,
                       rnd.choice([2, 2, 3, 3, 4])))
    out = []
    for k in range(ROCK_N):
        im = Image.new("RGB", (ROCK_W, ROCK_H), (0, 0, 0))
        d = ImageDraw.Draw(im)
        t = k + 1
        for x0, vx, vy, s in chunks:
            y = vy * t + 0.55 * t * t
            if y > 2:
                continue
            px, py = ROCK_W / 2 + x0 + vx * t, ROCK_H - 12 + y
            d.rectangle([px, py, px + s - 1, py + s - 1], fill=(64, 48, 34))
            d.point([(px, py)], fill=(150, 124, 92))
        out.append(np.asarray(im).astype(np.float32))
    return out


def frames():
    """[(id, float RGB image, blend)]"""
    opens = [fissure(k) for k in range(N_OPEN)]
    out = [(k, img, 100) for k, img in enumerate(opens)]
    out += [(N_OPEN + j, opens[-1], b) for j, b in enumerate(FADES)]
    out += [(20 + j, img, DUST_BLEND) for j, img in enumerate(dust())]
    out += [(40 + j, img, 100) for j, img in enumerate(rocks())]
    return out


def to565(img):
    import numpy as np
    a = np.rint(img).astype(np.uint16)
    v = ((a[..., 0] >> 3) << 11) | ((a[..., 1] >> 2) << 5) | (a[..., 2] >> 3)
    v[(img.sum(axis=-1) > 0) & (v == 0)] = 0x0821        # a drawn pixel never takes the key
    return v


def build():
    ilb = _load(os.path.join(TOOLS, "ilb.py"), "ilb")
    tmpl = open(os.path.join(FX, "ExplBig.ILB"), "rb").read()
    p = ilb.parse(tmpl)
    r = p["images"][1]
    o = r["dir_off"] + 4 + 4 + 1 + 4 + len(r["name"]) + 20
    unknown_a = tmpl[o]
    header = bytearray(tmpl[:28])
    dir_bytes, data = bytearray(), bytearray()
    fr = frames()
    for iid, img, blend in fr:
        v = to565(img)
        ys, xs = (v != 0).nonzero()
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
        clip = v[y0:y1, x0:x1].astype("<u2").tobytes()
        h, w = v.shape
        name = b"Cracks%02d.bmp" % iid
        dir_bytes += struct.pack("<ii", iid, 22) + b"\x03" + struct.pack("<i", len(name)) + name
        dir_bytes += struct.pack("<5i", w, h, 0, 0, 0) + bytes([unknown_a])
        dir_bytes += struct.pack("<ii", len(clip), len(data)) + struct.pack("<ii", w, h)
        dir_bytes += struct.pack("<iiI", DRAWMODE, blend, PIXFMT)
        dir_bytes += struct.pack("<5i", x1 - x0, y1 - y0, x0, y0, 0) + struct.pack("<i", -1)
        data += clip
    dir_bytes += struct.pack("<i", -1)
    imgdir = 28 + len(dir_bytes)
    struct.pack_into("<III", header, 16, imgdir, imgdir + len(data), 0)
    out = bytes(header + dir_bytes + data)
    q = ilb.parse(out)
    assert q["dir_consumed"] == q["dir_end"] == imgdir and all(x["trailer_ok"] for x in q["images"])
    assert [x["id"] for x in q["images"]] == [i for i, _im, _b in fr]
    assert [x["blend"] for x in q["images"]] == [b for _i, _im, b in fr]
    return out


def chain_specs():
    """The sequences build_cracks_call_pfs.py writes: (frames, dx, dy, ids) per sequence."""
    return [(list(range(N_OPEN)) + [N_OPEN - 1] * 6 + list(range(N_OPEN, N_OPEN + len(FADES))),
             GROUND[0] - CW // 2, GROUND[1] - CH // 2),
            ([999, 999] + list(range(20, 30)), None, None),
            ([999, 999] + list(range(40, 40 + ROCK_N)), GROUND[0] - ROCK_W // 2, GROUND[1] - ROCK_H + 12)]


def dust_anchor():
    """(dx, dy) of the dust sequence: its frames' base sits on the gap."""
    w, h = int(100 * DUST_SCALE), int(120 * DUST_SCALE)
    return GROUND[0] - w // 2 + 2, GROUND[1] - int(h * 0.80)


def preview(outdir, built):
    import numpy as np
    from PIL import Image, ImageDraw
    sys.path.insert(0, GAME)
    cwd = os.getcwd()
    os.chdir(GAME)
    import build_ziggurat_manual as M
    ilb = _load(os.path.join(TOOLS, "ilb.py"), "ilb")
    tmp = os.path.join(outdir, "CRACKS.preview.ILB")
    open(tmp, "wb").write(built)
    recs = {x["id"]: x for x in ilb.parse(built)["images"]}
    imgs = {i: np.asarray(M._ilb_render(tmp, i, crop=False).convert("RGBA"), np.float32) for i in recs}
    W, H = 220, 170
    A = (W // 2, H // 2 - 10)
    rng = np.random.default_rng(7)
    base = np.zeros((H, W, 3), np.float32)
    base[:] = (62, 104, 46)
    base += rng.normal(0, 6, (H, W, 1))
    bg = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    dd = ImageDraw.Draw(bg)
    gx, gy = A[0] + GROUND[0], A[1] + GROUND[1]
    for ox, oy in [(0, 0), (-32, -16), (32, -16), (-32, 16), (32, 16), (0, -32), (0, 32)]:
        pts = [(gx + ox + 21 * math.cos(math.radians(a)), gy + oy + 16 * math.sin(math.radians(a)))
               for a in range(0, 360, 60)]
        dd.polygon(pts, outline=(84, 130, 66))
    bg.alpha_composite(M._ilb_render("Images/UNITS/Azr/azrJA.ilb", 101, crop=False).convert("RGBA"),
                       (A[0] - 32, A[1] - 38))
    base = np.asarray(bg.convert("RGB"), np.float32)
    seqs = chain_specs()
    dx, dy = dust_anchor()
    seqs[1] = (seqs[1][0], dx, dy)
    T = max(len(f) for f, _x, _y in seqs) + 3
    gif = []
    for t in range(T):
        fr = base.copy()
        for flist, sx, sy in seqs:
            if t >= len(flist) or flist[t] == 999:
                continue
            im = imgs[flist[t]]
            blend = recs[flist[t]]["blend"] / 100.0
            x0, y0 = A[0] + sx, A[1] + sy
            h, w = im.shape[:2]
            a0, b0, a1, b1 = max(0, -x0), max(0, -y0), min(w, W - x0), min(h, H - y0)
            src = im[b0:b1, a0:a1]
            dst = fr[y0 + b0:y0 + b1, x0 + a0:x0 + a1]
            m = src[..., 3:4] > 0
            dst[:] = np.where(m, dst * (1 - blend) + src[..., :3] * blend, dst)
        gif.append(Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST))
    gif[0].save(os.path.join(outdir, "cracks_call_cast.gif"), save_all=True, append_images=gif[1:],
                duration=70, loop=0)
    os.remove(tmp)
    os.chdir(cwd)
    print("  preview: %d ticks -> %s" % (T, outdir))


def main():
    built = build()
    if "--preview" in sys.argv:
        preview(sys.argv[sys.argv.index("--preview") + 1], built)
        return
    cur = open(OUT, "rb").read() if os.path.exists(OUT) else None
    state = "absent" if cur is None else "current" if cur == built else "STALE"
    print("build_cracks_fx -- %s: %s (%d images, %d bytes)" % (OUT, state, len(frames()), len(built)))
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
