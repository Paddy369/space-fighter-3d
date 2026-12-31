"""Import all mastered CC0 SFX WAVs from build/audio/ into /Game/Audio/."""

from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "build" / "audio"
DEST = "/Game/Audio"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)


def main():
    wavs = sorted(SRC_DIR.glob("*.wav"))
    if not wavs:
        raise FileNotFoundError(f"No WAV files found in {SRC_DIR}; run tools/master_audio.py first")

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
        if wav.stem == "SFX_AmbientSpace":
            asset.set_editor_property("looping", True)
        ASSETS.save_loaded_asset(asset, only_if_is_dirty=False)
        imported += 1

    ue.log(f"Imported {imported} SpaceFighter audio assets")


if __name__ == "__main__":
    main()
