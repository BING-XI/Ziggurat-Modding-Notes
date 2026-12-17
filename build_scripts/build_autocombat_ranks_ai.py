#!/usr/bin/env python
r"""
build_autocombat_ranks_ai.py -- the AI's battle estimate (TCombatPredictor) follows the
auto-combat rank rule of build_autocombat_ranks.py in a simple form.  AoWEPACK.dpl.
Owner's ruling 2026-12-10 (decision 10, Zig notes/01-combat-maths.md §15).

WHY
    TCombatPredictor is the AI's closed-form battle estimate: attack decisions and army sizing
    (TAIGroupControl, TAIGroupTargetSelector), party desertion (TArmy.GetPartyStatus), city unrest
    (TCity.GetCivilStatus / ListCivilStatusInfo) and the raze check (TStructure.CanRaze).  It
    knows nothing of auto-combat's code, so without this script the AI expects its melee units to
    reach archers that a front line now protects.

THE ESTIMATE'S MODEL (vanilla)
    TCombatPredictor.Execute 0x5572B028: SetupCombat builds and sorts each unit's target list once
    (+0x34, a TQuadItemList, 16-byte items: A = target unit, B = its value), then
    ExecuteCombatRound 0x5572AE68 runs each unit's ExecuteRound 0x5572AAA0 until no unit acts.
    ExecuteRound walks its targets from the end (the highest value), deletes dead ones and hits
    the first one standing ([unit+0x4C] > 0).  No dice.

THE RULE HERE
    Rank type, cached per unit in the spare byte TCombatPredictorUnit +0x32 (instance 0x54; vanilla
    writes +0x30/+0x31 and +0x48/+0x50 only, fieldrefs.py 2026-12-10) at the first round of each
    Execute ([predictor+0x24] = 0, zeroed by ResetCombat):
        0x01 BACK     the same test as build_autocombat_ranks.py's rk_type (hero, Spell Casting, a
                      ranged attack other than a breath), on the strategic unit [unit+4]
        0x02 ENGAGED  this round
        0x04 FLYING   ability 1
        0x08 NOLINE   not a TAbstractUnit, or a TWallUnit (AddWall's wall)
    The estimate has no stepping forward: a back-rank unit stays in the back rank.
    Each round (pr_round, at ExecuteCombatRound's entry): each side's blocking strength is the
    movement points (TAbstractUnit.GetMoves, VMT +0xD4) of its standing front-line units (flags
    & 0x0D = 0, enabled [+0x1C], [+0x4C] > 0); side = [+0x14] (0 own, 1 opponent).  The other
    side's front-line units are then taken in list order, not at random, since the estimate must
    give the same answer each time, and each whose movement points fit in the strength left is
    ENGAGED.  An engaged unit (pr_unit, in place of ExecuteRound): when its highest standing target is in the
    back rank and a standing front-rank target lies further down its list, the list's count is
    cut to just above that target for the call, so vanilla's ExecuteRound hits it and deletes
    nothing (the first target it reads is standing); the count is then restored.  Otherwise
    vanilla runs unchanged, which also covers an engaged unit with no front-rank target left.

SITES
    E  0x5572AE68  ExecuteCombatRound entry `push ebx/esi/edi/ebp; mov edi,eax` (6 B) -> jmp
                   pr_round, which re-issues them and resumes at 0x5572AE6E.
    U  0x5572AE87  `call TCombatPredictorUnit.ExecuteRound` -> pr_unit.
    ExecuteRound's damage site 0x5572AAD4 belongs to build_simfly.py (call 0x5580C880); untouched.

RANDOMNESS  none (list order).  CAVES  slot 0x558A5000-0x558A57FF, exclusive.  PIC: anchor into
EDI, DLL addresses as [edi + VA], rel32 calls.

COUPLINGS
    * The rank test duplicates build_autocombat_ranks.py's rk_type (pr_type here); change both.
    * build_simfly.py's three Execute call sites and its damage cave run inside this loop; the cut
      count is invisible to its cave (it reads the attacker and target only).

UNPROVEN (not tested in game; launch-proved only)
    Whether the AI's attack choices shift as intended.  The estimate's cost per Execute grows by
    one ability scan per unit (about 0xCE GetAbilityEnabled calls).

Usage:
    python build_scripts/build_autocombat_ranks_ai.py [--dis | --apply | --undo]
"""
import re
import struct
import sys

sys.dont_write_bytecode = True
from aowepack_patch import asm, run
import build_autocombat_ranks as R

SLOT = (0x558A5000, 0x558A5800)

EXEC_ROUND = 0x5572AAA0        # TCombatPredictorUnit.ExecuteRound: eax unit -> al acted
VMT_ABSTRACT = 0x55710740      # TAbstractUnit
VMT_WALLUNIT = 0x55712C84      # TWallUnit

P_BACK, P_ENGAGED, P_FLY, P_NOLINE = 0x01, 0x02, 0x04, 0x08
FLAGS = 0x32

