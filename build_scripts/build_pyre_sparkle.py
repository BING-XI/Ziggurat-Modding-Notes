#!/usr/bin/env python3
r"""
build_pyre_sparkle.py -- a city under Pyre of Vitality sparkles on the world map (2026-11-22).
Ported from Inioch's AoWx 1.37.420, where a city under Fountain of Life shows a blue sparkle
(his patch_city_enchant_ui_v1.py v3, part 2 and hook C).  Pyre of Vitality is vanilla's Fountain of
Life renamed (spell 52, class TFountainOfLife, a single-city enchantment, city enchantment type 0 =
bit 0x01 of the TCity bitset [city+0x5C]), so the scope is AoWx's.

THREE FILES, one --apply / --undo:
  Images\Effects\PYRESPRK.ILB   new: the 12 sparkle frames
  Release\Spells.pfs            record 62 (spell 52): image slot 1 added; nothing else changes
  AoWEPACK.dpl                  two hooks and a cave

THE ART (owner's ruling 2026-11-22: red, the hue of Pyre's own cast twinkle, not AoWx's blue)
  AoWx's sparkle is Spells.pfs record 385 (his gfx holder, spell 375) slot 1: EFFECTS\DUALDF.ILB
  1150-1161, 12 frames 48x48, Sprite16 (raw RGB565 of the clip rectangle, key 0xF81F), drawn
  bmAlpha (draw mode 0x102) at 90 (ILPACK's TBlendMode: 0 bmUser, 1 bmAlpha, 2 bmBrighten,
  3 bmIntensity, 4 bmShadow, 5 bmLinearAlpha).  --extract copies those 12 records verbatim into
  Modding Resources/Inioch/aowx_city_sparkle/ (EFcityench.ILB + manifest.json; not published).
  The build reads that copy (sha256-checked), sets every pixel's HSV hue to PYRE_HUE (0.05: the
  median hue of TWINKGR.ILB 220-228, the TwinkRed twinkle Ziggurat's record 62 casts with, where
  vanilla's casts TwinkBlue 160-168), keeps saturation and value, and writes the frames as ids
  0-11 named PyreSprk00-11.BMP.  Every other directory field (size, clip, key, draw mode, blend,
  pixel format) is AoWx's, checked field by field.  Deterministic.

THE RECORD  Spells.pfs record 62, tag 0x0C slot 1 (empty before; slot 0 is the cast twinkle, 10 the
  book icon): EFFECTS\PYRESPRK.ILB frames 0-11 at (-24, -26), kind 4, f8 0, f18 3, f20 9 (AoWx's
  slot fields).  f20 is the sequence's start phase: an editor save of Spells.pfs rewrites it (live
  1 on 2026-12-17), and the slot is recognised with any f20 (`ours`; until 2026-12-17 the dry run
  aborted on it).  Only the cave reads slot 1: TFountainOfLife.ShowFountain 0x557B166C and
  TSpell.PlayDefaultCastEffects 0x5577956C both ask for slot 0.  Rewritten as remove + insert
  (build_embrittle_pfs.py's splice); every other record proved byte-identical, CRC repaired.

THE ENGINE  (AoWEPACK.dpl; every address below checked against the live file on each run)
  City.TCityOverlayHS.Show 0x557A91D0 (EAX = the overlay HS -> ESI, [ESI+0xC] = the city,
  [EBP-4]/[EBP-8] = the city hex's origin on screen (HXtoHP - dx/dy), [EBP+8] = the surface) draws
  vanilla's Warmonger, Gold Rush and Anti-Magic Shell overlays, nothing for Fountain of Life.
  HOOK B  0x557A920A (13 B)  `mov ecx,[esi+0xC] / cmp byte [ecx+0x64],0 / je 0x557A950A`
          -> jmp cave_show + 8 nop.  No .reloc under it, no jump into it.
  HOOK C  0x557AA930 (1 B, the mask byte TCity.MakeVisible 0x557AA8F8 ANDs with [city+0x5C])
          0x0E -> 0x0F.  The overlay HS [city+0x60] enters the scene only when a masked bit is
          set; vanilla's mask (Gold Rush 2, shell 4, Warmonger 8) left Fountain of Life's 1 out.
          The scene is rebuilt each frame, so casting and expiry need nothing more.
  CAVE  slot 0x558D5800-0x558D5BFF (exclusive).
    cave_show  (+0): vanilla's gate first: [city+0x64] = 0 (the seated player cannot see the
      city) -> 0x557A950A, vanilla's exit.  So every player who can see the city sees the sparkle,
      the same gate as vanilla's own overlays.  Bit 0x01 clear -> resume.  Else
      GetSpell(52) 0x55779AC8 (EAX = [AoWHSSet]+0x84) -> [spell+0x2C] -> GetImageSequence(1)
      0x557028E4; nil at any step -> resume.  The footprint by city size (TCity.GetSize =
      [[city+8]+0x78], 1-4, anything else read as 1) comes from FOOT: the four TPadResource
      footprints (Release.hss tag 7, byte-identical in vanilla, Ziggurat and AoWx) on the HSEngine
      spiral, size 1 the centre, 2 + NE, 3 + SW + NW, 4 + N + NE + NW; the neighbour offsets on
      screen are N (0,-32), NE (32,-16), NW (-32,-16), SW (-32,16).  Each hex draws at its origin
      + (16,16) with tick + 7*i.  Resume 0x557A9217 with ECX = the city and EAX = [EBP-8], the
      registers the replaced bytes left.
    pdraw  (EAX = sequence; stack x, y, tick, surface; ret 0x10): a pure draw.  frame =
      (tick / 6) mod n, n = the sequence's frame TList [seq+0x1C] count, id = its item; then
      TCustomImageLibrary.ImageExist / Get 0x55702944 / 0x55702934 on [seq+0x10] and the image's
      VMT +0x84, TLibraryImage.Show (EDX = x + [seq+0x24], ECX = y + [seq+0x28], push surface).
      Nothing is written to the sequence: ShowLooped would advance the sequence's own counters on
      every call, so N hexes would run N times as fast (AoWx's v2 finding).
    The map tick is [[AoWHSMap 0x558FA040]+0x40], the one Show itself reads for Warmonger's pulse.
    PIC: rel32 calls and jumps into the image; AoWHSSet, AoWHSMap and FOOT through the
    `call / pop ebx / sub ebx, <pop VA>` delta.
  RNG: no draw.  The frame is a function of the map tick and the hex index; neither generator is
  touched, and the host draws nothing.

COUPLINGS
  * Hook C's mask byte is shared by every city enchantment bit.  Another feature that wants an
    overlay for a new bit must OR its bit in here (and undo order then matters).
  * Spells.pfs record 62 is also Pyre's name, description, mana and cast twinkle, which other
    edits may change: this script owns slot 1 only and compares the rest of the record with what
    it found (a changed record is rewritten with its new other fields and our slot 1).
  * DualDF.ILB 1150-1161 are AoWx's frames, used only through the extracted copy.

PROVED 2026-11-22: applied on live, then launched to the main menu from a hidden copy.  --apply and
--undo round-trip AoWEPACK.dpl and Spells.pfs byte-identically on a scratch copy.
UNPROVEN (launch only, owner's rule 2026-11-22): the sparkle's look and placement on a real city,
and the pace (6 ticks a frame, AoWx's) were not seen in game.

    python3 -B build_scripts/build_pyre_sparkle.py                    dry run + state
    python3 -B build_scripts/build_pyre_sparkle.py --apply            write all three
    python3 -B build_scripts/build_pyre_sparkle.py --undo             hooks vanilla, slot zeroed,
                                                                      slot 1 removed, ILB deleted
    python3 -B build_scripts/build_pyre_sparkle.py --dis              disassemble the cave
    python3 -B build_scripts/build_pyre_sparkle.py --extract <AoWx>   (re)copy AoWx's frames
"""
import colorsys, hashlib, importlib.util, json, os, re, struct, sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aowepack_patch as P                                    # noqa: E402

