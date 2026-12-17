#!/usr/bin/env python3
r"""
build_british_spelling.py -- American spellings in three text fields the game shows become British:
Release/Spells.pfs tag 10 (spell descriptions), Release/Ability.pfs tag 5 (ability cards) and
Release/Unitres.pfs tag 0x1A (unit descriptions).  One word per row; nothing else in a text changes.
Owner's rule: British English throughout (applied 2026-12-17, after the manual review's clarity
report listed the American spellings the manual prints from the cards).

    python3 -B build_scripts/build_british_spelling.py             dry run: each row and its state
    python3 -B build_scripts/build_british_spelling.py --apply     respell the pending rows
    python3 -B build_scripts/build_british_spelling.py --undo      put the American spelling back
    ... --game DIR     work on another folder that holds Release/ (a scratch copy of the three files)

THE ROWS are the table ROWS below: file, record, the American word, the British word, how many
times the record's text holds it, and the card or unit (a label, not checked).  60 words in 51
records: 9 spell descriptions, 1 ability card, 41 unit descriptions.  Found by scanning every text
run of every field of the three files for the -or/-our, -er/-re, -ize/-ise, -yze/-yse, single and
double l, -ense/-ence, -ll/-l families and a word list (gray, plow, mold, sulfur, toward ...), then
reading the whole vocabulary once.

WHAT STAYS AMERICAN, AND WHY
  * "Defense" (20 uses in spell and ability texts) names the stat, and the game's own interface
    writes it so: AoWz.exe's forms caption DefLbl "Defense" in THeroUpgradeDlg and TLeaderSetupWin,
    and the hint of UDefense in TUnitWindow and TTCUnit reads "Defense is the ability of a unit to
    avoid being hit by physical attacks." (Dict/AoW.txt lists the same strings).  No live module
    and no dictionary holds "Defence".  One card already says "Defence" (Ability.pfs 178,
    Bloodlust); it is left as it is.
  * Names.  Spell, ability and unit names are not in these fields (the first two come from the
    modules' resource strings; a unit's are tags 0x0A / 0x0B), so Channeling, Tunneling and
    Vaporize are untouched.  File names in Spells.pfs tag 11 (SFX\ATTACK\VAPOR.WAV) are untouched.
  * Words that are the same in both: offensive, prized, laborious, practice as a noun (the verb in
    Unitres.pfs 126 becomes practise), seized, story.

THE WRITE
  build_heroic_spellcasting.py's whole-file writer (split / join, decode_dir / encode_dir), the one
  the holder scripts use.  Before anything is planned each file must rebuild byte for byte from its
  own parts.  A row's state is read from the text by whole-word counts: pending = n American and
  no British, installed = no American and n British; any other count aborts the run with nothing
  written.  After planning: the record list is unchanged, every record without a row is
  byte-identical, an edited record has the same tags in the same order with every other field
  identical and the same directory shape (small and wide entry counts), the text reads back, the
  file grows by exactly the letters added, and the CRC residue holds.  Each file is written whole
  through aowepack_patch.write_atomic (a temporary file, then a rename).  No snapshot; no process
  is looked for or stopped.
  --undo puts the American word back in every row that holds the British one; --apply and --undo
  round-trip the three files byte for byte.

COUPLINGS
  * build_pfs_typos.py: its full-text rows for Spells.pfs 43 (Fury) and 83 (Healing Showers) carry
    "Instils" and "vigour" in their `new`, with the American text as an accepted `old`.  Undo this
    script and those two rows show as pending there.
  * build_dual_moves_pfs.py recognises Spells.pfs 83 by the start of its description; the start
    is cut before the respelt word ("Restores the vigo") so that it holds either way.
  * build_blazing_moon_pfs.py builds Spells.pfs 105 whole from its SPELL_DESC, which now says
    "towards"; before the change its --apply would have written "toward" back.
  * build_card_texts_2026_12_17.py has no record in common with this script.
  * Dict/Release.mld holds translation rows keyed on vanilla's English text: a respelt text no
    longer matches its row.  Harmless in an English game (04-spells-modded.md, Astral Ward).
  * `Ziggurat release/Release/` is restaged by mod_manifest.py --stage, not written here.
  * AoWzEd.exe saves these files whole: an editor that was opened before --apply and saves its
    resources afterwards writes the American spellings back.  The dry run then shows the rows as
    pending.

Not seen in game.
"""
import argparse
import os
import re
import struct
import sys
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import aowepack_patch as P                                                     # noqa: E402  (write_atomic only)
import pfs                                                                     # noqa: E402
from build_heroic_spellcasting import decode_dir, encode_dir, split, join      # noqa: E402
from build_pfs_typos import PFS_RESIDUE                                        # noqa: E402

