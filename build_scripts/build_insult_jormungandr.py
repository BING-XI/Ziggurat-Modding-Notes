#!/usr/bin/env python
r"""
build_insult_jormungandr.py -- Insult Jormungandr (spell 131), the Earth/Water dual tier-3 world-map
ritual.  AoWEPACK.dpl.  Data: build_insult_jormungandr_pfs.py (Spells.pfs record 141).  Icon 181:
build_dual_spell_icons.py.
Owner's design 2026-11-07 (05-spells-added.md, "Earth/Water: Insult Jormungandr -- agreed design"):
200 mana; cast once, no target; every water hex on every map level has a 1/20 chance of raising one
Sea Serpent, owned by no player (independent), on the engine's Raid order as it is; no cap; the AI
never casts it.

THE SPELL  a TCrusade INSTANCE (classref cell 0x557E9CBC, VMT 0x557E9CFC, Create 0x557ED148),
  registered after Crusade in RegisterGlobalSpells (H_REG 0x557ED80B, its last `call RegisterSpell`,
  replayed first).  Name "Insult Jormungandr", id 131, mana 200, research 240 (the single tier-4
  figure: it prices Wizard's Tower offers only), upkeep 0, sphere 7 (dual; build_dual_sphere.py's
  TABLE holds Earth+Water), tier 3.  TCrusade.Create's category 2 stays (a global spell: Spell Ward's
  refusal in TSpell.CanActivate applies, as to Crusade).  SpellTypes[131] stays 0.
  The cast is TCrusade's own: Activate (0x557ED664) posts a TSpellTE token event, so every peer runs
  ExecuteTE; no target.
  The AI never casts it: TCrusade inherits TSpell.AIPrefetchCastSpellActions (VMT +0x5C, 0x55779824),
  which is an empty `ret`, so no AI cast action is ever offered for a TCrusade instance (vanilla's AI
  never casts Crusade either).
EXECUTETE  TCrusade VMT +0x50 (0x557E9D4C, .reloc kept) -> E_EXEC.  EAX spell, EDX the event, ECX
  the caster, [esp+4] the event's pass; `ret 4`.  An id other than 131 goes on to TCrusade.ExecuteTE
  0x557ED340 with every register and the stack untouched.  Spell 131, pass 0:
  - the cast effect at the caster, TCrusade.ExecuteTE's own first steps (ValidateObservation,
    HXtoHP, AddEffect(1) at the hex's pixel position + 16);
  - THE WALK: for every map level L from 0 to the container's level-list count - 1 whose bit in the
    disabled mask [map+0x41C] is clear (build_maplevel4.py; a switched-off level is a placeholder),
    GetMapLevel, then every field row by row (y, then x, as build_blazing_moon.py walks): a field
    whose terrain byte [field+0x14] is Water (0) or underground Water (0x0A) and that is no bridge
    ([field+0x15] != 5, build_surtrs_chasm.py's test) draws TAoWHSMap.Random(20).  A 0 raises a
    serpent there, when the hex is free:
      no blocking object (field VMT +0x80 with 0x20217), TAoWMapField.GetPlayer = 0xFF (no army or
      owned structure), then -- the army built first -- TArmy.CanPlace.  A hex that fails is skipped:
      the draw is spent, nothing is placed.
  - SPAWN, TCrusade.PlaceParty's recipe with build_demon_curse.py's exact-hex placement: TArmyHS.Create,
    TArmy.SetPlayer(0), one TUnit with unit resource 219 (Sea Serpent, Unitres.pfs record 219),
    AddUnit, Release; CanPlace(x, y, L); PlaceEx(x, y, L, flags 0: that hex only) -- either refusing
    frees the army; then the army HS's VMT +0xE0 and TArmy.SetBehavior(0xFF, 6): CreateGroup(6) is
    TRaidAG (10-ai-and-structures.md, the kind table).  No ability is added (Crusade's 0x65 is not).
    Where the local player is watching the hex, Warp Party's sequence 0 (spell 0x22) flashes there,
    as PlaceParty flashes its parties.
  - the tail, TCrusade.ExecuteTE's own: TSpell.CastingDone(caster, mana [spell+0x14]) and the
    record's sound cue 0 on every peer; and a TTextEventLog MESSAGE through DistributeEventLog
    (every active player's logbook, no popup), as build_meteor_storm.py announces its cast.
  Returns 0 (done), as TCrusade.ExecuteTE does.

RAID, as the engine has it (read 2026-11-07; TRaidAG/TRaidAGC are byte-identical to vanilla): each
  independent turn TRaidAGC.ProcessStates state 0 runs a TAIGroupTargetFinder with scan type 1 and a
  100-point move budget from where the party stands.  Scan type 1 answers every army of another owner
  that is not concealed from it (TArmy.UpdateAITarget accepts scan type 1 without the attack-relation
  test) and every player's city.  TargetFoundEvent keeps a target only when TCombatPredictor gives
  outcome 3, 4 or 6 with efficiency > 0.  State 1 moves on the best target; with none left the group
  is Done for the turn and stays put; state 2 razes a structure it took (TAIGroupRazeControl mode 4).
  It never returns home.  A Raid party can be recruited as any independent can (TAbstractUnit.CanJoin
  refuses behaviours 2 and 3 only).

RNG: P1 SYNCED DRAW -- the host, TCrusade.ExecuteTE, is in rng_audit's SYNC list (its own spawn draws
  go through TAoWHSMap.Random 0x5577827C); E_EXEC replaces it for spell 131 and is a TSpellTE token
  event's body, so every peer runs the walk with the same draws in the same order.  Sites: the one
  Random(20) in r_exec (rng_audit --owners lists it under this script).

Slot 0x558D7000-0x558D7FFF, exclusive.  PIC (call/pop anchor).  Pinned entries (+0 reg, +5 exec).
Surgical --undo (nothing chains onto it).  The registration runs at package init: proved only by
launching the exe: launch-proved 2026-11-07 (AoWz.exe rebased, AoWzEd.exe), and spell 131 read
live from both (TCrusade VMT, ExecuteTE slot -> exec, mana 200, sphere 7, tier 3, family 4 from the
record).

Unproven without play: whether a serpent can attack a party on the shore (the engine's move rule,
the same for every order); the independent turn's length with many Raid groups each searching 100
points; the flash's look on water.

    python build_scripts/build_insult_jormungandr.py            dry run + state
    python build_scripts/build_insult_jormungandr.py --apply
    python build_scripts/build_insult_jormungandr.py --undo
    python build_scripts/build_insult_jormungandr.py --dis
    python build_scripts/build_insult_jormungandr.py --emulate  run the caves on stub objects (unicorn)
"""
import struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic, ansistr

