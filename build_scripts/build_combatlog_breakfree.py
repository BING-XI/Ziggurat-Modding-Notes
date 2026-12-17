#!/usr/bin/env python
r"""
build_combatlog_breakfree.py -- the combat-log line for a thrall that breaks free.  AoWEPACK.dpl.
Owner request 2026-11-27, after a PBEM report (Hamardis 2026: the Dark Elves attacked their own
Giant and Dwarf Mole, which had changed sides when their Spider Queen masters died, and nothing on
screen said why).

    Spider Queen is slain                                       build_combatlog_endings.py / _replays.py
    With the death of his master, Giant is mentally liberated!  this script (owner's wording)

build_command_bond.py's rule DT (c_death, at TCombat.ObjectDestroyed's CheckTerminate call
0x55727591) moves every live unit Bound to a dying TCombatUnit to a combat player on the other side
(TCombatObject.SetCombatPlayer, vmt+0x68).  That happens inside the death, not as a combat action,
so no CA records it and no log line printed it.

THREE ENTRY STUBS, fixed (5-byte jmp, int3 pad to 8 B).  Each preserves every register.
  0x558A7000  bf_note   EAX = the thrall's combat object, already moved.  Called by
                        build_command_bond.py's c_death straight after its SetCombatPlayer.
                        First, in every context: a TCombatUnit with a unit link gets Liberated
                        (0x6E, build_liberated.py) through its strategic unit's vmt+0x94, when
                        0x6E is registered (GetAbility != nil) and the unit lacks it (vmt+0xA8).
                        It marks the freed unit for the rest of the battle with the broken chain.
                        In a live manual battle (cl_live): the line now, through cl_emit.  It follows
                        the master's "is slain", which build_combatlog_endings.py prints at
                        DestroyObject's entry, before the destruction reaches ObjectDestroyed.
                        Otherwise: the object joins the queue (8 entries; more are dropped).
  0x558A7008  bf_clear  queue := empty.  Called first thing in build_combatlog_replays.py's c_pre,
                        at tick 0 of every replayed action, before Play.
  0x558A7010  bf_flush  one line per queued object, through cl_emit_replay; queue := empty.  Called
                        at the end of build_combatlog_replays.py's c_post, after the action's deaths.
  0x558A7018..0x558A701F reserved (zero).

WHY A QUEUE
  In a replay the side change happens inside Play's Execute, before c_post prints the master's
  death; printing at c_post keeps the live order.  The queue also collects side changes nobody
  watches: an auto-resolve before its viewer opens, a slider seek (TCombatViewer.SetPosition
  Executes actions without Play), battles between other players.  bf_clear at each action's tick 0
  discards those: SetPosition sets the viewer's tick to -1 (0x557294E9), so the first action after
  a seek starts with c_pre.  So bf_flush only ever reads pointers queued during the Play that c_post
  closes, all objects of that replay's combat.  Auto-resolve is never logged live (cl_live is 0
  there, build_combatlog_lib.py), as for every other line.

STATE  AoWEPACK DATA raw slack 0x558E9BC0..0x558E9BFF (taken 2026-11-27 from the unused
  0x558E9BA0..0x558E9BFF block offered to build_combatlog_lib.py, which keeps 0x9BA0..0x9BBF):
  +0x00 count (dword), +0x04 8 combat-object pointers; 0x558E9BE4..0x558E9BFF spare.  File-backed
  zero, RW, reloc-free (checked).  Never written by --apply; only the running game writes it.

Rolls: none.  Game state: the Liberated status on the freed unit, granted on every peer by the same
c_death; otherwise the queue, the ring and the memo only.  Peers stay in step.
PIC: one call/pop/sub anchor per body; rel32 to build_combatlog_lib.py and the VCL thunks; the
literal and the state through the delta.  No absolute operand at all.
Slot 0x558A7000..0x558A73FF, exclusive (zero and reloc-free 2026-11-27).

COUPLINGS
  * Needs build_combatlog_lib.py (cl_emit, cl_emit_replay, cl_name, cl_live).
  * Callers: build_command_bond.py (c_death -> bf_note) and build_combatlog_replays.py (c_pre ->
    bf_clear, c_post -> bf_flush).  Each includes its calls only when this script's stubs are
    present (stubs_present(), read at their build time).  Apply this script first, then re-apply
    both callers.
UNDO
  A plain --undo refuses while any rel32 call reaches the slot.  --undo --detach first re-applies
  build_command_bond.py and build_combatlog_replays.py with the stubs treated as absent (environment
  BF_ABSENT=1), so their calls go, then zeroes the slot.  Both callers keep working unchanged.

    python build_scripts/build_combatlog_breakfree.py            dry run + state
    python build_scripts/build_combatlog_breakfree.py --apply
    python build_scripts/build_combatlog_breakfree.py --undo --detach
    python build_scripts/build_combatlog_breakfree.py --dis
"""
import os, re, struct, subprocess, sys
sys.dont_write_bytecode = True

