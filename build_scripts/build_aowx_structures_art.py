#!/usr/bin/env python3
r"""
build_aowx_structures_art.py -- the pictures AoWx's new structures need (2026-12-10, owner: "Yes, add
them", AoWx's structures on the editor's Tiles > AoWx page).  build_aowx_structures_hss.py's records
name them.  Images/ only; no other file is touched.

WHAT  AoWx 1.37.434's art, byte for byte at full size, at AoWx's image ids so his records resolve:
    BORDER.ILB    + 35 side-panel strips, ids 175-198 and 205-215 (Picture16, 57 wide); ids 199-204
                    are already AoWx's own (build_bridge_construct_art.py)
    Str_bldg.ILB  + 12 building sprites, ids 30-41 (RLESprite16)
    Str_custom.ILB, Str_bldM2.ilb, STR_FARM2.ILB, PRO_EAGL.ILB   AoWx-only libraries, copied whole
  and the half-size twins the engine loads at low resolutions (Zig notes/07-ui.md section 7.1), which
  AoWx left out:
    _BORDER.ILB   the 35 strips at 29 wide, half height, Lanczos (as build_bridge_construct_art.py)
    _Str_bldg.ILB the 12 sprites halved by re_tools/ilb_sprite16.halve
    _Str_custom.ILB, _Str_bldM2.ilb, _STR_FARM2.ILB, _PRO_EAGL.ILB   new, every sprite halved
  Every other library the structures name (Str_node, MG_SOR, Str_aren, Str_tele, Pro_gate, Smoke,
  Effects\Destr ...) is the same file in both mods, or Ziggurat's redraw (Str_wtwr, STR_FARM) holds
  every id AoWx's does.

SOURCE  AoWx's install beside the game root (<game root>/../Age of Wonders X/Images) or AOWX_DIR,
  each file checked against SOURCES' sha256.  Read only.

THE SPLICE  As build_bridge_construct_art.py: records go before the directory's closing -1, pixels
  after the last byte, imgdir and filelen grow, no existing offset moves.  --undo strips them again
  while they are the last records and the last pixels (so undo this before
  build_bridge_construct_art.py), and deletes the new files.

WRITE  Each file is written new and renamed into place: a running game keeps the files it opened.
    python build_scripts/build_aowx_structures_art.py            dry run + state
    python build_scripts/build_aowx_structures_art.py --apply
    python build_scripts/build_aowx_structures_art.py --undo
"""
import argparse, hashlib, os, shutil, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import ilb  # noqa: E402
import ilb_sprite16 as S  # noqa: E402

AOWX = os.environ.get("AOWX_DIR") or os.path.join(GAME, "..", "..", "Age of Wonders X")
SOURCES = {
    "BORDER.ILB":     "5e2075a33bbce5000b9f69143fcb10133e7c0e3c384e0a310accf0c8e78930ac",
    "Str_bldg.ILB":   "da053bc5d1a9825fe1bae1161b7423c676ba9ab9d4e44c43b1c3750896544fd1",
    "Str_custom.ILB": "378d43c8980df0525b9bc9a7be6f222717b9674ee08ac7530e70f6c50962d1ad",
    "Str_bldM2.ilb":  "13bc2e5cce096ae22d26a72935ecd61f03a261ecf625d81e45d2ba5ab5cf98ad",
    "STR_FARM2.ILB":  "732abf5c0345ed3393f2314bcfeafb07e85fdf55f3105220281394e89cf81b08",
    "PRO_EAGL.ILB":   "0b7e663f43dfefa22f9c437b5fd3493c013ebbed9b5c6804121da80a0780312e",
}
APPEND = {
    "BORDER.ILB": tuple(range(175, 199)) + tuple(range(205, 216)),
    "Str_bldg.ILB": tuple(range(30, 42)),
}
NEW = ("Str_custom.ILB", "Str_bldM2.ilb", "STR_FARM2.ILB", "PRO_EAGL.ILB")
END = b"\xff\xff\xff\xff"
# dword offsets after a record's name (info 3, no composite): Picture16 and RLESprite16 share the first
W, H, SIZE, OFF, TOTW, TOTH = 0, 4, 21, 25, 29, 33
CLIPW, CLIPH, CLIPX, CLIPY, KEY = 49, 53, 57, 61, 65


def images_dir():
    return os.path.join(GAME, "Images")


