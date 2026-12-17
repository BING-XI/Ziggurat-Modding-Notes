#!/usr/bin/env python
r"""
build_group_move_tc.py -- tactical group move: plan the units one after another, front first, and
cluster the rest around the clicked hex.  AoWTCPCK.dpl.

THE PROBLEM (owner, 2026-09-24)
-------------------------------
Box-select several units in tactical combat and click a hex: every unit is planned as if its
group-mates stand still.  Three units sent down a one-hex corridor detour, because "the guy in
front is blocking me", although he is in the selection and moving.

VANILLA (TCombatUnitSelectionControl; RE from Inioch's share8 `aowx-group-move-repath.md`, every
site byte-checked vanilla in ours on 2026-09-24)
    * Preview, `ExecuteMoveSelection 0x41E408`: clears all paths, bubble-sorts the selection by hex
      distance to the mouse hex (TList.Exchange, 0x41E50A-0x41E61C), paths unit 0 to the mouse hex,
      then gives every other unit the SAME OFFSET from the target that it had from unit 0
      (dHXtoHN 0x4022B4 + CenterHNtoHX 0x4022AC) -- the group's shape copied onto the target.  A
      column survives a straight corridor and lands in the walls at a bend.
    * `CalculateMovePath 0x41D678` (selection VMT+8; eax=ctl edx=index ecx=x, push y, push level,
      ret 8) drops temporary TMovementHS markers for every OTHER unit that has a path: flag 0 on its
      destination, flag 1 on its origin.  Only CanMoveOn (VMT+0xD0, may I END here) honours them; the
      transit test CanMoveOver (VMT+0xD4) ignores them, so nobody can walk THROUGH a hex a
      group-mate is leaving, and anyone may walk through a hex another has reserved.
    * `TTacticalCombatUnitHS.CanMoveOn` own-hex branch writes cost 0 on a group-mate's origin
      (0x42083A), which bends reconstructed paths through those hexes (vanilla bug).
    * Click, `MoveUnits 0x41E280` -> `SetupMultiTCUnitMove 0x40F788`: bubble-sorts by path length
      (0x40F81C) and executes the FROZEN preview paths one after another (TMultiMoveTE, index 0 first).

THIS SCRIPT (owner rulings 2026-09-24: plan sequentially front-first; queue behind the leader;
"stop where blocked" on execution; memory aow1-group-move-design)
    CORE (preview and click run the same plan):
      1. order: repeatedly the unit with the FEWEST unordered group-mates on a shortest line from its
         origin to the target T (d(o,oj)+d(oj,T)==d(o,T)), ties by d(o,T) -- the front of the column
         first (Inioch's v3 rule, keyed on T);
      2. clear every path, then plan in that order, so the vanilla markers see exactly the units that
         will already have moved (origin free, destination taken) and the ones still standing;
      3. destination: T is the clicked (mouse) hex.  The first unit that can reach T takes it (the
         leader).  Every other unit, and a first unit that cannot take T,
         CLUSTERS around T (v2, 2026-10-15): the candidates are the hexes within QR (3) of T inside
         the map ([level+0xC] x [level+0x10], level 0), tried nearest-to-T first and, within a
         ring, nearest to the unit's own hex.  A candidate is skipped when it is already taken,
         still occupied by a unit yet to move, or holds a unit that is not in the selection (so a
         move never becomes an attack).  If none works, vanilla's shape-copy slot; else it stays.
         v1 walked back along the previous mover's route instead, which lined the group up in a
         column behind the leader (owner's report 2026-10-15: "destinations fall into a line
         instead of clustering near the originally targeted destination");
      4. reach (c_reach, its own cave since v3): a unit that cannot reach its hex this round is
         re-planned to the farthest hex it can reach (inline copy of `TMovepath.MovePointsToPos
         0x557638D8`, using [ms+0x14]), so the ones behind queue behind where it really stops.  A
         unit that will not move at all stays instead (v3, below);
      5. click only: the selection list is physically reordered to the plan order (TList.Exchange on
         [wrapper+8]) and the vanilla sort at 0x40F81C is skipped, so execution follows the plan.
      Units that vanilla's own preview test says cannot move ([[ms+0x10]+0x1C] VMT+0x64,
      TCombatUnit.GetLocked) stay put, and since v3 so do units that cannot take a step.
    PASS-THROUGH (Inioch's design, re-caved): TTacticalCombatUnitHS VMT+0xD4 -> a unit hex is
      passable when a flag-1 marker (a group-mate leaving) sits on it at hn 0, else vanilla
      (tail-jump to the original thunk 0x402A94); TMovementHS VMT+0xD4 -> a flag-0 marker (someone's
      reserved destination) blocks transit on its own hex (hn 0), anything else passes.
    ORIGIN COST: hook 0x42083A stores the hex's real terrain cost ([mc + terrain*16 + overlay +
      0x31], the part branch's formula at 0x420B0C) instead of 0, with vanilla's bounds (terrain
      0..15, overlay -1..14; outside them it keeps vanilla's 0).

⚠ build_tactical_los.py (2026-10-25) holds TTacticalCombatUnitHS VMT +0xD4 with its canover, which
chains to cave_unit through its T_PREV (0x441078).  Since v3 this script recognises that slot as
CHAINED (canover's stub in 0x441000-0x443FFF and T_PREV = cave_unit): --apply then re-tunes the
caves in place and leaves the slot alone; --undo refuses.  To remove this script, undo
build_tactical_los.py first, then this; re-apply this first, then build_tactical_los.py.  Every
cave has a fixed address (LAYOUT), so cave_unit never moves under T_PREV.
Markers exist only inside the local player's group-move planning, so AI pathing is unaffected.
Paths are fixed before the tokens are built and travel inside them: multiplayer-safe.  No roll.
More than 64 units, or no reachable target: vanilla.

SITES (all vanilla on 2026-09-24)
    0x41E7F7  preview: `jmp 0x41EDD9` (end of the shape-copy loop) -> stub_preview
    0x41E2B0  click:   `call 0x40F788` rel32 retargeted -> stub_click (tail-jumps 0x40F788)
    0x40F81C  SetupMultiTCUnitMove sort: `7E 6B` -> `EB 6B`
    0x412DDC  TTacticalCombatUnitHS VMT+0xD4: 0x402A94 -> cave_unit   (.reloc entry kept)
    0x431214  TMovementHS VMT+0xD4: 0x401B5C -> cave_marker            (.reloc entry kept)
    0x42083A  `mov eax,[ebp-0xC] / xor edx,edx / mov [eax],edx` -> jmp cave_origin (+2 NOP)
    0x41E43A  confirm: `call 0x41E32C` rel32 retargeted -> c_confirm (v2, 2026-10-15)
    0x43122C  TMovementHS VMT+0xEC: v4 (2026-12-04) pointed it at cave_markumf; v5 restores the
              vanilla 0x401B44 (THexagonSprite.UpdateMapField; .reloc entry kept)
    Zone 0x439800-0x43A3FF (reserved to this script).  Caves are PIC (call/pop delta).  Fixed
    addresses (v3): core 0x439800 (1,657 B, may grow to 0x439ECF), stub_preview 0x439ED0,
    c_confirm 0x439EE0, stub_click 0x439F70, cave_unit 0x439F90, cave_marker 0x439FF0,
    cave_origin 0x43A010, c_reach 0x43A060 (182 B), c_calc 0x43A120 (v5; v4's cave_markumf
    sat there); free from c_calc's end to 0x43A3FF.
    BSS 0x46CA00 (dword G_T, v2): the target of the last group preview | 0x80000000; 0 = none.

THE CONFIRM TEST (v2, 2026-10-15; owner: "if any of them had a movement path that was somehow
invalid, it would prevent all of them from moving")
    A click on a group runs ExecuteMoveSelection 0x41E408; with [ctl+0xC] = -1 it executes the group
    (MoveUnits 0x41E280) only when the nested test 0x41E32C passes, and otherwise re-plans the
    preview.  Vanilla's test passes only when unit 0's path ends on the mouse hex AND EVERY selected
    unit has a non-empty path (0x41E3E6 `cmp [path+8],0 / setne`).  One unit with no route, so an
    empty path, turned every confirming click into another preview: nobody moved.  This planner
    empties the path of any unit that stays, and unit 0 (the preview's list order) need not be the
    unit on the target, so v1 inherited and widened the hole.
    c_confirm: when G_T is set it passes iff the mouse hex is G_T's hex and at least one unit has a
    path; with G_T = 0 it tail-jumps to vanilla's test.  The core writes G_T at the end of a preview
    (T | 0x80000000 when any unit got a path, else 0), clears it on a bail in preview mode, and
    clears it after a click (the plan is consumed).  T is the mouse hex in both modes (unit 0's
    path end only when GetXhx/GetYhx report none), so a unit 0 with no route to the target no
    longer cancels the plan, and a first unit that cannot take T joins the cluster search instead
    of vanilla's shape-copy slot.  A unit with an empty path is skipped downstream: the
    bounds-checked GetMoveLoc 0x5576399C returns the 0xFFFFFF sentinel for it, MovePointsToPos
    0x557638D8 returns 0, and SetupMultiTCUnitMove's `[ms+0x24] < count-1` test skips it.
    Not changed: TMultiMoveTE.Execute 0x5574A950 validates every token but keeps only token 0's
    answer (each result overwrites the last); TCombatMoveTE.Validate 0x4081EC fails only when no unit
    stands on the move's start hex, which a fresh plan never produces.

UNITS THAT CANNOT STEP (v3, 2026-11-29; owner: "Sometimes about 3 units will get left out and
end up not moving")
    A box selection keeps units with no movement left, or too little for the first hex of their
    route: RectangleSelectEvent 0x41D36C adds every unit of the seated player, and the plan left out
    only units that TCombatUnit.GetLocked (VMT+0x64) reports.  v2 planned such a unit like any
    other.  It took a destination, and from then on CalculateMovePath dropped a flag-1 "leaving"
    marker on its hex for every later unit, which cave_unit makes passable.  At execution it never
    moved: SetupMultiTCUnitMove 0x40F8D5 skips a move whose [ms+0x24] is count-1, and
    TCombatMoveTE.Setup 0x40819A refuses one.  So every later unit routed through its hex stopped
    behind it, at DefaultMove's next-hex test, or before its first step when
    build_tactical_los.py's stepchk saw the hex ahead.  The units routed through THOSE units' hexes
    stopped as well.  A later unit could also be given the stuck unit's hex as its destination;
    CalculateMovePositions then backed it off a hex.  Vanilla had no such chain, because there
    nobody walked through a group-mate's hex.
    The fix: c_reach answers whether the unit will move.  It answers no when [ms+0x14] <= 0, when
    MovePointsToPos stops at the start (count-1), or when the re-plan to the farthest reachable hex
    finds no route.  The core then runs k_stay for it: the path is emptied (no marker, no move) and
    its own hex is recorded as taken.  Later units then neither route through it nor end on it, and
    a stuck first unit leaves the clicked hex to the next one.  Units that can step are planned as
    in v2.  The group preview no longer draws a path for a unit that will not move.  No roll.

RESERVED DESTINATIONS BAR ROUTES (v5, 2026-12-07; owner, after v4: "Group movement orders are still
bugged in combat with some not moving")
    Watched in the owner's own PBEM battle (Broken Bow, eight Halfling units at 24-27 movement,
    read-only from /proc/<pid>/mem).  The executed plan sent two units to the clicked hex (25,31)
    and two each to (25,30) and (24,31); the last five of the eight routes crossed or ended on an
    earlier unit's destination.  Units 3 and 5 of the plan (full movement) stood still: when their
    turn came, an earlier unit already stood on their route, so build_tactical_los.py's stepchk
    stopped them before their first step.  The other three stopped where an earlier unit blocked
    the next hex.
    The duplicates came from c_reach: a unit's route ran across reserved hexes, its reach ended on
    one, and the re-plan to that hex was accepted.
    The cause dates from v1: "a reserved destination blocks transit" (cave_marker) never runs on an
    empty hex.  The pathfinder asks a hex's objects (TMapField.CanMoveOver: ProcessHexagon
    0x5574570A, CalculatePathEx 0x55746210) only when the hex's movement flag 0x2000 ([field+0x19]
    bit 0x20) is set, and a hex holding only a marker never gets it.  v4 pointed the marker's
    UpdateMapField (VMT+0xEC) at a cave that sets the bit.  That cave never runs: the engine
    recomputes a hex's flags (TAoWMapField.UpdateMapField 0x55771C88) only at map set-up and for
    multi-hex objects (TMultiHexMO.UpdateMapFields), and placing or freeing a marker
    (TSingleHS.PlaceHX -> TEObject.SetOwner -> TMapField.AddHS / RemoveHS) calls neither.  v4's
    hidden-copy check saw no crossing after its change by chance of the plan order, and the bit it
    read as "cleared again" had never been set.  v5 restores the VMT slot to vanilla.
    The fix: c_calc wraps every CalculateMovePath call of the planner (c_try in the core, r_try in
    c_reach; each `mov ebx,[eax] / call [ebx+8]` became `call c_calc`, same length).  Before the
    call it sets 0x2000 on the hex of every destination recorded so far (TKD[0..k-1]) that lacks
    it, tagging that TKD entry with 0x01000000; after the call it clears the bit on the tagged hexes
    and drops the tags.  Inside the call CalculateMovePath drops a flag-0 marker on each of those
    hexes (every earlier mover has a path), and the pathfinder now asks cave_marker, which bars it.
    A stayer's TKD entry is its own hex, which has the bit from its unit, so it is never tagged.
    Nothing outside the planner sees the bit.  A route can no longer cross a reserved hex, so a
    reach cut can no longer end on one either.  A later unit walled in by earlier units'
    destinations gets no route to that candidate and tries the next; with none left it stays.
    No roll.

USAGE
    python build_group_move_tc.py            verify / dry run (writes nothing)
    python build_group_move_tc.py --dis      also disassemble the caves
    python build_group_move_tc.py --apply    install (or rewrite the caves in place)
    python build_group_move_tc.py --undo     restore all eight sites and zero the zone
    On Linux --apply / --undo refuse while an AoW exe runs from anywhere but /tmp and stop nothing.
"""
import os, sys, struct, argparse, subprocess
from aowepack_patch import write_atomic

