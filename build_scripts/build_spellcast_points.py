#!/usr/bin/env python
r"""
build_spellcast_points.py -- Spell Casting (ability 0x34) gives 10/20/30/40/50 casting points at
levels I..V, as in vanilla (level x 10).  AoWEPACK.dpl only.  Owner's ruling 2026-12-13.

WHAT IT REPLACES
    THero.GetCastingPointsMax 0x55788614 (THero, TLeader and -- since build_spellcast.py's D3 --
    TUnit's VMT +0x128) asks GetAbilityEnabled(0x34) / GetAbilityLevel(0x34) through the item-aware
    VMT +0x148 / +0x144 and maps the level.  Vanilla mapped it inline at 0x55788639
    (`add eax,eax; lea eax,[eax+eax*4]`).  A pre-convention Ziggurat hand edit (2026-07, no script)
    turned those 5 bytes into `call 0x5580BF00`, a 47-byte ladder cave returning 10/20/40/60/90
    (03-abilities-added.md, "Unowned caves on the spellcasting economy").  This script claims that
    cave and rewrites it in place:

        5580BF00  6B C0 0A     imul eax, eax, 10
        5580BF03  C3           ret
        5580BF04  CC x 43      (int3 pad to the cave's old end 0x5580BF2E, so no zero-run scan
                                takes it for free space)

    The call at 0x55788639 stays; build_channeling.py retargets it to its own cave, which calls
    0x5580BF00 and adds Channeling's points.  0x5580BF2F onward is a different hand edit (a split
    prologue, `mov ebp,esp`) and is not touched.

    Every reader follows: the turn-start refill (THero.NewTurn, [unit+0x80] := max), SetCastingPoints'
    clamp, the unit card (AoWz.exe reads VMT +0x128), the AI and the battle.  A unit holding more than
    its new maximum keeps the points until it spends them or the next refill.

RNG    none.  MP: deterministic.
--undo restores the 10/20/40/60/90 ladder (the pre-script Ziggurat state, not vanilla's inline
    formula).  Undo build_channeling.py first only if you also want its call gone; the two are
    independent (it calls 0x5580BF00, which exists in both states).
Records: Ability.pfs record 62 text (build_pfs_typos.py), 06-unit-spellcasting.md, 14-ability-ratings.md,
    the manual's UNIT_CASTING paragraph (build_ziggurat_manual.py).

    python build_scripts/build_spellcast_points.py            dry run + state
    python build_scripts/build_spellcast_points.py --apply
    python build_scripts/build_spellcast_points.py --undo
    python build_scripts/build_spellcast_points.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import run

LADDER = 0x5580BF00
CALL_SITE = 0x55788639
# the live hand-edited ladder: 1 -> 10, 2 -> 20, 3 -> 40, 4 -> 60, 5 -> 90, else level x 10
OLD = bytes.fromhex(
    "83f801" "7414" "83f802" "7413" "83f803" "7412" "83f804" "7413" "83f805" "7412"
    "6bc00a" "c3" "6bc00a" "c3" "b828000000" "c3" "6bc00f" "c3" "6bc012" "c3")
NEW = bytes.fromhex("6bc00a" "c3")
NEW = NEW + b"\xCC" * (len(OLD) - len(NEW))
assert len(OLD) == 47 and len(NEW) == 47

# GetCastingPointsMax, 0x55788614..0x55788643, with the call at +0x25 either to the ladder or to
# build_channeling.py's cave; everything else must be the vanilla body (EBX = self across it).
BODY_HEAD = bytes.fromhex("538bd8ba340000008bc38b08ff9148010000" "84c07416"
                          "ba340000008bc38b08ff9144010000")
BODY_TAIL = bytes.fromhex("5bc333c05bc3")


def checks():
    d = open(P.TARGET, "rb").read()
    o = P.va2off(d, 0x55788614)
    assert d[o:o + len(BODY_HEAD)] == BODY_HEAD, "GetCastingPointsMax's body changed"
    assert d[o + 0x2A:o + 0x30] == BODY_TAIL, "GetCastingPointsMax's tail changed"
    c = P.va2off(d, CALL_SITE)
    assert d[c] == 0xE8, "0x55788639 is no longer a call"
    tgt = CALL_SITE + 5 + struct.unpack_from("<i", d, c + 1)[0]
    print("  0x55788639 calls %08X%s" % (tgt, " (the ladder)" if tgt == LADDER else
                                         " (build_channeling.py's cave)"))
    lo, hi = 0x558AE000, 0x558AE400      # build_channeling.py's slot
    refs = [s for s in P.rel32_into(d, LADDER - 1, LADDER + len(OLD))
            if s != CALL_SITE and not lo <= s < hi]
    if refs:
        sys.exit("ABORT: something else calls into the ladder: %s" % ", ".join("%08X" % s for s in refs))
    if tgt != LADDER:
        # build_channeling.py's cave must still reach the ladder
        if not any(lo <= s < hi for s in P.rel32_into(d, LADDER - 1, LADDER + 1)):
            sys.exit("ABORT: 0x55788639 calls %08X, which does not lead to the ladder" % tgt)


if __name__ == "__main__":
    checks()
    run("build_spellcast_points", [(LADDER, OLD, NEW)], [], (LADDER, LADDER), [])
