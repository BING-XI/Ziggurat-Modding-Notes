#!/usr/bin/env python
r"""
build_deved_layout.py -- the editor's main window reworked (AoWDevEd.exe -> AoWzEd.exe).
Owner's requests 2026-11-26: the Scanner part of the main window ("its status as a separate window
is very annoying ... static in top right"), then: "The scanner is a little bit obtrusive. It's a
little bit too big. The sidebar with all the tiles and units and heroes and stuff, that can be
broader, like maybe 6 columns instead of 4. The top bar can just put everything in one row. And
also, it would be nice to have like a unexplored toggle, just like the fog of war toggle. And we
don't need the file and developer and help underlined text there."

WHAT CHANGES
  * Top bar, one row.  The text buttons build_editor_toolbar.py put in a second row (MBRowA) move
    into the icon row (Panel2) after Preview: New, Save As, Open Mapset, Fog of War, Unexplored,
    About.  The row's three underlined labels (File / Developer / Help) and its Open and Save text
    buttons (the icons beside them do the same) are hidden.
  * Fog of War and the new Unexplored button stay pressed while on.  Unexplored calls the map's
    TAbstractAoWHSMap.SetExplorationEnabled (VMT +0x104, flag [map+0xC9]) exactly as Fog of War
    calls SetFogEnabled (+0x100, [map+0xC8]); with it on, hexes the seated player has not explored
    are drawn black.  Each handler sets its button's Down from the map's flag afterwards, so a
    click always shows the real state.
  * Sidebar (MORPanel) 365 -> 524 px: the palette grids show 6 columns instead of 4 (76-px cells),
    9 instead of 6 (49-px hexagon/graphics cells, and the Units tab's grid), 7 instead of 5 (Faces).
  * The sidebar's top row (MBRowA, moved into MORPanel, alTop, Height 200): the Scanner, a
    200 x 200 square with no border or caption, at the left (owner 2026-11-26: "Move the scanner
    aligned left, try to put this stuff into the rows to its right"); to its right the Tiles tab's
    19 tool buttons (Party, Item, Road, the terrains), in their own 5 x 4 order, re-laid at 63 x 49
    on a 64 x 50 pitch so the four rows fill the Scanner's height.  The editor keeps two button
    panels, ToolbarPnl (surface and Firmament order) and Panel10 (underground order, same tools);
    both move to the row and the one matching MORPageControl's sheet is shown.  The Places /
    Objects / ... tabs and the grids move up into the space the panels left.  Options > Scanner
    hides only the Scanner; the buttons then start at the row's left edge.

HOW
  DFM (the live TMAINFORM copy the resource directory points at -- build_deved_clearsky_btn.py's
  block in .nmg): same-length value edits only, located by parsing, verified before writing:
  MORPanel.Width, every TEResourceGrid's ColCount, UnitSelectionGrid's ColCount and MinColCount.

  CODE  0x0050F800..0x0050FFFF  `.mtb`, inside the DEAD TMAINFORM DFM master (free above
        build_wizardtower_dual_editor.py).  Read + execute (build_deved_listarrows.py's bit).
        Original window bytes embedded; --undo restores them.  No globals: components are found
        by name with TComponent.FindComponent, so the moved MBRowA buttons (which have no
        TMainForm fields) need none.
  hook 1  0x0042EF23  the .dpr's `call TApplication.CreateForm` for TScannerFloater (operand) ->
          cave_dock: makes the call, then (before any window exists) moves and hides the toolbar
          controls, creates the Unexplored TSpeedButton (owner MainForm), re-points Fog of War's
          OnClick, moves MBRowA into MORPanel, moves both button panels into it (cave_panel:
          TControl.SetParent, alClient, every button's SetBounds from its DFM column Left/69 and
          row Top/38), docks the Scanner (bsNone, fsNormal, TCustomForm.SetParent, alLeft,
          Width = MBRowA's height) and runs cave_sync.
  hook 2  0x004023F2  the operand of the editor's TPageControl.SetActivePage thunk at 0x004023F0
          (`jmp [0x00432C6C]`; every caller of SetActivePage goes through it) -> the address of
          the window's last dword, which holds cave_page.  The operand keeps its own HIGHLOW
          fixup (reloc_ok; the exe never rebases).  cave_page: the real SetActivePage,
          then, if the page control is MORPageControl, cave_sync: Panel10.Visible := ActivePage
          (TPageControl +0x144) is UndergroundMORSHeet, ToolbarPnl.Visible := the opposite.
  TMainForm fields (asserted from its published field table): MORPanel 0x234, MORPageControl
  0x240, UndergroundMORSHeet 0x284, Panel2 0x5E0, ToolbarPnl 0x618, Panel10 0x644.
  TWinControl.FControls (+0xBC, the TGraphicControl children) is a TList (FList +4, FCount +8);
  TControl.FLeft/FTop are +0x30/+0x34 (vcl30.dpl's SetBounds and GetControl).
  The VCL30 routines are reached with vcl_delta = [0x00432210] - 0x41336300 (08-editor.md 6.1;
  VCL30's preferred base is 0x41300000) or the editor's own import slots; TControl.SetBounds is
  virtual (VMT +0x4C); TComponent.Create is the class's VMT +0x24; OnClick is TControl +0xA4/+0xA8.

Supersedes build_deved_scannerdock.py (same day; undone before this was applied).  The first
version of this script (Scanner at the right, ScannerItemClick hook) was undone before the
Scanner-left version was applied; this version aborts on an exe that has the first one.
Patch source AoWDevEd.exe; then `build_zigeditor.py --apply` derives the live AoWzEd.exe.
With AOW_GAME_DIR set (a scratch copy) the run does not stop running AoW programs.

    python build_scripts/build_deved_layout.py            dry run + state
    python build_scripts/build_deved_layout.py --apply    then build_zigeditor.py --apply
    python build_scripts/build_deved_layout.py --undo     then build_zigeditor.py --apply
    python build_scripts/build_deved_layout.py --dis
"""
import base64, hashlib, os, struct, sys, zlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zigexe                                               # noqa: E402
import exe_patch                                            # noqa: E402
from exe_patch import asm, run, GAME, va2off, sections, show     # noqa: E402

