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


FOUR = ("", "_B", "_C", "_D")   # Takes of the cues a long battle repeats most.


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
    for i, suffix in enumerate(FOUR):
        effect("CapitalTurret" + suffix,
               take(f"bang/cannon_0{(1, 4, 2, 5)[i]}", .95, 0, .52, low=38, high=220),
               take("field/heavy", .95, -2, (.68, .68, .61, .75)[i], start=.146),
               take(f"hit/impactMetal_heavy_00{(3, 3, 1, 4)[i]}", .33, -5, delay=.015))
    for i, suffix in enumerate(("", "_B")):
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


BPM, BARS = 120, 16
MUSIC_LENGTH = BARS * 4 * 60 / BPM      # 32 s
# Two eight-bar phrases in A minor: Am F C G, then Am F Dm E.
CHORDS = ((57, 60, 64), (53, 57, 60), (60, 64, 67), (55, 59, 62),
          (57, 60, 64), (53, 57, 60), (50, 53, 57), (52, 56, 59))


def note(pitch):
    return 440 * 2 ** ((pitch - 69) / 12)


class Track:
    """Mono or stereo notes on a looped timeline. Tails wrap around the seam."""
    def __init__(self):
        self.data = np.zeros((samples(MUSIC_LENGTH), 2))

    def add(self, beat, sound, level=1., pan=0.):
        where = (samples(beat * 60 / BPM) + np.arange(len(sound))) % len(self.data)
        for side, weight in enumerate((np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4))):
            np.add.at(self.data[:, side], where, sound * level * weight)

    def space(self, delay, feedback, wet):
        """Ping-pong echo that wraps, so the loop stays seamless."""
        out, echo = self.data.copy(), self.data
        for i in range(1, 6):
            echo = np.roll(echo[:, ::-1], samples(delay), axis=0) * feedback
            out += echo * wet
        self.data = out
        return self


def saw(hz, length, voices=5, spread=.006, bright=14, seed=0):
    t = np.arange(samples(length)) / RATE
    rng = np.random.default_rng(seed)
    out = np.zeros(len(t))
    for v in np.linspace(-spread, spread, voices):
        phase = rng.uniform(0, 2 * np.pi)
        for n in range(1, bright + 1):
            if hz * n < 9000:
                out += np.sin(2 * np.pi * hz * (1 + v) * n * t + phase * n) / n
    return out / voices


def envelope(length, attack, release, decay=0.):
    t = np.arange(samples(length)) / RATE
    shape = np.minimum(1, t / attack) * np.minimum(1, (length - t) / release)
    return np.maximum(shape, 0) * np.exp(-decay * t)


def onset(sound):
    """A one millisecond ramp, so that a hit on the loop seam cannot click."""
    count = samples(.001)
    sound[:count] *= np.linspace(0, 1, count)
    return sound


def kick():
    t = np.arange(samples(.42)) / RATE
    return onset(np.sin(2*np.pi*(46*t + 9.5*(1-np.exp(-28*t)))) * np.exp(-8.5*t) + .25*np.exp(-300*t))


def drum(hz, seed, decay=7.):
    t = np.arange(samples(.7)) / RATE
    skin = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-26*t) * .22
    return onset((np.sin(2*np.pi*(hz*t + 2.2*(1-np.exp(-24*t)))) + skin) * np.exp(-decay*t))


def snare(seed):
    t = np.arange(samples(.28)) / RATE
    noise = np.random.default_rng(seed).standard_normal(len(t))
    band = signal.butter(2, (900, 7800), btype="bandpass", fs=RATE, output="sos")
    return onset(.6*signal.sosfilt(band, noise)*np.exp(-17*t) + .5*np.sin(2*np.pi*188*t)*np.exp(-27*t))


def hat(seed, decay=70.):
    t = np.arange(samples(.14)) / RATE
    noise = np.random.default_rng(seed).standard_normal(len(t))
    return onset(signal.sosfilt(signal.butter(3, 7200, btype="highpass", fs=RATE, output="sos"), noise) * np.exp(-decay*t))


