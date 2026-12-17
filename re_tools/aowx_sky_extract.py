#!/usr/bin/env python3
r"""
aowx_sky_extract.py -- copy Age of Wonders X's Sky / Clear Sky / Chasm art and renderer out of an AoWx
install into a folder the Ziggurat build scripts read (2026-11-19).

    python3 -B aowx_sky_extract.py <AoWx folder> [<out folder>]

Default out folder: Modding Resources/Inioch/aowx_sky/ (not published: publish_notes.py copies only
Zig notes, build_scripts and re_tools).  Writes one file per block plus manifest.json (AoWx version,
sha256 of the source files, the source VA of every block).  Refuses a source whose blocks are not
where 1.37.433 keeps them (the SKY2 label, the jump stubs, the key-tile size), so a later AoWx
release fails loudly here instead of feeding a build script shifted bytes.

From AoWEPACK.dll (AoWx's renamed AoWEPACK.dpl; base 0x55700000, no rebase in the file):
    sky2.bin      0x558CB000..0x558CBCE5  the "SKY2"-labelled per-pixel renderer (entry +0x10)
    hand.bin      0x558DB000..0x558DB65B  boundary handlers: water shore / void-twin unmix
    hfind.bin     0x558DBF40..0x558DBF5F  "is this map object a hexagon" helper
    tables.bin    0x558CC000..0x558CD000  row spans, cloud / nebula / crack / twinkle / flicker
                                          curves, colours, below-level weights
    keys.bin      0x558CD000 + 27 x 0x840 the tile pictures the renderer keys on: 8 Sky, 4 Clear
                                          Sky, 15 Chasm, each the 1056 hexagon pixels in row order
    sectors.bin   0x558DBB00..0x558DBF20  per hexagon pixel: the neighbour-direction bits it faces
    cloud.bin     0x5588C000 + 0x10000    256 x 256 tileable cloud noise
    crack.bin     0x5589C000 + 0x10000    256 x 256 crack texture (Chasm lightning)
From Release/Release.hss:
    sky_ilb_<guid>.bin   the embedded tile library of each of the 8 Sky hexagons (guids 0x18-0x1F)
    clear_<guid>.bin     the 4 Clear Sky hexagon resource records, class dword first
                         (guids 0x5A1B0001-4, edit id 11, grid slots 74-77)
The edges (manifest "edges"; build_aowx_sky_edges.py):
    hextrans_void.ilb    Images/HEXTRANS.ILB 112-129 ("zsky_trans") and 236-253 ("zsky_trans1"), the
                         void-twin edges, as a stand-alone ILB holding only those records
    waterhex_wedge.ilb   Images/Waterhex.ILB 256-543 ("zsky_wedge"), the water-shore wedges
    icehex_clear.ilb     Images/IceHex.ILB 224-255 ("zsky_iceshore", the Clear Sky set), ice shelf
                         pieces an Ice hex draws toward Clear Sky
    edges_twin.bin       AoWEPACK.dll 0x558E1230..0x558E1600, the void-twin caves (source of the
                         transcription; not read by the build)
    edges_water.bin      AoWEPACK.dll 0x558E1E10..0x558E2063, the water-shore caves (same)
"""
import hashlib, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "build_scripts"))
import build_hss_addresource as ba  # noqa: E402  (Hss walker; importing runs nothing)
import hexfield as hf  # noqa: E402

BASE = 0x55700000
BLOCKS = [  # name, va, length
    ("sky2", 0x558CB000, 0xCE5),
    ("hand", 0x558DB000, 0x65B),
    ("hfind", 0x558DBF40, 0x1F),
    ("tables", 0x558CC000, 0x1000),
    ("keys", 0x558CD000, 27 * 0x840),
    ("sectors", 0x558DBB00, 0x420),
    ("cloud", 0x5588C000, 0x10000),
    ("crack", 0x5589C000, 0x10000),
]
EDGE_IMAGES = [  # out file, AoWx Images file, ids
    ("hextrans_void.ilb", "HEXTRANS.ILB", list(range(112, 130)) + list(range(236, 254))),
    ("waterhex_wedge.ilb", "Waterhex.ILB", list(range(256, 544))),
    ("icehex_clear.ilb", "IceHex.ILB", list(range(224, 256))),
]
EDGE_CODE = [  # name, va, length; plus the hook each AoWx site holds
    ("edges_twin", 0x558E1230, 0x3D0),
    ("edges_water", 0x558E1E10, 0x253),
]
EDGE_HOOKS = [(0x5579AA92, "e9", 0x558E2080), (0x5579AE30, "e9", 0x558E1E40),
              (0x5579B1C1, "e9", 0x558E1EC0), (0x55778A6A, "e8", 0x558E1480)]
SKY_GUIDS = list(range(0x18, 0x20))
CLEAR_GUIDS = [0x5A1B0001 + i for i in range(4)]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pe_sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    n = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    out = []
    for i in range(n):
        o = e + 24 + opt + 40 * i
        vsz, va, rsz, raw = struct.unpack_from("<IIII", d, o + 8)
        out.append((va, vsz, raw, rsz))
    return out


