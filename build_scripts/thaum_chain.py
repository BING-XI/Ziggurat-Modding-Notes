#!/usr/bin/env python
r"""
thaum_chain.py -- the eleven Thaumaturgy windows that sit inside other features' caves.  Not a
build script.  Shared by build_thaumaturgy.py (which writes them) and by the eleven owners
(which accept them as applied).

build_thaumaturgy.py replaces one instruction run inside each owner's cave with a `call` to a
pinned Thaumaturgy entry.  An owner that rebuilt its cave would drop that call without a word, so
each owner passes its caves through accept() before run():
    - where the live file holds Thaumaturgy's call, the expected cave bytes take it, and the
      owner's dry run reads INSTALLED as before;
    - --undo, and an --apply that would rewrite the cave, are REFUSED while the call is in place:
      undo build_thaumaturgy.py first, then re-apply it after the owner.
"""
import struct, sys

import aowepack_patch as P

# pinned entries in build_thaumaturgy.py's slot (5-byte jmps to the routines)
ENTRY = {"fx_ebp": 0x558CF000, "fx_esi": 0x558CF008, "res_ebx_esi": 0x558CF010,
         "res_ebx_ebp": 0x558CF018, "res_esi_ebp": 0x558CF020}

# va: (owner script, the owner's bytes, entry)
SITES = {
    0x558B3237: ("build_searingaura.py", bytes.fromhex("ff9118010000"), "fx_esi"),
    0x558B4537: ("build_rimeaura.py", bytes.fromhex("ff9118010000"), "fx_esi"),
    0x558B4D37: ("build_smokyhaze.py", bytes.fromhex("ff9118010000"), "fx_esi"),
    0x558BEC5B: ("build_staticshield.py", bytes.fromhex("ff9118010000"), "fx_esi"),
    0x558B53E0: ("build_stonegaze.py", bytes.fromhex("89d88b10ff5274"), "res_ebx_esi"),
    0x55842084: ("build_minddecay_oos.py", bytes.fromhex("89d88b10ff5274"), "res_ebx_ebp"),
    0x558BD0E1: ("build_lethe.py", bytes.fromhex("89f08b10ff5274"), "res_esi_ebp"),
    0x558D0891: ("build_eldritch.py", bytes.fromhex("89d88b10ff5274"), "res_ebx_esi"),
    0x558DD0B1: ("build_threads.py", bytes.fromhex("89f08b10ff5274"), "res_esi_ebp"),
    0x558AE56B: ("build_dreadaura.py", bytes.fromhex("89d88b10ff5274"), "res_ebx_esi"),
    0x558AE9B7: ("build_horrorshriek.py", bytes.fromhex("89d88b10ff5274"), "res_ebx_esi"),
}


def installed(va):
    """The bytes build_thaumaturgy.py writes at site `va`: call entry, nops to the same length."""
    _owner, orig, entry = SITES[va]
    return b"\xE8" + struct.pack("<i", ENTRY[entry] - (va + 5)) + b"\x90" * (len(orig) - 5)


def _live(d, va, n):
    o = P.va2off(d, va)
    return bytes(d[o:o + n])


def accept(caves, owner, argv=None):
    """caves: [(name, va, blob)] as passed to aowepack_patch.run.  -> the same list, with
    Thaumaturgy's call in the expected bytes wherever the live file holds it."""
    argv = sys.argv if argv is None else argv
    d = open(P.TARGET, "rb").read()
    out, held, moved = [], [], []
    for name, va, blob in caves:
        b = bytearray(blob)
        for site, (own, orig, _e) in SITES.items():
            if own != owner or not va <= site < va + len(b):
                continue
            k = site - va
            if _live(d, site, len(orig)) != installed(site):
                continue
            if bytes(b[k:k + len(orig)]) == orig:
                b[k:k + len(orig)] = installed(site)
                held.append(site)
            else:
                moved.append(site)
        out.append((name, va, bytes(b)))
    if moved:
        sys.exit("REFUSED: build_thaumaturgy.py holds %s, and this build of %s has other code "
                 "there -- undo build_thaumaturgy.py first" % (
                     ", ".join("%08X" % s for s in moved), owner))
    if held:
        same = all(_live(d, va, len(b)) == b for _n, va, b in out)
        if "--undo" in argv or ("--apply" in argv and not same):
            sys.exit("REFUSED: build_thaumaturgy.py calls in from %s; undo it first, then "
                     "re-apply it after this script." % ", ".join("%08X" % s for s in held))
        print("  chained: build_thaumaturgy.py holds %s (accepted as applied)"
              % ", ".join("%08X" % s for s in held))
    return out


def accept_blob(va, blob, owner, argv=None):
    """The same for a script that holds one cave blob at `va` (build_minddecay_oos.py)."""
    return accept([("cave", va, blob)], owner, argv)[0][2]
