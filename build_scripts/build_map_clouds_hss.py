#!/usr/bin/env python3
r"""
build_map_clouds_hss.py -- the four map clouds' resources in Release/Release.hss (2026-11-22): Dust
Storm, Snowstorm, Holy Cloud and Death Cloud, each with a surface and an underground record.  The
engine half is build_map_clouds.py (it keys on these guids); the art is build_map_clouds_art.py.

THE RECORDS  AoWx 1.37.434's eight cloud records (Inioch's; TPoisonCloudResource, class 0x21240, the
  Poison Cloud class), embedded below, kept byte for byte except:
    * tag 2 (editor tab) and tag 3 (grid slot): Ziggurat's palette
        surface      Surface > Objects (edit id 20), slots 8-11, the empty row (as AoWx)
        underground  Underground > Objects (edit id 22), slots 22, 23, 26, 27, beside Poison Cloud's 20
      (AoWx keeps its underground ones on Underground > Developer, 44).  A slot already held by
      another resource would free that resource (09-terrain-movement.md section 7): the script aborts.
    * tag 6 (the name) of both Sandstorm records: "Dust Storm" (owner, 2026-11-22: Ziggurat has a
      Sand Storm battle spell).  The name grows a byte, so every later offset in that record's tag
      table moves with it (encode() below; it rebuilds all eight AoWx records unchanged, checked on
      every run).
  Guids are AoWx's (surface / underground): Sandstorm 0x00F6C861 / 0x0D7D578E, Snowstorm 0x00D95D9A /
  0x088FA6AE, Holy Cloud 0x0B0C2C7B / 0x0EE6640C, Death Cloud 0x0107BC12 / 0x0E6729A7, so a map using
  them opens in both mods.  Everything else is Poison Cloud's: terrain list (any terrain), size, the
  embedded empty ILB; the image sequences (tags 9 = 10) name EFFECTS\SANDSTRM.ILB, SNOWSTRM.ILB,
  HOLYCLOD.ILB and DEATHCLD.ILB, 48 frames each.  The editor's surface palette also serves the
  Firmament and the underground one every cave level, so the clouds can be placed on every level.

CONTAINER  build_hss_addresource.py's rebuild(): appended to the child table (cids continue the dense
  run), the root tags past the child table bumped, CRC-32 repaired (re_tools/hss_crc.py); verify()
  re-parses and proves no other child moved.  --undo drops the eight records; it refuses unless they
  are the last eight children (a later script's records would leave a gap in the dense run: undo that
  script first; build_moveon_events_hss.py's six follow them since 2026-11-29).

PHASE  An AoWzEd resource save re-randomises each sequence's animation phase (the mode-4 layer's
  `i32 image`, 4 bytes after the ILB name's NUL); the 2026-11-28 save did so in 7 of the 8.  The
  verifier accepts a record that differs from ours only there, with the phase below the frame count.

Dry run by default; --apply; --undo.  Kills a running AoW program first (the editor holds the file).
"""
import argparse, base64, hashlib, os, struct, sys, zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import build_hss_addresource as ba  # noqa: E402
import hss_crc  # noqa: E402
import aowepack_patch as P  # noqa: E402

HSS = ba.HSS
CLASS = 0x21240
# guid: (AoWx's name, Ziggurat's name, edit id, grid slot)
PLAN = {
    0x00F6C861: ("Sandstorm",   "Dust Storm",  20, 8),
    0x00D95D9A: ("Snowstorm",   "Snowstorm",   20, 9),
    0x0B0C2C7B: ("Holy Cloud",  "Holy Cloud",  20, 10),
    0x0107BC12: ("Death Cloud", "Death Cloud", 20, 11),
    0x0D7D578E: ("Sandstorm",   "Dust Storm",  22, 22),
    0x088FA6AE: ("Snowstorm",   "Snowstorm",   22, 23),
    0x0EE6640C: ("Holy Cloud",  "Holy Cloud",  22, 26),
    0x0E6729A7: ("Death Cloud", "Death Cloud", 22, 27),
}
ORDER = [0x00F6C861, 0x0D7D578E, 0x00D95D9A, 0x088FA6AE, 0x0B0C2C7B, 0x0EE6640C, 0x0107BC12, 0x0E6729A7]
AOWX_SHA = "7a89ba24ad75a6b7"        # the eight records below, as read from AoWx 1.37.434
AOWX = zlib.decompress(base64.b64decode("""
eNrtk8tKAlEYx4866sx4v5TlLSu7WJP1CNqoGZhCClLZRfC2MIUyJCJo3SJr2wPUrifoAXqFXqBHaFv/M5xoNkItRBAHfvMd
zpzL/+PH9DSExJxacqslhGiIltPxnFlvNziMPj4pVMWqFfP7WGRDPUItv30SN8Y8sBOu4RXy5VblvNM+O3Vh6utPD7ed2STK
cxObwjvEIOwEDR3QW5KpVFIu5Ev5eDaRL+zuROlGLefApy7WOQFdusH20n20ER3ggB4YgJEFFoAITMAMLIA2aFOaIYSe6wQu
dv0EmAQeQHNOAy/wAT8IgCCYYflnwRyYB2GwABbBElgGEbACVoEE1kAUrBMWgB7S+6+Su+K1RWIHDE1JaKxEpeTx8F1JK/wq
abW7A1eSzRVVSrixEpWSl6ceL7H0Q1PiGWUl932V+PmUUBNrNPEBU3KMeiWZTW7WmaJETLeblyG52b6oDNBJOpfZkzO5BHNi
HTtROTFXPqwSSz48J5ZRdvLQ10mA3xLqYp0mLjEnJ6jOV6PGzbpSnJgS1XKnMXApiWS8kJYzP1LCYykqKc+RuvKjuIYrJTjK
Ur4BC/A4sA==
"""))


