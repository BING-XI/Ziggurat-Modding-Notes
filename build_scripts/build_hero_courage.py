#!/usr/bin/env python
r"""
build_hero_courage.py -- AI heroes and leaders fear melee retaliation half as much, and AI hero
melee is valued at 80 % instead of 50 %.  AoWTCPCK.dpl, tactical combat only.

Ported from Inioch's AoWx 1.37.405 (`Inioch/share9/claude memory 2026-10-21/hero-tactical-courage.md`,
"ROOT CAUSE" and "PATCH APPLIED"; his `build_hero_melee_courage.py`, read only, never run here).  His
tester confirmed it in AoWx on 2026-08-15.  His three addresses hold the same bytes in our vanilla
root copy and in the live file (verified 2026-11-05).  His AoO-awareness caves are not ported.

WHY
---
Every AI attack is scored by `TCAI.tcDVtoDEV 0x413664` (EAX cai, EDX ourDV, ECX theirDV, [ebp+8]
TARGET, [ebp+0xC] SELF, ret 8):

    DEV = (V(TARGET)*aT*ourDV - V(SELF)*aS*theirDV) / 100

V is `[vmt+0x5C]` GetTargetStrength; a is x2 when the strategic unit `IsClass THero` and x2 again
when it `IsClass TLeader`.  TLeader's parent is THero (AoWEPACK VMT 0x55712238 -> 0x55711FEC), so a
leader gets x4.  On the SELF side this makes an AI hero fear retaliation twice and a leader four
times as much as a unit of the same value.  `CheckUnit`'s melee arm then passes hero melee to
`MultDEV 0x414418` with multiplier 50 (units 100): a positive score is halved, and a negative one,
which MultDEV divides by the multiplier, is doubled.  An AI hero with no spell left therefore
rarely attacks anything that hits back.

THE CHANGE -- two bytes written, three sites anchored
    0041371B  6B 45 EC [02]           -> 01   imul eax,[ebp-0x14],2   hero SELF amp    x2 -> x1
    0041373E  6B 45 EC [02]              02   imul eax,[ebp-0x14],2   leader SELF amp, kept:
                                                                      a leader's net x4 -> x2
    0041572C  C7 45 EC [32] 00 00 00  -> 50   mov [ebp-0x14],50       hero melee pct  50 -> 80
The TARGET-side amps 0x4136A8 / 0x4136CB stay 2 / 2: an enemy hero or leader stays worth x2 / x4
as a target.  Immediates inside existing instructions: nothing displaced, no cave, no .reloc under
the written bytes (--apply refuses otherwise).

WHERE THE SELF AMP REACHES A SCORE -- all 22 callers of tcDVtoDEV (20 vanilla, 2 Ziggurat caves)
The SELF term is multiplied by ECX (theirDV).  One caller passes a non-zero ECX whose result is used:
    0x415535  CheckUnit melee: ECX = TMeleeRound.GetDefenderDV (the retaliation), SELF = the mover.
              It sets the melee score [ebp-0x64] (0x415551), from which the aiMelee move is built.
              A score <= 0 for a hero with company while [cai+0x30] is set proposes no melee at all
              (0x4156D2), so fewer hero attacks are dropped there.
    0x416EEC  CheckUnit touch: ECX = the valuation record's [ebp-0xA0] (0 for Self Destruct 0x41),
              but vanilla overwrites the result at 0x416F44 / 0x416F65 (both ECX 0) before any read,
              and nothing jumps past those writes.  No effect.
Every other caller sets ECX = 0 (xor ecx,ecx), so the change has no effect there:
    MakeTerrainPath 0x413E53 -- the attack-of-opportunity cost.  TARGET is the AI's own mover there
              and SELF the adjacent enemy, so a hero's x2 / leader's x4 AoO cost is the TARGET amp,
              unchanged.  The trap build_ai_ram_breach.py documents does not arise.
    EvalAll 0x414662 / 0x414688 / 0x4146CD / 0x414717;
    EvalHex 0x4148B9 / 0x4148E2 / 0x414936 / 0x41498C / 0x4149FB / 0x414A4E / 0x414C63 / 0x414CC3;
    CheckUnit spell 0x415B5B / 0x415B7C, touch 0x416F44 / 0x416F65, ranged 0x4174FE;
    build_ai_selfheal.py cave_prop 0x43A5DC; build_rally.py cave_aiprop 0x43BA55.
The melee pct feeds only MultDEV at 0x415748 and that aiMelee CreateMove (0x415766).

WHO IS AFFECTED
    THero and TLeader movers on whichever side the TCAI plays: AI players, and a human player's units
    handed to the AI (Space / Auto, build_unit_ai.py).  Auto-resolve does not use TCAI.

COUPLINGS
    build_ai_touch_herovalue.py set hero/leader touch to x50 as "hero melee's own value".  Hero melee
        is now x80 and touch stays x50 (owner's ruling); build_ai_selfheal.py's HERO_PCT copies the
        touch value.  A hero's melee now outranks its own touch or self-heal by 80 : 50.  The touch
        script reads 0x415729 for its dry-run display only.
    build_ai_ram_breach.py hooks 0x413673 (8 B) with a resume anchor at 0x41367B (3 B) in the same
        function; this script anchors 0x4136E6..0x41374C and 0x415714..0x41574D.  Disjoint: either
        can be applied or undone first.
    build_ai_ranged_walkvalue.py, build_ai_hero_gate.py, build_ai_selfheal.py,
        build_ai_moveranged_guard.py, build_combat_ai_budget.py, build_panic_nomelee.py (hook
        0x415478, melee arm) and build_skirmisher.py (CheckUnit entry): no byte in common.

No RNG: two immediates in a pure scorer; no draw of either generator is added, moved or gated.

UNPROVEN
    Whether x1 / 80 % turns heroes into suicidal attackers.  Still in place: the hero's UnitSafe path
    trim (0x4155A4) and the AoO cost above.

TUNING / RE-TUNE
    HERO_SELF_AMP, LEADER_SELF_AMP, HERO_MELEE_PCT below.  --apply over any installed values rewrites
    the bytes in place; --undo is never needed first.

USAGE
    python build_hero_courage.py            verify / dry run (writes nothing)
    python build_hero_courage.py --apply    write the tunables
    python build_hero_courage.py --undo     restore vanilla 2 / 2 / 50
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys
from aowepack_patch import write_atomic

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TARGET = os.path.join(GAME, "AoWTCPCK.dpl")
FEATURE = "herocourage"
BACKUP_DIR = os.path.join(GAME, "backups")        # never beside the target (rule 2026-09-03)

# ---- tunable ------------------------------------------------------------------------------------
HERO_SELF_AMP = 1         # SELF-side x for a THero (leaders too);    vanilla 2
LEADER_SELF_AMP = 2       # extra SELF-side x for a TLeader;          vanilla 2 (net leader = product)
HERO_MELEE_PCT = 80       # MultDEV multiplier of a hero melee move;  vanilla 50, units 100

# ---- engine facts (vanilla AoWTCPCK.dpl, preferred base 0x400000) --------------------------------
# name, imm VA, imm size, vanilla, wanted
SITES = (
    ("hero self amp",   0x0041371B, 1, 2,    HERO_SELF_AMP),
    ("leader self amp", 0x0041373E, 1, 2,    LEADER_SELF_AMP),
    ("hero melee pct",  0x0041572C, 4, 0x32, HERO_MELEE_PCT),
)
VANILLA = tuple(s[3] for s in SITES)
WANT = tuple(s[4] for s in SITES)

# Anchors: whole blocks, hex text, "XX" per masked imm byte.
BLOCKS = (
    # tcDVtoDEV SELF side: the value fetch, IsClass(TCombatUnit cell 0x412B0C), THero x amp,
    # TLeader x amp, the load for imul theirDV.  Starts after build_ai_ram_breach.py's bytes.
    (0x004136E6,
     "8b450c" "8b10" "ff525c" "8945ec"
     "8b450c" "8b150c2b4100" "e859d9feff" "84c0" "7446"
     "8b450c" "8b404c" "8b1514e94600" "e844d9feff" "84c0" "740e"
     "6b45ec" "XX" "7105" "e805d9feff" "8945ec"
     "8b450c" "8b404c" "8b1510e94600" "e821d9feff" "84c0" "740e"
     "6b45ec" "XX" "7105" "e8e2d8feff" "8945ec"
     "8b45ec"),
    # CheckUnit melee arm: IsClass(THero) -> pct -> MultDEV
    (0x00415714,
     "8b4514" "8b404c" "8b1514e94600" "e833b9feff" "84c0" "7409"
     "c745ec" "XXXXXXXX" "eb07" "c745ec64000000"
     "8b45f4" "50" "6a01" "8b4dec" "8b559c" "8b45fc" "e8cbecffff"),
)
MULTDEV = 0x00414418
MULTDEV_CALL = 0x00415748
TARGET_AMPS = (0x004136A5, 0x004136C8)          # imul eax,[ebp-0x14],imm8 -- report only, never written
RAM_BREACH = (0x00413673, 0x0041367E)           # build_ai_ram_breach.py's hook + resume anchor

AOW_PROCS = ("AoW", "AoWz", "AoWCompat", "AoWzCompat", "AoWDevEd", "AoWzEd", "AoWEd", "AoWSetup")


# ---- PE helpers ---------------------------------------------------------------------------------
def sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    for i in range(nsec):
        s = e + 24 + opt + 40 * i
        vsize, vaddr, rsize, raw = struct.unpack_from("<IIII", d, s + 8)
        yield d[s:s + 8].rstrip(b"\0").decode("latin1"), vaddr, max(vsize, rsize), raw


def image_base(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    return struct.unpack_from("<I", d, e + 24 + 28)[0]


def va2off(d, va):
    rva = va - image_base(d)
    for _n, vaddr, size, raw in sections(d):
        if vaddr <= rva < vaddr + size:
            return raw + (rva - vaddr)
    sys.exit("ABORT: VA %08X is in no section" % va)


def relocs_in(d, lo, hi):
    """VAs of type!=0 base relocations whose 4-byte target overlaps [lo, hi)."""
    e = struct.unpack_from("<I", d, 0x3C)[0]
    rva, size = struct.unpack_from("<II", d, e + 24 + 136)
    if not size:
        return []
    ib = image_base(d)
    off = va2off(d, ib + rva)
    end, hits = off + size, []
    while off < end:
        page, blk = struct.unpack_from("<II", d, off)
        if blk < 8:
            break
        for k in range((blk - 8) // 2):
            ent = struct.unpack_from("<H", d, off + 8 + 2 * k)[0]
            if ent >> 12:
                va = ib + page + (ent & 0xFFF)
                if va < hi and va + 4 > lo:
                    hits.append(va)
        off += blk
    return hits


def kill_aow():
    if os.environ.get("AOW_GAME_DIR"):       # scratch copy: never kill the user's real game
        return
    for n in AOW_PROCS:
        if subprocess.run(["taskkill", "/F", "/IM", n + ".exe"],
                          capture_output=True, text=True).returncode == 0:
            print("  killed running %s.exe" % n)


# ---- checks -------------------------------------------------------------------------------------
def check(d):
    """Verify both anchor blocks with the imms masked; return the live imm values in SITES order."""
    masked = set()
    for lo, text in BLOCKS:
        n = len(text) // 2
        live = bytes(d[va2off(d, lo):va2off(d, lo) + n])
        for i in range(n):
            pair = text[2 * i:2 * i + 2]
            if pair == "XX":
                masked.add(lo + i)
            elif live[i] != int(pair, 16):
                sys.exit("ABORT: %08X holds %02X, expected %s -- the block at %08X is not the one "
                         "this script knows" % (lo + i, live[i], pair, lo))
        if lo < RAM_BREACH[1] and lo + n > RAM_BREACH[0]:
            sys.exit("ABORT: internal -- anchor %08X overlaps build_ai_ram_breach.py's bytes" % lo)
    want_masked = {va + k for _n, va, size, _v, _w in SITES for k in range(size)}
    if masked != want_masked:
        sys.exit("ABORT: internal -- masked bytes do not match SITES")
    tgt = MULTDEV_CALL + 5 + struct.unpack_from("<i", d, va2off(d, MULTDEV_CALL + 1))[0]
    if tgt != MULTDEV:
        sys.exit("ABORT: the call at %08X goes to %08X, not MultDEV %08X" % (MULTDEV_CALL, tgt, MULTDEV))
    cur = []
    for _n, va, size, _v, _w in SITES:
        o = va2off(d, va)
        cur.append(d[o] if size == 1 else struct.unpack_from("<I", d, o)[0])
    return tuple(cur)


def target_amps(d):
    out = []
    for va in TARGET_AMPS:
        o = va2off(d, va)
        out.append(d[o + 3] if bytes(d[o:o + 3]) == b"\x6b\x45\xec" else None)
    return out


def show(d):
    try:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    except ImportError:
        return
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for lo, n in ((0x00413718, 4), (0x0041373B, 4), (0x00415729, 7)):
        o = va2off(d, lo)
        for ins in md.disasm(bytes(d[o:o + n]), lo):
            print("    %08X  %-22s %s %s" % (ins.address, ins.bytes.hex(" "), ins.mnemonic, ins.op_str))


def describe(v):
    return "hero self x%d, leader net x%d, hero melee %d %%" % (v[0], v[0] * v[1], v[2])


def main():
    ap = argparse.ArgumentParser(description="AI hero/leader melee courage (tactical)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()

    for name, _va, size, _v, w in SITES:
        hi = 0x7F if size == 1 else 0xFF
        if not 1 <= w <= hi:
            sys.exit("%s must be 1..%d (imm8 is signed; the imm32's upper bytes stay 00)" % (name, hi))
    if not os.environ.get("AOW_GAME_DIR") and not os.path.isdir(os.path.join(GAME, "Release")):
        sys.exit("ABORT: %s has no Release folder -- not the Ziggurat tree" % GAME)

    d = bytearray(open(TARGET, "rb").read())
    cur = check(d)
    print("build_hero_courage -- %s" % TARGET)
    for (name, va, _s, van, want), c in zip(SITES, cur):
        print("  %-16s @%08X = %-3d (vanilla %d, this script %d)" % (name, va, c, van, want))
    ta = target_amps(d)
    print("  target-side amps @%08X / @%08X = %s / %s (never written)"
          % (TARGET_AMPS[0] + 3, TARGET_AMPS[1] + 3, ta[0], ta[1]))
    if any(c > 0xFF for c in cur):
        sys.exit("ABORT: an imm holds a value this script never writes: %r" % (cur,))
    state = "vanilla" if cur == VANILLA else "applied" if cur == WANT else \
        "installed at other values -- --apply re-tunes in place"
    print("state: %s  (%s)" % (state.upper(), describe(cur)))
    show(d)

    want = WANT if a.apply else VANILLA if a.undo else None
    if want is None:
        print("\n(dry run -- nothing written; --apply writes %s, --undo restores %s)"
              % (describe(WANT), describe(VANILLA)))
        return
    if cur == want:
        print("\nalready %s -- nothing to do" % describe(want))
        return
    runs = [(va, size, w) for (_n, va, size, _v, _w), c, w in zip(SITES, cur, want) if c != w]
    for va, size, _w in runs:
        hits = relocs_in(d, va, va + size)
        if hits:
            sys.exit("ABORT: .reloc covers %s at the imm %08X" % (", ".join("%08X" % h for h in hits), va))

    kill_aow()
    # Snapshot only a file proved vanilla at every site, and only on --apply.
    if a.apply and cur == VANILLA:
        backup = os.path.join(BACKUP_DIR, os.path.basename(TARGET) + ".pre-" + FEATURE)
        if not os.path.exists(backup):
            os.makedirs(BACKUP_DIR, exist_ok=True)
            shutil.copy2(TARGET, backup)
            print("\nbackup -> %s" % backup)

    # re-read, re-verify, write whole (other sessions may patch this file)
    fresh = open(TARGET, "rb").read()
    if check(fresh) != cur:
        sys.exit("ABORT: a site changed under us -- re-run")
    patch = bytearray(fresh)
    for va, _size, w in runs:
        patch[va2off(fresh, va)] = w     # the imm32's upper three bytes stay 00 (checked above)
    write_atomic(TARGET, patch, expect=fresh)
    back = open(TARGET, "rb").read()
    got = check(back)
    assert got == want, "write did not stick: %r" % (got,)
    print("\n%s: %s" % ("APPLIED" if a.apply else "UNDONE",
                        ", ".join("%08X=%02X" % (va, w) for va, _s, w in runs)))
    print("now %s" % describe(got))
    show(back)


if __name__ == "__main__":
    main()
