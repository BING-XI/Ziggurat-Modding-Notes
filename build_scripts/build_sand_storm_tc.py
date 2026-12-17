#!/usr/bin/env python
r"""
build_sand_storm_tc.py -- the AoWTCPCK half of Sand Storm (id 137): the storm in manual combat.
AoWEPACK half (registration, auto-combat, the log line): build_sand_storm.py.  The haze:
build_sand_storm_haze.py.  Data: build_sand_storm_pfs.py.  Owner's design 2026-11-19
(05-spells-added.md, "Earth/Air: Sand Storm -- agreed design").

THE BATTLE OBJECT  TTacticalCombat's instance size 0x50 -> 0x60 (VMT 0x00413314 - 0x1C), so it
  carries the same block as build_sand_storm.py gives TFastCombat (NewInstance zero-fills it):
      +0x50 byte  the storm blows        +0x52 byte  the aim below is saved
      +0x54 word  saved aimed x          +0x56 word  saved aimed y
      +0x58 dword build_sand_storm_haze.py's start frame
  Every reader tests [VMT-0x1C] >= 0x60 first.
THE CAST  SpellTypes[137] = 0x25: High Prayer's class, instant, no target (Mist's and Spontaneous
  Combustion's).
  K   0x0040B42F  TCAbRangedTE.Execute phase 0, spells only, before GetSpell and CombatSpellCast
      (`mov eax,[ebp-4] / mov edx,[eax+0x18]`, 6 B) -> jmp cave_k: for spell 137 the caster's
      battle gets the storm byte.  Phase 0 runs once per cast on every peer.  A second cast
      changes nothing.  (build_mist_tc.py's call at 0x0040B44D and its byte checks at 0x0040B447
      and 0x0040B452 are untouched.)
  F1  0x0042DCC3  TfxHS.NewFrame's kind-0x25 sparkle case, `test eax,eax / jl 0x0042E3A3` (8 B,
      before the loop over the battle's objects) -> jmp cave_f1: for a spell effect ([fx+0x14]
      0x34) of 137 the loop is skipped.
  F2  0x0042DE5A  the aura case's (8 B, `jl 0x0042DFD3`) -> jmp cave_f2: the same.  So the cast
      draws nothing on the units; the effect still counts its 100 frames and ends, while
      build_sand_storm_haze.py fades the haze in.  Both sit ahead of build_combustion_tc.py's,
      build_mist_tc.py's and build_deathfire_tc.py's filters inside those loops.
THE DEVIATION  in TCAbRangedTE.NextStrike's missile branch, after build_satchels_tc.py's scatter
  (0x0040ED2D) and before MakeAbilPath and the target lookup read the aimed hex [TE+0x20]/[+0x22]:
  S   0x0040ED51  `mov eax,[ebp-4] / movzx eax,word [eax+0x20]` (7 B) -> jmp cave_s.  For a missile
      -- an ability TE ([TE+0x14] <> 0x34) of kind [TE+0x24] 1, 2 or 3 (Archery ... the bolts;
      Doom Gaze is 0xB, breaths and Flame Throwing 5, Call Flames 7), or a spell TE of Solar
      Flare 100, Triple Fireball 117, Ice Shards 119, Stoning 122 or Flaming Arrow 123 -- while
      the storm blows: synced Random(100); under 40 the shot deviates.  Its candidates are the six
      neighbours of the aimed hex (CenterHNtoHX HN 1..6) that are on the level, past column 0,
      not Border terrain (0xF) and not the shooter's own hex (build_satchels_tc.py's test); a
      second synced Random(count) picks one.  With no candidate the shot keeps its aim.  The aim
      is saved in the block and the TE's aimed hex rewritten, so the path, the drawn flight and
      NextStrike's target lookup ([fx+0x2C] := the unit on the new hex, nil on an empty one) all
      follow the new hex, and so does the path's own interception roll.  A unit there is struck
      as any missile's target (friend or foe); an empty hex leaves the shot with no target, as a
      shot absorbed by terrain is (lost).  Each strike of a multi-shot attack rolls on its own.
  U   0x0040EE37  `xor eax,eax / mov [ebp-0x44],eax / jmp 0x0040F099` (10 B, the interception
      loop's entry, reached by every kind S can deviate) -> jmp cave_u: the saved aim goes back
      into the TE, so the next strike of the same attack aims at the original hex again.  Nothing
      after NextStrike reads the TE's aimed hex for a missile (build_satchels_tc.py).
  The log: build_sand_storm.py's ss_log (pinned 0x558E3000) through the rebase delta of the
  AoWHSMap import cell 0x0046E8D4 ([cell] - 0x558FA040): "Archer's shot at Orc is blown off course
  onto Goblin  (Sand Storm)" / "... and lost  (Sand Storm)".
  STEAM (2026-12-02)  for every missile S takes (the kinds and spells above, storm or not), it first
      calls build_steam_veil_tc.py's E_CATCH (0x0045F020, through cave_catch, which answers -1
      unless the stub's first byte is E9): the first live Steam Veil hex on the straight line
      between the shooter and the aimed hex.  A caught shot takes the deviation's path to that hex
      (a unit there is struck, an empty hex loses the shot), U restores the aim, and the log goes
      to build_steam_veil.py's sv_log (pinned 0x558D6000, through cave_slog and the same delta):
      "Archer's shot at Orc flies into the steam and hits Goblin  (Steam Veil)" / "... is lost in
      the steam  (Steam Veil)".  A caught shot does not roll for the storm, and a shot the storm
      blows off course is not tested for steam again.  The frame is 0x44 bytes; +0x40 marks a
      steam catch.  The hook targets keep their 2026-11-19 addresses (PINS): cave_s is a 5-byte
      jmp to its body after cave_ai.
SWARM  W 0x0040B630  Execute phase 0 after the strike count (`mov eax,[ebp-4] / mov al,[eax+0x24]`,
  6 B) -> jmp cave_w: spell 115 while the storm blows draws a synced Random(100); under 15 its
  strike count [TE+0x28] := 0, the log says "Wizard's Swarm is scattered by the Sand Storm", and
  phase 0 resumes at 0x0040B6F6 (after Swarm's sound and its 30 NextStrikes; build_skirmisher.py's
  hook).  The cost is already spent (CombatSpellCast, 0x0040B44D); the per-frame driver ends the
  event once no effect is left and strikes fired (0) reach the count (0x0040CB29).
THE AI  A 0x00415C05  TCAI.CheckUnit's range test `mov eax,[ebp-0x34] / cmp eax,[ebp-0x24] / jle
  0x00415C19` (8 B, ahead of the five spell-ladder hooks at 0x00415C19..0x00415C31) -> jmp
  cave_ai: spell 137 runs vanilla's range and mana tests (0x00415C05..0x00415C25, as those hooks
  replay them for other spells) and goes to Sacred Wrath's case 0x7D at 0x004163EB (EvalAll:
  enemies minus own side), as build_combustion_tc.py sends 135.  build_sand_storm.py's value
  overrides make a unit worth nothing unless it has a missile attack and the storm is not yet
  blowing, so the AI casts it when the enemy relies more on missiles, and only once.

RNG: P1 SYNCED DRAW in S and W: NextStrike and Execute are in AoWTCPCK's SYNC list (vanilla's own
interception roll at 0x0040EE5B is TAoWHSMap.Random), drawn through the 0x0046E8D4 cell.  Gated on
replicated state only (the TE's kind and ids, the storm byte, the level's hexes), so every peer
draws the same number of times; RandSeed is not restored, as vanilla's draw here does not.  The
landing still reseeds from the map before each struck unit, as for any missile.
Slot 0x00452000-0x004527FF, exclusive.  PIC (one call/pop anchor per routine).  Surgical --undo.

Couplings
  * build_sand_storm.py: the block's layout and ss_log's record.  Both scripts test the size.
  * build_satchels_tc.py's S (0x0040ED2D) runs first: a scattered flask can deviate again.
  * build_extrashots.py's extra shots go through NextStrike: each rolls.
  * build_combatlog_siege.py's interception line names the deviated target as "the shot at".
  * build_sulphur_haze_tc.py grows the same object 0x60 -> 0xA0 (cloud records from +0x60): this
    script then reads 0xA0 as installed and refuses --undo until that script is undone.
    build_steam_veil_tc.py takes it on to 0x160; the same holds.
  * build_steam_veil_tc.py (E_CATCH) and build_steam_veil.py (sv_log): called only while their
    stubs are installed; either may be undone first.

    python build_scripts/build_sand_storm_tc.py            dry run + state
    python build_scripts/build_sand_storm_tc.py --apply
    python build_scripts/build_sand_storm_tc.py --undo
    python build_scripts/build_sand_storm_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
from aowepack_patch import asm, jmp_to, run
from piccave import pic
import spelltypes                                  # noqa: E402

SAND_STORM, SWARM = 137, 115
MISSILE_SPELLS = (100, 117, 119, 122, 123)
DEVIATE, SWARM_FAIL = 40, 15
SPELL_TE = 0x34
HIGH_PRAYER_CLASS = 0x25
SLOT = (0x00452000, 0x00452800)

SIZE_OLD, SIZE_NEW = 0x50, 0x60
SIZE_SULPHUR = 0xA0         # build_sulphur_haze_tc.py grows the object further (its cloud records)
STORM, LATCH, AIM_X, AIM_Y = 0x50, 0x52, 0x54, 0x56
TTC_VMT = 0x00413314

SPELLTYPES = spelltypes.table_va()
VAR_CONTAINER, VAR_MAP = 0x00469420, 0x0046E8D4     # the combat container; the AoWHSMap import cell
AOWHSMAP_VA = 0x558FA040                            # AoWE.AoWHSMap, the cell's preferred value
LOG_ENTRY = 0x558E3000                              # build_sand_storm.py's ss_log
STEAM_LOG = 0x558D6000                              # build_steam_veil.py's sv_log
STEAM_CATCH = 0x0045F020                            # build_steam_veil_tc.py's pinned E_CATCH
SIZE_STEAM = 0x160                                  # build_steam_veil_tc.py grows the object further
RANDOM, CENTERHN = 0x0040298C, 0x004022AC
GETMAPLEVEL, GETFIELD = 0x00401E64, 0x00401E54
L_W, L_H = 0x0C, 0x10
UNIT_HS = 0x220104

SITES = {   # name: (va, vanilla bytes)
    "k":  (0x0040B42F, "8b45fc8b5018"),
    "w":  (0x0040B630, "8b45fc8a4024"),
    "s":  (0x0040ED51, "8b45fc0fb74020"),
    "u":  (0x0040EE37, "33c08945bc" + ("e9" + struct.pack("<i", 0x0040F099 - 0x0040EE41).hex())),
    "f1": (0x0042DCC3, "85c00f8cd8060000"),
    "f2": (0x0042DE5A, "85c00f8c71010000"),
    "ai": (0x00415C05, "8b45cc3b45dc7e0c"),
}
K_BACK, W_BACK, W_SKIP = 0x0040B435, 0x0040B636, 0x0040B6F6
S_BACK, U_BACK = 0x0040ED58, 0x0040F099
F1_EXIT, F1_BACK, F2_EXIT, F2_BACK = 0x0042E3A3, 0x0042DCCB, 0x0042DFD3, 0x0042DE62
AI_IN, AI_OUT, AI_TAIL, AI_CASE7D = 0x00415C19, 0x00415C0D, 0x004164C8, 0x004163EB
FUNCS = {"k": (0x0040B2F8, 0x0040CB00), "w": (0x0040B2F8, 0x0040CB00), "s": (0x0040D290, 0x0040F4B0),
         "u": (0x0040D290, 0x0040F4B0), "f1": (0x00429E78, 0x0042E478), "f2": (0x00429E78, 0x0042E478),
         "ai": (0x004152A8, 0x00418170)}
A = {}


def c_block(va):
    """eax = combat object -> eax = its battle object when that carries the block, else 0.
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


