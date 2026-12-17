#!/usr/bin/env python3
r"""
build_map_clouds_art.py -- the four map clouds' animations in Images\Effects: Inioch's AoWx 1.37.434
art (2026-11-22), restyled on the owner's request of 2026-11-26 ("too saturated", "doesn't fit the
base game's colour palette"; Holy and Death "more towards particles and away from glow").  New
files; no vanilla or Ziggurat library is touched.  build_map_clouds_hss.py's records name them.

    SANDSTRM.ILB  Dust Storm     SNOWSTRM.ILB  Snowstorm
    HOLYCLOD.ILB  Holy Cloud     DEATHCLD.ILB  Death Cloud

    python build_scripts/build_map_clouds_art.py                  state (absent / current / AoWx original / STALE)
    python build_scripts/build_map_clouds_art.py --apply          write the restyled files
    python build_scripts/build_map_clouds_art.py --apply --aowx   write AoWx's files byte for byte instead
    python build_scripts/build_map_clouds_art.py --undo           delete them
    python build_scripts/build_map_clouds_art.py --preview DIR    AoWx's and the restyled art over four terrains

SOURCE  AoWx's install beside the game root (<game root>/../Age of Wonders X/Images/Effects), or the
  folder named by AOWX_DIR; each file checked against the sha256 below.  The source is read only.

THE FILES  One composite image per frame, 48 frames of 320 x 480 (ids 0-47, every sub-image named
  Storm122.bmp ... as vanilla's PoisnCld.ILB).  A composite record is: id, 256, sub-entries, 0, -1;
  each sub-entry is a Sprite16 (type 22, info 3: name, w, h, xsh, ysh, subid, a byte, size, offset,
  totw, toth, draw mode, blend, pixel format, clip w/h/x/y, key) whose data is raw RGB565 of the
  clip rectangle.  Each frame has two layers, both at blend 100, key 0xF81F: first draw mode 0x402
  (ILPACK bmShadow: what is behind is multiplied by the layer, so white changes nothing), then 0x302
  (bmIntensity: the layer is added, so black adds nothing).  Vanilla's PoisnCld.ILB is 10 frames of
  the multiply layer alone, at blend 70.

THE RESTYLE  Deterministic (seeded; Pillow only).  Per frame, from AoWx's two layers:
  * additive layer: saturation scaled (Dust 0.4, Snow 0.5, Holy 0.45, Death 0.42) and the hue pulled
    part way to a target (Dust 45 deg towards the desert tile's 47 by 0.4, Holy 42 by 0.5, Death 268
    by 0.3; Snow keeps its hue).  Over flat grey AoWx's clouds measure mean saturation 0.17 / 0.03 /
    0.13 / 0.28 against Poison Cloud's 0.40, but their added colour shifts the terrain under them
    (gold over grass reads lime, purple over sand reads pink).
  * Holy and Death: the additive layer is split into glow (min(layer, Gaussian blur r 5)) and detail
    (the rest: AoWx's sparkles and specks); glow is kept at 0.4 (Holy) / 0.5 (Death), detail whole.
    Holy loses most of its column of light, Death most of its purple haze.
  * multiply layer: AoWx's is neutral grey; its darkness is given a slight tint (25 % of the way to
    Dust's sand, Holy's warm white, Death's violet-grey; 15 % to Snow's cool white), and Holy's is
    lightened to 0.8 of its darkness, Death's to 0.9.
  * particles, Holy: 140 motes of warm white (255, 238, 205) rise 40-110 px from the cloud's ground
    ellipse, sway, twinkle and fade in and out.  Death: 190 flecks of ash (multiply layer, up to 80 %
    dark) sink 20-45 px, and 130 pale violet-grey motes (196, 188, 214) rise 25-60 px.  Each particle
    runs 1 or 2 cycles in the 48 frames, so the loop is seamless.  A light particle is also cut into
    the multiply layer (60 % Holy, 70 % Death), so it shows its own colour on any terrain instead of
    taking on the ground's.
  * every layer is cropped to its drawn pixels; a drawn pixel that would encode as the key aborts.
  Output: SANDSTRM 11 779 828, SNOWSTRM 12 105 464, HOLYCLOD about 6.7 MB, DEATHCLD about 8.1 MB.  A
  different Pillow version may round differently; the state then reads STALE and --apply rebuilds.

Not tested in game (owner's rule 2026-11-22): the restyle was judged on --preview renders, which
model the two draw modes as plain multiply and add.
"""
import argparse, hashlib, math, os, random, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
FX = os.path.join(GAME, "Images", "Effects")
AOWX = os.environ.get("AOWX_DIR") or os.path.join(GAME, "..", "..", "Age of Wonders X")
SRC = os.path.join(AOWX, "Images", "Effects")
TOOLS = os.path.join(HERE, "..", "re_tools")
FILES = {
    "SANDSTRM.ILB": "901ced43f65a92f4eb5612539e6eac5a5186c5ff26c21b50e395366aac52d83a",
    "SNOWSTRM.ILB": "9ee83a6fe40a5be5fafe53ebaffe341ade9a662fc00ed7538fc55bb4728beebc",
    "HOLYCLOD.ILB": "4c70e05f613e923a812cf4dce6baaebf95e7d93d82a14a8779e5f0046cd108fb",
    "DEATHCLD.ILB": "567dcc629fb313034b674b50d761428247f6316bfdf27507689a8fbd10f83255",
}
NF = 48
STYLE = {
    "SANDSTRM.ILB": dict(add_sat=0.4, add_hue=45, add_pull=0.4,
                         mul_tint=(0.93, 0.84, 0.66), mul_tint_k=0.25, mul_dark=1.0),
    "SNOWSTRM.ILB": dict(add_sat=0.5, add_hue=None, add_pull=0.0,
                         mul_tint=(0.90, 0.93, 0.98), mul_tint_k=0.15, mul_dark=1.0),
    "HOLYCLOD.ILB": dict(add_sat=0.45, add_hue=42, add_pull=0.5, glow=0.4,
                         mul_tint=(0.96, 0.92, 0.82), mul_tint_k=0.25, mul_dark=0.8,
                         particles="holy", seed=1, cut=0.6),
    "DEATHCLD.ILB": dict(add_sat=0.42, add_hue=268, add_pull=0.3, glow=0.5,
                         mul_tint=(0.84, 0.80, 0.90), mul_tint_k=0.25, mul_dark=0.9,
                         particles="death", seed=2, cut=0.7),
}
HOLY_RGB, MOTE_RGB = (255, 238, 205), (196, 188, 214)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def find(folder, name):
    """Case-insensitive lookup (the folders are Windows-named)."""
    try:
        hits = [f for f in os.listdir(folder) if f.lower() == name.lower()]
    except OSError:
        return None
    return os.path.join(folder, hits[0]) if hits else None


