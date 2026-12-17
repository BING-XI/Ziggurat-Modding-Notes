#!/usr/bin/env python
r"""
build_tower_reroll_exe.py -- the Reroll button in the Wizard's Tower window (AoWz.exe half of
build_tower_reroll.py).  Owner's design 2026-11-07: paying the tower COST gold re-rolls the
spells it offers; a tower with a hand-picked spell has no button.

THE FORM (TWIZARDSTOWERDLG at VA 0x00600D80, 0x242F B, as build_wizardtower_dual_exe.py leaves
  it; that form is the --undo source).  Length-neutral rewrite:
    + a TAOWButton "RerollBtn" (GenericB 19/22/25, Age10, "Reroll", WinLeft 162, WinTop 287,
      WinWidth 62, ToolTip "Draws new offers for <COST> gold.", OnClick = CancelBtnClick: the
      form's method table has no spare name, so the hook C below tells it apart by name); no
      Alignment, like NextBtn: awNone keeps WinLeft/WinTop;
    - the button row re-pitched to four 62-wide buttons 8 apart: Buy 22 (awLeft), Next 92,
      Reroll 162, Cancel 232 (awRight, RightOffset 22; its WinLeft is the designer value);
    - paid for by the zero Alignment.*Percent properties of BCeltL, CancelBtn and BuyBtn.
      TAOWAlignment is made by TObject.Create (TAoWComponent.Create 0x59802340, aowInt.dpl), so
      every field starts 0, and those twelve properties are field-direct writes (RTTI SetProc
      FF0000xx, no default): reading a 0 into them changes nothing.  The stream is zero-padded
      to its old length.

SITES
  show    0x0044BB6C  TWizardsTowerDlg.Show's `mov dl,1 / mov eax,[ebx+0x5C]` before Dlg.Visible
          (5 B; also the target of Show's `jmp` from the offer path) -> call cave_show:
          RerollBtn.Visible := E_VIS(tower), then the two instructions.  Every Show passes here:
          the first open, the Next toggle and the reopen after a re-roll.
  cancel  0x0044BBE2  CancelBtnClick's `xor edx,edx / call <click sound>` (7 B, EDX = Sender
          until here) -> call cave_cancel + 2 nop.  Any Sender but RerollBtn: the two
          instructions.  RerollBtn: the click sound, then do_reroll, and CancelBtnClick's
          epilogue (pop ebx / ret) without its hide.
  do_reroll: tower = [[dlg+0x90]+0x18]; E_CAN(tower, local player, &error) -- refused: the
          error, if any, through map ShowWarning (vmt +0x114, as BuyBtnClick shows Buy's);
          allowed: Dlg.Visible := False first (DlgHide releases the event log), then
          E_POST(tower, local player).  The DLL reopens the window when the event executes.
  The three entries are reached as [0x0045E7E0] (the IAT slot of TWizardsTower.Buy) + (entry -
  0x557D5FF0), so they follow the package wherever it loads.

Slot 0x0062DC00-0x0062DDFF (.hcol, RWX), exclusive.  Absolute addresses (the exe never rebases).
No RNG.  Needs build_tower_reroll.py applied (every tower window calls E_VIS) and
build_wizardtower_dual_exe.py's form; undo this script before either.

    python build_scripts/build_tower_reroll_exe.py            dry run + state
    python build_scripts/build_tower_reroll_exe.py --apply
    python build_scripts/build_tower_reroll_exe.py --undo
    python build_scripts/build_tower_reroll_exe.py --dis
    python build_scripts/build_tower_reroll_exe.py --emulate  run the caves on stub objects (unicorn)
"""
import importlib.util, os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
from exe_patch import asm, run, GAME
import exe_patch as E
import zigexe
import dfm_edit as D


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [sys.argv[0]]
    try:
        spec.loader.exec_module(m)
    finally:
        sys.argv = argv
    return m


