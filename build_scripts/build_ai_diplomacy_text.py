#!/usr/bin/env python3
r"""
build_ai_diplomacy_text.py -- the "declare war on Y" request's Neutral and Evil texts (Release/TEXT.pfs).

Companion of build_ai_diplomacy.py, whose AIs now send that request (TDiplomaticAction type 9) to human
players.  Vanilla's text for it (RetrieveDefaultDiplomaticActionMessage 0x5572F960, ids 0x9D + the race's
personality) has one war request and two copies of the break-alliance lines: ids 158 and 159 repeat 161 and
162, so a Neutral or Evil race asked the player to "refrain from your alliance with the Dwarves" when it
meant "declare war on the Dwarves".  AoWx 1.37.434 ships the same text.  Owner's ruling 2026-11-21:
replace both, with the wording in FIXES.

TEXT.pfs holds only the 91 diplomatic-message texts.  Root: magic/CRC residue (4), `01 00 00 01 01 00`, then
a property directory (one small entry, 90 wide u32 entries: index -> offset from the end of the directory).
Each entry: classid 0x0002029A, a 3-entry u8 directory -- tag 9 the text id (u32), tag 10 the text (u32
length + Latin-1, ending CR LF), tag 11 a Pascal label ("Suggest Declare War To (N)").  A length change
moves tag 11's u8 offset, every later root offset, and the trailing CRC-32 of d[4:-4] (residue 0x2144DF1C).
build_pfs_typos.py's index probe does not recognise this root, hence this script.  Everything is re-derived
each run; every other entry is checked byte-identical after the edit.

Not touched: Release/release.txt (vanilla's text source, vanilla-identical in this tree) and Dict/Release.mld
(the translation dictionary keyed on the English text; a translated game shows these two lines in English).

    python3 -B build_scripts/build_ai_diplomacy_text.py            dry run + state
    python3 -B build_scripts/build_ai_diplomacy_text.py --apply
    python3 -B build_scripts/build_ai_diplomacy_text.py --undo
"""
import argparse, os, struct, sys, zlib
sys.dont_write_bytecode = True
import aowepack_patch as P

GAME = P.GAME
TARGET = os.path.join(GAME, "Release", "TEXT.pfs")
RESIDUE = 0x2144DF1C
ROOT_PREFIX = bytes.fromhex("010000010100")
CLASSID = 0x0002029A

FIXES = [
    (158, "Suggest Declare War To (N)",
     "Please refrain from your alliance with the %2:s, as it runs contrary to our own. \r\n",
     "We ask the %1:s to declare war upon the %2:s, for they are no friends of the %0:s.\r\n"),
    (159, "Suggest Declare War To (E)",
     "You will honor our alliance and break all agreements with the %2:s.\r\n",
     "You will stand with the %0:s and declare war upon the %2:s.\r\n"),
]


def small_dir(b):
    """([(tag, offset, width)], size) for a property directory at the start of `b`."""
    n, p = b[0], 1
    small, wide = n & 0x7F, 0
    if n & 0x80:
        wide = struct.unpack_from("<I", b, p)[0]
        p += 4
    ent = []
    for _ in range(small):
        ent.append((b[p], b[p + 1], 1, p + 1)); p += 2
    for _ in range(wide):
        t, o = struct.unpack_from("<II", b, p)
        ent.append((t, o, 4, p + 4)); p += 8
    return ent, p


def parse(d):
    """[(root tag, entry start, entry end, offset-field position in d)] plus {text id: entry info}."""
    if d[:4] != struct.pack("<I", RESIDUE) or zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF != RESIDUE:
        sys.exit("ABORT: TEXT.pfs CRC residue is wrong before any edit")
    if bytes(d[4:10]) != ROOT_PREFIX:
        sys.exit("ABORT: unexpected TEXT.pfs root prefix %s" % bytes(d[4:10]).hex())
    ent, dsz = small_dir(d[10:])
    base = 10 + dsz
    order = sorted(ent, key=lambda e: e[1])
    roots, texts = [], {}
    for k, (t, o, w, fpos) in enumerate(order):
        a = base + o
        b = base + order[k + 1][1] if k + 1 < len(order) else len(d) - 4
        roots.append((t, a, b, 10 + fpos, w))
        body = bytes(d[a:b])
        if struct.unpack_from("<I", body, 0)[0] != CLASSID:
            continue
        e2, ds2 = small_dir(body[4:])
        tags = {x[0]: x for x in e2}
        if set(tags) != {9, 10, 11} or any(x[2] != 1 for x in e2):
            continue
        p0 = 4 + ds2
        tid = struct.unpack_from("<I", body, p0 + tags[9][1])[0]
        s0 = p0 + tags[10][1]
        n = struct.unpack_from("<I", body, s0)[0]
        if s0 + 4 + n != p0 + tags[11][1]:
            continue
        lab = body[p0 + tags[11][1]:]
        texts[tid] = dict(start=a, end=b, text=body[s0 + 4:s0 + 4 + n].decode("latin-1"),
                          label=lab[1:1 + lab[0]].decode("latin-1"), str_at=a + s0,
                          t11_pos=a + 4 + tags[11][3], t11=tags[11][1])
    return roots, texts


