#!/usr/bin/env python
r"""
enchant_mods.py -- read unit-enchantment / passive-ability stat modifiers straight out of the LIVE
AoWEPACK.dpl, by disassembling each class's stat getters.

WHY THIS EXISTS
---------------
Every modifier in this install has moved at least twice (the 5% conversion doubled it, the DAM/HP
pass doubled damage, the buff re-grade dropped several onto odd values). Any hand-written table of
these numbers is wrong within a session. The Ziggurat Manual therefore renders them from HERE, and
this module reads the binary -- so the manual cannot drift from the game.

    from enchant_mods import extract
    for e in extract():
        print(e.display, e.mods)      # e.g. "Fury"  {'ATK': 5, 'DEF': -2}

HOW IT WORKS -- driven by the CLASS HIERARCHY, not by any list kept here
------------------------------------------------------------------------
Every VMT in the image is enumerated (class-name ShortString -> the dword pointing at it is the
vmtClassName field -> VMT base = that + 0x20), each class's ancestry is walked, and it is kept if it
descends from one of the engine's two families:

  * `TUnitEnchantmentAbility` (VMT 0x55722364) -- a real UNIT ENCHANTMENT: an object on the unit,
    dispellable, what `TAbstractUnit.AbilityToEnchantment @0x5577F3B4` tests for. 21 classes.
  * `TDurationAbility` (VMT 0x5571DD68) -- a TEMPORARY STATUS: expires on its own, not dispellable,
    no enchantment object. 13 classes.

⚠ THE NAMES LIE, so never bucket by name. Eight `...Ability`-suffixed classes that look like
enchantments are statuses (Bloodlust, Cursed, High Prayer Blessing, Nature's Blessing, Poisoned,
Stunned, Vertigo, Webbed), and the near-identical pairs sit in DIFFERENT families:
**Webbed(status) vs Entangled(enchantment)**, **Stunned(status) vs Frozen(enchantment)**.

Stat modifiers are read from fixed VMT slots (+0x5C ATK, +0x60 DEF, +0x64 RES, +0x68 DAM). A slot
still holding `TAbility`'s own implementation (`33 C0 C3`) means "no modifier" and is skipped --
which is why 14 of the 21 enchantments legitimately carry no numbers at all.

⚠ MULTIPLE ENCODINGS -- all of these appear in this binary and all must decode:
    B0 nn           mov al, imm8        (the common form)
    83 C8 nn        or  eax, imm8       sign-extended, NEGATIVE values (Poisoned ATK/DAM, Fury DEF)
    31 C0 / 33 C0   xor eax, eax        = 0
    B8 nn nn nn nn  mov eax, imm32
A reader keyed on only `mov al` silently reports 0 or garbage for the or-form entries -- that exact
mistake has bitten this project before, so `decode_getter` refuses anything it does not recognise
instead of guessing.

⚠ WHAT THIS DOES *NOT* COVER (by design -- the caller must handle these separately):
  * Leadership: its bonus is a per-level TABLE at 0x5580F0C0 / 0x5580F0C8, not a constant --
    `leadership_table()` below reads it.
  * Conditional combat boosts (Monster Slaying, Assassin, Charge, Parry): those are inline `add`
    instructions inside the strike-building code, not class getters -- `combat_boosts()` reads the
    engine copies.
  * Anything whose effect is not a stat delta (immunities, movement, extra strikes).
"""
import hashlib, os, re, struct, sys
from collections import OrderedDict

TOOLS = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(TOOLS, "..", ".."))
DLL = os.path.join(GAME, "AoWEPACK.dpl")
IMAGE_BASE = 0x55700000
# stat getters live in fixed VMT slots; TAbility's own impls are `33 C0 C3` (xor eax,eax; ret)
# and mean "no modifier", so a slot equal to the base pointer is skipped.
SLOTS = OrderedDict([("ATK", 0x5C), ("DEF", 0x60), ("RES", 0x64), ("DAM", 0x68)])
VMT_CLASSNAME = 0x20      # classname-pointer field sits this far BELOW the VMT base
VMT_PARENT = 0x18         # pointer-to-parent-VMT-pointer (deref twice)

