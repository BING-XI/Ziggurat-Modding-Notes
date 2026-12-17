#!/usr/bin/env python3
r"""
build_clear_sky_brush.py -- a Clear Sky brush in the map editor, kept apart from the Sky brush
(2026-11-19, owner: "Night Sky and Clear Sky").  HSEPack.dpl only.  Dry run by default; --apply;
--undo.

(The AoWEPACK.dpl half: TAoWHexagon.ChangeTerrain 0x5579A8B5, below.)

WHY  Clear Sky (build_aowx_sky_art.py) is not a terrain id of its own: it is 4 more hexagon
pictures on terrain 0x0E (guids 0x5A1B0001-4), so Sky and Clear Sky share movement, rules and
transitions.  The engine picks a hexagon for a terrain at random among ALL its resources, so
without this the Sky brush (and any terrain change to 0x0E) scatters Clear Sky through Sky.  AoWx
1.37.433 solves it in HSEPack with a flag; this is the same design, written fresh for Ziggurat's
addresses.

WHAT
  * The editor asks for Clear Sky as pseudo-terrain 0x8E (the palette button,
    build_deved_clearsky_btn.py).  THSMEdit.SelectChangeTerrain / SelectClearTerrain (entry hooks
    0x55613B9C / 0x55613BBC, 6 B each, `mov ecx,[eax+0x1D8]` replayed) set FLAG_CLEAR = (dl == 0x8E)
    and turn 0x8E into 0x0E.  Every other terrain button clears the flag.
  * TMORTerrainControl.GetRndResource (entry 0x5560E94C, 5 pushes replayed) and the fallback pick in
    TMORTerrainControl.Place (0x5560EB2C, 17 B: `list[RandInt(count)]`) choose, for terrain 0x0E
    only, among the resources whose kind matches the flag: Clear Sky = guid high word 0x5A1B (or
    AoWx's 0x00AA0E02), Sky = the rest.  GetRndResource still honours its class argument.  If no
    resource matches, the vanilla code runs.
  * TAbstractHexagon.ChangeTerrain (0x5560A562, `cmp al,[esi]; je skip`, 8 B): painting 0x0E over
    0x0E normally does nothing; while the editor is placing (FLAG_PLACING), a hex whose kind differs
    from the brush is repainted.
  * AoWEPACK.dpl: TAoWHexagon's own ChangeTerrain override (vmt +0x9C, 0x5579A89C) -- the one land
    hexagons actually run -- has the same `cmp al,[esi]; je skip` (0x5579A8B5, 8 B), with the same
    repaint rule.  It finds HSEPack's flags through its import slot for GetRndResource (0x558FBBA0,
    minus GetRndResource's link address 0x5560E94C = HSEPack's load delta), as AoWx does.
    Slot 0x558E2000..0x558E207F (exclusive).  Found in the hidden-display test: with only the HSEPack
    hook, the Sky brush left Clear Sky as it was.
  * THSMPlaceControl.MsgProc's two placement calls (0x55612989 `call [ebx+0xD0]`, 0x556129AD
    `call THSMap.ClearTerrain`) set FLAG_PLACING around themselves.
  In the game nothing sets the flags: terrain changes to 0x0E pick Sky, never Clear Sky.

RANDOMNESS  System.@RandInt as vanilla, one draw per call for terrain 0x0E (vanilla loops; its minimum
  is one); every other terrain runs vanilla's code untouched.  In the editor: P3 COSMETIC RAW.  In
  the game the pick runs inside TAoWHSMap.ChangeTerrain (0x55778D84), which sets System.RandSeed
  from the synced TAoWHSMap.Random before calling THSMap.ChangeTerrain: vanilla's P5 RESEED-FROM-STATE
  window, so every peer draws the same.  rng_audit.py --owners lists the three calls (0x5561D0F2,
  0x5561D14A, 0x5561D167) as new RAW sites.
SLOT  CODE 0x5561D000..0x5561D2FF (zero; exclusive).  BSS page slack FLAG_CLEAR 0x5562FB00,
  FLAG_PLACING 0x5562FB01 (past BSS VirtualSize 0x88D, below build_editor_autosave.py's
  0x5562FC00).  PIC (call/pop).  No .reloc under any hook (asserted by aowepack_patch.run).
COUPLINGS  build_aowx_sky_art.py adds the Clear Sky hexagons this filters; apply both together.
  build_deved_clearsky_btn.py sends 0x8E; without it nothing selects Clear Sky.
"""
import os
import sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run

P.TARGET = os.path.join(P.GAME, "HSEPack.dpl")
P.IMAGE_BASE = 0x55600000

