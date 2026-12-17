#!/usr/bin/env python3
r"""
build_aowx_weaknesses.py -- AoWx's weakness abilities load as Ziggurat's, so AoWx maps no longer crash
on them (2026-12-11, owner: "fix the enchantment crash").  AoWEPACK.dpl.

WHY  Both mods added abilities after vanilla's ids, and five of AoWx's weaknesses landed on ids that are
  unit enchantments in Ziggurat:

    AoWx id  AoWx ability        Ziggurat ability at that id   loads as
    0x53     Lightning Weakness  Regeneration (enchantment)    0xB5 Lightning Weakness
    0x54     Magic Weakness      Mistform (enchantment)        0xB6 Magic Weakness
    0x55     Poison Weakness     Static Shield (enchantment)   0xB7 Poison Weakness
    0x85     Death Weakness      Inspiration (enchantment)     0xB8 Death Weakness
    0x87     Physical Weakness   Martyr's Flame (enchantment)  dropped

  A unit enchantment (TUnitEnchantmentAbility) needs a data record holding its TUnitEnchantment, and
  AoWx's weaknesses have none.  TAbstractUnit.RegisterEnchantments (0x5577F29C) asks the item-aware
  GetAbilityEnabled for each enchantment and then reads [GetAbilityData()+0x10] with no nil check, so a
  hero, leader or unit with one of these bits faults at 0x5577F2F2 when the map loads, and a hero who
  equips an item with one faults the same way; UnregisterEnchantments (0x5577F37E) does the same on
  close.  TUnitEnchantmentAbility.GetSourceName (0x557657B9, the unit card) and the other users of
  the record have no nil check either.  10 of the 112 maps in Scenario/XMaps crash at load for this
  reason, and 43 have such items in their loot lists.

  Ziggurat has no Physical Weakness (owner's ruling, 03-abilities-added.md "Weakness abilities"), and
  Embrittled 0xB2 is itself an enchantment (a TSlowEnchantmentAbility instance) that would fault the same
  way, so 0x87 is cleared.

  The missing record is the marker: every 0x53/0x54/0x55/0x85/0x87 that Ziggurat itself makes (by spell)
  has its record, in every save under Save/, EmailIn/ and EmailOut/ (scan 2026-12-11), and no map
  outside XMaps, no item library (User/Zig.ail) and no hero library (User/*.ahl) holds these ids.  In
  XMaps, every enchantment stored without its record is one of these five ids; the enchantments AoWx's
  maps store with a record (Stone Skin, Fire Aura, Liquid Form, Blessed, Dark Gift) load unchanged.

HOOKS
  0x557820F3  TAbstractUnit.ReadWrite's  call TAbilityOwner.ReadWrite -> call cave_tr   (units, heroes,
  0x557945D3  TItem.ReadWrite's          call TAbilityOwner.ReadWrite -> call cave_tr    leaders; items)
  0x5577F2F0  RegisterEnchantments'      mov ebx,eax / mov eax,[ebx+0x10] -> call cave_guard
  0x5577F37C  UnregisterEnchantments'    mov ebx,eax / mov eax,[ebx+0x10] -> call cave_guard
  All E8 rel32; no .reloc under any of them.  Unit and hero resources (Unitres, THeroResourceAbilityOwner)
  reach TAbilityOwner.ReadWrite through their VMTs, not these calls, so they are not touched.

CAVES  slot 0x558AD000..0x558AD3FF
  cave_tr     calls TAbilityOwner.ReadWrite; when the stream loads ((mode and 0x41) = 1, the test
              TAbilityOwner.ReadWrite makes), for each pair in TABLE whose AoWx bit is set on the owner
              itself (GetAbSet, not the item-aware query) with no data record (GetAbilityData = nil): clears
              it (SetAbSet) and sets the Ziggurat bit (SetAbSet grows the set).  TABLE is byte pairs
              after the code, reached by call/pop.  Keeps EBX/ESI/EDI; EAX/ECX/EDX change, as after the
              original call.  The next save stores the Ziggurat ids.
  cave_guard  RegisterEnchantments' and UnregisterEnchantments' load of the record, with a nil check on
              the record and on its TUnitEnchantment: on nil it returns 0x28 bytes further on, to the
              loop's `dec esi` (0x5577F31D, 0x5577F3A9), and the enchantment is skipped, as AoWx's own
              guard does.  For enchantment ids outside TABLE; a unit card that shows such an
              enchantment can still fault in GetSourceName.

UNPROVEN  The weaknesses take Ziggurat's rules (x1.5 damage, -4 on the effect's Resistance check)
  instead of AoWx's.  AoWx's 0x51 Fire Weakness, 0x52 Cold Weakness and 0x86 Holy Weakness still load
  as Ziggurat's Blessing of Stygia, Living Flame and Mentor: those are not enchantments, so they do not
  crash, and nothing marks them as AoWx's.

Dry run by default; --apply; --undo; --dis.  Refuses to write while an AoW exe runs from the live tree
(aowepack_patch.run would stop it).
"""
import os, struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, run

SLOT = (0x558AD000, 0x558AD400)
CAVE_TR = 0x558AD000
CAVE_GUARD = 0x558AD100