SPELL_ID, NAME = 131, "Insult Jormungandr"
MESSAGE = "Jormungandr has been insulted!"
MANA, RESEARCH, SPHERE, TIER = 200, 240, 7, 3
SERPENT_RES = 219
CHANCE = 20                      # one in CHANCE per water hex
RAID = 6                         # CreateGroup kind 6 = TRaidAG
WATER, CAVE_WATER, BRIDGE = 0x00, 0x0A, 5
WARP_SPELL = 0x22                # Warp Party: PlaceParty's flash
SLOT = (0x558D7000, 0x558D8000)

# data (reached through the anchor)
AOWHSMAP, AOWHSSET = 0x558FA040, 0x558FA044
CRUSADE_CELL, CRUSADE_VMT = 0x557E9CBC, 0x557E9CFC
ARMYHS_CELL = 0x55713360         # [.] = TArmyHS
UNIT_CELL = 0x55710C6C           # [.] = TUnit
TEXTLOG_CELL, TEXTLOG_VMT = 0x557FC524, 0x557FC564
ANIM_CELL = 0x557FB0FC           # [.] = TImageSequenceAnimation

# code
REGISTER_SPELL, LSTRASG, OBJ_FREE = 0x55779B40, 0x55701150, 0x557010B8
CRUSADE_CREATE, CRUSADE_EXEC = 0x557ED148, 0x557ED340
GETLOCATION, VALIDATEOBS, HXTOHP, ADDEFFECT = 0x5577ED94, 0x55775D5C, 0x557026B4, 0x55779068
RANDOM, GETMAPLEVEL, LEVEL_GETFIELD, FIELD_GETPLAYER = 0x5577827C, 0x557020EC, 0x557020DC, 0x55771C98
ARMYHS_CREATE, SETPLAYER, AUNIT_CREATE = 0x557908BC, 0x5578D690, 0x5577EB28
GETUNITRES, SETUNITRES = 0x55785050, 0x55782BE4
CANPLACE, PLACEEX, SETBEHAVIOR = 0x5578DDC4, 0x55791F58, 0x5578C590
WATCHING, GETSPELL, IMGSEQ_GET = 0x55775B88, 0x55779AC8, 0x557028E4
ANIM_CREATE, ANIM_SETSEQ, PLACEHX = 0x557FBBF4, 0x557FBC8C, 0x557025F4
CASTINGDONE, SFX_PLAY = 0x557794BC, 0x55702CF4
LOG_CREATE, DISTRIBUTE = 0x557FD398, 0x557FE4B0
AIPREFETCH_EMPTY = 0x55779824

# hook sites
H_REG = 0x557ED80B               # RegisterGlobalSpells: the last `call RegisterSpell` (Crusade's)
S_EXEC = CRUSADE_VMT + 0x50      # TCrusade VMT +0x50 ExecuteTE
ENTRIES = ("reg", "exec")
ENTRY = {n: SLOT[0] + 5 * i for i, n in enumerate(ENTRIES)}
A = {}


def r_reg(va):
    """RegisterGlobalSpells' last `call RegisterSpell` (eax = ebx = the spell control, edx = Crusade):
    replayed, then spell 131."""
    src = f"""
        call {REGISTER_SPELL:#x}
        push esi
        push edi
        {{ANC}}
        mov  eax, dword ptr [esi + {{CRUSADE}}]
        xor  ecx, ecx
        mov  dl, 1
        call {CRUSADE_CREATE:#x}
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
        mov  edx, edi
        mov  eax, ebx
        call {REGISTER_SPELL:#x}
        pop  edi
        pop  esi
        ret
    """
    return pic(src, va, "esi", {"CRUSADE": CRUSADE_CELL, "NAME": ("TAIL", 8)}, ansistr(NAME))