if os.environ.get("AOW_GAME_DIR"):
    exe_patch.kill_aow = lambda: print("  (scratch copy: running AoW programs left alone)")

TARGET_EXE = zigexe.SRC_EDITOR
WIN, WIN_END = 0x0050F800, 0x0050F800 + 0x800
WIN_SHA = "e35df673280d7156"
WIN_ORIG_B64 = (
    "eNq1U9tTG2UUp4jtiH3yyUdfdHyxUxhuBcVCC5Sx1YciVQeS3ez9vkl2s0kIgVxJIPeLIIyDVqktLaXhGoHOpiOKjs442Bn/hloL"
    "heAf4An4wIszYulvzvnmfOf79ju/PRddP4x+uzlhpdIqHbfSAR7zMMagiGdsQsxCxRV+zGNL2bmwgDnwXq9IJJ3CkGDyscawRGac"
    "ckQiEiobtVJBHk9p7Gi/JamxYTOdcJrDCpftkyMy5eVwH2fKOPj2dxv1/waeQnwcHhTwpEMIi3hC5aMKA/awiPt51CeQ/awpLJMR"
    "M+2hexM2NmnjhoGJjR82U0MiERKwjMZFLSU7rgkBmSkZNj6mMkGJzDqEmMK0nW/SjwKkpzuhMn4OhW9HILSEBXikj0R8PO5lED9t"
    "gKCQpYkBZdRtGbHQQMbDmQIsmi4lB/EJ+IiVhct+kUg5pWGZGh+0pu1C3MYCpfYjkjmAyfgR/GPCQqQ0xi/gfaRhkDQGOCTIoX7W"
    "OOa2jLos8HhIIgYYo5dFMioVFTEHaYyqfERhII1+Hktp3OceW9YlxzShjzB4OPxC8/8hcwDUeC1splwUAgQSKpVU2JTKjLvNUKCE"
    "XQhIVNhMemjjsIimVcpJGIIiEVHYqE1002jWLmQcQtIhBSXCw2M+DoM+bGmq058NPZ90DZI9PhYJsMasQ0zb+aTKRiw01BG6BcqU"
    "6ZNjNg62cRsXMtPAJK0xYy7zpw55xEpD4WIq52VNQyJ+/pnJHMDY0x2EckBvy8QAZQjyqB3rceG9UZkYEbFBGgmJ+H6NWBjMCbc1"
    "td+3IQszyKLgDAgYjEPrO/X68YEhEdd+8wzQyABEMROlRGnskEz6OSwkkzDdcYWE1AUFAtobqgwcArwJpvIzj9by9jn9uIEYPnaz"
    "mJdFx93WmEJ7BSwoUREZj6swXIyXQ70iDvRgqAOQLisdEomsE8g4Guuq9eeD7q73r7zXdrmzraOtpa2lubW5samhBqShtrqhtqqm"
    "+kxNFchbYNTXnN1fq87VVh0pxKkPxAs8g3GnXu7EiFblYFNWdrrrqkwQeKuqKJJ4+pBdX3GZIJXyjhe6JLn8jRevMbhCl188eYlg"
    "KFopf73iEiMqJyuuipJW2cLzkgbLh/JLlR0WSZU7RZywl5+oaOdRBVy8Q6bPXEQVtLLxlbKyOtDWK6W1hDrQN0HPgr4GeqLs1YOD"
    "f84P40j/+3Rre+vJ1u7Tnb3d4l/FPZDiDti7O9vb4AH/9pMtuAPyx6NHYP/5+PHDzc3nVN/izu7y3dzyTO7X9R+/+3ZtY60wNTE5"
    "/cXX019O3Z/P64v52W+mC0sr36/py3MLv6xv/PRg/f7cUiG/ujCfO3Yye8ViIb+yMDO7dPfe4u3Z3zZ+np26dXPy+vytmdyNaX0u"
    "v3DjdmF57cHy6lpuMXfzjr60ApzX86s/rBR+33z41fXJf3v5b4X6nYg=")

