#!/usr/bin/env python
r"""
build_voidsickness.py -- Void Sickness: a stacking debuff, -3 maximum HP and -3 maximum movement
per level, never below 1 HP or 5 movement points, at most 10 levels; each level lasts 3 of its
owner's turns.  A unit gains a level when its party travels by Warp Party or Town Gate, and when a
strike carrying the effect bit below lands (Eldritch Strike, build_eldritch.py).  AoWEPACK.dpl only.
Owner's design 2026-11-02; HP/MV in place of ATK/DEF/RES/DAM the same day (v2).

THREE ABILITIES, ONE PER TURN LEFT (the owner's idea: each level keeps its own duration)
    0x66  Void Sickness, 1 turn left     0x67  2 turns left     0x68  3 turns left
    Each is a TMultiLevelAbility (cap 10, every level costs 0) whose level is the number of levels
    with that much time left.  A new level joins 0x68.  At the start of the owner's turn each stack
    moves down one: 0x66 goes, 0x67 becomes 0x66, 0x68 becomes 0x67.  The card shows each stack,
    e.g. "Void Sickness III (2 turns)" and "Void Sickness I (3 turns)".  Mask 0 and no tag 6: a
    status, offered nowhere, not assignable in the editor (build_voidsickness_pfs.py, keys
    112-114).  Type byte 1, as the vanilla statuses.
THE CAP   the three together hold at most 10.  A level gained at 10 replaces the one with the least
    time left (owner, 2026-11-02): one level off 0x66, or off 0x67 when 0x66 is empty; when all ten
    are in 0x68 the new level is lost.
THE MAXIMA (v2, owner 2026-11-02)  GetHits (VMT +0xD0, maximum HP) and GetMoves (+0xD4, maximum
    movement points) of TUnit, THero, TLeader and TAdjustableUnit point at wrappers that call what
    the cell held and take 3 per level of the three stacks together (one walk of the owner's data
    list, [unit+0x10]): result = max(value - 3*levels, min(value, floor)), floor 1 HP / 5 MV, so a
    value already under the floor is never raised.  Every reader goes through the cells (no direct
    caller in any module): the cards, NewTurn's refill and heal, SetHitPoints' and SetMovePoints'
    clamps, the combat units' forwards, both AIs.  Current HP and movement are not touched when a
    level arrives or fades (owner): a unit can show more HP than its maximum until it is next
    healed or hurt, which clamps; the move refill at the start of the turn uses the new maximum.
    The VMT copy's +0x5C/+0x60/+0x64/+0x68 (GetAttack/Defense/Resistance/Damage) return 0: v1's
    -1 ATK/DEF/RES/DAM a level is gone.
THE TICK   the VMT copy's +0xAC NewTurn(ability, owner, CL = player), which
    TAbilityOwner.TriggerNewTurn calls for every held ability in ASCENDING id order.  It acts only
    when CL is the owner's player ([unit+0x24], TAbstractUnit.NewTurn's own test).  The stack is
    removed (its level set to 1, then RemoveAbility); for 0x67/0x68 its levels are then written into
    the next lower id, which this pass has already visited and emptied, so nothing moves twice.
    Mid-iteration safety: the loop re-tests each id's bit, and only lower ids are set.
HOOKS (bytes asserted; .reloc only under the eight VMT cells, kept: the new values are inside this
image, so the rebase delta still applies)
    R  0x557BCBCC  RegisterPassiveAbilities' `call RegisterAbility` (THolyFear's) -> e_reg: replay,
       then the VMT copy (GetMem VMT-0x40..+0x110, parent TMultiLevelAbility) and the three abilities
    W  0x557EAE10  TWarpPartyTE.Process `call [ebp+0x10c]` (TArmyHS.MoveTo, 6 B) -> call e_warp + nop:
       every unit of the army ([HS+0x1C] -> TArmy, units [army+8]) gains a level, then the move.
       Before the move, so a merge at the destination cannot free the army under the cave.
    G  0x557B0EC3  TTownGate.ExecuteTE `call TArmy.ValidateSelection` (5 B) -> e_gate: the
       validated selection's units gain a level, then ValidateSelection again for the caller.  All
       three branches (a new army, a join, the whole army moving) move exactly those units.
    L  0x5578202F  TAbstractUnit.ExecuteCombatDamageEffects' exit `mov eax,edi / pop edx / pop ebp /
       pop edi` (5 B) -> e_land: when the filtered effect word (BX) holds VOID_BIT, the unit gains a
       level; then the displaced bytes and `jmp 0x55782034`.  The effect word is TDamageCA+0x13,
       rolled in Generate, streamed with the action (TDamageCA.ReadWrite tag 0x10, 2 bytes) and
       replayed by the battle viewer as rolled.  Bit 15 is past TDamageType (bits 0..9), so no
       immunity mask holds it; the combat log (bits 0..7) and build_replaylog.py (six named bits)
       ignore it.  Mistform's entry hook (0x558BE6C0) drops it with the blow's other effects.
    C  the eight cells, each -> its pinned entry; the wrapper calls the target the cell held:
         0x55710D7C TUnit +0xD0           0x558B12B0  build_heroicchoice.py cave_hits
         0x55710D80 TUnit +0xD4           0x558B1320  build_heroicchoice.py cave_moves
                                                      (-> build_haste_moves.py cave_umoves)
         0x557120BC THero +0xD0, 0x55712308 TLeader +0xD0
                                          0x5578859C  THero.GetHits (body: build_item_hpmv.py)
         0x557120C0 THero +0xD4, 0x5571230C TLeader +0xD4
                                          0x558A0010  build_haste_moves.py cave_hmoves
         0x55712B24 TAdjustableUnit +0xD0 0x55783858  TAdjustableUnit.GetHits
         0x55712B28 TAdjustableUnit +0xD4 0x5577FDB0  TAbstractUnit.GetMoves
    Pinned entries at the slot's start (5-byte jmps), so a re-tune rewrites the caves in place:
       e_add 0x558D0000 (add_void: EAX = strategic unit; EBX/ESI/EDI/EBP kept), e_reg 0x558D0008,
       e_warp 0x558D0010, e_gate 0x558D0018, e_land 0x558D0020, then the wrappers e_hits_u
       0x558D0028, e_moves_u 0x558D0030, e_hits_h 0x558D0038, e_moves_h 0x558D0040, e_hits_a
       0x558D0048, e_moves_a 0x558D0050.

RNG  none.  Every change follows replicated state (the TEs run on every peer; the effect bit was
    rolled in TStrikeCA.Generate, see build_eldritch.py).
Slot 0x558D0000-0x558D07FF, exclusive.  PIC.  Surgical --undo; it refuses while build_eldritch.py
is applied (undo that first).  R runs at package init: proved only by launching the exe.
Couplings: the C cells hold this script's entries now, so build_heroicchoice.py,
build_haste_moves.py (and through THero.GetHits build_item_hpmv.py, untouched) see FOREIGN cells and
refuse --undo or a re-tune: undo this script first, re-apply it after them.

    python build_scripts/build_voidsickness.py            dry run + state
    python build_scripts/build_voidsickness.py --apply
    python build_scripts/build_voidsickness.py --undo
    python build_scripts/build_voidsickness.py --dis
    python build_scripts/build_voidsickness.py --emulate  run the caves under unicorn
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

VS1, VS2, VS3 = 0x66, 0x67, 0x68           # 1, 2, 3 turns left; must ascend (the tick relies on it)
IDS = (VS1, VS2, VS3)
NAME, MASK, TYPE, CAP = "Void Sickness", 0x0000, 1, 10
VOID_BIT = 0x8000                          # TDamageCA+0x13 effect word: a level lands
ROMAN = "I II III IV V VI VII VIII IX X".split()
assert len(ROMAN) == CAP and VS2 == VS1 + 1 and VS3 == VS2 + 1

SLOT = (0x558D0000, 0x558D0800)
ENTRY = {"add_void": 0x558D0000, "reg": 0x558D0008, "warp": 0x558D0010, "gate": 0x558D0018,
         "land": 0x558D0020, "hits_u": 0x558D0028, "moves_u": 0x558D0030, "hits_h": 0x558D0038,
         "moves_h": 0x558D0040, "hits_a": 0x558D0048, "moves_a": 0x558D0050}
ROUT0 = 0x558D0060

PER_LEVEL, HP_FLOOR, MV_FLOOR = 3, 1, 5
# VMT cell: (what it is, the target it holds today = the call inside the wrapper, wrapper)
CELLS = {
    0x55710D7C: ("TUnit +0xD0 GetHits", 0x558B12B0, "hits_u"),
    0x55710D80: ("TUnit +0xD4 GetMoves", 0x558B1320, "moves_u"),
    0x557120BC: ("THero +0xD0 GetHits", 0x5578859C, "hits_h"),
    0x55712308: ("TLeader +0xD0 GetHits", 0x5578859C, "hits_h"),
    0x557120C0: ("THero +0xD4 GetMoves", 0x558A0010, "moves_h"),
    0x5571230C: ("TLeader +0xD4 GetMoves", 0x558A0010, "moves_h"),
    0x55712B24: ("TAdjustableUnit +0xD0 GetHits", 0x55783858, "hits_a"),
    0x55712B28: ("TAdjustableUnit +0xD4 GetMoves", 0x5577FDB0, "moves_a"),
}
WRAPPERS = {w: (orig, HP_FLOOR if w.startswith("hits") else MV_FLOOR)
            for _c, (_n, orig, w) in CELLS.items()}

REGISTER, ML_CREATE, GETMEM, PUT_FN = 0x55750238, 0x55765168, 0x55701008, 0x55702EB4
LSTRASG, LSTRCAT3, GETDATA, VALIDSEL = 0x55701150, 0x55701190, 0x5574F1C4, 0x5578D440
LSTRCAT = 0x55701188
VMT_ML = 0x5571DFD0
CELL_ML = VMT_ML - 0x40
VMT_NEG, ML_SLOTS = 0x40, 0x110
STAT_SLOTS, SLOT_TURN, SLOT_LNAME, SLOT_LEVEL = (0x5C, 0x60, 0x64, 0x68), 0xAC, 0x10C, 0x70
O_CHANGED, O_EXPAND, O_REMOVE, O_PLAYER = 0x90, 0x94, 0x98, 0x24

R_SITE = 0x557BCBCC
W_SITE, W_VAN = 0x557EAE10, bytes.fromhex("ff950c010000")
G_SITE = 0x557B0EC3
L_SITE, L_VAN, L_BACK = 0x5578202F, bytes.fromhex("8bc75a5d5f"), 0x55782034
EXEC_FX = (0x55781ED8, 0x55782037)          # ExecuteCombatDamageEffects, for the interior check

ELDRITCH_SITE, ELDRITCH_VAN = 0x55766969, bytes.fromhex("5f5e5b5dc20c00")   # build_eldritch.py's hook

call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
pad = lambda b, n: b + b"\x90" * (n - len(b))


# ---------------------------------------------------------------- routines
def b_lvl(va, A):
    """EAX = owner, EDX = id -> EAX = that ability's level (0 when not held)."""
    return asm(f"""
        call {GETDATA:#x}
        test eax, eax
        je   l_out
        movzx eax, byte ptr [eax + 0xc]
    l_out:
        ret
    """, va)