GAME = P.GAME
TOOLS = os.path.join(HERE, "..", "re_tools")
SRC_DIR = os.path.join(GAME, "Modding Resources", "Inioch", "aowx_city_sparkle")
SRC_ILB = os.path.join(SRC_DIR, "EFcityench.ILB")
SRC_MAN = os.path.join(SRC_DIR, "manifest.json")
FX = os.path.join(GAME, "Images", "Effects")
OUT_ILB = os.path.join(FX, "PYRESPRK.ILB")
TWINK = os.path.join(FX, "TwinkGr.ILB")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ilb = _load(os.path.join(TOOLS, "ilb.py"), "_ilb")
E = _load(os.path.join(HERE, "build_embrittle_pfs.py"), "_emb")
DF = _load(os.path.join(HERE, "build_deathfire_pfs.py"), "_df")

# ---------------------------------------------------------------------------------------- the art
AOWX_REC, AOWX_SLOT = 385, 1                 # AoWx Spells.pfs: spell 375's record, the city sparkle
AOWX_IDS = list(range(1150, 1162))
PYRE_HUE = 0.05                              # TwinkRed (TWINKGR.ILB 220-228): median hue 0.0503
N_FRAMES = 12
KEY = 0xF81F


def _ci(folder, *parts):
    """Case-insensitive path join (AoWx's files keep their Windows spelling)."""
    p = folder
    for part in parts:
        names = {n.lower(): n for n in os.listdir(p)}
        p = os.path.join(p, names.get(part.lower(), part))
    return p


