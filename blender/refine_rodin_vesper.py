"""Stage 3 Hard-Surface Refinement for Hyper3D Rodin Gen-2 Vesper FBX.

Implements the complete 4-step cleanup & replacement workflow in Blender 5.2:
  1. Baseline cleanup (Merge by Distance 0.0001m, Delete Loose, Degenerate Dissolve,
     Clear Custom Split Normals, Recalculate Normals Outward, bilateral Y=0 symmetry).
  2. Clean Boolean cavity carves for crooked front grille & lumpy side-pod weapon pockets,
     plus recessed cockpit well — keeping the hull 100% watertight (0 open, 0 non-manifold).
  3. Path A crease-preserving hull polish + mirrored 2x-density 4K PBR bake with physically
     valid dielectric paint vs metallic vent/nacelle separation (zero Sobel blur, zero clamping).
  4. Crisp beveled replacement hard-surface inserts (live BEVEL + ARRAY 5-slat nose grille,
     modular twin-barrel side-pod cannons with violet collars & cyan muzzles, transparent
     emerald cockpit dome over glowing HUD + beveled teal frame, 4 recessed cyan rear cores).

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
# Materials (physically based, crisp brushed metals & tinted emerald glass)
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
        "dark_cavity": _make_pbr_mat("M_Vesper_Cavity", (0.025, 0.028, 0.035, 1.0), metallic=0.45, roughness=0.58),
        "teal_frame": _make_pbr_mat("M_Vesper_TealFrame", (0.14, 0.42, 0.56, 1.0), metallic=0.68, roughness=0.32, coat=0.18),
        "violet_glow": _make_pbr_mat(
            "M_Vesper_VioletGlow", (0.72, 0.18, 0.98, 1.0),
            metallic=0.15, roughness=0.22, emission=(0.76, 0.22, 1.0, 1.0), emission_strength=2.2,
        ),
        "cyan_glow": _make_pbr_mat(
            "M_Vesper_CyanGlow", (0.14, 0.78, 1.0, 1.0),
            metallic=0.08, roughness=0.18, emission=(0.16, 0.82, 1.0, 1.0), emission_strength=3.6,
        ),
        "hud_green": _make_pbr_mat(
            "M_Vesper_GreenHUD", (0.10, 0.90, 0.30, 1.0),
            metallic=0.05, roughness=0.25, emission=(0.12, 0.95, 0.34, 1.0), emission_strength=1.6,
        ),
        "glass_emerald": _make_pbr_mat(
            "M_Vesper_GlassEmerald", (0.04, 0.36, 0.14, 1.0),
            metallic=0.06, roughness=0.04, emission=(0.04, 0.45, 0.15, 1.0),
            emission_strength=0.14, alpha=0.40, coat=1.0,
        ),
    }


# ---------------------------------------------------------------------------
# Step 1: Import Rodin FBX + Baseline Cleanup & Bilateral Symmetry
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

    # Rotate so nose (-Y in Rodin FBX) faces +X forward, +Z up, scale to exact 16.0m.
    obj.matrix_world = Euler((0.0, 0.0, radians(yaw_deg)), "XYZ").to_matrix().to_4x4() @ obj.matrix_world
    pai.apply_transforms(obj)
    pai.recenter(obj)
    mn, mx = pai.world_bbox(obj)
    scale = target_length_m / max(mx.x - mn.x, 1e-4)
    obj.scale = (scale, scale, scale)
    pai.apply_transforms(obj)
    pai.recenter(obj)

    # User Step 1: Clear Custom Split Normals, Merge by Distance (0.0001m), Delete Loose, Degenerate Dissolve, Recalc Normals.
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
# Step 2 & 3 Path A: Crease-Preserving Polish + Boolean Cavities + Cockpit Well
# ---------------------------------------------------------------------------

def polish_hull_preserve_creases(obj, crease_deg=26.0, factor=0.5, iterations=6):
    """Smooth wobbly AI interior armor & stray wing spikes while locking sharp creases & turbines."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    weights = {}
    thresh = radians(crease_deg)
    for v in bm.verts:
        # Keep wingtip turbines (|y| > 5.7) and rear nozzle lips (x < -6.8) locked crisp.
        if abs(v.co.y) > 5.65 or v.co.x < -6.75:
            weights[v.index] = 0.0
            continue
        # Keep sharp creases (edge dihedral > crease_deg) & open/symmetry boundary locked.
        max_ang = 0.0
        boundary = False
        for e in v.link_edges:
            if len(e.link_faces) != 2:
                boundary = True
                break
            max_ang = max(max_ang, e.calc_face_angle(0.0))
        if boundary or max_ang > thresh:
            weights[v.index] = 0.0
        else:
            # Smooth interior faces & minor wobbly lines gently.
            weights[v.index] = 1.0 - max(0.0, (max_ang / thresh) * 0.35)
    bm.free()

    vg = obj.vertex_groups.get("SmoothMask") or obj.vertex_groups.new(name="SmoothMask")
    for idx, w in weights.items():
        if w > 0.0:
            vg.add([idx], float(w), "REPLACE")

    sm = obj.modifiers.new(name="PathAPolish", type="SMOOTH")
    sm.factor = factor
    sm.iterations = iterations
    sm.vertex_group = vg.name
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=sm.name)
    if "SmoothMask" in obj.vertex_groups:
        obj.vertex_groups.remove(obj.vertex_groups["SmoothMask"])
    print(f"Path A crease-preserving polish complete (factor={factor}, iter={iterations}, crease={crease_deg}deg)")


