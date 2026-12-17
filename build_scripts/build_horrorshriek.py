#!/usr/bin/env python3
r"""
build_horrorshriek.py -- Horror Shriek (ability 0xD0): a breath weapon that deals no damage.  Each
unit the cone covers may panic, rolling 15 against Resistance as Cause Fear's victims do.  It
cannot affect Fearless units, machines, structures, or a unit that has Horror Shriek itself.
AoWEPACK.dpl + AoWTCPCK.dpl (both combat systems).
Owner's design 2026-12-13: "Type: Breath Weapon, like the other breath weapons.  Affects: Anything
other than units with Fearless, or Machine type units, or structures, or units with Horror Shriek
ability themselves.  Effects: applies Panicked on successful RES roll against 15.  Levelup cost: 8.
Levelup Chance: 0 for most races, except Undead (25%).  Column in levelup: same as other magic
attacks like Magic Bolts."

HOW IT RUNS
    The Dread Aura machinery (build_dreadaura.py), on a breath.  The five breaths are one class,
    TBreathAbility; each is one object made by the breath ctor 0x5576EE84 (EAX id, EDX name, CL
    element, one stack argument the ctor never reads).  This script registers a sixth at Gas
    Breath's `call RegisterAbility` (R) -> cave_reg: replay, the ctor, then figures 15 / 0 damage
    / no damage type, then a run-time copy of the class VMT (0x40 + 0x120 bytes, self pointer,
    parent cell [VMT-0x18] := TBreathAbility's) with five slots repointed, then RegisterAbility.
    So the cone, the range band, the aiming path and the sounds are the breaths' own.
    No damage type: with one, vanilla's own code would strike every unit in the cone for damage.
    The strike (both systems go through TRangedAttackAbility.CreateRangedAttackCA):
      G 0x5576EB54  `mov esi,[eax] / call [esi+0x68]` (the action's Generate) -> cave_gen.  Any
        other ability: replay.  Horror Shriek: fill the action as Generate would for 0 damage
        (ids, damage 0, landings 0, types 0), then -- if the target is eligible -- RES through the
        combat object's +0x74 (Thaumaturgy's window, below) and `call 0x5589B000` with EAX = 15 -
        RES, EDX = RES: Cause Fear's log entry in build_combatlog_strikes.py (one HitRole,
        clamp(50 + 5 x diff, 10, 90) %, "panicked N% vs res R - landed|resisted" in a manual
        battle's log).  On AL: landings |= 0x200.  ReadWrite logs the landings word, so a replayed
        battle lands exactly what the first one did.
      eligible (cave_ok): a TCombatUnit (so not a wall or a structure), alive, not Panicked (combat
        +0xA8 GetAbilityEnabled 0x6C), not cleared by the Fearless helper 0x5582C000 (Fearless, or
        a leader with Leadership IV), not a holder of 0xD0, and its strategic unit [+0x4C] is not a
        machine (unit VMT +0x114 GetUnitType = 2).
      X 0x55729D5F  TDamageCA.Execute, `mov dx,[ebx+0x13] / mov eax,esi` -> cave_exec: landings
        0x200 alone -> ExpandAbility(0x6C) on the strategic unit (as Dread Aura and vanilla Cause
        Fear), then the epilogue; anything else: replay (vanilla's ExecuteDamageEffects, which
        reads the low byte only -- no damage type uses bit 9).
      F 0x5576F122  TBreathAbility.fcExecuteCombatCommand's candidate filter (auto-resolve strikes
        1-2 random units beside the aimed one) -> cave_filter: a breath with no damage type takes
        cave_ok(candidate) instead of the immunity test, else replay.
    There is no to-hit roll and no damage roll: the only draw is the panic roll.
RNG   one HitRole per eligible unit in the cone (raw draw, gated only on replicated state) --
      P2 COMBAT RAW.  auto-resolve: after TCombat.Execute's re-anchor; manual: after the TE's
      reseed (build_replay_turnseed.py), as any breath's strike.

WHAT THE AIs ARE TOLD (the VMT copy; vanilla's functions, called with the figures swapped)
    +0xE4/+0xEC fc/tcGetDamageValueEx (what auto-resolve's fcPrefetchCombatCommands and the
    tactical EvalHex read): 0 for a target cave_ok rejects -- so no AI shrieks at a unit it cannot
    panic --; otherwise TBreathAbility's own value, computed as a 14 attack / 11 damage fire breath
    (TBreathAbility.Create's figures, the dword [self+0x29] := 0x00010E0B for the call) with the
    reported damage types cleared.  +0xE0 GetOffensiveStrength, +0xDC/+0xD8 GetDamageValue(Ex):
    the same swap.  The owner's figures 15 / 0 are what the card shows; a 0-damage attack is
    worth 0 to vanilla's arithmetic, so this proxy is a choice -- see "UNPROVEN".

THAUMATURGY  the RES read `mov eax,ebx / mov edx,[eax] / call [edx+0x74]` at THAUM_SITE is
    thaum_chain.SITES' res_ebx_esi window (T = EBX the enemy, S = ESI the holder), as Dread
    Aura's.  build_thaumaturgy.py writes it; this script accepts it (TC.accept).

TACTICAL MODULE (AoWTCPCK.dpl)
      C 0x00469510  AbilTypes[0xD0] 00 -> 05: the breaths' kind (Flame Throwing's): the cone, 20
                   strikes, the breath sound.
      M 0x0042724B  MakeAbilPath's rung `add eax,-0x1B / sub eax,5` (EAX = id - 0x3B) -> cave_arc:
                   Horror Shriek takes the breaths' exit 0x42730A (no walk path), else replay.
      A 0x00417607  TCAI.CheckUnit's rung `add eax,-0x17 / sub eax,5` (EAX = id - 0x3F) -> cave_ai:
                   the breaths' exit 0x4176B8, else replay.
      P 0x0041DE79  CalculateRangedPath's `sub eax,0x1E / je` -> cave_sel: the breaths' exit
                   0x41DE8F (the cone preview), else replay.
      V 0x40C71B    the landing effect ladder's rung `add eax,-0x22 / sub eax,5` (EAX = id - 0x34)
                   -> cave_vis: the breaths' exit 0x40C727, which posts effect 0x31012 with the
                   ability id (the cone's art, from the Ability.pfs record); else replay to
                   0x40C721.  Without this rung a manual battle strikes correctly and shows
                   nothing: the landing effect is keyed on the ability id, not on the kind.
    LADDERs 0xD1.  Record: build_horrorshriek_pfs.py (key 218: cost 8, Black Breath's sound and art).
    Hero level-up: Ranged column (herodlg_cats.py 208, with Magic Bolts), 0 % offers, Undead 25 %
    (heroskill_races.json 208).  Holders: the owner, in the editor.
    Applied 2026-12-13; launch-proved the same day, game and editor.  Not run in a battle.

COUPLINGS (forward hazards)
  * build_combatlog_strikes.py owns the entry 0x5589B000 cave_gen calls: undo this script first.
  * build_leadership_fearless.py owns the helper 0x5582C000 (checked byte for byte here).
  * build_thaumaturgy.py: undo it first, then this script, then re-apply it.
  * tactical V sits between build_threads_tc.py's hook (ends 0x40C71A) and build_flamingskull.py's
    (starts 0x40C721); it replays the six vanilla bytes between them and needs neither applied.

UNPROVEN (launch test only; nothing here has run in a battle)
  * that 20 strikes of a no-damage action animate as a breath should, and that the panic icon
    follows ExpandAbility here as it does for Dread Aura;
  * the AI proxy above: whether the AIs weigh a 15-vs-RES panic as heavily as a 14/11 breath;
  * auto-resolve beside the aimed unit takes 1-2 random eligible neighbours, as any breath's.
  Not done, by choice: GetUnitIndexAIPriority's day-20 recruit list names six abilities only.

Slots 0x558AE800-0x558AEFFF (engine) and 0x00466800-0x00466900 (tactical), both exclusive; every
cave pinned (E_AT, T_AT).  PIC in the engine's module: no .reloc entry is needed, the VMT copy is
made at run time.  Surgical --undo.

    python build_scripts/build_horrorshriek.py            dry run + state
    python build_scripts/build_horrorshriek.py --apply
    python build_scripts/build_horrorshriek.py --undo
    python build_scripts/build_horrorshriek.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run, jmp_to
from piccave import pic, ansistr
import thaum_chain as TC                         # build_thaumaturgy.py calls in from cave_gen

SHRIEK, NAME = 0xD0, "Horror Shriek"
PANICKED, FEARLESS = 0x6C, 0x43
ATTACK, DAMAGE, TYPES = 15, 0, 0                 # the card's figures: no to-hit, no damage
MARK = 0x0200                                    # the action's landings word: bit 9 = panicked
NOMINAL = 0x00010E0B                             # damage 11, attack 14, fire: TBreathAbility.Create
KIND = 5                                         # AbilTypes: the breaths'

EPACK = os.path.join(P.GAME, "AoWEPACK.dpl")
TCPCK = os.path.join(P.GAME, "AoWTCPCK.dpl")

# ---- engine
E_SLOT = (0x558AE800, 0x558AF000)
E_AT = {"cave_ok": 0x558AE800, "cave_reg": 0x558AE880, "cave_gen": 0x558AE980, "cave_exec": 0x558AEA00,
        "cave_filter": 0x558AEA80, "cave_tcdv": 0x558AEB00, "cave_fcdv": 0x558AEC00, "cave_str": 0x558AED00,
        "cave_gdvx": 0x558AED80, "cave_gdv": 0x558AEE00}
R_SITE, G_SITE, G_RESUME = 0x5576F516, 0x5576EB54, 0x5576EB59
X_SITE, X_RESUME, X_DONE = 0x55729D5F, 0x55729D65, 0x55729D6D
F_SITE, F_RESUME = 0x5576F122, 0x5576F12B
REGISTER, BREATH_CTOR, GETMEM = 0x55750238, 0x5576EE84, 0x55701008
ISCLASS = 0x557010C0
CELL_BREATH, VMT_TCOMBATUNIT = 0x5571EBCC, 0x55715A94
VMT_NEG, VMT_SLOTS = 0x40, 0x120
VMT_WANT = {0xD8: 0x5576E764, 0xDC: 0x5576E7FC, 0xE0: 0x5576EED4, 0xE4: 0x5576EF38, 0xEC: 0x5576F1CC}
RANGED_GDV, RANGED_GDVX, RANGED_FCDV = 0x5576E764, 0x5576E7FC, 0x5576E8D4
BREATH_STR, BREATH_FCDV = 0x5576EED4, 0x5576EF38
FEAR_HELPER, PANIC_ROLL, EXPANDABILITY = 0x5582C000, 0x5589B000, 0x5574F5B4
UNIT_VMTS = (0x55710CAC, 0x55711FEC, 0x55712238, 0x55712A54)   # TUnit THero TLeader TAdjustableUnit
V_EXPANDABILITY = 0x94
CTORS_FIGURES = bytes.fromhex("c6462a0ec646290b")           # TBreathAbility.Create: attack 14, damage 11
THAUM_BYTES = bytes.fromhex("89d88b10ff5274")
G_VAN = bytes.fromhex("8b30ff5668")
X_VAN = bytes.fromhex("668b53138bc6")
F_VAN = bytes.fromhex("8b1424f7d06623422b")
# byte-for-byte what these caves rely on in other scripts' caves (as build_dreadaura.py)
FEAR_HELPER_BYTES = bytes.fromhex(
    "5389c38b08ff91a800000084c0752089d88b08ff91b800000085c07419ba2e0000008b08ff9144010000"
    "83f8047c07b8010000005bc331c05bc3")                  # build_leadership_fearless.py
PANIC_ENTRY_BYTES = bytes.fromhex("e96b010000")          # build_combatlog_strikes.py: jmp 0x5589B170
PANIC_BODY_BYTES = bytes.fromhex("535689c389d6e81dace8ff506a00535650e83affffff585e5bc3")
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))

# ---- tactical
T_SLOT = (0x00466800, 0x00466900)
T_AT = {"cave_arc": 0x00466800, "cave_ai": 0x00466820, "cave_sel": 0x00466840, "cave_vis": 0x00466860}
ABILTYPES = 0x00469440
C_SITE = ABILTYPES + SHRIEK
M_SITE, M_VAN, M_EXIT, M_RESUME = 0x0042724B, bytes.fromhex("83c0e583e805"), 0x0042730A, 0x00427251
A_SITE, A_VAN, A_EXIT, A_RESUME = 0x00417607, bytes.fromhex("83c0e983e805"), 0x004176B8, 0x0041760D
P_SITE, P_VAN, P_EXIT, P_RESUME = 0x0041DE79, bytes.fromhex("83e81e7411"), 0x0041DE8F, 0x0041DE7E
V_SITE, V_VAN, V_EXIT, V_NEXT = 0x0040C71B, bytes.fromhex("83c0de83e805"), 0x0040C727, 0x0040C721
ABILTYPES_REF = 0x0041EC66                              # `mov al,[eax+0x469440]`: the table moved here
CEIL_SITES = {"EvalBattle": 0x00418A76, "combat panel": 0x0042354D}


def build_ok(va):
    """AL = the combat object in EAX may be panicked by Horror Shriek."""
    src = f"""
        push ebx
        mov  ebx, eax
        xor  ah, ah
        test ebx, ebx
        je   ok_out
        push esi
        {{ANC}}
        lea  edx, [esi + {{TCU}}]
        mov  eax, ebx
        call {ISCLASS:#x}
        pop  esi
        test al, al
        je   ok_out
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        je   ok_out
        mov  eax, ebx
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  ok_out
        mov  edx, {FEARLESS:#x}
        mov  eax, ebx
        call {FEAR_HELPER:#x}
        test al, al
        jne  ok_out
        mov  eax, ebx
        mov  edx, {SHRIEK:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  ok_out
        mov  eax, dword ptr [ebx + 0x4c]
        test eax, eax
        je   ok_out
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x114]
        cmp  al, 2
        je   ok_out
        mov  ah, 1
    ok_out:
        mov  al, ah
        pop  ebx
        ret
    """
    return pic(src, va, "esi", {"TCU": VMT_TCOMBATUNIT})


def build_reg(va):
    src = f"""
        call {REGISTER:#x}
        push ebx
        push esi
        push edi
        {{ANC}}
        push eax
        push -1
        lea  edx, [eax + {{NAME}}]
        xor  ecx, ecx
        mov  eax, {SHRIEK:#x}
        call {BREATH_CTOR:#x}
        push eax
        mov  esi, eax
        mov  word ptr [esi + 0x2b], {TYPES:#x}
        mov  byte ptr [esi + 0x2a], {ATTACK:#x}
        mov  byte ptr [esi + 0x29], {DAMAGE:#x}
        mov  eax, {VMT_NEG + VMT_SLOTS:#x}
        call {GETMEM:#x}
        mov  edi, eax
        pop  esi
        push esi
        mov  esi, dword ptr [esi]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + VMT_SLOTS) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        lea  edx, [eax + {VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        mov  ecx, dword ptr [esp + 4]
        lea  esi, [ecx + {{GDV}}]
        mov  dword ptr [edx + 0xd8], esi
        lea  esi, [ecx + {{GDVX}}]
        mov  dword ptr [edx + 0xdc], esi
        lea  esi, [ecx + {{STR}}]
        mov  dword ptr [edx + 0xe0], esi
        lea  esi, [ecx + {{FCDV}}]
        mov  dword ptr [edx + 0xe4], esi
        lea  esi, [ecx + {{TCDV}}]
        mov  dword ptr [edx + 0xec], esi
        lea  esi, [ecx + {{BREATH}}]
        mov  dword ptr [edx - 0x18], esi
        pop  eax
        mov  dword ptr [eax], edx
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER:#x}
        pop  eax
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "eax", {"NAME": ("TAIL", 8), "GDV": E_AT["cave_gdv"], "GDVX": E_AT["cave_gdvx"],
                                "STR": E_AT["cave_str"], "FCDV": E_AT["cave_fcdv"], "TCDV": E_AT["cave_tcdv"],
                                "BREATH": CELL_BREATH}, ansistr(NAME))


def build_gen(va):
    src = f"""
        cmp  dword ptr [ebx + 0xc], {SHRIEK:#x}
        jne  g_van
        push ebx
        push esi
        push edi
        mov  edi, eax
        mov  ebx, ecx
        mov  al, byte ptr [esi + 0xc]
        mov  byte ptr [edi + 0xd], al
        mov  al, byte ptr [ebx + 0xc]
        mov  byte ptr [edi + 0xe], al
        mov  byte ptr [edi + 0x10], {DAMAGE:#x}
        mov  word ptr [edi + 0x11], {TYPES:#x}
        mov  word ptr [edi + 0x13], 0
        mov  eax, ebx
        call {E_AT["cave_ok"]:#x}
        test al, al
        je   g_out
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx edx, al
        mov  eax, {ATTACK:#x}
        sub  eax, edx
        call {PANIC_ROLL:#x}
        test al, al
        je   g_out
        or   word ptr [edi + 0x13], {MARK:#x}
    g_out:
        pop  edi
        pop  esi
        pop  ebx
        jmp  {G_RESUME:#x}
    g_van:
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0x68]
        jmp  {G_RESUME:#x}
    """
    return asm(src, va)


def build_exec(va):
    src = f"""
        test word ptr [ebx + 0x13], {MARK:#x}
        je   x_van
        test word ptr [ebx + 0x13], {MARK - 1:#x}
        jne  x_van
        test esi, esi
        je   x_done
        mov  eax, dword ptr [esi + 0x4c]
        test eax, eax
        je   x_done
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_EXPANDABILITY:#x}]
    x_done:
        jmp  {X_DONE:#x}
    x_van:
        mov  dx, word ptr [ebx + 0x13]
        mov  eax, esi
        jmp  {X_RESUME:#x}
    """
    return asm(src, va)


def build_filter(va):
    src = f"""
        mov  edx, dword ptr [esp]
        cmp  word ptr [edx + 0x2b], 0
        jne  f_van
        mov  eax, ebx
        call {E_AT["cave_ok"]:#x}
        movzx eax, al
        mov  edx, dword ptr [esp]
        jmp  {F_RESUME:#x}
    f_van:
        not  eax
        and  ax, word ptr [edx + 0x2b]
        jmp  {F_RESUME:#x}
    """
    return asm(src, va)


ZERO_VALUE = """
        mov  dword ptr [ebx], 0
        mov  dword ptr [ebx + 4], 0
        mov  dword ptr [ebx + 8], 0
        mov  dword ptr [ebx + 0xc], 0
        mov  word ptr [ebx + 0x10], 0
"""


def build_tcdv(va):
    """+0xEC tcGetDamageValueEx(self, unit, target, @value), ret 4 -- what the tactical AI reads."""
    src = f"""
        push ebx
        push esi
        push edi
        push edx
        mov  esi, eax
        mov  edi, ecx
        mov  ebx, dword ptr [esp + 0x14]
        mov  eax, edi
        call {E_AT["cave_ok"]:#x}
        test al, al
        je   t_zero
        push dword ptr [esi + 0x29]
        mov  dword ptr [esi + 0x29], {NOMINAL:#x}
        push 0
        push ebx
        mov  eax, esi
        mov  edx, dword ptr [esp + 0xc]
        mov  ecx, edi
        call {RANGED_FCDV:#x}
        pop  dword ptr [esi + 0x29]
        mov  word ptr [ebx + 0x10], 0
        jmp  t_out
    t_zero:
    """ + ZERO_VALUE + f"""
    t_out:
        add  esp, 4
        pop  edi
        pop  esi
        pop  ebx
        ret  4
    """
    return asm(src, va)


def build_fcdv(va):
    """+0xE4 fcGetDamageValueEx(self, unit, target, @value, flag), ret 8 -- what auto-resolve reads."""
    src = f"""
        push ebx
        push esi
        push edi
        push edx
        mov  esi, eax
        mov  edi, ecx
        mov  ebx, dword ptr [esp + 0x14]
        mov  eax, edi
        call {E_AT["cave_ok"]:#x}
        test al, al
        je   f_zero
        push dword ptr [esi + 0x29]
        mov  dword ptr [esi + 0x29], {NOMINAL:#x}
        push dword ptr [esp + 0x1c]
        push ebx
        mov  eax, esi
        mov  edx, dword ptr [esp + 0xc]
        mov  ecx, edi
        call {BREATH_FCDV:#x}
        pop  dword ptr [esi + 0x29]
        mov  word ptr [ebx + 0x10], 0
        jmp  f_out
    f_zero:
    """ + ZERO_VALUE + f"""
    f_out:
        add  esp, 4
        pop  edi
        pop  esi
        pop  ebx
        ret  8
    """
    return asm(src, va)


def build_gdvx(va):
    """+0xDC GetDamageValueEx(self, owner, target, @value, flag), ret 8."""
    src = f"""
        push ebx
        push esi
        push edi
        push edx
        mov  esi, eax
        mov  edi, ecx
        mov  ebx, dword ptr [esp + 0x14]
        mov  eax, edi
        call {E_AT["cave_ok"]:#x}
        test al, al
        je   v_zero
        push dword ptr [esi + 0x29]
        mov  dword ptr [esi + 0x29], {NOMINAL:#x}
        push dword ptr [esp + 0x1c]
        push ebx
        mov  eax, esi
        mov  edx, dword ptr [esp + 0xc]
        mov  ecx, edi
        call {RANGED_GDVX:#x}
        pop  dword ptr [esi + 0x29]
        mov  word ptr [ebx + 0x10], 0
        jmp  v_out
    v_zero:
    """ + ZERO_VALUE + f"""
    v_out:
        add  esp, 4
        pop  edi
        pop  esi
        pop  ebx
        ret  8
    """
    return asm(src, va)


def build_str(va):
    """+0xE0 GetOffensiveStrength(self, owner, @strength, @types), ret 4."""
    src = f"""
        push ebx
        push esi
        mov  ebx, eax
        mov  esi, dword ptr [esp + 0x10]
        push dword ptr [ebx + 0x29]
        push esi
        mov  dword ptr [ebx + 0x29], {NOMINAL:#x}
        mov  eax, ebx
        call {BREATH_STR:#x}
        pop  dword ptr [ebx + 0x29]
        mov  word ptr [esi], 0
        pop  esi
        pop  ebx
        ret  4
    """
    return asm(src, va)


def build_gdv(va):
    """+0xD8 GetDamageValue(self, owner, target)."""
    src = f"""
        push ebx
        push edx
        push ecx
        mov  ebx, eax
        mov  eax, dword ptr [esp]
        call {E_AT["cave_ok"]:#x}
        pop  ecx
        pop  edx
        test al, al
        je   d_zero
        push dword ptr [ebx + 0x29]
        mov  dword ptr [ebx + 0x29], {NOMINAL:#x}
        mov  eax, ebx
        call {RANGED_GDV:#x}
        pop  dword ptr [ebx + 0x29]
        jmp  d_out
    d_zero:
        xor  eax, eax
    d_out:
        pop  ebx
        ret
    """
    return asm(src, va)


def layout(slot, specs):
    caves = [(name, va, fn(va)) for name, va, fn in specs]
    spans = sorted((va, va + len(b), n) for n, va, b in caves)
    assert slot[0] <= spans[0][0] and spans[-1][1] <= slot[1], "a cave is outside the slot"
    for (a0, a1, an), (b0, _b1, bn) in zip(spans, spans[1:]):
        assert a1 <= b0, "caves overlap: %s ends %08X, %s starts %08X" % (an, a1, bn, b0)
    return caves


E_CAVES = layout(E_SLOT, [("cave_ok", E_AT["cave_ok"], build_ok), ("cave_reg", E_AT["cave_reg"], build_reg),
                          ("cave_gen", E_AT["cave_gen"], build_gen), ("cave_exec", E_AT["cave_exec"], build_exec),
                          ("cave_filter", E_AT["cave_filter"], build_filter),
                          ("cave_tcdv", E_AT["cave_tcdv"], build_tcdv), ("cave_fcdv", E_AT["cave_fcdv"], build_fcdv),
                          ("cave_str", E_AT["cave_str"], build_str), ("cave_gdvx", E_AT["cave_gdvx"], build_gdvx),
                          ("cave_gdv", E_AT["cave_gdv"], build_gdv)])
_BLOB = dict((n, b) for n, _va, b in E_CAVES)
_k = _BLOB["cave_gen"].find(THAUM_BYTES)
assert _k >= 0 and _BLOB["cave_gen"].find(THAUM_BYTES, _k + 1) < 0, "the RES read is not there exactly once"
THAUM_SITE = E_AT["cave_gen"] + _k            # thaum_chain.SITES

T_CAVES = []


def build_arc(va):                            # EAX = id - 0x3B
    return asm(f"""
        cmp  eax, {SHRIEK - 0x3B:#x}
        je   {M_EXIT:#x}
        add  eax, -0x1b
        sub  eax, 5
        jmp  {M_RESUME:#x}
    """, va)


def build_ai(va):                             # EAX = id - 0x3F
    return asm(f"""
        cmp  eax, {SHRIEK - 0x3F:#x}
        je   {A_EXIT:#x}
        add  eax, -0x17
        sub  eax, 5
        jmp  {A_RESUME:#x}
    """, va)


def build_sel(va):                            # EAX = id
    return asm(f"""
        cmp  eax, {SHRIEK:#x}
        je   {P_EXIT:#x}
        sub  eax, 0x1e
        je   {P_EXIT:#x}
        jmp  {P_RESUME:#x}
    """, va)


def build_vis(va):                            # EAX = id - 0x34
    return asm(f"""
        cmp  eax, {SHRIEK - 0x34:#x}
        je   {V_EXIT:#x}
        add  eax, -0x22
        sub  eax, 5
        jmp  {V_NEXT:#x}
    """, va)


T_CAVES = layout(T_SLOT, [("cave_arc", T_AT["cave_arc"], build_arc), ("cave_ai", T_AT["cave_ai"], build_ai),
                          ("cave_sel", T_AT["cave_sel"], build_sel), ("cave_vis", T_AT["cave_vis"], build_vis)])

E_HOOKS = [(R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, E_AT["cave_reg"])),
           (G_SITE, G_VAN, jmp_to(G_SITE, E_AT["cave_gen"], len(G_VAN))),
           (X_SITE, X_VAN, jmp_to(X_SITE, E_AT["cave_exec"], len(X_VAN))),
           (F_SITE, F_VAN, jmp_to(F_SITE, E_AT["cave_filter"], len(F_VAN)))]
E_INTERIOR = [(X_SITE + 5, X_RESUME, 0x55729D14, 0x55729D78),
              (F_SITE + 5, F_RESUME, 0x5576F058, 0x5576F1CC)]
T_HOOKS = [(C_SITE, b"\x00", bytes([KIND])),
           (M_SITE, M_VAN, jmp_to(M_SITE, T_AT["cave_arc"], len(M_VAN))),
           (A_SITE, A_VAN, jmp_to(A_SITE, T_AT["cave_ai"], len(A_VAN))),
           (P_SITE, P_VAN, jmp_to(P_SITE, T_AT["cave_sel"], len(P_VAN))),
           (V_SITE, V_VAN, jmp_to(V_SITE, T_AT["cave_vis"], len(V_VAN)))]
T_INTERIOR = [(M_SITE + 5, M_RESUME, 0x004271EC, 0x00427626),
              (A_SITE + 5, A_RESUME, 0x004152A8, 0x00418170),
              (V_SITE + 5, V_SITE + len(V_VAN), 0x0040B2F8, 0x0040CB00)]


def module(path, base):
    P.TARGET, P.IMAGE_BASE = path, base


def self_checks():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    lit = ansistr(NAME)
    code_of = {}
    for name, va, blob in E_CAVES + T_CAVES:
        assert blob.endswith(lit) if name == "cave_reg" else True, "cave_reg does not end in its name"
        code = blob[:-len(lit)] if name == "cave_reg" else blob
        code_of[name] = (va, code)
        ins = list(md.disasm(code, va))
        assert sum(i.size for i in ins) == len(code), "%s does not disassemble cleanly" % name
        for i in ins:
            assert "0xffffff" not in i.op_str, "%s %08X: sign-extended immediate: %s %s" % (
                name, i.address, i.mnemonic, i.op_str)
    # every rel32 call/jmp in the engine's caves lands where this file says it does
    want = set(E_AT.values()) | {REGISTER, BREATH_CTOR, GETMEM, ISCLASS, FEAR_HELPER, PANIC_ROLL,
                                 RANGED_FCDV, BREATH_FCDV, RANGED_GDVX, BREATH_STR, RANGED_GDV,
                                 G_RESUME, X_RESUME, X_DONE, F_RESUME}
    for name, va, blob in E_CAVES:
        code = blob[:-len(lit)] if name == "cave_reg" else blob
        for i in md.disasm(code, va):
            if i.mnemonic in ("call", "jmp") and i.op_str.startswith("0x") and i.bytes[0] in (0xE8, 0xE9):
                dst = i.address + i.size + struct.unpack_from("<i", i.bytes, 1)[0]
                assert dst in want or va <= dst < va + len(code), "%s %08X: %s to %08X" % (
                    name, i.address, i.mnemonic, dst)
    # the anchor-relative addresses of the two PIC caves
    for name, fields in (("cave_ok", [VMT_TCOMBATUNIT]),
                         ("cave_reg", [E_AT["cave_gdv"], E_AT["cave_gdvx"], E_AT["cave_str"],
                                       E_AT["cave_fcdv"], E_AT["cave_tcdv"], CELL_BREATH])):
        va, code = code_of[name]
        k = code.find(b"\xE8\x00\x00\x00\x00")
        assert k >= 0, "%s has no anchor" % name
        anchor = va + k + 5
        lea = [i for i in md.disasm(code, va) if i.mnemonic == "lea" and i.bytes[0] == 0x8D and i.size == 6]
        got = sorted(anchor + struct.unpack_from("<i", i.bytes, 2)[0] for i in lea)
        exp = sorted(fields + ([E_AT["cave_reg"] + len(code) + 8] if name == "cave_reg" else []))
        assert got == exp, "%s: its lea targets are %s, expected %s" % (
            name, ["%08X" % g for g in got], ["%08X" % e for e in exp])
        reg = code[k + 5]
        assert reg == (0x58 if name == "cave_reg" else 0x5E), "%s: anchor pops the wrong register" % name
    # the tactical rungs replay the bytes they displace, exactly once each
    tb = dict((n, b) for n, _va, b in T_CAVES)
    for cave, van in (("cave_arc", M_VAN), ("cave_ai", A_VAN), ("cave_vis", V_VAN), ("cave_sel", P_VAN[:3])):
        assert tb[cave].count(van) == 1, "%s does not replay %s once" % (cave, van.hex(" "))


def checks():
    d = open(EPACK, "rb").read()
    module(EPACK, 0x55700000)
    rd = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    V = rd(CELL_BREATH)
    assert rd(V - 0x20) - V == VMT_SLOTS, "TBreathAbility's VMT changed size"
    for off, fn in VMT_WANT.items():
        assert rd(V + off) == fn, "TBreathAbility's VMT slot +%#x is not %08X" % (off, fn)
    assert rb(0x5576EE67, len(CTORS_FIGURES)) == CTORS_FIGURES, "TBreathAbility.Create's figures changed"
    if rb(FEAR_HELPER, len(FEAR_HELPER_BYTES)) != FEAR_HELPER_BYTES:
        sys.exit("ABORT: the Fearless helper %08X changed (build_leadership_fearless.py)" % FEAR_HELPER)
    if rb(PANIC_ROLL, 5) != PANIC_ENTRY_BYTES or rb(0x5589B170, len(PANIC_BODY_BYTES)) != PANIC_BODY_BYTES:
        sys.exit("ABORT: Cause Fear's log entry %08X changed (build_combatlog_strikes.py)" % PANIC_ROLL)
    for vmt in UNIT_VMTS:
        if rd(vmt + V_EXPANDABILITY) != EXPANDABILITY:
            sys.exit("ABORT: unit VMT %08X +0x94 is not ExpandAbility" % vmt)
    assert TC.SITES.get(THAUM_SITE) == ("build_horrorshriek.py", THAUM_BYTES, "res_ebx_esi"), \
        "thaum_chain.SITES has no entry %08X for this cave" % THAUM_SITE
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        for i in range(ra, ra + rs - 5):
            if d[i] == 0xE8 and P.IMAGE_BASE + sva + (i - ra) + 5 + struct.unpack_from("<i", d, i + 1)[0] == REGISTER:
                src = P.IMAGE_BASE + sva + (i - ra)
                if E_SLOT[0] <= src < E_SLOT[1]:
                    continue
                for k in range(1, 0x40):
                    if d[i - k] == 0xB8 and struct.unpack_from("<I", d, i - k + 1)[0] == SHRIEK:
                        sys.exit("ABORT: %08X also registers %#x -- re-derive SHRIEK" % (src, SHRIEK))
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import pfs, ability_names
    keys = {rid - 10 for rid, _b in pfs.load("ability.pfs")[0]}
    named = ability_names.names()
    if named.get(SHRIEK, NAME) != NAME:
        sys.exit("ABORT: ability_names gives %#x to %r -- re-derive SHRIEK" % (SHRIEK, named[SHRIEK]))
    print("  id %#x ours alone; Ability.pfs record %d %s; ability_names %s; thaum site %08X" % (
        SHRIEK, SHRIEK + 10, "present" if SHRIEK in keys else "absent",
        "names it" if SHRIEK in named else "DOES NOT NAME IT (add it to MODDED)", THAUM_SITE))


def report():
    t = open(TCPCK, "rb").read()
    module(TCPCK, 0x00400000)
    o = P.va2off(t, ABILTYPES_REF)
    if t[o:o + 6] != bytes.fromhex("8a8040944600"):
        sys.exit("ABORT: AbilTypes is not at %08X -- apply build_abiltypes_relocate.py first" % ABILTYPES)
    ceil = {k: t[P.va2off(t, va)] for k, va in CEIL_SITES.items()}
    kind = t[P.va2off(t, C_SITE)]
    print("  AbilTypes relocated: yes; AbilTypes[%#x] = %02X%s; ceilings: %s%s" % (
        SHRIEK, kind, "" if kind in (0, KIND) else "   ⚠ FOREIGN",
        ", ".join("%s %#04x" % kv for kv in ceil.items()),
        "" if min(ceil.values()) > SHRIEK else
        "   ⚠ below %#04x: raise LADDER in build_abilityid_ceilings.py and build_tcablist_ceiling.py"
        % (SHRIEK + 1)))


def go(argv):
    module(EPACK, 0x55700000)
    run("build_horrorshriek [AoWEPACK]", E_HOOKS, TC.accept(E_CAVES, "build_horrorshriek.py"), E_SLOT,
        E_INTERIOR, argv)
    module(TCPCK, 0x00400000)
    run("build_horrorshriek [AoWTCPCK]", T_HOOKS, T_CAVES, T_SLOT, T_INTERIOR, argv)


if __name__ == "__main__":
    self_checks()
    checks()
    report()
    argv = sys.argv[1:]
    if "--apply" in argv or "--undo" in argv:
        go([a for a in argv if a not in ("--apply", "--undo")])   # both modules verify first
        print("\n" + "=" * 60)
    go(argv)
