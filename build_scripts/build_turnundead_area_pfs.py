#!/usr/bin/env python
r"""
build_turnundead_area_pfs.py -- Turn Undead (spell 101, Spells.pfs record 111) costs 12 mana, was 11
(owner, 2026-11-05, with the area rework: build_turnundead_area.py, build_turnundead_area_tc.py).

    python build_scripts/build_turnundead_area_pfs.py            dry run + state
    python build_scripts/build_turnundead_area_pfs.py --apply     mana 12
    python build_scripts/build_turnundead_area_pfs.py --undo      mana 11

The record's mana (tag 0x0D, u32) overrides the class constructor's on load and is what the spell
book, the battle cast and the manual (merge_spell_costs) read.  Nothing else in the record changes.

Splice machinery is build_embrittle_pfs.py's, as build_entangle_dual_pfs.py uses it: the record is
rewritten in place (removed, then re-inserted from its own re-serialised fields; the record
round-trips byte-identically), the CRC is repaired and every other record is proved byte-identical.
"""
import importlib.util, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = _load("build_embrittle_pfs.py", "_emb")
DF = _load("build_deathfire_pfs.py", "_df")
from aowepack_patch import kill_aow                          # noqa: E402

REC = 101 + 10
# vanilla's opening, and the 2026-12-13 card text's (build_pfs_typos.py, Spells.pfs record 111)
DESC_START = (b"Hits Undead at the core", b"Each of 3 strikes hits all undead")
MANA_OLD, MANA_NEW = 11, 12


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    d = E.read(E.SPELLS)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: Spells.pfs CRC residue already wrong")
    base, _ent, _ws, span = E.records(d)
    body = E.body_of(d, base, span, REC)
    f = DF.fields(body)
    if not f.get(E.TAG_DESC, b"")[4:].startswith(DESC_START):
        sys.exit("ABORT: record %d is not Turn Undead's" % REC)
    if E.reserialise(f) != body:
        sys.exit("ABORT: record %d does not round-trip; refusing to rewrite it" % REC)
    mana = f.get(E.TAG_MANA, b"")
    st = {struct.pack("<I", MANA_NEW): "mana %d (installed)" % MANA_NEW,
          struct.pack("<I", MANA_OLD): "mana %d (original)" % MANA_OLD}.get(mana)
    print("  Spells.pfs record %d (Turn Undead): %s" % (REC, st or "FOREIGN mana %s" % mana.hex()))
    if st is None:
        sys.exit("ABORT: unexpected mana")
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply for mana %d, --undo for %d)" % (MANA_NEW, MANA_OLD))
        return
    want = MANA_NEW if apply_ else MANA_OLD
    if mana == struct.pack("<I", want):
        print("    nothing to do")
        return
    f[E.TAG_MANA] = struct.pack("<I", want)
    new_body = E.reserialise(f)
    out = E.remove(bytearray(d), REC)
    donor = min(i for i in span if i != REC)
    out = E.insert(out, REC, donor, lambda _donor_body: new_body)[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=True)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    b2, _e2, _w2, sp2 = E.records(out)
    assert E.body_of(out, b2, sp2, REC) == new_body
    kill_aow()
    open(E.SPELLS, "wb").write(out)
    print("    WRITTEN (mana %d, CRC repaired)" % want)


if __name__ == "__main__":
    main()