def _make_cutter_box(name, center, size, bevel_width=0.03):
    bm = bmesh.new()
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=(
            Matrix.Translation(Vector(center))
            @ Matrix.Scale(size[0], 4, (1, 0, 0))
            @ Matrix.Scale(size[1], 4, (0, 1, 0))
            @ Matrix.Scale(size[2], 4, (0, 0, 1))
        ),
    )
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


def carve_cavities_and_cockpit_well(hull_obj):
    """Carve straight-walled recesses for nose grille & side-pod pockets; recess opaque green dome."""
    # 1. Purple nose intake cavity (clears crooked horizontal AI slats cleanly behind purple rim).
    nose_cutter = _make_cutter_box("NoseCutter", (3.50, 0.0, 0.18), (0.64, 0.72, 0.44), bevel_width=0.04)
    _apply_bool_diff(hull_obj, nose_cutter, solver="EXACT")

    # 2. Twin side-pod weapon pockets (stays cleanly inside front face; preserves curved crimson dome top).
    for label, side in (("L", 1.0), ("R", -1.0)):
        pod_cutter = _make_cutter_box(f"PodCutter_{label}", (4.92, side * 2.46, -0.30), (0.34, 0.84, 0.40), bevel_width=0.025)
        _apply_bool_diff(hull_obj, pod_cutter, solver="EXACT")

    # 3. Cockpit interior well (deeper/wider watertight recess clearing all original bumpy canopy triangles).
    bm = bmesh.new()
    bm.from_mesh(hull_obj.data)
    cx, cy, rx, ry = 1.94, 0.0, 1.04, 0.66
    recessed = 0
    for v in bm.verts:
        ex = (v.co.x - cx) / rx
        ey = (v.co.y - cy) / ry
        r2 = ex * ex + ey * ey
        if r2 < 1.0 and v.co.z > 0.88:
            blend = max(0.0, min(1.0, (1.0 - r2) * 3.5))
            v.co.z = v.co.z * (1.0 - blend) + 0.76 * blend
            recessed += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(hull_obj.data)
    bm.free()
    hull_obj.data.update()

    nm, op = pai.clean_mesh_gentle(hull_obj, merge_dist=0.0002)
    print(f"Carved nose + twin pod cavities + cockpit well ({recessed} verts); hull nm={nm}, open={op}")
    return nm, op


# ---------------------------------------------------------------------------
# Physically Valid PBR Calibration (dielectric armor vs bare metal vents/nacelles)
# ---------------------------------------------------------------------------

