#!/usr/bin/env python
r"""
build_dreadaura.py -- Dread Aura (ability 0xCF): at the start of each of the holder's turns in
battle, every enemy within 3 hexes rolls against Panic as Cause Fear's victims do, at attack 8
for an adjacent enemy, 6 at 2 hexes and 4 at 3 hexes.  AoWEPACK.dpl only (both combat systems).
Owner's design 2026-12-13: "8 vs RES for adjacent units, and 6 vs RES for 2 hexes away, and 4 vs
RES for 3 hexes away."

HOW IT RUNS
    The Smoky Haze machinery (build_smokyhaze.py): a TEnhancementAbility whose one object gets a
    run-time copy of the class VMT with +0xF8 NewCombatTurn -> cave_aura, which
    TAbilityOwner.TriggerNewCombatTurn calls for every ability of every unit at each turn start
    (CL = the combat player whose turn begins).  No hook site in vanilla code.
    cave_aura: CL == holder [+0x45] (its own turn) and the holder alive -> for each live enemy
    unit (TCombatUnit, the opposing side's objects):
      reach    manual combat: dHXtoHN from the holder's hex, 1..6 -> attack 8, 7..18 -> 6,
               19..36 -> 4, else none; auto-resolve (holder is a TFastCombatUnit): no hex
               positions, so TAbility.fcValidRoundDistance (melee reach) -> attack 8;
      skips    an enemy already Panicked (combat +0xA8 GetAbilityEnabled 0x6C), and one the
               Fearless helper 0x5582C000 clears (Fearless 0x43, or a leader with Leadership IV:
               build_leadership_fearless.py), as Cause Fear's strike does;
      the roll RES through the combat unit's +0x74 (Thaumaturgy's window, below), then
               `call 0x5589B000` with EAX = attack - RES, EDX = RES: Cause Fear's log entry in
               build_combatlog_strikes.py's table.  It calls HitRole (clamp(50 + 5 x diff, 10,
               90) %), prints "panicked N% vs res R - landed|resisted" in a manual battle's
               combat log, and returns AL;
      on AL    ExpandAbility(0x6C) on the strategic unit [enemy+0x4C] (owner VMT +0x94, which
               calls Changed for the -80 morale; vanilla Cause Fear calls Expand directly).
    Panicked has no timer; build_panic_cleardamage.py gives each panicked unit its recovery roll
    (10 vs RES) at the start of its own side's turns.
RNG   one HitRole per eligible enemy (raw draw, gated only on replicated state) -- P2 COMBAT RAW.
        auto-resolve  after TCombat.Execute's re-anchor.
        manual        after the turn-start anchor build_replay_turnseed.py draws once per
                      TNewCombatTurnCA.Execute, as Smoky Haze's roll.

THAUMATURGY  the RES read `mov eax,ebx / mov edx,[eax] / call [edx+0x74]` at THAUM_SITE is
    thaum_chain.SITES' res_ebx_esi window (T = EBX the enemy, S = ESI the holder), so a holder's
    Thaumaturgy raises the attack.  build_thaumaturgy.py writes it; this script accepts it
    (TC.accept), and its --undo or a re-tune is refused while the call is there.

REGISTRATION (package init -- prove by launching the exe)
    0x557BCB2B `call RegisterAbility` (TPoisonedAbility's) -> cave_reg: replay,
    CreateEnhancementAbility (mask 0x03FF), the VMT copy, RegisterAbility.  Record:
    build_dreadaura_pfs.py (key 217).  Holders: build_dreadaura_holders.py.  LADDERs 0xD0.
    Hero Offers 0 %, Melee column.

COUPLINGS (forward hazards)
  * build_combatlog_strikes.py owns the entry 0x5589B000 this cave calls: undo this script
    before it; its --undo refuses while a call from 0x558AE400..0x558AE7FF reaches the table.
  * build_leadership_fearless.py owns the helper 0x5582C000 (checked byte for byte here).
  * build_thaumaturgy.py: undo it first, then this script, then re-apply it.

Slot 0x558AE400-0x558AE7FF, exclusive; cave_aura pinned at 0x558AE400, cave_reg at 0x558AE600.
PIC.  Surgical --undo.

    python build_scripts/build_dreadaura.py            dry run + state
    python build_scripts/build_dreadaura.py --apply
    python build_scripts/build_dreadaura.py --undo
    python build_scripts/build_dreadaura.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr
import thaum_chain as TC                         # build_thaumaturgy.py calls in from cave_aura

AURA, NAME = 0xCF, "Dread Aura"
MASK = 0x03FF
PANICKED, FEARLESS = 0x6C, 0x43
ATTACK = (8, 6, 4)                               # by ring: adjacent, 2 hexes, 3 hexes
RING_HN = (7, 19, 37)                            # dHXtoHN below these <=> ring 1, 2, 3

SLOT = (0x558AE400, 0x558AE800)
ENTRY = {"cave_aura": 0x558AE400, "cave_reg": 0x558AE600}
R_SITE = 0x557BCB2B
REGISTER, CEA, GETMEM = 0x55750238, 0x5576601C, 0x55701008
ISCLASS, DHXTOHN = 0x557010C0, 0x557026A4
GETOPPSIDE, GETOBJECTS, FCVALID = 0x55726688, 0x55726DBC, 0x5574E784
FEAR_HELPER, PANIC_ROLL = 0x5582C000, 0x5589B000
EXPANDABILITY = 0x5574F5B4
CELL_TENH = 0x5571DA7C
VMT_TCOMBATUNIT, VMT_TFASTCOMBATUNIT = 0x55715A94, 0x5571D4BC
VMT_NEG, VMT_SLOTS, SLOT_NEWCOMBATTURN = 0x40, 0x10C, 0xF8
V_EXPANDABILITY = 0x94
UNIT_VMTS = (0x55710CAC, 0x55711FEC, 0x55712238, 0x55712A54)   # TUnit THero TLeader TAdjustableUnit
THAUM_BYTES = bytes.fromhex("89d88b10ff5274")
# byte-for-byte what this cave relies on in other scripts' caves
FEAR_HELPER_BYTES = bytes.fromhex(
    "5389c38b08ff91a800000084c0752089d88b08ff91b800000085c07419ba2e0000008b08ff9144010000"
    "83f8047c07b8010000005bc331c05bc3")                  # build_leadership_fearless.py
PANIC_ENTRY_BYTES = bytes.fromhex("e96b010000")          # build_combatlog_strikes.py: jmp 0x5589B170
PANIC_BODY_BYTES = bytes.fromhex("535689c389d6e81dace8ff506a00535650e83affffff585e5bc3")


def build_aura(va):
    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x20
        push ebx
        push esi
        push edi
        mov  esi, edx
        mov  byte ptr [ebp - 4], cl
        {{ANC}}
        mov  al, byte ptr [esi + 0x45]
        cmp  al, byte ptr [ebp - 4]
        jne  a_out
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        je   a_out
        xor  eax, eax
        lea  edx, [edi + {{FAST}}]
        cmp  dword ptr [esi], edx
        sete al
        mov  dword ptr [ebp - 8], eax
        test eax, eax
        jne  a_nopos
        cmp  dword ptr [esi + 0x60], 0
        je   a_out
        mov  eax, dword ptr [esi + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx eax, al
        mov  dword ptr [ebp - 0xc], eax
        mov  eax, dword ptr [esi + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        movsx eax, al
        mov  dword ptr [ebp - 0x10], eax
    a_nopos:
        mov  eax, esi
        call {GETOPPSIDE:#x}
        movzx eax, al
        cmp  eax, 1
        ja   a_out
        mov  edx, dword ptr [esi + 8]
        mov  eax, dword ptr [edx + eax*4 + 0x1c]
        mov  dword ptr [ebp - 0x14], eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        mov  dword ptr [ebp - 0x18], eax
    a_next:
        dec  dword ptr [ebp - 0x18]
        js   a_out
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebp - 0x14]
        call {GETOBJECTS:#x}
        mov  ebx, eax
        test ebx, ebx
        je   a_next
        lea  edx, [edi + {{TCU}}]
        mov  eax, ebx
        call {ISCLASS:#x}
        test al, al
        je   a_next
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        je   a_next
        cmp  dword ptr [ebp - 8], 0
        je   a_tac
        mov  ecx, ebx
        mov  edx, esi
        xor  eax, eax
        call {FCVALID:#x}
        test al, al
        je   a_next
        mov  dword ptr [ebp - 0x20], {ATTACK[0]}
        jmp  a_roll
    a_tac:
        cmp  dword ptr [ebx + 0x60], 0
        je   a_next
        mov  eax, dword ptr [ebx + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx eax, al
        mov  dword ptr [ebp - 0x1c], eax
        mov  eax, dword ptr [ebx + 0x60]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x78]
        movsx eax, al
        push eax
        mov  ecx, dword ptr [ebp - 0x1c]
        mov  edx, dword ptr [ebp - 0x10]
        mov  eax, dword ptr [ebp - 0xc]
        call {DHXTOHN:#x}
        test eax, eax
        je   a_next
        mov  dword ptr [ebp - 0x20], {ATTACK[0]}
        cmp  eax, {RING_HN[0]}
        jl   a_roll
        mov  dword ptr [ebp - 0x20], {ATTACK[1]}
        cmp  eax, {RING_HN[1]}
        jl   a_roll
        mov  dword ptr [ebp - 0x20], {ATTACK[2]}
        cmp  eax, {RING_HN[2]}
        jge  a_next
    a_roll:
        mov  eax, ebx
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  a_next
        mov  edx, {FEARLESS:#x}
        mov  eax, ebx
        call {FEAR_HELPER:#x}
        test al, al
        jne  a_next
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx edx, al
        mov  eax, dword ptr [ebp - 0x20]
        sub  eax, edx
        call {PANIC_ROLL:#x}
        test al, al
        je   a_next
        mov  eax, dword ptr [ebx + 0x4c]
        test eax, eax
        je   a_next
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_EXPANDABILITY:#x}]
        jmp  a_next
    a_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """
    return pic(src, va, "edi", {"FAST": VMT_TFASTCOMBATUNIT, "TCU": VMT_TCOMBATUNIT})


