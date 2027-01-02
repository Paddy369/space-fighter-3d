"""Import the mastered samples from build/audio/ and the radio lines from build/voice/.

SF_AUDIO limits the run to a comma-separated list of cues, or to the radio lines with SF_AUDIO=voice.
SF_VOICE=M03_Exile,M18_Eve limits those to ids with one of these starts.
"""

import os
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "build" / "audio"
VOICE_DIR = ROOT / "build" / "voice"
DEST = "/Game/Audio"
COUNT = 99
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
LOOPS = {"SFX_AmbientSpace", "SFX_Engine", "SFX_Afterburner", "SFX_Music_Calm",
             "SFX_Music_Skirmish", "SFX_Music_Armada", "SFX_Music_Boss", "SFX_Heartbeat", "SFX_StormHum", "SFX_DistantBattle"}


def dynamics(name, kind, **values):
    """A compressor or limiter preset for a mix bus."""
    path = f"{DEST}/Mix/{name}"
    factory = ue.SoundSubmixEffectFactory()
    factory.set_editor_property("sound_effect_submix_preset_class", ue.SubmixEffectDynamicsProcessorPreset)
    preset = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else TOOLS.create_asset(
        name, f"{DEST}/Mix", ue.SubmixEffectDynamicsProcessorPreset, factory)
    settings = ue.SubmixEffectDynamicsProcessorSettings()
    settings.set_editor_property("dynamics_processor_type", kind)
    for key, value in values.items():
        settings.set_editor_property(key, value)
    preset.set_editor_property("settings", settings)
    ASSETS.save_loaded_asset(preset, only_if_is_dirty=False)
    return preset


def build_buses():
    """Battle, Cockpit, Music and Voice run into one limited master bus."""
    kinds = ue.SubmixEffectDynamicsProcessorType
    effects = {
        "Mix": dynamics("FX_MixLimiter", kinds.LIMITER, threshold_db=-3., attack_time_msec=3., release_time_msec=120.,
                        look_ahead_msec=3., knee_bandwidth_db=3.),
        "Battle": dynamics("FX_BattleGlue", kinds.COMPRESSOR, threshold_db=-20., ratio=2.6, attack_time_msec=12.,
                           release_time_msec=180., knee_bandwidth_db=8., output_gain_db=2.),
    }
    buses = {}
    for name in ("Mix", "Battle", "Cockpit", "Music", "Voice"):
        path = f"{DEST}/Mix/SM_{name}"
        bus = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else TOOLS.create_asset(
            f"SM_{name}", f"{DEST}/Mix", ue.SoundSubmix, ue.SoundSubmixFactory())
        bus.set_editor_property("submix_effect_chain", [effects[name]] if name in effects else [])
        if name != "Mix":
            ue.BattleAudio.link_bus(bus, buses["Mix"])
        buses[name] = bus
    for bus in buses.values():
        ASSETS.save_loaded_asset(bus, only_if_is_dirty=False)
    return buses


COCKPIT = ("UI", "Comms", "Mission", "Chain", "HitTick", "KillConfirm", "LowHull", "Recharge", "TargetLock", "Incoming",
           "WeaponSwitch", "Pickup", "MineBeep", "WaveAlert", "Victory", "Defeat", "Heartbeat", "BoostEmpty")


def bus_of(stem):
    name = stem.removeprefix("SFX_")
    if name.startswith(("Music_", "Sting")):
        return "Music"
    return "Cockpit" if name.startswith(COCKPIT) else "Battle"


def main():
    wavs = sorted(SRC_DIR.glob("SFX_*.wav"))
    if len(wavs) != COUNT:
        raise RuntimeError(f"Expected {COUNT} WAVs in {SRC_DIR}. Run tools/master_audio.py first.")

    if cue := os.getenv("SF_AUDIO"):
        wavs = [wav for wav in wavs if wav.stem in cue.split(",")]
        if not wavs and cue != "voice":
            raise ValueError(f"Unknown audio cue {cue}")

    voice = os.getenv("SF_AUDIO", "voice") == "voice"
    starts = tuple(f"VO_{start}" for start in os.getenv("SF_VOICE", "").split(","))
    lines = sorted(wav for wav in VOICE_DIR.glob("VO_*.wav") if wav.stem.startswith(starts)) if voice else []
    if voice and not lines and os.getenv("SF_AUDIO"):
        raise RuntimeError(f"No radio lines in {VOICE_DIR}. Run tools/build_comms.py first.")

    tasks = []
    for wav in wavs + lines:
        task = ue.AssetImportTask()
        task.filename = str(wav)
        task.destination_path = f"{DEST}/Voice" if wav in lines else DEST
        task.destination_name = wav.stem
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)

    TOOLS.import_asset_tasks(tasks)

    buses = build_buses()
    imported = 0
    for wav in wavs:
        asset_path = f"{DEST}/{wav.stem}"
        asset = ASSETS.load_asset(asset_path)
        if not isinstance(asset, ue.SoundWave):
            raise RuntimeError(f"Failed to import SoundWave: {asset_path}")
        asset.set_editor_property("looping", wav.stem in LOOPS)
        asset.set_editor_property("sound_submix_object", buses[bus_of(wav.stem)])
        if wav.stem.startswith("SFX_Music_"):
            # Keep all four stems on the same timeline even at zero volume.
            asset.set_editor_property("virtualization_mode", ue.VirtualizationMode.PLAY_WHEN_SILENT)
        # Avoid codec padding at the loop
        # boundary and streaming latency on the first trigger pull.
        asset.set_sound_asset_compression_type(ue.SoundAssetCompressionType.PCM)
        asset.set_editor_property("loading_behavior", ue.SoundWaveLoadingBehavior.FORCE_INLINE)
        if not ASSETS.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {asset_path}")
        imported += 1

    for wav in lines:
        asset = ASSETS.load_asset(f"{DEST}/Voice/{wav.stem}")
        if not isinstance(asset, ue.SoundWave):
            raise RuntimeError(f"Failed to import {wav.stem}")
        asset.set_editor_property("sound_submix_object", buses["Voice"])
        asset.set_sound_asset_compression_type(ue.SoundAssetCompressionType.BINK_AUDIO)
        if not ASSETS.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {wav.stem}")

    ue.log(f"Imported {imported} SpaceFighter audio assets and {len(lines)} radio lines")


if __name__ == "__main__":
    main()
