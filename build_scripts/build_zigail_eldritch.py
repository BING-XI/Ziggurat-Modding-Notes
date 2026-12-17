#!/usr/bin/env python3
r"""
build_zigail_eldritch.py -- Eldritch Strike (ability 0x69) on five weapons of the Ziggurat item library.

Owner request 2026-11-02: Eldritch Strike on "around 5 zig.ail items of your choice".  Chosen
(melee weapons only, since it works on melee strikes; the two that already carry the name first):

    86  Eldritch Blade        (Magic Immunity, Magic Strike, Strike, Dragon, Lifestealing)
    87  Eldritch Trident      (Poison Strike, Strike, Spell Casting, Poisoned)
    30  Blade of Erebus       (Death Immunity, Death Strike, Strike, Dragon)  -- the primordial dark
    263 Spectral Krisknife    (Poison Strike, Death Strike, Strike, Wall Passage)
    180 Mind Flicker Blade    (Strike, Charm)                                 -- a blade of the mind

It works from an item: build_eldritch.py asks the striker's combat GetAbilityEnabled (combat VMT
+0xA8), which forwards to the strategic unit's item-aware +0x148, as Razor Plate's caves do.

FORMAT and HOW: build_zigail_razorplate.py's (this script is its clone).  All five records already
carry tags 2 and 3, so tag 2 is rewritten in place (u32) and tag 3 grows to 14 bytes where it was
shorter (every later field shifts by the growth) or takes the bit in place where it was long enough
-- a case the Razor Plate script never met, since 0xBD was past every set.

UNDO
    Byte-exact while the file is still this script's output: the five original records are
    embedded below and put back. If the game or editor has re-saved Zig.ail since, --undo instead
    clears bit 105 in place -- semantically the same, not byte-exact.

Dry run by default; --apply / --undo; re-running verifies.
"""
import argparse, base64, hashlib, os, struct, sys, zlib
sys.dont_write_bytecode = True
from build_item_hpmv_data import (AIL, GAME, add_tags, emit, fields_of, parse_header, reassemble,
                                  split)
from aowepack_patch import kill_aow

ABIL = 0x69
SIZE = ABIL + 1                         # 106 bits
NBYTES = (SIZE + 7) // 8                # 14
ITEMS = {86: "Eldritch Blade", 87: "Eldritch Trident", 30: "Blade of Erebus",
         263: "Spectral Krisknife", 180: "Mind Flicker Blade"}

ORIG_SHA = "ccaa75b579b4b64f"   # the five records as they were before this script (sorted id order)
ORIG = {rid: zlib.decompress(base64.b64decode(b)) for rid, b in {
    30: "eNrLYGJi4GZiYGZh5+EQ4FLgVeRT4lcWVhHVENNxYAACDhUQ2RDHyMDA75STmJKqkJ+m4FqUmlRazAQEykDJA0A55qjMdAA8WAri",
    86: "eNrLYGJi4GZiYGZhF+YQ51LjVufT4NcU1hLVEzMqZ2BgcGAwAJIMDQxg4BDLyMDA55qTUpRZkpyh4JSTmJLKwMjClAmU2w+UYo7KTAcAe4kL6Q==",
    87: ("eNrLYGJi6GFkYGBgYmBmMRRMU2S35LDl8uP25w8QDhQNFYucBJTTBeJEBhBQAmIBMAukB6iJgcEEiBNAAgpMDExcDNyMLCYM"
         "TCA2NwMPI2sCQwJQpYBrTkpRZklyhkJIUWZKal4JAyNzHlDPM6Acc1RmOgCaoBC+"),
    180: "eNrLYGJi4GJiYGZhF+eQ5tLj1uc3EDYUNRWznMoAAgoMqEAgnpGBQcg3My9FwS0nMzk7tUjBKScxJZWJkUkZKH0QKMsclZkOAIjsC/0=",
    263: "eNrLYGJi4GZiYGZh5+UQ5FLhVuVT41cX1hDVETNwZgABNTDJoggkhIILUpNLihJzFLyLMouz8zLTUhkYmZhSgFKLGRkYmKMy0wFo7wwW",
}.items()}


def offsets(body):
    _t4, small, wide, dsz = parse_header(body)
    return small, wide, dsz


def grow_tag3(body, new3):
    """Replace tag 3's payload with `new3` (longer), shifting every later field."""
    top4, small, wide, dsz = parse_header(body)
    ent = small + wide
    o3 = [o for t, o in ent if t == 3][0]
    if sum(1 for t, o in ent if o == o3) != 1:
        raise ValueError("another field shares tag 3's offset -- refusing")
    order = sorted(o for _t, o in ent)
    after = [o for o in order if o > o3]
    end3 = after[0] if after else len(body) - dsz
    payload = bytearray(body[dsz:])
    delta = len(new3) - (end3 - o3)
    if delta < 0:
        raise ValueError("tag 3 would shrink")
    payload[o3:end3] = new3

    def fix(lst, width):
        out = []
        for t, o in lst:
            if o > o3:
                o += delta
                if width == 1 and o > 0xFF:
                    raise ValueError("a small entry's offset would overflow")
            out.append((t, o))
        return out
    return emit(top4, fix(small, 1), fix(wide, 4), payload)