def build_reg(va, aura_va):
    src = f"""
        call {REGISTER:#x}
        push ebp
        mov  ebp, esp
        push esi
        push edi
        {{ANC}}
        push eax
        lea  edx, [eax + {{NAME}}]
        mov  cx, {MASK:#x}
        mov  eax, {AURA:#x}
        call {CEA:#x}
        push eax
        mov  eax, {VMT_NEG + VMT_SLOTS:#x}
        call {GETMEM:#x}
        mov  edi, eax
        mov  esi, dword ptr [esp]
        mov  esi, dword ptr [esi]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + VMT_SLOTS) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        lea  edx, [eax + {VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        mov  ecx, dword ptr [esp + 4]
        lea  esi, [ecx + {{AURA}}]
        mov  dword ptr [edx + {SLOT_NEWCOMBATTURN:#x}], esi
        lea  esi, [ecx + {{TENH}}]
        mov  dword ptr [edx - 0x18], esi
        pop  eax
        mov  dword ptr [eax], edx
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER:#x}
        pop  eax
        pop  edi
        pop  esi
        pop  ebp
        ret
    """
    return pic(src, va, "eax", {"NAME": ("TAIL", 8), "AURA": aura_va, "TENH": CELL_TENH},
               ansistr(NAME))


def layout():
    aura_va, reg_va = ENTRY["cave_aura"], ENTRY["cave_reg"]
    aura = build_aura(aura_va)
    assert aura_va + len(aura) <= reg_va, "cave_aura overruns cave_reg"
    return [("cave_aura", aura_va, aura), ("cave_reg", reg_va, build_reg(reg_va, aura_va))]


