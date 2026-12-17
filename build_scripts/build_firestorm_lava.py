#!/usr/bin/env python
r"""
build_firestorm_lava.py -- Fire Storm's lava: desert hills burn, and half the lava is temporary.  AoWEPACK.dpl.
Owner's design 2026-11-05.

BEFORE  TFireStorm.UpdateStorm (0x557CD504), on frame 0x14, runs TAoWHSMap.ChangeTerrainEx (map VMT
  +0xD4) over radius 2 with TFireStorm.ChangeStormTerrain (0x557CD4F0) as the per-hex callback.  That
  callback is an unowned hand-edit, `call 0x5580BE74 / ret`: Ice -> Water, CaveIce -> CaveWater, and
  Desert -> Lava when no army stands there and rng_sync(4) != 0 (75 %).  A desert hex carrying a hill
  (overlay 2, a TTerrainMO) was rolled back: TTerrainMO.CanChangeTerrain (HSEPack 0x556167D4) refuses
  a terrain it has no resource for, and no hill has lava art.

AFTER
  * A desert hex that rolled lava but stayed desert, has no army, no structure and no mountain
    (overlay 0), has its decor burnt by THSMap.ClearTerrain (radius 0, terrain -1) and then becomes
    lava through TAoWHSMap.ChangeTerrain (map VMT +0xD0, radius 0) -- Level Terrain's own two steps
    (0x5579F121 / 0x5579F14D) and Awaken Volcano's test before burning (valid_lava).  Hills, the Large
    Skeleton, cacti and any other decor that refuses lava burn the same way.  A 2-hex hill keeps its
    other hex (TTerrainMO.ClearTerrain splits).  The hill does not come back when the lava reverts.
  * Every hex this cast turned to lava rolls rng_sync(2): on 0 it gets a TFrozenWaterHS marker --
    Freeze Water's shimmer -- stamped +0x0C 0x7F (unused), +0x0D the caster ([storm+0x3C], as
    TStorm.InitializeStorm stores it), +0x0E Desert (restore), +0x0F Lava (set).  On the other roll the
    lava is permanent, as before.
  * The marker has no duration.  At each of the caster's turn starts (message 0x20020002 ->
    TFrozenWaterHS.NewTurn, vanilla, hooked at its entry) it rolls rng_sync(4); on 0 MeltIce runs, and
    build_gripofwinter.py's C_MELT restores [+0x0E] Desert with ChangeTerrain (requester = the marker),
    after which its C_HSTC frees the marker (2 is neither +0x0F nor a cooling step from Lava).  An army
    that cannot stand on desert vetoes it; the marker then rolls again next turn.  A defeated caster
    has no turn: the lava then stays, shimmering.  Every other marker keeps vanilla's countdown.
  * Anything else that changes the hex (Ice Storm's lava -> wasteland, Surtr's Chasm, Flood) frees the
    marker through C_HSTC, so that change is permanent.
  * The shimmer: TFrozenWaterHS's Show slot (VMT +0xA8, 0x5571485C) held build_awaken_volcano.py's
    entry 0x558BB019; it now holds E_SHOW, which runs vanilla Show's body (0x55764BD6, after its
    prologue) for a +0x0E/+0x0F = 2/9 marker and passes every other marker to 0x558BB019 unchanged
    (Grip of Winter's gate hides land markers, so the chain is needed).  2/9 is unique to this
    script: Grip stamps 2/4, 4/1, 1/3; build_raiseterrain_ug_earth.py +0x0F = 7; Awaken Volcano
    +0x0E = +0x0F; Meteor Storm's marker is its own class with its own Show and MsgProc.

HOOKS (pre-hook bytes are the live ones; --undo restores them)
    0x557CD4F0  TFireStorm.ChangeStormTerrain  `call 0x5580BE74` (5 B) -> jmp E_CB
                (the orphan's trailing `ret` at 0x557CD4F5 stays, now dead)
    0x557CD583  TFireStorm.UpdateStorm  `call [ebx+0xD4]` (6 B) -> call E_CALL / nop
    0x55764B98  TFrozenWaterHS.NewTurn  `cmp dl,[eax+0xD] / jne` (5 B) -> jmp E_NT
    0x5571485C  TFrozenWaterHS VMT +0xA8 Show  0x558BB019 -> E_SHOW (.reloc kept)
CAVE  core at 0x558E0000 (slot 0x558E0000-0x558E03FF, exclusive).  Entries pinned: E_CB +0, E_CALL +5,
  E_NT +10, E_SHOW +15.  PIC: rel32 branches, one call/pop anchor (get_anc).
  E_CB     the per-hex callback (EAX = data, EDX = field, ECX -> terrain, [esp+4] -> overlay; ret 4,
           where the orphan's plain `ret` left a dword on ChangeTerrainEx's stack per hex): calls the
           orphan helper unchanged, and records each Desert -> Lava field in E_CALL's frame when EAX
           points at it (frame magic MAGIC; an odd value, never a VMT pointer).
  E_CALL   replays ChangeTerrainEx with its seven arguments, changeData replaced by the frame (the
           requester in EDX stays the storm), then settles each recorded field: burn + lava when it
           was refused, then the 50 % marker roll.  ret 0x1C, as the callee.
  E_NT     owner match -> a 2/9 marker rolls 25 %, others count down as vanilla.
  E_SHOW   see above.

RNG: P1 SYNCED DRAW, all three draws through build_rng_lockstep.py's rng_sync stub (0x55827000 ->
  TAoWHSMap.Random).  E_CALL's d2 sits in TFireStorm.UpdateStorm's terrain step, next to
  ChangeTerrainEx's own synced reseed (0x55778DE2, SYNC list) and the orphan callback's synced d4;
  UpdateStorm's one RAW draw (0x557CD60F) picks an explosion sound.  E_NT's d4: host
  TFrozenWaterHS.NewTurn draws nothing; the subject is replicated terrain; MeltIce's ChangeTerrain on
  the same path draws SYNC (TAoWHSMap.ChangeTerrain, SYNC list), so the context is synchronised.
  Every gate is replicated state (terrain, overlay, armies, structures, marker bytes, the turn's
  player).  ClearTerrain's own art draws ride System.RandSeed, which the synced draws just set.

Couplings
  * build_awaken_volcano.py owns the Show slot underneath: its --undo refuses while E_SHOW is chained
    there (undo this script first).  This script refuses unless the slot holds its entry.
  * build_gripofwinter.py's C_MELT / C_HSTC / C_RW (land arm, survive-own-change, save of +0x0E/+0x0F)
    are what restore desert, free the marker and save it.  Undo this script before that one.
  * build_rng_lockstep.py's rng_sync stub (0x55827000) is called from here; the orphan helper's own
    synced call stays that script's.
  * build_meteor_storm.py copies TFrozenWaterHS's VMT at package init and overwrites +0xA8 in its copy.

Unproven, static checks cannot reach it: the burn's redraw of a 2-hex hill's remaining half, and the
shimmer's draw over lava (Awaken Volcano's is unplayed too).

    python build_scripts/build_firestorm_lava.py            dry run + state
    python build_scripts/build_firestorm_lava.py --apply
    python build_scripts/build_firestorm_lava.py --undo
    python build_scripts/build_firestorm_lava.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import run
from piccave import pic

TEMP_DIE, REVERT_DIE = 2, 4          # 1 in 2 lava hexes is temporary; it reverts 1 in 4 turns
DESERT, LAVA = 2, 9
MARK_COUNT = 0x7F
MARK_TAG = DESERT | (LAVA << 8)      # the word at marker +0x0E: restore Desert, set Lava
MAGIC = 0x4C415641                   # odd: never a VMT pointer
MAXN = 37                            # radius 3 worth of hexes; the storm uses radius 2 (19)
F_MAGIC, F_STORM, F_COUNT, F_IDX, F_MARK, F_FN, F_LIST = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
FRAME = (F_LIST + 4 * MAXN + 0xF) & ~0xF

SLOT = (0x558E0000, 0x558E0400)
# the two synced draws in the assembled core (rng_audit --owners reads these literals)
RNG_SITES = {"temporary": 0x558E013F, "revert": 0x558E01C3}
ENTRIES = ("cb", "call", "nt", "show")
ENTRY = {n: SLOT[0] + 5 * i for i, n in enumerate(ENTRIES)}

# data cells (through the anchor)
AOWHSMAP = 0x558FA040                # -> the map
STRUCT_CELL = 0x55713BD8             # -> TStructure
FW_CELL = 0x55714774                 # -> TFrozenWaterHS
# code
ORPHAN = 0x5580BE74                  # the Fire Storm terrain helper (no owning script)
RNG_SYNC = 0x55827000                # build_rng_lockstep.py: EAX = n -> 0..n-1, synced
ARMY_ON, HAS_HS, FINDOWNEDHS = 0x55771EB0, 0x55702004, 0x55701FFC
CLEARTERRAIN, TEOBJ_CREATE, PLACEHX = 0x557025DC, 0x55703064, 0x557025F4
MELT, NT_DEC, NT_RET = 0x55764AE0, 0x55764B9D, 0x55764BAB
FW_BODY, AV_SHOW = 0x55764BD6, 0x558BB019
# hook sites
H_CB, H_CALL, H_NT, S_SHOW = 0x557CD4F0, 0x557CD583, 0x55764B98, 0x5571485C
UPD_LO, UPD_HI = 0x557CD504, 0x557CD62F          # TFireStorm.UpdateStorm


def build_core(va):
    # 5-byte entries whatever the distance (keystone would pick EB rel8 for a near label)
    entries = "".join("        .byte 0xe9\n        .long e_%s - . - 4\n" % n for n in ENTRIES)
    src = entries + f"""
    e_cb:
        push ebx
        movzx ebx, byte ptr [ecx]
        push eax
        push ecx
        push edx
        call {ORPHAN:#x}
        pop  edx
        pop  ecx
        pop  eax
        cmp  bl, {DESERT}
        jne  cb_out
        cmp  byte ptr [ecx], {LAVA}
        jne  cb_out
        cmp  dword ptr [eax + {F_MAGIC}], {MAGIC:#x}
        jne  cb_out
        mov  ebx, dword ptr [eax + {F_COUNT}]
        cmp  ebx, {MAXN}
        jae  cb_out
        mov  dword ptr [eax + ebx*4 + {F_LIST:#x}], edx
        inc  dword ptr [eax + {F_COUNT}]
    cb_out:
        pop  ebx
        ret  4

    e_call:
        push ebp
        mov  ebp, esp
        sub  esp, {FRAME:#x}
        push ebx
        push esi
        push edi
        lea  edi, [ebp - {FRAME:#x}]
        mov  dword ptr [edi + {F_MAGIC}], {MAGIC:#x}
        mov  dword ptr [edi + {F_STORM}], edx
        mov  dword ptr [edi + {F_COUNT}], 0
        push dword ptr [ebp + 0x20]
        push dword ptr [ebp + 0x1c]
        push dword ptr [ebp + 0x18]
        push edi
        push dword ptr [ebp + 0x10]
        push dword ptr [ebp + 0xc]
        push dword ptr [ebp + 8]
        call dword ptr [ebx + 0xd4]
        call get_anc
        mov  dword ptr [edi + {F_IDX:#x}], 0
    ca_loop:
        mov  eax, dword ptr [edi + {F_IDX:#x}]
        cmp  eax, dword ptr [edi + {F_COUNT}]
        jge  ca_done
        mov  esi, dword ptr [edi + eax*4 + {F_LIST:#x}]
        call settle
        inc  dword ptr [edi + {F_IDX:#x}]
        jmp  ca_loop
    ca_done:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret  0x1c

    settle:
        cmp  byte ptr [esi + 0x14], {LAVA}
        je   st_temp
        cmp  byte ptr [esi + 0x14], {DESERT}
        jne  st_out
        cmp  byte ptr [esi + 0x15], 0
        je   st_out
        mov  eax, esi
        call {ARMY_ON:#x}
        test eax, eax
        jne  st_out
        mov  eax, esi
        mov  edx, dword ptr [ebx + {{STRUCT}}]
        call {HAS_HS:#x}
        test eax, eax
        jne  st_out
        movsx eax, byte ptr [esi + 0x12]
        push eax
        push 0
        push -1
        movsx ecx, byte ptr [esi + 0x11]
        movsx edx, byte ptr [esi + 0x10]
        mov  eax, dword ptr [ebx + {{MAP}}]
        call {CLEARTERRAIN:#x}
        movsx eax, byte ptr [esi + 0x11]
        push eax
        movsx eax, byte ptr [esi + 0x12]
        push eax
        push 0
        push {LAVA}
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  edx, dword ptr [eax]
        mov  edx, dword ptr [edx + 0xd0]
        mov  dword ptr [edi + {F_FN:#x}], edx
        movsx ecx, byte ptr [esi + 0x10]
        xor  edx, edx
        call dword ptr [edi + {F_FN:#x}]
        cmp  byte ptr [esi + 0x14], {LAVA}
        jne  st_out
    st_temp:
        mov  eax, {TEMP_DIE}
        call {RNG_SYNC:#x}
        test eax, eax
        jne  st_out
        mov  eax, esi
        mov  edx, dword ptr [ebx + {{FW}}]
        call {FINDOWNEDHS:#x}
        test eax, eax
        jne  st_out
        xor  ecx, ecx
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{FW}}]
        call {TEOBJ_CREATE:#x}
        mov  dword ptr [edi + {F_MARK:#x}], eax
        mov  ecx, dword ptr [edi + {F_STORM}]
        mov  cl, byte ptr [ecx + 0x3c]
        mov  byte ptr [eax + 0xc], {MARK_COUNT:#x}
        mov  byte ptr [eax + 0xd], cl
        mov  word ptr [eax + 0xe], {MARK_TAG:#x}
        movsx edx, byte ptr [esi + 0x11]
        push edx
        movsx edx, byte ptr [esi + 0x12]
        push edx
        movsx ecx, byte ptr [esi + 0x10]
        mov  edx, eax
        mov  eax, dword ptr [ebx + {{MAP}}]
        call {PLACEHX:#x}
        test al, al
        jne  st_out
        mov  eax, dword ptr [edi + {F_MARK:#x}]
        mov  dl, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx - 4]
    st_out:
        ret

    e_nt:
        cmp  dl, byte ptr [eax + 0xd]
        jne  {NT_RET:#x}
        cmp  word ptr [eax + 0xe], {MARK_TAG:#x}
        jne  {NT_DEC:#x}
        push eax
        mov  eax, {REVERT_DIE}
        call {RNG_SYNC:#x}
        test eax, eax
        pop  eax
        jne  {NT_RET:#x}
        jmp  {MELT:#x}

    e_show:
        cmp  word ptr [eax + 0xe], {MARK_TAG:#x}
        jne  {AV_SHOW:#x}
        push ebp
        mov  ebp, esp
        add  esp, -8
        jmp  {FW_BODY:#x}

    get_anc:
        {{ANC}}
        ret
    """
    return pic(src, va, "ebx", {"MAP": AOWHSMAP, "STRUCT": STRUCT_CELL, "FW": FW_CELL})


CAVES = [("cave_core", SLOT[0], build_core(SLOT[0]))]
# The orphan helper as build_rng_lockstep.py leaves it: Ice -> Water, CaveIce -> CaveWater, Desert ->
# Lava when GetArmyHS is nil and rng_sync(4) != 0.
ORPHAN_BYTES = bytes.fromhex(
    "558bec0fbe01663d06007503c60100663d0d007503c6010a663d02007529535052518bda8bc3e81160f6ff85c0"
    "7514b804000000e853b1010085c074068b0c24c60109595a585b5dc3")


def checks():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    _n, va, blob = CAVES[0]
    for i, name in enumerate(ENTRIES):
        assert blob[5 * i] == 0xE9, "entry %s is not a 5-byte jmp" % name
    code = blob.rstrip(b"\x90")
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va))
    assert sum(i.size for i in ins) == len(code), "the core does not disassemble cleanly"
    for i in ins:
        if i.mnemonic == "push" and i.op_str.startswith("0x"):
            v = int(i.op_str, 16)
            assert v < 0x80 or v == 0xFFFFFFFF, "%08X: push %s (imm8 sign trap)" % (i.address, i.op_str)
    draws = [i.address for i in ins if i.mnemonic == "call" and i.op_str == "%#x" % RNG_SYNC]
    assert draws == sorted(RNG_SITES.values()), "RNG_SITES are stale: %s" % " ".join("%08X" % a for a in draws)
    assert va + len(blob) <= SLOT[1]
    d = open(P.TARGET, "rb").read()
    van = open(os.path.join(os.path.dirname(P.GAME), "AoWEPACK.dpl"), "rb").read()
    u = lambda b, v: struct.unpack_from("<I", b, P.va2off(b, v))[0]
    at = lambda b, v, n: bytes(b[P.va2off(b, v):P.va2off(b, v) + n])
    if u(d, FW_CELL) + 0xA8 != S_SHOW:
        sys.exit("ABORT: TFrozenWaterHS's Show slot moved")
    if at(van, 0x55764BD0, 6) != bytes.fromhex("558bec83c4f8") or at(d, FW_BODY, 6) != at(van, FW_BODY, 6):
        sys.exit("ABORT: vanilla Show's prologue/body is not where E_SHOW expects it")
    if at(d, NT_DEC, 14) != at(van, NT_DEC, 14):
        sys.exit("ABORT: TFrozenWaterHS.NewTurn past the hook is not vanilla")
    if at(d, ORPHAN, len(ORPHAN_BYTES)) != ORPHAN_BYTES:
        sys.exit("ABORT: the Fire Storm helper at %08X is not the known orphan" % ORPHAN)
    # Grip of Winter's land arms, which do the melt and the free
    if at(d, MELT, 5) != b"\xE9" + struct.pack("<i", 0x5582A3A0 - (MELT + 5)):
        sys.exit("ABORT: MeltIce does not enter build_gripofwinter.py's C_MELT")
    if at(d, 0x5582A3A0, 4) != bytes.fromhex("80780e00"):
        sys.exit("ABORT: C_MELT does not open with cmp byte [eax+0xE],0")
    if at(d, 0x55764B8B, 5) != b"\xE9" + struct.pack("<i", 0x5582A460 - (0x55764B8B + 5)):
        sys.exit("ABORT: TFrozenWaterHS.TerrainChanged does not enter C_HSTC")


call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
jmp_to = lambda src, dst: b"\xE9" + struct.pack("<i", dst - (src + 5))
pk = lambda v: struct.pack("<I", v)
HOOKS = [
    (H_CB, call_to(H_CB, ORPHAN), jmp_to(H_CB, ENTRY["cb"])),
    (H_CALL, bytes.fromhex("ff93d4000000"), call_to(H_CALL, ENTRY["call"]) + b"\x90"),
    (H_NT, bytes.fromhex("3a500d750e"), jmp_to(H_NT, ENTRY["nt"])),
    (S_SHOW, pk(AV_SHOW), pk(ENTRY["show"])),
]
INTERIOR = [(H_CB, H_CB + 5, H_CB, H_CB + 6),
            (H_CALL, H_CALL + 6, UPD_LO, UPD_HI),
            (H_NT, H_NT + 5, H_NT, 0x55764BAC)]
RELOC_OK = (S_SHOW,)

if __name__ == "__main__":
    print("  core %08X, %d of %d B; entries %s" % (SLOT[0], len(CAVES[0][2]), SLOT[1] - SLOT[0],
          ", ".join("%s %08X" % (n, v) for n, v in ENTRY.items())))
    checks()
    run("build_firestorm_lava", HOOKS, CAVES, SLOT, INTERIOR, reloc_ok=RELOC_OK)
