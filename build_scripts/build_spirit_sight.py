#!/usr/bin/env python
r"""
build_spirit_sight.py -- Spirit Sight (Life/Cosmos, dual tier 2): a new unit-enchantment spell
that grants one unit True Seeing and +2 vision range.  AoWEPACK.dpl.

Owner's design (2026-12-15): name Spirit Sight; Life/Cosmos, tier 2; 20 mana / 5 upkeep; effect
True Seeing and +2 vision range.  The +2 is two Vision levels in the sight calculation
(sight = 3 + Vision + 2) before the underground/no-Night-Vision halving, so it stacks with the
unit's own Vision and extends TrueVisionRange (True Seeing's range).  The spell is never
researched: build_dual_sphere.py's TABLE gets the row (143, LIFE, COSMOS) in the companion script,
and the turn-start grant gives it once Life 2 and Cosmos 2 are known.

THE SITES
  R  reg spell   0x557E8CB3  RegisterUnitSpells' first free `call RegisterSpell` (TDispelMagic)
  A  reg ench    0x557BC214  RegisterPassiveAbilities' first free `call RegisterAbility`
  E  execute     the shared TEnchantWeapon.ExecuteSpell's two `mov edx,0x9A` sites already call
                 build_satchels.py's sel cave; since 2026-12-15 that cave also maps spell 143 to
                 enchantment 0xD1 (SPIRIT_ID/SPIRIT_ENCH).  The new spell's per-instance VMT copy
                 overrides only +0x9C ValidTargetUnit; +0xB4 stays the shared ExecuteSpell.
  S  sight       0x55780F06 (TAbstractUnit.VisibilityRange) and 0x55724AE2
                 (TCombatUnit.GetVisibilityRange): the two `call [ecx+0x144]` Vision-level reads.
  P  projection  0x5574E0BC (TCustomAbilityList.SetAbSet): while the enchantment bit 0xD1 is on,
                 True Seeing (0x29) is on; on clearing 0xD1, True Seeing is cleared only when the
                 unit has no backing ability-data (innate/item True Seeing is kept).

NEW IDS: spell 143 (Spells.pfs record 153), enchantment ability 0xD1 (Ability.pfs record 219).
The next-free values were checked against the live PFS before the build.  0xD1 is above the
highest ability 0xD0, so both ability-id ceiling LADDERs are bumped separately (0xD1 -> 0xD2).
Spell 143 is inside the relocated SpellTypes range 131-511.

THE SPELL OBJECT
  A TEnchantWeapon instance created at RegisterUnitSpells' free call, name "Spirit Sight", id 143,
  mana 20, research 160 (the dual tier-3 pricing figure), upkeep 5, sphere 7 (dual), tier 2,
  level 3 (a dual tier-2 enchantment resists Dispel as a single tier-3 one).  Its VMT is replaced
  by a GetMem copy whose +0x9C slot is our ValidTargetUnit cave, whose parent is the original
  TEnchantWeapon VMT, and whose other slots (including +0xB4 ExecuteSpell) are the original.
  The ValidTargetUnit cave refuses a unit that already has ability 0xD1; it deliberately does not
  use TEnchantWeapon's base check (which also refuses units with Strike/Enchanted Weapon).

THE ENCHANTMENT ABILITY
  E 0xD1 is a base TUnitEnchantmentAbility (VMT 0x55722364, Create 0x55765518) with no VMT copy:
  its own Expand/Remove set/clear the 0xD1 bit through SetAbSet, and the projection cave adds and
  removes True Seeing.  The ability data is the normal enchantment record (level 3 from the spell).
  The shared TEnchantWeapon.ExecuteSpell's sel cave (build_satchels.py) applies E for spell 143
  instead of Enchant Weapon's 0x9A.

SIGHT +2
  The sight cave replaces each Vision-level read with: original GetAbilityLevel(unit, 0x40), then
  GetAbilityEnabled(0xD1) on the unit; if true, +2.  It does not alter the ability's displayed
  Vision level.  Both getters add the base 3 after this, then apply the underground halving, so
  the bonus behaves exactly as two more Vision levels; TrueVisionRange (which returns
  VisibilityRange for a True Seeing holder) gets it too.  Unknown/unregistered marker -> no bonus.

COUPLINGS
  * build_dual_sphere.py's TABLE must get (143, LIFE, COSMOS); its 2026-12-15 change already
    counts all seven spheres and gives Cosmos no opposite.
  * build_satchels.py's sel cave must keep the 143 -> 0xD1 branch (added 2026-12-15).  Undo
    build_satchels.py only after this script: without the branch spell 143 would apply Enchant
    Weapon's 0x9A.
  * build_battlecast_unitspells.py / build_spell_unit_target.py / build_combatlog_actions.py know
    the spell id; build_tcablist_ceiling.py and build_abilityid_ceilings.py the ability id.
  * The ability name is in re_tools/ability_names.py; the spell/ability PFS records are
    build_spirit_sight_pfs.py's.
  * The book icon is 193: the AoWx Magic Sight eye on Ziggurat's Life/Cosmos yin-yang (Life left,
    Cosmos right; build_dual_spell_icons.py + spirit_sight_icon.json).  The cast overlay is the
    AoWx Magic Sight cast FX (build_spirit_sight_pfs.py + spirit_sight_castfx.ilb); the side image
    is still Enchant Weapon's.

Slot 0x558C9000-0x558C97FF, exclusive.  PIC.  No RNG, no BSS.  Surgical --undo.

    python build_scripts/build_spirit_sight.py           dry run + state
    python build_scripts/build_spirit_sight.py --apply
    python build_scripts/build_spirit_sight.py --undo
"""
import os, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run
from piccave import pic, ansistr

