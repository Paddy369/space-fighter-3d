"""Build, texture and publish a hand-authored Terran hull from its design module.

    blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- \
        --ship twinboom [--preview DIR] [--size 4096] [--publish]

--preview renders flat material colours without baking, for shape review.
"""

import argparse
import importlib
import json
from math import radians, sqrt
from pathlib import Path
import sys
import time

import bpy
import bmesh
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "blender")]

from fleet.catalog import DESIGNS
import hardsurface
import hull_paint

AUTHORED = {key: f"{key}_design" for key in (
    "twinboom", "kestrel", "hornet", "dart", "petrel", "corsair", "anvil", "bulwark", "atlas", "halberd", "lancer", "bastion", "haven", "outpost", "fortress",
    "vesper", "mite", "nymph", "wasp", "scarab", "talon", "sickle", "manta", "nautilus", "calyx", "citadel", "chrysalis", "starbase",
    "thorn", "thistle", "foxglove", "briar", "samara", "willow", "yew", "hemlock", "lotus", "banyan",
    "flint", "beryl", "jasper", "garnet", "galena", "obsidian", "basalt", "onyx", "geode", "monolith")}
PAD = 3


def log(text, start=[time.time()]):
    print(f"[{time.time() - start[0]:6.1f}s] {text}", flush=True)


def island_sizes(parts, owner):
    """Bounds of every visible island over both detail levels, in texture metres."""
    boxes = {}
    for i, part in enumerate(parts):
        i = owner[i]
        for shape in filter(None, part.lods):
            for uv, island in zip(shape.uvs, shape.island):
                if island == hardsurface.HIDDEN:
                    continue
                lo_hi = boxes.setdefault((i, island), [1e9, 1e9, -1e9, -1e9])
                for u, v in uv:
                    lo_hi[0], lo_hi[1] = min(lo_hi[0], u), min(lo_hi[1], v)
                    lo_hi[2], lo_hi[3] = max(lo_hi[2], u), max(lo_hi[3], v)
    return boxes


def nest(parts, owner, boxes, sizes, group, size):
    """Lay pairs of wedge-shaped charts head to tail in one box, for parts whose kit asks with style["nest"].

    A lone triangle fills half its box. Returns {inner key: (outer key, u, v)}, where the
    offset is in texture metres, and turns the inner chart by 180 degrees.
    """
    shared = {o for i, o in enumerate(owner) if i != o}
    keys = [k for k in boxes if parts[k[0]].style.get("nest") and k[0] not in shared]
    gap = 2.4 * PAD * sqrt(sum(w * h for w, h in sizes.values()) / .85) / size
    hulls = {}
    for k in keys:
        part, b = parts[k[0]], boxes[k]
        uv = {(u - b[0], v - b[1]) for s in filter(None, part.lods) for f, island in zip(s.uvs, s.island) if island == k[1] for u, v in f}
        hulls[k] = np.array(convex(sorted(uv))) * part.density

    def normals(q):
        e = np.roll(q, -1, 0) - q
        e = e[np.hypot(*e.T) > 1e-7]
        return np.stack((e[:, 1], -e[:, 0]), 1) / np.hypot(*e.T)[:, None]
    left, found = sorted(keys, key=lambda k: -sizes[k][0] * sizes[k][1]), {}
    while left:
        a = left.pop(0)
        best, A, na = None, hulls[a], normals(hulls[a])
        for b in left[:60]:
            if group[b] != group[a]:
                continue
            B = np.array(sizes[b]) - hulls[b]
            n = np.concatenate((na, -normals(B)))
            reach = (A @ n.T).max(0) - (B @ n.T).min(0) + gap
            for axis in (0, 1):
                ok = n[:, axis] > 1e-4
                shift = max(0., (reach[ok] / n[ok, axis]).min())
                box = [max(sizes[a][0], sizes[b][0]), max(sizes[a][1], sizes[b][1])]
                box[axis] = max(sizes[a][axis], shift + sizes[b][axis])
                saved = sizes[a][0] * sizes[a][1] + sizes[b][0] * sizes[b][1] - box[0] * box[1]
                if best is None or saved > best[0]:
                    best = saved, b, axis, shift, tuple(box)
        if best and best[0] > .05 * sizes[a][0] * sizes[a][1]:
            _, b, axis, shift, box = best
            left.remove(b)
            sizes[a] = box
            del sizes[b]
            found[b] = a, *((shift, 0.) if axis == 0 else (0., shift))
            lo_hi = boxes[b]
            for s in {id(s): s for s in parts[b[0]].lods if s}.values():
                s.uvs = [[(lo_hi[0] + lo_hi[2] - u, lo_hi[1] + lo_hi[3] - v) for u, v in f] if island == b[1] else f for f, island in zip(s.uvs, s.island)]
    return found


