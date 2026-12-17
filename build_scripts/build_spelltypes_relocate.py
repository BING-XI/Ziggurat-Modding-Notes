#!/usr/bin/env python
r"""
build_spelltypes_relocate.py -- AoWTC.SpellTypes moves to a 512-entry table, so spells can take ids
131-511.  AoWTCPCK.dpl.  Owner's request 2026-11-03, after every id 79-99 was used (Crack's Call took
99 the same day).

WHY  SpellTypes[id] is each spell's tactical-combat class (0 = never cast in battle).  Vanilla
declares it byte[0..130] at DATA 0x004672F4, and the next byte is live data (BreathHit 0x00467378,
then BreathDir 0x004673A8, the breath-cone tables).  A spell above 130 has no slot: the bound-checked
reads fault, the book's unbounded read returns breath data.  Inioch's AoWx did this move
(Inioch/AoWx_to_Zig--But_wait_there_s_more/patch scripts/patch_spelltypes_relocate_v1.py, 2026-10);
⚠ his site list misses the vanilla read at 0x004159EC, so his script would have left one site on
the old table.  ⚠ His first attempt (build_spelltypes_bounds_fix.py) widened the bounds and wrote
ids 200/202 in place, corrupting BreathDir[5]: never write past 130 without the move.

WHAT (a pure byte patch; no code)
  1. A 512-byte table at CODE 0x00460000 (the code section's zero tail, which runs to 0x00466BAC;
     the highest cave below it ends 0x0044E0D7).  Entries 0..130 are copied from the LIVE table
     (Ziggurat's classes for 79-99 and 109 included); 131..511 start at 0.
  2. The 12 code reads [reg + 0x004672F4] (census: every dword in CODE and DATA that points into the
     old table) and the DATA pointer 0x004693F8 (read at 0x0040B3FA) -> 0x00460000.  All 13 keep
     their .reloc entries: the new address is in-image too.
  3. The 9 bound pairs [0,130] -> [0,511].  Each is used only by the bound instructions in front of
     those reads (13 of them; census of every `bound` in CODE).
  4. The export AoWTC.SpellTypes -> 0x00460000, so AoWz.exe's import [0x45EBEC] (the spell book's
     filters) binds to the new table by name.  AoWzEd.exe does not import it.
  The old table stays in place, unread.

WRITERS  every script that sets a SpellTypes byte resolves the table through spelltypes.py (the
export entry), so it writes the live table before and after the move.  checks() aborts if a dword
in the image still points at the old table outside the 13 sites.

UNDO copies entries 0..130 back to the old table first (so classes set after the move survive),
then restores every site.  It refuses while any entry 131..511 is non-zero: those spells would lose
their class.

Not done here: the book's id >= 100 filters in AoWz.exe (build_tierresearch_exe.py and
build_magictab_tiername.py drop them), and cave_catchup's id range (build_dual_sphere.py).

RNG none.  Table zone 0x00460000-0x004601FF, exclusive.

    python build_scripts/build_spelltypes_relocate.py            dry run + state
    python build_scripts/build_spelltypes_relocate.py --apply
    python build_scripts/build_spelltypes_relocate.py --undo
"""
import os, struct, sys
sys.dont_write_bytecode = True
import aowepack_patch as P
import spelltypes as ST

P.TARGET = ST.TCPCK
P.IMAGE_BASE = ST.IMAGE_BASE

OLD, OLD_LEN = ST.OLD_VA, ST.OLD_LEN
NEW, NEW_LEN = ST.NEW_VA, ST.NEW_LEN
READS = [0x00414DCB, 0x004159EF, 0x00418766, 0x0041884F, 0x00418BB3, 0x00418F8E, 0x00419601,
         0x0041DEF3, 0x0041EC51, 0x004233B3, 0x004274F6, 0x004280C0]      # disp32 positions
PTR_SLOT = 0x004693F8
BOUNDS = [0x0040CDC4, 0x00415120, 0x004180E8, 0x0041B034, 0x0041E00C, 0x0041EDF0, 0x00423428,
          0x00427628, 0x004288A0]
CODE_END = 0x00466BAC


def u32(d, va):
    return struct.unpack_from("<I", d, P.va2off(d, va))[0]


def state(d):
    st = {}
    for va in READS + [PTR_SLOT]:
        v = u32(d, va)
        st["%08X" % va] = "old" if v == OLD else "new" if v == NEW else "FOREIGN %08X" % v
    for va in BOUNDS:
        lh = struct.unpack_from("<ii", d, P.va2off(d, va))
        st["bound %08X" % va] = "old" if lh == (0, OLD_LEN - 1) else "new" if lh == (0, NEW_LEN - 1) \
            else "FOREIGN %d,%d" % lh
    rva = struct.unpack_from("<I", d, ST.export_cell(d))[0]
    st["export"] = "old" if rva == OLD - P.IMAGE_BASE else "new" if rva == NEW - P.IMAGE_BASE \
        else "FOREIGN %08X" % rva
    return st


