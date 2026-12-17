#!/usr/bin/env python3
r"""
build_voidsickness_pfs.py -- the Release/Ability.pfs records of the three Void Sickness stacks,
which build_voidsickness.py registers at package init: 0x66 (1 turn left, key 112), 0x67 (2 turns,
key 113), 0x68 (3 turns, key 114).

Each from Stunned's record (0x5C, key 102), as build_stonegaze_pfs.py's Petrified:
    tag 5  description   new text (u32-prefixed, CRLF-terminated like every vanilla one)
    tag 7  SFX node      the donor's
    tag 8  images        the empty list: no overhead icon (neither status-icon list names the ids)
    tag 9  mask          00 00: a status, offered nowhere, not assignable in the editor
    no tag 6, as Stunned (every level costs 0 in the cave's Put list as well)

Keys 112-114 lie inside the file (gap ids), so each body is spliced in front of the first larger
key.  Splice machinery is build_commandedundead_pfs.py's, imported.  Every record that is not ours
is proved byte-identical before the write; the CRC residue is checked before and after.

    python build_scripts/build_voidsickness_pfs.py         dry run + state
    python build_scripts/build_voidsickness_pfs.py --apply  write the three records
    python build_scripts/build_voidsickness_pfs.py --undo   remove them (surgical)
"""
import os, struct, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_cu", os.path.join(HERE, "build_commandedundead_pfs.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
from aowepack_patch import kill_aow                              # noqa: E402

ABILS = C.ABILS
STUNNED_KEY = 0x5C + 10
WHEN = {1: "next turn", 2: "in 2 turns", 3: "in 3 turns"}


def desc(k):
    return ("Each level: -3 max HP and -3 max movement, never below 1 HP or 5 movement. These levels "
            "fade %s. Warp Party, Town Gate and Eldritch Strike each add a 3-turn level, up to 10."
            % WHEN[k])


# key: (name, turns left)
RECORDS = {0x66 + 10: ("Void Sickness (1 turn)", 1), 0x67 + 10: ("Void Sickness (2 turns)", 2),
           0x68 + 10: ("Void Sickness (3 turns)", 3)}


def build(d):
    base, _e, _w, span = C.records(d)
    f = dict(C.fields_of(C.body_of(d, base, span, STUNNED_KEY)))
    # text only, not its length: Stunned's card lost its "(-4)" on 2026-11-21 (build_abilcard_lines.py)
    assert f[C.TAG_DESC][4:].startswith(b"The unit is dazed"), "Stunned's record moved"
    assert C.TAG_SFX in f, "Stunned's record has no SFX node"
    return {key: C.reserialise(dict(sorted({C.TAG_DESC: C.pstr32(desc(k)), C.TAG_SFX: f[C.TAG_SFX],
                                            C.TAG_IMG: C.EMPTY_IMAGES,
                                            C.TAG_MASK: struct.pack("<H", 0)}.items())))
            for key, (_n, k) in RECORDS.items()}


def audit(old, new, present):
    ob, _oe, _w, osp = C.records(old)
    nb, _ne, _w2, nsp = C.records(new)
    for rid in sorted((set(osp) | set(nsp)) - set(RECORDS)):
        if rid not in nsp or rid not in osp or C.body_of(old, ob, osp, rid) != C.body_of(new, nb, nsp, rid):
            return "record %d changed" % rid
    for key in RECORDS:
        if (key in nsp) != present:
            return "record %d %s" % (key, "missing" if present else "still present")
    return None if C.crc_ok(new) else "CRC residue wrong"


def main():
    sys.dont_write_bytecode = True
    import build_voidsickness as V
    assert V.MASK == 0 and [k - 10 for k in sorted(RECORDS)] == list(V.IDS), "ids or mask differ"
    apply_, undo = "--apply" in sys.argv, "--undo" in sys.argv
    d = C.read(ABILS)
    if not C.crc_ok(d):
        sys.exit("ABORT: Ability.pfs CRC residue is wrong -- the file is already damaged")
    base, _e, _w, span = C.records(d)
    bodies = build(d)
    print("build_voidsickness_pfs -- %s" % ABILS)
    for key, body in bodies.items():
        st = ("present, matches" if key in span and C.body_of(d, base, span, key) == body
              else "PRESENT, differs" if key in span else "absent")
        print("  key %d  %-24s  %s" % (key, RECORDS[key][0], st))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    out = bytearray(d)
    for key in sorted(RECORDS, reverse=True):
        if key in C.records(out)[3]:
            out = C.remove(out, key)
    if apply_:
        for key in sorted(RECORDS):
            out = C.insert(out, key, bodies[key])
    out = C.fix_crc(out)
    err = audit(d, out, apply_)
    if err:
        sys.exit("ABORT: audit failed -- %s" % err)
    C.independent_parse(out)
    if apply_:
        nb, _ne, _w, nsp = C.records(out)
        assert all(C.body_of(out, nb, nsp, k) == b for k, b in bodies.items())
    if bytes(out) == bytes(d):
        print("\nnothing to do")
        return
    kill_aow()
    open(ABILS, "wb").write(out)
    print("\n%s -- %d records, CRC OK" % ("APPLIED" if apply_ else "UNDONE", len(C.records(out)[1])))


if __name__ == "__main__":
    main()
