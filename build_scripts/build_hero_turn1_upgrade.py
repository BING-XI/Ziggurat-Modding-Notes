#!/usr/bin/env python3
r"""
AoW1 mod -- "turn1upgrade": a hero holding unspent skill points is OFFERED them.

FULL ANALYSIS: Modding Resources/Zig notes/01-combat-maths.md  section 5,
               "Hero skill points -- the budget, the price list, and the hero library"

================================================================================
THE PROBLEM, AS MEASURED (2026-09-22, live process + PBEM saves)
================================================================================
Set a leader to level 8 in the editor and it arrives in game with 44 of its 90
skill points unspent -- and NOTHING WILL EVER OFFER THEM.  The editor agrees the
points exist ("Skill Points 44/90" in Leader Properties); the game simply has no
path that opens the spend UI.

The level-up dialog is raised by THero.ValidateHeroUpgrade @0x55787D54, called
from THero.NewTurn @0x55787FE7 on the owner's turn.  Its trigger is a LAG, not an
event:

    if (hero.levelCache[+0x4C] < GetLevel())          ; GetLevel derives from XP [+0x48]
        hero.levelCache = GetLevel()
        raise THeroUpgradeEventLog(old -> new)        ; this IS the level-up dialog
        if (player[+0xA7] != 0) ExecuteUpgradeHeroAI  ; AI spends its own

⚠⚠ A level SET in the editor can never satisfy that condition.  THero.SetLevel
@0x55787750 writes BOTH `[+0x48] = LevelToExperience(level)` and `[+0x4C] = level`,
so cache == GetLevel() from the moment the map loads.  Measured live: Grozt at
cache 8 / XP 170, where LevelToExperience(8) is exactly 170.  The points stay
stranded until the hero naturally earns past the NEXT threshold -- level 9 at
XP 200 -- and everything banked below that is simply never offered.

So the fix is to create the lag artificially whenever a hero has points to spend.

================================================================================
WHY THE HOOK IS IN NewTurn AND NOT NewDay  (v1 was wrong -- corrected 2026-09-22)
================================================================================
v1 put the decrement in the day-1 branch of THero.NewDay @0x55786C3C, replacing
vanilla's skill-point confiscation there:

    55786C4B  cmp dword ptr [map+0x174], 1     ; the DAY COUNTER -> day 1 only
    55786CBA  mov dword ptr [ebx+0x50], eax    ; bank the unspent pool as a write-off

**It never fired.**  Measured with an out-of-band ReadProcessMemory poller across a
real PBEM game start: map loaded with `map[+0x174] == 1`, every leader read
`[+0x50] == 0`, and at the sample immediately before ValidateHeroUpgrade ran (XP
still exactly 170, i.e. pre-award) Grozt's cache already read 8, not 7.  All three
guards passed on those values, so the block itself did not execute for heroes at
game start.  `TPlayerControl.NewDay+0x27 @0x55754DCB` is the only incrementer of
the counter and `TAoWHSMap.Create+0x32E` the only other writer, so the gate value
is right -- but whatever dispatches per-unit NewDay does not reach heroes on the
first day.  Not chased further: NewTurn is provably on the path, so use it.

NewTurn IS proven live: the same poller watched XP move 170 -> 172 for Grozt and
45 -> 47 for the other three leaders on turn 1, and that award is emitted by
ValidateHeroUpgrade itself.

⭐ GENERALISABLE: three static guards all passing is not evidence the code ran.
Only an execution trace is.  This cost a full build-and-test cycle.

================================================================================
WHAT THIS PATCH DOES -- two sites, one cave
================================================================================
SITE 1  0x55786CB3, 10 bytes -> 10x nop.  Removes vanilla's day-1 confiscation
        so an unspent pool survives if that block ever does execute.  Both inbound
        jumps land on the run's boundaries (`je 0x55786CB3` from 0x55786CA0,
        `jne 0x55786CBD` from 0x55786CB1), so the whole run is safe to blank.
        ⚠ Kept even though the block was not observed to run: it is vanilla's only
        writer of [hero+0x50] in the module, and leaving it armed would let a
        confiscation land on any path that does reach it.

SITE 2  0x55787FE7, 5 bytes.  `call ValidateHeroUpgrade` retargeted to the cave --
        the call-retarget idiom: 4 displacement bytes change, nothing is displaced,
        and --undo is the original rel32.  The cave tail-jumps to the real
        ValidateHeroUpgrade, so its semantics are untouched.

C_TURN1 = 0x5584B000, PIC (three rel32 transfers, no absolute operand, no anchor).
  entry: EAX = hero, as ValidateHeroUpgrade expects.

    push ebx / mov ebx,eax
    call THero.GetSkillPoints @0x557875C4 / test eax,eax / jle done      ; guard 1
    mov eax,ebx / call THero.GetLevel @0x55787740
    movsx eax,al / movzx edx,byte [ebx+0x4C] / cmp eax,edx / jl done     ; guard 2
    cmp dl,1 / jbe done                                                  ; guard 3
    dec byte [ebx+0x4C]
  done: mov eax,ebx / pop ebx / jmp THero.ValidateHeroUpgrade @0x55787D54

ValidateHeroUpgrade then sees cache < GetLevel(), raises the dialog, and restores
the cache in the same call.  EDX/ECX are clobbered, which is safe: the call site
sets only EAX (`mov eax,esi` at 0x55787FE5) and ValidateHeroUpgrade overwrites its
third argument before reading it.

================================================================================
THE THREE GUARDS, AND WHY EACH IS LOAD-BEARING
================================================================================
1. GetSkillPoints() > 0.  The whole point: offer only when there is something to
   assign.  It is also what makes the behaviour self-limiting -- once the player
   spends, the guard stops firing.  A hero who declines the dialog keeps the points
   unoffered after day 1 (guard 0, v4).
2. GetLevel() >= levelCache.  ⚠⚠ THE DANGEROUS ONE.  [hero+0x4C] is tag 0x16 and
   is PERSISTED.  If the cache were ever above the XP-derived level, decrementing
   it would not be undone -- a permanent 10-point budget loss written into the
   save.  This guard makes the restore certain.
3. levelCache >= 2.  Floors the cache at 1; this write bypasses SetLevel's clamp.

SCOPE.  Every hero on day 1, on its owner's turn.  AI-owned heroes included;
ExecuteUpgradeHeroAI spends for them.  Later level-ups are vanilla's own lag.

RNG    -- no draw of any kind, neither generator referenced.  Re-run
          re_tools/rng_audit.py --owners after --apply (standing rule); not a P4
          site, so --hash is not needed.
MP     -- deterministic: two pure reads and one byte decrement, no clock, no RNG,
          identical on every peer.  [hero+0x4C] and [hero+0x50] are both already
          streamed (THero.ReadWrite tags 0x16 and 0x27), so the save format does
          not move.  ⚠ Standing rule: no mixed modded / unmodded multiplayer.
BINARY -- AoWEPACK.dpl only.  THero.NewTurn and THero.NewDay live nowhere else, so
          there is no AoWz.exe lockstep half.

================================================================================
GUARD 4 (v3, 2026-09-24) -- the PBEM day-1 LEADER is left alone
================================================================================
Coupled to build_pbem_leadersetup.py (stage 2, 07-ui.md section 10): on a PBEM game's day 1
a human player's leader gets the pre-game skill-point and sphere pages instead, and that
window's copy-back would overwrite whatever this prompt changed.  So C_TURN1 does NOT create
the lag for a hero that is its human player's leader in a PBEM game on day 1:

    call $+5 / pop ecx / add ecx, 0x558FA040 - anchor / mov ecx,[ecx]    ; map, PIC
    player = TPlayerList.GetPlayers([map+0x140], movsx [hero+0x24])       ; the hero's owner
    pbemday1.asm(map, player)  and  hero == [player+0xD4]   ->  skip the decrement

The predicate text comes from build_scripts/pbemday1.py, the SAME module that emits it into
build_pbem_leadersetup.py's three sites, so the four copies cannot drift.  [hero+0x24] is the
owner index THero.NewTurn itself filters on (0x55787FDC `cmp bl,[esi+0x24]`), and GetPlayers
returns list[i] whose [+0xA6] == i (TPlayerList.SetNumberOfPlayers 0x557546E2), so this is the
same TPlayer as the other three sites'.  Other heroes, other days and other game types are
unchanged.  ValidateHeroUpgrade still runs; only the ARTIFICIAL lag is withheld.

WHY THE GUARD LIVES HERE (an in-place re-tune) and not in a chain from build_pbem_leadersetup:
a chain would retarget this script's own `call` at 0x55787FE7, which this script's state
machine reads as foreign -- its --undo would then refuse.  In place, both scripts keep a
working --undo and neither depends on the other at run time.  The guard needs no code from
the other script: it only reads the map and the player.

Re-tune: --apply over an installed v2 or v3 (KNOWN_BODIES) rewrites the cave in place, no
backup.  Undo order: none required.  This script's --undo removes the whole feature, guard
included, and build_pbem_leadersetup.py accepts this cave either exactly as this script builds
it or fully absent (it refuses a v2 without the guard, which would give the leader both a
level-up prompt and the window).

================================================================================
GUARD 0 (v4, 2026-10-04) -- day 1 only
================================================================================
Owner's ruling: the prompt fires on turn 1 only.  v3 fired every turn while points were
unspent, so a declined prompt came back each turn.  C_TURN1 now resolves the map first (PIC,
held in ESI for guard 4) and skips straight to ValidateHeroUpgrade unless the day counter
[map+0x174] (pbemday1.MAP_DAY) is 1, or the map is nil.  Natural level-ups after day 1 are
untouched: they reach ValidateHeroUpgrade through vanilla's own cache lag.

================================================================================
GUARD 1 ON TWO POOLS (v5, 2026-12-16)
================================================================================
build_hero_attrpool.py split the pool: GetSkillPoints is now the skill pool (abilities) and
the attribute pool (stats) is its own.  Guard 1 calls that script's pinned E_MAX
(0x558AF020 = max(skill pool, attribute pool)), so a hero with points in either pool gets the
day-1 dialog.  COUPLED: apply build_hero_attrpool.py first (--apply refuses without it); undo
this script before undoing that one (its --undo refuses while this call lands in its slot).
kill_game now defers to aowepack_patch.kill_aow (reports a running game on Linux, stops it on
Windows only).

USAGE
    python build_scripts/build_hero_turn1_upgrade.py            # verify only
    python build_scripts/build_hero_turn1_upgrade.py --dis      # + cave disasm
    python build_scripts/build_hero_turn1_upgrade.py --apply    # also re-tunes v2/v3/v4 -> v5
    python build_scripts/build_hero_turn1_upgrade.py --undo     # surgical
"""
import hashlib
import os
import struct
import sys