# Display names for the classes whose symbol name is not what a player sees.
DISPLAY = {
    # ⚠ TBlessedEnchantment and THighPrayerBlessingAbility BOTH resolve to the resource string
    # "Blessed" in game. Two identically-named rows would be unreadable, so the manual
    # disambiguates the second one.
    "TNaturesBlessingAbility": "Nature's Blessing", "TEnchantedWeaponAbility": "Enchanted Weapon",
    "THighPrayerBlessingAbility": "High Prayer Blessing", "TBlessedEnchantment": "Blessed",
    "TDarkGiftEnchantment": "Dark Gift", "TStoneSkinAbility": "Stone Skin",
    "TBloodlustAbility": "Bloodlust", "TFuryAbility": "Fury", "TCursedAbility": "Cursed",
    "TPoisonedAbility": "Poisoned", "TVertigoAbility": "Vertigo", "TWebbedAbility": "Webbed",
    "TStunnedAbility": "Stunned", "TEntangledAbility": "Entangled", "TFrozenAbility": "Frozen",
    "TCosmeticSurgeryAbility": "Cosmetic Surgery", "TFireAuraEnchantment": "Living Flame",
    "TFreeMovementAbility": "Free Movement", "THolyChampionEnchantment": "Holy Champion",
    "TUnholyChampionEnchantment": "Unholy Champion", "TLiquidFormEnchantment": "Liquid Form",
    "TSlowEnchantmentAbility": "Lethargy", "TTurnedUndeadAbility": "Turned Undead",
    "TWaterWalkingEnchantment": "Water Walking", "TWindWalkingEnchantment": "Wind Walking",
    "TFireProtectionEnchantment": "Fire Protection", "TConcealmentEnchantment": "Concealment",
    "TSummonedAbility": "Summoned", "THasteAbility": "Haste", "THolyFear": "Holy Fear",
    "TPanickedAbility": "Panicked", "TBurningAbility": "Burning", "TDecayAbility": "Decay",
    "TCrusaderAbility": "Crusader",
}


# Statuses this project builds at RUN TIME as VMT copies of a vanilla status class, so the static
# image holds no VMT for extract() to find. (display, parent class, {stat: own getter VA}, a VA
# that is non-zero only where the feature is applied). Addresses from the cave-ownership table in
# 12-re-toolchain.md; a getter that stops decoding raises, as every other one does.
RUNTIME_STATUSES = [
    ("Asleep", "TStunnedAbility", {}, 0x558BD000),                 # build_lethe.py, Stunned's -4
    ("Petrified", "TStunnedAbility", {"DEF": 0x558B5180}, 0x558B5180),  # build_stonegaze.py cave_pdef
]

# For statuses(): what a run-time status's registration cave pokes, which no constructor shows.
# display -> (ability id, duration mode, GetTotalDuration VA or None). Mode 3 lasts the battle,
# so it needs no length. The length, where there is one, is still DECODED from the cave.
RUNTIME_STATUS_META = {
    "Asleep": (0x50, 2, 0x558BD330),        # build_lethe.py: Stunned's mode 2, cave_dur
    "Petrified": (0xCC, 3, None),           # build_stonegaze.py: `mov byte [eax+0x28],3`
}
# Status INSTANCES with no stat getter of their own, so extract() never lists them.
# (display, ability id, mode, class whose +0x110 GetTotalDuration the VMT copy keeps, present VA)
EXTRA_STATUSES = [
    ("Blessing of Stygia", 0x51, 1, "TStunnedAbility", 0x558BD800),   # build_blessing_stygia.py
    ("Rallied", 0xC3, 3, None, 0x558B2400),                           # build_rally.py (Panicked's)
    # added 2026-12-11 for the manual's Effects tab: both last the rest of the battle.
    ("Embrittled", 0xB2, 3, None, 0x5582D000),                        # build_embrittle.py CAVE
    ("Liberated", 0x6E, 3, None, 0x558A7400),                         # build_liberated.py SLOT
]
VMT_TOTAL_DURATION = 0x110      # TDurationAbility.GetTotalDuration
# Statuses whose counter drops at the start of each of the HOLDER's own turns and ends the
# status at 0 (build_lethe.py repoints the tick player to the target's own player): a count of
# N costs the holder N-1 turns of its own. lasts() prints that, not the raw counter.
OWN_TURN_STATUSES = {0x50}      # Asleep
MODE_NAMES = {1: "days", 2: "combat turns", 3: "battle"}


