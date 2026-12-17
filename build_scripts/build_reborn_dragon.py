#!/usr/bin/env python
r"""
build_reborn_dragon.py -- Reborn Dragon, a Cosmos IV spell a hero casts on itself, once: the hero
moves onto its Reborn Dragon chassis (build_reborn_chassis.py) and is offered its skill points
again.  AoWEPACK.dpl.  Owner's design 2026-11-03: Cosmos, tier 4, 500 mana, research 300.

THE SPELL (id 98) -- a TFireAura INSTANCE, no new class (05-spells-added.md, "The recipe")
    Built at package init by TFireAura.Create (classref cell 0x557E613C), then name "Reborn Dragon"
    (LStrAsg of a literal), id 98, mana 500, research 300, upkeep 0, sphere 0 (Cosmos), tier 4, and
    flags [+0x0C] := 1.  Fire Aura's own flags are 3; bit 0x02 is what TUnitSpell.CanActivateCombat
    tests, and TSpell.CanActivateCombat is only "a battle is on" (map+0x120), so without the poke
    the spell would be castable in battle as Fire Aura's combat action.  SpellTypes[98] in AoWTCPCK
    is 0 as well: world map only.  Spells.pfs record 108
    (build_reborn_dragon_pfs.py) carries the numbers, the description and the icon, and wins once a
    set is loaded.  Id 98 is the second-last free strategic id (79-99); build_dual_sphere.py's
    cave_catchup covers 79-99, so games that already hold Cosmos IV are granted it.
    Registered at 0x557E8DDE, Liquid Form's `call RegisterSpell` in RegisterUnitSpells -- the last
    one still direct (Healing Water's, Bless's, Cosmetic Surgery's and Dark Gift's are taken) --
    replayed first.

FIVE TFireAura VMT CELLS (VMT 0x557E617C) -> caves that act for id 98 and tail-jump otherwise, so
Fire Aura itself is unchanged.  The cells keep their .reloc entries (the new values are in-image).
    +0x68 CanActivate      refuse unless the caster is a THero (exactly: not TLeader, not a unit)
                           on a chassis with a Reborn clone; "Only a hero who has not been reborn
                           can cast this spell."  THero.CanCastSpell asks it before channelling
                           starts, so a leader is refused before spending anything.
    +0x6C Activate         NO TARGETING.  TSpell.Activate (vanilla's first step), the CanActivate
                           check again, then a one-unit TUnitUserList holding the caster and the
                           spell's own CastSpell (+0xA8) -- the call TUnitSpellCaster.Cast makes
                           when the player presses Cast in the unit window.  No map click, no
                           window.  A channelled cast reaches here from the "spell ready" event.
    +0x9C ValidTargetUnit  the target is the caster and the caster is eligible
    +0xB4 ExecuteSpell     THE SWAP (below); runs in TUnitSpellTE.Process on every peer
    +0x5C AIPrefetchCastSpellActions  nothing: the AI never casts it

THE SWAP (ExecuteSpell; EBX = the hero; refuses, spending nothing, if target != caster, the hero is
not eligible, or the clone chassis is missing from the loaded set)
    1. max HP and MV before (VMT +0xD0 / +0xD4, i.e. through Void Sickness's wrappers)
    2. RemoveAbility(Walking 0x00)          -- the clone has none; everything else stays
    3. [hero+0x44] := the clone's id; THero.LinkToResource   (race, sprite and base stats
       now come from the clone; the hero's +0x68 race byte, which alignment reads, is untouched)
    4. [hero+0x3C] := the clone's portrait ([chassis+0x30], 398)
    5. THero.Loaded: UpdateDefaultAbilities adds the clone's abilities (Flying, Witchfire,
       Monster), and the six stat setters re-apply the bought deltas against the new chassis --
       a delta over a cap (chassis + bought <= 40, HP 100) is cut and its points come back unspent
    6. current HP and MV move by the change in their maxima (damage taken stays the same), kept
       in 1..max and 0..max
    7. THE LEVEL-UP: cave_levelup builds ValidateHeroUpgrade's own frame (push ebx esi edi ebp
       ecx; GetLocation into [esp]), lowers the level cache [hero+0x4C] to level - 1, and jumps
       to 0x55787F23 -- the function's branch for a hero at maximum level, which skips the
       per-turn XP grant.  From there the live tail raises THeroUpgradeEventLog exactly as a
       level-up does (build_heroskill_keep.py's C_LVL and build_levelup_eventloc.py's
       distribution included), restores the cache, and returns to us.  Works at level 30.
Then TUnitSpellTE.Process charges the mana once (TSpell.CastingDone) and calls THero.Changed.

THE TABLE (source chassis id -> clone id) is baked into cave_elig's tail from
build_reborn_chassis.plan(); ids 0-11 map to 57-68, 18-29 to 69-80, 54 to 81, 55 to 82, everything
else below 57 (the gaps, leaders 36-47, the template 56) to 0xFF, and ids from 57 up fail the bound.
⚠ [hero+0x44] is a chassis ID, not a list position: THeroResourceList is sparse, indexed by record
id with nil gaps.  Measured live 2026-11-03 (AoWz.exe at the main menu): 83 entries for 65 records,
entry 38 the Lizard leader, entries 63/64 the Dwarf/High Men clones.  (Every HERORES record's grid
slot, tag 3, equals its id, so the measurement cannot tell id from slot; the clones keep slot = id.)
Re-run this script after build_reborn_chassis.py --apply: the dry run reports MIXED when the table
moved, and --apply rewrites the caves in place.

RNG none (no draw).  Slot 0x558D2000-0x558D27FF, exclusive, entries pinned (ENTRY) so a re-tune
rewrites the caves in place.  PIC.  Surgical --undo.

Proved live 2026-11-03 (AoWz.exe at the main menu, read through ReadProcessMemory): package init
runs, spell 98 is registered with record 108's numbers and flags 1, the five cells point here, Fire
Aura (spell 40) keeps flags 3 and the same VMT, and the chassis list holds the clones at 57-82.

Couplings:
  * build_combatlog_actions.py (and build_combatlog_replays.py) read through cave_exec's head
    `cmp dword [eax+0x10],98 / jne L`, L exactly `jmp 0x557E7C10`, and list spell 98 in
    UNITSPELL_BYSPELL.  Keep that head shape; after changing the spell id or undoing this script,
    update that list and re-apply both (their dry runs abort on an unknown shape).
  * cave_levelup jumps into THero.ValidateHeroUpgrade at 0x55787F23 and relies on its frame
    (prologue 0x55787D54 `push ebx/esi/edi/ebp/ecx`, epilogue 0x55787FC3 `pop edx/ebp/edi/esi/ebx`).
    checks() verifies both; a feature that hooks 0x55787F23..0x55787F2F must keep 0x55787F23 an
    instruction boundary.
  * Undo this script before build_reborn_chassis.py --undo.

Unproven: whether the level-up window opens at once mid-turn or waits in the event log; whether
the world-map army figure redraws as the Reborn Dragon at once.

    python build_scripts/build_reborn_dragon.py            dry run + state
    python build_scripts/build_reborn_dragon.py --apply
    python build_scripts/build_reborn_dragon.py --undo
    python build_scripts/build_reborn_dragon.py --dis
"""
import importlib.util, os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

