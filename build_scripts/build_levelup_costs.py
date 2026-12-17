#!/usr/bin/env python3
r"""
build_levelup_costs.py -- hero level-up prices of single-level abilities, `Release/Ability.pfs` tag 6.

    Charge (0x6F, record 121)   4 -> 6   (user, 2026-11-05: damage +5 -> +8, price raised in
                                          proportion, 4 x 8/5 = 6.4)

WHERE THE PRICE LIVES
  Single-level abilities inherit `TAbility.ExpandCost @0x5574E908` and `TAbility.GetSkillPoints
  @0x5574E958`, both `return [ability+0x14]`, which `TAbility.ReadWrite @0x5574F07C` fills from tag 6
  on every load (03-abilities-added.md, "Level-up cost"). The same number is what the level-up
  dialog charges, what `THero.UsedSkillPoints @0x55786CC8` bills a hero for owning the ability, and
  what the AI's item-loot valuation adds (`build_ai_itemloot.py`, live `ExpandCost`).
  ⚠ Multi-level abilities (Vision, Marksmanship, Leadership, Spell Casting, Dispel Magic) override
  `ExpandCost` in code; tag 6 is inert for them and this script refuses them.

WRITE
  Tag 6 is a u32, so the edit is length-preserving: no directory or index offset moves. The CRC
  residue is checked before and after, and the output is proved to differ from the input in the
  four price bytes and the four CRC bytes only. No snapshot; `--undo` writes the original price.

COUPLINGS
  * Card text: `build_pfs_typos.py` (record 121 tag 5). Damage: `build_buff_regrade.py`.
  * Ziggurat Manual: the Hero Offers tab reads tag 6 live; `manual_data.json` `lvlup` holds a
    hand-kept copy.
  * Existing heroes: `UsedSkillPoints` re-prices owned abilities at load, so a hero who bought
    Charge before the rise owes 2 points. `TPlayer.Validate @0x55751D5A` tests the balance with
    `je`, not `jle`, so a leader below 0 draws the unspent-points warning every turn. In
    `User/Ziggurat Heroes.ahl` that hero is Caspar the Pious (record 8, level 5, 0 left -> -2).
    HERO_FIXES refunds him (user, 2026-11-05): bought ATK 2 -> 1 (3 points), leaving 1 unspent.
    The script recomputes the balance of every hero that owns a re-priced ability, with
    build_heroskill_spend.py's model of `UsedSkillPoints`, and aborts if any ends below 0.
    `Ziggurat release/User/` is restaged by `mod_manifest.py --stage`, not patched here. Heroes in
    saves and scenarios are not checked.
  ⚠ build_heroskill_spend.py writes Caspar's ATK from its PLAN (clean 0, installed 2) without
    reading the current byte, so either of its directions silently drops this refund. While the
    price is 6 its plan check aborts first. Undo this script before running that one.
  * Two pools (build_hero_attrpool.py, 2026-12-16): the balance is the SKILL pool, level*10+10
    minus ability costs and the write-off; stats are billed to the attribute pool and no longer
    count.  build_library_attrpool.py re-spent the library from the refunded state (Caspar's ATK
    1 -> 3) and fingerprints the Charge price: while it is installed this script leaves the hero
    file alone, and --undo refuses.  Undo build_library_attrpool.py first.

    python build_scripts/build_levelup_costs.py            dry run + state
    python build_scripts/build_levelup_costs.py --apply
    python build_scripts/build_levelup_costs.py --undo     original prices, original stats
"""
import os, struct, sys, importlib.util
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_cu", os.path.join(HERE, "build_commandedundead_pfs.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
from aowepack_patch import kill_aow                              # noqa: E402
spec = importlib.util.spec_from_file_location("_hs", os.path.join(HERE, "build_heroskill_spend.py"))
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)

ABILS = C.ABILS
if not os.path.exists(os.path.join(os.path.dirname(os.path.dirname(ABILS)), "AoWz.exe")):
    sys.exit("ABORT: %s is not under the Ziggurat folder" % ABILS)
AHL = H.AHL
if os.path.dirname(os.path.dirname(AHL)) != os.path.dirname(os.path.dirname(ABILS)):
    sys.exit("ABORT: %s and %s are not in the same game folder" % (AHL, ABILS))

#        ability id  name       original  new
COSTS = [(0x6F,      "Charge",  4,        6)]

#             record  first name  tag              original  new
HERO_FIXES = [(8,     "Caspar",   (H.T_ATK, "ATK"), 2,        1)]

MULTI_LEVEL = {0x20, 0x2E, 0x34, 0x3C, 0x40}   # Marksmanship, Leadership, Spell Casting, Dispel, Vision


def locate(d, aid):
    """-> (file offset of the record's tag 6 u32, current price)."""
    base, _e, _w, span = C.records(d)
    rid = aid + 10
    if rid not in span:
        sys.exit("ABORT: Ability.pfs has no record %d (ability %#x)" % (rid, aid))
    body = C.body_of(d, base, span, rid)
    ent, dsz = C.T.body_dir(body)
    hits = [o for t, o, _w in ent if t == C.TAG_COST]
    if len(hits) != 1:
        sys.exit("ABORT: record %d has %d tag-6 entries" % (rid, len(hits)))
    if len(C.fields_of(body)[C.TAG_COST]) != 4:
        sys.exit("ABORT: record %d tag 6 is not a 4-byte price" % rid)
    off = base + span[rid][0] + dsz + hits[0]
    return off, struct.unpack_from("<I", d, off)[0]