def b_add(va, A):
    """add_void: EAX = strategic unit.  One level joins the 3-turn stack; at CAP the level with
    the least time left makes room, or the new one is lost when all are 3-turn levels."""
    return asm(f"""
        test eax, eax
        je   a_ret
        push ebx
        push esi
        push edi
        mov  ebx, eax
        mov  edx, {VS1:#x}
        call {A['lvl']:#x}
        mov  esi, eax
        mov  eax, ebx
        mov  edx, {VS2:#x}
        call {A['lvl']:#x}
        mov  edi, eax
        mov  eax, ebx
        mov  edx, {VS3:#x}
        call {A['lvl']:#x}
        add  eax, esi
        add  eax, edi
        cmp  eax, {CAP}
        jb   a_add
        mov  edx, {VS1:#x}
        test esi, esi
        jne  a_drop
        mov  edx, {VS2:#x}
        test edi, edi
        je   a_out
    a_drop:
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {O_REMOVE:#x}]
    a_add:
        mov  eax, ebx
        mov  edx, {VS3:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {O_EXPAND:#x}]
    a_out:
        pop  edi
        pop  esi
        pop  ebx
    a_ret:
        ret
    """, va)


def b_stat(va, A):
    """GetAttack/Defense/Resistance/Damage(EAX ability, EDX owner) -> 0 (v2: no stat penalty)."""
    return asm("""
        xor  eax, eax
        ret
    """, va)


