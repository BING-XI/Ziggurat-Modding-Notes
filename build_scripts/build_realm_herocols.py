#!/usr/bin/env python
r"""
build_realm_herocols.py -- the Realm window's Heroes tab gains two columns, "Turn Met" (the turn the
hero joined) and "Experience" ("XP/next level", "Max" at the top level).  Ported from AoWx 1.37.422
(Inioch); his addresses below are AoWx's own and were re-derived on Ziggurat's binaries 2026-11-21.
Owner's ruling 2026-11-21: add the save field.

THE STORED VALUE (AoWEPACK.dpl, PIC)
  THero's instance is 0x9C; +0x98 is its last field (a byte), so +0x99..+0x9B is alignment padding.
  No vanilla or Ziggurat code touches +0x99..+0x9B of a THero (scanned).  The join turn lives in the
  word +0x9A, as in AoWx:
      0xFFFF  not recorded (a hero from a save made before this) -> the column shows "-"
      0       on the map when the game started -> shows "1"
      n       the day counter (map +0x174) when THero.SetPlayer gave it to a player, clamped 1..0xFFFE
  Stream: THero.ReadWrite gets property 0x10060 (AoWx's id; ids in the THero chain are 2..0x131 and
  0x400, build_heroskill_keep.py) through the stream's rwWord (VMT +0x34), written as value+1:
  rwWord writes nothing for 0 and reads an absent id as 0, so 0xFFFF costs nothing in a save and an
  old save reads back 0xFFFF.  TLeader.ReadWrite calls THero.ReadWrite, so leaders carry it too.  An
  older Ziggurat ignores the id.  Display only: no game rule reads it.

  rw     0x55788B02  THero.ReadWrite, `lea edx,[edi+0x50] / mov ecx,0x27` (8 B, before the tag-0x27
                     rwInteger; also the target of the `jne` at 0x55788AEE) -> jmp cave_rw
  sp     0x557872DF  THero.SetPlayer, `cmp byte [esi+0x24],0xFF / je` (6 B, after the same-owner
                     return) -> jmp cave_sp: BL = new owner; a real player stamps the day
  snm    0x55756F89  TTurnPlayerControl.StartNewMap's `call TPlayerControl.StartNewMap`  -> thunk_snm
  dsm    0x55758B33  TPBEMPlayerControl.StartNewMap's `call DefaultStartMap`            -> thunk_dsm
  sim    0x55759363  TSimultaniousPlayerControl.StartNewMap's `call TPlayerControl.StartNewMap`
                     -> thunk_snm.  Each thunk calls the original, then `pass`: every hero in every
                     player's hero list (TPlayer +0x80 -> +8, a TList) still at 0xFFFF gets 0.
                     Loading a save does not run StartNewMap, so old saves keep "-".
  Caves 0x558DB000..0x558DB1FF, exclusive.  The map is reached through a call/pop anchor
  (link VA 0x558FA040).  No RNG: nothing here draws.

THE COLUMNS (AoWz.exe, absolute addresses -- the exe never rebases)
  Form: TREALMWIN (RCDATA, file 0x15F0B4, 57682 B, entry 0x730C0; byte-identical to the root
  AoW.exe's, which is the --undo source).  Rewritten in place, smaller, as AoWx's: T5Turn and T5Exp
  (clones of T5Health) after T5Level, T5STurn and T5SExp (clones of T5SHealth) after T5SLevel;
  T5Name/T5SName 230 -> 132 wide, T5Health/T5SHealth 72 -> 62 at 176.  In T5LBFr (354 px):
  Name 0-132, Turn Met 131-177, Health 176-238, Experience 237-301, Level 300-354 (the scroll bar).
  Paid for by the designer-only Left/Top of every component (TComponent DesignInfo; TAOW controls
  place themselves by WinLeft/WinTop) and every zero-valued Alignment.HeightPercent /
  WidthPercent: plain fields of TAOWAlignment (+0x05/+0x04), which TAoWComponent.Create builds with
  TObject.Create (zero-filled) and nothing else writes.  The root form keeps all its properties.
  T5STurn's OnClick is T5SLevelClick (the method table is not grown); so is T5SExp's, as in AoWx
  (Experience sorts by level).
  TRealmWin (VMT 0x4484F0): instance 0x19C -> 0x1AC; the field table (86 entries at 0x448518) is
  copied with T5Turn +0x19C, T5Exp +0x1A0, T5STurn +0x1A4, T5SExp +0x1A8 appended into the tail of
  the form's slot, and [VMT-0x2C] (0x4484C4) points at it.  The resource's Size (0x476EC4) becomes
  the new form's length, so the field table lies past the resource, inside the old slot.

  clear  0x004498E4  hero list fill: T5Level.Items.Clear (17 B) -> jmp cave_clear: + T5Turn, T5Exp
  add    0x00449A84  fill: `mov eax,[eax+0x118] / mov eax,[eax+0x114]` (12 B; the Add after it is
                     replayed) -> jmp cave_add: T5Level.Add, then Turn Met and Experience
  sel    0x0044B128  HeroListChange: T5Level.SetIndex (17 B) -> jmp cave_sel: + T5Turn, T5Exp
  sbfix  0x0044B14B  HeroVSBChange: `mov eax,[ebx+0xC8]` -> `[ebx+0x110]`.  Vanilla scrolled the
                     Places tab's T3Name instead of the hero names; AoWx fixed it the same way.
  sb     0x0044B179  HeroVSBChange: T5Level.SetListOff (11 B) -> jmp cave_sb: + T5Turn, T5Exp
  sortN  0x0044B2F5  T5SNameClick / T5SHealthClick / T5SLevelClick: the third TList.Add (14 B each)
  sortH  0x0044B355  -> jmp cave_sortN/H/L: the same Add, then T5Turn and T5Exp, so a sort moves
  sortL  0x0044B3B5  the new columns with the rest
  lvl    0x00448CE7  T5SLevelClick's published-method code dword -> cave_lvl: Sender T5STurn sorts
                     [T5Turn, Name, Health, Level, Exp] in mode 2 (numeric, highest first, AoWx's;
                     "-" fails StrToInt inside the sort's own try/except and is left in place),
                     anything else goes to vanilla's 0x0044B378.  Its .reloc entry stays.
  Caves 0x0062D600..0x0062D9FF (.hcol, RWX), exclusive: the "-" and "Max" literals, then the code.

    python3 -B build_scripts/build_realm_herocols.py            dry run + state (both binaries)
    python3 -B build_scripts/build_realm_herocols.py --apply
    python3 -B build_scripts/build_realm_herocols.py --undo
    python3 -B build_scripts/build_realm_herocols.py --dis      also disassemble the caves
Both binaries are checked before either is written.  --undo restores every hook, zeroes both
cave slots and copies the root AoW.exe's form back over the slot (field table included).
"""
import hashlib, os, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import aowepack_patch as AP                                   # noqa: E402
import exe_patch as EP                                        # noqa: E402
import dfm_edit as D                                          # noqa: E402
import zigexe                                                 # noqa: E402

