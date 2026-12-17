#!/usr/bin/env python
r"""
aowepack_patch.py -- shared helpers for the build scripts (2026-09-24).

Each script owns its own sites and cave slot; this module only reads and writes the bytes it is
told to.  Conventions (project CLAUDE.md): dry run by default, verify-before-write, no snapshot
(the --undo is surgical), and a live file is written whole by rename (write_atomic, 2026-12-16):
never truncated or patched in place under a running game.
"""
import os, sys, struct, subprocess, stat

sys.dont_write_bytecode = True
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TARGET = os.path.join(GAME, "AoWEPACK.dpl")
IMAGE_BASE = 0x55700000
AOW_PROCS = ("AoW", "AoWz", "AoWCompat", "AoWzCompat", "AoWDevEd", "AoWzEd", "AoWEd", "AoWSetup")


def asm(src, va):
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    enc, _ = Ks(KS_ARCH_X86, KS_MODE_32).asm(src, va)
    return bytes(enc)


def _linux_aow_pids(name):
    """(pid, scratch) for each process named `name` (the Wine process's name is the exe's).  scratch:
    it runs from a copy under /tmp (another session's launch test), which locks no live file."""
    out = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if open("/proc/%s/comm" % pid).read().strip() != name:
                continue
            cmd = open("/proc/%s/cmdline" % pid, "rb").read().decode("latin1").lower()
            cwd = os.readlink("/proc/%s/cwd" % pid)
        except OSError:
            continue
        out.append((int(pid), cwd.startswith("/tmp/") or "\\tmp\\" in cmd or "/tmp/" in cmd))
    return out


def kill_aow():
    """Windows: stop each running AoW exe, because a loaded binary is locked there.  Linux:
    nothing is locked and a file is replaced by rename (write_atomic), so a game or the editor is
    left running on the files it started with and is only reported.  A process is found by its
    name, which the sandbox of a command may hide (12-re-toolchain.md, "Writing a live file")."""
    if os.name == "nt":
        for n in AOW_PROCS:
            if subprocess.run(["taskkill", "/F", "/IM", n + ".exe"], capture_output=True,
                              text=True).returncode == 0:
                print("  killed running %s.exe" % n)
        return
    for n in AOW_PROCS:
        for pid, scratch in _linux_aow_pids(n + ".exe"):
            print("  %s.exe is running (pid %d%s): it keeps the files it started with until it is closed"
                  % (n, pid, ", a copy under /tmp" if scratch else ""))


def write_atomic(path, data, expect=None):
    """Write `data` to `path` whole: a temporary file in the same folder, then a rename over the
    target.  A program that has the old file open or mapped, a running game or the editor, keeps
    the old file: nothing is changed under it.  Truncating a loaded module in place does change
    it: on Linux the kernel then hands the running process the file's stored bytes without the
    loader's fixups (2026-12-15, AoWTCPCK.dpl under a running game; 12-re-toolchain.md, "Writing
    a live file").  `expect`: the bytes the caller read from `path` before it built `data`; if the
    file holds anything else by now (another session wrote meanwhile), nothing is written and
    RuntimeError names the file.  The file's mode is kept, and the target is read back once."""
    path, data = os.path.abspath(path), bytes(data)
    name = os.path.basename(path)
    if not data and os.path.exists(path) and os.path.getsize(path):
        raise RuntimeError("refusing to replace a non-empty %s with an empty file" % name)
    if expect is not None and open(path, "rb").read() != bytes(expect):
        raise RuntimeError("%s changed while this script ran: run it again" % name)
    tmp = os.path.join(os.path.dirname(path), ".%s.tmp-%d" % (name, os.getpid()))
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.chmod(tmp, stat.S_IMODE(os.stat(path).st_mode))
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    if open(path, "rb").read() != data:
        raise RuntimeError("%s does not hold what was written to it" % name)


def sections(d):
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt = struct.unpack_from("<H", d, e + 20)[0]
    return e, [struct.unpack_from("<IIII", d, e + 24 + opt + 40 * i + 8) for i in range(nsec)]


def va2off(d, va):
    rva = va - IMAGE_BASE
    for vsize, vaddr, rsize, raw in sections(d)[1]:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raw + (rva - vaddr)
    sys.exit("ABORT: VA %08X is in no section" % va)


