#!/usr/bin/env python
r"""
build_shipyard_cost.py -- building a shipyard costs 50 gold (was 20 before this script; 100 from
2026-11-16 to 2026-11-17; vanilla 50).  AoWEPACK.dpl, one immediate.  Owner's rulings 2026-11-16
(100) and 2026-11-17 (50).

The price is the cost out-parameter of Shipyard.TShipyardConstructionControl.GetInfo
(@0x557C76D0, the control's VMT slot +0x4C):

    0x557C7748  C7 00 14 00 00 00 -> C7 00 32 00 00 00     (mov dword [eax], 20 -> 50)

eax is [ebp+0xC], the 4th parameter: TConstructionControl.CanConstruct @0x557711D0 pushes
@[ebp-8] first and compares that with the player's gold [player+0xC4].  The next instruction
(0x557C7751, [ebp+8]) is the build time, 2 turns, unchanged.  The 20 was an undocumented hand
edit of vanilla's 50 that build_shipyard_income.py asserted as part of its install fingerprint;
that script no longer checks this byte.  No .reloc entry on the instruction.

50 is vanilla's own value, so the live byte now equals the pristine DLL's and byte-diff tools
(ghidra_annots.py, a live-vs-vanilla diff) no longer list the site; this script is still its
owner, and --undo still restores 20.

RE-TUNE: the 100-gold tuning (C7 00 64 00 00 00) is a known prior state.  --apply rewrites it to
50 in place; --undo restores 20 from either tuning.

WHO READS IT -- every reader goes through GetInfo, so they move together:
    TConstructionControl.CanConstruct  "not enough gold" below the cost (humans and the AI)
    TConstructStructureTE.Execute @0x55761E40  deducts the cost when the build starts
    AoWz.exe build dialog @0x43169C    the cost column

NOT CHANGED: the repair price (Rebuild, 10 gold and 1 turn at 0x557C7605/0x557C7609) and the
Tower (10 gold, hand edit at 0x557C3894).

RNG: none.

    python3 -B build_scripts/build_shipyard_cost.py            dry run + state
    python3 -B build_scripts/build_shipyard_cost.py --apply
    python3 -B build_scripts/build_shipyard_cost.py --undo
"""
import os, sys
sys.dont_write_bytecode = True
import aowepack_patch as P

SITE = 0x557C7748
PRE = bytes.fromhex("c70014000000")     # 20, the live value before this script (--undo target)
PRIOR = bytes.fromhex("c70064000000")   # 100, the 2026-11-16 tuning
NEW = bytes.fromhex("c70032000000")     # 50
hooks = [(SITE, PRE, NEW)]


def retune_prior(argv):
    """Handle the prior 100-gold tuning, which P.run would call foreign. Returns True if done."""
    d = open(P.TARGET, "rb").read()
    o = P.va2off(d, SITE)
    if d[o:o + len(PRIOR)] != PRIOR:
        return False
    print("build_shipyard_cost -- %s" % P.TARGET)
    print("  hook %08X  prior tuning (100 gold)" % SITE)
    if P.relocs_in(d, SITE, SITE + len(PRIOR)):
        sys.exit("ABORT: a .reloc entry lies under the hook")
    if "--apply" in argv:
        want, what = NEW, "RE-TUNED in place: 100 -> 50 gold"
    elif "--undo" in argv:
        want, what = PRE, "UNDONE: 100 -> 20 gold"
    else:
        print("state: PRIOR TUNING (100 gold) -- --apply re-tunes it to 50, --undo restores 20")
        print("\n(dry run -- nothing written)")
        return True
    P.kill_aow()
    with open(P.TARGET, "r+b") as f:
        f.seek(o)
        f.write(want)
    print(what)
    return True


if __name__ == "__main__":
    if not retune_prior(sys.argv[1:]):
        P.run("build_shipyard_cost", hooks, [], (SITE, SITE), [])
