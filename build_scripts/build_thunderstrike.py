#!/usr/bin/env python
r"""
build_thunderstrike.py -- Thunderstrike (ability 0x21): a long-range lightning strike that lands at
its target with no projectile, as Call Flames does, scattered up to 2 hexes, with half damage to the
hexes next to where it lands.  AoWEPACK.dpl half: registration and auto-combat.  Manual combat:
build_thunderstrike_tc.py.  Data: build_thunderstrike_pfs.py (Ability.pfs record 43) and
build_thunderstrike_units.py (the carriers).  Owner's design 2026-11-20 (03-abilities-added.md,
"Thunderstrike").

WHAT IT IS
    A TRangedAttackAbility built by the ranged ctor, like Call Flames (0x1F) and Shoot Bolt:
        ATK 13   DAM 10   1 shot   range band 3 (long, 12 hexes)   type word 0x0004 (Lightning)
    The id 0x21 is one of the two gap ids left below the vanilla top (03-abilities-added.md, "Picking
    a free id"): no registration, no Ability.pfs record, and re_tools/abquery.py finds no ability
    query for it in AoWEPACK, AoWTCPCK or AoWz.exe; idladder.py hits only generic range ladders.  A
    gap id needs no ceiling bump (both LADDERs are far above it).

REGISTRATION (package init -- prove by launching the exe)
    R  0x5576F725  Call Flames' `call RegisterAbility` in the ranged-registration routine 0x5576F2EC
                   (EBX = the control) -> call cave_reg, which replays it, then builds Thunderstrike
                   with the ranged ctor 0x5576ED48 (EAX id, EDX name, CL attack; stack: damage,
                   shots, band, types, fast-combat icon -- the last is read by nothing; 0x7C is
                   Lightning Bolts' hit icon, Combat.ILB 124) in the shape re_tools/ranged_stats.py
                   reads, and registers it.  The ctor's selection mask 0x41 is overridden by
                   Ability.pfs tag 9 (0x03FF).

AUTO-COMBAT (owner's rule, 2026-11-20; auto-resolve has no hexes)
    U  0x5576EBCF  TRangedAttackAbility.fcExecuteCombatCommand's shot loop, `mov ecx,ebp / mov
                   edx,ebx / mov eax,[esp+4]` (8 B, after build_sand_storm.py's 0x5576EBCA, which
                   pushes the cover and jumps here) -> jmp cave_auto.  Any other ability replays the
                   three moves and makes its vanilla call 0x5576EBD7.  For 0x21 the shot is seven
                   groups, chances 10, 7, 7, 7, 4, 4, 4 % (the manual scatter's per-hex chances: the
                   aimed hex, three of its neighbours, three hexes two away):
                     full check  until one lands: group 1 the command's target; groups 2-7 a unit
                                 picked at random among the standing units that are not the shooter
                                 and have not been checked or struck in this attack; no unit left,
                                 no check.  It lands on RandInt(100) < chance.
                     two half checks per group, after the full one: RandInt(100) < chance, then a
                                 unit picked at random among the standing units that are not the
                                 shooter and have not been struck in this attack.  Every success
                                 strikes, so several units can take half damage.
                   A strike is the vanilla shot (CreateRangedAttackCA, TCombat.ExecuteCombatAction,
                   the CA freed) with the cover TFastCombat.GetWallSituation gives for that unit.  A
                   half strike halves the ability's damage byte [ab+0x29] (10 -> 5) around
                   CreateRangedAttackCA and puts it back, so it rolls ATK 13 against DEF for DAM 5
                   (plus whatever the damage chain adds, Marksmanship included).  Units are either
                   side; the shooter never.  Nothing struck: a dud.  The cave then drops the pushed
                   cover and resumes at 0x5576EBEF (build_extrashots.py's cave), as after a vanilla
                   shot.
    RNG: P2 COMBAT RAW -- auto-resolve code after TCombat.Execute's re-anchor (12-re-toolchain.md
    §4.4), the shot loop's own CreateRangedAttackCA draws raw (HitRole).  Every check, pick and
    strike is decided by replicated state and earlier raw draws, so peers draw alike.  The draws are
    made here, in the command (the CA's Generate step), never in a CA's Execute, so the battle
    replay (§4.5a) replays the struck units' logged CAs as they were.

Slot 0x558E5000-0x558E57FF, exclusive.  PIC: rel32 to in-module code and thunks, one call/pop anchor
per routine (the name literal; the TCombatUnit class cell 0x55715A54).

Couplings.
  * U 0x5576EBCF is build_sand_storm.py's cave_ranged resume address (its R_BACK): Sand Storm hooks
    0x5576EBCA (`mov eax,[esp+4] / push eax`, 5 B), replays both and jumps here, so cave_auto sees
    vanilla's state there; its "lost" path (missile kinds 1-3 while the storm blows) jumps to
    0x5576EBEF past this hook.  build_extrashots.py's extra shot jumps back to 0x5576EBCA.  Either
    script can be undone alone: without Sand Storm the vanilla bytes at 0x5576EBCA fall through to
    this hook; without this hook Sand Storm resumes on vanilla bytes.  Sand Storm drops 40 % of
    missile shots while the storm blows; its NOT_MISSILES names 0x21, so Thunderstrike is never
    dropped (its dry run asserts AbilTypes kinds 1-3 against the factory scan).  build_extrashots.py's
    0x5576EBEF runs after; its NOT_MISSILES names 0x21 too (added 2026-11-20, source only: its scan
    of the ranged ctor's callers, cave registrations included, would otherwise take 0x21 in on a
    re-apply).  cave_auto returns onto 0x5576EBEF exactly as a vanilla shot does.
  * Record 43, the units, the hero-offer row: build_thunderstrike_pfs.py,
    build_thunderstrike_units.py, heroskill_races.json, herodlg_cats.py.
  * re_tools/ability_names.py MODDED names 0x21.

Proved: launched (game and editor) in a throwaway prefix on a hidden display -- no error window;
the live registry holds 0x21 "Thunderstrike", TRangedAttackAbility, 13/10, band 3, types 4, cost
16, mask 0x03FF.  build_scripts/thunderstrike_emulate.py runs cave_auto under unicorn against a
Python model of the rule on the same RandInt stream (random battles, fallen units, walls, the
shooter in the list): every strike, its unit, DAM 10/5 and cover agree; esp and EBX/EBP/EDI hold.
Unproven, static checks cannot reach it: the ladder in a real auto-resolved battle.

Undo: --undo is surgical.  Undo build_thunderstrike_units.py and build_thunderstrike_pfs.py first --
a unit carrying an unregistered id meets a nil registry slot.

    python build_scripts/build_thunderstrike.py            dry run + state
    python build_scripts/build_thunderstrike.py --apply
    python build_scripts/build_thunderstrike.py --undo
    python build_scripts/build_thunderstrike.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                                        # noqa: BLE001
    pass

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run
from piccave import pic

HERE = os.path.dirname(os.path.abspath(__file__))
P.TARGET = os.path.join(P.GAME, "AoWEPACK.dpl")
P.IMAGE_BASE = 0x55700000

ABIL_ID = 0x21
NAME = "Thunderstrike"
ATK, DAM, SHOTS, BAND = 13, 10, 1, 3        # owner 2026-11-20 ("12 attack, maybe even more, 13")
TYPES = 0x0004                              # dtLightning
FC_ICON = 0x7C                              # ignored ctor argument: Lightning Bolts' Combat.ILB 124
CHANCES = (10, 7, 7, 7, 4, 4, 4)            # owner 2026-11-20: the manual per-hex chances 10/7/4
HALVES = 2                                  # half-damage checks per full check (owner: "twice as many")

REGISTER = 0x55750238                       # TAbilityControl.RegisterAbility
CREATE_RANGED = 0x5576ED48                  # TRangedAttackAbility ctor
CTORS = {0x5576601C: "CreateEnhancementAbility", CREATE_RANGED: "ranged ctor",
         0x5576EDE8: "bolt ctor", 0x5576EE84: "breath ctor"}
R_SITE = 0x5576F725                         # Call Flames' call RegisterAbility
U_SITE, U_CALL, U_NEXT = 0x5576EBCF, 0x5576EBD7, 0x5576EBEF
U_VAN = bytes.fromhex("8bcd8bd38b442404")   # mov ecx,ebp / mov edx,ebx / mov eax,[esp+4]
FCEXEC = (0x5576EB70, 0x5576EC10)           # TRangedAttackAbility.fcExecuteCombatCommand
REGFN = (0x5576F2EC, 0x5576F800)

CD_COUNT, CD_GET = 0x55728BEC, 0x55728BF8   # TCombatData.GetCount / GetObjects
ISCLASS, TCU_CELL = 0x557010C0, 0x55715A54  # System.@IsClass thunk; cell -> AoWE..TCombatUnit
RANDINT = 0x55701080                        # System.@RandInt thunk (EAX = n -> 0..n-1)
CREATE_RA_CA = 0x5576EAE4                   # CreateRangedAttackCA(eax ab, edx shooter, ecx target, [cover])
EXEC_CA = 0x55727224                        # TCombat.ExecuteCombatAction(eax combat, edx CA)
WALLSIT = 0x5574468C                        # TFastCombat.GetWallSituation(eax combat, edx shooter, ecx target)
AB_DAM = 0x29                               # TRangedAttackAbility damage byte (GetDamageRA 0x5576E614)

SLOT = (0x558E5000, 0x558E5800)
PINNED = {"cave_reg": 0x558E5000, "cave_auto": 0x558E5080}


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def ansistr(s):
    b = s.encode("latin1")
    return struct.pack("<iI", -1, len(b)) + b + b"\0"


def build_reg(va):
    """Replays the displaced RegisterAbility (Call Flames), then builds and registers Thunderstrike
    the way the host's own blocks do.  EBX = the control throughout; the ctor pops its arguments."""
    code = bytearray(call_to(va, REGISTER))
    code += asm(f"""
        push {DAM}
        push {SHOTS}
        push {BAND}
        mov  eax, {TYPES:#x}
        push eax
        push {FC_ICON:#x}
    """, va + len(code))
    at = va + len(code)
    code += b"\xE8\x00\x00\x00\x00"                     # call $+5 -- raw: keystone drops it
    anchor = at + 5
    code += asm("pop eax", anchor)
    fix = len(code)
    code += b"\x8D\x90" + b"\0\0\0\0"                   # lea edx,[eax+disp32] -> the name chars
    code += asm(f"""
        mov  cl, {ATK:#x}
        mov  eax, {ABIL_ID:#x}
        call {CREATE_RANGED:#x}
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER:#x}
        ret
    """, va + len(code))
    while len(code) % 4:
        code += b"\x90"
    lit = va + len(code) + 8
    code += ansistr(NAME)
    struct.pack_into("<i", code, fix + 2, lit - anchor)
    return bytes(code)