def parse(rec):
    """-> (class, [(tags, payload)] in payload order, {tag: payload}); aliased tags share a payload."""
    cls = struct.unpack_from("<I", rec, 0)[0]
    f, b1 = ba.tbl(rec, 4)
    offs = sorted(set(f.values()))
    segs = []
    for i, o in enumerate(offs):
        end = offs[i + 1] if i + 1 < len(offs) else len(rec) - b1
        segs.append((tuple(sorted(t for t, v in f.items() if v == o)), rec[b1 + o:b1 + end]))
    return cls, segs, {t: pay for tags, pay in segs for t in tags}


def encode(cls, segs):
    """Inverse of parse: narrow (tag, u8 offset) entries while the offset fits, the rest wide."""
    entries, off = [], 0
    for tags, pay in segs:
        for t in tags:
            entries.append((t, off))
        off += len(pay)
    narrow = sorted((t, o) for t, o in entries if o <= 0xFF and t <= 0xFF)
    wide = sorted((t, o) for t, o in entries if not (o <= 0xFF and t <= 0xFF))
    table = bytearray([len(narrow) | (0x80 if wide else 0)])
    if wide:
        table += struct.pack("<I", len(wide))
    for t, o in narrow:
        table += bytes((t, o))
    for t, o in wide:
        table += struct.pack("<II", t, o)
    return struct.pack("<I", cls) + bytes(table) + b"".join(p for _t, p in segs)


def guid_of(rec):
    return struct.unpack_from("<I", parse(rec)[2][1], 0)[0]


def phase_offsets(pay):
    """-> [(offset, nframes)] of each mode-4 layer's `i32 image` in an image-sequence payload (codec:
    09-terrain-movement.md section 6).  That field is the animation phase, which an AoWzEd resource
    save re-randomises (seen 2026-11-28: 7 of the 8 clouds); None if the payload does not parse."""
    try:
        out, n = [], struct.unpack_from("<I", pay, 0)[0]
        p = 4
        for _slot in range(n):
            p += 1
            if pay[p - 1] == 1:
                continue
            while True:
                p += 4 + struct.unpack_from("<I", pay, p)[0]
                mode = pay[p + 2]
                p += 3
                if mode == 4:
                    out.append((p, struct.unpack_from("<I", pay, p + 16)[0]))
                    p += 20 + 4 * out[-1][1]
                else:
                    p += 12
                p += 1
                if not pay[p - 1]:
                    break
        return out if p == len(pay) else None
    except (struct.error, IndexError):
        return None


def same_but_phase(live, want):
    """live == want once each sequence phase is set to want's, and every live phase is a real frame."""
    if len(live) != len(want):
        return False
    try:
        cls, segs, _m = parse(live)
    except (struct.error, IndexError, KeyError):
        return False
    if encode(cls, segs) != live:
        return False
    new = []
    for tags, pay in segs:
        if tags == (9, 10):
            offs = phase_offsets(pay)
            if offs is None:
                return False
            pay = bytearray(pay)
            want_pay = parse(want)[2][9]
            for o, nf in offs:
                if struct.unpack_from("<I", pay, o)[0] >= nf:
                    return False
                pay[o:o + 4] = want_pay[o:o + 4]
            pay = bytes(pay)
        new.append((tags, pay))
    return encode(cls, new) == want


def records_aowx():
    assert hashlib.sha256(AOWX).hexdigest().startswith(AOWX_SHA), "embedded AoWx records damaged"
    out, p = {}, 0
    while p < len(AOWX):
        n = struct.unpack_from("<I", AOWX, p)[0]
        rec = AOWX[p + 4:p + 4 + n]
        p += 4 + n
        out[guid_of(rec)] = rec
    assert sorted(out) == sorted(PLAN), "embedded guids differ from PLAN"
    return out


