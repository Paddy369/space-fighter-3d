"""Stage 3 Hard-Surface Rebuild & Artifact Remediation for Hyper3D Rodin Gen-2 Vesper.

Rebuilds Vesper from the Rodin FBX blockout with zero wiggly AI lines and zero melted
mechanical sub-assemblies:
  1. Baseline cleanup + bilateral Y=0 symmetry (+X forward, +Z up, exact 16.0 m).
  2. Clean watertight Boolean amputations of melted wingtip turbines, rear thruster cones,
     crimson gun pods, nose cavity, rear cooling louvers, and cockpit well (NO vertex spikes).
  3. True Path A shell polish: OpenVDB Voxel Remesh + multi-pass Smooth & volume-preserving
     Laplacian Smooth (never freezing >26deg AI wrinkles!) so wings/tusks/carapace are sleek.
  4. Albedo-only transfer from Rodin + edge-preserving bilateral denoise + linear delighting,
     paired with 100% synthetic CAD-straight 3D-space (x, |y|, z) panel lines & self-baked
     MikkTSpace normal map (NEVER bakes raw lumpy Rodin normals!).
  5. Precision beveled CAD replacement assemblies (live BEVEL + ARRAY in vesper_editable.blend):
     wingtip turbines with 18 fan blades & cooling ribs, rear twin core thrusters, rear flanking
     louvers + lower vent box, crimson gun-pod cowls & twin cannons, beveled purple nose bezel
     + 5-slat grille, smooth curved cockpit collar + emerald dome + HUD, dorsal spine conduit.

Saves BOTH:
  - build/ai_ships/vesper/vesper_editable.blend  (with live BEVEL/ARRAY modifiers intact)
  - build/ai_ships/vesper/vesper.blend           (applied, LOD0+LOD1+Sockets+UCX, published GLBs)
"""

import argparse
from math import cos, pi, radians, sin, sqrt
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
import process_ai_ship as pai
import shipyard


# ---------------------------------------------------------------------------
# Physically Based Materials (matched to Vesper's delit concept palette)
# ---------------------------------------------------------------------------

