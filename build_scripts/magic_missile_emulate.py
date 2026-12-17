#!/usr/bin/env python
r"""
magic_missile_emulate.py -- runs Magic Missile's caves under unicorn against Python models, before or
after they are applied.  Not a build script; patches nothing.  The caves are taken from
build_magic_missile_tc.py / build_magic_missile.py and written into in-memory copies of the live
modules (load delta 0).  HSEPack.dpl's HXtoHP, HPtoHX and dHXtoRad run for real; every other call a
cave makes lands on a stub whose effect a code hook supplies.  After every run the stack pointer and
the callee-saved registers are checked.

    python build_scripts/magic_missile_emulate.py            all tests
    python build_scripts/magic_missile_emulate.py --trials N  random battlefields (default 3000)

Tests
  curve    every range 1-12 in twelve directions, strike 0 (left) and 1 (right): the path the cave
           builds equals the model's point for point (x, y, z), starts on the caster's hex centre
           and ends on the aimed one; an empty field gives no record.
  block    random battlefields (units, walls and structures standing or breached, Border, EarthWall,
           the Obstacle overlay, casters near the level's edge): the records equal the model's
           (point index, chance), no GetField off the level.
  callers  the preview (both curves, ring, chance 100) and the AI (chance 50); any other spell id
           leaves the hook to vanilla.
  count    the missile count (build_magic_missile.py's cave_count) for Resistance -10..60, combat
           objects and strategic units; the five VMT wrappers pass registers and stack arguments
           through, set the shot byte during the call and restore it.
"""
import importlib.util, os, random, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _load(fn, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


import thunderstrike_emulate as TE
Emu, STUBS, STACK = TE.Emu, TE.STUBS, TE.STACK
GAME = TE.GAME
HSE = {"HXTOHP": 0x5560E3B4, "HPTOHX": 0x5560E3D8, "DHXTORAD": 0x5560DCF4}
RET = STUBS + 0xFF00


# ------------------------------------------------------- the model of the curve (integer-exact)
class _Model:
    pass


def _build_model():
    ns = {}
    exec(compile(MODEL_SRC, "magic_missile_model", "exec"), ns)
    m = _Model()
    m.__dict__.update(ns)
    return m


MODEL_SRC = r'''
import math

ZLIFT, PTS_PER_RING = 16, 4
SINE = [int(round(16384 * math.sin(k * math.pi / 512))) for k in range(257)]


def hx2hp(x, y):
    return x * 32 + 8, y * 32 + 16 * (x & 1)


def hp2hx(px, py):
    hx = (px - 8) >> 5
    return hx, (py - 16 * (hx & 1)) >> 5


def cube(x, y):
    return x, y - (x - (x & 1)) // 2


def hexdist(a, b):
    (q1, r1), (q2, r2) = cube(*a), cube(*b)
    dq, dr = q1 - q2, r1 - r2
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def sincos(j):
    if j <= 256:
        return SINE[j], SINE[256 - j]
    return SINE[512 - j], -SINE[j - 256]


def npoints(src, aim):
    return max(4, PTS_PER_RING * hexdist(src, aim))


def curve(src, aim, side, rev=False, skip_first=False):
    """[(i, px, py, pz)] for side +1 (left) / -1 (right)."""
    sx, sy = hx2hp(*src)
    tx, ty = hx2hp(*aim)
    sx, sy, tx, ty = sx + 13, sy + 13, tx + 13, ty + 13
    dx, dy = tx - sx, ty - sy
    n = npoints(src, aim)
    out = []
    for k in range(1 if skip_first else 0, n + 1):
        i = n - k if rev else k
        j = (512 * i + n // 2) // n
        sn, c = sincos(j)
        px = (sx + tx + ((-c * dx + side * sn * dy + 0x2000) >> 14)) >> 1
        py = (sy + ty + ((-c * dy - side * sn * dx + 0x2000) >> 14)) >> 1
        pz = (ZLIFT * sn + 0x2000) >> 14
        out.append((i, px, py, pz))
    return out


def hexes(src, aim, side):
    """The hexes the curve crosses, in order, without the caster's and the aimed hex."""
    seen, last = [], None
    for _i, px, py, _z in curve(src, aim, side):
        h = hp2hx(px, py)
        if h == last:
            continue
        last = h
        if h in (tuple(src), tuple(aim)):
            continue
        seen.append(h)
    return seen


def lateral(src, aim, h):
    """Distance in pixels of hex h's centre from the line src-aim."""
    sx, sy = hx2hp(*src)
    tx, ty = hx2hp(*aim)
    hx, hy = hx2hp(*h)
    dx, dy = tx - sx, ty - sy
    return abs((hx - sx) * dy - (hy - sy) * dx) / math.hypot(dx, dy)


'''
_M = []


def model():
    if not _M:
        _M.append(_build_model())
    return _M[0]


class Field:
    def __init__(self, em, T, W=40, H=40):
        self.em, self.T, self.W, self.H = em, T, W, H
        self.level = em.alloc(0x40)
        em.w32(self.level + T.L_W, W)
        em.w32(self.level + T.L_H, H)
        self.fields = em.alloc(W * H * 0x40)
        fvmt = em.alloc(0x100)
        em.w32(fvmt + 0x80, em.stub(self._query))
        for i in range(W * H):
            em.w32(self.fields + 0x40 * i, fvmt)
        self.objs = {}                         # (x, y, classid) -> object
        cont = em.alloc(0x40)
        mp = em.alloc(0x40)
        em.w32(mp + 0x10, cont)
        em.w32(T.VAR_CMAP, mp)
        self.container = cont
        em.thunk_to(T.GETMAPLEVEL, em.stub(self._getlevel))
        em.thunk_to(T.GETFIELD, em.stub(self._getfield))
        self.offlevel = []

    def field(self, x, y):
        return self.fields + 0x40 * (y * self.W + x)

    def clear(self):
        self.em.mu.mem_write(self.fields, b"".join(
            struct.pack("<I", self.em.r32(self.fields)) + b"\0" * 0x3C for _ in range(self.W * self.H)))
        self.objs = {}

    def _getlevel(self, e):
        assert e.reg("eax") == self.container and e.reg("edx") == 0
        e.setreg("eax", self.level)

    def _getfield(self, e):
        x, y = e.reg("edx"), e.reg("ecx")
        if not (e.reg("eax") == self.level and 0 <= x < self.W and 0 <= y < self.H):
            self.offlevel.append((x, y))
            e.setreg("eax", self.field(0, 0))
            return
        e.setreg("eax", self.field(x, y))

    def _query(self, e):
        f = e.reg("eax")
        i = (f - self.fields) // 0x40
        e.setreg("eax", self.objs.get((i % self.W, i // self.W, e.reg("edx")), 0))

    def put(self, x, y, cls, hp=None):
        o = self.em.alloc(0x40)
        if hp is not None:
            self.em.w32(o + 0x20, hp & 0xFFFFFFFF)
        self.objs[(x, y, cls)] = o


class Lists:
    """TXYZList / TList stand-ins."""
    def __init__(self, em, T):
        self.em = em
        self.items = {}
        self.cls_xyz, self.cls_rec = em.alloc(0x40), em.alloc(0x40)
        em.w32(T.CELL_XYZ, self.cls_xyz)
        em.w32(T.CELL_REC, self.cls_rec)
        em.thunk_to(T.TOBJ_CREATE, em.stub(self._create))
        em.thunk_to(T.XYZ_ADD, em.stub(self._add))
        em.thunk_to(T.TLIST_ADD, em.stub(self._add))
        em.thunk_to(T.XYZ_CLEAR, em.stub(self._clear))
        em.thunk_to(T.TLIST_CLEAR, em.stub(self._clear))
        em.thunk_to(T.XYZ_COUNT, em.stub(self._count))

    def new(self):
        a = self.em.alloc(0x10)
        self.items[a] = []
        return a

    def _create(self, e):
        assert e.reg("eax") in (self.cls_xyz, self.cls_rec) and e.reg("edx") & 0xFF == 1
        o = e.alloc(0x20)
        e.w32(o, e.reg("eax"))
        e.setreg("eax", o)

    def _add(self, e):
        self.items[e.reg("eax")].append(e.reg("edx"))

    def _clear(self, e):
        self.items[e.reg("eax")] = []

    def _count(self, e):
        e.setreg("eax", len(self.items[e.reg("eax")]))


def tc_setup():
    T = _load("build_magic_missile_tc.py", "_mmtc")
    em = Emu([os.path.join(GAME, "AoWTCPCK.dpl"), os.path.join(GAME, "HSEPack.dpl")])
    for _n, va, blob in T.layout():
        em.mu.mem_write(va, blob)
    trunc = em.alloc(64)
    em.mu.mem_write(trunc, TE.P.asm("""
        sub  esp, 12
        fnstcw word ptr [esp]
        mov  ax, word ptr [esp]
        or   ax, 0xc00
        mov  word ptr [esp + 2], ax
        fldcw word ptr [esp + 2]
        fistp qword ptr [esp + 4]
        fldcw word ptr [esp]
        mov  eax, dword ptr [esp + 4]
        mov  edx, dword ptr [esp + 8]
        add  esp, 12
        ret""", trunc))
    em.w32(0x55630508, trunc)
    em.thunk_to(T.HXTOHP, HSE["HXTOHP"])
    em.thunk_to(T.HPTOHX, HSE["HPTOHX"])
    em.thunk_to(T.DHXTORAD, HSE["DHXTORAD"])
    return T, em


def call_build(em, T, L, src, aim, ret, idx=0):
    """Run cave_build in a MakeAbilPath-shaped frame; returns (points, records)."""
    path_l, obs_l = L.new(), L.new()
    pcell, ocell = em.alloc(4), em.alloc(4)
    em.w32(pcell, path_l)
    em.w32(ocell, obs_l)
    te = em.alloc(0x40)
    em.w32(te + 0x34, idx)
    ns_ebp = STACK + 0x6000
    em.w32(ns_ebp - 4, te)
    F = STACK + 0x5000
    em.w32(F, ns_ebp)
    em.w32(F + 4, ret)
    em.w32(F + 8, ocell)
    em.w32(F + 0xC, pcell)
    for off, v in ((0x10, aim[1]), (0x14, aim[0]), (0x18, src[1]), (0x1C, src[0])):
        em.w32(F + off, v & 0xFFFF)
    keep = {"ebx": 0x1111, "esi": 0x2222, "edi": 0x3333, "ebp": 0x4444}
    r = em.run(T.A["cave_build"], RET, dict(keep, eax=F), stack=[RET])
    sp = STACK + 0x8000
    assert r["esp"] == sp + 4, "esp %08X" % r["esp"]
    for n, v in keep.items():
        assert r[n] == v, "%s clobbered" % n
    pts = [(em.r32(p + 4) - 0 if em.r32(p + 4) < 0x80000000 else em.r32(p + 4) - (1 << 32),
            em.r32(p + 8) if em.r32(p + 8) < 0x80000000 else em.r32(p + 8) - (1 << 32),
            em.r32(p + 0xC) if em.r32(p + 0xC) < 0x80000000 else em.r32(p + 0xC) - (1 << 32))
           for p in L.items[path_l]]
    recs = [(em.r32(o + 4), em.r32(o + 8)) for o in L.items[obs_l]]
    return pts, recs


def model_blocks(fld, h):
    x, y = h
    t, ov = fld.terrain.get(h, 0), fld.overlay.get(h, 0)
    if t in (0xF, 7) or ov == 8:
        return True
    if (x, y) in fld.units:
        return True
    for cls in ("wall", "struct"):
        hp = getattr(fld, cls).get(h)
        if hp is not None and hp > 0:
            return True
    return False


def model_run(fld, src, aim, mode, idx, T):
    m = model()
    if mode == "strike":
        side = 1 if idx % 2 == 0 else -1
        curves = [(side, False, False)]
        chance = T.CHANCE_STRIKE
    else:
        curves = [(-1, True, False), (1, False, True)]
        chance = T.CHANCE_PREVIEW if mode == "preview" else T.CHANCE_AI
    pts, recs = [], []
    for side, rev, skip in curves:
        scan, last = True, None
        for _i, px, py, pz in m.curve(src, aim, side, rev, skip):
            pts.append((px, py, pz))
            if not scan:
                continue
            h = m.hp2hx(px, py)
            if h == last:
                continue
            last = h
            if h in (tuple(src), tuple(aim)):
                continue
            if h[0] <= 0 or h[0] >= fld.W or h[1] < 0 or h[1] >= fld.H:
                scan = False
                continue
            if model_blocks(fld, h):
                recs.append((len(pts) - 1, chance))
    return pts, recs


class PyField:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.terrain, self.overlay, self.units, self.wall, self.struct = {}, {}, set(), {}, {}


def load_field(fld, pf, T):
    fld.em.heap = fld.em.mark
    fld.clear()
    for (x, y), t in pf.terrain.items():
        fld.em.w8(fld.field(x, y) + 0x14, t)
    for (x, y), o in pf.overlay.items():
        fld.em.w8(fld.field(x, y) + 0x15, o)
    for h in pf.units:
        fld.put(h[0], h[1], T.UNIT_HS)
    for h, hp in pf.wall.items():
        fld.put(h[0], h[1], T.WALL, hp)
    for h, hp in pf.struct.items():
        fld.put(h[0], h[1], T.STRUCT, hp)


DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1), (2, 1), (-2, 1), (1, 2), (-1, -2)]


def test_curve(T, em, fld, L):
    m = model()
    pf = PyField(fld.W, fld.H)
    load_field(fld, pf, T)
    n = 0
    src = (20, 20)
    for r in range(1, 13):
        for dxy in DIRS:
            k = r / max(abs(dxy[0]), abs(dxy[1]))
            aim = (src[0] + round(dxy[0] * k), src[1] + round(dxy[1] * k))
            for idx in (0, 1, 2, 3):
                pts, recs = call_build(em, T, L, src, aim, T.RET_STRIKE, idx)
                want, wrecs = model_run(pf, src, aim, "strike", idx, T)
                assert pts == want, "curve %s->%s idx %d differs" % (src, aim, idx)
                assert recs == [] == wrecs
                sx, sy = m.hx2hp(*src)
                tx, ty = m.hx2hp(*aim)
                assert pts[0][:2] == (sx + 13, sy + 13) and pts[-1][:2] == (tx + 13, ty + 13)
                assert pts[0][2] == 0 and pts[-1][2] == 0
                n += 1
    print("  curve: %d strikes, every point as the model, ends on both hex centres" % n)


def random_field(rnd, W, H):
    pf = PyField(W, H)
    for _ in range(rnd.randint(0, 120)):
        h = (rnd.randrange(W), rnd.randrange(H))
        kind = rnd.random()
        if kind < 0.45:
            pf.units.add(h)
        elif kind < 0.6:
            pf.wall[h] = rnd.choice([10, 1, 0, -3])
        elif kind < 0.7:
            pf.struct[h] = rnd.choice([5, 0])
        elif kind < 0.8:
            pf.terrain[h] = rnd.choice([0xF, 7, 8, 1])
        else:
            pf.overlay[h] = rnd.choice([8, 4, 2])
    return pf


def test_block(T, em, fld, L, trials):
    rnd = random.Random(139)
    total_recs = 0
    for t in range(trials):
        pf = random_field(rnd, fld.W, fld.H)
        load_field(fld, pf, T)
        src = (rnd.randrange(0, fld.W), rnd.randrange(0, fld.H))
        while True:
            aim = (src[0] + rnd.randint(-12, 12), src[1] + rnd.randint(-12, 12))
            if 0 <= aim[0] < fld.W and 0 <= aim[1] < fld.H and aim != src \
                    and model().hexdist(src, aim) <= 12:
                break
        mode = rnd.choice(["strike", "strike", "preview", "ai"])
        ret = {"strike": T.RET_STRIKE, "preview": T.RET_PREVIEW, "ai": T.RET_AI}[mode]
        idx = rnd.randrange(8)
        fld.offlevel = []
        pts, recs = call_build(em, T, L, src, aim, ret, idx)
        want, wrecs = model_run(pf, src, aim, mode, idx, T)
        assert pts == want, "trial %d: path differs" % t
        assert recs == wrecs, "trial %d %s %s->%s: records %s, model %s" % (t, mode, src, aim, recs, wrecs)
        assert not fld.offlevel, "trial %d: GetField off the level %s" % (t, fld.offlevel)
        total_recs += len(recs)
    print("  block: %d random battlefields (edges included), %d records, all as the model, "
          "no GetField off the level" % (trials, total_recs))


def test_callers(T, em, fld, L):
    pf = PyField(fld.W, fld.H)
    pf.units |= {(22, 19), (21, 22)}
    load_field(fld, pf, T)
    src, aim = (18, 20), (26, 20)
    for mode, ret in (("preview", T.RET_PREVIEW), ("ai", T.RET_AI)):
        pts, recs = call_build(em, T, L, src, aim, ret)
        want, wrecs = model_run(pf, src, aim, mode, 0, T)
        assert pts == want and recs == wrecs
        m = model()
        tx, ty = m.hx2hp(*aim)
        assert pts[0][:2] == pts[-1][:2] == (tx + 13, ty + 13), "the ring does not end on the target"
        assert len(pts) == 2 * m.npoints(src, aim) + 1
    # another spell: cave_abil hands it back
    frame = STACK + 0x5000
    em.w16(frame - 6, 123)
    r = em.run(T.A["cave_abil"], T.M_RESUME, {"ebp": frame, "esp": STACK + 0x4000})
    assert r["eax"] == 123 - 0x64
    print("  callers: preview ring (chance 100), AI ring (chance 50), Flaming Arrow 123 handed back")


def test_count():
    """build_magic_missile.py's cave_count and the five wrappers, in an AoWEPACK copy."""
    E = _load("build_magic_missile.py", "_mmep")
    em = Emu([os.path.join(GAME, "AoWEPACK.dpl")])
    blobs = E.layout()
    for _n, va, blob in blobs:
        em.mu.mem_write(va, blob)
    kinds = {}

    def isclass(e):
        o, c = e.reg("eax"), e.reg("edx")
        k = kinds.get(o)
        want = {E.CO_VMT: "co", E.AU_VMT: "au"}[c]
        e.setreg("eax", 1 if k == want else 0)
    em.thunk_to(E.ISCLASS, em.stub(isclass))

    def caster(kind, res):
        vmt = em.alloc(0x200)
        o = em.alloc(0x80)
        em.w32(o, vmt)
        em.w32(vmt + (E.CO_GETRES if kind == "co" else E.AU_GETRES),
               em.stub(lambda e, r=res: e.setreg("eax", (r & 0xFF) | 0xABCD00)))
        kinds[o] = kind
        return o
    expect = lambda r: max(1, r // 3) if r >= 3 else 1
    n = 0
    for kind in ("co", "au"):
        for res in range(-10, 61):
            o = caster(kind, res)
            r = em.run(E.A["count"], RET, {"eax": o, "ebx": 0x51, "esi": 0x52, "edi": 0x53}, stack=[RET])
            assert r["eax"] == expect(res), "%s res %d -> %d" % (kind, res, r["eax"])
            assert (r["ebx"], r["esi"], r["edi"]) == (0x51, 0x52, 0x53)
            n += 1
    for o in (0, caster("other", 30)):
        r = em.run(E.A["count"], RET, {"eax": o}, stack=[RET])
        assert r["eax"] == 0xFFFFFFFF
    # the wrappers: the donor's slots replaced by recording stubs
    seen = {}
    spell = em.alloc(0x40)
    for slot, (k, _meth) in E.WRAPPED.items():
        def rec(e, slot=slot, k=k):
            seen[slot] = (e.reg("eax"), e.reg("edx"), e.reg("ecx"), [e.arg(j) for j in range(k)],
                          e.r8(spell + 0x38))
            e.setreg("eax", 0x1000 + slot)
        em.w32(E.FA_VMT + slot, em.stub(rec, pops=4 * k))
    for slot, (k, _meth) in E.WRAPPED.items():
        for kind, res, want in (("co", 14, 4), ("au", 2, 1), ("other", 30, 1)):
            em.w8(spell + 0x38, 1)
            o = caster(kind, res)
            args = [0x7000 + j for j in range(k)]
            sp = STACK + 0x8000
            r = em.run(E.A["w%X" % slot], RET, {"eax": spell, "edx": o, "ecx": 0x77, "ebx": 0x61,
                                                "esi": 0x62, "edi": 0x63, "ebp": 0x64}, stack=[RET] + args)
            assert seen[slot] == (spell, o, 0x77, args, want), "slot %#x %s: %s" % (slot, kind, seen[slot])
            assert r["eax"] == 0x1000 + slot and r["esp"] == sp + 4 + 4 * k
            assert (r["ebx"], r["esi"], r["edi"], r["ebp"]) == (0x61, 0x62, 0x63, 0x64)
            assert em.r8(spell + 0x38) == 1, "shot byte not restored"
    print("  count: %d Resistance values (combat object and unit) -> max(1, RES div 3); nil and other "
          "objects -1; the five wrappers pass registers and stack arguments, set the shot byte for "
          "the call and restore it" % n)


def main():
    trials = int(sys.argv[sys.argv.index("--trials") + 1]) if "--trials" in sys.argv else 3000
    T, em = tc_setup()
    fld = Field(em, T)
    L = Lists(em, T)
    em.mark = em.heap
    test_curve(T, em, fld, L)
    test_callers(T, em, fld, L)
    test_block(T, em, fld, L, trials)
    test_count()
    print("all tests pass")


if __name__ == "__main__":
    main()
