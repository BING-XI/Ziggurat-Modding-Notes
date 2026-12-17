#!/usr/bin/env python
r"""
build_fame_pay.py -- the gold and mana pay buttons of every hire window and of the merchant's box.
AoWz.exe (three forms rewritten in place, ten hooks, one cave slot of stubs) and Int\Fonts\Age10.ILB
(two glyphs added).  The row's logic is three routines in build_fame.py's AoWEPACK slot -- ui_offer,
ui_click, ui_merchant -- because the exe's cave space is spent; the stubs here pass them the exe's
own objects, a descriptor of the form and the SetGText thunk.
Owner's rulings: 2026-12-03 "Hire/Pay with Gold, and Hire/Pay with Mana, as two buttons", 1 mana
worth 2 gold, the shortfall of the chosen resource made up from the other, the same for an
independent party or hero met on the map and for a city; 2026-12-05, with a screenshot of the hero
offer: "use the gold and mana icons, no 'hire with' text only '27 [gold icon]'", and "move the
Cancel button into the third large slot next to the other two, and make it say 'Refuse'".
The payment itself is build_fame.py's too: APPLY THAT FIRST, and undo this script before undoing
it -- the stubs jump into AoWEPACK through the rebase delta ([0x0045DF7C] + (entry - 0x558FA040)).

WHICH OFFERS
    offer_mana(log) in AoWEPACK answers 1 for a THeroJoinEventLog (a hero's offer) and for a
    TNegotiateRequestEventLog (a mercenary group, an independent party or hero met on the map, a
    city) that has a price, for a human player.  Prisoners, a free join and every computer player
    get 0: the vanilla window.

THE GLYPHS (Int\Fonts\Age10.ILB, the font of every button here)
    A button draws its three-piece image and one line of text; it cannot draw an icon beside the
    text (ILIcon replaces the image).  The font is an image library indexed by character code,
    and its text loop draws whatever image the code has (TImageLibraryFont, Ilpack 0x55214320:
    image.vmt[+0x84]; advance = image width + CharacterDistance), so the two icons are glyphs:
        0x80  the gold pile   Int\LBIcon.ILB image 31, 16x13, its top row dropped -> 16x12
        0x81  the mana crystal  Int\Icons.ILB image 5, 15x15, scaled -> 12x12
    Both are Sprite16 records (type 22, RGB565, key 0xF81F), so the font's colour changes (one
    entry of its 8-bit palette) leave them alone.  12 px is the font's own height: a taller glyph
    would raise TImageLibraryFont's line height for every Age10 text.  Codes 0x80 and 0x81 were
    unused.  The records go before the directory's closing -1 and the pixels at the end of the
    file, as build_fame_card.py does in RelFr.ILB.  The file is the vanilla one (SHA-256 checked),
    ours, or unknown, which aborts.
    A caption is IntToStr(price) + ' ' + the glyph: gold = the price [log+0x30], mana = (price + 1)
    div 2.  Width: digits 7 px each, the space 6, the glyph 17 or 13.

THE FORMS (THEROJOINDLG, TPARTYJOINDLG, TCITYJOINDLG; vanilla in AoWz.exe before this script)
    Each gets a fourth TAOWButton "ManaBtn", hidden: a copy of the form's accept button (LeftBtn /
    AcceptBtn: same images, font, black text, the same OnClick method).  The four buttons become
    awLeft with LeftOffset = WinLeft at their vanilla places, so that the caves can move them (a
    realign recomputes awCenter and awRight from the parent).  A form cannot grow (the next
    resource follows it), so the rewrite is length-neutral as in build_tower_reroll_exe.py: the
    buttons' Alignment.*Percent properties go (awLeft uses none; TAOWAlignment starts zeroed), then
    zero-valued Percent properties of other components until the stream fits, and the tail is
    zero-padded.  The pristine bytes come from the vanilla AoW.exe in the game root, checked by
    SHA-1; a form is pristine, ours or unknown, which aborts.
    No published field names ManaBtn: the caves find it in the form's Components by name.

THE ROW (ui_offer, called on every show with the form's descriptor)
    A button's end caps are part of its image (GenericB 19-21: 24 px each; the city's 34-36: 12
    and 13), so a row of touching buttons draws its own knots and text has about width - 24 px.
        not an offer_mana log      accept | Attack | Cancel at the vanilla places, ManaBtn hidden
        offer_mana, no Attack      gold | mana | Refuse on the three vanilla places
        offer_mana, Attack shown   gold | mana | Attack | Cancel on four places
                                   hero  71 / 156 / 241 / 326, 84 wide   (vanilla 71 / 184 / 298, 112)
                                   party 32 / 126 / 221 / 316, 92 wide   (vanilla 32 / 160 / 288, 120)
                                   city  32 / 131 / 230 / 328, 95 wide   (vanilla 32 w119 / 165 w125 / 304 w119)
    "No Attack": the hero offer's own routine hides MiddleBtn; on a party request with no moving
    army ([log+0x44] = nil: a mercenary group) ui_offer hides it.  Those are the offers that came
    to the player, so their third button reads 'Refuse'; where the player walked up it stays
    Cancel.  ui_place(button, left, width) calls the button's own SetWinLeft (+0x58), SetWidth
    (+0x60) and SetSize (+0x30) and writes the alignment's LeftOffset ([[button+0xD4]+0x18]).
    Hooks: the hero form's three `call 0x0043864C` (0x0043880F hero offer, 0x004388F4 a party with
    a hero, 0x004389C3 Accept / Reject), the party form's two `call 0x00437B3C` (0x00437CA1
    request, 0x00437DAF prisoners), the city form's 0x004374CA (5 B, before Dlg.Visible; the city
    form never writes its captions, so AcceptBtn's own is saved into G_ACCEPT on the first pass
    and put back first).
THE CLICKS
    LeftBtnClick 0x004389FC (hero), 0x00437DE0 (party) and AcceptBtnClick 0x00437514 (city), 5 B
    entries -> stubs.  ManaBtn fires the same method; on an offer_mana log ui_click writes 1 to the
    log's byte +0x35 when the Sender is ManaBtn and 0 otherwise (padding in TJoinEventLog;
    build_fame.py copies it into the TNegotiateTE as "mana first"), then runs the vanilla body.
    A click without the funds shows the engine's 'Not enough gold and mana' and leaves the window.
MERCHANT (TMessageDlg; YesBtn2 +0x8C, NoBtn2 +0x90, CancelBtn2 +0x94, YesNoCancelPnl +0x88, the log
    +0xB8, the close callback's data +0xB4 = the merchant's hero)
    build_fame.py's merchant box is a TMessageEventLog with buttons 3 (Yes / No / Cancel) and the
    padding byte [log+0x27] = 1.  The show routine's case 3 at 0x0040E9D0 (8 B) -> cave_msg: on the
    marked log ui_merchant makes the three read price + gold glyph, mana price + mana glyph and
    'Refuse' (results 3, 4 and 2; merchant_answer reads them), the price from merchant_price; on any
    other log they get their own captions back, saved into G_YES / G_NO / G_CANCEL on the first
    pass.

aowInt.dpl (base 0x59800000) IS THE GAME'S INTERFACE PACKAGE; AoWInterface.dpl in the same folder is
another build with other offsets, which the first version of this script took its caption offset
from (+0x8C; the saved Yes / No / Accept captions were read from the wrong field).  From aowInt:
TAoWComponent +0x75 Visible, +0x7C Width, +0x80 Height, +0x84 WinLeft, +0x88 WinTop, +0xCC parent,
+0xD4 the TAOWAlignment (+0x04 WidthPercent, +0x08 / +0x0C left / right percent, +0x18 / +0x1C
LeftOffset / RightOffset, +0x28 AlignWidth: 1 awLeft, 2 awRight, 3 awBoth, 4 awCenter);
TAOWBaseButton +0x90 the caption; TAOWButton VMT 0x59810DC0: +0x2C Validate, +0x30 SetSize, +0x34
ReAlign, +0x58 SetWinLeft, +0x5C SetWinTop, +0x60 SetWidth, +0x6C SetVisible, +0x80 Draw.

Slot: AoWz.exe .ibnr 0x0063C600-0x0063C9FF, exclusive (build_scenario_pin.py starts at 0x0063CA00).
FORWARD HAZARD: as build_fame_card.py -- build_taskbar_coords.py's --apply from any state other
than INSTALLED zero-fills .ibnr up to 0x0063CFFF and its --undo truncates the section.  Undo this
script before either, then re-apply it.

Not tested in a game beyond the owner's screenshot of the first layout: launched to the main menu
only (the forms and the font are loaded at start-up, so a form or a font the readers reject fails
there).  Unproven: how the glyphs sit on the buttons; the four-button rows; TMessageDlg's Yes / No
/ Cancel layout, which is vanilla's own but nothing in this mod had shown before.

    python build_scripts/build_fame_pay.py            dry run + state
    python build_scripts/build_fame_pay.py --dis
    python build_scripts/build_fame_pay.py --apply
    python build_scripts/build_fame_pay.py --undo
"""
import base64, hashlib, os, struct, sys, zlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "re_tools")))
import exe_patch as X                                    # noqa: E402
from exe_patch import asm, jmp_to, kill_aow              # noqa: E402
import aowepack_patch as P                               # noqa: E402
import dfm_edit as D                                     # noqa: E402
import ilb as ILBTOOL                                    # noqa: E402
import zigexe                                            # noqa: E402
import build_fame                                        # noqa: E402  (assembles, writes nothing)
UI_OFFER, UI_CLICK, UI_MERCHANT = (build_fame.E[k] for k in ("ui_offer", "ui_click", "ui_merchant"))
ENGINE_BLOBS = [(va, blob) for n, va, blob in build_fame.caves if n in ("ui_offer", "ui_click", "ui_merchant")]