def source(name):
    p = find(SRC, name)
    if p is None:
        sys.exit("ABORT: source %s missing (%s)" % (name, SRC))
    d = open(p, "rb").read()
    if sha(d) != FILES[name]:
        sys.exit("ABORT: source %s is not AoWx 1.37.434's" % name)
    return d


# ------------------------------------------------------------------ composite ILB read / write
def parse(d):
    assert d[:4] == b"\x04ILB"
    imgdir, _filelen, npal = struct.unpack_from("<III", d, 16)
    assert npal == 0
    o = 28
    recs = []

    def i32():
        nonlocal o
        v = struct.unpack_from("<i", d, o)[0]
        o += 4
        return v

    while True:
        rid = i32()
        if rid == -1:
            break
        comp = struct.unpack_from("<i", d, o)[0] == 256
        if comp:
            o += 4
        layers = []
        while True:
            typ = i32()
            if typ == 0:
                assert comp and i32() == -1
                break
            assert typ == 22 and d[o] == 3, "not a Sprite16 with draw mode"
            o += 1
            nlen = i32()
            name = d[o:o + nlen].decode("latin1")
            o += nlen
            w, h, xsh, ysh, subid = (i32() for _ in range(5))
            unk = d[o]
            o += 1
            size, off, totw, toth, dm, bl, pf, cw, ch, cx, cy, key = (i32() for _ in range(12))
            assert size == cw * ch * 2
            layers.append(dict(name=name, w=w, h=h, xsh=xsh, ysh=ysh, subid=subid, unk=unk, totw=totw,
                               toth=toth, dm=dm, blend=bl, pf=pf, clip=(cw, ch, cx, cy), key=key,
                               px=d[imgdir + off:imgdir + off + size]))
            if not comp:
                assert i32() == -1
                break
        recs.append(dict(id=rid, comp=comp, layers=layers))
    assert o == imgdir
    return recs


