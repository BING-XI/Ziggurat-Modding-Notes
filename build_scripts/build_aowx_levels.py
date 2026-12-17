#!/usr/bin/env python
r"""
build_aowx_levels.py -- AoWx maps saved in the old level numbering open renumbered.  AoWEPACK.dpl.
Owner ruling 2026-11-01 (Inioch/Shared_Level_Numbering.md, "Reading a map"); built 2026-11-02.

THE RULE
  AoWx 1.37.426 put its extra cave levels in slots 5..28 (Abyss II..XXV).  The shared numbering
  keeps 5 for the Faery and puts Dungeon I..XXIV in 6..29.  A map with no numbering marker
  (property 0x63, [TAoWHSMap+0x420] = 0 after the read; build_maplevel4.py v6) is in the old
  numbering.  Up to five levels the two numberings agree.  With more, every stored level 5..28
  moves up one slot and a disabled placeholder fills slot 5.  A level of 0xFF ("none") and
  anything above 28 is left alone.

WHAT A MAP FILE STORES AS A LEVEL (audit 2026-11-02: every ReadWrite in AoWEPACK and HSEPack,
the location accessors, and the class ids found in 512 shipped and community maps)
  * each level's slot, TMapLevel [+8] (prop 5), and each of its fields' level byte [+0x12];
  * the disabled mask, dword [TAoWHSMap+0x41C];
  * the saved view, THSMap [+0x88] (prop 6);
  * TArmy [+0x15] (prop 7: x/y/level at +0x13..+0x15);
  * TTeleport [+0x32] (prop 9, the destination);
  * TPlayer [+0x2F] (prop 0x16, the player's view location +0x2D..+0x2F);
  * the level count, TMapContainer [+0x14].
  Not stores: map objects take their level from their field (decor records carry x/y only);
  flag and move-on events keep a trigger-player mask (+0x14) and a radius (+0x10);
  TEventLog.GetLocation answers "none"; the AI groups (TPatrolAG/TGuardAreaAG packed XYLs) and
  the event logbooks (TLocationTextEventLog) occur in no map, only in saves.  A save (.asg) is
  translated for the stores above only; its AI and log state is not (unproven, not supported).

HOW
  1. TAoWHSMap VMT +0x18 (ReadWrite) @0x5570E88C: 0x55776D60 -> cave_maprw.  It runs the stock
     read (which reads 0x63 through build_maplevel4.py's cave_rw6), then on a true load
     ((StorageMode & 0x45) == 1) sets G_LEGACY = (no marker).  The map's own properties are
     read before any of its children, so the flag is up for every object below.
  2. While it is up, three read hooks move a stored level 5..28 up one, on a true load only:
       TArmy.ReadWrite     0x5578E929 (15 B, the rwByte of +0x15) -> cave_army
       TPlayer.ReadWrite   0x55753341 (15 B, the rwByte of +0x2F, read branch) -> cave_player
       TTeleport.ReadWrite 0x557A4E05 (5 B, `push 0xa / lea edx,[ebx+0x33]`) -> cave_tp
     cave_tp runs after build_maplevel4.py's tp_read (0x557A4DF6..0x557A4E04), so AoWx's
     pre-agreement 0xFF has already become 3.
  3. TAoWHSMap.MainReadWrite's `call THSMap.MainReadWrite` @0x557772BD (the whole tree is read
     by then; nothing is Loaded or Activated yet) -> cave_mrw: after the call, if G_LEGACY, it
     clears the flag and, when the map has more than five levels:
       * every level whose slot is 5..28 moves up one, and so does each of its fields;
       * the mask's bits 5..28 move up one and bit 5 is set;
       * the saved view 5..28 moves up one;
       * a placeholder level is created as TMapContainer.AddLevel creates one (the engine's
         TEngine.GetEClass, VMT +0x94, with TAoWMapLevel's class id 0x20013, which
         TAoWHSMap.AddMapLevel passes; Create(owner = the container), which TENode.AddChild appends),
         given slot 5, the container/map/engine pointers a read gives a level, and
         CreateMapFieldList(W, H); it is moved from the end of the list to index 5, the
         container's count follows the list, and build_level_flyweight.py's lvl_shrink makes it
         one field (it holds no hexagon).
     The levels were read in the old numbering, so the flyweight's shrink test (slot against the
     still-untranslated mask) was consistent; everything is translated together here.

COUPLINGS
  * Reads build_maplevel4.py v6+'s [map+0x420] and dword mask; calls build_level_flyweight.py's
    lvl_shrink (0x558CC010) and HSEPack CreateMapFieldList through the TMapLevel.ReadWrite
    import ([0x558FBED0] - 0x556084D0 + 0x556087CC).  Undo this script before either of them.
  * cave_tp sits directly after build_maplevel4.py's tp_read hook; tp_read jumps to its first
    byte (0x557A4E05), never into it.
  * BSS byte 0x558FAED3 = G_LEGACY (the last free byte of the page slack).

PROVED
  * Executed in unicorn against fake objects (scratch harness emu_aowx_levels.py): the three read
    hooks over values 0..255-ish x legacy on/off x StorageMode 1/2/0x15 (180 cases); the flag;
    cave_mrw's renumbering of 7 levels and their fields, the mask and the view, and that five
    levels or a marked map are left alone.
  * Driven in AoWzEd 2026-11-02: an 8-level map (Dungeons I-II) saved, its 0x63 renamed in the
    file, reopened -> 9 levels, slot = index, the new slot 5 a one-field TAoWMapLevel with field
    level 5, the old 5..7 at 6..8 with their fields, mask 0x3A -> 0x7A, no error, editor alive.
    (The first build passed garbage to GetEClass; the editor showed an "Error" Yes/No/All box.)
Unproven: armies, players' view locations and teleporters in a real AoWx map (emulation only); the
editor opened the copy at Surface, so the view shift was seen in emulation only; saves.

Rolls: none.  PIC: one call/pop anchor per routine.  Slot 0x558CD700-0x558CDAFF, exclusive.
Surgical --undo.  USAGE: python build_aowx_levels.py [--apply | --undo | --dis]
"""
import struct
import sys

