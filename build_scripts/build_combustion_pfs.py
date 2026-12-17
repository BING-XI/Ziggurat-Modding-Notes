#!/usr/bin/env python
r"""
build_combustion_pfs.py -- the data half of Spontaneous Combustion (build_combustion.py,
build_combustion_tc.py): Spells.pfs record 145 (spell 135).

    python build_scripts/build_combustion_pfs.py            dry run + state
    python build_scripts/build_combustion_pfs.py --apply     write the record
    python build_scripts/build_combustion_pfs.py --undo      remove it

Splice machinery is build_embrittle_pfs.py's (sorted insert, wide index, CRC repaired, every other
record proved byte-identical); the tag-0x0C parser is build_deathfire_pfs.py's.

RECORD 145 = High Prayer's record 112 (its class draws the cast: sparkles on each unit kept, then one
  aura per unit), as Taint the Flame's record 90 is, with the description, mana 12 (no upkeep
  tag, as High Prayer's), research 80 (it prices Wizard's Tower offers), sphere 7 (dual), tier 1, caster family 1 (Evoker),
  book icon 185 (build_dual_spell_icons.py), and:
  - slot 0, the sparkles: EFFECTS\PARTICLE.ILB 12,13,14,13 (High Prayer's own frames).
  - slot 1, the aura on each unit: EFFECTS\FIRESM2.ILB 0-13, the small flame Taint's green-purple
    flame was recoloured from (build_banefire_fx.py), at Taint's anchor (-12, -40).
  Both slots take record 90's live sequence fields (f20 0 and 12, not High Prayer's 3 and 5: the
  live Taint record carries them, its builder does not).
  - Call Flames' (record 123) sound list: SFX\ATTACK\FIRESTRT.WAV, in the one-cue layout High
    Prayer's and Death Rays' lists share.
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

REC, DONOR, SFX_FROM = 135 + 10, 102 + 10, 113 + 10          # High Prayer is spell 102, Call Flames 113
ICON = 184 + 1
MANA, RESEARCH, SPHERE, TIER, FAMILY = 12, 80, 7, 1, 1
LIFE = 1
TAG_SFX = 0x0B
DESC = "Sets every unit on the battlefield alight, friend and foe alike."
SPARKLE = dict(name=b"EFFECTS\\PARTICLE.ILB", f8=0, f18=0, kind=4, f20=0, xs=-9, ys=-11, ft10=0,
               frames=[12, 13, 14, 13], chain=None)
FLAME = dict(name=b"EFFECTS\\FIRESM2.ILB", f8=0, f18=0, kind=4, f20=12, xs=-12, ys=-40, ft10=0,
             frames=list(range(14)), chain=None)
SFX = (b"\x01\x01\x00\x01\x00\x00\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00\x17"
       b"SFX\\ATTACK\\FIRESTRT.WAV")


def build(donor, sfx_rec):
    f = DF.fields(donor)
    assert f.get(E.TAG_SPHERE) == bytes([LIFE]) and f[E.TAG_DESC][4:].startswith(b"Blesses all friendly"), \
        "donor is not High Prayer's record"
    assert DF.fields(sfx_rec)[TAG_SFX] == SFX, "Call Flames' sound list is not the one-cue layout"
    f[E.TAG_DESC] = E.pstr32(DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    f[DF.TAG_FAMILY] = bytes([FAMILY])
    f[TAG_SFX] = SFX
    slots = DF.seq_parse(f[DF.TAG_IMG])
    for k, new in ((0, SPARKLE), (1, FLAME)):
        s = slots[k]
        assert s is not None and s["kind"] == 4 and s["chain"] is None and s["ft10"] == 0, \
            "High Prayer slot %d moved" % k
        slots[k] = dict(new, frames=list(new["frames"]))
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
    sfx_rec = E.body_of(d, base, span, SFX_FROM)
    want = build(E.body_of(d, base, span, DONOR), sfx_rec)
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
        out = E.insert(out, REC, DONOR, lambda donor: build(donor, sfx_rec))[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=apply_)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    kill_aow()
    open(E.SPELLS, "wb").write(out)
    print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
