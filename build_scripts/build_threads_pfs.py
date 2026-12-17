#!/usr/bin/env python
r"""
build_threads_pfs.py -- the data half of Thousand Threads (build_threads.py, build_threads_tc.py):
Spells.pfs record 143 (spell 133).

    python build_scripts/build_threads_pfs.py            dry run + state
    python build_scripts/build_threads_pfs.py --apply     write the record
    python build_scripts/build_threads_pfs.py --undo      remove it

Splice machinery is build_embrittle_pfs.py's (sorted insert, wide index, CRC repaired, every other
record proved byte-identical); the tag-0x0C parser is build_deathfire_pfs.py's.

RECORD 143 = Geyser's record 128 (class 0x1E draws the cast from its three effect slots: a spray, a
  burst at the target hex, then a loop) with the description, mana 20, upkeep 0, research 80 (it
  prices Wizard's Tower offers), sphere 7 (dual), tier 1, caster family 1 (Evoker), book icon 183
  (build_dual_spell_icons.py), and:
  - the three effect slots on the Web touch's own sequence (Ability.pfs record 37, tag 8 slot 0:
    TCOMBAT\OBJECTS\SEFFECT.ILB frames 0x2A 0x2B 0x2C 0x21, speed 3), its anchor moved 16 px right
    (-16, -32): the touch's effect point is the hex's point + 16 x, this class's is the hex's point
    (build_wotw_pfs.py's measured glow anchor).  build_threads_tc.py draws no spray particles.
  - its own sound list in Geyser's two-cue layout: cue 0 (played three times while the burst
    runs) the Web touch's throw SFX\ATTACK\ARBLOW01.WAV, cue 1 (played at the landing by
    build_threads_tc.py) Entangle's cast SFX\ATTACK\MAGIC02.WAV.  Each caught unit's web plays the
    Web touch's own hit sound (A_CLAW2.WAV) at its end.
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

REC, DONOR = 133 + 10, 118 + 10          # Geyser is spell 118
ICON = 183
MANA, UPKEEP, RESEARCH, SPHERE, TIER, FAMILY = 20, 0, 80, 7, 1, 1
WATER = 6
TAG_SFX, TAG_UPKEEP = 0x0B, 0x0E
DESC = ("Webs every unit within 3 hexes that fails to resist (10 Atk vs Res): it cannot act and "
        "its Defense is lowered (-4).")
WEB = dict(name=b"TCOMBAT\\OBJECTS\\SEFFECT.ILB", f8=0, f18=3, kind=4, f20=2, xs=-16, ys=-32, ft10=0,
           frames=[0x2A, 0x2B, 0x2C, 0x21], chain=None)
CUE0, CUE1 = b"SFX\\ATTACK\\ARBLOW01.WAV", b"SFX\\ATTACK\\MAGIC02.WAV"


def sound_list(c0, c1):
    """Geyser's two-cue layout (build_wotw_pfs.py's); the byte after the header is the first cue's
    size (path length + 18)."""
    return (b"\x01\x01\x00\x02\x00\x00\x01" + bytes([len(c0) + 18]) +
            b"\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00" + bytes([len(c0)]) + c0 +
            b"\x02\x00!\x00\x02\x05\x00\x01\x04\x01\x00\x00\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00" +
            bytes([len(c1)]) + c1)


def build(donor):
    f = DF.fields(donor)
    assert f.get(E.TAG_SPHERE) == bytes([WATER]), "donor is not Geyser's record (sphere %r)" % f.get(E.TAG_SPHERE)
    assert f[TAG_SFX] == sound_list(b"SFX\\MOVES\\WATERLG.WAV", b"SFX\\HIT_DEATH\\D_UNDEAD.WAV"), \
        "Geyser's sound list is not the layout this script rebuilds"
    f[E.TAG_DESC] = E.pstr32(DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[TAG_UPKEEP] = struct.pack("<I", UPKEEP)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    f[DF.TAG_FAMILY] = bytes([FAMILY])
    f[TAG_SFX] = sound_list(CUE0, CUE1)
    slots = DF.seq_parse(f[DF.TAG_IMG])
    for k in (0, 1, 2):
        s = slots[k]
        assert s is not None and s["kind"] in (4, 5) and s["chain"] is None, "Geyser slot %d moved" % k
        slots[k] = dict(WEB, frames=list(WEB["frames"]))
    icon = slots[10]
    assert icon is not None and icon["name"] == E.ICON_PATH and icon["kind"] == 0, "slot 10 is not the icon"
    icon["f20"] = ICON
    f[DF.TAG_IMG] = DF.seq_build(slots)
    assert DF.seq_parse(f[DF.TAG_IMG]) == slots
    return E.reserialise(f)


def web_sequence_matches():
    """The slot copies the Web touch's live sequence (Ability.pfs record 37) but for the anchor."""
    d = E.read(E.ABILS)
    base, _ent, _ws, span = E.records(d)
    seq = DF.seq_parse(DF.fields(E.body_of(d, base, span, 37))[8])[0]
    want = dict(WEB, xs=seq["xs"], ys=seq["ys"])
    return seq == want and (seq["xs"] + 16, seq["ys"]) == (WEB["xs"], WEB["ys"])


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    if not web_sequence_matches():
        sys.exit("ABORT: the Web touch's image sequence (Ability.pfs record 37) changed")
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
