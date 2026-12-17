#!/usr/bin/env python3
r"""build_library_attrpool.py -- the hero library under two pools: levels lowered, the rest spent.

DATA EDIT ONLY: `User/Ziggurat Heroes.ahl`, and `Ziggurat release/User/Ziggurat Heroes.ahl` while it
is byte-identical to the target (as build_heroskill_spend.py).  Owner's ruling 2026-12-16: "Spend
library heroes' points, including reducing their level to clear most of the new excess."

WHY
    build_hero_attrpool.py split the one pool in two: skill points buy abilities, attribute points
    buy ATK/DEF/DAM/RES/HP/MV, each pool `level*10 + 10`.  A library hero that had spent its one
    budget now holds unspent points in both pools: what it had spent on stats comes back as skill
    points and what it had spent on abilities comes back as attribute points (904 skill and 1288
    attribute points over the 50 heroes).

THE RULE, per hero.  The model is build_heroskill_spend.py's UsedSkillPoints (hero_costs), split:
        skill = L*10 + 10 - ability cost - write-off (tag 0x27)
        attr  = L*10 + 10 - stat cost
    1. Level: L -= min(skill, attr) // 10, never below 1.  Tag 0x16 and tag 0x18 (XP: the new
       level's boundary, read from the live HeroExperienceTable).
    2. Attribute points: rounds of one point each in the order DEF, ATK, DAM, RES, HP, skipping a
       stat that is unaffordable or at its purchase cap, until no stat is affordable.  MV is not
       bought.  Prices and caps are read from the six setters (build_ai_levelup_split.read_stats).
    3. Skill points: repeatedly buy the affordable candidate with the highest weight, then the lower
       price, then the lower id.  Weight = build_ai_levelup_split.AI_WEIGHTS[id] x the race tier of
       heroskill_races (pct 0 -> 0, < 20 -> 1, < 50 -> 2, else 5), row = min(chassis race, 15),
       the chassis being the HERORES.PFS record named by tag 0x08 (race tag 0x0B, absent = 0).
       Candidates:
         * the next level of a multi-level ability the hero holds with a stored level (Vision,
           Marksmanship, Leadership, Spell Casting), below its maximum, at its live per-level cost,
           tier at least 1;
         * a single-level ability neither the hero nor its chassis holds, at its Ability.pfs tag-6
           price, tier above 0.
       Never bought: a multi-level ability the hero lacks or any id built on
       TMultiLevelAbility.Create, Turn Undead 0x26 and Dispel Magic 0x3C (levelled classes),
       Holy and Unholy Champion (alignment-gated), a strike enhancement without Strike 0x15
       (TStrikeEnhancementAbility.CanExpand), a ranged attack when the hero holds one, Extra Shots
       without one, a Path without Spell Casting.  "Ranged attack" = the ids registered through
       the two ranged-attack factories (build_extrashots.missiles() plus its NOT_MISSILES).
    PLAN below is a fingerprint, not an input: every run re-derives it from the clean bytes and
    aborts if they differ.  `--plan` prints a fresh literal.

WRITE
    As build_heroskill_spend.py: an existing field is overwritten in place; a missing stat tag is
    appended at the payload tail.  An ability id at or above the hero's ability count (tag 0x02)
    grows the bitset (tag 0x03, `(count+7)//8` bytes, read so by TCustomAbilityList.ReadWrite
    @0x5574E2BC) to that id + 1: later fields' offsets move by the growth, the directory keeps its
    entry order and widths, and an entry that no longer fits aborts.  A multi-level level is inner
    tag 0x0A of the sub-record at tag id + 0x32, one byte, in place.
    --undo restores PLAN's original values, removes the appended tags and shrinks the bitset; the
    script proves apply-then-undo is byte-identical to the clean file before it writes anything.
    Snapshot on the first --apply: backups/Ziggurat Heroes.ahl.pre-attrpool.

COUPLINGS
    * Layered on build_heroskill_spend.py and build_levelup_costs.py (Caspar's refund): undo this
      script before either of them.  After this apply, build_heroskill_spend.py's own plan check
      aborts (the heroes no longer match its PLAN).
    * A change to heroskill_races.json, AI_WEIGHTS, a stat price or cap, an ability price or the XP
      table changes the derived plan, and this script then aborts.  Undo it before such a change,
      then re-derive (--plan) and re-apply.
    * The game and the editor rewrite this file on exit: nothing may run during --apply/--undo.

RISKS
    Static only: no hero is loaded in game to prove the pools.  Heroes in saves and scenarios are
    not touched.

    python build_scripts/build_library_attrpool.py            dry run: the per-hero table
    python build_scripts/build_library_attrpool.py --plan     print the PLAN literal
    python build_scripts/build_library_attrpool.py --apply
    python build_scripts/build_library_attrpool.py --undo
"""
import argparse, importlib.util, os, re, shutil, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("_hs", os.path.join(HERE, "build_heroskill_spend.py"))
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)
import pfs                                                       # noqa: E402 (path set by H)
import heroskill_races                                           # noqa: E402
import aowepack_patch as P                                       # noqa: E402
from aowepack_patch import write_atomic, kill_aow                # noqa: E402
from build_ai_levelup_split import AI_WEIGHTS, tier, read_stats  # noqa: E402
import build_extrashots                                          # noqa: E402

