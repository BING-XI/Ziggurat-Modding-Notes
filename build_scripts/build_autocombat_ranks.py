#!/usr/bin/env python
r"""
build_autocombat_ranks.py -- ranks in auto-combat: a front line engages enemy melee units and keeps
them off its back rank.  AoWEPACK.dpl.  Owner's design and rulings 2026-12-10
(Zig notes/01-combat-maths.md §15).

THE RULE
    Ranks.  A unit starts in the back rank when it is a hero (leaders included), or has an
        enabled ranged attack (any TRangedAttackAbility except a TBreathAbility, so the five
        breaths and Flame Throwing do not count), or Spell Casting.  Healing does not count.  All
        other units start in the front rank.  A back-rank unit that strikes in melee or uses a
        hostile touch steps into the front rank for the rest of the battle; retaliating does not
        count.
    The front line.  At the start of each round, each side's front line has a strength: the total
        movement points (TCombatUnit.GetMoves: Haste's +8 and Lethargy's halving count) of its
        standing front-rank units that are not flying and not locked (asleep, stunned, webbed,
        entangled, frozen: TCombatUnit.GetLocked).  The enemy's front-rank units that are not
        flying and not locked are then taken in random order, and each one whose movement points
        fit in the strength left is engaged, and its movement points come off the strength.  So a
        26-MP infantryman cannot engage a 36-MP cavalryman, two can, and with equal movement points
        X front-rank units engage X enemy units.  The strength left over is shared across the side.
    Engaged units.  An engaged unit's melee and touch attacks may target only enemy front-rank
        units, unless it cannot harm any of them (they are flyers, immune to it or behind standing
        walls), when it may attack the back rank too.  Units that are not engaged, flyers, ranged
        attacks and spells are unaffected.
    Walls.  The vanilla wall rule runs first and is unchanged (CanExecuteMelee / CanTouch).
    Manual combat is untouched: everything here is TFastCombat code.

THE LOG (the auto-combat window and Event History replays print these; owner 2026-12-10)
    "Archer steps forward to fight"   when a back-rank unit first strikes in melee or touches
    "The defenders' front line breaks, and their back rank is exposed" (or "attackers'")
                                      at a round start where a side that had a front line has none
                                      left (strength 0) while a back-rank unit of it still stands.
                                      Re-armed when the side has a front line again (a back-rank
                                      unit steps forward, a locked unit recovers).

STATE -- the five spare bits of TFastCombatUnit +0x60 (vanilla uses bits 0-2 only: 1 outside the
walls, 2 siege registration, 4 has attacked; fieldrefs.py +0x60 on 2026-12-10 found no other
writer in AoWEPACK, caves included)
    0x08  FORWARD    stepped forward; set only by TMoveWallCA mode 2, so the battle's action log
                     and every replay carry it
    0x10  ENGAGED    engaged by the enemy front line this round (rk_round)
    0x20  BACK       back-rank type this round (rk_round, from the unit's abilities)
    0x40  HADLINE    on every unit of a side once that side had a front line (rk_expose)
    0x80  ANNOUNCED  on every unit of a side once its broken front line was recorded (rk_expose)
    A unit is in the back rank while (flags & 0x28) == 0x20.

TMoveWallCA's new modes.  Vanilla executes modes 0 (move outside the walls) and 1 (back inside);
its Execute does nothing for any other value, ReadWrite stores +0xC (unit id) and +0xD (mode), and
Play calls Execute.  So the two new modes are saved with the battle, replayed by the window and
Event History, and inert in a build without this script.
    mode 2  step forward: Execute sets FORWARD on the unit; Play prints "<name> steps forward to fight"
    mode 3  front line broken: Execute changes nothing; Play prints the breaks line for the side of
            the unit named by +0xC (a standing back-rank unit of the broken side)

SITES (bytes asserted by aowepack_patch.run)
    R  0x55744859  TFastCombat.ExecuteCombatRound, after `call [vmt+0x7C]` (NewRound):
                   `mov byte [ebp-5],1; mov dl,1` (6 B) -> `call rk_round; nop`.  rk_round sets
                   BACK, clears ENGAGED, sums each side's strength, records a broken front line
                   (rk_expose) and draws the engaged units; it then re-issues the displaced
                   instructions.
    F  0x5574441D  TFastCombatUnit.fcExecute, `call TFastCombatCommandList.Sort` -> rk_filter, which
                   removes an ENGAGED unit's melee/touch commands against enemy back-rank units when
                   it has one against an enemy front-rank unit, then tail-jumps to Sort.  The list
                   therefore never empties (vanilla reads command 0 right after Sort).
    S  0x55744454  fcExecute, `call TAbilityControl.GetAbility` for the chosen command -> rk_step,
                   which returns the same ability and, when a back-rank unit's chosen command is a
                   melee strike (TStrikeAbility) or touch (TTouchAbility) at an enemy unit, first
                   executes TMoveWallCA(unit id, mode 2).  The phase test at 0x5574442E has already
                   passed, so the command runs.
    M  0x5572A4C6  TMoveWallCA.Execute, `cmp byte [ebx+0xD],1; jne` (6 B) -> jmp rk_mw: mode 2 sets
                   FORWARD on a TFastCombatUnit; other modes run vanilla.
    P  0x5572A4E0  TMoveWallCA.Play, `mov edx,[edx+8]; mov ecx,[eax]` (5 B) -> jmp rk_play: modes 2
                   and 3 run Execute as vanilla does, then print their line through
                   build_combatlog_lib.py's cl_name / cl_emit_replay; other modes rejoin at
                   0x5572A4E5.  The viewer calls Play once per action (it returns 0 at once), and a
                   slider seek re-runs Execute only, so a line is never printed twice.

RANDOMNESS
    P2 COMBAT RAW: the host, TFastCombat.ExecuteCombatRound, is auto-resolve code after
    TCombat.Execute's anchor (12-re-toolchain.md §4.4); System.@RandInt through thunk 0x55701080.
    One draw per candidate per side per round, unconditionally (a partial Fisher-Yates walk), so
    the count depends only on replicated battle state.  ExecuteCombatRound never runs in a replay.
    The two recorded actions draw nothing.

PERFORMANCE
    rk_round reads each unit's ability bits once a round (about 0xCE GetAbilityEnabled calls per
    unit); rk_filter and rk_step only read the flag bits.

CAVES -- slot 0x558A4000-0x558A4FFF, exclusive; entries pinned (table in __main__ order below).
PIC: one call/pop/sub anchor into EDI per entry, DLL addresses as [edi + VA], rel32 calls.
rk_type / rk_line / rk_cmdkind / rk_expose expect EDI = the delta.  Literals are LStr constants
(refcount -1) in the slot.

COUPLINGS
    * Needs build_combatlog_lib.py (cl_name 0x5589AC10, cl_emit_replay 0x5589AC08): --apply aborts
      without it, and the lib's --undo refuses while these calls exist.  Undo this script first.
    * fcExecute also carries build_razebattle_tower.py's / build_flight_fall.py's flee gate at
      0x557444A9; TFastCombat.Execute carries build_autocombat_roundcap.py's 0x55744A69.  No overlap.
    * build_combatlog_replays.py wraps every Play at the viewer's dispatch 0x55729672; TMoveWallCA is
      not in its class table, so its wrapper passes the call through.
    * build_autocombat_ranks_ai.py applies the same rule to the AI's battle estimate
      (TCombatPredictor) with its own copy of rk_type; keep the two rank definitions in step.
    * The rank definition reads class VMTs (THero, TSpellCastingAbility, TRangedAttackAbility,
      TBreathAbility, TStrikeAbility, TTouchAbility).  A new ranged attack built with the ranged
      ctor 0x5576ED48 is covered automatically; a new melee ability of another class is not.

UNPROVEN (not tested in game; launch-proved only)
    The engaged units' target choice, the two log lines in a replay, and that no other code reads
    the five new bits.  A unit summoned mid-round counts as front rank until the next round.

Usage:
    python build_scripts/build_autocombat_ranks.py            # dry run
    python build_scripts/build_autocombat_ranks.py --dis      # + disassemble the caves
    python build_scripts/build_autocombat_ranks.py --apply
    python build_scripts/build_autocombat_ranks.py --undo     # hooks vanilla, slot zeroed
"""
import re
import struct
import sys