SPELL, ABIL = 143, 0xD1
SPELL_NAME, ABIL_NAME = "Spirit Sight", "Spirit Sight"
MANA, RESEARCH, UPKEEP, SPHERE, TIER, LEVEL = 20, 160, 5, 7, 2, 3
SLOT = (0x558C9000, 0x558C9800)

VTU_CAVE = 0x558C9080
REG_SPELL_CAVE, REG_ENCH_CAVE = 0x558C9100, 0x558C9300
SETAB_CAVE, SIGHT_CAVE = 0x558C9400, 0x558C9700

REGISTER_SPELL = 0x55779B40
REGISTER_ABIL = 0x55750238
LSTRASG = 0x55701150
GETMEM = 0x55701008
EW_CELL, EW_CREATE = 0x557E575C, 0x557E6D98
TUEA_VMT, TUEA_CREATE = 0x55722364, 0x55765518
EW_VMT = 0x557E579C
EW_VMT_NEG, EW_VMT_LEN = 0x40, 0xC4
GETABILITYDATA = 0x5574F1C4
GET_ABILITY_LEVEL = 0x144
GET_ABILITY_ENABLED = 0x148
TRUE_SEEING = 0x29
SETAB_LO, SETAB_HI = 0x5574E0BC, 0x5574E0E0
SETAB_GROW, SETAB_RESUME = 0x5574E0D0, 0x5574E0C1

# site: (va, vanilla, function lo, hi, kind)
SITES = {
    "reg_spell": (0x557E8CB3, bytes.fromhex("e8880ef9ff"), 0x557E8C84, 0x557E8E44, "call"),
    "reg_ench":  (0x557BC214, bytes.fromhex("e81f40f9ff"), 0x557BC1CC, 0x557BCFCC, "call"),
    "setab":     (0x5574E0BC, bytes.fromhex("3b500c730f"), SETAB_LO, SETAB_HI, "jmp"),
    "sight_strat": (0x55780F06, bytes.fromhex("ff9144010000"), 0x55780EF8, 0x55780F80, "call6"),
    "sight_combat": (0x55724AE2, bytes.fromhex("ff9144010000"), 0x55724AD0, 0x55724B28, "call6"),
}


