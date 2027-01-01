"""Import the mastered samples from build/audio/ into /Game/Audio/."""

import os
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "build" / "audio"
DEST = "/Game/Audio"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
LOOPS = {"SFX_AmbientSpace", "SFX_Engine", "SFX_Afterburner", "SFX_Music_Calm",
             "SFX_Music_Skirmish", "SFX_Music_Armada"}


def main():
    wavs = sorted(SRC_DIR.glob("SFX_*.wav"))
    if len(wavs) != 57:
        raise RuntimeError(f"Expected 57 WAVs in {SRC_DIR}. Run tools/master_audio.py first.")

    if cue := os.getenv("SF_AUDIO"):
        wavs = [wav for wav in wavs if wav.stem == cue]
        if not wavs:
            raise ValueError(f"Unknown audio cue {cue}")

    tasks = []
    for wav in wavs:
        task = ue.AssetImportTask()
        task.filename = str(wav)
        task.destination_path = DEST
        task.destination_name = wav.stem
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)

    TOOLS.import_asset_tasks(tasks)

    imported = 0
    for wav in wavs:
        asset_path = f"{DEST}/{wav.stem}"
        asset = ASSETS.load_asset(asset_path)
        if not isinstance(asset, ue.SoundWave):
            raise RuntimeError(f"Failed to import SoundWave: {asset_path}")
        asset.set_editor_property("looping", wav.stem in LOOPS)
        if wav.stem.startswith("SFX_Music_"):
            # Keep all three stems on the same timeline even at zero volume.
            asset.set_editor_property("virtualization_mode", ue.VirtualizationMode.PLAY_WHEN_SILENT)
        # Avoid codec padding at the loop
        # boundary and streaming latency on the first trigger pull.
        asset.set_sound_asset_compression_type(ue.SoundAssetCompressionType.PCM)
        asset.set_editor_property("loading_behavior", ue.SoundWaveLoadingBehavior.FORCE_INLINE)
        if not ASSETS.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {asset_path}")
        imported += 1

    ue.log(f"Imported {imported} SpaceFighter audio assets")


if __name__ == "__main__":
    main()
