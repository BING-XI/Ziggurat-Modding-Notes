#!/usr/bin/env python3
r"""
build_aowx_sky_art.py -- Age of Wonders X's Sky pictures and its Clear Sky hexagons in
Release/Release.hss (2026-11-19, owner: "pull in AoWx's graphics for sky and chasm terrains").

WHAT
  * The 8 Sky hexagons (terrain 0x0E, guids 0x18-0x1F, the same guids in both mods) get AoWx's tile
    pictures: brighter mottled blue with crisp stars.  Each hexagon's embedded tile library (tag 8,
    2610 bytes) is swapped for AoWx's whole, same length, so no offset moves; AoWx encodes the rows
    with different transparent runs, which is why the library is swapped rather than re-skinned.
    The record around it is byte-identical in both mods (checked here on every run).
  * Clear Sky: AoWx's 4 Clear Sky hexagons are appended verbatim -- terrain 0x0E (same movement and
    rules as Sky), guids 0x5A1B0001-4 (AoWx's, so maps carry over between the mods), edit id 11,
    grid slots 74-77 (free in Ziggurat between Sky's 66-73 and Border's 78; a slot already taken
    would free its holder, 09-terrain-movement.md section 7, so the script aborts on one).
  * Chasm needs nothing: its 15 pictures are already AoWx's, pixel for pixel.
  These pictures are the keys build_aowx_sky_render.py's renderer replaces with moving stars and
  clouds; without the renderer they show as they are.

SOURCE  Modding Resources/Inioch/aowx_sky/ (re_tools/aowx_sky_extract.py from AoWx 1.37.433), each
  file checked against its manifest sha256.

CONTAINER  The Sky swap is in place.  The Clear Sky records go through build_hss_addresource.py's
  rebuild(): appended to the child table (cids continue the dense run), every root tag past the
  child table bumped, CRC-32 repaired (re_tools/hss_crc.py); verify() re-parses and proves no other
  child moved.

COUPLINGS
  * build_skychasm_edges.py builds its water fades and curtain tips from the FIRST Sky tile in this
    file, and build_stygia_tint.py builds its purple twins of those fades: after this script
    (either direction) undo build_stygia_tint.py, re-run build_skychasm_edges.py --apply, then
    build_stygia_tint.py --apply.
  * build_sky_dense_retire.py owns Sky variant 7 (guid 0x1F): with this applied it reports "neither"
    and refuses.  Undo this first; ORIG below is the tile it leaves.
  * build_sky_parallax.py keys on the 8 Sky pictures it finds here when it is built; the renderer
    replaces it (build_aowx_sky_render.py).
  * The Sky brush picks among all terrain-0x0E hexagons unless build_clear_sky_brush.py is applied:
    apply both, or the editor and terrain changes scatter Clear Sky through Sky.

--undo writes Ziggurat's own 8 Sky libraries back (ORIG, embedded) and drops the 4 records.
Dry run by default; --apply; --undo.  Close AoWzEd.exe first (it locks the file).
"""
import argparse, base64, hashlib, json, os, struct, sys, zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import build_hss_addresource as ba  # noqa: E402
import hss_crc  # noqa: E402

