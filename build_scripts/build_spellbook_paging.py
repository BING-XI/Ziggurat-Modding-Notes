#!/usr/bin/env python
r"""
build_spellbook_paging.py -- the spellbook's pages turn with the Left/Right arrow keys, the mouse
wheel's tilt and, while the book is open, the vertical wheel.  AoWz.exe (exe_patch.py).
From Inioch's AoWx 1.37.420 ("left/right arrow keys as hotkeys for flipping pages in spell books;
mousewheel left/right tilt is bound to arrow keys").

RULINGS (<git-name>, 2026-11-22)
    1. Left arrow = previous page, Right arrow = next (AoWx: Left = next).
    2. The vertical wheel turns pages while the book is open: down = next, up = previous (AoWx: no).
    3. The tilt is the Left/Right arrow key in the whole game, as in AoWx (so it also scrolls the
       adventure map sideways, 32 px per click).
    Copied from AoWx without a ruling: nothing happens at the first or last page, and the key is
    eaten while the book has it, so the map behind the book does not scroll.

HOW AoWx DOES IT (read from his 1.37.434 AoWx.exe; vanilla bytes otherwise)
    DlgKeyDown 0x43129C is hooked at its prologue (jmp 0x60EC40): VK_LEFT -> NextBtnClick,
    VK_RIGHT -> PrevBtnClick, each only if that button is Visible; then Key := 0 and
    [Sender+0x78] := -1.  The tilt reaches it as an arrow key: his vcl30 chord layer
    (share9 build_mouse_chords.py) turns WM_MOUSEHWHEEL into keybd_event(VK_LEFT/VK_RIGHT) in the
    game's WH_MOUSE_LL proc.  His plain wheel sends Up/Down, which the book ignores.

THIS PATCH (exe half; the mouse half is build_wheel_vclpump.py v2)
    TSpellBook (VMT 0x42DDA8) is one form for the world-map, battle and research books, created once
    per process; its instance is the var at 0x0045B188 (BSS, reached as [[0x45A3E8]]).  Field table:
    PrevBtn +0x134, NextBtn +0x138, Dlg (TAoWBookWindow) +0x1C4.  Published methods: NextBtnClick
    0x430418 (inc page [+0x228], rebuild, page-flip animation), PrevBtnClick 0x430470 (dec page),
    DlgKeyDown 0x43129C (vanilla handles only Esc).  The page updater sets NextBtn.Visible = pages
    left and PrevBtn.Visible = page <> 0, which is the first/last-page guard.

    * Hook: DlgKeyDown's published-method code dword at VA 0x0042E676 (0x43129C -> cave_pagekeys),
      the way build_research_redraw.py retargets DlgUpdate's at 0x42E666.  The DFM's
      OnKeyDown = DlgKeyDown binds through it when the form is created; nothing is displaced, and
      the dword's own HIGHLOW .reloc stays (the exe never rebases).
    * cave_pagekeys 0x0062BE90 (TKeyEvent: eax Self, edx Sender = Dlg, ecx @Key, Shift on the
      stack, ret 4): VK_LEFT -> PrevBtnClick if PrevBtn is Visible ([btn+0x75]); VK_RIGHT ->
      NextBtnClick if NextBtn is Visible; either way Key := 0 and [Sender+0x78] := -1, which makes
      TAOWWindowControl.CheckKeyDown (aowInt 0x59804B80) report it handled, so
      TAOWWinManager.CheckKeyDown (0x598072FC) neither offers it to lower windows nor fires the
      global MapWindowKeyDown (0x4512E4: arrows scroll the map 32 px).  Any other key tail-jumps
      to vanilla DlgKeyDown.  Shift state is ignored.
    * Wheel-keys block 0x0062BE80 (16 B, read by vcl30's KEYS cave on the mouse-hook thread):
          +0 dd 'ZWKB' (0x424B575A)   the game exe's opt-in; vcl30 does nothing new without it
          +4 dd 0x0045B188            VA of the var holding the paging window's form
          +8 dd 0x1C4                 that form's Dlg field
          +C dd 0x75                  Dlg's Visible byte
      vcl30 (build_wheel_vclpump.py v2) finds it at exe base + 0x22BE80 after checking the exe's
      SizeOfImage, so the editors (SizeOfImage 0x1FF000) and vanilla exes never read past their
      image.  While [[+4]] -> [+8] -> byte [+C] is non-zero, a vertical wheel notch becomes
      VK_LEFT (up) or VK_RIGHT (down); a tilt is VK_LEFT/VK_RIGHT whenever the exe has the block.

    Arrow keys elsewhere are unchanged: the book only sees them while it is the window taking keys.

Slot 0x0062BE80-0x0062BEFF in .hcol (RWX, 0x80): block 16 B, cave from 0x0062BE90.  No randomness;
local UI state only (a page turn and a map scroll are not synced).

UNDO: --undo zeroes the slot and puts 0x43129C back; vcl30's KEYS cave then finds no block and is
inert (no tilt keys, no wheel paging, and its hook thread waits for a hover again).  Apply order is
free: either half alone is harmless.

USAGE
    python build_spellbook_paging.py [--dis]   verify / dry run
    python build_spellbook_paging.py --apply
    python build_spellbook_paging.py --undo    surgical
"""
import struct
import sys
sys.dont_write_bytecode = True
from exe_patch import asm, run

SLOT = (0x0062BE80, 0x0062BF00)
BLOCK, CAVE = 0x0062BE80, 0x0062BE90
METHOD_DWORD, DLGKEYDOWN = 0x0042E676, 0x0043129C
NEXTBTNCLICK, PREVBTNCLICK = 0x00430418, 0x00430470
F_PREVBTN, F_NEXTBTN, F_DLG, F_VISIBLE, F_HANDLED = 0x134, 0x138, 0x1C4, 0x75, 0x78
V_SPELLBOOK = 0x0045B188
MAGIC = 0x424B575A                               # 'ZWKB', checked by build_wheel_vclpump.py
VK_LEFT, VK_RIGHT = 0x25, 0x27

BLOCK_BYTES = struct.pack("<IIII", MAGIC, V_SPELLBOOK, F_DLG, F_VISIBLE)

SRC = f"""
    cmp word ptr [ecx], {VK_LEFT:#x}
    je Lkey
    cmp word ptr [ecx], {VK_RIGHT:#x}
    jne {DLGKEYDOWN:#x}
Lkey:
    push ebx
    push esi
    mov ebx, eax
    mov esi, edx
    cmp word ptr [ecx], {VK_LEFT:#x}
    mov word ptr [ecx], 0
    je Lprev
    mov eax, dword ptr [ebx+{F_NEXTBTN:#x}]
    mov edx, {NEXTBTNCLICK:#x}
    jmp Lgo
Lprev:
    mov eax, dword ptr [ebx+{F_PREVBTN:#x}]
    mov edx, {PREVBTNCLICK:#x}
Lgo:
    test eax, eax
    je Leat
    cmp byte ptr [eax+{F_VISIBLE:#x}], 0
    je Leat
    mov eax, ebx
    call edx
Leat:
    mov dword ptr [esi+{F_HANDLED:#x}], -1
    pop esi
    pop ebx
    ret 4
"""

caves = [("wheel-keys block", BLOCK, BLOCK_BYTES), ("cave_pagekeys", CAVE, asm(SRC, CAVE))]
hooks = [(METHOD_DWORD, struct.pack("<I", DLGKEYDOWN), struct.pack("<I", CAVE))]

if __name__ == "__main__":
    run("build_spellbook_paging", hooks, caves, SLOT, reloc_ok=(METHOD_DWORD,))
