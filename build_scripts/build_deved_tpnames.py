#!/usr/bin/env python
r"""
build_deved_tpnames.py -- the editor's Teleport Properties dialog picks the destination level by
NAME ("Firmament", "Dungeon III") from a drop-down of the levels the map has, instead of the raw
index spinner "L:".  AoWEPACK.dpl (the logic) + AoWDevEd.exe (two call retargets and two stubs;
then build_zigeditor.py --apply derives AoWzEd.exe).  Owner ruling 2026-11-01 (the shared level
numbering, Inioch/Shared_Level_Numbering.md: "show the destination level as a name").

THE DIALOG -- TTeleportEditForm (AoWDevEd.exe, VMT 0x0041945C, an inherited form)
    fields: GroupBox1 +0x210, Label3 ("L:") +0x21C, X/Y/LtoEdit +0x220/+0x224/+0x228 (TSpin,
    VCLADDON), RazedCB +0x234; the teleport is [form+0x20C], its destination x/y/level the
    bytes +0x30/+0x31/+0x32 (level signed).
    FormCreate 0x00419714 sets the spins from the teleport; OKBtnClick 0x0041980C reads them back
    (`mov eax,[ebx+0x228] / call TSpin.GetValue` at 0x00419847/0x0041984D, then `bound` and the
    byte store).

THE CHANGE
    1. FormCreate's last call, `call SetChecked` at 0x004197CE -> stub_create (exe), which replays
       it and tail-jumps to the DLL's tp_create with EAX = the form; tp_create returns into
       FormCreate's epilogue.  tp_create:
         * creates a TComboBox (csDropDownList) in GroupBox1 on a second row, (24, 60) 201 wide,
           moves "L:" to that row, hides LtoEdit, grows GroupBox1 to 96 high and moves RazedCB
           down 19 px;
         * lists, in the cave chain's order (Firmament, Surface, Caverns, Depths, Abyss, Dungeon
           I..XXIV, then the Faery), every slot that exists and is not disabled in the map's mask
           [map+0x41C], plus the teleport's stored slot whatever it is -- so an existing
           destination is kept unless the user picks another; each item's Object is its slot;
         * selects the stored slot; keeps the combo in LtoEdit.Tag (TComponent.FTag +0xC).
    2. OK's `call TSpin.GetValue` for LtoEdit at 0x0041984D -> stub_getl (exe) -> the DLL's
       tp_getl with EAX = the form: the selected item's slot, or the stored slot when nothing is
       selected (or the combo is missing).  Vanilla's `bound` and store follow unchanged.
    The stubs reach the DLL as [0x0043289C] (the run-time address of AoWEPACK's map global) +
    (routine - 0x558FA040), build_levelset.py's idiom.  They sit in reloc-free runs of the dead
    TMainForm.RemoveMapLevelClick body (build_levelset.py made its entry a jmp; it uses
    0x0042BD01.. and 0x0042BD43..): stub_create 0x0042BCD4 (21 of 30 B), stub_getl 0x0042BD95
    (16 of 22 B).  --undo puts the original dead bytes back.

VCL30 (reached as [IAT StdCtrls..TButton] - 0x4BFD0): TComboBox VMT 0x4B878 (Create = VMT +0x24,
SetParent +0x3C, SetBounds +0x4C), TCustomComboBox.SetStyle 0x50760 (2 = csDropDownList),
GetItemIndex 0x5054C, SetItemIndex 0x50568, Items = [combo+0x118] (TStrings: GetObject VMT +0x18,
AddObject +0x38), TControl.SetVisible 0x4200C.  Adding items needs the combo's window: GetHandle
creates it (and its parents') inside FormCreate, as filling a combo in FormCreate always does.

Rolls: none.  DLL slot 0x558CD100-0x558CD6FF, exclusive, PIC (one call/pop anchor per entry).
Surgical --undo (exe first, then the DLL slot).
"""
import struct
import sys

