#!/usr/bin/env python
r"""
build_thaumaturgy.py -- Thaumaturgy (ability 0xCD): a multi-level ability, levels I..VIII.  Each level
adds 1 to the attack of every special effect the holder inflicts.  AoWEPACK.dpl only (both combat
systems).  Owner's design 2026-11-01: "if Holy Strike normally has 10 attack to apply Vertigo,
with Thaumaturgy on the unit delivering the Holy Strike this would be increased to 11 at
Thaumaturgy 1, or 18 at Thaumaturgy 8."  Damage and to-hit are untouched.

HOW: A MOMENTARY RES PENALTY ON THE TARGET (the owner's idea, 2026-11-01)
    Every effect roll is HitRole(attack - RES of the target): clamp(50 + 5*diff, 10, 90) %.  Adding
    N to the attack is subtracting N from the RES that roll reads.  Every RES read ends in one of
    three getters, reached only through four VMT cells (no direct caller in any module):
        TUnit +0xCC 0x55710D78 -> TUnit.GetResistance 0x55782AE8
        THero +0xCC 0x557120B8, TLeader +0xCC 0x55712304 -> THero.GetResistance 0x5578850C
        TAdjustableUnit +0xCC 0x55712B20 -> TAdjustableUnit.GetResistance 0x55783864 (editor-
            customised units; 4 bytes, too short to hook in place)
    (TCombatUnit.GetResistance 0x557254A8 forwards to the strategic +0xCC.)  The cells point at
    wrappers that call the getter and subtract the PENDING byte, BSS 0x558FAED2, after the getter's
    own clamp: RES may go below 0, as Weakness's -4 already lets it.  PENDING is 0 except inside a
    window: a roll site where attacker and target are both known writes the attacker's level,
    makes the one RES read (or the one call) the roll needs, and writes 0 again.  The byte is not
    keyed to a unit: each window covers reads of its own target only (checked at every site
    below; the combat-log emitters and the Fearless helper 0x5582C000 read no RES).
    Level: combat object -> IsClass TCombatUnit (a TCombatWall's +0x4C is wall data), VMT +0xA8
    GetAbilityEnabled, then +0xB0 GetAbilityLevel (+0xB0 has no nil test of its own); strategic
    unit -> +0x148 then +0x144 (item-aware for heroes).  A source equal to its target gets 0.

WINDOWS (site -> routine; T = target, S = the attacker)
  the damage-effect funnel: Burning, Frozen, Stunned, Poisoned, Cursed, Vertigo (attack 10).  The
  rolls run in the target's TAbstractUnit.ExecuteDamageEffectsRole 0x55781BA4, which combat reaches
  only as combat VMT +0x118 from TDamageCA.Generate / GenerateEx -- the base of every strike,
  missile, breath, damaging spell, Turn Undead and Self Destruct action, manual and auto-resolve:
    0x55729C65 Generate    `call [ecx+0x118]` -> fx_ebp  (T = EAX, S = [ebp-4])
    0x55729CE1 GenerateEx  `call [ecx+0x118]` -> fx_ebp
  strikes: TStrikeCA.Generate, S = EDI, T = ESI:
    0x55766908 Cause Fear (10)        0x55766942 Entangle Strike (14)    -> res_esi_edi
  touch attacks, the second roll (the ability's value, or the command trio's RES, vs RES):
    0x55768205 TTouchAbility.CombatTouchRole (the roll)        -> res_esp_edi (S = EDI, T = [esp])
    0x55768280 TTouchAbility.CombatTouchRoleProbability (AI)  -> res_edi_esi (S = ESI, T = EDI)
    0x55768181 TTouchAbility.TouchRoleProbability (AI, map)   -> sres_edi_esi (strategic units)
  spells with their own roll (spell byte +0x34, Terror 12), S = the caster:
    0x557F89C6 Slow        -> res_edi_ebp      0x557F8B85 Entangle -> res_esi_ebp
    0x557F9AFD TTerror.CreateCA's `call TTacticalCombatTerrorCA.Generate` -> terror_t (S = EDX)
    0x557F9C03 TTerror.fcExecuteCombatCommand's `call TFastCombatTerrorCA.Generate` -> terror_f
        (both Generates drop the caster before their RES reads; the window is the whole call,
        whose only RES reads are its targets')
  inside other features' caves (thaum_chain.py; each owner accepts the call and refuses --undo or
  a re-tune while it is in place):
    0x558B3237 Searing Aura, 0x558B4537 Rime Aura, 0x558B4D37 Smoky Haze  -> fx_esi (S = ESI)
    0x558BEC5B Static Shield's stun (S = ESI, the shielded unit)           -> fx_esi
    0x558B53E0 Stone Gaze (8)                     -> res_ebx_esi
    0x55842084 Mind Decay (build_minddecay_oos.py) -> res_ebx_ebp
    0x558BD0E1 Curse of Lethe / Asleep             -> res_esi_ebp
    0x558D0891 Eldritch Strike (10, build_eldritch.py) -> res_ebx_esi (2026-11-02)
    0x558DD0B1 Thousand Threads (10, build_threads.py) -> res_esi_ebp (2026-11-16)
    0x558AE56B Dread Aura (8/6/4, build_dreadaura.py) -> res_ebx_esi (2026-12-13)
    0x558AE9B7 Horror Shriek (15, build_horrorshriek.py) -> res_ebx_esi (2026-12-13)
  Not covered, by nature: storms, Holy/Evil Woods and poison plants (no attacking unit).

REGISTRATION (package init -- prove by launching the exe)
    0x557BCBE3  `call RegisterAbility` (Haste's) -> cave_reg: replay, TMultiLevelAbility.Create, id
    0xCD, mask 0x03FF, cap LEVELS, Put(level, COST), a run-time copy of TMultiLevelAbility's VMT
    whose +0x10C GetLevelName -> cave_lname ("Thaumaturgy I".."VIII").  Record:
    build_thaumaturgy_pfs.py (key 215).  LADDERs 0xCE.  Magic column.  Hero Offers (owner
    2026-11-01): 25 % for Elves, Dark Elves, High Men and Undead, 10 % for every other race.
    8 levels at 6 points (owner 2026-11-01): about Marksmanship's strength, far more with an
    effect such as Cold Strike's.
    cave_reg is pinned at 0x558CF3B0 (the registration hook calls it), so a re-tune of the level
    names rewrites the caves in place.

RNG  none drawn or moved; only the RES the existing rolls read changes.  Multiplayer stays in step.
COMBAT LOG  the effect, strike and touch lines print the RES the roll used, which is RES - N, as
    they already print RES - 4 for Weakness.

Slot 0x558CF000-0x558CF7FF, exclusive; entries 0x558CF000..0x558CF020 pinned (thaum_chain.ENTRY).
BSS 0x558FAED2 (PENDING).  PIC.  Surgical --undo (undo before re-applying any owner in
thaum_chain.SITES; an owner whose cave is absent is skipped, and re-applying this script after it
adds the window).

    python build_scripts/build_thaumaturgy.py            dry run + state
    python build_scripts/build_thaumaturgy.py --apply
    python build_scripts/build_thaumaturgy.py --undo
    python build_scripts/build_thaumaturgy.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr
import thaum_chain as TC

THAUM, NAME = 0xCD, "Thaumaturgy"
MASK, LEVELS, COST = 0x03FF, 8, 6
ROMAN = "I II III IV V VI VII VIII".split()
assert len(ROMAN) == LEVELS

SLOT = (0x558CF000, 0x558CF800)
ROUT0 = 0x558CF040
PENDING = 0x558FAED2
R_SITE = 0x557BCBE3
REGISTER, ML_CREATE, GETMEM, PUT_FN = 0x55750238, 0x55765168, 0x55701008, 0x55702EB4
LSTRASG, LSTRCAT3, ISCLASS = 0x55701150, 0x55701190, 0x557010C0
VMT_TCU, VMT_ML = 0x55715A94, 0x5571DFD0
CELL_ML = VMT_ML - 0x40
VMT_NEG, ML_SLOTS, SLOT_LNAME = 0x40, 0x110, 0x10C
TERROR_T, TERROR_F = 0x557F9998, 0x557F97E0
GETTERS = {   # VMT cell: (getter, wrapper)
    0x55710D78: (0x55782AE8, "w_unit"),
    0x557120B8: (0x5578850C, "w_hero"),
    0x55712304: (0x5578850C, "w_hero"),
    0x55712B20: (0x55783864, "w_adj"),
}
VMT_CLASS = {0x55710D78: (0x55710CAC, b"TUnit"), 0x557120B8: (0x55711FEC, b"THero"),
             0x55712304: (0x55712238, b"TLeader"), 0x55712B20: (0x55712A54, b"TAdjustableUnit")}

# vanilla sites: va -> (vanilla bytes, routine, function lo, hi)
V_SITES = {
    0x55729C65: (bytes.fromhex("ff9118010000"), "fx_ebp", 0x55729C20, 0x55729C98),
    0x55729CE1: (bytes.fromhex("ff9118010000"), "fx_ebp", 0x55729C98, 0x55729D14),
    0x55766908: (bytes.fromhex("8bc68b10ff5274"), "res_esi_edi", 0x557668B4, 0x55766970),
    0x55766942: (bytes.fromhex("8bc68b10ff5274"), "res_esi_edi", 0x557668B4, 0x55766970),
    0x55768205: (bytes.fromhex("8b04248b10ff5274"), "res_esp_edi", 0x557681B7, 0x55768232),
    0x55768280: (bytes.fromhex("8bc78b10ff5274"), "res_edi_esi", 0x55768234, 0x557682AC),
    0x55768181: (bytes.fromhex("8bc78b10ff92cc000000"), "sres_edi_esi", 0x55768130, 0x557681B0),
    0x557F89C6: (bytes.fromhex("8bc78b10ff5274"), "res_edi_ebp", 0x557F8974, 0x557F89E8),
    0x557F8B85: (bytes.fromhex("8bc68b10ff5274"), "res_esi_ebp", 0x557F8B20, 0x557F8BA4),
    0x557F9AFD: (bytes.fromhex("e896feffff"), "terror_t", 0x557F9AD8, 0x557F9B1F),
    0x557F9C03: (bytes.fromhex("e8d8fbffff"), "terror_f", 0x557F9BED, 0x557F9C21),
}
# where each window's premise lives: va -> the vanilla bytes the routine relies on
PREMISES = [
    (0x55729C27, bytes.fromhex("8bf18955fc"), "Generate: ESI = target, [ebp-4] = source"),
    (0x55729C9F, bytes.fromhex("8bf18955fc"), "GenerateEx: ESI = target, [ebp-4] = source"),
    (0x557668BA, bytes.fromhex("8bf18bfa"), "TStrikeCA.Generate: ESI = target, EDI = attacker"),
    (0x557681B7, bytes.fromhex("8bfa8bf0"), "CombatTouchRole: EDI = attacker"),
    (0x55768238, bytes.fromhex("8bf98bf2"), "CombatTouchRoleProbability: EDI = T, ESI = S"),
    (0x55768134, bytes.fromhex("8bf98bf2"), "TouchRoleProbability: EDI = T, ESI = S"),
    (0x557F897B, bytes.fromhex("8bf98955fc"), "TSlow.CreateCA: EDI = target, [ebp-4] = caster"),
    (0x557F8B27, bytes.fromhex("8bf18955fc"), "TEntangle.CreateCA: ESI = T, [ebp-4] = caster"),
    (0x557F9AF9, bytes.fromhex("8bd78bc3"), "TTerror.CreateCA: EDX = caster"),
    (0x557F9BFF, bytes.fromhex("8bd68bc3"), "fcExecuteCombatCommand: EDX = caster"),
]
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
pad = lambda b, n: b + b"\x90" * (n - len(b))


# ---------------------------------------------------------------- routines
def b_set_p(va, A):
    return pic(f"""
        push edx
        {{ANC}}
        mov  byte ptr [edx + {{PEND}}], al
        pop  edx
        ret
    """, va, "edx", {"PEND": PENDING})


def b_clr(va, A):
    return asm(f"""
        push eax
        xor  eax, eax
        call {A['set_p']:#x}
        pop  eax
        ret
    """, va)


def b_sub_p(va, A):
    return pic(f"""
        push edx
        {{ANC}}
        sub  al, byte ptr [edx + {{PEND}}]
        pop  edx
        ret
    """, va, "edx", {"PEND": PENDING})


def b_lvl_c(va, A):
    """EAX = source combat object, EDX = its target (or 0) -> EAX = level; EBX/ESI/EDI/EBP kept."""
    return pic(f"""
        test eax, eax
        je   c_none
        cmp  eax, edx
        je   c_none
        push ebx
        push esi
        mov  ebx, eax
        {{ANC}}
        lea  edx, [esi + {{TCU}}]
        call {ISCLASS:#x}
        test al, al
        je   c_zero
        mov  eax, ebx
        mov  edx, {THAUM:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        je   c_zero
        mov  eax, ebx
        mov  edx, {THAUM:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xb0]
        movzx eax, al
        jmp  c_out
    c_zero:
        xor  eax, eax
    c_out:
        pop  esi
        pop  ebx
        ret
    c_none:
        xor  eax, eax
        ret
    """, va, "esi", {"TCU": VMT_TCU})


def b_lvl_s(va, A):
    """EAX = strategic unit -> EAX = level; EBX/ESI/EDI/EBP kept."""
    return asm(f"""
        test eax, eax
        je   s_none
        push ebx
        mov  ebx, eax
        mov  edx, {THAUM:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        je   s_zero
        mov  eax, ebx
        mov  edx, {THAUM:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x144]
        movzx eax, al
        pop  ebx
        ret
    s_zero:
        xor  eax, eax
        pop  ebx
        ret
    s_none:
        xor  eax, eax
        ret
    """, va)


def fx(src):
    def b(va, A):
        return asm(f"""
            push eax
            push edx
            push ecx
            mov  edx, eax
            mov  eax, {src}
            call {A['lvl_c']:#x}
            call {A['set_p']:#x}
            pop  ecx
            pop  edx
            pop  eax
            call dword ptr [ecx + 0x118]
            jmp  {A['clr']:#x}
        """, va)
    return b


def res(tgt, src):
    """Replaces `mov eax,<tgt> / mov edx,[eax] / call [edx+0x74]`; tgt/src as seen in the cave."""
    def b(va, A):
        return asm(f"""
            mov  eax, {src}
            mov  edx, {tgt}
            call {A['lvl_c']:#x}
            call {A['set_p']:#x}
            mov  eax, {tgt}
            mov  edx, dword ptr [eax]
            call dword ptr [edx + 0x74]
            jmp  {A['clr']:#x}
        """, va)
    return b


def b_sres(va, A):
    return asm(f"""
        mov  eax, esi
        call {A['lvl_s']:#x}
        call {A['set_p']:#x}
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xcc]
        jmp  {A['clr']:#x}
    """, va)


def terror(orig, has_target):
    def b(va, A):
        return asm(f"""
            push eax
            push edx
            push ecx
            mov  eax, edx
            {'mov  edx, ecx' if has_target else 'xor  edx, edx'}
            call {A['lvl_c']:#x}
            call {A['set_p']:#x}
            pop  ecx
            pop  edx
            pop  eax
            call {orig:#x}
            jmp  {A['clr']:#x}
        """, va)
    return b


def wrap(getter):
    def b(va, A):
        return asm(f"""
            call {getter:#x}
            jmp  {A['sub_p']:#x}
        """, va)
    return b


def lname_tail():
    t = ansistr(NAME)
    t += b"\0" * (32 - len(t))
    for r in ROMAN:
        s = ansistr(" " + r)
        assert len(s) <= 16
        t += s + b"\0" * (16 - len(s))
    return t


def b_lname(va, A):
    src = f"""
        push ebx
        push esi
        mov  esi, ecx
        mov  ebx, edx
        {{ANC}}
        lea  edx, [eax + {{NAME}}]
        test ebx, ebx
        je   l_plain
        cmp  ebx, {LEVELS}
        ja   l_plain
        shl  ebx, 4
        lea  ecx, [eax + ebx + {{SUF}}]
        mov  eax, esi
        call {LSTRCAT3:#x}
        jmp  l_out
    l_plain:
        mov  eax, esi
        call {LSTRASG:#x}
    l_out:
        pop  esi
        pop  ebx
        ret
    """
    # suffix k (level k+1) has its characters at tail 32 + 16k + 8; level L * 16 lands there from 24
    return pic(src, va, "eax", {"NAME": ("TAIL", 8), "SUF": ("TAIL", 32 + 8 - 16)}, lname_tail())


def b_reg(va, A):
    src = f"""
        call {REGISTER:#x}
        push ebp
        mov  ebp, esp
        push esi
        push edi
        {{ANC}}
        push eax
        lea  eax, [eax + {{MLVMT}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ML_CREATE:#x}
        mov  esi, eax
        mov  dword ptr [esi + 0xc], {THAUM:#x}
        mov  word ptr [esi + 0x20], {MASK:#x}
        mov  dword ptr [esi + 0x28], {LEVELS}
        lea  eax, [esi + 8]
        mov  edx, dword ptr [ebp - 0xc]
        lea  edx, [edx + {{NAME}}]
        call {LSTRASG:#x}
        mov  edi, 1
    c_put:
        mov  eax, dword ptr [esi + 0x2c]
        mov  edx, edi
        mov  ecx, {COST}
        call {PUT_FN:#x}
        inc  edi
        cmp  edi, {LEVELS}
        jle  c_put
        mov  eax, {VMT_NEG + ML_SLOTS:#x}
        call {GETMEM:#x}
        mov  edi, eax
        push esi
        mov  esi, dword ptr [esi]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + ML_SLOTS) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        pop  esi
        lea  edx, [eax + {VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        mov  ecx, dword ptr [ebp - 0xc]
        lea  edi, [ecx + {{LNAME}}]
        mov  dword ptr [edx + {SLOT_LNAME:#x}], edi
        lea  edi, [ecx + {{MLCELL}}]
        mov  dword ptr [edx - 0x18], edi
        mov  dword ptr [esi], edx
        mov  edx, esi
        mov  eax, ebx
        call {REGISTER:#x}
        pop  eax
        pop  edi
        pop  esi
        pop  ebp
        ret
    """
    return pic(src, va, "eax", {"MLVMT": VMT_ML, "NAME": ("TAIL", 8), "LNAME": A["lname"],
                                "MLCELL": CELL_ML}, ansistr(NAME))


ROUTINES = [  # helpers first: everything after them calls backwards, so one pass lays it out
    ("set_p", b_set_p), ("clr", b_clr), ("sub_p", b_sub_p), ("lvl_c", b_lvl_c),
    ("lvl_s", b_lvl_s),
    ("fx_ebp", fx("dword ptr [ebp - 4]")), ("fx_esi", fx("esi")),
    ("res_esi_edi", res("esi", "edi")), ("res_esp_edi", res("dword ptr [esp + 4]", "edi")),
    ("res_edi_esi", res("edi", "esi")), ("res_edi_ebp", res("edi", "dword ptr [ebp - 4]")),
    ("res_esi_ebp", res("esi", "dword ptr [ebp - 4]")),
    ("res_ebx_ebp", res("ebx", "dword ptr [ebp - 4]")), ("res_ebx_esi", res("ebx", "esi")),
    ("sres_edi_esi", b_sres),
    ("terror_t", terror(TERROR_T, True)), ("terror_f", terror(TERROR_F, False)),
    ("w_unit", wrap(0x55782AE8)), ("w_hero", wrap(0x5578850C)), ("w_adj", wrap(0x55783864)),
    ("lname", b_lname), ("reg", b_reg),
]


PINNED = {"reg": 0x558CF3B0}     # the registration hook's target


def layout():
    A, caves, va = {}, [], ROUT0
    for name, fn in ROUTINES:
        if name in PINNED:
            assert va <= PINNED[name], "%s overruns the pinned %s" % (caves[-1][0], name)
            va = PINNED[name]
        blob = fn(va, A)
        A[name] = va
        caves.append(("cave_" + name, va, blob))
        va = (va + len(blob) + 0xF) & ~0xF
    for name, at in TC.ENTRY.items():
        caves.append(("entry_" + name, at, P.jmp_to(at, A[name], 5)))
    assert va <= SLOT[1], "the caves overrun the slot"
    return A, caves


A, CAVES = layout()


def hooks(d):
    """-> (hooks, interiors, notes).  A site inside another feature's cave whose owner is not
    applied (its bytes are neither the owner's nor ours) is left out, with a note."""
    rd = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    hk = [(R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, A["reg"]))]
    for cell, (getter, w) in GETTERS.items():
        hk.append((cell, struct.pack("<I", getter), struct.pack("<I", A[w])))
    inner, notes = [], []
    for va, (van, r, lo, hi) in V_SITES.items():
        hk.append((va, van, pad(call_to(va, A[r]), len(van))))
        inner.append((va, va + len(van), lo, hi))
    for va, (owner, orig, _e) in TC.SITES.items():
        cur = rd(va, len(orig))
        if cur not in (orig, TC.installed(va)):
            notes.append("  %08X skipped: %s is not applied there (%s)" % (va, owner, cur.hex(" ")))
            continue
        hk.append((va, orig, TC.installed(va)))
    return hk, inner, notes


def checks(d):
    rd = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    for vmt, cname in ((VMT_TCU, b"TCombatUnit"), (VMT_ML, b"TMultiLevelAbility")) + \
            tuple(VMT_CLASS.values()):
        cn = P.va2off(d, rd(vmt - 0x20))
        if rd(vmt - 0x40) != vmt or d[cn + 1:cn + 1 + d[cn]] != cname:
            sys.exit("ABORT: %s VMT not at %08X" % (cname.decode(), vmt))
    for cell, (vmt, _c) in VMT_CLASS.items():
        assert cell == vmt + 0xCC
    if rd(VMT_ML - 0x20) - VMT_ML != ML_SLOTS:
        sys.exit("ABORT: TMultiLevelAbility's VMT is not %#x bytes of slots" % ML_SLOTS)
    for va, want, what in PREMISES:
        if rb(va, len(want)) != want:
            sys.exit("ABORT: %s -- %08X is %s, not %s" % (what, va, rb(va, len(want)).hex(" "),
                                                         want.hex(" ")))
    # the id is ours alone
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        blob = d[ra:ra + rs]
        for pat in [b"\xb8" + struct.pack("<I", THAUM) + b"\xe8"] + \
                [bytes([0xC7, m, 0x0C]) + struct.pack("<I", THAUM) for m in (0x40, 0x41, 0x42, 0x43,
                                                                             0x45, 0x46, 0x47)]:
            k = blob.find(pat)
            while k >= 0:
                src = P.IMAGE_BASE + sva + k
                if not SLOT[0] <= src < SLOT[1]:
                    sys.exit("ABORT: %08X also registers or stores id %#x" % (src, THAUM))
                k = blob.find(pat, k + 1)
    # PENDING belongs to no other script
    for fn in os.listdir(HERE):
        if fn.endswith(".py") and fn not in ("build_thaumaturgy.py", "thaum_chain.py"):
            if "558FAED2" in open(os.path.join(HERE, fn), encoding="utf-8", errors="replace").read().upper():
                sys.exit("ABORT: %s also names 0x558FAED2" % fn)
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    if ability_names.names().get(THAUM) != NAME:
        sys.exit("ABORT: ability_names does not give %#x the name %s" % (THAUM, NAME))


def foreign_jumps(d, inner):
    """Every E8/E9 rel32 in the image (one pass) and every short jump inside each window's
    function that lands strictly inside a window."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    bad = []
    _e, secs = P.sections(d)
    spans = [(lo, hi) for lo, hi, _f, _g in inner]
    for vs, sva, rs, ra in secs:
        n = min(vs or rs, rs)
        k = d.find(b"\xE8", ra, ra + n)
        for op in (b"\xE8", b"\xE9"):
            k = d.find(op, ra, ra + n - 5)
            while k >= 0:
                src = P.IMAGE_BASE + sva + (k - ra)
                t = src + 5 + struct.unpack_from("<i", d, k + 1)[0]
                if any(lo < t < hi for lo, hi in spans):
                    bad.append(src)
                k = d.find(op, k + 1, ra + n - 5)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for lo, hi, flo, fhi in inner:
        o = P.va2off(d, flo)
        for ins in md.disasm(bytes(d[o:o + fhi - flo]), flo):
            if lo <= ins.address < hi or not (ins.mnemonic.startswith("j") or ins.mnemonic == "call"):
                continue
            try:
                t = int(ins.op_str, 16)
            except ValueError:
                continue
            if lo < t < hi:
                bad.append(ins.address)
    return sorted(set(bad))


def go(argv):
    d = open(P.TARGET, "rb").read()
    checks(d)
    hk, inner, notes = hooks(d)
    for n in notes:
        print(n)
    # the windows inside other caves: no jump from the rest of their cave into the replaced run
    owners = {0x558B3237: (0x558B3100, 0x558B3400), 0x558B4537: (0x558B4400, 0x558B4800),
              0x558B4D37: (0x558B4C00, 0x558B5000), 0x558BEC5B: (0x558BEC00, 0x558BF000),
              0x558B53E0: (0x558B5190, 0x558B5800), 0x55842084: (0x55842000, 0x55843000),
              0x558BD0E1: (0x558BD090, 0x558BD800),
              0x558D0891: (0x558D0840, 0x558D0900),
              0x558DD0B1: (0x558DD060, 0x558DD0E0),
              0x558AE56B: (0x558AE400, 0x558AE5AC),
              0x558AE9B7: (0x558AE980, 0x558AE9E9)}   # (the routine's entry, the owner's slot end;
    # build_eldritch.py's, build_dreadaura.py's and build_horrorshriek.py's: the end of the routine
    # (cave_gen), since what follows in the slot is other routines)
    inner += [(va, va + len(TC.SITES[va][1])) + owners[va] for va, _v, _n in hk if va in TC.SITES]
    bad = foreign_jumps(d, inner)
    if bad:
        sys.exit("ABORT: jumps into a window: %s" % ", ".join("%08X" % v for v in bad))
    print("  jumps into a window (whole image, rel32 + short): none")
    run("build_thaumaturgy", hk, CAVES, SLOT, [], argv, reloc_ok=tuple(GETTERS))


if __name__ == "__main__":
    print("  layout:", ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    print("  ends %08X of %08X" % (max(va + len(b) for _n, va, b in CAVES), SLOT[1]))
    argv = sys.argv[1:]
    if "--apply" in argv or "--undo" in argv:
        go(argv)
        print("\n" + "=" * 60)
        argv = [a for a in argv if a not in ("--apply", "--undo")]
    go(argv)
