#!/usr/bin/env python
r"""
build_acid_storm_fx.py -- Images\Effects\STORMACD.ILB, Acid Storm's animation (build_acid_storm.py's
storm names it).  A new file; no vanilla library is touched.

    python build_scripts/build_acid_storm_fx.py                 state (absent / current / STALE)
    python build_scripts/build_acid_storm_fx.py --apply         write it
    python build_scripts/build_acid_storm_fx.py --undo          delete it
    python build_scripts/build_acid_storm_fx.py --preview DIR   six frames, Ice Storm's above, over grass

THE FILE  Ice Storm's own Images\Effects\Storm1.ILB (the TBlastStorm family's 35 frames, Sprite16,
  draw mode 0x302 at blend 50, key 0: additive, so black adds nothing), copied byte for byte with
  every pixel recoloured: the hue set to an acid yellow-green (HSV hue ACID_HUE; the source is one
  blue throughout, and its near-white core has no hue to turn), the saturation raised by WHITE_TINT
  of what is missing (the white core turns a pale green), the value kept.  The directory, sizes, offsets and the key stay; a pixel that would come
  out as the key 0 is written 0x0020 instead.  The source must be the vanilla Storm1.ILB (checked
  against the game root).
"""
import colorsys, os, struct, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
FX = os.path.join(GAME, "Images", "Effects")
SRC = os.path.join(FX, "Storm1.ILB")
ROOT_SRC = os.path.join(GAME, "..", "Images", "Effects", "Storm1.ILB")
OUT = os.path.join(FX, "STORMACD.ILB")
TOOLS = os.path.join(HERE, "..", "re_tools")
ACID_HUE, WHITE_TINT = 0.235, 0.3


def _ilb():
    spec = importlib.util.spec_from_file_location("ilb", os.path.join(TOOLS, "ilb.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def recolour(v):
    r, g, b = ((v >> 11) & 31) / 31, ((v >> 5) & 63) / 63, (v & 31) / 31
    h, s, val = colorsys.rgb_to_hsv(r, g, b)
    h = ACID_HUE
    s = s + (1 - s) * WHITE_TINT
    r, g, b = colorsys.hsv_to_rgb(h, s, val)
    out = (int(round(r * 31)) << 11) | (int(round(g * 63)) << 5) | int(round(b * 31))
    return out or 0x0020


def build():
    src = open(SRC, "rb").read()
    if os.path.exists(ROOT_SRC) and open(ROOT_SRC, "rb").read() != src:
        sys.exit("ABORT: Ziggurat's Storm1.ILB is not the vanilla one")
    p = _ilb().parse(src)
    hdr, recs = p["hdr"], p["images"]
    assert len(recs) == 35 and all(r["type"] == 22 for r in recs), "Storm1.ILB is not 35 Sprite16 frames"
    out = bytearray(src)
    table = {}
    for r in recs:
        cw, ch, _cx, _cy, key = r["s16"]
        assert key == 0 and r["size"] == cw * ch * 2, "frame %d is not raw RGB565 on key 0" % r["idx"]
        o = hdr["imgdir"] + r["offset"]
        n = cw * ch
        vals = struct.unpack_from("<%dH" % n, src, o)
        new = [v if v == key else table.setdefault(v, recolour(v)) for v in vals]
        struct.pack_into("<%dH" % n, out, o, *new)
    return bytes(out), hdr, recs


def preview(dirname):
    from PIL import Image
    data, hdr, recs = build()
    src = open(SRC, "rb").read()

    def frame(buf, r, bg):
        cw, ch, cx, cy, key = r["s16"]
        img = Image.new("RGB", (r["w"], r["h"]), bg)
        px = img.load()
        o = hdr["imgdir"] + r["offset"]
        for y in range(ch):
            for x in range(cw):
                v = struct.unpack_from("<H", buf, o + 2 * (y * cw + x))[0]
                if v == key:
                    continue
                c = (((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31)
                px[cx + x, cy + y] = tuple(min(255, a + b) for a, b in zip(px[cx + x, cy + y], c))
        return img
    picks, bg = [5, 10, 15, 20, 25, 30], (70, 90, 50)
    sheet = Image.new("RGB", (len(picks) * 160, 480))
    for k, i in enumerate(picks):
        sheet.paste(frame(src, recs[i], bg).resize((160, 240)), (k * 160, 0))
        sheet.paste(frame(data, recs[i], bg).resize((160, 240)), (k * 160, 240))
    os.makedirs(dirname, exist_ok=True)
    path = os.path.join(dirname, "acid_storm_frames.png")
    sheet.save(path)
    print("  wrote", path)


def main():
    a = sys.argv[1:]
    if "--preview" in a:
        preview(a[a.index("--preview") + 1])
        return
    want = build()[0]
    have = open(OUT, "rb").read() if os.path.exists(OUT) else None
    print("  STORMACD.ILB: %s" % ("absent" if have is None else "current" if have == want else "STALE"))
    if "--apply" in a and have != want:
        open(OUT, "wb").write(want)
        print("    WRITTEN (%d B)" % len(want))
    elif "--undo" in a and have is not None:
        os.remove(OUT)
        print("    DELETED")
    elif not ("--apply" in a or "--undo" in a):
        print("\n(dry run -- nothing written.  --apply to write, --undo to delete)")


if __name__ == "__main__":
    main()
