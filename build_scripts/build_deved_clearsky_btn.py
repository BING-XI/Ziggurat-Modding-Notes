#!/usr/bin/env python3
r"""
build_deved_clearsky_btn.py -- a Clear Sky button on the editor's terrain palette (2026-11-19, owner:
"Night Sky and Clear Sky").  Ziggurat/AoWDevEd.exe (zigexe.SRC_EDITOR); then run
build_zigeditor.py --apply to derive AoWzEd.exe.  Dry run by default; --apply; --undo.

WHAT  Two TSpeedButtons, ClearSkyBtn on the Surface palette (ToolbarPnl) and uClearSkyBtn on the
  Underground one (Panel10), both at column 4 / row 4 (Left 207, Top 114: the free cell after Chasm on
  the Surface tab and after Ice on the Underground tab).  Their DFM objects -- glyph (AoWx's light
  blue hexagon), hint, flat, group 1 -- are copied byte for byte from AoWx 1.37.433's AoWDevX.exe,
  which has the same palette (its TMainForm descends from build_deved_terrainpal.py's).
  OnClick = ClearSkyBtnClick, a new 43-byte handler assembled from the same template
  build_deved_terrainpal.py verifies against TMainForm.uWaterBtnClick, with dl = 0x8E:
  THSMEdit.SelectChangeTerrain / SelectClearTerrain receive pseudo-terrain 0x8E, which
  build_clear_sky_brush.py (HSEPack) turns into Sky 0x0E with its Clear Sky flag set.

HOW  As build_deved_terrainpal.py, one layer up, except that there is no room for a 14th section
  header: the 13 headers end at file 0x400, where CODE's raw data starts (SizeOfHeaders says 0x1000;
  a header written there overwrote CODE's first import thunks and the editor died at start,
  found in the hidden-display test).  So the LAST section (.nmg, build_deved_newmapgen.py's) is grown:
  a block appended at its raw end holds the handler, a copy of TMainForm's published method table
  with ClearSkyBtnClick appended, and the rebuilt DFM; the VMT's vmtMethodTable slot (VMT-0x28) and
  the TMAINFORM resource data entry are repointed at them.  The block's first 32 bytes keep what it
  replaced ("CSKY", old method table VA, old DFM RVA and size, the section's old VirtualSize and
  SizeOfRawData), so --undo repoints exactly, shrinks the section back and truncates the file.
SOURCE  AoWDevX.exe is read from the AoWx folder given by --aowx (default: the "Age of Wonders X"
  folder beside the game root); the two button objects are checked for name, handler and position.
COUPLINGS  Layers on whatever DFM / method table the editor holds when it runs (after
  build_deved_terrainpal.py and every later DFM editor patch); a later DFM patch that rebuilds from
  the current DFM keeps the buttons.  Undo this before undoing any patch it layers on.
  ⚠ build_deved_newmapgen.py's re-apply truncates the file at .nmg's raw start and rewrites it:
  undo this script first, re-apply it after.
  build_zigeditor.py counts one more embedded dragon icon while this block (a DFM copy) is present.
  Needs build_clear_sky_brush.py in HSEPack.dpl, or the button selects nothing (0x8E is no terrain).
"""
import argparse, os, struct, sys

sys.dont_write_bytecode = True
import build_deved_terrainpal as T
import zigexe
from aowepack_patch import write_atomic

GAME = T.GAME
EXE = zigexe.SRC_EDITOR
BLOCK_ALIGN = 0x1000
MAGIC = b"CSKY"
CLEAR_ID = 0x8E
HANDLER = "ClearSkyBtnClick"
BUTTONS = (("ToolbarPnl", "ClearSkyBtn"), ("Panel10", "uClearSkyBtn"))
POS = (207, 114)


def stub_src(tid):
    return f"""
        mov edx, dword ptr [eax + 0x60c]
        cmp byte ptr [edx + 0xc0], 0
        jne _clear
        mov dl, {tid}
        mov eax, dword ptr [eax + 0x22c]
        call 0x{T.SELECT_CHANGE:X}
        ret
    _clear:
        mov dl, {tid}
        mov eax, dword ptr [eax + 0x22c]
        call 0x{T.SELECT_CLEAR:X}
        ret
    """


def dfm_of(d):
    F = T.load_sections(d)
    entry_off, rva, size = T.find_tmainform_entry(d, F)
    off = T.rva2off(F["secs"], rva)
    blob = bytes(d[off:off + size])
    assert blob[:4] == b"TPF0"
    return F, entry_off, rva, size, blob, T.DfmParser(blob).obj(4)