class Entry(object):
    __slots__ = ("cls", "display", "kind", "mods", "sites", "vmt")

    def __init__(self, cls, display, kind, mods, sites, vmt):
        self.cls, self.display, self.kind = cls, display, kind
        self.mods, self.sites, self.vmt = mods, sites, vmt

    def __repr__(self):
        return "<%s %s %s>" % (self.kind, self.display, self.mods)


# _PE.all_vmts() results, keyed by a digest of the file's bytes. See the method.
_VMTS = {}


class _PE(object):
    def __init__(self, path):
        self.d = open(path, "rb").read()
        e = struct.unpack_from("<I", self.d, 0x3C)[0]
        n = struct.unpack_from("<H", self.d, e + 6)[0]
        opt = struct.unpack_from("<H", self.d, e + 20)[0]
        s, self.secs = e + 24 + opt, []
        for _ in range(n):
            vs, va, rs, raw = struct.unpack_from("<IIII", self.d, s + 8)
            self.secs.append((va, vs, raw, rs)); s += 40
        self.export_dir = struct.unpack_from("<I", self.d, e + 24 + 96)[0]

    def exports(self):
        """{name without its `@hash` suffix: VA} from the export directory."""
        ed = self.off(IMAGE_BASE + self.export_dir)
        if ed is None:
            return {}
        nnames, afn, anames, aord = struct.unpack_from("<IIII", self.d, ed + 24)
        out = {}
        for i in range(nnames):
            no = self.off(IMAGE_BASE + struct.unpack_from("<I", self.d, self.off(IMAGE_BASE + anames) + 4 * i)[0])
            name = self.d[no:self.d.index(b"\0", no)].decode("latin-1")
            ordi = struct.unpack_from("<H", self.d, self.off(IMAGE_BASE + aord) + 2 * i)[0]
            rva = struct.unpack_from("<I", self.d, self.off(IMAGE_BASE + afn) + 4 * ordi)[0]
            out[re.sub(r"@[0-9A-F]{8}$", "", name)] = IMAGE_BASE + rva
        return out

    def off(self, va):
        rva = va - IMAGE_BASE
        for va0, vs, raw, rs in self.secs:
            if va0 <= rva < va0 + max(vs, rs):
                return raw + (rva - va0)
        return None

    def o2va(self, o):
        for va0, vs, raw, rs in self.secs:
            if raw <= o < raw + rs:
                return IMAGE_BASE + va0 + (o - raw)
        return None

    def read(self, va, n):
        o = self.off(va)
        return self.d[o:o + n] if o is not None else None

    def dw(self, va):
        o = self.off(va)
        return struct.unpack_from("<I", self.d, o)[0] if o is not None else None

    def clsname(self, vmt):
        p = self.dw(vmt - VMT_CLASSNAME)
        if not p:
            return None
        o = self.off(p)
        if o is None or not (1 <= self.d[o] <= 60):
            return None
        s = self.d[o + 1:o + 1 + self.d[o]]
        return s.decode("latin-1") if all(0x20 <= c < 0x7F for c in s) else None

    def parent(self, vmt):
        """Delphi vmtParent is a POINTER TO the parent's VMT pointer -- deref twice."""
        pp = self.dw(vmt - VMT_PARENT)
        if not pp or not (IMAGE_BASE <= pp < IMAGE_BASE + 0x300000):
            return None
        v = self.dw(pp)
        return v if v and self.clsname(v) else None

    def all_vmts(self):
        """{class name: VMT VA} for every Delphi class in the image.

        A class name is a ShortString that its VMT's vmtClassName field points at, so the VMT
        base is a dword holding the name's address, plus 0x20. Two passes: the candidate names,
        then one walk per top byte of their addresses over the bytes that could be it. ⚠ The
        FIRST dword in file order is taken for each name, as the whole-file `bytes.find` per name
        did before 2026-12-15 -- every address in the notes was read that way, and this answers
        the same on all 64 modules of the game. That form took 2.16 s a scan; this one 0.03 s.

        ⚠ Memoised on the file's CONTENT for the life of the process. The callers ask per class
        (statuses() once, extract() once more, _ctor_fields() once per status): 32 scans a manual
        build, 68 of the 72 s a rebuild cost on 2026-12-15. Each caller builds its own _PE, so the
        memo is not on the object, and the key is a digest of the bytes rather than the path or
        its mtime, so a file rewritten under a running script is scanned afresh. Every call
        returns its own dict: no caller can edit the cached one.
        """
        key = hashlib.blake2b(self.d, digest_size=16).digest()
        hit = _VMTS.get(key)
        if hit is not None:
            return dict(hit)
        d = self.d
        o2va, unpack_from = self.o2va, struct.unpack_from
        # Delphi ShortString: a length byte then the chars. Class names here are 3..60 long.
        cands = []
        for m in re.finditer(rb"[\x03-\x3c]T[A-Za-z0-9_]{2,59}", d):
            s = m.start()
            ln = d[s]
            nm = d[s + 1:s + 1 + ln]
            if len(nm) != ln or not all(0x20 <= c < 0x7F for c in nm):
                continue
            nva = o2va(s)
            if nva is not None:
                cands.append((s, nva, nm))
        # Most candidates are text that nothing points at, and a find per name scanned to the end
        # of the file for each. Walk once per top byte of their addresses instead.
        first = {}
        want = {nva for _s, nva, _nm in cands}
        rng = {}                      # top byte of an address -> (lowest, highest) byte under it
        for v in want:
            b = (v >> 16) & 0xFF
            lo, hi = rng.get(v >> 24, (b, b))
            rng[v >> 24] = min(lo, b), max(hi, b)
        find = d.find
        for top, (lo, hi) in rng.items():
            topb, pos = bytes((top,)), 0
            while True:
                pos = find(topb, pos)
                if pos < 0:
                    break
                if pos >= 3:
                    b = d[pos - 1]
                    if lo <= b <= hi:
                        p = pos - 3
                        v = unpack_from("<I", d, p)[0]
                        if v in want and v not in first:
                            first[v] = p
                pos += 1
        out = {}
        for s, nva, nm in cands:
            p = first.get(nva)
            if p is None:
                continue
            vmt = o2va(p)
            if vmt is None:
                continue
            vmt += VMT_CLASSNAME
            name = nm.decode("latin-1")
            if self.clsname(vmt) == name:
                out[name] = vmt
        _VMTS[key] = out
        return dict(out)


