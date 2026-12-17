#!/usr/bin/env python3
r"""
build_aowx_sky_edges.py -- Age of Wonders X's soft edges between Sky, Clear Sky and Chasm, and its
water shores beside them (2026-11-19).  Owner: "Yes, port the edges" (AoWx's Sky/Chasm/Clear Sky
edges and water shores).  AoWEPACK.dpl + six Images ILBs.  Dry run by default; --apply; --undo;
--dis.  Needs build_aowx_sky_render.py (its renderer animates both kinds of edge).

WHAT IT DOES
  1. VOID EDGES.  Where two different void kinds meet (Sky | Clear Sky | Chasm), TAoWHexagon.
     UpdateTransition now emits a transition: id = base + d (d = 0..2, the hex's three stored
     edges), base by (this kind, neighbour kind): Sky>Clear 0x7F, Sky>Chasm 0x70, Clear>Sky 0x7C,
     Clear>Chasm 0x76, Chasm>Sky 0x73, Chasm>Clear 0x79; +0x7C (the "zsky_trans1" set, 236-253)
     when one of four hexes around the neighbour is cliff-land {1,2,3,4,5,0xC}, where
     build_skychasm_edges.py's rims and curtains hang.  Before, all void pairs compared equal in
     CAVE R's remap and drew a hard zigzag.  The pictures are AoWx's (HEXTRANS 112-129, 236-253),
     blends of the two void tiles' key colours: the renderer's boundary handler unmixes each pixel
     into its two keys and re-renders both, so the edge animates with both sides.
     Clear Sky is terrain 0x0E with a Clear Sky hexagon (guid 0x5A1B0001-4 or 0x00AA0E02); this
     hex's kind comes from its own resource, the neighbour's from the hexagon object on its field.
  2. WATER SHORES.  A Water (0) hex beside a void draws AoWx's "wedges" instead of build_skychasm_
     edges.py's dissolves: for each void side d, the wedge id = WEDGE_BASE + 0x30*d + 0x10*(k-1)
     + 4*left + right (k = the side's kind 1 Sky / 2 Chasm / 3 Clear Sky; left, right = the kinds
     of sides d-1 and d+1, 0 if not void); land sides draw vanilla's lone-edge piece (base +
     nibble d of 0x20EBBE2D).  After the dynamic scene, the renderer runs a second pass over Water
     hexes with a void shore, which blends the hex's edge into the void per pixel (AoWx's pass 2).
     A Clear Sky neighbour now gets its own shore base 0xE0 (Sky 0xA0, Chasm 0xC0 as before).
     Ice (6) keeps vanilla's piece draw: its Sky/Chasm pieces stay build_skychasm_edges.py's
     dissolves; toward Clear Sky it draws AoWx's ice shelf pieces (IceHex 224-255).  Ice hexes are
     drawn after the renderer's first pass and the second pass skips them, so a dissolve into the
     Clear Sky tile stayed the tile's flat light blue beside a see-through Clear Sky (tried
     2026-11-19: a bright cyan band along the ice).

PROVENANCE  Transcribed from AoWx 1.37.433's AoWEPACK.dll (Inioch's caves; bytes kept in
  Modding Resources/Inioch/aowx_sky/edges_*.bin, re_tools/aowx_sky_extract.py):
    twin 0x558E12C0 (+ is_clear 0x558E1230, is_clear_field 0x558E1260, neighbour 0x558E1290,
    land_near 0x558E1500), shore 0x558E13A0, wedge draw 0x558E1EC0..0x558E2062 (kind 0x558E2001,
    draw 0x558E203D), pass-2 wrapper 0x558E1480; hfind is the renderer's 0x558DBF40 (own copy).
  Left out: AoWx's cross-level water/ice pairs ("ztwin": cave 0x558E2080, 0x558E1E10, hook
  0x5579AE6A, wedge kinds 4/5, Waterhex/IceHex 544-591, HEXTRANS 130-168).
  Changed: the wedge ids start at WEDGE_BASE 0x140 (AoWx 0x100: Waterhex 256-307 hold
  build_stygia_tint.py's twins); Ice never enters wedge mode (AoWx: only for ztwin).

SITES (AoWEPACK.dpl; each hook replaces another script's bytes, which --undo puts back)
  0x5579AA92 (5 B)  TAoWHexagon.UpdateTransition: jmp CAVE R 0x55812000 (build_chasm_sky_
                    transitions.py) -> jmp TWIN; TWIN falls through to CAVE R + 3 (after its movsx)
  0x5579AE30 (8 B)  TAoWWaterHexagon.UpdateTransitions: jmp CAVE W 0x5581A000 (build_skychasm_
                    edges.py) -> jmp SHORE; SHORE falls through to CAVE W
  0x5579B1C1 (5 B)  TAoWWaterHexagon.ShowDynamic `mov al,[esi+0x14]; test al,al` (vanilla) ->
                    jmp WEDGE; WEDGE replays them and resumes 0x5579B1C6 when it does not draw
  0x55778A6A (5 B)  TAoWHSMap.DrawDynamicScene's `call 0x558520A0` (build_los_terrain.py's dds,
                    which tail-calls THSMap.DrawDynamicScene) -> call PASS2: dds, then
                    push 2 / call the renderer's core 0x5585402A
  Slot 0x558E2100..0x558E24FF, exclusive.  PIC: rel32 only, no data.  .reloc: none under any site.

DATA FILES (Images; appended after the directory and pixel data, stripped by --undo)
  HEXTRANS.ILB   + AoWx's 36 records 112-129 / 236-253, byte for byte
  Waterhex.ILB   + AoWx's 288 wedges 256-543, byte for byte, as 320-607
  IceHex.ILB     + AoWx's 32 Clear Sky ice shelf pieces 224-255, byte for byte
  _HEXTRANS / _Waterhex / _IceHex.ILB: the same ids, halved (build_skychasm_edges.halve).  The
  renderer keys on full-size pixels only, so zoomed out the edges stay static.

Rolls: none (display only).
COUPLINGS (forward hazards)
  * build_sky_waterfalls.py (2026-11-26) sits on hook sites this script installs or chains behind
    and appends after our images in the ILBs: undo it before undoing or re-tuning this script, and
    re-apply it after.  While it is in, Water and Ice sides toward a void draw its brinks and falls.
  * Undo THIS script before undoing or re-tuning build_chasm_sky_transitions.py, build_skychasm_
    edges.py, build_los_terrain.py or build_stygia_tint.py: their hook sites hold our jumps (their
    dry runs report FOREIGN) and our images follow theirs at the ILB tails (their ilb_strip
    refuses).  Re-apply this one after.
  * build_aowx_sky_render.py: PASS2 calls its core 0x5585402A; without the renderer the pictures
    draw static and the second pass is missing.  Undo this before undoing that.
  * The shore code dereferences ImageLib.Get without a nil check: IceHex/_IceHex 224-255 must exist
    while SHORE is installed (an Ice hex beside Clear Sky draws 0xE0 + piece).
  * Blessing of Stygia (build_stygia_tint.py) tints the Water tiles; its twins do not cover the
    wedges, and the second pass keys on untinted water, so under Stygia the water edge beside a
    void is not blended.
UNPROVEN RISK: the second pass's per-frame cost on a map with many water hexes beside Sky.

    python3 -B build_scripts/build_aowx_sky_edges.py          dry run + state
    python3 -B build_scripts/build_aowx_sky_edges.py --apply
    python3 -B build_scripts/build_aowx_sky_edges.py --undo
"""
import hashlib
import json
import os
import struct
import sys

sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run, kill_aow

sys.path.insert(0, os.path.join(P.GAME, "Modding Resources", "re_tools"))
import hexfield as hf  # noqa: E402

SRC = os.path.join(P.GAME, "Modding Resources", "Inioch", "aowx_sky")
IMG = os.path.join(P.GAME, "Images")

# ---- engine
GETFIELD = 0x557020DC            # thunk HSEPack!TMapLevel.GetField(eax level, edx x, ecx y)
IMAGELIB_GET = 0x55702934        # thunk ILPACK!TCustomImageLibrary.Get(eax lib, edx id)
UT_TAIL = 0x5579AC88             # UpdateTransition: after the id is chosen (draw/store tail)
W_NEXT = 0x5579AE7B              # water UpdateTransitions: next direction
SD_RESUME, SD_EPILOGUE = 0x5579B1C6, 0x5579B546

# ---- the scripts we chain behind (their bytes must be where they put them)
CAVE_R, CAVE_W = 0x55812000, 0x5581A000
LOS_DDS = 0x558520A0
SKY2_CORE = 0x5585402A
EXPECT = [(CAVE_R, "0fbee885ff7405", "build_chasm_sky_transitions.py's CAVE R"),
          (CAVE_W, "0fbe471483f80e", "build_skychasm_edges.py's CAVE W"),
          (LOS_DDS, "60e8000000005d", "build_los_terrain.py's dds"),
          (SKY2_CORE, "6081ec10050000", "build_aowx_sky_render.py's renderer core")]