def rewrite(d, tid, new):
    """Replace text `tid` with `new` in a copy of d; returns the new bytes."""
    roots, texts = parse(d)
    x = texts[tid]
    nb = new.encode("latin-1")
    old_len = 4 + len(x["text"].encode("latin-1"))
    delta = 4 + len(nb) - old_len
    t11 = x["t11"] + delta
    if not 0 < t11 < 256:
        sys.exit("ABORT: tag 11 offset %d does not fit a u8" % t11)
    out = bytearray(d)
    out[x["t11_pos"]] = t11
    out[x["str_at"]:x["str_at"] + old_len] = struct.pack("<I", len(nb)) + nb
    for t, a, b, fpos, w in roots:
        if a > x["start"]:
            if w == 1:
                sys.exit("ABORT: a u8 root offset follows the edited entry")
            struct.pack_into("<I", out, fpos, struct.unpack_from("<I", out, fpos)[0] + delta)
    struct.pack_into("<I", out, len(out) - 4, zlib.crc32(bytes(out[4:-4])) & 0xFFFFFFFF)
    if zlib.crc32(bytes(out[4:])) & 0xFFFFFFFF != RESIDUE:
        sys.exit("ABORT: CRC repair failed")
    return bytes(out)


def entries(d):
    roots, _ = parse(d)
    return {t: bytes(d[a:b]) for t, a, b, _f, _w in roots}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    d = open(TARGET, "rb").read()
    print("build_ai_diplomacy_text -- %s" % TARGET)
    _, texts = parse(d)
    states = []
    for tid, label, old, new in FIXES:
        x = texts.get(tid)
        if x is None or x["label"] != label:
            sys.exit("ABORT: text %d (%s) not found" % (tid, label))
        st = "vanilla" if x["text"] == old else "applied" if x["text"] == new else "FOREIGN"
        states.append(st)
        print("  id %d %-28s %s: %r" % (tid, label, st, x["text"]))
    if "FOREIGN" in states:
        sys.exit("ABORT: a text holds neither the vanilla nor the new wording")
    state = "VANILLA" if set(states) == {"vanilla"} else "APPLIED" if set(states) == {"applied"} else "MIXED"
    print("state: %s" % state)
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    out = d
    for tid, _label, old, new in FIXES:
        cur = parse(out)[1][tid]["text"]
        want = new if a.apply else old
        if cur != want:
            out = rewrite(out, tid, want)
    if out == d:
        print("\nnothing to do")
        return
    before, after = entries(d), entries(out)
    ids = {tid for tid, *_ in FIXES}
    changed = [t for t in before if before[t] != after.get(t)]
    _, ta = parse(out)
    edited_roots = {t for t, s, e, _f, _w in parse(out)[0] if any(ta[i]["start"] == s for i in ids)}
    if set(changed) - edited_roots or set(before) != set(after):
        sys.exit("ABORT: an entry other than the edited ones changed")
    P.kill_aow()
    with open(TARGET, "wb") as f:
        f.write(out)
    back = open(TARGET, "rb").read()
    assert back == out and zlib.crc32(back[4:]) & 0xFFFFFFFF == RESIDUE
    print("\n%s -- %d entries untouched, CRC residue OK" % ("APPLIED" if a.apply else "UNDONE",
                                                          len(before) - len(changed)))


if __name__ == "__main__":
    if os.environ.get("AOW_GAME_DIR"):          # a scratch copy: leave every running game alone
        P.kill_aow = lambda: print("  (scratch target: no running game is stopped)")
    main()