GAME = EP.GAME
if os.environ.get("AOW_GAME_DIR"):
    # a scratch copy: writing it needs no kill, and kill_aow would stop the owner's own game
    AP.kill_aow = EP.kill_aow = lambda: print("  (scratch copy: no AoW process stopped)")
ROOT_EXE = os.path.join(GAME, "..", zigexe.VANILLA_EXE)
AOWX_EXE = os.path.join(GAME, "..", "..", "Age of Wonders X", "AoWx.exe")   # read-only cross-check

# ======================================================================== DLL ====
DLL_SLOT = (0x558DB000, 0x558DB200)
G_MAP = 0x558FA040                     # AoWE map variable (link VA)
HERO_TURN = 0x9A                       # THero word, padding
PROP_TURN = 0x10060
RW_SITE, RW_VAN, RW_BACK = 0x55788B02, bytes.fromhex("8d5750b927000000"), 0x55788B0A
SP_SITE, SP_VAN = 0x557872DF, bytes.fromhex("807e24ff7458")
SP_SKIP, SP_BACK = 0x5578733D, 0x557872E5
PC_STARTNEWMAP, DEFAULT_STARTMAP, GETPLAYERS = 0x5575573C, 0x55756F30, 0x557544D0
CALLS = [(0x55756F89, PC_STARTNEWMAP, "snm"), (0x55758B33, DEFAULT_STARTMAP, "dsm"),
         (0x55759363, PC_STARTNEWMAP, "snm")]
