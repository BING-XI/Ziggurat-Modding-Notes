#!/usr/bin/env python
r"""
build_mentor.py -- Mentor (ability 0x86).  AoWEPACK.dpl only.  Owner's design 2026-11-05.

THE ABILITY
    A unit (never a hero) holds Mentor exactly while its experience is at the 200 cap.  On the
    world map it is clickable when its party holds another unit below 200 experience.  The click
    opens the vanilla "Select unit for X" picker (Healing's) on the party; the chosen unit gains
    GAIN experience and the mentor loses COST.  Below 200 the mentor no longer holds the ability;
    it regains it on reaching 200.  Movement is neither needed nor spent (owner, 2026-11-06):
    losing Mentor on use already limits how often a unit teaches.  A mentor that earns COST back
    in the same turn can teach again.
    Refused, as a guard, if the drop would take the mentor below the heroic line (tier x HEROIC);
    with tiers 1-4 and HEROIC 30 that line is at most 120, under 200 - COST.
    Valid pupils: a TUnit (no hero, no leader) in the same party, below 200, not the mentor.
    Mentor is human-only: nothing in the AI posts THealingTE (its one creator is the picker).

WIRING
    R  0x557BCB9E  `call RegisterAbility` (in RegisterPassiveAbilities) -> cave_reg: replays it,
       registers Mentor through CreateEnhancementAbility (mask 0: never offered, assignable or on
       items -- the bit is set only by cave_xp), then GetMem's one block holding two run-time VMT
       copies:
         block+0x000  TEnhancementAbility  VMT-0x40 .. +0x10C, parent -> TEnhancementAbility
                      +0x98 GetControlType -> cave_gct, +0xB4 Activate -> cave_act
         block+0x14C  THealingUnitSelector VMT-0x40 .. +0x18,  parent -> THealingUnitSelector
                      +0x04 CanSelectUnit -> cave_cansel, +0x10 Select -> cave_select
       so the picker's class is the ability's own VMT + SEL_OFF and needs no global.
    X  0x557828C5  TUnit.SetExperience's clamp (13 B, `cmp edi,0xC8 / jle / mov edi,0xC8`) ->
       cave_xp: the same clamp, then the Mentor bit := (new XP >= 200) through the unit's own
       GetAbSet/SetAbSet (+0x4C/+0x50).  SetExperience ends in Changed (+0x90), which refreshes.
       Every XP source passes here (kills, Drillmaster, Arena, Warmonger, a mentor's lesson), and
       it runs on every peer, so the bit needs no event of its own.
    T  0x5576C701  THealingTE.Execute's `call TTokenEvent.Execute` -> cave_te: the original, then
       an event whose two owner bytes both read 01xxxxxx is a lesson -> mentor_exec, and Execute
       leaves through its own epilogue 0x5576C85F with mentor_exec's result.
       Vanilla owner bytes are 0..15 (or 0xFF), so a heal never matches; a lesson that reached an
       un-hooked Execute fails its owner test and returns 2, as for a vanished unit.

THE PICKER (cave_act, cave_cansel, cave_select)
    cave_act is THealingAbility.Activate without the resource strings: CanActivate (TAbility's:
    GetControlType bit 0), a TUnitSelectorAAI carrying the ability id and the unit id, a selector
    of our VMT copy titled TITLE, Setup(unit, army), TriggerNotifyEvents on map+0x1E4 (the exe's
    TheMapActivateAbility shows the generic unit list for any id but 0x34 / 0x7D).  Refused ->
    `err` := REFUSE, which TUnitWindow.UseAbility shows (a double-click skips GetControlType).
    cave_select is THealingUnitSelector.Select: the mentor by [sel+0x18], its player not busy,
    the first ticked unit, a THealingTE (+0x10 mentor id, +0x14 its owner | 0x40, +0x18 pupil
    id, +0x1C its owner | 0x40) to the mentor player's token control.  Reusing the vanilla event
    class keeps the wire and replay format: ReadWrite serialises both owner bytes whole.

THE LESSON (mentor_exec, every peer)
    Both units found, owners match (2 otherwise, as Healing); then, re-checked here because the
    picker ran on one machine: different units, both TUnit, same party, mentor_can(mentor),
    pupil_ok(pupil).  Then mentor SetExperience(xp - COST) -- cave_xp drops the bit --, pupil
    SetExperience(xp + GAIN) (the clamp holds it at 200; reaching 200 grants it Mentor).
    Result 1.

RNG   none: no draw anywhere; the lesson is a token event, so every peer applies the same change.
      rng_audit.py has nothing to own here.

Slot: 0x558D4000-0x558D47FF, exclusive.  PIC throughout (call/pop anchors, rel32).  Each cave
sits at a pinned address (PINNED, the 2026-11-05 layout), so `--apply` rewrites the slot under
the installed hooks when a cave shrinks.  Surgical --undo.  Card: build_mentor_pfs.py
(Release/Ability.pfs key 144).

Couplings
    * THealingTE.Execute also holds build_abilityte_itemgrant.py's `call 0x55818240` at
      0x5576C773; separate bytes, either can be undone alone.
    * TUnit.SetExperience also holds build_copper_medal.py's rank-grant call at 0x557828F4;
      separate bytes.  The clamp value 200 was already live (vanilla 255) and is checked here.
    * HEROIC is read from build_copper_medal.py's GetNextRankExperience cave (0x55813080,
      `imul esi,ecx,HEROIC`) and baked in; re-tuning HEROIC there needs `--apply` here again
      (the dry run aborts until the two agree).
    * A unit already at 200 when this is applied gains Mentor at its next XP award.
    * The 2026-11-05 build also zeroed the mentor's movement and refused a mentor without
      movement.  Every peer runs the lesson, so both sides of a game need the same build.

    python build_scripts/build_mentor.py            dry run + state
    python build_scripts/build_mentor.py --apply
    python build_scripts/build_mentor.py --undo
    python build_scripts/build_mentor.py --dis      disassemble the caves
    python build_scripts/build_mentor.py --emulate  run the caves on stub objects (unicorn)
"""
import os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run

MENTOR, NAME = 0x86, "Mentor"
MASK = 0x0000
XP_CAP = 0xC8
COST, GAIN = 40, 30
HEROIC = 30
FLAG, FLAG_MASK, OWNER_MASK = 0x40, 0xC0, 0x3F
TITLE = "Select unit for Mentor"
REFUSE = "Mentor needs a unit below 200 experience in its party."

SLOT = (0x558D4000, 0x558D4800)

