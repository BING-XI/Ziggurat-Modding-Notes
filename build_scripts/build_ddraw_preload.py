#!/usr/bin/env python
r"""
build_ddraw_preload.py -- in fullscreen, AoWz.exe loads cnc-ddraw (Ziggurat\ddraw.dll) at startup, so
the game's fullscreen is drawn as a borderless window instead of exclusive-mode DirectDraw.  Window
mode loads nothing.  AoWz.exe (exe_patch.py).  v2 2026-12-05; v1 2026-10-18 loaded it in every mode.

WHY
    The game never imports ddraw.dll.  It creates DirectDraw through COM (GFXEPACK and AoWSetup:
    CoCreateInstance(CLSID_DirectDraw)), and the CLSID's InprocServer32 is the absolute
    %SystemRoot%\system32\ddraw.dll, so a ddraw.dll in the game folder is never loaded (measured
    2026-10-18: only the system copy in the module list).  cnc-ddraw hooks that COM call once its
    DLL is in the process -- what its proxy DLLs exist to arrange.  Loading it ourselves at entry
    needs no third-party proxy.  Measured with a scratch launcher doing the same LoadLibraryA: the
    process then holds Ziggurat\ddraw.dll and d3d9.dll and no system ddraw.dll, and fullscreen and
    resolution switches work (owner, 2026-10-18).
    Fullscreen only (owner ruling 2026-12-05, "yes, absolutely ship cnc-ddraw"): a player's
    exclusive-mode fullscreen left a black screen that Ctrl+Alt+Del could not leave, twice, after
    quitting; cnc-ddraw draws fullscreen as a borderless window.  In Window mode it must not load:
    it makes the process DPI-aware, so with Window Zoom Off the window is drawn 1:1 and looks small.
    On machines whose DirectDraw reports no 16-bit display modes (the owner's: 32-bit only,
    640x480..3840x2160) it also supplies the modes the game's video list and AoWzSetup ask for.

THE SETTING  HKCU\Software\Triumph Studios\Age of Wonders Z\Video, both DWORD:
    "Display Mode"  read as the game reads it (AoWReg.TAoWRegistry.GetDisplayMode 0x5570476C:
                    absent = 1; low byte 0 = Window, anything else fullscreen).  The game writes it
                    at exit from the mode it is in, so an in-game switch takes effect on the next
                    start; the renderer is fixed for the session.
    "cnc-ddraw"     0 = never load it (the players' off switch, README); absent or other = load.
    A missing key, missing value or unreadable value takes the default; both must be non-zero.

THE PATCH
    Entry point 0x45995C, 6 B `push ebp / mov ebp,esp / add esp,-0x14` -> jmp cave_preload + nop.
    The cave reads the two values with RegOpenKeyExA / RegQueryValueExA / RegCloseKey and, when both
    are non-zero, calls LoadLibraryA("ddraw.dll"); then it replays the six bytes and resumes at
    0x459962 (build_window_zoom.py's hook).  All registers preserved.
    AoWz.exe imports none of those four functions.  The cave calls them through vcl30.dpl's own
    import slots (vcl30 imports all four; its .idata is byte-identical to the vanilla root copy and
    no Ziggurat script writes it), at vcl30's preferred slot VA + its load delta, the delta being
    [0x0045D56C] - 0x4133C0F8 (the exe's IAT slot for Forms.TApplication.GetExeName and that
    export's preferred VA) -- build_taskbar_icon.py's method.  v1 found LoadLibraryA by walking
    kernel32's exports instead; a second walk (advapi32) and its name strings do not fit the
    0x100 slot, and .hcol has no free space left.  The dry run checks every slot by name in the
    vcl30.dpl on disk.
    ddraw is not a KnownDLL, so "ddraw.dll" resolves to the game folder first.  With no ddraw.dll
    there, it loads the system copy, which COM would load moments later anyway.
    Nothing else loads ddraw.dll by name (import and string scan of every Ziggurat exe, .dpl and
    .dll, 2026-12-05): AoWzEd.exe and AoWDevEd.exe create DirectDraw through COM; AoWzSetup.exe's
    DllImport("ddraw.dll") uses the copy beside it for its mode list, on purpose.  Once the game's
    COM call has loaded the system ddraw.dll in Window mode, a later load by name gets that module.
    Wine: run-aow.sh and the README switch DirectDraw off for AoWz.exe (DllOverrides ddraw=""), so
    the LoadLibraryA fails in fullscreen; and without an override Wine prefers its builtin ddraw.

Slot 0x0062AE80-0x0062AF7F in .hcol, exclusive.  No randomness.
COUPLING: reads vcl30.dpl's import slots RegQueryValueExA 0x413E4238, RegOpenKeyExA 0x413E423C,
    RegCloseKey 0x413E4240, LoadLibraryA 0x413E4360 (preferred VAs) and the exe's IAT slot 0x45D56C.
    A change to vcl30.dpl's import table must re-check them (the dry run does).
RUNNING GAME: --apply/--undo write AoWz.exe only, so they stop if AoWz.exe from this folder is
    running instead of killing every AoW program (the map editor shares nothing with this patch).

USAGE
    python build_ddraw_preload.py [--dis]   verify / dry run
    python build_ddraw_preload.py --apply   (upgrades v1 in place: undo v1, apply v2)
    python build_ddraw_preload.py --undo    surgical, v2 or v1
"""
import os, sys, subprocess
sys.dont_write_bytecode = True
import exe_patch as X
from exe_patch import asm, jmp_to
from aowepack_patch import _linux_aow_pids

