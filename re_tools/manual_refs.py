# -*- coding: utf-8 -*-
r"""manual_refs.py -- reference tables of the Ziggurat manual, read from the game files at every build.

    items                 User/Zig.ail, pictures through Release/ITEMGFX.PFS and Images/Items/*.ILB
    recruitable heroes    User/Ziggurat Heroes.ahl on the Release/HERORES.PFS chassis, faces through
                          Release/FACERES.PFS and Images/Faces/*.ILB
    structures            Release/Release.hss against Release - Vanilla/Release.hss: the rosters of
                          the exploration sites, what guilds and shipyards build, and what each
                          structure of the editor's AoWx page is in Ziggurat

build_ziggurat_manual.py loads this module by path, gives the read_* functions the game folder, the
workshop folder and its warn(), and gives the r_* functions a dict of its own helpers (HELPERS
below).  This module never imports the generator.  Standard library only; Pillow, when present,
draws the pictures.  A reader that cannot read its file calls warn() and returns an empty result,
and the renderer of an empty result returns "".

ITEMS  (Zig.ail: the .pfs container, record class 0x20268, pfs.parse_dir(body, top=True))
    tag 0x08  name                      tag 0x0F  type: 0 Head, 1 Torso, 2 Attack, 3 Defence, 4 Ring,
    tag 0x0B-0x0E  ATK DEF DAM RES                5 Scroll (none exist), 6 Use (works from the pack)
    tag 0x17, 0x18 HP, MV (signed bytes) tag 0x13  value; TItem.GetObtainValue @0x557945B4 returns
    tag 0x03  ability bitset                      max(value, 10)
    tag 0x32 + ability id  that ability's data record: u32 class, then a directory; the level is tag
              0x0A in class 0x22001 and 0x202CE (Leadership), tag 0x0B in 0x202CD (Dispel Magic)
    tag 0x07  picture: a record id of ITEMGFX.PFS, whose tag 6 is the library under Images/ and tag 7
              the entry id in it (absent = 0)
    Not shown: tag 0x0A (0-3, meaning not established) and tag 0x14 (a spell id only a Scroll uses).

HEROES  (Ziggurat Heroes.ahl: directory -> tag 0 -> tag 1 -> one child per hero, u32 class 0x20230
         then a directory)
    tag 0x0A name, 0x0B epithet         tag 0x08  chassis: a record id of HERORES.PFS (absent = 0)
    tag 0x0C race, 0-11 in the order    tag 0x10-0x15  ATK DEF DAM HP MV RES added to the chassis
             of the generator's RACES12           (signed bytes; the chassis keeps them in tags
    tag 0x16 level                                0x0F-0x14, THeroResource.ReadWrite @0x55789FD4)
    tag 0x03 and 0x32 + id  abilities, as on an item
    tag 0x07 face: a record id of FACERES.PFS (tag 5 library under Images/, tag 6 entry id)
    The record holds no spell sphere.  Not shown: tag 0x0F (gender) and tag 0x18 (experience).

STRUCTURES  (Release.hss: the resource list is root directory 0x37 -> tag 5 -> tag 1, one child per
             resource, u32 class then a directory; build_scripts/build_hss_addresource.py)
    tag 1 guid, tag 2 the editor page (21 Surface > Structures, 23 Underground > Structures, 8 the
    AoWx page), tag 3 the slot on that page, tag 6 the record's own name (empty: the class's name)
    tag 0x12  what a guild or shipyard builds (TProductionPlaceResource.ReadWrite @0x557BF4B0)
    tag 0x19  defenders of an exploration site (TExplorationSiteResource.ReadWrite @0x557C21C0)
    tag 0x1E  prisoners of a dungeon (TDungeonResource.ReadWrite @0x557C6290)
    A unit list is u32s: -1, the slot count, then unit ids, with (-1, n) for n empty slots.  Tags
    0x19 and 0x1E are read in rows of 8 (TUnitIndexListCollection, 0x55783450-0x5578361D): a site
    takes one row at random (GetRndCollection @0x557835B4) and draws from the units before the
    row's first empty slot, so a unit listed twice is drawn twice as often.
    Not shown: tag 0x1C, a unit list every structure class carries (TStructureResource.ReadWrite
    @0x55760554) whose use is not established.
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pfs  # noqa: E402

# What the r_* functions expect in their `h` argument.
HELPERS = ("e",          # html escape
           "chip",       # (ability id, name, level or None) -> a read-only ability chip
           "names",      # {ability id: name}
           "stat_th",    # ("ATK") -> the stat's column head
           "gi",         # (icon name, size, class) -> an interface icon, "" when absent
           "head",       # (text key, title, extra html) -> a sub-heading
           "unit_tips",  # the unit ids that have a hover card
           "races",      # race names by race id
           "group")      # {page id: the nav group key of its tiles}

PICTURES = True          # False: no item pictures and no hero faces are embedded

ITEM_TYPES = [(0, "Head"), (1, "Torso"), (2, "Attack"), (3, "Defence"), (4, "Ring"), (5, "Scroll"),
              (6, "Use")]
ITEM_STATS = [("ATK", 0x0B), ("DEF", 0x0C), ("DAM", 0x0D), ("RES", 0x0E), ("HP", 0x17), ("MV", 0x18)]
HERO_STATS = ["ATK", "DEF", "DAM", "HP", "MV", "RES"]
LEVEL_TAG = {0x22001: 0x0A, 0x202CE: 0x0A, 0x202CD: 0x0B}
FF = 0xFFFFFFFF

# Structure classes (classids.txt) and the name the game gives a record that has none of its own
# (the string table of AoWEPACK.dpl).
C_RUIN, C_PYRAMID, C_DUNGEON, C_LAIR, C_CRYPT = 0x2039B, 0x2038F, 0x2032B, 0x2032F, 0x2030B
C_GUILD, C_SHIPYARD = 0x2092F, 0x204BF
CLASS_NAME = {C_RUIN: "Ruin", C_PYRAMID: "Ziggurat", C_DUNGEON: "Dungeon", C_LAIR: "Monster Lair",
              C_CRYPT: "Crypt", C_GUILD: "Builders' Guild", C_SHIPYARD: "Shipyard", 0x2089D: "Arena",
              0x2089F: "Wizard's Tower", 0x20101: "Spring of Life", 0x20105: "Teleporter",
              0x2037F: "Cave", 0x2036F: "Farm"}
SITE_CLASSES = (C_RUIN, C_PYRAMID, C_DUNGEON, C_LAIR, C_CRYPT)
PAGE_SURFACE, PAGE_UNDERGROUND, PAGE_AOWX = 21, 23, 8
LEVEL_NAME = {PAGE_SURFACE: "Surface", PAGE_UNDERGROUND: "Underground"}
# The AoWx page holds AoWx's surface records in slots 0-14 and 25 and its underground records in
# slots 15-24 and 26-33 (PLAN in build_scripts/build_aowx_structures_hss.py).  A slot of 0 is not
# stored.
AOWX_UNDERGROUND_SLOTS = set(range(15, 25)) | set(range(26, 34))


# ------------------------------------------------------------------------------- files
def _find(base, rel):
    """base/rel with every component matched without regard to case, or None"""
    cur = base
    for part in rel.replace("\\", "/").split("/"):
        if not part:
            continue
        nxt = os.path.join(cur, part)
        if not os.path.exists(nxt):
            try:
                hit = [n for n in os.listdir(cur) if n.lower() == part.lower()]
            except OSError:
                return None
            if not hit:
                return None
            nxt = os.path.join(cur, sorted(hit)[0])
        cur = nxt
    return cur


def _read(base, rel):
    path = _find(base, rel)
    if path is None:
        raise FileNotFoundError(rel)
    with open(path, "rb") as fh:
        return fh.read()


def _sbyte(b):
    return struct.unpack("<b", b[:1])[0] if b else 0


def _abilities(f):
    """[(ability id, level or None)] of a record that owns abilities (bitset in tag 3)"""
    out = []
    for aid in pfs.bits(f.get(3, b"")):
        lvl, rec = None, f.get(aid + 0x32)
        if rec and len(rec) > 4:
            tag = LEVEL_TAG.get(struct.unpack_from("<I", rec, 0)[0])
            if tag is not None:
                try:
                    v = pfs.parse_dir(rec, top=True).get(tag)
                except (ValueError, IndexError, struct.error):
                    v = None
                if v:
                    lvl = v[0]
        out.append((aid, lvl))
    return out


def _unit_names(data):
    out = {}
    for rid, body in pfs.parse_index(data):
        try:
            f = pfs.parse_dir(body, top=True)
        except (ValueError, IndexError, struct.error):
            continue
        name = " ".join(x for x in (pfs.pstr(f.get(10, b"")).strip(),
                                    pfs.pstr(f.get(11, b"")).strip()) if x)
        if name:
            out[rid] = name
    return out


# ------------------------------------------------------------------------------- items
def read_items(game, warn):
    """[{id, name, type, stats {ATK..MV}, abil [(id, level)], value, gfx (library, entry) or None}]"""
    try:
        recs = pfs.parse_index(_read(game, "User/Zig.ail"))
    except Exception as exc:                                   # noqa: BLE001
        warn("User/Zig.ail unreadable (%s: %s) - the Items page is empty."
             % (type(exc).__name__, exc))
        return []
    gfx = {}
    try:
        for rid, body in pfs.parse_index(_read(game, "Release/ITEMGFX.PFS")):
            f = pfs.parse_dir(body, top=True)
            if f.get(6):
                gfx[rid] = (pfs.pstr(f[6]), pfs.u32(f.get(7), 0))
    except Exception as exc:                                   # noqa: BLE001
        warn("Release/ITEMGFX.PFS unreadable (%s) - items have no pictures." % type(exc).__name__)
    out, bad = [], 0
    for rid, body in recs:
        try:
            f = pfs.parse_dir(body, top=True)
        except (ValueError, IndexError, struct.error):
            bad += 1
            continue
        name = pfs.pstr(f.get(8, b"")).strip()
        if not name:
            continue
        out.append({"id": rid, "name": name, "type": f[0x0F][0] if f.get(0x0F) else 0,
                    "stats": {s: _sbyte(f.get(t)) for s, t in ITEM_STATS},
                    "abil": _abilities(f), "value": max(pfs.u32(f.get(0x13), 0), 10),
                    "gfx": gfx.get(pfs.u32(f.get(7), None)) if f.get(7) else None})
    if bad or not out:
        warn("User/Zig.ail: %d of %d records unreadable, %d items read - the Items page is "
             "incomplete." % (bad, len(recs), len(out)))
    return out


# ------------------------------------------------------------------------------- heroes
def read_heroes(game, warn):
    """[{id, name, race, level, stats [ATK DEF DAM HP MV RES], abil, face (library, entry) or None}]"""
    try:
        outer = pfs.parse_dir(_read(game, "User/Ziggurat Heroes.ahl"), top=False)
        kids = pfs.parse_dir(pfs.parse_dir(outer[0], top=False)[1], top=False)
    except Exception as exc:                                   # noqa: BLE001
        warn("User/Ziggurat Heroes.ahl unreadable (%s: %s) - the Recruitable Heroes page is empty."
             % (type(exc).__name__, exc))
        return []
    chassis, faces = {}, {}
    try:
        for rid, body in pfs.parse_index(_read(game, "Release/HERORES.PFS")):
            f = pfs.parse_dir(body, top=True)
            chassis[rid] = [f[t][0] if f.get(t) else 0 for t in range(0x0F, 0x15)]
    except Exception as exc:                                   # noqa: BLE001
        warn("Release/HERORES.PFS unreadable (%s) - recruitable heroes are listed without stats."
             % type(exc).__name__)
    try:
        for rid, body in pfs.parse_index(_read(game, "Release/FACERES.PFS")):
            f = pfs.parse_dir(body, top=True)
            if f.get(5):
                faces[rid] = (pfs.pstr(f[5]), pfs.u32(f.get(6), 0))
    except Exception as exc:                                   # noqa: BLE001
        warn("Release/FACERES.PFS unreadable (%s) - recruitable heroes have no faces."
             % type(exc).__name__)
    out, bad = [], 0
    for hid in sorted(kids):
        try:
            f = pfs.parse_dir(kids[hid], top=True)
        except (ValueError, IndexError, struct.error):
            bad += 1
            continue
        name = " ".join(x for x in (pfs.pstr(f.get(0x0A, b"")).strip(),
                                    pfs.pstr(f.get(0x0B, b"")).strip()) if x)
        if not name:
            continue
        base = chassis.get(pfs.u32(f.get(8), 0))
        out.append({"id": hid, "name": name, "race": _sbyte(f.get(0x0C)),
                    "level": f[0x16][0] if f.get(0x16) else None,
                    "stats": None if base is None else
                    [base[i] + _sbyte(f.get(0x10 + i)) for i in range(6)],
                    "abil": _abilities(f),
                    "face": faces.get(pfs.u32(f.get(7), None)) if f.get(7) else None})
    if bad or not out:
        warn("User/Ziggurat Heroes.ahl: %d of %d records unreadable, %d heroes read - the "
             "Recruitable Heroes page is incomplete." % (bad, len(kids), len(out)))
    return out


# ------------------------------------------------------------------------------- structures
def _tbl(d, p):
    b = d[p]
    p += 1
    nwide = 0
    if b & 0x80:
        nwide = struct.unpack_from("<I", d, p)[0]
        p += 4
    f = {}
    for _ in range(b & 0x7F):
        f[d[p]] = d[p + 1]
        p += 2
    for _ in range(nwide):
        t, o = struct.unpack_from("<II", d, p)
        f[t] = o
        p += 8
    return f, p


def _hss_records(d, bad=None):
    """[{cls, guid, page, slot, name, f}] for every resource of a Release.hss; the offset of each
    record that cannot be read is appended to `bad`"""
    rf, base = _tbl(d, 0x37)
    f5, b5 = _tbl(d, base + rf[5])
    kids, kb = _tbl(d, b5 + f5[1])
    order = sorted(kids.values())
    end = base + rf[6]
    out = []
    for i, off in enumerate(order):
        raw = d[kb + off: kb + order[i + 1] if i + 1 < len(order) else end]
        try:
            f = pfs.parse_dir(raw, top=True) if len(raw) >= 5 else None
        except (ValueError, IndexError, struct.error):
            f = None
        if f is None:
            if bad is not None:
                bad.append(off)
            continue
        out.append({"cls": struct.unpack_from("<I", raw, 0)[0], "guid": pfs.u32(f.get(1), None),
                    "page": pfs.u32(f.get(2), None), "slot": pfs.u32(f.get(3), 0),
                    "name": pfs.pstr(f.get(6, b"")).strip(), "f": f})
    return out


def _ulist(b):
    """a unit list -> [unit id or None per slot]; [] when the tag is absent or not a unit list"""
    if not b or len(b) % 4 or len(b) < 8:
        return []
    u = struct.unpack("<%dI" % (len(b) // 4), b)
    if u[0] != FF:
        return []
    out, i = [], 2
    while i < len(u):
        if u[i] == FF:
            if i + 1 >= len(u):
                return []
            out += [None] * u[i + 1]
            i += 2
        else:
            out.append(u[i])
            i += 1
    return out if len(out) == u[1] else []


def _rosters(b):
    """tag 0x19 / 0x1E -> one [(unit id, times listed)] per row of 8, [] for a row that starts empty"""
    slots = _ulist(b)
    rows = []
    for r in range(0, len(slots), 8):
        row = []
        for uid in slots[r:r + 8]:
            if uid is None:
                break
            for k, (u, n) in enumerate(row):
                if u == uid:
                    row[k] = (u, n + 1)
                    break
            else:
                row.append((uid, 1))
        rows.append(row)
    while rows and not rows[-1]:
        rows.pop()
    return rows


def _norm(s):
    return "".join(c for c in s.lower() if c.isalnum())


def read_structures(game, workshop, warn):
    """{"units", "vunits": {unit id: name}, "vanilla": bool,
        "sites": [{id, name, level, group, cls, pools: [(label, rows, vanilla rows or None)]}],
        "prod":  [{name, level, units [id], van [id] or None}],   the standard guilds and shipyards
        "aowx":  [{name, is, units [id]}]}                         the AoWx page's own structures
    {} when Release.hss cannot be read."""
    bad = []
    try:
        live = _hss_records(_read(game, "Release/Release.hss"), bad)
        units = _unit_names(_read(game, "Release/Unitres.pfs"))
    except Exception as exc:                                   # noqa: BLE001
        warn("Release/Release.hss unreadable (%s: %s) - no exploration sites, production or AoWx "
             "structures." % (type(exc).__name__, exc))
        return {}
    if bad or not live:
        warn("Release/Release.hss: %d of %d records unreadable - exploration sites, production "
             "and AoWx structures are incomplete." % (len(bad), len(bad) + len(live)))
    van, vunits = {}, {}
    try:
        vdir = os.path.join(workshop, "Release - Vanilla")
        van = {r["guid"]: r for r in _hss_records(_read(vdir, "Release.hss"))}
        vunits = _unit_names(_read(vdir, "Unitres.pfs"))
    except Exception as exc:                                   # noqa: BLE001
        warn("Release - Vanilla/Release.hss unreadable (%s) - structures have no vanilla comparison."
             % type(exc).__name__)

    def label(r):
        return r["name"] or CLASS_NAME.get(r["cls"], "")

    def vtag(r, tag, fn):
        v = van.get(r["guid"])
        return fn(v["f"].get(tag)) if v is not None else None

    std = {}                       # class -> the name of its standard record
    for r in live:
        if r["page"] in LEVEL_NAME and r["cls"] in CLASS_NAME:
            std.setdefault(r["cls"], label(r))

    sites, prod, aowx, seen, std_sites, std_prod = [], [], [], {}, set(), set()
    live = ([r for r in live if r["page"] in LEVEL_NAME]
            + [r for r in live if r["page"] == PAGE_AOWX])
    for r in live:
        if not label(r):
            continue
        own = r["page"] == PAGE_AOWX
        level = (LEVEL_NAME[r["page"]] if not own else
                 "Underground" if r["slot"] in AOWX_UNDERGROUND_SLOTS else "Surface")
        if r["cls"] in SITE_CLASSES:
            pools = [(lab, _rosters(r["f"].get(tag)), vtag(r, tag, _rosters))
                     for tag, lab in ((0x19, "Defenders"), (0x1E, "Prisoners"))
                     if r["cls"] == C_DUNGEON or tag == 0x19]
            key = (_norm(label(r)), tuple(tuple(map(tuple, rows)) for _l, rows, _v in pools))
            if not any(rows for _lab, rows, _v in pools):
                pass
            elif not own:
                std_sites.add(key)
                sites.append({"id": len(sites), "name": label(r), "level": level,
                              "group": level.lower(), "cls": "", "pools": pools})
            elif key in seen:                            # one roster set under two AoWx records
                if sites[seen[key]]["level"] != level:
                    sites[seen[key]]["level"] = None
            elif key not in std_sites:                   # not a copy of a standard site
                seen[key] = len(sites)
                sites.append({"id": len(sites), "name": label(r), "level": level, "group": "aowx",
                              "cls": std.get(r["cls"], ""), "pools": pools})
        lst = ([u for u in _ulist(r["f"].get(0x12)) if u is not None]
               if r["cls"] in (C_GUILD, C_SHIPYARD) else [])
        if lst and not own:
            std_prod.add((r["cls"], tuple(lst)))
            vl = vtag(r, 0x12, _ulist)
            prod.append({"name": label(r), "level": level, "units": lst,
                         "van": None if vl is None else [u for u in vl if u is not None]})
        # an AoWx-page record is listed when it has a name of its own, or builds what no
        # standard record of its class builds
        if own and r["cls"] in std and (
                (r["name"] and _norm(r["name"]) != _norm(std[r["cls"]]))
                or (lst and (r["cls"], tuple(lst)) not in std_prod)):
            key = ("aowx", _norm(label(r)), r["cls"], tuple(lst))
            if key not in seen:
                seen[key] = 1
                aowx.append({"name": label(r), "is": std[r["cls"]], "units": lst})
    # an AoWx name that stands for one roster set needs no level in front of it
    names = {}
    for x in sites:
        if x["group"] == "aowx":
            names.setdefault(_norm(x["name"]), []).append(x)
    for same in names.values():
        if len(same) == 1:
            same[0]["level"] = None
    return {"units": units, "vunits": vunits, "vanilla": bool(van), "sites": sites, "prod": prod,
            "aowx": aowx}


# ------------------------------------------------------------------------------- pictures
def _ilb_image(Image, d, entries, base, iid):
    """one library entry -> an RGBA image of its whole canvas, or None"""
    hit = [(t, s) for t, s in entries if t["id"] == iid]
    if not hit:
        return None
    top, subs = hit[0]
    img = Image.new("RGBA", (top["totw"] or top["w"], top["toth"] or top["h"]), (0, 0, 0, 0))
    for r in [top] + list(subs):
        if r.get("off") is None or not r.get("size"):
            continue
        raw = d[base + r["off"]: base + r["off"] + r["size"]]
        if r["typ"] == 16 and r["size"] == r["w"] * r["h"] * 2:
            img.paste(Image.frombytes("RGB", (r["w"], r["h"]), raw, "raw", "BGR;16"), (0, 0))
            continue
        if "clip" not in r:
            continue
        cw, ch, cx, cy = r["clip"]
        key = r["transparent"] & 0xFFFF
        if r["typ"] == 22 and cw * ch * 2 == r["size"]:
            buf = raw
        elif r["typ"] in (17, 18):
            # one record per row: u32 length, then u16s; the key colour is followed by a u16 count
            # of transparent BYTES, any other value is one pixel (ilb_sprite16.py)
            keyb, out, p = struct.pack("<H", key), bytearray(), 0
            for _ in range(ch):
                reclen = struct.unpack_from("<I", raw, p)[0]
                n = (reclen - 4) // 2
                vals = struct.unpack_from("<%dH" % n, raw, p + 4)
                i, row = 0, bytearray()
                while i < n and len(row) < cw * 2:
                    if vals[i] == key:
                        row += keyb * (vals[i + 1] // 2)
                        i += 2
                    else:
                        try:
                            j = vals.index(key, i)
                        except ValueError:
                            j = n
                        row += raw[p + 4 + 2 * i: p + 4 + 2 * j]
                        i = j
                out += (row + keyb * cw)[:cw * 2]
                p = (p + reclen + 3) & ~3
            buf = bytes(out)
        else:
            continue
        rgb = Image.frombytes("RGB", (cw, ch), buf, "raw", "BGR;16")
        # opaque where either byte of a pixel differs from the key colour's (PIL.Image alone: the
        # manual's frozen exe bundles no other PIL module)
        lo = Image.frombytes("L", (cw, ch), buf[0::2]).point(lambda v, k=key & 0xFF: 255 * (v != k))
        hi = Image.frombytes("L", (cw, ch), buf[1::2]).point(lambda v, k=key >> 8: 255 * (v != k))
        img.paste(rgb, (cx, cy), Image.composite(lo, hi, lo))
    return img


def _libraries(game, wanted, warn, what):
    """{library path as the records spell it: (bytes, entries, base)} for the paths in `wanted`"""
    import spell_icons
    libs = {}
    for lib in sorted(set(wanted)):
        try:
            d = _read(os.path.join(game, "Images"), lib)
            entries, base = spell_icons.walk(d)
            libs[lib] = (d, entries, base)
        except Exception as exc:                               # noqa: BLE001
            warn("Images/%s unreadable (%s) - %s drawn from it are missing."
                 % (lib.replace("\\", "/"), type(exc).__name__, what))
    return libs


ITEM_CELL, ITEM_SHOWN, ITEM_COLS = 42, 32, 24


def item_pictures(items, game, warn):
    """(css, {item id: css class}): every distinct item picture once, in one sprite sheet"""
    want = [it["gfx"] for it in items if it.get("gfx")]
    if not PICTURES or not want:
        return "", {}
    try:
        from PIL import Image
        import base64
        import io
    except Exception as exc:                                   # noqa: BLE001
        warn("item pictures unavailable (%s)" % exc)
        return "", {}
    libs = _libraries(game, [g[0] for g in want], warn, "item pictures")
    cells, order = {}, []
    for g in want:
        if g in cells or g[0] not in libs:
            continue
        try:
            img = _ilb_image(Image, *libs[g[0]], g[1])
        except Exception:                                      # noqa: BLE001
            img = None
        box = img.getbbox() if img is not None else None
        if not box:
            cells[g] = None
            continue
        img = img.crop(box)
        if max(img.size) > ITEM_CELL:
            img.thumbnail((ITEM_CELL, ITEM_CELL), Image.LANCZOS)
        cells[g] = len(order)
        order.append(img)
    if not order:
        return "", {}
    cols = min(ITEM_COLS, len(order))
    sheet = Image.new("RGBA", (cols * ITEM_CELL, ((len(order) + cols - 1) // cols) * ITEM_CELL),
                      (0, 0, 0, 0))
    for n, img in enumerate(order):
        sheet.paste(img, ((n % cols) * ITEM_CELL + (ITEM_CELL - img.width) // 2,
                          (n // cols) * ITEM_CELL + (ITEM_CELL - img.height) // 2))
    buf = io.BytesIO()
    sheet.save(buf, "WEBP", quality=72, alpha_quality=82, method=4)
    css = [".ip{display:inline-block;width:%dpx;height:%dpx;vertical-align:middle;"
           "margin:-4px 8px -4px 0;background:url(data:image/webp;base64,%s) no-repeat;"
           "background-size:%dpx auto;background-position:calc(var(--x)*-%dpx) calc(var(--y)*-%dpx)}"
           % (ITEM_SHOWN, ITEM_SHOWN, base64.b64encode(buf.getvalue()).decode(),
              cols * ITEM_SHOWN, ITEM_SHOWN, ITEM_SHOWN),
           ".ip.lg{width:%dpx;height:%dpx;margin:0;background-size:auto;"
           "background-position:calc(var(--x)*-%dpx) calc(var(--y)*-%dpx)}"
           % (ITEM_CELL, ITEM_CELL, ITEM_CELL, ITEM_CELL),
           # the picture is pinned to the left of its name cell, so a long name wraps beside it
           "table.items tbody .ml{padding-left:52px;height:35px}",
           "table.items tbody .ml .ip{position:absolute;left:10px;top:50%;margin:-16px 0 0}"]
    css += [".ip%d{--x:%d;--y:%d}" % (n, n % cols, n // cols) for n in range(len(order))]
    classes = {it["id"]: "ip%d" % cells[it["gfx"]] for it in items
               if it.get("gfx") and cells.get(it["gfx"]) is not None}
    return "\n".join(css), classes


FACE_SHOWN, FACE_COLS = (26, 32), 10


def hero_faces(heroes, game, warn):
    """(css, {hero id: css class}): every distinct face once, in one sprite sheet at twice the size
    shown (the size of the unit portraits' .pf frame)"""
    want = [h["face"] for h in heroes if h.get("face")]
    if not PICTURES or not want:
        return "", {}
    try:
        from PIL import Image
        import base64
        import io
    except Exception as exc:                                   # noqa: BLE001
        warn("hero faces unavailable (%s)" % exc)
        return "", {}
    libs = _libraries(game, [g[0] for g in want], warn, "hero faces")
    w, h2 = FACE_SHOWN[0] * 2, FACE_SHOWN[1] * 2
    cells, order = {}, []
    for g in want:
        if g in cells or g[0] not in libs:
            continue
        try:
            img = _ilb_image(Image, *libs[g[0]], g[1])
        except Exception:                                      # noqa: BLE001
            img = None
        if img is None or not img.getbbox():
            cells[g] = None
            continue
        cells[g] = len(order)
        order.append(img.convert("RGB").resize((w, h2), Image.LANCZOS))
    if not order:
        return "", {}
    cols = min(FACE_COLS, len(order))
    sheet = Image.new("RGB", (cols * w, ((len(order) + cols - 1) // cols) * h2))
    for n, img in enumerate(order):
        sheet.paste(img, ((n % cols) * w, (n // cols) * h2))
    buf = io.BytesIO()
    sheet.save(buf, "WEBP", quality=78, method=4)
    css = [".pf.hf{background:url(data:image/webp;base64,%s) no-repeat;background-size:%dpx auto;"
           "background-position:calc(var(--x)*-%dpx) calc(var(--y)*-%dpx)}"
           % (base64.b64encode(buf.getvalue()).decode(), cols * FACE_SHOWN[0], FACE_SHOWN[0],
              FACE_SHOWN[1]),
           "table.herolist tbody .ml{padding-left:47px;height:38px}",
           "table.herolist tbody .ml .pf{position:absolute;left:10px;top:50%;margin:-17px 0 0}"]
    css += [".hf%d{--x:%d;--y:%d}" % (n, n % cols, n // cols) for n in range(len(order))]
    return "\n".join(css), {h["id"]: "hf hf%d" % cells[h["face"]] for h in heroes
                            if h.get("face") and cells.get(h["face"]) is not None}


# ------------------------------------------------------------------------------- rendering
# Layout of the pages' own tables, for the page's style sheet (the picture sheets come from
# item_pictures and hero_faces): names on one line where the table fits the window, and on a
# narrow window, where the hero table scrolls sideways anyway, room for its ability chips.
CSS = ("@media (min-width:700px){table.items tbody .ml,table.herolist tbody .ml{white-space:nowrap}}\n"
       "@media (max-width:699px){table.herolist td.wide{min-width:420px}}")
NIL = '<td class="nil">&ndash;</td>'


def _chips(abil, h):
    named = sorted(((h["names"][aid], aid, lvl) for aid, lvl in abil if aid in h["names"]),
                   key=lambda t: t[0].lower())
    if not named:
        return '<td class="wide nil">&ndash;</td>'
    return ('<td class="wide"><div class="abchips">%s</div></td>'
            % "".join(h["chip"](aid, name, lvl) for name, aid, lvl in named))


def _plural(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def r_items(items, pics, h):
    """The Items page: one table per slot, each slot a sub-page (#items/<slot>)."""
    if not items:
        return ""
    e = h["e"]
    groups = [(lab, sorted((it for it in items if it["type"] == t), key=lambda it: it["name"].lower()))
              for t, lab in ITEM_TYPES]
    groups = [(lab, its) for lab, its in groups if its]
    head = ('<th class="ml">Item</th>' + "".join(h["stat_th"](s) for s, _t in ITEM_STATS)
            + '<th>Abilities</th><th>%sValue</th>' % h["gi"]("s-gold", 16, "mic"))
    tiles, out = [], []
    for lab, its in groups:
        sub = lab.lower()
        pic = next((pics[it["id"]] for it in its if it["id"] in pics), None)
        tiles.append('<a class="tile sm tg-%s" href="#items/%s"><div class="ic">%s</div>'
                     '<h3 class="serif">%s</h3><p class="tc">%s</p></a>'
                     % (h["group"].get("items", ""), sub,
                        '<span class="ip lg %s"></span>' % pic if pic else "", e(lab),
                        _plural(len(its), "item", "items")))
        rows = []
        for it in its:
            pic = pics.get(it["id"])
            stats = "".join('<td>%+d</td>' % it["stats"][s] if it["stats"][s] else NIL
                            for s, _t in ITEM_STATS)
            rows.append('<tr id="it%d"><td class="ml">%s%s</td>%s%s<td>%d</td></tr>'
                        % (it["id"], '<span class="ip %s"></span>' % pic if pic else "",
                           e(it["name"]), stats, _chips(it["abil"], h), it["value"]))
        out.append('<div class="refgrp" data-sub="%s" data-name="%s"><h3 class="sub">%s '
                   '<span class="st">(%s)</span></h3><div class="tw"><table class="items">'
                   '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div></div>'
                   % (sub, e(lab), e(lab), _plural(len(its), "item", "items"), head,
                      "".join(rows)))
    return '<div class="tiles subtiles" data-back="All slots">%s</div>%s' % ("".join(tiles),
                                                                              "".join(out))


def r_heroes(heroes, faces, h):
    """The Recruitable Heroes page: one table, by level and name."""
    if not heroes:
        return ""
    e, races = h["e"], h["races"]
    rows = []
    for x in sorted(heroes, key=lambda x: (x["level"] or 0, x["name"].lower())):
        face = faces.get(x["id"])
        stats = ("".join("<td>%d</td>" % v for v in x["stats"]) if x["stats"]
                 else NIL * len(HERO_STATS))
        race = races[x["race"]] if 0 <= x["race"] < len(races) else ""
        rows.append('<tr id="hr%d"><td class="lvl">%s</td><td class="ml">%s%s</td>%s%s%s</tr>'
                    % (x["id"], "" if x["level"] is None else x["level"],
                       '<span class="pf %s"></span>' % face if face else "", e(x["name"]),
                       "<td>%s</td>" % e(race) if race else NIL, stats, _chips(x["abil"], h)))
    return ('<div class="tw"><table class="herolist">'
            '<thead><tr><th>Level</th><th class="ml">Hero</th><th>Race</th>%s<th>Abilities</th></tr>'
            '</thead><tbody>%s</tbody></table></div>'
            % ("".join(h["stat_th"](s) for s in HERO_STATS), "".join(rows)))


def _unit_list(pairs, names, tips, e):
    """(html, plain text) of [(unit id, times listed)]; a unit with no name is left out"""
    html, text = [], []
    for uid, n in pairs:
        name = names.get(uid)
        if not name:
            continue
        times = " \u00d7%d" % n if n > 1 else ""
        text.append(name + times)
        html.append(('<span class="unhov" data-u="%d">%s</span>' % (uid, e(name))
                     if tips is not None and str(uid) in tips else e(name)) + times)
    return ", ".join(html), ", ".join(text)


def _cmp_cell(zhtml, ztext, vtext, e, compare):
    """a cell holding the Ziggurat reading and, where it differs, the vanilla one: the page's
    .zv / .vv pair, with data-was marking the row as one the Ziggurat / Vanilla switch flips"""
    if not compare or ztext == vtext:
        return '<td class="wide">%s</td>' % (zhtml or "&ndash;")
    return ('<td class="wide chg" data-was="1"><span class="zv">%s</span><span class="vv">%s</span>'
            '</td>' % (zhtml or "&ndash;", e(vtext) if vtext else "&ndash;"))


SITE_GROUPS = [("surface", "Surface"), ("underground", "Underground"),
               ("aowx", "Age of Wonders X structures")]


def r_sites(st, h):
    """The Exploration Sites page: per site, the rosters its defenders (and a dungeon's prisoners)
    are drawn from."""
    if not st or not st.get("sites"):
        return ""
    e, tips = h["e"], h["unit_tips"]
    out = []
    for grp, title in SITE_GROUPS:
        sites = [s for s in st["sites"] if s["group"] == grp]
        if grp == "aowx":
            sites.sort(key=lambda s: (s["name"].lower(), s["level"] or ""))
        if not sites:
            continue
        out.append('<h2 class="sect">%s</h2>' % e(title))
        for s in sites:
            name = ("%s %s" % (s["level"], s["name"])) if s["level"] else s["name"]
            counts = [(lab, sum(1 for row in rows if row)) for lab, rows, _v in s["pools"]]
            kind = [s["cls"]] if grp == "aowx" and s["cls"] else []
            kind += ([_plural(counts[0][1], "roster", "rosters")] if len(counts) == 1 else
                     ["%d %s %s" % (n, lab.lower()[:-1], "roster" if n == 1 else "rosters")
                      for lab, n in counts])
            tables = []
            for lab, rows, vrows in s["pools"]:
                compare = vrows is not None
                body = []
                for i in range(max(len(rows), len(vrows or ()))):
                    zh, zt = _unit_list(rows[i] if i < len(rows) else (), st["units"], tips, e)
                    _vh, vt = _unit_list(vrows[i] if compare and i < len(vrows) else (),
                                         st["vunits"], None, e)
                    if zt or vt:
                        # a roster only vanilla has: class "vrow", for the style sheet to hide in
                        # the Ziggurat reading
                        body.append('<tr%s><td class="lvl">%d</td>%s</tr>'
                                    % ("" if zt else ' class="vrow"', i + 1,
                                       _cmp_cell(zh, zt, vt, e, compare)))
                if body:
                    tables.append('<div class="tw"><table class="rosters"><thead><tr>'
                                  '<th>Roster</th><th class="ml">%s</th></tr></thead><tbody>%s'
                                  '</tbody></table></div>' % (lab, "".join(body)))
            out.append('<div class="site" id="ex%d"><h3 class="sub">%s <span class="st">(%s)</span>'
                       '</h3>%s</div>'
                       % (s["id"], e(name), e(", ".join(kind)), "".join(tables)))
    return "".join(out)


def r_production(st, h):
    """Cities & Economy: what each guild and shipyard builds."""
    if not st or not st.get("prod"):
        return ""
    e, tips = h["e"], h["unit_tips"]
    rows = []
    for p in sorted(st["prod"], key=lambda p: (p["name"].lower(), p["level"])):
        zh, zt = _unit_list([(u, 1) for u in p["units"]], st["units"], tips, e)
        _vh, vt = _unit_list([(u, 1) for u in p["van"] or ()], st["vunits"], None, e)
        rows.append('<tr><td class="ml">%s</td><td>%s</td>%s</tr>'
                    % (e(p["name"]), e(p["level"]),
                       _cmp_cell(zh, zt, vt, e, p["van"] is not None)))
    return (h["head"]("STRUCT.production", "Unit production")
            + '<div class="tw"><table class="production"><thead><tr><th class="ml">Structure</th>'
              '<th>Level</th><th>Builds</th></tr></thead><tbody>%s</tbody></table></div>'
            % "".join(rows))


def r_aowx(st, h):
    """Cities & Economy: the structures of the editor's AoWx page and what each is in Ziggurat."""
    if not st or not st.get("aowx"):
        return ""
    e, tips = h["e"], h["unit_tips"]
    builds = any(a["units"] for a in st["aowx"])
    rows = []
    for a in sorted(st["aowx"], key=lambda a: (a["name"].lower(), a["is"].lower())):
        cell = ""
        if builds:
            zh, _zt = _unit_list([(u, 1) for u in a["units"]], st["units"], tips, e)
            cell = '<td class="wide">%s</td>' % zh if zh else '<td class="wide nil">&ndash;</td>'
        rows.append('<tr><td class="ml">%s</td><td>%s</td>%s</tr>' % (e(a["name"]), e(a["is"]), cell))
    return (h["head"]("STRUCT.aowx", "Age of Wonders X structures in Ziggurat")
            + '<div class="tw"><table class="aowx">'
              '<thead><tr><th class="ml">Age of Wonders X structure</th><th>In Ziggurat</th>%s'
              '</tr></thead>'
              '<tbody>%s</tbody></table></div>'
            % ("<th>Builds</th>" if builds else "", "".join(rows)))