sys.dont_write_bytecode = True
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TARGET = os.path.join(GAME, "AoWTCPCK.dpl")
IMAGE_BASE = 0x400000

ZONE_LO, ZONE_HI = 0x439800, 0x43A400
MAXN = 64
G_COMBATMAP = 0x46C064
MARKER_VMT = 0x431140
GETMS, LIST_EXCHANGE = 0x40275C, 0x401534
XYL_GET, XYL_CLEAR, DHX = 0x401B1C, 0x401B0C, 0x4022A4
GETMAPLEVEL, GETFIELD = 0x401E64, 0x401E54    # HSEngine TMapContainer.GetMapLevel / TMapLevel.GetField
GETXHX, GETYHX = 0x402164, 0x40216C           # HSEngine THSMapMouse.GetXhx / GetYhx (-1 = none)
CONFIRM_VAN = 0x41E32C      # ExecuteMoveSelection's nested confirm test (vanilla)
G_T = 0x46CA00              # BSS: target of the last group preview | 0x80000000, 0 = none
SETUP_MULTI, PREVIEW_EXIT, CLICK_RET = 0x40F788, 0x41EDD9, 0x41E2B5
UNIT_THUNK, MARKER_THUNK = 0x402A94, 0x401B5C
MARKER_UMF_THUNK = 0x401B44  # TMovementHS VMT+0xEC: HSEngine THexagonSprite.UpdateMapField (a bare ret)
V4_MARKUMF = 0x43A120       # where v4 pointed that slot (cave_markumf); v5 restores the thunk
ORIGIN_RESUME = 0x420841
THUNKS = (GETMS, LIST_EXCHANGE, XYL_GET, XYL_CLEAR, DHX, GETMAPLEVEL, GETFIELD, GETXHX, GETYHX)
UNIT_HS_ID = 0x220104       # field VMT+0x80 class id of a unit's HS (UpdateMoveCursor 0x41F7AD)
L_W, L_H = 0x0C, 0x10       # TMapLevel width / height (CreateMapFieldList 0x556087EC)
QR = 3                      # cluster radius: candidates within QR hexes of the target
# v3: every cave sits at a fixed address.  build_tactical_los.py's canover chains to cave_unit
# through its T_PREV, so cave_unit must never move; the rest stay where v2 put them.
LAYOUT = (("core", 0x439800), ("stub_preview", 0x439ED0), ("c_confirm", 0x439EE0),
          ("stub_click", 0x439F70), ("cave_unit", 0x439F90), ("cave_marker", 0x439FF0),
          ("cave_origin", 0x43A010), ("c_reach", 0x43A060), ("c_calc", 0x43A120))