def b_total(va, A):
    """EAX = unit -> EAX = the levels of the three stacks together; one walk of [unit+0x10], the
    data list TAbilityOwner.GetAbilityData walks (GetAbilityID is the record's VMT +0x4C)."""
    return asm(f"""
        push ebx
        push esi
        xor  esi, esi
        mov  ebx, dword ptr [eax + 0x10]
    v_loop:
        test ebx, ebx
        je   v_out
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x4c]
        sub  eax, {VS1:#x}
        cmp  eax, 2
        ja   v_next
        movzx eax, byte ptr [ebx + 0xc]
        add  esi, eax
    v_next:
        mov  ebx, dword ptr [ebx + 8]
        jmp  v_loop
    v_out:
        mov  eax, esi
        pop  esi
        pop  ebx
        ret
    """, va)


def b_wrap(orig, floor):
    """A GetHits / GetMoves wrapper: EAX = unit -> the held target's value less 3 a level,
    never below min(value, floor).  Signed bytes, as the engine's own wrappers read them."""
    def b(va, A):
        return asm(f"""
            push ebx
            push esi
            mov  esi, eax
            call {orig:#x}
            movsx ebx, al
            mov  eax, esi
            call {A['total']:#x}
            test eax, eax
            je   x_keep
            lea  eax, [eax + eax*2]
            mov  edx, ebx
            sub  edx, eax
            mov  ecx, {floor}
            cmp  ebx, ecx
            jge  x_floor
            mov  ecx, ebx
        x_floor:
            cmp  edx, ecx
            jge  x_set
            mov  edx, ecx
        x_set:
            mov  ebx, edx
        x_keep:
            mov  eax, ebx
            pop  esi
            pop  ebx
            ret
        """, va)
    return b


