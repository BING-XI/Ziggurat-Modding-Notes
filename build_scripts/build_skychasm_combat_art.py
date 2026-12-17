#!/usr/bin/env python
r"""
build_skychasm_combat_art.py -- the data half of Age of Wonders X's battlefields for Sky, Clear Sky
and Chasm (AoWx 1.37.426, "New combat maps for sky/clear sky/chasm"; thanks to Inioch).  Code half:
build_skychasm_combat_tc.py (AoWTCPCK.dpl).  Renderer: build_aowx_sky_render.py (AoWEPACK.dpl).

    python build_scripts/build_skychasm_combat_art.py             dry run + state
    python build_scripts/build_skychasm_combat_art.py --apply     write everything below
    python build_scripts/build_skychasm_combat_art.py --undo      remove it again
    python build_scripts/build_skychasm_combat_art.py --extract   refresh the AoWx source copies
                                                                  (reads AoWx's install, read-only)

WHAT IT WRITES
    Images/SKYHEX00.ILB, CHSHEX00.ILB   AoWx's combat water-hexagon libraries for Sky and Chasm:
                                        Waterhex.ILB's 115 shore pieces in Sky / Chasm colours plus
                                        64 fades at 160-223; base frames 140-155 are the renderer's
                                        key pictures (Sky keys 0-7 twice; Chasm keys 12-26), so the
                                        AoWx renderer animates them in battle.  New files: the ids are
                                        their own, nothing collides with Ziggurat's Waterhex.ILB.
    Images/SKYANM00.ILB, CHSANM00.ILB   WaterAnm.ILB clones with most sprites blanked.
    Release/comb_res.pfs records 0x245 (Sky) and 0x246 (Chasm), AoWx's verbatim: class 0x220598
                                        (TWaterCombatHexagonResource), clones of record 0x239 (Water)
                                        with guid 0x00AA0E01 / 0x00AA0B01, tag 3 = 2 / 3, terrain
                                        (tag 7) 0x0E / 0x0B, the two library names, and their
                                        animation frames re-pointed into the blanked clones.  The ids
                                        and guids are free in Ziggurat's comb_res (581 records, ids
                                        0..0x244).  The CRC is repaired.
    TCMaps/BrSkA000..BrSkC000.hsm,      the bridge battlefields over Sky and Chasm: Ziggurat's own
    TCMaps/BrChA000..BrChC000.hsm       BrWa?000.hsm with the water hexagon's guid 0x005A8502 (1206
                                        hexes) replaced by the Sky / Chasm guid -- exactly how AoWx's
                                        six maps differ from its (vanilla) BrWa maps, checked
                                        byte for byte after decompression.  RandomMap builds the name
                                        "Br" + Sk/Ch + A/B/C only once build_skychasm_combat_tc.py is
                                        in; without it a bridge over Sky/Chasm still loads BrWa.
    The ILBs and records come from Modding Resources/Inioch/aowx_sky_combat/ (sha256 manifest,
    made by --extract from AoWx 1.37.433's install), never from AoWx's install at apply time.

COUPLINGS
    * re_tools/mod_manifest.py SHIP_ALSO ships TCMaps/BrSk?000.hsm and BrCh?000.hsm (its
      IGNORE_GLOBS drop *.hsm); the four ILBs ship as ordinary added files.
    * A BrWa?000.hsm change (none so far: they are vanilla) needs --undo / --apply here.
    * No code reads records 0x245/0x246 by id: RandomMap paints a region's terrain and the combat
      map places the water-hexagon resource registered for that terrain (tag 7) with no code change
      (seen in the test copy: open-field Sky and Chasm regions get these hexagons); the bridge maps
      name them by guid.
No RNG, no binary.
"""
import argparse, hashlib, importlib.util, json, os, shutil, struct, sys, zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
MR = os.path.abspath(os.path.join(HERE, ".."))          # Modding Resources (sources live in the dev tree)
SRC = os.path.join(MR, "Inioch", "aowx_sky_combat")
AOWX = os.path.abspath(os.path.join(MR, "..", "..", "..", "Age of Wonders X"))
COMB = os.path.join(GAME, "Release", "comb_res.pfs")
IMAGES = os.path.join(GAME, "Images")
TCMAPS = os.path.join(GAME, "TCMaps")

ILBS = ("SKYHEX00.ILB", "CHSHEX00.ILB", "SKYANM00.ILB", "CHSANM00.ILB")
WATER_REC, WATER_GUID = 0x239, 0x005A8502
RECS = {0x245: dict(guid=0x00AA0E01, t3=2, terr=0x0E, hexlib=b"SKYHEX00.ILB", anm=b"SKYANM00.ILB"),
        0x246: dict(guid=0x00AA0B01, t3=3, terr=0x0B, hexlib=b"CHSHEX00.ILB", anm=b"CHSANM00.ILB")}