def put_tag2(body, size):
    top4, small, wide, dsz = parse_header(body)
    o2 = [o for t, o in small + wide if t == 2][0]
    b = bytearray(body)
    assert len(fields_of(body)[2]) == 4
    struct.pack_into("<I", b, dsz + o2, size)
    return bytes(b)


def with_abil(body):
    f = fields_of(body)
    if 3 not in f:
        bits = bytearray(NBYTES)
        bits[ABIL // 8] |= 1 << (ABIL % 8)
        assert 2 not in f
        return add_tags(body, [(2, struct.pack("<I", SIZE)), (3, bytes(bits))])
    bits = bytearray(f[3]) + bytearray(max(0, NBYTES - len(f[3])))
    bits[ABIL // 8] |= 1 << (ABIL % 8)
    old2 = struct.unpack("<I", f[2])[0]
    if len(bits) > len(f[3]):
        out = grow_tag3(body, bytes(bits))
    else:                                    # the set is long enough: set the bit in place
        top4, small, wide, dsz = parse_header(body)
        o3 = [o for t, o in small + wide if t == 3][0]
        out = bytearray(body)
        out[dsz + o3 + ABIL // 8] |= 1 << (ABIL % 8)
        out = bytes(out)
    return put_tag2(out, max(old2, SIZE))


def has_abil(body):
    f = fields_of(body)
    b = f.get(3, b"")
    return len(b) > ABIL // 8 and bool(b[ABIL // 8] & (1 << (ABIL % 8)))


def clear_abil(body):
    """Semantic undo for a re-saved file: clear the bit in place, no length change."""
    top4, small, wide, dsz = parse_header(body)
    o3 = [o for t, o in small + wide if t == 3][0]
    b = bytearray(body)
    b[dsz + o3 + ABIL // 8] &= ~(1 << (ABIL % 8)) & 0xFF
    return bytes(b)


def main():
    ap = argparse.ArgumentParser(description="Eldritch Strike on five Zig.ail items")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    d = open(AIL, "rb").read()
    base, ent, bodies = split(d)
    byid = dict(bodies)
    for rid, nm in ITEMS.items():
        f8 = fields_of(byid[rid]).get(8, bytes(1))
        got = f8[1:1 + f8[0]].decode("latin-1")
        if got != nm:
            sys.exit("ABORT: record %d is %r, not %r" % (rid, got, nm))
    state = {rid: has_abil(byid[rid]) for rid in ITEMS}
    print("build_zigail_eldritch -- %s" % os.path.relpath(AIL, GAME))
    for rid, nm in ITEMS.items():
        print("  %3d %-20s %s" % (rid, nm, "Eldritch Strike" if state[rid] else "-"))

    if ORIG:
        assert hashlib.sha256(b"".join(ORIG[r] for r in sorted(ORIG))).hexdigest().startswith(ORIG_SHA)
    if a.undo:
        new = []
        for rid, body in bodies:
            if rid in ITEMS and state[rid]:
                if rid in ORIG and with_abil(ORIG[rid]) == body:
                    body = ORIG[rid]
                else:
                    print("  record %d was re-saved since -- clearing the bit in place" % rid)
                    body = clear_abil(body)
            new.append((rid, body))
    else:
        new = [(rid, with_abil(body) if rid in ITEMS and not state[rid] else body)
               for rid, body in bodies]
    out = reassemble(d, base, ent, new)
    # self-test: every untouched record byte-identical, touched ones parse and carry exactly
    # the intended change
    _b2, _e2, after = split(out)
    for (rid, b0), (rid2, b1) in zip(bodies, after):
        assert rid == rid2
        if rid not in ITEMS:
            assert b0 == b1, "record %d changed" % rid
            continue
        f0, f1 = fields_of(b0), fields_of(b1)
        for t in set(f0) | set(f1):
            if t in (2, 3):
                continue
            assert f0.get(t) == f1.get(t), "record %d tag 0x%X changed" % (rid, t)
        assert has_abil(b1) == (not a.undo)
    if not a.undo:
        # the round trip this script promises: undo of our own output is the input, byte-exact
        rt = [(rid, ORIG.get(rid, b) if rid in ITEMS and not state[rid] else b) for rid, b in bodies]
        assert all(state.values()) or reassemble(d, base, ent, rt) == d
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written; self-test passed, file %d -> %d bytes)"
              % (len(d), len(out)))
        return
    if out == d:
        print("\nnothing to do")
        return
    kill_aow()
    open(AIL, "wb").write(out)
    print("\n%s -- Zig.ail %d -> %d bytes" % ("UNDONE" if a.undo else "APPLIED", len(d), len(out)))


if __name__ == "__main__":
    main()
