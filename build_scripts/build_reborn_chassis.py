#!/usr/bin/env python3
r"""
build_reborn_chassis.py -- the Reborn Dragon chassis records the Reborn Dragon spell moves a hero
onto (build_reborn_dragon.py).  HERORES.PFS only.  Owner's design 2026-11-03.

    python build_scripts/build_reborn_chassis.py            dry run + state
    python build_scripts/build_reborn_chassis.py --apply     write / re-sync the clones
    python build_scripts/build_reborn_chassis.py --undo      remove them

THE TEMPLATE IS RECORD 56, "Reborn Dragon" -- the owner's, edited in AoWzEd.  It carries the stats
(ATK 10 DEF 10 DAM 10 HP 35 MV 32 RES 10), the Dragon Golem sprite (gfx 7) and portrait (face 398),
and Flying 0x01, Witchfire 0x1E (engine name Flame Throwing) and Monster 0x3F (engine name Dragon).
Re-tune it in the editor, then re-run --apply: the dry run says DIFFERS for every clone 56 no longer
matches.

ONE CLONE PER SOURCE CHASSIS, ids 57-82.  A source is every HERORES record
that is not a leader chassis (tag 0x0C != 2), not 56 and not a clone: the 12 mounted, the 12
infantry, Mind Vessel and Dragon Golem -- 26.  Each clone is record 56 with, from its source:
    tag 0x0B race          so GetRace (read live off the chassis, and inlined by
                           build_heroskill_race.py's offer gate) still gives the hero's race
    tag 0x0D alignment     only read when the race has no race resource (THero.GetAlignment uses
                           the hero's own +0x68 race byte, which the spell leaves alone)
    tag 0x1D abilities     the source's set, levels included, minus Walking 0x00, plus record 56's
                           three.  The source's abilities stay on the CHASSIS so they stay free:
                           THero.UsedSkillPoints credits only what the current chassis owns, and the
                           level-up dialog lets a player strip anything the chassis does not own
                           for a refund (RemoveAbilityClick @0x4165B8, ClearBtnClick @0x4173E8).
Mounted and infantry heroes of one race carry different sets (infantry: True Seeing and Spell
Casting II, no Strike or Vision), hence 26 and not 12.

THE TEditResource FIELDS (Engine.TEResource.ReadWrite @EngineP 0x5551B064) -- per clone:
    tag 1 [res+0x0C] guid       fresh, FNV-1a("Ziggurat Reborn Dragon <id>"), checked unique
    tag 2 [res+0x10] edit id    record 56's (0x18, every hero chassis's)
    tag 3 [res+0x14] grid slot  = the clone's id.  ⚠⚠ Never the donor's: the editor's
                                TECustomResourceGrid.SetResource @EngineP 0x5551FBB8 DESTROYS
                                whatever already holds the slot (build_hss_addresource.py).
Name: record 56's, "Reborn Dragon", for all 26.

THE SPLICE is build_embrittle_pfs.py's (sorted insert, wide index entry, CRC repaired, every other
record proved byte-identical).  The clones sort after 56 and land at the end.  Saves store a
hero's chassis as its ID ([hero+0x44], THero tag 0x08): THeroResourceList is sparse, indexed by
record id with nil gaps (measured live 2026-11-03, see build_reborn_dragon.py), so an existing
record's id must never change.  AoWzEd loads HERORES.PFS when it opens the
mapset and writes it back on save (TAoWHSSet.ReadWrite @0x5574C528), so the clones survive editor
saves.

Couplings:
  * build_reborn_dragon.py bakes the source-id -> clone-id table from plan() below;
    after --apply here, re-run it (its dry run reports DRIFT).  Undo it before --undo here.
  * build_hero_chassis_atkdam.py aborts on any record count but 38 (39 since the owner's 56), so
    it cannot re-scale 56 or the clones.  Teach it to skip ids >= 56 before re-running it.
  * build_ziggurat_manual.py reads fixed id blocks (0/18/36 + specials), so the clones are absent
    from the manual by construction.
"""
import importlib.util, os, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_emb", os.path.join(HERE, "build_embrittle_pfs.py"))
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
from aowepack_patch import kill_aow                          # noqa: E402