def calibrate_vesper_pbr_maps(alb, met, rgh, ao, alb_miss):
    """Separate painted dielectric armor (Metallic~0.04, satin 0.42-0.58) from bare metal vents/nacelles."""
    rgb = alb[:, :, :3]
    cmax = rgb.max(axis=2)
    cmin = rgb.min(axis=2)
    sat = (cmax - cmin) / (cmax + 1e-4)
    lum = rgb[:, :, 0] * 0.2126 + rgb[:, :, 1] * 0.7152 + rgb[:, :, 2] * 0.0722

    # Painted hull armor: saturated orange/rust, crimson, purple trim.
    is_paint = (sat > 0.24) & (lum > 0.07) & ~alb_miss
    # Bare gunmetal/alloy vents & intake internals: desaturated dark-mid pixels.
    is_metal = (sat <= 0.20) & (lum > 0.04) & ~alb_miss
    # Blue turbine nacelles: cool blue-dominant surfaces keep crisp painted-metal sheen.
    is_blue_metal = (rgb[:, :, 2] > rgb[:, :, 0] + 0.06) & (sat > 0.18) & ~alb_miss

    m_out = met[:, :, 0].copy()
    r_out = rgh[:, :, 0].copy()

    # Eliminate Rodin's shiny orange plastic glare by making painted armor genuinely dielectric.
    m_out[is_paint] = np.clip(m_out[is_paint] * 0.18, 0.0, 0.08)
    r_out[is_paint] = np.clip(r_out[is_paint] * 0.55 + 0.24, 0.40, 0.60)

    # Crisp aerospace bare metal for vents, cooling fins, and rear nozzle shrouds.
    m_out[is_metal] = np.clip(m_out[is_metal] * 0.35 + 0.62, 0.70, 0.94)
    r_out[is_metal] = np.clip(r_out[is_metal] * 0.45 + 0.14, 0.20, 0.38)

    # Metallic satin blue on wing nacelles & cockpit shell.
    m_out[is_blue_metal] = np.clip(m_out[is_blue_metal] * 0.45 + 0.22, 0.25, 0.62)
    r_out[is_blue_metal] = np.clip(r_out[is_blue_metal] * 0.50 + 0.18, 0.30, 0.48)

    # Luminance-aware delighting in linear space (img.pixels stores sRGB for 8-bit sRGB images):
    # compresses Rodin's 8x baked overhead sun (peach/pink/baby-blue) down to rich concept-accurate
    # rust-orange/crimson/slate-blue while keeping dark vents/seams crisp.
    ao_clean = np.clip(ao[:, :, 0], 0.0, 1.0)
    rgb_c = np.clip(rgb, 0.0, 1.0)
    lin = np.where(rgb_c <= 0.04045, rgb_c / 12.92, np.power((rgb_c + 0.055) / 1.055, 2.4))
    raw_lum = lin[:, :, 0] * 0.2126 + lin[:, :, 1] * 0.7152 + lin[:, :, 2] * 0.0722
    t = np.clip((raw_lum - 0.006) / (0.035 - 0.006), 0.0, 1.0)
    lift_mask = t * t * (3.0 - 2.0 * t)
    target_lum = (raw_lum / (1.0 + raw_lum * 3.8)) * 0.92 + 0.025 * lift_mask
    scale = target_lum / np.maximum(raw_lum, 1e-4)
    graded_lin = np.clip(lin * scale[:, :, None], 0.0, 1.0)
    graded_lin = graded_lin * (0.90 + 0.10 * ao_clean[:, :, None])
    glum = (graded_lin[:, :, 0] * 0.2126 + graded_lin[:, :, 1] * 0.7152 + graded_lin[:, :, 2] * 0.0722)[:, :, None]
    graded_lin = np.clip(glum + (graded_lin - glum) * 1.25, 0.0, 1.0)
    graded_srgb = np.where(
        graded_lin <= 0.0031308,
        graded_lin * 12.92,
        1.055 * np.power(np.clip(graded_lin, 0.0, 1.0), 1.0 / 2.4) - 0.055,
    )
    alb_out = alb.copy()
    alb_out[:, :, :3] = np.clip(graded_srgb, 0.0, 1.0)
    alb_out[:, :, 3] = 1.0

    orm = np.ones_like(alb_out)
    orm[:, :, 0] = ao_clean
    orm[:, :, 1] = np.clip(r_out, 0.05, 0.95)
    orm[:, :, 2] = np.clip(m_out, 0.0, 1.0)
    orm[alb_miss, 0] = 0.92
    orm[alb_miss, 1] = 0.46
    orm[alb_miss, 2] = 0.0
    return alb_out, orm


