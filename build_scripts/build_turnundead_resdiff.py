#!/usr/bin/env python
r"""
build_turnundead_resdiff.py -- the Turn Undead touch ability's damage becomes
level x (caster's Resistance - target's Resistance), at least 2 x level.  Owner's rulings
2026-11-05: the difference first (no minimum), then the minimum 2/4/6/8 for levels I-IV.  It was
level x caster's Resistance (build_turnundead_res.py, re-tuned by build_turnundead_double.py).

DAMAGE  0x5580E2A0, build_turnundead_res.py's damage cave, called from CreateTurnUndeadCA
  (0x5576B589: EDX = level, ESI = the caster's combat object, EBP = the target's, both kept by the
  caller and by build_turnundead_resroll.py's cave before it).  Rewritten in place, 39 -> 55 bytes,
  inside the zero run that ends at the display cave (0x5580E300):
      casterRES = [esi].vmt+0x74 (TCombatUnit.GetResistance, AL)
      targetRES = [ebp].vmt+0x74
      DAM = level x max(casterRES - targetRES, FLOOR), at most 127 (TDamageCA.GenerateEx reads it as
            a signed byte); FLOOR = 2, so 2/4/6/8 at levels I-IV
  No rounding: the old cave rounded level x RES up to even.  DAM is the damage roll's maximum; the
  roll itself (build_turnundead_resroll.py: casterRES x (3+level)/4 against targetRES, through
  ExecuteDamageRole) decides whether damage lands and how much of DAM it gets, so the target's
  Resistance counts twice.  Because DAM is never 0, a landed roll always deals damage, and Turned
  (TTurnUndeadCA.Execute) and an evil caster's seizure (build_turnundead_evilcommand.py's cave_exec,
  [CA+0x10] != 0) stay possible against any Resistance.
CARD  0x5580E33A, inside the display cave (GetCombatInfo, build_turnundead_res.py's CAVE2): the
  rounding `add eax,1 / shr eax,1 / add eax,eax` (8 B) after `imul eax,edx` (EAX = level x RES,
  EDX = level) -> `lea ecx,[edx+edx] / cmp eax,ecx / cmovl eax,ecx`.  The card has no target, so it
  shows level x max(caster's Resistance, 2), at most 127: the damage against a target with no
  Resistance, the most the ability can deal.  ECX is dead there (the cave reloads nothing from it).
PRIOR  the first tuning of the day (no minimum: `jg / xor eax,eax` in the damage cave, 8 nop on the
  card) is accepted as a starting state: --apply re-tunes it in place, --undo restores vanilla.
RNG  none: two GetResistance reads and arithmetic.
No .reloc under either site; both caves are register-only.  Surgical --undo restores level x RES
rounded up to even in both caves, the 2026-08-27 state.

Couplings
  * build_turnundead_double.py byte-checks the two rounding pairs this script removes; while this is
    applied it reads them as drifted and refuses to write.  Undo this script first.
  * build_turnundead_res.py (no --undo) owns both caves; its verifier was already broken.
  * re_tools/ranged_stats.py touch() reads FLOOR back from the damage cave (the `cmp eax,imm8` after
    `sub eax,ecx`) for the manual's Touch Attacks table.
  * build_pfs_typos.py, Ability.pfs record 48 (the card text), and build_ziggurat_manual.py's
    Turn Undead bullet (ABIL.reworked.6, also in manual_text.json) describe this formula.

    python build_scripts/build_turnundead_resdiff.py            dry run + state
    python build_scripts/build_turnundead_resdiff.py --apply
    python build_scripts/build_turnundead_resdiff.py --undo
    python build_scripts/build_turnundead_resdiff.py --dis
"""
import sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, kill_aow, run

DMG_CAVE, DISPLAY_CAVE, DISPLAY_END = 0x5580E2A0, 0x5580E300, 0x5580E368
CARD_SITE = 0x5580E33A
CAP = 0x7F
FLOOR = 2                                    # per level: 2/4/6/8 at I-IV
# the damage cave as build_turnundead_double.py left it: 2 x ((level x RES + 1) >> 1), max 127
OLD_DMG = bytes.fromhex("565289f08b10ff52740fb6c05a0fb6d20fafc283c001c1e80101c083f87f7e05b87f0000005ec3")
OLD_CARD = bytes.fromhex("83c001c1e80101c0")       # add eax,1 / shr eax,1 / add eax,eax