# file -> (records carry a 4-byte class word before the directory, the text field's tag)
FILES = {"Spells.pfs": (False, 10), "Ability.pfs": (False, 5), "Unitres.pfs": (True, 0x1A)}

# (file, record, American, British, occurrences in the record's text, card or unit)
ROWS = [
    ("Spells.pfs", 11, "centered", "centred", 1, "Conceal Area"),
    ("Spells.pfs", 43, "Instills", "Instils", 1, "Fury"),
    ("Spells.pfs", 54, "traveling", "travelling", 1, "Enchanted Roads"),
    ("Spells.pfs", 77, "favor", "favour", 1, "Animate Hero"),
    ("Spells.pfs", 79, "favorable", "favourable", 1, "Call Hero"),
    ("Spells.pfs", 83, "vigor", "vigour", 1, "Healing Showers"),
    ("Spells.pfs", 105, "toward", "towards", 1, "Blazing Moon"),
    ("Spells.pfs", 115, "paralyzing", "paralysing", 1, "Terror"),
    ("Spells.pfs", 131, "vapor", "vapour", 1, "Vaporize"),
    ("Ability.pfs", 125, "offense", "offence", 1, "Extra Strike"),
    ("Unitres.pfs", 7, "fueled", "fuelled", 1, "Air Galley"),
    ("Unitres.pfs", 20, "armor", "armour", 1, "Azrac Rider"),
    ("Unitres.pfs", 20, "sabers", "sabres", 1, "Azrac Rider"),
    ("Unitres.pfs", 21, "armored", "armoured", 1, "Azrac Swordsman"),
    ("Unitres.pfs", 37, "instills", "instils", 1, "Frostling Shaman"),
    ("Unitres.pfs", 62, "specialized", "specialised", 1, "Turtle Catapult"),
    ("Unitres.pfs", 91, "armored", "armoured", 1, "Halfling Cleric"),
    ("Unitres.pfs", 92, "traveling", "travelling", 1, "Halfling Pony Rider"),
    ("Unitres.pfs", 93, "armored", "armoured", 1, "Halfling Swordsman"),
    ("Unitres.pfs", 97, "humor", "humour", 1, "Leprechaun"),
    ("Unitres.pfs", 109, "organized", "organised", 1, "Dwarf Cleric"),
    ("Unitres.pfs", 110, "rivaling", "rivalling", 1, "Dwarf Boar Rider"),
    ("Unitres.pfs", 112, "armor", "armour", 1, "Dwarf Berserker"),
    ("Unitres.pfs", 112, "plowing", "ploughing", 1, "Dwarf Berserker"),
    ("Unitres.pfs", 112, "honored", "honoured", 1, "Dwarf Berserker"),
    ("Unitres.pfs", 114, "utilizing", "utilising", 1, "Dwarven Balloon"),
    ("Unitres.pfs", 115, "molded", "moulded", 1, "Dwarf First Born"),
    ("Unitres.pfs", 117, "equalized", "equalised", 1, "Dwarf Arbalest"),
    ("Unitres.pfs", 126, "practice", "practise", 1, "Highman Archer"),
    ("Unitres.pfs", 131, "armor", "armour", 1, "Titan"),
    ("Unitres.pfs", 134, "armored", "armoured", 1, "Highman Avenger"),
    ("Unitres.pfs", 147, "armored", "armoured", 1, "Dark Elf Longswordman"),
    ("Unitres.pfs", 150, "honor", "honour", 1, "Spider Queen"),
    ("Unitres.pfs", 153, "armored", "armoured", 1, "Dark Elf Sergeant"),
    ("Unitres.pfs", 163, "honor", "honour", 4, "Orc Shaman"),
    ("Unitres.pfs", 165, "honor", "honour", 1, "Orc Swordsman"),
    ("Unitres.pfs", 166, "armor", "armour", 1, "Orc Warlord"),
    ("Unitres.pfs", 166, "maneuvers", "manoeuvres", 1, "Orc Warlord"),
    ("Unitres.pfs", 168, "capitalize", "capitalise", 1, "Doom Bat"),
    ("Unitres.pfs", 168, "honored", "honoured", 1, "Doom Bat"),
    ("Unitres.pfs", 169, "honor", "honour", 1, "Orc Assassin"),
    ("Unitres.pfs", 171, "honor", "honour", 1, "Orc Axeman"),
    ("Unitres.pfs", 181, "neighbors", "neighbours", 1, "Goblin Shaman"),
    ("Unitres.pfs", 183, "armor", "armour", 1, "Goblin Spearman"),
    ("Unitres.pfs", 186, "utilize", "utilise", 1, "Goblin Bomber"),
    ("Unitres.pfs", 187, "terrorizing", "terrorising", 1, "Karagh"),
    ("Unitres.pfs", 200, "travelers", "travellers", 1, "Undead Knight"),
    ("Unitres.pfs", 205, "favors", "favours", 1, "Demon"),
    ("Unitres.pfs", 216, "armor", "armour", 1, "Gold Dragon"),
    ("Unitres.pfs", 222, "traveled", "travelled", 1, "Black Spider"),
    ("Unitres.pfs", 236, "armor", "armour", 1, "Giant Frog"),
    ("Unitres.pfs", 246, "sulfur", "sulphur", 1, "Bombard"),
    ("Unitres.pfs", 250, "civilized", "civilised", 1, "Battering Ram"),
    ("Unitres.pfs", 251, "utilize", "utilise", 1, "Catapult"),
    ("Unitres.pfs", 255, "specialized", "specialised", 1, "Builder"),
    ("Unitres.pfs", 255, "willfully", "wilfully", 1, "Builder"),
    ("Unitres.pfs", 274, "armored", "armoured", 1, "Azrac Scorpion Man"),
]