GAME = ba.GAME
HSS = ba.HSS
SRC = os.path.join(GAME, "Modding Resources", "Inioch", "aowx_sky")
SKY_GUIDS = list(range(0x18, 0x20))
CLEAR_GUIDS = [0x5A1B0001 + i for i in range(4)]
CLEAR_SLOTS = [74, 75, 76, 77]
EDIT_SKY = 11
LIB_LEN = 2610
ORIG_SHA = "78864eb2d2af7f94"          # Ziggurat's 8 Sky libraries, guid order, as of 2026-11-19
ORIG = zlib.decompress(base64.b64decode("""
eNqtXE2vZEeRLUPjTltgMZbHQpZlkbuMxVgUmsU8iQXdYkGmYGw9DQgQEiMxi1GVhJEssUbM7HqEF/Av7BH8kOaf0LMYsYd7
M+PEOXGrYcN7rdfvqyrvzczIiBMnTtxH/TtPT29/+L3T6Zff/MrpdPrV9vn110/x8Q/b5+fL9t+3f/LTj95/+t0Pv7Z9/9VT
/njl96+tb+KPr6yfv/ybD79/fMP44fbz77/6vT/7x9fm7947tWrWbZhtX8f8V6rVvv2u1PV9q/vr/nm+/t3t9WX7zfbq7a/b
R53v9O9t+5vZ/vf9Pe+e/mW+553TPvYac77OcCW+c7+LNcL++m/M933l5K/Z3rdeMX/2zz5fve5gWJv3sb/nm/O9b5/M77P7
lfz1fuf4t89mzWF+3d73rfn+t07737rJLOco+HoxXHX4HaxZbN9t7/32HOPNU7dSjyNgLdYMOldizWGtwpzLm6fvzHG+fNr/
0ubqrv2J123vv5iMvP3sK4G7Xau2jfHhHOuNuRdlzrbMq7faY2ZrnXuszlpr3OfFf7f9dhvn3+Z4X9zmuOYzV2uOUyrvDnPH
125Y/+7jDbv6vn/x9IM55uvTxuZ1pxX2+a7i8+9c8bpm13GXGG37vPpvt2ts4/14jltOc97W1j6t+/Tv1hVpGTavWNxm10o8
O1995HVH+7qW07/PsV894fUYyXTuy759BrzS3GmswrnPu1//+31s4/7HHP/RKazULWStt69TxVqs+8b9LetbdmyxPrq7+zUe
nf5zXuNzJz0L606bjNDiWrFidVmln+OKcfvcA+y0X3kbf59L8fc0v+f9bkusy5g7vs7SusbyJvsYzc9Sc0u3OZvL3JPhVmg2
18vWuOZXwYqYxb77GWg+UnG7b7X4NWQ+8/Wdvsi4Xn3dDXbGx7ie4atKxdX8nud8RvwcvmmdY7/i3D1fr31/mnsPnNt9xC89
va5Xur+wWM8S3+9recHJdJvA6b7Mc/xI7LdVnIbiPqH4ScWI6y+lyn1sn8/O2H+c+90/XuYcXo2z19x+4OVo/dgJH9O9xLrT
wnMSO+I2uI0Jf2ERsZq/r/tO+p3jviLCFfGVa56xNtt48G1ucbEy9GlNVhnfLXujn4ZnXb6N/jc8gkQPzMstNax8rexH99dz
kzO+j4PYUCrPHewTI8c+4ZzCL/n854y3MRivrBILGKNN+ACcSbcyw7rt47wpsRNR+jLtukfELr4bhaOEv7EZOxG/h2ALrNiQ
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
"""))


def load_source():
    man = json.load(open(os.path.join(SRC, "manifest.json")))
    def get(fn):
        b = open(os.path.join(SRC, fn), "rb").read()
        if hashlib.sha256(b).hexdigest() != man["hss"][fn]["sha256"]:
            sys.exit("ABORT: %s does not match its manifest" % fn)
        return b
    sky = [get("sky_ilb_%02x.bin" % g) for g in SKY_GUIDS]
    clear = [get("clear_%08x.bin" % g) for g in CLEAR_GUIDS]
    return man["aowx_version"], sky, clear


def sky_libs(d, h):
    """guid -> (abs offset of the embedded library, its bytes) for the 8 Sky hexagons"""
    info = {i["resid"]: i for i in h.all_info()}
    out = {}
    for g in SKY_GUIDS:
        i = info.get(g)
        if not i or i["cls"] != 0x20153 or i["terr"] != 0x0E:
            sys.exit("ABORT: Sky hexagon guid %#x not found as class 0x20153 terrain 0x0E" % g)
        j = d.find(b"\x04ILB\x00", i["start"], i["end"])
        n = struct.unpack_from("<I", d, j + 20)[0]
        if n != LIB_LEN:
            sys.exit("ABORT: Sky guid %#x library is %d bytes, not %d" % (g, n, LIB_LEN))
        out[g] = (j, bytes(d[j:j + n]), bytes(d[i["start"]:j]), bytes(d[j + n:i["end"]]))
    return out