def serialise(recs):
    dirb, data = bytearray(), bytearray()
    for r in recs:
        dirb += struct.pack("<i", r["id"])
        if r["comp"]:
            dirb += struct.pack("<i", 256)
        for L in r["layers"]:
            cw, ch, cx, cy = L["clip"]
            nm = L["name"].encode("latin1")
            dirb += struct.pack("<iBi", 22, 3, len(nm)) + nm
            dirb += struct.pack("<5i", L["w"], L["h"], L["xsh"], L["ysh"], L["subid"]) + bytes([L["unk"]])
            dirb += struct.pack("<4i", len(L["px"]), len(data), L["totw"], L["toth"])
            dirb += struct.pack("<8i", L["dm"], L["blend"], L["pf"], cw, ch, cx, cy, L["key"])
            data += L["px"]
            if not r["comp"]:
                dirb += struct.pack("<i", -1)
        if r["comp"]:
            dirb += struct.pack("<ii", 0, -1)
    dirb += struct.pack("<i", -1)
    imgdir = 28 + len(dirb)
    hdr = b"\x04ILB" + struct.pack("<IfIIII", 0x40F000, 4.0, 24, imgdir, imgdir + len(data), 0)
    return hdr + bytes(dirb) + bytes(data)


# ------------------------------------------------------------------ pixels
def key_rgb(key):
    from PIL import Image
    return Image.frombytes("RGB", (1, 1), struct.pack("<H", key), "raw", "BGR;16").getpixel((0, 0))


def layer_full(L):
    """layer -> (frame-sized RGB, frame-sized L mask of the drawn pixels)"""
    from PIL import Image, ImageChops
    cw, ch, cx, cy = L["clip"]
    img = Image.frombytes("RGB", (cw, ch), L["px"], "raw", "BGR;16")
    m = ImageChops.difference(img, Image.new("RGB", (cw, ch), key_rgb(L["key"]))).convert("L")
    m = m.point(lambda v: 255 if v else 0)
    F = Image.new("RGB", (L["w"], L["h"]), (0, 0, 0))
    M = Image.new("L", (L["w"], L["h"]), 0)
    F.paste(img, (cx, cy), m)
    M.paste(m, (cx, cy))
    return F, M


def to565(img):
    from PIL import Image, ImageMath
    r, g, b = img.split()
    r5, g6, b5 = r.point(lambda v: v >> 3), g.point(lambda v: v >> 2), b.point(lambda v: v >> 3)
    lo = ImageMath.lambda_eval(lambda a: ((a["g"] & 7) << 5) | a["b"], g=g6, b=b5).convert("L")
    hi = ImageMath.lambda_eval(lambda a: (a["r"] << 3) | (a["g"] >> 3), r=r5, g=g6).convert("L")
    return Image.merge("LA", (lo, hi)).tobytes()


