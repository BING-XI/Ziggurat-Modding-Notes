#!/usr/bin/env python3
r"""
build_aowx_sky_render.py -- Age of Wonders X's animated Sky, Clear Sky and Chasm (2026-11-19).
AoWEPACK.dpl only.  Owner: "pull in AoWx's graphics for sky and chasm terrains"; full animated look;
the Chasm "less saturated/magical looking, more like just a dark black pit", its lightning "less
frequent"; on the Firmament and below, AoWx's method.  Dry run by default; --apply; --undo.

WHAT IT DOES  (in play and in the editor, every frame)
    Every Sky, Clear Sky and Chasm hex pixel that still shows its tile picture is repainted:
    * Sky: the tile with its bright pixels twinkling, the level below at 48/256, soft clouds
      drifting over it (two octaves of a 256x256 tileable noise, each scrolling its own way).
    * Clear Sky: the same over the level below at 160/256, whiter clouds.
    * Chasm: the tile pulled toward a dark nebula colour where the noise is low, darkened where it
      is high, and crack-shaped lightning (a second 256x256 texture) flaring on a flicker table.
    * Boundary pixels between two void types and of water shores are unmixed into their two key
      colours and both re-rendered (AoWx's handlers, on AoWx's transition pictures, which
      build_aowx_sky_edges.py adds).
    The level below is the parallax image build_sky_parallax.py introduced (AoWx took it over):
    level L's own view shows the level twin_strict(L, down) gives, rendered through the engine's
    scene path at 0.6 size, folded into a tile that wraps in x and y, scrolling at 1/4 of the view.
    Levels stack: while the level below holds Sky, the one below it is rendered first and shows
    through that level's Sky in its image (up to 3 deep), as AoWx 1.37.433 does.  No haze.
    The cache is rebuilt on a level change, a map or pixel-format change, and after any 2 s without
    a frame (AoWx's rule: a dialog or battle may have changed the level below).

PROVENANCE  The per-pixel renderer is AoWx 1.37.433's own machine code ("SKY2" cave 0x558CB010,
    handlers 0x558DB000, helper 0x558DBF40) and data (curves and colours 0x558CC000, the 27 key
    pictures 0x558CD000, sector masks 0x558DBB00, cloud noise 0x5588C000, crack texture
    0x5589C000), read from Modding Resources/Inioch/aowx_sky (re_tools/aowx_sky_extract.py,
    sha256-checked) and RELOCATED here: capstone walks every instruction; each rel32 branch, each
    [ebp+VA] displacement and the PIC anchor immediate that points into a moved block is rewritten
    to the new address; every other absolute in 0x5580..0x5590xxxx must be on a short keep list
    (the map global, an IAT slot) or the build aborts.  Instruction lengths never change.
    The glue is this script's own: glue_below (AoWx 0x558E1920's contract: fill [edi+0x10..0x20]
    with the below image, its wrap periods and origin), glue_tick (0x558E1C49: timeGetTime through
    HSEPack's import slot 0x55630988), has_sky, the level driver and the rebuild, which is
    build_sky_parallax.py's with AoWx's three changes: the level to render is a parameter, the
    rebuild runs the renderer over each chunk when a lower image exists (stacked levels), and the
    tile buffer carries a 16-byte header {capacity, width, height}.
    Ziggurat's own changes to AoWx's data (owner, 2026-11-19), all in the TUNING block below:
    the Chasm nebula and both crack colours desaturated toward grey, the flicker baseline lowered,
    the flicker table lengthened to 128 entries with one flash (AoWx: 64 with two), so a crack
    flashes half as often and the small flicker is gone.  The two `and eax,0x3F` that index it
    become `and eax,0x7F` (same length).
    The star twinkle (owner, 2026-12-06: "too many stars visible at any one time ... cycle four
    times as slowly, with twice as long of the cycle spent in the dimmed/invisible state"): a Sky
    star pixel (565 r + g/2 + b >= 44) is scaled by a table indexed by
    ((x>>1)*7 + (y>>1)*13 + t/60 ms) & 63; AoWx's 64 entries are 255 with one cosine dip to 65
    (half-width 9 entries), so a 3.84 s cycle with 27 % of it dimmed.  Ziggurat's table has 256
    entries (+0x800; a 15.36 s cycle at the same 60 ms step) and a dip of half-width 72 entries,
    55 % of it dimmed.  The phase multipliers become 28 and 52 (each star keeps AoWx's phase, the
    pattern only runs four times as slowly) and the `and eax,0x3F` becomes `movzx eax,al`; all
    three same length.  Clear Sky does not twinkle (map or battle); a battle on Sky does (pass 1).

HOW
    Hook TAoWHSMap.DrawDynamicScene's entry 0x55778A60 (6 B; the relocated SKY2 entry replays
    push ebx / push esi / mov esi,edx / mov ebx,eax and returns to 0x55778A66) -- the hook
    build_sky_parallax.py, build_sky_anim.py and build_sky_mosaic.py use, so all four are mutually
    exclusive.  This script takes over build_sky_parallax.py's exclusive slot and BSS:
    slot 0x55852200..0x55899FFF, BSS 0x558FAF00..0x558FAF1B laid out as
        +00 G_BUF  +04 G_MW  +08 G_MH  +0C VALID (0 / 1 = 565 / 2 = 555)  +0D NESTED  +0E RLEVEL
        +0F CLEVEL  +10 G_MAP  +14 G_TICK  +18 G_LOWER (a tile with its header, during a rebuild)
    Layout: glue 0x55852200, rebuild 0x55852800, recip 0x55853C00, zero dword 0x55853C20, sky2
    0x55854000 (entry 0x55854010), hand 0x55855000, hfind 0x55855700, tables 0x55856000 (128-entry
    flicker at +0x700, 256-entry twinkle at +0x800), keys 0x55857000, sectors 0x55865000, cloud
    0x55866000, crack 0x55876000, end 0x55886000.
    AoWx's 0x558FAF30 test (in AoWx a flag its AoWTCPCK RandomMap sets for a battle on Clear Sky;
    0x558FAF30 is build_shipyard_income.py's here) is rewritten in place, same length, to
    `cmp dword [edi+0xA8],1` (2026-11-21): pass 3 -- a battle on Clear Sky, called by
    build_skychasm_combat_tc.py -- draws Sky key pixels as the Clear Sky pictures, pass 1 as Sky.
    ZERO is no longer read.  --apply rewrites the 2026-11-19 and 2026-11-21 builds in place (hook
    unchanged, only 0x55852200..0x55885FFF rewritten, so build_fame.py's slot is kept).  AoWx's pass 2 (water hexes, after THSMap.DrawDynamicScene) is called by
    build_aowx_sky_edges.py's pass2 (call retarget 0x55778A6A): push 2 / call SKY2_CORE.

Rolls: none (display only; timeGetTime drives the animation).  PIC: call/pop delta for data, BSS
and IAT; rel32 for engine calls.  .reloc: none under the hook or the slot.
COUPLINGS
    * build_skychasm_combat_tc.py (AoWTCPCK) calls SKY2_CORE with pass 1 / 3 from the combat map's
      DrawDynamicScene (it checks the core's prologue first): undo it before re-laying out this script.
    * build_aowx_sky_edges.py calls SKY2_CORE (0x5585402A) for pass 2 and relies on the handlers:
      undo it before undoing or re-laying out this script.
    * build_sky_parallax.py: replaced.  --apply accepts its installed bytes (hook to 0x55852200 and
      its cave_main prologue) and overwrites the slot; --undo leaves the hook vanilla and the slot
      zero -- run build_sky_parallax.py --apply afterwards to get the Ziggurat parallax back.
    * build_sky_anim.py / build_sky_mosaic.py: same hook and slot, mutually exclusive (refused).
    * build_aowx_sky_art.py supplies the key pictures in Release.hss (Sky 8, Clear Sky 4; Chasm's
      15 are Ziggurat's already).  Without it Sky keeps Ziggurat's starry tiles and only Chasm moves.
    * build_maplevel4.py v6's twin_strict (0x55844100) gives the level below (required).
    * build_skychasm_edges.py's curtains, fades and rims are not keys and are left as drawn.
UNPROVEN RISK: AoWz.exe was not run.  The per-frame cost on a full-screen Sky view in the game.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm
import build_sky_parallax as PX

GAME = P.GAME
SRC = os.path.join(GAME, "Modding Resources", "Inioch", "aowx_sky")
HOOK, HOOK_ORIG, RESUME = PX.HOOK, PX.HOOK_ORIG, PX.RESUME
SLOT = (0x55852200, 0x5589A000)
MAPVAR, GETLVL, FMT565, FMT555 = PX.MAPVAR, PX.GETLVL, PX.FMT565, PX.FMT555
TWIN_STRICT = 0x55844100
HSE_GETLVL_VA = 0x55608D48              # HSEPack's own TMapContainer.GetMapLevel
HSE_TIMEGETTIME = 0x55630988            # HSEPack IAT: winmm!timeGetTime
IAT_HSE_GETLVL = 0x558FBEA8             # AoWEPACK IAT: HSEPack!TMapContainer.GetMapLevel
IAT_GETMEM, IAT_FREEMEM = PX.IAT_GETMEM, PX.IAT_FREEMEM

# ---- layout
GLUE = 0x55852200
REBUILD = 0x55852800
RECIP = 0x55853C00
ZERO = 0x55853C20
NEW = dict(sky2=0x55854000, hand=0x55855000, hfind=0x55855700, tables=0x55856000,
           keys=0x55857000, sectors=0x55865000, cloud=0x55866000, crack=0x55876000)
FLICK128 = NEW["tables"] + 0x700
SKY2_ENTRY = NEW["sky2"] + 0x10         # push 0 / call core / replay prologue / jmp RESUME
SKY2_CORE = NEW["sky2"] + 0x2A          # (pass pushed) pushad ... popad / ret 4

# ---- BSS (build_sky_parallax.py's, re-laid out)
G = 0x558FAF00
G_BUF, G_MW, G_MH = G, G + 4, G + 8
G_VALID, G_NESTED, G_RLEVEL, G_CLEVEL = G + 0xC, G + 0xD, G + 0xE, G + 0xF
G_MAP, G_TICK, G_LOWER = G + 0x10, G + 0x14, G + 0x18

# ---- AoWx source blocks: name -> (va, length) and code ranges to walk
CODE_RANGES = {"sky2": [(0x558CB010, 0x558CBCE5)],
               "hand": [(0x558DB000, 0x558DB014), (0x558DB020, 0x558DB65B)],
               "hfind": [(0x558DBF40, 0x558DBF5F)]}
SPECIAL = {0x558E1920: "glue_below", 0x558E1C49: "glue_tick", 0x558FAF30: ZERO}
KEEP = {MAPVAR, IAT_HSE_GETLVL}
FLICK_SRC = 0x558CC580

# ---- TUNING (Ziggurat's changes to AoWx's data; AoWx's values in the comments)
#   colours are RGB565 channel values (r 0..31, g 0..63, b 0..31)
CHASM_NEBULA = (3, 6, 4)                # AoWx (11, 8, 17): purple
CHASM_FLASH = (16, 32, 18)              # AoWx (24, 30, 31): the crack flash, purple-white
CHASM_GLOW = (12, 25, 14)               # AoWx (18, 24, 27): the crack glow toward which A pulls
FLICKER_BASE = 10                       # AoWx 30: crack strength between flashes (/256)
FLICKER_FLASH = (255, 235, 80)          # AoWx (255, 235, 80) at 4..6, plus a 100 at 19
FLICKER_LEN = 128                       # AoWx 64
TWINKLE_LEN = 256                       # AoWx 64: star twinkle steps of 60 ms (3.84 s; 256 = 15.36 s)
TWINKLE_DIP = 18                        # AoWx 9: half-width of the dip to 65/256, in 64ths of the
                                        # cycle (27 % of the cycle dimmed; 18 = 55 %)
TWINKLE_SRC = 0x558CC540                # AoWx's 64-entry twinkle table (tables +0x540)
TWINKLE_CODE = 0x558CB8AF               # AoWx: imul eax,eax,7 ... and eax,0x3F / movzx ecx,[ebp+eax+tbl]


def twinkle_table(n, dip):
    """AoWx's twinkle (sky_clouds_art.luts), n entries: 255, one cosine dip to 65 centred at 40/64"""
    import math
    s, c, out = n // 64, 40 * (n // 64), []
    for i in range(n):
        d = min(abs(i - c), n - abs(i - c)) / s
        x = 0.5 + 0.5 * math.cos(min(d / dip, 1.0) * math.pi)
        out.append(int(round(255 - 190 * x)))
    return bytes(out)


