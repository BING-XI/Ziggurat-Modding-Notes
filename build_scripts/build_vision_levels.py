#!/usr/bin/env python3
r"""
build_vision_levels.py -- unit types' Vision (0x40) levels re-graded for the nine-level, +1-sight
ability (build_vision9.py), and a heroic scout option carrying Vision for ten mundane scouts.
Data only: Ziggurat/Release/Unitres.pfs.  Owner's rulings 2026-11-05.

    python build_scripts/build_vision_levels.py              dry run + state
    python build_scripts/build_vision_levels.py --apply
    python build_scripts/build_vision_levels.py --undo [--apply]

RULES (sight = 3 + level; level IX is the cap)
  Mundane vision -- height, a mount, a mast, a scout's job -- is the same at every rank.  Cavalry
  runs II..IV.
  Magical vision rises one level per medal.  Its heroic step was the Always set (tag 0x36) that
  build_heroic_progressions.py derived, Gold + 1, from 2026-10-20 until the owner ruled that set
  out (2026-12-15: build_heroic_always_off.py took the sets off the data, and this script no
  longer derives or touches one; the "Always ..." notes below are that period's).  Priests,
  clerics and shamans are three different kinds of holy man: only the clerics carry the ladder.
  A mundane scout may gain Vision through a heroic option: the scout option, Vision three levels
  above the base, ATK +1, MV +4 (the shape of the owner's Lancer option 1, whose Vision is VIII
  over a base of IV).

LEVELS (from -> to; "-" = no Vision on that owner)
    rec  unit                       base     copper  silver  gold     other
      2  Human Lancer               III->IV                           option 1 VI->VIII
      6  Human Cavalier             I->II
     20  Azrac Rider                II->III
     29  Azrac Chariot              I->III
     30  Azrac Howdah               -->III
     38  Frostling Wolf Rider       I->II
     44  Frostling Nordic Glow      II->I
     47  Frostling Sherpa           -->II            I->-    II->-    Always Vision III removed
     56  Lizardman Frog Rider                                 I->-     (repeated the base level)
     74  Elven Dragoon              II->III
     76  Fairy                      -->I
     78  Elf Ranger                 -->II
     83  Ent                        -->II
     92  Halfling Pony Rider        I->II
     95  Halfling Eagle Rider       VI->VII
     97  Leprechaun                 II       -->III  -->IV   -->V     Always gains Vision VI
     98  Centaur                    II->III
     99  Halfling Cockatrice Hussar I->II
    101  Leshy                      III      -->IV   -->V    -->VI    Always gains Vision VII
    110  Dwarf Boar Rider           I->II
    114  Dwarven Balloon            IV->VII
    128  Highman Paladin            II->III
    131  Titan                      I->III
    136  Highman Chariot            I->III
    146  Dark Elf Mounted Sergeant  II->IV
    149  Dark Elf Executioner       I->II
    164  Orc Heavy Cavalry          I->II
    168  Doom Bat                   -->I
    182  Goblin Wolf Rider          I->II
    200  Undead Knight              II->III
    234  Great Eagle                III->VII
    258  Dragon Ship                II->IV
    259  Cog                        I->III
    260  Galley                     III->V
    261  Carrack                    IV->VI

SCOUT OPTIONS (Vision, ATK +1, MV +4)
    slot 3: Elven Dragoon VI, Frostling Wolf Rider V, Halfling Pony Rider V, Dwarf Boar Rider V,
            Dark Elf Mounted Sergeant VII, Wolf V, Kobold V, Elf Ranger V
    slot 2: Centaur VI, Goblin Wolf Rider V (build_heroic_options.py's PENDING holds their slot 3)
  The drafts build_heroic_options.py held for those slots are deleted there, so it never writes
  them.  A type with one option gets it outright on turning heroic (build_heroicchoice.py), until
  more are authored.

ENCODING
  A level change rewrites the one level byte of the owner's TMultiLevelAbilityData record (ClassID
  0x00022001, tag 0x0A the level, tag 0x0B the id as a word, under tag 0x72 = 0x32 + id).  An added
  Vision sets bit 0x40 (tag 2, the set size in bits, grows to 0x41 where smaller; tag 3 with it),
  appends 0x40 to the tag 0x31 id list (creating it after tag 3 if absent) and appends the record;
  a removed one clears all three, dropping a list left empty.  The scout options are written by
  build_heroic_options.py's encoder and heroic_record(), in the editor's order.
  (Until 2026-12-15 the Always sets of the Leshy, Leprechaun and Sherpa were build_heroic_
  progressions.py's own result before and after each run of this script.)

Whole-file writer as build_thaumaturgy_holders.py: the index and every record directory are
re-derived each run, the unmodified file must rebuild byte for byte, and only the planned records
move.  --undo: an owner whose ability set changed and is still exactly this script's output gets
its original bytes back (embedded below); one re-saved since (AoWzEd rewrites the file whole) is
reverted in place, which leaves its set size at 0x41.  Level-only owners get the old level byte
back.  A scout option is emptied only while it still equals this script's.

Units already on a map keep the abilities they were created with: a Unitres edit reaches new games,
newly built units and units that rank up.
"""
import argparse, os, struct, sys
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import pfs, ability_names                                               # noqa: E402
import heroicchoice as G                                                # noqa: E402
import build_heroic_options as HO                                       # noqa: E402
from build_heroic_spellcasting import TARGET, decode_dir, encode_dir, split, join  # noqa: E402
from aowepack_patch import kill_aow                                     # noqa: E402

