#!/usr/bin/env python3
r"""
build_aowx_structures_hss.py -- AoWx's new structures in Release/Release.hss under AoWx's guids, on the
editor's Tiles > AoWx page (2026-12-10, owner: "Yes, add them").  The page is build_deved_aowx_tab.py,
the pictures build_aowx_structures_art.py (apply that first, or the structures draw nothing).

THE RECORDS  36, every AoWx 1.37.434 record whose guid Ziggurat lacks, but his three
  TRndHexagonResource brush copies (editor brushes; no map holds one):
  * 27 are his own structures (Tower of the Rift, Pantheon, Wizard's Tower, Great Pyramid, Divine
    Gate, Elven Court Ruins, Tabernacle, Archmage's Prison, Cave, Gold, Mana Crystals, Library,
    Temple, Great Eagle's Nest, Machinereum, Builder's Guild variants, a Farm), taken byte for byte
    from his Release.hss (each pinned by the first 16 hex digits of its sha256 in PLAN) except:
      - tag 2 (edit id) 8 and tag 3 (grid slot) PLAN's, u32s rewritten in place;
      - the unit ids in their guard lists (tags 18, 25, 28, 30: run-length lists, a u32 -1 and the
        length, then unit ids, -1 and a count standing for that many empty slots; rows of 8, read by
        AoWE.TUnitIndexListCollection, AoWEPACK 0x55783450..0x5578361D) for the units Ziggurat lacks
        or numbers differently, by UNITS (owner, 2026-12-10: the nearest Ziggurat unit; the last three
        by the same rule; Greatsword to Zweihander since 2026-12-11).  Rewritten in place, so no
        record changes size.
    Each behaves as its class in Ziggurat (Pantheon a Spring of Life, Tower of the Rift a Dungeon,
    Wizard's Tower a Ruin, Library a Wizard's Tower, Divine Gate a Teleporter ...), as in
    Inioch/AoWx_Map_Compat.md section 4.
  * 9 are his copies of Ziggurat's own records (underground Ziggurat and the six underground altars,
    an underground Forest, an underground volcano), which differ from ours only in animation phase,
    the Ziggurat's guard list or two Forest tags.  As in build_aowx_decor_hss.py, each is a clone of
    our record (PLAN's source guid and edit id) with AoWx's guid, edit id 8 and PLAN's slot.
  Slots: the 34 structures fill 0-33 (his surface Developer tab, then underground Developer, then
  Places, then the Ziggurat copies); Forest and the volcano go where his layout puts them among
  build_aowx_decor_hss.py's decorations (Grass block cell 13, Wasteland block cell 17).  The script
  aborts if another edit-id-8 record holds one of these slots.

LOOKUP  These guids were in no Ziggurat record, so no existing map or save loads anything different.

CONTAINER  build_hss_addresource.rebuild(), appended after the last child (after
  build_aowx_decor_hss.py's 426), CRC repaired, build_hss_addresource.verify().  --undo drops them
  only while they are the last 36 children: undo this before build_aowx_decor_hss.py.

SOURCE  AoWx's Release.hss beside the game root (or AOWX_DIR), read only.

WRITE  A new file renamed over Release.hss; a running AoWz.exe or AoWzEd.exe is not stopped.
  ⚠ An editor started before the apply holds the old resource list, and a resource save from it would
  drop these records: restart it first.  A resource save re-randomises animation phases and drops a
  slot tag of 0, so after one the dry run reports records that differ; they still count as installed.
Dry run by default; --apply; --undo.
"""
import argparse, hashlib, os, shutil, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import build_hss_addresource as ba  # noqa: E402
import build_aowx_decor_hss as D  # noqa: E402
import hss_crc  # noqa: E402
import pfs  # noqa: E402

