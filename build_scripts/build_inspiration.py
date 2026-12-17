#!/usr/bin/env python
r"""
build_inspiration.py -- Inspiration, the Life/Air dual tier-1 unit enchantment: the enchanted unit
gains 4 XP at the start of each of its owner's turns, a hero 8.  AoWEPACK.dpl.  Owner's design
2026-11-09 (05-spells-added.md, "Life/Air: Inspiration"): 10 mana, upkeep 3, Life/Air tier 1; the
XP figures are the owner's Planned Spells entry.  Data: build_inspiration_pfs.py.  Battle casting:
build_battlecast_unitspells.py + build_spell_unit_target.py.

TWO REGISTRATIONS (package init -- prove by launching the exe)
  spell 132  a TStoneSkin INSTANCE (classref cell 0x557E5624, Create 0x557E6C2C): name
             "Inspiration", id 132, mana 10, research 80 (the single tier-2 figure: it prices Wizard's
             Tower offers), upkeep [+0x1C] 3, sphere 7 (dual: build_dual_sphere.py's TABLE holds
             Life+Air), tier 1, enchantment level [+0x3C] 2 (dual tier + 1).  Stone Skin's ctor
             leaves the combat flag [+0xC] = 3 and the AI target score [+0x40] = 200.  Its RUN-TIME
             VMT copy (GetMem, VMT-0x40..+0xC4, parent = TStoneSkin) has its own
               +0x9C ValidTargetUnit  cave_vtu
               +0xB4 ExecuteSpell     cave_exec
             so none of build_regen_spell.py's hooks inside TStoneSkin's methods is reached.
             Spliced at RegisterUnitSpells' last direct `call RegisterSpell` 0x557E8DC7 (EBX = the
             control), replayed first.  Spells.pfs record 142.
  E 0x85     the enchantment "Inspiration": a TUnitEnchantmentAbility INSTANCE (base ctor
             0x55765518; type 4, mask 0) with a run-time VMT copy (VMT-0x40..+0x120, parent = the
             original) whose +0xAC NewTurn is cave_nt.  Dispellable, counted by Magebane, upkeep
             through the Magic window, as every unit enchantment.  Spliced at
             RegisterPassiveAbilities' last direct `call RegisterAbility` 0x557BCB87.  Ability.pfs
             record 143.  Id 0x85: a nil registry slot below 0xCD (its data record's save tag
             0x32 + id fits a byte); no Ability.pfs record, no registration, and abquery.py finds
             no query for it in AoWEPACK, AoWTCPCK or AoWz.exe (2026-11-09).

THE TARGET  cave_vtu (EAX = the spell, ECX = the unit; AL; plain ret): TUnitSpell.ValidTargetUnit,
  then refuse a unit already holding 0x85 (+0x148) and a unit that cannot gain XP (amount = 0).
  Stone Skin's AI casts it through TUnitSpell.AIRetrieveOptimalTargetUnit, which asks +0x9C: the
  highest-level unit of the army that is no war machine and can still gain XP.

THE CAST  cave_exec: TStoneSkin.ExecuteSpell (0x557E6CF4) instruction for instruction, with 0x85:
  ValidTargetUnit (+0x9C), ExpandAbility (unit +0x94), then on the enchantment's data object
  ([GetAbilityData+0x10]) upkeep (+0x54, the spell's [+0x1C]), the casting player (+0x58, the
  caster's [+0x24]) and the level ([+0x14] := the spell's [+0x3C]).  ret 8.

THE GAIN  cave_nt (EAX = the ability, EDX = the owner, CL = the player whose turn starts).
  TPlayerControl.NewTurn broadcasts 0x20020002 for EVERY player; TAbstractUnit.MsgProc runs
  TAbilityOwner.TriggerNewTurn (each held ability's +0xAC) first, then the unit's own NewTurn
  (+0x13C).  So: on the owner's own turn (CL == [unit+0x24], the test TAbstractUnit.NewTurn and
  THero.NewTurn make), `grant`, then TUnitEnchantmentAbility.NewTurn (0x55765A50), the vanilla
  countdown.  A hero's level-up check (ValidateHeroUpgrade, from THero.NewTurn) runs after, the same
  turn.
  amount (EAX = the unit -> EDX): THero (TLeader included) below GetLevelMax -> 8; TUnit below the
  200 XP cap (TUnit.SetExperience's clamp, build_mentor.py's cave_xp) -> 4; else 0.  A hero at the
  maximum level gets nothing, as vanilla's per-turn hero XP stops there.
  grant: XP := GetExperience (+0x15C) + amount through SetExperience (+0x160), which clamps, re-derives
  the medal and calls Changed (Mentor's bit included).

RNG: none (no draw; every gate is replicated state, and the message runs on every peer).
Slot 0x558DC000-0x558DC7FF, exclusive.  PIC (call/pop anchors; rel32 into the package).  Surgical
--undo.

    python build_scripts/build_inspiration.py            dry run + state
    python build_scripts/build_inspiration.py --apply
    python build_scripts/build_inspiration.py --undo
    python build_scripts/build_inspiration.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 132, "Inspiration"
ENCH, ENCH_NAME = 0x85, "Inspiration"
MANA, RESEARCH, UPKEEP, SPHERE, TIER, LEVEL = 10, 80, 3, 7, 1, 2
XP_UNIT, XP_HERO, UNIT_CAP = 4, 8, 200
LIFE, AIR = 1, 4
SLOT = (0x558DC000, 0x558DC800)

REGISTER_ABIL, REGISTER_SPELL = 0x55750238, 0x55779B40
LSTRASG, GETMEM, ISCLASS = 0x55701150, 0x55701008, 0x557010C0
TUEA_CREATE, TUEA_VMT, TUEA_NEWTURN, TUEA_LEN = 0x55765518, 0x55722364, 0x55765A50, 0x120
SS_CELL, SS_CREATE, SS_VMT, SS_LEN = 0x557E5624, 0x557E6C2C, 0x557E5664, 0xC4
SS_EXEC, SS_VTU = 0x557E6CF4, 0x557E6D64
UNITSPELL_VTU, GETABILITYDATA = 0x5577ACAC, 0x5574F1C4
THERO_VMT, TUNIT_VMT = 0x55711FEC, 0x55710CAC
HERO_GETLEVEL, HERO_GETLEVELMAX = 0x55787740, 0x55787628
SETXP_CLAMP = 0x557828C5                    # TUnit.SetExperience: `cmp edi,imm32`, or a jmp to it
VMT_NEG = 0x40
SLOT_NEWTURN, SLOT_VTU, SLOT_EXEC = 0xAC, 0x9C, 0xB4
V_EXPAND, V_ABENABLED, V_GETXP, V_SETXP = 0x94, 0x148, 0x15C, 0x160

SITES = {   # name: (va, vanilla bytes, function lo, hi)
    "reg_ench":  (0x557BCB87, None, 0x557BC1CC, 0x557BCFCC),
    "reg_spell": (0x557E8DC7, None, 0x557E8C84, 0x557E8E44),
}
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
SITES = {n: (va, call_to(va, REGISTER_ABIL if n == "reg_ench" else REGISTER_SPELL), lo, hi)
         for n, (va, _v, lo, hi) in SITES.items()}
A = {}


def c_amount(va):
    """EAX = a unit -> EDX = the XP Inspiration gives it now (0: it cannot gain)."""
    src = f"""
        push ebx
        push esi
        mov  esi, eax
        {{ANC}}
        mov  eax, esi
        lea  edx, [ebx + {{HERO}}]
        call {ISCLASS:#x}
        test al, al
        je   a_unit
        mov  eax, esi
        call {HERO_GETLEVEL:#x}
        movsx ebx, al
        mov  eax, esi
        call {HERO_GETLEVELMAX:#x}
        cmp  ebx, eax
        jge  a_none
        mov  edx, {XP_HERO}
        jmp  a_out
    a_unit:
        mov  eax, esi
        lea  edx, [ebx + {{UNIT}}]
        call {ISCLASS:#x}
        test al, al
        je   a_none
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_GETXP:#x}]
        cmp  eax, {UNIT_CAP}
        jge  a_none
        mov  edx, {XP_UNIT}
        jmp  a_out
    a_none:
        xor  edx, edx
    a_out:
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"HERO": THERO_VMT, "UNIT": TUNIT_VMT})


def c_grant(va):
    """EAX = a unit: XP += amount through the unit's own setter."""
    return asm(f"""
        push esi
        push edi
        mov  esi, eax
        call {A['amount']:#x}
        test edx, edx
        je   g_out
        mov  edi, edx
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_GETXP:#x}]
        lea  edx, [eax + edi]
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_SETXP:#x}]
    g_out:
        pop  edi
        pop  esi
        ret
    """, va)


def c_nt(va):
    """VMT +0xAC NewTurn (EAX = the ability, EDX = the owner, CL = the player whose turn starts)."""
    return asm(f"""
        cmp  cl, byte ptr [edx + 0x24]
        jne  n_go
        push eax
        push edx
        push ecx
        mov  eax, edx
        call {A['grant']:#x}
        pop  ecx
        pop  edx
        pop  eax
    n_go:
        jmp  {TUEA_NEWTURN:#x}
    """, va)


def c_vtu(va):
    """VMT +0x9C ValidTargetUnit (EAX = the spell, EDX passed through, ECX = the unit) -> AL."""
    return asm(f"""
        push ebx
        push esi
        mov  esi, ecx
        call {UNITSPELL_VTU:#x}
        test al, al
        je   v_no
        mov  eax, esi
        mov  edx, {ENCH:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_ABENABLED:#x}]
        test al, al
        jne  v_no
        mov  eax, esi
        call {A['amount']:#x}
        test edx, edx
        je   v_no
        mov  al, 1
        jmp  v_out
    v_no:
        xor  eax, eax
    v_out:
        pop  esi
        pop  ebx
        ret
    """, va)


def c_exec(va):
    """VMT +0xB4 ExecuteSpell: TStoneSkin.ExecuteSpell with 0x85 (EAX = the spell, EDX = the
    caster, ECX = the target, two stack arguments unused) -> AL; ret 8."""
    return asm(f"""
        push ebp
        mov  ebp, esp
        push ecx
        push ebx
        push esi
        push edi
        mov  esi, ecx
        mov  dword ptr [ebp - 4], edx
        mov  ebx, eax
        mov  ecx, esi
        mov  edx, dword ptr [ebp - 4]
        mov  eax, ebx
        mov  edi, dword ptr [eax]
        call dword ptr [edi + {SLOT_VTU:#x}]
        test al, al
        je   x_no
        mov  edx, {ENCH:#x}
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_EXPAND:#x}]
        test al, al
        je   x_yes
        mov  edx, {ENCH:#x}
        mov  eax, esi
        call {GETABILITYDATA:#x}
        mov  esi, dword ptr [eax + 0x10]
        mov  edx, dword ptr [ebx + 0x1c]
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x54]
        mov  eax, dword ptr [ebp - 4]
        mov  dl, byte ptr [eax + 0x24]
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x58]
        mov  al, byte ptr [ebx + 0x3c]
        mov  byte ptr [esi + 0x14], al
    x_yes:
        mov  al, 1
        jmp  x_out
    x_no:
        xor  eax, eax
    x_out:
        pop  edi
        pop  esi
        pop  ebx
        pop  ecx
        pop  ebp
        ret  8
    """, va)


def vmt_copy(length, slots):
    """Asm (build_satchels.py's): EAX = the new object, ECX = the anchor -> its VMT replaced by a
    GetMem copy of VMT-0x40..+length, `slots` = {offset: field} patched to anchor-relative
    addresses, parent = the original class.  Uses ESI, EDI, EDX."""
    pat = "\n".join(f"""
        lea  esi, [ecx + {{{name}}}]
        mov  dword ptr [edx + {off:#x}], esi""" for off, name in slots.items())
    return f"""
        push eax
        push ecx
        mov  eax, {VMT_NEG + length:#x}
        call {GETMEM:#x}
        mov  edi, eax
        mov  esi, dword ptr [esp + 4]
        mov  esi, dword ptr [esi]
        push esi
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + length) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        lea  edx, [eax + {VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        pop  esi
        sub  esi, {VMT_NEG:#x}
        mov  dword ptr [edx - 0x18], esi
        pop  ecx
        {pat}
        pop  eax
        mov  dword ptr [eax], edx
"""


def c_reg_ench(va):
    """Replays the displaced `call RegisterAbility` (EBX = the control), then builds 0x85."""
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
        mov  dword ptr [eax + 0xc], {ENCH:#x}
        {vmt_copy(TUEA_LEN, {SLOT_NEWTURN: "NT"})}
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER_ABIL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "ecx", {"VMT": TUEA_VMT, "NAME": ("TAIL", 8), "NT": A["nt"]},
               ansistr(ENCH_NAME))


def c_reg_spell(va):
    """Replays the displaced `call RegisterSpell` (EBX = the control), then builds spell 132."""
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        push ecx
        mov  eax, dword ptr [ecx + {{CELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {SS_CREATE:#x}
        pop  ecx
        push ecx
        push eax
        lea  edx, [ecx + {{NAME}}]
        add  eax, 8
        call {LSTRASG:#x}
        pop  eax
        pop  ecx
        mov  dword ptr [eax + 0x10], {SPELL_ID}
        mov  dword ptr [eax + 0x14], {MANA}
        mov  dword ptr [eax + 0x18], {RESEARCH}
        mov  dword ptr [eax + 0x1c], {UPKEEP}
        mov  byte ptr [eax + 0x20], {SPHERE}
        mov  byte ptr [eax + 0x21], {TIER}
        mov  byte ptr [eax + 0x3c], {LEVEL}
        {vmt_copy(SS_LEN, {SLOT_VTU: "VTU", SLOT_EXEC: "EXEC"})}
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "ecx", {"CELL": SS_CELL, "NAME": ("TAIL", 8), "VTU": A["vtu"],
                                "EXEC": A["exec"]}, ansistr(SPELL_NAME))


BUILDERS = [("amount", c_amount), ("grant", c_grant), ("nt", c_nt), ("vtu", c_vtu),
            ("exec", c_exec), ("reg_ench", c_reg_ench), ("reg_spell", c_reg_spell)]


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x400)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            A[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]

    def cname(vmt):
        p = P.va2off(d, u(vmt - 0x20))
        return d[p + 1:p + 1 + d[p]].decode()
    for vmt, name, length in ((TUEA_VMT, "TUnitEnchantmentAbility", TUEA_LEN),
                              (SS_VMT, "TStoneSkin", SS_LEN), (THERO_VMT, "THero", None),
                              (TUNIT_VMT, "TUnit", None)):
        if u(vmt - 0x40) != vmt or cname(vmt) != name:
            sys.exit("ABORT: %s's VMT moved" % name)
        if length is not None and u(vmt - 0x20) - vmt != length:
            sys.exit("ABORT: %s's VMT is not %#x bytes" % (name, length))
    if u(SS_CELL) != SS_VMT:
        sys.exit("ABORT: %08X is not TStoneSkin's class cell" % SS_CELL)
    if u(TUEA_VMT + SLOT_NEWTURN) != TUEA_NEWTURN:
        sys.exit("ABORT: TUnitEnchantmentAbility's NewTurn slot moved")
    if u(SS_VMT + SLOT_VTU) != SS_VTU or u(SS_VMT + SLOT_EXEC) != SS_EXEC:
        sys.exit("ABORT: TStoneSkin's ValidTargetUnit / ExecuteSpell slots moved")
    for va, want, what in (      # the vanilla ExecuteSpell cave_exec mirrors (sel sites aside)
            (0x557E6D0B, "ff979c000000", "ExecuteSpell's `call [edi+0x9c]`"),
            (0x557E6D1E, "ff9194000000", "ExecuteSpell's `call [ecx+0x94]` (ExpandAbility)"),
            (0x557E6D2F, call_to(0x557E6D2F, GETABILITYDATA).hex(), "ExecuteSpell's GetAbilityData call"),
            (0x557E6D34, "8b7010", "ExecuteSpell's `mov esi,[eax+0x10]`"),
            (0x557E6D3E, "ff5154", "ExecuteSpell's upkeep call"),
            (0x557E6D44, "8a5024", "ExecuteSpell's caster-player read"),
            (0x557E6D4B, "ff5158", "ExecuteSpell's player call"),
            (0x557E6D4E, "8a433c884614", "ExecuteSpell's level store"),
            (0x557E6D5F, "c20800", "ExecuteSpell's `ret 8`")):
        if rb(va, len(want) // 2).hex() != want:
            sys.exit("ABORT: %s is not at %08X" % (what, va))
    for name, (va, _van, _lo, _hi) in SITES.items():
        if rb(va - 2, 2) != b"\x8b\xc3":
            sys.exit("ABORT: `mov eax,ebx` is not before %s's site %08X" % (name, va))
    clamp = rb(SETXP_CLAMP, 6)              # the unit XP cap amount() assumes
    if clamp[0] == 0xE9:
        tgt = SETXP_CLAMP + 5 + struct.unpack("<i", clamp[1:5])[0]
        clamp = rb(tgt, 6)
    if clamp[:2] != b"\x81\xff" or struct.unpack("<I", clamp[2:])[0] != UNIT_CAP:
        sys.exit("ABORT: TUnit.SetExperience's clamp is not `cmp edi,%d` -- re-tune UNIT_CAP" % UNIT_CAP)
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else stores spell 132 or ability 0x85
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48):
                v = struct.unpack_from("<I", d, i + 3)[0]
                if (d[i + 2] == 0x10 and v == SPELL_ID) or (d[i + 2] == 0x0C and v == ENCH):
                    sys.exit("ABORT: %08X also stores %#x at +%#x" % (src, v, d[i + 2]))
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    nm = ability_names.names().get(ENCH)
    if nm not in (None, ENCH_NAME):
        sys.exit("ABORT: ability_names gives %#x the name %r" % (ENCH, nm))
    dual = rb(0x558B6000, 0x100)
    if not any(struct.unpack_from("<HBB", dual, k) == (SPELL_ID, LIFE, AIR) for k in range(0, 0xFC, 4)):
        print("  NOTE: build_dual_sphere.py's TABLE does not list spell %d as Life/Air yet" % SPELL_ID)


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    hooks, interior = [], []
    for name, (va, van, lo, hi) in SITES.items():
        hooks.append((va, van, call_to(va, A[name])))
        interior.append((va, va + len(van), lo, hi))
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    print("  slot used: %d of %d B" % (max(va + len(b) for _n, va, b in blobs) - SLOT[0],
                                       SLOT[1] - SLOT[0]))
    run("build_inspiration -- Inspiration, spell 132 + enchantment 0x85 (AoWEPACK)", hooks, blobs,
        SLOT, interior)


if __name__ == "__main__":
    main()
