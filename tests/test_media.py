"""Media bank contract and optional checks on locally mastered audio."""

from array import array
from pathlib import Path
import sys
import unittest
import wave


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "unreal/SpaceFighter/Content"
WAVS = ROOT / "build/audio"
LOOPS = {"Engine", "Afterburner", "AmbientSpace"}
VARIANTS = {
    "Cannon", "PlasmaFire", "Pulse", "Ion", "SalvoFire", "Seeker", "Rocket",
    "ShieldHit", "HullHit", "Explosion", "Detonation", "Intercept",
}
BANK = LOOPS | VARIANTS | {name + "_B" for name in VARIANTS} | {
    "Cannon_C", "Boost", "Flyby", "TargetLock", "Incoming", "ShieldBreak",
    "Recharge", "WeaponSwitch", "Pickup", "Rift", "WarpIn", "WaveAlert", "Victory",
}


class AudioTests(unittest.TestCase):
    def test_game_bank(self):
        names = {path.stem for path in (CONTENT / "Audio").glob("*.uasset")}
        self.assertEqual(names, {"SFX_" + name for name in BANK})

    @unittest.skipUnless(WAVS.exists(), "run tools/master_audio.py to check WAVs")
    def test_playback_format_and_boundaries(self):
        takes = set()
        for cue in sorted(BANK):
            with self.subTest(cue=cue), wave.open(str(WAVS / f"SFX_{cue}.wav"), "rb") as wav:
                channels = 2 if cue in LOOPS else 1
                self.assertEqual(wav.getnchannels(), channels)
                self.assertEqual(wav.getsampwidth(), 2)
                self.assertEqual(wav.getframerate(), 48000)
                self.assertGreater(wav.getnframes(), 4800)
                pcm = wav.readframes(wav.getnframes())
                self.assertNotIn(pcm[:4096], takes, "duplicate attack")
                takes.add(pcm[:4096])
                data = array("h", pcm)
                if sys.byteorder == "big":
                    data.byteswap()
                peak = max(map(abs, data))
                self.assertGreater(peak, 4096)
                self.assertLess(peak, 32000)
                for start, end in zip(data[:channels], data[-channels:]):
                    if cue in LOOPS:
                        self.assertLess(abs(start - end), 512)
                    else:
                        self.assertLess(max(abs(start), abs(end)), 8)


if __name__ == "__main__":
    unittest.main()
