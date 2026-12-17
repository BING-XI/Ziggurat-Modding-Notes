#!/usr/bin/env python
r"""
build_shockwave_push.py -- Shock Wave (spell 0x7F, Spells.pfs record 137) pushes each unit it
damages one hex away from the caster, in manual combat.  AoWTCPCK.dpl only.  From AoWx 1.37.420
(Inioch's patch_tc_shockwave_push_v1.py, read as a reference, never run); owner's rulings
2026-11-21 (04-spells-modded.md, "Shock Wave pushes"):
  * auto-combat: damage only, no push (it has no hex positions);
  * only units that took damage from this cast are pushed (AoWx pushes every survivor);
  * a push that would end on a wall, a gate, another unit, a flee hex, off the map, or on terrain
    the unit cannot enter (water for a walker, Sky or Chasm for a non-flyer) does not happen: the
    unit stays where it is and takes nothing extra.

THE SPELL IN MANUAL COMBAT (vanilla, TCAbRangedTE.Execute 0x0040B2F8; [ebp-4] the TE, [ebp-0x20] the
  effect).  Shock Wave is one long effect (kind 0x2C, [fx+0x14] 0x34, [fx+0x18] 0x7F).  The effect
  loop's special case 0x0040BCD1 sends map message 0x3100D (caster [TE+0x10]) to the hexes
  CenterHNtoHX(TE target [TE+0x20]/[TE+0x22], HN) on ticks [fx+0x10] 175 (HN 1..6), 200 (7..18) and
  225 (19..36); each unit HS takes its CA there and then (TTacticalCombatUnitHS 0x3100D handler),
  so when the HN 19..36 loop leaves at 0x0040BE50 every hit has landed.  The centre (the caster) is
  never struck.

THE HOOKS
  S  0x0040BD0B  tick 175, before ring 1 is struck: `mov dword [ebp-0x64],0x3100D` (7 B) ->
                 jmp cave_snap: the table (BSS, below) is tagged with this TE and filled with every
                 unit standing on HN 1..36 ([field] FindOwnedChild 0x220104 -> [HS+0x1C]; on the
                 level; not the caster): the combat unit, its hex and its hit points (TTacticalCombat
                 Unit VMT +0x88, TCombatUnit.GetHitPoints, AL).  Replays the mov, back to 0x0040BD12.
  P  0x0040BE50  after ring 3 is struck: `jmp 0x0040CAF2` (5 B) -> jmp cave_push, which ends with
                 that jmp.  Only a table tagged with this TE is used (the tag is cleared at once), so a
                 push never runs without its snapshot.
                 1. A recorded unit is pushed when it still stands on its recorded hex (the field's
                    FindOwnedChild 0x220104 is its HS, so a dead or moved unit is never dereferenced),
                    is enabled (VMT +0x60 TCombatUnit.GetEnabled: alive, not cargo) and has fewer
                    hit points than at tick 175.
                 2. Farthest from the centre first (pixel distance squared, HXtoHP), so outer units
                    make room for inner ones; equal distances in ring order.
                 3. The destination is the neighbour (CenterHNtoHX HN 1..6 of the unit's hex) farthest
                    from the centre, which must be farther than the unit's own hex.  When two
                    neighbours are equally far, each is tried in HN order.  It must be on the level
                    and hold no unit (FindChild 0x220104), no flee location (0x220528, the class
                    ExecuteDefaultMove's flee test asks for) and no standing wall or gate section
                    (0x220504 / 0x220506 with [+0x20] > 0; rubble is left to the engine).  Then the
                    engine's own move from the unit's hex to it, asked as the battle AI asks it
                    (0x0041A9EA): a TCombatMoveControlSettings (class cell 0x004129A8) with source,
                    destination, the HS at +0x9C, flags 2 at +0x1AC, the unit's move table
                    (CreateMovePointTable) and its player, then the move control's VMT +4 ProcessMove
                    (AoWCombatMap +0xFC; build_wotw_field_tc.py's g_pm first, so a grounded flyer is
                    checked as a walker).  Valid only if the path it finds is the direct step: two
                    nodes, node 0 the destination.  Anything else and the unit stays.
                 4. The move: Void Step's one-step warp as AoWx makes it -- a TMovepath [destination,
                    source] with zero step cost, CreateCombatMoveTE(unit, path), Validate, [TE+0x18] = 1,
                    TCombatMoveTE.ExecuteDefaultMove (HS MoveTo, AddHS, MovedTo, fog and redraw), then
                    both freed.  The move TE is never submitted: this runs inside the spell's own TE on
                    every peer.  ExecuteDefaultMove zeroes an AI or auto-controlled unit's moves
                    ([TCU+0x5C], 0x004085C5); the cave saves and restores them, so a push costs no
                    moves.  DefaultMove is not called, so a push draws no free swing and no Vafur
                    Flames step.  MovedTo still lights a Fire Walker's (ability 0x2B) fire on the new
                    hex.
                 No animation: the unit is on its new hex when the third ring has struck.

STATE  AoWTCPCK BSS 0x0046CB00-0x0046CC3F (loader-zeroed page slack, reached PIC): +0 the TE tag,
  +4 the count, +8 36 entries of 8 bytes (combat unit, x, y, hit points, pad); 0x128 bytes used.

Randomness: none.  No draw in either cave: which unit moves where depends only on replicated
state (positions, hit points after the CAs, terrain), in TE code that runs on every peer.  The
battle replay re-runs the logged CAs, not TE code (12-re-toolchain.md section 4.5a), so a replay
shows no push.

Slot 0x0045D100-0x0045D8FF, exclusive (cave_snap 0x0045D100, cave_push 0x0045D200).  PIC: rel32 to
in-module code and thunks, one call/pop anchor per cave for 0x00469420 (the combat container),
0x0046C064 (AoWCombatMap), 0x004129A8 (the settings class), 0x0046E940 (the TMovepath class) and
the table.  Surgical --undo (both hooks back to vanilla, the slot zeroed; the BSS needs nothing).

Couplings
  * Moves pass through build_flight_fall.py's tc_flee (0x00408374), build_tactical_los.py's two
    explore calls (0x00408480, 0x004084B2) and, for the validity check, build_wotw_field_tc.py's
    g_pm (TCombatMoveControl VMT +4).  None of them is changed here; undoing any of them leaves
    this script working on the vanilla code beneath.
  * build_combatlog_endings.py's flee line (0x004083B8) is never reached: no push ends on a flee hex.
  * Nothing else hooks TCAbRangedTE.Execute's Shock Wave case (0x0040BCD1..0x0040BE54).

Proved: build_scripts/shockwave_push_emulate.py runs both caves under unicorn against a stub battle
map (HSEPack's own CenterHNtoHX and HXtoHP).
Unproven, static checks cannot reach it: a push in a battle, the engine's move check on every
terrain, and the look of a unit jumping one hex as the third ring lands.

    python build_scripts/build_shockwave_push.py            dry run + state
    python build_scripts/build_shockwave_push.py --apply
    python build_scripts/build_shockwave_push.py --undo
    python build_scripts/build_shockwave_push.py --dis
"""
import os, re, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run
from piccave import pic

