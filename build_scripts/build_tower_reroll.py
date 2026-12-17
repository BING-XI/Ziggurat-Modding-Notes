#!/usr/bin/env python
r"""
build_tower_reroll.py -- a Wizard's Tower with random spells sells a re-roll of its offers
(AoWEPACK.dpl half; the button is build_tower_reroll_exe.py).  Owner's design 2026-11-07.

THE RULE
    A tower whose spells were set to Random in the map editor (+0x30), or a Custom tower left
    without a spell, which the engine rolls like a random one (+0x3D, build_wizardtower_dual.py),
    offers a re-roll for COST gold.  The re-roll draws both offers again through
    build_wizardtower_dual.py's own roll (cave_roll, mode 0), so it uses the settings the tower
    started with: its spheres (+0x31), its level set (+0x3C, or the single level +0x33), dual
    spells when both spheres are ticked, the enabled test and the Warp Party ban.  Terrain is not
    touched.  A tower with a hand-picked spell never offers it.
    Offered only while the re-roll can change something: the eligible list (cave_list) holds more
    spells than the tower offers now.  Refused with the game's "not enough gold" text below COST,
    and silently while the player is busy (as Buy is).

THE EVENT (every peer)
    The click posts a TStructureTE exactly as TWizardsTower.Buy does (CreateTE +0x160, SetupTE
    +0x164, the player's token control, Release) with action ACT in TE+0x18 (vanilla: 1 = buy,
    TStructure's -1/-2), the player in TE+0x20 and 0 in TE+0x24.  TStructureTE.Execute -> the
    tower's ExecuteTE (build_wizardtower_dual.py's cave_exec: TE+0x24 = 0 is its plain path) ->
    vanilla ExecuteTE -> TStructure.ExecuteTE (returns 2 for any other action) -> the hook H below.
    rexec re-checks everything there, because the click ran on one machine: the tower still
    offers a re-roll, the player exists and holds COST.  Then cave_roll, and SetGems(gold - COST)
    unless the roll came back empty (the old offers are put back then; it cannot happen while the
    list is larger than the offers).  On the machine whose local player clicked (map+0xA5 = TE+0x20)
    it then calls TWizardsTower.Enter, which reopens the tower window with the new offers when that
    player's party still stands there (CanEnter); the click hid the window first.
    An event that reaches a module without this hook falls through vanilla's `jne` and does
    nothing.

SITES
    H  0x557D5DCE  vanilla TWizardsTower.ExecuteTE's `jne 0x557D5E93` (6 B, after `cmp dword
       [esi+0x18],1`) -> `call cave_rx; nop`.  cave_rx: ZF set (a buy) returns into the buy path;
       otherwise action ACT runs rexec, and every other action leaves for 0x557D5E93 as before
       (the return address is moved by a constant: PIC).  EBX = tower, ESI = TE there.
    Entries for the exe, pinned, reached as [AoWz.exe's IAT slot for TWizardsTower.Buy] +
    (entry - BUY), so they work wherever the package loads:
       E_VIS  0x558DA000  jmp rerollable  (EAX tower) -> AL
       E_CAN  0x558DA008  jmp api_can     (EAX tower, DL player, ECX &error string) -> AL
       E_POST 0x558DA010  jmp api_post    (EAX tower, DL player) -> AL, the event posted

RNG   P1 SYNCED DRAW: no draw site of its own.  rexec calls build_wizardtower_dual.py's cave_roll,
      whose TAoWHSMap.Random 0x5577827C draws now also run in TWizardsTower.ExecuteTE: that host
      draws nothing in vanilla, the subject (the tower's offers, streamed by ReadWrite) is
      replicated state, and ExecuteTE is a synchronised context -- vanilla draws SYNC in
      `*.ExecuteTE` (TTownQuake, TAnimateRuins, TCrusade, TAnimateHero, TResurrectHero in the
      pristine SYNC list).  Every peer executes the event, so every peer draws the same two.
      rng_audit.py --owners has no new site to attribute (the sites are cave_roll's).

Slot 0x558DA000-0x558DA7FF, exclusive.  PIC (call/pop anchors, rel32).  Entries and cave_rx
pinned; --apply rewrites the slot under the installed hook.  Surgical --undo.

Couplings
    * Needs build_wizardtower_dual.py applied: it calls cave_list 0x558B8070 and cave_roll
      0x558B8170 (pinned there) and checks their bytes and the cave_exec route.  Undo this script
      (and build_tower_reroll_exe.py first) before undoing that one; its --undo refuses otherwise.
    * build_tower_reroll_exe.py calls the three entries; this script's --undo refuses while the
      exe half is installed.
    * Every peer runs rexec, so both sides of a game need the same build.

    python build_scripts/build_tower_reroll.py            dry run + state
    python build_scripts/build_tower_reroll.py --apply
    python build_scripts/build_tower_reroll.py --undo
    python build_scripts/build_tower_reroll.py --dis      disassemble the caves
    python build_scripts/build_tower_reroll.py --emulate  run the caves on stub objects (unicorn)
"""
import importlib.util, os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aowepack_patch as P
from aowepack_patch import asm, run
from piccave import pic

