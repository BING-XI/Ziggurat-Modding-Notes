#!/usr/bin/env python3
r"""
build_deved_aowx_tab.py -- an "AoWx" page on the editor's Tiles palette, beside Surface and
Underground (2026-12-06, owner: "let's create them in a new AoWx tab just for that"; moved up from
the Underground palette 2026-12-07, owner: "Move it up", as the 2026-11-01 ruling in
Inioch/AoWx_Map_Compat.md section 6 has it: Tiles > Surface | Underground | AoWx).
Ziggurat/AoWDevEd.exe (zigexe.SRC_EDITOR); then run build_zigeditor.py --apply to derive AoWzEd.exe.
Dry run by default; --apply; --undo.

WHAT  A TTabSheet "AoWxSheet" (caption "AoWx") holding a TEResourceGrid "uCitiesMOR", appended to
  MORPageControl after UndergroundMORSHeet.  The sheet is DirtSheet copied byte for byte (its one
  property is the caption), the grid StructuresMOR (the 2026-11-01 plan's template), both renamed.  A grid lists the resources whose edit id (Release.hss tag 2) is the id
  TEResourceEditSettings.GetEditID gives its component name from the grid-name list stored in
  Release.hss.  "uCitiesMOR" is on that list with id 8, which build_aowx_decor_hss.py gives AoWx's
  426 decoration copies; without those records the page is empty.  Resources are not tied to a level,
  so the page serves every level.  No code: the grid's OnLinkToResourceList is LinkToMORList, as on
  every palette grid, MORPageControl has no OnChange handler, and TMainForm needs no field for either
  new component.  The level buttons still select the Surface or Underground page as before.

HOW  As build_deved_clearsky_btn.py: the section table has no room for another header, so the last
  section (.nmg) grows by a block at its raw end holding the rebuilt DFM, and the TMAINFORM resource
  data entry is repointed at it.  The block's first 32 bytes keep what it replaced ("AOWX", the old
  DFM RVA and size, the section's old VirtualSize and SizeOfRawData), so --undo repoints, shrinks the
  section back and truncates the file.

COUPLINGS  Layers on whatever DFM the editor holds (after build_deved_clearsky_btn.py); a later DFM
  patch that rebuilds from the current DFM keeps the tab.  Undo this before any patch it layers on:
  build_deved_clearsky_btn.py's --undo truncates the file at its own block, which drops this one too.
  ⚠ build_deved_newmapgen.py's re-apply truncates the file at .nmg's raw start: undo this script and
  build_deved_clearsky_btn.py first, re-apply both after.
  build_zigeditor.py counts one more embedded dragon icon while this block (a DFM copy) is present.

WRITE  A new file renamed over AoWDevEd.exe; nothing is stopped.
"""
import argparse, os, shutil, struct, sys

sys.dont_write_bytecode = True
import build_deved_terrainpal as T
import build_deved_clearsky_btn as C
import zigexe

GAME = T.GAME
EXE = zigexe.SRC_EDITOR
BLOCK_ALIGN = 0x1000
MAGIC = b"AOWX"
PAGE = "MORPageControl"
AFTER = "UndergroundMORSHeet"
TEMPLATE_SHEET, TEMPLATE_GRID = "DirtSheet", "StructuresMOR"
SHEET, GRID, CAPTION = "AoWxSheet", "uCitiesMOR", "AoWx"


def find_block(d, F):
    """-> (file offset of our block, index of the last section) or (None, index)"""
    k = max(range(len(F["secs"])), key=lambda i: F["secs"][i][2])
    va0, vsz, raw, rsz, hdr = F["secs"][k]
    for off in range(T.align(raw, BLOCK_ALIGN), raw + rsz, BLOCK_ALIGN):
        if bytes(d[off:off + 4]) == MAGIC:
            return off, k
    return None, k


def clone(blob, node, name, caption=None, children=None):
    """the object's bytes with a new component name (and Caption); props otherwise verbatim"""
    assert blob[node["start"]] == len(node["cls"]), "%s has an object prefix" % node["name"]
    out = T.ss(node["cls"]) + T.ss(name)
    for k, (ns, _vs, ve) in node["props"].items():
        out += T.prop("Caption", T.v_str(caption)) if (k == "Caption" and caption is not None) else blob[ns:ve]
    out += b"\x00"
    for c in (children if children is not None else [blob[c["start"]:c["end"]] for c in node["children"]]):
        out += c
    return out + b"\x00"