SPELL = 0x7F
SLOT = (0x0045D100, 0x0045D900)
PINNED = {"cave_snap": 0x0045D100, "cave_push": 0x0045D200}
TAB, TAB_END = 0x0046CB00, 0x0046CC40   # BSS: tag, count, MAXV x (unit, x, y, hp, pad)
MAXV = 36                               # HN 1..36: the three rings

# AoWTCPCK thunks and code: (va, the import or export it must be)
T = {
    "GETMAPLEVEL": (0x00401E64, "HSEPack.dpl!HSEngine.TMapContainer.GetMapLevel"),
    "GETFIELD":    (0x00401E54, "HSEPack.dpl!HSEngine.TMapLevel.GetField"),
    "CENTERHN":    (0x004022AC, "HSEPack.dpl!HSEngine.CenterHNtoHX"),
    "HXTOHP":      (0x004022BC, "HSEPack.dpl!HSEngine.HXtoHP"),
    "MCS_CREATE":  (0x0040263C, "AoWEPACK.dpl!AoWE.TMoveControlSettings.Create"),
    "MCS_SETSRC":  (0x0040266C, "AoWEPACK.dpl!AoWE.TMoveControlSettings.SetSourcePos"),
    "MCS_SETDST":  (0x00402674, "AoWEPACK.dpl!AoWE.TMoveControlSettings.SetDestinationPos"),
    "CREATEMPT":   (0x004029BC, "AoWEPACK.dpl!AoWE.TAbstractUnit.CreateMovePointTable"),
    "GETPLAYER":   (0x00402544, "AoWEPACK.dpl!AoWE.TCombatObject.GetPlayer"),
    "XYL_CREATE":  (0x00401AFC, "HSEPack.dpl!HSEngine.TXYLList.Create"),
    "XYL_ADD":     (0x00401B04, "HSEPack.dpl!HSEngine.TXYLList.Add"),
    "OBJ_FREE":    (0x00401050, "VCL30.dpl!System.TObject.Free"),
}
CODE = {
    "CREATEMOVETE": (0x0040F548, "CombatTE.CreateCombatMoveTE"),
    "VALIDATE":     (0x004081EC, "CombatTE.TCombatMoveTE.Validate"),
    "EXECDEFMOVE":  (0x00408278, "CombatTE.TCombatMoveTE.ExecuteDefaultMove"),
}
VAR_CONTAINER = 0x00469420              # -> -> the combat container ([+0x10] the map container)
VAR_COMBATMAP = 0x0046C064              # AoWTC.AoWCombatMap ([+0xFC] its TCombatMoveControl)
CLS_SETTINGS = 0x004129A8               # class cell: TCombatMoveControlSettings
CLS_MOVEPATH = 0x0046E940               # import cell: AoWEPACK AoWE..TMovepath
VMT_TCU = 0x00412B4C                    # TTacticalCombatUnit
TCU_SLOTS = {0x60: "AoWEPACK.dpl!AoWE.TCombatUnit.GetEnabled",
             0x88: "AoWEPACK.dpl!AoWE.TCombatUnit.GetHitPoints"}