def pack(L, F, M):
    """frame-sized image + mask -> a copy of layer L cropped to the drawn pixels, the rest keyed"""
    from PIL import Image
    x0, y0, x1, y1 = M.getbbox() or (0, 0, 1, 1)
    img, m = F.crop((x0, y0, x1, y1)), M.crop((x0, y0, x1, y1))
    raw = to565(Image.composite(img, Image.new("RGB", img.size, key_rgb(L["key"])), m))
    if memoryview(raw).cast("H").tolist().count(L["key"]) != m.histogram()[0]:
        sys.exit("ABORT: a drawn pixel encodes as the key")
    return dict(L, clip=(x1 - x0, y1 - y0, x0, y0), px=raw)


def hsv_adjust(img, sat, hue, pull):
    from PIL import Image
    h, s, v = img.convert("HSV").split()
    if hue is not None and pull:
        t = hue / 360 * 256
        h = h.point(lambda x: int(round(x + (((t - x + 128) % 256) - 128) * pull)) % 256)
    s = s.point(lambda x: min(255, int(x * sat)))
    return Image.merge("HSV", (h, s, v)).convert("RGB")


def scale(img, k):
    return img.point(lambda x: min(255, int(x * k)))


def tint_multiply(img, c, dark, k_tint):
    """neutral multiply layer -> its darkness weighted per channel towards colour c (mean kept)"""
    from PIL import Image
    g = img.convert("L")
    w = [1 - x for x in c]
    mw = sum(w) / 3
    w = [(1 + k_tint * (x / mw - 1)) * dark for x in w]
    return Image.merge("RGB", [g.point(lambda x, k=k: max(0, min(255, int(round(255 - (255 - x) * k)))))
                               for k in w])


# ------------------------------------------------------------------ particles
def ellipse_point(rng, cx, cy, rx, ry):
    while True:
        x, y = rng.uniform(-1, 1), rng.uniform(-1, 1)
        if x * x + y * y <= 1:
            return cx + x * rx, cy + y * ry


def make_particles(kind, seed, recs):
    x0 = y0 = 10 ** 6
    x1 = y1 = -1
    for r in recs:                                  # the multiply layers' union over all frames
        cw, ch, cx, cy = r["layers"][0]["clip"]
        x0, y0, x1, y1 = min(x0, cx), min(y0, cy), max(x1, cx + cw), max(y1, cy + ch)
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    rng = random.Random(seed)
    if kind == "holy":
        parts = []
        for _ in range(140):
            gx, gy = ellipse_point(rng, cx, cy + 8, rx * 0.62, ry * 0.42)
            parts.append(dict(gx=gx, gy=gy, off=rng.random(), cyc=rng.choice((1, 1, 2)),
                              rise=rng.uniform(40, 110), sway=rng.uniform(1.5, 4), sph=rng.random(),
                              size=rng.choice((0.7, 0.9, 0.9, 1.1, 1.3, 1.6)),
                              bright=rng.uniform(0.55, 1.0), tw=rng.choice((2, 3, 4)), twp=rng.random()))
        return parts
    ash, motes = [], []
    erx, ery = rx * 0.66, ry * 0.45
    for _ in range(190):
        gx, gy = ellipse_point(rng, cx, cy + 4, erx, ery)
        ash.append(dict(gx=gx, gy=gy, off=rng.random(), cyc=rng.choice((1, 1, 2)),
                        h0=rng.uniform(15, 70), fall=rng.uniform(20, 45), drift=rng.uniform(-10, 10),
                        size=rng.choice((0.8, 1.0, 1.2, 1.4, 1.7)), dark=rng.uniform(0.45, 0.8)))
    for _ in range(130):
        gx, gy = ellipse_point(rng, cx, cy + 4, erx * 0.95, ery * 0.95)
        motes.append(dict(gx=gx, gy=gy, off=rng.random(), cyc=rng.choice((1, 2)),
                          rise=rng.uniform(25, 60), sway=rng.uniform(2, 6), sph=rng.random(),
                          size=rng.choice((0.7, 0.9, 1.1, 1.3, 1.6)), bright=rng.uniform(0.5, 0.95)))
    return ash, motes


def _dot(d, x, y, size, fill, S):
    r = size * S
    d.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=fill)


