#!/usr/bin/env python3
r"""
build_thaumaturgy_holders.py -- the Thaumaturgy (0xCD) holders.  Data only: Ziggurat/Release/Unitres.pfs.
Owner's ruling 2026-11-02.

    python build_scripts/build_thaumaturgy_holders.py              dry run + state
    python build_scripts/build_thaumaturgy_holders.py --apply
    python build_scripts/build_thaumaturgy_holders.py --undo [--apply]

    record  unit               Thaumaturgy
    24      Beholder           II on the base
    150     Spider Queen       II on the base
    37      Frostling Shaman   II on the base
    55      Lizardman Shaman   II on the base
    163     Orc Shaman         II on the base
    181     Goblin Shaman      II on the base
    82      Elf Druidess       II on the base
    42      Frost Queen        II on the base
    101     Leshy              II on the base
    5       Human Charlatan    none on the base; I at Copper, II at Silver, III at Gold, IV heroic

Each owner gets the bit (tag 2, the set size in bits, grows to 0xCE; tag 3 to 26 bytes), 0xCD
appended to its tag 0x31 id list, and the level record under tag 0xFF (0x32 + id): a
TMultiLevelAbilityData (ClassID 0x00022001, tag 0x0A the level, tag 0x0B the id as a word), the
shape every multi-level record in the file has.  The 0xFF entry is a small directory entry, as the
shared encoder writes it; the engine would write it wide (TPropertyTable.SaveToStream 0x5550FD32:
tag > 0x7F), but LoadFromStream reads a small tag with movzx (0x5550FCA9), so both load the same.
The Azrac Bowman and Rider heroic options already carry Mirror Image (tag 0xF8) the same way.

A medal set is a delta whose level is the running maximum (build_heroic_progressions.py), so the
Charlatan's medals hold levels 1, 2, 3.  Its heroic IV was the Always set (tag 0x36) from
2026-11 to 2026-12-15, when the owner ruled that set out: build_heroic_always_off.py took it off
the data and this script no longer derives or touches one.

Whole-file writer as build_stonegaze_holders.py: the index and every record directory are
re-derived each run, the unmodified file must rebuild byte for byte, and only the ten records move.
--undo: an owner that is still exactly this script's output gets its original bytes back (embedded
below); one re-saved since (AoWzEd rewrites the file whole) has the bit, the list entry and the
record removed in place, which leaves the set size at 0xCE.

Units already on a map keep the abilities they were created with: a Unitres edit reaches new games,
newly built units and units that rank up.
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names                                               # noqa: E402
from build_heroic_spellcasting import TARGET, decode_dir, encode_dir, split, join  # noqa: E402
from aowepack_patch import kill_aow                                     # noqa: E402

THAUM = 0xCD
REC_TAG = THAUM + 0x32
MULTI = 0x00022001
TAG_SIZE, TAG_BITS, TAG_LIST = 2, 3, 0x31
BASE, COPPER, SILVER, GOLD = 0x19, 0x20, 0x1E, 0x1F
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV"}

# rid: (unit name, {owner tag: level})
PLAN = {
    24: ("Beholder", {BASE: 2}),
    150: ("Spider Queen", {BASE: 2}),
    37: ("Frostling Shaman", {BASE: 2}),
    55: ("Lizardman Shaman", {BASE: 2}),
    163: ("Orc Shaman", {BASE: 2}),
    181: ("Goblin Shaman", {BASE: 2}),
    82: ("Elf Druidess", {BASE: 2}),
    42: ("Frost Queen", {BASE: 2}),
    101: ("Leshy", {BASE: 2}),
    5: ("Human Charlatan", {COPPER: 1, SILVER: 2, GOLD: 3}),
}

# (rid, owner tag): the owner's bytes as of 2026-11-02, before this script
ORIG = {k: bytes.fromhex(v) for k, v in {
    (24, 0x19): "0602000304311e5232723e664acc0000004008200401029888010000000000000000000000000000020008"
                "000000000300000020000000400000003400000001200200020a000b0101200001200200020a000b010640"
                "0001200200020a000b01033400",
    (150, 0x19): "040200030431176623920000001904226890001080000000000000000000080200000000010000003400"
                 "000001200200020a000b01023400",
    (37, 0x19): "0402000304311466207b0000000101300000821800000000000000400400000000010000003400000001"
                "200200020a000b01013400",
    (55, 0x19): "0402000304311b6627b50000000500300000821a000002000000004002000000000000100000000001000000"
                "3400000001200200020a000b01013400",
    (163, 0x19): "0402000304311466207a0000000100300080821800000000000000400200000000010000003400000001"
                 "200200020a000b01013400",
    (181, 0x19): "0402000304311466207a0000001104320080821800000000000000400200000000010000003400000001"
                 "200200020a000b01013400",
    (82, 0x19): "060200030431176e2b72356641920000000904201020021210a11c000000008010001002000000000300"
                "00003c0000004000000034000000cd020200020a000b000101200200020a000b0102400001200200020a00"
                "0b01023400",
    (42, 0x19): "0802000304311b66377243524f6e5b5865b400000005812000610210100120000000200004002000000000080"
                "0000000050000003400000040000000200000003c0000002600000001200200020a000b010434000120020002"
                "0a000b0103400001200200020a000b01022000cd020200020a000b000101200200020a000b01012600",
    (101, 0x19): "0602000304311b662f723b5247b50000001904341481025a800d280004000000000000000000001a0000"
                 "00000300000034000000400000002000000001200200020a000b0104340001200200020a000b01034000"
                 "01200200020a000b01012000",
    (5, 0x20): "0502000304310d521d7229410000000000000001000000010000000002000000200000004000000001200200"
               "020a000b0102200001200200020a000b01034000",
    (5, 0x1E): "0702000304310d52256e31603b724741000000000000000140001001000000000400000020000000"
               "3c0000002e0000004000000001200200020a000b01032000cd020200020a000b0002ce020200020a000b"
               "01022e0001200200020a000b01044000",
    (5, 0x1F): "0702000304310d52256e31603b724741000000000000000140401001000000000400000020000000"
               "3c0000002e0000004000000001200200020a000b01042000cd020200020a000b0003ce020200020a000b"
               "01042e0001200200020a000b01054000",
}.items()}


def level_record(level):
    return encode_dir(struct.pack("<I", MULTI), [(0x0A, bytes([level])), (0x0B, struct.pack("<H", THAUM))])


def _fields(owner):
    pre, fields = decode_dir(owner, top=False)
    if encode_dir(pre, fields) != owner:
        raise SystemExit("[ERR] an owner directory does not rebuild byte for byte")
    F = dict(fields)
    size = struct.unpack("<I", F[TAG_SIZE])[0]
    if len(F[TAG_BITS]) != (size + 7) // 8:
        raise SystemExit(f"[ERR] owner size {size} does not match its {len(F[TAG_BITS])}-byte set")
    return pre, fields, F, size


def _ids(lst):
    zero, n = struct.unpack_from("<II", lst)
    assert zero == 0 and len(lst) == 8 + 4 * n, "tag 0x31 is not (0, count, ids)"
    return list(struct.unpack_from("<%dI" % n, lst, 8))


def _list(ids):
    return struct.pack("<II", 0, len(ids)) + b"".join(struct.pack("<I", i) for i in ids)


def has(owner):
    """-> the owner's Thaumaturgy level (0 = none), or None if its bit and record disagree."""
    _p, _f, F, size = _fields(owner)
    bit = size > THAUM and F[TAG_BITS][THAUM >> 3] >> (THAUM & 7) & 1
    rec = F.get(REC_TAG)
    if not bit and rec is None:
        return 0
    if not bit or rec is None or rec[:4] != struct.pack("<I", MULTI):
        return None
    return pfs.parse_dir(rec, top=True).get(0x0A, b"\0")[0]


