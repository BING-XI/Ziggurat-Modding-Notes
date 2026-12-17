#!/usr/bin/env python3
r"""Title screen: the Tutorial orb becomes Continue, which loads the newest save (owner's design, 2026-11-22).

    python3 -B build_scripts/build_continue_button.py           dry run + state
    python3 -B build_scripts/build_continue_button.py --apply   patch Ziggurat\AoWz.exe + Int\Scenes\title.ilb
    python3 -B build_scripts/build_continue_button.py --undo    surgical revert of both
    python3 -B build_scripts/build_continue_button.py --dis     also disassemble the caves
    python3 -B build_scripts/build_continue_button.py --regen   recompute the pixel tables from an
                                                                UNPATCHED title.ilb and print them

OWNER'S RULINGS (2026-11-22; side-session note continue-button-rulings-2026-11-22.md)
  * Continue loads the newest .asg or .acg in <data root>\Save\ by file write time
    (ftLastWriteTime) -- exactly the files the title's Load Game lists there: manual saves,
    autosave.asg, campaign saves and autosave.acg, saved network games (those open the host setup
    screen, as Load Game does).  PBEM turns (EmailIn\) are left out.  AoW1 has no quicksave.
    (The owner skipped the which-saves form; this is the default taken, mirroring Load Game.)
  * No save: the orb is greyed out -- drawn as a grey copy, no hover caption, a click does nothing.
  * Caption "Continue": the existing AoWE.ContinueRStr, translated through Dict\ResStr.txt
    (Weiter / Continuer / Continuare).  The title menu has no tooltips, only a caption on hover.
  * The tutorial stays reachable from the Scenario screen (Scenario\Custom\Tutorial.hsm).  Its hint
    pop-ups are gated on the map's own game type (TTutorialControl.ShowMessage tests
    AoWHSMap+0x11A = 2), not on anything the menu path set.
  * The orb keeps the Tutorial art (green orb, scroll) without the question mark.

THE MAIN MENU (vanilla facts, AoWz.exe)
  TTitleScene (VMT 0x004192F4) draws five orbs from TitleSceneIL = Int\Scenes\Title.ILB.  Orb i in
  state s (0 normal, 1 hover, 2 pressed) is image 10 + 3*i + s, drawn by 0x00419C84's loop at
  0x00419E89..0x00419F8B; the hovered orb's caption is TranslateRStr(TitleNames[i]) under it.
  TitleNames = array[0..4] of string at 0x0045A010, filled at unit init by
  System.@InitResStringImports(0x0041B130), each entry (dest, IAT slot) doing dest := LoadResString(
  slot^): Scenario, Campaign, Tutorial, LoadGame, Exit RStrs of AoWEPACK.  The click lands in
  TTitleScene.WindowMouseUp 0x0041AE94: `jmp [eax*4 + 0x0041AEE1]`, five cases.  Case 2 (Tutorial,
  0x0041AF60) loads Scenario\Custom\TUTORIAL.HSM; case 3 (Load Game, 0x0041AFC4) shows the
  TFileDlgWindow ([0x0045A4C8]) in mode +0x148 = 0, which starts in +0x134 = <root>Save\ and lists
  .asg/.acg.  Its OpenbutClick 0x0041FC24 (mode 0, list index -1) takes SFileName (+0xDC, text
  +0x90) relative to the current directory: exits a running game first (ExitGame, callback
  0x0041FC14), else hides the dialog and calls the loader 0x0041FA60(path) -- .acg resumes a
  campaign, an .asg whose header (THSEngine.CreatePreviewHSM) has session_mode +0x13A = 1 opens the
  host setup, any other .asg loads (General 0x00454B70 + 0x00454D2C).  It then remembers +0x134
  (dir) and +0x138 (path), so Load Game opens there afterwards.

WHAT IS WRITTEN -- AoWz.exe (absolute addresses: the exe never rebases)
  1. Caption: InitResStringImports entry 2's source 0x0041B148: 0x0045E184 (TutorialRStr IAT)
     -> 0x0045E0D0 (ContinueRStr IAT, already imported for TResultsWin).  4 bytes, its own .reloc.
  2. Click: jump-table entry 2 at 0x0041AEE9: 0x0041AF60 -> cave_click.  4 bytes, its own .reloc.
     cave_click: scan(); none -> 0x0041B033 (WindowMouseUp's exit; nothing happens).  Else
     SetCurrentDir(Save dir), FileDlg.+0x148 := 0, FileLB.SetIndex(-1), SFileName.SetGText(name),
     OpenbutClick(FileDlg) -- i.e. Load Game with the newest file picked and Open pressed, so every
     vanilla branch above (running game, campaign, network setup) is the vanilla code.
  3. Draw: 7 bytes at 0x00419EB7 (`mov eax,[ebp-4] / push eax / lea edx,[ebx+ebx*2]`) -> jmp
     cave_draw + 2 NOPs.  For orb 2 only, every 16th draw re-runs scan() (about twice a second at
     30 fps).  If no save: draw image 26 with Show (VMT +0x84) at the orb's place and jump to
     0x00419F4B (skips the caption; the vanilla +0x6D = 2 overlay test still runs).  Otherwise the
     displaced bytes run and it returns to 0x00419EBE.
     ⚠ Not ShowBlended: TRLESprite16 inherits TLibraryImage.ShowBlended, an empty `ret 8`, so a
     blended RLE orb draws nothing.  Hence a pre-greyed image.
  scan() (slot A): G_DIR := <engine+0x2C> + 'Save\' (literal 0x0041F9E0, FileDlgWindowCreate's),
  G_PAT := G_DIR + '*.*'; FindFirst(G_PAT, faReadOnly|faArchive) over a TSearchRec on the stack
  (Delphi 3: Name +0x0C, FindData +0x18, ftLastWriteTime +0x2C/+0x30); a name counts when its last
  four bytes OR 0x20202000 equal '.asg' or '.acg' (case-insensitive, exact); keeps the strictly
  newest 64-bit write time in G_BT and its name in G_BEST (LStrAsg).  Returns eax = G_BEST (0 =
  none).  Sub-folders (Save\Ended) are not searched.
  Slots (12-re-toolchain.md §6.2, the free .hcol runs): A 0x0062BF00..0x0062BFFF (scan, click),
  B 0x0062D220..0x0062D2FF (globals G_DIR/G_PAT/G_BEST/G_CNT/G_BT, the '*.*' literal, cave_draw).
  .hcol is RWX, so the globals live in the file's zero bytes.  No randomness (rng pattern: none).

WHAT IS WRITTEN -- Int\Scenes\title.ilb
  4. Images 16/17/18 (the Tutorial orb: normal, hover, pressed; RLESprite16 82x125, clip 66x113
     at 7,12, transparent 0x6072) lose the question mark: literal pixels rewritten in place, so the
     payload sizes and every offset stay the same.  Tables below (PIXELS) hold byte offset,
     original and new value per pixel; --regen recomputes them: the glyph is the dark (luminance
     < 80) components inside the scroll box that touch no box edge and have >= 8 pixels, grown by
     one pixel; the hole is filled by 400 Jacobi iterations of the Laplace equation from the
     parchment around it, plus 0.7 x the parchment's row texture (pixel minus its 3-pixel row mean)
     taken 9/12/6 pixels to the side.  ⚠ ilb_rle16.decode reads one literal span per row; these
     orbs have transparent gaps inside rows, hence decode_multi here.
  5. Image 26 (new): the greyed orb.  Image 16's directory record copied with id 26 and a new
     offset, inserted before the directory's closing -1; its payload is image 16's (after step 4)
     with every literal pixel replaced by its luminance as grey, appended at the end of the file.
     imgdir and the file-length dword grow by the record's size (build_dual_spell_icons.py's
     method; offsets are relative to imgdir, so no other image moves).
  Snapshot on the first --apply: Ziggurat\backups\title.ilb.pre-continue (not a revert path).

UNDO: hooks back to vanilla bytes, both slots zeroed; pixels of 16-18 restored from PIXELS; record
26 and its pixels cut (it must still be the last record and the last pixel data).  Exe and ILB go
together: an exe with cave_draw but no image 26 would call Show on nil.

LAUNCHED 2026-11-22 from a copy with the owner's saves: main menu at 1.8 s, the green orb without
the question mark, no error.  NOT TESTED IN GAME (owner's rule, 2026-11-22: launch only).
Unproven: the click loading the newest save as Load Game would (a campaign or network save takes
its own vanilla branch), and the greyed orb, which a copy with saves never draws.
"""
import base64
import hashlib
import os
import shutil
import struct
import sys
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", "re_tools"))
sys.path.insert(0, HERE)
sys.path.insert(0, TOOLS)
import zigexe                                    # noqa: E402
from aowepack_patch import asm, kill_aow, write_atomic         # noqa: E402
from exe_patch import va2off, relocs_in          # noqa: E402
import spell_icons                               # noqa: E402

GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
EXE = os.path.join(GAME, zigexe.GAME_EXE)
BACKUPS = os.path.join(GAME, "backups")


def _ilb_path():
    d = os.path.join(GAME, "Int", "Scenes")
    for n in os.listdir(d):
        if n.lower() == "title.ilb":
            return os.path.join(d, n)
    sys.exit("ABORT: Int\\Scenes\\title.ilb not found")


ILB = _ilb_path()

# ---------------------------------------------------------------- exe addresses
LStrClr, LStrAsg, LStrCat3 = 0x004010D8, 0x004010E8, 0x00401120
FindFirst, FindNext, FindClose = 0x004013C4, 0x004013CC, 0x004013D4
SetCurrentDir, IL_Get = 0x0040141C, 0x00401ACC
Edit_SetGText, LB_SetIndex = 0x0040326C, 0x0040365C
ENGINE_VAR, FILEDLG_VAR = 0x0045DF74, 0x0045A4C8
LIT_SAVE = 0x0041F9E0                  # 'Save\' (FileDlgWindowCreate's literal)
OPENBUT = 0x0041FC24
MOUSEUP_EXIT = 0x0041B033
DRAW_HOOK, DRAW_BACK, DRAW_SKIP = 0x00419EB7, 0x00419EBE, 0x00419F4B
JT_ENTRY2, TUTORIAL_CASE = 0x0041AEE9, 0x0041AF60
CAPTION_SRC, TUTORIAL_RSTR, CONTINUE_RSTR = 0x0041B148, 0x0045E184, 0x0045E0D0
GREY_ID = 26