def c_damage(va, floor):
    clamp = ("""
        jg   d_pos
        xor  eax, eax""" if floor == 0 else f"""
        cmp  eax, {floor}
        jge  d_pos
        mov  eax, {floor}""")
    return asm(f"""
        push esi
        push edx
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movzx eax, al
        push eax
        mov  eax, ebp
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movzx ecx, al
        pop  eax
        sub  eax, ecx{clamp}
    d_pos:
        pop  edx
        movzx edx, dl
        imul eax, edx
        cmp  eax, {CAP:#x}
        jle  d_out
        mov  eax, {CAP:#x}
    d_out:
        pop  esi
        ret
    """, va)


def c_card(va):
    b = asm("""
        lea   ecx, [edx + edx]
        cmp   eax, ecx
        cmovl eax, ecx
    """, va)
    assert len(b) == len(OLD_CARD), "card code is %d bytes, the site is %d" % (len(b), len(OLD_CARD))
    return b


def sites():
    new = c_damage(DMG_CAVE, FLOOR)
    prior = c_damage(DMG_CAVE, 0)
    assert len(new) >= len(prior) >= len(OLD_DMG)
    assert DMG_CAVE + len(new) <= DISPLAY_CAVE, "damage cave overruns the display cave"
    pad = lambda b: b + b"\0" * (len(new) - len(b))
    return [  # (va, vanilla, installed, [earlier tunings])
        (DMG_CAVE, pad(OLD_DMG), new, [pad(prior)]),
        (CARD_SITE, OLD_CARD, c_card(CARD_SITE), [b"\x90" * len(OLD_CARD)]),
    ]


def retune(table, argv):
    """An earlier tuning at a site becomes the current one (--apply) or vanilla (--undo), so run()
    sees a known state.  -> True when a dry run met one."""
    d = open(P.TARGET, "rb").read()
    found = []
    for va, van, new, priors in table:
        o = P.va2off(d, va)
        if d[o:o + len(new)] in priors:
            found.append((o, va, van, new))
    if not found:
        return False
    if not ("--apply" in argv or "--undo" in argv):
        for _o, va, _van, _new in found:
            print("  hook %08X  earlier tuning (--apply re-tunes it, --undo restores vanilla)" % va)
        print("\n(dry run -- nothing written)")
        return True
    kill_aow()
    with open(P.TARGET, "r+b") as f:
        for o, va, van, new in found:
            f.seek(o)
            f.write(new if "--apply" in argv else van)
            print("  re-tune %08X -> %s" % (va, "current" if "--apply" in argv else "vanilla"))
    return False


def main():
    table = sites()
    new = table[0][2]
    d = open(P.TARGET, "rb").read()
    o = P.va2off(d, DMG_CAVE)
    cur = d[o:o + len(new)]
    if cur not in [v for row in table[:1] for v in [row[1], row[2]] + row[3]]:
        sys.exit("ABORT: the damage cave and the bytes after it hold neither a known tuning nor zeros")
    if "--dis" in sys.argv:
        P.show([("damage cave", DMG_CAVE, new), ("card", CARD_SITE, table[1][2])])
    argv = [a for a in sys.argv[1:] if a != "--dis"]
    if retune(table, argv):
        return
    run("build_turnundead_resdiff -- Turn Undead damage = level x max(caster RES - target RES, %d)"
        % FLOOR, [(va, van, new) for va, van, new, _p in table], [], (DMG_CAVE, DMG_CAVE),
        [(DMG_CAVE, DMG_CAVE + len(new), DMG_CAVE, DISPLAY_CAVE),
         (CARD_SITE, CARD_SITE + len(OLD_CARD), DISPLAY_CAVE, DISPLAY_END)], argv)


if __name__ == "__main__":
    main()
