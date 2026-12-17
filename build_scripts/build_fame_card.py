#!/usr/bin/env python
r"""
build_fame_card.py -- the leader's unit card shows Fame in place of Race Relation.
AoWz.exe (two call retargets, one cave) and Int\Scenes\RelFr.ILB (one image added).
Owner's ruling 2026-12-03.  The number comes from build_fame.py's fame_get: APPLY THAT FIRST, and
undo this script before undoing it.

THE CARD
    TUnitWindow's fill routine UpdateUnitWindow 0x00407DB8 sets the Info tab's right box for every
    unit: icon RelationIcn (form +0x1EC) := image 11 + relation, value line RelationV (+0x1F0) :=
    the status word, through TAOWLabel.SetGText at 0x0040802F (unit with a race) or 0x00408077
    ('None').  The caption RelationLbl (+0x200) is DFM text the code never writes.
    Both SetGText calls are retargeted to cave_card (EAX = RelationV, EDX = the text, EBX = the unit,
    ESI = the address of the form variable, [ebp-8] a string temporary the host releases):
      a TLeader (@IsClass against [0x0045DFC0])
          icon shown and set to image FAME_IMAGE, caption 'Fame', value = IntToStr(fame), where
          fame = fame_get(the leader's player) called through the rebase delta
          ([0x0045DF7C] + (fame_get - 0x558FA040)); a leader owned by nobody shows his level.
      anything else
          caption put back, then the original SetGText.  The caption's own text is saved into the
          cave's dword G_CAPTION (@LStrAsg) on the first fill, so a translated caption survives.
    Every leader a player can open shows fame, his own or another's.  The window refills only on
    unit and army events, so an open card can show a stale number.

THE IMAGE
    Int\Scenes\RelFr.ILB holds the relation faces (ids 11..15: Sprite16, 51x36 canvas, 37x36 clip at
    x 6, key 0x0067).  Image FAME_IMAGE = 51 is added as a copy of record 11 with new pixels: the
    Call Hero horn in gold with a red banner on the handshake badge's navy disc and gold ring (the
    owner chose draft A, "rectified to the game's normal colour scheme"; generator
    fame-badge-prototype.py in the session notes).  The record goes before the directory's closing
    -1, the pixels at the end of the file; imgdir (+16) and file length (+20) are fixed.  The card's
    grey ring (UnitWin.ILB image 20) is drawn over it as over a face.
    TCustomImageLibrary.Get does not bounds-check an id, so the exe hook and the image go in and
    come out together.  The first --apply snapshots backups\RelFr.ILB.pre-fame.

Slot: AoWz.exe .ibnr 0x0063C400-0x0063C5FF, exclusive (G_CAPTION, the 'Fame' literal, cave_card).
FORWARD HAZARD: build_taskbar_coords.py owns .ibnr from 0x00633000; its --apply from any state
other than INSTALLED zero-fills up to 0x0063CFFF and its --undo truncates the section.  Undo this
script before either, then re-apply it.

Not tested in a game: launched to the main menu only.

    python build_scripts/build_fame_card.py            dry run + state
    python build_scripts/build_fame_card.py --dis
    python build_scripts/build_fame_card.py --apply
    python build_scripts/build_fame_card.py --undo
"""
import base64, hashlib, os, shutil, struct, sys, zlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "re_tools")))
import exe_patch as X                                    # noqa: E402
from exe_patch import asm, kill_aow                      # noqa: E402
import aowepack_patch as P                               # noqa: E402
import spell_icons                                       # noqa: E402  (walk reads composites)
import build_fame                                        # noqa: E402  (assembles, writes nothing)
FAME_GET = build_fame.E["fame_get"]                      # its fixed entry, 0x55890000
FAME_GET_HEAD = [blob for n, _va, blob in build_fame.caves if n == "fame_get"][0]

FAME_IMAGE, DONOR = 51, 11
ILB = os.path.join(X.GAME, "Int", "Scenes", "RelFr.ILB")
BACKUPS = os.path.join(X.GAME, "backups")
CW, CH, KEY = 37, 36, 0x0067

PIXELS_SHA256 = "4a456700e678ab885069dc9f17804cf9a1cf16c7f741f8a282080fa91f50773f"
PIXELS = zlib.decompress(base64.b64decode(
    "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"
))

