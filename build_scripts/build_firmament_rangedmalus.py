#!/usr/bin/env python
r"""
build_firmament_rangedmalus.py -- the underground ranged malus applies on the cave levels only:
Caverns 1, Depths 2, Abyss 4 and Dungeon I..XXIV 6..29; never on Surface 0, Firmament 3 or the
Faery 5.

WHAT
----
A ranged attacker without Night Vision (0x27) takes -4 ATK below the surface: the Cave/Depths
malus, `sub bl,4`, doubled by stage 12 of the 5% conversion.  The vanilla test reads
`level != 0`, so the Firmament counted as underground.  Owner ruling 2026-09-24: exclude the
Firmament.  2026-11-01 (the shared numbering, Inioch/Shared_Level_Numbering.md): the Dungeon
slots 6..29 are caves, the Faery 5 is not.

THE SITE -- the unowned cave 0x5580C240 (12-re-toolchain.md cave table), clean layout
    5580C261  83 EC 03        sub  esp, 3
    ...                                                  ; EAX unit, EDX @x, ECX @y, push @level
    5580C273  E8 1C 2B F7 FF  call TAbstractUnit.GetLocation   <-- v2: call loc_cls
    5580C278  8A 44 24 02     mov  al, [esp+2]                 ; the level, read for this test only
    5580C27C  83 C4 03        add  esp, 3
    5580C27F  3C 00           cmp  al, 0              <-- v1: test al, al
    5580C281  74 03           je   0x5580C286         <-- v1: jp   0x5580C286  (PF=1 -> no malus)
    5580C283  80 EB 04        sub  bl, 4              ; malus, fivepct_manifest.json stage 12
    5580C286  5E              pop  esi
    5580C287  C3              ret

v1 (2026-09-24): `test al,al / jp` skips the malus when the level byte has even parity: 0 and 3
(and 0xFF, no location) skip, 1, 2 and 4 take it.  Parity cannot express the shared numbering
(5 = 101 and 6 = 110 are both even).
v2 (2026-11-01): the call is retargeted to loc_cls (0x558CD000), which runs GetLocation with the
caller's own arguments and then rewrites the level byte to its class: 1 (odd parity, malus) for
a slot set in CAVE_MASK, else 0 (no malus).  v1's test stays as it is.  The level byte has no
reader after the test (`add esp,3` drops it).  0xFF and anything above 29 classify as 0, as v1
did for 0xFF.
v2.1 (2026-11-02): the caller passes @x as `esp+3` after its push, the top byte of its own pushed
@level, so GetLocation's x write corrupts that pointer.  v2 re-read it after the call and faulted
for every unit with x != 0 (loading any game with ranged units, e.g. a PBEM turn); loc_cls now
keeps @level in EBX from before the call.  The caller's offset is left as it is: its stray byte
lands in an argument slot that is popped by then.

COUPLING
    * build_marksmanship_atk2.py (DO NOT APPLY, owner ruling 2026-09-24) moves this body +2 and
      re-encodes its one rel32, assuming that call targets GetLocation; with v2 its dry run no longer
      reports CLEAN.  This script still finds the site in either layout.
    * build_marksmanship8.py hooks the cave (`call 0x5580C240` @0x5576E689); untouched.
    * The malus immediate (site + 6) is fivepct_manifest.json's stage-12 row; untouched.

Not a roll.  PIC: rel32 only.  Slot 0x558CD000-0x558CD0FF, exclusive.  Surgical --undo (both
sites back to vanilla, slot zeroed).

USAGE
    python build_firmament_rangedmalus.py            verify / dry run (writes nothing)
    python build_firmament_rangedmalus.py --apply
    python build_firmament_rangedmalus.py --undo
    python build_firmament_rangedmalus.py --dis
"""
import struct
import sys

sys.dont_write_bytecode = True
import aowepack_patch as P  # noqa: E402
from aowepack_patch import asm, run  # noqa: E402

