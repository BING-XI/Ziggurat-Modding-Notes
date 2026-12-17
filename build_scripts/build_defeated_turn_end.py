#!/usr/bin/env python
r"""
build_defeated_turn_end.py -- a defeated human's turn can always be ended.  AoWEPACK.dpl.

THE VANILLA STALL (Hamardis 2026-11-29 and Highpass 2026-12-05, both Shizznitski; records in the
Mod Updater notes `hamardis-defeated-turn-stall-2026-11-29.md` and the Misc Fixes notes
`highpass-defeat-stall-2026-12-05.md`)
    With humans sharing the machine (map+0x139 != 0: PBEM, hot seat) a defeat on the player's own
    turn ends it in two steps.  TPlayer.SetGameOverStatus sets +0x44 (2 = defeated) and raises the
    defeat screen; only that screen's close (AoWz.exe 0x4293EE -> TGameOverEventLog.Handled
    0x557FDFB0 -> TAoWHSMap.GameOverEventHandled 0x55776690 -> TTurnPlayerControl.
    GameOverEventHandled 0x5575738C) sets +0x45 = 2, rebuilds the player lists and queues the end of
    the turn through 0x5574752C, which skips GetBusy.  If the close never happens (cause still open;
    his fullscreen Windows machine, not reproducible under Wine) the player sits at +0x44 != 0,
    +0x45 = 1 on his own turn.  End Turn and Ctrl+E / Ctrl+Enter both go TAoWHSMap.EndTurn
    0x5577838C -> 0x5574757C, which refuses because TPlayer.GetBusy 0x557516D0 calls any defeated
    player busy (0x5575177B).  The state is saved (the pending defeat screen is not), so every
    reload idles the same way.

THE FIX (three parts, one test)
    STUCK(map): map+0x139 != 0, and the current player (map+0xA4) is human (+0xA7 = 0), defeated
    (+0x44 != 0) and still active (+0x45 = 1).
    QUIET(map): he is also seated (map+0xA5 = map+0xA4), no battle (map+0x120 = 0), the game-over
    lock is free (map+0x1C8 = 0), no parked defeat ([[map+0x1CC]+8]+8 = 0) and the event-log queue
    is empty ([[map+0x1D4]+4]+8 = 0).  The exe's defeat close calls Handled before it takes its
    entry off that queue (0x4293EE, then the done callback at 0x42942F), so STUCK and QUIET never
    hold together while a real defeat screen is queued, showing or about to close: the fix cannot
    run GameOverEventHandled a second time and end the next player's turn.
    1. End Turn.  TAoWHSMap.EndTurn's `call 0x5574757C` (0x557783B6) -> cave_end: STUCK and QUIET
       -> TAoWHSMap.GameOverEventHandled(map, current) and return 1 (the button stays down, as after
       a normal End Turn); otherwise the vanilla 0x5574757C.  GetBusy is untouched.
    2. Load.  The three calls of TPBEMPlayerControl.StartLoadedEmailGame 0x5575858C (the normal load
       in ValidateLoadedMap 0x55758886 and 0x55758A72, the restart path in
       ContinueRestartedGameCallBack 0x557586D5) -> cave_load: the vanilla call (both branches:
       vmt+0x54 NewTurn and vmt+0x98 StartLoadedMapEx), then STUCK arms ARM_MAP/ARM_DAY.
    3. Each frame.  TAoWHSMap.NewFrame's `call UpdateExecuteEventLogDelay` (0x55777D3F, inside its
       game-running block) -> cave_frame: the vanilla call, then, while armed: a different map or day
       disarms; STUCK false disarms; QUIET false waits; otherwise disarm and
       GameOverEventHandled(map, current).
    Why the load does not call it at once: both load branches unseat the player and queue a dialog
    whose callback seats whoever is current when it is clicked (StartLoadedMapEx's "Your turn
    continues" -> StartGameCallBack 0x55756D88; NewTurn's -> ShowNewTurnCallBack).  Ending the turn
    first could hand that seat to the next player on the defeated player's machine.  Waiting for
    QUIET gives vanilla's own order: dialog, seat, then the end of the turn.  On the NewTurn branch
    a defeat filed during another player's turn is replayed (ReplayLogbook) and closed the vanilla
    way; Handled sets +0x45 = 2 first, so the armed check disarms.
    Re-raising the defeat screen was rejected: ExecuteGameOverEvent adds a second "defeated" entry
    to every surviving player's history.

Network play (map+0x139 = 0) never passes STUCK.  No RNG.  Caves PIC (call/pop anchors for the map
variable 0x558FA040 and the BSS pair).  Slot 0x558A1000-0x558A11FF, exclusive.  BSS ARM_MAP
0x558FAD18, ARM_DAY 0x558FAD1C (clear gap; no other reference in the module, 2026-12-05).

USAGE
    python build_defeated_turn_end.py            verify / dry run (writes nothing)
    python build_defeated_turn_end.py --dis      also disassemble the caves
    python build_defeated_turn_end.py --apply
    python build_defeated_turn_end.py --undo     surgical: five call sites vanilla, slot zeroed
"""
import struct
import sys
sys.dont_write_bytecode = True
from aowepack_patch import asm, run

SLOT = (0x558A1000, 0x558A1200)
CAVE_END, CAVE_LOAD, CAVE_FRAME = 0x558A1000, 0x558A1040, 0x558A1080
STUCK, QUIET = 0x558A1100, 0x558A1140
MAP_GLOBAL = 0x558FA040
ARM_MAP, ARM_DAY = 0x558FAD18, 0x558FAD1C
GETPLAYERS = 0x557544D0          # TPlayerList.GetPlayers(eax list, edx idx) -> player or nil
GOEH = 0x55776690                # TAoWHSMap.GameOverEventHandled(eax map, dl player)
TRY_END = 0x5574757C             # TAoWHSMap.EndTurn's GetBusy-gated end of turn (al player)
START_LOADED = 0x5575858C        # TPBEMPlayerControl.StartLoadedEmailGame(eax self)
UPD_DELAY = 0x55776560           # TAoWHSMap.UpdateExecuteEventLogDelay(eax map)