import aowepack_patch as P
from aowepack_patch import asm

SLOT = (0x558A7000, 0x558A7400)
STUB_SZ = 8
ENTRIES = ["bf_note", "bf_clear", "bf_flush"]
STUB = {n: SLOT[0] + STUB_SZ * i for i, n in enumerate(ENTRIES)}
assert STUB == {"bf_note": 0x558A7000, "bf_clear": 0x558A7008, "bf_flush": 0x558A7010}, \
    "the entry addresses are a fixed contract"
RESERVED = (0x558A7018, 0x558A7020)
LIT_VA = 0x558A7020
BODY_VA = 0x558A7080
QMAX = 8

STATE = (0x558E9BC0, 0x558E9C00)
Q_COUNT, Q_ITEMS = STATE[0], STATE[0] + 4
assert Q_ITEMS + 4 * QMAX <= STATE[1]

# build_combatlog_lib.py (fixed stubs)
CL_EMIT, CL_EMIT_REPLAY, CL_NAME, CL_LIVE = 0x5589AC00, 0x5589AC08, 0x5589AC10, 0x5589AC20
# VCL thunks
LSTRCAT = 0x55701188          # eax = @dest, edx = src value
LSTRCLR = 0x55701140          # eax = @dest
LSTRARRCLR = 0x55701148       # eax = @first, edx = count
# Liberated (build_liberated.py): granted here when registered and missing
LIBERATED = 0x6E
IS_CLASS = 0x557010C0
GETABILITY = 0x557501C0       # TAbilityControl.GetAbility (eax = control, edx = id) -> ability / nil
AOWHSSET = 0x558FA044         # AoWE.AoWHSSet variable; ability control at +0x80
TCOMBATUNIT_VMT = 0x55715A94

PREFIX = "With the death of his master, "       # owner, 2026-11-27
SUFFIX = " is mentally liberated!"

HERE = os.path.dirname(os.path.abspath(__file__))


def _check_wire():
    t = open(os.path.join(HERE, "build_combatlog_lib.py")).read()
    for n, va in (("cl_emit", CL_EMIT), ("cl_emit_replay", CL_EMIT_REPLAY), ("cl_name", CL_NAME),
                  ("cl_live", CL_LIVE)):
        assert re.search(r'"%s": 0x%X' % (n, va), t), "library entry %s moved" % n


_check_wire()


def lstr(s):
    """Delphi const AnsiString: refcount -1, length, chars, NUL, 4-aligned."""
    b = struct.pack("<iI", -1, len(s)) + s.encode("latin1") + b"\0"
    return b + b"\0" * (-len(b) % 4)


LIT_PRE = LIT_VA + 8                                # the chars = the LStr value
LIT_SUF = LIT_VA + len(lstr(PREFIX)) + 8


def anchor(at):
    return f"call 0x{at + 5:X}\npop edi\nsub edi, 0x{at + 5:X}\n"


