"""Bind the shared PBR master and per-ship maps to painted hulls."""

import os
from pathlib import Path
import sys

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from fleet.catalog import DESIGNS
finally:
    sys.path.pop(0)

ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MEL = ue.MaterialEditingLibrary
TOOLS = ue.AssetToolsHelpers.get_asset_tools()


def _find_ship_textures(ship_folder: str):
    """Locate imported macro BaseColor, ORM, and Normal textures under a ship folder (excluding SourceLOD)."""
    tex_map = {"BaseColor": None, "ORM": None, "Normal": None}
    found_paths = []
    for path in sorted(ASSETS.list_assets(ship_folder, recursive=True)):
        if "/SourceLOD/" in path:
            continue
        asset = ASSETS.load_asset(path)
        if not isinstance(asset, ue.Texture2D):
            continue
        found_paths.append(path)
        name = asset.get_name()
        low = name.lower()
        if "emissive" in low:
            tex_map["Emissive"] = asset
        elif "normal" in low or low.endswith("_n"):
            tex_map["Normal"] = asset
        elif "orm" in low or "metallicroughness" in low:
            tex_map["ORM"] = asset
        elif any(tok in low for tok in ("basecolor", "albedo", "color", "diffuse")):
            tex_map["BaseColor"] = asset
    return tex_map, found_paths


def _load_ship_mesh(ship_folder: str, asset_name: str):
    candidates = (
        f"{ship_folder}/{asset_name}/StaticMeshes/{asset_name}",
        f"{ship_folder}/{asset_name}",
    )
    for mesh_path in candidates:
        mesh = ASSETS.load_asset(mesh_path)
        if isinstance(mesh, ue.StaticMesh):
            return mesh, mesh_path
    raise FileNotFoundError(f"Imported StaticMesh not found at any of: {list(candidates)}")


def apply_to_ship(key: str):
    if key not in DESIGNS:
        raise ValueError(f"Unknown ship key: {key}")
    design = DESIGNS[key]
    length_m = float(design.length_m)
    faction = design.faction
    asset_name = f"SM_{faction}_{key.title()}"
    ship_folder = f"/Game/Generated/Ships/{faction}_{key.title()}"
    mesh, mesh_path = _load_ship_mesh(ship_folder, asset_name)

    parent = ASSETS.load_asset("/Game/Materials/M_CapitalHull_Master")
    if not isinstance(parent, ue.Material):
        raise FileNotFoundError("Missing /Game/Materials/M_CapitalHull_Master; run unreal/build_materials.py first")

    tex_map, found_paths = _find_ship_textures(ship_folder)
    missing = [k for k, v in tex_map.items() if v is None]
    if missing:
        raise RuntimeError(
            f"Missing macro textures {missing} under {ship_folder}; discovered Texture2D assets: {found_paths}"
        )

    mi_name = f"MI_{key.title()}_CapitalHull"
    mi_path = f"{ship_folder}/{mi_name}"
    if ASSETS.does_asset_exist(mi_path):
        mi = ASSETS.load_asset(mi_path)
    else:
        mi = TOOLS.create_asset(mi_name, ship_folder, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    if not mi:
        raise RuntimeError(f"Failed to create {mi_path}")

    MEL.set_material_instance_parent(mi, parent)
    authored = ASSETS.get_metadata_tag(mesh, "FleetAuthored") == "1"
    tiling = max(8.0, round(length_m / 6.0, 1))
    MEL.set_material_instance_scalar_parameter_value(mi, "DetailTiling", tiling)
    MEL.set_material_instance_scalar_parameter_value(mi, "DetailNormalStrength", .80 if length_m >= 50 and not authored else .18)
    # Authored hulls store lamps at display brightness. Lift them into bloom range.
    glow = (5. if authored else 1.) if "Emissive" in tex_map else 0.
    MEL.set_material_instance_scalar_parameter_value(mi, "HasEmissive", glow)
    if "Emissive" in tex_map:
        MEL.set_material_instance_texture_parameter_value(mi, "MacroEmissive", tex_map["Emissive"])
    MEL.set_material_instance_scalar_parameter_value(mi, "DetailRoughnessStrength", 0.25)

    MEL.set_material_instance_texture_parameter_value(mi, "MacroBaseColor", tex_map["BaseColor"])
    MEL.set_material_instance_texture_parameter_value(mi, "MacroORM", tex_map["ORM"])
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
    raw = os.getenv("SF_CAPITAL_SHIP", "").strip()
    if not raw and len(sys.argv) > 1:
        raw = sys.argv[1].strip()
    keys = [item.strip() for item in raw.split(",") if item.strip()]
    if raw == "painted":
        keys = [key for key, design in DESIGNS.items()
                if any(path.lower().split(".")[0].endswith("_orm") and "/SourceLOD/" not in path
                       for path in ASSETS.list_assets(f"/Game/Generated/Ships/{design.faction}_{key.title()}", recursive=True))]
    if not keys:
        raise RuntimeError("Set SF_CAPITAL_SHIP=<ship_key>[,<ship_key>...]")
    for key in keys:
        apply_to_ship(key)
    if raw == "painted":
        ue.log(f"Applied shared hull shader to {len(keys)} painted ships")
    else:
        ue.log(f"Applied capital detail shader to {len(keys)} capital ships")


if __name__ == "__main__":
    main()