def draw_particles(kind, parts, t, W, H):
    """-> (dark L image or None, light RGB image), each frame-sized, drawn at 3x and box-filtered"""
    from PIL import Image, ImageDraw
    S = 3
    light = Image.new("RGB", (W * S, H * S), (0, 0, 0))
    dl = ImageDraw.Draw(light)
    dark = None
    if kind == "holy":
        motes = parts
        for p in motes:
            ph = (t / NF * p["cyc"] + p["off"]) % 1.0
            a = (math.sin(math.pi * ph) ** 1.5 * p["bright"]
                 * (0.75 + 0.25 * math.sin(2 * math.pi * (t / NF * p["tw"] + p["twp"]))))
            if a >= 0.04:
                _dot(dl, p["gx"] + p["sway"] * math.sin(2 * math.pi * (ph + p["sph"])), p["gy"] - p["rise"] * ph,
                     p["size"], tuple(int(c * a) for c in HOLY_RGB), S)
    else:
        ash, motes = parts
        dark = Image.new("L", (W * S, H * S), 0)
        dd = ImageDraw.Draw(dark)
        for p in ash:
            ph = (t / NF * p["cyc"] + p["off"]) % 1.0
            a = math.sin(math.pi * ph) * p["dark"]
            if a >= 0.04:
                _dot(dd, p["gx"] + p["drift"] * ph, p["gy"] - p["h0"] + p["fall"] * ph, p["size"], int(255 * a), S)
        for p in motes:
            ph = (t / NF * p["cyc"] + p["off"]) % 1.0
            a = math.sin(math.pi * ph) ** 1.5 * p["bright"]
            if a >= 0.04:
                _dot(dl, p["gx"] + p["sway"] * math.sin(2 * math.pi * (ph + p["sph"])), p["gy"] - p["rise"] * ph,
                     p["size"], tuple(int(c * a) for c in MOTE_RGB), S)
        dark = dark.resize((W, H), Image.BOX)
    return dark, light.resize((W, H), Image.BOX)