def locate_hero(a, rid, first, tag):
    """-> (file offset of the hero's 1-byte stat field, current value)."""
    lib = H.Library(bytes(a))
    start = lib.header_len
    for r, body in lib.bodies:
        if r == rid:
            break
        start += len(body)
    else:
        sys.exit("ABORT: %s has no hero record %d" % (os.path.basename(AHL), rid))
    f = H.fields_of(body)
    if H.pfs.pstr(f.get(0x0A, b"")) != first:
        sys.exit("ABORT: hero record %d is not %s" % (rid, first))
    span = H.field_span(body, tag)
    if span is None or span[1] - span[0] != 1:
        sys.exit("ABORT: %s has no 1-byte tag 0x%02X" % (first, tag))
    return start + span[0], a[start + span[0]]


def balances(a, prices):
    """-> [(record, name, unspent)] for every hero owning a re-priced ability or in HERO_FIXES,
    at `prices` ({ability id: price})."""
    consts = H.Constants(open(H.DLL, "rb").read())
    gd = H.GameData()
    gd.ability_cost.update(prices)
    fixed = {rid for rid, *_r in HERO_FIXES}
    out = []
    for rid, body in H.Library(bytes(a)).bodies:
        f = H.fields_of(body)
        idx = struct.unpack_from("<I", f[H.T_CHASSIS], 0)[0] if H.T_CHASSIS in f else 0
        ch = gd.chassis[idx]
        bought = H.ability_ids(f) - H.ability_ids(ch["owner"])
        if rid not in fixed and not bought & set(prices):
            continue
        _stat, single, multi = H.hero_costs(f, ch, gd, consts)
        xp = struct.unpack_from("<I", f[H.T_XP], 0)[0] if H.T_XP in f else 0
        wo = struct.unpack_from("<I", f[H.T_WRITEOFF], 0)[0] if H.T_WRITEOFF in f else 0
        level = consts.experience_to_level(xp)
        name = (H.pfs.pstr(f.get(0x0A, b"")) + " " + H.pfs.pstr(f.get(0x0B, b""))).strip()
        out.append((rid, name, level * 10 + 10 - single - multi - wo))   # the skill pool
    return out


def only_touched(old, new, touched):
    return len(old) == len(new) and not any(
        x != y and i not in touched for i, (x, y) in enumerate(zip(old, new)))


def main():
    apply_, undo = "--apply" in sys.argv, "--undo" in sys.argv
    d = C.read(ABILS)
    if not C.crc_ok(d):
        sys.exit("ABORT: Ability.pfs CRC residue is wrong -- the file is already damaged")
    out = bytearray(d)
    touched, prices = set(), {}
    print("build_levelup_costs -- %s" % ABILS)
    for aid, name, orig, new in COSTS:
        if aid in MULTI_LEVEL:
            sys.exit("ABORT: %s is multi-level; its price is in code, not tag 6" % name)
        off, cur = locate(d, aid)
        if cur not in (orig, new):
            sys.exit("ABORT: %s price is %d -- neither the original %d nor the target %d"
                     % (name, cur, orig, new))
        print("  %-10s record %3d  price %2d  (original %d -> %d)%s"
              % (name, aid + 10, cur, orig, new, "   <-- at target" if cur == new else ""))
        prices[aid] = orig if undo else new
        struct.pack_into("<I", out, off, prices[aid])
        touched.update(range(off, off + 4))

    a = bytearray(open(AHL, "rb").read())
    aout, atouched = bytearray(a), set()
    print("\n%s" % AHL)
    spec = importlib.util.spec_from_file_location(
        "_la", os.path.join(HERE, "build_library_attrpool.py"))
    LA = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(LA)
    library_installed = LA.state_of(bytes(a), LA.edit(bytes(a), False)) == "installed"
    if library_installed:
        if undo:
            sys.exit("ABORT: build_library_attrpool.py is installed and fingerprints these prices; "
                     "undo it first")
        print("  hero fixes held by build_library_attrpool.py (installed) -- file left alone")
    for rid, first, (tag, stat), orig, new in ([] if library_installed else HERO_FIXES):
        off, cur = locate_hero(a, rid, first, tag)
        if cur not in (orig, new):
            sys.exit("ABORT: %s bought %s is %d -- neither the original %d nor the target %d"
                     % (first, stat, cur, orig, new))
        print("  %-10s record %3d  bought %s %d  (original %d -> %d)%s"
              % (first, rid, stat, cur, orig, new, "   <-- at target" if cur == new else ""))
        aout[off] = orig if undo else new
        atouched.add(off)
    print("\nunspent points %s:" % ("after --undo" if undo else "after --apply"))
    try:
        bal = balances(aout, prices)
    except (ValueError, KeyError, IndexError, struct.error) as exc:
        sys.exit("ABORT: cannot price the library -- %s" % exc)
    for rid, name, left in bal:
        print("  record %2d  %-26s %d" % (rid, name, left))
    if any(left < 0 for _r, _n, left in bal):
        sys.exit("ABORT: a hero would end over budget")

    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    if bytes(out) == bytes(d) and aout == a:
        print("\nnothing to do")
        return
    if bytes(out) != bytes(d):
        out = C.fix_crc(out)
        touched.update(range(len(out) - 4, len(out)))
        if not only_touched(d, out, touched):
            sys.exit("ABORT: a byte outside the prices and the CRC changed")
        C.independent_parse(out)
    if not only_touched(a, aout, atouched):
        sys.exit("ABORT: a byte outside the hero stats changed")
    H.Library(bytes(aout))
    kill_aow()
    if bytes(out) != bytes(d):
        open(ABILS, "wb").write(out)
    if aout != a:
        open(AHL, "wb").write(aout)
    print("\n%s -- CRC OK" % ("UNDONE" if undo else "APPLIED"))


if __name__ == "__main__":
    main()
