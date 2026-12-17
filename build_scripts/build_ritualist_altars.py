#!/usr/bin/env python
r"""
build_ritualist_altars.py -- Ritualist speeds altars.  AoWEPACK.dpl.

THE RULE (owner, 2026-11-21: "the Ritualist ability giving a 50% chance for an altar structure's
cooldown to progress 2 turns instead of 1, if the remaining cooldown is long enough to accommodate
it"; his rulings the same day on where, how many and which)
  * Each day an altar is still recharging, it gets one 50 % roll when the army standing on it
    belongs to the altar's owner and holds at least one unit or hero with Ritualist (ability 0xAF,
    item-aware: TUnit/THero VMT +0x148 GetAbilityEnabled, the test build_caster_cost.py uses).
    Several Ritualists still roll once.
  * On the roll's 0 the charge counter advances 2 instead of 1, provided at least 2 days remain
    (recharge - counter >= 2).  With 1 day left, the day is an ordinary +1 and no roll is made.
  * All six altars: Fire, Ice, Lightning, Life, Death, Pestilence.  Their VMTs (and TAltar's own) all
    hold TAltar.NewDay in slot +0x174, so one hook covers them.  The Blood Shrine that Imbue Altar
    places has no recharge and is untouched.
  * This replaces AoWx 1.37.420's rule (a Dispel Magic unit on an altar cuts its recharge by its
    Dispel level; Inioch's patch_dispel_nodes_altars_v1.py).  Nothing of that was ported.

BEFORE  TAltar.NewDay @0x557CF1E0 (vanilla body; slot +0x174 of every altar VMT):
    557CF1EE  call [edx+0x22C]          ; GetRechargeDays -> AL (live: 5, an unowned hand edit, was 10)
    557CF1F4  cmp  al, [ebx+0x41]       ; the charge counter (TAltar.ReadWrite streams it)
    557CF1F7  je   557CF1FC
    557CF1F9  inc  byte [ebx+0x41]
    557CF1FC  pop  ebx / ret

HOOK (pre-hook bytes are vanilla's; --undo restores them)
    0x557CF1F4  `cmp al,[ebx+0x41] / je 557CF1FC` (5 B) -> jmp E_ND
  The rest of NewDay (inc, pop, ret) stays and is where the cave returns:
    charged (AL == counter)          -> 0x557CF1FC, vanilla's skip
    otherwise                        -> 0x557CF1F9, vanilla's inc, after an optional extra inc

CAVE  0x558E6400 (slot 0x558E6400-0x558E67FF, exclusive; reserved 2026-11-21 for this feature).
  E_ND at +0 (EBX = the altar, AL = its recharge days):
    remaining = AL - counter (signed; a counter past the recharge, e.g. from a save made before the
    5-day edit, keeps vanilla's plain inc); remaining >= 2 and ritualist(altar) -> rng_sync(2);
    0 -> inc [ebx+0x41] once here, then vanilla's inc.
  ritualist(EAX = altar) -> AL: the altar's map field [altar+4] (the one TStructure.GetPlayer reads)
    -> TAoWMapField.GetArmyHS 0x55771EB0 -> [hs+0x1C] the army; its owner byte [army+0x12] must equal
    the altar's [altar+0x30]; then each unit (army VMT +0x54 count, TUnitList.GetUnit 0x5578309C)
    until one answers GetAbilityEnabled(0xAF).  Preserves ESI/EDI/EBP; nil field, HS, army or unit
    -> no.
  PIC: rel32 branches and calls only; no absolute reference, no anchor.

RNG: P1 SYNCED DRAW through build_rng_lockstep.py's rng_sync stub (0x55827000 -> TAoWHSMap.Random).
  Host TAltar.NewDay draws nothing; its sibling in the same VMT slot (+0x174, TStructure.NewDay),
  City.TCity.NewDay, is in the SYNC list, so the day-start structure pass is synchronised.  The
  subject (the counter) is replicated state, and every gate before the draw is replicated state
  (counter, recharge, the army on the hex, its owner and abilities), so every peer draws the same
  number of times.  Not combat: no raw seed to save.

Couplings
  * build_rng_lockstep.py's rng_sync stub (0x55827000) is called from here.
  * The 5-day recharge (GetRechargeDays 0x557CF1BD = 5) and 100 mana per day short (TargetMana's imul
    0x557CF1DB = 0x64) are hand edits with no owning script; this cave reads the recharge through the
    VMT, so it follows any re-tune.
  * The Ritualist card (Ability.pfs record 185) is build_pfs_typos.py's; the manual line is
    build_ziggurat_manual.py's Ritualist entry and manual_data.json's "Altar Recharge Time" note.

Proved (2026-11-21):
  * --emulate: 4320 cases against a model; a mutant without the hook, with another ability id, with
    `remaining >= 1` or without the owner test each fails it.
  * In a hidden test copy (Cold Fusion, AoWEPACK rebased to 0x00810000 under Wine): the four Ice
    altars tick +1 a day through the cave over 20 test days, no error window.  The day message (0x20020001,
    TStructure.MsgProc -> slot +0x174) reaches a structure through the field at [+4]: an altar whose
    [+4] is pointed at another field gets no tick at all, so a test must move an army onto the
    altar, not the altar's field pointer onto an army.
  * On a memory snapshot of that running game, the cave with the real field, army, units and engine
    code (only rng_sync stubbed): Ritualist on a unit of the owner's army -> roll 0 gives +2, roll 1
    gives +1, one draw each; 1 day left, no Ritualist, another owner or a charged altar -> no draw.
    A unit holds 0xAF only if its ability set is long enough ([unit+0xC] > 0xAF), as for any ability.
  * --undo round-trips byte-identically on a scratch copy (154 bytes, all in the hook and the slot).
Unproven: the roll's synced draw inside a live day pass (no army of an altar's owner stood on an
altar in the test games).  The same message pass makes vanilla's own synced draws on day 1
(TCity.NewDay: GenerateDefenders, Random(3)).

    python build_scripts/build_ritualist_altars.py            dry run + state
    python build_scripts/build_ritualist_altars.py --apply
    python build_scripts/build_ritualist_altars.py --undo
    python build_scripts/build_ritualist_altars.py --dis
    python build_scripts/build_ritualist_altars.py --emulate  run the cave under unicorn against a model
"""
import os, struct, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aowepack_patch as P
from aowepack_patch import run, asm