def prop_int(blob, node, k):
    ns, vs, ve = node["props"][k]
    vt = blob[vs]
    return struct.unpack_from({2: "<b", 3: "<h", 4: "<i"}[vt], blob, vs + 1)[0]


def aowx_buttons(path):
    d = open(path, "rb").read()
    _F, _e, _r, _s, blob, root = dfm_of(d)
    out = {}
    for panel, name in BUTTONS:
        n = T.find_node(root, name)
        assert n is not None and n["cls"] == "TSpeedButton", "%s not in %s" % (name, path)
        oc = n["props"]["OnClick"]
        assert blob[oc[1] + 2:oc[2]].decode("latin1") == HANDLER, "%s handler" % name
        assert (prop_int(blob, n, "Left"), prop_int(blob, n, "Top")) == POS, "%s position" % name
        pn = T.find_node(root, panel)
        assert n in pn["children"], "%s not a child of %s" % (name, panel)
        out[panel] = blob[n["start"]:n["end"]]
    return out


def find_block(d, F):
    """-> (file offset of our block, index of the last section) or (None, index)"""
    k = max(range(len(F["secs"])), key=lambda i: F["secs"][i][2])
    va0, vsz, raw, rsz, hdr = F["secs"][k]
    for off in range(T.align(raw, BLOCK_ALIGN), raw + rsz, BLOCK_ALIGN):
        if bytes(d[off:off + 4]) == MAGIC:
            return off, k
    return None, k


