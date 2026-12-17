#!/usr/bin/env python
r"""
build_army_mp_cap.py -- party movement is no longer shown or planned as at most 50.
AoWEPACK.dpl, four in-place edits, no cave.  Owner's report 2026-11-29: the Party panel's
movement boxes and the planned move path stop at 50 when units have more.
Applied 2026-11-29; build_relocfix.py --audit total 0; a hidden copy launched to the main menu.

WHERE THE 50 COMES FROM (vanilla)
  Four "smallest movement in the group" routines start their running minimum at 50 (0x32):
    TArmy.MovePoints  @0x5578D8D0  movement left    `mov byte [esp],0x32` @0x5578D8F9
    TArmy.Moves       @0x5578D95C  maximum movement `mov byte [esp],0x32` @0x5578D985
    TAIGroup.GetMovePointsMin @0x557373C4  `mov edi,0x32` @0x557373C9  (AI strategic groups)
    TAIGroup.GetMovesMin      @0x55737418  `mov edi,0x32` @0x5573741D
  then take the minimum over the units, so a group whose every unit has more than 50 reads 50.
  Vanilla never noticed: its hero ceiling (THero.GetMoves @0x557885C0, `cmp dx,0x32`) was also
  50, and no unit came near it.  Ziggurat's hero ceiling is 80 (an early edit no script records;
  build_hero_clamps.py shows it, never writes it), Haste adds 8 above that (build_haste_moves.py,
  clamp 127), and medals and items add more (build_medal_hpmv.py, build_item_hpmv.py).

WHAT READ THE 50
  Party panel (AoWz.exe imports TArmy.MovePoints, nothing else here):
    0x4054D8 (mask 0xFF) and 0x406630 (the selection) -- the party totals;
    0x4055D0, 0x4056D1 ... 0x405CD7 (mask 1 << slot) -- the box under each portrait.
  Planned path: TMoveSettings +0x18 is the movement of every turn after the first, written from
    TArmy.Moves by TSelectedArmy.Update 0x557936B6, SetSelection 0x557924B8 and AddMoveArmy
    0x557923C7.  TMoveSelector.ShowMovePaths numbers the later turns with
    (cost - [+0x14] - 1) / [+0x18] + 1 (0x557645F0), so turn 2 onwards was planned at 50 a turn.
    +0x14, the first turn, is build_patch.py's per-unit reach (TrueReachPos 0x5580D75A) once
    CalculateMovePath has run; SetSelection and AddMoveArmy write it from TArmy.MovePoints, i.e.
    at most 50, until the path is planned again.
  build_chasm_climb.py's k_cost prices a Mountaineering climb from TArmy.MovePoints (m0) and
    TArmy.Moves (M), so its turn ends were placed at 50 a turn too.
  TMoveArmyTE.Validate 0x55747DB9: the road-gold check for a road-building move counted only the
    first 50 points of the path.
  The AI: TAIMoveExecuterControl.CreateMove, TAdjacentMEC.CalculateMoves, TTransportMEC (its
    path-search limit [settings+0x98], default 0xFFF), the independents' guard and patrol states,
    and the AI groups' reach and days-to-target estimates (GetCooperateMoveDays,
    ValidateTargetOverlap, GetRequiredSuperiority, ValidRecruitmentGroup, ...).

WHAT NEVER READ IT -- real movement was not capped
  Each unit's own movement is a signed byte refilled to its own maximum (TUnit/THero
  SetMovePoints clamp to GetMoves, up to 127), and the move a player orders is cut to
  build_patch.py's per-unit TrueReachPos in TMoveArmyTE.Setup 0x55747B01 and MoveArmyEx
  0x5574A36E, which read each unit's own movement.  The path search (TMoveControl) never reads an
  army's movement.  So a fast party already walked its full distance; it was shown and planned
  short.

THE EDITS
  TArmy pair: the start value 0x32 -> 0x7F, the largest a unit's movement byte can hold, so the
  minimum is the slowest unit's.  The routine's own "no units selected" answer was 50 and is now
  127 (mask 0 still returns 0).  The callers checked never ask for no units: the panel asks only
  for occupied slots ([slot+0x84] != -1), the rest pass the army's own selection.
      0x5578D8F9  c6 04 24 32 -> c6 04 24 7f
      0x5578D985  c6 04 24 32 -> c6 04 24 7f
  TAIGroup pair: an empty group (no units) must keep answering 50, since the AI divides distances
  by it.  The start stays 50; once the group has a unit it becomes 127.  `cmp ebx,0` after
  `dec ebx` is redundant (dec sets SF/OF the same way for a count >= 0), and its 3 bytes hold
  `push 0x7f / pop edi`:
      0x557373D7  4b 83 fb 00 7c 32 -> 4b 7c 35 6a 7f 5f   (dec ebx / jl 0x5573740F / push 7F / pop edi)
      0x5573742B  4b 83 fb 00 7c 32 -> 4b 7c 35 6a 7f 5f   (dec ebx / jl 0x55737463 / push 7F / pop edi)
  No jump in either function lands inside the 6 bytes (checked by the run), no .reloc entry
  under any site, no absolute address written: position-independent as it stands.

RNG: none.  No draw added, removed or moved.

COUPLINGS
  build_patch.py's TrueReachPos already gave the true first turn; this makes the later turns and
  the panel agree with it.  Undoing this script leaves that cave as it was.
  build_chasm_climb.py's wait-out climb cost is r + M with r < 4.  With M up to 127 that could
  reach 130, and a path stores each step's cost as a signed byte (TMovepath.PosToMovePoints
  0x55763914 `movsx`).  That script caps it at 127 since 2026-12-06.

Unproven: a three-digit number in the box under a portrait has not been seen in the game; the
AI's plans for fast groups change (they now reach as far as the units can).

    python build_scripts/build_army_mp_cap.py            dry run + state
    python build_scripts/build_army_mp_cap.py --apply
    python build_scripts/build_army_mp_cap.py --undo

Unlike aowepack_patch.run() on its own, --apply and --undo refuse while an AoW exe runs from the
live folders (the owner may be playing or editing); a copy running under /tmp is left alone.
"""
import os, sys
sys.dont_write_bytecode = True
import aowepack_patch as P