DLL_CONTEXT = [
    (0x55788880, "53565755518bf28bf8", "THero.ReadWrite prologue: ESI = stream, EDI = hero"),
    (0x55788AE6, "8bc68b10ff12a80475128d9794000000b9260000008bc68b18ff5320",
     "THero.ReadWrite: the jne onto the rw site"),
    (0x55788B0A, "8bc68b18ff532c", "THero.ReadWrite after the site: tag 0x27 rwInteger"),
    (0x557872D0, "53568bda8bf03a5e240f84c7000000", "THero.SetPlayer: BL = new owner, ESI = hero"),
    (0x557872E5, "a140a08f558b8040010000", "THero.SetPlayer reads the map variable 0x558FA040"),
]


def rel(src, dst, op):
    return bytes([op]) + struct.pack("<i", dst - (src + 5))


def anchored(src, va, reg):
    """Assemble src with `call 1f / pop reg / sub reg, ANCHOR`: ANCHOR is the pop's own VA."""
    blob = AP.asm(src.replace("ANCHOR", "0"), va)
    k = blob.find(b"\xe8\x00\x00\x00\x00")
    assert k >= 0 and blob.count(b"\xe8\x00\x00\x00\x00") == 1
    return AP.asm(src.replace("ANCHOR", hex(va + k + 5)), va)


def dll_caves():
    at, caves, va = {}, [], DLL_SLOT[0]

    def put(n, b):
        nonlocal va
        caves.append(("dll_" + n, va, b))
        at[n] = va
        va = (va + len(b) + 0xF) & ~0xF

    put("rw", AP.asm(f"""
        inc  word ptr [edi + {HERO_TURN:#x}]
        lea  edx, [edi + {HERO_TURN:#x}]
        mov  ecx, {PROP_TURN:#x}
        mov  eax, esi
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x34]
        dec  word ptr [edi + {HERO_TURN:#x}]
        lea  edx, [edi + 0x50]
        mov  ecx, 0x27
        jmp  {RW_BACK:#x}
    """, va))
    put("sp", anchored(f"""
        cmp  bl, 0xff
        je   k_skip
        push eax
        push ecx
        call k_a
    k_a:
        pop  ecx
        sub  ecx, ANCHOR
        mov  eax, dword ptr [ecx + {G_MAP:#x}]
        xor  ecx, ecx
        test eax, eax
        je   k_lo
        mov  ecx, dword ptr [eax + 0x174]
    k_lo:
        cmp  ecx, 1
        jge  k_hi
        mov  ecx, 1
    k_hi:
        cmp  ecx, 0xfffe
        jle  k_set
        mov  ecx, 0xfffe
    k_set:
        mov  word ptr [esi + {HERO_TURN:#x}], cx
        pop  ecx
        pop  eax
    k_skip:
        cmp  byte ptr [esi + 0x24], 0xff
        je   {SP_SKIP:#x}
        jmp  {SP_BACK:#x}
    """, va, "ecx"))
    pass_va = va + 0x20                      # after the two 0x10-byte thunks
    put("snm", AP.asm(f"call {PC_STARTNEWMAP:#x}\njmp {pass_va:#x}", va))
    put("dsm", AP.asm(f"call {DEFAULT_STARTMAP:#x}\njmp {pass_va:#x}", va))
    assert va == pass_va, "thunks grew"
    put("pass", anchored(f"""
        pushal
        call k_a
    k_a:
        pop  ebp
        sub  ebp, ANCHOR
        mov  eax, dword ptr [ebp + {G_MAP:#x}]
        test eax, eax
        je   k_out
        mov  edi, dword ptr [eax + 0x140]
        test edi, edi
        je   k_out
        mov  eax, edi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        mov  esi, eax
        xor  ebx, ebx
    k_player:
        cmp  ebx, esi
        jge  k_out
        mov  eax, edi
        mov  edx, ebx
        call {GETPLAYERS:#x}
        test eax, eax
        je   k_next
        mov  eax, dword ptr [eax + 0x80]
        test eax, eax
        je   k_next
        mov  eax, dword ptr [eax + 8]
        test eax, eax
        je   k_next
        mov  ecx, dword ptr [eax + 8]
        mov  edx, dword ptr [eax + 4]
    k_hero:
        test ecx, ecx
        jle  k_next
        dec  ecx
        mov  eax, dword ptr [edx + ecx*4]
        test eax, eax
        je   k_hero
        cmp  word ptr [eax + {HERO_TURN:#x}], 0xffff
        jne  k_hero
        mov  word ptr [eax + {HERO_TURN:#x}], 0
        jmp  k_hero
    k_next:
        inc  ebx
        jmp  k_player
    k_out:
        popal
        ret
    """, va, "ebp"))
    assert va <= DLL_SLOT[1], "DLL caves overflow their slot (%08X)" % va
    hooks = [(RW_SITE, RW_VAN, rel(RW_SITE, at["rw"], 0xE9) + b"\x90" * 3),
             (SP_SITE, SP_VAN, rel(SP_SITE, at["sp"], 0xE9) + b"\x90")]
    for site, orig, th in CALLS:
        hooks.append((site, rel(site, orig, 0xE8), rel(site, at[th], 0xE8)))
    interior = [(RW_SITE, RW_SITE + 8, 0x55788880, 0x55788B34),
                (SP_SITE, SP_SITE + 6, 0x557872D0, 0x557873A8)]
    return hooks, caves, interior