C_REACH = dict(LAYOUT)["c_reach"]
C_CALC = dict(LAYOUT)["c_calc"]
TAG = 0x01000000            # c_calc's mark on a TKD entry whose hex it gave the 0x2000 bit (v5)
TLOS_ZONE = (0x441000, 0x444000)    # build_tactical_los.py's zone (its canover stub sits there)
TLOS_TPREV = 0x441078               # its T_PREV: what VMT +0xD4 held before canover
CHAINED = "chained (build_tactical_los.py's canover -> cave_unit)"

H_PREVIEW, H_CLICK, H_SORT = 0x41E7F7, 0x41E2B0, 0x40F81C
H_CONFIRM = 0x41E43A        # `call 0x41E32C` (push ebp / call / pop ecx) -> c_confirm
SLOT_UNIT, SLOT_MARKER, H_ORIGIN = 0x412DDC, 0x431214, 0x42083A
SLOT_MUMF = 0x43122C        # TMovementHS VMT+0xEC UpdateMapField: hooked by v4, vanilla again in v5
SLOTS = (SLOT_UNIT, SLOT_MARKER, SLOT_MUMF)
# retired sites: {site: (vanilla, what an older version wrote)}; v5 writes vanilla there
RETIRED = {SLOT_MUMF: (struct.pack("<I", MARKER_UMF_THUNK), struct.pack("<I", V4_MARKUMF))}
ORIG_PREVIEW = bytes.fromhex("e9dd050000")
ORIG_CLICK = bytes.fromhex("e8d314ffff")
ORIG_CONFIRM = bytes.fromhex("e8edfeffff")
ORIG_SORT, NEW_SORT = bytes.fromhex("7e6b"), bytes.fromhex("eb6b")
ORIG_ORIGIN = bytes.fromhex("8b45f433d28910")

AOW_PROCS = ("AoW", "AoWz", "AoWCompat", "AoWzCompat", "AoWDevEd", "AoWzEd", "AoWEd", "AoWSetup")

# core frame (own ebp).  Locals -0x04..-0x8C; eight 64-dword arrays below -0x160.
FR = 0x960
ORIG, DESTV, ORDER, CUR, TK, TKD = "-0x260", "-0x360", "-0x460", "-0x560", "-0x660", "-0x760"
CK, CC = "-0x860", "-0x960"     # cluster candidates: sort key, packed hex
assert (2 * QR + 1) ** 2 <= MAXN, "the candidate box must fit the 64-entry arrays"


