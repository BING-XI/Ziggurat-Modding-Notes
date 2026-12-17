#!/usr/bin/env python
r"""
build_martyrs_flame.py -- Martyr's Flame, the Life/Fire dual tier-1 unit enchantment: when the enchanted
unit dies in a battle, it rises at once as a Fire Sprite that fights for the same side until the
battle ends.  AoWEPACK.dpl.  Owner's design 2026-11-17 (05-spells-added.md, "Life/Fire: Martyr's Flame
-- agreed design"): 8 mana, upkeep 0; research 80 (the figure every tier-1 dual spell uses).
Data: build_martyrs_flame_pfs.py.  Battle casting: build_battlecast_unitspells.py +
build_spell_unit_target.py.

TWO REGISTRATIONS (package init -- prove by launching the exe)
  spell 136  a TStoneSkin INSTANCE (Inspiration's recipe, build_inspiration.py): name "Martyr's Flame",
             id 136, mana 8, research 80, upkeep [+0x1C] 0, sphere 7 (dual: build_dual_sphere.py's
             TABLE holds Life+Fire), tier 1, enchantment level [+0x3C] 2 (dual tier + 1).  Stone
             Skin's ctor leaves the combat flag [+0xC] = 3 and the AI target score [+0x40] = 200.
             Its RUN-TIME VMT copy (GetMem, VMT-0x40..+0xC4, parent = TStoneSkin) has its own
               +0x9C ValidTargetUnit  cave_vtu   TUnitSpell.ValidTargetUnit, then refuse a unit
                                                 that already holds 0x87
               +0xB4 ExecuteSpell     cave_exec  TStoneSkin.ExecuteSpell with 0x87
             Spliced at RegisterUnitSpells' last direct `call RegisterSpell` 0x557E8DB0 (EBX = the
             control), replayed first.  Spells.pfs record 146.
  E 0x87     the enchantment "Martyr's Flame": a TUnitEnchantmentAbility INSTANCE (base ctor
             0x55765518), no VMT copy -- it does nothing itself; the death hook reads it.
             Dispellable, counted by Magebane, as every unit enchantment.  Spliced at
             RegisterPassiveAbilities' last direct `call RegisterAbility` 0x557BCB70.  Ability.pfs
             record 145.  Id 0x87: a nil registry slot (03-abilities-added.md, "Picking a free id"),
             no Ability.pfs record, no store of it as an id here, and re_tools/abquery.py finds no
             ability query for it in AoWEPACK, AoWTCPCK or AoWz.exe (2026-11-17); idladder.py hits
             only the generic class-info range ladders 0x85 and 0x86 hit.

THE RISE  D 0x557257A5  TCombatUnit.DestroyObject's KillUnit call (`mov eax,ebx / mov edx,[eax] /
  call [edx+0x138]`, 10 B; reached only in the dead branch with a strategic unit) -> jmp cave_death.
  Every unit death funnels through DestroyObject (build_combatlog_endings.py's G1 lists the callers;
  TFastCombatUnit.DestroyObject calls it directly, AoWTCPCK's TTacticalCombatUnit inherits it), so
  manual combat, auto-combat and replays (Play runs Execute) all come here, on every peer.
  cave_death (EBX = the combat object):
    1. marked := the dying unit holds 0x87 (+0x148, item-aware); player := its [+0x24].
    2. the displaced KillUnit, unchanged: the unit dies, its enchantments go, a hero is lost.
    3. stop unless marked, the object is dead (+0x47 bit 1) and the battle is not decided:
       ObjectDestroyed (just before) ran CheckTerminate, and TCombat.Terminate sets the byte
       [combat+0x34]; a sprite raised after that would change the result UpdateStatus records.
    4. live manual combat (cl_live): take the dying unit's name for the log line.
    5. Recall Spirit's raise (TRecallSpiritCA.Execute 0x557FA0D4), with Unitres 228 for 130:
       TAbstractUnit.Create(TUnit) / SetUnitResource(GetUnitResource(228)) / +0x16C the player /
       +0x94 ExpandAbility 0x82 Combat Resurrected (TCombatUnit.Finalize destroys it when the
       battle ends) / +0x184 Activate / the object's +0x134 SetUnit / +0x2C / SetStatus without
       the dead bit.  The side setter (+0x68) is left out: the sprite keeps the object's side.
       Before SetUnit, +0x28 AddRef on the dead unit: SetUnit releases it, and the callers above
       DestroyObject (ExecuteDamage's, a CA's) may still read it, as they would in vanilla, where
       a corpse holds its unit until the battle ends.  So each Martyr's Flame death leaves one killed,
       unregistered TUnit allocated until the program exits (a few hundred bytes).
    6. the log line "<unit> rises as a Fire Sprite (Martyr's Flame)" through build_combatlog_lib.py's
       cl_emit (after build_combatlog_endings.py's "is slain", printed at DestroyObject's entry).
  In manual combat AoWTCPCK's TTacticalCombatUnit.ExecuteDamage (0x00420250) asks IsDestroyed
  after the inherited ExecuteDamage returns; the object is alive again, so it takes the hit path:
  no corpse, and the unit's picture changes to the sprite (SetUnit -> UpdateUnitGFXResource).

RNG: none (no draw; every gate is replicated state).
Slot 0x558E1000-0x558E17FF, exclusive.  PIC (call/pop anchors; rel32 into the package).  Surgical
--undo.

FORWARD HAZARDS
  * cave_death calls build_combatlog_lib.py's cl_live / cl_name / cl_emit: undo this script before
    that one (its --undo refuses while callers exist).
  * Another feature hooking DestroyObject's KillUnit call (0x557257A5) must chain through
    cave_death, which replays it.  build_combatlog_endings.py owns the entry (0x557256F0).
  * A Martyr's Flame death in replays prints no line (cl_emit is live-only), and the replay's death
    line (build_combatlog_replays.py) sees the object alive after Play, so it prints none either.

    python build_scripts/build_martyrs_flame.py            dry run + state
    python build_scripts/build_martyrs_flame.py --apply
    python build_scripts/build_martyrs_flame.py --undo
    python build_scripts/build_martyrs_flame.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import aowepack_patch as P
from aowepack_patch import run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 136, "Martyr's Flame"
ENCH, ENCH_NAME = 0x87, "Martyr's Flame"
MANA, RESEARCH, UPKEEP, SPHERE, TIER, LEVEL = 8, 80, 0, 7, 1, 2
LIFE, FIRE = 1, 5                                       # build_dual_sphere.py's numbering
FIRE_SPRITE, SPIRIT, RESURRECTED = 228, 0x82, 0x82     # Unitres ids; ability 0x82
LINE = " rises as a Fire Sprite (Martyr's Flame)"
SLOT = (0x558E1000, 0x558E1800)

REGISTER_ABIL, REGISTER_SPELL = 0x55750238, 0x55779B40
LSTRASG, LSTRCAT, LSTRARRCLR, GETMEM = 0x55701150, 0x55701188, 0x55701148, 0x55701008
TUEA_CREATE, TUEA_VMT, TUEA_LEN = 0x55765518, 0x55722364, 0x120
SS_CELL, SS_CREATE, SS_VMT, SS_LEN = 0x557E5624, 0x557E6C2C, 0x557E5664, 0xC4
SS_EXEC, SS_VTU = 0x557E6CF4, 0x557E6D64
UNITSPELL_VTU, GETABILITYDATA = 0x5577ACAC, 0x5574F1C4
ABS_CREATE, SETUNITRES, GETUNITRES = 0x5577EB28, 0x55782BE4, 0x55785050
SETSTATUS = 0x557256BC
TUNIT_CELL, TUNIT_VMT = 0x55710C6C, 0x55710CAC
AOWHSSET, AOWHSSET_PTR = 0x558FA044, 0x558E92E8
CL_EMIT, CL_NAME, CL_LIVE = 0x5589AC00, 0x5589AC10, 0x5589AC20     # build_combatlog_lib.py
RECALL_EXEC = 0x557FA0D4
TERMINATE = 0x557274B8
VMT_NEG = 0x40
SLOT_VTU, SLOT_EXEC = 0x9C, 0xB4
V_EXPAND, V_ABENABLED = 0x94, 0x148
DEATH, DEATH_VAN, DEATH_OUT = 0x557257A5, bytes.fromhex("8bc38b10ff9238010000"), 0x557257AF

SITES = {   # name: (va, vanilla bytes, function lo, hi)
    "reg_ench":  (0x557BCB70, None, 0x557BC1CC, 0x557BCFCC),
    "reg_spell": (0x557E8DB0, None, 0x557E8C84, 0x557E8E44),
}
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
SITES = {n: (va, call_to(va, REGISTER_ABIL if n == "reg_ench" else REGISTER_SPELL), lo, hi)
         for n, (va, _v, lo, hi) in SITES.items()}
A = {}


def c_vtu(va):
    """VMT +0x9C ValidTargetUnit (EAX = the spell, EDX passed through, ECX = the unit) -> AL."""
    return P.asm(f"""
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
        mov  al, 1
        jmp  v_out
    v_no:
        xor  eax, eax
    v_out:
        pop  esi
        ret
    """, va)


def c_exec(va):
    """VMT +0xB4 ExecuteSpell: TStoneSkin.ExecuteSpell with 0x87 (EAX = the spell, EDX = the
    caster, ECX = the target, two stack arguments unused) -> AL; ret 8."""
    return P.asm(f"""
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