SLOT_A = (0x0062BF00, 0x0062C000)
SLOT_B = (0x0062D220, 0x0062D300)
G = SLOT_B[0]                          # globals
G_DIR, G_PAT, G_BEST, G_CNT, G_BT = 0x00, 0x04, 0x08, 0x0C, 0x10
LIT_STAR = 0x20                        # chars of the '*.*' literal (refcount -1 at +0x18, len +0x1C)
DATA = (b"\0" * 0x18 + struct.pack("<iI", -1, 3) + b"*.*\0").ljust(0x30, b"\0")
SCAN_VA = SLOT_A[0]
DRAW_VA = G + 0x30

SCAN = f"""
    push ebx
    sub esp, 0x158
    mov ebx, {G:#x}
    mov eax, dword ptr [{ENGINE_VAR:#x}]
    mov eax, dword ptr [eax]
    mov edx, dword ptr [eax+0x2c]
    lea eax, [ebx+{G_DIR}]
    mov ecx, {LIT_SAVE:#x}
    call {LStrCat3:#x}
    lea eax, [ebx+{G_PAT}]
    mov edx, dword ptr [ebx+{G_DIR}]
    lea ecx, [ebx+{LIT_STAR:#x}]
    call {LStrCat3:#x}
    lea eax, [ebx+{G_BEST}]
    call {LStrClr:#x}
    xor eax, eax
    mov dword ptr [ebx+{G_BT}], eax
    mov dword ptr [ebx+{G_BT + 4}], eax
    mov dword ptr [esp+0xc], eax
    mov eax, dword ptr [ebx+{G_PAT}]
    mov edx, 0x21
    mov ecx, esp
    call {FindFirst:#x}
    test eax, eax
    jnz done
lp:
    mov eax, dword ptr [esp+0xc]
    test eax, eax
    jz nxt
    mov ecx, dword ptr [eax-4]
    cmp ecx, 4
    jb nxt
    mov eax, dword ptr [eax+ecx-4]
    or eax, 0x20202000
    cmp eax, 0x6773612e
    je ok
    cmp eax, 0x6763612e
    jne nxt
ok:
    mov eax, dword ptr [esp+0x30]
    cmp eax, dword ptr [ebx+{G_BT + 4}]
    jb nxt
    ja take
    mov eax, dword ptr [esp+0x2c]
    cmp eax, dword ptr [ebx+{G_BT}]
    jbe nxt
take:
    mov eax, dword ptr [esp+0x2c]
    mov dword ptr [ebx+{G_BT}], eax
    mov eax, dword ptr [esp+0x30]
    mov dword ptr [ebx+{G_BT + 4}], eax
    lea eax, [ebx+{G_BEST}]
    mov edx, dword ptr [esp+0xc]
    call {LStrAsg:#x}
nxt:
    mov eax, esp
    call {FindNext:#x}
    test eax, eax
    je lp
    mov eax, esp
    call {FindClose:#x}
done:
    lea eax, [esp+0xc]
    call {LStrClr:#x}
    mov eax, dword ptr [ebx+{G_BEST}]
    add esp, 0x158
    pop ebx
    ret
"""