TARMY_MP = 0x5578D8D0
TARMY_MOVES = 0x5578D95C
AIG_MP = 0x557373C4
AIG_MOVES = 0x55737418

hooks = [
    (0x5578D8F9, bytes.fromhex("c6042432"), bytes.fromhex("c604247f")),
    (0x5578D985, bytes.fromhex("c6042432"), bytes.fromhex("c604247f")),
    (0x557373D7, bytes.fromhex("4b83fb007c32"), bytes.fromhex("4b7c356a7f5f")),
    (0x5573742B, bytes.fromhex("4b83fb007c32"), bytes.fromhex("4b7c356a7f5f")),
]
interior = [
    (0x5578D8F9, 0x5578D8FD, TARMY_MP, TARMY_MOVES),
    (0x5578D985, 0x5578D989, TARMY_MOVES, 0x5578D9E8),
    (0x557373D7, 0x557373DD, AIG_MP, AIG_MOVES),
    (0x5573742B, 0x55737431, AIG_MOVES, 0x5573746C),
]


def self_check():
    """The rewritten AI bytes decode as intended and keep the original jl targets."""
    for va, _old, new in hooks[2:]:
        assert P.asm("dec ebx", va) == new[:1]
        jl_target = va + 3 + new[2]
        assert P.asm("jl 0x%x; push 0x7f; pop edi" % jl_target, va + 1) == new[1:], hex(va)
        assert jl_target == va + 6 + 0x32, "jl target moved at %08X" % va


def live_aow():
    """AoW exes running from anywhere but /tmp: the owner's game or editor."""
    if os.name == "nt":
        return []
    return ["%s.exe (pid %d)" % (n, pid) for n in P.AOW_PROCS
            for pid, scratch in P._linux_aow_pids(n + ".exe") if not scratch]


if __name__ == "__main__":
    self_check()
    if ("--apply" in sys.argv or "--undo" in sys.argv):
        running = live_aow()
        if running:
            sys.exit("ABORT: close these first (this script never stops them): " + ", ".join(running))
    P.run("build_army_mp_cap", hooks, [], (hooks[0][0], hooks[0][0]), interior)