sys.dont_write_bytecode = True
import aowepack_patch as P  # noqa: E402
from aowepack_patch import asm, run  # noqa: E402

SLOT = (0x558CD700, 0x558CDB00)
CODE = SLOT[0]
G_LEGACY = 0x558FAED3
VER_OFF, MASK_OFF, VIEW_OFF = 0x420, 0x41C, 0x88
LAST_OLD = 28                                   # AoWx's last slot (cap 29)

MAP_VMT_RW, MAP_RW = 0x5570E88C, 0x55776D60      # TAoWHSMap VMT +0x18, TAoWHSMap.ReadWrite
MRW_CALL, THSMAP_MRW = 0x557772BD, 0x557025B4    # call THSMap.MainReadWrite (import thunk)
ARMY_HOOK, ARMY_ORIG, ARMY_CONT = 0x5578E929, bytes.fromhex("8d5315b9070000008bc68b38ff5730"), 0x5578E938
PLAYER_HOOK, PLAYER_ORIG, PLAYER_CONT = 0x55753341, bytes.fromhex("8d532fb9160000008bc68b38ff5730"), 0x55753350
TP_HOOK, TP_ORIG, TP_CONT = 0x557A4E05, bytes.fromhex("6a0a8d5333"), 0x557A4E0A
FN = {"army": (0x5578E8EC, 0x5578EA9C), "player": (0x5575314C, 0x55753604),
      "tp": (0x557A4DC8, 0x557A4E1C), "mrw": (0x557772A0, 0x557773C4)}

LVL_SHRINK = 0x558CC010                          # build_level_flyweight.py entry
TAOWMAPLEVEL_ID = 0x20013                        # TAoWMapLevel.ClassID; AddMapLevel passes it too
IAT_LEVEL_RW, H_LEVEL_RW, H_CREATE_FIELDS = 0x558FBED0, 0x556084D0, 0x556087CC


def translate(v):
    """The rule, for a stored level byte."""
    return v + 1 if 5 <= v <= LAST_OLD else v


