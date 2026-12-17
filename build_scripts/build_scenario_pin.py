#!/usr/bin/env python
r"""
build_scenario_pin.py -- the map and save browser lists a folder named Scenario first.
AoWz.exe only (one 5-byte hook, one cave).  Owner's request 2026-12-05: "'Scenario' folder should be
pinned (always at top)" in the Scenario screen's "Select a Map..." dialog.

THE DIALOG
    "Select a Map..." (resource string 0xFC59, AoWEPACK.dpl's AoWE.SelectAMapRStr) and "Select a File
    to Load..." are captions of one form, TFileDlgWindow in AoWz.exe (FileDialogShow 0x0042058C).
    TFileDlgWindow.FindFiles 0x0041F430 lists the current directory: FindFirst/FindNext with
    faDirectory; each folder other than '.' and '..' goes into the TStringList at [0x0045B110], each
    matching file into the one at [0x0045B10C].  Both lists are plain TStringList.Create
    (FileDlgWindowCreate 0x0041F978, never Sorted) and are sorted by explicit calls to
    TStringList.Sort (VMT +0x7C, AnsiCompareText, so case-insensitive) at 0x0041F7D1 (folders) and
    0x0041F7DB (files).  FileLB (form +0x58) then gets the folders, then the files (AddStrings);
    DateLB (+0xE8) gets one blank line per folder.  OpenbutClick, FileLBChange, FileLBDrawItem and
    SaveBtnClick tell a folder from a file only by comparing the list index with the folder count,
    so reordering the folder list before it is copied keeps every handler consistent.
    The map editor has no TFileDlgWindow (AoWzEd.exe uses its own Open dialog): out of scope.

THE PATCH
    Hook 0x0041F7CF (5 B, 8B 10 FF 52 7C = mov edx,[eax] / call [edx+0x7C], the folder Sort, with
    EAX = the folder list) -> jmp cave_pin.  cave_pin runs the Sort, then
        i := list.IndexOf('Scenario')        VMT +0x50, AnsiCompareText (case-insensitive)
        if i > 0 then list.Move(i, 0)        VMT +0x60 (TStrings.Move: Get/GetObject/Delete/InsertObject)
    and resumes at 0x0041F7D4 (the file list's Sort), so the hook's five bytes are all cleared.
    Slots checked against vcl30.dpl's TStringList VMT 2026-12-05: +0x50 TStringList.IndexOf,
    +0x60 TStrings.Move, +0x7C TStringList.Sort.  ESI is saved around the Move call; the host
    reloads EAX and EDX after the resume.
    The pin applies in every folder the dialog shows, not only the mod's root: the dialog does not
    know which folder is the data root (it opens at the current directory), and a subfolder named
    Scenario anywhere is a map folder.  The match is on the name 'Scenario' only, so the patch
    depends on the map folder keeping that name (it was Ziggurat\1Scenario until 2026-12-04).
    No random draw.

Slot: AoWz.exe .ibnr 0x0063CA00-0x0063CA7F, exclusive: the 'Scenario' AnsiString literal
(refcount -1, length 8) at 0x0063CA00, cave_pin at 0x0063CA20.  The exe always loads at 0x00400000,
so the cave uses absolute addresses; neither the hook nor the slot has a .reloc entry (the window's
neighbours at 0x0041F7CB and 0x0041F7D5 are outside the five bytes).
FORWARD HAZARD: build_taskbar_coords.py owns .ibnr from 0x00633000; its --apply from any state
other than INSTALLED zero-fills up to 0x0063CFFF and its --undo truncates the section.  Undo this
script before either, then re-apply it.
NEIGHBOUR: build_savedate_format.py retargets the call at 0x0041F89E in the same function; the two
scripts share no bytes and can be applied or undone in either order.

Not tested in a game: launched to the main menu only.

    python build_scripts/build_scenario_pin.py            dry run + state
    python build_scripts/build_scenario_pin.py --dis
    python build_scripts/build_scenario_pin.py --apply
    python build_scripts/build_scenario_pin.py --undo
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exe_patch as X                                    # noqa: E402
from exe_patch import asm                                # noqa: E402

SLOT = (0x0063CA00, 0x0063CA80)
STR_SCENARIO = 0x0063CA00              # AnsiString literal: refcount -1, length 8, 'Scenario'
CAVE = 0x0063CA20
SITE, RESUME = 0x0041F7CF, 0x0041F7D4
NAME = b"Scenario"
VMT_INDEXOF, VMT_MOVE, VMT_SORT = 0x50, 0x60, 0x7C

DATA = (struct.pack("<iI", -1, len(NAME)) + NAME + b"\0").ljust(CAVE - SLOT[0], b"\0")
SRC = f"""
    push eax
    mov  edx, [eax]
    call dword ptr [edx+{VMT_SORT:#x}]
    mov  eax, [esp]
    mov  edx, {STR_SCENARIO + 8:#x}
    mov  ecx, [eax]
    call dword ptr [ecx+{VMT_INDEXOF:#x}]
    test eax, eax
    jle  p_done
    mov  edx, eax
    xor  ecx, ecx
    mov  eax, [esp]
    push esi
    mov  esi, [eax]
    call dword ptr [esi+{VMT_MOVE:#x}]
    pop  esi
p_done:
    pop  eax
    jmp  {RESUME:#x}
"""

caves = [("data", SLOT[0], DATA), ("cave_pin", CAVE, asm(SRC, CAVE))]
hooks = [(SITE, bytes.fromhex("8b10ff527c"), b"\xE9" + struct.pack("<i", CAVE - (SITE + 5)))]


if __name__ == "__main__":
    X.run("build_scenario_pin", hooks, caves, SLOT)
