#!/usr/bin/env python3
r"""
build_horrorshriek_pfs.py -- the Release/Ability.pfs record for Horror Shriek, which
build_horrorshriek.py registers at package init (ability 0xD0, record key 0xD0 + 10 = 218).

Built from Black Breath's record (0x58, key 98, the donor), as build_dreadaura_pfs.py:
    tag 5  description   new text (u32-prefixed, CRLF-terminated like every vanilla one)
    tag 6  cost          8 skill points at hero level-up (the owner's figure)
    tag 7  SFX node      the donor's (the node all five breaths carry: DBREATH.WAV)
    tag 8  images        one sequence, TCOMBAT\OBJECTS\SHRIEK.ILB frames 0-7 (build_horrorshriek_fx.py,
                         the ripple, 2026-12-16), with the donor's layer, speed, mode 4 and offset
                         -32 / -33; the cone's art in a manual battle.  It was the donor's BOLTS.ILB
                         80-87 (Black Breath's dark puff) until then.  The sequence's u32 after the
                         mode is a frame counter the editor saves as it finds it (the five breaths'
                         records hold 0-7 across copies): written 0, ignored in the state check.
    tag 9  mask          ff 03 = 0x03FF, as the five breaths'

The donor is this script's choice: the owner said "like the other breath weapons".  --apply
refuses while Images\TCombat\Objects\Shriek.ILB is missing or stale (build_horrorshriek_fx.py
--apply first); undo this record before that script.  The file is written whole, by rename.  Its 0 % / Undead 25 % row in heroskill_races.json and its Ranged column in herodlg_cats.py
belong with this record.  Key 218 follows 217 (Dread Aura).  Splice machinery is
build_commandedundead_pfs.py's, imported.  Every record that is not ours is proved byte-identical
before the write; the CRC residue is checked before and after.

    python build_scripts/build_horrorshriek_pfs.py        dry run + state
    python build_scripts/build_horrorshriek_pfs.py --apply write the record
    python build_scripts/build_horrorshriek_pfs.py --undo  remove it (surgical)
"""
import os, struct, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_cu", os.path.join(HERE, "build_commandedundead_pfs.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
from aowepack_patch import kill_aow, write_atomic                # noqa: E402

ABILS = C.ABILS
ABIL_ID, DONOR = 0xD0, 0x58
KEY = ABIL_ID + 10
MASK = struct.pack("<H", 0x03FF)
COST = struct.pack("<I", 8)
FX_LIB, FX_FRAMES = b"TCOMBAT\\OBJECTS\\SHRIEK.ILB", list(range(8))
DESC = ("Releases a cone of terror over a short range that deals no damage. Each unit it covers "
        "may panic, rolling 15 against Resistance. Fearless units, machines, structures and other "
        "Horror Shriek users are immune.")


def build(d):
    base, _e, _w, span = C.records(d)
    f = dict(C.fields_of(C.body_of(d, base, span, DONOR + 10)))
    assert sorted(f) == [C.TAG_DESC, C.TAG_COST, C.TAG_SFX, C.TAG_IMG, C.TAG_MASK], \
        "donor %d is not a breath's record" % (DONOR + 10)
    n, path, frames = C.decode_images(f[C.TAG_IMG])
    assert (n, path, frames) == (1, b"TCOMBAT\\OBJECTS\\BOLTS.ILB", list(range(80, 88))), \
        "donor %d tag 8 is not Black Breath's eight-frame BOLTS.ILB sequence" % (DONOR + 10)
    assert f[C.TAG_SFX].endswith(b"SFX\\ATTACK\\DBREATH.WAV"), "donor %d has another sound" % (DONOR + 10)
    assert f[C.TAG_MASK] == MASK, "donor %d mask is %s" % (DONOR + 10, f[C.TAG_MASK].hex(" "))
    return C.reserialise({C.TAG_DESC: C.pstr32(DESC), C.TAG_COST: COST, C.TAG_SFX: f[C.TAG_SFX],
                          C.TAG_IMG: images(f[C.TAG_IMG]), C.TAG_MASK: MASK})


def images(donor):
    """the donor's one-sequence tag 8 with the library and frames swapped and the counter 0"""
    o = 9 + struct.unpack_from("<I", donor, 5)[0]
    layer, speed, mode = donor[o:o + 3]
    _count, dx, dy, flags, nf = struct.unpack_from("<IiiII", donor, o + 3)
    assert (layer, speed, mode, dx, dy, flags, nf) == (0, 1, 4, -32, -33, 0, 8) and donor[-1] == 0, \
        "donor %d tag 8 is not a breath's sequence header" % (DONOR + 10)
    return (struct.pack("<IBI", 1, 0, len(FX_LIB)) + FX_LIB + bytes((layer, speed, mode))
            + struct.pack("<IiiII", 0, dx, dy, flags, len(FX_FRAMES))
            + b"".join(struct.pack("<I", i) for i in FX_FRAMES) + b"\x00")


def same(a, b):
    """two bodies of key 218 equal but for tag 8's frame counter"""
    fa, fb = dict(C.fields_of(a)), dict(C.fields_of(b))
    for f in (fa, fb):
        v = f.get(C.TAG_IMG)
        if v and struct.unpack_from("<I", v, 0)[0] == 1:
            o = 9 + struct.unpack_from("<I", v, 5)[0] + 3
            f[C.TAG_IMG] = v[:o] + bytes(4) + v[o + 4:]
    return fa == fb


def fx_state():
    spec = importlib.util.spec_from_file_location("_hsfx", os.path.join(HERE, "build_horrorshriek_fx.py"))
    fx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fx)
    assert fx.LIB == FX_LIB and fx.IDS == FX_FRAMES
    if not os.path.exists(fx.OUT):
        return "absent"
    return "current" if open(fx.OUT, "rb").read() == fx.build()[0] else "STALE"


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
    apply_, undo = "--apply" in sys.argv, "--undo" in sys.argv
    d = C.read(ABILS)
    if not C.crc_ok(d):
        sys.exit("ABORT: Ability.pfs CRC residue is wrong -- the file is already damaged")
    base, _e, _w, span = C.records(d)
    body = build(d)
    st = ("present, matches" if KEY in span and same(C.body_of(d, base, span, KEY), body)
          else "PRESENT, differs" if KEY in span else "absent")
    fx = fx_state()
    print("build_horrorshriek_pfs -- %s\n  key %d  Horror Shriek  %s\n  art %s: %s"
          % (ABILS, KEY, st, FX_LIB.decode(), fx))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    if apply_ and fx != "current":
        sys.exit("REFUSED: the art is %s -- run build_horrorshriek_fx.py --apply first" % fx)
    if apply_ and st == "present, matches":
        print("\nnothing to do")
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
    write_atomic(ABILS, out, expect=d)
    print("\n%s -- %d records, CRC OK" % ("APPLIED" if apply_ else "UNDONE", len(C.records(out)[1])))


if __name__ == "__main__":
    main()