def twinkle_code(n):
    """the 27 bytes at TWINKLE_CODE (relocated) for an n-entry table"""
    s = n // 64
    mask = {1: "83E03F", 2: "83E07F", 4: "0FB6C0"}[s]   # and eax,0x3F / and eax,0x7F / movzx eax,al
    tbl = NEW["tables"] + (0x540 if n == 64 else 0x800)
    return (bytes([0x6B, 0xC0, 7 * s]) + bytes.fromhex("8B4F7CD1E9") + bytes([0x6B, 0xC9, 13 * s]) +
            bytes.fromhex("01C8034734" + mask + "0FB68C05") + struct.pack("<I", tbl))


def load_source():
    man = json.load(open(os.path.join(SRC, "manifest.json")))
    out = {}
    for name, info in man["blocks"].items():
        b = open(os.path.join(SRC, name + ".bin"), "rb").read()
        if hashlib.sha256(b).hexdigest() != info["sha256"] or len(b) != info["length"]:
            sys.exit("ABORT: %s.bin does not match its manifest" % name)
        out[name] = (info["va"], b)
    return man["aowx_version"], out


def addr_map(src, glue_addrs):
    blocks = [(va, va + len(b), NEW[name]) for name, (va, b) in src.items()]

    def m(v):
        v &= 0xFFFFFFFF
        if v in SPECIAL:
            s = SPECIAL[v]
            return glue_addrs[s] if isinstance(s, str) else s
        if v == FLICK_SRC and FLICKER_LEN != 64:
            return FLICK128
        for lo, hi, dst in blocks:
            if lo <= v < hi:
                return dst + (v - lo)
        return None
    return m


