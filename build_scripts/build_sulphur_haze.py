#!/usr/bin/env python
r"""
build_sulphur_haze.py -- the AoWEPACK half of Sulphur Haze (id 140), the Air/Fire dual tier-2 battle
spell.  AoWTCPCK half (the cloud in manual combat): build_sulphur_haze_tc.py.  The cloud's look:
build_sulphur_haze_cloud.py.  Data: build_sulphur_haze_pfs.py.  Owner's design 2026-11-25
(05-spells-added.md, "Air/Fire: Sulphur Haze -- agreed design").

SULPHUR HAZE  a TEntangle INSTANCE (Spontaneous Combustion's recipe, build_combustion.py: its combat
  action is a plain TEntangleSpellCA, so saves, network and replays see nothing new), registered at
  0x557FA742 (RegisterCombatSpells' last free direct `call RegisterSpell`, TIceShards', replayed
  first).  Mana 20, research 160, sphere 7 (dual), tier 2, caster family from the record (Evoker).
  Spell fields: ATK 10, DMG 6, Poison (0x10), 1 shot, range 8, 4 extra auto-combat targets, side 2
  (enemies), against RES: ATK and DMG feed only the AIs' value of a unit (they stand for Poisoned's
  -3 Attack and -3 Damage over its turns).  Its RUN-TIME VMT copy (VMT-0x40..+0x9C) replaces:
    +0x78 CreateCA   TEntangle.CreateCA's shape (a TEntangleSpellCA: caster [+0xC], target [+0xD],
          spell id [+0x18], mana [+0x10] on the hero CA) with [CA+0x14] = Poison Strike's roll: for a
          unit that can be poisoned (below), the target's ExecuteDamageEffectsRole (combat VMT
          +0x118) with mask 0x10 -- the roll a Poison Strike hit makes, build_effectroll.py's tuning
          included -- and 1 when it returns the poison bit.  Only [caster+0xC] is read from the
          caster, so build_sulphur_haze_tc.py passes its cloud record (caster id at +0xC) for the
          rolls of later turns, when the caster may be gone.
    +0x80 / +0x84 / +0x98  the damage values (manual AI, auto-combat): 0 for a unit that cannot be
          poisoned, else TCombatSpell's own (+0x84 is TCombatSpell's GetCombatDamageValueEx).
    +0x90 fcPrefetchCombatCommands  auto-combat queues it only when the enemy side holds at least 3
          live units that can be poisoned.
  Auto-combat keeps TEntangle's fcExecuteCombatCommand: the target and up to 4 extra units of its
  side, each with its own CA; an extra that cannot be poisoned rolls nothing.  Auto-combat has no
  hexes, so there is no cloud: each unit rolls once (owner's design).
  Can be poisoned: a combat unit (IsClass TCombatUnit, never a wall), not Magic Immune (0x06), not
  Poison Immune (0x0A), not Poisoned (0x60) already (each item-aware, combat VMT +0xA8), and its
  unit's immunity mask (TAbstractUnit +0xEC) without the poison bit (0x10).  A unit already
  Poisoned gets no roll, so the combat log never reports a poisoning that did not happen.
POISONED exactly as a poison hit sets it:
  X   0x557F8A21  TEntangleSpellCA.Execute's second `call TCombatData.FindID` (5 B; reached only with
      [CA+0x14] set, after build_lethe.py's hook at 0x557F8A04, build_threads.py's at 0x557F8A0A and
      build_combustion.py's call at 0x557F8A12, which pass other spells on) -> call cave_exec: for
      spell 140 the target (FindID [CA+0xD]) has TAbstractUnit.ExecuteCombatDamageEffects 0x55781ED8
      run on its unit with the poison bit alone (EDX = the object's TCombat): the immunity mask and
      Poisoned (0x60) through ExpandAbility.  Then out at 0x557F8A61.  Other spells tail-jump to
      FindID.
  Poisoned then runs as from a Poison Strike hit.

RNG: the roll is ExecuteDamageEffectsRole's raw HitRole.  Manual combat: build_sulphur_haze_tc.py
reseeds System.RandSeed from the synced TAoWHSMap.Random before each CreateCA (P1 SYNCED, the
bridge).  Auto-combat: P2 COMBAT RAW, as Entangle (after TCombat.Execute's re-anchor).
Slot 0x558E7000-0x558E77FF, exclusive.  PIC.  Surgical --undo.  R runs at package init: proved only
by launching the exe.

    python build_scripts/build_sulphur_haze.py            dry run + state
    python build_scripts/build_sulphur_haze.py --apply
    python build_scripts/build_sulphur_haze.py --undo
    python build_scripts/build_sulphur_haze.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 140, "Sulphur Haze"
MANA, RESEARCH, SPHERE, TIER = 20, 160, 7, 2
ATK, DMG, TYPES, SHOTS, RANGE, EXTRAS, SIDE = 10, 6, 0x10, 1, 8, 4, 2
MAGIC_IMMUNITY, POISON_IMMUNITY, POISONED, POISON_BIT = 0x06, 0x0A, 0x60, 0x10
MIN_ENEMIES = 3
SLOT = (0x558E7000, 0x558E7800)

REGISTER_SPELL = 0x55779B40
GETMEM, LSTRASG, ISCLASS = 0x55701008, 0x55701150, 0x557010C0
ENT_CELL, ENT_CREATE = 0x557F4FB0, 0x557F8A68
ENTCA_CELL, CA_CREATE = 0x557F4EC8, 0x557298B4
TCU_CELL = 0x55715A54                           # TCombatUnit VMT - 0x40 (its self pointer)
FINDID, GETOBJECTS = 0x55728C68, 0x55726DBC
DMG_EFFECTS = 0x55781ED8                        # TAbstractUnit.ExecuteCombatDamageEffects
ORIG_VAL, ORIG_VALEX, ORIG_FCPRE, ORIG_FCVAL = 0x557F7268, 0x557F7324, 0x557F76BC, 0x557F7464
VMT_NEG, SPELL_SLOTS = 0x40, 0x9C
V_ROLE = 0x118                                  # combat object: ExecuteDamageEffectsRole

R_SITE = 0x557FA742
X_SITE, X_OUT = 0x557F8A21, 0x557F8A61
X_FN = (0x557F89F4, 0x557F8A65)                 # TEntangleSpellCA.Execute
A = {}


def rel(src, dst, op):
    return bytes([op]) + struct.pack("<i", dst - (src + 5))


def c_affect(va):
    """eax = combat object -> eax 1 when it can be poisoned."""
    tests = "".join(f"""
        mov  eax, ebx
        mov  edx, {ab:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  a_no""" for ab in (MAGIC_IMMUNITY, POISON_IMMUNITY, POISONED))
    src = f"""
        push ebx
        push esi
        mov  ebx, eax
        test ebx, ebx
        je   a_no
        {{ANC}}
        mov  eax, ebx
        mov  edx, dword ptr [esi + {{TCU}}]
        call {ISCLASS:#x}
        test al, al
        je   a_no
        {tests}
        mov  eax, dword ptr [ebx + 0x4c]
        test eax, eax
        je   a_no
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xec]
        test al, {POISON_BIT:#x}
        jne  a_no
        mov  eax, 1
        pop  esi
        pop  ebx
        ret
    a_no:
        xor  eax, eax
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "esi", {"TCU": TCU_CELL})


def c_createca(va):
    """+0x78 CreateCA(eax spell, edx caster, ecx target, [esp+4] hero) -> eax CA; ret 4."""
    src = f"""
        push ebp
        mov  ebp, esp
        push ecx
        push ebx
        push esi
        push edi
        mov  esi, ecx
        mov  dword ptr [ebp - 4], edx
        mov  edi, eax
        {{ANC}}
        xor  ecx, ecx
        mov  dl, 1
        mov  eax, dword ptr [ebx + {{ENTCA}}]
        call {CA_CREATE:#x}
        mov  ebx, eax
        mov  eax, dword ptr [ebp - 4]
        mov  al, byte ptr [eax + 0xc]
        mov  byte ptr [ebx + 0xc], al
        mov  al, byte ptr [esi + 0xc]
        mov  byte ptr [ebx + 0xd], al
        mov  eax, dword ptr [edi + 0x10]
        mov  dword ptr [ebx + 0x18], eax
        cmp  byte ptr [ebp + 8], 0
        je   c_roll
        mov  eax, dword ptr [edi + 0x14]
        mov  dword ptr [ebx + 0x10], eax
    c_roll:
        mov  eax, esi
        call {A['affect']:#x}
        test eax, eax
        je   c_out
        mov  eax, esi
        mov  edx, {POISON_BIT:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {V_ROLE:#x}]
        test al, {POISON_BIT:#x}
        setne al
        mov  byte ptr [ebx + 0x14], al
    c_out:
        mov  eax, ebx
        pop  edi
        pop  esi
        pop  ebx
        pop  ecx
        pop  ebp
        ret  4
    """
    return pic(src, va, "ebx", {"ENTCA": ENTCA_CELL})


def c_val(va):
    return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, ecx
        call {A['affect']:#x}
        test eax, eax
        pop  ecx
        pop  edx
        pop  eax
        je   v_zero
        jmp  {ORIG_VAL:#x}
    v_zero:
        xor  eax, eax
        ret
    """, va)


def c_zeroed(va, orig, out_at, popn):
    return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, ecx
        call {A['affect']:#x}
        test eax, eax
        pop  ecx
        pop  edx
        pop  eax
        je   z_zero
        jmp  {orig:#x}
    z_zero:
        push edi
        mov  edi, dword ptr [esp + {out_at + 4:#x}]
        xor  eax, eax
        mov  dword ptr [edi], eax
        mov  dword ptr [edi + 4], eax
        mov  dword ptr [edi + 8], eax
        mov  dword ptr [edi + 0xc], eax
        mov  dword ptr [edi + 0x10], eax
        pop  edi
        ret  {popn:#x}
    """, va)


def c_fcpre(va):
    """+0x90 (eax spell, edx TFastCombatCommandList: +4 caster, +8 own side, +0xC enemy side,
    +0x10 TFastCombat).  build_lethe.py's count, at MIN_ENEMIES."""
    return asm(f"""
        push ebx
        push esi
        push edi
        mov  ebx, eax
        mov  edi, edx
        mov  esi, dword ptr [edi + 0xc]
        test esi, esi
        je   p_no
        push ebp
        xor  ebp, ebp
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        mov  ecx, eax
    p_loop:
        dec  ecx
        js   p_done
        push ecx
        mov  eax, esi
        mov  edx, ecx
        call {GETOBJECTS:#x}
        test eax, eax
        je   p_next
        test byte ptr [eax + 0x47], 1
        jne  p_next
        push eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        pop  eax
        je   p_next
        call {A['affect']:#x}
        add  ebp, eax
    p_next:
        pop  ecx
        jmp  p_loop
    p_done:
        cmp  ebp, {MIN_ENEMIES}
        pop  ebp
        jl   p_no
        mov  eax, ebx
        mov  edx, edi
        pop  edi
        pop  esi
        pop  ebx
        jmp  {ORIG_FCPRE:#x}
    p_no:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def c_exec(va):
    """TEntangleSpellCA.Execute's second `call FindID` at X_SITE: ebx = CA ([+0x14] set), esi =
    TCombat, eax = TCombatData, dl = the target id; [esp] = 0x557F8A26.  The host saved ebx, esi
    and edi, and X_OUT restores them."""
    return asm(f"""
        cmp  dword ptr [ebx + 0x18], {SPELL_ID}
        je   x_ours
        jmp  {FINDID:#x}
    x_ours:
        add  esp, 4
        xor  edx, edx
        mov  dl, byte ptr [ebx + 0xd]
        mov  eax, dword ptr [esi + 0xc]
        call {FINDID:#x}
        test eax, eax
        je   {X_OUT:#x}
        mov  edx, dword ptr [eax + 8]
        mov  eax, dword ptr [eax + 0x4c]
        test eax, eax
        je   {X_OUT:#x}
        mov  ecx, {POISON_BIT:#x}
        call {DMG_EFFECTS:#x}
        jmp  {X_OUT:#x}
    """, va)


def c_reg_spell(va):
    """`call RegisterSpell` replayed (EBX = the control), then Sulphur Haze."""
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [esi + {{ENTCELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ENT_CREATE:#x}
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
        mov  byte ptr [edi + 0x23], 1
        mov  byte ptr [edi + 0x34], {ATK}
        mov  byte ptr [edi + 0x35], {DMG}
        mov  word ptr [edi + 0x36], {TYPES:#x}
        mov  byte ptr [edi + 0x38], {SHOTS}
        mov  byte ptr [edi + 0x39], {RANGE}
        mov  byte ptr [edi + 0x3a], {EXTRAS}
        mov  byte ptr [edi + 0x3b], {SIDE}
        mov  byte ptr [edi + 0x3c], 1
        mov  eax, {VMT_NEG + SPELL_SLOTS:#x}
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
        lea  eax, [esi + {{CREATECA}}]
        mov  dword ptr [edx + 0x78], eax
        lea  eax, [esi + {{VAL}}]
        mov  dword ptr [edx + 0x80], eax
        lea  eax, [esi + {{VALEX}}]
        mov  dword ptr [edx + 0x84], eax
        lea  eax, [esi + {{FCPRE}}]
        mov  dword ptr [edx + 0x90], eax
        lea  eax, [esi + {{FCVAL}}]
        mov  dword ptr [edx + 0x98], eax
        mov  dword ptr [edi], edx
        mov  edx, edi
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "esi", {"ENTCELL": ENT_CELL, "CREATECA": A["createca"], "VAL": A["val"],
                                "VALEX": A["valex"], "FCPRE": A["fcpre"], "FCVAL": A["fcval"],
                                "NAME": ("TAIL", 8)}, ansistr(SPELL_NAME))


BUILDERS = [
    ("affect", c_affect), ("createca", c_createca), ("val", c_val),
    ("valex", lambda va: c_zeroed(va, ORIG_VALEX, 4, 4)),
    ("fcval", lambda va: c_zeroed(va, ORIG_FCVAL, 4, 8)),
    ("fcpre", c_fcpre), ("exec", c_exec), ("reg_spell", c_reg_spell),
]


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


def interior_jumps(d, ranges):
    """Every branch in AoWEPACK's CODE that lands strictly inside a displaced range."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.skipdata = True
    _e, secs = P.sections(d)
    vs, sva, rs, ra = secs[0]
    lo = P.IMAGE_BASE + sva
    bad = []
    for ins in md.disasm(bytes(d[ra:ra + rs]), lo):
        if ins.mnemonic.startswith("j") or ins.mnemonic == "call":
            try:
                t = int(ins.op_str, 16)
            except ValueError:
                continue
            for a, b in ranges:
                if a < t < b and not (a <= ins.address < b):
                    bad.append((ins.address, t))
    return bad


def checks(d):
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    for vmt, name in ((u(ENT_CELL), b"TEntangle"), (u(TCU_CELL), b"TCombatUnit"),
                      (u(ENTCA_CELL), b"TEntangleSpellCA")):
        cn = P.va2off(d, u(vmt - 0x20))
        if u(vmt - 0x40) != vmt or d[cn + 1:cn + 1 + d[cn]] != name:
            sys.exit("ABORT: %s VMT moved" % name.decode())
    if u(u(ENT_CELL) + 0x78) != 0x557F8B20:
        sys.exit("ABORT: TEntangle.CreateCA moved")
    for va, val in ((u(ENT_CELL) + 0x80, ORIG_VAL), (u(ENT_CELL) + 0x90, ORIG_FCPRE),
                    (u(ENT_CELL) + 0x98, ORIG_FCVAL)):
        if u(va) != val:
            sys.exit("ABORT: TEntangle VMT slot %08X is not %08X" % (va, val))
    o = P.va2off(d, R_SITE)
    if d[o - 4:o] != b"\x8b\xd0\x8b\xc3":
        sys.exit("ABORT: %08X is not preceded by mov edx,eax / mov eax,ebx" % R_SITE)
    o = P.va2off(d, X_SITE)
    if d[o - 8:o] != bytes.fromhex("33d28a530d8b460c"):
        sys.exit("ABORT: TEntangleSpellCA.Execute's target FindID argument load moved")
    if d[P.va2off(d, X_OUT):P.va2off(d, X_OUT) + 3] != bytes.fromhex("5f5e5b"):
        sys.exit("ABORT: TEntangleSpellCA.Execute's exit moved")
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else creates spell 140
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i:i + 3] in (b"\xc7\x40\x10", b"\xc7\x47\x10") and \
                    struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    hooks = [(R_SITE, rel(R_SITE, REGISTER_SPELL, 0xE8), rel(R_SITE, A["reg_spell"], 0xE8)),
             (X_SITE, rel(X_SITE, FINDID, 0xE8), rel(X_SITE, A["exec"], 0xE8))]
    bad = interior_jumps(d, [(X_SITE, X_SITE + 5), (R_SITE, R_SITE + 5)])
    if bad:
        sys.exit("ABORT: jumps into a hook's interior: " + ", ".join("%08X->%08X" % x for x in bad))
    print("  interior sweep: no branch lands inside a displaced range")
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_sulphur_haze -- Sulphur Haze (AoWEPACK)", hooks, blobs, SLOT,
        [(X_SITE, X_SITE + 5, X_FN[0], X_FN[1])])


if __name__ == "__main__":
    main()