# The shared level walk (build_maplevel4.py v6): twin_strict jumps to strict6, whose inline chain
# is the shared numbering's and which loads the disabled mask as a dword.
TWIN_STRICT = 0x55844100
SHARED_CHAIN = bytes([3, 0, 1, 2, 4] + list(range(6, 30)))
DWORD_MASK_LOAD = bytes.fromhex("8B9F1C040000")         # mov ebx, dword ptr [edi+0x41C]


def shared_walk_installed(d=None):
    """True when twin_strict (0x55844100) leads to build_maplevel4.py v6's strict6.  A script
    that jumps to twin_strict for slots 5..29 must not be applied over v4/v5 (0..4, byte mask)."""
    d = d if d is not None else open(TARGET, "rb").read()
    o = va2off(d, TWIN_STRICT)
    if d[o] != 0xE9:
        return False
    t = va2off(d, TWIN_STRICT + 5 + struct.unpack_from("<i", d, o + 1)[0])
    body = bytes(d[t:t + 96])
    return SHARED_CHAIN in body and DWORD_MASK_LOAD in body


def require_shared_walk(argv=None):
    """Abort an --apply when the shared walk is missing (dry runs only report it)."""
    argv = sys.argv[1:] if argv is None else argv
    ok = shared_walk_installed()
    print("  shared level walk (build_maplevel4.py v6): %s" % ("installed" if ok else "MISSING"))
    if not ok and "--apply" in argv:
        sys.exit("ABORT: apply build_maplevel4.py v6 first")