MAPS = {"Sk": 0x00AA0E01, "Ch": 0x00AA0B01}
WATER_HEXES = 1206                                       # the water hexagons in each BrWa map
CFS = b"CFS\x00\x02"


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_scratch = os.environ.pop("AOW_GAME_DIR", None)         # the borrowed modules find their helpers in
E = _load("build_embrittle_pfs.py", "_emb")             # the dev tree; .pfs splice machinery
if _scratch is not None:                                # (insert/remove/CRC -- none of it reads GAME)
    os.environ["AOW_GAME_DIR"] = _scratch
sys.path.insert(0, os.path.join(MR, "re_tools"))
import pfs                                              # noqa: E402  (bodies with a class word)
from aowepack_patch import kill_aow                     # noqa: E402

if os.environ.get("AOW_GAME_DIR"):                      # a scratch copy locks no live file
    kill_aow = lambda: None                             # noqa: E731


def sha(b):
    return hashlib.sha256(b).hexdigest()


def find_ci(folder, name):
    """the file's real path in `folder`, matching case-insensitively (Linux), or the plain join"""
    try:
        hits = [f for f in os.listdir(folder) if f.lower() == name.lower()]
    except OSError:
        hits = []
    return os.path.join(folder, hits[0]) if len(hits) == 1 else os.path.join(folder, name)


# ------------------------------------------------------------------ sources
def derived_record(water, spec):
    """Ziggurat's Water record 0x239 renamed as AoWx renamed it (everything but the animation
    frame ids, which AoWx re-pointed into the blanked clone)."""
    b = bytes(water)
    assert b.count(struct.pack("<I", WATER_GUID)) == 1, "record 0x239 is not the Water resource"
    b = b.replace(struct.pack("<I", WATER_GUID), struct.pack("<I", spec["guid"]))
    b = b.replace(b"WATERHEX.ILB", spec["hexlib"]).replace(b"WATERANM.ILB", spec["anm"])
    b = bytearray(b)
    f = pfs.parse_dir(bytes(water), top=True)
    assert f[3] == b"\x06\x00\x00\x00" and f[7] == bytes.fromhex("0100000000fe"), "Water's tag 3 / 7 moved"
    i3, i7 = b.find(f[3]), b.find(f[7])
    b[i3] = spec["t3"]
    b[i7 + 4] = spec["terr"]
    return bytes(b)


def check_against_water(body, water, spec):
    """AoWx's record must be Ziggurat's Water record renamed, except animation frame ids (the
    frame byte three after each animation library name)."""
    want = derived_record(water, spec)
    if len(want) != len(body):
        return "length %d, Water-derived %d" % (len(body), len(want))
    frames, j = set(), want.find(spec["anm"])
    while j >= 0:
        frames.add(j + len(spec["anm"]) + 3)            # <name> 00 <flag> 04 <frame id>
        j = want.find(spec["anm"], j + 1)
    for i in range(len(body)):
        if body[i] != want[i] and i not in frames:
            return "differs from Ziggurat's Water record at +%d" % i
    return None


def load_sources():
    man = json.load(open(os.path.join(SRC, "manifest.json")))
    out = {}
    for name, info in man["files"].items():
        b = open(os.path.join(SRC, name), "rb").read()
        if sha(b) != info["sha256"]:
            sys.exit("ABORT: %s does not match its manifest" % name)
        out[name] = b
    return man, out


def extract():
    """Copy AoWx's four ILBs and two comb_res records into SRC (AoWx's install is only read)."""
    ver = open(os.path.join(AOWX, "AoWx.version")).read().strip()
    os.makedirs(SRC, exist_ok=True)
    man = {"aowx_version": ver, "source": "Age of Wonders X install (read-only)", "files": {}}
    for n in ILBS:
        b = open(find_ci(os.path.join(AOWX, "Images"), n), "rb").read()
        open(os.path.join(SRC, n), "wb").write(b)
        man["files"][n] = {"sha256": sha(b), "length": len(b)}
    recs = {rid: body for rid, body in pfs.parse_index(open(find_ci(os.path.join(AOWX, "Release"),
                                                                       "comb_res.pfs"), "rb").read())}
    for rid, spec in RECS.items():
        b = recs[rid]
        n = "comb_res_%04x.bin" % rid
        open(os.path.join(SRC, n), "wb").write(b)
        man["files"][n] = {"sha256": sha(b), "length": len(b), "record": rid}
    json.dump(man, open(os.path.join(SRC, "manifest.json"), "w"), indent=1)
    print("extracted to %s (AoWx %s): %s" % (SRC, ver, ", ".join(sorted(man["files"]))))


