"""Render the legacy synth sketches separately from the mastered game audio."""

import math
from pathlib import Path
import random
import struct
import wave


RATE = 44100
OUT_DIR = Path(__file__).resolve().parents[1] / "build" / "synth_sketches"


def write_wav(name, samples):
    path = OUT_DIR / f"{name}.wav"
    peak = max(max(abs(s) for s in samples), 1e-6)
    norm = min(1.0, 0.88 / peak)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        frames = bytearray()
        for s in samples:
            v = int(max(-1.0, min(1.0, s * norm)) * 32767.0)
            frames.extend(struct.pack("<h", v))
        wf.writeframes(bytes(frames))
    print(f"Wrote {path.name} ({len(samples)} samples, {len(samples) / RATE:.2f}s)")


def make_plasma_fire():
    dur = 0.14
    n = int(RATE * dur)
    phase = 0.0
    out = []
    for i in range(n):
        t = i / RATE
        u = t / dur
        freq = 1450.0 * math.exp(-u * 2.8) + 210.0
        phase += 2.0 * math.pi * freq / RATE
        env = math.sin(min(1.0, u * 18.0) * math.pi * 0.5) * math.exp(-u * 4.5)
        sig = 0.72 * math.sin(phase) + 0.28 * math.sin(phase * 2.03)
        out.append(sig * env)
    return out


def make_salvo_fire():
    dur = 0.34
    n = int(RATE * dur)
    p1 = p2 = 0.0
    rng = random.Random(101)
    out = []
    for i in range(n):
        t = i / RATE
        u = t / dur
        f1 = 760.0 * math.exp(-u * 2.4) + 95.0
        f2 = 420.0 * math.exp(-u * 3.1) + 58.0
        p1 += 2.0 * math.pi * f1 / RATE
        p2 += 2.0 * math.pi * f2 / RATE
        env = math.sin(min(1.0, u * 22.0) * math.pi * 0.5) * math.exp(-u * 3.6)
        punch = (rng.random() * 2.0 - 1.0) * math.exp(-u * 14.0) * 0.55
        out.append((0.55 * math.sin(p1) + 0.45 * math.sin(p2) + punch) * env)
    return out


def make_explosion():
    dur = 1.05
    n = int(RATE * dur)
    rng = random.Random(202)
    lp = 0.0
    lp2 = 0.0
    phase = 0.0
    out = []
    for i in range(n):
        t = i / RATE
        u = t / dur
        white = rng.random() * 2.0 - 1.0
        cutoff = 0.04 + 0.32 * math.exp(-u * 4.2)
        lp += cutoff * (white - lp)
        lp2 += (cutoff * 0.45) * (lp - lp2)
        freq = 120.0 * math.exp(-u * 2.6) + 28.0
        phase += 2.0 * math.pi * freq / RATE
        boom = math.sin(phase) * math.exp(-u * 3.2) * 0.8
        crack = white * math.exp(-u * 24.0) * 0.55
        env = math.sin(min(1.0, u * 35.0) * math.pi * 0.5) * (1.0 - u) ** 1.4
        out.append((lp2 * 1.6 + boom + crack) * env)
    return out


def make_shield_hit():
    dur = 0.22
    n = int(RATE * dur)
    phase = 0.0
    out = []
    for i in range(n):
        t = i / RATE
        u = t / dur
        mod = 1.0 + 0.12 * math.sin(2.0 * math.pi * 48.0 * t)
        freq = (980.0 - 520.0 * u) * mod
        phase += 2.0 * math.pi * freq / RATE
        env = math.sin(min(1.0, u * 28.0) * math.pi * 0.5) * math.exp(-u * 6.0)
        out.append((0.65 * math.sin(phase) + 0.35 * math.sin(phase * 1.5)) * env)
    return out


def make_warp_in():
    dur = 0.85
    n = int(RATE * dur)
    p1 = p2 = 0.0
    rng = random.Random(303)
    lp = 0.0
    out = []
    for i in range(n):
        t = i / RATE
        u = t / dur
        f = 80.0 + 620.0 * (u ** 1.6) * math.exp(-max(0.0, u - 0.58) * 5.0)
        p1 += 2.0 * math.pi * f / RATE
        p2 += 2.0 * math.pi * (f * 0.502) / RATE
        white = rng.random() * 2.0 - 1.0
        lp += 0.09 * (white - lp)
        env = math.sin(math.pi * u) ** 0.75
        snap = math.sin(p2) * math.exp(-((u - 0.58) * 14.0) ** 2) * 0.9
        out.append((0.45 * math.sin(p1) + 0.4 * lp + snap) * env)
    return out


