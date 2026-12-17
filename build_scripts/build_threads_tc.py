#!/usr/bin/env python
r"""
build_threads_tc.py -- the AoWTCPCK half of Thousand Threads (id 133): the cast, the webs on every
unit within 3 hexes, the battle AI and the target preview.  AoWEPACK half: build_threads.py.  Data:
build_threads_pfs.py.  Owner's design 2026-11-15 (05-spells-added.md).

THE CLASS  SpellTypes[133] = 0x1E, Geyser's: the burst drawn at the target hex (the record's three
  effect slots, build_threads_pfs.py: the Web touch's frames), then the landing.  Weight of the
  World's shape (build_wotw_tc.py) at radius 3, HN 0..36 (37 hexes).  Every hook sits on an
  instruction no other script holds, ahead of the hooks that build_wotw_tc.py, build_lethe_tc.py,
  build_deathfire_tc.py and build_vafur_flames_tc.py already hold, so each script can be undone
  alone.
  N   0x0040F0BE  NextStrike's TE-kind load `mov eax,[ebp-4] / mov eax,[eax+0x14]` (6 B) -> cave_alias:
      for spell 133 [fx+0x2C] = nil (Disease Cloud's way), so Geyser's class acts on no unit; then
      the exit 0x0040F227 (build_vafur_flames_tc.py's hook there passes other ids on).
  L   0x0040C712  the landing's spell test `sub eax,0x34 / je 0x40C856` (9 B; eax = [fx+0x14], also on
      build_vafur_flames_tc.py's way back) -> cave_land: for kind 0x1E and spell 133, each live,
      enabled combat unit on the 37 hexes around the target hex (bounds-checked; the unit HS of its
      field) gets, after System.RandSeed := TAoWHSMap.Random(map, $FFFFFF), the spell's own CreateCA
      (VMT +0x78: build_threads.py's filter and roll) and TCombat.ExecuteCombatAction; both sides
      alike, the caster included.  A unit whose roll caught it ([CA+0x14]) gets the Web touch's
      effect: TAoWCombatMap.AddEffect(kind 4) with [fx+0x14] = 0x1B and one TXYZ at the hex's point
      + 16 x, as TCAbTouchMoveTE.LastMove builds it (0x0040A170): Web's SEFFECT.ILB frames 0x2A
      0x2B 0x2C 0x21 and its hit sound.  Webbed's overhead frame (0x2C) then stays while the
      status lasts (TTacticalCombatUnitHS.Show's list holds 0x61).  Then the spell's sound cue 1.
      No 0x31003 message: walls, terrain and structures are untouched.  Other spells go on to
      0x0040C856 with eax = 0, as the `je` leaves it.
  A   0x00415C1F  TCAI.CheckUnit's range test `mov eax,[ebp-0x1C] / cmp eax,[ebp-0x24]` (6 B, after
      build_wotw_tc.py's hook resumes) -> cave_ai: for 133, Weight of the World's search at radius
      3 -- the aimed unit's hex and its in-range neighbours, each scored by EvalPath and EvalArea37
      (EvalArea 0x00414D14 to HN 36, bounds-checked; the values are build_threads.py's: 0 for a
      unit that cannot be webbed); a net value no better than the best so far refuses the cast.
      Then the owner's gate: at the chosen centre the units on the 37 hexes that can be webbed
      are counted, enemies minus own (GetSide & 0x7F); below 2 the path and area values are
      zeroed.  The scratch dwords the tail reads are restored.
  P   0x0042826F  the ranged preview's `mov eax,[ebp-4] / mov eax,[eax+0x18]` (6 B, ahead of
      build_wotw_tc.py's call retarget) -> cave_preview: for 133 the preview image on every hex
      of the area (the 7- and 19-hex cases' own drawing), then the exit.
  S   0x0042E21F  Geyser's `jno / call @IntOver` after the spray count (7 B, between
      build_wotw_tc.py's and build_vafur_flames_tc.py's hooks) -> cave_spray: for 133 the count
      is 0, so no spray particles.
RNG: P1 SYNCED, the bridge (each CA's raw HitRole follows a reseed from the synced map Random).
Sites: RNG_SITES.  The web effects and the count gate draw nothing.
Slot 0x00450000-0x004507FF, exclusive.  PIC.  Surgical --undo.

    python build_scripts/build_threads_tc.py            dry run + state
    python build_scripts/build_threads_tc.py --apply
    python build_scripts/build_threads_tc.py --undo
    python build_scripts/build_threads_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, run
from piccave import pic

THREADS, HEXES = 133, 37                # radius 3: HN 0..36
SLOT = (0x00450000, 0x00450800)
import spelltypes                                  # noqa: E402
SPELLTYPES = spelltypes.table_va()
WEBBED, MAGIC_IMMUNITY, WEB, FX_TOUCH = 0x61, 0x06, 0x1B, 4
MIN_NET = 2

GETXYZ, HPTOHX, HXTOHP, CENTERHN, DHXTORAD = 0x00402DF4, 0x004022C4, 0x004022BC, 0x004022AC, 0x004022A4
GETMAPLEVEL, GETFIELD, GETSPELL, SFXPLAY, RANDOM, EXEC_CA = 0x00401E64, 0x00401E54, 0x004029B4, 0x004022F4, 0x0040298C, 0x0040259C
GETSIDE, ADDEFFECT, TOBJ_CREATE, XYZ_ADD = 0x0040252C, 0x0041C6EC, 0x00401040, 0x00402DE4
GET_TCU, XYZ_COUNT, LIB_IMAGE, IMG_SHOW, INTOVER = 0x0041D2E8, 0x00402DFC, 0x004016F4, 0x004016A4, 0x00401028
EVALPATH, EVALHEX = 0x00414DA8, 0x00414754
VAR_CONTAINER, VAR_COMBATMAP, VAR_HSSET, VAR_MAP, VAR_SEED = 0x00469420, 0x0046C064, 0x0046E8D0, 0x0046E8D4, 0x0046DC08
VAR_XYZCLS = 0x0046EB24                  # [.] = aowFX.TXYZ
UNIT_HS, L_W, L_H = 0x220104, 0x0C, 0x10
SITES = {   # name: (va, vanilla bytes, resume)
    "alias":   (0x0040F0BE, "8b45fc8b4014", 0x0040F0C4),
    "land":    (0x0040C712, "83e8340f843b010000", 0x0040C71B),
    "ai":      (0x00415C1F, "8b45e43b45dc", 0x00415C25),
    "preview": (0x0042826F, "8b45fc8b4018", 0x00428275),
    "spray":   (0x0042E21F, "7105e8022efdff", 0x0042E226),
}
N_DONE, LAND_SPELL, LANDING_DONE = 0x0040F227, 0x0040C856, 0x0040CAF2
AI_TAIL, PV_EXIT = 0x004164C8, 0x004285DE
B = {}

# eax = x, edx = y -> eax = the field, or 0 off the level; l_unit: its live, enabled unit, or 0.
# ebx = the anchor.  (No `;` comments inside asm: keystone splits on them.)
FIELD_FN = """
    l_field:
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        mov  eax, dword ptr [ebx + {CONTAINER}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call %(GETMAPLEVEL)#x
        test eax, eax
        je   f_no
        cmp  esi, dword ptr [eax + %(L_W)#x]
        jae  f_no
        cmp  edi, dword ptr [eax + %(L_H)#x]
        jae  f_no
        mov  edx, esi
        mov  ecx, edi
        call %(GETFIELD)#x
        jmp  f_out
    f_no:
        xor  eax, eax
    f_out:
        pop  edi
        pop  esi
        ret
    l_unit:
        call l_field
        test eax, eax
        je   u_no
        mov  edx, %(UNIT_HS)#x
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   u_no
        mov  eax, dword ptr [eax + 0x1c]
        test eax, eax
        je   u_no
        test byte ptr [eax + 0x47], 1
        jne  u_no
        push eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        pop  eax
        jne  u_out
    u_no:
        xor  eax, eax
    u_out:
        ret
""" % {"GETMAPLEVEL": GETMAPLEVEL, "GETFIELD": GETFIELD, "UNIT_HS": UNIT_HS, "L_W": L_W, "L_H": L_H}

# eax = combat object -> eax 1 when it can be webbed (build_threads.py's filter; IsClass is not
# needed for an object taken from a field's unit HS).
WEBBABLE_FN = f"""
    l_webbable:
        push esi
        mov  esi, eax
        mov  edx, {MAGIC_IMMUNITY}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  k_no
        mov  eax, esi
        mov  edx, {WEBBED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  k_no
        mov  eax, 1
        pop  esi
        ret
    k_no:
        xor  eax, eax
        pop  esi
        ret
"""


def t_alias(va):
    va_s, _v, go = SITES["alias"]
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        cmp  dword ptr [eax + 0x14], 0x34
        jne  n_go
        cmp  dword ptr [eax + 0x18], {THREADS}
        jne  n_go
        mov  eax, dword ptr [ebp - 0x10]
        xor  edx, edx
        mov  dword ptr [eax + 0x2c], edx
        jmp  {N_DONE:#x}
    n_go:
        mov  eax, dword ptr [eax + 0x14]
        jmp  {go:#x}
    """, va)


def t_land(va):
    """eax = [fx+0x14].  [ebp-0x20] the effect, [ebp-4] the TE ([+0x10] the caster); the host's
    scratch dwords as build_lethe_tc.py and build_wotw_tc.py use them: -0x10 spell, -0x14/-0x18
    hex x/y, -0x24 CA, -0x28/-0x2C centre x/y, -0x38 the unit."""
    _s, _v, not_spell = SITES["land"]
    src = f"""
        sub  eax, 0x34
        jne  {not_spell:#x}
        mov  eax, dword ptr [ebp - 0x20]
        cmp  byte ptr [eax + 0x34], 0x1e
        jne  l_back
        cmp  dword ptr [eax + 0x18], {THREADS}
        jne  l_back
        push ebx
        push esi
        push edi
        {{ANC}}
        lea  eax, [ebp - 0x2c]
        push eax
        mov  eax, dword ptr [ebp - 0x20]
        mov  eax, dword ptr [eax + 0x1c]
        xor  edx, edx
        call {GETXYZ:#x}
        mov  eax, dword ptr [eax + 8]
        push eax
        mov  eax, dword ptr [ebp - 0x20]
        mov  eax, dword ptr [eax + 0x1c]
        xor  edx, edx
        call {GETXYZ:#x}
        mov  eax, dword ptr [eax + 4]
        lea  ecx, [ebp - 0x28]
        pop  edx
        call {HPTOHX:#x}
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, {THREADS}
        call {GETSPELL:#x}
        mov  dword ptr [ebp - 0x10], eax
        test eax, eax
        je   l_out
        xor  edi, edi
    l_hex:
        lea  eax, [ebp - 0x14]
        push eax
        lea  eax, [ebp - 0x18]
        push eax
        mov  ecx, edi
        mov  edx, dword ptr [ebp - 0x2c]
        mov  eax, dword ptr [ebp - 0x28]
        call {CENTERHN:#x}
        mov  eax, dword ptr [ebp - 0x14]
        mov  edx, dword ptr [ebp - 0x18]
        call l_unit
        test eax, eax
        je   l_skip
        mov  dword ptr [ebp - 0x38], eax
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax]
        mov  edx, 0xffffff
        call {RANDOM:#x}
        mov  edx, dword ptr [ebx + {{SEED}}]
        mov  dword ptr [edx], eax
        push 0
        mov  ecx, dword ptr [ebp - 0x38]
        mov  edx, dword ptr [ebp - 4]
        mov  edx, dword ptr [edx + 0x10]
        mov  eax, dword ptr [ebp - 0x10]
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0x78]
        mov  dword ptr [ebp - 0x24], eax
        mov  edx, eax
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0xe4]
        call {EXEC_CA:#x}
        mov  eax, dword ptr [ebp - 0x24]
        cmp  byte ptr [eax + 0x14], 0
        je   l_free
        call l_web
    l_free:
        mov  eax, dword ptr [ebp - 0x24]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
    l_skip:
        inc  edi
        cmp  edi, {HEXES}
        jne  l_hex
        mov  eax, dword ptr [ebx + {{COMBATMAP}}]
        cmp  byte ptr [eax + 0x129], 0
        je   l_out
        mov  eax, dword ptr [ebp - 0x10]
        mov  eax, dword ptr [eax + 0x28]
        mov  edx, 1
        call {SFXPLAY:#x}
    l_out:
        pop  edi
        pop  esi
        pop  ebx
        jmp  {LANDING_DONE:#x}
    l_back:
        xor  eax, eax
        jmp  {LAND_SPELL:#x}

    l_web:
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  dl, {FX_TOUCH}
        call {ADDEFFECT:#x}
        mov  esi, eax
        mov  dword ptr [esi + 0x14], {WEB:#x}
        mov  eax, dword ptr [ebx + {{XYZCLS}}]
        mov  dl, 1
        call {TOBJ_CREATE:#x}
        push eax
        lea  edx, [eax + 8]
        push edx
        lea  ecx, [eax + 4]
        mov  eax, dword ptr [ebp - 0x14]
        mov  edx, dword ptr [ebp - 0x18]
        call {HXTOHP:#x}
        pop  edx
        add  dword ptr [edx + 4], 0x10
        mov  eax, dword ptr [esi + 0x1c]
        call {XYZ_ADD:#x}
        ret
    """ + FIELD_FN
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER, "COMBATMAP": VAR_COMBATMAP, "HSSET": VAR_HSSET,
                                "MAP": VAR_MAP, "SEED": VAR_SEED, "XYZCLS": VAR_XYZCLS})


def t_ea37(va):
    """EvalArea 0x00414D14 widened to HN 0..36, with a bounds check before EvalHex (which has none).
    Same 9 stack arguments, ret 0x24.  build_wotw_tc.py's t_ea127 at radius 3."""
    src = f"""
        push ebp
        mov  ebp, esp
        add  esp, -0x18
        push ebx
        mov  dword ptr [ebp - 0xc], ecx
        mov  dword ptr [ebp - 8], edx
        mov  dword ptr [ebp - 4], eax
        {{ANC}}
        xor  eax, eax
        mov  dword ptr [ebp - 0x10], eax
    e_loop:
        lea  eax, [ebp - 0x14]
        push eax
        lea  eax, [ebp - 0x18]
        push eax
        mov  ecx, dword ptr [ebp - 0x10]
        mov  edx, dword ptr [ebp + 0x1c]
        mov  eax, dword ptr [ebp + 0x20]
        call {CENTERHN:#x}
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        test eax, eax
        je   e_next
        mov  edx, dword ptr [ebp - 0x14]
        cmp  edx, dword ptr [eax + {L_W:#x}]
        jae  e_next
        mov  edx, dword ptr [ebp - 0x18]
        cmp  edx, dword ptr [eax + {L_H:#x}]
        jae  e_next
        cmp  byte ptr [ebp + 0x14], 0
        jne  e_eval
        mov  eax, dword ptr [ebp + 0xc]
        mov  eax, dword ptr [eax + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx eax, al
        cmp  eax, dword ptr [ebp - 0x14]
        jne  e_eval
        mov  eax, dword ptr [ebp + 0xc]
        mov  eax, dword ptr [eax + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        movsx eax, al
        cmp  eax, dword ptr [ebp - 0x18]
        je   e_next
    e_eval:
        push dword ptr [ebp + 0x24]
        push dword ptr [ebp - 0x14]
        push dword ptr [ebp - 0x18]
        push dword ptr [ebp - 8]
        movzx eax, byte ptr [ebp + 0x18]
        push eax
        movzx eax, byte ptr [ebp + 0x10]
        push eax
        push dword ptr [ebp + 0xc]
        push dword ptr [ebp + 8]
        mov  ecx, dword ptr [ebp + 0x28]
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [ebp - 4]
        call {EVALHEX:#x}
    e_next:
        inc  dword ptr [ebp - 0x10]
        cmp  dword ptr [ebp - 0x10], {HEXES}
        jne  e_loop
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret  0x24
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER})


def ai_eval(x, y, out):
    """EvalPath (-> eax) then EvalArea37 (+= [out]) at hex ([ebp-x], [ebp-y]), as case 0x75 does."""
    return f"""
        push dword ptr [ebp - 0x5c]
        push dword ptr [ebp - 0x60]
        mov  eax, dword ptr [ebp + 0x14]
        mov  eax, dword ptr [eax + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx eax, al
        push eax
        mov  eax, dword ptr [ebp + 0x14]
        mov  eax, dword ptr [eax + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        movsx eax, al
        push eax
        push dword ptr [ebp - {x:#x}]
        push dword ptr [ebp - {y:#x}]
        push 1
        push dword ptr [ebp + 0x14]
        push dword ptr [ebp + 8]
        lea  edx, [ebp - {out:#x}]
        mov  ecx, dword ptr [ebp + 0x10]
        mov  eax, dword ptr [ebp - 4]
        call {EVALPATH:#x}
        push eax
        push dword ptr [ebp - 0x5c]
        push dword ptr [ebp - 0x60]
        push dword ptr [ebp - {x:#x}]
        push dword ptr [ebp - {y:#x}]
        push 1
        push 1
        push 1
        push dword ptr [ebp + 0x14]
        push dword ptr [ebp + 8]
        lea  edx, [ebp - {out:#x}]
        mov  ecx, dword ptr [ebp + 0x10]
        mov  eax, dword ptr [ebp - 4]
        call {B['ea37']:#x}
        pop  eax"""


SCRATCH = (0x14, 0x18, 0x2C, 0x30, 0x34, 0x38, 0x3C)
SAVE = "\n".join("        push dword ptr [ebp - %#x]" % o for o in SCRATCH)
RESTORE = "\n".join("        pop  dword ptr [ebp - %#x]" % o for o in reversed(SCRATCH))


def t_ai(va):
    """[ebp-0x60] the spell id, [ebp+0x14] the caster (its +0x60 the HS: +0x74/+0x78 x/y),
    [ebp-8]/[ebp-0xC] the aimed hex, then the chosen centre; [ebp-0x58]/[ebp-0x64] the path and
    area values; [ebp-0x24] the range."""
    _s, _v, go = SITES["ai"]
    src = f"""
        cmp  dword ptr [ebp - 0x60], {THREADS}
        jne  a_go
        mov  eax, dword ptr [ebp - 0x1c]
        cmp  eax, dword ptr [ebp - 0x24]
        jg   {AI_TAIL:#x}
{SAVE}
        {ai_eval(0x8, 0xc, 0x64)}
        mov  dword ptr [ebp - 0x58], eax
        mov  eax, dword ptr [ebp - 8]
        mov  dword ptr [ebp - 0x2c], eax
        mov  eax, dword ptr [ebp - 0xc]
        mov  dword ptr [ebp - 0x30], eax
        mov  dword ptr [ebp - 0x14], 1
    a_hex:
        lea  eax, [ebp - 0x38]
        push eax
        lea  eax, [ebp - 0x3c]
        push eax
        mov  ecx, dword ptr [ebp - 0x14]
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [ebp - 8]
        call {CENTERHN:#x}
        push dword ptr [ebp - 0x3c]
        mov  eax, dword ptr [ebp + 0x14]
        mov  eax, dword ptr [eax + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        movsx eax, al
        push eax
        mov  eax, dword ptr [ebp + 0x14]
        mov  eax, dword ptr [eax + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx eax, al
        pop  edx
        mov  ecx, dword ptr [ebp - 0x38]
        call {DHXTORAD:#x}
        cmp  eax, dword ptr [ebp - 0x24]
        jg   a_next
        mov  eax, dword ptr [ebp - 0x28]
        mov  dword ptr [ebp - 0x34], eax
        {ai_eval(0x38, 0x3c, 0x34)}
        mov  dword ptr [ebp - 0x18], eax
        mov  eax, dword ptr [ebp - 0x34]
        cmp  eax, dword ptr [ebp - 0x64]
        jle  a_next
        mov  dword ptr [ebp - 0x64], eax
        mov  eax, dword ptr [ebp - 0x18]
        mov  dword ptr [ebp - 0x58], eax
        mov  eax, dword ptr [ebp - 0x38]
        mov  dword ptr [ebp - 0x2c], eax
        mov  eax, dword ptr [ebp - 0x3c]
        mov  dword ptr [ebp - 0x30], eax
    a_next:
        inc  dword ptr [ebp - 0x14]
        cmp  dword ptr [ebp - 0x14], 7
        jne  a_hex
        mov  eax, dword ptr [ebp - 0x64]
        cmp  eax, dword ptr [ebp - 0x28]
        jg   a_keep
        xor  eax, eax
        mov  dword ptr [ebp - 0x58], eax
        mov  dword ptr [ebp - 0x64], eax
    a_keep:
        mov  eax, dword ptr [ebp - 0x2c]
        mov  dword ptr [ebp - 8], eax
        mov  eax, dword ptr [ebp - 0x30]
        mov  dword ptr [ebp - 0xc], eax
        call a_gate
{RESTORE}
        jmp  {AI_TAIL:#x}
    a_go:
        mov  eax, dword ptr [ebp - 0x1c]
        cmp  eax, dword ptr [ebp - 0x24]
        jmp  {go:#x}

    a_gate:
        push ebx
        push esi
        push edi
        sub  esp, 8
        {{ANC}}
        xor  esi, esi
        xor  edi, edi
    g_hex:
        lea  eax, [esp + 4]
        push eax
        lea  eax, [esp + 4]
        push eax
        mov  ecx, edi
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [ebp - 8]
        call {CENTERHN:#x}
        mov  eax, dword ptr [esp + 4]
        mov  edx, dword ptr [esp]
        call l_unit
        test eax, eax
        je   g_next
        push eax
        call l_webbable
        test eax, eax
        pop  eax
        je   g_next
        call {GETSIDE:#x}
        push eax
        mov  eax, dword ptr [ebp + 0x14]
        call {GETSIDE:#x}
        pop  edx
        and  al, 0x7f
        and  dl, 0x7f
        cmp  al, dl
        je   g_own
        inc  esi
        jmp  g_next
    g_own:
        dec  esi
    g_next:
        inc  edi
        cmp  edi, {HEXES}
        jne  g_hex
        cmp  esi, {MIN_NET}
        jge  g_keep
        xor  eax, eax
        mov  dword ptr [ebp - 0x58], eax
        mov  dword ptr [ebp - 0x64], eax
    g_keep:
        add  esp, 8
        pop  edi
        pop  esi
        pop  ebx
        ret
    """ + FIELD_FN + WEBBABLE_FN
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER})


def t_preview(va):
    """Uses only eax/ecx/edx (the host saves only ebx)."""
    _s, _v, go = SITES["preview"]
    PATH = """
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x18]
        mov  eax, dword ptr [eax + 0x34]"""
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x18]
        push eax
        call {GET_TCU:#x}
        cmp  dword ptr [eax + 0x38], {THREADS}
        pop  eax
        jne  {go:#x}
        {PATH}
        call {XYZ_COUNT:#x}
        lea  edx, [eax - 1]
        test edx, edx
        js   p_exit
        lea  eax, [ebp - 0x18]
        push eax
        push edx
        {PATH}
        call {GETXYZ:#x}
        pop  edx
        push dword ptr [eax + 8]
        {PATH}
        call {GETXYZ:#x}
        mov  eax, dword ptr [eax + 4]
        pop  edx
        lea  ecx, [ebp - 0x14]
        call {HPTOHX:#x}
        xor  eax, eax
        mov  dword ptr [ebp - 0x10], eax
    p_hex:
        lea  eax, [ebp - 0x28]
        push eax
        lea  eax, [ebp - 0x2c]
        push eax
        mov  ecx, dword ptr [ebp - 0x10]
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebp - 0x14]
        call {CENTERHN:#x}
        lea  eax, [ebp - 0x34]
        push eax
        lea  ecx, [ebp - 0x30]
        mov  edx, dword ptr [ebp - 0x2c]
        mov  eax, dword ptr [ebp - 0x28]
        call {HXTOHP:#x}
        push dword ptr [ebp + 8]
        xor  edx, edx
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x10]
        call {LIB_IMAGE:#x}
        mov  ecx, dword ptr [ebp - 0x34]
        add  ecx, 2
        sub  ecx, dword ptr [ebp - 0xc]
        mov  edx, dword ptr [ebp - 0x30]
        sub  edx, 8
        sub  edx, dword ptr [ebp - 8]
        call {IMG_SHOW:#x}
        inc  dword ptr [ebp - 0x10]
        cmp  dword ptr [ebp - 0x10], {HEXES}
        jne  p_hex
    p_exit:
        jmp  {PV_EXIT:#x}
    """, va)


def t_spray(va):
    """eax = the spray count - 1, OF from its `sub` (build_wotw_tc.py's cave or vanilla); for spell
    133 the count is 0, so the `test eax,eax / jle` at the resume skips the particles."""
    _s, _v, go = SITES["spray"]
    return asm(f"""
        jno  s_ok
        call {INTOVER:#x}
    s_ok:
        push edx
        mov  edx, dword ptr [ebp - 8]
        cmp  dword ptr [edx + 0x14], 0x34
        jne  s_go
        cmp  dword ptr [edx + 0x18], {THREADS}
        jne  s_go
        xor  eax, eax
    s_go:
        pop  edx
        jmp  {go:#x}
    """, va)


BUILDERS = [("alias", t_alias), ("preview", t_preview), ("ea37", t_ea37), ("ai", t_ai), ("land", t_land),
            ("spray", t_spray)]


def layout():
    for n, _b in BUILDERS:
        B.setdefault(n, SLOT[0] + 0x400)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for n, b in BUILDERS:
            B[n] = va
            blob = b(va)
            blobs.append(("cave_" + n, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def rng_sites(blobs):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    return tuple(i.address for _n, va, blob in blobs for i in md.disasm(blob, va)
                 if i.mnemonic == "call" and i.op_str == "%#x" % RANDOM)


RNG_SITES = (0x00450573,)               # the synced Random in cave_land, before each CreateCA


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    hooks = []
    for name, (va, van, _go) in SITES.items():
        van = bytes.fromhex(van)
        hooks.append((va, van, b"\xE9" + struct.pack("<i", B[name] - (va + 5)) + b"\x90" * (len(van) - 5)))
    hooks.append((SPELLTYPES + THREADS, b"\x00", b"\x1e"))
    from build_wotw_tc import interior_jumps
    bad = interior_jumps(d, [(va, va + len(bytes.fromhex(v))) for va, v, _g in SITES.values()])
    if bad:
        sys.exit("ABORT: jumps into a hook's interior: " + ", ".join("%08X->%08X" % x for x in bad))
    found = rng_sites(blobs)
    if found != RNG_SITES:
        sys.exit("ABORT: RNG_SITES are stale: %s" % " ".join("%08X" % a for a in found))
    print("  interior sweep: no branch lands inside a displaced range")
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in B.items()))
    run("build_threads_tc -- Thousand Threads (AoWTCPCK)", hooks, blobs, SLOT, [])


if __name__ == "__main__":
    main()
