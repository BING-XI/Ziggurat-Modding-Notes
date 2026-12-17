#!/usr/bin/env python
r"""
build_essence_shift.py -- Essence Shift (spell 138, Cosmos tier 4), a world-map spell that turns one of
the caster's own mana nodes into the elemental node of the caster's main sphere.  AoWEPACK.dpl.
Ported from AoWx (Inioch, spell 231, 1.37.420); the design is the owner's (2026-11-21, rulings in
05-spells-added.md, "Cosmos: Essence Shift -- agreed design"): 100 mana, research 250, nodes only (no
altars), the caster's own nodes, every map level, never cast by the AI, only where the node's mana
income would rise, and the hex turned to water or dirt when the new node needs it.  Data: build_essence_shift_pfs.py (Spells.pfs record 148).

THE SPELL -- a TLevelTerrain INSTANCE (classref cell 0x5579D2B8, Create 0x5579F1D0), registered at
  0x557A24F4 (Smoke Cloud's `call RegisterSpell` in RegisterGlobalTargetSpells, the last direct one,
  replayed first).  Name "Essence Shift", id 138, mana 100, research 250 (the Wizard's Tower price;
  tier research grants Cosmos IV whole), upkeep 0, sphere 0 (Cosmos), tier 4, [+0x39] = 0 (no
  surface-only caster test in TGlobalTargetSpell.CanActivate).  build_surtrs_chasm.py's TLevelTerrain
  caves send id 138 here: cave_vt and cave_vts to ENTRY["vt"], cave_rad to the one-hex cursor,
  cave_exec to ENTRY["exec"].

THE TARGET (r_node; eax = field, edx = player index -> eax = the node or 0, edx = the sphere mask):
  - an object in the field's HS list ([field+8], count byte [field+0xD]) anchored on this hex
    ([obj+4] = field) is a node -- a big node's art overhangs its neighbours' lists, anchored
    elsewhere: TPowerNode (ClassID 0x2019A) or one of the six elemental nodes (TProductionPlace
    children, ClassIDs 0x20371 Life .. 0x204B3 Water, spheres 1-6).
    TRandomNode (an editor placeholder) is not a node here;
  - owned by the player ([node+0x30]), not under construction ([node+0x24] = 0xFF), not razed (+0x150);
  - the spheres 1-6 with the most picks on the player's leader (TLeader.GetSpherePicks, the count
    TProductionPlace.GetPower reads), minus the node's own sphere, is not empty;
  - with an army on the hex (TAoWMapField.GetArmyHS), the spheres that would change its terrain
    (THE TERRAIN, below) are left out: Water on a land hex, any other sphere on a water hex;
  - the gain rule: 6 + 6 x (top pick count), an elemental node's power for its owner (live slope in
    TProductionPlace.GetPower, asserted by checks()), exceeds the node's own GetPower (+0x1F8):
    12 for a Power node, 6 + 6 x picks for an elemental one.  A node of a top sphere never gains.
  The cursor and the click use the casting player in [spell+0x38] (TGlobalTargetSpell.Activate); the
  cast re-tests with the event's player, byte [te+0x18], so every peer decides the same.
  vt (entry from cave_vt / cave_vts, eax = spell, edx = field): r_node with [spell+0x38], then returns
  straight to the CALLER of TLevelTerrain.ValidTargetMapF / ValidTargetSelectionMapF (`add esp,4 /
  pop esi / pop ebx / ret`, the hosts' own epilogue): their tests (no structure, no army, no water)
  would refuse every node.  cave_vts has already run the base (explored) test.
  clk (TLevelTerrain VMT +0xAC ValidTargetSelection, was TGlobalTargetSpell's always-true
  0x5579E4DC): OnTargetSelectionChange asks only this slot before TargetSelected creates the event,
  so without it a click on any hex in range spent the mana.  CLK_IDS -- Essence Shift 138 and,
  since 2026-11-21 (the owner's "Yes, fix it"; edited by the Ziggurat new spells session with this
  script's session's agreement), Surtr's Chasm 83, Awaken Volcano 85, Imbue Altar 93 and Imbue
  Spring 94: the selection's hex ([sel+0x39] x, [sel+0x3A] y, [sel+0x3B] level) through the
  spell's own +0xB0 (the cursor's test: for 83/85/93/94 build_surtrs_chasm.py's cave_vts, i.e. the
  explored test, then the chasm test / VOLC_VT / IMB_VT, then Level Terrain's own tests), so a
  click on a hex the cursor marks red casts nothing.  Every other id, vanilla Level Terrain 18
  included, goes to 0x5579E4DC unchanged.  CLK_IDS is read from build_surtrs_chasm.py's SPELL_ID,
  VOLC_ID, IMB_IDS and ESS_ID at build time, so a spell added to its dispatch joins the gate.

THE CAST (exec, eax = the TLevelTerrainTE, inside TLevelTerrainTE.Process after PlayDefaultEffects,
  before CastingDone charges the mana):
  - r_node on the event's hex with the event's player; no node: nothing happens.
  - the new sphere: the mask's only sphere, or one of them by TAoWHSMap.Random(map, n).
  - the resource: in the set's list ([[AoWHSSet]+0x24]+8) the resource of that node class (ClassID
    + 1) with the old node's editor group ([res+0x10]: 21 surface art, 23 cave art), else any.
  - ELEMENTAL -> ELEMENTAL, in place (r_inplace).  The six classes are one layout (instance 0x4C,
    parent TProductionPlace; checks() asserts it) and differ only in ClassID and GetMagicSphere:
    TProductionPlace.Create builds the production control and the power source whatever the sphere
    (it branches only on sphere 8), and the power source asks the node's own GetPower live.  So:
    Deactivate (+0xE4, unregisters from the owner under the old class), DestroyShadow, RemoveFromMap
    (+0xB0), the VMT and SetResource (+0x110) swapped, the terrain (below; refused: the old class and
    resource come back), the pad (below), ILTer.TILTerrainMO.PlaceHX (connects the new footprint and
    recomputes the terrain type and image; failing that, off the map and back to the old class),
    Activate (+0xE0, re-registers, re-creates the shadow), refresh (below).  Same object: no stale
    pointer anywhere, no owner change, no capture event.
  - POWER -> ELEMENTAL (r_replace; TPowerNode is 0x44 and another branch, so a new object).  The new
    node is the resource's CreateResourceUser (+0x5C) with the old owner byte written before it is
    activated (as a map load does) and the old node's seen-by list swapped in ([+0x34]).  The old node
    is retired as TStructure.Destroy would, without the free: DestroyShadow, MainRemove (+0xB8:
    Unselect, Deactivate, Remove), SetOwner(nil) (so the field no longer holds it and it is not
    saved), owner 0xFF, and once the new node stands, TAoWHSMap.StructureDestroyed.  Its memory is
    kept: vanilla never frees a structure in play, and Inioch's third version, which did, hung the
    game.  Then the terrain (below), and the new node is placed as TStructure.PlaceHX +
    TMapObject.MainPlace place one, minus CanPlace (it would refuse the hex for the army guarding it):
    first its pad (below), then the node by ILTer.TILTerrainMO.PlaceHX and Activate.  If the terrain or
    the placement fails, the old node goes back and the new one is freed (never activated).
  - THE TERRAIN (r_toggle; owner 2026-11-21, "toggle the terrain to water or dirt as needed"): Water
    node art exists for terrains 0, 6, 10, 13 and 14, the other six for land (1-5 and 12; Fire also
    11), measured in the running game.  If the new art does not fit the hex (TILTerrainMO.
    ValidTerrainType), the hex becomes Water 0 (surface and Firmament) or underground Water 0x0A (cave
    levels) for a Water node, else Dirt 0x0C, through the map's ChangeTerrain (+0xD0) as Surtr's Chasm
    changes a hex; a road there is freed first when it turns to water.  Refused unless the hex then
    holds that terrain and the art fits.
  - pad: Fire and Earth node art stands on a pad ([res+0x44] = 1, pad type [res+0x46] = 1); Power,
    Life, Death, Air and Water art has none (measured in the running game).  The hex's TPad child
    is made to match the new resource: created from the pad control's resource ([[AoWHSSet]+0x58]
    +0xC list), placed by its own PlaceHX (+0x118) and activated, without CanPlace; or freed by the
    field's DestroyChildren(0x20106), TStructure.Destroy's own call.
  - refresh, on the node that ends up on the hex: TStructure.FogChanged, which clears +0x2C (the in-fog
    flag TStructure.Create sets; while it is set Show draws no owner's flag), and the minimap icons over
    the footprint (TAbstractAoWHSMap.ScannerIconsChangedRad), the two steps of
    TPlayerStructure.SetPlayer an owner change would have run.
  - the static scene is invalidated ([map+0x30] = 1).
  Power is read live (TPlayerMagicControl sums the power sources' GetPower), so the owner's income
  follows the new sphere on the next read.

RNG: P1 SYNCED DRAW, host TLevelTerrainTE.Process (a token event; build_surtrs_chasm.py's cave_exec
  draws there too): TAoWHSMap.Random(map, n) at RNG_SITE 0x558A6877 for a tie of top spheres, only
  when n > 1.  The terrain change's ChangeTerrain reseeds RandSeed from the synced generator itself,
  as for Surtr's Chasm.  The gate (r_node, n) reads replicated state only, so every peer draws the
  same count.  Not the AoWx way:
  Inioch wrapped the draw in SynchroniseBegin/End, which 12-re-toolchain.md section 4.10 rules out.

HOOKS
    reg   0x557A24F4  call RegisterSpell -> call ENTRY["reg"]
    clk   0x5579D3A4  TLevelTerrain VMT +0xAC: 0x5579E4DC -> ENTRY["clk"] (.reloc kept)
Entries (pinned): VT +0, EXEC +5, REG +10, CLK +15.  build_surtrs_chasm.py jumps to VT and EXEC.
Slot 0x558A6000-0x558A6FFF, exclusive.  PIC (call/pop anchors; in-image calls rel32).  Surgical --undo.
The registration runs at package init: proved only by launching the exe.

Launch-proved 2026-11-21 in a hidden game copy (AoWEPACK loaded rebased at 0x00810000): spell 138
registered as built; casts through TLevelTerrain.TargetSelected: Power -> Death (tie draw), Power ->
Water (land to water), Water -> Earth (water to dirt, pad created), Death -> Earth and Earth -> Water in
place (pad added, removed); power income followed each new sphere; a guarded node shifted without a
terrain change and refused one that needed it; a save and reload kept every node, terrain and pad with
no retired node coming back; AoWzEd opened a map.  Unproven: the cast from the spellbook by clicks.

Couplings
  * build_surtrs_chasm.py dispatches id 138 to ENTRY["vt"] / ENTRY["exec"]; either script can be
    undone alone (without this one spell 138 is not registered, so the dispatch is never taken).
  * TProductionPlace.GetPower's live slope (6 per pick + 6, build_powerleech.py / build_shipyard_income.py)
    is the gain rule's model: checks() refuses to apply if those bytes change; re-read this then.
  * build_powerleech.py: its node test (slot +0x1F8 = TPowerNode.GetPower) matches Power nodes only,
    so a shifted Power node stops being leechable.

    python build_scripts/build_essence_shift.py            dry run + state
    python build_scripts/build_essence_shift.py --apply
    python build_scripts/build_essence_shift.py --undo
    python build_scripts/build_essence_shift.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

if os.environ.get("AOW_GAME_DIR"):          # a scratch copy: never stop the owner's running game
    P.kill_aow = lambda: None

SPELL_ID, SPELL_NAME = 138, "Essence Shift"


def _chasm_ids():
    """The TLevelTerrain ids build_surtrs_chasm.py dispatches (its own, Volcano's, Imbue's, ours)."""
    import re
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_surtrs_chasm.py")).read()
    one = lambda n: int(re.search(r"^%s\b[^=]*= *(\d+)" % n, src, re.M).group(1))
    imb = re.search(r"^IMB_IDS[^=]*= *\((\d+), *(\d+)\)", src, re.M)
    ess = int(re.search(r"^ESS_ID[^=]*= *(\d+)", src, re.M).group(1))
    assert ess == SPELL_ID, "build_surtrs_chasm.py's ESS_ID is not 138"
    ids = (one("SPELL_ID"), one("VOLC_ID"), int(imb.group(1)), int(imb.group(2)), ess)
    assert ids == (83, 85, 93, 94, 138), "build_surtrs_chasm.py's dispatch ids changed: %s" % (ids,)
    return ids


CLK_IDS = _chasm_ids()                              # the click gate (r_clk)
MANA, RESEARCH, UPKEEP, SPHERE, TIER = 100, 250, 0, 0, 4
SLOT = (0x558A6000, 0x558A7000)
ENTRIES = ("vt", "exec", "reg", "clk")
ENTRY = {n: SLOT[0] + 5 * i for i, n in enumerate(ENTRIES)}

AOWHSMAP, AOWHSSET = 0x558FA040, 0x558FA044
LT_CELL, LT_CREATE = 0x5579D2B8, 0x5579F1D0
REGISTER_SPELL, LSTRASG = 0x55779B40, 0x55701150
REG_SITE = 0x557A24F4
CLK_SLOT, CLK_VAN = 0x5579D3A4, 0x5579E4DC       # TLevelTerrain VMT 0x5579D2F8 + 0xAC
VTMF, VTSMF = 0x5579F274, 0x5579F2C8             # the two hosts vt returns out of
VTMF_HEAD = bytes.fromhex("5356 8bda 8bf0 8bd3 8bc6 e8")
VTSMF_HEAD = bytes.fromhex("5356 8bf2 8bd8 8bd6 8bc3 e8")
GETMAPLEVEL, LEVEL_GETFIELD = 0x557020EC, 0x557020DC
FIND_NT_HS, STRUCT_CELL = 0x55702004, 0x55713BD8
GETPLAYERS, GETSPHEREPICKS = 0x557544D0, 0x5578B17C
MAP_RANDOM, STRUCT_DESTROYED, TOBJ_FREE = 0x5577827C, 0x557763C8, 0x557010B8
FOGCHANGED, SCANNER_RAD, HNTORAD = 0x5575EA6C, 0x55772704, 0x5570267C
PAD_CID = 0x20106                                   # Pad.TPad.ClassID; TStructure.Destroy frees a pad by it
GETARMYHS, FINDOWNEDHS, ROAD_IAT = 0x55771EB0, 0x55701FFC, 0x558FC0F0
WATER, CAVE_WATER, DIRT, FIRMAMENT, SPH_WATER = 0, 0x0A, 0x0C, 3, 6
WATER_ART = (1 << 0) | (1 << 6) | (1 << 10) | (1 << 13) | (1 << 14)   # terrains Water node art exists for
ILT_PLACEHX, ILT_VALIDTT = 0x55703584, 0x5570352C   # import thunks into HSEPack's ILTer.TILTerrainMO
PP_GETPOWER, PP_SLOPE_VA = 0x557BE468, 0x557BE4CC
PP_SLOPE_LIVE = bytes.fromhex("9090 6bc006 83c006")  # zero-pick je nop-ed; picks*6 + 6
SLOPE, BASE = 6, 6
POWER_CID, POWER_VMT, PP_VMT = 0x2019A, 0x557CFFE4, 0x557BD68C
NODE_CID = {1: 0x20371, 2: 0x204AE, 3: 0x204CE, 4: 0x2094E, 5: 0x203DE, 6: 0x204B3}
NODE_VMT = {1: 0x557C046C, 2: 0x557BFFA4, 3: 0x557BFAE0, 4: 0x557C0DF4, 5: 0x557BF624, 6: 0x557C092C}
RNG_SITE = 0x558A6877                             # the one P1 draw (call TAoWHSMap.Random), in r_exec
A = {}


def r_field(va):
    """eax = x, edx = y, ecx = level -> eax = the field or 0 (bounds checked against the map
    container: +0xC width, +0x10 height, +0x14 levels).  Preserves ebx/esi/edi/ebp."""
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        mov  ebp, ecx
        {{ANC}}
        mov  eax, dword ptr [ebx + {{MAP}}]
        test eax, eax
        je   f_no
        mov  eax, dword ptr [eax + 0x10]
        test eax, eax
        je   f_no
        test ebp, ebp
        jl   f_no
        cmp  ebp, dword ptr [eax + 0x14]
        jge  f_no
        test esi, esi
        jl   f_no
        cmp  esi, dword ptr [eax + 0xc]
        jge  f_no
        test edi, edi
        jl   f_no
        cmp  edi, dword ptr [eax + 0x10]
        jge  f_no
        mov  edx, ebp
        call {GETMAPLEVEL:#x}
        test eax, eax
        je   f_no
        mov  edx, esi
        mov  ecx, edi
        call {LEVEL_GETFIELD:#x}
        jmp  f_out
    f_no:
        xor  eax, eax
    f_out:
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"MAP": AOWHSMAP})


def r_node(va):
    """eax = field, edx = player -> eax = the node or 0, edx = the sphere mask (bits 1-6).
    Frame (ebp): +1..+6 picks per sphere, +8 node, +0xC own sphere (0 = Power), +0x10 top count,
    +0x14 sphere counter / mask, +0x18 player, +0x1C field (+0xC is the list index while
    searching).  esi node, edi list index then leader, ebx anchor."""
    cls = "\n".join(f"""
        mov  edi, {s}
        cmp  eax, {cid:#x}
        je   n_cls""" for s, cid in NODE_CID.items())
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        sub  esp, 0x20
        mov  ebp, esp
        mov  dword ptr [ebp + 0x1c], eax
        mov  dword ptr [ebp + 0x18], edx
        test eax, eax
        je   n_no
        {{ANC}}
        xor  edi, edi
    n_find:
        mov  ecx, dword ptr [ebp + 0x1c]
        movzx edx, byte ptr [ecx + 0xd]
        cmp  edi, edx
        jge  n_no
        mov  eax, dword ptr [ecx + 8]
        mov  esi, dword ptr [eax + edi*4]
        inc  edi
        test esi, esi
        je   n_find
        cmp  dword ptr [esi + 4], ecx
        jne  n_find
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x24]
        mov  dword ptr [ebp + 0xc], edi
        xor  edi, edi
        cmp  eax, {POWER_CID:#x}
        je   n_cls
        {cls}
        mov  edi, dword ptr [ebp + 0xc]
        jmp  n_find
    n_cls:
        mov  dword ptr [ebp + 0xc], edi
        movzx eax, byte ptr [esi + 0x30]
        movzx edx, byte ptr [ebp + 0x18]
        cmp  eax, edx
        jne  n_no
        cmp  byte ptr [esi + 0x24], 0xff
        jne  n_no
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x150]
        test al, al
        jne  n_no
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax + 0x140]
        movsx edx, byte ptr [ebp + 0x18]
        call {GETPLAYERS:#x}
        test eax, eax
        je   n_no
        mov  edi, dword ptr [eax + 0xd4]
        test edi, edi
        je   n_no
        mov  dword ptr [ebp + 0x10], 0
        mov  dword ptr [ebp + 0x14], 1
    n_pk:
        mov  edx, dword ptr [ebp + 0x14]
        mov  eax, edi
        call {GETSPHEREPICKS:#x}
        movzx eax, al
        mov  ecx, dword ptr [ebp + 0x14]
        mov  byte ptr [ebp + ecx], al
        cmp  eax, dword ptr [ebp + 0x10]
        jbe  n_pk2
        mov  dword ptr [ebp + 0x10], eax
    n_pk2:
        inc  dword ptr [ebp + 0x14]
        cmp  dword ptr [ebp + 0x14], 7
        jb   n_pk
        xor  edx, edx
        mov  ecx, 1
    n_mk:
        movzx eax, byte ptr [ebp + ecx]
        cmp  eax, dword ptr [ebp + 0x10]
        jne  n_mk2
        bts  edx, ecx
    n_mk2:
        inc  ecx
        cmp  ecx, 7
        jb   n_mk
        mov  ecx, dword ptr [ebp + 0xc]
        test ecx, ecx
        je   n_mk3
        btr  edx, ecx
    n_mk3:
        test edx, edx
        je   n_no
        mov  dword ptr [ebp + 0x14], edx
        mov  eax, dword ptr [ebp + 0x1c]
        call {GETARMYHS:#x}
        test eax, eax
        je   n_gain
        mov  edx, dword ptr [ebp + 0x14]
        mov  eax, dword ptr [ebp + 0x1c]
        movzx ecx, byte ptr [eax + 0x14]
        cmp  ecx, 15
        ja   n_land
        mov  eax, {WATER_ART:#x}
        bt   eax, ecx
        jae  n_land
        and  edx, {1 << SPH_WATER:#x}
        jmp  n_army
    n_land:
        and  edx, {0xFFFFFFFF ^ (1 << SPH_WATER):#x}
    n_army:
        test edx, edx
        je   n_no
        mov  dword ptr [ebp + 0x14], edx
    n_gain:
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x1f8]
        mov  ecx, dword ptr [ebp + 0x10]
        imul ecx, ecx, {SLOPE}
        add  ecx, {BASE}
        cmp  ecx, eax
        jle  n_no
        mov  eax, esi
        mov  edx, dword ptr [ebp + 0x14]
        jmp  n_out
    n_no:
        xor  eax, eax
        xor  edx, edx
    n_out:
        add  esp, 0x20
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"MAP": AOWHSMAP})


def r_vt(va):
    """Entered by jump from build_surtrs_chasm.py's cave_vt / cave_vts with the host's frame on the
    stack ([esp] = the return into ValidTargetMapF / ValidTargetSelectionMapF, then its pushed esi,
    ebx): eax = spell, edx = field.  Answers the host's caller directly."""
    return asm(f"""
        mov  ecx, edx
        movsx edx, byte ptr [eax + 0x38]
        mov  eax, ecx
        call {A['node']:#x}
        test eax, eax
        setne al
        movzx eax, al
        add  esp, 4
        pop  esi
        pop  ebx
        ret
    """, va)


def r_clk(va):
    """TLevelTerrain VMT +0xAC: eax = spell, edx = the target selection control -> al."""
    ids = "\n".join(f"        cmp  ecx, {i}\n        je   c_ours" for i in CLK_IDS)
    return asm(f"""
        mov  ecx, dword ptr [eax + 0x10]
{ids}
        jmp  {CLK_VAN:#x}
    c_ours:
        push ebx
        push esi
        mov  ebx, eax
        mov  esi, edx
        movsx eax, byte ptr [esi + 0x39]
        movsx edx, byte ptr [esi + 0x3a]
        movsx ecx, byte ptr [esi + 0x3b]
        call {A['field']:#x}
        test eax, eax
        je   c_no
        mov  edx, eax
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xb0]
        jmp  c_out
    c_no:
        xor  eax, eax
    c_out:
        pop  esi
        pop  ebx
        ret
    """, va)


def r_vmt(va):
    """eax = sphere 1-6 -> eax = that elemental node class's VMT (runtime), or 0."""
    arms = "\n".join(f"""
        lea  edx, [ecx + {{V{s}}}]
        cmp  eax, {s}
        je   m_out""" for s in NODE_VMT)
    return pic(f"""
        push ecx
        {{ANC}}
        {arms}
        xor  edx, edx
    m_out:
        mov  eax, edx
        pop  ecx
        ret
    """, va, "ecx", {f"V{s}": v for s, v in NODE_VMT.items()})


def r_res(va):
    """eax = sphere 1-6, edx = the old resource's editor group -> eax = the node resource of that
    sphere in the set's list, the same group first, else any; 0 if none."""
    arms = "\n".join(f"""
        mov  edi, {NODE_CID[s] + 1:#x}
        cmp  eax, {s}
        je   r_c""" for s in NODE_CID)
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        mov  ebp, edx
        {arms}
        xor  eax, eax
        jmp  r_out
    r_c:
        {{ANC}}
        mov  eax, dword ptr [ebx + {{SET}}]
        mov  eax, dword ptr [eax + 0x24]
        mov  esi, dword ptr [eax + 8]
        xor  ebx, ebx
    r_pass:
        xor  ecx, ecx
    r_lp:
        cmp  ecx, dword ptr [esi + 8]
        jge  r_npass
        mov  eax, dword ptr [esi + 4]
        mov  eax, dword ptr [eax + ecx*4]
        inc  ecx
        test eax, eax
        je   r_lp
        push ecx
        push eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x24]
        cmp  eax, edi
        pop  eax
        pop  ecx
        jne  r_lp
        test ebx, ebx
        jne  r_out
        movzx edx, byte ptr [eax + 0x10]
        cmp  edx, ebp
        jne  r_lp
        jmp  r_out
    r_npass:
        inc  ebx
        cmp  ebx, 2
        jb   r_pass
        xor  eax, eax
    r_out:
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"SET": AOWHSSET})