DLL = _load("tower_reroll", "build_tower_reroll.py")
DUALEXE = _load("wtdual_exe", "build_wizardtower_dual_exe.py")

SLOT = (0x0062DC00, 0x0062DE00)
DFM_VA, DFM_LEN = DUALEXE.DFM_VA, DUALEXE.DFM_LEN
IAT_BUY = 0x0045E7E0
MAPPTR = 0x0045DF7C                 # -> AoWEPACK's AoWE.AoWHSMap
SOUND, SOUND_OBJ = 0x00455DFC, 0x0045A420
LSTRCLR = 0x004010D8                # thunk -> VCL30 System.@LStrClr
SHOW = (0x0044B95C, 0x0044BBA8)
TIP = "Draws new offers for %d gold." % DLL.COST
NAME = "RerollBtn"

SITES = {
    "show":   (0x0044BB6C, bytes.fromhex("b2018b435c")),
    "cancel": (0x0044BBE2, bytes.fromhex("33d2e813a20000")),
}
ROW = {("BuyBtn", "WinWidth"): (84, 62), ("CancelBtn", "WinWidth"): (84, 62),
       ("CancelBtn", "WinLeft"): (210, 232), ("NextBtn", "WinLeft"): (116, 92),
       ("NextBtn", "WinWidth"): (84, 62)}
FREED_FROM = ("BCeltL", "CancelBtn", "BuyBtn")


# ---- the form -----------------------------------------------------------------------------------
def ss(s):
    return D.shortstr(s)


def prop(name, typ, payload):
    return ss(name) + bytes([typ]) + payload


def reroll_button():
    i8 = lambda v: struct.pack("<b", v)
    i16 = lambda v: struct.pack("<h", v)
    b = ss("TAOWButton") + ss(NAME)
    b += prop("Priority", D.I32, struct.pack("<i", 99999))
    b += prop("WinLeft", D.I16, i16(162))
    b += prop("WinTop", D.I16, i16(287))
    b += prop("AOWWindow", D.IDENT, ss("Dlg"))
    b += prop("ToolTip", D.IDENT, ss("General.ToolTip"))
    b += prop("ToolTipText.Strings", D.LIST, D.string_list([TIP]))
    b += prop("AOWFont", D.IDENT, ss("FontModule.Age10"))
    b += prop("BorderHeight", D.I8, i8(8))
    b += prop("BorderHeightSelected", D.I8, i8(9))
    b += prop("ILButton", D.IDENT, ss("IntGfxMod.GenericB"))
    b += prop("ILIndexDown", D.I8, i8(22))
    b += prop("ILIndexLit", D.I8, i8(25))
    b += prop("ILIndexUp", D.I8, i8(19))
    b += prop("Text", D.STR, ss("Reroll"))
    b += prop("TextColor", D.IDENT, ss("clBlack"))
    b += prop("TextSelColor", D.IDENT, ss("clWhite"))
    b += prop("WinWidth", D.I8, i8(62))
    b += prop("OnClick", D.IDENT, ss("CancelBtnClick"))
    return b + b"\x00\x00"


def base_form():
    """build_wizardtower_dual_exe.py's form: the state this script starts from and returns to."""
    return DUALEXE.build_dfm(DUALEXE.vanilla_dfm())[0]


