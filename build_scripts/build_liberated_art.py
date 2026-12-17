#!/usr/bin/env python
r"""
build_liberated_art.py -- the broken-chain icon of Liberated (ability 0x6E): four frames in
Images/Combat.ILB (64 x 64 cells) and Images/_Combat.ILB (the half-resolution set, 32 x 32), image
ids 150-153.  Owner 2026-11-27: broken chain links, with whole links to each side for clarity.
Redrawn 2026-12-10 (owner: the first chain, 55 x 30 px, was too large; "two unbroken chain links,
with a broken link between them", "diagonal and more 3D", the broken link "at 90 degrees relative
to the unbroken ones", no bright break colour; he picked the 30 x 26 size of two offered).

THE PICTURE
    On a diagonal rising to the right: two whole links facing the viewer and, between them, the
    link that joined them, turned 90 degrees to them and snapped across its middle, its halves
    pulled apart so each hangs through its whole link's end.  The snapped link is drawn longer than
    the whole ones (RM, LM) so its halves clear them at game size.  Still: the four frames are
    identical (the spark of the first drawing is gone, owner 2026-12-10), so record 120 keeps its
    four-frame list unchanged.
    Each link is a wire stadium (end radius, straight length, wire radius in model units), tilted
    TILT degrees about the chain's axis and turned SLANT degrees on screen.  Its surface is
    point-sampled into an SS x SS supersampled z-buffer and shaded (Lambert plus a soft highlight,
    light from the upper left), a sub-pixel is darkened where another link lies just in front
    (contact shadow), and the cut ends are flat steel faces.  Then each game pixel averages its
    sub-pixels: coverage >= 0.45 becomes an opaque pixel darkened toward the outline colour; a pixel
    whose neighbour belongs to a link in front of it becomes outline colour (so links read as
    separate where they cross); and a 1-px dark outline rings the silhouette, since Sprite16 has a
    colour key and no alpha.  Scale 1.6 px per unit in the 64-px set (30 x 26 px), 0.8 in the
    half set (16 x 14); the snap point is the cell's centre, as the first chain's centre was, so
    record 120's offsets (dx -32, dy -52) and the draw code are unchanged.

THE RECORDS
    Cloned from Charm00's directory record (id 140: Sprite16, info 3, 64 x 64 or 32 x 32 in the
    half set), then: id 150 + n, name "Chain0n.BMP" (the same length), the clip rectangle and
    transparent colour (0xF81F, a colour no frame uses), size and data offset.  Sprite16 pixel
    data is uncompressed RGB565 of the clip rectangle (re_tools/ilb.py).  The four records go
    before the directory's closing -1 and their pixels at the end of the file; every image offset
    is relative to the data start, so moving it by the inserted length leaves every other image
    valid (build_copper_medal.py's splice).  Every other record is proved field-for-field
    identical by a re-walk, and the old pixel block byte-identical.
    Ability.pfs record 120 (build_liberated_pfs.py) points its image list at ids 150-153.

    python build_scripts/build_liberated_art.py            dry run + state, both libraries
    python build_scripts/build_liberated_art.py --apply
    python build_scripts/build_liberated_art.py --undo     surgical: our records and pixels only
    python build_scripts/build_liberated_art.py --png DIR  also write the frames as PNG
"""
import math, os, struct, sys
sys.dont_write_bytecode = True
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "re_tools"))
import spell_icons                                   # noqa: E402  (walk() reads past composites)
from aowepack_patch import GAME, kill_aow             # noqa: E402

LIBS = [(os.path.join(GAME, "Images", "Combat.ILB"), 64, 1.6),
        (os.path.join(GAME, "Images", "_Combat.ILB"), 32, 0.8)]
IDS = (150, 151, 152, 153)
DONOR = 140                                          # Charm00.BMP
NAMES = [b"Chain0%d.BMP" % i for i in range(4)]
TRANSPARENT = 0xF81F

