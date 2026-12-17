#!/usr/bin/env python
r"""
build_ai_strike_weight.py -- the manual-combat AI values strike effects and lifesteal healing.
AoWTCPCK.dpl (TCAI.CheckUnit); reads AoWEPACK.dpl, writes nothing there.

Ported from Inioch's AoWx 1.37.410 (`Inioch/share9/patch scripts/patch_ai_melee_vs_ranged_v1.py`,
read only, never run): its strike-effect weighting only.  Not ported: retaliation fear, the escort
rule, the bold streak, the 10 % flip, the melee distance decay, and his entry hook 0x4152A8
(`build_skirmisher.py`'s `cave_aigate` owns it).  The lifesteal term is the owner's (2026-11-05).

WHY
---
`TCAI.tcDVtoDEV 0x413664` scores an attack as (V(TARGET)*aT*ourDV - V(SELF)*aS*theirDV) / 100.  The
melee DVs come from `TMeleeRound` (AoWEPACK `CalculateDV 0x55767F58`): the expected damage of each
strike x100, nothing else.  A strike's status effect is not in it, so a Cold Strike swing and a
plain one score alike.  The ranged handler passes theirDV = 0, so a weak free shot often beats a
strong melee.  Lifesteal: vanilla's AI subtracts sum(min(DV_i, 100)) of the attacker's strikes from
theirDV for Life Stealing 0x76 only, and floors the result at 1.  Ziggurat's lifesteal
(`build_lifesteal_roundattack.py`) heals a flat LS / DG HP on every offensive strike that deals
damage, for 0x76 and Dark Gift 0xA9 alike, so the AI saw nothing of Dark Gift and could never score
a melee as net healing.  Owner's case: a gold Demon with Dark Gift used Call Flames on weak enemies
it could have drained, and died.

THE WEIGHTS (owner's spec, built verbatim)
    melee, each side's strikes: Entangle Strike 0x77 +50 %, Lightning Strike 0x10 +30 %,
        Cold Strike 0x0F +25 %, read through the combat object's GetAbilityEnabled (VMT +0xA8,
        item-aware, the call TStrikeCA.Generate makes for 0x77).
        STACKING, as his code: the bonuses of one unit add, w = 100 + sum, so Cold + Lightning is
        x1.55 and all three x2.05.
    ranged, by the ability id [ebp-0x5C]: x150 % Lightning Bolts 0x7B and Witchfire 0x1E (engine
        name Flame Throwing; lightning + poison + death here, damage-type word 0x0034 at AoWEPACK
        0x5576F284, vanilla fire); x125 % Cold Breath 0x57 and Frost Bolts 0x7A.  One ability per
        evaluation, so nothing stacks; no ranged ability here carries both cold and lightning.
        Doom Gaze 0x37 is on his list and not here: its type word is death only (live and vanilla),
        so it curses and never stuns.
    The weight scales the strikes' own DV, not Razor Plate's cut that CalculateDV's epilogue adds.

THE LIFESTEAL TERM (owner's spec)
    P_i  = clamp(50 + 5*d_i, 10, 90) %, d_i = ATK(SELF) + mod_i - DEF(TARGET), for each of SELF's
           strikes in the round (side byte 0) with DV_i > 0 (DV_i is 0 when the strike cannot
           damage: damage <= 0 or full immunity).  The engine's own P(damage > 0)
           (`01-combat-maths.md` section 1); TMeleeRound keeps only DV per strike.  mod_i is the strike
           entry's +0, where CalculateStrikes folds Parry, Assassin, the Champions and Monster
           Slaying; ATK / DEF are the same VMT +0x6C / +0x70 reads, movsx'd as it does.
    heal = LS if SELF has 0x76, + DG if it has 0xA9 (both GetAbilityEnabled VMT +0xA8, as
           cave_lsgen asks).  Read at run time from the live immediates: LS at AoWEPACK
           0x5580DC92, DG at 0x5580DCB1 (`add eax, imm8` in cave_lsround), reached through the
           rebase delta of AoWTCPCK's GetAttackerDV import cell 0x0046E660 ([cell] - 0x5576804C).
    H    = sum(P_i) * heal                                   (DV units: HP x 100)
    H   <= (GetHits - GetHitPoints)(SELF) * 100 + theirDV_raw (VMT +0x84 / +0x88, movsx), >= 0.
    theirDV' = R * wT / 100 + RP - H, where R = the sum of TARGET's strike DVs and RP Razor Plate's
           cut on SELF.  May be negative: tcDVtoDEV's signed imul / idiv then ADD V(SELF)*aS*|H|,
           and MultDEV's DEV < 0 path divides by its multiplier, as for any penalty.
    ourDV'   = A * wS / 100 + (ourDV - A), A = the sum of SELF's strike DVs.
    Vanilla's own 0x76 deduction is taken back out so it is not counted twice: base = max(1,
    R - S) when SELF has 0x76, R > 0 and TARGET's unit type != 2 (vanilla's test), else R; RP =
    theirDV - base; theirDV_raw = R + RP.  S = sum(min(DV_i, 100)) over SELF's strikes.
    Live lifesteal has no unit-type test, so H counts against machines too, as the heal does.
    Defensive strikes never heal (cave_lsgen's offensive gate), so TARGET's lifesteal adds nothing.

HOOKS (vanilla bytes verified against the root copy; no .reloc under either; no jump lands inside)
    M  0x00415535  CheckUnit melee: `call tcDVtoDEV` E8 2A E1 FF FF -> E8 rel32 cave_melee.  The cave
                   rewrites EDX / ECX and tail-jumps to 0x413664, so tcDVtoDEV returns to 0x41553A
                   with its own `ret 8`; TARGET [esp+4] / SELF [esp+8] are untouched.  The melee
                   arm proved TARGET IsClass TCombatUnit at 0x415430.  [ebp-0x74] is vanilla's own
                   TMeleeRound (0x4154BA), read only.  Feeds aiMelee (0x415766) and the approach
                   move (0x4158A2) alike.
    R  0x00417451  ranged handler, the DV store `mov [ebp-0x28],eax / cmp [ebp-0x28],0` (7 B) ->
                   E9 cave_ranged + 2 NOP, back to the `jle` at 0x417458 with its flags.  It is the
                   first instruction after every ranged ability's DV (VMT +0xF0) and runs before
                   build_flamingskull.py 0x4175AD, build_satchels_tc.py 0x4175E8 and
                   build_banejavelin.py 0x417619.  [ebp-0x28] is read only at 0x4174F8
                   (tcDVtoDEV) before 0x41759E overwrites it.  All 25 ids AbilTypes (0x469440)
                   routes to 0x417420 pass here, 0xBE / 0xBF / 0x4F included.
    No frame slot is written; locals are on the stack.

CAVES (zone 0x00440800-0x00440FFF reserved to this script; fixed slots, the rest zero)
    0x00440800 cave_melee   (call target of M)
    0x00440A00 strike_pct   EAX = combat unit -> EAX = 100 + its strike bonuses
    0x00440A80 ep_delta     -> EAX = AoWEPACK's rebase delta (call/pop, the import cell)
    0x00440B00 cave_ranged  (jump target of R)
PIC: rel32 calls and jumps, register-relative memory; the import cell through call/pop.

COUPLINGS
    build_lifesteal_roundattack.py: LS / DG are read from its cave_lsround immediates at run time.
        A re-tune there moves this term with it; a cave layout that moves either imm8 makes this
        read garbage.  This script's dry run asserts cave_lsround / cave_lsgen and both hooks
        (0x5576678C, 0x557668E2) and refuses --apply otherwise; re-run it after changing that script.
    CalculateDV (0x55767F58..0x55768044, vanilla) and CalculateStrikes' argument setup
        (0x55767C90..0x55767CDB) are asserted: the reconstruction above copies both.
        build_razorplate.py's cave_dv (0x55768045) only adds to +0x18 / +0x1C, which RP absorbs.
    build_wotw_field_tc.py owns TTacticalCombatUnit VMT +0xA8 (g_air); it passes these ids through.
    build_hero_courage.py changes aS (0x41371B): a hero's healing is valued at the same amp as
        its retaliation.  Disjoint bytes.
    build_ai_ranged_walkvalue.py: its H2 / H5 / H6 work on [ebp-0x64], downstream of R.
    build_ai_ram_breach.py hooks inside tcDVtoDEV (0x413673); this cave reaches it unchanged.
    build_ai_aoo_cost.py (0x413D42, 0x413DB8, 0x41A3C0) adds its price to the melee score this
    cave produces (0x415547); no byte in common.
    Round Attack 0x72 is AbilTypes category 4, the touch arm (0x416E79 / 0x416EEC): not covered.

RNG: none.  A pure scorer: no draw of either generator is added, moved or gated.

UNPROVEN: whether the weights change choices in game.  H assumes every listed strike happens; a
round that ends early (a death) heals less.

USAGE
    python build_ai_strike_weight.py              verify / dry run
    python build_ai_strike_weight.py --dis        + disassemble the caves
    python build_ai_strike_weight.py --emulate    run every cave branch under unicorn (rebased)
    python build_ai_strike_weight.py --apply      write (re-tunes the caves in place when installed)
    python build_ai_strike_weight.py --undo       restore both sites, zero the slots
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
EPACK = os.path.join(GAME, "AoWEPACK.dpl")
ROOT_TCPCK = os.path.join(os.path.dirname(GAME), "AoWTCPCK.dpl")
FEATURE = "aistrikeweight"
BACKUP_DIR = os.path.join(GAME, "backups")

# ---- tunables (owner's spec, percent) ------------------------------------------------------------
STRIKE_PCT = {0x77: 50, 0x10: 30, 0x0F: 25}            # Entangle / Lightning / Cold Strike, added
RANGED_PCT = {0x7B: 150, 0x1E: 150, 0x57: 125, 0x7A: 125}   # stun: Lightning Bolts, Witchfire;
                                                            # freeze: Cold Breath, Frost Bolts

# ---- engine facts (AoWTCPCK, preferred base 0x00400000) ------------------------------------------
IMAGE_BASE = 0x00400000
TCDVTODEV = 0x00413664
M_SITE, M_ORIG = 0x00415535, bytes.fromhex("e82ae1ffff")              # call tcDVtoDEV
M_HEAD = (0x0041551E, bytes.fromhex("8b458ce8fed2feff508b458ce8edd2feff8bd08b45fc59"))
M_TAIL = (0x0041553A, bytes.fromhex("8bd08b4d1c"))                    # mov edx,eax / mov ecx,[ebp+0x1c]
M_GUARD = (0x00415430, bytes.fromhex("8b45108b1504e94600e81abcfeff84c00f8469040000"))
R_SITE, R_ORIG, R_RESUME = 0x00417451, bytes.fromhex("8945d8837dd800"), 0x00417458
R_HEAD = (0x0041743B, bytes.fromhex("8b55a4e8c1b2feff8b4d108b55148b18ff93f0000000"))
R_TAIL = (0x00417458, bytes.fromhex("0f8e8a0b0000"))                  # jle 0x417fe8
DV_ENTRY = (0x00413664, bytes.fromhex("558bec83c4ec894df48955f88945fc"))
THUNK_GETATTDV = (0x0040281C, bytes.fromhex("ff2560e64600"))          # jmp [0x46E660]
CELL_GETATTDV, EP_GETATTDV = 0x0046E660, 0x5576804C
FN = (0x004152A8, 0x00418170)                                         # TCAI.CheckUnit
SLOT_MELEE, SLOT_PCT, SLOT_DELTA, SLOT_RANGED, SLOTS_END = (
    0x00440800, 0x00440A00, 0x00440A80, 0x00440B00, 0x00440B80)
ZONE_END = 0x00441000

# ---- AoWEPACK facts (preferred base 0x55700000), read only ---------------------------------------
EP_BASE = 0x55700000
LS_IMM, DG_IMM = 0x5580DC92, 0x5580DCB1
EP_ANCHORS = [   # (va, bytes, None-masked offsets, what)
    (0x5580DC80, bytes.fromhex("f6431808741989f88b10ff928800000083c00089c289f88b08ff918c000000"
                               "f6431810741989f88b10ff928800000083c00089c289f88b08ff918c000000"
                               "e90c8bf5ff"), (0x12, 0x31), "cave_lsround (LS, DG imm8 masked)"),
    (0x5580DCD0, bytes.fromhex("f6430c01752eba7600000089f88b08ff91a800000084c07404804b1808"
                               "baa900000089f88b08ff91a800000084c07404804b1810ba33000000e9d98bf5ff"),
     (), "cave_lsgen (offensive gate, 0x76 -> 8, 0xA9 -> 0x10)"),
    (0x5576678C, bytes.fromhex("e9ef740a0090"), (), "TStrikeCA.Execute -> cave_lsround"),
    (0x557668E2, bytes.fromhex("e9e9730a00"), (), "TStrikeCA.Generate -> cave_lsgen"),
    (0x5576804C, bytes.fromhex("538bd8837b18ff75078bc3e8fcfeffff8b43185bc3"), (), "GetAttackerDV"),
    (0x55767F58, None, (), "CalculateDV body = root copy"),
    (0x55767C90, bytes.fromhex("0fbec0508bc78b10ff52740fbec0508bc78b10ff527c508bc78b10ff9280000000"
                               "508bc68b10ff52780fbec0034304508bc68b10ff526c0fbec00303668b4d305a"
                               "e862e3fbff894308"), (), "CalculateStrikes: StatisticsToDV args, DV +8"),
]
CALCDV_LEN = 0x55768045 - 0x55767F58

AOW_PROCS = ("AoW", "AoWz", "AoWCompat", "AoWzCompat", "AoWDevEd", "AoWzEd", "AoWEd", "AoWSetup")
ks = Ks(KS_ARCH_X86, KS_MODE_32)


def asm(src, va):
    return bytes(ks.asm(src, va)[0])


# ---- caves ---------------------------------------------------------------------------------------
# cave_melee frame, after six pushes and `sub esp, 0x30` (EDI = ESP):
L_WS, L_WT, L_A, L_R, L_S, L_P, L_ATK, L_DEF, L_V76, L_TMP, L_RP = (
    0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x24, 0x28)
F_THEIR, F_OUR, F_CAI, F_TGT, F_SLF = 0x30, 0x34, 0x38, 0x4C, 0x50


def cave_melee():
    return asm(f"""
        push ebx
        push esi
        push edi
        push eax
        push edx
        push ecx
        sub  esp, 0x30
        mov  edi, esp
        mov  eax, dword ptr [edi + {F_SLF:#x}]
        call {SLOT_PCT:#x}
        mov  dword ptr [edi + {L_WS:#x}], eax
        mov  eax, dword ptr [edi + {F_TGT:#x}]
        call {SLOT_PCT:#x}
        mov  dword ptr [edi + {L_WT:#x}], eax
        mov  eax, dword ptr [edi + {F_SLF:#x}]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x6c]
        movsx eax, al
        mov  dword ptr [edi + {L_ATK:#x}], eax
        mov  eax, dword ptr [edi + {F_TGT:#x}]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x70]
        movsx eax, al
        mov  dword ptr [edi + {L_DEF:#x}], eax
        xor  eax, eax
        mov  dword ptr [edi + {L_A:#x}], eax
        mov  dword ptr [edi + {L_R:#x}], eax
        mov  dword ptr [edi + {L_S:#x}], eax
        mov  dword ptr [edi + {L_P:#x}], eax
        mov  esi, dword ptr [ebp - 0x74]
        test esi, esi
        je   m_sums
        mov  ecx, dword ptr [esi + 4]
        mov  ebx, dword ptr [esi + 0xc]
        test ebx, ebx
        je   m_sums
    m_loop:
        dec  ecx
        js   m_sums
        mov  eax, dword ptr [ebx + 8]
        cmp  byte ptr [ebx + 0xc], 0
        jne  m_def
        add  dword ptr [edi + {L_A:#x}], eax
        mov  edx, eax
        cmp  edx, 100
        jle  m_s
        mov  edx, 100
    m_s:
        add  dword ptr [edi + {L_S:#x}], edx
        test eax, eax
        jle  m_next
        mov  eax, dword ptr [edi + {L_ATK:#x}]
        add  eax, dword ptr [ebx]
        sub  eax, dword ptr [edi + {L_DEF:#x}]
        lea  eax, [eax + eax*4]
        add  eax, 50
        cmp  eax, 10
        jge  m_plo
        mov  eax, 10
    m_plo:
        cmp  eax, 90
        jle  m_phi
        mov  eax, 90
    m_phi:
        add  dword ptr [edi + {L_P:#x}], eax
        jmp  m_next
    m_def:
        add  dword ptr [edi + {L_R:#x}], eax
    m_next:
        add  ebx, 0x14
        jmp  m_loop
    m_sums:
        mov  eax, dword ptr [edi + {L_A:#x}]
        imul dword ptr [edi + {L_WS:#x}]
        mov  ecx, 100
        idiv ecx
        sub  eax, dword ptr [edi + {L_A:#x}]
        add  dword ptr [edi + {F_OUR:#x}], eax
        mov  eax, dword ptr [edi + {F_SLF:#x}]
        mov  edx, 0x76
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        movzx eax, al
        mov  dword ptr [edi + {L_V76:#x}], eax
        call {SLOT_DELTA:#x}
        mov  ebx, eax
        xor  esi, esi
        cmp  dword ptr [edi + {L_V76:#x}], 0
        je   m_no76
        movsx eax, byte ptr [ebx + {LS_IMM:#x}]
        add  esi, eax
    m_no76:
        mov  eax, dword ptr [edi + {F_SLF:#x}]
        mov  edx, 0xa9
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        je   m_noa9
        movsx eax, byte ptr [ebx + {DG_IMM:#x}]
        add  esi, eax
    m_noa9:
        mov  eax, dword ptr [edi + {L_R:#x}]
        mov  dword ptr [edi + {L_TMP:#x}], eax
        cmp  dword ptr [edi + {L_V76:#x}], 0
        je   m_vdone
        test eax, eax
        jle  m_vdone
        mov  eax, dword ptr [edi + {F_TGT:#x}]
        mov  eax, dword ptr [eax + 0x4c]
        test eax, eax
        je   m_vapply
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x114]
        cmp  al, 2
        je   m_vdone
    m_vapply:
        mov  eax, dword ptr [edi + {L_R:#x}]
        sub  eax, dword ptr [edi + {L_S:#x}]
        test eax, eax
        jg   m_vpos
        mov  eax, 1
    m_vpos:
        mov  dword ptr [edi + {L_TMP:#x}], eax
    m_vdone:
        mov  eax, dword ptr [edi + {F_THEIR:#x}]
        sub  eax, dword ptr [edi + {L_TMP:#x}]
        mov  dword ptr [edi + {L_RP:#x}], eax
        mov  eax, dword ptr [edi + {L_P:#x}]
        imul eax, esi
        test eax, eax
        jle  m_hzero
        mov  dword ptr [edi + {L_TMP:#x}], eax
        mov  eax, dword ptr [edi + {F_SLF:#x}]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x84]
        movsx ebx, al
        mov  eax, dword ptr [edi + {F_SLF:#x}]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x88]
        movsx eax, al
        sub  ebx, eax
        imul ebx, ebx, 100
        add  ebx, dword ptr [edi + {L_R:#x}]
        add  ebx, dword ptr [edi + {L_RP:#x}]
        test ebx, ebx
        jge  m_cap
        xor  ebx, ebx
    m_cap:
        mov  eax, dword ptr [edi + {L_TMP:#x}]
        cmp  eax, ebx
        jle  m_hdone
        mov  eax, ebx
        jmp  m_hdone
    m_hzero:
        xor  eax, eax
    m_hdone:
        mov  esi, eax
        mov  eax, dword ptr [edi + {L_R:#x}]
        imul dword ptr [edi + {L_WT:#x}]
        mov  ecx, 100
        idiv ecx
        add  eax, dword ptr [edi + {L_RP:#x}]
        sub  eax, esi
        mov  ecx, eax
        mov  edx, dword ptr [edi + {F_OUR:#x}]
        add  esp, 0x38
        pop  eax
        pop  edi
        pop  esi
        pop  ebx
        jmp  {TCDVTODEV:#x}
    """, SLOT_MELEE)


def cave_pct():
    lines = ["push ebx", "push esi", "mov esi, eax", "mov ebx, 100"]
    for i, (aid, pct) in enumerate(STRIKE_PCT.items()):
        lines += [f"mov edx, {aid:#x}", "mov eax, esi", "mov ecx, dword ptr [eax]",
                  "call dword ptr [ecx + 0xa8]", "test al, al", f"je p_{i}",
                  f"add ebx, {pct}", f"p_{i}:"]
    lines += ["mov eax, ebx", "pop esi", "pop ebx", "ret"]
    return asm("\n".join(lines), SLOT_PCT)


def cave_delta():
    anchor = SLOT_DELTA + 5
    return asm(f"""
        call {anchor:#x}
        pop  eax
        mov  eax, dword ptr [eax + {CELL_GETATTDV - anchor:#x}]
        sub  eax, {EP_GETATTDV:#x}
        ret
    """, SLOT_DELTA)


def cave_ranged():
    groups = {}
    for aid, pct in RANGED_PCT.items():
        groups.setdefault(pct, []).append(aid)
    lines = ["push ecx", "push edx", "mov edx, dword ptr [ebp - 0x5c]"]
    for pct, ids in groups.items():
        lines.append(f"mov ecx, {pct}")
        for aid in ids:
            lines += [f"cmp edx, {aid:#x}", "je r_scale"]
    lines += ["jmp r_store", "r_scale:", "imul ecx", "mov ecx, 100", "idiv ecx", "r_store:",
              "pop edx", "pop ecx", "mov dword ptr [ebp - 0x28], eax",
              "cmp dword ptr [ebp - 0x28], 0", f"jmp {R_RESUME:#x}"]
    return asm("\n".join(lines), SLOT_RANGED)


def caves():
    out = [("cave_melee", SLOT_MELEE, cave_melee(), SLOT_PCT),
           ("strike_pct", SLOT_PCT, cave_pct(), SLOT_DELTA),
           ("ep_delta", SLOT_DELTA, cave_delta(), SLOT_RANGED),
           ("cave_ranged", SLOT_RANGED, cave_ranged(), SLOTS_END)]
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    for name, va, blob, lim in out:
        if va + len(blob) > lim:
            sys.exit("ABORT: %s at %08X (%d B) overflows its slot" % (name, va, len(blob)))
        n = 0
        for ins in md.disasm(blob, va):
            n += ins.size
            for op in ins.operands:
                if op.type == x86.X86_OP_MEM and op.mem.base == 0 and op.mem.index == 0:
                    sys.exit("ABORT: %s not PIC at %08X: %s %s" % (name, ins.address, ins.mnemonic,
                                                                   ins.op_str))
        if n != len(blob):
            sys.exit("ABORT: %s does not disassemble end to end" % name)
    return out


def slot_image(cs):
    img = bytearray(SLOTS_END - SLOT_MELEE)
    for _n, va, blob, _lim in cs:
        img[va - SLOT_MELEE:va - SLOT_MELEE + len(blob)] = blob
    return bytes(img)


def m_hook():
    return b"\xE8" + struct.pack("<i", SLOT_MELEE - (M_SITE + 5))


def r_hook():
    return b"\xE9" + struct.pack("<i", SLOT_RANGED - (R_SITE + 5)) + b"\x90" * (len(R_ORIG) - 5)


# ---- PE helpers ----------------------------------------------------------------------------------
def image_base(d):
    return struct.unpack_from("<I", d, struct.unpack_from("<I", d, 0x3C)[0] + 24 + 28)[0]


def sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    return [struct.unpack_from("<IIII", d, e + 24 + opt + 40 * i + 8) for i in range(nsec)]


def va2off(d, va):
    rva = va - image_base(d)
    for vsize, vaddr, rsize, raw in sections(d):
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raw + (rva - vaddr)
    sys.exit("ABORT: VA %08X is in no section" % va)


def rd(d, va, n):
    o = va2off(d, va)
    return bytes(d[o:o + n])


def relocs_in(d, lo, hi):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    rva, size = struct.unpack_from("<II", d, e + 24 + 136)
    ib = image_base(d)
    off = va2off(d, ib + rva)
    end, hits = off + size, []
    while off < end:
        page, blk = struct.unpack_from("<II", d, off)
        if blk < 8:
            break
        for k in range((blk - 8) // 2):
            ent = struct.unpack_from("<H", d, off + 8 + 2 * k)[0]
            va = ib + page + (ent & 0xFFF)
            if ent >> 12 and va < hi and va + 4 > lo:
                hits.append(va)
        off += blk
    return hits


def jumps_into(d, lo, hi):
    """rel32 E8/E9 anywhere in CODE, and every relative branch inside CheckUnit, landing strictly
    inside (lo, hi); branches that start inside [lo, hi) are the site's own."""
    vsize, vaddr, rsize, raw = sections(d)[0]
    code = d[raw:raw + min(vsize, rsize)]
    ib = image_base(d)
    hits = []
    for i in range(len(code) - 5):
        if code[i] in (0xE8, 0xE9):
            src = ib + vaddr + i
            t = src + 5 + struct.unpack_from("<i", code, i + 1)[0]
            if lo < t < hi and not lo <= src < hi:
                hits.append(src)
    for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(rd(d, FN[0], FN[1] - FN[0]), FN[0]):
        if lo <= ins.address < hi or not (ins.mnemonic.startswith("j") or ins.mnemonic == "call"):
            continue
        try:
            t = int(ins.op_str, 16)
        except ValueError:
            continue
        if lo < t < hi:
            hits.append(ins.address)
    return sorted(set(hits))


def kill_aow():
    if os.environ.get("AOW_GAME_DIR"):
        return
    for n in AOW_PROCS:
        if subprocess.run(["taskkill", "/F", "/IM", n + ".exe"],
                          capture_output=True, text=True).returncode == 0:
            print("  killed running %s.exe" % n)


def state(d):
    """Per-site state; aborts on foreign bytes or a moved context."""
    for va, want in (M_HEAD, M_TAIL, M_GUARD, R_HEAD, R_TAIL, DV_ENTRY, THUNK_GETATTDV):
        if rd(d, va, len(want)) != want:
            sys.exit("ABORT: context at %08X is not the expected vanilla code (%s)"
                     % (va, rd(d, va, len(want)).hex(" ")))
    s = {}
    m = rd(d, M_SITE, len(M_ORIG))
    s["M"] = "vanilla" if m == M_ORIG else "ours" if m == m_hook() else None
    r = rd(d, R_SITE, len(R_ORIG))
    s["R"] = "vanilla" if r == R_ORIG else "ours" if r == r_hook() else None
    for k, v in s.items():
        if v is None:
            sys.exit("ABORT: site %s holds bytes that are neither vanilla nor ours" % k)
    return s


def epack_check():
    """The AoWEPACK half this cave reads.  -> (LS, DG, [problems])."""
    e = open(EPACK, "rb").read()
    root = os.path.join(os.path.dirname(GAME), "AoWEPACK.dpl")
    probs = []
    for va, want, masked, what in EP_ANCHORS:
        if want is None:
            if not os.path.isfile(root):
                probs.append("%s: no root copy to compare" % what)
            elif rd(e, va, CALCDV_LEN) != rd(open(root, "rb").read(), va, CALCDV_LEN):
                probs.append("%s: differs" % what)
            continue
        got = bytearray(rd(e, va, len(want)))
        for m in masked:
            got[m] = 0
        if bytes(got) != want:
            probs.append("%s at %08X differs" % (what, va))
    ls, dg = struct.unpack("bb", rd(e, LS_IMM, 1) + rd(e, DG_IMM, 1))
    if not (1 <= ls <= 8 and 1 <= dg <= 8):
        probs.append("heal immediates %d / %d outside 1..8" % (ls, dg))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re_tools"))
    from aowsyms import get_symbols
    iat = get_symbols("AoWTCPCK.dpl")[3]
    if not str(iat.get(CELL_GETATTDV, "")).endswith("TMeleeRound.GetAttackerDV"):
        probs.append("AoWTCPCK %08X is not the GetAttackerDV import cell (%r)"
                     % (CELL_GETATTDV, iat.get(CELL_GETATTDV)))
    exp = get_symbols("AoWEPACK.dpl")[2]
    if exp.get(EP_GETATTDV) != "AoWE.TMeleeRound.GetAttackerDV":
        probs.append("AoWEPACK %08X is not GetAttackerDV (%r)" % (EP_GETATTDV, exp.get(EP_GETATTDV)))
    return ls, dg, probs


def write_runs(runs):
    d = bytearray(open(TARGET, "rb").read())
    for va, blob in runs:
        o = va2off(d, va)
        d[o:o + len(blob)] = blob
    write_atomic(TARGET, d)


# ---- emulation -----------------------------------------------------------------------------------
def tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def melee_model(sc, ls, dg):
    """The owner's formula, written from the spec, not from the cave."""
    ents, self_ab, tgt_ab = sc["entries"], sc["self_ab"], sc["tgt_ab"]
    w_s = 100 + sum(p for i, p in STRIKE_PCT.items() if i in self_ab)
    w_t = 100 + sum(p for i, p in STRIKE_PCT.items() if i in tgt_ab)
    a = sum(dv for _m, dv, side in ents if side == 0)
    r = sum(dv for _m, dv, side in ents if side != 0)
    p = sum(min(90, max(10, 50 + 5 * (sc["atk"] + m - sc["def"])))
            for m, dv, side in ents if side == 0 and dv > 0)
    our = sc["our"] - a + tdiv(a * w_s, 100)
    heal = (ls if 0x76 in self_ab else 0) + (dg if 0xA9 in self_ab else 0)
    raw_their = r + sc["rp"]
    h = p * heal
    if h > 0:
        h = min(h, max(0, (sc["maxhp"] - sc["curhp"]) * 100 + raw_their))
    else:
        h = 0
    their = tdiv(r * w_t, 100) + sc["rp"] - h
    return our & 0xFFFFFFFF, their & 0xFFFFFFFF


def engine_dvs(sc):
    """What vanilla CalculateDV + Razor Plate's epilogue hand CheckUnit for a scenario."""
    ents = sc["entries"]
    a = sum(dv for _m, dv, side in ents if side == 0)
    r = sum(dv for _m, dv, side in ents if side != 0)
    s = sum(min(dv, 100) for _m, dv, side in ents if side == 0)
    their = r
    if 0x76 in sc["self_ab"] and sc["tgt_type"] != 2 and r > 0:
        their = max(1, r - s)
    return a + sc.get("rp_our", 0), their + sc["rp"]


def emulate():
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                                   UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                                   UC_X86_REG_EFLAGS)
    BASE, EPD = 0x00EC0000, 0x0A000000          # module rebased; AoWEPACK delta
    rb = lambda va: va - IMAGE_BASE + BASE
    HEAP, STUBS, STACK = 0x20000000, 0x21000000, 0x30000000
    SELF, TGT, VMT, SSELF, STGT, SVMT, MR, ENT = (HEAP + o for o in (
        0x1000, 0x2000, 0x3000, 0x4000, 0x5000, 0x6000, 0x7000, 0x8000))
    LS, DG = 4, 3
    cs = caves()
    stub = {   # dirty upper bits and clobbered ECX/EDX, as Delphi byte getters leave them
        0x6c: "mov ecx, eax\nmov eax, 0x5a5a5a00\nmov al, byte ptr [ecx + 0x80]",
        0x70: "mov ecx, eax\nmov eax, 0x5a5a5a00\nmov al, byte ptr [ecx + 0x81]",
        0x84: "mov ecx, eax\nmov eax, 0x5a5a5a00\nmov al, byte ptr [ecx + 0x82]",
        0x88: "mov ecx, eax\nmov eax, 0x5a5a5a00\nmov al, byte ptr [ecx + 0x83]",
        0xa8: "mov ecx, eax\nmovzx edx, dl\nmov eax, 0x5a5a5a00\nmov al, byte ptr [ecx + edx + 0x100]",
    }
    failures = []

    def machine(scen_regs):
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(BASE, 0x90000)
        for m in (HEAP, STUBS, STACK - 0x10000):
            uc.mem_map(m, 0x10000)
        ep_page = (LS_IMM + EPD) & ~0xFFF
        uc.mem_map(ep_page, 0x1000)
        uc.mem_write(LS_IMM + EPD, bytes([LS]))
        uc.mem_write(DG_IMM + EPD, bytes([DG]))
        for _n, va, blob, _l in cs:
            uc.mem_write(rb(va), blob)
        uc.mem_write(rb(CELL_GETATTDV), struct.pack("<I", EP_GETATTDV + EPD))
        sva = STUBS
        for slot, src in stub.items():
            code = asm(src + "\nmov edx, 0x66666666\nmov ecx, 0x77777777\nret", sva)
            uc.mem_write(sva, code)
            uc.mem_write(VMT + slot, struct.pack("<I", sva))
            sva += 0x40
        code = asm("mov ecx, eax\nmov eax, 0x5a5a5a00\nmov al, byte ptr [ecx + 0x10]\n"
                   "mov edx, 0x66666666\nmov ecx, 0x77777777\nret", sva)
        uc.mem_write(sva, code)
        uc.mem_write(SVMT + 0x114, struct.pack("<I", sva))
        return uc

    def melee(label, sc):
        uc = machine(None)
        sc.setdefault("rp", 0)
        our, their = engine_dvs(sc)
        sc["our"] = our
        for obj, strat, ab, atk, df, mx, cur in (
                (SELF, SSELF, sc["self_ab"], sc["atk"], 0, sc["maxhp"], sc["curhp"]),
                (TGT, STGT, sc["tgt_ab"], 0, sc["def"], 30, 30)):
            uc.mem_write(obj, struct.pack("<I", VMT))
            uc.mem_write(obj + 0x4C, struct.pack("<I", strat))
            uc.mem_write(obj + 0x80, struct.pack("bbBB", atk, df, mx, cur))
            uc.mem_write(obj + 0x100, bytes(1 if i in ab else 0 for i in range(256)))
            uc.mem_write(strat, struct.pack("<I", SVMT))
        uc.mem_write(STGT + 0x10, bytes([sc["tgt_type"]]))
        ents = sc["entries"]
        uc.mem_write(MR + 4, struct.pack("<I", len(ents)))
        uc.mem_write(MR + 0xC, struct.pack("<I", ENT))
        for k, (mod, dv, side) in enumerate(ents):
            uc.mem_write(ENT + 0x14 * k, struct.pack("<iiiB", mod, 0x0BADF00D, dv, side))
        ebp = STACK - 0x800
        uc.mem_write(ebp - 0x74, struct.pack("<I", MR))
        esp0 = ebp - 0x200
        frame = struct.pack("<IIII", rb(0x0041553A), TGT, SELF, 0x1C1C1C1C)
        uc.mem_write(esp0, frame)
        regs = {UC_X86_REG_EAX: 0x13572468, UC_X86_REG_EDX: our & 0xFFFFFFFF,
                UC_X86_REG_ECX: their & 0xFFFFFFFF, UC_X86_REG_EBX: 0x11111111,
                UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333, UC_X86_REG_EBP: ebp,
                UC_X86_REG_ESP: esp0}
        for r_, v in regs.items():
            uc.reg_write(r_, v)
        hit = []

        def on_code(u, addr, size, _ud):
            if addr == rb(TCDVTODEV):
                hit.append(1)
                u.emu_stop()
        uc.hook_add(UC_HOOK_CODE, on_code)
        uc.emu_start(rb(SLOT_MELEE), 0, count=5000)
        want = melee_model(sc, LS, DG)
        got = (uc.reg_read(UC_X86_REG_EDX), uc.reg_read(UC_X86_REG_ECX))
        ok = bool(hit) and got == want
        for r_ in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
                   UC_X86_REG_ESP):
            ok = ok and uc.reg_read(r_) == regs[r_]
        ok = ok and bytes(uc.mem_read(esp0, 16)) == frame
        s32 = lambda v: v - (1 << 32) if v >= 1 << 31 else v
        print("  %-52s in %5d/%5d  out %6d/%6d  %s" % (label, s32(our & 0xFFFFFFFF),
              s32(their & 0xFFFFFFFF), s32(got[0]), s32(got[1]),
              "ok" if ok else "FAIL want %d/%d" % (s32(want[0]), s32(want[1]))))
        if not ok:
            failures.append(label)

    def ranged(label, aid, dv):
        uc = machine(None)
        ebp = STACK - 0x800
        uc.mem_write(ebp - 0x5C, struct.pack("<I", aid))
        esp0 = ebp - 0x200
        regs = {UC_X86_REG_EAX: dv & 0xFFFFFFFF, UC_X86_REG_EBX: 0x11111111,
                UC_X86_REG_ECX: 0x44444444, UC_X86_REG_EDX: 0x55555555, UC_X86_REG_ESI: 0x22222222,
                UC_X86_REG_EDI: 0x33333333, UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: esp0}
        for r_, v in regs.items():
            uc.reg_write(r_, v)
        hit = []

        def on_code(u, addr, size, _ud):
            if addr == rb(R_RESUME):
                hit.append(1)
                u.emu_stop()
        uc.hook_add(UC_HOOK_CODE, on_code)
        uc.emu_start(rb(SLOT_RANGED), 0, count=500)
        stored = struct.unpack("<i", bytes(uc.mem_read(ebp - 0x28, 4)))[0]
        want = tdiv(dv * RANGED_PCT[aid], 100) if aid in RANGED_PCT else dv
        fl = uc.reg_read(UC_X86_REG_EFLAGS)
        zf, sf, of = fl >> 6 & 1, fl >> 7 & 1, fl >> 11 & 1
        jle = bool(zf or sf != of)
        ok = bool(hit) and stored == want and jle == (want <= 0)
        for r_ in (UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                   UC_X86_REG_EBP, UC_X86_REG_ESP):
            ok = ok and uc.reg_read(r_) == regs[r_]
        print("  %-52s DV %6d -> %6d  jle %-5s %s" % (label, dv, stored, jle, "ok" if ok else
                                                       "FAIL want %d" % want))
        if not ok:
            failures.append(label)

    two = lambda a1, a2, d1, d2: [(0, a1, 0), (0, d1, 1), (0, a2, 0), (0, d2, 1)]
    print("cave_melee under unicorn, module at %08X, AoWEPACK delta %08X, LS %d DG %d:"
          % (BASE, EPD, LS, DG))
    base = dict(atk=15, **{"def": 11}, maxhp=37, curhp=37, tgt_type=1, self_ab=set(), tgt_ab=set(),
                entries=two(1200, 1200, 300, 300))
    melee("no strike, no lifesteal: unchanged", dict(base))
    melee("SELF Cold + Lightning (x1.55)", dict(base, self_ab={0x0F, 0x10}))
    melee("SELF all three (x2.05), TARGET Entangle (x1.5)", dict(base, self_ab={0x0F, 0x10, 0x77},
                                                                    tgt_ab={0x77}))
    melee("Razor Plate cut kept out of the weight", dict(base, tgt_ab={0x77}, rp=180, rp_our=90,
                                                         self_ab={0x10}))
    melee("Dark Gift, full HP: H cancels retaliation only", dict(base, self_ab={0xA9}))
    melee("Dark Gift, wounded 15/37: net healing", dict(base, self_ab={0xA9}, curhp=15,
                                                        entries=two(1500, 1500, 40, 40)))
    melee("Dark Gift, wounded, cap by missing HP", dict(base, self_ab={0xA9}, curhp=36,
                                                        entries=two(1500, 1500, 0, 0)))
    melee("Life Stealing: vanilla deduction removed", dict(base, self_ab={0x76}, curhp=20))
    melee("Life Stealing, R <= S: vanilla floor 1 undone", dict(base, self_ab={0x76}, curhp=20,
                                                               entries=two(1500, 1500, 60, 20)))
    melee("Life Stealing vs a machine (no vanilla term)", dict(base, self_ab={0x76}, curhp=20,
                                                              tgt_type=2))
    melee("both lifesteals + strikes + Razor Plate", dict(base, self_ab={0x76, 0xA9, 0x0F},
                                                          tgt_ab={0x10}, curhp=10, rp=120))
    melee("d clamps: Parry -8 and +20 mods, a 0-DV strike", dict(
        base, self_ab={0xA9}, curhp=5, entries=[(-8, 900, 0), (0, 300, 1), (20, 0, 0),
                                                (20, 700, 0), (0, 300, 1)]))
    melee("no strikes at all (Strike missing)", dict(base, self_ab={0x0F, 0xA9}, curhp=5,
                                                     entries=[(0, 300, 1), (0, 300, 1)]))
    melee("empty round", dict(base, self_ab={0x77, 0xA9}, curhp=5, entries=[]))
    print("cave_ranged under unicorn:")
    for aid, dv in ((0x7B, 840), (0x1E, 333), (0x57, 1000), (0x7A, 7), (0x39, 840), (0x7B, 0),
                    (0x57, -5), (0x1E, 1), (0x37, 900)):
        ranged("id %02X" % aid, aid, dv)
    if failures:
        sys.exit("EMULATION FAILED: " + ", ".join(failures))
    print("all scenarios ok")


# ---- main ----------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="AI weights strike effects and lifesteal in melee")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    g.add_argument("--emulate", action="store_true")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(os.path.join(GAME, "AoWz.exe")):
        sys.exit("ABORT: %s holds no AoWz.exe -- not the Ziggurat folder" % GAME)
    if a.emulate:
        emulate()
        return

    cs = caves()
    img = slot_image(cs)
    d = open(TARGET, "rb").read()
    st = state(d)
    live = rd(d, SLOT_MELEE, len(img))
    match = live == img
    ls, dg, probs = epack_check()
    print("build_ai_strike_weight -- %s" % TARGET)
    print("strike weights: %s; ranged: %s" % (
        ", ".join("%02X +%d%%" % kv for kv in STRIKE_PCT.items()),
        ", ".join("%02X x%d%%" % kv for kv in RANGED_PCT.items())))
    print("lifesteal heal read live from AoWEPACK: Life Stealing %d (%08X), Dark Gift %d (%08X)"
          % (ls, LS_IMM, dg, DG_IMM))
    print("AoWEPACK anchors: %s" % ("ok" if not probs else "; ".join(probs)))
    for name, va, blob, _ in cs:
        print("  %-12s %08X  %3d B" % (name, va, len(blob)))
    print("sites: M %08X %s, R %08X %s; caves match: %s" % (M_SITE, st["M"], R_SITE, st["R"], match))
    if os.path.isfile(ROOT_TCPCK):
        r = open(ROOT_TCPCK, "rb").read()
        same = rd(r, M_SITE, 5) == M_ORIG and rd(r, R_SITE, 7) == R_ORIG
        print("root copy: hook bytes %s vanilla" % ("are" if same else "are NOT"))
    rl = relocs_in(d, M_SITE, M_SITE + 5) + relocs_in(d, R_SITE, R_SITE + 7) + \
        relocs_in(d, SLOT_MELEE, ZONE_END)
    inner = jumps_into(d, M_SITE, M_SITE + 5) + jumps_into(d, R_SITE, R_SITE + 7)
    print(".reloc under sites/zone: %s; jumps into a site: %s" % (
        ", ".join("%08X" % v for v in rl) or "none", ", ".join("%08X" % v for v in inner) or "none"))
    zone_tail = rd(d, SLOTS_END, ZONE_END - SLOTS_END)
    print("zone %08X..%08X beyond the slots: %s" % (SLOTS_END, ZONE_END,
                                                     "zero" if not any(zone_tail) else "NOT ZERO"))
    if a.dis:
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        for name, va, blob, _ in cs:
            print("\n  ; ---- %s %08X ----" % (name, va))
            for ins in md.disasm(blob, va):
                print("    %08X  %-24s %s %s" % (ins.address, ins.bytes.hex(" "), ins.mnemonic,
                                                ins.op_str))
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if rl or inner:
        sys.exit("ABORT: a .reloc entry or an interior jump conflicts with a site")

    if a.undo:
        if all(v == "vanilla" for v in st.values()):
            print("\nnothing to undo")
            return
        kill_aow()
        if state(open(TARGET, "rb").read()) != st:
            sys.exit("ABORT: the sites changed under us -- re-run")
        write_runs([(M_SITE, M_ORIG), (R_SITE, R_ORIG), (SLOT_MELEE, b"\0" * len(img))])
        back = open(TARGET, "rb").read()
        assert all(v == "vanilla" for v in state(back).values()) and not any(
            rd(back, SLOT_MELEE, len(img)))
        print("\nUNDONE (both sites restored, slots %08X..%08X zeroed) -- no backup touched"
              % (SLOT_MELEE, SLOTS_END))
        return

    # --apply
    if probs:
        sys.exit("ABORT: the AoWEPACK half this cave reads has changed: " + "; ".join(probs))
    if all(v == "ours" for v in st.values()) and match:
        print("\nalready installed, bytes identical -- nothing to do")
        return
    if all(v == "vanilla" for v in st.values()) and any(live):
        sys.exit("ABORT: slots %08X..%08X are not zero but both sites are vanilla"
                 % (SLOT_MELEE, SLOTS_END))
    if any(zone_tail):
        sys.exit("ABORT: zone %08X..%08X is not zero" % (SLOTS_END, ZONE_END))
    kill_aow()
    if all(v == "vanilla" for v in st.values()):        # snapshot only a file PROVED unpatched here
        backup = os.path.join(BACKUP_DIR, os.path.basename(TARGET) + ".pre-" + FEATURE)
        if not os.path.exists(backup):
            os.makedirs(BACKUP_DIR, exist_ok=True)
            shutil.copy2(TARGET, backup)
            print("\nbackup -> %s" % backup)
    if state(open(TARGET, "rb").read()) != st:
        sys.exit("ABORT: the sites changed under us -- re-run")
    write_runs([(SLOT_MELEE, img), (M_SITE, m_hook()), (R_SITE, r_hook())])  # caves first
    back = open(TARGET, "rb").read()
    assert all(v == "ours" for v in state(back).values()) and rd(back, SLOT_MELEE, len(img)) == img
    print("\nAPPLIED: M %08X = %s, R %08X = %s" % (M_SITE, m_hook().hex(" "), R_SITE,
                                                 r_hook().hex(" ")))


if __name__ == "__main__":
    main()
