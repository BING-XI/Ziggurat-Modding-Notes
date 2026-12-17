#!/usr/bin/env python
r"""
shockwave_push_emulate.py -- runs build_shockwave_push.py's two caves under unicorn against a stub
battle map, before or after they are applied.  Not a build script; patches nothing.  The caves are
written into an in-memory copy of the live AoWTCPCK.dpl (load delta 0); HSEPack.dpl's CenterHNtoHX
and HXtoHP run for real; every other call lands on a stub whose effect a Python model supplies
(fields, units, walls, gates, flee hexes, terrain the unit cannot enter, the move control, the
move TE).  Every run checks esp and the callee-saved registers.

    python build_scripts/shockwave_push_emulate.py              all tests
    python build_scripts/shockwave_push_emulate.py --trials N   random battles (default 3000)

Tests
  scenarios  hand-checked layouts: a radial line moves outer first; an unharmed, a dead and a
             moved unit stay; walls, gates (standing or rubble), units, flee hexes, the map edge
             and refused terrain block; the caster is never recorded; moves are kept.
  random     random battles against a Python model of the rules: same final positions, and every
             settings object, path and move TE freed.
"""
import importlib.util, os, random, struct, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aowepack_patch as P


def _load(fn, alias):
    spec = importlib.util.spec_from_file_location(alias, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


TE_EMU = _load("thunderstrike_emulate.py", "_tse")
Emu, STUBS, STACK = TE_EMU.Emu, TE_EMU.STUBS, TE_EMU.STACK
B = _load("build_shockwave_push.py", "_swp")
P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000
CENTERHN_REAL, HXTOHP_REAL = 0x5560E17C, 0x5560E3B4


def hxtohp(x, y):
    return x * 32 + 8, y * 32 + (x & 1) * 16


class World:
    def __init__(self, W=26, H=20):
        em = self.em = Emu([os.path.join(P.GAME, "AoWTCPCK.dpl"), os.path.join(P.GAME, "HSEPack.dpl")])
        P.IMAGE_BASE = 0x00400000
        for _n, va, blob in B.layout():
            em.mu.mem_write(va, blob)
        trunc = em.alloc(64)                                   # VCL30 System.@TRUNC for CenterHNtoHX
        em.mu.mem_write(trunc, P.asm("""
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
        em.w32(0x55630508, trunc)                              # HSEPack's @TRUNC import cell
        em.thunk_to(B.A["CENTERHN"], CENTERHN_REAL)
        em.thunk_to(B.A["HXTOHP"], HXTOHP_REAL)
        self.W, self.H = W, H
        self.level = em.alloc(0x40)
        em.w32(self.level + B.L_W, W)
        em.w32(self.level + B.L_H, H)
        self.fields = em.alloc(W * H * 0x20)
        fvmt = em.alloc(0x100)
        em.w32(fvmt + 0x7C, em.stub(lambda e: self._child(e, owned=False)))
        em.w32(fvmt + 0x80, em.stub(lambda e: self._child(e, owned=True)))
        for i in range(W * H):
            em.w32(self.fields + 0x20 * i, fvmt)
        cont_obj, cont_cell = em.alloc(0x40), em.alloc(8)
        em.w32(cont_cell, cont_obj)
        em.w32(B.VAR_CONTAINER, cont_cell)
        em.thunk_to(B.A["GETMAPLEVEL"], em.stub(self._getlevel))
        em.thunk_to(B.A["GETFIELD"], em.stub(self._getfield))
        # the move control: VMT +4 ProcessMove
        cmap, self.mc, mcvmt = em.alloc(0x200), em.alloc(0x40), em.alloc(0x40)
        em.w32(B.VAR_COMBATMAP, cmap)
        em.w32(cmap + 0xFC, self.mc)
        em.w32(self.mc, mcvmt)
        em.w32(mcvmt + 4, em.stub(self._processmove))
        self.setcls = em.alloc(0x40)
        em.w32(B.CLS_SETTINGS, self.setcls)
        self.pathcls = em.alloc(0x40)
        em.w32(B.CLS_MOVEPATH, self.pathcls)
        em.thunk_to(B.A["MCS_CREATE"], em.stub(self._mcs_create))
        em.thunk_to(B.A["MCS_SETSRC"], em.stub(lambda e: self._setpos(e, 0x7C), pops=4))
        em.thunk_to(B.A["MCS_SETDST"], em.stub(lambda e: self._setpos(e, 0x88), pops=4))
        em.thunk_to(B.A["CREATEMPT"], em.stub(self._creatempt))
        em.thunk_to(B.A["GETPLAYER"], em.stub(lambda e: e.setreg("eax", self.by_cu[e.reg("eax")]["side"])))
        em.thunk_to(B.A["XYL_CREATE"], em.stub(self._xyl_create))
        em.thunk_to(B.A["XYL_ADD"], em.stub(self._xyl_add))
        em.thunk_to(B.A["OBJ_FREE"], em.stub(self._free))
        em.patch_jmp(B.A["CREATEMOVETE"], em.stub(self._createmovete))
        em.patch_jmp(B.A["VALIDATE"], em.stub(self._validate))
        em.patch_jmp(B.A["EXECDEFMOVE"], em.stub(self._execdefmove))
        self.live = set()           # heap objects the caves must free
        self.pos = {}               # (x, y) -> unit
        self.by_cu = {}
        self.walls = {}             # (x, y) -> (class, hp)
        self.flee, self.bad = set(), set()   # flee hexes; (x, y) refused to walkers
        self.moves_done = []

    # --- fields
    def field(self, x, y):
        return self.fields + 0x20 * (y * self.W + x)

    def xy(self, f):
        i = (f - self.fields) // 0x20
        return i % self.W, i // self.W

    def _getlevel(self, e):
        e.setreg("eax", self.level)

    def _getfield(self, e):
        x, y = e.reg("edx"), e.reg("ecx")
        assert e.reg("eax") == self.level and x < self.W and y < self.H, "GetField(%d,%d)" % (x, y)
        e.setreg("eax", self.field(x, y))

    def _child(self, e, owned):
        f, cls = e.reg("eax"), e.reg("edx")
        p = self.xy(f)
        r = 0
        if cls == B.UNIT_HS and p in self.pos:
            r = self.pos[p]["hs"]
        elif cls in (B.WALL, B.GATE) and p in self.walls and self.walls[p][0] == cls:
            r = self.walls[p][2]
        elif cls == B.FLEE and p in self.flee:
            r = self.flee_obj
        if owned:
            assert cls == B.UNIT_HS, "FindOwnedChild only for the unit"
        e.setreg("eax", r)

    # --- units, walls
    def unit(self, x, y, hp=20, side=0, walker=True, moves=12):
        em = self.em
        cu, vmt, hs = em.alloc(0x80), em.alloc(0x100), em.alloc(0x40)
        em.w32(cu, vmt)
        em.w32(hs + 0x1C, cu)
        em.w32(cu + 0x60, hs)
        em.w32(cu + 0x4C, em.alloc(0x10))
        em.w32(cu + 0x5C, moves)
        u = {"cu": cu, "hs": hs, "hp": hp, "side": side, "walker": walker, "alive": True, "moves": moves}
        em.w32(vmt + 0x60, em.stub(lambda e, u=u: e.setreg("eax", (e.reg("eax") & ~0xFF) | int(u["alive"]))))
        em.w32(vmt + 0x88, em.stub(lambda e, u=u: e.setreg("eax", 0xABCD00 | u["hp"])))
        self.pos[(x, y)] = u
        self.by_cu[cu] = u
        u["at"] = (x, y)
        return u

    def wall(self, x, y, cls, hp):
        obj = self.em.alloc(0x40)
        self.em.w32(obj + 0x20, hp)
        self.walls[(x, y)] = (cls, hp, obj)

    # --- move control
    def _mcs_create(self, e):
        assert e.reg("eax") == self.setcls and e.reg("edx") & 0xFF == 1 and e.reg("ecx") == 0
        s = self.em.alloc(0x200)
        path = self.em.alloc(0x10)
        self.em.w32(path + 4, self.em.alloc(0x40))
        self.em.w32(s + 0x68, path)
        for o in (0x7C, 0x80, 0x88, 0x8C):
            self.em.w32(s + o, 0xFFFFFFFF)
        self.live.add(s)
        e.setreg("eax", s)

    def _setpos(self, e, off):
        s = e.reg("eax")
        self.em.w32(s + off, e.reg("edx"))
        self.em.w32(s + off + 4, e.reg("ecx"))
        assert e.arg(0) == 0, "level %d" % e.arg(0)

    def _creatempt(self, e):
        s = e.reg("edx") - 0xAC
        assert s in self.live
        self.em.w32(s + 0x1F0, e.reg("eax"))          # remember which unit's table

    def _processmove(self, e):
        mc, s = e.reg("eax"), e.reg("edx")
        assert mc == self.mc and s in self.live
        r32 = self.em.r32
        src, dst = (r32(s + 0x7C), r32(s + 0x80)), (r32(s + 0x88), r32(s + 0x8C))
        hs = r32(s + 0x9C)
        u = self.pos[src]
        assert hs == u["hs"] and r32(s + 0x1F0) == r32(u["cu"] + 0x4C), "settings not built for the unit"
        assert self.em.r8(s + 0x1AC) == 2 and self.em.r8(s + 0x6C) == u["side"]
        path = r32(s + 0x68)
        ok = not (u["walker"] and dst in self.bad)
        if ok:
            items = r32(path + 4)
            self.em.w32(items, dst[0] | dst[1] << 8 | 3 << 24)      # a real step cost
            self.em.w32(items + 4, src[0] | src[1] << 8)
        self.em.w32(path + 8, 2 if ok else 0)

    # --- paths and the move TE
    def _xyl_create(self, e):
        assert e.reg("eax") == self.pathcls and e.reg("edx") & 0xFF == 1
        lst = self.em.alloc(0x10)
        self.em.w32(lst + 4, self.em.alloc(0x40))
        self.live.add(lst)
        e.setreg("eax", lst)

    def _xyl_add(self, e):
        lst, v = e.reg("eax"), e.reg("edx")
        n = self.em.r32(lst + 8)
        self.em.w32(self.em.r32(lst + 4) + 4 * n, v)
        self.em.w32(lst + 8, n + 1)

    def _free(self, e):
        o = e.reg("eax")
        assert o in self.live, "Free(%08X): not a live object" % o
        self.live.discard(o)

    def _createmovete(self, e):
        cu, path = e.reg("eax"), e.reg("edx")
        assert path in self.live and self.em.r32(path + 8) == 2
        items = self.em.r32(path + 4)
        te = self.em.alloc(0x40)
        self.em.w32(te + 0x30, self.em.r32(items))
        self.em.w32(te + 0x34, self.em.r32(items + 4))
        self.em.w32(te + 0x38, cu)
        self.live.add(te)
        e.setreg("eax", te)

    def _validate(self, e):
        te = e.reg("eax")
        src = self.em.r32(te + 0x34)
        u = self.pos.get((src & 0xFF, src >> 8 & 0xFF))
        assert u and u["cu"] == self.em.r32(te + 0x38)
        self.em.w32(te + 0x1C, u["cu"])
        e.setreg("eax", 1)

    def _execdefmove(self, e):
        te = e.reg("eax")
        assert self.em.r32(te + 0x18) == 1, "step index %d" % self.em.r32(te + 0x18)
        d, s = self.em.r32(te + 0x30), self.em.r32(te + 0x34)
        dst, src = (d & 0xFF, d >> 8 & 0xFF), (s & 0xFF, s >> 8 & 0xFF)
        assert d >> 16 == 0, "the push step must cost nothing"
        u = self.pos.pop(src)
        assert dst not in self.pos and dst not in self.flee
        self.pos[dst] = u
        u["at"] = dst
        self.moves_done.append((src, dst))
        self.em.w32(u["cu"] + 0x5C, 0)                  # as ExecuteDefaultMove does for an AI unit
        e.setreg("eax", 3)

    # --- running the caves
    def cast(self, caster, hits, deaths=(), moved=()):
        """caster = (x, y): its unit is the TE's caster.  hits: {(x, y): new hp} applied between the
        snapshot and the push; deaths: units killed; moved: (src, dst) relocations in between."""
        em = self.em
        te = em.alloc(0x40)
        cu = self.pos[caster]["cu"] if caster in self.pos else em.alloc(0x40)
        em.w32(te + 0x10, cu)
        em.w16(te + 0x20, caster[0])
        em.w16(te + 0x22, caster[1])
        frame = STACK + 0x4000
        em.w32(frame - 4, te)
        em.w32(frame - 0x64, 0)
        keep = {"ebp": frame, "ebx": 0x1111, "esi": 0x2222, "edi": 0x3333}
        r = em.run(B.PINNED["cave_snap"], B.SITES["S"][2], keep)
        assert (r["ebx"], r["esi"], r["edi"], r["ebp"], r["esp"]) == (0x1111, 0x2222, 0x3333, frame, STACK + 0x8000)
        assert em.r32(frame - 0x64) == 0x3100D, "the replayed mov"
        assert em.r32(B.TAB) == te
        snap = []
        for i in range(em.r32(B.TAB + 4)):
            a = B.TAB + 8 + 8 * i
            snap.append((em.r32(a), em.r8(a + 4), em.r8(a + 5), em.r8(a + 6)))
        for p, hp in hits.items():
            self.pos[p]["hp"] = hp
        for p in deaths:
            u = self.pos.pop(p)
            u["alive"] = False
        for s, d in moved:
            u = self.pos.pop(s)
            self.pos[d] = u
            u["at"] = d
        self.moves_done = []
        r = em.run(B.PINNED["cave_push"], B.SITES["P"][2], keep)
        assert (r["ebx"], r["esi"], r["edi"], r["ebp"], r["esp"]) == (0x1111, 0x2222, 0x3333, frame, STACK + 0x8000)
        assert em.r32(B.TAB) == 0, "the tag was not cleared"
        assert not self.live, "%d objects not freed" % len(self.live)
        return snap


# ----------------------------------------------------------------- the rules, in Python
def ring_hexes(w, cx, cy):
    out = w.em.alloc(16)
    res = []
    for hn in range(37):
        w.em.run(B.A["CENTERHN"], STUBS + 0xFF00, {"eax": cx, "edx": cy, "ecx": hn}, stack=(STUBS + 0xFF00, out + 4, out))
        x, y = w.em.r32(out), w.em.r32(out + 4)
        res.append((x - (1 << 32) if x >> 31 else x, y - (1 << 32) if y >> 31 else y))
    return res


def model(w, caster, before, after_pos, hits_hp):
    """before: [(unit, x, y, hp)] in table order; after_pos: (x, y) -> unit after the CAs.
    Returns the final (x, y) -> unit."""
    pos = dict(after_pos)
    cpx, cpy = hxtohp(*caster)
    d2 = lambda p: (hxtohp(*p)[0] - cpx) ** 2 + (hxtohp(*p)[1] - cpy) ** 2
    cand = []
    for i, (u, x, y, hp) in enumerate(before):
        if pos.get((x, y)) is u and u["alive"] and u["hp"] < hp:
            cand.append((d2((x, y)), i, u, (x, y)))
    order = sorted(cand, key=lambda c: (-c[0], c[1]))
    for ud, _i, u, p in order:
        nb = ring_hexes(w, *p)[1:7]
        best = max(d2(n) for n in nb)
        if best <= ud:
            continue
        for n in nb:
            if d2(n) != best or not (0 <= n[0] < w.W and 0 <= n[1] < w.H):
                continue
            if n in pos or n in w.flee or (n in w.walls and w.walls[n][1] > 0):
                continue
            if u["walker"] and n in w.bad:
                continue
            del pos[p]
            pos[n] = u
            break
    return pos


def check_moves_kept(w):
    for u in w.by_cu.values():
        assert w.em.r32(u["cu"] + 0x5C) == u["moves"], "moves changed"


def scenarios():
    # 1. a radial line north of the caster: all three damaged, outer first, each one hex out
    w = World()
    C = (12, 10)
    w.flee_obj = w.em.alloc(0x10)
    a, b, c = w.unit(12, 9), w.unit(12, 8), w.unit(12, 7)
    caster = w.unit(*C, side=1)
    snap = w.cast(C, {(12, 9): 15, (12, 8): 15, (12, 7): 15})
    assert len(snap) == 3 and all(s[0] != caster["cu"] for s in snap), "the caster recorded"
    assert (a["at"], b["at"], c["at"]) == ((12, 8), (12, 7), (12, 6)), (a["at"], b["at"], c["at"])
    assert w.moves_done == [((12, 7), (12, 6)), ((12, 8), (12, 7)), ((12, 9), (12, 8))], w.moves_done
    assert caster["at"] == C
    check_moves_kept(w)
    print("  line: outer unit first, each pushed one hex north; the caster not recorded; moves kept")

    # 2. unharmed, dead, moved-away: nobody moves
    w = World()
    w.flee_obj = w.em.alloc(0x10)
    w.unit(*C, side=1)
    un = w.unit(13, 10)
    dead = w.unit(11, 10)
    mv = w.unit(12, 11)
    w.cast(C, {(13, 10): 20, (12, 11): 5}, deaths=[(11, 10)], moved=[((12, 11), (2, 2))])
    assert un["at"] == (13, 10) and mv["at"] == (2, 2) and not w.moves_done
    print("  unharmed, dead and relocated units stay")

    # 3. blocks: wall (standing), gate (standing), unit (undamaged), flee hex, refused terrain;
    #    rubble lets the push through
    for name, setup, moved in (
            ("standing wall", lambda w: w.wall(12, 8, B.WALL, 40), False),
            ("standing gate", lambda w: w.wall(12, 8, B.GATE, 30), False),
            ("wall rubble", lambda w: w.wall(12, 8, B.WALL, 0), True),
            ("gate rubble", lambda w: w.wall(12, 8, B.GATE, 0), True),
            ("an unharmed unit", lambda w: w.unit(12, 8), False),
            ("a flee hex", lambda w: w.flee.add((12, 8)), False),
            ("water for a walker", lambda w: w.bad.add((12, 8)), False)):
        w = World()
        w.flee_obj = w.em.alloc(0x10)
        w.unit(*C, side=1)
        u = w.unit(12, 9)
        setup(w)
        w.cast(C, {(12, 9): 3})
        assert u["at"] == ((12, 8) if moved else (12, 9)), "%s: %r" % (name, u["at"])
    w = World()
    w.flee_obj = w.em.alloc(0x10)
    w.unit(*C, side=1)
    fl = w.unit(12, 9, walker=False)
    w.bad.add((12, 8))
    w.cast(C, {(12, 9): 3})
    assert fl["at"] == (12, 8)
    print("  walls and gates block, rubble does not; a unit, a flee hex and refused terrain block; a flyer crosses")

    # 4. the map edge: a unit whose outward hex is off the level stays
    w = World()
    w.flee_obj = w.em.alloc(0x10)
    w.unit(2, 2, side=1)
    e = w.unit(2, 0)
    w.cast((2, 2), {(2, 0): 1})
    assert e["at"] == (2, 0) and not w.moves_done
    print("  the map edge blocks")

    # 5. a ring-2 hex with two equally outward neighbours: the first is blocked, the second taken
    w = World()
    w.flee_obj = w.em.alloc(0x10)
    w.unit(*C, side=1)
    nbrs = {}
    rings = ring_hexes(w, *C)
    cpx, cpy = hxtohp(*C)
    d2 = lambda p: (hxtohp(*p)[0] - cpx) ** 2 + (hxtohp(*p)[1] - cpy) ** 2
    tie = None
    for p in rings[7:19]:
        nb = ring_hexes(w, *p)[1:7]
        best = max(d2(n) for n in nb)
        tops = [n for n in nb if d2(n) == best]
        if len(tops) == 2:
            tie = (p, tops)
            break
    assert tie, "no ring-2 hex with a tie"
    p, (t1, t2) = tie
    u = w.unit(*p)
    w.wall(*t1, B.WALL, 40)
    w.cast(C, {p: 2})
    assert u["at"] == t2, (p, t1, t2, u["at"])
    print("  a tie: %r -> first choice %r walled, pushed to %r" % (p, t1, t2))


def random_trials(n):
    rnd = random.Random(20261121)
    moved = 0
    for t in range(n):
        w = World(W=rnd.randrange(14, 30), H=rnd.randrange(12, 24))
        w.flee_obj = w.em.alloc(0x10)
        C = (rnd.randrange(0, w.W), rnd.randrange(0, w.H))
        w.unit(*C, side=1)
        ring = [p for p in ring_hexes(w, *C) if 0 <= p[0] < w.W and 0 <= p[1] < w.H]
        area = [(x, y) for x in range(max(0, C[0] - 5), min(w.W, C[0] + 6))
                for y in range(max(0, C[1] - 5), min(w.H, C[1] + 6)) if (x, y) != C]
        for p in rnd.sample(area, min(len(area), rnd.randrange(0, 30))):
            w.unit(*p, hp=rnd.randrange(1, 40), side=rnd.randrange(2), walker=rnd.random() < 0.7,
                   moves=rnd.randrange(0, 20))
        for p in rnd.sample(area, min(len(area), rnd.randrange(0, 10))):
            if p not in w.pos:
                k = rnd.random()
                if k < 0.3:
                    w.wall(*p, rnd.choice((B.WALL, B.GATE)), rnd.choice((0, 0, 20, 40)))
                elif k < 0.5:
                    w.flee.add(p)
                else:
                    w.bad.add(p)
        before = [(w.pos[p], p[0], p[1], w.pos[p]["hp"]) for p in ring[1:] if p in w.pos]
        hits, deaths = {}, []
        for u, x, y, hp in before:
            k = rnd.random()
            if k < 0.15:
                deaths.append((x, y))
            elif k < 0.75:
                hits[(x, y)] = max(0, hp - rnd.randrange(1, 10))
        after = {p: u for p, u in w.pos.items() if p not in deaths}
        w.cast(C, hits, deaths=deaths)                     # hits and deaths land between the caves
        got = dict(w.pos)
        want = model(w, C, before, after, hits)
        assert {p: id(u) for p, u in got.items()} == {p: id(u) for p, u in want.items()}, \
            "trial %d: caves and model disagree" % t
        moved += len(w.moves_done)
        check_moves_kept(w)
    print("  random: %d battles, %d pushes, caves and model agree; every object freed; moves kept" % (n, moved))


def main():
    trials = 3000
    if "--trials" in sys.argv:
        trials = int(sys.argv[sys.argv.index("--trials") + 1])
    print("shockwave_push_emulate -- the caves of build_shockwave_push.py under unicorn")
    scenarios()
    random_trials(trials)
    print("all tests passed")


if __name__ == "__main__":
    main()
