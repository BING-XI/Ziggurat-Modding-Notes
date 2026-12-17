#!/usr/bin/env python
r"""
build_transport_hazards.py -- the passengers of a flying or floating transport take no damage from
Holy Ground, Unholy Ground or Poison Plants, and the path finder no longer keeps such a stack out.
AoWEPACK.dpl.  Owner's ruling 2026-12-15: "Floating and flying transports should exempt passengers
from the ground-based hazards".

VANILLA
    Each of the three map objects tests every unit of the army twice, in its damage pass
    (TriggerArmyDamage) and in CanDoDamage, with the same 15 bytes:
        mov edx,1 / mov eax,unit / mov ecx,[eax] / call [ecx+148h] / test al,al / jne skip
    0x148 is TAbstractUnit.GetAbilityEnabled 0x5577F5E0 and ability 1 is Flying (Spectral Wings
    0x97 answers for it through build_airwater_ench.py's cave Q), so a flying unit is never burned.
    An army is one flat list (TUnitList.GetUnit 0x5578309C): a transporter holds no pointer to its
    cargo, and the gate reads each unit's own abilities, so the land units a flying transport
    carries are burned.  Floating (0x3B) never passed the gate; the Aether Barge burned too.
        THolyGround    .TriggerArmyDamage 0x557C7E18 / CanDoDamage 0x557C80EC
        TUnHolyGround  .TriggerArmyDamage 0x557C8FA4 / CanDoDamage 0x557C9278
        TPoisonPlant   .TriggerArmyDamage 0x557C4044 / CanDoDamage 0x557C3FEC
    CanDoDamage is each object's CanMoveOver (the path finder's question, the AI's too) and its
    answer to msg 0x1120 (TArmyHS.PlaceEx, Warp Party, Tornado's warp location, a patrol's reset).
    TPoisonPlant answers 0x1120 from the army's Poison Immunity, not from CanDoDamage, and still does.
    The damage itself is ExecuteDamageRole 0x55781AC4: attack 12 against Defence, 8 HP holy,
    8 HP death, 4 HP poison (01-combat-maths.md, section 7).

THE FIX
    The 15 bytes at each of the six sites become `push <army> / mov eax,<unit> / call
    zig_hazard_gate` and nops: in place, no jump hook, nothing displaced.  The site's own
    `test al,al` follows the call.
        site          unit   army            host
        557C7F3B      ebx    [ebp-14h]       THolyGround.TriggerArmyDamage
        557C90A8      ebx    [ebp-14h]       TUnHolyGround.TriggerArmyDamage
        557C414E      ebx    [ebp-14h]       TPoisonPlant.TriggerArmyDamage
        557C8142      ebx    edi             THolyGround.CanDoDamage
        557C92CE      ebx    edi             TUnHolyGround.CanDoDamage
        557C4019      esi    ebp             TPoisonPlant.CanDoDamage
    zig_hazard_gate (EAX = unit, [ESP+4] = army -> AL; EBX, ESI, EDI and EBP kept) answers yes when
      the unit's Flying is enabled (the gate as it was), or else
      the army's carrier exists and its Flying or Floating is enabled.  The carrier is
      TArmy.Transporter 0x5578E00C with mask $FF: the army's first unit with Transport on its type's
      base owner (VMT +0x108), which is the engine's own answer to who carries -- TArmy.Moves,
      TArmy.MoveTypes and TArmy.ValidTerrain move the whole stack as that unit, on every terrain.
    So the carrier and every unit in its stack pass both tests: no damage, no status, no event-log
    line, and the path finder and the placement checks treat the hex as safe.
    Unchanged: a carrier that walks, tunnels, swims or sails (Supply Caravan, Sandworm, Giant Frog,
    the ships); a floating unit that is not the carrier (Beholder, Djinn, Spirit Puppet, Shadow,
    Incarnate, Fire Elemental, Fire Sprite), alone or riding something else; Wind Walking (0xA5),
    which GetAbilityEnabled does not count as Flying.  In the live data the carriers this reaches
    are Air Galley, Dwarven Balloon and Guild Zeppelin (Flying) and Aether Barge (Floating).

RNG: none (no draw; two engine queries).  PIC: rel32 calls only.
Slot 0x5584C800-0x5584C87F, exclusive (zig_hazard_gate).  Surgical --undo: the six gates back to
vanilla, the slot zeroed.
Couplings: build_ground_debuffs.py hooks 0x557C7F9E / 0x557C910B in the same two functions (other
bytes; no undo order).  The spell cards (build_pfs_typos.py, Spells.pfs 23 and 24) say who suffers
and do not list who is spared.

    python build_scripts/build_transport_hazards.py            dry run + state
    python build_scripts/build_transport_hazards.py --dis
    python build_scripts/build_transport_hazards.py --apply
    python build_scripts/build_transport_hazards.py --undo     surgical
    python build_scripts/build_transport_hazards.py --emulate  run zig_hazard_gate under unicorn against
                                                                a model of the rule (12-re-toolchain.md 5.8)
"""
import sys
sys.dont_write_bytecode = True
from aowepack_patch import TARGET, asm, run, va2off