CAVES = layout()
_k = CAVES[0][2].find(THAUM_BYTES)
assert _k >= 0 and CAVES[0][2].find(THAUM_BYTES, _k + 1) < 0, "the RES read is not there exactly once"
THAUM_SITE = ENTRY["cave_aura"] + _k            # thaum_chain.SITES
AURA_END = ENTRY["cave_aura"] + len(CAVES[0][2])  # build_thaumaturgy.py's owners entry
assert TC.SITES.get(THAUM_SITE) == ("build_dreadaura.py", THAUM_BYTES, "res_ebx_esi"), \
    "thaum_chain.SITES has no entry %08X for this cave" % THAUM_SITE
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
HOOKS = [(R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, ENTRY["cave_reg"]))]


def checks():
    d = open(P.TARGET, "rb").read()
    rd = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    V = rd(CELL_TENH)
    assert rd(V - 0x20) - V == VMT_SLOTS and rd(V + SLOT_NEWCOMBATTURN) == 0x5574EF38, \
        "TEnhancementAbility's VMT changed (size or +0xF8 NewCombatTurn)"
    for vmt in UNIT_VMTS:
        if rd(vmt + V_EXPANDABILITY) != EXPANDABILITY:
            sys.exit("ABORT: unit VMT %08X +0x94 is not ExpandAbility" % vmt)
    if rb(FEAR_HELPER, len(FEAR_HELPER_BYTES)) != FEAR_HELPER_BYTES:
        sys.exit("ABORT: the Fearless helper %08X changed (build_leadership_fearless.py)" % FEAR_HELPER)
    if rb(PANIC_ROLL, 5) != PANIC_ENTRY_BYTES or rb(0x5589B170, len(PANIC_BODY_BYTES)) != PANIC_BODY_BYTES:
        sys.exit("ABORT: Cause Fear's log entry %08X changed (build_combatlog_strikes.py)" % PANIC_ROLL)
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        for i in range(ra, ra + rs - 5):
            if d[i] == 0xE8 and P.IMAGE_BASE + sva + (i - ra) + 5 + struct.unpack_from("<i", d, i + 1)[0] == CEA:
                for k in range(5, 30):
                    if d[i - k] == 0xB8:
                        src = P.IMAGE_BASE + sva + (i - ra)
                        if struct.unpack_from("<I", d, i - k + 1)[0] == AURA and not SLOT[0] <= src < SLOT[1]:
                            sys.exit("ABORT: %08X also registers %#x" % (src, AURA))
                        break
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    if ability_names.names().get(AURA) != NAME:
        sys.exit("ABORT: ability_names does not give %#x the name %s" % (AURA, NAME))


if __name__ == "__main__":
    checks()
    print("  layout: cave_aura %08X (ends %08X), cave_reg %08X; thaum site %08X"
          % (ENTRY["cave_aura"], AURA_END, ENTRY["cave_reg"], THAUM_SITE))
    run("build_dreadaura", HOOKS, TC.accept(CAVES, "build_dreadaura.py"), SLOT, [])