def with_thaum(owner, level):
    pre, fields, F, size = _fields(owner)
    assert REC_TAG not in F and THAUM not in _ids(F.get(TAG_LIST, _list([]))), "Thaumaturgy already there"
    size = max(size, THAUM + 1)
    bits = bytearray(F[TAG_BITS]) + bytes((size + 7) // 8 - len(F[TAG_BITS]))
    bits[THAUM >> 3] |= 1 << (THAUM & 7)
    lst = _list(_ids(F[TAG_LIST]) + [THAUM]) if TAG_LIST in F else _list([THAUM])
    new = {TAG_SIZE: struct.pack("<I", size), TAG_BITS: bytes(bits), TAG_LIST: lst}
    out = [(t, new.get(t, b)) for t, b in fields]
    if TAG_LIST not in F:
        k = [t for t, _b in out].index(TAG_BITS) + 1
        out.insert(k, (TAG_LIST, lst))
    return encode_dir(pre, out + [(REC_TAG, level_record(level))])


def without_thaum(owner):
    pre, fields, F, size = _fields(owner)
    bits = bytearray(F[TAG_BITS])
    if size > THAUM:
        bits[THAUM >> 3] &= ~(1 << (THAUM & 7)) & 0xFF
    out = []
    for t, b in fields:
        if t == REC_TAG:
            continue
        if t == TAG_BITS:
            b = bytes(bits)
        if t == TAG_LIST:
            ids = [i for i in _ids(b) if i != THAUM]
            if not ids:
                continue
            b = _list(ids)
        out.append((t, b))
    return encode_dir(pre, out)


def plan(rid, body, undo, caps):
    name, owners = PLAN[rid]
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    got = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    if got != name:
        raise SystemExit(f"[ERR] record {rid} is {got!r}, not {name!r}")
    F = dict(fields)
    who = f"{rid:4d} {name:<18}"
    new, notes = {}, []
    for tag, level in owners.items():
        cur, orig = F[tag], ORIG[(rid, tag)]
        ours, lv = with_thaum(orig, level), has(cur)
        state = ("original" if cur == orig else "installed" if cur == ours else
                 "installed, re-saved since" if lv == level else
                 "original, re-saved since" if lv == 0 else "OTHER")
        if state == "OTHER":
            return "error", None, f"{who} owner {tag:#04x} holds Thaumaturgy {lv}: neither state"
        if undo and not state.startswith("original"):
            new[tag] = orig if cur == ours else without_thaum(cur)
        if not undo and not state.startswith("installed"):
            new[tag] = ours if cur == orig else with_thaum(cur, level)
        notes.append(f"{tag:#04x} {state}" + ("" if tag not in new else
                     " -> " + ("none" if undo else ROMAN[level])))
    if not new:
        return "same", None, f"{who} " + "; ".join(notes)
    nb = encode_dir(prefix, [(t, new.get(t, b)) for t, b in fields])
    return "ok", nb, f"{who} " + "; ".join(notes)


def run(d, undo, caps, quiet=False):
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    out, changed, ok = list(bodies), {}, True
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        if rid not in PLAN:
            continue
        status, new, line = plan(rid, body, undo, caps)
        if not quiet:
            print(f"[{status:<6}] {line}")
        ok &= status != "error"
        if new is not None:
            out[k] = new
            changed[rid] = new
    if len({e[0] for e in ent} & PLAN.keys()) != len(PLAN):
        raise SystemExit("[ERR] a holder record is missing")
    return ok, changed, join(d, base, ent, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="remove Thaumaturgy from the holders")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    caps = ability_names.levels()
    if caps.get(THAUM) != 8:
        raise SystemExit(f"[ERR] the live DLL caps Thaumaturgy at {caps.get(THAUM)}, not 8 -- "
                         "apply build_thaumaturgy.py first")
    for (rid, tag), orig in ORIG.items():
        assert with_thaum(orig, PLAN[rid][1][tag]) != orig
    d = open(TARGET, "rb").read()
    ok, changed, out = run(d, a.undo, caps)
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
            if tag in f and len(f[tag]) > 1:
                pfs.parse_dir(f[tag], top=False)
        if rid in changed:
            for tag, level in PLAN[rid][1].items():
                assert has(dict(decode_dir(b1, top=True)[1])[tag]) == (0 if a.undo else level), \
                    f"record {rid} owner {tag:#x} reads back wrong"
    ok2, again, _ = run(out, a.undo, caps, quiet=True)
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