# engine
REGISTER, CEA, GETMEM = 0x55750238, 0x5576601C, 0x55701008
LSTRASG, ISCLASS = 0x55701150, 0x557010C0
FINDUNIT, GETUNIT = 0x5577E948, 0x5578309C
GETPLAYERS, GETBUSY = 0x557544D0, 0x557516D0
TE_CREATE, TE_EXECUTE, GETTOKENCTL = 0x5570362C, 0x55703654, 0x5570372C
AAI_CREATE, AAI_SETSEL, SEL_CREATE = 0x5574D874, 0x5574D8DC, 0x5574D6A8
TRIGGER, ARMY_GETHS = 0x55702FBC, 0x5578C8B8
VAR_MAP = 0x558FA040
VMT_TUNIT, VMT_TARMY, VMT_AAI = 0x55710CAC, 0x557130EC, 0x55711454
VMT_HSEL, VMT_HTE, VMT_TENH = 0x55721720, 0x55721660, 0x5571DABC
VMT_NEG = 0x40
AB_SLOTS, SEL_SLOTS = 0x10C, 0x18
SEL_OFF = VMT_NEG + AB_SLOTS                     # selector copy's VMT = ability copy's VMT + this
BLOCK = SEL_OFF + VMT_NEG + SEL_SLOTS

# sites
R_SITE = 0x557BCB9E
X_SITE, X_BACK = 0x557828C5, 0x557828D2
X_VAN = bytes.fromhex("81ffc80000007e05bfc8000000")
X_FN = (0x557828B4, 0x55782915)                  # TUnit.SetExperience
T_SITE = 0x5576C701
T_FN = (0x5576C6F8, 0x5576C865)                  # THealingTE.Execute
T_EPILOGUE = 0x5576C85F

# what the caves stand on, checked before any write
HEROIC_CAVE = 0x55813080
PREMISES = [
    (HEROIC_CAVE, bytes([0x6B, 0xF1, HEROIC]), "build_copper_medal.py's heroic step is tier x %d" % HEROIC),
    (T_EPILOGUE, bytes.fromhex("5a5d5f5e5bc3"), "THealingTE.Execute's epilogue"),
    (0x5576C6F8, bytes.fromhex("53565755518bd88bc3"), "THealingTE.Execute's prologue (5 pushes, ebx = TE)"),
    (0x5576C763, bytes.fromhex("ba2f000000"), "THealingTE.Execute resolves Healing (0x2F) itself"),
]
VMT_SLOTS = [   # (VMT, offset, expected target, what)
    (VMT_TENH, 0x98, 0x5574E730, "TEnhancementAbility +0x98 is TAbility.GetControlType"),
    (VMT_TENH, 0xB0, 0x5574EF40, "TEnhancementAbility +0xB0 is TAbility.CanActivate"),
    (VMT_TENH, 0xB4, 0x5574EF68, "TEnhancementAbility +0xB4 is TAbility.Activate"),
    (VMT_TENH, 0x74, 0x5574EEF4, "TEnhancementAbility +0x74 is TAbility.GetEnabled (owner GetAbSet)"),
    (VMT_HSEL, 0x04, 0x5576C868, "THealingUnitSelector +0x04 is its CanSelectUnit"),
    (VMT_HSEL, 0x08, 0x5574D804, "THealingUnitSelector +0x08 is TUnitSelector.Setup"),
    (VMT_HSEL, 0x10, 0x5576C89C, "THealingUnitSelector +0x10 is its Select"),
    (VMT_HTE, 0x4C, 0x5576C6F8, "THealingTE +0x4C is its Execute"),
    (VMT_TUNIT, 0x4C, 0x5574E0E0, "TUnit +0x4C is GetAbSet"),
    (VMT_TUNIT, 0x50, 0x5574F308, "TUnit +0x50 is SetAbSet"),
    (VMT_TUNIT, 0x15C, 0x557828AC, "TUnit +0x15C is GetExperience"),
    (VMT_TUNIT, 0x160, 0x557828B4, "TUnit +0x160 is SetExperience"),
]

ANCHOR = b"\xE8\x00\x00\x00\x00"


def ansistr(s):
    b = s.encode("latin1")
    return struct.pack("<iI", -1, len(b)) + b + b"\0"


def pic(src, va, reg, fields, tail=b""):
    """build_rally.py's: `{ANC}` marks one `call anc / anc: pop <reg>`; each `{NAME}` in `fields` is
    a disp32 patched to (target - anchor).  A target ("TAIL", n) is byte n of `tail`, appended
    after 4-byte alignment.  Sources without {ANC} take fields={} and assemble as they stand."""
    if "{ANC}" not in src:
        assert not fields
        code = bytearray(asm(src, va))
        while len(code) % 4:
            code += b"\x90"
        return bytes(code) + tail
    ph = {n: 0x7FFFF000 + 0x10 * k for k, n in enumerate(fields)}
    pop = {"eax": 0x58, "ecx": 0x59, "edx": 0x5A, "ebx": 0x5B, "esi": 0x5E, "edi": 0x5F, "ebp": 0x5D}[reg]
    text = src.replace("{ANC}", "call anc_%s\n    anc_%s:\n        pop %s" % (reg, reg, reg))
    code = bytearray(asm(text.format(**{n: "%#x" % v for n, v in ph.items()}), va))
    k = code.find(ANCHOR + bytes([pop]))
    assert k >= 0 and code.find(ANCHOR + bytes([pop]), k + 1) < 0, "anchor not found exactly once"
    anchor = va + k + 5
    while len(code) % 4:
        code += b"\x90"
    tail_va = va + len(code)
    for n, tgt in fields.items():
        pos = [j for j in range(len(code) - 3) if code[j:j + 4] == struct.pack("<I", ph[n])]
        assert pos, "placeholder %s not found" % n
        t = tail_va + tgt[1] if isinstance(tgt, tuple) else tgt
        for j in pos:
            struct.pack_into("<i", code, j, t - anchor)
    assert not any(code[j:j + 4] == struct.pack("<I", v) for v in ph.values()
                   for j in range(len(code) - 3)), "a placeholder survived"
    return bytes(code) + tail


def vcall(off, reg="ecx"):
    """call the virtual at `off` on the object in EAX (EAX/EDX args intact; `reg` is clobbered)."""
    return f"""
        mov  {reg}, dword ptr [eax]
        call dword ptr [{reg} + {off:#x}]"""


# ================================================================ caves
def build_xp(va, at):
    """TUnit.SetExperience, ESI = the unit, EDI = the asked XP; EBX (old rank) must survive."""
    return pic(f"""
        cmp  edi, {XP_CAP:#x}
        jle  x_le
        mov  edi, {XP_CAP:#x}
    x_le:
        push ebx
        mov  eax, esi
        mov  edx, {MENTOR:#x}
        {vcall(0x4C)}
        test al, al
        setne al
        xor  ebx, ebx
        cmp  edi, {XP_CAP:#x}
        setge bl
        cmp  al, bl
        je   x_done
        mov  ecx, ebx
        mov  eax, esi
        mov  edx, {MENTOR:#x}
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x50]
    x_done:
        pop  ebx
        jmp  {X_BACK:#x}
    """, va, None, {})


