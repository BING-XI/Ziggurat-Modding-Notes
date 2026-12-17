#!/usr/bin/env python
r"""
build_liberated_pfs.py -- the Release/Ability.pfs record for Liberated, the status
build_liberated.py registers at package init (ability 0x6E, record key 0x6E + 10 = 120).

Cloned from Charmed's record (0x95, key 159), then:
    tag 5  description   "Its master died in this battle, so it broke free and changed sides."
    tag 7  SFX           Charmed's (an empty list)
    tag 8  images        one slot, as Charmed's: COMBAT.ILB, layer 0, speed 1, mode 4 (frame
                         table), frames 150-153 (build_liberated_art.py: the broken
                         chain; four identical frames since its 2026-12-10 redraw), placed as
                         the charm amulet (dx -32, dy -52).
                         The manual-combat overlay (build_ankh_battlefield.py's list) and the
                         auto-combat window and unit panel (build_liberated.py's ShowEx block)
                         both draw slot 0.
    tag 9  mask          0 -- a status, never offered or assignable, as Charmed and Rallied.

Key 120 is inserted in order; the splice machinery is build_embrittle_pfs.py's (sorted insert,
index rebuilt, CRC repaired, every other record proved byte-identical); the image-list codec is
build_deathfire_pfs.py's.

Couplings: build_ankh_battlefield.py draws 0x6E's slot 0 unchecked once the ability is
registered: undo that script's 0x6E entry (or build_liberated.py) before this record.

    python build_scripts/build_liberated_pfs.py            dry run + state
    python build_scripts/build_liberated_pfs.py --apply    write the record
    python build_scripts/build_liberated_pfs.py --undo     remove it (surgical)
"""
import importlib.util, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = _load("build_embrittle_pfs.py", "_emb")
DF = _load("build_deathfire_pfs.py", "_df")
from aowepack_patch import kill_aow                          # noqa: E402

ABIL_ID = 0x6E
REC, DONOR = ABIL_ID + 10, 0x95 + 10                         # 120, Charmed's 159
DESC = "Its master died in this battle, so it broke free and changed sides."
SEQ = {"name": b"COMBAT.ILB", "f8": 0, "f18": 1, "kind": 4, "f20": 5, "xs": -32, "ys": -52,
       "ft10": 0, "frames": [150, 151, 152, 153], "chain": None}


def build_body(donor):
    f = DF.fields(donor)
    old = DF.seq_parse(f[8])
    assert len(old) == 1 and old[0]["name"] == b"COMBAT.ILB" and old[0]["frames"][0] == 140, \
        "donor is not Charmed's record (charm amulet frames)"
    f[8] = DF.seq_build([dict(SEQ)])
    assert DF.seq_parse(f[8]) == [SEQ]
    f[E.ABIL_TAG_DESC] = E.pstr32(DESC)
    f[9] = struct.pack("<H", 0)
    return E.reserialise(f)


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    d = E.read(E.ABILS)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: Ability.pfs CRC residue already wrong")
    base, _ent, _ws, span = E.records(d)
    want = build_body(E.body_of(d, base, span, DONOR))
    present = REC in span
    match = present and E.body_of(d, base, span, REC) == want
    print("  Ability.pfs record %d: %s" % (REC, "present, matches" if match else
                                            "PRESENT, differs" if present else "absent"))
    print("  description: %s" % DESC)
    if not (apply_ or undo) or (apply_ and match) or (undo and not present):
        if not (apply_ or undo):
            print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")
        return
    out = bytearray(d)
    if present:
        out = E.remove(out, REC)
    if apply_:
        out = E.insert(out, REC, DONOR, build_body)[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=apply_)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    kill_aow()
    open(E.ABILS, "wb").write(out)
    print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
