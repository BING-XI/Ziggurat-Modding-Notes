#!/usr/bin/env python
r"""
build_sand_storm.py -- the AoWEPACK half of Sand Storm (id 137), the Earth/Air dual tier-1 battle
spell.  AoWTCPCK half (manual combat): build_sand_storm_tc.py.  The haze: build_sand_storm_haze.py.
Data: build_sand_storm_pfs.py.  Owner's design 2026-11-19 (05-spells-added.md, "Earth/Air: Sand
Storm -- agreed design").

THE STORM  For the rest of the battle every missile on the battlefield, both sides, has a 40%
  chance to deviate, and Swarm fails outright 15% of the time.  The state is one byte per battle in
  a block this script and build_sand_storm_tc.py add to the battle object:
    TFastCombat (auto-combat, this module) and TTacticalCombat (manual, AoWTCPCK) both had
    instance size 0x50 (TCombat's 0x4C plus a field of their own); both grow to 0x60, and
    NewInstance zero-fills the new bytes, so the block starts clear in every battle and dies with
    it.  Neither class has a subclass, and no code in any module tests their size (scanned).
      +0x50 byte  the storm blows (1)
      +0x51 byte  auto-combat only: the cast being executed is Swarm's that failed (2), or one of
                  the five missile spells (1); set and cleared around the spell's
                  fcExecuteCombatCommand by D below
      +0x52..+0x5F  build_sand_storm_tc.py's (the saved aim, the haze's start frame)
  Every reader first tests the object's instance size ([VMT-0x1C] >= 0x60), so it reads nothing
  past a battle object that was not grown.
MISSILES  the unit attacks the manual-combat path code treats as missiles: AoWTC.AbilTypes kinds
  1, 2 and 3 (read live through the DATA pointer 0x004693DC) = Archery, Shoot Bolt, Throw Javelin,
  Poison Darts, Shoot Bane Javelin, Hurl Boulder, Hurl Stones, Fire Cannon, Fire Musket, Throw
  Explosive Flask, Hurl Flaming Skull, Poison Spit and the five bolts.  Asserted equal to the ids
  the two auto-combat missile factories register (build_extrashots.py's scan) minus Call Flames
  0x1F, Doom Gaze 0x37 and Thunderstrike 0x21 (AbilTypes kind 7, Call Flames' category; its own
  session, 2026-11-20); breaths and Flame Throwing are other classes.
  COUPLING: Thunderstrike's auto-combat hook sits at 0x5576EBCF, R_BACK: cave_ranged's normal path
  jumps onto it after the push, its lost path (kinds 1-3 only) to 0x5576EBEF past it.  The spells: Solar Flare
  100, Triple Fireball 117, Ice Shards 119, Stoning 122, Flaming Arrow 123.

SAND STORM  a TDeathRay instance (a plain TCombatSpell, Mist's recipe), registered at 0x557FA770
  (RegisterCombatSpells' last direct `call RegisterSpell`, TVaporize's, replayed first).  Mana 20,
  research 80, upkeep 0, sphere 7 (dual), tier 1, caster family 1 (Evoker); TCombatSpell.Create
  makes it combat-only, so build_combatspell_nomana.py charges casting points.  Spell fields ATK
  10, DMG 10, physical (0x80), 1 shot, range 0xFF, no extras, side 2: they feed only the AIs' value
  of a unit.  Its RUN-TIME VMT copy (VMT-0x40..+0x9C) replaces:
    +0x80 / +0x84 / +0x98  the damage values (manual AI, auto-combat): 0 for a unit without a
          missile attack, and 0 for every unit once the storm blows; else TCombatSpell's own.
          The manual AI (build_sand_storm_tc.py sends 137 to Sacred Wrath's case) sums enemies
          minus its own side, so it casts when the enemy relies more on missiles.
    +0x90 fcPrefetchCombatCommands  auto-combat queues it only when the enemy side holds more
          live units with a missile attack than the caster's (Taint the Flame's rule).
    +0x94 fcExecuteCombatCommand    the storm byte := 1, then High Prayer's mana carrier: a
          TMultiTargetCombatSpellCA with no targets, spell 137, the caster's id and
          THero.CastingMana, executed and freed (its Execute charges the cost; the viewer plays
          the spell's sound).
AUTO-COMBAT SHOTS  R 0x5576EBCA  TRangedAttackAbility.fcExecuteCombatCommand's shot-loop head
  `mov eax,[esp+4] / push eax` (5 B; build_extrashots.py's cave jumps here for an extra shot) ->
  jmp cave_ranged: while the storm blows, a missile shot draws RandInt(100); under 40 it is lost:
  no combat action, on to the countdown at 0x5576EBEF (build_extrashots.py's hook, which may still
  grant its extra shot).  Auto-combat has no hexes, so a deviated shot hits nobody.
AUTO-COMBAT SPELLS  D 0x5576DEE1  TSpellCastingAbility.fcExecuteCombatCommand's `mov ecx,ebx /
  mov edx,esi / mov ebx,[eax]` (6 B, before the spell's +0x94) -> jmp cave_disp: while the storm
  blows, Swarm (115) draws RandInt(100) and under 15 sets the mode 2; the five missile spells set
  mode 1.  The spell's +0x94 runs, then the mode is cleared.
  C 0x557F7317  TCombatSpell.CreateCA's tail `mov eax,esi / pop edi / pop esi / pop ebx` (5 B; the
  target of its hero-flag `je`) -> jmp cave_cca: in mode 2 every action becomes a miss; in mode 1
  each draws RandInt(100) and under 40 becomes a miss.  A miss is the state Generate leaves
  when no damage gets through: [CA+0x10] damage 0, [CA+0x13] the no-effects word (0x55729C94's).
  The action still executes, so the hero-flag one still charges the cost, and replays show a miss.
  Spells with a VMT copy calling 0x557F72C0 (build_wotw.py, build_cracks_call.py) never get a mode.
THE LOG  ss_log, entry pinned at 0x558E3000 (a jmp), called by build_sand_storm_tc.py through the
  rebase delta of AoWTCPCK's AoWHSMap import cell: EAX = @rec, rec +0 kind (1 blown onto a unit,
  2 blown off and lost, 3 Swarm scattered) +4 shooter / caster +8 the unit aimed at (0 = none) +0xC
  the unit hit (kind 1) +0x10 spell id (-1 = an ability).
      Archer's shot at Orc is blown off course onto Goblin  (Sand Storm)
      Wizard's Flaming Arrow at Orc is blown off course and lost  (Sand Storm)
      Wizard's Swarm is scattered by the Sand Storm
  build_combatlog_lib.py's cl_live / cl_name / cl_emit: live manual battles only.

RNG: P2 COMBAT RAW in R, D and C: auto-resolve code after TCombat.Execute's re-anchor.  The draws
are gated on replicated state only -- the battle's storm byte, the ability or spell id, the mode
D set from them -- so every peer draws the same number of times; with no Sand Storm cast nothing
is drawn and the battle's stream is vanilla's.  D's and C's draws happen in the real resolution
only (fcExecuteCombatCommand is not replayed; the viewer replays the stored actions).
Slot 0x558E3000-0x558E37FF, exclusive.  PIC.  Surgical --undo.  The registration runs at package
init: proved only by launching the exe.

    python build_scripts/build_sand_storm.py            dry run + state
    python build_scripts/build_sand_storm.py --apply
    python build_scripts/build_sand_storm.py --undo
    python build_scripts/build_sand_storm.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run
from piccave import pic, ansistr

SPELL_ID, SPELL_NAME = 137, "Sand Storm"
MANA, RESEARCH, SPHERE, TIER, FAMILY = 20, 80, 7, 1, 1
ATK, DMG, TYPES, SHOTS, RANGE, EXTRAS, SIDE = 10, 10, 0x0080, 1, 0xFF, 0, 2
DEVIATE, SWARM_FAIL = 40, 15                  # percent
SWARM = 115
MISSILE_SPELLS = (100, 117, 119, 122, 123)    # Solar Flare, Triple Fireball, Ice Shards, Stoning, Flaming Arrow
NOT_MISSILES = {0x1F, 0x37, 0x21}             # Call Flames, Doom Gaze, Thunderstrike: factory-made, not missiles
SLOT = (0x558E3000, 0x558E3800)
LOG_ENTRY = SLOT[0]

# battle object block
SIZE_OLD, SIZE_NEW = 0x50, 0x60
STORM, MODE = 0x50, 0x51
FASTCOMBAT_VMT = 0x5571D7BC

REGISTER_SPELL, LSTRASG, GETMEM, RANDINT = 0x55779B40, 0x55701150, 0x55701008, 0x55701080
DEATHRAY_CELL, DEATHRAY_CREATE, DEATHRAY_VMT = 0x557F46A0, 0x557F82B0, 0x557F46E0
ORIG_VAL, ORIG_VALEX, ORIG_FCPRE, ORIG_FCVAL = 0x557F7268, 0x557F7324, 0x557F76BC, 0x557F7464
GETOBJECTS, GETSIDE, EXEC_CA, CASTINGMANA = 0x55726DBC, 0x55726660, 0x55727224, 0x557894EC
MTCA_VMT, MTCA_CREATE = 0x557F3EAC, 0x557F6EB0
NOEFFECT_CELL = 0x55729C94                    # TDamageCA.Generate's "no effects" word
VMT_NEG, VMT_SLOTS = 0x40, 0x9C

H_REG = 0x557FA770
R_SITE, R_VAN, R_BACK, R_LOST = 0x5576EBCA, bytes.fromhex("8b44240450"), 0x5576EBCF, 0x5576EBEF
D_SITE, D_VAN, D_OUT = 0x5576DEE1, bytes.fromhex("8bcb8bd68b18"), 0x5576DEED
C_SITE, C_VAN = 0x557F7317, bytes.fromhex("8bc65f5e5b")

# combat log (build_combatlog_lib.py's contract; build_combatlog_siege.py's idioms)
CL = {"cl_emit": 0x5589AC00, "cl_name": 0x5589AC10, "cl_live": 0x5589AC20}
LSTRLASG, LSTRCAT, LSTRARRCLR = 0x55701158, 0x55701188, 0x55701148
AOWHSSET, SPELLCTRL_OFF, GETSPELL, SPELL_NAME_OFF = 0x558FA044, 0x84, 0x55779AC8, 0x08
LIT = [("SHOT", "'s shot"), ("POSS", "'s "), ("AT", " at "),
       ("ONTO", " is blown off course onto "), ("LOST", " is blown off course and lost"),
       ("TAG", "  (Sand Storm)"), ("SCAT", " is scattered by the Sand Storm")]

# AoWTCPCK, read for the missile set
TCPCK = os.path.join(P.GAME, "AoWTCPCK.dpl")
ABILTYPES_PTR = 0x004693DC
A = {}


def u32(d, va):
    return struct.unpack_from("<I", d, P.va2off(d, va))[0]


def tc_off(t, va):
    """File offset of an AoWTCPCK VA (preferred base 0x00400000)."""
    rva = va - 0x00400000
    for vsize, vaddr, rsize, raw in P.sections(t)[1]:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raw + (rva - vaddr)
    sys.exit("ABORT: AoWTCPCK VA %08X is in no section" % va)


_MISSILES = []


def missile_ids():
    """AbilTypes kinds 1-3 in the live AoWTCPCK, checked against the auto-combat factory scan."""
    if _MISSILES:
        return _MISSILES
    t = open(TCPCK, "rb").read()
    table = struct.unpack_from("<I", t, tc_off(t, ABILTYPES_PTR))[0]
    o = tc_off(t, table)
    ids = sorted(i for i in range(256) if t[o + i] in (1, 2, 3))
    sys.path.insert(0, HERE)
    import importlib
    es = importlib.import_module("build_extrashots")
    want = sorted((set(es.missiles()) | set(es.NOT_MISSILES)) - NOT_MISSILES)
    if ids != want:
        sys.exit("ABORT: AbilTypes kinds 1-3 %s differ from the factory missiles %s"
                 % ([hex(x) for x in ids], [hex(x) for x in want]))
    _MISSILES.extend(ids)
    return ids


def bitset(ids):
    b = bytearray(32)
    for x in ids:
        b[x // 8] |= 1 << (x % 8)
    return bytes(b)


def lstr(s):
    b = ansistr(s)
    return b + b"\0" * (-len(b) % 4)


def c_stub(va):
    return jmp_to(va, A["log"], 5) + b"\xCC" * 3


def c_block(va):
    """eax = combat object -> eax = its battle object when that carries the Sand Storm block, else 0.
    Clobbers ecx."""
    return asm(f"""
        test eax, eax
        je   b_no
        mov  eax, dword ptr [eax + 8]
        test eax, eax
        je   b_no
        mov  ecx, dword ptr [eax]
        cmp  dword ptr [ecx - 0x1c], {SIZE_NEW:#x}
        jb   b_no
        ret
    b_no:
        xor  eax, eax
        ret
    """, va)


def c_blowing(va):
    """eax = combat object -> eax 1 while the storm blows in its battle.  Clobbers ecx."""
    return asm(f"""
        call {A['block']:#x}
        test eax, eax
        je   w_out
        movzx eax, byte ptr [eax + {STORM:#x}]
    w_out:
        ret
    """, va)


def c_isid(va):
    """eax = ability id -> eax 1 when it is a missile attack.  Clobbers ecx."""
    src = """
        cmp  eax, 0xff
        ja   i_no
        {ANC}
        bt   dword ptr [ecx + {BITS}], eax
        jae  i_no
        mov  eax, 1
        ret
    i_no:
        xor  eax, eax
        ret
    """
    return pic(src, va, "ecx", {"BITS": ("TAIL", 0)}, bitset(missile_ids()))


def c_missile(va):
    """eax = combat object -> eax 1 when it holds a missile attack (combat VMT +0xA8, item-aware)."""
    src = """
        push ebx
        push esi
        push edi
        mov  ebx, eax
        test ebx, ebx
        je   m_no
        {ANC}
        xor  edi, edi
    m_loop:
        movzx edx, byte ptr [esi + edi + {IDS}]
        test edx, edx
        je   m_no
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jne  m_yes
        inc  edi
        jmp  m_loop
    m_yes:
        mov  eax, 1
        jmp  m_out
    m_no:
        xor  eax, eax
    m_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    ids = bytes(missile_ids()) + b"\0"
    return pic(src, va, "esi", {"IDS": ("TAIL", 0)}, ids)


def c_qualifies(va):
    """eax = combat object -> eax 1 when it holds a missile attack and its battle has no storm yet."""
    return asm(f"""
        push ebx
        mov  ebx, eax
        call {A['blowing']:#x}
        test eax, eax
        jne  q_no
        mov  eax, ebx
        call {A['missile']:#x}
        pop  ebx
        ret
    q_no:
        xor  eax, eax
        pop  ebx
        ret
    """, va)


def c_val(va):
    """+0x80 GetCombatDamageValue(eax spell, edx, ecx target)."""
    return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, ecx
        call {A['qualifies']:#x}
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
    """A DV-record method (out pointer [esp+out_at] at entry): zeroed for a non-qualifier."""
    return asm(f"""
        push eax
        push edx
        push ecx
        mov  eax, ecx
        call {A['qualifies']:#x}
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
    """eax = TCombatSide -> eax = its live, enabled objects that qualify."""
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
        call {A['qualifies']:#x}
        test eax, eax
        je   n_loop
        inc  edi
        jmp  n_loop
    n_done:
        mov  eax, edi
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def c_fcpre(va):
    """+0x90 (eax spell, edx TFastCombatCommandList: +4 caster, +0xC enemy side, +0x10 TFastCombat)."""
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
    """+0x94 (eax spell, edx the caster, ecx command) -> al 1.  The storm, then the cost."""
    src = f"""
        push ebx
        push esi
        push edi
        mov  esi, edx
        mov  edi, eax
        mov  eax, esi
        call {A['block']:#x}
        test eax, eax
        je   x_cost
        mov  byte ptr [eax + {STORM:#x}], 1
    x_cost:
        {{ANC}}
        lea  eax, [ebx + {{MTCA}}]
        xor  ecx, ecx
        mov  dl, 1
        call {MTCA_CREATE:#x}
        mov  ebx, eax
        mov  dword ptr [ebx + 0x1c], {SPELL_ID}
        mov  al, byte ptr [esi + 0xc]
        mov  byte ptr [ebx + 0xc], al
        mov  eax, dword ptr [esi + 0x4c]
        mov  edx, edi
        call {CASTINGMANA:#x}
        mov  dword ptr [ebx + 0x14], eax
        mov  edx, ebx
        mov  eax, dword ptr [esi + 8]
        call {EXEC_CA:#x}
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        mov  al, 1
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"MTCA": MTCA_VMT})


def c_ranged(va):
    """R: ebx shooter, ebp target, edi shots left, [esp] the ability, [esp+4] the cover argument."""
    return asm(f"""
        mov  eax, ebx
        call {A['blowing']:#x}
        test eax, eax
        je   r_go
        mov  eax, dword ptr [esp]
        mov  eax, dword ptr [eax + 0xc]
        call {A['isid']:#x}
        test eax, eax
        je   r_go
        mov  eax, 100
        call {RANDINT:#x}
        cmp  eax, {DEVIATE}
        jae  r_go
        jmp  {R_LOST:#x}
    r_go:
        mov  eax, dword ptr [esp + 4]
        push eax
        jmp  {R_BACK:#x}
    """, va)


def c_disp(va):
    """D: eax the spell, ebx the command, esi the caster; replaces the call and the epilogue."""
    miss = "\n".join(f"        cmp  edx, {s}\n        je   d_m1" for s in MISSILE_SPELLS)
    return asm(f"""
        push edi
        mov  edi, eax
        mov  eax, esi
        call {A['block']:#x}
        test eax, eax
        je   d_call
        cmp  byte ptr [eax + {STORM:#x}], 0
        je   d_call
        mov  edx, dword ptr [edi + 0x10]
        cmp  edx, {SWARM}
        jne  d_spells
        push eax
        mov  eax, 100
        call {RANDINT:#x}
        mov  edx, eax
        pop  eax
        cmp  edx, {SWARM_FAIL}
        jae  d_call
        mov  byte ptr [eax + {MODE:#x}], 2
        jmp  d_call
    d_spells:
{miss}
        jmp  d_call
    d_m1:
        mov  byte ptr [eax + {MODE:#x}], 1
    d_call:
        mov  eax, edi
        pop  edi
        mov  ecx, ebx
        mov  edx, esi
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x94]
        push eax
        mov  eax, esi
        call {A['block']:#x}
        test eax, eax
        je   d_out
        mov  byte ptr [eax + {MODE:#x}], 0
    d_out:
        pop  eax
        jmp  {D_OUT:#x}
    """, va)


def c_cca(va, noeffect):
    """C: esi the new action, [ebp-4] the caster; replaces the epilogue."""
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        call {A['block']:#x}
        test eax, eax
        je   c_out
        movzx ecx, byte ptr [eax + {MODE:#x}]
        test ecx, ecx
        je   c_out
        cmp  ecx, 2
        je   c_miss
        mov  eax, 100
        call {RANDINT:#x}
        cmp  eax, {DEVIATE}
        jae  c_out
    c_miss:
        mov  byte ptr [esi + 0x10], 0
        mov  word ptr [esi + 0x13], {noeffect:#x}
    c_out:
        mov  eax, esi
        pop  edi
        pop  esi
        pop  ebx
        pop  ecx
        pop  ebp
        ret  4
    """, va)


def literals():
    data, lit = bytearray(), {}
    for k, s in LIT:
        lit[k] = len(data) + 8
        data += lstr(s)
    return bytes(data), lit


def c_log(va):
    """ss_log(eax = @rec).  build_combatlog_siege.py's ms_log, re-worded."""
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
        jmp  g_kind
    g_shot:
        {cat('SHOT')}
    g_kind:
        cmp  dword ptr [esi], 3
        jne  g_at
        {cat('SCAT')}
        jmp  g_emit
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
    g_emit:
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
        mov  dword ptr [edi + 0x10], {SPELL_ID}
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
        mov  byte ptr [edi + 0x39], {RANGE:#x}
        mov  byte ptr [edi + 0x3a], {EXTRAS}
        mov  byte ptr [edi + 0x3b], {SIDE}
        mov  byte ptr [edi + 0x3c], 1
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
                                "NAME": ("TAIL", 8)}, ansistr(SPELL_NAME))


NOEFFECT = [None]
BUILDERS = [("stub", c_stub), ("block", c_block), ("blowing", c_blowing), ("isid", c_isid),
            ("missile", c_missile), ("qualifies", c_qualifies), ("val", c_val),
            ("valex", lambda va: c_zeroed(va, ORIG_VALEX, 4, 4)),
            ("fcval", lambda va: c_zeroed(va, ORIG_FCVAL, 4, 8)),
            ("count", c_count), ("fcpre", c_fcpre), ("fcexec", c_fcexec),
            ("ranged", c_ranged), ("disp", c_disp), ("cca", lambda va: c_cca(va, NOEFFECT[0])),
            ("log", c_log), ("reg", c_reg)]


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x400)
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
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    if u32(d, DEATHRAY_CELL) != DEATHRAY_VMT or u32(d, DEATHRAY_VMT - 0x20) - DEATHRAY_VMT != VMT_SLOTS:
        sys.exit("ABORT: TDeathRay's class cell or VMT size moved")
    if rb(H_REG - 2, 2) != b"\x8b\xc3" or rb(H_REG, 1) != b"\xE8":
        sys.exit("ABORT: %08X is not `mov eax,ebx / call`" % H_REG)
    if u32(d, MTCA_VMT - 0x1C) != 0x20:
        sys.exit("ABORT: TMultiTargetCombatSpellCA's VMT moved")
    if rb(D_SITE + 6, 6) != bytes.fromhex("ff9394000000") or rb(D_OUT, 3) != bytes.fromhex("5e5bc3"):
        sys.exit("ABORT: TSpellCastingAbility.fcExecuteCombatCommand is not the expected shape")
    if rb(C_SITE + 5, 5) != bytes.fromhex("595dc20400") or rb(C_SITE - 0x12, 2) != bytes.fromhex("7410"):
        sys.exit("ABORT: TCombatSpell.CreateCA's tail is not the expected shape")
    if rb(R_LOST, 1) not in (b"\xE9", b"\x4F"):
        sys.exit("ABORT: the shot-loop countdown at %08X is neither vanilla nor a hook" % R_LOST)
    word = struct.unpack_from("<H", d, P.va2off(d, NOEFFECT_CELL))[0]
    NOEFFECT[0] = word
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:                    # nobody else creates spell 137
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48) and d[i + 2] == 0x10 \
                    and struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))


def main():
    d = open(P.TARGET, "rb").read()
    checks(d)
    blobs = layout()
    rel = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
    size_at = FASTCOMBAT_VMT - 0x1C
    hooks = [
        (size_at, struct.pack("<I", SIZE_OLD), struct.pack("<I", SIZE_NEW)),
        (H_REG, rel(H_REG, REGISTER_SPELL), rel(H_REG, A["reg"])),
        (R_SITE, R_VAN, jmp_to(R_SITE, A["ranged"], len(R_VAN))),
        (D_SITE, D_VAN, jmp_to(D_SITE, A["disp"], len(D_VAN))),
        (C_SITE, C_VAN, jmp_to(C_SITE, A["cca"], len(C_VAN))),
    ]
    print("  missiles: %s" % " ".join("%#x" % x for x in missile_ids()))
    print("  no-effects word %#06x; layout: %s" % (NOEFFECT[0], ", ".join("%s %08X" % (n, v) for n, v in A.items())))
    run("build_sand_storm -- Sand Storm (AoWEPACK)", hooks, blobs, SLOT,
        [(R_SITE, R_SITE + len(R_VAN), 0x5576EB70, 0x5576EC10),
         (D_SITE, D_SITE + len(D_VAN), 0x5576DEC8, 0x5576DEF0),
         (C_SITE, C_SITE + len(C_VAN), 0x557F72C0, 0x557F7321)])


if __name__ == "__main__":
    main()
