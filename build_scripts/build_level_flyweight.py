#!/usr/bin/env python
r"""
build_level_flyweight.py -- a hidden placeholder map level costs ~1 KB instead of ~1 MB.
AoWEPACK.dpl only.  Owner ruling 2026-11-01 (the shared level numbering,
Inioch/Shared_Level_Numbering.md): slots are fixed, so a map that leaves a slot out below its
highest level keeps a DISABLED placeholder there (mask [TAoWHSMap+0x41C], build_maplevel4.py);
such a placeholder must "not reintroduce 2 MB of memory per intermediary level".

WHAT A LEVEL COSTS, AND WHAT THIS DOES
  TMapLevel (HSEPack) keeps its W*H fields in ONE block [+0x2C] (stride [+0x28] = 0x1C, count
  [+0x14]) and finds field (x,y) as y-row table [+0x78][y] + x-offset table [+0x74][x].  Each
  field also owns a 3-slot child array ([+8], [+0xD] = child count) and a terrain hexagon:
  ~70 B a hex, ~1.2 MB at 127x127.
  A masked level that holds nothing but terrain is SHRUNK right after it is read, before
  Loaded/Activate: fields 1..N-1 lose their children and are destroyed, the block is
  ReallocMem'd to one field, count := 1, every x offset := 0 and every y row := the block, so
  GetField(x,y) is field 0 for every hex, and the neighbour deltas [+0x34..+0x73] are zeroed
  (nothing reads them; CreateMapFieldList is their only writer).  Field 0 is hex (0,0), which is
  in the 6-hex Border ring: the hidden level becomes one Border hex.
  Count-driven walkers (Destroy, DestroyHS, Loaded, Activate, UpdateTerrain, ReadWrite,
  TAoWMapLevel.Reset/ResetFog/ResetUnFog via GetCount) then see one field.  build_shipyard_income's
  G11 guard ([+0x14] != W*H -> empty level) covers its direct y*W+x addressing.

SITES
  1. TAoWMapLevel VMT +0x18 (ReadWrite) @0x5570C87C: 0x5570209C (the HSEPack import thunk) ->
     lvl_rw.  A slot repoint: TAoWCombatMapLevel (AoWTCPCK, combat templates) keeps the stock
     method, so only strategic map levels are affected.  The slot's .reloc entry stays; its new
     value is another address in this image.
     lvl_rw calls the stock ReadWrite, then:
       * true load ((StorageMode & 0x45) == 1) of a masked slot (map = [level+0x1C], which the
         stock read sets): the saved view [map+0x88] moves to 0 if it named this slot, then
         lvl_shrink.  lvl_shrink refuses unless every field OWNS at most one child ([child+4] =
         field) and every child it lists but does not own is owned by another field of this
         level, so a level carrying objects (an old save, a hand-edited map) stays full.
         A field may list a second, borrowed child: TBorderHexagon.SetOwner also adds a border
         hexagon to the field above its own (x, y-1).  Measured at read time on a masked 127x127
         Caverns: 2,777 fields list two children, none owns two.  TEObject.Destroy calls
         SetOwner(nil), which removes the hexagon from both fields through GetField, so the
         shrink runs in passes: field 0 drops its borrowed entries; pass 1 destroys the owned
         children of fields 1..N-1 while every field still lives; pass 2 destroys those fields.
       * write of a shrunk level (count != W*H): the stock loop wrote field 0 as id 0x64; this
         writes it again as 0x65..0x64+W*H-1, so the file is a full W*H level that an older build
         loads as a Border-filled placeholder.  The write stream does not share repeated objects.
         A field 0 owning more than its hexagon is never copied.
  2. TTeleport.CanTeleportArmy @0x557A5082 (12 B: mov edx,[edx+0x10] / cmp eax,[edx+0x14] /
     jge 0x557A5123) -> tp_guard: the same "slot < level count" refusal, plus "slot not masked",
     so nothing teleports onto the shared field.  EAX = slot (0..count-1 by then), EDX = map,
     ECX free.  Range .reloc-free; the reloc'd `mov edx,[0x558E9494]` at 0x557A507A sits before.
     The other ways onto a hidden level are path-based (caves, flying, MoveArmyXYL*) and already
     skip masked slots through build_maplevel4.py's twin_strict / build_fly_levels.py.

ENTRY POINTS (pinned, jmp table at the slot start -- build_levelset.py calls them)
  0x558CC000  lvl_rw        (the VMT slot's target)
  0x558CC008  lvl_rebuild   EAX = level.  A shrunk level becomes full and blank again: field 0's
                            children and field 0 destroyed, then CreateMapFieldList(W,H) (HSEPack,
                            not imported: reached as [IAT TMapLevel.ReadWrite] - 0x556084D0 +
                            0x556087CC) and TAoWHSMap.InitializeMapLevel(map, slot).  The same
                            order as TMapContainer.AddLevel + AddMapLevel: the level object is
                            already active, so fields created after it need no activation.
  0x558CC010  lvl_shrink    EAX = level (inactive).
  0x558CC018  tp_guard

Rolls: none.  Runs only when a map level is read or written, and inside CanTeleportArmy.
Unproven until driven: memory drop, round trip through an older build.  Risk: something that
places an object on a hidden level by explicit position bypassing the guards would put it on
every hex of that level; the write path then refuses to copy it (the file stays readable here,
not in an older build).

USAGE   python build_level_flyweight.py [--apply | --undo | --dis]
        --undo is surgical (VMT slot and guard restored, slot zeroed).  ⚠ Undo build_levelset.py's
        rebuild calls first if it is ever removed: levelset jumps to lvl_rebuild.
"""
import struct
import sys