SLOT = (0x5584C800, 0x5584C880)
CAVE = 0x5584C800

GET_ABILITY_ENABLED = 0x5577F5E0        # (EAX = unit, EDX = ability id) -> AL
ARMY_TRANSPORTER = 0x5578E00C           # (EAX = army, EDX = selection mask) -> the carrier or 0
FLYING, FLOATING = 1, 0x3B

GATE = "ba010000008b{}8b08ff9148010000"              # mov edx,1 / mov eax,<unit> / mov ecx,[eax] / call [ecx+148h]
# (site, the unit's register as `mov eax,<reg>` encodes it, the army as a push operand, host start, host end)
SITES = [
    (0x557C7F3B, "c3", "dword ptr [ebp - 0x14]", 0x557C7E18, 0x557C8054),   # HolyGround.TriggerArmyDamage
    (0x557C90A8, "c3", "dword ptr [ebp - 0x14]", 0x557C8FA4, 0x557C91E0),   # UnHolyGround.TriggerArmyDamage
    (0x557C414E, "c3", "dword ptr [ebp - 0x14]", 0x557C4044, 0x557C428C),   # PoisonPlant.TriggerArmyDamage
    (0x557C8142, "c3", "edi", 0x557C80EC, 0x557C816C),                     # HolyGround.CanDoDamage
    (0x557C92CE, "c3", "edi", 0x557C9278, 0x557C92F8),                     # UnHolyGround.CanDoDamage
    (0x557C4019, "c6", "ebp", 0x557C3FEC, 0x557C4044),                     # PoisonPlant.CanDoDamage
]
GATE_LEN, UNIT_REG = 15, {"c3": "ebx", "c6": "esi"}


def vanilla(unit):
    return bytes.fromhex(GATE.format(unit))


def helper(va):
    return asm(f"""
        push ebx
        push esi
        mov  esi, eax
        mov  ebx, dword ptr [esp + 12]
        mov  edx, {FLYING:#x}
        call {GET_ABILITY_ENABLED:#x}
        test al, al
        jnz  h_yes
        mov  eax, ebx
        mov  edx, 0xff
        call {ARMY_TRANSPORTER:#x}
        test eax, eax
        jz   h_no
        mov  esi, eax
        mov  edx, {FLYING:#x}
        call {GET_ABILITY_ENABLED:#x}
        test al, al
        jnz  h_yes
        mov  eax, esi
        mov  edx, {FLOATING:#x}
        call {GET_ABILITY_ENABLED:#x}
        test al, al
        jnz  h_yes
    h_no:
        xor  eax, eax
        pop  esi
        pop  ebx
        ret  4
    h_yes:
        mov  al, 1
        pop  esi
        pop  ebx
        ret  4
    """, va)


def site(va, unit, army):
    new = asm(f"""
        push {army}
        mov  eax, {UNIT_REG[unit]}
        call {CAVE:#x}
    """, va)
    return new + b"\x90" * (GATE_LEN - len(new))


def check_shape():
    """Each gate must still be the vanilla 15 bytes followed by its own `test al,al`."""
    d = open(TARGET, "rb").read()
    for va, unit, army, _lo, _hi in SITES:
        o = va2off(d, va)
        cur = bytes(d[o:o + GATE_LEN])
        if (cur not in (vanilla(unit), site(va, unit, army))
                or bytes(d[o + GATE_LEN:o + GATE_LEN + 2]) != b"\x84\xc0"):
            sys.exit("ABORT: the gate at %08X is not shaped as this script expects: %s" % (va, cur.hex(" ")))


