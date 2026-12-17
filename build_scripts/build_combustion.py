#!/usr/bin/env python
r"""
build_combustion.py -- the AoWEPACK half of Spontaneous Combustion (id 135), the Air/Fire dual tier-1
battle spell.  AoWTCPCK half: build_combustion_tc.py.  Data: build_combustion_pfs.py.
Owner's design 2026-11-16 (05-spells-added.md, "Air/Fire: Spontaneous Combustion -- agreed design").

SPONTANEOUS COMBUSTION  a TEntangle INSTANCE (Thousand Threads' recipe, build_threads.py: its combat
  action is a plain TEntangleSpellCA, so saves, network and replays see nothing new), registered at
  0x557FA787 (RegisterCombatSpells' last free direct `call RegisterSpell`, TStoning's, replayed
  first).  No target (build_combustion_tc.py gives it High Prayer's battle class), 12 mana, research
  80, sphere 7 (dual), tier 1, caster family from the record (Evoker).  Spell fields: ATK 20, DMG 8,
  Fire (0x01), 1 shot, range 0xFF, no extra targets, side 2, against RES: they feed only the AI's
  value of a unit, and stand for Burning's two ticks (each a 20-power roll against RES for 4).
  Its RUN-TIME VMT copy (VMT-0x40..+0x9C) replaces:
    +0x78 CreateCA   TEntangle.CreateCA's shape (a TEntangleSpellCA: caster, target, spell id, mana
          on the hero CA) with [CA+0x14] = 1 when the target can catch fire (below), else 0.  No roll.
    +0x80 / +0x84 / +0x98  the damage values (manual AI, auto-combat): 0 for a unit that cannot
          catch fire, else TCombatSpell's own (+0x84 is TCombatSpell's GetCombatDamageValueEx, not
          TEntangle's, so the value is the fields' fire damage).
    +0x90 fcPrefetchCombatCommands  auto-combat queues it only when the enemy side holds more units
          that can catch fire than the caster's side (Taint the Flame's rule, build_deathfire_combat.py).
    +0x94 fcExecuteCombatCommand    every unit on both sides that can catch fire gets one CA; the
          first carries the hero flag (mana).  build_deathfire_combat.py's loop.
  Can catch fire: a combat unit (IsClass TCombatUnit, never a wall), not Magic Immune (0x06), not
  Burning (0x7F) already, not Liquid Body (0xBA) (each item-aware, combat VMT +0xA8), and its unit's
  immunity mask (TAbstractUnit +0xEC) without the fire bit (0x01).
BURNING (0x7F) exactly as a fire hit sets it:
  X   0x557F8A12  TEntangleSpellCA.Execute's first `call TCombatData.FindID` (5 B; reached only with
      [CA+0x14] set, after build_lethe.py's hook at 0x557F8A04 and build_threads.py's at 0x557F8A0A,
      whose non-own path resumes at 0x557F8A0F) -> call cave_exec: for spell 135 the target (FindID
      [CA+0xD]) has TAbstractUnit.ExecuteCombatDamageEffects 0x55781ED8 run on its unit with the
      fire bit alone, as TCombatUnit.ExecuteDamageEffects passes it (EDX = the object's TCombat):
      the immunity mask, build_liquidbody.py's skip, Burning through ExpandAbility (so the unit's
      cache is rebuilt) and the thaw of Frozen (0x5F).  Then out at 0x557F8A61.  Other spells
      tail-jump to FindID.  It bypasses TCombatUnit.ExecuteDamageEffects' entry, where
      build_airwater_ench.py drops the effects of a blow Mistform absorbed: no blow here.
  Burning then runs as from fire: 2 combat turns, each a HitRole(20 - RES) for 4 damage.

RNG: none.  The CA rolls nothing (P2 COMBAT RAW is untouched: no draw added).
Slot 0x558DF000-0x558DF7FF, exclusive.  PIC.  Surgical --undo.  R runs at package init: proved
only by launching the exe.

    python build_scripts/build_combustion.py            dry run + state
    python build_scripts/build_combustion.py --apply
    python build_scripts/build_combustion.py --undo
    python build_scripts/build_combustion.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 135, "Spontaneous Combustion"
MANA, RESEARCH, SPHERE, TIER = 12, 80, 7, 1
ATK, DMG, TYPES, SHOTS, RANGE, EXTRAS, SIDE = 20, 8, 0x01, 1, 0xFF, 0, 2
MAGIC_IMMUNITY, BURNING, LIQUID_BODY, FIRE_BIT = 0x06, 0x7F, 0xBA, 0x01
SLOT = (0x558DF000, 0x558DF800)

REGISTER_SPELL = 0x55779B40
GETMEM, LSTRASG, ISCLASS = 0x55701008, 0x55701150, 0x557010C0
ENT_CELL, ENT_CREATE = 0x557F4FB0, 0x557F8A68
ENTCA_CELL, CA_CREATE = 0x557F4EC8, 0x557298B4
TCU_CELL = 0x55715A54                           # TCombatUnit VMT - 0x40 (its self pointer)
FINDID, GETOBJECTS, GETSIDE, EXEC_CA = 0x55728C68, 0x55726DBC, 0x55726660, 0x55727224
DMG_EFFECTS = 0x55781ED8                        # TAbstractUnit.ExecuteCombatDamageEffects
ORIG_VAL, ORIG_VALEX, ORIG_FCPRE, ORIG_FCVAL = 0x557F7268, 0x557F7324, 0x557F76BC, 0x557F7464
VMT_NEG, SPELL_SLOTS = 0x40, 0x9C

R_SITE = 0x557FA787
X_SITE, X_OUT = 0x557F8A12, 0x557F8A61
X_FN = (0x557F89F4, 0x557F8A65)                 # TEntangleSpellCA.Execute
A = {}


def rel(src, dst, op):
    return bytes([op]) + struct.pack("<i", dst - (src + 5))


def c_affect(va):
    """eax = combat object -> eax 1 when it can catch fire."""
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
        mov  eax, ebx
        mov  edx, {MAGIC_IMMUNITY:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  a_no
        mov  eax, ebx
        mov  edx, {BURNING:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  a_no
        mov  eax, ebx
        mov  edx, {LIQUID_BODY:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  a_no
        mov  eax, dword ptr [ebx + 0x4c]
        test eax, eax
        je   a_no
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xec]
        test al, {FIRE_BIT:#x}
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
        je   c_fire
        mov  eax, dword ptr [edi + 0x14]
        mov  dword ptr [ebx + 0x10], eax
    c_fire:
        mov  eax, esi
        call {A['affect']:#x}
        mov  byte ptr [ebx + 0x14], al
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


def c_count(va):
    """eax = TCombatSide -> eax = its live, enabled objects that can catch fire."""
    return asm(f"""
        push ebx
        push esi
        push edi
        mov  ebx, eax
        xor  edi, edi
        test ebx, ebx
        je   n_done
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        mov  esi, eax
    n_loop:
        dec  esi
        js   n_done
        mov  eax, ebx
        mov  edx, esi
        call {GETOBJECTS:#x}
        test eax, eax
        je   n_loop
        test byte ptr [eax + 0x47], 1
        jne  n_loop
        push eax
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        pop  eax
        je   n_loop
        call {A['affect']:#x}
        add  edi, eax
        jmp  n_loop
    n_done:
        mov  eax, edi
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def c_fcpre(va):
    """+0x90 (eax spell, edx TFastCombatCommandList: +4 caster, +8 own side, +0xC enemy side,
    +0x10 TFastCombat).  The caster's side is read from the TFastCombat's sides array, as
    build_deathfire_combat.py's fixed fcpre reads it."""
    return asm(f"""
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        mov  eax, dword ptr [edi + 0xc]
        call {A['count']:#x}
        mov  ebx, eax
        mov  eax, dword ptr [edi + 4]
        call {GETSIDE:#x}
        movzx eax, al
        and  eax, 0x7f
        mov  edx, dword ptr [edi + 0x10]
        mov  eax, dword ptr [edx + eax*4 + 0x1c]
        call {A['count']:#x}
        cmp  ebx, eax
        mov  eax, esi
        mov  edx, edi
        pop  edi
        pop  esi
        pop  ebx
        jg   p_go
        ret
    p_go:
        jmp  {ORIG_FCPRE:#x}
    """, va)


def c_fcexec(va):
    """+0x94 (eax spell, edx the acting combat object, its +8 the TFastCombat; ecx command) -> al 1.
    Every unit on both sides that can catch fire gets one CA."""
    return asm(f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x10
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], edx
        xor  eax, eax
        mov  dword ptr [ebp - 0xc], eax
        mov  dword ptr [ebp - 0x10], eax
    e_side:
        mov  edx, dword ptr [ebp - 8]
        mov  edx, dword ptr [edx + 8]
        mov  eax, dword ptr [ebp - 0x10]
        mov  esi, dword ptr [edx + eax*4 + 0x1c]
        test esi, esi
        je   e_next
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        mov  edi, eax
    e_obj:
        dec  edi
        js   e_next
        mov  eax, esi
        mov  edx, edi
        call {GETOBJECTS:#x}
        mov  ebx, eax
        test ebx, ebx
        je   e_obj
        test byte ptr [ebx + 0x47], 1
        jne  e_obj
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        test al, al
        je   e_obj
        mov  eax, ebx
        call {A['affect']:#x}
        test eax, eax
        je   e_obj
        cmp  dword ptr [ebp - 0xc], 0
        sete al
        push eax
        mov  ecx, ebx
        mov  edx, dword ptr [ebp - 8]
        mov  eax, dword ptr [ebp - 4]
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x78]
        mov  ebx, eax
        mov  edx, eax
        mov  eax, dword ptr [ebp - 8]
        mov  eax, dword ptr [eax + 8]
        call {EXEC_CA:#x}
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        inc  dword ptr [ebp - 0xc]
        jmp  e_obj
    e_next:
        inc  dword ptr [ebp - 0x10]
        cmp  dword ptr [ebp - 0x10], 2
        jl   e_side
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        mov  al, 1
        ret
    """, va)


def c_exec(va):
    """TEntangleSpellCA.Execute's `call FindID` at X_SITE: ebx = CA ([+0x14] set), esi = TCombat,
    eax = TCombatData, dl = the caster id; [esp] = 0x557F8A17.  The host saved ebx, esi and edi,
    and X_OUT restores them."""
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
        mov  ecx, {FIRE_BIT:#x}
        call {DMG_EFFECTS:#x}
        jmp  {X_OUT:#x}
    """, va)


def c_reg_spell(va):
    """`call RegisterSpell` replayed (EBX = the control), then Spontaneous Combustion."""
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
        mov  byte ptr [edi + 0x39], {RANGE:#x}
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
        lea  eax, [esi + {{FCEXEC}}]
        mov  dword ptr [edx + 0x94], eax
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
                                "VALEX": A["valex"], "FCPRE": A["fcpre"], "FCEXEC": A["fcexec"],
                                "FCVAL": A["fcval"], "NAME": ("TAIL", 8)}, ansistr(SPELL_NAME))


BUILDERS = [
    ("affect", c_affect), ("createca", c_createca), ("val", c_val),
    ("valex", lambda va: c_zeroed(va, ORIG_VALEX, 4, 4)),
    ("fcval", lambda va: c_zeroed(va, ORIG_FCVAL, 4, 8)),
    ("count", c_count), ("fcpre", c_fcpre), ("fcexec", c_fcexec),
    ("exec", c_exec), ("reg_spell", c_reg_spell),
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
    if d[o] != 0xE8:
        sys.exit("ABORT: %08X is not a call" % R_SITE)
    if d[o - 2:o] != b"\x8b\xc3":
        sys.exit("ABORT: %08X is not preceded by mov eax,ebx" % R_SITE)
    o = P.va2off(d, 0x557F8A0F)
    if d[o:o + 3] != bytes.fromhex("8b460c"):
        sys.exit("ABORT: TEntangleSpellCA.Execute's FindID argument load moved")
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else creates spell 135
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
    bad = interior_jumps(d, [(X_SITE, X_SITE + 5)])
    if bad:
        sys.exit("ABORT: jumps into a hook's interior: " + ", ".join("%08X->%08X" % x for x in bad))
    print("  interior sweep: no branch lands inside a displaced range")
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_combustion -- Spontaneous Combustion (AoWEPACK)", hooks, blobs, SLOT,
        [(X_SITE, X_SITE + 5, X_FN[0], X_FN[1])])


if __name__ == "__main__":
    main()
