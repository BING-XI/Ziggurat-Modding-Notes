#!/usr/bin/env python
r"""
build_ai_levelup_split.py -- the AI's hero level-up spends the two pools separately: stats from
the attribute pool, then abilities from the skill pool, the abilities chosen by rating and race.
AoWEPACK.dpl.  Owner's ruling 2026-12-16 ("make AI use the new system").

BEFORE
    THero.ExecuteUpgradeHeroAI @0x55787A24 (one caller, ValidateHeroUpgrade's `call` at
    0x55787FBE, AI owners only) looped over one weighted list built from one pool: ATK/DEF/RES/DAM/HP
    (weights 10/25/10/10/10, chassis + bought under 20, HP under 60, no MV), Leadership and Frost
    Bolts (10 each), and Spell Casting (9999 when affordable, else a "save" item of weight 100 that
    ended the loop).  After build_hero_attrpool.py that pool is the skill pool only, so the old
    routine would offer stats against the wrong pool.

THE CHANGE
    0x55787FBE  call ExecuteUpgradeHeroAI  ->  call C_AI (0x558AF200).  The old body stays in place
    as dead code (build_ai_levelup_gates.py still verifies its gates; that script is retired).

    C_AI, two phases, one weighted TDoubleItemList, one synced draw per pick (as vanilla):
    phase 1  pool = GetAttributePoints (build_hero_attrpool.py E_ATTR).  Offer each stat while
             pool >= its price and chassis + bought < its purchase cap:
                 item  stat  weight  cap     price (read from the setter, checked against
                 0     ATK   10      40             UsedSkillPoints: DRIFT aborts)
                 1     DEF   25      40
                 2     RES   10      40
                 3     DAM   10      40
                 4     HP    10      100
                 5     MV     5      80
             Buy one point through the setter with bought + 1.  Leave the phase when the list is
             empty, the bought byte did not move, or after 255 picks.
    phase 2  pool = GetSkillPoints (the skill pool).  Leave when it is <= 0.  For each id in
             AI_WEIGHTS whose weight for this hero's race row is > 0: GetAbility (nil skipped),
             CanExpand (VMT +0xC4), ExpandCost (VMT +0xC8) > 0 and <= pool -> offer it at the
             race weight.  Spell Casting 0x34 keeps vanilla's rule: 9999 when affordable, else the
             save item 0x100 at weight 100, whose pick ends the phase.  Buy through VMT +0x94.
             Leave when the list is empty, the save item is drawn, AbilityCost did not move, or
             after 255 picks.
    Race weight = AI_WEIGHTS[id] * tier(heroskill_races.table()[row*256 + id]), row =
    min(byte [[hero+0x40]+0x20], 15) as build_heroskill_race.py's gate:
        pct 0 -> 0 (never offered to that race), < 20 -> 1, < 50 -> 2, else 5.
    AI_WEIGHTS = max(1, round(rating * 4)) for the 115 offered abilities with a rating above 0
    in Zig notes/14-ability-ratings.md and a level-up price (2026-12-16).  Walking, Strike and the
    seven terrain concealments have no rating and are never picked.

    Data in the cave: IDS (one byte per id) and WT (16 rows x len(IDS) bytes, the race weights).

RNG    P1 SYNCED DRAW, as vanilla: per pick `RandSeed := TAoWHSMap.Random(map, 0xFFFFFF)`, then
       TDoubleItemList.RandomChanceItemB.  The routine runs inside ValidateHeroUpgrade on every peer
       for an AI-owned hero (the same call vanilla's routine had); the number of draws per level-up
       changes, the generator does not.  rng_audit.py --owners attributes the two Random calls here.
PIC    one call/pop anchor (ebp) for the map variable 0x558FA040, AoWHSSet 0x558FA044, the
       RandSeed import 0x558FB720, the TDoubleItemList class import 0x558FC938 and the two tables.
       No .reloc, no BSS.

COUPLINGS (forward hazards)
    * Calls build_hero_attrpool.py's E_ATTR (0x558AF008) and E_ABCOST (0x558AF000): apply that
      first (--apply refuses without it); undo this before undoing it.
    * build_heroskill_keep.py's context check accepts either target of 0x55787FBE (vanilla's
      routine or C_AI); a third target makes it abort.
    * heroskill_races.table() is baked in: after a change to heroskill_races.json, re-run this
      script's --apply as well as build_heroskill_race.py's (the dry run shows MIXED until then).
    * A new offered ability is never picked until it has a rating and a line in AI_WEIGHTS; the dry
      run lists offered ids that have none.
    * Re-pricing a stat: the setters and UsedSkillPoints must agree (DRIFT aborts); re-apply this.

Record: Zig notes/01-combat-maths.md §5, "Two pools".

    python build_scripts/build_ai_levelup_split.py            dry run + state
    python build_scripts/build_ai_levelup_split.py --dis      ... and disassemble
    python build_scripts/build_ai_levelup_split.py --apply
    python build_scripts/build_ai_levelup_split.py --undo
"""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aowepack_patch as P

