"""Media bank contract and optional checks on locally mastered audio."""

from array import array
import ast
import configparser
import math
from hashlib import sha256
from pathlib import Path
import re
import sys
import unittest
import wave

from fleet.catalog import build_pair
from fleet.geometry import bounds
from fleet.model import FINISHES
from tools import fetch_media_assets


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "unreal/SpaceFighter/Content"
WAVS = ROOT / "build/audio"
LOOPS = {"Engine", "Afterburner", "AmbientSpace", "Music_Calm", "Music_Skirmish", "Music_Armada", "Music_Boss", "Heartbeat", "StormHum", "DistantBattle"}
VARIANTS = {
    "Cannon", "PlasmaFire", "Pulse", "Ion", "SalvoFire", "Seeker", "Rocket",
    "ShieldHit", "HullHit", "Explosion", "Detonation", "Intercept", "CapitalTurret", "StrafePuff",
    "Pop", "CapitalBlast", "Thunder"}
FOUR_TAKES = {"Pulse", "ShieldHit", "HullHit", "Explosion", "Pop", "CapitalTurret"}
BANK = LOOPS | VARIANTS | {name + "_B" for name in VARIANTS} | {name + take for name in FOUR_TAKES for take in ("_C", "_D")} | {
    "TwinLaserCharge", "TwinLaserCool", "CarrierLaunch", "AltitudeShift", "BoostEmpty",
    "HitTickShield", "HitTickHull", "KillConfirm", "LowHullWarn", "TwinLaser", "Cannon_C", "Cannon_D", "Cannon_E", "Cannon_F", "Boost", "Flyby", "TargetLock", "Incoming", "ShieldBreak",
    "Recharge", "WeaponSwitch", "Pickup", "Rift", "WarpIn", "WaveAlert", "Victory", "Defeat",
    "UIMove", "UIConfirm", "UIBack", "UIDeny", "UITick", "MissionStart", "Chain", "CommsOpen", "CommsClose",
    "CannonTail", "SalvoCharge", "StingCapital", "StingWave", "StingLast", "MineBeep", "MineBlast",
}


