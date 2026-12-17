#!/usr/bin/env python
r"""
build_hero_attrpool.py -- heroes get two pools: skill points (abilities) and attribute points
(ATK/DEF/DAM/RES/HP/MV).  AoWEPACK.dpl.  Owner's design, 2026-12-16.

BEFORE
    One derived pool.  THero.GetSkillPoints @0x557875C4 =
        cache*10 + 10 - UsedSkillPoints(hero) - [hero+0x50]     (map arm; the no-map arm omits +0x50)
    UsedSkillPoints @0x55786CC8 prices the bought stats (ATK 3, DEF 6, DAM 4, RES 2, HP 2, MV 3 via
    0x5580C800) and then loops over the hero's abilities (0x55786D02..0x55786D75): each one's
    GetSkillPoints (VMT +0x80) minus the chassis's own copy's.  No balance is stored anywhere.

THE CHANGE (both pools grow by 10 a level; no save, PBEM or .ahl format change)
    skill pool     = cache*10 + 10 - AbilityCost(hero) - [hero+0x50]   (GetSkillPoints, retargeted)
    attribute pool = cache*10 + 10 - (UsedSkillPoints(hero) - AbilityCost(hero))
    Prices are unchanged and still live in two copies: the imuls in UsedSkillPoints and the
    `sub eax,N / cmp eax,N` inside each setter.  The stat cost is derived from UsedSkillPoints, so
    this script holds no price.

    Pinned entries (jmp table, stride 8; other scripts and the exe halves call these):
        E_ABCOST   0x558AF000   AbilityCost(eax=hero)          the ability loop, copied
        E_ATTR     0x558AF008   GetAttributePoints(eax=hero)
        E_ATTRMAX  0x558AF010   GetAttributePointsMax(eax=hero) = cache*10 + 10
        E_MIN      0x558AF018   min(skill pool, attribute pool)
        E_MAX      0x558AF020   max(skill pool, attribute pool)
        E_ANY      0x558AF028   skill pool OR attribute pool (nonzero iff either is)
    Routines from 0x558AF040.  PIC: one `call/pop` anchor in AbilityCost for the AoWHSSet global
    [0x558FA044]; everything else is rel32.  No .reloc, no BSS.

    Hooks, all rel32 call retargets (5 B, nothing displaced):
        0x557875DD, 0x557875FA   GetSkillPoints' two `call UsedSkillPoints`   -> E_ABCOST
        0x557877E6 ATK, 0x55787832 DEF, 0x5578787E DAM, 0x557878CA HP, 0x55787916 MV,
        0x55787962 RES           the setters' `call GetSkillPoints`           -> E_ATTR
        0x55787785               THero.SetLevel (lower only while >= 10)       -> E_MIN
        0x55751D55               TPlayer.Validate ("points not assigned")      -> E_ANY

    Who now sees which pool:
        skill pool      every ability check (level-up dialog 0x004470BA, leader setup 0x00416542,
                        editor 0x004151CF), the readouts (build_attrpool_labels.py adds the
                        attribute figure beside them), the AI's ability phase
        attribute pool  every stat purchase: dialog, THeroUpgradeTE.Execute on every peer,
                        TLeaderSetupWin, the editor's spinners, the AI, THero.Loaded

    RNG: none drawn, added or moved.

COUPLINGS (forward hazards)
    build_hero_turn1_upgrade.py v5 calls E_MAX; build_heroskill_keep.py calls E_ABCOST;
    build_ai_levelup_split.py calls E_ATTR / E_ABCOST; build_attrpool_labels.py calls E_ATTR /
    E_ATTRMAX from its DLL cave, which AoWz.exe and AoWzEd.exe reach through the rebase delta.  Undo those first: --undo refuses while any rel32 from outside this slot lands in
    it, or while either exe holds a call into it.

Record: Zig notes/01-combat-maths.md §5, "Two pools".

    python build_scripts/build_hero_attrpool.py            dry run + state
    python build_scripts/build_hero_attrpool.py --dis      ... and disassemble the caves
    python build_scripts/build_hero_attrpool.py --apply
    python build_scripts/build_hero_attrpool.py --undo
"""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aowepack_patch as P

SLOT = (0x558AF000, 0x558AF000 + 0x200)   # build_ai_levelup_split.py follows
E_ABCOST, E_ATTR, E_ATTRMAX, E_MIN, E_MAX, E_ANY = (0x558AF000 + 8 * i for i in range(6))
ENTRIES = [E_ABCOST, E_ATTR, E_ATTRMAX, E_MIN, E_MAX, E_ANY]
ROUTINES = 0x558AF040