VIS = 0x40
REC_TAG = VIS + 0x32
MULTI = 0x00022001
TAG_SIZE, TAG_BITS, TAG_LIST = 2, 3, 0x31
BASE, COPPER, SILVER, GOLD, OPT1 = 0x19, 0x20, 0x1E, 0x1F, 0x21
OWNER_NAME = {BASE: "base", COPPER: "copper", SILVER: "silver", GOLD: "gold", OPT1: "option 1"}
CAP = 9

# rid: (unit name, {owner tag: (from level, to level)}); None = no Vision on that owner
LEVELS = {
    2: ("Human Lancer", {BASE: (3, 4), OPT1: (6, 8)}),
    6: ("Human Cavalier", {BASE: (1, 2)}),
    20: ("Azrac Rider", {BASE: (2, 3)}),
    29: ("Azrac Chariot", {BASE: (1, 3)}),
    30: ("Azrac Howdah", {BASE: (None, 3)}),
    38: ("Frostling Wolf Rider", {BASE: (1, 2)}),
    44: ("Frostling Nordic Glow", {BASE: (2, 1)}),
    47: ("Frostling Sherpa", {BASE: (None, 2), SILVER: (1, None), GOLD: (2, None)}),
    56: ("Lizardman Frog Rider", {GOLD: (1, None)}),
    74: ("Elven Dragoon", {BASE: (2, 3)}),
    76: ("Fairy", {BASE: (None, 1)}),
    78: ("Elf Ranger", {BASE: (None, 2)}),
    83: ("Ent", {BASE: (None, 2)}),
    92: ("Halfling Pony Rider", {BASE: (1, 2)}),
    95: ("Halfling Eagle Rider", {BASE: (6, 7)}),
    97: ("Leprechaun", {COPPER: (None, 3), SILVER: (None, 4), GOLD: (None, 5)}),
    98: ("Centaur", {BASE: (2, 3)}),
    99: ("Halfling Cockatrice Hussar", {BASE: (1, 2)}),
    101: ("Leshy", {COPPER: (None, 4), SILVER: (None, 5), GOLD: (None, 6)}),
    110: ("Dwarf Boar Rider", {BASE: (1, 2)}),
    114: ("Dwarven Balloon", {BASE: (4, 7)}),
    128: ("Highman Paladin", {BASE: (2, 3)}),
    131: ("Titan", {BASE: (1, 3)}),
    136: ("Highman Chariot", {BASE: (1, 3)}),
    146: ("Dark Elf Mounted Sergeant", {BASE: (2, 4)}),
    149: ("Dark Elf Executioner", {BASE: (1, 2)}),
    164: ("Orc Heavy Cavalry", {BASE: (1, 2)}),
    168: ("Doom Bat", {BASE: (None, 1)}),
    182: ("Goblin Wolf Rider", {BASE: (1, 2)}),
    200: ("Undead Knight", {BASE: (2, 3)}),
    234: ("Great Eagle", {BASE: (3, 7)}),
    258: ("Dragon Ship", {BASE: (2, 4)}),
    259: ("Cog", {BASE: (1, 3)}),
    260: ("Galley", {BASE: (3, 5)}),
    261: ("Carrack", {BASE: (4, 6)}),
}