def r_refresh(va):
    """eax = the node: TStructure.FogChanged (clears +0x2C, the in-fog flag TStructure.Create sets,
    so the owner's flag is drawn) and the minimap icons over its footprint, as
    TPlayerStructure.SetPlayer does them."""
    return pic(f"""
        push ebx
        push esi
        mov  ebx, eax
        {{ANC}}
        mov  eax, ebx
        call {FOGCHANGED:#x}
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x7c]
        movsx eax, al
        push eax
        mov  eax, dword ptr [ebx + 8]
        mov  eax, dword ptr [eax + 0x28]
        mov  eax, dword ptr [eax + 4]
        call {HNTORAD:#x}
        push eax
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        movsx eax, al
        push eax
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx edx, al
        mov  eax, dword ptr [esi + {{MAP}}]
        pop  ecx
        call {SCANNER_RAD:#x}
        pop  esi
        pop  ebx
        ret
    """, va, "esi", {"MAP": AOWHSMAP})


def r_pad(va):
    """eax = the node's resource, edx = its field -> eax = a pad it got, or 0.  Makes the hex's pad
    match the resource, as TStructure.PlaceHX (pad placed) and TStructure.Destroy (field +0x74
    DestroyChildren(TPad)) do: [res+0x44] set and no TPad child -> the pad control's resource for
    [res+0x46], CreateResourceUser, the pad's own PlaceHX (+0x118) and Activate, no CanPlace;
    [res+0x44] clear and a TPad child -> DestroyChildren.  Frame (ebp): +0 the pad found, +4 child
    index, +8 child, +0xC the new pad.  esi resource, edi field, ebx anchor."""
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        sub  esp, 0x10
        mov  ebp, esp
        mov  esi, eax
        mov  edi, edx
        {{ANC}}
        xor  eax, eax
        mov  dword ptr [ebp], eax
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        mov  dword ptr [ebp + 4], eax
    d_lp:
        dec  dword ptr [ebp + 4]
        js   d_done
        mov  edx, dword ptr [ebp + 4]
        mov  eax, edi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x4c]
        test eax, eax
        je   d_lp
        mov  dword ptr [ebp + 8], eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x24]
        cmp  eax, {PAD_CID:#x}
        jne  d_lp
        mov  eax, dword ptr [ebp + 8]
        mov  dword ptr [ebp], eax
    d_done:
        cmp  byte ptr [esi + 0x44], 0
        jne  d_want
        cmp  dword ptr [ebp], 0
        je   d_none
        mov  edx, {PAD_CID:#x}
        mov  eax, edi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x74]
    d_none:
        xor  eax, eax
        jmp  d_out
    d_want:
        cmp  dword ptr [ebp], 0
        jne  d_none
        movzx edx, byte ptr [esi + 0x46]
        mov  eax, dword ptr [ebx + {{SET}}]
        mov  eax, dword ptr [eax + 0x58]
        mov  ecx, dword ptr [eax + 0xc]
        cmp  edx, dword ptr [ecx + 8]
        jge  d_none
        mov  eax, dword ptr [ecx + 4]
        mov  eax, dword ptr [eax + edx*4]
        test eax, eax
        je   d_none
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x5c]
        test eax, eax
        je   d_none
        mov  dword ptr [ebp + 0xc], eax
        push esi
        movsx ecx, byte ptr [edi + 0x11]
        push ecx
        movsx ecx, byte ptr [edi + 0x12]
        push ecx
        movsx ecx, byte ptr [edi + 0x10]
        mov  edx, dword ptr [ebx + {{MAP}}]
        mov  edx, dword ptr [edx + 0x10]
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0x118]
        pop  esi
        test al, al
        je   d_none
        mov  eax, dword ptr [ebp + 0xc]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xe0]
        mov  eax, dword ptr [ebp + 0xc]
    d_out:
        add  esp, 0x10
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"MAP": AOWHSMAP, "SET": AOWHSSET})