def relocate(name, va0, blob, m):
    """-> relocated bytes of one code block; aborts on any unmapped absolute in AoWEPACK cave space"""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from capstone.x86 import X86_OP_IMM, X86_OP_MEM
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    out = bytearray(blob)
    delta = NEW[name] - va0
    flick_and = []
    for lo, hi in CODE_RANGES[name]:
        pos, prev = lo, None
        for i in md.disasm(blob[lo - va0:hi - va0], lo):
            pos = i.address + i.size
            off = i.address - va0
            new_ip = i.address + delta
            grp = i.groups
            is_branch = i.mnemonic == "call" or i.mnemonic.startswith("j") or i.mnemonic.startswith("loop")
            for op in i.operands:
                if op.type == X86_OP_IMM and is_branch:
                    t = op.imm & 0xFFFFFFFF
                    inside = any(a <= t < b for a, b in CODE_RANGES[name])
                    if i.size == 2 or (i.bytes[0] in (0xEB,) or 0x70 <= i.bytes[0] <= 0x7F):
                        assert inside, "%s %08X: short branch leaves its block" % (name, i.address)
                        continue
                    nt = (t + delta) if inside else m(t)
                    if nt is None:
                        nt = t
                        assert t < 0x5580BDEE, "%s %08X: rel32 to unmapped cave %08X" % (name, i.address, t)
                    struct.pack_into("<i", out, off + i.size - 4, nt - (new_ip + i.size))
                elif op.type == X86_OP_MEM and op.mem.disp:
                    v = op.mem.disp & 0xFFFFFFFF
                    if 0x5580BDEE <= v < 0x55A00000:
                        nv = m(v)
                        if nv is None:
                            assert v in KEEP, "%s %08X: unmapped [disp] %08X" % (name, i.address, v)
                            continue
                        assert i.disp_size == 4
                        struct.pack_into("<I", out, off + i.disp_offset, nv)
                        if v == FLICK_SRC and prev is not None:
                            flick_and.append(prev)
                elif op.type == X86_OP_IMM:
                    v = op.imm & 0xFFFFFFFF
                    if 0x5580BDEE <= v < 0x55A00000:
                        if any(a <= v < b for a, b in CODE_RANGES[name]):
                            nv = v + delta
                        else:
                            nv = m(v)
                        if nv is None:
                            assert v in KEEP, "%s %08X: unmapped immediate %08X" % (name, i.address, v)
                            continue
                        assert i.imm_size == 4
                        struct.pack_into("<I", out, off + i.imm_offset, nv)
            prev = i
        assert pos == hi, "%s: disassembly ended at %08X, not %08X" % (name, pos, hi)
    if FLICKER_LEN != 64 and name == "sky2":
        assert FLICKER_LEN == 128
        assert len(flick_and) == 2, "%s: expected 2 flicker reads, found %d" % (name, len(flick_and))
        for ins in flick_and:
            assert ins.bytes == b"\x83\xe0\x3f", "%s %08X: flicker index is not and eax,0x3F" % (name, ins.address)
            out[ins.address - va0 + 2] = 0x7F
    return bytes(out)


def tuned_tables(t, twinkle):
    n, dip = twinkle
    assert twinkle_table(64, 9) == t[0x540:0x580], "AoWx's twinkle table is not the luts() curve"
    t = bytearray(t)
    if n == 64:
        t[0x540:0x580] = twinkle_table(n, dip)
    else:
        assert not any(t[0x800:0x800 + n]), "tables +0x800 is not free"
        t[0x800:0x800 + n] = twinkle_table(n, dip)
    struct.pack_into("<3i", t, 0x5F0, *CHASM_NEBULA)
    struct.pack_into("<3i", t, 0x5C0 + 2 * 12, *CHASM_FLASH)
    struct.pack_into("<3i", t, 0x5FC, *CHASM_GLOW)
    fl = [FLICKER_BASE] * FLICKER_LEN
    fl[4:4 + len(FLICKER_FLASH)] = FLICKER_FLASH
    assert not any(t[0x700:0x700 + FLICKER_LEN]), "tables +0x700 is not free"
    t[0x700:0x700 + FLICKER_LEN] = bytes(fl)
    if FLICKER_LEN == 64:
        t[0x580:0x5C0] = bytes(fl)
    return bytes(t)


