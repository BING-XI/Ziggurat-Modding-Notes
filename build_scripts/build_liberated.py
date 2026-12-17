#!/usr/bin/env python
r"""
build_liberated.py -- Liberated (ability 0x6E): the status a thrall carries for the rest of the
battle once it breaks free, and its broken-chain icon in the auto-combat window.  AoWEPACK.dpl.
Owner 2026-11-27, after the Hamardis PBEM report (Dark Elves attacking their own Giant and Dwarf
Mole, which had changed sides when their Spider Queen masters died): "an icon similar in style to
charm amulet, dominate eyeball - but a broken manacle for when units break free.  Should appear in
both manual and fast combat"; the broken-chain picture and "rest of the battle" by his choice.

THE STATUS
    A second TPanickedAbility instance with id 0x6E and the name "Liberated", as build_rally.py's
    Rallied (0xC3): a TDurationAbility of mode 3, which TDurationAbility.CombatDone removes at
    battle end.  Every Panic effect keys on id 0x6C (morale, the melee gates, Fearless,
    build_panic_cleardamage.py's recovery roll tests [ability+0xC] == 0x6C), so this instance
    carries none of them.  0x6E is the last free gap id below 0xCD (03-abilities-added.md, id
    budget): no ceiling bump, and its per-owner data tag (0x32 + id) is inside the tested range.
    Granted by build_combatlog_breakfree.py's bf_note right after build_command_bond.py's c_death
    moves the thrall (strategic unit vmt+0x94, as rally_effect grants Rallied), only when 0x6E is
    registered and the unit lacks it.  c_death runs in manual combat, auto-resolve and replays
    alike, so every view sees the status on the freed unit.
    Record: Release/Ability.pfs key 120 (build_liberated_pfs.py); art: Combat.ILB 150-153
    (build_liberated_art.py).  Manual combat draws it with the other overhead statuses
    (build_ankh_battlefield.py's list).

WIRING
    R  0x557BCB59  PassiveAb.RegisterPassiveAbilities' `call RegisterAbility` (Frozen's; EBX = the
                   ability control) -> call cave_reg: replays the call, then TPanickedAbility.Create
                   (classref cell 0x557B6794), [+0xC] := 0x6E, name := "Liberated" (@LStrAsg on
                   [+8]), RegisterAbility.
    X  0x5578196F  TAbstractUnit.ShowEx's `mov edx, 0x22` (5 B), the head of Turned Undead's block
                   in the hard-coded chain of status icons ShowEx draws (03-abilities-added.md: the
                   chain is the only consumer of a status's image list in the auto-combat window and
                   on the unit panel; TCombatUnit.Show calls ShowEx).  -> call c_showex: if the unit
                   (ESI) has 0x6E (vmt+0x148, item-aware) and GetAbility(0x6E) has an image list,
                   ShowLooped(list, slot 0, x = [ebp-4] + 0x20, y = [ebp-8] + 0x28, clock =
                   [AoWHSMap]+0x40, surface = [ebp+0xC]) -- the arguments of every block in the
                   chain -- then `mov edx, 0x22; ret`.  Reached by fall-through and by the previous
                   block's je; nothing jumps inside the 5 bytes.  build_turnundead_evilcommand.py's
                   cave_ankh retargets the epilogue (0x55781A2E), an independent site.
    Until 2026-11-29 the fast-combat half was a wrapper on TCombatViewer.ShowObject (0x557296D4),
    built on the false belief that the auto-combat window draws no statuses; it drew nothing (owner,
    2026-11-29) and was removed.

RNG: none.  Game state: the registration only (the grant is build_combatlog_breakfree.py's).
PIC: one call/pop/sub anchor per cave; DLL addresses through the delta; rel32 calls.
Slot 0x558A7400-0x558A77FF, exclusive (zero and reloc-free 2026-11-27).  Surgical --undo.

COUPLINGS
    * Undo build_ankh_battlefield.py's 0x6E entry before this script or build_liberated_pfs.py
      (the manual overlay draws slot 0 of any registered id on its list).
    * build_combatlog_breakfree.py grants 0x6E only while it is registered (GetAbility != nil),
      so either may be undone first.

Seen 2026-11-29 in a hidden copy's replay of the Hamardis battle: the chain over the Giant and the
Dwarf Mole once their Spider Queens die.  Unproven: the manual-combat battlefield.

    python build_scripts/build_liberated.py            dry run + state
    python build_scripts/build_liberated.py --apply
    python build_scripts/build_liberated.py --undo
    python build_scripts/build_liberated.py --dis
"""
import os, re, struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run

ABIL_ID, NAME = 0x6E, b"Liberated"
SLOT = (0x558A7400, 0x558A7800)

REGISTER = 0x55750238          # TAbilityControl.RegisterAbility (eax = control, edx = ability)
PANICKED_CREATE = 0x557BA790   # TPanickedAbility.Create (eax = class, dl = 1, ecx = 0)
CELL_PANICKED = 0x557B6794     # classref cell of TPanickedAbility
LSTRASG = 0x55701150           # eax = @dest, edx = src value
GETABILITY = 0x557501C0        # TAbilityControl.GetAbility (eax = control, edx = id) -> ability / nil
IS_CLASS = 0x557010C0
SHOWLOOPED = 0x55702914        # ILPACK TImageSequenceList.ShowLooped thunk
AOWHSSET = 0x558FA044          # AoWE.AoWHSSet variable; ability control at +0x80
TCOMBATUNIT_VMT = 0x55715A94

