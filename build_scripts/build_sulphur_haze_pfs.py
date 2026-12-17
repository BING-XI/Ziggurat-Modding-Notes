#!/usr/bin/env python
r"""
build_sulphur_haze_pfs.py -- the data of Sulphur Haze (spell 140): Spells.pfs record 150.  Code:
build_sulphur_haze.py, build_sulphur_haze_tc.py, build_sulphur_haze_cloud.py.

    python build_scripts/build_sulphur_haze_pfs.py            dry run + state
    python build_scripts/build_sulphur_haze_pfs.py --apply     write the record
    python build_scripts/build_sulphur_haze_pfs.py --undo      remove it

RECORD 150 = Geyser's record 128 (its battle class 0x1E draws the cast: a spray, which
  build_sulphur_haze_tc.py never draws, then the burst at the target hex), as Curse of Lethe's and
  Vafur Flames' records are, with the description, mana 20, research 160, sphere 7 (dual), tier 2,
  caster family 1 (Evoker), book icon 190 (build_dual_spell_icons.py), and:
  - the burst (slot 1) and its loop (slot 2) on EFFECTS\STORMACD.ILB, Acid Storm's yellow-green
    recolour of the STORM1.ILB frames Geyser's slots use (build_acid_storm_fx.py), same frames and
    anchors, so the cast erupts in sulphur colours where the cloud then lies;
  - its own sound list in Geyser's two-cue layout (build_vafur_flames_pfs.py's): both cues Disease
    Cloud's SFX\ZSP\HPOISONCLOUD.WAV (cue 0 at the cast, cue 1 at the landing, played by
    build_sulphur_haze_tc.py).
Splice machinery is build_embrittle_pfs.py's; the tag-0x0C parser is build_deathfire_pfs.py's.

STATE  since the whole-file Spells.pfs save of 2026-11-28, which changed one byte per image slot in
  almost every record (Geyser's 128 and this 150 differently), the dry run reads "PRESENT, differs".
  That is the save's work, not a stale record: --apply would rebuild 150 from Geyser's current bytes.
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

REC, DONOR, CLOUD_FROM = 140 + 10, 118 + 10, 104 + 10        # Geyser is spell 118, Disease Cloud 104
ICON = 190
MANA, RESEARCH, SPHERE, TIER, FAMILY = 20, 160, 7, 2, 1
TAG_SFX = 0x0B
DESC = ("Fills every hex within 4 of the target with sulphur haze for 3 turns. Each unit in it, friend "
        "or foe, may be poisoned when it is cast and at the start of each of your turns.")
STORM1, ACID = b"EFFECTS\\STORM1.ILB", b"EFFECTS\\STORMACD.ILB"
CUE0 = CUE1 = b"SFX\\ZSP\\HPOISONCLOUD.WAV"


def sound_list():
    return (b"\x01\x01\x00\x02\x00\x00\x01" + bytes([len(CUE0) + 18]) +
            b"\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00" + bytes([len(CUE0)]) + CUE0 +
            b"\x02\x00!\x00\x02\x05\x00\x01\x04\x01\x00\x00\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00" +
            bytes([len(CUE1)]) + CUE1)


def build(donor, cloud_rec):
    f = DF.fields(donor)
    assert f.get(E.TAG_DESC, b"")[4:].startswith(b"Invokes a massive geyser"), "donor is not Geyser's record"
    geyser = (b"\x01\x01\x00\x02\x00\x00\x01" + bytes([21 + 18]) +
              b"\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00\x15SFX\\MOVES\\WATERLG.WAV" +
              b"\x02\x00!\x00\x02\x05\x00\x01\x04\x01\x00\x00\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00\x1aSFX\\HIT_DEATH\\D_UNDEAD.WAV")
    assert f[TAG_SFX] == geyser, "Geyser's sound list is not the layout this script rebuilds"
    assert CUE0 in DF.fields(cloud_rec)[TAG_SFX].upper(), "Disease Cloud no longer plays HPOISONCLOUD.WAV"
    f[E.TAG_DESC] = E.pstr32(DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    f[DF.TAG_FAMILY] = bytes([FAMILY])
    f[TAG_SFX] = sound_list()
    slots = DF.seq_parse(f[DF.TAG_IMG])
    for k in (1, 2):
        s = slots[k]
        assert s is not None and s["name"] == STORM1 and s["chain"] is None, "Geyser slot %d moved" % k
        s["name"] = ACID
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
    cloud_rec = E.body_of(d, base, span, CLOUD_FROM)
    want = build(E.body_of(d, base, span, DONOR), cloud_rec)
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
        out = E.insert(out, REC, DONOR, lambda donor: build(donor, cloud_rec))[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=apply_)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    kill_aow()
    open(E.SPELLS, "wb").write(out)
    print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