def main():
    ap = argparse.ArgumentParser(description="AoWx Sky pictures + Clear Sky hexagons in Release.hss")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    assert hashlib.sha256(ORIG).hexdigest().startswith(ORIG_SHA) and len(ORIG) == 8 * LIB_LEN
    ver, sky_x, clear_x = load_source()
    sky_z = [ORIG[k * LIB_LEN:(k + 1) * LIB_LEN] for k in range(8)]
    d = open(HSS, "rb").read()
    print("build_aowx_sky_art -- %s (AoWx %s pictures)" % (HSS, ver))
    if not hss_crc.verify(d):
        sys.exit("ABORT: Release.hss already has a bad CRC -- find out why first")
    h = ba.Hss(d)
    libs = sky_libs(d, h)
    states = []
    for k, gd in enumerate(SKY_GUIDS):
        cur = libs[gd][1]
        st = "ziggurat" if cur == sky_z[k] else "aowx" if cur == sky_x[k] else None
        if st is None:
            sys.exit("ABORT: Sky guid %#x holds a picture that is neither Ziggurat's nor AoWx's" % gd)
        states.append(st)
    # the record around the library must match AoWx's, or AoWx's library may not fit it
    for k, gd in enumerate(SKY_GUIDS):
        if len(sky_x[k]) != LIB_LEN:
            sys.exit("ABORT: AoWx library for %#x is %d bytes" % (gd, len(sky_x[k])))
    infos = h.all_info()
    by_guid = {i["resid"]: i for i in infos}
    present = [gd for gd in CLEAR_GUIDS if gd in by_guid]
    for k, gd in enumerate(present):
        i = by_guid[gd]
        if d[i["start"]:i["end"]] != clear_x[CLEAR_GUIDS.index(gd)]:
            sys.exit("ABORT: Clear Sky guid %#x is present but not AoWx's record" % gd)
    if present and len(present) != 4:
        sys.exit("ABORT: only %d of the 4 Clear Sky hexagons are present" % len(present))
    taken = {i["gridpos"]: i for i in infos if i["editid"] == EDIT_SKY and i["resid"] not in CLEAR_GUIDS}
    for s in CLEAR_SLOTS:
        if s in taken:
            sys.exit("ABORT: edit id %d grid slot %d is taken by guid %#x" % (EDIT_SKY, s, taken[s]["resid"]))
    sst = states[0] if len(set(states)) == 1 else "MIXED " + " ".join(states)
    print("  Sky pictures: %s" % sst)
    print("  Clear Sky hexagons: %s" % ("present" if present else "absent"))
    want_x = a.apply or not a.undo
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return 0
    if a.apply and sst == "aowx" and present:
        print("\nalready applied -- nothing to do"); return 0
    if a.undo and sst == "ziggurat" and not present:
        print("\nalready undone -- nothing to do"); return 0
    out = bytearray(d)
    for k, gd in enumerate(SKY_GUIDS):
        j = libs[gd][0]
        out[j:j + LIB_LEN] = sky_x[k] if a.apply else sky_z[k]
    out = bytes(out)
    h2 = ba.Hss(out)
    added = 0
    if a.apply and not present:
        new = [("clear %#x" % gd, clear_x[k], None, 0x0E, gd) for k, gd in enumerate(CLEAR_GUIDS)]
        out, _growth = ba.rebuild(out, h2, h2.all_info(), new)
        added = 4
    elif a.undo and present:
        keep = [i for i in h2.all_info() if i["resid"] not in CLEAR_GUIDS]
        out, _growth = ba.rebuild(out, h2, keep, [])
        added = -4
    out = hss_crc.fix(out)
    # verify: child count, CRC, every non-Sky child unchanged, the Sky libraries as intended
    old_i = {i["cid"]: d[i["start"]:i["end"]] for i in h.all_info() if i["resid"] not in SKY_GUIDS}
    h3 = ba.Hss(out)
    new_i = {i["cid"]: out[i["start"]:i["end"]] for i in h3.all_info() if i["resid"] not in SKY_GUIDS}
    assert hss_crc.verify(out), "CRC does not verify"
    assert len(h3.all_info()) - len(h.all_info()) == added
    for cid, blob in old_i.items():
        if blob in [clear_x[k] for k in range(4)] and a.undo:
            continue
        assert new_i.get(cid) == blob, "child %d changed" % cid
    libs3 = sky_libs(out, h3)
    for k, gd in enumerate(SKY_GUIDS):
        assert libs3[gd][1] == (sky_x[k] if a.apply else sky_z[k])
        assert libs3[gd][2:] == libs[gd][2:], "record around Sky guid %#x changed" % gd
    try:
        open(HSS, "wb").write(out)
    except PermissionError:
        sys.exit("LOCKED -- close AoWz.exe / AoWzEd.exe and retry")
    print("\n%s (%d -> %d bytes, %d children)" % ("APPLIED" if a.apply else "UNDONE", len(d), len(out),
                                                 len(h3.all_info())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