ABILITY_OWNER_RW = 0x5574F318      # TAbilityOwner.ReadWrite (eax = owner, edx = stream)
GET_AB_SET = 0x5574E0E0            # TCustomAbilityList.GetAbSet (eax = list, edx = id) -> al
SET_AB_SET = 0x5574E0BC            # TCustomAbilityList.SetAbSet (eax = list, edx = id, cl = on)
GET_ABILITY_DATA = 0x5574F1C4      # TAbilityOwner.GetAbilityData (eax = owner, edx = id) -> eax

NONE = 0xFF
TABLE = (
    (0x53, 0xB5),   # Lightning Weakness
    (0x54, 0xB6),   # Magic Weakness
    (0x55, 0xB7),   # Poison Weakness
    (0x85, 0xB8),   # Death Weakness
    (0x87, NONE),   # Physical Weakness: Ziggurat has none
)

RW_CALLS = (0x557820F3, 0x557945D3)          # TAbstractUnit.ReadWrite, TItem.ReadWrite
GUARDS = ((0x5577F2F0, 0x5577F29C, 0x5577F328),   # RegisterEnchantments (site, function bounds)
          (0x5577F37C, 0x5577F328, 0x5577F3B4))   # UnregisterEnchantments
GUARD_VANILLA = bytes.fromhex("8bd88b4310")       # mov ebx,eax / mov eax,[ebx+0x10]
SKIP = 0x28                                       # 0x5577F2F5 -> 0x5577F31D, 0x5577F381 -> 0x5577F3A9


def build_tr(va):
    code = asm(f"""
        push ebx
        push esi
        push edi
        mov  ebx, eax
        mov  esi, edx
        call {ABILITY_OWNER_RW:#x}
        mov  eax, esi
        mov  edx, dword ptr [eax]
        call dword ptr [edx]
        and  al, 0x41
        cmp  al, 1
        jne  t_done
        call t_here
    t_here:
        pop  edi
        add  edi, 0x1000
    t_loop:
        movzx edx, byte ptr [edi]
        cmp  dl, {NONE:#x}
        je   t_done
        mov  eax, ebx
        call {GET_AB_SET:#x}
        test al, al
        je   t_next
        movzx edx, byte ptr [edi]
        mov  eax, ebx
        call {GET_ABILITY_DATA:#x}
        test eax, eax
        jne  t_next
        movzx edx, byte ptr [edi]
        xor  ecx, ecx
        mov  eax, ebx
        call {SET_AB_SET:#x}
        movzx edx, byte ptr [edi + 1]
        cmp  dl, {NONE:#x}
        je   t_next
        mov  cl, 1
        mov  eax, ebx
        call {SET_AB_SET:#x}
    t_next:
        add  edi, 2
        jmp  t_loop
    t_done:
        pop  edi
        pop  esi
        pop  ebx
        ret
    """, va)
    # the table follows the code, 4-aligned; the add after t_here (pop edi) gets the distance to it
    import capstone
    ins = list(capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32).disasm(code, va))
    k = next(j for j, i in enumerate(ins) if i.mnemonic == "pop" and i.op_str == "edi" and j + 1 < len(ins)
             and ins[j + 1].mnemonic == "add")
    here, add = ins[k].address, ins[k + 1]
    assert add.op_str == "edi, 0x1000" and add.size == 6, add
    table_va = (va + len(code) + 3) & ~3
    code = bytearray(code)
    struct.pack_into("<I", code, add.address - va + 2, table_va - here)
    pad = b"\x90" * (table_va - va - len(code))
    table = b"".join(bytes(p) for p in TABLE) + bytes([NONE, NONE])
    return bytes(code) + pad + table


def build_guard(va):
    return asm(f"""
        mov  ebx, eax
        test eax, eax
        je   g_skip
        mov  eax, dword ptr [ebx + 0x10]
        test eax, eax
        je   g_skip
        ret
    g_skip:
        add  dword ptr [esp], {SKIP:#x}
        ret
    """, va)


def check_targets():
    """the dry run's static checks: each skip lands on the loop's `dec esi`, each RW call is the
    vanilla call to TAbilityOwner.ReadWrite"""
    d = open(P.TARGET, "rb").read()
    for site, _lo, _hi in GUARDS:
        o = P.va2off(d, site + 5 + SKIP)
        assert d[o] == 0x4E, "%08X: no dec esi at the skip target" % (site + 5 + SKIP)


def call_to(src, dst):
    return b"\xe8" + struct.pack("<i", dst - (src + 5))


tr, guard = build_tr(CAVE_TR), build_guard(CAVE_GUARD)
assert CAVE_TR + len(tr) <= CAVE_GUARD
caves = [("cave_tr", CAVE_TR, tr), ("cave_guard", CAVE_GUARD, guard)]
hooks = [(s, call_to(s, ABILITY_OWNER_RW), call_to(s, CAVE_TR)) for s in RW_CALLS] + \
        [(s, GUARD_VANILLA, call_to(s, CAVE_GUARD)) for s, _lo, _hi in GUARDS]
interior = [(s, s + 5, lo, hi) for s, lo, hi in GUARDS]

if __name__ == "__main__":
    check_targets()
    if ("--apply" in sys.argv or "--undo" in sys.argv) and os.name != "nt":
        live = ["%s.exe (pid %d)" % (n, pid) for n in P.AOW_PROCS for pid, scratch in P._linux_aow_pids(n + ".exe")
                if not scratch]
        if live:
            sys.exit("ABORT: %s runs from the live tree -- close it first" % ", ".join(live))
    run("build_aowx_weaknesses", hooks, caves, SLOT, interior)
