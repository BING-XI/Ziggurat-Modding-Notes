#!/usr/bin/env python
r"""
build_ai_end_enchant.py -- AI players spend part of their casting points on unit enchantments at the
end of their turn, on the caster's own party first and then on their units in other armies within the
spell's range.  AoWEPACK.dpl only.

Ported from AoWx 1.37.420 (Inioch, `share9/patch scripts/patch_ai_end_enchant_v1.py` .. `v6.py`,
v6 being the shipped state; AoWx 1.37.434's zone 0x5581D400..0x5581DC4B carries v6 unchanged and
release notes 421-434 change nothing here).  Owner's rulings 2026-11-21: AoWx's enchantments plus
the three without upkeep (Bless, Dwarven Satchels, Martyr's Flame); keep a quarter of the turn-start
mana (AoWx: half), AoWx's other limits; AoWx's casting-point rule; the spell's own range, any map
level.  10-ai-and-structures.md, "AI end-of-turn unit enchantments".

THE RULES
  When an AI player (index >= 1) is about to end its turn, the pass picks at most one cast per call
  of TEndTurnAIPA.Process and returns 1 ("call me again"); the AI controller lets the cast's token
  execute before the next call.  When nothing qualifies, or after MAXCASTS casts this turn, vanilla's
  Process ends the turn.
  Spell: a TUnitSpell the player knows (TPlayerMagicControl.ListSpells mask 6), castable on the map
  ([spell+0xC] bit 0), vanilla AI weight [spell+0x40] != -1, and either a lasting enchantment
  (upkeep [spell+0x1C] > 0, and UPK_DIV x upkeep <= net mana income) or one of NO_UPKEEP_IDS.
  Live 2026-11-21: Fury, Dark Gift, Regeneration, Inspiration, Stone Skin, Enchant Weapon, Liquid
  Form, Static Shield; Bless, Dwarven Satchels, Martyr's Flame.  Enmity of Nine Hells qualifies on
  paper but its ValidTargetUnit refuses every own unit, and only own units are scanned.
  Caster: the leader or a hero (IsClass THero), in a TArmy, Spell Casting (0x34), not channelling
  ([hero+0x84] == 0), [hero+0x25] bit 0x10 clear (AoWx's filter), casting-points max > 0.  After the
  cast it keeps KEEP_PCT % of its maximum casting points when a threat is near, otherwise none.
  Threat: an army within RMAX hexes (square, caster's level) owned by another player (owner >= 1, so
  independents never count; AoWx's v6 tested >= 0 and counted them), not allied (relation != 2), whose
  slowest unit (GetMoves, VMT +0xD4) div HEX_MP + 1, capped RMAX, reaches the caster's hex.
  Mana: after the cast the player keeps max(RES_PCT % of its mana at the start of its turn, S), where
  S = the dearest known spell the AI itself casts (not a TUnitSpell, VMT +0x5C AIPrefetchCastSpell-
  Actions overridden: storms, summons, city and global enchantments; a global enchantment only when
  [spell+0x34] != -1 and its CanActivate (VMT +0x68) passes for the leader, i.e. it is not active yet)
  costing at most mana + N_TURNS x max(net income, 0).  AoWx's S tested [spell+0x40] != -1, which on
  a non-unit spell is another field, so it saved for Town Gate and Call Hero, which the AI never casts.
  CanCastSpellInstantly (which includes CanCastSpell) must pass: the pass never starts a channel.
  Target: phase 0 = casters in the leader's army on their own army, 1 = other casters on their own
  army, 2 = casters in the leader's army on the player's other armies, 3 = other casters on other
  armies; the first phase with a candidate wins.  In phases 2/3 a unit must belong to the player and
  lie within [spell+0x38] hexes of the caster (dHXtoRad, any level; -1 = anywhere), the human rule
  that TUnitSpellTE.Validate re-checks.  The spell's ValidTargetUnit (VMT +0x9C) must accept the unit
  (the enchantment classes refuse a unit that already has it) and its unit type (VMT +0x114) is not 2,
  as in vanilla TUnitSpell.AIRetrieveOptimalTargetUnit.  Rank: the leader first, then the unit's
  GetStrengthMax(dtAll) (+0x40000000 for units in the leader's army in phases 2/3); ties go to the
  higher tier [spell+0x21], then the higher cost.
  The cast is vanilla AIExecuteCastSpellAction's own sequence: TSpell.AICastSpellExpenseMade (the
  budget manager books it), a TUnitSpellTE initialised with the raw cost (build_caster_wallet.py's
  CastingDone hook turns it into CastingMana), owner = the caster's, the target's id, submitted
  through the player's token control.

STATE  (the TEndTurnAIPA instance; created by TAIPlayerControl.SetupProcessPhase(1) at each AI turn's
  Activate and freed when its Process returns 0, so it is fresh every turn, on every peer and after
  every load -- no BSS, nothing saved)
  instance size [VMT-0x1C] 0x55718EC0: 0x14 -> 0x28 (InitInstance zeroes the new bytes).  TAIPlayer-
  Action's fields end at 0x14 (+8 counter, +0xC control, +0x10 phase); TEndTurnAIPA has none of its
  own and no subclass (its class cell 0x55718E9C has one reader, TAoWHSMap.Create's registration).
    +0x14 dword  the player's mana when the turn's actions were set up (cave_setup)
    +0x18 byte   casts this turn
    +0x19 byte   1 = nothing left to cast this turn
    +0x1C dword  the last cast's spell id, +0x20 its caster, +0x24 its target (read by tests only)

HOOKS  (TEndTurnAIPA VMT 0x55718EDC; both slots carry .reloc entries, kept: the new values are in-image)
  size   0x55718EC0  instance size 0x14 -> 0x28
  setup  0x55718F30  VMT +0x54 Setup:   TAIPlayerAction.Setup 0x55733060 -> cave_setup
  proc   0x55718F3C  VMT +0x60 Process: TEndTurnAIPA.Process 0x55734A64 -> cave_core (entry)

CAVES  slot 0x558D8000-0x558D8FFF, exclusive (12-re-toolchain.md section 6.1).  PIC: rel32 calls, and
  a call/pop load delta for the data cells (AoWHSMap 0x558FA040, dtAll 0x558E8044, the TUnitSpellTE
  class cell 0x557233A8) and the class VMTs.
  cave_setup 0x558D8000   replays Setup, stores the mana
  cave_core  0x558D8040   proc (entry), find, scan, thr

RNG: none.  No draw and no hash: every choice is game state, so every peer makes the same casts.

    python3 -B build_scripts/build_ai_end_enchant.py            dry run + state
    python3 -B build_scripts/build_ai_end_enchant.py --apply
    python3 -B build_scripts/build_ai_end_enchant.py --undo     slots, size and slot zone back to vanilla
    python3 -B build_scripts/build_ai_end_enchant.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import aowepack_patch as P
from aowepack_patch import asm, run

# tunables (owner 2026-11-21)
KEEP_PCT = 45          # casting points kept when threatened
RES_PCT = 25           # % of turn-start mana kept (AoWx 50)
MAXCASTS = 12          # casts per AI player per turn
N_TURNS = 6            # savings target: reachable within this many turns of net income
UPK_DIV = 2            # a new upkeep may be at most net income / UPK_DIV
RMAX, HEX_MP = 8, 6    # threat scan half-width; movement points per hex of reach
NO_UPKEEP_IDS = (56, 84, 136)   # Bless, Dwarven Satchels, Martyr's Flame

SLOT = (0x558D8000, 0x558D9000)
CAVE_SETUP, CAVE_CORE = 0x558D8000, 0x558D8040

VMT = 0x55718EDC
SIZE_VA, SETUP_SLOT, PROC_SLOT = VMT - 0x1C, VMT + 0x54, VMT + 0x60
SIZE_OLD, SIZE_NEW = 0x14, 0x28
F_MANA, F_CASTS, F_DONE = 0x14, 0x18, 0x19
F_SPELL, F_CASTER, F_TARGET = 0x1C, 0x20, 0x24
ORIG_SETUP, ORIG_PROC = 0x55733060, 0x55734A64

# data (through the load delta)
MAPVAR, DTALL, UTE_CELL = 0x558FA040, 0x558E8044, 0x557233A8
THERO_VMT, TARMY_VMT, USPELL_VMT = 0x55711FEC, 0x557130EC, 0x55723590
SPELLLIST_VMT, GLOBALSPELL_VMT = 0x55722F54, 0x557EDA18
TSPELL_AIPREFETCH = 0x55779824

# code (rel32)
ISCLASS, OBJFREE, LSTRCLR = 0x557010C0, 0x557010B8, 0x55701140
INTLIST_ADD, GETTOKCTRL, DHXTORAD = 0x55702E74, 0x5570372C, 0x5570266C
GETMAPLEVEL, GETFIELD, GETARMYHS = 0x557020EC, 0x557020DC, 0x55771EB0
RELSTATE, GETUNIT, GETSTRMAX = 0x55754150, 0x5578309C, 0x5577F924
EXPENSE, TE_CREATE, TE_INIT = 0x557797A0, 0x5577A8B8, 0x5577A994
GETHERO, MANAINC, MANAUPK = 0x5578A208, 0x5577C95C, 0x5577C964
SL_CREATE, LISTSPELLS, SL_COUNT, SL_GET = 0x55779FA0, 0x5577D148, 0x5577A034, 0x5577A00C
GETARMY, GETLOC, CASTMANA, CANINSTANT = 0x55750808, 0x5577ED94, 0x557894EC, 0x55789640

SRC_SETUP = f"""
    push ebx
    mov  ebx, eax
    call {ORIG_SETUP:#x}
    push eax
    mov  ecx, [ebx+0xC]
    test ecx, ecx
    jz   s_out
    mov  ecx, [ecx+8]
    test ecx, ecx
    jz   s_out
    mov  ecx, [ecx+0x54]
    test ecx, ecx
    jz   s_out
    mov  ecx, [ecx+0x24]
    mov  [ebx+{F_MANA:#x}], ecx
s_out:
    pop  eax
    pop  ebx
    ret
"""

NOUPK = "\n".join("    cmp  eax, %d\n    je   f_upok" % i for i in NO_UPKEEP_IDS)

# proc: EAX = the action -> AL.  find: EAX player, EDX mana floor, ECX delta -> EAX spell, EDX caster,
# ECX target (EAX 0 = none).  find's frame: -4 player -8 floor -0xC delta -0x10 spell list -0x14 leader
# army -0x18 leader -0x1C phase -0x20 best spell -0x24 best caster -0x28 best unit key -0x2C caster idx
# -0x30 hero count -0x34 best spell key -0x38 spell idx -0x3C spell count -0x40 CP to keep -0x44 CP
# -0x48 string -0x4C best unit -0x50 unit idx -0x54 mana -0x58 net income -0x5C unit count -0x60 spell
# key -0x64 unit -0x68 ValidTargetUnit -0x6C army idx -0x70 army count -0x74 army -0x78 range
# -0x7C/-0x7B/-0x7A caster x/y/level -0x80/-0x7F/-0x7E target x/y/level -0x84 savings target
# -0x88 reach -0x8C bias.  scan runs inside find's frame (EBX player, ESI caster, EDI spell).
SRC_CORE = f"""
proc:
    push ebp
    mov  ebp, esp
    sub  esp, 0x18
    push ebx
    push esi
    push edi
    mov  edi, eax
    call p_anc
p_anc:
    pop  ebx
    sub  ebx, p_anc
    mov  eax, [edi+0xC]
    test eax, eax
    jz   p_orig
    mov  esi, [eax+8]
    test esi, esi
    jz   p_orig
    cmp  byte ptr [esi+0x2C], 0
    jne  p_orig
    movsx eax, byte ptr [esi+0xA6]
    test eax, eax
    jle  p_orig
    cmp  byte ptr [edi+{F_DONE:#x}], 0
    jne  p_orig
    movzx eax, byte ptr [edi+{F_CASTS:#x}]
    cmp  eax, {MAXCASTS}
    jae  p_none
    mov  eax, [edi+{F_MANA:#x}]
    test eax, eax
    jge  p_m1
    xor  eax, eax
p_m1:
    imul eax, eax, {RES_PCT}
    xor  edx, edx
    mov  ecx, 100
    div  ecx
    mov  edx, eax
    mov  ecx, ebx
    mov  eax, esi
    call find
    test eax, eax
    jz   p_none
    mov  [ebp-4], eax
    mov  [ebp-8], edx
    mov  [ebp-0xC], ecx
    inc  byte ptr [edi+{F_CASTS:#x}]
    mov  [edi+{F_CASTER:#x}], edx
    mov  [edi+{F_TARGET:#x}], ecx
    mov  ecx, [eax+0x10]
    mov  [edi+{F_SPELL:#x}], ecx
    push dword ptr [eax+0x1C]
    push 0
    mov  ecx, [eax+0x14]
    call {EXPENSE:#x}
    xor  ecx, ecx
    mov  dl, 1
    mov  eax, [ebx+{UTE_CELL:#x}]
    call {TE_CREATE:#x}
    mov  [ebp-0x10], eax
    push 0
    mov  eax, [ebp-4]
    push dword ptr [eax+0x14]
    mov  edx, [eax+0x10]
    mov  ecx, [ebp-8]
    mov  eax, [ebp-0x10]
    call {TE_INIT:#x}
    mov  eax, [ebp-8]
    mov  al, [eax+0x24]
    mov  edx, [ebp-0x10]
    mov  [edx+0x28], al
    mov  eax, [ebp-0xC]
    mov  edx, [eax+0x18]
    mov  eax, [ebp-0x10]
    mov  eax, [eax+0x20]
    call {INTLIST_ADD:#x}
    mov  eax, [ebp-8]
    movsx edx, byte ptr [eax+0x24]
    mov  eax, [ebx+{MAPVAR:#x}]
    mov  eax, [eax+0x23C]
    call {GETTOKCTRL:#x}
    mov  edx, [ebp-0x10]
    mov  ecx, [eax]
    call dword ptr [ecx+0x10]
    mov  eax, [ebp-0x10]
    mov  edx, [eax]
    call dword ptr [edx+0x2C]
    mov  al, 1
    jmp  p_ret
p_none:
    mov  byte ptr [edi+{F_DONE:#x}], 1
p_orig:
    mov  eax, edi
    call {ORIG_PROC:#x}
p_ret:
    pop  edi
    pop  esi
    pop  ebx
    mov  esp, ebp
    pop  ebp
    ret

find:
    push ebp
    mov  ebp, esp
    sub  esp, 0x98
    push ebx
    push esi
    push edi
    mov  [ebp-4], eax
    mov  [ebp-8], edx
    mov  [ebp-0xC], ecx
    xor  eax, eax
    mov  [ebp-0x10], eax
    mov  [ebp-0x20], eax
    mov  [ebp-0x24], eax
    mov  [ebp-0x34], eax
    mov  [ebp-0x48], eax
    mov  [ebp-0x4C], eax
    mov  [ebp-0x84], eax
    mov  dword ptr [ebp-0x28], -1
    mov  ebx, [ebp-4]
    mov  eax, [ebx+0xD4]
    test eax, eax
    jz   f_nl
    push eax
    mov  ecx, [ebp-0xC]
    lea  edx, [ecx+{THERO_VMT:#x}]
    call {ISCLASS:#x}
    test al, al
    pop  eax
    jnz  f_nl
    xor  eax, eax
f_nl:
    mov  [ebp-0x18], eax
    xor  edx, edx
    test eax, eax
    jz   f_la
    mov  edx, [eax+4]
f_la:
    mov  [ebp-0x14], edx
    mov  eax, [ebx+0x54]
    test eax, eax
    jz   f_out
    mov  eax, [eax+0x24]
    mov  [ebp-0x54], eax
    mov  eax, [ebx+0x54]
    call {MANAINC:#x}
    mov  [ebp-0x58], eax
    mov  eax, [ebx+0x54]
    call {MANAUPK:#x}
    sub  [ebp-0x58], eax
    mov  ecx, [ebp-0xC]
    lea  eax, [ecx+{SPELLLIST_VMT:#x}]
    mov  dl, 1
    call {SL_CREATE:#x}
    mov  [ebp-0x10], eax
    lea  edx, [ebp-0x10]
    mov  eax, [ebx+0x54]
    mov  cl, 6
    call {LISTSPELLS:#x}
    mov  eax, [ebp-0x10]
    call {SL_COUNT:#x}
    mov  [ebp-0x3C], eax
    xor  edx, edx
    mov  eax, [ebx+0x80]
    test eax, eax
    jz   f_hc
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    mov  edx, eax
f_hc:
    mov  [ebp-0x30], edx

    mov  eax, [ebp-0x58]
    test eax, eax
    jge  f_r1
    xor  eax, eax
f_r1:
    imul eax, eax, {N_TURNS}
    add  eax, [ebp-0x54]
    mov  [ebp-0x88], eax
    mov  dword ptr [ebp-0x38], 0
f_sv:
    mov  eax, [ebp-0x38]
    cmp  eax, [ebp-0x3C]
    jge  f_svd
    mov  edx, eax
    mov  eax, [ebp-0x10]
    call {SL_GET:#x}
    test eax, eax
    jz   f_svn
    mov  edi, eax
    mov  ecx, [ebp-0xC]
    lea  edx, [ecx+{USPELL_VMT:#x}]
    call {ISCLASS:#x}
    test al, al
    jnz  f_svn
    mov  eax, [edi]
    mov  eax, [eax+0x5C]
    sub  eax, [ebp-0xC]
    cmp  eax, {TSPELL_AIPREFETCH:#x}
    je   f_svn
    mov  eax, [edi+0x14]
    test eax, eax
    jle  f_svn
    cmp  eax, [ebp-0x88]
    jg   f_svn
    cmp  eax, [ebp-0x84]
    jle  f_svn
    mov  eax, edi
    mov  ecx, [ebp-0xC]
    lea  edx, [ecx+{GLOBALSPELL_VMT:#x}]
    call {ISCLASS:#x}
    test al, al
    jz   f_svt
    cmp  dword ptr [edi+0x34], -1
    je   f_svn
    mov  edx, [ebp-0x18]
    test edx, edx
    jz   f_svt
    lea  ecx, [ebp-0x48]
    mov  eax, edi
    mov  esi, [eax]
    call dword ptr [esi+0x68]
    push eax
    lea  eax, [ebp-0x48]
    call {LSTRCLR:#x}
    pop  eax
    test al, al
    jz   f_svn
f_svt:
    mov  eax, [edi+0x14]
    mov  [ebp-0x84], eax
f_svn:
    inc  dword ptr [ebp-0x38]
    jmp  f_sv
f_svd:
    mov  eax, [ebp-0x84]
    cmp  eax, [ebp-8]
    jle  f_ph0
    mov  [ebp-8], eax
f_ph0:
    mov  dword ptr [ebp-0x1C], 0
f_phase:
    mov  dword ptr [ebp-0x2C], -1
f_caster:
    mov  eax, [ebp-0x2C]
    cmp  eax, -1
    jne  f_hero
    mov  eax, [ebp-0x18]
    jmp  f_gotc
f_hero:
    cmp  eax, [ebp-0x30]
    jge  f_pend
    mov  edx, eax
    mov  eax, [ebx+0x80]
    call {GETHERO:#x}
    cmp  eax, [ebp-0x18]
    je   f_cnext
f_gotc:
    test eax, eax
    jz   f_cnext
    mov  esi, eax
    mov  ecx, [ebp-0xC]
    lea  edx, [ecx+{THERO_VMT:#x}]
    call {ISCLASS:#x}
    test al, al
    jz   f_cnext
    mov  eax, [esi+4]
    test eax, eax
    jz   f_cnext
    mov  ecx, [ebp-0x14]
    test dword ptr [ebp-0x1C], 1
    jnz  f_ph1
    test ecx, ecx
    jz   f_cnext
    cmp  eax, ecx
    jne  f_cnext
    jmp  f_phok
f_ph1:
    test ecx, ecx
    jz   f_phok
    cmp  eax, ecx
    je   f_cnext
f_phok:
    mov  ecx, [ebp-0xC]
    lea  edx, [ecx+{TARMY_VMT:#x}]
    call {ISCLASS:#x}
    test al, al
    jz   f_cnext
    cmp  dword ptr [esi+0x84], 0
    jne  f_cnext
    test byte ptr [esi+0x25], 0x10
    jnz  f_cnext
    mov  eax, esi
    mov  edx, 0x34
    mov  ecx, [eax]
    call dword ptr [ecx+0x148]
    test al, al
    jz   f_cnext
    mov  eax, esi
    mov  edx, [eax]
    call dword ptr [edx+0x128]
    movsx eax, al
    test eax, eax
    jle  f_cnext
    imul eax, eax, {KEEP_PCT}
    cdq
    mov  ecx, 100
    idiv ecx
    mov  [ebp-0x40], eax
    mov  eax, esi
    mov  edx, [ebp-4]
    mov  ecx, [ebp-0xC]
    call thr
    test eax, eax
    jnz  f_thr
    mov  dword ptr [ebp-0x40], 0
f_thr:
    movsx eax, byte ptr [esi+0x80]
    mov  [ebp-0x44], eax
    cmp  dword ptr [ebp-0x1C], 2
    jl   f_nloc
    lea  eax, [ebp-0x7A]
    push eax
    lea  ecx, [ebp-0x7B]
    lea  edx, [ebp-0x7C]
    mov  eax, esi
    call {GETLOC:#x}
f_nloc:
    mov  dword ptr [ebp-0x38], 0
f_spell:
    mov  eax, [ebp-0x38]
    cmp  eax, [ebp-0x3C]
    jge  f_cnext
    mov  edx, eax
    mov  eax, [ebp-0x10]
    call {SL_GET:#x}
    test eax, eax
    jz   f_snext
    mov  edi, eax
    mov  ecx, [ebp-0xC]
    lea  edx, [ecx+{USPELL_VMT:#x}]
    call {ISCLASS:#x}
    test al, al
    jz   f_snext
    test byte ptr [edi+0xC], 1
    jz   f_snext
    cmp  dword ptr [edi+0x40], -1
    je   f_snext
    mov  eax, [edi+0x1C]
    test eax, eax
    jle  f_noupk
    imul eax, eax, {UPK_DIV}
    cmp  eax, [ebp-0x58]
    jg   f_snext
    jmp  f_upok
f_noupk:
    mov  eax, [edi+0x10]
{NOUPK}
    jmp  f_snext
f_upok:
    mov  eax, esi
    mov  edx, edi
    call {CASTMANA:#x}
    mov  ecx, [ebp-0x44]
    sub  ecx, eax
    cmp  ecx, [ebp-0x40]
    jl   f_snext
    mov  ecx, [ebp-0x54]
    sub  ecx, eax
    cmp  ecx, [ebp-8]
    jl   f_snext
    lea  eax, [ebp-0x48]
    push eax
    mov  ecx, [edi+0x14]
    mov  edx, [edi+0x10]
    mov  eax, esi
    call {CANINSTANT:#x}
    push eax
    lea  eax, [ebp-0x48]
    call {LSTRCLR:#x}
    pop  eax
    test al, al
    jz   f_snext
    movzx eax, byte ptr [edi+0x21]
    shl  eax, 16
    mov  ecx, [edi+0x14]
    and  ecx, 0xFFFF
    or   eax, ecx
    mov  [ebp-0x60], eax
    mov  eax, [edi]
    mov  eax, [eax+0x9C]
    mov  [ebp-0x68], eax
    mov  eax, [edi+0x38]
    mov  [ebp-0x78], eax
    cmp  dword ptr [ebp-0x1C], 2
    jge  f_other
    mov  eax, [esi+4]
    mov  [ebp-0x74], eax
    mov  dword ptr [ebp-0x8C], 0
    call scan
    jmp  f_snext
f_other:
    mov  eax, [ebx+0x28]
    test eax, eax
    jz   f_snext
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    mov  [ebp-0x70], eax
    mov  dword ptr [ebp-0x6C], 0
f_army:
    mov  edx, [ebp-0x6C]
    cmp  edx, [ebp-0x70]
    jge  f_snext
    mov  eax, [ebx+0x28]
    call {GETARMY:#x}
    test eax, eax
    jz   f_anext
    cmp  eax, [esi+4]
    je   f_anext
    mov  [ebp-0x74], eax
    xor  ecx, ecx
    cmp  eax, [ebp-0x14]
    jne  f_bias
    mov  ecx, 0x40000000
f_bias:
    mov  [ebp-0x8C], ecx
    call scan
f_anext:
    inc  dword ptr [ebp-0x6C]
    jmp  f_army
f_snext:
    inc  dword ptr [ebp-0x38]
    jmp  f_spell
f_cnext:
    inc  dword ptr [ebp-0x2C]
    jmp  f_caster
f_pend:
    cmp  dword ptr [ebp-0x20], 0
    jne  f_done
    inc  dword ptr [ebp-0x1C]
    cmp  dword ptr [ebp-0x1C], 4
    jl   f_phase
f_done:
    mov  eax, [ebp-0x10]
    call {OBJFREE:#x}
f_out:
    mov  eax, [ebp-0x20]
    mov  edx, [ebp-0x24]
    mov  ecx, [ebp-0x4C]
    pop  edi
    pop  esi
    pop  ebx
    mov  esp, ebp
    pop  ebp
    ret

scan:
    mov  eax, [ebp-0x74]
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    mov  [ebp-0x5C], eax
    mov  dword ptr [ebp-0x50], 0
u_loop:
    mov  eax, [ebp-0x50]
    cmp  eax, [ebp-0x5C]
    jge  u_ret
    mov  edx, eax
    mov  eax, [ebp-0x74]
    call {GETUNIT:#x}
    test eax, eax
    jz   u_next
    mov  [ebp-0x64], eax
    cmp  dword ptr [ebp-0x1C], 2
    jl   u_valid
    mov  cl, [eax+0x24]
    cmp  cl, [ebx+0xA6]
    jne  u_next
    cmp  dword ptr [ebp-0x78], -1
    je   u_valid
    lea  ecx, [ebp-0x7E]
    push ecx
    lea  ecx, [ebp-0x7F]
    lea  edx, [ebp-0x80]
    call {GETLOC:#x}
    movzx eax, byte ptr [ebp-0x7F]
    push eax
    movzx ecx, byte ptr [ebp-0x80]
    movzx edx, byte ptr [ebp-0x7B]
    movzx eax, byte ptr [ebp-0x7C]
    call {DHXTORAD:#x}
    cmp  eax, [ebp-0x78]
    jg   u_next
u_valid:
    mov  ecx, [ebp-0x64]
    mov  edx, esi
    mov  eax, edi
    call dword ptr [ebp-0x68]
    test al, al
    jz   u_next
    mov  eax, [ebp-0x64]
    mov  edx, [eax]
    call dword ptr [edx+0x114]
    cmp  al, 2
    je   u_next
    mov  eax, [ebp-0x64]
    cmp  eax, [ebp-0x18]
    jne  u_str
    mov  eax, 0x7FFFFFFF
    jmp  u_key
u_str:
    mov  ecx, [ebp-0xC]
    mov  dx, word ptr [ecx+{DTALL:#x}]
    call {GETSTRMAX:#x}
    test eax, eax
    jge  u_s1
    xor  eax, eax
u_s1:
    cmp  eax, 0x3FFFFFFF
    jbe  u_s2
    mov  eax, 0x3FFFFFFF
u_s2:
    add  eax, [ebp-0x8C]
u_key:
    cmp  eax, [ebp-0x28]
    jl   u_next
    jg   u_take
    mov  ecx, [ebp-0x60]
    cmp  ecx, [ebp-0x34]
    jbe  u_next
u_take:
    mov  [ebp-0x28], eax
    mov  eax, [ebp-0x60]
    mov  [ebp-0x34], eax
    mov  [ebp-0x20], edi
    mov  [ebp-0x24], esi
    mov  eax, [ebp-0x64]
    mov  [ebp-0x4C], eax
u_next:
    inc  dword ptr [ebp-0x50]
    jmp  u_loop
u_ret:
    ret

thr:
    push ebx
    push esi
    push edi
    push ebp
    sub  esp, 0x30
    mov  ebp, ecx
    mov  esi, eax
    movzx eax, byte ptr [edx+0xA6]
    mov  [esp+0x1C], eax
    mov  eax, [ebp+{MAPVAR:#x}]
    test eax, eax
    jz   t_no
    mov  edx, [eax+0x140]
    test edx, edx
    jz   t_no
    mov  [esp+0x18], edx
    mov  eax, [eax+0x10]
    mov  [esp+0x20], eax
    mov  dword ptr [esp+0x2C], 0
    lea  eax, [esp+0x2E]
    lea  ecx, [esp+0x2D]
    lea  edx, [esp+0x2C]
    push eax
    mov  eax, esi
    call {GETLOC:#x}
    movzx eax, byte ptr [esp+0x2C]
    mov  [esp], eax
    movzx eax, byte ptr [esp+0x2D]
    mov  [esp+4], eax
    movzx eax, byte ptr [esp+0x2E]
    mov  [esp+8], eax
    mov  eax, [esp+0x20]
    test eax, eax
    jz   t_no
    mov  edx, [esp+8]
    call {GETMAPLEVEL:#x}
    test eax, eax
    jz   t_no
    mov  [esp+0xC], eax
    mov  dword ptr [esp+0x10], {-RMAX}
t_dy:
    mov  dword ptr [esp+0x14], {-RMAX}
t_dx:
    mov  edx, [esp]
    add  edx, [esp+0x14]
    js   t_nx
    mov  eax, [esp+0xC]
    cmp  edx, [eax+0xC]
    jge  t_nx
    mov  ecx, [esp+4]
    add  ecx, [esp+0x10]
    js   t_nx
    cmp  ecx, [eax+0x10]
    jge  t_nx
    call {GETFIELD:#x}
    test eax, eax
    jz   t_nx
    call {GETARMYHS:#x}
    test eax, eax
    jz   t_nx
    mov  eax, [eax+0x1C]
    test eax, eax
    jz   t_nx
    mov  [esp+0x20], eax
    movsx ecx, byte ptr [eax+0x12]
    test ecx, ecx
    jle  t_nx
    cmp  ecx, [esp+0x1C]
    je   t_nx
    mov  edx, [esp+0x1C]
    mov  eax, [esp+0x18]
    call {RELSTATE:#x}
    cmp  al, 2
    je   t_nx
    mov  dword ptr [esp+0x24], 0
    mov  dword ptr [esp+0x28], 0x7F
t_u:
    mov  eax, [esp+0x20]
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    cmp  [esp+0x24], eax
    jge  t_ud
    mov  eax, [esp+0x20]
    mov  edx, [esp+0x24]
    call {GETUNIT:#x}
    inc  dword ptr [esp+0x24]
    test eax, eax
    jz   t_u
    mov  edx, [eax]
    call dword ptr [edx+0xD4]
    movsx eax, al
    cmp  eax, [esp+0x28]
    jge  t_u
    mov  [esp+0x28], eax
    jmp  t_u
t_ud:
    mov  eax, [esp+0x28]
    test eax, eax
    jge  t_r
    xor  eax, eax
t_r:
    cdq
    mov  ecx, {HEX_MP}
    idiv ecx
    inc  eax
    cmp  eax, {RMAX}
    jle  t_r2
    mov  eax, {RMAX}
t_r2:
    mov  ecx, [esp+0x14]
    test ecx, ecx
    jge  t_a1
    neg  ecx
t_a1:
    cmp  ecx, eax
    jg   t_nx
    mov  ecx, [esp+0x10]
    test ecx, ecx
    jge  t_a2
    neg  ecx
t_a2:
    cmp  ecx, eax
    jg   t_nx
    mov  eax, 1
    jmp  t_ret
t_nx:
    inc  dword ptr [esp+0x14]
    cmp  dword ptr [esp+0x14], {RMAX}
    jle  t_dx
    inc  dword ptr [esp+0x10]
    cmp  dword ptr [esp+0x10], {RMAX}
    jle  t_dy
t_no:
    xor  eax, eax
t_ret:
    add  esp, 0x30
    pop  ebp
    pop  edi
    pop  esi
    pop  ebx
    ret
"""


def core():
    blob = asm(SRC_CORE, CAVE_CORE)
    # the anchor: `call p_anc / p_anc: pop ebx / sub ebx, p_anc` must subtract its own link VA
    k = blob.find(b"\xE8\x00\x00\x00\x00\x5B\x81\xEB")
    assert k >= 0 and blob.find(b"\xE8\x00\x00\x00\x00\x5B", k + 1) < 0, "anchor not found once"
    assert struct.unpack_from("<I", blob, k + 8)[0] == CAVE_CORE + k + 5, "anchor arithmetic"
    return blob


CAVES = [("cave_setup", CAVE_SETUP, asm(SRC_SETUP, CAVE_SETUP)),
         ("cave_core", CAVE_CORE, core())]
HOOKS = [(SIZE_VA, struct.pack("<I", SIZE_OLD), struct.pack("<I", SIZE_NEW)),
         (SETUP_SLOT, struct.pack("<I", ORIG_SETUP), struct.pack("<I", CAVE_SETUP)),
         (PROC_SLOT, struct.pack("<I", ORIG_PROC), struct.pack("<I", CAVE_CORE))]

if __name__ == "__main__":
    print("  KEEP_PCT %d  RES_PCT %d  MAXCASTS %d  N_TURNS %d  UPK_DIV %d  RMAX %d  HEX_MP %d  no-upkeep ids %s"
          % (KEEP_PCT, RES_PCT, MAXCASTS, N_TURNS, UPK_DIV, RMAX, HEX_MP, NO_UPKEEP_IDS))
    print("  cave_core %d B (slot ends %08X)" % (len(CAVES[1][2]), CAVE_CORE + len(CAVES[1][2])))
    run("build_ai_end_enchant", HOOKS, CAVES, SLOT, [], reloc_ok=(SETUP_SLOT, PROC_SLOT))
