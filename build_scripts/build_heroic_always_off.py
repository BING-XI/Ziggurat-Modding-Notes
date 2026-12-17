#!/usr/bin/env python3
r"""
build_heroic_always_off.py -- the ALWAYS set comes off every unit type, and the options that were
costed against it keep their worth.  Data only: Ziggurat/Release/Unitres.pfs.  Owner's ruling
2026-12-15: "the 'Always' levelup ... was a mistake ... it's okay to get rid of it, so that
guaranteed progression stops at gold.  Instead, progression of multi-level abilities will be one of
the heroic options, making it easier to fill out three good options per unit."

    python build_scripts/build_heroic_always_off.py                   dry run (lists every change)
    python build_scripts/build_heroic_always_off.py --apply
    python build_scripts/build_heroic_always_off.py --undo [--apply]   puts everything back (dry run)

WHAT GOES   tag 0x36 (ALWAYS_TAG, heroicchoice.py) wherever it holds abilities: 87 of the 179 types
when this was written.  84 are LADDER sets, one level past gold of each multi-level ability that
rises on the type's ranks (build_heroic_progressions.py, 2026-10-20; Spell Casting excepted), and
three were AUTHORED by hand and are listed below (the Human Charlatan, the Kobold, the Demon).  The
tag is dropped where it stands, last in the record; nothing else in the record moves.  The other 92
types carry the tag empty (00) and keep it: the editor writes an empty one again on every save, and
the data layer (build_heroicchoice_data.py) still loads and saves the tag.

WHAT KEEPS ITS WORTH   an option's levelled ability was costed against the type's Always level, one
above gold.  Only Marksmanship options were: 43 on 41 types.  41 of them go down one level (LOWER),
so that each still stands as many levels over gold as it did; one level byte changes in each and
nothing else in the option moves.  Two stay: the Azrac Yaka Avatar's options 2 and 3 hold
Marksmanship VI, which its Always set already gave -- they granted nothing, and at VI over a gold of
V they now grant one level.  No other levelled ability is in both a type's Always set and one of
its options (asserted while the sets are still there to see).

The rest of the removal: the game's grant is out of build_heroicchoice.py and the editor's tab out
of build_deved_heroicchoice.py (both 2026-12-15); build_heroic_progressions.py is retired.  A unit
that is already heroic keeps what it was granted: the abilities are merged into the unit and saved.

THE GUARDS  Forward takes an Always set off only while it still holds what it held on 2026-12-15 --
the ladder, by content, or the AUTHORED content -- and lowers an option only while it still holds
LOWER's "from" level; anything else in its place is "kept" and left alone.  --undo puts the AUTHORED
sets back byte for byte, the ladder sets back as build_heroic_progressions.py derives them from the
ranks, and raises an option only while it still holds LOWER's "to" level.  On the file as this
script wrote it, --undo is checked to give back the file as it was, byte for byte (BEFORE, AFTER).

Whole-file rebuild (build_heroic_spellcasting.py's codec): the index and every directory are
re-derived each run, the unmodified file must rebuild byte for byte before anything is written,
every record but the changed ones is proved identical, a changed record keeps every tag but the
ones it names byte for byte, each change is read back from the new bytes, a second pass must find
nothing to do, and the file on disk must still be the bytes that were read when it is written (then
read back once more).  On --apply a running game or editor is closed first (aowepack_patch.kill_aow:
they lock the file; not under AOW_GAME_DIR, which points this script at a copy for a rehearsal).

APPLIED 2026-12-15 at the owner's word ("Go ahead an delete 'always'"): 87 Always sets off (84
ladder, 3 authored) and 41 options lowered, all on the same 87 types; Unitres.pfs went from 192549 B
(md5 5c09f2ba4c69034afd0d62029b1d4efc) to 187692 B (7757629e1d17d4a92314307f2b5a08a1).  Rehearsed
on a copy first; a dry run of --undo on the live file as written plans the 87 and the 41 back and
gives the first md5, byte for byte.  Every script that writes Unitres.pfs was dry-run on the result:
each reads its own state, or an older failure that is the same before and after (build_heroic_
options.py and build_vision_levels.py at the Kobold, build_thaumaturgy_holders.py's owner codec on
the editor's re-saved owners, build_marksmanship_ladder.py, build_item_hpmv_data.py,
build_damhpdouble.py, build_statdouble.py).  Tested by launch only (AoWz.exe and AoWzEd.exe to the
main window from a hidden copy).  Unproven in play: that a unit turning Heroic now gets its option
alone (the grant code is gone; nothing new runs), and that the 41 lowered Marksmanship levels read
as intended in the choice window and on the card.
"""
import argparse, hashlib, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names
import heroicchoice as G
import build_heroic_progressions as HP
from aowepack_patch import kill_aow
from build_heroic_spellcasting import decode_dir, encode_dir, split, join

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
TARGET = os.path.join(GAME, "Release", "Unitres.pfs")