def r_toggle(va):
    """eax = the node (new class and resource, off the map), edx = its field, ecx = the new sphere
    -> al = the art fits the hex.  If it does not, the hex's terrain is changed (owner 2026-11-21,
    "toggle the terrain to water or dirt as needed"): to Water (Water 0 on the surface and the
    Firmament, underground Water 0x0A on the cave levels) for a Water node, else to Dirt 0x0C; a road
    there is freed first when the hex turns to water, as Surtr's Chasm frees one; the change is the
    map's ChangeTerrain (+0xD0), which an army that cannot stand on the result vetoes.  al = 1 only if
    the hex then holds that terrain and the art fits it.  Frame (ebp): +0 sphere, +4 target, +8 field."""
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        sub  esp, 0xc
        mov  ebp, esp
        mov  esi, eax
        mov  edi, edx
        mov  dword ptr [ebp], ecx
        mov  dword ptr [ebp + 8], edx
        {{ANC}}
        movsx edx, byte ptr [edi + 0x14]
        mov  eax, esi
        call {ILT_VALIDTT:#x}
        test al, al
        jne  t_ok
        mov  eax, {DIRT}
        cmp  dword ptr [ebp], {SPH_WATER}
        jne  t_have
        mov  eax, {WATER}
        movzx ecx, byte ptr [edi + 0x12]
        test ecx, ecx
        je   t_have
        cmp  ecx, {FIRMAMENT}
        je   t_have
        mov  eax, {CAVE_WATER}
    t_have:
        mov  dword ptr [ebp + 4], eax
        cmp  dword ptr [ebp], {SPH_WATER}
        jne  t_change
        mov  cl, byte ptr [edi + 0x15]
        sub  cl, 4
        cmp  cl, 2
        jae  t_change
        mov  eax, edi
        mov  edx, dword ptr [ebx + {{ROAD}}]
        call {FINDOWNEDHS:#x}
        test eax, eax
        je   t_change
        mov  dl, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx - 4]
    t_change:
        movsx eax, byte ptr [edi + 0x11]
        push eax
        movsx eax, byte ptr [edi + 0x12]
        push eax
        push 0
        push dword ptr [ebp + 4]
        movsx ecx, byte ptr [edi + 0x10]
        xor  edx, edx
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  edi, dword ptr [eax]
        call dword ptr [edi + 0xd0]
        mov  edi, dword ptr [ebp + 8]
        movzx edx, byte ptr [edi + 0x14]
        cmp  edx, dword ptr [ebp + 4]
        jne  t_no
        mov  eax, esi
        call {ILT_VALIDTT:#x}
        test al, al
        jne  t_ok
    t_no:
        xor  eax, eax
        jmp  t_out
    t_ok:
        mov  eax, 1
    t_out:
        add  esp, 0xc
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"MAP": AOWHSMAP, "ROAD": ROAD_IAT})


