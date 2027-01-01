"""Master original music, field recordings and CC0 effects into game-ready SoundWaves.

Run tools/fetch_media_assets.py sfx first. Requires ffmpeg, numpy and scipy.
All samples are decoded as floating point to retain inter-sample peaks until
the final mix. Times are seconds, gains are dB relative to the loudest 30 ms.
"""

from functools import lru_cache
from pathlib import Path
import subprocess
from shutil import copyfile
import wave

import numpy as np
from scipy import signal

from fetch_media_assets import KENNEY_REV, SFX_EXT_DIR, ROOT

OUT = ROOT / "build" / "audio"
RATE = 48000
KENNEY = f"kenney_combat/assets-sfx-combat-{KENNEY_REV}/assets/kenney"
PACKS = {
    "ship": f"{KENNEY}/sci-fi-sounds/Audio/{{}}.ogg",
    "hit": f"{KENNEY}/impact-sounds/Audio/{{}}.ogg",
    "field": "field/{}.mp3",
    "digital": "Digital_SFX_Set/{}.mp3",
    "shield": "space_shield_sounds/space shield sounds - {}.wav",
    "bang": "25-CC0-bang-sfx/{}.ogg",
    "fx": "100-CC0-SFX_0/{}.ogg",
    "space": "sci-fi-sfx/{}.ogg",
}


def samples(duration):
    return round(duration * RATE)


def gain(db):
    return 10 ** (db / 20)


@lru_cache(maxsize=96)
def read(source):
    pack, name = source.split("/")
    path = SFX_EXT_DIR / PACKS[pack].format(name)
    if not path.is_file():
        raise FileNotFoundError(f"{path} missing. Run python3 tools/fetch_media_assets.py sfx")
    pcm = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-ar", str(RATE), "-ac", "1",
        "-f", "f32le", "pipe:1",
    ])
    return np.frombuffer(pcm, dtype="<f4").astype(float)


def loudest_window(data):
    block = samples(.030)
    frames = np.pad(data, (0, -len(data) % block)).reshape(-1, block)
    return np.sqrt(np.max(np.mean(frames ** 2, axis=1)))


def take(source, length, db=0, rate=1., *, start=0., delay=0., low=32, high=15500,
         attack=.0008, release=None, reverse=False):
    """Band-limit each layer at its final pitch and soften both edit points."""
    data = read(source)[samples(start):samples(start + length * rate)]
    if reverse:
        data = data[::-1]
    if rate != 1.:
        data = signal.resample_poly(data, 1000, round(rate * 1000))
    band = signal.butter(2, (low, high), btype="bandpass", fs=RATE, output="sos")
    data = signal.sosfilt(band, data)
    if release is None:
        release = length * .44
    for end, seconds in ((data, attack), (data[::-1], release)):
        count = min(len(data), samples(seconds))
        end[:count] *= .5 - .5 * np.cos(np.linspace(0, np.pi, count))
    level = loudest_window(data)
    if level < 1e-6:
        raise ValueError(f"Silent edit of {source} at {start}")
    return np.pad(data * (gain(db) / level), (samples(delay), 0))


def mix(*layers):
    result = np.zeros(max(map(len, layers)))
    for layer in layers:
        result[:len(layer)] += layer
    return result


def write(name, data):
    path = OUT / f"SFX_{name}.wav"
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1 if data.ndim == 1 else data.shape[1], 2, RATE, 0, "NONE", "NONE"))
        stream.writeframes(np.rint(data * 32767).astype("<i2").tobytes())
    print(f"{path.name:28s} {len(data)/RATE:5.2f}s  peak {20*np.log10(abs(data).max()):5.1f} dBFS")


def effect(name, *layers, peak=-2.2):
    # Short shots are below the 400 ms integration window of a LUFS meter.
    # Preserve their attack and level-match on active audio, excluding tails.
    data = mix(*layers)
    data = np.tanh(.39 * data / loudest_window(data))
    true_peak = np.max(np.abs(signal.resample_poly(data, 4, 1)))
    data *= min(gain(peak) / true_peak, gain(-10.5) / loudest_window(data))
    write(name, data)