MANA_NAME = "ManaBtn"
VANILLA_EXE = os.path.join(os.path.dirname(X.GAME), "AoW.exe")
# resource: SHA-1 of the pristine form; (accept, attack, cancel) buttons and their form fields;
# the log's form field; the three vanilla places and the four places as (WinLeft, WinWidth);
# 1 = hide Attack on a request with no moving army
FORMS = {
    "THEROJOINDLG": dict(sha="3f8d71ec4773e676c85d4b951ee52b28fac2f724",
                         buttons=("LeftBtn", "MiddleBtn", "RightBtn"), fields=(0x74, 0x68, 0x70), log=0x9C,
                         three=((71, 112), (184, 112), (298, 112)),
                         four=((71, 84), (156, 84), (241, 84), (326, 84)), flags=0),
    "TPARTYJOINDLG": dict(sha="f06adb79c92a0d3548f8b961504ded6fe5737223",
                          buttons=("LeftBtn", "MiddleBtn", "RightBtn"), fields=(0x7C, 0x68, 0x78), log=0xAC,
                          three=((32, 120), (160, 120), (288, 120)),
                          four=((32, 92), (126, 92), (221, 92), (316, 92)), flags=1),
    "TCITYJOINDLG": dict(sha="9d42ab66d398de330275703a89c1cc83e7de557c",
                         buttons=("AcceptBtn", "AttackBtn", "CancelBtn"), fields=(0x6C, 0x60, 0x5C), log=0x8C,
                         three=((32, 119), (165, 125), (304, 119)),
                         four=((32, 95), (131, 95), (230, 95), (328, 95)), flags=0),
}