HSS = ba.HSS
AOWX = os.environ.get("AOWX_DIR") or os.path.join(ba.GAME, "..", "..", "Age of Wonders X")
EDIT_ID = D.EDIT_ID
FF = 0xFFFFFFFF
UNIT_TAGS = (18, 25, 28, 30)
# AoWx unit id -> Ziggurat unit id
UNITS = {
    223: 204,   # Abomination -> Bone Horror
    229: 205,   # Succubus -> Demon
    240: 131,   # Stormlord (AoWx's 240; Ziggurat's 240 is the Hydra) -> Titan
    245: 131,   # Stormlord -> Titan
    288: 217,   # Shadow Dragon -> Black Dragon
    291: 170,   # Ancient Feral Dragon -> Red Dragon
    292: 216,   # Elder Dragon -> Gold Dragon
    252: 230,   # Silver Dragon (Ziggurat's 252 is the Frost Blower) -> Mercury Dragon
    282: 83,    # Ent -> Ent
    117: 118,   # Dwarf Miner (Ziggurat's 117 is the Arbalest) -> Dwarf Miner
    28: 23,     # Siege Elephant (Ziggurat's 28 is the Azrac Javelineer) -> Elephant
    262: 253,   # Guild Drill -> Drill
    266: 252,   # Frost Blower Ram -> Frost Blower
    280: 9,     # Human Greatsword -> Human Zweihander
}
# AoWx guid, grid slot, Ziggurat source guid and edit id (None: AoWx's own record), AoWx record's sha256[:16]
PLAN = [
    (0x05F5B5C7,   0, None, None, "b35a2a6ae38ae857"),  # Wizard's Tower, his tab 43 slot 7
    (0x018A92DC,   1, None, None, "65e34fa4bb4bc80f"),  # Elven Court Ruins, 43/8
    (0x02F45441,   2, None, None, "07062e54cd336e6a"),  # Great Pyramid, 43/9
    (0x003CD95D,   3, None, None, "56570d2513f2f780"),  # Library, 43/12
    (0x0777B46F,   4, None, None, "c15e8c5fda0ec6dc"),  # Temple, 43/13
    (0x00E16088,   5, None, None, "bbc965c447b3f544"),  # Great Eagle's Nest, 43/14
    (0x03DAC00B,   6, None, None, "cbeec7b092713df8"),  # Machinereum, 43/15
    (0x05E3A716,   7, None, None, "e3384ade5a197397"),  # Tower of the Rift, 43/20
    (0x0DD48C0F,   8, None, None, "fc6f53948df98898"),  # Pantheon, 43/21
    (0x0AD95D55,   9, None, None, "dee7ea6c1601921b"),  # Tabernacle, 43/22
    (0x01DC652F,  10, None, None, "bb19eaf5925cca12"),  # Divine Gate, 43/23
    (0x0E4B4005,  11, None, None, "4e6c0252175b6f0e"),  # Cave, 43/24
    (0x066FFF9C,  12, None, None, "b129a332f02316b8"),  # Archmage's Prison, 43/28
    (0x0C2F6E90,  13, None, None, "e34e35438e399099"),  # Temple, 43/29
    (0x00D29218,  14, None, None, "7d4cd7603da4efac"),  # Farm, 43/36
    (0x0C88A078,  15, None, None, "f90b502a262748fe"),  # Elven Court Ruins, 44/1
    (0x0028780B,  16, None, None, "f0e2ae566228fe1d"),  # Tower of the Rift, 44/4
    (0x050490B0,  17, None, None, "462b16061bc7437d"),  # Pantheon, 44/5
    (0x07EAABA5,  18, None, None, "b63ee0fdd3f00e98"),  # Tabernacle, 44/6
    (0x05150CF3,  19, None, None, "c4ceb27ac373439e"),  # Divine Gate, 44/7
    (0x08335701,  20, None, None, "0295a47f3d7e01f3"),  # Cave, 44/8
    (0x0FABE6A0,  21, None, None, "e12319b634b6d8c5"),  # Wizard's Tower, 44/9
    (0x08A758CC,  22, None, None, "637ed75447e2f6b7"),  # Builder's Guild, 44/10
    (0x02F10256,  23, None, None, "fd31929f8ebb1052"),  # Gold, 44/12
    (0x016A721C,  24, None, None, "73c29bd0004c04af"),  # Mana Crystals, 44/13
    (0x0441CED6,  25, None, None, "78a306101ef8701b"),  # Builder's Guild, 21/30
    (0x0DD559CF,  26, None, None, "292ccfd647ce0c5e"),  # Builder's Guild, 23/30
    (0x5A1A0001,  27, 0x06023E87, 23, None),            # underground Ziggurat, 23/41
    (0x5A1A0002,  28, 0x0825FF1B, 23, None),            # underground altars, 23/68
    (0x5A1A0003,  29, 0x067F29AD, 23, None),            # 23/72
    (0x5A1A0004,  30, 0x0598BCDC, 23, None),            # 23/73
    (0x5A1A0005,  31, 0x0C141CD0, 23, None),            # 23/76
    (0x5A1A0006,  32, 0x0B1E1990, 23, None),            # 23/77
    (0x5A1A0007,  33, 0x0000006D, 23, None),            # 23/78
    (0x0C76CE76, D.SHIFT + 13, 0x09202D6F, 22, None),        # Forest, his tab 8 (Grass) cell 13
    (0x0FA1F716, D.SHIFT + 496 + 17, 0x0000005C, 10, None),  # volcano, his tab 12 (Wasteland) cell 17
]
GUIDS = {p[0] for p in PLAN}


