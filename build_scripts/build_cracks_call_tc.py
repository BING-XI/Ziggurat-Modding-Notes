#!/usr/bin/env python
r"""
build_cracks_call_tc.py -- the AoWTCPCK half of Cracks Call (id 99): its manual-combat class, and a
cursor and click that refuse a target the spell cannot strike.  AoWEPACK half (the spell, its
forced 15 + d15 roll, the AI values): build_cracks_call.py.  Data: build_cracks_call_pfs.py.
Owner's design 2026-11-03 (05-spells-added.md, "Death/Earth: Cracks Call").

CLASS  SpellTypes[99] = 7, the single-unit class of Vaporize, Lethargy and Embrittle: the record's
  effect slot 0 plays on the target unit, then TCAbRangedTE.Execute re-anchors the raw seed from a
  synced draw and calls the spell's CreateCA (+0x78) on it.  Every per-id switch keeps 99 on its
  default, as Vaporize's id is: NextStrike (0x0040F0E3, ids 100-130), TCAI.CheckUnit (0x00415C2B,
  ids 100-128; the default values the target by tcGetDamageValueEx, which build_cracks_call.py
  makes 0 for a refused target, and CheckUnit skips a target valued 0) and the ranged preview
  (0x0042827A, ids 104-130).  build_spell_unit_target.py's UNIT_ONLY holds 99, so an empty hex
  is refused too.
REFUSED TARGETS  a unit whose combat object (HS +0x1C, a TTacticalCombatUnit) answers Flying (0x01),
  Floating (0x3B) or Wind Walking (0xA5) through VMT +0xA8 -- where build_wotw_field_tc.py's g_air
  grounds a flyer inside Weight of the World's field, so a grounded flyer may be struck -- or whose
  immunity types (+0x7C) hold Physical (0x80).  The same test as build_cracks_call.py's cave_bad.
  Only while the selected HS is casting ([hs+0x34] == 0x34) spell 99 ([hs+0x38]).
    K  0x0041F648  MouseDownEvent's unit-target `call ExecuteMoveSelection` (5 B) -> call cave_k:
                   a refused target returns without casting (the caller then exits at 0x0041F6D4);
                   anything else tail-jumps to ExecuteMoveSelection with EAX kept.  [ebp-8] = the
                   clicked hex's unit HS.
    U  0x0041F9EC  UpdateMoveCursor's spell-target accept, `mov eax,[ebp-4] / cmp word [eax+0x2c],
                   0x50` (8 B) -> jmp cave_u + 3 nop: a refused target jumps to 0x0041FA0B, the
                   refusal frame 0x59 vanilla's side test uses; else the 8 bytes are replayed and
                   0x0041F9F4's `jb` reads their flags.  [ebp-0x10] = the selected HS, [ebp-0x14]
                   = the hovered unit's.  Spellcasting's GetCombatMode (+0x84) is 0, so a cast
                   always takes this branch, never the melee one at 0x0041F906.
MULTIPLAYER / REPLAYS  local input and cursor only: a refused click issues no command; no state, no
  random draws.  The battle AI does not pass either site.
Slot 0x0044E000-0x0044E1FF, exclusive.  PIC (rel32 only).  Surgical --undo.

    python build_scripts/build_cracks_call_tc.py            dry run + state
    python build_scripts/build_cracks_call_tc.py --apply
    python build_scripts/build_cracks_call_tc.py --undo
    python build_scripts/build_cracks_call_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run

SPELL_ID = 99
import spelltypes                                  # noqa: E402
SPELLTYPES, CLASS = spelltypes.table_va(), 0x07     # the live table (build_spelltypes_relocate.py)
AB_CAST = 0x34
AIR_IDS = (0x01, 0x3B, 0xA5)             # Flying, Floating, Wind Walking
PHYS = 0x80
SLOT = (0x0044E000, 0x0044E200)
K_SITE, EXEC_MOVE = 0x0041F648, 0x0041E408
U_SITE, U_RESUME, U_REFUSE = 0x0041F9EC, 0x0041F9F4, 0x0041FA0B
U_VAN = bytes.fromhex("8b45fc6683782c50")   # mov eax,[ebp-4] / cmp word [eax+0x2c],0x50
GET_HS = 0x0041D2E8                          # TCombatUnitSelectionControl.GetTCUnitHS (EAX = ctrl)
MOUSEDOWN, CURSOR_FN, CURSOR_END = 0x0041EE28, 0x0041F6E8, 0x0041FD08
A = {}


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def c_bad(va):
    """EAX = a TTacticalCombatUnit (or nil) -> EAX = 1 when Cracks Call refuses it.  Keeps EBX,
    ESI, EDI, EBP."""
    tests = "".join(f"""
        mov  eax, ebx
        mov  edx, {ab:#x}
        mov  ecx, dword ptr [ebx]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  b_yes
""" for ab in AIR_IDS)
    return asm(f"""
        push ebx
        mov  ebx, eax
        test ebx, ebx
        je   b_yes
{tests}
        mov  eax, ebx
        mov  ecx, dword ptr [ebx]
        call dword ptr [ecx + 0x7c]
        test al, {PHYS:#x}
        jne  b_yes
        xor  eax, eax
        pop  ebx
        ret
    b_yes:
        mov  eax, 1
        pop  ebx
        ret
    """, va)


def c_k(va):
    return asm(f"""
        push eax
        call {GET_HS:#x}
        test eax, eax
        je   k_go
        cmp  dword ptr [eax + 0x34], {AB_CAST:#x}
        jne  k_go
        cmp  dword ptr [eax + 0x38], {SPELL_ID}
        jne  k_go
        mov  eax, dword ptr [ebp - 8]
        test eax, eax
        je   k_go
        mov  eax, dword ptr [eax + 0x1c]
        call {A['bad']:#x}
        test al, al
        jne  k_no
    k_go:
        pop  eax
        jmp  {EXEC_MOVE:#x}
    k_no:
        pop  eax
        ret
    """, va)


def c_u(va):
    return asm(f"""
        mov  eax, dword ptr [ebp - 0x10]
        test eax, eax
        je   u_van
        cmp  dword ptr [eax + 0x34], {AB_CAST:#x}
        jne  u_van
        cmp  dword ptr [eax + 0x38], {SPELL_ID}
        jne  u_van
        mov  eax, dword ptr [ebp - 0x14]
        test eax, eax
        je   u_van
        mov  eax, dword ptr [eax + 0x1c]
        call {A['bad']:#x}
        test al, al
        je   u_van
        jmp  {U_REFUSE:#x}
    u_van:
        mov  eax, dword ptr [ebp - 4]
        cmp  word ptr [eax + 0x2c], 0x50
        jmp  {U_RESUME:#x}
    """, va)


BUILDERS = [("bad", c_bad), ("k", c_k), ("u", c_u)]


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x100)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            A[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    if rb(K_SITE - 3, 3) != b"\x8b\x45\xfc":
        sys.exit("ABORT: `mov eax,[ebp-4]` is not before %08X" % K_SITE)
    if rb(U_REFUSE, 9) != bytes.fromhex("8b45fc66c7402c5900"):
        sys.exit("ABORT: %08X is not the refusal frame 0x59" % U_REFUSE)
    if rb(U_RESUME, 1) != b"\x72":
        sys.exit("ABORT: %08X is not the `jb` that reads the replayed cmp" % U_RESUME)
    tbl = rb(SPELLTYPES, 131)
    if tbl[121] != CLASS:
        sys.exit("ABORT: Vaporize's SpellTypes byte is not %#x" % CLASS)


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    hooks = [(SPELLTYPES + SPELL_ID, b"\x00", bytes([CLASS])),
             (K_SITE, call_to(K_SITE, EXEC_MOVE), call_to(K_SITE, A["k"])),
             (U_SITE, U_VAN, jmp_to(U_SITE, A["u"], len(U_VAN)))]
    interior = [(K_SITE, K_SITE + 5, MOUSEDOWN, CURSOR_FN),
                (U_SITE, U_SITE + len(U_VAN), CURSOR_FN, CURSOR_END)]
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_cracks_call_tc -- Cracks Call (AoWTCPCK)", hooks, blobs, SLOT, interior)


if __name__ == "__main__":
    main()