def build_auto(va):
    """Entry from U: [esp] the cover the host pushed, [esp+4] the ability, EBX the shooter, EBP the
    target, EDI the shot counter (all three host registers are given back).
    Frame: [ebp-4] ability, -8 shooter, -0xC target, -0x14 combat data, -0x18 full strike landed,
    -0x1C group, -0x20 half checks left, -0x24 chance, -0x28 struck count, -0x2C checked count,
    -0x34 TCombatUnit class, -0x38 exclusion mode (1: also not checked), -0x40 saved damage byte,
    -0x80 struck units (16), -0xA0 full-checked units (8)."""
    groups = len(CHANCES)
    assert CHANCES[0] > CHANCES[1] == CHANCES[3] > CHANCES[4] == CHANCES[6] and groups == 7
    src = f"""
        mov  eax, dword ptr [esp + 4]
        cmp  dword ptr [eax + 0xc], {ABIL_ID:#x}
        je   t_ours
        mov  ecx, ebp
        mov  edx, ebx
        jmp  {U_CALL:#x}
    t_ours:
        push ebp
        mov  ebp, esp
        sub  esp, 0xa0
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], ebx
        mov  eax, dword ptr [ebp]
        mov  dword ptr [ebp - 0xc], eax
        mov  eax, dword ptr [ebx + 8]
        mov  eax, dword ptr [eax + 0xc]
        mov  dword ptr [ebp - 0x14], eax
        {{ANC}}
        mov  eax, dword ptr [ebx + {{TCU}}]
        mov  dword ptr [ebp - 0x34], eax
        xor  eax, eax
        mov  dword ptr [ebp - 0x18], eax
        mov  dword ptr [ebp - 0x1c], eax
        mov  dword ptr [ebp - 0x28], eax
        mov  dword ptr [ebp - 0x2c], eax
    m_group:
        mov  eax, dword ptr [ebp - 0x1c]
        mov  ecx, {CHANCES[0]}
        test eax, eax
        je   m_ch
        mov  ecx, {CHANCES[1]}
        cmp  eax, 3
        jbe  m_ch
        mov  ecx, {CHANCES[4]}
    m_ch:
        mov  dword ptr [ebp - 0x24], ecx
        cmp  dword ptr [ebp - 0x18], 0
        jne  m_halves
        cmp  dword ptr [ebp - 0x1c], 0
        jne  m_fpick
        mov  esi, dword ptr [ebp - 0xc]
        jmp  m_fcheck
    m_fpick:
        mov  dword ptr [ebp - 0x38], 1
        call f_pick
        test eax, eax
        je   m_halves
        mov  esi, eax
    m_fcheck:
        mov  ecx, dword ptr [ebp - 0x2c]
        mov  dword ptr [ebp + ecx*4 - 0xa0], esi
        inc  dword ptr [ebp - 0x2c]
        mov  eax, 100
        call {RANDINT:#x}
        cmp  eax, dword ptr [ebp - 0x24]
        jge  m_halves
        mov  dword ptr [ebp - 0x18], 1
        mov  eax, esi
        xor  edx, edx
        call f_strike
    m_halves:
        mov  dword ptr [ebp - 0x20], {HALVES}
    m_half:
        mov  dword ptr [ebp - 0x38], 0
        call f_count
        test eax, eax
        je   m_hnext
        mov  eax, 100
        call {RANDINT:#x}
        cmp  eax, dword ptr [ebp - 0x24]
        jge  m_hnext
        call f_pick
        test eax, eax
        je   m_hnext
        mov  edx, 1
        call f_strike
    m_hnext:
        dec  dword ptr [ebp - 0x20]
        jne  m_half
        inc  dword ptr [ebp - 0x1c]
        cmp  dword ptr [ebp - 0x1c], {groups}
        jb   m_group
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        add  esp, 4
        jmp  {U_NEXT:#x}

    f_elig:
        test eax, eax
        je   e_no
        cmp  eax, dword ptr [ebp - 8]
        je   e_no
        push esi
        mov  esi, eax
        mov  edx, dword ptr [ebp - 0x34]
        call {ISCLASS:#x}
        test al, al
        je   e_pop
        mov  ecx, dword ptr [ebp - 0x28]
    e_s:
        dec  ecx
        js   e_sdone
        cmp  esi, dword ptr [ebp + ecx*4 - 0x80]
        je   e_pop
        jmp  e_s
    e_sdone:
        cmp  dword ptr [ebp - 0x38], 0
        je   e_stand
        mov  ecx, dword ptr [ebp - 0x2c]
    e_c:
        dec  ecx
        js   e_stand
        cmp  esi, dword ptr [ebp + ecx*4 - 0xa0]
        je   e_pop
        jmp  e_c
    e_stand:
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x60]
        pop  esi
        ret
    e_pop:
        pop  esi
    e_no:
        xor  eax, eax
        ret

    f_count:
        push edi
        push esi
        xor  edi, edi
        xor  esi, esi
    c_loop:
        mov  eax, dword ptr [ebp - 0x14]
        call {CD_COUNT:#x}
        cmp  esi, eax
        jge  c_done
        mov  edx, esi
        mov  eax, dword ptr [ebp - 0x14]
        call {CD_GET:#x}
        call f_elig
        test al, al
        je   c_next
        inc  edi
    c_next:
        inc  esi
        jmp  c_loop
    c_done:
        mov  eax, edi
        pop  esi
        pop  edi
        ret

    f_pick:
        call f_count
        test eax, eax
        je   p_out
        call {RANDINT:#x}
        push edi
        push esi
        mov  edi, eax
        xor  esi, esi
    k_loop:
        mov  eax, dword ptr [ebp - 0x14]
        call {CD_COUNT:#x}
        cmp  esi, eax
        jge  k_none
        mov  edx, esi
        mov  eax, dword ptr [ebp - 0x14]
        call {CD_GET:#x}
        push eax
        call f_elig
        test al, al
        pop  eax
        je   k_next
        test edi, edi
        je   k_done
        dec  edi
    k_next:
        inc  esi
        jmp  k_loop
    k_none:
        xor  eax, eax
    k_done:
        pop  esi
        pop  edi
    p_out:
        ret

    f_strike:
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        mov  ecx, esi
        mov  edx, dword ptr [ebp - 8]
        mov  eax, dword ptr [ebp - 8]
        mov  eax, dword ptr [eax + 8]
        call {WALLSIT:#x}
        xor  edx, edx
        cmp  al, 2
        jne  s_cover
        mov  edx, 2
    s_cover:
        push edx
        mov  eax, dword ptr [ebp - 4]
        movzx ecx, byte ptr [eax + {AB_DAM:#x}]
        mov  dword ptr [ebp - 0x40], ecx
        test edi, edi
        je   s_full
        shr  ecx, 1
        mov  byte ptr [eax + {AB_DAM:#x}], cl
    s_full:
        mov  ecx, esi
        mov  edx, dword ptr [ebp - 8]
        call {CREATE_RA_CA:#x}
        mov  ecx, dword ptr [ebp - 4]
        mov  edx, dword ptr [ebp - 0x40]
        mov  byte ptr [ecx + {AB_DAM:#x}], dl
        mov  edi, eax
        mov  edx, eax
        mov  eax, dword ptr [ebp - 8]
        mov  eax, dword ptr [eax + 8]
        call {EXEC_CA:#x}
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        mov  ecx, dword ptr [ebp - 0x28]
        mov  dword ptr [ebp + ecx*4 - 0x80], esi
        inc  dword ptr [ebp - 0x28]
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "ebx", {"TCU": TCU_CELL})


BUILDERS = [("cave_reg", build_reg), ("cave_auto", build_auto)]


def layout():
    blobs = [(n, PINNED[n], b(PINNED[n])) for n, b in BUILDERS]
    ends = sorted((va, va + len(blob), n) for n, va, blob in blobs)
    for (a0, a1, an), (b0, _b1, bn) in zip(ends, ends[1:] + [(SLOT[1], 0, "slot end")]):
        assert a1 <= b0, "%s (%d B) runs into %s -- move the pins" % (an, a1 - a0, bn)
    return blobs


def self_checks(blobs):
    """The bytes this build emits, checked before anything is written."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    lit = ansistr(NAME)
    for name, va, blob in blobs:
        code = blob[:-len(lit)].rstrip(b"\x90") if name == "cave_reg" else blob.rstrip(b"\x90")
        if name == "cave_reg":
            assert blob.endswith(lit), "cave_reg does not end in its name literal"
        ins = list(md.disasm(code, va))
        assert sum(i.size for i in ins) == len(code), "%s does not disassemble cleanly" % name
        for i in ins:
            assert "0xffffff" not in i.op_str or i.mnemonic in ("call", "jmp"), \
                "%s %08X: sign-extended immediate: %s %s" % (name, i.address, i.mnemonic, i.op_str)
            if i.mnemonic == "push" and i.op_str.startswith("0x"):
                assert int(i.op_str, 16) < 0x80, "%s %08X: push %s" % (name, i.address, i.op_str)
    _n, va, blob = blobs[0]
    k = blob.index(b"\xE8\x00\x00\x00\x00")
    disp = struct.unpack_from("<i", blob, k + 6 + 2)[0]
    assert blob[k + 5] == 0x58 and blob[k + 6:k + 8] == b"\x8D\x90"
    assert blob[k + 5 + disp:k + 5 + disp + len(NAME)] == NAME.encode("latin1"), "anchor misses the name"
    hits = [j for j in range(len(blob) - 5) if blob[j] == 0xE8
            and va + j + 5 + struct.unpack_from("<i", blob, j + 1)[0] == CREATE_RANGED]
    assert len(hits) == 1, "cave_reg calls the ranged ctor %d times" % len(hits)
    i = hits[0]
    assert blob[i - 5] == 0xB8 and struct.unpack_from("<I", blob, i - 4)[0] == ABIL_ID
    assert blob[i - 7] == 0xB1 and blob[i - 6] == ATK
    pushes, j = [], max(0, i - 0x50)
    while j < i - 1:
        if blob[j] == 0x6A:
            pushes.append(blob[j + 1])
            j += 2
        else:
            j += 1
    assert pushes[-4:-1] == [DAM, SHOTS, BAND], "ranged_stats would read %r" % pushes[-4:]
    d = open(P.TARGET, "rb").read()
    # the vanilla shot loop this cave stands in for: the call it resumes on and the cover it pops
    o = P.va2off(d, U_CALL)
    assert d[o] == 0xE8 and U_CALL + 5 + struct.unpack_from("<i", d, o + 1)[0] == CREATE_RA_CA, \
        "0x5576EBD7 is no longer call CreateRangedAttackCA"
    o = P.va2off(d, CREATE_RA_CA + 0x86)
    assert d[o:o + 3] == b"\xc2\x04\x00", "CreateRangedAttackCA no longer ends ret 4"
    o = P.va2off(d, 0x5576E618)
    assert d[o:o + 3] == bytes([0x8A, 0x58, AB_DAM]), "GetDamageRA no longer reads the damage at +0x29"
    o = P.va2off(d, TCU_CELL)
    assert struct.unpack_from("<I", d, o)[0] == 0x55715A94, "TCU_CELL is not the TCombatUnit class cell"


