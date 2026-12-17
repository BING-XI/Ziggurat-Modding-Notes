#!/usr/bin/env python
r"""
build_magic_missile_pfs.py -- the data half of Magic Missile (build_magic_missile.py,
build_magic_missile_tc.py): Spells.pfs record 149 (spell 139).

    python build_scripts/build_magic_missile_pfs.py            dry run + state
    python build_scripts/build_magic_missile_pfs.py --apply     write the record
    python build_scripts/build_magic_missile_pfs.py --undo      remove it

Splice machinery is build_embrittle_pfs.py's (sorted insert, wide index, CRC repaired, every other
record proved byte-identical); the tag-0x0C parser is build_deathfire_pfs.py's.

RECORD 149 = Flaming Arrow's record 133 (same class and battle class 6) with the description, mana 9,
  research 100 (the Wizard's Tower price; Cosmos II is researched whole), sphere 0 (Cosmos), tier 2,
  the owner's numbers (2026-11-21); caster family kept from the donor; the book icon 189
  (build_dual_spell_icons.py); and:
  IMAGES  slot 0, the flying head TfxHS draws looped at the path point: EFFECTS\MMISSILE.ILB 0-7
          (build_magic_missile_fx.py) at (-16, -18); slot 1, the trail drawn behind it: 10-17 at
          (-16, -18).  Every other field of both slots is Flaming Arrow's (timing, flags).
  SOUND   two cues, in the layout every vanilla two-cue combat spell shares (spell 107's list is the
          template): cue 0 SFX\ZATK\MMLAUNCH.WAV, played per missile at launch
          (build_magic_missile_tc.py's cave_snd); cue 1 SFX\ZATK\MMHIT.WAV at each landing
          (build_magic_missile_sound.py makes both from the owner's files).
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

SPELL_ID = 139
REC, DONOR, SFX_FROM = SPELL_ID + 10, 123 + 10, 107 + 10     # Flaming Arrow 123; spell 107's two-cue list
ICON = 189
MANA, RESEARCH, SPHERE, TIER = 9, 100, 0, 2
FIRE = 5
TAG_SFX = 0x0B
ART = b"EFFECTS\\MMISSILE.ILB"
HEAD, TRAIL, XS, YS = list(range(0, 8)), list(range(10, 18)), -16, -18
LAUNCH, HIT = b"SFX\\ZATK\\MMLAUNCH.WAV", b"SFX\\ZATK\\MMHIT.WAV"
DESC = ("Fires one missile for every 3 points of the caster's Resistance, at least one, each 15 attack "
        "and 3 magic damage. The missiles swing out left and right in turn and curve back into the "
        "target. Anything standing on a missile's path stops it, and a unit there takes the hit.")
CUE0_HEAD = b"\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00"
CUE1_HEAD = b"\x02\x00!\x00\x02\x05\x00\x01\x04\x01\x00\x00\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00"


def two_cues(a, b):
    cue0 = CUE0_HEAD + bytes([len(a)]) + a
    return b"\x01\x01\x00\x02\x00\x00\x01" + bytes([len(cue0)]) + cue0 + CUE1_HEAD + bytes([len(b)]) + b


def check_template(rec):
    """Spell 107's list must be exactly two_cues() of its own two names."""
    s = DF.fields(rec)[TAG_SFX]
    k = 8 + len(CUE0_HEAD)
    n0 = s[k:k + 1 + s[k]][1:]
    j = k + 1 + len(n0) + len(CUE1_HEAD)
    n1 = s[j + 1:j + 1 + s[j]]
    assert two_cues(n0, n1) == s, "spell 107's sound list is not the two-cue layout"


def build(donor):
    f = DF.fields(donor)
    assert f.get(E.TAG_SPHERE) == bytes([FIRE]), "donor is not Flaming Arrow's record"
    f[E.TAG_DESC] = E.pstr32(DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    f[TAG_SFX] = two_cues(LAUNCH, HIT)
    slots = DF.seq_parse(f[DF.TAG_IMG])
    for k, ids in ((0, HEAD), (1, TRAIL)):
        s = slots[k]
        assert s is not None and s["kind"] == 4 and s["chain"] is None, "Flaming Arrow's slot %d moved" % k
        s["name"], s["frames"], s["xs"], s["ys"] = ART, list(ids), XS, YS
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
    check_template(E.body_of(d, base, span, SFX_FROM))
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