def unit_literals(rec):
    """-> [(byte offset in rec, unit id)] of every unit id in the record's guard lists"""
    out = []
    for t, (o, n) in D.tag_spans(rec).items():
        if t not in UNIT_TAGS:
            continue
        u = struct.unpack_from("<%dI" % (n // 4), rec, o)
        assert n % 4 == 0 and u[0] == FF, "tag %d is not a unit list" % t
        length, i, slots = u[1], 2, 0
        while i < len(u):
            if u[i] == FF:
                slots += u[i + 1]
                i += 2
            else:
                out.append((o + 4 * i, u[i]))
                slots += 1
                i += 1
        assert slots == length, "tag %d: %d slots, header says %d" % (t, slots, length)
    return out


def set_u32(rec, tag, v):
    sp = D.tag_spans(rec)
    if tag not in sp or sp[tag][1] != 4:
        sys.exit("ABORT: a source record has no 4-byte tag %d" % tag)
    struct.pack_into("<I", rec, sp[tag][0], v)


def unit_ids():
    rel = os.path.join(ba.GAME, "Release")
    name = next(f for f in os.listdir(rel) if f.lower() == "unitres.pfs")
    return {i for i, _ in pfs.parse_index(open(os.path.join(rel, name), "rb").read())}


def planned(d, infos, xd):
    xin = {i["resid"]: i for i in ba.Hss(xd).all_info()}
    by = {}
    for i in infos:
        by.setdefault((i["resid"], i["editid"]), []).append(i)
    have_units = unit_ids()
    out, changed = {}, 0
    for g, slot, src, ed, sha in PLAN:
        if src is None:
            if g not in xin:
                sys.exit("ABORT: AoWx's Release.hss has no record %08X" % g)
            rec = bytearray(xd[xin[g]["start"]:xin[g]["end"]])
            if hashlib.sha256(rec).hexdigest()[:16] != sha:
                sys.exit("ABORT: AoWx's record %08X is not 1.37.434's" % g)
            for off, uid in unit_literals(rec):
                if uid in UNITS:
                    struct.pack_into("<I", rec, off, UNITS[uid])
                    changed += 1
        else:
            hit = by.get((src, ed), [])
            if len(hit) != 1:
                sys.exit("ABORT: %d records with guid %08X and edit id %d (the source of %08X)" % (len(hit), src, ed, g))
            rec = bytearray(d[hit[0]["start"]:hit[0]["end"]])
            set_u32(rec, 1, g)
        set_u32(rec, 2, EDIT_ID)
        set_u32(rec, 3, slot)
        missing = sorted({uid for _o, uid in unit_literals(rec)} - have_units)
        if missing:
            sys.exit("ABORT: %08X's guard lists name units Ziggurat lacks: %s" % (g, missing))
        out[g] = bytes(rec)
    return out, changed


def write(out):
    tmp = HSS + ".aowxstruct.tmp"
    with open(tmp, "wb") as fh:
        fh.write(out)
    shutil.copymode(HSS, tmp)
    os.replace(tmp, HSS)


def main():
    ap = argparse.ArgumentParser(description="AoWx's new structures in Release.hss")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    d = open(HSS, "rb").read()
    print("build_aowx_structures_hss -- %s" % HSS)
    if not hss_crc.verify(d):
        sys.exit("ABORT: Release.hss already has a bad CRC -- find out why first")
    if len(GUIDS) != len(PLAN) or len({p[1] for p in PLAN}) != len(PLAN):
        sys.exit("ABORT: PLAN repeats a guid or a slot")
    xp = os.path.join(AOWX, "Release", "Release.hss")
    if not os.path.isfile(xp):
        sys.exit("ABORT: %s not found (set AOWX_DIR to AoWx's install)" % xp)
    h = ba.Hss(d)
    infos = h.all_info()
    mine = [i for i in infos if i["resid"] in GUIDS]
    slots = {p[1] for p in PLAN}
    taken = [i for i in infos if i["editid"] == EDIT_ID and i["resid"] not in GUIDS and (i["gridpos"] or 0) in slots]
    if taken:
        sys.exit("ABORT: edit id %d slot %d is held by guid %08X (re-apply build_aowx_decor_hss.py with its SHIFT first)"
                 % (EDIT_ID, taken[0]["gridpos"] or 0, taken[0]["resid"]))
    want, changed = planned(d, [i for i in infos if i["resid"] not in GUIDS], open(xp, "rb").read())
    if mine and len(mine) != len(PLAN):
        sys.exit("ABORT: only %d of the %d records are present" % (len(mine), len(PLAN)))
    stale = [i["resid"] for i in mine if d[i["start"]:i["end"]] != want[i["resid"]]]
    state = "ABSENT" if not mine else "INSTALLED" if not stale else "INSTALLED, %d differ from their sources" % len(stale)
    print("  %d records (%d AoWx's, %d clones of Ziggurat's), %d bytes; %d guard-list unit ids translated"
          % (len(want), sum(p[2] is None for p in PLAN), sum(p[2] is not None for p in PLAN),
             sum(map(len, want.values())), changed))
    print("  state: %s (%d children)" % (state, len(infos)))
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return 0
    if a.apply and mine:
        print("\nalready installed -- nothing to do"); return 0
    if a.undo and not mine:
        print("\nalready absent -- nothing to do"); return 0
    if a.apply:
        new = [("aowx", want[p[0]], None, None, p[0]) for p in PLAN]
        out, _growth = ba.rebuild(d, h, infos, new)
        out = hss_crc.fix(out)
        after = ba.verify(d, out, len(PLAN))
        got = {i["resid"]: out[i["start"]:i["end"]] for i in after if i["resid"] in GUIDS}
        assert got == want, "the written records differ from the plan"
    else:
        top = sorted(i["cid"] for i in infos)[-len(PLAN):]
        if sorted(i["cid"] for i in mine) != top:
            sys.exit("ABORT: these records are not the last children -- undo the later script first")
        out, _growth = ba.rebuild(d, h, [i for i in infos if i["resid"] not in GUIDS], [])
        out = hss_crc.fix(out)
        assert hss_crc.verify(out)
        old_i = {i["cid"]: d[i["start"]:i["end"]] for i in infos if i["resid"] not in GUIDS}
        new_i = {i["cid"]: out[i["start"]:i["end"]] for i in ba.Hss(out).all_info()}
        assert old_i == new_i, "a child other than these changed"
    write(out)
    print("\n%s (%d -> %d bytes, %d children)" % ("APPLIED" if a.apply else "UNDONE", len(d), len(out),
                                                 len(ba.Hss(out).all_info())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