sys.dont_write_bytecode = True          # a .pyc embeds the absolute source path -- never mint one
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pbemday1                         # noqa: E402  -- the shared PBEM day-1 predicate
from aowepack_patch import write_atomic, kill_aow  # noqa: E402

# game dir = two levels up from this script (<game>/Modding Resources/<subdir>/);
# override with the AOW_GAME_DIR environment variable.
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BACKUP_DIR = os.path.join(GAME, "backups")   # rule 2026-09-03: snapshots live here, never the game root

DLL = os.path.join(GAME, "AoWEPACK.dpl")
BACKUP = os.path.join(BACKUP_DIR, os.path.basename(DLL) + ".pre-turn1upgrade")

# ---------------------------------------------------------------- addresses ---
SITE_NEWDAY   = 0x55786CB3      # THero.NewDay day-1 confiscation block, 10 bytes
NEWDAY_LEN    = 0x0A            # .. 0x55786CBC; 0x55786CBD is a jump target

SITE_NEWTURN  = 0x55787FE7      # THero.NewTurn: call ValidateHeroUpgrade, 5 bytes
NEWTURN_LEN   = 0x05

F_SKILLPOINTS = 0x557875C4      # AoWE.THero.GetSkillPoints        EAX=hero -> EAX=points
F_POOLS_MAX   = 0x558AF020      # build_hero_attrpool.py E_MAX     EAX=hero -> max(skill, attribute)
F_GETLEVEL    = 0x55787740      # AoWE.THero.GetLevel              EAX=hero -> AL=level from XP
F_VALIDATE    = 0x55787D54      # AoWE.THero.ValidateHeroUpgrade   EAX=hero