COST = 200
ACT = 0x5A52                      # TE+0x18 action: the re-roll (vanilla 1 = buy, -1/-2 TStructure)

SLOT = (0x558DA000, 0x558DA800)
E_VIS, E_CAN, E_POST = 0x558DA000, 0x558DA008, 0x558DA010
CAVE_RX = 0x558DA020
BODY = 0x558DA060                 # the routines, packed from here

# engine
BUY, ENTER, VAN_EXEC = 0x557D5FF0, 0x557D5D48, 0x557D5D98
TOWER_VMT = 0x557D5508
GETPLAYERS, GETBUSY, SETGEMS = 0x557544D0, 0x557516D0, 0x55751F38
GETTOKENCTL = 0x5570372C
LOADRES, TRANSLATE, LSTRASG, LSTRCLR = 0x55701210, 0x557249FC, 0x55701150, 0x55701140
AOWHSMAP = 0x558FA040             # AoWE.AoWHSMap (the variable)
NOTENOUGHGOLD = 0x558E91B4        # cell -> AoWE.NotEnoughGoldRStr, as CanBuy reads it

# build_wizardtower_dual.py
DUAL_LIST, DUAL_ROLL, DUAL_EXEC = 0x558B8070, 0x558B8170, 0x558B8550

# the hook
RX_SITE = 0x557D5DCE
RX_VAN = bytes.fromhex("0f85bf000000")          # jne 0x557D5E93
RX_BACK, RX_SKIP = RX_SITE + 5, 0x557D5E93
RX_FN = (VAN_EXEC, 0x557D5EC8)

PREMISES = [
    (0x557D5DC7, bytes.fromhex("8845ff837e1801"), "ExecuteTE stores TStructure's result, then `cmp [esi+0x18],1`"),
    (RX_SKIP, bytes.fromhex("33c05a5959"), "ExecuteTE's end of try at 0x557D5E93"),
    (0x557D5D98, bytes.fromhex("558bec83c4e8535657"), "ExecuteTE's prologue (EBX = tower, ESI = TE below)"),
    (0x557D5DAC, bytes.fromhex("8bf28bd8"), "ExecuteTE: mov esi,edx / mov ebx,eax"),
    (0x5575E8D2, bytes.fromhex("8b4318"), "TStructure.ExecuteTE switches on TE+0x18"),
    (0x557D5F77, bytes.fromhex("a1") + struct.pack("<I", NOTENOUGHGOLD), "CanBuy's NotEnoughGoldRStr cell"),
    (BUY, bytes.fromhex("5356578bf98bda8bf0"), "TWizardsTower.Buy's prologue"),
    (ENTER, bytes.fromhex("53568bd8a1"), "TWizardsTower.Enter's prologue"),
    (0x55751F38, bytes.fromhex("538bd88993c4000000"), "TPlayer.SetGems stores +0xC4"),
    (0x557D5F5B, bytes.fromhex("8b80c4000000"), "CanBuy reads the gold at TPlayer+0xC4"),
]
VMT_SLOTS = [   # (offset, expected, what)
    (0x160, 0x5575E88C, "TWizardsTower +0x160 is TStructure.CreateTE"),
    (0x164, 0x5575E89C, "TWizardsTower +0x164 is TStructure.SetupTE"),
    (0x168, DUAL_EXEC, "TWizardsTower +0x168 is build_wizardtower_dual.py's cave_exec"),
]