def core_src():
    return f"""
        push ebp
        mov ebp, esp
        sub esp, {FR:#x}
        push ebx
        push esi
        push edi
        mov esi, eax
        mov [ebp-0x1C], edx
        mov edi, [eax+8]
        call k_anchor
    k_anchor:
        pop ebx
        sub ebx, k_anchor
        mov [ebp-0x90], ebx
        mov eax, [ebx+{G_COMBATMAP:#x}]
        mov eax, [eax+0x88]
        mov [ebp-0x20], eax
        mov eax, [ebx+{G_COMBATMAP:#x}]
        mov eax, [eax+0x10]
        xor edx, edx
        call {GETMAPLEVEL:#x}
        mov [ebp-0x6C], eax
        test eax, eax
        je k_bail
        mov ecx, [eax+{L_W:#x}]
        mov [ebp-0x64], ecx
        mov ecx, [eax+{L_H:#x}]
        mov [ebp-0x68], ecx
        mov eax, edi
        mov edx, [eax]
        call dword ptr [edx+0x54]
        mov [ebp-4], eax
        cmp eax, 2
        jl k_bail
        cmp eax, {MAXN}
        jg k_bail
        mov dword ptr [ebp-0xC], 0
    k_fill:
        mov eax, [ebp-0xC]
        cmp eax, [ebp-4]
        jge k_fill_end
        mov [ebp+eax*4{CUR}], eax
        mov dword ptr [ebp+eax*4{TK}], 0
        call c_ms
        mov [ebp-0x48], eax
        call c_org
        mov edx, [ebp-0xC]
        mov [ebp+edx*4{ORIG}], eax
        mov dword ptr [ebp+edx*4{DESTV}], -1
        mov eax, [ebp-0x48]
        mov eax, [eax+8]
        cmp dword ptr [eax+8], 0
        jle k_fill_next
        xor edx, edx
        call {XYL_GET:#x}
        and eax, 0xFFFF
        mov edx, [ebp-0xC]
        mov [ebp+edx*4{DESTV}], eax
    k_fill_next:
        inc dword ptr [ebp-0xC]
        jmp k_fill
    k_fill_end:
        mov eax, [ebp-0x90]
        mov eax, [eax+{G_COMBATMAP:#x}]
        mov eax, [eax+0xC]
        call {GETXHX:#x}
        cmp eax, -1
        je k_t_prev
        mov [ebp-0x98], eax
        mov eax, [ebp-0x90]
        mov eax, [eax+{G_COMBATMAP:#x}]
        mov eax, [eax+0xC]
        call {GETYHX:#x}
        cmp eax, -1
        je k_t_prev
        shl eax, 8
        or eax, [ebp-0x98]
        and eax, 0xFFFF
        jmp k_t_set
    k_t_prev:
        mov eax, [ebp{DESTV}]
        cmp eax, -1
        je k_bail
    k_t_set:
        mov [ebp-0x2C], eax
        mov dword ptr [ebp-8], 0
    k_ord:
        mov eax, [ebp-8]
        cmp eax, [ebp-4]
        jge k_ord_end
        mov dword ptr [ebp-0x10], -1
        mov dword ptr [ebp-0x14], 0x7FFFFFFF
        mov dword ptr [ebp-0xC], 0
    k_cand:
        mov eax, [ebp-0xC]
        cmp eax, [ebp-4]
        jge k_cand_end
        cmp dword ptr [ebp+eax*4{TK}], 0
        jne k_cand_next
        mov eax, [ebp+eax*4{ORIG}]
        mov [ebp-0x3C], eax
        mov edx, [ebp-0x2C]
        call c_dist
        mov [ebp-0x34], eax
        mov dword ptr [ebp-0x38], 0
        mov dword ptr [ebp-0x18], 0
    k_way:
        mov eax, [ebp-0x18]
        cmp eax, [ebp-4]
        jge k_way_end
        cmp eax, [ebp-0xC]
        je k_way_next
        cmp dword ptr [ebp+eax*4{TK}], 0
        jne k_way_next
        mov eax, [ebp+eax*4{ORIG}]
        mov [ebp-0x48], eax
        mov edx, eax
        mov eax, [ebp-0x3C]
        call c_dist
        mov [ebp-0x4C], eax
        mov eax, [ebp-0x48]
        mov edx, [ebp-0x2C]
        call c_dist
        add eax, [ebp-0x4C]
        cmp eax, [ebp-0x34]
        jne k_way_next
        inc dword ptr [ebp-0x38]
    k_way_next:
        inc dword ptr [ebp-0x18]
        jmp k_way
    k_way_end:
        mov ecx, [ebp-0x34]
        cmp ecx, 0xFFF
        jbe k_d_ok
        mov ecx, 0xFFF
    k_d_ok:
        mov eax, [ebp-0x38]
        shl eax, 12
        or ecx, eax
        cmp ecx, [ebp-0x14]
        jge k_cand_next
        mov eax, [ebp-0xC]
        mov [ebp-0x10], eax
        mov [ebp-0x14], ecx
    k_cand_next:
        inc dword ptr [ebp-0xC]
        jmp k_cand
    k_cand_end:
        mov ecx, [ebp-0x10]
        cmp ecx, -1
        je k_ord_end
        mov edx, [ebp-8]
        mov [ebp+edx*4{ORDER}], ecx
        mov dword ptr [ebp+ecx*4{TK}], 1
        inc dword ptr [ebp-8]
        jmp k_ord
    k_ord_end:
        mov eax, [ebp-8]
        mov [ebp-4], eax
        mov dword ptr [ebp-0xC], 0
    k_clr:
        mov eax, [ebp-0xC]
        cmp eax, [ebp-4]
        jge k_clr_end
        call c_ms
        mov eax, [eax+8]
        call {XYL_CLEAR:#x}
        inc dword ptr [ebp-0xC]
        jmp k_clr
    k_clr_end:
        mov dword ptr [ebp-0x40], -1
        mov dword ptr [ebp-0x94], 0
        mov dword ptr [ebp-8], 0
    k_plan:
        mov eax, [ebp-8]
        cmp eax, [ebp-4]
        jge k_end
        mov ecx, [ebp+eax*4{ORDER}]
        mov [ebp-0x30], ecx
        cmp dword ptr [ebp-0x1C], 0
        je k_pos_ready
        mov dword ptr [ebp-0xC], 0
    k_fpos:
        mov eax, [ebp-0xC]
        cmp eax, [ebp-4]
        jge k_pos_ready
        mov edx, [ebp+eax*4{CUR}]
        cmp edx, [ebp-0x30]
        je k_fpos_found
        inc dword ptr [ebp-0xC]
        jmp k_fpos
    k_fpos_found:
        mov ecx, [ebp-8]
        cmp eax, ecx
        je k_fpos_same
        mov edx, [ebp+ecx*4{CUR}]
        mov [ebp+eax*4{CUR}], edx
        mov edx, [ebp-0x30]
        mov [ebp+ecx*4{CUR}], edx
        mov edx, ecx
        mov ecx, eax
        mov eax, [edi+8]
        call {LIST_EXCHANGE:#x}
    k_fpos_same:
        mov eax, [ebp-8]
        mov [ebp-0x30], eax
    k_pos_ready:
        mov eax, [ebp-0x30]
        call c_ms
        mov eax, [eax+0x10]
        mov eax, [eax+0x1C]
        mov edx, [eax]
        call dword ptr [edx+0x64]
        test al, al
        jne k_stay
        cmp dword ptr [ebp-0x40], -1
        jne k_queue
        mov eax, [ebp-0x2C]
        call c_attempt
        cmp eax, 1
        je k_path
        cmp eax, 2
        je k_stay
    k_queue:
        mov eax, [ebp-8]
        mov eax, [ebp+eax*4{ORDER}]
        mov eax, [ebp+eax*4{ORIG}]
        mov [ebp-0x74], eax
        mov dword ptr [ebp-0x70], 0
        mov dword ptr [ebp-0x78], -{QR}
    q_dy:
        cmp dword ptr [ebp-0x78], {QR}
        jg q_pick
        mov dword ptr [ebp-0x7C], -{QR}
    q_dx:
        cmp dword ptr [ebp-0x7C], {QR}
        jg q_dy_next
        movzx eax, byte ptr [ebp-0x2C]
        add eax, [ebp-0x7C]
        js q_dx_next
        cmp eax, [ebp-0x64]
        jge q_dx_next
        movzx ecx, byte ptr [ebp-0x2B]
        add ecx, [ebp-0x78]
        js q_dx_next
        cmp ecx, [ebp-0x68]
        jge q_dx_next
        shl ecx, 8
        or eax, ecx
        mov [ebp-0x80], eax
        mov edx, [ebp-0x2C]
        call c_dist
        cmp eax, {QR}
        ja q_dx_next
        shl eax, 16
        mov [ebp-0x84], eax
        mov eax, [ebp-0x80]
        mov edx, [ebp-0x74]
        call c_dist
        cmp eax, 0xFF
        jbe q_du_ok
        mov eax, 0xFF
    q_du_ok:
        shl eax, 8
        or eax, [ebp-0x84]
        mov ecx, [ebp-0x70]
        or eax, ecx
        mov [ebp+ecx*4{CK}], eax
        mov edx, [ebp-0x80]
        mov [ebp+ecx*4{CC}], edx
        inc dword ptr [ebp-0x70]
    q_dx_next:
        inc dword ptr [ebp-0x7C]
        jmp q_dx
    q_dy_next:
        inc dword ptr [ebp-0x78]
        jmp q_dy
    q_pick:
        mov ecx, -1
        mov edx, 0x7FFFFFFF
        xor eax, eax
    q_scan:
        cmp eax, [ebp-0x70]
        jge q_scan_end
        cmp [ebp+eax*4{CK}], edx
        jae q_scan_next
        mov edx, [ebp+eax*4{CK}]
        mov ecx, eax
    q_scan_next:
        inc eax
        jmp q_scan
    q_scan_end:
        cmp ecx, -1
        je k_try_v
        mov dword ptr [ebp+ecx*4{CK}], 0x7FFFFFFF
        mov eax, [ebp+ecx*4{CC}]
        mov [ebp-0x80], eax
        call c_foreign
        test eax, eax
        jne q_pick
        mov eax, [ebp-0x80]
        call c_attempt
        cmp eax, 1
        je k_path
        cmp eax, 2
        je k_stay
        jmp q_pick
    k_try_v:
        mov eax, [ebp-8]
        mov eax, [ebp+eax*4{ORDER}]
        mov eax, [ebp+eax*4{DESTV}]
        cmp eax, -1
        je k_stay
        call c_attempt
        cmp eax, 1
        je k_path
    k_stay:
        mov eax, [ebp-0x30]
        call c_ms
        mov eax, [eax+8]
        call {XYL_CLEAR:#x}
        mov eax, [ebp-8]
        mov ecx, [ebp+eax*4{ORDER}]
        mov ecx, [ebp+ecx*4{ORIG}]
        mov [ebp+eax*4{TKD}], ecx
        jmp k_plan_next
    k_path:
        call {C_REACH:#x}
        test eax, eax
        je k_stay
        mov dword ptr [ebp-0x94], 1
        mov eax, [ebp-0x30]
        mov [ebp-0x40], eax
        call c_ms
        mov eax, [eax+8]
        xor edx, edx
        call {XYL_GET:#x}
        and eax, 0xFFFF
        mov edx, [ebp-8]
        mov [ebp+edx*4{TKD}], eax
    k_plan_next:
        inc dword ptr [ebp-8]
        jmp k_plan
    k_end:
        xor eax, eax
        cmp dword ptr [ebp-0x1C], 0
        jne k_end_w
        cmp dword ptr [ebp-0x94], 0
        je k_end_w
        mov eax, [ebp-0x2C]
        or eax, 0x80000000
    k_end_w:
        mov ecx, [ebp-0x90]
        mov [ecx+{G_T:#x}], eax
        jmp k_done
    k_bail:
        cmp dword ptr [ebp-0x1C], 0
        jne k_done
        mov ecx, [ebp-0x90]
        mov dword ptr [ecx+{G_T:#x}], 0
    k_done:
        pop edi
        pop esi
        pop ebx
        mov esp, ebp
        pop ebp
        ret

    c_ms:
        mov edx, eax
        mov eax, edi
        call {GETMS:#x}
        ret

    c_org:
        mov eax, [eax+0x10]
        mov eax, [eax+4]
        movzx edx, byte ptr [eax+0x11]
        shl edx, 8
        movzx eax, byte ptr [eax+0x10]
        or eax, edx
        ret

    c_dist:
        push ebx
        mov ebx, edx
        movzx ecx, bh
        push ecx
        movzx ecx, bl
        movzx edx, ah
        movzx eax, al
        call {DHX:#x}
        pop ebx
        ret

    c_try:
        mov [ebp-0x58], eax
        mov eax, [ebp-0x30]
        call c_ms
        mov eax, [eax+8]
        call {XYL_CLEAR:#x}
        mov eax, [ebp-0x58]
        mov edx, eax
        shr edx, 8
        and edx, 0xFF
        push edx
        push dword ptr [ebp-0x20]
        mov ecx, eax
        and ecx, 0xFF
        mov edx, [ebp-0x30]
        mov eax, esi
        call {C_CALC:#x}
        mov eax, [ebp-0x30]
        call c_ms
        mov eax, [eax+8]
        mov eax, [eax+8]
        ret

    c_attempt:
        mov [ebp-0x58], eax
        call c_taken
        test eax, eax
        jnz a_fail
        mov eax, [ebp-8]
        mov eax, [ebp+eax*4{ORDER}]
        mov eax, [ebp+eax*4{ORIG}]
        cmp eax, [ebp-0x58]
        je a_stay
        mov eax, [ebp-0x58]
        call c_try
        cmp eax, 1
        jg a_path
    a_fail:
        xor eax, eax
        ret
    a_path:
        mov eax, 1
        ret
    a_stay:
        mov eax, 2
        ret

    c_taken:
        mov ecx, [ebp-0x58]
        mov dword ptr [ebp-0x18], 0
    t_done_loop:
        mov eax, [ebp-0x18]
        cmp eax, [ebp-8]
        jge t_rest
        cmp ecx, [ebp+eax*4{TKD}]
        je t_yes
        inc dword ptr [ebp-0x18]
        jmp t_done_loop
    t_rest:
        mov eax, [ebp-8]
        inc eax
        mov [ebp-0x18], eax
    t_rest_loop:
        mov eax, [ebp-0x18]
        cmp eax, [ebp-4]
        jge t_no
        mov edx, [ebp+eax*4{ORDER}]
        cmp ecx, [ebp+edx*4{ORIG}]
        je t_yes
        inc dword ptr [ebp-0x18]
        jmp t_rest_loop
    t_yes:
        mov eax, 1
        ret
    t_no:
        xor eax, eax
        ret

    c_foreign:
        mov edx, eax
        and edx, 0xFF
        mov ecx, eax
        shr ecx, 8
        and ecx, 0xFF
        mov eax, [ebp-0x6C]
        call {GETFIELD:#x}
        test eax, eax
        je f_no
        mov edx, {UNIT_HS_ID:#x}
        mov ecx, [eax]
        call dword ptr [ecx+0x80]
        test eax, eax
        je f_no
        mov [ebp-0x88], eax
        mov dword ptr [ebp-0x8C], 0
    f_loop:
        mov eax, [ebp-0x8C]
        cmp eax, [ebp-4]
        jge f_yes
        call c_ms
        mov eax, [eax+0x10]
        cmp eax, [ebp-0x88]
        je f_no
        inc dword ptr [ebp-0x8C]
        jmp f_loop
    f_yes:
        mov eax, 1
        ret
    f_no:
        xor eax, eax
        ret
    """


