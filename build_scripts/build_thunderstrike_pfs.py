#!/usr/bin/env python
r"""
build_thunderstrike_pfs.py -- the Release/Ability.pfs record for Thunderstrike, which
build_thunderstrike.py registers at package init (ability 0x21, record key 0x21 + 10 = 43).

Cloned from Call Flames' record 41 (the same ranged class, no flight), then:
    tag 5  description   the owner's text (2026-11-20), with the splash sentence he asked for
    tag 6  cost          16 skill points at hero level-up (owner)
    tag 7  SFX           Call Flames' one-entry list with SFX\ATTACK\FIRESTRT.WAV replaced by
                         SFX\ATTACK\LIGHTNG.WAV, the sound TLightningStorm.UpdateStorm (0x557CD1E8)
                         plays (owner: "the same graphic and SFX the Lightning Storm uses").  The
                         list's bytes before the Pascal string do not depend on its length (Lightning
                         Bolts' record 133 has the same prefix before a 28-character path).
    tag 8  images        41 slots, as every ranged record that has an auto-combat picture:
                         slot 0 = EFFECTS\LIGHTN.ILB, the map storm's bolt (TLightningStorm.
                         InitializeStorm 0x557CD09F), mode 4 with frames 0..11 -- the storm's own
                         timing, which shows ids 0 and 5 (StormLtn.BMP) and 8 (StormLtn2.BMP) and
                         nothing on the ids the library holds empty or lacks (TfxHS's draw tests
                         ImageExist, 0x0042F096); kind 7 flags the strike landed on the last frame
                         (0x0042F928), three frames after the big flash.  The 174x431 sprite is
                         centred on the hex (dx -87) with its impact glow (rows ~350-417, centre
                         ~385) 6 px below the strike point (dy -379).
                         slot 40 = Lightning Bolts' (record 133): Combat.ILB 124, the picture
                         TRangedAttackCA.ShowObject (0x5576E550) draws in the auto-combat replay.
    tag 9  mask          ff 03 = 0x03FF: offered at hero level-up and in the editor.

Ranked like the other records: its row in heroskill_races.json (0 for every race) and its Ranged
column in herodlg_cats.py belong with it.  Key 43 is inserted in order; the splice machinery is
build_embrittle_pfs.py's (sorted insert, index rebuilt, CRC repaired, every other record proved
byte-identical); the image-list parser is build_deathfire_pfs.py's.

    python build_scripts/build_thunderstrike_pfs.py            dry run + state
    python build_scripts/build_thunderstrike_pfs.py --apply    write the record
    python build_scripts/build_thunderstrike_pfs.py --undo     remove it (surgical)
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
S = _load("build_thunderstrike.py", "_ts")
from aowepack_patch import kill_aow                          # noqa: E402

REC, DONOR = S.ABIL_ID + 10, 0x1F + 10                       # 43, Call Flames' 41
BOLTS_REC = 0x7B + 10                                        # Lightning Bolts' 133
COST = 16
SFX_OLD = b"\x17SFX\\ATTACK\\FIRESTRT.WAV"
SFX_NEW = b"\x16SFX\\ATTACK\\LIGHTNG.WAV"
# 2026-11-21: no numbers -- the card's generated line shows them (build_abilcard_lines.py).
DESC = ("Invokes a lightning strike at long range, that may land up to 2 hexes from where it "
        "is aimed. Units next to where it lands take half damage.")
SLOTS = 41
BOLT = {"name": b"EFFECTS\\LIGHTN.ILB", "f8": 0, "f18": 0, "kind": 4, "f20": 0, "xs": -87, "ys": -379,
        "ft10": 0, "frames": list(range(12)), "chain": None}
REPLAY_IMAGE = 124


def bolts_slot40():
    d = E.read(E.ABILS)
    base, _ent, _ws, span = E.records(d)
    s = DF.seq_parse(DF.fields(E.body_of(d, base, span, BOLTS_REC))[8])
    assert len(s) == SLOTS and s[40] is not None and s[40]["name"] == b"COMBAT.ILB" \
        and s[40]["f20"] == REPLAY_IMAGE, "Lightning Bolts' slot 40 is not Combat.ILB %d" % REPLAY_IMAGE
    return s[40]


def build_body(donor):
    f = DF.fields(donor)
    # "Summons " alone since 2026-11-21: the card text lost its "two 10/5" (build_abilcard_lines.py)
    assert f[E.ABIL_TAG_DESC][4:].startswith(b"Summons "), "donor is not Call Flames' record"
    assert f[7].endswith(SFX_OLD) and f[7].count(SFX_OLD) == 1, "donor's sound is not FIRESTRT.WAV"
    f[7] = f[7][:-len(SFX_OLD)] + SFX_NEW
    slots = [None] * SLOTS
    slots[0], slots[40] = dict(BOLT), bolts_slot40()
    f[8] = DF.seq_build(slots)
    assert DF.seq_parse(f[8]) == slots
    f[E.ABIL_TAG_DESC] = E.pstr32(DESC)
    f[6] = struct.pack("<I", COST)
    f[9] = struct.pack("<H", 0x03FF)
    return E.reserialise(f)


def main():
    undo, apply_ = "--undo" in sys.argv, "--apply" in sys.argv
    lightn = os.path.join(E.GAME, "Images", "Effects", "Lightn.ILB")
    sound = os.path.join(E.GAME, "Sfx", "Attack", "Lightng.WAV")
    assert os.path.isfile(lightn) and os.path.isfile(sound), "the storm's art or sound is missing"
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