def write(path, d):
    tmp = path + ".aowxtab.tmp"
    with open(tmp, "wb") as fh:
        fh.write(d)
    shutil.copymode(path, tmp)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description="AoWx tab on the Underground palette")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    path = os.path.join(GAME, EXE)
    d = bytearray(open(path, "rb").read())
    F = T.load_sections(d)
    boff, k = find_block(d, F)
    va0, vsz, raw, rsz, hdr = F["secs"][k]
    sname = bytes(d[hdr:hdr + 8]).rstrip(b"\0").decode("latin1")
    print("build_deved_aowx_tab -- %s: last section %s; block %s"
          % (path, sname, "at file %#x" % boff if boff is not None else "absent"))
    if raw + rsz != len(d):
        sys.exit("ABORT: the last section's raw data does not run to the end of the file")
    _F, entry_off, dfm_rva, dfm_size, blob, root = C.dfm_of(d)

    if boff is not None:
        old_rva, old_size, old_vsz, old_rsz = struct.unpack_from("<IIII", d, boff + 4)
        brva = va0 + (boff - raw)
        if dfm_rva != brva + 32:
            sys.exit("ABORT: the DFM no longer points into our block -- a later patch")
        if T.align(boff - raw + 32 + dfm_size, F["falign"]) != rsz:
            sys.exit("ABORT: something follows our block in %s -- undo that patch first" % sname)
        print("  installed; --undo restores DFM rva %#x size %#x, %s %#x/%#x"
              % (old_rva, old_size, sname, old_vsz, old_rsz))
        if a.apply:
            print("\nalready installed -- nothing to do"); return 0
        if not a.undo:
            print("\n(dry run -- nothing written)"); return 0
        struct.pack_into("<II", d, entry_off, old_rva, old_size)
        struct.pack_into("<I", d, hdr + 8, old_vsz)
        struct.pack_into("<I", d, hdr + 16, old_rsz)
        del d[raw + old_rsz:]
        struct.pack_into("<I", d, F["opt"] + 56, T.align(va0 + max(old_vsz, old_rsz), F["salign"]))
        _F2, _e2, r2, s2, _b2, root2 = C.dfm_of(d)
        assert (r2, s2) == (old_rva, old_size) and T.find_node(root2, SHEET) is None
        write(path, d)
        print("\nUNDONE -- now run build_zigeditor.py --apply"); return 0
    if a.undo:
        print("\nnothing to undo"); return 0

    # ---- apply (or dry run of it)
    for nm in (SHEET, GRID):
        if T.find_node(root, nm) is not None:
            sys.exit("ABORT: %s is in the DFM but our block is absent -- foreign state" % nm)
    if vsz > rsz:
        sys.exit("ABORT: the last section has uninitialised tail (VirtualSize > SizeOfRawData)")
    page = T.find_node(root, PAGE)
    sheet = T.find_node(root, TEMPLATE_SHEET)
    grid = T.find_node(root, TEMPLATE_GRID)
    assert page is not None and page["cls"] == "TPageControl", PAGE
    assert [c["name"] for c in page["children"]][-1] == AFTER, "%s's last page is not %s" % (PAGE, AFTER)
    assert not any(k.startswith("On") for k in page["props"]), "%s has an event handler" % PAGE
    assert sheet["cls"] == "TTabSheet" and set(sheet["props"]) == {"Caption"}, "DirtSheet's properties"
    assert grid["cls"] == "TEResourceGrid" and not grid["children"]
    assert blob[grid["props"]["OnLinkToResourceList"][1] + 2:grid["props"]["OnLinkToResourceList"][2]] == b"LinkToMORList"
    assert "UseEditID" in grid["props"] and blob[grid["props"]["UseEditID"][1]] == 9, "%s UseEditID" % TEMPLATE_GRID
    assert blob[grid["props"]["Align"][1] + 2:grid["props"]["Align"][2]] == b"alClient", "%s Align" % TEMPLATE_GRID
    ins = clone(blob, sheet, SHEET, CAPTION, [clone(blob, grid, GRID)])
    at = page["end"] - 1                      # the 0 that ends MORPageControl's children
    assert blob[at] == 0
    out = bytearray(blob)
    out[at:at] = ins
    root2 = T.DfmParser(bytes(out)).obj(4)
    assert root2["end"] == len(out)
    p2 = T.find_node(root2, PAGE)
    names = [c["name"] for c in p2["children"]]
    assert names[-2:] == [AFTER, SHEET]
    s2 = T.find_node(root2, SHEET)
    assert [c["name"] for c in s2["children"]] == [GRID]
    assert bytes(out[:at]) == blob[:at] and bytes(out[at + len(ins):]) == blob[at:]
    print("  %s pages: %s" % (PAGE, " | ".join(names)))
    print("  DFM %#x -> %#x bytes (+%d: %s / %s cloned from %s / %s)"
          % (len(blob), len(out), len(ins), SHEET, GRID, TEMPLATE_SHEET, TEMPLATE_GRID))
    if not a.apply:
        print("\n(dry run -- nothing written)"); return 0

    boff = T.align(raw + rsz, BLOCK_ALIGN)
    brva = va0 + (boff - raw)
    body = bytearray(MAGIC + struct.pack("<IIII", dfm_rva, dfm_size, vsz, rsz)).ljust(32, b"\0")
    dfm_new_rva = brva + len(body)
    body += out
    d += b"\0" * (boff - len(d))
    newrsz = T.align(boff - raw + len(body), F["falign"])
    d += bytes(body) + b"\0" * (raw + newrsz - boff - len(body))
    struct.pack_into("<I", d, hdr + 8, boff - raw + len(body))
    struct.pack_into("<I", d, hdr + 16, newrsz)
    struct.pack_into("<I", d, F["opt"] + 56, T.align(va0 + newrsz, F["salign"]))
    struct.pack_into("<II", d, entry_off, dfm_new_rva, len(out))
    # verify
    _F3, _e3, r3, s3, blob3, _root3 = C.dfm_of(d)
    assert (r3, s3) == (dfm_new_rva, len(out)) and blob3 == bytes(out)
    orig = open(path, "rb").read()
    changed = [i for i in range(0x400) if d[i] != orig[i]]
    allowed = set(range(hdr + 8, hdr + 12)) | set(range(hdr + 16, hdr + 20)) | set(range(F["opt"] + 56, F["opt"] + 60))
    assert set(changed) <= allowed, "header bytes changed outside the last section's sizes and SizeOfImage"
    diff = [i for i in range(0x400, len(orig)) if d[i] != orig[i]]
    assert all(entry_off <= i < entry_off + 8 for i in diff), "bytes changed outside the TMAINFORM data entry"
    write(path, d)
    print("\nAPPLIED: block in %s at rva %#x, DFM rva %#x -- now run build_zigeditor.py --apply"
          % (sname, brva, dfm_new_rva))
    return 0


if __name__ == "__main__":
    sys.exit(main())
