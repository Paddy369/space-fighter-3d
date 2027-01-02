"""Import real planetary, skybox, normal & VFX PNG textures from build/textures/ into /Game/Textures/."""

import os
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "build" / "textures"
DEST = "/Game/Textures"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)


def main():
    pngs = sorted(SRC_DIR.glob("T_*.png"))
    selection = os.environ.get("SF_TEXTURES", "").split(",")
    if selection != [""]:
        pngs = [png for png in pngs if png.stem in selection]
        missing = set(selection) - {png.stem for png in pngs}
        if missing:
            raise FileNotFoundError(f"Missing textures {missing}")
    if not pngs:
        raise FileNotFoundError(f"No T_*.png textures found in {SRC_DIR}; run tools/fetch_media_assets.py first")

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
        stem = png.stem
        asset_path = f"{DEST}/{stem}"
        tex = ASSETS.load_asset(asset_path)
        if not isinstance(tex, ue.Texture2D):
            raise RuntimeError(f"Failed to import Texture2D: {asset_path}")

        if stem.startswith("T_Hull_"):
            tex.set_editor_property("address_x", ue.TextureAddress.TA_WRAP)
            tex.set_editor_property("address_y", ue.TextureAddress.TA_WRAP)
            normal = stem.endswith("_Normal")
            # The source maps are OpenGL (+Y). Convert normals on import.
            tex.set_editor_property("srgb", stem.endswith("_Color"))
            tex.set_editor_property("flip_green_channel", normal)
            tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_NORMALMAP
                                    if normal else ue.TextureCompressionSettings.TC_BC7)
        elif stem in ("T_PlasmaNoise", "T_HexShield") or "HullDetail" in stem:
            tex.set_editor_property("address_x", ue.TextureAddress.TA_WRAP)
            tex.set_editor_property("address_y", ue.TextureAddress.TA_WRAP)
            tex.set_editor_property("srgb", False)
            if "Normal" in stem:
                tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_NORMALMAP)
        elif stem.endswith("_Normal"):
            tex.set_editor_property("address_x", ue.TextureAddress.TA_WRAP)
            tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_NORMALMAP)
        else:
            plate = stem.startswith("T_Sky_") or stem == "T_NebulaWisp"
            mask = stem.endswith(("_Clouds", "_Night")) or stem == "T_BlastVolume"
            face = stem.startswith("T_Comms_")
            clamp = plate or face or stem in ("T_Saturn_Rings", "T_BlastVolume")
            tex.set_editor_property("address_x", ue.TextureAddress.TA_CLAMP if clamp else ue.TextureAddress.TA_WRAP)
            tex.set_editor_property("address_y", ue.TextureAddress.TA_CLAMP)
            tex.set_editor_property("srgb", not mask)
            tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_BC7)
            tex.set_editor_property("mip_gen_settings", ue.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
            # Angular projections use view vectors, not mesh UV derivatives.
            tex.set_editor_property("never_stream", plate or face or stem in ("T_MilkyWay", "T_BlastVolume"))

        ASSETS.save_loaded_asset(tex, only_if_is_dirty=False)
        imported += 1

    ue.log(f"Imported {imported} SpaceFighter textures")


if __name__ == "__main__":
    main()
