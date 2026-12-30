"""Dedicated Blender 5.2 hard-surface hero assembly module for KFS Vengeance (vesper)."""

from math import cos, pi, radians, sin, sqrt
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
import numpy as np

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
import shipyard


# ---------------------------------------------------------------------------
# Hull Surgical Trim, Fairing & Concept-Matched PBR Texture Enhancement
# ---------------------------------------------------------------------------

def trim_and_fair_vesper_hull(obj):
    """Trim away blobby AI mechanical parts and gently fair organic hull clay ripples."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)

    # Clean planar bisections for outboard nacelles so wing ends cleanly at |y| = 5.82.
    for plane_y, plane_no in ((5.82, (0.0, 1.0, 0.0)), (-5.82, (0.0, -1.0, 0.0))):
        bmesh.ops.bisect_plane(
            bm,
            geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
            dist=1e-5,
            plane_co=(0.0, plane_y, 0.0),
            plane_no=plane_no,
            clear_outer=True,
            clear_inner=False,
        )

    # Remove blobby inboard rear nozzles (new machined engines overlap x = -6.25..-8.00).
    # Remove blobby weapon pod fronts (new sculpted crimson pods enclose x = 2.15..4.58).
    drop_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        ay = abs(c.y)
        if c.x < -6.62 and 0.55 < ay < 2.02:
            drop_faces.append(f)
        elif c.x > 2.15 and 1.18 < ay < 3.08 and c.z < 0.72:
            drop_faces.append(f)
    if drop_faces:
        bmesh.ops.delete(bm, geom=drop_faces, context="FACES")

    # Recess the opaque AI cockpit dome into a clean tub well for real 3D cockpit + glass.
    for v in bm.verts:
        ex = (v.co.x - 1.08) / 0.96
        ey = v.co.y / 0.78
        r2 = ex * ex + ey * ey
        if r2 < 1.0 and v.co.z > 0.66:
            blend = max(0.0, min(1.0, (1.0 - r2) * 3.0))
            v.co.z = v.co.z * (1.0 - blend) + 0.52 * blend

    # Remove any isolated tiny fragments created by trimming (e.g. stray weapon-pod lip slivers).
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    bm.verts.index_update()
    seen = set()
    drop_verts = []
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
        if len(comp) < 500:
            drop_verts.extend(comp)
    if drop_verts:
        bmesh.ops.delete(bm, geom=drop_verts, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    # Gentle corrective smoothing removes bumpy AI clay ripples without shrinking silhouettes.
    sm = obj.modifiers.new(name="HullFairing", type="CORRECTIVE_SMOOTH")
    sm.factor = 0.55
    sm.iterations = 6
    sm.smooth_type = "LENGTH_WEIGHTED"
    sm.use_only_smooth = False
    sm.use_pin_boundary = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=sm.name)

    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.update()
    print(f"Vesper hull trimmed & faired: {len(obj.data.polygons):,} polys")


def _box_blur(ch, radius=2):
    """Fast vectorized separable box blur in pure NumPy."""
    h, w = ch.shape
    k = 2 * radius + 1
    p = np.pad(ch, ((0, 0), (radius, radius)), mode="edge")
    acc = np.zeros_like(ch)
    for i in range(k):
        acc += p[:, i:i + w]
    tmp = acc / float(k)
    p2 = np.pad(tmp, ((radius, radius), (0, 0)), mode="edge")
    acc2 = np.zeros_like(ch)
    for i in range(k):
        acc2 += p2[i:i + h, :]
    return acc2 / float(k)


def _rgb_boost_saturation(rgb, sat_mult=1.32):
    """Vectorized luminance-preserving saturation boost."""
    luma = (0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2])[:, :, None]
    return np.clip(luma + (rgb - luma) * sat_mult, 0.0, 1.0)


def enhance_vesper_hull_maps(alb, orm, nrm, ao):
    """Color-grade chalky AI paint into deep satin aerospace metallic PBR with crisp panel seams."""
    rgb = np.clip(alb[:, :, :3].astype(np.float32), 0.0, 1.0)

    # Gentle gamma deepening + subtle saturation boost without crushing or turning orange into red clay.
    rgb = np.power(rgb, 1.14)
    s_curve = rgb * rgb * (3.0 - 2.0 * rgb)
    rgb = np.clip(rgb * 0.78 + s_curve * 0.22, 0.0, 1.0)
    rgb = _rgb_boost_saturation(rgb, sat_mult=1.18)

    # High-threshold panel seam extraction so ONLY true dark seams are etched (never paint mottling).
    luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    blur_s = _box_blur(luma, radius=2)
    groove = np.clip((blur_s - luma) * 3.2, 0.0, 1.0)
    seam_mask = np.clip((groove - 0.14) * 2.1, 0.0, 1.0)

    # Subtle dark panel seam definition in BaseColor.
    rgb = np.clip(rgb * (1.0 - 0.28 * seam_mask[:, :, None]), 0.0, 1.0)
    alb_out = alb.copy()
    alb_out[:, :, :3] = rgb
    alb_out[:, :, 3] = 1.0

    # Gentle Sobel normal perturbation strictly along true panel seams (zero orange-peel pitting!).
    height = -seam_mask
    p = np.pad(height, 1, mode="edge")
    gx = (
        (p[:-2, 2:] + 2.0 * p[1:-1, 2:] + p[2:, 2:])
        - (p[:-2, :-2] + 2.0 * p[1:-1, :-2] + p[2:, :-2])
    ) * 0.25
    gy = (
        (p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:])
        - (p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:])
    ) * 0.25

    n_vec = nrm[:, :, :3].astype(np.float32) * 2.0 - 1.0
    n_vec[:, :, 0] -= gx * 0.14
    n_vec[:, :, 1] -= gy * 0.14
    n_len = np.maximum(np.linalg.norm(n_vec, axis=2, keepdims=True), 1e-6)
    n_vec /= n_len
    nrm_out = nrm.copy()
    nrm_out[:, :, :3] = np.clip(n_vec * 0.5 + 0.5, 0.0, 1.0)
    nrm_out[:, :, 3] = 1.0

    # Realistic matte-satin weathered spacecraft armor (avoids wet plastic specular pitting).
    rgh_src = orm[:, :, 1]
    met_src = orm[:, :, 2]
    met_plate = np.clip(met_src * 0.40 + 0.30, 0.22, 0.50)
    rgh_plate = np.clip(rgh_src * 0.45 + 0.36, 0.38, 0.58)

    orm_out = orm.copy()
    orm_out[:, :, 0] = np.clip(ao[:, :, 0] * (1.0 - 0.28 * seam_mask), 0.0, 1.0)
    orm_out[:, :, 1] = np.clip(rgh_plate * (1.0 - seam_mask) + 0.72 * seam_mask, 0.0, 1.0)
    orm_out[:, :, 2] = np.clip(met_plate * (1.0 - seam_mask) + 0.18 * seam_mask, 0.0, 1.0)
    orm_out[:, :, 3] = 1.0
    return alb_out, orm_out, nrm_out


# ---------------------------------------------------------------------------
# Hero Material Palette
# ---------------------------------------------------------------------------

def _make_mat(name, rgba, metallic=0.7, roughness=0.3, emission_rgba=None, emission_strength=0.0, alpha=1.0, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if "Alpha" in bsdf.inputs and alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission_rgba or rgba
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def vesper_materials():
    return {
        "steel_teal": _make_mat("M_Vesper_SteelTeal", (0.085, 0.255, 0.375, 1.0), metallic=0.72, roughness=0.34, coat=0.14),
        "steel_teal_dark": _make_mat("M_Vesper_SteelTealDark", (0.055, 0.155, 0.235, 1.0), metallic=0.78, roughness=0.38),
        "crimson": _make_mat("M_Vesper_ArmorCrimson", (0.44, 0.095, 0.14, 1.0), metallic=0.38, roughness=0.36, coat=0.08),
        "gunmetal": _make_mat("M_Vesper_Gunmetal", (0.09, 0.10, 0.13, 1.0), metallic=0.90, roughness=0.34),
        "chrome": _make_mat("M_Vesper_ChromeSilver", (0.62, 0.66, 0.72, 1.0), metallic=0.96, roughness=0.20),
        "spine_metal": _make_mat("M_Vesper_SpineMetal", (0.50, 0.34, 0.44, 1.0), metallic=0.65, roughness=0.34),
        "violet_cap": _make_mat("M_Vesper_VioletCap", (0.40, 0.14, 0.54, 1.0), metallic=0.55, roughness=0.32, coat=0.18),
        "canopy_glass": _make_mat(
            "M_Vesper_CanopyGlass", (0.04, 0.28, 0.16, 1.0),
            metallic=0.05, roughness=0.06, emission_rgba=(0.06, 0.55, 0.24, 1.0),
            emission_strength=0.25, alpha=0.42, coat=1.0,
        ),
        "hud_green": _make_mat("M_Vesper_CockpitHUD", (0.08, 1.0, 0.35, 1.0), metallic=0.1, roughness=0.2, emission_strength=5.0),
        "spine_glow": _make_mat("M_Vesper_SpineGlow", (1.0, 0.56, 0.74, 1.0), metallic=0.1, roughness=0.2, emission_strength=2.2),
        "violet_glow": _make_mat("M_Vesper_VioletGlow", (0.78, 0.20, 1.0, 1.0), metallic=0.1, roughness=0.2, emission_strength=3.6),
        "cyan_glow": _make_mat("M_Vesper_CyanGlow", (0.14, 0.82, 1.0, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.2),
        "nav_green": _make_mat("M_Vesper_NavGreen", (0.12, 1.0, 0.40, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.5),
        "nav_amber": _make_mat("M_Vesper_NavAmber", (1.0, 0.68, 0.14, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.0),
    }


# ---------------------------------------------------------------------------
# Clean Geometry & Normal Helpers
# ---------------------------------------------------------------------------

def _apply_xform(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def _smart_unwrap(obj):
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")
    else:
        obj.data.uv_layers[0].name = "UVMap"
    obj.data.uv_layers.active_index = 0
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=radians(66.0), island_margin=0.01, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=0.006)
    bpy.ops.object.mode_set(mode="OBJECT")


def _clean_verify_mesh(obj, smooth=True, split_angle_deg=52.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
    bad = [f for f in bm.faces if f.normal.length < 0.5 or f.calc_area() < 1e-6]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    if smooth and split_angle_deg > 0:
        es = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
        es.use_edge_angle = True
        es.split_angle = radians(split_angle_deg)
        es.use_edge_sharp = False
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=es.name)

    mesh = obj.data
    for poly in mesh.polygons:
        poly.use_smooth = smooth
    mesh.update()

    if smooth:
        for _ in range(3):
            mesh.update()
            cn = mesh.corner_normals
            verts = mesh.vertices
            changed = 0
            for poly in mesh.polygons:
                if not poly.use_smooth or poly.loop_total != 3:
                    continue
                i0 = poly.loop_start
                p0 = verts[mesh.loops[i0].vertex_index].co
                p1 = verts[mesh.loops[i0 + 1].vertex_index].co
                p2 = verts[mesh.loops[i0 + 2].vertex_index].co
                raw = (p1 - p0).cross(p2 - p0)
                if raw.length < 1e-9 or any(cn[li].vector.dot(raw.normalized()) <= 0.08 for li in poly.loop_indices):
                    poly.use_smooth = False
                    changed += 1
            if changed == 0:
                break
    mesh.update()


def _emit_obj(group, name, bm, mat, location=(0, 0, 0), rotation=(0, 0, 0), smooth=True, split_angle_deg=52.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = shipyard.link(group, name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    _apply_xform(obj)
    obj.data.materials.append(mat)
    _clean_verify_mesh(obj, smooth=smooth, split_angle_deg=split_angle_deg)
    _smart_unwrap(obj)
    return obj


def _revolve_x(bm, profile, segments=32, mat=None, close_ends=True):
    """Revolve a closed/open (x, r) profile around the +X axis into a clean watertight shell."""
    rings = []
    for x, r in profile:
        ring = []
        for i in range(segments):
            ang = 2.0 * pi * i / segments
            p = Vector((x, r * cos(ang), r * sin(ang)))
            if mat is not None:
                p = mat @ p
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if close_ends and len(rings) >= 2:
        if profile[0][1] > 1e-4:
            bm.faces.new(tuple(reversed(rings[0])))
        if profile[-1][1] > 1e-4:
            bm.faces.new(tuple(rings[-1]))


def _tube_along_points(bm, pts, radii, segments=12, cap=True):
    """Build a smooth swept circular tube along 3D polyline points."""
    if isinstance(radii, (int, float)):
        radii = [float(radii)] * len(pts)
    rings = []
    prev_up = Vector((0, 0, 1))
    for idx, p in enumerate(pts):
        if idx == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[idx + 1] - pts[idx - 1]).normalized()
        if abs(tangent.dot(prev_up)) > 0.94:
            prev_up = Vector((0, 1, 0))
        side = tangent.cross(prev_up).normalized()
        up = side.cross(tangent).normalized()
        prev_up = up
        r = radii[idx]
        ring = []
        for i in range(segments):
            ang = 2.0 * pi * i / segments
            ring.append(bm.verts.new(p + (side * cos(ang) + up * sin(ang)) * r))
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    if cap and len(rings) >= 2:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))


def _hull_top_z(hull_obj, x, y, fallback=0.55):
    hit, loc, _, _ = hull_obj.ray_cast((x, y, 4.0), (0.0, 0.0, -1.0))
    return loc.z if hit else fallback


def _add_box(bm, center, size, rot_xyz=(0.0, 0.0, 0.0), bevel_amt=0.0):
    m = (
        Matrix.Translation(center)
        @ Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
        @ Matrix.Scale(size[0], 4, (1, 0, 0))
        @ Matrix.Scale(size[1], 4, (0, 1, 0))
        @ Matrix.Scale(size[2], 4, (0, 0, 1))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_amt > 0.0:
        verts = res["verts"]
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_amt, segments=2, affect="EDGES", clamp_overlap=True)


def _add_cyl_x(bm, center, r1, r2, depth, segments=24):
    m = Matrix.Translation(center) @ Matrix.Rotation(radians(90.0), 4, "Y")
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=True, segments=segments,
        radius1=r1, radius2=r2, depth=depth, matrix=m,
    )


# ---------------------------------------------------------------------------
# Sub-Assembly Builders
# ---------------------------------------------------------------------------

def _build_outboard_nacelle(lod0_group, lod1_group, mats, side):
    tag = "Port" if side > 0 else "Starboard"
    cy, cz = side * 6.88, 0.08
    # Main cobalt-teal forward intake cowling + tapered rear exhaust cowling (hollowed lip profiles).
    bm_teal = bmesh.new()
    # Forward cowling (x = -4.95..-3.35, outer radius 0.94 tapering at front beveled lip)
    fwd_profile = [
        (-4.95, 0.68),
        (-4.95, 0.90),
        (-4.82, 0.95),
        (-3.65, 0.94),
        (-3.42, 0.88),
        (-3.33, 0.78),
        (-3.36, 0.68),
        (-3.60, 0.66),
        (-4.45, 0.68),
    ]
    _revolve_x(bm_teal, fwd_profile, segments=32, mat=Matrix.Translation((0, cy, cz)), close_ends=True)
    # Rear exhaust cowling (x = -7.18..-5.72)
    rear_profile = [
        (-5.72, 0.62),
        (-5.72, 0.88),
        (-5.85, 0.93),
        (-6.45, 0.90),
        (-7.05, 0.78),
        (-7.18, 0.69),
        (-7.16, 0.56),
        (-6.60, 0.54),
        (-5.72, 0.56),
    ]
    _revolve_x(bm_teal, rear_profile, segments=32, mat=Matrix.Translation((0, cy, cz)), close_ends=True)
    # Wing-to-nacelle pylon saddle tucked cleanly to wing thickness (no chunky underside block).
    _add_box(bm_teal, (-4.92, side * 6.08, cz + 0.02), (2.25, 0.68, 0.42), bevel_amt=0.08)
    # Sculpted upper & outer armor cheek pods housing status lights
    _add_box(bm_teal, (-4.60, side * 7.66, cz + 0.10), (1.95, 0.42, 0.54), bevel_amt=0.08)
    _add_box(bm_teal, (-4.35, side * 6.88, cz + 0.88), (1.40, 0.74, 0.24), bevel_amt=0.06)
    _add_box(bm_teal, (-6.28, side * 6.88, cz - 0.82), (1.12, 0.58, 0.22), bevel_amt=0.06)
    _emit_obj(lod0_group, f"L0_NacelleBody_{tag}", bm_teal, mats["steel_teal"], smooth=True, split_angle_deg=48.0)

    # Dark gunmetal inner core drum, 24 mid-waist cooling fins, 18 angled compressor blades, 3 coolant pipes.
    bm_gun = bmesh.new()
    # Mid-waist core drum
    _add_cyl_x(bm_gun, (-5.34, cy, cz), 0.74, 0.74, 0.92, segments=28)
    # Front intake backplate disc
    _add_cyl_x(bm_gun, (-4.05, cy, cz), 0.69, 0.69, 0.18, segments=28)
    # 24 radial cooling fins around the recessed mid-waist band (x = -5.72..-4.95)
    for i in range(24):
        ang = 2.0 * pi * i / 24.0
        fy = cy + cos(ang) * 0.84
        fz = cz + sin(ang) * 0.84
        _add_box(bm_gun, (-5.34, fy, fz), (0.74, 0.16, 0.055), rot_xyz=(ang, 0.0, 0.0))
    # 18 angled radial compressor fan blades inside the front intake (x = -3.72)
    for i in range(18):
        ang = 2.0 * pi * i / 18.0
        by = cy + cos(ang) * 0.44
        bz = cz + sin(ang) * 0.44
        m = (
            Matrix.Translation((-3.74, by, bz))
            @ Matrix.Rotation(ang, 4, "X")
            @ Matrix.Rotation(radians(28.0), 4, "Y")
            @ Matrix.Scale(0.18, 4, (1, 0, 0))
            @ Matrix.Scale(0.50, 4, (0, 1, 0))
            @ Matrix.Scale(0.032, 4, (0, 0, 1))
        )
        bmesh.ops.create_cube(bm_gun, size=1.0, matrix=m)
    # 3 machined coolant pipes bridging wing tip into nacelle side
    for px in (-4.42, -4.74, -5.06):
        pts = [
            Vector((px, side * 5.52, cz + 0.34)),
            Vector((px, side * 5.82, cz + 0.48)),
            Vector((px, side * 6.18, cz + 0.38)),
        ]
        _tube_along_points(bm_gun, pts, 0.068, segments=10)
    # Dark nozzle lip collar
    _add_cyl_x(bm_gun, (-6.98, cy, cz), 0.56, 0.52, 0.28, segments=28)
    _emit_obj(lod0_group, f"L0_NacelleCore_{tag}", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)

    # Gleaming chrome central intake spinner cone + rear trim rings
    bm_chr = bmesh.new()
    _add_cyl_x(bm_chr, (-3.64, cy, cz), 0.24, 0.04, 0.58, segments=24)
    # Thin chrome collar ring around mid-waist edges
    for rx in (-4.96, -5.72):
        _revolve_x(
            bm_chr,
            [(rx - 0.03, 0.84), (rx - 0.03, 0.96), (rx + 0.03, 0.96), (rx + 0.03, 0.84)],
            segments=28,
            mat=Matrix.Translation((0, cy, cz)),
        )
    _emit_obj(lod0_group, f"L0_NacelleChrome_{tag}", bm_chr, mats["chrome"], smooth=True, split_angle_deg=48.0)

    # Glowing cyan plasma thruster core recessed cleanly inside rear exhaust nozzle
    bm_cy = bmesh.new()
    _add_cyl_x(bm_cy, (-7.14, cy, cz), 0.44, 0.41, 0.08, segments=24)
    _emit_obj(lod0_group, f"L0_NacelleGlow_{tag}", bm_cy, mats["cyan_glow"], smooth=False)

    # Green status light strip on outer armor cheek pod
    bm_nav = bmesh.new()
    _add_box(bm_nav, (-4.55, side * 7.88, cz + 0.14), (0.62, 0.06, 0.10))
    _emit_obj(lod0_group, f"L0_NacelleNav_{tag}", bm_nav, mats["nav_green"], smooth=False)

    # Lightweight LOD1 proxy (clean silhouette + matching materials)
    bm_l1 = bmesh.new()
    _add_cyl_x(bm_l1, (-5.26, cy, cz), 0.72, 0.90, 3.80, segments=14)
    _add_box(bm_l1, (-4.92, side * 5.95, cz), (2.20, 0.90, 0.56))
    _emit_obj(lod1_group, f"L1_Nacelle_{tag}", bm_l1, mats["steel_teal"], smooth=True, split_angle_deg=55.0)


def _build_inboard_engines(lod0_group, lod1_group, mats):
    bm_teal = bmesh.new()
    bm_gun = bmesh.new()
    bm_cy = bmesh.new()
    bm_l1 = bmesh.new()
    for side in (1.0, -1.0):
        cy, cz = side * 1.22, -0.10
        # Beveled cobalt-teal main cowling overlapping cleanly forward into orange rear hull (x = -6.20..-8.00)
        prof = [
            (-6.20, 0.48),
            (-6.20, 0.65),
            (-6.45, 0.67),
            (-7.25, 0.64),
            (-7.88, 0.56),
            (-8.00, 0.49),
            (-7.96, 0.40),
            (-7.52, 0.39),
            (-6.20, 0.42),
        ]
        _revolve_x(bm_teal, prof, segments=28, mat=Matrix.Translation((0, cy, cz)), close_ends=True)
        # Stepped shoulder collar hiding the trim seam against the orange hull
        _add_box(bm_teal, (-6.42, cy, cz + 0.04), (0.58, 1.38, 1.18), bevel_amt=0.10)

        # Recessed dark gunmetal exhaust liner + outer shoulder louver intake grilles
        _add_cyl_x(bm_gun, (-7.46, cy, cz), 0.38, 0.40, 0.48, segments=24)
        for li in range(5):
            lz = cz - 0.24 + li * 0.12
            _add_box(bm_gun, (-6.48, side * 2.15, lz), (0.48, 0.54, 0.045), rot_xyz=(0.0, radians(14.0), side * radians(-18.0)))
        _add_box(bm_gun, (-6.50, side * 2.10, cz), (0.42, 0.46, 0.64))

        # Glowing cyan plasma core recessed inside rear nozzle
        _add_cyl_x(bm_cy, (-7.76, cy, cz), 0.36, 0.34, 0.08, segments=24)

        # LOD1 proxy
        _add_cyl_x(bm_l1, (-7.10, cy, cz), 0.50, 0.64, 1.80, segments=12)

    _emit_obj(lod0_group, "L0_InboardEngines_Body", bm_teal, mats["steel_teal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_InboardEngines_Core", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_InboardEngines_Glow", bm_cy, mats["cyan_glow"], smooth=False)
    _emit_obj(lod1_group, "L1_InboardEngines", bm_l1, mats["steel_teal"], smooth=True, split_angle_deg=55.0)


def _build_cockpit_and_canopy(lod0_group, lod1_group, mats):
    cx, cz_base = 1.10, 0.66
    rx, ry, rz = 0.98, 0.78, 0.54

    # 1. Dark gunmetal cockpit tub interior + pilot seat + side consoles
    bm_tub = bmesh.new()
    _add_box(bm_tub, (1.08, 0.0, 0.50), (1.76, 1.32, 0.16), bevel_amt=0.04)
    # Pilot seat backrest + headrest
    _add_box(bm_tub, (0.58, 0.0, 0.76), (0.20, 0.54, 0.52), rot_xyz=(0.0, radians(-14.0), 0.0), bevel_amt=0.04)
    _add_box(bm_tub, (0.50, 0.0, 1.02), (0.14, 0.28, 0.16), bevel_amt=0.03)
    # Side instrument ledges & forward console hood
    for sy in (-0.48, 0.48):
        _add_box(bm_tub, (1.16, sy, 0.66), (1.08, 0.24, 0.18), bevel_amt=0.03)
    _add_box(bm_tub, (1.68, 0.0, 0.68), (0.38, 0.92, 0.26), rot_xyz=(0.0, radians(18.0), 0.0), bevel_amt=0.04)
    _emit_obj(lod0_group, "L0_Cockpit_Tub", bm_tub, mats["gunmetal"], smooth=True, split_angle_deg=50.0)

    # 2. Glowing emerald holographic HUD console & concentric target rings (clearly visible through glass!)
    bm_hud = bmesh.new()
    # Angled forward HUD display panel
    _add_box(bm_hud, (1.56, 0.0, 0.85), (0.035, 0.52, 0.24), rot_xyz=(0.0, radians(-22.0), 0.0))
    # Two glowing concentric targeting rings floating in cockpit interior
    for ring_r, thick, hx in ((0.22, 0.025, 1.44), (0.11, 0.022, 1.46)):
        pts = [
            Vector((hx + 0.03 * cos(2 * pi * i / 16), ring_r * cos(2 * pi * i / 16), 0.86 + ring_r * 0.65 * sin(2 * pi * i / 16)))
            for i in range(17)
        ]
        _tube_along_points(bm_hud, pts, thick, segments=6, cap=False)
    # Side avionics glow strips
    for sy in (-0.42, 0.42):
        _add_box(bm_hud, (1.18, sy, 0.77), (0.68, 0.08, 0.028))
    _emit_obj(lod0_group, "L0_Cockpit_HUD", bm_hud, mats["hud_green"], smooth=False)

    # 3. Glossy emerald-tinted transparent glass canopy dome (upper hemisphere of smooth ellipsoid)
    bm_glass = bmesh.new()
    u_segs, v_segs = 32, 12
    rings = []
    for iv in range(v_segs):
        phi = (pi * 0.49) * (iv / float(v_segs))
        ring = []
        for iu in range(u_segs):
            theta = 2.0 * pi * iu / u_segs
            x = cx + rx * cos(phi) * cos(theta)
            y = ry * cos(phi) * sin(theta)
            z = cz_base + rz * sin(phi)
            ring.append(bm_glass.verts.new((x, y, z)))
        rings.append(ring)
    apex = bm_glass.verts.new((cx, 0.0, cz_base + rz))
    for iv in range(v_segs - 1):
        r0, r1 = rings[iv], rings[iv + 1]
        for iu in range(u_segs):
            jn = (iu + 1) % u_segs
            bm_glass.faces.new((r0[iu], r0[jn], r1[jn], r1[iu]))
    for iu in range(u_segs):
        jn = (iu + 1) % u_segs
        bm_glass.faces.new((rings[-1][iu], rings[-1][jn], apex))
    # Cap underside rim cleanly for watertight outward normals
    bm_glass.faces.new(tuple(reversed(rings[0])))
    _emit_obj(lod0_group, "L0_Cockpit_Glass", bm_glass, mats["canopy_glass"], smooth=True, split_angle_deg=70.0)

    # 4. Crisp beveled cobalt-teal 6-pane structural canopy frame cage (sits proud by +0.02m)
    bm_cage = bmesh.new()
    pad = 0.022
    # Contoured elliptical sill ring
    sill_pts = [
        Vector((cx + (rx + pad) * cos(2 * pi * i / 32), (ry + pad) * sin(2 * pi * i / 32), cz_base + 0.03))
        for i in range(33)
    ]
    _tube_along_points(bm_cage, sill_pts, 0.055, segments=8, cap=False)
    # Central longitudinal spine rib
    spine_pts = [
        Vector((cx + (rx + pad) * cos(a), 0.0, cz_base + (rz + pad) * sin(a)))
        for a in [pi * (i / 20.0) for i in range(21)]
    ]
    _tube_along_points(bm_cage, spine_pts, 0.036, segments=8, cap=True)
    # Two curved transverse arch ribs -> classic 6-pane canopy frame!
    for x_frac in (-0.38, 0.34):
        arch_x = cx + x_frac * rx
        scale_yz = sqrt(max(0.05, 1.0 - x_frac * x_frac))
        arch_pts = [
            Vector((arch_x, (ry + pad) * scale_yz * cos(a), cz_base + (rz + pad) * scale_yz * sin(a)))
            for a in [pi * (i / 18.0) for i in range(19)]
        ]
        _tube_along_points(bm_cage, arch_pts, 0.034, segments=8, cap=True)
    _emit_obj(lod0_group, "L0_Cockpit_Frame", bm_cage, mats["steel_teal"], smooth=True, split_angle_deg=55.0)

    # 5. Sculpted violet-magenta nose cap wrapping the prow of the teal cockpit fuselage
    bm_cap = bmesh.new()
    _add_box(bm_cap, (2.82, 0.0, 0.14), (0.48, 0.88, 0.62), rot_xyz=(0.0, radians(14.0), 0.0), bevel_amt=0.14)
    _emit_obj(lod0_group, "L0_Cockpit_NoseCap", bm_cap, mats["violet_cap"], smooth=True, split_angle_deg=52.0)

    # 6. Small glowing green cockpit cheek & prow sensor lights
    bm_nav = bmesh.new()
    for sy in (-0.98, 0.98):
        _add_box(bm_nav, (1.65, sy, 0.38), (0.24, 0.08, 0.08))
    _add_box(bm_nav, (2.98, 0.0, 0.10), (0.14, 0.22, 0.08))
    _emit_obj(lod0_group, "L0_Cockpit_Sensors", bm_nav, mats["nav_green"], smooth=False)

    # LOD1 canopy proxy
    bm_l1 = bmesh.new()
    _add_box(bm_l1, (cx, 0.0, cz_base + 0.24), (1.88, 1.48, 0.56), bevel_amt=0.18)
    _emit_obj(lod1_group, "L1_Cockpit", bm_l1, mats["steel_teal"], smooth=True, split_angle_deg=55.0)


def _build_dorsal_spine(lod0_group, lod0_hull, mats):
    """Machined rose-lavender dorsal channel, glowing rose-white plasma strip + U-collar, and curved conduits."""
    xs = [-6.85 + 0.32 * i for i in range(17)]  # -6.85 .. -1.73
    spine_pts = []
    for x in xs:
        z = _hull_top_z(lod0_hull, x, 0.0, fallback=0.58)
        spine_pts.append(Vector((x, 0.0, z + 0.03)))

    bm_metal = bmesh.new()
    bm_glow = bmesh.new()
    for k in range(len(spine_pts) - 1):
        p0, p1 = spine_pts[k], spine_pts[k + 1]
        mid = (p0 + p1) * 0.5
        dx = p1.x - p0.x
        dz = p1.z - p0.z
        pitch = -radians(0.0) if abs(dx) < 1e-4 else -float(np.arctan2(dz, dx))
        seg_len = sqrt(dx * dx + dz * dz) + 0.05
        # Flanking raised lavender-silver armor rails
        for sy in (-0.30, 0.30):
            _add_box(bm_metal, (mid.x, sy, mid.z + 0.03), (seg_len, 0.22, 0.14), rot_xyz=(0.0, pitch, 0.0), bevel_amt=0.025)
        # Base plate
        _add_box(bm_metal, (mid.x, 0.0, mid.z - 0.01), (seg_len, 0.68, 0.09), rot_xyz=(0.0, pitch, 0.0))
        # Glowing rose-white central plasma core strip (slimmer, softer rose-pink glow)
        _add_box(bm_glow, (mid.x, 0.0, mid.z + 0.055), (seg_len, 0.18, 0.065), rot_xyz=(0.0, pitch, 0.0))

    # Glowing rose-white curved U-collar tucked neatly behind the teal cockpit base (x ≈ -2.35..-1.88)
    collar_pts = []
    for i in range(17):
        ang = -pi * 0.46 + (pi * 0.92) * (i / 16.0)
        ux = -1.94 - 0.50 * cos(ang)
        uy = 0.96 * sin(ang)
        uz = _hull_top_z(lod0_hull, ux, uy, fallback=0.60) + 0.06
        collar_pts.append(Vector((ux, uy, uz)))
    _tube_along_points(bm_glow, collar_pts, 0.068, segments=10, cap=True)

    _emit_obj(lod0_group, "L0_DorsalSpine_Channel", bm_metal, mats["spine_metal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_DorsalSpine_Glow", bm_glow, mats["spine_glow"], smooth=True, split_angle_deg=60.0)

    # Twin curved dark-gunmetal fuel/coolant conduits hugging the hull into the inboard engine shoulders
    bm_pipe = bmesh.new()
    for side in (1.0, -1.0):
        cpts = []
        for x, y in ((-3.85, 0.62), (-4.48, 0.72), (-5.15, 0.88), (-5.82, 1.02), (-6.38, 1.12)):
            z = _hull_top_z(lod0_hull, x, side * y, fallback=0.52) + 0.075
            cpts.append(Vector((x, side * y, z)))
        _tube_along_points(bm_pipe, cpts, 0.072, segments=12, cap=True)
        # Parallel thinner secondary line
        cpts2 = [p + Vector((0.0, side * 0.14, -0.015)) for p in cpts]
        _tube_along_points(bm_pipe, cpts2, 0.042, segments=10, cap=True)
    _emit_obj(lod0_group, "L0_DorsalConduits", bm_pipe, mats["gunmetal"], smooth=True, split_angle_deg=55.0)


def _build_weapon_pods(lod0_group, lod1_group, mats):
    """Sculpted smooth crimson gimballed weapon pods + glowing violet horseshoe collars + twin autocannons."""
    weapon_positions = {}
    for side in (1.0, -1.0):
        tag = "Port" if side > 0 else "Starboard"
        py, pz = side * 2.35, 0.06

        # 1. Sculpted smooth crimson pod housing enclosing the trimmed pod zone cleanly (x = 2.15..4.56)
        bm_pod = bmesh.new()
        pod_prof = [
            (2.05, 0.34),
            (2.25, 0.62),
            (2.68, 0.78),
            (3.45, 0.76),
            (4.18, 0.64),
            (4.52, 0.50),
            (4.56, 0.42),
            (4.30, 0.38),
        ]
        pod_mat = Matrix.Translation((0.0, py, pz)) @ Matrix.Scale(1.0, 4, (1, 0, 0)) @ Matrix.Scale(1.02, 4, (0, 1, 0)) @ Matrix.Scale(0.72, 4, (0, 0, 1))
        _revolve_x(bm_pod, pod_prof, segments=28, mat=pod_mat, close_ends=True)
        # Upper mounting saddle connecting crimson pod seamlessly into mandible arm
        _add_box(bm_pod, (3.25, side * 2.75, pz + 0.32), (2.30, 0.96, 0.48), bevel_amt=0.10)
        _emit_obj(lod0_group, f"L0_WeaponPodBody_{tag}", bm_pod, mats["crimson"], smooth=True, split_angle_deg=52.0)

        # 2. Curved glowing magenta-violet horseshoe visor collar framing the front lip (x = 4.46)
        bm_vio = bmesh.new()
        arc_pts = []
        for i in range(25):
            # Full upper-outer-lower horseshoe curve wrapping toward the mandible gap
            ang = radians(-132.0 + 264.0 * (i / 24.0))
            ay = py + 0.52 * cos(ang) * side
            az = pz + 0.38 * sin(ang)
            arc_pts.append(Vector((4.46, ay, az)))
        _tube_along_points(bm_vio, arc_pts, 0.068, segments=10, cap=True)
        _emit_obj(lod0_group, f"L0_WeaponPodVisor_{tag}", bm_vio, mats["violet_glow"], smooth=True, split_angle_deg=60.0)

        # 3. Dark gunmetal recessed gimbal face + heavy breech sleeves + cooling rings
        bm_gun = bmesh.new()
        _add_cyl_x(bm_gun, (4.30, py, pz), 0.40, 0.38, 0.34, segments=20)
        _add_box(bm_gun, (4.54, py, pz), (0.36, 0.72, 0.34), bevel_amt=0.04)
        for dy in (-0.21, 0.21):
            _add_cyl_x(bm_gun, (4.78, py + dy, pz), 0.118, 0.106, 0.54, segments=16)
            _add_cyl_x(bm_gun, (5.52, py + dy, pz), 0.088, 0.072, 1.18, segments=16)
            _add_cyl_x(bm_gun, (6.16, py + dy, pz), 0.094, 0.084, 0.16, segments=16)
        _emit_obj(lod0_group, f"L0_WeaponPodGuns_{tag}", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)

        # 4. Steel-teal barrel shrouds + chrome cooling collars
        bm_teal = bmesh.new()
        bm_chr = bmesh.new()
        for dy in (-0.21, 0.21):
            _add_cyl_x(bm_teal, (5.08, py + dy, pz), 0.108, 0.098, 0.46, segments=16)
            for rx in (5.38, 5.62, 5.86):
                _add_cyl_x(bm_chr, (rx, py + dy, pz), 0.096, 0.096, 0.055, segments=16)
        _emit_obj(lod0_group, f"L0_WeaponPodShrouds_{tag}", bm_teal, mats["steel_teal"], smooth=True, split_angle_deg=46.0)
        _emit_obj(lod0_group, f"L0_WeaponPodRings_{tag}", bm_chr, mats["chrome"], smooth=True, split_angle_deg=48.0)

        # 5. Glowing cyan plasma muzzle rings + ventral green targeting sensor dot
        bm_cy = bmesh.new()
        for dy in (-0.21, 0.21):
            _add_cyl_x(bm_cy, (6.28, py + dy, pz), 0.078, 0.068, 0.14, segments=16)
        _emit_obj(lod0_group, f"L0_WeaponPodMuzzles_{tag}", bm_cy, mats["cyan_glow"], smooth=False)

        bm_nav = bmesh.new()
        _add_cyl_x(bm_nav, (4.05, py, pz - 0.36), 0.065, 0.065, 0.10, segments=12)
        _emit_obj(lod0_group, f"L0_WeaponPodSensor_{tag}", bm_nav, mats["nav_green"], smooth=False)

        # LOD1 proxy
        bm_l1 = bmesh.new()
        _add_box(bm_l1, (3.40, py, pz), (2.40, 1.32, 0.86), bevel_amt=0.14)
        for dy in (-0.21, 0.21):
            _add_cyl_x(bm_l1, (5.45, py + dy, pz), 0.09, 0.07, 1.75, segments=8)
        _emit_obj(lod1_group, f"L1_WeaponPod_{tag}", bm_l1, mats["crimson"], smooth=True, split_angle_deg=55.0)

        weapon_positions["Weapon_Port" if side > 0 else "Weapon_Starboard"] = Vector((6.36, py, pz))

    return weapon_positions


def _build_hull_greebles(lod0_group, lod0_hull, mats):
    """Dorsal wing-root exhaust stubs, armored shoulder intake louvers, and navigation lights."""
    bm_gun = bmesh.new()
    bm_grn = bmesh.new()
    bm_amb = bmesh.new()

    for side in (1.0, -1.0):
        # Twin angled dark-gunmetal dorsal wing-root exhaust/thruster stubs
        for dx, dy in ((-1.55, 3.05), (-1.85, 3.28)):
            z = _hull_top_z(lod0_hull, dx, side * dy, fallback=0.45)
            _add_box(bm_gun, (dx, side * dy, z + 0.07), (0.68, 0.18, 0.16), rot_xyz=(0.0, radians(-10.0), side * radians(-18.0)), bevel_amt=0.02)

        # Raised armored louver vents near rear engine shoulders
        lz = _hull_top_z(lod0_hull, -4.85, side * 1.48, fallback=0.55)
        for li in range(4):
            _add_box(bm_gun, (-4.60 - li * 0.16, side * 1.48, lz + 0.06), (0.09, 0.56, 0.09), rot_xyz=(0.0, radians(16.0), 0.0))

        # Navigation lights along mandible outer flanks
        mz = _hull_top_z(lod0_hull, 2.25, side * 4.55, fallback=0.25)
        _add_box(bm_grn, (2.25, side * 4.62, mz - 0.12), (0.28, 0.09, 0.08))
        az = _hull_top_z(lod0_hull, 4.95, side * 4.18, fallback=0.22)
        _add_box(bm_amb, (4.95, side * 4.24, az - 0.08), (0.24, 0.08, 0.07))

    _emit_obj(lod0_group, "L0_HullGreebles_Gunmetal", bm_gun, mats["gunmetal"], smooth=False)
    _emit_obj(lod0_group, "L0_HullNav_Green", bm_grn, mats["nav_green"], smooth=False)
    _emit_obj(lod0_group, "L0_HullNav_Amber", bm_amb, mats["nav_amber"], smooth=False)


def build_vesper_hero_parts(lod0_group, lod1_group, lod0_hull):
    """Assemble every modeled hard-surface component on Vesper and return weapon socket overrides."""
    mats = vesper_materials()
    for side in (1.0, -1.0):
        _build_outboard_nacelle(lod0_group, lod1_group, mats, side)
    _build_inboard_engines(lod0_group, lod1_group, mats)
    _build_cockpit_and_canopy(lod0_group, lod1_group, mats)
    _build_dorsal_spine(lod0_group, lod0_hull, mats)
    weapon_overrides = _build_weapon_pods(lod0_group, lod1_group, mats)
    _build_hull_greebles(lod0_group, lod0_hull, mats)
    return weapon_overrides