def name_line(emit):
    """ESI = combat object, EDI = delta: PREFIX + name + SUFFIX -> emit.  Two LStr slots on the
    stack: [esp] the name, [esp+4] the line."""
    return f"""
        push 0
        push 0
        mov  edx, esp
        mov  eax, esi
        call 0x{CL_NAME:X}
        lea  eax, [esp+4]
        lea  edx, [edi + 0x{LIT_PRE:X}]
        call 0x{LSTRCAT:X}
        lea  eax, [esp+4]
        mov  edx, [esp]
        call 0x{LSTRCAT:X}
        lea  eax, [esp+4]
        lea  edx, [edi + 0x{LIT_SUF:X}]
        call 0x{LSTRCAT:X}
        mov  eax, [esp+4]
        call 0x{emit:X}
        mov  eax, esp
        mov  edx, 2
        call 0x{LSTRARRCLR:X}
        add  esp, 8
    """


def body_note(va):
    pre = "pushad\nmov esi, eax\n"
    at = va + len(asm(pre, va))
    return pre + anchor(at) + f"""
        test esi, esi
        jz   n_out
        mov  eax, esi
        lea  edx, [edi + 0x{TCOMBATUNIT_VMT:X}]
        call 0x{IS_CLASS:X}
        test al, al
        jz   n_log
        mov  eax, dword ptr [esi + 0x4c]
        test eax, eax
        jz   n_log
        mov  eax, dword ptr [edi + 0x{AOWHSSET:X}]
        test eax, eax
        jz   n_log
        mov  eax, dword ptr [eax + 0x80]
        mov  edx, {LIBERATED:#x}
        call 0x{GETABILITY:X}
        test eax, eax
        jz   n_log
        mov  eax, esi
        mov  edx, {LIBERATED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0xa8]
        test al, al
        jnz  n_log
        mov  eax, dword ptr [esi + 0x4c]
        mov  edx, {LIBERATED:#x}
        mov  ecx, dword ptr [eax]
        call dword ptr [ecx + 0x94]
    n_log:
        call 0x{CL_LIVE:X}
        test eax, eax
        jz   n_queue
        {name_line(CL_EMIT)}
        jmp  n_out
    n_queue:
        mov  ecx, dword ptr [edi + 0x{Q_COUNT:X}]
        cmp  ecx, {QMAX}
        jae  n_out
        mov  dword ptr [edi + ecx*4 + 0x{Q_ITEMS:X}], esi
        inc  ecx
        mov  dword ptr [edi + 0x{Q_COUNT:X}], ecx
    n_out:
        popad
        ret
    """


def body_clear(va):
    pre = "pushad\n"
    at = va + len(asm(pre, va))
    return pre + anchor(at) + f"""
        xor  eax, eax
        mov  dword ptr [edi + 0x{Q_COUNT:X}], eax
        popad
        ret
    """


def body_flush(va):
    pre = "pushad\n"
    at = va + len(asm(pre, va))
    return pre + anchor(at) + f"""
        mov  ebx, dword ptr [edi + 0x{Q_COUNT:X}]
        xor  eax, eax
        mov  dword ptr [edi + 0x{Q_COUNT:X}], eax
        cmp  ebx, {QMAX}
        jbe  f_ok
        mov  ebx, {QMAX}
    f_ok:
        xor  ebp, ebp
    f_lp:
        cmp  ebp, ebx
        jae  f_out
        mov  esi, dword ptr [edi + ebp*4 + 0x{Q_ITEMS:X}]
        inc  ebp
        test esi, esi
        jz   f_lp
        {name_line(CL_EMIT_REPLAY)}
        jmp  f_lp
    f_out:
        popad
        ret
    """


