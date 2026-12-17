#!/usr/bin/env python3
r"""
build_sanctify_rivers.py -- Sanctify Rivers (spell 142), the Life/Water dual tier-2 world-map global
enchantment: while it stands, a bridge over water is bare water to the Undead.  AoWEPACK.dpl.
Data: build_sanctify_rivers_pfs.py.  The pair row: build_dual_sphere.py.  The icon:
build_dual_spell_icons.py (192).  Owner's rulings 2026-12-15 (05-spells-added.md, "Sanctify Rivers").

THE SPELL
    A TSpellWard INSTANCE (Astral Ward's class, as Blessing of Stygia and Blazing Moon are),
    registered on Earth Mastery's `call RegisterSpell` (0x557F3AC0) in
    RegisterGlobalEnchantmentSpells.  Mana 70, research 160 (the dual tier-2 figure: a dual is never
    researched, the figure prices Wizard's Tower offers), no upkeep, sphere 7 (dual), tier 2.  Its
    record is a TSpellWardEnchantment re-typed to 0x59 and named "Sanctify Rivers".  One per caster:
    a second cast by the same player is refused with vanilla's own "%s is already active".  Cancel,
    Disjunction and the Magic window end it as any global's.
    Applied 2026-12-15 and launch-proved the same day (game and editor); --emulate passes 49 checks.

THE OBJECT'S OWN VMT
    No TSpellWard VMT slot is touched, so the chains Stygia's and Blazing Moon's scripts hold in the
    shared slots (+0xA0, and the record's +0x44, +0x60, +0x64) are left alone.  At registration the
    object gets a run-time copy of TSpellWard's VMT (GetMem, VMT-0x40 .. +0xA7, as build_rally.py
    does for Rally) with four slots of its own:
        +0x5C  AIPrefetchCastSpellActions  cave_prefetch: the vanilla body, with AI_PRIORITY in the
               cast action where the vanilla writes [spell+0x34]
        +0x68  CanActivate                 cave_canact: "this caster already has one", then the original
        +0x9C  AICanCastSpell              cave_aican: the owner's relation gate, then the original's
               test without its first line
        +0xA0  CreateEnchantment           cave_create
    The copy's parent link is the TSpellWard class CELL (0x557EF698), the form the compiler emits:
    System.IsClass derefs the link once per step, so [VMT-0x18] is the parent's cell (TSpellWard's own
    link is TGlobalEnchantmentSpell's cell, 0x557ED9D8), and `is TSpellWard` still holds.

THE RULE: a bridge over water is bare water to the Undead
    Race 0x0B through GetRace (VMT +0xA4), the engine's own mark: the ten Undead units are the only
    ones of that race.  Two places, and both are needed:
      table  TAbstractUnit.CreateMovePointTable's epilogue (0x5577FFC5).  For an undead unit the
             Bridge cell (overlay 5, column 6) of the Water row (terrain 0) and of the Cave Water row
             (0xA) takes its bare cell (column 1); a walker's is 0xFF.  Movement costs, the path
             preview, both AIs and tactical combat all read this table.  The other three scripts in
             the function (build_wotw_field.py, build_wheeled.py, build_race_terrain_move.py: the last
             runs after the body's ret) edit other columns and rows, before or after this hook.
             ESI is the unit and [esp] the table there on every live path; the loop at 0x5577FFA0
             that reuses ESI for the table is dead code behind build_lethargy.py's jmp at 0x5577FF9E,
             which checks() requires: undo that script and this one must go first.
      valid  TAbstractUnit.ValidTerrain (0x55780035).  Warps and placements (Warp Party, Tornado,
             Teleport, Town Gate, PlaceEx, a terrain change, the end of Water Walking, Wind Walking,
             Liquid Form, Fire Halo) do not read the table above: this test reads the static base
             table.  There a bridged Water or Cave Water hex costs an undead unit its bare cell.
    The engine's own consequences, no code of ours:
      * a stack without a carrier moves on the worst cell of its units, so one undead bars it;
      * a stack with a carrier moves, and may be placed, on the carrier's table alone
        (TArmy.CreateMovePointTable, TArmy.ValidTerrain), so any carrier carries the undead across
        -- owner: boat, Supply Wagon and airship are all fine;
      * Water Walking, flight and swimming pay their water cost on the bridge hex as beside it.
    "The spell stands" is an active record of type 0x59 in the global magic list ([AoWHSMap]+0x188,
    +0x14): replicated state, read each time, nothing cached.  Nothing else is written: an undead
    already on a bridge when the spell is cast is not moved or harmed.

THE AI (owner: only while it has bad relations with the Undead race)
    [spell+0x34] stays -1, so nothing keyed on a global's AI weight sees this spell, the savings
    target of build_ai_end_enchant.py among it; the vanilla AICanCastSpell answers 0 at that line,
    which is why cave_aican carries the rest of the test itself.  The gate: the caster's player
    ([[TPlayerList.GetPlayers]+8]+4][[hero+0x24]], race the byte at +0xA5),
    TRaceList.GetRace([AoWHSMap]+0x144, that race), then TRace.GetRelationValue(race, 0x0B), the
    game's own "this race's standing with that race or player", at most BAD_MAX = 40: the two bands
    below the neutral one (StatusValueToStatus: 0-20, 21-40, 41-60, 61-80, 81 and up).  An undead
    wizard's standing with its own race decides for it like any other's.  Then THero.CanCastSpell and
    the object's CanActivate as in the vanilla, and cave_prefetch builds the action with
    AI_PRIORITY (750, the lowest vanilla global's figure; a tunable).

RNG   none.  Every test is game state; the rule and the AI's choice are the same on every peer.

Slot 0x558D1600-0x558D1BFF, exclusive.  PIC: rel32 and one call/pop anchor per routine that reads
a data cell.  Surgical --undo (the three hooks, the slot).  Undo order: this script's pair row in
build_dual_sphere.py first, then this, then the record.

Unproven, static checks cannot reach it: the record in the Magic window; a save and reload with the
spell standing; the computer's cast in play; an undead already on a bridge when the spell is cast
(the rule changes entry costs only).  --emulate runs the caves on stub objects (unicorn).

    python build_scripts/build_sanctify_rivers.py            dry run + state
    python build_scripts/build_sanctify_rivers.py --apply
    python build_scripts/build_sanctify_rivers.py --undo
    python build_scripts/build_sanctify_rivers.py --dis
    python build_scripts/build_sanctify_rivers.py --emulate
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 142, "Sanctify Rivers"
REC_TYPE = 0x59                                    # Volcano 0x56, Stygia 0x57, Blazing Moon 0x58
MANA, RESEARCH, UPKEEP, SPHERE, TIER = 70, 160, 0, 7, 2
AI_PRIORITY = 750
UNDEAD = 0x0B
BAD_MAX = 40                                        # relation value: the two bands below neutral
WATER, CAVE_WATER, BRIDGE = 0x00, 0x0A, 5           # terrains, and the Bridge overlay
VMT_NEG, VMT_LAST = 0x40, 0xA4                      # TSpellWard's VMT: -0x40 .. the +0xA4 slot
VMT_BYTES = VMT_NEG + VMT_LAST + 4

SLOT = (0x558D1600, 0x558D1C00)

# ---------------------------------------------------------------- engine
AOWHSMAP = 0x558FA040
PLAYERS_OFF, RACELIST_OFF, PLAYER_RACE = 0x140, 0x144, 0xA5
GETPLAYERS, GETRACE, RELVALUE = 0x557544D0, 0x5574D1F0, 0x5574CD14   # TPlayerList, TRaceList, TRace
CANCASTSPELL, LSTRARRAYCLR = 0x55789710, 0x55701148                  # THero.CanCastSpell
REGISTER_SPELL, LSTRASG, GETMEM = 0x55779B40, 0x55701150, 0x55701008
WARDSPELL_CELL, WARDSPELL_CREATE = 0x557EF698, 0x557F37F4
WARD_CELL, WARD_CREATE, GE_SETUP = 0x557EF574, 0x557F374C, 0x5577DA8C
GETENCH = 0x5577E13C                                # TGlobalEnchantmentList.GetEnchantments
CANACT_REFUSE, CANACT_HANDLER = 0x5577DB2A, 0x5577DB91
ORIG_CANACT, ORIG_AICAN = 0x557EF938, 0x557EFB00    # TGlobalEnchantmentSpell.CanActivate / AICanCastSpell
AI_UPKEEP_PRIO, AI_EXPENSE = 0x557EFB80, 0x557796E4
S_REG = 0x557F3AC0                                  # Earth Mastery's `call RegisterSpell`
TABLE_FN = (0x5577FDCA, 0x5577FFCC)                 # CreateMovePointTable after its entry hook
S_LOOP = 0x5577FF9E                                # build_lethargy.py's jmp over the 0x84 loop, to the epilogue
S_TABLE, TABLE_END = 0x5577FFC5, 0x5577FFCA         # `add esp,0x10 / pop edi / pop esi`, then `pop ebx / ret`
V_TABLE = bytes.fromhex("83c4105f5e")
VALID_FN = (0x5577FFFC, 0x5578005A)
S_VALID, V_VALID, VALID_GO, VALID_BAD = 0x55780035, bytes.fromhex("0fbe14248a5c1001"), 0x55780042, 0x55780050

A = {}
BUILDERS = ("scan", "reg", "create", "canact", "aican", "prefetch", "table", "valid")


def c_scan(va):
    """scan(ecx = a player, or -1 for any caster) -> AL = 1 when an ACTIVE record of this spell's type
    is in the global magic list.  EAX, ECX, EDX are clobbered."""
    src = f"""
        push ebx
        push esi
        push edi
        push ebp
        sub  esp, 8
        mov  dword ptr [esp], ecx
        {{ANC}}
        mov  eax, dword ptr [ebx + {{MAP}}]
        test eax, eax
        je   s_no
        mov  eax, dword ptr [eax + 0x188]
        test eax, eax
        je   s_no
        mov  esi, dword ptr [eax + 0x14]
        test esi, esi
        je   s_no
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        test eax, eax
        jle  s_no
        mov  ebp, eax
        xor  edi, edi
    s_loop:
        cmp  edi, ebp
        jge  s_no
        mov  eax, esi
        mov  edx, edi
        call {GETENCH:#x}
        inc  edi
        test eax, eax
        je   s_loop
        cmp  byte ptr [eax + 0x18], {REC_TYPE:#x}
        jne  s_loop
        test byte ptr [eax + 0x10], 1
        je   s_loop
        cmp  dword ptr [esp], -1
        je   s_yes
        movsx edx, byte ptr [eax + 0x19]
        cmp  edx, dword ptr [esp]
        jne  s_loop
    s_yes:
        mov  eax, 1
        jmp  s_out
    s_no:
        xor  eax, eax
    s_out:
        add  esp, 8
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"MAP": AOWHSMAP})