# ---- editor addresses (fixed base)
CREATEFORM = 0x00401330           # thunk Forms.TApplication.CreateForm
SITE_DOCK = 0x0042EF23            # `call CreateForm` for TScannerFloater
SITE_DOCK_VANILLA = bytes.fromhex("e80824fdff")
SITE_PAGE = 0x004023F0            # thunk ComCtrls.TPageControl.SetActivePage: jmp [0x00432C6C]
FOGCLICK = 0x0042BB64             # TMainForm.FogofWarClick
G_SCANNER = 0x00430198            # ScannerFloater
P_MAINFORM = 0x0042F0A8           # [.] = @MainForm
P_MAP = 0x0043289C                # [.] = @AoWE map global (AoWEPACK [0x558FA040])
F_MORPANEL, F_PANEL2 = 0x234, 0x5E0
F_MORPC, F_UNDERSHEET = 0x240, 0x284  # MORPageControl, UndergroundMORSHeet
F_TOOLBAR, F_PANEL10 = 0x618, 0x644   # the surface and underground tool-button panels
FIELDS = {"MORPanel": F_MORPANEL, "Panel2": F_PANEL2, "MORPageControl": F_MORPC,
          "UndergroundMORSHeet": F_UNDERSHEET, "ToolbarPnl": F_TOOLBAR, "Panel10": F_PANEL10}
VMT_MAINFORM = 0x00425D00
PC_ACTIVE = 0x144                 # TPageControl.FActivePage
WC_CONTROLS = 0xBC                # TWinControl.FControls (TList: FList +4, FCount +8)
C_LEFT, C_TOP = 0x30, 0x34
MAP_FOG, MAP_EXPL = 0xC8, 0xC9    # TAbstractAoWHSMap flags
VMT_SETEXPL = 0x104               # TAbstractAoWHSMap.SetExplorationEnabled
IAT = {"SetActivePage": 0x00432C6C, "SetDown": 0x00432BB4, "SetAllowAllUp": 0x00432BB0, "SetParent": 0x004323AC,
       "SetVisible": 0x004323A8, "SetWidth": 0x004323C8, "SetHeight": 0x004323C4,
       "SetText": 0x00432398, "TSpeedButton": 0x00432BE4, "FormCreate": 0x00432210}
IAT_NAMES = {"SetActivePage": "ComCtrls.TPageControl.SetActivePage",
             "SetDown": "Buttons.TSpeedButton.SetDown", "SetAllowAllUp": "Buttons.TSpeedButton.SetAllowAllUp",
             "SetParent": "Controls.TControl.SetParent", "SetVisible": "Controls.TControl.SetVisible",
             "SetWidth": "Controls.TControl.SetWidth", "SetHeight": "Controls.TControl.SetHeight",
             "SetText": "Controls.TControl.SetText", "TSpeedButton": "Buttons..TSpeedButton",
             "FormCreate": "Forms.TCustomForm.Create"}
FORMCREATE_PREF = 0x41336300
VCL = {"SetBorderStyle": 0x41337228, "SetFormStyle": 0x413373A0, "FormSetParent": 0x41336E50,
       "SetAlign": 0x41341A0C, "FindComponent": 0x41326CB4, "SetFlat": 0x4135BB0C,
       "SetGroupIndex": 0x4135BB50}
AL_LEFT, AL_CLIENT = 3, 5
F_ONCLICK, F_HEIGHT = 0xA4, 0x3C

SCAN = 200                         # the Scanner's square, px at 96 dpi
SIDEBAR = 524                      # MORPanel.Width (was 365)
BTN_TOP, BTN_H = 12, 23            # in Panel2 (46 high; the icons are 38 high at Top 4)
ROW = [("MBNew", 34), ("MBSaveAs", 56), ("MBOpenMapset", 80), ("MBFogOfWar", 74),
       (None, 76), ("MBAbout", 44)]          # None = the new Unexplored button
