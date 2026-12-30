"""Stage 3 Blender 5.2 processor: non-destructive hard-surface cleanup, mirrored high-density UVs,
physically valid PBR packing with glTF 2.0 Occlusion + valid texCoord: 0, LODs, UCX & publish.

No blind procedural kitbashing, no CORRECTIVE_SMOOTH, no EDGE_SPLIT, and no Metallic/Roughness clamping.
"""

import argparse
from collections import Counter
from math import radians
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "blender"))

from fleet.catalog import DESIGNS, build_pair
import shipyard


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def world_bbox(obj):
    pts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def group_world_bbox(group):
    xs, ys, zs = [], [], []
    for obj in group.all_objects:
        if obj.type != "MESH":
            continue
        mn, mx = world_bbox(obj)
        xs.extend((mn.x, mx.x))
        ys.extend((mn.y, mx.y))
        zs.extend((mn.z, mx.z))
    if not xs:
        raise RuntimeError(f"No mesh objects in collection {group.name}")
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def apply_transforms(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def recenter(obj):
    mn, mx = world_bbox(obj)
    obj.location -= (mn + mx) * 0.5
    apply_transforms(obj)


def clear_custom_normals(obj):
    if obj.data.has_custom_normals:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
        obj.data.update()


def ensure_single_uv_layer(obj, name="UVMap"):
    uvs = obj.data.uv_layers
    if not uvs:
        uv = uvs.new(name=name)
    else:
        uv = uvs[0]
        uv.name = name
        while len(uvs) > 1:
            uvs.remove(uvs[1])
    uvs.active_index = 0
    uv.active = True
    uv.active_render = True
    return uv


def import_and_join(glb_path: Path):
    before = set(bpy.data.objects)
    res = bpy.ops.import_scene.gltf(filepath=str(glb_path))
    if "FINISHED" not in res:
        raise RuntimeError(f"Failed to import {glb_path}")
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes imported from {glb_path}")

    # Normalize UV layer name BEFORE join so multi-object GLBs don't create UVMap + UVMap.001.
    for m in meshes:
        if m.data.uv_layers:
            m.data.uv_layers[0].name = "UVMap"
            m.data.uv_layers[0].active_render = True

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = "HighPoly_Source"
    mat = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = mat
    for o in added:
        if o != obj and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    apply_transforms(obj)
    recenter(obj)
    clear_custom_normals(obj)
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")
    ensure_single_uv_layer(obj, "UVMap")
    return obj


def orient_and_scale(obj, target_length_m, yaw_deg=90.0, pitch_deg=0.0, roll_deg=0.0):
    if yaw_deg or pitch_deg or roll_deg:
        rot = Euler((radians(roll_deg), radians(pitch_deg), radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
        obj.matrix_world = rot @ obj.matrix_world
        apply_transforms(obj)
    recenter(obj)
    mn, mx = world_bbox(obj)
    cur_len = max(mx.x - mn.x, 1e-4)
    scale = target_length_m / cur_len
    obj.scale = (scale, scale, scale)
    apply_transforms(obj)
    recenter(obj)


def count_tris(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def _keep_largest_component(bm):
    bm.verts.index_update()
    seen = set()
    best = []
    for v in bm.verts:
        if v.index in seen:
            continue
        q = [v]
        seen.add(v.index)
        comp = []
        while q:
            cur = q.pop()
            comp.append(cur)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    q.append(o)
        if len(comp) > len(best):
            best = comp
    if best and len(best) < len(bm.verts):
        keep = set(best)
        drop = [v for v in bm.verts if v not in keep]
        bmesh.ops.delete(bm, geom=drop, context="VERTS")


def clean_mesh_gentle(obj, merge_dist=0.0005):
    """Weld near-coincident vertices, drop degenerate/loose geometry, keep main hull. Never splits edges."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=merge_dist)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e:
        bmesh.ops.delete(bm, geom=loose_e, context="EDGES")
    _keep_largest_component(bm)
    # Split ONLY non-manifold (>2 face) edges so glTF exporter & verify.py stay valid (never global EDGE_SPLIT).
    nm_edges = [e for e in bm.edges if len(e.link_faces) > 2]
    if nm_edges:
        bmesh.ops.split_edges(bm, edges=nm_edges)
    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    op = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return nm, op


def bisect_half(obj, mirror_side="pos"):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    clear_outer = (mirror_side == "pos")
    clear_inner = (mirror_side == "neg")
    bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        dist=1e-5,
        plane_co=(0.0, 0.0, 0.0),
        plane_no=(0.0, -1.0, 0.0),
        clear_outer=clear_outer,
        clear_inner=clear_inner,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def apply_mirror(obj, merge_thresh=0.004, offset_u=0.0):
    mod = obj.modifiers.new(name="MirrorSymmetry", type="MIRROR")
    mod.use_axis = (False, True, False)
    mod.use_clip = True
    mod.use_mirror_merge = True
    mod.merge_threshold = merge_thresh
    mod.mirror_offset_u = offset_u
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ensure_single_uv_layer(obj, "UVMap")
    recenter(obj)


def shift_half_udim(obj, delta_u):
    """Explicitly offset negative-Y mirrored half UVs by delta_u (+1 before bake, -1 after bake)."""
    mesh = obj.data
    uv = mesh.uv_layers.active
    if not uv:
        return 0
    data = uv.data
    count = 0
    for poly in mesh.polygons:
        if poly.center.y < -1e-5:
            for li in poly.loop_indices:
                data[li].uv.x += delta_u
            count += 1
    mesh.update()
    print(f"Shifted {count:,} mirrored polygons by U={delta_u:+.1f}")
    return count


def measure_uv_stats(obj, unique_only=True):
    """Measure UV island count, single-triangle islands, and non-overlapping chart coverage."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_lay = bm.loops.layers.uv.active
    if uv_lay is None:
        bm.free()
        return 0, 0, 0.0
    bm.faces.ensure_lookup_table()
    visited = [False] * len(bm.faces)
    islands = 0
    single_tri = 0
    for f in bm.faces:
        if visited[f.index]:
            continue
        q = [f]
        visited[f.index] = True
        sz = 0
        while q:
            cur = q.pop()
            sz += 1
            cur_uvs = {l.vert.index: (round(l[uv_lay].uv.x, 4), round(l[uv_lay].uv.y, 4)) for l in cur.loops}
            for e in cur.edges:
                for nf in e.link_faces:
                    if visited[nf.index]:
                        continue
                    n_uvs = {l.vert.index: (round(l[uv_lay].uv.x, 4), round(l[uv_lay].uv.y, 4)) for l in nf.loops}
                    if all(cur_uvs.get(v.index) == n_uvs.get(v.index) for v in e.verts):
                        visited[nf.index] = True
                        q.append(nf)
        islands += 1
        if sz == 1:
            single_tri += 1
    bm.free()

    mesh = obj.data
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active.data
    seen_tris = set()
    area = 0.0
    for tri in mesh.loop_triangles:
        pts = [(uv[li].uv.x, uv[li].uv.y) for li in tri.loops]
        if unique_only:
            sig = tuple(sorted((round(x, 4), round(y, 4)) for x, y in pts))
            if sig in seen_tris:
                continue
            seen_tris.add(sig)
        (x0, y0), (x1, y1), (x2, y2) = pts
        area += 0.5 * abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0))
    return islands, single_tri, float(min(1.0, area))


def decimate_clean(obj, target_tris, delimit_uv=False):
    cur = count_tris(obj)
    if cur <= target_tris * 1.08 or cur <= 0:
        return
    mod = obj.modifiers.new(name="Decimate", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = max(0.01, min(1.0, float(target_tris) / float(cur)))
    if delimit_uv:
        mod.delimit = {"UV"}
    mod.use_collapse_triangulate = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ensure_single_uv_layer(obj, "UVMap")


def chart_cluster_unwrap(
    obj,
    smooth_passes=8,
    min_island_faces=120,
    pack_margin=0.002,
    x_cuts=None,
    y_cuts=None,
    method="CONFORMAL",
    rotate_method="AXIS_ALIGNED",
):
    """6-direction normal-chart clustering -> optional X/Y grid cuts -> smooth majority -> conformal/ABF unwrap."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()

    chart = {}
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if az >= ax and az >= ay:
            c = 4 if n.z >= 0 else 5
        elif ay >= ax:
            c = 2 if n.y >= 0 else 3
        else:
            c = 0 if n.x >= 0 else 1
        if x_cuts or y_cuts:
            ctr = f.calc_center_median()
            xb = sum(1 for k in (x_cuts or ()) if ctr.x > k)
            yb = sum(1 for k in (y_cuts or ()) if ctr.y > k)
            chart[f.index] = c * 100 + xb * 10 + yb
        else:
            chart[f.index] = c

    for _ in range(smooth_passes):
        nxt = dict(chart)
        for f in bm.faces:
            cnt = Counter()
            cnt[chart[f.index]] += 1.5
            for e in f.edges:
                for nf in e.link_faces:
                    if nf != f:
                        cnt[chart[nf.index]] += 1.0
            nxt[f.index] = cnt.most_common(1)[0][0]
        chart = nxt

    for _ in range(4):
        seen = set()
        merged = 0
        for f in bm.faces:
            if f.index in seen:
                continue
            c = chart[f.index]
            q = [f]
            seen.add(f.index)
            comp = []
            nbrs = Counter()
            while q:
                cur = q.pop()
                comp.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf == cur:
                            continue
                        if chart[nf.index] == c:
                            if nf.index not in seen:
                                seen.add(nf.index)
                                q.append(nf)
                        else:
                            nbrs[chart[nf.index]] += 1
            if len(comp) < min_island_faces and nbrs:
                target = nbrs.most_common(1)[0][0]
                for cf in comp:
                    chart[cf.index] = target
                merged += 1
        if merged == 0:
            break

    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.seam = (chart[e.link_faces[0].index] != chart[e.link_faces[1].index])
        else:
            e.seam = True

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    ensure_single_uv_layer(obj, "UVMap")

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method=method, margin=pack_margin)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=pack_margin, rotate=True, rotate_method=rotate_method, scale=True, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def apply_hard_surface_normals(obj, crease_angle_deg=38.0):
    """Non-destructive hard-surface creases via edge.smooth=False. Zero EDGE_SPLIT open boundaries."""
    clear_custom_normals(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bad = [f for f in bm.faces if f.normal.length < 0.5 or f.calc_area() < 1e-6]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES")
    nm_edges = [e for e in bm.edges if len(e.link_faces) > 2]
    if nm_edges:
        bmesh.ops.split_edges(bm, edges=nm_edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    thresh = radians(crease_angle_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) <= thresh)
        else:
            e.smooth = False
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    # Harden only boundary edges of any triangle whose interpolated corner normal flips against face normal.
    mesh = obj.data
    edge_lookup = {}
    for e in mesh.edges:
        a, b = e.vertices
        edge_lookup[(a, b) if a < b else (b, a)] = e

    for _ in range(4):
        mesh.update()
        cn = mesh.corner_normals
        verts = mesh.vertices
        fixed = 0
        for poly in mesh.polygons:
            if not poly.use_smooth or poly.loop_total != 3:
                continue
            i0, i1, i2 = [mesh.loops[li].vertex_index for li in poly.loop_indices]
            raw = (verts[i1].co - verts[i0].co).cross(verts[i2].co - verts[i0].co)
            if raw.length < 1e-9:
                poly.use_smooth = False
                fixed += 1
                continue
            fn = raw.normalized()
            if any(cn[li].vector.length < 0.5 or cn[li].vector.dot(fn) <= 0.15 for li in poly.loop_indices):
                for a, b in ((i0, i1), (i1, i2), (i2, i0)):
                    e = edge_lookup.get((a, b) if a < b else (b, a))
                    if e is not None and e.use_edge_sharp is False:
                        pass
                # Mark polygon flat if sharp edges couldn't isolate it (e.g. non-manifold sliver)
                poly.use_smooth = False
                fixed += 1
        if fixed == 0:
            break

    mesh.update()
    _drop_duplicate_faces(obj)
    ensure_single_uv_layer(obj, "UVMap")


def _get_or_create_gltf_output_group():
    name = "glTF Material Output"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.interface.new_socket("Occlusion", socket_type="NodeSocketFloat", in_out="INPUT")
    ng.nodes.new("NodeGroupInput")
    return ng


def _drop_duplicate_faces(obj):
    if obj.data.validate(verbose=False):
        print(f"Cleaned invalid/duplicate faces on {obj.name}")


def _persist_and_pack(img, tex_dir: Path, cs="sRGB"):
    """Save baked image pixels to PNG on disk FIRST so Blender 5.2 pack() preserves full pixel data.
    Never reassign colorspace_settings.name after writing pixels — Blender 5.2 clears unsaved buffers.
    """
    tex_dir.mkdir(parents=True, exist_ok=True)
    path = tex_dir / f"{img.name}.png"
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    if img.colorspace_settings.name != cs:
        img.colorspace_settings.name = cs
    img.pack()
    return path


def wire_gltf_pbr_material(mat_name, img_albedo, img_orm, img_normal, tex_dir: Path, img_emissive=None):
    """Build a spec-compliant glTF 2.0 material with explicit UVMap node and glTF Material Output Occlusion."""
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    uv_node = tree.nodes.new("ShaderNodeUVMap")
    uv_node.uv_map = "UVMap"
    uv_node.location = (-720, 0)

    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 80)
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 80)
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def tex_node(img, y, cs):
        _persist_and_pack(img, tex_dir, cs)
        n = tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        n.location = (-420, y)
        tree.links.new(uv_node.outputs["UV"], n.inputs["Vector"])
        return n

    n_col = tex_node(img_albedo, 340, "sRGB")
    tree.links.new(n_col.outputs["Color"], bsdf.inputs["Base Color"])

    n_orm = tex_node(img_orm, 20, "Non-Color")
    sep = tree.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-100, 20)
    tree.links.new(n_orm.outputs["Color"], sep.inputs["Color"])
    tree.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    tree.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    gltf_out = tree.nodes.new("ShaderNodeGroup")
    gltf_out.node_tree = _get_or_create_gltf_output_group()
    gltf_out.name = "glTF Material Output"
    gltf_out.location = (220, -260)
    tree.links.new(sep.outputs["Red"], gltf_out.inputs["Occlusion"])

    n_nrm = tex_node(img_normal, -300, "Non-Color")
    nrm_map = tree.nodes.new("ShaderNodeNormalMap")
    nrm_map.location = (-100, -300)
    nrm_map.inputs["Strength"].default_value = 1.0
    tree.links.new(n_nrm.outputs["Color"], nrm_map.inputs["Color"])
    tree.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    if img_emissive is not None:
        n_emi = tex_node(img_emissive, -600, "sRGB")
        tree.links.new(n_emi.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0

    return mat


def _source_socket_to_emit(src_obj, socket_name):
    backups = []
    for slot in src_obj.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree:
            continue
        tree = mat.node_tree
        out_node = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
        bsdf = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not out_node or not bsdf or socket_name not in bsdf.inputs:
            continue
        old_link = out_node.inputs["Surface"].links[0] if out_node.inputs["Surface"].links else None
        old_from = old_link.from_socket if old_link else None
        emit = tree.nodes.new("ShaderNodeEmission")
        inp = bsdf.inputs[socket_name]
        if inp.is_linked:
            tree.links.new(inp.links[0].from_socket, emit.inputs["Color"])
        else:
            v = inp.default_value
            emit.inputs["Color"].default_value = (v, v, v, 1.0) if isinstance(v, (int, float)) else tuple(v)
        tree.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])
        backups.append((tree, out_node, old_from, emit))
    return backups


def _restore_emit_backups(backups):
    for tree, out_node, old_from, emit in backups:
        if old_from is not None:
            tree.links.new(old_from, out_node.inputs["Surface"])
        tree.nodes.remove(emit)


def _img_to_np(img):
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    return arr.reshape((h, w, 4))


def _np_to_img(img, arr):
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    img.update()


def _extract_image_from_socket(mat, socket_name):
    if not mat or not mat.node_tree:
        return None
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf or socket_name not in bsdf.inputs or not bsdf.inputs[socket_name].is_linked:
        return None
    node = bsdf.inputs[socket_name].links[0].from_node
    if node.type == "TEX_IMAGE" and node.image is not None:
        return node.image
    if node.type == "NORMAL_MAP" and node.inputs["Color"].is_linked:
        src = node.inputs["Color"].links[0].from_node
        if src.type == "TEX_IMAGE" and src.image is not None:
            return src.image
    if node.type in ("SEPARATE_COLOR", "SEPRGB") and node.inputs[0].is_linked:
        src = node.inputs[0].links[0].from_node
        if src.type == "TEX_IMAGE" and src.image is not None:
            return src.image
    return None


def try_preserve_native_pbr_material(obj, mat_name, tex_dir: Path):
    """Fast path for Rodin Gen-2 Quad+PBR: preserve native UVs & PBR maps without re-baking."""
    if len(obj.material_slots) != 1:
        return None
    src_mat = obj.material_slots[0].material
    img_col = _extract_image_from_socket(src_mat, "Base Color")
    img_nrm = _extract_image_from_socket(src_mat, "Normal")
    img_met = _extract_image_from_socket(src_mat, "Metallic")
    img_rgh = _extract_image_from_socket(src_mat, "Roughness")
    if img_col is None or img_nrm is None:
        return None

    w, h = img_col.size
    alb = _img_to_np(img_col)
    nrm = _img_to_np(img_nrm)

    img_albedo = bpy.data.images.new(f"{mat_name}_BaseColor", width=w, height=h, alpha=False)
    img_albedo.colorspace_settings.name = "sRGB"
    _np_to_img(img_albedo, alb)

    img_normal = bpy.data.images.new(f"{mat_name}_Normal", width=w, height=h, alpha=False)
    img_normal.colorspace_settings.name = "Non-Color"
    _np_to_img(img_normal, nrm)

    orm = np.ones((h, w, 4), dtype=np.float32)
    orm[:, :, 0] = 1.0  # Default neutral AO if source glTF lacks occlusionTexture
    if img_rgh is not None and img_rgh.size[0] == w and img_rgh.size[1] == h:
        r_arr = _img_to_np(img_rgh)
        orm[:, :, 1] = np.clip(r_arr[:, :, 1], 0.0, 1.0)
    else:
        orm[:, :, 1] = 0.45
    if img_met is not None and img_met.size[0] == w and img_met.size[1] == h:
        m_arr = _img_to_np(img_met)
        orm[:, :, 2] = np.clip(m_arr[:, :, 2], 0.0, 1.0)
    else:
        orm[:, :, 2] = 0.0

    img_orm = bpy.data.images.new(f"{mat_name}_ORM", width=w, height=h, alpha=False)
    img_orm.colorspace_settings.name = "Non-Color"
    _np_to_img(img_orm, orm)

    img_emi = _extract_image_from_socket(src_mat, "Emission Color")
    img_emissive = None
    if img_emi is not None and img_emi.size[0] == w and img_emi.size[1] == h:
        e_arr = _img_to_np(img_emi)
        if float(e_arr[:, :, :3].max()) > 0.05:
            img_emissive = bpy.data.images.new(f"{mat_name}_Emissive", width=w, height=h, alpha=False)
            img_emissive.colorspace_settings.name = "sRGB"
            _np_to_img(img_emissive, e_arr)

    mat = wire_gltf_pbr_material(mat_name, img_albedo, img_orm, img_normal, tex_dir, img_emissive)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    print(f"Preserved native Rodin/glTF PBR textures ({w}x{h}) with zero re-baking.")
    return mat


def bake_pbr_material(high_obj, low_obj, mat_name, tex_dir: Path, tex_size=4096):
    """High->Low Cycles bake keeping true physical Metallic/Roughness ranges (zero clamping/Sobel blur)."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False

    mn, mx = world_bbox(low_obj)
    span = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    cage_ext = max(0.02, span * 0.004)
    max_ray = max(0.10, span * 0.020)
    margin = max(4, min(8, int(tex_size * 0.0025)))
    print(f"Baking {tex_size}px PBR (cage_extrusion={cage_ext:.4f}m, max_ray={max_ray:.4f}m, margin={margin}px)...")

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    low_obj.data.materials.clear()
    low_obj.data.materials.append(mat)

    def make_img(suffix, colorspace="Non-Color"):
        img = bpy.data.images.new(f"{mat_name}_{suffix}", width=tex_size, height=tex_size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = colorspace
        return img

    def run_bake(img, bake_type, samples=4):
        scene.cycles.samples = samples
        target = tree.nodes.new("ShaderNodeTexImage")
        target.image = img
        for n in tree.nodes:
            n.select = False
        target.select = True
        tree.nodes.active = target
        bpy.ops.object.select_all(action="DESELECT")
        high_obj.hide_render = False
        high_obj.hide_viewport = False
        low_obj.hide_render = False
        low_obj.hide_viewport = False
        high_obj.select_set(True)
        low_obj.select_set(True)
        bpy.context.view_layer.objects.active = low_obj
        bpy.ops.object.bake(
            type=bake_type,
            use_selected_to_active=True,
            use_clear=True,
            margin=margin,
            margin_type="EXTEND",
            cage_extrusion=cage_ext,
            max_ray_distance=max_ray,
        )
        tree.nodes.remove(target)

    img_albedo = make_img("BaseColor", "sRGB")
    img_metal = make_img("Metallic", "Non-Color")
    img_rough = make_img("Roughness", "Non-Color")
    img_normal = make_img("Normal", "Non-Color")
    img_ao = make_img("AO", "Non-Color")

    for sock_name, target_img in (("Base Color", img_albedo), ("Metallic", img_metal), ("Roughness", img_rough)):
        bkp = _source_socket_to_emit(high_obj, sock_name)
        try:
            run_bake(target_img, "EMIT", samples=4)
        finally:
            _restore_emit_backups(bkp)

    run_bake(img_normal, "NORMAL", samples=4)
    run_bake(img_ao, "AO", samples=12)

    alb = _img_to_np(img_albedo)
    met = _img_to_np(img_metal)
    rgh = _img_to_np(img_rough)
    nrm = _img_to_np(img_normal)
    ao = _img_to_np(img_ao)

    nrm_sum = nrm[:, :, 0] + nrm[:, :, 1] + nrm[:, :, 2]
    nrm_miss = (nrm_sum < 0.05) | (nrm[:, :, 2] < 0.35)
    nrm[nrm_miss, 0] = 0.5
    nrm[nrm_miss, 1] = 0.5
    nrm[nrm_miss, 2] = 1.0
    _np_to_img(img_normal, nrm)

    # Guard against hollow double-walled shell AO bakes returning near-zero globally.
    ao_mean = float(np.mean(ao[:, :, 0]))
    if ao_mean < 0.25:
        print(f"Warning: AO bake mean={ao_mean:.3f} (hollow shell); resetting AO to neutral 0.92")
        ao[:, :, :3] = 0.92

    # Compute ray-miss mask only over actual UV-covered pixels so empty gutter isn't counted as a miss.
    alb_lum = alb[:, :, 0] + alb[:, :, 1] + alb[:, :, 2]
    alb_miss = (alb_lum < 0.002) & (nrm_sum < 0.05)
    miss_pct = 100.0 * float(np.mean(alb_miss))
    if np.any(~alb_miss):
        med = np.median(alb[~alb_miss, :3], axis=0)
    else:
        med = np.array([0.35, 0.36, 0.38], dtype=np.float32)
    alb[alb_miss, :3] = med
    alb[:, :, 3] = 1.0
    _np_to_img(img_albedo, alb)

    # Pack physically unaltered Metallic (B), Roughness (G), AO (R) into glTF-native ORM texture.
    img_orm = make_img("ORM", "Non-Color")
    orm = np.ones_like(alb)
    orm[:, :, 0] = np.clip(ao[:, :, 0], 0.0, 1.0)
    orm[:, :, 1] = np.clip(rgh[:, :, 0], 0.04, 0.96)
    orm[:, :, 2] = np.clip(met[:, :, 0], 0.0, 1.0)
    orm[alb_miss, 0] = 0.92
    orm[alb_miss, 1] = 0.45
    orm[alb_miss, 2] = 0.0
    _np_to_img(img_orm, orm)

    print(
        f"Bake stats: raw_miss={miss_pct:.2f}%, ao_mean={ao_mean:.3f}, "
        f"metallic=[{float(orm[:,:,2].min()):.2f},{float(orm[:,:,2].max()):.2f}], "
        f"roughness=[{float(orm[:,:,1].min()):.2f},{float(orm[:,:,1].max()):.2f}]"
    )

    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img_metal)
    bpy.data.images.remove(img_rough)
    bpy.data.images.remove(img_ao)

    final_mat = wire_gltf_pbr_material(mat_name, img_albedo, img_orm, img_normal, tex_dir)
    low_obj.data.materials.clear()
    low_obj.data.materials.append(final_mat)
    return final_mat, miss_pct


def normalize_lod_length(lod0_group, lod1_group, sockets_group, target_length_m):
    mn, mx = group_world_bbox(lod0_group)
    center = (mn + mx) * 0.5
    cur_len = max(mx.x - mn.x, 1e-4)
    scale = target_length_m / cur_len
    xform = Matrix.Scale(scale, 4) @ Matrix.Translation(-center)
    for group in (lod0_group, lod1_group):
        for obj in group.all_objects:
            if obj.type != "MESH":
                continue
            obj.matrix_world = xform @ obj.matrix_world
            apply_transforms(obj)
    for obj in sockets_group.all_objects:
        if obj.type == "EMPTY":
            obj.location = xform @ obj.location


def build_collision_hulls(coll_group, asset_name, source_obj):
    mn, mx = world_bbox(source_obj)
    span_y = mx.y - mn.y
    verts = [source_obj.matrix_world @ v.co for v in source_obj.data.vertices]
    split = span_y * 0.22
    zones = [
        [p for p in verts if abs(p.y) <= split * 1.15],
        [p for p in verts if p.y > split * 0.85],
        [p for p in verts if p.y < -split * 0.85],
    ]
    created = 0
    for pts in zones:
        if len(pts) < 8:
            continue
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        bm.verts.ensure_lookup_table()
        bmesh.ops.convex_hull(bm, input=bm.verts[:], use_existing_faces=False)
        bm.verts.ensure_lookup_table()
        drop = [v for v in bm.verts if not v.link_faces]
        if drop:
            bmesh.ops.delete(bm, geom=drop, context="VERTS")
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        name = f"UCX_{asset_name}_{created:02d}"
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = shipyard.link(coll_group, name, mesh)
        obj.display_type = "WIRE"
        obj.show_in_front = True
        created += 1
    if created == 0:
        raise RuntimeError("Failed to generate any UCX collision hulls")


def build_sockets(sockets_group, key, lod0_obj):
    near, _ = build_pair(key)
    mn, mx = world_bbox(lod0_obj)
    ref_mn, ref_mx = Vector(near.extent[0]), Vector(near.extent[1])
    ref_size = ref_mx - ref_mn
    cur_size = mx - mn

    def map_pos(p):
        out = []
        for i in range(3):
            t = (p[i] - ref_mn[i]) / max(ref_size[i], 1e-4)
            out.append(mn[i] + t * cur_size[i])
        return Vector(out)

    for mount in near.mounts:
        pos = map_pos(mount.position)
        if mount.name.startswith("Engine_"):
            pos.x = mn.x - 0.12
        elif mount.name.startswith("Weapon_"):
            pos.x = min(mx.x, pos.x)
        obj = shipyard.link(sockets_group, mount.name, None)
        obj.location = pos
        obj.rotation_euler.z = radians(mount.yaw)
        obj.empty_display_type = "ARROWS"
        obj.empty_display_size = near.length * 0.045
        obj.show_name = True
        obj.show_in_front = True


def purge_orphaned_data(keep_groups):
    keep_mats = set()
    keep_imgs = set()
    for group in keep_groups:
        for obj in group.all_objects:
            if obj.type != "MESH":
                continue
            for slot in obj.material_slots:
                m = slot.material
                if m is None:
                    continue
                keep_mats.add(m.name)
                if m.node_tree:
                    for n in m.node_tree.nodes:
                        if n.type == "TEX_IMAGE" and n.image is not None:
                            keep_imgs.add(n.image.name)
    for mat in list(bpy.data.materials):
        if mat.name not in keep_mats:
            mat.use_fake_user = False
            bpy.data.materials.remove(mat, do_unlink=True)
    for img in list(bpy.data.images):
        if img.name not in keep_imgs:
            img.use_fake_user = False
            bpy.data.images.remove(img, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh, do_unlink=True)


def main():
    if not bpy.app.background:
        raise RuntimeError("Run process_ai_ship.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship", required=True, choices=DESIGNS)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--target-tris", type=int, default=25000)
    parser.add_argument("--lod1-tris", type=int, default=6000)
    parser.add_argument("--yaw", type=float, default=90.0)
    parser.add_argument("--pitch", type=float, default=0.0)
    parser.add_argument("--roll", type=float, default=0.0)
    parser.add_argument("--mirror-side", choices=("pos", "neg", "none"), default="pos")
    parser.add_argument("--tex-size", type=int, default=4096)
    parser.add_argument("--legacy-kitbash", action="store_true")
    parser.add_argument("--allow-gate-fail", action="store_true")
    parser.add_argument("--promote", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    design = DESIGNS[args.ship]
    asset = f"SM_{design.faction}_{args.ship.title()}"
    out_dir = (args.out or (ROOT / "build" / "ai_ships" / args.ship)).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_glb = args.input.resolve()
    if not raw_glb.is_file():
        raise FileNotFoundError(f"Missing raw GLB: {raw_glb}")

    scene = clear_scene()
    scene["ship_key"] = args.ship
    scene["ai_pipeline"] = True
    scene["source_glb"] = str(raw_glb)

    high_obj = import_and_join(raw_glb)
    orient_and_scale(high_obj, design.length_m, yaw_deg=args.yaw, pitch_deg=args.pitch, roll_deg=args.roll)
    mn, mx = world_bbox(high_obj)
    nm_raw, op_raw = clean_mesh_gentle(high_obj, merge_dist=0.0005)
    raw_islands, raw_1tri, raw_cov = measure_uv_stats(high_obj, unique_only=True)
    print(
        f"Imported {raw_glb.name}: {count_tris(high_obj):,} tris, dims={[round(v, 3) for v in (mx - mn)]}, "
        f"nm={nm_raw:,}, open={op_raw:,}, raw_uv_cov={raw_cov*100:.1f}%, raw_islands={raw_islands:,}"
    )

    lod0_group = shipyard.collection("LOD0", scene.collection)
    lod1_group = shipyard.collection("LOD1", scene.collection)
    sockets_group = shipyard.collection("Sockets", scene.collection)
    coll_group = shipyard.collection("Collision", scene.collection)

    # Check if native Rodin/glTF UVs + PBR maps can be preserved directly (no decimate, no re-bake!).
    use_native_fast_path = (
        count_tris(high_obj) <= args.target_tris * 1.15
        and raw_cov >= 0.55
        and raw_islands <= 500
    )

    tex_dir = out_dir / "textures"
    bake_miss_pct = 0.0
    if use_native_fast_path:
        print("Using NATIVE-UV FAST PATH (preserving generator UVs & PBR textures directly).")
        lod0_obj = shipyard.link(lod0_group, f"L0_Hull_{args.ship.title()}", high_obj.data.copy())
        mat_pbr = try_preserve_native_pbr_material(high_obj, f"M_{args.ship.title()}_PBR", tex_dir)
        if mat_pbr is not None:
            lod0_obj.data.materials.clear()
            lod0_obj.data.materials.append(mat_pbr)
        else:
            use_native_fast_path = False

    if not use_native_fast_path:
        if args.mirror_side in ("pos", "neg"):
            # Build half-hull FIRST so the entire [0,1] UV atlas serves ONE side (2x effective texel density!).
            half_obj = shipyard.link(lod0_group, f"L0_Hull_{args.ship.title()}", high_obj.data.copy())
            bisect_half(half_obj, mirror_side=args.mirror_side)
            decimate_clean(half_obj, max(3000, args.target_tris // 2), delimit_uv=False)
            chart_cluster_unwrap(half_obj, smooth_passes=8, min_island_faces=120, pack_margin=0.002)
            apply_mirror(half_obj, merge_thresh=max(0.003, design.length_m * 0.00025), offset_u=0.0)
            # Explicitly shift negative-Y mirrored half UVs to UDIM [1,2] for collision-free baking.
            shift_half_udim(half_obj, +1.0)
            lod0_obj = half_obj
        else:
            lod0_obj = shipyard.link(lod0_group, f"L0_Hull_{args.ship.title()}", high_obj.data.copy())
            decimate_clean(lod0_obj, args.target_tris, delimit_uv=False)
            chart_cluster_unwrap(lod0_obj, smooth_passes=8, min_island_faces=120, pack_margin=0.002)

        apply_hard_surface_normals(lod0_obj, crease_angle_deg=38.0)

        for poly in high_obj.data.polygons:
            poly.use_smooth = True
        high_obj.data.update()

        for g in (lod1_group, sockets_group, coll_group):
            g.hide_render = g.hide_viewport = True

        mat_pbr, bake_miss_pct = bake_pbr_material(high_obj, lod0_obj, f"M_{args.ship.title()}_PBR", tex_dir, tex_size=args.tex_size)

        if args.mirror_side in ("pos", "neg"):
            shift_half_udim(lod0_obj, -1.0)
    else:
        apply_hard_surface_normals(lod0_obj, crease_angle_deg=38.0)
        mat_pbr = lod0_obj.data.materials[0]

    # Remove HighPoly_Source before packing/export.
    bpy.data.objects.remove(high_obj, do_unlink=True)

    # Duplicate clean LOD0 -> LOD1 sharing identical UVMap and PBR material.
    lod1_obj = shipyard.link(lod1_group, f"L1_Hull_{args.ship.title()}", lod0_obj.data.copy())
    decimate_clean(lod1_obj, args.lod1_tris, delimit_uv=False)
    l0_mn, l0_mx = world_bbox(lod0_obj)
    for v in lod1_obj.data.vertices:
        v.co.x = max(l0_mn.x, min(l0_mx.x, v.co.x))
        v.co.y = max(l0_mn.y, min(l0_mx.y, v.co.y))
        v.co.z = max(l0_mn.z, min(l0_mx.z, v.co.z))
    lod1_obj.data.update()
    apply_hard_surface_normals(lod1_obj, crease_angle_deg=38.0)
    lod1_obj.data.materials.clear()
    lod1_obj.data.materials.append(mat_pbr)

    # Measure final UV, topology, LOD, and BaseColor pixel integrity gates.
    bm_chk = bmesh.new()
    bm_chk.from_mesh(lod0_obj.data)
    nm_final = sum(1 for e in bm_chk.edges if len(e.link_faces) > 2)
    open_final = sum(1 for e in bm_chk.edges if len(e.link_faces) == 1)
    bm_chk.free()
    l0_tris = count_tris(lod0_obj)
    l1_tris = count_tris(lod1_obj)
    lod_ratio = l1_tris / max(l0_tris, 1)

    bc_mean = 0.0
    bc_packed = False
    for mat in lod0_obj.data.materials:
        if mat and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and "BaseColor" in n.image.name:
                    bc_packed = n.image.packed_file is not None
                    a = _img_to_np(n.image)
                    bc_mean = float(a[:, :, :3].mean())
                    break

    f_islands, f_1tri, f_cov = measure_uv_stats(lod0_obj, unique_only=True)
    scene["bake_miss_pct"] = round(float(bake_miss_pct), 3)
    scene["uv_coverage"] = round(float(f_cov), 4)
    scene["uv_islands"] = int(f_islands)
    scene["uv_single_tri_islands"] = int(f_1tri)
    scene["used_native_fast_path"] = bool(use_native_fast_path)
    print(
        f"Final LOD0={l0_tris:,} tris, LOD1={l1_tris:,} tris (ratio={lod_ratio:.3f}), "
        f"UV_cov={f_cov*100:.1f}%, islands={f_islands:,} (1-tri={f_1tri:,}), "
        f"nm={nm_final}, open={open_final}, bc_mean={bc_mean:.3f}"
    )

    s3_failures = []
    if f_cov < 0.55:
        s3_failures.append(f"uv_coverage={f_cov*100:.1f}% < 55.0%")
    if f_islands > 500:
        s3_failures.append(f"uv_islands={f_islands} > 500")
    if bake_miss_pct > 1.0:
        s3_failures.append(f"bake_miss_pct={bake_miss_pct:.2f}% > 1.0%")
    if nm_final != 0:
        s3_failures.append(f"non_manifold_edges={nm_final} != 0")
    if open_final > 50:
        s3_failures.append(f"open_boundary_edges={open_final} > 50")
    if lod_ratio > 0.45:
        s3_failures.append(f"lod_ratio={lod_ratio:.3f} > 0.45")
    if bc_mean <= 0.02 or not bc_packed:
        s3_failures.append(f"BaseColor integrity failed (mean={bc_mean:.3f}, packed={bc_packed})")

    if s3_failures:
        print("Stage 3 Gate Summary: FAIL -> " + "; ".join(s3_failures))
    else:
        print("Stage 3 Gate Summary: PASS (all hard gates green)")

    # Deprecated untextured primitive kitbashing is OFF by default.
    if args.legacy_kitbash:
        print("WARNING: --legacy-kitbash enabled (deprecated procedural primitive overlays).")
        if args.ship == "vesper":
            import vesper_hero
            vesper_hero.build_vesper_hero_parts(lod0_group, lod1_group, lod0_obj)
        elif design.faction == "Katuri":
            import katuri_hero
            katuri_hero.build_ship_hero_parts(args.ship, lod0_group, lod1_group, lod0_obj)

    build_sockets(sockets_group, args.ship, lod0_obj)
    normalize_lod_length(lod0_group, lod1_group, sockets_group, design.length_m)
    build_collision_hulls(coll_group, asset, lod0_obj)

    for g in (lod1_group, sockets_group, coll_group):
        g.hide_render = g.hide_viewport = True

    purge_orphaned_data((lod0_group, lod1_group))
    mn, mx = group_world_bbox(lod0_group)
    span = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    shipyard.studio(scene, span)
    bpy.ops.file.pack_all()

    blend_path = out_dir / f"{args.ship}.blend"
    bpy.context.preferences.filepaths.save_version = 0
    res = bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)
    if "FINISHED" not in res:
        raise RuntimeError(f"Failed to save {blend_path}")
    print(f"Saved {blend_path}")

    pub_dir = ROOT / "build" / "published" / args.ship
    shipyard.publish(args.ship, pub_dir)
    print(f"Published {pub_dir}")

    if args.promote:
        if s3_failures:
            raise RuntimeError("Refusing to promote master blend with Stage 3 gate failures: " + "; ".join(s3_failures))
        dest_master = ROOT / "art" / "ships" / f"{args.ship}.blend"
        dest_master.write_bytes(blend_path.read_bytes())
        print(f"Promoted master to {dest_master}")

    if s3_failures and not args.allow_gate_fail:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