# ---- the picture ------------------------------------------------------------------------------
OUT = (22, 20, 24)
STEEL = (150, 156, 172)
R, L, WIRE = 1.6, 2.4, 0.6        # whole links: end radius, straight length, wire radius (units)
RM, LM = 1.8, 5.0                 # the snapped link
GAP, CUT = 2.6, 0.25              # how far the halves are pulled apart; half-width of the cut
TILT, SLANT = 35, -38             # degrees about the chain's axis; on screen (negative rises right)
SS = 8                            # sub-pixels per game pixel, each way


def _norm(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / n for c in v)


def _matrix():
    t, z = math.radians(TILT), math.radians(SLANT)
    rz = ((math.cos(z), -math.sin(z), 0), (math.sin(z), math.cos(z), 0), (0, 0, 1))
    rx = ((1, 0, 0), (0, math.cos(t), -math.sin(t)), (0, math.sin(t), math.cos(t)))
    return tuple(tuple(sum(rz[i][k] * rx[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _app(m, v):
    return tuple(m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] for i in range(3))


def _stadium(rr, ll, t):
    """Centreline point (u, w) and in-plane outward normal at arc length t; long axis u."""
    if t < ll:
        return (-ll / 2 + t, -rr), (0, -1)
    t -= ll
    if t < math.pi * rr:
        a = -math.pi / 2 + t / rr
        return (ll / 2 + rr * math.cos(a), rr * math.sin(a)), (math.cos(a), math.sin(a))
    t -= math.pi * rr
    if t < ll:
        return (ll / 2 - t, rr), (0, 1)
    t -= ll
    a = math.pi / 2 + t / rr
    return (-ll / 2 + rr * math.cos(a), rr * math.sin(a)), (math.cos(a), math.sin(a))


def _link(cx, turned, rr, ll, step, keep=None, cuts=(), tid=0):
    """Surface points (point, normal, link id) of one link centred at x = cx: facing the viewer, or
    turned 90 degrees about the chain's axis; keep(u) keeps part of it, cuts adds flat end faces."""
    to3 = (lambda u, w: (cx + u, 0.0, w)) if turned else (lambda u, w: (cx + u, w, 0.0))
    n3 = (lambda a, b: (a, 0.0, b)) if turned else (lambda a, b: (a, b, 0.0))
    bn = (0.0, -1.0, 0.0) if turned else (0.0, 0.0, 1.0)
    per = 2 * ll + 2 * math.pi * rr
    nt = int(per / step) + 1
    nphi = int(WIRE * 2 * math.pi / step) + 1
    for i in range(nt):
        (u, w), (nu, nw) = _stadium(rr, ll, per * i / nt)
        if keep and not keep(u):
            continue
        c, n = to3(u, w), n3(nu, nw)
        for j in range(nphi):
            cp, sp = math.cos(2 * math.pi * j / nphi), math.sin(2 * math.pi * j / nphi)
            nn = (n[0] * cp + bn[0] * sp, n[1] * cp + bn[1] * sp, n[2] * cp + bn[2] * sp)
            yield (c[0] + WIRE * nn[0], c[1] + WIRE * nn[1], c[2] + WIRE * nn[2]), nn, tid
    k = int(WIRE / step) + 1
    for u, w, sgn in cuts:
        c, nin = to3(u, w), n3(0, 1)
        for a in range(-k, k + 1):
            for b in range(-k, k + 1):
                p, q = a * step, b * step
                if p * p + q * q <= WIRE * WIRE:
                    yield (c[0] + p * nin[0] + q * bn[0], c[1] + p * nin[1] + q * bn[1],
                           c[2] + p * nin[2] + q * bn[2]), (sgn, 0.0, 0.0), tid


def _shade(n):
    lt = _norm((-0.55, -0.65, 0.55))
    hv = _norm((lt[0], lt[1], lt[2] + 1.0))
    d = max(0.0, n[0] * lt[0] + n[1] * lt[1] + n[2] * lt[2])
    s = max(0.0, n[0] * hv[0] + n[1] * hv[1] + n[2] * hv[2]) ** 10
    return tuple(min(255, int(c * (0.32 + 0.78 * d) + 255 * 0.85 * s)) for c in STEEL)


def _chain(scale):
    """-> (RGBA picture at game resolution, the snap point's pixel in it)."""
    pitch = (L / 2 + R - 2 * WIRE) + (LM / 2 + RM) + 0.1   # the snapped link bears on the whole one
    d = GAP / 2
    px_per = scale * SS
    step = 0.45 / px_per
    parts = [_link(-pitch - d, False, R, L, step, tid=1),
             _link(-d, True, RM, LM, step, keep=lambda u: u < -CUT,
                   cuts=[(-CUT, -RM, -1), (-CUT, RM, -1)], tid=2),
             _link(d, True, RM, LM, step, keep=lambda u: u > CUT,
                   cuts=[(CUT, -RM, 1), (CUT, RM, 1)], tid=3),
             _link(pitch + d, False, R, L, step, tid=4)]
    m = _matrix()
    zb = {}
    for part in parts:
        for pt, n, tid in part:
            q, nn = _app(m, pt), _app(m, n)
            key = (int(math.floor(q[0] * px_per)), int(math.floor(q[1] * px_per)))
            cur = zb.get(key)
            if cur is None or q[2] > cur[0]:
                zb[key] = (q[2], nn, tid)
    x0 = min(k[0] for k in zb) // SS - 1
    y0 = min(k[1] for k in zb) // SS - 1
    w = max(k[0] for k in zb) // SS + 2 - x0
    h = max(k[1] for k in zb) // SS + 2 - y0
    near = ((SS // 2, 0), (-SS // 2, 0), (0, SS // 2), (0, -SS // 2), (SS // 3, SS // 3),
            (-SS // 3, -SS // 3), (SS // 3, -SS // 3), (-SS // 3, SS // 3))
    acc, ids = {}, {}
    for (x, y), (z, nn, tid) in zb.items():
        c = _shade(nn)
        for dx, dy in near:                                # contact shadow
            o = zb.get((x + dx, y + dy))
            if o and o[2] != tid and o[0] > z + 0.35:
                c = tuple(int(v * 0.35) for v in c)
                break
        k = (x // SS - x0, y // SS - y0)
        a = acc.setdefault(k, [0, 0, 0, 0])
        a[0] += c[0]; a[1] += c[1]; a[2] += c[2]; a[3] += 1
        e = ids.setdefault(k, {}).setdefault(tid, [0, 0.0])
        e[0] += 1; e[1] += z
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = im.load()
    dom = {}
    for (x, y), (r, g, b, n) in acc.items():
        cov = n / (SS * SS)
        if cov >= 0.45:
            k = min(1.0, cov)
            p[x, y] = (int(r / n * k + OUT[0] * (1 - k)), int(g / n * k + OUT[1] * (1 - k)),
                       int(b / n * k + OUT[2] * (1 - k)), 255)
            tid, (cnt, zs) = max(ids[(x, y)].items(), key=lambda kv: kv[1][0])
            dom[(x, y)] = (tid, zs / cnt)
    edge = [q for q, (tid, z) in dom.items()
            if any((o := dom.get((q[0] + dx, q[1] + dy))) and o[0] != tid and o[1] > z + 0.3
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for q in edge:
        p[q] = OUT + (255,)
    src = im.copy().load()
    for y in range(h):
        for x in range(w):
            if not src[x, y][3] and any(0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3]
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                p[x, y] = OUT + (255,)
    return im, (-x0, -y0)


def frames(cell, scale):
    """Four identical frames: the picture with its snap point at the cell's centre."""
    im, (ox, oy) = _chain(scale)
    out = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
    out.alpha_composite(im, (cell // 2 - ox, cell // 2 - oy))
    return [out.copy() for _ in range(4)]


def sprite16(im):
    """-> (clip [cw, ch, cx, cy], RGB565 payload of the clip rectangle, transparent outside)."""
    cx, cy, x1, y1 = im.getbbox()
    cw, ch = x1 - cx, y1 - cy
    px = im.load()
    out = bytearray()
    for y in range(cy, y1):
        for x in range(cx, x1):
            r, g, b, a = px[x, y]
            if a:
                v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
                assert v != TRANSPARENT, "an art pixel equals the transparent colour"
            else:
                v = TRANSPARENT
            out += struct.pack("<H", v)
    return [cw, ch, cx, cy], bytes(out)


# ---- the library splice ------------------------------------------------------------------------
def spans(d):
    """Top-level directory records in file order: (id, start, end, name) -- end includes the
    trailer or a composite's sub-entries and their -1.  Walks exactly as spell_icons.walk."""
    imgdir = struct.unpack_from("<I", d, 16)[0]
    o, out = 28, []

    def i32():
        nonlocal o
        v = struct.unpack_from("<i", d, o)[0]
        o += 4
        return v

    def rec(has_id):
        nonlocal o
        iid = i32() if has_id else None
        comp = False
        if has_id and struct.unpack_from("<i", d, o)[0] == 256:
            comp, o = True, o + 4
        typ = i32()
        if typ == 0:
            i32()
            typ = i32()
        info = d[o]
        o += 1
        nlen = i32()
        name = d[o:o + nlen]
        o += nlen + 20 + 1
        size = i32()
        if info != 1:
            i32()
        i32(), i32()
        if typ in (16, 17, 18, 22):
            if info == 3:
                i32(), i32()
            i32()
            if typ in (17, 18):
                [i32() for _ in range(6)]
        if typ == 22:
            [i32() for _ in range(5)]
        if info == 1 and size:
            o += size
        return iid, comp, name

    while o < imgdir - 3:
        if struct.unpack_from("<i", d, o)[0] == -1:
            o += 4
            continue
        start = o
        iid, comp, name = rec(True)
        if comp:
            while o < imgdir - 3:
                if struct.unpack_from("<i", d, o)[0] == -1:
                    o += 4
                    break
                rec(False)
                i32()
        else:
            i32()
        out.append((iid, start, o, name))
    assert o == imgdir, "directory walk ended at %d, expected %d" % (o, imgdir)
    return out


def field_offsets(name_len):
    """Offsets inside a top-level, non-composite Sprite16 info-3 record."""
    n = 13 + name_len
    return dict(id=0, type=4, info=8, nlen=9, name=13, w=n, h=n + 4, subid=n + 16, size=n + 21,
                off=n + 25, totw=n + 29, toth=n + 33, clip=n + 49, trailer=n + 69, end=n + 73)


def state(d):
    """-> 'absent', 'ours' (all four ours, at the directory's end and the file's end) or a reason."""
    sp = spans(d)
    ids = [s[0] for s in sp]
    have = [i for i in IDS if i in ids]
    if not have:
        return "absent", sp
    if have != list(IDS) or ids[-4:] != list(IDS):
        return "FOREIGN: ids %s present, not as the last four records" % have, sp
    for (iid, _s, _e, name), want in zip(sp[-4:], NAMES):
        if name != want:
            return "FOREIGN: id %d is named %r" % (iid, name), sp
    return "ours", sp


def strip(d):
    """Remove our four records and their pixels (which must be the end of the file)."""
    st, sp = state(d)
    assert st == "ours", st
    imgdir, filelen = struct.unpack_from("<II", d, 16)
    a, b = sp[-4][1], sp[-1][2]
    offs = []
    for iid, s, e, name in sp[-4:]:
        f = field_offsets(len(name))
        offs.append((struct.unpack_from("<I", d, s + f["off"])[0], struct.unpack_from("<I", d, s + f["size"])[0]))
    first = min(o for o, _n in offs)
    assert sum(n for _o, n in offs) == filelen - imgdir - first, "our pixels are not the file's end"
    out = bytearray(d[:a] + d[b:imgdir + first])
    struct.pack_into("<II", out, 16, imgdir - (b - a), len(out))
    return bytes(out)


def build(d, cell, scale):
    """-> the library with our four records and pixels, from a library without them."""
    sp = spans(d)
    assert all(s[0] not in IDS for s in sp)
    donor = next(s for s in sp if s[0] == DONOR)
    drec = bytes(d[donor[1]:donor[2]])
    f = field_offsets(len(donor[3]))
    assert len(drec) == f["end"], "Charm00's record is not the plain Sprite16 shape"
    assert struct.unpack_from("<i", drec, 4)[0] == 22 and drec[8] == 3, "Charm00 is not Sprite16/info 3"
    assert struct.unpack_from("<II", drec, f["w"]) == (cell, cell), "Charm00 is not %d px" % cell
    imgdir, filelen = struct.unpack_from("<II", d, 16)
    assert filelen == len(d) and d[imgdir - 4:imgdir] == b"\xff\xff\xff\xff"
    recs, pix = bytearray(), bytearray()
    for iid, name, im in zip(IDS, NAMES, frames(cell, scale)):
        clip, payload = sprite16(im)
        r = bytearray(drec)
        assert len(name) == len(donor[3])
        struct.pack_into("<I", r, f["id"], iid)
        r[f["name"]:f["name"] + len(name)] = name
        struct.pack_into("<I", r, f["size"], len(payload))
        struct.pack_into("<I", r, f["off"], filelen - imgdir + len(pix))
        struct.pack_into("<5I", r, f["clip"], *clip, TRANSPARENT)
        recs += r
        pix += payload
    out = bytearray(d[:imgdir - 4]) + recs + d[imgdir - 4:] + pix
    struct.pack_into("<II", out, 16, imgdir + len(recs), len(out))
    # every pre-existing record comes back identical, the old pixel block is untouched
    r0, _ = spell_icons.walk(bytes(d))
    r1, _ = spell_icons.walk(bytes(out))
    strip_keys = ("clip_off",)
    norm = lambda rs: [({k: v for k, v in t.items() if k not in strip_keys},
                        [{k: v for k, v in s.items() if k not in strip_keys} for s in subs]) for t, subs in rs]
    assert norm(r1)[:len(r0)] == norm(r0), "an existing record changed"
    assert [t["id"] for t, _s in r1[len(r0):]] == list(IDS)
    n = len(recs)
    assert bytes(out[imgdir + n:filelen + n]) == d[imgdir:filelen], "pixel data moved"
    for (t, _s), im in zip(r1[len(r0):], frames(cell, scale)):
        clip, payload = sprite16(im)
        assert t["clip"] == clip and t["transparent"] == TRANSPARENT and t["size"] == len(payload)
        at = imgdir + n + t["off"]
        assert bytes(out[at:at + len(payload)]) == payload
    return bytes(out)


def main(argv):
    apply_, undo = "--apply" in argv, "--undo" in argv
    if "--png" in argv:
        dst = argv[argv.index("--png") + 1]
        for _p_, cell, scale in LIBS:
            for i, im in enumerate(frames(cell, scale)):
                im.save(os.path.join(dst, "chain_%d_%d.png" % (cell, i)))
    plans = []
    for path, cell, scale in LIBS:
        d = open(path, "rb").read()
        st, _sp = state(d)
        base = d if st == "absent" else strip(d) if st == "ours" else None
        if base is None:
            sys.exit("ABORT: %s: %s" % (os.path.basename(path), st))
        want = build(base, cell, scale)
        cur = "installed" if d == want else "absent" if st == "absent" else "OLDER BUILD"
        print("  %-12s %s  (%d -> %d B)" % (os.path.basename(path), cur, len(d), len(want)))
        plans.append((path, d, base, want, cur))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    todo = [(p, (w if apply_ else b)) for p, d, b, w, cur in plans if d != (w if apply_ else b)]
    if not todo:
        print("\nnothing to do")
        return
    kill_aow()
    for p, data in todo:
        open(p, "wb").write(data)
        assert open(p, "rb").read() == data
        print("  written: %s" % os.path.basename(p))
    print("\n%s" % ("APPLIED" if apply_ else "UNDONE"))


if __name__ == "__main__":
    main(sys.argv[1:])