def c_reach_src():
    """Called from the core's k_path with the core's frame (ebp), ctl (esi) and list (edi), after
    the unit at list position [ebp-0x30] got a path.  EAX = 1 when the unit will move this round,
    after re-planning one that cannot reach its hex to the farthest hex it can (an inline copy of
    TMovepath.MovePointsToPos 0x557638D8 on [ms+0x14]); EAX = 0 when it will not: no movement left,
    too little for the first hex (the engine then makes no move for it: SetupMultiTCUnitMove
    0x40F8D5, TCombatMoveTE.Setup 0x40819A), or no route to that farthest hex.  r_ms and r_try are
    copies of the core's c_ms and c_try (v3, 2026-11-29)."""
    return f"""
        mov eax, [ebp-0x30]
        call r_ms
        mov edx, [eax+0x14]
        mov eax, [eax+8]
        mov [ebp-0x5C], eax
        test edx, edx
        jle r_stuck
        mov ecx, [eax+8]
        mov [ebp-0x60], ecx
        jmp r_chk
    r_loop:
        dec ecx
        mov eax, [ebp-0x5C]
        mov eax, [eax+4]
        movsx eax, byte ptr [eax+ecx*4+3]
        sub edx, eax
    r_chk:
        test ecx, ecx
        jle r_end
        test edx, edx
        jge r_loop
    r_end:
        test edx, edx
        jge r_have
        inc ecx
    r_have:
        test ecx, ecx
        jle r_moves
        mov edx, [ebp-0x60]
        dec edx
        cmp ecx, edx
        jge r_stuck
        mov edx, ecx
        mov eax, [ebp-0x5C]
        call {XYL_GET:#x}
        and eax, 0xFFFF
        call r_try
        cmp eax, 1
        jle r_stuck
    r_moves:
        mov eax, 1
        ret
    r_stuck:
        xor eax, eax
        ret

    r_ms:
        mov edx, eax
        mov eax, edi
        call {GETMS:#x}
        ret

    r_try:
        mov [ebp-0x58], eax
        mov eax, [ebp-0x30]
        call r_ms
        mov eax, [eax+8]
        call {XYL_CLEAR:#x}
        mov eax, [ebp-0x58]
        mov edx, eax
        shr edx, 8
        and edx, 0xFF
        push edx
        push dword ptr [ebp-0x20]
        mov ecx, eax
        and ecx, 0xFF
        mov edx, [ebp-0x30]
        mov eax, esi
        call {C_CALC:#x}
        mov eax, [ebp-0x30]
        call r_ms
        mov eax, [eax+8]
        mov eax, [eax+8]
        ret
    """


