#!/usr/bin/env python
r"""
build_bridge_construct.py -- Construct can build a bridge: 50 gold, 3 turns.  AoWEPACK.dpl.
Ported from Inioch's AoWx 1.37.420 (patch_build_bridge_v2.py, patch_bridge_site_look_v2/v3.py, his
note build-bridge.md; references only, rewritten here).  Owner's rulings 2026-11-21: every terrain a
hexagon bridge stands on (Water, Ice, Lava, Cave Water, Cave Ice, Chasm, Sky -- Clear Sky is Sky);
the AI does not build bridges; AoWx's look; Ice stays Ice under the bridge.
Companions: build_bridge_construct_art.py (the side-panel pictures, BORDER.ILB ids 199-204) and
build_construct_dlg_tall.py (AoWz.exe: the Construct dialog shows five rows).

IN PLAY
  The Construct dialog lists "Build Bridge" (50 gold, 3 turns).  The builder stands on the hex: in a
  ship on Water or Cave Water, on foot on Ice or Cave Ice, flying (an enchantment) over Lava, Chasm or
  Sky.  The hex must not be land (AoWE.Land), carry no road, bridge, mountain or hill and no
  structure, lie in no other player's domain, and have land on both ends of one axis (the hexagon
  bridge's own DirectionValid rule).  Otherwise "Cannot build on current location".
  The builder unit is used up, as for a tower or shipyard: vanilla TConstructStructureTE.Execute ends
  with the builder's VMT +0x1AC, TUnit.Killed (THero.Killed for a hero).
  The site shows the vanilla construction crane and builders, without the tower stump; its panel
  says "Bridge", "A bridge under construction. When it is finished, armies can cross here.", and
  shows AoWx's painting (surface picture on Surface, Firmament and Faery; underground elsewhere).
  On the builder's third turn the army on the hex, if it cannot stand on a bridge (a ship), moves to
  the nearest free hex it can stand on (TArmyHS.PlaceEx, unowned or its own domain, ~3 rings); the
  site is removed, "Bridge built" is posted as vanilla posts "<structure> built", and the bridge is
  placed on the hex's own terrain (TAoWHSMap.PlaceTerrain, overlay 5).  When the axis rule fails or
  the army has nowhere to go, nothing happens and the next turn tries again.

HOW (Inioch's design)
  * The control: TTowerConstructionControl's VMT (0x557C352C, -0x40..+0x64) copied into BSS at package
    init, slots GetInfo +0x4C, CanConstruct +0x50 (TStructureConstructionControl's, 0x557621EC), ID
    +0x58 (5), ValidateLocation +0x5C replaced; an instance registered right after the Tower
    (Tower.RegisterTower's `call RegisterConstructionControl` 0x557C39F9).  The exe's dialog lists
    every registered control.  Construct (+0x54) and StructureResource (+0x60, the tower) stay, so
    TConstructStructureTE (token event, every peer) builds a TTower: the 3-turn countdown, the save
    and the crane come with it.
  * Placing a tower on a non-land hex: while TConstructStructureTE.Execute places OUR control's
    structure (call at 0x55761FA1, FLAG set around it), TStructure.CanPlace answers yes and
    TStructure.PlaceHX goes straight to TILTerrainMO.PlaceHX (no pad), and TTower's ValidTerrainType
    (+0x128) accepts a non-land terrain -- also afterwards while under construction, which a reload
    asks -- so the hex keeps its terrain.  Without it a land terrain is forced and the ship dies
    (Inioch's v1).
  * A "site" = a TTower under construction ([+0x24] != 0xFF) on a non-land hex.  Vanilla can make
    none: Construct's own tower needs land, and a map-placed tower is never under construction.
  * TTower's BuildingDone (+0x19C) keeps a site building with 0 days; TTower's NewTurn (+0x178) runs
    vanilla, then converts a site with 0 days on its builder's turn.  TStructure.NewTurn re-calls
    BuildingDone on every builder turn while the days are 0, so a failed conversion retries.
  * Look: TStructureResource.Show draws a site's slot from the head's sub-sequence (crane, builders)
    in both of its paths (0x55760637, the AoWEPACK chain loop; 0x55760724, ShowComplexImage
    reimplemented from the sub-sequence); GetName +0x148, GetDescription +0x144, the panel strips
    +0x138/+0x13C/+0x140 (BORDER.ILB ids 199+part, +3 underground, through slot 0x20's library and
    GetSafe; a missing picture falls back to the tower's).

HOOKS (pre-hook bytes are vanilla; --undo restores them)
    0x557C39F9  Tower.RegisterTower  `call RegisterConstructionControl` -> call E_REG
    0x55761FA1  TConstructStructureTE.Execute  `mov esi,[eax] / call [esi+0x68]` -> call E_EXE
    0x5575ECC8  TStructure.CanPlace entry (5 B) -> jmp E_CPL
    0x5575ED10  TStructure.PlaceHX entry (5 B) -> jmp E_PHX
    0x55760637  TStructureResource.Show  `mov esi,[eax+edi*4] / test esi,esi` -> call E_SHW
    0x55760724  TStructureResource.Show  `call ShowComplexImage` -> call E_SC
    TTower VMT 0x557C31A8 slots (.reloc kept): +0x128 ValidTerrainType, +0x138/+0x13C/+0x140 border
    strips, +0x144 GetDescription, +0x148 GetName, +0x178 NewTurn, +0x19C BuildingDone.
CAVE  0x558E5800-0x558E5FFF (exclusive).  Entries pinned at +5k (ENTRIES).  PIC: rel32 branches, one
  call/pop anchor (get_anc -> EBX).  Literal: the description AnsiString in the tail.
BSS   0x558FA700-0x558FA7BF: the control VMT copy (0x558FA700, VMT 0x558FA740), FLAG 0x558FA7A8,
  the description TStringList 0x558FA7AC (created on first use).

RNG: no draw of its own.  The completion calls TAoWHSMap.PlaceTerrain, whose one draw is P1 SYNCED
  (TAoWHSMap.Random into System.RandSeed; host PlaceTerrain is in the SYNC list), from TPlayerStructure.
  NewTurn on every peer, the context vanilla's Raise Terrain revert calls it from.  Every gate is
  replicated state (terrain, overlay, structures, armies, the turn's player).

Couplings
  * AoWE.Land (0x5575AEA4) is build_bridge_skychasm.py's bitmask {Water, Ice, Lava, Cave Water,
    Chasm, Cave Ice, Sky}: it decides both where a site may stand and the axis rule.  This script
    refuses another Land.
  * build_hss_addresource.py's Chasm and Sky hexagon-bridge records are what PlaceTerrain places
    there; without them those two terrains build nothing (the site is removed, the gold spent).
  * build_razebattle_tower.py owns TTower VMT +0x1B0 (raze); untouched.  A site is a TTower and can
    be captured or razed like one.
  * build_shipyard_income.py counts bridged water as water; a bridge changes no terrain.
  * build_maplevel4.py's shared level numbering: the panel picks the surface picture on slots 0
    (Surface), 3 (Firmament) and 5 (Faery), mask 0x29.
  * The tower's under-construction slots (0x19-0x1B) in Release.hss give the crane and builders.

PLAYED THROUGH 2026-11-21 in a hidden copy (a test-only hook called the control for chosen units):
sites on Water, Lava, Sky, Chasm, Cave Water and Cave Ice kept their terrain, drew the crane without
the tower stump, showed name, description, days and both paintings, and became bridges after three
turns with "Bridge built"; a save made one day before completion reloaded its sites and completed
them; AoWz.exe's dialog showed five rows and refused land.  Launch: AoWz.exe and AoWzEd.exe on the
live module (the control registered fourth, between Tower and Shipyard).

Unproven: the move-off (no ship or swimmer could be put on a site in the test; walkers, floaters and
fire walkers are valid on a bridge); a site captured or razed by an enemy; a completion while the
site's info window is open (AoWx lists that as possibly dangling).

    python build_scripts/build_bridge_construct.py            dry run + state
    python build_scripts/build_bridge_construct.py --apply
    python build_scripts/build_bridge_construct.py --undo
    python build_scripts/build_bridge_construct.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import run
from piccave import pic, ansistr

COST, DAYS, CTRL_ID = 50, 3, 5
ID0 = 199                            # BORDER.ILB: 199-201 surface, 202-204 underground
SURFACE_LEVELS = 0x29                # slots 0 Surface, 3 Firmament, 5 Faery
BAD_OVERLAYS = 0x35                  # 0 Mountain, 2 Hill, 4 Road, 5 Bridge
PLACE_FLAGS = 6                      # PlaceEx: spiral past ring 0, own domain allowed
DESC = "A bridge under construction. When it is finished, armies can cross here."

SLOT = (0x558E5800, 0x558E6000)
ENTRIES = ("reg", "exe", "cpl", "phx", "vt", "shw", "sc", "bd", "nt", "nm", "ds", "tp", "md", "bb",
           "id", "gi", "vl")
ENTRY = {n: SLOT[0] + 5 * i for i, n in enumerate(ENTRIES)}

# BSS
CLONE = 0x558FA700
GVMT = CLONE + 0x40
FLAG = 0x558FA7A8
DESC_SL = 0x558FA7AC
BSS_END = 0x558FA7C0
CLONE_DW = 0xA4 // 4                 # VMT -0x40 .. +0x64 (25 slots; the class name follows)

# data cells / records (through the anchor)
MAPVAR = 0x558FA040                  # -> the map
STRUCT_CELL = 0x55713BD8             # -> TStructure
EV_CELL = 0x557FC624                 # -> TLocationTextEventLog
TSL_CELL = 0x558FB944                # IAT: Classes.TStringList
RS_BRIDGE, RS_BUILDX = 0x55706984, 0x5570772C
RS_CANT, RS_BUILT = 0x55707744, 0x55707714
TOWERCTL_VMT, TTOWER_VMT = 0x557C352C, 0x557C31A8
# code
RCC = 0x55771408                     # TConstructAbility.RegisterConstructionControl
TEOCREATE, TOBJCREATE = 0x55703064, 0x557010A8
SCC_CAN = 0x557621EC                 # TStructureConstructionControl.CanConstruct
ILT_PLACEHX, TS_VALIDTT = 0x55703584, 0x5575EC44
PS_NEWTURN, PS_BDONE = 0x55760A70, 0x557608F4
ORIG_TOP, ORIG_MID, ORIG_BOT = 0x5575EB0C, 0x5575EB58, 0x5575EBA4
ORIG_DESC, ORIG_NAME = 0x5575E988, 0x5575E950
LAND = 0x5575AEA4
GETLOC, GETMAPLEVEL, LVL_GETFIELD = 0x5577ED94, 0x557020EC, 0x557020DC
CENTERHN, FINDNTHS, FIELD_OWNER, GETARMYHS = 0x55702694, 0x55702004, 0x55771C98, 0x55771EB0
ARMY_VALIDTERR, PLACEEX, PLACETERRAIN = 0x5578DD64, 0x55791F58, 0x55778EEC
LOADRES, TRANSL, FORMAT = 0x55701210, 0x557249FC, 0x557015E4
LSTRASG, LSTRARRCLR, LSTRCLR = 0x55701150, 0x55701148, 0x55701140
SL_ADD, GETSEQ, GETSAFE = 0x5570171C, 0x557028E4, 0x5570293C
SCI, GETFRAME, IMGGET = 0x557022C4, 0x557028BC, 0x55702934
EV_CREATE, EV_SETLOC, EV_DISTRIB = 0x557FDC74, 0x557FDCFC, 0x557FE558
# hook sites
H_REG, H_EXE, H_CPL, H_PHX, H_SHW, H_SC = (0x557C39F9, 0x55761FA1, 0x5575ECC8, 0x5575ED10,
                                           0x55760637, 0x55760724)
CPL_BACK, PHX_BACK = H_CPL + 5, H_PHX + 5
VMT_SLOTS = {"vt": 0x128, "tp": 0x138, "md": 0x13C, "bb": 0x140, "ds": 0x144, "nm": 0x148,
             "nt": 0x178, "bd": 0x19C}
VMT_VANILLA = {"vt": TS_VALIDTT, "tp": ORIG_TOP, "md": ORIG_MID, "bb": ORIG_BOT, "ds": ORIG_DESC,
               "nm": ORIG_NAME, "nt": PS_NEWTURN, "bd": PS_BDONE}


def build_core(va):
    entries = "".join("        .byte 0xe9\n        .long e_%s - . - 4\n" % n for n in ENTRIES)
    src = entries + f"""
    get_anc:
        {{ANC}}
        ret

    ; ---------- E_REG: eax = Construct ability, edx = the tower control ----------
    e_reg:
        push ebx
        push esi
        push edi
        push eax
        call {RCC:#x}
        call get_anc
        lea  esi, [ebx + {{CLONE_SRC}}]
        lea  edi, [ebx + {{CLONE}}]
        mov  ecx, {CLONE_DW}
        cld
        .byte 0xf3, 0xa5
        lea  eax, [ebx + {{GVMT}}]
        mov  dword ptr [ebx + {{CLONE}}], eax
        lea  eax, [ebx + {{E_GI}}]
        mov  dword ptr [ebx + {{SLOT_GI}}], eax
        lea  eax, [ebx + {{SCC_CAN}}]
        mov  dword ptr [ebx + {{SLOT_CAN}}], eax
        lea  eax, [ebx + {{E_ID}}]
        mov  dword ptr [ebx + {{SLOT_ID}}], eax
        lea  eax, [ebx + {{E_VL}}]
        mov  dword ptr [ebx + {{SLOT_VL}}], eax
        xor  ecx, ecx
        mov  dl, 1
        lea  eax, [ebx + {{GVMT}}]
        call {TEOCREATE:#x}
        mov  edx, eax
        pop  eax
        call {RCC:#x}
        pop  edi
        pop  esi
        pop  ebx
        ret

    ; ---------- E_EXE: CreateAndPlace(eax = resource, edx = map, cl = x; level, y on the stack) ----------
    e_exe:
        push ebx
        call get_anc
        push eax
        push ecx
        mov  eax, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [eax]
        lea  ecx, [ebx + {{GVMT}}]
        cmp  eax, ecx
        pop  ecx
        pop  eax
        jne  ex_call
        mov  byte ptr [ebx + {{FLAG}}], 1
    ex_call:
        push dword ptr [esp + 0xc]
        push dword ptr [esp + 0xc]
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0x68]
        mov  byte ptr [ebx + {{FLAG}}], 0
        pop  ebx
        ret  8

    ; ---------- E_CPL / E_PHX: no pad and no terrain test while FLAG is set ----------
    e_cpl:
        push ebx
        call get_anc
        cmp  byte ptr [ebx + {{FLAG}}], 0
        pop  ebx
        je   cpl_orig
        mov  al, 1
        ret  8
    cpl_orig:
        push ebp
        mov  ebp, esp
        push ecx
        push esi
        jmp  {CPL_BACK:#x}

    e_phx:
        push ebx
        call get_anc
        cmp  byte ptr [ebx + {{FLAG}}], 0
        pop  ebx
        je   phx_orig
        jmp  {ILT_PLACEHX:#x}
    phx_orig:
        push ebp
        mov  ebp, esp
        push ecx
        push ebx
        jmp  {PHX_BACK:#x}

    ; ---------- E_VT: TTower.ValidTerrainType(eax = self, edx = terrain) -> al ----------
    e_vt:
        push eax
        push edx
        mov  eax, edx
        call {LAND:#x}
        test al, al
        pop  edx
        pop  eax
        jne  vt_orig
        push ebx
        call get_anc
        cmp  byte ptr [ebx + {{FLAG}}], 0
        pop  ebx
        jne  vt_yes
        cmp  byte ptr [eax + 0x24], 0xff
        je   vt_orig
    vt_yes:
        mov  eax, 1
        ret
    vt_orig:
        jmp  {TS_VALIDTT:#x}

    ; ---------- is_site(eax = structure) -> eax 0/1; keeps every other register ----------
    is_site:
        push ebx
        push edx
        call get_anc
        lea  edx, [ebx + {{TTOWER}}]
        cmp  dword ptr [eax], edx
        jne  is_no
        cmp  byte ptr [eax + 0x24], 0xff
        je   is_no
        mov  edx, dword ptr [eax + 4]
        test edx, edx
        je   is_no
        mov  al, byte ptr [edx + 0x14]
        call {LAND:#x}
        xor  al, 1
        jmp  is_out
    is_no:
        xor  eax, eax
    is_out:
        movzx eax, al
        pop  edx
        pop  ebx
        ret

    ; ---------- E_SHW: Show's chain loop starts at a site's sub-sequence ----------
    e_shw:
        mov  esi, dword ptr [eax + edi*4]
        test esi, esi
        je   shw_ret
        push eax
        mov  eax, ebx
        call is_site
        test al, al
        pop  eax
        je   shw_t
        mov  esi, dword ptr [esi + 0xc]
    shw_t:
        test esi, esi
    shw_ret:
        ret

    ; ---------- E_SC: ShowComplexImage(eax = res, edx = x, ecx = y; surface, slot, seed) ----------
    e_sc:
        push eax
        mov  eax, ebx
        call is_site
        test al, al
        pop  eax
        jne  sc_site
        jmp  {SCI:#x}
    sc_site:
        push ebp
        mov  ebp, esp
        push ebx
        push esi
        push edi
        push ecx
        push edx
        mov  edi, eax
        mov  eax, dword ptr [edi + 0x24]
        test eax, eax
        je   sc_done
        mov  edx, dword ptr [ebp + 0xc]
        cmp  edx, dword ptr [eax + 8]
        jae  sc_done
        mov  eax, dword ptr [eax + 4]
        mov  ebx, dword ptr [eax + edx*4]
        test ebx, ebx
        je   sc_done
    sc_next:
        mov  ebx, dword ptr [ebx + 0xc]
        test ebx, ebx
        je   sc_done
        mov  eax, dword ptr [edi + 0x18]
        mov  eax, dword ptr [eax + 0x3c]
        mov  edx, dword ptr [eax + 0x40]
        mov  ecx, dword ptr [ebp + 8]
        mov  eax, ebx
        call {GETFRAME:#x}
        cmp  eax, -1
        je   sc_next
        push dword ptr [ebp + 0x10]
        mov  edx, eax
        mov  eax, dword ptr [ebx + 0x10]
        call {IMGGET:#x}
        mov  ecx, dword ptr [ebp - 0x10]
        add  ecx, dword ptr [ebx + 0x28]
        mov  edx, dword ptr [ebp - 0x14]
        add  edx, dword ptr [ebx + 0x24]
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0x84]
        jmp  sc_next
    sc_done:
        lea  esp, [ebp - 0xc]
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret  0xc

    ; ---------- E_BD: a site stays under construction with 0 days ----------
    e_bd:
        push eax
        call is_site
        test al, al
        pop  eax
        je   bd_orig
        mov  byte ptr [eax + 0x25], 0
        ret
    bd_orig:
        jmp  {PS_BDONE:#x}

    ; ---------- E_NT: vanilla NewTurn, then a finished site on its builder's turn converts ----------
    e_nt:
        push ebx
        push esi
        mov  esi, eax
        mov  ebx, edx
        call {PS_NEWTURN:#x}
        mov  eax, esi
        call is_site
        test al, al
        je   nt_done
        cmp  bl, byte ptr [esi + 0x24]
        jne  nt_done
        cmp  byte ptr [esi + 0x25], 0
        jne  nt_done
        mov  eax, esi
        call convert
    nt_done:
        pop  esi
        pop  ebx
        ret

    ; convert(eax = site): [ebp-1] x, [ebp-2] y, [ebp-3] level, [ebp-4] terrain
    convert:
        push ebp
        mov  ebp, esp
        sub  esp, 0x10
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, dword ptr [esi + 4]
        mov  al, byte ptr [edi + 0x10]
        mov  byte ptr [ebp - 1], al
        mov  al, byte ptr [edi + 0x11]
        mov  byte ptr [ebp - 2], al
        mov  al, byte ptr [edi + 0x12]
        mov  byte ptr [ebp - 3], al
        mov  al, byte ptr [edi + 0x14]
        mov  byte ptr [ebp - 4], al
        movsx eax, byte ptr [ebp - 1]
        movsx edx, byte ptr [ebp - 2]
        movsx ecx, byte ptr [ebp - 3]
        call dirok
        test al, al
        je   cv_out
        mov  eax, edi
        call {GETARMYHS:#x}
        test eax, eax
        je   cv_place
        mov  ebx, eax
        mov  eax, dword ptr [ebx + 0x1c]
        mov  dl, byte ptr [ebp - 4]
        mov  cl, 5
        call {ARMY_VALIDTERR:#x}
        test al, al
        jne  cv_place
        movsx eax, byte ptr [ebp - 3]
        push eax
        push {PLACE_FLAGS}
        mov  dl, byte ptr [ebp - 1]
        mov  cl, byte ptr [ebp - 2]
        mov  eax, ebx
        call {PLACEEX:#x}
        test al, al
        je   cv_out
    cv_place:
        mov  eax, esi
        call post_event
        mov  eax, esi
        mov  dl, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx - 4]
        call get_anc
        movsx eax, byte ptr [ebp - 3]
        push eax
        movsx eax, byte ptr [ebp - 4]
        push eax
        push 5
        mov  dl, byte ptr [ebp - 1]
        mov  cl, byte ptr [ebp - 2]
        mov  eax, dword ptr [ebx + {{MAP}}]
        call {PLACETERRAIN:#x}
    cv_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret

    ; post_event(eax = site): "<name> built", as TStructure.BuildingDone posts it
    post_event:
        push ebp
        mov  ebp, esp
        sub  esp, 0x18
        push ebx
        push esi
        push edi
        mov  esi, eax
        xor  eax, eax
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], eax
        mov  dword ptr [ebp - 0xc], eax
        mov  dword ptr [ebp - 0x10], eax
        call get_anc
        xor  ecx, ecx
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{EV_CELL}}]
        call {EV_CREATE:#x}
        mov  edi, eax
        mov  al, byte ptr [esi + 0x24]
        mov  byte ptr [edi + 0x10], al
        lea  edx, [ebp - 8]
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        mov  eax, dword ptr [ebp - 8]
        mov  dword ptr [ebp - 0x18], eax
        mov  byte ptr [ebp - 0x14], 0xb
        lea  edx, [ebp - 0xc]
        lea  eax, [ebx + {{RS_BUILT}}]
        call {LOADRES:#x}
        mov  eax, dword ptr [ebp - 0xc]
        lea  edx, [ebp - 0x10]
        call {TRANSL:#x}
        lea  eax, [ebp - 4]
        push eax
        lea  edx, [ebp - 0x18]
        xor  ecx, ecx
        mov  eax, dword ptr [ebp - 0x10]
        call {FORMAT:#x}
        mov  edx, dword ptr [ebp - 4]
        lea  eax, [edi + 0x18]
        call {LSTRASG:#x}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x7c]
        push eax
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        push eax
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        mov  edx, eax
        mov  eax, edi
        pop  ecx
        call {EV_SETLOC:#x}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        push eax
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x7c]
        push eax
        push 0
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        mov  ecx, eax
        mov  dl, byte ptr [esi + 0x24]
        mov  eax, edi
        call {EV_DISTRIB:#x}
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        lea  eax, [ebp - 0x10]
        mov  edx, 4
        call {LSTRARRCLR:#x}
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret

    ; dirok(eax = x, edx = y, ecx = level) -> al: land at both ends of one axis (HN 1-4, 2-5, 3-6)
    dirok:
        push ebp
        mov  ebp, esp
        sub  esp, 0x10
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], edx
        call get_anc
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax + 0x10]
        mov  edx, ecx
        call {GETMAPLEVEL:#x}
        mov  esi, eax
        xor  edi, edi
    dk_lp:
        lea  eax, [edi + 1]
        call dk_land
        test al, al
        je   dk_nx
        lea  eax, [edi + 4]
        call dk_land
        test al, al
        jne  dk_yes
    dk_nx:
        inc  edi
        cmp  edi, 3
        jl   dk_lp
        xor  eax, eax
        jmp  dk_out
    dk_yes:
        mov  eax, 1
    dk_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    dk_land:
        lea  edx, [ebp - 0xc]
        push edx
        lea  edx, [ebp - 0x10]
        push edx
        mov  ecx, eax
        mov  edx, dword ptr [ebp - 8]
        mov  eax, dword ptr [ebp - 4]
        call {CENTERHN:#x}
        mov  eax, dword ptr [ebp - 0xc]
        test eax, eax
        jl   dk_lno
        cmp  eax, dword ptr [esi + 0xc]
        jge  dk_lno
        mov  ecx, dword ptr [ebp - 0x10]
        test ecx, ecx
        jl   dk_lno
        cmp  ecx, dword ptr [esi + 0x10]
        jge  dk_lno
        mov  edx, eax
        mov  eax, esi
        call {LVL_GETFIELD:#x}
        mov  al, byte ptr [eax + 0x14]
        call {LAND:#x}
        ret
    dk_lno:
        xor  eax, eax
        ret

    ; ---------- E_NM: GetName(eax = self, edx = &result) ----------
    e_nm:
        push eax
        call is_site
        test al, al
        pop  eax
        je   nm_orig
        push ebx
        push esi
        mov  esi, edx
        push 0
        call get_anc
        mov  edx, esp
        lea  eax, [ebx + {{RS_BRIDGE}}]
        call {LOADRES:#x}
        mov  eax, dword ptr [esp]
        mov  edx, esi
        call {TRANSL:#x}
        mov  eax, esp
        call {LSTRCLR:#x}
        pop  eax
        pop  esi
        pop  ebx
        ret
    nm_orig:
        jmp  {ORIG_NAME:#x}

    ; ---------- E_DS: GetDescription(eax = self) -> TStrings ----------
    e_ds:
        push eax
        call is_site
        test al, al
        pop  eax
        je   ds_orig
        push ebx
        call get_anc
        mov  eax, dword ptr [ebx + {{DESC_SL}}]
        test eax, eax
        jne  ds_out
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{TSL}}]
        call {TOBJCREATE:#x}
        mov  dword ptr [ebx + {{DESC_SL}}], eax
        lea  edx, [ebx + {{DESC_LIT}}]
        call {SL_ADD:#x}
        mov  eax, dword ptr [ebx + {{DESC_SL}}]
    ds_out:
        pop  ebx
        ret
    ds_orig:
        jmp  {ORIG_DESC:#x}

    ; ---------- E_TP / E_MD / E_BB: the panel strips (eax = self) -> image ----------
    e_tp:
        xor  edx, edx
        call border
        test edx, edx
        je   {ORIG_TOP:#x}
        mov  eax, edx
        ret
    e_md:
        mov  edx, 1
        call border
        test edx, edx
        je   {ORIG_MID:#x}
        mov  eax, edx
        ret
    e_bb:
        mov  edx, 2
        call border
        test edx, edx
        je   {ORIG_BOT:#x}
        mov  eax, edx
        ret
    ; border(eax = self, edx = part 0..2) -> edx = BORDER.ILB image or 0; eax kept
    border:
        push eax
        push ebx
        push esi
        mov  esi, edx
        mov  ebx, eax
        call is_site
        test al, al
        je   bo_no
        mov  ecx, dword ptr [ebx + 4]
        movzx ecx, byte ptr [ecx + 0x12]
        mov  eax, {SURFACE_LEVELS:#x}
        cmp  ecx, 31
        ja   bo_ug
        bt   eax, ecx
        jb   bo_id
    bo_ug:
        add  esi, 3
    bo_id:
        add  esi, {ID0}
        mov  eax, dword ptr [ebx + 8]
        mov  eax, dword ptr [eax + 0x24]
        test eax, eax
        je   bo_no
        mov  edx, 0x20
        call {GETSEQ:#x}
        test eax, eax
        je   bo_no
        mov  eax, dword ptr [eax + 0x10]
        test eax, eax
        je   bo_no
        mov  edx, esi
        call {GETSAFE:#x}
        mov  edx, eax
        jmp  bo_out
    bo_no:
        xor  edx, edx
    bo_out:
        pop  esi
        pop  ebx
        pop  eax
        ret

    ; ---------- the control: ID, GetInfo, ValidateLocation ----------
    e_id:
        mov  eax, {CTRL_ID}
        ret

    ; GetInfo(eax = self, edx = unit, ecx = &name; [ebp+8] = &days, [ebp+0xc] = &cost)
    e_gi:
        push ebp
        mov  ebp, esp
        sub  esp, 0x18
        push ebx
        push esi
        mov  esi, ecx
        xor  eax, eax
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], eax
        mov  dword ptr [ebp - 0xc], eax
        mov  dword ptr [ebp - 0x10], eax
        call get_anc
        lea  edx, [ebp - 4]
        lea  eax, [ebx + {{RS_BRIDGE}}]
        call {LOADRES:#x}
        mov  eax, dword ptr [ebp - 4]
        lea  edx, [ebp - 8]
        call {TRANSL:#x}
        mov  eax, dword ptr [ebp - 8]
        mov  dword ptr [ebp - 0x18], eax
        mov  byte ptr [ebp - 0x14], 0xb
        lea  edx, [ebp - 4]
        lea  eax, [ebx + {{RS_BUILDX}}]
        call {LOADRES:#x}
        mov  eax, dword ptr [ebp - 4]
        lea  edx, [ebp - 0xc]
        call {TRANSL:#x}
        lea  eax, [ebp - 0x10]
        push eax
        lea  edx, [ebp - 0x18]
        xor  ecx, ecx
        mov  eax, dword ptr [ebp - 0xc]
        call {FORMAT:#x}
        mov  edx, dword ptr [ebp - 0x10]
        mov  eax, esi
        call {LSTRASG:#x}
        mov  eax, dword ptr [ebp + 0xc]
        mov  dword ptr [eax], {COST}
        mov  eax, dword ptr [ebp + 8]
        mov  dword ptr [eax], {DAYS}
        lea  eax, [ebp - 0x10]
        mov  edx, 4
        call {LSTRARRCLR:#x}
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret  8

    ; ValidateLocation(eax = self, edx = unit, ecx = &err) -> al
    ; [ebp-4] &err, [ebp-5] x, [ebp-6] y, [ebp-7] level, [ebp-0xc] a string
    e_vl:
        push ebp
        mov  ebp, esp
        sub  esp, 0x10
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], ecx
        mov  esi, edx
        lea  eax, [ebp - 7]
        push eax
        lea  ecx, [ebp - 6]
        lea  edx, [ebp - 5]
        mov  eax, esi
        call {GETLOC:#x}
        call get_anc
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax + 0x10]
        movsx edx, byte ptr [ebp - 7]
        call {GETMAPLEVEL:#x}
        movsx edx, byte ptr [ebp - 5]
        movsx ecx, byte ptr [ebp - 6]
        call {LVL_GETFIELD:#x}
        mov  edi, eax
        mov  al, byte ptr [edi + 0x14]
        call {LAND:#x}
        test al, al
        jne  vl_fail
        movzx eax, byte ptr [edi + 0x15]
        cmp  eax, 5
        ja   vl_ov
        mov  edx, {BAD_OVERLAYS:#x}
        bt   edx, eax
        jb   vl_fail
    vl_ov:
        mov  edx, dword ptr [ebx + {{STRUCT}}]
        mov  eax, edi
        call {FINDNTHS:#x}
        test eax, eax
        jne  vl_fail
        mov  eax, edi
        call {FIELD_OWNER:#x}
        cmp  al, 0xff
        je   vl_own
        cmp  al, byte ptr [esi + 0x24]
        jne  vl_fail
    vl_own:
        movsx eax, byte ptr [ebp - 5]
        movsx edx, byte ptr [ebp - 6]
        movsx ecx, byte ptr [ebp - 7]
        call dirok
        test al, al
        je   vl_fail
        mov  eax, 1
        jmp  vl_out
    vl_fail:
        xor  eax, eax
        mov  dword ptr [ebp - 0xc], eax
        lea  edx, [ebp - 0xc]
        lea  eax, [ebx + {{RS_CANT}}]
        call {LOADRES:#x}
        mov  eax, dword ptr [ebp - 0xc]
        mov  edx, dword ptr [ebp - 4]
        call {TRANSL:#x}
        lea  eax, [ebp - 0xc]
        call {LSTRCLR:#x}
        xor  eax, eax
    vl_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """
    fields = {"CLONE_SRC": TOWERCTL_VMT - 0x40, "CLONE": CLONE, "GVMT": GVMT,
              "SLOT_GI": GVMT + 0x4C, "SLOT_CAN": GVMT + 0x50, "SLOT_ID": GVMT + 0x58,
              "SLOT_VL": GVMT + 0x5C, "SCC_CAN": SCC_CAN,
              "E_GI": ENTRY["gi"], "E_ID": ENTRY["id"], "E_VL": ENTRY["vl"],
              "FLAG": FLAG, "DESC_SL": DESC_SL, "TSL": TSL_CELL, "DESC_LIT": ("TAIL", 8),
              "TTOWER": TTOWER_VMT, "MAP": MAPVAR, "STRUCT": STRUCT_CELL, "EV_CELL": EV_CELL,
              "RS_BRIDGE": RS_BRIDGE, "RS_BUILDX": RS_BUILDX, "RS_CANT": RS_CANT,
              "RS_BUILT": RS_BUILT}
    # keystone reads ";" as a statement separator: drop the comment lines before assembling
    src = "\n".join(l for l in src.splitlines() if not l.strip().startswith(";"))
    return pic(src, va, "ebx", fields, ansistr(DESC))


CAVES = [("cave_core", SLOT[0], build_core(SLOT[0]))]

call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
jmp_to = lambda src, dst: b"\xE9" + struct.pack("<i", dst - (src + 5))
pk = lambda v: struct.pack("<I", v)
HOOKS = [
    (H_REG, call_to(H_REG, RCC), call_to(H_REG, ENTRY["reg"])),
    (H_EXE, bytes.fromhex("8b30ff5668"), call_to(H_EXE, ENTRY["exe"])),
    (H_CPL, bytes.fromhex("558bec5156"), jmp_to(H_CPL, ENTRY["cpl"])),
    (H_PHX, bytes.fromhex("558bec5153"), jmp_to(H_PHX, ENTRY["phx"])),
    (H_SHW, bytes.fromhex("8b34b885f6"), call_to(H_SHW, ENTRY["shw"])),
    (H_SC, call_to(H_SC, SCI), call_to(H_SC, ENTRY["sc"])),
] + [(TTOWER_VMT + off, pk(VMT_VANILLA[n]), pk(ENTRY[n])) for n, off in VMT_SLOTS.items()]
INTERIOR = [(H_EXE, H_EXE + 5, 0x55761E40, 0x55762039),
            (H_CPL, H_CPL + 5, H_CPL, 0x5575ED0D),
            (H_PHX, H_PHX + 5, H_PHX, 0x5575EDE8),
            (H_SHW, H_SHW + 5, 0x557605DC, 0x5576072C)]
RELOC_OK = tuple(TTOWER_VMT + off for off in VMT_SLOTS.values())


def checks():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    _n, va, blob = CAVES[0]
    for i, name in enumerate(ENTRIES):
        assert blob[5 * i] == 0xE9, "entry %s is not a 5-byte jmp" % name
    code = blob[:blob.index(ansistr(DESC))].rstrip(b"\x90")
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va))
    assert sum(i.size for i in ins) == len(code), "the core does not disassemble cleanly"
    for i in ins:
        if i.mnemonic == "push" and i.op_str.startswith("0x"):
            v = int(i.op_str, 16)
            assert v < 0x80 or v == 0xFFFFFFFF, "%08X: push %s (imm8 sign trap)" % (i.address, i.op_str)
        assert i.mnemonic not in ("call", "jmp") or not i.op_str.startswith("dword ptr [0x"), \
            "%08X: absolute indirect branch" % i.address
    assert va + len(blob) <= SLOT[1]
    assert GVMT + 0x64 <= FLAG and DESC_SL + 4 <= BSS_END
    d = bytearray(open(P.TARGET, "rb").read())
    van = open(os.path.join(os.path.dirname(P.GAME), "AoWEPACK.dpl"), "rb").read()
    for va, vanilla, installed in HOOKS:            # this script's own hook bytes read as vanilla
        o = P.va2off(d, va)
        if bytes(d[o:o + len(installed)]) == installed:
            d[o:o + len(vanilla)] = vanilla
    at = lambda b, v, n: bytes(b[P.va2off(b, v):P.va2off(b, v) + n])
    u = lambda b, v: struct.unpack_from("<I", b, P.va2off(b, v))[0]
    land = bytes.fromhex("0fb6c03c0f770cba416e00000fa3c20f93c0c3b001c3")
    if at(d, LAND, len(land)) != land:
        sys.exit("ABORT: AoWE.Land is not build_bridge_skychasm.py's bitmask {0,6,9,10,11,13,14}")
    # the tower control's VMT: 25 slots, then its class name
    if at(d, TOWERCTL_VMT + 0x64, 26) != b"\x19TTowerConstructionControl" or \
            u(d, TOWERCTL_VMT - 0x40) != TOWERCTL_VMT:
        sys.exit("ABORT: TTowerConstructionControl's VMT is not where the copy expects it")
    if at(d, TOWERCTL_VMT - 0x40, 0xA4) != at(van, TOWERCTL_VMT - 0x40, 0xA4):
        sys.exit("ABORT: TTowerConstructionControl's VMT is not vanilla")
    # code the caves rely on, vanilla in the live module
    for lo, n, what in ((0x55761E40, 0x1F9, "TConstructStructureTE.Execute"),
                        (0x5575F33C, 0x22, "TStructure.NewTurn"),
                        (0x5575EFD8, 0x2F, "TStructure.ExecuteBuild"),
                        (0x5575E6A0, 0x6A, "TStructure.GetTerrainTypeImage"),
                        (0x557605DC, 0x150, "TStructureResource.Show"),
                        (0x5575F010, 0x16D, "TStructure.BuildingDone"),
                        (PLACETERRAIN, 0x110, "TAoWHSMap.PlaceTerrain"),
                        (PLACEEX, 0x140, "TArmyHS.PlaceEx"),
                        (ARMY_VALIDTERR, 0x60, "TArmy.ValidTerrain"),
                        (0x557C39B0, 0x50, "Tower.RegisterTower")):
        if at(d, lo, n) != at(van, lo, n):
            sys.exit("ABORT: %s (%08X) differs from vanilla" % (what, lo))


if __name__ == "__main__":
    if os.environ.get("AOW_GAME_DIR"):          # a scratch copy: leave every running game alone
        P.kill_aow = lambda: print("  (scratch target: no running game is stopped)")
    print("  core %08X, %d of %d B; BSS %08X-%08X" % (SLOT[0], len(CAVES[0][2]), SLOT[1] - SLOT[0],
                                                     CLONE, BSS_END - 1))
    checks()
    run("build_bridge_construct", HOOKS, CAVES, SLOT, INTERIOR, reloc_ok=RELOC_OK)