AHL, REL, GAME = H.AHL, H.REL, H.GAME
BACKUP = os.path.join(H.BACKUP_DIR, os.path.basename(AHL) + ".pre-attrpool")
TOP = H.TOP_WORD
T_COUNT, T_BITS, T_LEVEL, T_XP, T_WO = H.T_BITCOUNT, H.T_BITSET, H.T_LEVEL, H.T_XP, H.T_WRITEOFF
SUB_BASE, SUB_LEVEL = H.ABILITY_SUBRECORD_BASE, H.T_SUB_LEVEL

# name, hero tag, read_stats item, HERORES chassis tag.  Spending order: DEF, ATK, DAM, RES, HP.
STATS = [("DEF", H.T_DEF, 1, 0x10), ("ATK", H.T_ATK, 0, 0x0F), ("DAM", H.T_DAM, 3, 0x11),
         ("RES", H.T_RES, 2, 0x14), ("HP", H.T_HP, 4, 0x12)]
STAT_NAME = {tag: n for n, tag, _i, _c in STATS}
KEEP_PRICES = {"ATK": 3, "DEF": 6, "DAM": 4, "RES": 2, "HP": 2}       # owner, 2026-12-16
CHASSIS_ATK_OFF = 0x24             # chassis tag 0x0F is +0x24; tag t is +0x24 + (t - 0x0F)
T_RACE = 0x0B

MULTI = H.MULTI_LEVEL              # id -> (name, cost VA, cost, max level)
F_MLA_CREATE = 0x55765168          # TMultiLevelAbility.Create
LEVELLED = {0x26, 0x3C}            # Turn Undead, Dispel Magic: own classes, levels in code
CHAMPIONS = {0x92, 0x93}
STRIKE = 0x15
STRIKES = set(range(0x0E, 0x15))   # Fire .. Magic Strike
EXTRA_SHOTS, SPELLCASTING = 0xC1, 0x34
PATHS = {0x44, 0x45, 0x6D}