# ---- the glyphs --------------------------------------------------------------------------------
FONT = os.path.join(X.GAME, "Int", "Fonts", "Age10.ILB")
FONT_SHA256 = "3189327ed6d046d4ffdb524e702610b361cbdd8e24826c8107c85f11cf5c4695"
GOLD_CH, MANA_CH, GLYPH_H, GLYPH_KEY = build_fame.GOLD_CH, build_fame.MANA_CH, 12, 0xF81F
assert (GOLD_CH, MANA_CH) == (0x80, 0x81)
GLYPHS = (
    (GOLD_CH, 16,
     "eNqT/yEPhSuC9K/13/O91nX0ZZD8D3To5qR97tXZrrM9ZwWunTt7uhhdXs0pOYpn7ZZ7te8N72UseYFhQpMjg2FSEktz"
     "3j21OWx7Wa3Q5Q85PgxMXbJszezvm++5Nqd7IcsttlxsqeLF4vUkS8Vr+VmO6HavFUHpXulOENkjWcuXnDq6cu/Ko65H"
     "U6u33Mtag+yPFM3WyV1HV+09dbRrr/pe9yUngnjva11D+KNFUzHpYeKWe9fvRb8Pvra4KM2LKerSM4Q/1JwWBSYlLek+"
     "MnnJZJY5zUVPLBkMFS2Ts/rvuTdD/KGsuLjo3JqLZ7mvNRe1aD51THRMyloy+d53tr3NRRAXslqlaC4xPGrIZvW+moVh"
     "iSEMguQA48LFpg=="),
    (MANA_CH, 12,
     "eNqT/yEPhYsEDkvI/8CExTVGJehiDAwfs/+d23MswJlZ0bCGgQEmWlzz/3/d+7jn9se3lDyWmBC8XBMkvr44/njMsvrn"
     "f8/ZzJt/P6jGEaj+sECA991jf/fZXd//ve75v2Ny5+dfF0pZzHFY4GKw3fm693bX657P+y53/u42++OXohcLgEw3rNl/"
     "32ae7PX65zXr6s8L5YDMXq4ZlLNYQCjG/nzc/br38+8blcBc0+H1LoqBgd86ZtmdfXzeMFEEDK4JqsHm30MChwUQPACI"
     "ypKJ"),
)