def build_dfm(cur):
    w = D.walk(cur)
    assert not any(cur[w.consumed:]), "the base form has data after its root"
    edits, seen, dlg_at, freed = [], set(), None, 0
    for path, name, typ, s, e, val in w.props:
        comp = path.split("/")[-1]
        if name == "$class":
            if comp == "Dlg":
                dlg_at = s
            continue
        if comp in FREED_FROM and name.startswith("Alignment.") and name.endswith("Percent"):
            assert typ == D.I8 and val == 0, "%s.%s is not a zero Int8" % (comp, name)
            edits.append((s, e, b""))
            freed += e - s
        elif (comp, name) in ROW:
            old, new = ROW[(comp, name)]
            assert val == old, "%s.%s is %r, not %r" % (comp, name, val, old)
            nm = cur[s:s + 1 + cur[s]]
            if typ == D.I8:
                rep = nm + bytes([D.I8]) + struct.pack("<b", new)
            elif typ == D.I16:
                rep = nm + bytes([D.I16]) + struct.pack("<h", new)
            else:
                raise AssertionError("%s.%s is not an Int8/Int16" % (comp, name))
            assert len(rep) == e - s, "%s.%s would change length" % (comp, name)
            edits.append((s, e, rep))
            seen.add((comp, name))
    assert seen == set(ROW), "missing: %s" % (set(ROW) - seen)
    assert sum(1 for x in edits if x[2] == b"") == 3 * 6, "expected six Percent props on each of %s" % (FREED_FROM,)
    assert cur[dlg_at - 2:dlg_at] == b"\x00\x00", "Dlg is not preceded by NextBtn's two terminators"
    edits.append((dlg_at, dlg_at, reroll_button()))
    out = bytearray(cur[:w.consumed])
    for s, e, rep in sorted(edits, key=lambda t: (t[0], t[1]), reverse=True):
        out[s:e] = rep
    assert len(out) <= len(cur), "the form grew by %d B" % (len(out) - len(cur))
    spare = len(cur) - len(out)
    out += b"\x00" * spare
    w2 = D.walk(bytes(out))
    got = {(p.split("/")[-1], n): v for p, n, _t, _s, _e, v in w2.props}
    assert got[(NAME, "OnClick")] == "CancelBtnClick" and got[(NAME, "Text")] == "Reroll"
    assert got[("BuyBtn", "WinWidth")] == 62 and got[("NextBtn", "WinLeft")] == 92
    assert ("Dlg", "$class") in got and w2.consumed + spare == len(out)
    return bytes(out), freed, spare


# ---- caves --------------------------------------------------------------------------------------
def entry(reg, e):
    return f"""
        mov  {reg}, dword ptr [{IAT_BUY:#x}]
        add  {reg}, {e - DLL.BUY:#x}
        call {reg}"""


def build_isname(va):
    """EAX = component (or 0) -> EAX = 1 when its Name is RerollBtn (TComponent.FName +8)."""
    assert NAME == "RerollBtn"
    return asm("""
        test eax, eax
        je   i_no
        mov  eax, dword ptr [eax + 8]
        test eax, eax
        je   i_no
        cmp  dword ptr [eax - 4], 9
        jne  i_no
        cmp  dword ptr [eax], 0x6f726552
        jne  i_no
        cmp  dword ptr [eax + 4], 0x74426c6c
        jne  i_no
        cmp  byte ptr [eax + 8], 0x6e
        jne  i_no
        mov  eax, 1
        ret
    i_no:
        xor  eax, eax
        ret
    """, va)


def build_find(va, at):
    """EAX = dialog -> EAX = its RerollBtn (TComponent.FComponents +0x10) or 0."""
    return asm(f"""
        push esi
        push edi
        mov  esi, dword ptr [eax + 0x10]
        test esi, esi
        je   f_none
        mov  edi, dword ptr [esi + 8]
    f_loop:
        dec  edi
        js   f_none
        mov  eax, dword ptr [esi + 4]
        mov  eax, dword ptr [eax + edi*4]
        push eax
        call {at['isname']:#x}
        test eax, eax
        pop  eax
        je   f_loop
        jmp  f_out
    f_none:
        xor  eax, eax
    f_out:
        pop  edi
        pop  esi
        ret
    """, va)


