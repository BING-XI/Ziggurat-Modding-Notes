#!/usr/bin/env python
r"""
build_essence_shift_pfs.py -- the data half of Essence Shift (build_essence_shift.py): Spells.pfs
record 148 (spell 138).

    python build_scripts/build_essence_shift_pfs.py            dry run + state
    python build_scripts/build_essence_shift_pfs.py --apply     write the record
    python build_scripts/build_essence_shift_pfs.py --undo      remove it

Splice machinery is build_embrittle_pfs.py's (sorted insert, wide index, CRC repaired, every other record
proved byte-identical); the tag-0x0C parser is build_deathfire_pfs.py's.  build_imbue_pfs.py is the model.

RECORD 148 = Level Terrain's record 28 (same class, TLevelTerrain) with the description, mana 100,
  research 250 (the Wizard's Tower price; Cosmos IV is researched whole), sphere 0 (Cosmos), tier 4,
  the owner's numbers (2026-11-21); caster family 4 (Ritualist), Level Terrain's and Warp Party's own,
  kept; the book icon 188 (build_dual_spell_icons.py, Inioch's four-elements star on the Cosmos glow);
  and:
  SOUND   one cue, SFX\PLACES\NODE.WAV -- the nodes' own sound.
  IMAGES  slot 0, which TLevelTerrainTE's PlayDefaultEffects plays at the target: Warp Party's and
          Town Gate's slot 0 (record 44) copied whole -- EFFECTS\MAGIC.ILB's blue Teleport flash and
          swirl, frames 0-11, at (-31, -34).  Level Terrain's explosion chain is dropped.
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
import aowepack_patch as P                                   # noqa: E402

if os.environ.get("AOW_GAME_DIR"):          # a scratch copy: never stop the owner's running game
    P.kill_aow = lambda: None

SPELL_ID = 138
REC, DONOR, FX_DONOR = SPELL_ID + 10, 0x12 + 10, 0x22 + 10   # Level Terrain 18, Warp Party 34
MANA, RESEARCH, SPHERE, TIER, FAMILY, ICON = 100, 250, 0, 4, 4, 188
SOUND = b"SFX\\PLACES\\NODE.WAV"
DESC = ("Turns a node you own into a node of the sphere you have the most picks in, when that raises "
        "the mana it gives. Spheres tied for most picks are chosen between at random.")


def sound_list():
    return (b"\x01\x01\x00\x01\x00\x00\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00" +
            bytes([len(SOUND)]) + SOUND)


def fx_slot(d, base, span):
    f = DF.fields(E.body_of(d, base, span, FX_DONOR))
    s0 = DF.seq_parse(f[DF.TAG_IMG])[0]
    assert s0["name"] == b"EFFECTS\\MAGIC.ILB" and s0["frames"][:3] == [0, 0, 1] and s0["chain"] is None, \
        "Warp Party's slot 0 is no longer the Teleport flash"
    return s0


def builder(slot0):
    def build(donor):
        f = DF.fields(donor)
        assert f.get(E.TAG_SPHERE) == b"\x03" and f.get(DF.TAG_FAMILY) == bytes([FAMILY]), \
            "donor is not Level Terrain's record"
        f[E.TAG_DESC] = E.pstr32(DESC)
        f[E.TAG_MANA] = struct.pack("<I", MANA)
        f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
        f[E.TAG_SPHERE] = bytes([SPHERE])
        f[E.TAG_TIER] = bytes([TIER])
        f[DF.TAG_SFX] = sound_list()
        slots = DF.seq_parse(f[DF.TAG_IMG])
        assert slots[0] is not None and slots[0]["kind"] == 4, "Level Terrain's slot 0 moved"
        slots[0] = dict(slot0)
        icon = slots[10]
        assert icon is not None and icon["name"] == E.ICON_PATH and icon["kind"] == 0, "slot 10 is not the icon"
        icon["f20"] = ICON
        f[DF.TAG_IMG] = DF.seq_build(slots)
        assert DF.seq_parse(f[DF.TAG_IMG]) == slots
        return E.reserialise(f)
    return build


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    d = E.read(E.SPELLS)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: Spells.pfs CRC residue already wrong")
    base, _ent, _ws, span = E.records(d)
    build = builder(fx_slot(d, base, span))
    want = build(E.body_of(d, base, span, DONOR))
    present = REC in span
    match = present and E.body_of(d, base, span, REC) == want
    print("  %s record %d: %s" % (E.SPELLS, REC, "present, matches" if match else
                                  "PRESENT, differs" if present else "absent"))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")
        return
    if (apply_ and match) or (undo and not present):
        print("  nothing to do")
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
    P.kill_aow()
    open(E.SPELLS, "wb").write(out)
    print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