sys.dont_write_bytecode = True
from aowepack_patch import asm, run

SLOT = (0x558A4000, 0x558A5000)

# engine routines (rel32 targets)
ISCLASS = 0x557010C0           # System.@IsClass thunk: eax obj, edx class -> al
RANDINT = 0x55701080           # System.@RandInt thunk: eax n -> 0..n-1
GETABILITY = 0x557501C0        # TAbilityControl.GetAbility: eax control, edx id -> ability / nil
GETSIDE = 0x55726660           # TCombatObject.GetSide: eax obj -> al
GETMOVES = 0x55724FE0          # TCombatUnit.GetMoves: eax unit -> eax (signed, Lethargy applied)
DATA_COUNT = 0x55728BEC        # TCombatData.GetCount: eax data -> eax
DATA_OBJ = 0x55728BF8          # TCombatData.GetObjects: eax data, edx i -> eax
CMD_COUNT = 0x557439EC         # TFastCombatCommandList.GetCount
CMD_GET = 0x557439E0           # TFastCombatCommandList.GetCommands: eax list, edx i
CMD_DELETE = 0x55743A00        # TFastCombatCommandList.Delete: eax list, edx i
CMD_SORT = 0x55743A30          # TFastCombatCommandList.Sort
CA_CREATE = 0x557298B4         # TCombatAction.Create: eax class, dl 1, ecx 0
EXEC_CA = 0x55727224           # TCombat.ExecuteCombatAction: eax combat, edx action
FINDID = 0x55728C68            # TCombatData.FindID: eax data, edx id -> object / nil
LSTRCAT3 = 0x55701190          # System.@LStrCat3: eax @dest, edx s1, ecx s2
LSTRARRAYCLR = 0x55701148      # System.@LStrArrayClr: eax @first, edx count
CL_EMIT_REPLAY = 0x5589AC08    # build_combatlog_lib.py: eax = LStr value -> the log window's memo
CL_NAME = 0x5589AC10           # build_combatlog_lib.py: eax = combat object, edx = @dest LStr

