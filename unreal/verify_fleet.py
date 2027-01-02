"""Verify all imported ships and the FleetReview showroom inside UE 5.9."""

import json
import os
from pathlib import Path

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LEVELS = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
MAP = "/Game/Generated/FleetReview"


def slot_names(mesh):
    return {
        str(s.get_editor_property("material_slot_name"))
        for s in mesh.get_editor_property("static_materials")
    }


def check_ship(record):
    info = json.loads(record.read_text(encoding="utf-8"))
    name = info["asset"]
    path = f"/Game/Generated/Ships/{name[3:]}/{name}/StaticMeshes/{name}"
    mesh = ASSETS.load_asset(path)
    if not isinstance(mesh, ue.StaticMesh):
        raise RuntimeError(f"Missing imported mesh: {path}")

    box = mesh.get_bounding_box()
    size = box.max - box.min
    centre = (box.max + box.min) * 0.5
    for label, axis, expected, c in zip("XYZ", (size.x, size.y, size.z), info["size_cm"], (centre.x, centre.y, centre.z)):
        if abs(axis - expected) > max(2.0, expected * 0.01):
            raise RuntimeError(f"{name} bounds mismatch: got {size}, expected {info['size_cm']}")
        # Authored hulls put their origin on the flight axis, so a tall deck may shift the box in Z.
        if abs(c) > max(2.0, expected * 0.01) and not (label == "Z" and info.get("authored")):
            raise RuntimeError(f"{name} not centered on origin: centre={centre}")

    if MESHES.get_lod_count(mesh) < 2:
        raise RuntimeError(f"{name} has fewer than 2 LODs")

    lod_src_path = f"/Game/Generated/Ships/{name[3:]}/SourceLOD/{name}_LOD1/StaticMeshes/{name}_LOD1"
    lod_src = ASSETS.load_asset(lod_src_path)
    if isinstance(lod_src, ue.StaticMesh):
        lod0_slots = slot_names(mesh)
        lod1_slots = slot_names(lod_src)
        missing_slots = lod1_slots - lod0_slots
        if missing_slots:
            raise RuntimeError(f"{name} LOD1 has material slots missing from LOD0: {sorted(missing_slots)}")

    hulls = MESHES.get_convex_collision_count(mesh)
    if hulls < len(info["collision_cm"]):
        raise RuntimeError(f"{name} has {hulls} UCX hulls, expected >= {len(info['collision_cm'])}")

    for spec in info["sockets"]:
        sname = spec["name"]
        sock = mesh.find_socket(sname)
        if sock is None:
            raise RuntimeError(f"{name} missing socket {sname}")
        loc = sock.get_editor_property("relative_location")
        rot = sock.get_editor_property("relative_rotation")
        for got, exp in zip((loc.x, loc.y, loc.z), spec["position_cm"]):
            if abs(got - exp) > 1.0:
                raise RuntimeError(f"{name}/{sname} location mismatch: {loc} vs {spec['position_cm']}")
        diff_yaw = (rot.yaw - spec["yaw_degrees"] + 180.0) % 360.0 - 180.0
        if abs(diff_yaw) > 0.5:
            raise RuntimeError(f"{name}/{sname} yaw mismatch: {rot.yaw} vs {spec['yaw_degrees']}")

    return name, info["faction"], info["name"]


def main():
    source_dir = Path(os.getenv("SF_IMPORT_SOURCE") or (ROOT / "build/published")).resolve()
    records = sorted(source_dir.glob("*/ship.json"))
    if not records:
        raise FileNotFoundError(f"No ship.json files under {source_dir}")

    expected_labels = {}
    for record in records:
        asset, faction, label = check_ship(record)
        expected_labels[f"{faction} {label}"] = asset

    if not LEVELS.load_level(MAP):
        raise RuntimeError(f"Unable to open {MAP}")

    placed = {}
    lights = set()
    player_starts = 0
    for actor in ACTORS.get_all_level_actors():
        lbl = actor.get_actor_label()
        if isinstance(actor, ue.StaticMeshActor):
            comp = actor.static_mesh_component
            mesh = comp.static_mesh if comp else None
            if mesh:
                placed[lbl] = (mesh.get_name(), actor.get_actor_transform())
        elif isinstance(actor, ue.DirectionalLight):
            lights.add(lbl)
        elif isinstance(actor, ue.PlayerStart):
            player_starts += 1

    missing_actors = sorted(set(expected_labels) - set(placed))
    if missing_actors:
        raise RuntimeError(f"FleetReview missing ship actors: {missing_actors}")
    for lbl, asset in expected_labels.items():
        if placed[lbl][0] != asset:
            raise RuntimeError(f"FleetReview actor {lbl} references {placed[lbl][0]}, expected {asset}")
    if not {"Key", "Rim", "Keel fill"}.issubset(lights):
        raise RuntimeError(f"FleetReview missing expected lights: found {sorted(lights)}")
    if player_starts < 1:
        raise RuntimeError("FleetReview missing PlayerStart")

    ue.log(f"Fleet verification passed for {len(records)} ships")


if __name__ == "__main__":
    main()
