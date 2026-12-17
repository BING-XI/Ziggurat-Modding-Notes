#!/usr/bin/env python3
r"""
build_bridge_construct_art.py -- the side-panel pictures of a bridge under construction.
Images/BORDER.ILB + Images/_BORDER.ILB.  Companion of build_bridge_construct.py, which reads them.

WHAT  AoWx 1.37.433's two paintings (Inioch's build_bridge_site_art_v3.py: surface, and a darkened
  underground one), each cut like every structure's border into top 57x2 / middle 57x50 / bottom
  57x278, at AoWx's ids so a later AoWx BORDER.ILB lines up:
      199 / 200 / 201   B_BridgeS.BMP   surface (Surface, Firmament, Faery)
      202 / 203 / 204   B_BridgeU.BMP   underground (every other level)
  Owner's choice 2026-11-21 ("AoWx's look"), shown to him before writing.
  BORDER.ILB gets AoWx's six Picture16 records byte for byte (only the data offset is rewritten);
  _BORDER.ILB, the half-resolution twin the engine loads at low resolutions, gets the same six at
  29x1 / 29x25 / 29x139 (Lanczos), as every vanilla strip there is.  Ziggurat's BORDER.ILB is vanilla
  (ids 0-170); the ids between are empty, which ILB lookups allow (GetSafe bounds-checks by id).

SOURCE  Modding Resources/Inioch/aowx_bridge/border_bridge_199_204.ilb: a standalone ILB holding
  AoWx's six records and pixels, cut from AoWx 1.37.433's Images/BORDER.ILB by
  `--extract <that file>`.  Credit: Inioch.

THE SPLICE  An ILB is a 28-byte header (imgdir at 16, filelen at 20), the directory ending in a lone
  -1, then the pixel data, contiguous; a record's data offset is relative to imgdir.  The records go
  before the -1, their pixels after the last byte, imgdir and filelen grow, no existing offset moves.
  --undo strips them again (byte-identical to the vanilla root copies, checked).

    python build_scripts/build_bridge_construct_art.py            dry run + state
    python build_scripts/build_bridge_construct_art.py --apply
    python build_scripts/build_bridge_construct_art.py --undo
    python build_scripts/build_bridge_construct_art.py --preview DIR      PNGs of what would be written
    python build_scripts/build_bridge_construct_art.py --extract <AoWx Images/BORDER.ILB>
"""
import argparse, hashlib, os, struct, sys
sys.dont_write_bytecode = True
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re_tools"))
import ilb  # noqa: E402

IDS = tuple(range(199, 205))
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Inioch", "aowx_bridge",
                   "border_bridge_199_204.ilb")
FULL = os.path.join(GAME, "Images", "BORDER.ILB")
HALF = os.path.join(GAME, "Images", "_BORDER.ILB")
VANILLA = {FULL: os.path.join(os.path.dirname(GAME), "Images", "BORDER.ILB"),
           HALF: os.path.join(os.path.dirname(GAME), "Images", "_BORDER.ILB")}


def walk(d):
    """-> (parse, [(rec, raw record bytes, pixels)])"""
    p = ilb.parse(d)
    h = p["hdr"]
    assert p["dir_consumed"] == p["dir_end"] == h["imgdir"] and h["filelen"] == len(d), "ILB layout"
    assert d[h["imgdir"] - 4:h["imgdir"]] == b"\xff\xff\xff\xff", "directory does not end in -1"
    ims = p["images"]
    out = []
    for k, r in enumerate(ims):
        end = ims[k + 1]["dir_off"] if k + 1 < len(ims) else h["imgdir"] - 4
        raw = d[r["dir_off"]:end]
        n = len(r["name"])
        assert r["type"] == 16 or r["id"] not in IDS
        if r["type"] == 16 and not r["composite"]:
            assert len(raw) == 13 + n + 53 and struct.unpack_from("<I", raw, 13 + n + 25)[0] == r["offset"]
        out.append((r, raw, d[h["imgdir"] + r["offset"]:h["imgdir"] + r["offset"] + r["size"]]))
    return p, out


def set_dw(raw, rec, field, v):
    """Picture16 record dword at name-relative offset: w 0, h 4, size 21, offset 25, totw 29, toth 33."""
    b = bytearray(raw)
    struct.pack_into("<I", b, 13 + len(rec["name"]) + field, v)
    return bytes(b)


def splice(d, recs):
    """Append [(rec, raw, pixels)] to ILB bytes d."""
    p, _ = walk(d)
    h = p["hdr"]
    imgdir, data = h["imgdir"], d[h["imgdir"]:]
    new_dir, new_data = b"", b""
    for rec, raw, px in recs:
        new_dir += set_dw(raw, rec, 25, len(data) + len(new_data))
        new_data += px
    out = bytearray(d[:imgdir - 4] + new_dir + b"\xff\xff\xff\xff" + data + new_data)
    struct.pack_into("<II", out, 16, imgdir + len(new_dir), len(out))
    return bytes(out)