# ======================================================================== EXE ====
EXE_SLOT = (0x0062D600, 0x0062DA00)
VMT = 0x004484F0
FT_CELL, SIZE_CELL, OLD_FT, OLD_INST, NEW_INST = VMT - 0x2C, VMT - 0x1C, 0x00448518, 0x19C, 0x1AC
LVL_CELL, LVL_CLICK = 0x00448CE7, 0x0044B378
DFM_VA, DFM_LEN = 0x00562EB4, 57682
RES_SIZE_CELL = 0x00476EC4                        # TREALMWIN data entry (file 0x730C0) +4: Size
DFM_SHA1 = None                                   # filled from the root AoW.exe, checked below
F_NAME, F_HEALTH, F_LEVEL, F_SB = 0x110, 0x114, 0x118, 0x134
F_TURN, F_EXP, F_STURN, F_SEXP = 0x19C, 0x1A0, 0x1A4, 0x1A8
CLS_LISTBOX, CLS_BUTTON = 6, 5
INTTOSTR, LSTRCATN, SLASH = 0x004013AC, 0x00401128, 0x00449B28
SETINDEX, SETLISTOFF, LIST_ADD, OBJ_CREATE = 0x0040365C, 0x00403664, 0x004014B4, 0x00401058
G_SOUNDS, TLIST_CLS, SOUND, SORT = 0x0045A420, 0x0045D4E8, 0x00455DFC, 0x00455744
EXE_SITES = {
    "clear": (0x004498E4, "8b80180100008b80140100008b10ff5240", 0x004498F5),
    "add":   (0x00449A84, "8b80180100008b8014010000", 0x00449A95),
    "sel":   (0x0044B128, "8b96200100008b8318010000e82385fbff", 0x0044B139),
    "sb":    (0x0044B179, "8b8318010000e8e084fbff", 0x0044B184),
    "sortN": (0x0044B2F5, "8b93180100008b0424e8b161fbff", 0x0044B303),
    "sortH": (0x0044B355, "8b93180100008b0424e85161fbff", 0x0044B363),
    "sortL": (0x0044B3B5, "8b93140100008b0424e8f160fbff", 0x0044B3C3),
}
SBFIX = (0x0044B14B, bytes.fromhex("8b83c8000000"), bytes.fromhex("8b8310010000"))
EXE_CONTEXT = [
    (0x00449894, "558bec83c4e4535657", "fill prologue: [ebp-4] = form, 3 temp strings at ebp-0x1c"),
    (0x00449A11, "8bc38b10ff92e00000000fbec08d55e8e88679fbffff75e868289b4400",
     "fill: EBX = the hero; [ebp-0x18] temp string; the \"/\" literal 0x449B28"),
    (0x00449A90, "8b08ff5134ff45f4", "fill: Items.Add after the add site, then the loop"),
    (0x0044B100, "53568bd88bf2", "HeroListChange: EBX = form, ESI = Sender"),
    (0x0044B13C, "538bd88b8334010000", "HeroVSBChange: EBX = form"),
    (0x0044B378, "53518bd8a120a44500", "T5SLevelClick entry"),
    (0x00449B20, "ffffffff010000002f00", "the \"/\" AnsiString literal"),
]