F_USEDSP = 0x55786CC8          # THero.UsedSkillPoints
F_GSP = 0x557875C4             # THero.GetSkillPoints (the skill pool once installed)
F_GETAB = 0x557501C0           # TAbilityList.GetAbility(eax=list, edx=id)
G_HSSET = 0x558FA044           # AoWHSSet global
LOOP = (0x55786D02, 0x55786D75)  # UsedSkillPoints' ability loop, copied into AbilityCost

TO_ABCOST = [0x557875DD, 0x557875FA]
TO_ATTR = [0x557877E6, 0x55787832, 0x5578787E, 0x557878CA, 0x55787916, 0x55787962]
TO_MIN = [0x55787785]
TO_ANY = [0x55751D55]
MAP_VAR = 0x558FA040           # the exes reach DLL entries as [their IAT slot] - MAP_VAR + E
EXES = ["AoWz.exe", "AoWzEd.exe"]


def call(src, dst):
    return b"\xE8" + struct.pack("<i", dst - (src + 5))


def routines():
    """[(name, va, blob)] for the routines, laid out from ROUTINES, 16-aligned."""
    out, va = [], ROUTINES

    def place(name, build):
        nonlocal va
        blob = build(va)
        out.append((name, va, blob))
        addr[name] = va
        va = (va + len(blob) + 15) & ~15

    addr = {}

    def abcost(va):
        head = P.asm("push ebx; push esi; push edi; push ebp; mov esi, eax; xor edi, edi", va)
        anc = va + len(head) + 5
        body = P.asm("call 0x%x" % anc, va + len(head))
        src = """
            pop ebp
            mov eax, esi
            mov edx, dword ptr [eax]
            call dword ptr [edx + 0x54]
            mov ebx, eax
            dec ebx
            cmp ebx, 0
            jl done
          next_id:
            mov edx, ebx
            mov eax, esi
            mov ecx, dword ptr [eax]
            call dword ptr [ecx + 0x4c]
            test al, al
            je skip
            mov eax, dword ptr [ebp + {g}]
            mov eax, dword ptr [eax + 0x80]
            mov edx, ebx
            call {getab}
            mov edx, esi
            mov ecx, dword ptr [eax]
            call dword ptr [ecx + 0x80]
            add edi, eax
            mov eax, dword ptr [esi + 0x40]
            mov eax, dword ptr [eax + 0x2c]
            mov edx, ebx
            mov ecx, dword ptr [eax]
            call dword ptr [ecx + 0x4c]
            test al, al
            je skip
            mov eax, dword ptr [ebp + {g}]
            mov eax, dword ptr [eax + 0x80]
            mov edx, ebx
            call {getab}
            mov edx, dword ptr [esi + 0x40]
            mov edx, dword ptr [edx + 0x2c]
            mov ecx, dword ptr [eax]
            call dword ptr [ecx + 0x80]
            sub edi, eax
          skip:
            dec ebx
            cmp ebx, -1
            jne next_id
          done:
            mov eax, edi
            pop ebp
            pop edi
            pop esi
            pop ebx
            ret
        """.format(g=hex(G_HSSET - anc), getab=hex(F_GETAB))
        return head + body + P.asm(src, anc)

    def attr(va):
        return P.asm("""
            push ebx
            push esi
            mov ebx, eax
            call {used}
            mov esi, eax
            mov eax, ebx
            call {abcost}
            sub esi, eax
            xor eax, eax
            mov al, byte ptr [ebx + 0x4c]
            add eax, eax
            lea eax, [eax + eax*4]
            add eax, 0xa
            sub eax, esi
            pop esi
            pop ebx
            ret
        """.format(used=hex(F_USEDSP), abcost=hex(addr["abcost"])), va)

    def attrmax(va):
        return P.asm("""
            xor edx, edx
            mov dl, byte ptr [eax + 0x4c]
            add edx, edx
            lea edx, [edx + edx*4]
            add edx, 0xa
            mov eax, edx
            ret
        """, va)

    def pools(op):
        def build(va):
            return P.asm("""
                push ebx
                push esi
                mov ebx, eax
                call {gsp}
                mov esi, eax
                mov eax, ebx
                call {attr}
                {op}
                pop esi
                pop ebx
                ret
            """.format(gsp=hex(F_GSP), attr=hex(addr["attr"]), op=op), va)
        return build

    place("abcost", abcost)
    place("attr", attr)
    place("attrmax", attrmax)
    place("pmin", pools("cmp esi, eax; jge fin; mov eax, esi; fin:"))
    place("pmax", pools("cmp esi, eax; jle fin; mov eax, esi; fin:"))
    place("pany", pools("or eax, esi"))
    return out, addr