def _make_pbr_mat(name, rgba, metallic=0.85, roughness=0.28, emission=None, emission_strength=0.0, alpha=1.0, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def vesper_accent_mats():
    return {
        "gunmetal": _make_pbr_mat("M_Vesper_Gunmetal", (0.09, 0.105, 0.125, 1.0), metallic=0.92, roughness=0.30, coat=0.08),
        "bronze_core": _make_pbr_mat("M_Vesper_BronzeCore", (0.28, 0.21, 0.14, 1.0), metallic=0.88, roughness=0.34, coat=0.05),
        "dark_cavity": _make_pbr_mat("M_Vesper_Cavity", (0.022, 0.025, 0.032, 1.0), metallic=0.40, roughness=0.62),
        # Paint-matched armor materials so CAD replacements blend seamlessly with delit hull albedo.
        "blue_armor": _make_pbr_mat("M_Vesper_BlueArmor", (0.085, 0.215, 0.285, 1.0), metallic=0.46, roughness=0.36, coat=0.14),
        "crimson_armor": _make_pbr_mat("M_Vesper_CrimsonArmor", (0.31, 0.072, 0.092, 1.0), metallic=0.06, roughness=0.46, coat=0.10),
        "purple_armor": _make_pbr_mat("M_Vesper_PurpleArmor", (0.26, 0.065, 0.30, 1.0), metallic=0.12, roughness=0.40, coat=0.14),
        "teal_frame": _make_pbr_mat("M_Vesper_TealFrame", (0.11, 0.29, 0.38, 1.0), metallic=0.72, roughness=0.28, coat=0.18),
        "violet_glow": _make_pbr_mat(
            "M_Vesper_VioletGlow", (0.72, 0.18, 0.98, 1.0),
            metallic=0.15, roughness=0.22, emission=(0.76, 0.22, 1.0, 1.0), emission_strength=2.2,
        ),
        "spine_glow": _make_pbr_mat(
            "M_Vesper_SpineGlow", (0.98, 0.68, 0.72, 1.0),
            metallic=0.05, roughness=0.18, emission=(1.0, 0.56, 0.62, 1.0), emission_strength=2.4,
        ),
        "cyan_glow": _make_pbr_mat(
            "M_Vesper_CyanGlow", (0.06, 0.62, 1.0, 1.0),
            metallic=0.08, roughness=0.18, emission=(0.08, 0.66, 1.0, 1.0), emission_strength=1.9,
        ),
        "hud_green": _make_pbr_mat(
            "M_Vesper_GreenHUD", (0.10, 0.90, 0.30, 1.0),
            metallic=0.05, roughness=0.25, emission=(0.12, 0.95, 0.34, 1.0), emission_strength=1.5,
        ),
        "glass_emerald": _make_pbr_mat(
            "M_Vesper_GlassEmerald", (0.04, 0.36, 0.14, 1.0),
            metallic=0.06, roughness=0.04, emission=(0.04, 0.45, 0.15, 1.0),
            emission_strength=0.14, alpha=0.44, coat=1.0,
        ),
    }


# ---------------------------------------------------------------------------
# Step 1: Import Rodin FBX + Baseline Cleanup
# ---------------------------------------------------------------------------

def import_rodin_fbx(fbx_path: Path, target_length_m=16.0, yaw_deg=90.0):
    before = set(bpy.data.objects)
    res = bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    if "FINISHED" not in res:
        raise RuntimeError(f"Failed to import FBX: {fbx_path}")
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh objects in {fbx_path}")
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = "HighPoly_Rodin"
    for o in added:
        if o != obj and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    obj.matrix_world = Euler((0.0, 0.0, radians(yaw_deg)), "XYZ").to_matrix().to_4x4() @ obj.matrix_world
    pai.apply_transforms(obj)
    pai.recenter(obj)
    mn, mx = pai.world_bbox(obj)
    scale = target_length_m / max(mx.x - mn.x, 1e-4)
    obj.scale = (scale, scale, scale)
    pai.apply_transforms(obj)
    pai.recenter(obj)

    pai.clear_custom_normals(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0001)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e:
        bmesh.ops.delete(bm, geom=loose_e, context="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    op = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    pai.ensure_single_uv_layer(obj, "UVMap")
    print(f"Imported & cleaned Rodin FBX: {pai.count_tris(obj):,} tris, nm={nm}, open={op}")
    return obj


# ---------------------------------------------------------------------------
# Step 2: Watertight Boolean Amputations of Melted Mechanical Assemblies
# ---------------------------------------------------------------------------

def _make_cutter_box(name, center, size, bevel_width=0.025, rot_euler=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    mat = (
        Matrix.Translation(Vector(center))
        @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        @ Matrix.Scale(size[0], 4, (1, 0, 0))
        @ Matrix.Scale(size[1], 4, (0, 1, 0))
        @ Matrix.Scale(size[2], 4, (0, 0, 1))
    )
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if bevel_width > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_width, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _make_cutter_ellipsoid(name, center, radii, u_segs=28, v_segs=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    mat = (
        Matrix.Translation(Vector(center))
        @ Matrix.Scale(radii[0], 4, (1, 0, 0))
        @ Matrix.Scale(radii[1], 4, (0, 1, 0))
        @ Matrix.Scale(radii[2], 4, (0, 0, 1))
    )
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _apply_bool_diff(target_obj, cutter_obj, solver="EXACT"):
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = solver
    mod.object = cutter_obj
    bpy.ops.object.select_all(action="DESELECT")
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def amputate_melted_assemblies(hull_obj):
    """Remove all melted Rodin mechanical sub-assemblies with clean watertight Boolean cuts."""
    # 1. Wingtip turbines (|y| > 5.82) — leaves clean wingtip strut faces at |y| = 5.82.
    for label, side in (("L", 1.0), ("R", -1.0)):
        c = _make_cutter_box(f"CutTurb_{label}", (-5.0, side * 7.40, -0.60), (5.2, 3.16, 3.8), bevel_width=0.0)
        _apply_bool_diff(hull_obj, c, solver="EXACT")

    # 2. Rear twin core thruster cones (x < -6.62, |y| < 2.12) — clean bulkhead at x = -6.62.
    c_rear = _make_cutter_box("CutRearCores", (-7.62, 0.0, -0.02), (2.00, 4.24, 1.92), bevel_width=0.0)
    _apply_bool_diff(hull_obj, c_rear, solver="EXACT")

    # 3. Dented crimson side-pod gun domes (x: 2.30..5.45, |y|: 1.65..3.16) — preserves tusk spine |y| > 3.16!
    for label, side in (("L", 1.0), ("R", -1.0)):
        c_pod = _make_cutter_box(f"CutGunPod_{label}", (3.88, side * 2.40, -0.30), (3.15, 1.52, 1.80), bevel_width=0.03)
        _apply_bool_diff(hull_obj, c_pod, solver="EXACT")

    # 4. Rear flanking cooling louver pockets.
    for label, side in (("L", 1.0), ("R", -1.0)):
        c_vent = _make_cutter_box(
            f"CutRearVent_{label}", (-6.28, side * 2.52, 0.01), (0.68, 0.86, 0.62),
            bevel_width=0.02, rot_euler=(0.0, 0.0, radians(side * -18.0)),
        )
        _apply_bool_diff(hull_obj, c_vent, solver="EXACT")

    # 5. Nose intake opening (clears crooked slats cleanly behind purple bezel).
    c_nose = _make_cutter_box("CutNose", (3.44, 0.0, 0.18), (0.66, 0.82, 0.48), bevel_width=0.03)
    _apply_bool_diff(hull_obj, c_nose, solver="EXACT")

    # 6. Cockpit well — tight smooth Boolean ellipsoid cutter cleanly clears dome inside collar rim.
    c_cock = _make_cutter_ellipsoid("CutCockpit", (1.90, 0.0, 1.24), (1.02, 0.64, 0.64), u_segs=32, v_segs=18)
    _apply_bool_diff(hull_obj, c_cock, solver="EXACT")

    nm, op = pai.clean_mesh_gentle(hull_obj, merge_dist=0.0002)
    print(f"Amputated turbines/rear cones/gun pods/vents/nose/cockpit; hull nm={nm}, open={op}")
    return nm, op


def remesh_and_smooth_shell(hull_obj, voxel_size=0.032, smooth_iters=18, laplacian_iters=6):
    """True Path A shell polish: isotropic Voxel Remesh + unmasked smooth + volume-preserving Laplacian."""
    bpy.ops.object.select_all(action="DESELECT")
    hull_obj.select_set(True)
    bpy.context.view_layer.objects.active = hull_obj

    rem = hull_obj.modifiers.new(name="VoxelShell", type="REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel_size
    rem.adaptivity = 0.0
    rem.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rem.name)
    print(f"Voxel remeshed hull (voxel={voxel_size}m): {pai.count_tris(hull_obj):,} tris")

    # Mask ONLY the clean amputation planes so turbines/rear engines seat flush while EVERY AI wiggle disappears.
    bm = bmesh.new()
    bm.from_mesh(hull_obj.data)
    bm.verts.ensure_lookup_table()
    vg = hull_obj.vertex_groups.get("ShellSmooth") or hull_obj.vertex_groups.new(name="ShellSmooth")
    for v in bm.verts:
        c = v.co
        lock = (
            abs(c.y) > 5.72
            or (c.x < -6.50 and abs(c.y) < 2.15)
            or (c.x > 3.08 and abs(c.y) < 0.90 and -0.35 < c.z < 0.72)
        )
        w = 0.15 if lock else 1.0
        vg.add([v.index], w, "REPLACE")
    bm.free()

    sm = hull_obj.modifiers.new(name="ShellSmoothPass", type="SMOOTH")
    sm.factor = 0.50
    sm.iterations = smooth_iters
    sm.vertex_group = vg.name
    bpy.ops.object.modifier_apply(modifier=sm.name)

    lap = hull_obj.modifiers.new(name="ShellLaplacian", type="LAPLACIANSMOOTH")
    lap.lambda_factor = 0.25
    lap.lambda_border = 0.0
    lap.iterations = laplacian_iters
    lap.use_volume_preserve = True
    lap.vertex_group = vg.name
    bpy.ops.object.modifier_apply(modifier=lap.name)

    if "ShellSmooth" in hull_obj.vertex_groups:
        hull_obj.vertex_groups.remove(hull_obj.vertex_groups["ShellSmooth"])
    print(f"Shell polish complete (smooth={smooth_iters}, laplacian={laplacian_iters}, voxel={voxel_size}m)")


def sample_spine_z(hull_obj, xs):
    """Query clean dorsal spine height along Y=0 and fit a smooth quadratic curve (zero kinks)."""
    bm = bmesh.new()
    bm.from_mesh(hull_obj.data)
    raw_x, raw_z = [], []
    for x0 in xs:
        zs = [v.co.z for v in bm.verts if abs(v.co.x - x0) < 0.35 and abs(v.co.y) < 0.30 and v.co.z > 0.2]
        if zs:
            raw_x.append(x0)
            raw_z.append(float(np.percentile(zs, 85)))
    bm.free()
    if len(raw_x) >= 3:
        coeffs = np.polyfit(np.array(raw_x), np.array(raw_z), 2)
        return [(float(x), float(np.polyval(coeffs, x))) for x in xs]
    return [(float(x), 1.30) for x in xs]


# ---------------------------------------------------------------------------
# Step 3: Albedo Scrubbing + CAD-Straight 3D-Space Panel-Line Normal/ORM Authoring
# ---------------------------------------------------------------------------

def _bilateral_denoise_rgb(rgb, radius=3, sigma_spatial=2.2, sigma_color=0.075, passes=2):
    """Vectorized edge-preserving bilateral filter scrubbing wobbly AI grooves while keeping paint edges."""
    out = rgb.astype(np.float32, copy=True)
    h, w, _ = out.shape
    for _ in range(passes):
        pad = np.pad(out, ((radius, radius), (radius, radius), (0, 0)), mode="edge")
        acc = np.zeros_like(out)
        wsum = np.zeros((h, w, 1), dtype=np.float32)
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if (dx * dx + dy * dy) > (radius * radius + 1):
                    continue
                sw = np.exp(-(dx * dx + dy * dy) / (2.0 * sigma_spatial * sigma_spatial))
                neigh = pad[radius + dy:radius + dy + h, radius + dx:radius + dx + w, :]
                diff = neigh - out
                cw = np.exp(-(diff * diff).sum(axis=2, keepdims=True) / (2.0 * sigma_color * sigma_color))
                wt = sw * cw
                acc += neigh * wt
                wsum += wt
        out = acc / np.maximum(wsum, 1e-5)
    return out


def _seam_groove(dist, half_w=0.016):
    """Smooth chamfered groove profile in [0, 1] where 1 = recessed seam center, 0 = flat plate."""
    t = np.clip(1.0 - dist / half_w, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _rect_edge_dist(u, v, u0, u1, v0, v1):
    """Unsigned distance to the perimeter of a 2D rectangle (for clean inspection hatches)."""
    du = np.maximum(np.maximum(u0 - u, u - u1), 0.0)
    dv = np.maximum(np.maximum(v0 - v, v - v1), 0.0)
    outside = np.sqrt(du * du + dv * dv)
    inside_margin = np.minimum(np.minimum(u - u0, u1 - u), np.minimum(v - v0, v1 - v))
    inside = np.maximum(inside_margin, 0.0)
    is_in = (u >= u0) & (u <= u1) & (v >= v0) & (v <= v1)
    return np.where(is_in, inside, outside)


def _synth_panel_maps(pos_xyz, valid_mask):
    """Author crisp, symmetrical, CAD-straight sci-fi panel lines & subtle plate variation in 3D (x, |y|, z)."""
    x = pos_xyz[:, :, 0]
    ay = np.abs(pos_xyz[:, :, 1])
    z = pos_xyz[:, :, 2]

    # Define clean anatomical masks in 3D object space.
    is_wing = (x <= 0.6) & (ay >= 1.25) & (ay <= 5.85)
    is_tusk = (x > 0.4) & (ay >= 2.85) & (ay <= 5.20)
    is_carapace = (x >= -1.2) & (x <= 3.6) & (ay < 1.85)
    is_belly = z < -0.25

    groove = np.zeros_like(x, dtype=np.float32)
    plate_id = np.zeros_like(x, dtype=np.int32)

    # 1. Swept wing armor plates (aligned parallel to Vesper's actual sweep angle + spanwise ribs)
    sweep_u = x + ay * 0.46
    for s_val in (-5.0, -3.4, -1.8, -0.2):
        g = _seam_groove(np.abs(sweep_u - s_val), half_w=0.025)
        groove = np.maximum(groove, np.where(is_wing, g, 0.0))
        plate_id += np.where(is_wing & (sweep_u > s_val), 1, 0)
    for y_val in (2.15, 3.25, 4.45, 5.28):
        g = _seam_groove(np.abs(ay - y_val), half_w=0.024)
        groove = np.maximum(groove, np.where(is_wing, g, 0.0))
        plate_id += np.where(is_wing & (ay > y_val), 3, 0)
    # Clean wing inspection hatches
    for u0, u1, v0, v1 in ((-4.3, -3.65, 2.45, 3.05), (-2.6, -2.0, 2.35, 2.95), (-4.0, -3.45, 3.65, 4.18)):
        d_h = _rect_edge_dist(sweep_u, ay, u0, u1, v0, v1)
        groove = np.maximum(groove, np.where(is_wing & (~is_belly), _seam_groove(d_h, half_w=0.022), 0.0))

    # 2. Forward crimson tusks (crisp longitudinal bevels + stepped X bulkhead rings)
    for x_val in (1.4, 2.8, 4.3, 5.7, 6.9):
        g = _seam_groove(np.abs(x - x_val), half_w=0.024)
        groove = np.maximum(groove, np.where(is_tusk, g, 0.0))
        plate_id += np.where(is_tusk & (x > x_val), 5, 0)
    for y_val in (3.68, 4.22):
        g = _seam_groove(np.abs(ay - y_val), half_w=0.022)
        groove = np.maximum(groove, np.where(is_tusk, g, 0.0))
        plate_id += np.where(is_tusk & (ay > y_val), 7, 0)
    # Tusk side access hatches
    d_th = _rect_edge_dist(x, ay, 3.15, 3.95, 3.80, 4.15)
    groove = np.maximum(groove, np.where(is_tusk & (z > -0.15), _seam_groove(d_th, half_w=0.021), 0.0))

    # 3. Blue center carapace & nose bulkheads
    for x_val in (-0.4, 0.55, 1.55, 2.55, 3.05):
        g = _seam_groove(np.abs(x - x_val), half_w=0.022)
        groove = np.maximum(groove, np.where(is_carapace, g, 0.0))
        plate_id += np.where(is_carapace & (x > x_val), 9, 0)
    for y_val in (0.62, 1.18):
        g = _seam_groove(np.abs(ay - y_val), half_w=0.022)
        groove = np.maximum(groove, np.where(is_carapace, g, 0.0))
        plate_id += np.where(is_carapace & (ay > y_val), 11, 0)

    # 4. Rear engine fairing ribs
    is_rear_mid = (x < -3.0) & (ay < 1.65)
    for x_val in (-5.8, -4.6, -3.5):
        g = _seam_groove(np.abs(x - x_val), half_w=0.024)
        groove = np.maximum(groove, np.where(is_rear_mid, g, 0.0))

    # Deterministic subtle per-plate tonal & roughness variation (±4% albedo, ±0.035 roughness)
    h_val = ((plate_id.astype(np.uint64) * np.uint64(2654435761)) & np.uint64(0xFFFF)).astype(np.float32) / 65535.0
    plate_tone = 0.96 + 0.08 * h_val
    # Fine isotropic aerospace micro-grain from deterministic spatial hash
    gx = np.sin(x * 47.3 + ay * 31.7 + z * 23.1) * np.cos(x * 19.9 - ay * 53.3)
    micro_grain = 0.5 + 0.5 * gx

    # Height map: 0.55 flat plate, recessed down to 0.08 in crisp chamfered seams + subtle plate step
    height = 0.52 + 0.06 * (h_val - 0.5) - 0.44 * groove + 0.012 * (micro_grain - 0.5)
    height = np.clip(np.where(valid_mask, height, 0.52), 0.0, 1.0)
    groove = np.where(valid_mask, groove, 0.0)
    plate_tone = np.where(valid_mask, plate_tone, 1.0)
    micro_grain = np.where(valid_mask, micro_grain, 0.5)
    return height, groove, plate_tone, micro_grain


def calibrate_and_author_vesper_pbr(high_obj, low_obj, mat_name, tex_dir: Path, tex_size=4096):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    margin = max(4, min(8, int(tex_size * 0.002)))
    cage_ext = 0.14
    max_ray = 0.52
    print(f"Authoring clean {tex_size}px PBR (denoised Rodin albedo + self-baked AO + CAD 3D panel normal)...")

    tmp_mat = bpy.data.materials.new(f"{mat_name}_BakeTmp")
    tmp_mat.use_nodes = True
    tree = tmp_mat.node_tree
    tree.nodes.clear()
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    low_obj.data.materials.clear()
    low_obj.data.materials.append(tmp_mat)

    def make_img(suffix, cs="Non-Color", float_buf=False):
        img = bpy.data.images.new(f"{mat_name}_{suffix}", width=tex_size, height=tex_size, alpha=False, float_buffer=float_buf)
        img.colorspace_settings.name = cs
        return img

    def bake_s2a(target_obj, img, bake_type, samples=4, cage=0.05, max_r=0.25):
        scene.cycles.samples = samples
        target = tree.nodes.new("ShaderNodeTexImage")
        target.image = img
        for n in tree.nodes:
            n.select = False
        target.select = True
        tree.nodes.active = target
        bpy.ops.object.select_all(action="DESELECT")
        high_obj.hide_render = high_obj.hide_viewport = False
        target_obj.hide_render = target_obj.hide_viewport = False
        high_obj.select_set(True)
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        bpy.ops.object.bake(
            type=bake_type,
            use_selected_to_active=True,
            use_clear=True,
            margin=margin,
            margin_type="EXTEND",
            cage_extrusion=cage,
            max_ray_distance=max_r,
        )
        tree.nodes.remove(target)

    def bake_self(img, bake_type, samples=8):
        scene.cycles.samples = samples
        target = tree.nodes.new("ShaderNodeTexImage")
        target.image = img
        for n in tree.nodes:
            n.select = False
        target.select = True
        tree.nodes.active = target
        bpy.ops.object.select_all(action="DESELECT")
        high_obj.hide_render = True
        low_obj.hide_render = low_obj.hide_viewport = False
        low_obj.select_set(True)
        bpy.context.view_layer.objects.active = low_obj
        bpy.ops.object.bake(
            type=bake_type,
            use_selected_to_active=False,
            use_clear=True,
            margin=margin,
            margin_type="EXTEND",
        )
        tree.nodes.remove(target)

    # 1. Bake ONLY Base Color from raw Rodin via a SHRINKWRAP proxy so smoothed hull never misses rays!
    bake_proxy = low_obj.copy()
    bake_proxy.data = low_obj.data.copy()
    bpy.context.scene.collection.objects.link(bake_proxy)
    sw = bake_proxy.modifiers.new(name="ShrinkwrapToRodin", type="SHRINKWRAP")
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.target = high_obj
    sw.offset = 0.002
    bpy.ops.object.select_all(action="DESELECT")
    bake_proxy.select_set(True)
    bpy.context.view_layer.objects.active = bake_proxy
    bpy.ops.object.modifier_apply(modifier=sw.name)
    low_obj.hide_render = True

    img_albedo = make_img("BaseColor", "sRGB", float_buf=False)
    bkp = pai._source_socket_to_emit(high_obj, "Base Color")
    try:
        bake_s2a(bake_proxy, img_albedo, "EMIT", samples=4, cage=0.05, max_r=0.25)
    finally:
        pai._restore_emit_backups(bkp)
    bpy.data.objects.remove(bake_proxy, do_unlink=True)
    low_obj.hide_render = low_obj.hide_viewport = False

    # 2. Self-bake clean AO on the smoothed shell.
    img_ao = make_img("AO", "Non-Color", float_buf=False)
    bake_self(img_ao, "AO", samples=12)

    # 3. Self-bake 3D Object Position (float!) for razor-straight symmetrical panel lines.
    img_pos = make_img("PosTmp", "Non-Color", float_buf=True)
    geo_n = tree.nodes.new("ShaderNodeNewGeometry")
    emit_n = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(geo_n.outputs["Position"], emit_n.inputs["Color"])
    tree.links.new(emit_n.outputs["Emission"], out.inputs["Surface"])
    bake_self(img_pos, "EMIT", samples=1)
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tree.nodes.remove(geo_n)
    tree.nodes.remove(emit_n)

    # 4. Measure honest miss_pct -> dilate FIRST (eliminates 100% of black barcode stripes!) -> bilateral denoise.
    alb = pai._img_to_np(img_albedo)
    ao = pai._img_to_np(img_ao)
    pos = pai._img_to_np(img_pos)
    pos_xyz = pos[:, :, :3]
    valid = (np.abs(pos_xyz).sum(axis=2) > 1e-4)

    rgb_raw_pre = np.clip(alb[:, :, :3], 0.0, 1.0)
    raw_miss_pct = 100.0 * float(((rgb_raw_pre.sum(axis=2) < 0.004) & valid).mean())

    # Dilate missed & dark crease-shadowed ray hits at FULL 4K BEFORE any downsampling/filtering.
    rgb_filled = rgb_raw_pre.copy()
    raw_lum_pre = rgb_filled[:, :, 0] * 0.2126 + rgb_filled[:, :, 1] * 0.7152 + rgb_filled[:, :, 2] * 0.0722
    alb_miss = (raw_lum_pre < 0.038) & valid
    fill_ok = valid & ~alb_miss
    for _ in range(56):
        if not np.any(valid & ~fill_ok):
            break
        acc = np.zeros_like(rgb_filled)
        cnt = np.zeros(fill_ok.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sh_ok = np.roll(np.roll(fill_ok, dy, axis=0), dx, axis=1)
            sh_rgb = np.roll(np.roll(rgb_filled, dy, axis=0), dx, axis=1)
            acc += sh_rgb * sh_ok[:, :, None]
            cnt += sh_ok
        upd = valid & (~fill_ok) & (cnt > 0)
        if not np.any(upd):
            break
        rgb_filled[upd] = acc[upd] / cnt[upd, None]
        fill_ok[upd] = True
    still_miss = valid & ~fill_ok
    if np.any(still_miss):
        med = np.median(rgb_filled[fill_ok], axis=0) if np.any(fill_ok) else np.array([0.38, 0.24, 0.20], dtype=np.float32)
        rgb_filled[still_miss] = med

    # Dilate 8px outward across empty ~valid gutter margins so ::2 downsampling & mipmaps NEVER bleed black!
    margin_ok = valid.copy()
    for _ in range(8):
        acc = np.zeros_like(rgb_filled)
        cnt = np.zeros(margin_ok.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sh_ok = np.roll(np.roll(margin_ok, dy, axis=0), dx, axis=1)
            sh_rgb = np.roll(np.roll(rgb_filled, dy, axis=0), dx, axis=1)
            acc += sh_rgb * sh_ok[:, :, None]
            cnt += sh_ok
        upd = (~margin_ok) & (cnt > 0)
        if not np.any(upd):
            break
        rgb_filled[upd] = acc[upd] / cnt[upd, None]
        margin_ok[upd] = True

    # Bilateral denoise at 2048px on the 100%-filled image, then upsample cleanly back to 4096px.
    if tex_size >= 2048:
        ds = rgb_filled[::2, ::2, :]
        ds_f = _bilateral_denoise_rgb(ds, radius=3, sigma_spatial=2.4, sigma_color=0.075, passes=2)
        rgb_clean = np.repeat(np.repeat(ds_f, 2, axis=0), 2, axis=1)[:tex_size, :tex_size, :]
    else:
        rgb_clean = _bilateral_denoise_rgb(rgb_filled, radius=3, sigma_spatial=2.4, sigma_color=0.075, passes=2)

    # Linear-space luminance delighting (compresses Rodin's 8x baked overhead sun).
    lin = np.where(rgb_clean <= 0.04045, rgb_clean / 12.92, np.power((rgb_clean + 0.055) / 1.055, 2.4))
    raw_lum = lin[:, :, 0] * 0.2126 + lin[:, :, 1] * 0.7152 + lin[:, :, 2] * 0.0722
    t = np.clip((raw_lum - 0.006) / (0.035 - 0.006), 0.0, 1.0)
    lift_mask = t * t * (3.0 - 2.0 * t)
    target_lum = (raw_lum / (1.0 + raw_lum * 3.8)) * 0.92 + 0.025 * lift_mask
    scale = target_lum / np.maximum(raw_lum, 1e-4)
    graded_lin = np.clip(lin * scale[:, :, None], 0.0, 1.0)
    glum = (graded_lin[:, :, 0] * 0.2126 + graded_lin[:, :, 1] * 0.7152 + graded_lin[:, :, 2] * 0.0722)[:, :, None]
    graded_lin = np.clip(glum + (graded_lin - glum) * 1.24, 0.0, 1.0)

    # Synthesize crisp 3D-space CAD panel heightfield, grooves, plate variation, and micro-grain.
    height, groove, plate_tone, micro_grain = _synth_panel_maps(pos_xyz, valid)
    ao_clean = np.clip(ao[:, :, 0], 0.0, 1.0)
    if float(ao_clean.mean()) < 0.25:
        ao_clean = np.full_like(ao_clean, 0.90)
    # Darken inside razor-straight chamfered seams & modulate plate tones subtly.
    graded_lin = graded_lin * plate_tone[:, :, None] * (1.0 - 0.34 * groove[:, :, None]) * (0.90 + 0.10 * ao_clean[:, :, None])
    graded_srgb = np.where(
        graded_lin <= 0.0031308,
        graded_lin * 12.92,
        1.055 * np.power(np.clip(graded_lin, 0.0, 1.0), 1.0 / 2.4) - 0.055,
    )
    alb_out = alb.copy()
    alb_out[:, :, :3] = np.clip(graded_srgb, 0.0, 1.0)
    alb_out[:, :, 3] = 1.0
    pai._np_to_img(img_albedo, alb_out)
    miss_pct = 100.0 * float(((alb_out[:, :, :3].sum(axis=2) < 0.012) & valid).mean())

    # Dielectric painted armor vs metallic blue-teal carapace separation.
    cmax = rgb_clean.max(axis=2)
    cmin = rgb_clean.min(axis=2)
    sat = (cmax - cmin) / (cmax + 1e-4)
    lum = rgb_clean[:, :, 0] * 0.2126 + rgb_clean[:, :, 1] * 0.7152 + rgb_clean[:, :, 2] * 0.0722
    is_blue = (rgb_clean[:, :, 2] > rgb_clean[:, :, 0] + 0.05) & (sat > 0.16)
    is_metal_seam = groove > 0.55

    met = np.where(is_blue, 0.44, 0.04).astype(np.float32)
    met = np.where(sat <= 0.16, 0.72, met)
    met = np.where(is_metal_seam, np.maximum(met, 0.55), met)
    rgh = np.where(is_blue, 0.35, 0.47).astype(np.float32)
    rgh = np.where(sat <= 0.16, 0.30, rgh)
    rgh = np.clip(rgh + 0.06 * (micro_grain - 0.5) + 0.14 * groove, 0.16, 0.85)
    ao_orm = np.clip(ao_clean * (1.0 - 0.40 * groove), 0.15, 1.0)

    orm = np.ones_like(alb_out)
    orm[:, :, 0] = ao_orm
    orm[:, :, 1] = rgh
    orm[:, :, 2] = met
    img_orm = make_img("ORM", "Non-Color", float_buf=False)
    pai._np_to_img(img_orm, orm)

    # 5. Self-bake 100% clean MikkTSpace tangent-space NORMAL from the CAD panel height map!
    img_height = make_img("HeightTmp", "Non-Color", float_buf=False)
    h_rgba = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    h_rgba[:, :, 0] = h_rgba[:, :, 1] = h_rgba[:, :, 2] = height
    pai._np_to_img(img_height, h_rgba)

    tex_h = tree.nodes.new("ShaderNodeTexImage")
    tex_h.image = img_height
    uv_n = tree.nodes.new("ShaderNodeUVMap")
    uv_n.uv_map = "UVMap"
    bump_n = tree.nodes.new("ShaderNodeBump")
    bump_n.inputs["Strength"].default_value = 0.60
    bump_n.inputs["Distance"].default_value = 0.020
    tree.links.new(uv_n.outputs["UV"], tex_h.inputs["Vector"])
    tree.links.new(tex_h.outputs["Color"], bump_n.inputs["Height"])
    tree.links.new(bump_n.outputs["Normal"], bsdf.inputs["Normal"])

    img_normal = make_img("Normal", "Non-Color", float_buf=False)
    bake_self(img_normal, "NORMAL", samples=4)

    # Clean flat tangent normal on empty gutter pixels.
    nrm = pai._img_to_np(img_normal)
    nrm_sum = nrm[:, :, 0] + nrm[:, :, 1] + nrm[:, :, 2]
    nrm_miss = (nrm_sum < 0.05) | (nrm[:, :, 2] < 0.35)
    nrm[nrm_miss, 0] = 0.5
    nrm[nrm_miss, 1] = 0.5
    nrm[nrm_miss, 2] = 1.0
    pai._np_to_img(img_normal, nrm)

    print(
        f"Clean PBR authored: miss={miss_pct:.2f}% (raw_miss={raw_miss_pct:.2f}%), ao_mean={float(ao_orm.mean()):.3f}, "
        f"alb_mean={float(alb_out[:,:,:3].mean()):.3f}, groove_pct={100*float((groove>0.2).mean()):.2f}%"
    )

    bpy.data.materials.remove(tmp_mat)
    for tmp_img in (img_ao, img_pos, img_height):
        bpy.data.images.remove(tmp_img)

    final_mat = pai.wire_gltf_pbr_material(mat_name, img_albedo, img_orm, img_normal, tex_dir)
    low_obj.data.materials.clear()
    low_obj.data.materials.append(final_mat)
    return final_mat, miss_pct, raw_miss_pct


# ---------------------------------------------------------------------------
# Step 4: Precision CAD Hard-Surface Replacement Assemblies (Live Modifiers!)
# ---------------------------------------------------------------------------

def _box_unwrap_obj(obj):
    pai.ensure_single_uv_layer(obj, "UVMap")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")


def _new_mesh_obj(group, name, bm, mat, location=(0.0, 0.0, 0.0), smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = shipyard.link(group, name, mesh)
    obj.location = Vector(location)
    pai.apply_transforms(obj)
    obj.data.materials.append(mat)
    _box_unwrap_obj(obj)
    for poly in obj.data.polygons:
        poly.use_smooth = smooth
    return obj


def _add_live_bevel(obj, width=0.008, segments=2, angle_deg=32.0):
    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bev.angle_limit = radians(angle_deg)
    bev.harden_normals = False
    return bev


def _add_ring_tube(bm, center, x0, x1, r_outer, r_inner, segs=24):
    """Watertight hollow cylindrical cowling along the X axis."""
    cy, cz = center.y, center.z
    f_out = [bm.verts.new((x1, cy + r_outer * cos(2 * pi * i / segs), cz + r_outer * sin(2 * pi * i / segs))) for i in range(segs)]
    f_in = [bm.verts.new((x1, cy + r_inner * cos(2 * pi * i / segs), cz + r_inner * sin(2 * pi * i / segs))) for i in range(segs)]
    b_out = [bm.verts.new((x0, cy + r_outer * cos(2 * pi * i / segs), cz + r_outer * sin(2 * pi * i / segs))) for i in range(segs)]
    b_in = [bm.verts.new((x0, cy + r_inner * cos(2 * pi * i / segs), cz + r_inner * sin(2 * pi * i / segs))) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((b_out[i], b_out[j], f_out[j], f_out[i]))
        bm.faces.new((f_in[i], f_in[j], b_in[j], b_in[i]))
        bm.faces.new((f_out[i], f_out[j], f_in[j], f_in[i]))
        bm.faces.new((b_in[i], b_in[j], b_out[j], b_out[i]))


def _add_tube_path(bm, pts, radius, segs=8, cap=True):
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((0, 1, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * cos(2 * pi * j / segs) + v * sin(2 * pi * j / segs)) * radius) for j in range(segs)])
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if cap and rings:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))


def build_wingtip_turbine(lod0_group, lod1_group, label, side, mats):
    """Precision CAD wingtip turbine nacelle replacing Rodin's melted 76%-spike cylinders."""
    cx, cy, cz = -5.00, side * 7.02, -0.60
    ctr = Vector((cx, cy, cz))

    # 1. Blue-teal armored forward & rear cowlings + pylon collar joining |y|=5.82 flush
    bm_body = bmesh.new()
    # Forward intake shroud
    _add_ring_tube(bm_body, ctr, cx + 0.28, cx + 1.68, 1.00, 0.72, segs=24)
    # Rear exhaust shroud
    _add_ring_tube(bm_body, ctr, cx - 1.72, cx - 0.56, 0.96, 0.68, segs=24)
    # Upper & lower beveled clamp straps spanning the exposed cooling core
    for sz_off in (0.94, -0.94):
        bmesh.ops.create_cube(
            bm_body, size=1.0,
            matrix=(
                Matrix.Translation((cx - 0.14, cy, cz + sz_off))
                @ Matrix.Scale(1.20, 4, (1, 0, 0))
                @ Matrix.Scale(0.76, 4, (0, 1, 0))
                @ Matrix.Scale(0.24, 4, (0, 0, 1))
            ),
        )
    # Outboard aerodynamic pod fairing
    bmesh.ops.create_cube(
        bm_body, size=1.0,
        matrix=(
            Matrix.Translation((cx - 0.08, cy + side * 0.98, cz))
            @ Matrix.Scale(2.30, 4, (1, 0, 0))
            @ Matrix.Scale(0.32, 4, (0, 1, 0))
            @ Matrix.Scale(0.42, 4, (0, 0, 1))
        ),
    )
    # Inboard pylon clamp bridging cleanly into the amputated wingtip at |y|=5.82
    bmesh.ops.create_cube(
        bm_body, size=1.0,
        matrix=(
            Matrix.Translation((cx + 0.02, side * 6.08, cz + 0.02))
            @ Matrix.Scale(2.42, 4, (1, 0, 0))
            @ Matrix.Scale(0.84, 4, (0, 1, 0))
            @ Matrix.Scale(0.78, 4, (0, 0, 1))
        ),
    )
    # Center aerodynamic spinner nose cone
    bmesh.ops.create_cone(
        bm_body, cap_ends=True, cap_tris=True, segments=16,
        radius1=0.28, radius2=0.06, depth=0.66,
        matrix=Matrix.Translation((cx + 1.30, cy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
    )
    body_obj = _new_mesh_obj(lod0_group, f"L0_WingTurbineBody_{label}", bm_body, mats["blue_armor"], smooth=True)
    _add_live_bevel(body_obj, width=0.018, segments=2, angle_deg=35.0)

    # 2. Dark recessed inner intake/exhaust core (ends BEHIND the 20 fan blades so blades stay crisp!)
    bm_core = bmesh.new()
    bmesh.ops.create_cone(
        bm_core, cap_ends=True, cap_tris=True, segments=20,
        radius1=0.74, radius2=0.74, depth=2.14,
        matrix=Matrix.Translation((cx - 0.22, cy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
    )
    _new_mesh_obj(lod0_group, f"L0_WingTurbineCore_{label}", bm_core, mats["dark_cavity"], smooth=True)

    # 3. 20 precision radial intake fan blades clearly visible around the spinner cone
    bm_fan = bmesh.new()
    for i in range(20):
        ang = 2.0 * pi * i / 20.0
        m = (
            Matrix.Translation((cx + 1.18, cy + cos(ang) * 0.49, cz + sin(ang) * 0.49))
            @ Matrix.Rotation(ang, 4, "X")
            @ Matrix.Rotation(radians(28.0), 4, "Y")
            @ Matrix.Scale(0.22, 4, (1, 0, 0))
            @ Matrix.Scale(0.46, 4, (0, 1, 0))
            @ Matrix.Scale(0.036, 4, (0, 0, 1))
        )
        bmesh.ops.create_cube(bm_fan, size=1.0, matrix=m)
    _new_mesh_obj(lod0_group, f"L0_WingTurbineFan_{label}", bm_fan, mats["gunmetal"], smooth=False)

    # 4. Mid-section warm-bronze cooling ribs (live BEVEL + ARRAY!)
    bm_rib = bmesh.new()
    bmesh.ops.create_cube(
        bm_rib, size=1.0,
        matrix=(
            Matrix.Translation((cx - 0.46, cy, cz))
            @ Matrix.Scale(0.055, 4, (1, 0, 0))
            @ Matrix.Scale(1.74, 4, (0, 1, 0))
            @ Matrix.Scale(1.66, 4, (0, 0, 1))
        ),
    )
    # Trim rib into a crisp ring slice instead of solid block
    bm_rib.clear()
    _add_ring_tube(bm_rib, ctr, cx - 0.48, cx - 0.42, 0.88, 0.72, segs=20)
    ribs_obj = _new_mesh_obj(lod0_group, f"L0_WingTurbineRibs_{label}", bm_rib, mats["bronze_core"], smooth=True)
    _add_live_bevel(ribs_obj, width=0.005, segments=1, angle_deg=35.0)
    arr = ribs_obj.modifiers.new(name="Array_Ribs", type="ARRAY")
    arr.count = 6
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displace = (0.125, 0.0, 0.0)

    # 5. Glowing emerald navigation light strips on outboard pod
    bm_nav = bmesh.new()
    bmesh.ops.create_cube(
        bm_nav, size=1.0,
        matrix=(
            Matrix.Translation((cx + 0.16, cy + side * 1.13, cz + 0.02))
            @ Matrix.Scale(0.55, 4, (1, 0, 0))
            @ Matrix.Scale(0.04, 4, (0, 1, 0))
            @ Matrix.Scale(0.10, 4, (0, 0, 1))
        ),
    )
    _new_mesh_obj(lod0_group, f"L0_WingTurbineNav_{label}", bm_nav, mats["hud_green"], smooth=False)

    # 6. Recessed glowing cyan thruster core inside dark rear exhaust tube
    bm_glow = bmesh.new()
    bmesh.ops.create_cone(
        bm_glow, cap_ends=True, cap_tris=True, segments=18,
        radius1=0.46, radius2=0.40, depth=0.10,
        matrix=Matrix.Translation((cx - 1.44, cy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
    )
    _new_mesh_obj(lod0_group, f"L0_WingTurbineGlow_{label}", bm_glow, mats["cyan_glow"], smooth=False)

    # Low-poly LOD1 proxy
    bm_l1 = bmesh.new()
    bmesh.ops.create_cone(
        bm_l1, cap_ends=True, cap_tris=True, segments=12,
        radius1=0.98, radius2=0.94, depth=3.40,
        matrix=Matrix.Translation(ctr) @ Matrix.Rotation(radians(90.0), 4, "Y"),
    )
    _new_mesh_obj(lod1_group, f"L1_WingTurbine_{label}", bm_l1, mats["blue_armor"], smooth=True)
    return Vector((cx - 1.76, cy, cz))


def build_rear_core_engine(lod0_group, lod1_group, label, side, mats):
    """Stepped beveled rear core thruster replacing Rodin's melted exhaust cones."""
    cx, cy, cz = -7.24, side * 1.04, -0.04
    ctr = Vector((cx, cy, cz))

    bm_body = bmesh.new()
    # Outer blue-teal stepped cowling
    _add_ring_tube(bm_body, ctr, cx - 0.72, cx + 0.76, 0.84, 0.62, segs=24)
    # Rear inner nozzle lip
    _add_ring_tube(bm_body, ctr, cx - 0.84, cx - 0.52, 0.74, 0.56, segs=24)
    body_obj = _new_mesh_obj(lod0_group, f"L0_RearEngineBody_{label}", bm_body, mats["blue_armor"], smooth=True)
    _add_live_bevel(body_obj, width=0.018, segments=2, angle_deg=35.0)

    # Brushed gunmetal mounting flange & cooling collar
    bm_col = bmesh.new()
    _add_ring_tube(bm_col, ctr, cx + 0.42, cx + 0.72, 0.90, 0.74, segs=24)
    _add_ring_tube(bm_col, ctr, cx - 0.12, cx + 0.10, 0.88, 0.72, segs=24)
    col_obj = _new_mesh_obj(lod0_group, f"L0_RearEngineCollar_{label}", bm_col, mats["gunmetal"], smooth=True)
    _add_live_bevel(col_obj, width=0.010, segments=2, angle_deg=35.0)

    # Deep dark recessed exhaust chamber
    bm_dk = bmesh.new()
    bmesh.ops.create_cone(
        bm_dk, cap_ends=True, cap_tris=True, segments=20,
        radius1=0.58, radius2=0.58, depth=1.12,
        matrix=Matrix.Translation((cx + 0.14, cy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
    )
    _new_mesh_obj(lod0_group, f"L0_RearEngineCore_{label}", bm_dk, mats["dark_cavity"], smooth=True)

    # Recessed glowing cyan thruster emitter (in front of dark cylinder) + central dark turbine cone
    bm_gl = bmesh.new()
    bmesh.ops.create_cone(
        bm_gl, cap_ends=True, cap_tris=True, segments=18,
        radius1=0.48, radius2=0.42, depth=0.08,
        matrix=Matrix.Translation((cx - 0.46, cy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
    )
    _new_mesh_obj(lod0_group, f"L0_RearEngineGlow_{label}", bm_gl, mats["cyan_glow"], smooth=False)

    bm_sp = bmesh.new()
    bmesh.ops.create_cone(
        bm_sp, cap_ends=True, cap_tris=True, segments=14,
        radius1=0.19, radius2=0.04, depth=0.32,
        matrix=Matrix.Translation((cx - 0.58, cy, cz)) @ Matrix.Rotation(radians(-90.0), 4, "Y"),
    )
    _new_mesh_obj(lod0_group, f"L0_RearEngineCone_{label}", bm_sp, mats["gunmetal"], smooth=True)

    bm_l1 = bmesh.new()
    bmesh.ops.create_cone(
        bm_l1, cap_ends=True, cap_tris=True, segments=10,
        radius1=0.82, radius2=0.72, depth=1.52,
        matrix=Matrix.Translation(ctr) @ Matrix.Rotation(radians(90.0), 4, "Y"),
    )
    _new_mesh_obj(lod1_group, f"L1_RearEngine_{label}", bm_l1, mats["blue_armor"], smooth=True)


def build_rear_louvers_and_lower_box(lod0_group, lod1_group, mats):
    """Crisp flanking cooling louver vents (live ARRAY) + clean lower center exhaust housing."""
    for label, side in (("L", 1.0), ("R", -1.0)):
        rot = Euler((0.0, 0.0, radians(side * -18.0)), "XYZ").to_matrix().to_4x4()
        pos = Vector((-6.14, side * 2.52, 0.01))

        bm_bk = bmesh.new()
        bmesh.ops.create_cube(
            bm_bk, size=1.0,
            matrix=Matrix.Translation(pos) @ rot @ Matrix.Scale(0.32, 4, (1, 0, 0)) @ Matrix.Scale(0.84, 4, (0, 1, 0)) @ Matrix.Scale(0.58, 4, (0, 0, 1)),
        )
        _new_mesh_obj(lod0_group, f"L0_RearVentBack_{label}", bm_bk, mats["dark_cavity"], smooth=False)

        bm_sl = bmesh.new()
        bmesh.ops.create_cube(
            bm_sl, size=1.0,
            matrix=Matrix.Translation(pos + Vector((-0.14, -0.30, 0.0))) @ rot @ Matrix.Scale(0.18, 4, (1, 0, 0)) @ Matrix.Scale(0.032, 4, (0, 1, 0)) @ Matrix.Scale(0.52, 4, (0, 0, 1)),
        )
        slats = _new_mesh_obj(lod0_group, f"L0_RearVentSlats_{label}", bm_sl, mats["gunmetal"], smooth=True)
        _add_live_bevel(slats, width=0.004, segments=1, angle_deg=35.0)
        arr = slats.modifiers.new(name="Array_Louvers", type="ARRAY")
        arr.count = 7
        arr.use_relative_offset = False
        arr.use_constant_offset = True
        arr.constant_offset_displace = (0.0, 0.098, 0.0)

    # Lower center thruster box bezel + recessed dark slot
    bm_lb = bmesh.new()
    bmesh.ops.create_cube(
        bm_lb, size=1.0,
        matrix=Matrix.Translation((-6.70, 0.0, -1.04)) @ Matrix.Scale(0.92, 4, (1, 0, 0)) @ Matrix.Scale(1.06, 4, (0, 1, 0)) @ Matrix.Scale(0.56, 4, (0, 0, 1)),
    )
    lb = _new_mesh_obj(lod0_group, "L0_RearLowerBox", bm_lb, mats["blue_armor"], smooth=True)
    _add_live_bevel(lb, width=0.035, segments=2, angle_deg=35.0)

    bm_lbc = bmesh.new()
    bmesh.ops.create_cube(
        bm_lbc, size=1.0,
        matrix=Matrix.Translation((-7.12, 0.0, -1.04)) @ Matrix.Scale(0.14, 4, (1, 0, 0)) @ Matrix.Scale(0.76, 4, (0, 1, 0)) @ Matrix.Scale(0.32, 4, (0, 0, 1)),
    )
    _new_mesh_obj(lod0_group, "L0_RearLowerCavity", bm_lbc, mats["dark_cavity"], smooth=False)


def build_nose_bezel_and_grille(lod0_group, lod1_group, mats):
    """Crisp beveled oval purple shroud + dark backing + live BEVEL/ARRAY 5-slat horizontal grille."""
    # Clean beveled purple intake rim replacing Rodin's blobby uneven ring
    bm_rim = bmesh.new()
    cx, cy, cz = 3.30, 0.0, 0.18
    segs = 28
    def stadium(rx, ry, rz, x_pos):
        pts = []
        for i in range(segs):
            a = 2.0 * pi * i / segs
            # Superellipse n=2.8 gives crisp aerospace stadium nose mouth
            ca, sa = cos(a), sin(a)
            py = cy + ry * (abs(ca) ** 0.72) * (1.0 if ca >= 0 else -1.0)
            pz = cz + rz * (abs(sa) ** 0.72) * (1.0 if sa >= 0 else -1.0)
            pts.append(bm_rim.verts.new((x_pos, py, pz)))
        return pts
    f_out = stadium(0.0, 0.76, 0.47, cx + 0.36)
    f_in = stadium(0.0, 0.46, 0.26, cx + 0.36)
    b_out = stadium(0.0, 0.84, 0.54, cx - 0.22)
    b_in = stadium(0.0, 0.46, 0.26, cx - 0.22)
    for i in range(segs):
        j = (i + 1) % segs
        bm_rim.faces.new((b_out[i], b_out[j], f_out[j], f_out[i]))
        bm_rim.faces.new((f_in[i], f_in[j], b_in[j], b_in[i]))
        bm_rim.faces.new((f_out[i], f_out[j], f_in[j], f_in[i]))
        bm_rim.faces.new((b_in[i], b_in[j], b_out[j], b_out[i]))
    rim_obj = _new_mesh_obj(lod0_group, "L0_NoseRim", bm_rim, mats["purple_armor"], smooth=True)
    _add_live_bevel(rim_obj, width=0.022, segments=2, angle_deg=35.0)

    # Dark interior backing plate sealing cavity cleanly
    bm_back = bmesh.new()
    bmesh.ops.create_cube(
        bm_back, size=1.0,
        matrix=Matrix.Translation((cx + 0.02, 0.0, cz)) @ Matrix.Scale(0.14, 4, (1, 0, 0)) @ Matrix.Scale(0.86, 4, (0, 1, 0)) @ Matrix.Scale(0.50, 4, (0, 0, 1)),
    )
    _new_mesh_obj(lod0_group, "L0_NoseGrille_Back", bm_back, mats["dark_cavity"], smooth=False)

    # Single beveled horizontal slat with live ARRAY (count=5)
    bm_slat = bmesh.new()
    bmesh.ops.create_cube(
        bm_slat, size=1.0,
        matrix=Matrix.Translation((cx + 0.20, 0.0, cz - 0.15)) @ Matrix.Scale(0.24, 4, (1, 0, 0)) @ Matrix.Scale(0.82, 4, (0, 1, 0)) @ Matrix.Scale(0.024, 4, (0, 0, 1)),
    )
    slats = _new_mesh_obj(lod0_group, "L0_NoseGrille_Slats", bm_slat, mats["gunmetal"], smooth=True)
    _add_live_bevel(slats, width=0.004, segments=2, angle_deg=30.0)
    arr = slats.modifiers.new(name="Array_Slats", type="ARRAY")
    arr.count = 5
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displace = (0.0, 0.0, 0.075)

    bm_l1 = bmesh.new()
    bmesh.ops.create_cube(
        bm_l1, size=1.0,
        matrix=Matrix.Translation((cx + 0.12, 0.0, cz)) @ Matrix.Scale(0.36, 4, (1, 0, 0)) @ Matrix.Scale(1.30, 4, (0, 1, 0)) @ Matrix.Scale(0.82, 4, (0, 0, 1)),
    )
    _new_mesh_obj(lod1_group, "L1_NoseGrille", bm_l1, mats["purple_armor"], smooth=True)


def build_side_pod_cannon(lod0_group, lod1_group, label, side, mats):
    """Smooth sculpted crimson armored pod cowl + violet bezel + stepped twin gunmetal barrels."""
    cx, cy, cz = 4.58, side * 2.46, -0.30

    # 1. Precision crimson armored pod housing replacing Rodin's dented grey-patched dome!
    bm_cowl = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cowl, u_segments=24, v_segments=14, radius=1.0)
    for v in bm_cowl.verts:
        # Flatten the front face cleanly for the recessed cannon bay & lengthen rear tail into wing.
        vx = v.co.x
        vy = v.co.y
        vz = v.co.z
        if vx > 0.35:
            vx = 0.35 + (vx - 0.35) * 0.22
        if vx < 0.0:
            vx *= 1.85
        v.co = Vector((cx - 0.42 + vx * 0.96, cy + vy * 0.66, cz + vz * 0.56))
    cowl_obj = _new_mesh_obj(lod0_group, f"L0_WeaponCowl_{label}", bm_cowl, mats["crimson_armor"], smooth=True)

    # Dark recessed interior weapon bay
    bm_back = bmesh.new()
    bmesh.ops.create_cube(
        bm_back, size=1.0,
        matrix=Matrix.Translation((cx + 0.06, cy, cz)) @ Matrix.Scale(0.28, 4, (1, 0, 0)) @ Matrix.Scale(0.80, 4, (0, 1, 0)) @ Matrix.Scale(0.42, 4, (0, 0, 1)),
    )
    _new_mesh_obj(lod0_group, f"L0_WeaponBack_{label}", bm_back, mats["dark_cavity"], smooth=False)

    # Twin stepped beveled barrels
    bm_gun = bmesh.new()
    for dy in (-0.155, 0.155):
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=14,
            radius1=0.088, radius2=0.082, depth=0.40,
            matrix=Matrix.Translation((cx + 0.34, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=14,
            radius1=0.068, radius2=0.052, depth=0.98,
            matrix=Matrix.Translation((cx + 0.90, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=14,
            radius1=0.080, radius2=0.080, depth=0.14,
            matrix=Matrix.Translation((cx + 0.80, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=14,
            radius1=0.072, radius2=0.062, depth=0.12,
            matrix=Matrix.Translation((cx + 1.38, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
    pod_obj = _new_mesh_obj(lod0_group, f"L0_WeaponPod_{label}", bm_gun, mats["gunmetal"], smooth=True)
    _add_live_bevel(pod_obj, width=0.005, segments=1, angle_deg=35.0)

    # Beveled violet glowing collar framing the pod mouth
    bm_vio = bmesh.new()
    for sx, sy, sz, tx, ty, tz in (
        (0.06, 0.84, 0.036, cx + 0.16, cy, cz + 0.214),
        (0.06, 0.84, 0.036, cx + 0.16, cy, cz - 0.214),
        (0.06, 0.036, 0.44, cx + 0.16, cy + 0.405, cz),
        (0.06, 0.036, 0.44, cx + 0.16, cy - 0.405, cz),
    ):
        bmesh.ops.create_cube(
            bm_vio, size=1.0,
            matrix=Matrix.Translation((tx, ty, tz)) @ Matrix.Scale(sx, 4, (1, 0, 0)) @ Matrix.Scale(sy, 4, (0, 1, 0)) @ Matrix.Scale(sz, 4, (0, 0, 1)),
        )
    vio_obj = _new_mesh_obj(lod0_group, f"L0_WeaponAccent_{label}", bm_vio, mats["violet_glow"], smooth=True)
    _add_live_bevel(vio_obj, width=0.004, segments=1, angle_deg=35.0)

    # Glowing cyan plasma muzzle bores
    bm_cya = bmesh.new()
    for dy in (-0.155, 0.155):
        bmesh.ops.create_cone(
            bm_cya, cap_ends=True, cap_tris=True, segments=12,
            radius1=0.052, radius2=0.046, depth=0.10,
            matrix=Matrix.Translation((cx + 1.46, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
    _new_mesh_obj(lod0_group, f"L0_WeaponMuzzle_{label}", bm_cya, mats["cyan_glow"], smooth=False)

    bm_l1 = bmesh.new()
    bmesh.ops.create_cube(
        bm_l1, size=1.0,
        matrix=Matrix.Translation((cx - 0.40, cy, cz)) @ Matrix.Scale(1.85, 4, (1, 0, 0)) @ Matrix.Scale(1.16, 4, (0, 1, 0)) @ Matrix.Scale(0.95, 4, (0, 0, 1)),
    )
    for dy in (-0.155, 0.155):
        bmesh.ops.create_cone(
            bm_l1, cap_ends=True, cap_tris=True, segments=8,
            radius1=0.072, radius2=0.052, depth=1.32,
            matrix=Matrix.Translation((cx + 0.78, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
    _new_mesh_obj(lod1_group, f"L1_WeaponPod_{label}", bm_l1, mats["crimson_armor"], smooth=True)
    return cowl_obj, Vector((cx + 1.54, cy, cz))


def build_cockpit_assembly(lod0_group, lod1_group, mats):
    """Smooth flush curved collar (ZERO jagged teeth/rear gap!) + emerald glass dome + HUD."""
    cx, cy, cz_base = 1.88, 0.0, 0.90
    rx, ry, rz = 1.00, 0.62, 0.76

    # 1. Flush beveled blue-teal cockpit collar bridging rear carapace cleanly around the glass sill
    bm_col = bmesh.new()
    segs = 32
    def oval_ring(rx_o, ry_o, z_fn):
        pts = []
        for i in range(segs):
            a = 2.0 * pi * i / segs
            ca, sa = cos(a), sin(a)
            px = cx + rx_o * ca
            py = cy + ry_o * sa
            pts.append(bm_col.verts.new((px, py, z_fn(ca))))
        return pts
    # Sloped rear rise completely seats over the entire cut edge & seals rear notch cleanly.
    def oval_ring_rear_ext(base_rx, base_ry, z_fn, rear_ext=0.0):
        pts = []
        for i in range(segs):
            a = 2.0 * pi * i / segs
            ca, sa = cos(a), sin(a)
            rx_eff = base_rx + max(0.0, -ca) * rear_ext
            px = cx + rx_eff * ca
            py = cy + base_ry * sa
            pts.append(bm_col.verts.new((px, py, z_fn(ca))))
        return pts
    z_top = lambda ca: cz_base + 0.18 + max(0.0, -ca) * 0.62
    z_bot = lambda ca: cz_base - 0.42
    out_t = oval_ring_rear_ext(rx + 0.36, ry + 0.32, z_top, rear_ext=0.22)
    in_t = oval_ring_rear_ext(rx - 0.06, ry - 0.06, lambda ca: z_top(ca) - 0.06, rear_ext=0.0)
    out_b = oval_ring_rear_ext(rx + 0.42, ry + 0.38, z_bot, rear_ext=0.22)
    in_b = oval_ring_rear_ext(rx - 0.06, ry - 0.06, z_bot, rear_ext=0.0)
    for i in range(segs):
        j = (i + 1) % segs
        bm_col.faces.new((out_b[i], out_b[j], out_t[j], out_t[i]))
        bm_col.faces.new((in_t[i], in_t[j], in_b[j], in_b[i]))
        bm_col.faces.new((out_t[i], out_t[j], in_t[j], in_t[i]))
        bm_col.faces.new((in_b[i], in_b[j], out_b[j], out_b[i]))
    collar_obj = _new_mesh_obj(lod0_group, "L0_Cockpit_Collar", bm_col, mats["blue_armor"], smooth=True)
    _add_live_bevel(collar_obj, width=0.025, segments=2, angle_deg=35.0)

    # 2. Dark watertight cockpit interior tub & headrest
    bm_tub = bmesh.new()
    bmesh.ops.create_cube(
        bm_tub, size=1.0,
        matrix=Matrix.Translation((cx, cy, cz_base - 0.12)) @ Matrix.Scale(rx * 1.92, 4, (1, 0, 0)) @ Matrix.Scale(ry * 1.85, 4, (0, 1, 0)) @ Matrix.Scale(0.28, 4, (0, 0, 1)),
    )
    bmesh.ops.create_cube(
        bm_tub, size=1.0,
        matrix=Matrix.Translation((cx - 0.32, cy, cz_base + 0.16)) @ Matrix.Rotation(radians(-14.0), 4, "Y") @ Matrix.Scale(0.20, 4, (1, 0, 0)) @ Matrix.Scale(0.36, 4, (0, 1, 0)) @ Matrix.Scale(0.42, 4, (0, 0, 1)),
    )
    _new_mesh_obj(lod0_group, "L0_Cockpit_Tub", bm_tub, mats["dark_cavity"], smooth=False)

    # 3. Clean emerald HUD console & side avionics strips
    bm_hud = bmesh.new()
    bmesh.ops.create_cube(
        bm_hud, size=1.0,
        matrix=Matrix.Translation((cx + 0.36, cy, cz_base + 0.24)) @ Matrix.Rotation(radians(-22.0), 4, "Y") @ Matrix.Scale(0.04, 4, (1, 0, 0)) @ Matrix.Scale(0.44, 4, (0, 1, 0)) @ Matrix.Scale(0.20, 4, (0, 0, 1)),
    )
    for sy in (-0.34, 0.34):
        bmesh.ops.create_cube(
            bm_hud, size=1.0,
            matrix=Matrix.Translation((cx + 0.04, sy, cz_base + 0.14)) @ Matrix.Scale(0.56, 4, (1, 0, 0)) @ Matrix.Scale(0.07, 4, (0, 1, 0)) @ Matrix.Scale(0.035, 4, (0, 0, 1)),
        )
    _new_mesh_obj(lod0_group, "L0_Cockpit_HUD", bm_hud, mats["hud_green"], smooth=False)

    # 4. Smooth emerald tinted glass dome
    bm_g = bmesh.new()
    u_segs, v_segs = 32, 12
    rings = []
    for iv in range(v_segs):
        phi = (pi * 0.49) * (iv / float(v_segs))
        ring = [
            bm_g.verts.new((
                cx + rx * cos(phi) * cos(2.0 * pi * iu / u_segs),
                cy + ry * cos(phi) * sin(2.0 * pi * iu / u_segs),
                cz_base + rz * sin(phi),
            ))
            for iu in range(u_segs)
        ]
        rings.append(ring)
    apex = bm_g.verts.new((cx, cy, cz_base + rz))
    for iv in range(v_segs - 1):
        r0, r1 = rings[iv], rings[iv + 1]
        for iu in range(u_segs):
            jn = (iu + 1) % u_segs
            bm_g.faces.new((r0[iu], r0[jn], r1[jn], r1[iu]))
    for iu in range(u_segs):
        jn = (iu + 1) % u_segs
        bm_g.faces.new((rings[-1][iu], rings[-1][jn], apex))
    bm_g.faces.new(tuple(reversed(rings[0])))
    _new_mesh_obj(lod0_group, "L0_Cockpit_Glass", bm_g, mats["glass_emerald"], smooth=True)

    # 5. Clean metallic teal multi-pane canopy frame hugging the dome rim
    bm_f = bmesh.new()
    pad = 0.016
    thick = 0.028
    sill = [
        Vector((cx + (rx + pad) * cos(2 * pi * i / 32), cy + (ry + pad) * sin(2 * pi * i / 32), cz_base + 0.04 + max(0.0, -cos(2 * pi * i / 32)) * 0.34))
        for i in range(33)
    ]
    _add_tube_path(bm_f, sill, thick * 1.25, segs=8, cap=False)
    spine = [Vector((cx + (rx + pad) * cos(a), cy, cz_base + (rz + pad) * sin(a))) for a in [pi * (i / 20.0) for i in range(21)]]
    _add_tube_path(bm_f, spine, thick * 0.90, segs=8, cap=True)
    for xf in (-0.34, 0.34):
        ax = cx + xf * rx
        syz = sqrt(max(0.05, 1.0 - xf * xf))
        arch = [Vector((ax, cy + (ry + pad) * syz * cos(a), cz_base + (rz + pad) * syz * sin(a))) for a in [pi * (i / 18.0) for i in range(19)]]
        _add_tube_path(bm_f, arch, thick * 0.85, segs=8, cap=True)
    _new_mesh_obj(lod0_group, "L0_Cockpit_Frame", bm_f, mats["teal_frame"], smooth=True)

    # Low-poly LOD1 canopy proxy
    bm_l1 = bmesh.new()
    bmesh.ops.create_cube(
        bm_l1, size=1.0,
        matrix=Matrix.Translation((cx, cy, cz_base + rz * 0.44)) @ Matrix.Scale(rx * 1.95, 4, (1, 0, 0)) @ Matrix.Scale(ry * 1.90, 4, (0, 1, 0)) @ Matrix.Scale(rz * 0.92, 4, (0, 0, 1)),
    )
    bmesh.ops.bevel(bm_l1, geom=bm_l1.edges[:], offset=0.14, segments=2, affect="EDGES", clamp_overlap=True)
    _new_mesh_obj(lod1_group, "L1_Cockpit", bm_l1, mats["blue_armor"], smooth=True)


def build_dorsal_spine(lod0_group, spine_pts, mats):
    """Beveled brushed-alloy dorsal channel + soft glowing rose-white core + flanking hydraulic pipes."""
    # Channel core hugging exact smooth quadratic spine curve (sunk slightly so zero floating gap!)
    glow_pts = [Vector((x, 0.0, z - 0.015)) for x, z in spine_pts]
    bm_gl = bmesh.new()
    _add_tube_path(bm_gl, glow_pts, 0.11, segs=12, cap=True)
    _new_mesh_obj(lod0_group, "L0_DorsalSpine_Glow", bm_gl, mats["spine_glow"], smooth=True)

    # Twin flanking metallic hydraulic conduit pipes
    bm_pipes = bmesh.new()
    for sy in (-0.34, 0.34):
        pts = [Vector((x, sy, z - 0.03)) for x, z in spine_pts]
        _add_tube_path(bm_pipes, pts, 0.065, segs=10, cap=True)
    _new_mesh_obj(lod0_group, "L0_DorsalPipes", bm_pipes, mats["gunmetal"], smooth=True)


def build_vesper_sockets(sockets_group, wing_l, wing_r, weapon_l, weapon_r):
    near, _ = build_pair("vesper")
    overrides = {
        "Engine_Core": Vector((-8.06, 0.0, -0.04)),
        "Engine_Wing_L": wing_l,
        "Engine_Wing_R": wing_r,
        "Weapon_Tusk_L": weapon_l,
        "Weapon_Tusk_R": weapon_r,
    }
    for mount in near.mounts:
        pos = overrides.get(mount.name, Vector(mount.position))
        obj = shipyard.link(sockets_group, mount.name, None)
        obj.location = pos
        obj.rotation_euler.z = radians(mount.yaw)
        obj.empty_display_type = "ARROWS"
        obj.empty_display_size = near.length * 0.045
        obj.show_name = True
        obj.show_in_front = True


def _apply_all_modifiers_in_group(group):
    for obj in list(group.all_objects):
        if obj.type != "MESH":
            continue
        if obj.modifiers:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            for mod in list(obj.modifiers):
                bpy.ops.object.modifier_apply(modifier=mod.name)
            if not obj.name.startswith("L0_Hull_"):
                _box_unwrap_obj(obj)
            else:
                pai.ensure_single_uv_layer(obj, "UVMap")
        if obj.name.startswith("L0_Cockpit_Glass"):
            crease = 72.0
        elif obj.name.startswith("L0_Hull_"):
            crease = 38.0
        elif obj.name.startswith("L0_WeaponCowl_") or obj.name.startswith("L0_Cockpit_Collar"):
            crease = 55.0
        else:
            crease = 36.0
        pai.apply_hard_surface_normals(obj, crease_angle_deg=crease)


def main():
    if not bpy.app.background:
        raise RuntimeError("Run refine_rodin_vesper.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "ai_ships" / "vesper")
    parser.add_argument("--tex-size", type=int, default=4096)
    parser.add_argument("--target-tris", type=int, default=18000, help="Target tris for clean shell hull only")
    parser.add_argument("--lod1-tris", type=int, default=4800)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_dir = out_dir / "textures"
    fbx_path = args.input.resolve()
    if not fbx_path.is_file():
        raise FileNotFoundError(f"Missing Rodin FBX: {fbx_path}")

    scene = pai.clear_scene()
    scene["ship_key"] = "vesper"
    scene["ai_pipeline"] = True
    scene["source_glb"] = str(fbx_path)
    scene["used_native_fast_path"] = False

    design = DESIGNS["vesper"]
    asset = f"SM_{design.faction}_Vesper"

    high_obj = import_rodin_fbx(fbx_path, target_length_m=design.length_m, yaw_deg=90.0)
    pai.bisect_half(high_obj, mirror_side="pos")
    pai.apply_mirror(high_obj, merge_thresh=0.002, offset_u=0.0)

    lod0_group = shipyard.collection("LOD0", scene.collection)
    lod1_group = shipyard.collection("LOD1", scene.collection)
    sockets_group = shipyard.collection("Sockets", scene.collection)
    coll_group = shipyard.collection("Collision", scene.collection)

    # 1. Start from symmetrical Rodin blockout -> amputate ALL melted mechanical sub-assemblies.
    lod0_obj = shipyard.link(lod0_group, "L0_Hull_Vesper", high_obj.data.copy())
    pai.bisect_half(lod0_obj, mirror_side="pos")
    pai.decimate_clean(lod0_obj, 22000, delimit_uv=False)
    pai.apply_mirror(lod0_obj, merge_thresh=0.002, offset_u=0.0)
    amputate_melted_assemblies(lod0_obj)

    # 2. True Path A shell polish: isotropic Voxel Remesh + heavy Smooth & volume-preserving Laplacian.
    remesh_and_smooth_shell(lod0_obj, voxel_size=0.032, smooth_iters=28, laplacian_iters=10)

    # 3. Bisect -> decimate clean shell -> ABF grid UV unwrap (~60%+ cov, 2x density) -> mirror.
    pai.bisect_half(lod0_obj, mirror_side="pos")
    pai.decimate_clean(lod0_obj, args.target_tris // 2, delimit_uv=False)
    pai.chart_cluster_unwrap(
        lod0_obj,
        smooth_passes=4,
        min_island_faces=35,
        pack_margin=0.0015,
        x_cuts=(-3.5, 0.0, 3.0),
        y_cuts=(2.0, 4.2),
        method="ANGLE_BASED",
        rotate_method="ANY",
    )
    pai.apply_mirror(lod0_obj, merge_thresh=0.002, offset_u=0.0)
    pai.shift_half_udim(lod0_obj, +1.0)
    pai.apply_hard_surface_normals(lod0_obj, crease_angle_deg=38.0)

    spine_pts = sample_spine_z(lod0_obj, (-5.8, -5.0, -4.1, -3.2, -2.3, -1.5, -0.85))

    for poly in high_obj.data.polygons:
        poly.use_smooth = True
    high_obj.data.update()

    for g in (lod1_group, sockets_group, coll_group):
        g.hide_render = g.hide_viewport = True

    # 4. Bake ONLY albedo from Rodin, scrub wobbly AI grooves, delight, and author 3D-space CAD panel normal!
    mat_pbr, bake_miss_pct, raw_bake_miss_pct = calibrate_and_author_vesper_pbr(high_obj, lod0_obj, "M_Vesper_PBR", tex_dir, tex_size=args.tex_size)
    pai.shift_half_udim(lod0_obj, -1.0)
    bpy.data.objects.remove(high_obj, do_unlink=True)

    # 5. Build ALL precision CAD replacement assemblies (with LIVE BEVEL + ARRAY modifiers!).
    mats = vesper_accent_mats()
    wing_l = build_wingtip_turbine(lod0_group, lod1_group, "L", 1.0, mats)
    wing_r = build_wingtip_turbine(lod0_group, lod1_group, "R", -1.0, mats)
    build_rear_core_engine(lod0_group, lod1_group, "L", 1.0, mats)
    build_rear_core_engine(lod0_group, lod1_group, "R", -1.0, mats)
    build_rear_louvers_and_lower_box(lod0_group, lod1_group, mats)
    build_nose_bezel_and_grille(lod0_group, lod1_group, mats)
    _, weapon_l = build_side_pod_cannon(lod0_group, lod1_group, "L", 1.0, mats)
    _, weapon_r = build_side_pod_cannon(lod0_group, lod1_group, "R", -1.0, mats)
    build_cockpit_assembly(lod0_group, lod1_group, mats)
    build_dorsal_spine(lod0_group, spine_pts, mats)

    # Build clean hull LOD1 proxy BEFORE finalizing editable blend.
    lod1_hull = shipyard.link(lod1_group, "L1_Hull_Vesper", lod0_obj.data.copy())
    pai.decimate_clean(lod1_hull, args.lod1_tris, delimit_uv=False)
    l0_mn, l0_mx = pai.world_bbox(lod0_obj)
    for v in lod1_hull.data.vertices:
        v.co.x = max(l0_mn.x, min(l0_mx.x, v.co.x))
        v.co.y = max(l0_mn.y, min(l0_mx.y, v.co.y))
        v.co.z = max(l0_mn.z, min(l0_mx.z, v.co.z))
    lod1_hull.data.update()
    pai.apply_hard_surface_normals(lod1_hull, crease_angle_deg=42.0)
    lod1_hull.data.materials.clear()
    lod1_hull.data.materials.append(mat_pbr)

    build_vesper_sockets(sockets_group, wing_l, wing_r, weapon_l, weapon_r)
    pai.purge_orphaned_data((lod0_group, lod1_group))
    mn, mx = pai.group_world_bbox(lod0_group)
    span = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    shipyard.studio(scene, span)
    bpy.ops.file.pack_all()

    bpy.context.preferences.filepaths.save_version = 0
    edit_blend = out_dir / "vesper_editable.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(edit_blend), compress=True)
    print(f"Saved live-modifier editable blend: {edit_blend}")

    # Apply modifiers cleanly for final game-ready publish.
    _apply_all_modifiers_in_group(lod0_group)
    _apply_all_modifiers_in_group(lod1_group)
    pai.normalize_lod_length(lod0_group, lod1_group, sockets_group, design.length_m)
    pai.build_collision_hulls(coll_group, asset, lod0_obj)

    for g in (lod1_group, sockets_group, coll_group):
        g.hide_render = g.hide_viewport = True

    f_islands, f_1tri, f_cov = pai.measure_uv_stats(lod0_obj, unique_only=True)
    bm_chk = bmesh.new()
    bm_chk.from_mesh(lod0_obj.data)
    nm_final = sum(1 for e in bm_chk.edges if len(e.link_faces) > 2)
    open_final = sum(1 for e in bm_chk.edges if len(e.link_faces) == 1)
    bm_chk.free()

    scene["bake_miss_pct"] = round(float(bake_miss_pct), 3)
    scene["raw_bake_miss_pct"] = round(float(raw_bake_miss_pct), 3)
    scene["uv_coverage"] = round(float(f_cov), 4)
    scene["uv_islands"] = int(f_islands)
    scene["uv_single_tri_islands"] = int(f_1tri)

    l0_tris = sum(pai.count_tris(o) for o in lod0_group.all_objects if o.type == "MESH")
    l1_tris = sum(pai.count_tris(o) for o in lod1_group.all_objects if o.type == "MESH")
    print(
        f"FINAL Vesper: LOD0={l0_tris:,} tris, LOD1={l1_tris:,} tris (ratio={l1_tris/max(l0_tris,1):.3f}), "
        f"hull UV_cov={f_cov*100:.1f}%, islands={f_islands} (1-tri={f_1tri}), nm={nm_final}, open={open_final}"
    )

    final_blend = out_dir / "vesper.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(final_blend), compress=True)
    print(f"Saved final blend: {final_blend}")

    pub_dir = ROOT / "build" / "published" / "vesper"
    shipyard.publish("vesper", pub_dir)
    print(f"Published game-ready GLBs: {pub_dir}")


if __name__ == "__main__":
    main()
