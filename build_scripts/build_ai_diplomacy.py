#!/usr/bin/env python
r"""
build_ai_diplomacy.py -- AI players pay tributes, sweeten peace and alliance offers with gold or mana,
and offer gold or mana to a human for declaring war on (or breaking an alliance with) a third player.
AoWEPACK.dpl only.

Ported from AoWx 1.37.420 (Inioch, `share9/patch scripts/patch_ai_diplomacy_v1.py`; AoWx 1.37.434's
live caves are byte-identical to that script, and release notes 421-434 change nothing here).
Owner's rulings 2026-11-21: AoWx's numbers unchanged; sweeteners on offers to every player, AI-to-AI
included; a suggestion never names the AI's own ally; threats left out.  10-ai-and-structures.md,
"AI diplomacy".

THE RULES  (relation = the AI race's relation value toward the player, 0..100; bands from
StatusValueToStatus 0x5575AC78: <=29 Hateful, 30-49 Wary, 50-69 Neutral, 70-89 Polite, >=90 Friendly)
  Once per AI turn, for each human player the AI has met, after vanilla's own diplomacy step for that
  player, at most one extra message, the first that fires of:
  A Tribute (type 5 MakeTribute), relation >= 70, at peace or allied:
      allied and Friendly: 5 % windfall of 100..250 gold, mana or both (each amount drawn separately);
      otherwise peace: relation/10 % (Random(1000) < rel), 5..25 (Friendly 10..50) gold OR mana;
                allied: relation/5 % (Random(1000) < 2*rel), 25..75 (Friendly 50..100) gold, mana or both.
  B Suggestion (type 9 DeclareWarToY if the human is at peace with Y, type 8 BreakAllianceWithY if
      allied with Y; skipped when the human is at war with Y or has not met Y), the AI not at war with
      the human: for Y = each other active player in index order, not the AI's ally, whose relation from
      the AI's race is Wary (5 %) or Hateful (10 %); the first Y that fires.  Payment = max(0, rel(human)
      - rel(Y)), x1.5 when Y is Hateful; gold, mana, or both split in two.
  C Sweetener: when vanilla's AI sends OfferPeace (1) or ProposeAlliance (2) to ANY player, relation/2 %
      (Random(200) < rel) to attach 1..50 gold, mana or both.
  Every payment is capped at half the AI's current gold and mana; a tribute capped to nothing is not sent.
  Accepting pays the human; rejecting refunds the AI (vanilla TDiplomaticAction.ExecuteAccept/Reject:
  the sender is charged on send, ExecuteSend 0x5572E5C0).  The messages are vanilla's own per-race
  texts (RetrieveDefaultDiplomaticActionMessage 0x5572F960 covers types 5, 8 and 9): no new strings.

HOOKS
  H1 0x55730B6E  TDiplomacyAIPA.Process: `call ExecuteDiplomacy` (5 B rel32) -> call cave_ed.
                 cave_ed runs vanilla ExecuteDiplomacy, then decides A/B for (AI, target).  If the AI
                 is busy (vanilla just sent something, TPlayer.GetBusy 0x557516D0), the extra is
                 deferred: the AIPA's padding bytes +0x15 (target+1) and +0x16 (day, word) are set and
                 the index byte +0x14 is decremented, so Process's next frame revisits the same target;
                 cave_ed then sees the key, clears it, skips vanilla and decides again (same seed, so
                 the same draws, against the state after vanilla's action).
                 TDiplomacyAIPA's instance is 0x18 B (VMT 0x55724318) with one own field, the byte
                 +0x14; TAIPlayerAction's ends at 0x14, nothing in the class touches +0x15..+0x17, and
                 InitInstance zeroes them.  A deferral that the turn's end strands is dead the next
                 day (the key holds the day).
  H2 0x557307FE  ExecuteDiplomacy's send block, `lea edx,[ebp-0x30] / mov eax,[ebp-0x2c] / mov ecx,[eax]`
                 (8 B) -> jmp cave_gift; EDI = the AIPA, [ebp-0x2C] = the action.  cave_gift adds the
                 sweetener for types 1/2, replays the three instructions and jumps to 0x55730806
                 (`call [ecx+0x60]`, Send).

CAVES  slot 0x558D5000-0x558D57FF, exclusive (12-re-toolchain.md section 6.1).  PIC: rel32 calls, and a
  call/pop delta for the two data cells (0x558FA040 AoWE.AoWHSMap, 0x558FB720 the RandSeed IAT slot).
  cave_ed 0x558D5000 (entry, deferral, send), cave_decide 0x558D5200 (A/B, called inside cave_ed's
  frame), cave_gift 0x558D5600.

RNG  P5 RESEED-FROM-STATE: host TDiplomacyAIPA.ExecuteDiplomacy is in the RAW list and reseeds
  System.RandSeed from map[+0x22C] + day + AI index itself (0x55730637, 0x557306A7).  Both caves seed
  RandSeed := map[+0x22C] + day*0x9E37 + AI*0x101 + target*0x1F + salt (salt 0x1D1A5EED decide,
  0x2B2B6177 gift), draw raw, and restore RandSeed, so vanilla's stream is untouched.  P1 would desync:
  GetBusy is true for every non-local player, so AI diplomacy runs on the AI's host only and its outcome
  reaches the peers in the TDiplomaticActionTE token (the action streams +0x18/+0x1C/+0x24/+0x28,
  ReadWrite 0x5572D4DC).  Reseeding from state keeps a reload from re-rolling a tribute.

TEXT  build_ai_diplomacy_text.py replaces vanilla's two wrong "declare war on Y" texts (TEXT.pfs ids 158, 159).

PROVED  ai_diplomacy_emulate.py runs the three caves under unicorn against a Python model of the rules (20,000
  random worlds per test; deferral, revisit and stale keys; the sweetener on every action type; the rates).
  Played through 2026-11-21 in a hidden copy (Blood Isles, a test-only driver in the copy, the salt map[+0x22C]
  picked with the model): a tribute, a break-alliance request, two sweetened alliance proposals and a deferred
  declare-war request each appeared with Accept/Reject and paid exactly on Accept; a Reject refunded the AI; an
  AI-to-AI sweetened peace offer was refused and refunded.  The live modules launch and play a day.
  Unproven in play: the own-ally rule (unicorn only); a network game.

    python3 -B build_scripts/build_ai_diplomacy.py            dry run + state
    python3 -B build_scripts/build_ai_diplomacy.py --apply
    python3 -B build_scripts/build_ai_diplomacy.py --undo
    python3 -B build_scripts/build_ai_diplomacy.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
from aowepack_patch import asm, run

if os.environ.get("AOW_GAME_DIR"):          # a scratch copy: leave every running game alone
    P.kill_aow = lambda: print("  (scratch target: no running game is stopped)")

SLOT = (0x558D5000, 0x558D5800)
CAVE_ED, CAVE_DECIDE, CAVE_GIFT = 0x558D5000, 0x558D5200, 0x558D5600

H1 = 0x55730B6E                         # TDiplomacyAIPA.Process: call ExecuteDiplomacy
H2, H2_BACK = 0x557307FE, 0x55730806    # ExecuteDiplomacy: the send block / its call [ecx+0x60]
H2_VANILLA = bytes.fromhex("8d55d08b45d48b08")
PROC_LO, PROC_HI = 0x55730AF0, 0x55730BA0
EXD_LO, EXD_HI = 0x557302B4, 0x55730868

EXECDIP = 0x557302B4                    # TDiplomacyAIPA.ExecuteDiplomacy(eax self, dl idx)
GETPLAYER = 0x557544D0                  # TPlayerList.GetPlayers(eax list, edx idx)
RELSTATE = 0x55754150                   # TPlayerList.GetDiplomaticRelation(eax list, dl a, cl b) -> al
GETRACE = 0x5574D1F0                    # TRaceList.GetRace(eax list, edx idx)
GETPRV = 0x5574CDFC                     # TRace.GetPlayerRelationValue(eax race, dl player) -> 0..100
CREATEDA = 0x55753828                   # TPlayer.CreateDiplomaticAction(eax, dl type, cl to, [Y]) ret 4
BUSY = 0x557516D0                       # TPlayer.GetBusy(eax) -> al
RANDOM = 0x55701080                     # System.@RandInt thunk (eax n)
LSTRCLR = 0x55701140                    # System.@LStrClr thunk
GAMECELL, SEEDCELL = 0x558FA040, 0x558FB720
SALT_DECIDE, SALT_GIFT = 0x1D1A5EED, 0x2B2B6177

# cave_ed frame: [ebp-4] self, -8 idx, -0xC delta, -0x10 AI player, -0x14 AI index, -0x1C type,
# -0x20 gold, -0x24 mana, -0x28 Y, -0x2C rel, -0x30 race, -0x34 state, -0x38 saved seed, -0x3C mode,
# -0x40 lo, -0x44 span, -0x48 loop Y, -0x4C seeded flag, -0x50 error string, -0x54 count, -0x58 rel(Y),
# -0x5C scratch
SRC_ED = f"""
    push ebp
    mov  ebp, esp
    sub  esp, 0x60
    push ebx
    push esi
    push edi
    mov  [ebp-4], eax
    movzx eax, dl
    mov  [ebp-8], eax
    call L0
