#!/usr/bin/env python
r"""
build_razemaps_tc.py -- a manual raze battle at a city or a tower starts both armies inside the
walls, on opposite sides of town, and every gate is open to both sides.  AoWTCPCK.dpl plus ten new
tactical maps in Ziggurat\TCMaps.  Companion to build_razebattle_tower.py (AoWEPACK.dpl), whose
cave_towerraze makes every raze, rebellion and loot battle combat kind 1 (combat[+0x40]).
Owner's design, 2026-11-04: the walls stand, both sides start inside and pass the gates freely,
which is what the wall-less auto-combat battle stands for.

THE BUG IT REPLACES (player report 2026-11-04)
    In a manual raze the razer (side 0) started inside the walls and the militia (side 1) outside.
    TCityWallDoor.CanMoveOn (0x406620) lets a mover through a standing gate only with ability 1 or
    0x42 or when TCombatObject.GetSide == 1, so the razer was shut in and the battle could not be
    won.  The Stage-5 behind-wall clear ([party+0x18] = 0) makes only AUTO-combat wall-less: the
    manual map loads TCMaps\<footprint>c000.hsm (TCity, class 0x20108, built at 0x4249F5) or
    TCMaps\TFort000.hsm (TTower, 0x2043E, 0x424B9C), whose TCityWall / TCityWallDoor objects
    TCityWall.Activate (0x405538) keeps whenever the world map has a walled city or any tower on
    the battle's centre hex.  Rebellion and loot are fast-only and never reach the manual map.

START POSITIONS (TRndTacHsm.SetupUnit 0x426D1C)
    Each unit starts on its party's marker (TUnitPositionHS, class 0x220103: tag 0x19 party, 0x1A
    slot, 0x1B facing; a zero field is omitted), or on the nearest free hex.  Party 0 is the
    battle's centre hex, 1..6 its neighbours N, NE, SE, S, SW, NW.  The razer is party 0;
    cave_towerraze enters the militia as party 1 (Stage 13's other slots are rebellion-only).  In a
    kind-1 battle [TRndTacHsm+8] is 0, so the garrison table DefPosX/Y is never used and the facing
    is the marker's own (0x426FD7 -> 0x426FE0), direction 1..6 as the parties.

THE MAPS (generated here from the vanilla templates, never hand-edited)
    0126r000 012xr000 023xr000 02xxr000 0345r000 034xr000 056xr000 05xxr000 0xxxr000 TFortr00
    Each is its vanilla template with only the 56 markers moved:
      inside   = reached from the centre without crossing a wall, gate or the border, or cut off
                 from the border by walls and gates (the tower's courtyard ring), as
                 build_tactical_los.py defines it;
      free     = inside, minus walls, border, hexes carrying the record field 4, and the hex of
                 a house, main structure, townhall, Tree / Dead Tree / Pine Tree / Willow Tree /
                 Rock (comb_res.pfs names), combat obstacle or single combat hex; the largest
                 connected piece.  A building is solid on its own hex and usually only there
                 (11-engine-internals.md: 44 of 56 houses); a marker on another solid part is
                 harmless, as SetupUnit spirals to the nearest free hex;
      sides    = for each of 12 headings, the free hexes furthest along it and against it (each
                 with at least 4 free neighbours) seed two 8-hex clusters grown by walk distance;
                 the heading whose seeds are furthest apart on foot wins;
      markers  = party 0 on one cluster, parties 1..6 sharing the other (only party 1 is used);
                 slot 0 nearest the enemy (vanilla's formations put slot 0 in front); each side
                 faces the other.
    Everything else in every hex record is byte-identical (checked), and the record codec
    reproduces all 59 vanilla maps byte for byte before anything is written.

THE HOOKS (zone 0x44B200..0x44B3FF, PIC; is_raze reads [[AoWE.AoWHSMap]+0x120]+0x40 == 1 through
the import cell 0x46E8D4, so only kind-1 battles change; an exploration site, the only other kind-1
battle, never stands on a city or tower, so its walls are always freed and it has no gates)
    0x424AA8  call LStrCat ("C000")    -> cave_cname: "r000" in a raze, so 0126c000 -> 0126r000
    0x424BA4  call LStrCat ("TFort000") -> cave_tname: "TFortr00" in a raze
              (the string operands at 0x424AA4 / 0x424BA0 carry .reloc entries and are not touched)
    0x406726  TCityWallDoor.CanMoveOn's  call GetSide -> cave_side: 1 in a raze
    0x4067F0  TCityWallDoor.CanMoveOver's call GetSide -> cave_side: 1 in a raze
    0x406985  TCityWallDoor.Show, 9 B -> cave_show: a standing gate in a raze is drawn as the
              defenders see theirs (not drawn: open), a broken one as before.  This replaces the
              third side test (0x406977, a side-1 unit in the gate) and the seated-player test.
    No RNG (rng_audit --owners).  build_combatlog_siege.py and build_tremors_walls.py hook other
    TCityWall code; build_flight_fall.py's 0x426FD7 is untouched.

COUPLINGS
    - build_razebattle_tower.py's combat[+0x40] = 1 is the switch.
    - re_tools/mod_manifest.py ships the ten maps (SHIP_ALSO): its IGNORE_GLOBS drop added *.hsm,
      and the hooked module looks for these files in every manual raze of a city or tower.
    - build_tactical_los.py's fogon tells a raze from a site the same way (kind 1 on a TCity
      0x20108 or TTower 0x2043E hex) and gives a raze world-battle vision (2026-11-25); a new
      raze template class must be added there too.
    - build_razebattle_nowalls_tc.py (the wall-less version, reverted the same day) can be applied
      on top; it would remove the walls again.

    python build_scripts/build_razemaps_tc.py            dry run: maps + hooks state
    python build_scripts/build_razemaps_tc.py --show     also draw each map's inside and markers
    python build_scripts/build_razemaps_tc.py --emulate  run the caves under unicorn
    python build_scripts/build_razemaps_tc.py --apply    write the maps, then the hooks
    python build_scripts/build_razemaps_tc.py --undo     restore the hooks, then delete the maps
    python build_scripts/build_razemaps_tc.py --dis
"""
import math, os, struct, sys, zlib
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run