def glyph_pixels(i):
    code, w, b64 = GLYPHS[i]
    px = zlib.decompress(base64.b64decode(b64))
    assert len(px) == w * GLYPH_H * 2
    return px


def glyph_record(code, w, size, off):
    """A Sprite16 directory record, field for field as RelFr.ILB's (type 22, info 3)."""
    name = b"font.BMP"
    return (struct.pack("<ii", code, 22) + b"\x03" + struct.pack("<i", len(name)) + name
            + struct.pack("<iiiii", w, GLYPH_H, 0, 0, 0) + b"\x01" + struct.pack("<iI", size, off)
            + struct.pack("<iiii", w, GLYPH_H, 256, 0) + struct.pack("<I", 0x56509310)
            + struct.pack("<iiiii", w, GLYPH_H, 0, 0, GLYPH_KEY) + struct.pack("<i", -1))


def font_plan(d):
    """-> (state, bytes with the glyphs, vanilla bytes); state vanilla / ours / unknown."""
    def build(v):
        imgdir, flen = struct.unpack_from("<II", v, 16)
        assert flen == len(v) and v[imgdir - 4:imgdir] == b"\xff\xff\xff\xff"
        recs, pix, off = b"", b"", len(v) - imgdir
        for i, (code, w, _b) in enumerate(GLYPHS):
            px = glyph_pixels(i)
            recs += glyph_record(code, w, len(px), off)
            pix += px
            off += len(px)
        out = bytearray(v[:imgdir - 4]) + recs + v[imgdir - 4:] + pix
        struct.pack_into("<II", out, 16, imgdir + len(recs), len(out))
        return bytes(out), len(recs), len(pix)

    if hashlib.sha256(d).hexdigest() == FONT_SHA256:
        new, _r, _p = build(d)
        return "vanilla", new, d
    # ours: taking the records and the pixel tail off again gives the vanilla file
    nrec = sum(len(glyph_record(c, w, 0, 0)) for c, w, _b in GLYPHS)
    npix = sum(w * GLYPH_H * 2 for _c, w, _b in GLYPHS)
    imgdir = struct.unpack_from("<I", d, 16)[0]
    if imgdir > nrec + 32 and len(d) > npix:
        van = bytearray(d[:imgdir - 4 - nrec]) + d[imgdir - 4:len(d) - npix]
        struct.pack_into("<II", van, 16, imgdir - nrec, len(van))
        van = bytes(van)
        if hashlib.sha256(van).hexdigest() == FONT_SHA256 and build(van)[0] == d:
            return "ours", d, van
    return "unknown", None, None


def check_font(new):
    """The patched font parses to its end and holds both glyphs."""
    parsed = ILBTOOL.parse(new)
    recs = parsed["images"]
    assert parsed["dir_consumed"] == parsed["dir_end"], "the font's directory does not end where it should"
    by = {r["id"]: r for r in recs}
    for code, w, _b in GLYPHS:
        r = by[code]
        assert (r["w"], r["h"]) == (w, GLYPH_H), r
    return len(recs)


