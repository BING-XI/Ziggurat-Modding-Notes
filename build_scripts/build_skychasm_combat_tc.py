#!/usr/bin/env python
r"""
build_skychasm_combat_tc.py -- the code half of Age of Wonders X's battlefields for Sky, Clear Sky and
Chasm (AoWx 1.37.426; thanks to Inioch).  AoWTCPCK.dpl only.  Data: build_skychasm_combat_art.py.
Renderer: build_aowx_sky_render.py (AoWEPACK.dpl), whose combat mode this calls.

    python build_scripts/build_skychasm_combat_tc.py            dry run + state
    python build_scripts/build_skychasm_combat_tc.py --apply
    python build_scripts/build_skychasm_combat_tc.py --undo
    python build_scripts/build_skychasm_combat_tc.py --dis      also disassemble the caves

WHAT IT DOES  (three of AoWx's five sites, re-assembled here; AoWx's addresses are its .dll's)
    TRndTacHsm.RandomMap (0x4245EC) reads the battle's centre hex and its six neighbours from the
    world map into [rnd+0x9F0+i] and paints each onto its region of the battlefield.
    * cave_cs, hook 0x424700 (6 B, the terrain read right after GetField): for the centre hex
      (i = [ebp-0x18] = 0) it records whether the battle is on Clear Sky -- terrain 0x0E with a
      hexagon (ClassID 0x20152, flag [hs+0xC]&2) whose resource guid is 0x5A1Bxxxx or 0x00AA0E02 --
      in FLAG (AoWTCPCK BSS 0x46CD00, 0 / 1), every battle.  AoWx kept the flag in AoWEPACK's BSS
      0x558FAF30, which in Ziggurat belongs to build_shipyard_income.py.
    * Layout: each of the seven regions keeps its own terrain (owner, 2026-11-21: "Per-region").
      AoWx also hooks 0x42477A and 0x424818 so that a Sky/Chasm centre turns every region Sky/Chasm
      and a Sky/Chasm neighbour of a land battle takes the centre's land, as Water does; not ported.
      So a Sky or Chasm region sits beside land regions (only flyers move on it), drawn with the
      Sky/Chasm hexagons' shore pieces at the seam.
    * cave_br, hook 0x424E83 (11 B, the bridge template's terrain switch): centre Sky -> "Sk",
      Chasm -> "Ch", so a bridge battle loads TCMaps\BrSk?000.hsm / BrCh?000.hsm (vanilla fell
      through to "Wa", water under the bridge).
    * cave_draw, hook 0x41BFB8 (6 B, TAoWCombatMap.DrawDynamicScene's prologue): calls the AoWx
      renderer's core (AoWEPACK 0x5585402A, build_aowx_sky_render.py) with eax = the combat map,
      edx = the back buffer and the pass 1 (combat) or 3 (combat, Clear Sky: FLAG set), before the
      dynamic scene is drawn.  The renderer repaints every Sky/Chasm key pixel on screen: the
      combat Sky/Chasm hexagons' base frames are its key pictures, so the battlefield animates as
      the world map does (Chasm toned as Ziggurat's).  Pass 3 needs build_aowx_sky_render.py's
      combat-Clear-Sky test (2026-11-21); an older renderer draws pass 3 as Sky.  The call is made
      only while AoWEPACK holds the renderer's prologue at the core (60 81 EC 10 05 00 00).
    PIC throughout: call/pop anchors for FLAG and the two literals "Sk" / "Ch" (Delphi constant
    strings, refcount -1); AoWEPACK's rebase delta from the AoWHSMap import cell 0x46E8D4 minus its
    link value 0x558FA040; rel32 only to System.@LStrCat's thunk 0x4010E8.

ZONE 0x0045E400-0x0045E7FF (exclusive).  BSS 0x0046CD00 (FLAG, 1 byte used of the claimed dword).
No RNG (rng_audit --owners: none added).  The renderer is display only.
COUPLINGS
    * build_aowx_sky_render.py: SKY2_CORE 0x5585402A is called from here; undo this script before
      re-laying out the renderer.  Its prologue is checked at run time and in the dry run.
    * build_skychasm_combat_art.py supplies the Sky/Chasm combat hexagons (comb_res 0x245/0x246,
      picked by terrain) and the bridge maps; without it a Sky/Chasm region has no combat
      hexagon of its own and a bridge over Sky/Chasm finds no map.
    * build_tactical_los.py edits two bytes inside RandomMap and build_wotw_anim.py /
      build_sand_storm_haze.py hook DrawDynamicScene at 0x41BFCA / 0x41BFE4: none overlaps these
      sites (checked by the interior-jump scan).
"""
import os, struct, sys

sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, jmp_to

if os.environ.get("AOW_GAME_DIR"):                      # a scratch copy locks no live file
    P.kill_aow = lambda: None
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
EPACK = os.path.join(P.GAME, "AoWEPACK.dpl")
P.IMAGE_BASE = 0x00400000
TITLE = "build_skychasm_combat_tc"

ZONE = (0x0045E400, 0x0045E800)
FLAG = 0x0046CD00
LIT_SK, LIT_CH = ZONE[0] + 0x3E8, ZONE[0] + 0x3F4      # the characters; header 8 bytes before
MAPCELL, MAPVAR = 0x0046E8D4, 0x558FA040                # AoWHSMap import cell, its link-time value
SKY2_CORE = 0x5585402A                                  # build_aowx_sky_render.py's SKY2_CORE
CORE_PRO = bytes.fromhex("6081EC10050000")             # pushal / sub esp,0x510
LSTRCAT = 0x004010E8