# ---------------------------------------------------------------------------------------------
# THE PLAN -- rid: (oldL, oldXP, newL, newXP, ((tag, old|None, new), ...), (bought ids),
#                   ((id, old level, new level), ...), (old ability count, new ability count))
# XP None: tag 0x18 absent (level 1, unchanged).  Generated by --plan; a fingerprint.
# ---------------------------------------------------------------------------------------------
PLAN = {
     0: (4, 60, 3, 40, ((17, None, 2), (16, 3, 5), (18, None, 1), (21, None, 2), (19, 1, 2)), (20,), (), (146, 146)),   # Acara the Spider
     1: (2, 20, 1, 0, ((17, None, 1), (16, 2, 3)), (), (), (120, 120)),   # Alexandra Lifestealer
     2: (2, 20, 2, 20, ((16, 2, 3),), (20,), ((32, 1, 5),), (146, 146)),   # Arnus Ironshod
     3: (1, None, 1, None, ((17, None, 1), (16, 1, 2)), (22, 20, 70, 71), (), (112, 112)),   # Atam the Righteous
     4: (2, 20, 1, 0, ((21, None, 1),), (111,), (), (190, 190)),   # Azktor the Unholy
     5: (4, 60, 3, 40, ((17, 1, 2), (16, 2, 4), (18, None, 1), (21, None, 2), (19, 3, 4)), (114,), ((32, 1, 2),), (118, 118)),   # Bandir the Fiery
     6: (3, 40, 2, 20, (), (15, 58, 114), (), (146, 146)),   # Bjern Wolfsong
     7: (1, None, 1, None, (), (111, 58, 67, 115), (), (190, 190)),   # Borak the Brute
     8: (5, 80, 4, 60, ((17, 1, 4), (16, 1, 3), (18, None, 2), (21, None, 2), (19, None, 2)), (), (), (112, 112)),   # Caspar the Pious
     9: (2, 20, 2, 20, ((16, 4, 5),), (57, 71, 76), ((46, 1, 2),), (113, 113)),   # Conan McHarr
    10: (3, 40, 3, 40, ((17, None, 2), (16, None, 2), (18, None, 2), (21, None, 2), (19, 4, 5)), (22, 18, 67), (), (89, 89)),   # Dactor Deathbringer
    11: (3, 40, 3, 40, ((17, 2, 3), (21, None, 1)), (71, 76), ((46, 1, 3),), (113, 113)),   # Danto Dragonslayer
    12: (3, 40, 2, 20, ((17, None, 1), (16, 2, 3), (21, 1, 2)), (111,), (), (190, 190)),   # One-Eye the Old
    13: (3, 40, 2, 20, ((17, None, 1),), (58, 8), (), (142, 142)),   # Eclo Frostbite
    14: (3, 40, 2, 20, ((17, 1, 2),), (57,), ((46, 1, 2),), (65, 65)),   # Esmeralda the Healer
    15: (3, 40, 2, 20, ((21, None, 1),), (111, 58, 67, 115, 20), (), (190, 190)),   # Fakana Poisoner
    16: (1, None, 1, None, (), (58, 10, 71, 114), (), (145, 145)),   # Forok the Bloated
    17: (7, 140, 7, 140, ((17, None, 5), (16, None, 4), (18, None, 4), (21, None, 5), (19, 2, 6)), (71,), (), (142, 142)),   # Freya the Seer
    18: (2, 20, 1, 0, ((17, 1, 2), (16, 1, 2)), (20,), (), (146, 146)),   # Gorthak the Black
    19: (4, 60, 2, 20, ((17, 1, 2),), (67, 20), (), (141, 141)),   # Ham Binger
    20: (6, 110, 5, 80, ((17, None, 3), (16, 2, 4), (18, None, 2), (21, None, 3), (19, None, 2)), (22, 18, 67), (), (77, 77)),   # Igor the Lich
    21: (4, 60, 3, 40, ((17, 1, 2), (16, 2, 4), (18, None, 1), (21, None, 2), (19, 3, 4)), (22, 20, 70), (), (73, 73)),   # Isabelle the Serene
    22: (2, 20, 1, 0, ((17, None, 1),), (71,), (), (65, 72)),   # Jacob the Noble
    23: (4, 60, 2, 20, ((17, 1, 2), (21, None, 1)), (20,), (), (146, 146)),   # Jattah the Leper
    24: (4, 60, 4, 60, ((17, None, 3), (16, 2, 5), (18, None, 2), (21, None, 2), (19, None, 2)), (), ((32, 1, 2),), (146, 146)),   # Jiswyn Treesong
    25: (3, 40, 2, 20, ((17, 1, 2), (16, None, 1), (21, None, 1)), (114, 58, 70), (), (143, 143)),   # Karum the Mighty
    26: (1, None, 1, None, ((21, None, 1),), (31, 14, 70, 72), (), (143, 143)),   # Katar the Gladiator
    27: (3, 40, 2, 20, ((17, 1, 2), (16, 2, 3), (18, None, 1), (21, None, 1), (19, None, 1)), (114,), (), (65, 115)),   # Khabar Eagle Eye
    28: (4, 60, 3, 40, ((17, None, 1), (16, 2, 4), (18, None, 1), (21, None, 2), (19, 6, 7)), (67, 37, 22), (), (141, 141)),   # Lily Whiteleaf
    29: (3, 40, 2, 20, ((21, None, 1),), (), ((32, 1, 4),), (146, 146)),   # Lingolas the Hermit
    30: (6, 110, 4, 60, ((17, None, 2), (16, None, 1), (18, None, 1), (21, None, 1), (19, 7, 8)), (61, 20), (), (146, 146)),   # Makai the Preacher
    31: (2, 20, 1, 0, (), (20, 40), ((32, 2, 3),), (146, 146)),   # Menfir Oakleaf
    32: (7, 140, 6, 105, ((17, None, 3), (16, 2, 6), (18, None, 3), (21, None, 3), (19, 5, 8)), (67, 37), (), (141, 141)),   # Meridon the Wise
    33: (4, 60, 2, 20, ((16, 2, 3),), (22, 20, 114), (), (73, 115)),   # Namru the Forsaken
    34: (6, 110, 6, 110, ((17, None, 4), (16, None, 4), (18, 1, 4), (21, None, 4), (19, 2, 5)), (58, 71, 114), (), (142, 142)),   # Norshin War Priest
    35: (2, 20, 1, 0, ((17, 2, 3),), (58, 114), (), (145, 145)),   # Resh Redhead
    36: (5, 80, 3, 40, ((17, None, 1), (16, None, 1), (21, None, 1)), (57, 71), (), (65, 72)),   # Roderick Nightrunner
    37: (3, 40, 3, 40, ((17, None, 2), (16, 2, 4), (18, None, 2), (21, None, 2), (19, None, 2)), (114, 70), (), (143, 143)),   # Sha-rah Sundance
    38: (2, 20, 2, 20, (), (58, 10, 115, 71, 73), (), (145, 145)),   # Shai Eggbuster
    39: (4, 60, 3, 40, ((17, None, 1), (16, 2, 4), (18, None, 1), (21, None, 2), (19, None, 1)), (61, 71), (), (146, 146)),   # Sister Tersia
    40: (6, 110, 4, 60, ((17, None, 2), (16, 2, 4), (18, None, 1), (21, None, 2), (19, 2, 3)), (114,), (), (118, 118)),   # Sondra the Priestess
    41: (4, 60, 4, 60, ((17, None, 3), (16, None, 3), (18, 1, 3), (21, None, 2), (19, 1, 3)), (18, 20), (), (124, 124)),   # Tanaris the Knowing
    42: (2, 20, 1, 0, ((17, 1, 2), (16, None, 1)), (), (), (145, 145)),   # Tarash the Shaman
    43: (4, 60, 2, 20, ((17, None, 1), (21, None, 1)), (114,), (), (118, 118)),   # Thomac Stonecrusher
    44: (2, 20, 1, 0, ((21, None, 1),), (18, 27), (), (124, 124)),   # Tirlas Nightguard
    45: (3, 40, 2, 20, ((17, None, 1), (16, None, 1), (18, None, 1), (21, None, 1)), (57,), (), (118, 118)),   # Tondor Grimstone
    46: (4, 60, 3, 40, ((17, None, 1), (16, 4, 6), (18, None, 1), (21, None, 2), (19, 3, 4)), (22, 18, 20), (), (124, 124)),   # Vandir Soulslayer
    47: (5, 80, 5, 80, ((17, None, 4), (16, None, 4), (18, None, 3), (21, None, 3), (19, None, 3)), (), (), (143, 143)),   # Vn'nih the Odd
    48: (5, 80, 3, 40, (), (67, 25, 112, 20), (), (141, 141)),   # Winger Lightfinger
    49: (2, 20, 2, 20, ((16, 2, 3),), (22, 67, 8, 208, 20), (), (89, 209)),   # Zodar Banesword
}


