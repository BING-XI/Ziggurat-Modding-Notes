#!/usr/bin/env python
r"""
build_expandname_inherent.py -- the hero level-up dialog names a multi-level ability's next level
from the hero's OWN level, not from a level received from another unit.  AoWEPACK.dpl only.
2026-12-05, from the owner's report: a hero with no Leadership of his own, standing in another
unit's Leadership I aura, was offered "Leadership II"; Add gave him Leadership I.

THE DEFECT (vanilla code: TMultiLevelAbility.ExpandName is byte-identical to the root DLL)
    TMultiLevelAbility.ExpandName @0x557652BC (ability VMT +0xCC) builds the offered name as
    GetLevelName(GetLevel(owner) + 1), dispatching GetLevel through VMT +0x70.  Its three siblings
    all dispatch VMT +0x94 GetInherentLevel instead:
        ExpandCost     @0x557652E4  cost[inherent + 1]
        GetSkillPoints @0x55765348  sum of cost[1 .. inherent]
        CanExpand      @0x55765308  inherent < cap     (TLeadershipAbility.CanExpand @0x557663A8
                                                        reads the record's own byte directly)
    and Expand @0x55765378 increments the record's own byte [rec+0x0C].  So the price shown, the
    price charged and the level granted were already the own level's next one; only the name was
    not.  For five of the six classes that share this function (TMultiLevelAbility, TTransport,
    TSpellCasting, TVision, TMarksmanship) +0x70 and +0x94 are two functions with the same body
    (`[rec+0x0C]`), so nothing shows.  TLeadershipAbility.GetLevel @0x557661C4 is
    max(own [rec+0x0C], received [rec+0x10]): a hero in an aura of level N with own level K < N
    was offered "Leadership N+1" and got K+1.  Vanilla hid it: its Leadership had one level and
    its GetLevelName ignored the level (build_leadership4.py gave it I..IV).
    Turn Undead and Dispel Magic have their own ExpandName over their own GetLevel, which reads
    only the owner's own record or bit; they have no received level and are not touched.

THE FIX
    0x557652BC  the function is rewritten in place (37 B, its own extent up to and including the
                `ret`; the 3 pad bytes after it stay): `call [ecx+0x94]` in place of
                `call [ecx+0x70]`.  The longer call fits because the vanilla body carries three
                redundant register moves and a `push esi` it no longer needs.
    No cave, no absolute operand, no .reloc entry in the extent; PIC.  No draw.  Display only:
    the name string is never sent to another player, so mixed builds cannot desync on it.
    Every caller goes through VMT +0xCC: the level-up dialog's cave_fill (build_herodlg_columns.py)
    and the editor's ability list (build_deved_medalfilter.py), whose owners are library sets with
    no received level.

    python build_scripts/build_expandname_inherent.py            dry run + state
    python build_scripts/build_expandname_inherent.py --apply
    python build_scripts/build_expandname_inherent.py --undo
    python build_scripts/build_expandname_inherent.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as AP
from aowepack_patch import asm, run

if os.environ.get("AOW_GAME_DIR"):      # a copy: it locks no live file, so stop nothing
    AP.kill_aow = lambda: print("  AOW_GAME_DIR is set (a copy): no running program is stopped")

FN = 0x557652BC                         # TMultiLevelAbility.ExpandName
FN_END = 0x557652E1                     # one past its `ret`; `lea eax,[eax]` pad follows
ORIG = bytes.fromhex("5356578bf98bf28bd88bd68bc38b08ff5170"
                     "8bd0428bcf8bc38b18ff930c0100005f5e5bc3")
SLOT_GETLEVEL, SLOT_INHERENT, SLOT_EXPANDNAME, SLOT_LEVELNAME = 0x70, 0x94, 0xCC, 0x10C
MLA_GETLEVEL, MLA_INHERENT = 0x557651D8, 0x55765200
# The six classes whose VMT +0xCC is this function, and what +0x70 must be for the reasoning in
# the docstring to hold: Leadership's own getter, the base getter for the other five.
SHARERS = {0x5571DFD0: ("TMultiLevelAbility", MLA_GETLEVEL),
           0x5571E160: ("TTransportAbility", MLA_GETLEVEL),
           0x55722008: ("TLeadershipAbility", 0x557661C4),
           0x55722B30: ("TSpellCastingAbility", MLA_GETLEVEL),
           0x557B502C: ("TVisionAbility", MLA_GETLEVEL),
           0x557B7144: ("TMarksmanshipAbility", MLA_GETLEVEL)}
assert len(ORIG) == FN_END - FN


def build():
    code = asm(f"""
        push ebx
        push edi
        mov  edi, ecx
        mov  ebx, eax
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {SLOT_INHERENT:#x}]
        lea  edx, [eax + 1]
        mov  ecx, edi
        mov  eax, ebx
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + {SLOT_LEVELNAME:#x}]
        pop  edi
        pop  ebx
        ret
    """, FN)
    assert len(code) <= len(ORIG), "rewrite is %d B, the function has %d" % (len(code), len(ORIG))
    return code + b"\x90" * (len(ORIG) - len(code))


def check_classes(d):
    """The premise, read from the file: who shares the function, and that base GetLevel and
    GetInherentLevel are still one body (so the five non-Leadership classes cannot change)."""
    def dword(va):
        return struct.unpack_from("<I", d, AP.va2off(d, va))[0]
    want = struct.pack("<I", FN)
    found, pos = set(), d.find(want)
    while pos >= 0:
        for vsize, vaddr, rsize, raw in AP.sections(d)[1]:
            if raw <= pos < raw + rsize:
                found.add(AP.IMAGE_BASE + vaddr + (pos - raw) - SLOT_EXPANDNAME)
        pos = d.find(want, pos + 1)
    if found != set(SHARERS):
        sys.exit("ABORT: the classes pointing VMT +0xCC at ExpandName changed: %s"
                 % ", ".join("%08X" % v for v in sorted(found ^ set(SHARERS))))
    for vmt, (name, getlevel) in sorted(SHARERS.items()):
        g, i = dword(vmt + SLOT_GETLEVEL), dword(vmt + SLOT_INHERENT)
        if g != getlevel or i != MLA_INHERENT:
            sys.exit("ABORT: %s +0x70/+0x94 = %08X/%08X, expected %08X/%08X"
                     % (name, g, i, getlevel, MLA_INHERENT))
    # Both bodies are 0x28 B with one `call rel32` (GetAbilityData) at +0x0F; everything else is
    # register moves and rel8 jumps, so equal bytes around the rel32 and equal call targets mean
    # equal behaviour.
    a, b = (bytes(d[AP.va2off(d, va):AP.va2off(d, va) + 0x28]) for va in (MLA_GETLEVEL, MLA_INHERENT))
    ta, tb = (va + 0x14 + struct.unpack_from("<i", x, 0x10)[0]
              for va, x in ((MLA_GETLEVEL, a), (MLA_INHERENT, b)))
    if a[0x0F] != 0xE8 or a[:0x10] != b[:0x10] or a[0x14:] != b[0x14:] or ta != tb:
        sys.exit("ABORT: TMultiLevelAbility.GetLevel and GetInherentLevel no longer share a body")
    print("  6 classes share ExpandName; only TLeadershipAbility's GetLevel differs from GetInherentLevel")


NEW = build()
hooks = [(FN, ORIG, NEW)]

if __name__ == "__main__":
    check_classes(open(AP.TARGET, "rb").read())
    if "--dis" in sys.argv:
        AP.show([("vanilla ExpandName", FN, ORIG), ("rewritten ExpandName", FN, NEW)])
    # No cave: the slot is empty, so run() zeroes nothing and only reads and writes the hook.
    run("build_expandname_inherent", hooks, [], (FN, FN), [(FN, FN_END, FN, FN_END)])