def _records(data, p):
    """{id: (record bytes, pixel bytes, parsed)} in directory order."""
    imgs = p["images"]
    out = {}
    for k, r in enumerate(imgs):
        end = imgs[k + 1]["dir_off"] if k + 1 < len(imgs) else p["hdr"]["imgdir"] - 4
        o = p["hdr"]["imgdir"] + r["offset"]
        out[r["id"]] = (bytes(data[r["dir_off"]:end]), bytes(data[o:o + r["size"]]), r)
    return out


def _ilb_bytes(header28, recs):
    """recs: [(record bytes with the offset field to fill, pixels, name length)] -> an ILB."""
    dir_bytes, data = bytearray(), bytearray()
    for raw, pix, nlen in recs:
        raw = bytearray(raw)
        struct.pack_into("<i", raw, 13 + nlen + 25, len(data))
        dir_bytes += raw
        data += pix
    dir_bytes += struct.pack("<i", -1)
    imgdir = 28 + len(dir_bytes)
    head = bytearray(header28)
    struct.pack_into("<III", head, 16, imgdir, imgdir + len(data), 0)
    return bytes(head + dir_bytes + data)


def extract(aowx):
    """Copy AoWx's 12 sparkle records (directory record + pixels, verbatim) into SRC_DIR."""
    spells = open(_ci(aowx, "Release", "Spells.pfs"), "rb").read()
    base, _ent, _ws, span = E.records(bytearray(spells))
    slot = DF.seq_parse(DF.fields(E.body_of(spells, base, span, AOWX_REC))[DF.TAG_IMG])[AOWX_SLOT]
    assert slot and slot["name"].upper() == b"EFFECTS\\DUALDF.ILB" and slot["frames"] == AOWX_IDS, \
        "AoWx's record %d slot %d moved: %r" % (AOWX_REC, AOWX_SLOT, slot)
    src = _ci(aowx, "Images", "Effects", "DualDF.ILB")
    data = open(src, "rb").read()
    p = ilb.parse(data)
    have = _records(data, p)
    recs = []
    for i in AOWX_IDS:
        raw, pix, r = have[i]
        assert r["type"] == 22 and r["drawmode"] == 0x102 and r["s16"][4] == KEY, "frame %d changed" % i
        recs.append((raw, pix, len(r["name"])))
    out = _ilb_bytes(data[:28], recs)
    os.makedirs(SRC_DIR, exist_ok=True)
    open(SRC_ILB, "wb").write(out)
    ver = open(_ci(aowx, "AoWx.version")).read().strip() if os.path.exists(_ci(aowx, "AoWx.version")) else "?"
    man = {"aowx_version": ver, "source": "Images/Effects/DualDF.ILB ids %d-%d (Spells.pfs record %d slot %d)"
           % (AOWX_IDS[0], AOWX_IDS[-1], AOWX_REC, AOWX_SLOT),
           "slot": {k: v for k, v in slot.items() if k not in ("name", "frames", "chain")},
           "sha256": hashlib.sha256(out).hexdigest()}
    json.dump(man, open(SRC_MAN, "w"), indent=1)
    print("  extracted %d frames from AoWx %s -> %s (%d B)" % (len(recs), ver, SRC_ILB, len(out)))