def r_exec(va):
    """TCrusade VMT +0x50 ExecuteTE: eax spell, edx event, ecx caster, [esp+4] pass; ret 4.
    Frame: -4 spell, -8 caster, -0xC army HS / animation, -0x10 unit / sequence, -0x14/-0x18 pixel
    x/y, -0x19/-0x1A/-0x1B caster x/y/level (bytes), -0x20 level count, -0x24 level L, -0x28 the
    level, -0x2C the field.  ESI = x, EDI = y, EBX = anchor."""
    src = f"""
        cmp  dword ptr [eax + 0x10], {SPELL_ID}
        je   x_go
        jmp  {CRUSADE_EXEC:#x}
    x_go:
        push ebp
        mov  ebp, esp
        sub  esp, 0x30
        push ebx
        push esi
        push edi
        mov  dword ptr [ebp - 4], eax
        mov  dword ptr [ebp - 8], ecx
        cmp  dword ptr [ebp + 8], 0
        jne  x_out
        {{ANC}}
        lea  eax, [ebp - 0x1b]
        push eax
        lea  ecx, [ebp - 0x1a]
        lea  edx, [ebp - 0x19]
        mov  eax, dword ptr [ebp - 8]
        call {GETLOCATION:#x}
        mov  al, byte ptr [ebp - 0x1a]
        push eax
        mov  al, byte ptr [ebp - 0x1b]
        push eax
        push 0
        mov  eax, dword ptr [ebp - 8]
        mov  dl, byte ptr [eax + 0x24]
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  cl, byte ptr [ebp - 0x19]
        call {VALIDATEOBS:#x}
        lea  eax, [ebp - 0x18]
        push eax
        lea  ecx, [ebp - 0x14]
        movsx edx, byte ptr [ebp - 0x1a]
        movsx eax, byte ptr [ebp - 0x19]
        call {HXTOHP:#x}
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  dl, 1
        call {ADDEFFECT:#x}
        mov  edx, dword ptr [ebp - 0x14]
        add  edx, 0x10
        mov  dword ptr [eax + 0x14], edx
        mov  edx, dword ptr [ebp - 0x18]
        add  edx, 0x10
        mov  dword ptr [eax + 0x18], edx
        movsx edx, byte ptr [ebp - 0x1b]
        mov  dword ptr [eax + 0x1c], edx
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax + 0x10]
        mov  eax, dword ptr [eax + 8]
        mov  eax, dword ptr [eax + 8]
        mov  dword ptr [ebp - 0x20], eax
        mov  dword ptr [ebp - 0x24], 0
    w_level:
        mov  ecx, dword ptr [ebp - 0x24]
        cmp  ecx, dword ptr [ebp - 0x20]
        jge  w_done
        mov  eax, dword ptr [ebx + {{MAP}}]
        bt   dword ptr [eax + 0x41c], ecx
        jb   w_nextlevel
        mov  edx, ecx
        mov  eax, dword ptr [eax + 0x10]
        call {GETMAPLEVEL:#x}
        test eax, eax
        je   w_nextlevel
        mov  dword ptr [ebp - 0x28], eax
        xor  edi, edi
    w_row:
        mov  eax, dword ptr [ebp - 0x28]
        cmp  edi, dword ptr [eax + 0x10]
        jge  w_nextlevel
        xor  esi, esi
    w_col:
        mov  eax, dword ptr [ebp - 0x28]
        cmp  esi, dword ptr [eax + 0xc]
        jge  w_nextrow
        mov  edx, esi
        mov  ecx, edi
        call {LEVEL_GETFIELD:#x}
        test eax, eax
        je   w_nextcol
        mov  cl, byte ptr [eax + 0x14]
        cmp  cl, {WATER}
        je   w_water
        cmp  cl, {CAVE_WATER:#x}
        jne  w_nextcol
    w_water:
        cmp  byte ptr [eax + 0x15], {BRIDGE}
        je   w_nextcol
        mov  dword ptr [ebp - 0x2c], eax
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  edx, {CHANCE}
        call {RANDOM:#x}
        test eax, eax
        jne  w_nextcol
        mov  eax, dword ptr [ebp - 0x2c]
        mov  edx, 0x20217
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        jne  w_nextcol
        mov  eax, dword ptr [ebp - 0x2c]
        call {FIELD_GETPLAYER:#x}
        cmp  al, 0xff
        jne  w_nextcol
        call s_spawn
    w_nextcol:
        inc  esi
        jmp  w_col
    w_nextrow:
        inc  edi
        jmp  w_row
    w_nextlevel:
        inc  dword ptr [ebp - 0x24]
        jmp  w_level
    w_done:
        mov  eax, dword ptr [ebp - 4]
        mov  ecx, dword ptr [eax + 0x14]
        mov  edx, dword ptr [ebp - 8]
        call {CASTINGDONE:#x}
        mov  eax, dword ptr [ebx + {{TEXTLOG}}]
        xor  ecx, ecx
        mov  dl, 1
        call {LOG_CREATE:#x}
        mov  edi, eax
        lea  eax, [edi + 0x18]
        lea  edx, [ebx + {{MESSAGE}}]
        call {LSTRASG:#x}
        mov  eax, edi
        xor  edx, edx
        call {DISTRIBUTE:#x}
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x28]
        test eax, eax
        je   x_out
        xor  edx, edx
        call {SFX_PLAY:#x}
    x_out:
        xor  eax, eax
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret  4

    s_spawn:
        mov  eax, dword ptr [ebx + {{ARMYCELL}}]
        mov  dl, 1
        xor  ecx, ecx
        call {ARMYHS_CREATE:#x}
        mov  dword ptr [ebp - 0xc], eax
        mov  eax, dword ptr [eax + 0x1c]
        xor  edx, edx
        call {SETPLAYER:#x}
        mov  eax, dword ptr [ebx + {{UNITCELL}}]
        mov  dl, 1
        xor  ecx, ecx
        call {AUNIT_CREATE:#x}
        mov  dword ptr [ebp - 0x10], eax
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x5c]
        mov  edx, {SERPENT_RES}
        call {GETUNITRES:#x}
        mov  edx, eax
        mov  eax, dword ptr [ebp - 0x10]
        call {SETUNITRES:#x}
        mov  eax, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [eax + 0x1c]
        mov  edx, dword ptr [ebp - 0x10]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xac]
        mov  eax, dword ptr [ebp - 0x10]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        push dword ptr [ebp - 0x24]
        mov  edx, esi
        mov  ecx, edi
        mov  eax, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [eax + 0x1c]
        call {CANPLACE:#x}
        test al, al
        je   s_free
        push dword ptr [ebp - 0x24]
        push 0
        mov  edx, esi
        mov  ecx, edi
        mov  eax, dword ptr [ebp - 0xc]
        call {PLACEEX:#x}
        test al, al
        je   s_free
        mov  eax, dword ptr [ebp - 0xc]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0xe0]
        mov  cl, {RAID}
        mov  dl, 0xff
        mov  eax, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [eax + 0x1c]
        call {SETBEHAVIOR:#x}
        push dword ptr [ebp - 0x24]
        push 0
        mov  ecx, edi
        mov  edx, esi
        mov  eax, dword ptr [ebx + {{MAP}}]
        call {WATCHING:#x}
        test al, al
        je   s_ret
        mov  eax, dword ptr [ebx + {{HSSET}}]
        mov  eax, dword ptr [eax + 0x84]
        mov  edx, {WARP_SPELL:#x}
        call {GETSPELL:#x}
        test eax, eax
        je   s_ret
        mov  eax, dword ptr [eax + 0x2c]
        xor  edx, edx
        call {IMGSEQ_GET:#x}
        test eax, eax
        je   s_ret
        mov  dword ptr [ebp - 0x10], eax
        mov  eax, dword ptr [ebx + {{ANIMCELL}}]
        xor  ecx, ecx
        mov  dl, 1
        call {ANIM_CREATE:#x}
        mov  dword ptr [ebp - 0xc], eax
        mov  edx, dword ptr [ebp - 0x10]
        call {ANIM_SETSEQ:#x}
        mov  eax, dword ptr [ebp - 0xc]
        mov  byte ptr [eax + 0xb], 0x1c
        push edi
        push dword ptr [ebp - 0x24]
        mov  ecx, esi
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [ebx + {{MAP}}]
        call {PLACEHX:#x}
    s_ret:
        ret
    s_free:
        mov  eax, dword ptr [ebp - 0xc]
        call {OBJ_FREE:#x}
        ret
    """
    return pic(src, va, "ebx", {"MAP": AOWHSMAP, "HSSET": AOWHSSET, "ARMYCELL": ARMYHS_CELL,
                                "UNITCELL": UNIT_CELL, "TEXTLOG": TEXTLOG_CELL, "ANIMCELL": ANIM_CELL,
                                "MESSAGE": ("TAIL", 8)}, ansistr(MESSAGE))


