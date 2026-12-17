#!/usr/bin/env python
r"""
build_magic_missile_sound.py -- Magic Missile's two sounds, from the owner's files of 2026-11-21 in
Modding Resources (24-bit stereo, 96 kHz), converted to the game's format (16-bit stereo, 44.1 kHz,
as Sfx\Attack\MagicA04.WAV) as new files under Sfx\Zatk.  build_magic_missile_pfs.py names them as the
spell's two cues.

    LAUNCH  Sfx\Zatk\MMLaunch.wav  cue 0: each missile as it leaves (TfxHS's per-projectile cue,
            build_magic_missile_tc.py), from "Nocked,archery,firing,loose,Vaeyanbow,midflight,wide,
            mythic,sleek,swirl,rattle,alt14.wav"
    HIT     Sfx\Zatk\MMHit.wav     cue 1: each missile's landing (0x0042A0A2), from "Accent,Sound
            Design,Electric,Buzz,Resonant,Frayed Buzz,Insistent,Medium Fast.wav" (the owner's
            electric sizzle)

Conversion: a 63-tap Blackman-windowed sinc low-pass at 20 kHz on the 96 kHz signal, then linear
resampling to 44.1 kHz, then each scaled to a peak of 0.9 of full scale (the game's attack sounds
peak at 0.57-1.0; the launch source peaks near 0.07 and would be inaudible at its own level), rounded
to 16 bits.
Deterministic.  The outputs are new files (ADDED in re_tools/mod_manifest.py), so they ship.

    python build_scripts/build_magic_missile_sound.py            dry run + state
    python build_scripts/build_magic_missile_sound.py --apply     write the two files
    python build_scripts/build_magic_missile_sound.py --undo      delete them
"""
import math, os, struct, sys, wave
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.environ.get("AOW_GAME_DIR") or os.path.abspath(os.path.join(HERE, "..", ".."))
SRC_DIR = os.path.join(GAME, "Modding Resources")
OUT_DIR = os.path.join(GAME, "Sfx", "Zatk")
FILES = [
    ("Nocked,archery,firing,loose,Vaeyanbow,midflight,wide,mythic,sleek,swirl,rattle,alt14.wav", "MMLaunch.wav"),
    ("Accent,Sound Design,Electric,Buzz,Resonant,Frayed Buzz,Insistent,Medium Fast.wav", "MMHit.wav"),
]
RATE_OUT, TAPS, CUTOFF, PEAK = 44100, 63, 20000.0, 0.9


def read24(path):
    w = wave.open(path, "rb")
    ch, sw, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if sw == 2:
        vals = [v / 32768.0 for v in struct.unpack("<%dh" % (n * ch), raw)]
    elif sw == 3:
        vals = []
        for i in range(0, len(raw), 3):
            v = raw[i] | raw[i + 1] << 8 | raw[i + 2] << 16
            vals.append((v - (1 << 24) if v & 0x800000 else v) / 8388608.0)
    else:
        sys.exit("ABORT: %s has %d-byte samples" % (path, sw))
    return rate, ch, [vals[c::ch] for c in range(ch)]


def lowpass(chan, rate):
    fc = CUTOFF / rate
    m = TAPS // 2
    h = []
    for k in range(TAPS):
        x = k - m
        s = 2 * fc if x == 0 else math.sin(2 * math.pi * fc * x) / (math.pi * x)
        wdw = 0.42 - 0.5 * math.cos(2 * math.pi * k / (TAPS - 1)) + 0.08 * math.cos(4 * math.pi * k / (TAPS - 1))
        h.append(s * wdw)
    g = sum(h)
    h = [v / g for v in h]
    n = len(chan)
    out = []
    for i in range(n):
        acc = 0.0
        for k in range(TAPS):
            j = i + m - k
            if 0 <= j < n:
                acc += h[k] * chan[j]
        out.append(acc)
    return out


def resample(chan, src, dst):
    n = int(len(chan) * dst / src)
    out = []
    for i in range(n):
        x = i * src / dst
        k = int(x)
        a = chan[k]
        b = chan[k + 1] if k + 1 < len(chan) else 0.0
        out.append(a + (b - a) * (x - k))
    return out


def convert(src):
    rate, ch, chans = read24(src)
    if ch != 2:
        sys.exit("ABORT: %s is not stereo" % src)
    if rate != RATE_OUT:
        chans = [resample(lowpass(c, rate), rate, RATE_OUT) for c in chans]
    gain = PEAK / max(abs(v) for c in chans for v in c)
    frames = bytearray()
    for l, r in zip(*chans):
        for v in (l, r):
            frames += struct.pack("<h", max(-32768, min(32767, int(round(v * gain * 32767)))))
    hdr = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(frames), b"WAVE", b"fmt ", 16, 1, 2, RATE_OUT,
                      RATE_OUT * 4, 4, 16, b"data", len(frames))
    return hdr + bytes(frames)


def main():
    apply_, undo = "--apply" in sys.argv, "--undo" in sys.argv
    for src_name, out_name in FILES:
        out = os.path.join(OUT_DIR, out_name)
        cur = open(out, "rb").read() if os.path.exists(out) else None
        if undo:
            if cur is not None:
                os.remove(out)
                print("  %s: DELETED" % out_name)
            else:
                print("  %s: absent" % out_name)
            continue
        src = os.path.join(SRC_DIR, src_name)
        if not os.path.exists(src):
            sys.exit("ABORT: the owner's source %s is missing" % src_name)
        built = convert(src)
        state = "absent" if cur is None else "current" if cur == built else "STALE"
        print("  %s: %s (%.2f s)" % (out_name, state, (len(built) - 44) / (RATE_OUT * 4)))
        if apply_ and state != "current":
            open(out, "wb").write(built)
            print("    WRITTEN")
    if not (apply_ or undo):
        print("\n(dry run -- nothing written.  --apply / --undo)")


if __name__ == "__main__":
    main()