def dual():
    """build_wizardtower_dual.py, imported (its layout is what this script stands on)."""
    spec = importlib.util.spec_from_file_location("wtdual", os.path.join(HERE, "build_wizardtower_dual.py"))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [sys.argv[0]]
    try:
        spec.loader.exec_module(m)
    finally:
        sys.argv = argv
    return m


# ---- routines -----------------------------------------------------------------------------------
def build_entries(va, at):
    out = b""
    for e, n in ((E_VIS, "rerollable"), (E_CAN, "api_can"), (E_POST, "api_post")):
        j = b"\xE9" + struct.pack("<i", at[n] - (e + 5))
        out += j + b"\xCC" * (8 - len(j)) if e != E_POST else j
    return out


def build_rx(va, at):
    """At H.  Flags from `cmp dword [esi+0x18],1`; EBX = tower, ESI = TE."""
    return asm(f"""
        jne  x_other
        ret
    x_other:
        cmp  dword ptr [esi + 0x18], {ACT:#x}
        jne  x_skip
        mov  eax, ebx
        mov  edx, esi
        call {at['rexec']:#x}
    x_skip:
        add  dword ptr [esp], {RX_SKIP - RX_BACK:#x}
        ret
    """, va)


def build_fresh(va, at):
    """EAX = tower -> EAX = 1 when its eligible list holds more spells than it offers now."""
    return asm(f"""
        push ebx
        mov  ebx, eax
        sub  esp, 0x400
        mov  ecx, esp
        xor  edx, edx
        call {DUAL_LIST:#x}
        add  esp, 0x400
        xor  ecx, ecx
        cmp  dword ptr [ebx + 0x34], 0
        setne cl
        cmp  dword ptr [ebx + 0x38], 0
        je   f_cmp
        inc  ecx
    f_cmp:
        cmp  eax, ecx
        seta al
        movzx eax, al
        pop  ebx
        ret
    """, va)


def build_rerollable(va, at):
    """EAX = tower (or 0) -> EAX = 1 when it offers a re-roll."""
    return asm(f"""
        test eax, eax
        je   r_no
        cmp  dword ptr [eax + 0x34], 0
        je   r_no
        cmp  byte ptr [eax + 0x30], 0
        jne  r_fresh
        cmp  byte ptr [eax + 0x3d], 0
        je   r_no
    r_fresh:
        jmp  {at['fresh']:#x}
    r_no:
        xor  eax, eax
        ret
    """, va)


def build_can(va, at):
    """api_can(EAX tower, DL player, ECX &error or 0) -> EAX 0/1.  The error string is cleared,
    then set to the translated NotEnoughGoldRStr when the gold is short.
    Frame: -4 &error, -8 the loaded string, -0xC the translated one."""
    return pic(f"""
        push ebp
        mov  ebp, esp
        sub  esp, 0xc
        push ebx
        push esi
        push edi
        mov  ebx, eax
        movsx edi, dl
        mov  dword ptr [ebp - 4], ecx
        xor  eax, eax
        mov  dword ptr [ebp - 8], eax
        mov  dword ptr [ebp - 0xc], eax
        {{ANC}}
        test ecx, ecx
        je   a_test
        mov  eax, ecx
        call {LSTRCLR:#x}
    a_test:
        mov  eax, ebx
        call {at['rerollable']:#x}
        test eax, eax
        je   a_no
        mov  eax, dword ptr [esi + {{MAP}}]
        mov  eax, dword ptr [eax + 0x140]
        mov  edx, edi
        call {GETPLAYERS:#x}
        test eax, eax
        je   a_no
        cmp  dword ptr [eax + 0xc4], {COST}
        jge  a_yes
        cmp  dword ptr [ebp - 4], 0
        je   a_no
        lea  edx, [ebp - 8]
        mov  eax, dword ptr [esi + {{NEG}}]
        call {LOADRES:#x}
        mov  eax, dword ptr [ebp - 8]
        lea  edx, [ebp - 0xc]
        call {TRANSLATE:#x}
        mov  edx, dword ptr [ebp - 0xc]
        mov  eax, dword ptr [ebp - 4]
        call {LSTRASG:#x}
    a_no:
        xor  ebx, ebx
        jmp  a_out
    a_yes:
        mov  ebx, 1
    a_out:
        lea  eax, [ebp - 8]
        call {LSTRCLR:#x}
        lea  eax, [ebp - 0xc]
        call {LSTRCLR:#x}
        mov  eax, ebx
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """, va, "esi", {"MAP": AOWHSMAP, "NEG": NOTENOUGHGOLD})