def stub_preview_src(core):
    return f"""
        mov eax, [ebp-4]
        xor edx, edx
        call {core:#x}
        jmp {PREVIEW_EXIT:#x}
    """


def stub_click_src(core):
    return f"""
        push eax
        mov eax, [ebp-4]
        mov edx, 1
        call {core:#x}
        pop eax
        jmp {SETUP_MULTI:#x}
    """


def c_confirm_src():
    """Replaces ExecuteMoveSelection's confirm test 0x41E32C (called with the parent EBP pushed;
    the caller pops it).  AL = 1 when the clicked hex is the one the last group preview was planned
    for and at least one selected unit has a path; units with no path then stay.  With no stored
    preview, vanilla's test (unit 0's path ends on the mouse hex and EVERY unit has a path)."""
    return f"""
        push ebx
        push esi
        push edi
        call cf_anchor
    cf_anchor:
        pop ebx
        sub ebx, cf_anchor
        mov esi, [ebx+{G_T:#x}]
        test esi, esi
        je cf_vanilla
        mov eax, [ebx+{G_COMBATMAP:#x}]
        mov eax, [eax+0xC]
        call {GETXHX:#x}
        mov ecx, esi
        and ecx, 0xFF
        cmp eax, ecx
        jne cf_no
        mov eax, [ebx+{G_COMBATMAP:#x}]
        mov eax, [eax+0xC]
        call {GETYHX:#x}
        mov ecx, esi
        shr ecx, 8
        and ecx, 0xFF
        cmp eax, ecx
        jne cf_no
        mov eax, [esp+0x10]
        mov eax, [eax-4]
        mov edi, [eax+8]
        mov eax, edi
        mov edx, [eax]
        call dword ptr [edx+0x54]
        mov esi, eax
    cf_loop:
        dec esi
        js cf_no
        mov edx, esi
        mov eax, edi
        call {GETMS:#x}
        mov eax, [eax+8]
        cmp dword ptr [eax+8], 0
        jle cf_loop
        mov eax, 1
        jmp cf_out
    cf_no:
        xor eax, eax
    cf_out:
        pop edi
        pop esi
        pop ebx
        ret
    cf_vanilla:
        pop edi
        pop esi
        pop ebx
        jmp {CONFIRM_VAN:#x}
    """


def cave_unit_src():
    return f"""
        push eax
        push edx
        push ebx
        push esi
        push edi
        call u_anchor
    u_anchor:
        pop ebx
        sub ebx, u_anchor
        lea ebx, [ebx+{MARKER_VMT:#x}]
        mov esi, [edx+4]
        movzx ecx, byte ptr [esi+0xD]
        movzx eax, byte ptr [esi+0xC]
        mov esi, [esi+8]
        lea edi, [esi+eax*4]
    u_loop:
        dec ecx
        js u_vanilla
        mov edx, [esi+ecx*4]
        test edx, edx
        jz u_loop
        cmp [edx], ebx
        jne u_loop
        cmp byte ptr [edi+ecx], 0
        jne u_loop
        cmp byte ptr [edx+0xC], 0
        je u_loop
        pop edi
        pop esi
        pop ebx
        pop edx
        pop eax
        mov eax, 1
        ret
    u_vanilla:
        pop edi
        pop esi
        pop ebx
        pop edx
        pop eax
        jmp {UNIT_THUNK:#x}
    """


def cave_marker_src():
    return """
        cmp byte ptr [edx+8], 0
        jne m_pass
        cmp byte ptr [eax+0xC], 0
        je m_block
    m_pass:
        mov eax, 1
        ret
    m_block:
        xor eax, eax
        ret
    """


def cave_origin_src():
    return f"""
        mov edx, [ebp-8]
        mov eax, [edx+4]
        movsx ecx, byte ptr [eax+0x14]
        cmp ecx, 0
        jl o_van
        cmp ecx, 15
        jg o_van
        movsx eax, byte ptr [eax+0x15]
        cmp eax, -1
        jl o_van
        cmp eax, 14
        jg o_van
        mov edx, [edx]
        shl ecx, 4
        add edx, ecx
        movsx eax, byte ptr [edx+eax+0x31]
        mov edx, [ebp-0xC]
        mov [edx], eax
        jmp {ORIGIN_RESUME:#x}
    o_van:
        mov eax, [ebp-0xC]
        xor edx, edx
        mov [eax], edx
        jmp {ORIGIN_RESUME:#x}
    """


