"""Run in the SpaceFighter editor after building the fleet. Writes only /Game/Generated."""

import json
import os
from pathlib import Path
import re
import sys
import time

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)


def import_mesh(path, directory):
    task = ue.AssetImportTask()
    for field, value in {
        "filename": str(path), "destination_path": directory, "automated": True,
        "replace_existing": True, "save": True,
    }.items():
        task.set_editor_property(field, value)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    meshes = [a for a in task.get_objects() if isinstance(a, ue.StaticMesh)]
    if len(meshes) != 1:
        raise RuntimeError(f"{path.name} yielded {len(meshes)} meshes. Check Interchange collision naming.")
    return meshes[0]


def bind_lod(mesh, distant):
    # Reuse the primary materials even if the second import made separate assets.
    for i, slot in enumerate(distant.get_editor_property("static_materials")):
        index = mesh.get_material_index(slot.get_editor_property("material_slot_name"))
        if index >= 0:
            distant.set_material(i, mesh.get_material(index))
    if MESHES.set_lod_from_static_mesh(mesh, 1, distant, 0, True) != 1:
        raise RuntimeError(f"Could not set LOD1 on {mesh.get_name()}")
    if MESHES.get_lod_count(mesh) < 2:
        raise RuntimeError(f"Missing LOD on {mesh.get_name()}")


def bind_sockets(mesh, specs):
    previous = ASSETS.get_metadata_tag(mesh, "FleetSockets") or ""
    for name in previous.split(","):
        if name and (old := mesh.find_socket(name)):
            mesh.remove_socket(old)
    for spec in specs:
        name = spec["name"]
        socket = mesh.find_socket(name)
        if socket is None:
            socket = ue.StaticMeshSocket(outer=mesh)
            socket.set_editor_property("socket_name", name)
            mesh.add_socket(socket)
        socket.set_editor_property("relative_location", ue.Vector(*spec["position_cm"]))
        socket.set_editor_property("relative_rotation", ue.Rotator(yaw=spec["yaw_degrees"]))
        socket.set_editor_property("relative_scale", ue.Vector(1, 1, 1))
        if not mesh.find_socket(name):
            raise RuntimeError(f"Failed to create {mesh.get_name()}/{name}")
    ASSETS.set_metadata_tag(mesh, "FleetSockets", ",".join(s["name"] for s in specs))


def _clear_stale_subfolders(folder: str, name: str):
    """Remove cached Interchange Materials/Textures/SourceLOD so updated GLBs never bind stale UVs."""
    for sub in (f"{folder}/{name}/Textures", f"{folder}/{name}/Materials", f"{folder}/SourceLOD"):
        if ASSETS.does_directory_exist(sub):
            ASSETS.delete_directory(sub)
        # Interchange can leave a deleted package on disk and then skip saving its replacement.
        disk = ROOT / "unreal/SpaceFighter/Content" / sub.removeprefix("/Game/")
        for stale in disk.glob("*.uasset") if disk.is_dir() else ():
            stale.unlink()


def _save_textures(folder: str, name: str, started: float, authored: bool):
    """Save every imported texture. Reject one that is missing or left over from an earlier layout."""
    ASSETS.save_directory(folder, only_if_is_dirty=False, recursive=True)
    disk = ROOT / "unreal/SpaceFighter/Content" / folder.removeprefix("/Game/")
    for path in disk.rglob("Textures/*.uasset"):
        if path.stat().st_mtime < started - 1:
            raise RuntimeError(f"Stale texture after import: {path}")
    if authored:
        # The editor can keep deleted textures of a mesh on its open map in memory and never write the new ones.
        found = {path.stem.rsplit("_", 1)[-1] for path in (disk / name / "Textures").glob("*.uasset")}
        if missing := {"BaseColor", "ORM", "Normal", "Emissive"} - found:
            raise RuntimeError(f"{name} saved without {sorted(missing)}. Import it again")


