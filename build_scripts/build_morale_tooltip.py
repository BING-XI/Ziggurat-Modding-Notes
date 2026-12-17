#!/usr/bin/env python3
r"""
build_morale_tooltip.py -- the unit window's Morale tooltip states the modifiers the game applies.

THE STALE TEXT. `TUnitWindow` (RCDATA 'TUNITWINDOW' in the mod exe, byte-identical to vanilla
until this script) carries a TAOWLabel `MoraleLbl` whose `ToolTipText.Strings` still read:

    Morale modifiers: High [-], Good[-], Okay [-], Poor [Def-1/Res-1], Terrible [Def-2/Res-2]

Morale has moved Attack and Resistance, never Defence, since 2026-08-26 (`build_morale_scale.py`),
so hovering the Morale label on a unit promised a Defence penalty the engine does not apply and
hid the Attack bonus it does. Owner, 2026-12-13: "feel free to correct any outdated notes and
tooltips and strings".

WHAT IT DOES. One length-neutral rewrite of that one DFM string in `AoWz.exe` (name from
`zigexe.py`):

    Morale modifiers (Atk and Res): High [+2], Good [+1], Okay [-], Poor [-2], Terrible [-4]

The figures are the target of `build_morale_scale.py` and `build_morale_hero_atk.py` -- both
ladders are -4 / -2 / 0 / +1 / +2 since 2026-12-13. Re-tune those first, then LADDER here.

WHY IN PLACE, AT THE VANILLA LENGTH. A DFM is an RCDATA resource whose data entries are packed
with zero padding in this exe family (`re_tools/dfm_edit.py`), so the form cannot grow. The
rewrite keeps the vanilla length byte, the list's single item, the form, the resource directory
and every offset after it exactly where they are: no code, no cave, no .reloc entry. A target
shorter than the vanilla text is padded with trailing spaces to the same length.

HOW IT FINDS THE STRING. The resource directory is walked to RCDATA 'TUNITWINDOW' and on to its
data entry; the DFM is parsed with `re_tools/dfm_edit.walk`; the ONE `ToolTipText.Strings` item
under `.../MoraleLbl` must be a short string on LADDER. Anything else ABORTS and writes nothing.

LADDER MODEL (as build_morale_scale.py): every text the string has legitimately held, oldest
(vanilla) first, target last. --undo writes ladder[0], the vanilla text.

USAGE
    python build_scripts/build_morale_tooltip.py            verify / dry run (writes nothing)
    python build_scripts/build_morale_tooltip.py --apply    write the target
    python build_scripts/build_morale_tooltip.py --undo     restore the vanilla text
"""
import argparse
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zigexe                                   # mod binary names (AoWz.exe)
from aowepack_patch import kill_aow, write_atomic  # cross-platform
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
from dfm_edit import walk, STR                  # noqa: E402

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
BACKUP_DIR = os.path.join(GAME, "backups")      # snapshots live here, never the game root
TARGET = os.path.join(GAME, zigexe.GAME_EXE)    # AoWz.exe -- the only game exe
BACKUP = os.path.join(BACKUP_DIR, os.path.basename(TARGET) + ".pre-moraletip")

FORM = "TUNITWINDOW"
LABEL = "MoraleLbl"
PROP = "ToolTipText.Strings"

LADDER = (
    "Morale modifiers: High [-], Good[-], Okay [-], Poor [Def-1/Res-1], Terrible [Def-2/Res-2]",
    "Morale modifiers (Atk and Res): High [+2], Good [+1], Okay [-], Poor [-2], Terrible [-4]",
)
assert len(LADDER[-1]) <= len(LADDER[0]), "the form cannot grow: target is longer than vanilla"


def padded(text, n):
    """A text as the form stores it: the vanilla length, shorter texts padded with spaces."""
    return text.ljust(n)


def sections(d):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    opt = pe + 24
    sectbl = opt + struct.unpack_from("<H", d, pe + 20)[0]
    out = []
    for i in range(struct.unpack_from("<H", d, pe + 6)[0]):
        s = sectbl + 40 * i
        vsz, va = struct.unpack_from("<II", d, s + 8)
        rsz, raw = struct.unpack_from("<II", d, s + 16)
        out.append((va, vsz, raw, rsz))
    return opt, out


def rva2off(secs, rva):
    for va, vsz, raw, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            return raw + (rva - va)
    sys.exit("ABORT: RVA 0x%X is in no section" % rva)