# rid: (unit name, option slot 1..3, Vision level); every scout option is ATK +1, MV +4
SCOUT = {
    74: ("Elven Dragoon", 3, 6),
    38: ("Frostling Wolf Rider", 3, 5),
    92: ("Halfling Pony Rider", 3, 5),
    110: ("Dwarf Boar Rider", 3, 5),
    146: ("Dark Elf Mounted Sergeant", 3, 7),
    237: ("Wolf", 3, 5),
    167: ("Kobold", 3, 5),
    78: ("Elf Ranger", 3, 5),
    98: ("Centaur", 2, 6),
    182: ("Goblin Wolf Rider", 2, 5),
}
SCOUT_DELTAS = {HO.STAT["Attack"]: 1, HO.STAT["Moves"]: 4}
SCOUT_ABOVE = 3

# (rid, owner tag): the owner's bytes as of 2026-11-05, before this script -- every owner whose
# ability SET changes (Vision added or removed); level-only owners need none
ORIG = {k: bytes.fromhex(v) for k, v in {
    (30, 0x19): "020200030476000000010060000000000000000000000020",
    (47, 0x19): "02020003048e000000310020001000000000100000000000000020",
    (47, 0x1E): "04020003043117722392000000000020000000000001000000000008000008020000000001000000400000000120"
                "0200020a000b01014000",
    (47, 0x1F): "0402000304311672228e000000000000000000000001000000000004000000000000000100000040000000012002"
                "00020a000b01024000",
    (56, 0x1F): "05020003043117722752339100000000002000010000000100000000001000000001000000000200000040000000"
                "2000000001200200020a000b0101400001200200020a000b01032000",
    (76, 0x19): "0202000304b70000000a00280000030000082000000000080000000200000000",
    (78, 0x19): "040200030431175223920000003d006000110000000008000000000b000000020000000001000000200000000120"
                "0200020a000b01012000",
    (83, 0x19): "0202000304b40000000900200100000080080200000000000000000200000008",
    (97, 0x1E): "0502000304310c521c6e283d00000000000000010000100000000002000000200000003c00000001200200020a00"
                "0b01022000cd020200020a000b0002",
    (97, 0x1F): "0502000304311652266e328d0000000000000001000010000000000000000000000000000002000000200000003c"
                "00000001200200020a000b01032000cd020200020a000b0003",
    (97, 0x20): "04020003043109521521000000000000000100000000010000002000000001200200020a000b01012000",
    (101, 0x1E): "04020003043110521c5b00000000000000010000000000000000000000010000002000000001200200020a000b01"
                 "032000",
    (101, 0x1F): "0402000304310b5217380000000000000001000000000000010000002000000001200200020a000b01042000",
    (101, 0x20): "04020003043109521521000000000000000100000000010000002000000001200200020a000b01022000",
    (168, 0x19): "0202000304b40000001204220080020880000000000000400000080200000008",
}.items()}


INPLACE = set()                                  # (rid, tag) of ORIG owners re-saved since, edited in place