def relocs_in(d, lo, hi):
    e = sections(d)[0]
    rva, size = struct.unpack_from("<II", d, e + 24 + 136)
    if not size:
        return []
    off = va2off(d, IMAGE_BASE + rva)
    end, hits = off + size, []
    while off < end:
        page, blk = struct.unpack_from("<II", d, off)
        if blk < 8:
            break
        for k in range((blk - 8) // 2):
            ent = struct.unpack_from("<H", d, off + 8 + 2 * k)[0]
            va = IMAGE_BASE + page + (ent & 0xFFF)
            if ent >> 12 and va < hi and va + 4 > lo:
                hits.append(va)
        off += blk
    return hits


def rel32_into(d, lo, hi):
    """VAs of any E8/E9 rel32 anywhere in the file that lands strictly inside (lo, hi)."""
    hits = []
    for vsize, vaddr, rsize, raw in sections(d)[1]:
        for i in range(raw, raw + min(vsize or rsize, rsize) - 5):
            if d[i] in (0xE8, 0xE9):
                src = IMAGE_BASE + vaddr + (i - raw)
                t = src + 5 + struct.unpack_from("<i", d, i + 1)[0]
                if lo < t < hi:
                    hits.append(src)
    return hits


def short_into(d, lo, hi, fn_lo, fn_hi):
    """Relative jumps inside [fn_lo, fn_hi) (capstone) whose target falls strictly inside (lo, hi).
    Jumps that start inside [lo, hi) are the replaced bytes' own and are ignored.  fn_lo must be an
    instruction boundary."""
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    o = va2off(d, fn_lo)
    bad = []
    for ins in Cs(CS_ARCH_X86, CS_MODE_32).disasm(bytes(d[o:o + fn_hi - fn_lo]), fn_lo):
        if lo <= ins.address < hi:
            continue
        if ins.mnemonic.startswith("j") or ins.mnemonic == "call":
            try:
                t = int(ins.op_str, 16)
            except ValueError:
                continue
            if lo < t < hi:
                bad.append(ins.address)
    return bad


def jmp_to(src, dst, length):
    return b"\xE9" + struct.pack("<i", dst - (src + 5)) + b"\x90" * (length - 5)


def show(blobs):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    for name, va, blob in blobs:
        print("\n  ---- %s @%08X (%d B)" % (name, va, len(blob)))
        for ins in md.disasm(blob, va):
            print("    %08X  %-22s %s %s" % (ins.address, ins.bytes.hex(" "), ins.mnemonic, ins.op_str))


def run(title, hooks, caves, slot, interior_checks, argv=None, reloc_ok=()):
    """hooks: [(va, vanilla, installed)]; caves: [(name, va, blob)]; slot: (lo, hi) owned zone.
    interior_checks: [(lo, hi, fn_lo, fn_hi)] hook ranges that must receive no foreign jumps.
    reloc_ok: VAs whose .reloc entry is expected and kept -- a repointed VMT slot, whose new
    value is another address inside this image, so the rebase delta still applies to it."""
    import argparse
    ap = argparse.ArgumentParser(description=title)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--dis", action="store_true")
    a = ap.parse_args(argv)

    d = bytearray(open(TARGET, "rb").read())
    print("%s -- %s" % (title, TARGET))
    lo, hi = slot
    assert all(lo <= va and va + len(b) <= hi for _n, va, b in caves), "cave outside its slot"
    spans = sorted((va, va + len(b), n) for n, va, b in caves)
    for (a0, a1, an), (b0, b1, bn) in zip(spans, spans[1:]):
        assert a1 <= b0, "caves overlap: %s ends %08X, %s starts %08X" % (an, a1, bn, b0)
    states = []
    for va, van, new in hooks:
        o = va2off(d, va)
        cur = bytes(d[o:o + len(van)])
        st = "vanilla" if cur == van else "installed" if cur == new else "FOREIGN " + cur.hex(" ")
        states.append(st)
        print("  hook %08X  %s" % (va, st))
    zo, zh = va2off(d, lo), va2off(d, hi)
    zone = bytes(d[zo:zh])
    ours = all(bytes(d[va2off(d, va):va2off(d, va) + len(b)]) == b for _n, va, b in caves)
    print("  slot %08X-%08X: %s" % (lo, hi, "zero" if not any(zone) else "our caves" if ours else "NOT ZERO"))
    rl = [v for va, van, _ in hooks for v in relocs_in(d, va, va + len(van))] + relocs_in(d, lo, hi)
    missing = [v for v in reloc_ok if v not in rl]
    if missing:
        sys.exit("ABORT: expected .reloc entry missing at %s" % ", ".join("%08X" % v for v in missing))
    rl = [v for v in rl if v not in reloc_ok]
    inner = []
    for ilo, ihi, flo, fhi in interior_checks:
        inner += rel32_into(d, ilo, ihi) + short_into(d, ilo, ihi, flo, fhi)
    print("  .reloc under hooks/slot: %s" % (", ".join("%08X" % v for v in rl) or "none"))
    print("  jumps into a hook's interior: %s" % (", ".join("%08X" % v for v in inner) or "none"))
    if a.dis:
        show(caves)
    if not hooks:       # a slot reached only from other binaries: the slot alone is the state
        state = "VANILLA" if not any(zone) else "INSTALLED" if ours else "MIXED"
    else:
        state = "VANILLA" if all(s == "vanilla" for s in states) else \
            "INSTALLED" if all(s == "installed" for s in states) and ours else "MIXED"
    print("state: %s" % state)
    if any(s.startswith("FOREIGN") for s in states):
        sys.exit("ABORT: a hook site holds foreign bytes")
    if rl or inner:
        sys.exit("ABORT: a .reloc entry or an interior jump conflicts with a hook")
    if not (a.apply or a.undo):
        print("\n(dry run -- nothing written)")
        return
    if a.apply and state == "INSTALLED":
        print("\nalready installed -- nothing to do")
        return
    if a.undo and state == "VANILLA" and not any(zone):
        print("\nalready vanilla -- nothing to do")
        return
    if a.apply and any(zone) and not ours and all(s == "vanilla" for s in states):
        sys.exit("ABORT: slot %08X-%08X is not zero" % (lo, hi))
    kill_aow()
    out = bytearray(d)
    out[zo:zh] = b"\0" * (zh - zo)
    if a.apply:
        for _n, va, blob in caves:
            o = va2off(d, va)
            out[o:o + len(blob)] = blob
    for va, van, installed in hooks:
        o = va2off(d, va)
        out[o:o + len(van)] = installed if a.apply else van
    write_atomic(TARGET, out, expect=d)
    back = open(TARGET, "rb").read()
    for va, van, installed in hooks:
        o = va2off(back, va)
        assert back[o:o + len(van)] == (installed if a.apply else van), "%08X did not stick" % va
    print("\n%s" % ("APPLIED" if a.apply else "UNDONE -- hooks vanilla, slot zeroed"))