def build_show(va, at):
    """At Show's 0x0044BB6C, EBX = dialog."""
    return asm(f"""
        push esi
        mov  eax, ebx
        call {at['find']:#x}
        test eax, eax
        je   s_done
        mov  esi, eax
        xor  eax, eax
        mov  ecx, dword ptr [ebx + 0x90]
        test ecx, ecx
        je   s_set
        mov  eax, dword ptr [ecx + 0x18]
        test eax, eax
        je   s_set
        {entry("ecx", DLL.E_VIS)}
    s_set:
        movzx edx, al
        mov  eax, esi
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x6c]
    s_done:
        pop  esi
        mov  dl, 1
        mov  eax, dword ptr [ebx + 0x5c]
        ret
    """, va)


def build_cancel(va, at):
    """At CancelBtnClick's 0x0044BBE2: EAX = the sound object, EBX = dialog, EDX = Sender;
    [esp] our return (0x0044BBE7), [esp+4] CancelBtnClick's saved EBX."""
    return asm(f"""
        push eax
        mov  eax, edx
        call {at['isname']:#x}
        test eax, eax
        pop  eax
        jne  c_reroll
        xor  edx, edx
        jmp  {SOUND:#x}
    c_reroll:
        xor  edx, edx
        call {SOUND:#x}
        mov  eax, ebx
        call {at['reroll']:#x}
        add  esp, 4
        pop  ebx
        ret
    """, va)