# ------------------------------------------------------------------ targets
def map_inner(path):
    raw = open(path, "rb").read()
    if raw[:5] != CFS:
        sys.exit("ABORT: %s is not a CFS map" % path)
    return zlib.decompress(raw[5:])


def bridge_maps():
    """{filename: inner bytes} of the six maps, derived from Ziggurat's own BrWa maps."""
    out = {}
    for v in "ABC":
        src = find_ci(TCMAPS, "BrWa%s000.hsm" % v)
        inner = map_inner(src)
        old = struct.pack("<I", WATER_GUID)
        if inner.count(old) != WATER_HEXES:
            sys.exit("ABORT: %s holds %d water guids, expected %d" % (src, inner.count(old), WATER_HEXES))
        for tag, guid in MAPS.items():
            out["Br%s%s000.hsm" % (tag, v)] = inner.replace(old, struct.pack("<I", guid))
    return out


def state(srcs):
    rows, d = [], E.read(COMB)
    base, _ent, _ws, span = E.records(d)
    water = E.body_of(d, base, span, WATER_REC)
    for n in ILBS:
        p = find_ci(IMAGES, n)
        st = "absent" if not os.path.exists(p) else \
            "ours" if open(p, "rb").read() == srcs[n] else "FOREIGN"
        rows.append(("Images/" + n, st))
    for rid, spec in RECS.items():
        body = srcs["comb_res_%04x.bin" % rid]
        why = check_against_water(body, water, spec)
        if why:
            sys.exit("ABORT: AoWx record %#x vs Ziggurat's Water record: %s" % (rid, why))
        st = "absent" if rid not in span else \
            "ours" if E.body_of(d, base, span, rid) == body else "FOREIGN"
        rows.append(("comb_res.pfs record %#x" % rid, st))
    for n, inner in bridge_maps().items():
        p = find_ci(TCMAPS, n)
        st = "absent" if not os.path.exists(p) else "ours" if map_inner(p) == inner else "FOREIGN"
        rows.append(("TCMaps/" + n, st))
    return rows, d, water


def apply(srcs, undo):
    rows, d, water = state(srcs)
    if any(st == "FOREIGN" for _n, st in rows):
        sys.exit("ABORT: a target holds something that is not this build")
    kill_aow()
    out = d
    for rid in sorted(RECS):
        cur = E.records(out)[3]
        if undo and rid in cur:
            out = E.remove(out, rid)
        elif not undo and rid not in cur:
            body = srcs["comb_res_%04x.bin" % rid]
            out, got = E.insert(out, rid, WATER_REC, lambda _donor, b=body: b)
            assert got == body
    if out is not d:
        out = E.fix_crc(bytearray(out))
        ob, _e, _w, osp = E.records(d)
        nb, _e2, _w2, nsp = E.records(out)
        for rid in set(osp) & set(nsp):
            assert E.body_of(d, ob, osp, rid) == E.body_of(out, nb, nsp, rid), "record %#x changed" % rid
        assert (set(nsp) ^ set(osp)) <= set(RECS)
        open(COMB, "wb").write(out)
    for n in ILBS:
        p = find_ci(IMAGES, n)
        if undo:
            if os.path.exists(p):
                os.remove(p)
        elif not os.path.exists(p):
            open(os.path.join(IMAGES, n), "wb").write(srcs[n])
    for n, inner in bridge_maps().items():
        p = find_ci(TCMAPS, n)
        if undo:
            if os.path.exists(p):
                os.remove(p)
        elif not os.path.exists(p):
            open(os.path.join(TCMAPS, n), "wb").write(CFS + zlib.compress(inner, 9))
    rows2, _d, _w = state(srcs)
    want = "absent" if undo else "ours"
    bad = [n for n, st in rows2 if st != want]
    assert not bad, "not %s after the write: %s" % (want, bad)
    back = open(COMB, "rb").read()
    assert zlib.crc32(back[4:]) & 0xFFFFFFFF == E.PFS_RESIDUE, "comb_res.pfs CRC invalid"


def main():
    ap = argparse.ArgumentParser(description="AoWx Sky/Chasm battlefields: data")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    g.add_argument("--extract", action="store_true")
    a = ap.parse_args()
    if a.extract:
        extract()
        return
    man, srcs = load_sources()
    print("build_skychasm_combat_art -- %s (AoWx %s data)" % (GAME, man["aowx_version"]))
    rows, _d, _w = state(srcs)
    for n, st in rows:
        print("  %-36s %s" % (n, st))
    sts = {st for _n, st in rows}
    print("state: %s" % ("INSTALLED" if sts == {"ours"} else "ABSENT" if sts == {"absent"} else "MIXED"))
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    apply(srcs, a.undo)
    print("\n%s" % ("APPLIED" if a.apply else "UNDONE"))


if __name__ == "__main__":
    main()