# =============================================================================================
def resize_field(body, tag, data):
    """Replace field `tag` with `data` of another length; later offsets move by the difference."""
    small, wide, dend = H.read_dir(body, TOP)
    a, b = H.field_span(body, tag)
    o_tag = a - dend
    if any(t != tag and o == o_tag for t, o in small + wide):
        raise ValueError("another field shares tag 0x%02X's offset" % tag)
    delta = len(data) - (b - a)

    def sh(e):
        return (e[0], e[1] + delta) if e[1] > o_tag else e
    head = H.emit_dir([sh(e) for e in small], [sh(e) for e in wide])
    if len(head) != dend - TOP:
        raise ValueError("directory changed size")
    return body[:TOP] + head + body[dend:a] + bytes(data) + body[b:]


def u32(f, tag):
    return struct.unpack_from("<I", f[tag], 0)[0]


def sub_level_set(body, aid, lv):
    tag = aid + SUB_BASE
    f = H.fields_of(body)
    if aid not in H.integer_list(f.get(H.T_DATAIDS, b"")) or tag not in f:
        raise ValueError("ability 0x%02X has no data record" % aid)
    sub = f[tag]
    span = H.field_span(sub, SUB_LEVEL)
    if span is None or span[1] - span[0] != 1:
        raise ValueError("ability 0x%02X level field is not one byte" % aid)
    return H.set_field(body, tag, H.set_field(sub, SUB_LEVEL, bytes([lv])))