# ---- the forms ---------------------------------------------------------------------------------
def locate(data, resname):
    """-> (file offset, size) of an RCDATA payload, by name (the walk of build_herodlg_tall.py)."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    opt = pe + 24
    soff = opt + struct.unpack_from("<H", data, pe + 20)[0]
    rsrc = struct.unpack_from("<I", data, opt + 112)[0]
    secs = [struct.unpack_from("<IIII", data, soff + 40 * i + 8) for i in range(nsec)]

    def rva2off(rva):
        for vsz, va, rsz, raw in secs:
            if va <= rva < va + max(vsz, rsz):
                return raw + (rva - va)
        raise ValueError("RVA %#x in no section" % rva)

    def entries(diroff):
        nn, ni = struct.unpack_from("<HH", data, diroff + 12)
        out = []
        for i in range(nn + ni):
            name, val = struct.unpack_from("<II", data, diroff + 16 + 8 * i)
            if name & 0x80000000:
                noff = rva2off(rsrc + (name & 0x7FFFFFFF))
                ln = struct.unpack_from("<H", data, noff)[0]
                nm = data[noff + 2:noff + 2 + 2 * ln].decode("utf-16le")
            else:
                nm = "#%d" % name
            out.append((nm, val))
        return out

    rc = next(v for n, v in entries(rva2off(rsrc)) if n == "#10")
    ent = next(v for n, v in entries(rva2off(rsrc + (rc & 0x7FFFFFFF))) if n == resname)
    langs = entries(rva2off(rsrc + (ent & 0x7FFFFFFF)))
    drva, dsize = struct.unpack_from("<II", data, rva2off(rsrc + (langs[0][1] & 0x7FFFFFFF)))
    return rva2off(drva), dsize


def enc_int(name, val):
    if -128 <= val <= 127:
        return D.shortstr(name) + bytes([D.I8]) + struct.pack("<b", val)
    assert -32768 <= val <= 32767
    return D.shortstr(name) + bytes([D.I16]) + struct.pack("<h", val)


def is_percent(name):
    return name.startswith("Alignment.") and name.endswith("Percent")


def transform(orig, resname):
    """pristine form -> the rewritten form, same length."""
    f = FORMS[resname]
    buttons, row = f["buttons"], f["three"]
    assert hashlib.sha1(orig).hexdigest() == f["sha"], "%s is not the pristine form" % resname
    w = D.walk(orig)
    assert not any(orig[w.consumed:])
    comps, order = {}, []
    for path, name, typ, s, e, val in w.props:
        c = path.split("/")[-1]
        if c not in comps:
            comps[c] = {"hdr": None, "props": []}
            order.append(c)
        if name == "$class":
            comps[c]["hdr"] = (s, e)
        else:
            comps[c]["props"].append((name, typ, s, e, val))

    def rebuilt(comp, slot, header=None, hidden=False):
        left, width = slot
        hs, he = comps[comp]["hdr"]
        out = bytearray(header if header is not None else orig[hs:he])
        if hidden:
            assert not any(n == "Visible" for n, *_ in comps[comp]["props"])
            out += D.shortstr("Visible") + bytes([D.FALSE])
        seen = set()
        for name, typ, s, e, val in comps[comp]["props"]:
            if is_percent(name):
                continue
            if name in ("WinLeft", "Alignment.LeftOffset"):
                out += enc_int(name, left)
            elif name == "WinWidth":
                out += enc_int(name, width)
            elif name == "Alignment.RightOffset":
                out += enc_int(name, 0)
            elif name == "Alignment.AlignWidth":
                out += D.shortstr(name) + bytes([D.IDENT]) + D.shortstr("awLeft")
            else:
                out += orig[s:e]
            seen.add(name)
        need = {"WinLeft", "WinWidth", "Alignment.LeftOffset", "Alignment.RightOffset",
                "Alignment.AlignWidth", "Text", "OnClick"}
        assert need <= seen, "%s lacks %s" % (comp, need - seen)
        return bytes(out) + b"\x00\x00"

    def span(comp):
        """A leaf object's bytes: header .. the two terminators after its last property."""
        hs, _he = comps[comp]["hdr"]
        end = max(p[3] for p in comps[comp]["props"])
        assert orig[end:end + 2] == b"\x00\x00", "%s is not a leaf object" % comp
        return hs, end + 2

    accept, attack, cancel = buttons
    hs, he = comps[accept]["hdr"]
    hdr = orig[hs:he]
    tail = D.shortstr(accept)
    assert hdr.endswith(tail)
    mana_hdr = hdr[:-len(tail)] + D.shortstr(MANA_NAME)
    edits = []
    s, e = span(accept)
    edits.append((s, e, rebuilt(accept, row[0]) + rebuilt(accept, row[1], header=mana_hdr, hidden=True)))
    for comp, slot in ((attack, row[1]), (cancel, row[2])):
        s, e = span(comp)
        edits.append((s, e, rebuilt(comp, slot)))
    grow = sum(len(r) - (e - s) for s, e, r in edits)
    for c in order:                                   # pay for the growth, earliest component first
        if c in buttons:
            continue
        for name, typ, s, e, val in comps[c]["props"]:
            if grow > 0 and is_percent(name) and typ == D.I8 and val == 0:
                edits.append((s, e, b""))
                grow -= e - s
    assert grow <= 0, "%s: %d B short of room" % (resname, grow)
    out, pos = bytearray(), 0
    for s, e, r in sorted(edits):
        assert pos <= s <= e
        out += orig[pos:s] + r
        pos = e
    out += orig[pos:w.consumed]
    assert len(out) <= len(orig)
    out += b"\x00" * (len(orig) - len(out))
    out = bytes(out)
    # the rewrite parses, ends where it should, and holds what was asked
    w2 = D.walk(out)
    assert not any(out[w2.consumed:])
    got = {(p.split("/")[-1], n): (t, v) for p, n, t, _s, _e, v in w2.props}
    names = [p.split("/")[-1] for p, n, _t, _s, _e, _v in w2.props if n == "$class"]
    assert names == order[:order.index(accept) + 1] + [MANA_NAME] + order[order.index(accept) + 1:]
    for comp, (left, width) in zip((accept, MANA_NAME, attack, cancel), (row[0], row[1], row[1], row[2])):
        assert got[(comp, "WinLeft")][1] == left and got[(comp, "WinWidth")][1] == width
        assert got[(comp, "Alignment.LeftOffset")][1] == left and got[(comp, "Alignment.AlignWidth")][1] == "awLeft"
        assert got[(comp, "Alignment.RightOffset")][1] == 0
    assert got[(MANA_NAME, "Visible")][0] == D.FALSE
    assert got[(MANA_NAME, "OnClick")][1] == got[(accept, "OnClick")][1]
    return out