sys.dont_write_bytecode = True
import zigexe  # noqa: E402
import aowepack_patch as P  # noqa: E402
import exe_patch as X  # noqa: E402
from aowepack_patch import asm  # noqa: E402

# ---- DLL ---------------------------------------------------------------------------------
SLOT = (0x558CD100, 0x558CD700)
MAPGLOBAL, MASK_OFF = 0x558FA040, 0x41C
IAT_TBUTTON, V_TBUTTON = 0x558FBB2C, 0x4BFD0
V_TCOMBOBOX, V_CB_SETSTYLE, V_CB_GETIDX, V_CB_SETIDX = 0x4B878, 0x50760, 0x5054C, 0x50568
V_SETVISIBLE = 0x4200C
CB_ITEMS, TS_GETOBJECT, TS_ADDOBJECT = 0x118, 0x18, 0x38
F_GROUP, F_LABEL3, F_LSPIN, F_RAZED, F_TELEPORT = 0x210, 0x21C, 0x228, 0x234, 0x20C
TP_LEVEL, TAG = 0x32, 0xC
# layout: GroupBox1 (20, 20, 241, 77 -> 96); the level row at y 60; RazedCB 105 -> 124
GROUP_B, RAZED_B, LABEL_B, COMBO_B = (20, 20, 241, 96), (20, 124, 105, 25), (8, 64, 10, 16), \
    (24, 60, 201, 24)
ORDER = [3, 0, 1, 2, 4] + list(range(6, 30)) + [5]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV",
         "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV"]
NAMES = {0: "Surface", 1: "Caverns", 2: "Depths", 3: "Firmament", 4: "Abyss", 5: "Faery"}
NAMES.update({6 + i: "Dungeon " + r for i, r in enumerate(ROMAN)})

# ---- exe ---------------------------------------------------------------------------------
CREATE_SITE, SETCHECKED = 0x004197CE, 0x00401AB0
GETL_SITE, GETVALUE = 0x0041984D, 0x004030E0
MAP_SLOT = 0x0043289C
STUB_CREATE, STUB_CREATE_RUN = 0x0042BCD4, 30
STUB_GETL, STUB_GETL_RUN = 0x0042BD95, 22


def astr(s):
    b = struct.pack("<iI", -1, len(s)) + s.encode("ascii") + b"\0"
    return b + b"\0" * (-len(b) % 4)


def data_block(base):
    """ORDER as bytes, then the 30-dword name table (link VAs of the chars), then the strings."""
    d = bytearray(bytes(ORDER))
    d += b"\0" * (-len(d) % 4)
    tab = len(d)
    d += bytes(4 * 30)
    for slot in range(30):
        struct.pack_into("<I", d, tab + 4 * slot, base + len(d) + 8)
        d += astr(NAMES[slot])
    return bytes(d), base, base + tab


def bounds(reg, b):
    x, y, w, h = b
    return f"""
    push ebx
    mov  ebx, [{reg}]
    push {w}
    push {h}
    mov  edx, {x}
    mov  ecx, {y}
    mov  eax, {reg}
    call dword ptr [ebx+0x4c]
    pop  ebx
"""


def anchor(tag):
    return f"""
    call {tag}
{tag}:
    pop  ebp
    sub  ebp, {tag}
"""