def load_source():
    man = json.load(open(SRC_MAN))
    data = open(SRC_ILB, "rb").read()
    if hashlib.sha256(data).hexdigest() != man["sha256"]:
        sys.exit("ABORT: %s does not match its manifest" % SRC_ILB)
    return data, man


def recolour(v):
    r, g, b = ((v >> 11) & 31) / 31, ((v >> 5) & 63) / 63, (v & 31) / 31
    _h, s, val = colorsys.rgb_to_hsv(r, g, b)
    r, g, b = colorsys.hsv_to_rgb(PYRE_HUE, s, val)
    out = (int(round(r * 31)) << 11) | (int(round(g * 63)) << 5) | int(round(b * 31))
    assert out != KEY
    return out


def build_ilb():
    data, _man = load_source()
    p = ilb.parse(data)
    src = _records(data, p)
    assert sorted(src) == AOWX_IDS, "the extracted copy does not hold 1150-1161"
    recs, table = [], {}
    for k, i in enumerate(AOWX_IDS):
        raw, pix, r = src[i]
        nlen = len(r["name"])
        name = b"PyreSprk%02d.BMP" % k
        new = struct.pack("<i", k) + raw[4:9] + struct.pack("<i", len(name)) + name + raw[13 + nlen:]
        n = len(pix) // 2
        vals = struct.unpack("<%dH" % n, pix)
        pix = struct.pack("<%dH" % n, *(v if v == KEY else table.setdefault(v, recolour(v)) for v in vals))
        recs.append((new, pix, len(name)))
    out = _ilb_bytes(data[:28], recs)
    q = ilb.parse(out)
    assert q["dir_consumed"] == q["dir_end"] == q["hdr"]["imgdir"] and all(x["trailer_ok"] for x in q["images"])
    skip = {"idx", "id", "name", "offset", "dir_off"}
    for k, (a, b) in enumerate(zip(q["images"], (src[i][2] for i in AOWX_IDS))):
        assert a["id"] == k and {x: y for x, y in a.items() if x not in skip} == \
            {x: y for x, y in b.items() if x not in skip}, "frame %d: a directory field moved" % k
    return out


def ilb_state(want):
    have = open(OUT_ILB, "rb").read() if os.path.exists(OUT_ILB) else None
    return "absent" if have is None else "current" if have == want else "STALE"


# ------------------------------------------------------------------------------------- the record
SPELL = 52                                   # Pyre of Vitality (vanilla Fountain of Life)
REC = SPELL + 10
SLOT_IDX = 1
SLOT = {"name": b"EFFECTS\\PYRESPRK.ILB", "f8": 0, "f18": 3, "kind": 4, "f20": 9, "xs": -24, "ys": -26,
        "ft10": 0, "frames": list(range(N_FRAMES)), "chain": None}
FIRE = 5


def ours(slot):
    """Slot 1 is this script's whatever its f20.  On an animated (kind 4) slot f20 is the sequence's
    start phase, and AoWzEd writes a new one into every such slot each time it saves Spells.pfs
    whole (05-spells-added.md: 78 slots of the file differ in f20 alone between two saves).  The
    cave never reads it: pdraw takes the frame from the map tick.  --apply writes f20 9 into an
    empty slot and leaves a slot the editor has since saved as it is; --undo removes either."""
    return slot is not None and dict(slot, f20=SLOT["f20"]) == SLOT


def rec_body(body, add):
    """Record 62 with slot 1 set (add) or emptied; everything else as found."""
    f = DF.fields(body)
    assert f.get(E.TAG_SPHERE) == bytes([FIRE]), "record %d is not a Fire spell any more" % REC
    slots = DF.seq_parse(f[DF.TAG_IMG])
    assert slots[0] and slots[0]["name"].upper() == b"EFFECTS\\TWINKGR.ILB", "record %d slot 0 is not the cast twinkle" % REC
    assert slots[10] and slots[10]["kind"] == 0, "record %d slot 10 is not the book icon" % REC
    cur = slots[SLOT_IDX]
    if cur is not None and not ours(cur):
        sys.exit("ABORT: record %d slot %d holds something else: %r" % (REC, SLOT_IDX, cur))
    slots[SLOT_IDX] = (cur if cur is not None else dict(SLOT)) if add else None
    f[DF.TAG_IMG] = DF.seq_build(slots)
    assert DF.seq_parse(f[DF.TAG_IMG]) == slots
    return E.reserialise(f)