def build_reroll(va, at):
    """do_reroll(EAX dialog).  [esp] = the error string."""
    return asm(f"""
        push ebx
        push esi
        push edi
        push ebp
        push 0
        mov  ebx, eax
        mov  eax, dword ptr [ebx + 0x90]
        test eax, eax
        je   d_out
        mov  esi, dword ptr [eax + 0x18]
        test esi, esi
        je   d_out
        mov  eax, dword ptr [{MAPPTR:#x}]
        mov  eax, dword ptr [eax]
        movsx edi, byte ptr [eax + 0xa5]
        mov  ecx, esp
        mov  edx, edi
        mov  eax, esi
        {entry("ebp", DLL.E_CAN)}
        test al, al
        jne  d_go
        mov  edx, dword ptr [esp]
        test edx, edx
        je   d_out
        mov  eax, dword ptr [{MAPPTR:#x}]
        mov  eax, dword ptr [eax]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x114]
        jmp  d_out
    d_go:
        xor  edx, edx
        mov  eax, dword ptr [ebx + 0x5c]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x6c]
        mov  edx, edi
        mov  eax, esi
        {entry("ebp", DLL.E_POST)}
    d_out:
        mov  eax, esp
        call {LSTRCLR:#x}
        pop  eax
        pop  ebp
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)


ORDER = ["isname", "find", "show", "cancel", "reroll"]
BUILDERS = {"isname": lambda va, at: build_isname(va), "find": build_find, "show": build_show,
            "cancel": build_cancel, "reroll": build_reroll}


def layout():
    at = {n: SLOT[0] for n in ORDER}
    for _ in range(6):
        va, new = SLOT[0], {}
        for n in ORDER:
            new[n] = va
            va = (va + len(BUILDERS[n](va, at)) + 0xF) & ~0xF
        if new == at:
            break
        at = new
    else:
        raise AssertionError("the layout does not settle")
    caves = [("cave_" + n, at[n], BUILDERS[n](at[n], at)) for n in ORDER]
    assert max(va + len(b) for _n, va, b in caves) <= SLOT[1]
    return at, caves


AT, CAVES = layout()
rel = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))


def hooks():
    cur = base_form()
    new, _freed, _spare = build_dfm(cur)
    return [(SITES["show"][0], SITES["show"][1], rel(SITES["show"][0], AT["show"])),
            (SITES["cancel"][0], SITES["cancel"][1], rel(SITES["cancel"][0], AT["cancel"]) + b"\x90\x90"),
            (DFM_VA, cur, new)]


def installed():
    """True when the show hook is in the live exe (build_tower_reroll.py's --undo asks)."""
    d = open(os.path.join(GAME, zigexe.GAME_EXE), "rb").read()
    va, van = SITES["show"]
    o = E.va2off(d, va)
    return d[o:o + len(van)] == rel(va, AT["show"])


def checks():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    d = open(os.path.join(GAME, zigexe.GAME_EXE), "rb").read()
    rb = lambda va, n: d[E.va2off(d, va):E.va2off(d, va) + n]
    for va, want, what in (
            (0x00402E3C, b"\xff\x25" + struct.pack("<I", IAT_BUY), "the Buy thunk jumps through 0x0045E7E0"),
            (0x0044BC1F, bytes.fromhex("a17cdf4500"), "BuyBtnClick reads the map through 0x0045DF7C"),
            (0x0044BC45, bytes.fromhex("8b55fc8b08ff9114010000"), "BuyBtnClick shows Buy's error via map +0x114"),
            (0x0044BBDB, bytes.fromhex("a120a445008b00"), "CancelBtnClick's sound object is [[0x45A420]]"),
            (0x0044BBE9, bytes.fromhex("33d28b435c8b08ff516c5bc3"), "CancelBtnClick hides Dlg ([ebx+0x5C]), pop ebx / ret"),
            (0x0044B98E, bytes.fromhex("898390000000"), "Show stores the event log at dlg+0x90"),
            (0x0044B8E9, bytes.fromhex("8b435c"), "the hide routine's Dlg is dlg+0x5C")):
        if rb(va, len(want)) != want:
            sys.exit("ABORT: %s -- %08X is %s" % (what, va, rb(va, len(want)).hex(" ")))
    # nothing jumps into the middle of the show hook (Show's `jmp 0x44BB6C` lands on its start)
    lo, hi = SITES["show"][0], SITES["show"][0] + len(SITES["show"][1])
    o = E.va2off(d, SHOW[0])
    for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(d[o:o + SHOW[1] - SHOW[0]], SHOW[0]):
        if ins.mnemonic.startswith("j") or ins.mnemonic == "call":
            try:
                t = int(ins.op_str, 16)
            except ValueError:
                continue
            if lo < t < hi:
                sys.exit("ABORT: %08X jumps into the show hook" % ins.address)
    # the DLL half must be there before any tower window calls E_VIS
    import aowepack_patch as P
    dd = open(P.TARGET, "rb").read()
    for n, va, blob in DLL.CAVES:
        if dd[P.va2off(dd, va):P.va2off(dd, va) + len(blob)] != blob and "--apply" in sys.argv:
            sys.exit("ABORT: build_tower_reroll.py is not applied (%s at %08X); apply it first" % (n, va))


# ================================================================ emulation
def emulate():
    """The caves on stub objects (unicorn), entered at their hook sites in the live exe image:
    Show's tail at 0x0044BB6C and CancelBtnClick from its entry 0x0044BBD8.  Stubbed: the three
    DLL entries (behind a fake Buy address in the IAT slot), SetVisible, the click sound,
    ShowWarning and LStrClr."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn import x86_const as X
    d = bytearray(open(os.path.join(GAME, zigexe.GAME_EXE), "rb").read())
    for _n, va, blob in CAVES:
        o = E.va2off(d, va)
        d[o:o + len(blob)] = blob
    for va, _van, new in hooks():
        o = E.va2off(d, va)
        d[o:o + len(new)] = new
    ok = [True]

    def check(name, cond, detail=""):
        ok[0] = ok[0] and bool(cond)
        print("  %-66s %s%s" % (name, "PASS" if cond else "FAIL", ("  " + str(detail)) if detail else ""))

    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    _e, secs = E.sections(d)
    mu.mem_map(E.BASE, 0x240000)
    for vs, sva, rs, ra in secs:
        if rs:
            mu.mem_write(E.BASE + sva, bytes(d[ra:ra + rs]))
    HEAP, STACK, STOP, FAKE = 0x10000000, 0x20000000, 0x30000000, 0x50000000
    mu.mem_map(HEAP, 0x100000)
    mu.mem_map(STACK, 0x10000)
    mu.mem_map(STOP, 0x1000)
    mu.mem_write(STOP, b"\xC3" * 0x1000)
    mu.mem_map(FAKE, 0x200000)
    w32 = lambda a, v: mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
    r32 = lambda a: struct.unpack("<I", bytes(mu.mem_read(a, 4)))[0]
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

    def mkstr(s):
        b = s.encode()
        a = alloc(len(b) + 12) + 8
        w32(a - 8, 0xFFFFFFFF)
        w32(a - 4, len(b))
        mu.mem_write(a, b + b"\0")
        return a

    # the DLL entries, behind a fake TWizardsTower.Buy
    fake_buy = FAKE + 0x1000
    w32(IAT_BUY, fake_buy)
    at_fake = lambda e: fake_buy + (e - DLL.BUY)
    vis_val, can_val, can_err = [1], [1], [None]
    stub(at_fake(DLL.E_VIS), lambda: (log.append(("vis", R("eax"))), W("eax", vis_val[0])))

    def can():
        log.append(("can", R("eax"), R("edx") & 0xFF, R("ecx")))
        if can_err[0]:
            w32(R("ecx"), mkstr(can_err[0]))
        W("eax", can_val[0])
    stub(at_fake(DLL.E_CAN), can)
    stub(at_fake(DLL.E_POST), lambda: (log.append(("post", R("eax"), R("edx") & 0xFF)), W("eax", 1)))
    stub(SOUND, lambda: log.append(("sound", R("eax"), R("edx"))))
    stub(LSTRCLR, lambda: (log.append(("lstrclr", r32(R("eax")))), w32(R("eax"), 0)))
    MAP, map_vmt = alloc(0x200), alloc(0x200) + 0x40
    w32(MAP, map_vmt)
    w8(MAP + 0xA5, 2)
    mapcell = alloc(4)
    w32(mapcell, MAP)
    w32(MAPPTR, mapcell)
    w32(map_vmt + 0x114, stub(None, lambda: log.append(
        ("warn", bytes(mu.mem_read(R("edx"), r32(R("edx") - 4))).decode()))))
    sobj, scell = alloc(0x20), alloc(4)
    w32(scell, sobj)
    w32(SOUND_OBJ, scell)

    ctl_vmt = alloc(0x100) + 0x40
    w32(ctl_vmt + 0x6C, stub(None, lambda: log.append(("visible", R("eax"), R("edx") & 0xFF))))

    def comp(name):
        c = alloc(0x40)
        w32(c, ctl_vmt)
        w32(c + 8, mkstr(name) if name else 0)
        return c
    dlg = alloc(0x100)
    tower, evlog = alloc(0x40), alloc(0x40)
    w32(evlog + 0x18, tower)
    w32(dlg + 0x90, evlog)
    dlgwin, buy, nxt, rr, cancel, close, anon = (comp("Dlg"), comp("BuyBtn"), comp("NextBtn"),
                                                 comp("RerollBtn"), comp("CancelBtn"), comp("Close"), comp(None))
    near = comp("RerollBtx")
    w32(dlg + 0x5C, dlgwin)
    lst, items = alloc(0x10), alloc(0x40)
    comps = [buy, nxt, near, rr, cancel, anon, close, dlgwin]
    for i, c in enumerate(comps):
        w32(items + 4 * i, c)
    w32(lst + 4, items)
    w32(lst + 8, len(comps))
    w32(dlg + 0x10, lst)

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
            if addr in stubs:
                stubs[addr]()
        h = mu.hook_add(UC_HOOK_CODE, hook)
        try:
            mu.emu_start(va, STOP if retaddr == STOP else 0)
        finally:
            mu.hook_del(h)
        return {n: R(n) for n in ("eax", "ebx", "esi", "edi", "ebp", "esp", "eip", "edx")}

    # ---- Show's tail
    for v in (1, 0):
        vis_val[0] = v
        log.clear()
        o = call(SITES["show"][0], {"ebx": dlg, "esi": 0x5E5E, "edi": 0x5D5D}, stops=(0x0044BB71,))
        check("show (E_VIS = %d): E_VIS(tower), RerollBtn.Visible := %d" % (v, v),
              log == [("vis", tower), ("visible", rr, v)], log)
        check("show: resumes at 0x0044BB71 with EAX = Dlg, DL = 1, EBX/ESI/EDI kept",
              o["eip"] == 0x0044BB71 and o["eax"] == dlgwin and o["edx"] & 0xFF == 1
              and o["ebx"] == dlg and o["esi"] == 0x5E5E and o["edi"] == 0x5D5D)
    w32(dlg + 0x90, 0)
    log.clear()
    call(SITES["show"][0], {"ebx": dlg}, stops=(0x0044BB71,))
    check("show with no event log: hidden, E_VIS not called", log == [("visible", rr, 0)], log)
    w32(dlg + 0x90, evlog)
    w32(lst + 8, 2)
    log.clear()
    o = call(SITES["show"][0], {"ebx": dlg}, stops=(0x0044BB71,))
    check("show on a form without RerollBtn: nothing", not log and o["eax"] == dlgwin)
    w32(lst + 8, len(comps))

    # ---- CancelBtnClick
    base = STACK + 0x8000 - 4

    def click(sender):
        log.clear()
        return call(0x0044BBD8, {"eax": dlg, "edx": sender, "ebx": 0xB0B0})
    for who, name in ((cancel, "CancelBtn"), (close, "Close"), (near, "RerollBtx"), (0, "nil")):
        o = click(who)
        check("cancel from %s: sound, Dlg hidden, nothing else" % name,
              log == [("sound", sobj, 0), ("visible", dlgwin, 0)] and o["ebx"] == 0xB0B0
              and o["esp"] == base + 4, log)
    can_val[0], can_err[0] = 1, None
    o = click(rr)
    check("reroll allowed: sound, E_CAN(tower, 2, &err), hide, E_POST(tower, 2)",
          [e[0] for e in log] == ["sound", "can", "visible", "post", "lstrclr"] and log[1][:3] == ("can", tower, 2)
          and log[2] == ("visible", dlgwin, 0) and log[3] == ("post", tower, 2), log)
    check("reroll: returns to CancelBtnClick's caller, EBX restored", o["ebx"] == 0xB0B0 and o["esp"] == base + 4)
    can_val[0], can_err[0] = 0, "Not enough gold"
    o = click(rr)
    check("reroll refused with an error: ShowWarning, window kept, no post",
          ("warn", "Not enough gold") in log and not any(e[0] in ("post", "visible") for e in log)
          and o["ebx"] == 0xB0B0 and o["esp"] == base + 4, log)
    check("reroll refused: the error string freed", log[-1][0] == "lstrclr" and log[-1][1] != 0, log[-1])
    can_err[0] = None
    o = click(rr)
    check("reroll refused silently (busy): no warning, no post, window kept",
          not any(e[0] in ("post", "visible", "warn") for e in log), log)
    w32(dlg + 0x90, 0)
    o = click(rr)
    check("reroll with no event log: sound only", [e[0] for e in log] == ["sound", "lstrclr"], log)
    w32(dlg + 0x90, evlog)
    check("all checks", ok[0])
    return ok[0]


def main():
    argv = sys.argv[1:]
    if "--emulate" in argv:
        sys.exit(0 if emulate() else 1)
    checks()
    cur = base_form()
    new, freed, spare = build_dfm(cur)
    print("  form: %d B; RerollBtn %d B; %d B of zero Alignment.*Percent dropped; %d B zero-padded"
          % (len(cur), len(reroll_button()), freed, spare))
    print("  layout:", ", ".join("%s %08X" % (n, v) for n, v in AT.items()))
    run("build_tower_reroll_exe -- the Reroll button", hooks(), CAVES, SLOT, argv)


if __name__ == "__main__":
    main()