def main():
    ap = argparse.ArgumentParser(description="Clear Sky palette button")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--aowx", default=os.path.join(GAME, "..", "..", "Age of Wonders X"))
    a = ap.parse_args()
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    path = os.path.join(GAME, EXE)
    d = bytearray(open(path, "rb").read())
    F = T.load_sections(d)
    boff, k = find_block(d, F)
    va0, vsz, raw, rsz, hdr = F["secs"][k]
    sname = bytes(d[hdr:hdr + 8]).rstrip(b"\0").decode("latin1")
    print("build_deved_clearsky_btn -- %s: last section %s; block %s"
          % (path, sname, "at file %#x" % boff if boff is not None else "absent"))
    if raw + rsz != len(d):
        sys.exit("ABORT: the last section's raw data does not run to the end of the file")
    vmt = T.find_vmt(d, F, "TMainForm")
    slot_off = T.rva2off(F["secs"], vmt - 0x28 - 0x400000)
    _F, entry_off, dfm_rva, dfm_size, blob, root = dfm_of(d)

    if boff is not None:
        old_mt, old_rva, old_size, old_vsz, old_rsz = struct.unpack_from("<IIIII", d, boff + 4)
        cur_mt = struct.unpack_from("<I", d, slot_off)[0]
        here = lambda v: va0 <= v - 0x400000 < va0 + vsz
        if not (here(cur_mt) and va0 <= dfm_rva < va0 + vsz):
            sys.exit("ABORT: the method table / DFM no longer point into our block -- a later patch")
        print("  installed; --undo restores method table %#x, DFM rva %#x size %#x, %s %#x/%#x"
              % (old_mt, old_rva, old_size, sname, old_vsz, old_rsz))
        if a.apply:
            print("\nalready installed -- nothing to do"); return 0
        if not a.undo:
            print("\n(dry run -- nothing written)"); return 0
        T_kill()
        struct.pack_into("<I", d, slot_off, old_mt)
        struct.pack_into("<II", d, entry_off, old_rva, old_size)
        struct.pack_into("<I", d, hdr + 8, old_vsz)
        struct.pack_into("<I", d, hdr + 16, old_rsz)
        del d[raw + old_rsz:]
        struct.pack_into("<I", d, F["opt"] + 56, T.align(va0 + max(old_vsz, old_rsz), F["salign"]))
        write_atomic(path, d)
        print("\nUNDONE -- now run build_zigeditor.py --apply"); return 0
    if a.undo:
        print("\nnothing to undo"); return 0

    # ---- apply (or dry run of it)
    if T.find_node(root, "ClearSkyBtn") is not None:
        sys.exit("ABORT: ClearSkyBtn is in the DFM but our block is absent -- foreign state")
    if vsz > rsz:
        sys.exit("ABORT: the last section has uninitialised tail (VirtualSize > SizeOfRawData)")
    tmpl_off = T.rva2off(F["secs"], T.TEMPLATE_VA - 0x400000)
    tmpl_asm, _ = ks.asm(stub_src(T.TEMPLATE_ID), T.TEMPLATE_VA)
    assert bytes(tmpl_asm) == bytes(d[tmpl_off:tmpl_off + T.STUB_LEN]), "handler template mismatch"
    mt_va = struct.unpack_from("<I", d, slot_off)[0]
    count, entries, mt_off, mt_len = T.read_method_table(d, F, mt_va)
    assert HANDLER not in {n for _, n in entries}, "%s already in the method table" % HANDLER
    btn = aowx_buttons(os.path.abspath(a.aowx) + "/AoWDevX.exe")
    edits = []
    for panel, name in BUTTONS:
        pn = T.find_node(root, panel)
        assert pn is not None, panel
        for c in pn["children"]:
            assert (prop_int(blob, c, "Left"), prop_int(blob, c, "Top")) != POS, \
                "%s cell %s is taken by %s" % (panel, POS, c["name"])
        edits.append((pn["end"] - 1, btn[panel]))
    out = bytearray(blob)
    for off, ins in sorted(edits, key=lambda e: -e[0]):
        out[off:off] = ins
    root2 = T.DfmParser(bytes(out)).obj(4)
    assert root2["end"] == len(out)
    for panel, name in BUTTONS:
        assert T.find_node(root2, name) in T.find_node(root2, panel)["children"]
    print("  method table %#x (%d entries); DFM %#x -> %#x bytes; buttons from AoWDevX.exe"
          % (mt_va, count, len(blob), len(out)))
    if not a.apply:
        print("\n(dry run -- nothing written)"); return 0

    boff = T.align(raw + rsz, BLOCK_ALIGN)
    brva = va0 + (boff - raw)
    body = bytearray(MAGIC + struct.pack("<IIIII", mt_va, dfm_rva, dfm_size, vsz, rsz)).ljust(32, b"\0")
    stub_va = 0x400000 + brva + len(body)
    code = bytes(ks.asm(stub_src(CLEAR_ID), stub_va)[0])
    assert len(code) == T.STUB_LEN
    body += code + b"\x90" * (T.align(len(code), 4) - len(code))
    mt_body = struct.pack("<H", count + 1) + bytes(d[mt_off + 2:mt_off + mt_len]) + T.mt_entry(stub_va, HANDLER)
    mt_new_va = 0x400000 + brva + len(body)
    body += mt_body + b"\0" * (T.align(len(body) + len(mt_body), 4) - len(body) - len(mt_body))
    dfm_new_rva = brva + len(body)
    body += out
    T_kill()
    d += b"\0" * (boff - len(d))
    newrsz = T.align(boff - raw + len(body), F["falign"])
    d += bytes(body) + b"\0" * (raw + newrsz - boff - len(body))
    struct.pack_into("<I", d, hdr + 8, boff - raw + len(body))
    struct.pack_into("<I", d, hdr + 16, newrsz)
    struct.pack_into("<I", d, F["opt"] + 56, T.align(va0 + newrsz, F["salign"]))
    struct.pack_into("<I", d, slot_off, mt_new_va)
    struct.pack_into("<II", d, entry_off, dfm_new_rva, len(out))
    # verify
    F2 = T.load_sections(d)
    c2, e2, _o, _l = T.read_method_table(d, F2, mt_new_va)
    assert c2 == count + 1 and (stub_va, HANDLER) in e2
    _F3, _e3, r3, s3, blob3, root3 = dfm_of(d)
    assert (r3, s3) == (dfm_new_rva, len(out)) and blob3 == bytes(out)
    orig = open(path, "rb").read(0x400)
    changed = [i for i in range(0x400) if d[i] != orig[i]]
    allowed = set(range(hdr + 8, hdr + 12)) | set(range(hdr + 16, hdr + 20)) | set(range(F["opt"] + 56, F["opt"] + 60))
    assert set(changed) <= allowed, "header bytes changed outside the last section's sizes and SizeOfImage"
    try:
        write_atomic(path, d)
    except PermissionError:
        sys.exit("LOCKED -- close the editor and retry")
    print("\nAPPLIED: block in %s at rva %#x, %s @ %#x -- now run build_zigeditor.py --apply"
          % (sname, brva, HANDLER, stub_va))
    return 0


def T_kill():
    from aowepack_patch import kill_aow
    kill_aow()


if __name__ == "__main__":
    sys.exit(main())