RITUALIST = 0xAF
DIE = 2                               # one roll in two advances the counter twice
COUNTER = 0x41                        # TAltar: the charge counter byte
OWNER = 0x30                          # TPlayerStructure: the owner byte
FIELD = 0x04                          # TStructure: the map field it stands on
ARMY_OWNER = 0x12                     # TArmy: the owner byte

SLOT = (0x558E6400, 0x558E6800)
RNG_SITES = {"double step": 0x558E642F}   # the synced draw in the cave (rng_audit --owners reads it)

# code
RNG_SYNC = 0x55827000                 # build_rng_lockstep.py: EAX = n -> 0..n-1, synced; keeps ECX
ARMY_ON = 0x55771EB0                  # TAoWMapField.GetArmyHS
GETUNIT = 0x5578309C                  # TUnitList.GetUnit(EAX = army, EDX = index)
# TAltar
NEWDAY, NEWDAY_END = 0x557CF1E0, 0x557CF1FE
H_ND = 0x557CF1F4                     # cmp al,[ebx+0x41] / je 557CF1FC
R_INC, R_DONE = 0x557CF1F9, 0x557CF1FC
RECHARGE = 0x557CF1BC                 # TAltar.GetRechargeDays (`mov al,5 / ret`)
ALTAR_VMTS = {0x557CE7C4: "TAltar", 0x557CF5F8: "TAltarOfFire", 0x557CFAF0: "TAltarOfIce",
              0x557D16F4: "TAltarOfLightning", 0x557D1BCC: "TAltarOfLife", 0x557D2094: "TAltarOfDeath",
              0x557D255C: "TAltarOfPestilence"}
S_NEWDAY, S_RECHARGE = 0x174, 0x22C