SLOT = (0x5561D000, 0x5561D300)
FLAG_CLEAR, FLAG_PLACING = 0x5562FB00, 0x5562FB01
CLEAR_ID = 0x8E
SKY = 0x0E
AOWX_CLEAR_GUID = 0x00AA0E02
TLIST_GET = 0x556013EC            # vanilla GetRndResource's list-by-terrain call
RANDINT = 0x55601068              # thunk VCL30 System.@RandInt
CLEAR_TERRAIN = 0x5560CBEC        # HSEngine.THSMap.ClearTerrain

H_SELCHG, H_SELCLR = 0x55613B9C, 0x55613BBC
H_RND, RND_RESUME = 0x5560E94C, 0x5560E951
H_PLACE = 0x5560EB2C              # 17 B up to 0x5560EB3D
H_CHG, CHG_DO, CHG_SKIP = 0x5560A562, 0x5560A56A, 0x5560A613
H_PW, PW_RESUME = 0x55612989, 0x5561298F
H_CW, CW_RESUME = 0x556129AD, 0x556129B2

GETD = SLOT[0]                    # ecx = load delta
SETCLEAR = SLOT[0] + 0x10
FILT = SLOT[0] + 0x30
C_SEL = SLOT[0] + 0x90            # selchg, selclr
C_RND = SLOT[0] + 0xC0
C_PLACE = SLOT[0] + 0x120
C_CHG = SLOT[0] + 0x180
C_WRAP = SLOT[0] + 0x1E0          # pw, cw