def form_states(exe, vanilla):
    """-> {resname: (state, file offset, pristine, patched)}; state pristine / ours / unknown."""
    out = {}
    for res, f in FORMS.items():
        off, size = locate(exe, res)
        voff, vsize = locate(vanilla, res)
        orig = vanilla[voff:voff + vsize]
        assert size == vsize and hashlib.sha1(orig).hexdigest() == f["sha"], \
            "%s: the vanilla exe's form is not the known one" % res
        new = transform(orig, res)
        cur = exe[off:off + size]
        out[res] = ("pristine" if cur == orig else "ours" if cur == new else "unknown", off, orig, new)
    return out


# ---- caves -------------------------------------------------------------------------------------
SLOT = (0x0063C600, 0x0063CA00)
G_YES, G_NO, G_CANCEL, G_ACCEPT = 0x0063C600, 0x0063C604, 0x0063C608, 0x0063C60C
SET_BTEXT, LSTR_ASG = 0x0040323C, 0x004010E8
MAP_IAT, ENGINE_MAP = 0x0045DF7C, 0x558FA040
BTN_CAPTION = 0x90                                       # aowInt.dpl's TAOWBaseButton: the caption

# a form's descriptor, read by build_fame.py's ui_offer: +0 log field, +4 accept, +8 attack, +0xC
# cancel button fields, +0x10 flags, +0x14 three (left, width) pairs, +0x2C four pairs
_data = bytearray(16)
DESC = {}
for _res, _f in FORMS.items():
    DESC[_res] = SLOT[0] + len(_data)
    _data += struct.pack("<5I", _f["log"], *_f["fields"], _f["flags"])
    assert len(_data) - (DESC[_res] - SLOT[0]) == build_fame.D_THREE
    for _pair in _f["three"]:
        _data += struct.pack("<II", *_pair)
    assert len(_data) - (DESC[_res] - SLOT[0]) == build_fame.D_FOUR
    for _pair in _f["four"]:
        _data += struct.pack("<II", *_pair)
DATA = bytes(_data)