def c_calc_src():
    """v5, 2026-12-07.  Called by c_try (core) and r_try (c_reach) in place of
    `mov ebx,[eax] / call [ebx+8]`, with CalculateMovePath's arguments (EAX = ctl, EDX = list index,
    ECX = x, stack: level, y; ret 8) and the core's frame in EBP.  Sets the movement flag 0x2000 on
    the hex of every destination recorded so far (TKD[0..k-1], k = [ebp-8]) that lacks it and tags
    that entry with TAG, so the pathfinder asks the hex's objects and cave_marker bars the flag-0
    marker CalculateMovePath drops there; then calls CalculateMovePath; then clears the bit on the
    tagged hexes and drops the tags.  Keeps ESI and EDI (ctl, list); EBX is free, as before."""
    return f"""
        push esi
        push edi
        push eax
        push edx
        push ecx
        xor esi, esi
    s_loop:
        cmp esi, [ebp-8]
        jge s_done
        mov eax, [ebp+esi*4{TKD}]
        movzx edx, al
        movzx ecx, ah
        mov eax, [ebp-0x6C]
        call {GETFIELD:#x}
        test eax, eax
        je s_next
        test byte ptr [eax+0x19], 0x20
        jne s_next
        or byte ptr [eax+0x19], 0x20
        or dword ptr [ebp+esi*4{TKD}], {TAG:#x}
    s_next:
        inc esi
        jmp s_loop
    s_done:
        pop ecx
        pop edx
        pop eax
        push dword ptr [esp+0x10]
        push dword ptr [esp+0x10]
        mov edi, [eax]
        call dword ptr [edi+8]
        xor esi, esi
    c_loop:
        cmp esi, [ebp-8]
        jge c_done
        mov eax, [ebp+esi*4{TKD}]
        test eax, {TAG:#x}
        je c_next
        and eax, 0xFFFF
        mov [ebp+esi*4{TKD}], eax
        movzx edx, al
        movzx ecx, ah
        mov eax, [ebp-0x6C]
        call {GETFIELD:#x}
        test eax, eax
        je c_next
        and byte ptr [eax+0x19], 0xDF
    c_next:
        inc esi
        jmp c_loop
    c_done:
        pop edi
        pop esi
        ret 8
    """


def asm(src, va):
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    enc, _ = Ks(KS_ARCH_X86, KS_MODE_32).asm(src, va)
    return bytes(enc)


def build():
    """-> [(name, va, bytes)] at the fixed addresses of LAYOUT; each must end before the next."""
    core_va = dict(LAYOUT)["core"]
    src = {"core": core_src, "stub_preview": lambda: stub_preview_src(core_va),
           "c_confirm": c_confirm_src, "stub_click": lambda: stub_click_src(core_va),
           "cave_unit": cave_unit_src, "cave_marker": cave_marker_src,
           "cave_origin": cave_origin_src, "c_reach": c_reach_src, "c_calc": c_calc_src}
    out = []
    for i, (name, va) in enumerate(LAYOUT):
        blob = asm(src[name](), va)
        end = LAYOUT[i + 1][1] if i + 1 < len(LAYOUT) else ZONE_HI
        assert va + len(blob) <= end, "cave %s overflows: ends %#x, next starts %#x" % (
            name, va + len(blob), end)
        out.append((name, va, blob))
    return out


def va_of(caves, name):
    return next(v for n, v, _ in caves if n == name)


def kill_aow():
    """Windows: stop every AoW exe, as before.  Linux: stop nothing and refuse to write while an
    AoW exe runs from anywhere but /tmp (the owner's game or editor, perhaps mid-PBEM); a copy
    under /tmp is another session's test and is left alone (v3, 2026-11-29)."""
    if os.name == "nt":
        for n in AOW_PROCS:
            if subprocess.run(["taskkill", "/F", "/IM", n + ".exe"],
                              capture_output=True, text=True).returncode == 0:
                print("  killed running %s.exe" % n)
        return
    from aowepack_patch import _linux_aow_pids
    live = ["%s.exe (pid %d)" % (n, pid) for n in AOW_PROCS
            for pid, scratch in _linux_aow_pids(n + ".exe") if not scratch]
    if live:
        sys.exit("ABORT: close these first (this script never stops them): " + ", ".join(live))


