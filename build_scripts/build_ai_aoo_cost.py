#!/usr/bin/env python
r"""
build_ai_aoo_cost.py -- the manual-combat AI prices the free swings a move provokes by the swingers'
strength, their number and the mover's hit points.  AoWTCPCK.dpl (TCAI).  Owner's spec 2026-11-05,
ported from AoWx 1.37.405 (Inioch's build_ai_aoo_awareness.py with his patch_aoo_type5_fix_v1.py and
patch_aoo_hits_vcall_v1.py; read as RE only, never run here).  None of his caves, addresses or
constants is used; his boost for attacks on an adjacent enemy and his selector bias at 0x415551 are
not ported (EvalBattle state 1 calls CheckUnit once per enemy, 0x418EE0, and each call proposes its
own moves, so there is no single-target selection to bias).

THE FREE SWING (TCombatMoveTE, vanilla code with one Ziggurat gate)
    FindSwinger 0x4085F0 (nested in DefaultMove 0x408864) runs on the hex a mover is about to leave
    and on the hexes it passes (0x408E94, 0x408D69, 0x408CD0).  An enemy on one of the six neighbour
    hexes takes ONE strike (CreateStrikeCA cl=1, 0x4089F1) per move (its list at TE+0x24) when it is
    GetEnabled (VMT +0x60), not GetLocked (+0x64: stunned, webbed, frozen, entangled, turned,
    petrified -- build_stonegaze.py), has melee damage types, is on the other side, its HS is idle
    ([HS+0x24] = 0), is not the move's target (TE+0x28, set by melee and touch moves only) and stands
    at the mover's altitude (Flying 1 through VMT +0xA8, which build_wotw_field_tc.py's G1 answers
    for a grounded flyer).  Ziggurat: a Panicked (0x6C) unit never swings (build_panic_nomelee.py's
    freeswing gate, 0x408749).  Nothing else in Ziggurat changes who swings or who is swung at:
    FindSwinger's only live change is that gate; Skirmisher leaves free swings alone; Razor Plate,
    Mirror Image and Lucky change what a swing does, not whether it happens.  TCMeleeMoveTE and
    TCAbTouchMoveTE inherit DefaultMove (VMT +0x6C = 0x408864), so walking melee and touch provoke too.

WHICH MOVES LEAVE THE HEX (TaiMoveType, RTTI 0x4119A8; phase 5's table 0x41A4E8)
    0 aiMove, 5 aiMoveRanged  0x41A500  walk from the unit's hex toward (+0x1C, +0x1E)
    1 aiTouch                 0x41ABD0  walk the path to the target's hex, touch at its end
    2 aiMelee                 0x41A9EA  walk the path to the target's hex, melee at its end
    3 aiRanged                0x41AE24  AbRangedTC 0x423860 from where it stands: never moves
    4 aiFake                  deleted in phase 4 (0x41A34C); 6 and 7 are dropped (> 5 -> 0x41AEF1)
    So types 0 and 5 leave the hex when the destination is not the unit's own hex, 1 and 2 when the
    target is two or more hexes away.  Inioch's version treated 3 as a move and 5 as fire-in-place.

VANILLA ALREADY PRICES AoO -- in part
    TCAI.MakeTerrainPath 0x413BD0 with AoO on (arg [ebp+0x10]: CheckUnit's melee arm 0x4153BE, spell
    arm 0x416788, ranged arm 0x4179C6; phase 5's three calls pass 0) walks the path (index 0 = the
    destination, the last = the mover's hex) and, for the mover's hex when its first step is empty,
    every hex passed and an empty destination, subtracts 10 x tcDVtoDEV(TARGET = mover,
    ourDV = StrikeDV(enemy -> mover), 0) (0x413E33..0x413E65) per neighbouring enemy of the other
    side with melee damage, not locked, at the mover's altitude, other than CheckUnit's target, into
    CheckUnit's [ebp-0x54].  CheckUnit adds that to the melee score (0x415547: aiMelee and the
    melee arm's aiMove approach), to the spell and ranged walks (0x416B6E, 0x416C80, 0x417E2D,
    0x417F3F: aiMoveRanged) and to aiFake.  The touch arm adds it at 0x416EFE and overwrites the sum
    before any read (0x416F49 / 0x416F77), so aiTouch and the touch approach carry none; phase 4's
    hero regroup (0x41A138) and flee moves (0x41A317) are built without it.  Vanilla's term ignores
    Panic and the mover's HP, and counts an enemy at every path hex it touches although it swings
    once.  (Inioch's note that vanilla models no AoO is wrong for these binaries.)

THE CHANGE -- three hooks, four caves in the zone 0x440000..0x4407FF (PIC: rel32 only, no data)
    A  0x413D42  MakeTerrainPath, entry of the six-neighbour loop, `mov [ebp-0x18],1` (7 B) ->
                 cave_origin.  On the mover's own hex ([ebp-0x24] is its HS: vanilla's condition,
                 the first step is empty) the loop is skipped and
                     [ebp+0x1C] -= min(AOO_WEIGHT x price(mover), CAP_DEV)
                 at vanilla's own weight 10.  Every other hex goes on to vanilla's loop.
    B  0x413DB8  the loop's per-neighbour body, `mov eax,[ebp-0x24] / mov eax,[eax+0x1C]` (6 B) ->
                 cave_mtp: a neighbour standing next to the mover (A prices it once, as the game
                 swings it once) or Panicked is skipped (-> 0x413E6E); others go on to 0x413DBE.
    C  0x41A3C0  phase 4, after the type-4 purge and the group bonuses, before the sort,
                 `mov eax,[ebp-4] / mov eax,[eax+0x14]` (6 B) -> cave_pass: the moves no AoO-carrying
                 arm made -- aiTouch two or more hexes away; aiMove with an ability id (the touch
                 arm's approach, 0x417368) or without a target (phase 4's regroup) that leaves its
                 hex -- lose min(PRICE_SCORE x price(mover), PCAP).  PRICE_SCORE = 10 x 100: vanilla's
                 weight at the score an ordinary unit's melee move gives a DEV (MultDEV(DEV, 100, 1),
                 0x415748).  Only scores inside vanilla's group-bonus window (-100M, 100M)
                 (0x41A371 / 0x41A37D) are touched, so flee moves keep their 110M.  One price per mover.
    price (aoo_price), EAX = mover, EDX = TCAI -> EAX:
        D     = sum of StrikeDV(enemy -> mover) (AoWEPACK 0x557664B0: one strike's expected damage
                x 100, capped at the mover's HP; Monster Slaying is in it) over the enemies on the six
                hexes round the mover that would swing (above);
        Dh    = min(D, 100 x HPcur) x HPmax / HPcur   (GetHitPoints +0x88, GetHits +0x84: vcalls,
                never fields -- TTacticalCombatUnit is 0x6C bytes);
        price = max(0, tcDVtoDEV(TCAI, Dh, 0, TARGET = SELF = mover))
              = GetTargetStrength(mover) x (2 hero, 4 leader) x Dh / 100.
        A mover that is not enabled, or that no one would swing at, pays nothing.  The price rises
        with each swinger's strike against this mover, with their number, and as the mover's HP
        falls; where the swings would kill it, it is value x factor x HPmax, the DEV the melee arm
        gives the kill of an equal target.
    The hook bytes and every anchor are the vanilla root copy's (checked 2026-11-05); no .reloc
    entry covers them or the zone, and no jump lands inside a hook (both EvalBattle jump tables
    included).

DOUBLE COUNTING
    Each enemy next to the mover is priced once: by A for the arms that carry vanilla's term, by C
    for the moves that carry none.  B takes the same enemies out of vanilla's term on every other
    hex of the path, the destination included.  C never takes aiMelee, aiMoveRanged or the melee
    arm's aiMove (no ability id, a target), which are the moves A reaches.  Enemies not next to the
    mover stay vanilla's: 10 x their swing on each path hex they touch, Panicked ones excepted.

WITH build_ai_ranged_walkvalue.py
    Its walk scores pct x (X + [ebp-0x54]) (H6) against shoot-now pct x DEV_cur (H5).  [ebp-0x54]
    is now A + B, so the walk pays its swings inside the same pct as the shot it is weighed against.
    A wounded archer in contact keeps shooting more often; a walk away from a Panicked or locked
    enemy is no longer charged.

RNG: none.  No draw is added or removed (StrikeDV, tcDVtoDEV and the getters draw nothing).

COUPLINGS (forward hazards)
    build_panic_nomelee.py  the Panicked test copies its freeswing gate.  Undo this script before
                            undoing that one, or set PANIC_NO_SWING = False and re-apply; --apply
                            refuses when the gate and PANIC_NO_SWING disagree.
    build_ai_ram_breach.py  hooks tcDVtoDEV at 0x413673.  price() passes the AI's own mover as
                            TARGET, which its side test (GetSide != [cai+4]) leaves alone.
    build_wotw_field_tc.py  its VMT +0xA8 cell answers the altitude test; it also owns 0x414337 in
                            MakeTerrainPath (disjoint bytes).  Either can be undone alone.
    build_hero_courage.py   retunes the SELF-side factors (imm8 0x41371B / 0x41373E) and hero melee
                            pct (0x41572C).  price() uses the TARGET side (imm8 0x4136A8 / 0x4136CB),
                            as vanilla's AoO term does, so neither changes it; none of those bytes is
                            anchored here.
    build_ai_strike_weight.py  no byte in common; its zone starts at 0x440800, where this one ends.
                            Its melee DEV (0x415535) is the score A's price is added to at 0x415547.

OVERFLOW
    tcDVtoDEV raises EIntOverflow past 2^31 (`jno` -> 0x401028).  price() passes ourDV = Dh <=
    100 x HPmax, the bound vanilla's own call at 0x413E53 has (StrikeDV <= 100 x HPcur).  The caves'
    own products saturate (`jo`) at CAP_DEV / PCAP; C keeps every score above -2 x 10^8.

UNPROVEN
    Strike-time effects are not in StrikeDV, so a swing at a Razor Plate or Mirror Image mover is
    priced in full.  The extra enemy pass in every AoO-carrying MakeTerrainPath call is not timed.

Proved: --emulate (the four caves rebased to 0xEC0000: every branch, the score and accumulator
arithmetic, callee-saved registers and the stack; then --apply, re-apply and --undo in memory on
the live file, the undo byte-identical); the dry run on the live file.

USAGE
    python build_scripts/build_ai_aoo_cost.py            verify / dry run
    python build_scripts/build_ai_aoo_cost.py --dis      + disassemble the caves
    python build_scripts/build_ai_aoo_cost.py --emulate  run every cave under unicorn
    python build_scripts/build_ai_aoo_cost.py --apply    write (re-tunes the caves in place)
    python build_scripts/build_ai_aoo_cost.py --undo     restore the three hooks, zero the zone
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, x86
from aowepack_patch import write_atomic

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TARGET = os.path.join(GAME, "AoWTCPCK.dpl")
FEATURE = "aiaoocost"
BACKUP_DIR = os.path.join(GAME, "backups")
IMAGE_BASE = 0x00400000

# ---- tunables -----------------------------------------------------------------------------------
AOO_WEIGHT = 10            # vanilla's per-swing weight (0x413E58 `imul eax,eax,0xA`)
SCORE_PCT = 100            # DEV -> move score, as an ordinary unit's melee move (MultDEV(DEV, 100, 1))
PRICE_SCORE = AOO_WEIGHT * SCORE_PCT
CAP_DEV = 10000000         # A: most a single path's origin swings may subtract from [ebp-0x54]
PCAP = 100000000           # C: most a move's score may lose (the width of vanilla's window)
PANIC_NO_SWING = True      # build_panic_nomelee.py's freeswing gate is installed

# ---- engine facts -------------------------------------------------------------------------------
PANICKED = 0x6C
WIN_LO, WIN_HI = -100000000, 100000000          # vanilla's group-bonus window (0x41A371 / 0x41A37D)
DHX = 0x004022A4          # HSEngine.dHXtoRad (eax x1, edx y1, ecx x2, [esp] y2; pops it)
GETSIDE = 0x0040252C      # AoWE.TCombatObject.GetSide (eax) -> al
MELEEDT = 0x004027E4      # AoWE.MeleeDamageTypes (eax) -> ax
STRIKEDV = 0x004027EC     # AoWE.StrikeDV (eax attacker, edx defender) -> eax
TCDVTODEV = 0x00413664    # TCAI.tcDVtoDEV (eax cai, edx ourDV, ecx theirDV, [ebp+8] TARGET, [ebp+0xC] SELF)

# hooks: name -> (va, vanilla bytes, resume / exits)
HOOK_A, HOOK_A_ORIG = 0x00413D42, bytes.fromhex("c745e801000000")      # mov [ebp-0x18],1
A_LOOP, A_SKIP = 0x00413D49, 0x00413E7B                                  # loop body / after the loop
HOOK_B, HOOK_B_ORIG = 0x00413DB8, bytes.fromhex("8b45dc8b401c")          # mov eax,[ebp-0x24]; mov eax,[eax+0x1c]
B_KEEP, B_SKIP = 0x00413DBE, 0x00413E6E                                  # cmp eax,[ebp+0x14] / next direction
HOOK_C, HOOK_C_ORIG = 0x0041A3C0, bytes.fromhex("8b45fc8b4014")          # mov eax,[ebp-4]; mov eax,[eax+0x14]
C_RESUME = 0x0041A3C6                                                    # mov eax,[eax+8] (the sort)
FN_MTP = (0x00413BD0, 0x00414418)       # TCAI.MakeTerrainPath
FN_EVAL = (0x00418170, 0x0041B270)      # TCAI.EvalBattle
EVAL_TABLES = (0x004181DB, 0x0041A4E8)  # its two inline jump tables (6 entries each)

# read-only anchors: vanilla bytes the caves rely on (none of them is another script's)
ANCHORS = [
    (0x00413D3A, "85c00f8539010000", "origin test: path[i-1] empty -> fall into the loop"),
    (0x00413DAE, "837ddc000f84b6000000", "neighbour HS nil -> next direction"),
    (0x00413DBE, "3b45140f84a7000000", "B_KEEP: cmp eax,[ebp+0x14] (CheckUnit's target)"),
    (0x00413E6E, "ff45e8837de8070f85cefeffff", "B_SKIP: inc [ebp-0x18], 7 directions"),
    (0x00413E7B, "8b45f48b008b4008", "A_SKIP: after the loop"),
    (0x0041A3B0, "fc8b40148b40083b45f80f8f7bffffff", "the group-bonus loop's back edge"),
    (0x0041A3C6, "8b400883e8017105", "C_RESUME: the sort's count"),
    (0x00413664, "558bec83c4ec894df48955f88945fc", "tcDVtoDEV prologue (ram breach hooks 0x413673)"),
    (DHX, "ff2510e04600", "thunk HSEngine.dHXtoRad"),
    (GETSIDE, "ff25d8e74600", "thunk AoWE.TCombatObject.GetSide"),
    (MELEEDT, "ff257ce64600", "thunk AoWE.MeleeDamageTypes"),
    (STRIKEDV, "ff2578e64600", "thunk AoWE.StrikeDV"),
]
PANIC_SITE, PANIC_VAN, PANIC_CAVE = 0x00408749, bytes.fromhex("ba01000000"), 0x00438380

ZONE = (0x00440000, 0x00440800)          # exclusive to this script
SLOTS = {"cave_origin": 0x00440000, "cave_mtp": 0x00440040,
         "cave_pass": 0x00440100, "aoo_price": 0x00440200}
SLOT_END = {"cave_origin": 0x00440040, "cave_mtp": 0x00440100,
            "cave_pass": 0x00440200, "aoo_price": 0x00440400}

AOW_PROCS = ("AoW", "AoWz", "AoWCompat", "AoWzCompat", "AoWDevEd", "AoWzEd", "AoWEd", "AoWSetup")
ks = Ks(KS_ARCH_X86, KS_MODE_32)


def asm(src, va):
    return bytes(ks.asm(src, va)[0])


# ---- caves --------------------------------------------------------------------------------------
def cave_origin(va):
    """A: from 0x413D42.  [ebp-0x24] = HS on path[i] (non-nil only on the mover's own hex)."""
    return asm(f"""
        cmp  dword ptr [ebp-0x24], 0
        jne  o_origin
        mov  dword ptr [ebp-0x18], 1
        jmp  {A_LOOP:#x}
    o_origin:
        mov  eax, dword ptr [ebp+0x18]
        mov  edx, dword ptr [ebp-4]
        call {SLOTS['aoo_price']:#x}
        imul eax, eax, {AOO_WEIGHT}
        jo   o_cap
        cmp  eax, {CAP_DEV}
        jle  o_sub
    o_cap:
        mov  eax, {CAP_DEV}
    o_sub:
        mov  edx, dword ptr [ebp+0x1c]
        sub  dword ptr [edx], eax
        jmp  {A_SKIP:#x}
    """, va)


def cave_mtp(va):
    """B: from 0x413DB8.  [ebp-0x24] = the neighbour's HS, [ebp+0x18] = the mover."""
    return asm(f"""
        push ebx
        push esi
        push edi
        mov  esi, dword ptr [ebp-0x24]
        {"" if not PANIC_NO_SWING else f'''mov  eax, dword ptr [esi+0x1c]
        test eax, eax
        je   m_keep
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0xa8]
        test al, al
        jne  m_skip'''}
        mov  eax, dword ptr [ebp+0x18]
        mov  edi, dword ptr [eax+0x60]
        test edi, edi
        je   m_keep
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x78]
        movsx eax, al
        push eax
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x74]
        movsx ebx, al
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x78]
        movsx eax, al
        push eax
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x74]
        movsx eax, al
        pop  edx
        mov  ecx, ebx
        call {DHX:#x}
        cmp  eax, 1
        jle  m_skip
    m_keep:
        pop  edi
        pop  esi
        pop  ebx
        mov  eax, dword ptr [ebp-0x24]
        mov  eax, dword ptr [eax+0x1c]
        jmp  {B_KEEP:#x}
    m_skip:
        pop  edi
        pop  esi
        pop  ebx
        jmp  {B_SKIP:#x}
    """, va)


def cave_pass(va):
    """C: from 0x41A3C0.  [ebp-4] = TCAI; [cai+0x14] the TaiMove list."""
    return asm(f"""
        push ebx
        push esi
        push edi
        sub  esp, 0x10
        xor  eax, eax
        mov  dword ptr [esp], eax
        mov  dword ptr [esp+4], eax
        mov  dword ptr [esp+8], eax
    p_next:
        mov  eax, dword ptr [ebp-4]
        mov  eax, dword ptr [eax+0x14]
        mov  ecx, dword ptr [esp]
        cmp  ecx, dword ptr [eax+8]
        jge  p_done
        inc  dword ptr [esp]
        mov  eax, dword ptr [eax+4]
        mov  edi, dword ptr [eax+ecx*4]
        test edi, edi
        je   p_next
        mov  eax, dword ptr [edi+0xc]
        cmp  eax, {WIN_LO}
        jle  p_next
        cmp  eax, {WIN_HI}
        jge  p_next
        movzx eax, byte ptr [edi+4]
        mov  ebx, 2
        cmp  eax, 1
        je   p_class
        test eax, eax
        jne  p_next
        mov  ebx, 1
        cmp  dword ptr [edi+0x18], 0
        je   p_class
        cmp  word ptr [edi+6], 0
        je   p_next
    p_class:
        mov  esi, dword ptr [edi+0x14]
        test esi, esi
        je   p_next
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x74]
        movsx eax, al
        mov  dword ptr [esp+0xc], eax
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x78]
        movsx edx, al
        movzx ecx, word ptr [edi+0x1e]
        push ecx
        movzx ecx, word ptr [edi+0x1c]
        mov  eax, dword ptr [esp+0x10]
        call {DHX:#x}
        cmp  eax, ebx
        jl   p_next
        mov  eax, dword ptr [esi+0x1c]
        test eax, eax
        je   p_next
        cmp  eax, dword ptr [esp+4]
        je   p_have
        mov  dword ptr [esp+4], eax
        mov  edx, dword ptr [ebp-4]
        call {SLOTS['aoo_price']:#x}
        imul eax, eax, {PRICE_SCORE}
        jo   p_cap
        cmp  eax, {PCAP}
        jle  p_store
    p_cap:
        mov  eax, {PCAP}
    p_store:
        mov  dword ptr [esp+8], eax
    p_have:
        mov  eax, dword ptr [esp+8]
        test eax, eax
        jle  p_next
        sub  dword ptr [edi+0xc], eax
        jmp  p_next
    p_done:
        add  esp, 0x10
        pop  edi
        pop  esi
        pop  ebx
        mov  eax, dword ptr [ebp-4]
        mov  eax, dword ptr [eax+0x14]
        jmp  {C_RESUME:#x}
    """, va)


def aoo_price(va):
    """EAX = mover (TTacticalCombatUnit), EDX = TCAI -> EAX = the price in DEV (>= 0).
    Keeps EBX/ESI/EDI/EBP.  Frame: [esp] mover, +4 cai, +8 ox, +0xC oy, +0x10 D, +0x14 j,
    +0x18 the mover's side, +0x19 its altitude."""
    return asm(f"""
        push ebx
        push esi
        push edi
        sub  esp, 0x1c
        mov  dword ptr [esp], eax
        mov  dword ptr [esp+4], edx
        xor  ecx, ecx
        mov  dword ptr [esp+0x10], ecx
        mov  dword ptr [esp+0x14], ecx
        test eax, eax
        je   a_zero
        mov  edi, dword ptr [eax+0x60]
        test edi, edi
        je   a_zero
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x60]
        test al, al
        je   a_zero
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x74]
        movsx eax, al
        mov  dword ptr [esp+8], eax
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x78]
        movsx eax, al
        mov  dword ptr [esp+0xc], eax
        mov  eax, dword ptr [esp]
        call {GETSIDE:#x}
        mov  byte ptr [esp+0x18], al
        mov  eax, dword ptr [esp]
        mov  edx, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0xa8]
        mov  byte ptr [esp+0x19], al
    a_next:
        mov  eax, dword ptr [esp+4]
        mov  eax, dword ptr [eax+0x10]
        mov  ecx, dword ptr [esp+0x14]
        cmp  ecx, dword ptr [eax+8]
        jge  a_sum
        inc  dword ptr [esp+0x14]
        mov  eax, dword ptr [eax+4]
        mov  esi, dword ptr [eax+ecx*4]
        test esi, esi
        je   a_next
        mov  edi, dword ptr [esi+0x60]
        test edi, edi
        je   a_next
        cmp  byte ptr [edi+0x24], 0
        jne  a_next
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x78]
        movsx eax, al
        push eax
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x74]
        movsx ecx, al
        mov  edx, dword ptr [esp+0x10]
        mov  eax, dword ptr [esp+0xc]
        call {DHX:#x}
        cmp  eax, 1
        jne  a_next
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x60]
        test al, al
        je   a_next
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x64]
        test al, al
        jne  a_next
        mov  eax, esi
        call {MELEEDT:#x}
        test ax, ax
        je   a_next
        mov  eax, esi
        call {GETSIDE:#x}
        cmp  al, byte ptr [esp+0x18]
        je   a_next
        {"" if not PANIC_NO_SWING else f'''mov  eax, esi
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0xa8]
        test al, al
        jne  a_next'''}
        mov  eax, esi
        mov  edx, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx+0xa8]
        cmp  al, byte ptr [esp+0x19]
        jne  a_next
        mov  eax, esi
        mov  edx, dword ptr [esp]
        call {STRIKEDV:#x}
        test eax, eax
        jle  a_next
        add  dword ptr [esp+0x10], eax
        jmp  a_next
    a_sum:
        cmp  dword ptr [esp+0x10], 0
        jle  a_zero
        mov  eax, dword ptr [esp]
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x88]
        movsx ebx, al
        test ebx, ebx
        jle  a_zero
        mov  eax, dword ptr [esp]
        mov  edx, dword ptr [eax]
        call dword ptr [edx+0x84]
        movsx ecx, al
        cmp  ecx, ebx
        jge  a_hp
        mov  ecx, ebx
    a_hp:
        imul eax, ebx, 100
        cmp  dword ptr [esp+0x10], eax
        jle  a_cap
        mov  dword ptr [esp+0x10], eax
    a_cap:
        mov  eax, dword ptr [esp+0x10]
        imul ecx
        idiv ebx
        mov  edx, eax
        xor  ecx, ecx
        mov  eax, dword ptr [esp]
        push eax
        push eax
        mov  eax, dword ptr [esp+0xc]
        call {TCDVTODEV:#x}
        test eax, eax
        jg   a_out
    a_zero:
        xor  eax, eax
    a_out:
        add  esp, 0x1c
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


BUILDERS = {"cave_origin": cave_origin, "cave_mtp": cave_mtp,
            "cave_pass": cave_pass, "aoo_price": aoo_price}


def jmp_to(src, dst, length):
    return b"\xE9" + struct.pack("<i", dst - (src + 5)) + b"\x90" * (length - 5)


HOOKS = [("A origin", HOOK_A, HOOK_A_ORIG, SLOTS["cave_origin"]),
         ("B neighbour", HOOK_B, HOOK_B_ORIG, SLOTS["cave_mtp"]),
         ("C phase 4", HOOK_C, HOOK_C_ORIG, SLOTS["cave_pass"])]


def caves():
    """[(name, va, blob)], each checked: fits its slot, disassembles end to end, PIC."""
    out = []
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    for name, va in SLOTS.items():
        blob = BUILDERS[name](va)
        if va + len(blob) > SLOT_END[name]:
            sys.exit("ABORT: %s (%d B) overflows its slot %08X..%08X" % (name, len(blob), va, SLOT_END[name]))
        n = 0
        for ins in md.disasm(blob, va):
            n += ins.size
            for op in ins.operands:
                if op.type == x86.X86_OP_MEM and op.mem.base == 0 and op.mem.index == 0:
                    sys.exit("ABORT: %s not PIC at %08X: %s %s" % (name, ins.address, ins.mnemonic, ins.op_str))
        if n != len(blob):
            sys.exit("ABORT: %s does not disassemble end to end" % name)
        out.append((name, va, blob))
    return out


def zone_image(cs):
    img = bytearray(ZONE[1] - ZONE[0])
    for _n, va, blob in cs:
        img[va - ZONE[0]:va - ZONE[0] + len(blob)] = blob
    return bytes(img)


# ---- PE helpers ---------------------------------------------------------------------------------
def sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    return e, [struct.unpack_from("<IIII", d, e + 24 + opt + 40 * i + 8) for i in range(nsec)]


def va2off(d, va):
    rva = va - IMAGE_BASE
    for vsize, vaddr, rsize, raw in sections(d)[1]:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raw + (rva - vaddr)
    sys.exit("ABORT: VA %08X is in no section" % va)


def rd(d, va, n):
    o = va2off(d, va)
    return bytes(d[o:o + n])


def relocs_in(d, lo, hi):
    e = sections(d)[0]
    rva, size = struct.unpack_from("<II", d, e + 24 + 136)
    off = va2off(d, IMAGE_BASE + rva)
    end, hits = off + size, []
    while off < end:
        page, blk = struct.unpack_from("<II", d, off)
        if blk < 8:
            break
        for k in range((blk - 8) // 2):
            ent = struct.unpack_from("<H", d, off + 8 + 2 * k)[0]
            va = IMAGE_BASE + page + (ent & 0xFFF)
            if ent >> 12 and va < hi and va + 4 > lo:
                hits.append(va)
        off += blk
    return hits


def rel32_into(d, lo, hi):
    """Any E8/E9 rel32 in the code section landing strictly inside (lo, hi)."""
    hits = []
    _e, secs = sections(d)
    vsize, vaddr, rsize, raw = secs[0]
    for i in range(raw, raw + min(vsize, rsize) - 5):
        if d[i] in (0xE8, 0xE9):
            src = IMAGE_BASE + vaddr + (i - raw)
            t = src + 5 + struct.unpack_from("<i", d, i + 1)[0]
            if lo < t < hi:
                hits.append(src)
    return hits


def short_into(d, lo, hi, fn_lo, fn_hi):
    """Relative branches inside [fn_lo, fn_hi) whose target is strictly inside (lo, hi)."""
    o = va2off(d, fn_lo)
    bad = []
    for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(bytes(d[o:o + fn_hi - fn_lo]), fn_lo):
        if lo <= ins.address < hi:
            continue
        if ins.mnemonic.startswith("j") or ins.mnemonic == "call":
            try:
                t = int(ins.op_str, 16)
            except ValueError:
                continue
            if lo < t < hi:
                bad.append(ins.address)
    return bad


def kill_aow():
    if os.environ.get("AOW_GAME_DIR"):
        return
    for n in AOW_PROCS:
        if subprocess.run(["taskkill", "/F", "/IM", n + ".exe"],
                          capture_output=True, text=True).returncode == 0:
            print("  killed running %s.exe" % n)


# ---- state --------------------------------------------------------------------------------------
def checks(d):
    """Anchors, .reloc, interior jumps.  Aborts on anything unexpected."""
    for va, hx, why in ANCHORS:
        if rd(d, va, len(hx) // 2) != bytes.fromhex(hx):
            sys.exit("ABORT: %08X is not %s (%s)" % (va, hx, why))
    for name, va, van, _cave in HOOKS:
        if relocs_in(d, va, va + len(van)):
            sys.exit("ABORT: a .reloc entry covers hook %s at %08X" % (name, va))
    if relocs_in(d, ZONE[0], ZONE[1]):
        sys.exit("ABORT: a .reloc entry covers the zone")
    inner = []
    for name, va, van, _cave in HOOKS:
        fn = FN_MTP if va < FN_MTP[1] else FN_EVAL
        inner += rel32_into(d, va, va + len(van)) + short_into(d, va, va + len(van), *fn)
    for t in EVAL_TABLES:
        for k in range(6):
            tgt = struct.unpack_from("<I", d, va2off(d, t + 4 * k))[0]
            if any(va < tgt < va + len(van) for _n, va, van, _c in HOOKS):
                inner.append(t + 4 * k)
    if inner:
        sys.exit("ABORT: jumps into a hook's interior: %s" % ", ".join("%08X" % v for v in inner))


def panic_gate(d):
    b = rd(d, PANIC_SITE, 5)
    if b == PANIC_VAN:
        return False
    if b[0] == 0xE9 and PANIC_SITE + 5 + struct.unpack_from("<i", b, 1)[0] == PANIC_CAVE:
        return True
    sys.exit("ABORT: %08X (build_panic_nomelee.py freeswing) holds %s" % (PANIC_SITE, b.hex(" ")))


def state(d, img):
    """({hook: 'vanilla'|'ours'}, zone: 'zero'|'ours'|'stale'|'foreign')."""
    hs = {}
    for name, va, van, cave in HOOKS:
        cur = rd(d, va, len(van))
        if cur == van:
            hs[name] = "vanilla"
        elif cur == jmp_to(va, cave, len(van)):
            hs[name] = "ours"
        else:
            sys.exit("ABORT: hook %s at %08X holds %s -- neither vanilla nor ours" % (name, va, cur.hex(" ")))
    z = rd(d, ZONE[0], ZONE[1] - ZONE[0])
    if not any(z):
        zs = "zero"
    elif z == img:
        zs = "ours"
    elif any(v == "ours" for v in hs.values()):
        zs = "stale"            # our hooks with older caves: a re-tune
    else:
        zs = "foreign"
    return hs, zs


def write_runs(runs):
    d = bytearray(open(TARGET, "rb").read())
    for va, blob in runs:
        o = va2off(d, va)
        d[o:o + len(blob)] = blob
    write_atomic(TARGET, d)


# ---- emulation ----------------------------------------------------------------------------------
def emulate(cs):
    """Run the four caves under unicorn with the module rebased to 0xEC0000.  The five callees
    (dHXtoRad, GetSide, MeleeDamageTypes, StrikeDV, tcDVtoDEV) and the object getters are stubs
    that read fields of fake objects; distances are max(|dx|, |dy|)."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as R
    BASE = 0x00EC0000
    rb = lambda va: va - IMAGE_BASE + BASE
    HEAP, STUBS, STACK, REC = 0x20000000, 0x21000000, 0x30000000, 0x22000000
    blobs = {n: (va, b) for n, va, b in cs}
    stub_src = {
        "en": "mov al, byte ptr [eax+0x100]\nret",
        "lock": "mov al, byte ptr [eax+0x101]\nret",
        "max": "mov al, byte ptr [eax+0x102]\nret",
        "cur": "mov al, byte ptr [eax+0x103]\nret",
        "abil": "cmp edx, 1\njne s1\nmov al, byte ptr [eax+0x105]\nret\ns1:\ncmp edx, 0x6c\njne s2\n"
                "mov al, byte ptr [eax+0x108]\nret\ns2:\nxor eax, eax\nret",
        "val": "mov eax, dword ptr [eax+0x10c]\nret",
        "x": "mov al, byte ptr [eax+0x100]\nret",
        "y": "mov al, byte ptr [eax+0x101]\nret",
        "side": "mov al, byte ptr [eax+0x104]\nret",
        "mdt": "mov ax, word ptr [eax+0x106]\nret",
        "sdv": f"inc dword ptr [{REC:#x}]\nmov eax, dword ptr [eax+0x114]\nret",
        "dhx": f"""inc dword ptr [{REC + 4:#x}]
                   sub eax, ecx
                   jns d1
                   neg eax
               d1: mov ecx, dword ptr [esp+4]
                   sub edx, ecx
                   jns d2
                   neg edx
               d2: cmp eax, edx
                   jge d3
                   mov eax, edx
               d3: mov ecx, 0x5a5a5a5a
                   mov edx, 0x5a5a5a5a
                   ret 4""",
        "tcdv": f"""inc dword ptr [{REC + 8:#x}]
                    mov dword ptr [{REC + 0xc:#x}], edx
                    mov dword ptr [{REC + 0x10:#x}], ecx
                    push ebx
                    push esi
                    mov esi, ecx
                    mov ebx, dword ptr [esp+0xc]
                    mov dword ptr [{REC + 0x14:#x}], ebx
                    mov eax, dword ptr [ebx+0x10c]
                    imul eax, dword ptr [ebx+0x110]
                    imul eax, edx
                    mov ebx, dword ptr [esp+0x10]
                    mov dword ptr [{REC + 0x18:#x}], ebx
                    mov ecx, dword ptr [ebx+0x10c]
                    imul ecx, dword ptr [ebx+0x110]
                    imul ecx, esi
                    sub eax, ecx
                    cdq
                    mov ecx, 100
                    idiv ecx
                    pop esi
                    pop ebx
                    ret 8""",
    }
    THUNKS = {DHX: "dhx", GETSIDE: "side", MELEEDT: "mdt", STRIKEDV: "sdv", TCDVTODEV: "tcdv"}

    class World:
        def __init__(self):
            self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
            for base, size in ((BASE, 0x90000), (HEAP, 0x40000), (STUBS, 0x10000),
                               (STACK - 0x10000, 0x10000), (REC, 0x1000)):
                self.uc.mem_map(base, size)
            for _n, (va, b) in blobs.items():
                self.uc.mem_write(rb(va), b)
            self.stub = {}
            at = STUBS
            for k, src in stub_src.items():
                code = asm(src, at)
                self.uc.mem_write(at, code)
                self.stub[k] = at
                at += 0x100
            for thunk, k in THUNKS.items():
                self.uc.mem_write(rb(thunk), asm("jmp %#x" % self.stub[k], rb(thunk)))
            self.heap = HEAP + 0x1000
            vu = self.alloc(0x200)
            for off, k in ((0x60, "en"), (0x64, "lock"), (0x84, "max"), (0x88, "cur"),
                           (0xA8, "abil"), (0x5C, "val")):
                self.w32(vu + off, self.stub[k])
            vh = self.alloc(0x200)
            for off, k in ((0x74, "x"), (0x78, "y")):
                self.w32(vh + off, self.stub[k])
            self.vmt_unit, self.vmt_hs = vu, vh

        def alloc(self, n):
            p = self.heap
            self.heap += (n + 0xF) & ~0xF
            return p

        def w8(self, a, v): self.uc.mem_write(a, struct.pack("<B", v & 0xFF))
        def w16(self, a, v): self.uc.mem_write(a, struct.pack("<H", v & 0xFFFF))
        def w32(self, a, v): self.uc.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
        def r32(self, a): return struct.unpack("<i", self.uc.mem_read(a, 4))[0]

        def unit(self, pos, side=0, en=1, lock=0, mx=20, cur=20, fly=0, mdt=1, panic=0,
                 value=300, amp=1, dv=180, busy=0, hs=True):
            u = self.alloc(0x200)
            self.w32(u, self.vmt_unit)
            for off, v in ((0x100, en), (0x101, lock), (0x102, mx), (0x103, cur), (0x104, side),
                           (0x105, fly), (0x108, panic)):
                self.w8(u + off, v)
            self.w16(u + 0x106, mdt)
            for off, v in ((0x10C, value), (0x110, amp), (0x114, dv)):
                self.w32(u + off, v)
            h = 0
            if hs:
                h = self.alloc(0x200)
                self.w32(h, self.vmt_hs)
                self.w32(h + 0x1C, u)
                self.w8(h + 0x24, busy)
                self.w8(h + 0x100, pos[0])
                self.w8(h + 0x101, pos[1])
            self.w32(u + 0x60, h)
            return dict(u=u, hs=h, pos=pos, side=side, en=en, lock=lock, mx=mx, cur=cur, fly=fly,
                        mdt=mdt, panic=panic, value=value, amp=amp, dv=dv, busy=busy)

        def tlist(self, items):
            lst, arr = self.alloc(0x10), self.alloc(4 * max(1, len(items)))
            for i, it in enumerate(items):
                self.w32(arr + 4 * i, it)
            self.w32(lst + 4, arr)
            self.w32(lst + 8, len(items))
            return lst

        def move(self, typ, mover, dest, value, target=0, ability=0):
            m = self.alloc(0x20)
            self.w8(m + 4, typ)
            self.w16(m + 6, ability)
            self.w32(m + 0xC, value)
            self.w32(m + 0x14, mover["hs"] if mover else 0)
            self.w32(m + 0x18, target)
            self.w16(m + 0x1C, dest[0])
            self.w16(m + 0x1E, dest[1])
            return m

        def run(self, entry, frame, exits, ebp_init=None):
            uc = self.uc
            self.uc.mem_write(REC, bytes(0x100))
            ebp = STACK - 0x800
            for off, v in frame.items():
                self.w32(ebp + off, v)
            regs = {R.UC_X86_REG_EBX: 0x11111111, R.UC_X86_REG_ESI: 0x22222222,
                    R.UC_X86_REG_EDI: 0x33333333, R.UC_X86_REG_EBP: ebp,
                    R.UC_X86_REG_ESP: ebp - 0x200}
            for r, v in regs.items():
                uc.reg_write(r, v)
            uc.reg_write(R.UC_X86_REG_EAX, 0x44444444)
            stop = {rb(v): k for k, v in exits.items()}
            got = []

            def on_code(u, addr, size, _ud):
                if addr in stop:
                    got.append(stop[addr])
                    u.emu_stop()
            h = uc.hook_add(UC_HOOK_CODE, on_code)
            uc.emu_start(rb(entry), 0, count=2000000)
            uc.hook_del(h)
            bad = [hex(r) for r, v in regs.items() if uc.reg_read(r) != v]
            return (got[0] if got else None), uc.reg_read(R.UC_X86_REG_EAX), bad, ebp

    def dist(a, b):
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    def price(m, enemies):
        if not m["en"] or not m["hs"]:
            return 0
        d = 0
        for e in enemies:
            if not e["hs"] or e["busy"] or dist(m["pos"], e["pos"]) != 1:
                continue
            if not e["en"] or e["lock"] or not e["mdt"] or e["side"] == m["side"]:
                continue
            if (PANIC_NO_SWING and e["panic"]) or e["fly"] != m["fly"] or e["dv"] <= 0:
                continue
            d += e["dv"]
        if d <= 0 or m["cur"] <= 0:
            return 0
        mx = max(m["mx"], m["cur"])
        dh = min(d, 100 * m["cur"]) * mx // m["cur"]
        return max(0, int(m["value"] * m["amp"] * dh / 100))

    fails = []

    def check(label, ok, detail=""):
        print("  %-60s %s" % (label, "ok" if ok else "FAIL " + detail))
        if not ok:
            fails.append(label)

    # ---- C: the phase-4 pass --------------------------------------------------------------
    print("cave_pass (C) under unicorn, module at %08X:" % BASE)
    w = World()
    m1 = w.unit((5, 5))
    ens = [w.unit((6, 5), side=1, dv=180),                    # eligible
           w.unit((7, 5), side=1, dv=999),                    # two hexes away
           w.unit((4, 5), side=1, dv=500, panic=1),           # Panicked
           w.unit((5, 6), side=1, dv=500, lock=1),            # locked
           w.unit((5, 4), side=1, dv=500, fly=1),             # flying, mover walks
           w.unit((6, 6), side=1, dv=500, busy=2),            # HS busy
           w.unit((4, 4), side=1, dv=500, mdt=0),             # no melee damage
           w.unit((6, 4), side=1, dv=500, en=0),              # not enabled
           w.unit((4, 6), side=0, dv=500),                    # same side
           w.unit((9, 9), side=1, dv=500, hs=False)]          # no HS
    p1 = price(m1, ens) * PRICE_SCORE
    m2 = w.unit((20, 20), mx=20, cur=10, value=500, amp=2)    # wounded hero, capped D
    ens += [w.unit((21, 20), side=1, dv=1200), w.unit((19, 21), side=1, dv=900)]
    p2 = min(price(m2, ens) * PRICE_SCORE, PCAP)
    m3 = w.unit((30, 30), fly=1)                              # flyer: only the flying enemy counts
    ens += [w.unit((31, 30), side=1, fly=1, dv=250), w.unit((29, 30), side=1, dv=700)]
    p3 = price(m3, ens) * PRICE_SCORE
    m4 = w.unit((40, 40), en=0)                               # mover not enabled
    m5 = w.unit((50, 50), cur=0)                              # no HP
    m6 = w.unit((60, 60), value=10000, amp=4, mx=100, cur=100)  # price over PCAP
    ens += [w.unit((61, 60), side=1, dv=10000), w.unit((59, 60), side=1, dv=600),
            w.unit((41, 40), side=1, dv=500), w.unit((51, 50), side=1, dv=500)]
    p6 = min(price(m6, ens) * PRICE_SCORE, PCAP)
    m7 = w.unit((70, 70))                                     # nobody adjacent
    cases = [  # (label, move args, expected delta)
        ("aiTouch 3 hexes away", (1, m1, (8, 5), 1000), p1),
        ("aiTouch on its own hex (self-heal, Rally)", (1, m1, (5, 5), 1000), 0),
        ("aiTouch on the adjacent hex", (1, m1, (6, 5), 1000), 0),
        ("aiMove, no target (phase-4 regroup), 1 hex", (0, m1, (4, 5), 777), p1),
        ("aiMove, target, no ability (melee arm: A prices it)", (0, m1, (9, 5), 777, 0x1234), 0),
        ("aiMove, target + ability 0x2F (touch approach)", (0, m1, (9, 5), 777, 0x1234, 0x2F), p1),
        ("aiMove to its own hex", (0, m1, (5, 5), 777), 0),
        ("aiMelee 4 hexes away (A prices it)", (2, m1, (9, 5), 5000, 0x1234), 0),
        ("aiMoveRanged (A prices it)", (5, m1, (9, 5), 5000, 0x1234), 0),
        ("aiRanged", (3, m1, (9, 5), 5000, 0x1234), 0),
        ("aiMove at 110M (flee) outside the window", (0, m1, (4, 5), 110000000), 0),
        ("aiTouch at -100M outside the window", (1, m1, (8, 5), -100000000), 0),
        ("negative score inside the window", (1, m1, (8, 5), -5000), p1),
        ("wounded hero, D capped at 100 x HP", (1, m2, (23, 20), 9000), p2),
        ("wounded hero again (cached price)", (1, m2, (23, 22), 1), p2),
        ("flyer: only the flying neighbour swings", (1, m3, (33, 30), 9000), p3),
        ("mover not enabled", (1, m4, (43, 40), 9000), 0),
        ("mover with 0 HP", (1, m5, (53, 50), 9000), 0),
        ("price above PCAP", (1, m6, (63, 60), 9000), p6),
        ("nobody adjacent", (0, m7, (71, 70), 9000), 0),
        ("move with no HS", (0, None, (1, 1), 9000), 0),
    ]
    moves = [w.move(*c[1]) for c in cases]
    lst = w.tlist(moves[:3] + [0] + moves[3:])                 # a nil entry in the list
    cai = w.alloc(0x40)
    w.w32(cai + 0x14, lst)
    w.w32(cai + 0x10, w.tlist([e["u"] for e in ens]))
    ex, eax, bad, _ebp = w.run(SLOTS["cave_pass"], {-4: cai}, {"resume": C_RESUME})
    check("exit at C_RESUME with EAX = the move list", ex == "resume" and eax == lst,
          "%s %08X" % (ex, eax))
    check("EBX/ESI/EDI/EBP/ESP intact", not bad, repr(bad))
    for (label, args, delta), mv in zip(cases, moves):
        got = w.r32(mv + 0xC)
        check("%s: -%d" % (label, delta), got == args[3] - delta, "score %d" % got)
    check("p1 > 0, p2 > p1 (hero x2, wounded x2)", 0 < p1 < p2, "%d %d" % (p1, p2))
    check("StrikeDV calls: one scan per mover (cache)", w.r32(REC) == (7 if PANIC_NO_SWING else 8),
          "%d" % w.r32(REC))

    # ---- A: the origin hex ----------------------------------------------------------------
    print("\ncave_origin (A):")
    w = World()
    mv = w.unit((5, 5))
    ens = [w.unit((6, 5), side=1, dv=180), w.unit((4, 5), side=1, dv=120, panic=1)]
    acc = w.alloc(4)
    w.w32(acc, -7)
    cai = w.alloc(0x40)
    w.w32(cai + 0x10, w.tlist([e["u"] for e in ens]))
    ex, _eax, bad, ebp = w.run(SLOTS["cave_origin"], {-0x24: mv["hs"], 0x18: mv["u"], 0x1C: acc, -4: cai,
                                                      -0x18: 0x55},
                               {"loop": A_LOOP, "skip": A_SKIP})
    want = -7 - min(AOO_WEIGHT * price(mv, ens), CAP_DEV)
    check("origin: loop skipped, accumulator -= 10 x price", ex == "skip" and w.r32(acc) == want,
          "%s %d (want %d)" % (ex, w.r32(acc), want))
    check("origin: tcDVtoDEV(TARGET = SELF = mover, ourDV = Dh, theirDV = 0)",
          w.r32(REC + 0x14) == mv["u"] and w.r32(REC + 0x18) == mv["u"] and w.r32(REC + 0x10) == 0
          and w.r32(REC + 0xC) == (180 if PANIC_NO_SWING else 300), "")
    check("origin: registers intact", not bad, repr(bad))
    w.w32(acc, -7)
    ex, _eax, bad, ebp = w.run(SLOTS["cave_origin"], {-0x24: 0, 0x18: mv["u"], 0x1C: acc, -4: cai,
                                                      -0x18: 0x55},
                               {"loop": A_LOOP, "skip": A_SKIP})
    check("other hex: [ebp-0x18] = 1, on to vanilla's loop, accumulator untouched",
          ex == "loop" and w.r32(ebp - 0x18) == 1 and w.r32(acc) == -7, "%s" % ex)
    check("other hex: registers intact", not bad, repr(bad))
    big = w.unit((60, 60), value=10000, amp=4, mx=100, cur=100)
    ens2 = [w.unit((61, 60), side=1, dv=10000)]
    w.w32(cai + 0x10, w.tlist([e["u"] for e in ens2]))
    w.w32(acc, 0)
    ex, _eax, bad, ebp = w.run(SLOTS["cave_origin"], {-0x24: big["hs"], 0x18: big["u"], 0x1C: acc, -4: cai},
                               {"loop": A_LOOP, "skip": A_SKIP})
    check("origin: capped at CAP_DEV", ex == "skip" and w.r32(acc) == -CAP_DEV, "%d" % w.r32(acc))

    # ---- B: the neighbour filter ----------------------------------------------------------
    print("\ncave_mtp (B):")
    w = World()
    mv = w.unit((5, 5))
    near = w.unit((6, 5), side=1)
    far = w.unit((8, 5), side=1)
    farp = w.unit((8, 6), side=1, panic=1)
    nohs = w.unit((5, 5), hs=False)
    for label, hs, mover, want in (("enemy next to the mover -> skipped", near["hs"], mv, "skip"),
                                   ("enemy 3 hexes off -> vanilla", far["hs"], mv, "keep"),
                                   ("Panicked enemy 3 hexes off", farp["hs"], mv,
                                    "skip" if PANIC_NO_SWING else "keep"),
                                   ("mover without an HS -> vanilla", far["hs"], nohs, "keep")):
        ex, eax, bad, _ebp = w.run(SLOTS["cave_mtp"], {-0x24: hs, 0x18: mover["u"]},
                                   {"keep": B_KEEP, "skip": B_SKIP})
        ok = ex == want and not bad and (want == "skip" or eax == w.r32(hs + 0x1C) & 0xFFFFFFFF)
        check(label, ok, "%s %08X %r" % (ex, eax, bad))

    # ---- the write logic, in memory on the live file ---------------------------------------
    print("\n--apply / --undo in memory on %s:" % os.path.basename(TARGET))
    live = open(TARGET, "rb").read()
    img = zone_image(cs)

    def put(dd, runs):
        dd = bytearray(dd)
        for va, blob in runs:
            o = va2off(dd, va)
            dd[o:o + len(blob)] = blob
        return bytes(dd)
    app = [(ZONE[0], img)] + [(va, jmp_to(va, cave, len(van))) for _n, va, van, cave in HOOKS]
    und = [(va, van) for _n, va, van, _c in HOOKS] + [(ZONE[0], bytes(ZONE[1] - ZONE[0]))]
    hs0, zs0 = state(live, img)
    if all(v == "vanilla" for v in hs0.values()) and zs0 == "zero":
        done = put(live, app)
        checks(done)
        hs1, zs1 = state(done, img)
        check("applied: three hooks ours, zone ours", all(v == "ours" for v in hs1.values()) and zs1 == "ours")
        check("re-apply writes the same bytes", put(done, app) == done)
        check("undo is byte-identical to the file as it is now", put(done, und) == live)
    else:
        print("  (the live file already carries this feature: round trip skipped)")

    if fails:
        sys.exit("\nEMULATION FAILED: %d case(s)" % len(fails))
    print("\nall cases ok")


# ---- main ---------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="AI prices the free swings a move provokes")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    g.add_argument("--emulate", action="store_true")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args()

    cs = caves()
    img = zone_image(cs)
    if a.emulate:
        emulate(cs)
        return
    d = open(TARGET, "rb").read()
    checks(d)
    hs, zs = state(d, img)
    pg = panic_gate(d)
    print("build_ai_aoo_cost -- %s" % TARGET)
    print("weights: in-arm %d x price (cap %d DEV), post hoc %d x price (cap %d); Panicked swing: %s"
          % (AOO_WEIGHT, CAP_DEV, PRICE_SCORE, PCAP, "no" if PANIC_NO_SWING else "yes"))
    for n, va, b in cs:
        print("  %-12s %08X  %3d B" % (n, va, len(b)))
    for name, va, van, cave in HOOKS:
        print("  hook %-12s %08X  %s  -> %08X" % (name, va, hs[name], cave))
    print("  zone %08X-%08X: %s" % (ZONE[0], ZONE[1], zs))
    print("  .reloc under hooks/zone: none; jumps into a hook's interior: none")
    print("  build_panic_nomelee.py freeswing gate (%08X): %s" % (PANIC_SITE, "installed" if pg else "VANILLA"))
    if pg != PANIC_NO_SWING:
        print("  WARNING: PANIC_NO_SWING = %s does not match the gate -- --apply refuses" % PANIC_NO_SWING)
    st = ("INSTALLED" if all(v == "ours" for v in hs.values()) and zs == "ours" else
          "VANILLA" if all(v == "vanilla" for v in hs.values()) and zs == "zero" else
          "RETUNE" if all(v == "ours" for v in hs.values()) and zs == "stale" else "MIXED")
    print("state: %s" % st)
    if a.dis:
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        for n, va, b in cs:
            print("\n  ; ---- %s %08X (%d B) ----" % (n, va, len(b)))
            for ins in md.disasm(b, va):
                print("    %08X  %-22s %s %s" % (ins.address, ins.bytes.hex(" "), ins.mnemonic, ins.op_str))
        print("\n  ; ---- hooks as written ----")
        for name, va, van, cave in HOOKS:
            print("    %08X  %s -> %s" % (va, van.hex(" "), jmp_to(va, cave, len(van)).hex(" ")))
    if zs == "foreign":
        sys.exit("ABORT: the zone %08X-%08X holds bytes that are not ours" % ZONE)

    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return

    if a.undo:
        if st == "VANILLA":
            print("\nnothing to undo")
            return
        kill_aow()
        fresh = open(TARGET, "rb").read()
        if state(fresh, img) != (hs, zs):
            sys.exit("ABORT: the file changed under us -- re-run")
        write_runs([(va, van) for _n, va, van, _c in HOOKS] + [(ZONE[0], bytes(ZONE[1] - ZONE[0]))])
        back = open(TARGET, "rb").read()
        hb, zb = state(back, img)
        assert all(v == "vanilla" for v in hb.values()) and zb == "zero", "undo did not stick"
        print("\nUNDONE: three hooks vanilla, zone %08X-%08X zeroed -- no backup touched" % ZONE)
        return

    # --apply
    if pg != PANIC_NO_SWING:
        sys.exit("ABORT: set PANIC_NO_SWING = %s to match build_panic_nomelee.py's gate" % pg)
    if st == "INSTALLED":
        print("\nalready installed, bytes identical -- nothing to do")
        return
    if zs not in ("zero", "ours", "stale"):
        sys.exit("ABORT: zone state %s" % zs)
    kill_aow()
    if st == "VANILLA":                       # snapshot only a file PROVED free of this feature
        backup = os.path.join(BACKUP_DIR, os.path.basename(TARGET) + ".pre-" + FEATURE)
        if not os.path.exists(backup):
            os.makedirs(BACKUP_DIR, exist_ok=True)
            shutil.copy2(TARGET, backup)
            print("\nbackup -> %s" % backup)
    fresh = open(TARGET, "rb").read()
    if state(fresh, img) != (hs, zs):
        sys.exit("ABORT: the file changed under us -- re-run")
    write_runs([(ZONE[0], img)] + [(va, jmp_to(va, cave, len(van))) for _n, va, van, cave in HOOKS])
    back = open(TARGET, "rb").read()
    hb, zb = state(back, img)
    assert all(v == "ours" for v in hb.values()) and zb == "ours", "write did not stick"
    print("\nAPPLIED: hooks %s; zone %08X-%08X"
          % (", ".join("%08X" % va for _n, va, _v, _c in HOOKS), ZONE[0], ZONE[1]))


if __name__ == "__main__":
    main()