SLOT = (0x0062AE80, 0x0062AF80)
ENTRY, ENTRY_VAN, RESUME = 0x0045995C, bytes.fromhex("558bec83c4ec"), 0x00459962
IAT_GETEXENAME, GETEXENAME_PREF = 0x0045D56C, 0x4133C0F8      # exe IAT slot / vcl30 export VA
VCL = {"RegQueryValueExA": 0x413E4238, "RegOpenKeyExA": 0x413E423C,
       "RegCloseKey": 0x413E4240, "LoadLibraryA": 0x413E4360}  # vcl30.dpl import slots
HKCU, KEY_QUERY_VALUE = 0x80000001, 1
STRINGS = [("s_key", rb"Software\Triumph Studios\Age of Wonders Z\Video" + b"\0"),
           ("s_mode", b"Display Mode\0"),
           ("s_off", b"cnc-ddraw\0"),
           ("s_ddraw", b"ddraw.dll\0")]


def build():
    data, a, va = bytearray(), {}, SLOT[0]
    for name, s in STRINGS:
        a[name] = va + len(data)
        data += s
    cave = (va + len(data) + 3) & ~3
    src = f"""
        pushad
        mov ebx, dword ptr [{IAT_GETEXENAME:#x}]
        sub ebx, {GETEXENAME_PREF:#x}
        xor edi, edi
        inc edi
        push 1
        push 4
        push 0
        push esp
        push {KEY_QUERY_VALUE}
        push 0
        push {a['s_key']:#x}
        push {HKCU:#x}
        call dword ptr [ebx + {VCL['RegOpenKeyExA']:#x}]
        test eax, eax
        jne l_load
        mov eax, {a['s_mode']:#x}
        call query
        je l_off
        mov eax, {a['s_off']:#x}
        call query
        jne l_close
    l_off:
        xor edi, edi
    l_close:
        push dword ptr [esp]
        call dword ptr [ebx + {VCL['RegCloseKey']:#x}]
    l_load:
        test edi, edi
        je l_done
        push {a['s_ddraw']:#x}
        call dword ptr [ebx + {VCL['LoadLibraryA']:#x}]
    l_done:
        add esp, 12
        popad
        push ebp
        mov ebp, esp
        add esp, -0x14
        jmp {RESUME:#x}
    query:
        mov dword ptr [esp + 8], 4
        mov dword ptr [esp + 12], 1
        lea ecx, [esp + 8]
        push ecx
        add ecx, 4
        push ecx
        push 0
        push 0
        push eax
        push dword ptr [esp + 24]
        call dword ptr [ebx + {VCL['RegQueryValueExA']:#x}]
        test eax, eax
        je q_have
        mov byte ptr [esp + 12], 1
    q_have:
        cmp byte ptr [esp + 12], 0
        ret
    """
    code = asm(src, cave)
    caves = [("strings", va, bytes(data)), ("cave_preload", cave, code)]
    assert cave + len(code) <= SLOT[1], "cave_preload overflows its slot (%08X)" % (cave + len(code))
    return caves, [(ENTRY, ENTRY_VAN, jmp_to(ENTRY, cave, len(ENTRY_VAN)))]