def path_of(name, folder=None):
    """the existing file of that name (case-insensitively), else the name as given"""
    folder = folder or images_dir()
    for f in os.listdir(folder):
        if f.lower() == name.lower():
            return os.path.join(folder, f)
    return os.path.join(folder, name)


def walk(d):
    """-> [(rec, raw directory bytes, pixels)] of an ILB with no composites and no palettes"""
    p = ilb.parse(d)
    h = p["hdr"]
    assert p["dir_consumed"] == p["dir_end"] == h["imgdir"] and h["filelen"] == len(d), "ILB layout"
    assert d[h["imgdir"] - 4:h["imgdir"]] == END and h["npal"] == 0, "ILB directory"
    ims = p["images"]
    out = []
    for k, r in enumerate(ims):
        end = ims[k + 1]["dir_off"] if k + 1 < len(ims) else h["imgdir"] - 4
        raw = d[r["dir_off"]:end]
        assert not r["composite"] and r["info"] == 3 and r["type"] in (16, 17), (r["id"], r["type"])
        assert len(raw) == 13 + len(r["name"]) + (53 if r["type"] == 16 else 77), "record length"
        assert dw(raw, r, OFF) == r["offset"]
        out.append((r, raw, d[h["imgdir"] + r["offset"]:h["imgdir"] + r["offset"] + r["size"]]))
    return out


def dw(raw, rec, field):
    return struct.unpack_from("<I", raw, 13 + len(rec["name"]) + field)[0]


def set_dw(raw, rec, field, v):
    b = bytearray(raw)
    struct.pack_into("<I", b, 13 + len(rec["name"]) + field, v)
    return bytes(b)


def splice(d, recs):
    h = ilb.parse(d)["hdr"]
    imgdir, data = h["imgdir"], d[h["imgdir"]:]
    new_dir, new_data = b"", b""
    for rec, raw, px in recs:
        new_dir += set_dw(raw, rec, OFF, len(data) + len(new_data))
        new_data += px
    out = bytearray(d[:imgdir - 4] + new_dir + END + data + new_data)
    struct.pack_into("<II", out, 16, imgdir + len(new_dir), len(out))
    return bytes(out)


def strip(d, ids):
    recs = walk(d)
    ours = recs[-len(ids):]
    assert [r["id"] for r, _, _ in ours] == list(ids), "our records are not the last ones"
    h = ilb.parse(d)["hdr"]
    cut_dir = sum(len(raw) for _, raw, _ in ours)
    cut_data = sum(len(px) for _, _, px in ours)
    assert ours[0][0]["offset"] + cut_data == h["filelen"] - h["imgdir"], "our pixels are not the tail"
    out = bytearray(d[:ours[0][0]["dir_off"]] + END + d[h["imgdir"]:len(d) - cut_data])
    struct.pack_into("<II", out, 16, h["imgdir"] - cut_dir, len(out))
    return bytes(out)


