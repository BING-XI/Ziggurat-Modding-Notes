#!/usr/bin/env python
r"""
build_razebattle_nowalls_tc.py -- a manual raze battle at a walled city or a tower has no walls.
AoWTCPCK.dpl.  Companion to build_razebattle_tower.py (AoWEPACK.dpl).

REVERTED 2026-11-04 by the owner's choice, the day it was applied: build_razemaps_tc.py keeps the
walls, starts both armies inside on opposite sides and opens the gates to both sides instead.

THE BUG (player report 2026-11-04, manual city raze)
    The razer starts inside the city walls as side 0 ("attacker"), the raze militia stands
    outside as side 1, and the razer cannot leave: TCityWallDoor.CanMoveOn (0x406620) lets a mover
    through a standing gate only with ability 1 or 0x42 or when TCombatObject.GetSide == 1.  The
    militia's AI does not come in.  The battle cannot be won.

WHY THE STAGE-5 WALL FIX DID NOT COVER IT
    build_razebattle_tower.py clears the razer party's behind-wall byte [party+0x18] after AddArmy,
    the only input to TCombat.Initialize's wall branch, so no TCombatWall is built: auto-combat
    and ValidateWallCombat see no walls.  The manual map gets its walls elsewhere.  The city
    template TRndTacHsm.RandomMap loads (TCMaps\<footprint>c000.hsm, class 0x20108 case at
    0x4249F5) carries TCityWall / TCityWallDoor objects, and TCityWall.Activate (0x405538, VMT
    +0x94, inherited by the door) keeps them by the world map, not by the combat: a TCity at the
    battle's centre hex gives wall level [city+0x4C], a TTower gives 1, neither gives 0, and
    level 0 frees the object (0x4056A4).  So a walled city or any tower raised walls and a gate.
    Rebellion and loot are fast-only (owner|0x50, owner|0x90) and never reach the manual map.

THE FIX -- one hook, one cave
    0x0040569B  `8B 45 FC / 80 78 2D 00 / 75 49` (mov eax,[ebp-4]; cmp byte [eax+0x2D],0;
                jne 0x4056ED) -> jmp cave_nowall + 4 nop.  The four paths that set the level all
                join here; no .reloc entry in the 9 bytes; no jump lands inside them.
    cave_nowall (zone 0x44B100..0x44B1FF) replays the level test, then reads the live combat as
                [[AoWE.AoWHSMap]+0x120] (import cell 0x46E8D4, the map's CreateCombat/DestroyCombat
                slot) and, when its kind byte [combat+0x40] is 1, takes vanilla's level-0 exit
                0x4056A4: the wall or gate is removed exactly as for an unwalled city.  Otherwise
                0x4056ED, unchanged.
    Kind 1 is written by TExplorationSite.SetupCombat (0x557C1A17) and by build_razebattle_tower.py
    for every raze, rebellion and loot battle (and build_arena.py, fast-only).  An exploration
    site is never on a city or tower hex, so no vanilla battle changes.  Fall battles
    (build_flight_fall.py) keep kind 0 and keep their walls.
    The SetHitPoints return addresses build_combatlog_siege.py dispatches on (0x4056FD, 0x405727)
    do not move.

PIC: one call/pop anchor for the import cell; rel32 jumps back into TCityWall.Activate.  No RNG.
Surgical --undo.

    python build_scripts/build_razebattle_nowalls_tc.py            dry run + state
    python build_scripts/build_razebattle_nowalls_tc.py --emulate  run the cave under unicorn
    python build_scripts/build_razebattle_nowalls_tc.py --apply
    python build_scripts/build_razebattle_nowalls_tc.py --undo
    python build_scripts/build_razebattle_nowalls_tc.py --dis
"""
import os, struct, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm, jmp_to, run

P.TARGET = os.path.join(P.GAME, "AoWTCPCK.dpl")
P.IMAGE_BASE = 0x00400000

SLOT = (0x0044B100, 0x0044B200)
SITE = 0x0040569B                  # TCityWall.Activate: the wall-level test all four paths share
VANILLA = bytes.fromhex("8b45fc80782d007549")
FREE = 0x004056A4                  # vanilla level 0: UpdateMapFields + Free
KEEP = 0x004056ED                  # vanilla level > 0: hit points, wall list
FN = (0x00405538, 0x0040575C)      # TCityWall.Activate, for the interior-jump check
AOWHSMAP_CELL = 0x0046E8D4         # import cell -> AoWE.AoWHSMap (the world map variable)
MAP_COMBAT = 0x120                 # TAoWHSMap: the live combat (CreateCombat 0x55778737)
COMBAT_KIND = 0x40                 # TCombat: 1 = exploration-site interior / raze battle
ANCHOR = SLOT[0] + 5