P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
TCMAPS = os.path.join(P.GAME, "TCMaps")
VANILLA_TCMAPS = os.path.join(os.path.dirname(P.GAME), "TCMaps")
COMB_RES = os.path.join(P.GAME, "Release", "comb_res.pfs")
sys.path.insert(0, os.path.join(P.GAME, "Zig Modding Tools"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re_tools"))
import zig_hsm as Z

TITLE = "build_razemaps_tc"

# ---------------------------------------------------------------- maps
CITY_MAPS = ("0126c000.HSM", "012xc000.hsm", "023xc000.HSM", "02xxc000.hsm", "0345c000.hsm",
             "034xc000.hsm", "056xc000.hsm", "05xxc000.hsm", "0xxxc000.hsm")
TOWER_MAP = "TFort000.hsm"
CITY_SUFFIX, TOWER_NAME = "r000", "TFortr00"


def variant_name(src):
    return TOWER_NAME + ".hsm" if src == TOWER_MAP else src[:4].lower() + CITY_SUFFIX + ".hsm"


MARK, WALL, DOOR, BORDER = 0x220103, 0x220504, 0x220506, 0x20557
HOUSE, MAINSTRUCT, TOWNHALL, TERRAIN, OBSTACLE, SINGLEHEX = (0x220512, 0x22051C, 0x220510, 0x220166,
                                                             0x22052A, 0x22051E)
BUILDINGS = (HOUSE, MAINSTRUCT, TOWNHALL)        # blocked on their own hex (part 0)
RC_TERR = 0x220167                               # comb_res.pfs class of TCombatTerrain resources
BLOCK_TERR = ("Tree", "Dead Tree", "Pine Tree", "Willow Tree", "Rock")
SLOTS, PARTIES, CLUSTER = 8, 7, 8
HEADINGS = 12
DE = [(1, 0), (0, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
DO = [(1, 1), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, 0)]
DIRS = {1: (0.0, -1.0), 2: (0.8660254, -0.5), 3: (0.8660254, 0.5),
        4: (0.0, 1.0), 5: (-0.8660254, 0.5), 6: (-0.8660254, -0.5)}


def nbrs(h):
    return [(h[0] + dx, h[1] + dy) for dx, dy in (DO if h[0] & 1 else DE)]


def px(h):
    return h[0] * 0.8660254, h[1] + 0.5 * (h[0] & 1)


def split_rec(rec):
    n = rec[0]
    if n & 0x80:
        sys.exit("ABORT: a wide record directory (none expected in the tactical maps)")
    hdr = [(rec[1 + 2 * i], rec[2 + 2 * i]) for i in range(n)]
    p0 = 1 + 2 * n
    offs = [o for _t, o in hdr]
    if offs != sorted(offs):
        sys.exit("ABORT: a record directory out of offset order")
    ends = offs[1:] + [len(rec) - p0]
    return [(t, bytes(rec[p0 + o:p0 + e])) for (t, o), e in zip(hdr, ends)]


def join_rec(ents):
    if len(ents) >= 0x80:
        sys.exit("ABORT: a record with %d entries" % len(ents))
    out, o = bytearray([len(ents)]), 0
    for t, b in ents:
        if t > 0xFF or o > 0xFF:
            sys.exit("ABORT: a record entry out of the small-directory range")
        out += bytes([t, o])
        o += len(b)
    return bytes(out) + b"".join(b for _t, b in ents)


def cls_of(t, b):
    return struct.unpack_from("<I", b, 0)[0] if t >= 0x32 and len(b) >= 4 else None


def guid_of(b):
    try:
        f, base = Z.tbl(b, 4)
        return struct.unpack_from("<I", b, base + f[1])[0] if 1 in f else None
    except (IndexError, struct.error):
        return None


def marker_blob(party, slot, face):
    f = [(t, v) for t, v in ((0x19, party), (0x1A, slot), (0x1B, face)) if v]
    return (struct.pack("<I", MARK) + bytes([len(f)])
            + b"".join(bytes([t, i]) for i, (t, _v) in enumerate(f)) + bytes(v for _t, v in f))


def marker_fields(b):
    f, base = Z.tbl(b, 4)
    return tuple(b[base + f[t]] if t in f else 0 for t in (0x19, 0x1A, 0x1B))


def blocking_terrain_guids():
    import pfs
    got = set()
    for _rid, body in pfs.parse_index(open(COMB_RES, "rb").read()):
        if len(body) < 4 or struct.unpack_from("<I", body, 0)[0] != RC_TERR:
            continue
        f = pfs.parse_dir(body, top=True)
        v = f.get(6, b"")
        name = v[1:].decode("latin-1").strip() if v and v[0] == len(v) - 1 else ""
        if 1 in f and name in BLOCK_TERR:
            got.add(struct.unpack_from("<I", f[1], 0)[0])
    if not got:
        sys.exit("ABORT: comb_res.pfs names none of %s" % (BLOCK_TERR,))
    return got


def load(path):
    m = Z.Map(path)
    recs = list(m.records(0))
    if len(recs) != m.W * m.H:
        sys.exit("ABORT: %s level 0 holds %d records" % (path, len(recs)))
    return m, recs


def map_from_blob(blob):
    m = Z.Map.__new__(Z.Map)
    m.path, m.magic, m.inner = "<blob>", blob[:5], bytearray(zlib.decompress(blob[5:]))
    m._locate()
    return m


def bfs(F, seeds):
    """walk distance over F from the seeds, in deterministic order"""
    dist, order, q = {}, [], list(seeds)
    for s in seeds:
        dist[s] = 0
    i = 0
    while i < len(q):
        h = q[i]
        i += 1
        order.append(h)
        for n in nbrs(h):
            if n in F and n not in dist:
                dist[n] = dist[h] + 1
                q.append(n)
    return dist, order


def facing(src, dst):
    a, b = px(src), px(dst)
    v = (b[0] - a[0], b[1] - a[1])
    return max(DIRS, key=lambda d: DIRS[d][0] * v[0] + DIRS[d][1] * v[1])


def centroid(hs):
    return (round(sum(h[0] for h in hs) / len(hs)), round(sum(h[1] for h in hs) / len(hs)))


def plan(name, recs, W, H, tree_guids):
    ents = [split_rec(r) for r in recs]
    allh = {(x, y) for x in range(W) for y in range(H)}
    at = lambda h: ents[h[1] * W + h[0]]
    wall, border, blocked = set(), set(), set()
    for h in allh:
        for t, b in at(h):
            c = cls_of(t, b)
            if t == 4:
                blocked.add(h)
            if c in (WALL, DOOR):
                wall.add(h)
            elif c == BORDER:
                border.add(h)
            elif c in BUILDINGS + (OBSTACLE, SINGLEHEX) or (c == TERRAIN and guid_of(b) in tree_guids):
                blocked.add(h)
    if not wall:
        sys.exit("ABORT: %s has no walls" % name)
    centre = (W // 2, H // 2)

    def flood(seeds, stop):
        seen, st = set(), list(seeds)
        while st:
            h = st.pop()
            if h in seen or h in stop or h not in allh:
                continue
            seen.add(h)
            st += nbrs(h)
        return seen
    cen = flood([centre], wall | border)
    out = flood(list(border - wall), wall)
    inside = (cen | (allh - out)) - wall - border
    free = inside - blocked
    pieces, left = [], set(free)
    while left:
        s = min(left)
        _d, order = bfs(left, [s])
        pieces.append(set(order))
        left -= set(order)
    F = max(pieces, key=len)
    if len(F) < 2 * CLUSTER + 8:
        sys.exit("ABORT: %s has only %d free hexes inside" % (name, len(F)))
    good = sorted(h for h in F if sum(n in F for n in nbrs(h)) >= 4)
    best = None
    for k in range(HEADINGS):
        a = math.radians(360.0 * k / HEADINGS)
        u = (math.cos(a), math.sin(a))
        proj = lambda h: round(px(h)[0] * u[0] + px(h)[1] * u[1], 6)
        sb = max(good, key=lambda h: (proj(h), h))
        sa = min(good, key=lambda h: (proj(h), h))
        da, oa = bfs(F, [sa])
        if sb not in da:
            continue
        A = oa[:CLUSTER]
        B = bfs(F, [sb])[1][:CLUSTER]
        if set(A) & set(B):
            continue
        score = (da[sb], -k)
        if best is None or score > best[0]:
            best = (score, k, sa, sb, A, B)
    if best is None:
        sys.exit("ABORT: %s: no two separate clusters" % name)
    (walk, _k), k, sa, sb, A, B = best
    dA, _o = bfs(F, B)
    dB, _o = bfs(F, A)
    A = sorted(A, key=lambda h: (dA[h], h))       # slot 0 nearest the militia
    B = sorted(B, key=lambda h: (dB[h], h))       # slot 0 nearest the razer
    fA, fB = facing(centroid(A), centroid(B)), facing(centroid(B), centroid(A))
    want = {}
    for s in range(SLOTS):
        want.setdefault(A[s], []).append((0, s, fA))
        for p in range(1, PARTIES):
            want.setdefault(B[s], []).append((p, s, fB))
    new = []
    for h_i, e in enumerate(ents):
        h = (h_i % W, h_i // W)
        keep = [(t, b) for t, b in e if cls_of(t, b) != MARK]
        add = want.get(h, [])
        if add:
            if any(t == 4 for t, _b in keep):
                sys.exit("ABORT: %s: marker hex %r carries field 4" % (name, h))
            tag = max([t for t, _b in keep if t >= 0x32] + [0x31]) + 1
            keep += [(tag + i, marker_blob(*m)) for i, m in enumerate(add)]
        new.append(join_rec(keep))
    info = dict(inside=len(inside), free=len(F), walk=walk, heading=30 * k, A=A, B=B, fA=fA, fB=fB,
                wall=wall, inside_set=inside, F=F, centre=centre)
    return new, want, info


def build(src_name, tree_guids, show=False):
    src = os.path.join(TCMAPS, src_name)
    van = os.path.join(VANILLA_TCMAPS, src_name)
    if open(src, "rb").read() != open(van, "rb").read():
        sys.exit("ABORT: %s differs from the vanilla copy at the game root" % src_name)
    m, recs = load(src)
    for r in recs:
        if join_rec(split_rec(r)) != r:
            sys.exit("ABORT: %s: the record codec does not round-trip" % src_name)
    new, want, info = plan(src_name, recs, m.W, m.H, tree_guids)
    stream = b"".join(struct.pack("<I", len(r)) + r for r in new)
    m._splice(0, stream)
    blob = bytes(m.magic) + zlib.compress(bytes(m.inner), 9)
    verify(src_name, recs, blob, want, m.W)
    if show:
        draw(src_name, info, m.W, m.H)
    return blob, info


def verify(name, src_recs, blob, want, W):
    m2 = map_from_blob(blob)
    recs2 = list(m2.records(0))
    if len(recs2) != len(src_recs):
        sys.exit("ABORT: %s: record count changed" % name)
    got = {}
    for i, (a, b) in enumerate(zip(src_recs, recs2)):
        ea, eb = split_rec(a), split_rec(b)
        if [(t, x) for t, x in ea if cls_of(t, x) != MARK] != [(t, x) for t, x in eb if cls_of(t, x) != MARK]:
            sys.exit("ABORT: %s: a non-marker entry changed at record %d" % (name, i))
        ms = [marker_fields(x) for t, x in eb if cls_of(t, x) == MARK]
        if ms:
            got[(i % W, i // W)] = ms
    if {h: sorted(v) for h, v in got.items()} != {h: sorted(v) for h, v in want.items()}:
        sys.exit("ABORT: %s: markers read back differently" % name)
    if sorted((p, s) for v in got.values() for p, s, _f in v) != [(p, s) for p in range(PARTIES)
                                                                  for s in range(SLOTS)]:
        sys.exit("ABORT: %s: not one marker per party and slot" % name)


def draw(name, info, W, H):
    ins, F, wall = info["inside_set"], info["F"], info["wall"]
    A, B = set(info["A"]), set(info["B"])
    xs = [h[0] for h in ins | wall]
    ys = [h[1] for h in ins | wall]
    print("\n  %s  (R razer, M militia, # wall, . free, : blocked inside)" % name)
    for y in range(min(ys), max(ys) + 1):
        row = ""
        for x in range(min(xs), max(xs) + 1):
            h = (x, y)
            row += ("R" if h in A else "M" if h in B else "#" if h in wall else
                    "." if h in F else ":" if h in ins else " ")
        print("   " + row)


def map_state(name, blob):
    path = os.path.join(TCMAPS, variant_name(name))
    if not os.path.exists(path):
        return "absent"
    cur = open(path, "rb").read()
    if cur == blob:
        return "ours"
    try:
        m2 = map_from_blob(cur)
        _m, src = load(os.path.join(TCMAPS, name))
        cur_recs = list(m2.records(0))
        same = len(cur_recs) == len(src) and all(
            [(t, x) for t, x in split_rec(a) if cls_of(t, x) != MARK] ==
            [(t, x) for t, x in split_rec(b) if cls_of(t, x) != MARK] for a, b in zip(src, cur_recs))
    except Exception:
        same = False
    return "older ours" if same else "FOREIGN"


# ---------------------------------------------------------------- code
ZONE = (0x0044B200, 0x0044B400)
IS_RAZE = ZONE[0] + 0x00
CAVE_SIDE = ZONE[0] + 0x40
CAVE_SHOW = ZONE[0] + 0x60
CAVE_CNAME = ZONE[0] + 0x80
CAVE_TNAME = ZONE[0] + 0xA0
LDR_R = ZONE[0] + 0xC0
LDR_T = ZONE[0] + 0xD0
LIT_R = ZONE[0] + 0xE8              # Delphi constant: [-1][len] at -8/-4, chars, NUL
LIT_T = ZONE[0] + 0x108
AOWHSMAP_CELL = 0x0046E8D4          # import cell -> AoWE.AoWHSMap (the world map variable)
GETSIDE = 0x0040252C                # AoWE.TCombatObject.GetSide thunk
LSTRCAT = 0x004010E8                # System.@LStrCat thunk
DOOR_CANON = 0x00406726             # TCityWallDoor.CanMoveOn: call GetSide / cmp al,1 / jne
DOOR_CANOVER = 0x004067F0           # TCityWallDoor.CanMoveOver: call GetSide / cmp al,1 / je
DOOR_SHOW = 0x00406985              # TCityWallDoor.Show: mov eax,[ebp-4]; cmp [eax+0x20],0; je
DOOR_SHOW_VAN = bytes.fromhex("8b45fc837820007451")
SHOW_DRAW, SHOW_SKIP, SHOW_ON = 0x004069DF, 0x004069F1, 0x0040698E
CITY_NAME_CALL = 0x00424AA8              # call LStrCat after mov edx,"C000"
TOWER_NAME_CALL = 0x00424BA4             # call LStrCat after mov edx,"TFort000"


def call_bytes(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def literal(text):
    s = text.encode("ascii")
    return struct.pack("<iI", -1, len(s)) + s + b"\0"


CAVES = [
    ("is_raze", IS_RAZE, asm(f"""
        call {IS_RAZE + 5:#x}
        pop ecx
        mov ecx, dword ptr [ecx + {AOWHSMAP_CELL - (IS_RAZE + 5):#x}]
        mov ecx, dword ptr [ecx]
        test ecx, ecx
        je L0
        mov ecx, dword ptr [ecx+0x120]
        test ecx, ecx
        je L0
        cmp byte ptr [ecx+0x40], 1
        ret
    L0:
        cmp ecx, 1
        ret
    """, IS_RAZE)),
    ("cave_side", CAVE_SIDE, asm(f"""
        call {GETSIDE:#x}
        cmp al, 1
        je Lr
        call {IS_RAZE:#x}
        jne Lr
        mov al, 1
    Lr:
        ret
    """, CAVE_SIDE)),
    ("cave_show", CAVE_SHOW, asm(f"""
        mov eax, dword ptr [ebp-4]
        cmp dword ptr [eax+0x20], 0
        je {SHOW_DRAW:#x}
        call {IS_RAZE:#x}
        je {SHOW_SKIP:#x}
        jmp {SHOW_ON:#x}
    """, CAVE_SHOW)),
    ("cave_cname", CAVE_CNAME, asm(f"""
        call {IS_RAZE:#x}
        jne Lg
        call {LDR_R:#x}
    Lg:
        jmp {LSTRCAT:#x}
    """, CAVE_CNAME)),
    ("cave_tname", CAVE_TNAME, asm(f"""
        call {IS_RAZE:#x}
        jne Lg
        call {LDR_T:#x}
    Lg:
        jmp {LSTRCAT:#x}
    """, CAVE_TNAME)),
    ("ldr_r", LDR_R, asm(f"""
        call {LDR_R + 5:#x}
        pop edx
        add edx, {LIT_R - (LDR_R + 5):#x}
        ret
    """, LDR_R)),
    ("ldr_t", LDR_T, asm(f"""
        call {LDR_T + 5:#x}
        pop edx
        add edx, {LIT_T - (LDR_T + 5):#x}
        ret
    """, LDR_T)),
    ("lit_r", LIT_R - 8, literal(CITY_SUFFIX)),
    ("lit_t", LIT_T - 8, literal(TOWER_NAME)),
]
HOOKS = [
    (DOOR_CANON, call_bytes(DOOR_CANON, GETSIDE), call_bytes(DOOR_CANON, CAVE_SIDE)),
    (DOOR_CANOVER, call_bytes(DOOR_CANOVER, GETSIDE), call_bytes(DOOR_CANOVER, CAVE_SIDE)),
    (DOOR_SHOW, DOOR_SHOW_VAN, jmp_to(DOOR_SHOW, CAVE_SHOW, len(DOOR_SHOW_VAN))),
    (CITY_NAME_CALL, call_bytes(CITY_NAME_CALL, LSTRCAT), call_bytes(CITY_NAME_CALL, CAVE_CNAME)),
    (TOWER_NAME_CALL, call_bytes(TOWER_NAME_CALL, LSTRCAT), call_bytes(TOWER_NAME_CALL, CAVE_TNAME)),
]
INTERIOR = [
    (DOOR_CANON, DOOR_CANON + 5, 0x00406620, 0x004067B8),
    (DOOR_CANOVER, DOOR_CANOVER + 5, 0x004067C0, 0x004068C6),
    (DOOR_SHOW, DOOR_SHOW + len(DOOR_SHOW_VAN), 0x004068E8, 0x004069F7),
    (CITY_NAME_CALL, CITY_NAME_CALL + 5, 0x004249F5, 0x00424AB2),
    (TOWER_NAME_CALL, TOWER_NAME_CALL + 5, 0x00424B9C, 0x00424BAE),
]


def emulate():
    """Every cave under unicorn with the module rebased to 0xEC0000."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_ESI,
                                   UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP)
    BASE = 0x00EC0000
    rb = lambda va: va - P.IMAGE_BASE + BASE
    HEAP, STACK, RET = 0x20000000, 0x30000000, 0x31000000
    VAR, MAP, COMBAT, DOORO = (HEAP + o for o in (0x100, 0x200, 0x600, 0x800))
    EDX_IN, EAX_IN = 0x0BADF00D, 0x12345678
    failures = []

    def machine(have_map, have_combat, kind, side=0, hp=0):
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(BASE, 0x90000)
        for a in (HEAP, STACK - 0x10000, RET):
            uc.mem_map(a, 0x10000)
        for _n, va, blob in CAVES:
            uc.mem_write(rb(va), blob)
        uc.mem_write(rb(GETSIDE), asm(f"mov al, {side}\nret", rb(GETSIDE)))
        uc.mem_write(rb(AOWHSMAP_CELL), struct.pack("<I", VAR))
        uc.mem_write(VAR, struct.pack("<I", MAP if have_map else 0))
        uc.mem_write(MAP + 0x120, struct.pack("<I", COMBAT if have_combat else 0))
        uc.mem_write(COMBAT + 0x40, bytes([kind]))
        uc.mem_write(DOORO + 0x20, struct.pack("<I", hp))
        ebp = STACK - 0x800
        uc.mem_write(ebp - 4, struct.pack("<I", DOORO))
        regs = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333,
                UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: ebp - 0x200, UC_X86_REG_EAX: EAX_IN,
                UC_X86_REG_EDX: EDX_IN}
        for r, v in regs.items():
            uc.reg_write(r, v)
        return uc, regs

    def go(uc, start, exits, called):
        """called: push a return address first (a call target), else a jump target"""
        if called:
            sp = uc.reg_read(UC_X86_REG_ESP) - 4
            uc.mem_write(sp, struct.pack("<I", RET))
            uc.reg_write(UC_X86_REG_ESP, sp)
            exits = dict(exits)
            exits[RET] = "ret"
        got = []

        def on_code(u, addr, size, _ud):
            if addr in exits:
                got.append(exits[addr])
                u.emu_stop()
        uc.hook_add(UC_HOOK_CODE, on_code)
        uc.emu_start(rb(start), 0, count=200)
        return got[0] if got else "none"

    def check(label, ok):
        print("  %-62s %s" % (label, "ok" if ok else "FAIL"))
        if not ok:
            failures.append(label)

    def saved(uc, regs, sp_delta=0):
        return all(uc.reg_read(r) == regs[r] for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                                                         UC_X86_REG_EBP)) and \
            uc.reg_read(UC_X86_REG_ESP) == regs[UC_X86_REG_ESP] + sp_delta

    print("caves under unicorn, module at %08X:" % BASE)
    worlds = [("raze (kind 1)", True, True, 1, True), ("ordinary (kind 0)", True, True, 0, False),
              ("kind 2", True, True, 2, False), ("no live combat", True, False, 1, False),
              ("no world map", False, False, 1, False)]
    for wl, hm, hc, kind, raze in worlds:
        for side in (0, 1):
            uc, regs = machine(hm, hc, kind, side=side)
            r = go(uc, CAVE_SIDE, {}, True)
            al = uc.reg_read(UC_X86_REG_EAX) & 0xFF
            check("gate side, %s, mover side %d -> %d" % (wl, side, al),
                  r == "ret" and al == (1 if raze or side == 1 else 0) and saved(uc, regs))
        for hp in (0, 40):
            uc, regs = machine(hm, hc, kind, hp=hp)
            r = go(uc, CAVE_SHOW, {rb(SHOW_DRAW): "draw", rb(SHOW_SKIP): "open", rb(SHOW_ON): "vanilla"},
                   False)
            want = "draw" if hp == 0 else "open" if raze else "vanilla"
            check("gate drawing, %s, hit points %d -> %s" % (wl, hp, r), r == want and saved(uc, regs))
        for cave, lit, text in ((CAVE_CNAME, LIT_R, CITY_SUFFIX), (CAVE_TNAME, LIT_T, TOWER_NAME)):
            uc, regs = machine(hm, hc, kind)
            r = go(uc, cave, {rb(LSTRCAT): "LStrCat"}, True)
            edx = uc.reg_read(UC_X86_REG_EDX)
            if raze:
                hdr = struct.unpack("<iI", uc.mem_read(edx - 8, 8))
                s = bytes(uc.mem_read(edx, len(text) + 1))
                ok = edx == rb(lit) and hdr == (-1, len(text)) and s == text.encode() + b"\0"
            else:
                ok = edx == EDX_IN
            ok = ok and r == "LStrCat" and uc.reg_read(UC_X86_REG_EAX) == EAX_IN
            ok = ok and struct.unpack("<I", uc.mem_read(uc.reg_read(UC_X86_REG_ESP), 4))[0] == RET
            check("name %-8s %s -> %s" % (text, wl, text if raze else "vanilla"), ok and saved(uc, regs, -4))
    if failures:
        sys.exit("EMULATION FAILED: %d case(s)" % len(failures))
    print("all cases ok")


# ---------------------------------------------------------------- main
def main(argv):
    if "--emulate" in argv:
        emulate()
        return
    show = "--show" in argv
    argv = [a for a in argv if a != "--show"]
    apply_, undo = "--apply" in argv, "--undo" in argv
    tree_guids = blocking_terrain_guids()
    print("%s -- %s" % (TITLE, TCMAPS))
    blobs, states = {}, {}
    for name in CITY_MAPS + (TOWER_MAP,):
        blob, info = build(name, tree_guids, show)
        blobs[name] = blob
        states[name] = map_state(name, blob)
        print("  %-13s -> %-13s inside %4d, free %4d, heading %3d, seeds %2d apart on foot, "
              "razer faces %d, militia faces %d   [%s]" % (
                  name, variant_name(name), info["inside"], info["free"], info["heading"],
                  info["walk"], info["fA"], info["fB"], states[name]))
    if any(s == "FOREIGN" for s in states.values()):
        sys.exit("ABORT: a map file holds foreign content")
    if not (apply_ or undo):
        run(TITLE, HOOKS, CAVES, ZONE, INTERIOR, [a for a in argv if a == "--dis"])
        return
    if apply_:
        run(TITLE, HOOKS, CAVES, ZONE, INTERIOR, [])          # dry pass: aborts on foreign bytes
        P.kill_aow()
        for name, blob in blobs.items():
            path = os.path.join(TCMAPS, variant_name(name))
            if states[name] != "ours":
                with open(path + ".tmp", "wb") as f:
                    f.write(blob)
                os.replace(path + ".tmp", path)
            if open(path, "rb").read() != blob:
                sys.exit("ABORT: %s did not stick" % path)
        print("  maps written: %d" % len(blobs))
        run(TITLE, HOOKS, CAVES, ZONE, INTERIOR, ["--apply"])
    else:
        run(TITLE, HOOKS, CAVES, ZONE, INTERIOR, ["--undo"])
        for name in blobs:
            path = os.path.join(TCMAPS, variant_name(name))
            if states[name] in ("ours", "older ours"):
                os.remove(path)
        print("  maps deleted")


if __name__ == "__main__":
    main(sys.argv[1:])
