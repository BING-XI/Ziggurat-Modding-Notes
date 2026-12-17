#!/usr/bin/env python
r"""
build_flask_range.py -- Throw Explosive Flask takes Hurl Boulder's range on a unit that has Hurl
Boulder.  AoWEPACK.dpl.  Player suggestion, 2026-12-15: "any way to make the alchemical flask get
hurl bolder range on units with hurl boulder?"

THE RULE  When the thrower has Hurl Boulder (ability 0x18), Throw Explosive Flask (0x4F) uses Hurl
Boulder's range instead of its own.  The flask's band is 1 (4 hexes, the card text's "up to 4
hexes"); Hurl Boulder's is 3 (12 hexes).  Everything else about the flask is unchanged: 10 ATK,
15 fire damage, one throw, the scatter, the 7-hex burst, the satchel used up.  The band is read
from Hurl Boulder's live ability object, so a retune of Hurl Boulder's range moves the flask with
it.  Hurl Flaming Skull (0xBF) is a different ability and is not included.

WHERE THE RANGE IS READ  TRangedAttackAbility.GetRangeRA (VMT +0x10C, 0x5576E610) returns the
band.  Its two call sites that matter are hooked, not the getter itself (GetRangeRA is 4 bytes,
too short for a jump, and its VMT slot is shared with other classes):
  M  0x5576E6C4  TRangedAttackAbility.GetCombatMode  `call [ecx+0x10c]` (6 B)
     Every manual-combat range gate converts this mode to hexes: TCombatUnitSelectionControl.
     CalculateRangedPath 0x0041DD77/DB/DBB (the player-facing gate), TCAI.CheckUnit
     0x004174AA/DA/E3, TCAI.EvalBattle 0x00418969/99/A2, and TTacticalCombatUnitHS.SelectAbility
     0x0042315F/49/09 (the cursor radius).  All pass the owner ([TCU+0x4C], a TAbstractUnit) as
     GetCombatMode's EDX, so one hook moves all four.
  F  0x5576ED14  TRangedAttackAbility.fcValidRoundDistance  `call [ecx+0x10c]` (6 B)
     The auto-resolve range: it adds +1/+2/+4 rounds of closing for short/medium/long.  The owner
     here is the fast-combat object's TAbstractUnit (its VMT +0xB8 returns it).
Both sites get a 5-byte call to the cave and a nop; --undo restores the 6 vanilla bytes.
No other caller of GetRangeRA is on the flask's path; the rest are other classes sharing the VMT
slot index (TCombatObject.GetOptimalDamageType) or non-combat ability queries.

CAVE  0x558C3800 (slot 0x558C3800-0x558C3BFF, exclusive; 2026-12-15).
  get_band(EAX = the ability, EDX = the owner) -> AL, the band:
    if ability id (ability+0xC) == 0x4F
       and owner != nil and IsClass(owner, TAbstractUnit)   (cell 0x55710700 -> VMT 0x55710740)
       and owner.vmt[0x148](0x18)                          (GetAbilityEnabled: TUnit is the
                                                             TAbstractUnit method, THero's own
                                                             override adds hero items)
    then take the Hurl Boulder ability object from the global registry
       ([AoWHSSet 0x558FA044]+0x80 -> TAbilityControl.GetAbility(0x18))
       and call its own VMT +0x10C with the same owner, returning that band.
    else tail-jump the original VMT +0x10C with every register restored (so a subclass of
       TRangedAttackAbility that overrides GetRangeRA keeps its own value).
  PIC: one call/pop anchor (EDI) for the TAbstractUnit classref cell 0x55710700 and the AoWHSSet
  global 0x558FA044; calls to IsClass (0x557010C0) and GetAbility (0x557501C0) are rel32.
  The cave saves/restores EBX ESI EDI EDX ECX; only AL is the result.

CARD TEXT  build_satchels_pfs.py's FLASK_DESC (Ability.pfs record 89, 0x4F + 10) now says
"Lobs an unwieldy alchemical flask up to 4 hexes (12 if the thrower has Hurl Boulder)."  The 12 is
Hurl Boulder's current band 3 (12 hexes); the cave reads the live band, so a retune needs only this
sentence changed.  Dwarven Satchels' spell and enchantment texts are unchanged.
The sentence before this change was "Lobs an unwieldy alchemical flask up to 4 hexes. It bursts on
every unit within one hex of where it lands. One throw."

Couplings
  * build_satchels.py registers the flask 0x4F (band 1) and the enchantment 0x4E; the id must
    stay 0x4F.  build_satchels_tc.py's manual-combat halves key on 0x4F too.
  * build_satchels_pfs.py owns the card text.  The cave follows Hurl Boulder's live band; the
    written 12 in the description is a number, so a retune of Hurl Boulder also edits that text.
    ⚠ --undo here restores the two hooks only and leaves the card text; revert that by restoring
    the sentence above in build_satchels_pfs.py and re-running it (its own --undo removes record
    89, not just the sentence).
  * A future hook inside TRangedAttackAbility.GetCombatMode or fcValidRoundDistance must chain
    through this cave's call sites (both sites are 6-byte indirect calls).
  * The AI satchel-target rule (build_satchels.py's cave_vtu) still refuses a unit with any ranged
    attack, so an AI caster will not give the flask to a Hurl Boulder unit; a human caster can,
    and the AI's throw will then use the long range too.

Tested (2026-12-15): launch-proved only -- a hidden copy of Ziggurat/ in a fresh Wine prefix under a
headless display reached the main window (640x480, "Age of Wonders") with the patched AoWEPACK.dpl
and Ability.pfs.  No combat has been run with the feature: the two hooked range reads, the
GetAbilityEnabled test and the longer card text's fit are unproven in play.

    python build_scripts/build_flask_range.py            dry run + state
    python build_scripts/build_flask_range.py --apply
    python build_scripts/build_flask_range.py --undo
    python build_scripts/build_flask_range.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aowepack_patch as P
from aowepack_patch import run
from piccave import pic

FLASK, BOULDER = 0x4F, 0x18
SLOT = (0x558C3800, 0x558C3C00)

AOWHSSET = 0x558FA044
CLASS_CELL, TUNIT_VMT = 0x55710700, 0x55710740
HERO_VMT = 0x55711FEC
TRANGED_VMT = 0x5571E8D4
GETRANGE = 0x5576E610
GETABILITY, ISCLASS = 0x557501C0, 0x557010C0
VALIDROUND = 0x5576ECF0

SITES = {   # name: (va, vanilla, function lo, function hi)
    "M": (0x5576E6C4, bytes.fromhex("ff910c010000"), 0x5576E6B8, 0x5576E6D4),
    "F": (0x5576ED14, bytes.fromhex("ff910c010000"), 0x5576ECF0, 0x5576ED48),
}
GETCOMBATMODE_HEAD = bytes.fromhex("53568bf28bd88bd68bc38b08")      # up to the hooked call
VALIDROUND_HEAD = bytes.fromhex("535657558bf98bea8bf08b4508e85a58fdff8bd88bc58b10" \
                                "ff92b80000008bd08bc68b08")         # up to the hooked call


def build_cave(va):
    src = f"""
    get_band:
        push ebx
        push esi
        push edi
        push edx
        push ecx
        mov  esi, eax
        mov  ebx, edx
        cmp  dword ptr [esi + 0xc], {FLASK:#x}
        jne  normal
        test ebx, ebx
        je   normal
        {{ANC}}
        mov  eax, ebx
        mov  edx, dword ptr [edi + {{UNIT}}]
        call {ISCLASS:#x}
        test al, al
        je   normal
        mov  eax, ebx
        mov  edx, {BOULDER:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        je   normal
        mov  eax, dword ptr [edi + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x80]
        mov  edx, {BOULDER:#x}
        call {GETABILITY:#x}
        test eax, eax
        je   normal
        mov  edx, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x10c]
        jmp  done
    normal:
        mov  eax, esi
        pop  ecx
        pop  edx
        pop  edi
        pop  esi
        pop  ebx
        jmp  dword ptr [ecx + 0x10c]
    done:
        pop  ecx
        pop  edx
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "edi", {"UNIT": CLASS_CELL, "HSSET": AOWHSSET})


CAVES = [("cave_range", SLOT[0], build_cave(SLOT[0]))]
ENTRY = SLOT[0]


def checks():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    _n, va, blob = CAVES[0]
    code = blob.rstrip(b"\x90")
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va))
    assert sum(i.size for i in ins) == len(code), "the cave does not disassemble cleanly"
    for i in ins:
        if "[0x" in i.op_str:
            sys.exit("ABORT: %08X absolute reference in a DPL cave: %s %s" % (i.address, i.mnemonic, i.op_str))
        if i.mnemonic == "push" and i.op_str.startswith("0x"):
            sys.exit("ABORT: %08X push imm (imm8 sign trap): %s" % (i.address, i.op_str))
    d = open(P.TARGET, "rb").read()
    van = open(os.path.join(os.path.dirname(P.GAME), "AoWEPACK.dpl"), "rb").read()
    at = lambda b, v, n: bytes(b[P.va2off(b, v):P.va2off(b, v) + n])
    u = lambda b, v: struct.unpack_from("<I", b, P.va2off(b, v))[0]
    for name, (va, _van, flo, _fhi) in SITES.items():
        if at(van, va, 6) != bytes.fromhex("ff910c010000"):
            sys.exit("ABORT: %s hook site %08X is not the vanilla GetRangeRA call" % (name, va))
        head = GETCOMBATMODE_HEAD if name == "M" else VALIDROUND_HEAD
        if at(van, flo, len(head)) != head:
            sys.exit("ABORT: %s function head is not vanilla" % name)
        if at(d, flo, len(head)) != head:
            sys.exit("ABORT: %s function head changed in the live DLL" % name)
    if u(d, CLASS_CELL) != TUNIT_VMT:
        sys.exit("ABORT: 0x55710700 is not the TAbstractUnit classref")
    if u(d, TUNIT_VMT + 0x148) != 0x5577F5E0:
        sys.exit("ABORT: TAbstractUnit.GetAbilityEnabled's slot moved")
    if u(d, HERO_VMT + 0x148) != 0x5578827C:
        sys.exit("ABORT: THero.GetAbilityEnabled's slot moved")
    if u(d, TRANGED_VMT + 0x10C) != GETRANGE:
        sys.exit("ABORT: TRangedAttackAbility.GetRangeRA's slot moved")
    if at(d, GETRANGE, 4) != bytes.fromhex("8a4028c3"):
        sys.exit("ABORT: GetRangeRA is not `mov al,[eax+0x28]; ret`")


HOOKS = [(va, van, b"\xE8" + struct.pack("<i", ENTRY - (va + 5)) + b"\x90")
         for _n, (va, van, _flo, _fhi) in SITES.items()]
INTERIOR = [(va, va + 6, flo, fhi) for _n, (va, _van, flo, fhi) in SITES.items()]

if __name__ == "__main__":
    checks()
    run("build_flask_range -- Throw Explosive Flask at Hurl Boulder's range (AoWEPACK)",
        HOOKS, CAVES, SLOT, INTERIOR)