class Asm:
    """The AoWx Magic Sight stage-4 helper: labels, rel32/rel8 fixups, no PIC anchors."""
    def __init__(self, base):
        self.base = base
        self.buf = bytearray()
        self.labels = {}
        self.rel32 = []
        self.rel8 = []

    def here(self):
        return self.base + len(self.buf)

    def label(self, n):
        self.labels[n] = self.here()

    def db(self, *b):
        self.buf += bytes(b)

    def dd(self, v):
        self.buf += (v & 0xFFFFFFFF).to_bytes(4, "little")

    def call(self, lab):
        self.db(0xE8)
        self.rel32.append((len(self.buf), lab))
        self.buf += b"\0\0\0\0"

    def call_abs(self, va):
        self.db(0xE8)
        self.rel32.append((len(self.buf), ("#", va)))
        self.buf += b"\0\0\0\0"

    def jmp(self, lab):
        self.db(0xE9)
        self.rel32.append((len(self.buf), lab))
        self.buf += b"\0\0\0\0"

    def jmp_abs(self, va):
        self.db(0xE9)
        self.rel32.append((len(self.buf), ("#", va)))
        self.buf += b"\0\0\0\0"

    def jae_abs(self, va):
        self.db(0x0F, 0x83)
        self.rel32.append((len(self.buf), ("#", va)))
        self.buf += b"\0\0\0\0"

    def jnz8(self, lab):
        self.db(0x75)
        self.rel8.append((len(self.buf), lab))
        self.db(0)

    def je8(self, lab):
        self.db(0x74)
        self.rel8.append((len(self.buf), lab))
        self.db(0)

    def set_bit(self, aid):
        self._bit(aid, 1)

    def clr_bit(self, aid):
        self._bit(aid, 0)

    def _bit(self, aid, flag):
        # SetAbSet(eax=self=ebx, edx=aid, cl=flag) via the original body (tramp).
        self.db(0x8B, 0xC3)
        self.db(0xBA)
        self.dd(aid)
        if flag:
            self.db(0xB1, 0x01)
        else:
            self.db(0x32, 0xC9)
        self.call("tramp")

    def clr_if_no_data(self, aid, skip):
        # GetAbilityData(unit=ebx, aid)==nil -> clear.
        self.db(0x8B, 0xC3)
        self.db(0xBA)
        self.dd(aid)
        self.call_abs(GETABILITYDATA)
        self.db(0x85, 0xC0)
        self.jnz8(skip)
        self.clr_bit(aid)
        self.label(skip)

    def resolve(self):
        for off, lab in self.rel32:
            tgt = lab[1] if isinstance(lab, tuple) else self.labels[lab]
            self.buf[off:off + 4] = (tgt - (self.base + off + 4)).to_bytes(4, "little", signed=True)
        for off, lab in self.rel8:
            rel = self.labels[lab] - (self.base + off + 1)
            assert -128 <= rel <= 127, "rel8 %s" % lab
            self.buf[off] = rel & 0xFF


def root_bytes(va, n):
    root = os.path.join(os.path.dirname(P.GAME), "AoWEPACK.dpl")
    d = open(root, "rb").read()
    return bytes(d[P.va2off(d, va):P.va2off(d, va) + n])


def live_bytes(va, n):
    d = open(P.TARGET, "rb").read()
    return bytes(d[P.va2off(d, va):P.va2off(d, va) + n])


def ew_vmt_copy():
    """EAX = the new TEnchantWeapon object, ECX = the PIC anchor.  Replaces its VMT by a GetMem
    copy (VMT_NEG before, VMT_LEN after; parent link to the original) and patches +0x9C
    ValidTargetUnit.  +0xB4 stays the original shared ExecuteSpell (whose sel cave handles 143)."""
    return f"""
        push eax
        push ecx
        mov  eax, {EW_VMT_NEG + EW_VMT_LEN:#x}
        call {GETMEM:#x}
        mov  edi, eax
        mov  esi, dword ptr [esp + 4]
        mov  esi, dword ptr [esi]
        push esi
        sub  esi, {EW_VMT_NEG:#x}
        mov  ecx, {(EW_VMT_NEG + EW_VMT_LEN) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        lea  edx, [eax + {EW_VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        pop  esi
        sub  esi, {EW_VMT_NEG:#x}
        mov  dword ptr [edx - 0x18], esi
        pop  ecx
        lea  esi, [ecx + {{VTU}}]
        mov  dword ptr [edx + 0x9c], esi
        pop  eax
        mov  dword ptr [eax], edx
    """


