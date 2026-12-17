#!/usr/bin/env python
r"""
build_aowzsetup.py -- builds Ziggurat\AoWzSetup.exe, the settings program and launcher that replaces
AoWSetup.exe (owner, 2026-10-18).  Source: Modding Resources\AoWzSetup\AoWzSetup.cs.

Compiled with the .NET Framework 4 C# compiler that ships with Windows
(%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe), x86, WinForms.  No new dependency for players:
.NET Framework 4.8 is part of Windows 10 and 11.

On Linux (from 2026-11-26): Roslyn from a .NET SDK (DOTNET_ROOT, else ~/.dotnet; its newest
sdk/*/Roslyn/bincore/csc.dll) against the .NET Framework 4.8 reference assemblies Mono ships
(ZIG_NETFX_REFS, else the newest /usr/share/wine/mono/wine-mono-*/lib/mono/4.8-api).  /langversion:5
keeps the source within what Windows' csc.exe compiles.  The exe is written beside the target and
renamed over it, so a running AoWzSetup keeps its old file and nothing is closed.

LOOK (owner, 2026-10-18: "the same artistic elements as AoWSetup")
    Taken at build time from the VANILLA root files and embedded as resources: TLoaderForm's
    MainImage (398x449 BMP, DFM Picture.Data) -> main.bmp, AoWSetup.exe's icon -> setup.ico (also the
    exe icon), startbtn.wav (AoWSetup plays <exe dir>\startbtn.wav on Play!; Ziggurat never had a
    copy, so the Ziggurat AoWSetup was silent).  Home = borderless MainImage with the four flat bold
    buttons at AoWSetup's DFM rectangles (y 416); Settings = AoWSetup's two-tab dialog at its DFM
    coordinates, Window Zoom in the row Language used.  Scaled for DPI.
    Icon (owner, 2026-10-19): the dragon purple and mirrored left-to-right, as build_icon_purple.py
    made AoWz.exe's -- its RECOLOUR (palette 1 and 9, the two reds) and the same flip.  AoWSetup's
    group holds one image, 32x32 4 bpp; anything else aborts the build.

UPDATES TAB (owner, 2026-10-19)
    Ask before installing / Install automatically / Off = update.ps1's HKCU\...\Age of Wonders Z\
    Updater "Mode" Ask / Auto / Off (REG_SZ).  Read as update.ps1 reads it: without case, anything
    else = its default Ask.  OK writes it; a changed choice also runs update.ps1 -Register (64-bit
    PowerShell, no window), the installer's own call, which removes the "Ziggurat updater" task for
    Off and recreates it for Ask/Auto.  So Off stops the background check at once, and leaving Off
    brings the task back (it had removed itself).  Not run where Modding Resources sits beside the
    exe: in the author's tree a task would install a release over the working copy.
    ZigUpdater.cmd still turns Off back to Ask (owner ruling 2026-09-29), and the update window
    writes Mode too; the tab shows what is stored each time Settings opens.
    Check for Updates (2026-11-26, owner: players choose the frequency, up to hourly): Hourly /
    Daily / Weekly / Monthly = Updater "Every", read the same way (anything else = Daily), greyed
    while Off is selected.  OK writes it; a change to or from Hourly also runs -Register, which
    gives the task its hourly trigger or takes it away.

WHAT IT REPLACES (AoWSetup.exe TLoaderForm, read 2026-10-18; Zig notes/07-ui.md §22)
    Every AoWSetup setting, same registry values and encodings under
    HKCU\Software\Triumph Studios\Age of Wonders Z, plus Video\"Window Zoom" (build_window_zoom.py):
    Video mode (Window = Display Mode 0 at 640x480, else 1 + size; sizes from the same 16-bit
    DirectDraw enumeration), Allow Resolution Switches, Sound Quality (0-3, default 3), Use
    DirectSound, Detail Level (Workspace, 0-2, default 2), Skip Intro, Auto Save (default 1),
    Log Token Events, Auto Debug Save, Startup Directory, SMTP Server, Attachment Directory
    (trailing backslash added, as AoWSetup does), Local Email Address.
    Left out: Language (AoWSetup's list holds only "English") and Debug Mode (AoWSetup shows it
    but never writes it).  Play / Editor save, then start AoWz.exe / AoWzEd.exe from the setup's
    own folder (AoWSetup started Root Directory\AoWz.exe and a nonexistent aowed.exe).

USAGE
    python build_aowzsetup.py           compile into Modding Resources\AoWzSetup\ (dry run)
    python build_aowzsetup.py --apply   compile to Ziggurat\AoWzSetup.exe
    python build_aowzsetup.py --undo    delete Ziggurat\AoWzSetup.exe
    On Windows, --apply and --undo first close a running AoWzSetup.exe.
"""
import glob, os, sys, struct, subprocess
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))
assert os.path.isdir(os.path.join(GAME, "Release")), "GAME does not look like the Ziggurat folder"
SRC_DIR = os.path.join(GAME, "Modding Resources", "AoWzSetup")
SRC = os.path.join(SRC_DIR, "AoWzSetup.cs")
ICO = os.path.join(SRC_DIR, "AoWzSetup.ico")
BMP = os.path.join(SRC_DIR, "main.bmp")
WAV = os.path.join(SRC_DIR, "startbtn.wav")
ROOT = os.path.dirname(GAME)                 # the vanilla install: AoWSetup.exe, startbtn.wav
TARGET = os.path.join(GAME, "AoWzSetup.exe")
CSC = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Microsoft.NET", "Framework", "v4.0.30319", "csc.exe")