def pfs_plan(add):
    d = E.read(E.SPELLS)
    if (E.zlib.crc32(bytes(d[4:])) & 0xFFFFFFFF) != E.PFS_RESIDUE:
        sys.exit("ABORT: Spells.pfs CRC residue already wrong")
    base, _ent, _ws, span = E.records(d)
    body = E.body_of(d, base, span, REC)
    slot = DF.seq_parse(DF.fields(body)[DF.TAG_IMG])[SLOT_IDX]
    state = ("absent" if slot is None else "present" if slot == SLOT
             else "present (start phase f20 = %d, as an editor save left it)" % slot["f20"] if ours(slot)
             else "FOREIGN")
    want = rec_body(body, add)
    if want == body:
        return d, None, state
    out = E.remove(d, REC)
    donor = min(i for i in span if i != REC)
    out = E.insert(out, REC, donor, lambda _donor: want)[0]
    E.fix_crc(out)
    problem = E.audit(d, out, REC, expect_present=True)
    if problem:
        sys.exit("ABORT: audit failed -- %s (nothing written)" % problem)
    nb, _e2, _w2, nsp = E.records(out)
    assert E.body_of(out, nb, nsp, REC) == want
    return d, out, state


# ------------------------------------------------------------------------------------- the engine
CAVE_SLOT = (0x558D5800, 0x558D5C00)
SHOW, SHOW_END = 0x557A91D0, 0x557A9514      # City.TCityOverlayHS.Show .. SetMode
H_B, B_LEN = 0x557A920A, 13
B_VANILLA = bytes.fromhex("8b4e0c807964000f84f3020000")
R_B, X_B = 0x557A9217, 0x557A950A            # resume (test bit 8) / Show's exit
H_C = 0x557AA930                             # TCity.MakeVisible's overlay mask byte
MAKEVIS, MAKEVIS_END = 0x557AA8F8, 0x557AA938
MAKEVIS_VANILLA = bytes.fromhex("53568bf28bd8f6430c0175298bd68bc3e88f78f5ff8a435c220530a97a55"
                                "8a1534a97a553ad0740d8bd68b43608b08ff91f00000005e5bc30e000000"
                                "00000000")
PYRE_BIT = 0x01
AOWHSMAP, AOWHSSET = 0x558FA040, 0x558FA044  # vars; [0x558E9494] / [0x558E92E8] point at them
SC_OFF, IMG_OFF, TICK_OFF = 0x84, 0x2C, 0x40
GETSPELL, GETSEQ, EXIST, LIBGET = 0x55779AC8, 0x557028E4, 0x55702944, 0x55702934
PERIOD, PHASE = 6, 7                         # map ticks per frame; tick offset between hexes
ANCHOR = (16, 16)                            # hex origin -> hex centre
FOOT = [[(0, 0)],
        [(0, 0), (32, -16)],
        [(0, 0), (-32, 16), (-32, -16)],
        [(0, 0), (0, -32), (32, -16), (-32, -16)]]
FOOT_MAX, FOOT_REC = 4, 36                   # count + 4 (dx, dy) pairs
PADS = {17: "0100000000ff", 18: "0300000000fffefe00ff", 19: "0700000000fffefefefefefefefe00ff00ff",
        20: "0700000000ff00ff00fffefefefefefe00ff"}   # Release.hss TPadResource tag 7 (resid: bytes)
SPIRAL = {1: (0, -32), 2: (32, -16), 3: (32, 16), 4: (0, 32), 5: (-32, 16), 6: (-32, -16)}
DELTA = bytes.fromhex("e8000000005b81ebffffff7f")


def asm_pic(src, va):
    """keystone with the `call / pop ebx / sub ebx, <VA of the pop>` anchor filled in."""
    src = re.sub(r"call\s+\$D", ".byte 0xe8, 0, 0, 0, 0", src)
    src = re.sub(r"sub\s+ebx,\s*\$D", "sub ebx, 0x7fffffff", src)
    assert "$D" not in src
    b = bytearray(P.asm(src, va))
    k = b.find(DELTA)
    assert k >= 0 and b.find(DELTA, k + 1) < 0, "one delta anchor expected"
    struct.pack_into("<I", b, k + 8, va + k + 5)
    return bytes(b)


