#!/usr/bin/env python
r"""
build_map_clouds.py -- four map clouds beside Poison Cloud: Dust Storm, Snowstorm, Holy Cloud, Death
Cloud.  AoWEPACK.dpl.  Records: build_map_clouds_hss.py (Release.hss).  Art: build_map_clouds_art.py.
Ported from Inioch's AoWx 1.37.426/433 (Sandstorm, Snowstorm, Holy Cloud, Death Cloud), rebuilt to the
owner's rulings of 2026-11-22 (side-session-notes/local_09e6d281-.../map-clouds-rulings-2026-11-22.md).

THE CLOUDS  Map structures of vanilla's Poison Cloud class (TPoisonCloud / TPoisonCloudResource,
  ClassIDs 0x2123F / 0x21240): placed in the editor, optionally Moveable (drifts each turn) and with a
  Day(s) active limit, exactly as Poison Cloud.  A cloud strikes every army in it at the start of each
  turn (UpdateCloud -> TriggerDamage) and an army that moves in (msg 0x1142 -> ArmyPlaced), through
  storm type 6 (TArmy.IncommingStorm -> TAbstractUnit.ExecuteStormDamage per unit).
      cloud        strike    damage    spares                    side effect (rolls vs RES, see below)
      Poison Cloud 14 / 2    Poison    -                         Poisoned        (vanilla, unchanged)
      Dust Storm   12 / 2    Physical  Azracs (race 1)           -
      Snowstorm    12 / 2    Cold      Frostlings (race 3)       -
      Holy Cloud   10 / 4    Holy      all but Evil / Pure Evil  Vertigo (0x40)
      Death Cloud  10 / 4    Death     all but Good / Pure Good  Cursed  (0x20)
  Strike = AoWx's numbers doubled (owner).  Immunity to the damage type spares a unit through the
  engine's own ExecuteDamageRole.  Side effects go through TAbstractUnit.ExecuteDamageEffects, which
  build_stormeffectroll.py makes roll against Resistance.  Pestilence's cloud is a Poison Cloud.

THE KIND  The cloud's resource guid ([cloud+8] = resource, [res+0xC] = guid, tag 1) decides it; each
  kind has a surface and an underground record, on AoWx's own guids so maps carry between the mods:
      kind 1 Dust Storm  0x00F6C861 / 0x0D7D578E      kind 3 Holy Cloud  0x0B0C2C7B / 0x0EE6640C
      kind 2 Snowstorm   0x00D95D9A / 0x088FA6AE      kind 4 Death Cloud 0x0107BC12 / 0x0E6729A7
  Any other resource (Poison Cloud 0x0FF2FE49, nil) is kind 0 = vanilla.  The storm type stays 6, so
  every type-indexed table stays in range; the kind rides in BSS byte KIND 0x558FAC08 (AoWx's design),
  set by three call wrappers around the cloud's own calls and put back to its previous value after
  each (nesting-safe).  Every reader also requires storm type 6, so other storms never see it.

HOOKS (bytes before: all vanilla except fx, the live Death/Divine dispatch; --undo restores them)
  TPoisonCloud
    0x557CAF57  UpdateCloud's `call TriggerDamage`          -> W_TRIG (sets KIND around the call)
    0x557CAC7D  MapFieldMsgProc's `call ArmyPlaced`          -> W_ARMY
    0x557CAA91  CanMoveOver's `call CanDoDamage`             -> W_CAN
    0x557CAAD3  CanDoDamage's `call [edx+0xEC] / test al,0x10 / jne` (10 B) -> C_CD: a unit the cloud
                cannot hurt (immune to its damage type, or a spared race/alignment) is safe; the
                Flying test after it is vanilla's.  CanMoveOver is the path finder's question, so armies
                (the computer's included) route around a cloud that can hurt one of their units.
    0x557CAC8B  MapFieldMsgProc's msg 0x1120 (army placement / warp hazard) `mov eax,[ebx+8] /
                mov eax,[eax+0x1C]` (6 B) -> C_HAZ: the army-wide immunity bit tested is the kind's
                damage type (vanilla tests Poison for every cloud).  Kind from the cloud directly.
  TPoisonCloudResource VMT +0x54 ResourceEditName, cell 0x557CA834 (.reloc kept) -> C_EN: a kind 1-4
                resource names itself by its own tag 6 ([res+0x30]) in the editor; others as vanilla.
  TAbstractUnit.ExecuteStormDamage
    0x55780668  entry (7 B prologue) -> C_ESD: type 6 with KIND set and a spared unit -> return 0.
    0x55780746  jump-table cell 6 (.reloc kept), was 0x55780786 -> C_STR: KIND 1-2 ATK 12 DMG 2,
                KIND 3-4 ATK 10 DMG 4; KIND 0 -> 0x55780786 (Poison Cloud's live 14 / 2).
    0x557807AB  `lea eax,[esp+8] / mov cl,2` (6 B, after the StormDamageType read) -> C_DT: the
                kind's damage type in DL (7 Physical, 1 Cold, 6 Holy, 5 Death).
    0x557807EB  `mov al,[esp] / cmp al,2` (5 B, the side-effect dispatch) -> C_FX: KIND 1-2 none,
                3 DX=0x40, 4 DX=0x20, then vanilla's call ExecuteDamageEffects at 0x5578080F.
  TArmy.IncommingStorm
    0x55790532  `mov edx,[ebp-0x18] / mov eax,[ebx+0x20]` (6 B, after both TStormTypeRStr names; also
                build_acid_storm.py's NAME_DONE and build_meteor_storm.py's return point) -> C_NM: type 6
                with KIND set: the event log's title [log+0x1C] and its line are the kind's name
                (vanilla: "Pestilence cloud").
    0x557905A9  `mov eax,[ebx+0x2C] / call TByteList.Add` (8 B) -> C_LDT: the per-unit damage type the
                log keeps is the kind's.
  Interior jumps: none into any hook range (checked on every run).

CAVES  slot 0x558E6800-0x558E6FFF, exclusive; entries pinned (re-tune in place):
  C_KIND 0x558E6800 kobj (EAX = cloud -> EAX = kind) falls into kres (EAX = resource -> kind);
  W_TRIG 0x558E6880, W_ARMY 0x558E68C0, W_CAN 0x558E6900, C_ESD 0x558E6940, C_STR 0x558E69E0,
  C_DT 0x558E6A20, C_FX 0x558E6A80, C_NM 0x558E6AE0 (+ four 32-byte AnsiString literals, refcount -1),
  C_LDT 0x558E6BC0, C_CD 0x558E6C20, C_HAZ 0x558E6D20, C_EN 0x558E6DA0.
  PIC: rel32 branches and calls; KIND and the names through one call/pop anchor per routine.
  BSS 0x558FAC08 (one byte, in the clear gap 0x558FAC04..0x558FAF1F; nothing in the file addresses it
  before this script, checked on every run).  Nothing runs at package init.

RNG: none.  The cloud's drift (UpdateCloud, P1 TAoWHSMap.Random) and IncommingStorm's P1 reseed are
  vanilla's; the side-effect rolls are build_stormeffectroll.py's existing HitRole calls.

Couplings
  * build_acid_storm.py (type 7) and build_meteor_storm.py (type 0) hook other bytes of the same three
    functions; each script can be undone alone.  Their name caves resume at 0x55790532, this hook.
  * The Death/Divine dispatch at 0x557807EB.. is an older edit (04-spells-modded.md, build_relocfix.py's
    register); C_FX replays its first two instructions, so re-check this script if that dispatch moves.
  * build_stormeffectroll.py rolls the Vertigo / Cursed effects; without it they always land.
  * build_map_clouds_hss.py's records carry the guids above; build_map_clouds_art.py their art.

Launched 2026-11-22 from a hidden copy (Wine, AoWEPACK rebased): AoWz.exe to the main menu, AoWzEd.exe to its
main window, no error.  Not tested in game (owner's rule 2026-11-22: launch only).  Unproven: the strike, spares and effects in
a real turn, the editor names, routing around a cloud, and the event-log lines.

    python build_scripts/build_map_clouds.py            dry run + state
    python build_scripts/build_map_clouds.py --apply
    python build_scripts/build_map_clouds.py --undo
    python build_scripts/build_map_clouds.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aowepack_patch as P
from aowepack_patch import run, asm
from piccave import pic, ansistr

SLOT = (0x558E6800, 0x558E7000)
KIND = 0x558FAC08

# (kind, name, surface guid, underground guid, ATK, DMG, damage type, spared race / alignment rule)
CLOUDS = [
    (1, "Dust Storm",  0x00F6C861, 0x0D7D578E, 12, 2, 7),
    (2, "Snowstorm",   0x00D95D9A, 0x088FA6AE, 12, 2, 1),
    (3, "Holy Cloud",  0x0B0C2C7B, 0x0EE6640C, 10, 4, 6),
    (4, "Death Cloud", 0x0107BC12, 0x0E6729A7, 10, 4, 5),
]
RACE_AZRAC, RACE_FROSTLING = 1, 3
AL_EVIL, AL_PUREEVIL, AL_GOOD = 4, 5, 1
IMM_BIT = {0: 0x10, 1: 0x80, 2: 0x02, 3: 0x40, 4: 0x20}      # GetImmunityTypes bits (dt ordinal bits)
EFFECT = {3: 0x40, 4: 0x20}                                  # ExecuteDamageEffects: Vertigo, Cursed
assert CLOUDS[0][4:6] == (12, 2) and CLOUDS[1][4:6] == (12, 2)
assert CLOUDS[2][4:6] == (10, 4) and CLOUDS[3][4:6] == (10, 4)

# engine
TRIGGER, ARMYPLACED, CANDODAMAGE = 0x557CAB88, 0x557CAB08, 0x557CAAB0
LSTRASG, BYTELIST_ADD, ARMY_IMMUNITY = 0x55701150, 0x55702EFC, 0x5578D82C
EDITNAME = 0x557CAFC4
VT_RACE, VT_ALIGN, VT_IMMUNE = 0xA4, 0xFC, 0xEC
# return points
ESD_BODY, STR_POISON, STR_JOIN = 0x5578066F, 0x55780786, 0x55780796
DT_BACK, FX_BACK, FX_CALL, FX_NONE = 0x557807B1, 0x557807F0, 0x5578080F, 0x55780816
NM_BACK, LDT_BACK = 0x55790538, 0x557905B1
CD_FLY, CD_SAFE = 0x557CAADD, 0x557CAAF0
HAZ_OUT = 0x557CACC7

E = dict(C_KIND=0x558E6800, W_TRIG=0x558E6880, W_ARMY=0x558E68C0, W_CAN=0x558E6900,
         C_ESD=0x558E6940, C_STR=0x558E69E0, C_DT=0x558E6A20, C_FX=0x558E6A80, C_NM=0x558E6AE0,
         C_LDT=0x558E6BC0, C_CD=0x558E6C20, C_HAZ=0x558E6D20, C_EN=0x558E6DA0, END=0x558E6E00)
KOBJ = E["C_KIND"]


def kind_src():
    """kobj: EAX = cloud -> EAX = kind; kres (KRES): EAX = resource -> kind.  EAX only."""
    rows = []
    for k, _n, gs, gu, *_ in CLOUDS:
        rows.append(f"cmp eax, {gs:#x}\n        je kd{k}\n        cmp eax, {gu:#x}\n        je kd{k}")
    outs = "\n".join(f"    kd{k}:\n        mov eax, {k}\n        ret" for k, *_ in CLOUDS)
    return f"""
    kobj:
        test eax, eax
        je   kd0
        mov  eax, dword ptr [eax + 8]
    kres:
        test eax, eax
        je   kd0
        mov  eax, dword ptr [eax + 0xc]
        {chr(10).join('        ' + r for r in rows)}
    kd0:
        xor  eax, eax
        ret
{outs}
    """


KRES = KOBJ + len(asm("test eax, eax\n je 0x%x\n mov eax, dword ptr [eax + 8]" % (KOBJ + 0x40), KOBJ))


def wrapper(va, target):
    """Set KIND for the cloud in EAX around `call target` (EDX passes through), then restore it."""
    src = f"""
        push eax
        {{ANC}}
        movzx eax, byte ptr [ecx + {{KIND}}]
        xchg eax, dword ptr [esp]
        push eax
        call {KOBJ:#x}
        mov  byte ptr [ecx + {{KIND}}], al
        pop  eax
        push ecx
        call {target:#x}
        pop  ecx
        pop  edx
        mov  byte ptr [ecx + {{KIND}}], dl
        ret
    """
    return pic(src, va, "ecx", {"KIND": KIND})


def c_esd(va):
    """ExecuteStormDamage entry: EAX = unit, DL = storm type, ECX = distance."""
    src = f"""
        cmp  dl, 6
        jne  e_go
        push eax
        push ecx
        push edx
        {{ANC}}
        movzx ecx, byte ptr [ecx + {{KIND}}]
        test ecx, ecx
        je   e_back
        mov  eax, dword ptr [esp + 8]
        mov  edx, dword ptr [eax]
        push ecx
        cmp  ecx, 2
        ja   e_al
        call dword ptr [edx + {VT_RACE:#x}]
        pop  ecx
        movzx eax, al
        cmp  ecx, 1
        jne  e_snow
        cmp  eax, {RACE_AZRAC}
        je   e_skip
        jmp  e_back
    e_snow:
        cmp  eax, {RACE_FROSTLING}
        je   e_skip
        jmp  e_back
    e_al:
        call dword ptr [edx + {VT_ALIGN:#x}]
        pop  ecx
        movzx eax, al
        cmp  ecx, 3
        jne  e_death
        cmp  eax, {AL_EVIL}
        jb   e_skip
        cmp  eax, {AL_PUREEVIL}
        ja   e_skip
        jmp  e_back
    e_death:
        cmp  eax, {AL_GOOD}
        ja   e_skip
    e_back:
        pop  edx
        pop  ecx
        pop  eax
    e_go:
        push ebx
        push esi
        push edi
        push ebp
        add  esp, -0xc
        jmp  {ESD_BODY:#x}
    e_skip:
        pop  edx
        pop  ecx
        pop  eax
        xor  eax, eax
        ret
    """
    return pic(src, va, "ecx", {"KIND": KIND})


def c_str(va):
    """Jump-table case 6 (EAX = 6, BL = the x4 flag, EDI = unit): the strike in EBP (ATK), ESI (DMG)."""
    a12, d12 = CLOUDS[0][4], CLOUDS[0][5]
    a10, d10 = CLOUDS[2][4], CLOUDS[2][5]
    src = f"""
        {{ANC}}
        movzx ecx, byte ptr [ecx + {{KIND}}]
        test ecx, ecx
        je   {STR_POISON:#x}
        cmp  ecx, 2
        ja   s_hd
        mov  ebp, {a12}
        mov  esi, {d12}
        jmp  {STR_JOIN:#x}
    s_hd:
        mov  ebp, {a10}
        mov  esi, {d10}
        jmp  {STR_JOIN:#x}
    """
    return pic(src, va, "ecx", {"KIND": KIND})


def dtype_chain(lbl):
    """ECX = kind 1-4 -> DL = its damage type; falls out at `{lbl}_out`."""
    out = []
    for k, _n, _gs, _gu, _a, _d, dt in CLOUDS[:-1]:
        out.append(f"cmp ecx, {k}\n        jne {lbl}_n{k}\n        mov dl, {dt}\n        jmp {lbl}_out\n    {lbl}_n{k}:")
    out.append(f"mov dl, {CLOUDS[-1][6]}\n    {lbl}_out:")
    return "\n        ".join(out)


def c_dt(va):
    """After `mov dl, StormDamageType[type]` (EAX = type): DL = the kind's damage type."""
    src = f"""
        cmp  al, 6
        jne  t_back
        {{ANC}}
        movzx ecx, byte ptr [ecx + {{KIND}}]
        test ecx, ecx
        je   t_back
        {dtype_chain("t")}
    t_back:
        lea  eax, [esp + 8]
        mov  cl, 2
        jmp  {DT_BACK:#x}
    """
    return pic(src, va, "ecx", {"KIND": KIND})


def c_fx(va):
    """The side-effect dispatch (EDI = unit, ESI = damage > 0, [esp] = type)."""
    src = f"""
        mov  al, byte ptr [esp]
        cmp  al, 6
        jne  f_back
        {{ANC}}
        movzx ecx, byte ptr [ecx + {{KIND}}]
        test ecx, ecx
        je   f_back
        cmp  ecx, 3
        jb   {FX_NONE:#x}
        mov  dx, {EFFECT[3]:#x}
        je   {FX_CALL:#x}
        mov  dx, {EFFECT[4]:#x}
        jmp  {FX_CALL:#x}
    f_back:
        cmp  al, 2
        jmp  {FX_BACK:#x}
    """
    return pic(src, va, "ecx", {"KIND": KIND})


def names_tail():
    out = b""
    for _k, n, *_ in CLOUDS:
        s = ansistr(n)
        assert len(s) <= 32
        out += s + b"\0" * (32 - len(s))
    return out


def c_nm(va):
    """IncommingStorm after both TStormTypeRStr names: EBX = TArmyEventLog, [ebp-1] = type."""
    src = f"""
        cmp  byte ptr [ebp - 1], 6
        jne  n_back
        {{ANC}}
        movzx eax, byte ptr [ecx + {{KIND}}]
        test eax, eax
        je   n_back
        dec  eax
        shl  eax, 5
        lea  edx, [ecx + eax + {{NAMES}}]
        push edx
        lea  eax, [ebx + 0x1c]
        call {LSTRASG:#x}
        pop  edx
        lea  eax, [ebp - 0x18]
        call {LSTRASG:#x}
    n_back:
        mov  edx, dword ptr [ebp - 0x18]
        mov  eax, dword ptr [ebx + 0x20]
        jmp  {NM_BACK:#x}
    """
    return pic(src, va, "ecx", {"KIND": KIND, "NAMES": ("TAIL", 8)}, names_tail())


def c_ldt(va):
    """IncommingStorm's per-unit damage type list: DL = StormDamageType[type] -> the kind's."""
    src = f"""
        cmp  byte ptr [ebp - 1], 6
        jne  l_back
        {{ANC}}
        movzx ecx, byte ptr [ecx + {{KIND}}]
        test ecx, ecx
        je   l_back
        {dtype_chain("l")}
    l_back:
        mov  eax, dword ptr [ebx + 0x2c]
        call {BYTELIST_ADD:#x}
        jmp  {LDT_BACK:#x}
    """
    return pic(src, va, "ecx", {"KIND": KIND})


def c_cd(va):
    """CanDoDamage per unit: EAX = ESI = unit, EDX = its VMT.  Safe -> CD_SAFE, else vanilla's Flying
    test at CD_FLY."""
    src = f"""
        call dword ptr [edx + {VT_IMMUNE:#x}]
        mov  edx, eax
        {{ANC}}
        movzx ecx, byte ptr [ecx + {{KIND}}]
        test ecx, ecx
        jne  c_k1
        test dl, {IMM_BIT[0]:#x}
        jne  {CD_SAFE:#x}
        jmp  {CD_FLY:#x}
    c_k1:
        cmp  ecx, 1
        jne  c_k2
        test dl, {IMM_BIT[1]:#x}
        jne  {CD_SAFE:#x}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + {VT_RACE:#x}]
        cmp  al, {RACE_AZRAC}
        je   {CD_SAFE:#x}
        jmp  {CD_FLY:#x}
    c_k2:
        cmp  ecx, 2
        jne  c_k3
        test dl, {IMM_BIT[2]:#x}
        jne  {CD_SAFE:#x}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + {VT_RACE:#x}]
        cmp  al, {RACE_FROSTLING}
        je   {CD_SAFE:#x}
        jmp  {CD_FLY:#x}
    c_k3:
        cmp  ecx, 3
        jne  c_k4
        test dl, {IMM_BIT[3]:#x}
        jne  {CD_SAFE:#x}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + {VT_ALIGN:#x}]
        cmp  al, {AL_EVIL}
        jb   {CD_SAFE:#x}
        cmp  al, {AL_PUREEVIL}
        ja   {CD_SAFE:#x}
        jmp  {CD_FLY:#x}
    c_k4:
        test dl, {IMM_BIT[4]:#x}
        jne  {CD_SAFE:#x}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + {VT_ALIGN:#x}]
        cmp  al, {AL_GOOD}
        ja   {CD_SAFE:#x}
        jmp  {CD_FLY:#x}
    """
    return pic(src, va, "ecx", {"KIND": KIND})


def c_haz():
    """msg 0x1120 in TPoisonCloud.MapFieldMsgProc: ESI = the cloud, EBX = the message."""
    rows = "\n".join(f"        cmp eax, {k}\n        jne h_n{k}\n        mov cl, {IMM_BIT[k]:#x}\n"
                     f"        jmp h_go\n    h_n{k}:" for k in (1, 2, 3, 4))
    return f"""
        mov  eax, esi
        call {KOBJ:#x}
        mov  cl, {IMM_BIT[0]:#x}
{rows}
    h_go:
        push ecx
        mov  eax, dword ptr [ebx + 8]
        mov  eax, dword ptr [eax + 0x1c]
        mov  dl, 0xff
        call {ARMY_IMMUNITY:#x}
        pop  ecx
        test al, cl
        jne  {HAZ_OUT:#x}
        mov  dword ptr [ebx + 0x1c], 1
        jmp  {HAZ_OUT:#x}
    """


def c_en():
    """TPoisonCloudResource.ResourceEditName(EAX = resource, EDX = var Result)."""
    return f"""
        push eax
        call {KRES:#x}
        test eax, eax
        pop  eax
        je   {EDITNAME:#x}
        mov  ecx, dword ptr [eax + 0x30]
        test ecx, ecx
        je   {EDITNAME:#x}
        mov  eax, edx
        mov  edx, ecx
        jmp  {LSTRASG:#x}
    """


def pad(b):
    while len(b) % 4:
        b += b"\x90"
    return b


CAVES = [
    ("C_KIND", E["C_KIND"], pad(asm(kind_src(), E["C_KIND"]))),
    ("W_TRIG", E["W_TRIG"], wrapper(E["W_TRIG"], TRIGGER)),
    ("W_ARMY", E["W_ARMY"], wrapper(E["W_ARMY"], ARMYPLACED)),
    ("W_CAN", E["W_CAN"], wrapper(E["W_CAN"], CANDODAMAGE)),
    ("C_ESD", E["C_ESD"], c_esd(E["C_ESD"])),
    ("C_STR", E["C_STR"], c_str(E["C_STR"])),
    ("C_DT", E["C_DT"], c_dt(E["C_DT"])),
    ("C_FX", E["C_FX"], c_fx(E["C_FX"])),
    ("C_NM", E["C_NM"], c_nm(E["C_NM"])),
    ("C_LDT", E["C_LDT"], c_ldt(E["C_LDT"])),
    ("C_CD", E["C_CD"], c_cd(E["C_CD"])),
    ("C_HAZ", E["C_HAZ"], pad(asm(c_haz(), E["C_HAZ"]))),
    ("C_EN", E["C_EN"], pad(asm(c_en(), E["C_EN"]))),
]
_order = [n for n, _v, _b in CAVES] + ["END"]
for _i, (_n, _va, _b) in enumerate(CAVES):
    assert _va + len(_b) <= E[_order[_i + 1]], "%s overruns its pinned room (%d B)" % (_n, len(_b))
assert E["END"] <= SLOT[1]


def rel(src, dst, op=0xE8):
    return bytes([op]) + struct.pack("<i", dst - (src + 5))


def jmp_hook(src, dst, n):
    return rel(src, dst, 0xE9) + b"\x90" * (n - 5)


# (va, bytes before, bytes installed)
HOOKS = [
    (0x557CAF57, rel(0x557CAF57, TRIGGER), rel(0x557CAF57, E["W_TRIG"])),
    (0x557CAC7D, rel(0x557CAC7D, ARMYPLACED), rel(0x557CAC7D, E["W_ARMY"])),
    (0x557CAA91, rel(0x557CAA91, CANDODAMAGE), rel(0x557CAA91, E["W_CAN"])),
    (0x557CAAD3, bytes.fromhex("ff92ec000000a8107513"), jmp_hook(0x557CAAD3, E["C_CD"], 10)),
    (0x557CAC8B, bytes.fromhex("8b43088b401c"), jmp_hook(0x557CAC8B, E["C_HAZ"], 6)),
    (0x557CA834, struct.pack("<I", EDITNAME), struct.pack("<I", E["C_EN"])),
    (0x55780668, bytes.fromhex("5356575583c4f4"), jmp_hook(0x55780668, E["C_ESD"], 7)),
    (0x55780746, struct.pack("<I", STR_POISON), struct.pack("<I", E["C_STR"])),
    (0x557807AB, bytes.fromhex("8d442408b102"), jmp_hook(0x557807AB, E["C_DT"], 6)),
    (0x557807EB, bytes.fromhex("8a04243c02"), jmp_hook(0x557807EB, E["C_FX"], 5)),
    (0x55790532, bytes.fromhex("8b55e88b4320"), jmp_hook(0x55790532, E["C_NM"], 6)),
    (0x557905A9, bytes.fromhex("8b432c") + rel(0x557905AC, BYTELIST_ADD), jmp_hook(0x557905A9, E["C_LDT"], 8)),
]
RELOC_OK = (0x557CA834, 0x55780746)
INTERIOR = [  # (lo, hi, function lo, function hi)
    (0x557CAAD3, 0x557CAADD, 0x557CAAB0, 0x557CAB05),
    (0x557CAC8B, 0x557CAC91, 0x557CAC3C, 0x557CACCA),
    (0x55780668, 0x5578066F, 0x55780668, 0x5578072E),
    (0x557807AB, 0x557807B1, 0x5578074A, 0x55780838),
    (0x557807EB, 0x557807F0, 0x5578074A, 0x55780838),
    (0x55790532, 0x55790538, 0x557904B4, 0x55790608),
    (0x557905A9, 0x557905B1, 0x557904B4, 0x55790608),
]


def checks():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    d = open(P.TARGET, "rb").read()
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for n, va, blob in CAVES:
        code = blob[:-128] if n == "C_NM" else blob
        code = code.rstrip(b"\x90")
        got = sum(i.size for i in md.disasm(code, va))
        assert got == len(code), "%s does not disassemble cleanly" % n
    kb = CAVES[0][2]
    assert kb[:2] == b"\x85\xc0" and kb[4:7] == b"\x8b\x40\x08" and kb[KRES - KOBJ:KRES - KOBJ + 2] == b"\x85\xc0", \
        "kres is not where KRES says"
    # the BSS byte: nothing else in the file addresses it (our caves reach it through anchors only)
    zo, zh = P.va2off(d, SLOT[0]), P.va2off(d, SLOT[1])
    outside = d[:zo] + d[zh:]
    if struct.pack("<I", KIND) in outside:
        sys.exit("ABORT: something else addresses BSS %08X" % KIND)
    # the class and the slots this script relies on
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    cn = P.va2off(d, u(0x557CA640 - 0x20))
    assert d[cn + 1:cn + 1 + d[cn]] == b"TPoisonCloud", "TPoisonCloud's VMT moved"
    assert u(0x557CA640 + 0xD4) == 0x557CAA68 and u(0x557CA640 + 0xCC) == 0x557CAC3C
    jt = [u(0x5578072E + 4 * i) for i in range(7)]
    assert jt[1:6] == [0x5578077A, 0x55780762, 0x5578076E, 0x5578074A, 0x55780756], \
        "ExecuteStormDamage's jump table changed: %s" % " ".join("%08X" % v for v in jt)
    o = P.va2off(d, STR_POISON)
    print("  Poison Cloud's own strike (case 6 @%08X): %s" % (STR_POISON, d[o:o + 10].hex(" ")))
    for k, n, gs, gu, a, dm, dt in CLOUDS:
        print("  kind %d %-11s guids %08X / %08X  ATK %d DMG %d  damage type %d" % (k, n, gs, gu, a, dm, dt))


if __name__ == "__main__":
    checks()
    run("build_map_clouds -- Dust Storm, Snowstorm, Holy Cloud, Death Cloud", HOOKS, CAVES, SLOT,
        INTERIOR, reloc_ok=RELOC_OK)