def make_target_lock():
    dur = 0.16
    n = int(RATE * dur)
    out = []
    for i in range(n):
        t = i / RATE
        if t < 0.06:
            f = 1320.0
            env = math.sin(math.pi * (t / 0.06))
        elif t < 0.08:
            f = 1320.0
            env = 0.0
        else:
            f = 1760.0
            env = math.sin(math.pi * ((t - 0.08) / 0.08))
        out.append(math.sin(2.0 * math.pi * f * t) * env * 0.7)
    return out


def make_wave_alert():
    dur = 0.62
    n = int(RATE * dur)
    notes = [(0.0, 0.18, 440.0), (0.19, 0.37, 554.37), (0.38, 0.60, 659.25)]
    out = []
    for i in range(n):
        t = i / RATE
        val = 0.0
        for s, e, f in notes:
            if s <= t <= e:
                u = (t - s) / (e - s)
                env = math.sin(min(1.0, u * 10.0) * math.pi * 0.5) * math.exp(-u * 2.4)
                val += (0.7 * math.sin(2.0 * math.pi * f * t) + 0.3 * math.sin(4.0 * math.pi * f * t)) * env
        out.append(val)
    return out


def make_victory():
    dur = 1.25
    n = int(RATE * dur)
    chord = [523.25, 659.25, 783.99, 1046.5]
    out = []
    for i in range(n):
        t = i / RATE
        val = 0.0
        for idx, f in enumerate(chord):
            start = idx * 0.09
            if t >= start:
                u = (t - start) / max(dur - start, 0.01)
                env = math.sin(min(1.0, u * 12.0) * math.pi * 0.5) * math.exp(-u * 1.9)
                val += (0.75 * math.sin(2.0 * math.pi * f * t) + 0.25 * math.sin(4.0 * math.pi * f * t)) * env
        out.append(val * 0.35)
    return out


def make_combat_sound(kind):
    """Layer a transient, resonant body, filtered air and a short reflected tail."""
    duration, start, end, noise, decay = {
        "Pulse": (0.25, 930, 230, 0.13, 5),
        "Seeker": (0.61, 425, 1230, 0.22, 3),
        "Rocket": (0.84, 175, 47, 1.4, 4),
        "Detonation": (1.32, 132, 31, 1.9, 4),
        "Rift": (1.03, 1400, 60, 1.2, 4),
        "Cannon": (0.21, 1740, 175, 0.36, 5),
        "Ion": (0.46, 1050, 70, 0.65, 4),
    }[kind]
    rng = random.Random(kind)
    phase = air = rumble = 0.0
    out = []
    for i in range(round(RATE * duration)):
        t = i / RATE
        u = t / duration
        # The portal draws in air before the pressure wave.
        v = max(0, u - 0.30) if kind == "Rift" else u
        env = min(1.0, v * 130) * math.exp(-decay * v)
        freq = end + (start - end) * math.exp(-v * 8)
        phase += math.tau * freq / RATE
        white = rng.uniform(-1, 1)
        air += (white - air) * (0.035 + 0.38 * math.exp(-v * 12))
        rumble += (white - rumble) * 0.014
        tone = math.sin(phase + 1.6 * math.sin(phase * 1.48) * math.exp(-v * 12))
        if kind == "Seeker":
            tone *= 0.65 + 0.35 * math.cos(2 * math.pi * 13 * t)
        body = 0.42 * tone + 0.19 * math.sin(0.504 * phase)
        signal = (body + noise * (air + 2.8 * rumble)) * env
        if kind == "Rift" and u < 0.30:
            signal += (air + 0.18 * math.sin(math.tau * (125 + 890 * t) * t)) * (u / 0.30) ** 2
        for offset, level in ((1471, 0.16), (2821, 0.09)):
            if i >= offset:
                signal += out[i - offset] * level
        out.append(math.tanh(signal) * min(1, (1 - u) * 12))
    return out


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    builders = {
        "SFX_PlasmaFire": make_plasma_fire,
        "SFX_SalvoFire": make_salvo_fire,
        "SFX_Explosion": make_explosion,
        "SFX_ShieldHit": make_shield_hit,
        "SFX_WarpIn": make_warp_in,
        "SFX_TargetLock": make_target_lock,
        "SFX_WaveAlert": make_wave_alert,
        "SFX_Victory": make_victory,
    }
    for kind in ("Pulse", "Seeker", "Rocket", "Detonation", "Rift", "Cannon", "Ion"):
        builders[f"SFX_{kind}"] = lambda kind=kind: make_combat_sound(kind)
    for name, fn in builders.items():
        write_wav(name, fn())
    print(f"Generated {len(builders)} SFX WAVs in {OUT_DIR}")


if __name__ == "__main__":
    main()