def roman(n):
    return "-" if n is None else ability_names.roman(n)


def level_record(level):
    return encode_dir(struct.pack("<I", MULTI), [(0x0A, bytes([level])), (0x0B, struct.pack("<H", VIS))])


def _fields(owner):
    pre, fields = decode_dir(owner, top=False)
    if encode_dir(pre, fields) != owner:
        raise SystemExit("[ERR] an owner directory does not rebuild byte for byte")
    F = dict(fields)
    size = struct.unpack("<I", F[TAG_SIZE])[0]
    if len(F[TAG_BITS]) != (size + 7) // 8:
        raise SystemExit(f"[ERR] owner size {size} does not match its {len(F[TAG_BITS])}-byte set")
    return pre, fields, F, size


def _ids(lst):
    zero, n = struct.unpack_from("<II", lst)
    assert zero == 0 and len(lst) == 8 + 4 * n, "tag 0x31 is not (0, count, ids)"
    return list(struct.unpack_from("<%dI" % n, lst, 8))


def _list(ids):
    return struct.pack("<II", 0, len(ids)) + b"".join(struct.pack("<I", i) for i in ids)


def level_of(owner):
    """-> the owner's Vision level, None if it has no Vision; SystemExit if bit, list and record
    disagree or the record is not the standard shape."""
    if owner in (None, b"\0"):
        return None
    _p, _f, F, size = _fields(owner)
    bit = bool(size > VIS and F[TAG_BITS][VIS >> 3] >> (VIS & 7) & 1)
    listed = TAG_LIST in F and VIS in _ids(F[TAG_LIST])
    rec = F.get(REC_TAG)
    if not bit and not listed and rec is None:
        return None
    if bit and listed and rec is not None:
        lv = pfs.parse_dir(rec, top=True).get(0x0A, b"\0")[0]
        if rec == level_record(lv):
            return lv
    raise SystemExit(f"[ERR] an owner's Vision bit ({bit}), list entry ({listed}) and record "
                     f"({rec.hex() if rec else None}) disagree")


def with_level(owner, level):
    pre, fields, F, _size = _fields(owner)
    return encode_dir(pre, [(t, level_record(level) if t == REC_TAG else b) for t, b in fields])