def build_music():
    """Original score in four synchronized 32 s layers on one harmony, so any blend fits."""
    pad, arp, bass, drums, horns, lead = (Track() for _ in range(6))
    for bar in range(BARS):
        chord = CHORDS[bar // 2 % 8]
        beat = bar * 4
        if bar % 2 == 0:
            for i, pitch in enumerate((chord[0]-12, *chord, chord[1]+12)):
                body = saw(note(pitch), 4.9, bright=5, seed=10*bar+i) * envelope(4.9, 1.1, 1.3)
                pad.add(beat, body, .30 if i else .42, (i-2)*.33)
            for i, pitch in enumerate((chord[0]-12, chord[2]-12, chord[0], chord[1])):
                # Horns swell into the second bar of each chord.
                horns.add(beat, saw(note(pitch), 3.9, bright=9, seed=77+bar+i) * envelope(3.9, .5, .8), .30, (i-1.5)*.3)
        pattern = (0, 1, 2, 3, 4, 3, 2, 1)
        ladder = (*chord, chord[0]+12, chord[1]+12)
        for step in range(8):
            tone = saw(note(ladder[pattern[step]]+12), .42, voices=3, bright=6, seed=step) * envelope(.42, .004, .1, 7)
            arp.add(beat + step/2, tone, .34 if step % 4 else .46, .55*np.sin(step*1.9))
        root = chord[0] - 24 if chord[0] >= 57 else chord[0] - 12
        for step, accent in enumerate((1, 0, .7, .7, 0, .8, 0, .7)):
            if accent:
                low = saw(note(root), .30, voices=2, bright=8, seed=3) * envelope(.30, .004, .07, 5)
                bass.add(beat + step/2, low, .85*accent)
        for step in (0, 1.5, 2, 3.5) if bar % 4 != 3 else (0, 1.5, 2, 3, 3.5):
            drums.add(beat + step, kick(), 1.05 if step % 2 == 0 else .7)
        for step in (1, 3):
            drums.add(beat + step, snare(bar), .8)
        for step in range(8):
            drums.add(beat + step/2, hat(step, 70 if step % 2 else 110), .22 if step % 2 else .13, .25)
        if bar % 4 == 3:
            for i, hz in enumerate((132, 118, 98, 80)):
                drums.add(beat + 2 + i*.5, drum(hz, i), .75, .5-.33*i)
    # A short theme over the second phrase keeps the top layer from looping audibly.
    theme = ((0, 69, 1.5), (1.5, 72, .5), (2, 76, 2), (4, 74, 1), (5, 72, 1), (6, 69, 2),
             (8, 72, 1.5), (9.5, 76, .5), (10, 79, 2), (12, 77, 1), (13, 76, 1), (14, 72, 2),
             (16, 69, 1.5), (17.5, 72, .5), (18, 76, 2), (20, 81, 2), (22, 77, 2),
             (24, 76, 1), (25, 80, 1), (26, 83, 2), (28, 80, 2), (30, 76, 2))
    for when, pitch, beats in theme:
        length = beats * 60 / BPM + .16
        for octave, level in ((-12, .5), (0, .36)):
            lead.add(32 + when, saw(note(pitch+octave), length, bright=8, seed=pitch) * envelope(length, .03, .15, .5), level)
    ostinato = Track()
    for bar in range(BARS):
        chord = CHORDS[bar // 2 % 8]
        for step in range(16):
            pitch = chord[(0, 0, 2, 0, 1, 0, 2, 1)[step % 8]]
            ostinato.add(bar*4 + step/4, saw(note(pitch), .17, voices=3, bright=10, seed=step)
                         * envelope(.17, .003, .05, 9), .34 if step % 4 else .5, .35 if step % 2 else -.35)
        if bar % 2 == 0:
            ostinato.add(bar*4, drum(58, bar, 3.6), 1.5)
    # The boss layer: a low two-note threat against the chord, war drums and braying horns.
    menace, war, bray = Track(), Track(), Track()
    for bar in range(BARS):
        chord = CHORDS[bar // 2 % 8]
        root = chord[0] - 24 if chord[0] >= 57 else chord[0] - 12
        for step in range(16):
            accent = step in (0, 3, 6, 10, 12)
            menace.add(bar*4 + step/4, saw(note(root + (12 if step in (6, 12) else 0)), .2, voices=3, bright=14, seed=step)
                       * envelope(.2, .003, .05, 8), .9 if accent else .42, .2 if step % 2 else -.2)
            # The same figure two octaves up keeps the threat audible on small speakers.
            if accent:
                menace.add(bar*4 + step/4, saw(note(root + 24 + (1 if step == 10 and bar % 4 == 3 else 0)), .26, bright=16, seed=step)
                           * envelope(.26, .003, .08, 6), .85, .3 if step % 2 else -.3)
        for step, hz, level in ((0, 52, 1.5), (1.5, 62, .9), (2, 52, 1.2), (3, 74, .8), (3.5, 66, .9)):
            war.add(bar*4 + step, drum(hz, 20 + bar, 4.6), level, .4*np.sin(step*2))
        for step in range(8):
            war.add(bar*4 + step/2, snare(40 + step), .16 if step % 2 else .30, -.2)
        if bar % 2 == 0:
            for i, pitch in enumerate((chord[0]-24, chord[0]-12, chord[2]-12)):
                bray.add(bar*4, saw(note(pitch), 1.7, bright=16, seed=130+bar+i) * envelope(1.7, .05, .7, .9), .55, (i-1)*.4)
                bray.add(bar*4 + 4, saw(note(pitch), .9, bright=16, seed=150+bar+i) * envelope(.9, .04, .4, 1.5), .45, (1-i)*.4)
    bray.space(.25, .4, .35)
    pad.space(.375, .5, .5)
    arp.space(.375, .55, .6)
    lead.space(.25, .45, .45)
    horns.space(.5, .35, .3)
    air = np.resize(bed("space/loop_ambient_01", 17, -14, .6, high=950), len(pad.data))
    air = air * np.sin(np.pi * np.arange(len(air)) / len(air)) ** 2
    calm = pad.data + .42*arp.data + .7*np.column_stack((air, np.roll(air, 2048)))
    skirmish = .62*pad.data + .8*arp.data + 1.05*bass.data + .8*drums.data
    armada = .42*pad.data + 1.05*bass.data + 1.05*drums.data + .85*horns.data + .9*ostinato.data + .95*lead.data
    boss = .30*pad.data + 1.05*menace.data + .55*war.data + .5*drums.data + 1.15*bray.data + .9*horns.data + .45*ostinato.data
    for name, db, data in (("Calm", -22, calm), ("Skirmish", -18.5, skirmish), ("Armada", -16.5, armada), ("Boss", -16.5, boss)):
        low = signal.butter(2, 28, btype="highpass", fs=RATE, output="sos")
        # Filter two rounds and keep the second, so that the seam carries its own history.
        data = signal.sosfilt(low, np.vstack((data, data)), axis=0)[len(data):]
        data = np.tanh(data * (.30 / data.std()))
        data *= min(gain(db) / data.std(), .93 / abs(data).max())
        write("Music_" + name, data)


def brass_hit(root, length, chord=(0, 7, 12, 15)):
    return sum(saw(note(root+i), length, bright=12, seed=root+i) for i in chord) * envelope(length, .012, length*.6, 1.5)


def build_stingers():
    """One-shot accents in the key of the score."""
    boom = np.pad(drum(44, 5, 2.4), (0, samples(1.2)))
    effect("StingCapital", 1.3*brass_hit(45, 2.6), 2.2*boom, take("field/rumble", 1.8, -6, 1.2, start=4.3, release=1.3))
    rise = np.concatenate([brass_hit(p, .24) for p in (45, 48, 52)] + [brass_hit(57, 1.3)])
    effect("StingWave", rise, np.pad(drum(62, 8, 4), (samples(.72), 0)) * 2)
    effect("StingLast", *(np.pad(brass_hit(p, l), (samples(d), 0)) for p, l, d in
                          ((57, .3, 0), (60, .3, .25), (64, 1.5, .5))), np.pad(drum(73, 2, 4), (samples(.5), 0)) * 2)

    # Lost: the theme steps down and the last drum is left alone.
    effect("Defeat", *(np.pad(brass_hit(p, l, chord), (samples(d), 0)) for p, l, d, chord in
                       ((57, .8, 0, (0, 3, 7)), (53, .8, .6, (0, 4, 7)), (50, .9, 1.2, (0, 3, 7)), (45, 2.4, 1.9, (0, 7, 12)))),
           np.pad(drum(40, 6, 2.2), (samples(1.9), 0)) * 2.4, peak=-4)


def build_heartbeat():
    """One beat a second that starts and ends in silence, so it loops at any pitch."""
    beat = np.zeros(samples(1.))
    for when, hz, db in ((.04, 66, 0), (.33, 57, -4)):
        thump = (drum(hz, 9, 15) + .5*drum(hz*3.1, 9, 22)) * gain(db)
        start = samples(when)
        beat[start:start + len(thump)] += thump[:len(beat) - start]
    beat = np.tanh(3.5 * beat)   # Overtones carry it on small speakers.
    beat = signal.sosfilt(signal.butter(2, 480, fs=RATE, output="sos"), beat)
    beat[-samples(.05):] *= np.linspace(1, 0, samples(.05))
    beat *= .5 / abs(beat).max()
    write("Heartbeat", np.column_stack((beat, beat)))


def build_interface():
    effect("UIMove", sweep(.045, 1750, 1900, -4), take("fx/switch_01", .05, -9, 1.9, start=.024, low=900), peak=-9)
    effect("UIConfirm", sweep(.09, 880, 890, 0), np.pad(sweep(.17, 1320, 1330, 0), (samples(.055), 0)),
           take("fx/switch_01", .07, -4, 1.3, start=.024), peak=-6)
    effect("UIBack", sweep(.08, 920, 900, 0), np.pad(sweep(.13, 610, 590, 0), (samples(.05), 0)), peak=-7)
    effect("UIDeny", sweep(.10, 210, 190, 0), np.pad(sweep(.14, 180, 160, 0), (samples(.11), 0)), peak=-7)
    effect("UITick", sweep(.035, 2300, 2350, 0), peak=-11)
    effect("MissionStart", sweep(.9, 110, 440, -3, True), take("ship/forceField_000", 1.1, -4, .8, attack=.5),
           np.pad(brass_hit(57, 1.1, (0, 7, 12)), (samples(.8), 0)) * .9)
    effect("Chain", take("digital/phaseJump3", .2, -9), sweep(.14, 660, 670, 0),
           np.pad(sweep(.2, 990, 1000, 0), (samples(.07), 0)), peak=-5)
    # Two syllables for a radio link: key down and key up.
    hiss = jet(.16, 1500, 4200, 91)
    effect("CommsOpen", .8*hiss, sweep(.05, 1450, 1450, 0), np.pad(sweep(.07, 1940, 1940, 0), (samples(.055), 0)), peak=-8)
    effect("CommsClose", hiss, sweep(.06, 1450, 980, 0), peak=-9)
    effect("CannonTail", take("field/gear", .34, 0, 2.2, start=.4, low=700, high=6200), jet(.3, 900, 4200, 12), peak=-7)
    effect("SalvoCharge", sweep(.16, 240, 1250, 0, True), jet(.15, 1800, 7000, 8), peak=-6)


def build_weapons():
    # Three individual range reports. The first 100 ms give the coil a physical
    # attack. Keep the low-mid body clear before the next 140 ms trigger pull.
    # Six combinations of click, body and thump share the same recordings.
    for i, suffix in enumerate(("", "_B", "_C", "_D", "_E", "_F")):
        k = i % 3
        shift = 1 + .035*(i//3)
        effect("Cannon" + suffix,
               take("field/blaster", .52, 0, 1.34*shift, start=3*k, high=10500, release=.36),
               take(f"ship/laserLarge_00{(k+i//3) % 3}", .32, -5, 1.13/shift, high=8300),
               take("field/qubodup", .17, -4, .78*shift, start=.998 + 2*((k+2*(i//3)) % 3), low=130, high=5800),
               take(f"hit/impactMetal_heavy_00{(i*2) % 5}", .14, -4, .91, delay=.004, high=2200),
               sweep(.11, 128, 52, -5))

    # Light fighter fire, sustained beams, heavy ion bolts and twin salvo
    # deliberately use different contours even through laptop speakers.
    for i, suffix in enumerate(FOUR):
        effect("Pulse" + suffix,
               take("field/plasma", .36, 0, (1.36, 1.22, 1.45, 1.29)[i], start=.086),
               take(f"ship/laserSmall_00{(0, 3, 1, 4)[i]}", .24, -8, 1.08, high=7000),
               take(f"ship/laserLarge_00{(3, 4, 1, 2)[i]}", .24, -3, 1.6, high=5200))
    for i, suffix in enumerate(("", "_B")):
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
    for i, suffix in enumerate(FOUR):
        effect("Explosion" + suffix,
               take(f"ship/explosionCrunch_00{(0, 1, 4, 3)[i]}", .82, 0, (1.16, 1.16, 1.06, 1.24)[i]),
               take(f"bang/bang_0{(5, 6, 3, 8)[i]}", .55, -4, .85),
               take("field/launch", .84, -8, .83, start=5.1 + 2*(i//2), attack=.045))
        effect("Pop" + suffix,
               take(f"ship/explosionCrunch_00{(0, 2, 3, 4)[i]}", .34, 0, (1.55, 1.70, 1.46, 1.62)[i]),
               take(f"bang/bang_0{(6, 5, 2, 9)[i]}", .26, -3, 1.35),
               sweep(.14, (190, 190, 168, 214)[i], 60, -4))
        effect("ShieldHit" + suffix,
               take("field/impact", .46, 0, (1.58, 1.76, 1.47, 1.67)[i], start=.15, high=9800),
               take(f"shield/{(1, 7, 3, 9)[i]}", .42, -5, 1.33, start=.05*(i % 2)),
               take("field/rail", .39, -4, (2.38, 2.38, 2.14, 2.62)[i], start=.055, low=170),
               take(f"fx/glass_0{(1, 1, 3, 2)[i]}", .27, -10, .72, start=.004, high=8100))
        effect("HullHit" + suffix,
               take(f"hit/impactMetal_heavy_00{(3, 4, 0, 2)[i]}", .38, 0, .63),
               take(f"fx/slam_0{(3, 4, 1, 7)[i]}", .4, -2, .76, start=.008 + (i % 2)*.012),
               take(f"ship/impactMetal_00{(3, 4, 0, 2)[i]}", .46, -3, .69, high=7500))
    for i, suffix in enumerate(("", "_B")):
        effect("Detonation" + suffix,
               take("field/heavy", 1.25, -5, .54, start=.146),
               take("field/rumble", 2.45, -5, 1.45, start=4.3, attack=.22, release=1.65),
               take(f"ship/explosionCrunch_00{1+2*i}", 1.6, 0, .84),
               take("space/explosion_01", 1.85, -3, .89, start=.065),
               take("ship/lowFrequency_explosion_000", 2.15, -3, .91, low=35),
               take("field/launch", 1.65, -7, .68, start=9.6 + i, attack=.05),
               take(f"fx/slam_0{5+i}", .62, -6, .55, delay=.12, low=180),
               take("fx/glass_04", .94, -12, .57, delay=.24, high=5600))
        # Capitals: a hit, a falling sub, tearing metal and a long tail.
        effect("CapitalBlast" + suffix,
               take("field/heavy", 1.7, -3, .42, start=.146),
               take(f"ship/explosionCrunch_00{3-2*i}", 2.1, -1, .6),
               sweep(2.6, 74, 24, 2), np.pad(sweep(1.6, 58, 27, -2), (samples(.42), 0)),
               take("field/rumble", 4.6, -2, 1.05, start=3.2 + i, attack=.3, release=3.2),
               take("space/explosion_01", 2.2, -4, .66, start=.065),
               take(f"fx/slam_0{5+i}", 1., -6, .42, delay=.55, low=120),
               take(f"ship/impactMetal_00{3+i}", 1.1, -8, .4, delay=.95, high=5200),
               take("fx/glass_04", 1.4, -14, .45, delay=.6, high=5200))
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


def crackle(length, rate, seed, low, high, decay):
    """Randomly spaced noise bursts, each with a sharp start and its own level."""
    dice = np.random.default_rng(seed)
    out = np.zeros(samples(length))
    at = 0.
    while (at := at + dice.exponential(1 / rate)) < length - .05:
        size = min(samples(4 / decay), len(out) - samples(at))
        t = np.arange(size) / RATE
        out[samples(at):samples(at) + size] += dice.uniform(.2, 1) ** 2 * np.exp(-decay * t) * dice.standard_normal(size)
    band = signal.butter(2, (low, high), btype="bandpass", fs=RATE, output="sos")
    return signal.sosfilt(band, out)


def level(layer, db):
    return layer * gain(db) / loudest_window(layer)


def build_hazards():
    effect("MineBeep", sweep(.075, 1560, 1540, 0), sweep(.075, 3120, 3080, -9), jet(.02, 2600, 7000, 51), peak=-5)
    effect("MineBlast",
           take("hit/impactMetal_heavy_003", .5, 0, .52),
           take("ship/explosionCrunch_003", 1.3, 0, .72),
           sweep(1.5, 96, 27, 1),
           take("fx/slam_05", .7, -5, .6, delay=.05, low=150),
           take("ship/impactMetal_004", .8, -9, .6, delay=.3, high=5200),
           take("field/rumble", 2.4, -6, 1.2, start=5, attack=.2, release=1.7))
    for i, suffix in enumerate(("", "_B")):
        effect("Thunder" + suffix,
               level(crackle(.5, 46, 60 + i, 900, 9000, 60), 0), sweep(.16, 2600, 160, -6),
               level(crackle(2.3, 9, 70 + i, 45, 420, 5) * np.exp(-1.5 * np.arange(samples(2.3)) / RATE), -1),
               take("field/rumble", 2.6, -4, .95, start=4 + i, attack=.08, release=2.1))
    length = 13.
    t = np.arange(samples(length)) / RATE
    hum = sum(np.sin(2*np.pi*hz*t + i) / (i + 1) for i, hz in enumerate((55, 110.4, 165.2, 221)))
    swell = .7 + .3*np.sin(2*np.pi*t/3.1)
    wind = signal.sosfilt(signal.butter(2, (140, 900), btype="bandpass", fs=RATE, output="sos"),
                          np.random.default_rng(81).standard_normal(len(t))) * (.6 + .4*np.sin(2*np.pi*t/4.7))
    loop("StormHum", level(hum * swell, 0), level(wind, -5), level(crackle(length, 7, 82, 2200, 9000, 90), -7), rms=-22)
    length = 21.
    loop("DistantBattle",
         level(crackle(length, 2.2, 91, 30, 190, 2.6), 0),
         level(crackle(length, 1.1, 92, 60, 420, 4.5), -6),
         level(crackle(length, 6, 93, 250, 900, 22), -17), rms=-21)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    copyfile(ROOT / "art/audio/SFX_TwinLaser.wav", OUT / "SFX_TwinLaser.wav")
    build_weapons()
    build_hits()
    build_flight()
    build_instruments()
    build_feedback()
    build_interface()
    build_stingers()
    build_heartbeat()
    build_hazards()
    build_music()
