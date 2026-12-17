#!/usr/bin/env python
r"""
build_threads.py -- the AoWEPACK half of Thousand Threads (id 133), the Death/Earth dual tier-1
battle spell.  AoWTCPCK half: build_threads_tc.py.  Data: build_threads_pfs.py.
Owner's design 2026-11-15 (05-spells-added.md, "Death/Earth: Thousand Threads -- agreed design").

THOUSAND THREADS  a TEntangle INSTANCE (Entangle's single-target status CA with a Resistance roll,
  Curse of Lethe's recipe, build_lethe.py), registered at 0x557FA79E (RegisterCombatSpells' last
  free direct `call RegisterSpell`, replayed first).  Range 8, 1 shot, 20 mana, research 80, sphere
  7 (dual), tier 1, power 10 at +0x34, damage 0, type mask 0x08 (Magic), 2 extra auto-combat
  targets, side 2.  Its RUN-TIME VMT copy (VMT-0x40..+0x9C) replaces:
    +0x78 CreateCA   TEntangle.CreateCA's shape (a TEntangleSpellCA; caster, target, spell id, mana
          on the hero CA) with this spell's filter and roll: a unit that can be webbed (below)
          rolls HitRole(10 - RES), the result in [CA+0x14].  The RES read is Lethe's instruction
          run (`mov eax,esi / mov edx,[eax] / call [edx+0x74]`, caster at [ebp-4]): at
          0x558DD0B1 build_thaumaturgy.py replaces it with a call (res_esi_ebp, thaum_chain.py),
          so the caster's Thaumaturgy level adds to the 10.  This script accepts that call as
          applied and refuses --undo or a re-tune while it is in place: undo build_thaumaturgy.py
          first.
    +0x80 / +0x84 / +0x98  the damage values (manual AI, auto-combat): 0 for a unit that cannot be
          webbed, else the originals.
    +0x90 fcPrefetchCombatCommands  auto-combat queues it only when at least 2 enemy units can be
          webbed.
  Can be webbed: a combat unit (IsClass TCombatUnit, so never a wall), not Magic Immune (0x06,
  item-aware), not Webbed (0x61) already.
WEBBED (0x61) as the Web touch gives it (TWebCA.Execute 0x5576A06C): no new ability.
  E   0x557F8A0A  TEntangleSpellCA.Execute where build_lethe.py's hook resumes (5 B `xor edx,edx /
      mov dl,[ebx+0xc]`; reached only with [CA+0x14] set) -> cave_exec: for spell 133 the target
      (FindID [CA+0xD]) gets Webbed: TAbilityControl.GetAbility(0x61) +0xD0 Expand on its strategic
      unit, then that unit's +0x90, as build_debuffcache.py's cave does after the Web touch's
      Expand.  Cannot act, Defense -4, 3 combat turns (TWebbedAbility).  Other spells replay the
      displaced bytes (Entangle's grant).

RNG: the roll is HitRole's raw RandInt.  Manual combat: build_threads_tc.py reseeds
System.RandSeed from the synced TAoWHSMap.Random before each target's CreateCA (P1 SYNCED, the
bridge).  Auto-combat: P2 COMBAT RAW, as Entangle.
Slot 0x558DD000-0x558DD7FF, exclusive.  PIC.  Surgical --undo.  R runs at package init: proved
only by launching the exe.

    python build_scripts/build_threads.py            dry run + state
    python build_scripts/build_threads.py --apply
    python build_scripts/build_threads.py --undo
    python build_scripts/build_threads.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr
import thaum_chain as TC          # build_thaumaturgy.py calls in from cave_createca

SPELL_ID, SPELL_NAME = 133, "Thousand Threads"
MANA, RESEARCH, SPHERE, TIER = 20, 80, 7, 1
POWER, TYPES, RANGE, EXTRAS = 10, 0x08, 8, 2
WEBBED, MAGIC_IMMUNITY = 0x61, 0x06
SLOT = (0x558DD000, 0x558DD800)

REGISTER_SPELL = 0x55779B40
GETMEM, LSTRASG, ISCLASS, HITROLE = 0x55701008, 0x55701150, 0x557010C0, 0x55725D98
ENT_CELL, ENT_CREATE = 0x557F4FB0, 0x557F8A68
ENTCA_CELL, CA_CREATE = 0x557F4EC8, 0x557298B4
TCU_CELL = 0x55715A54                           # TCombatUnit VMT - 0x40 (its self pointer)
FINDID, GETOBJECTS, GETABILITY = 0x55728C68, 0x55726DBC, 0x557501C0
AOWHSSET = 0x558FA044                           # [.] = AoWHSSet; [+0x80] = TAbilityControl
ORIG_VAL, ORIG_VALEX, ORIG_FCPRE, ORIG_FCVAL = 0x557F7268, 0x557F8BAC, 0x557F76BC, 0x557F7464
VMT_NEG, SPELL_SLOTS = 0x40, 0x9C

R_SITE = 0x557FA79E
E_SITE, E_VANILLA, E_GO, E_OUT = 0x557F8A0A, bytes.fromhex("33d28a530c"), 0x557F8A0F, 0x557F8A61
E_FN = (0x557F89F4, 0x557F8A65)                 # TEntangleSpellCA.Execute
A = {}


def rel(src, dst, op):
    return bytes([op]) + struct.pack("<i", dst - (src + 5))


def c_affect(va):
    """eax = combat object -> eax 1 when it can be webbed."""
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
        mov  edx, {MAGIC_IMMUNITY}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  a_no
        mov  eax, ebx
        mov  edx, {WEBBED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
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
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x74]
        movsx edx, al
        movsx eax, byte ptr [edi + 0x34]
        sub  eax, edx
        call {HITROLE:#x}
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
    +0x10 TFastCombat)."""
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
        cmp  ebp, 2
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
    """TEntangleSpellCA.Execute at E_SITE: ebx = CA ([+0x14] set), esi = TCombat; the host saved
    ebx, esi and edi, and E_OUT restores them."""
    src = f"""
        cmp  dword ptr [ebx + 0x18], {SPELL_ID}
        je   x_ours
        xor  edx, edx
        mov  dl, byte ptr [ebx + 0xc]
        jmp  {E_GO:#x}
    x_ours:
        xor  edx, edx
        mov  dl, byte ptr [ebx + 0xd]
        mov  eax, dword ptr [esi + 0xc]
        call {FINDID:#x}
        test eax, eax
        je   {E_OUT:#x}
        mov  ebx, eax
        {{ANC}}
        mov  eax, dword ptr [edi + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x80]
        mov  edx, {WEBBED:#x}
        call {GETABILITY:#x}
        test eax, eax
        je   {E_OUT:#x}
        mov  edx, dword ptr [ebx + 0x4c]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xd0]
        mov  eax, dword ptr [ebx + 0x4c]
        test eax, eax
        je   {E_OUT:#x}
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x90]
        jmp  {E_OUT:#x}
    """
    return pic(src, va, "edi", {"HSSET": AOWHSSET})