H_UT, H_WUT, H_SD, H_DDS = 0x5579AA92, 0x5579AE30, 0x5579B1C1, 0x55778A6A

# ---- layout
SLOT = (0x558E2100, 0x558E2500)
TWIN = 0x558E2100
LAND = 0x558E21C0
HFIND = 0x558E2260
ISCLR = 0x558E2280
ISCLRF = 0x558E22B0
SHORE = 0x558E22F0
WEDGE = 0x558E2330
PASS2 = 0x558E2430
ORDER = [("twin", TWIN), ("land_near", LAND), ("hfind", HFIND), ("is_clear", ISCLR),
         ("is_clear_field", ISCLRF), ("shore", SHORE), ("wedge", WEDGE), ("pass2", PASS2)]

# ---- images
WEDGE_BASE = 0x140               # AoWx 0x100
WEDGE_SHIFT = WEDGE_BASE - 0x100
CLEAR_BASE = 0xE0                # shore base of a Clear Sky side (Sky 0xA0, Chasm 0xC0)
HEXTRANS_IDS = set(range(112, 130)) | set(range(236, 254))
WATER_IDS = set(range(256 + WEDGE_SHIFT, 544 + WEDGE_SHIFT))
ICE_IDS = set(range(CLEAR_BASE, CLEAR_BASE + 32))