def chassis_stat(cf, ctag):
    v = cf.get(ctag, b"")
    return v[0] if v else 0


class World(object):
    """Everything the rule reads, from the live DLL and data files."""

    def __init__(self):
        dll = open(H.DLL, "rb").read()
        self.consts = H.Constants(dll)
        self.gd = H.GameData()
        recs, _key = pfs.load("HERORES.PFS")
        self.chassis = {rid: pfs.parse_dir(body, top=True) for rid, body in recs}
        self.order = [rid for rid, _b in recs]
        self.races = heroskill_races.table()
        st = read_stats(bytearray(dll))
        self.price, self.cap = {}, {}
        for name, tag, item, ctag in STATS:
            price, cap, off = st[item]
            if off != CHASSIS_ATK_OFF + (ctag - 0x0F):
                raise ValueError("%s setter reads chassis +0x%X, not tag 0x%02X" % (name, off, ctag))
            if price != KEEP_PRICES[name]:
                raise ValueError("%s costs %d, not %d" % (name, price, KEEP_PRICES[name]))
            self.price[tag], self.cap[tag] = price, cap
        mla = set()
        for c in P.rel32_into(dll, F_MLA_CREATE - 1, F_MLA_CREATE + 1):
            o = P.va2off(dll, c)
            m = re.search(rb"\xC7[\x40-\x47]\x0C(.)\x00\x00\x00", dll[o:o + 0x60], re.S)
            if m:
                mla.add(m.group(1)[0])
        if not set(MULTI) <= mla:
            raise ValueError("not every kept multi-level id is built on TMultiLevelAbility.Create")
        self.never = mla | LEVELLED | CHAMPIONS
        self.ranged = set(build_extrashots.missiles()) | set(build_extrashots.NOT_MISSILES)

    def hero(self, rid, body):
        f = H.fields_of(body)
        idx = u32(f, H.T_CHASSIS) if H.T_CHASSIS in f else 0
        if idx not in self.chassis:
            raise ValueError("record %d: hero-resource id %d has no HERORES record" % (rid, idx))
        ch = self.gd.chassis[self.order.index(idx)]
        cf = self.chassis[idx]
        if ch["name"] != pfs.pstr(cf.get(0x0A, b"")):
            raise ValueError("chassis id %d: GameData order disagrees" % idx)
        stat, single, multi = H.hero_costs(f, ch, self.gd, self.consts)
        L = H.u8(f, T_LEVEL)
        xp = u32(f, T_XP) if T_XP in f else None
        if (self.consts.experience_to_level(xp) if xp is not None else 1) != L:
            raise ValueError("record %d: tag 0x16 says level %d, XP %s disagrees" % (rid, L, xp))
        wo = u32(f, T_WO) if T_WO in f else 0
        race = cf[T_RACE][0] if cf.get(T_RACE) else 0
        return {"rid": rid, "f": f, "L": L, "xp": xp, "owner": ch["owner"], "cf": cf,
                "row": min(race, 15),
                "name": (pfs.pstr(f.get(0x0A, b"")) + " " + pfs.pstr(f.get(0x0B, b""))).strip(),
                "skill": L * 10 + 10 - single - multi - wo, "attr": L * 10 + 10 - stat}

    def plan(self, h):
        f, L = h["f"], h["L"]
        skill, attr = h["skill"], h["attr"]
        if skill < 0 or attr < 0:
            raise ValueError("record %d (%s) is over budget: skill %d, attr %d"
                             % (h["rid"], h["name"], skill, attr))
        nl = max(1, L - min(skill, attr) // 10)
        skill -= 10 * (L - nl)
        attr -= 10 * (L - nl)

        val = {tag: H.u8(f, tag) for _n, tag, _i, _c in STATS}
        new = dict(val)
        while True:
            spent = False
            for _n, tag, _i, ctag in STATS:
                if attr >= self.price[tag] and \
                        chassis_stat(h["cf"], ctag) + new[tag] + 1 <= self.cap[tag]:
                    new[tag] += 1
                    attr -= self.price[tag]
                    spent = True
            if not spent:
                break
        stats = tuple((tag, val[tag] if tag in f else None, new[tag])
                      for _n, tag, _i, _c in STATS if new[tag] != val[tag])

        have = H.ability_ids(f)
        owned = have | H.ability_ids(h["owner"])
        lv = {a: H.ability_level(f, a) for a in MULTI if a in have}
        lv0 = dict(lv)
        buys = []
        row = h["row"] * 256
        while True:
            cands = []
            for a, (_nm, _va, _c, mx) in MULTI.items():
                if lv.get(a) and lv[a] < mx and a in AI_WEIGHTS:
                    cands.append((AI_WEIGHTS[a] * max(1, tier(self.races[row + a])),
                                  self.consts.multi_cost[a], a, "level"))
            ranged = bool(owned & self.ranged)
            for a, base in AI_WEIGHTS.items():
                if a in owned or a in self.never or a in MULTI:
                    continue
                if (a in STRIKES and STRIKE not in owned) or (a in self.ranged and ranged) \
                        or (a == EXTRA_SHOTS and not ranged) \
                        or (a in PATHS and SPELLCASTING not in owned):
                    continue
                cost = self.gd.ability_cost.get(a, 0)
                w = base * tier(self.races[row + a])
                if cost > 0 and w:
                    cands.append((w, cost, a, "new"))
            cands = [c for c in cands if c[1] <= skill]
            if not cands:
                break
            _w, cost, a, kind = min(cands, key=lambda c: (-c[0], c[1], c[2]))
            skill -= cost
            if kind == "new":
                owned.add(a)
                buys.append(a)
            else:
                lv[a] += 1
        levels = tuple((a, lv0[a], lv[a]) for a in sorted(lv) if lv[a] != lv0[a])
        n0 = u32(f, T_COUNT)
        n1 = max([n0] + [a + 1 for a in buys])
        xp0 = h["xp"]
        if nl != L and xp0 is None:
            raise ValueError("record %d has no XP tag but changes level" % h["rid"])
        xp1 = xp0 if nl == L else self.consts.level_to_experience(nl)
        if xp1 is not None and self.consts.experience_to_level(xp1) != nl:
            raise ValueError("record %d: XP %d does not give level %d" % (h["rid"], xp1, nl))
        return (L, xp0, nl, xp1, stats, tuple(buys), levels, (n0, n1)), (skill, attr)


# =============================================================================================
def set_bits(body, ids, n_new, on):
    f = H.fields_of(body)
    bs = bytearray(f[T_BITS])
    want_len = (n_new + 7) // 8
    if on:
        bs += bytes(max(0, want_len - len(bs)))
    for a in ids:
        if on:
            bs[a // 8] |= 1 << (a % 8)
        elif a // 8 < len(bs):
            bs[a // 8] &= ~(1 << (a % 8)) & 0xFF
    if not on:
        if any(bs[want_len:]):
            raise ValueError("bits set above the original ability count")
        bs = bs[:want_len]
    body = H.set_field(body, T_COUNT, struct.pack("<I", n_new))
    if len(bs) != len(f[T_BITS]):
        return resize_field(body, T_BITS, bytes(bs))
    return H.set_field(body, T_BITS, bytes(bs))


def to_clean(body, rid):
    oL, oxp, _nL, _nxp, stats, buys, levels, (n0, _n1) = PLAN[rid]
    for tag, old, _new in reversed(stats):
        if old is None:
            body = H.remove_field(body, tag)
    body = set_bits(body, buys, n0, False)
    for a, old, _new in levels:
        body = sub_level_set(body, a, old)
    for tag, old, _new in stats:
        if old is not None:
            body = H.set_field(body, tag, bytes([old]))
    body = H.set_field(body, T_LEVEL, bytes([oL]))
    if oxp is not None:
        body = H.set_field(body, T_XP, struct.pack("<I", oxp))
    return body


def to_installed(body, rid):
    _oL, _oxp, nL, nxp, stats, buys, levels, (_n0, n1) = PLAN[rid]
    body = H.set_field(body, T_LEVEL, bytes([nL]))
    if nxp is not None:
        body = H.set_field(body, T_XP, struct.pack("<I", nxp))
    body = set_bits(body, buys, n1, True)
    for a, _old, new in levels:
        body = sub_level_set(body, a, new)
    for tag, old, new in stats:
        body = H.set_field(body, tag, bytes([new])) if old is not None \
            else H.append_field(body, tag, bytes([new]))
    return body


def edit(d, install):
    lib = H.Library(d)
    out = []
    for rid, body in lib.bodies:
        if rid not in PLAN:
            raise ValueError("record %d is not in PLAN" % rid)
        body = to_clean(body, rid)
        out.append((rid, to_installed(body, rid) if install else body))
    return lib.build(out)


def state_of(d, clean):
    if d == clean:
        return "clean"
    if d == edit(clean, True):
        return "installed"
    return "partial"


def verify(clean, patched, world, left):
    """Field by field: nothing but the planned tags moved; then the model on the patched hero."""
    for (rid, ob), (_r, nb) in zip(H.Library(clean).bodies, H.Library(patched).bodies):
        _oL, _oxp, nL, nxp, stats, buys, levels, (_n0, n1) = PLAN[rid]
        of, nf = H.fields_of(ob), H.fields_of(nb)
        want = dict(of)
        want[T_LEVEL] = bytes([nL])
        if nxp is not None:
            want[T_XP] = struct.pack("<I", nxp)
        want[T_COUNT] = struct.pack("<I", n1)
        bs = bytearray(of[T_BITS]) + bytes((n1 + 7) // 8 - len(of[T_BITS]))
        for a in buys:
            bs[a // 8] |= 1 << (a % 8)
        want[T_BITS] = bytes(bs)
        for tag, _old, new in stats:
            want[tag] = bytes([new])
        for a, _old, new in levels:
            want[a + SUB_BASE] = H.set_field(of[a + SUB_BASE], SUB_LEVEL, bytes([new]))
        if nf != want or ob[:TOP] != nb[:TOP]:
            bad = sorted(t for t in set(nf) | set(want) if nf.get(t) != want.get(t))
            raise ValueError("record %d differs on tag(s) %s" % (rid, [hex(t) for t in bad]))
        h = world.hero(rid, nb)
        if (h["skill"], h["attr"]) != left[rid] or min(left[rid]) < 0:
            raise ValueError("record %d: the model gives skill %d attr %d after, the plan %s"
                             % (rid, h["skill"], h["attr"], left[rid]))
        for _n, tag, _i, ctag in STATS:
            if chassis_stat(h["cf"], ctag) + H.u8(nf, tag) > world.cap[tag]:
                raise ValueError("record %d: %s over its cap" % (rid, STAT_NAME[tag]))


def derive(clean, world):
    plan, left, rows = {}, {}, []
    for rid, body in H.Library(clean).bodies:
        h = world.hero(rid, body)
        p, lf = world.plan(h)
        plan[rid], left[rid] = p, lf
        rows.append((h, p, lf))
    return plan, left, rows


def plan_literal(rows):
    lines = ["PLAN = {"]
    for h, p, _l in rows:
        lines.append("    %2d: %r,   # %s" % (h["rid"], p, h["name"]))
    lines.append("}")
    return "\n".join(lines)


def table(rows):
    print("%-2s %-22s %-6s %5s %5s | %-30s | %-20s %-8s | %s"
          % ("id", "name", "level", "skill", "attr", "stats bought", "abilities bought",
             "levels", "left"))
    for h, p, left in rows:
        oL, _ox, nL, _nx, stats, buys, levels, _n = p
        print("%2d %-22s %d -> %d %5d %5d | %-30s | %-20s %-8s | %d/%d"
              % (h["rid"], h["name"][:22], oL, nL, h["skill"], h["attr"],
                 " ".join("%s+%d" % (STAT_NAME[t], n - (o or 0)) for t, o, n in stats),
                 " ".join("%02X" % a for a in buys),
                 " ".join("%02X:%d>%d" % x for x in levels), left[0], left[1]))
    print("\nbefore: %d skill, %d attribute points unspent; after: %d and %d; levels %d -> %d"
          % (sum(r[0]["skill"] for r in rows), sum(r[0]["attr"] for r in rows),
             sum(r[2][0] for r in rows), sum(r[2][1] for r in rows),
             sum(r[1][0] for r in rows), sum(r[1][2] for r in rows)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    g.add_argument("--plan", action="store_true")
    a = ap.parse_args()
    d = open(AHL, "rb").read()
    try:
        world = World()
        if a.plan or not PLAN:
            _plan, _left, rows = derive(d if not PLAN else edit(d, False), world)
            table(rows)
            print("\n" + plan_literal(rows))
            if not PLAN:
                print("\n(PLAN is empty: the above derives from the file as it is)")
            return
        clean = edit(d, False)
        plan, left, rows = derive(clean, world)
        if plan != PLAN:
            bad = [r for r in sorted(set(plan) | set(PLAN)) if plan.get(r) != PLAN.get(r)]
            raise ValueError("re-derived plan disagrees with PLAN at record(s) %s:\n  derived %s\n"
                             "  table   %s" % (bad, [plan.get(r) for r in bad],
                                               [PLAN.get(r) for r in bad]))
        patched = edit(clean, True)
        verify(clean, patched, world, left)
        if edit(patched, False) != clean:
            raise ValueError("apply-then-undo is not byte-identical to the clean file")
        state = state_of(d, clean)
    except (ValueError, KeyError, IndexError, struct.error) as exc:
        sys.exit("ABORT: %s" % exc)

    print("build_library_attrpool -- %s: %d heroes, %d -> %d bytes, state %s\n"
          % (os.path.relpath(AHL, GAME), len(rows), len(clean), len(patched), state))
    table(rows)
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    want = "clean" if a.undo else "installed"
    if state == want:
        print("\nalready %s -- nothing to do." % want)
        return
    if state == "partial":
        sys.exit("ABORT: the file is neither clean nor installed; something else edited it")
    out = clean if a.undo else patched
    rel_ok = os.path.exists(REL) and open(REL, "rb").read() == d
    if os.path.exists(REL) and not rel_ok:
        print("WARNING: %s differs from the target -- not written" % os.path.relpath(REL, GAME))
    kill_aow()
    if not a.undo and not os.path.exists(BACKUP):
        os.makedirs(H.BACKUP_DIR, exist_ok=True)
        shutil.copy2(AHL, BACKUP)
        print("  backup -> backups/%s" % os.path.basename(BACKUP))
    write_atomic(AHL, out, expect=d)
    print("  wrote %s (%d bytes)" % (os.path.relpath(AHL, GAME), len(out)))
    if rel_ok:
        write_atomic(REL, out, expect=d)
        print("  wrote %s" % os.path.relpath(REL, GAME))
    print("\n%s -- state is now %s." % ("UNDONE" if a.undo else "APPLIED",
                                       state_of(open(AHL, "rb").read(), clean)))


if __name__ == "__main__":
    main()