ROW_LEFT = 616                     # after PreviewBtn (552 + 39) and a gap
HIDE = ["MBOpen", "MBSave", "MBLabMBRowAFile", "MBLabMBRowBDeveloper", "MBLabMBRowBHelp"]
GI_FOG, GI_UNEXPL = 5, 6           # Panel2 already uses group indexes 1..4
TOOL_OLD = (69, 38)                # DFM pitch of the tool buttons (68 x 37, 5 columns, 4 rows)
TOOL_NEW = (64, 50)                # new pitch; buttons 63 x 49
TOOL_W, TOOL_H = 63, 49
assert 4 * TOOL_NEW[1] <= SCAN and 5 * TOOL_NEW[0] <= SIDEBAR - SCAN

# TEResourceGrid ColCount by cell width (DefaultColWidth): (vanilla, new)
GRID_COLS = {76: (4, 6), 49: (6, 9), 61: (5, 7)}


def astr(s):
    b = s.encode("latin-1")
    return struct.pack("<iI", -1, len(b)) + b + b"\0"


# ------------------------------------------------------------------ the live TMAINFORM DFM
def tmainform(d):
    """(file offset, size) of the TMAINFORM RCDATA the resource directory points at."""
    e, secs = sections(d)
    opt = e + 24
    rva_rsrc = struct.unpack_from("<I", d, opt + 96 + 2 * 8)[0]
    base = va2off(d, 0x00400000 + rva_rsrc)

    def entries(off):
        nn, ni = struct.unpack_from("<HH", d, off + 12)
        return [struct.unpack_from("<II", d, off + 16 + 8 * i) for i in range(nn + ni)]

    def name(e_):
        p = base + (e_ & 0x7FFFFFFF)
        n = struct.unpack_from("<H", d, p)[0]
        return d[p + 2:p + 2 + 2 * n].decode("utf-16le")
    for e1, t1 in entries(base):
        if e1 != 10:
            continue
        for e2, t2 in entries(base + (t1 & 0x7FFFFFFF)):
            if e2 & 0x80000000 and name(e2) == "TMAINFORM":
                e3, t3 = entries(base + (t2 & 0x7FFFFFFF))[0]
                rva, size = struct.unpack_from("<II", d, base + t3)
                return va2off(d, 0x00400000 + rva), size
    sys.exit("ABORT: no TMAINFORM resource")


def _skip(d, o):
    vt = d[o]; o += 1
    if vt in (0, 8, 9, 13): return o
    if vt in (2, 3, 4): return o + {2: 1, 3: 2, 4: 4}[vt]
    if vt == 5: return o + 10
    if vt in (6, 7): return o + 1 + d[o]
    if vt in (10, 12): return o + 4 + struct.unpack_from("<i", d, o)[0]
    if vt == 11:
        while d[o]: o += 1 + d[o]
        return o + 1
    if vt == 1:
        while d[o]: o = _skip(d, o)
        return o + 1
    if vt == 14:
        while d[o]:
            if d[o] in (2, 3, 4): o = _skip(d, o)
            o += 1
            while d[o]: o += 1 + d[o]; o = _skip(d, o)
            o += 1
        return o + 1
    raise ValueError("DFM value type %d at %X" % (vt, o - 1))


def dfm_props(d, off):
    """[(class, name, {prop: (value_offset, value_bytes)}, parent name)] for every component."""
    out = []

    def obj(o, parent):
        b = d[o]
        if (b & 0xF0) == 0xF0:
            o += 1
            if b & 2: o = _skip(d, o)
        cn = d[o + 1:o + 1 + d[o]].decode("latin-1"); o += 1 + d[o]
        nm = d[o + 1:o + 1 + d[o]].decode("latin-1"); o += 1 + d[o]
        props = {}
        while d[o]:
            pn = d[o + 1:o + 1 + d[o]].decode("latin-1"); o += 1 + d[o]
            e = _skip(d, o); props[pn] = (o, bytes(d[o:e])); o = e
        o += 1
        out.append((cn, nm, props, parent))
        while d[o]: o = obj(o, nm)
        return o + 1
    assert d[off:off + 4] == b"TPF0"
    obj(off + 4, None)
    return out


def int_value(vb):
    return {2: "<b", 3: "<h", 4: "<i"}.get(vb[0]) and struct.unpack_from({2: "<b", 3: "<h", 4: "<i"}[vb[0]], vb, 1)[0]


def int_like(vb, v):
    return bytes([vb[0]]) + struct.pack({2: "<b", 3: "<h", 4: "<i"}[vb[0]], v)