UNIT_HS, WALL, GATE, FLEE = 0x220104, 0x220504, 0x220506, 0x220528
L_W, L_H = 0x0C, 0x10

SITES = {   # name: (va, vanilla bytes, resume, function lo, hi)
    "S": (0x0040BD0B, bytes.fromhex("c7459c0d100300"), 0x0040BD12, 0x0040B2F8, 0x0040D290),
    "P": (0x0040BE50, bytes.fromhex("e99d0c0000"), 0x0040CAF2, 0x0040B2F8, 0x0040D290),
}
A = {k: v[0] for k, v in {**T, **CODE}.items()}
FIELDS = {"TAB": TAB, "CONTAINER": VAR_CONTAINER, "COMBATMAP": VAR_COMBATMAP,
          "SETCLS": CLS_SETTINGS, "PATHCLS": CLS_MOVEPATH}


def c_snap(va):
    """Tick 175.  [ebp-4] the TE.  Own scratch at ESP: +0 x, +4 y, +8 HN, +0xC the level."""
    src = f"""
        pushad
        {{ANC}}
        mov  esi, dword ptr [ebp - 4]
        lea  edi, [ebx + {{TAB}}]
        mov  dword ptr [edi], esi
        mov  dword ptr [edi + 4], 0
        sub  esp, 0x10
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {A['GETMAPLEVEL']:#x}
        test eax, eax
        je   s_done
        mov  dword ptr [esp + 0xc], eax
        mov  dword ptr [esp + 8], 1
    s_hex:
        mov  eax, esp
        push eax
        lea  eax, [esp + 8]
        push eax
        mov  ecx, dword ptr [esp + 0x10]
        movzx edx, word ptr [esi + 0x22]
        movzx eax, word ptr [esi + 0x20]
        call {A['CENTERHN']:#x}
        mov  eax, dword ptr [esp + 0xc]
        mov  edx, dword ptr [esp]
        cmp  edx, dword ptr [eax + {L_W:#x}]
        jae  s_next
        mov  ecx, dword ptr [esp + 4]
        cmp  ecx, dword ptr [eax + {L_H:#x}]
        jae  s_next
        call {A['GETFIELD']:#x}
        test eax, eax
        je   s_next
        mov  edx, {UNIT_HS:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   s_next
        mov  eax, dword ptr [eax + 0x1c]
        test eax, eax
        je   s_next
        cmp  eax, dword ptr [esi + 0x10]
        je   s_next
        mov  ecx, dword ptr [edi + 4]
        cmp  ecx, {MAXV}
        jae  s_next
        lea  ecx, [edi + ecx*8 + 8]
        mov  dword ptr [ecx], eax
        mov  dl, byte ptr [esp]
        mov  byte ptr [ecx + 4], dl
        mov  dl, byte ptr [esp + 4]
        mov  byte ptr [ecx + 5], dl
        push ecx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x88]
        pop  ecx
        mov  byte ptr [ecx + 6], al
        inc  dword ptr [edi + 4]
    s_next:
        inc  dword ptr [esp + 8]
        cmp  dword ptr [esp + 8], {MAXV}
        jbe  s_hex
    s_done:
        add  esp, 0x10
        popad
        mov  dword ptr [ebp - 0x64], 0x3100d
        jmp  {SITES['S'][2]:#x}
    """
    return pic(src, va, "ebx", {k: FIELDS[k] for k in ("TAB", "CONTAINER")})