R_SITE = 0x557BCB59
X_SITE, X_VAN = 0x5578196F, bytes.fromhex("ba22000000")   # ShowEx: `mov edx, 0x22` (Turned Undead's block)
X_FN = (0x557812EC, 0x55781A44)                                 # TAbstractUnit.ShowEx
AOWHSMAP = 0x558FA040          # AoWE.AoWHSMap variable; the overlay clock at +0x40


def lstr(s):
    b = struct.pack("<iI", -1, len(s)) + s + b"\0"
    return b + b"\0" * (-len(b) % 4)


def anchor(at):
    return f"call 0x{at + 5:X}\npop edi\nsub edi, 0x{at + 5:X}\n"


def layout():
    lit = lstr(NAME)
    lit_va = SLOT[0]
    name_val = lit_va + 8
    va = (lit_va + len(lit) + 0xF) & ~0xF
    caves = [("lit_name", lit_va, lit)]

    pre = "call 0x%X\npush ebp\nmov ebp, esp\npush esi\npush edi\n" % REGISTER
    at = va + len(asm(pre, va))
    reg = pre + anchor(at) + f"""
        mov  eax, dword ptr [edi + 0x{CELL_PANICKED:X}]
        xor  ecx, ecx
        mov  dl, 1
        call 0x{PANICKED_CREATE:X}
        mov  dword ptr [eax + 0xc], {ABIL_ID:#x}
        push eax
        lea  eax, [eax + 8]
        lea  edx, [edi + 0x{name_val:X}]
        call 0x{LSTRASG:X}
        pop  edx
        mov  eax, ebx
        call 0x{REGISTER:X}
        pop  edi
        pop  esi
        pop  ebp
        ret
    """
    b = asm(reg, va)
    caves.append(("cave_reg", va, b))
    reg_va = va
    va = (va + len(b) + 0xF) & ~0xF

    pre = "pushad\n"
    at = va + len(asm(pre, va))
    show = pre + anchor(at) + f"""
        mov  eax, esi
        mov  edx, {ABIL_ID:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        jz   x_out
        mov  eax, dword ptr [edi + 0x{AOWHSSET:X}]
        test eax, eax
        jz   x_out
        mov  eax, dword ptr [eax + 0x80]
        mov  edx, {ABIL_ID:#x}
        call 0x{GETABILITY:X}
        test eax, eax
        jz   x_out
        mov  eax, dword ptr [eax + 0x1c]
        test eax, eax
        jz   x_out
        mov  edx, dword ptr [ebp - 8]
        add  edx, 0x28
        push edx
        mov  edx, dword ptr [edi + 0x{AOWHSMAP:X}]
        mov  edx, dword ptr [edx + 0x40]
        push edx
        push dword ptr [ebp + 0x0c]
        mov  ecx, dword ptr [ebp - 4]
        add  ecx, 0x20
        xor  edx, edx
        call 0x{SHOWLOOPED:X}
    x_out:
        popad
        mov  edx, 0x22
        ret
    """
    b = asm(show, va)
    caves.append(("c_showex", va, b))
    show_va = va
    va += len(b)
    assert va <= SLOT[1]
    return caves, reg_va, show_va


CAVES, REG_VA, SHOW_VA = layout()
HOOKS = [(R_SITE, b"\xE8" + struct.pack("<i", REGISTER - (R_SITE + 5)),
          b"\xE8" + struct.pack("<i", REG_VA - (R_SITE + 5))),
         (X_SITE, X_VAN, b"\xE8" + struct.pack("<i", SHOW_VA - (X_SITE + 5)))]
INTERIOR = [(X_SITE, X_SITE + 5, X_FN[0], X_FN[1])]


def check_pic():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    ok = {REGISTER, PANICKED_CREATE, LSTRASG, GETABILITY, IS_CLASS, SHOWLOOPED}
    for name, va, blob in CAVES[1:]:
        ins = list(md.disasm(blob, va))
        assert sum(len(x.bytes) for x in ins) == len(blob), name
        for i, x in enumerate(ins):
            if x.mnemonic == "call" and x.op_str == hex(x.address + 5):
                assert ins[i + 1].op_str == "edi" and int(ins[i + 2].op_str.split(",")[1], 16) == x.address + 5
                continue
            if x.mnemonic == "call" or x.mnemonic.startswith("j"):
                if x.op_str.startswith("dword"):
                    continue
                t = int(x.op_str, 16)
                assert t in ok or any(v <= t < v + len(bb) for _n, v, bb in CAVES), "%s -> %08X" % (name, t)
            for m in re.finditer(r"\[(\w+) \+ (0x55[0-9a-f]{6})\]", x.op_str):
                assert m.group(1) == "edi", "DLL address off %s at %08X" % (m.group(1), x.address)
            assert not re.search(r"\[0x55[0-9a-f]{6}\]", x.op_str), "absolute DLL operand at %08X" % x.address


check_pic()


def check_targets():
    d = open(P.TARGET, "rb").read()
    u32 = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]

    def cname(vmt):
        o = P.va2off(d, u32(vmt - 0x20))
        return d[o + 1:o + 1 + d[o]].decode("latin1")
    assert cname(u32(CELL_PANICKED)) == "TPanickedAbility", "CELL_PANICKED moved"
    assert cname(TCOMBATUNIT_VMT) == "TCombatUnit"
    o = P.va2off(d, R_SITE - 2)
    assert d[o:o + 2] == b"\x8b\xc3", "the registration site does not take EAX from EBX"
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re_tools"))
    import ability_names
    ctor = dict(ability_names._from_constructors())                  # noqa: SLF001
    assert ABIL_ID not in ctor, "0x6E is registered by %s" % ctor[ABIL_ID]


if __name__ == "__main__":
    check_targets()
    run("build_liberated", HOOKS, CAVES, SLOT, INTERIOR)