def decode_getter(pe, va):
    """-> (value, immVA, form). Raises on an encoding this module does not positively recognise."""
    b = pe.read(va, 8)
    if b is None:
        raise ValueError("VA %08X is not mapped" % va)
    if b[0] == 0xB0:                                    # mov al, imm8
        v = b[1]
        return (v - 0x100 if v > 0x7F else v), va + 1, "mov"
    if b[0] == 0x83 and b[1] == 0xC8:                   # or eax, imm8 (sign-extended)
        v = b[2]
        return (v - 0x100 if v > 0x7F else v), va + 2, "or"
    if b[0] in (0x31, 0x33) and b[1] == 0xC0:           # xor eax, eax
        return 0, None, "xor"
    if b[0] == 0xB8:                                    # mov eax, imm32
        v = struct.unpack_from("<i", b, 1)[0]
        return v, va + 1, "mov32"
    raise ValueError("unrecognised getter encoding at %08X: %s -- a new form has appeared, teach "
                     "decode_getter about it rather than guessing" % (va, b[:4].hex(" ")))


def extract(path=None, include_zero=False, kinds=("enchantment", "status")):
    """-> [Entry] for every class in either family, discovered from the CLASS HIERARCHY.

    No hardcoded class list: every VMT in the image is enumerated, its ancestry walked, and the
    class kept if it descends from TUnitEnchantmentAbility (a real, dispellable unit enchantment)
    or TDurationAbility (a temporary combat/day status). Classes with no stat modifier are RETAINED
    with empty `mods` -- 14 of the 21 enchantments are like that, and a section that dropped them
    would be a list of numbers rather than a list of enchantments.
    """
    pe = _PE(path or DLL)
    vmts = pe.all_vmts()
    roots = {}
    for root, kind in (("TUnitEnchantmentAbility", "enchantment"), ("TDurationAbility", "status")):
        if root in vmts:
            roots[vmts[root]] = kind
    if not roots:
        raise ValueError("neither family root VMT found -- wrong binary?")

    def kind_of(vmt):
        seen, cur = set(), pe.parent(vmt)
        while cur and cur not in seen:
            if cur in roots:
                return roots[cur]
            seen.add(cur); cur = pe.parent(cur)
        return None

    base = {pe.dw(vmts["TAbility"] + o) for o in SLOTS.values()} if "TAbility" in vmts else set()
    out = []
    for name, vmt in vmts.items():
        kind = kind_of(vmt)
        if kind is None or kind not in kinds:
            continue
        mods, sites = OrderedDict(), OrderedDict()
        for stat, slot in SLOTS.items():
            fn = pe.dw(vmt + slot)
            if not fn or fn in base:                    # not overridden -> no modifier
                continue
            val, imm, form = decode_getter(pe, fn)
            if val == 0 and not include_zero:
                continue
            mods[stat] = val
            sites[stat] = (fn, imm, form)
        out.append(Entry(name, DISPLAY.get(name, re.sub(r"^T|Ability$|Enchantment$", "", name)),
                         kind, mods, sites, vmt))
    for disp, parent, own, present in RUNTIME_STATUSES:
        b = pe.read(present, 4)
        if "status" not in kinds or parent not in vmts or not b or not any(b):
            continue                                    # not in this binary (vanilla, or undone)
        mods, sites = OrderedDict(), OrderedDict()
        for stat, slot in SLOTS.items():
            fn = own.get(stat) or pe.dw(vmts[parent] + slot)
            if not fn or (fn in base and stat not in own):
                continue
            val, imm, form = decode_getter(pe, fn)
            if val == 0 and not include_zero:
                continue
            mods[stat] = val
            sites[stat] = (fn, imm, form)
        out.append(Entry(parent + " (run-time copy)", disp, "status", mods, sites, None))
    out.sort(key=lambda e: (e.kind != "enchantment", e.display.lower()))
    return out