def build_core(va):
    src = f"""
    e_nd:
        cmp  al, byte ptr [ebx + {COUNTER:#x}]
        je   {R_DONE:#x}
        movzx edx, al
        movzx ecx, byte ptr [ebx + {COUNTER:#x}]
        sub  edx, ecx
        cmp  edx, 2
        jl   {R_INC:#x}
        mov  eax, ebx
        call ritualist
        test al, al
        je   {R_INC:#x}
        mov  eax, {DIE}
        call {RNG_SYNC:#x}
        test eax, eax
        jne  {R_INC:#x}
        inc  byte ptr [ebx + {COUNTER:#x}]
        jmp  {R_INC:#x}

    ritualist:
        push esi
        push edi
        push ebp
        mov  ebp, eax
        mov  eax, dword ptr [ebp + {FIELD:#x}]
        test eax, eax
        je   r_no
        call {ARMY_ON:#x}
        test eax, eax
        je   r_no
        mov  esi, dword ptr [eax + 0x1c]
        test esi, esi
        je   r_no
        mov  al, byte ptr [esi + {ARMY_OWNER:#x}]
        cmp  al, byte ptr [ebp + {OWNER:#x}]
        jne  r_no
        xor  edi, edi
    r_loop:
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx + 0x54]
        cmp  edi, eax
        jge  r_no
        mov  edx, edi
        mov  eax, esi
        call {GETUNIT:#x}
        inc  edi
        test eax, eax
        je   r_loop
        mov  edx, {RITUALIST:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x148]
        test al, al
        je   r_loop
        mov  al, 1
        jmp  r_out
    r_no:
        xor  eax, eax
    r_out:
        pop  ebp
        pop  edi
        pop  esi
        ret
    """
    code = asm(src, va)
    while len(code) % 4:
        code += b"\x90"
    return code


CAVES = [("cave_core", SLOT[0], build_core(SLOT[0]))]
ENTRY = SLOT[0]
VANILLA_ND = bytes.fromhex("538bd88bc3e8a618f9ff8bc38b10ff922c0200003a43417403fe43415bc3")


def checks():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    _n, va, blob = CAVES[0]
    code = blob.rstrip(b"\x90")
    ins = list(Cs(CS_ARCH_X86, CS_MODE_32).disasm(code, va))
    assert sum(i.size for i in ins) == len(code), "the core does not disassemble cleanly"
    draws = [i.address for i in ins if i.mnemonic == "call" and i.op_str == "%#x" % RNG_SYNC]
    assert draws == sorted(RNG_SITES.values()), "RNG_SITES are stale: %s" % " ".join("%08X" % a for a in draws)
    for i in ins:
        if i.mnemonic == "push" and i.op_str.startswith("0x"):
            sys.exit("ABORT: %08X push imm (imm8 sign trap)" % i.address)
        if "[0x" in i.op_str or (i.mnemonic in ("mov", "lea") and "0x55" in i.op_str):
            sys.exit("ABORT: %08X absolute reference in a DPL cave: %s %s" % (i.address, i.mnemonic, i.op_str))
    d = open(P.TARGET, "rb").read()
    van = open(os.path.join(os.path.dirname(P.GAME), "AoWEPACK.dpl"), "rb").read()
    at = lambda b, v, n: bytes(b[P.va2off(b, v):P.va2off(b, v) + n])
    u = lambda b, v: struct.unpack_from("<I", b, P.va2off(b, v))[0]
    if at(van, NEWDAY, len(VANILLA_ND)) != VANILLA_ND:
        sys.exit("ABORT: the root AoWEPACK.dpl's TAltar.NewDay is not the known vanilla body")
    live = at(d, NEWDAY, len(VANILLA_ND))
    hk = H_ND - NEWDAY
    if live[:hk] != VANILLA_ND[:hk] or live[hk + 5:] != VANILLA_ND[hk + 5:]:
        sys.exit("ABORT: TAltar.NewDay outside the hook is not vanilla")
    for vmt, name in ALTAR_VMTS.items():
        if u(d, vmt + S_NEWDAY) != NEWDAY:
            sys.exit("ABORT: %s's NewDay slot no longer holds TAltar.NewDay" % name)
        if u(d, vmt + S_RECHARGE) != RECHARGE:
            sys.exit("ABORT: %s's GetRechargeDays slot moved" % name)
    if at(d, RNG_SYNC, 3) != bytes.fromhex("5189c2"):
        sys.exit("ABORT: the rng_sync stub at %08X is not build_rng_lockstep.py's" % RNG_SYNC)
    if at(d, ARMY_ON, 8) != bytes.fromhex("538bd8ba17020200"):
        sys.exit("ABORT: TAoWMapField.GetArmyHS is not where expected")
    if at(d, GETUNIT, 6) != bytes.fromhex("53568bf28bd8"):
        sys.exit("ABORT: TUnitList.GetUnit is not where expected")


HOOKS = [(H_ND, bytes.fromhex("3a43417403"), P.jmp_to(H_ND, ENTRY, 5))]
INTERIOR = [(H_ND, H_ND + 5, NEWDAY, NEWDAY_END)]