def build():
    rs, addr = routines()
    table = b""
    for e, name in zip(ENTRIES, ["abcost", "attr", "attrmax", "pmin", "pmax", "pany"]):
        j = b"\xE9" + struct.pack("<i", addr[name] - (e + 5))
        table += j + b"\xCC" * (8 - len(j))
    caves = [("entries", SLOT[0], table)] + rs
    hooks = []
    for sites, dst in ((TO_ABCOST, E_ABCOST), (TO_ATTR, E_ATTR), (TO_MIN, E_MIN), (TO_ANY, E_ANY)):
        old = F_USEDSP if dst == E_ABCOST else F_GSP
        for va in sites:
            hooks.append((va, call(va, old), call(va, dst)))
    return hooks, caves, addr


def norm(code, va, glob_ok):
    """Instruction list with jump targets as instruction indices, for a structural compare."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va))
    idx = {i.address: k for k, i in enumerate(ins)}
    out = []
    for i in ins:
        ops = i.op_str
        if i.mnemonic.startswith("j"):
            t = int(ops, 16)
            ops = "->%s" % idx.get(t, "out")
        ops = glob_ok(ops)
        out.append("%s %s" % (i.mnemonic, ops))
    return out


def check_loop(d, caves):
    """The cave's loop must be the original loop instruction for instruction, the AoWHSSet load
    aside (absolute there, anchor-relative here)."""
    o = P.va2off(d, LOOP[0])
    orig = norm(bytes(d[o:o + LOOP[1] - LOOP[0]]), LOOP[0],
                lambda s: s.replace("dword ptr [0x558fa044]", "G"))
    _n, va, blob = [c for c in caves if c[0] == "abcost"][0]
    import re
    mine = norm(blob, va, lambda s: re.sub(r"dword ptr \[ebp [+-] 0x[0-9a-f]+\]", "G", s))
    # mine: 6 prologue instructions + call + pop + loop + 6-instruction epilogue
    start = mine.index("mov eax, esi")
    body = mine[start:start + len(orig)]
    # jump targets differ by the prologue's offset; compare as relative indices
    def rel(lst, base):
        out = []
        for k, s in enumerate(lst):
            if "->" in s and not s.endswith("out"):
                m, t = s.split("->")
                s = "%s->%+d" % (m, int(t) - base - k)
            out.append(s)
        return out
    a, b = rel(orig, 0), rel(body, start)
    # the original's `jl` exits to 0x55786D75 (= out); in the cave it lands on `done`, one past the loop
    b = [s if not (s.startswith("jl ") and k == 6) else "jl ->out" for k, s in enumerate(b)]
    if a != b:
        for x, y in zip(a, b):
            print("   %-40s | %s%s" % (x, y, "" if x == y else "   <-- differs"))
        sys.exit("ABORT: AbilityCost's loop is not the original's")
    print("  AbilityCost loop == UsedSkillPoints' loop 0x%08X..0x%08X (%d instructions)"
          % (LOOP[0], LOOP[1], len(a)))


def exe_users():
    """Exe caves reach the entries as [IAT] - MAP_VAR + E: look for those displacements."""
    hits = []
    for exe in EXES:
        path = os.path.join(P.GAME, exe)
        if not os.path.exists(path):
            continue
        data = open(path, "rb").read()
        for e in ENTRIES:
            if struct.pack("<i", e - MAP_VAR) in data:
                hits.append("%s -> %08X" % (exe, e))
    return hits


def main():
    hooks, caves, addr = build()
    d = open(P.TARGET, "rb").read()
    check_loop(d, caves)
    for name, va in sorted(addr.items(), key=lambda x: x[1]):
        print("  routine %-8s %08X" % (name, va))
    lo, hi = SLOT
    ours = {va for va, _v, _n in hooks}
    foreign = [s for s in P.rel32_into(d, lo - 1, hi) if not (lo <= s < hi) and s not in ours]
    users = exe_users()
    print("  callers from outside: %s" % (", ".join("%08X" % s for s in foreign) or "none"))
    print("  exe callers: %s" % (", ".join(users) or "none"))
    if "--undo" in sys.argv[1:] and (foreign or users):
        sys.exit("ABORT: undo the scripts that call into %08X-%08X first" % SLOT)
    P.run("build_hero_attrpool", hooks, caves, SLOT, [])


if __name__ == "__main__":
    main()