spec = importlib.util.spec_from_file_location("_rc", os.path.join(HERE, "build_reborn_chassis.py"))
RC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RC)

SPELL_ID, SPELL_NAME = 98, "Reborn Dragon"
MSG = "Only a hero who has not been reborn can cast this spell."
MANA, RESEARCH = 500, 300
FLAGS = 1                       # [spell+0x0C]: Cosmetic Surgery's value, no combat bit 0x02

SLOT = (0x558D2000, 0x558D2800)
REGISTER_SPELL, R_SPELL = 0x55779B40, 0x557E8DDE
LSTRASG, LSTRCLR, TOBJECT_FREE = 0x55701150, 0x55701140, 0x557010B8
NOTIFYNODE_CREATE, UUL_CELL = 0x55703234, 0x55710FAC     # Engine.TEChangeNotifyNode.Create; TUnitUserList
FA_CREATE, FA_CELL, FA_VMT = 0x557E7AE0, 0x557E613C, 0x557E617C
FA_VTU, FA_EXEC = 0x557E7C80, 0x557E7C10
TSPELL_CANACT, TSPELL_ACTIVATE = 0x557792D0, 0x55779354
UNITSPELL_ACTIVATE, UNITSPELL_AIPRE = 0x5577B228, 0x5577B550
THERO_VMT, HSSET = 0x55711FEC, 0x558FA044
GETHERORES, REMOVEABILITY, LINKTORES, HERO_LOADED = 0x5578A0FC, 0x5574F5EC, 0x55787984, 0x5578799C
GETLOCATION, GETLEVEL = 0x5577ED94, 0x55787740
VHU, VHU_TAIL, VHU_EXIT = 0x55787D54, 0x55787F23, 0x55787FC3
import spelltypes                                          # AoWTC.SpellTypes, AoWTCPCK.dpl
CELLS = {"aipre": (0x5C, UNITSPELL_AIPRE), "can": (0x68, TSPELL_CANACT), "act": (0x6C, UNITSPELL_ACTIVATE),
         "vtu": (0x9C, FA_VTU), "exec": (0xB4, FA_EXEC)}