class SpaceMediaTests(unittest.TestCase):
    def test_fleet_finishes(self):
        catalog = (CONTENT.parent / "Source/SpaceFighter/ShipCatalog.cpp").read_text()
        names = catalog.split("FinishNames = {", 1)[1].split("};", 1)[0]
        self.assertCountEqual(re.findall(r'TEXT\("(\w+)"\)', names), FINISHES.keys())
        instances = {path.stem for path in (CONTENT / "Materials/Hull").glob("MI_*.uasset")}
        self.assertEqual(instances, {"MI_" + name for name in FINISHES})
        self.assertTrue((CONTENT / "Materials/M_FleetHull.uasset").exists())
        self.assertTrue((ROOT / "unreal/shaders/Hull.ush").is_file())
        channels = {"Color", "Normal", "Roughness", "Lights"}
        maps = {f"T_Hull_{family}_{channel}" for family in ("Panel", "Vent", "Scale")
                for channel in channels if (family, channel) != ("Panel", "Lights")}
        self.assertEqual(maps, {path.stem for path in (CONTENT / "Textures").glob("T_Hull_*.uasset")})

    def test_station_projection_centres(self):
        catalog = (CONTENT.parent / "Source/SpaceFighter/ShipCatalog.cpp").read_text()
        for key in ("outpost", "fortress"):
            for ship in build_pair(key):
                with self.subTest(station=key, lod=ship.lod):
                    core = next(part for part in ship.parts if part.name == "Station/Core")
                    low, high = bounds(core.mesh.vertices)
                    line = next(line for line in catalog.splitlines() if f'"{ship.asset}"' in line
                                and "Station = FVector4f" in line)
                    params = line.split("FVector4f(", 1)[1].split(")", 1)[0]
                    center, radius, sectors, _ = [float(v.rstrip("f")) for v in params.split(",")]
                    self.assertAlmostEqual(center, (low[0] + high[0]) * 50, delta=1)
                    self.assertAlmostEqual(radius, (high[1] - low[1]) * 50, delta=1)
                    self.assertTrue(sectors.is_integer() and sectors > 0)

    def test_shader_sources_and_assets(self):
        source = (ROOT / "unreal/build_materials.py").read_text()
        tree = ast.parse(source)
        shaders = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "shader_material":
                name, shader = (ast.literal_eval(arg) for arg in node.args[:2])
                shaders[name] = shader
        self.assertIn("M_SpaceBackdrop", shaders)
        for name, shader in shaders.items():
            with self.subTest(name=name):
                self.assertTrue((CONTENT / "Materials" / f"{name}.uasset").exists())
                code = (ROOT / "unreal/shaders" / f"{shader}.ush").read_text()
                for include in re.findall(r'#include "([^"]+)"', code):
                    self.assertTrue((ROOT / "unreal/shaders" / include).exists())
        for texture in set(re.findall(r'"(T_[A-Za-z0-9_]+)"', source)):
            self.assertTrue((CONTENT / "Textures" / f"{texture}.uasset").exists(), texture)

    def test_loaded_material_inventory(self):
        authored = {item.stem for item in (CONTENT / "Materials").glob("M_*.uasset")}
        tree = ast.parse((ROOT / "unreal/verify_mission_one.py").read_text())
        editor = next(ast.literal_eval(node.value) for node in tree.body
                      if isinstance(node, ast.Assign) and node.targets[0].id == "MATERIALS")
        director = (CONTENT.parent / "Source/SpaceFighter/MissionOneDirector.cpp").read_text()
        names = director.split("MatNames = {", 1)[1].split("};", 1)[0]
        runtime = re.findall(r'TEXT\("(M_\w+)"\)', names)
        self.assertCountEqual(authored, editor)
        self.assertCountEqual(editor, runtime)

    def test_painted_and_standard_hulls_share_sector_and_damage_inputs(self):
        self.assertTrue((CONTENT / "Materials/MPC_SectorAtmosphere.uasset").is_file())
        for name in ("Hull", "Capital"):
            shader = (ROOT / f"unreal/shaders/{name}.ush").read_text()
            self.assertIn('#include "HullState.ush"', shader)
        self.assertTrue((CONTENT / "Materials/M_Asteroid.uasset").is_file())

    def test_carrier_defaults_match_catalog(self):
        config = configparser.ConfigParser()
        config.read(CONTENT.parent / "Config/SpaceFighterConfig.ini")
        catalog = (CONTENT.parent / "Source/SpaceFighter/ShipCatalog.cpp").read_text()
        bays = dict(re.findall(r'if \(K == "(\w+)"\) S.Carrier = \{([^}]+)\}', catalog))
        self.assertEqual(set(bays), {"calyx", "chrysalis", "haven", "fortress", "lotus", "geode", "solstice", "helios"})
        for key, fields in bays.items():
            section = config[f"Ship.{key}"]
            for field, literal in zip(("Reserve", "Burst", "ActiveCap", "Stagger", "Cooldown"), fields.split(",")):
                self.assertEqual(section.getfloat("Carrier" + field), float(literal.rstrip("f")), (key, field))
            self.assertLessEqual(section.getint("CarrierBurst"), section.getint("CarrierActiveCap"))
            self.assertLessEqual(section.getint("CarrierActiveCap"), config.getint("AI", "CarrierCraftCap"))
        self.assertEqual(config.getfloat("Weapons", "TwinLaserDuration"), 4.0)

    def test_hud_typefaces(self):
        for name in ("ChakraPetch-Bold", "BarlowSemiCondensed-SemiBold"):
            folder = CONTENT / "Fonts"
            self.assertEqual((folder / f"{name}.ttf").read_bytes()[:4], b"\x00\x01\x00\x00")
            terms = (folder / f"{name.split('-')[0]}-OFL.txt").read_text()
            self.assertIn("SIL OPEN FONT LICENSE Version 1.1", terms)
        config = (CONTENT.parent / "Config/DefaultGame.ini").read_text()
        self.assertIn('DirectoriesToAlwaysStageAsUFS=(Path="Fonts")', config)

    def test_orbital_maps(self):
        expected = {"T_MilkyWay", "T_Earth_Night", "T_Saturn_Rings", "T_NebulaWisp"}
        expected.update(f"T_{world}_Color" for world in
                        ("Earth", "SiriusPrime", "Tarymar", "Centauri", "Saturn", "Moon", "Mars"))
        expected.update(f"T_{world}_Clouds" for world in ("Earth", "SiriusPrime", "Tarymar"))
        expected.update(f"T_{world}_Normal" for world in ("Planet", "Moon", "Mars"))
        expected.update(f"T_Sky_{sky}" for sky in
                        ("SiriusNebula", "SolDeep", "EmeraldVeil", "SaturnGold", "CrimsonRift"))
        present = {path.stem for path in (CONTENT / "Textures").glob("*.uasset")}
        self.assertFalse(expected - present)

    def test_source_pins(self):
        media = fetch_media_assets
        for directory, manifest in (
            (media.HULL_DIR, media.HULL_PACKS),
            (media.PLANET_DIR, media.PLANETS), (media.NEBULA_DIR, media.NEBULAE),
            (media.SFX_EXT_DIR / "field", media.RECORDINGS), (media.SFX_ZIP_DIR, media.SOUND_PACKS),
        ):
            for name, (url, digest) in manifest.items():
                with self.subTest(source=name):
                    self.assertTrue(url.startswith("https://"))
                    self.assertRegex(digest, r"^[0-9a-f]{64}$")
                    path = directory / name
                    if path.exists():
                        self.assertEqual(sha256(path.read_bytes()).hexdigest(), digest)