def _newest(paths):
    """The path whose version-number parts sort highest (8.0.428 > 8.0.99)."""
    import re
    key = lambda p: [int(n) for n in re.findall(r"\d+", p)]
    return max(paths, key=key) if paths else None


def compiler():
    """The csc command line with its references, for this OS."""
    if os.name == "nt":
        return [CSC, "/nologo", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll"]
    root = os.environ.get("DOTNET_ROOT") or os.path.expanduser("~/.dotnet")
    dotnet = os.path.join(root, "dotnet")
    csc = _newest(glob.glob(os.path.join(root, "sdk", "*", "Roslyn", "bincore", "csc.dll")))
    refs = os.environ.get("ZIG_NETFX_REFS") or \
        _newest(glob.glob("/usr/share/wine/mono/wine-mono-*/lib/mono/4.8-api"))
    if not (os.path.isfile(dotnet) and csc):
        sys.exit("ABORT: no .NET SDK with Roslyn (set DOTNET_ROOT)")
    if not refs or not os.path.isfile(os.path.join(refs, "mscorlib.dll")):
        sys.exit("ABORT: no .NET Framework 4.8 reference assemblies (set ZIG_NETFX_REFS)")
    return [dotnet, csc, "/nologo", "/noconfig", "/nostdlib+", "/langversion:5"] + \
        ["/r:" + os.path.join(refs, a + ".dll")
         for a in ("mscorlib", "System", "System.Drawing", "System.Windows.Forms")]


def extract_icon(exe, out):
    """First RT_GROUP_ICON of exe -> .ico file."""
    import pefile
    pe = pefile.PE(exe)
    groups, icons = None, {}
    for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id == 14 and groups is None:
            groups = t.directory.entries[0].directory.entries[0].data.struct
        if t.id == 3:
            for e in t.directory.entries:
                icons[e.id] = e.directory.entries[0].data.struct
    assert groups is not None, "no icon group in %s" % exe
    grp = pe.get_data(groups.OffsetToData, groups.Size)
    _r, _t, count = struct.unpack_from("<HHH", grp, 0)
    entries, blobs = [], []
    for i in range(count):
        w, h, cc, r, planes, bpp, size, nid = struct.unpack_from("<BBBBHHIH", grp, 6 + 14 * i)
        blob = pe.get_data(icons[nid].OffsetToData, icons[nid].Size)
        entries.append((w, h, cc, r, planes, bpp, len(blob)))
        blobs.append(blob)
    off = 6 + 16 * count
    head = struct.pack("<HHH", 0, 1, count)
    for (w, h, cc, r, planes, bpp, size), blob in zip(entries, blobs):
        head += struct.pack("<BBBBHHII", w, h, cc, r, planes, bpp, size, off)
        off += size
    open(out, "wb").write(head + b"".join(blobs))


def purple_mirrored(ico):
    """Rewrites the .ico in place: palette reds -> build_icon_purple's purples, XOR and AND bitmaps
    mirrored left-to-right (4 bpp rows reverse by nibble, the 1 bpp mask by bit; row order stays)."""
    from build_icon_purple import RECOLOUR
    d = bytearray(open(ico, "rb").read())
    count = struct.unpack_from("<H", d, 4)[0]
    for i in range(count):
        size, off = struct.unpack_from("<II", d, 6 + 16 * i + 8)
        hsize, w, h2, _planes, bpp = struct.unpack_from("<IiiHH", d, off)
        assert (hsize, w, h2, bpp, size) == (40, 32, 64, 4, 744), \
            "icon image %d is not 32x32 4 bpp (%r)" % (i, (hsize, w, h2, bpp, size))
        pal, xor = off + 40, off + 40 + 64
        mask = xor + 32 * 16
        for idx, (van, zig) in RECOLOUR.items():
            assert tuple(d[pal + 4 * idx:pal + 4 * idx + 3][::-1]) == van, "palette %d is not red" % idx
            d[pal + 4 * idx:pal + 4 * idx + 3] = bytes(zig[::-1])
        for y in range(32):
            row = xor + 16 * y
            px = [d[row + x // 2] >> 4 if x % 2 == 0 else d[row + x // 2] & 15 for x in range(32)][::-1]
            d[row:row + 16] = bytes((px[x] << 4) | px[x + 1] for x in range(0, 32, 2))
            row = mask + 4 * y
            bits = int.from_bytes(d[row:row + 4], "big")
            d[row:row + 4] = int("{:032b}".format(bits)[::-1], 2).to_bytes(4, "big")
    open(ico, "wb").write(d)


def close_running():
    """A running AoWzSetup.exe locks the file csc writes."""
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    "$p = Get-Process -Name AoWzSetup -ErrorAction SilentlyContinue; "
                    "if ($p) { $p | Stop-Process -Force; $p | Wait-Process -Timeout 10 }"],
                   capture_output=True)


def extract_main_image(exe, out):
    """TLoaderForm's MainImage bitmap from the DFM: Picture.Data = vaBinary(len) + 'TBitmap' + size + BMP."""
    d = open(exe, "rb").read()
    form = d.find(b"TPF0\x0bTLoaderForm")
    assert form > 0, "TLoaderForm DFM not found in %s" % exe
    obj = d.find(b"\x09MainImage", form)
    prop = d.find(b"\x0cPicture.Data\x0a", obj)
    assert 0 < obj < prop < obj + 200, "MainImage Picture.Data not where expected"
    o = prop + len(b"\x0cPicture.Data\x0a")
    n = struct.unpack_from("<I", d, o)[0]
    blob = d[o + 4:o + 4 + n]
    assert blob[:8] == b"\x07TBitmap", "Picture.Data is not a TBitmap"
    size = struct.unpack_from("<I", blob, 8)[0]
    bmp = blob[12:12 + size]
    assert bmp[:2] == b"BM", "no BMP header"
    w, h = struct.unpack_from("<ii", bmp, 18)
    assert w == 398 and abs(h) >= 449, "MainImage is %dx%d, expected 398x449 or taller" % (w, h)
    open(out, "wb").write(bmp)


def compile_to(out):
    # AoWSetup's own look: its icon, MainImage and Play! sound, from the VANILLA files in the game
    # root (the Ziggurat copy of AoWSetup.exe is withheld from releases and may be absent).
    van_setup = os.path.join(ROOT, "AoWSetup.exe")
    extract_icon(van_setup, ICO)
    purple_mirrored(ICO)
    extract_main_image(van_setup, BMP)
    import shutil
    # Matched without case: on Linux the GOG file is startbtn.WAV.
    wav = [f for f in os.listdir(ROOT) if f.lower() == "startbtn.wav"]
    assert wav, "no startbtn.wav in %s" % ROOT
    shutil.copyfile(os.path.join(ROOT, wav[0]), WAV)
    # Off Windows the exe is written beside its target and renamed over it (see the docstring), in
    # a folder of its own: csc names the assembly after the output file.
    tmp = out
    if os.name != "nt":
        tmpdir = out + ".build"
        os.makedirs(tmpdir, exist_ok=True)
        tmp = os.path.join(tmpdir, os.path.basename(out))
    cmd = compiler() + ["/target:winexe", "/platform:x86", "/optimize+", "/out:" + tmp,
           "/win32icon:" + ICO,
           "/resource:%s,main.bmp" % BMP, "/resource:%s,setup.ico" % ICO,
           "/resource:%s,startbtn.wav" % WAV, SRC]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    for f in (ICO, BMP, WAV):                # extracted vanilla assets: embedded now, not kept
        os.remove(f)
    if tmp != out:
        if r.returncode == 0:
            os.replace(tmp, out)
        shutil.rmtree(os.path.dirname(tmp))
    if r.returncode != 0:
        sys.exit("ABORT: csc failed")
    print("  built %s (%d B)" % (out, os.path.getsize(out)))


def main():
    print("build_aowzsetup")
    if os.name == "nt" and ("--apply" in sys.argv or "--undo" in sys.argv):
        close_running()
    if "--undo" in sys.argv:
        if os.path.exists(TARGET):
            os.remove(TARGET)
            print("  removed %s" % TARGET)
        else:
            print("  nothing to remove")
        return
    if "--apply" in sys.argv:
        compile_to(TARGET)
    else:
        compile_to(os.path.join(SRC_DIR, "AoWzSetup.dryrun.exe"))
        print("\n(dry run -- Ziggurat\\AoWzSetup.exe not written)")


if __name__ == "__main__":
    main()