# ------------------------------------------------------------------ the restyle
def restyle(name, src):
    from PIL import Image, ImageChops, ImageFilter
    p = STYLE[name]
    recs = parse(src)
    assert len(recs) == NF and all(len(r["layers"]) == 2 for r in recs)
    kind = p.get("particles")
    parts = make_particles(kind, p["seed"], recs) if kind else None
    peak = max(HOLY_RGB if kind == "holy" else MOTE_RGB)
    out = []
    for t, r in enumerate(recs):
        Lm, La = r["layers"]
        assert Lm["dm"] == 0x402 and La["dm"] == 0x302 and Lm["blend"] == La["blend"] == 100
        W, H = Lm["w"], Lm["h"]
        Fm, Mm = layer_full(Lm)
        Fa, _ = layer_full(La)
        if "glow" in p:
            glow = ImageChops.darker(Fa, Fa.filter(ImageFilter.GaussianBlur(5)))
            Fa = ImageChops.add(scale(glow, p["glow"]), ImageChops.subtract(Fa, glow))
        Fa = hsv_adjust(Fa, p["add_sat"], p["add_hue"], p["add_pull"])
        Fm = Image.composite(tint_multiply(Fm, p["mul_tint"], p["mul_dark"], p["mul_tint_k"]),
                             Image.new("RGB", (W, H), (255, 255, 255)), Mm)
        if kind:
            dark, light = draw_particles(kind, parts, t, W, H)
            if dark is not None:
                ash = Image.merge("RGB", [dark.point(lambda x, k=k: 255 - int(x * k)) for k in (1.0, 1.0, 0.92)])
                Fm = ImageChops.multiply(Fm, ash)
            r_, g_, b_ = light.split()
            cover = ImageChops.lighter(ImageChops.lighter(r_, g_), b_).point(lambda x: min(255, x * 255 // peak))
            cut = cover.point(lambda x: 255 - int(x * p["cut"]))
            Fm = ImageChops.multiply(Fm, Image.merge("RGB", (cut, cut, cut)))
            Fa = ImageChops.add(Fa, light)
        Mm = Fm.convert("L").point(lambda x: 255 if x < 255 else 0)      # white changes nothing
        Ma = Fa.convert("L").point(lambda x: 255 if x else 0)            # black adds nothing
        out.append(dict(r, layers=[pack(Lm, Fm, Mm), pack(La, Fa, Ma)]))
    return serialise(out)


# ------------------------------------------------------------------ preview
def preview(folder):
    from PIL import Image, ImageChops, ImageDraw
    sys.path.insert(0, TOOLS)
    import hexfield
    tiles = hexfield.hss_tiles(os.path.join(GAME, "Release", "Release.hss"))

    def field(tid):
        f = Image.new("RGBA", (320, 480), (0, 0, 0, 255))
        ts = tiles[tid]
        for hy in range(-1, 17):
            for hx in range(-1, 12):
                tile = ts[(hx * 7 + hy * 3) % len(ts)]
                f.paste(tile, hexfield.origin(hx, hy), tile)
        return f.convert("RGB")

    def show(rec, bg):
        for L in rec["layers"]:
            F, M = layer_full(L)
            mode = L["dm"] >> 8
            out = ImageChops.multiply(bg, F) if mode == 4 else ImageChops.add(bg, F)
            bg = Image.composite(out, bg, M)
        return bg

    grounds = [(1, "grass"), (2, "desert"), (3, "snow"), (10, "cave")]
    fields = {t: field(t) for t, _ in grounds}
    os.makedirs(folder, exist_ok=True)
    for name in FILES:
        src = source(name)
        variants = [("AoWx", parse(src)), ("restyled", parse(restyle(name, src)))]
        sheet = Image.new("RGB", (200 * 4, 260 * 2), (0, 0, 0))
        for row, (label, recs) in enumerate(variants):
            for col, (t, tname) in enumerate(grounds):
                img = show(recs[(col * 13) % NF], fields[t]).crop((60, 120, 260, 380))
                sheet.paste(img, (col * 200, row * 260))
                ImageDraw.Draw(sheet).text((col * 200 + 4, row * 260 + 4), "%s, %s" % (label, tname),
                                           fill=(255, 255, 255))
        path = os.path.join(folder, name.split(".")[0].lower() + "_restyle.png")
        sheet.save(path)
        print("  wrote", path)


def main():
    ap = argparse.ArgumentParser(description="the four map clouds' art in Images/Effects")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    g.add_argument("--preview", metavar="DIR")
    ap.add_argument("--aowx", action="store_true", help="with --apply: AoWx's files byte for byte")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
        return 0
    print("build_map_clouds_art -- %s" % FX)
    want, states = {}, {}
    for name in FILES:
        src = source(name)
        want[name] = src if a.aowx else restyle(name, src)
        p = find(FX, name)
        have = open(p, "rb").read() if p else None
        states[name] = ("absent" if have is None else "current" if have == want[name]
                        else "AoWx original" if sha(have) == FILES[name]
                        else "restyled" if a.aowx and have == restyle(name, src) else "STALE")
        print("  %-13s %s" % (name, states[name]))
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return 0
    if a.apply:
        if "STALE" in states.values():
            sys.exit("ABORT: a STALE file is not this script's -- refusing to overwrite it")
        todo = [n for n, s in states.items() if s != "current"]
        if not todo:
            print("\nalready current -- nothing to do")
            return 0
        for name in todo:
            dst = find(FX, name) or os.path.join(FX, name)
            with open(dst, "wb") as f:
                f.write(want[name])
            print("  wrote %s (%d B)" % (name, len(want[name])))
        print("\nAPPLIED")
    else:
        if "STALE" in states.values():
            sys.exit("ABORT: a STALE file is not this script's -- refusing to delete it")
        for name, s in states.items():
            if s != "absent":
                os.remove(find(FX, name))
                print("  deleted %s" % name)
        print("\nUNDONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
