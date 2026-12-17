#!/usr/bin/env python3
r"""
build_base_abilities.py -- base-set abilities added per unit type.  Data only:
Ziggurat/Release/Unitres.pfs, the base owner (tag 0x19).  The sibling of build_gold_medals.py,
which adds to the gold owner: a row ADDS single-level abilities to what a unit has from the start,
the same way (build_gold_medals.add_bits -- the bit is set and the size, tag 2, grows to fit; every
other tag of the owner is kept).

    python build_scripts/build_base_abilities.py                  dry run (every row)
    python build_scripts/build_base_abilities.py --only 271       dry run, those record ids only
    python build_scripts/build_base_abilities.py --capture        print ORIG_BASE lines to embed
    python build_scripts/build_base_abilities.py --apply [--only ...]
    python build_scripts/build_base_abilities.py --undo [--apply]

Refused, per row: a levelled ability (this writer adds flat bits); one the type already holds on
base; one it gains on a medal (the medal would then grant nothing; its Always set was counted here
until the owner ruled it out, 2026-12-15); and one
any of its heroic options grants (every unit has its base set, so the option would grant nothing).

THE GUARD  is by content, as build_heroic_rebalance.py's, never by bytes: --apply writes a record
only while its base owner still holds the abilities and levels it held when the owner gave his word
(ORIG_BASE), and --undo restores those bytes only in a record whose base owner holds exactly that
and this script's additions.  One edited in the editor since is reported and left alone, so an edit
survives an undo.

Whole-file rebuild (build_heroic_spellcasting.py's codec): the index and every directory are
re-derived each run, the unmodified file must rebuild byte for byte before anything is written,
every record but the changed ones is proved identical, a changed record keeps every tag but the
base owner byte for byte, a second pass must find nothing to do, and the file on disk must still be
the bytes that were read when it is written (then read back once more).  On --apply a running game
or editor is closed first (aowepack_patch.kill_aow: they lock the file).

A unit already on a map keeps the abilities it was created with: a Unitres edit reaches new games,
newly built units and units that rank up.

Fairy Dragon (271), applied 2026-12-13 at the owner's word ("Fairy Dragon should get Lucky at
base"): Lucky, from the start.  Unitres.pfs went from 192542 B (md5 cd00f1e3ab85c8fe928aa1fdfccefa48)
to 192549 B (5c09f2ba4c69034afd0d62029b1d4efc); only its base owner changed, 56 -> 63 B, and a dry
run of --undo on the written file takes it back byte for byte.  Not tested in game.
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names
import heroicchoice as G
from aowepack_patch import kill_aow
from build_heroic_spellcasting import TARGET, GAME, decode_dir, encode_dir, split, join
import build_heroic_options as HO
from build_gold_medals import add_bits

BASE_TAG = 0x19

# (record id, name) -> [ability names added to the base set]
BASE = {
    # ---- applied 2026-12-13 at the owner's word -----------------------------------------------
    # "Fairy Dragon should get Lucky at base", said on a heroic option of its that had been proposed
    # with Lucky in: luck is the Fairy Dragon's from the start, not an option's.
    (271, "Fairy Dragon"): ["Lucky"],
}

# rid -> the base owner (hex) as it stood before this script; --capture prints these lines
ORIG_BASE = {
    271: "040200030431177223950000004200220880024280012000000000000000000000000000010000004000000001200200020a000b01034000",
}

ONLY = None                                       # --only: the record ids to touch (None = all)


def owner_content(owner):
    """([(id, level or None)] ascending) of an ability owner.  A level is read from its
    TMultiLevelAbilityData record inside the owner, as build_heroic_options.held does."""
    if owner in (None, b"\0"):
        return []
    f = pfs.parse_dir(owner, top=False)
    out = []
    for a in pfs.abilities_of(f):
        lv = None
        if a + 0x32 in f:
            rec = pfs.parse_dir(f[a + 0x32], top=True)
            if struct.unpack_from("<I", f[a + 0x32])[0] == HO.MULTILEVEL_DATA and 0x0A in rec:
                lv = rec[0x0A][0]
        out.append((a, lv))
    return sorted(out)


def option_ids(F):
    """Ability ids the type's heroic options grant."""
    out = set()
    for t in G.OWNER_TAGS:
        if F.get(t) not in (None, b"\0"):
            out |= set(pfs.abilities_of(pfs.parse_dir(F[t], top=False)))
    return out