L0:
    pop  eax
    sub  eax, L0
    mov  [ebp-0xC], eax
    mov  eax, [ebp-4]
    mov  eax, [eax+0xC]
    mov  eax, [eax+8]
    mov  [ebp-0x10], eax
    movzx ecx, byte ptr [eax+0xA6]
    mov  [ebp-0x14], ecx
    call mkkey
    mov  edx, [ebp-4]
    mov  eax, [edx+0x14]
    and  eax, 0xFFFFFF00
    cmp  eax, ecx
    jne  normal
    and  dword ptr [edx+0x14], 0xFF
    jmp  extras
normal:
    mov  eax, [ebp-4]
    mov  edx, [ebp-8]
    call {EXECDIP:#x}
extras:
    call {CAVE_DECIDE:#x}
    cmp  eax, -1
    je   out
    mov  [ebp-0x1C], eax
    mov  eax, [ebp-0x10]
    call {BUSY:#x}
    test al, al
    jz   send
    call mkkey
    mov  edx, [ebp-4]
    mov  eax, [edx+0x14]
    and  eax, 0xFF
    or   eax, ecx
    mov  [edx+0x14], eax
    dec  byte ptr [edx+0x14]
    jmp  out
send:
    push dword ptr [ebp-0x28]
    mov  ecx, [ebp-8]
    mov  edx, [ebp-0x1C]
    mov  eax, [ebp-0x10]
    call {CREATEDA:#x}
    test eax, eax
    jz   out
    mov  ebx, eax
    mov  edx, [ebp-0x20]
    mov  [ebx+0x18], edx
    mov  edx, [ebp-0x24]
    mov  [ebx+0x1C], edx
    mov  dword ptr [ebp-0x50], 0
    lea  edx, [ebp-0x50]
    mov  eax, ebx
    mov  ecx, [eax]
    call dword ptr [ecx+0x60]
    mov  eax, ebx
    mov  ecx, [eax]
    call dword ptr [ecx+0x2C]
    lea  eax, [ebp-0x50]
    call {LSTRCLR:#x}
out:
    pop  edi
    pop  esi
    pop  ebx
    mov  esp, ebp
    pop  ebp
    ret
mkkey:
    push eax
    mov  ecx, [ebp-0xC]
    mov  ecx, [ecx+{GAMECELL:#x}]
    mov  ecx, [ecx+0x174]
    shl  ecx, 16
    mov  eax, [ebp-8]
    inc  eax
    shl  eax, 8
    and  eax, 0xFF00
    or   ecx, eax
    pop  eax
    ret
"""

# cave_decide: called from cave_ed with its EBP; returns EAX = action type (5, 8, 9) or -1, and fills
# [ebp-0x20] gold, [ebp-0x24] mana, [ebp-0x28] Y.  Clobbers EAX/ECX/EDX only (callees preserve EBX/ESI/EDI).
SRC_DECIDE = f"""
    xor  eax, eax
    mov  [ebp-0x20], eax
    mov  [ebp-0x24], eax
    mov  [ebp-0x4C], eax
    mov  dword ptr [ebp-0x28], -1
    call players
    mov  edx, [ebp-8]
    call {GETPLAYER:#x}
    test eax, eax
    jz   none
    cmp  byte ptr [eax+0xA7], 0
    jne  none
    cmp  byte ptr [eax+0x45], 1
    jne  none
    call players
    mov  edx, [ebp-0x14]
    mov  ecx, [ebp-8]
    call {RELSTATE:#x}
    movzx eax, al
    mov  [ebp-0x34], eax
    cmp  eax, 1
    je   none
    cmp  eax, 3
    je   none
    mov  edx, [ebp-0x10]
    movzx edx, byte ptr [edx+0xA5]
    cmp  edx, 0xFF
    je   none
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{GAMECELL:#x}]
    mov  eax, [eax+0x144]
    call {GETRACE:#x}
    test eax, eax
    jz   none
    mov  [ebp-0x30], eax
    mov  edx, [ebp-8]
    call {GETPRV:#x}
    mov  [ebp-0x2C], eax
    mov  ecx, [ebp-0xC]
    mov  ecx, [ecx+{SEEDCELL:#x}]
    mov  eax, [ecx]
    mov  [ebp-0x38], eax
    mov  edx, [ebp-0xC]
    mov  edx, [edx+{GAMECELL:#x}]
    mov  eax, [edx+0x22C]
    mov  edx, [edx+0x174]
    imul edx, edx, 0x9E37
    add  eax, edx
    mov  edx, [ebp-0x14]
    imul edx, edx, 0x101
    add  eax, edx
    mov  edx, [ebp-8]
    imul edx, edx, 0x1F
    add  eax, edx
    add  eax, {SALT_DECIDE:#x}
    mov  [ecx], eax
    mov  dword ptr [ebp-0x4C], 1
    cmp  dword ptr [ebp-0x2C], 70
    jl   stepB
    cmp  dword ptr [ebp-0x34], 2
    jne  trib_roll
    cmp  dword ptr [ebp-0x2C], 90
    jl   trib_roll
    mov  eax, 100
    call rnd
    cmp  eax, 5
    jge  trib_roll
    mov  eax, 3
    call rnd
    mov  [ebp-0x3C], eax
    mov  dword ptr [ebp-0x40], 100
    mov  dword ptr [ebp-0x44], 151
    call amounts
    jmp  trib_done
trib_roll:
    mov  eax, 1000
    call rnd
    mov  edx, [ebp-0x2C]
    cmp  dword ptr [ebp-0x34], 2
    jne  tr1
    add  edx, edx
tr1:
    cmp  eax, edx
    jge  stepB
    cmp  dword ptr [ebp-0x34], 2
    je   tr_ally
    mov  dword ptr [ebp-0x40], 5
    mov  dword ptr [ebp-0x44], 21
    cmp  dword ptr [ebp-0x2C], 90
    jl   tr2
    mov  dword ptr [ebp-0x40], 10
    mov  dword ptr [ebp-0x44], 41
tr2:
    mov  eax, 2
    call rnd
    mov  [ebp-0x3C], eax
    call amounts
    jmp  trib_done
tr_ally:
    mov  dword ptr [ebp-0x40], 25
    mov  dword ptr [ebp-0x44], 51
    cmp  dword ptr [ebp-0x2C], 90
    jl   tr3
    mov  dword ptr [ebp-0x40], 50
    mov  dword ptr [ebp-0x44], 51
tr3:
    mov  eax, 3
    call rnd
    mov  [ebp-0x3C], eax
    call amounts
trib_done:
    call cap
    mov  eax, [ebp-0x20]
    or   eax, [ebp-0x24]
    jz   stepB_clear
    mov  eax, 5
    jmp  done
stepB_clear:
    xor  eax, eax
    mov  [ebp-0x20], eax
    mov  [ebp-0x24], eax
stepB:
    call players
    mov  edx, [eax]
    call dword ptr [edx+0x54]
    mov  [ebp-0x54], eax
    mov  dword ptr [ebp-0x48], 1
lpY:
    mov  eax, [ebp-0x48]
    cmp  eax, [ebp-0x54]
    jge  none
    cmp  eax, [ebp-0x14]
    je   nextY
    cmp  eax, [ebp-8]
    je   nextY
    call players
    mov  edx, [ebp-0x48]
    call {GETPLAYER:#x}
    test eax, eax
    jz   nextY
    cmp  byte ptr [eax+0x45], 1
    jne  nextY
    mov  eax, [ebp-0x30]
    mov  edx, [ebp-0x48]
    call {GETPRV:#x}
    mov  [ebp-0x58], eax
    cmp  eax, 50
    jge  nextY
    call players
    mov  edx, [ebp-0x14]
    mov  ecx, [ebp-0x48]
    call {RELSTATE:#x}
    cmp  al, 2
    je   nextY
    call players
    mov  edx, [ebp-8]
    mov  ecx, [ebp-0x48]
    call {RELSTATE:#x}
    movzx eax, al
    cmp  eax, 1
    je   nextY
    cmp  eax, 3
    je   nextY
    mov  ecx, 9
    cmp  eax, 2
    jne  sg1
    mov  ecx, 8
sg1:
    mov  [ebp-0x1C], ecx
    mov  dword ptr [ebp-0x5C], 5
    cmp  dword ptr [ebp-0x58], 29
    jg   sg2
    mov  dword ptr [ebp-0x5C], 10
sg2:
    mov  eax, 100
    call rnd
    cmp  eax, [ebp-0x5C]
    jge  nextY
    mov  eax, [ebp-0x2C]
    sub  eax, [ebp-0x58]
    jns  sg3
    xor  eax, eax
sg3:
    cmp  dword ptr [ebp-0x58], 29
    jg   sg4
    lea  eax, [eax+eax*2]
    sar  eax, 1
sg4:
    mov  [ebp-0x5C], eax
    mov  eax, 3
    call rnd
    cmp  eax, 1
    je   sg_m
    jb   sg_g
    mov  eax, [ebp-0x5C]
    mov  edx, eax
    sar  edx, 1
    sub  eax, edx
    mov  [ebp-0x20], eax
    mov  [ebp-0x24], edx
    jmp  sg_c
sg_g:
    mov  eax, [ebp-0x5C]
    mov  [ebp-0x20], eax
    jmp  sg_c
sg_m:
    mov  eax, [ebp-0x5C]
    mov  [ebp-0x24], eax
sg_c:
    call cap
    mov  eax, [ebp-0x48]
    mov  [ebp-0x28], eax
    mov  eax, [ebp-0x1C]
    jmp  done
nextY:
    inc  dword ptr [ebp-0x48]
    jmp  lpY
none:
    mov  eax, -1
done:
    cmp  dword ptr [ebp-0x4C], 0
    je   dn
    mov  ecx, [ebp-0xC]
    mov  ecx, [ecx+{SEEDCELL:#x}]
    mov  edx, [ebp-0x38]
    mov  [ecx], edx
dn:
    ret
rnd:
    call {RANDOM:#x}
    ret
players:
    mov  eax, [ebp-0xC]
    mov  eax, [eax+{GAMECELL:#x}]
    mov  eax, [eax+0x140]
    ret
amounts:
    cmp  dword ptr [ebp-0x3C], 1
    je   am_m
    mov  eax, [ebp-0x44]
    call rnd
    add  eax, [ebp-0x40]
    mov  [ebp-0x20], eax
am_m:
    cmp  dword ptr [ebp-0x3C], 0
    je   am_x
    mov  eax, [ebp-0x44]
    call rnd
    add  eax, [ebp-0x40]
    mov  [ebp-0x24], eax
am_x:
    ret
cap:
    mov  ecx, [ebp-0x10]
    mov  eax, [ecx+0xC4]
    sar  eax, 1
    jns  cp1
    xor  eax, eax
cp1:
    cmp  [ebp-0x20], eax
    jle  cp2
    mov  [ebp-0x20], eax
cp2:
    mov  ecx, [ecx+0x54]
    mov  eax, [ecx+0x24]
    sar  eax, 1
    jns  cp3
    xor  eax, eax
cp3:
    cmp  [ebp-0x24], eax
    jle  cp4
    mov  [ebp-0x24], eax
cp4:
    ret
"""

# cave_gift: jumped to from H2 inside ExecuteDiplomacy's frame (EBP = its frame, [ebp-0x2C] = the
# action, EDI = the AIPA).  Saves every register; replays the 8 displaced bytes.
SRC_GIFT = f"""
    pushad
    sub  esp, 0x20
    call G0
G0:
    pop  ebx
    sub  ebx, G0
    mov  esi, [ebp-0x2C]
    mov  al, [esi+0x13]
    cmp  al, 1
    je   g_go
    cmp  al, 2
    jne  g_out
g_go:
    mov  eax, [edi+0xC]
    mov  eax, [eax+8]
    mov  [esp], eax
    movzx edx, byte ptr [eax+0xA5]
    cmp  edx, 0xFF
    je   g_out
    mov  eax, [ebx+{GAMECELL:#x}]
    mov  eax, [eax+0x144]
    call {GETRACE:#x}
    test eax, eax
    jz   g_out
    movsx edx, byte ptr [esi+0x11]
    call {GETPRV:#x}
    mov  [esp+8], eax
    mov  ecx, [ebx+{SEEDCELL:#x}]
    mov  eax, [ecx]
    mov  [esp+4], eax
    mov  edx, [ebx+{GAMECELL:#x}]
    mov  eax, [edx+0x22C]
    mov  edx, [edx+0x174]
    imul edx, edx, 0x9E37
    add  eax, edx
    mov  edx, [esp]
    movzx edx, byte ptr [edx+0xA6]
    imul edx, edx, 0x101
    add  eax, edx
    movsx edx, byte ptr [esi+0x11]
    imul edx, edx, 0x1F
    add  eax, edx
    add  eax, {SALT_GIFT:#x}
    mov  [ecx], eax
    mov  eax, 200
    call {RANDOM:#x}
    cmp  eax, [esp+8]
    jge  g_rest
    mov  eax, 3
    call {RANDOM:#x}
    mov  [esp+0xC], eax
    xor  eax, eax
    mov  [esp+0x10], eax
    mov  [esp+0x14], eax
    cmp  dword ptr [esp+0xC], 1
    je   g_m
    mov  eax, 50
    call {RANDOM:#x}
    inc  eax
    mov  [esp+0x10], eax
g_m:
    cmp  dword ptr [esp+0xC], 0
    je   g_cap
    mov  eax, 50
    call {RANDOM:#x}
    inc  eax
    mov  [esp+0x14], eax
g_cap:
    mov  ecx, [esp]
    mov  eax, [ecx+0xC4]
    sar  eax, 1
    jns  gc1
    xor  eax, eax
gc1:
    cmp  [esp+0x10], eax
    jle  gc2
    mov  [esp+0x10], eax
gc2:
    mov  ecx, [ecx+0x54]
    mov  eax, [ecx+0x24]
    sar  eax, 1
    jns  gc3
    xor  eax, eax
gc3:
    cmp  [esp+0x14], eax
    jle  gc4
    mov  [esp+0x14], eax
gc4:
    mov  eax, [esp+0x10]
    mov  [esi+0x18], eax
    mov  eax, [esp+0x14]
    mov  [esi+0x1C], eax
g_rest:
    mov  ecx, [ebx+{SEEDCELL:#x}]
    mov  eax, [esp+4]
    mov  [ecx], eax
g_out:
    add  esp, 0x20
    popad
    lea  edx, [ebp-0x30]
    mov  eax, [ebp-0x2C]
    mov  ecx, [eax]
    jmp  {H2_BACK:#x}
"""


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def caves():
    return [("cave_ed", CAVE_ED, asm(SRC_ED, CAVE_ED)),
            ("cave_decide", CAVE_DECIDE, asm(SRC_DECIDE, CAVE_DECIDE)),
            ("cave_gift", CAVE_GIFT, asm(SRC_GIFT, CAVE_GIFT))]


CAVES = caves()
HOOKS = [(H1, call_to(H1, EXECDIP), call_to(H1, CAVE_ED)),
         (H2, H2_VANILLA, P.jmp_to(H2, CAVE_GIFT, 8))]

if __name__ == "__main__":
    run("build_ai_diplomacy", HOOKS, CAVES, SLOT,
        [(H1, H1 + 5, PROC_LO, PROC_HI), (H2, H2 + 8, EXD_LO, EXD_HI)])