def ss(s):
    return D.shortstr(s)


def vint(v):
    if -128 <= v <= 127:
        return bytes([D.I8]) + struct.pack("<b", v)
    if -32768 <= v <= 32767:
        return bytes([D.I16]) + struct.pack("<h", v)
    return bytes([D.I32]) + struct.pack("<i", v)


def vstr(s):
    return bytes([D.STR]) + ss(s)


def vident(s):
    return bytes([D.IDENT]) + ss(s)


def vlist(items):
    return bytes([D.LIST]) + D.string_list(items)


def parse_form(dfm):
    """-> (root class, root name, root props, [[class, name, props]]); props = [(name, raw value)].
    This form's components are all children of the root, none nested, no filer prefixes."""
    w = D.W(dfm, 4)
    assert dfm[:4] == b"TPF0" and (dfm[4] & 0xF0) != 0xF0

    def props():
        out = []
        while dfm[w.o] != 0:
            pn = w.sstr()
            vs = w.o
            w.value("", pn)
            out.append((pn, bytes(dfm[vs:w.o])))
        w.o += 1
        return out
    rcls, rname = w.sstr(), w.sstr()
    rprops = props()
    kids = []
    while dfm[w.o] != 0:
        assert (dfm[w.o] & 0xF0) != 0xF0, "filer prefix at %#x" % w.o
        cls, nm = w.sstr(), w.sstr()
        kids.append([cls, nm, props()])
        assert dfm[w.o] == 0, "%s has children" % nm
        w.o += 1
    w.o += 1
    return rcls, rname, rprops, kids, w.o


def form_bytes(rcls, rname, rprops, kids):
    out = b"TPF0" + ss(rcls) + ss(rname) + b"".join(ss(n) + v for n, v in rprops) + b"\0"
    for cls, nm, pr in kids:
        out += ss(cls) + ss(nm) + b"".join(ss(n) + v for n, v in pr) + b"\0\0"
    return out + b"\0"


def setp(pr, name, raw):
    hits = [i for i, (n, _v) in enumerate(pr) if n == name]
    assert len(hits) == 1, "%s: %d hits" % (name, len(hits))
    pr[hits[0]] = (name, raw)


DROP_ZERO = ("Alignment.HeightPercent", "Alignment.WidthPercent")


def slim(pr):
    return [(n, v) for n, v in pr if n not in ("Left", "Top") and
            not (n in DROP_ZERO and v == vint(0))]


def geometry(pr, left, width, right):
    setp(pr, "WinLeft", vint(left))
    setp(pr, "WinWidth", vint(width))
    setp(pr, "Alignment.RightOffset", vint(right))


def build_form(van):
    rcls, rname, rprops, kids, used = parse_form(van)
    assert used == len(van) and form_bytes(rcls, rname, rprops, kids) == van, "no clean round trip"
    by = {k[1]: k for k in kids}
    for nm in ("T5Name", "T5Health", "T5Level", "T5SName", "T5SHealth", "T5SLevel"):
        assert nm in by, nm
    lb = [list(p) for p in by["T5Health"][2]]
    bt = [list(p) for p in by["T5SHealth"][2]]
    turn = ["TAOWListBox", "T5Turn", [tuple(p) for p in lb]]
    exp_ = ["TAOWListBox", "T5Exp", [tuple(p) for p in lb]]
    sturn = ["TAOWButton", "T5STurn", [tuple(p) for p in bt]]
    sexp = ["TAOWButton", "T5SExp", [tuple(p) for p in bt]]
    geometry(turn[2], 131, 46, 177)
    geometry(exp_[2], 237, 64, 53)
    geometry(sturn[2], 131, 46, 177)
    geometry(sexp[2], 237, 64, 53)
    for b, text, tip in ((sturn, "Turn Met", "Sort Heroes by Turn Met."),
                         (sexp, "Experience", "Sort Heroes by Level.")):
        setp(b[2], "Text", vstr(text))
        setp(b[2], "ToolTipText.Strings", vlist([tip]))
        setp(b[2], "OnClick", vident("T5SLevelClick"))
    for nm in ("T5Name", "T5SName"):
        setp(by[nm][2], "WinWidth", vint(132))
        setp(by[nm][2], "Alignment.RightOffset", vint(222))
    for nm in ("T5Health", "T5SHealth"):
        geometry(by[nm][2], 176, 62, 116)
    out = []
    for k in kids:
        out.append(k)
        if k[1] == "T5Level":
            out += [turn, exp_]
        elif k[1] == "T5SLevel":
            out += [sturn, sexp]
    for k in out:
        k[2] = slim(k[2])
    form = form_bytes(rcls, rname, rprops, out)
    w = D.walk(form)
    assert w.consumed == len(form)
    return form, out