sys.dont_write_bytecode = True
from aowepack_patch import asm, run  # noqa: E402

SLOT = (0x558CC000, 0x558CC800)
ENTRY = {"lvl_rw": 0x558CC000, "lvl_rebuild": 0x558CC008, "lvl_shrink": 0x558CC010,
         "tp_guard": 0x558CC018}
CODE_START = 0x558CC020

VMT_RW_SLOT = 0x5570C87C                     # TAoWMapLevel VMT +0x18
RW_THUNK = 0x5570209C                        # jmp [IAT HSEPack TMapLevel.ReadWrite]
IAT_LEVEL_RW = 0x558FBED0
H_LEVEL_RW, H_CREATE_FIELDS = 0x556084D0, 0x556087CC      # HSEPack preferred VAs
REALLOCMEM = 0x55701018                      # thunk -> VCL30 System.@ReallocMem
INITMAPLEVEL = 0x557773CC                    # TAoWHSMap.InitializeMapLevel(EAX map, DL slot)
MAPGLOBAL = 0x558FA040
MASK_OFF, VIEW_OFF = 0x41C, 0x88

TP_HOOK = 0x557A5082
TP_ORIG = bytes.fromhex("8B52103B42140F8D95000000")
TP_FAIL, TP_CONT = 0x557A5123, 0x557A508E
TP_FN = (0x557A5060, 0x557A512C)             # TTeleport.CanTeleportArmy


def src_destroy_owned(field_reg, tag):
    """TMapField.DestroyHS, inline: destroy every child [field+8][i] whose owner [child+4] is the
    field, last to first, re-reading the count each step (a destructor may detach itself).
    Clobbers EAX ECX EDX EBP."""
    f = field_reg
    t = tag
    return f"""
    movzx ebp, byte ptr [{f}+0xd]
_dh{t}:
    dec  ebp
    js   _dd{t}
    movzx eax, byte ptr [{f}+0xd]
    cmp  ebp, eax
    jae  _dh{t}
    mov  eax, dword ptr [{f}+8]
    mov  eax, dword ptr [eax+ebp*4]
    cmp  {f}, dword ptr [eax+4]
    jne  _dh{t}
    mov  dl, 1
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx-4]
    jmp  _dh{t}
_dd{t}:
"""


