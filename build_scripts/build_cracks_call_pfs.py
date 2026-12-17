#!/usr/bin/env python
r"""
build_cracks_call_pfs.py -- the data of Cracks Call (spell 99): Spells.pfs record 109.  Code:
build_cracks_call.py, build_cracks_call_tc.py.  Art: build_cracks_fx.py (the cast effect),
build_dual_spell_icons.py (icon 179).

    python build_scripts/build_cracks_call_pfs.py            dry run + state
    python build_scripts/build_cracks_call_pfs.py --apply     write the record
    python build_scripts/build_cracks_call_pfs.py --undo      remove it

RECORD 109 = Vaporize's record 131 (its battle class 7 plays slot 0 and its chain on the target unit)
  with the description, mana 9, research 240 (the dual tier-3 figure: it prices Wizard's Tower
  offers), sphere 7 (dual), tier 3, caster family 1 (Evoker), book icon 179 (the owner's pick A,
  2026-11-03), and:
  - slot 0 on EFFECTS\CRACKS.ILB (build_cracks_fx.py, the owner's pick): the fissure 0-5, held,
    then its fades 6-9 (layer 0); chained, the dust 20-29 and the thrown clods 40-49 (layer 1),
    each after two blank ticks.  Speed 1, as Vaporize's.  Offsets put the fissure's centre on the
    ground under the unit, anchor + (0, 20) (build_cracks_fx.py's GROUND).
  - its sound list in Vaporize's one-cue layout on SFX\ATTACK\EARTH.WAV.
Splice machinery is build_embrittle_pfs.py's; the tag-0x0C parser is build_deathfire_pfs.py's.
Apply build_cracks_fx.py and build_dual_spell_icons.py first: the record names their entries.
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
FXB = _load("build_cracks_fx.py", "_cfx")
from aowepack_patch import kill_aow                          # noqa: E402

REC, DONOR = 99 + 10, 121 + 10           # Vaporize is spell 121
ICON = 179
MANA, RESEARCH, SPHERE, TIER, FAMILY = 9, 240, 7, 3, 1
TAG_SFX = 0x0B
DESC = ("Splits the ground beneath an enemy unit: an irresistible attack of 15+d15 physical damage. "
        "Flying, floating and physically immune units are unaffected.")
FX = b"EFFECTS\\CRACKS.ILB"
SOUND = b"SFX\\ATTACK\\EARTH.WAV"
SFX_HEAD = b"\x01\x01\x00\x01\x00\x00\x02\x00!\x00\x01\x01\x00\x01\x00\x00\x01\x00!\x00\x01\x05\x00"


def sequences():
    (f0, x0, y0), (f1, _x1, _y1), (f2, x2, y2) = FXB.chain_specs()
    x1, y1 = FXB.dust_anchor()
    return [(0, f0, x0, y0), (1, f1, x1, y1), (1, f2, x2, y2)]


def build(donor):
    f = DF.fields(donor)
    assert f.get(E.TAG_DESC, b"")[4:].startswith(b"Slays an enemy by turning"), "donor is not Vaporize's record"
    assert f[TAG_SFX] == SFX_HEAD + b"\x14SFX\\ATTACK\\VAPOR.WAV", "Vaporize's sound list is not the one-cue layout"
    f[E.TAG_DESC] = E.pstr32(DESC)
    f[E.TAG_MANA] = struct.pack("<I", MANA)
    f[E.TAG_RESEARCH] = struct.pack("<I", RESEARCH)
    f[E.TAG_SPHERE] = bytes([SPHERE])
    f[E.TAG_TIER] = bytes([TIER])
    f[DF.TAG_FAMILY] = bytes([FAMILY])
    f[TAG_SFX] = SFX_HEAD + bytes([len(SOUND)]) + SOUND
    slots = DF.seq_parse(f[DF.TAG_IMG])
    s0 = slots[0]
    assert s0 is not None and s0["kind"] == 4 and s0["chain"] is not None \
        and s0["chain"]["kind"] == 4 and s0["chain"]["chain"] is None, "Vaporize's slot 0 moved"
    tmpl = dict(s0["chain"])
    chain = None
    for layer, frames, dx, dy in reversed(sequences()):
        s = dict(tmpl)
        s.update(name=FX, f8=layer, f18=1, frames=frames, xs=dx, ys=dy, chain=chain)
        chain = s
    chain["f20"] = s0["f20"]
    slots[0] = chain
    icon = slots[10]
    assert icon is not None and icon["name"] == E.ICON_PATH and icon["kind"] == 0, "slot 10 is not the icon"
    icon["f20"] = ICON
    f[DF.TAG_IMG] = DF.seq_build(slots)
    assert DF.seq_parse(f[DF.TAG_IMG]) == slots
    return E.reserialise(f)


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    d = E.read(E.SPELLS)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: Spells.pfs CRC residue already wrong")
    base, _ent, _ws, span = E.records(d)
    want = build(E.body_of(d, base, span, DONOR))
    present = REC in span
    match = present and E.body_of(d, base, span, REC) == want
    print("  Spells.pfs record %d: %s" % (REC, "present, matches" if match else "PRESENT, differs" if present else "absent"))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")
        return
    if (apply_ and match) or (undo and not present):
        print("    nothing to do")
        return
    if apply_:
        fx = os.path.join(FXB.FX, "CRACKS.ILB")
        if not os.path.exists(fx) or open(fx, "rb").read() != FXB.build():
            sys.exit("ABORT: Images\\Effects\\CRACKS.ILB is absent or stale -- apply build_cracks_fx.py first")
    out = bytearray(d)
    if present:
        out = E.remove(out, REC)
    if apply_:
        out = E.insert(out, REC, DONOR, build)[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=apply_)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    kill_aow()
    open(E.SPELLS, "wb").write(out)
    print("    %s (%d -> %d B, CRC repaired)" % ("WRITTEN" if apply_ else "REMOVED", len(d), len(out)))


if __name__ == "__main__":
    main()