def b_turn(va, A):
    """NewTurn(EAX ability, EDX owner, CL player): the stack moves one turn down."""
    return asm(f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  esi, edx
        mov  edi, dword ptr [eax + 0xc]
        test esi, esi
        je   t_out
        cmp  cl, byte ptr [esi + {O_PLAYER:#x}]
        jne  t_out
        mov  eax, esi
        mov  edx, edi
        call {GETDATA:#x}
        test eax, eax
        je   t_out
        movzx ebp, byte ptr [eax + 0xc]
        mov  byte ptr [eax + 0xc], 1
        mov  eax, esi
        mov  edx, edi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {O_REMOVE:#x}]
        cmp  edi, {VS1:#x}
        je   t_out
        test ebp, ebp
        je   t_out
        lea  ebx, [edi - 1]
        mov  eax, esi
        mov  edx, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {O_EXPAND:#x}]
        mov  eax, esi
        mov  edx, ebx
        call {GETDATA:#x}
        test eax, eax
        je   t_out
        movzx ecx, byte ptr [eax + 0xc]
        lea  ecx, [ecx + ebp - 1]
        cmp  ecx, {CAP}
        jbe  t_set
        mov  ecx, {CAP}
    t_set:
        mov  byte ptr [eax + 0xc], cl
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + {O_CHANGED:#x}]
    t_out:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def lname_tail():
    """The name (32 B), ten roman suffixes (16 B each), three turn suffixes (32 B each)."""
    t = ansistr(NAME)
    t += b"\0" * (32 - len(t))
    for r in ROMAN:
        x = ansistr(" " + r)
        assert len(x) <= 16
        t += x + b"\0" * (16 - len(x))
    for k in (1, 2, 3):
        x = ansistr(" (%d turn%s)" % (k, "" if k == 1 else "s"))
        assert len(x) <= 32
        t += x + b"\0" * (32 - len(x))
    return t


def b_lname(va, A):
    """GetLevelName(EAX ability, EDX level, ECX var result): name + roman, then + turns left."""
    src = f"""
        push ebx
        push esi
        push edi
        mov  esi, ecx
        mov  ebx, edx
        mov  edi, dword ptr [eax + 0xc]
        {{ANC}}
        lea  edx, [eax + {{NAME}}]
        test ebx, ebx
        je   n_plain
        cmp  ebx, {CAP}
        ja   n_plain
        sub  edi, {VS1:#x}
        cmp  edi, 2
        ja   n_plain
        push eax
        mov  ecx, ebx
        shl  ecx, 4
        lea  ecx, [eax + ecx + {{ROM}}]
        mov  eax, esi
        call {LSTRCAT3:#x}
        pop  eax
        shl  edi, 5
        lea  edx, [eax + edi + {{TURNS}}]
        mov  eax, esi
        call {LSTRCAT:#x}
        jmp  n_out
    n_plain:
        mov  eax, esi
        call {LSTRASG:#x}
    n_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "eax", {"NAME": ("TAIL", 8), "ROM": ("TAIL", 32 + 8 - 16),
                                "TURNS": ("TAIL", 32 + 160 + 8)}, lname_tail())


def b_army(va, A):
    """EAX = TArmy, EDX = unit bit mask: every unit whose bit is set gains a level."""
    return asm(f"""
        test eax, eax
        je   s_ret
        push ebx
        push esi
        push edi
        push ebp
        mov  ebp, dword ptr [eax + 8]
        mov  ebx, edx
        xor  esi, esi
    s_loop:
        cmp  esi, dword ptr [ebp + 8]
        jge  s_out
        cmp  esi, 32
        jge  s_out
        bt   ebx, esi
        jae  s_next
        mov  eax, dword ptr [ebp + 4]
        mov  eax, dword ptr [eax + esi*4]
        call {A['add_void']:#x}
    s_next:
        inc  esi
        jmp  s_loop
    s_out:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
    s_ret:
        ret
    """, va)


def b_warp(va, A):
    """Called from W with EAX = the army HS, EDX = the field, ECX = 0, EBP = its VMT."""
    return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, dword ptr [eax + 0x1c]
        or   edx, -1
        call {A['army']:#x}
        pop  ecx
        pop  edx
        pop  eax
        jmp  dword ptr [ebp + 0x10c]
    """, va)


def b_gate(va, A):
    """Called from G with EAX = TArmy, DL = the selection."""
    return asm(f"""
        push eax
        push edx
        call {VALIDSEL:#x}
        movzx edx, al
        mov  eax, dword ptr [esp + 4]
        call {A['army']:#x}
        pop  edx
        pop  eax
        jmp  {VALIDSEL:#x}
    """, va)


def b_land(va, A):
    """Jumped to from L: ESI = the strategic unit, BX = the filtered effect word, EDI = result."""
    return asm(f"""
        test bh, {VOID_BIT >> 8:#x}
        je   d_tail
        mov  eax, esi
        call {A['add_void']:#x}
    d_tail:
        mov  eax, edi
        pop  edx
        pop  ebp
        pop  edi
        jmp  {L_BACK:#x}
    """, va)


def b_reg(va, A):
    src = f"""
        call {REGISTER:#x}
        push ebp
        mov  ebp, esp
        push esi
        push edi
        {{ANC}}
        push eax
        mov  eax, {VMT_NEG + ML_SLOTS:#x}
        call {GETMEM:#x}
        mov  edi, eax
        mov  esi, dword ptr [ebp - 0xc]
        lea  esi, [esi + {{MLCELL}}]
        mov  ecx, {(VMT_NEG + ML_SLOTS) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        lea  edx, [eax + {VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        mov  ecx, dword ptr [ebp - 0xc]
        lea  edi, [ecx + {{STAT}}]
        mov  dword ptr [edx + {STAT_SLOTS[0]:#x}], edi
        mov  dword ptr [edx + {STAT_SLOTS[1]:#x}], edi
        mov  dword ptr [edx + {STAT_SLOTS[2]:#x}], edi
        mov  dword ptr [edx + {STAT_SLOTS[3]:#x}], edi
        lea  edi, [ecx + {{TURN}}]
        mov  dword ptr [edx + {SLOT_TURN:#x}], edi
        lea  edi, [ecx + {{LNAME}}]
        mov  dword ptr [edx + {SLOT_LNAME:#x}], edi
        lea  edi, [ecx + {{MLCELL}}]
        mov  dword ptr [edx - 0x18], edi
        push edx
        mov  edi, {VS1:#x}
    r_next:
        mov  eax, dword ptr [ebp - 0xc]
        lea  eax, [eax + {{MLVMT}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ML_CREATE:#x}
        mov  esi, eax
        mov  dword ptr [esi + 0xc], edi
        mov  word ptr [esi + 0x20], {MASK:#x}
        mov  byte ptr [esi + 0x24], {TYPE}
        mov  dword ptr [esi + 0x28], {CAP}
        lea  eax, [esi + 8]
        mov  edx, dword ptr [ebp - 0xc]
        lea  edx, [edx + {{NAME}}]
        call {LSTRASG:#x}
        push edi
        mov  edi, 1
    r_put:
        mov  eax, dword ptr [esi + 0x2c]
        mov  edx, edi
        xor  ecx, ecx
        call {PUT_FN:#x}
        inc  edi
        cmp  edi, {CAP}
        jle  r_put
        pop  edi
        mov  eax, dword ptr [ebp - 0x10]
        mov  dword ptr [esi], eax
        mov  edx, esi
        mov  eax, ebx
        call {REGISTER:#x}
        inc  edi
        cmp  edi, {VS3:#x}
        jle  r_next
        pop  edx
        pop  eax
        pop  edi
        pop  esi
        pop  ebp
        ret
    """
    return pic(src, va, "eax", {"MLVMT": VMT_ML, "MLCELL": CELL_ML, "NAME": ("TAIL", 8),
                                "STAT": A["stat"], "TURN": A["turn"], "LNAME": A["lname"]},
               ansistr(NAME))


ROUTINES = [  # callees first: every builder refers backwards, so one pass lays it out
    ("lvl", b_lvl), ("add_void", b_add), ("stat", b_stat), ("turn", b_turn), ("lname", b_lname),
    ("army", b_army), ("warp", b_warp), ("gate", b_gate), ("land", b_land), ("reg", b_reg),
    ("total", b_total),
] + [(w, b_wrap(orig, floor)) for w, (orig, floor) in WRAPPERS.items()]
assert PER_LEVEL == 3, "b_wrap multiplies by 3 with lea"


def layout():
    A, caves, va = {}, [], ROUT0
    for name, fn in ROUTINES:
        blob = fn(va, A)
        A[name] = va
        caves.append(("cave_" + name, va, blob))
        va = (va + len(blob) + 0xF) & ~0xF
    for name, at in ENTRY.items():
        caves.append(("e_" + name, at, P.jmp_to(at, A[name], 5)))
    assert max(ENTRY.values()) + 5 <= ROUT0 and va <= SLOT[1], "the caves overrun the slot"
    return A, caves


A, CAVES = layout()


def hooks():
    return [
        (R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, ENTRY["reg"])),
        (W_SITE, W_VAN, pad(call_to(W_SITE, ENTRY["warp"]), len(W_VAN))),
        (G_SITE, call_to(G_SITE, VALIDSEL), call_to(G_SITE, ENTRY["gate"])),
        (L_SITE, L_VAN, P.jmp_to(L_SITE, ENTRY["land"], len(L_VAN))),
    ] + [(cell, struct.pack("<I", orig), struct.pack("<I", ENTRY[w]))
         for cell, (_n, orig, w) in CELLS.items()]


PREMISES = [   # the register state each hook relies on
    (0x557BCBC8, bytes.fromhex("8bd08bc3"), "R: EDX = THolyFear, EAX = EBX = the control"),
    (0x557EAE06, bytes.fromhex("33c98bd38b44240c8b28"), "W: ECX = 0, EDX = field, EAX = HS, EBP = VMT"),
    (0x557B0EBA, bytes.fromhex("8b45f08b401c8a55f5"), "G: EAX = TArmy, DL = the selection"),
    (0x55781EE3, bytes.fromhex("8bf0"), "L: ESI = the unit"),
    (0x55781EF6, bytes.fromhex("8bd8f7d366231c24"), "L: BX = mask & ~immunities"),
]


def checks(d):
    rd = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    cn = P.va2off(d, rd(VMT_ML - 0x20))
    if rd(VMT_ML - 0x40) != VMT_ML or d[cn + 1:cn + 1 + d[cn]] != b"TMultiLevelAbility":
        sys.exit("ABORT: TMultiLevelAbility VMT not at %08X" % VMT_ML)
    if rd(VMT_ML - 0x20) - VMT_ML != ML_SLOTS:
        sys.exit("ABORT: TMultiLevelAbility's VMT is not %#x bytes of slots" % ML_SLOTS)
    if rd(VMT_ML + SLOT_LEVEL) != 0x557651D8:
        sys.exit("ABORT: TMultiLevelAbility +0x70 is not GetLevel")
    for vmt, slot0, cname in ((0x55710CAC, 0xD0, b"TUnit"), (0x55711FEC, 0xD0, b"THero"),
                              (0x55712238, 0xD0, b"TLeader"), (0x55712A54, 0xD0, b"TAdjustableUnit")):
        cn = P.va2off(d, rd(vmt - 0x20))
        if rd(vmt - 0x40) != vmt or d[cn + 1:cn + 1 + d[cn]] != cname:
            sys.exit("ABORT: %s VMT not at %08X" % (cname.decode(), vmt))
        for slot in (slot0, slot0 + 4):
            if vmt + slot not in CELLS or not CELLS[vmt + slot][0].startswith(cname.decode() + " "):
                sys.exit("ABORT: %08X is not %s +%#x in CELLS" % (vmt + slot, cname.decode(), slot))
    for va, want, what in PREMISES:
        if rb(va, len(want)) != want:
            sys.exit("ABORT: %s -- %08X is %s, not %s" % (what, va, rb(va, len(want)).hex(" "),
                                                         want.hex(" ")))
    # TriggerNewTurn walks the ids upward and calls +0xAC with CL = the player
    tnt = rb(0x5574FE2D, 0x32)
    if not (tnt.startswith(bytes.fromhex("33db8bd3")) and bytes.fromhex("8a0c24") in tnt
            and bytes.fromhex("ff95ac000000") in tnt and bytes.fromhex("434e75d0") in tnt):
        sys.exit("ABORT: TAbilityOwner.TriggerNewTurn's loop is not the ascending one this relies on")
    # the ids are ours alone: no other registration (`mov eax,id / call`, as CreateEnhancementAbility
    # takes it) and no constructor store (`mov [reg+0xC],id`).  `mov edx,id` is not tested: spells
    # 102-105 are registered and fetched with it (0x557FA8EA..), and re_tools/abquery.py finds no
    # ability query for these ids in AoWEPACK, AoWTCPCK or the exe (2026-11-02).
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        blob = d[ra:ra + rs]
        for vid in IDS:
            for pat in [b"\xb8" + struct.pack("<I", vid) + b"\xe8"] + \
                    [bytes([0xC7, m, 0x0C]) + struct.pack("<I", vid)
                     for m in (0x40, 0x41, 0x42, 0x43, 0x45, 0x46, 0x47)]:
                k = blob.find(pat)
                while k >= 0:
                    src = P.IMAGE_BASE + sva + k
                    if not SLOT[0] <= src < SLOT[1]:
                        sys.exit("ABORT: %08X also uses id %#x (%s)" % (src, vid, pat.hex(" ")))
                    k = blob.find(pat, k + 1)
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    names = ability_names.names()
    for vid in IDS:
        if not names.get(vid, "").startswith(NAME):
            sys.exit("ABORT: ability_names gives %#x the name %r" % (vid, names.get(vid)))


def eldritch_applied(d):
    o = P.va2off(d, ELDRITCH_SITE)
    return bytes(d[o:o + len(ELDRITCH_VAN)]) != ELDRITCH_VAN


def go(argv):
    d = open(P.TARGET, "rb").read()
    checks(d)
    if "--undo" in argv and eldritch_applied(d):
        sys.exit("REFUSED: build_eldritch.py is applied and sets the effect bit this script lands; "
                 "undo it first")
    inner = [(L_SITE, L_SITE + len(L_VAN)) + EXEC_FX,
             (W_SITE, W_SITE + len(W_VAN), 0x557EADB4, 0x557EB0A0)]
    run("build_voidsickness", hooks(), CAVES, SLOT, inner, argv, reloc_ok=tuple(CELLS))


# ---------------------------------------------------------------- emulation
def emulate():
    """The caves under unicorn, on fake owners whose ability store is modelled in Python:
    add_void at and below the cap, the turn shift in TriggerNewTurn's ascending order, the stat
    getters, the level names, the army loop from W and G, the landing from L, the registration."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
    REG = dict(eax=X.UC_X86_REG_EAX, ebx=X.UC_X86_REG_EBX, ecx=X.UC_X86_REG_ECX,
               edx=X.UC_X86_REG_EDX, esi=X.UC_X86_REG_ESI, edi=X.UC_X86_REG_EDI,
               ebp=X.UC_X86_REG_EBP, esp=X.UC_X86_REG_ESP)
    d = bytearray(open(P.TARGET, "rb").read())
    for _n, va, blob in CAVES:
        o = P.va2off(d, va)
        d[o:o + len(blob)] = blob
    for va, _van, new in hooks():
        o = P.va2off(d, va)
        d[o:o + len(new)] = new
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    _e, secs = P.sections(d)
    top = max(va0 + max(vs, rs) for vs, va0, rs, _raw in secs)
    mu.mem_map(P.IMAGE_BASE, (top + 0xFFF) & ~0xFFF)
    for vs, va0, rs, raw in secs:
        if rs:
            mu.mem_write(P.IMAGE_BASE + va0, bytes(d[raw:raw + rs]))
    HEAP, STK, STUB = 0x10000000, 0x30000000, 0x20000000
    mu.mem_map(HEAP, 0x100000)
    mu.mem_map(STK, 0x10000)
    mu.mem_map(STUB, 0x10000)
    w32 = lambda a, v: mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
    r32 = lambda a: struct.unpack("<I", mu.mem_read(a, 4))[0]
    r8 = lambda a: mu.mem_read(a, 1)[0]
    rg = lambda k: mu.reg_read(REG[k])
    sg = lambda k, v: mu.reg_write(REG[k], v & 0xFFFFFFFF)
    log = []
    store = {}             # owner -> {id: data address}
    nxt = [HEAP + 0x40000]

    def alloc(n):
        a = nxt[0]
        nxt[0] += (n + 15) & ~15
        mu.mem_write(a, b"\0" * n)
        return a

    def py(addr, fn):
        """Python body at a stub address that holds `ret`."""
        mu.mem_write(addr, b"\xC3")
        mu.hook_add(UC_HOOK_CODE, lambda m, a, s, u: fn(), begin=addr, end=addr)

    def lv(owner, aid):
        a = store.get(owner, {}).get(aid)
        return r8(a + 0xC) if a else 0

    def getdata():
        a = store.get(rg("eax"), {}).get(rg("edx") & 0xFFFF)
        sg("eax", a or 0)
        sg("ecx", 0xC1C1C1C1)
        sg("edx", 0xD1D1D1D1)

    def expand():
        o, aid = rg("eax"), rg("edx")
        s = store.setdefault(o, {})
        log.append(("expand", o, aid))
        if aid not in s:
            a = alloc(0x10)
            mu.mem_write(a + 0xC, bytes([1]))
            s[aid] = a
            ok = 1
        elif r8(s[aid] + 0xC) != CAP:
            mu.mem_write(s[aid] + 0xC, bytes([r8(s[aid] + 0xC) + 1]))
            ok = 1
        else:
            ok = 0
        if ok:
            log.append(("changed", o))
        sg("eax", ok)
        sg("ecx", 0xC2C2C2C2)
        sg("edx", 0xD2D2D2D2)

    def remove():
        o, aid = rg("eax"), rg("edx")
        s = store.setdefault(o, {})
        log.append(("remove", o, aid))
        if aid in s:
            if r8(s[aid] + 0xC) <= 1:
                del s[aid]
            else:
                mu.mem_write(s[aid] + 0xC, bytes([r8(s[aid] + 0xC) - 1]))
            log.append(("changed", o))
        sg("eax", 1)
        sg("ecx", 0xC3C3C3C3)

    def changed():
        log.append(("changed", rg("eax")))

    py(GETDATA, getdata)
    VMT_U = HEAP + 0x1000
    for slot, fn in ((O_EXPAND, expand), (O_REMOVE, remove), (O_CHANGED, changed)):
        at = STUB + 0x100 * (len(log) + slot // 4)
        py(at, fn)
        w32(VMT_U + slot, at)

    def owner(player=3):
        u = alloc(0x60)
        w32(u, VMT_U)
        mu.mem_write(u + O_PLAYER, bytes([player]))
        store[u] = {}
        return u

    def setlv(u, levels):
        store[u] = {}
        for aid, n in zip(IDS, levels):
            if n:
                a = alloc(0x10)
                mu.mem_write(a + 0xC, bytes([n]))
                store[u][aid] = a

    KEEP = dict(ebx=0xB0B0B0B0, esi=0x51515151, edi=0xD1D10000, ebp=0xBEBEBEBE)
    SENT = STUB + 0xFFF0
    mu.mem_write(SENT, b"\x90")

    def call(fn_va, **regs):
        r = dict(KEEP, eax=0x1111, ecx=0xC0C0, edx=0x2222, esp=STK + 0x8000)
        r.update(regs)
        r["esp"] -= 4
        w32(r["esp"], SENT)
        for k, v in r.items():
            sg(k, v)
        h = mu.hook_add(UC_HOOK_CODE, lambda m, a, s, u: m.emu_stop(), begin=SENT, end=SENT)
        mu.emu_start(fn_va, SENT, count=200000)
        mu.hook_del(h)
        g = {k: rg(k) for k in REG}
        kept = all(g[k] == r[k] for k in ("ebx", "esi", "edi", "ebp")) and g["esp"] == r["esp"] + 4
        return g, kept

    ok = [True]

    def check(name, cond, detail=""):
        ok[0] = ok[0] and bool(cond)
        print("  %-66s %s%s" % (name, "PASS" if cond else "FAIL", ("  " + detail) if detail else ""))

    levels = lambda u: tuple(lv(u, i) for i in IDS)

    # add_void
    for start, want in [((0, 0, 0), (0, 0, 1)), ((2, 3, 4), (2, 3, 5)), ((4, 3, 3), (3, 3, 4)),
                        ((0, 4, 6), (0, 3, 7)), ((0, 0, 10), (0, 0, 10)), ((1, 0, 9), (0, 0, 10)),
                        ((0, 0, 9), (0, 0, 10))]:
        u = owner()
        setlv(u, start)
        g, kept = call(ENTRY["add_void"], eax=u)
        check("add_void %s -> %s" % (start, want), levels(u) == want and kept, "got %s" % (levels(u),))
    g, kept = call(ENTRY["add_void"], eax=0)
    check("add_void(nil) returns, registers kept", kept)

    # the tick: TriggerNewTurn's order, ascending ids, CL = player
    AB = {}
    for aid in IDS:
        ab = alloc(0x30)
        w32(ab, VMT_ML)            # GetLevel through the live class's +0x70
        w32(ab + 0xC, aid)
        AB[aid] = ab

    def tick(u, player):
        for aid in IDS:
            if aid in store[u]:
                g, kept = call(A["turn"], eax=AB[aid], edx=u, ecx=0x55555500 | player)
                if not kept:
                    return False
        return True

    for start, want in [((1, 2, 3), (2, 3, 0)), ((0, 0, 5), (0, 5, 0)), ((4, 0, 0), (0, 0, 0)),
                        ((0, 7, 0), (7, 0, 0)), ((3, 3, 4), (3, 4, 0))]:
        u = owner(3)
        setlv(u, start)
        del log[:]
        kept = tick(u, 3)
        ch = sum(1 for e in log if e[0] == "changed")
        check("tick %s -> %s" % (start, want), levels(u) == want and kept and ch >= 1,
              "got %s, %d Changed" % (levels(u), ch))
    u = owner(3)
    setlv(u, (1, 2, 3))
    tick(u, 5)
    check("tick on another player's turn leaves (1, 2, 3)", levels(u) == (1, 2, 3))
    u = owner(3)
    setlv(u, (0, 0, 1))
    for _ in range(3):
        tick(u, 3)
    check("one level lasts three ticks, then is gone", levels(u) == (0, 0, 0))

    # the stat getters: v2 has no stat penalty
    u = owner()
    setlv(u, (2, 0, 5))
    for aid in IDS:
        g, kept = call(A["stat"], eax=AB[aid], edx=u)
        check("stat getter %#x -> 0" % aid, (g["eax"] & 0xFF) == 0 and kept, "AL %02X" % (g["eax"] & 0xFF))

    # level names: name + roman (LStrCat3), then + turns (LStrCat), into the result variable
    strs = {}

    def ansi(p):
        return bytes(mu.mem_read(p, r32(p - 4))).decode("latin1") if p else ""

    def lcat3():
        strs[rg("eax")] = ansi(rg("edx")) + ansi(rg("ecx"))

    def lcat():
        strs[rg("eax")] = strs.get(rg("eax"), "") + ansi(rg("edx"))

    def lasg():
        strs[rg("eax")] = ansi(rg("edx"))

    py(LSTRCAT3, lcat3)
    py(LSTRCAT, lcat)
    py(LSTRASG, lasg)
    RES = HEAP + 0x500
    for aid, n, want in ((VS1, 1, "Void Sickness I (1 turn)"), (VS2, 3, "Void Sickness III (2 turns)"),
                         (VS3, 10, "Void Sickness X (3 turns)"), (VS1, 8, "Void Sickness VIII (1 turn)"),
                         (VS2, 0, "Void Sickness"), (VS3, 11, "Void Sickness")):
        strs.clear()
        g, kept = call(A["lname"], eax=AB[aid], edx=n, ecx=RES)
        check("level name %#x %d -> %r" % (aid, n, want), strs == {RES: want} and kept, repr(strs))

    # the GetHits / GetMoves wrappers: a real data list at [unit+0x10], the held target stubbed
    DVMT = alloc(0x60)
    put_id = STUB + 0x7000
    mu.mem_write(put_id, asm("movzx eax, word ptr [eax + 0xe]; ret", put_id))
    w32(DVMT + 0x4C, put_id)
    OVMT = alloc(0x60)
    other = STUB + 0x7100
    mu.mem_write(other, asm("mov eax, 0x31; ret", other))       # another ability's record
    w32(OVMT + 0x4C, other)
    ret_val = [0]

    def unit_list(levels):
        u = alloc(0x60)
        prev = 0
        for aid, n in list(zip(IDS, levels))[::-1] + [(0x31, 0)]:
            if aid != 0x31 and not n:
                continue
            node = alloc(0x10)
            w32(node, OVMT if aid == 0x31 else DVMT)
            w32(node + 8, prev)
            mu.mem_write(node + 0xC, bytes([n]))
            mu.mem_write(node + 0xE, struct.pack("<H", aid))
            prev = node
        w32(u + 0x10, prev)
        return u

    for w, (orig, floor) in WRAPPERS.items():
        py(orig, lambda: (sg("eax", 0xABCDEF00 | (ret_val[0] & 0xFF)), sg("edx", 0x5D5D5D5D)))
    for w, value, stacks, want in (
            ("hits_u", 20, (0, 0, 0), 20), ("hits_u", 20, (1, 1, 1), 11), ("hits_h", 20, (0, 2, 5), 1),
            ("hits_a", 1, (0, 0, 2), 1), ("hits_u", 0, (0, 0, 1), 0), ("hits_h", 100, (3, 3, 4), 70),
            ("moves_u", 24, (0, 0, 3), 15), ("moves_h", 24, (2, 2, 3), 5), ("moves_a", 4, (0, 0, 1), 4),
            ("moves_u", 30, (4, 3, 3), 5), ("moves_h", 127, (0, 1, 0), 124)):
        ret_val[0] = value
        g, kept = call(ENTRY[w], eax=unit_list(stacks), edx=0x77777777)
        check("%s: %d with %s -> %d" % (w, value, stacks, want), g["eax"] == want and kept,
              "EAX %08X" % g["eax"])

    # the army loop: W (whole army) and G (the selection)
    def army(n):
        a, lst, items = alloc(0x20), alloc(0x10), alloc(4 * n)
        w32(a + 8, lst)
        w32(lst + 4, items)
        w32(lst + 8, n)
        us = [owner() for _ in range(n)]
        for i, x in enumerate(us):
            w32(items + 4 * i, x)
        return a, us

    a, us = army(5)
    hs, vmt_hs, moved = alloc(0x20), alloc(0x200), []
    w32(hs + 0x1C, a)
    py(STUB + 0x8000, lambda: moved.append((rg("eax"), rg("edx"), rg("ecx"))))
    w32(vmt_hs + 0x10C, STUB + 0x8000)
    g, kept = call(ENTRY["warp"], eax=hs, edx=0xF1E1D, ecx=0, ebp=vmt_hs)
    check("W: every unit of a 5-unit army gains a level, then MoveTo(hs, field, 0)",
          all(levels(x) == (0, 0, 1) for x in us) and moved == [(hs, 0xF1E1D, 0)]
          and g["esp"] == STK + 0x8000, "%s %s" % ([levels(x) for x in us], moved))
    a, us = army(6)
    g, kept = call(ENTRY["gate"], eax=a, edx=0x77770000 | 0x25)
    check("G: selection 0x25 of 6 -> units 0, 2, 5; AL = the validated selection",
          [levels(x)[2] for x in us] == [1, 0, 1, 0, 0, 1] and (g["eax"] & 0xFF) == 0x25 and kept,
          "%s AL %02X" % ([levels(x)[2] for x in us], g["eax"] & 0xFF))
    a, us = army(3)
    g, kept = call(ENTRY["gate"], eax=a, edx=0xFF)
    check("G: selection 0xFF of 3 -> all three; AL = 0x07",
          [levels(x)[2] for x in us] == [1, 1, 1] and (g["eax"] & 0xFF) == 0x07)

    # the landing: from L inside ExecuteCombatDamageEffects' frame
    for mask, want in ((VOID_BIT | 0x40, 1), (0x40, 0), (0, 0)):
        u = owner()
        sp = STK + 0x8000 - 4 * 6
        for k, v in enumerate((0x0000AAAA, 0xBEBE0001, 0xD1D10001, 0x51510001, 0xB0B00001, SENT)):
            w32(sp + 4 * k, v)            # local word, ebp, edi, esi, ebx, return
        for k, v in dict(eax=0, ebx=0xFFFF0000 | mask, ecx=0, edx=0, esi=u, edi=0x0040,
                         ebp=0x12345678, esp=sp).items():
            sg(k, v)
        h = mu.hook_add(UC_HOOK_CODE, lambda m, ad, s, uu: m.emu_stop(), begin=SENT, end=SENT)
        mu.emu_start(L_SITE, SENT, count=100000)
        mu.hook_del(h)
        check("L: mask %#06x -> %d level, the frame unwinds as vanilla" % (mask, want),
              levels(u)[2] == want and rg("eax") == 0x40 and rg("ebp") == 0xBEBE0001
              and rg("edi") == 0xD1D10001 and rg("esi") == 0x51510001 and rg("ebx") == 0xB0B00001
              and rg("esp") == STK + 0x8000, "level %d" % levels(u)[2])

    # the registration
    regs, puts = [], []
    py(REGISTER, lambda: regs.append((rg("eax"), rg("edx"))))
    py(GETMEM, lambda: sg("eax", alloc(rg("eax"))))

    def mlcreate():
        o = alloc(0x30)
        w32(o, rg("eax"))
        w32(o + 0x28, 4)
        w32(o + 0x2C, alloc(0x10))
        sg("eax", o)

    py(ML_CREATE, mlcreate)
    py(PUT_FN, lambda: puts.append((rg("eax"), rg("edx"), rg("ecx"))))
    asg = []
    py(LSTRASG, lambda: asg.append((rg("eax"), ansi(rg("edx")))))
    g, kept = call(ENTRY["reg"], eax=0xC0B0B0B0, ebx=0xC0B0B0B0, edx=0x7E7E7E7E)
    objs = [o for c, o in regs[1:]]
    check("R: the displaced registration first, then three, all on the control",
          len(regs) == 4 and regs[0] == (0xC0B0B0B0, 0x7E7E7E7E) and all(c == 0xC0B0B0B0 for c, _ in regs)
          and kept)
    vmt = r32(objs[0]) if objs else 0
    good = len(objs) == 3
    for o, aid in zip(objs, IDS):
        good &= (r32(o + 0xC) == aid and struct.unpack("<H", mu.mem_read(o + 0x20, 2))[0] == MASK
                 and r8(o + 0x24) == TYPE and r32(o + 0x28) == CAP and r32(o) == vmt)
    check("R: ids 66/67/68, mask 0, type 1, cap 10, one shared VMT copy", good)
    check("R: names", [s for _a, s in asg] == [NAME] * 3 and all(a == o + 8 for (a, _s), o in zip(asg, objs)))
    check("R: Put(1..10, 0) on each cost list",
          sorted(puts) == sorted((r32(o + 0x2C), k, 0) for o in objs for k in range(1, CAP + 1)))
    live = bytes(d[P.va2off(d, VMT_ML - 0x40):P.va2off(d, VMT_ML - 0x40) + VMT_NEG + ML_SLOTS])
    copy = bytes(mu.mem_read(vmt - 0x40, VMT_NEG + ML_SLOTS)) if vmt else b""
    want = bytearray(live)
    struct.pack_into("<I", want, 0, vmt)
    for s in STAT_SLOTS:
        struct.pack_into("<I", want, VMT_NEG + s, A["stat"])
    struct.pack_into("<I", want, VMT_NEG + SLOT_TURN, A["turn"])
    struct.pack_into("<I", want, VMT_NEG + SLOT_LNAME, A["lname"])
    struct.pack_into("<I", want, VMT_NEG - 0x18, CELL_ML)
    check("R: the VMT copy = the live one with self, parent, 4 stats, NewTurn, GetLevelName",
          copy == bytes(want))
    print("\nemulation: %s" % ("ALL PASS" if ok[0] else "FAILURES"))
    return ok[0]


if __name__ == "__main__":
    print("  layout:", ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    print("  ends %08X of %08X" % (max(va + len(b) for _n, va, b in CAVES), SLOT[1]))
    argv = sys.argv[1:]
    if "--emulate" in argv:
        sys.exit(0 if emulate() else 1)
    go(argv)