def build():
    caves, bodies, va = [], {}, BODY_VA
    for n, fn in (("bf_note", body_note), ("bf_clear", body_clear), ("bf_flush", body_flush)):
        b = asm(fn(va), va)
        caves.append((n, va, b))
        bodies[n] = va
        va = (va + len(b) + 0xF) & ~0xF
    assert va <= SLOT[1], "bodies overflow the slot"
    stubs = b"".join(b"\xE9" + struct.pack("<i", bodies[n] - (STUB[n] + 5)) + b"\xCC" * (STUB_SZ - 5)
                     for n in ENTRIES)
    image = bytearray(SLOT[1] - SLOT[0])
    image[0:len(stubs)] = stubs
    lit = lstr(PREFIX) + lstr(SUFFIX)
    image[LIT_VA - SLOT[0]:LIT_VA - SLOT[0] + len(lit)] = lit
    assert LIT_SUF == LIT_VA + len(lstr(PREFIX)) + 8
    assert LIT_VA - SLOT[0] + len(lit) <= BODY_VA - SLOT[0]
    for _n, cva, b in caves:
        image[cva - SLOT[0]:cva - SLOT[0] + len(b)] = b
    return bytes(image), caves, bodies


IMAGE, CAVES, BODIES = build()


def check_pic():
    """Every anchor's sub constant is its return address; no absolute operand; every DLL address
    goes through EDI; every rel32 call lands on a known routine."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    ok = {CL_EMIT, CL_EMIT_REPLAY, CL_NAME, CL_LIVE, LSTRCAT, LSTRCLR, LSTRARRCLR, IS_CLASS, GETABILITY}
    for name, va, blob in CAVES:
        ins = list(md.disasm(blob, va))
        assert sum(len(x.bytes) for x in ins) == len(blob), "%s does not disassemble cleanly" % name
        anchors = 0
        for i, x in enumerate(ins):
            if x.mnemonic == "call" and x.op_str == hex(x.address + 5):
                s = ins[i + 2]
                assert ins[i + 1].op_str == "edi" and s.mnemonic == "sub" and \
                    int(s.op_str.split(",")[1], 16) == x.address + 5, "bad anchor at %08X" % x.address
                anchors += 1
                continue
            if (x.mnemonic in ("call", "jmp") or x.mnemonic.startswith("j")) and not x.op_str.startswith("dword"):
                t = int(x.op_str, 16)
                assert t in ok or va <= t < va + len(blob), "%s %s to %08X" % (name, x.mnemonic, t)
            for m in re.finditer(r"\[(0x[0-9a-f]+)\]", x.op_str):
                sys.exit("ABORT: absolute operand at %08X: %s" % (x.address, x.op_str))
            for m in re.finditer(r"\[(\w+)(?: \+ \w+\*4)? \+ (0x55[0-9a-f]{6})\]", x.op_str):
                if m.group(1) != "edi":
                    sys.exit("ABORT: DLL address off a register other than the delta at %08X" % x.address)
            if re.search(r"(^|, )0x55[0-9a-f]{6}$", x.op_str) and x.mnemonic not in ("call", "jmp") \
                    and not x.mnemonic.startswith("j") and x.mnemonic != "sub":
                sys.exit("ABORT: immediate DLL address at %08X: %s" % (x.address, x.op_str))
        assert anchors == 1, "%s: expected one anchor, found %d" % (name, anchors)


check_pic()


def stubs_present(d=None):
    """True when the three stubs are E9 jumps into this slot's body area with int3 pads -- what the
    two callers test at their build time.  BF_ABSENT=1 in the environment forces False (used by
    --undo --detach)."""
    if os.environ.get("BF_ABSENT") == "1":
        return False
    if d is None:
        d = open(P.TARGET, "rb").read()
    o = P.va2off(d, SLOT[0])
    for i in range(len(ENTRIES)):
        s = d[o + STUB_SZ * i:o + STUB_SZ * (i + 1)]
        if s[0] != 0xE9 or s[5:] != b"\xCC" * (STUB_SZ - 5):
            return False
        t = SLOT[0] + STUB_SZ * i + 5 + struct.unpack_from("<i", s, 1)[0]
        if not RESERVED[1] <= t < SLOT[1]:          # any build's body area
            return False
    return True


def callers_into_slot(d):
    return [v for v in P.rel32_into(d, SLOT[0] - 1, SLOT[1]) if not SLOT[0] <= v < SLOT[1]]


def check_state(d):
    o = P.va2off(d, STATE[0])
    n = STATE[1] - STATE[0]
    assert not any(d[o:o + n]), "state %08X-%08X is not zero in the file" % STATE
    assert not P.relocs_in(d, *STATE), ".reloc entry inside the state block"
    for s in os.listdir(HERE):
        if s.endswith(".py") and s != os.path.basename(__file__):
            t = open(os.path.join(HERE, s), encoding="utf-8", errors="replace").read()
            if re.search(r"0x558E9B[C-F][0-9A-F]\s*[,)=]", t, re.I) and "build_combatlog_breakfree" not in t:
                sys.exit("ABORT: %s also names an address in the state block" % s)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="combat log: a thrall breaks free (AoWEPACK.dpl)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--detach", action="store_true",
                    help="with --undo: first re-apply the two callers without their calls")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args(argv)

    d = bytearray(open(P.TARGET, "rb").read())
    print("build_combatlog_breakfree -- %s" % P.TARGET)
    check_state(d)
    zo, zh = P.va2off(d, SLOT[0]), P.va2off(d, SLOT[1] - 1) + 1
    assert zh - zo == len(IMAGE), "slot crosses a section boundary"
    zone = bytes(d[zo:zh])
    if zone == IMAGE:
        state = "INSTALLED"
    elif not any(zone):
        state = "ZERO"
    elif stubs_present(d) and not any(zone[RESERVED[0] - SLOT[0]:RESERVED[1] - SLOT[0]]):
        state = "OLDER BUILD"
    else:
        state = "FOREIGN"
    rl = P.relocs_in(d, SLOT[0], SLOT[1])
    callers = callers_into_slot(d)
    used = max(va + len(b) for _n, va, b in CAVES) - SLOT[0]
    print("  slot %08X-%08X: %s   (image %d of %d B)" % (SLOT[0], SLOT[1], state, used, len(IMAGE)))
    for n in ENTRIES:
        print("    %08X  %-9s -> body %08X" % (STUB[n], n, BODIES[n]))
    print("  state %08X-%08X: zero in the file, reloc-free" % STATE)
    print("  .reloc in slot: %s" % (", ".join("%08X" % v for v in rl) or "none"))
    print("  rel32 callers into the slot: %s" % (", ".join("%08X" % v for v in callers) or "none"))
    if a.dis:
        P.show(CAVES)
    if rl:
        sys.exit("ABORT: .reloc entries inside the slot")
    if state == "FOREIGN":
        sys.exit("ABORT: slot holds bytes this script did not write")
    if not (a.apply or a.undo):
        print("\nstate: %s\n(dry run -- nothing written)" % state)
        return
    if a.apply and state == "INSTALLED":
        print("\nalready installed -- nothing to do")
        return
    if a.undo and state == "ZERO":
        print("\nalready zero -- nothing to do")
        return
    if a.undo and callers:
        if not a.detach:
            sys.exit("ABORT: callers still reach the slot -- use --undo --detach")
        env = dict(os.environ, BF_ABSENT="1")
        for s in ("build_command_bond.py", "build_combatlog_replays.py"):
            print("\n  -- detaching: %s --apply (BF_ABSENT=1)" % s)
            subprocess.run([sys.executable, os.path.join(HERE, s), "--apply"], env=env, check=True)
        d = open(P.TARGET, "rb").read()
        callers = callers_into_slot(d)
        if callers:
            sys.exit("ABORT: callers remain after detaching: %s" % callers)
    P.kill_aow()
    with open(P.TARGET, "r+b") as f:
        f.seek(zo)
        f.write(IMAGE if a.apply else bytes(len(IMAGE)))
    back = open(P.TARGET, "rb").read()
    assert back[zo:zh] == (IMAGE if a.apply else bytes(len(IMAGE))), "slot did not stick"
    print("\n%s" % ("APPLIED" if a.apply else "UNDONE -- slot zeroed"))


if __name__ == "__main__":
    main(sys.argv[1:])