OFF_LEVEL     = 0x4C            # THero level cache, 1 byte, streamed as tag 0x16
OFF_WRITEOFF  = 0x50            # THero skill-point write-off, streamed as tag 0x27

CAVE_BASE = 0x5584B000
C_TURN1   = 0x5584B000
CAVE_END  = 0x5584B100          # asserted zero-or-ours across this whole span (v2: 0x5584B080; grown
                                # for guard 4 -- the growth zone is proven zero by the known-body hash)

# guard 4 (v3): the PBEM day-1 leader -- see the docstring
F_GETPLAYERS  = 0x557544D0      # AoWE.TPlayerList.GetPlayers      EAX=list EDX=index -> EAX=player
V_AOWHSMAP    = 0x558FA040      # AoWE.AoWHSMap, the variable holding the map (reached PIC)
MAP_PLAYERS   = 0x140
OFF_OWNER     = 0x24            # TAbstractUnit owner player index, the byte NewTurn filters on

# earlier bodies this script installed: sha256 of the cave's non-zero prefix -> tag.
# --apply rewrites one of these in place; anything else in the span aborts.
KNOWN_BODIES = {
    "0e2742eb45cf86001a850d7003da007a49343cfd4410dacae58bfeca707f433f": "v2 2026-09-22, 46 B",
    "fb1fe5887a360b0ca94503c05e9c922187db5c00795f924248402260ec125ed2": "v3 2026-09-24, 129 B",
    "01d91b6a459379be092e9a21d26be3a726a29bf0ebb8906ccc968d4f55b2a419": "v4 2026-10-04, 140 B",
}