# ---- exe ---------------------------------------------------------------------------------------
SLOT = (0x0063C400, 0x0063C600)
G_CAPTION = 0x0063C400
STR_FAME = 0x0063C408                  # AnsiString literal: refcount -1, length 4, 'Fame'
CAVE = 0x0063C420
SITE_A, SITE_B = 0x0040802F, 0x00408077
SET_GTEXT, SET_CURRENT, IS_CLASS = 0x00403254, 0x00403204, 0x00401070
GET_PLAYERS, GET_LEVEL, INT_TO_STR, LSTR_ASG = 0x00402464, 0x0040270C, 0x004013AC, 0x004010E8
IAT_MAP, IAT_TLEADER = 0x0045DF7C, 0x0045DFC0
MAP_VAR = 0x558FA040                   # AoWE.AoWHSMap, the variable [IAT_MAP] points at

DATA = (b"\0" * 8 + struct.pack("<iI", -1, 4) + b"Fame\0").ljust(CAVE - SLOT[0], b"\0")
SRC = f"""
    push eax
    push edx
    cmp  dword ptr [{G_CAPTION:#x}], 0
    jne  c_have
    mov  eax, [esi]
    mov  eax, [eax+0x200]
    mov  edx, [eax+0x90]
    mov  eax, {G_CAPTION:#x}
    call {LSTR_ASG:#x}
c_have:
    mov  eax, ebx
    mov  edx, [{IAT_TLEADER:#x}]
    call {IS_CLASS:#x}
    test al, al
    jz   c_plain
    movsx edx, byte ptr [ebx+0x24]
    test edx, edx
    jle  c_level
    mov  eax, [{IAT_MAP:#x}]
    mov  eax, [eax]
    test eax, eax
    jz   c_level
    mov  eax, [eax+0x140]
    call {GET_PLAYERS:#x}
    test eax, eax
    jz   c_level
    mov  ecx, [{IAT_MAP:#x}]
    add  ecx, {(FAME_GET - MAP_VAR) & 0xFFFFFFFF:#x}
    call ecx
    jmp  c_num
c_level:
    mov  eax, ebx
    call {GET_LEVEL:#x}
    movsx eax, al
c_num:
    lea  edx, [ebp-8]
    call {INT_TO_STR:#x}
    mov  eax, [esi]
    mov  eax, [eax+0x1EC]
    push eax
    mov  dl, 1
    mov  ecx, [eax]
    call dword ptr [ecx+0x6C]
    pop  eax
    mov  edx, {FAME_IMAGE}
    call {SET_CURRENT:#x}
    mov  eax, [esi]
    mov  eax, [eax+0x200]
    mov  edx, {STR_FAME + 8:#x}
    call {SET_GTEXT:#x}
    pop  edx
    pop  eax
    mov  edx, [ebp-8]
    jmp  {SET_GTEXT:#x}
c_plain:
    mov  eax, [esi]
    mov  eax, [eax+0x200]
    mov  edx, [{G_CAPTION:#x}]
    call {SET_GTEXT:#x}
    pop  edx
    pop  eax
    jmp  {SET_GTEXT:#x}
"""