def r_inplace(va):
    """eax = elemental node, edx = new sphere, ecx = new resource.  Frame (ebp): +0 sphere,
    +4 resource, +8 old resource, +0xC was active, +0x10 field, +0x14 x, +0x18 y, +0x1C level.
    esi node, edi old VMT, ebx anchor."""
    place = """
        push dword ptr [ebp + 0x18]
        push dword ptr [ebp + 0x1c]
        mov  ecx, dword ptr [ebp + 0x14]
        mov  edx, dword ptr [ebx + {MAP}]
        mov  edx, dword ptr [edx + 0x10]
        mov  eax, esi
        call %s""" % ("%#x" % ILT_PLACEHX)
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        sub  esp, 0x20
        mov  ebp, esp
        mov  esi, eax
        mov  dword ptr [ebp], edx
        mov  dword ptr [ebp + 4], ecx
        {{ANC}}
        mov  edi, dword ptr [esi]
        mov  eax, dword ptr [esi + 8]
        mov  dword ptr [ebp + 8], eax
        mov  eax, dword ptr [esi + 4]
        mov  dword ptr [ebp + 0x10], eax
        movsx ecx, byte ptr [eax + 0x10]
        mov  dword ptr [ebp + 0x14], ecx
        movsx ecx, byte ptr [eax + 0x11]
        mov  dword ptr [ebp + 0x18], ecx
        movsx ecx, byte ptr [eax + 0x12]
        mov  dword ptr [ebp + 0x1c], ecx
        xor  eax, eax
        test byte ptr [esi + 0xc], 0x20
        setne al
        mov  dword ptr [ebp + 0xc], eax
        je   i_n1
        mov  eax, esi
        call dword ptr [edi + 0xe4]
    i_n1:
        cmp  dword ptr [esi + 0x28], 0
        je   i_n2
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x194]
    i_n2:
        mov  eax, esi
        call dword ptr [edi + 0xb0]
        mov  eax, dword ptr [ebp]
        call {A['vmt']:#x}
        test eax, eax
        je   i_back
        mov  dword ptr [esi], eax
        mov  edx, dword ptr [ebp + 4]
        mov  eax, esi
        mov  ecx, dword ptr [esi]
        call dword ptr [ecx + 0x110]
        mov  ecx, dword ptr [ebp]
        mov  edx, dword ptr [ebp + 0x10]
        mov  eax, esi
        call {A['toggle']:#x}
        test al, al
        je   i_back
        mov  eax, dword ptr [esi + 8]
        mov  edx, dword ptr [ebp + 0x10]
        call {A['pad']:#x}
        {place}
        test al, al
        jne  i_act
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xb0]
    i_back:
        mov  dword ptr [esi], edi
        mov  edx, dword ptr [ebp + 8]
        mov  eax, esi
        call dword ptr [edi + 0x110]
        mov  eax, dword ptr [esi + 8]
        mov  edx, dword ptr [ebp + 0x10]
        call {A['pad']:#x}
        {place}
    i_act:
        cmp  dword ptr [ebp + 0xc], 0
        je   i_out
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xe0]
        mov  eax, esi
        call {A['refresh']:#x}
    i_out:
        add  esp, 0x20
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"MAP": AOWHSMAP})


def r_replace(va):
    """eax = Power node, edx = new sphere, ecx = new resource.  Frame (ebp): +0 owner, +4 x, +8 y,
    +0xC level, +0x10 field, +0x14 sphere.  esi old node, edi new node, ebx anchor."""
    place = lambda obj: f"""
        push dword ptr [ebp + 8]
        push dword ptr [ebp + 0xc]
        mov  ecx, dword ptr [ebp + 4]
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  edx, dword ptr [eax + 0x10]
        mov  eax, {obj}
        call {ILT_PLACEHX:#x}"""
    swap = """
        mov  eax, dword ptr [esi + 0x34]
        mov  edx, dword ptr [edi + 0x34]
        mov  dword ptr [edi + 0x34], eax
        mov  dword ptr [esi + 0x34], edx"""
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        sub  esp, 0x18
        mov  ebp, esp
        mov  esi, eax
        mov  dword ptr [ebp + 0x14], edx
        {{ANC}}
        mov  eax, ecx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x5c]
        test eax, eax
        je   p_out
        mov  edi, eax
        movzx eax, byte ptr [esi + 0x30]
        mov  dword ptr [ebp], eax
        mov  byte ptr [edi + 0x30], al
        {swap}
        mov  eax, dword ptr [esi + 4]
        mov  dword ptr [ebp + 0x10], eax
        movsx ecx, byte ptr [eax + 0x10]
        mov  dword ptr [ebp + 4], ecx
        movsx ecx, byte ptr [eax + 0x11]
        mov  dword ptr [ebp + 8], ecx
        movsx ecx, byte ptr [eax + 0x12]
        mov  dword ptr [ebp + 0xc], ecx
        cmp  dword ptr [esi + 0x28], 0
        je   p_n1
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x194]
    p_n1:
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xb8]
        xor  edx, edx
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 8]
        mov  byte ptr [esi + 0x30], 0xff
        mov  ecx, dword ptr [ebp + 0x14]
        mov  edx, dword ptr [ebp + 0x10]
        mov  eax, edi
        call {A['toggle']:#x}
        test al, al
        je   p_back
        mov  eax, dword ptr [edi + 8]
        mov  edx, dword ptr [ebp + 0x10]
        call {A['pad']:#x}
        {place("edi")}
        test al, al
        je   p_fail
        mov  eax, dword ptr [ebx + {{MAP}}]
        test byte ptr [eax + 0x3c], 8
        jne  p_n2
        mov  edx, esi
        call {STRUCT_DESTROYED:#x}
    p_n2:
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xe0]
        mov  eax, edi
        call {A['refresh']:#x}
        jmp  p_out
    p_fail:
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xc4]
        xor  edx, edx
        mov  eax, edi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 8]
    p_back:
        {swap}
        mov  eax, dword ptr [ebp]
        mov  byte ptr [esi + 0x30], al
        mov  eax, dword ptr [esi + 8]
        mov  edx, dword ptr [ebp + 0x10]
        call {A['pad']:#x}
        {place("esi")}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xe0]
        mov  eax, esi
        call {A['refresh']:#x}
        mov  eax, edi
        call {TOBJ_FREE:#x}
    p_out:
        add  esp, 0x18
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"MAP": AOWHSMAP})


def r_exec(va):
    """eax = the TLevelTerrainTE (x +0x20, y +0x21, level +0x22, player +0x18).  Frame (ebp):
    +0 mask, +4 sphere.  esi event, edi node, ebx anchor."""
    return pic(f"""
        push ebp
        push ebx
        push esi
        push edi
        sub  esp, 0x10
        mov  ebp, esp
        mov  esi, eax
        {{ANC}}
        movsx eax, byte ptr [esi + 0x20]
        movsx edx, byte ptr [esi + 0x21]
        movsx ecx, byte ptr [esi + 0x22]
        call {A['field']:#x}
        movsx edx, byte ptr [esi + 0x18]
        call {A['node']:#x}
        test eax, eax
        je   x_out
        mov  edi, eax
        mov  dword ptr [ebp], edx
        xor  ecx, ecx
        mov  eax, edx
    x_pc:
        test eax, eax
        je   x_pcd
        lea  edx, [eax - 1]
        and  eax, edx
        inc  ecx
        jmp  x_pc
    x_pcd:
        xor  eax, eax
        cmp  ecx, 1
        jbe  x_pick
        mov  edx, ecx
        mov  eax, dword ptr [ebx + {{MAP}}]
        call {MAP_RANDOM:#x}
    x_pick:
        mov  edx, dword ptr [ebp]
        mov  ecx, 1
    x_pk:
        bt   edx, ecx
        jae  x_pkn
        test eax, eax
        je   x_pkd
        dec  eax
    x_pkn:
        inc  ecx
        cmp  ecx, 7
        jb   x_pk
        jmp  x_out
    x_pkd:
        mov  dword ptr [ebp + 4], ecx
        mov  eax, ecx
        mov  edx, dword ptr [edi + 8]
        movzx edx, byte ptr [edx + 0x10]
        call {A['res']:#x}
        test eax, eax
        je   x_out
        push eax
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x24]
        pop  ecx
        cmp  eax, {POWER_CID:#x}
        je   x_power
        mov  eax, edi
        mov  edx, dword ptr [ebp + 4]
        call {A['inplace']:#x}
        jmp  x_done
    x_power:
        mov  eax, edi
        mov  edx, dword ptr [ebp + 4]
        call {A['replace']:#x}
    x_done:
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  byte ptr [eax + 0x30], 1
    x_out:
        add  esp, 0x10
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret
    """, va, "ebx", {"MAP": AOWHSMAP})


def r_reg(va):
    """Smoke Cloud's `call RegisterSpell` (ebx = the spell control): replayed, then spell 138."""
    return pic(f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [esi + {{CELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {LT_CREATE:#x}
        mov  edi, eax
        lea  eax, [edi + 8]
        lea  edx, [esi + {{NAME}}]
        call {LSTRASG:#x}
        mov  dword ptr [edi + 0x10], {SPELL_ID}
        mov  dword ptr [edi + 0x14], {MANA}
        mov  dword ptr [edi + 0x18], {RESEARCH}
        mov  dword ptr [edi + 0x1c], {UPKEEP}
        mov  byte ptr [edi + 0x20], {SPHERE}
        mov  byte ptr [edi + 0x21], {TIER}
        mov  byte ptr [edi + 0x39], 0
        mov  edx, edi
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """, va, "esi", {"CELL": LT_CELL, "NAME": ("TAIL", 8)}, ansistr(SPELL_NAME))


BUILDERS = [("field", r_field), ("node", r_node), ("vmt", r_vmt), ("res", r_res),
            ("refresh", r_refresh), ("pad", r_pad), ("toggle", r_toggle), ("inplace", r_inplace), ("replace", r_replace), ("vt", r_vt), ("clk", r_clk),
            ("exec", r_exec), ("reg", r_reg)]


def layout():
    base = (SLOT[0] + 5 * len(ENTRIES) + 15) & ~15
    for n, _b in BUILDERS:
        A.setdefault(n, base)
    for _ in range(3):
        va, blobs = base, []
        for n, b in BUILDERS:
            A[n] = va
            blob = b(va)
            blobs.append(("r_" + n, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    jt = b"".join(b"\xE9" + struct.pack("<i", A[n] - (ENTRY[n] + 5)) for n in ENTRIES)
    return [("entries", SLOT[0], jt)] + blobs


def checks(d):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    name = lambda vmt: rb(u(vmt - 0x20) + 1, d[P.va2off(d, u(vmt - 0x20))]).decode("latin1")
    vmt = u(LT_CELL)
    if name(vmt) != "TLevelTerrain" or vmt + 0xAC != CLK_SLOT:
        sys.exit("ABORT: %08X no longer holds TLevelTerrain at the expected VMT" % LT_CELL)
    if name(u(STRUCT_CELL)) != "TStructure":
        sys.exit("ABORT: %08X no longer holds TStructure" % STRUCT_CELL)
    if rb(REG_SITE - 4, 4) != bytes.fromhex("8bd08bc3"):
        sys.exit("ABORT: Smoke Cloud's registration site moved")
    if rb(VTMF, len(VTMF_HEAD)) != VTMF_HEAD or rb(VTSMF, len(VTSMF_HEAD)) != VTSMF_HEAD:
        sys.exit("ABORT: the prologue vt returns through has changed (push ebx / push esi / call)")
    if rb(PP_SLOPE_VA, len(PP_SLOPE_LIVE)) != PP_SLOPE_LIVE:
        sys.exit("ABORT: TProductionPlace.GetPower's slope is no longer picks*6+6; re-read the gain rule")
    # the six elemental node classes: one layout, parent TProductionPlace, the ClassIDs above
    for s, v in NODE_VMT.items():
        cid_fn = u(v + 0x24)
        if rb(cid_fn, 5) != b"\xB8" + struct.pack("<I", NODE_CID[s]):
            sys.exit("ABORT: VMT %08X's ClassID is not %#x" % (v, NODE_CID[s]))
        if u(v - 0x1C) != 0x4C or u(u(v - 0x18)) != PP_VMT:
            sys.exit("ABORT: VMT %08X is no longer a 0x4C TProductionPlace child" % v)
        if u(v + 0x1F8) != PP_GETPOWER:
            sys.exit("ABORT: VMT %08X's GetPower is not TProductionPlace's" % v)
        for off in (0xE0, 0xE4, 0x110, 0x12C, 0x150, 0x194, 0xB8, 0xC4, 0x08):
            if u(v + off) != u(NODE_VMT[1] + off):
                sys.exit("ABORT: elemental node VMTs differ at +%#x" % off)
    if rb(u(POWER_VMT + 0x24), 5) != b"\xB8" + struct.pack("<I", POWER_CID):
        sys.exit("ABORT: TPowerNode's ClassID moved")
    if u(CLK_SLOT) not in (CLK_VAN, ENTRY["clk"]):
        sys.exit("ABORT: TLevelTerrain's +0xAC slot holds %08X, not ours or vanilla" % u(CLK_SLOT))
    _e, secs = P.sections(d)
    for _vs, sva, rs, ra in secs:            # nobody else creates spell 138
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48) and d[i + 2] == 0x10 \
                    and struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    lit = ansistr(SPELL_NAME)
    for n, va, blob in layout()[1:]:
        code = blob[:blob.index(lit)] if lit in blob else blob
        code = code.rstrip(b"\x90\x00")
        ins = list(md.disasm(code, va))
        assert sum(i.size for i in ins) == len(code), "%s does not disassemble cleanly" % n
        for i in ins:
            if i.mnemonic == "push" and i.op_str.startswith("0x"):
                v = int(i.op_str, 16)
                assert v < 0x80 or v == 0xFFFFFFFF, "%08X: push %s (imm8 sign trap)" % (i.address, i.op_str)
            for tok in i.op_str.replace("[", " ").replace("]", " ").replace(",", " ").split():
                if tok.startswith("0x") and 0x55700000 <= int(tok, 16) < 0x55A00000 \
                        and i.mnemonic not in ("call", "jmp") and not i.mnemonic.startswith("j"):
                    sys.exit("ABORT: %08X %s %s -- an absolute image address in a PIC cave"
                             % (i.address, i.mnemonic, i.op_str))
    draws = [i.address for _n, va, blob in layout()[1:] for i in md.disasm(blob, va)
             if i.mnemonic == "call" and i.op_str == "%#x" % MAP_RANDOM]
    assert len(draws) == 1 and A["exec"] <= draws[0] < A["reg"], "expected one P1 draw, in r_exec"
    assert draws[0] == RNG_SITE, "the P1 draw moved to %08X: update RNG_SITE (rng_audit attributes by it)" % draws[0]
    print("  P1 draw: call TAoWHSMap.Random at %08X (r_exec)" % draws[0])


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    rel = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
    hooks = [(REG_SITE, rel(REG_SITE, REGISTER_SPELL), rel(REG_SITE, ENTRY["reg"])),
             (CLK_SLOT, struct.pack("<I", CLK_VAN), struct.pack("<I", ENTRY["clk"]))]
    print("  routines: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_essence_shift -- Essence Shift (AoWEPACK)", hooks, blobs, SLOT,
        [(REG_SITE, REG_SITE + 5, 0x557A23A4, 0x557A24FE)], reloc_ok=(CLK_SLOT,))


if __name__ == "__main__":
    main()