def has_sky_fn(tag):
    """ebx = TMapLevel, [esp+4..+0x10] = x0, x1, y0, y1 (caller frame, after our call) -> eax = 1 if
    any field in the clamped window is terrain 0x0E.  Clobbers eax, ecx, edx."""
    return f"""
    {tag}:
        push esi
        push edi
        mov  ecx, [esp+0xC]
        test ecx, ecx
        jge  {tag}a
        xor  ecx, ecx
    {tag}a:
        mov  esi, [esp+0x10]
        cmp  esi, [ebx+0xC]
        jle  {tag}b
        mov  esi, [ebx+0xC]
    {tag}b:
        mov  edi, [esp+0x18]
        cmp  edi, [ebx+0x10]
        jle  {tag}x
        mov  edi, [ebx+0x10]
    {tag}x:
        cmp  ecx, esi
        jge  {tag}no
        mov  edx, [esp+0x14]
        test edx, edx
        jge  {tag}y
        xor  edx, edx
    {tag}y:
        cmp  edx, edi
        jge  {tag}nx
        mov  eax, [ebx+0x74]
        mov  eax, [eax+ecx*4]
        push esi
        mov  esi, [ebx+0x78]
        add  eax, [esi+edx*4]
        pop  esi
        cmp  byte ptr [eax+0x14], 0x0E
        je   {tag}yes
        inc  edx
        jmp  {tag}y
    {tag}nx:
        inc  ecx
        jmp  {tag}x
    {tag}yes:
        mov  eax, 1
        jmp  {tag}r
    {tag}no:
        xor  eax, eax
    {tag}r:
        pop  edi
        pop  esi
        ret"""


GLUE_TICK = GLUE                        # AoWx 0x558E1C49: eax = HSEPack delta -> eax = ms
GLUE_BELOW = GLUE + 0x10                # AoWx 0x558E1920


def build_glue():
    """glue_tick at GLUE; glue_below (with driver, free_lower, has_sky) at GLUE+0x10.
    glue_below: eax = map, edx = back-buffer desc, ecx = its pixel format, edi = renderer frame,
    ebp = delta; fills [edi+0x10] buffer (0 = none), +0x14 / +0x18 wrap periods, +0x1C / +0x20
    origin.  Preserves every register.  Frame after pushad + sub esp,8: [esp] the level below,
    [esp+8+0x14] the saved edx (desc)."""
    tick = asm(f"""
        call dword ptr [eax + {HSE_TIMEGETTIME:#x}]
        ret
    """, GLUE_TICK)
    assert len(tick) <= 0x10
    src = f"""
    glue_below:
        mov  dword ptr [edi+0x10], 0
        cmp  dword ptr [edi+0xA8], 0
        jne  gb_ret
        pushad
        sub  esp, 8
        mov  esi, eax
        cmp  byte ptr [ebp + {G_NESTED:#x}], 0
        je   gb_live
        mov  eax, [ebp + {G_LOWER:#x}]
        test eax, eax
        jz   gb_out
        mov  [edi+0x10], eax
        mov  ecx, [eax-12]
        mov  [edi+0x14], ecx
        mov  ecx, [eax-8]
        mov  [edi+0x18], ecx
        mov  dword ptr [edi+0x1C], 0
        mov  dword ptr [edi+0x20], 0
        jmp  gb_out
    gb_live:
        mov  bl, 1
        cmp  ecx, {FMT565:#x}
        je   gb_f
        mov  bl, 2
    gb_f:
        mov  eax, [esi+0x88]
        cmp  al, [ebp + {G_CLEVEL:#x}]
        je   gb_lv
        mov  [ebp + {G_CLEVEL:#x}], al
        mov  byte ptr [ebp + {G_VALID:#x}], 0
    gb_lv:
        mov  eax, [ebp + {IAT_HSE_GETLVL:#x}]
        sub  eax, {HSE_GETLVL_VA:#x}
        call dword ptr [eax + {HSE_TIMEGETTIME:#x}]
        mov  ecx, eax
        sub  ecx, [ebp + {G_TICK:#x}]
        mov  [ebp + {G_TICK:#x}], eax
        cmp  ecx, 2000
        jbe  gb_tk
        mov  byte ptr [ebp + {G_VALID:#x}], 0
    gb_tk:
        mov  eax, [esi+0x88]
        mov  dl, 1
        call {TWIN_STRICT:#x}
        test eax, eax
        js   gb_out
        mov  [esp], eax
        cmp  [ebp + {G_VALID:#x}], bl
        jne  gb_build
        cmp  [ebp + {G_MAP:#x}], esi
        je   gb_have
    gb_build:
        mov  edx, [esi+0x88]
        mov  eax, [esi+0x10]
        call {GETLVL:#x}
        test eax, eax
        jz   gb_out
        mov  ebx, eax
        mov  eax, [esi+0x98]
        mov  ecx, eax
        add  ecx, [esi+0xA0]
        push ecx
        push eax
        mov  eax, [esi+0x94]
        mov  ecx, eax
        add  ecx, [esi+0x9C]
        push ecx
        push eax
        call has_sky
        add  esp, 16
        test eax, eax
        jz   gb_out
        mov  eax, esi
        mov  edx, [esp+0x1C]
        mov  ebx, [esp]
        call driver
    gb_have:
        mov  eax, [ebp + {G_BUF:#x}]
        test eax, eax
        jz   gb_out
        mov  ecx, [ebp + {G_MW:#x}]
        test ecx, ecx
        jle  gb_out
        mov  [edi+0x14], ecx
        mov  ecx, [ebp + {G_MH:#x}]
        test ecx, ecx
        jle  gb_out
        mov  [edi+0x18], ecx
        mov  [edi+0x10], eax
        mov  ecx, [esi+0x80]
        mov  eax, ecx
        sar  eax, 2
        sub  ecx, eax
        mov  [edi+0x1C], ecx
        mov  ecx, [esi+0x84]
        mov  eax, ecx
        sar  eax, 2
        sub  ecx, eax
        mov  [edi+0x20], ecx
    gb_out:
        add  esp, 8
        popad
    gb_ret:
        ret

    driver:
        pushad
        sub  esp, 0x20
        mov  [esp+0x14], edx
        mov  [esp+0x18], eax
        mov  [esp], ebx
        mov  dword ptr [esp+0x10], 1
    dr_walk:
        mov  ecx, [esp+0x10]
        cmp  ecx, 4
        jge  dr_render
        mov  edx, [esp+ecx*4-4]
        mov  eax, [esp+0x18]
        mov  eax, [eax+0x10]
        call {GETLVL:#x}
        test eax, eax
        jz   dr_render
        mov  ebx, eax
        push 0x7FFFFFFF
        push 0
        push 0x7FFFFFFF
        push 0
        call has_sky
        add  esp, 16
        test eax, eax
        jz   dr_render
        mov  ecx, [esp+0x10]
        mov  eax, [esp+ecx*4-4]
        mov  dl, 1
        call {TWIN_STRICT:#x}
        test eax, eax
        js   dr_render
        mov  ecx, [esp+0x10]
        mov  [esp+ecx*4], eax
        inc  dword ptr [esp+0x10]
        jmp  dr_walk
    dr_render:
        call free_lower
    dr_loop:
        dec  dword ptr [esp+0x10]
        mov  ecx, [esp+0x10]
        mov  eax, [esp+ecx*4]
        mov  [ebp + {G_RLEVEL:#x}], al
        mov  byte ptr [ebp + {G_NESTED:#x}], 1
        mov  eax, [esp+0x18]
        mov  edx, [esp+0x14]
        call {REBUILD:#x}
        mov  byte ptr [ebp + {G_NESTED:#x}], 0
        call free_lower
        cmp  dword ptr [esp+0x10], 0
        je   dr_done
        mov  eax, [ebp + {G_BUF:#x}]
        mov  [ebp + {G_LOWER:#x}], eax
        mov  dword ptr [ebp + {G_BUF:#x}], 0
        mov  dword ptr [ebp + {G_MW:#x}], 0
        mov  dword ptr [ebp + {G_MH:#x}], 0
        jmp  dr_loop
    dr_done:
        add  esp, 0x20
        popad
        ret

    free_lower:
        mov  eax, [ebp + {G_LOWER:#x}]
        test eax, eax
        jz   fl_r
        mov  dword ptr [ebp + {G_LOWER:#x}], 0
        sub  eax, 16
        call dword ptr [ebp + {IAT_FREEMEM:#x}]
    fl_r:
        ret
{has_sky_fn("has_sky")}
"""
    below = asm(src, GLUE_BELOW)
    code = tick.ljust(0x10, b"\xCC") + below
    assert GLUE + len(code) <= REBUILD, "glue outgrew its slot"
    return code, {"glue_tick": GLUE_TICK, "glue_below": GLUE_BELOW}