HERORES = os.path.join(E.GAME, "Release", "HERORES.PFS")
TEMPLATE = 56
FIRST = 57
WALKING = 0x00
ADD = (0x01, 0x1E, 0x3F)            # Flying, Witchfire (Flame Throwing), Monster (Dragon)
LEADER_TYPE = 2
TAG_GUID, TAG_EDIT, TAG_SLOT = 1, 2, 3
TAG_RACE, TAG_TYPE, TAG_ALIGN, TAG_ABIL, TAG_NAME = 0x0B, 0x0C, 0x0D, 0x1D, 0x0A
AB_COUNT, AB_SET = 2, 3


def fields(body):
    """A HERORES body is a 4-byte class id, then the tagged directory."""
    ent, dsz = E.T.body_dir(body[4:])
    return body[:4], dict(E.T.slice_fields(body[4:], ent, dsz))


def unfields(cid, f):
    return cid + E.reserialise(f)


def guid(rid):
    h = 0x811C9DC5
    for c in b"Ziggurat Reborn Dragon %d" % rid:
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h


def ability_blob(src_blob, tmpl_blob):
    """The source's ability owner without Walking and with the template's abilities added."""
    ent, dsz = E.T.body_dir(src_blob)
    f = dict(E.T.slice_fields(src_blob, ent, dsz))
    tent, tdsz = E.T.body_dir(tmpl_blob)
    tf = dict(E.T.slice_fields(tmpl_blob, tent, tdsz))
    assert not [t for t in tf if t >= 0x31], "record 56 now carries leveled abilities -- extend ability_blob()"
    count = struct.unpack("<I", f[AB_COUNT])[0]
    need = max(ADD) + 1
    if count < need:
        count = need
    bs = bytearray(f[AB_SET]) + bytes(max(0, (count + 7) // 8 - len(f[AB_SET])))
    want = set(i * 8 + b for i, byte in enumerate(tf[AB_SET]) for b in range(8) if byte & (1 << b))
    assert want == set(ADD), "record 56's abilities are %s, expected %s" % (sorted(want), list(ADD))
    bs[WALKING // 8] &= ~(1 << (WALKING % 8)) & 0xFF
    for a in ADD:
        bs[a // 8] |= 1 << (a % 8)
    f[AB_COUNT] = struct.pack("<I", count)
    f[AB_SET] = bytes(bs)
    assert WALKING + 0x32 not in f, "Walking carries a data record -- not expected"
    return E.reserialise(f)


def plan(d=None):
    """[(source position, source id, clone id)] and {id: position} for the file as it stands."""
    d = d if d is not None else E.read(HERORES)
    base, _ent, _ws, span = E.records(d)
    ids = sorted(span)
    pos = {rid: k for k, rid in enumerate(ids)}
    if TEMPLATE not in span:
        sys.exit("ABORT: HERORES.PFS has no record %d (the owner's Reborn Dragon template)" % TEMPLATE)
    out = []
    for rid in ids:
        if rid >= TEMPLATE:
            continue
        _cid, f = fields(E.body_of(d, base, span, rid))
        if f.get(TAG_TYPE, b"\x00")[:1] == bytes([LEADER_TYPE]):
            continue
        out.append((pos[rid], rid, FIRST + len(out)))
    return out, pos


def build_clone(d, src_id, clone_id):
    base, _ent, _ws, span = E.records(d)
    cid, t = fields(E.body_of(d, base, span, TEMPLATE))
    _scid, s = fields(E.body_of(d, base, span, src_id))
    f = dict(t)
    f[TAG_GUID] = struct.pack("<I", guid(clone_id))
    f[TAG_SLOT] = struct.pack("<I", clone_id)
    f[TAG_RACE] = s.get(TAG_RACE, b"\x00")
    if TAG_ALIGN in s:
        f[TAG_ALIGN] = s[TAG_ALIGN]
    else:
        f.pop(TAG_ALIGN, None)
    f[TAG_ABIL] = ability_blob(s[TAG_ABIL], t[TAG_ABIL])
    return unfields(cid, f)


def checks(d, rows):
    base, _ent, _ws, span = E.records(d)
    mine = {c for _p, _s, c in rows}
    guids, slots = {}, {}
    for rid in span:
        _cid, f = fields(E.body_of(d, base, span, rid))
        if rid in mine:
            continue
        if TAG_GUID in f:
            guids[struct.unpack("<I", f[TAG_GUID])[0]] = rid
        slots[(f.get(TAG_EDIT), f.get(TAG_SLOT, b"\0\0\0\0"))] = rid
    _cid, t = fields(E.body_of(d, base, span, TEMPLATE))
    for _p, _s, c in rows:
        if guid(c) in guids:
            sys.exit("ABORT: guid %08X for clone %d is record %d's" % (guid(c), c, guids[guid(c)]))
        if (t.get(TAG_EDIT), struct.pack("<I", c)) in slots:
            sys.exit("ABORT: grid slot %d is taken by record %d" % (c, slots[(t.get(TAG_EDIT), struct.pack("<I", c))]))
    strays = [rid for rid in span if rid > TEMPLATE and rid not in mine]
    if strays:
        sys.exit("ABORT: records %s sit above 56 and are not clones -- refusing to touch the range" % strays)


def describe(d, clone_id):
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    base, _ent, _ws, span = E.records(d)
    _cid, f = fields(E.body_of(d, base, span, clone_id))
    ab = f[TAG_ABIL]
    ent, dsz = E.T.body_dir(ab)
    af = dict(E.T.slice_fields(ab, ent, dsz))
    n = ability_names.names()
    ids = [i * 8 + b for i, byte in enumerate(af[AB_SET]) for b in range(8) if byte & (1 << b)]
    return "race %s align %s  %s" % (f[TAG_RACE][0], f.get(TAG_ALIGN, b"?")[0],
                                     ", ".join(n.get(i, hex(i)) for i in ids))


def main():
    apply_, undo = "--apply" in sys.argv, "--undo" in sys.argv
    d = E.read(HERORES)
    print("build_reborn_chassis -- %s" % HERORES)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: HERORES.PFS CRC residue already wrong")
    rows, pos = plan(d)
    if len(rows) != 26:
        sys.exit("ABORT: %d source chassis, expected 26 -- HERORES.PFS changed shape" % len(rows))
    checks(d, rows)
    base, _ent, _ws, span = E.records(d)
    out = bytearray(d)
    todo = 0
    for p, s, c in rows:
        want = build_clone(d, s, c)
        have = E.body_of(d, base, span, c) if c in span else None
        st = "absent" if have is None else "present, matches" if have == want else "PRESENT, DIFFERS"
        print("  clone %d <- record %2d: %s" % (c, s, st))
        if undo and have is not None:
            out = E.remove(out, c)
            todo += 1
        elif apply_ and have != want:
            if have is not None:
                out = E.remove(out, c)
            out = E.insert(out, c, s, lambda _donor, _d=d, _s=s, _c=c: build_clone(_d, _s, _c))[0]
            todo += 1
    if apply_ or not undo:
        print("  e.g. clone 61 (Elf mounted): %s" % describe(out if apply_ and todo else d, 61)
              if 61 in E.records(out if apply_ and todo else d)[3] else "  (clones not written yet)")
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply to write, --undo to remove)")
        return
    if not todo:
        print("\nnothing to do")
        return
    E.fix_crc(out)
    ob, _oe, _ow, osp = E.records(d)
    nb, _ne, _nw, nsp = E.records(out)
    for rid in sorted(set(osp) & set(nsp)):
        if rid < FIRST and E.body_of(d, ob, osp, rid) != E.body_of(out, nb, nsp, rid):
            sys.exit("ABORT: record %d changed -- nothing written" % rid)
    npos = {rid: k for k, rid in enumerate(sorted(nsp))}
    assert all(npos[rid] == pos[rid] for rid in osp if rid < FIRST), "an existing record moved"
    kill_aow()
    open(HERORES, "wb").write(out)
    print("\n%s %d record(s); %d -> %d B, CRC repaired" % ("REMOVED" if undo else "WROTE", todo, len(d), len(out)))


if __name__ == "__main__":
    main()