MARKS = 0x20

#: record id -> (name, the set by content: [(ability, level or None)] ascending, the owner as saved)
AUTHORED = {
    5: ("Human Charlatan", [(MARKS, 5), (0x3C, 4), (0x40, 6), (0xCD, 4)],
        bytes.fromhex("860100000002000304311e52366e42724cff00000058000000ce0000000000000001000010010000000000000000"
                      "0000000000000000200000000004000000200000003c00000040000000cd00000001200200020a000b01052000cd"
                      "020200020a000b000401200200020a000b0106400001200200020a000b0104cd00")),
    167: ("Kobold", [(0x38, None)], bytes.fromhex("0202000304390000000000000000000001")),
    205: ("Demon", [(0x1A, None), (0xCF, None)],
          bytes.fromhex("0202000304d00000000000000400000000000000000000000000000000000000000080")),
}

#: (record id, option 1..3) -> the Marksmanship level the option held, costed against the Always
#: level (gold + 1); it goes to one less, the same number of levels over gold.  Generated from the
#: file of 2026-12-15 and checked against the rule on every forward run that still finds the sets.
LOWER = {(7, 2): 8, (8, 2): 8, (22, 1): 8, (25, 3): 5, (28, 3): 6, (36, 3): 8, (45, 3): 8,
         (54, 3): 8, (58, 3): 6, (62, 2): 8, (63, 2): 8, (65, 2): 6, (66, 3): 8, (72, 3): 8,
         (73, 3): 6, (78, 2): 8, (90, 3): 6, (94, 3): 8, (97, 3): 6, (108, 2): 8, (117, 1): 8,
         (144, 3): 8, (172, 3): 8, (180, 3): 5, (184, 3): 6, (185, 3): 5, (198, 1): 6,
         (226, 2): 6, (231, 2): 8, (238, 3): 5, (246, 2): 8, (247, 2): 8, (248, 2): 6,
         (251, 2): 8, (252, 2): 8, (254, 2): 8, (256, 2): 8, (257, 2): 8, (258, 2): 8,
         (261, 2): 8, (263, 2): 8}

BEFORE = "5c09f2ba4c69034afd0d62029b1d4efc"   # Unitres.pfs as this script found it (192549 B)
AFTER = "7757629e1d17d4a92314307f2b5a08a1"    # ... and as it wrote it (187692 B)


def owner_content(owner):
    """An ability owner by content: [(id, level or None)] ascending."""
    if owner in (None, b"\0"):
        return []
    f = pfs.parse_dir(owner, top=False)
    out = []
    for a in pfs.abilities_of(f):
        lv = None
        if a + 0x32 in f:
            rec = f[a + 0x32]
            lv = pfs.parse_dir(rec, top=True)[HP.level_field(rec)][0]
        out.append((a, lv))
    return sorted(out)


def describe(lst, names):
    return ", ".join(names[a] + (f" {l}" if l else "") for a, l in lst)


def with_level(owner, aid, level):
    """The same owner with one level byte changed; every other byte stays where it is."""
    prefix, fields = decode_dir(owner, top=False)
    assert encode_dir(prefix, fields) == owner, "an owner does not rebuild byte for byte"
    return encode_dir(prefix, [(t, HP.with_level(b, level) if t == aid + 0x32 else b) for t, b in fields])