def build_rebuild():
    """build_sky_parallax.py's rebuild, with AoWx's changes (level parameter, stacked-level pass,
    buffer header).  Called with eax = map, edx = back-buffer desc, ebp = delta."""
    SC_N, SC_D, HEXP, CHUNK, MARGIN, SCRW, CM = PX.SC_N, PX.SC_D, PX.HEXP, PX.CHUNK, PX.MARGIN, PX.SCRW, PX.CM
    SAVED, COLSTEP, QX, QY = PX.SAVED, PX.COLSTEP, PX.QX, PX.QY
    save = "\n".join(f"        mov  ecx, [ebx+{o:#x}]\n        mov  [esp+{0x20 + 4 * i:#x}], ecx"
                     for i, o in enumerate(SAVED))
    restore = "\n".join(f"        mov  ecx, [esp+{0x20 + 4 * i:#x}]\n        mov  [ebx+{o:#x}], ecx"
                        for i, o in enumerate(SAVED))
    chan = lambda m: f"""
        movzx eax, word ptr [esi]
        and  eax, [ebx+{m:#x}]
        movzx edx, word ptr [esi+2]
        and  edx, [ebx+{m:#x}]
        add  eax, edx
        movzx edx, word ptr [esi+{SCRW * 2:#x}]
        and  edx, [ebx+{m:#x}]
        add  eax, edx
        movzx edx, word ptr [esi+{SCRW * 2 + 2:#x}]
        and  edx, [ebx+{m:#x}]
        add  eax, edx
        imul eax, [esp+0xC0]
        shr  eax, 8
        and  eax, [ebx+{m:#x}]
        or   [esp+0x94], eax"""
    cnt = "".join(f"""
        cmp  word ptr [esi+{o:#x}], 0
        setne al
        add  edx, eax""" for o in (0, 2, SCRW * 2, SCRW * 2 + 2))

    def edges(tag, counts, n, other, first, last):
        return f"""
        mov  ebx, {counts}
        mov  eax, [esp+{other:#x}]
        shr  eax, 2
        mov  ecx, -1
    {tag}1:
        inc  ecx
        cmp  ecx, [esp+{n:#x}]
        jge  sfree
        cmp  [ebx+ecx*4], eax
        jle  {tag}1
        mov  [esp+{first:#x}], ecx
        mov  ecx, [esp+{n:#x}]
    {tag}2:
        dec  ecx
        cmp  [ebx+ecx*4], eax
        jle  {tag}2
        mov  [esp+{last:#x}], ecx"""

    extra = "".join(f"        cmp  eax, {j}\n        je   ph2\n" for j, st in enumerate(COLSTEP) if st == 2)

    def period(first, last, origin, per, q):
        return f"""
        mov  eax, [esp+{last:#x}]
        sub  eax, [esp+{first:#x}]
        add  eax, {1 + round(3 * HEXP / SC_D / 8)}
        imul eax, eax, {SC_D}
        xor  edx, edx
        mov  ecx, {HEXP}
        div  ecx
        xor  edx, edx
        mov  ecx, {q}
        div  ecx
        test eax, eax
        jz   sfree
        imul eax, eax, {q * HEXP // SC_D}
        mov  [esp+{per:#x}], eax
        mov  eax, [esp+{first:#x}]
        mov  [esp+{origin:#x}], eax"""

    return asm(f"""
        pushad
        sub  esp, 0x100
        mov  [esp], eax
        mov  [esp+4], edx
        mov  [ebp + {G_MAP:#x}], eax
        mov  ecx, [edx+0x28]
        mov  cl, 1
        cmp  dword ptr [edx+0x28], {FMT565:#x}
        je   rfmt
        mov  cl, 2
    rfmt:
        mov  [ebp + {G_VALID:#x}], cl
        mov  dword ptr [ebp + {G_MW:#x}], 0
        mov  dword ptr [ebp + {G_MH:#x}], 0
        mov  eax, [eax+0x10]
        movzx edx, byte ptr [ebp + {G_RLEVEL:#x}]
        call {GETLVL:#x}
        test eax, eax
        jz   rdone
        mov  [esp+8], eax
        mov  ecx, [eax+0xC]
        mov  [esp+0xC], ecx
        mov  ecx, [eax+0x10]
        mov  [esp+0x10], ecx
        mov  eax, [esp+0xC]
        imul eax, eax, {HEXP}
        add  eax, {HEXP // 2 + SC_D - 1}
        xor  edx, edx
        mov  ecx, {SC_D}
        div  ecx
        inc  eax
        and  eax, -2
        mov  [esp+0xD0], eax
        mov  eax, [esp+0x10]
        imul eax, eax, {HEXP}
        add  eax, {HEXP // 2 + SC_D - 1}
        xor  edx, edx
        div  ecx
        mov  [esp+0xD4], eax
        imul eax, [esp+0xD0]
        shl  eax, 1
        mov  [esp+0xA8], eax
        call dword ptr [ebp + {IAT_GETMEM:#x}]
        test eax, eax
        jz   rdone
        mov  [esp+0xD8], eax
        mov  edi, eax
        mov  ecx, [esp+0xA8]
        shr  ecx, 2
        xor  eax, eax
        rep  stosd
        mov  eax, {SCRW * SCRW * 2:#x}
        call dword ptr [ebp + {IAT_GETMEM:#x}]
        test eax, eax
        jz   ufree
        mov  [esp+0x14], eax
        mov  esi, [esp+4]
        lea  edi, [esp+0x50]
        mov  ecx, 15
        rep  movsd dword ptr es:[edi], dword ptr [esi]
        mov  dword ptr [esp+0x50], {SCRW}
        mov  dword ptr [esp+0x54], {SCRW}
        mov  dword ptr [esp+0x58], 16
        mov  dword ptr [esp+0x5C], {SCRW * 2}
        mov  dword ptr [esp+0x60], 0
        mov  dword ptr [esp+0x64], 0
        mov  dword ptr [esp+0x68], {SCRW}
        mov  dword ptr [esp+0x6C], {SCRW}
        mov  eax, [esp+0x14]
        mov  [esp+0x70], eax
        mov  ebx, [esp]
{save}
        mov  dword ptr [esp+0x1C], 0
    cyl:
        mov  eax, [esp+0x1C]
        cmp  eax, [esp+0x10]
        jge  chunks_done
        mov  dword ptr [esp+0x18], 0
    cxl:
        mov  eax, [esp+0x18]
        cmp  eax, [esp+0xC]
        jge  cynext
        mov  edi, [esp+0x14]
        xor  eax, eax
        mov  ecx, {SCRW * SCRW // 2:#x}
        rep  stosd
        mov  eax, [esp+0x18]
        sub  eax, 4
        jge  w1
        xor  eax, eax
    w1:
        mov  [esp+0x40], eax
        mov  eax, [esp+0x18]
        add  eax, {CHUNK + 4}
        cmp  eax, [esp+0xC]
        jle  w2
        mov  eax, [esp+0xC]
    w2:
        mov  [esp+0x44], eax
        mov  eax, [esp+0x1C]
        sub  eax, 4
        jge  w3
        xor  eax, eax
    w3:
        mov  [esp+0x48], eax
        mov  eax, [esp+0x1C]
        add  eax, {CHUNK + 6}
        cmp  eax, [esp+0x10]
        jle  w4
        mov  eax, [esp+0x10]
    w4:
        mov  [esp+0x4C], eax
        mov  ebx, [esp]
        movzx ecx, byte ptr [ebp + {G_RLEVEL:#x}]
        mov  [ebx+0x88], ecx
        mov  eax, [esp+0x18]
        shl  eax, 5
        sub  eax, {MARGIN}
        mov  [ebx+0x80], eax
        mov  eax, [esp+0x1C]
        shl  eax, 5
        sub  eax, {MARGIN}
        mov  [ebx+0x84], eax
        mov  eax, [esp+0x40]
        mov  [ebx+0x94], eax
        mov  ecx, [esp+0x44]
        sub  ecx, eax
        mov  [ebx+0x9C], ecx
        mov  eax, [esp+0x48]
        mov  [ebx+0x98], eax
        mov  ecx, [esp+0x4C]
        sub  ecx, eax
        mov  [ebx+0xA0], ecx
        mov  eax, ebx
        call {PX.RESETVIS:#x}
        mov  eax, ebx
        call {PX.RESETDYN:#x}
        mov  eax, [esp+0x40]
        mov  [esp+0x8C], eax
    ccl:
        mov  eax, [esp+0x8C]
        cmp  eax, [esp+0x44]
        jge  cdone
        mov  eax, [esp+0x48]
        mov  [esp+0x90], eax
    rrl:
        mov  ecx, [esp+0x90]
        cmp  ecx, [esp+0x4C]
        jge  rend
        mov  edx, [esp+0x8C]
        mov  eax, [esp+8]
        call {PX.GETFIELD:#x}
        test eax, eax
        jz   rnext
        mov  [esp+0x98], eax
        mov  edx, [esp]
        mov  edx, [edx+0x1C]
        call {PX.COPYSTATIC:#x}
        mov  eax, [esp+0x98]
        mov  edx, [esp]
        mov  edx, [edx+0x20]
        call {PX.COPYDYN:#x}
    rnext:
        inc  dword ptr [esp+0x90]
        jmp  rrl
    rend:
        inc  dword ptr [esp+0x8C]
        jmp  ccl
    cdone:
{PX.draw_list(0x1C, "st")}{PX.draw_list(0x20, "dy")}
        cmp  dword ptr [ebp + {G_LOWER:#x}], 0
        je   nolow
        mov  eax, [esp]
        lea  edx, [esp+0x50]
        push 0
        call {SKY2_CORE:#x}
    nolow:
        mov  eax, [esp+0x1C]
        imul eax, eax, {HEXP}
        xor  edx, edx
        mov  ecx, {SC_D}
        div  ecx
        mov  [esp+0xAC], eax
        mov  [esp+0xBC], eax
        add  eax, {CM}
        cmp  eax, [esp+0xD4]
        jle  d1
        mov  eax, [esp+0xD4]
    d1:
        mov  [esp+0xB0], eax
        mov  eax, [esp+0x18]
        imul eax, eax, {HEXP}
        xor  edx, edx
        mov  ecx, {SC_D}
        div  ecx
        mov  [esp+0xB4], eax
        add  eax, {CM}
        cmp  eax, [esp+0xD0]
        jle  d2
        mov  eax, [esp+0xD0]
    d2:
        mov  [esp+0xB8], eax
        mov  ebx, [esp+4]
    dsl:
        mov  eax, [esp+0xBC]
        cmp  eax, [esp+0xB0]
        jge  dsdone
        sub  eax, [esp+0xAC]
        imul eax, eax, {SC_D}
        xor  edx, edx
        mov  ecx, {SC_N}
        div  ecx
        imul eax, eax, {SCRW * 2}
        add  eax, [esp+0x14]
        add  eax, {(MARGIN * SCRW + MARGIN) * 2:#x}
        mov  esi, eax
        mov  eax, [esp+0xBC]
        imul eax, [esp+0xD0]
        add  eax, [esp+0xB4]
        shl  eax, 1
        add  eax, [esp+0xD8]
        mov  edi, eax
        mov  dword ptr [esp+0xC4], 0
        mov  ecx, [esp+0xB8]
        sub  ecx, [esp+0xB4]
        jle  dynext
    dxl:
        mov  dword ptr [esp+0x94], 0
        xor  eax, eax
        xor  edx, edx{cnt}
        test edx, edx
        jz   dskip
        mov  edx, [ebp + edx*4 + {RECIP:#x}]
        mov  [esp+0xC0], edx
{chan(0x2C)}
{chan(0x30)}
{chan(0x34)}
        mov  eax, [esp+0x94]
        mov  [edi], ax
    dskip:
        add  edi, 2
        add  esi, 2
        mov  eax, [esp+0xC4]
{extra}        jmp  ph1
    ph2:
        add  esi, 2
    ph1:
        inc  eax
        cmp  eax, {SC_N}
        jb   ph
        xor  eax, eax
    ph:
        mov  [esp+0xC4], eax
        dec  ecx
        jnz  dxl
    dynext:
        inc  dword ptr [esp+0xBC]
        jmp  dsl
    dsdone:
        add  dword ptr [esp+0x18], {CHUNK}
        jmp  cxl
    cynext:
        add  dword ptr [esp+0x1C], {CHUNK}
        jmp  cyl
    chunks_done:
        mov  ebx, [esp]
{restore}
        mov  eax, ebx
        mov  edx, [eax]
        call dword ptr [edx+0xD8]
        mov  eax, [esp]
        mov  edx, [eax]
        call dword ptr [edx+0xDC]
        mov  edi, [esp+0x14]
        mov  ecx, [esp+0xD0]
        add  ecx, [esp+0xD4]
        xor  eax, eax
        rep  stosd
        mov  esi, [esp+0xD8]
        mov  ebx, [esp+0x14]
        mov  edx, [esp+0xD0]
        lea  edi, [ebx+edx*4]
        xor  edx, edx
    scy:
        cmp  edx, [esp+0xD4]
        jge  scdone
        xor  ecx, ecx
    scx:
        cmp  word ptr [esi], 0
        je   scz
        inc  dword ptr [ebx+ecx*4]
        inc  dword ptr [edi+edx*4]
    scz:
        add  esi, 2
        inc  ecx
        cmp  ecx, [esp+0xD0]
        jl   scx
        inc  edx
        jmp  scy
    scdone:
{edges("ex", "[esp+0x14]", 0xD0, 0xD4, 0xDC, 0xE0)}
        mov  eax, [esp+0xD0]
        shl  eax, 2
        add  eax, [esp+0x14]
{edges("ey", "eax", 0xD4, 0xD0, 0xE4, 0xE8)}
{period(0xDC, 0xE0, 0xC8, 0xA0, QX)}
{period(0xE4, 0xE8, 0xCC, 0xA4, QY)}
        mov  eax, [esp+0xA0]
        imul eax, [esp+0xA4]
        shl  eax, 1
        mov  [esp+0xA8], eax
        mov  ecx, [ebp + {G_BUF:#x}]
        test ecx, ecx
        jz   needbuf
        cmp  eax, [ecx-16]
        jbe  havebuf
        lea  eax, [ecx-16]
        call dword ptr [ebp + {IAT_FREEMEM:#x}]
        mov  dword ptr [ebp + {G_BUF:#x}], 0
    needbuf:
        mov  eax, [esp+0xA8]
        add  eax, 16
        call dword ptr [ebp + {IAT_GETMEM:#x}]
        test eax, eax
        jz   sfree
        mov  ecx, [esp+0xA8]
        mov  [eax], ecx
        add  eax, 16
        mov  [ebp + {G_BUF:#x}], eax
    havebuf:
        mov  edi, [ebp + {G_BUF:#x}]
        mov  ecx, [esp+0xA8]
        shr  ecx, 2
        xor  eax, eax
        rep  stosd
        mov  dword ptr [esp+0xBC], 0
        mov  esi, [esp+0xD8]
    fy:
        mov  eax, [esp+0xBC]
        cmp  eax, [esp+0xD4]
        jge  fdone
        sub  eax, [esp+0xCC]
        cdq
        idiv dword ptr [esp+0xA4]
        test edx, edx
        jge  f3
        add  edx, [esp+0xA4]
    f3:
        mov  eax, edx
        imul eax, [esp+0xA0]
        shl  eax, 1
        add  eax, [ebp + {G_BUF:#x}]
        mov  edi, eax
        mov  eax, [esp+0xC8]
        neg  eax
        cdq
        idiv dword ptr [esp+0xA0]
        test edx, edx
        jge  f4
        add  edx, [esp+0xA0]
    f4:
        mov  ebx, [esp+0xA0]
        mov  ecx, [esp+0xD0]
    fx:
        movzx eax, word ptr [esi]
        test eax, eax
        jz   fn
        cmp  word ptr [edi+edx*2], 0
        jne  fn
        mov  [edi+edx*2], ax
    fn:
        add  esi, 2
        inc  edx
        cmp  edx, ebx
        jb   f5
        xor  edx, edx
    f5:
        dec  ecx
        jnz  fx
        inc  dword ptr [esp+0xBC]
        jmp  fy
    fdone:
        mov  eax, [esp+0xA0]
        mov  [ebp + {G_MW:#x}], eax
        mov  ecx, [ebp + {G_BUF:#x}]
        mov  [ecx-12], eax
        mov  eax, [esp+0xA4]
        mov  [ebp + {G_MH:#x}], eax
        mov  [ecx-8], eax
    sfree:
        mov  eax, [esp+0x14]
        call dword ptr [ebp + {IAT_FREEMEM:#x}]
    ufree:
        mov  eax, [esp+0xD8]
        call dword ptr [ebp + {IAT_FREEMEM:#x}]
    rdone:
        add  esp, 0x100
        popad
        ret
    """, REBUILD)