_BASE = None                    # VA = file_offset + _BASE, resolved from the PE


def rel32(frm_end, to):
    return struct.pack("<i", to - frm_end)


def orig_newday():
    """The 10-byte vanilla confiscation run, rebuilt rather than hard-coded."""
    return (bytes.fromhex("8bc3")                              # mov eax, ebx
            + b"\xE8" + rel32(SITE_NEWDAY + 2 + 5, F_SKILLPOINTS)
            + b"\x89\x43" + bytes([OFF_WRITEOFF]))             # mov [ebx+0x50], eax


def patched_newday():
    return b"\x90" * NEWDAY_LEN


def orig_newturn():
    return b"\xE8" + rel32(SITE_NEWTURN + 5, F_VALIDATE)


def patched_newturn():
    return b"\xE8" + rel32(SITE_NEWTURN + 5, C_TURN1)


SITES = {
    SITE_NEWDAY:  (orig_newday,  patched_newday,  NEWDAY_LEN,
                   "THero.NewDay day-1 confiscation block -> nops"),
    SITE_NEWTURN: (orig_newturn, patched_newturn, NEWTURN_LEN,
                   "THero.NewTurn: call ValidateHeroUpgrade -> C_TURN1"),
}


def off(va):
    return va - _BASE


def resolve_base(d):
    """Set the flat VA->offset delta from the CODE section, and assert every
    address this script touches really lives in CODE (a flat delta is silently
    wrong outside it)."""
    global _BASE
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    opt = struct.unpack_from("<H", d, pe + 20)[0]
    image_base = struct.unpack_from("<I", d, pe + 24 + 28)[0]
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        name = d[o:o + 8].rstrip(b"\0").decode("latin1")
        vsz, va, _rsz, ro = struct.unpack_from("<IIII", d, o + 8)
        if name != "CODE":
            continue
        lo, hi = image_base + va, image_base + va + vsz
        _BASE = lo - ro
        for a in (SITE_NEWDAY, SITE_NEWDAY + NEWDAY_LEN - 1, SITE_NEWTURN,
                  F_SKILLPOINTS, F_GETLEVEL, F_VALIDATE, CAVE_BASE, CAVE_END - 1):
            if not lo <= a < hi:
                sys.exit("ABORT: 0x%08X is outside CODE (0x%08X..0x%08X)" % (a, lo, hi))
        return
    sys.exit("ABORT: no CODE section in %s" % DLL)


