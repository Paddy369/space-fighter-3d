"""Voice every line in CommsScript.h and bake its mouth shapes.

Needs numpy, scipy and kokoro-onnx, plus the Kokoro v1.0 model (Apache 2.0). Pass the
folder that holds kokoro.onnx and voices.bin:

    python3 tools/build_comms.py path/to/model [--only M01]

Writes build/voice/VO_<Id>.wav and the generated table CommsTiming.inl.
"""

import argparse
from pathlib import Path
import re
import wave

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "unreal/SpaceFighter/Source/SpaceFighter"
OUT = ROOT / "build/voice"
RATE = 24000
MOUTH_RATE = 20
# Voice, speed, and how far the second, lower layer sits below it in semitones.
CAST = {
    "Veyra": ("bf_emma", 1.03, 5),
    "Oruun": ("bm_george", .92, 7),
    "Tiko": ("am_puck", 1.12, 4),
    "Kane": ("bm_lewis", .93, 0),
    "Voss": ("af_kore", 1.0, 0),
    "Rook": ("am_fenrir", 1.06, 0),
    "Ysil": ("bf_isabella", .84, 0),
    "Choir": ("bm_daniel", .80, 12),
}


def script():
    text = (SOURCE / "CommsScript.h").read_text()
    return re.findall(r'\{TEXT\("(\w+)"\), ESpeaker::(\w+), TEXT\("([^"]+)"\)\}', text)


def lowered(voice, semitones):
    """Shift the pitch down and keep the timing, with a short overlap-add."""
    ratio = 2 ** (-semitones / 12)
    slow = np.interp(np.arange(0, len(voice) - 1, ratio), np.arange(len(voice)), voice)
    size, hop = 1024, 256
    window = np.hanning(size)
    out, norm = np.zeros(len(voice) + size), np.full(len(voice) + size, 1e-6)
    for start in range(0, len(voice), hop):
        at = int(start * (len(slow) - size) / max(1, len(voice)))
        out[start:start + size] += slow[at:at + size] * window
        norm[start:start + size] += window
    return (out / norm)[:len(voice)]


def radio(voice, speaker, depth):
    rng = np.random.default_rng(len(voice))
    hostile = depth == 0
    if depth:
        # Katuri voices carry a second, deeper throat under the first.
        voice = voice + .42 * lowered(voice, depth)
    band = (260, 4300) if hostile else (150, 7200)
    voice = signal.sosfilt(signal.butter(3, band, btype="bandpass", fs=RATE, output="sos"), voice)
    level = np.sqrt(np.mean(voice[np.abs(voice) > .02 * np.abs(voice).max()] ** 2))
    drive = 1.5 if hostile else .8
    voice = np.tanh(voice / level * .36 * drive) / drive
    loud = signal.sosfiltfilt(signal.butter(1, 12, fs=RATE, output="sos"), np.abs(voice))
    hiss = signal.sosfilt(signal.butter(2, (900, 5200), btype="bandpass", fs=RATE, output="sos"), rng.standard_normal(len(voice)))
    voice = voice + hiss * (.010 if hostile else .004) * (.5 + np.clip(loud * 3, 0, 1))
    edge = round(.012 * RATE)
    voice[:edge] *= np.linspace(0, 1, edge)
    voice[-edge:] *= np.linspace(1, 0, edge)
    return voice * min(.80 / np.abs(voice).max(), 10 ** (-15 / 20) / np.std(voice))


def mouths(voice):
    """One digit per 50 ms: 0 is closed and 3 is wide open."""
    step = RATE // MOUTH_RATE
    frames = np.pad(voice, (0, -len(voice) % step)).reshape(-1, step)
    level = np.sqrt(np.mean(frames ** 2, axis=1))
    level /= np.percentile(level, 92) + 1e-9
    return "".join(str(int(np.digitize(x, (.16, .48, .88)))) for x in level)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", type=Path)
    parser.add_argument("--only", default="", help="voice only ids that start with this")
    args = parser.parse_args()
    from kokoro_onnx import Kokoro
    engine = Kokoro(str(args.model / "kokoro.onnx"), str(args.model / "voices.bin"))
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, speaker, text in script():
        path = OUT / f"VO_{name}.wav"
        if name.startswith(args.only) or not path.exists():
            voice, speed, depth = CAST[speaker]
            pcm, rate = engine.create(text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us")
            pcm = signal.resample_poly(pcm.astype(float), RATE, rate)
            heard = np.flatnonzero(np.abs(pcm) > .01 * np.abs(pcm).max())
            pcm = np.pad(pcm[max(0, heard[0] - 600):heard[-1] + 1200], (240, 2400))
            data = radio(pcm, speaker, depth)
            with wave.open(str(path), "wb") as stream:
                stream.setparams((1, 2, RATE, 0, "NONE", "NONE"))
                stream.writeframes(np.rint(data * 32767).astype("<i2").tobytes())
        with wave.open(str(path)) as stream:
            data = np.frombuffer(stream.readframes(stream.getnframes()), "<i2") / 32768
        rows.append(f'    {{TEXT("{name}"), {len(data)/RATE:.2f}f, TEXT("{mouths(data)}")}},\n')
        print(f"{name:14s} {speaker:6s} {len(data)/RATE:5.2f}s  {text}")
    (SOURCE / "CommsTiming.inl").write_text("// Written by tools/build_comms.py. Do not edit.\n" + "".join(rows))


if __name__ == "__main__":
    main()
