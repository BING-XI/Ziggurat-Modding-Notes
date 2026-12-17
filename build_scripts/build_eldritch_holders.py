#!/usr/bin/env python3
r"""
build_eldritch_holders.py -- the Eldritch Strike (0x69) holders.  Data only: Ziggurat/Release/Unitres.pfs.
Owner's rulings 2026-11-02: these four on the base set, and the Charlatan's heroic option 3.

    python build_scripts/build_eldritch_holders.py              dry run + state
    python build_scripts/build_eldritch_holders.py --apply
    python build_scripts/build_eldritch_holders.py --undo [--apply]

    record  unit                    owner      change
    44      Frostling Nordic Glow   0x19 base  + Eldritch Strike 0x69
    97      Leprechaun              0x19 base  + Eldritch Strike 0x69
    152     Incarnate               0x19 base  + Eldritch Strike 0x69
    206     Undead Wraith           0x19 base  + Eldritch Strike 0x69
    5       Human Charlatan         0x23 heroic option 3 (the owner's: Swimming, HP +4, MV +4)
                                               + Eldritch Strike 0x69

Each owner's tag 3 (the LSB-first bitset) gains bit 0x69.  The four base sets' tag 2 (the set size
in bits) is already 0x72, past it; the Charlatan's option owner grows from 65 bits to 0x6A, so its
set grows from 9 to 14 bytes.  Every other owner tag (the 0x31 list, the per-ability data records)
is carried over untouched.  Eldritch Strike has no data record.  The option's deltas are separate
tags and stay as they are.  The Valkyrie's option 1 is build_heroic_options.py's (its slots were
empty).

Whole-file writer as build_stonegaze_holders.py (build_heroic_spellcasting.py's split/join): the index
and every record directory are re-derived each run, the unmodified file must rebuild byte for byte,
and only the four records may change.

--undo: an owner that is still exactly this script's output gets its original bytes back (embedded
below); one re-saved since (AoWzEd rewrites the file whole) gets bit 0x69 cleared in place.

Units already on a map keep the abilities they were created with: a Unitres edit reaches new games,
newly built units and units that rank up.
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs                                                              # noqa: E402
from build_heroic_spellcasting import TARGET, decode_dir, encode_dir, split, join  # noqa: E402
from aowepack_patch import kill_aow                                     # noqa: E402

ELDRITCH = 0x69
TAG_SIZE, TAG_BITS, BASE, OPTION3 = 2, 3, 0x19, 0x23

# rid: (unit name, owner tag, original owner bytes as of 2026-11-02)
HOLDERS = {
    44: ("Frostling Nordic Glow", BASE, bytes.fromhex(
        "0502000304311c722c6638b9000000021d280000001200892400000000000000000000000042010000000002"
        "000000400000003400000001200200020a000b0102400001200200020a000b01013400")),
    97: ("Leprechaun", BASE, bytes.fromhex(
        "0602000304311472286e34663e7a0000005d0028402002521049020000000008000000000003000000400000"
        "003c0000003400000001200200020a000b01024000cd020200020a000b000101200200020a000b01023400")),
    152: ("Incarnate", BASE, bytes.fromhex(
        "0502000304311c662c7238ba000000802f3400000252880d0800000004000000000000000002020000000002"
        "000000340000004000000001200200020a000b0103340001200200020a000b01024000")),
    206: ("Undead Wraith", BASE, bytes.fromhex(
        "04020003043116722290000000012d240480000a008d04000000004800008000000000010000004000000001"
        "200200020a000b01014000")),
    5: ("Human Charlatan", OPTION3, bytes.fromhex("020200030441000000040000000000000000")),
}


def ids_of(owner):
    return set(pfs.abilities_of(pfs.parse_dir(owner, top=False)))


def flip(owner, on):
    """The owner with bit 0x69 set (on) or cleared; the size grown to fit when setting."""
    pre, fields = decode_dir(owner, top=False)
    if encode_dir(pre, fields) != owner:
        raise SystemExit("[ERR] an owner directory does not rebuild byte for byte")
    F = dict(fields)
    size = struct.unpack("<I", F[TAG_SIZE])[0]
    bits = bytearray(F[TAG_BITS])
    if len(bits) != (size + 7) // 8:
        raise SystemExit(f"[ERR] owner size {size} does not match its {len(bits)}-byte set")
    if on:
        size = max(size, ELDRITCH + 1)
        bits += bytes((size + 7) // 8 - len(bits))
        bits[ELDRITCH >> 3] |= 1 << (ELDRITCH & 7)
    elif ELDRITCH < size:
        bits[ELDRITCH >> 3] &= ~(1 << (ELDRITCH & 7)) & 0xFF
    new = {TAG_SIZE: struct.pack("<I", size), TAG_BITS: bytes(bits)}
    return encode_dir(pre, [(t, new.get(t, b)) for t, b in fields])


def plan(rid, body, undo):
    name, tag, orig = HOLDERS[rid]
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    got = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    if got != name:
        raise SystemExit(f"[ERR] record {rid} is {got!r}, not {name!r}")
    F = dict(fields)
    cur = F[tag]
    ours = flip(orig, True)
    has = ELDRITCH in ids_of(cur)
    state = ("original" if cur == orig else "installed" if cur == ours else
             "installed, re-saved since" if has else "original, re-saved since")
    who = f"{rid:4d} {name:<24} owner {tag:#04x}"
    if undo:
        if not has:
            return "same", None, f"{who}  {state}"
        new = orig if cur == ours else flip(cur, False)
    else:
        if has:
            return "same", None, f"{who}  {state}"
        new = ours if cur == orig else flip(cur, True)
    assert ids_of(new) == (ids_of(cur) - {ELDRITCH} if undo else ids_of(cur) | {ELDRITCH})
    nb = encode_dir(prefix, [(t, new if t == tag else b) for t, b in fields])
    return "ok", nb, f"{who}  {state} -> " + ("original" if undo else "+ Eldritch Strike")


def run(d, undo, quiet=False):
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed = list(bodies), {}
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        if rid not in HOLDERS:
            continue
        status, new, line = plan(rid, body, undo)
        if not quiet:
            print(f"[{status:<6}] {line}")
        if new is not None:
            out[k] = new
            changed[rid] = new
    if len({e[0] for e in ent} & HOLDERS.keys()) != len(HOLDERS):
        raise SystemExit("[ERR] a holder record is missing")
    return changed, join(d, base, ent, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="remove Eldritch Strike from the five")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    d = open(TARGET, "rb").read()
    changed, out = run(d, a.undo)
    if not changed:
        print("[i     ] nothing to do -- already in the target state")
        return
    _, ent0, before = split(d)
    _, ent1, after = split(out)
    assert [e[0] for e in ent0] == [e[0] for e in ent1]
    for (rid, *_), b0, b1 in zip(ent0, before, after):
        assert b1 == changed.get(rid, b0), f"record {rid} is not what was planned"
        f = pfs.parse_dir(b1, top=True)
        for tag, _l in pfs.UNIT_OWNERS:
            if tag in f:
                pfs.parse_dir(f[tag], top=False)
    again, _ = run(out, a.undo, quiet=True)
    assert not again, "a second pass would change the file again"
    print(f"[i     ] {len(changed)} unit types, file {len(d)} -> {len(out)} B")
    if a.apply:
        kill_aow()
        tmp = TARGET + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(out)
        os.replace(tmp, TARGET)
        print(f"[i     ] wrote {TARGET}")
    else:
        print("[i     ] dry run -- re-run with --apply to write")


if __name__ == "__main__":
    main()
