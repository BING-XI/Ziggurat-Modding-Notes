#!/usr/bin/env python
r"""
build_sand_storm_pfs.py -- the data half of Sand Storm (build_sand_storm.py, build_sand_storm_tc.py,
build_sand_storm_haze.py): Spells.pfs record 147 (spell 137).

    python build_scripts/build_sand_storm_pfs.py            dry run + state
    python build_scripts/build_sand_storm_pfs.py --apply     write the record
    python build_scripts/build_sand_storm_pfs.py --undo      remove it

Splice machinery is build_embrittle_pfs.py's (sorted insert, wide index, CRC repaired, every other
record proved byte-identical); the tag-0x0C parser is build_deathfire_pfs.py's.

RECORD 147 = High Prayer's record 112 (its class runs the cast; build_sand_storm_tc.py skips its
  sparkles and auras for 137, so their image slots stay High Prayer's and are never drawn), as
  Spontaneous Combustion's record 145 is, with the description, mana 20 (no upkeep tag, as High
  Prayer's), research 80 (it prices Wizard's Tower offers), sphere 7 (dual), tier 1, caster
  family 1 (Evoker), book icon 187 (build_dual_spell_icons.py), and Winds of Fury's wind,
  SFX\ATTACK\WIND.WAV, in the one-cue layout High Prayer's and Death Rays' lists share (Winds of
  Fury's own record 136 carries it in a two-cue list).
"""
import importlib.util, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = _load("build_embrittle_pfs.py", "_emb")
DF = _load("build_deathfire_pfs.py", "_df")
from aowepack_patch import kill_aow                          # noqa: E402

REC, DONOR, WIND_FROM = 137 + 10, 102 + 10, 126 + 10         # High Prayer is spell 102, Winds of Fury 126
ICON = 187
MANA, RESEARCH, SPHERE, TIER, FAMILY = 20, 80, 7, 1, 1
LIFE = 1
TAG_SFX = 0x0B
DESC = ("Raises a sand storm for the rest of the battle: every missile, friend or foe, has a 40% "
        "chance to be blown onto a hex next to its target, and Swarm fails 15% of the time.")
ONE_CUE = b"\x01\x01\x00\x01\x00\x00\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00"
WIND = b"SFX\\ATTACK\\WIND.WAV"
SFX = ONE_CUE + bytes([len(WIND)]) + WIND


def build(donor, wind_rec):
    f = DF.fields(donor)
    assert f.get(E.TAG_SPHERE) == bytes([LIFE]) and f[E.TAG_DESC][4:].startswith(b"Blesses all friendly"), \
        "donor is not High Prayer's record"
    assert f[TAG_SFX].startswith(ONE_CUE), "High Prayer's sound list is not the one-cue layout"
    assert WIND in DF.fields(wind_rec)[TAG_SFX], "Winds of Fury no longer plays WIND.WAV"
    f[E.TAG_DESC] = E.pstr32(DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    f[DF.TAG_FAMILY] = bytes([FAMILY])
    f[TAG_SFX] = SFX
    slots = DF.seq_parse(f[DF.TAG_IMG])
    icon = slots[10]
    assert icon is not None and icon["name"] == E.ICON_PATH and icon["kind"] == 0, "slot 10 is not the icon"
    icon["f20"] = ICON
    f[DF.TAG_IMG] = DF.seq_build(slots)
    assert DF.seq_parse(f[DF.TAG_IMG]) == slots
    return E.reserialise(f)


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    d = E.read(E.SPELLS)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: Spells.pfs CRC residue already wrong")
    base, _ent, _ws, span = E.records(d)
    wind_rec = E.body_of(d, base, span, WIND_FROM)
    want = build(E.body_of(d, base, span, DONOR), wind_rec)
    present = REC in span
    match = present and E.body_of(d, base, span, REC) == want
    print("  Spells.pfs record %d: %s" % (REC, "present, matches" if match else "PRESENT, differs" if present else "absent"))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")
        return
    if (apply_ and match) or (undo and not present):
        print("    nothing to do")
        return
    out = bytearray(d)
    if present:
        out = E.remove(out, REC)
    if apply_:
        out = E.insert(out, REC, DONOR, lambda donor: build(donor, wind_rec))[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=apply_)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    kill_aow()
    open(E.SPELLS, "wb").write(out)
    print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