def click_src(scan_va):
    return f"""
    call {scan_va:#x}
    test eax, eax
    je out
    mov eax, dword ptr [{G + G_DIR:#x}]
    call {SetCurrentDir:#x}
    mov eax, dword ptr [{FILEDLG_VAR:#x}]
    mov esi, dword ptr [eax]
    xor eax, eax
    mov dword ptr [esi+0x148], eax
    mov eax, dword ptr [esi+0x58]
    or edx, -1
    call {LB_SetIndex:#x}
    mov eax, dword ptr [esi+0xdc]
    mov edx, dword ptr [{G + G_BEST:#x}]
    call {Edit_SetGText:#x}
    mov eax, esi
    mov edx, esi
    call {OPENBUT:#x}
out:
    jmp {MOUSEUP_EXIT:#x}
"""


DRAW = f"""
    cmp ebx, 2
    jne orig
    dec dword ptr [{G + G_CNT:#x}]
    jns cached
    mov dword ptr [{G + G_CNT:#x}], 15
    call {SCAN_VA:#x}
cached:
    cmp dword ptr [{G + G_BEST:#x}], 0
    jne orig
    mov eax, dword ptr [ebp-4]
    push eax
    mov edx, {GREY_ID}
    mov eax, dword ptr [esi+0x44]
    call {IL_Get:#x}
    mov ecx, dword ptr [ebp-0xc]
    add ecx, 0x163
    mov edx, dword ptr [ebp-0x10]
    imul edx, ebx
    add edx, dword ptr [ebp-8]
    mov edi, dword ptr [eax]
    call dword ptr [edi+0x84]
    jmp {DRAW_SKIP:#x}
orig:
    mov eax, dword ptr [ebp-4]
    push eax
    lea edx, [ebx+ebx*2]
    jmp {DRAW_BACK:#x}
"""


def build_caves():
    scan = asm(SCAN, SCAN_VA)
    draw = asm(DRAW, DRAW_VA)
    click_va = (DRAW_VA + len(draw) + 3) & ~3
    click = asm(click_src(SCAN_VA), click_va)
    caves = [("data", G, DATA), ("scan", SCAN_VA, scan), ("cave_click", click_va, click),
             ("cave_draw", DRAW_VA, draw)]
    for n, va, b in caves:
        lo, hi = SLOT_A if SLOT_A[0] <= va < SLOT_A[1] else SLOT_B
        assert va + len(b) <= hi, "%s overflows its slot (%08X + %d > %08X)" % (n, va, len(b), hi)
    hooks = [
        ("caption", CAPTION_SRC, struct.pack("<I", TUTORIAL_RSTR), struct.pack("<I", CONTINUE_RSTR)),
        ("jumptab2", JT_ENTRY2, struct.pack("<I", TUTORIAL_CASE), struct.pack("<I", click_va)),
        ("draw", DRAW_HOOK, bytes.fromhex("8B45FC508D145B"), asm("jmp %#x" % DRAW_VA, DRAW_HOOK) + b"\x90\x90"),
    ]
    assert len(hooks[2][3]) == 7
    return caves, hooks