def c_unitat(va):
    """eax = x, edx = y -> eax = the combat object standing on the hex, or 0."""
    src = f"""
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        {{ANC}}
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        test eax, eax
        je   t_no
        mov  edx, esi
        mov  ecx, edi
        call {GETFIELD:#x}
        test eax, eax
        je   t_no
        mov  edx, {UNIT_HS:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x80]
        test eax, eax
        je   t_no
        mov  eax, dword ptr [eax + 0x1c]
        jmp  t_out
    t_no:
        xor  eax, eax
    t_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER})


def c_valid(va):
    """Can a deviated shot land on hex (EAX, EDX)?  ECX = the shooter's x | y << 16.  -> AL 1 when
    the hex is on the level, past column 0, not Border terrain and not the shooter's own
    (build_satchels_tc.py's cave_valid)."""
    src = f"""
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        movsx edx, cx
        sar  ecx, 16
        cmp  esi, edx
        jne  v_other
        cmp  edi, ecx
        je   v_no
    v_other:
        test esi, esi
        jle  v_no
        {{ANC}}
        mov  eax, dword ptr [ebx + {{CONTAINER}}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x10]
        xor  edx, edx
        call {GETMAPLEVEL:#x}
        test eax, eax
        je   v_no
        cmp  esi, dword ptr [eax + {L_W:#x}]
        jae  v_no
        cmp  edi, dword ptr [eax + {L_H:#x}]
        jae  v_no
        mov  edx, esi
        mov  ecx, edi
        call {GETFIELD:#x}
        test eax, eax
        je   v_no
        cmp  byte ptr [eax + 0x14], 0xf
        je   v_no
        mov  al, 1
        jmp  v_out
    v_no:
        xor  eax, eax
    v_out:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"CONTAINER": VAR_CONTAINER})


def c_log(va):
    """eax = @rec (build_sand_storm.py's ss_log record): call ss_log through the rebase delta,
    only while its entry holds the stub's jmp (that script applied)."""
    src = f"""
        push ebx
        {{ANC}}
        mov  ecx, dword ptr [ebx + {{MAP}}]
        add  ecx, {(LOG_ENTRY - AOWHSMAP_VA) & 0xFFFFFFFF:#x}
        cmp  byte ptr [ecx], 0xe9
        jne  l_out
        call ecx
    l_out:
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"MAP": VAR_MAP})


def c_random(va):
    """edx = n -> eax = synced TAoWHSMap.Random(n).  Clobbers ecx, edx."""
    src = f"""
        push ebx
        {{ANC}}
        mov  eax, dword ptr [ebx + {{MAP}}]
        mov  eax, dword ptr [eax]
        call {RANDOM:#x}
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"MAP": VAR_MAP})


def c_k(va):
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        cmp  dword ptr [eax + 0x18], {SAND_STORM}
        jne  k_out
        mov  eax, dword ptr [eax + 0x10]
        call {A['block']:#x}
        test eax, eax
        je   k_out
        mov  byte ptr [eax + {STORM:#x}], 1
    k_out:
        mov  eax, dword ptr [ebp - 4]
        mov  edx, dword ptr [eax + 0x18]
        jmp  {K_BACK:#x}
    """, va)


def c_w(va):
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        cmp  dword ptr [eax + 0x14], {SPELL_TE:#x}
        jne  w_on
        cmp  dword ptr [eax + 0x18], {SWARM}
        jne  w_on
        mov  eax, dword ptr [eax + 0x10]
        call {A['block']:#x}
        test eax, eax
        je   w_on
        cmp  byte ptr [eax + {STORM:#x}], 0
        je   w_on
        mov  edx, 100
        call {A['random']:#x}
        cmp  eax, {SWARM_FAIL}
        jae  w_on
        mov  eax, dword ptr [ebp - 4]
        mov  dword ptr [eax + 0x28], 0
        sub  esp, 0x14
        mov  dword ptr [esp], 3
        mov  edx, dword ptr [eax + 0x10]
        mov  dword ptr [esp + 4], edx
        xor  edx, edx
        mov  dword ptr [esp + 8], edx
        mov  dword ptr [esp + 0xc], edx
        mov  dword ptr [esp + 0x10], {SWARM}
        mov  eax, esp
        call {A['log']:#x}
        add  esp, 0x14
        jmp  {W_SKIP:#x}
    w_on:
        mov  eax, dword ptr [ebp - 4]
        mov  al, byte ptr [eax + 0x24]
        jmp  {W_BACK:#x}
    """, va)


def c_s(va):
    """[ebp-4] the TE: +0x10 shooter, +0x14 ability (0x34 a spell, +0x18 its id), +0x1C/+0x1E the
    shooter's hex, +0x20/+0x22 the aimed hex (words), +0x24 the kind."""
    spells = "\n".join(f"        cmp  eax, {s}\n        je   s_miss" for s in MISSILE_SPELLS)
    return asm(f"""
        push ebx
        push esi
        push edi
        mov  esi, dword ptr [ebp - 4]
        cmp  dword ptr [esi + 0x14], {SPELL_TE:#x}
        jne  s_ab
        mov  eax, dword ptr [esi + 0x18]
{spells}
        jmp  s_out
    s_ab:
        movzx eax, byte ptr [esi + 0x24]
        cmp  eax, 1
        jb   s_out
        cmp  eax, 3
        ja   s_out
    s_miss:
        mov  eax, esi
        call {A['catch']:#x}
        cmp  eax, -1
        jne  s_steam
        mov  eax, dword ptr [esi + 0x10]
        call {A['block']:#x}
        test eax, eax
        je   s_out
        cmp  byte ptr [eax + {STORM:#x}], 0
        je   s_out
        mov  ebx, eax
        mov  edx, 100
        call {A['random']:#x}
        cmp  eax, {DEVIATE}
        jae  s_out
        sub  esp, 0x44
        mov  edi, esp
        mov  dword ptr [edi + 0x40], 0
        mov  dword ptr [edi + 0x18], 0
        movzx eax, word ptr [esi + 0x1e]
        shl  eax, 16
        mov  ax, word ptr [esi + 0x1c]
        mov  dword ptr [edi + 0x2c], eax
        mov  dword ptr [edi + 0x28], 1
    s_hn:
        lea  eax, [edi + 0x1c]
        push eax
        lea  eax, [edi + 0x20]
        push eax
        mov  ecx, dword ptr [edi + 0x28]
        movzx edx, word ptr [esi + 0x22]
        movzx eax, word ptr [esi + 0x20]
        call {CENTERHN:#x}
        mov  ecx, dword ptr [edi + 0x2c]
        mov  eax, dword ptr [edi + 0x1c]
        mov  edx, dword ptr [edi + 0x20]
        call {A['valid']:#x}
        test al, al
        je   s_next
        mov  eax, dword ptr [edi + 0x20]
        shl  eax, 16
        mov  ax, word ptr [edi + 0x1c]
        mov  ecx, dword ptr [edi + 0x18]
        mov  dword ptr [edi + ecx*4], eax
        inc  dword ptr [edi + 0x18]
    s_next:
        inc  dword ptr [edi + 0x28]
        cmp  dword ptr [edi + 0x28], 6
        jle  s_hn
        mov  edx, dword ptr [edi + 0x18]
        test edx, edx
        je   s_free
        call {A['random']:#x}
        mov  eax, dword ptr [edi + eax*4]
        mov  dword ptr [edi + 0x24], eax
    s_take:
        mov  ax, word ptr [esi + 0x20]
        mov  word ptr [ebx + {AIM_X:#x}], ax
        mov  ax, word ptr [esi + 0x22]
        mov  word ptr [ebx + {AIM_Y:#x}], ax
        mov  byte ptr [ebx + {LATCH:#x}], 1
        mov  dword ptr [edi + 0x30], -1
        cmp  dword ptr [esi + 0x14], {SPELL_TE:#x}
        jne  s_rec
        mov  eax, dword ptr [esi + 0x18]
        mov  dword ptr [edi + 0x30], eax
    s_rec:
        mov  eax, dword ptr [esi + 0x10]
        mov  dword ptr [edi + 0x34], eax
        movzx eax, word ptr [esi + 0x20]
        movzx edx, word ptr [esi + 0x22]
        call {A['unitat']:#x}
        mov  dword ptr [edi + 0x38], eax
        mov  eax, dword ptr [edi + 0x24]
        mov  word ptr [esi + 0x20], ax
        shr  eax, 16
        mov  word ptr [esi + 0x22], ax
        movzx eax, word ptr [esi + 0x20]
        movzx edx, word ptr [esi + 0x22]
        call {A['unitat']:#x}
        mov  dword ptr [edi + 0x3c], eax
        mov  ecx, 1
        test eax, eax
        jne  s_kind
        mov  ecx, 2
    s_kind:
        sub  esp, 0x14
        mov  dword ptr [esp], ecx
        mov  eax, dword ptr [edi + 0x34]
        mov  dword ptr [esp + 4], eax
        mov  eax, dword ptr [edi + 0x38]
        mov  dword ptr [esp + 8], eax
        mov  eax, dword ptr [edi + 0x3c]
        mov  dword ptr [esp + 0xc], eax
        mov  eax, dword ptr [edi + 0x30]
        mov  dword ptr [esp + 0x10], eax
        mov  eax, esp
        cmp  dword ptr [edi + 0x40], 0
        jne  s_slog
        call {A['log']:#x}
        jmp  s_logged
    s_slog:
        call {A['slog']:#x}
    s_logged:
        add  esp, 0x14
    s_free:
        add  esp, 0x44
    s_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  eax, dword ptr [ebp - 4]
        movzx eax, word ptr [eax + 0x20]
        jmp  {S_BACK:#x}
    s_steam:
        mov  edx, eax
        push edx
        mov  eax, dword ptr [esi + 0x10]
        call {A['block']:#x}
        pop  edx
        test eax, eax
        je   s_out
        mov  ebx, eax
        sub  esp, 0x44
        mov  edi, esp
        mov  dword ptr [edi + 0x40], 1
        mov  dword ptr [edi + 0x24], edx
        jmp  s_take
    """, va)


def c_catch(va):
    """eax = the TE -> eax = build_steam_veil_tc.py's E_CATCH answer (the first live steam hex on the
    shot's straight line, x | y << 16), or -1 while that script is not applied."""
    src = f"""
        push ebx
        {{ANC}}
        cmp  byte ptr [ebx + {{SCATCH}}], 0xe9
        pop  ebx
        jne  c_no
        jmp  {STEAM_CATCH:#x}
    c_no:
        or   eax, -1
        ret
    """
    return pic(src, va, "ebx", {"SCATCH": STEAM_CATCH})


def c_slog(va):
    """eax = @rec (build_steam_veil.py's sv_log record, the same layout): call sv_log through the
    rebase delta, only while its entry holds the stub's jmp (that script applied)."""
    src = f"""
        push ebx
        {{ANC}}
        mov  ecx, dword ptr [ebx + {{MAP}}]
        add  ecx, {(STEAM_LOG - AOWHSMAP_VA) & 0xFFFFFFFF:#x}
        cmp  byte ptr [ecx], 0xe9
        jne  l_out
        call ecx
    l_out:
        pop  ebx
        ret
    """
    return pic(src, va, "ebx", {"MAP": VAR_MAP})


def c_u(va):
    return asm(f"""
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + 0x10]
        call {A['block']:#x}
        test eax, eax
        je   u_out
        cmp  byte ptr [eax + {LATCH:#x}], 0
        je   u_out
        mov  byte ptr [eax + {LATCH:#x}], 0
        mov  edx, dword ptr [ebp - 4]
        mov  cx, word ptr [eax + {AIM_X:#x}]
        mov  word ptr [edx + 0x20], cx
        mov  cx, word ptr [eax + {AIM_Y:#x}]
        mov  word ptr [edx + 0x22], cx
    u_out:
        xor  eax, eax
        mov  dword ptr [ebp - 0x44], eax
        jmp  {U_BACK:#x}
    """, va)


def c_f(va, exit_, back):
    return asm(f"""
        mov  edx, dword ptr [ebp - 8]
        cmp  dword ptr [edx + 0x14], {SPELL_TE:#x}
        jne  f_on
        cmp  dword ptr [edx + 0x18], {SAND_STORM}
        je   {exit_:#x}
    f_on:
        test eax, eax
        jl   {exit_:#x}
        jmp  {back:#x}
    """, va)


def c_ai(va):
    return asm(f"""
        cmp  dword ptr [ebp - 0x60], {SAND_STORM}
        je   a_ours
        mov  eax, dword ptr [ebp - 0x34]
        cmp  eax, dword ptr [ebp - 0x24]
        jle  {AI_IN:#x}
        jmp  {AI_OUT:#x}
    a_ours:
        mov  eax, dword ptr [ebp - 0x34]
        cmp  eax, dword ptr [ebp - 0x24]
        jle  a_in
        mov  eax, dword ptr [ebp - 0x1c]
        cmp  eax, dword ptr [ebp - 0x24]
        jg   {AI_TAIL:#x}
    a_in:
        mov  eax, dword ptr [ebp - 0x64]
        mov  dword ptr [ebp - 0x28], eax
        mov  eax, dword ptr [ebp - 0x1c]
        cmp  eax, dword ptr [ebp - 0x24]
        jg   {AI_TAIL:#x}
        jmp  {AI_CASE7D:#x}
    """, va)


BUILDERS = [("block", c_block), ("unitat", c_unitat), ("valid", c_valid), ("log", c_log),
            ("random", c_random), ("k", c_k), ("w", c_w), ("s", lambda va: jmp_to(va, A["s_body"], 5)),
            ("u", c_u), ("f1", lambda va: c_f(va, F1_EXIT, F1_BACK)),
            ("f2", lambda va: c_f(va, F2_EXIT, F2_BACK)), ("ai", c_ai),
            ("s_body", c_s), ("catch", c_catch), ("slog", c_slog)]
# The hook targets keep the addresses they were applied at (2026-11-19); S grew for Steam Veil
# (2026-12-02), so it is a jmp to its body placed after the AI cave.
PINS = {"k": 0x00452110, "w": 0x00452140, "s": 0x004521C0, "u": 0x00452360, "f1": 0x004523A0,
        "f2": 0x004523D0, "ai": 0x00452400}


def layout():
    for name, _b in BUILDERS:
        A.setdefault(name, SLOT[0] + 0x400)
    for _ in range(3):
        va, blobs = SLOT[0], []
        for name, b in BUILDERS:
            if name in PINS:
                assert va <= PINS[name], "cave_%s overruns its pinned address" % name
                va = PINS[name]
            A[name] = va
            blob = b(va)
            blobs.append(("cave_" + name, va, blob))
            va = (va + len(blob) + 15) & ~15
    assert va <= SLOT[1], "slot overflow"
    return blobs


def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    u32 = lambda va: struct.unpack_from("<I", d, P.va2off(d, va))[0]
    for va, want, what in (
            (0x0040B426, "8b45fc83781434", "phase 0's spell test before K"),
            (0x0040B5B4, "8b45fcc740281e000000", "Swarm's strike count 30"),
            (0x0040EDF1, "a120944600", "NextStrike's target lookup"),
            (0x0040EE2B, "8b45e88b401c", "the unit's object at +0x1C"),
            (S_BACK, "620590f44000", "the bound after S"),
            (F1_BACK, "408945c0", "the sparkle loop's count store"),
            (F2_BACK, "408945c0", "the aura loop's count store"),
            (AI_OUT, "8b45e43b45dc", "the out-of-range test")):
        if rb(va, len(want) // 2).hex() != want:
            sys.exit("ABORT: %s is not at %08X (%s)" % (what, va, rb(va, len(want) // 2).hex()))
    if u32(TTC_VMT - 0x20) and P.relocs_in(d, TTC_VMT - 0x1C, TTC_VMT - 0x18):
        sys.exit("ABORT: a .reloc entry sits on TTacticalCombat's instance size")
    if d[P.va2off(d, SPELLTYPES + SAND_STORM)] not in (0, HIGH_PRAYER_CLASS):
        sys.exit("ABORT: SpellTypes[%d] is taken" % SAND_STORM)


def main():
    d = open(P.TARGET, "rb").read()
    checks(d)
    blobs = layout()
    size_new = SIZE_NEW
    cur_size = struct.unpack_from("<I", d, P.va2off(d, TTC_VMT - 0x1C))[0]
    if cur_size in (SIZE_SULPHUR, SIZE_STEAM):
        who = "build_sulphur_haze_tc.py" if cur_size == SIZE_SULPHUR else "build_steam_veil_tc.py"
        if "--undo" in sys.argv:
            sys.exit("ABORT: %s has grown TTacticalCombat to %#x: undo it first" % (who, cur_size))
        print("  instance size %#x: %s's, which keeps this block" % (cur_size, who))
        size_new = cur_size
    hooks = [(TTC_VMT - 0x1C, struct.pack("<I", SIZE_OLD), struct.pack("<I", size_new)),
             (SPELLTYPES + SAND_STORM, b"\x00", bytes([HIGH_PRAYER_CLASS]))]
    interior = []
    for name, (va, van) in SITES.items():
        van = bytes.fromhex(van)
        hooks.append((va, van, jmp_to(va, A[name], len(van))))
        interior.append((va, va + len(van)) + FUNCS[name])
    print("  layout: " + ", ".join("%s %08X" % (n, v) for n, v in A.items()))
    run("build_sand_storm_tc -- Sand Storm (AoWTCPCK)", hooks, blobs, SLOT, interior)


if __name__ == "__main__":
    main()