def plan(rid, body, undo, caps, names):
    """(the record as this script would have it, or None; [(status, line)])."""
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    F = dict(fields)
    name = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    who = f"{rid:4d} {name:<24}"
    auth = AUTHORED.get(rid)
    if auth and auth[0] != name:
        raise SystemExit(f"[ERR] record {rid} is {name!r}, not the type AUTHORED names")
    cur = F.get(G.ALWAYS_TAG)
    held = owner_content(cur)
    grants, _capped = HP.plan_grants(F, caps)
    ladder = HP.always_owner(grants) if grants else None
    kind = ("empty" if not held else
            "authored" if auth and held == auth[1] else
            "ladder" if ladder is not None and held == owner_content(ladder) else
            "other")
    rank = {}                                    # the highest level each ability reaches on the ranks
    for t in HP.RANKS:
        for a, l in owner_content(F.get(t)):
            if l:
                rank[a] = max(rank.get(a, 0), l)
    newF, lines, moved, want = dict(F), [], set(), {}

    if undo:
        if held:
            lines.append(("same", f"{who}  Always set present ({describe(held, names)})"))
        elif auth is not None:
            newF[G.ALWAYS_TAG] = auth[2]
            moved.add(G.ALWAYS_TAG)
            lines.append(("back", f"{who}  Always set back (authored: {describe(auth[1], names)})"))
        elif ladder is not None:
            newF[G.ALWAYS_TAG] = ladder
            moved.add(G.ALWAYS_TAG)
            lines.append(("back", f"{who}  Always set back (ladder: "
                                 f"{describe(owner_content(ladder), names)})"))
    else:
        if kind in ("ladder", "authored"):
            del newF[G.ALWAYS_TAG]
            moved.add(G.ALWAYS_TAG)
            lines.append(("off", f"{who}  Always set off ({kind}: {describe(held, names)})"))
        elif kind == "other":
            lines.append(("kept", f"{who}  Always set edited since 2026-12-15 "
                                 f"({describe(held, names)}), not touched"))
        if kind in ("ladder", "authored"):       # LOWER against the rule, while the sets are there
            alw = dict(held)
            for k in range(3):
                for a, l in owner_content(F.get(G.OWNER_TAGS[k])):
                    if not (l and alw.get(a) and alw[a] > rank.get(a, 0)):
                        continue
                    assert a == MARKS and alw[a] == rank.get(a, 0) + 1, \
                        f"{name} option {k + 1}: {names[a]} {l} against an Always step this script does not know"
                    if l > alw[a]:
                        assert LOWER.get((rid, k + 1)) == l, \
                            f"{name} option {k + 1}: {names[a]} {l} over an Always {alw[a]} is not in LOWER"
                    else:
                        assert (rid, k + 1) not in LOWER, \
                            f"{name} option {k + 1}: {names[a]} {l} grants nothing over its Always set"

    for (r, slot), frm in sorted(LOWER.items()):
        if r != rid:
            continue
        k = slot - 1
        owner = F.get(G.OWNER_TAGS[k])
        got = dict(owner_content(owner)).get(MARKS)
        src, dst = (frm - 1, frm) if undo else (frm, frm - 1)
        if got == dst:
            lines.append(("same", f"{who}  option {slot} {names[MARKS]} {dst} already"))
        elif got != src:
            lines.append(("kept", f"{who}  option {slot} edited since 2026-12-15 "
                                 f"({names[MARKS]} {got}), not touched"))
        else:
            assert dst > rank.get(MARKS, 0) and dst <= caps.get(MARKS, dst), \
                f"{name} option {slot}: {names[MARKS]} {dst} vs gold {rank.get(MARKS, 0)}, cap {caps.get(MARKS)}"
            newF[G.OWNER_TAGS[k]] = with_level(owner, MARKS, dst)
            moved.add(G.OWNER_TAGS[k])
            want[G.OWNER_TAGS[k]] = [(a, dst if a == MARKS else l) for a, l in owner_content(owner)]
            lines.append(("up" if undo else "down", f"{who}  option {slot} {names[MARKS]} {src} -> {dst}"
                         + ("   (undo)" if undo else "")))
    out = [(st, f"[{st:<4}] {ln}") for st, ln in lines]
    if newF == F:
        return None, out
    tags = [t for t, _b in fields if t in newF] + ([G.ALWAYS_TAG] if G.ALWAYS_TAG in newF and
                                                    G.ALWAYS_TAG not in F else [])
    new = encode_dir(prefix, [(t, newF[t]) for t in tags])
    after_F = dict(decode_dir(new, top=True)[1])
    for t in set(F) | set(after_F):              # nothing moved but what this record names, ...
        if t not in moved:
            assert F.get(t) == after_F.get(t), f"record {rid}: tag {t:#x} changed"
    for t in moved:                              # ... and each change reads back as planned
        if t == G.ALWAYS_TAG:
            if undo:
                assert owner_content(after_F[t]) == (auth[1] if auth else owner_content(ladder))
            else:
                assert G.ALWAYS_TAG not in after_F, f"{name}: the Always set is still there"
        else:
            assert owner_content(after_F[t]) == want[t], f"{name}: option does not read back as written"
    return new, out