def bed(source, length, db, rate, **kwargs):
    # Keep both ends at full amplitude. The wrap is handled in loop().
    return take(source, length, db, rate, attack=0, release=0, **kwargs)


def loop(name, *layers, rms=-20):
    """Crossfade the actual end over the head, keeping full power at the seam."""
    spread = samples(.113)
    size = min(len(layer) - i * spread for i, layer in enumerate(layers))
    overlap = samples(.65)
    left = np.zeros(size)
    right = np.zeros(size)
    for i, layer in enumerate(layers):
        left += layer[:size]
        # Center the engine fundamental and spread only the quieter detail.
        right += layer[spread*i:spread*i + size]
    data = np.column_stack((left, right))
    phase = np.linspace(0, np.pi / 2, overlap)[:, None]
    data[:overlap] = data[-overlap:] * np.cos(phase) + data[:overlap] * np.sin(phase)
    data = data[:-overlap]
    data -= data.mean(axis=0)
    data *= min(gain(rms) / data.std(), .73 / abs(data).max())
    write(name, data)


def sweep(length, start, end, db, rise=False):
    t = np.arange(samples(length)) / RATE
    envelope = (t / length) ** 2 if rise else np.exp(-4 * t / length)
    edge = np.minimum(1, np.minimum(t, t[-1] - t) * 500)
    return gain(db) * envelope * edge * signal.chirp(t, start, length, end, phi=-90)


def jet(length, low, high, seed):
    t = np.arange(samples(length)) / RATE
    noise = np.random.default_rng(seed).standard_normal(len(t))
    band = signal.butter(3, (low, high), btype="bandpass", fs=RATE, output="sos")
    return signal.sosfilt(band, noise) * np.sin(np.linspace(0, np.pi, len(t))) ** .6


def bend(layer, length, start, end):
    pos = np.cumsum(np.linspace(start, end, samples(length)))
    return np.interp(pos, np.arange(len(layer)), layer, right=0) * np.hanning(len(pos)) ** .35


def build_feedback():
    effect("TwinLaserCharge", sweep(.6, 180, 920, -8, True),
           bend(take("digital/phaserUp6", .65), .6, .72, 1.35),
           take("ship/forceField_000", .6, -5, low=600, attack=.48, release=.01))
    effect("TwinLaserCool", jet(.75, 1400, 6800, 31), sweep(.75, 520, 140, -9),
           take("field/gear", .7, -6, reverse=True))
    for i, suffix in enumerate(("", "_B")):
        effect("CapitalTurret" + suffix,
               take(f"bang/cannon_0{1+3*i}", .95, 0, .52, low=38, high=220),
               take("field/heavy", .95, -2, .68, start=.146),
               take("hit/impactMetal_heavy_003", .33, -5, delay=.015))
        effect("StrafePuff" + suffix, jet(.22, 1200, 5500, i),
               take("hit/impactMetal_heavy_002", .05, -12, 1.45 + .22*i))
    effect("CarrierLaunch", take("hit/impactMetal_heavy_002", .17, -3, .8),
           take("field/ship_pass", .64, 0, 2.2, start=2, delay=.04),
           take("ship/thrusterFire_001", .58, -4, start=.9, delay=.1))
    effect("AltitudeShift", jet(.28, 310, 2700, 20), sweep(.28, 290, 620, -9, True))
    effect("BoostEmpty", sweep(.28, 530, 98, -6), jet(.24, 680, 3300, 39))
    effect("HitTickShield", sweep(.08, 2400, 2620, 0), jet(.028, 3200, 6500, 7))
    effect("HitTickHull", sweep(.09, 1100, 720, 0), jet(.035, 800, 3700, 19))
    effect("KillConfirm", take("digital/phaseJump3", .32, -8),
           sweep(.16, 880, 880, 1), np.pad(sweep(.21, 1320, 1320, 1), (samples(.11), 0)))
    effect("LowHullWarn", sweep(.9, 120, 110, 0), sweep(.18, 680, 680, -12),
           np.pad(sweep(.32, 130, 105, -4), (samples(.22), 0)))