def build_te(va, at):
    """Replaces THealingTE.Execute's `call TTokenEvent.Execute`; EAX = EBX = the event."""
    return pic(f"""
        call {TE_EXECUTE:#x}
        mov  al, byte ptr [ebx + 0x14]
        and  al, {FLAG_MASK:#x}
        cmp  al, {FLAG:#x}
        jne  t_heal
        mov  al, byte ptr [ebx + 0x1c]
        and  al, {FLAG_MASK:#x}
        cmp  al, {FLAG:#x}
        jne  t_heal
        mov  eax, ebx
        call {at['mentor_exec']:#x}
        add  esp, 4
        jmp  {T_EPILOGUE:#x}
    t_heal:
        ret
    """, va, None, {})


def build_can(va, at):
    """mentor_can(EAX = a TUnit) -> AL: holds Mentor, at the cap, the drop keeps it heroic."""
    return pic(f"""
        push ebx
        mov  ebx, eax
        mov  edx, {MENTOR:#x}
        {vcall(0x4C)}
        test al, al
        je   c0
        mov  eax, ebx
        {vcall(0x15C)}
        cmp  eax, {XP_CAP:#x}
        jl   c0
        mov  edx, dword ptr [ebx + 0x40]
        movsx edx, byte ptr [edx + 0x2f]
        imul edx, edx, {HEROIC}
        sub  eax, {COST}
        cmp  eax, edx
        jl   c0
        mov  al, 1
        pop  ebx
        ret
    c0:
        xor  eax, eax
        pop  ebx
        ret
    """, va, None, {})


def build_pupil(va, at):
    """pupil_ok(EAX = an object or nil) -> AL: a TUnit below the cap."""
    return pic(f"""
        push ebx
        push edi
        mov  ebx, eax
        {{ANC}}
        test ebx, ebx
        je   p0
        mov  eax, ebx
        lea  edx, [edi + {{TUNIT}}]
        call {ISCLASS:#x}
        test al, al
        je   p0
        mov  eax, ebx
        {vcall(0x15C)}
        cmp  eax, {XP_CAP:#x}
        jge  p0
        mov  al, 1
        jmp  p_out
    p0:
        xor  eax, eax
    p_out:
        pop  edi
        pop  ebx
        ret
    """, va, "edi", {"TUNIT": VMT_TUNIT})


