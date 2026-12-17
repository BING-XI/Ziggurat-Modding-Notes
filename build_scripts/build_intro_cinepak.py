"""Re-encodes the intro movie, Images/Scenes/Intro.avi, from Indeo 3.2 to Cinepak.

The game plays the intro through Video for Windows (VideoP.dpl: ICLocate, then ICDecompress to
16-bit RGB555 frames). GOG's file is Indeo 3.2 ('IV32'). Windows 11 25H2 and later ship no Indeo 3.2
decoder (ir32_32.dll was last in 24H2), and Wine has none, so the picture stays black while the
sound plays. Windows still ships Cinepak (iccvid.dll, 32-bit, through 26H1), and so does Wine.

Output: Cinepak, 640x480, 15 fps, every frame a keyframe like the original (2033 frames), quality 8
(ffmpeg -q:v 8). The 22 kHz stereo PCM sound is copied unchanged. About 81 MB.

Source: GOG's file, checked by MD5, from Ziggurat's Images/Scenes if it is still there, else from the
vanilla game folder beside Ziggurat. Needs ffmpeg and ffprobe on PATH (built with ffmpeg 7.1.5).

  python build_intro_cinepak.py           dry run: say which intro is installed and what --apply does
  python build_intro_cinepak.py --apply   encode and install (about 4 minutes on 16 threads)
  python build_intro_cinepak.py --undo    put GOG's file back (copied from the vanilla folder)

The game reads the intro only while it plays, so on Linux the file can be replaced while the game
runs; on Windows --apply and --undo close running AoW programs first (aowepack_patch.kill_aow).

Players get it by download, not in the payload (owner ruling 2026-12-02): mod_manifest.py withholds
it, and the installers fetch the copy applied here on 2026-12-02 (SHA-256 a2fad852...) from the
GitHub prerelease intro-cinepak, pinned by hash in Ziggurat.iss (12-re-toolchain.md §13.1a). A
re-run of --apply does not reproduce those bytes: Cinepak's codebooks depend on the chunking, which
follows the CPU count. The hosted file is the reference.
"""
import argparse, hashlib, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
REL = os.path.join("Images", "Scenes", "Intro.avi")
TARGET = os.path.join(GAME, REL)
VANILLA = os.path.join(os.path.dirname(GAME), REL)
GOG_MD5 = "0bce92976b7d9ac5883f5c9cd44dfb96"
FRAMES, FPS, QUALITY = 2033, 15, 8


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def probe(path, stream, entries):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-count_packets",
                          "-show_entries", entries, "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line]


def source():
    for path in (TARGET, VANILLA):
        if os.path.isfile(path) and md5(path) == GOG_MD5:
            return path
    return None


def installed():
    """The installed intro's video codec tag ('IV32', 'cvid', ...), or None when there is none."""
    if not os.path.isfile(TARGET):
        return None
    return probe(TARGET, "v", "stream=codec_tag_string")[0]


def check():
    tag = installed()
    if tag is None:
        print("no intro at %s" % TARGET)
    else:
        print("%s: %s, MD5 %s" % (TARGET, {"IV32": "GOG's Indeo 3.2", "cvid": "Cinepak"}.get(tag, tag),
                                  md5(TARGET)))
    return tag


def encode(src, out, work):
    per = -(-FRAMES // os.cpu_count())
    starts = list(range(0, FRAMES, per))

    def chunk(i):
        seg = os.path.join(work, "seg%02d.avi" % i)
        subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                        "-ss", "%.6f" % (starts[i] / FPS), "-i", src, "-map", "0:v",
                        "-frames:v", str(per), "-c:v", "cinepak", "-g", "1", "-q:v", str(QUALITY),
                        seg], check=True)
        return seg

    with ThreadPoolExecutor(len(starts)) as pool:
        segs = list(pool.map(chunk, range(len(starts))))
    listing = os.path.join(work, "list.txt")
    with open(listing, "w") as f:
        f.writelines("file '%s'\n" % s.replace("'", "'\\''") for s in segs)
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "concat", "-safe", "0", "-i", listing, "-i", src,
                    "-map", "0:v", "-map", "1:a", "-c", "copy", out], check=True)

    flags = probe(out, "v", "packet=flags")
    tag = probe(out, "v", "stream=codec_tag_string")[0]
    audio_src = probe(src, "a", "stream=nb_read_packets")
    audio_out = probe(out, "a", "stream=nb_read_packets")
    if tag != "cvid" or len(flags) != FRAMES or any(not f.startswith("K") for f in flags):
        sys.exit("encode check failed: %s, %d frames, %d not keyframes"
                 % (tag, len(flags), sum(not f.startswith("K") for f in flags)))
    if audio_src != audio_out:
        sys.exit("encode check failed: sound %s packets, source %s" % (audio_out, audio_src))


def close_aow():
    if os.name == "nt":
        import aowepack_patch
        aowepack_patch.kill_aow()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit("%s is not on PATH" % tool)
    if a.undo:
        if not (os.path.isfile(VANILLA) and md5(VANILLA) == GOG_MD5):
            sys.exit("GOG's intro is not at %s" % VANILLA)
        if os.path.isfile(TARGET) and md5(TARGET) == GOG_MD5:
            print("GOG's intro is already installed")
            return
        close_aow()
        tmp = TARGET + ".tmp"
        shutil.copyfile(VANILLA, tmp)
        os.replace(tmp, TARGET)
        check()
        return
    if check() == "cvid":
        print("the Cinepak intro is already installed")
        return
    src = source()
    if not src:
        sys.exit("GOG's intro (MD5 %s) is in neither %s nor %s" % (GOG_MD5, TARGET, VANILLA))
    print("source %s" % src)
    if not a.apply:
        print("dry run: --apply encodes it to Cinepak and replaces %s" % TARGET)
        return
    with tempfile.TemporaryDirectory(dir=os.path.dirname(TARGET)) as work:
        out = os.path.join(work, "Intro.avi")
        encode(src, out, work)
        close_aow()
        os.replace(out, TARGET)
    check()


if __name__ == "__main__":
    main()
