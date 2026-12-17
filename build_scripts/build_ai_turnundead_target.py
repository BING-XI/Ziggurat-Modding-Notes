#!/usr/bin/env python
r"""
build_ai_turnundead_target.py -- the manual-combat AI values the Turn Undead combat SPELL at 0
against a target it cannot affect, so it stops casting it at the living.  AoWEPACK.dpl only.
Owner's report 2026-11-03 ("ai is spaming turn on undead on non undead").  Vanilla bug.

THE BUG
    CombatSpells.TTurnUndead (VMT 0x557F42C8, spell registered at 0x557FA5B2) gates the target in
    two of its three AI-facing methods:
        CreateCA            0x557F7C50  the cast: no damage CA unless the target is undead
        fcGetDamageValueEx  0x557F7D00  auto-resolve value: 0 unless the target is undead
    but not in the manual-combat scorers, which it inherits:
        +0x88 tcGetDamageValueEx  0x5577969C  TSpell -> +0x84 TCombatSpell.GetCombatDamageValueEx
        +0x8C tcGetDamageValue    0x557796B8  TSpell -> +0x80 TCombatSpell.GetCombatDamageValue
    Those score it as a plain damage spell against any unit.  TCAI.CheckUnit (AoWTCPCK 0x415A8B)
    drops a spell candidate only when the +0x88 record's first dword is <= 0, so an AI hero
    rated Turn Undead highly against living enemies, cast it, and the cast did nothing.
    TCAI.EvalBattle (AoWTCPCK 0x418831) uses +0x8C to set cai[+0x34] ("this hero has a spell for
    that enemy").  Auto-resolve was already right: TCombatSpell.fcPrefetchCombatCommands
    0x557F77AF dispatches through +0x98 and skips a value of 0.

THE FIX
    Both slots are repointed (.reloc kept -- the new values are in-image) to wrappers that call
    cave_gate on the target (ECX) and either tail-jump to the vanilla method or return nothing:
        0x557F4350  +0x88  cave_tcex  -> zero record (dwords +0/+4/+8/+0xC, word +0x10, as
                                          TTurnUndead.fcGetDamageValueEx writes), ret 4
        0x557F4354  +0x8C  cave_tcv   -> EAX = 0
    cave_gate repeats the cast's own test, in its order:
        IsClass(target, TCombatUnit);
        not Mental Discipline (0xC7, combat-object +0xA8) -- build_mentaldiscipline.py's cave_has
            logic, inlined (see couplings);
        strategic unit [target+0x4C] non-nil, GetUnitType (+0x114) < 2;
        GetRace (+0xA4) == 0x0B Undead, or GetAbilityEnabled (+0x148) 0x81 Undead.
    The human cast path never reads +0x88/+0x8C (build_embrittle.py's notes), so only the AI
    changes.  TTurnUndead has one instance, the vanilla Turn Undead spell.

RNG none -- no draw added; the gate calls only unit-type, race and ability queries.

COUPLINGS
    build_mentaldiscipline.py hooks the same gate inside CreateCA (0x557F7CA0) and
    fcGetDamageValueEx (0x557F7D25); its holder test is copied here, not called, so either script
    can be undone alone.  If Mental Discipline's id ever moves from 0xC7, change DISCIPLINE here
    too (checks() aborts when 0xC7 names another ability).

Slot 0x558D1400-0x558D14FF, exclusive.  PIC: rel32 and a call/pop anchor only.  Surgical --undo.

    python build_scripts/build_ai_turnundead_target.py            dry run + state
    python build_scripts/build_ai_turnundead_target.py --apply
    python build_scripts/build_ai_turnundead_target.py --undo
    python build_scripts/build_ai_turnundead_target.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic

SLOT = (0x558D1400, 0x558D1500)
ISCLASS = 0x557010C0
VMT_TCOMBATUNIT = 0x55715A94
VMT_TURNUNDEAD = 0x557F42C8                      # CombatSpells..TTurnUndead
TC_EX, TC_V = 0x5577969C, 0x557796B8             # TSpell.tcGetDamageValueEx / tcGetDamageValue
SLOT_EX, SLOT_V = VMT_TURNUNDEAD + 0x88, VMT_TURNUNDEAD + 0x8C
DISCIPLINE, UNDEAD_RACE, UNDEAD_ABIL = 0xC7, 0x0B, 0x81


def build_gate(va):
    """EAX = target combat object -> AL = 1 when Turn Undead would affect it.  Keeps
    EBX/ESI/EDI/EBP."""
    src = f"""
        push ebx
        push edi
        mov  ebx, eax
        {{ANC}}
        mov  eax, ebx
        lea  edx, [edi + {{TCU}}]
        call {ISCLASS:#x}
        test al, al
        je   g_no
        mov  eax, ebx
        mov  edx, {DISCIPLINE:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  g_no
        mov  ebx, dword ptr [ebx + 0x4c]
        test ebx, ebx
        je   g_no
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x114]
        cmp  al, 2
        jae  g_no
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xa4]
        cmp  al, {UNDEAD_RACE:#x}
        je   g_yes
        mov  eax, ebx
        mov  edx, {UNDEAD_ABIL:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        jne  g_yes
    g_no:
        xor  eax, eax
        jmp  g_out
    g_yes:
        mov  eax, 1
    g_out:
        pop  edi
        pop  ebx
        ret
    """
    return pic(src, va, "edi", {"TCU": VMT_TCOMBATUNIT})


def build_tcex(va, gate):
    return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, ecx
        call {gate:#x}
        test al, al
        pop  ecx
        pop  edx
        pop  eax
        je   x_zero
        jmp  {TC_EX:#x}
    x_zero:
        mov  eax, dword ptr [esp + 4]
        xor  edx, edx
        mov  dword ptr [eax], edx
        mov  dword ptr [eax + 4], edx
        mov  dword ptr [eax + 8], edx
        mov  dword ptr [eax + 0xc], edx
        mov  word ptr [eax + 0x10], dx
        ret  4
    """, va)


def build_tcv(va, gate):
    return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, ecx
        call {gate:#x}
        test al, al
        pop  ecx
        pop  edx
        pop  eax
        je   v_zero
        jmp  {TC_V:#x}
    v_zero:
        xor  eax, eax
        ret
    """, va)


def layout():
    caves, at, va = [], {}, SLOT[0]

    def put(n, b):
        nonlocal va
        caves.append(("cave_" + n, va, b))
        at[n] = va
        va = (va + len(b) + 0xF) & ~0xF

    put("gate", build_gate(va))
    put("tcex", build_tcex(va, at["gate"]))
    put("tcv", build_tcv(va, at["gate"]))
    return at, caves


def checks():
    d = open(P.TARGET, "rb").read()
    u32 = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    if u32(VMT_TURNUNDEAD - 0x40) != VMT_TURNUNDEAD:
        sys.exit("ABORT: %08X is not a VMT (self-pointer)" % VMT_TURNUNDEAD)
    o = P.va2off(d, u32(VMT_TURNUNDEAD - 0x20))
    if d[o + 1:o + 1 + d[o]] != b"TTurnUndead":
        sys.exit("ABORT: the VMT at %08X is not TTurnUndead" % VMT_TURNUNDEAD)
    if u32(VMT_TURNUNDEAD + 0x98) != 0x557F7D00:
        sys.exit("ABORT: TTurnUndead +0x98 is not its fcGetDamageValueEx")
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    nm = ability_names.names()
    if nm.get(DISCIPLINE, "Mental Discipline") != "Mental Discipline":
        sys.exit("ABORT: ability_names gives %#x another name" % DISCIPLINE)


AT, CAVES = layout()
HOOKS = [(SLOT_EX, struct.pack("<I", TC_EX), struct.pack("<I", AT["tcex"])),
         (SLOT_V, struct.pack("<I", TC_V), struct.pack("<I", AT["tcv"]))]
# entry points, asserted (and read by rng_audit.py --owners)
ENTRY = {"gate": 0x558D1400, "tcex": 0x558D1470, "tcv": 0x558D14A0}
assert AT == ENTRY, "the cave layout moved: %s" % {k: "%08X" % v for k, v in AT.items()}

if __name__ == "__main__":
    print("  layout:", ", ".join("%s %08X" % (n, v) for n, v in AT.items()))
    checks()
    run("build_ai_turnundead_target", HOOKS, CAVES, SLOT, [], sys.argv[1:],
        reloc_ok=(SLOT_EX, SLOT_V))
