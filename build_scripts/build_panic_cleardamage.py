#!/usr/bin/env python
r"""
build_panic_cleardamage.py -- a Panicked (0x6C) unit can shake off the panic: a Resistance check at
power 10 (Cause Fear's) at the start of each of its own side's turns in battle.  AoWEPACK.dpl only.
Owner 2026-11-03: the turn start only; damage does not end it (Curse of Lethe's sleep ends on
damage).  Until then the same check also ran on every landed hit (from 2026-10-26), and from
2026-09-09 any landed damage cleared it outright.  The file keeps its old name.

THE ROLL (cave_roll, eax = the combat object -> eax 1 = recovers): HitRole(10 - RES) is the panic
  holding; the unit recovers when it fails: 5 x RES %, clamped 10-90 % (HitRole 0x55725D98 =
  50 + 5k %).  RES = the combat object's GetResistance (VMT +0x74, the value every Resistance check
  reads).  Removal: the ability owner (combat VMT +0xB8; nil for walls) -> RemoveAbility(0x6C)
  (+0x98), which calls Changed() itself -- the call Healing and Remedy make.  A unit that is not
  panicked never rolls: the owner's self-only GetAbSet (+0x4C) is asked first (0x6C never comes from
  an item).

T   0x557B68CC  TPanickedAbility VMT +0xF8 NewCombatTurn (.reloc kept) -> cave_turn: the original
    (TDurationAbility.NewCombatTurn, which never ticks Panic's mode 3), then, for id 0x6C only
    (Rallied, 0xC3, is a TPanickedAbility on the same VMT) and the turn of the unit's own side
    (CL == [obj+0x45]), the roll.  TNewCombatTurnCA and auto-resolve's turn loop call it for every
    status a unit holds; removing one there is what TDurationAbility.NewCombatTurn does itself.
    A unit panicked during its own side's turn (Cause Fear on retaliation, Terror) keeps it at
    least until its next turn start.

RNG: P2 COMBAT RAW in both combat systems.  The roll runs inside TNewCombatTurnCA.Execute:
auto-resolve rides TCombat.Execute's re-anchor; in manual combat build_replay_turnseed.py anchors
the pass with one synced draw and records it, so the battle replay shows the recoveries the battle
rolled.  Sites: RNG_SITES.  (Until 2026-11-05 cave_roll drew its own TAoWHSMap.Random anchor in
manual combat, which popped "Invalid AoWHSMap.Random use" in the replay.)
Slot 0x55829000-0x558291FF, exclusive (0x55829050-0x5582909F and 0x55829100- unused since
2026-11-03).  cave_turn stays at 0x558290A0, the value the T slot holds.  PIC.  Surgical --undo.

Couplings (forward hazard): in manual combat the roll is replicated only while
build_replay_turnseed.py is applied.
The 2026-10-26 version's damage hook (ExecuteDamage's entry 0x55726C58 -> 0x55829050) must be gone
before this one applies: the script refuses while that jmp is in place.

build_panic_nomelee.py gates the same status (separate hooks; either may be undone alone).

    python build_scripts/build_panic_cleardamage.py            dry run + state
    python build_scripts/build_panic_cleardamage.py --apply
    python build_scripts/build_panic_cleardamage.py --undo
    python build_scripts/build_panic_cleardamage.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run

PANICKED, POWER = 0x6C, 10
SLOT = (0x55829000, 0x55829200)
ROLL_VA, TURN_VA = 0x55829000, 0x558290A0
OLD_D_SITE, OLD_D_VAN = 0x55726C58, bytes.fromhex("535657558bda")   # the 2026-10-26 damage hook
VMT_PANIC = 0x557B67D4
T_SLOT, T_ORIG = VMT_PANIC + 0xF8, 0x55764D8C
HSRANDOM, HITROLE = 0x5577827C, 0x55725D98
A = {"roll": ROLL_VA, "turn": TURN_VA}


def c_roll(va):
    """EAX = the combat object -> EAX 1 = recovers."""
    return asm(f"""
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx edx, al
        mov  eax, {POWER}
        sub  eax, edx
        call {HITROLE:#x}
        xor  al, 1
        movzx eax, al
        ret
    """, va)


def c_turn(va):
    """NewCombatTurn(eax = the status, edx = the combat object, cl = the player whose turn starts)."""
    return asm(f"""
        push ebx
        push esi
        push edi
        mov  ebx, eax
        mov  esi, edx
        mov  edi, ecx
        call {T_ORIG:#x}
        cmp  dword ptr [ebx + 0xc], {PANICKED:#x}
        jne  t_out
        mov  eax, edi
        cmp  al, byte ptr [esi + 0x45]
        jne  t_out
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xb8]
        test eax, eax
        je   t_out
        mov  edi, eax
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x4c]
        test al, al
        je   t_out
        mov  eax, esi
        call {A['roll']:#x}
        test eax, eax
        je   t_out
        mov  eax, edi
        mov  edx, {PANICKED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x98]
    t_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


RNG_SITES = (0x5582900F,)                  # cave_roll's HitRole


def layout():
    blobs = [("cave_roll", ROLL_VA, c_roll(ROLL_VA)), ("cave_turn", TURN_VA, c_turn(TURN_VA))]
    assert ROLL_VA + len(blobs[0][2]) <= TURN_VA, "cave_roll runs into cave_turn"
    assert TURN_VA + len(blobs[1][2]) <= SLOT[1], "slot overflow"
    return blobs


def checks(d, blobs):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    cn = P.va2off(d, u(VMT_PANIC - 0x20))
    if u(VMT_PANIC - 0x40) != VMT_PANIC or d[cn + 1:cn + 1 + d[cn]] != b"TPanickedAbility":
        sys.exit("ABORT: TPanickedAbility's VMT moved")
    o = P.va2off(d, OLD_D_SITE)
    if d[o:o + len(OLD_D_VAN)] != OLD_D_VAN:
        sys.exit("ABORT: ExecuteDamage's entry %08X is not vanilla (%s): the 2026-10-26 damage hook "
                 "or another script holds it" % (OLD_D_SITE, d[o:o + len(OLD_D_VAN)].hex(" ")))
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    found = []
    for _n, va, blob in blobs:
        found += [i.address for i in md.disasm(blob, va)
                  if i.mnemonic == "call" and i.op_str in ("%#x" % HSRANDOM, "%#x" % HITROLE)]
    if tuple(found) != RNG_SITES:
        sys.exit("ABORT: RNG_SITES are stale: %s" % " ".join("%08X" % a for a in found))


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d, blobs)
    hooks = [(T_SLOT, struct.pack("<I", T_ORIG), struct.pack("<I", A["turn"]))]
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_panic_cleardamage -- Panic: Resistance to recover at turn start (AoWEPACK)", hooks,
        blobs, SLOT, [], reloc_ok=(T_SLOT,))


if __name__ == "__main__":
    main()