E_SITE, E_VAN, E_RESUME = 0x5572AE68, bytes.fromhex("535657558bf8"), 0x5572AE6E
U_SITE = 0x5572AE87
FN_ROUND = (0x5572AE68, 0x5572AEDA)

PR_UNIT, PR_ROUND, PR_TYPE, PR_LINE = 0x558A5000, 0x558A5080, 0x558A5300, 0x558A5400
LIMITS = {PR_UNIT: 0x80, PR_ROUND: 0x280, PR_TYPE: 0x100, PR_LINE: 0x40}


def pr_line(va):
    """esi = predictor unit -> al 1 when it is a standing front-line unit."""
    return asm(f"""
        test byte ptr [esi + 0x{FLAGS:X}], 0x{P_BACK | P_FLY | P_NOLINE:X}
        jnz  n_no
        cmp  byte ptr [esi + 0x1C], 0
        je   n_no
        cmp  dword ptr [esi + 0x4C], 0
        jle  n_no
        mov  al, 1
        ret
    n_no:
        xor  eax, eax
        ret
    """, va)


def pr_unit(va):
    """Replaces the call to ExecuteRound: eax = predictor unit."""
    return asm(f"""
        test byte ptr [eax + 0x{FLAGS:X}], 0x{P_ENGAGED:X}
        jz   u_go
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, dword ptr [esi + 0x34]
        mov  ecx, dword ptr [edi + 8]
        mov  edx, dword ptr [edi + 4]
        mov  ebx, ecx
    u_top:
        dec  ebx
        js   u_orig
        mov  eax, ebx
        shl  eax, 4
        mov  eax, dword ptr [edx + eax]
        cmp  dword ptr [eax + 0x4C], 0
        jle  u_top
        test byte ptr [eax + 0x{FLAGS:X}], 0x{P_BACK:X}
        jz   u_orig
    u_down:
        dec  ebx
        js   u_orig
        mov  eax, ebx
        shl  eax, 4
        mov  eax, dword ptr [edx + eax]
        cmp  dword ptr [eax + 0x4C], 0
        jle  u_down
        test byte ptr [eax + 0x{FLAGS:X}], 0x{P_BACK:X}
        jnz  u_down
        push ecx
        lea  eax, [ebx + 1]
        mov  dword ptr [edi + 8], eax
        mov  eax, esi
        call 0x{EXEC_ROUND:X}
        pop  ecx
        mov  dword ptr [edi + 8], ecx
        pop  edi
        pop  esi
        pop  ebx
        ret
    u_orig:
        mov  eax, esi
        pop  edi
        pop  esi
        pop  ebx
    u_go:
        jmp  0x{EXEC_ROUND:X}
    """, va)