def build_music():
    """Original, sample-aligned 16 s loops. Integer cycles keep the drone phase continuous."""
    t = np.arange(samples(16)) / RATE
    def tone(hz):
        return np.sin(2 * np.pi * round(16 * hz) * t / 16)
    air = bed("space/loop_ambient_01", 17, -16, .6, high=950)
    air = np.resize(air, len(t)) * np.sin(np.pi*t/16)**2
    pad = tone(55) + .42*tone(82.5) + .32*tone(164.8)*tone(.125) + .22*tone(246.94)
    # Leave a short rest at the turnaround to preserve 112 BPM inside the phrase.
    beat = t * 112 / 60
    bass = np.sin(np.pi*(beat % 1))**2 * (tone(110) + .55*tone(55))
    tick = np.random.default_rng(59).normal(size=len(t)) * np.exp(-42*(beat % .5))
    tom = np.exp(-10*(beat % .5)) * (tone(73.4) + .5*tone(146.8))
    brass = sum(tone(f*n)/n for f in (110, 130.81, 164.81, 220) for n in range(1, 7))
    swell = .5 - .5*tone(.25)
    gate = np.clip(np.minimum(t, 16-t)*6, 0, 1)
    for name, db, rhythm, color in (
        ("Calm", -22, 0, .3*tone(329.6)*swell),
        ("Skirmish", -19, bass + .27*tick, .38*tone(220)*swell),
        ("Armada", -17, bass + 1.5*tom + .36*tick, .55*brass*swell + .12*tone(987.75)*tone(2)),
    ):
        center = pad + rhythm*gate
        sides = air + color
        stereo = np.column_stack((center+sides, center+np.roll(sides, 1024)))
        # Smooth the final few samples into the exact initial stereo frame.
        blend = np.linspace(0, 1, 96)[:, None] ** 2
        stereo[-96:] += blend * (stereo[0] - stereo[-1])
        stereo *= gain(db)/stereo.std()
        assert abs(stereo).max() < .96
        write("Music_" + name, stereo)