PUSH_FRAME = """
    Frame of cave_push (EBP its own; EBX the anchor, EDI the table, ESI the current entry):
      -4 level   -8/-0xC centre pixel   -0x10 entry index   -0x14/-0x18 neighbour x, y
      -0x1C/-0x20 HXtoHP out   -0x24 HN   -0x28 best d2   -0x2C the unit's d2   -0x30/-0x34 unit x, y
      -0x38 unit   -0x3C settings   -0x40 path   -0x44 move TE   -0x48 saved moves
      -0x4C picked entry   -0x54 destination field   -0x140 + 4i  d2 of entry i (-1: not pushed)
"""


def c_push(va):
    src = f"""
        pushad
        mov  esi, dword ptr [ebp - 4]
        push ebp
        mov  ebp, esp
        sub  esp, 0x140
        {{ANC}}
        lea  edi, [ebx + {{TAB}}]
        cmp  dword ptr [edi], esi
        jne  p_out
        mov  dword ptr [edi], 0
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {A['GETMAPLEVEL']:#x}
        test eax, eax
        je   p_out
        mov  dword ptr [ebp - 4], eax
        lea  ecx, [ebp - 0xc]
        push ecx
        lea  ecx, [ebp - 8]
        movzx edx, word ptr [esi + 0x22]
        movzx eax, word ptr [esi + 0x20]
        call {A['HXTOHP']:#x}
        mov  dword ptr [ebp - 0x10], 0
    d_loop:
        mov  ecx, dword ptr [ebp - 0x10]
        cmp  ecx, dword ptr [edi + 4]
        jae  p_round
        mov  dword ptr [ebp + ecx*4 - 0x140], -1
        call check
        test eax, eax
        je   d_next
        movzx eax, byte ptr [esi + 4]
        movzx edx, byte ptr [esi + 5]
        call hxd2
        mov  ecx, dword ptr [ebp - 0x10]
        mov  dword ptr [ebp + ecx*4 - 0x140], eax
    d_next:
        inc  dword ptr [ebp - 0x10]
        jmp  d_loop

    p_round:
        mov  dword ptr [ebp - 0x4c], -1
        mov  dword ptr [ebp - 0x28], -1
        xor  ecx, ecx
    p_scan:
        cmp  ecx, dword ptr [edi + 4]
        jae  p_pick
        mov  eax, dword ptr [ebp + ecx*4 - 0x140]
        cmp  eax, dword ptr [ebp - 0x28]
        jle  p_sn
        mov  dword ptr [ebp - 0x28], eax
        mov  dword ptr [ebp - 0x4c], ecx
    p_sn:
        inc  ecx
        jmp  p_scan
    p_pick:
        mov  ecx, dword ptr [ebp - 0x4c]
        test ecx, ecx
        js   p_out
        mov  eax, dword ptr [ebp + ecx*4 - 0x140]
        mov  dword ptr [ebp - 0x2c], eax
        mov  dword ptr [ebp + ecx*4 - 0x140], -1
        call push_one
        jmp  p_round

    p_out:
        mov  esp, ebp
        pop  ebp
        popad
        jmp  {SITES['P'][2]:#x}

    field_at:
        mov  eax, dword ptr [ebp - 4]
        cmp  edx, dword ptr [eax + {L_W:#x}]
        jae  fa_no
        cmp  ecx, dword ptr [eax + {L_H:#x}]
        jae  fa_no
        call {A['GETFIELD']:#x}
        ret
    fa_no:
        xor  eax, eax
        ret

    hxd2:
        lea  ecx, [ebp - 0x20]
        push ecx
        lea  ecx, [ebp - 0x1c]
        call {A['HXTOHP']:#x}
        mov  eax, dword ptr [ebp - 0x1c]
        sub  eax, dword ptr [ebp - 8]
        imul eax, eax
        mov  ecx, dword ptr [ebp - 0x20]
        sub  ecx, dword ptr [ebp - 0xc]
        imul ecx, ecx
        add  eax, ecx
        ret

    nbr:
        lea  eax, [ebp - 0x14]
        push eax
        lea  eax, [ebp - 0x18]
        push eax
        mov  ecx, dword ptr [ebp - 0x24]
        mov  edx, dword ptr [ebp - 0x34]
        mov  eax, dword ptr [ebp - 0x30]
        call {A['CENTERHN']:#x}
        ret

    check:
        mov  ecx, dword ptr [ebp - 0x10]
        lea  esi, [edi + ecx*8 + 8]
        movzx edx, byte ptr [esi + 4]
        movzx ecx, byte ptr [esi + 5]
        call field_at
        test eax, eax
        je   ck_no
        mov  edx, {UNIT_HS:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   ck_no
        mov  eax, dword ptr [eax + 0x1c]
        cmp  eax, dword ptr [esi]
        jne  ck_no
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        je   ck_no
        mov  eax, dword ptr [esi]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x88]
        cmp  al, byte ptr [esi + 6]
        jae  ck_no
        mov  eax, dword ptr [esi]
        ret
    ck_no:
        xor  eax, eax
        ret

    push_one:
        lea  esi, [edi + ecx*8 + 8]
        mov  eax, dword ptr [esi]
        mov  dword ptr [ebp - 0x38], eax
        movzx eax, byte ptr [esi + 4]
        mov  dword ptr [ebp - 0x30], eax
        movzx eax, byte ptr [esi + 5]
        mov  dword ptr [ebp - 0x34], eax
        mov  eax, dword ptr [ebp - 0x2c]
        mov  dword ptr [ebp - 0x28], eax
        mov  dword ptr [ebp - 0x24], 1
    po_n1:
        call nbr
        mov  eax, dword ptr [ebp - 0x14]
        mov  edx, dword ptr [ebp - 0x18]
        call hxd2
        cmp  eax, dword ptr [ebp - 0x28]
        jle  po_n1x
        mov  dword ptr [ebp - 0x28], eax
    po_n1x:
        inc  dword ptr [ebp - 0x24]
        cmp  dword ptr [ebp - 0x24], 6
        jbe  po_n1
        mov  eax, dword ptr [ebp - 0x28]
        cmp  eax, dword ptr [ebp - 0x2c]
        jle  po_ret
        mov  dword ptr [ebp - 0x24], 1
    po_n2:
        call nbr
        mov  eax, dword ptr [ebp - 0x14]
        mov  edx, dword ptr [ebp - 0x18]
        call hxd2
        cmp  eax, dword ptr [ebp - 0x28]
        jne  po_n2x
        mov  edx, dword ptr [ebp - 0x14]
        mov  ecx, dword ptr [ebp - 0x18]
        call field_at
        test eax, eax
        je   po_n2x
        mov  dword ptr [ebp - 0x54], eax
        call dest_ok
        test al, al
        je   po_n2x
        call do_move
        ret
    po_n2x:
        inc  dword ptr [ebp - 0x24]
        cmp  dword ptr [ebp - 0x24], 6
        jbe  po_n2
    po_ret:
        ret

    dest_ok:
        mov  eax, dword ptr [ebp - 0x54]
        mov  edx, {UNIT_HS:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x7c]
        test eax, eax
        jne  dk_no
        mov  eax, dword ptr [ebp - 0x54]
        mov  edx, {FLEE:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x7c]
        test eax, eax
        jne  dk_no
        mov  eax, dword ptr [ebp - 0x54]
        mov  edx, {WALL:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x7c]
        test eax, eax
        je   dk_gate
        cmp  dword ptr [eax + 0x20], 0
        jne  dk_no
    dk_gate:
        mov  eax, dword ptr [ebp - 0x54]
        mov  edx, {GATE:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x7c]
        test eax, eax
        je   dk_eng
        cmp  dword ptr [eax + 0x20], 0
        jne  dk_no
    dk_eng:
        xor  ecx, ecx
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{SETCLS}}]
        call {A['MCS_CREATE']:#x}
        mov  dword ptr [ebp - 0x3c], eax
        push 0
        mov  ecx, dword ptr [ebp - 0x34]
        mov  edx, dword ptr [ebp - 0x30]
        mov  eax, dword ptr [ebp - 0x3c]
        call {A['MCS_SETSRC']:#x}
        push 0
        mov  ecx, dword ptr [ebp - 0x18]
        mov  edx, dword ptr [ebp - 0x14]
        mov  eax, dword ptr [ebp - 0x3c]
        call {A['MCS_SETDST']:#x}
        mov  eax, dword ptr [ebp - 0x38]
        mov  eax, dword ptr [eax + 0x60]
        mov  edx, dword ptr [ebp - 0x3c]
        mov  dword ptr [edx + 0x9c], eax
        mov  byte ptr [edx + 0x1ac], 2
        add  edx, 0xac
        mov  eax, dword ptr [ebp - 0x38]
        mov  eax, dword ptr [eax + 0x4c]
        call {A['CREATEMPT']:#x}
        mov  eax, dword ptr [ebp - 0x38]
        call {A['GETPLAYER']:#x}
        mov  edx, dword ptr [ebp - 0x3c]
        mov  byte ptr [edx + 0x6c], al
        mov  eax, dword ptr [ebx + {{COMBATMAP}}]
        mov  eax, dword ptr [eax + 0xfc]
        mov  edx, dword ptr [ebp - 0x3c]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 4]
        xor  eax, eax
        mov  edx, dword ptr [ebp - 0x3c]
        mov  edx, dword ptr [edx + 0x68]
        cmp  dword ptr [edx + 8], 2
        jne  dk_free
        mov  edx, dword ptr [edx + 4]
        movzx edx, word ptr [edx]
        mov  ecx, dword ptr [ebp - 0x18]
        shl  ecx, 8
        or   ecx, dword ptr [ebp - 0x14]
        cmp  edx, ecx
        sete al
    dk_free:
        push eax
        mov  eax, dword ptr [ebp - 0x3c]
        call {A['OBJ_FREE']:#x}
        pop  eax
        ret
    dk_no:
        xor  eax, eax
        ret

    do_move:
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{PATHCLS}}]
        call {A['XYL_CREATE']:#x}
        mov  dword ptr [ebp - 0x40], eax
        mov  edx, dword ptr [ebp - 0x18]
        shl  edx, 8
        or   edx, dword ptr [ebp - 0x14]
        call {A['XYL_ADD']:#x}
        mov  edx, dword ptr [ebp - 0x34]
        shl  edx, 8
        or   edx, dword ptr [ebp - 0x30]
        mov  eax, dword ptr [ebp - 0x40]
        call {A['XYL_ADD']:#x}
        mov  edx, dword ptr [ebp - 0x40]
        mov  eax, dword ptr [ebp - 0x38]
        call {A['CREATEMOVETE']:#x}
        test eax, eax
        je   dm_path
        mov  dword ptr [ebp - 0x44], eax
        call {A['VALIDATE']:#x}
        test al, al
        je   dm_te
        mov  eax, dword ptr [ebp - 0x38]
        mov  eax, dword ptr [eax + 0x5c]
        mov  dword ptr [ebp - 0x48], eax
        mov  eax, dword ptr [ebp - 0x44]
        mov  dword ptr [eax + 0x18], 1
        call {A['EXECDEFMOVE']:#x}
        mov  eax, dword ptr [ebp - 0x38]
        mov  edx, dword ptr [ebp - 0x48]
        mov  dword ptr [eax + 0x5c], edx
    dm_te:
        mov  eax, dword ptr [ebp - 0x44]
        call {A['OBJ_FREE']:#x}
    dm_path:
        mov  eax, dword ptr [ebp - 0x40]
        call {A['OBJ_FREE']:#x}
        ret
    """
    return pic(src, va, "ebx", FIELDS)