CAVES = [("cave_nowall", SLOT[0], asm(f"""
        call {ANCHOR:#x}
        pop ecx
        mov eax, dword ptr [ebp-4]
        cmp byte ptr [eax+0x2d], 0
        je {FREE:#x}
        mov edx, dword ptr [ecx + {AOWHSMAP_CELL - ANCHOR:#x}]
        mov edx, dword ptr [edx]
        test edx, edx
        je {KEEP:#x}
        mov edx, dword ptr [edx+{MAP_COMBAT:#x}]
        test edx, edx
        je {KEEP:#x}
        cmp byte ptr [edx+{COMBAT_KIND:#x}], 1
        je {FREE:#x}
        jmp {KEEP:#x}
    """, SLOT[0]))]
HOOKS = [(SITE, VANILLA, jmp_to(SITE, SLOT[0], len(VANILLA)))]
INTERIOR = [(SITE, SITE + len(VANILLA), FN[0], FN[1])]


def emulate():
    """Run cave_nowall under unicorn with the module rebased to 0xEC0000.  The import cell, the
    world-map variable, the map, the combat and the wall are built in a heap region."""
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                                   UC_X86_REG_EBP, UC_X86_REG_ESP)
    BASE = 0x00EC0000
    rb = lambda va: va - P.IMAGE_BASE + BASE
    HEAP, STACK = 0x20000000, 0x30000000
    VAR, MAP, COMBAT, WALL = (HEAP + o for o in (0x100, 0x200, 0x600, 0x800))
    _n, cva, cblob = CAVES[0]
    failures = []

    def scenario(label, level, have_map, have_combat, kind, want):
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(BASE, 0x90000)
        uc.mem_map(HEAP, 0x10000)
        uc.mem_map(STACK - 0x10000, 0x10000)
        uc.mem_write(rb(cva), cblob)
        uc.mem_write(rb(AOWHSMAP_CELL), struct.pack("<I", VAR))
        uc.mem_write(VAR, struct.pack("<I", MAP if have_map else 0))
        uc.mem_write(MAP + MAP_COMBAT, struct.pack("<I", COMBAT if have_combat else 0))
        uc.mem_write(COMBAT + COMBAT_KIND, bytes([kind]))
        uc.mem_write(WALL + 0x2D, bytes([level]))
        ebp = STACK - 0x800
        uc.mem_write(ebp - 4, struct.pack("<I", WALL))
        regs = {UC_X86_REG_EBX: 0x11111111, UC_X86_REG_ESI: 0x22222222, UC_X86_REG_EDI: 0x33333333,
                UC_X86_REG_EBP: ebp, UC_X86_REG_ESP: ebp - 0x200}
        for r, v in regs.items():
            uc.reg_write(r, v)
        exits = {rb(FREE): "free", rb(KEEP): "keep"}
        got = []

        def on_code(u, addr, size, _ud):
            if addr in exits:
                got.append(exits[addr])
                u.emu_stop()
        uc.hook_add(UC_HOOK_CODE, on_code)
        uc.emu_start(rb(cva), 0, count=100)
        ok = got == [want]
        for r in regs:
            if uc.reg_read(r) != regs[r]:
                ok = False
                got.append("register %d clobbered" % r)
        if want == "free" and uc.reg_read(UC_X86_REG_EAX) != WALL:
            ok = False
            got.append("EAX is not the wall")
        if uc.mem_read(WALL + 0x2D, 1)[0] != level:
            ok = False
            got.append("wall level written")
        print("  %-46s -> %-5s %s" % (label, got[0] if got else "none", "ok" if ok else "FAIL %r" % (got,)))
        if not ok:
            failures.append(label)

    print("cave_nowall under unicorn, module at %08X:" % BASE)
    scenario("unwalled city (level 0), raze", 0, True, True, 1, "free")
    scenario("unwalled city (level 0), ordinary battle", 0, True, True, 0, "free")
    scenario("walled city, raze (kind 1)", 2, True, True, 1, "free")
    scenario("tower (level 1), raze (kind 1)", 1, True, True, 1, "free")
    scenario("walled city, ordinary siege (kind 0)", 3, True, True, 0, "keep")
    scenario("walled city, kind 2", 2, True, True, 2, "keep")
    scenario("walled city, no live combat", 2, True, False, 1, "keep")
    scenario("walled city, no world map", 2, False, False, 1, "keep")
    if failures:
        sys.exit("EMULATION FAILED: " + ", ".join(failures))
    print("all scenarios ok")


if __name__ == "__main__":
    if "--emulate" in sys.argv[1:]:
        emulate()
    else:
        run("build_razebattle_nowalls_tc", HOOKS, CAVES, SLOT, INTERIOR, sys.argv[1:])