def half(rec, raw, px):
    """the record and pixels for the `_` twin"""
    if rec["type"] == 16:
        from PIL import Image
        import build_bridge_construct_art as B
        w, h = (rec["w"] + 1) // 2, (rec["h"] + 1) // 2
        npx = B.img_to_rgb565(B.rgb565_to_img(px, rec["w"], rec["h"]).resize((w, h), Image.LANCZOS))
        fields = ((W, w), (H, h), (SIZE, len(npx)), (TOTW, (rec["totw"] + 1) // 2), (TOTH, (rec["toth"] + 1) // 2))
    else:
        key = rec["transparent"]
        rows, used = S.decode(px, rec["clipw"], rec["cliph"], key)
        assert used == len(px) and S.encode(rows, key) == px, "sprite %d does not round-trip" % rec["id"]
        w, h, cx, cy, nrows = S.halve(rows, rec["w"], rec["h"], rec["clipx"], rec["clipy"], key)
        npx = S.encode(nrows, key)
        fields = ((W, w), (H, h), (SIZE, len(npx)), (TOTW, (rec["totw"] + 1) // 2),
                  (TOTH, (rec["toth"] + 1) // 2), (CLIPW, len(nrows[0])), (CLIPH, len(nrows)),
                  (CLIPX, cx), (CLIPY, cy))
    assert rec["xsh"] == rec["ysh"] == 0
    nraw = raw
    for f, v in fields:
        nraw = set_dw(nraw, rec, f, v)
    return dict(rec, w=w, h=h, size=len(npx)), nraw, npx


def empty_like(d):
    """an ILB with d's 28-byte header and no records"""
    m = bytearray(d[:28] + END)
    struct.pack_into("<II", m, 16, 32, 32)
    return bytes(m)


def sources():
    out = {}
    for name, sha in SOURCES.items():
        p = path_of(name, os.path.join(AOWX, "Images"))
        if not os.path.isfile(p):
            sys.exit("ABORT: %s not found (set AOWX_DIR to AoWx's install)" % p)
        d = open(p, "rb").read()
        if hashlib.sha256(d).hexdigest() != sha:
            sys.exit("ABORT: %s is not AoWx 1.37.434's (sha256 differs)" % p)
        out[name] = d
    return out


def plan(src):
    """-> {target path: (current bytes or None, wanted bytes, label)}"""
    out = {}
    for name, ids in APPEND.items():
        pick = {r["id"]: (r, raw, px) for r, raw, px in walk(src[name]) if r["id"] in ids}
        assert sorted(pick) == sorted(ids), "%s: AoWx's ids changed" % name
        recs = [pick[i] for i in ids]
        for twin, make in ((name, lambda x: x), ("_" + name, lambda x: half(*x))):
            p = path_of(twin)
            cur = open(p, "rb").read()
            have = walk(cur)
            present = [r["id"] for r, _, _ in have if r["id"] in ids]
            if present:
                base = strip(cur, ids)
            else:
                base = cur
                clash = [r["id"] for r, _, _ in have if r["id"] in ids]
                assert not clash, "%s already holds ids %s" % (twin, clash)
            out[p] = (cur, splice(base, [make(x) for x in recs]), "%d records" % len(ids))
    for name in NEW:
        full = src[name]
        out[path_of(name)] = (_read(path_of(name)), full, "new, AoWx's file")
        hd = splice(empty_like(full), [half(*x) for x in walk(full)])
        out[path_of("_" + name)] = (_read(path_of("_" + name)), hd, "new, generated")
    return out


def _read(p):
    return open(p, "rb").read() if os.path.isfile(p) else None


def write(p, data):
    tmp = p + ".aowxart.tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    if os.path.isfile(p):
        shutil.copymode(p, tmp)
    os.replace(tmp, p)


def main():
    ap = argparse.ArgumentParser(description="pictures of AoWx's new structures")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    print("build_aowx_structures_art -- %s" % images_dir())
    src = sources()
    P = plan(src)
    states = {}
    for p, (cur, want, label) in P.items():
        if cur is None:
            st = "absent"
        elif cur == want:
            st = "installed"
        else:
            name = os.path.basename(p)
            ids = APPEND.get(name.lstrip("_"))
            if ids is None:
                ids = next((v for k, v in APPEND.items() if k.lower() == name.lstrip("_").lower()), None)
            st = "absent" if ids and not any(r["id"] in ids for r, _, _ in walk(cur)) else "DIFFERS"
        states[p] = st
        print("  %-16s %-9s %s (%d -> %d bytes)" % (os.path.basename(p), st, label, len(cur or b""), len(want)))
    # every id AoWx's full-size file has, the planned file has too
    for name in list(APPEND) + list(NEW):
        have = {r["id"] for r, _, _ in walk(P[path_of(name)][1])}
        assert {r["id"] for r, _, _ in walk(src[name])} <= have, name
        twin = {r["id"]: r for r, _, _ in walk(P[path_of("_" + name)][1])}
        for r, _, _ in walk(src[name]):
            if r["id"] in APPEND.get(name, ()) or name in NEW:
                assert twin[r["id"]]["w"] == (r["w"] + 1) // 2, (name, r["id"])
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return 0
    if "DIFFERS" in states.values():
        sys.exit("ABORT: a file differs from both its state before and after this script")
    if a.apply:
        todo = [p for p, s in states.items() if s == "absent"]
        for p in todo:
            write(p, P[p][1])
        print("\nAPPLIED (%d files written)" % len(todo))
    else:
        n = 0
        for p, s in states.items():
            if s != "installed":
                continue
            name = os.path.basename(p)
            ids = next((v for k, v in APPEND.items() if k.lower() == name.lstrip("_").lower()), None)
            if ids:
                write(p, strip(open(p, "rb").read(), ids))
            else:
                os.remove(p)
            n += 1
        print("\nUNDONE (%d files)" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