def emulate():
    """zig_hazard_gate under unicorn, the two engine functions answered by a model of the rule:
    GetAbilityEnabled as build_airwater_ench.py's cave Q gives it (Flying or Spectral Wings for 1,
    Floating or Mistform for 0x3B), the carrier as the first unit with Transport.  Every case must
    return the model's answer with ESP back where the site left it and EBX, ESI, EDI, EBP intact."""
    import struct
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_EDX, UC_X86_REG_ESI,
                                   UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP)
    spectral, mistform, transport = 0x97, 0x54, 0x32
    abil = {"sword": set(), "caravan": {transport}, "galley": {0x17},
            "airgalley": {transport, FLYING}, "barge": {transport, FLOATING}, "beholder": {FLOATING},
            "winged": {spectral}, "misty": {mistform}, "windwalker": {0xA5}, "hero": {FLYING}}
    ids = {n: 0x600000 + 0x10 * i for i, n in enumerate(abil)}
    keep = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333,
            UC_X86_REG_EBP: 0x44444444}
    stack, sentinel, army_ptr = 0x700000, 0x710000, 0x650000

    def enabled(unit, ability):
        a = abil[abil_names[unit]]
        return {FLYING: FLYING in a or spectral in a, FLOATING: FLOATING in a or mistform in a}.get(
            ability, ability in a)

    def carrier(army):
        return next((ids[u] for u in army if transport in abil[u]), 0)

    def model(unit, army):
        c = carrier(army)
        return enabled(ids[unit], FLYING) or bool(
            c and (enabled(c, FLYING) or enabled(c, FLOATING)))

    abil_names = {v: k for k, v in ids.items()}
    cases = [("sword", ["sword"]), ("sword", ["airgalley", "sword"]), ("airgalley", ["airgalley", "sword"]),
             ("sword", ["sword", "barge"]), ("barge", ["sword", "barge"]), ("sword", ["caravan", "sword"]),
             ("sword", ["galley", "sword"]), ("beholder", ["beholder"]), ("beholder", ["caravan", "beholder"]),
             ("sword", ["caravan", "barge", "sword"]), ("sword", ["sword", "airgalley"]), ("winged", ["winged"]),
             ("misty", ["misty"]), ("windwalker", ["windwalker"]), ("windwalker", ["caravan", "windwalker"]),
             ("hero", ["caravan", "hero"]), ("sword", [])]
    wrong = 0
    for unit, army in cases:
        mu = Uc(UC_ARCH_X86, UC_MODE_32)
        mu.mem_map(CAVE & ~0xFFF, 0x1000)
        mu.mem_write(CAVE, bytes(helper(CAVE)))
        for fn in (GET_ABILITY_ENABLED, ARMY_TRANSPORTER):          # `ret` stubs the model answers through
            mu.mem_map(fn & ~0xFFF, 0x1000)
            mu.mem_write(fn, b"\xc3")

        def hook(uc, address, _size, _u):
            if address == GET_ABILITY_ENABLED:
                uc.reg_write(UC_X86_REG_EAX, int(enabled(uc.reg_read(UC_X86_REG_EAX),
                                                           uc.reg_read(UC_X86_REG_EDX))))
            elif address == ARMY_TRANSPORTER:
                uc.reg_write(UC_X86_REG_EAX, carrier(army))

        mu.hook_add(UC_HOOK_CODE, hook, begin=GET_ABILITY_ENABLED, end=GET_ABILITY_ENABLED)
        mu.hook_add(UC_HOOK_CODE, hook, begin=ARMY_TRANSPORTER, end=ARMY_TRANSPORTER)
        mu.mem_map(stack - 0x1000, 0x4000)
        mu.mem_map(sentinel & ~0xFFF, 0x1000)
        mu.mem_write(stack, struct.pack("<II", sentinel, army_ptr))   # the site's push, then the call
        for r, v in keep.items():
            mu.reg_write(r, v)
        mu.reg_write(UC_X86_REG_EAX, ids[unit])
        mu.reg_write(UC_X86_REG_ESP, stack)
        mu.emu_start(CAVE, sentinel)
        got, intact = mu.reg_read(UC_X86_REG_EAX) & 0xFF, (
            mu.reg_read(UC_X86_REG_ESP) == stack + 8
            and all(mu.reg_read(r) == v for r, v in keep.items()))
        want = model(unit, army)
        wrong += got != want or not intact
        print("  %-4s %-11s in [%s] -> %d (model %d)%s" % (
            "ok" if got == want and intact else "BAD", unit, ", ".join(army), got, want,
            "" if intact else "  STACK OR REGISTER FAULT"))
    print("%d case(s), %d wrong" % (len(cases), wrong))
    return 1 if wrong else 0


caves = [("zig_hazard_gate", CAVE, helper(CAVE))]
hooks = [(va, vanilla(unit), site(va, unit, army)) for va, unit, army, _lo, _hi in SITES]
interior = [(va, va + GATE_LEN, lo, hi) for va, _unit, _army, lo, hi in SITES]

if __name__ == "__main__":
    if "--emulate" in sys.argv[1:]:
        sys.exit(emulate())
    check_shape()
    run("build_transport_hazards", hooks, caves, SLOT, interior)