class CommsTests(unittest.TestCase):
    def setUp(self):
        source = CONTENT.parent / "Source/SpaceFighter"
        text = (source / "CommsScript.h").read_text()
        self.lines = re.findall(r'\{TEXT\("(\w+)"\), ESpeaker::(\w+), TEXT\("([^"]+)"\)\}', text)
        self.timing = {name: (float(length), mouth) for name, length, mouth in
                       re.findall(r'\{TEXT\("(\w+)"\), ([\d.]+)f, TEXT\("(\d+)"\)\}', (source / "CommsTiming.inl").read_text())}
        self.calls = "".join((source / f"{name}.cpp").read_text() for name in
                             ("MissionOneDirector", "LateMissions", "FighterPawn", "FleetCommand", "AcePilot", "Elites", "EndlessMode", "FlightSchool", "CustomBattle", "Hazards", "Epilogue", "SafePassage", "FirstContact", "Interlude", "SecondActs"))

    def test_every_line_has_a_voice_a_face_and_matching_lips(self):
        ids = [line[0] for line in self.lines]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), set(self.timing))
        self.assertEqual(set(ids), {path.stem[3:] for path in (CONTENT / "Audio/Voice").glob("*.uasset")})
        for name, speaker, text in self.lines:
            with self.subTest(line=name):
                length, mouth = self.timing[name]
                self.assertAlmostEqual(len(mouth) / 20, length, delta=.06)
                self.assertLessEqual(len(text), 116, "subtitle does not fit the panel")
                self.assertTrue((CONTENT / f"Textures/T_Comms_{speaker}.uasset").exists())

    def test_every_line_is_used(self):
        moments = set(re.findall(r'Story\(TEXT\("(\w+)"\)', self.calls))
        direct = set(re.findall(r'TEXT\("((?:Any|M\d\d)_\w+)"\)', self.calls))
        for name, _, _ in self.lines:
            with self.subTest(line=name):
                self.assertTrue(name in direct or name.split("_")[1] in moments)
        for mission in range(1, 22):
            for moment in ("Intro", "Win"):
                self.assertIn(f"M{mission:02d}_{moment}", self.timing)


class AudioTests(unittest.TestCase):
    def test_game_bank(self):
        names = {path.stem for path in (CONTENT / "Audio").glob("*.uasset")}
        self.assertEqual(names, {"SFX_" + name for name in BANK})

    @unittest.skipUnless(WAVS.exists(), "run tools/master_audio.py to check WAVs")
    def test_adaptive_mix(self):
        for stem, target_db in (("Calm", -22), ("Skirmish", -18.5), ("Armada", -16.5), ("Boss", -16.5)):
            with self.subTest(stem=stem), wave.open(str(WAVS / f"SFX_Music_{stem}.wav")) as wav:
                data = array("h", wav.readframes(wav.getnframes()))
                if sys.byteorder == "big":
                    data.byteswap()
                self.assertNotEqual(data[::2], data[1::2])
                rms = math.sqrt(sum(x * x for x in data) / len(data)) / 32768
                self.assertAlmostEqual(20 * math.log10(rms), target_db, delta=.1)

    @unittest.skipUnless(WAVS.exists(), "run tools/master_audio.py to check WAVs")
    def test_playback_format_and_boundaries(self):
        takes = set()
        for cue in sorted(BANK):
            with self.subTest(cue=cue), wave.open(str(WAVS / f"SFX_{cue}.wav"), "rb") as wav:
                channels = 2 if cue in LOOPS else 1
                self.assertEqual(wav.getnchannels(), channels)
                self.assertEqual(wav.getsampwidth(), 2)
                self.assertEqual(wav.getframerate(), 48000)
                lengths = {"HitTickShield": .08, "HitTickHull": .09, "TwinLaser": 4,
                           "TwinLaserCharge": .6, "TwinLaserCool": .75, "LowHullWarn": .9, "MineBeep": .075}
                if cue.startswith("Music_") or cue in lengths:
                    self.assertEqual(wav.getnframes(), round(48000 * lengths.get(cue, 32)))
                else:
                    self.assertGreater(wav.getnframes(), 1200 if cue.startswith("UI") else 4800)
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
