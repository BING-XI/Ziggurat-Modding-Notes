#!/usr/bin/env python
r"""
build_turnundead_area.py -- the AoWEPACK half of the area Turn Undead spell (id 101): damage 2 per
strike, and 3 extra targets in auto-combat.  AoWTCPCK half (each strike lands on 7 hexes in manual
combat, and the aim shows the 7-hex outline): build_turnundead_area_tc.py.  Mana 12:
build_turnundead_area_pfs.py.  Owner's rework 2026-11-05: radius 1, 7 hexes; damage 1 that morning,
2 by the owner's later ruling.  (Prompted by a Leader killed outright, which turned out to be the
touch ability's doing, not the spell's; the owner kept the rework.)

THE SPELL BEFORE  CombatSpells.TTurnUndead.Create @0x557F7B94 writes its combat record:
  +0x34 power 24 (rolled against Resistance, +0x3C = 1), +0x35 damage 6, +0x36 holy (0x40),
  +0x38 strikes 3 (vanilla 1; no script owns that byte), +0x39 range 12.  TCombatSpell.Create
  (0x557F7200) already wrote +0x3A extra auto-combat targets 1 and +0x3B side 2 (the byte at
  0x557F7254).  Each landed strike rolls Vertigo from its holy damage (HitRole(10 - RES)) and, when it
  deals any damage to a survivor, TTurnUndeadSpellCA.Execute (0x557F7B1C) grants Turned (0x22,
  "cannot perform actions", 3 of the unit's own combat turns), as the touch ability does.
DAMAGE  0x557F7BFD  imm8 of `mov byte [eax+1],6` (+0x35): 06 -> 02.  With 3 strikes kept, the expected
  damage per unit is 39-42 % of before at every power-minus-RES gap from -4 to +12 (ExecuteDamageRole,
  01-combat-maths.md §1: any hit deals at least 1), and the chance that at least one strike lands,
  which decides Turned and the Vertigo rolls, is unchanged.  Maximum 6, was 18.  A file holding the
  first tuning (01) is re-tuned in place by --apply and restored to 06 by --undo (PRIOR_DMG).
EXTRA TARGETS  0x557F7C09  `mov byte [eax+4],3 / mov byte [eax+5],0xC` (8 B) ->
  `mov dword [eax+4],0x02030C03 / nop`: +0x38 strikes 3 and +0x39 range 12 unchanged, +0x3A extra
  auto-combat targets 3 (vanilla Mind Decay's count, the other 7-hex spell), +0x3B side 2 rewritten
  with TCombatSpell.Create's own value (checks() asserts 0x557F7254 still holds 2).
  TCombatSpell.fcExecuteCombatCommand (0x557F7838) strikes the target +0x38 times, then for
  +0x3A > 1 picks that many more live units of the target's side in the target's row band that are
  not immune to holy, each struck +0x38 times through the spell's CreateCA, whose undead test makes a
  living pick a fizzle.  The pick is vanilla's (TAoWHSMap.Random, synced); it now runs for this spell.
  Manual combat ignores +0x3A.
Display  GetCombatInfo (0x557F7258) reads the same record, so the info card shows damage 2, and the
  AI's GetCombatDamageValue scales with it.
RNG  none added: two constants in a constructor.  The auto-combat extra-target pick it enables is
  vanilla's P1 SYNCED DRAW (0x557F79B0, 0x557F79D5, host fcExecuteCombatCommand).
No cave.  No .reloc under either site (the absolute `mov dx,[0x557F7C4C]` between them is untouched).
Surgical --undo restores 6 damage and +0x3A = 1.

Couplings
  * ⚠ 0x557F7BFD is listed in damhp_manifest.json (3 -> 6) and fivepct_manifest.json (6); those
    doubling scripts will report it as foreign, like the other deliberate retunes they already list
    (build_damhpdouble.py's dry run aborts on stage 3 foreign bytes with or without this one).
  * build_ai_turnundead_target.py and build_mentaldiscipline.py hook TTurnUndead's VMT and CreateCA,
    not Create; independent.

    python build_scripts/build_turnundead_area.py            dry run + state
    python build_scripts/build_turnundead_area.py --apply
    python build_scripts/build_turnundead_area.py --undo
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import kill_aow, run

CREATE, CREATE_END = 0x557F7B94, 0x557F7C4A
DMG_SITE = 0x557F7BFD
DMG_VANILLA, DMG, PRIOR_DMG = 6, 2, (1,)
REC_SITE = 0x557F7C09
SIDE_CONST = 0x557F7254
STRIKES, RANGE, EXTRAS, SIDE = 3, 12, 3, 2
VMT_TURNUNDEAD = 0x557F42C8

HOOKS = [
    (DMG_SITE, bytes([DMG_VANILLA]), bytes([DMG])),
    (REC_SITE, bytes([0xC6, 0x40, 0x04, STRIKES, 0xC6, 0x40, 0x05, RANGE]),
     b"\xC7\x40\x04" + bytes([STRIKES, RANGE, EXTRAS, SIDE]) + b"\x90"),
]


def checks():
    d = open(P.TARGET, "rb").read()
    at = lambda va, n: d[P.va2off(d, va):P.va2off(d, va) + n]
    u32 = lambda va: struct.unpack("<I", at(va, 4))[0]
    if u32(VMT_TURNUNDEAD - 0x40) != VMT_TURNUNDEAD:
        sys.exit("ABORT: %08X is not a VMT (self-pointer)" % VMT_TURNUNDEAD)
    o = P.va2off(d, u32(VMT_TURNUNDEAD - 0x20))
    if d[o + 1:o + 1 + d[o]] != b"TTurnUndead":
        sys.exit("ABORT: the VMT at %08X is not TTurnUndead" % VMT_TURNUNDEAD)
    # the record writes around both sites: lea eax,[ebx+0x34] / power / damage opcode / type load
    if at(0x557F7BF4, 9) != bytes.fromhex("8d4334c60018c64001"):
        sys.exit("ABORT: TTurnUndead.Create's record writes moved")
    if at(0x557F7BFE, 11) != bytes.fromhex("668b154c7c7f5566895002"):
        sys.exit("ABORT: TTurnUndead.Create's type write moved")
    if at(SIDE_CONST, 1)[0] != SIDE:
        sys.exit("ABORT: TCombatSpell.Create's side byte at %08X is %d, not %d"
                 % (SIDE_CONST, at(SIDE_CONST, 1)[0], SIDE))


def retune(argv):
    """An earlier tuning of the damage byte becomes the current one (--apply) or vanilla (--undo), so
    run() sees a known state.  The record site is untouched.  -> True when a dry run met one."""
    d = open(P.TARGET, "rb").read()
    o = P.va2off(d, DMG_SITE)
    if d[o] not in PRIOR_DMG:
        return False
    if not ("--apply" in argv or "--undo" in argv):
        print("  hook %08X  earlier tuning %02X (--apply re-tunes it to %02X, --undo restores %02X)"
              % (DMG_SITE, d[o], DMG, DMG_VANILLA))
        print("\n(dry run -- nothing written)")
        return True
    new = DMG if "--apply" in argv else DMG_VANILLA
    print("  re-tune %08X: %02X -> %02X" % (DMG_SITE, d[o], new))
    kill_aow()
    with open(P.TARGET, "r+b") as f:
        f.seek(o)
        f.write(bytes([new]))
    return False


if __name__ == "__main__":
    checks()
    if retune(sys.argv[1:]):
        sys.exit(0)
    run("build_turnundead_area -- area Turn Undead (AoWEPACK)", HOOKS, [], (DMG_SITE, DMG_SITE),
        [(REC_SITE, REC_SITE + 8, CREATE, CREATE_END)])