# (call site, old target, new target, enclosing routine for the interior-jump scan)
SITES = [
    (0x557783B6, TRY_END, CAVE_END, 0x5577838C, 0x557783C5),         # TAoWHSMap.EndTurn
    (0x55758886, START_LOADED, CAVE_LOAD, 0x55758750, 0x55758AA8),   # ValidateLoadedMap
    (0x55758A72, START_LOADED, CAVE_LOAD, 0x55758750, 0x55758AA8),   # ValidateLoadedMap
    (0x557586D5, START_LOADED, CAVE_LOAD, 0x557586A4, 0x557586E8),   # ContinueRestartedGameCallBack
    (0x55777D3F, UPD_DELAY, CAVE_FRAME, 0x55777CE8, 0x55777D66),     # TAoWHSMap.NewFrame
]

# in ebx = map; out eax = the current player when STUCK, else 0; clobbers ecx, edx
STUCK_SRC = f"""
    xor eax, eax
    cmp byte ptr [ebx+0x139], 0
    je s_ret
    mov eax, [ebx+0x140]
    test eax, eax
    jz s_ret
    movsx edx, byte ptr [ebx+0xa4]
    call {GETPLAYERS:#x}
    test eax, eax
    jz s_ret
    cmp byte ptr [eax+0xa7], 0
    jne s_no
    cmp byte ptr [eax+0x44], 0
    je s_no
    cmp byte ptr [eax+0x45], 1
    je s_ret
s_no:
    xor eax, eax
s_ret:
    ret
"""

# in ebx = map; out ZF = 1 when QUIET; clobbers eax
QUIET_SRC = """
    mov al, byte ptr [ebx+0xa4]
    cmp al, byte ptr [ebx+0xa5]
    jne q_ret
    cmp dword ptr [ebx+0x120], 0
    jne q_ret
    cmp dword ptr [ebx+0x1c8], 0
    jne q_ret
    mov eax, [ebx+0x1cc]
    test eax, eax
    jz q_queue
    mov eax, [eax+8]
    test eax, eax
    jz q_queue
    cmp dword ptr [eax+8], 0
    jne q_ret
q_queue:
    mov eax, [ebx+0x1d4]
    test eax, eax
    jz q_ret
    mov eax, [eax+4]
    test eax, eax
    jz q_ret
    cmp dword ptr [eax+8], 0
q_ret:
    ret
"""

# from TAoWHSMap.EndTurn: al = seated player, ebx = map (its self); returns al
END_SRC = f"""
    push eax
    call {STUCK:#x}
    test eax, eax
    jz e_vanilla
    call {QUIET:#x}
    jnz e_vanilla
    pop eax
    movsx edx, byte ptr [ebx+0xa4]
    mov eax, ebx
    call {GOEH:#x}
    mov al, 1
    ret
e_vanilla:
    pop eax
    jmp {TRY_END:#x}
"""

# replaces `call StartLoadedEmailGame` (eax = the PBEM player control)
LOAD_SRC = f"""
    call {START_LOADED:#x}
    push ebx
    push esi
    call l_anchor
l_anchor:
    pop esi
    sub esi, l_anchor
    mov ebx, [esi+{MAP_GLOBAL:#x}]
    test ebx, ebx
    jz l_done
    call {STUCK:#x}
    test eax, eax
    jz l_done
    mov [esi+{ARM_MAP:#x}], ebx
    mov eax, [ebx+0x174]
    mov [esi+{ARM_DAY:#x}], eax
l_done:
    pop esi
    pop ebx
    ret
"""

# replaces NewFrame's `call UpdateExecuteEventLogDelay` (eax = map)
FRAME_SRC = f"""
    push ebx
    push esi
    mov ebx, eax
    call {UPD_DELAY:#x}
    call f_anchor
f_anchor:
    pop esi
    sub esi, f_anchor
    mov eax, [esi+{ARM_MAP:#x}]
    test eax, eax
    jz f_done
    cmp eax, ebx
    jne f_disarm
    mov eax, [ebx+0x174]
    cmp eax, [esi+{ARM_DAY:#x}]
    jne f_disarm
    call {STUCK:#x}
    test eax, eax
    jz f_disarm
    call {QUIET:#x}
    jnz f_done
    xor eax, eax
    mov [esi+{ARM_MAP:#x}], eax
    movsx edx, byte ptr [ebx+0xa4]
    mov eax, ebx
    call {GOEH:#x}
    jmp f_done
f_disarm:
    xor eax, eax
    mov [esi+{ARM_MAP:#x}], eax
f_done:
    pop esi
    pop ebx
    ret
"""


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


caves = [("cave_end", CAVE_END, asm(END_SRC, CAVE_END)),
         ("cave_load", CAVE_LOAD, asm(LOAD_SRC, CAVE_LOAD)),
         ("cave_frame", CAVE_FRAME, asm(FRAME_SRC, CAVE_FRAME)),
         ("stuck", STUCK, asm(STUCK_SRC, STUCK)),
         ("quiet", QUIET, asm(QUIET_SRC, QUIET))]
hooks = [(va, call_to(va, old), call_to(va, new)) for va, old, new, _lo, _hi in SITES]
interior = [(va, va + 5, lo, hi) for va, _old, _new, lo, hi in SITES]

if __name__ == "__main__":
    run("build_defeated_turn_end", hooks, caves, SLOT, interior)
