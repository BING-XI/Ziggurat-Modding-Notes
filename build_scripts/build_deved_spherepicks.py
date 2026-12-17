#!/usr/bin/env python3
r"""
MAP SETTINGS > SPHERE PICKS TAKES ANY NUMBER FROM 0 TO 7   (AoWDevEd.exe -> AoWzEd.exe)

Owner's request 2026-12-03: the map setting for how many spheres a leader may pick offered only
3, 5 or 7; it should take any number from 0 to 7.

THE SETTING
  Map Settings (TMapSettingsDlg, DFM resource TMAPSETTINGSDLG), Restrictions box, "Sphere picks:"
  = TSpin MaxSpherePicksEdit, form field +0x24C.  Vanilla DFM: EditorEnabled False, Increment 2,
  MaxValue 7, MinValue 3, Value 3 -- the arrows step 3 / 5 / 7 and nothing can be typed.
  Load: 0x00422BA4 `mov edx,[map+0xEC]` -> TSpin.SetValue.  OK: 0x00422E1B TSpin.GetValue ->
  0x00422E2E `mov [map+0xEC],eax`.  The spin's value is stored verbatim; no index or table.

THE PATCH -- two value bytes in the DFM, length-neutral (both stay vaInt8):
      Increment 2 -> 1      MinValue 3 -> 0
  TSpin.UpClick/DownClick (Vcladdon 0x004034D8/0x00403514) add or subtract Increment and
  TSpin.CheckValue (0x004036EC) only clamps to [MinValue, MaxValue], so the arrows now step
  0, 1, ... 7.  EditorEnabled stays False (arrows only).  No code, no cave, no relocation, no
  Vcladdon.dpl change (AoWx's patch_devx_sphere_picks_zero_v1.py needed a Vcladdon cave only
  because it kept Increment 2 and wanted 0 / 3 / 5 / 7).
  roll: NONE -- a resource edit; no draw is made or inherited.

WHERE THE VALUE GOES (all read from the live modules 2026-12-03; every consumer is count-based)
  * map dword +0xEC, streamed by TAoWHSMap.ReadWrite 0x5577708A as rwIntegerEx tag 0x29, default
    5 (TAoWHSMap.Create 0x55774AE9 writes 5).  The writer skips a value equal to the default and
    the reader restores 5 when the tag is absent, so 0-7 round-trip and old maps keep 3, 5 or 7.
  * Map Settings OK (0x0042374C) broadcasts message 0x20020005, sent nowhere else in AoWEPACK,
    AoWz.exe or the editor.  TLeader.MsgProc 0x5578B32B then calls
    TLeader.SetSpherePicksMax(leader, byte [map+0xEC]) for every leader: byte +0x9C := the value,
    and the last pick is deleted while the pick count exceeds it (0 empties the list).
  * the leader's byte +0x9C is its own data: TLeader.ReadWrite 0x5578B480 rwByteEx tag 0x2D,
    default 5; TLeader.Create writes 5; Assign streams it.  In the game it is the only cap:
    TLeader.CanAddSphere 0x5578B1F8 refuses at pick count >= +0x9C, before Ziggurat's pair
    rules; the leader window's sphere page (AoWz.exe) shows "count / +0x9C", walks all seven
    sphere slots and lets Next finish only at count == +0x9C (0x00416F9B).
  * TPlayer.Validate 0x55751C36 (Map Validation) flags a leader whose pick count differs from
    [map+0xEC].
  * the campaign carry-over (0x55731A31, AoWz.exe 0x0041C917) sets the cap to the current count
    plus the new spheres, independent of the map value.
  * Ziggurat code that reads picks handles 0: build_tierresearch_dll.py's cave_day1 grants Cosmos
    when no sphere has a pick; build_essence_shift.py finds no node to gain (6 + 6 x 0 never
    exceeds a node's power); GetSpherePicks(Cosmos) stays 4, so Cosmos research is unchanged.
  The game's own setup screen (TScenSetup) has no sphere control; its Customize Leaders page
  honours each leader's stored cap, so it already accepts 0-7.  Nothing in AoWz.exe or
  AoWEPACK.dpl needs patching; this script checks those engine bytes are still as analysed.

    python build_scripts/build_deved_spherepicks.py            dry run + state
    python build_scripts/build_deved_spherepicks.py --apply    then: build_zigeditor.py --apply
    python build_scripts/build_deved_spherepicks.py --undo     then: build_zigeditor.py --apply

Unproven in the game: a map saved with 0, 1, 2, 4 or 6 has not been played.  A leader placed in
the editor after the last Map Settings OK keeps TLeader.Create's cap of 5 until Map Settings is
OK'd again (vanilla behaviour, unchanged).
"""
import argparse, os, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import zigexe                       # noqa: E402
import dfm_edit                     # noqa: E402
from aowepack_patch import write_atomic  # noqa: E402

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
TARGET = os.path.join(GAME, zigexe.SRC_EDITOR)
LIVE = os.path.join(GAME, zigexe.LIVE_EDITOR)
DPL = os.path.join(GAME, "AoWEPACK.dpl")
BASE, DPL_BASE = 0x00400000, 0x55700000