H_DRAW, H_CS, H_BR = 0x0041BFB8, 0x00424700, 0x00424E83
VAN = {H_DRAW: bytes.fromhex("558BEC83C4F8"),
       H_CS: bytes.fromhex("8A40148B55E8"),
       H_BR: bytes.fromhex("8B45F88A80F00900002C06")}
RANDOMMAP, RANDOMMAP_END = 0x004245EC, 0x00426390
DDS, DDS_END = 0x0041BFB8, 0x0041C040


def caves():
    z = ZONE[0]
    src = f"""
    cave_draw:
        pushad
        call d0
    d0: pop ebx
        sub ebx, d0
        mov ecx, dword ptr [ebx + {MAPCELL:#x}]
        sub ecx, {MAPVAR:#x}
        lea esi, [ecx + {SKY2_CORE:#x}]
        cmp dword ptr [esi], {struct.unpack('<I', CORE_PRO[:4])[0]:#x}
        jne d_out
        cmp word ptr [esi + 4], {struct.unpack('<H', CORE_PRO[4:6])[0]:#x}
        jne d_out
        movzx edi, byte ptr [ebx + {FLAG:#x}]
        lea edi, [edi + edi + 1]
        push edi
        call esi
    d_out:
        popad
        push ebp
        mov ebp, esp
        add esp, -8
        jmp {H_DRAW + 6:#x}

    cave_cs:
        cmp dword ptr [ebp - 0x18], 0
        jne cs_tail
        pushad
        call c0
    c0: pop ebx
        sub ebx, c0
        xor esi, esi
        cmp byte ptr [eax + 0x14], 0x0E
        jne cs_store
        movzx ecx, byte ptr [eax + 0xD]
        mov edx, dword ptr [eax + 8]
    cs_loop:
        test ecx, ecx
        je cs_store
        dec ecx
        mov edi, dword ptr [edx + ecx*4]
        cmp edi, 0x10000
        jb cs_loop
        push ecx
        push edx
        mov eax, edi
        mov edx, dword ptr [eax]
        call dword ptr [edx + 0x24]
        pop edx
        pop ecx
        cmp eax, 0x20152
        jne cs_loop
        test byte ptr [edi + 0xC], 2
        je cs_loop
        mov eax, dword ptr [edi + 8]
        cmp eax, 0x10000
        jb cs_loop
        mov eax, dword ptr [eax + 0xC]
        cmp eax, 0x00AA0E02
        je cs_yes
        shr eax, 16
        cmp eax, 0x5A1B
        jne cs_loop
    cs_yes:
        mov esi, 1
    cs_store:
        mov eax, esi
        mov byte ptr [ebx + {FLAG:#x}], al
        popad
    cs_tail:
        mov al, byte ptr [eax + 0x14]
        mov edx, dword ptr [ebp - 0x18]
        jmp {H_CS + 6:#x}

    cave_br:
        mov eax, dword ptr [ebp - 8]
        mov al, byte ptr [eax + 0x9F0]
        cmp al, 0xE
        je br_sk
        cmp al, 0xB
        je br_ch
        sub al, 6
        jmp {H_BR + 11:#x}
    br_sk:
        call b0
    b0: pop edx
        sub edx, b0
        add edx, {LIT_SK:#x}
        jmp br_cat
    br_ch:
        call b1
    b1: pop edx
        sub edx, b1
        add edx, {LIT_CH:#x}
    br_cat:
        lea eax, [ebp - 0x40]
        call {LSTRCAT:#x}
        jmp 0x424EE7
    """
    code = asm(src, z)
    labels = {}
    # label addresses: re-assemble each prefix (keystone has no symbol export)
    for name in ("cave_draw", "cave_cs", "cave_br"):
        pre = src.split("    %s:" % name)[0]
        labels[name] = z + len(asm(pre, z)) if pre.strip() else z
    assert z + len(code) <= LIT_SK - 8, "caves run into the literals"
    lits = b""
    for s in (b"Sk", b"Ch"):
        lits += struct.pack("<iI", -1, len(s)) + s + b"\0\0"
    assert len(lits) == 0x18
    return code, labels, lits


def renderer_state():
    d = open(EPACK, "rb").read()
    saved = P.IMAGE_BASE
    P.IMAGE_BASE = 0x55700000
    try:
        o = P.va2off(d, SKY2_CORE)
        pro = d[o:o + len(CORE_PRO)]
        o2 = P.va2off(d, 0x558546AB)
        t = d[o2:o2 + 7]
    finally:
        P.IMAGE_BASE = saved
    if pro != CORE_PRO:
        return "MISSING (build_aowx_sky_render.py not applied: no animation in battle)"
    return "installed, %s" % ("combat Clear Sky pass 3 supported" if t == bytes.fromhex("83BFA800000001")
                              else "pass 3 draws as Sky (re-apply build_aowx_sky_render.py)")


def main():
    code, lab, lits = caves()
    hooks = [(H_DRAW, VAN[H_DRAW], jmp_to(H_DRAW, lab["cave_draw"], 6)),
             (H_CS, VAN[H_CS], jmp_to(H_CS, lab["cave_cs"], 6)),
             (H_BR, VAN[H_BR], jmp_to(H_BR, lab["cave_br"], 11))]
    blobs = [("caves", ZONE[0], code), ("literals", LIT_SK - 8, lits)]
    interior = [(H_DRAW, H_DRAW + 6, DDS, DDS_END)] + \
        [(va, va + len(VAN[va]), RANDOMMAP, RANDOMMAP_END) for va in (H_CS, H_BR)]
    print("  renderer (AoWEPACK %08X): %s" % (SKY2_CORE, renderer_state()))
    print("  caves: " + ", ".join("%s %08X" % (n, v) for n, v in sorted(lab.items(), key=lambda x: x[1])))
    P.run(TITLE, hooks, blobs, ZONE, interior)


if __name__ == "__main__":
    main()