def run(d, undo, caps, names, quiet=False):
    """({rid: new body}, the new file, [sets off, options lowered])."""
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, seen, sets, opts = list(bodies), {}, set(), 0, 0
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        new, lines = plan(rid, body, undo, caps, names)
        if rid in AUTHORED or any(r == rid for r, _s in LOWER):
            seen.add(rid)
        for st, ln in lines:
            sets += st in ("off", "back")
            opts += st in ("down", "up")
            if not quiet:
                print(ln)
        if new is not None:
            out[k], changed[rid] = new, new
    missing = (set(AUTHORED) | {r for r, _s in LOWER}) - seen
    if missing:
        raise SystemExit(f"[ERR] AUTHORED or LOWER names records that are not in the file: {sorted(missing)}")
    return changed, join(d, base, ent, out), [sets, opts]


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="put the Always sets and the levels back")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    caps, names = ability_names.levels(), ability_names.names()
    d = open(TARGET, "rb").read()
    changed, out, moved = run(d, a.undo, caps, names)
    if not changed:
        print("[i   ] nothing to do -- already in the target state")
        return
    _, ent0, before = split(d)
    _, ent1, after = split(out)
    assert [e[0] for e in ent0] == [e[0] for e in ent1]
    for (rid, *_), b0, b1 in zip(ent0, before, after):
        assert b1 == changed.get(rid, b0), f"record {rid} is not what was planned"
    again, _, _ = run(out, a.undo, caps, names, quiet=True)
    assert not again, "a second pass would change the file again"
    md5_in, md5_out = hashlib.md5(d).hexdigest(), hashlib.md5(out).hexdigest()
    verb = ("put back", "raised") if a.undo else ("off", "lowered")
    print(f"[i   ] {moved[0]} Always sets {verb[0]}, {moved[1]} options {verb[1]}; "
          f"{len(changed)} unit types, file {len(d)} -> {len(out)} B")
    print(f"[i   ] md5 {md5_in} -> {md5_out}")
    if a.undo and AFTER and md5_in == AFTER:
        assert md5_out == BEFORE, "undo does not give back the file as it was"
        print("[i   ] the undo gives back the file as it was, byte for byte")
    if not a.apply:
        print("[i   ] dry run -- re-run with --apply to write")
        return
    if open(TARGET, "rb").read() != d:
        raise SystemExit("[ERR] Unitres.pfs changed since it was read -- nothing written; run again")
    if not os.environ.get("AOW_GAME_DIR"):
        kill_aow()
    with open(TARGET, "wb") as fh:
        fh.write(out)
    if open(TARGET, "rb").read() != out:
        raise SystemExit(f"[ERR] {TARGET} does not read back as written")
    print(f"[i   ] wrote {TARGET}")


if __name__ == "__main__":
    main()
