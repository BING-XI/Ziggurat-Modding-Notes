#!/usr/bin/env python3
r"""
build_gold_medals.py -- gold-medal abilities added per unit type.  Data only:
Ziggurat/Release/Unitres.pfs, the gold owner (tag 0x1F).  Owner's request 2026-12-10 ("filling out
the heroic and gold medal options for units, because a lot of them are still empty or
uninspired"); GOLD below is the design, one row per unit type, applied race by race at his word.

    python build_scripts/build_gold_medals.py                       dry run (every row)
    python build_scripts/build_gold_medals.py --only 54-66          dry run, those record ids only
    python build_scripts/build_gold_medals.py --only 54-66 --capture   print ORIG_GOLD lines to embed
    python build_scripts/build_gold_medals.py --only 54-66 --apply
    python build_scripts/build_gold_medals.py --only 54-66 --undo [--apply]

A medal owner is a delta: the gold owner's set is what a unit gains at gold, on top of base, Copper
(tag 0x20) and Silver (0x1E).  A row only ADDS single-level abilities to that set -- the bit is set
and the size (tag 2) grows to fit, every other tag of the owner kept; an empty owner (`00`) becomes
the bundle the engine writes (build_heroic_options.owner_bytes).  Nothing already there is removed:
the racial gold abilities (Razor Plate, Magic Bolts, the terrain concealments ...) are the owner's
editor work.  No Strike is added beside a strike enhancement: build_deved_medalfilter.py lets a
medal set take one on the strength of a lower set's Strike, and the owner's own sets since then
carry none.  Shield is never added: whether a unit has one follows its concept and graphic, so it
is a baseline ability only (owner, 2026-12-10).

Refused, per row: an ability the type already holds on base or a medal (it would
grant nothing), or one any of its heroic options grants (the option would grant nothing at gold).
(The type's Always set was counted with the medals until the owner ruled it out, 2026-12-15.)

Exactness: ORIG_GOLD embeds each changed record's gold owner as it stood before this script
(--capture prints the lines).  --apply writes only a record whose gold owner is still that
original; --undo restores the original only where the owner is still this script's result; a
record re-saved in the editor since is reported and left alone.

Whole-file rebuild (build_heroic_spellcasting.py's codec): the unmodified file must rebuild byte for
byte first, every record but the changed ones is proved identical, every changed owner re-parses,
and a second pass changes nothing.  Refuses to write while AoWzEd.exe or AoWDevEd.exe runs (a save
from the editor would overwrite the file); it never stops a running program.

Units already on a map keep the abilities they were created with: a Unitres edit reaches new games,
newly built units and units that rank up.
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names
import heroicchoice as G
from build_heroic_spellcasting import TARGET, GAME, decode_dir, encode_dir, split, join
import build_heroic_options as HO

GOLD_TAG = 0x1F

# (record id, name) -> [ability names added at gold]
GOLD = {
    # ---- Lizardmen (applied 2026-12-10 at the owner's word) ------------------------------------
    (54, "Lizardman Archer"): ["Monster Slaying"],       # swamp hunter: +2/+2 at range vs monsters
    (66, "Lizardman Javelineer"): ["Monster Slaying"],   # the same for the race's other missile troop
    (59, "Lurker"): ["First Strike"],                     # strikes first from ambush
    (60, "Giant Slug"): ["Fearless"],
    (62, "Turtle Catapult"): ["Regeneration"],            # a living siege beast heals overnight
    (63, "Turtle Ballista"): ["Regeneration"],
    (64, "Turtle Ram"): ["Regeneration"],                 # a machine type, as the Undead Bone Ram
    (65, "Basilisk"): ["Regeneration"],

    # ---- Undead (applied 2026-12-10 at the owner's word) ---------------------------------------
    # Melee undead already gain Cause Fear at gold (the owner's racial signature); the types whose
    # attack it cannot ride gain Mental Discipline (no Turn Undead, Possess or command) instead.
    (198, "Undead Archer"): ["Mental Discipline"],
    (199, "Undead Doom Priest"): ["Mental Discipline"],
    (203, "Undead Reaper"): ["Mental Discipline"],
    (248, "Undead Skull Thrower"): ["Mental Discipline"],
    (249, "Undead Bone Ram"): ["Mental Discipline"],
    (204, "Undead Bone Horror"): ["Extra Strike"],
    (206, "Undead Wraith"): ["Cold Strike"],              # its touch chills (it is Cold Immune)
    (220, "Undead Mummy"): ["Cause Fear"],
}

# rid -> the gold owner (hex) as it stood before this script; --capture prints these lines
ORIG_GOLD = {
    # Lizardmen, captured 2026-12-10
    54: "040200030431175223910000000000000001000000000000000000000000000100000000010000002000000001200200020a000b01032000",
    59: "00",
    60: "04020003043109521521000000000000000100000000010000002000000001200200020a000b01032000",
    62: "040200030431175223910000000000000001000000000000000000000000000100000000010000002000000001200200020a000b01032000",
    63: "040200030431175223910000000000000001000000000000000000000000000100000000010000002000000001200200020a000b01052000",
    64: "02020003049100000000000000000000000000000000000000000001",
    65: "04020003043109521521000000000000000100000000010000002000000001200200020a000b01042000",
    66: "040200030431175223910000000000000001000000000000000000000000000100000000010000002000000001200200020a000b01032000",
    # Undead, captured 2026-12-10
    198: "04020003043109521521000000000000000100000000010000002000000001200200020a000b01032000",
    199: "0502000304310c521c6e283d00000000000000010000100000000002000000200000003c00000001200200020a000b01042000cd020200020a000b0003",
    203: "0202000304210000000000000000",
    204: "04020003043109521521000000000000000100000000010000002000000001200200020a000b01032000",
    206: "0402000304310d72194100000000000000000000000100000000010000004000000001200200020a000b01044000",
    220: "00",
    248: "04020003043109521521000000000000000100000000010000002000000001200200020a000b01032000",
    249: "02020003044e00000000000000000000000000",
}


def running_editor():
    """Names of AoW editors running under Wine (their save rewrites Unitres.pfs whole)."""
    hits = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode("latin-1")
        except OSError:
            continue
        for exe in ("AoWzEd.exe", "AoWDevEd.exe"):
            if exe.lower() in cmd.lower():
                hits.append(f"{exe} (pid {pid})")
    return hits


def add_bits(owner, ids):
    """`owner` with every id in `ids` set; the size grows to fit; other tags kept in place."""
    if owner in (None, b"\0"):
        return HO.owner_bytes([(a, None) for a in sorted(ids)])
    prefix, fields = decode_dir(owner, top=False)
    assert encode_dir(prefix, fields) == owner, "a gold owner does not rebuild byte for byte"
    F = dict(fields)
    size = struct.unpack("<I", F[2])[0]
    bits = bytearray(F[3])
    if len(bits) != (size + 7) // 8:
        raise SystemExit(f"[ERR] owner size {size} does not match its {len(bits)}-byte set")
    size = max([size] + [a + 1 for a in ids])
    bits += b"\0" * ((size + 7) // 8 - len(bits))
    for a in ids:
        bits[a >> 3] |= 1 << (a & 7)
    F[2], F[3] = struct.pack("<I", size), bytes(bits)
    return encode_dir(prefix, [(t, F[t]) for t, _b in fields])


def option_ids(F):
    out = set()
    for t in G.OWNER_TAGS:
        if F.get(t) not in (None, b"\0"):
            out |= set(pfs.abilities_of(pfs.parse_dir(F[t], top=False)))
    return out


ONLY = None


def plan(rid, body, mode, names):
    """-> (new body or None, [(status, line)])."""
    if ONLY is not None and rid not in ONLY:
        return None, []
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    F = dict(fields)
    name = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    row = GOLD.get((rid, name))
    if row is None:
        if any(r == rid for r, _ in GOLD):
            raise SystemExit(f"[ERR] record {rid} is {name!r}, not the type GOLD names")
        return None, []
    if GOLD_TAG not in F:
        raise SystemExit(f"[ERR] record {rid} {name} has no gold owner tag")
    ids = sorted(HO.ability_id(a) for a in row)
    text = ", ".join(names[a] for a in ids)
    tag = f"{rid:4d} {name:<22}"
    cur = F[GOLD_TAG]
    orig = bytes.fromhex(ORIG_GOLD[rid]) if rid in ORIG_GOLD else None
    base_owner = orig if orig is not None else cur
    target = add_bits(base_owner, ids)

    if mode == "undo":
        if orig is None:
            return None, [("same", f"{tag} no ORIG_GOLD line -- nothing of this script's to undo")]
        if cur == orig:
            return None, [("same", f"{tag} gold already as before this script")]
        if cur != target:
            return None, [("kept", f"{tag} gold edited since -- not touched")]
        F[GOLD_TAG] = orig
        return encode_dir(prefix, [(t, F[t]) for t, _b in fields]), [("ok", f"{tag} gold: removed {text}")]

    if cur == target:
        return None, [("same", f"{tag} gold already has {text}")]
    if orig is not None and cur != orig:
        return None, [("kept", f"{tag} gold edited since ORIG_GOLD was captured -- not touched")]
    have = HO.held(F)
    for a in ids:
        assert a not in have, f"{name}: already holds {names[a]} on its ranks"
        assert a not in option_ids(F), f"{name}: a heroic option already grants {names[a]}"
        assert a not in ability_names.levels(), f"{name}: {names[a]} is levelled; this writer adds flat bits"
    F[GOLD_TAG] = target
    new = encode_dir(prefix, [(t, F[t]) for t, _b in fields])
    return new, [("ok", f"{tag} gold + {text}")]


def run(d, mode, names, quiet=False):
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, seen = list(bodies), {}, set()
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        new, lines = plan(rid, body, mode, names)
        if lines:
            seen.add(rid)
        for st, ln in lines:
            if not quiet:
                print(f"[{st:<4}] {ln}")
        if new is not None:
            out[k] = new
            changed[rid] = new
    missing = {r for r, _ in GOLD if ONLY is None or r in ONLY} - seen
    if missing:
        raise SystemExit(f"[ERR] GOLD names records that are not in the file: {sorted(missing)}")
    return changed, join(d, base, ent, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="restore the gold owners this script changed")
    ap.add_argument("--capture", action="store_true", help="print ORIG_GOLD lines for the rows")
    ap.add_argument("--only", help="record ids to touch, e.g. 54-66 (default: all rows)")
    a = ap.parse_args()
    global ONLY
    ONLY = HO.parse_ids(a.only) if a.only else None
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    names = ability_names.names()
    d = open(TARGET, "rb").read()

    if a.capture:
        base, ent, bodies = split(d)
        for (rid, *_), body in zip(ent, bodies):
            if (ONLY is None or rid in ONLY) and any(r == rid for r, _ in GOLD):
                F = dict(decode_dir(body, top=True)[1])
                print(f'    {rid}: "{F[GOLD_TAG].hex()}",')
        return

    mode = "undo" if a.undo else "apply"
    changed, out = run(d, mode, names)
    if not changed:
        print("[i   ] nothing to do -- already in the target state")
        return
    if mode == "apply":
        lack = sorted(r for r in changed if r not in ORIG_GOLD)
        if lack and a.apply:
            raise SystemExit(f"[ERR] no ORIG_GOLD line for {lack}: run --capture and embed them first")
    _, ent0, before = split(d)
    _, ent1, after = split(out)
    assert [e[0] for e in ent0] == [e[0] for e in ent1]
    for (rid, *_), b0, b1 in zip(ent0, before, after):
        assert b1 == changed.get(rid, b0), f"record {rid} is not what was planned"
        if rid in changed:
            f = pfs.parse_dir(b1, top=True)
            if f[GOLD_TAG] != b"\0":
                pfs.abilities_of(pfs.parse_dir(f[GOLD_TAG], top=False))
    again, _ = run(out, mode, names, quiet=True)
    assert not again, "a second pass would change the file again"
    print(f"[i   ] {len(changed)} unit types, file {len(d)} -> {len(out)} B")
    if a.apply:
        busy = running_editor()
        if busy:
            raise SystemExit(f"[ERR] not written: {', '.join(busy)} is running, and its save would "
                             "overwrite Unitres.pfs.  Close it (or ask the owner to) and re-run.")
        with open(TARGET, "wb") as fh:
            fh.write(out)
        print(f"[i   ] wrote {TARGET}")
    else:
        print("[i   ] dry run -- re-run with --apply to write")


if __name__ == "__main__":
    main()