def import_ship(record):
    info = json.loads(record.read_text(encoding="utf-8"))
    name = info["asset"]
    if not re.fullmatch(r"SM_[A-Za-z0-9]+_[A-Za-z0-9]+", name):
        raise ValueError(f"Invalid asset name in {record}")
    folder = "/Game/Generated/Ships/" + name[3:]
    main = record.parent / "ue" / (name + ".glb")
    lod = record.parent / (name + "_LOD1.glb")
    if not main.is_file() or not lod.is_file():
        raise FileNotFoundError(f"Rebuild {record.parent.name} before importing")
    if os.getenv("SF_CLEAN_IMPORT", "0") == "1":
        _clear_stale_subfolders(folder, name)
    started = time.time()
    mesh = import_mesh(main, folder)
    box = mesh.get_bounding_box()
    sizes = box.max - box.min
    for axis, expected in zip((sizes.x, sizes.y, sizes.z), info["size_cm"]):
        if abs(axis - expected) > max(.5, expected * .001):
            raise RuntimeError(f"{name} imported at {sizes} cm. Expected {info['size_cm']}")
    if MESHES.get_convex_collision_count(mesh) < len(info["collision_cm"]):
        raise RuntimeError(f"{name} lost UCX hulls. Enable collision by mesh name in Interchange.")
    distant = import_mesh(lod, folder + "/SourceLOD")
    for item in (mesh, distant):
        # Interchange turns Nanite on, which hides the authored LODs and the hull shader.
        nanite = item.get_editor_property("nanite_settings")
        nanite.set_editor_property("enabled", False)
        MESHES.set_nanite_settings(item, nanite, apply_changes=True)
    bind_lod(mesh, distant)
    bind_sockets(mesh, info["sockets"])
    ASSETS.set_metadata_tag(mesh, "FleetRole", info["role"])
    ASSETS.set_metadata_tag(mesh, "FleetFaction", info["faction"])
    ASSETS.set_metadata_tag(mesh, "FleetName", info["name"])
    ASSETS.set_metadata_tag(mesh, "FleetAuthored", "1" if info.get("authored") else "")
    if not ASSETS.save_loaded_asset(mesh, only_if_is_dirty=False):
        raise RuntimeError(f"Failed to save {name}")
    # Preserve the individual PBR maps while adding the same damage and warp state as portable hulls.
    # A reimport keeps empty slots from the previous mesh, so count only the filled ones.
    filled = [slot for slot in mesh.get_editor_property("static_materials") if slot.material_interface]
    if (len(filled) == 1
            and ASSETS.does_asset_exist("/Game/Materials/M_CapitalHull_Master")
            and ASSETS.does_directory_exist(f"{folder}/{name}/Textures")
            and any(path.lower().split(".")[0].endswith("_orm")
                    for path in ASSETS.list_assets(f"{folder}/{name}/Textures", recursive=True))):
        sys.path.insert(0, str(ROOT / "unreal"))
        try:
            from apply_capital_detail import apply_to_ship
            apply_to_ship(record.parent.name)
        finally:
            sys.path.pop(0)
    elif info.get("authored"):
        raise RuntimeError(f"{name} did not get the shared hull shader. Run unreal/build_materials.py first")
    if info.get("authored"):
        # Small charts lose stencils and lamps in streamed mips, so these maps stay resident.
        for path in ASSETS.list_assets(f"{folder}/{name}/Textures", recursive=True):
            texture = ASSETS.load_asset(path)
            if isinstance(texture, ue.Texture2D):
                texture.set_editor_property("never_stream", True)
    _save_textures(folder, name, started, bool(info.get("authored")))
    ue.log(f"Fleet imported {mesh.get_path_name()} with {len(info['sockets'])} sockets")


def main():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
    if project != (ROOT / "unreal/SpaceFighter").resolve():
        raise RuntimeError("Open the SpaceFighter project in this checkout first")
    if ASSETS is None or MESHES is None:
        raise RuntimeError("Start the full editor using tools/import_unreal.py or the Python menu")
    custom_source = os.getenv("SF_IMPORT_SOURCE")
    if custom_source:
        source_dir = Path(custom_source).resolve()
    else:
        use_published = "--published" in sys.argv or os.getenv("SF_IMPORT_PUBLISHED") == "1"
        source = "published" if use_published else "ships"
        source_dir = ROOT / "build" / source
    records = sorted(source_dir.glob("*/ship.json"))
    ship_filter = os.getenv("SF_IMPORT_SHIP")
    if ship_filter:
        wanted = {item.strip() for item in ship_filter.split(",") if item.strip()}
        records = [r for r in records if r.parent.name in wanted]
    if not records:
        raise FileNotFoundError(f"Build the fleet first. No matching ships under {source_dir}")
    for record in records:
        import_ship(record)
    ue.log(f"Fleet import complete for {len(records)} ships")


if __name__ == "__main__":
    main()
