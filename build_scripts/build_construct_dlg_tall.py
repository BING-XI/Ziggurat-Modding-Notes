#!/usr/bin/env python3
r"""
build_construct_dlg_tall.py -- the Construct dialog shows five rows.  AoWz.exe (name from zigexe.py).
Companion of build_bridge_construct.py, whose Build Bridge is the fifth control (Rebuild, Roads,
Tower, Shipyard, Bridge).  Ported from Inioch's AoWx patch_construct_dlg_tall_v1.py (his note: with
five rows the list's scrollbar misbehaved; one row more of dialog instead).

TConstructDlg (RCDATA 'TCONSTRUCTDLG'; vanilla in AoWz.exe, as in the root AoW.exe): the list
columns hold ItemHeight 17 in 88 px.  Everything grows by one row (17 px) in its stored geometry:
    Dlg.WinHeight                                            208 -> 225   (Int16)
    ConstructPnl.WinHeight                                   103 -> 120   (Int8)
    ConstructionList / ConstructionCostList /
    ConstructionTurnsList / ConSB  .WinHeight                 88 -> 105   (Int8)
The dialog is ahCenter and its Construct / Cancel / knotwork are bottom-anchored, so they follow.
Every value keeps its encoding: the DFM keeps its length and no resource moves.  --undo writes the
vanilla values back.

    python build_scripts/build_construct_dlg_tall.py            dry run + state
    python build_scripts/build_construct_dlg_tall.py --apply
    python build_scripts/build_construct_dlg_tall.py --undo
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re_tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dfm_edit  # noqa: E402
import zigexe    # noqa: E402
from aowepack_patch import write_atomic  # noqa: E402

EXE = os.path.join(GAME, zigexe.GAME_EXE)
VANILLA_EXE = os.path.join(os.path.dirname(GAME), zigexe.VANILLA_EXE)
MAGIC = b"TPF0\x0dTConstructDlg"
ROW = 17
EDITS = [("/ConstructDlg/Dlg", "WinHeight", 208),
         ("/ConstructDlg/ConstructPnl", "WinHeight", 103),
         ("/ConstructDlg/ConstructionList", "WinHeight", 88),
         ("/ConstructDlg/ConstructionCostList", "WinHeight", 88),
         ("/ConstructDlg/ConstructionTurnsList", "WinHeight", 88),
         ("/ConstructDlg/ConSB", "WinHeight", 88)]


def spans(d):
    at = d.find(MAGIC)
    assert at > 0 and d.find(MAGIC, at + 1) < 0, "TConstructDlg DFM not found exactly once"
    w = dfm_edit.walk(d[at:at + 0x4000])
    out = []
    for path, prop, van in EDITS:
        hits = [p for p in w.props if p[0] == path and p[1] == prop]
        assert len(hits) == 1, (path, prop, len(hits))
        _, _, t, _s, e, v = hits[0]
        n = {dfm_edit.I8: 1, dfm_edit.I16: 2}[t]
        assert -(1 << (8 * n - 1)) <= van + ROW < 1 << (8 * n - 1), "the new value does not fit"
        out.append((path, at + e - n, n, v, van))
    return at, w.consumed, out


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    d = bytearray(open(EXE, "rb").read())
    at, consumed, sp = spans(bytes(d))
    van_d = open(VANILLA_EXE, "rb").read()
    van_at = van_d.find(MAGIC)
    print("build_construct_dlg_tall -- %s, DFM @file %#x" % (EXE, at))
    states = []
    for path, off, n, cur, van in sp:
        st = "vanilla" if cur == van else "installed" if cur == van + ROW else "FOREIGN (%d)" % cur
        states.append(st)
        print("  %-38s WinHeight %4d  %s" % (path, cur, st))
    if any(s.startswith("FOREIGN") for s in states):
        sys.exit("ABORT: unexpected value")
    if at != van_at:
        sys.exit("ABORT: the DFM is not where vanilla has it")
    # outside the six values the DFM must equal vanilla's
    chk = bytearray(d)
    for path, off, n, cur, van in sp:
        struct.pack_into("<b" if n == 1 else "<h", chk, off, van)
    if bytes(chk[at:at + consumed]) != van_d[at:at + consumed]:
        sys.exit("ABORT: the DFM differs from vanilla outside the six heights")
    n_ = bytearray(d)
    for path, off, n, cur, van in sp:
        struct.pack_into("<b" if n == 1 else "<h", n_, off, van if a.undo else van + ROW)
    if not (a.apply or a.undo):
        print("\nstate: %s\n(dry run -- nothing written)" % (
            "INSTALLED" if all(s == "installed" for s in states) else
            "VANILLA" if all(s == "vanilla" for s in states) else "MIXED"))
        return
    if n_ == d:
        print("\nalready %s -- nothing to do" % ("vanilla" if a.undo else "installed"))
        return
    assert dfm_edit.walk(bytes(n_)[at:at + 0x4000]).consumed == consumed
    if os.environ.get("AOW_GAME_DIR"):
        print("  (scratch target: no running game is stopped)")
    else:
        import aowepack_patch
        aowepack_patch.kill_aow()
    write_atomic(EXE, n_, expect=d)
    assert open(EXE, "rb").read() == bytes(n_)
    print("\n%s" % ("UNDONE" if a.undo else "APPLIED"))


if __name__ == "__main__":
    main()