CLEAR_TEST = NEW["sky2"] + (0x558CB6AB - 0x558CB000)   # AoWx's `cmp byte [ebp+0x558FAF30],0`
CLEAR_TEST_NEW = bytes.fromhex("83BFA800000001")        # cmp dword [edi+0xA8],1 (same length)


def build_all(combat_clear=True, twinkle=(TWINKLE_LEN, TWINKLE_DIP)):
    """combat_clear=False is the 2026-11-19 build (the flag test reads ZERO), twinkle=(64, 9) the
    builds before 2026-12-06 (AoWx's twinkle), kept so --apply can rewrite them in place."""
    ver, src = load_source()
    glue, gaddr = build_glue()
    m = addr_map(src, gaddr)
    reb = build_rebuild()
    assert REBUILD + len(reb) <= RECIP, "rebuild outgrew its slot"
    blobs = [("glue", GLUE, glue), ("rebuild", REBUILD, reb),
             ("recip", RECIP, struct.pack("<5I", 0, 256, 128, 86, 64)), ("zero", ZERO, b"\0\0\0\0")]
    for name in ("sky2", "hand", "hfind"):
        va, b = src[name]
        r = relocate(name, va, b, m)
        if name == "sky2" and combat_clear:
            k = CLEAR_TEST - NEW["sky2"]
            assert r[k:k + 7] == b"\x80\xBD" + struct.pack("<I", ZERO) + b"\x00", "flag test moved"
            r = r[:k] + CLEAR_TEST_NEW + r[k + 7:]
        if name == "sky2":
            k = TWINKLE_CODE - va
            old = twinkle_code(64)
            assert r[k:k + len(old)] == old, "twinkle code moved"
            r = r[:k] + twinkle_code(twinkle[0]) + r[k + len(old):]
        blobs.append((name, NEW[name], r))
    blobs.append(("tables", NEW["tables"], tuned_tables(src["tables"][1], twinkle)))
    for name in ("keys", "sectors", "cloud", "crack"):
        blobs.append((name, NEW[name], src[name][1]))
    spans = sorted((va, va + len(b), n) for n, va, b in blobs)
    for (a0, a1, an), (b0, b1, bn) in zip(spans, spans[1:]):
        assert a1 <= b0, "%s overlaps %s" % (an, bn)
    assert spans[0][0] >= SLOT[0] and spans[-1][1] <= SLOT[1]
    return ver, blobs, gaddr