def caves():
    out = []
    out.append(("getd", GETD, asm(f"""
        call {GETD + 5:#x}
        pop  ecx
        sub  ecx, {GETD + 5:#x}
        ret
    """, GETD)))
    # dl in/out: 0x8E -> 0x0E with FLAG_CLEAR = 1, anything else FLAG_CLEAR = 0.  Preserves all else.
    out.append(("setclear", SETCLEAR, asm(f"""
        push ecx
        call {GETD:#x}
        mov  byte ptr [ecx + {FLAG_CLEAR:#x}], 0
        cmp  dl, {CLEAR_ID:#x}
        jne  r
        mov  byte ptr [ecx + {FLAG_CLEAR:#x}], 1
        mov  dl, {SKY:#x}
    r:
        pop  ecx
        ret
    """, SETCLEAR)))
    # esi = resource list, ebx = wanted kind (1 clear / 0 sky), ebp = ClassID or -1,
    # edx = index wanted or -1 -> eax = that resource, or the count of matches when not found.
    out.append(("filt", FILT, asm(f"""
        push edi
        push edx
        push 0
        xor  edi, edi
    lp:
        cmp  edi, [esi+8]
        jge  done
        mov  eax, [esi+4]
        mov  eax, [eax+edi*4]
        push eax
        cmp  ebp, -1
        je   clsok
        mov  eax, [eax]
        call dword ptr [eax+0x24]
        cmp  eax, ebp
        jne  nx
    clsok:
        mov  eax, [esp]
        mov  eax, [eax+0xC]
        xor  ecx, ecx
        cmp  eax, {AOWX_CLEAR_GUID:#x}
        je   isc
        shr  eax, 16
        cmp  eax, 0x5A1B
        jne  kind
    isc:
        inc  ecx
    kind:
        cmp  ecx, ebx
        jne  nx
        mov  eax, [esp+4]
        cmp  eax, [esp+8]
        jne  inc_
        pop  eax
        add  esp, 8
        pop  edi
        ret
    inc_:
        inc  dword ptr [esp+4]
    nx:
        add  esp, 4
        inc  edi
        jmp  lp
    done:
        pop  eax
        add  esp, 4
        pop  edi
        ret
    """, FILT)))
    out.append(("selhooks", C_SEL, asm(f"""
        call {SETCLEAR:#x}
        mov  ecx, [eax+0x1D8]
        jmp  {H_SELCHG + 6:#x}
        call {SETCLEAR:#x}
        mov  ecx, [eax+0x1D8]
        jmp  {H_SELCLR + 6:#x}
    """, C_SEL)))
    # GetRndResource: eax = self, edx = terrain, ecx = ClassID wanted
    out.append(("rnd", C_RND, asm(f"""
        cmp  edx, {SKY:#x}
        jne  van
        push ebx
        push esi
        push edi
        push ebp
        push eax
        push ecx
        mov  eax, [eax+0x10]
        call {TLIST_GET:#x}
        mov  esi, eax
        call {GETD:#x}
        movzx ebx, byte ptr [ecx + {FLAG_CLEAR:#x}]
        mov  ebp, [esp]
        mov  edx, -1
        call {FILT:#x}
        test eax, eax
        jz   none
        call {RANDINT:#x}
        mov  edx, eax
        call {FILT:#x}
        add  esp, 8
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    none:
        pop  ecx
        pop  eax
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        mov  edx, {SKY:#x}
    van:
        push ebx
        push esi
        push edi
        push ebp
        push ecx
        jmp  {RND_RESUME:#x}
    """, C_RND)))
    # Place's fallback pick: eax = resource list, edx = terrain -> eax = resource
    out.append(("place", C_PLACE, asm(f"""
        cmp  edx, {SKY:#x}
        jne  pvan
        push ebx
        push esi
        push edi
        push ebp
        mov  esi, eax
        call {GETD:#x}
        movzx ebx, byte ptr [ecx + {FLAG_CLEAR:#x}]
        mov  ebp, -1
        mov  edx, -1
        call {FILT:#x}
        test eax, eax
        jz   pnone
        call {RANDINT:#x}
        mov  edx, eax
        call {FILT:#x}
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    pnone:
        mov  eax, esi
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
    pvan:
        push esi
        mov  esi, eax
        mov  eax, [esi+8]
        call {RANDINT:#x}
        mov  edx, [esi+4]
        mov  eax, [edx+eax*4]
        pop  esi
        ret
    """, C_PLACE)))
    # ChangeTerrain: al = current terrain, [esi] = new, ebx = hexagon ([ebx+8] its resource)
    out.append(("chg", C_CHG, asm(f"""
        cmp  al, [esi]
        jne  {CHG_DO:#x}
        cmp  al, {SKY:#x}
        jne  {CHG_SKIP:#x}
        push eax
        push ecx
        push edx
        call {GETD:#x}
        cmp  byte ptr [ecx + {FLAG_PLACING:#x}], 0
        je   skip
        mov  edx, [ebx+8]
        mov  edx, [edx+0xC]
        xor  eax, eax
        cmp  edx, {AOWX_CLEAR_GUID:#x}
        je   ic
        shr  edx, 16
        cmp  edx, 0x5A1B
        jne  k
    ic:
        inc  eax
    k:
        cmp  al, [ecx + {FLAG_CLEAR:#x}]
        je   skip
        pop  edx
        pop  ecx
        pop  eax
        jmp  {CHG_DO:#x}
    skip:
        pop  edx
        pop  ecx
        pop  eax
        jmp  {CHG_SKIP:#x}
    """, C_CHG)))
    # placement wrappers: FLAG_PLACING = 1 around the call; eax used as scratch, ecx/edx untouched
    def flag(v):
        return f"""
        push eax
        push ecx
        call {GETD:#x}
        mov  byte ptr [ecx + {FLAG_PLACING:#x}], {v}
        pop  ecx
        pop  eax"""
    out.append(("wraps", C_WRAP, asm(f"""
{flag(1)}
        call dword ptr [ebx+0xD0]
{flag(0)}
        jmp  {PW_RESUME:#x}
{flag(1)}
        call {CLEAR_TERRAIN:#x}
{flag(0)}
        jmp  {CW_RESUME:#x}
    """, C_WRAP)))
    return out


def hooks(cv):
    va = {n: v for n, v, _b in cv}
    sel = dict(cv)["selhooks"] if False else None
    selb = next(b for n, v, b in cv if n == "selhooks")
    sel2 = C_SEL + len(asm(f"call {SETCLEAR:#x}\nmov ecx,[eax+0x1D8]\njmp {H_SELCHG + 6:#x}", C_SEL))
    wrapb = next(b for n, v, b in cv if n == "wraps")
    cw = C_WRAP + len(asm(f"""
        push eax
        push ecx
        call {GETD:#x}
        mov  byte ptr [ecx + {FLAG_PLACING:#x}], 1
        pop  ecx
        pop  eax
        call dword ptr [ebx+0xD0]
        push eax
        push ecx
        call {GETD:#x}
        mov  byte ptr [ecx + {FLAG_PLACING:#x}], 0
        pop  ecx
        pop  eax
        jmp  {PW_RESUME:#x}""", C_WRAP))
    place = asm(f"""
        mov  eax, esi
        movsx edx, byte ptr [ebp+8]
        call {C_PLACE:#x}
        mov  [ebp-0x10], eax
        nop
        nop
        nop
    """, H_PLACE)
    assert len(place) == 17, len(place)
    return [
        (H_SELCHG, bytes.fromhex("8b88d8010000"), P.jmp_to(H_SELCHG, C_SEL, 6)),
        (H_SELCLR, bytes.fromhex("8b88d8010000"), P.jmp_to(H_SELCLR, sel2, 6)),
        (H_RND, bytes.fromhex("5356575551"), P.jmp_to(H_RND, C_RND, 5)),
        (H_PLACE, bytes.fromhex("8b4608e83425ffff8b56048b04828945f0"), place),
        (H_CHG, bytes.fromhex("3a060f84a9000000"), P.jmp_to(H_CHG, C_CHG, 8)),
        (H_PW, bytes.fromhex("ff93d0000000"), P.jmp_to(H_PW, C_WRAP, 6)),
        (H_CW, bytes.fromhex("e83aa2ffff"), P.jmp_to(H_CW, cw, 5)),
    ]


