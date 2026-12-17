r"""
highmem.py -- start an AoW binary with every free page below a limit reserved, so its heaps, image
buffers and surfaces are allocated above it.  Reproduces address-dependent faults that this machine
never shows on its own: here every allocation of a normal editor run sits below 256 MB.

Proved 2026-11-05 on the grey-editor-map report (12-re-toolchain.md §13.1): with the default limit,
an AoWzEd.exe copy beside the vanilla ILPACK.dpl shows the grey map view and raises the access
violation at 0x55210BD0; the shipped Ilpack.dpl draws normally with limits 0x10000000 and 0x50000000.

The process is created suspended, the reservation is made before any DLL or heap exists, and the
process is resumed and left running; kill it yourself (an editor's clean exit rewrites User
libraries).  Packages keep their preferred bases (all above 0x50000000).

    python re_tools/highmem.py                         AoWzEd.exe, reserve below 0x10000000
    python re_tools/highmem.py --exe AoWz.exe --below 50000000
    python re_tools/highmem.py --exe <path to a scratch copy>\AoWzEd.exe
    python re_tools/highmem.py --map <pid>             committed memory by address band
"""
import argparse, ctypes, os, sys
from ctypes import wintypes as W
from zignames import zigexe

GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
k32 = ctypes.WinDLL("kernel32", use_last_error=True)


class STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", W.DWORD), ("lpReserved", W.LPWSTR), ("lpDesktop", W.LPWSTR),
                ("lpTitle", W.LPWSTR), ("dwX", W.DWORD), ("dwY", W.DWORD), ("dwXSize", W.DWORD),
                ("dwYSize", W.DWORD), ("dwXCountChars", W.DWORD), ("dwYCountChars", W.DWORD),
                ("dwFillAttribute", W.DWORD), ("dwFlags", W.DWORD), ("wShowWindow", W.WORD),
                ("cbReserved2", W.WORD), ("lpReserved2", ctypes.c_void_p), ("hStdInput", W.HANDLE),
                ("hStdOutput", W.HANDLE), ("hStdError", W.HANDLE)]


class PROCINFO(ctypes.Structure):
    _fields_ = [("hProcess", W.HANDLE), ("hThread", W.HANDLE), ("dwProcessId", W.DWORD),
                ("dwThreadId", W.DWORD)]


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", W.DWORD), ("PartitionId", W.WORD),
                ("RegionSize", ctypes.c_size_t), ("State", W.DWORD), ("Protect", W.DWORD),
                ("Type", W.DWORD)]


k32.VirtualQueryEx.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.VirtualAllocEx.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_size_t, W.DWORD, W.DWORD]
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.OpenProcess.restype = W.HANDLE
MEM_COMMIT, MEM_RESERVE, MEM_FREE = 0x1000, 0x2000, 0x10000
MEM_PRIVATE, MEM_MAPPED = 0x20000, 0x40000


def regions(hp, limit=0x100000000):
    a = 0
    while a < limit:
        m = MBI()
        if not k32.VirtualQueryEx(hp, a, ctypes.byref(m), ctypes.sizeof(m)):
            return
        yield m
        a = (m.BaseAddress or 0) + m.RegionSize


def reserve_below(hp, limit):
    total = 0
    for m in list(regions(hp, limit)):
        base = m.BaseAddress or 0
        if m.State != MEM_FREE:
            continue
        start, end = max((base + 0xFFFF) & ~0xFFFF, 0x10000), min(base + m.RegionSize, limit)
        if end > start and k32.VirtualAllocEx(hp, start, end - start, MEM_RESERVE, 0x01):
            total += end - start
    return total


def show_map(pid):
    hp = k32.OpenProcess(0x0410, False, pid)
    if not hp:
        sys.exit("cannot open pid %d" % pid)
    bands = {}
    for m in regions(hp):
        if m.State == MEM_COMMIT and m.Type in (MEM_PRIVATE, MEM_MAPPED):
            b = m.BaseAddress or 0
            k = "<256 MB" if b < 0x10000000 else "<2 GB" if b < 0x80000000 else ">=2 GB"
            bands[k] = bands.get(k, 0) + m.RegionSize
    for k, v in bands.items():
        print("%-8s %8.1f MB committed private/mapped" % (k, v / 2**20))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default=zigexe.LIVE_EDITOR, help="name in Ziggurat\\, or a path")
    ap.add_argument("--below", default="10000000", help="hex limit (default 10000000 = 256 MB)")
    ap.add_argument("--map", type=int, metavar="PID", help="only print PID's memory by band")
    a = ap.parse_args()
    if a.map:
        return show_map(a.map)
    exe = a.exe if os.path.dirname(a.exe) else os.path.join(GAME, a.exe)
    if not os.path.isfile(exe):
        sys.exit("no such exe: " + exe)
    si, pi = STARTUPINFO(), PROCINFO()
    si.cb = ctypes.sizeof(si)
    if not k32.CreateProcessW(exe, None, None, None, False, 0x4, None, os.path.dirname(exe),
                              ctypes.byref(si), ctypes.byref(pi)):
        sys.exit("CreateProcess failed: %d" % ctypes.get_last_error())
    mb = reserve_below(pi.hProcess, int(a.below, 16)) / 2**20
    k32.ResumeThread(pi.hThread)
    print("pid %d  %s  reserved %.1f MB below 0x%s" % (pi.dwProcessId, exe, mb, a.below))


if __name__ == "__main__":
    main()