def table():
    """Indexed by chassis id, which is what [hero+0x44] holds (see the docstring)."""
    rows, pos = RC.plan()
    missing = [c for _p, _s, c in rows if c not in pos]
    if missing:
        sys.exit("ABORT: HERORES.PFS lacks the clones %s -- run build_reborn_chassis.py --apply first" % missing)
    t = bytearray(b"\xff" * (RC.TEMPLATE + 1))
    for _p, s, c in rows:
        assert s < RC.TEMPLATE and c < 0xFF
        t[s] = c
    return bytes(t)


TAB = table()


def build_elig(va):
    """EAX = a unit -> EAX = its clone's chassis id, or -1.  Clobbers ECX, EDX."""
    src = f"""
        test eax, eax
        je   el_no
        {{ANC}}
        lea  edx, [ecx + {{HVMT}}]
        cmp  dword ptr [eax], edx
        jne  el_no
        mov  edx, dword ptr [eax + 0x44]
        cmp  edx, {len(TAB)}
        jae  el_no
        movzx eax, byte ptr [ecx + edx + {{TAB}}]
        cmp  eax, 0xff
        je   el_no
        ret
    el_no:
        or   eax, -1
        ret
    """
    return pic(src, va, "ecx", {"HVMT": THERO_VMT, "TAB": ("TAIL", 0)}, TAB)