def pe(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    return e, [struct.unpack_from("<IIII", d, e + 24 + opt + 40 * i + 8) for i in range(nsec)]


def va2off(d, va):
    rva = va - IMAGE_BASE
    for vsize, vaddr, rsize, raw in pe(d)[1]:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raw + (rva - vaddr)
    sys.exit("ABORT: VA %08X is in no section" % va)


def relocs_in(d, lo, hi):
    e = pe(d)[0]
    rva, size = struct.unpack_from("<II", d, e + 24 + 136)
    if not size:
        return []
    off = va2off(d, IMAGE_BASE + rva)
    end, hits = off + size, []
    while off < end:
        page, blk = struct.unpack_from("<II", d, off)
        if blk < 8:
            break
        for k in range((blk - 8) // 2):
            ent = struct.unpack_from("<H", d, off + 8 + 2 * k)[0]
            va = IMAGE_BASE + page + (ent & 0xFFF)
            if ent >> 12 and va < hi and va + 4 > lo:
                hits.append(va)
        off += blk
    return hits


def jumps_into(d, lo, hi, fn_lo, fn_hi):
    """Relative jumps/calls inside [fn_lo, fn_hi) whose target falls strictly inside (lo, hi)."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    o = va2off(d, fn_lo)
    bad = []
    for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(bytes(d[o:o + fn_hi - fn_lo]), fn_lo):
        if ins.mnemonic.startswith("j") or ins.mnemonic == "call":
            try:
                t = int(ins.op_str, 16)
            except ValueError:
                continue
            if lo < t < hi:
                bad.append((ins.address, t))
    return bad


def rel32(src, dst):
    return struct.pack("<i", dst - (src + 5))


def wanted(caves):
    """-> {site: (vanilla bytes, installed bytes)}"""
    return {
        H_PREVIEW: (ORIG_PREVIEW, b"\xE9" + rel32(H_PREVIEW, va_of(caves, "stub_preview"))),
        H_CLICK: (ORIG_CLICK, b"\xE8" + rel32(H_CLICK, va_of(caves, "stub_click"))),
        H_CONFIRM: (ORIG_CONFIRM, b"\xE8" + rel32(H_CONFIRM, va_of(caves, "c_confirm"))),
        H_SORT: (ORIG_SORT, NEW_SORT),
        SLOT_UNIT: (struct.pack("<I", UNIT_THUNK), struct.pack("<I", va_of(caves, "cave_unit"))),
        SLOT_MARKER: (struct.pack("<I", MARKER_THUNK), struct.pack("<I", va_of(caves, "cave_marker"))),
        H_ORIGIN: (ORIG_ORIGIN, b"\xE9" + rel32(H_ORIGIN, va_of(caves, "cave_origin")) + b"\x90\x90"),
    }


def show(caves):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for name, va, blob in caves:
        print("\n  ---- %s @%08X (%d B)" % (name, va, len(blob)))
        for ins in md.disasm(blob, va):
            print("    %08X  %-24s %s %s" % (ins.address, ins.bytes.hex(" "), ins.mnemonic, ins.op_str))


def main():
    ap = argparse.ArgumentParser(description="tactical group move: sequential plan, queue behind the leader")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args()

    caves = build()
    want = wanted(caves)
    d = bytearray(open(TARGET, "rb").read())
    print("build_group_move_tc -- %s" % TARGET)

    # context: thunks must be `jmp [iat]`
    for t in THUNKS:
        o = va2off(d, t)
        if d[o:o + 2] != b"\xFF\x25":
            sys.exit("ABORT: thunk %08X is not `jmp [iat]` (%s)" % (t, bytes(d[o:o + 6]).hex(" ")))

    def u32(va):
        return struct.unpack_from("<I", d, va2off(d, va))[0]

    states = {}
    for site, (van, new) in want.items():
        o = va2off(d, site)
        cur = bytes(d[o:o + len(van)])
        if cur == van:
            states[site] = "vanilla"
        elif cur == new:
            states[site] = "installed"
        elif site == SLOT_UNIT and TLOS_ZONE[0] <= struct.unpack("<I", cur)[0] < TLOS_ZONE[1] \
                and u32(TLOS_TPREV) == va_of(caves, "cave_unit"):
            states[site] = CHAINED
        elif site in SLOTS and ZONE_LO <= struct.unpack("<I", cur)[0] < ZONE_HI:
            states[site] = "ours-moved"
        elif cur[:1] in (b"\xE8", b"\xE9") and site != H_SORT and \
                ZONE_LO <= site + 5 + struct.unpack("<i", cur[1:5])[0] < ZONE_HI:
            states[site] = "ours-moved"
        else:
            states[site] = "FOREIGN " + cur.hex(" ")
    retired = {}
    for site, (van, old) in RETIRED.items():
        o = va2off(d, site)
        cur = bytes(d[o:o + len(van)])
        retired[site] = "vanilla (retired)" if cur == van else "older version's" if cur == old \
            else "FOREIGN " + cur.hex(" ")
    for site, st in list(states.items()) + list(retired.items()):
        print("  %08X  %s" % (site, st))
    for name, va, blob in caves:
        print("  cave %-12s %08X  %4d B" % (name, va, len(blob)))
    zo, zh = va2off(d, ZONE_LO), va2off(d, ZONE_HI)
    zone = bytes(d[zo:zh])
    installed_caves = all(bytes(d[va2off(d, va):va2off(d, va) + len(b)]) == b for _n, va, b in caves)
    rl = relocs_in(d, H_PREVIEW, H_PREVIEW + 5) + relocs_in(d, H_CLICK, H_CLICK + 5) + \
        relocs_in(d, H_CONFIRM, H_CONFIRM + 5) + \
        relocs_in(d, H_SORT, H_SORT + 2) + relocs_in(d, H_ORIGIN, H_ORIGIN + 7) + \
        relocs_in(d, ZONE_LO, ZONE_HI)
    slot_rl = [relocs_in(d, s, s + 4) for s in SLOTS]
    inner = jumps_into(d, H_ORIGIN, H_ORIGIN + 7, 0x42079C, 0x420CB4) + \
        jumps_into(d, H_PREVIEW, H_PREVIEW + 5, 0x41E408, 0x41EDE0)
    print("  zone %08X-%08X: %s" % (ZONE_LO, ZONE_HI, "zero" if not any(zone) else
                                    "our caves" if installed_caves else "NOT ZERO"))
    print("  .reloc under hooks/zone: %s; slot relocs present: %s" %
          (", ".join("%08X" % v for v in rl) or "none", [bool(x) for x in slot_rl]))
    print("  jumps into a hook's interior: %s" % (inner or "none"))
    if a.dis:
        show(caves)

    retired_van = all(s == "vanilla (retired)" for s in retired.values())
    all_van = all(s == "vanilla" for s in states.values()) and retired_van
    # H_CONFIRM joined in v2: an older install has it vanilla and the rest ours.
    # CHAINED (v3): build_tactical_los.py's canover holds VMT +0xD4 and chains to cave_unit.
    # RETIRED (v5): v4's SLOT_MUMF hook; a v4 install holds it, and --apply/--undo restore vanilla.
    all_ours = all(s in ("installed", "ours-moved", CHAINED) or (site == H_CONFIRM and s == "vanilla")
                   for site, s in states.items())
    chained = [site for site, s in states.items() if s == CHAINED]
    state = "VANILLA" if all_van else "INSTALLED" if all_ours and installed_caves and retired_van \
        else "OURS, CAVES DIFFER" if all_ours else "MIXED"
    print("state: %s" % state)
    if any(s.startswith("FOREIGN") for s in list(states.values()) + list(retired.values())) \
            or state == "MIXED":
        sys.exit("ABORT: sites are neither all vanilla nor all ours")
    if rl or inner or not all(slot_rl):
        sys.exit("ABORT: a .reloc entry or an interior jump conflicts with a hook "
                 "(or a VMT slot lost its .reloc)")

    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if a.apply and state == "INSTALLED":
        print("\nalready installed -- nothing to do")
        return
    if a.undo and state == "VANILLA":
        print("\nalready vanilla -- nothing to do")
        return
    if a.undo and chained:
        sys.exit("ABORT: build_tactical_los.py's canover chains to cave_unit; "
                 "run build_tactical_los.py --undo first")
    if a.apply and state == "VANILLA" and any(zone):
        sys.exit("ABORT: zone %08X-%08X is not zero" % (ZONE_LO, ZONE_HI))

    kill_aow()
    data = bytearray(d)
    data[zo:zh] = b"\0" * (zh - zo)
    if a.apply:
        for _n, va, blob in caves:
            o = va2off(d, va)
            data[o:o + len(blob)] = blob
    for site, (van, new) in want.items():
        if site in chained:
            continue            # build_tactical_los.py's slot; cave_unit stays where it points
        o = va2off(d, site)
        data[o:o + len(new if a.apply else van)] = new if a.apply else van
    for site, (van, _old) in RETIRED.items():
        o = va2off(d, site)
        data[o:o + len(van)] = van
    write_atomic(TARGET, data, expect=d)
    back = open(TARGET, "rb").read()
    for site, (van, new) in list(want.items()) + [(s_, (v_, v_)) for s_, (v_, _o) in RETIRED.items()]:
        if site in chained:
            continue
        o = va2off(back, site)
        assert back[o:o + len(van)] == (new if a.apply else van), "%08X did not stick" % site
    print("\n%s" % ("APPLIED" if a.apply else "UNDONE -- eight sites vanilla, zone zeroed"))


if __name__ == "__main__":
    main()