def dfm_edits(d):
    """[(file offset, vanilla bytes, new bytes, label)] -- same-length value edits."""
    off, _size = tmainform(d)
    edits = []
    for cn, nm, props, _parent in dfm_props(d, off):
        def edit(pn, old, new):
            o, vb = props[pn]
            cur = int_value(vb)
            if cur not in (old, new):
                sys.exit("ABORT: %s.%s is %r, expected %r" % (nm, pn, cur, old))
            if (old > 127) != (new > 127) and vb[0] == 2:
                sys.exit("ABORT: %s.%s would change width" % (nm, pn))
            edits.append((o, int_like(vb, old), int_like(vb, new), "%s.%s %d->%d" % (nm, pn, old, new)))
        if nm == "MORPanel":
            edit("Width", 365, SIDEBAR)
        elif cn == "TEResourceGrid":
            # the cell width says which family a grid is in; its current ColCount cannot (6 is
            # both a new value and an old one)
            cw = int_value(props["DefaultColWidth"][1])
            if cw not in GRID_COLS:
                sys.exit("ABORT: grid %s has DefaultColWidth %d" % (nm, cw))
            edit("ColCount", *GRID_COLS[cw])
        elif nm == "UnitSelectionGrid":
            edit("ColCount", 6, 9)
            edit("MinColCount", 6, 9)
    names = [e[3].split(".")[0] for e in edits]
    assert "MORPanel" in names and "UnitSelectionGrid" in names and len(edits) > 30, names
    return edits


def check_tool_panels(d):
    """cave_panel turns DFM Left/Top into a column and row: every child of the two panels must be
    a TSpeedButton on the 69 x 38 pitch, 5 columns, 4 rows, no two in one cell."""
    off, _size = tmainform(d)
    for panel in ("ToolbarPnl", "Panel10"):
        cells = set()
        for cn, nm, props, parent in dfm_props(d, off):
            if parent != panel:
                continue
            left, top = (int_value(props[k][1]) if k in props else 0 for k in ("Left", "Top"))
            c, r = left // TOOL_OLD[0], top // TOOL_OLD[1]
            if cn != "TSpeedButton" or left % TOOL_OLD[0] or top % TOOL_OLD[1] or c > 4 or r > 3 \
                    or (c, r) in cells:
                sys.exit("ABORT: %s.%s (%s at %d,%d) is off the tool grid" % (panel, nm, cn, left, top))
            cells.add((c, r))
        if len(cells) != 19:
            sys.exit("ABORT: %s has %d tool buttons, expected 19" % (panel, len(cells)))


def check_fields(d):
    """TMainForm's published field table must give the offsets the caves use."""
    rd32 = lambda va: struct.unpack_from("<I", d, va2off(d, va))[0]
    o = va2off(d, rd32(VMT_MAINFORM - 0x2C))
    n = struct.unpack_from("<H", d, o)[0]
    o += 6
    got = {}
    for _ in range(n):
        fo = struct.unpack_from("<I", d, o)[0]
        nm = d[o + 7:o + 7 + d[o + 6]].decode("latin-1")
        got[nm] = fo
        o += 7 + d[o + 6]
    for nm, fo in FIELDS.items():
        if got.get(nm) != fo:
            sys.exit("ABORT: TMainForm.%s is at %r, expected %#x" % (nm, got.get(nm), fo))