def plan(rid, body, mode, names, caps):
    """(the record with this script's change, or None; [(status, line)])."""
    if ONLY is not None and rid not in ONLY:
        return None, []
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    F = dict(fields)
    name = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    row = BASE.get((rid, name))
    if row is None:
        if any(r == rid for r, _ in BASE):
            raise SystemExit(f"[ERR] record {rid} is {name!r}, not the type BASE names")
        return None, []
    if BASE_TAG not in F:
        raise SystemExit(f"[ERR] record {rid} {name} has no base owner tag")
    ids = sorted(HO.ability_id(a) for a in row)
    text = ", ".join(names[a] for a in ids)
    tag = f"{rid:4d} {name:<22}"
    cur = F[BASE_TAG]
    orig = bytes.fromhex(ORIG_BASE[rid]) if rid in ORIG_BASE else None
    target = add_bits(orig if orig is not None else cur, ids)

    if mode == "undo":
        if orig is None:
            return None, [("same", f"{tag} no ORIG_BASE line -- nothing of this script's to undo")]
        if owner_content(cur) == owner_content(orig):
            return None, [("same", f"{tag} base already as before this script")]
        if owner_content(cur) != owner_content(target):
            return None, [("kept", f"{tag} base edited since -- not touched")]
        F[BASE_TAG] = orig
        return encode_dir(prefix, [(t, F[t]) for t, _b in fields]), [("ok", f"{tag} base: removed {text}")]

    if owner_content(cur) == owner_content(target):
        return None, [("same", f"{tag} base already has {text}")]
    if orig is not None and owner_content(cur) != owner_content(orig):
        return None, [("kept", f"{tag} base edited since ORIG_BASE was captured -- not touched")]
    have = {a for a, _ in owner_content(cur)}
    medals = {a for t in HO.RANKS[1:] if F.get(t) not in (None, b"\0")
              for a, _ in owner_content(F[t])}
    opts = option_ids(F)
    for a in ids:
        assert a not in caps, f"{name}: {names[a]} is levelled; this writer adds flat bits"
        assert a not in have, f"{name}: already holds {names[a]} on base"
        assert a not in medals, f"{name}: gains {names[a]} on a medal"
        assert a not in opts, f"{name}: a heroic option already grants {names[a]}"
    F[BASE_TAG] = target
    new = encode_dir(prefix, [(t, F[t]) for t, _b in fields])
    after = dict(decode_dir(new, top=True)[1])
    assert owner_content(after[BASE_TAG]) == owner_content(target), f"{name}: does not read back as written"
    for t in set(F) | set(after):                # nor anything but the base owner
        if t != BASE_TAG:
            assert F.get(t) == after.get(t), f"record {rid}: tag {t:#x} changed"
    return new, [("ok", f"{tag} base + {text}")]


def run(d, mode, names, caps, quiet=False):
    """({rid: new body}, the new file)."""
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, seen = list(bodies), {}, set()
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        new, lines = plan(rid, body, mode, names, caps)
        if lines:
            seen.add(rid)
        for st, ln in lines:
            if not quiet:
                print(f"[{st:<4}] {ln}")
        if new is not None:
            out[k], changed[rid] = new, new
    missing = {r for r, _ in BASE if ONLY is None or r in ONLY} - seen
    if missing:
        raise SystemExit(f"[ERR] BASE names records that are not in the file: {sorted(missing)}")
    return changed, join(d, base, ent, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="restore the base owners this script changed")
    ap.add_argument("--capture", action="store_true", help="print ORIG_BASE lines for the rows and stop")
    ap.add_argument("--only", help="record ids to touch, e.g. 271 or 271-274 (default: all)")
    a = ap.parse_args()
    global ONLY
    ONLY = HO.parse_ids(a.only) if a.only else None
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    caps, names = ability_names.levels(), ability_names.names()
    d = open(TARGET, "rb").read()

    if a.capture:
        for (rid, *_), body in zip(split(d)[1], split(d)[2]):
            if (ONLY is None or rid in ONLY) and any(r == rid for r, _ in BASE):
                print(f'    {rid}: "{dict(decode_dir(body, top=True)[1])[BASE_TAG].hex()}",')
        return

    mode = "undo" if a.undo else "apply"
    changed, out = run(d, mode, names, caps)
    if not changed:
        print("[i   ] nothing to do -- already in the target state")
        return
    if mode == "apply" and a.apply:
        lack = sorted(r for r in changed if r not in ORIG_BASE)
        if lack:
            raise SystemExit(f"[ERR] no ORIG_BASE line for {lack}: run --capture and embed them first")
    _, ent0, before = split(d)
    _, ent1, after = split(out)
    assert [e[0] for e in ent0] == [e[0] for e in ent1]
    for (rid, *_), b0, b1 in zip(ent0, before, after):
        assert b1 == changed.get(rid, b0), f"record {rid} is not what was planned"
    again, _ = run(out, mode, names, caps, quiet=True)
    assert not again, "a second pass would change the file again"
    print(f"[i   ] {len(changed)} unit type{'s' if len(changed) != 1 else ''}, "
          f"file {len(d)} -> {len(out)} B")
    if not a.apply:
        print("[i   ] dry run -- re-run with --apply to write")
        return
    if open(TARGET, "rb").read() != d:
        raise SystemExit("[ERR] Unitres.pfs changed since it was read -- nothing written; run again")
    kill_aow()
    with open(TARGET, "wb") as fh:
        fh.write(out)
    if open(TARGET, "rb").read() != out:
        raise SystemExit(f"[ERR] {TARGET} does not read back as written")
    print(f"[i   ] wrote {TARGET}")


if __name__ == "__main__":
    main()