def ours(aowx):
    """guid -> Ziggurat's record."""
    out = {}
    for g in ORDER:
        rec = aowx[g]
        cls, segs, m = parse(rec)
        assert cls == CLASS and encode(cls, segs) == rec, "encode() does not rebuild AoWx's %#x" % g
        old_name, name, edit, slot = PLAN[g]
        assert m[6] == bytes([len(old_name)]) + old_name.encode("latin1"), "AoWx's %#x is not %s" % (g, old_name)
        new = []
        for tags, pay in segs:
            if tags == (2,):
                pay = struct.pack("<i", edit)
            elif tags == (3,):
                pay = struct.pack("<i", slot)
            elif tags == (6,):
                pay = bytes([len(name)]) + name.encode("latin1")
            new.append((tags, pay))
        out[g] = encode(cls, new)
        m2 = parse(out[g])[2]
        assert struct.unpack("<i", m2[2])[0] == edit and struct.unpack("<i", m2[3])[0] == slot
        assert all(m2[t] == m[t] for t in m if t not in (2, 3, 6)), "%#x: a tag other than 2/3/6 moved" % g
    return out


def main():
    ap = argparse.ArgumentParser(description="the four map clouds' records in Release.hss")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    want = ours(records_aowx())
    d = open(HSS, "rb").read()
    print("build_map_clouds_hss -- %s" % HSS)
    if not hss_crc.verify(d):
        sys.exit("ABORT: Release.hss already has a bad CRC -- find out why first")
    h = ba.Hss(d)
    infos = h.all_info()
    by_guid = {i["resid"]: i for i in infos}
    present = [gd for gd in ORDER if gd in by_guid]
    rephased = set()
    for gd in present:
        i = by_guid[gd]
        live = d[i["start"]:i["end"]]
        if live != want[gd]:
            if not same_but_phase(live, want[gd]):
                sys.exit("ABORT: guid %#x is present but is not this script's record" % gd)
            rephased.add(gd)
    if present and len(present) != len(ORDER):
        sys.exit("ABORT: only %d of the %d cloud records are present" % (len(present), len(ORDER)))
    for gd in ORDER:
        _o, name, edit, slot = PLAN[gd]
        taken = [i for i in infos if i["editid"] == edit and i["gridpos"] == slot and i["resid"] not in PLAN]
        if taken:
            sys.exit("ABORT: edit id %d grid slot %d is held by guid %#x" % (edit, slot, taken[0]["resid"]))
        print("  %-11s %08X  edit id %d slot %3d  %d B  %s" % (
            name, gd, edit, slot, len(want[gd]),
            "present (phase re-randomised by an editor save)" if gd in rephased
            else "present" if gd in present else "absent"))
    state = "INSTALLED" if present else "ABSENT"
    print("state: %s (%d children)" % (state, len(infos)))
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return 0
    if a.apply and present:
        print("\nalready installed -- nothing to do"); return 0
    if a.undo and not present:
        print("\nalready absent -- nothing to do"); return 0
    if a.apply:
        new = [(PLAN[gd][1], want[gd], None, None, gd) for gd in ORDER]
        out, _growth = ba.rebuild(d, h, infos, new)
        added = len(ORDER)
    else:
        top = sorted(i["cid"] for i in infos)[-len(ORDER):]
        if sorted(by_guid[gd]["cid"] for gd in ORDER) != top:
            sys.exit("ABORT: the cloud records are not the last children -- undo the later script first")
        out, _growth = ba.rebuild(d, h, [i for i in infos if i["resid"] not in PLAN], [])
        added = -len(ORDER)
    out = hss_crc.fix(out)
    after = ba.verify(d, out, added) if a.apply else ba.Hss(out).all_info()
    if a.undo:
        assert hss_crc.verify(out) and len(after) == len(infos) - len(ORDER)
        old_i = {i["cid"]: d[i["start"]:i["end"]] for i in infos if i["resid"] not in PLAN}
        h3 = ba.Hss(out)
        new_i = {i["cid"]: out[i["start"]:i["end"]] for i in h3.all_info()}
        assert old_i == new_i, "a child other than the clouds changed"
    else:
        got = {i["resid"]: out[i["start"]:i["end"]] for i in after if i["resid"] in PLAN}
        assert got == want, "the written records differ from the plan"
    P.kill_aow()
    try:
        open(HSS, "wb").write(out)
    except PermissionError:
        sys.exit("LOCKED -- close AoWz.exe / AoWzEd.exe and retry")
    print("\n%s (%d -> %d bytes, %d children)" % ("APPLIED" if a.apply else "UNDONE", len(d), len(out),
                                                 len(ba.Hss(out).all_info())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