def foot_table():
    out = b""
    for ent in FOOT:
        out += struct.pack("<I", len(ent)) + b"".join(struct.pack("<ii", dx, dy) for dx, dy in ent)
        out += bytes(8 * (FOOT_MAX - len(ent)))
    return out


def build_cave(va, foot_va):
    src = f"""
        mov  ecx, dword ptr [esi + 0xc]
        cmp  byte ptr [ecx + 0x64], 0
        je   {X_B:#x}
        test byte ptr [ecx + 0x5c], {PYRE_BIT}
        jz   {R_B:#x}
        push ebx
        push edi
        call $D
        pop  ebx
        sub  ebx, $D
        mov  eax, dword ptr [ebx + {AOWHSSET:#x}]
        mov  eax, dword ptr [eax + {SC_OFF:#x}]
        mov  edx, {SPELL}
        call {GETSPELL:#x}
        test eax, eax
        jz   s_done
        mov  eax, dword ptr [eax + {IMG_OFF:#x}]
        test eax, eax
        jz   s_done
        mov  edx, {SLOT_IDX}
        call {GETSEQ:#x}
        test eax, eax
        jz   s_done
        mov  edi, eax
        mov  ecx, dword ptr [esi + 0xc]
        mov  eax, dword ptr [ecx + 8]
        movzx eax, byte ptr [eax + 0x78]
        dec  eax
        cmp  eax, 3
        jbe  s_size
        xor  eax, eax
    s_size:
        lea  edx, [eax + eax*8]
        lea  edx, [ebx + edx*4 + {foot_va:#x}]
        push edx
        push 0
    s_loop:
        mov  edx, dword ptr [esp + 4]
        mov  eax, dword ptr [esp]
        cmp  eax, dword ptr [edx]
        jae  s_end
        push dword ptr [ebp + 8]
        imul ecx, eax, {PHASE}
        mov  edx, dword ptr [ebx + {AOWHSMAP:#x}]
        add  ecx, dword ptr [edx + {TICK_OFF:#x}]
        push ecx
        mov  edx, dword ptr [esp + 12]
        mov  eax, dword ptr [esp + 8]
        mov  ecx, dword ptr [edx + eax*8 + 8]
        add  ecx, dword ptr [ebp - 8]
        add  ecx, {ANCHOR[1]}
        push ecx
        mov  ecx, dword ptr [edx + eax*8 + 4]
        add  ecx, dword ptr [ebp - 4]
        add  ecx, {ANCHOR[0]}
        push ecx
        mov  eax, edi
        call pdraw
        inc  dword ptr [esp]
        jmp  s_loop
    s_end:
        add  esp, 8
    s_done:
        pop  edi
        pop  ebx
        mov  ecx, dword ptr [esi + 0xc]
        mov  eax, dword ptr [ebp - 8]
        jmp  {R_B:#x}

    pdraw:
        push ebp
        mov  ebp, esp
        push ebx
        push esi
        push edi
        mov  esi, eax
        mov  edi, dword ptr [esi + 0x1c]
        test edi, edi
        jz   p_done
        mov  ecx, dword ptr [edi + 8]
        test ecx, ecx
        jz   p_done
        mov  eax, dword ptr [ebp + 0x10]
        xor  edx, edx
        mov  ebx, {PERIOD}
        div  ebx
        xor  edx, edx
        div  ecx
        mov  eax, dword ptr [edi + 4]
        mov  edi, dword ptr [eax + edx*4]
        mov  edx, edi
        mov  eax, dword ptr [esi + 0x10]
        call {EXIST:#x}
        test al, al
        jz   p_done
        push dword ptr [ebp + 0x14]
        mov  edx, edi
        mov  eax, dword ptr [esi + 0x10]
        call {LIBGET:#x}
        mov  ecx, dword ptr [ebp + 0xc]
        add  ecx, dword ptr [esi + 0x28]
        mov  edx, dword ptr [ebp + 8]
        add  edx, dword ptr [esi + 0x24]
        mov  ebx, dword ptr [eax]
        call dword ptr [ebx + 0x84]
    p_done:
        pop  edi
        pop  esi
        pop  ebx
        pop  ebp
        ret  0x10
    """
    return asm_pic(src, va)