def c_reg(va):
    """At Earth Mastery's `call RegisterSpell` (EBX = the spell control): replays it, creates this
    spell, gives it its own VMT copy, registers it."""
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        push esi
        mov  eax, dword ptr [esi + {{WSCELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {WARDSPELL_CREATE:#x}
        mov  edi, eax
        lea  eax, [edi + 8]
        lea  edx, [esi + {{NAME}}]
        call {LSTRASG:#x}
        mov  dword ptr [edi + 0x10], {SPELL_ID:#x}
        mov  dword ptr [edi + 0x14], {MANA:#x}
        mov  dword ptr [edi + 0x18], {RESEARCH:#x}
        mov  dword ptr [edi + 0x1c], {UPKEEP:#x}
        mov  byte ptr [edi + 0x20], {SPHERE:#x}
        mov  byte ptr [edi + 0x21], {TIER:#x}
        push edi
        mov  eax, {VMT_BYTES:#x}
        call {GETMEM:#x}
        mov  edi, eax
        mov  edx, eax
        mov  ecx, dword ptr [esp + 4]
        mov  esi, dword ptr [ecx + {{WSCELL}}]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {VMT_BYTES // 4:#x}
        rep movsd dword ptr [edi], dword ptr [esi]
        add  edx, {VMT_NEG:#x}
        lea  edi, [edx - {VMT_NEG:#x}]
        mov  dword ptr [edi], edx
        mov  ecx, dword ptr [esp + 4]
        lea  esi, [ecx + {{WSCELL}}]
        mov  dword ptr [edx - 0x18], esi
        lea  esi, [ecx + {{PREFETCH}}]
        mov  dword ptr [edx + 0x5c], esi
        lea  esi, [ecx + {{CANACT}}]
        mov  dword ptr [edx + 0x68], esi
        lea  esi, [ecx + {{AICAN}}]
        mov  dword ptr [edx + 0x9c], esi
        lea  esi, [ecx + {{CREATE}}]
        mov  dword ptr [edx + 0xa0], esi
        mov  eax, dword ptr [esp]
        mov  dword ptr [eax], edx
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  edi
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "esi", {"WSCELL": WARDSPELL_CELL, "NAME": ("TAIL", 8), "PREFETCH": A["prefetch"],
                                "CANACT": A["canact"], "AICAN": A["aican"], "CREATE": A["create"]},
               ansistr(SPELL_NAME))


def c_create(va):
    """The spell's +0xA0 CreateEnchantment(eax = this spell) -> eax the record, re-typed and named."""
    src = f"""
        push ebx
        push esi
        {{ANC}}
        xor  ecx, ecx
        mov  dl, 1
        mov  eax, dword ptr [esi + {{WCELL}}]
        call {WARD_CREATE:#x}
        mov  ebx, eax
        push {UPKEEP:#x}
        lea  ecx, [esi + {{NAME}}]
        mov  dl, {REC_TYPE:#x}
        mov  eax, ebx
        call {GE_SETUP:#x}
        mov  eax, ebx
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "esi", {"WCELL": WARD_CELL, "NAME": ("TAIL", 8)}, ansistr(SPELL_NAME))


def c_canact(va):
    """The spell's +0x68 CanActivate(eax spell, edx hero, ecx @msg) -> AL.  TGlobalEnchantmentSpell's,
    behind "this caster already has one", refused through vanilla's own "%s is already active"
    (0x5577DB2A, entered as TGlobalEnchantment.CanActivate enters it; [ebx+0x1C] is the name, so EBX
    is the spell less 0x14)."""
    src = f"""
        push eax
        push edx
        push ecx
        movsx ecx, byte ptr [edx + 0x24]
        call {A['scan']:#x}
        test al, al
        pop  ecx
        pop  edx
        pop  eax
        je   {ORIG_CANACT:#x}
        push ebp
        mov  ebp, esp
        add  esp, -0x10
        push ebx
        push esi
        xor  ebx, ebx
        mov  dword ptr [ebp - 4], ebx
        mov  dword ptr [ebp - 8], ebx
        mov  esi, ecx
        lea  ebx, [eax - 0x14]
        xor  eax, eax
        push ebp
        {{ANC}}
        lea  ecx, [ecx + {{HNDL}}]
        push ecx
        push dword ptr fs:[eax]
        mov  dword ptr fs:[eax], esp
        jmp  {CANACT_REFUSE:#x}
    """
    return pic(src, va, "ecx", {"HNDL": CANACT_HANDLER})


def c_aican(va):
    """The spell's +0x9C AICanCastSpell(eax spell, edx hero) -> AL: the relation gate, then the
    vanilla's own test without its first line (which stops at weight -1)."""
    src = f"""
        push ebx
        push esi
        push edi
        push ebp
        {{ANC}}
        mov  esi, eax
        mov  edi, edx
        sub  esp, 8
        mov  dword ptr [esp], 0
        mov  dword ptr [esp + 4], ecx
        movsx eax, byte ptr [edi + 0x24]
        test eax, eax
        jle  a_no
        mov  edx, eax
        mov  eax, dword ptr [ecx + {{MAP}}]
        test eax, eax
        je   a_no
        mov  eax, dword ptr [eax + {PLAYERS_OFF:#x}]
        call {GETPLAYERS:#x}
        test eax, eax
        je   a_no
        mov  eax, dword ptr [eax + 8]
        test eax, eax
        je   a_no
        mov  eax, dword ptr [eax + 4]
        test eax, eax
        je   a_no
        movsx edx, byte ptr [edi + 0x24]
        mov  eax, dword ptr [eax + edx*4]
        test eax, eax
        je   a_no
        movzx edx, byte ptr [eax + {PLAYER_RACE:#x}]
        mov  ecx, dword ptr [esp + 4]
        mov  eax, dword ptr [ecx + {{MAP}}]
        mov  eax, dword ptr [eax + {RACELIST_OFF:#x}]
        call {GETRACE:#x}
        test eax, eax
        je   a_no
        mov  edx, {UNDEAD:#x}
        call {RELVALUE:#x}
        cmp  eax, {BAD_MAX:#x}
        jg   a_no
        movsx ecx, byte ptr [edi + 0x24]
        call {A['scan']:#x}
        test al, al
        jne  a_no
        mov  edx, dword ptr [esi + 0x10]
        mov  ecx, esp
        mov  eax, edi
        call {CANCASTSPELL:#x}
        test al, al
        je   a_no
        mov  ecx, esp
        mov  edx, edi
        mov  eax, dword ptr [esi]
        call dword ptr [eax + 0x68]
        test al, al
        je   a_no
        lea  eax, [esp]
        mov  edx, 1
        call {LSTRARRAYCLR:#x}
        mov  eax, 1
        jmp  a_out
    a_no:
        lea  eax, [esp]
        mov  edx, 1
        call {LSTRARRAYCLR:#x}
        xor  eax, eax
    a_out:
        add  esp, 8
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "ecx", {"MAP": AOWHSMAP})


def c_prefetch(va):
    """The spell's +0x5C (eax spell, edx hero, ecx list).  TGlobalEnchantmentSpell's
    AIPrefetchCastSpellActions with AI_PRIORITY where the vanilla writes [spell+0x34]."""
    return asm(f"""
        push ebx
        push esi
        push edi
        push ecx
        mov  esi, edx
        mov  ebx, eax
        mov  edx, esi
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x9c]
        test al, al
        je   f_out
        mov  eax, dword ptr [ebx + 0x1c]
        push eax
        mov  eax, ebx
        call {AI_UPKEEP_PRIO:#x}
        push eax
        mov  ecx, dword ptr [ebx + 0x14]
        mov  edx, esi
        mov  eax, ebx
        call {AI_EXPENSE:#x}
        test al, al
        je   f_out
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        mov  edi, eax
        mov  ecx, edi
        mov  edx, esi
        mov  eax, ebx
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0x58]
        mov  dword ptr [edi + 0x18], {AI_PRIORITY:#x}
        mov  edx, dword ptr [esp]
        mov  eax, edi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 8]
    f_out:
        pop  edx
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def c_table(va):
    """CreateMovePointTable's epilogue (ESI = the unit, [esp] = the table), then the three displaced
    instructions and `pop ebx / ret`."""
    return asm(f"""
        push eax
        push ecx
        push edx
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa4]
        cmp  al, {UNDEAD:#x}
        jne  t_out
        or   ecx, -1
        call {A['scan']:#x}
        test al, al
        je   t_out
        mov  edx, dword ptr [esp + 0xc]
        mov  al, byte ptr [edx + {0x10 * WATER + 1:#x}]
        mov  byte ptr [edx + {0x10 * WATER + 6:#x}], al
        mov  al, byte ptr [edx + {0x10 * CAVE_WATER + 1:#x}]
        mov  byte ptr [edx + {0x10 * CAVE_WATER + 6:#x}], al
    t_out:
        pop  edx
        pop  ecx
        pop  eax
        add  esp, 0x10
        pop  edi
        pop  esi
        jmp  {TABLE_END:#x}
    """, va)


def c_valid(va):
    """ValidTerrain at `movsx edx,[esp]` (eax = the table row, ebx = the terrain, esi = the unit): the
    two displaced instructions, then for an undead unit the bare cell of a bridged Water or Cave
    Water hex."""
    return asm(f"""
        movsx edx, byte ptr [esp]
        mov  ecx, ebx
        mov  bl, byte ptr [eax + edx + 1]
        cmp  bl, 0xff
        je   {VALID_BAD:#x}
        cmp  edx, {BRIDGE:#x}
        jne  {VALID_GO:#x}
        cmp  ecx, {WATER:#x}
        je   v_maybe
        cmp  ecx, {CAVE_WATER:#x}
        jne  {VALID_GO:#x}
    v_maybe:
        push eax
        push ecx
        push edx
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa4]
        cmp  al, {UNDEAD:#x}
        jne  v_keep
        or   ecx, -1
        call {A['scan']:#x}
        test al, al
        je   v_keep
        pop  edx
        pop  ecx
        pop  eax
        mov  bl, byte ptr [eax + 1]
        cmp  bl, 0xff
        je   {VALID_BAD:#x}
        jmp  {VALID_GO:#x}
    v_keep:
        pop  edx
        pop  ecx
        pop  eax
        jmp  {VALID_GO:#x}
    """, va)


FN = {"scan": c_scan, "reg": c_reg, "create": c_create, "canact": c_canact, "aican": c_aican,
      "prefetch": c_prefetch, "table": c_table, "valid": c_valid}


def layout():
    for n in BUILDERS:                  # forward references: far enough for rel32 on the first pass
        A.setdefault(n, SLOT[0] + 0x800)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for n in BUILDERS:
            A[n] = va
            blob = FN[n](va)
            blobs.append(("cave_" + n, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def hooks():
    return [(S_REG, call_to(S_REG, REGISTER_SPELL), call_to(S_REG, A["reg"])),
            (S_TABLE, V_TABLE, jmp_to(S_TABLE, A["table"], 5)),
            (S_VALID, V_VALID, jmp_to(S_VALID, A["valid"], len(V_VALID)))]


def checks(d):
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    b = lambda v, n: bytes(d[P.va2off(d, v):P.va2off(d, v) + n])
    if u(WARDSPELL_CELL) != 0x557EF6D8 or u(WARD_CELL) != 0x557EF5B4:
        sys.exit("ABORT: a TSpellWard class cell moved")
    vmt = u(WARDSPELL_CELL)
    for off, want, what in ((0x54, 0x557796C4, "CreateCastSpellAction"), (0x58, 0x557796D4, "SetupCastSpellAction"),
                            (0x5C, 0x557EFBA8, "AIPrefetchCastSpellActions"), (0x60, 0x557EFC08, "AIExecuteCastSpellAction"),
                            (0x68, ORIG_CANACT, "CanActivate"), (0x9C, ORIG_AICAN, "AICanCastSpell"),
                            (0xA4, 0x557EF914, "SetupEnchantment")):
        if u(vmt + off) != want:
            sys.exit("ABORT: TSpellWard VMT +%#x is not %s" % (off, what))
    if u(vmt - 0x40) != vmt:
        sys.exit("ABORT: TSpellWard's VMT has no self-pointer at -0x40")
    for va, van, what in ((ORIG_CANACT, bytes.fromhex("558bec83c4ec5356"), "TGlobalEnchantmentSpell.CanActivate"),
                          (ORIG_AICAN, bytes.fromhex("558bec83c4f853"), "TGlobalEnchantmentSpell.AICanCastSpell"),
                          (0x557EFBA8, bytes.fromhex("5356575189"), "TGlobalEnchantmentSpell.AIPrefetchCastSpellActions"),
                          (GETRACE, bytes.fromhex("85d27c12"), "TRaceList.GetRace"),
                          (RELVALUE, bytes.fromhex("53568bda8bf0"), "TRace.GetRelationValue"),
                          (GETPLAYERS, bytes.fromhex("85d27c128b4808"), "TPlayerList.GetPlayers"),
                          (CANCASTSPELL, bytes.fromhex("558bec6a006a0053"), "THero.CanCastSpell"),
                          (CANACT_REFUSE, bytes.fromhex("8d45fc50"), "the already-active message"),
                          (VALID_GO, bytes.fromhex("8bc68b10"), "ValidTerrain after the hook"),
                          (TABLE_END, bytes.fromhex("5bc3"), "CreateMovePointTable's last pop and ret")):
        if b(va, len(van)) != van:
            sys.exit("ABORT: %08X is not %s" % (va, what))
    if b(CANACT_HANDLER, 1) != b"\xE9":
        sys.exit("ABORT: %08X is not the message's handler" % CANACT_HANDLER)
    # ESI is the unit at that epilogue only because the loop at 0x5577FFA0, which reuses ESI for the
    # table, is dead behind build_lethargy.py's jmp there
    o = P.va2off(d, S_LOOP)
    if d[o:o + 2] != b"\xEB" + bytes([S_TABLE - S_LOOP - 2]):          # its short jmp, EB 25
        sys.exit("ABORT: %08X is not build_lethargy.py's jmp to the epilogue: the 0x84 loop would hand "
                 "cave_table the table for the unit" % S_LOOP)
    # one ret in CreateMovePointTable's body, the one the epilogue hook leads to
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    rets = [i.address for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(bytes(d[P.va2off(d, TABLE_FN[0]):P.va2off(d, TABLE_FN[1])]),
                                                                TABLE_FN[0]) if i.mnemonic == "ret"]
    if rets != [0x5577FFCB]:
        sys.exit("ABORT: CreateMovePointTable's rets are %s, not the one at 0x5577FFCB" % rets)
    # nothing else uses this spell id or tests this record type
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i:i + 3] == b"\xc7\x47\x10" and struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))
            if d[i:i + 3] in (b"\x80\x78\x18", b"\x80\x79\x18", b"\x80\x7b\x18", b"\x80\x7e\x18", b"\x80\x7f\x18") \
                    and d[i + 3] == REC_TYPE:
                sys.exit("ABORT: %08X already tests record type %#x" % (src, REC_TYPE))


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    print("  layout: " + ", ".join("%s %08X" % (n, A[n]) for n in BUILDERS))
    run("build_sanctify_rivers -- Sanctify Rivers (AoWEPACK)", hooks(), blobs, SLOT,
        [(S_TABLE, S_TABLE + 5) + TABLE_FN, (S_VALID, S_VALID + len(V_VALID)) + VALID_FN])


# ================================================================ emulation
def emulate():
    """The caves as they will be installed, on stub objects, under unicorn.  Real: the caves, the
    three hook sites, the vanilla code they resume into and the already-active message's own tail.
    Stubbed: every engine call they make.  Nothing is written."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
    d = open(P.TARGET, "rb").read()
    ok = [True]

    def check(name, cond, detail=""):
        ok[0] = ok[0] and bool(cond)
        print("  %-70s %s%s" % (name, "PASS" if cond else "FAIL", ("  " + str(detail)) if detail else ""))

    def run_of(m, *a, **k):
        """m.run, and on a fault print the path, so a failing case says where it stopped."""
        got = m.run(*a, **k)
        if isinstance(got, str):
            print("      " + got)
        elif os.environ.get("SR_TRACE"):
            print("      trace: " + " ".join("%08X" % x for x in m.trace[:int(os.environ["SR_TRACE"])]))
        return got

    HEAP, STACK, RET = 0x10000000, 0x20000000, 0x30000000
    FS = 0                                             # a 32-bit segment base of 0: fs:[0] is address 0
    R = {n: getattr(X, "UC_X86_REG_" + n.upper()) for n in
         ("eax", "ecx", "edx", "ebx", "esi", "edi", "ebp", "esp", "eip")}
    blobs = layout()

    class M:
        def __init__(self, pages=()):
            self.mu = Uc(UC_ARCH_X86, UC_MODE_32)
            self.map(HEAP, HEAP + 0x100000)
            self.map(STACK - 0x100000, STACK + 0x100000)
            self.map(RET, RET + 0x1000)
            self.map(FS, FS + 0x1000)
            self.map(SLOT[0], SLOT[1], module=True)
            for lo, hi in pages:
                self.map(lo, hi, module=True)
            for _n, va, blob in blobs:
                self.mu.mem_write(va, blob)
            for va, _van, new in hooks():
                self.map(va, va + len(new), module=True)
                self.mu.mem_write(va, new)
            self.calls = []
            self.trace = []
            self.mu.hook_add(UC_HOOK_CODE, lambda _uc, a, _s, _u: self.trace.append(a))

        def map(self, lo, hi, module=False):
            lo, hi = lo & ~0xFFF, (hi + 0xFFF) & ~0xFFF
            try:
                self.mu.mem_map(lo, hi - lo)
            except Exception:
                pass
            if module:
                for _vs, sva, rs, raw in P.sections(d)[1]:
                    s, e = P.IMAGE_BASE + sva, P.IMAGE_BASE + sva + rs
                    if s < hi and e > lo:
                        a, z = max(s, lo), min(e, hi)
                        self.mu.mem_write(a, d[raw + a - s:raw + z - s])

        def r(self, n):
            return self.mu.reg_read(R[n])

        def u32(self, va):
            return struct.unpack("<I", bytes(self.mu.mem_read(va, 4)))[0]

        def w32(self, va, v):
            self.mu.mem_write(va, struct.pack("<I", v & 0xFFFFFFFF))

        def stub(self, va, name, ret=None, pop=0, fn=None):
            """At VA: note the call, run fn(), put `ret` in EAX (a constant, or a function of none),
            then return, popping 4 + pop stack bytes."""
            self.map(va, va + 1)
            self.mu.mem_write(va, b"\xC3")

            def cb(_uc, _a, _s, _u):
                esp = self.r("esp")
                self.calls.append((name, self.r("eax"), self.r("edx"), self.r("ecx"), esp))
                if fn is not None:
                    fn()
                if ret is not None:
                    self.mu.reg_write(R["eax"], (ret() if callable(ret) else ret) & 0xFFFFFFFF)
                self.mu.reg_write(R["eip"], self.u32(esp))
                self.mu.reg_write(R["esp"], esp + 4 + pop)
            self.mu.hook_add(UC_HOOK_CODE, cb, begin=va, end=va)

        def frame(self, *dwords):
            esp = STACK - 0x100
            self.mu.mem_write(esp, struct.pack("<%dI" % len(dwords), *dwords))
            return esp

        def run(self, start, esp, **regs):
            for n in R:
                self.mu.reg_write(R[n], 0)
            self.mu.reg_write(X.UC_X86_REG_EFLAGS, 0x202)
            for n, v in regs.items():
                self.mu.reg_write(R[n], v & 0xFFFFFFFF)
            self.mu.reg_write(R["esp"], esp)
            self.mu.reg_write(R["eip"], start)
            self.trace = []
            try:
                self.mu.emu_start(start, RET, count=200000)
            except Exception as e:
                before = [a for a in self.trace if a >= 0x1000][-10:]      # skipping a run through page 0
                return "FAULT %s at %08X; last: %s" % (e, self.r("eip"), " ".join("%08X" % a for a in before))
            return self.r("eip")

        def named(self, name):
            return [c for c in self.calls if c[0] == name]

    # ---- objects
    UNIT, VMTU, HERO, SPELL, SPELLVMT, ACTION, AVMT = (HEAP + 0x1000, HEAP + 0x1100, HEAP + 0x1400, HEAP + 0x1800,
                                                        HEAP + 0x1900, HEAP + 0xA000, HEAP + 0xA100)
    MAP, GM, LIST, LISTVMT, RECS = HEAP + 0x3000, HEAP + 0x3100, HEAP + 0x3200, HEAP + 0x3300, HEAP + 0x3400
    PLAYERS, PLIST, PARR, PLAYER, RACES, RACEOBJ = (HEAP + 0x4000, HEAP + 0x4100, HEAP + 0x4200, HEAP + 0x5000,
                                                    HEAP + 0x4300, HEAP + 0x4400)
    TABLE, ROW = HEAP + 0x6000, HEAP + 0x6200
    MSG, S3, NAMEPTR = HEAP + 0x6500, HEAP + 0x6200, HEAP + 0x7000

    def world(m, records=(), race=1, moves=10, owner=3, prace=1, rel=50, race_obj=True):
        """The map, the global magic list with `records` [(type, active, caster)], a unit of `race`
        with `moves`, a hero owned by player `owner` (whose wizard's race is `prace`), and what the
        Undead race object and the relation getter answer."""
        m.w32(AOWHSMAP, MAP)
        m.w32(MAP + 0x188, GM)
        m.w32(GM + 0x14, LIST)
        m.w32(LIST, LISTVMT)
        countfn = HEAP + 0x1280
        m.mu.mem_write(countfn, asm("mov eax, %d; ret" % len(records), countfn))
        m.w32(LISTVMT + 0x54, countfn)
        for i, (typ, act, caster) in enumerate(records):
            rec = RECS + 0x40 * i
            m.mu.mem_write(rec, bytes(0x40))
            m.mu.mem_write(rec + 0x10, bytes([act, 0, 0, 0, 0, 0, 0, 0, typ, caster]))   # +0x10 active, +0x18 type, +0x19 caster

        def getench():
            m.mu.reg_write(R["eax"], RECS + 0x40 * m.r("edx"))
        m.stub(GETENCH, "GetEnchantments", fn=getench)
        racefn, movesfn = HEAP + 0x1200, HEAP + 0x1240
        m.mu.mem_write(racefn, asm("mov al, %d; ret" % race, racefn))
        m.mu.mem_write(movesfn, asm("mov al, %d; ret" % moves, movesfn))
        m.w32(UNIT, VMTU)
        m.w32(VMTU + 0xA4, racefn)
        m.w32(VMTU + 0xD4, movesfn)
        m.mu.mem_write(HERO + 0x24, bytes([owner]))
        m.w32(MAP + PLAYERS_OFF, PLAYERS)
        m.w32(PLAYERS + 8, PLIST)
        m.w32(PLIST + 4, PARR)
        m.w32(PARR + 4 * max(owner, 1), PLAYER)
        m.mu.mem_write(PLAYER + PLAYER_RACE, bytes([prace]))
        m.w32(MAP + RACELIST_OFF, RACES)
        m.stub(GETPLAYERS, "GetPlayers", ret=PLAYERS)
        m.stub(GETRACE, "GetRace", ret=(RACEOBJ if race_obj else 0))
        m.stub(RELVALUE, "GetRelationValue", ret=rel)
        m.stub(LSTRARRAYCLR, "LStrArrayClr")
        m.w32(SPELL, SPELLVMT)
        m.w32(SPELL + 0x10, SPELL_ID)

    print("build_sanctify_rivers -- emulation")

    # ---- the table
    def table_case(title, records, race, changed):
        m = M([(0x5577F000, 0x55780000), (0x558FA000, 0x558FB000)])
        world(m, records, race=race)
        t = bytearray((r * 16 + c) & 0xFF for r in range(16) for c in range(16))
        for row in (WATER, CAVE_WATER):
            t[row * 16 + 1], t[row * 16 + 6] = 0xFF, 3
        m.mu.mem_write(TABLE, bytes(t))
        s_edi, s_esi, s_ebx = 0x11111111, 0x22222222, 0x33333333
        esp = m.frame(TABLE, 0x44444444, 0x55555555, 0x66666666, s_edi, s_esi, s_ebx, RET)
        got = run_of(m, S_TABLE, esp, ebx=0x77777777, esi=UNIT, edi=0x88888888)
        out = bytearray(m.mu.mem_read(TABLE, 256))
        want = bytearray(t)
        if changed:
            for row in (WATER, CAVE_WATER):
                want[row * 16 + 6] = 0xFF
        check(title, got == RET and out == want and m.r("edi") == s_edi and m.r("esi") == s_esi
              and m.r("ebx") == s_ebx and m.r("esp") == esp + 0x20, (out[6], out[0xA6]))   # three pops and the ret

    table_case("table: undead, the spell standing: both bridge cells impassable", [(REC_TYPE, 1, 2)], UNDEAD, True)
    table_case("table: undead, another player's standing record counts too", [(REC_TYPE, 1, 5)], UNDEAD, True)
    table_case("table: undead, no record: the bridge cells are kept", [], UNDEAD, False)
    table_case("table: undead, the record cancelled: kept", [(REC_TYPE, 0, 2)], UNDEAD, False)
    table_case("table: undead, other globals' records: kept", [(0x58, 1, 2), (0x57, 1, 2)], UNDEAD, False)
    table_case("table: a living unit, the spell standing: kept", [(REC_TYPE, 1, 2)], 0x01, False)

    m = M([(0x5577F000, 0x55780000), (0x558FA000, 0x558FB000)])
    world(m, [], race=UNDEAD)
    m.w32(AOWHSMAP, 0)                                   # no map: the scan stops, the table is kept
    m.mu.mem_write(TABLE, bytes(range(256)))
    esp = m.frame(TABLE, 1, 2, 3, 4, 5, 6, RET)
    got = run_of(m, S_TABLE, esp, esi=UNIT)
    check("table: no map loaded: kept, the epilogue's pops and ret run as before",
          got == RET and bytes(m.mu.mem_read(TABLE, 256)) == bytes(range(256))
          and m.r("ebx") == 6 and m.r("esi") == 5 and m.r("edi") == 4 and m.r("esp") == esp + 0x20)

    # ---- ValidTerrain
    def valid_case(title, records, race, terrain, overlay, cell, bare, moves, want):
        m = M([(0x5577F000, 0x55780000), (0x558FA000, 0x558FB000)])
        world(m, records, race=race, moves=moves)
        m.mu.mem_write(ROW, bytes([cell] * 16))
        m.mu.mem_write(ROW + 1, bytes([bare]))
        esp = m.frame(overlay, 0x12121212, 0x13131313, RET)
        got = run_of(m, S_VALID, esp, eax=ROW, edx=0x5A5A5A00 + overlay, ecx=0xA5A5A500 + overlay, ebx=terrain, esi=UNIT)
        al = m.r("eax") & 0xFF
        check(title, got == RET and al == want and m.r("esp") == esp + 0x10 and m.r("esi") == 0x12121212
              and m.r("ebx") == 0x13131313, al)                # pop edx, pop esi, pop ebx, ret

    on = [(REC_TYPE, 1, 2)]
    valid_case("valid: undead, the spell standing, bridge over Water: refused", on, UNDEAD, WATER, BRIDGE, 3, 0xFF, 10, 0)
    valid_case("valid: undead, the spell standing, bridge over Cave Water: refused", on, UNDEAD, CAVE_WATER, BRIDGE, 3, 0xFF, 10, 0)
    valid_case("valid: undead, no record, bridge over Water: allowed", [], UNDEAD, WATER, BRIDGE, 3, 0xFF, 10, 1)
    valid_case("valid: undead, the spell standing, bridge over Ice: allowed", on, UNDEAD, 0x06, BRIDGE, 3, 0xFF, 10, 1)
    valid_case("valid: undead, the spell standing, bridge over Lava: allowed", on, UNDEAD, 0x09, BRIDGE, 3, 0xFF, 10, 1)
    valid_case("valid: undead, the spell standing, a road on land: allowed", on, UNDEAD, 0x01, 4, 3, 0xFF, 10, 1)
    valid_case("valid: undead, the spell standing, bare water beside the bridge: refused as ever",
               on, UNDEAD, WATER, 0, 0xFF, 0xFF, 10, 0)
    valid_case("valid: a living unit, the spell standing, bridge over Water: allowed", on, 0x01, WATER, BRIDGE, 3, 0xFF, 10, 1)
    valid_case("valid: water-walking undead, the spell standing, bridge (bare water 4): allowed at 4",
               on, UNDEAD, WATER, BRIDGE, 3, 4, 10, 1)
    valid_case("valid: the same water-walker with 3 moves: bare water costs 4, refused", on, UNDEAD, WATER, BRIDGE, 3, 4, 3, 0)
    valid_case("valid: water-walking undead, no record, bridge costs 3: allowed at 3 moves", [], UNDEAD, WATER, BRIDGE, 3, 4, 3, 1)

    # ---- the AI's gate
    def aican_case(title, records=(), rel=50, race_obj=True, owner=3, cancast=1, canact=1, want=0):
        m = M([(0x558FA000, 0x558FB000)])
        world(m, records, rel=rel, race_obj=race_obj, owner=owner)
        m.stub(CANCASTSPELL, "THero.CanCastSpell", ret=cancast)
        slot = HEAP + 0x7500
        m.w32(SPELLVMT + 0x68, slot)
        m.stub(slot, "CanActivate", ret=canact)
        s_ebx, s_esi, s_edi, s_ebp = 0x11111111, 0x22222222, 0x33333333, 0x44444444
        esp = m.frame(RET)
        got = run_of(m, A["aican"], esp, eax=SPELL, edx=HERO, ebx=s_ebx, esi=s_esi, edi=s_edi, ebp=s_ebp)
        al = m.r("eax") & 0xFF
        good = got == RET and al == want and m.r("esp") == esp + 4 and m.r("ebx") == s_ebx and m.r("esi") == s_esi \
            and m.r("edi") == s_edi and m.r("ebp") == s_ebp and len(m.named("LStrArrayClr")) == 1
        gr, rv = m.named("GetRace"), m.named("GetRelationValue")
        if want or (rel <= BAD_MAX and owner > 0):
            good = good and len(gr) == 1 and gr[0][2] == 1 and len(rv) == 1 and rv[0][2] == UNDEAD and rv[0][1] == RACEOBJ
        check(title, good, (al, [c[0] for c in m.calls]))

    aican_case("AI: standing 40 with the Undead, nothing cast yet, hero can cast: yes", rel=40, want=1)
    aican_case("AI: standing 0: yes", rel=0, want=1)
    aican_case("AI: standing -100: yes", rel=-100, want=1)
    aican_case("AI: standing 41 (neutral): no; the hero is never asked", rel=41)
    aican_case("AI: standing 100: no", rel=100)
    aican_case("AI: no Undead race object: no", race_obj=False)
    aican_case("AI: this caster already has one: no", records=[(REC_TYPE, 1, 3)], rel=10)
    aican_case("AI: another player's record standing: the gate decides", records=[(REC_TYPE, 1, 5)], rel=10, want=1)
    aican_case("AI: this caster's record, cancelled: yes", records=[(REC_TYPE, 0, 3)], rel=10, want=1)
    aican_case("AI: good standing, and this caster's record: no", records=[(REC_TYPE, 1, 3)], rel=70)
    aican_case("AI: standing 40 but the hero cannot cast it: no", rel=40, cancast=0)
    aican_case("AI: standing 40, the hero can cast, CanActivate refuses: no", rel=40, canact=0)
    aican_case("AI: no owner (index 0): no; nothing is read", owner=0, rel=10)

    m = M([(0x558FA000, 0x558FB000)])
    world(m, rel=10, owner=5, prace=7)
    m.stub(CANCASTSPELL, "THero.CanCastSpell", ret=1)
    slot = HEAP + 0x7500
    m.w32(SPELLVMT + 0x68, slot)
    m.stub(slot, "CanActivate", ret=1)
    got = run_of(m, A["aican"], m.frame(RET), eax=SPELL, edx=HERO)
    gr, rv = m.named("GetRace"), m.named("GetRelationValue")
    check("AI: the race looked up is the owner's wizard race: byte +0xA5 of player [[list+8]+4][owner]",
          got == RET and len(gr) == 1 and gr[0][1] == RACES and gr[0][2] == 7 and len(rv) == 1
          and rv[0][1] == RACEOBJ and rv[0][2] == UNDEAD, (gr[:1], rv[:1]))

    # ---- CanActivate
    def canact_case(title, records, refused):
        m = M([(0x5577D000, 0x5577E000), (0x557EF000, 0x557F0000), (0x558FA000, 0x558FB000)])
        world(m, records)
        m.stub(ORIG_CANACT, "TGlobalEnchantmentSpell.CanActivate", ret=0x5A)
        m.stub(0x55701210, "LoadResString")
        m.stub(0x557249FC, "TranslateRStr")
        m.stub(0x5575A4B0, "Format", pop=4,                      # its result goes through a stack parameter, which it pops
               fn=lambda: m.w32(m.u32(m.r("esp") + 4), S3))
        m.stub(LSTRASG, "LStrAsg", fn=lambda: m.w32(m.r("eax"), m.r("edx")))
        m.w32(MSG, 0)
        m.w32(FS, 0x12345678)
        esp = m.frame(RET)
        got = run_of(m, A["canact"], esp, eax=SPELL, edx=HERO, ecx=MSG, ebx=0x99999999, esi=0x55555555, edi=0x66666666)
        al = m.r("eax") & 0xFF
        good = got == RET and m.r("esp") == esp + 4 and m.u32(FS) == 0x12345678 and m.r("ebx") == 0x99999999 \
            and m.r("esi") == 0x55555555 and m.r("edi") == 0x66666666
        if refused:
            check(title, good and al == 0 and m.u32(MSG) == S3 and not m.named("TGlobalEnchantmentSpell.CanActivate"),
                  (got, al, m.u32(MSG) == S3, m.r("esp") - esp, [hex(m.r(n)) for n in ("ebx", "esi", "edi", "ebp")],
                   hex(m.u32(FS)), len(m.trace)))
        else:
            check(title, good and al == 0x5A and m.u32(MSG) == 0, (got, al, m.u32(MSG), m.r("esp") - esp,
                  [hex(m.r(n)) for n in ("ebx", "esi", "edi", "ebp")], hex(m.u32(FS))))

    canact_case("can cast: no record: the engine's own CanActivate runs", [], False)
    canact_case("can cast: another player's record: the engine's own runs", [(REC_TYPE, 1, 5)], False)
    canact_case("can cast: this caster's record, cancelled: the engine's own runs", [(REC_TYPE, 0, 3)], False)
    canact_case("can cast: another global of this caster: the engine's own runs", [(0x58, 1, 3)], False)
    canact_case("can cast: this caster's record standing: refused, the message handed out, frame and registers whole",
                [(0x58, 1, 3), (REC_TYPE, 1, 3)], True)

    m = M([(0x5577D000, 0x5577E000), (0x557EF000, 0x557F0000), (0x558FA000, 0x558FB000)])
    world(m, [(REC_TYPE, 1, 3)])
    m.w32(SPELL + 8, NAMEPTR)
    m.mu.mem_write(NAMEPTR, ansistr(SPELL_NAME))
    fmt = []

    def on_fmt():                                        # Format(eax fmt, edx @args, ecx argc-1, [esp+4] @result)
        args = m.r("edx")
        fmt.append((m.u32(args), bytes(m.mu.mem_read(args + 4, 1))[0]))
        m.w32(m.u32(m.r("esp") + 4), S3)
    m.stub(0x55701210, "LoadResString")
    m.stub(0x557249FC, "TranslateRStr")
    m.stub(0x5575A4B0, "Format", pop=4, fn=on_fmt)
    m.stub(LSTRASG, "LStrAsg", fn=lambda: m.w32(m.r("eax"), m.r("edx")))
    m.w32(MSG, 0)
    got = run_of(m, A["canact"], m.frame(RET), eax=SPELL, edx=HERO, ecx=MSG)
    name = bytes(m.mu.mem_read(fmt[0][0] + 8, 16)).split(b"\0")[0] if fmt else b""
    check("can cast: the refusal is built from the spell's own name, as a string argument",
          got == RET and fmt and fmt[0][1] == 0x0B and name == SPELL_NAME.encode() and m.u32(MSG) == S3, (fmt[:1], name))

    # ---- registration and the VMT copy
    m = M([(0x557EF000, 0x557F0000)])
    reg_calls = []
    m.stub(REGISTER_SPELL, "RegisterSpell", fn=lambda: reg_calls.append((m.r("eax"), m.r("edx"))))
    m.stub(WARDSPELL_CREATE, "TSpellWard.Create", ret=SPELL)
    m.w32(SPELL, 0x557EF6D8)
    m.stub(LSTRASG, "LStrAsg", fn=lambda: m.w32(m.r("eax"), m.r("edx")))
    m.stub(GETMEM, "GetMem", ret=HEAP + 0x8000)
    s_ebx, s_esi, s_edi, s_ebp = 0x76543210, 0x21212121, 0x43434343, 0x87878787
    esp = m.frame(RET)
    got = run_of(m, A["reg"], esp, eax=0xAAAAAAAA, edx=0xDDDDDDDD, ebx=s_ebx, esi=s_esi, edi=s_edi, ebp=s_ebp)
    copy = HEAP + 0x8040
    orig = bytes(m.mu.mem_read(0x557EF6D8 - VMT_NEG, VMT_BYTES))   # TSpellWard's VMT, as the copy's source
    got_copy = bytes(m.mu.mem_read(copy - VMT_NEG, VMT_BYTES))
    diff = [i for i in range(VMT_BYTES) if got_copy[i] != orig[i]]
    check("register: the vanilla call is replayed, then this spell is registered on the same control",
          got == RET and reg_calls == [(0xAAAAAAAA, 0xDDDDDDDD), (s_ebx, SPELL)], reg_calls)
    check("register: EBX, ESI, EDI, EBP are the caller's again and the stack is level",
          m.r("ebx") == s_ebx and m.r("esi") == s_esi and m.r("edi") == s_edi and m.r("ebp") == s_ebp
          and m.r("esp") == esp + 4)
    f = lambda off: m.u32(SPELL + off)
    check("register: the instance's figures", f(0x10) == SPELL_ID and f(0x14) == MANA and f(0x18) == RESEARCH
          and f(0x1C) == UPKEEP and bytes(m.mu.mem_read(SPELL + 0x20, 2)) == bytes([SPHERE, TIER]),
          (f(0x10), f(0x14), f(0x18), f(0x1C)))
    nm = bytes(m.mu.mem_read(f(8), 16)).split(b"\0")[0]          # a Delphi string variable holds the chars' address
    check("register: the object carries the spell's name", nm == SPELL_NAME.encode(), nm)
    check("register: the object points at the copy, whose self-pointer is itself and whose parent link is the class cell",
          m.u32(SPELL) == copy and m.u32(copy - 0x40) == copy and m.u32(copy - 0x18) == WARDSPELL_CELL,
          (hex(m.u32(SPELL)), hex(m.u32(copy - 0x40)), hex(m.u32(copy - 0x18))))
    slots = {0x5C: A["prefetch"], 0x68: A["canact"], 0x9C: A["aican"], 0xA0: A["create"]}
    own = set(range(4)) | set(range(VMT_NEG - 0x18, VMT_NEG - 0x14))        # the self-pointer and the parent link
    own |= {VMT_NEG + o + k for o in slots for k in range(4)}
    check("register: only the self-pointer, the parent link and the four slots differ from TSpellWard's VMT, "
          "each slot holding its cave", set(diff) <= own and all(m.u32(copy + o) == v for o, v in slots.items()),
          [hex(x) for x in diff])
    walk, chain = copy, []                               # System.IsClass's loop: the link is derefed each step
    while True:
        chain.append(walk)
        if walk == 0x557EF6D8 or len(chain) > 8:
            break
        walk = m.u32(m.u32(walk - 0x18))
    check("register: `is TSpellWard` holds for the copy: the link chain reaches TSpellWard's VMT",
          chain[-1] == 0x557EF6D8 and m.u32(WARDSPELL_CELL) == 0x557EF6D8, [hex(x) for x in chain])

    # ---- CreateEnchantment
    m = M([(0x557EF000, 0x557F0000)])
    REC = HEAP + 0x9000
    setup = []

    def on_setup():                                      # Setup(eax rec, dl type, ecx name, [esp+4] upkeep)
        setup.append((m.r("eax"), m.r("edx") & 0xFF, m.r("ecx"), m.u32(m.r("esp") + 4)))
    m.stub(WARD_CREATE, "TSpellWardEnchantment.Create", ret=REC)
    m.stub(GE_SETUP, "TGlobalEnchantment.Setup", fn=on_setup, pop=4)
    s_ebx, s_esi = 0x11112222, 0x33334444
    esp = m.frame(RET)
    got = run_of(m, A["create"], esp, eax=SPELL, ebx=s_ebx, esi=s_esi)
    nm = bytes(m.mu.mem_read(setup[0][2], 16)).split(b"\0")[0] if setup else b""
    check("create: a TSpellWardEnchantment record of type 0x59, named, upkeep 0; registers kept",
          got == RET and m.r("eax") == REC and len(setup) == 1 and setup[0][:2] == (REC, REC_TYPE)
          and setup[0][3] == UPKEEP and nm == SPELL_NAME.encode() and m.r("ebx") == s_ebx
          and m.r("esi") == s_esi and m.r("esp") == esp + 4, setup[:1])

    # ---- the AI's cast action
    def prefetch_case(title, aican, expense, want_action):
        m = M()
        m.w32(SPELL, SPELLVMT)
        m.w32(SPELL + 0x14, MANA)
        m.w32(SPELL + 0x1C, UPKEEP)
        m.w32(SPELL + 0x34, 0xFFFFFFFF)
        s_gate, s_new, s_setup, s_add = HEAP + 0x7100, HEAP + 0x7200, HEAP + 0x7300, HEAP + 0x7400
        m.w32(SPELLVMT + 0x9C, s_gate)
        m.w32(SPELLVMT + 0x54, s_new)
        m.w32(SPELLVMT + 0x58, s_setup)
        m.w32(AVMT + 8, s_add)                                # the action's own +8 takes the list
        m.w32(LIST, LISTVMT)
        m.w32(ACTION, AVMT)
        m.stub(s_gate, "AICanCastSpell", ret=aican)
        m.stub(s_new, "CreateCastSpellAction", ret=ACTION)
        m.stub(s_setup, "SetupCastSpellAction")
        m.stub(s_add, "Action.Add", pop=0)
        m.stub(AI_UPKEEP_PRIO, "AIUpkeepPriority", ret=5)
        exp = []

        def on_expense():
            e = m.r("esp")
            exp.append((m.r("edx"), m.r("ecx"), m.u32(e + 4), m.u32(e + 8)))
        m.stub(AI_EXPENSE, "AIRequestCastSpellExpense", ret=expense, pop=8, fn=on_expense)
        s_ebx, s_esi, s_edi = 0x9999AAAA, 0xBBBBCCCC, 0xDDDDEEEE
        esp = m.frame(RET)
        got = run_of(m, A["prefetch"], esp, eax=SPELL, edx=HERO, ecx=LIST, ebx=s_ebx, esi=s_esi, edi=s_edi)
        good = got == RET and m.r("ebx") == s_ebx and m.r("esi") == s_esi and m.r("edi") == s_edi \
            and m.r("esp") == esp + 4 and m.u32(SPELL + 0x34) == 0xFFFFFFFF
        adds = m.named("Action.Add")
        if want_action:
            good = good and exp == [(HERO, MANA, 5, UPKEEP)] and m.u32(ACTION + 0x18) == AI_PRIORITY \
                and len(adds) == 1 and adds[0][1] == ACTION and adds[0][2] == LIST
        else:
            good = good and not adds and m.u32(ACTION + 0x18) == 0 \
                and exp == ([(HERO, MANA, 5, UPKEEP)] if aican else [])
        check(title, good, (exp, len(adds)))

    prefetch_case("AI cast: gate passed, expense granted: one action, priority 750, given to the list", 1, 1, True)
    prefetch_case("AI cast: gate refused: nothing is asked, built or added", 0, 1, False)
    prefetch_case("AI cast: expense refused: the request was made, no action", 1, 0, False)

    print("\n%s" % ("all checks pass" if ok[0] else "SOME CHECKS FAIL"))
    sys.exit(0 if ok[0] else 1)


if __name__ == "__main__":
    if "--emulate" in sys.argv:
        emulate()
    else:
        main()