def build_weapons():
    # Three individual range reports. The first 100 ms give the coil a physical
    # attack. Keep the low-mid body clear before the next 140 ms trigger pull.
    for i, suffix in enumerate(("", "_B", "_C")):
        effect("Cannon" + suffix,
               take("field/blaster", .52, 0, 1.34, start=3*i, high=10500, release=.36),
               take(f"ship/laserLarge_00{i}", .32, -5, 1.13, high=8300),
               take("field/qubodup", .17, -4, .78, start=.998 + 2*i, low=130, high=5800),
               take(f"hit/impactMetal_heavy_00{i}", .14, -4, .91, delay=.004, high=2200))

    for i, suffix in enumerate(("", "_B")):
        # Light fighter fire, sustained beams, heavy ion bolts and twin salvo
        # deliberately use different contours even through laptop speakers.
        effect("Pulse" + suffix,
               take("field/plasma", .36, 0, 1.36 - .14*i, start=.086),
               take(f"ship/laserSmall_00{3*i}", .24, -8, 1.08, high=7000),
               take(f"ship/laserLarge_00{3+i}", .24, -3, 1.6, high=5200))
        effect("PlasmaFire" + suffix,
               take("fx/glass_02", .08, 3, low=3500, high=9000, attack=.0005),
               take("field/megacannon", .52, 0, 1.52 + .08*i, start=4.905, high=11900),
               take("field/rail", .39, -3, 2.35, start=.055, high=4300),
               take(f"ship/laserLarge_00{4-i}", .42, -4, 1.38, high=8200),
               take("field/gear", .32, -8, 1.8, start=.64, low=1100, delay=.014))
        effect("Ion" + suffix,
               sweep(.14, 62, 34, -4), take("shield/1", .38, -7, low=2000, high=7000, delay=.38),
               take("field/rail", .76, 0, 1.68 + .13*i, start=.08),
               take("field/heavy", .63, -1, .96, start=.146, high=8800),
               take(f"bang/cannon_0{[1, 4][i]}", .61, -5, .72, start=.014, high=5200),
               take("field/blaster", .41, -6, .76, start=12+3*i, low=210))
        effect("SalvoFire" + suffix,
               take("field/megacannon", 1.15, 0, .87 + .07*i, start=4.9),
               take("field/heavy", 1.06, -2, .72, start=.145, delay=.012),
               take("field/blaster", .8, -4, .8, start=21+3*i, delay=.029),
               take("bang/cannon_02", .68, -3, .67, delay=.032),
               take("ship/lowFrequency_explosion_001", .68, -4, 1.17, delay=.018),
               take("field/launch", .5, -12, .83, start=3.1, attack=.055, high=2400))
        effect("Seeker" + suffix,
               take("field/blaster", .49, -3, 1.27, start=6-3*i, low=270),
               take("field/ship_pass", .64, 0, 1.84 + .2*i, start=1.99, attack=.024),
               take("digital/phaserUp6", .36, -12, .81, start=.018, delay=.015),
               take("ship/thrusterFire_001", .52, -4, 1.22, start=.85))
        effect("Rocket" + suffix,
               take("hit/impactMetal_heavy_001", .025, high=900),
               take("field/qubodup", .25, -2, .86, start=2.998 + 2*i),
               take("field/gear", .5, -4, 1.32, start=.72, low=550, high=7600),
               take("field/launch", .89, -3, 1.44, delay=.03, start=3.2 + 5*i, attack=.012),
               take(f"ship/thrusterFire_00{i}", .83, -4, 1.14, start=1.03, delay=.03, attack=.012),
               take("space/rocket_01", .68, -6, 1.2, start=.18, attack=.025))
    effect("Flyby",
           bend(take("field/ship_pass", .41, 0, 3.95, start=1.66, attack=.045), .36, 1.35, .72),
           take("field/gear", .32, -3, 2.7, start=.33, attack=.035, high=5800))


def build_hits():
    for i, suffix in enumerate(("", "_B")):
        effect("Explosion" + suffix,
               take(f"ship/explosionCrunch_00{i}", .82, 0, 1.16),
               take(f"bang/bang_0{5+i}", .55, -4, .85),
               take("field/launch", .84, -8, .83, start=5.1, attack=.045))
        effect("Detonation" + suffix,
               take("field/heavy", 1.25, -5, .54, start=.146),
               take("field/rumble", 2.45, -5, 1.45, start=4.3, attack=.22, release=1.65),
               take(f"ship/explosionCrunch_00{1+2*i}", 1.6, 0, .84),
               take("space/explosion_01", 1.85, -3, .89, start=.065),
               take("ship/lowFrequency_explosion_000", 2.15, -3, .91, low=35),
               take("field/launch", 1.65, -7, .68, start=9.6 + i, attack=.05),
               take(f"fx/slam_0{5+i}", .62, -6, .55, delay=.12, low=180),
               take("fx/glass_04", .94, -12, .57, delay=.24, high=5600))
        effect("ShieldHit" + suffix,
               take("field/impact", .46, 0, 1.58+.18*i, start=.15, high=9800),
               take(f"shield/{1+6*i}", .42, -5, 1.33, start=.05*i),
               take("field/rail", .39, -4, 2.38, start=.055, low=170),
               take("fx/glass_01", .27, -10, .72, start=.004, high=8100))
        effect("HullHit" + suffix,
               take(f"hit/impactMetal_heavy_00{3+i}", .38, 0, .63),
               take(f"fx/slam_0{3+i}", .4, -2, .76, start=.008 + i*.012),
               take(f"ship/impactMetal_00{3+i}", .46, -3, .69, high=7500))
        effect("Intercept" + suffix,
               take(f"ship/explosionCrunch_00{2*i}", .22, -2, 1.64),
               take("fx/glass_02", .23, -8, 1., start=.004, high=7000),
               take(f"ship/laserSmall_00{i}", .25, -5, 1.18, high=7300))
    effect("ShieldBreak",
           take("shield/4", 1., -2, .88, start=.055),
           take("fx/glass_05", .74, -5, .57, start=.133, high=6800),
           take("field/impact", .95, -2, .78, start=.15),
           take("field/rail", 1.12, -3, 1.37, start=.027))
    effect("Recharge",
           take("digital/phaserUp1", .42, -4, 1.03, start=.041),
           take("ship/forceField_000", .66, -5, 1.3, attack=.1),
           take("digital/tone1", .58, -6, 1.37, delay=.17))


