#!/usr/bin/env python
r"""
build_acid_storm.py -- Acid Storm (spell 134), the Fire/Water dual tier-2 world-map storm.  AoWEPACK.dpl.
Data: build_acid_storm_pfs.py (Spells.pfs record 144).  Art: build_acid_storm_fx.py (STORMACD.ILB).
Owner's design 2026-11-16 (05-spells-added.md, "Fire/Water: Acid Storm -- agreed design"): cast like the
storms; one Physical strike on every unit in the area, double damage against war machines.

THE SPELL  a TIceStormSpell INSTANCE (Create 0x557CE3B4), registered after Ice Storm in RegisterStorms
  (R_SITE, its `call RegisterSpell`, replayed first).  Mana 60, research 160, sphere 7 (dual), tier 2,
  upkeep 0.  A run-time copy of its VMT (VMT-0x40..+0xA4, plus one cell at +0xA8 holding the storm's
  VMT copy) whose +0x9C CreateStorm -> cave_cs.  Targeting, the cast token event (TStormSpellTE, every
  peer), the map-level rule (build_maplevel4.py) and the AI are TStormSpell's own.
THE STORM  storm type 7, new: a TIceStorm instance (TAnimation.Create on TIceStorm's class) whose VMT
  is swapped for a run-time copy of TIceStorm's (VMT-0x40..+0x148, built once at registration; parent
  TBlastStorm, so nothing that asks `is TIceStorm` finds it):
    +0x138 Name                 -> cave_name: "Acid Storm"
    +0x13C ChangeStormTerrain   -> TBlastStorm's (does nothing): no terrain changes
    +0x140 StormTerrainChanged  -> TBlastStorm's
    +0x144 StormFileName        -> cave_file: EFFECTS\STORMACD.ILB (build_acid_storm_fx.py)
    +0x148 StormType            -> cave_type: 7
  Everything else is the TBlastStorm family's: four terrain frames at radius 1 to 4 (here empty), one
  TriggerStormDamage (type 7, radius 4) at a single frame, Ice Storm's STORMBIG.WAV.  ClassID stays TIceStorm's (0x2123A): a storm lives only
  while it animates and is never sent over the network (each peer builds its own from the token).
STORM TYPE 7 in the type-indexed code (vanilla knows 0..6):
  T   0x558E8337  StormDamageType[7], the alignment byte (0x90) before Player2GroupBehaviorTable ->
      7, dtPhysical (Meteor Storm's type 0 holds the same).  Read only by the three type-indexed sites.
  S   0x55780722  TAbstractUnit.ExecuteStormDamage's `cmp eax,6 / ja` (5 B) -> cave_str: type 7 is
      ATK 16 / DMG 10 (Fire and Ice Storm's live strike), DMG 20 when the unit's GetUnitType (VMT
      +0x114, every unit class) is 2, a war machine; then the vanilla tail: the x4 rule for a unit
      with Sailing or a swimmer on a hex its other movement types cannot enter (flyers are not
      tested), Physical Immunity / Protection, no status effect (types 2, 3 and 6 only).  Other
      types replay the test.
  A   0x55790369  TArmy.RetrieveStormDamageInfo's `cmp eax,6 / ja` (9 B) -> cave_ai: type 7 is 8 / 5,
      half the strike, as that table holds vanilla's undoubled estimates; machines are not doubled
      there.  Other types replay the test.
  N   0x557904FF  TArmy.IncommingStorm before its two TStormTypeRStr[type] reads (7 B: `lea
      edx,[ebp-0x18] / movzx edi,byte [ebp-1]`) -> cave_lname: type 7 puts "Acid Storm" in the army
      event log (its +0x1C and the line list, as the two TranslateRStr calls would) and resumes after
      them at 0x55790532; the table has entries for 0..6 only.  Other types replay and go on to the
      reads, where build_meteor_storm.py's retargets serve type 0.  The storm message 0x1150 reaches
      TArmyHS (IncommingStorm; skipped under a magic shield) and TPoisonCloud (type 1 only).

RNG: P1 SYNCED, vanilla's own -- TArmy.IncommingStorm reseeds System.RandSeed from TAoWHSMap.Random
before the storm's rolls; these caves draw nothing.
Slot 0x558DE000-0x558DE7FF, exclusive.  PIC (call/pop anchors).  Surgical --undo.  R runs at package
init: proved only by launching the exe.

Couplings
  * build_meteor_storm.py retargets IncommingStorm's two TranslateRStr calls (0x5579050D, 0x5579052D)
    and the type-0 cells of both jump tables; this script's hooks sit before them on other bytes, so
    either script can be undone alone.
  * build_maplevel4.py patches TStormSpell.CanActivate / AICastSpellPriority (Firmament): inherited.

    python build_scripts/build_acid_storm.py            dry run + state
    python build_scripts/build_acid_storm.py --apply
    python build_scripts/build_acid_storm.py --undo
    python build_scripts/build_acid_storm.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

SPELL_ID, NAME = 134, "Acid Storm"
FILE = "EFFECTS\\STORMACD.ILB"
MANA, RESEARCH, SPHERE, TIER = 60, 160, 7, 2
STORM_TYPE, DT_PHYSICAL = 7, 7
ATK, DMG, AI_ATK, AI_DMG, UT_MACHINE = 16, 10, 8, 5, 2
SLOT = (0x558DE000, 0x558DE800)

REGISTER_SPELL, LSTRASG, GETMEM = 0x55779B40, 0x55701150, 0x55701008
ICESPELL_CELL, ICESPELL_VMT, ICESPELL_CREATE, ICESPELL_CS = 0x557CC390, 0x557CC3D0, 0x557CE3B4, 0x557CE458
ICE_CELL, ICE_VMT = 0x557CB3DC, 0x557CB41C
ANIM_CREATE = 0x557FB4A8
BLAST_CHANGE, BLAST_CHANGED = 0x557CCAB0, 0x557CCAB8
VMT_NEG, SPELL_SLOTS, STORM_SLOTS = 0x40, 0xA8, 0x14C

R_SITE = 0x557CE699
T_SITE = 0x558E8337
SITES = {   # name: (va, vanilla bytes, function lo, hi)
    "str":   (0x55780722, "83f806776b", 0x55780668, 0x55780830),
    "ai":    (0x55790369, "83f8060f8783000000", 0x55790314, 0x557904B4),
    "lname": (0x557904FF, "8d55e80fb67dff", 0x557904B4, 0x55790610),
}
STR_GO, STR_DEFAULT, STR_JOIN = 0x55780727, 0x55780792, 0x55780796
AI_GO, AI_DEFAULT, AI_JOIN = 0x55790372, 0x557903F5, 0x557903FF
NAME_GO, NAME_DONE = 0x55790506, 0x55790532
A = {}


def rel(src, dst, op):
    return bytes([op]) + struct.pack("<i", dst - (src + 5))


def c_str(va):
    """ExecuteStormDamage: eax = the storm type, edi = the unit, bl = the x4 flag; the strike goes in
    ebp (ATK) and esi (DMG)."""
    return asm(f"""
        cmp  eax, {STORM_TYPE}
        jne  s_go
        mov  ebp, {ATK}
        mov  esi, {DMG}
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x114]
        cmp  al, {UT_MACHINE}
        jne  s_join
        add  esi, esi
    s_join:
        jmp  {STR_JOIN:#x}
    s_go:
        cmp  eax, 6
        ja   {STR_DEFAULT:#x}
        jmp  {STR_GO:#x}
    """, va)


def c_ai(va):
    """TArmy.RetrieveStormDamageInfo: eax = the storm type; [ebp-0xC] ATK, [ebp-0x10] DMG."""
    return asm(f"""
        cmp  eax, {STORM_TYPE}
        jne  a_go
        mov  dword ptr [ebp - 0xc], {AI_ATK}
        mov  dword ptr [ebp - 0x10], {AI_DMG}
        jmp  {AI_JOIN:#x}
    a_go:
        cmp  eax, 6
        ja   {AI_DEFAULT:#x}
        jmp  {AI_GO:#x}
    """, va)


def c_lname(va):
    """TArmy.IncommingStorm: ebx = the TArmyEventLog, [ebp-1] the type, [ebp-0x18] the string temp,
    [ebp+8] the byte the log keeps at +0x10."""
    src = f"""
        lea  edx, [ebp - 0x18]
        movzx edi, byte ptr [ebp - 1]
        cmp  edi, {STORM_TYPE}
        jne  {NAME_GO:#x}
        {{ANC}}
        lea  eax, [ebp - 0x18]
        lea  edx, [ecx + {{NAME}}]
        call {LSTRASG:#x}
        mov  edx, dword ptr [ebp - 0x18]
        lea  eax, [ebx + 0x1c]
        call {LSTRASG:#x}
        mov  al, byte ptr [ebp + 8]
        mov  byte ptr [ebx + 0x10], al
        jmp  {NAME_DONE:#x}
    """
    return pic(src, va, "ecx", {"NAME": ("TAIL", 8)}, ansistr(NAME))


def c_name(va):
    """Storm VMT +0x138 Name(eax storm, edx @result)."""
    src = f"""
        {{ANC}}
        mov  eax, edx
        lea  edx, [ecx + {{NAME}}]
        jmp  {LSTRASG:#x}
    """
    return pic(src, va, "ecx", {"NAME": ("TAIL", 8)}, ansistr(NAME))


def c_file(va):
    """Storm VMT +0x144 StormFileName(eax storm, edx @result)."""
    src = f"""
        {{ANC}}
        mov  eax, edx
        lea  edx, [ecx + {{FILE}}]
        jmp  {LSTRASG:#x}
    """
    return pic(src, va, "ecx", {"FILE": ("TAIL", 8)}, ansistr(FILE))


def c_type(va):
    return asm(f"""
        mov  al, {STORM_TYPE}
        ret
    """, va)


def c_cs(va):
    """Spell VMT +0x9C CreateStorm(eax spell) -> eax storm: a TIceStorm with the storm VMT copy, which
    the spell's VMT copy keeps at +0xA8."""
    src = f"""
        push ebx
        mov  ebx, dword ptr [eax]
        mov  ebx, dword ptr [ebx + {SPELL_SLOTS:#x}]
        {{ANC}}
        mov  eax, dword ptr [edx + {{ICE}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ANIM_CREATE:#x}
        mov  dword ptr [eax], ebx
        pop  ebx
        ret
    """
    return pic(src, va, "edx", {"ICE": ICE_CELL})


def c_reg(va):
    """RegisterStorms' `call RegisterSpell` for Ice Storm (ebx = the spell control): replayed, then
    the storm's VMT copy and spell 134."""
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        push ebx
        {{ANC}}
        mov  eax, {VMT_NEG + STORM_SLOTS:#x}
        call {GETMEM:#x}
        mov  ebx, eax
        push esi
        mov  edi, eax
        mov  esi, dword ptr [esi + {{ICE}}]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + STORM_SLOTS) // 4:#x}
        cld
        rep movsd dword ptr es:[edi], dword ptr [esi]
        pop  esi
        lea  edx, [ebx + {VMT_NEG:#x}]
        lea  eax, [esi + {{SNAME}}]
        mov  dword ptr [edx + 0x138], eax
        lea  eax, [esi + {{BCHANGE}}]
        mov  dword ptr [edx + 0x13c], eax
        lea  eax, [esi + {{BCHANGED}}]
        mov  dword ptr [edx + 0x140], eax
        lea  eax, [esi + {{SFILE}}]
        mov  dword ptr [edx + 0x144], eax
        lea  eax, [esi + {{STYPE}}]
        mov  dword ptr [edx + 0x148], eax
        push edx
        mov  eax, dword ptr [esi + {{ICESPELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ICESPELL_CREATE:#x}
        mov  edi, eax
        lea  eax, [edi + 8]
        lea  edx, [esi + {{NAME}}]
        call {LSTRASG:#x}
        mov  dword ptr [edi + 0x10], {SPELL_ID}
        mov  dword ptr [edi + 0x14], {MANA}
        mov  dword ptr [edi + 0x18], {RESEARCH}
        mov  dword ptr [edi + 0x1c], 0
        mov  byte ptr [edi + 0x20], {SPHERE}
        mov  byte ptr [edi + 0x21], {TIER}
        mov  eax, {VMT_NEG + SPELL_SLOTS + 4:#x}
        call {GETMEM:#x}
        mov  edx, eax
        push esi
        push edi
        mov  esi, dword ptr [edi]
        sub  esi, {VMT_NEG:#x}
        mov  edi, edx
        mov  ecx, {(VMT_NEG + SPELL_SLOTS) // 4:#x}
        cld
        rep movsd dword ptr es:[edi], dword ptr [esi]
        pop  edi
        pop  esi
        add  edx, {VMT_NEG:#x}
        lea  eax, [esi + {{CS}}]
        mov  dword ptr [edx + 0x9c], eax
        pop  eax
        mov  dword ptr [edx + {SPELL_SLOTS:#x}], eax
        mov  dword ptr [edi], edx
        pop  ebx
        mov  edx, edi
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "esi", {"ICE": ICE_CELL, "ICESPELL": ICESPELL_CELL, "BCHANGE": BLAST_CHANGE,
                                "BCHANGED": BLAST_CHANGED, "SNAME": A["name"], "SFILE": A["file"],
                                "STYPE": A["type"], "CS": A["cs"], "NAME": ("TAIL", 8)}, ansistr(NAME))


BUILDERS = [("str", c_str), ("ai", c_ai), ("lname", c_lname), ("name", c_name), ("file", c_file),
            ("type", c_type), ("cs", c_cs), ("reg", c_reg)]


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0])
    for _ in range(2):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            A[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def checks(d):
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    for cell, vmt, name, slots in ((ICE_CELL, ICE_VMT, b"TIceStorm", STORM_SLOTS),
                                   (ICESPELL_CELL, ICESPELL_VMT, b"TIceStormSpell", SPELL_SLOTS)):
        cn = P.va2off(d, u(vmt - 0x20))
        if u(cell) != vmt or u(vmt - 0x40) != vmt or d[cn + 1:cn + 1 + d[cn]] != name:
            sys.exit("ABORT: %s VMT moved" % name.decode())
        if u(vmt - 0x20) - vmt != slots:
            sys.exit("ABORT: %s's VMT changed size" % name.decode())
    want = {ICE_VMT + 0x13C: 0x557CCED4, ICE_VMT + 0x140: 0x557CCE40, ICE_VMT + 0x144: 0x557CCF40,
            ICE_VMT + 0x148: 0x557CCF70, ICE_VMT + 0x138: 0x557CCDF0, ICESPELL_VMT + 0x9C: ICESPELL_CS}
    for va, val in want.items():
        if u(va) != val:
            sys.exit("ABORT: VMT cell %08X is not %08X" % (va, val))
    if d[P.va2off(d, BLAST_CHANGE):P.va2off(d, BLAST_CHANGE) + 7] != bytes.fromhex("558bec5dc20400"):
        sys.exit("ABORT: TBlastStorm.ChangeStormTerrain is not the empty `ret 4`")
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else creates spell 134
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i:i + 3] in (b"\xc7\x40\x10", b"\xc7\x47\x10", b"\xc7\x46\x10") and \
                    struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    from build_threads import interior_jumps
    hooks = [(R_SITE, rel(R_SITE, REGISTER_SPELL, 0xE8), rel(R_SITE, A["reg"], 0xE8)),
             (T_SITE, b"\x90", bytes([DT_PHYSICAL]))]
    ranges, inner = [], []
    for name, (va, van, lo, hi) in SITES.items():
        van = bytes.fromhex(van)
        hooks.append((va, van, rel(va, A[name], 0xE9) + b"\x90" * (len(van) - 5)))
        ranges.append((va, va + len(van)))
        inner.append((va, va + len(van), lo, hi))
    bad = interior_jumps(d, ranges)
    if bad:
        sys.exit("ABORT: jumps into a hook's interior: " + ", ".join("%08X->%08X" % x for x in bad))
    print("  interior sweep: no branch lands inside a displaced range")
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_acid_storm -- Acid Storm (AoWEPACK)", hooks, blobs, SLOT, inner)


if __name__ == "__main__":
    main()