def src_create(order_va, names_va):
    """EAX = the form.  Locals: [esp] = stored slot, [esp+4] = its item index (-1 = none)."""
    return f"""
    push ebp
    push ebx
    push esi
    push edi
    {anchor('_c0')}
    mov  ebx, eax
    mov  esi, [ebp+{IAT_TBUTTON:#x}]
    sub  esi, {V_TBUTTON:#x}
    lea  eax, [esi+{V_TCOMBOBOX:#x}]
    mov  dl, 1
    mov  ecx, ebx
    call dword ptr [eax+0x24]
    mov  edi, eax
    mov  edx, [ebx+{F_LSPIN:#x}]
    mov  [edx+{TAG:#x}], eax
    mov  edx, [ebx+{F_GROUP:#x}]
    mov  ecx, [eax]
    call dword ptr [ecx+0x3c]
    mov  eax, edi
    mov  dl, 2
    lea  ecx, [esi+{V_CB_SETSTYLE:#x}]
    call ecx
{bounds('edi', COMBO_B)}
    mov  eax, [ebx+{F_GROUP:#x}]
    push edi
    mov  edi, eax
{bounds('edi', GROUP_B)}
    mov  edi, [ebx+{F_RAZED:#x}]
{bounds('edi', RAZED_B)}
    mov  edi, [ebx+{F_LABEL3:#x}]
{bounds('edi', LABEL_B)}
    pop  edi
    mov  eax, [ebx+{F_LSPIN:#x}]
    xor  edx, edx
    lea  ecx, [esi+{V_SETVISIBLE:#x}]
    call ecx
    mov  eax, [ebx+{F_TELEPORT:#x}]
    movsx eax, byte ptr [eax+{TP_LEVEL:#x}]
    push -1
    push eax
    xor  ecx, ecx
_c1:
    push ecx
    movzx edx, byte ptr [ebp+ecx+{order_va:#x}]
    cmp  edx, [esp+4]
    je   _c3
    mov  eax, [ebp+{MAPGLOBAL:#x}]
    test eax, eax
    je   _c4
    bt   dword ptr [eax+{MASK_OFF:#x}], edx
    jb   _c4
    mov  eax, [eax+0x10]
    cmp  edx, [eax+0x14]
    jge  _c4
_c3:
    mov  ecx, edx
    mov  eax, [edi+{CB_ITEMS:#x}]
    mov  edx, [ebp+edx*4+{names_va:#x}]
    add  edx, ebp
    push ebx
    mov  ebx, [eax]
    call dword ptr [ebx+{TS_ADDOBJECT:#x}]
    pop  ebx
    mov  ecx, [esp]
    movzx edx, byte ptr [ebp+ecx+{order_va:#x}]
    cmp  edx, [esp+4]
    jne  _c4
    mov  [esp+8], eax
_c4:
    pop  ecx
    inc  ecx
    cmp  ecx, {len(ORDER)}
    jb   _c1
    pop  eax
    pop  edx
    test edx, edx
    js   _c5
    mov  eax, edi
    lea  ecx, [esi+{V_CB_SETIDX:#x}]
    call ecx
_c5:
    pop  edi
    pop  esi
    pop  ebx
    pop  ebp
    ret
"""


def src_getl():
    """EAX = the form -> EAX = the destination slot."""
    return f"""
    push ebp
    push ebx
    push esi
    {anchor('_g0')}
    mov  ebx, eax
    mov  eax, [ebx+{F_LSPIN:#x}]
    mov  eax, [eax+{TAG:#x}]
    test eax, eax
    je   _gs
    mov  esi, [ebp+{IAT_TBUTTON:#x}]
    sub  esi, {V_TBUTTON:#x}
    push eax
    lea  ecx, [esi+{V_CB_GETIDX:#x}]
    call ecx
    pop  ecx
    test eax, eax
    js   _gs
    mov  edx, eax
    mov  eax, [ecx+{CB_ITEMS:#x}]
    mov  ecx, [eax]
    call dword ptr [ecx+{TS_GETOBJECT:#x}]
    jmp  _go
_gs:
    mov  eax, [ebx+{F_TELEPORT:#x}]
    movsx eax, byte ptr [eax+{TP_LEVEL:#x}]
_go:
    pop  esi
    pop  ebx
    pop  ebp
    ret
"""