# ------------------------------------------------------------------ caves
def layout():
    lits, lit = bytearray(), {}
    for s in ["MBRowA", "MBFogOfWar", "Unexplored"] + [n for n, _w in ROW if n] + HIDE:
        if s in lit:
            continue
        a = astr(s)
        lit[s] = WIN + len(lits) + 8
        lits += a + b"\0" * (-len(a) % 4)
    va = WIN + ((len(lits) + 0xF) & ~0xF)
    at = {}

    # handlers first (their addresses go into the dock cave)
    at["unexpl"] = va
    c_unexpl = asm(f"""
        push ebx
        mov  ebx, edx
        mov  eax, dword ptr [{P_MAP:#x}]
        mov  eax, dword ptr [eax]
        test eax, eax
        je   u_none
        mov  dl, byte ptr [eax + {MAP_EXPL:#x}]
        xor  dl, 1
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + {VMT_SETEXPL:#x}]
        mov  eax, dword ptr [{P_MAP:#x}]
        mov  eax, dword ptr [eax]
        mov  dl, byte ptr [eax + {MAP_EXPL:#x}]
        jmp  u_set
    u_none:
        xor  edx, edx
    u_set:
        mov  eax, ebx
        call dword ptr [{IAT['SetDown']:#x}]
        pop  ebx
        ret
    """, va)
    va = (va + len(c_unexpl) + 0xF) & ~0xF

    at["fog"] = va
    c_fog = asm(f"""
        push ebx
        mov  ebx, edx
        call {FOGCLICK:#x}
        mov  eax, dword ptr [{P_MAP:#x}]
        mov  eax, dword ptr [eax]
        test eax, eax
        je   f_menu
        mov  dl, byte ptr [eax + {MAP_FOG:#x}]
        jmp  f_set
    f_menu:
        mov  eax, dword ptr [{P_MAINFORM:#x}]
        mov  eax, dword ptr [eax]
        mov  eax, dword ptr [eax + 0x390]
        mov  dl, byte ptr [eax + 0x2c]
    f_set:
        mov  eax, ebx
        call dword ptr [{IAT['SetDown']:#x}]
        pop  ebx
        ret
    """, va)
    va = (va + len(c_fog) + 0xF) & ~0xF

    # cave_sync (edi = MainForm): show the button panel that belongs to MORPageControl's sheet
    at["sync"] = va
    c_sync = asm(f"""
        push ebx
        mov  eax, dword ptr [edi + {F_MORPC:#x}]
        test eax, eax
        je   y_out
        mov  eax, dword ptr [eax + {PC_ACTIVE:#x}]
        cmp  eax, dword ptr [edi + {F_UNDERSHEET:#x}]
        sete bl
        mov  eax, dword ptr [edi + {F_PANEL10:#x}]
        test eax, eax
        je   y_top
        mov  dl, bl
        call dword ptr [{IAT['SetVisible']:#x}]
    y_top:
        mov  eax, dword ptr [edi + {F_TOOLBAR:#x}]
        test eax, eax
        je   y_out
        mov  dl, bl
        xor  dl, 1
        call dword ptr [{IAT['SetVisible']:#x}]
    y_out:
        pop  ebx
        ret
    """, va)
    va = (va + len(c_sync) + 0xF) & ~0xF

    # cave_page: the SetActivePage thunk's new body
    at["page"] = va
    c_page = asm(f"""
        push eax
        call dword ptr [{IAT['SetActivePage']:#x}]
        pop  eax
        push edi
        mov  edi, dword ptr [{P_MAINFORM:#x}]
        mov  edi, dword ptr [edi]
        test edi, edi
        je   g_out
        cmp  eax, dword ptr [edi + {F_MORPC:#x}]
        jne  g_out
        call {at['sync']:#x}
    g_out:
        pop  edi
        ret
    """, va)
    va = (va + len(c_page) + 0xF) & ~0xF

    # cave_panel (eax = panel, edx = MBRowA, esi = vcl_delta): into the row, alClient, buttons
    # re-laid from their DFM column and row
    at["panel"] = va
    c_panel = asm(f"""
        test eax, eax
        je   p_ret
        push ebx
        push ebp
        push edi
        mov  ebx, eax
        call dword ptr [{IAT['SetParent']:#x}]
        mov  eax, ebx
        mov  dl, {AL_CLIENT}
        lea  ecx, [esi + {VCL['SetAlign']:#x}]
        call ecx
        mov  ebp, dword ptr [ebx + {WC_CONTROLS:#x}]
        test ebp, ebp
        je   p_done
        xor  edi, edi
    p_loop:
        cmp  edi, dword ptr [ebp + 8]
        jge  p_done
        mov  ecx, dword ptr [ebp + 4]
        mov  ebx, dword ptr [ecx + edi*4]
        mov  eax, dword ptr [ebx + {C_LEFT:#x}]
        xor  edx, edx
        mov  ecx, {TOOL_OLD[0]}
        div  ecx
        imul eax, eax, {TOOL_NEW[0]}
        push eax
        mov  eax, dword ptr [ebx + {C_TOP:#x}]
        xor  edx, edx
        mov  ecx, {TOOL_OLD[1]}
        div  ecx
        imul ecx, eax, {TOOL_NEW[1]}
        pop  edx
        push {TOOL_W}
        push {TOOL_H}
        mov  eax, ebx
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x4c]
        inc  edi
        jmp  p_loop
    p_done:
        pop  edi
        pop  ebp
        pop  ebx
    p_ret:
        ret
    """, va)
    va = (va + len(c_panel) + 0xF) & ~0xF

    # cave_dock. Registers after pushad: esi = vcl_delta, edi = MainForm, ebp = Panel2.
    find = lambda s: f"""
        mov  eax, edi
        mov  edx, {lit[s]:#x}
        lea  ecx, [esi + {VCL['FindComponent']:#x}]
        call ecx
    """
    body = [f"""
        call {CREATEFORM:#x}
        pushad
        mov  edi, dword ptr [{P_MAINFORM:#x}]
        mov  edi, dword ptr [edi]
        test edi, edi
        je   d_out
        mov  ebp, dword ptr [edi + {F_PANEL2:#x}]
        test ebp, ebp
        je   d_out
        mov  esi, dword ptr [{IAT['FormCreate']:#x}]
        sub  esi, {FORMCREATE_PREF:#x}
    """]
    # hide the labels and the duplicate Open / Save
    for i, s in enumerate(HIDE):
        body.append(find(s) + f"""
        test eax, eax
        je   h_{i}
        xor  edx, edx
        call dword ptr [{IAT['SetVisible']:#x}]
    h_{i}:
        """)
    # the row: move each into Panel2 at its place; the new button is created in its slot
    left = ROW_LEFT
    for i, (s, w) in enumerate(ROW):
        if s:
            body.append(find(s) + f"""
        test eax, eax
        je   r_{i}
        mov  ebx, eax
        """)
        else:
            body.append(f"""
        mov  eax, dword ptr [{IAT['TSpeedButton']:#x}]
        mov  dl, 1
        mov  ecx, edi
        call dword ptr [eax + 0x24]
        mov  ebx, eax
        mov  eax, ebx
        mov  edx, {lit['Unexplored']:#x}
        call dword ptr [{IAT['SetText']:#x}]
        mov  eax, ebx
        mov  dl, 1
        lea  ecx, [esi + {VCL['SetFlat']:#x}]
        call ecx
        """)
        body.append(f"""
        mov  eax, ebx
        mov  edx, ebp
        call dword ptr [{IAT['SetParent']:#x}]
        push ebx
        push {w}
        push {BTN_H}
        mov  eax, ebx
        mov  edx, {left}
        mov  ecx, {BTN_TOP}
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x4c]
        pop  ebx
        """)
        if s == "MBFogOfWar" or s is None:
            gi = GI_FOG if s else GI_UNEXPL
            handler = at["fog"] if s else at["unexpl"]
            body.append(f"""
        mov  eax, ebx
        mov  dl, {gi}
        lea  ecx, [esi + {VCL['SetGroupIndex']:#x}]
        call ecx
        mov  eax, ebx
        mov  dl, 1
        call dword ptr [{IAT['SetAllowAllUp']:#x}]
        mov  dword ptr [ebx + {F_ONCLICK:#x}], {handler:#x}
        mov  dword ptr [ebx + {F_ONCLICK + 4:#x}], edi
        """)
        if s:
            body.append(f"""
    r_{i}:
        """)
        left += w + 2
    # MBRowA becomes the sidebar's top row: the tool buttons, then the Scanner at the left
    body.append(find("MBRowA") + f"""
        test eax, eax
        je   d_out
        mov  ebx, eax
        mov  edx, dword ptr [edi + {F_MORPANEL:#x}]
        call dword ptr [{IAT['SetParent']:#x}]
        mov  eax, ebx
        mov  edx, {SCAN}
        call dword ptr [{IAT['SetHeight']:#x}]
        mov  eax, dword ptr [edi + {F_TOOLBAR:#x}]
        mov  edx, ebx
        call {at['panel']:#x}
        mov  eax, dword ptr [edi + {F_PANEL10:#x}]
        mov  edx, ebx
        call {at['panel']:#x}
        call {at['sync']:#x}
        mov  ebp, dword ptr [{G_SCANNER:#x}]
        test ebp, ebp
        je   d_out
        mov  eax, ebp
        xor  edx, edx
        lea  ecx, [esi + {VCL['SetBorderStyle']:#x}]
        call ecx
        mov  eax, ebp
        xor  edx, edx
        lea  ecx, [esi + {VCL['SetFormStyle']:#x}]
        call ecx
        mov  eax, ebp
        mov  edx, ebx
        lea  ecx, [esi + {VCL['FormSetParent']:#x}]
        call ecx
        mov  eax, ebp
        mov  dl, {AL_LEFT}
        lea  ecx, [esi + {VCL['SetAlign']:#x}]
        call ecx
        mov  eax, ebp
        mov  edx, dword ptr [ebx + {F_HEIGHT:#x}]
        call dword ptr [{IAT['SetWidth']:#x}]
    d_out:
        popad
        ret
    """)
    at["dock"] = va
    c_dock = asm("\n".join(body), va)
    at["pageptr"] = (va + len(c_dock) + 3) & ~3
    c_ptr = struct.pack("<I", at["page"])
    caves = [("lits", WIN, bytes(lits)), ("cave_unexpl", at["unexpl"], c_unexpl),
             ("cave_fog", at["fog"], c_fog), ("cave_sync", at["sync"], c_sync),
             ("cave_page", at["page"], c_page), ("cave_panel", at["panel"], c_panel),
             ("cave_dock", at["dock"], c_dock), ("pageptr", at["pageptr"], c_ptr)]
    assert at["pageptr"] + 4 <= WIN_END, "cave too long: ends %08X" % (at["pageptr"] + 4)
    return at, caves


