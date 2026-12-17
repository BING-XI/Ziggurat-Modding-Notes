#!/usr/bin/env python3
r"""
build_dreadaura_holders.py -- the Dread Aura (0xCF) holders.  Data only: Ziggurat/Release/Unitres.pfs.
Holders as proposed to the owner 2026-12-13 (he gave none of his own).

    python build_scripts/build_dreadaura_holders.py              dry run + state
    python build_scripts/build_dreadaura_holders.py --apply
    python build_scripts/build_dreadaura_holders.py --undo [--apply]

    record  unit             owner      change
    151     Shadow           0x19 base  + Dread Aura 0xCF (keeps Cause Fear)
    203     Undead Reaper    0x19 base  + Dread Aura 0xCF
    217     Black Dragon     0x19 base  + Dread Aura 0xCF (keeps Cause Fear)
    173     Minotaur         0x19 base  + Dread Aura 0xCF

Each owner's tag 2 (the set size in bits, u32) grows to 0xD0 and tag 3 (the LSB-first bitset) to
26 bytes; every other owner tag is carried over untouched.  Dread Aura has no data record.
Machinery: build_stonegaze_holders.py's (whole-file writer as build_heroic_spellcasting.py; the
unmodified file must rebuild byte for byte, and only these records may move).

--undo: an owner that is still exactly this script's output gets its original bytes back (embedded
below); one re-saved since (AoWzEd rewrites the file whole) gets the bit cleared in place, which
removes the ability but leaves the size at 0xD0.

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

AURA = 0xCF
TAG_SIZE, TAG_BITS = 2, 3

# rid: (unit name, owner tag, original owner bytes as of 2026-12-13)
HOLDERS = {
    151: ("Shadow", 0x19, bytes.fromhex(
        "0202000304b4000000018d200080004a090c2000000000000000000000000008")),
    203: ("Undead Reaper", 0x19, bytes.fromhex(
        "050200030431147224663079000000030c000088021200193400000000000000000000020000004000000034"
        "00000001200200020a000b0106400001200200020a000b01053400")),
    217: ("Black Dragon", 0x19, bytes.fromhex(
        "0502000304311472246630790000000208240000001880890200010080000000000000020000004000000034"
        "00000001200200020a000b0108400001200200020a000b01023400")),
    173: ("Minotaur", 0x19, bytes.fromhex(
        "020200030473000000110020000000008000000000008004")),
}


def ids_of(owner):
    return set(pfs.abilities_of(pfs.parse_dir(owner, top=False)))


def retag(owner, setid, on=True):
    """The owner with `setid` set (or cleared); the size grown to fit `setid` when setting."""
    pre, fields = decode_dir(owner, top=False)
    if encode_dir(pre, fields) != owner:
        raise SystemExit("[ERR] an owner directory does not rebuild byte for byte")
    F = dict(fields)
    size = struct.unpack("<I", F[TAG_SIZE])[0]
    bits = bytearray(F[TAG_BITS])
    if len(bits) != (size + 7) // 8:
        raise SystemExit(f"[ERR] owner size {size} does not match its {len(bits)}-byte set")
    if on:
        size = max(size, setid + 1)
        bits += bytes((size + 7) // 8 - len(bits))
        bits[setid >> 3] |= 1 << (setid & 7)
    else:
        bits[setid >> 3] &= ~(1 << (setid & 7)) & 0xFF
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
    cur = dict(fields)[tag]
    ours = retag(orig, AURA)
    ids = ids_of(cur)
    want_ids = ids - {AURA} if undo else ids | {AURA}
    state = ("original" if cur == orig else "installed" if cur == ours else
             "installed, re-saved since" if AURA in ids else "original, re-saved since")
    who = f"{rid:4d} {name:<16} owner {tag:#04x}"
    if undo:
        if AURA not in ids:
            return "same", None, f"{who}  {state}"
        new = orig if cur == ours else retag(cur, AURA, on=False)
    else:
        if AURA in ids:
            return "same", None, f"{who}  {state}"
        new = ours if cur == orig else retag(cur, AURA)
    assert ids_of(new) == want_ids, (rid, sorted(ids_of(new)), sorted(want_ids))
    nb = encode_dir(prefix, [(t, new if t == tag else b) for t, b in fields])
    return "ok", nb, f"{who}  {state} -> " + ("original" if undo else "Dread Aura")


def run(d, undo, quiet=False):
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, ok = list(bodies), {}, True
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        if rid not in HOLDERS:
            continue
        status, new, line = plan(rid, body, undo)
        if not quiet:
            print(f"[{status:<6}] {line}")
        ok &= status != "error"
        if new is not None:
            out[k] = new
            changed[rid] = new
    if not quiet and len({e[0] for e in ent} & HOLDERS.keys()) != len(HOLDERS):
        raise SystemExit("[ERR] a holder record is missing")
    return ok, changed, join(d, base, ent, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="remove Dread Aura")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    d = open(TARGET, "rb").read()
    ok, changed, out = run(d, a.undo)
    if not ok:
        raise SystemExit(1)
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
    ok2, again, _ = run(out, a.undo, quiet=True)
    assert ok2 and not again, "a second pass would change the file again"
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
