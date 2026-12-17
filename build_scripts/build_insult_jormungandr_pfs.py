#!/usr/bin/env python
r"""
build_insult_jormungandr_pfs.py -- the data half of Insult Jormungandr (build_insult_jormungandr.py):
Spells.pfs record 141 (spell 131).

    python build_scripts/build_insult_jormungandr_pfs.py            dry run + state
    python build_scripts/build_insult_jormungandr_pfs.py --apply     write the record
    python build_scripts/build_insult_jormungandr_pfs.py --undo      remove it

Splice machinery is build_embrittle_pfs.py's (sorted insert, wide index, CRC repaired, every other
record proved byte-identical); the tag-0x0C parser is build_deathfire_pfs.py's.

SPELL RECORD 141 = Crusade's record 85 (same class, TCrusade: its image list, whose slot 10 is the book
  icon) with the description, mana 200, research 240 (the single tier-4 figure: it prices Wizard's
  Tower offers), sphere 7 (dual), tier 3, caster family 4 (Ritualist: a global ritual, the owner's
  plan labels it "Ritual"), the book icon 181 (build_dual_spell_icons.py) and Crusade's one-cue sound
  list with its file, SFX\ZSP\CRUSADEHORN.WAV, swapped for SFX\ATTACK\M_WATER.WAV (Water Mastery's
  cast sound, record 55 cue 0).  build_insult_jormungandr.py plays cue 0 when the cast resolves, as
  TCrusade.ExecuteTE does.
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

SPELL_REC, SPELL_DONOR = 131 + 10, 75 + 10      # Crusade is spell 75
SFX_FROM = 45 + 10                              # Water Mastery
HORN, WATER = b"SFX\\ZSP\\CRUSADEHORN.WAV", b"SFX\\ATTACK\\M_WATER.WAV"
ICON = 181
MANA, RESEARCH, SPHERE, TIER, FAMILY = 200, 240, 7, 3, 4
SPELL_DESC = ("Disturbs the slumber of the World Serpent. Sea serpents rise from the waters of every map level "
              "and attack indiscriminately.")


def water_sfx(donor_sfx):
    d = E.read(E.SPELLS)
    base, _ent, _ws, span = E.records(d)
    assert WATER in DF.fields(E.body_of(d, base, span, SFX_FROM))[DF.TAG_SFX], \
        "record %d's sounds are not Water Mastery's" % SFX_FROM
    assert donor_sfx.count(HORN) == 1 and donor_sfx.endswith(bytes([len(HORN)]) + HORN), \
        "Crusade's sound list is not the one-cue horn list"
    return donor_sfx[:-(len(HORN) + 1)] + bytes([len(WATER)]) + WATER


def build_spell_body(donor):
    f = DF.fields(donor)
    assert f.get(E.TAG_DESC, b"")[4:].startswith(b"Summons a band of independent holy warriors"), \
        "donor is not Crusade's record"
    f[DF.TAG_SFX] = water_sfx(f[DF.TAG_SFX])
    f[E.TAG_DESC] = E.pstr32(SPELL_DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    f[DF.TAG_FAMILY] = bytes([FAMILY])
    slots = DF.seq_parse(f[DF.TAG_IMG])
    icon = slots[10]
    assert icon is not None and icon["name"] == E.ICON_PATH and icon["kind"] == 0, "slot 10 is not the icon"
    icon["f20"] = ICON
    f[DF.TAG_IMG] = DF.seq_build(slots)
    assert DF.seq_parse(f[DF.TAG_IMG]) == slots
    return E.reserialise(f)


TARGETS = [("Spells.pfs  record %d" % SPELL_REC, E.SPELLS, SPELL_REC, SPELL_DONOR, build_spell_body)]


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    for label, path, rec, donor, builder in TARGETS:
        d = E.read(path)
        if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
            sys.exit("ABORT: %s CRC residue already wrong" % label)
        base, _ent, _ws, span = E.records(d)
        want = builder(E.body_of(d, base, span, donor))
        present = rec in span
        match = present and E.body_of(d, base, span, rec) == want
        print("  %s: %s" % (label, "present, matches" if match else "PRESENT, differs" if present else "absent"))
        if not (apply_ or undo) or (apply_ and match) or (undo and not present):
            continue
        out = bytearray(d)
        if present:
            out = E.remove(out, rec)
        if apply_:
            out = E.insert(out, rec, donor, builder)[0]
        E.fix_crc(out)
        problem = E.audit(d, out, rec, expect_present=apply_)
        if problem:
            sys.exit("ABORT: %s audit failed -- %s (nothing written)" % (label, problem))
        kill_aow()
        open(path, "wb").write(out)
        print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")


if __name__ == "__main__":
    main()