# ------------------------------------------------------------------------------------------ emulate
def emulate():
    """The live module (sections at their preferred VAs) with the cave and hook written in memory;
    TAltar.NewDay runs from after its TPlayerStructure.NewDay call, with the real GetRechargeDays,
    GetArmyHS and GetUnit.  Field, army, units and rng_sync are stubs whose answers come from each
    case; every run checks esp and the callee-saved registers, the counter and the number of draws
    against a model."""
    import itertools
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                                   UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP)
    R = {"eax": UC_X86_REG_EAX, "ebx": UC_X86_REG_EBX, "ecx": UC_X86_REG_ECX, "edx": UC_X86_REG_EDX,
         "esi": UC_X86_REG_ESI, "edi": UC_X86_REG_EDI, "ebp": UC_X86_REG_EBP, "esp": UC_X86_REG_ESP}
    HEAP, STUBS, STACK, END = 0x10000000, 0x20000000, 0x30000000, 0x2000FF00
    d = open(P.TARGET, "rb").read()
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    e = struct.unpack_from("<I", d, 0x3C)[0]
    mu.mem_map(P.IMAGE_BASE, (struct.unpack_from("<I", d, e + 0x50)[0] + 0xFFF) & ~0xFFF)
    for vsize, vaddr, rsize, raw in P.sections(d)[1]:
        mu.mem_write(P.IMAGE_BASE + vaddr, d[raw:raw + min(rsize, vsize or rsize)])
    for _n, va, blob in CAVES:
        mu.mem_write(va, blob)
    for va, _van, new in HOOKS:
        mu.mem_write(va, new)
    for base in (HEAP, STUBS, STACK):
        mu.mem_map(base, 0x10000)
    w32 = lambda a, v: mu.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))
    r8 = lambda a: mu.mem_read(a, 1)[0]
    reg = lambda n: mu.reg_read(R[n])
    effects, nxt, heap = {}, [STUBS], [HEAP]

    def stub(effect):
        a = nxt[0]
        nxt[0] += 16
        mu.mem_write(a, b"\xC3")
        effects[a] = effect
        return a

    def alloc(n):
        a = heap[0]
        heap[0] += (n + 15) & ~15
        mu.mem_write(a, bytes(n))
        return a

    mu.hook_add(UC_HOOK_CODE, lambda m, a, s, u: effects[a]() if a in effects else None,
                begin=STUBS, end=STUBS + 0xFFFF)
    mu.mem_write(END, b"\xF4")
    # rng_sync: keeps ECX, clobbers EDX, answers from the case's stream
    case = {}

    def rng():
        assert reg("eax") == DIE, "rng_sync asked for %d" % reg("eax")
        case["draws"] += 1
        mu.reg_write(R["eax"], case["stream"].pop(0))
        mu.reg_write(R["edx"], 0xDDDD0001)
    mu.mem_write(RNG_SYNC, P.jmp_to(RNG_SYNC, stub(rng), 5))

    field_vmt, army_vmt, unit_vmt = alloc(0x200), alloc(0x200), alloc(0x200)
    w32(field_vmt + 0x80, stub(lambda: (case.__setitem__("hs_q", reg("edx")),
                                        mu.reg_write(R["eax"], case["hs"]))))
    w32(army_vmt + 0x54, stub(lambda: mu.reg_write(R["eax"], case["count"])))

    def enabled():
        u = reg("eax")
        case["asked"].append((u, reg("edx")))
        mu.reg_write(R["eax"], 0x12345600 | (1 if (reg("edx") == RITUALIST and u in case["rit"]) else 0))
        mu.reg_write(R["ecx"], 0xCCCC0001)
        mu.reg_write(R["edx"], 0xDDDD0002)
    w32(unit_vmt + 0x148, stub(enabled))
    altar, field, hs, army = alloc(0x60), alloc(0x20), alloc(0x40), alloc(0x40)
    lst, arr = alloc(0x10), alloc(0x40)
    units = [alloc(0x20) for _ in range(8)]
    for un in units:
        w32(un, unit_vmt)
    altar_vmt = alloc(0x400)
    w32(altar_vmt + S_RECHARGE, RECHARGE)
    w32(altar, altar_vmt)
    w32(field, field_vmt)
    w32(army, army_vmt)
    w32(army + 8, lst)
    w32(lst + 4, arr)

    def model(counter, recharge, where, rit_members):
        if counter == recharge:
            return counter, 0, 0
        if (recharge - counter) < 2 or where != "ok":
            return (counter + 1) & 0xFF, 0, None
        if not rit_members:
            return (counter + 1) & 0xFF, 0, None
        return None, 1, None

    recharge = mu.mem_read(RECHARGE + 1, 1)[0]
    assert bytes(mu.mem_read(RECHARGE, 1)) == b"\xB0", "GetRechargeDays is not `mov al,imm8`"
    n = 0
    for counter in list(range(0, recharge + 3)) + [0xFF]:
        for where, owner, nmem, ritpos, roll in itertools.product(
                ("ok", "no field", "no army HS", "no army", "other owner"), (1, 3, 0), (0, 1, 3, 8),
                ("none", "first", "last", "all"), (0, 1)):
            members = units[:nmem]
            rit = set() if ritpos == "none" or not members else \
                {members[0]} if ritpos == "first" else {members[-1]} if ritpos == "last" else set(members)
            mu.mem_write(altar + COUNTER, bytes([counter]))
            mu.mem_write(altar + OWNER, bytes([owner]))
            w32(altar + FIELD, 0 if where == "no field" else field)
            mu.mem_write(army + ARMY_OWNER, bytes([(owner + 1) & 0xFF if where == "other owner" else owner]))
            w32(hs + 0x1C, 0 if where == "no army" else army)
            for k, un in enumerate(members):
                w32(arr + 4 * k, un)
            case.clear()
            case.update(hs=0 if where == "no army HS" else hs, count=nmem, rit=rit, draws=0,
                        stream=[roll], asked=[])
            sp = STACK + 0x8000
            w32(sp, 0x0BEB0BEB)                       # TAltar.NewDay's pushed EBX
            w32(sp + 4, END)                          # its return address
            regs = {"eax": altar, "ebx": altar, "ecx": 0x11111111, "edx": 0x22222222,
                    "esi": 0x51515151, "edi": 0xD1D1D1D1, "ebp": 0xB0B0B0B0, "esp": sp}
            for k, v in regs.items():
                mu.reg_write(R[k], v)
            mu.emu_start(0x557CF1EA, END, count=100000)
            want, wdraws, _ = model(counter, recharge, where, rit)
            if want is None:
                want = (counter + (2 if roll == 0 else 1)) & 0xFF
            got = r8(altar + COUNTER)
            ctx = "counter %d owner %d %s units %d ritualist %s roll %d" % (
                counter, owner, where, nmem, ritpos, roll)
            assert got == want, "%s: counter -> %d, model %d" % (ctx, got, want)
            assert case["draws"] == wdraws, "%s: %d draws, model %d" % (ctx, case["draws"], wdraws)
            assert reg("esp") == sp + 8, "%s: esp off by %d" % (ctx, reg("esp") - (sp + 8))
            assert reg("ebx") == 0x0BEB0BEB, "%s: EBX not restored" % ctx
            assert (reg("esi"), reg("edi"), reg("ebp")) == (0x51515151, 0xD1D1D1D1, 0xB0B0B0B0), \
                "%s: a callee-saved register changed" % ctx
            assert all(q[1] == RITUALIST for q in case["asked"]), "%s: asked for another ability" % ctx
            walked = [q[0] for q in case["asked"]]
            if counter == recharge or (recharge - counter) < 2 or where != "ok":
                assert not walked, "%s: units asked though the gate was shut" % ctx
            else:
                first = next((k for k, u in enumerate(members) if u in rit), None)
                expect = members if first is None else members[:first + 1]
                assert walked == expect, "%s: asked %d units, expected %d" % (ctx, len(walked), len(expect))
                assert case.get("hs_q") == 0x20217, "%s: GetArmyHS asked for class %r" % (ctx, case.get("hs_q"))
            n += 1
    print("  emulate: %d cases against the model (recharge %d days, counters 0..%d and 255): all agree"
          % (n, recharge, recharge + 2))


if __name__ == "__main__":
    print("  core %08X, %d of %d B; draw %s" % (SLOT[0], len(CAVES[0][2]), SLOT[1] - SLOT[0],
          ", ".join("%s %08X" % kv for kv in RNG_SITES.items())))
    checks()
    if "--emulate" in sys.argv:
        emulate()
        sys.exit(0)
    run("build_ritualist_altars", HOOKS, CAVES, SLOT, INTERIOR)