SLOT = (0x558AF200, 0x558AFDA0)     # 0x558AFDA0..0x558AFFFF: build_attrpool_labels.py
C_AI = 0x558AF200
HOOK = 0x55787FBE              # ValidateHeroUpgrade: call ExecuteUpgradeHeroAI (EAX = hero)
F_OLDAI = 0x55787A24

E_ABCOST, E_ATTR = 0x558AF000, 0x558AF008     # build_hero_attrpool.py
F_GSP = 0x557875C4             # THero.GetSkillPoints (the skill pool)
F_GETAB = 0x557501C0           # TAbilityList.GetAbility(eax=list, edx=id)
F_CREATE = 0x557010A8          # TObject.Create(eax=class, dl=1)
F_FREE = 0x557010B8            # TObject.Free
F_CLEAR = 0x55702FD4           # TDoubleItemList.Clear
F_ADDAB = 0x55702FCC           # TDoubleItemList.AddAB(eax=list, edx=item, ecx=weight)
F_RCHANCE = 0x5570300C         # TDoubleItemList.RandomChanceItemB(eax=list, edx=0) -> index
F_GET = 0x55702FE4             # TDoubleItemList.Get(eax=list, edx=index, ecx=&out)
F_RANDOM = 0x5577827C          # TAoWHSMap.Random(eax=map, edx=n) -- SYNCED
V_MAP = 0x558FA040             # AoWHSMap
V_HSSET = 0x558FA044           # AoWHSSet
I_RANDSEED = 0x558FB720        # import: &System.RandSeed
I_DILIST = 0x558FC938          # import: TDoubleItemList class
SC, SAVE = 0x34, 0x100
MAXIT = 255

F_USEDSP = 0x55786CC8
# item, name, setter, bought byte, weight
STATS = [(0, "ATK", 0x557877BC, 0x6A, 10), (1, "DEF", 0x55787808, 0x6B, 25),
         (2, "RES", 0x55787938, 0x6F, 10), (3, "DAM", 0x55787854, 0x6C, 10),
         (4, "HP", 0x557878A0, 0x6D, 10), (5, "MV", 0x557878EC, 0x6E, 5)]

# max(1, round(rating * 4)), Zig notes/14-ability-ratings.md, offered abilities with a price.
AI_WEIGHTS = {
    0x01: 20, 0x02: 6, 0x03: 4, 0x04: 4, 0x05: 6, 0x06: 16, 0x07: 10, 0x08: 10, 0x09: 8,
    0x0A: 8, 0x0B: 8, 0x0C: 8, 0x0E: 10, 0x0F: 16, 0x10: 12, 0x11: 8, 0x12: 12, 0x13: 10,
    0x14: 6, 0x16: 14, 0x18: 14, 0x19: 10, 0x1B: 12, 0x1C: 14, 0x1D: 8, 0x1E: 12, 0x1F: 12,
    0x20: 10, 0x21: 12, 0x23: 18, 0x24: 6, 0x25: 8, 0x26: 8, 0x27: 6, 0x28: 12, 0x29: 6,
    0x2A: 4, 0x2C: 16, 0x2D: 16, 0x2E: 12, 0x2F: 8, 0x31: 10, 0x33: 12, 0x34: 10, 0x36: 16,
    0x37: 12, 0x39: 14, 0x3A: 10, 0x3B: 16, 0x3D: 10, 0x3E: 12, 0x40: 2, 0x42: 8, 0x43: 10,
    0x44: 2, 0x45: 2, 0x46: 6, 0x47: 6, 0x48: 6, 0x49: 6, 0x4A: 6, 0x4B: 8, 0x4C: 6, 0x4D: 20,
    0x52: 14, 0x56: 16, 0x57: 16, 0x58: 16, 0x59: 16, 0x5A: 16, 0x69: 8, 0x6D: 2, 0x6F: 14,
    0x70: 10, 0x71: 10, 0x72: 12, 0x73: 16, 0x74: 10, 0x75: 6, 0x76: 14, 0x77: 12, 0x78: 12,
    0x79: 14, 0x7A: 12, 0x7B: 12, 0x7C: 12, 0x91: 2, 0x92: 10, 0x93: 10, 0x94: 8, 0xAB: 6,
    0xAC: 6, 0xAD: 6, 0xAE: 6, 0xAF: 6, 0xB0: 6, 0xB1: 16, 0xBD: 10, 0xBE: 16, 0xBF: 14,
    0xC0: 2, 0xC1: 14, 0xC2: 4, 0xC4: 10, 0xC5: 10, 0xC6: 14, 0xC7: 6, 0xC8: 16, 0xC9: 8,
    0xCA: 8, 0xCB: 20, 0xCD: 4, 0xCE: 4, 0xCF: 16, 0xD0: 16,
}
ROWS = 16