def rd(d, va, n):
    rva = va - BASE
    for sva, vsz, raw, rsz in pe_sections(d):
        if sva <= rva and rva + n <= sva + max(vsz, rsz):
            return d[raw + rva - sva: raw + rva - sva + n]
    raise SystemExit("VA %08X+%X is in no section" % (va, n))


def sub_ilb(d, ids):
    """a valid stand-alone ILB holding exactly the records `ids` of `d`, pixel data repacked"""
    R = hf.read_records(d)
    recs = [r for r in R['recs'] if r['id'] in ids]
    assert sorted(r['id'] for r in recs) == sorted(ids), "ids missing from the source ILB"
    dirb, pay = bytearray(), bytearray()
    for r in recs:
        p = d[R['imgdir'] + r['offset']:][:r['size']]
        r = dict(r); r['offset'] = len(pay)
        dirb += hf.record_bytes(r); pay += p
        while len(pay) & 3:
            pay += b"\x00"
    out = bytearray(d[:28]) + dirb + struct.pack("<i", -1) + pay
    struct.pack_into("<I", out, 16, 28 + len(dirb) + 4)
    struct.pack_into("<I", out, 20, len(out))
    out = bytes(out)
    R2 = hf.read_records(out)
    for a, b in zip(recs, R2['recs']):
        assert out[R2['imgdir'] + b['offset']:][:b['size']] == d[R['imgdir'] + a['offset']:][:a['size']]
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "Inioch", "aowx_sky")
    dll = open(os.path.join(src, "AoWEPACK.dll"), "rb").read()
    hss = open(os.path.join(src, "Release", "Release.hss"), "rb").read()
    ver = open(os.path.join(src, "AoWx.version")).read().strip()
    # where 1.37.433 keeps things
    assert rd(dll, 0x558CB000, 4) == b"SKY2", "no SKY2 label at 0x558CB000"
    assert rd(dll, 0x558DB000, 20) == bytes.fromhex("e91b000000e9cf040000e963050000e9a5000000"), \
        "handler jump stubs moved"
    assert rd(dll, 0x55778A60, 5) == b"\xE9" + struct.pack("<i", 0x558CB010 - 0x55778A65), \
        "DrawDynamicScene hook does not lead to SKY2"
    os.makedirs(out, exist_ok=True)
    man = dict(aowx_version=ver, source_sha256={"AoWEPACK.dll": sha(dll), "Release.hss": sha(hss)},
               blocks={}, hss={})
    for name, va, n in BLOCKS:
        b = rd(dll, va, n)
        open(os.path.join(out, name + ".bin"), "wb").write(b)
        man["blocks"][name] = dict(va=va, length=n, sha256=sha(b))
    h = ba.Hss(hss)
    info = {i["resid"]: i for i in h.all_info()}
    for g in SKY_GUIDS:
        i = info[g]
        assert i["cls"] == 0x20153 and i["terr"] == 0x0E
        rec = hss[i["start"]:i["end"]]
        j = rec.find(b"\x04ILB\x00")
        blob = rec[j:j + struct.unpack_from("<I", rec, j + 20)[0]]
        fn = "sky_ilb_%02x.bin" % g
        open(os.path.join(out, fn), "wb").write(blob)
        man["hss"][fn] = dict(guid=g, sha256=sha(blob))
    for g in CLEAR_GUIDS:
        i = info[g]
        assert i["cls"] == 0x20153 and i["terr"] == 0x0E and i["editid"] == 11
        rec = hss[i["start"]:i["end"]]
        fn = "clear_%08x.bin" % g
        open(os.path.join(out, fn), "wb").write(rec)
        man["hss"][fn] = dict(guid=g, grid_slot=i["gridpos"], sha256=sha(rec))
    man["edges"] = {}
    for va, op, dst in EDGE_HOOKS:
        b = rd(dll, va, 5)
        assert b[0] == int(op, 16) and struct.unpack_from("<i", b, 1)[0] == dst - (va + 5), \
            "AoWx's edge hook at %08X does not lead to %08X" % (va, dst)
    for name, va, n in EDGE_CODE:
        b = rd(dll, va, n)
        open(os.path.join(out, name + ".bin"), "wb").write(b)
        man["edges"][name + ".bin"] = dict(va=va, length=n, sha256=sha(b))
    for fn, src_name, ids in EDGE_IMAGES:
        d = open(os.path.join(src, "Images", src_name), "rb").read()
        blob = sub_ilb(d, set(ids))
        open(os.path.join(out, fn), "wb").write(blob)
        man["edges"][fn] = dict(source=src_name, ids=[ids[0], ids[-1]], count=len(ids),
                                source_sha256=sha(d), sha256=sha(blob))
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    print("AoWx %s -> %s: %d blocks, %d hss records" % (ver, os.path.abspath(out), len(BLOCKS),
                                                       len(man["hss"])))


if __name__ == "__main__":
    main()