def convex(points):
    """Counter-clockwise hull of sorted 2D points."""
    def half(points):
        out = []
        for p in points:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(points) + half(points[::-1])


def layout(parts, size):
    owner = hardsurface.share(parts)
    boxes = island_sizes(parts, owner)
    sizes = {k: ((b[2] - b[0]) * parts[k[0]].density, (b[3] - b[1]) * parts[k[0]].density) for k, b in boxes.items()}
    sizes["hidden"] = (.02, .02)
    group = {k: hull_paint.atlas_group(parts[k[0]].mat) for k in boxes}
    nested = nest(parts, owner, boxes, sizes, group, size)
    scale, spots = hardsurface.pack(sizes, size, PAD, group)
    for k, (outer, u, v) in nested.items():
        x, y, turned = spots[outer]
        spots[k] = (x + (v if turned else u) * scale, y + (u if turned else v) * scale, turned)
    log(f"Atlas: {len(sizes)} islands at {scale:.0f} px/m")
    log(f"{sum(i != o for i, o in enumerate(owner))} repeated parts reuse texels")
    return scale, spots, boxes, owner


def make_mesh(name, parts, lod, atlas, size, only=None):
    """Join parts into one mesh. `only` keeps chosen (index, mirrored) instances for baking."""
    scale, spots, boxes, owner = atlas
    verts, faces, uvs, smooth, ids = [], [], [], [], []
    hx, hy, _ = spots["hidden"]
    swatch = ((hx, hy), (hx + 2, hy), (hx + 2, hy + 2), (hx, hy + 2))

    def emit(i, part, flip):
        shape = part.lods[lod]
        if shape is None:
            return
        base = len(verts)
        sign = -1. if flip else 1.
        verts.extend((p[0], p[1] * sign, p[2]) for p in shape.verts)
        for f, uv, island, sm in zip(shape.faces, shape.uvs, shape.island, shape.smooth):
            if island == hardsurface.HIDDEN:
                # A small non-degenerate fan keeps tangents finite on buried faces.
                mapped = [swatch[min(3, j)] if len(f) <= 4 else
                          (hx + 1 + np.cos(j * 6.283 / len(f)), hy + 1 + np.sin(j * 6.283 / len(f))) for j in range(len(f))]
            else:
                x, y, turned = spots[(owner[i], island)]
                b = boxes[(owner[i], island)]
                k = scale * part.density
                mapped = [(x + (v - b[1]) * k, y + (u - b[0]) * k) if turned else (x + (u - b[0]) * k, y + (v - b[1]) * k)
                          for u, v in uv]
            idx = [base + j for j in f]
            if flip:
                idx, mapped = idx[::-1], mapped[::-1]
            faces.append(idx)
            uvs.extend((a / size, c / size) for a, c in mapped)
            smooth.append(sm)
            ids.append(i)

    for i, part in enumerate(parts):
        for flip in (False,) if part.unique or part.style.get("solo") else (False, True):
            if only is None or only(i, flip):
                emit(i, part, flip)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.array(uvs, dtype=np.float32).ravel())
    mesh.polygons.foreach_set("use_smooth", np.array(smooth, dtype=bool))
    attr = mesh.attributes.new("part", "FLOAT", "FACE")
    attr.data.foreach_set("value", np.array(ids, dtype=np.float32) + 1.)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if only is None:
        weld_centreline(mesh)
    sharpen(mesh)
    return obj