def build_post(va, at):
    """api_post(EAX tower, DL player) -> EAX 0/1: the re-roll event, posted as Buy posts its."""
    return pic(f"""
        push ebx
        push esi
        push edi
        push ebp
        mov  ebx, eax
        movsx edi, dl
        {{ANC}}
        mov  eax, ebx
        mov  edx, edi
        xor  ecx, ecx
        call {at['api_can']:#x}
        test eax, eax
        je   p_no
        mov  eax, dword ptr [esi + {{MAP}}]
        mov  eax, dword ptr [eax + 0x140]
        mov  edx, edi
        call {GETPLAYERS:#x}
        call {GETBUSY:#x}
        test al, al
        jne  p_no
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x160]
        mov  ebp, eax
        mov  edx, ebp
        mov  eax, ebx
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x164]
        mov  dword ptr [ebp + 0x18], {ACT:#x}
        mov  dword ptr [ebp + 0x20], edi
        mov  dword ptr [ebp + 0x24], 0
        mov  edx, edi
        mov  eax, dword ptr [esi + {{MAP}}]
        mov  eax, dword ptr [eax + 0x23c]
        call {GETTOKENCTL:#x}
        mov  edx, ebp
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x10]
        mov  eax, ebp
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x2c]
        mov  eax, 1
        jmp  p_out
    p_no:
        xor  eax, eax
    p_out:
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va, "esi", {"MAP": AOWHSMAP})


def build_rexec(va, at):
    """rexec(EAX tower, EDX TE), on every peer.  Frame: -4 / -8 the old offers."""
    return pic(f"""
        push ebp
        mov  ebp, esp
        sub  esp, 8
        push ebx
        push esi
        push edi
        mov  ebx, eax
        mov  edi, dword ptr [edx + 0x20]
        {{ANC}}
        mov  eax, ebx
        call {at['rerollable']:#x}
        test eax, eax
        je   x_local
        mov  eax, dword ptr [esi + {{MAP}}]
        mov  eax, dword ptr [eax + 0x140]
        mov  edx, edi
        call {GETPLAYERS:#x}
        test eax, eax
        je   x_local
        cmp  dword ptr [eax + 0xc4], {COST}
        jl   x_local
        push eax
        mov  eax, dword ptr [ebx + 0x34]
        mov  dword ptr [ebp - 4], eax
        mov  eax, dword ptr [ebx + 0x38]
        mov  dword ptr [ebp - 8], eax
        xor  edx, edx
        mov  eax, ebx
        call {DUAL_ROLL:#x}
        pop  eax
        cmp  dword ptr [ebx + 0x34], 0
        jne  x_pay
        mov  edx, dword ptr [ebp - 4]
        mov  dword ptr [ebx + 0x34], edx
        mov  edx, dword ptr [ebp - 8]
        mov  dword ptr [ebx + 0x38], edx
        jmp  x_local
    x_pay:
        mov  edx, dword ptr [eax + 0xc4]
        sub  edx, {COST}
        call {SETGEMS:#x}
    x_local:
        mov  eax, dword ptr [esi + {{MAP}}]
        movsx eax, byte ptr [eax + 0xa5]
        cmp  eax, edi
        jne  x_out
        mov  eax, ebx
        call {ENTER:#x}
    x_out:
        pop  edi
        pop  esi
        pop  ebx
        mov  esp, ebp
        pop  ebp
        ret
    """, va, "esi", {"MAP": AOWHSMAP})


ORDER = ["fresh", "rerollable", "api_can", "api_post", "rexec"]
BUILDERS = {"fresh": build_fresh, "rerollable": build_rerollable, "api_can": build_can,
            "api_post": build_post, "rexec": build_rexec}


def layout():
    # a jump's encoding can depend on its distance, so pack until the addresses stop moving
    at = {n: BODY for n in ORDER}
    for _ in range(6):
        va, new = BODY, {}
        for n in ORDER:
            new[n] = va
            va = (va + len(BUILDERS[n](va, at)) + 0xF) & ~0xF
        if new == at:
            break
        at = new
    else:
        raise AssertionError("the layout does not settle")
    caves = [("entries", E_VIS, build_entries(E_VIS, at)), ("cave_rx", CAVE_RX, build_rx(CAVE_RX, at))]
    caves += [(n, at[n], BUILDERS[n](at[n], at)) for n in ORDER]
    at.update({"entries": E_VIS, "cave_rx": CAVE_RX})
    assert len(caves[0][2]) <= CAVE_RX - E_VIS and CAVE_RX + len(caves[1][2]) <= BODY
    return at, caves


AT, CAVES = layout()
call_to = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
HOOKS = [(RX_SITE, RX_VAN, call_to(RX_SITE, CAVE_RX) + b"\x90")]
INTERIOR = [(RX_SITE, RX_SITE + len(RX_VAN), RX_FN[0], RX_FN[1])]
assert max(va + len(b) for _n, va, b in CAVES) <= SLOT[1]


# ================================================================ checks
def checks(d):
    rb = lambda va, n: bytes(d[P.va2off(d, va):P.va2off(d, va) + n])
    rd = lambda va: struct.unpack("<I", rb(va, 4))[0]
    for va, want, what in PREMISES:
        if rb(va, len(want)) != want:
            sys.exit("ABORT: %s -- %08X is %s, not %s" % (what, va, rb(va, len(want)).hex(" "), want.hex(" ")))
    for k, want, what in VMT_SLOTS:
        if rd(TOWER_VMT + k) != want:
            sys.exit("ABORT: %s -- reads %08X" % (what, rd(TOWER_VMT + k)))
    w = dual()
    for name, va in (("cave_list", DUAL_LIST), ("cave_roll", DUAL_ROLL), ("cave_exec", DUAL_EXEC)):
        blob = next((b for n, v, b in w.CAVES if n == name and v == va), None)
        if blob is None:
            sys.exit("ABORT: build_wizardtower_dual.py no longer puts %s at %08X" % (name, va))
        if rb(va, len(blob)) != blob:
            sys.exit("ABORT: %s at %08X is not build_wizardtower_dual.py's (apply it first)" % (name, va))
    sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
    from aowsyms import get_symbols
    exp = get_symbols("AoWEPACK.dpl")[2]
    for va, want in ((BUY, "WizardsTower.TWizardsTower.Buy"), (ENTER, "WizardsTower.TWizardsTower.Enter")):
        if exp.get(va) != want:
            sys.exit("ABORT: the export at %08X is %s, not %s" % (va, exp.get(va), want))


def exe_half_installed():
    """True when build_tower_reroll_exe.py's hooks are in AoWz.exe (it calls the entries)."""
    spec = importlib.util.spec_from_file_location("trexe", os.path.join(HERE, "build_tower_reroll_exe.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.installed()


# ================================================================ emulation
def emulate():
    """The caves on stub objects (unicorn), with build_wizardtower_dual.py's cave_list and
    cave_roll running for real, and the hook entered at vanilla ExecuteTE's own `cmp` 0x557D5DCA.
    Stubbed: the spell control (GetCount/GetSpell, each spell's GetEnabled), TAoWHSMap.Random (a
    script), GetPlayers, GetBusy, SetGems, the string routines, Enter, the tower's CreateTE/SetupTE,
    the token control and the event's Release."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
    d = bytearray(open(P.TARGET, "rb").read())
    w = dual()
    for _n, va, blob in list(w.CAVES) + list(CAVES):
        o = P.va2off(d, va)
        d[o:o + len(blob)] = blob
    for va, _van, new in HOOKS:
        o = P.va2off(d, va)
        d[o:o + len(new)] = new
    ok = [True]

    def check(name, cond, detail=""):
        ok[0] = ok[0] and bool(cond)
        print("  %-66s %s%s" % (name, "PASS" if cond else "FAIL", ("  " + str(detail)) if detail else ""))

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
    s32 = lambda a: struct.unpack("<i", bytes(mu.mem_read(a, 4)))[0]
    w8 = lambda a, v: mu.mem_write(a, bytes([v & 0xFF]))
    R = lambda n: mu.reg_read(getattr(X, "UC_X86_REG_" + n.upper()))
    W = lambda n, v: mu.reg_write(getattr(X, "UC_X86_REG_" + n.upper()), v & 0xFFFFFFFF)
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

    def ret(v):
        W("eax", v)

    # the spell control: ids 1..12; sphere (spell+0x20) and tier (+0x21) below, all enabled
    SPELLS = {1: (3, 1), 2: (3, 1), 3: (3, 2), 4: (3, 3), 5: (4, 1), 6: (4, 2), 7: (5, 1),
              8: (3, 4), 9: (4, 1), 10: (6, 1), 11: (3, 1), 12: (4, 3)}
    spell_vmt = alloc(0x100) + 0x40
    w32(spell_vmt + 0x64, stub(None, lambda: ret(1)))
    sobj = {}
    for sid, (sph, tier) in SPELLS.items():
        a = alloc(0x40)
        w32(a, spell_vmt)
        w8(a + 0x20, sph)
        w8(a + 0x21, tier)
        sobj[sid] = a
    hsset, ctl = alloc(0x100), alloc(0x20)
    w32(0x558FA044, hsset)
    w32(hsset + 0x84, ctl)
    stub(w.GETCOUNT, lambda: ret(13))
    stub(w.GETSPELL, lambda: ret(sobj.get(R("edx"), 0)))
    rolls, script = [], []

    def random():
        n = R("edx")
        v = script.pop(0) % n if script else 0
        rolls.append((n, v))
        ret(v)
    stub(w.RANDOM, random)
    MAP = alloc(0x400)
    w32(AOWHSMAP, MAP)
    w8(MAP + 0x193, 0)
    w8(MAP + 0xA5, 2)
    w32(MAP + 0x140, 0x1400)
    w32(MAP + 0x23C, 0x7070)
    players = {2: alloc(0x100), 3: alloc(0x100)}
    stub(GETPLAYERS, lambda: ret(players.get(struct.unpack("<i", struct.pack("<I", R("edx")))[0], 0)))
    busy = [0]
    stub(GETBUSY, lambda: ret(busy[0]))
    stub(SETGEMS, lambda: (w32(R("eax") + 0xC4, R("edx")), log.append(("setgems", R("eax"), s32(R("eax") + 0xC4)))))
    stub(ENTER, lambda: log.append(("enter", R("eax"))))
    strs = {}

    def mkstr(s):
        b = s.encode()
        a = alloc(len(b) + 12) + 8
        w32(a - 8, 0xFFFFFFFF)
        w32(a - 4, len(b))
        mu.mem_write(a, b + b"\0")
        return a
    w32(NOTENOUGHGOLD, 0x558E9000)                       # the cell -> a resourcestring record
    stub(LOADRES, lambda: (log.append(("loadres", R("eax"))), w32(R("edx"), mkstr("Not enough gold"))))
    stub(TRANSLATE, lambda: w32(R("edx"), R("eax")))
    stub(LSTRASG, lambda: w32(R("eax"), R("edx")))
    stub(LSTRCLR, lambda: w32(R("eax"), 0))
    lstr = lambda p: bytes(mu.mem_read(p, r32(p - 4))).decode()

    te_vmt = alloc(0x80) + 0x40
    w32(te_vmt + 0x2C, stub(None, lambda: log.append(("release", R("eax")))))
    tes = []
    tower_vmt = alloc(0x200) + 0x40

    def create_te():
        t = alloc(0x30)
        w32(t, te_vmt)
        tes.append(t)
        ret(t)
    w32(tower_vmt + 0x160, stub(None, create_te))
    w32(tower_vmt + 0x164, stub(None, lambda: log.append(("setup", R("eax"), R("edx")))))
    tc_vmt = alloc(0x80) + 0x40
    tc = alloc(0x10)
    w32(tc, tc_vmt)
    w32(tc_vmt + 0x10, stub(None, lambda: log.append(("submit", R("eax"), R("edx")))))
    stub(GETTOKENCTL, lambda: (log.append(("tokctl", R("eax"), R("edx"))), ret(tc)))

    def tower(random_=1, rolled=0, a=1, b=2, spheres=1 << 3, levels=0b0001):
        t = alloc(0x40)
        w32(t, tower_vmt)
        w8(t + 0x30, random_)
        mu.mem_write(t + 0x31, struct.pack("<H", spheres))
        w8(t + 0x33, 1)
        w32(t + 0x34, a)
        w32(t + 0x38, b)
        w8(t + 0x3C, levels)
        w8(t + 0x3D, rolled)
        return t

    def call(va, regs, stops=(), retaddr=STOP, push=()):
        esp = STACK + 0x8000 - 4
        w32(esp, retaddr)
        for v in push:
            esp -= 4
            w32(esp, v)
        W("esp", esp)
        for n, v in regs.items():
            W(n, v)
        stop = set(stops)

        def hook(uc, addr, size, _):
            if addr in stop:
                uc.emu_stop()
                return
            if addr in stubs:
                stubs[addr]()
        h = mu.hook_add(UC_HOOK_CODE, hook)
        try:
            mu.emu_start(va, STOP if retaddr == STOP else 0)
        finally:
            mu.hook_del(h)
        return {n: R(n) for n in ("eax", "ebx", "esi", "edi", "ebp", "esp", "eip")}

    gold = lambda p: s32(players[p] + 0xC4)
    vis = lambda t: call(E_VIS, {"eax": t})["eax"] & 0xFF
    # Earth (sphere 3), level 1: spells 1, 2, 11 eligible
    T = tower()
    check("vis: random tower, 3 eligible > 2 offers -> 1", vis(T) == 1)
    check("vis: Custom tower (+0x30 0, +0x3D 0) -> 0", vis(tower(random_=0)) == 0)
    check("vis: Custom tower left empty, rolled (+0x3D 1) -> 1", vis(tower(random_=0, rolled=1)) == 1)
    check("vis: no offer at all -> 0", vis(tower(a=0, b=0)) == 0)
    check("vis: nil tower -> 0", vis(0) == 0)
    check("vis: Earth level 3, one spell (4) offered -> 0", vis(tower(a=4, b=0, levels=0b0100)) == 0)
    check("vis: Earth+Air level 1, 6 eligible -> 1", vis(tower(a=1, b=5, spheres=(1 << 3) | (1 << 4))) == 1)
    check("vis: Earth levels 1+2, offers 1,3 of 4 -> 1", vis(tower(a=1, b=3, levels=0b0011)) == 1)
    off_vmt = alloc(0x100) + 0x40
    w32(off_vmt + 0x64, stub(None, lambda: ret(0)))
    w32(sobj[11], off_vmt)
    check("vis: Earth level 1 with spell 11 disabled: list {1, 2} = the offers -> 0", vis(tower()) == 0)
    w32(sobj[11], spell_vmt)

    err = alloc(4)
    can = lambda t, p, e=err: call(E_CAN, {"eax": t, "edx": p, "ecx": e})["eax"] & 0xFF
    w32(players[2] + 0xC4, 199)
    w32(err, mkstr("stale"))
    check("can: 199 gold -> 0, error = NotEnoughGold", can(T, 2) == 0 and r32(err) and lstr(r32(err)) == "Not enough gold")
    w32(players[2] + 0xC4, 200)
    check("can: 200 gold -> 1, error cleared", can(T, 2) == 1 and r32(err) == 0)
    check("can: Custom tower -> 0, no error", can(tower(random_=0), 2) == 0 and r32(err) == 0)
    check("can: no such player -> 0", can(T, 9) == 0)
    check("can: error pointer 0, 199 gold -> 0, no string built",
          (w32(players[2] + 0xC4, 199) or True) and (log.clear() or True) and can(T, 2, 0) == 0
          and not any(e[0] == "loadres" for e in log))

    # ---- post
    w32(players[2] + 0xC4, 500)
    log.clear()
    o = call(E_POST, {"eax": T, "edx": 2})
    t = tes[-1]
    check("post: returns 1", o["eax"] & 0xFF == 1)
    check("post: TE set up by the tower, action ACT, player 2, +0x24 0",
          ("setup", T, t) in log and r32(t + 0x18) == ACT and r32(t + 0x20) == 2 and r32(t + 0x24) == 0)
    check("post: player 2's token control, submitted, released",
          ("tokctl", 0x7070, 2) in log and ("submit", tc, t) in log and ("release", t) in log)
    check("post: no gold charged by the click", gold(2) == 500)
    n = len(tes)
    busy[0] = 1
    check("post: busy -> 0, no event", call(E_POST, {"eax": T, "edx": 2})["eax"] & 0xFF == 0 and len(tes) == n)
    busy[0] = 0
    w32(players[2] + 0xC4, 150)
    check("post: 150 gold -> 0, no event", call(E_POST, {"eax": T, "edx": 2})["eax"] & 0xFF == 0 and len(tes) == n)
    check("post: Custom tower -> 0, no event",
          call(E_POST, {"eax": tower(random_=0), "edx": 2})["eax"] & 0xFF == 0 and len(tes) == n)

    # ---- the hook, entered at vanilla's `cmp dword [esi+0x18],1`
    te = alloc(0x30)

    def at_hook(t, action, player=2):
        w32(te + 0x18, action)
        w32(te + 0x20, player)
        w32(te + 0x24, 0)
        return call(0x557D5DCA, {"ebx": t, "esi": te, "edi": 0x5151, "ebp": STACK + 0x9000},
                    stops=(0x557D5DD4, RX_SKIP))

    w32(players[2] + 0xC4, 250)
    T = tower(a=1, b=2)
    log.clear()
    rolls.clear()
    o = at_hook(T, 1)
    check("hook: a buy (action 1) continues at 0x557D5DD4, nothing else",
          o["eip"] == 0x557D5DD4 and not rolls and gold(2) == 250 and not log)
    o = at_hook(T, 7)
    check("hook: another action leaves for 0x557D5E93, nothing else",
          o["eip"] == RX_SKIP and not rolls and gold(2) == 250 and not log)
    base = STACK + 0x8000 - 4
    script[:] = [2, 0]
    o = at_hook(T, ACT)
    check("hook: re-roll leaves for 0x557D5E93, EBX/ESI/EDI/EBP/ESP kept",
          o["eip"] == RX_SKIP and o["ebx"] == T and o["esi"] == te and o["edi"] == 0x5151
          and o["ebp"] == STACK + 0x9000 and o["esp"] == base)
    a_, b_ = r32(T + 0x34), r32(T + 0x38)
    check("re-roll: two synced draws, Random(3) then Random(2)", rolls == [(3, 2), (2, 0)], rolls)
    check("re-roll: new offers drawn from the eligible list {1, 2, 11}, different",
          {a_, b_} <= {1, 2, 11} and a_ != b_ and (a_, b_) != (1, 2), (a_, b_))
    check("re-roll: 250 -> 50 gold", gold(2) == 50)
    check("re-roll: the local roller's window reopens (Enter)", ("enter", T) in log)
    log.clear()
    rolls.clear()
    before = (r32(T + 0x34), r32(T + 0x38))
    at_hook(T, ACT)
    check("re-roll at 50 gold: no draw, no charge, offers kept, window reopens",
          not rolls and gold(2) == 50 and (r32(T + 0x34), r32(T + 0x38)) == before and ("enter", T) in log)
    w32(players[3] + 0xC4, 300)
    log.clear()
    script[:] = [0, 0]
    at_hook(T, ACT, player=3)
    check("re-roll by player 3 on player 2's machine: charged, no Enter here",
          gold(3) == 100 and not any(e[0] == "enter" for e in log))
    C = tower(random_=0, a=4, b=0)
    w32(players[2] + 0xC4, 900)
    log.clear()
    rolls.clear()
    at_hook(C, ACT)
    check("re-roll event on a Custom tower: nothing but the reopen",
          not rolls and gold(2) == 900 and r32(C + 0x34) == 4 and ("enter", C) in log)
    check("all checks", ok[0])
    return ok[0]


def go(argv):
    d = open(P.TARGET, "rb").read()
    checks(d)
    if "--undo" in argv and exe_half_installed():
        sys.exit("ABORT: build_tower_reroll_exe.py is installed and calls these entries; undo it first")
    run("build_tower_reroll", HOOKS, CAVES, SLOT, INTERIOR, argv)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--emulate" in argv:
        sys.exit(0 if emulate() else 1)
    print("  caves: " + ", ".join("%s %08X" % (n, va) for n, va, _b in CAVES))
    print("  slot used: %d of %d B" % (max(va + len(b) for _n, va, b in CAVES) - SLOT[0], SLOT[1] - SLOT[0]))
    go(argv)
