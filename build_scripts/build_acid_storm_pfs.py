#!/usr/bin/env python
r"""
build_acid_storm_pfs.py -- the data of Acid Storm (spell 134): Spells.pfs record 144.  Code:
build_acid_storm.py.  Art: build_acid_storm_fx.py.

    python build_scripts/build_acid_storm_pfs.py            dry run + state
    python build_scripts/build_acid_storm_pfs.py --apply     write the record
    python build_scripts/build_acid_storm_pfs.py --undo      remove it

RECORD 144 = Ice Storm's record 14 (the storm build_acid_storm.py's copies) with the description,
  research 160 (it prices Wizard's Tower offers), sphere 7 (dual), tier 2 and book icon 184
  (build_dual_spell_icons.py).  Mana 60 and caster family 1 (Evoker) are Ice Storm's; it has no sound
  list of its own (TBlastStorm.InitializeStorm plays STORMBIG.WAV) and no effect slots (the storm
  draws its own file).
Splice machinery is build_embrittle_pfs.py's; the tag-0x0C parser is build_deathfire_pfs.py's.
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

REC, DONOR = 134 + 10, 4 + 10            # Ice Storm is spell 4
ICON = 184
MANA, RESEARCH, SPHERE, TIER, FAMILY = 60, 160, 7, 2, 1
WATER = 6
DESC = ("Summons a storm of acid over an area. Every unit within it suffers physical damage; war "
        "machines suffer double.")


def build(donor):
    f = DF.fields(donor)
    assert f.get(E.TAG_SPHERE) == bytes([WATER]) and f[E.TAG_DESC][4:].startswith(b"Summons a massive blizzard"), \
        "donor is not Ice Storm's record"
    assert struct.unpack("<I", f[E.TAG_MANA])[0] == MANA and f[DF.TAG_FAMILY] == bytes([FAMILY]), \
        "Ice Storm's mana or caster family changed"
    f[E.TAG_DESC] = E.pstr32(DESC)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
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
    want = build(E.body_of(d, base, span, DONOR))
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
        out = E.insert(out, REC, DONOR, build)[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=apply_)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    kill_aow()
    open(E.SPELLS, "wb").write(out)
    print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