class Status(object):
    __slots__ = ("display", "id", "mode", "duration", "mods")

    def __init__(self, display, aid, mode, duration, mods):
        self.display, self.id, self.mode, self.duration, self.mods = display, aid, mode, duration, mods

    def lasts(self):
        """'3 days' / '1 combat turn' / 'battle' -- the unit card's own units."""
        if self.mode == 3:
            return "battle"
        if self.id in OWN_TURN_STATUSES and self.duration:
            n = self.duration - 1
            return "%d of its own turn%s" % (n, "" if n == 1 else "s")
        unit = MODE_NAMES.get(self.mode, "?")
        return "%d %s" % (self.duration, unit[:-1] if self.duration == 1 else unit)

    def __repr__(self):
        return "<status %s 0x%02X %s %s>" % (self.display, self.id, self.lasts(), dict(self.mods))


def _ctor_fields(pe, exports, cls):
    """(ability id, duration mode) from `<cls>.Create`: its `mov dword [reg+0xC], id` and
    `mov byte [reg+0x28], mode` stores. A constructor that sets no mode inherits its parent's,
    so the parent's Create is read for it. Raises when either cannot be found."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    cs = Cs(CS_ARCH_X86, CS_MODE_32)
    vmts = pe.all_vmts()
    aid = mode = None
    cur = cls
    while cur and (aid is None or mode is None):
        va = next((v for n, v in exports.items() if n.endswith("." + cur + ".Create")), None)
        if va is not None:
            for ins in cs.disasm(pe.read(va, 0x140), va):
                if ins.mnemonic == "ret":
                    break
                if ins.mnemonic != "mov" or ", " not in ins.op_str:
                    continue
                dst, src = ins.op_str.split(", ", 1)
                if not src.startswith("0x") and not src.isdigit():
                    continue
                if aid is None and dst.startswith("dword ptr [") and dst.endswith(" + 0xc]"):
                    aid = int(src, 0)
                if mode is None and dst.startswith("byte ptr [") and dst.endswith(" + 0x28]"):
                    mode = int(src, 0)
        par = pe.parent(vmts[cur]) if cur in vmts else None
        cur = pe.clsname(par) if par else None
    if aid is None or mode is None:
        raise ValueError("%s.Create: id %s, mode %s -- teach _ctor_fields its form" % (cls, aid, mode))
    return aid, mode


def statuses(path=None):
    """-> [Status] for every temporary status in the binary: the TDurationAbility classes, the
    run-time copies (RUNTIME_STATUSES) and the bare instances (EXTRA_STATUSES). Id and mode come
    from each constructor, the length from its +0x110 getter, the modifiers from extract()."""
    pe = _PE(path or DLL)
    vmts, exports = pe.all_vmts(), pe.exports()
    out = []
    for x in extract(path, include_zero=True, kinds=("status",)):
        if x.vmt is not None:
            aid, mode = _ctor_fields(pe, exports, x.cls)
            dur = decode_getter(pe, pe.dw(x.vmt + VMT_TOTAL_DURATION))[0]
        else:
            aid, mode, dva = RUNTIME_STATUS_META[x.display]
            dur = decode_getter(pe, dva)[0] if dva else None
        out.append(Status(x.display, aid, mode, dur, x.mods))
    for disp, aid, mode, durcls, present in EXTRA_STATUSES:
        b = pe.read(present, 4)
        if not b or not any(b):
            continue                                    # not in this binary (vanilla, or undone)
        dur = decode_getter(pe, pe.dw(vmts[durcls] + VMT_TOTAL_DURATION))[0] if durcls else None
        out.append(Status(disp, aid, mode, dur, OrderedDict()))
    out.sort(key=lambda s: s.display.lower())
    return out


def leadership_table(path=None):
    """-> {'ATK': [l1..l4], 'DEF': [l1..l4]}, the per-level bonus.

    ⚠ Two different storage schemes, and which one is live depends on the binary:
      * VANILLA reads flat 4-entry tables `LeadershipAttackProgression` @0x558E83E8 and
        `LeadershipDefenseProgression` @0x558E83EC (one value repeated -- Leadership had a single
        level).
      * ZIGGURAT's build_leadership4.py made it a real 4-level ability and repointed both getters'
        disp32 at its own 5-byte tables in a code cave (0x5580F0C0 / 0x5580F0C8, index = level, so
        entry 0 is unused padding).
    Reading the cave out of a pristine DLL yields zeros -- the cave is not there -- which would
    render a bogus "+0/+0/+0/+0" vanilla column. So: use the cave when it holds anything, else fall
    back to the vanilla progression tables.

    ⚠ The ramp is sliced to the ability's actual LEVEL CAP, read from the constructor
    (`mov dword [esi+0x28], N` @0x55766187, imm32 at +3). Vanilla caps Leadership at ONE level, so
    its table's entries 2..4 are unreachable -- printing the raw vanilla table as a four-step ramp
    would claim a progression the game never offered.
    """
    pe = _PE(path or DLL)
    cap = 4
    capb = pe.read(0x5576618A, 4)
    if capb and pe.read(0x55766187, 3) == b"\xC7\x46\x28":
        cap = max(1, min(8, struct.unpack("<I", capb)[0]))
    atk, dfn = pe.read(0x5580F0C0, 5), pe.read(0x5580F0C8, 5)
    if atk and dfn and (any(atk[1:5]) or any(dfn[1:5])):        # Ziggurat cave, index = level
        return OrderedDict([("ATK", list(atk[1:1 + cap])), ("DEF", list(dfn[1:1 + cap]))])
    va, vd = pe.read(0x558E83E8, 4), pe.read(0x558E83EC, 4)     # vanilla progression tables
    if va and vd and (any(va) or any(vd)):
        # the vanilla getters read `[level + table - 1]` (disp32 0x558E83E7 / 0x558E83EB), so
        # level 1 is entry 0 here, unlike the cave's index = level
        return OrderedDict([("ATK", list(va[0:cap])), ("DEF", list(vd[0:cap]))])
    return None


# Conditional bonuses: inline `add` sites in the strike builders, keyed by the instruction shape.
# ⚠ The immediate offset is NOT uniform -- it follows the full ModRM/SIB/disp of each encoding:
#     80 C3 nn          add bl, imm8                 -> imm at +2
#     80 04 24 nn       add byte [esp], imm8         -> imm at +3
#     80 44 24 dd nn    add byte [esp+dd], imm8      -> imm at +4  (the disp8 sits BEFORE it --
#                                                      reading +3 yields the displacement, not the
#                                                      value; that bug shipped once, hence this note)
#     83 43 04 nn       add dword [ebx+4], imm8      -> imm at +3
#     83 03 nn          add dword [ebx], imm8        -> imm at +2
# Several bonuses exist in MORE THAN ONE copy (different strike tables). All copies are listed so
# combat_boosts() can assert they agree -- a divergence means a partial re-tune.
#   name, stat, instruction VA, opcode prefix, immediate offset, sign[, live-if]
# `live-if` = (VA, bytes): the row is read only while those bytes are there. It marks a vanilla
# block that a Ziggurat hook jumps over -- its immediates stay on disk as dead code, so the row
# counts for the pristine DLL and not for the live one.
# ⚠ Cave addresses move whenever a cave body is regenerated longer or shorter, and a row whose
# opcode no longer matches is skipped SILENTLY: its bonus just vanishes from the manual. Re-read
# them with capstone after any change to cave_melee / cave_melee3 / cave_rng / monsterslay.py.
_MS_SDV_STOCK = (0x55766564, b"\xBA\x70\x00\x00\x00")   # build_monster_slaying.py's hook sites
_MS_CUS_STOCK = (0x55767904, b"\xBA\x70\x00\x00\x00")
_BOOSTS = [
    # --- MELEE branches. Each bonus is applied in up to three strike builders (StrikeDV and the
    #     two TMeleeRound tables); all copies are listed so a partial re-tune is caught.
    # Monster Slaying, vanilla: +ATK/+DAM in StrikeDV and CalculateUnitStrikes.
    ("Monster Slaying (melee)", "ATK", 0x5576658A, b"\x80\xC3",     2, +1, _MS_SDV_STOCK),
    ("Monster Slaying (melee)", "ATK", 0x5576792A, b"\x83\x03",     2, +1, _MS_CUS_STOCK),
    ("Monster Slaying (melee)", "DAM", 0x5576658D, b"\x80\x04\x24", 3, +1, _MS_SDV_STOCK),
    ("Monster Slaying (melee)", "DAM", 0x5576792D, b"\x83\x43\x04", 3, +1, _MS_CUS_STOCK),
    # Monster Slaying, Ziggurat (monsterslay.py): +DAM, and DEF as a `sub` from the Monster's ATK,
    # in cave_sdv, cave_cus, cave_melee and cave_melee3.
    ("Monster Slaying (melee)", "DAM", 0x5584F392, b"\x80\x04\x24", 3, +1),
    ("Monster Slaying (melee)", "DAM", 0x5584F3D2, b"\x83\x43\x04", 3, +1),
    ("Monster Slaying (melee)", "DAM", 0x5580E082, b"\x80\x44\x24", 4, +1),
    ("Monster Slaying (melee)", "DAM", 0x5580E132, b"\x83\x43\x04", 3, +1),
    ("Monster Slaying (melee)", "DEF", 0x5584F39A, b"\x80\xEB",     2, +1),
    ("Monster Slaying (melee)", "DEF", 0x5584F3DA, b"\x83\x2B",     2, +1),
    ("Monster Slaying (melee)", "DEF", 0x5580E08B, b"\x80\xEB",     2, +1),
    ("Monster Slaying (melee)", "DEF", 0x5580E13A, b"\x83\x2B",     2, +1),
    ("Assassin (melee)",        "ATK", 0x5580E0B0, b"\x80\xC3",     2, +1),
    ("Assassin (melee)",        "ATK", 0x5580E15B, b"\x83\x03",     2, +1),
    ("Assassin (melee)",        "DAM", 0x5580E0B3, b"\x80\x44\x24", 4, +1),
    ("Assassin (melee)",        "DAM", 0x5580E15E, b"\x83\x43\x04", 3, +1),
    ("Charge",                  "DAM", 0x55767872, b"\x83\x43\x04", 3, +1),
    ("Charge",                  "DAM", 0x55767BCA, b"\x83\x43\x04", 3, +1),
    ("Holy Champion (melee)",   "ATK", 0x55766522, b"\x80\xC3",     2, +1),
    ("Holy Champion (melee)",   "ATK", 0x557678C6, b"\x83\x03",     2, +1),
    ("Holy Champion (melee)",   "ATK", 0x55767C1A, b"\x83\x03",     2, +1),
    ("Holy Champion (melee)",   "DAM", 0x55766525, b"\x80\x04\x24", 3, +1),
    ("Holy Champion (melee)",   "DAM", 0x557678C2, b"\x83\x43\x04", 3, +1),
    ("Holy Champion (melee)",   "DAM", 0x55767C1D, b"\x83\x43\x04", 3, +1),
    ("Unholy Champion (melee)", "ATK", 0x5576655D, b"\x80\xC3",     2, +1),
    ("Unholy Champion (melee)", "ATK", 0x55767901, b"\x83\x03",     2, +1),
    ("Unholy Champion (melee)", "ATK", 0x55767C55, b"\x83\x03",     2, +1),
    ("Unholy Champion (melee)", "DAM", 0x55766560, b"\x80\x04\x24", 3, +1),
    ("Unholy Champion (melee)", "DAM", 0x557678FD, b"\x83\x43\x04", 3, +1),
    ("Unholy Champion (melee)", "DAM", 0x55767C58, b"\x83\x43\x04", 3, +1),
    # --- RANGED branches, all four in build_ranged_slayers.py's cave at 0x5580E190.
    #     ⚠ In that cave body [esp] is DAMAGE and [esp+8] is ATTACK (operand-swap trap, documented
    #     in the script). And `add byte [esp+8], imm8` = 80 44 24 dd nn -- disp8 BEFORE the value.
    ("Monster Slaying (ranged)", "DAM", 0x5580E1AB, b"\x80\x04\x24", 3, +1),
    ("Monster Slaying (ranged)", "DEF", 0x5580E1B3, b"\x80\x6C\x24", 4, +1),   # sub [esp+8]
    ("Holy Champion (ranged)",   "DAM", 0x5580E1F6, b"\x80\x04\x24", 3, +1),
    ("Holy Champion (ranged)",   "ATK", 0x5580E1FA, b"\x80\x44\x24", 4, +1),
    ("Unholy Champion (ranged)", "DAM", 0x5580E234, b"\x80\x04\x24", 3, +1),
    ("Unholy Champion (ranged)", "ATK", 0x5580E238, b"\x80\x44\x24", 4, +1),
    ("Assassin (ranged)",        "DAM", 0x5580E27F, b"\x80\x04\x24", 3, +1),
    ("Assassin (ranged)",        "ATK", 0x5580E283, b"\x80\x44\x24", 4, +1),
    # Parry SUBTRACTS from the attacker's attack, so its immediate is reported negated.
    ("Parry",           "ATK", 0x55767889, b"\x83\x2B",     2, -1),
    ("Parry",           "ATK", 0x55767BE1, b"\x83\x2B",     2, -1),
    # Invisible target, attacker WITHOUT True Vision -- also subtractions. Melee and ranged carry
    # different penalties, so they are separate rows. ⚠ the ranged site is
    # `sub byte [esp+4], imm8` = 80 6C 24 dd nn: a disp8 sits before the immediate (offset 4).
    ("Invisible target (melee)",  "ATK", 0x5580E396, b"\x80\xEB",     2, -1),
    ("Invisible target (melee)",  "ATK", 0x5580E3D6, b"\x83\x2B",     2, -1),
    ("Invisible target (ranged)", "ATK", 0x5580E428, b"\x80\x6C\x24", 4, -1),
]


def combat_boosts(path=None, strict=True):
    """-> OrderedDict(name -> {stat: value}) for the conditional melee bonuses.

    Every bonus is read from ALL its known copies; with strict=True a disagreement raises rather
    than silently reporting whichever copy happened to be read last."""
    pe = _PE(path or DLL)
    seen = OrderedDict()
    for name, stat, va, opc, ioff, sign, *live_if in _BOOSTS:
        if live_if and pe.read(live_if[0][0], len(live_if[0][1])) != live_if[0][1]:
            continue                       # hooked out: dead code, not the value the game uses
        b = pe.read(va, ioff + 1)
        if b is None or not b.startswith(opc):
            continue                       # shape moved -- report nothing rather than a wrong number
        v = b[ioff]
        seen.setdefault((name, stat), []).append((va, sign * (v - 0x100 if v > 0x7F else v)))
    out = OrderedDict()
    for (name, stat), copies in seen.items():
        vals = {v for _va, v in copies}
        if len(vals) != 1 and strict:
            raise ValueError("%s %s disagrees across copies: %s -- a partial re-tune"
                             % (name, stat, ", ".join("%08X=%+d" % c for c in copies)))
        out.setdefault(name, OrderedDict())[stat] = copies[0][1]
    return out


def main():
    print("unit enchantments / passive stat modifiers, read from %s\n" % os.path.basename(DLL))
    for e in extract():
        mods = "  ".join("%s %+d" % (k, v) for k, v in e.mods.items())
        print("  %-22s %-28s %s" % (e.display, mods, e.cls))
    lt = leadership_table()
    if lt:
        print("\n  %-22s %s" % ("Leadership (by level)",
              "  ".join("%s %s" % (k, "/".join("+%d" % x for x in v)) for k, v in lt.items())))
    cb = combat_boosts()
    if cb:
        print("\n  conditional combat boosts:")
        for nm, mods in cb.items():
            print("    %-20s %s" % (nm, "  ".join("%s %+d" % (k, v) for k, v in mods.items())))


if __name__ == "__main__":
    main()
