#!/usr/bin/env python
r"""
build_spirit_sight_pfs.py -- the data half of Spirit Sight (build_spirit_sight.py): Spells.pfs
record 153 (spell 143) and Ability.pfs record 219 (the enchantment 0xD1).

    python build_scripts/build_spirit_sight_pfs.py            dry run + state
    python build_scripts/build_spirit_sight_pfs.py --apply     write the two records
    python build_scripts/build_spirit_sight_pfs.py --undo      remove them

Splice machinery is build_embrittle_pfs.py's (sorted insert, wide index, CRC repaired, every other
record proved byte-identical); the tag-0x0C parser is build_deathfire_pfs.py's.

SPELL RECORD 153 = Enchant Weapon's record 26 (same class, TEnchantWeapon: its cast effect and
sound) with the owner's description, mana 20, upkeep 5, research 160 (the dual tier-3 pricing
figure: it prices Wizard's Tower offers), sphere 7 (dual), tier 2, caster family 3 (Enchanter).
The code registration sets the name "Spirit Sight"; the spell's level 3 (build_spirit_sight.py)
is the Dispel level of a dual tier-2 enchantment.
ABILITY RECORD 219 (E, "Spirit Sight") = Enchant Weapon's enchantment record 164 (tag 9 = 00 00:
never offered, a status) with a new description.
The book icon is SpellIcn index 193: the AoWx Magic Sight eye on Ziggurat's Life/Cosmos yin-yang
(Life left, Cosmos right; build_dual_spell_icons.py + spirit_sight_icon.json).
The cast overlay is the AoWx Magic Sight cast FX: the 16-frame Images/Effects/MSight.ILB, copied
from the sidecar build_scripts/spirit_sight_castfx.ilb; the Spells.pfs cast entry is rewired from
EFFECTS\MAGIC.ILB to EFFECTS\MSIGHT.ILB with 7 delay frames + ids 0..15 (the AoWx castfx frame
list).  The side image is still Enchant Weapon's.  The sidecar and the record rewrite are part of
this script, so a re-apply keeps the cast FX.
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

SPELL_REC, SPELL_DONOR = 143 + 10, 16 + 10
ENCH_REC, ENCH_DONOR = 0xD1 + 10, 0x9A + 10
ICON = 193                                       # the AoWx Magic Sight icon (owner, 2026-12-16)
CASTFX_SIDE = os.path.join(HERE, "spirit_sight_castfx.ilb")
CASTFX_DST = os.path.join(E.GAME, "Images", "Effects", "MSight.ILB")
CASTFX_DELAYS, CASTFX_FRAMES = 7, 16
MANA, UPKEEP, RESEARCH, SPHERE, TIER, FAMILY = 20, 5, 160, 7, 2, 3
TAG_UPKEEP = 0x0E
SPELL_DESC = "Enchants a unit with Spirit Sight, granting it True Seeing and +2 vision range."
ENCH_DESC = "Grants True Seeing and +2 vision range."


def build_spell_body(donor):
    f = DF.fields(donor)
    assert f.get(E.TAG_DESC, b"")[4:].startswith(b"A powerful enchantment"), "donor is not Enchant Weapon's record"
    f[E.TAG_DESC] = E.pstr32(SPELL_DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[TAG_UPKEEP] = struct.pack("<I", UPKEEP)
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
    f[DF.TAG_IMG] = rewire_entry(bytes(f[DF.TAG_IMG]))
    return E.reserialise(f)


def rewire_entry(blob):
    """Replace the EFFECTS\\MAGIC.ILB cast entry with our EFFECTS\\MSIGHT.ILB eye frames.
    The frame list is 7 blank delays + the 16 MSight frames, default id 0; the path/flags,
    xoff/yoff and the entry's trailing dword are kept.  AoWx's castfx rewire, applied to the
    record 153 gfx blob instead of rebuilding the whole file."""
    m = blob.find(b"EFFECTS\\MAGIC.ILB")
    assert m >= 0, "no EFFECTS\\MAGIC.ILB cast entry in the spell gfx blob"
    lenpos = m - 4
    assert struct.unpack_from("<I", blob, lenpos)[0] == 17, "MAGIC.ILB path length changed"
    p = m + 17
    b3 = bytes(blob[p:p + 3])
    xoff, yoff = struct.unpack_from("<ii", blob, p + 7)
    z = struct.unpack_from("<I", blob, p + 15)[0]
    cnt = struct.unpack_from("<I", blob, p + 19)[0]
    entry_end = p + 23 + cnt * 4
    newpath = b"EFFECTS\\MSIGHT.ILB"
    frames = [0x3E7] * CASTFX_DELAYS + list(range(CASTFX_FRAMES))
    ne = struct.pack("<I", len(newpath)) + newpath + b3
    ne += struct.pack("<I", 0)
    ne += struct.pack("<ii", xoff, yoff)
    ne += struct.pack("<I", z)
    ne += struct.pack("<I", len(frames))
    for fr in frames:
        ne += struct.pack("<I", fr)
    return bytes(blob[:lenpos]) + ne + bytes(blob[entry_end:])


def build_ench_body(donor):
    f = DF.fields(donor)
    assert f.get(9) == b"\x00\x00", "donor's tag 9 is %r, expected 00 00 -- wrong donor" % f.get(9)
    f[E.ABIL_TAG_DESC] = E.pstr32(ENCH_DESC)
    return E.reserialise(f)


TARGETS = [
    ("Spells.pfs  record %d" % SPELL_REC, E.SPELLS, SPELL_REC, SPELL_DONOR, build_spell_body),
    ("Ability.pfs record %d" % ENCH_REC, E.ABILS, ENCH_REC, ENCH_DONOR, build_ench_body),
]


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
    side = open(CASTFX_SIDE, "rb").read()
    dst_exists = os.path.exists(CASTFX_DST)
    dst = open(CASTFX_DST, "rb").read() if dst_exists else None
    print("  cast FX %s: %s" % (os.path.basename(CASTFX_DST),
                                "matches" if dst == side else "absent" if not dst_exists else "differs"))
    if undo:
        if dst_exists:
            os.remove(CASTFX_DST)
            print("    REMOVED cast FX file")
    elif apply_:
        if dst != side:
            kill_aow()
            open(CASTFX_DST, "wb").write(side)
            print("    WRITTEN cast FX file (%d B)" % len(side))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")


if __name__ == "__main__":
    main()