def check_iat(d):
    """every import slot used must hold the import named for it"""
    e, secs = sections(d)
    opt = e + 24
    irva = struct.unpack_from("<I", d, opt + 96 + 8)[0]
    o = va2off(d, 0x00400000 + irva)
    seen = {}
    while True:
        oft, _ts, _fc, nm, ft = struct.unpack_from("<IIIII", d, o)
        if not nm:
            break
        t = oft or ft
        i = 0
        while True:
            ent = struct.unpack_from("<I", d, va2off(d, 0x00400000 + t) + 4 * i)[0]
            if not ent:
                break
            if not ent & 0x80000000:
                hn = d[va2off(d, 0x00400000 + ent) + 2:].split(b"\0")[0].decode("latin-1")
                seen[0x00400000 + ft + 4 * i] = hn
            i += 1
        o += 20
    for k, slot in IAT.items():
        if not seen.get(slot, "").startswith(IAT_NAMES[k] + "@"):
            sys.exit("ABORT: import slot %08X is %r, expected %s" % (slot, seen.get(slot), IAT_NAMES[k]))


def main():
    path = os.path.join(GAME, TARGET_EXE)
    d = open(path, "rb").read()
    orig = zlib.decompress(base64.b64decode(WIN_ORIG_B64))
    assert len(orig) == WIN_END - WIN and hashlib.sha1(orig).hexdigest()[:16] == WIN_SHA
    e, secs = sections(d)
    mtb = [s for s in range(len(secs)) if secs[s][1] == 0xE1000]
    assert mtb, "no .mtb section at rva 0xE1000"
    o = e + 24 + struct.unpack_from("<H", d, e + 20)[0] + 40 * mtb[0]
    if not struct.unpack_from("<I", d, o + 36)[0] & 0x20000000:
        sys.exit("ABORT: .mtb is not executable -- build_deved_listarrows.py must be applied")
    rd = lambda va, n: d[va2off(d, va):va2off(d, va) + n]
    assert rd(SITE_DOCK - 6, 6) == b"\x8b\x15\x54\x0e\x42\x00", "EDX is not TScannerFloater"
    assert rd(SITE_DOCK - 19, 6) == b"\x8b\x0d\x64\xf0\x42\x00", "ECX is not @ScannerFloater"
    assert struct.unpack("<I", rd(0x0042F064, 4))[0] == G_SCANNER
    assert rd(0x0042EEB0, 6) == b"\x8b\x0d\xa8\xf0\x42\x00", "MainForm is not created first"
    assert rd(SITE_PAGE, 2) == b"\xff\x25", "SetActivePage thunk moved"
    assert rd(FOGCLICK, 9) == bytes.fromhex("538bd88b8390030000"), "FogofWarClick moved"
    check_iat(d)
    check_fields(d)
    check_tool_panels(d)
    at, caves = layout()
    blob = bytearray(orig)
    for _n, va, b in caves:
        blob[va - WIN:va - WIN + len(b)] = b
    rel = lambda src, dst: b"\xE8" + struct.pack("<i", dst - (src + 5))
    hooks = [(SITE_DOCK, SITE_DOCK_VANILLA, rel(SITE_DOCK, at["dock"])),
             (SITE_PAGE + 2, struct.pack("<I", IAT["SetActivePage"]), struct.pack("<I", at["pageptr"])),
             (WIN, orig, bytes(blob))]
    for off, van, new, label in dfm_edits(d):
        hooks.append((off, van, new, label))
    # run() works on VAs; DFM edits are file offsets in .nmg (raw = virtual there): convert
    nmg = [s for s in secs if s[1] == 0x193000][0]
    conv = []
    for h in hooks:
        if len(h) == 4:
            off, van, new, label = h
            conv.append((0x00400000 + nmg[1] + (off - nmg[3]), van, new))
        else:
            conv.append(h)
    print("  layout:", ", ".join("%s %08X" % (n, v) for n, v in at.items()),
          "  (%d B of %d)" % (max(va + len(b) for _n, va, b in caves) - WIN, WIN_END - WIN))
    print("  DFM: %d same-length value edits in the live TMAINFORM" % (len(conv) - 3))
    if "--dis" in sys.argv:
        show([c for c in caves if c[0] not in ("lits", "pageptr")])
    run("build_deved_layout -- one-row toolbar, Unexplored toggle, wide sidebar, Scanner and tools row",
        conv, [], (WIN, WIN), [a for a in sys.argv[1:] if a != "--dis"], targets=[TARGET_EXE],
        reloc_ok=(SITE_PAGE + 2,))


if __name__ == "__main__":
    main()
