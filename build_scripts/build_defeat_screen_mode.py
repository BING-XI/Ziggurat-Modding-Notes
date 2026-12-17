#!/usr/bin/env python
r"""
build_defeat_screen_mode.py -- the defeat screen keeps the game's display mode.  AoWz.exe only
(one byte).  Owner's request 2026-12-05: "Let's go right ahead and also patch the defeat screen",
after Shizznitski's two PBEM stalls where the defeat sequence never finished on his fullscreen
Windows machine (Misc Fixes notes `highpass-defeat-stall-2026-12-05.md`; the turn itself is fixed
by build_defeated_turn_end.py).

WHAT VANILLA DOES
    The defeat screen is TPyreScreen.  Its setup (0x4291F8) drives the display manager [0x45A478]
    (07-ui.md section 20: +0x90 mode, +0x91 dirty, mode 1 at +0x9C/+0xA0, mode 2 at +0x94/+0x98):
        0x42930E  call 0x40B06C      mode-2 size := 640 x 480
        0x42931A  mov dl,2           \ call 0x40B034: mode := 2 (dirty when it changes)
        0x429328  call 0x40B390      apply
    With Video\Allow Resolution Switches = 1 and a fullscreen game, mode 2 switches the real display
    to 640 x 480.  With the switch off, the apply routine treats mode 2 exactly as mode 1
    (0x40B477 and 0x40B48F call 0x40B298 with mode 1's arguments).  TResultsWin.ContinueBtnClick
    (0x4280FD) sets mode 1 when the statistics screen closes.

THE FIX
    0x42931A `mov dl,2` (B2 02) -> `mov dl,1` (B2 01): the defeat screen selects mode 1, the game's
    own size -- what every player with the switch off already gets.  ContinueBtnClick's mode 1 then
    changes nothing.  The 0x40B06C size call stays (it only stores mode 2's size).  The title
    screen, title window and intro (0x41A233, 0x429B54, 0x452453) keep mode 2; the owner asked for
    the defeat screen only.

No cave, no RNG, no .reloc under the byte.  The slot is empty (lo = hi).

USAGE
    python build_defeat_screen_mode.py            verify / dry run (writes nothing)
    python build_defeat_screen_mode.py --apply
    python build_defeat_screen_mode.py --undo     B2 02 back
"""
import sys
sys.dont_write_bytecode = True
import exe_patch as X

SITE = 0x0042931A
hooks = [(SITE, bytes.fromhex("b202"), bytes.fromhex("b201"))]

if __name__ == "__main__":
    X.run("build_defeat_screen_mode", hooks, [], (SITE, SITE))