def main():
    ap = argparse.ArgumentParser(description="AoWx animated Sky / Clear Sky / Chasm")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args()
    ver, blobs, gaddr = build_all()
    olds = {"2026-11-19": build_all(combat_clear=False, twinkle=(64, 9))[1],
            "2026-11-21": build_all(twinkle=(64, 9))[1]}
    used_end = max(va + len(b) for _n, va, b in blobs)
    print("build_aowx_sky_render -- %s (AoWx %s renderer)" % (P.TARGET, ver))
    print("  " + ", ".join("%s %08X %d B" % (n, va, len(b)) for n, va, b in blobs if len(b) < 0x8000))
    if a.dis:
        P.show([b for b in blobs if b[0] in ("glue", "rebuild", "sky2", "hand", "hfind")])
    d = bytearray(open(P.TARGET, "rb").read())
    P.require_shared_walk([] if not a.apply else ["--apply"])
    o = P.va2off(d, HOOK)
    hook_new = P.jmp_to(HOOK, SKY2_ENTRY, 6)
    hook_px = P.jmp_to(HOOK, PX.CAVE, 6)
    cur = bytes(d[o:o + 6])
    zo, zh = P.va2off(d, SLOT[0]), P.va2off(d, SLOT[1])
    zone = bytes(d[zo:zh])
    ours = all(bytes(d[P.va2off(d, va):P.va2off(d, va) + len(b)]) == b for _n, va, b in blobs)
    older = None if ours else next((k for k, ob in olds.items()
                                    if all(bytes(d[P.va2off(d, va):P.va2off(d, va) + len(b)]) == b
                                           for _n, va, b in ob)), None)
    px_code = zone[:4] == b"\x60\x81\xEC\x60" or zone[:6] == b"\x60\x83\xEC\x60\xE8\x00"
    hst = ("vanilla" if cur == HOOK_ORIG else "installed" if cur == hook_new else
           "build_sky_parallax" if cur == hook_px and px_code else "FOREIGN " + cur.hex(" "))
    sst = "zero" if not any(zone) else "ours" if ours else \
        "the %s build (--apply rewrites it in place)" % older if older else \
        "build_sky_parallax" if px_code else "NOT ZERO"
    print("  hook %08X: %s; slot %08X-%08X: %s" % (HOOK, hst, SLOT[0], SLOT[1], sst))
    if hst.startswith("FOREIGN"):
        sys.exit("ABORT: the hook site holds foreign bytes (build_sky_anim / build_sky_mosaic?)")
    if sst == "NOT ZERO":
        sys.exit("ABORT: the slot holds bytes that are neither ours nor build_sky_parallax.py's")
    if hst == "installed" and not (ours or older):
        sys.exit("ABORT: hook installed but the slot is not this build -- re-run --apply after --undo")
    if P.relocs_in(d, HOOK, HOOK + 6) or P.relocs_in(d, SLOT[0], SLOT[1]):
        sys.exit("ABORT: .reloc entry under the hook or slot")
    if P.rel32_into(d, HOOK, HOOK + 6) or P.short_into(d, HOOK, HOOK + 6, HOOK, HOOK + 0xE0):
        sys.exit("ABORT: a jump lands inside the hook")
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if a.apply and hst == "installed" and ours:
        print("\nalready installed -- nothing to do")
        return
    if a.undo and hst == "vanilla" and sst == "zero":
        print("\nalready undone -- nothing to do")
        return
    P.kill_aow()
    if a.apply and older:       # in place: keep what lies past our code (build_fame.py's slot)
        zh = P.va2off(d, used_end)
    d[zo:zh] = bytes(zh - zo)
    if a.apply:
        for _n, va, b in blobs:
            p = P.va2off(d, va)
            d[p:p + len(b)] = b
    d[o:o + 6] = hook_new if a.apply else HOOK_ORIG
    try:
        P.write_atomic(P.TARGET, d)
    except PermissionError:
        sys.exit("LOCKED -- close AoWz.exe / AoWzEd.exe and retry")
    back = open(P.TARGET, "rb").read()
    assert back[o:o + 6] == (hook_new if a.apply else HOOK_ORIG)
    if a.apply:
        assert all(back[P.va2off(back, va):P.va2off(back, va) + len(b)] == b for _n, va, b in blobs)
    print("\n%s" % ("APPLIED: AoWx Sky / Clear Sky / Chasm renderer" if a.apply else
                    "UNDONE: hook vanilla, slot zeroed (build_sky_parallax.py --apply restores the parallax)"))


if __name__ == "__main__":
    main()