SRC = f"""
lvl_rw:                                  // EAX = level, EDX = stream
    push ebx
    push esi
    push edi
    push ebp
    mov  ebx, eax
    mov  esi, edx
    call {RW_THUNK:#x}                   // the stock TMapLevel.ReadWrite
    mov  eax, esi
    mov  edx, dword ptr [eax]
    call dword ptr [edx]                 // StorageMode -> al
    movzx edi, al
    mov  eax, edi
    and  al, 0x45
    cmp  al, 1
    je   _load
    test edi, 2
    je   _rwout                          // translate / other: nothing to add
    mov  eax, dword ptr [ebx+0xc]
    imul eax, dword ptr [ebx+0x10]
    cmp  dword ptr [ebx+0x14], eax
    jae  _rwout                          // a full level: the stock loop wrote every field
    mov  edx, dword ptr [ebx+0x2c]
    movzx ecx, byte ptr [edx+0xd]
    xor  edi, edi
_wo:
    dec  ecx
    js   _wc
    mov  ebp, dword ptr [edx+8]
    mov  ebp, dword ptr [ebp+ecx*4]
    cmp  edx, dword ptr [ebp+4]
    jne  _wo
    inc  edi
    jmp  _wo
_wc:
    cmp  edi, 1
    ja   _rwout                          // field 0 owns more than terrain: never copy objects
    push eax                             // [esp] = W*H
    mov  ebp, 1
_wl:
    cmp  ebp, dword ptr [esp]
    jae  _wd
    lea  ecx, [ebp+0x64]
    mov  edx, dword ptr [ebx+0x2c]
    mov  eax, esi
    mov  edi, dword ptr [eax]
    call dword ptr [edi+0x10]            // as the stock loop: write field 0 as id 0x64+i
    inc  ebp
    jmp  _wl
_wd:
    pop  eax
    jmp  _rwout
_load:
    mov  eax, dword ptr [ebx+0x1c]       // the map (the stock read set it)
    test eax, eax
    je   _rwout
    mov  ecx, dword ptr [ebx+8]          // this level's slot
    cmp  ecx, 31
    ja   _rwout
    mov  edx, dword ptr [eax+{MASK_OFF:#x}]
    bt   edx, ecx
    jae  _rwout                          // enabled: leave it full
    cmp  dword ptr [eax+{VIEW_OFF:#x}], ecx
    jne  _sh
    mov  dword ptr [eax+{VIEW_OFF:#x}], 0  // never open a game or the editor on a hidden level
_sh:
    mov  eax, ebx
    call lvl_shrink
_rwout:
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret

lvl_shrink:                              // EAX = level, inactive; preserves EBX ESI EDI EBP
    push ebx
    push esi
    push edi
    push ebp
    mov  ebx, eax
    mov  eax, dword ptr [ebx+0xc]
    imul eax, dword ptr [ebx+0x10]
    cmp  eax, 2
    jb   _sr
    cmp  dword ptr [ebx+0x14], eax
    jne  _sr                             // already shrunk, or not a plain W*H level
    mov  esi, dword ptr [ebx+0x2c]
    imul eax, dword ptr [ebx+0x28]
    add  eax, esi
    push eax                             // [esp] = end of the field block
_sc:                                     // every field owns at most one child (its hexagon), and
    movzx ecx, byte ptr [esi+0xd]        // every child it lists but does not own belongs to another
    xor  ebp, ebp                        // field of this level (a border hexagon also sits in the
_sk:                                     // field above its own: TBorderHexagon.SetOwner)
    dec  ecx
    js   _sn
    mov  eax, dword ptr [esi+8]
    mov  eax, dword ptr [eax+ecx*4]
    mov  edx, dword ptr [eax+4]
    cmp  edx, esi
    jne  _sx
    inc  ebp
    jmp  _sk
_sx:
    cmp  edx, dword ptr [ebx+0x2c]
    jb   _sq
    cmp  edx, dword ptr [esp]
    jae  _sq
    jmp  _sk
_sn:
    cmp  ebp, 1
    ja   _sq                             // a field owns more than its terrain: stay full
    add  esi, dword ptr [ebx+0x28]
    cmp  esi, dword ptr [esp]
    jb   _sc
    pop  eax
    mov  esi, dword ptr [ebx+0x2c]       // field 0 keeps only the child it owns (a neighbour's
    movzx ecx, byte ptr [esi+0xd]        // destructor then finds nothing there: RemoveHS allows it)
    xor  ebp, ebp
_s0:
    dec  ecx
    js   _s0d
    mov  edx, dword ptr [esi+8]
    mov  eax, dword ptr [edx+ecx*4]
    cmp  esi, dword ptr [eax+4]
    jne  _s0
    mov  dword ptr [edx], eax            // slot 0 := the owned child
    movzx eax, byte ptr [esi+0xc]
    lea  eax, [edx+eax*4]                // its part byte follows the pointer array
    mov  dl, byte ptr [eax+ecx]
    mov  byte ptr [eax], dl
    mov  ebp, 1
    jmp  _s0
_s0d:
    mov  eax, ebp
    mov  byte ptr [esi+0xd], al
    mov  edi, 1                          // pass 1: every hexagon but field 0's, while all fields
_sf:                                     // live (a destructor detaches from its own field and the
    mov  eax, dword ptr [ebx+0xc]        // one above, through GetField)
    imul eax, dword ptr [ebx+0x10]
    cmp  edi, eax
    jae  _sg
    mov  esi, edi
    imul esi, dword ptr [ebx+0x28]
    add  esi, dword ptr [ebx+0x2c]       // field i
{src_destroy_owned("esi", "s")}
    inc  edi
    jmp  _sf
_sg:
    mov  edi, 1                          // pass 2: fields 1..N-1, now empty
_sd:
    mov  eax, dword ptr [ebx+0xc]
    imul eax, dword ptr [ebx+0x10]
    cmp  edi, eax
    jae  _ss
    mov  eax, edi
    imul eax, dword ptr [ebx+0x28]
    add  eax, dword ptr [ebx+0x2c]
    mov  dl, 1
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx-4]               // TMapField.Destroy: frees the child array; FreeInstance is a no-op
    inc  edi
    jmp  _sd
_sq:
    pop  eax
    jmp  _sr
_ss:
    mov  ebp, dword ptr [ebx+0x2c]       // the old block
    lea  eax, [ebx+0x2c]
    mov  edx, dword ptr [ebx+0x28]
    call {REALLOCMEM:#x}                 // ReallocMem(block, one field)
    mov  eax, dword ptr [ebx+0x28]
    mov  dword ptr [ebx+0x30], eax
    mov  dword ptr [ebx+0x14], 1
    mov  esi, dword ptr [ebx+0x2c]
    cmp  esi, ebp
    je   _st
    movzx ecx, byte ptr [esi+0xd]        // the block moved: re-own field 0's children
_so:
    dec  ecx
    js   _st
    mov  eax, dword ptr [esi+8]
    mov  eax, dword ptr [eax+ecx*4]
    cmp  dword ptr [eax+4], ebp
    jne  _so
    mov  dword ptr [eax+4], esi
    jmp  _so
_st:
    cld
    mov  edi, dword ptr [ebx+0x74]
    mov  ecx, dword ptr [ebx+0xc]
    xor  eax, eax
    rep stosd                            // every x offset 0
    mov  edi, dword ptr [ebx+0x78]
    mov  ecx, dword ptr [ebx+0x10]
    mov  eax, esi
    rep stosd                            // every y row = field 0
    lea  edi, [ebx+0x34]
    mov  ecx, 16
    xor  eax, eax
    rep stosd                            // the neighbour deltas
_sr:
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret

lvl_rebuild:                             // EAX = level (may be active, in the editor)
    push ebx
    push esi
    push edi
    push ebp
    mov  ebx, eax
    mov  eax, dword ptr [ebx+0xc]
    imul eax, dword ptr [ebx+0x10]
    cmp  eax, 2
    jb   _rr
    cmp  dword ptr [ebx+0x14], eax
    jae  _rr                             // already full
    mov  esi, dword ptr [ebx+0x2c]
{src_destroy_owned("esi", "r")}
    mov  eax, esi
    mov  dl, 1
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx-4]               // field 0
    mov  dword ptr [ebx+0x14], 0
    call _ra
_ra:
    pop  edi
    sub  edi, _ra                        // the load delta
    mov  eax, dword ptr [edi+{IAT_LEVEL_RW:#x}]
    add  eax, {(H_CREATE_FIELDS - H_LEVEL_RW) & 0xFFFFFFFF:#x}
    mov  esi, eax                        // HSEPack TMapLevel.CreateMapFieldList
    mov  eax, ebx
    mov  edx, dword ptr [ebx+0xc]
    mov  ecx, dword ptr [ebx+0x10]
    call esi                             // frees the old block and tables, builds W*H fields
    mov  eax, dword ptr [ebx+0x1c]
    test eax, eax
    jne  _rm
    mov  eax, dword ptr [edi+{MAPGLOBAL:#x}]
_rm:
    test eax, eax
    je   _rr
    mov  edx, dword ptr [ebx+8]
    call {INITMAPLEVEL:#x}               // blank terrain, as AddMapLevel leaves it
_rr:
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret

tp_guard:                                // EAX = slot (>= 0), EDX = map
    mov  ecx, dword ptr [edx+{MASK_OFF:#x}]
    mov  edx, dword ptr [edx+0x10]
    cmp  eax, dword ptr [edx+0x14]
    jge  {TP_FAIL:#x}                    // displaced: no such level
    cmp  eax, 31
    ja   {TP_FAIL:#x}
    bt   ecx, eax
    jb   {TP_FAIL:#x}                    // a hidden level: refuse
    jmp  {TP_CONT:#x}
"""


