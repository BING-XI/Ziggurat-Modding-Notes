#!/usr/bin/env python3
r"""
build_hero_levelup_pace.py -- the hero level-up table: XP thresholds and the per-turn trickle.

    CURRENT TUNING (owner, 2026-12-16, second pass)
        thresholds: 20, 25, 30, 40, 50, 60
        trickle:    1 XP a turn                 (was 2; vanilla 1)
    A first pass the same day used thresholds 15, 20, 25, 30, 35, 40; it is superseded and kept
    only as a recognised source state. The pre-script state is (2,20) (2,30) (2,40) (2,50)
    (2,60) (2,70).

WHERE THE TWO NUMBERS LIVE
  `HeroExperienceTable @0x558E84B4` in AoWEPACK.dpl: six 8-byte entries.
      +0  dword  the per-turn hero XP trickle
      +4  dword  the level threshold (`0x558E84B8`, the "XP column")
  Vanilla:                 (1,15) (1,15) (1,20) (1,20) (1,25) (1,25).

  `THero.ValidateHeroUpgrade @0x55787D54` adds the first column to the hero's XP at the start of
  the owner's turn, before its level-up test; it skips the grant at `GetLevelMax`. It branches on
  the owner's player type: type 2 adds one more on top of the table value, types 3/6/7 use the
  table value, and the rest (human type 0 and AI types 1/4/5) use the table value. The branch
  indexes the table at `level div 16` for types 2/3/6/7 and `level div 5` otherwise; with a
  constant first column the index does not matter. `LevelToExperience @0x557876A0` and
  `ExperienceToLevel @0x557876D4` read the second column.

  Six entries: levels 1-30. Level 30 needs 1105 XP on the current thresholds (the first pass was
  810; the pre-script table 1330; vanilla 585). `THero.GetLevelMax` is 50, but the table is only
  30 levels deep and `SetExperience` clamps to `LevelToExperience(50)` = the level-30 threshold,
  so 30 is still the practical ceiling.

WHAT IS WRITTEN
  Twelve dwords, 0x30 bytes, at 0x558E84B4. No code, no cave, no CRC, no length change. The script
  accepts either known trickle column and any of the three known threshold rows (pre, first pass,
  current), so a half-applied table repairs to the target, and it re-reads the module after the
  atomic write. There is no snapshot: `--undo` returns the pre table (trickle 2, thresholds
  20/30/40/50/60/70).

COUPLINGS
  * `build_heroskill_spend.py`'s `EXPECTED_XP_TABLE` guard follows this table (updated here).
  * Hero XP is stored in saves and `User/Ziggurat Heroes.ahl`. The new table is below the pre table
    from level 6 up, so a saved hero whose stored XP already passes a new threshold gets the
    ordinary `THero.ValidateHeroUpgrade` cache lag and the level-up dialog on its next turn. The 50
    library heroes were re-spent under the two pools later the same day
    (`build_library_attrpool.py`): 34 fell 1-2 levels (170 -> 128 total), every stored level still
    maps to its stored XP under this table, and two (Norshin and Freya, levels 6-7) keep XP 110/140
    where the current exact thresholds are 105/130. `build_heroskill_spend.py` is superseded for
    that file.
  * The unit Heroic medal ladder and the unit-only XP channels (Drillmaster, Mentor) were the
    balance pressure behind this tuning.
  * `build_hero_turn1_upgrade.py` still uses the same GetLevel/cache machinery; the new thresholds
    only mean more heroes already have a lag. The turn-1 cave can also decrement the cache by one,
    which lowers the old level recorded in the event but not the points offered.

USAGE
    python build_scripts/build_hero_levelup_pace.py            dry run + state
    python build_scripts/build_hero_levelup_pace.py --apply    write trickle 1, thresholds 20..60
    python build_scripts/build_hero_levelup_pace.py --undo     write trickle 2, thresholds 20..70
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from aowepack_patch import TARGET, va2off, write_atomic, kill_aow  # noqa: E402

TABLE_VA = 0x558E84B4
ENTRIES = 6
SIZE = ENTRIES * 8

PRE = ((2, 20), (2, 30), (2, 40), (2, 50), (2, 60), (2, 70))
FIRST = ((1, 15), (1, 20), (1, 25), (1, 30), (1, 35), (1, 40))
NEW = ((1, 20), (1, 25), (1, 30), (1, 40), (1, 50), (1, 60))
PRE_TRICKLE = tuple(t for t, _x in PRE)
NEW_TRICKLE = tuple(t for t, _x in NEW)
PRE_XP = tuple(x for _t, x in PRE)
FIRST_XP = tuple(x for _t, x in FIRST)
NEW_XP = tuple(x for _t, x in NEW)
XP_STATES = {"pre": PRE_XP, "first": FIRST_XP, "new": NEW_XP}


def read_table(d):
    """-> (file offset, ((trickle, threshold) * 6), trickle state, threshold state)."""
    off = va2off(d, TABLE_VA)
    raw = struct.unpack_from("<%dI" % (ENTRIES * 2), d, off)
    table = tuple((raw[2 * i], raw[2 * i + 1]) for i in range(ENTRIES))
    trickle = tuple(t for t, _x in table)
    xp = tuple(x for _t, x in table)
    t_state = "pre" if trickle == PRE_TRICKLE else "new" if trickle == NEW_TRICKLE else None
    x_state = next((name for name, value in XP_STATES.items() if xp == value), None)
    return off, table, t_state, x_state


def pack(table):
    return b"".join(struct.pack("<II", t, x) for t, x in table)


def main():
    apply_ = "--apply" in sys.argv
    undo = "--undo" in sys.argv
    if apply_ and undo:
        sys.exit("ABORT: choose one of --apply and --undo")

    if not os.path.exists(TARGET):
        sys.exit("ERROR: not found: %s" % TARGET)
    d = open(TARGET, "rb").read()
    off, table, t_state, x_state = read_table(d)
    print("build_hero_levelup_pace -- %s" % TARGET)
    print("  HeroExperienceTable @0x%08X, %d x 8, file offset 0x%X"
          % (TABLE_VA, ENTRIES, off))
    print("    trickle    " + " ".join("%2d" % t for t, _x in table)
          + "   (%s)" % (t_state or "UNKNOWN"))
    print("    thresholds " + " ".join("%2d" % x for _t, x in table)
          + "   (%s)" % (x_state or "UNKNOWN"))
    print("  target     trickle    1; thresholds    20 25 30 40 50 60")
    print("  first pass trickle    1; thresholds    15 20 25 30 35 40")
    print("  pre        trickle    2; thresholds    20 30 40 50 60 70")
    if t_state is None or x_state is None:
        sys.exit("ABORT: the live table's trickle or thresholds are not a known state -- "
                 "re-read the DLL before writing")

    want = PRE if undo else NEW
    cur_cols = (t_state, x_state)
    want_cols = ("pre", "pre") if undo else ("new", "new")
    if cur_cols == want_cols:
        print("\nalready %s -- nothing to do" % ("pre" if undo else "target"))
        return

    nd = d[:off] + pack(want) + d[off + SIZE:]
    changed = [i for i, (a, b) in enumerate(zip(d, nd)) if a != b]
    if any(not (off <= i < off + SIZE) for i in changed):
        sys.exit("ABORT: a byte outside the table would change")
    print("\n%d byte(s) change in the %d-byte table" % (len(changed), SIZE))
    if not apply_ and not undo:
        print("(dry run -- nothing written)")
        return

    kill_aow()
    write_atomic(TARGET, nd, expect=d)
    back = open(TARGET, "rb").read()
    if back != nd:
        sys.exit("ABORT: read-back differs from what was written")
    if back[off:off + SIZE] != pack(want):
        sys.exit("ABORT: table read-back is not the requested values")
    print("\n%s -- trickle %d, thresholds %s"
          % ("UNDONE" if undo else "APPLIED",
             want[0][0], ",".join(str(x) for _t, x in want)))


if __name__ == "__main__":
    main()
