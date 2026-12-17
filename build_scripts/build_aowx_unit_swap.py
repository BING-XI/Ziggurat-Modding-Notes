#!/usr/bin/env python3
r"""
build_aowx_unit_swap.py -- a unit id Ziggurat lacks loads as its nearest Ziggurat unit (2026-12-11, owner:
"Swap on load"), so AoWx maps and saves that place AoWx-only units load.  AoWEPACK.dpl.

WHY  TUnit.ReadWrite reads a unit's type id (tag 0xA, u16) at 0x55782D9A, looks it up with
  GetUnitResource (0x55785050: EAX = the Unitres list [[0x558FA044]+0x5C], EDX = id; nil when the id is
  out of range or its slot is empty), stores the result at [unit+0x40] (0x55782DB0) and on nil raises
  "unit resource missing (N)" (0x55782DB7), which stops the map or save from loading.  20 maps in
  Scenario/XMaps place units at 20 AoWx ids that are empty in Ziggurat.

HOOK  0x55782DA9  call GetUnitResource -> call cave_swap (E8 rel32 for E8 rel32; no .reloc).
CAVE  cave_swap at 0x558AC000 (slot 0x558AC000..0x558AC3FF): calls GetUnitResource; on nil it looks the
  id up in SWAP (u16 pairs after the code, reached by call/pop, so the cave runs at any load address) and
  calls GetUnitResource again with the Ziggurat id.  The unit then holds the Ziggurat unit's resource,
  so the next save stores the Ziggurat id.  A Ziggurat id always resolves on the first call, so only
  empty ids are swapped; an id in neither Ziggurat nor SWAP still raises the error.  Registers: only
  EAX, ECX and EDX change, as GetUnitResource's own caller expects.

SWAP  AoWx id -> Ziggurat id (owner's ruling 2026-12-11 for the 20 ids maps use; the rest by the same
  nearest-unit rule).  Not swapped (no clear Ziggurat unit; no map uses them): 273 Frostling Spear
  Thrower, 277 Dark Elf Night Guard, 278 Elf Sentry, 279 Highman Sentinel.
  Ids both mods use for different units (AoWx's Necromancer at Ziggurat's Undead Archer id 198, ...)
  resolve, so they load as Ziggurat's unit of that id, as before.

EFFECT  Regular units take the Ziggurat unit's abilities on day 1 (TUnit.NewDay rebuilds them from
  Unitres).  Unproven: a unit's saved hit points, experience and level are kept as stored, so a swapped
  unit may start above or below the Ziggurat unit's maximum until the game clamps it; heroes keep their
  stored abilities.

Dry run by default; --apply; --undo.  Refuses to write while AoWz.exe or AoWzEd.exe runs from the live
tree (aowepack_patch.run would stop it).
"""
import os, struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, run

SLOT = (0x558AC000, 0x558AC400)
CAVE = 0x558AC000
HOOK = 0x55782DA9
GET_UNIT_RESOURCE = 0x55785050

SWAP = {
    207: 198,   # Undead Archer -> Undead Archer
    223: 204,   # Undead Abomination -> Bone Horror
    229: 205,   # Succubus -> Demon
    241: 130,   # Greater Spirit Puppet -> Spirit Puppet
    242: 237,   # Dire Wolf -> Wolf
    243: 217,   # Resurrected Dragon -> Black Dragon
    244: 173,   # Minotaur -> Minotaur
    245: 131,   # Stormlord -> Titan
    264: 240,   # Hydra -> Hydra
    265: 46,    # Wild Mammoth -> Frostling Mammoth Rider
    276: 238,   # Druid -> Druid
    281: 82,    # Elf Druidess -> Elf Druidess
    282: 83,    # Ent -> Ent
    283: 236,   # Crocodile -> Giant Frog
    286: 253,   # A.M.C. -> Drill
    288: 217,   # Shadow Dragon -> Black Dragon
    289: 230,   # Frost Dragon -> Mercury Dragon
    290: 170,   # Forest Dragon -> Red Dragon
    291: 170,   # Ancient Feral Dragon -> Red Dragon
    292: 216,   # Elder Dragon -> Gold Dragon
    262: 253,   # Guild Drill -> Drill
    266: 252,   # Frost Blower Ram -> Frost Blower
    267: 261,   # Carrack -> Carrack
    272: 28,    # Azrac Javelineer -> Azrac Javelineer
    275: 66,    # Lizardman Spear Thrower -> Lizardman Javelineer
    280: 9,     # Human Greatsword -> Human Zweihander
    287: 255,   # Human Engineers -> Builder
}