def build():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    # the label addresses ride along as trailing data and are stripped again
    tail = "\n.long " + ", ".join(ENTRY) + "\n"
    code = bytes(ks.asm(SRC + tail, CODE_START)[0])
    vals = struct.unpack("<%dI" % len(ENTRY), code[-4 * len(ENTRY):])
    code = code[:-4 * len(ENTRY)]
    labels = dict(zip(ENTRY, vals))
    assert labels["lvl_rw"] == CODE_START, "lvl_rw must open the code"
    table = b""
    for name, va in ENTRY.items():
        table += asm("jmp %#x" % labels[name], va).ljust(8, b"\x90")
    assert len(table) == CODE_START - SLOT[0], "entry table size"
    blob = table + code
    assert SLOT[0] + len(blob) <= SLOT[1], "flyweight outgrew its slot"
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    n = 0
    for ins in md.disasm(code, CODE_START):
        n += ins.size
        if "ptr [0x55" in ins.op_str:
            sys.exit("ABORT: absolute memory operand at %08X" % ins.address)
    assert n == len(code), "cave does not fully disassemble"
    # the delta anchor's sub must name the address its call returns to
    ins = list(md.disasm(code, CODE_START))
    for i, x in enumerate(ins):
        if x.mnemonic == "call" and x.op_str == hex(x.address + 5):
            assert ins[i + 2].mnemonic == "sub" and int(ins[i + 2].op_str.split(",")[1], 0) == x.address + 5
    return blob, labels


BLOB, LABELS = build()
HOOKS = [
    (VMT_RW_SLOT, struct.pack("<I", RW_THUNK), struct.pack("<I", ENTRY["lvl_rw"])),
    (TP_HOOK, TP_ORIG, asm("jmp %#x" % ENTRY["tp_guard"], TP_HOOK).ljust(len(TP_ORIG), b"\x90")),
]

if __name__ == "__main__":
    print("build_level_flyweight: slot %08X-%08X, %d B used; entries %s"
          % (SLOT[0], SLOT[1], len(BLOB), ", ".join("%s %08X" % kv for kv in ENTRY.items())))
    run("build_level_flyweight", HOOKS, [("flyweight", SLOT[0], BLOB)], SLOT,
        [(TP_HOOK, TP_HOOK + len(TP_ORIG), TP_FN[0], TP_FN[1])],
        reloc_ok=(VMT_RW_SLOT,))