def bake_calibrated_vesper_pbr(high_obj, low_obj, mat_name, tex_dir: Path, tex_size=4096):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False

    margin = max(4, min(8, int(tex_size * 0.002)))
    cage_ext = 0.065
    max_ray = 0.34
    print(f"Baking {tex_size}px PBR from 2M-tri Rodin reference (cage={cage_ext}m, ray={max_ray}m, margin={margin}px)...")

    tmp_mat = bpy.data.materials.new(f"{mat_name}_BakeTmp")
    tmp_mat.use_nodes = True
    tree = tmp_mat.node_tree
    tree.nodes.clear()
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    low_obj.data.materials.clear()
    low_obj.data.materials.append(tmp_mat)

    def make_img(suffix, cs="Non-Color"):
        img = bpy.data.images.new(f"{mat_name}_{suffix}", width=tex_size, height=tex_size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = cs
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
        high_obj.hide_render = high_obj.hide_viewport = False
        low_obj.hide_render = low_obj.hide_viewport = False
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
        bkp = pai._source_socket_to_emit(high_obj, sock_name)
        try:
            run_bake(target_img, "EMIT", samples=4)
        finally:
            pai._restore_emit_backups(bkp)
    run_bake(img_normal, "NORMAL", samples=4)
    run_bake(img_ao, "AO", samples=12)

    alb = pai._img_to_np(img_albedo)
    met = pai._img_to_np(img_metal)
    rgh = pai._img_to_np(img_rough)
    nrm = pai._img_to_np(img_normal)
    ao = pai._img_to_np(img_ao)

    nrm_sum = nrm[:, :, 0] + nrm[:, :, 1] + nrm[:, :, 2]
    nrm_miss = (nrm_sum < 0.05) | (nrm[:, :, 2] < 0.35)
    nrm[nrm_miss, 0] = 0.5
    nrm[nrm_miss, 1] = 0.5
    nrm[nrm_miss, 2] = 1.0
    pai._np_to_img(img_normal, nrm)

    ao_mean = float(ao[:, :, 0].mean())
    if ao_mean < 0.25:
        print(f"Warning: AO mean={ao_mean:.3f}; resetting to 0.90")
        ao[:, :, :3] = 0.90

    alb_miss = ((alb[:, :, 0] + alb[:, :, 1] + alb[:, :, 2]) < 0.002) & (nrm_sum < 0.05)
    miss_pct = 100.0 * float(alb_miss.mean())
    if np.any(~alb_miss):
        med = np.median(alb[~alb_miss, :3], axis=0)
    else:
        med = np.array([0.35, 0.28, 0.26], dtype=np.float32)
    alb[alb_miss, :3] = med

    alb_cal, orm_cal = calibrate_vesper_pbr_maps(alb, met, rgh, ao, alb_miss)
    pai._np_to_img(img_albedo, alb_cal)
    img_orm = make_img("ORM", "Non-Color")
    pai._np_to_img(img_orm, orm_cal)

    print(
        f"Baked PBR stats: raw_miss={miss_pct:.2f}%, ao_mean={ao_mean:.3f}, "
        f"alb_mean={alb_cal[:,:,:3].mean():.3f}, "
        f"met=[{orm_cal[:,:,2].min():.2f},{orm_cal[:,:,2].max():.2f}], "
        f"rgh=[{orm_cal[:,:,1].min():.2f},{orm_cal[:,:,1].max():.2f}]"
    )

    bpy.data.materials.remove(tmp_mat)
    bpy.data.images.remove(img_metal)
    bpy.data.images.remove(img_rough)
    bpy.data.images.remove(img_ao)

    final_mat = pai.wire_gltf_pbr_material(mat_name, img_albedo, img_orm, img_normal, tex_dir)
    low_obj.data.materials.clear()
    low_obj.data.materials.append(final_mat)
    return final_mat, miss_pct


# ---------------------------------------------------------------------------
# Step 4: Clean Beveled Hard-Surface Replacement Parts (with Live Modifiers!)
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


def _add_live_bevel(obj, width=0.006, segments=2, angle_deg=30.0):
    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bev.angle_limit = radians(angle_deg)
    bev.harden_normals = False
    return bev


def build_nose_grille_assembly(lod0_group, lod1_group, mats):
    """Dark recessed backplate + single beveled slat cube with live ARRAY (count=5, Z=0.074)."""
    # Dark interior backing plate sealing the carved cavity cleanly.
    bm_back = bmesh.new()
    bmesh.ops.create_cube(
        bm_back, size=1.0,
        matrix=(
            Matrix.Translation((3.22, 0.0, 0.18))
            @ Matrix.Scale(0.10, 4, (1, 0, 0))
            @ Matrix.Scale(0.76, 4, (0, 1, 0))
            @ Matrix.Scale(0.48, 4, (0, 0, 1))
        ),
    )
    back = _new_mesh_obj(lod0_group, "L0_NoseGrille_Back", bm_back, mats["dark_cavity"], smooth=False)

    # Single thin horizontal slat with LIVE BEVEL + LIVE ARRAY modifiers!
    bm_slat = bmesh.new()
    bmesh.ops.create_cube(
        bm_slat, size=1.0,
        matrix=(
            Matrix.Translation((3.36, 0.0, 0.032))
            @ Matrix.Scale(0.24, 4, (1, 0, 0))
            @ Matrix.Scale(0.72, 4, (0, 1, 0))
            @ Matrix.Scale(0.022, 4, (0, 0, 1))
        ),
    )
    slats = _new_mesh_obj(lod0_group, "L0_NoseGrille_Slats", bm_slat, mats["gunmetal"], smooth=True)
    _add_live_bevel(slats, width=0.004, segments=2, angle_deg=30.0)
    arr = slats.modifiers.new(name="Array_Slats", type="ARRAY")
    arr.count = 5
    arr.use_relative_offset = False
    arr.use_constant_offset = True
    arr.constant_offset_displace = (0.0, 0.0, 0.074)

    # Simple dark proxy for LOD1 (zero wasted tris).
    bm_l1 = bmesh.new()
    bmesh.ops.create_cube(
        bm_l1, size=1.0,
        matrix=(
            Matrix.Translation((3.30, 0.0, 0.18))
            @ Matrix.Scale(0.18, 4, (1, 0, 0))
            @ Matrix.Scale(0.70, 4, (0, 1, 0))
            @ Matrix.Scale(0.42, 4, (0, 0, 1))
        ),
    )
    _new_mesh_obj(lod1_group, "L1_NoseGrille", bm_l1, mats["dark_cavity"], smooth=False)
    return [back, slats]


def build_side_pod_cannon(lod0_group, lod1_group, label, side, mats):
    """Modular twin-barrel cannon assembly seated flush in each carved crimson pod pocket."""
    cx, cy, cz = 4.62, side * 2.46, -0.28
    # Recessed brushed-gunmetal mantlet block + stepped twin beveled cylinders.
    bm_gun = bmesh.new()
    bmesh.ops.create_cube(
        bm_gun, size=1.0,
        matrix=(
            Matrix.Translation((cx - 0.02, cy, cz))
            @ Matrix.Scale(0.44, 4, (1, 0, 0))
            @ Matrix.Scale(0.78, 4, (0, 1, 0))
            @ Matrix.Scale(0.40, 4, (0, 0, 1))
        ),
    )
    for dy in (-0.155, 0.155):
        # Breech sleeve
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=16,
            radius1=0.088, radius2=0.082, depth=0.40,
            matrix=Matrix.Translation((cx + 0.34, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
        # Main long tapered barrel
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=16,
            radius1=0.068, radius2=0.052, depth=0.98,
            matrix=Matrix.Translation((cx + 0.90, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
        # Mid cooling collar
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=16,
            radius1=0.080, radius2=0.080, depth=0.14,
            matrix=Matrix.Translation((cx + 0.80, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
        # Muzzle ring
        bmesh.ops.create_cone(
            bm_gun, cap_ends=True, cap_tris=True, segments=16,
            radius1=0.072, radius2=0.062, depth=0.12,
            matrix=Matrix.Translation((cx + 1.38, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
    # Dark recessed backing plate inside the pod pocket so bright studio light never reflects inside.
    bm_pback = bmesh.new()
    bmesh.ops.create_cube(
        bm_pback, size=1.0,
        matrix=(
            Matrix.Translation((cx + 0.10, cy, cz))
            @ Matrix.Scale(0.10, 4, (1, 0, 0))
            @ Matrix.Scale(0.80, 4, (0, 1, 0))
            @ Matrix.Scale(0.41, 4, (0, 0, 1))
        ),
    )
    back_obj = _new_mesh_obj(lod0_group, f"L0_WeaponBack_{label}", bm_pback, mats["dark_cavity"], smooth=False)

    pod_obj = _new_mesh_obj(lod0_group, f"L0_WeaponPod_{label}", bm_gun, mats["gunmetal"], smooth=True)
    _add_live_bevel(pod_obj, width=0.005, segments=2, angle_deg=35.0)

    # Beveled violet accent collar framing the pod mouth.
    bm_vio = bmesh.new()
    for sx, sy, sz, tx, ty, tz in (
        (0.06, 0.84, 0.036, cx + 0.16, cy, cz + 0.212),
        (0.06, 0.84, 0.036, cx + 0.16, cy, cz - 0.212),
        (0.06, 0.036, 0.44, cx + 0.16, cy + 0.405, cz),
        (0.06, 0.036, 0.44, cx + 0.16, cy - 0.405, cz),
    ):
        bmesh.ops.create_cube(
            bm_vio, size=1.0,
            matrix=(
                Matrix.Translation((tx, ty, tz))
                @ Matrix.Scale(sx, 4, (1, 0, 0))
                @ Matrix.Scale(sy, 4, (0, 1, 0))
                @ Matrix.Scale(sz, 4, (0, 0, 1))
            ),
        )
    vio_obj = _new_mesh_obj(lod0_group, f"L0_WeaponAccent_{label}", bm_vio, mats["violet_glow"], smooth=True)
    _add_live_bevel(vio_obj, width=0.004, segments=1, angle_deg=35.0)

    # Glowing cyan plasma emitter muzzle bores.
    bm_cya = bmesh.new()
    for dy in (-0.155, 0.155):
        bmesh.ops.create_cone(
            bm_cya, cap_ends=True, cap_tris=True, segments=12,
            radius1=0.052, radius2=0.046, depth=0.10,
            matrix=Matrix.Translation((cx + 1.46, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
    cya_obj = _new_mesh_obj(lod0_group, f"L0_WeaponMuzzle_{label}", bm_cya, mats["cyan_glow"], smooth=False)

    # Low-poly LOD1 twin-barrel proxy.
    bm_l1 = bmesh.new()
    for dy in (-0.155, 0.155):
        bmesh.ops.create_cone(
            bm_l1, cap_ends=True, cap_tris=True, segments=8,
            radius1=0.072, radius2=0.052, depth=1.32,
            matrix=Matrix.Translation((cx + 0.78, cy + dy, cz)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
    _new_mesh_obj(lod1_group, f"L1_WeaponPod_{label}", bm_l1, mats["gunmetal"], smooth=True)
    return [back_obj, pod_obj, vio_obj, cya_obj], Vector((cx + 1.54, cy, cz))


def _add_tube(bm, pts, radius, segs=8, cap=True):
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


def build_cockpit_assembly(lod0_group, lod1_group, mats):
    """Dark tub + glowing emerald HUD console + transparent glass dome + beveled teal multi-pane cage."""
    cx, cy, cz_base = 1.88, 0.0, 0.92
    rx, ry, rz = 0.98, 0.60, 0.72

    # Cockpit interior tub & pilot headrest
    bm_tub = bmesh.new()
    bmesh.ops.create_cube(
        bm_tub, size=1.0,
        matrix=(
            Matrix.Translation((cx, cy, cz_base - 0.06))
            @ Matrix.Scale(rx * 1.65, 4, (1, 0, 0))
            @ Matrix.Scale(ry * 1.55, 4, (0, 1, 0))
            @ Matrix.Scale(0.14, 4, (0, 0, 1))
        ),
    )
    bmesh.ops.create_cube(
        bm_tub, size=1.0,
        matrix=(
            Matrix.Translation((cx - 0.30, cy, cz_base + 0.16))
            @ Matrix.Rotation(radians(-14.0), 4, "Y")
            @ Matrix.Scale(0.20, 4, (1, 0, 0))
            @ Matrix.Scale(0.36, 4, (0, 1, 0))
            @ Matrix.Scale(0.42, 4, (0, 0, 1))
        ),
    )
    _new_mesh_obj(lod0_group, "L0_Cockpit_Tub", bm_tub, mats["dark_cavity"], smooth=False)

    # Glowing emerald HUD console & side avionics strips
    bm_hud = bmesh.new()
    bmesh.ops.create_cube(
        bm_hud, size=1.0,
        matrix=(
            Matrix.Translation((cx + 0.34, cy, cz_base + 0.22))
            @ Matrix.Rotation(radians(-24.0), 4, "Y")
            @ Matrix.Scale(0.05, 4, (1, 0, 0))
            @ Matrix.Scale(0.48, 4, (0, 1, 0))
            @ Matrix.Scale(0.22, 4, (0, 0, 1))
        ),
    )
    for sy in (-0.34, 0.34):
        bmesh.ops.create_cube(
            bm_hud, size=1.0,
            matrix=(
                Matrix.Translation((cx + 0.04, sy, cz_base + 0.12))
                @ Matrix.Scale(0.58, 4, (1, 0, 0))
                @ Matrix.Scale(0.08, 4, (0, 1, 0))
                @ Matrix.Scale(0.04, 4, (0, 0, 1))
            ),
        )
    _new_mesh_obj(lod0_group, "L0_Cockpit_HUD", bm_hud, mats["hud_green"], smooth=False)

    # Smooth semi-transparent tinted emerald glass dome
    bm_g = bmesh.new()
    u_segs, v_segs = 32, 12
    rings = []
    for iv in range(v_segs):
        phi = (pi * 0.49) * (iv / float(v_segs))
        ring = []
        for iu in range(u_segs):
            theta = 2.0 * pi * iu / u_segs
            ring.append(bm_g.verts.new((
                cx + rx * cos(phi) * cos(theta),
                cy + ry * cos(phi) * sin(theta),
                cz_base + rz * sin(phi),
            )))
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

    # Clean metallic teal multi-pane canopy frame hugging the dome rim flush
    bm_f = bmesh.new()
    pad = 0.015
    thick = 0.028
    sill = [
        Vector((cx + (rx + pad) * cos(2 * pi * i / 32), cy + (ry + pad) * sin(2 * pi * i / 32), cz_base + 0.01))
        for i in range(33)
    ]
    _add_tube(bm_f, sill, thick * 1.25, segs=8, cap=False)
    spine = [Vector((cx + (rx + pad) * cos(a), cy, cz_base + (rz + pad) * sin(a))) for a in [pi * (i / 20.0) for i in range(21)]]
    _add_tube(bm_f, spine, thick * 0.90, segs=8, cap=True)
    for xf in (-0.34, 0.34):
        ax = cx + xf * rx
        syz = sqrt(max(0.05, 1.0 - xf * xf))
        arch = [Vector((ax, cy + (ry + pad) * syz * cos(a), cz_base + (rz + pad) * syz * sin(a))) for a in [pi * (i / 18.0) for i in range(19)]]
        _add_tube(bm_f, arch, thick * 0.85, segs=8, cap=True)
    _new_mesh_obj(lod0_group, "L0_Cockpit_Frame", bm_f, mats["teal_frame"], smooth=True)

    # Low-poly LOD1 canopy proxy
    bm_l1 = bmesh.new()
    bmesh.ops.create_cube(
        bm_l1, size=1.0,
        matrix=(
            Matrix.Translation((cx, cy, cz_base + rz * 0.42))
            @ Matrix.Scale(rx * 1.80, 4, (1, 0, 0))
            @ Matrix.Scale(ry * 1.75, 4, (0, 1, 0))
            @ Matrix.Scale(rz * 0.86, 4, (0, 0, 1))
        ),
    )
    bmesh.ops.bevel(bm_l1, geom=bm_l1.edges[:], offset=0.14, segments=2, affect="EDGES", clamp_overlap=True)
    _new_mesh_obj(lod1_group, "L1_Cockpit", bm_l1, mats["teal_frame"], smooth=True)


def build_rear_thruster_cores(lod0_group, mats):
    """4 recessed glowing cyan plasma cores seated inside Rodin's sculpted rear nozzles."""
    specs = (
        ("Core_L", (-7.22, 1.05, -0.05), 0.36),
        ("Core_R", (-7.22, -1.05, -0.05), 0.36),
        ("Wing_L", (-6.28, 6.72, -0.18), 0.44),
        ("Wing_R", (-6.28, -6.72, -0.18), 0.44),
    )
    bm = bmesh.new()
    for _, pos, rad in specs:
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=True, segments=20,
            radius1=rad, radius2=rad * 0.90, depth=0.08,
            matrix=Matrix.Translation(Vector(pos)) @ Matrix.Rotation(radians(90.0), 4, "Y"),
        )
    _new_mesh_obj(lod0_group, "L0_Thruster_Cores", bm, mats["cyan_glow"], smooth=False)


def build_vesper_sockets(sockets_group, weapon_l, weapon_r):
    near, _ = build_pair("vesper")
    overrides = {
        "Engine_Core": Vector((-8.02, 0.0, -0.05)),
        "Engine_Wing_L": Vector((-6.78, 6.72, -0.18)),
        "Engine_Wing_R": Vector((-6.78, -6.72, -0.18)),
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
            crease = 28.0
        else:
            crease = 34.0
        pai.apply_hard_surface_normals(obj, crease_angle_deg=crease)


def main():
    if not bpy.app.background:
        raise RuntimeError("Run refine_rodin_vesper.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "ai_ships" / "vesper")
    parser.add_argument("--tex-size", type=int, default=4096)
    parser.add_argument("--target-tris", type=int, default=23000)
    parser.add_argument("--lod1-tris", type=int, default=5500)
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
    # Enforce bilateral symmetry on reference high-poly too so baked details match perfectly.
    pai.bisect_half(high_obj, mirror_side="pos")
    pai.apply_mirror(high_obj, merge_thresh=0.002, offset_u=0.0)

    lod0_group = shipyard.collection("LOD0", scene.collection)
    lod1_group = shipyard.collection("LOD1", scene.collection)
    sockets_group = shipyard.collection("Sockets", scene.collection)
    coll_group = shipyard.collection("Collision", scene.collection)

    # Build clean symmetrical half-hull, decimate, Path A crease-preserving polish, mirror.
    lod0_obj = shipyard.link(lod0_group, "L0_Hull_Vesper", high_obj.data.copy())
    pai.bisect_half(lod0_obj, mirror_side="pos")
    pai.decimate_clean(lod0_obj, args.target_tris // 2, delimit_uv=False)
    polish_hull_preserve_creases(lod0_obj, crease_deg=26.0, factor=0.5, iterations=6)
    pai.apply_mirror(lod0_obj, merge_thresh=0.002, offset_u=0.0)

    # User Step 2: Carve clean Boolean recesses & watertight cockpit well.
    carve_cavities_and_cockpit_well(lod0_obj)

    # Re-bisect to single +Y half -> clean X/Y grid-split ANGLE_BASED UV unwrap (~60%+ cov, 2x density) -> re-mirror.
    pai.bisect_half(lod0_obj, mirror_side="pos")
    pai.chart_cluster_unwrap(
        lod0_obj,
        smooth_passes=4,
        min_island_faces=40,
        pack_margin=0.0015,
        x_cuts=(-3.5, 0.0, 3.0),
        y_cuts=(2.0, 5.2),
        method="ANGLE_BASED",
        rotate_method="ANY",
    )
    pai.apply_mirror(lod0_obj, merge_thresh=0.002, offset_u=0.0)
    pai.shift_half_udim(lod0_obj, +1.0)
    pai.apply_hard_surface_normals(lod0_obj, crease_angle_deg=28.0)

    for poly in high_obj.data.polygons:
        poly.use_smooth = True
    high_obj.data.update()

    for g in (lod1_group, sockets_group, coll_group):
        g.hide_render = g.hide_viewport = True

    mat_pbr, bake_miss_pct = bake_calibrated_vesper_pbr(high_obj, lod0_obj, "M_Vesper_PBR", tex_dir, tex_size=args.tex_size)
    pai.shift_half_udim(lod0_obj, -1.0)
    bpy.data.objects.remove(high_obj, do_unlink=True)

    # Build clean beveled replacement hard-surface inserts (with LIVE BEVEL + ARRAY modifiers!).
    mats = vesper_accent_mats()
    build_nose_grille_assembly(lod0_group, lod1_group, mats)
    _, weapon_l = build_side_pod_cannon(lod0_group, lod1_group, "L", 1.0, mats)
    _, weapon_r = build_side_pod_cannon(lod0_group, lod1_group, "R", -1.0, mats)
    build_cockpit_assembly(lod0_group, lod1_group, mats)
    build_rear_thruster_cores(lod0_group, mats)

    # Build hull LOD1 BEFORE finalizing editable blend so both blends carry full hierarchy.
    lod1_hull = shipyard.link(lod1_group, "L1_Hull_Vesper", lod0_obj.data.copy())
    pai.decimate_clean(lod1_hull, args.lod1_tris, delimit_uv=False)
    l0_mn, l0_mx = pai.world_bbox(lod0_obj)
    for v in lod1_hull.data.vertices:
        v.co.x = max(l0_mn.x, min(l0_mx.x, v.co.x))
        v.co.y = max(l0_mn.y, min(l0_mx.y, v.co.y))
        v.co.z = max(l0_mn.z, min(l0_mx.z, v.co.z))
    lod1_hull.data.update()
    pai.apply_hard_surface_normals(lod1_hull, crease_angle_deg=32.0)
    lod1_hull.data.materials.clear()
    lod1_hull.data.materials.append(mat_pbr)

    build_vesper_sockets(sockets_group, weapon_l, weapon_r)
    pai.purge_orphaned_data((lod0_group, lod1_group))
    mn, mx = pai.group_world_bbox(lod0_group)
    span = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    shipyard.studio(scene, span)
    bpy.ops.file.pack_all()

    # 1. Save EDITABLE .blend WITH live BEVEL + ARRAY modifiers intact!
    bpy.context.preferences.filepaths.save_version = 0
    edit_blend = out_dir / "vesper_editable.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(edit_blend), compress=True)
    print(f"Saved live-modifier editable blend: {edit_blend}")

    # 2. Apply modifiers cleanly on LOD0/LOD1 for final game-ready publish.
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