def weld_centreline(mesh):
    """Close shells cut on Y=0 by joining each part to its own mirror image."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    edge = {e for e in bm.edges if len(e.link_faces) == 1}
    seam = {v for e in edge for v in e.verts if abs(v.co.y) < 1e-5}
    layer = bm.faces.layers.float["part"]
    groups = {}
    for v in seam:
        key = int(next(iter(v.link_faces))[layer])
        groups.setdefault(key, []).append(v)
    for verts in groups.values():
        bmesh.ops.remove_doubles(bm, verts=verts, dist=1e-5)
    bm.to_mesh(mesh)
    bm.free()


def sharpen(mesh, angle=38.):
    """Crease by angle. Flat faces join smooth neighbours only where the surface is continuous."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for f in bm.faces:
        for e in f.edges:
            if not f.smooth:
                e.smooth = False
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0.) > radians(angle):
            e.smooth = False
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def triangulate(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    # Pointed tips leave slivers below a tenth of a square millimetre: fold them along their shortest edge.
    for _ in range(4):
        thin = {min(f.edges, key=lambda e: e.calc_length()) for f in bm.faces if f.calc_area() < 1.2e-7}
        thin = [e for e in thin if e.calc_length() < .004]
        if not thin:
            break
        bmesh.ops.collapse(bm, edges=thin, uvs=True)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def harden_folds(mesh):
    """Give hard edges to triangles whose smoothed corner normals point against their own face, as at folded tips."""
    for _ in range(6):
        n = len(mesh.polygons)
        face, corner = np.empty(n * 3, np.float32), np.empty(len(mesh.loops) * 3, np.float32)
        mesh.polygons.foreach_get("normal", face)
        mesh.corner_normals.foreach_get("vector", corner)
        facing = (corner.reshape(n, 3, 3) * face.reshape(n, 1, 3)).sum(2)
        bad = np.where((facing < .05).any(1))[0]
        if not len(bad):
            return
        for i in bad:
            for k in mesh.polygons[i].loop_indices:
                mesh.edges[mesh.loops[k].edge_index].use_edge_sharp = True
        mesh.update()


def collection(name):
    got = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(got)
    return got


def use_gpu(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return
    scene.cycles.device = "CPU"


def preview_materials(obj, parts):
    """One flat material per finish, for shape review only."""
    names = sorted({p.mat for p in parts})
    for name in names:
        fin = hull_paint.FINISHES[name]
        mat = bpy.data.materials.new("Flat_" + name)
        mat.use_nodes = True
        s = mat.node_tree.nodes["Principled BSDF"]
        s.inputs["Base Color"].default_value = (*fin.rgb, 1)
        s.inputs["Metallic"].default_value = fin.metal
        s.inputs["Roughness"].default_value = fin.rough
        if fin.glow:
            s.inputs["Emission Color"].default_value = (*fin.rgb, 1)
            s.inputs["Emission Strength"].default_value = fin.glow
        obj.data.materials.append(mat)
    ids = np.empty(len(obj.data.polygons), dtype=np.float32)
    obj.data.attributes["part"].data.foreach_get("value", ids)
    slot = np.array([names.index(p.mat) for p in parts])
    obj.data.polygons.foreach_set("material_index", slot[ids.astype(int) - 1].astype(np.int32))
    obj.data.update()


SHOTS = {  # camera position, target, lens
    "quarter": ((23, -21, 17), (0, 0, -.5), 50), "rear": ((-22, 15, 10), (-2, 0, -.5), 50),
    "top": ((0, 0, 44), (0, 0, 0), 50), "belly": ((14, -16, -19), (0, 0, 0), 50),
    "bridge": ((7.5, -6.5, 5.2), (-1., -.3, .2), 42), "boom": ((15.5, 1.0, 4.2), (8.5, 6.2, -.3), 42),
    "drives": ((-17.5, 11.8, 2.8), (-9.5, 7.2, -.3), 42), "root": ((-3.0, 11.8, 5.2), (-4.6, 4.8, 0), 38),
    "side": ((1, -42, 1.5), (0, 0, -.3), 50), "nose": ((7.2, -3.4, 1.4), (1.2, 0, .1), 45),
    "hero": ((20, -27, 15), (.5, 0, -.6), 40),
}


def frame_shots(design, length):
    """Scale the whole-ship views to this hull and add the design's own close-ups."""
    k = length / 24.
    for name in ("quarter", "rear", "top", "belly", "side", "hero"):
        where, aim, lens = SHOTS[name]
        SHOTS[name] = (tuple(a * k for a in where), tuple(a * k for a in aim), lens)
    SHOTS.update(getattr(design, "SHOTS", {}))


def frame_ship(cam):
    """Fit an orthographic camera around the near hull."""
    turn = Vector((-.42, .62, -1.)).to_track_quat("-Z", "Y")
    points = np.array([turn.inverted() @ v.co for o in bpy.data.collections["LOD0"].objects if o.type == "MESH" for v in o.data.vertices])
    low, high = points.min(0), points.max(0)
    size, middle = high - low, (high + low) / 2
    render = bpy.context.scene.render
    cam.data.ortho_scale = 1.06 * max(size[0], size[1] * render.resolution_x / render.resolution_y)
    cam.rotation_euler = turn.to_euler()
    cam.location = turn @ Vector((middle[0], middle[1], high[2] + 20))
    cam.data.clip_end = size[2] + 100


def render_shots(out, names, res=(1600, 1000), samples=64):
    """Space lighting: one hard sun, a cool rim and a faint banded sky for reflections."""
    scene = bpy.context.scene
    use_gpu(scene)
    world = bpy.data.worlds.new("Review")
    scene.world = world
    world.use_nodes = True
    t = world.node_tree
    bg = t.nodes["Background"]
    co, sep, ramp = (t.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
    t.links.new(co.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], bg.inputs[0])
    stops = ((.0, (.05, .07, .11)), (.42, (.03, .04, .07)), (.52, (.30, .36, .46)), (.62, (.06, .08, .13)), (1., (.16, .18, .22)))
    for i, (pos, rgb) in enumerate(stops):
        e = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(pos)
        e.position, e.color = pos, (*rgb, 1)
    bg.inputs[1].default_value = .9
    # Reflections see the sky band while the camera sees plain dark space.
    void, mix, path = (t.nodes.new(n) for n in ("ShaderNodeBackground", "ShaderNodeMixShader", "ShaderNodeLightPath"))
    void.inputs[0].default_value = (.004, .006, .011, 1)
    t.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    t.links.new(bg.outputs[0], mix.inputs[1])
    t.links.new(void.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], t.nodes["World Output"].inputs[0])
    group = collection("Review")
    for name, where, energy, rgb in (("Sun", (.55, -.75, 1.), 5.2, (1, .95, .88)), ("Rim", (-1., .9, .35), 2.4, (.5, .7, 1.)),
                                     ("Under", (.3, -.3, -1), .7, (.55, .7, 1.))):
        d = bpy.data.lights.new(name, "SUN")
        d.energy, d.color, d.angle = energy, rgb, radians(1.2)
        o = bpy.data.objects.new(name, d)
        o.rotation_euler = (-Vector(where)).to_track_quat("-Z", "Y").to_euler()
        group.objects.link(o)
    cam = bpy.data.objects.new("ReviewCam", bpy.data.cameras.new("ReviewCam"))
    group.objects.link(cam)
    scene.camera = cam
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        cam.data.type = "ORTHO" if name == "sheet" else "PERSP"
        if name == "sheet":  # Whole ship from one fixed angle, for tools/fleet_sheet.py.
            frame_ship(cam)
            scene.render.filepath = str(out / f"{name}.png")
            bpy.ops.render.render(write_still=True)
            log(f"Rendered {name}")
            continue
        pos, aim, lens = SHOTS[name]
        cam.location = pos
        cam.data.lens = lens
        cam.data.clip_end = 500
        cam.rotation_euler = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        if name == "top":
            cam.rotation_euler = (0, 0, 0)
        scene.render.filepath = str(out / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        log(f"Rendered {name}")
    bpy.data.collections.remove(group)


def bake(obj, tree_fn, size, samples, normal=False):
    """Bake one emission (or tangent normal) pass and return float RGB, bottom row first."""
    scene = bpy.context.scene
    image = bpy.data.images.new("Bake", size, size, alpha=True, float_buffer=True, is_data=True)
    image.generated_color = (0, 0, 0, 0)
    mat = bpy.data.materials.new("Bake")
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    if normal:
        shader = t.nodes.new("ShaderNodeBsdfDiffuse")
        tree_fn(t, shader.inputs["Normal"])
        t.links.new(shader.outputs[0], out.inputs[0])
    else:
        shader = t.nodes.new("ShaderNodeEmission")
        tree_fn(t, shader.inputs["Color"])
        t.links.new(shader.outputs[0], out.inputs[0])
    target = t.nodes.new("ShaderNodeTexImage")
    target.image = image
    t.nodes.active = target
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type="NORMAL" if normal else "EMIT", margin=0, use_clear=True)
    data = np.empty(size * size * 4, dtype=np.float32)
    image.pixels.foreach_get(data)
    bpy.data.images.remove(image)
    bpy.data.materials.remove(mat)
    return data.reshape(size, size, 4)


def bake_all(obj, size):
    use_gpu(bpy.context.scene)

    def position(t, sink):
        t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], sink)

    def facing(t, sink):
        t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"], sink)

    def part(t, sink):
        n = t.nodes.new("ShaderNodeAttribute")
        n.attribute_name = "part"
        t.links.new(n.outputs["Fac"], sink)

    def occlusion(distance, inside=False):
        def build(t, sink):
            n = t.nodes.new("ShaderNodeAmbientOcclusion")
            n.samples = 8
            n.inside = inside
            n.inputs["Distance"].default_value = distance
            t.links.new(n.outputs["AO"], sink)
        return build

    def rounded(t, sink):
        n = t.nodes.new("ShaderNodeBevel")
        n.samples = 8
        n.inputs["Radius"].default_value = .012
        t.links.new(n.outputs["Normal"], sink)
    maps = {}
    for name, fn, samples, normal in (("pos", position, 1, False), ("nrm", facing, 1, False), ("part", part, 1, False),
                                      ("ao", occlusion(1.1), 48, False), ("crevice", occlusion(.14), 32, False),
                                      ("bevel", rounded, 48, True)):
        maps[name] = bake(obj, fn, size, samples, normal)[..., :3]
        log(f"Baked {name}")
    return maps


