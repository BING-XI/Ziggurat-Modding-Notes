#!/usr/bin/env python3
r"""
build_holy_man_costs.py -- dearer holy men.  Data only: Ziggurat/Release/Unitres.pfs, the gold cost
(tag 0x1B, u32, TUnitResource +0x4C).  Owner's request 2026-12-10: "Please increase Chanter cost by 5,
and cost of all the tier 2 holymen (1 per race) by 10."  Numbers as given, in the live scale.

    rid  unit                     level  gold
    127  Highman Chanter            1    25 -> 30   (+5)
      1  Human Priest               2    28 -> 38   (+10)
     19  Azrac Yakamajal            2    30 -> 40
     37  Frostling Shaman           2    28 -> 38
     55  Lizardman Shaman           2    30 -> 40
     73  Elf Cleric                 2    28 -> 38
     91  Halfling Cleric            2    24 -> 34
    109  Dwarf Cleric               2    28 -> 38
    145  Dark Elf Storm Priest      2    28 -> 38
    163  Orc Shaman                 2    28 -> 38
    181  Goblin Shaman              2    20 -> 30
    199  Undead Doom Priest         2    32 -> 42

Which units: a race's holy man is its priest, cleric or shaman (02-abilities-modded.md, vision
ladders) -- the racial unit with Spell Casting and True Seeing at level 2.  Eleven races have one at
level 2.  The Highmen's holy man is the Chanter: record 127 was vanilla's level-2 Highman Saint, and
Ziggurat made it the level-1 Chanter, so it takes the Chanter's +5 only and the Highmen have no
tier-2 holy man.  The Highman Paladin (128, level 2) is a knight -- Charge, Healing and Turn Undead,
no Spell Casting -- and is not changed.  The Necromancer (239, level 2, Spell Casting) is raceless.

Upkeep does not follow: TAbstractUnit.GetUpkeep @0x5577FC64 = 2 x GetUnitLevel (TUnit: resource
+0x2F, the level byte), 0 for a Summoned unit.  The gold field is also TUnit.GetObtainValue
(TUnitResource.GetObtainValue @0x55784D58), the value the AI and the random army fills (arena
budgets) count a unit at, so the AI values these units 5 / 10 higher too.

Exactness: each row carries the gold it had before this script.  --apply writes a record only where
the gold is still that original; --undo restores it only where the gold is still this script's
result; a record whose gold differs from both is reported and left alone.  Only the 4 bytes of tag
0x1B change, so no record changes length.

Whole-file rebuild (build_heroic_spellcasting.py's codec): the unmodified file must rebuild byte for
byte (CRC residue included), every record but the changed ones is proved identical, the name and
level of every row are checked, and a second pass changes nothing.  Refuses to write while AoWz.exe,
AoWzEd.exe or any other AoW binary runs from the live folder (the editor's save rewrites the whole
file); it never stops a running program.  A copy running under /tmp is another session's launch
test and does not block.

Coupling: build_thunderstrike_units.py embeds the whole original record 145 (Dark Elf Storm Priest),
gold field included, and compares the live record to it.  With this script applied it reports 145
"RE-SAVED SINCE" and its --undo leaves 145 alone.  Undo this script first, then that one.

Units already on a map keep the cost they were bought for; a Unitres edit reaches new production.

    python build_scripts/build_holy_man_costs.py            dry run + state
    python build_scripts/build_holy_man_costs.py --apply
    python build_scripts/build_holy_man_costs.py --undo     dry run of the undo
    python build_scripts/build_holy_man_costs.py --undo --apply
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs
from build_heroic_spellcasting import TARGET, GAME, decode_dir, encode_dir, split, join
from aowepack_patch import AOW_PROCS, _linux_aow_pids

GOLD_TAG, LEVEL_TAG = 0x1B, 0x14

# rid: (name, level, gold before this script, gold after)
ROWS = {
    127: ("Highman Chanter",       1, 25, 30),
    1:   ("Human Priest",          2, 28, 38),
    19:  ("Azrac Yakamajal",       2, 30, 40),
    37:  ("Frostling Shaman",      2, 28, 38),
    55:  ("Lizardman Shaman",      2, 30, 40),
    73:  ("Elf Cleric",            2, 28, 38),
    91:  ("Halfling Cleric",       2, 24, 34),
    109: ("Dwarf Cleric",          2, 28, 38),
    145: ("Dark Elf Storm Priest", 2, 28, 38),
    163: ("Orc Shaman",            2, 28, 38),
    181: ("Goblin Shaman",         2, 20, 30),
    199: ("Undead Doom Priest",    2, 32, 42),
}
assert all(new - old == (5 if rid == 127 else 10) for rid, (_n, _l, old, new) in ROWS.items())


def running_live():
    """AoW binaries running from the live install (a copy under /tmp does not count)."""
    hits = []
    for n in AOW_PROCS:
        for pid, scratch in _linux_aow_pids(n + ".exe"):
            if not scratch:
                hits.append(f"{n}.exe (pid {pid})")
    return hits


def plan(rid, body, undo):
    """-> (new body or None, status, line)."""
    name, level, old, new = ROWS[rid]
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    F = dict(fields)
    got = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    if got != name:
        raise SystemExit(f"[ERR] record {rid} is {got!r}, not {name!r}")
    if F.get(LEVEL_TAG, b"")[:1] != bytes([level]):
        raise SystemExit(f"[ERR] {name} is level {F.get(LEVEL_TAG, b'?')[:1].hex()}, not {level}")
    if len(F.get(GOLD_TAG, b"")) != 4:
        raise SystemExit(f"[ERR] {name}: gold tag 0x1B is not a u32")
    gold = struct.unpack("<I", F[GOLD_TAG])[0]
    tag = f"{rid:4d} {name:<22}"
    src, dst = (new, old) if undo else (old, new)
    if gold == dst:
        return None, "same", f"{tag} gold {gold} ({'original' if undo else 'installed'})"
    if gold != src:
        return None, "kept", f"{tag} gold {gold}, neither {old} nor {new} -- edited since, not touched"
    F[GOLD_TAG] = struct.pack("<I", dst)
    return encode_dir(prefix, [(t, F[t]) for t, _b in fields]), "ok", f"{tag} gold {src} -> {dst}"


def run(d, undo, quiet=False):
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, kept = list(bodies), {}, []
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        if rid not in ROWS:
            continue
        new, st, line = plan(rid, body, undo)
        if not quiet:
            print(f"[{st:<4}] {line}")
        if st == "kept":
            kept.append(rid)
        if new is not None:
            if len(new) != len(body):
                raise SystemExit(f"[ERR] record {rid} would change length")
            out[k] = new
            changed[rid] = new
    missing = set(ROWS) - {e[0] for e in ent}
    if missing:
        raise SystemExit(f"[ERR] records not in the file: {sorted(missing)}")
    return changed, kept, join(d, base, ent, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="restore the costs this script changed")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")) or not os.path.isdir(os.path.join(GAME, "Release")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    print(f"build_holy_man_costs -- {TARGET}")
    d = open(TARGET, "rb").read()
    changed, kept, out = run(d, a.undo)
    if not changed:
        state = "partly edited since" if kept else ("original" if a.undo else "installed")
        print(f"[i   ] nothing to do -- {state}")
        return
    _, ent0, before = split(d)
    _, ent1, after = split(out)
    assert [e[0] for e in ent0] == [e[0] for e in ent1]
    for (rid, *_), b0, b1 in zip(ent0, before, after):
        assert b1 == changed.get(rid, b0), f"record {rid} is not what was planned"
    again, _, _ = run(out, a.undo, quiet=True)
    assert not again, "a second pass would change the file again"
    assert len(out) == len(d)
    print(f"[i   ] {len(changed)} unit types, file {len(d)} B, CRC OK")
    if not a.apply:
        print("[i   ] dry run -- re-run with --apply to write")
        return
    busy = running_live()
    if busy:
        raise SystemExit(f"[ERR] not written: {', '.join(busy)} is running.  Close it and re-run "
                         "(the editor's save would overwrite Unitres.pfs, and this script never "
                         "stops a running program).")
    if open(TARGET, "rb").read() != d:
        raise SystemExit("[ERR] not written: Unitres.pfs changed while this ran -- re-run")
    tmp = TARGET + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(out)
    os.replace(tmp, TARGET)
    print(f"[i   ] {'UNDONE' if a.undo else 'APPLIED'} -- wrote {TARGET}")


if __name__ == "__main__":
    main()