def check_code(code, va):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va))
    assert sum(x.size for x in ins) == len(code), "block at %08X does not fully disassemble" % va
    for i, x in enumerate(ins):
        if "ptr [0x55" in x.op_str:
            sys.exit("ABORT: absolute memory operand at %08X" % x.address)
        if x.mnemonic == "call" and x.op_str == hex(x.address + 5):
            sub = ins[i + 2]
            assert sub.mnemonic == "sub" and int(sub.op_str.split(",")[1], 0) == x.address + 5


def build_dll():
    data, order_va, names_va = data_block(SLOT[0])
    blob = bytearray(data)
    entries = {}
    va = (SLOT[0] + len(blob) + 0xF) & ~0xF
    for name, src in (("tp_create", src_create(order_va, names_va)), ("tp_getl", src_getl())):
        code = asm(src, va)
        check_code(code, va)
        blob += bytes(va - SLOT[0] - len(blob)) + code
        entries[name] = va
        va = (va + len(code) + 0xF) & ~0xF
    assert SLOT[0] + len(blob) <= SLOT[1], "tpnames outgrew its slot"
    return bytes(blob), entries


BLOB, ENTRIES = build_dll()


def delta_jmp(entry):
    return ("mov ecx, dword ptr [%#x]\nadd ecx, %#x\njmp ecx"
            % (MAP_SLOT, (entry - MAPGLOBAL) & 0xFFFFFFFF))


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


STUB_C = asm("call %#x\nmov eax, ebx\n%s" % (SETCHECKED, delta_jmp(ENTRIES["tp_create"])), STUB_CREATE)
STUB_G = asm("mov eax, ebx\n%s" % delta_jmp(ENTRIES["tp_getl"]), STUB_GETL)
assert len(STUB_C) <= STUB_CREATE_RUN and len(STUB_G) <= STUB_GETL_RUN


# the dead RemoveMapLevelClick body's own bytes at the two stub runs (read from AoWDevEd.exe
# 2026-11-01, before this script wrote them): what --undo puts back
DEAD_C = bytes.fromhex("8338000f84c50000008b832c02000080b81d020000000f849d00000066a1")[:len(STUB_C)]
DEAD_G = bytes.fromhex("e8a653fdff8b45fce83e5cfdff33c05a595964891068")[:len(STUB_G)]


def exe_hooks():
    return [(CREATE_SITE, call_to(CREATE_SITE, SETCHECKED), call_to(CREATE_SITE, STUB_CREATE)),
            (GETL_SITE, call_to(GETL_SITE, GETVALUE), call_to(GETL_SITE, STUB_GETL)),
            (STUB_CREATE, DEAD_C, STUB_C),
            (STUB_GETL, DEAD_G, STUB_G)]


def main():
    argv = sys.argv[1:]
    undo, apply_ = "--undo" in argv, "--apply" in argv
    print("build_deved_tpnames: DLL %08X-%08X %d B (tp_create %08X, tp_getl %08X); stubs %d + %d B"
          % (SLOT[0], SLOT[1], len(BLOB), ENTRIES["tp_create"], ENTRIES["tp_getl"],
             len(STUB_C), len(STUB_G)))
    hooks = exe_hooks()
    if undo:
        X.run("build_deved_tpnames [AoWDevEd.exe]", hooks, [], (STUB_CREATE, STUB_CREATE), argv,
              targets=[zigexe.SRC_EDITOR])
        P.run("build_deved_tpnames [AoWEPACK.dpl]", [], [("tpnames", SLOT[0], BLOB)], SLOT, [], argv)
    else:
        P.run("build_deved_tpnames [AoWEPACK.dpl]", [], [("tpnames", SLOT[0], BLOB)], SLOT, [], argv)
        X.run("build_deved_tpnames [AoWDevEd.exe]", hooks, [], (STUB_CREATE, STUB_CREATE), argv,
              targets=[zigexe.SRC_EDITOR])
    if apply_ or undo:
        print("now run build_zigeditor.py --apply to rebuild %s" % zigexe.LIVE_EDITOR)


if __name__ == "__main__":
    main()
