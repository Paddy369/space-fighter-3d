"""Import equirectangular planet & moon PNG textures from build/textures/ into /Game/Textures/."""

from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "build" / "textures"
DEST = "/Game/Textures"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)


def main():
    pngs = sorted(SRC_DIR.glob("T_*.png"))
    if not pngs:
        raise FileNotFoundError(f"No T_*.png textures found in {SRC_DIR}; run tools/make_planet_textures.py first")

    tasks = []
    for png in pngs:
        task = ue.AssetImportTask()
        task.filename = str(png)
        task.destination_path = DEST
        task.destination_name = png.stem
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)

    TOOLS.import_asset_tasks(tasks)

    imported = 0
    for png in pngs:
        asset_path = f"{DEST}/{png.stem}"
        tex = ASSETS.load_asset(asset_path)
        if not isinstance(tex, ue.Texture2D):
            raise RuntimeError(f"Failed to import Texture2D: {asset_path}")
        tex.set_editor_property("address_x", ue.TextureAddress.TA_WRAP)
        if "HullDetail" in png.stem:
            tex.set_editor_property("address_y", ue.TextureAddress.TA_WRAP)
            tex.set_editor_property("srgb", False)
            if "Normal" in png.stem:
                tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_NORMALMAP)
        else:
            tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
            if "Clouds" in png.stem:
                tex.set_editor_property("srgb", False)
        ASSETS.save_loaded_asset(tex, only_if_is_dirty=False)
        imported += 1

    ue.log(f"Imported {imported} SpaceFighter textures")


if __name__ == "__main__":
    main()