def pat(word):
    return re.compile(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(word))


def validate_table():
    seen = {}
    for fname, rec, us, gb, n, _label in ROWS:
        assert fname in FILES and n >= 1, (fname, rec, us)
        assert us != gb and us.isalpha() and gb.isalpha(), (fname, rec, us)
        assert not pat(us).search(gb) and not pat(gb).search(us), "%s / %s cannot be told apart" % (us, gb)
        words = seen.setdefault((fname, rec), set())
        assert us not in words and gb not in words, "%s %d: a word is in two rows" % (fname, rec)
        words.update((us, gb))


def game_dir(arg):
    """The folder that holds Release/.  Default: two levels above build_scripts/, which must be the
    Ziggurat folder (AoWz.exe beside Release/; the vanilla root has no AoWz.exe)."""
    if arg:
        g = os.path.abspath(arg)
    else:
        g = os.path.abspath(os.path.join(HERE, "..", ".."))
        if not os.path.isfile(os.path.join(g, "AoWz.exe")):
            sys.exit("ABORT: the folder two levels above this script holds no AoWz.exe: not the Ziggurat folder")
    if not os.path.isdir(os.path.join(g, "Release")):
        sys.exit("ABORT: no Release folder in the target folder")
    return g


def text_field(fields, tag):
    """(index in fields, text) of the record's one text field: a u32 length, then the bytes."""
    at = [i for i, (t, _b) in enumerate(fields) if t == tag]
    if len(at) != 1:
        raise ValueError("the record has %d fields with tag %d" % (len(at), tag))
    v = fields[at[0]][1]
    if len(v) < 4 or struct.unpack_from("<I", v)[0] != len(v) - 4:
        raise ValueError("tag %d is not a length-prefixed text" % tag)
    return at[0], v[4:].decode("latin-1")


def dir_shape(body, top):
    p = 4 if top else 0
    n = body[p]
    return n & 0x7F, struct.unpack_from("<I", body, p + 1)[0] if n & 0x80 else 0


def load(path, top):
    """(file bytes, base, index entries, record bodies); aborts unless the file rebuilds exactly."""
    d = open(path, "rb").read()
    base, ent, bodies = split(d)                         # refuses a file whose CRC is already wrong
    if any(encode_dir(*decode_dir(b, top)) != b for b in bodies) or join(d, base, ent, bodies) != d:
        sys.exit("ABORT: %s does not rebuild byte for byte from its parts; not rewritten" % os.path.basename(path))
    return d, base, ent, bodies