def build_v1():
    """v1 (2026-10-18), byte for byte, so --apply can upgrade it and --undo can remove it."""
    k32, lla, ddraw, cave = 0x0062AE80, 0x0062AE90, 0x0062AEA0, 0x0062AEB0
    src = f"""
        pushad
        push {k32:#x}
        call dword ptr [0x45d39c]
        test eax, eax
        je Ldone
        mov ebx, eax
        mov eax, dword ptr [ebx+0x3c]
        mov eax, dword ptr [ebx+eax+0x78]
        test eax, eax
        je Ldone
        lea esi, [ebx+eax]
        mov ecx, dword ptr [esi+0x18]
        mov edx, dword ptr [esi+0x20]
        add edx, ebx
    Lname:
        dec ecx
        js Ldone
        mov edi, dword ptr [edx+ecx*4]
        add edi, ebx
        push ecx
        push esi
        mov esi, {lla:#x}
        mov ecx, 13
        repe cmpsb
        pop esi
        pop ecx
        jne Lname
        mov edx, dword ptr [esi+0x24]
        add edx, ebx
        movzx eax, word ptr [edx+ecx*2]
        mov edx, dword ptr [esi+0x1c]
        add edx, ebx
        mov eax, dword ptr [edx+eax*4]
        add eax, ebx
        push {ddraw:#x}
        call eax
    Ldone:
        popad
        push ebp
        mov ebp, esp
        add esp, -0x14
        jmp {RESUME:#x}
    """
    caves = [("str_kernel32", k32, b"kernel32.dll\0"), ("str_loadlibrarya", lla, b"LoadLibraryA\0"),
             ("str_ddraw", ddraw, b"ddraw.dll\0"), ("cave_preload", cave, asm(src, cave))]
    return caves, [(ENTRY, ENTRY_VAN, jmp_to(ENTRY, cave, len(ENTRY_VAN)))]


def check_vcl30():
    """Every borrowed slot is the import it is named for, in the vcl30.dpl and AoWz.exe on disk."""
    import pefile
    vcl = pefile.PE(os.path.join(X.GAME, "vcl30.dpl"), fast_load=True)
    vcl.parse_data_directories(directories=[0, 1])
    slots = {i.address: i.name.decode() for e in vcl.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}
    bad = ["%s %08X" % (n, va) for n, va in VCL.items() if slots.get(va) != n]
    pref = {vcl.OPTIONAL_HEADER.ImageBase + s.address: s.name.decode()
            for s in vcl.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
    if not pref.get(GETEXENAME_PREF, "").startswith("Forms.TApplication.GetExeName"):
        bad.append("vcl30 export %08X" % GETEXENAME_PREF)
    exe = pefile.PE(os.path.join(X.GAME, "AoWz.exe"), fast_load=True)
    exe.parse_data_directories(directories=[1])
    names = {i.address: i.name.decode() for e in exe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}
    if not names.get(IAT_GETEXENAME, "").startswith("Forms.TApplication.GetExeName"):
        bad.append("AoWz.exe IAT %08X" % IAT_GETEXENAME)
    print("  vcl30.dpl import slots: %s" % ("OK" if not bad else "WRONG: " + ", ".join(bad)))
    if bad:
        sys.exit("ABORT: a borrowed import slot moved; re-derive VCL / IAT_GETEXENAME")


def refuse_if_game_runs():
    """Replaces exe_patch's kill_aow for this script: AoWz.exe is the only file written."""
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AoWz.exe", "/NH"],
                             capture_output=True, text=True).stdout
        running = "aowz.exe" in out.lower()
    else:
        running = any(not scratch for _pid, scratch in _linux_aow_pids("AoWz.exe"))
    if running:
        sys.exit("ABORT: AoWz.exe is running from this folder; close it and run again")


def state(caves, hooks):
    d = open(os.path.join(X.GAME, "AoWz.exe"), "rb").read()
    hook_ok = all(d[X.va2off(d, va):X.va2off(d, va) + len(new)] == new for va, _van, new in hooks)
    img = bytearray(SLOT[1] - SLOT[0])
    for _n, va, b in caves:
        img[va - SLOT[0]:va - SLOT[0] + len(b)] = b
    lo = X.va2off(d, SLOT[0])
    return hook_ok and d[lo:lo + len(img)] == bytes(img)


if __name__ == "__main__":
    argv = sys.argv[1:]
    caves, hooks = build()
    v1_caves, v1_hooks = build_v1()
    check_vcl30()
    X.kill_aow = refuse_if_game_runs
    if state(v1_caves, v1_hooks):
        print("  AoWz.exe holds v1 (loads cnc-ddraw in every mode)")
        if "--apply" in argv or "--undo" in argv:
            X.run("build_ddraw_preload v1", v1_hooks, v1_caves, SLOT, argv=["--undo"])
            if "--undo" in argv:
                sys.exit(0)
        else:
            X.show(caves)
            print("\n(dry run -- nothing written; --apply upgrades v1 to v2)")
            sys.exit(0)
    X.run("build_ddraw_preload", hooks, caves, SLOT, argv=argv)