CV = caves()
HOOKS = hooks(CV)
# jumps into a hook's displaced bytes: function bounds from HSEPack's exports
INTERIOR = [
    (H_SELCHG, H_SELCHG + 6, 0x55613B9C, 0x55613BBC),
    (H_SELCLR, H_SELCLR + 6, 0x55613BBC, 0x55613BDC),
    (H_RND, H_RND + 5, 0x5560E94C, 0x5560E9C0),
    (H_PLACE, H_PLACE + 17, 0x5560EA94, 0x5560EB6C),
    (H_CHG, H_CHG + 8, 0x5560A548, 0x5560A618),
    (H_PW, H_PW + 6, 0x556128F0, 0x55612AD4),
    (H_CW, H_CW + 5, 0x556128F0, 0x55612AD4),
]

# ---- AoWEPACK.dpl half: TAoWHexagon's own ChangeTerrain override (vmt +0x9C, 0x5579A89C) has the
# same `cmp al,[esi]; je skip` as HSEPack's, and it is the one land hexagons run (AoWx hooks both).
AOWE_TARGET = os.path.join(P.GAME, "AoWEPACK.dpl")
AOWE_SLOT = (0x558E2000, 0x558E2080)
A_HOOK, A_DO, A_SKIP = 0x5579A8B5, 0x5579A8BD, 0x5579A948
A_FN = (0x5579A89C, 0x5579A94C)
IAT_HSE_GETRND = 0x558FBBA0       # AoWEPACK's import slot for HSEPack!GetRndResource
HSE_GETRND = 0x5560E94C


def aowe_cave(va):
    anchor = va + 24                 # cmp/jne/cmp/jne (2+6+2+6) + 3 pushes + call (5) -> the pop
    code = asm(f"""
        cmp  al, [esi]
        jne  {A_DO:#x}
        cmp  al, {SKY:#x}
        jne  {A_SKIP:#x}
        push eax
        push ecx
        push edx
        call {anchor:#x}
        pop  ecx
        sub  ecx, {anchor:#x}
        mov  ecx, [ecx + {IAT_HSE_GETRND:#x}]
        sub  ecx, {HSE_GETRND:#x}
        cmp  byte ptr [ecx + {FLAG_PLACING:#x}], 0
        je   skip
        mov  edx, [ebx+8]
        mov  edx, [edx+0xC]
        xor  eax, eax
        cmp  edx, {AOWX_CLEAR_GUID:#x}
        je   ic
        shr  edx, 16
        cmp  edx, 0x5A1B
        jne  k
    ic:
        inc  eax
    k:
        cmp  al, [ecx + {FLAG_CLEAR:#x}]
        je   skip
        pop  edx
        pop  ecx
        pop  eax
        jmp  {A_DO:#x}
    skip:
        pop  edx
        pop  ecx
        pop  eax
        jmp  {A_SKIP:#x}
    """, va)
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    pops = [i.address for i in Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va) if i.mnemonic == "pop"]
    assert pops[0] == anchor, "anchor %#x is not the pop (%#x)" % (anchor, pops[0])
    return code


if __name__ == "__main__":
    run("build_clear_sky_brush (HSEPack.dpl)", HOOKS, CV, SLOT, INTERIOR)
    P.TARGET, P.IMAGE_BASE = AOWE_TARGET, 0x55700000
    run("build_clear_sky_brush (AoWEPACK.dpl)",
        [(A_HOOK, bytes.fromhex("3a060f848b000000"), P.jmp_to(A_HOOK, AOWE_SLOT[0], 8))],
        [("aowe_chg", AOWE_SLOT[0], aowe_cave(AOWE_SLOT[0]))], AOWE_SLOT,
        [(A_HOOK, A_HOOK + 8, A_FN[0], A_FN[1])])