# ================================================================= code
def caves():
    out = []
    out.append(("twin", TWIN, asm(f"""
        movsx ebp, al
        cmp   ebp, 0xe
        je    t_own
        cmp   ebp, 0xb
        jne   t_next
    t_own:
        cmp   edi, 0xe
        je    t_nb
        cmp   edi, 0xb
        jne   t_next
    t_nb:
        mov   ecx, 2
        cmp   ebp, 0xb
        je    t_a
        mov   eax, dword ptr [esi + 8]
        call  {ISCLR:#x}
        mov   ecx, eax
    t_a:
        push  ecx
        mov   ecx, 2
        cmp   edi, 0xb
        je    t_c
        mov   eax, dword ptr [esi + 4]
        mov   eax, dword ptr [eax + 4]
        mov   edx, dword ptr [esp + 8]
        mov   ecx, dword ptr [esp + 0xc]
        call  {GETFIELD:#x}
        xor   ecx, ecx
        test  eax, eax
        je    t_c
        call  {ISCLRF:#x}
        mov   ecx, eax
    t_c:
        pop   eax
        cmp   eax, ecx
        je    t_done
        lea   eax, [eax + eax*2]
        add   eax, ecx
        mov   dl, 0x7f
        cmp   eax, 1
        je    t_id
        mov   dl, 0x70
        cmp   eax, 2
        je    t_id
        mov   dl, 0x7c
        cmp   eax, 3
        je    t_id
        mov   dl, 0x76
        cmp   eax, 5
        je    t_id
        mov   dl, 0x73
        cmp   eax, 6
        je    t_id
        mov   dl, 0x79
    t_id:
        mov   al, dl
        add   al, bl
        mov   edx, dword ptr [esp + 4]
        mov   ecx, dword ptr [esp + 8]
        push  eax
        call  {LAND:#x}
        test  eax, eax
        pop   eax
        je    t_store
        add   al, 0x7c
    t_store:
        movzx edx, bl
        mov   byte ptr [esi + edx + 0x10], al
    t_done:
        jmp   {UT_TAIL:#x}
    t_next:
        jmp   {CAVE_R + 3:#x}
    """, TWIN)))
    out.append(("land_near", LAND, asm(f"""
        push  ebx
        push  edi
        mov   edi, edx
        mov   ebx, ecx
        lea   edx, [edi - 1]
        mov   ecx, edi
        and   ecx, 1
        lea   ecx, [ebx + ecx - 1]
        call  l_test
        test  eax, eax
        jne   l_yes
        lea   edx, [edi + 1]
        mov   ecx, edi
        and   ecx, 1
        lea   ecx, [ebx + ecx - 1]
        call  l_test
        test  eax, eax
        jne   l_yes
        mov   edx, edi
        lea   ecx, [ebx - 1]
        call  l_test
        test  eax, eax
        jne   l_yes
        lea   edx, [edi - 1]
        mov   ecx, edi
        and   ecx, 1
        add   ecx, ebx
        call  l_test
        test  eax, eax
        jne   l_yes
        xor   eax, eax
        jmp   l_out
    l_yes:
        mov   eax, 1
    l_out:
        pop   edi
        pop   ebx
        ret
    l_test:
        test  edx, edx
        js    l_no
        test  ecx, ecx
        js    l_no
        mov   eax, dword ptr [esi + 4]
        mov   eax, dword ptr [eax + 4]
        cmp   edx, dword ptr [eax + 0xc]
        jge   l_no
        cmp   ecx, dword ptr [eax + 0x10]
        jge   l_no
        call  {GETFIELD:#x}
        test  eax, eax
        je    l_no
        movsx eax, byte ptr [eax + 0x14]
        cmp   eax, 0xf
        ja    l_no
        mov   ecx, 0x103e
        bt    ecx, eax
        jae   l_no
        mov   eax, 1
        ret
    l_no:
        xor   eax, eax
        ret
    """, LAND)))
    out.append(("hfind", HFIND, asm("""
        mov   eax, dword ptr [esi + ecx*4]
        cmp   eax, 0x10000
        jb    h_no
        push  ecx
        push  edx
        push  eax
        mov   edx, dword ptr [eax]
        call  dword ptr [edx + 0x24]
        cmp   eax, 0x20152
        pop   eax
        pop   edx
        pop   ecx
        je    h_ret
    h_no:
        xor   eax, eax
    h_ret:
        ret
    """, HFIND)))
    out.append(("is_clear", ISCLR, asm("""
        test  eax, eax
        je    c_no
        mov   eax, dword ptr [eax + 0xc]
        cmp   eax, 0xaa0e02
        je    c_yes
        shr   eax, 0x10
        cmp   eax, 0x5a1b
        je    c_yes
    c_no:
        xor   eax, eax
        ret
    c_yes:
        mov   eax, 1
        ret
    """, ISCLR)))
    out.append(("is_clear_field", ISCLRF, asm(f"""
        push  esi
        movzx ecx, byte ptr [eax + 0xd]
        mov   esi, dword ptr [eax + 8]
    f_loop:
        dec   ecx
        js    f_no
        call  {HFIND:#x}
        test  eax, eax
        je    f_loop
        mov   eax, dword ptr [eax + 8]
        cmp   eax, 0x10000
        jb    f_loop
        push  ecx
        call  {ISCLR:#x}
        pop   ecx
        test  eax, eax
        je    f_loop
        pop   esi
        ret
    f_no:
        xor   eax, eax
        pop   esi
        ret
    """, ISCLRF)))
    out.append(("shore", SHORE, asm(f"""
        cmp   byte ptr [edi + 0x14], 0xe
        jne   {CAVE_W:#x}
        push  ecx
        push  edx
        mov   eax, edi
        call  {ISCLRF:#x}
        pop   edx
        pop   ecx
        test  eax, eax
        je    {CAVE_W:#x}
        mov   eax, dword ptr [esp + 8]
        mov   byte ptr [ebx + eax + 0x19], {CLEAR_BASE:#x}
        jmp   {W_NEXT:#x}
    """, SHORE)))
    out.append(("wedge", WEDGE, asm(f"""
        movzx eax, byte ptr [esi + 0x14]
        test  eax, eax
        je    {SD_EPILOGUE:#x}
        mov   edx, dword ptr [esi + 4]
        cmp   byte ptr [edx + 0x14], 0
        jne   w_vanilla
        xor   ecx, ecx
    w_scan:
        call  w_kind
        test  eax, eax
        jne   w_mode
        inc   ecx
        cmp   ecx, 6
        jb    w_scan
    w_vanilla:
        mov   al, byte ptr [esi + 0x14]
        test  al, al
        jmp   {SD_RESUME:#x}
    w_mode:
        xor   edi, edi
    w_dir:
        movzx eax, byte ptr [esi + 0x14]
        bt    eax, edi
        jae   w_next
        mov   ecx, edi
        call  w_kind
        test  eax, eax
        jne   w_void
        movzx edx, byte ptr [esi + edi + 0x1a]
        lea   ecx, [edi + edi*4]
        mov   eax, 0x20ebbe2d
        shr   eax, cl
        and   eax, 0x1f
        add   edx, eax
        call  w_draw
        jmp   w_next
    w_void:
        dec   eax
        shl   eax, 4
        mov   ebx, eax
        lea   ecx, [edi + 5]
        cmp   ecx, 6
        jb    w_l
        sub   ecx, 6
    w_l:
        call  w_kind
        shl   eax, 2
        add   ebx, eax
        lea   ecx, [edi + 1]
        cmp   ecx, 6
        jb    w_r
        sub   ecx, 6
    w_r:
        call  w_kind
        add   ebx, eax
        imul  eax, edi, 0x30
        add   ebx, eax
        lea   edx, [ebx + {WEDGE_BASE:#x}]
        call  w_draw
    w_next:
        inc   edi
        cmp   edi, 6
        jb    w_dir
        jmp   {SD_EPILOGUE:#x}
    w_kind:
        movzx eax, byte ptr [esi + 0x14]
        bt    eax, ecx
        jae   w_k0
        movzx eax, byte ptr [esi + ecx + 0x1a]
        cmp   eax, 0xa0
        jb    w_k0
        sub   eax, 0xa0
        shr   eax, 5
        inc   eax
        ret
    w_k0:
        xor   eax, eax
        ret
    w_draw:
        mov   eax, dword ptr [ebp - 0x1c]
        call  {IMAGELIB_GET:#x}
        test  eax, eax
        je    w_d0
        mov   ecx, dword ptr [ebp - 0x10]
        sub   ecx, 0x20
        mov   edx, dword ptr [ebp - 0xc]
        sub   edx, 0x13
        push  ebx
        push  dword ptr [ebp + 8]
        mov   ebx, dword ptr [eax]
        call  dword ptr [ebx + 0x84]
        pop   ebx
    w_d0:
        ret
    """, WEDGE)))
    out.append(("pass2", PASS2, asm(f"""
        push  eax
        push  edx
        call  {LOS_DDS:#x}
        pop   edx
        pop   eax
        push  2
        call  {SKY2_CORE:#x}
        ret
    """, PASS2)))
    for (n, va, b), (_n2, nxt) in zip(out, ORDER[1:] + [(None, SLOT[1])]):
        assert va + len(b) <= nxt, "%s (%d B) runs into the next cave" % (n, len(b))
    check_code(out)
    return out


