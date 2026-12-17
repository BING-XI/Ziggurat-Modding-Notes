#!/usr/bin/env python
r"""
build_thunderstrike_tc.py -- the AoWTCPCK half of Thunderstrike (ability 0x21): the strike in manual
combat.  AoWEPACK half (registration, auto-combat): build_thunderstrike.py.  Owner's design
2026-11-20 (03-abilities-added.md, "Thunderstrike").

THE STRIKE  AbilTypes[0x21] = 7, Call Flames' category, in the relocated table 0x469440 and (so that
  build_abiltypes_relocate.py still reads its head as populated) the dead original 0x467248.  Kind 7
  has no flight: NextStrike's case 0x0040D734 puts one path point on the aimed hex and the unit there
  in [fx+0x2C]; TfxHS.Show draws image slot 0 there (0x0042FB75) and flags the effect landed when the
  sequence ends (0x0042F928); TCAbRangedTE.Execute then strikes that unit as any ranged hit
  (0x0040C351..0x0040C636).  Category 7 is selectable (0x0041EC72) and is treated as a ranged attack at
  the click.
  M  0x00427235  MakeAbilPath's default exit for ids below 0x34, `jmp 0x004275EC` (5 B) ->
                 jmp cave_arc: 0x21 -> 0x0042730A, Call Flames' "no path" (one point on the
                 shooter's hex, no obstruction list), used by the aiming preview.  Others: as before.
THE SCATTER (owner: 10 % the aimed hex, 7 % each of its six neighbours, 4 % each of the twelve hexes
  two away)
  S  0x0040D734  NextStrike's kind-7 case head, `mov eax,[ebp-4] / cmp byte [eax+0x24],0x17`
                 (7 B) -> jmp cave_scatter: for an ability TE ([TE+0x14]; a spell TE holds 0x34) of
                 0x21, one synced Random(100) r: r < 10 keeps the aim, r < 52 is HN 1 + (r-10) div 7,
                 else HN 7 + (r-52) div 4 (CenterHNtoHX numbering: ring 1 is HN 1-6, ring 2 HN 7-18).
                 The hex must be on the level, past column 0, not Border terrain (0xF) and not the
                 shooter's own (build_satchels_tc.py's rule); otherwise the aim stands, so an invalid
                 hex's share goes to the aimed hex.  The TE's aimed hex [TE+0x20]/[TE+0x22] is
                 rewritten, so the drawn strike and the struck unit follow it.  Then it replays the
                 two instructions and rejoins at the `jne` 0x0040D73B.  Each strike of a multi-shot
                 attack would roll on its own (Thunderstrike has one).
THE SPLASH (owner: half damage to the units next to where it lands, the shooter and own units too)
  L  0x0040C609  TCAbRangedTE.Execute's landing, after the landing hex [ebp-0x28]/[ebp-0x2C] is
                 known and before the main CA is executed, `mov eax,[ebp-0x20] / cmp dword
                 [eax+0x30],0` (7 B) -> jmp cave_splash.  Reached once per landed effect (the landed
                 branch, [fx+0xC]); for an effect of 0x21 every standing unit on HN 1..6 of the landing
                 hex (bounds-checked against the level) is struck as vanilla strikes a missile's target
                 (build_satchels_tc.py's landing loop): a synced reseed of RandSeed from the map
                 Random, CreateRangedAttackCA(0x21, shooter, unit) with the ability's damage byte
                 [ab+0x29] halved around the call (10 -> 5; ATK 13 against DEF as for the main
                 strike), the damage-type icons, on damage the flinch and blood, TCombat.
                 ExecuteCombatAction, the CA freed.  The landing hex itself takes the main strike
                 only.  An empty landing hex still splashes.  Walls and structures are not touched.
THE AIMING NUMBERS
  P  0x00427F07  TRangedPathHS.Show after its try frame, `mov eax,[ebp-4] / cmp dword [eax+0x18],0`
                 (7 B) -> jmp cave_odds: with Thunderstrike armed and a path computed (the first
                 click on a hex in range), the round sign and number vanilla uses for interception
                 chances (image 1 of the preview's library [+0xC] at hex pixel +5/+5, font
                 AoWEngine+0x68 colour 0 centred at +16/+12) on each valid hex of the 19: 7 on ring
                 1, 4 on ring 2, and on the aimed hex 10 plus the share of every invalid hex.  Drawn
                 before vanilla's own preview (a no-path ability has no interception signs).  Then
                 it replays the two instructions and rejoins at the `je` 0x00427F0E.
THE AI
  I  0x004175E3  TCAI.CheckUnit's ability ladder, the exit for ids 0x1A..0x2D that no rung takes
                 (Call Flames 0x1F leaves here: vanilla never scores it), `jmp 0x004176FB` (5 B) ->
                 jmp cave_ai.  For 0x21 the value [ebp-0x64] becomes the strike's expectation over
                 the 37 hexes within 3 of the aimed hex: each hex u weighs 2*p(u) + the sum of p over
                 its six neighbours (p = 10/7/4 by distance from the aim, 0 beyond; half units, so the
                 sum is divided by 200), times TCAI.EvalHex (0x00414754) for the unit there, own units
                 counting against (the shooter included).  Score [ebp-0x58] = 0 (no path: nothing in
                 the way), so CheckUnit takes the shot from where it stands when the value is
                 positive.  Hexes off the level are skipped; the invalid-hex shares are ignored.
                 Any other id leaves at 0x004176FB as before.

Randomness: P1 SYNCED DRAW in S: NextStrike is in AoWTCPCK's SYNC list (the interception roll
0x0040EE5B is TAoWHSMap.Random), drawn through the 0x0046E8D4 cell, gated on the TE's ability id
alone, so every peer draws once per strike.  P1 again in L: before each splashed unit's CA,
RandSeed := map Random(0xFFFFFF), vanilla's own reseed at 0x0040C351; the count depends only on which
hexes hold standing units (replicated state).  Both draws are in TE code, which the battle replay
does not re-run (it replays the logged CAs, 12-re-toolchain.md §4.5a).  RandSeed is not restored, as
vanilla's draws here do not.  P and I draw nothing.

Slot 0x0045C000-0x0045CFFF, exclusive; the five hook-target caves pinned.  PIC: rel32 to in-module
code and thunks, call/pop anchors for the data cells (0x00469420 the combat container, 0x0046E8D0
AoWHSSet, 0x0046E8D4 AoWHSMap, 0x0046E8CC AoWEngine, 0x0046DC08 RandSeed, 0x0046C064 the AI's map).
Surgical --undo.

Couplings
  * build_satchels_tc.py owns MakeAbilPath's 0x0042723A, CheckUnit's 0x004175E8, the landing's
    0x0040C31F/0x0040C6E7 and the preview's exit 0x00428879; build_banejavelin.py 0x0042725C and
    0x00417619; build_flamingskull.py 0x004271FD and 0x004175AD; build_sand_storm_tc.py NextStrike's
    missile branch (kinds 1-3, which Thunderstrike never takes: lightning is not blown off course).
    None shares a byte with these hooks.
  * build_abiltypes_relocate.py --undo zeroes ids 170..255 only; this script's byte is below.

Proved: build_scripts/thunderstrike_emulate.py runs all five caves under unicorn with HSEPack's own
CenterHNtoHX, dHXtoRad and HXtoHP: the HN rings, every r of the scatter against the 10/7/4 table
(column 0, Border terrain and the shooter's hex keep the aim), the 19 numbers summing to 100, the
splash striking only standing neighbours at DAM 5 with the byte restored, one reseed each, and the
AI's 37 weights (sum 800 half-units); esp and the callee-saved registers hold.  The game launches
with every hook in place (rebased AoWTCPCK, 2026-11-20).
Unproven, static checks cannot reach it: the bolt's placement and the numbers on screen, the strike
and the splash in a battle, and how the AI's weighting plays.

    python build_scripts/build_thunderstrike_tc.py            dry run + state
    python build_scripts/build_thunderstrike_tc.py --apply
    python build_scripts/build_thunderstrike_tc.py --undo
    python build_scripts/build_thunderstrike_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run
from piccave import pic

ID = 0x21
CATEGORY = 7                            # Call Flames': no flight, the strike drawn at the target
ABILTYPES, ABILTYPES_OLD = 0x00469440, 0x00467248
ABILTYPES_REF = 0x0041EC66
P_AIM, P_RING1, P_RING2 = 10, 7, 4      # owner 2026-11-20, percent per hex
SLOT = (0x0045C000, 0x0045D000)
PINNED = {"cave_arc": 0x0045C000, "cave_scatter": 0x0045C040, "cave_splash": 0x0045C200,
          "cave_ai": 0x0045C400, "cave_odds": 0x0045C600}

# AoWTCPCK code and thunks
CENTERHN, DHXTORAD = 0x004022AC, 0x004022A4
GETMAPLEVEL, GETFIELD = 0x00401E64, 0x00401E54
GETABILITY = 0x00402704                 # thunk -> TAbilityControl.GetAbility(eax=[set+0x80], edx=id)
RANDOM = 0x0040298C                     # thunk -> TAoWHSMap.Random(map, n): synced
XYZ_COUNT = 0x00402DFC
HXTOHP = 0x004022BC
GET_TCU = 0x0041D2E8                    # the move control's selected unit ([+0x34] the armed id)
INTTOSTR = 0x00401664
FONT_COLOUR, FONT_TEXT = 0x004016AC, 0x004016B4
LIB_IMAGE = 0x004016F4
CREATE_RA_CA = 0x00402874               # thunk -> CreateRangedAttackCA(eax=ab, edx=shooter, ecx=target, [cover])
EXEC_CA = 0x0040259C                    # thunk -> TCombat.ExecuteCombatAction(eax=[map+0xE4], edx=CA)
DAMAGE_ICONS, SET_ACTION, HIT_BLOOD = 0x00407C30, 0x004236E0, 0x0040992C
EVALHEX = 0x00414754                    # TCAI.EvalHex, ret 0x20
VAR_CONTAINER, VAR_HSSET = 0x00469420, 0x0046E8D0
VAR_MAP, VAR_ENGINE, VAR_SEED = 0x0046E8D4, 0x0046E8CC, 0x0046DC08
VAR_AIMAP = 0x0046C064                  # the object EvalHex reads its level from ([+0x10])
L_W, L_H = 0x0C, 0x10
UNIT_HS = 0x220104
AB_DAM = 0x29                           # TRangedAttackAbility damage byte
SIGN, SIGN_DX = 1, 5
TEXT_DX, TEXT_DY = 0x10, 0xC
RING2_END = 19                          # HN 0..18
AI_HEXES = 37                           # HN 0..36: radius 3

SITES = {   # name: (va, vanilla bytes, function lo, hi)
    "M": (0x00427235, bytes.fromhex("e9b2030000"), 0x004271EC, 0x00427626),
    "S": (0x0040D734, bytes.fromhex("8b45fc80782417"), 0x0040D290, 0x0040F4B0),
    "L": (0x0040C609, bytes.fromhex("8b45e083783000"), 0x0040B2F8, 0x0040CB00),
    "I": (0x004175E3, bytes.fromhex("e913010000"), 0x004152A8, 0x00418170),
    "P": (0x00427F07, bytes.fromhex("8b45fc83781800"), 0x00427EE4, 0x004288A0),
}
M_NOPATH, M_DEFAULT = 0x0042730A, 0x004275EC
S_NEXT, L_NEXT, I_DONE, P_NEXT = 0x0040D73B, 0x0040C610, 0x004176FB, 0x00427F0E
A = dict(PINNED)


def c_arc(va):
    """MakeAbilPath; [ebp-4] = the ability id (word)."""
    return asm(f"""
        movsx eax, word ptr [ebp - 4]
        cmp  eax, {ID:#x}
        je   {M_NOPATH:#x}
        jmp  {M_DEFAULT:#x}
    """, va)


VALID = """
    v_valid:
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        movsx edx, cx
        sar  ecx, 16
        cmp  esi, edx
        jne  v_other
        cmp  edi, ecx
        je   v_no
    v_other:
        test esi, esi
        jle  v_no
        mov  eax, dword ptr [ebx + {CONTAINER}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call %(GETMAPLEVEL)#x
        test eax, eax
        je   v_no
        cmp  esi, dword ptr [eax + %(L_W)#x]
        jae  v_no
        cmp  edi, dword ptr [eax + %(L_H)#x]
        jae  v_no
        mov  edx, esi
        mov  ecx, edi
        call %(GETFIELD)#x
        test eax, eax
        je   v_no
        cmp  byte ptr [eax + 0x14], 0xf
        je   v_no
        mov  al, 1
        jmp  v_out
    v_no:
        xor  eax, eax
    v_out:
        pop  edi
        pop  esi
        ret
""" % {"GETMAPLEVEL": GETMAPLEVEL, "GETFIELD": GETFIELD, "L_W": L_W, "L_H": L_H}
VALID_DOC = """v_valid: EAX/EDX = a hex, ECX = the shooter's x | y << 16, EBX = the anchor -> AL = 1
    when the hex is on the level, past column 0, not Border terrain and not the shooter's."""


def c_scatter(va):
    """NextStrike's kind-7 case: [ebp-4] the TE ([+0x14] ability, +0x1C/+0x1E the shooter's hex,
    +0x20/+0x22 the aimed hex, words).  One synced Random(100) for 0x21."""
    src = f"""
        mov  eax, dword ptr [ebp - 4]
        cmp  dword ptr [eax + 0x14], {ID:#x}
        jne  s_out
        push ebx
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax]
        mov  edx, 100
        call {RANDOM:#x}
        xor  esi, esi
        sub  eax, {P_AIM}
        jl   s_have
        cmp  eax, {6 * P_RING1}
        jge  s_ring2
        cdq
        mov  ecx, {P_RING1}
        idiv ecx
        lea  esi, [eax + 1]
        jmp  s_have
    s_ring2:
        sub  eax, {6 * P_RING1}
        cdq
        mov  ecx, {P_RING2}
        idiv ecx
        lea  esi, [eax + 7]
    s_have:
        test esi, esi
        je   s_done
        sub  esp, 8
        mov  edi, esp
        push edi
        lea  eax, [edi + 4]
        push eax
        mov  ecx, esi
        mov  eax, dword ptr [ebp - 4]
        movzx edx, word ptr [eax + 0x22]
        movzx eax, word ptr [eax + 0x20]
        call {CENTERHN:#x}
        mov  eax, dword ptr [ebp - 4]
        movzx ecx, word ptr [eax + 0x1e]
        shl  ecx, 16
        mov  cx, word ptr [eax + 0x1c]
        mov  eax, dword ptr [edi]
        mov  edx, dword ptr [edi + 4]
        call v_valid
        test al, al
        je   s_pop
        mov  eax, dword ptr [ebp - 4]
        mov  edx, dword ptr [edi]
        mov  word ptr [eax + 0x20], dx
        mov  edx, dword ptr [edi + 4]
        mov  word ptr [eax + 0x22], dx
    s_pop:
        add  esp, 8
    s_done:
        pop  edi
        pop  esi
        pop  ebx
    s_out:
        mov  eax, dword ptr [ebp - 4]
        cmp  byte ptr [eax + 0x24], 0x17
        jmp  {S_NEXT:#x}
    {VALID}
    """
    assert P_AIM + 6 * P_RING1 + 12 * P_RING2 == 100
    return pic(src, va, "ebx", {"MAP": VAR_MAP, "CONTAINER": VAR_CONTAINER})


def c_splash(va):
    """Execute's landing: [ebp-4] the TE ([+0x10] the shooter), [ebp-0x20] the effect, [ebp-0x28] /
    [ebp-0x2C] the landing hex (x = -1: none).  Own scratch at EDI = ESP: +0 x, +4 y, +8 CA, +0xC the
    unit, +0x10 damage, +0x14 / +0x18 pixel, +0x1C the saved damage byte, +0x20 HN, +0x24 ability."""
    src = f"""
        mov  eax, dword ptr [ebp - 0x20]
        cmp  dword ptr [eax + 0x14], {ID:#x}
        jne  l_out
        cmp  dword ptr [ebp - 0x28], -1
        jle  l_out
        push ebx
        push esi
        push edi
        sub  esp, 0x28
        mov  edi, esp
        {{ANC}}
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        mov  esi, eax
        test esi, esi
        je   l_done
        mov  dword ptr [edi + 0x20], 1
    l_hex:
        push edi
        lea  eax, [edi + 4]
        push eax
        mov  ecx, dword ptr [edi + 0x20]
        mov  edx, dword ptr [ebp - 0x2c]
        mov  eax, dword ptr [ebp - 0x28]
        call {CENTERHN:#x}
        mov  edx, dword ptr [edi]
        cmp  edx, dword ptr [esi + {L_W:#x}]
        jae  l_skip
        mov  ecx, dword ptr [edi + 4]
        cmp  ecx, dword ptr [esi + {L_H:#x}]
        jae  l_skip
        mov  eax, esi
        call {GETFIELD:#x}
        test eax, eax
        je   l_skip
        mov  edx, {UNIT_HS:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   l_skip
        mov  eax, dword ptr [eax + 0x1c]
        test eax, eax
        je   l_skip
        mov  dword ptr [edi + 0xc], eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        je   l_skip
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax]
        mov  edx, 0xffffff
        call {RANDOM:#x}
        mov  edx, dword ptr [ebx + {{SEED}}]
        mov  dword ptr [edx], eax
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x80]
        mov  edx, {ID:#x}
        call {GETABILITY:#x}
        mov  dword ptr [edi + 0x24], eax
        movzx ecx, byte ptr [eax + {AB_DAM:#x}]
        mov  dword ptr [edi + 0x1c], ecx
        shr  ecx, 1
        mov  byte ptr [eax + {AB_DAM:#x}], cl
        push 0
        mov  ecx, dword ptr [edi + 0xc]
        mov  edx, dword ptr [ebp - 4]
        mov  edx, dword ptr [edx + 0x10]
        call {CREATE_RA_CA:#x}
        mov  dword ptr [edi + 8], eax
        mov  ecx, dword ptr [edi + 0x24]
        mov  edx, dword ptr [edi + 0x1c]
        mov  byte ptr [ecx + {AB_DAM:#x}], dl
        movzx eax, byte ptr [eax + 0x10]
        mov  dword ptr [edi + 0x10], eax
        lea  eax, [edi + 0x18]
        push eax
        mov  edx, dword ptr [edi + 4]
        mov  eax, dword ptr [edi]
        lea  ecx, [edi + 0x14]
        call {HXTOHP:#x}
        mov  eax, dword ptr [edi + 8]
        mov  cx, word ptr [eax + 0x13]
        not  ecx
        and  cx, word ptr [eax + 0x11]
        test cx, cx
        je   l_types
        push 0
        mov  edx, dword ptr [edi + 0x18]
        mov  eax, dword ptr [edi + 0x14]
        call {DAMAGE_ICONS:#x}
    l_types:
        mov  eax, dword ptr [edi + 8]
        mov  cx, word ptr [eax + 0x13]
        test cx, cx
        je   l_hurt
        push 1
        mov  edx, dword ptr [edi + 0x18]
        mov  eax, dword ptr [edi + 0x14]
        call {DAMAGE_ICONS:#x}
    l_hurt:
        cmp  dword ptr [edi + 0x10], 0
        jle  l_exec
        mov  eax, dword ptr [edi + 0xc]
        mov  eax, dword ptr [eax + 0x60]
        mov  dl, 4
        call {SET_ACTION:#x}
        mov  eax, dword ptr [edi + 0xc]
        mov  edx, dword ptr [edi + 0x10]
        call {HIT_BLOOD:#x}
    l_exec:
        mov  edx, dword ptr [edi + 8]
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0xe4]
        call {EXEC_CA:#x}
        mov  eax, dword ptr [edi + 8]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
    l_skip:
        inc  dword ptr [edi + 0x20]
        cmp  dword ptr [edi + 0x20], 7
        jne  l_hex
    l_done:
        add  esp, 0x28
        pop  edi
        pop  esi
        pop  ebx
    l_out:
        mov  eax, dword ptr [ebp - 0x20]
        cmp  dword ptr [eax + 0x30], 0
        jmp  {L_NEXT:#x}
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER, "HSSET": VAR_HSSET, "MAP": VAR_MAP,
                                "SEED": VAR_SEED})


def c_ai(va):
    """TCAI.CheckUnit's frame: [ebp-4] the AI, [ebp+8], [ebp+0x14] the shooter (TCU), [ebp-8] /
    [ebp-0xC] the aimed hex x / y, [ebp-0x5C] / [ebp-0x60] ability / spell id, [ebp-0x58] the score,
    [ebp-0x64] the value.  Own scratch at EDI = ESP: +0 the weighted sum, +4 HN u, +8 / +0xC u's hex,
    +0x10 u's weight, +0x14 k then the hex's value, +0x18 / +0x1C a neighbour's hex; ESI the level."""
    src = f"""
        cmp  dword ptr [ebp - 0x5c], {ID:#x}
        jne  {I_DONE:#x}
        push ebx
        push esi
        push edi
        sub  esp, 0x20
        mov  edi, esp
        {{ANC}}
        mov  eax, dword ptr [ebx + {{AIMAP}}]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        mov  esi, eax
        xor  eax, eax
        mov  dword ptr [edi], eax
        mov  dword ptr [edi + 4], eax
        test esi, esi
        je   a_done
    a_u:
        lea  eax, [edi + 8]
        push eax
        lea  eax, [edi + 0xc]
        push eax
        mov  ecx, dword ptr [edi + 4]
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [ebp - 8]
        call {CENTERHN:#x}
        mov  eax, dword ptr [edi + 8]
        cmp  eax, dword ptr [esi + {L_W:#x}]
        jae  a_next
        mov  eax, dword ptr [edi + 0xc]
        cmp  eax, dword ptr [esi + {L_H:#x}]
        jae  a_next
        mov  eax, dword ptr [edi + 8]
        mov  edx, dword ptr [edi + 0xc]
        call a_p
        add  eax, eax
        mov  dword ptr [edi + 0x10], eax
        mov  dword ptr [edi + 0x14], 1
    a_k:
        lea  eax, [edi + 0x18]
        push eax
        lea  eax, [edi + 0x1c]
        push eax
        mov  ecx, dword ptr [edi + 0x14]
        mov  edx, dword ptr [edi + 0xc]
        mov  eax, dword ptr [edi + 8]
        call {CENTERHN:#x}
        mov  eax, dword ptr [edi + 0x18]
        mov  edx, dword ptr [edi + 0x1c]
        call a_p
        add  dword ptr [edi + 0x10], eax
        inc  dword ptr [edi + 0x14]
        cmp  dword ptr [edi + 0x14], 7
        jne  a_k
        cmp  dword ptr [edi + 0x10], 0
        je   a_next
        mov  dword ptr [edi + 0x14], 0
        push dword ptr [ebp - 0x60]
        push dword ptr [edi + 8]
        push dword ptr [edi + 0xc]
        lea  eax, [edi + 0x14]
        push eax
        push 0
        push 1
        push dword ptr [ebp + 0x14]
        push dword ptr [ebp + 8]
        mov  ecx, dword ptr [ebp - 0x5c]
        xor  edx, edx
        mov  eax, dword ptr [ebp - 4]
        call {EVALHEX:#x}
        mov  eax, dword ptr [edi + 0x14]
        imul eax, dword ptr [edi + 0x10]
        add  dword ptr [edi], eax
    a_next:
        inc  dword ptr [edi + 4]
        cmp  dword ptr [edi + 4], {AI_HEXES}
        jne  a_u
    a_done:
        mov  eax, dword ptr [edi]
        cdq
        mov  ecx, 200
        idiv ecx
        mov  dword ptr [ebp - 0x64], eax
        mov  dword ptr [ebp - 0x58], 0
        add  esp, 0x20
        pop  edi
        pop  esi
        pop  ebx
        jmp  {I_DONE:#x}

    a_p:
        push edx
        mov  ecx, eax
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [ebp - 8]
        call {DHXTORAD:#x}
        mov  edx, eax
        mov  eax, {P_AIM}
        test edx, edx
        je   ap_out
        mov  eax, {P_RING1}
        cmp  edx, 1
        je   ap_out
        mov  eax, {P_RING2}
        cmp  edx, 2
        je   ap_out
        xor  eax, eax
    ap_out:
        ret
    """
    return pic(src, va, "ebx", {"AIMAP": VAR_AIMAP})


FONT = """
        mov  eax, dword ptr [ebx + {ENGINE}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x68]"""


def c_odds(va):
    """TRangedPathHS.Show after its try frame: [ebp-4] the preview ([+0x18] the move control: +0x24 /
    +0x28 the aimed hex, +0x34 the path), [ebp-8] / [ebp-0xC] the scroll, [ebp+8] the surface,
    [ebp-0x40] its string (freed by its finally).  Locals -0x10..-0x3C are not yet written by Show
    and serve as scratch: [ebp-0x10] the shooter (x | y << 16), [ebp-0x14] / [ebp-0x18] the aimed
    hex, [ebp-0x1C] the aimed hex's chance, [ebp-0x24] HN, [ebp-0x28] / [ebp-0x2C] the hex,
    [ebp-0x30] / [ebp-0x34] its pixel, [ebp-0x38] the hexes to label (bits 0..18)."""
    src = f"""
        push ebx
        push esi
        push edi
        mov  eax, dword ptr [ebp - 4]
        mov  esi, dword ptr [eax + 0x18]
        test esi, esi
        je   o_out
        mov  eax, dword ptr [esi + 0x34]
        test eax, eax
        je   o_out
        call {XYZ_COUNT:#x}
        test eax, eax
        jle  o_out
        mov  eax, esi
        call {GET_TCU:#x}
        test eax, eax
        je   o_out
        cmp  dword ptr [eax + 0x34], {ID:#x}
        jne  o_out
        mov  edi, eax
        {{ANC}}
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx eax, al
        mov  dword ptr [ebp - 0x10], eax
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        movsx eax, al
        shl  eax, 16
        mov  ax, word ptr [ebp - 0x10]
        mov  dword ptr [ebp - 0x10], eax
        mov  eax, dword ptr [esi + 0x24]
        mov  dword ptr [ebp - 0x14], eax
        mov  eax, dword ptr [esi + 0x28]
        mov  dword ptr [ebp - 0x18], eax
        mov  dword ptr [ebp - 0x1c], {P_AIM}
        mov  dword ptr [ebp - 0x38], 1
        mov  dword ptr [ebp - 0x24], 1
    o_scan:
        lea  eax, [ebp - 0x28]
        push eax
        lea  eax, [ebp - 0x2c]
        push eax
        mov  ecx, dword ptr [ebp - 0x24]
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebp - 0x14]
        call {CENTERHN:#x}
        mov  eax, dword ptr [ebp - 0x28]
        mov  edx, dword ptr [ebp - 0x2c]
        mov  ecx, dword ptr [ebp - 0x10]
        call v_valid
        test al, al
        je   o_bad
        mov  ecx, dword ptr [ebp - 0x24]
        mov  eax, 1
        shl  eax, cl
        or   dword ptr [ebp - 0x38], eax
        jmp  o_snext
    o_bad:
        mov  eax, {P_RING1}
        cmp  dword ptr [ebp - 0x24], 7
        jb   o_badadd
        mov  eax, {P_RING2}
    o_badadd:
        add  dword ptr [ebp - 0x1c], eax
    o_snext:
        inc  dword ptr [ebp - 0x24]
        cmp  dword ptr [ebp - 0x24], {RING2_END}
        jne  o_scan
        mov  dword ptr [ebp - 0x24], 0
    o_draw:
        mov  ecx, dword ptr [ebp - 0x24]
        mov  eax, dword ptr [ebp - 0x38]
        bt   eax, ecx
        jae  o_dnext
        lea  eax, [ebp - 0x28]
        push eax
        lea  eax, [ebp - 0x2c]
        push eax
        mov  ecx, dword ptr [ebp - 0x24]
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebp - 0x14]
        call {CENTERHN:#x}
        lea  eax, [ebp - 0x34]
        push eax
        lea  ecx, [ebp - 0x30]
        mov  edx, dword ptr [ebp - 0x2c]
        mov  eax, dword ptr [ebp - 0x28]
        call {HXTOHP:#x}
        push dword ptr [ebp + 8]
        mov  edx, {SIGN}
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0xc]
        call {LIB_IMAGE:#x}
        mov  ecx, dword ptr [ebp - 0x34]
        add  ecx, {SIGN_DX}
        sub  ecx, dword ptr [ebp - 0xc]
        mov  edx, dword ptr [ebp - 0x30]
        add  edx, {SIGN_DX}
        sub  edx, dword ptr [ebp - 8]
        mov  edi, dword ptr [eax]
        call dword ptr [edi + 0x84]
        {FONT.format(ENGINE="{ENGINE}")}
        xor  edx, edx
        call {FONT_COLOUR:#x}
        mov  eax, dword ptr [ebp - 0x1c]
        cmp  dword ptr [ebp - 0x24], 0
        je   o_val
        mov  eax, {P_RING1}
        cmp  dword ptr [ebp - 0x24], 7
        jb   o_val
        mov  eax, {P_RING2}
    o_val:
        lea  edx, [ebp - 0x40]
        call {INTTOSTR:#x}
        push dword ptr [ebp - 0x40]
        push dword ptr [ebp + 8]
        mov  ecx, dword ptr [ebp - 0x34]
        add  ecx, {TEXT_DY}
        sub  ecx, dword ptr [ebp - 0xc]
        mov  edx, dword ptr [ebp - 0x30]
        add  edx, {TEXT_DX}
        sub  edx, dword ptr [ebp - 8]
        {FONT.format(ENGINE="{ENGINE}")}
        call {FONT_TEXT:#x}
    o_dnext:
        inc  dword ptr [ebp - 0x24]
        cmp  dword ptr [ebp - 0x24], {RING2_END}
        jne  o_draw
    o_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  eax, dword ptr [ebp - 4]
        cmp  dword ptr [eax + 0x18], 0
        jmp  {P_NEXT:#x}
    {VALID}
    """
    return pic(src, va, "ebx", {"ENGINE": VAR_ENGINE, "CONTAINER": VAR_CONTAINER})


BUILDERS = [("cave_arc", c_arc), ("cave_scatter", c_scatter), ("cave_splash", c_splash),
            ("cave_ai", c_ai), ("cave_odds", c_odds)]


def layout():
    blobs = [(name, A[name], b(A[name])) for name, b in BUILDERS]
    ends = sorted((va, va + len(blob), name) for name, va, blob in blobs)
    for (a0, a1, an), (b0, _b1, bn) in zip(ends, ends[1:] + [(SLOT[1], 0, "slot end")]):
        assert a1 <= b0, "%s (%d B) runs into %s -- move the pins" % (an, a1 - a0, bn)
    return blobs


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
    d = open(P.TARGET, "rb").read()
    o = P.va2off(d, EVALHEX)
    assert d[o:o + 3] == b"\x55\x8b\xec", "EvalHex %08X is not a function start" % EVALHEX
    o = P.va2off(d, 0x00414D93)                  # EvalArea's own EvalHex call: 8 stack arguments
    assert d[o] == 0xE8 and 0x00414D98 + struct.unpack_from("<i", d, o + 1)[0] == EVALHEX
    o = P.va2off(d, 0x00414D00)
    assert d[o:o + 3] == b"\xc2\x20\x00", "EvalHex no longer ends ret 0x20"
    ref = d[P.va2off(d, ABILTYPES_REF):P.va2off(d, ABILTYPES_REF) + 6]
    if ref != bytes.fromhex("8a8040944600"):
        sys.exit("ABORT: AbilTypes is not at %08X -- apply build_abiltypes_relocate.py first" % ABILTYPES)
    callflames = d[P.va2off(d, ABILTYPES + 0x1F)]
    assert callflames == CATEGORY, "Call Flames' category is %d, not %d" % (callflames, CATEGORY)


def main():
    blobs = layout()
    self_checks(blobs)
    hooks = [(ABILTYPES + ID, b"\x00", bytes([CATEGORY])),
             (ABILTYPES_OLD + ID, b"\x00", bytes([CATEGORY]))]
    target = {"M": "cave_arc", "S": "cave_scatter", "L": "cave_splash", "I": "cave_ai", "P": "cave_odds"}
    interior = []
    for name, (va, van, flo, fhi) in SITES.items():
        hooks.append((va, van, jmp_to(va, A[target[name]], len(van))))
        interior.append((va, va + len(van), flo, fhi))
    run("build_thunderstrike_tc -- Thunderstrike 0x21 in manual combat (AoWTCPCK)", hooks, blobs,
        SLOT, interior)


if __name__ == "__main__":
    main()
