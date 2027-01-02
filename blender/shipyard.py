"""Publish a saved ship scene as game meshes, sockets and collision, in background mode."""

import argparse
import json
from math import degrees
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fleet.catalog import DESIGNS
from fleet.glb import unreal_cm
from fleet.interchange import collision_file


def link(group, name, data):
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    return obj


def export_lod(group, name, output):
    """Batch evaluated copies at the world origin. Do not join artist objects."""
    group.hide_viewport = False
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bpy.ops.object.select_all(action="DESELECT")
    root = bpy.context.scene.collection
    batch = link(root, name, bpy.data.meshes.new(name))
    batch.select_set(True)
    bpy.context.view_layer.objects.active = batch
    copies = []
    for src in group.all_objects:
        if src.type != "MESH":
            continue
        obj = src.evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(obj, preserve_all_data_layers=True, depsgraph=depsgraph)
        if not mesh.uv_layers or not mesh.materials:
            raise ValueError(f"{src.name} needs a UV map and material")
        copy = link(root, "Publish_" + src.name, mesh)
        copy.matrix_world = obj.matrix_world.copy()
        copy.select_set(True)
        copies.append(copy)
    if not copies or "FINISHED" not in bpy.ops.object.join():
        raise ValueError(f"No exportable mesh in {group.name}")
    # Ensure UVMap stays active for render after join so Blender 5.2 glTF never emits texCoord: -1.
    if batch.data.uv_layers:
        batch.data.uv_layers.active_index = 0
        batch.data.uv_layers[0].active_render = True
    bpy.context.view_layer.update()
    batch.data.calc_loop_triangles()
    count = len(batch.data.loop_triangles)
    size = [round(v * 100, 3) for v in batch.dimensions]
    result = bpy.ops.export_scene.gltf(
        filepath=str(output / (name + ".glb")), export_format="GLB",
        use_selection=True, export_yup=True, export_animations=False, export_extras=False,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_lights=False, export_cameras=False)
    if "FINISHED" not in result:
        raise RuntimeError(f"Export failed for {name}")
    bpy.data.objects.remove(batch, do_unlink=True)
    return count, size


def publish(key, output):
    scene = bpy.context.scene
    groups = scene.collection.children
    design = DESIGNS[key]
    name = f"SM_{design.faction}_{key.title()}"
    output.mkdir(parents=True, exist_ok=True)
    for label in ("Collision", "Sockets"):
        groups[label].hide_viewport = False
    bpy.context.view_layer.update()
    mounts, hulls = [], []
    for obj in groups["Sockets"].all_objects:
        forward = obj.matrix_world.to_quaternion() @ Vector((1, 0, 0))
        if obj.type != "EMPTY" or abs(forward.z) > .0001:
            raise ValueError(f"{obj.name} must be a level socket empty")
        yaw = -degrees(obj.matrix_world.to_euler().z)
        mounts.append({"name": obj.name, "position_cm": unreal_cm(obj.matrix_world.translation),
                       "yaw_degrees": round(yaw, 3)})
    for obj in groups["Collision"].all_objects:
        obj.data.calc_loop_triangles()
        points = [tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]
        hulls.append((points, [tuple(t.vertices) for t in obj.data.loop_triangles]))
    if not mounts or not hulls:
        raise ValueError("Both socket and collision collections are required")
    close, size = export_lod(groups["LOD0"], name, output)
    distant, _ = export_lod(groups["LOD1"], name + "_LOD1", output)
    collision_file(output / (name + ".glb"), hulls)
    info = {"asset": name, "name": key.title(), "faction": design.faction, "role": design.role,
            "size_cm": size, "triangles": [close, distant], "sockets": mounts,
            "collision_cm": [[unreal_cm(p) for p in points] for points, _ in hulls]}
    if scene.get("authored_hull"):
        info["authored"] = True
    (output / "ship.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")


def main():
    if not bpy.app.background:
        raise RuntimeError("Run in background mode. This script replaces the open scene.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-blend", type=Path, required=True, help="Saved scene to publish. It is not changed.")
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    path = args.from_blend.resolve()
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    key = bpy.context.scene.get("ship_key")
    if key not in DESIGNS:
        raise ValueError(f"Invalid ship_key in {path}")
    publish(key, args.out.resolve() / "published" / key)
    print(f"Published {path}")


if __name__ == "__main__":
    main()