def build_flight():
    effect("WarpIn",
           take("field/gear", .6, -6, 1.53, start=.16, high=6500),
           take("ship/laserLarge_000", .92, -4, .62, delay=.15),
           take("space/teleport_02", 1.26, -2, 1.1, start=.2))
    effect("Rift",
           take("field/rumble", 2.44, 0, 1.4, start=3.68, attack=.5, release=1.49),
           take("space/teleport_02", 1.83, -1, .76, start=.21),
           take("field/gear", .72, -7, 1.5, start=.55, reverse=True, attack=.21),
           take("ship/lowFrequency_explosion_001", 1.24, -3, .75, delay=.31),
           take("field/launch", 1.55, -9, .88, start=1.6, attack=.35, high=2200),
           take("space/teleport_01", .63, -6, .72, delay=.15, high=5600))
    effect("Boost", sweep(.18, 55, 28, -2),
           take("field/ship_pass", .82, -4, 1.33, start=1.88, attack=.054),
           take("field/gear", .65, -3, 1.47, start=.25, high=6400),
           take("field/launch", 1.06, -2, 1.05, start=2.9, attack=.04),
           take("ship/thrusterFire_003", .89, -4, 1.25, start=.92),
           take("digital/phaserUp5", .3, -9, .7, start=.034))

    loop("Engine",
         bed("ship/spaceEngineLow_004", 5., 0, .92, start=.1, high=740),
         bed("ship/spaceEngineSmall_003", 5., -6, .91, start=.1, high=1350),
         bed("field/launch", 5., -13, 1.36, start=6.4, low=220, high=3100), rms=-17)
    loop("Afterburner",
         bed("field/launch", 5., 0, 1.25, start=2.6, high=2700),
         bed("ship/thrusterFire_002", 5., -4, .94, high=3800),
         bed("field/gear", 5., -9, .56, start=1.1, low=700, high=4700), rms=-17)
    loop("AmbientSpace",
         bed("space/loop_ambient_01", 9., 0, .67, high=1300),
         bed("ship/spaceEngineSmall_002", 9., -9, .54, high=880),
         bed("field/launch", 9., -17, .58, start=6.1, low=120, high=720), rms=-23)


def build_instruments():
    effect("TargetLock", take("digital/phaseJump2", .24, -5, 1.23, start=.023),
           take("space/beep_03", .115, -8, .83, start=.009))
    effect("Incoming", *[take("space/beep_03", .097, -3, .65, start=.009, delay=t)
                          for t in (0., .142)])
    effect("WeaponSwitch", take("fx/switch_01", .128, -1, 1.32, start=.024),
           take("hit/impactMetal_heavy_002", .09, -5, 1.43))
    effect("Pickup", take("digital/powerUp8", .42, -6, 1.06, start=.09, high=7500),
           take("digital/phaseJump3", .25, -4, 1.16, start=.017))
    effect("WaveAlert", take("digital/twoTone1", .81, -2, 1.3, start=.055),
           take("space/beep_02", .44, -9, .67, start=.01))
    effect("Victory", take("digital/powerUp3", 1.16, -3, .82, start=.088),
           take("digital/threeTone1", 1.56, -6, 1.04),
           take("ship/forceField_002", 1.26, -9, .74, attack=.125))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    copyfile(ROOT / "art/audio/SFX_TwinLaser.wav", OUT / "SFX_TwinLaser.wav")
    build_weapons()
    build_hits()
    build_flight()
    build_instruments()
    build_feedback()
    build_music()
