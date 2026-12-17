#!/usr/bin/env python3
r"""
build_reborn_dragon_pfs.py -- the data half of the Reborn Dragon spell (build_reborn_dragon.py):
Spells.pfs record 108 (spell 98).

    python build_scripts/build_reborn_dragon_pfs.py            dry run + state
    python build_scripts/build_reborn_dragon_pfs.py --apply     write the record
    python build_scripts/build_reborn_dragon_pfs.py --undo      remove it

Splice machinery is build_embrittle_pfs.py's (records sorted by id, wide index entry inserted,
later offsets shifted, CRC repaired, every other record proved byte-identical), imported.

RECORD 108 = Fire Aura's record 50 (the donor class, TFireAura, so its cast animation, sound and
image-sequence skeleton are structurally right) with:
    tag 0x0A  description        tag 0x0C  book icon -> 31, Summon Black Dragon's (shared; a
                                           dedicated icon is one constant here)
    tag 0x0D  mana 500           tag 0x0E  upkeep 0 (not an enchantment)
    tag 0x0F  research 300       tag 0x10  sphere 0 (Cosmos)      tag 0x11  tier 4
    tag 0x12  caster family 3 (Enchanter), Fire Aura's own -- kept
Owner's numbers, 2026-11-03.  The research figure only prices Wizard's Tower offers: tier research
grants Cosmos IV whole for its flat 800 (build_tierresearch_dll.py).  Once the record exists the
data file wins over the registration cave's pokes.
"""
import importlib.util, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_emb", os.path.join(HERE, "build_embrittle_pfs.py"))
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
from aowepack_patch import kill_aow                          # noqa: E402

SPELL_ID = 98
SPELL_REC, SPELL_DONOR = SPELL_ID + 10, 40 + 10
ICON = 31
MANA, UPKEEP, RESEARCH, SPHERE, TIER, FAMILY = 500, 0, 300, 0, 4, 3
TAG_UPKEEP, TAG_FAMILY = 0x0E, 0x12
SPELL_DESC = ("Remakes the casting hero as a Reborn Dragon, once: it loses Walking, gains Flying, "
              "Witchfire and Monster and the Reborn Dragon's base attributes, keeps its race, "
              "alignment and other abilities, and may spend its skill points again. Heroes only.")


def build_spell_body(donor):
    ent, dsz = E.T.body_dir(donor)
    f = dict(E.T.slice_fields(donor, ent, dsz))
    assert f.get(E.TAG_SPHERE) == b"\x05" and f.get(E.TAG_TIER) == b"\x02", "donor is not Fire Aura's record"
    assert f.get(TAG_FAMILY) == bytes([FAMILY]), "Fire Aura's caster family is no longer %d" % FAMILY
    f[E.TAG_DESC] = E.pstr32(SPELL_DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[TAG_UPKEEP] = struct.pack("<I", UPKEEP)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    img = bytearray(f[E.TAG_IMG])
    needle = struct.pack("<I", len(E.ICON_PATH)) + E.ICON_PATH
    hits = [i for i in range(len(img) - len(needle)) if img[i:i + len(needle)] == needle]
    assert len(hits) == 1, "expected exactly one %s in tag 0x0C, found %d" % (E.ICON_PATH, len(hits))
    struct.pack_into("<I", img, hits[0] + len(needle) + 3, ICON)
    f[E.TAG_IMG] = bytes(img)
    return E.reserialise(f)


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    label, path = "Spells.pfs record %d" % SPELL_REC, E.SPELLS
    d = E.read(path)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: %s CRC residue already wrong" % label)
    base, _ent, _ws, span = E.records(d)
    want = build_spell_body(E.body_of(d, base, span, SPELL_DONOR))
    present = SPELL_REC in span
    match = present and E.body_of(d, base, span, SPELL_REC) == want
    print("  %s: %s" % (label, "present, matches" if match else "PRESENT, differs" if present else "absent"))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")
        return
    if (apply_ and match) or (undo and not present):
        print("\nnothing to do")
        return
    out = bytearray(d)
    if present:
        out = E.remove(out, SPELL_REC)
    if apply_:
        out = E.insert(out, SPELL_REC, SPELL_DONOR, build_spell_body)[0]
    E.fix_crc(out)
    problem = E.audit(d, out, SPELL_REC, expect_present=apply_)
    if problem:
        sys.exit("ABORT: %s audit failed -- %s (nothing written)" % (label, problem))
    kill_aow()
    open(path, "wb").write(out)
    print("  %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