def build_reg_spell(va):
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        push ecx
        mov  eax, dword ptr [ecx + {{CELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {EW_CREATE:#x}
        pop  ecx
        push ecx
        push eax
        lea  edx, [ecx + {{NAME}}]
        add  eax, 8
        call {LSTRASG:#x}
        pop  eax
        pop  ecx
        mov  dword ptr [eax + 0x10], {SPELL:#x}
        mov  dword ptr [eax + 0x14], {MANA}
        mov  dword ptr [eax + 0x18], {RESEARCH}
        mov  dword ptr [eax + 0x1c], {UPKEEP}
        mov  byte ptr [eax + 0x20], {SPHERE}
        mov  byte ptr [eax + 0x21], {TIER}
        mov  byte ptr [eax + 0x3c], {LEVEL}
        {ew_vmt_copy()}
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "ecx",
               {"CELL": EW_CELL, "NAME": ("TAIL", 8),
                "VTU": VTU_CAVE}, ansistr(SPELL_NAME))


def build_reg_ench(va):
    src = f"""
        call {REGISTER_ABIL:#x}
        push esi
        push edi
        {{ANC}}
        push ecx
        lea  eax, [ecx + {{VMT}}]
        xor  ecx, ecx
        mov  dl, 1
        call {TUEA_CREATE:#x}
        pop  ecx
        push ecx
        push eax
        lea  edx, [ecx + {{NAME}}]
        add  eax, 8
        call {LSTRASG:#x}
        pop  eax
        pop  ecx
        mov  dword ptr [eax + 0x0c], {ABIL:#x}
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER_ABIL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "ecx", {"VMT": TUEA_VMT, "NAME": ("TAIL", 8)}, ansistr(ABIL_NAME))


def build_vtu(va):
    return asm(f"""
        push ebx
        push esi
        mov  esi, ecx
        mov  eax, esi
        mov  edx, {ABIL:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {GET_ABILITY_ENABLED:#x}]
        test al, al
        jne  v_no
        mov  al, 1
        jmp  v_out
    v_no:
        xor  eax, eax
    v_out:
        pop  esi
        pop  ebx
        ret
    """, va)


def build_sight(va):
    # Called at 0x55780F06 and 0x55724AE2 where eax=unit, edx=0x40, ecx=unit.VMT.
    return asm(f"""
        push ebx
        push esi
        push edi
        mov  ebx, eax
        call dword ptr [ecx + {GET_ABILITY_LEVEL:#x}]
        mov  esi, eax
        mov  eax, ebx
        mov  edx, {ABIL:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {GET_ABILITY_ENABLED:#x}]
        test al, al
        je   s_out
        add  esi, 2
    s_out:
        mov  eax, esi
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def build_setab(va):
    a = Asm(va)
    a.db(0x81, 0xFA)
    a.dd(ABIL)                                  # cmp edx, 0xD1
    a.je8("handle")
    a.label("vanilla")
    a.jmp("tramp")
    a.label("handle")
    a.db(0x84, 0xC9)                            # test cl,cl
    a.je8("clearing")
    a.db(0x53)                                  # push ebx
    a.db(0x8B, 0xD8)                            # mov ebx,eax
    a.set_bit(ABIL)                             # the enchantment bit itself
    a.set_bit(TRUE_SEEING)                      # True Seeing
    a.db(0x5B)                                  # pop ebx
    a.db(0xC3)
    a.label("clearing")
    a.db(0x53)
    a.db(0x8B, 0xD8)
    a.clr_bit(ABIL)
    a.clr_if_no_data(TRUE_SEEING, "skip_ts")
    a.db(0x5B)
    a.db(0xC3)
    a.label("tramp")
    a.db(0x3B, 0x50, 0x0C)                      # cmp edx,[eax+0xc]
    a.jae_abs(SETAB_GROW)
    a.jmp_abs(SETAB_RESUME)
    a.resolve()
    assert va + len(a.buf) <= SLOT[1], "cave overflow"
    return bytes(a.buf)


CAVES = [
    ("vtu", VTU_CAVE, build_vtu(VTU_CAVE)),
    ("reg_spell", REG_SPELL_CAVE, build_reg_spell(REG_SPELL_CAVE)),
    ("reg_ench", REG_ENCH_CAVE, build_reg_ench(REG_ENCH_CAVE)),
    ("setab", SETAB_CAVE, build_setab(SETAB_CAVE)),
    ("sight", SIGHT_CAVE, build_sight(SIGHT_CAVE)),
]


def cave_at(va):
    for _n, v, b in CAVES:
        if v == va:
            return b
    raise KeyError(va)


# hooks: reg_spell/reg_ench call the caves; the setter entry jmps; the sight calls become call5+nop
HOOKS = []
for _n, (va, van, _flo, _fhi, kind) in SITES.items():
    if kind == "call":
        cave = REG_SPELL_CAVE if _n == "reg_spell" else REG_ENCH_CAVE
        new = b"\xE8" + struct.pack("<i", cave - (va + 5))
    elif kind == "call6":
        new = b"\xE8" + struct.pack("<i", SIGHT_CAVE - (va + 5)) + b"\x90"
    else:
        new = jmp_to(va, SETAB_CAVE, 5)
    HOOKS.append((va, van, new))
INTERIOR = [(va, va + len(van), flo, fhi) for _n, (va, van, flo, fhi, _k) in SITES.items()]


def checks():
    d = open(P.TARGET, "rb").read()
    u = lambda b, v: struct.unpack_from("<I", b, P.va2off(b, v))[0]
    # the TEnchantWeapon class and the two overridden slots
    assert u(d, EW_CELL) == EW_VMT, "TEnchantWeapon classref moved"
    cn = u(d, EW_VMT - 0x20) - EW_VMT
    assert cn == EW_VMT_LEN, "TEnchantWeapon VMT length %#x" % cn
    assert u(d, EW_VMT + 0x9C) == 0x557E6ED0, "ValidTargetUnit slot moved"
    assert u(d, EW_VMT + 0xB4) == 0x557E6E60, "ExecuteSpell slot moved"
    # the shared TEnchantWeapon.ExecuteSpell must select E 0xD1 for spell 143.  Since 2026-12-15
    # that is build_satchels.py's sel cave (both ability-id sites point at it); its 143 branch
    # is the same one build_combatlog_actions.py's sel_cave reader parses.
    sel_targets = set()
    for site in (0x557E6E81, 0x557E6E94):
        b = live_bytes(site, 5)
        assert b[0] == 0xE8, "TEnchantWeapon.ExecuteSpell's sel call site %08X changed" % site
        sel_targets.add(site + 5 + struct.unpack_from("<i", b, 1)[0])
    assert len(sel_targets) == 1, "the two ExecuteSpell sel calls diverge"
    sel = sel_targets.pop()
    selc = live_bytes(sel, 0x40)
    assert bytes.fromhex("817b108f000000") in selc and bytes.fromhex("bad1000000") in selc, \
        "build_satchels.py's sel cave lacks the Spirit Sight 143 -> 0xD1 branch"
    # SetAbSet prologue / trampoline targets
    assert root_bytes(SETAB_LO, 5) == bytes.fromhex("3b500c730f"), "SetAbSet root entry changed"
    assert root_bytes(SETAB_RESUME, 4) == bytes.fromhex("8b400808"), "SetAbSet root resume changed"
    assert root_bytes(SETAB_GROW, 4) == bytes.fromhex("50525142"), "SetAbSet root grow changed"
    # sight call sites
    for _n in ("sight_strat", "sight_combat"):
        va, van, _flo, _fhi, _k = SITES[_n]
        assert root_bytes(va, 6) == van, "sight call site %08X root changed" % va
    # free registration sites
    for _n in ("reg_spell", "reg_ench"):
        va, van, _flo, _fhi, _k = SITES[_n]
        assert root_bytes(va, 5) == van, "registration site %08X root changed" % va


if __name__ == "__main__":
    checks()
    run("build_spirit_sight -- Spirit Sight (Life/Cosmos, True Seeing +2 sight)",
        HOOKS, CAVES, SLOT, INTERIOR)