def main():
    ap = argparse.ArgumentParser(description="British spelling in spell, ability and unit texts")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="respell the pending rows (default: dry run)")
    g.add_argument("--undo", action="store_true", help="put the American spelling back")
    ap.add_argument("--game", metavar="DIR", help="another folder that holds Release/ (a scratch copy)")
    a = ap.parse_args()
    validate_table()
    game = game_dir(a.game)
    print("build_british_spelling -- %d words in %d records%s" % (
        sum(r[4] for r in ROWS), len({(r[0], r[1]) for r in ROWS}), " (scratch copy)" if a.game else ""))

    loaded, n_new, foreign = {}, 0, 0
    for fname, (top, tag) in FILES.items():
        path = os.path.join(game, "Release", fname)
        if not os.path.isfile(path):
            sys.exit("ABORT: Release/%s not found" % fname)
        d, base, ent, bodies = load(path, top)
        index = {e[0]: i for i, e in enumerate(ent)}
        loaded[fname] = (path, d, base, ent, bodies, index)
        for _f, rec, us, gb, n, label in (r for r in ROWS if r[0] == fname):
            if rec not in index:
                st, got = "FOREIGN", "no such record"
            else:
                try:
                    _i, txt = text_field(decode_dir(bodies[index[rec]], top)[1], tag)
                    c = (len(pat(us).findall(txt)), len(pat(gb).findall(txt)))
                    st = "old" if c == (n, 0) else "new" if c == (0, n) else "FOREIGN"
                    got = "%d American, %d British, expected %d of one" % (c[0], c[1], n)
                except ValueError as e:
                    st, got = "FOREIGN", str(e)
            n_new += st == "new"
            foreign += st == "FOREIGN"
            print("%s %-11s rec %3d  %-24s %-11s -> %-11s x%d  %s" % (
                {"new": "[= ]", "old": "[  ]", "FOREIGN": "[x ]"}[st], fname, rec, label[:24], us, gb, n,
                {"new": "British", "old": "American", "FOREIGN": "UNEXPECTED: " + got}[st]))
    if foreign:
        sys.exit("ABORT: %d of %d rows are in neither state; nothing written" % (foreign, len(ROWS)))
    print("state: %s" % ("INSTALLED" if n_new == len(ROWS) else "NOT INSTALLED" if n_new == 0
                         else "PARTLY INSTALLED (%d of %d rows)" % (n_new, len(ROWS))))
    if not (a.apply or a.undo):
        print("(dry run -- nothing written)")
        return 0

    # plan the three files completely before any is written
    outs = []
    for fname, (top, tag) in FILES.items():
        path, d, base, ent, bodies, index = loaded[fname]
        new_bodies, want, grow, words = list(bodies), {}, 0, 0
        for _f, rec, us, gb, n, _label in (r for r in ROWS if r[0] == fname):
            frm, to = (gb, us) if a.undo else (us, gb)
            i = index[rec]
            prefix, fields = decode_dir(new_bodies[i], top)
            at, txt = text_field(fields, tag)
            if not pat(frm).search(txt):
                continue                                  # this row already holds the target word
            new, k = pat(frm).subn(to, txt)
            if k != n or pat(to).sub(frm, new) != txt:
                sys.exit("ABORT: %s rec %d: %s does not replace cleanly; nothing written" % (fname, rec, frm))
            fields[at] = (tag, struct.pack("<I", len(new)) + new.encode("latin-1"))
            new_bodies[i] = encode_dir(prefix, fields)
            want[rec] = new
            grow += (len(to) - len(frm)) * n
            words += n
        if not want:
            continue
        out = join(d, base, ent, new_bodies)
        # ---- verify before write
        if [r for r, _b in pfs.parse_index(out)] != [e[0] for e in ent]:
            sys.exit("ABORT: %s: the record list changed; nothing written" % fname)
        _b2, ent2, bodies2 = split(out)
        if len(out) - len(d) != grow or zlib.crc32(out[4:]) & 0xFFFFFFFF != PFS_RESIDUE:
            sys.exit("ABORT: %s: size or CRC is not what the rows give; nothing written" % fname)
        for (rid, *_r), old, new in zip(ent2, bodies, bodies2):
            if rid not in want:
                if old != new:
                    sys.exit("ABORT: %s: record %d changed and has no row; nothing written" % (fname, rid))
                continue
            (p0, f0), (p1, f1) = decode_dir(old, top), decode_dir(new, top)
            same = (p0 == p1 and [t for t, _v in f0] == [t for t, _v in f1]
                    and all(x == y for x, y in zip(f0, f1) if x[0] != tag)
                    and dir_shape(old, top) == dir_shape(new, top)
                    and encode_dir(p1, f1) == new and text_field(f1, tag)[1] == want[rid])
            if not same:
                sys.exit("ABORT: %s: record %d is not the planned edit; nothing written" % (fname, rid))
        outs.append((fname, path, d, out, words, len(want)))
    if not outs:
        print("nothing to do")
        return 0
    for fname, path, d, out, words, recs in outs:
        P.write_atomic(path, out, expect=d)
        print("%s Release/%s: %d word%s in %d record%s, %d -> %d B, every other record identical, CRC repaired" % (
            "UNDONE " if a.undo else "APPLIED", fname, words, "" if words == 1 else "s", recs,
            "" if recs == 1 else "s", len(d), len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