def image(name, arr, folder, srgb):
    """Write an 8-bit PNG and reload it packed. arr holds display values, bottom row first."""
    h, w = arr.shape[:2]
    raw = bpy.data.images.new(name + "_raw", w, h, alpha=False, is_data=True)
    full = np.ones((h, w, 4), dtype=np.float32)
    full[..., :3] = arr
    raw.pixels.foreach_set(full.ravel())
    path = folder / f"{name}.png"
    raw.filepath_raw = str(path)
    raw.file_format = "PNG"
    raw.save()
    bpy.data.images.remove(raw)
    img = bpy.data.images.load(str(path))
    img.name = name
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    img.pack()
    return img


def pbr_material(key, maps, folder):
    """Standard glTF metal/rough material with explicit UVs and packed occlusion."""
    name = f"M_{key.title()}_PBR"
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    shader = t.nodes["Principled BSDF"]
    uv = t.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"

    def tex(label, srgb):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = image(f"{name}_{label}", maps[label], folder, srgb)
        t.links.new(uv.outputs[0], n.inputs[0])
        return n
    t.links.new(tex("BaseColor", True).outputs[0], shader.inputs["Base Color"])
    orm = tex("ORM", False)
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(orm.outputs[0], sep.inputs[0])
    t.links.new(sep.outputs["Green"], shader.inputs["Roughness"])
    t.links.new(sep.outputs["Blue"], shader.inputs["Metallic"])
    nm = t.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    t.links.new(tex("Normal", False).outputs[0], nm.inputs["Color"])
    t.links.new(nm.outputs[0], shader.inputs["Normal"])
    t.links.new(tex("Emissive", True).outputs[0], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 1.
    group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    extra = t.nodes.new("ShaderNodeGroup")
    extra.node_tree = group
    t.links.new(sep.outputs["Red"], extra.inputs["Occlusion"])
    return mat


def collision(group, asset, boxes):
    for i, (lo, hi, cut) in enumerate(boxes):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.)
        for v in bm.verts:
            v.co = [lo[a] + (hi[a] - lo[a]) * (v.co[a] + .5) for a in range(3)]
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=cut, segments=1, affect="EDGES", profile=.5)
        hull = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(f"UCX_{asset}_{i:02}")
        bm.to_mesh(mesh)
        bm.free()
        group.objects.link(bpy.data.objects.new(mesh.name, mesh))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship", choices=AUTHORED, required=True)
    parser.add_argument("--size", type=int, default=4096)
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--shots", default="quarter,rear,top,belly,side,hero")
    parser.add_argument("--render", type=Path, help="Render the textured model to this folder.")
    parser.add_argument("--look", type=Path, help="Only render the last saved build. Safe to run in parallel.")
    parser.add_argument("--repaint", action="store_true", help="Reuse cached bakes after a paint-only change.")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    key = args.ship
    design = importlib.import_module(AUTHORED[key])
    frame_shots(design, DESIGNS[key].length_m)
    if args.look:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / f"build/ai_ships/{key}/{key}.blend"), load_ui=False)
        render_shots(args.look.resolve(), args.shots.split(","))
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene["ship_key"] = key
    scene["source_glb"] = f"blender/{AUTHORED[key]}.py"
    scene["authored_hull"] = True
    scene["bake_miss_pct"] = 0.
    parts = design.build().parts
    atlas = layout(parts, args.size)
    title = key.title()
    near = collection("LOD0")
    hull = make_mesh(f"L0_Hull_{title}", parts, 0, atlas, args.size)
    near.objects.link(hull)
    log(f"LOD0 {sum(len(p.vertices) - 2 for p in hull.data.polygons):,} triangles, {len(parts)} modelled parts")
    shots = args.shots.split(",")
    if args.preview:
        preview_materials(hull, parts)
        render_shots(args.preview.resolve(), shots)
        return

    work = ROOT / "build" / "ai_ships" / key
    folder = work / "textures"
    folder.mkdir(parents=True, exist_ok=True)
    cache = work / f"bake_{args.size}.npz"
    if args.repaint and cache.is_file():
        maps = dict(np.load(cache))
        log("Reused cached bakes")
    else:
        owner = atlas[3]
        target = make_mesh("BakeTarget", parts, 0, atlas, args.size, lambda i, flip: owner[i] == i and not flip)
        # Every other instance only casts occlusion, so shared texels see the finished ship.
        mirror = make_mesh("BakeRest", parts, 0, atlas, args.size, lambda i, flip: owner[i] != i or flip)
        for obj in (target, mirror):
            scene.collection.objects.link(obj)
        near.hide_render = True
        maps = bake_all(target, args.size)
        for obj in (target, mirror):
            bpy.data.objects.remove(obj, do_unlink=True)
        near.hide_render = False
        np.savez(cache, **maps)
    textures = hull_paint.paint(parts, maps, atlas, design.LIVERY, log)
    mat = pbr_material(key, textures, folder)
    far = collection("LOD1")
    distant = make_mesh(f"L1_Hull_{title}", parts, 1, atlas, args.size)
    far.objects.link(distant)
    for obj in (hull, distant):
        triangulate(obj)
        harden_folds(obj.data)
        obj.data.attributes.remove(obj.data.attributes["part"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    far.hide_render = True
    sockets = collection("Sockets")
    for name, where, yaw in design.SOCKETS:
        o = bpy.data.objects.new(name, None)
        o.location, o.rotation_euler.z = where, radians(yaw)
        o.empty_display_type = "ARROWS"
        sockets.objects.link(o)
    asset = f"SM_{DESIGNS[key].faction}_{title}"
    hulls = collection("Collision")
    collision(hulls, asset, design.COLLISION)
    sockets.hide_render = hulls.hide_render = True
    bpy.context.view_layer.update()
    for path in (work / f"{key}.blend",) + ((ROOT / "art/ships" / f"{key}.blend",) if args.publish else ()):
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
        log(f"Saved {path}")
    if args.publish:
        import shipyard
        out = ROOT / "build/published" / key
        shipyard.publish(key, out)
        log(f"Published {json.loads((out / 'ship.json').read_text())['triangles']} triangles")
    if args.render:
        for name in ("LOD1", "Collision", "Sockets"):
            bpy.data.collections[name].hide_render = True
        render_shots(args.render.resolve(), shots)


if __name__ == "__main__":
    main()