BUILDERS = [("reg", r_reg), ("exec", r_exec)]


def layout():
    base = (SLOT[0] + 5 * len(ENTRIES) + 15) & ~15
    for n, _b in BUILDERS:
        A.setdefault(n, base)
    for _ in range(3):
        va, blobs = base, []
        for n, b in BUILDERS:
            A[n] = va
            blob = b(va)
            blobs.append(("r_" + n, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    jt = b"".join(b"\xE9" + struct.pack("<i", A[n] - (ENTRY[n] + 5)) for n in ENTRIES)
    return [("entries", SLOT[0], jt)] + blobs


def rel(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def hooks():
    pk = lambda v: struct.pack("<I", v)
    return [(H_REG, rel(H_REG, REGISTER_SPELL), rel(H_REG, ENTRY["reg"])),
            (S_EXEC, pk(CRUSADE_EXEC), pk(ENTRY["exec"]))]


def checks(d):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    name = lambda vmt: rb(u(vmt - 0x20) + 1, rb(u(vmt - 0x20), 1)[0])
    for cell, nm in ((CRUSADE_CELL, b"TCrusade"), (ARMYHS_CELL, b"TArmyHS"), (UNIT_CELL, b"TUnit"),
                     (TEXTLOG_CELL, b"TTextEventLog"), (ANIM_CELL, b"TImageSequenceAnimation")):
        if name(u(cell)) != nm:
            sys.exit("ABORT: %08X no longer holds %s" % (cell, nm.decode()))
    if u(CRUSADE_CELL) != CRUSADE_VMT or u(TEXTLOG_CELL) != TEXTLOG_VMT:
        sys.exit("ABORT: TCrusade / TTextEventLog VMT moved")
    if u(CRUSADE_VMT + 0x5C) != AIPREFETCH_EMPTY or rb(AIPREFETCH_EMPTY, 1) != b"\xC3":
        sys.exit("ABORT: TCrusade's AIPrefetchCastSpellActions is no longer TSpell's empty one (the AI could cast it)")
    if u(CRUSADE_VMT + 0x6C) != 0x557ED664:
        sys.exit("ABORT: TCrusade VMT +0x6C is no longer TCrusade.Activate")
    want = (bytes.fromhex("33c9b201a1") + struct.pack("<I", CRUSADE_CELL) + rel(H_REG - 9, CRUSADE_CREATE)
            + bytes.fromhex("8bd08bc3"))
    if rb(H_REG - 18, 18) != want:
        sys.exit("ABORT: %08X is not RegisterGlobalSpells' Crusade registration" % H_REG)
    if rb(CRUSADE_EXEC, 9) != bytes.fromhex("558bec83c4e4535657"):
        sys.exit("ABORT: TCrusade.ExecuteTE's prologue changed")
    _e, secs = P.sections(d)
    for _vs, sva, rs, ra in secs:             # nobody else creates spell 131
        for i in range(ra, ra + rs - 7):
            src = P.IMAGE_BASE + sva + (i - ra)
            if SLOT[0] <= src < SLOT[1]:
                continue
            if d[i] == 0xC7 and d[i + 1] in range(0x40, 0x48) and d[i + 2] == 0x10 \
                    and struct.unpack_from("<I", d, i + 3)[0] == SPELL_ID:
                sys.exit("ABORT: %08X also stores spell id %d" % (src, SPELL_ID))
    dual = d[P.va2off(d, 0x558B6000):P.va2off(d, 0x558B6000) + 0x100]
    if not any(struct.unpack_from("<HBB", dual, k) in ((SPELL_ID, 3, 6), (SPELL_ID, 6, 3)) for k in range(0, 0xFC, 4)):
        print("  NOTE: build_dual_sphere.py's TABLE does not list spell %d as Earth/Water yet" % SPELL_ID)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for n, va, blob in layout()[1:]:
        code = blob
        for lit in (ansistr(NAME), ansistr(MESSAGE)):
            if lit in code:
                code = code[:code.index(lit)]
        code = code.rstrip(b"\x90")
        ins = list(md.disasm(code, va))
        assert sum(i.size for i in ins) == len(code), "%s does not disassemble cleanly" % n
        for i in ins:
            if i.mnemonic == "push" and i.op_str.startswith("0x"):
                v = int(i.op_str, 16)
                assert v < 0x80 or v == 0xFFFFFFFF, "%08X: push %s (imm8 sign trap)" % (i.address, i.op_str)
            assert i.mnemonic != "call" or not i.op_str.startswith("0x") or \
                P.IMAGE_BASE <= int(i.op_str, 16) < 0x55990000 or SLOT[0] <= int(i.op_str, 16) < SLOT[1], \
                "%08X: call outside the image" % i.address
            assert not (i.mnemonic in ("mov", "lea", "push", "call", "jmp", "cmp") and "[0x55" in i.op_str), \
                "%08X: absolute data reference %s (not PIC)" % (i.address, i.op_str)


# ---- the emulation --------------------------------------------------------------------------------
def emulate():
    """r_reg and r_exec on stub objects (unicorn).  Stubbed: RegisterSpell, TCrusade.Create, LStrAsg,
    GetLocation, ValidateObservation, HXtoHP, AddEffect, GetMapLevel / GetField (a three-level map),
    TAoWHSMap.Random (a script), GetPlayer, the field's VMT +0x80, the army/unit constructors,
    GetUnitResource / SetUnitResource, CanPlace, PlaceEx, the HS VMT +0xE0, SetBehavior, Watching,
    GetSpell, the image-sequence calls, PlaceHX, CastingDone, the event log, SFX Play and Free."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
    d = bytearray(open(P.TARGET, "rb").read())
    blobs = layout()
    for _n, va, blob in blobs:
        o = P.va2off(d, va)
        d[o:o + len(blob)] = blob
    for va, _van, new in hooks():
        o = P.va2off(d, va)
        d[o:o + len(new)] = new
    ok = [True]

    def check(name, cond, detail=""):
        ok[0] = ok[0] and bool(cond)
        print("  %-70s %s%s" % (name, "PASS" if cond else "FAIL", ("  " + str(detail)) if detail else ""))

    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    _e, secs = P.sections(d)
    mu.mem_map(P.IMAGE_BASE, 0x2C0000)
    for vs, sva, rs, ra in secs:
        if rs:
            mu.mem_write(P.IMAGE_BASE + sva, bytes(d[ra:ra + rs]))
    HEAP, STACK, STOP = 0x10000000, 0x20000000, 0x30000000
    mu.mem_map(HEAP, 0x400000)
    mu.mem_map(STACK, 0x10000)
    mu.mem_map(STOP, 0x1000)
    mu.mem_write(STOP, b"\xC3" * 0x1000)
    w32 = lambda a, v: mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
    r32 = lambda a: struct.unpack("<I", bytes(mu.mem_read(a, 4)))[0]
    w8 = lambda a, v: mu.mem_write(a, bytes([v & 0xFF]))
    r8 = lambda a: bytes(mu.mem_read(a, 1))[0]
    R = lambda n: mu.reg_read(getattr(X, "UC_X86_REG_" + n.upper()))
    W = lambda n, v: mu.reg_write(getattr(X, "UC_X86_REG_" + n.upper()), v & 0xFFFFFFFF)
    sx8 = lambda v: (v & 0xFF) - 0x100 if v & 0x80 else v & 0xFF
    heap = [HEAP + 0x100]

    def alloc(n):
        a = heap[0]
        heap[0] += (n + 0x1F) & ~0xF
        mu.mem_write(a, bytes(n))
        return a

    stubs, log = {}, []
    nstub = [0]

    def stub(addr, fn=lambda: None):
        if addr is None:
            addr = STOP + 0x10 + 4 * nstub[0]
            nstub[0] += 1
        else:
            mu.mem_write(addr, b"\xC3")
        stubs[addr] = fn
        return addr

    def stack_arg(k):               # k-th dword above the return address
        return r32(R("esp") + 4 + 4 * k)

    def ret(v=None, pop=0):
        if v is not None:
            W("eax", v)
        if pop:                     # emulate `ret 4*pop`: move the return address up
            esp = R("esp")
            ra = r32(esp)
            w32(esp + 4 * pop, ra)
            W("esp", esp + 4 * pop)

    # ---- registration
    created = []

    def crusade_create():
        o = alloc(0x40)
        w32(o, CRUSADE_VMT)
        w32(o + 8, 0xC0DE)          # "Crusade", replaced by LStrAsg
        w32(o + 0x10, 75)
        w8(o + 0x20, 1)
        w8(o + 0x21, 4)
        w8(o + 0x22, 2)
        created.append((R("eax"), R("edx") & 0xFF, R("ecx"), o))
        ret(o)
    stub(CRUSADE_CREATE, crusade_create)
    stub(REGISTER_SPELL, lambda: log.append(("register", R("eax"), R("edx"))))
    stub(LSTRASG, lambda: (log.append(("lstrasg", R("eax"), R("edx"))), w32(R("eax"), R("edx"))))

    def call(va, regs, retaddr=STOP, push=()):
        esp = STACK + 0x8000 - 4 * (len(push) + 1)
        w32(esp, retaddr)
        for k, v in enumerate(push):
            w32(esp + 4 + 4 * k, v)
        W("esp", esp)
        for n, v in regs.items():
            W(n, v)
        seen = []

        def hook(uc, addr, size, _):
            if addr in stubs:
                seen.append(addr)
                stubs[addr]()
        h = mu.hook_add(UC_HOOK_CODE, hook)
        try:
            mu.emu_start(va, STOP, count=20000000)
        finally:
            mu.hook_del(h)
        return {n: R(n) for n in ("eax", "ebx", "esi", "edi", "ebp", "esp", "eip")}, seen

    CTRL = 0x5150
    w32(STACK + 0x100, 0)
    o, _ = call(ENTRY["reg"], {"eax": CTRL, "ebx": CTRL, "edx": 0xC5C5, "esi": 0x1111, "edi": 0x2222})
    regs = [e for e in log if e[0] == "register"]
    sp = created[0][3] if created else 0
    lit = r32(sp + 8) if sp else 0
    check("reg: Crusade registered first (eax = control, edx = Crusade)", regs[:1] == [("register", CTRL, 0xC5C5)])
    check("reg: TCrusade.Create(classref, dl=1, ecx=0)", created and created[0][:3] == (CRUSADE_VMT, 1, 0), created)
    check("reg: then our instance registered with the same control", regs[1:] == [("register", CTRL, sp)])
    check("reg: id 131, mana 200, research 240, upkeep 0, sphere 7, tier 3, category 2 kept",
          (r32(sp + 0x10), r32(sp + 0x14), r32(sp + 0x18), r32(sp + 0x1C), r8(sp + 0x20), r8(sp + 0x21),
           r8(sp + 0x22)) == (SPELL_ID, MANA, RESEARCH, 0, SPHERE, TIER, 2))
    check("reg: the name is the literal's characters (header + 8), refcount -1",
          bytes(mu.mem_read(lit, len(NAME) + 1)) == NAME.encode() + b"\0" and r32(lit - 8) == 0xFFFFFFFF
          and r32(lit - 4) == len(NAME))
    check("reg: esi/edi/ebx kept, stack balanced",
          o["esi"] == 0x1111 and o["edi"] == 0x2222 and o["ebx"] == CTRL and o["esp"] == STACK + 0x8000)

    # ---- the map: three levels; level 1 masked off
    MAP, HSSET = alloc(0x500), alloc(0x100)
    w32(AOWHSMAP, MAP)
    w32(AOWHSSET, HSSET)
    cont, lst = alloc(0x40), alloc(0x20)
    w32(MAP + 0x10, cont)
    w32(cont + 8, lst)
    w32(lst + 8, 3)
    w32(MAP + 0x41C, 1 << 1)
    field_vmt = alloc(0x200) + 0x40
    blocked = set()

    def fvmt80():
        log.append(("fvmt80", R("eax"), R("edx")))
        ret(1 if R("eax") in blocked else 0)
    w32(field_vmt + 0x80, stub(None, fvmt80))
    # (level, w, h, {(x, y): (terrain, overlay)})  default terrain 1 (Grass)
    LEVELS = {0: (4, 3, {(0, 0): (0, 0), (1, 0): (0, 5), (2, 0): (0x0A, 0), (3, 0): (2, 0),
                         (0, 1): (0, 0), (1, 1): (0, 0), (2, 1): (0, 0), (3, 2): (0, 0)}),
              1: (2, 2, {(0, 0): (0, 0), (1, 1): (0, 0)}),
              2: (3, 2, {(1, 0): (0x0A, 0), (2, 1): (0, 0), (0, 1): (6, 0)})}
    levels, fields, fields_by_addr = {}, {}, {}
    for L, (w, h, special) in LEVELS.items():
        lv = alloc(0x20)
        w32(lv + 0xC, w)
        w32(lv + 0x10, h)
        levels[L] = lv
        for y in range(h):
            for x in range(w):
                f = alloc(0x20)
                w32(f, field_vmt)
                t, ov = special.get((x, y), (1, 0))
                w8(f + 0x14, t)
                w8(f + 0x15, ov)
                fields[(L, x, y)] = f
                fields_by_addr[f] = (L, x, y)
    lv_by_addr = {v: k for k, v in levels.items()}

    def getmaplevel():
        log.append(("getmaplevel", R("eax"), R("edx")))
        ret(levels.get(R("edx"), 0) if R("eax") == cont else 0)
    stub(GETMAPLEVEL, getmaplevel)

    def getfield():
        L = lv_by_addr.get(R("eax"))
        x, y = R("edx"), R("ecx")
        log.append(("getfield", L, x, y))
        ret(fields.get((L, x, y), 0))
    stub(LEVEL_GETFIELD, getfield)
    owned = set()
    stub(FIELD_GETPLAYER, lambda: ret(0x02 if R("eax") in owned else 0xFFFFFF))
    rolls, script = [], []

    def random():
        n = R("edx")
        v = script.pop(0) % n if script else 1
        rolls.append((n, fields_by_addr.get(r32(R("ebp") - 0x2C))))
        W("ecx", 0xBADBAD)          # Random clobbers ECX
        ret(v)
    stub(RANDOM, random)

    # caster and the cast effect
    caster = alloc(0x40)
    w8(caster + 0x24, 3)

    def getloc():
        w8(R("edx"), 5)
        w8(R("ecx"), 6)
        w8(stack_arg(0), 0)
        log.append(("getlocation", R("eax")))
        ret(None, 1)
    stub(GETLOCATION, getloc)
    stub(VALIDATEOBS, lambda: (log.append(("validateobs", R("eax"), R("edx") & 0xFF, R("ecx") & 0xFF,
                                           stack_arg(0), stack_arg(1) & 0xFF, stack_arg(2) & 0xFF)), ret(None, 3)))

    def hxtohp():
        w32(R("ecx"), 100)
        w32(stack_arg(0), 200)
        log.append(("hxtohp", R("eax"), R("edx")))
        ret(None, 1)
    stub(HXTOHP, hxtohp)
    effect = alloc(0x40)
    stub(ADDEFFECT, lambda: (log.append(("addeffect", R("eax"), R("edx") & 0xFF)), ret(effect)))

    # armies and units
    hs_vmt = alloc(0x200) + 0x40
    army_vmt = alloc(0x200) + 0x40
    unit_vmt = alloc(0x100) + 0x40
    armies = []

    def armyhs_create():
        hs, army = alloc(0x40), alloc(0x40)
        w32(hs, hs_vmt)
        w32(hs + 0x1C, army)
        w32(army, army_vmt)
        armies.append({"hs": hs, "army": army, "cls": R("eax"), "dl": R("edx") & 0xFF, "units": [],
                       "player": None, "placed": None, "e0": 0, "behavior": None, "freed": False})
        ret(hs)
    stub(ARMYHS_CREATE, armyhs_create)
    by_army = lambda a: next(x for x in armies if x["army"] == a)
    by_hs = lambda a: next(x for x in armies if x["hs"] == a)
    stub(SETPLAYER, lambda: by_army(R("eax")).__setitem__("player", R("edx") & 0xFF))
    units = []

    def unit_create():
        un = alloc(0x60)
        w32(un, unit_vmt)
        units.append({"u": un, "cls": R("eax"), "res": None, "released": 0})
        ret(un)
    stub(AUNIT_CREATE, unit_create)
    UNITRES = alloc(0x10)
    w32(HSSET + 0x5C, UNITRES)
    stub(GETUNITRES, lambda: ret(0x7000000 + R("edx") if R("eax") == UNITRES else 0))
    stub(SETUNITRES, lambda: next(x for x in units if x["u"] == R("eax")).__setitem__("res", R("edx") - 0x7000000))
    w32(army_vmt + 0xAC, stub(None, lambda: by_army(R("eax"))["units"].append(R("edx"))))
    w32(unit_vmt + 0x2C, stub(None, lambda: next(x for x in units if x["u"] == R("eax")).__setitem__(
        "released", 1)))
    refuse_place, refuse_placeex = set(), set()

    def canplace():
        a = by_army(R("eax"))
        k = (sx8(stack_arg(0)), R("edx") & 0xFF, R("ecx") & 0xFF)
        log.append(("canplace", k))
        ret(0 if k in refuse_place else 1, 1)
    stub(CANPLACE, canplace)

    def placeex():
        a = by_hs(R("eax"))
        k = (sx8(stack_arg(1)), R("edx") & 0xFF, R("ecx") & 0xFF)
        flags = stack_arg(0) & 0xFF
        if k in refuse_placeex:
            ret(0, 2)
            return
        a["placed"] = (k, flags)
        ret(1, 2)
    stub(PLACEEX, placeex)
    w32(hs_vmt + 0xE0, stub(None, lambda: by_hs(R("eax")).__setitem__("e0", 1)))

    def setbehavior():
        a = by_army(R("eax"))
        a["behavior"] = (R("edx") & 0xFF, R("ecx") & 0xFF)
    stub(SETBEHAVIOR, setbehavior)

    def free():
        a = by_hs(R("eax"))
        a["freed"] = True
    stub(OBJ_FREE, free)
    watching = set()

    def watching_():
        k = (stack_arg(1) & 0xFF, R("edx") & 0xFF, R("ecx") & 0xFF)
        log.append(("watching", k, stack_arg(0)))
        ret(1 if k in watching else 0, 2)
    stub(WATCHING, watching_)
    CTL = alloc(0x10)
    w32(HSSET + 0x84, CTL)
    warp = alloc(0x40)
    w32(warp + 0x2C, 0xAAAA0000)
    stub(GETSPELL, lambda: ret(warp if (R("eax"), R("edx")) == (CTL, WARP_SPELL) else 0))
    SEQ = 0x5E000000
    stub(IMGSEQ_GET, lambda: ret(SEQ if (R("eax"), R("edx")) == (0xAAAA0000, 0) else 0))
    anims = []

    def anim_create():
        a = alloc(0x40)
        anims.append({"a": a, "cls": R("eax"), "seq": None})
        ret(a)
    stub(ANIM_CREATE, anim_create)
    stub(ANIM_SETSEQ, lambda: next(x for x in anims if x["a"] == R("eax")).__setitem__("seq", R("edx")))
    stub(PLACEHX, lambda: (log.append(("placehx", R("eax"), R("edx"), R("ecx"), stack_arg(0), stack_arg(1))),
                           ret(1, 2)))
    stub(CASTINGDONE, lambda: log.append(("castingdone", R("eax"), R("edx"), R("ecx"))))
    tlog = alloc(0x40)
    tlog_vmt = alloc(0x100) + 0x40
    w32(tlog, tlog_vmt)
    w32(tlog_vmt + 0x2C, stub(None, lambda: log.append(("logrelease", R("eax")))))
    stub(LOG_CREATE, lambda: (log.append(("logcreate", R("eax"), R("edx") & 0xFF, R("ecx"))), ret(tlog)))
    stub(DISTRIBUTE, lambda: log.append(("distribute", R("eax"), R("edx"))))
    stub(SFX_PLAY, lambda: log.append(("play", R("eax"), R("edx"))))
    sfx = 0x5F000000
    w32(sp + 0x28, sfx)

    # ---- not our spell: straight on to TCrusade.ExecuteTE, nothing touched
    other = alloc(0x40)
    w32(other + 0x10, 75)
    mu.mem_write(CRUSADE_EXEC, b"\xC2\x04\x00")      # stand-in body: ret 4
    hit = []

    def trace_crusade(uc, addr, size, _):
        if addr == CRUSADE_EXEC:
            hit.append((R("eax"), R("edx"), R("ecx"), R("esp"), r32(R("esp") + 4)))
    h = mu.hook_add(UC_HOOK_CODE, trace_crusade)
    o, seen = call(ENTRY["exec"], {"eax": other, "edx": 0xE7E7, "ecx": caster, "ebx": 0xB1, "esi": 0xB2,
                                   "edi": 0xB3, "ebp": 0xB4}, push=(0,))
    mu.hook_del(h)
    check("exec: spell 75 -> 0x557ED340, eax/edx/ecx and the stack as they came",
          hit == [(other, 0xE7E7, caster, STACK + 0x8000 - 8, 0)] and not rolls and not armies, hit)

    # ---- spell 131, pass 1: nothing at all
    log.clear()
    o, _ = call(ENTRY["exec"], {"eax": sp, "edx": 0xE7E7, "ecx": caster, "ebx": 0xB1, "esi": 0xB2,
                                "edi": 0xB3, "ebp": 0xB4}, push=(1,))
    check("exec: pass 1 -> returns 0, no draw, no army, no log, ret 4, registers kept",
          o["eax"] == 0 and not rolls and not armies and not log and o["esp"] == STACK + 0x8000
          and (o["ebx"], o["esi"], o["edi"], o["ebp"]) == (0xB1, 0xB2, 0xB3, 0xB4))

    # ---- spell 131, pass 0: the walk
    # eligible: L0 (0,0) (2,0) (0,1) (1,1) (2,1) (3,2); L2 (1,0) (2,1); bridge L0 (1,0); L1 masked
    eligible = [(0, 0, 0), (0, 2, 0), (0, 0, 1), (0, 1, 1), (0, 2, 1), (0, 3, 2), (2, 1, 0), (2, 2, 1)]
    owned.add(fields[(0, 0, 1)])
    blocked.add(fields[(0, 1, 1)])
    refuse_place.add((0, 2, 1))
    refuse_placeex.add((0, 3, 2))
    watching.add((2, 2, 1))
    script[:] = [0, 0, 0, 0, 0, 0, 7, 0]       # every eligible hex rolls 0 but L2 (1,0)
    log.clear()
    rolls.clear()
    o, _ = call(ENTRY["exec"], {"eax": sp, "edx": 0xE7E7, "ecx": caster, "ebx": 0xB1, "esi": 0xB2,
                                "edi": 0xB3, "ebp": 0xB4}, push=(0,))
    check("exec: returns 0, ret 4, ebx/esi/edi/ebp kept",
          o["eax"] == 0 and o["esp"] == STACK + 0x8000 and (o["ebx"], o["esi"], o["edi"], o["ebp"]) ==
          (0xB1, 0xB2, 0xB3, 0xB4))
    check("walk: one Random(20) per water / underground-water hex, row by row, bridges and level 1 skipped",
          rolls == [(CHANCE, k) for k in eligible], rolls)
    check("walk: level 1 (masked) is never fetched",
          all(e[2] != 1 for e in log if e[0] == "getmaplevel") and all(e[1] != 1 for e in log if e[0] == "getfield"))
    check("walk: every field of levels 0 and 2 visited once",
          sorted((e[1], e[2], e[3]) for e in log if e[0] == "getfield") ==
          sorted(k for k in fields if k[0] != 1))
    placed = [a for a in armies if a["placed"]]
    check("spawn: an owned hex (GetPlayer != 0xFF) and a blocked hex make no army",
          not any(a["placed"] and a["placed"][0][1:] in ((0, 1), (1, 1)) for a in armies)
          and len(armies) == 5, len(armies))
    check("spawn: CanPlace / PlaceEx refusals free the army",
          sorted(a["freed"] for a in armies) == [False, False, False, True, True]
          and all(a["freed"] == (a["placed"] is None) for a in armies))
    check("spawn: serpents at L0 (0,0), L0 (2,0), L2 (2,1); PlaceEx flags 0",
          sorted(a["placed"] for a in placed) == [((0, 0, 0), 0), ((0, 2, 0), 0), ((2, 2, 1), 0)],
          [a["placed"] for a in placed])
    check("spawn: each army TArmyHS (dl 1), player 0, one unit of resource 219, released",
          all(a["cls"] == r32(ARMYHS_CELL) and a["dl"] == 1 and a["player"] == 0 and len(a["units"]) == 1
              for a in armies)
          and all(u["res"] == SERPENT_RES and u["released"] and u["cls"] == r32(UNIT_CELL) for u in units)
          and len(units) == 5)
    check("spawn: placed armies get VMT +0xE0, then SetBehavior(0xFF, 6 = Raid)",
          all(a["e0"] and a["behavior"] == (0xFF, RAID) for a in placed)
          and all(a["behavior"] is None for a in armies if not a["placed"]))
    check("spawn: CanPlace asked with (level, x, y) for each candidate",
          [e[1] for e in log if e[0] == "canplace"] == [(0, 0, 0), (0, 2, 0), (0, 2, 1), (0, 3, 2), (2, 2, 1)])
    check("flash: only the watched hex, Warp Party's sequence 0 at (x, y, level)",
          len(anims) == 1 and anims[0]["seq"] == SEQ and anims[0]["cls"] == r32(ANIM_CELL)
          and r8(anims[0]["a"] + 0xB) == 0x1C
          and [e[1:] for e in log if e[0] == "placehx"] == [(MAP, anims[0]["a"], 2, 2, 1)])
    check("cast effect: GetLocation(caster), ValidateObservation(owner 3, x 5, ...), AddEffect(1)",
          ("getlocation", caster) in log and ("validateobs", MAP, 3, 5, 0, 0, 6) in log
          and ("addeffect", MAP, 1) in log
          and (r32(effect + 0x14), r32(effect + 0x18), r32(effect + 0x1C)) == (116, 216, 0))
    check("tail: CastingDone(spell, caster, mana 200)", ("castingdone", sp, caster, MANA) in log)
    lits = [e for e in log if e[0] == "lstrasg"]
    msg = lits[-1][2] if lits else 0
    check("tail: a TTextEventLog with the message, distributed to everyone, released",
          ("logcreate", r32(TEXTLOG_CELL), 1, 0) in log and lits and lits[-1][1] == tlog + 0x18
          and bytes(mu.mem_read(msg, len(MESSAGE))) == MESSAGE.encode() and r32(msg - 8) == 0xFFFFFFFF
          and ("distribute", tlog, 0) in log and ("logrelease", tlog) in log)
    check("tail: the record's sound cue 0", ("play", sfx, 0) in log)

    # ---- a map with no water: only the tail
    for k, f in fields.items():
        w8(f + 0x14, 1)
    armies.clear()
    rolls.clear()
    log.clear()
    o, _ = call(ENTRY["exec"], {"eax": sp, "edx": 0xE7E7, "ecx": caster}, push=(0,))
    check("no water: no draw, no army; CastingDone, the log and the sound still run",
          not rolls and not armies and ("castingdone", sp, caster, MANA) in log and ("play", sfx, 0) in log)
    # ---- every level masked
    w32(MAP + 0x41C, 0xFFFFFFFF)
    log.clear()
    o, _ = call(ENTRY["exec"], {"eax": sp, "edx": 0xE7E7, "ecx": caster}, push=(0,))
    check("all levels masked: no level fetched", not any(e[0] == "getmaplevel" for e in log))
    check("all checks", ok[0])
    return ok[0]


def main():
    argv = sys.argv[1:]
    d = open(P.TARGET, "rb").read()
    checks(d)
    if "--emulate" in argv:
        sys.exit(0 if emulate() else 1)
    blobs = layout()
    print("  routines: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    print("  slot used: %d of %d B" % (max(va + len(b) for _n, va, b in blobs) - SLOT[0], SLOT[1] - SLOT[0]))
    run("build_insult_jormungandr -- Insult Jormungandr (AoWEPACK)", hooks(), blobs, SLOT, [],
        argv=argv, reloc_ok=(S_EXEC,))


if __name__ == "__main__":
    main()