def tier(pct):
    return 0 if pct == 0 else 1 if pct < 20 else 2 if pct < 50 else 5


def tables():
    import heroskill_races as H
    t = H.table()
    ids = sorted(AI_WEIGHTS)
    wt = bytearray()
    for row in range(ROWS):
        for a in ids:
            wt.append(AI_WEIGHTS[a] * tier(t[row * 256 + a]))
    assert max(wt) <= 255
    missing = [a for a in H.offered_ids() if a not in AI_WEIGHTS]
    return bytes(ids), bytes(wt), missing


def read_stats(d):
    """(price, cap, chassis offset) per stat from its setter; the price must equal the
    UsedSkillPoints multiplier (MV: the multiplier in the 0x5580C800 pricer)."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)

    def dis(va, n):
        o = P.va2off(d, va)
        return list(md.disasm(bytes(d[o:o + n]), va))

    used = {}
    ins = [i for i in dis(F_USEDSP, 0x3A) if i.mnemonic != "nop"]
    for a, b in zip(ins, ins[1:]):
        if a.mnemonic == "movsx" and "[esi + 0x" in a.op_str and b.mnemonic == "imul":
            used[int(a.op_str.split("+ ")[1].rstrip("]"), 16)] = int(b.op_str.split(", ")[-1], 0)
        if a.mnemonic == "call":
            p = dis(int(a.op_str, 16), 8)
            used[int(p[0].op_str.split("+ ")[1].rstrip("]"), 16)] = int(p[1].op_str.split(", ")[-1], 0)
    out = {}
    for item, name, setter, bought, _w in STATS:
        ins = dis(setter, 0x4A)
        cap = [int(i.op_str.split(", ")[1], 0) for i in ins if i.mnemonic == "cmp" and i.op_str.startswith("edx, 0x")]
        sub = [int(i.op_str.split(", ")[1], 0) for i in ins if i.mnemonic == "sub" and i.op_str.startswith("eax, ")]
        chs = [int(i.op_str.split("+ ")[1].rstrip("]"), 16) for i in ins
               if i.mnemonic == "mov" and i.op_str.startswith("al, byte ptr [eax + ")]
        inc = [i for i in ins if i.mnemonic == "inc" and ("+ 0x%x]" % bought) in i.op_str]
        if not (len(cap) == len(sub) == len(chs) == 1 and inc):
            sys.exit("ABORT: setter %s @%08X does not have the expected shape" % (name, setter))
        if used.get(bought) != sub[0]:
            sys.exit("ABORT: DRIFT -- %s costs %d in its setter but %s in UsedSkillPoints"
                     % (name, sub[0], used.get(bought)))
        out[item] = (sub[0], cap[0], chs[0])
    return out


def source(anc, stats, ids_va, wt_va, n):
    def draw(tag):
        return """
            mov edx, 0xffffff
            mov eax, dword ptr [ebp + {map}]
            call {rnd}
            mov edx, dword ptr [ebp + {seed}]
            mov dword ptr [edx], eax
            xor edx, edx
            mov eax, edi
            call {rch}
            mov dword ptr [esp], eax
            lea ecx, [esp + 4]
            mov edx, dword ptr [esp]
            mov eax, edi
            call {get}
            mov eax, dword ptr [esp + 4]
        """.format(map=hex(V_MAP - anc), rnd=hex(F_RANDOM), seed=hex(I_RANDSEED - anc),
                   rch=hex(F_RCHANCE), get=hex(F_GET))

    s = """
        pop ebp
        mov dl, 1
        mov eax, dword ptr [ebp + {cls}]
        call {create}
        mov edi, eax
        mov eax, dword ptr [ebx + 0x40]
        movzx eax, byte ptr [eax + 0x20]
        cmp eax, 15
        jbe row_ok
        mov eax, 15
      row_ok:
        imul eax, eax, {n}
        mov dword ptr [esp + 0x18], eax
        mov dword ptr [esp + 0x14], 0
      p1:
        inc dword ptr [esp + 0x14]
        cmp dword ptr [esp + 0x14], {maxit}
        ja p2
        mov eax, edi
        call {clear}
        mov eax, ebx
        call {attr}
        mov esi, eax
    """.format(cls=hex(I_DILIST - anc), create=hex(F_CREATE), n=n, maxit=MAXIT,
               clear=hex(F_CLEAR), attr=hex(E_ATTR))
    for item, name, setter, bought, w in STATS:
        price, cap, chs = stats[item]
        s += """
            cmp esi, {price}
            jl s{k}
            movsx eax, byte ptr [ebx + {bought}]
            mov edx, dword ptr [ebx + 0x40]
            movsx edx, byte ptr [edx + {chs}]
            add eax, edx
            cmp eax, {cap}
            jge s{k}
            mov ecx, {w}
            mov edx, {k}
            mov eax, edi
            call {add}
          s{k}:
        """.format(price=price, k=item, bought=hex(bought), chs=hex(chs), cap=cap, w=w,
                   add=hex(F_ADDAB))
    s += """
        cmp dword ptr [edi + 8], 0
        je p2
    """ + draw("p1")
    for item, name, setter, bought, w in STATS:
        s += """
            cmp eax, {k}
            jne d{k}
            movsx eax, byte ptr [ebx + {bought}]
            mov dword ptr [esp + 0x28], eax
            mov dl, byte ptr [ebx + {bought}]
            inc edx
            mov eax, ebx
            call {setter}
            movsx eax, byte ptr [ebx + {bought}]
            cmp eax, dword ptr [esp + 0x28]
            je p2
            jmp p1
          d{k}:
        """.format(k=item, bought=hex(bought), setter=hex(setter))
    s += """
        jmp p2
      p2:
        mov dword ptr [esp + 0x14], 0
      p2l:
        inc dword ptr [esp + 0x14]
        cmp dword ptr [esp + 0x14], {maxit}
        ja done
        mov eax, edi
        call {clear}
        mov eax, ebx
        call {gsp}
        mov esi, eax
        test esi, esi
        jle done
        mov dword ptr [esp + 0x1c], 0
      idl:
        mov ecx, dword ptr [esp + 0x1c]
        cmp ecx, {n}
        jge ids_done
        mov eax, dword ptr [esp + 0x18]
        add eax, ecx
        movzx eax, byte ptr [ebp + eax + {wt}]
        test eax, eax
        je idnext
        mov dword ptr [esp + 0x20], eax
        movzx edx, byte ptr [ebp + ecx + {ids}]
        mov dword ptr [esp + 0x24], edx
        mov eax, dword ptr [ebp + {hsset}]
        mov eax, dword ptr [eax + 0x80]
        call {getab}
        test eax, eax
        je idnext
        mov dword ptr [esp + 0x28], eax
        mov edx, ebx
        mov ecx, dword ptr [eax]
        call dword ptr [ecx + 0xc4]
        test al, al
        je idnext
        mov eax, dword ptr [esp + 0x28]
        mov edx, ebx
        mov ecx, dword ptr [eax]
        call dword ptr [ecx + 0xc8]
        test eax, eax
        jle idnext
        cmp dword ptr [esp + 0x24], {sc}
        jne not_sc
        cmp esi, eax
        jl sc_save
        mov ecx, 9999
        mov edx, {sc}
        jmp add_it
      sc_save:
        mov ecx, 100
        mov edx, {save}
        jmp add_it
      not_sc:
        cmp esi, eax
        jl idnext
        mov ecx, dword ptr [esp + 0x20]
        mov edx, dword ptr [esp + 0x24]
      add_it:
        mov eax, edi
        call {add}
      idnext:
        inc dword ptr [esp + 0x1c]
        jmp idl
      ids_done:
        cmp dword ptr [edi + 8], 0
        je done
    """.format(maxit=MAXIT, clear=hex(F_CLEAR), gsp=hex(F_GSP), n=n, wt=hex(wt_va - anc),
               ids=hex(ids_va - anc), hsset=hex(V_HSSET - anc), getab=hex(F_GETAB), sc=hex(SC),
               save=hex(SAVE), add=hex(F_ADDAB)) + draw("p2") + """
        cmp eax, {save}
        je done
        mov dword ptr [esp + 0x24], eax
        mov eax, ebx
        call {abcost}
        mov dword ptr [esp + 0x28], eax
        mov edx, dword ptr [esp + 0x24]
        mov eax, ebx
        mov ecx, dword ptr [eax]
        call dword ptr [ecx + 0x94]
        mov eax, ebx
        call {abcost}
        cmp eax, dword ptr [esp + 0x28]
        je done
        jmp p2l
      done:
        mov eax, edi
        call {free}
        add esp, 0x2c
        pop ebp
        pop edi
        pop esi
        pop ebx
        ret
    """.format(save=hex(SAVE), abcost=hex(E_ABCOST), free=hex(F_FREE))
    return s


def build(d):
    stats = read_stats(d)
    ids, wt, missing = tables()
    head = P.asm("push ebx; push esi; push edi; push ebp; sub esp, 0x2c; mov ebx, eax", C_AI)
    anc = C_AI + len(head) + 5
    call = P.asm("call 0x%x" % anc, C_AI + len(head))
    ids_va = wt_va = C_AI + 0x800        # placeholder far enough for disp32 everywhere
    for _ in range(4):
        code = head + call + P.asm(source(anc, stats, ids_va, wt_va, len(ids)), anc)
        new_ids = (C_AI + len(code) + 15) & ~15
        new_wt = new_ids + len(ids)
        if (new_ids, new_wt) == (ids_va, wt_va):
            break
        ids_va, wt_va = new_ids, new_wt
    else:
        sys.exit("ABORT: layout did not converge")
    blob = code + b"\xCC" * (ids_va - C_AI - len(code)) + ids + wt
    hooks = [(HOOK, b"\xE8" + struct.pack("<i", F_OLDAI - (HOOK + 5)),
              b"\xE8" + struct.pack("<i", C_AI - (HOOK + 5)))]
    return hooks, [("c_ai", C_AI, blob)], stats, len(code), ids, wt, missing


def assert_pic(blob, va, ncode):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from capstone.x86 import X86_OP_IMM, X86_OP_MEM
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    seen = 0
    for i in md.disasm(blob[:ncode], va):
        seen += len(i.bytes)
        rel = i.mnemonic == "call" or i.mnemonic.startswith("j")
        for op in i.operands:
            if op.type == X86_OP_MEM and op.mem.base == 0 and op.mem.index == 0:
                sys.exit("ABORT: absolute memory operand at %08X" % i.address)
            if op.type == X86_OP_IMM and not rel and 0x55700000 <= (op.imm & 0xFFFFFFFF) < 0x55A00000:
                sys.exit("ABORT: image-VA immediate at %08X" % i.address)
    if seen != ncode:
        sys.exit("ABORT: the code does not disassemble cleanly")


def main():
    d = open(P.TARGET, "rb").read()
    hooks, caves, stats, ncode, ids, wt, missing = build(d)
    _n, va, blob = caves[0]
    assert_pic(blob, va, ncode)
    for item, name, *_ in STATS:
        print("  %-3s price %d cap %d chassis +0x%X" % ((name,) + stats[item]))
    print("  code %d B, ids %d, weights %d B, cave %d B (slot %d B)"
          % (ncode, len(ids), len(wt), len(blob), SLOT[1] - SLOT[0]))
    for row, rname in ((0, "Human"), (11, "Undead"), (15, "Raceless")):
        r = wt[row * len(ids):(row + 1) * len(ids)]
        print("  row %-2d %-8s %3d abilities offered, total weight %d"
              % (row, rname, sum(1 for x in r if x), sum(r)))
    print("  offered abilities without an AI weight: %s"
          % (", ".join("0x%02X" % a for a in missing) or "none"))
    if "--apply" in sys.argv[1:]:
        import build_hero_attrpool as A
        for name, cva, cblob in A.build()[1]:
            o = P.va2off(d, cva)
            if d[o:o + len(cblob)] != cblob:
                sys.exit("ABORT: build_hero_attrpool.py is not installed (%s); apply it first" % name)
    if "--dis" in sys.argv[1:]:
        P.show([("c_ai code", va, blob[:ncode])])
        sys.argv.remove("--dis")
    P.run("build_ai_levelup_split", hooks, caves, SLOT, [])


if __name__ == "__main__":
    main()