def check_reloc(d):
    """⚠ A stale .reloc entry corrupts live code at every load and is invisible to
    every other static check (aow1-stale-reloc-corrupts-code).  Nothing here is
    displaced, but a pre-existing entry pointing INTO a rewritten run or into the
    cave span would relocate bytes we own.  Assert there are none."""
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    opt = struct.unpack_from("<H", d, pe + 20)[0]
    image_base = struct.unpack_from("<I", d, pe + 24 + 28)[0]
    rva, size = struct.unpack_from("<II", d, pe + 24 + 96 + 5 * 8)   # dir[5] = BASERELOC
    if not rva:
        return
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    foff = None
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        vsz, sva, _rsz, ro = struct.unpack_from("<IIII", d, o + 8)
        if sva <= rva < sva + max(vsz, _rsz):
            foff = ro + (rva - sva)
            break
    if foff is None:
        return
    owned = [(SITE_NEWDAY, NEWDAY_LEN), (SITE_NEWTURN, NEWTURN_LEN),
             (CAVE_BASE, CAVE_END - CAVE_BASE)]
    bad, end, p = [], foff + size, foff
    while p < end - 8:
        page, blk = struct.unpack_from("<II", d, p)
        if blk < 8:
            break
        for q in range(p + 8, p + blk, 2):
            e = struct.unpack_from("<H", d, q)[0]
            if e >> 12 == 0:
                continue
            t = image_base + page + (e & 0xFFF)
            if any(a <= t < a + n for a, n in owned):
                bad.append(t)
        p += blk
    if bad:
        sys.exit("ABORT: .reloc entries point into bytes this patch owns: %s"
                 % ", ".join("0x%08X" % b for b in bad))


# ------------------------------------------------------------- mini assembler --
def _ks():
    try:
        from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    except ImportError:
        sys.exit("keystone-engine not installed:  pip install keystone-engine")
    return Ks(KS_ARCH_X86, KS_MODE_32)


def asm_layout(frags, base):
    """frags: list of (label|None, text|callable(labels)->text|bytes|None). Text may use
    {LABEL} placeholders. Iterates to a fixed point so forward references settle."""
    ks = _ks()
    labels = {lab: base for lab, _ in frags if lab}
    for _ in range(8):
        va, out, seen = base, b"", {}
        for lab, item in frags:
            if lab:
                seen[lab] = va
            if item is None:
                continue
            if isinstance(item, (bytes, bytearray)):
                out += bytes(item)
                va += len(item)
                continue
            text = item(labels) if callable(item) else item.format(
                **{k: hex(v) for k, v in labels.items()})
            enc, _ = ks.asm(text, va)
            if enc is None:
                raise RuntimeError("keystone failed on: %s" % text)
            out += bytes(enc)
            va += len(enc)
        if seen == labels:
            return out
        labels = seen
    raise RuntimeError("cave layout did not converge")