def check_code(out):
    """every branch lands on an instruction of its own cave or on a known outside target"""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    outside = {GETFIELD, IMAGELIB_GET, UT_TAIL, W_NEXT, SD_RESUME, SD_EPILOGUE, CAVE_R + 3,
               CAVE_W, LOS_DDS, SKY2_CORE, LAND, HFIND, ISCLR, ISCLRF}
    for n, va, b in out:
        ins = list(md.disasm(b, va))
        assert sum(i.size for i in ins) == len(b), "%s: disassembly stops early" % n
        starts = {i.address for i in ins}
        for i in ins:
            if i.mnemonic == "call" or i.mnemonic.startswith("j"):
                try:
                    t = int(i.op_str, 16)
                except ValueError:
                    continue
                assert t in starts or t in outside, "%s %08X: branch to %08X" % (n, i.address, t)


def hooks():
    return [
        (H_UT, P.jmp_to(H_UT, CAVE_R, 5), P.jmp_to(H_UT, TWIN, 5)),
        (H_WUT, P.jmp_to(H_WUT, CAVE_W, 8), P.jmp_to(H_WUT, SHORE, 8)),
        (H_SD, bytes.fromhex("8a461484c0"), P.jmp_to(H_SD, WEDGE, 5)),
        (H_DDS, b"\xE8" + struct.pack("<i", LOS_DDS - (H_DDS + 5)),
         b"\xE8" + struct.pack("<i", PASS2 - (H_DDS + 5))),
    ]


INTERIOR = [(H_UT, H_UT + 5, 0x5579A9E0, 0x5579AD98),
            (H_WUT, H_WUT + 8, 0x5579AD98, 0x5579AEAC),
            (H_SD, H_SD + 5, 0x5579AFB4, 0x5579B54E),
            (H_DDS, H_DDS + 5, 0x55778A66, 0x55778A8A)]


