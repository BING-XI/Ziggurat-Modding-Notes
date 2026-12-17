#!/usr/bin/env python
r"""
build_steam_veil.py -- the AoWEPACK half of Steam Veil (id 141), the Fire/Water dual tier-1 battle
spell: a wall of steam, two hexes deep, that no one sees through and that catches missiles.  The
wall, its fading and its look: build_steam_veil_tc.py.  Data: build_steam_veil_pfs.py.  Owner's
design 2026-12-02 (05-spells-added.md, "Fire/Water: Steam Veil -- agreed design").

THE SPELL  a TDeathRay instance (a plain TCombatSpell, Vafur Flames' recipe), registered at
  0x557FA72B (RegisterCombatSpells' last free direct `call RegisterSpell`, EBX = the control,
  replayed first).  Mana 10, research 80 (a dual tier-1 spell takes a single tier-2 figure), upkeep
  0, sphere 7 (dual), tier 1, caster family 1 (Evoker) at +0x23; ATK 0 / DMG 0, no damage types,
  1 shot, range 8 (the project's battle-spell range), no auto-combat extras, side 2.  Nothing in it
  strikes: the wall is build_steam_veil_tc.py's.
  Its RUN-TIME VMT copy (VMT-0x40..+0x9C; parent stays TCombatSpell) keeps it out of both AIs and
  out of auto-resolve (owner: not cast in auto-combat; the computer never casts it):
    +0x80 GetCombatDamageValue    0
    +0x84 ...Ex                   the out record zeroed (ret 4)
    +0x90 fcPrefetchCombatCommands  queues nothing
    +0x94 fcExecuteCombatCommand    does nothing, AL = 1
    +0x98 fcGetDamageValueEx      the out record zeroed (ret 8)
THE LOG  sv_log, entry pinned at 0x558D6000 (a jmp), called by build_sand_storm_tc.py's S through
  the rebase delta of AoWTCPCK's AoWHSMap import cell when build_steam_veil_tc.py catches a shot:
  EAX = @rec, rec +0 kind (1 the shot comes down on a unit in the steam, 2 it is lost in the steam)
  +4 the shooter +8 the unit aimed at (0 = none) +0xC the unit hit (kind 1) +0x10 spell id (-1 = an
  ability).  build_sand_storm.py's ss_log, re-worded; build_combatlog_lib.py's cl_live / cl_name /
  cl_emit, so live manual battles only.
      Archer's shot at Orc flies into the steam and hits Goblin  (Steam Veil)
      Wizard's Flaming Arrow at Orc is lost in the steam  (Steam Veil)
RNG: none.  Slot 0x558D6000-0x558D63FF, exclusive.  PIC.  Surgical --undo.  The registration runs at
package init: proved only by launching the exe.

    python build_scripts/build_steam_veil.py            dry run + state
    python build_scripts/build_steam_veil.py --apply
    python build_scripts/build_steam_veil.py --undo
    python build_scripts/build_steam_veil.py --dis
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run
from piccave import pic, ansistr

STEAM_ID, STEAM_NAME = 141, "Steam Veil"
MANA, RESEARCH, SPHERE, TIER, FAMILY = 10, 80, 7, 1, 1
ATK, DMG, TYPES, SHOTS, RANGE = 0, 0, 0x0000, 1, 8
SLOT = (0x558D6000, 0x558D6400)
REGISTER_SPELL, LSTRASG, GETMEM = 0x55779B40, 0x55701150, 0x55701008
DEATHRAY_CELL, DEATHRAY_CREATE, DEATHRAY_VMT = 0x557F46A0, 0x557F82B0, 0x557F46E0
VMT_NEG, VMT_SLOTS = 0x40, 0x9C
H_REG = 0x557FA72B
LOG_ENTRY = SLOT[0]
# combat log (build_combatlog_lib.py's contract; build_sand_storm.py's ss_log)
CL = {"cl_emit": 0x5589AC00, "cl_name": 0x5589AC10, "cl_live": 0x5589AC20}
LSTRLASG, LSTRCAT, LSTRARRCLR = 0x55701158, 0x55701188, 0x55701148
AOWHSSET, SPELLCTRL_OFF, GETSPELL, SPELL_NAME_OFF = 0x558FA044, 0x84, 0x55779AC8, 0x08
LIT = [("SHOT", "'s shot"), ("POSS", "'s "), ("AT", " at "),
       ("ONTO", " flies into the steam and hits "), ("LOST", " is lost in the steam"),
       ("TAG", "  (Steam Veil)")]
A = {}


def lstr(s):
    b = ansistr(s)
    return b + b"\0" * (-len(b) % 4)


def literals():
    data, lit = bytearray(), {}
    for k, s in LIT:
        lit[k] = len(data) + 8
        data += lstr(s)
    return bytes(data), lit


def c_stub(va):
    return jmp_to(va, A["log"], 5) + b"\xCC" * 3


def c_log(va):
    """sv_log(eax = @rec)."""
    data, lit = literals()
    L = lambda k: "[edi + {L_%s}]" % k

    def cat(k):
        return f"""
        lea  eax, [ebp - 4]
        lea  edx, {L(k)}
        call {LSTRCAT:#x}"""

    def cat_name(src):
        return f"""
        mov  eax, {src}
        lea  edx, [ebp - 8]
        call {CL['cl_name']:#x}
        lea  eax, [ebp - 4]
        mov  edx, dword ptr [ebp - 8]
        call {LSTRCAT:#x}"""

    src = f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x10
        push ebx
        push esi
        push edi
        mov  esi, eax
        xor  eax, eax
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], eax
        mov  dword ptr [ebp - 0xc], eax
        {{ANC}}
        call {CL['cl_live']:#x}
        test eax, eax
        je   g_done
        mov  eax, dword ptr [esi + 4]
        lea  edx, [ebp - 4]
        call {CL['cl_name']:#x}
        mov  edx, dword ptr [esi + 0x10]
        test edx, edx
        js   g_shot
        mov  eax, dword ptr [edi + {{HSSET}}]
        test eax, eax
        je   g_shot
        mov  eax, dword ptr [eax + {SPELLCTRL_OFF:#x}]
        test eax, eax
        je   g_shot
        call {GETSPELL:#x}
        test eax, eax
        je   g_shot
        mov  edx, dword ptr [eax + {SPELL_NAME_OFF:#x}]
        test edx, edx
        je   g_shot
        lea  eax, [ebp - 0xc]
        call {LSTRLASG:#x}
        {cat('POSS')}
        lea  eax, [ebp - 4]
        mov  edx, dword ptr [ebp - 0xc]
        call {LSTRCAT:#x}
        jmp  g_at
    g_shot:
        {cat('SHOT')}
    g_at:
        cmp  dword ptr [esi + 8], 0
        je   g_dev
        {cat('AT')}
        {cat_name('dword ptr [esi + 8]')}
    g_dev:
        cmp  dword ptr [esi], 1
        jne  g_lost
        {cat('ONTO')}
        {cat_name('dword ptr [esi + 0xc]')}
        jmp  g_tag
    g_lost:
        {cat('LOST')}
    g_tag:
        {cat('TAG')}
        mov  eax, dword ptr [ebp - 4]
        call {CL['cl_emit']:#x}
    g_done:
        lea  eax, [ebp - 0xc]
        mov  edx, 3
        call {LSTRARRCLR:#x}
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """
    fields = {"HSSET": AOWHSSET}
    for k, off in lit.items():
        fields["L_" + k] = ("TAIL", off)
    return pic(src, va, "edi", fields, data)


def c_val(va):
    return asm("""
        xor  eax, eax
        ret
    """, va)


def c_zeroed(va, out_at, popn):
    """A DV-record method whose out pointer is [esp+out_at] at entry: zero 0x14 bytes, ret popn."""
    return asm(f"""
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
    return asm("ret", va)


def c_fcexec(va):
    return asm("""
        mov  al, 1
        ret
    """, va)


def c_reg(va):
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [esi + {{DRCELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {DEATHRAY_CREATE:#x}
        mov  edi, eax
        lea  eax, [edi + 8]
        lea  edx, [esi + {{NAME}}]
        call {LSTRASG:#x}
        mov  dword ptr [edi + 0x10], {STEAM_ID}
        mov  dword ptr [edi + 0x14], {MANA}
        mov  dword ptr [edi + 0x18], {RESEARCH}
        mov  dword ptr [edi + 0x1c], 0
        mov  byte ptr [edi + 0x20], {SPHERE}
        mov  byte ptr [edi + 0x21], {TIER}
        mov  byte ptr [edi + 0x23], {FAMILY}
        mov  byte ptr [edi + 0x34], {ATK}
        mov  byte ptr [edi + 0x35], {DMG}
        mov  word ptr [edi + 0x36], {TYPES:#x}
        mov  byte ptr [edi + 0x38], {SHOTS}
        mov  byte ptr [edi + 0x39], {RANGE}
        mov  byte ptr [edi + 0x3a], 0
        mov  byte ptr [edi + 0x3b], 2
        mov  byte ptr [edi + 0x3c], 0
        mov  eax, {VMT_NEG + VMT_SLOTS:#x}
        call {GETMEM:#x}
        mov  edx, eax
        push esi
        push edi
        mov  esi, dword ptr [edi]
        sub  esi, {VMT_NEG:#x}
        mov  edi, edx
        mov  ecx, {(VMT_NEG + VMT_SLOTS) // 4:#x}
        cld
        rep movsd dword ptr es:[edi], dword ptr [esi]
        pop  edi
        pop  esi
        add  edx, {VMT_NEG:#x}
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
    return pic(src, va, "esi", {"DRCELL": DEATHRAY_CELL, "VAL": A["val"], "VALEX": A["valex"],
                                "FCPRE": A["fcpre"], "FCEXEC": A["fcexec"], "FCVAL": A["fcval"],
                                "NAME": ("TAIL", 8)}, ansistr(STEAM_NAME))


BUILDERS = [("stub", c_stub), ("val", c_val), ("valex", lambda va: c_zeroed(va, 4, 4)),
            ("fcval", lambda va: c_zeroed(va, 4, 8)), ("fcpre", c_fcpre), ("fcexec", c_fcexec),
            ("log", c_log), ("reg", c_reg)]


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x200)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            A[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert A["stub"] == LOG_ENTRY and va <= SLOT[1], "layout"
    return blobs


def checks(d):
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    if u(DEATHRAY_CELL) != DEATHRAY_VMT or u(DEATHRAY_VMT - 0x20) - DEATHRAY_VMT != VMT_SLOTS:
        sys.exit("ABORT: TDeathRay's class cell or VMT size moved")
    if rb(H_REG - 2, 2) != b"\x8b\xc3":
        sys.exit("ABORT: `mov eax,ebx` is not before %08X" % H_REG)
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:            # nobody else creates spell 141
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48) and d[i + 2] == 0x10 \
                    and struct.unpack_from("<I", d, i + 3)[0] == STEAM_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, STEAM_ID))


def main():
    blobs = layout()
    d = open(P.TARGET, "rb").read()
    checks(d)
    rel = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
    hooks = [(H_REG, rel(H_REG, REGISTER_SPELL), rel(H_REG, A["reg"]))]
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_steam_veil -- Steam Veil (AoWEPACK)", hooks, blobs, SLOT, [])


if __name__ == "__main__":
    main()
