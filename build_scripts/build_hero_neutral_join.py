#!/usr/bin/env python
r"""
build_hero_neutral_join.py -- heroes of a race the player is Neutral with can emerge and join.
AoWEPACK.dpl, two range tests, two bytes each.  Owner's ruling 2026-12-03.

BEFORE
    A hero joined only a player whose relation with the hero's race was Polite (3) or Friendly (4).
    TRace.GetPlayerRelation @0x5574CE2C returns 0 Hostile, 1 Wary, 2 Neutral, 3 Polite, 4 Friendly
    (StatusValueToStatus @0x5575AC78: value <= 20, 21-40, 41-60, 61-80, > 80).  Both tests were
    `add al,-3 / sub al,2` followed by a carry test, i.e. (relation - 3) < 2 unsigned.

THE CHANGE
    (relation - 2) < 3 unsigned: Neutral, Polite or Friendly.  Relation value 41 or more.

    0x55786DC2  THero.CanJoin               04 FD 2C 02 0F 92 C3 -> 04 FE 2C 03 0F 92 C3   (setb bl)
    0x557526AB  TPlayer.MakeHeroEmerge      04 FD 2C 02 73 36    -> 04 FE 2C 03 73 36      (jae skip)
                (hemFirstHero: the day-1 hero of a Leaders-off game, which does not call CanJoin)

WHO READS THero.CanJoin (vmt +0x194, shared by TLeader)
    TPlayer.MakeHeroEmerge 0x557525A6   the per-turn offer: candidates from the map's hero roster
    THero.OfferToJoin 0x55786EC2        the offer's own window (THeroEmergeEventLog.
                                        CreateHeroJoinEventLog 0x55785D02), Call Hero's weighting
                                        (FindCallHero 0x557ECC4B / 0x557ECCC8), Resurrect Hero and
                                        Animate Hero (0x557EC2CA, 0x557EC832)
    TArmy.GetCanJoinSelection 0x5578FA37 / GetJoinSelection 0x5578FAA4
                                        moving onto an independent army that holds a hero
    So an independent hero met on the map, Refuge heroes included, now also joins a Neutral player.
    One test serves both: the offer's window calls OfferToJoin -> CanJoin again, so widening the
    roster walk alone would list heroes whose own offer then answers "doesn't want to join anymore".

NOT CHANGED: TAbstractUnit.CanJoin @0x557821AC (ordinary units), the hero cap, the level cap, the
price, the waiting periods, the Resurrected rule.  Rolls: none added, removed or moved.
No cave, no .reloc entry under either site.  --undo restores Polite/Friendly.

Record: Zig notes/11-engine-internals.md, "Hero offers".

    python build_scripts/build_hero_neutral_join.py            dry run + state
    python build_scripts/build_hero_neutral_join.py --apply
    python build_scripts/build_hero_neutral_join.py --undo
"""
import sys
sys.dont_write_bytecode = True
import aowepack_patch as P

CANJOIN = 0x55786DC2
FIRSTHERO = 0x557526AB
hooks = [
    (CANJOIN, bytes.fromhex("04fd2c020f92c3"), bytes.fromhex("04fe2c030f92c3")),
    (FIRSTHERO, bytes.fromhex("04fd2c027336"), bytes.fromhex("04fe2c037336")),
]

if __name__ == "__main__":
    P.run("build_hero_neutral_join", hooks, [], (CANJOIN, CANJOIN), [])