SRC = f"""
cave_maprw:                              // TAoWHSMap VMT +0x18.  EAX = map, EDX = stream
    push ebx
    push esi
    push ebp
    mov  ebx, eax
    mov  esi, edx
    call {MAP_RW:#x}                     // the stock read (0x63 lands in [map+0x420])
    mov  eax, esi
    mov  edx, dword ptr [eax]
    call dword ptr [edx]                 // StorageMode
    and  al, 0x45
    cmp  al, 1
    jne  mr_out
    call mr_a
mr_a:
    pop  ebp
    sub  ebp, mr_a
    xor  eax, eax
    cmp  byte ptr [ebx + {VER_OFF:#x}], 0
    sete al
    mov  byte ptr [ebp + {G_LEGACY:#x}], al
mr_out:
    pop  ebp
    pop  esi
    pop  ebx
    ret

chk:                                     // ESI = stream -> AL = 1 on a legacy true load
    call ck_a
ck_a:
    pop  ecx
    sub  ecx, ck_a
    cmp  byte ptr [ecx + {G_LEGACY:#x}], 0
    je   ck_no
    mov  eax, esi
    mov  edx, dword ptr [eax]
    call dword ptr [edx]
    and  al, 0x45
    cmp  al, 1
    sete al
    ret
ck_no:
    xor  eax, eax
    ret

xl:                                      // EDX -> a stored level byte: 5..{LAST_OLD} move up one
    movzx eax, byte ptr [edx]
    cmp  eax, 5
    jb   xl_r
    cmp  eax, {LAST_OLD}
    ja   xl_r
    inc  byte ptr [edx]
xl_r:
    ret

cave_army:                               // EBX = army, ESI = stream
    lea  edx, [ebx + 0x15]
    mov  ecx, 7
    mov  eax, esi
    mov  edi, dword ptr [eax]
    call dword ptr [edi + 0x30]          // rwByte(&level, 7), as vanilla
    call chk
    test al, al
    je   ar_out
    lea  edx, [ebx + 0x15]
    call xl
ar_out:
    jmp  {ARMY_CONT:#x}

cave_player:                             // EBX = player, ESI = stream (the read branch)
    lea  edx, [ebx + 0x2f]
    mov  ecx, 0x16
    mov  eax, esi
    mov  edi, dword ptr [eax]
    call dword ptr [edi + 0x30]          // rwByte(&view level, 0x16), as vanilla
    call chk
    test al, al
    je   pl_out
    lea  edx, [ebx + 0x2f]
    call xl
pl_out:
    jmp  {PLAYER_CONT:#x}

cave_tp:                                 // EBX = teleport, ESI = stream; EAX/ECX/EDX/EDI free
    call chk
    test al, al
    je   tp_out
    lea  edx, [ebx + 0x32]
    call xl
tp_out:
    push 0xa
    lea  edx, [ebx + 0x33]
    jmp  {TP_CONT:#x}

cave_mrw:                                // retargeted call.  EAX = map, EDX = stream
    push eax
    push edx
    call {THSMAP_MRW:#x}                 // props, then the whole tree
    pop  edx
    pop  eax
    push ebx
    push esi
    push edi
    push ebp
    mov  ebx, eax
    call mw_a
mw_a:
    pop  ebp
    sub  ebp, mw_a
    cmp  byte ptr [ebp + {G_LEGACY:#x}], 0
    je   mw_out
    mov  byte ptr [ebp + {G_LEGACY:#x}], 0
    mov  esi, dword ptr [ebx + 0x10]     // TMapContainer
    test esi, esi
    je   mw_out
    mov  eax, dword ptr [esi + 8]        // its children: the levels
    test eax, eax
    je   mw_out
    cmp  dword ptr [eax + 8], 5
    jbe  mw_out                          // five levels or fewer: the numberings agree
    mov  ecx, dword ptr [eax + 8]
    mov  edx, dword ptr [eax + 4]
mw_l:                                    // 1. levels 5..{LAST_OLD} up one slot, with their fields
    dec  ecx
    js   mw_ld
    mov  edi, dword ptr [edx + ecx*4]
    mov  eax, dword ptr [edi + 8]
    cmp  eax, 5
    jb   mw_l
    cmp  eax, {LAST_OLD}
    ja   mw_l
    inc  eax
    mov  dword ptr [edi + 8], eax
    push ecx
    push edx
    mov  ecx, dword ptr [edi + 0x14]
    mov  edx, dword ptr [edi + 0x2c]
mw_f:
    test ecx, ecx
    je   mw_fd
    mov  byte ptr [edx + 0x12], al
    add  edx, dword ptr [edi + 0x28]
    dec  ecx
    jmp  mw_f
mw_fd:
    pop  edx
    pop  ecx
    jmp  mw_l
mw_ld:                                   // 2. the mask: bits 5..28 up one, bit 5 set
    mov  eax, dword ptr [ebx + {MASK_OFF:#x}]
    mov  edx, eax
    and  eax, 0x1f
    and  edx, 0xffffffe0
    shl  edx, 1
    or   eax, edx
    or   eax, 0x20
    mov  dword ptr [ebx + {MASK_OFF:#x}], eax
    mov  eax, dword ptr [ebx + {VIEW_OFF:#x}]   // 3. the saved view
    cmp  eax, 5
    jl   mw_v
    cmp  eax, {LAST_OLD}
    jg   mw_v
    inc  dword ptr [ebx + {VIEW_OFF:#x}]
mw_v:                                    // 4. the placeholder at slot 5
    mov  eax, dword ptr [esi + 0x1c]     // the engine
    mov  edx, {TAOWMAPLEVEL_ID:#x}
    mov  ecx, dword ptr [eax]
    call dword ptr [ecx + 0x94]          // TEngine.GetEClass(TAoWMapLevel's id)
    test eax, eax
    je   mw_out
    mov  ecx, esi
    mov  dl, 1
    call dword ptr [eax + 0x20]          // Create(owner = the container): appended
    mov  edi, eax
    mov  dword ptr [edi + 8], 5
    mov  dword ptr [edi + 0x18], esi
    mov  eax, dword ptr [esi + 0x18]
    mov  dword ptr [edi + 0x1c], eax
    mov  eax, dword ptr [esi + 0x1c]
    mov  dword ptr [edi + 0x20], eax
    mov  eax, dword ptr [ebp + {IAT_LEVEL_RW:#x}]
    add  eax, {(H_CREATE_FIELDS - H_LEVEL_RW) & 0xFFFFFFFF:#x}
    push eax
    mov  eax, edi
    mov  edx, dword ptr [esi + 0xc]
    mov  ecx, dword ptr [esi + 0x10]
    call dword ptr [esp]                 // CreateMapFieldList(W, H): fields of level 5
    add  esp, 4
    mov  eax, dword ptr [esi + 8]
    mov  ecx, dword ptr [eax + 8]
    mov  edx, dword ptr [eax + 4]
    dec  ecx
    cmp  dword ptr [edx + ecx*4], edi
    jne  mw_cnt                          // not appended: leave the list as it is
mw_m:
    cmp  ecx, 5
    jbe  mw_p
    mov  eax, dword ptr [edx + ecx*4 - 4]
    mov  dword ptr [edx + ecx*4], eax
    dec  ecx
    jmp  mw_m
mw_p:
    mov  dword ptr [edx + 0x14], edi     // items[5]
mw_cnt:
    mov  eax, dword ptr [esi + 8]
    mov  eax, dword ptr [eax + 8]
    mov  dword ptr [esi + 0x14], eax     // the container's level count
    mov  eax, edi
    call {LVL_SHRINK:#x}                 // 5. one field
mw_out:
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret
"""
LABELS = ["cave_maprw", "cave_army", "cave_player", "cave_tp", "cave_mrw"]