# data and class VMTs, read through the EDI delta
AOWHSSET = 0x558FA044          # AoWE.AoWHSSet variable; ability control at +0x80
VMT_FCU = 0x5571D4BC           # TFastCombatUnit
VMT_HERO = 0x55711FEC          # THero (TLeader inherits it)
VMT_SPELLCAST = 0x55722B30     # TSpellCastingAbility
VMT_RANGED = 0x5571E8D4        # TRangedAttackAbility
VMT_BREATH = 0x5571EC0C        # TBreathAbility (the five breaths, Flame Throwing)
VMT_STRIKE = 0x5571E668        # TStrikeAbility
VMT_TOUCH = 0x5571EF48         # TTouchAbility
VMT_MOVEWALL = 0x55716880      # TMoveWallCA

F_FORWARD, F_ENGAGED, F_BACK, F_HADLINE, F_ANNOUNCED = 0x08, 0x10, 0x20, 0x40, 0x80
MODE_STEP, MODE_BROKEN = 2, 3

# sites
R_SITE, R_VAN = 0x55744859, bytes.fromhex("c645fb01b201")
F_SITE = 0x5574441D
S_SITE = 0x55744454
M_SITE, M_VAN = 0x5572A4C6, bytes.fromhex("807b0d01750d")
M_OUT, M_MODE1 = 0x5572A4D9, 0x5572A4CC
FN_ROUND = (0x5574482C, 0x55744A0C)        # TFastCombat.ExecuteCombatRound
FN_MOVEWALL = (0x5572A4A0, 0x5572A4DC)     # TMoveWallCA.Execute

# fixed entry points inside the slot
MW, STEP, FILTER, ROUND = 0x558A4000, 0x558A4080, 0x558A4200, 0x558A4400
TYPE, LINE, CMDKIND = 0x558A4800, 0x558A4900, 0x558A4980
PLAY, EXPOSE, LITS = 0x558A4A00, 0x558A4B00, 0x558A4D00
LIMITS = {MW: 0x80, STEP: 0x180, FILTER: 0x200, ROUND: 0x400, TYPE: 0x100, LINE: 0x80, CMDKIND: 0x80,
          PLAY: 0x100, EXPOSE: 0x200, LITS: 0x100}
P_SITE, P_VAN, P_RESUME = 0x5572A4E0, bytes.fromhex("8b52088b08"), 0x5572A4E5
FN_PLAY = (0x5572A4E0, 0x5572A4EC)         # TMoveWallCA.Play

TEXT_STEP = b" steps forward to fight"
TEXT_BROKEN = (b"The attackers' front line breaks, and their back rank is exposed",
               b"The defenders' front line breaks, and their back rank is exposed")


def lstr(text):
    """An LStr constant: refcount -1, length, text, NUL; the value points at the text."""
    b = struct.pack("<iI", -1, len(text)) + text + b"\0"
    return b + b"\0" * (-len(b) % 4)


def literals():
    blob, vals = b"", []
    for t in (TEXT_STEP,) + TEXT_BROKEN:
        vals.append(LITS + len(blob) + 8)
        blob += lstr(t)
    return blob, vals


LIT_BLOB, (LIT_STEP, LIT_ATT, LIT_DEF) = literals()


def anchor(at):
    return f"call 0x{at + 5:X}\npop edi\nsub edi, 0x{at + 5:X}\n"