E = dict(eng_ui_offer=0x0063C700, eng_ui_click=0x0063C718, eng_ui_merchant=0x0063C728,
         cave_hj_fill=0x0063C740, cave_pj_fill=0x0063C758, cave_cj_show=0x0063C770,
         cave_msg=0x0063C7C0, cave_hj_click=0x0063C880, cave_pj_click=0x0063C8A8,
         cave_cj_click=0x0063C8D0)

HJ_FILL, HJ_FILL_CALLS = 0x0043864C, (0x0043880F, 0x004388F4, 0x004389C3)
PJ_FILL, PJ_FILL_CALLS = 0x00437B3C, (0x00437CA1, 0x00437DAF)
CJ_SHOW = 0x004374CA
HJ_LEFT, PJ_LEFT, CJ_ACCEPT = 0x004389FC, 0x00437DE0, 0x00437514
MSG_CASE3 = 0x0040E9D0
PROLOGUE = bytes.fromhex("558bec6a00")                   # push ebp / mov ebp,esp / push 0
assert MANA_NAME == "ManaBtn"                            # ui_is_mana compares the letters


def engine(entry, with_settext):
    """Jump to an AoWEPACK entry through the rebase delta, ECX = the SetGText thunk if asked."""
    tail = f"push ecx\n    mov  ecx, {SET_BTEXT:#x}\n    ret" if with_settext else "jmp  ecx"
    return f"""
    mov  ecx, [{MAP_IAT:#x}]
    add  ecx, {entry - ENGINE_MAP:#x}
    {tail}
"""


def click(log, body):
    """An accept handler's entry (EAX form, EDX Sender): ui_click notes which button it was."""
    return f"""
    push eax
    push edx
    mov  eax, [eax+{log:#x}]
    call {E['eng_ui_click']:#x}
    pop  edx
    pop  eax
    push ebp
    mov  ebp, esp
    push 0
    jmp  {body + 5:#x}
"""


def save_caption(field, var):
    return f"""
    mov  eax, [ebx+{field:#x}]
    mov  edx, [eax+{BTN_CAPTION:#x}]
    mov  eax, {var:#x}
    call {LSTR_ASG:#x}
"""


def restore_caption(field, var):
    return f"""
    mov  eax, [ebx+{field:#x}]
    mov  edx, [{var:#x}]
    call {SET_BTEXT:#x}
"""


SRC = {}
SRC["eng_ui_offer"] = engine(UI_OFFER, True)
SRC["eng_ui_click"] = engine(UI_CLICK, False)
SRC["eng_ui_merchant"] = engine(UI_MERCHANT, True)
SRC["cave_hj_fill"] = f"""
    push eax
    mov  edx, {DESC['THEROJOINDLG']:#x}
    call {E['eng_ui_offer']:#x}
    pop  eax
    jmp  {HJ_FILL:#x}
"""
SRC["cave_pj_fill"] = f"""
    push eax
    mov  edx, {DESC['TPARTYJOINDLG']:#x}
    call {E['eng_ui_offer']:#x}
    pop  eax
    jmp  {PJ_FILL:#x}
"""
SRC["cave_cj_show"] = f"""
    cmp  dword ptr [{G_ACCEPT:#x}], 0
    jne  cs_saved
    {save_caption(FORMS['TCITYJOINDLG']['fields'][0], G_ACCEPT)}
cs_saved:
    {restore_caption(FORMS['TCITYJOINDLG']['fields'][0], G_ACCEPT)}
    mov  eax, ebx
    mov  edx, {DESC['TCITYJOINDLG']:#x}
    call {E['eng_ui_offer']:#x}
    mov  dl, 1
    mov  eax, [ebx+0x44]
    jmp  {CJ_SHOW + 5:#x}
"""
MSG = build_fame
SRC["cave_msg"] = f"""
    cmp  dword ptr [{G_YES:#x}], 0
    jne  m_saved
    {save_caption(MSG.MSG_YES, G_YES)}
    {save_caption(MSG.MSG_NO, G_NO)}
    {save_caption(MSG.MSG_CANCEL, G_CANCEL)}
m_saved:
    cmp  byte ptr [esi+0x27], 1
    jne  m_plain
    mov  eax, ebx
    mov  edx, esi
    call {E['eng_ui_merchant']:#x}
    jmp  m_go
m_plain:
    {restore_caption(MSG.MSG_YES, G_YES)}
    {restore_caption(MSG.MSG_NO, G_NO)}
    {restore_caption(MSG.MSG_CANCEL, G_CANCEL)}
m_go:
    mov  dl, 1
    mov  eax, [ebx+0x88]
    jmp  {MSG_CASE3 + 8:#x}
"""
SRC["cave_hj_click"] = click(FORMS["THEROJOINDLG"]["log"], HJ_LEFT)
SRC["cave_pj_click"] = click(FORMS["TPARTYJOINDLG"]["log"], PJ_LEFT)
SRC["cave_cj_click"] = click(FORMS["TCITYJOINDLG"]["log"], CJ_ACCEPT)


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