CAVE = 0x5580C240
SITE_CLEAN = 0x5580C27F              # cave starts 02 D8        (add bl,al)
SITE_ATK2 = 0x5580C281               # cave starts 00 C0 02 D8  (atk2's add al,al inserted)
HEAD_CLEAN = b"\x02\xD8"
HEAD_ATK2 = b"\x00\xC0\x02\xD8"
PRE = bytes.fromhex("8A442402" "83C403")        # mov al,[esp+2] ; add esp,3
OLD = bytes.fromhex("3C007403")                  # cmp al,0 ; je +3
NEW = bytes.fromhex("84C07A03")                  # test al,al ; jp +3
CALL_BACK = 12                                   # the GetLocation call sits 12 B before the site
GETLOCATION = 0x5577ED94                         # AoWE.TAbstractUnit.GetLocation, ret 4
FN = (CAVE, 0x5580C288)

SLOT = (0x558CD000, 0x558CD100)
LOC_CLS = SLOT[0]
MAX_SLOTS = 30
CAVE_SLOTS = [1, 2, 4] + list(range(6, MAX_SLOTS))
CAVE_MASK = sum(1 << s for s in CAVE_SLOTS)


def classify(level):
    """What loc_cls writes back: 1 = take the malus, 0 = not."""
    return 1 if level < MAX_SLOTS and (CAVE_MASK >> level) & 1 else 0


def model():
    for level in range(256):
        skip = bin(classify(level)).count("1") % 2 == 0          # PF after test al,al
        want_skip = level not in CAVE_SLOTS
        assert skip == want_skip, level
    return True


SRC = f"""
    push ebx
    mov  ebx, dword ptr [esp+8]          // @level, kept before GetLocation writes @x over its top byte
    push ebx                             // GetLocation's stack argument, a copy
    call {GETLOCATION:#x}                // EAX/EDX/ECX are still the caller's arguments; ret 4
    movzx eax, byte ptr [ebx]
    cmp  eax, {MAX_SLOTS - 1}
    ja   _no
    mov  edx, {CAVE_MASK:#x}
    bt   edx, eax
    jae  _no
    mov  byte ptr [ebx], 1               // a cave level: odd parity, the malus
    pop  ebx
    ret  4
_no:
    mov  byte ptr [ebx], 0               // Surface, Firmament, Faery, no location
    pop  ebx
    ret  4
"""


def locate(d):
    head = bytes(d[P.va2off(d, CAVE):P.va2off(d, CAVE) + 4])
    if head[:4] == HEAD_ATK2:
        return SITE_ATK2, "atk2 applied (+2)"
    if head[:2] == HEAD_CLEAN:
        return SITE_CLEAN, "atk2 not applied"
    sys.exit("ABORT: cave %08X starts %s -- neither layout this script knows" % (CAVE, head.hex(" ")))


def check_context(d, site):
    o = P.va2off(d, site)
    if bytes(d[o - 7:o]) != PRE:
        sys.exit("ABORT: %08X is not preceded by `mov al,[esp+2] / add esp,3` (%s)"
                 % (site, bytes(d[o - 7:o]).hex(" ")))
    tail = bytes(d[o + 4:o + 9])
    if tail[:2] != b"\x80\xEB" or tail[3:5] != b"\x5E\xC3":
        sys.exit("ABORT: %08X is not followed by `sub bl,imm8 / pop esi / ret` (%s)"
                 % (site, tail.hex(" ")))
    return tail[2]


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def main():
    model()
    d = open(P.TARGET, "rb").read()
    site, layout = locate(d)
    malus = check_context(d, site)
    call_site = site - CALL_BACK
    blob = asm(SRC, LOC_CLS)
    assert len(blob) <= SLOT[1] - SLOT[0]
    print("  cave %08X (%s), site %08X, call %08X, malus sub bl,%d; loc_cls %d B, mask %08X"
          % (CAVE, layout, site, call_site, malus, len(blob), CAVE_MASK))
    hooks = [(site, OLD, NEW),
             (call_site, call_to(call_site, GETLOCATION), call_to(call_site, LOC_CLS))]
    run("build_firmament_rangedmalus", hooks, [("loc_cls", LOC_CLS, blob)], SLOT,
        [(site, site + 4, FN[0], FN[1]), (call_site, call_site + 5, FN[0], FN[1])])


if __name__ == "__main__":
    main()