def c_reg_spell(va):
    """`call RegisterSpell` replayed (EBX = the control), then Thousand Threads."""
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
        mov  byte ptr [edi + 0x34], {POWER}
        mov  byte ptr [edi + 0x35], 0
        mov  word ptr [edi + 0x36], {TYPES:#x}
        mov  byte ptr [edi + 0x38], 1
        mov  byte ptr [edi + 0x39], {RANGE}
        mov  byte ptr [edi + 0x3a], {EXTRAS}
        mov  byte ptr [edi + 0x3b], 2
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
    for va, val in ((u(ENT_CELL) + 0x80, ORIG_VAL), (u(ENT_CELL) + 0x84, ORIG_VALEX),
                    (u(ENT_CELL) + 0x90, ORIG_FCPRE), (u(ENT_CELL) + 0x98, ORIG_FCVAL)):
        if u(va) != val:
            sys.exit("ABORT: TEntangle VMT slot %08X is not %08X" % (va, val))
    o = P.va2off(d, R_SITE)
    if d[o] != 0xE8:
        sys.exit("ABORT: %08X is not a call" % R_SITE)
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else creates spell 133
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
             (E_SITE, E_VANILLA, rel(E_SITE, A["exec"], 0xE9))]
    bad = interior_jumps(d, [(E_SITE, E_SITE + len(E_VANILLA))])
    if bad:
        sys.exit("ABORT: jumps into a hook's interior: " + ", ".join("%08X->%08X" % x for x in bad))
    print("  interior sweep: no branch lands inside a displaced range")
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_threads -- Thousand Threads (AoWEPACK)", hooks, TC.accept(blobs, "build_threads.py"), SLOT,
        [(E_SITE, E_SITE + len(E_VANILLA), E_FN[0], E_FN[1])])


if __name__ == "__main__":
    main()