def checks(d, where):
    """Every dword in CODE/DATA pointing into the live table is one of the 13 sites, the sites are
    reads with .reloc entries, and the table zone is reloc-free and inside CODE."""
    lo, n = (OLD, OLD_LEN) if where == "old" else (NEW, NEW_LEN)
    relocs = set(P.relocs_in(d, 0x00401000, 0x0046C000))
    _e, secs = P.sections(d)
    stray = []
    for vsize, vaddr, rsize, raw in secs[:2]:                      # CODE, DATA
        for i in range(raw, raw + min(vsize, rsize) - 3):
            v = struct.unpack_from("<I", d, i)[0]
            if lo <= v < lo + n:
                va = P.IMAGE_BASE + vaddr + (i - raw)
                # only a relocated dword is an address; 0x004308B0 (the straddle of `mov dword
                # [eax+0x418],0x46`) reads 0x00460000 and is not one
                if va in relocs and va not in READS and va != PTR_SLOT:
                    stray.append(va)
    if stray:
        sys.exit("ABORT: dwords pointing into the table outside the 13 known sites: %s"
                 % ", ".join("%08X" % v for v in stray))
    missing = [va for va in READS + [PTR_SLOT] if va not in relocs]
    if missing:
        sys.exit("ABORT: no .reloc entry at %s" % ", ".join("%08X" % v for v in missing))
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for va in READS:
        o = P.va2off(d, va)
        ins = None
        for back in range(2, 5):
            cand = next(md.disasm(bytes(d[o - back:o - back + 12]), va - back), None)
            if cand and cand.address + cand.size >= va + 4 and cand.address + cand.size <= va + 5:
                ins = cand
                break
        ops = [s.strip() for s in ins.op_str.split(",")] if ins else []
        mem = [k for k, s in enumerate(ops) if "%#x]" % OLD in s or "%#x]" % NEW in s]
        read = ins is not None and len(mem) == 1 and (
            ins.mnemonic in ("movzx", "movsx", "cmp") or (ins.mnemonic == "mov" and mem[0] == 1))
        if not read:
            sys.exit("ABORT: %08X is not a table read (%s)" % (va, ins and ins.mnemonic + " " + ins.op_str))
    zone = [v for v in P.relocs_in(d, NEW, NEW + NEW_LEN)]
    if zone or NEW + NEW_LEN > CODE_END:
        sys.exit("ABORT: the table zone holds .reloc entries or leaves CODE")


def main():
    apply_, undo = "--apply" in sys.argv, "--undo" in sys.argv
    d = bytearray(open(P.TARGET, "rb").read())
    print("build_spelltypes_relocate -- %s" % P.TARGET)
    st = state(d)
    vals = set(st.values())
    for k, v in st.items():
        if v != "old" and v != "new":
            print("  %-15s %s" % (k, v))
    if any(v.startswith("FOREIGN") for v in vals) or len(vals) != 1:
        print("  sites: %s" % ", ".join("%s=%s" % kv for kv in st.items()))
        sys.exit("ABORT: the sites are mixed or foreign")
    where = vals.pop()
    o_old, o_new = P.va2off(d, OLD), P.va2off(d, NEW)
    old_tab, new_tab = bytes(d[o_old:o_old + OLD_LEN]), bytes(d[o_new:o_new + NEW_LEN])
    checks(d, where)
    print("  13 sites + 9 bound pairs + export: %s table" % where.upper())
    if where == "old":
        print("  zone %08X-%08X: %s" % (NEW, NEW + NEW_LEN - 1, "zero" if not any(new_tab) else "NOT ZERO"))
        if any(new_tab):
            sys.exit("ABORT: the table zone is not zero")
    else:
        high = [i for i in range(OLD_LEN, NEW_LEN) if new_tab[i]]
        print("  ids above 130 with a class: %s" % (", ".join("%d=%#x" % (i, new_tab[i]) for i in high) or "none"))
        print("  old table %s the new one's 0..130" % ("matches" if old_tab == new_tab[:OLD_LEN] else "is stale against"))
    print("state: %s" % ("VANILLA" if where == "old" else "INSTALLED"))
    if not (apply_ or undo):
        print("\n(dry run -- nothing written)")
        return
    if (apply_ and where == "new") or (undo and where == "old"):
        print("\nnothing to do")
        return
    out = bytearray(d)
    if apply_:
        out[o_new:o_new + NEW_LEN] = old_tab + bytes(NEW_LEN - OLD_LEN)
        target, hi = NEW, NEW_LEN - 1
    else:
        high = [i for i in range(OLD_LEN, NEW_LEN) if new_tab[i]]
        if high:
            sys.exit("ABORT: ids %s hold a class above 130 -- undo their scripts first" % high)
        out[o_old:o_old + OLD_LEN] = new_tab[:OLD_LEN]
        out[o_new:o_new + NEW_LEN] = bytes(NEW_LEN)
        target, hi = OLD, OLD_LEN - 1
    for va in READS + [PTR_SLOT]:
        struct.pack_into("<I", out, P.va2off(out, va), target)
    for va in BOUNDS:
        struct.pack_into("<ii", out, P.va2off(out, va), 0, hi)
    struct.pack_into("<I", out, ST.export_cell(out), target - P.IMAGE_BASE)
    changed = [i for i in range(len(d)) if d[i] != out[i]]
    P.kill_aow()
    P.write_atomic(P.TARGET, out, expect=d)
    back = open(P.TARGET, "rb").read()
    assert back == bytes(out), "the write did not stick"
    assert ST.table_va(back) == target
    print("\n%s (%d bytes changed)" % ("APPLIED" if apply_ else "UNDONE", len(changed)))


if __name__ == "__main__":
    main()
