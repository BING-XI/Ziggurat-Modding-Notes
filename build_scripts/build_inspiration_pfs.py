#!/usr/bin/env python3
r"""
build_inspiration_pfs.py -- the data half of Inspiration (build_inspiration.py): Spells.pfs record
142 (spell 132) and Ability.pfs record 143 (its enchantment, ability 0x85).

    python build_scripts/build_inspiration_pfs.py            dry run + state
    python build_scripts/build_inspiration_pfs.py --apply     write both records
    python build_scripts/build_inspiration_pfs.py --undo      remove both again

Splice machinery is build_embrittle_pfs.py's (records sorted by id, wide index entry inserted,
later offsets shifted, CRC repaired, every other record proved byte-identical), imported, as in
build_regen_spell_pfs.py.

SPELL RECORD 142 = Stone Skin's record 27 (same class, TStoneSkin: its cast animation and sounds)
with:
    tag 0x0A  description        tag 0x0C  the SPELLICN.ILB book icon index -> 182
    tag 0x0D  mana 10            tag 0x0E  upkeep 3
    tag 0x0F  research 80 (the single tier-2 figure: it prices Wizard's Tower offers)
    tag 0x10  sphere 7 (dual)    tag 0x11  tier 1
    tag 0x12  caster family 3 (Enchanter), Stone Skin's own -- kept
Owner's numbers, 2026-11-09.  Once the record exists the data file wins over the cave's pokes.
Description reworded to the owner's text on 2026-11-25: "Provides the unit with +4 experience
trickle, +8 on heroes."  Re-applying resets the image phase bytes an editor save re-randomised in
tag 0x0C; they are cosmetic.

ABILITY RECORD 143 = Stone Skin's enchantment record 163 (tag 9 = 00 00: never offered in the
editor, on items or at level-up) with only the description: the spell's text, by the owner's
choice on 2026-11-26 (it read "Enchantment gives the unit 4 experience each turn, or 8 if it is a
hero.").

ICON 182 is build_dual_spell_icons.py's: apply that first, or the book indexes past the icon file.
"""
import importlib.util, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_emb", os.path.join(HERE, "build_embrittle_pfs.py"))
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
from aowepack_patch import kill_aow                          # noqa: E402

SPELL_REC, SPELL_DONOR = 132 + 10, 17 + 10
ABIL_REC, ABIL_DONOR = 0x85 + 10, 0x99 + 10
ICON = 182
MANA, UPKEEP, RESEARCH, SPHERE, TIER = 10, 3, 80, 7, 1
TAG_UPKEEP = 0x0E
SPELL_DESC = "Provides the unit with +4 experience trickle, +8 on heroes."
ABIL_DESC = SPELL_DESC


def build_spell_body(donor):
    ent, dsz = E.T.body_dir(donor)
    f = dict(E.T.slice_fields(donor, ent, dsz))
    assert f.get(E.TAG_SPHERE) == b"\x03" and f.get(E.TAG_TIER) == b"\x02", "donor is not Stone Skin's record"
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


def build_abil_body(donor):
    ent, dsz = E.T.body_dir(donor)
    f = dict(E.T.slice_fields(donor, ent, dsz))
    assert f.get(9) == b"\x00\x00", "donor's tag 9 is %r, expected 00 00 -- wrong donor" % f.get(9)
    f[E.ABIL_TAG_DESC] = E.pstr32(ABIL_DESC)
    return E.reserialise(f)


TARGETS = [
    ("Spells.pfs  record %d" % SPELL_REC, E.SPELLS, SPELL_REC, SPELL_DONOR, build_spell_body),
    ("Ability.pfs record %d" % ABIL_REC, E.ABILS, ABIL_REC, ABIL_DONOR, build_abil_body),
]


def icon_present():
    """True once SpellIcn.ILB and its twin both carry ICON (re_tools/spell_icons.py)."""
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import spell_icons
    game = os.path.abspath(os.path.join(HERE, "..", ".."))
    for name in ("SpellIcn.ILB", "_SpellIcn.ILB"):
        d = open(os.path.join(game, "Images", name), "rb").read()
        if ICON not in {r["id"] for r, _subs in spell_icons.walk(d)[0]}:
            return False
    return True


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    if apply_ and not icon_present():
        sys.exit("ABORT: icon %d is not in both SpellIcn.ILB twins -- apply build_dual_spell_icons.py first" % ICON)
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
        print("  icon %d: %s" % (ICON, "in both twins" if icon_present() else "NOT YET in SpellIcn.ILB"))
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")


if __name__ == "__main__":
    main()