def build_caves():
    """Return {cave_va: bytes}."""
    blob = asm_layout([
        (None,   "push ebx"),
        (None,   "push esi"),
        (None,   "mov ebx, eax"),
        # guard 0 (v4) -- day 1 only.  The map stays in ESI for guard 4; the Delphi register
        # convention preserves ESI across every call below.
        (None,   "call {ANCHOR}"),
        ("ANCHOR", "pop esi"),
        (None,   lambda L: "add esi, %d" % (V_AOWHSMAP - L["ANCHOR"])),
        (None,   "mov esi, dword ptr [esi]"),
        (None,   "test esi, esi"),
        (None,   "je {DONE}"),
        (None,   "cmp dword ptr [esi + %s], 1" % hex(pbemday1.MAP_DAY)),
        (None,   "jne {DONE}"),
        # guard 1 -- does this hero actually have anything to assign, in either pool? (v5)
        (None,   "mov eax, ebx"),
        (None,   "call %s" % hex(F_POOLS_MAX)),
        (None,   "test eax, eax"),
        (None,   "jle {DONE}"),
        # guard 2 -- only lag the cache when ValidateHeroUpgrade is certain to
        # restore it.  [hero+0x4C] is PERSISTED; an unrestored decrement is a
        # permanent 10-point budget loss written into the save.
        (None,   "mov eax, ebx"),
        (None,   "call %s" % hex(F_GETLEVEL)),
        (None,   "movsx eax, al"),
        (None,   "movzx edx, byte ptr [ebx + %s]" % hex(OFF_LEVEL)),
        (None,   "cmp eax, edx"),
        (None,   "jl {DONE}"),
        # guard 3 -- floor the cache at 1; this write bypasses SetLevel's clamp.
        (None,   "cmp dl, 1"),
        (None,   "jbe {DONE}"),
        # guard 4 (v3) -- the PBEM day-1 leader gets build_pbem_leadersetup.py's window
        # instead, whose copy-back would overwrite this prompt's choices.  ESI = map (guard 0).
        (None,   "movsx edx, byte ptr [ebx + %s]" % hex(OFF_OWNER)),
        (None,   "mov eax, dword ptr [esi + %s]" % hex(MAP_PLAYERS)),
        (None,   "call %s" % hex(F_GETPLAYERS)),
        (None,   "test eax, eax"),
        (None,   "je {DEC}"),
    ] + [(None, line) for line in pbemday1.asm("esi", "eax", "{DEC}")] + [
        (None,   "cmp dword ptr [eax + %s], ebx" % hex(pbemday1.PL_LEADER)),
        (None,   "je {DONE}"),
        ("DEC",  "dec byte ptr [ebx + %s]" % hex(OFF_LEVEL)),
        # tail-call the real thing with EAX = hero, exactly as the call site had it
        ("DONE", "mov eax, ebx"),
        (None,   "pop esi"),
        (None,   "pop ebx"),
        (None,   "jmp %s" % hex(F_VALIDATE)),
    ], C_TURN1)
    if len(blob) > CAVE_END - CAVE_BASE:
        raise RuntimeError("cave is %d bytes, the span is %d"
                           % (len(blob), CAVE_END - CAVE_BASE))
    # position-independence, checked PER INSTRUCTION (v3): the .dpl never loads at its
    # preferred base, so no memory operand may lack a base/index register and no immediate
    # outside a relative branch may look like an image VA.  (v2 scanned raw dwords, which
    # false-alarms on byte runs that straddle instructions once the cave holds an anchor.)
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    from capstone.x86 import X86_OP_IMM, X86_OP_MEM
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    seen = 0
    for i in md.disasm(blob, C_TURN1):
        seen += len(i.bytes)
        rel = i.mnemonic == "call" or i.mnemonic.startswith("j")
        for op in i.operands:
            if op.type == X86_OP_MEM and op.mem.base == 0 and op.mem.index == 0:
                raise RuntimeError("absolute memory operand at 0x%08X: %s %s"
                                   % (i.address, i.mnemonic, i.op_str))
            if (op.type == X86_OP_IMM and not rel
                    and 0x55700000 <= (op.imm & 0xFFFFFFFF) < 0x55A00000):
                raise RuntimeError("image-VA immediate at 0x%08X: %s %s"
                                   % (i.address, i.mnemonic, i.op_str))
    if seen != len(blob):
        raise RuntimeError("cave does not disassemble cleanly")
    return {C_TURN1: blob}


# ------------------------------------------------------------------ plumbing ---
def read_dll():
    if not os.path.exists(DLL):
        sys.exit("not found: %s" % DLL)
    with open(DLL, "rb") as f:
        d = bytearray(f.read())
    if _BASE is None:
        resolve_base(d)
    return d