def aowx_check(kids):
    """Cross-check against AoWx's own form (read-only), when it is installed."""
    if not os.path.exists(AOWX_EXE):
        return "AoWx not installed -- skipped"
    x = open(AOWX_EXE, "rb").read()
    i = x.find(b"TPF0\x09TRealmWin\x08RealmWin", 0x200000)
    if i < 0:
        return "AoWx form not found -- skipped"
    rc, rn, rp, xk, used = parse_form(x[i:])
    mine = {k[1]: k for k in kids}
    names = ["T5Name", "T5Health", "T5Level", "T5Turn", "T5Exp",
             "T5SName", "T5SHealth", "T5SLevel", "T5STurn", "T5SExp"]
    for k in xk:
        if k[1] not in names:
            continue
        theirs = dict(slim(k[2]))
        if k[1] == "T5STurn":
            theirs["OnClick"] = vident("T5SLevelClick")
        assert dict(mine[k[1]][2]) == theirs, "%s differs from AoWx's" % k[1]
    order = [k[1] for k in xk if k[1] in names]
    assert order == [k[1] for k in kids if k[1] in names], "component order differs from AoWx's"
    return "matches AoWx 1.37.434's Heroes-tab components"


def field_table(exe):
    o = EP.va2off(exe, OLD_FT)
    cnt, ctab = struct.unpack_from("<HI", exe, o)
    p = o + 6
    for _ in range(cnt):
        p += 7 + exe[p + 6]
    body = bytes(exe[o + 6:p])
    assert cnt == 86 and body.endswith(b"\x98\x01\x00\x00\x0b\x00\x0aTranslator"), "field table moved"
    new = b"".join(struct.pack("<IH", off, cls) + ss(nm) for off, cls, nm in (
        (F_TURN, CLS_LISTBOX, "T5Turn"), (F_EXP, CLS_LISTBOX, "T5Exp"),
        (F_STURN, CLS_BUTTON, "T5STurn"), (F_SEXP, CLS_BUTTON, "T5SExp")))
    return struct.pack("<HI", cnt + 4, ctab) + body + new


def ansi_lit(s):
    b = s.encode("latin1")
    return struct.pack("<iI", -1, len(b)) + b + b"\0" * (4 - len(b) % 4)