def call_to(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


caves = [("data", SLOT[0], DATA), ("cave_card", CAVE, asm(SRC, CAVE))]
hooks = [(SITE_A, bytes.fromhex("e820b2ffff"), call_to(SITE_A, CAVE)),
         (SITE_B, bytes.fromhex("e8d8b1ffff"), call_to(SITE_B, CAVE))]


# ---- image library -----------------------------------------------------------------------------
def layout(d):
    entries, base = spell_icons.walk(d)
    imgdir, flen = struct.unpack_from("<II", d, 16)
    assert imgdir == base and flen == len(d), "RelFr.ILB header disagrees with the walk"
    return {t["id"]: t for t, _s in entries}, [t["id"] for t, _s in entries], base


def record_span(d, base, iid):
    """(start, end) of a plain Sprite16 record's directory bytes, trailer included."""
    start = bytes(d[:base]).find(struct.pack("<ii", iid, 22) + b"\x03", 28)
    assert start > 0, "record %d not found" % iid
    end = bytes(d[:base]).find(b"\xff\xff\xff\xff", start + 8)
    assert end > start
    return start, end + 4


def ilb_plan(d):
    """-> (state, bytes after apply, bytes after undo); state FOREIGN aborts."""
    assert hashlib.sha256(PIXELS).hexdigest() == PIXELS_SHA256 and len(PIXELS) == CW * CH * 2
    ents, ids, base = layout(d)
    assert bytes(d[base - 4:base]) == b"\xff\xff\xff\xff", "the directory has no closing -1"
    if FAME_IMAGE in ents:
        t = ents[FAME_IMAGE]
        if ids[-1] != FAME_IMAGE or base + t["off"] + t["size"] != len(d) or t["size"] != len(PIXELS):
            return "FOREIGN (image %d exists and is not ours)" % FAME_IMAGE, None, None
        cur = bytes(d[base + t["off"]:base + t["off"] + t["size"]])
        app = bytearray(d)
        app[base + t["off"]:base + t["off"] + t["size"]] = PIXELS
        s, e = record_span(d, base, FAME_IMAGE)
        assert e == base - 4, "image %d is not the last record" % FAME_IMAGE
        und = bytearray(d[:s]) + d[e:base + t["off"]]
        struct.pack_into("<II", und, 16, base - (e - s), len(und))
        _e, ids3, _b = layout(und)
        assert ids3 == ids[:-1]
        return ("installed" if cur == PIXELS else "installed, stale pixels"), bytes(app), bytes(und)
    t = ents[DONOR]
    assert t["typ"] == 22 and t["clip"] == [CW, CH, 6, 0] and t["transparent"] == KEY and t["size"] == len(PIXELS)
    s, e = record_span(d, base, DONOR)
    rec = bytearray(d[s:e])
    struct.pack_into("<i", rec, 0, FAME_IMAGE)
    pair = struct.pack("<iI", t["size"], t["off"])
    assert rec.count(pair) == 1
    struct.pack_into("<I", rec, rec.find(pair) + 4, len(d) - base)
    app = bytearray(d[:base - 4]) + rec + d[base - 4:] + PIXELS
    struct.pack_into("<II", app, 16, base + len(rec), len(app))
    e2, ids2, b2 = layout(app)
    assert ids2 == ids + [FAME_IMAGE], "the walk does not end with image %d" % FAME_IMAGE
    for iid in ids:
        a, b = ents[iid], e2[iid]
        for k in ("typ", "w", "h", "size", "off", "clip", "transparent", "name"):
            assert a.get(k) == b.get(k), "image %d field %s moved" % (iid, k)
        if a["off"] is not None:
            assert d[base + a["off"]:base + a["off"] + a["size"]] == app[b2 + b["off"]:b2 + b["off"] + b["size"]]
    n = e2[FAME_IMAGE]
    assert bytes(app[b2 + n["off"]:b2 + n["off"] + n["size"]]) == PIXELS and n["clip"] == t["clip"]
    return "absent", bytes(app), bytes(d)


def main():
    argv = sys.argv[1:]
    apply_, undo = "--apply" in argv, "--undo" in argv
    d = open(ILB, "rb").read()
    state, app, und = ilb_plan(d)
    print("  %s: image %d %s" % (os.path.relpath(ILB, X.GAME), FAME_IMAGE, state))
    if app is None:
        sys.exit("ABORT: RelFr.ILB is not ours to change")
    dll = open(P.TARGET, "rb").read()
    o = P.va2off(dll, FAME_GET)
    core = dll[o:o + len(FAME_GET_HEAD)] == FAME_GET_HEAD
    print("  build_fame.py's fame_get at %08X: %s" % (FAME_GET, "present" if core else "MISSING"))
    if apply_ and not core:
        sys.exit("ABORT: apply build_fame.py first")
    if apply_:
        kill_aow()
        snap = os.path.join(BACKUPS, "RelFr.ILB.pre-fame")
        if not os.path.exists(snap):
            os.makedirs(BACKUPS, exist_ok=True)
            shutil.copyfile(ILB, snap)
            print("  snapshot backups/RelFr.ILB.pre-fame")
        if app != d:
            open(ILB, "wb").write(app)
            print("  wrote image %d (%d B of pixels)" % (FAME_IMAGE, len(PIXELS)))
    done = X.run("build_fame_card", hooks, caves, SLOT)
    if undo and und != d and (done == "undo" or done is None):
        open(ILB, "wb").write(und)
        print("  removed image %d" % FAME_IMAGE)


if __name__ == "__main__":
    main()
