#!/usr/bin/env python
r"""
build_ai_moveranged_guard.py -- the battle AI no longer stalls re-ordering a ranged unit onto an
occupied hex.  AoWTCPCK.dpl.  A vanilla defect: vanilla guards the same loop for walls and gates
only.

THE STALL (live capture 2026-11-02, a PBEM battle: the AI's Javelineer beside the owner's Warlord)
    TCAI.EvalBattle cycled 0 -> 1 -> 3 -> 4 -> 5 about five times a second for ever.  Each state 5
    issued one TCombatMoveTE for the Javelineer: path (15,30) <- (16,30), one step, onto the
    Warlord's hex.  TCombatMoveTE.DefaultMove refused it (next hex occupied, 0x408E5A), the unit
    kept its 4 moves, and the next cycle planned the same move.  Setting its moves to 0 by hand let
    the AI finish its turn.

THE VANILLA CHAIN (every step vanilla bytes)
    TaiMoveType (RTTI 0x4119A8): 0 aiMove, 1 aiTouch, 2 aiMelee, 3 aiRanged, 4 aiFake,
    5 aiMoveRanged, 6 aiWallTouch, 7 aiWallRanged.
    1. TCAI.CheckUnit offers aiRanged only to a unit with its full moves ([tcu+0x5C] ==
       TCombatUnit.GetMoves, VMT +0x94, 0x417CBC).  A ranged unit that has moved gets the
       aiMoveRanged walk at 0x417F7E instead, to path[0] of the path to its target, which is the
       target's own hex when nothing trims it.  Its first step only has to be affordable.
    2. EvalBattle state 5 (0x41A8A7) clips an aiMoveRanged walker's moves to the cost of reaching
       the destination, so a walk aimed at an occupied hex stops alongside with exactly the last
       step's cost left: 4 for the Javelineer.
    3. DefaultMove stops on an occupied next hex and leaves the moves alone (result 3, 0x408EB3
       records only the seated player's last position).
    4. The next cycle offers the same one-step walk.  Vanilla's guard for it, state 5 0x41A7CF..
       0x41A7F8: path count 2 (one step), aiMoveRanged, and a TCityWall (class id 0x220504) or
       TCityWallDoor (0x220506) on the destination -> [tcu+0x5C] := 0 and no move (0x41A9DD).
       A unit on the destination is not covered.

THE FIX -- one hook, one cave, inside vanilla's guard
    0x41A7E4  `83 7D A0 00 / 74 13` (cmp [ebp-0x60],0 / je 0x41A7FD; [ebp-0x60] = the wall/gate
              query) -> jmp cave_guard + nop.  No .reloc entry in the 6 bytes; no jump lands inside
              them (both state jump tables, 0x4181DB and 0x41A4E8, checked).
    cave_guard (zone 0x44B000..0x44B0FF) runs after vanilla's path-count and aiMoveRanged tests:
              a wall or gate -> vanilla's zero-moves exit 0x41A7EA.  Otherwise it fetches the
              destination field as vanilla does at 0x41A765 (combat map [0x46C064] +0x10,
              GetMapLevel(0), GetField(word [move+0x1C], word [move+0x1E])) and asks
              TAoWMapField.GetPlayer, the same test DefaultMove's next-hex check makes.  Not 0xFF
              -> 0x41A7EA, else 0x41A7FD (the move as before).
    So a one-step aiMoveRanged that DefaultMove would refuse ends the unit's moves instead, as
    vanilla does for a wall.  A friendly unit on the destination counts too: that step is refused
    the same way.

PIC: rel32 calls to the module's own import thunks (GetMapLevel 0x401E64, GetField 0x401E54,
GetPlayer 0x402894); the combat-map global through a call/pop anchor.  The module loads rebased
(0xEC0000 in the captured game).  No RNG: not a roll, no draw added or removed.  Surgical --undo.

Proved: --emulate (the cave rebased to 0xEC0000: wall, no field, empty hex, units of players 0
and 3 take the right exit; stack and callee-saved registers intact); --undo/--apply round trip
byte-identical; build_relocfix.py --audit 0; rng_audit.py --owners lists no new site; AoWz.exe
starts and stays up (launch_proof.py).

Unproven risk: aiMove (type 0) shares state 5's move code and is not covered, as vanilla's guard
does not cover it; no stall of that kind has been seen.

    python build_scripts/build_ai_moveranged_guard.py            dry run + state
    python build_scripts/build_ai_moveranged_guard.py --emulate  run the cave under unicorn
    python build_scripts/build_ai_moveranged_guard.py --apply
    python build_scripts/build_ai_moveranged_guard.py --undo
    python build_scripts/build_ai_moveranged_guard.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run

P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000

SLOT = (0x0044B000, 0x0044B100)
SITE = 0x0041A7E4                  # state 5: cmp [ebp-0x60],0 / je 0x41A7FD
VANILLA = bytes.fromhex("837da0007413")
ZERO_MOVES = 0x0041A7EA            # vanilla: [tcu+0x5C] := 0, jmp 0x41A9DD
MOVE_ON = 0x0041A7FD               # vanilla: build and send the move
FN = (0x00418170, 0x0041B270)      # TCAI.EvalBattle, for the interior-jump check
COMBAT_MAP = 0x0046C064            # TAoWCombatMap global (BSS)
GETMAPLEVEL = 0x00401E64           # HSEngine.TMapContainer.GetMapLevel thunk
GETFIELD = 0x00401E54              # HSEngine.TMapLevel.GetField thunk
GETPLAYER = 0x00402894             # AoWE.TAoWMapField.GetPlayer thunk
ANCHOR = SLOT[0] + 5               # the pop after the leading call

CAVES = [("cave_guard", SLOT[0], asm(f"""
        call {ANCHOR:#x}
        pop ecx
        cmp dword ptr [ebp-0x60], 0
        jne {ZERO_MOVES:#x}
        mov eax, dword ptr [ecx + {COMBAT_MAP - ANCHOR:#x}]
        mov eax, dword ptr [eax+0x10]
        xor edx, edx
        call {GETMAPLEVEL:#x}
        mov edx, dword ptr [ebp-0x20]
        movzx ecx, word ptr [edx+0x1e]
        movzx edx, word ptr [edx+0x1c]
        call {GETFIELD:#x}
        test eax, eax
        je {MOVE_ON:#x}
        call {GETPLAYER:#x}
        cmp al, 0xff
        jne {ZERO_MOVES:#x}
        jmp {MOVE_ON:#x}
    """, SLOT[0]))]
HOOKS = [(SITE, VANILLA, jmp_to(SITE, SLOT[0], len(VANILLA)))]
INTERIOR = [(SITE, SITE + len(VANILLA), FN[0], FN[1])]


def emulate():
    """Run cave_guard under unicorn with the module rebased to 0xEC0000, as in the captured game.
    The three thunks jump to stubs that record their arguments; the combat map, its container,
    the TaiMove and the frame are built in a heap region."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                                   UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                                   UC_X86_REG_EIP)
    BASE = 0x00EC0000
    rb = lambda va: va - P.IMAGE_BASE + BASE
    HEAP, STUBS, STACK = 0x20000000, 0x21000000, 0x30000000
    MAP, CONT, LEVEL, MOVE, FIELD, REC = (HEAP + o for o in (0x100, 0x200, 0x300, 0x400, 0x500, 0x600))
    FIELD_RET, PLAYER_RET = REC + 0x40, REC + 0x44
    stub_src = {
        GETMAPLEVEL: f"mov dword ptr [{REC:#x}], eax\nmov dword ptr [{REC + 4:#x}], edx\n"
                     f"inc dword ptr [{REC + 0x30:#x}]\nmov eax, {LEVEL:#x}\nret",
        GETFIELD: f"mov dword ptr [{REC + 8:#x}], eax\nmov dword ptr [{REC + 0xC:#x}], edx\n"
                  f"mov dword ptr [{REC + 0x10:#x}], ecx\ninc dword ptr [{REC + 0x34:#x}]\n"
                  f"mov eax, dword ptr [{FIELD_RET:#x}]\nret",
        GETPLAYER: f"mov dword ptr [{REC + 0x14:#x}], eax\ninc dword ptr [{REC + 0x38:#x}]\n"
                   f"mov eax, dword ptr [{PLAYER_RET:#x}]\nmov ecx, 0x5a5a5a5a\nmov edx, 0x5a5a5a5a\nret",
    }
    _n, cva, cblob = CAVES[0]
    # the cave assembled for its link VA is position-independent: the same bytes run rebased
    failures = []

    def scenario(label, wall, field, player, want):
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(BASE, 0x90000)
        for m in (HEAP, STUBS, STACK - 0x10000):
            uc.mem_map(m, 0x10000)
        uc.mem_write(rb(cva), cblob)
        stub_va = STUBS
        for thunk, src in stub_src.items():
            code = asm(src, stub_va)
            uc.mem_write(stub_va, code)
            uc.mem_write(rb(thunk), asm(f"jmp {stub_va:#x}", rb(thunk)))
            stub_va += 0x100
        uc.mem_write(rb(COMBAT_MAP), struct.pack("<I", MAP))
        uc.mem_write(MAP + 0x10, struct.pack("<I", CONT))
        uc.mem_write(MOVE + 0x1C, struct.pack("<HH", 15, 30))
        uc.mem_write(FIELD_RET, struct.pack("<I", FIELD if field else 0))
        uc.mem_write(PLAYER_RET, struct.pack("<I", 0xAB12CD00 | player))
        ebp = STACK - 0x800
        uc.mem_write(ebp - 0x60, struct.pack("<I", wall))
        uc.mem_write(ebp - 0x20, struct.pack("<I", MOVE))
        regs = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333,
                UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: ebp - 0x200, UC_X86_REG_EAX: MOVE}
        for r, v in regs.items():
            uc.reg_write(r, v)
        exits = {rb(ZERO_MOVES): "zero", rb(MOVE_ON): "move"}
        got = []

        def on_code(u, addr, size, _ud):
            if addr in exits:
                got.append(exits[addr])
                u.emu_stop()
        uc.hook_add(UC_HOOK_CODE, on_code)
        uc.emu_start(rb(cva), 0, count=200)
        rec = struct.unpack("<15I", uc.mem_read(REC, 0x3C))
        calls = rec[12:15]
        ok = got == [want]
        for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP):
            if uc.reg_read(r) != regs[r]:
                ok = False
                got.append("register %d clobbered" % r)
        if wall:
            ok = ok and calls == (0, 0, 0)
        else:
            ok = ok and rec[0] == CONT and rec[1] == 0 and rec[2] == LEVEL
            ok = ok and (rec[3], rec[4]) == (15, 30)
            ok = ok and calls[:2] == (1, 1) and calls[2] == (1 if field else 0)
            ok = ok and (not field or rec[5] == FIELD)
        print("  %-44s -> %-5s %s" % (label, got[0] if got else "none", "ok" if ok else "FAIL %r" % (got,)))
        if not ok:
            failures.append(label)

    print("cave_guard under unicorn, module at %08X:" % BASE)
    scenario("wall or gate on the destination", 0x12345678, True, 0xFF, "zero")
    scenario("no field", 0, False, 0xFF, "move")
    scenario("empty hex (GetPlayer 0xFF)", 0, True, 0xFF, "move")
    scenario("unit of player 0", 0, True, 0x00, "zero")
    scenario("unit of player 3", 0, True, 0x03, "zero")
    if failures:
        sys.exit("EMULATION FAILED: " + ", ".join(failures))
    print("all scenarios ok")


if __name__ == "__main__":
    if "--emulate" in sys.argv[1:]:
        emulate()
    else:
        run("build_ai_moveranged_guard", HOOKS, CAVES, SLOT, INTERIOR, sys.argv[1:])