def caves():
    lo = CAVE_SLOT[0]
    n = len(build_cave(lo, lo + 0x300))
    foot_va = lo + ((n + 15) & ~15)
    code = build_cave(lo, foot_va)
    assert len(code) == n
    foot = foot_table()
    assert foot_va + len(foot) <= CAVE_SLOT[1]
    return [("cave_show", lo, code), ("foot", foot_va, foot)]


HOOKS = [(H_B, B_VANILLA, P.jmp_to(H_B, CAVE_SLOT[0], B_LEN)),
         (H_C, b"\x0e", b"\x0f")]
INTERIOR = [(H_B, H_B + B_LEN, SHOW, SHOW_END)]


def checks(d):
    """The engine around the hooks is what this script was written against."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    at = lambda v, n: bytes(d[P.va2off(d, v):P.va2off(d, v) + n])
    u = lambda v: struct.unpack_from("<I", d, P.va2off(d, v))[0]
    van = open(os.path.join(os.path.dirname(GAME), "AoWEPACK.dpl"), "rb").read()
    van_at = lambda v, n: bytes(van[P.va2off(van, v):P.va2off(van, v) + n])
    if van_at(H_B, B_LEN) != B_VANILLA or van_at(MAKEVIS, len(MAKEVIS_VANILLA)) != MAKEVIS_VANILLA:
        sys.exit("ABORT: the root AoWEPACK.dpl is not the vanilla this script knows")
    live_mv = at(MAKEVIS, len(MAKEVIS_VANILLA))
    k = H_C - MAKEVIS
    if live_mv[:k] != MAKEVIS_VANILLA[:k] or live_mv[k + 1:] != MAKEVIS_VANILLA[k + 1:]:
        sys.exit("ABORT: TCity.MakeVisible outside the mask byte is not vanilla")
    if at(SHOW, H_B - SHOW) != van_at(SHOW, H_B - SHOW) or at(R_B, SHOW_END - R_B) != van_at(R_B, SHOW_END - R_B):
        sys.exit("ABORT: TCityOverlayHS.Show outside hook B is not vanilla")
    if u(0x558E9494) != AOWHSMAP or u(0x558E92E8) != AOWHSSET:
        sys.exit("ABORT: the AoWHSMap / AoWHSSet variables moved")
    if at(GETSPELL, 6) != bytes.fromhex("53568bf28bd8"):
        sys.exit("ABORT: TSpellControl.GetSpell is not where expected")
    for thunk, iat in ((GETSEQ, 0x558FC1C8), (LIBGET, 0x558FC1A0), (EXIST, 0x558FC198)):
        if at(thunk, 2) != b"\xff\x25" or u(thunk + 2) != iat:
            sys.exit("ABORT: ILPACK thunk %08X moved" % thunk)
    if at(0x557AA938, 8) != bytes.fromhex("8b40080fb64078c3"):
        sys.exit("ABORT: TCity.GetSize is not [[city+8]+0x78]")
    _n, va, code = caves()[0]
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    ins = list(md.disasm(code, va))
    assert sum(i.size for i in ins) == len(code), "the cave does not disassemble cleanly"
    for i in ins:
        if "0x55" in i.op_str and "[" in i.op_str and "ebx +" not in i.op_str:
            sys.exit("ABORT: %08X absolute reference in a DPL cave: %s %s" % (i.address, i.mnemonic, i.op_str))
        if i.mnemonic == "push" and i.op_str.startswith("0x"):
            sys.exit("ABORT: %08X push imm (imm8 sign trap)" % i.address)
    # the footprint table against Release.hss's pads (tag 7 on the spiral)
    pt = _load(os.path.join(HERE, "build_pad_transparent.py"), "_pt")
    hss = open(os.path.join(GAME, "Release", "Release.hss"), "rb").read()
    rf, base = pt.tbl(hss, 0x37)
    f5, b5 = pt.tbl(hss, base + rf[5])
    kids, kb = pt.tbl(hss, b5 + f5[1])
    seen = {}
    for _cid, off in kids.items():
        p = kb + off
        if struct.unpack_from("<I", hss, p)[0] != pt.PAD_CLASS:
            continue
        f, b1 = pt.tbl(hss, p + 4)
        resid = struct.unpack_from("<I", hss, b1 + f[1])[0]
        n = struct.unpack_from("<I", hss, b1 + f[7])[0]
        raw = hss[b1 + f[7]:b1 + f[7] + 4 + 2 * n]
        seen[resid] = raw.hex()
        hexes = [(0, 0) if i == 0 else SPIRAL[i] for i in range(n) if raw[4 + 2 * i] != 0xFE]
        if sorted(hexes) != sorted(FOOT[len(hexes) - 1]):
            sys.exit("ABORT: pad %d's footprint %r is not FOOT[%d]" % (resid, hexes, len(hexes) - 1))
    if seen != {k: v for k, v in PADS.items()}:
        sys.exit("ABORT: Release.hss's pad footprints changed: %r" % seen)


def dpl_precheck(d):
    """What P.run() would abort on, checked before the ILB and Spells.pfs are written, so an abort
    there can never leave those two applied without the engine half."""
    for va, van, new in HOOKS:
        o = P.va2off(d, va)
        if bytes(d[o:o + len(van)]) not in (van, new):
            sys.exit("ABORT: hook %08X holds foreign bytes (nothing written)" % va)
        if P.relocs_in(d, va, va + len(van)):
            sys.exit("ABORT: a .reloc entry under hook %08X (nothing written)" % va)
    lo, hi = CAVE_SLOT
    if P.relocs_in(d, lo, hi):
        sys.exit("ABORT: a .reloc entry in the slot (nothing written)")
    for ilo, ihi, flo, fhi in INTERIOR:
        if P.rel32_into(d, ilo, ihi) or P.short_into(d, ilo, ihi, flo, fhi):
            sys.exit("ABORT: a jump into hook B's interior (nothing written)")
    zone = bytes(d[P.va2off(d, lo):P.va2off(d, hi)])
    ob = P.va2off(d, H_B)
    if any(zone) and bytes(d[ob:ob + B_LEN]) != HOOKS[0][2]:
        sys.exit("ABORT: slot %08X-%08X is not zero and hook B is not ours (nothing written)" % (lo, hi))


# ------------------------------------------------------------------------------------------- main
def main():
    a = sys.argv[1:]
    if "--extract" in a:
        extract(a[a.index("--extract") + 1])
        return
    apply_, undo = "--apply" in a, "--undo" in a
    print("build_pyre_sparkle -- Pyre of Vitality's city sparkle")
    want_ilb = build_ilb()
    st_ilb = ilb_state(want_ilb)
    print("  %s: %s (%d frames, %d B)" % (os.path.relpath(OUT_ILB, GAME), st_ilb, N_FRAMES, len(want_ilb)))
    d_pfs, out_add, st_pfs = pfs_plan(add=True)
    print("  Spells.pfs record %d slot %d: %s" % (REC, SLOT_IDX, st_pfs))
    d = bytearray(open(P.TARGET, "rb").read())
    checks(d)
    print("  engine checks: vanilla around both hooks, thunks and variables in place, FOOT = the pads")
    dpl_argv = (["--apply"] if apply_ else ["--undo"] if undo else []) + (["--dis"] if "--dis" in a else [])
    if not (apply_ or undo):
        P.run("AoWEPACK.dpl", HOOKS, caves(), CAVE_SLOT, INTERIOR, argv=dpl_argv)
        return
    dpl_precheck(d)
    P.kill_aow()
    if apply_:
        if st_ilb != "current":
            open(OUT_ILB, "wb").write(want_ilb)
            print("  PYRESPRK.ILB WRITTEN")
        if out_add is not None:
            open(E.SPELLS, "wb").write(out_add)
            print("  Spells.pfs WRITTEN (%d -> %d B, CRC repaired)" % (len(d_pfs), len(out_add)))
        P.run("AoWEPACK.dpl", HOOKS, caves(), CAVE_SLOT, INTERIOR, argv=dpl_argv)
    else:
        P.run("AoWEPACK.dpl", HOOKS, caves(), CAVE_SLOT, INTERIOR, argv=dpl_argv)
        d_pfs, out_rm, _st = pfs_plan(add=False)
        if out_rm is not None:
            open(E.SPELLS, "wb").write(out_rm)
            print("  Spells.pfs slot %d REMOVED (%d -> %d B, CRC repaired)" % (SLOT_IDX, len(d_pfs), len(out_rm)))
        if os.path.exists(OUT_ILB):
            os.remove(OUT_ILB)
            print("  PYRESPRK.ILB DELETED")


if __name__ == "__main__":
    main()