def exe_caves():
    at, caves, va = {}, [], EXE_SLOT[0]

    def put(n, b, align=0x10):
        nonlocal va
        caves.append(("exe_" + n, va, b))
        at[n] = va
        va = (va + len(b) + align - 1) & ~(align - 1)

    put("lit_dash", ansi_lit("-"), 4)
    put("lit_max", ansi_lit("Max"), 4)
    dash, mx = at["lit_dash"] + 8, at["lit_max"] + 8
    va = (va + 0xF) & ~0xF

    def clear_one(f):
        return f"""
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + {f:#x}]
        test eax, eax
        je   k_{f:x}
        mov  eax, dword ptr [eax + 0x114]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x40]
    k_{f:x}:"""
    put("clear", AP.asm(f"""
        mov  eax, dword ptr [eax + {F_LEVEL:#x}]
        mov  eax, dword ptr [eax + 0x114]
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x40]
        {clear_one(F_TURN)}
        {clear_one(F_EXP)}
        jmp  {EXE_SITES['clear'][2]:#x}
    """, va))

    def add_to(f):
        return f"""
        mov  eax, dword ptr [ebp - 4]
        mov  eax, dword ptr [eax + {f:#x}]
        test eax, eax
        je   k_add{f:x}
        mov  eax, dword ptr [eax + 0x114]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x34]
    k_add{f:x}:"""
    put("add", AP.asm(f"""
        mov  eax, dword ptr [eax + {F_LEVEL:#x}]
        mov  eax, dword ptr [eax + 0x114]
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x34]
        movzx eax, word ptr [ebx + {HERO_TURN:#x}]
        cmp  eax, 0xffff
        je   k_dash
        test eax, eax
        jne  k_num
        inc  eax
    k_num:
        lea  edx, [ebp - 0x14]
        call {INTTOSTR:#x}
        mov  edx, dword ptr [ebp - 0x14]
        jmp  k_turn
    k_dash:
        mov  edx, {dash:#x}
    k_turn:
        {add_to(F_TURN)}
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x164]
        mov  edi, eax
        mov  eax, ebx
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x15c]
        cmp  edi, eax
        jg   k_fmt
        mov  edx, {mx:#x}
        jmp  k_exp
    k_fmt:
        push edi
        lea  edx, [ebp - 0x18]
        call {INTTOSTR:#x}
        pop  eax
        lea  edx, [ebp - 0x1c]
        call {INTTOSTR:#x}
        push dword ptr [ebp - 0x18]
        push {SLASH:#x}
        push dword ptr [ebp - 0x1c]
        lea  eax, [ebp - 0x14]
        mov  edx, 3
        call {LSTRCATN:#x}
        mov  edx, dword ptr [ebp - 0x14]
    k_exp:
        {add_to(F_EXP)}
        jmp  {EXE_SITES['add'][2]:#x}
    """, va))

    def sel_one(f):
        return f"""
        mov  eax, dword ptr [ebx + {f:#x}]
        test eax, eax
        je   k_s{f:x}
        mov  edx, dword ptr [esi + 0x120]
        call {SETINDEX:#x}
    k_s{f:x}:"""
    put("sel", AP.asm(f"""
        mov  edx, dword ptr [esi + 0x120]
        mov  eax, dword ptr [ebx + {F_LEVEL:#x}]
        call {SETINDEX:#x}
        {sel_one(F_TURN)}
        {sel_one(F_EXP)}
        jmp  {EXE_SITES['sel'][2]:#x}
    """, va))

    def sb_one(f):
        return f"""
        mov  eax, dword ptr [ebx + {f:#x}]
        test eax, eax
        je   k_b{f:x}
        mov  edx, dword ptr [ebx + {F_SB:#x}]
        mov  edx, dword ptr [edx + 0x148]
        call {SETLISTOFF:#x}
    k_b{f:x}:"""
    put("sb", AP.asm(f"""
        mov  eax, dword ptr [ebx + {F_LEVEL:#x}]
        call {SETLISTOFF:#x}
        {sb_one(F_TURN)}
        {sb_one(F_EXP)}
        jmp  {EXE_SITES['sb'][2]:#x}
    """, va))

    def list_add(f, guard=True):
        g = f"""
        mov  edx, dword ptr [ebx + {f:#x}]
        test edx, edx
        je   k_l{f:x}""" if guard else f"""
        mov  edx, dword ptr [ebx + {f:#x}]"""
        return g + f"""
        mov  eax, dword ptr [esp]
        call {LIST_ADD:#x}""" + (f"""
    k_l{f:x}:""" if guard else "")
    for n, third in (("sortN", F_LEVEL), ("sortH", F_LEVEL), ("sortL", F_HEALTH)):
        put(n, AP.asm(f"""
            {list_add(third, False)}
            {list_add(F_TURN)}
            {list_add(F_EXP)}
            jmp  {EXE_SITES[n][2]:#x}
        """, va))
    put("lvl", AP.asm(f"""
        test edx, edx
        je   k_van
        cmp  edx, dword ptr [eax + {F_STURN:#x}]
        jne  k_van
        push ebx
        push ecx
        mov  ebx, eax
        mov  eax, dword ptr [{G_SOUNDS:#x}]
        mov  eax, dword ptr [eax]
        xor  edx, edx
        call {SOUND:#x}
        mov  dl, 1
        mov  eax, dword ptr [{TLIST_CLS:#x}]
        call {OBJ_CREATE:#x}
        mov  dword ptr [esp], eax
        {list_add(F_TURN, False)}
        {list_add(F_NAME, False)}
        {list_add(F_HEALTH, False)}
        {list_add(F_LEVEL, False)}
        {list_add(F_EXP, False)}
        mov  edx, esp
        mov  eax, dword ptr [{G_SOUNDS:#x}]
        mov  eax, dword ptr [eax]
        mov  cl, 2
        call {SORT:#x}
        pop  edx
        pop  ebx
        ret
    k_van:
        jmp  {LVL_CLICK:#x}
    """, va))
    assert va <= EXE_SLOT[1], "exe caves overflow their slot (%08X)" % va
    hooks = []
    for n, (site, van, back) in EXE_SITES.items():
        van = bytes.fromhex(van)
        hooks.append((site, van, rel(site, at[n], 0xE9) + b"\x90" * (len(van) - 5)))
    hooks.append(SBFIX)
    hooks.append((LVL_CELL, struct.pack("<I", LVL_CLICK), struct.pack("<I", at["lvl"])))
    return hooks, caves, at