def with_vision(owner, level):
    pre, fields, F, size = _fields(owner)
    assert REC_TAG not in F and VIS not in _ids(F.get(TAG_LIST, _list([]))), "Vision already there"
    size = max(size, VIS + 1)
    bits = bytearray(F[TAG_BITS]) + bytes((size + 7) // 8 - len(F[TAG_BITS]))
    bits[VIS >> 3] |= 1 << (VIS & 7)
    lst = _list(_ids(F[TAG_LIST]) + [VIS]) if TAG_LIST in F else _list([VIS])
    new = {TAG_SIZE: struct.pack("<I", size), TAG_BITS: bytes(bits), TAG_LIST: lst}
    out = [(t, new.get(t, b)) for t, b in fields]
    if TAG_LIST not in F:
        k = [t for t, _b in out].index(TAG_BITS) + 1
        out.insert(k, (TAG_LIST, lst))
    return encode_dir(pre, out + [(REC_TAG, level_record(level))])


def without_vision(owner):
    pre, fields, F, size = _fields(owner)
    bits = bytearray(F[TAG_BITS])
    if size > VIS:
        bits[VIS >> 3] &= ~(1 << (VIS & 7)) & 0xFF
    out = []
    for t, b in fields:
        if t == REC_TAG:
            continue
        if t == TAG_BITS:
            b = bytes(bits)
        if t == TAG_LIST:
            ids = [i for i in _ids(b) if i != VIS]
            if not ids:
                continue
            b = _list(ids)
        out.append((t, b))
    return encode_dir(pre, out)


def transform(owner, src, dst):
    if src is None:
        return with_vision(owner, dst)
    if dst is None:
        return without_vision(owner)
    return with_level(owner, dst)


def plan(rid, body, undo, caps):
    name, owners = LEVELS.get(rid, (SCOUT.get(rid, ("?",))[0], {}))
    prefix, fields = decode_dir(body, top=True)
    if encode_dir(prefix, fields) != body:
        raise SystemExit(f"[ERR] record {rid} does not rebuild byte for byte")
    got = pfs.name_of(pfs.parse_dir(body, top=True), "unitres.pfs").strip()
    if got != name:
        raise SystemExit(f"[ERR] record {rid} is {got!r}, not {name!r}")
    F = dict(fields)
    who = f"{rid:4d} {name:<27}"
    newF, notes = dict(F), []

    for tag, (frm, to) in owners.items():
        cur = F.get(tag)
        src, dst = (to, frm) if undo else (frm, to)
        lv = level_of(cur)
        label = OWNER_NAME[tag]
        if lv == dst:
            notes.append(f"{label} {roman(dst)}")
            continue
        if lv != src:
            return "error", None, f"{who} {label} holds Vision {roman(lv)}: neither {roman(frm)} nor {roman(to)}"
        orig = ORIG.get((rid, tag))
        if orig is not None and cur == (transform(orig, frm, to) if undo else orig):
            newF[tag] = orig if undo else transform(orig, frm, to)
        else:
            newF[tag] = transform(cur, src, dst)
            if orig is not None:
                INPLACE.add((rid, tag))
                notes.append(f"{label} re-saved since, in place")
        notes.append(f"{label} {roman(src)} -> {roman(dst)}")

    if rid in SCOUT:
        _n, slot, level = SCOUT[rid]
        k = slot - 1
        owner = HO.owner_bytes([(VIS, level)])
        frm_to = owners.get(BASE)
        base = frm_to[1] if frm_to else level_of(F.get(BASE))
        if level != (base or 0) + SCOUT_ABOVE or level > CAP:
            raise SystemExit(f"[ERR] {name}: scout Vision {level} vs base {base}")
        installed, empty = HO.slot_is(newF, k, owner, SCOUT_DELTAS), HO.slot_empty(newF, k)
        if installed and undo:
            newF[G.OWNER_TAGS[k]] = b"\0"
            for i in range(G.NSTATS):
                newF.pop(G.stat_tag(k, i), None)
            notes.append(f"option {slot} emptied")
        elif installed:
            notes.append(f"option {slot} Vision {roman(level)}")
        elif empty and undo:
            notes.append(f"option {slot} empty")
        elif empty:
            held = HO.held(newF).get(VIS, 0)
            if held >= level:
                raise SystemExit(f"[ERR] {name}: scout Vision {level} is not above held {held}")
            newF[G.OWNER_TAGS[k]] = owner
            for i in range(G.NSTATS):
                newF.pop(G.stat_tag(k, i), None)
                if SCOUT_DELTAS.get(i):
                    newF[G.stat_tag(k, i)] = struct.pack("<b", SCOUT_DELTAS[i])
            notes.append(f"option {slot} -> Vision {roman(level)}, ATK +1, MV +4")
        elif undo:
            notes.append(f"option {slot} authored since, not touched")
        else:
            return "error", None, f"{who} option {slot} holds something else: not touched"

    if newF == F:
        return "same", None, f"{who} " + "; ".join(notes)
    if newF.keys() == F.keys():
        nb = encode_dir(prefix, [(t, newF[t]) for t, _b in fields])
    else:
        nb = HO.heroic_record(prefix, fields, newF, rid)
    return "ok", nb, f"{who} " + "; ".join(notes)


def run(d, undo, caps, quiet=False):
    base, ent, bodies = split(d)
    if join(d, base, ent, bodies) != d:
        raise SystemExit("[ERR] the unmodified file does not rebuild byte for byte")
    want = LEVELS.keys() | SCOUT.keys()
    out, changed, ok = list(bodies), {}, True
    for k, ((rid, *_), body) in enumerate(zip(ent, bodies)):
        if rid not in want:
            continue
        status, new, line = plan(rid, body, undo, caps)
        if not quiet:
            print(f"[{status:<6}] {line}")
        ok &= status != "error"
        if new is not None:
            out[k] = new
            changed[rid] = new
    if {e[0] for e in ent} & want != want:
        raise SystemExit(f"[ERR] records missing: {sorted(want - {e[0] for e in ent})}")
    return ok, changed, join(d, base, ent, out)


def readback(d, undo):
    """SystemExit unless every planned owner and scout slot reads its target state."""
    _b, ent, bodies = split(d)
    for (rid, *_), body in zip(ent, bodies):
        F = dict(decode_dir(body, top=True)[1])
        for tag, (frm, to) in LEVELS.get(rid, ("", {}))[1].items():
            if level_of(F.get(tag)) != (frm if undo else to):
                raise SystemExit(f"[ERR] record {rid} owner {tag:#x} reads back wrong")
        for tag, _l in pfs.UNIT_OWNERS:
            if F.get(tag) not in (None, b"\0"):
                pfs.abilities_of(pfs.parse_dir(F[tag], top=False))
        if rid in SCOUT:
            _n, slot, level = SCOUT[rid]
            if HO.slot_is(F, slot - 1, HO.owner_bytes([(VIS, level)]), SCOUT_DELTAS) == undo:
                raise SystemExit(f"[ERR] record {rid} option {slot} reads back wrong")


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="write Unitres.pfs (default: dry run)")
    ap.add_argument("--undo", action="store_true", help="restore the Vision levels and options as found")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(GAME, "AoWzEd.exe")):
        raise SystemExit(f"[ERR] {GAME} is not the Ziggurat folder")
    caps = ability_names.levels()
    if caps.get(VIS) != CAP:
        raise SystemExit(f"[ERR] the live DLL caps Vision at {caps.get(VIS)}, not {CAP} -- "
                         "apply build_vision9.py first")
    assert level_record(3) == bytes.fromhex("01200200020a000b01034000")
    for (rid, tag), orig in ORIG.items():
        frm, to = LEVELS[rid][1][tag]
        assert level_of(orig) == frm and level_of(transform(orig, frm, to)) == to, (rid, tag)
    assert all(lv <= CAP for _n, o in LEVELS.values() for p in o.values() for lv in p if lv)
    assert all(LEVELS[r][0] == n for r, (n, _s, _l) in SCOUT.items() if r in LEVELS)

    d = open(TARGET, "rb").read()
    ok, changed, out = run(d, a.undo, caps)
    exact = not INPLACE
    if not ok:
        raise SystemExit(1)
    if not changed:
        print("[i     ] nothing to do -- already in the target state")
        return
    _, ent0, before = split(d)
    _, ent1, after = split(out)
    assert [e[0] for e in ent0] == [e[0] for e in ent1]
    for (rid, *_), b0, b1 in zip(ent0, before, after):
        assert b1 == changed.get(rid, b0), f"record {rid} is not what was planned"
    readback(out, a.undo)
    ok2, again, _ = run(out, a.undo, caps, quiet=True)
    assert ok2 and not again, "a second pass would change the file again"
    ok3, _back, restored = run(out, not a.undo, caps, quiet=True)
    assert ok3, "the reverse pass fails"
    readback(restored, not a.undo)
    if exact:
        assert restored == d, "the reverse pass does not restore the file byte for byte"
    print(f"[i     ] {len(changed)} unit types, file {len(d)} -> {len(out)} B; the reverse pass "
          + ("restores it byte for byte" if exact else "reads back right (owners re-saved since, "
             "so not byte for byte)"))
    if a.apply:
        kill_aow()
        tmp = TARGET + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(out)
        os.replace(tmp, TARGET)
        print(f"[i     ] wrote {TARGET}")
    else:
        print("[i     ] dry run -- re-run with --apply to write")


if __name__ == "__main__":
    main()