def check_id():
    """0x21 must be ours alone: no registration idiom outside our slot registers it, ability_names
    gives it no other name, and Ability.pfs holds no record for it but ours."""
    d = open(P.TARGET, "rb").read()
    _e, secs = P.sections(d)
    vs, sva, rs, ra = secs[0]
    used = []
    for i in range(ra + 5, ra + rs - 5):
        if d[i] == 0xE8:
            src = P.IMAGE_BASE + sva + (i - ra)
            dst = src + 5 + struct.unpack_from("<i", d, i + 1)[0]
            if dst in CTORS and d[i - 5] == 0xB8:
                used.append((struct.unpack_from("<I", d, i - 4)[0], src, CTORS[dst]))
    lo, hi = SLOT
    clash = [u for u in used if u[0] == ABIL_ID and not lo <= u[1] < hi]
    if clash:
        sys.exit("ABORT: %s at %08X also registers %#x -- re-derive ABIL_ID" % (clash[0][2], clash[0][1], ABIL_ID))
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import pfs, ability_names
    named = ability_names.names()
    if named.get(ABIL_ID, NAME) != NAME:
        sys.exit("ABORT: ability_names gives %#x to %r -- re-derive ABIL_ID" % (ABIL_ID, named[ABIL_ID]))
    keys = {rid - 10 for rid, _b in pfs.load("ability.pfs")[0]}
    print("  id %#x ours alone; Ability.pfs record %d %s; ability_names %s" % (
        ABIL_ID, ABIL_ID + 10, "present" if ABIL_ID in keys else "absent",
        "names it" if ABIL_ID in named else "DOES NOT NAME IT (add it to MODDED)"))


def main():
    blobs = layout()
    self_checks(blobs)
    check_id()
    hooks = [(R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, PINNED["cave_reg"])),
             (U_SITE, U_VAN, jmp_to(U_SITE, PINNED["cave_auto"], len(U_VAN)))]
    interior = [(R_SITE, R_SITE + 5) + REGFN, (U_SITE, U_SITE + len(U_VAN)) + FCEXEC]
    run("build_thunderstrike -- Thunderstrike 0x21: registration and auto-combat (AoWEPACK)",
        hooks, blobs, SLOT, interior)
    if "--apply" in sys.argv:
        sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
        import ranged_stats
        got = ranged_stats.stats(P.TARGET).get(ABIL_ID)
        want = {"atk": ATK, "dam": DAM, "shots": SHOTS, "band": BAND}
        assert got and all(got[k] == v for k, v in want.items()), "ranged_stats reads %r" % got
        print("  ranged_stats reads %#x back: %d/%d, %d shot, band %d" % (
            ABIL_ID, got["atk"], got["dam"], got["shots"], got["band"]))


if __name__ == "__main__":
    main()