def build_cave(va):
    code = asm(f"""
        push eax
        push edx
        call {GET_UNIT_RESOURCE:#x}
        test eax, eax
        jnz  s_done
        mov  edx, dword ptr [esp]
        call s_here
    s_here:
        pop  ecx
        add  ecx, TABLE_DELTA
    s_loop:
        movzx eax, word ptr [ecx]
        cmp  eax, 0xffff
        je   s_miss
        cmp  eax, edx
        je   s_found
        add  ecx, 4
        jmp  s_loop
    s_found:
        movzx edx, word ptr [ecx + 2]
        mov  eax, dword ptr [esp + 4]
        call {GET_UNIT_RESOURCE:#x}
        jmp  s_done
    s_miss:
        xor  eax, eax
    s_done:
        add  esp, 8
        ret
    """.replace("TABLE_DELTA", "0x1000"), va)
    # the table follows the code, 4-aligned; the add after s_here (pop ecx) gets the distance to it
    import capstone
    ins = list(capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32).disasm(code, va))
    k = next(j for j, i in enumerate(ins) if i.mnemonic == "pop" and i.op_str == "ecx")
    here, add = ins[k].address, ins[k + 1]
    assert add.mnemonic == "add" and add.op_str == "ecx, 0x1000" and add.size == 6, add
    table_va = (va + len(code) + 3) & ~3
    code = bytearray(code)
    struct.pack_into("<I", code, add.address - va + 2, table_va - here)
    pad = b"\x90" * (table_va - va - len(code))
    table = b"".join(struct.pack("<HH", k, v) for k, v in sorted(SWAP.items())) + b"\xff\xff\xff\xff"
    return bytes(code) + pad + table


def check_units():
    """every Ziggurat id in SWAP exists, every AoWx id in it is empty in Ziggurat"""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "re_tools"))
    import pfs
    rel = os.path.join(os.path.dirname(P.TARGET), "Release")
    name = next(f for f in os.listdir(rel) if f.lower() == "unitres.pfs")
    have = {i for i, _ in pfs.parse_index(open(os.path.join(rel, name), "rb").read())}
    bad_to = sorted(v for v in SWAP.values() if v not in have)
    bad_from = sorted(k for k in SWAP if k in have)
    if bad_to or bad_from:
        sys.exit("ABORT: Unitres.pfs lacks %s / already has %s" % (bad_to, bad_from))


blob = build_cave(CAVE)
hook_van = b"\xe8" + struct.pack("<i", GET_UNIT_RESOURCE - (HOOK + 5))
hook_new = b"\xe8" + struct.pack("<i", CAVE - (HOOK + 5))
caves = [("cave_swap", CAVE, blob)]
hooks = [(HOOK, hook_van, hook_new)]

if __name__ == "__main__":
    check_units()
    if ("--apply" in sys.argv or "--undo" in sys.argv) and os.name != "nt":
        live = ["%s.exe (pid %d)" % (n, pid) for n in P.AOW_PROCS for pid, scratch in P._linux_aow_pids(n + ".exe")
                if not scratch]
        if live:
            sys.exit("ABORT: %s runs from the live tree -- close it first" % ", ".join(live))
    run("build_aowx_unit_swap", hooks, caves, SLOT, [])