def with_anchor(pre, post, va):
    """Assemble pre + anchor + post.  The anchor's length does not depend on its own address, so
    a first pass finds where the anchor's call lands and a second pass uses that address."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    first = asm(pre + anchor(va) + post, va)
    at = None
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(first, va))
    for i, x in enumerate(ins[:-1]):
        if x.mnemonic == "call" and ins[i + 1].mnemonic == "pop" and ins[i + 1].op_str == "edi":
            at = x.address
            break
    assert at is not None, "anchor not found"
    out = asm(pre + anchor(at) + post, va)
    assert len(out) == len(first)
    return out


def rk_type(va):
    """eax = TAbstractUnit (nil allowed) -> eax 1 when it belongs in the back rank."""
    return asm(f"""
        push ebx
        push esi
        push ebp
        mov  esi, eax
        xor  ebp, ebp
        test esi, esi
        jz   t_out
        lea  edx, [edi + 0x{VMT_HERO:X}]
        call 0x{ISCLASS:X}
        test al, al
        jnz  t_yes
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x158]
        mov  ebx, eax
    t_loop:
        dec  ebx
        js   t_out
        mov  eax, esi
        mov  edx, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        jz   t_loop
        mov  eax, dword ptr [edi + 0x{AOWHSSET:X}]
        mov  eax, dword ptr [eax + 0x80]
        mov  edx, ebx
        call 0x{GETABILITY:X}
        test eax, eax
        jz   t_loop
        push eax
        lea  edx, [edi + 0x{VMT_SPELLCAST:X}]
        call 0x{ISCLASS:X}
        test al, al
        pop  eax
        jnz  t_yes
        push eax
        lea  edx, [edi + 0x{VMT_RANGED:X}]
        call 0x{ISCLASS:X}
        test al, al
        pop  eax
        jz   t_loop
        lea  edx, [edi + 0x{VMT_BREATH:X}]
        call 0x{ISCLASS:X}
        test al, al
        jnz  t_loop
    t_yes:
        mov  ebp, 1
    t_out:
        mov  eax, ebp
        pop  ebp
        pop  esi
        pop  ebx
        ret
    """, va)


def rk_line(va):
    """eax = combat object -> al 1 when it is a standing front-line unit: a TFastCombatUnit that
    is enabled, not locked, in the front rank and not flying."""
    return asm(f"""
        push esi
        mov  esi, eax
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   l_no
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        jz   l_no
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x64]
        test al, al
        jnz  l_no
        mov  al, byte ptr [esi + 0x60]
        and  al, 0x{F_FORWARD | F_BACK:X}
        cmp  al, 0x{F_BACK:X}
        je   l_no
        mov  eax, esi
        mov  edx, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xA8]
        test al, al
        jnz  l_no
        mov  al, 1
        pop  esi
        ret
    l_no:
        xor  eax, eax
        pop  esi
        ret
    """, va)


def rk_cmdkind(va):
    """eax = command, bl = the attacker's side -> al 0 (not a melee or touch attack on an enemy
    unit), 1 (on an enemy front-rank unit), 2 (on an enemy back-rank unit)."""
    return asm(f"""
        push esi
        push ebp
        mov  esi, eax
        mov  edx, dword ptr [esi + 4]
        test edx, edx
        js   k_no
        mov  eax, dword ptr [edi + 0x{AOWHSSET:X}]
        mov  eax, dword ptr [eax + 0x80]
        call 0x{GETABILITY:X}
        test eax, eax
        jz   k_no
        mov  ebp, eax
        lea  edx, [edi + 0x{VMT_STRIKE:X}]
        call 0x{ISCLASS:X}
        test al, al
        jnz  k_melee
        mov  eax, ebp
        lea  edx, [edi + 0x{VMT_TOUCH:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   k_no
    k_melee:
        mov  ebp, dword ptr [esi + 0x18]
        mov  eax, ebp
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   k_no
        mov  eax, ebp
        call 0x{GETSIDE:X}
        cmp  al, bl
        je   k_no
        mov  al, byte ptr [ebp + 0x60]
        and  al, 0x{F_FORWARD | F_BACK:X}
        cmp  al, 0x{F_BACK:X}
        mov  eax, 1
        jne  k_out
        mov  eax, 2
        jmp  k_out
    k_no:
        xor  eax, eax
    k_out:
        pop  ebp
        pop  esi
        ret
    """, va)


def rk_mw(va):
    """TMoveWallCA.Execute, after FindID: EBX = the action, ESI = the unit (nil allowed)."""
    pre = f"""
        cmp  byte ptr [ebx + 0xD], {MODE_STEP}
        jne  m_van
        test esi, esi
        jz   m_done
        push edi
    """
    post = f"""
        mov  eax, esi
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        pop  edi
        test al, al
        jz   m_done
        or   byte ptr [esi + 0x60], 0x{F_FORWARD:X}
    m_done:
        jmp  0x{M_OUT:X}
    m_van:
        cmp  byte ptr [ebx + 0xD], 1
        jne  0x{M_OUT:X}
        jmp  0x{M_MODE1:X}
    """
    return with_anchor(pre, post, va)


def rk_step(va):
    """Replaces fcExecute's `call GetAbility` for the chosen command.  ESI = the unit,
    [esp+4] at entry = the command."""
    pre = f"""
        call 0x{GETABILITY:X}
        pushad
    """
    post = f"""
        mov  ebx, eax
        test ebx, ebx
        jz   s_out
        mov  eax, esi
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   s_out
        mov  al, byte ptr [esi + 0x60]
        and  al, 0x{F_FORWARD | F_BACK:X}
        cmp  al, 0x{F_BACK:X}
        jne  s_out
        mov  eax, ebx
        lea  edx, [edi + 0x{VMT_STRIKE:X}]
        call 0x{ISCLASS:X}
        test al, al
        jnz  s_melee
        mov  eax, ebx
        lea  edx, [edi + 0x{VMT_TOUCH:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   s_out
    s_melee:
        mov  eax, dword ptr [esp + 0x24]
        mov  ebp, dword ptr [eax + 0x18]
        mov  eax, ebp
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   s_out
        mov  eax, ebp
        call 0x{GETSIDE:X}
        mov  bl, al
        mov  eax, esi
        call 0x{GETSIDE:X}
        cmp  al, bl
        je   s_out
        lea  eax, [edi + 0x{VMT_MOVEWALL:X}]
        xor  ecx, ecx
        mov  dl, 1
        call 0x{CA_CREATE:X}
        mov  ebx, eax
        mov  al, byte ptr [esi + 0xC]
        mov  byte ptr [ebx + 0xC], al
        mov  byte ptr [ebx + 0xD], {MODE_STEP}
        mov  edx, ebx
        mov  eax, dword ptr [esi + 8]
        call 0x{EXEC_CA:X}
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2C]
    s_out:
        popad
        ret
    """
    return with_anchor(pre, post, va)


def rk_filter(va):
    """Replaces fcExecute's `call Sort`: EAX = the command list, ESI = the unit."""
    pre = "pushad\n"
    post = f"""
        mov  ebp, eax
        mov  esi, dword ptr [ebp + 4]
        mov  eax, esi
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   f_out
        test byte ptr [esi + 0x60], 0x{F_ENGAGED:X}
        jz   f_out
        mov  eax, esi
        call 0x{GETSIDE:X}
        mov  bl, al
        mov  eax, ebp
        call 0x{CMD_COUNT:X}
        mov  esi, eax
    f_p1:
        dec  esi
        js   f_out
        mov  eax, ebp
        mov  edx, esi
        call 0x{CMD_GET:X}
        call 0x{CMDKIND:X}
        cmp  al, 1
        jne  f_p1
        mov  eax, ebp
        call 0x{CMD_COUNT:X}
        mov  esi, eax
    f_p2:
        dec  esi
        js   f_out
        mov  eax, ebp
        mov  edx, esi
        call 0x{CMD_GET:X}
        call 0x{CMDKIND:X}
        cmp  al, 2
        jne  f_p2
        mov  eax, ebp
        mov  edx, esi
        call 0x{CMD_DELETE:X}
        jmp  f_p2
    f_out:
        popad
        jmp  0x{CMD_SORT:X}
    """
    return with_anchor(pre, post, va)


def rk_round(va):
    """Called from ExecuteCombatRound after NewRound; the caller's [ebp-4] is the TFastCombat.
    Locals: -4 data, -8 count, -0xC strength side 0, -0x10 strength side 1, -0x14 scratch,
    -0x18 candidates, -0x1C strength left, -0x20 side being engaged, -0x220 candidate array (128)."""
    pre = """
        pushad
        mov  eax, dword ptr [ebp - 4]
        push ebp
        mov  ebp, esp
        sub  esp, 0x220
    """
    post = f"""
        mov  eax, dword ptr [eax + 0xC]
        mov  dword ptr [ebp - 4], eax
        call 0x{DATA_COUNT:X}
        mov  dword ptr [ebp - 8], eax

        xor  ebx, ebx
    r1:
        cmp  ebx, dword ptr [ebp - 8]
        jge  r1_done
        mov  eax, dword ptr [ebp - 4]
        mov  edx, ebx
        call 0x{DATA_OBJ:X}
        mov  esi, eax
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   r1_next
        and  byte ptr [esi + 0x60], 0x{0xFF & ~(F_ENGAGED | F_BACK):X}
        mov  eax, dword ptr [esi + 0x4C]
        call 0x{TYPE:X}
        test al, al
        jz   r1_next
        or   byte ptr [esi + 0x60], 0x{F_BACK:X}
    r1_next:
        inc  ebx
        jmp  r1
    r1_done:

        xor  eax, eax
        mov  dword ptr [ebp - 0xC], eax
        mov  dword ptr [ebp - 0x10], eax
        xor  ebx, ebx
    r2:
        cmp  ebx, dword ptr [ebp - 8]
        jge  r2_done
        mov  eax, dword ptr [ebp - 4]
        mov  edx, ebx
        call 0x{DATA_OBJ:X}
        mov  esi, eax
        call 0x{LINE:X}
        test al, al
        jz   r2_next
        mov  eax, esi
        call 0x{GETMOVES:X}
        test eax, eax
        jle  r2_next
        mov  dword ptr [ebp - 0x14], eax
        mov  eax, esi
        call 0x{GETSIDE:X}
        mov  edx, dword ptr [ebp - 0x14]
        test al, al
        jnz  r2_s1
        add  dword ptr [ebp - 0xC], edx
        jmp  r2_next
    r2_s1:
        add  dword ptr [ebp - 0x10], edx
    r2_next:
        inc  ebx
        jmp  r2
    r2_done:
        mov  eax, dword ptr [ebp - 4]
        xor  edx, edx
        mov  ecx, dword ptr [ebp - 0xC]
        call 0x{EXPOSE:X}
        mov  eax, dword ptr [ebp - 4]
        mov  edx, 1
        mov  ecx, dword ptr [ebp - 0x10]
        call 0x{EXPOSE:X}

        mov  dword ptr [ebp - 0x20], 0
    r3_side:
        mov  eax, dword ptr [ebp - 0x10]
        cmp  dword ptr [ebp - 0x20], 0
        je   r3_b
        mov  eax, dword ptr [ebp - 0xC]
    r3_b:
        mov  dword ptr [ebp - 0x1C], eax
        mov  dword ptr [ebp - 0x18], 0
        xor  ebx, ebx
    r3c:
        cmp  ebx, dword ptr [ebp - 8]
        jge  r3c_done
        mov  eax, dword ptr [ebp - 4]
        mov  edx, ebx
        call 0x{DATA_OBJ:X}
        mov  esi, eax
        call 0x{LINE:X}
        test al, al
        jz   r3c_next
        mov  eax, esi
        call 0x{GETSIDE:X}
        movzx eax, al
        cmp  eax, dword ptr [ebp - 0x20]
        jne  r3c_next
        mov  eax, dword ptr [ebp - 0x18]
        cmp  eax, 0x80
        jge  r3c_next
        mov  dword ptr [ebp + eax*4 - 0x220], esi
        inc  dword ptr [ebp - 0x18]
    r3c_next:
        inc  ebx
        jmp  r3c
    r3c_done:

        xor  ebx, ebx
    r3w:
        cmp  ebx, dword ptr [ebp - 0x18]
        jge  r3w_done
        mov  eax, dword ptr [ebp - 0x18]
        sub  eax, ebx
        call 0x{RANDINT:X}
        add  eax, ebx
        lea  ecx, [ebp - 0x220]
        mov  edx, dword ptr [ecx + eax*4]
        mov  esi, dword ptr [ecx + ebx*4]
        mov  dword ptr [ecx + eax*4], esi
        mov  dword ptr [ecx + ebx*4], edx
        mov  esi, edx
        mov  eax, esi
        call 0x{GETMOVES:X}
        cmp  eax, 1
        jge  r3w_mp
        mov  eax, 1
    r3w_mp:
        cmp  dword ptr [ebp - 0x1C], 0
        jle  r3w_next
        cmp  eax, dword ptr [ebp - 0x1C]
        jg   r3w_next
        sub  dword ptr [ebp - 0x1C], eax
        or   byte ptr [esi + 0x60], 0x{F_ENGAGED:X}
    r3w_next:
        inc  ebx
        jmp  r3w
    r3w_done:
        inc  dword ptr [ebp - 0x20]
        cmp  dword ptr [ebp - 0x20], 2
        jl   r3_side

        mov  esp, ebp
        pop  ebp
        popad
        mov  byte ptr [ebp - 5], 1
        mov  dl, 1
        ret
    """
    return with_anchor(pre, post, va)


def rk_expose(va):
    """eax = TCombatData, edx = side, ecx = its front-line strength this round.  With a front line:
    every unit of the side gets HADLINE and loses ANNOUNCED.  Without one, when the side had a front
    line, has not been announced, and a back-rank unit of it is enabled: execute TMoveWallCA(that
    unit, mode 3) and mark the side ANNOUNCED.
    Locals at [esp]: +0 data, +4 side, +8 strength, +0xC a standing back-rank unit, +0x10 bits to
    set, +0x14 mask to keep."""
    return asm(f"""
        push ebx
        push esi
        push ebp
        sub  esp, 0x18
        mov  dword ptr [esp], eax
        mov  dword ptr [esp + 4], edx
        mov  dword ptr [esp + 8], ecx
        mov  dword ptr [esp + 0xC], 0
        xor  ebp, ebp
        call 0x{DATA_COUNT:X}
        mov  ebx, eax
    x_scan:
        dec  ebx
        js   x_scanned
        mov  eax, dword ptr [esp]
        mov  edx, ebx
        call 0x{DATA_OBJ:X}
        mov  esi, eax
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   x_scan
        mov  eax, esi
        call 0x{GETSIDE:X}
        movzx eax, al
        cmp  eax, dword ptr [esp + 4]
        jne  x_scan
        movzx eax, byte ptr [esi + 0x60]
        or   ebp, eax
        cmp  dword ptr [esp + 0xC], 0
        jne  x_scan
        mov  al, byte ptr [esi + 0x60]
        and  al, 0x{F_FORWARD | F_BACK:X}
        cmp  al, 0x{F_BACK:X}
        jne  x_scan
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        jz   x_scan
        mov  dword ptr [esp + 0xC], esi
        jmp  x_scan
    x_scanned:
        cmp  dword ptr [esp + 8], 0
        jle  x_none
        mov  dword ptr [esp + 0x10], 0x{F_HADLINE:X}
        mov  dword ptr [esp + 0x14], 0x{0xFF & ~F_ANNOUNCED:X}
        jmp  x_mark
    x_none:
        test ebp, 0x{F_HADLINE:X}
        jz   x_out
        test ebp, 0x{F_ANNOUNCED:X}
        jnz  x_out
        mov  esi, dword ptr [esp + 0xC]
        test esi, esi
        jz   x_out
        lea  eax, [edi + 0x{VMT_MOVEWALL:X}]
        xor  ecx, ecx
        mov  dl, 1
        call 0x{CA_CREATE:X}
        mov  ebp, eax
        mov  al, byte ptr [esi + 0xC]
        mov  byte ptr [ebp + 0xC], al
        mov  byte ptr [ebp + 0xD], {MODE_BROKEN}
        mov  edx, ebp
        mov  eax, dword ptr [esi + 8]
        call 0x{EXEC_CA:X}
        mov  eax, ebp
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2C]
        mov  dword ptr [esp + 0x10], 0x{F_ANNOUNCED:X}
        mov  dword ptr [esp + 0x14], 0xFF
    x_mark:
        mov  eax, dword ptr [esp]
        call 0x{DATA_COUNT:X}
        mov  ebx, eax
    x_mloop:
        dec  ebx
        js   x_out
        mov  eax, dword ptr [esp]
        mov  edx, ebx
        call 0x{DATA_OBJ:X}
        mov  esi, eax
        lea  edx, [edi + 0x{VMT_FCU:X}]
        call 0x{ISCLASS:X}
        test al, al
        jz   x_mloop
        mov  eax, esi
        call 0x{GETSIDE:X}
        movzx eax, al
        cmp  eax, dword ptr [esp + 4]
        jne  x_mloop
        mov  al, byte ptr [esi + 0x60]
        and  al, byte ptr [esp + 0x14]
        or   al, byte ptr [esp + 0x10]
        mov  byte ptr [esi + 0x60], al
        jmp  x_mloop
    x_out:
        add  esp, 0x18
        pop  ebp
        pop  esi
        pop  ebx
        ret
    """, va)


def rk_play(va):
    """TMoveWallCA.Play: eax = the action, edx = the TCombatViewer.  Modes 2 and 3 run Execute on
    the viewer's combat, then print their line; the others rejoin vanilla."""
    pre = f"""
        mov  cl, byte ptr [eax + 0xD]
        cmp  cl, {MODE_STEP}
        jb   p_van
        cmp  cl, {MODE_BROKEN}
        ja   p_van
        push ebx
        push esi
        push edi
        push ebp
        mov  ebx, eax
        mov  ebp, dword ptr [edx + 8]
        mov  edx, ebp
        mov  ecx, dword ptr [ebx]
        call dword ptr [ecx + 0x50]
    """
    post = f"""
        push 0
        push 0
        xor  edx, edx
        mov  dl, byte ptr [ebx + 0xC]
        mov  eax, dword ptr [ebp + 0xC]
        call 0x{FINDID:X}
        test eax, eax
        jz   p_clean
        mov  esi, eax
        cmp  byte ptr [ebx + 0xD], {MODE_BROKEN}
        je   p_broken
        mov  eax, esi
        lea  edx, [esp + 4]
        call 0x{CL_NAME:X}
        mov  eax, esp
        mov  edx, dword ptr [esp + 4]
        lea  ecx, [edi + 0x{LIT_STEP:X}]
        call 0x{LSTRCAT3:X}
        mov  eax, dword ptr [esp]
        call 0x{CL_EMIT_REPLAY:X}
        jmp  p_clean
    p_broken:
        mov  eax, esi
        call 0x{GETSIDE:X}
        lea  edx, [edi + 0x{LIT_ATT:X}]
        test al, al
        jz   p_side
        lea  edx, [edi + 0x{LIT_DEF:X}]
    p_side:
        mov  eax, edx
        call 0x{CL_EMIT_REPLAY:X}
    p_clean:
        mov  eax, esp
        mov  edx, 2
        call 0x{LSTRARRAYCLR:X}
        add  esp, 8
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        xor  eax, eax
        ret
    p_van:
        mov  edx, dword ptr [edx + 8]
        mov  ecx, dword ptr [eax]
        jmp  0x{P_RESUME:X}
    """
    return with_anchor(pre, post, va)


CAVES = [("rk_mw", MW, rk_mw(MW)), ("rk_step", STEP, rk_step(STEP)),
         ("rk_filter", FILTER, rk_filter(FILTER)), ("rk_round", ROUND, rk_round(ROUND)),
         ("rk_type", TYPE, rk_type(TYPE)), ("rk_line", LINE, rk_line(LINE)),
         ("rk_cmdkind", CMDKIND, rk_cmdkind(CMDKIND)), ("rk_play", PLAY, rk_play(PLAY)),
         ("rk_expose", EXPOSE, rk_expose(EXPOSE)), ("literals", LITS, LIT_BLOB)]
for _n, _va, _b in CAVES:
    assert len(_b) <= LIMITS[_va], "%s is %d B, over its 0x%X" % (_n, len(_b), LIMITS[_va])


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


HOOKS = [
    (R_SITE, R_VAN, call_to(R_SITE, ROUND) + b"\x90"),
    (F_SITE, call_to(F_SITE, CMD_SORT), call_to(F_SITE, FILTER)),
    (S_SITE, call_to(S_SITE, GETABILITY), call_to(S_SITE, STEP)),
    (M_SITE, M_VAN, b"\xE9" + struct.pack("<i", MW - (M_SITE + 5)) + b"\x90"),
    (P_SITE, P_VAN, b"\xE9" + struct.pack("<i", PLAY - (P_SITE + 5))),
]
INTERIOR = [(R_SITE, R_SITE + len(R_VAN), *FN_ROUND), (M_SITE, M_SITE + len(M_VAN), *FN_MOVEWALL),
            (P_SITE, P_SITE + len(P_VAN), *FN_PLAY)]


def check_pic():
    """Each cave: rel32 calls and jumps only to known engine routines, its own entries or the
    hook resumes; every DLL address is read off EDI (the anchor's delta)."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    ok = {ISCLASS, RANDINT, GETABILITY, GETSIDE, GETMOVES, DATA_COUNT, DATA_OBJ, CMD_COUNT,
          CMD_GET, CMD_DELETE, CMD_SORT, CA_CREATE, EXEC_CA, M_OUT, M_MODE1, TYPE, LINE, CMDKIND,
          FINDID, LSTRCAT3, LSTRARRAYCLR, CL_EMIT_REPLAY, CL_NAME, P_RESUME, EXPOSE}
    for name, va, blob in CAVES:
        if name == "literals":
            continue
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

def require_lib():
    """build_combatlog_lib.py's two entries must be its stubs (a 5-byte jmp padded with int3)."""
    import aowepack_patch as P
    d = open(P.TARGET, "rb").read()
    ok = all(d[P.va2off(d, va)] == 0xE9 and d[P.va2off(d, va) + 5:P.va2off(d, va) + 8] == b"\xCC" * 3
             for va in (CL_EMIT_REPLAY, CL_NAME))
    print("  build_combatlog_lib.py stubs: %s" % ("present" if ok else "MISSING"))
    if not ok and "--apply" in sys.argv[1:]:
        sys.exit("ABORT: apply build_combatlog_lib.py first")


if __name__ == "__main__":
    require_lib()
    run("build_autocombat_ranks", HOOKS, CAVES, SLOT, INTERIOR)