# ---------------------------------------------------------------- ILB helpers
TRANSP_CHECK = 0x6072


def literal_offsets(payload, w, h, transparent):
    """{(x, y): byte offset} of every literal pixel of a multi-span RLESprite16 payload."""
    out, pos = {}, 0
    for y in range(h):
        reclen = struct.unpack_from("<I", payload, pos)[0]
        a, b, x = pos + 4, pos + reclen, 0
        while a < b:
            v = struct.unpack_from("<H", payload, a)[0]
            if v == transparent:
                x += struct.unpack_from("<H", payload, a + 2)[0] // 2
                a += 4
            else:
                out[(x, y)] = a
                x += 1
                a += 2
        if x != w:
            raise ValueError("row %d decodes to %d pixels, not %d" % (y, x, w))
        pos = (pos + reclen + 3) & ~3
    if not len(payload) - 3 <= pos <= len(payload):
        raise ValueError("trailing data in payload")
    return out


def rgb(v):
    r, g, b = (v >> 11) & 31, (v >> 5) & 63, v & 31
    return (r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)


def to565(r, g, b):
    return ((int(r) >> 3) << 11) | ((int(g) >> 2) << 5) | (int(b) >> 3)


def lum(v):
    r, g, b = rgb(v)
    return (r * 30 + g * 59 + b * 11) / 100


def grey(v, transparent):
    L = int(lum(v))
    n = to565(L, L, L)
    return n if n != transparent else n ^ 1


def layout(d):
    entries, base = spell_icons.walk(d)
    hdr_imgdir, hdr_len = struct.unpack_from("<II", d, 16)
    assert hdr_imgdir == base and hdr_len == len(d), "title.ilb header imgdir/filelen disagree with the walk"
    return {t["id"]: t for t, _s in entries}, [t["id"] for t, _s in entries], base


def payload(d, base, t):
    return bytes(d[base + t["off"]:base + t["off"] + t["size"]])


def record_span(d, base, ids, iid):
    """(start, end) of a top-level record's directory bytes, trailer included (non-composite)."""
    nxt = ids[ids.index(iid) + 1] if ids.index(iid) + 1 < len(ids) else None
    start = bytes(d[:base]).find(struct.pack("<ii", iid, 17) + b"\x03", 28)
    assert start > 0, "record %d not found" % iid
    end = bytes(d[:base]).find(struct.pack("<i", nxt), start + 8) if nxt is not None else base - 4
    assert end > start
    return start, end


# ---------------------------------------------------------------- --regen (art generator)
BOX = {16: (22, 21, 50, 38), 17: (22, 21, 50, 38), 18: (22, 22, 50, 38)}   # scroll box, clip coords