def kill_game():
    """aowepack_patch.kill_aow: stops a running game on Windows (a loaded binary is locked
    there); on Linux it only reports one, and write_atomic's rename leaves it running."""
    if os.environ.get("AOW_GAME_DIR"):      # scratch guard: not the real install
        return
    kill_aow()


def require_attrpool(d):
    """v5's guard 1 calls build_hero_attrpool.py's E_MAX: its caves must be in place."""
    import build_hero_attrpool as A
    _hooks, caves, _addr = A.build()
    for name, va, blob in caves:
        if bytes(d[off(va):off(va) + len(blob)]) != blob:
            sys.exit("ABORT: build_hero_attrpool.py is not installed (%s @0x%08X); apply it first"
                     % (name, va))


def installed_known(d):
    """Tag of the earlier body in the cave span, if it is one this script wrote."""
    span = bytes(d[off(CAVE_BASE):off(CAVE_END)])
    nz = [i for i, b in enumerate(span) if b]
    if not nz:
        return None
    return KNOWN_BODIES.get(hashlib.sha256(span[:nz[-1] + 1]).hexdigest())


def state(d, caves):
    applied, vanilla = [], []
    for va, (orig_fn, patch_fn, n, _desc) in SITES.items():
        cur = bytes(d[off(va):off(va) + n])
        applied.append(cur == patch_fn())
        vanilla.append(cur == orig_fn())
    sites_patched = all(applied)
    for va, blob in caves.items():
        c = bytes(d[off(va):off(va) + len(blob)])
        applied.append(c == blob)
        vanilla.append(c == bytes(len(blob)))
    span = bytes(d[off(CAVE_BASE):off(CAVE_END)])
    used = sum(len(b) for b in caves.values())
    if all(applied) and not any(span[used:]):
        return "applied"
    if all(vanilla) and not any(span):
        return "vanilla"
    if sites_patched and installed_known(d):
        return "stale"          # our hooks + a known earlier body: re-tune in place
    return "mixed"


def show(d, caves):
    print("AoWEPACK.dpl  %s" % DLL)
    print("  a hero holding unspent skill points is offered them on day 1, on its owner's turn")
    for va in sorted(SITES):
        orig_fn, patch_fn, n, desc = SITES[va]
        cur = bytes(d[off(va):off(va) + n])
        tag = ("PATCHED" if cur == patch_fn() else
               "vanilla" if cur == orig_fn() else "*** FOREIGN ***")
        print("  site 0x%08X  %-8s  %2d B  %s" % (va, tag, n, desc))
        print("       now: %s" % cur.hex())
    for va, blob in sorted(caves.items()):
        c = bytes(d[off(va):off(va) + len(blob)])
        k = installed_known(d)
        t = ("PATCHED" if c == blob else
             "zero" if c == bytes(len(blob)) else
             "older body (%s)" % k if k else "*** FOREIGN ***")
        print("  cave 0x%08X  %-8s  %d bytes" % (va, t, len(blob)))
    print("  state: %s" % state(d, caves).upper())


def disassemble(caves):
    try:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    except ImportError:
        sys.exit("capstone not installed:  pip install capstone")
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    names = {F_SKILLPOINTS: "THero.GetSkillPoints", F_GETLEVEL: "THero.GetLevel",
             F_VALIDATE: "THero.ValidateHeroUpgrade"}
    for va, blob in sorted(caves.items()):
        print("\n---- 0x%08X  C_TURN1  (lag the cache when points are unspent)" % va)
        for i in md.disasm(bytes(blob), va):
            note = ""
            if i.mnemonic in ("call", "jmp"):
                try:
                    note = "  ; " + names.get(int(i.op_str, 16), "")
                except ValueError:
                    pass
            print("  %08X  %-22s %s %s%s" % (i.address, i.bytes.hex(), i.mnemonic,
                                             i.op_str, note.rstrip()))
    for va in sorted(SITES):
        orig_fn, patch_fn, _n, desc = SITES[va]
        print("\n---- site 0x%08X  %s" % (va, desc))
        for label, run in (("vanilla", orig_fn()), ("patched", patch_fn())):
            print("  %s  %s" % (label, run.hex()))
            for i in md.disasm(run, va):
                print("    %08X  %-22s %s %s" % (i.address, i.bytes.hex(),
                                                 i.mnemonic, i.op_str))