order = sorted(E, key=E.get)
assert SLOT[0] + len(DATA) <= E[order[0]], "the data (%d B) runs into the first cave" % len(DATA)
caves = [("data", SLOT[0], DATA)]
for i, name in enumerate(order):
    blob = asm(SRC[name], E[name])
    end = E[order[i + 1]] if i + 1 < len(order) else SLOT[1]
    assert E[name] + len(blob) <= end, "%s (%d B) runs into the next entry" % (name, len(blob))
    caves.append((name, E[name], blob))

hooks = [(va, call_to(va, HJ_FILL), call_to(va, E["cave_hj_fill"])) for va in HJ_FILL_CALLS]
hooks += [(va, call_to(va, PJ_FILL), call_to(va, E["cave_pj_fill"])) for va in PJ_FILL_CALLS]
hooks += [
    (CJ_SHOW, bytes.fromhex("b2018b4344"), jmp_to(CJ_SHOW, E["cave_cj_show"], 5)),
    (HJ_LEFT, PROLOGUE, jmp_to(HJ_LEFT, E["cave_hj_click"], 5)),
    (PJ_LEFT, PROLOGUE, jmp_to(PJ_LEFT, E["cave_pj_click"], 5)),
    (CJ_ACCEPT, PROLOGUE, jmp_to(CJ_ACCEPT, E["cave_cj_click"], 5)),
    (MSG_CASE3, bytes.fromhex("b2018b8388000000"), jmp_to(MSG_CASE3, E["cave_msg"], 8)),
]


def main():
    argv = sys.argv[1:]
    apply_, undo = "--apply" in argv, "--undo" in argv
    dll = open(P.TARGET, "rb").read()
    core = all(dll[P.va2off(dll, va):P.va2off(dll, va) + len(blob)] == blob for va, blob in ENGINE_BLOBS)
    print("  build_fame.py's ui_offer, ui_click and ui_merchant: %s" % ("present" if core else "MISSING"))
    font = open(FONT, "rb").read()
    fstate, fnew, fvan = font_plan(font)
    print("  %s: glyphs 0x%02X and 0x%02X %s" % (os.path.relpath(FONT, X.GAME), GOLD_CH, MANA_CH,
                                                {"vanilla": "absent", "ours": "installed"}.get(fstate, fstate)))
    if fstate == "unknown":
        sys.exit("ABORT: Age10.ILB is neither the vanilla font nor this script's")
    print("  the font with the glyphs holds %d images" % check_font(fnew))
    vanilla = open(VANILLA_EXE, "rb").read()
    plans = {}
    for exe in zigexe.EXES:
        path = os.path.join(X.GAME, exe)
        st = form_states(open(path, "rb").read(), vanilla)
        plans[path] = st
        print("  %s forms: %s" % (exe, ", ".join("%s %s" % (r, st[r][0]) for r in FORMS)))
        if any(s[0] == "unknown" for s in st.values()):
            sys.exit("ABORT: a form is neither pristine nor this script's")
    if apply_ and not core:
        sys.exit("ABORT: apply build_fame.py first")

    def write_forms(index):
        for path, st in plans.items():
            d = bytearray(open(path, "rb").read())
            for res, (_state, off, orig, new) in st.items():
                d[off:off + len((orig, new)[index])] = (orig, new)[index]
            P.write_atomic(path, d)

    if apply_:
        kill_aow()
        if font != fnew:
            open(FONT, "wb").write(fnew)
            print("  glyphs written")
        write_forms(1)
        print("  forms written")
    done = X.run("build_fame_pay", hooks, caves, SLOT)
    if undo and done in ("undo", None):
        write_forms(0)
        print("  forms back to vanilla")
        if font != fvan:
            open(FONT, "wb").write(fvan)
            print("  glyphs removed")


if __name__ == "__main__":
    main()