def regen_tables(d):
    ents, ids, base = layout(d)
    out = {}
    for iid in (16, 17, 18):
        t = ents[iid]
        cw, ch = t["clip"][:2]
        pl = payload(d, base, t)
        offs = literal_offsets(pl, cw, ch, t["transparent"])
        px = {p: struct.unpack_from("<H", pl, o)[0] for p, o in offs.items()}
        x0, y0, x1, y1 = BOX[iid]
        dark = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
                if (x, y) in px and lum(px[(x, y)]) < 80}
        seen, core = set(), set()
        for p in sorted(dark):
            if p in seen:
                continue
            stack, comp, edge = [p], [], False
            seen.add(p)
            while stack:
                x, y = stack.pop()
                comp.append((x, y))
                edge |= x in (x0, x1) or y in (y0, y1)
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if q in dark and q not in seen:
                        seen.add(q)
                        stack.append(q)
            if not edge and len(comp) >= 8:
                core.update(comp)
        mask = {(x + dx, y + dy) for x, y in core for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        assert all(p in px for p in mask), "mask reaches a transparent pixel"
        bnd = [rgb(px[(x + dx, y + dy)]) for x, y in mask for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
               if (x + dx, y + dy) not in mask]
        cur = {p: [sum(c[i] for c in bnd) / len(bnd) for i in range(3)] for p in mask}
        for _ in range(400):
            nxt = {}
            for x, y in mask:
                acc = [0.0, 0.0, 0.0]
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    c = cur[q] if q in mask else rgb(px[q])
                    for i in range(3):
                        acc[i] += c[i]
                nxt[(x, y)] = [a / 4 for a in acc]
            cur = nxt

        def ok(x, y):
            return (x, y) in px and (x, y) not in mask and lum(px[(x, y)]) >= 80
        table = []
        for (x, y) in sorted(mask, key=lambda p: offs[p]):
            res = (0, 0, 0)
            for s in (9, -9, 12, -12, 6, -6):
                if ok(x + s, y) and ok(x + s - 1, y) and ok(x + s + 1, y):
                    a, b, c = rgb(px[(x + s, y)]), rgb(px[(x + s - 1, y)]), rgb(px[(x + s + 1, y)])
                    res = tuple(a[i] - (a[i] + b[i] + c[i]) / 3 for i in range(3))
                    break
            col = [max(0, min(255, round(cur[(x, y)][i] + 0.7 * res[i]))) for i in range(3)]
            new = to565(*col)
            if new == t["transparent"]:
                new ^= 1
            table.append((offs[(x, y)], px[(x, y)], new))
        out[iid] = table
    return out


def pack_tables(tables):
    raw = b"".join(struct.pack("<HH", iid, len(tb)) + b"".join(struct.pack("<HHH", *e) for e in tb)
                   for iid, tb in sorted(tables.items()))
    return base64.b64encode(zlib.compress(raw, 9)).decode()


def unpack_tables(blob):
    raw, out, p = zlib.decompress(base64.b64decode(blob)), {}, 0
    while p < len(raw):
        iid, n = struct.unpack_from("<HH", raw, p)
        p += 4
        out[iid] = [struct.unpack_from("<HHH", raw, p + 6 * k) for k in range(n)]
        p += 6 * n
    return out


# Generated by --regen, 2026-11-22, from title.ilb as of 2026-09-09 (the Ziggurat logo build).
# 16: 130 px, 17: 127 px, 18: 113 px.
PIXELS = (
    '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')
PIXELS_SHA256 = '33e0abfbc24119ca3443f4c8cec6520eed7b2a73142f09b0673ab7a3869e8f3e'


# ---------------------------------------------------------------- ILB state / write
def ilb_plan(d):
    """-> (state text, new bytes for apply, new bytes for undo)."""
    assert hashlib.sha256(PIXELS.encode()).hexdigest() == PIXELS_SHA256, "PIXELS table damaged"
    tables = unpack_tables(PIXELS)
    ents, ids, base = layout(d)
    states, pix_state = [], {}
    for iid, tb in sorted(tables.items()):
        t = ents[iid]
        pl = payload(d, base, t)
        cur = [struct.unpack_from("<H", pl, o)[0] for o, _a, _b in tb]
        pix_state[iid] = ("original" if cur == [a for _o, a, _b in tb] else
                          "cleaned" if cur == [b for _o, _a, b in tb] else "FOREIGN")
        states.append("%d %s" % (iid, pix_state[iid]))
    if any(s == "FOREIGN" for s in pix_state.values()):
        return "  title.ilb: " + ", ".join(states) + " -- ABORT", None, None

    # the wanted state
    want = bytearray(d)
    for iid, tb in tables.items():
        t = ents[iid]
        for o, _a, b in tb:
            struct.pack_into("<H", want, base + t["off"] + o, b)
    t16 = ents[16]
    cw, ch = t16["clip"][:2]
    pl16 = payload(want, base, t16)
    grey_pl = bytearray(pl16)
    for o in literal_offsets(pl16, cw, ch, t16["transparent"]).values():
        struct.pack_into("<H", grey_pl, o, grey(struct.unpack_from("<H", pl16, o)[0], t16["transparent"]))
    grey_pl = bytes(grey_pl)

    if GREY_ID in ents:
        t26 = ents[GREY_ID]
        if ids[-1] != GREY_ID or base + t26["off"] + t26["size"] != len(d) or t26["size"] != len(grey_pl):
            return "  title.ilb: image %d exists but is not ours (not last, or other size) -- ABORT" % GREY_ID, None, None
        cur26 = payload(d, base, t26)
        states.append("%d %s" % (GREY_ID, "current" if cur26 == grey_pl else "stale"))
        want[base + t26["off"]:base + t26["off"] + len(grey_pl)] = grey_pl
        apply_bytes = want
    else:
        states.append("%d absent" % GREY_ID)
        assert bytes(want[base - 4:base]) == b"\xff\xff\xff\xff", "title.ilb directory has no closing -1"
        s, e = record_span(want, base, ids, 16)
        rec = bytearray(want[s:e])
        struct.pack_into("<i", rec, 0, GREY_ID)
        off_pos = rec.find(struct.pack("<iI", t16["size"], t16["off"]))
        assert off_pos > 0 and rec.count(struct.pack("<iI", t16["size"], t16["off"])) == 1
        struct.pack_into("<I", rec, off_pos + 4, len(want) - base)
        apply_bytes = bytearray(want[:base - 4]) + rec + want[base - 4:] + grey_pl
        struct.pack_into("<II", apply_bytes, 16, base + len(rec), len(apply_bytes))
        # verify: every old image unchanged, image 26 reads back
        e2, ids2, b2 = layout(apply_bytes)
        assert ids2 == ids + [GREY_ID], "the walk does not end with image %d" % GREY_ID
        for iid in ids:
            a, b = ents[iid], e2[iid]
            for k in ("typ", "w", "h", "size", "off", "clip", "transparent", "name"):
                assert a.get(k) == b.get(k), "image %d field %s moved" % (iid, k)
            assert payload(want, base, a) == payload(apply_bytes, b2, b), "image %d pixels moved" % iid
        n26 = e2[GREY_ID]
        assert payload(apply_bytes, b2, n26) == grey_pl and n26["clip"] == t16["clip"]
        assert game_ids(apply_bytes)[-1] == GREY_ID, "the game's walk stops before image 26"

    # the undo state
    und = bytearray(d)
    for iid, tb in tables.items():
        t = ents[iid]
        for o, a, _b in tb:
            struct.pack_into("<H", und, base + t["off"] + o, a)
    if GREY_ID in ents:
        s, e = record_span(und, base, ids, GREY_ID)
        t26 = ents[GREY_ID]
        und = bytearray(und[:s]) + und[e:base + t26["off"]]
        struct.pack_into("<II", und, 16, base - (e - s), len(und))
        e3, ids3, _b3 = layout(und)
        assert ids3 == [i for i in ids if i != GREY_ID]
    return "  title.ilb: " + ", ".join(states), bytes(apply_bytes), bytes(und)


def game_ids(d):
    """Top-level ids as the game's loader reads them: it stops at the first top-level -1."""
    import inspect
    src = inspect.getsource(spell_icons.walk).replace(
        "            o += 4\n            continue\n        top = rec(True)",
        "            break\n        top = rec(True)").replace(
        "    if o != imgdir:\n        raise", "    if o > imgdir - 4:\n        raise")
    assert "break\n        top = rec(True)" in src, "spell_icons.walk changed"
    ns = dict(spell_icons.__dict__)
    exec(src.replace("def walk(", "def gwalk("), ns)
    return [t["id"] for t, _s in ns["gwalk"](d)[0]]


# ---------------------------------------------------------------- driver
def exe_state(d, caves, hooks):
    states = []
    for n, va, van, new in hooks:
        o = va2off(d, va)
        cur = bytes(d[o:o + len(van)])
        states.append((n, "vanilla" if cur == van else "installed" if cur == new else "FOREIGN " + cur.hex(" ")))
    zones = []
    for lo, hi in (SLOT_A, SLOT_B):
        z = bytes(d[va2off(d, lo):va2off(d, lo) + (hi - lo)])
        mine = [(va, b) for _n, va, b in caves if lo <= va < hi]
        img = bytearray(hi - lo)
        for va, b in mine:
            img[va - lo:va - lo + len(b)] = b
        zones.append("zero" if not any(z) else "ours" if z == bytes(img) else "NOT ZERO")
    # dword hooks carry their own HIGHLOW fixup (absolute pointers): expected
    rl = [v for n, va, van, _ in hooks for v in relocs_in(d, va, va + len(van)) if not (len(van) == 4 and v == va)]
    rl += relocs_in(d, *SLOT_A) + relocs_in(d, *SLOT_B)
    return states, zones, rl


def main():
    argv = sys.argv[1:]
    apply_, undo = "--apply" in argv, "--undo" in argv
    assert not (apply_ and undo)
    if "--regen" in argv:
        d = open(ILB, "rb").read()
        tb = regen_tables(d)
        blob = pack_tables(tb)
        print("PIXELS = %r" % blob)
        print("PIXELS_SHA256 = %r" % hashlib.sha256(blob.encode()).hexdigest())
        print("# %s" % ", ".join("%d: %d px" % (k, len(v)) for k, v in sorted(tb.items())))
        return
    caves, hooks = build_caves()
    print("build_continue_button -- title screen Continue orb")
    d = bytearray(open(EXE, "rb").read())
    states, zones, rl = exe_state(d, caves, hooks)
    print("  %s: %s   slot A %08X-%08X: %s   slot B %08X-%08X: %s   .reloc: %s" % (
        os.path.basename(EXE), ", ".join("%s %s" % s for s in states), SLOT_A[0], SLOT_A[1], zones[0],
        SLOT_B[0], SLOT_B[1], zones[1], ", ".join("%08X" % v for v in rl) or "none"))
    print("  caves: " + ", ".join("%s %08X (%d B)" % (n, va, len(b)) for n, va, b in caves))
    ilb = open(ILB, "rb").read()
    text, ilb_apply, ilb_undo = ilb_plan(ilb)
    print(text)
    if "--dis" in argv:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
        md = Cs(CS_ARCH_X86, CS_MODE_32)
        for n, va, b in caves[1:]:
            print("\n%s @ %08X" % (n, va))
            for i in md.disasm(b, va):
                print("  %08X  %-24s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
    fatal = (any(s.startswith("FOREIGN") for _n, s in states) or rl or "NOT ZERO" in zones
             or ilb_apply is None)
    if fatal:
        sys.exit("ABORT: foreign bytes at a hook, a .reloc under a hook/slot, a slot not ours, or title.ilb not ours")
    exe_vanilla = all(s == "vanilla" for _n, s in states) and zones == ["zero", "zero"]
    exe_installed = all(s == "installed" for _n, s in states) and zones == ["ours", "ours"]
    if not (exe_vanilla or exe_installed):
        print("  AoWz.exe is MIXED (some hooks or slots ours, some not)")
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    kill_aow()
    if apply_:
        if not os.path.exists(os.path.join(BACKUPS, "title.ilb.pre-continue")):
            os.makedirs(BACKUPS, exist_ok=True)
            shutil.copyfile(ILB, os.path.join(BACKUPS, "title.ilb.pre-continue"))
            print("  snapshot backups/title.ilb.pre-continue")
        if ilb_apply != ilb:
            open(ILB, "wb").write(ilb_apply)
        for lo, hi in (SLOT_A, SLOT_B):
            d[va2off(d, lo):va2off(d, lo) + (hi - lo)] = b"\0" * (hi - lo)
        for _n, va, b in caves:
            d[va2off(d, va):va2off(d, va) + len(b)] = b
        for _n, va, _van, new in hooks:
            d[va2off(d, va):va2off(d, va) + len(new)] = new
        write_atomic(EXE, d)
        print("\nAPPLIED to %s and %s" % (os.path.basename(EXE), os.path.relpath(ILB, GAME)))
    else:
        for _n, va, van, _new in hooks:
            d[va2off(d, va):va2off(d, va) + len(van)] = van
        for lo, hi in (SLOT_A, SLOT_B):
            d[va2off(d, lo):va2off(d, lo) + (hi - lo)] = b"\0" * (hi - lo)
        write_atomic(EXE, d)
        if ilb_undo != ilb:
            open(ILB, "wb").write(ilb_undo)
        print("\nUNDONE on %s and %s" % (os.path.basename(EXE), os.path.relpath(ILB, GAME)))
    d2 = bytearray(open(EXE, "rb").read())
    s2, z2, _r = exe_state(d2, caves, hooks)
    print("  now: %s; slots %s; %s" % (", ".join("%s %s" % s for s in s2), "/".join(z2), ilb_plan(open(ILB, "rb").read())[0].strip()))


if __name__ == "__main__":
    main()