def check_space(d, caves):
    """Every byte of the cave span must be zero or already ours."""
    span = bytes(d[off(CAVE_BASE):off(CAVE_END)])
    ours = bytearray(CAVE_END - CAVE_BASE)
    for va, blob in caves.items():
        ours[va - CAVE_BASE:va - CAVE_BASE + len(blob)] = blob
    for i, b in enumerate(span):
        if b != 0 and b != ours[i]:
            sys.exit("ABORT: cave span byte 0x%08X = 0x%02X, neither zero nor ours"
                     % (CAVE_BASE + i, b))


def do_apply(d, caves):
    st = state(d, caves)
    if st == "applied":
        print("already applied -- nothing to do.")
        return
    if st == "mixed":
        sys.exit("ABORT: partially applied / foreign bytes present. Run --undo first.")
    require_attrpool(d)
    check_reloc(d)
    if st == "vanilla":
        check_space(d, caves)
        for va, (orig_fn, _p, n, _desc) in SITES.items():
            cur = bytes(d[off(va):off(va) + n])
            if cur != orig_fn():
                sys.exit("ABORT: 0x%08X is %s, expected %s"
                         % (va, cur.hex(), orig_fn().hex()))

    kill_game()
    if st == "vanilla":                     # ⚠ minted on --apply ONLY, from a PROVED-unpatched file
        import shutil
        os.makedirs(BACKUP_DIR, exist_ok=True)
        shutil.copy2(DLL, BACKUP)
        print("backup -> %s" % os.path.basename(BACKUP))
    else:
        print("re-tune in place over %s -- no backup (the file is patched)" % installed_known(d))

    d[off(CAVE_BASE):off(CAVE_END)] = bytes(CAVE_END - CAVE_BASE)   # an old tail cannot survive
    for va, blob in caves.items():
        d[off(va):off(va) + len(blob)] = blob
    for va, (_o, patch_fn, n, _desc) in SITES.items():
        d[off(va):off(va) + n] = patch_fn()
    write_atomic(DLL, d)
    print("APPLIED: 1 cave, %d sites." % len(SITES))


def do_undo(d, caves):
    st = state(d, caves)
    if st == "vanilla":
        print("not applied -- nothing to undo.")
        return
    if st == "stale":
        sys.exit("ABORT: an older body (%s) is installed; run --apply first so --undo zeroes "
                 "exactly what is there" % installed_known(d))
    for va, (orig_fn, patch_fn, n, _desc) in SITES.items():
        cur = bytes(d[off(va):off(va) + n])
        if cur not in (orig_fn(), patch_fn()):
            sys.exit("ABORT: 0x%08X is foreign (%s)" % (va, cur.hex()))
    for va, blob in caves.items():
        c = bytes(d[off(va):off(va) + len(blob)])
        if c not in (blob, bytes(len(blob))):
            sys.exit("ABORT: cave 0x%08X is foreign" % va)

    kill_game()
    for va, (orig_fn, _p, n, _desc) in SITES.items():
        d[off(va):off(va) + n] = orig_fn()
    for va, blob in caves.items():
        d[off(va):off(va) + len(blob)] = bytes(len(blob))
    write_atomic(DLL, d)
    print("UNDONE: %d sites restored, cave zeroed. No backup touched." % len(SITES))


def main():
    args = sys.argv[1:]
    d = read_dll()
    caves = build_caves()
    if "--dis" in args:
        disassemble(caves)
    if "--undo" in args:
        do_undo(d, caves)
    elif "--apply" in args:
        do_apply(d, caves)
    else:
        show(d, caves)
        if "--dis" not in args:
            print("\n(dry run -- pass --apply to write, --dis to disassemble the cave)")
        return
    show(read_dll(), caves)


if __name__ == "__main__":
    main()