def vanilla_form():
    r = open(ROOT_EXE, "rb").read()
    o = EP.va2off(r, DFM_VA)
    van = r[o:o + DFM_LEN]
    assert van[:23] == b"TPF0\x09TRealmWin\x08RealmWin", "root AoW.exe: TREALMWIN not at %08X" % DFM_VA
    return van


def check_context(path, d, ctx, va2off):
    bad = []
    for va, hx, why in ctx:
        o = va2off(d, va)
        if bytes(d[o:o + len(hx) // 2]) != bytes.fromhex(hx):
            bad.append("%08X (%s)" % (va, why))
    print("  context %s: %s" % (os.path.basename(path), "ok" if not bad else "MISMATCH " + "; ".join(bad)))
    return not bad


def main():
    argv = sys.argv[1:]
    write = "--apply" in argv or "--undo" in argv
    dll_path = os.path.join(GAME, "AoWEPACK.dpl")
    exe_path = os.path.join(GAME, zigexe.GAME_EXE)
    dll = open(dll_path, "rb").read()
    exe = open(exe_path, "rb").read()
    ok = check_context(dll_path, dll, DLL_CONTEXT, AP.va2off) & \
        check_context(exe_path, exe, EXE_CONTEXT, EP.va2off)

    dhooks, dcaves, interior = dll_caves()
    ehooks, ecaves, at = exe_caves()
    van = vanilla_form()
    form, kids = build_form(van)
    ft = field_table(exe)
    ft_va = (DFM_VA + DFM_LEN - len(ft)) & ~3
    assert ft_va >= DFM_VA + len(form) + 4, "the field table does not fit behind the form"
    slot = bytearray(DFM_LEN)
    slot[:len(form)] = form
    slot[ft_va - DFM_VA:ft_va - DFM_VA + len(ft)] = ft
    print("  form: %d B -> %d B, field table %d B at %08X, %d B spare" % (
        len(van), len(form), len(ft), ft_va, ft_va - DFM_VA - len(form)))
    print("  form cross-check: %s" % aowx_check(kids))
    ehooks += [(DFM_VA, van, bytes(slot)),
               (FT_CELL, struct.pack("<I", OLD_FT), struct.pack("<I", ft_va)),
               (SIZE_CELL, struct.pack("<I", OLD_INST), struct.pack("<I", NEW_INST)),
               (RES_SIZE_CELL, struct.pack("<I", DFM_LEN), struct.pack("<I", len(form)))]
    print("  exe layout: %s" % ", ".join("%s %08X" % (n, v) for n, v in at.items()))
    if not ok:
        sys.exit("ABORT: context bytes differ -- re-derive the sites")

    dll_title = "build_realm_herocols -- AoWEPACK.dpl: the join turn (THero +0x9A)"
    exe_title = "build_realm_herocols -- AoWz.exe: Turn Met / Experience columns"
    dll_run = lambda a: AP.run(dll_title, dhooks, dcaves, DLL_SLOT, interior, a)
    exe_run = lambda a: EP.run(exe_title, ehooks, ecaves, EXE_SLOT, a,
                               reloc_ok=(FT_CELL, LVL_CELL))
    dis = ["--dis"] if "--dis" in argv else []
    if not write:
        dll_run(dis)
        print()
        exe_run(dis)
        return
    # both binaries must pass their dry run before either is written
    for f in (dll_run, exe_run):
        try:
            f([])
        except SystemExit as e:
            if e.code not in (None, 0):
                sys.exit("ABORT before writing anything: %s" % e.code)
        print()
    mode = ["--apply"] if "--apply" in argv else ["--undo"]
    dll_run(mode)
    print()
    exe_run(mode)


if __name__ == "__main__":
    main()