BUILDERS = [("cave_snap", c_snap), ("cave_push", c_push)]


def layout():
    blobs = [(name, PINNED[name], b(PINNED[name])) for name, b in BUILDERS]
    ends = sorted((va, va + len(blob), name) for name, va, blob in blobs)
    for (a0, a1, an), (b0, _b1, bn) in zip(ends, ends[1:] + [(SLOT[1], 0, "slot end")]):
        assert a1 <= b0, "%s (%d B) runs into %s -- move the pins" % (an, a1 - a0, bn)
    return blobs


def _names():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re_tools"))
    from aowsyms import get_symbols
    _pe, _base, exp, iat = get_symbols("AoWTCPCK.dpl")
    _pe2, _b2, exp2, _iat2 = get_symbols("AoWEPACK.dpl")
    return exp, iat, exp2


def self_checks(blobs):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for name, va, blob in blobs:
        code = blob.rstrip(b"\x90")
        ins = list(md.disasm(code, va))
        assert sum(i.size for i in ins) == len(code), "%s does not disassemble cleanly" % name
        for i in ins:
            if i.mnemonic == "push" and i.op_str.startswith("0x"):
                assert int(i.op_str, 16) < 0x80, "%s %08X: push %s" % (name, i.address, i.op_str)
            if i.mnemonic.startswith("j") or i.mnemonic == "call":
                if i.op_str.startswith("0x"):
                    t = int(i.op_str, 16)
                    ok = SLOT[0] <= t < SLOT[1] or t in A.values() or \
                        t in (SITES["S"][2], SITES["P"][2])
                    assert ok, "%s %08X: %s %s goes nowhere expected" % (name, i.address, i.mnemonic, i.op_str)
    d = open(P.TARGET, "rb").read()
    exp, iat, exp2 = _names()
    for key, (va, want) in T.items():
        o = P.va2off(d, va)
        assert d[o:o + 2] == b"\xff\x25", "%s %08X is not a jmp [iat] thunk" % (key, va)
        got = iat.get(struct.unpack_from("<I", d, o + 2)[0])
        assert got == want, "%s %08X imports %s, not %s" % (key, va, got, want)
    for key, (va, want) in CODE.items():
        assert exp.get(va) == want, "%s %08X is %s, not %s" % (key, va, exp.get(va), want)
    assert iat.get(CLS_MOVEPATH) == "AoWEPACK.dpl!AoWE..TMovepath", "TMovepath cell moved"
    rd = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    cls = rd(CLS_SETTINGS)
    name = d[P.va2off(d, rd(cls - 0x20)):][:40]
    assert name[1:1 + name[0]] == b"TCombatMoveControlSettings", "class cell %08X: %r" % (CLS_SETTINGS, name)
    name = d[P.va2off(d, rd(VMT_TCU - 0x20)):][:40]
    assert name[1:1 + name[0]] == b"TTacticalCombatUnit", "TTacticalCombatUnit VMT moved"
    for slot, want in TCU_SLOTS.items():
        t = rd(VMT_TCU + slot)
        o = P.va2off(d, t)
        got = iat.get(struct.unpack_from("<I", d, o + 2)[0]) if d[o:o + 2] == b"\xff\x25" else exp.get(t)
        assert got == want, "TTacticalCombatUnit +%#x is %s, not %s" % (slot, got, want)
    # the vanilla Shock Wave case this hooks: spell 0x7F, tick 175, rings HN 1..6 / 7..18 / 19..36
    cmp_tick = [(0x0040BCE1, bytes.fromhex("8378187f")), (0x0040BCF1, bytes.fromhex("2daf000000")),
                (0x0040BD6E, bytes.fromhex("837df007")), (0x0040BDDC, bytes.fromhex("837df013")),
                (0x0040BE4A, bytes.fromhex("837df025"))]
    for va, want in cmp_tick:
        got = d[P.va2off(d, va):P.va2off(d, va) + len(want)]
        assert got == want, "Shock Wave case changed at %08X: %s" % (va, got.hex())
    # nothing else in the build scripts names this script's BSS table
    here = os.path.dirname(os.path.abspath(__file__))
    pat = re.compile(r"0x0*46c[bc][0-9a-f]{2}\b", re.I)
    for fn in sorted(os.listdir(here)):
        if fn.endswith(".py") and fn != os.path.basename(__file__) and pat.search(open(os.path.join(here, fn), errors="replace").read()):
            sys.exit("ABORT: %s also names AoWTCPCK BSS 0x46CB00-0x46CC3F" % fn)
    bss = [s for s in P.sections(d)[1] if s[1] == 0x6C000]
    assert bss and TAB_END <= 0x0046D000, "the table is not in the BSS page"


def main():
    blobs = layout()
    self_checks(blobs)
    hooks, interior = [], []
    target = {"S": "cave_snap", "P": "cave_push"}
    for name, (va, van, _resume, flo, fhi) in SITES.items():
        hooks.append((va, van, jmp_to(va, PINNED[target[name]], len(van))))
        interior.append((va, va + len(van), flo, fhi))
    run("build_shockwave_push -- Shock Wave pushes the units it damages (AoWTCPCK)", hooks, blobs,
        SLOT, interior)


if __name__ == "__main__":
    main()