def form_span(d):
    """-> (file offset, size) of the RCDATA data entry named FORM."""
    opt, secs = sections(d)
    rsrc = struct.unpack_from("<I", d, opt + 112)[0]          # DataDirectory[2]: resources

    def entries(diroff):
        nn, ni = struct.unpack_from("<HH", d, diroff + 12)
        out = []
        for i in range(nn + ni):
            nm, val = struct.unpack_from("<II", d, diroff + 16 + 8 * i)
            if nm & 0x80000000:
                no = rva2off(secs, rsrc + (nm & 0x7FFFFFFF))
                ln = struct.unpack_from("<H", d, no)[0]
                nm = d[no + 2:no + 2 + 2 * ln].decode("utf-16le")
            else:
                nm = "#%d" % nm
            out.append((nm, val))
        return out

    rc = [v for n, v in entries(rva2off(secs, rsrc)) if n == "#10"]            # RT_RCDATA
    ent = [v for n, v in entries(rva2off(secs, rsrc + (rc[0] & 0x7FFFFFFF))) if n == FORM]
    lang = entries(rva2off(secs, rsrc + (ent[0] & 0x7FFFFFFF)))[0][1]
    de = rva2off(secs, rsrc + (lang & 0x7FFFFFFF))
    rva, size = struct.unpack_from("<II", d, de)
    return rva2off(secs, rva), size


def item(d):
    """-> (file offset of the string's LENGTH byte, the form, the parsed walk)."""
    off, size = form_span(d)
    form = bytes(d[off:off + size])
    w = walk(form)
    if w.consumed != size or any(form[w.consumed:]):
        sys.exit("ABORT: %s does not parse cleanly (%d of %d bytes consumed)"
                 % (FORM, w.consumed, size))
    hits = [p for p in w.props
            if p[0].endswith("/" + LABEL) and p[1] == PROP and p[2] == STR]
    if len(hits) != 1:
        sys.exit("ABORT: expected one %s item under %s, found %d" % (PROP, LABEL, len(hits)))
    # the item's span starts at its type byte; the length byte follows it
    return off + hits[0][3] + 1, form, w


def state(d):
    """VANILLA / OLDER (an earlier ladder entry) / APPLIED / FOREIGN."""
    soff, _form, _w = item(d)
    n = d[soff]
    if n != len(LADDER[0]):
        sys.exit("ABORT: the string is %d characters long, vanilla is %d" % (n, len(LADDER[0])))
    cur = bytes(d[soff + 1:soff + 1 + n]).decode("latin-1")
    for i, text in enumerate(LADDER):
        if cur == padded(text, n):
            if i == 0:
                return "VANILLA", cur
            return ("APPLIED" if i == len(LADDER) - 1 else "OLDER"), cur
    return "FOREIGN", cur


def main():
    ap = argparse.ArgumentParser(
        description="unit-window Morale tooltip: the live Attack/Resistance modifiers")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--undo", action="store_true")
    a = ap.parse_args()

    if not os.path.exists(TARGET):
        sys.exit("ERROR: not found: %s" % TARGET)
    d = bytearray(open(TARGET, "rb").read())

    print("build_morale_tooltip -- %s / %s / %s\n" % (FORM, LABEL, PROP))
    st, cur = state(d)
    print("  state: %s" % st)
    print("  on disk: %r" % cur)
    want = LADDER[0] if a.undo else LADDER[-1]
    print("  target : %r%s\n" % (want, "" if a.undo else "  (padded to the vanilla length)"))

    if not (a.apply or a.undo):
        print("(dry run -- nothing written; %s)"
              % ("already there" if padded(want, len(cur)) == cur else "one string would change"))
        return
    if padded(want, len(cur)) == cur:
        print("already there -- nothing to do (idempotent).")
        return
    if st == "FOREIGN":
        sys.exit("ABORT: the string holds text this script did not write. Nothing written.")

    # build the patched form first and prove it still parses, byte for byte the same length
    soff, form, _w = item(d)
    new = bytearray(d)
    n = new[soff]
    new[soff + 1:soff + 1 + n] = padded(want, n).encode("latin-1")
    foff, fsize = form_span(new)
    nform = bytes(new[foff:foff + fsize])
    if len(nform) != len(form) or walk(nform).consumed != fsize:
        sys.exit("ABORT: the patched form does not parse. Nothing written.")
    if sum(x != y for x, y in zip(new, d)) > n:
        sys.exit("ABORT: more than the one string would change. Nothing written.")

    kill_aow()
    if not os.path.exists(BACKUP) and not a.undo:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        shutil.copy2(TARGET, BACKUP)
        print("  backup -> %s" % os.path.basename(BACKUP))
    write_atomic(TARGET, bytes(new), expect=d)
    print("%s -- one %d-character string rewritten in place."
          % ("UNDONE (vanilla text)" if a.undo else "APPLIED", n))


if __name__ == "__main__":
    main()