RES_NAME = "TMAPSETTINGSDLG"
SPIN = "/MaxSpherePicksEdit"
# property: (vanilla, ours); every one is a one-byte vaInt8 value
EDITS = {"Increment": (2, 1), "MinValue": (3, 0)}
FIXED = {"MaxValue": 7}

# editor code that moves the value between the spin and the map, verbatim
EXE_CODE = [
    (0x00422BA2, "8b068b90ec0000008b834c020000e83305feff",
     "load: mov edx,[map+0xEC] -> TSpin.SetValue(MaxSpherePicksEdit)"),
    (0x00422E1B, "8b834c020000e8ba02feff8b159c2843008b128982ec000000",
     "OK: TSpin.GetValue(MaxSpherePicksEdit) -> mov [map+0xEC],eax"),
]
# engine bytes the analysis rests on (file bytes, preferred base)
DPL_CODE = [
    (0x5578B1D0, "538bd888939c000000eb064ae82b7df7ff8b83a00000008b500833c98a8b9c0000003bd17fe55bc3",
     "TLeader.SetSpherePicksMax: +0x9C := dl, trim while count > it"),
    (0x5578B1F8, "53568bda8bf08b86a00000008b400833d28a969c0000003bc20f8dc7000000",
     "TLeader.CanAddSphere head: refuse at count >= +0x9C"),
    (0x5578B32B, "a140a08f558a90ec0000008bc6e893feffff",
     "TLeader.MsgProc 0x20020005: SetSpherePicksMax(byte [map+0xEC])"),
    (0x5577708A, "6a298d93ec000000b9050000008bc68b38",
     "TAoWHSMap.ReadWrite: [map+0xEC] tag 0x29, default 5"),
    (0x5578B480, "6a2d8d939c000000b1058bc68b38ff5744",
     "TLeader.ReadWrite: +0x9C tag 0x2D, default 5"),
    (0x55751C30, "8b86d4000000e8899503008b1540a08f553b82ec000000",
     "TPlayer.Validate: pick count == [map+0xEC]"),
]


def sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    n = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    out = []
    for i in range(n):
        h = e + 24 + opt + 40 * i
        out.append((d[h:h + 8].rstrip(b"\0"),) + struct.unpack_from("<IIII", d, h + 8))
    return e, opt, out


def rva2off(d, rva):
    for _n, vs, va, rs, ro in sections(d)[2]:
        if va <= rva < va + max(vs, rs):
            return ro + rva - va
    sys.exit("ABORT: RVA %08X is in no section" % rva)


def find_rcdata(d, want):
    """-> (file offset, size) of the RT_RCDATA resource named `want` (first language)."""
    e, opt, _s = sections(d)
    rsrc_rva = struct.unpack_from("<I", d, e + 24 + 96 + 2 * 8)[0]
    root = rva2off(d, rsrc_rva)

    def entries(o):
        nn, ni = struct.unpack_from("<HH", d, o + 12)
        for k in range(nn + ni):
            yield struct.unpack_from("<II", d, o + 16 + 8 * k)

    def name(v):
        o = root + (v & 0x7FFFFFFF)
        n = struct.unpack_from("<H", d, o)[0]
        return d[o + 2:o + 2 + 2 * n].decode("utf-16-le")

    hits = []
    for tid, toff in entries(root):
        if tid != 10 or not toff & 0x80000000:
            continue
        for nid, noff in entries(root + (toff & 0x7FFFFFFF)):
            if nid & 0x80000000 and name(nid) == want and noff & 0x80000000:
                for _lid, loff in entries(root + (noff & 0x7FFFFFFF)):
                    drva, size = struct.unpack_from("<II", d, root + loff)
                    hits.append((rva2off(d, drva), size))
                    break
    if len(hits) != 1:
        sys.exit("ABORT: expected one RCDATA %s, found %d" % (want, len(hits)))
    return hits[0]