def check_chain(d):
    bad = []
    for va, hexb, who in EXPECT:
        o = P.va2off(d, va)
        if d[o:o + len(hexb) // 2].hex() != hexb:
            bad.append(who)
    return bad


# ================================================================= images
def load(name):
    man = json.load(open(os.path.join(SRC, "manifest.json")))["edges"]
    b = open(os.path.join(SRC, name), "rb").read()
    if hashlib.sha256(b).hexdigest() != man[name]["sha256"]:
        sys.exit("ABORT: %s does not match its manifest" % name)
    return b


def source_records(name, shift=0):
    """[(record, payload)] of a stand-alone source ILB, ids + shift"""
    d = load(name)
    R = hf.read_records(d)
    out = []
    for r in R['recs']:
        p = d[R['imgdir'] + r['offset']:][:r['size']]
        r = dict(r)
        r['id'] += shift
        out.append((r, p, hf.decode_image(d, R['recs'][len(out)], R['imgdir'])))
    return out


def ilb_plan(undo):
    import build_skychasm_edges as SK
    plan = []
    srcs = {}
    if not undo:
        srcs['hextrans'] = source_records("hextrans_void.ilb")
        srcs['water'] = source_records("waterhex_wedge.ilb", WEDGE_SHIFT)
        srcs['ice'] = source_records("icehex_clear.ilb")
    for key, fname, ids in (('hextrans', "HEXTRANS.ILB", HEXTRANS_IDS), ('water', "Waterhex.ILB", WATER_IDS),
                            ('ice', "IceHex.ILB", ICE_IDS)):
        for half in (False, True):
            path = os.path.join(IMG, ("_" if half else "") + fname)
            d = open(path, "rb").read()
            try:
                base = hf.ilb_strip(d, ids)
            except ValueError as e:
                sys.exit("ABORT: %s: %s" % (os.path.basename(path), e))
            R = hf.read_records(base)
            clash = [r['id'] for r in R['recs'] if r['id'] in ids]
            if clash:
                sys.exit("ABORT: %s already uses ids %s" % (os.path.basename(path), clash[:6]))
            if undo:
                plan.append((path, d, base))
                continue
            tpl = R['recs'][-1]
            items, want = [], {}
            for r, p, im in srcs[key]:
                if half:
                    h = SK.halve(im)
                    items.append(hf.image_record(tpl, r['id'], r['name'].decode("latin1"), h, tpl['tr']))
                    want[r['id']] = (None, h)
                else:
                    assert r['pixfmt'] == tpl['pixfmt'] and r['type'] in (17, 18), \
                        "%s: AoWx record %d has another pixel format" % (fname, r['id'])
                    items.append((r, p))
                    want[r['id']] = (p, im)
            new = hf.ilb_append(base, items)
            R0, R1 = hf.read_records(base), hf.read_records(new)
            f = lambda r: {k: v for k, v in r.items() if k not in ('start', 'raw')}
            m1 = {r['id']: r for r in R1['recs']}
            for r in R0['recs']:
                assert f(m1[r['id']]) == f(r), "%s: shipped record %d changed" % (fname, r['id'])
                a = base[R0['imgdir'] + r['offset']:][:r['size']]
                b = new[R1['imgdir'] + r['offset']:][:r['size']]
                assert a == b, "%s: shipped pixels %d changed" % (fname, r['id'])
            assert set(m1) - set(r['id'] for r in R0['recs']) == ids
            for iid, (p, im) in want.items():
                if p is not None:
                    assert new[R1['imgdir'] + m1[iid]['offset']:][:m1[iid]['size']] == p, \
                        "%s: AoWx image %d not byte for byte" % (fname, iid)
                got = hf.decode_image(new, m1[iid], R1['imgdir'])
                mask = lambda i: bytes(v > 0 for v in i.getchannel("A").tobytes())
                assert mask(got) == mask(im), "%s: image %d did not round-trip" % (fname, iid)
            plan.append((path, d, new))
    return plan


# ================================================================= main
def main():
    argv = sys.argv[1:]
    apply_, undo = "--apply" in argv, "--undo" in argv
    cv = caves()
    hk = hooks()
    d = open(P.TARGET, "rb").read()
    bad = check_chain(d)
    if bad:
        print("  chained code missing: %s" % "; ".join(bad))
        if apply_:
            sys.exit("ABORT: apply those scripts first")
    plan = ilb_plan(undo)
    for path, old, new in plan:
        print("  %-14s %s" % (os.path.basename(path), "current" if old == new else
                              "%d -> %d B" % (len(old), len(new))))
    if undo:
        run("build_aowx_sky_edges (AoWEPACK.dpl)", hk, cv, SLOT, INTERIOR, argv)
    if (apply_ or undo) and any(old != new for _p, old, new in plan):
        kill_aow()
        for path, old, new in plan:
            if old != new:
                open(path, "wb").write(new)
                assert open(path, "rb").read() == new
                print("    %s %s" % ("RESTORED" if undo else "WRITTEN", os.path.basename(path)))
    if not undo:
        run("build_aowx_sky_edges (AoWEPACK.dpl)", hk, cv, SLOT, INTERIOR, argv)


if __name__ == "__main__":
    main()