def c_death(va):
    """Entered by jmp from 0x557257A5 (EBX = the combat object, its strategic unit non-nil, ESI
    free); leaves by jmp 0x557257AF (`pop esi / pop ebx / ret`)."""
    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x10
        push esi
        push edi
        xor  eax, eax
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], eax
        mov  eax, dword ptr [ebx + 0x4c]
        movzx edx, byte ptr [eax + 0x24]
        mov  dword ptr [ebp - 0xc], edx
        mov  edx, {ENCH:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_ABENABLED:#x}]
        movzx eax, al
        mov  dword ptr [ebp - 0x10], eax
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x138]
        cmp  dword ptr [ebp - 0x10], 0
        je   d_out
        test byte ptr [ebx + 0x47], 1
        je   d_out
        mov  eax, dword ptr [ebx + 8]
        test eax, eax
        je   d_out
        cmp  byte ptr [eax + 0x34], 0
        jne  d_out
        call {CL_LIVE:#x}
        test eax, eax
        je   d_raise
        mov  eax, ebx
        lea  edx, [ebp - 8]
        call {CL_NAME:#x}
    d_raise:
        {{ANC}}
        mov  eax, dword ptr [edi + {{TUNIT}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ABS_CREATE:#x}
        mov  esi, eax
        mov  eax, dword ptr [edi + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x5c]
        mov  edx, {FIRE_SPRITE:#x}
        call {GETUNITRES:#x}
        mov  edx, eax
        mov  eax, esi
        call {SETUNITRES:#x}
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x16c]
        mov  edx, {RESURRECTED:#x}
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_EXPAND:#x}]
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x184]
        mov  eax, dword ptr [ebx + 0x4c]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x28]
        mov  edx, esi
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x134]
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        mov  dl, byte ptr [ebx + 0x47]
        and  dl, 0xfe
        mov  eax, ebx
        call {SETSTATUS:#x}
        cmp  dword ptr [ebp - 8], 0
        je   d_out
        lea  eax, [ebp - 4]
        mov  edx, dword ptr [ebp - 8]
        call {LSTRCAT:#x}
        lea  eax, [ebp - 4]
        lea  edx, [edi + {{LIT}}]
        call {LSTRCAT:#x}
        mov  eax, dword ptr [ebp - 4]
        call {CL_EMIT:#x}
    d_out:
        lea  eax, [ebp - 8]
        mov  edx, 2
        call {LSTRARRCLR:#x}
        pop  edi
        pop  esi
        mov  esp, ebp
        pop  ebp
        jmp  {DEATH_OUT:#x}
    """
    return pic(src, va, "edi", {"TUNIT": TUNIT_CELL, "HSSET": AOWHSSET, "LIT": ("TAIL", 8)},
               ansistr(LINE))


def vmt_copy(length, slots):
    """Asm (build_inspiration.py's): EAX = the new object, ECX = the anchor -> its VMT replaced by
    a GetMem copy of VMT-0x40..+length, `slots` = {offset: field} patched to anchor-relative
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
    """Replays the displaced `call RegisterAbility` (EBX = the control), then registers 0x87."""
    src = f"""
        call {REGISTER_ABIL:#x}
        {{ANC}}
        push ecx
        lea  eax, [ecx + {{VMT}}]
        xor  ecx, ecx
        mov  dl, 1
        call {TUEA_CREATE:#x}
        pop  ecx
        push eax
        lea  edx, [ecx + {{NAME}}]
        add  eax, 8
        call {LSTRASG:#x}
        pop  eax
        mov  dword ptr [eax + 0xc], {ENCH:#x}
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER_ABIL:#x}
        ret
    """
    return pic(src, va, "ecx", {"VMT": TUEA_VMT, "NAME": ("TAIL", 8)}, ansistr(ENCH_NAME))


def c_reg_spell(va):
    """Replays the displaced `call RegisterSpell` (EBX = the control), then builds spell 136."""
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


BUILDERS = [("vtu", c_vtu), ("exec", c_exec), ("death", c_death), ("reg_ench", c_reg_ench),
            ("reg_spell", c_reg_spell)]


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
                              (SS_VMT, "TStoneSkin", SS_LEN), (TUNIT_VMT, "TUnit", None)):
        if u(vmt - 0x40) != vmt or cname(vmt) != name:
            sys.exit("ABORT: %s's VMT moved" % name)
        if length is not None and u(vmt - 0x20) - vmt != length:
            sys.exit("ABORT: %s's VMT is not %#x bytes" % (name, length))
    if u(SS_CELL) != SS_VMT or u(TUNIT_CELL) != TUNIT_VMT:
        sys.exit("ABORT: a class cell (TStoneSkin %08X, TUnit %08X) moved" % (SS_CELL, TUNIT_CELL))
    if u(AOWHSSET_PTR) != AOWHSSET:
        sys.exit("ABORT: %08X no longer points at AoWHSSet %08X" % (AOWHSSET_PTR, AOWHSSET))
    if u(SS_VMT + SLOT_VTU) != SS_VTU or u(SS_VMT + SLOT_EXEC) != SS_EXEC:
        sys.exit("ABORT: TStoneSkin's ValidTargetUnit / ExecuteSpell slots moved")
    for va, want, what in (      # the vanilla ExecuteSpell cave_exec mirrors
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
    # Recall Spirit's raise, whose steps cave_death replays (vanilla, byte for byte)
    recall = [(0x557FA115, call_to(0x557FA115, ABS_CREATE).hex()), (0x557FA126, "ba82000000"),
              (0x557FA12B, call_to(0x557FA12B, GETUNITRES).hex()),
              (0x557FA134, call_to(0x557FA134, SETUNITRES).hex()), (0x557FA198, "01")]
    for va, want in recall:
        if rb(va, len(want) // 2).hex() != want:
            sys.exit("ABORT: TRecallSpiritCA.Execute changed at %08X" % va)
    body = rb(RECALL_EXEC, 0xC8)
    for frag, what in ((b"\xff\x91\x6c\x01\x00\x00", "+0x16C"), (b"\xff\x91\x94\x00\x00\x00", "+0x94"),
                       (b"\xff\x92\x84\x01\x00\x00", "+0x184"), (b"\xff\x91\x34\x01\x00\x00", "+0x134"),
                       (b"\xff\x52\x2c", "+0x2C")):
        if frag not in body:
            sys.exit("ABORT: TRecallSpiritCA.Execute no longer calls %s" % what)
    # DestroyObject's tail, the dead bit, and Terminate's decided byte
    if rb(DEATH_OUT, 3) != b"\x5e\x5b\xc3" or rb(0x557257B4, 1) != b"\x01":
        sys.exit("ABORT: TCombatUnit.DestroyObject's tail or dead bit changed")
    if rb(0x557257A3, 2) != bytes([0x74, DEATH_OUT - 0x557257A5]):
        sys.exit("ABORT: DestroyObject no longer skips the KillUnit call on a nil unit")
    t = rb(TERMINATE, 4)
    if t != bytes.fromhex("53807834") and t[0] != 0xE9:
        sys.exit("ABORT: TCombat.Terminate does not start `push ebx / cmp byte [eax+0x34]`")
    for name, (va, _van, _lo, _hi) in SITES.items():
        if rb(va - 2, 2) != b"\x8b\xc3":
            sys.exit("ABORT: `mov eax,ebx` is not before %s's site %08X" % (name, va))
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else stores spell 136 or ability 0x87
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
    import pfs                                   # Unitres 228 is the Fire Sprite
    names = {rid: pfs.name_of(f, key) for rid, f, key in pfs._iter("Unitres.pfs")
             if rid in (FIRE_SPRITE, SPIRIT)}
    if names.get(FIRE_SPRITE) != "Fire Sprite":
        sys.exit("ABORT: Unitres record %d is %r, not the Fire Sprite" % (FIRE_SPRITE, names.get(FIRE_SPRITE)))
    import importlib
    lib = importlib.import_module("build_combatlog_lib")
    lo = P.va2off(d, lib.SLOT[0])
    if d[lo:lo + len(lib.IMAGE)] != lib.IMAGE:
        sys.exit("ABORT: build_combatlog_lib.py is not installed (cl_emit / cl_name / cl_live)")
    dual = rb(0x558B6000, 0x100)
    if not any(struct.unpack_from("<HBB", dual, k) in ((SPELL_ID, LIFE, FIRE), (SPELL_ID, FIRE, LIFE))
               for k in range(0, 0xFC, 4)):
        print("  NOTE: build_dual_sphere.py's TABLE does not list spell %d as Life/Fire yet" % SPELL_ID)


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    hooks, interior = [], []
    for name, (va, van, lo, hi) in SITES.items():
        hooks.append((va, van, call_to(va, A[name])))
        interior.append((va, va + len(van), lo, hi))
    hooks.append((DEATH, DEATH_VAN, P.jmp_to(DEATH, A["death"], len(DEATH_VAN))))
    interior.append((DEATH, DEATH + len(DEATH_VAN), 0x557256F0, 0x557257B2))
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    print("  slot used: %d of %d B" % (max(va + len(b) for _n, va, b in blobs) - SLOT[0],
                                       SLOT[1] - SLOT[0]))
    run("build_martyrs_flame -- Martyr's Flame, spell 136 + enchantment 0x87 + the rise (AoWEPACK)", hooks,
        blobs, SLOT, interior)


if __name__ == "__main__":
    main()
