#!/usr/bin/env python3
r"""
build_mentor_pfs.py -- the Release/Ability.pfs record for Mentor, which build_mentor.py registers at
package init (ability 0x86, record key 0x86 + 10 = 144).

Built from Forestry's record (0x03, key 13, the donor), as build_eldritch_pfs.py:
    tag 5  description   new text (u32-prefixed, CRLF-terminated like every vanilla one)
    tag 7  SFX node      the donor's
    tag 8  images        the donor's (the empty list: no overhead icon)
    tag 9  mask          00 00 -- never offered at level-up, on items or in the editor; only
                         build_mentor.py's SetExperience cave sets the bit (as Rallied, key 205)
No tag 6: nothing ever buys it.  Not in the Hero Offers grid (mask 0).

Key 144 lies inside the file (a gap id), so the body is spliced in front of the first larger key.
Splice machinery is build_commandedundead_pfs.py's, imported.  Every record that is not ours is
proved byte-identical before the write; the CRC residue is checked before and after.

    python build_scripts/build_mentor_pfs.py         dry run + state
    python build_scripts/build_mentor_pfs.py --apply  write the record
    python build_scripts/build_mentor_pfs.py --undo   remove it (surgical)
"""
import os, struct, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_cu", os.path.join(HERE, "build_commandedundead_pfs.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
from aowepack_patch import kill_aow                              # noqa: E402

ABILS = C.ABILS
ABIL_ID, DONOR = 0x86, 0x03
KEY = ABIL_ID + 10
MASK = struct.pack("<H", 0x0000)
DESC = ("Click to train another unit in this party (not a hero, below 200 experience): it gains 30 "
        "experience and this unit loses 40. Gained on reaching 200 experience, lost when used.")


def build(d):
    base, _e, _w, span = C.records(d)
    f = dict(C.fields_of(C.body_of(d, base, span, DONOR + 10)))
    assert C.TAG_DESC in f and C.TAG_MASK in f and C.TAG_IMG in f and C.TAG_SFX in f, \
        "donor %d is not Forestry's record" % (DONOR + 10)
    assert f[C.TAG_IMG] == C.EMPTY_IMAGES, "donor %d draws an overhead icon" % (DONOR + 10)
    return C.reserialise({C.TAG_DESC: C.pstr32(DESC), C.TAG_SFX: f[C.TAG_SFX],
                          C.TAG_IMG: f[C.TAG_IMG], C.TAG_MASK: MASK})


def audit(old, new, present):
    ob, _oe, _w, osp = C.records(old)
    nb, _ne, _w2, nsp = C.records(new)
    for rid in sorted((set(osp) | set(nsp)) - {KEY}):
        if rid not in nsp or rid not in osp or C.body_of(old, ob, osp, rid) != C.body_of(new, nb, nsp, rid):
            return "record %d changed" % rid
    if (KEY in nsp) != present:
        return "record %d %s" % (KEY, "missing" if present else "still present")
    return None if C.crc_ok(new) else "CRC residue wrong"


def main():
    sys.dont_write_bytecode = True
    import build_mentor as M
    assert M.MENTOR == ABIL_ID and M.MASK == 0x0000, "id or mask differs from build_mentor.py"
    assert "%d experience" % M.GAIN in DESC and "loses %d" % M.COST in DESC, "the text's numbers drifted"
    apply_, undo = "--apply" in sys.argv, "--undo" in sys.argv
    d = C.read(ABILS)
    if not C.crc_ok(d):
        sys.exit("ABORT: Ability.pfs CRC residue is wrong -- the file is already damaged")
    base, _e, _w, span = C.records(d)
    body = build(d)
    st = ("present, matches" if KEY in span and C.body_of(d, base, span, KEY) == body
          else "PRESENT, differs" if KEY in span else "absent")
    print("build_mentor_pfs -- %s\n  key %d  Mentor  %s" % (ABILS, KEY, st))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    out = bytearray(d)
    if KEY in C.records(out)[3]:
        out = C.remove(out, KEY)
    if apply_:
        out = C.insert(out, KEY, body)
    out = C.fix_crc(out)
    err = audit(d, out, apply_)
    if err:
        sys.exit("ABORT: audit failed -- %s" % err)
    C.independent_parse(out)
    if bytes(out) == bytes(d):
        print("\nnothing to do")
        return
    kill_aow()
    open(ABILS, "wb").write(out)
    print("\n%s -- %d records, CRC OK" % ("APPLIED" if apply_ else "UNDONE", len(C.records(out)[1])))


if __name__ == "__main__":
    main()