def build_exec(va, at):
    """mentor_exec(EAX = the event) -> AL: 2 = a unit is gone or not its owner's, else 1."""
    return pic(f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0x10
        push ebx
        push esi
        push edi
        mov  ebx, eax
        {{ANC}}
        mov  eax, dword ptr [edi + {{MAPVAR}}]
        mov  eax, dword ptr [eax + 0xfc]
        mov  edx, dword ptr [ebx + 0x10]
        call {FINDUNIT:#x}
        mov  esi, eax
        mov  eax, dword ptr [edi + {{MAPVAR}}]
        mov  eax, dword ptr [eax + 0xfc]
        mov  edx, dword ptr [ebx + 0x18]
        call {FINDUNIT:#x}
        mov  dword ptr [ebp - 8], eax
        test esi, esi
        je   m_bad
        mov  al, byte ptr [ebx + 0x14]
        and  al, {OWNER_MASK:#x}
        cmp  al, byte ptr [esi + 0x24]
        jne  m_bad
        mov  eax, dword ptr [ebp - 8]
        test eax, eax
        je   m_bad
        mov  dl, byte ptr [ebx + 0x1c]
        and  dl, {OWNER_MASK:#x}
        cmp  dl, byte ptr [eax + 0x24]
        jne  m_bad
        cmp  eax, esi
        je   m_done
        mov  eax, esi
        lea  edx, [edi + {{TUNIT}}]
        call {ISCLASS:#x}
        test al, al
        je   m_done
        mov  eax, dword ptr [ebp - 8]
        call {at['pupil_ok']:#x}
        test al, al
        je   m_done
        mov  eax, dword ptr [esi + 4]
        mov  edx, dword ptr [ebp - 8]
        cmp  eax, dword ptr [edx + 4]
        jne  m_done
        mov  eax, esi
        call {at['mentor_can']:#x}
        test al, al
        je   m_done
        mov  eax, esi
        {vcall(0x15C)}
        lea  edx, [eax - {COST}]
        mov  eax, esi
        {vcall(0x160)}
        mov  eax, dword ptr [ebp - 8]
        {vcall(0x15C)}
        lea  edx, [eax + {GAIN}]
        mov  eax, dword ptr [ebp - 8]
        {vcall(0x160)}
    m_done:
        mov  al, 1
        jmp  m_out
    m_bad:
        mov  al, 2
    m_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """, va, "edi", {"MAPVAR": VAR_MAP, "TUNIT": VMT_TUNIT})


def build_gct(va, at):
    """Ability VMT +0x98 GetControlType(EAX = ability, EDX = owner) -> AL: 1 (a world-map action)
    only when a click would teach now, else 0 (listed like a passive ability)."""
    return pic(f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  ebx, edx
        {{ANC}}
        mov  eax, dword ptr [ebp + {{MAPVAR}}]
        test eax, eax
        je   g0
        cmp  dword ptr [eax + 0x11c], 0
        jne  g0
        mov  eax, ebx
        lea  edx, [ebp + {{TUNIT}}]
        call {ISCLASS:#x}
        test al, al
        je   g0
        mov  esi, dword ptr [ebx + 4]
        mov  eax, esi
        lea  edx, [ebp + {{TARMY}}]
        call {ISCLASS:#x}
        test al, al
        je   g0
        mov  eax, esi
        call {ARMY_GETHS:#x}
        test eax, eax
        je   g0
        cmp  dword ptr [eax + 0x1c], esi
        jne  g0
        mov  eax, dword ptr [ebp + {{MAPVAR}}]
        mov  al, byte ptr [eax + 0xa5]
        cmp  al, byte ptr [esi + 0x12]
        jne  g0
        mov  eax, ebx
        call {at['mentor_can']:#x}
        test al, al
        je   g0
        mov  eax, dword ptr [esi + 8]
        test eax, eax
        je   g0
        mov  edi, dword ptr [eax + 8]
        mov  esi, dword ptr [eax + 4]
    g_next:
        dec  edi
        js   g0
        mov  eax, dword ptr [esi + edi*4]
        cmp  eax, ebx
        je   g_next
        call {at['pupil_ok']:#x}
        test al, al
        je   g_next
        mov  eax, 1
        jmp  g_out
    g0:
        xor  eax, eax
    g_out:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va, "ebp", {"MAPVAR": VAR_MAP, "TUNIT": VMT_TUNIT, "TARMY": VMT_TARMY})


def build_act(va, at):
    """Ability VMT +0xB4 Activate(EAX = ability, EDX = unit, ECX = var err) -> AL."""
    tail = ansistr(TITLE)
    t_refuse = len(tail)
    tail += ansistr(REFUSE)
    return pic(f"""
        push ebp
        mov  ebp, esp
        sub  esp, 8
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, edx
        mov  ebx, ecx
        {{ANC}}
        mov  dword ptr [ebp - 4], eax
        mov  eax, dword ptr [esi]
        mov  eax, dword ptr [eax + 0xb0]
        mov  dword ptr [ebp - 8], eax
        mov  ecx, ebx
        mov  edx, edi
        mov  eax, esi
        call dword ptr [ebp - 8]
        test al, al
        jne  a_go
        test ebx, ebx
        je   a_no
        mov  ecx, dword ptr [ebp - 4]
        lea  edx, [ecx + {{REFUSE}}]
        mov  eax, ebx
        call {LSTRASG:#x}
    a_no:
        xor  eax, eax
        jmp  a_out
    a_go:
        xor  ecx, ecx
        mov  dl, 1
        mov  eax, dword ptr [ebp - 4]
        lea  eax, [eax + {{AAI}}]
        call {AAI_CREATE:#x}
        mov  dword ptr [ebp - 8], eax
        mov  edx, dword ptr [esi + 0xc]
        mov  dword ptr [eax + 0x10], edx
        mov  edx, dword ptr [edi + 0x18]
        mov  dword ptr [eax + 0xc], edx
        mov  eax, dword ptr [esi]
        add  eax, {SEL_OFF:#x}
        mov  dl, 1
        call {SEL_CREATE:#x}
        mov  ebx, eax
        mov  ecx, dword ptr [ebp - 4]
        lea  edx, [ecx + {{TITLE}}]
        lea  eax, [ebx + 0xc]
        call {LSTRASG:#x}
        mov  ecx, dword ptr [edi + 4]
        mov  edx, edi
        mov  eax, ebx
        mov  esi, dword ptr [eax]
        call dword ptr [esi + 8]
        mov  edx, ebx
        mov  eax, dword ptr [ebp - 8]
        call {AAI_SETSEL:#x}
        mov  ecx, dword ptr [ebp - 4]
        mov  eax, dword ptr [ecx + {{MAPVAR}}]
        mov  eax, dword ptr [eax + 0x1e4]
        mov  edx, dword ptr [ebp - 8]
        call {TRIGGER:#x}
        mov  eax, dword ptr [ebp - 8]
        {vcall(0x2C, "edx")}
        mov  al, 1
    a_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """, va, "eax", {"AAI": VMT_AAI, "MAPVAR": VAR_MAP, "TITLE": ("TAIL", 8),
                     "REFUSE": ("TAIL", t_refuse + 8)}, tail)


def build_cansel(va, at):
    """Selector VMT +0x04 CanSelectUnit(EAX = selector, EDX = unit) -> AL."""
    return pic(f"""
        test edx, edx
        je   s0
        mov  ecx, dword ptr [edx + 0x18]
        cmp  ecx, dword ptr [eax + 0x18]
        je   s0
        mov  eax, edx
        jmp  {at['pupil_ok']:#x}
    s0:
        xor  eax, eax
        ret
    """, va, None, {})


def build_select(va, at):
    """Selector VMT +0x10 Select(EAX = selector) -> AL; posts the lesson."""
    return pic(f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  ebx, eax
        {{ANC}}
        cmp  byte ptr [ebx + 0x14], 0
        je   l0
        mov  eax, dword ptr [ebp + {{MAPVAR}}]
        mov  eax, dword ptr [eax + 0xfc]
        mov  edx, dword ptr [ebx + 0x18]
        call {FINDUNIT:#x}
        test eax, eax
        je   l0
        mov  esi, eax
        movsx edx, byte ptr [esi + 0x24]
        mov  eax, dword ptr [ebp + {{MAPVAR}}]
        mov  eax, dword ptr [eax + 0x140]
        call {GETPLAYERS:#x}
        test eax, eax
        je   l0
        call {GETBUSY:#x}
        test al, al
        jne  l0
        xor  edi, edi
    l_scan:
        mov  eax, dword ptr [ebx + 0x10]
        {vcall(0x54, "edx")}
        cmp  edi, eax
        jge  l0
        movzx eax, byte ptr [ebx + 0x14]
        bt   eax, edi
        jb   l_hit
        inc  edi
        jmp  l_scan
    l_hit:
        mov  edx, edi
        mov  eax, dword ptr [ebx + 0x10]
        call {GETUNIT:#x}
        test eax, eax
        je   l0
        mov  edi, eax
        xor  ecx, ecx
        mov  dl, 1
        lea  eax, [ebp + {{HTE}}]
        call {TE_CREATE:#x}
        mov  ebx, eax
        mov  eax, dword ptr [esi + 0x18]
        mov  dword ptr [ebx + 0x10], eax
        mov  al, byte ptr [esi + 0x24]
        and  al, {OWNER_MASK:#x}
        or   al, {FLAG:#x}
        mov  byte ptr [ebx + 0x14], al
        mov  eax, dword ptr [edi + 0x18]
        mov  dword ptr [ebx + 0x18], eax
        mov  al, byte ptr [edi + 0x24]
        and  al, {OWNER_MASK:#x}
        or   al, {FLAG:#x}
        mov  byte ptr [ebx + 0x1c], al
        movsx edx, byte ptr [esi + 0x24]
        mov  eax, dword ptr [ebp + {{MAPVAR}}]
        mov  eax, dword ptr [eax + 0x23c]
        call {GETTOKENCTL:#x}
        mov  edx, ebx
        {vcall(0x10)}
        mov  eax, ebx
        {vcall(0x2C, "edx")}
        mov  al, 1
        jmp  l_out
    l0:
        xor  eax, eax
    l_out:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va, "ebp", {"MAPVAR": VAR_MAP, "HTE": VMT_HTE})


def build_reg(va, at):
    """Replaces `call RegisterAbility` at R_SITE; EBX = the ability control throughout."""
    tail = ansistr(NAME)
    return pic(f"""
        call {REGISTER:#x}
        push ebp
        mov  ebp, esp
        sub  esp, 8
        push esi
        push edi
        {{ANC}}
        mov  dword ptr [ebp - 4], eax
        lea  edx, [eax + {{NAME}}]
        mov  cx, {MASK:#x}
        mov  eax, {MENTOR:#x}
        call {CEA:#x}
        mov  dword ptr [ebp - 8], eax
        mov  eax, {BLOCK:#x}
        call {GETMEM:#x}
        mov  edi, eax
        mov  ecx, dword ptr [ebp - 4]
        lea  esi, [ecx + {{TENH}}]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + AB_SLOTS) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        mov  ecx, dword ptr [ebp - 4]
        lea  esi, [ecx + {{HSEL}}]
        sub  esi, {VMT_NEG:#x}
        mov  ecx, {(VMT_NEG + SEL_SLOTS) // 4:#x}
        rep movsd dword ptr es:[edi], dword ptr [esi]
        lea  edx, [eax + {VMT_NEG:#x}]
        mov  dword ptr [eax], edx
        mov  ecx, dword ptr [ebp - 4]
        lea  esi, [ecx + {{GCT}}]
        mov  dword ptr [edx + 0x98], esi
        lea  esi, [ecx + {{ACT}}]
        mov  dword ptr [edx + 0xb4], esi
        lea  esi, [ecx + {{TENH}}]
        sub  esi, {VMT_NEG:#x}
        mov  dword ptr [edx - 0x18], esi
        lea  edi, [edx + {SEL_OFF:#x}]
        mov  dword ptr [edi - {VMT_NEG:#x}], edi
        lea  esi, [ecx + {{CANSEL}}]
        mov  dword ptr [edi + 4], esi
        lea  esi, [ecx + {{SELECT}}]
        mov  dword ptr [edi + 0x10], esi
        lea  esi, [ecx + {{HSEL}}]
        sub  esi, {VMT_NEG:#x}
        mov  dword ptr [edi - 0x18], esi
        mov  eax, dword ptr [ebp - 8]
        mov  dword ptr [eax], edx
        mov  edx, eax
        mov  eax, ebx
        call {REGISTER:#x}
        pop  edi
        pop  esi
        mov  esp, ebp
        pop  ebp
        ret
    """, va, "eax", {"NAME": ("TAIL", 8), "TENH": VMT_TENH, "HSEL": VMT_HSEL, "GCT": at["cave_gct"],
                     "ACT": at["cave_act"], "CANSEL": at["cave_cansel"], "SELECT": at["cave_select"]},
               tail)


ORDER = ["cave_xp", "cave_te", "mentor_can", "pupil_ok", "mentor_exec", "cave_gct", "cave_act",
         "cave_cansel", "cave_select", "cave_reg"]
BUILDERS = {"cave_xp": build_xp, "cave_te": build_te, "mentor_can": build_can, "pupil_ok": build_pupil,
            "mentor_exec": build_exec, "cave_gct": build_gct, "cave_act": build_act,
            "cave_cansel": build_cansel, "cave_select": build_select, "cave_reg": build_reg}


# The 2026-11-05 packing, pinned: the installed hooks point at cave_xp, cave_te and cave_reg, so a
# cave that shrinks must not move the ones after it.  run() asserts that no two caves overlap.
PINNED = {"cave_xp": 0x558D4000, "cave_te": 0x558D4050, "mentor_can": 0x558D4080,
          "pupil_ok": 0x558D40D0, "mentor_exec": 0x558D4110, "cave_gct": 0x558D4200,
          "cave_act": 0x558D42B0, "cave_cansel": 0x558D43F0, "cave_select": 0x558D4410,
          "cave_reg": 0x558D4500}


def layout():
    at = dict(PINNED)
    return at, [(n, at[n], BUILDERS[n](at[n], at)) for n in ORDER]


AT, CAVES = layout()
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
HOOKS = [(R_SITE, call_to(R_SITE, REGISTER), call_to(R_SITE, AT["cave_reg"])),
         (X_SITE, X_VAN, jmp_to(X_SITE, AT["cave_xp"], len(X_VAN))),
         (T_SITE, call_to(T_SITE, TE_EXECUTE), call_to(T_SITE, AT["cave_te"]))]
INTERIOR = [(X_SITE, X_SITE + len(X_VAN), X_FN[0], X_FN[1]),
            (T_SITE, T_SITE + 5, T_FN[0], T_FN[1])]


# ================================================================ checks
def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    rd = lambda va: struct.unpack("<I", rb(va, 4))[0]
    for va, want, what in PREMISES:
        if rb(va, len(want)) != want:
            sys.exit("ABORT: %s -- %08X is %s, not %s" % (what, va, rb(va, len(want)).hex(" "), want.hex(" ")))
    for vmt, k, want, what in VMT_SLOTS:
        if rd(vmt + k) != want:
            sys.exit("ABORT: %s -- reads %08X" % (what, rd(vmt + k)))
    for vmt, slots, what in ((VMT_TENH, AB_SLOTS, "TEnhancementAbility"),
                             (VMT_HSEL, SEL_SLOTS, "THealingUnitSelector")):
        if rd(vmt - VMT_NEG) != vmt or rd(vmt - 0x20) != vmt + slots:
            sys.exit("ABORT: %s's VMT is not VMT-0x40 .. +%#x" % (what, slots))
    if rd(VMT_HSEL - 0x1C) != 0x2C or rd(rd(VMT_HSEL - 0x18)) != 0x557113B8:
        sys.exit("ABORT: THealingUnitSelector is not a 0x2C-byte TUnitSelector")
    if rb(R_SITE - 2, 2) != b"\x8b\xc3":
        sys.exit("ABORT: %08X is not preceded by `mov eax,ebx`" % R_SITE)
    # the id: no other registration or store of it, and ability_names agrees
    _e, secs = P.sections(d)
    for vs, sva, rs, ra in secs:
        blob = d[ra:ra + rs]
        for pat in [b"\xb8" + struct.pack("<I", MENTOR) + b"\xe8"] + \
                [bytes([0xC7, m, 0x0C]) + struct.pack("<I", MENTOR) for m in (0x40, 0x41, 0x42, 0x43, 0x45, 0x46, 0x47)]:
            k = blob.find(pat)
            while k >= 0:
                src = P.IMAGE_BASE + sva + k
                if not SLOT[0] <= src < SLOT[1]:
                    sys.exit("ABORT: %08X also registers or stores id %#x" % (src, MENTOR))
                k = blob.find(pat, k + 1)
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    import ability_names
    if ability_names.names().get(MENTOR) != NAME:
        sys.exit("ABORT: ability_names does not give %#x the name %s" % (MENTOR, NAME))


# ================================================================ emulation
def emulate():
    """Every cave on stub objects (unicorn), through the real code where it is self-contained:
    TUnit.SetExperience's prologue, GetAbSet/SetAbSet, GetExperience and TAbility.CanActivate.  Stubbed: GetRank (0), SetExperience's tail after the clamp (store the
    byte, return), and the engine calls the caves make (IsClass, FindUnit, GetArmyHS, GetMem,
    CreateEnhancementAbility, RegisterAbility, the selector/AAI/event constructors, LStrAsg,
    TriggerNotifyEvents, the token control)."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
    d = bytearray(open(P.TARGET, "rb").read())
    for _n, va, blob in CAVES:
        o = P.va2off(d, va)
        d[o:o + len(blob)] = blob
    for va, _van, new in HOOKS:
        o = P.va2off(d, va)
        d[o:o + len(new)] = new
    ok = [True]

    def check(name, cond, detail=""):
        ok[0] = ok[0] and bool(cond)
        print("  %-64s %s%s" % (name, "PASS" if cond else "FAIL", ("  " + str(detail)) if detail else ""))

    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    _e, secs = P.sections(d)
    mu.mem_map(P.IMAGE_BASE, 0x2C0000)
    for vs, sva, rs, ra in secs:
        if rs:
            mu.mem_write(P.IMAGE_BASE + sva, bytes(d[ra:ra + rs]))
    HEAP, STACK, STOP = 0x10000000, 0x20000000, 0x30000000
    mu.mem_map(HEAP, 0x100000)
    mu.mem_map(STACK, 0x10000)
    mu.mem_map(STOP, 0x1000)
    mu.mem_write(STOP, b"\xC3" * 0x1000)
    w32 = lambda a, v: mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
    r32 = lambda a: struct.unpack("<I", bytes(mu.mem_read(a, 4)))[0]
    w8 = lambda a, v: mu.mem_write(a, bytes([v & 0xFF]))
    r8 = lambda a: mu.mem_read(a, 1)[0]
    R = lambda n: mu.reg_read(getattr(X, "UC_X86_REG_" + n.upper()))
    W = lambda n, v: mu.reg_write(getattr(X, "UC_X86_REG_" + n.upper()), v & 0xFFFFFFFF)

    heap = [HEAP + 0x100]

    def alloc(n):
        a = heap[0]
        heap[0] += (n + 0x1F) & ~0xF
        mu.mem_write(a, bytes(n))
        return a

    stubs, counts, log = {}, {}, []
    nstub = [0]

    def stub(addr, fn=lambda: None):
        if addr is None:
            addr = STOP + 0x10 + 4 * nstub[0]
            nstub[0] += 1
        else:
            mu.mem_write(addr, b"\xC3")
        stubs[addr] = fn
        return addr

    def ret(v):
        W("eax", v)

    # emulator-only rewrites of engine code the caves reach
    mu.mem_write(0x5578294C, b"\x31\xC0\xC3")                       # TUnit.GetRank -> 0
    mu.mem_write(X_BACK, asm("mov eax, edi; mov byte ptr [esi+0x3c], al; pop ecx; pop edi; "
                             "pop esi; pop ebx; ret", X_BACK))       # SetExperience's tail
    SETMP = alloc(8)
    mu.mem_write(SETMP, b"\x88\x50\x3D\xC3")                        # mov [eax+0x3d], dl; ret

    units, hero = {}, set()
    vmt_unit, vmt_hero = alloc(0x200) + 0x40, alloc(0x200) + 0x40
    for v in (vmt_unit, vmt_hero):
        for off, tgt in ((0x4C, 0x5574E0E0), (0x50, 0x5574F308), (0xD8, 0x5578276C), (0xDC, SETMP),
                         (0x15C, 0x557828AC), (0x160, 0x557828B4)):
            w32(v + off, tgt)
    res = alloc(0x40)
    w8(res + 0x2F, 4)
    army, army_hs, alist, items = alloc(0x40), alloc(0x40), alloc(0x40), alloc(0x40)
    w32(army + 8, alist)
    w8(army + 0x12, 2)
    w32(army_hs + 0x1C, army)
    w32(alist + 4, items)
    MAP = alloc(0x400)
    w32(VAR_MAP, MAP)
    w8(MAP + 0xA5, 2)
    nid = [0x100]

    def new_unit(xp, mp=20, owner=2, is_hero=False, mentor=False):
        a = alloc(0x94)
        w32(a, vmt_hero if is_hero else vmt_unit)
        w32(a + 4, army)
        bits = alloc(0x20)
        w32(a + 8, bits)
        w32(a + 0xC, 256)
        w32(a + 0x18, nid[0])
        nid[0] += 1
        w8(a + 0x24, owner)
        w8(a + 0x3C, xp)
        w8(a + 0x3D, mp)
        w32(a + 0x40, res)
        if mentor:
            w8(bits + MENTOR // 8, r8(bits + MENTOR // 8) | (1 << (MENTOR % 8)))
        units[a] = bits
        if is_hero:
            hero.add(a)
        return a

    def party(*us):
        for i, u in enumerate(us):
            w32(items + 4 * i, u)
        w32(alist + 8, len(us))

    xp = lambda a: r8(a + 0x3C)
    mp = lambda a: r8(a + 0x3D)
    has = lambda a: (r8(units[a] + MENTOR // 8) >> (MENTOR % 8)) & 1

    def isclass():
        o, cls = R("eax"), R("edx")
        if o in units:
            ret(1 if cls == VMT_TUNIT and o not in hero else 0)
        else:
            ret(1 if o == army and cls == VMT_TARMY else 0)
    stub(ISCLASS, isclass)
    stub(FINDUNIT, lambda: ret(next((a for a in units if r32(a + 0x18) == R("edx")), 0)))
    stub(ARMY_GETHS, lambda: ret(army_hs))
    stub(TE_EXECUTE)
    stub(0x55701140, lambda: w32(R("eax"), 0))                         # LStrClr

    def call(va, regs, stops=(), retaddr=STOP):
        esp = STACK + 0x8000 - 4
        w32(esp, retaddr)
        W("esp", esp)
        for n, v in regs.items():
            W(n, v)
        stop = set(stops)

        def hook(uc, addr, size, _):
            if addr in stop:
                uc.emu_stop()
                return
            counts[addr] = counts.get(addr, 0) + 1
            if addr in stubs:
                stubs[addr]()
        h = mu.hook_add(UC_HOOK_CODE, hook)
        try:
            mu.emu_start(va, STOP if retaddr == STOP else 0)
        finally:
            mu.hook_del(h)
        return {n: R(n) for n in ("eax", "ebx", "esi", "edi", "ebp", "esp", "eip")}

    # ---- cave_xp, entered as from the clamp: ESI = unit, EDI = asked, EBX = old rank
    u = new_unit(150)
    SAS = 0x5574F308
    cxp = lambda asked: call(AT["cave_xp"], {"esi": u, "edi": asked, "ebx": 0x5151}, stops=(X_BACK,))
    counts.clear()
    o = cxp(199)
    check("cave_xp 199: no bit, no SetAbSet", not has(u) and counts.get(SAS, 0) == 0)
    check("cave_xp: back at 0x557828D2 with EBX/ESI/EDI kept",
          o["eip"] == X_BACK and o["ebx"] == 0x5151 and o["esi"] == u and o["edi"] == 199)
    o = cxp(260)
    check("cave_xp 260: EDI clamped to 200, bit set", o["edi"] == XP_CAP and has(u) and o["ebx"] == 0x5151)
    counts.clear()
    cxp(200)
    check("cave_xp 200 again: no SetAbSet", counts.get(SAS, 0) == 0 and has(u))
    o = cxp(160)
    check("cave_xp 160: bit cleared", not has(u) and o["edi"] == 160)
    o = call(0x557828B4, {"eax": u, "edx": 230})
    check("SetExperience(230) end to end: XP 200, bit set", xp(u) == 200 and has(u))

    # ---- the party: mentor M, pupil A, hero H, capped C
    units.clear()
    hero.clear()
    M = new_unit(200, mentor=True)
    A = new_unit(10)
    H = new_unit(5, is_hero=True)
    C = new_unit(200, mentor=True)
    party(M, A, H, C)
    gct = lambda o_: call(AT["cave_gct"], {"eax": 0, "edx": o_})["eax"] & 0xFF
    check("gct: mentor with a pupil -> 1", gct(M) == 1)
    check("gct: a unit below 200 -> 0", gct(A) == 0)
    check("gct: the hero -> 0", gct(H) == 0)
    w8(M + 0x3D, 0)
    check("gct: mentor with no movement -> 1", gct(M) == 1)
    w8(M + 0x3D, 20)
    w32(MAP + 0x11C, 1)
    check("gct: in combat -> 0", gct(M) == 0)
    w32(MAP + 0x11C, 0)
    w8(MAP + 0xA5, 3)
    check("gct: another seat to move -> 0", gct(M) == 0)
    w8(MAP + 0xA5, 2)
    w32(army_hs + 0x1C, 0)
    check("gct: army not on the map -> 0", gct(M) == 0)
    w32(army_hs + 0x1C, army)
    w8(A + 0x3C, 200)
    check("gct: only a hero and capped units besides -> 0", gct(M) == 0)
    w8(A + 0x3C, 10)
    w8(res + 0x2F, 5)
    check("gct: tier 5 (heroic 150 <= 160) -> 1", gct(M) == 1)
    w8(res + 0x2F, 6)
    check("gct: tier 6 (heroic 180 > 160) -> 0", gct(M) == 0)
    w8(res + 0x2F, 4)

    sel = alloc(0x2C)
    w32(sel + 0x18, r32(M + 0x18))
    cs = lambda o_: call(AT["cave_cansel"], {"eax": sel, "edx": o_})["eax"] & 0xFF
    check("CanSelectUnit: pupil -> 1, mentor/hero/capped -> 0",
          cs(A) == 1 and cs(M) == 0 and cs(H) == 0 and cs(C) == 0)

    # ---- the lesson
    te = alloc(0x20)

    def lesson(src, tgt, so=None, to=None):
        w32(te + 0x10, r32(src + 0x18))
        w8(te + 0x14, (r8(src + 0x24) | FLAG) if so is None else so)
        w32(te + 0x18, r32(tgt + 0x18))
        w8(te + 0x1C, (r8(tgt + 0x24) | FLAG) if to is None else to)
        return call(AT["mentor_exec"], {"eax": te})["eax"] & 0xFF

    r = lesson(M, A)
    check("lesson: result 1", r == 1)
    check("lesson: mentor 200 -> 160, Mentor lost", xp(M) == 160 and not has(M), (xp(M), has(M)))
    check("lesson: pupil 10 -> 40", xp(A) == 40, xp(A))
    check("lesson: mentor's and pupil's movement kept", mp(M) == 20 and mp(A) == 20, (mp(M), mp(A)))
    r = lesson(M, A)
    check("lesson: repeated -> 1, nothing changes", r == 1 and xp(M) == 160 and xp(A) == 40)
    w8(M + 0x3C, 199)
    call(0x557828B4, {"eax": M, "edx": 205})
    w8(M + 0x3D, 20)
    check("mentor re-earns to 200: Mentor regained", xp(M) == 200 and has(M))
    w8(A + 0x3C, 185)
    lesson(M, A)
    check("lesson: pupil 185 -> 200 and gains Mentor", xp(A) == 200 and has(A))
    w8(M + 0x3C, 200); w8(M + 0x3D, 20)
    call(0x557828B4, {"eax": M, "edx": 200})
    w8(A + 0x3C, 10)
    call(0x557828B4, {"eax": A, "edx": 10})
    lesson(M, H)
    check("lesson: to a hero -> nothing", xp(M) == 200 and xp(H) == 5 and has(M))
    lesson(M, C)
    check("lesson: to a capped unit -> nothing", xp(M) == 200 and xp(C) == 200)
    lesson(M, M)
    check("lesson: to itself -> nothing", xp(M) == 200 and has(M))
    check("lesson: wrong mentor owner -> 2", lesson(M, A, so=3 | FLAG) == 2 and xp(M) == 200)
    check("lesson: wrong pupil owner -> 2", lesson(M, A, to=5 | FLAG) == 2 and xp(A) == 10)
    other = alloc(0x40)
    w32(A + 4, other)
    lesson(M, A)
    check("lesson: pupil in another party -> nothing", xp(M) == 200 and xp(A) == 10)
    w32(A + 4, army)

    # ---- cave_te routing
    def te_route(so, to):
        w32(te + 0x10, r32(M + 0x18)); w8(te + 0x14, so)
        w32(te + 0x18, r32(A + 0x18)); w8(te + 0x1C, to)
        return call(AT["cave_te"], {"eax": te, "ebx": te}, stops=(0x5576C706, T_EPILOGUE), retaddr=0x5576C706)
    o = te_route(2, 2)
    check("cave_te: a heal (owners 2/2) returns into Execute", o["eip"] == 0x5576C706 and xp(A) == 10)
    o = te_route(0xFF, 0xFF)
    check("cave_te: owners 0xFF/0xFF -> heal path", o["eip"] == 0x5576C706)
    base = STACK + 0x8000 - 4
    o = te_route(2 | FLAG, 2 | FLAG)
    check("cave_te: a lesson leaves by Execute's epilogue, AL = 1, ESP past the return",
          o["eip"] == T_EPILOGUE and o["eax"] & 0xFF == 1 and o["esp"] == base + 4)
    check("cave_te: and taught", xp(M) == 160 and xp(A) == 40)

    # ---- cave_reg: run it with the engine calls stubbed, then read the copies it built
    reg_args = []
    stub(REGISTER, lambda: reg_args.append((R("eax"), R("edx"))))
    abil = [0]

    def cea():
        a = alloc(0x30)
        w32(a, VMT_TENH)
        w32(a + 0xC, R("eax"))
        w32(a + 8, R("edx"))
        abil[0] = a
        ret(a)
    stub(CEA, cea)
    stub(GETMEM, lambda: ret(alloc(R("eax"))))
    W("ebx", 0xC0C0)
    mask_seen = []
    stubs[CEA] = lambda: (mask_seen.append(R("ecx") & 0xFFFF), cea())
    call(AT["cave_reg"], {"ebx": 0xC0C0})
    ab = abil[0]
    V = r32(ab)
    S = V + SEL_OFF
    rdi = lambda va: struct.unpack("<I", bytes(d[P.va2off(d, va):P.va2off(d, va) + 4]))[0]
    check("reg: RegisterAbility replayed, then Mentor registered on the control",
          len(reg_args) == 2 and reg_args[1] == (0xC0C0, ab))
    check("reg: id 0x86, mask 0, name 'Mentor'", r32(ab + 0xC) == MENTOR and mask_seen == [MASK]
          and bytes(mu.mem_read(r32(ab + 8), 6)) == b"Mentor" and r32(r32(ab + 8) - 4) == 6)
    same = all(r32(V + k) == rdi(VMT_TENH + k) for k in range(-0x40 + 4, AB_SLOTS, 4)
               if k not in (-0x18, 0x98, 0xB4))
    check("reg: ability copy = TEnhancementAbility but +0x98/+0xB4/parent", same)
    check("reg: ability +0x98 cave_gct, +0xB4 cave_act, selfptr, parent",
          r32(V + 0x98) == AT["cave_gct"] and r32(V + 0xB4) == AT["cave_act"] and r32(V - 0x40) == V
          and r32(V - 0x18) == VMT_TENH - 0x40)
    same = all(r32(S + k) == rdi(VMT_HSEL + k) for k in range(-0x40 + 4, SEL_SLOTS, 4)
               if k not in (-0x18, 0x04, 0x10))
    check("reg: selector copy = THealingUnitSelector but +4/+0x10/parent", same)
    check("reg: selector +4 cave_cansel, +0x10 cave_select, selfptr, parent",
          r32(S + 4) == AT["cave_cansel"] and r32(S + 0x10) == AT["cave_select"] and r32(S - 0x40) == S
          and r32(S - 0x18) == VMT_HSEL - 0x40)

    # ---- cave_act on the registered object
    aai_vmt = alloc(0x80) + 0x40
    w32(aai_vmt + 0x2C, stub(None, lambda: log.append(("aai release", R("eax")))))
    made = {}

    def aai_create():
        a = alloc(0x20)
        w32(a, aai_vmt)
        made["aai"] = (a, R("eax"))
        ret(a)
    stub(AAI_CREATE, aai_create)

    def sel_create():
        s_ = alloc(0x2C)
        w32(s_, R("eax"))
        made["sel"] = s_
        ret(s_)
    stub(SEL_CREATE, sel_create)
    w32(S + 8, stub(None, lambda: log.append(("setup", R("eax"), R("edx"), R("ecx")))))
    stub(LSTRASG, lambda: (w32(R("eax"), R("edx")), log.append(("lstrasg", R("eax"), R("edx")))))
    stub(AAI_SETSEL, lambda: log.append(("setsel", R("eax"), R("edx"))))
    stub(TRIGGER, lambda: log.append(("trigger", R("eax"), R("edx"))))
    w32(MAP + 0x1E4, 0xE1E1)
    lstr = lambda p: bytes(mu.mem_read(p, r32(p - 4))).decode()
    err = alloc(4)
    w8(M + 0x3D, 20); w8(M + 0x3C, 200)
    call(0x557828B4, {"eax": M, "edx": 200})
    log.clear()
    o = call(AT["cave_act"], {"eax": ab, "edx": M, "ecx": err})
    aai, aai_cls = made["aai"]
    s_ = made["sel"]
    check("act: returns 1", o["eax"] & 0xFF == 1)
    check("act: TUnitSelectorAAI with ability 0x86 and the unit id",
          aai_cls == VMT_AAI and r32(aai + 0x10) == MENTOR and r32(aai + 0xC) == r32(M + 0x18))
    check("act: selector of our VMT copy, titled", r32(s_) == S and lstr(r32(s_ + 0xC)) == TITLE)
    check("act: Setup(unit, army), SetUnitSelector, Trigger(map+0x1E4), release",
          ("setup", s_, M, army) in log and ("setsel", aai, s_) in log and ("trigger", 0xE1E1, aai) in log
          and ("aai release", aai) in log)
    w8(M + 0x3D, 0)
    made.clear()
    o = call(AT["cave_act"], {"eax": ab, "edx": M, "ecx": err})
    check("act: no movement -> 1, picker made", o["eax"] & 0xFF == 1 and "sel" in made)
    w8(M + 0x3D, 20)
    w8(A + 0x3C, 200)
    made.clear()
    w32(err, 0)
    o = call(AT["cave_act"], {"eax": ab, "edx": M, "ecx": err})
    check("act: no pupil -> 0, err = REFUSE, no picker",
          o["eax"] & 0xFF == 0 and r32(err) and lstr(r32(err)) == REFUSE and not made)
    w8(A + 0x3C, 10)

    # ---- cave_select
    list_vmt = alloc(0x80) + 0x40
    lst = alloc(0x20)
    w32(lst, list_vmt)
    w32(list_vmt + 0x54, stub(None, lambda: ret(4)))
    plist = [M, A, H, C]
    stub(GETUNIT, lambda: ret(plist[R("edx")]))
    busy = [0]
    stub(GETPLAYERS, lambda: ret(0xBEEF))
    stub(GETBUSY, lambda: ret(busy[0]))
    te_vmt = alloc(0x80) + 0x40
    w32(te_vmt + 0x2C, stub(None, lambda: log.append(("te release", R("eax")))))
    tes = []

    def te_create():
        t = alloc(0x20)
        w32(t, te_vmt)
        tes.append((t, R("eax")))
        ret(t)
    stub(TE_CREATE, te_create)
    tc_vmt = alloc(0x80) + 0x40
    tc = alloc(0x10)
    w32(tc, tc_vmt)
    w32(tc_vmt + 0x10, stub(None, lambda: log.append(("submit", R("eax"), R("edx")))))
    stub(GETTOKENCTL, lambda: (log.append(("tokctl", R("eax"), R("edx"))), ret(tc)))
    w32(MAP + 0x23C, 0x7070)
    sl = alloc(0x2C)
    w32(sl + 0x10, lst)
    w32(sl + 0x18, r32(M + 0x18))
    w8(sl + 0x14, 0b0010)                                # the second unit, A
    log.clear()
    o = call(AT["cave_select"], {"eax": sl})
    t, cls = tes[-1]
    check("select: returns 1, a THealingTE", o["eax"] & 0xFF == 1 and cls == VMT_HTE)
    check("select: ids and flagged owners", r32(t + 0x10) == r32(M + 0x18) and r8(t + 0x14) == (2 | FLAG)
          and r32(t + 0x18) == r32(A + 0x18) and r8(t + 0x1C) == (2 | FLAG))
    check("select: sent to the mentor player's token control, released",
          ("tokctl", 0x7070, 2) in log and ("submit", tc, t) in log and ("te release", t) in log)
    n = len(tes)
    busy[0] = 1
    o = call(AT["cave_select"], {"eax": sl})
    check("select: player busy -> 0, no event", o["eax"] & 0xFF == 0 and len(tes) == n)
    busy[0] = 0
    w8(sl + 0x14, 0)
    o = call(AT["cave_select"], {"eax": sl})
    check("select: nothing ticked -> 0, no event", o["eax"] & 0xFF == 0 and len(tes) == n)
    check("all checks", ok[0])
    return ok[0]


def go(argv):
    d = open(P.TARGET, "rb").read()
    checks(d)
    run("build_mentor", HOOKS, CAVES, SLOT, INTERIOR, argv)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--emulate" in argv:
        sys.exit(0 if emulate() else 1)
    print("  caves: " + ", ".join("%s %08X" % (n, va) for n, va, _b in CAVES))
    go(argv)
