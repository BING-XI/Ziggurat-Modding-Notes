#!/usr/bin/env python
r"""
build_sulphur_haze_tc.py -- the AoWTCPCK half of Sulphur Haze (id 140): the cloud in manual combat.
AoWEPACK half (registration, the roll, auto-combat): build_sulphur_haze.py.  The cloud's look:
build_sulphur_haze_cloud.py.  Data: build_sulphur_haze_pfs.py.  Owner's design 2026-11-25
(05-spells-added.md, "Air/Fire: Sulphur Haze -- agreed design").

THE CLOUD  cast on a hex within 8; it covers every hex within 4 of it (HN 0..60, 61 hexes), friend
  and foe alike.  Every unit on it that can be poisoned rolls Poison Strike's roll when it lands and
  at the start of each of the caster's next 3 turns; a failed roll leaves it Poisoned.  The cloud
  clears at the start of the caster's 4th turn after the cast.  A unit under two clouds rolls once
  a turn.
THE BATTLE OBJECT  TTacticalCombat's instance size 0x60 (build_sand_storm_tc.py's) -> 0xA0 (VMT
  0x00413314 - 0x1C); NewInstance zero-fills the new bytes, so every battle starts with no cloud.
  Four cloud records of 16 bytes at +0x60, +0x70, +0x80, +0x90:
      +0x0 byte  age: 0 free, 1 at the cast, +1 at each of the caster's turn starts; at 4 freed
      +0x1 byte  the caster's combat player ([unit+0x45], the numbering of [map+0xED])
      +0x2 byte  build_sulphur_haze_cloud.py's display state (0 not drawn yet, 1 shown, 2 fading)
      +0x4 word  centre x          +0x6 word  centre y
      +0x8 dword build_sulphur_haze_cloud.py's frame stamp
      +0xC byte  the caster's combat id ([unit+0xC]): the record stands in for the caster in
                 CreateCA, which reads only that byte (build_sulphur_haze.py)
  A cast takes the first free record, or else the oldest.  Every reader tests [VMT-0x1C] >= 0xA0.
THE CAST  SpellTypes[140] = 0x1E, Geyser's: the burst at the target hex (the record's effect slots,
  build_sulphur_haze_pfs.py), then the landing.
  N   0x0040F0A8  NextStrike's `mov eax,[ebp-4] / cmp byte [eax+0x24],5` (7 B, ahead of the kind-5
      `jne` that leads to build_threads_tc.py's 0x0040F0BE) -> jmp cave_alias: for a cast ([TE+0x14]
      0x34) of spell 140, [fx+0x2C] = nil (Disease Cloud's way), so Geyser's class acts on no unit,
      then the exit 0x0040F227 (build_vafur_flames_tc.py's hook there passes other ids on).
  L   0x0040C604  the landing's `call HPtoHX` (the landing hex into [ebp-0x28] / [ebp-0x2C]; 5 B,
      reached by every landing effect, ahead of build_thunderstrike_tc.py's hook at 0x0040C609) ->
      call cave_land: HPtoHX replayed; for kind 0x34, class 0x1E, spell 140 the cast -- a cloud
      record at the hex, the cloud's rolls, the spell's sound cue 1 -- then the loop's next effect
      (0x0040CAF2).  Other effects return.  No 0x31003 message: walls, terrain and structures are
      untouched.
  S   0x0042E207  Geyser's spray count `call RandInt` (5 B, display only) -> call cave_spray: RandInt
      replayed; for spell 140 the count becomes 0 (-0x14 + 0x14), so no water spray.
THE ROLLS (r_roll, at the cast and at turn starts)  for each live, enabled unit on the 61 hexes that
  can be poisoned (not Magic Immune 0x06, Poison Immune 0x0A or Poisoned 0x60, its unit's immunity
  mask +0xEC without 0x10 -- build_sulphur_haze.py's filter; IsClass is not needed for a unit taken
  from a field's unit HS): System.RandSeed := TAoWHSMap.Random(map, $FFFFFF), the spell's CreateCA
  (VMT +0x78, the record as the caster) and TCombat.ExecuteCombatAction.  The CA is recorded, so the
  battle's replay shows the same poisonings.
THE TURNS
  T   0x0041BEE2  TAoWCombatMap.NewTurn's `lea eax,[ebp-0x44] / mov ecx,[ebp-4]` (6 B, after the
      battle's TNewCombatTurnCA and the sample, before the 0x20021001 broadcast that turns
      build_vafur_flames_tc.py's flames) -> jmp cave_tick: for each record of the player whose turn
      begins ([map+0xED]): age 4 frees it; otherwise age + 1 and its rolls, skipping units within 4
      of a record already rolled this turn.
THE PREVIEW  P 0x00428258  TRangedPathHS.Show's `mov eax,[ebp-4] / mov eax,[eax+0x18]` (6 B, the
  spell/ability split, ahead of build_threads_tc.py's 0x0042826F) -> jmp cave_preview: for spell 140
  the preview image on every hex of the 61 (build_threads_tc.py's drawing), then the exit.
THE AI  A 0x00415BFD  TCAI.CheckUnit's `call dHXtoRad` (the caster's distance, stored to [ebp-0x34];
  5 B, ahead of build_sand_storm_tc.py's 0x00415C05 and the five spell-ladder hooks) -> call
  cave_ai: dHXtoRad replayed; spell 140 runs vanilla's range and mana tests (0x00415C02..0x00415C25)
  and Thousand Threads' search at radius 4 -- the aimed unit's hex and its in-range neighbours, each
  scored by EvalPath and EvalArea61 (EvalArea 0x00414D14 to HN 60, bounds-checked; the values are
  build_sulphur_haze.py's: 0 for a unit that cannot be poisoned, own units subtracted) -- then the
  owner's gate: at the chosen centre the units on the 61 hexes that can be poisoned and stand under
  no cloud yet are counted, enemies minus own (GetSide & 0x7F); below 3 the path and area values are
  zeroed, so the AI does not cast it.  Other spells return.  The scratch dwords the tail reads are
  restored.  Without this hook the AI never weighs spell 140 (the per-id switch ends at 128).
STEAM VEIL (spell 141, build_steam_veil_tc.py, 2026-12-02) shares the class and these sites: N nils
  the target for 141 as for 140; L sends kind 0x34, class 0x1E, spell 141 to its E_LAND (0x0045F000)
  with the call's return and argument dropped; T calls its E_TICK (0x0045F008) with EAX = the map
  after the clouds' turn.  Each entry runs only while its stub's first byte is E9 (that script
  applied); otherwise 141 lands as nothing.  The hook targets keep their 2026-11-25 addresses (PINS):
  cave_alias, cave_land and cave_tick are 5-byte jmps to their bodies after cave_ai.

RNG: P1 SYNCED, the bridge (each CA's raw HitRole follows a reseed from the synced map Random), at
the landing and at the turn start, where build_vafur_flames_tc.py's flames draw the same way.  The
draws are gated on replicated state only (the TE, the cloud records, the units on the hexes).
Sites: RNG_SITES.  The spray's RandInt is vanilla's display draw.
Slot 0x00461000-0x00461BFF, exclusive.  PIC.  Surgical --undo.

Couplings
  * build_sand_storm_tc.py owns the size 0x50 -> 0x60; this script takes it 0x60 -> 0xA0.  Apply it
    after that script and undo it first (build_sand_storm_tc.py accepts 0xA0 and refuses --undo
    while it is there).  Sand Storm's block +0x50..+0x5F is untouched.
  * build_sulphur_haze_cloud.py reads the records and writes only +0x2 and +0x8.
  * build_steam_veil_tc.py grows the object 0xA0 -> 0x160 (wall records from +0xA0): this script
    then accepts 0x160 and refuses --undo until that script is undone.

    python build_scripts/build_sulphur_haze_tc.py            dry run + state
    python build_scripts/build_sulphur_haze_tc.py --apply
    python build_scripts/build_sulphur_haze_tc.py --undo
    python build_scripts/build_sulphur_haze_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run
from piccave import pic
import spelltypes                                  # noqa: E402

SULPHUR, HEXES, RADIUS, TURNS, MIN_NET = 140, 61, 4, 3, 3
SLOT = (0x00461000, 0x00461C00)
STEAM = 141                                  # build_steam_veil_tc.py's spell: same class, same sites
STEAM_LAND, STEAM_TICK = 0x0045F000, 0x0045F008   # its pinned entries (jmp stubs, tested for E9)
SIZE_STEAM = 0x160                           # build_steam_veil_tc.py grows the object further
SPELLTYPES, CLASS_GEYSER, KIND_CAST = spelltypes.table_va(), 0x1E, 0x34
MAGIC_IMMUNITY, POISON_IMMUNITY, POISONED, POISON_BIT = 0x06, 0x0A, 0x60, 0x10

# the battle object
TTC_VMT, SIZE_OLD, SIZE_NEW = 0x00413314, 0x60, 0xA0
CLOUDS, NREC, REC = 0x60, 4, 0x10
AGE, PLAYER, CX, CY, CASTER = 0x0, 0x1, 0x4, 0x6, 0xC
FREE_AT = TURNS + 1

GETXYZ, HPTOHX, HXTOHP, CENTERHN, DHXTORAD = 0x00402DF4, 0x004022C4, 0x004022BC, 0x004022AC, 0x004022A4
GETMAPLEVEL, GETFIELD, GETSPELL, SFXPLAY, RANDOM, EXEC_CA = 0x00401E64, 0x00401E54, 0x004029B4, 0x004022F4, 0x0040298C, 0x0040259C
GETSIDE, GET_TCU, XYZ_COUNT, LIB_IMAGE, IMG_SHOW = 0x0040252C, 0x0041D2E8, 0x00402DFC, 0x004016F4, 0x004016A4
EVALPATH, EVALHEX, RANDINT = 0x00414DA8, 0x00414754, 0x00401020
VAR_CONTAINER, VAR_COMBATMAP, VAR_HSSET, VAR_MAP, VAR_SEED = 0x00469420, 0x0046C064, 0x0046E8D0, 0x0046E8D4, 0x0046DC08
UNIT_HS, L_W, L_H = 0x220104, 0x0C, 0x10

SITES = {   # name: (va, vanilla bytes, kind, host function)
    "alias":   (0x0040F0A8, "8b45fc80782405", "jmp", (0x0040D290, 0x0040F4B0)),
    "land":    (0x0040C604, None, "call", (0x0040B2F8, 0x0040D290)),
    "spray":   (0x0042E207, None, "call", (0x00429E78, 0x0042F978)),
    "tick":    (0x0041BEE2, "8d45bc8b4dfc", "jmp", (0x0041BB30, 0x0041BFB8)),
    "preview": (0x00428258, "8b45fc8b4018", "jmp", (0x00427EE4, 0x004288B8)),
    "ai":      (0x00415BFD, None, "call", (0x004152A8, 0x00418170)),
}
CALLEE = {"land": HPTOHX, "spray": RANDINT, "ai": DHXTORAD}
N_KIND5, N_OTHER, N_DONE = 0x0040F0B1, 0x0040F0BE, 0x0040F227
LANDING_DONE = 0x0040CAF2
T_RESUME = 0x0041BEE8
PV_RESUME, PV_EXIT = 0x0042825E, 0x004285DE
AI_TAIL = 0x004164C8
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

# eax = combat object -> eax 1 when it can be poisoned (build_sulphur_haze.py's filter).
POISONABLE_FN = "\n    l_poisonable:\n        push esi\n        mov  esi, eax\n" + "".join(f"""
        mov  eax, esi
        mov  edx, {ab:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  k_no""" for ab in (MAGIC_IMMUNITY, POISON_IMMUNITY, POISONED)) + f"""
        mov  eax, dword ptr [esi + 0x4c]
        test eax, eax
        je   k_no
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xec]
        test al, {POISON_BIT:#x}
        jne  k_no
        mov  eax, 1
        pop  esi
        ret
    k_no:
        xor  eax, eax
        pop  esi
        ret
"""

# eax = x, edx = y, ecx = a mask of records (bit i = record i, -1 = every live record) -> eax 1 when
# the hex lies within RADIUS of the centre of one of them.  ebx = the anchor.
INCLOUD_FN = f"""
    l_incloud:
        push esi
        push edi
        push ebp
        mov  ebp, esp
        sub  esp, 0xc
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], edx
        mov  dword ptr [ebp - 0xc], ecx
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  esi, dword ptr [eax + 0xe4]
        test esi, esi
        je   i_no
        mov  eax, dword ptr [esi]
        cmp  dword ptr [eax - 0x1c], {SIZE_NEW:#x}
        jb   i_no
        lea  esi, [esi + {CLOUDS:#x}]
        xor  edi, edi
    i_rec:
        bt   dword ptr [ebp - 0xc], edi
        jae  i_next
        cmp  byte ptr [esi + {AGE}], 0
        je   i_next
        push dword ptr [ebp - 8]
        movzx eax, word ptr [esi + {CX}]
        movzx edx, word ptr [esi + {CY}]
        mov  ecx, dword ptr [ebp - 4]
        call {DHXTORAD:#x}
        cmp  eax, {RADIUS}
        jle  i_yes
    i_next:
        add  esi, {REC:#x}
        inc  edi
        cmp  edi, {NREC}
        jne  i_rec
    i_no:
        xor  eax, eax
        jmp  i_out
    i_yes:
        mov  eax, 1
    i_out:
        mov  esp, ebp
        pop  ebp
        pop  edi
        pop  esi
        ret
"""


def t_tramp(name):
    """A hook target kept at its address since 2026-11-25: jmp to its body behind the other caves."""
    return lambda va: jmp_to(va, B[name + "_body"], 5)


def t_alias(va):
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        cmp  dword ptr [eax + 0x14], {KIND_CAST:#x}
        jne  n_go
        cmp  dword ptr [eax + 0x18], {SULPHUR}
        je   n_nil
        cmp  dword ptr [eax + 0x18], {STEAM}
        jne  n_go
    n_nil:
        mov  eax, dword ptr [ebp - 0x10]
        xor  edx, edx
        mov  dword ptr [eax + 0x2c], edx
        jmp  {N_DONE:#x}
    n_go:
        cmp  byte ptr [eax + 0x24], 5
        jne  {N_OTHER:#x}
        jmp  {N_KIND5:#x}
    """, va)


def t_roll(va):
    """r_roll(eax = the cloud record, edx = the spell, ecx = a mask of records rolled already this
    turn): every unit on the record's 61 hexes that can be poisoned and lies under none of the
    masked records gets the spell's CA, reseeded from the synced map Random first."""
    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x20
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], edx
        mov  dword ptr [ebp - 0xc], ecx
        {{ANC}}
        xor  edi, edi
    r_hex:
        lea  eax, [ebp - 0x10]
        push eax
        lea  eax, [ebp - 0x14]
        push eax
        mov  ecx, edi
        mov  eax, dword ptr [ebp - 4]
        movzx edx, word ptr [eax + {CY}]
        movzx eax, word ptr [eax + {CX}]
        call {CENTERHN:#x}
        mov  eax, dword ptr [ebp - 0x10]
        mov  edx, dword ptr [ebp - 0x14]
        call l_unit
        test eax, eax
        je   r_next
        mov  esi, eax
        cmp  dword ptr [ebp - 0xc], 0
        je   r_ok
        mov  eax, dword ptr [ebp - 0x10]
        mov  edx, dword ptr [ebp - 0x14]
        mov  ecx, dword ptr [ebp - 0xc]
        call l_incloud
        test eax, eax
        jne  r_next
    r_ok:
        mov  eax, esi
        call l_poisonable
        test eax, eax
        je   r_next
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax]
        mov  edx, 0xffffff
        call {RANDOM:#x}
        mov  edx, dword ptr [ebx + {{SEED}}]
        mov  dword ptr [edx], eax
        push 0
        mov  ecx, esi
        mov  edx, dword ptr [ebp - 4]
        mov  eax, dword ptr [ebp - 8]
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0x78]
        mov  dword ptr [ebp - 0x18], eax
        mov  edx, eax
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0xe4]
        call {EXEC_CA:#x}
        mov  eax, dword ptr [ebp - 0x18]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
    r_next:
        inc  edi
        cmp  edi, {HEXES}
        jne  r_hex
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """ + FIELD_FN + POISONABLE_FN + INCLOUD_FN
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER, "MAP": VAR_MAP, "SEED": VAR_SEED})


def t_land(va):
    """call HPtoHX retargeted: eax/edx/ecx its arguments, [esp] the return (0x0040C609), [esp+4] the
    out-pointer for y.  Host frame: [ebp-4] the TE ([+0x10] the caster), [ebp-0x20] the effect,
    [ebp-0x28] / [ebp-0x2C] the landing hex once HPtoHX has run."""
    src = f"""
        push dword ptr [esp + 4]
        call {HPTOHX:#x}
        push eax
        mov  eax, dword ptr [ebp - 0x20]
        cmp  dword ptr [eax + 0x14], {KIND_CAST:#x}
        jne  l_ret
        cmp  byte ptr [eax + 0x34], {CLASS_GEYSER:#x}
        jne  l_ret
        cmp  dword ptr [eax + 0x18], {SULPHUR}
        je   l_sul
        cmp  dword ptr [eax + 0x18], {STEAM}
        jne  l_ret
        pop  eax
        add  esp, 8
        jmp  {B['steamjmp']:#x}
    l_sul:
        pop  eax
        add  esp, 8
        push ebx
        push esi
        push edi
        {{ANC}}
        mov  esi, dword ptr [ebx + {{CONTAINER}}]
        mov  esi, dword ptr [esi]
        mov  esi, dword ptr [esi + 0xe4]
        test esi, esi
        je   l_out
        mov  eax, dword ptr [esi]
        cmp  dword ptr [eax - 0x1c], {SIZE_NEW:#x}
        jb   l_out
        lea  edi, [esi + {CLOUDS:#x}]
        xor  ecx, ecx
        xor  edx, edx
    l_find:
        lea  eax, [esi + ecx + {CLOUDS:#x}]
        cmp  byte ptr [eax + {AGE}], 0
        je   l_take
        mov  al, byte ptr [eax + {AGE}]
        cmp  al, dl
        jbe  l_older
        mov  dl, al
        lea  edi, [esi + ecx + {CLOUDS:#x}]
    l_older:
        add  ecx, {REC:#x}
        cmp  ecx, {NREC * REC:#x}
        jne  l_find
        jmp  l_fill
    l_take:
        mov  edi, eax
    l_fill:
        xor  eax, eax
        mov  dword ptr [edi], eax
        mov  dword ptr [edi + 4], eax
        mov  dword ptr [edi + 8], eax
        mov  dword ptr [edi + 0xc], eax
        mov  byte ptr [edi + {AGE}], 1
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x10]
        test eax, eax
        je   l_pos
        mov  dl, byte ptr [eax + 0x45]
        mov  byte ptr [edi + {PLAYER}], dl
        mov  dl, byte ptr [eax + 0xc]
        mov  byte ptr [edi + {CASTER}], dl
    l_pos:
        mov  eax, dword ptr [ebp - 0x28]
        mov  word ptr [edi + {CX}], ax
        mov  eax, dword ptr [ebp - 0x2c]
        mov  word ptr [edi + {CY}], ax
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, {SULPHUR}
        call {GETSPELL:#x}
        test eax, eax
        je   l_out
        push eax
        mov  edx, eax
        mov  eax, edi
        xor  ecx, ecx
        call {B['roll']:#x}
        pop  eax
        mov  edx, dword ptr [ebx + {{COMBATMAP}}]
        cmp  byte ptr [edx + 0x129], 0
        je   l_out
        mov  eax, dword ptr [eax + 0x28]
        mov  edx, 1
        call {SFXPLAY:#x}
    l_out:
        pop  edi
        pop  esi
        pop  ebx
        jmp  {LANDING_DONE:#x}
    l_ret:
        pop  eax
        ret  4
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER, "COMBATMAP": VAR_COMBATMAP, "HSSET": VAR_HSSET})


def t_spray(va):
    """call RandInt retargeted (the spray count, + 0x14 after the return); [ebp-8] the effect."""
    return asm(f"""
        call {RANDINT:#x}
        push edx
        mov  edx, dword ptr [ebp - 8]
        cmp  dword ptr [edx + 0x14], {KIND_CAST:#x}
        jne  s_out
        cmp  dword ptr [edx + 0x18], {SULPHUR}
        jne  s_out
        mov  eax, -0x14
    s_out:
        pop  edx
        ret
    """, va)


def t_tick(va):
    """jmp from T: [ebp-4] the combat map, [map+0xED] the player whose turn begins, [map+0xE4] the
    battle."""
    src = f"""
        pushad
        sub  esp, 0x10
        mov  esi, dword ptr [ebp - 4]
        mov  dword ptr [esp], esi
        {{ANC}}
        mov  esi, dword ptr [esi + 0xe4]
        test esi, esi
        je   t_out
        mov  eax, dword ptr [esi]
        cmp  dword ptr [eax - 0x1c], {SIZE_NEW:#x}
        jb   t_out
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, {SULPHUR}
        call {GETSPELL:#x}
        test eax, eax
        je   t_out
        mov  dword ptr [esp + 4], eax
        mov  dword ptr [esp + 8], 0
        xor  edi, edi
    t_rec:
        mov  eax, edi
        shl  eax, 4
        lea  eax, [esi + eax + {CLOUDS:#x}]
        cmp  byte ptr [eax + {AGE}], 0
        je   t_next
        mov  ecx, dword ptr [esp]
        mov  dl, byte ptr [ecx + 0xed]
        cmp  byte ptr [eax + {PLAYER}], dl
        jne  t_next
        cmp  byte ptr [eax + {AGE}], {FREE_AT}
        jb   t_roll
        mov  byte ptr [eax + {AGE}], 0
        jmp  t_next
    t_roll:
        inc  byte ptr [eax + {AGE}]
        mov  edx, dword ptr [esp + 4]
        mov  ecx, dword ptr [esp + 8]
        call {B['roll']:#x}
        bts  dword ptr [esp + 8], edi
    t_next:
        inc  edi
        cmp  edi, {NREC}
        jne  t_rec
    t_out:
        cmp  byte ptr [ebx + {{STICK}}], 0xe9
        jne  t_nosteam
        mov  eax, dword ptr [esp]
        call {STEAM_TICK:#x}
    t_nosteam:
        add  esp, 0x10
        popad
        lea  eax, [ebp - 0x44]
        mov  ecx, dword ptr [ebp - 4]
        jmp  {T_RESUME:#x}
    """
    return pic(src, va, "ebx", {"HSSET": VAR_HSSET, "STICK": STEAM_TICK})


def t_steamjmp(va):
    """From the landing for spell 141, the call's return and argument dropped: on to
    build_steam_veil_tc.py's E_LAND while its stub holds the jmp, else the loop's next effect."""
    src = f"""
        push ebx
        {{ANC}}
        cmp  byte ptr [ebx + {{SLAND}}], 0xe9
        pop  ebx
        jne  j_done
        jmp  {STEAM_LAND:#x}
    j_done:
        jmp  {LANDING_DONE:#x}
    """
    return pic(src, va, "ebx", {"SLAND": STEAM_LAND})


def t_preview(va):
    """Uses only eax/ecx/edx (the host saves only ebx).  build_threads_tc.py's drawing at HN 0..60."""
    PATH = """
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x18]
        mov  eax, dword ptr [eax + 0x34]"""
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x18]
        push eax
        call {GET_TCU:#x}
        cmp  dword ptr [eax + 0x34], {KIND_CAST:#x}
        jne  p_go
        cmp  dword ptr [eax + 0x38], {SULPHUR}
        jne  p_go
        pop  eax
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
    p_go:
        pop  eax
        jmp  {PV_RESUME:#x}
    """, va)


def t_ea61(va):
    """EvalArea 0x00414D14 widened to HN 0..60, with a bounds check before EvalHex (which has none).
    Same 9 stack arguments, ret 0x24.  build_threads_tc.py's t_ea37 at radius 4."""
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
    """EvalPath (-> eax) then EvalArea61 (+= [out]) at hex ([ebp-x], [ebp-y]), as case 0x75 does."""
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
        call {B['ea61']:#x}
        pop  eax"""


SCRATCH = (0x14, 0x18, 0x2C, 0x30, 0x34, 0x38, 0x3C)
SAVE = "\n".join("        push dword ptr [ebp - %#x]" % o for o in SCRATCH)
RESTORE = "\n".join("        pop  dword ptr [ebp - %#x]" % o for o in reversed(SCRATCH))


def t_ai(va):
    """call dHXtoRad retargeted: eax/edx/ecx its arguments, [esp] the return (0x00415C02, `mov
    [ebp-0x34],eax`), [esp+4] its stack argument.  CheckUnit's frame: [ebp-0x60] the spell id,
    [ebp+0x14] the caster (its +0x60 the HS: +0x74/+0x78 x/y), [ebp-8]/[ebp-0xC] the aimed hex,
    then the chosen centre; [ebp-0x58]/[ebp-0x64] the path and area values; [ebp-0x24] the range.
    build_threads_tc.py's t_ai at radius 4, after vanilla's 0x00415C02..0x00415C25."""
    src = f"""
        push dword ptr [esp + 4]
        call {DHXTORAD:#x}
        cmp  dword ptr [ebp - 0x60], {SULPHUR}
        je   a_ours
        ret  4
    a_ours:
        add  esp, 8
        mov  dword ptr [ebp - 0x34], eax
        cmp  eax, dword ptr [ebp - 0x24]
        jle  a_in
        mov  eax, dword ptr [ebp - 0x1c]
        cmp  eax, dword ptr [ebp - 0x24]
        jg   {AI_TAIL:#x}
    a_in:
        mov  eax, dword ptr [ebp - 0x64]
        mov  dword ptr [ebp - 0x28], eax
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
        call l_poisonable
        test eax, eax
        pop  eax
        je   g_next
        push eax
        mov  eax, dword ptr [esp + 8]
        mov  edx, dword ptr [esp + 4]
        mov  ecx, -1
        call l_incloud
        test eax, eax
        pop  eax
        jne  g_next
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
    """ + FIELD_FN + POISONABLE_FN + INCLOUD_FN
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER})


BUILDERS = [("alias", t_tramp("alias")), ("spray", t_spray), ("roll", t_roll), ("land", t_tramp("land")),
            ("tick", t_tramp("tick")), ("preview", t_preview), ("ea61", t_ea61), ("ai", t_ai),
            ("alias_body", t_alias), ("land_body", t_land), ("tick_body", t_tick), ("steamjmp", t_steamjmp)]
# The hook targets keep the addresses they were applied at (2026-11-25); alias, land and tick grew for
# Steam Veil (2026-12-02), so they are jmps to bodies placed after the AI cave.
PINS = {"alias": 0x00461000, "spray": 0x00461030, "land": 0x00461250, "tick": 0x00461360,
        "preview": 0x00461400, "ai": 0x004615B0}


def layout():
    for n, _b in BUILDERS:
        B.setdefault(n, SLOT[0] + 0x400)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for n, b in BUILDERS:
            if n in PINS:
                assert va <= PINS[n], "cave_%s overruns its pinned address" % n
                va = PINS[n]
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


RNG_SITES = (0x004610C5,)               # the synced Random in cave_roll, before each CreateCA


def call_bytes(va, dst):
    return b"\xE8" + struct.pack("<i", dst - (va + 5))


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    u32 = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    for name, (va, van, kind, _fn) in SITES.items():
        if kind == "call" and rb(va, 5) not in (call_bytes(va, CALLEE[name]), call_bytes(va, B[name])):
            sys.exit("ABORT: %08X is not `call %08X` (%s)" % (va, CALLEE[name], rb(va, 5).hex()))
    for va, want, what in (
            (0x0040C5FD, "8b40048d4dd85a", "the landing's x and @x before HPtoHX"),
            (0x0040C5B1, "8d45d450", "the landing's push of @y"),
            (0x0040F0AF, "750d", "NextStrike's kind-5 jne"),
            (0x0042E20C, "83c014", "the spray count's + 0x14"),
            (0x00415C02, "8945cc", "CheckUnit's store of the distance"),
            (0x0041BEE8, "ba01100220", "NewTurn's turn-start message id"),
            (0x0042825E, "e8", "TRangedPathHS.Show's call GetTCUnitHS")):
        if rb(va, len(want) // 2).hex() != want:
            sys.exit("ABORT: %s is not at %08X (%s)" % (what, va, rb(va, len(want) // 2).hex()))
    if P.relocs_in(d, TTC_VMT - 0x1C, TTC_VMT - 0x18):
        sys.exit("ABORT: a .reloc entry sits on TTacticalCombat's instance size")
    if d[P.va2off(d, SPELLTYPES + SULPHUR)] not in (0, CLASS_GEYSER):
        sys.exit("ABORT: SpellTypes[%d] is taken" % SULPHUR)
    if u32(TTC_VMT - 0x1C) not in (SIZE_OLD, SIZE_NEW, SIZE_STEAM):
        sys.exit("ABORT: TTacticalCombat's instance size is %#x: build_sand_storm_tc.py first" % u32(TTC_VMT - 0x1C))


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    size_new = SIZE_NEW
    if struct.unpack_from("<I", d, P.va2off(d, TTC_VMT - 0x1C))[0] == SIZE_STEAM:
        if "--undo" in sys.argv:
            sys.exit("ABORT: build_steam_veil_tc.py has grown TTacticalCombat to %#x: undo it first" % SIZE_STEAM)
        print("  instance size %#x: build_steam_veil_tc.py's, which keeps this block" % SIZE_STEAM)
        size_new = SIZE_STEAM
    hooks = [(TTC_VMT - 0x1C, struct.pack("<I", SIZE_OLD), struct.pack("<I", size_new)),
             (SPELLTYPES + SULPHUR, b"\x00", bytes([CLASS_GEYSER]))]
    interior = []
    for name, (va, van, kind, fn) in SITES.items():
        if kind == "call":
            hooks.append((va, call_bytes(va, CALLEE[name]), call_bytes(va, B[name])))
            interior.append((va, va + 5) + fn)
        else:
            van = bytes.fromhex(van)
            hooks.append((va, van, jmp_to(va, B[name], len(van))))
            interior.append((va, va + len(van)) + fn)
    found = rng_sites(blobs)
    if found != RNG_SITES:
        sys.exit("ABORT: RNG_SITES are stale: %s" % " ".join("%08X" % a for a in found))
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in B.items()))
    run("build_sulphur_haze_tc -- Sulphur Haze (AoWTCPCK)", hooks, blobs, SLOT, interior)


if __name__ == "__main__":
    main()
