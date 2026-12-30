"""Create & assign a MaterialInstanceConstant using M_CapitalHull_Master for a capital ship (>= 50 m)."""

import json
import os
from pathlib import Path
import sys

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MEL = ue.MaterialEditingLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
MANIFEST = ROOT / "images" / "alien_renders" / "manifest.json"


def _find_ship_textures(ship_folder: str):
    """Locate imported macro BaseColor, ORM, and Normal textures under a ship folder."""
    tex_map = {"BaseColor": None, "ORM": None, "Normal": None}
    for path in sorted(ASSETS.list_assets(ship_folder, recursive=True)):
        asset = ASSETS.load_asset(path)
        if not isinstance(asset, ue.Texture2D):
            continue
        name = asset.get_name()
        low = name.lower()
        if "normal" in low or low.endswith("_n"):
            tex_map["Normal"] = asset
        elif "orm" in low or "metallicroughness" in low:
            tex_map["ORM"] = asset
        elif "basecolor" in low or "albedo" in low or "color" in low:
            tex_map["BaseColor"] = asset
    return tex_map


def apply_to_ship(key: str):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if key not in manifest["ships"]:
        raise ValueError(f"Unknown ship key: {key}")
    length_m = float(manifest["ships"][key]["length_m"])
    asset_name = f"SM_Katuri_{key.title()}"
    ship_folder = f"/Game/Generated/Ships/Katuri_{key.title()}"
    mesh_path = f"{ship_folder}/{asset_name}"
    mesh = ASSETS.load_asset(mesh_path)
    if not isinstance(mesh, ue.StaticMesh):
        raise FileNotFoundError(f"Imported StaticMesh not found: {mesh_path}")

    parent = ASSETS.load_asset("/Game/Materials/M_CapitalHull_Master")
    if not isinstance(parent, ue.Material):
        raise FileNotFoundError("Missing /Game/Materials/M_CapitalHull_Master; run unreal/build_materials.py first")

    mi_name = f"MI_{key.title()}_CapitalHull"
    mi_path = f"{ship_folder}/{mi_name}"
    if ASSETS.does_asset_exist(mi_path):
        mi = ASSETS.load_asset(mi_path)
    else:
        mi = TOOLS.create_asset(mi_name, ship_folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    if not mi:
        raise RuntimeError(f"Failed to create {mi_path}")

    MEL.set_material_instance_parent(mi, parent)
    tiling = max(8.0, round(length_m / 6.0, 1))
    MEL.set_material_instance_scalar_parameter_value(mi, "DetailTiling", tiling)
    MEL.set_material_instance_scalar_parameter_value(mi, "DetailNormalStrength", 0.65)
    MEL.set_material_instance_scalar_parameter_value(mi, "DetailRoughnessStrength", 0.25)

    tex_map = _find_ship_textures(ship_folder)
    if tex_map["BaseColor"]:
        MEL.set_material_instance_texture_parameter_value(mi, "MacroBaseColor", tex_map["BaseColor"])
    if tex_map["ORM"]:
        MEL.set_material_instance_texture_parameter_value(mi, "MacroORM", tex_map["ORM"])
    if tex_map["Normal"]:
        MEL.set_material_instance_texture_parameter_value(mi, "MacroNormal", tex_map["Normal"])

    MEL.update_material_instance(mi)
    if not ASSETS.save_loaded_asset(mi, only_if_is_dirty=False):
        raise RuntimeError(f"Failed to save {mi_path}")

    # Assign instance to the primary hull material slot.
    mesh.set_material(0, mi)
    if not ASSETS.save_loaded_asset(mesh, only_if_is_dirty=False):
        raise RuntimeError(f"Failed to save {mesh_path}")
    ue.log(f"Applied capital detail shader to {key} ({mi_path}, DetailTiling={tiling})")


def main():
    key = os.getenv("SF_CAPITAL_SHIP", "").strip()
    if not key and len(sys.argv) > 1:
        key = sys.argv[1].strip()
    if not key:
        raise RuntimeError("Set SF_CAPITAL_SHIP=<ship_key>")
    apply_to_ship(key)


if __name__ == "__main__":
    main()