def spin_state(path):
    """-> (state, {prop: file offset of its value byte}, note)"""
    d = open(path, "rb").read()
    off, size = find_rcdata(d, RES_NAME)
    dfm = d[off:off + size]
    w = dfm_edit.walk(dfm)
    tail = dfm[w.consumed:]
    if tail and any(tail):
        sys.exit("ABORT: %s in %s does not parse cleanly (%d stray bytes)"
                 % (RES_NAME, os.path.basename(path), len(tail)))
    props = {p[1]: p for p in w.props if p[0].endswith(SPIN)}
    if props.get("$class", (None,) * 6)[5] != "TSpin":
        sys.exit("ABORT: no TSpin %s in %s" % (SPIN[1:], RES_NAME))
    for nm, v in FIXED.items():
        if nm not in props or props[nm][2] != dfm_edit.I8 or props[nm][5] != v:
            sys.exit("ABORT: %s.%s is not vaInt8 %d" % (SPIN[1:], nm, v))
    at, cur = {}, {}
    for nm in EDITS:
        p = props.get(nm)
        if p is None or p[2] != dfm_edit.I8:
            sys.exit("ABORT: %s.%s is missing or not vaInt8" % (SPIN[1:], nm))
        at[nm] = off + p[4] - 1
        cur[nm] = p[5]
    if all(cur[k] == v[0] for k, v in EDITS.items()):
        st = "VANILLA"
    elif all(cur[k] == v[1] for k, v in EDITS.items()):
        st = "INSTALLED"
    else:
        st = "FOREIGN"
    note = ", ".join("%s %d" % (k, cur[k]) for k in EDITS)
    return st, at, "%s @file %#x (%s)" % (RES_NAME, off, note)


def code_checks():
    bad = []
    d = open(TARGET, "rb").read()
    for va, hx, what in EXE_CODE:
        o = rva2off(d, va - BASE)
        if d[o:o + len(hx) // 2].hex() != hx:
            bad.append("%s %08X %s" % (zigexe.SRC_EDITOR, va, what))
    d = open(DPL, "rb").read()
    for va, hx, what in DPL_CODE:
        o = rva2off(d, va - DPL_BASE)
        if d[o:o + len(hx) // 2].hex() != hx:
            bad.append("AoWEPACK.dpl %08X %s" % (va, what))
    return bad


def running_editors():
    """AoWDevEd/AoWzEd processes not under /tmp (another session's launch copy is left alone)."""
    if os.name == "nt":
        return []
    out = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            cmd = open("/proc/%s/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode("latin1")
        except OSError:
            continue
        low = cmd.lower()
        if any(n.lower() + ".exe" in low for n in (zigexe.SRC_EDITOR[:-4], zigexe.LIVE_EDITOR[:-4])) \
                and "/tmp/" not in low and "python" not in low:
            out.append(int(pid))
    return out


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()

    if not os.path.isdir(os.path.join(GAME, "Modding Resources")):
        sys.exit("ABORT: %s is not the mod directory -- is AOW_GAME_DIR set?" % GAME)
    st, at, note = spin_state(TARGET)
    print("build_deved_spherepicks -- %s" % TARGET)
    print("  MaxSpherePicksEdit: %s -- %s" % (st, note))
    if os.path.exists(LIVE):
        lst, _a, lnote = spin_state(LIVE)
        print("  %s (read-only): %s -- %s" % (zigexe.LIVE_EDITOR, lst, lnote))
    bad = code_checks()
    for va, _hx, what in EXE_CODE:
        print("  %-12s %08X %s" % (zigexe.SRC_EDITOR, va, what))
    for va, _hx, what in DPL_CODE:
        print("  %-12s %08X %s" % ("AoWEPACK.dpl", va, what))
    print("  code as analysed: %s" % ("yes" if not bad else "NO -- " + "; ".join(bad)))
    print("state: %s" % st)
    if st == "FOREIGN":
        sys.exit("ABORT: the spin's Increment/MinValue are neither vanilla nor this script's")
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if a.apply and bad:
        sys.exit("ABORT: code the 0-7 analysis rests on has changed -- re-check the consumers")
    if a.apply and st == "INSTALLED":
        print("\nalready installed -- nothing to do")
        return
    if a.undo and st == "VANILLA":
        print("\nalready vanilla -- nothing to do")
        return
    d = open(TARGET, "rb").read()
    out = bytearray(d)
    for nm, (van, ours) in EDITS.items():
        if d[at[nm]] != (van if a.apply else ours):
            sys.exit("ABORT: %s byte changed under us" % nm)
        out[at[nm]] = ours if a.apply else van
    write_atomic(TARGET, out, expect=d)
    st2, _a, note2 = spin_state(TARGET)
    want = "INSTALLED" if a.apply else "VANILLA"
    assert st2 == want, "write did not stick: %s" % st2
    print("\n%s -- %s" % ("APPLIED" if a.apply else "UNDONE", note2))
    pids = running_editors()
    if pids:
        print("    !! an editor is running (pid %s): close it before rebuilding %s"
              % (", ".join(map(str, pids)), zigexe.LIVE_EDITOR))
    print("    !! NOW RUN:  python build_zigeditor.py --apply   (rebuilds %s)" % zigexe.LIVE_EDITOR)


if __name__ == "__main__":
    main()