def build_can(va, elig):
    """CanActivate: EAX = spell, EDX = caster, ECX = @message -> AL."""
    src = f"""
        cmp  dword ptr [eax + 0x10], {SPELL_ID}
        jne  c_orig
        push ebx
        push esi
        push edi
        mov  ebx, eax
        mov  esi, edx
        mov  edi, ecx
        mov  eax, esi
        call {elig:#x}
        test eax, eax
        js   c_refuse
        mov  ecx, edi
        mov  edx, esi
        mov  eax, ebx
        pop  edi
        pop  esi
        pop  ebx
    c_orig:
        jmp  {TSPELL_CANACT:#x}
    c_refuse:
        test edi, edi
        je   c_no
        {{ANC}}
        lea  edx, [edx + {{MSG}}]
        mov  eax, edi
        call {LSTRASG:#x}
    c_no:
        xor  eax, eax
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "edx", {"MSG": ("TAIL", 8)}, ansistr(MSG))


def build_vtu(va, elig):
    """ValidTargetUnit: EAX = spell, EDX = caster, ECX = target -> AL."""
    return asm(f"""
        cmp  dword ptr [eax + 0x10], {SPELL_ID}
        jne  v_orig
        cmp  ecx, edx
        jne  v_no
        mov  eax, ecx
        call {elig:#x}
        test eax, eax
        js   v_no
        mov  al, 1
        ret
    v_no:
        xor  eax, eax
        ret
    v_orig:
        jmp  {FA_VTU:#x}
    """, va)


def build_aipre(va):
    """AIPrefetchCastSpellActions (a procedure; TSpell's own is a bare ret)."""
    return asm(f"""
        cmp  dword ptr [eax + 0x10], {SPELL_ID}
        jne  a_orig
        ret
    a_orig:
        jmp  {UNITSPELL_AIPRE:#x}
    """, va)


def build_act(va):
    """Activate: EAX = spell, EDX = caster -> AL.  Casts on the caster with no targeting."""
    src = f"""
        cmp  dword ptr [eax + 0x10], {SPELL_ID}
        jne  t_orig
        push ebx
        push esi
        push edi
        mov  ebx, eax
        mov  esi, edx
        call {TSPELL_ACTIVATE:#x}
        push 0
        mov  ecx, esp
        mov  edx, esi
        mov  eax, ebx
        mov  edi, dword ptr [eax]
        call dword ptr [edi + 0x68]
        movzx edi, al
        mov  eax, esp
        call {LSTRCLR:#x}
        pop  eax
        test edi, edi
        je   t_no
        {{ANC}}
        mov  eax, dword ptr [ecx + {{UUL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {NOTIFYNODE_CREATE:#x}
        mov  edi, eax
        mov  edx, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xac]
        mov  ecx, edi
        mov  edx, esi
        mov  eax, ebx
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 0xa8]
        movzx esi, al
        mov  eax, edi
        call {TOBJECT_FREE:#x}
        mov  eax, esi
        jmp  t_out
    t_no:
        xor  eax, eax
    t_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    t_orig:
        jmp  {UNITSPELL_ACTIVATE:#x}
    """
    return pic(src, va, "ecx", {"UUL": UUL_CELL})


def build_levelup(va):
    """EAX = the hero.  ValidateHeroUpgrade's frame, cache := level - 1, then its tail."""
    return asm(f"""
        push ebx
        push esi
        push edi
        push ebp
        push ecx
        mov  ebp, eax
        lea  eax, [esp + 2]
        push eax
        lea  ecx, [esp + 5]
        lea  edx, [esp + 4]
        mov  eax, ebp
        call {GETLOCATION:#x}
        cmp  byte ptr [ebp + 0x24], 0
        je   l_out
        cmp  byte ptr [esp], 0xff
        je   l_out
        mov  eax, ebp
        call {GETLEVEL:#x}
        movsx esi, al
        cmp  esi, 1
        jl   l_out
        lea  eax, [esi - 1]
        mov  byte ptr [ebp + 0x4c], al
        jmp  {VHU_TAIL:#x}
    l_out:
        pop  ecx
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


def build_exec(va, elig, levelup):
    """ExecuteSpell: EAX = spell, EDX = caster, ECX = target, [esp+4] extra, [esp+8] mana -> AL; ret 8."""
    src = f"""
        cmp  dword ptr [eax + 0x10], {SPELL_ID}
        jne  x_orig
        push ebp
        push ebx
        push esi
        push edi
        mov  ebx, ecx
        cmp  ebx, edx
        jne  x_fail
        mov  eax, ebx
        call {elig:#x}
        test eax, eax
        js   x_fail
        mov  esi, eax
        {{ANC}}
        mov  eax, dword ptr [edi + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x64]
        mov  edx, esi
        call {GETHERORES:#x}
        test eax, eax
        je   x_fail
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xd0]
        movzx ebp, al
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xd4]
        movzx eax, al
        push eax
        mov  eax, ebx
        xor  edx, edx
        call {REMOVEABILITY:#x}
        mov  dword ptr [ebx + 0x44], esi
        mov  eax, ebx
        call {LINKTORES:#x}
        mov  eax, dword ptr [ebx + 0x40]
        mov  eax, dword ptr [eax + 0x30]
        mov  dword ptr [ebx + 0x3c], eax
        mov  eax, ebx
        call {HERO_LOADED:#x}
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xd0]
        movzx eax, al
        movzx edx, byte ptr [ebx + 0x7a]
        add  edx, eax
        sub  edx, ebp
        cmp  edx, eax
        jle  x_h1
        mov  edx, eax
    x_h1:
        cmp  edx, 1
        jge  x_h2
        mov  edx, 1
    x_h2:
        mov  byte ptr [ebx + 0x7a], dl
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xd4]
        movzx eax, al
        movzx edx, byte ptr [ebx + 0x79]
        add  edx, eax
        sub  edx, dword ptr [esp]
        cmp  edx, eax
        jle  x_m1
        mov  edx, eax
    x_m1:
        test edx, edx
        jge  x_m2
        xor  edx, edx
    x_m2:
        mov  byte ptr [ebx + 0x79], dl
        pop  eax
        mov  eax, ebx
        call {levelup:#x}
        mov  al, 1
        jmp  x_out
    x_fail:
        xor  eax, eax
    x_out:
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret  8
    x_orig:
        jmp  {FA_EXEC:#x}
    """
    return pic(src, va, "edi", {"HSSET": HSSET})


def build_reg(va):
    """Replays Liquid Form's RegisterSpell, then builds + registers spell 98 from TFireAura."""
    src = f"""
        call {REGISTER_SPELL:#x}
        {{ANC}}
        push ecx
        mov  eax, dword ptr [ecx + {{CELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {FA_CREATE:#x}
        pop  ecx
        push eax
        lea  edx, [ecx + {{NAME}}]
        add  eax, 8
        call {LSTRASG:#x}
        pop  eax
        mov  dword ptr [eax + 0x10], {SPELL_ID}
        mov  dword ptr [eax + 0x14], {MANA}
        mov  dword ptr [eax + 0x18], {RESEARCH}
        mov  dword ptr [eax + 0x1c], 0
        mov  byte ptr [eax + 0x20], 0
        mov  byte ptr [eax + 0x21], 4
        mov  byte ptr [eax + 0xc], {FLAGS}
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        ret
    """
    return pic(src, va, "ecx", {"CELL": FA_CELL, "NAME": ("TAIL", 8)}, ansistr(SPELL_NAME))


# Pinned entries: the hooks point at these, so a re-tune (a longer table, a new message) rewrites
# the caves in place without moving an entry.  Each cave must end before the next entry.
ENTRY = {"elig": 0x558D2000, "can": 0x558D2100, "vtu": 0x558D2200, "aipre": 0x558D2240,
         "act": 0x558D2280, "levelup": 0x558D2340, "exec": 0x558D2400, "reg": 0x558D2600}


def layout():
    caves, at = [], dict(ENTRY)
    builders = {"elig": lambda va: build_elig(va), "can": lambda va: build_can(va, at["elig"]),
                "vtu": lambda va: build_vtu(va, at["elig"]), "aipre": build_aipre, "act": build_act,
                "levelup": build_levelup, "exec": lambda va: build_exec(va, at["elig"], at["levelup"]),
                "reg": build_reg}
    order = sorted(ENTRY, key=ENTRY.get)
    for k, n in enumerate(order):
        b = builders[n](ENTRY[n])
        limit = ENTRY[order[k + 1]] if k + 1 < len(order) else SLOT[1]
        assert ENTRY[n] + len(b) <= limit, "cave_%s (%d B) overruns %08X" % (n, len(b), limit)
        caves.append(("cave_" + n, ENTRY[n], b))
    return at, caves


def checks():
    d = open(P.TARGET, "rb").read()
    rb = lambda va, n: d[P.va2off(d, va):P.va2off(d, va) + n]
    rd = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    for va, want, what in (
            (0x557E8DDA, bytes.fromhex("8bd08bc3"), "`mov edx,eax / mov eax,ebx` before the registration site"),
            (0x557E8DD5, b"\xe8" + struct.pack("<i", 0x557E8000 - 0x557E8DDA), "TLiquidForm.Create before the site"),
            (VHU, bytes.fromhex("53565755518be8"), "ValidateHeroUpgrade's prologue (push ebx/esi/edi/ebp/ecx)"),
            (VHU_TAIL, bytes.fromhex("33c08a454c3bf0"), "ValidateHeroUpgrade's max-level branch at 55787F23"),
            (VHU_EXIT, bytes.fromhex("5a5d5f5e5bc3"), "ValidateHeroUpgrade's epilogue")):
        if rb(va, len(want)) != want:
            sys.exit("ABORT: %s is not at %08X" % (what, va))
    for cell, vmt in ((FA_CELL, FA_VMT), (THERO_VMT - 0x40, THERO_VMT), (UUL_CELL, UUL_CELL + 0x40)):
        if rd(cell) != vmt:
            sys.exit("ABORT: %08X does not hold the VMT %08X" % (cell, vmt))
    t = open(os.path.join(P.GAME, "AoWTCPCK.dpl"), "rb").read()
    tb = 0x00400000
    SPELLTYPES = spelltypes.table_va(t)                    # the live table (build_spelltypes_relocate.py)
    e = struct.unpack_from("<I", t, 0x3C)[0]
    nsec, opt = struct.unpack_from("<H", t, e + 6)[0], struct.unpack_from("<H", t, e + 20)[0]
    for k in range(nsec):
        vs, vaddr, rs, raw = struct.unpack_from("<IIII", t, e + 24 + opt + 40 * k + 8)
        if vaddr <= SPELLTYPES + SPELL_ID - tb < vaddr + rs:
            st = t[raw + SPELLTYPES + SPELL_ID - tb - vaddr]
            if st:
                sys.exit("ABORT: SpellTypes[%d] is %d -- the spell would be combat-castable" % (SPELL_ID, st))
            break
    else:
        sys.exit("ABORT: SpellTypes[%d] not found in AoWTCPCK.dpl" % SPELL_ID)
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:                # no other code stores spell id 98 into a spell
        for i in range(ra, ra + rs - 7):
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48) and d[i + 2] == 0x10 \
                    and struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                src = P.IMAGE_BASE + sva + (i - ra)
                if not SLOT[0] <= src < SLOT[1]:
                    sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import pfs
    try:
        keys = {rid for rid, _b in pfs.load("spells.pfs")[0]}
    except (OSError, ValueError):
        keys = None
    print("  spell id %d: Spells.pfs record %d %s" % (SPELL_ID, SPELL_ID + 10,
          "unread" if keys is None else "present" if SPELL_ID + 10 in keys else "ABSENT"))
    print("  table: %s" % " ".join("%d>%d" % (p, c) for p, c in enumerate(TAB) if c != 0xFF))


AT, CAVES = layout()
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
HOOKS = [(R_SPELL, call_to(R_SPELL, REGISTER_SPELL), call_to(R_SPELL, AT["reg"]))]
HOOKS += [(FA_VMT + off, struct.pack("<I", orig), struct.pack("<I", AT[n])) for n, (off, orig) in CELLS.items()]
INTERIOR = [(R_SPELL, R_SPELL + 5, 0x557E8C84, 0x557E8E42)]
RELOC_OK = [FA_VMT + off for off, _o in CELLS.values()]

if __name__ == "__main__":
    print("  layout:", ", ".join("%s %08X" % (n, v) for n, v in AT.items()))
    checks()
    run("build_reborn_dragon", HOOKS, CAVES, SLOT, INTERIOR, sys.argv[1:], reloc_ok=RELOC_OK)