def pr_round(va):
    """ExecuteCombatRound's entry: eax = the predictor.  Locals: -4 predictor, -8 units list,
    -0xC unit, -0x10 strength own, -0x14 strength opponents, -0x18 side engaged, -0x1C left."""
    pre = """
        pushad
        mov  ebx, eax
        push ebp
        mov  ebp, esp
        sub  esp, 0x20
    """
    post = f"""
        mov  dword ptr [ebp - 4], ebx
        mov  eax, dword ptr [ebx + 4]
        mov  dword ptr [ebp - 8], eax
        cmp  dword ptr [ebx + 0x24], 0
        jne  p_pins
        mov  ebx, dword ptr [eax + 8]
    p_t:
        dec  ebx
        js   p_pins
        mov  eax, dword ptr [ebp - 8]
        mov  eax, dword ptr [eax + 4]
        mov  esi, dword ptr [eax + ebx*4]
        mov  byte ptr [esi + 0x{FLAGS:X}], 0x{P_NOLINE:X}
        mov  eax, dword ptr [esi + 4]
        mov  dword ptr [ebp - 0xC], eax
        lea  edx, [edi + 0x{VMT_ABSTRACT:X}]
        call 0x{R.ISCLASS:X}
        test al, al
        jz   p_t
        mov  eax, dword ptr [ebp - 0xC]
        lea  edx, [edi + 0x{VMT_WALLUNIT:X}]
        call 0x{R.ISCLASS:X}
        test al, al
        jnz  p_t
        mov  byte ptr [esi + 0x{FLAGS:X}], 0
        mov  eax, dword ptr [ebp - 0xC]
        call 0x{PR_TYPE:X}
        test al, al
        jz   p_t2
        or   byte ptr [esi + 0x{FLAGS:X}], 0x{P_BACK:X}
    p_t2:
        mov  eax, dword ptr [ebp - 0xC]
        mov  edx, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        jz   p_t
        or   byte ptr [esi + 0x{FLAGS:X}], 0x{P_FLY:X}
        jmp  p_t

    p_pins:
        xor  eax, eax
        mov  dword ptr [ebp - 0x10], eax
        mov  dword ptr [ebp - 0x14], eax
        mov  eax, dword ptr [ebp - 8]
        mov  ebx, dword ptr [eax + 8]
    p_s:
        dec  ebx
        js   p_s_done
        mov  eax, dword ptr [ebp - 8]
        mov  eax, dword ptr [eax + 4]
        mov  esi, dword ptr [eax + ebx*4]
        and  byte ptr [esi + 0x{FLAGS:X}], 0x{0xFF & ~P_ENGAGED:X}
        call 0x{PR_LINE:X}
        test al, al
        jz   p_s
        mov  eax, dword ptr [esi + 4]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xD4]
        movsx eax, al
        test eax, eax
        jle  p_s
        cmp  byte ptr [esi + 0x14], 0
        jne  p_s1
        add  dword ptr [ebp - 0x10], eax
        jmp  p_s
    p_s1:
        add  dword ptr [ebp - 0x14], eax
        jmp  p_s
    p_s_done:

        mov  dword ptr [ebp - 0x18], 0
    p_side:
        mov  eax, dword ptr [ebp - 0x14]
        cmp  dword ptr [ebp - 0x18], 0
        je   p_b
        mov  eax, dword ptr [ebp - 0x10]
    p_b:
        mov  dword ptr [ebp - 0x1C], eax
        xor  ebx, ebx
    p_w:
        mov  eax, dword ptr [ebp - 8]
        cmp  ebx, dword ptr [eax + 8]
        jge  p_w_done
        mov  eax, dword ptr [eax + 4]
        mov  esi, dword ptr [eax + ebx*4]
        movzx eax, byte ptr [esi + 0x14]
        cmp  eax, dword ptr [ebp - 0x18]
        jne  p_w_next
        call 0x{PR_LINE:X}
        test al, al
        jz   p_w_next
        mov  eax, dword ptr [esi + 4]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xD4]
        movsx eax, al
        cmp  eax, 1
        jge  p_mp
        mov  eax, 1
    p_mp:
        cmp  dword ptr [ebp - 0x1C], 0
        jle  p_w_next
        cmp  eax, dword ptr [ebp - 0x1C]
        jg   p_w_next
        sub  dword ptr [ebp - 0x1C], eax
        or   byte ptr [esi + 0x{FLAGS:X}], 0x{P_ENGAGED:X}
    p_w_next:
        inc  ebx
        jmp  p_w
    p_w_done:
        inc  dword ptr [ebp - 0x18]
        cmp  dword ptr [ebp - 0x18], 2
        jl   p_side

        mov  esp, ebp
        pop  ebp
        popad
        push ebx
        push esi
        push edi
        push ebp
        mov  edi, eax
        jmp  0x{E_RESUME:X}
    """
    return R.with_anchor(pre, post, va)


CAVES = [("pr_unit", PR_UNIT, pr_unit(PR_UNIT)), ("pr_round", PR_ROUND, pr_round(PR_ROUND)),
         ("pr_type", PR_TYPE, R.rk_type(PR_TYPE)), ("pr_line", PR_LINE, pr_line(PR_LINE))]
for _n, _va, _b in CAVES:
    assert len(_b) <= LIMITS[_va], "%s is %d B, over its 0x%X" % (_n, len(_b), LIMITS[_va])

HOOKS = [
    (E_SITE, E_VAN, b"\xE9" + struct.pack("<i", PR_ROUND - (E_SITE + 5)) + b"\x90"),
    (U_SITE, R.call_to(U_SITE, EXEC_ROUND), R.call_to(U_SITE, PR_UNIT)),
]
INTERIOR = [(E_SITE, E_SITE + len(E_VAN), *FN_ROUND)]


def check_pic():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    ok = {R.ISCLASS, R.GETABILITY, EXEC_ROUND, E_RESUME, PR_TYPE, PR_LINE}
    for name, va, blob in CAVES:
        ins = list(md.disasm(blob, va))
        assert sum(len(x.bytes) for x in ins) == len(blob), "%s does not disassemble whole" % name
        for i, x in enumerate(ins):
            if x.mnemonic == "call" and x.op_str == hex(x.address + 5):
                assert ins[i + 1].op_str == "edi" and \
                    int(ins[i + 2].op_str.split(",")[1], 16) == x.address + 5, name
                continue
            if x.mnemonic == "call" or x.mnemonic.startswith("j"):
                if x.op_str.startswith("dword"):
                    continue
                t = int(x.op_str, 16)
                assert t in ok or va <= t < va + len(blob), "%s -> %08X" % (name, t)
            for m in re.finditer(r"\[(\w+) \+ (0x55[0-9a-f]{6})\]", x.op_str):
                assert m.group(1) == "edi", "DLL address off %s at %08X" % (m.group(1), x.address)
            assert not re.search(r"\[0x55[0-9a-f]{6}\]", x.op_str), "absolute DLL operand at %08X" % x.address


check_pic()

if __name__ == "__main__":
    run("build_autocombat_ranks_ai", HOOKS, CAVES, SLOT, INTERIOR)
