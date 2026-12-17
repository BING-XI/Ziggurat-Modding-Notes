#!/usr/bin/env python
r"""
build_touchtoken_errend.py -- an exception inside a manual-combat touch (Dispel Magic, Healing,
Web, the command family, ...) shows its error box once and ends the touch, instead of repeating
it every tick.  AoWTCPCK.dpl.  A vanilla defect, owner's request 2026-11-03 after a player's
"Error during Token ExeStrike / Error - TCTouchToken 60" froze a battle.

THE LOOP (vanilla bytes)
    CombatTE.TCAbTouchMoveTE.LastMove @0x409C80 is a state machine on [TE+0x31] (jump table
    0x409CCB) and returns [ebp-5]: 1 = call me again next tick, 3 = finished.  Each state's body
    sits in its own try/except whose handler shows "Error - TCTouchToken <ability id>" /
    "Error during Token <state>" (MessageBoxA, owner window 0), calls System.@DoneExcept and
    jumps to the common tail 0x40AFB1 with [ebp-5] still 1 and the state unchanged.  So the same
    state re-runs on the next tick, raises again and opens another box: the battle looks frozen,
    with the boxes often behind the game window.  State 4 ("ExeStrike") re-runs the whole touch
    each time: the action is created and executed again before the fault.  State 1 and the
    tail itself are covered only by the outer try (handler 0x40B093), which also returns 1.

THE FIX -- seven call sites of System.@DoneExcept (thunk 0x401098), each `E8 rel32` -> `jmp`:
    0x40A0B5 Start, 0x40A135 StepUp, 0x40A38F InitStrike, 0x40AD44 ExeStrike, 0x40AED5 StrikeBack,
    0x40AF97 ExeStrikeBack -> cave_end:
        call @DoneExcept (as the handler did, same stack); [ebp-5] := 3; the toucher [TE+0x1C] and
        its HS [toucher+0x60] present -> the tail 0x40AFB1, which with 3 runs vanilla's ending
        (idle action, moves 0, camera); either missing -> 0x40B089, past the ending (it reads the
        HS), where the outer try is left as the tail leaves it.
    0x40B0C8 the outer handler -> cave_outer: call @DoneExcept; [ebp-5] := 3; the toucher's moves
        [toucher+0x5C] := 0 as the ending does; on to 0x40B0CD, the try/finally exit.
    The jumps after each old call (`jmp 0x40AFB1`) become unreachable and stay as they are.
    cave_end never returns to its caller, so whatever @DoneExcept does with ESP holds exactly as
    for the vanilla handler, which also only jumps on.

RNG: none -- no draw added or removed; every peer runs the same token and ends it the same way.

Slot 0x0044D000-0x0044D0FF, exclusive.  PIC: rel32 only (AoWTCPCK always loads rebased).
Surgical --undo.

Proved: --emulate (cave_end with the module rebased: toucher with HS -> 0x40AFB1, no HS or no
toucher -> 0x40B089; cave_outer zeroes the moves and goes to 0x40B0CD; [ebp-5] = 3 and @DoneExcept
called once in every case; callee-saved registers intact); --undo/--apply round trip
byte-identical; build_relocfix.py --audit 0; rng_audit.py --owners lists no new site; AoWz.exe
starts and stays up (launch_proof.py).

Unproven risk: a touch that faults after its action executed still has its effect; the strike
back it would have built is skipped.

    python build_scripts/build_touchtoken_errend.py            dry run + state
    python build_scripts/build_touchtoken_errend.py --emulate  run the caves under unicorn
    python build_scripts/build_touchtoken_errend.py --apply
    python build_scripts/build_touchtoken_errend.py --undo
    python build_scripts/build_touchtoken_errend.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, run

P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000

SLOT = (0x0044D000, 0x0044D100)
DONE_EXCEPT = 0x00401098            # System.@DoneExcept import thunk
TAIL = 0x0040AFB1                   # `cmp byte [ebp-5],3` -- the ending when 3
PAST_ENDING = 0x0040B089            # the outer try's exit, after the ending
OUTER_EXIT = 0x0040B0CD             # after the outer handler's @DoneExcept
FN = (0x00409C80, 0x0040B0F8)       # TCAbTouchMoveTE.LastMove
STATE_SITES = (0x0040A0B5, 0x0040A135, 0x0040A38F, 0x0040AD44, 0x0040AED5, 0x0040AF97)
OUTER_SITE = 0x0040B0C8

CAVE_END, CAVE_OUTER = SLOT[0], SLOT[0] + 0x40
CAVES = [
    ("cave_end", CAVE_END, asm(f"""
        call {DONE_EXCEPT:#x}
        mov  byte ptr [ebp-5], 3
        mov  eax, dword ptr [ebp-4]
        mov  eax, dword ptr [eax+0x1c]
        test eax, eax
        je   e_past
        cmp  dword ptr [eax+0x60], 0
        je   e_past
        jmp  {TAIL:#x}
    e_past:
        jmp  {PAST_ENDING:#x}
    """, CAVE_END)),
    ("cave_outer", CAVE_OUTER, asm(f"""
        call {DONE_EXCEPT:#x}
        mov  byte ptr [ebp-5], 3
        mov  eax, dword ptr [ebp-4]
        mov  eax, dword ptr [eax+0x1c]
        test eax, eax
        je   o_out
        mov  dword ptr [eax+0x5c], 0
    o_out:
        jmp  {OUTER_EXIT:#x}
    """, CAVE_OUTER)),
]


def call_bytes(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def jmp_bytes(src, dst):
    return b"\xE9" + struct.pack("<i", dst - (src + 5))


HOOKS = [(s, call_bytes(s, DONE_EXCEPT), jmp_bytes(s, CAVE_END)) for s in STATE_SITES] + \
        [(OUTER_SITE, call_bytes(OUTER_SITE, DONE_EXCEPT), jmp_bytes(OUTER_SITE, CAVE_OUTER))]
INTERIOR = [(s, s + 5, FN[0], FN[1]) for s, _v, _n in HOOKS]


def emulate():
    """Both caves under unicorn with the module rebased to 0xEC0000; @DoneExcept is a stub that
    counts its calls."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                                   UC_X86_REG_EBP, UC_X86_REG_ESP)
    BASE = 0x00EC0000
    rb = lambda va: va - P.IMAGE_BASE + BASE
    HEAP, STUB, STACK = 0x20000000, 0x21000000, 0x30000000
    COUNT = HEAP + 0xF00
    failures = []

    def scenario(label, name, toucher, hs, want):
        _n, va, blob = next(c for c in CAVES if c[0] == name)
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(BASE, 0x60000)
        for m in (HEAP, STUB, STACK - 0x1000):
            uc.mem_map(m, 0x1000)
        uc.mem_write(rb(va), blob)
        uc.mem_write(STUB, asm(f"inc dword ptr [{COUNT:#x}]\nret", STUB))
        uc.mem_write(rb(DONE_EXCEPT), asm(f"jmp {STUB:#x}", rb(DONE_EXCEPT)))
        te, unit = HEAP + 0x100, HEAP + 0x200
        uc.mem_write(te + 0x1C, struct.pack("<I", unit if toucher else 0))
        uc.mem_write(unit + 0x5C, struct.pack("<I", 7))
        uc.mem_write(unit + 0x60, struct.pack("<I", 0x12345678 if hs else 0))
        ebp = STACK - 0x100
        uc.mem_write(ebp - 8, struct.pack("<I", 0x01000000))        # [ebp-5] = 1
        uc.mem_write(ebp - 4, struct.pack("<I", te))
        regs = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333,
                UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: ebp - 0x80}
        for r, v in regs.items():
            uc.reg_write(r, v)
        exits = {rb(TAIL): "tail", rb(PAST_ENDING): "past", rb(OUTER_EXIT): "outer"}
        got = []

        def on_code(u, addr, size, _ud):
            if addr in exits:
                got.append(exits[addr])
                u.emu_stop()
        uc.hook_add(UC_HOOK_CODE, on_code)
        uc.emu_start(rb(va), 0, count=100)
        state = uc.mem_read(ebp - 5, 1)[0]
        calls = struct.unpack("<I", uc.mem_read(COUNT, 4))[0]
        moves = struct.unpack("<I", uc.mem_read(unit + 0x5C, 4))[0]
        ok = got == [want] and state == 3 and calls == 1
        ok = ok and moves == (0 if name == "cave_outer" and toucher else 7)
        ok = ok and all(uc.reg_read(r) == v for r, v in regs.items())
        print("  %-10s %-26s -> %-5s [ebp-5]=%d DoneExcept x%d moves %d %s" % (
            name, label, got[0] if got else "none", state, calls, moves, "ok" if ok else "FAIL"))
        if not ok:
            failures.append("%s / %s" % (name, label))

    print("caves under unicorn, module at %08X:" % BASE)
    scenario("toucher with its HS", "cave_end", True, True, "tail")
    scenario("toucher, HS freed", "cave_end", True, False, "past")
    scenario("no toucher", "cave_end", False, False, "past")
    scenario("toucher", "cave_outer", True, True, "outer")
    scenario("no toucher", "cave_outer", False, False, "outer")
    if failures:
        sys.exit("EMULATION FAILED: " + ", ".join(failures))
    print("all scenarios ok")


if __name__ == "__main__":
    if "--emulate" in sys.argv[1:]:
        emulate()
    else:
        run("build_touchtoken_errend", HOOKS, CAVES, SLOT, INTERIOR, sys.argv[1:])