def build():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    code = asm(SRC + "\n.long " + ", ".join(LABELS) + "\n", CODE)
    vals = struct.unpack("<%dI" % len(LABELS), code[-4 * len(LABELS):])
    code = code[:-4 * len(LABELS)]
    at = dict(zip(LABELS, vals))
    assert at["cave_maprw"] == CODE and CODE + len(code) <= SLOT[1]
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, CODE))
    assert sum(x.size for x in ins) == len(code), "cave does not fully disassemble"
    for i, x in enumerate(ins):
        if "ptr [0x55" in x.op_str:
            sys.exit("ABORT: absolute memory operand at %08X" % x.address)
        if x.mnemonic == "call" and x.op_str == hex(x.address + 5):
            assert ins[i + 2].mnemonic == "sub" and int(ins[i + 2].op_str.split(",")[1], 0) == x.address + 5
        if x.mnemonic == "push" and x.op_str == "0xa":
            assert x.bytes == b"\x6a\x0a", "push 0xa must stay imm8"
    return code, at


def model():
    for v in range(256):
        w = translate(v)
        assert (w == v + 1) == (5 <= v <= LAST_OLD) and w <= 29 or v > LAST_OLD
    for m in range(0, 1 << 12):                      # the mask rule on a sample of old masks
        mm = m | (m << 17)
        new = (mm & 0x1F) | ((mm & 0xFFFFFFE0) << 1 & 0xFFFFFFFF) | 0x20
        for s in range(0, 29):
            assert bool(new >> translate(s) & 1) == bool(mm >> s & 1)
        assert new >> 5 & 1
    return True


model()
BLOB, AT = build()


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


HOOKS = [
    (MAP_VMT_RW, struct.pack("<I", MAP_RW), struct.pack("<I", AT["cave_maprw"])),
    (MRW_CALL, call_to(MRW_CALL, THSMAP_MRW), call_to(MRW_CALL, AT["cave_mrw"])),
    (ARMY_HOOK, ARMY_ORIG, P.jmp_to(ARMY_HOOK, AT["cave_army"], len(ARMY_ORIG))),
    (PLAYER_HOOK, PLAYER_ORIG, P.jmp_to(PLAYER_HOOK, AT["cave_player"], len(PLAYER_ORIG))),
    (TP_HOOK, TP_ORIG, P.jmp_to(TP_HOOK, AT["cave_tp"], len(TP_ORIG))),
]
INTERIOR = [(MRW_CALL, MRW_CALL + 5) + FN["mrw"],
            (ARMY_HOOK, ARMY_HOOK + len(ARMY_ORIG)) + FN["army"],
            (PLAYER_HOOK, PLAYER_HOOK + len(PLAYER_ORIG)) + FN["player"],
            (TP_HOOK, TP_HOOK + len(TP_ORIG)) + FN["tp"]]

if __name__ == "__main__":
    print("build_aowx_levels: slot %08X-%08X, %d B; %s"
          % (SLOT[0], SLOT[1], len(BLOB), ", ".join("%s %08X" % kv for kv in AT.items())))
    P.require_shared_walk()
    run("build_aowx_levels", HOOKS, [("aowx_levels", CODE, BLOB)], SLOT, INTERIOR,
        reloc_ok=(MAP_VMT_RW,))