def strip(d):
    """Remove our trailing records (they are the last len(IDS) records and the last pixels)."""
    p, recs = walk(d)
    ours = recs[-len(IDS):]
    assert [r["id"] for r, _, _ in ours] == list(IDS)
    keep = recs[:-len(IDS)]
    h = p["hdr"]
    cut_dir = sum(len(raw) for _, raw, _ in ours)
    cut_data = sum(len(px) for _, _, px in ours)
    first = ours[0][0]
    assert first["offset"] + cut_data == h["filelen"] - h["imgdir"], "our pixels are not the tail"
    out = bytearray(d[:first["dir_off"]] + b"\xff\xff\xff\xff" + d[h["imgdir"]:len(d) - cut_data])
    struct.pack_into("<II", out, 16, h["imgdir"] - cut_dir, len(out))
    assert len(keep) == len(recs) - len(IDS)
    return bytes(out)


def rgb565_to_img(px, w, h):
    from PIL import Image
    im = Image.new("RGB", (w, h))
    im.putdata([(((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31)
                for v in struct.unpack("<%dH" % (w * h), px)])
    return im


def img_to_rgb565(im):
    return b"".join(struct.pack("<H", ((r * 31 + 127) // 255) << 11 | ((g * 63 + 127) // 255) << 5 |
                                ((b * 31 + 127) // 255)) for r, g, b in im.getdata())


def source():
    d = open(SRC, "rb").read()
    _, recs = walk(d)
    assert [r["id"] for r, _, _ in recs] == list(IDS), "the source ILB holds other ids"
    for r, raw, px in recs:
        assert r["type"] == 16 and not r["composite"] and (r["w"], r["size"]) == (57, 57 * r["h"] * 2)
    return d, recs


def half(recs):
    """The _BORDER.ILB twins: 29 wide, half height (vanilla's 57x2/50/278 -> 29x1/25/139)."""
    from PIL import Image
    out = []
    for r, raw, px in recs:
        w, h = 29, r["h"] // 2
        im = rgb565_to_img(px, r["w"], r["h"]).resize((w, h), Image.LANCZOS)
        npx = img_to_rgb565(im)
        nraw = raw
        for field, v in ((0, w), (4, h), (21, len(npx)), (29, w), (33, h)):
            nraw = set_dw(nraw, r, field, v)
        out.append((dict(r, w=w, h=h, size=len(npx)), nraw, npx))
    return out


def state(path, recs):
    d = open(path, "rb").read()
    _, have = walk(d)
    ids = [r["id"] for r, _, _ in have]
    if not any(i in IDS for i in ids):
        return d, "absent"
    tail = have[-len(IDS):]
    if [r["id"] for r, _, _ in tail] == list(IDS) and ids.count(199) == 1 and all(
            set_dw(a[1], a[0], 25, 0) == set_dw(b[1], b[0], 25, 0) and a[2] == b[2]
            for a, b in zip(tail, recs)):
        return d, "installed"
    return d, "FOREIGN"


def extract(aowx_border):
    d = open(aowx_border, "rb").read()
    _, recs = walk(d)
    pick = [x for x in recs if x[0]["id"] in IDS]
    assert [r["id"] for r, _, _ in pick] == list(IDS)
    # a standalone ILB: AoWx's 28-byte header, the six records, -1, their pixels
    m = bytearray(d[:28] + b"\xff\xff\xff\xff")
    struct.pack_into("<II", m, 16, 32, 32)
    out = splice(bytes(m), pick)
    os.makedirs(os.path.dirname(SRC), exist_ok=True)
    open(SRC, "wb").write(out)
    print("wrote %s (%d B, sha256 %s)" % (SRC, len(out), hashlib.sha256(out).hexdigest()))


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    g.add_argument("--preview")
    g.add_argument("--extract")
    a = ap.parse_args()
    if a.extract:
        extract(a.extract)
        return
    _src, full = source()
    plan = {FULL: full, HALF: half(full)}
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for path, recs in plan.items():
            for r, _, px in recs:
                fn = os.path.join(a.preview, "%s_%d.png" % (os.path.basename(path)[:-4], r["id"]))
                rgb565_to_img(px, r["w"], r["h"]).save(fn)
        print("previews in", a.preview)
        return
    print("build_bridge_construct_art -- %s" % os.path.join(GAME, "Images"))
    todo = {}
    for path, recs in plan.items():
        d, st = state(path, recs)
        print("  %-12s %s" % (os.path.basename(path), st))
        if st == "FOREIGN":
            sys.exit("ABORT: %s holds ids %d-%d that are not ours" % (path, IDS[0], IDS[-1]))
        if a.apply and st == "absent":
            new = splice(d, recs)
            back = strip(new)
            assert back == d, "the splice does not strip back to the original"
            _, chk = walk(new)
            assert [r["id"] for r, _, _ in chk[-len(IDS):]] == list(IDS)
            todo[path] = new
        if a.undo and st == "installed":
            new = strip(d)
            van = open(VANILLA[path], "rb").read()
            print("    after --undo: %s" % ("vanilla (equals the root copy)" if new == van else
                                          "NOT the root copy (other edits present)"))
            todo[path] = new
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if not todo:
        print("\nnothing to do")
        return
    if os.environ.get("AOW_GAME_DIR"):
        print("  (scratch target: no running game is stopped)")
    else:
        import aowepack_patch
        aowepack_patch.kill_aow()
    for path, new in todo.items():
        with open(path, "r+b") as f:
            f.write(new)
            f.truncate(len(new))
        assert open(path, "rb").read() == new
        print("  wrote %s (%d B)" % (os.path.basename(path), len(new)))
    print("\n%s" % ("APPLIED" if a.apply else "UNDONE"))


if __name__ == "__main__":
    main()
