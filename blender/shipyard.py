"""Generate editable Blender scenes and publish saved artist edits in background mode."""

import argparse
import json
from math import degrees, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fleet.catalog import DESIGNS, build_pair
from fleet.geometry import bounds
from fleet.glb import unreal_cm
from fleet.interchange import collision_file
from fleet.model import FINISHES


def collection(name, parent):
    child = bpy.data.collections.new(name)
    parent.children.link(child)
    return child


def link(group, name, data):
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    return obj


def material(label):
    name = "M_" + label
    if existing := bpy.data.materials.get(name):
        return existing
    finish = FINISHES[label]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*finish.linear, 1)
    if mat.node_tree is None:
        mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
    shader.location = (-350, 0)
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    for key, value in (("Base Color", mat.diffuse_color), ("Metallic", finish.metal),
                       ("Roughness", finish.rough), ("Emission Color", mat.diffuse_color),
                       ("Emission Strength", finish.glow)):
        shader.inputs[key].default_value = value
    return mat


def mesh_object(group, name, source, finish=None):
    """Keep the original quad strips, with individually useful object origins."""
    mesh = bpy.data.meshes.new(name)
    a, b = bounds(source.vertices)
    centre = (Vector(a) + Vector(b)) * .5 if finish else Vector((0, 0, 0))
    mesh.from_pydata([Vector(p) - centre for p in source.vertices], [], source.faces)
    if mesh.validate(verbose=True):
        raise ValueError(f"{name} needed automatic repair")
    mesh.update()
    obj = link(group, name, mesh)
    obj.location = centre
    if finish:
        mesh.materials.append(material(finish))
        uv = mesh.uv_layers.new(name="UVMap")
        for poly, smooth, corners in zip(mesh.polygons, source.smooth, source.corners()):
            poly.use_smooth = smooth
            for index, (_, _, pair) in zip(poly.loop_indices, corners):
                uv.data[index].uv = pair
    return obj


def studio(scene, span):
    group = collection("Studio", scene.collection)
    world = bpy.data.worlds.new("Hangar")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    world.node_tree.nodes.clear()
    bg = world.node_tree.nodes.new("ShaderNodeBackground")
    output = world.node_tree.nodes.new("ShaderNodeOutputWorld")
    bg.inputs["Color"].default_value = (.085, .12, .195, 1.)
    world.node_tree.links.new(bg.outputs[0], output.inputs[0])

    def aim(obj, where):
        obj.location = Vector(where) * span
        obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()
        obj.hide_set(True)
        return obj

    def light(label, where, rgb, energy, size):
        lamp = bpy.data.lights.new(label, "AREA")
        lamp.shape = "DISK"
        lamp.size = span * size
        lamp.energy = energy * span * span
        lamp.color = rgb
        aim(link(group, label, lamp), where)

    light("Key", (.45, -.66, 1.18), (1., .91, .81), 65., 1.)
    light("Rim", (-1.12, .67, .81), (.41, .67, 1.), 91., .86)
    light("Edge", (.21, .94, .17), (.99, .53, .28), 36., .65)
    light("Bounce", (-.41, -.58, -.74), (.45, .62, 1.), 21., 1.25)
    for name, pos in (("Plan", (0, 0, 2)), ("Chase", (-1.3, -.75, .58)),
                      ("Hero", (1.05, -1.62, 1.31))):
        cam = bpy.data.cameras.new(name)
        cam.type = "ORTHO"
        cam.ortho_scale = span * 1.48
        cam.clip_end = span * 15
        scene.camera = aim(link(group, name, cam), pos)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.type = "SOLID"
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.overlay.show_floor = False
                space.overlay.show_axis_x = space.overlay.show_axis_y = False
                space.clip_end = span * 30
                view = space.region_3d
                view.view_distance = span * 1.32
                view.view_location = (0, 0, 0)
                view.view_rotation = scene.camera.rotation_euler.to_quaternion()
                view.view_perspective = "ORTHO"


def assemble(key, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.
    scene["ship_key"] = key
    near, far = build_pair(key)
    for model in (near, far):
        model.validate()
        group = collection(f"LOD{model.lod}", scene.collection)
        sections = {}
        for label, finish, mesh in model.parts:
            section, name = label.split("/", 1)
            if section not in sections:
                sections[section] = collection(f"L{model.lod}_{section}", group)
            mesh_object(sections[section], f"L{model.lod}_{section}_{name}", mesh, finish)
        group.hide_render = group.hide_viewport = not model.fine

    sockets = collection("Sockets", scene.collection)
    for mount in near.mounts:
        obj = link(sockets, mount.name, None)
        obj.location = mount.position
        obj.rotation_euler.z = radians(mount.yaw)
        obj.empty_display_type = "ARROWS"
        obj.empty_display_size = near.length * .045
        obj.show_name = True
        obj.show_in_front = True
    hulls = collection("Collision", scene.collection)
    for i, shape in enumerate(near.hulls):
        obj = mesh_object(hulls, f"UCX_{near.asset}_{i:02}", shape)
        obj.display_type = "WIRE"
        obj.show_in_front = True
    for group in (sockets, hulls):
        group.hide_render = group.hide_viewport = True

    studio(scene, max(b - a for a, b in zip(*near.extent)))
    bpy.context.view_layer.update()
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    result = bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"Unable to save {path}")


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
        raise RuntimeError("Run in background mode. This script resets the open scene.")
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--ship", action="append", choices=DESIGNS)
    source.add_argument("--from-blend", type=Path, help="Publish a saved artist copy without overwriting it.")
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    dest = args.out.resolve()
    for key in ([None] if args.from_blend else args.ship or DESIGNS):
        if args.from_blend:
            path = args.from_blend.resolve()
        else:
            path = dest / "blender" / f"{key}.blend"
            assemble(key, path)
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        actual = scene.get("ship_key")
        if actual not in DESIGNS or (key and key != actual):
            raise ValueError(f"Invalid ship_key in {path}")
        if args.render:
            (dest / "renders").mkdir(parents=True, exist_ok=True)
            scene.render.filepath = str(dest / "renders" / f"{actual}.png")
            bpy.ops.render.render(write_still=True)
        if args.publish or args.from_blend:
            publish(actual, dest / "published" / actual)
        print(f"Verified {path}")


if __name__ == "__main__":
    main()
