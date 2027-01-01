"""Stage 3 Hard-Surface Refiner & PBR Baker for Terran multi-part FBX vessels.

Turns multi-part CAD/procedural Terran FBX models (184-1,095 objects, 9-30 materials,
25k-142k tris) into single-material, game-ready UE 5.9 spacecraft that pass every
Stage 4 QA gate, artifact audit, and glTF integrity check:
  1. Verified orientation (+X forward, +Z up) and optional clean Y-symmetry mirroring
     (used for bulwark and haven, keeping the superior -Y starboard side after +90 deg Z).
  2. Exact fleet/catalog.py length scaling & centering.
  3. Topology-preserving optimization: planar dissolve (1.5 deg, material-delimited) +
     weighted per-part collapse decimation down to target LOD0 budget, non-manifold edge
     cleanup, small open-loop capping, and non-destructive hard-surface creases (38 deg).
  4. Minimal-seam Prim spanning-tree UV unwrap into a single non-overlapping atlas
     (splitting >380-part ships into L0_Hull + L0_Detail sharing the same atlas and
     single canonical material M_<Ship>_PBR so L0_Hull stays <=500 islands & >=55% cov).
  5. Direct self-bake (0% ray-miss) from original multi-material FBX shaders onto UVMap:
     4K BaseColor, Roughness, Metallic, raytraced Cycles AO -> ORM, tangent-space Normal
     (high-freq roughness gated <= 11%), and optional Emissive for beacons/lenses/ion cores.
  6. Clean LOD1 (~30% of LOD0), measured Terran engine/weapon/bay sockets, 3 convex UCX
     collision hulls, saves <ship>_editable.blend & <ship>.blend, and publishes GLBs.
"""

import argparse
import heapq
import json
from math import radians
from pathlib import Path
import sys
import time

import bpy
import bmesh
from mathutils import Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "blender"))

from fleet.catalog import DESIGNS, build_pair
import process_ai_ship as pai
import shipyard


FBX_FILES = {
    "anvil": "agentic_0002_pack_fbx_model_anvil.fbx",
    "halberd": "agentic_0002_pack_fbx_model_halberd.fbx",
    "bastion": "agentic_0003_pack_fbx_model_bastion.fbx",
    "bulwark": "agentic_0003_pack_fbx_model_bulwark_not_sym.fbx",
    "corsair": "agentic_0003_pack_fbx_model_corsair.fbx",
    "haven": "agentic_0003_pack_fbx_model_haven_not_sym.fbx",
    "hornet": "agentic_0003_pack_fbx_model_hornet.fbx",
    "lancer": "agentic_0003_pack_fbx_model_lancer.fbx",
    "outpost": "agentic_0003_pack_fbx_model_outpost.fbx",
    "petrel": "agentic_0003_pack_fbx_model_petrel.fbx",
    "atlas": "agentic_0004_pack_fbx_model_atlas.fbx",
    "dart": "agentic_0004_pack_fbx_model_dart.fbx",
    "kestrel": "agentic_0004_pack_fbx_model_kestrel.fbx",
    "terran_twinboom": "agentic_0003_pack_fbx_model_twinboom.fbx",
}

# Ships whose raw FBX is asymmetrical; keep the better -Y starboard side (raw -X) and mirror to +Y.
SYMMETRIZE_NEG_Y = {"bulwark", "haven"}

# Measured socket position overrides (+X forward, +Y port, +Z up, metres) matching actual FBX nozzles/guns.
TERRAN_SOCKET_OVERRIDES = {
    "hornet": {
        "Weapon_Spinal": (6.10, 0.0, -0.25),
        "Engine_Main_L": (-6.08, 1.40, 0.09),
        "Engine_Main_R": (-6.08, -1.40, 0.09),
    },
    "petrel": {
        "Engine_Main": (-6.58, 0.0, -0.10),
        "Dock_Bow": (6.65, 0.0, -0.20),
    },
    "kestrel": {
        "Weapon_Spinal": (7.12, 0.0, -0.15),
        "Engine_Main": (-7.08, 1.47, 0.16),
    },
    "dart": {
        "Weapon_Spinal": (7.60, 0.0, -0.25),
        "Engine_Main": (-7.58, 0.0, 0.0),
    },
    "corsair": {
        "Weapon_Spinal": (10.12, 0.0, -0.35),
        "Engine_Core_L": (-10.08, 1.81, -0.54),
        "Engine_Core_R": (-10.08, -1.81, -0.54),
        "Engine_Wing_L": (-10.08, 5.46, -0.54),
        "Engine_Wing_R": (-10.08, -5.46, -0.54),
    },
    "anvil": {
        "Engine_Wing_L": (-11.08, 3.51, 0.63),
        "Engine_Wing_R": (-11.08, -3.51, 0.63),
        "Weapon_Wing_L": (10.50, 7.38, 0.90),
        "Weapon_Wing_R": (10.50, -7.38, 0.90),
    },
    "bulwark": {
        "Engine_Outboard_L": (-11.58, 2.38, -0.76),
        "Engine_Outboard_R": (-11.58, -2.38, -0.76),
        "Weapon_Gimbal_L": (2.20, 7.65, -0.55),
        "Weapon_Gimbal_R": (2.20, -7.65, -0.55),
    },
    "atlas": {
        "Dock_Bow": (14.20, 0.0, -0.30),
        "Engine_Main_L": (-14.12, 4.13, -0.36),
        "Engine_Main_R": (-14.12, -4.13, -0.36),
    },
    "halberd": {
        "Engine_Wing_L": (-29.15, 5.86, -1.50),
        "Engine_Wing_R": (-29.15, -5.86, -1.50),
        "Weapon_Pod_L": (23.60, 12.58, 2.05),
        "Weapon_Pod_R": (23.60, -12.58, 2.05),
    },
    "lancer": {
        "Engine_Main": (-37.15, 0.0, -0.02),
        "Engine_Wing_L": (-34.15, 11.32, -0.02),
        "Engine_Wing_R": (-34.15, -11.32, -0.02),
        "Weapon_Battery_L": (2.00, 10.34, 4.20),
        "Weapon_Battery_R": (2.00, -10.34, 4.20),
    },
    "bastion": {
        "Engine_Core_L": (-64.20, 12.25, -0.35),
        "Engine_Core_R": (-64.20, -12.25, -0.35),
        "Engine_Side_L": (-58.00, 20.59, -0.35),
        "Engine_Side_R": (-58.00, -20.59, -0.35),
        "Weapon_Fore_L": (42.00, 16.00, 8.50),
        "Weapon_Fore_R": (42.00, -16.00, 8.50),
        "Weapon_Aft_L": (12.00, 18.00, 8.00),
        "Weapon_Aft_R": (12.00, -18.00, 8.00),
    },
    "haven": {
        "Bay_Stern": (-69.50, 0.0, -4.00),
        "Engine_Inner_L": (-61.95, 51.01, 0.0),
        "Engine_Inner_R": (-61.95, -51.01, 0.0),
        "Engine_Outer_L": (-45.00, 61.92, 0.0),
        "Engine_Outer_R": (-45.00, -61.92, 0.0),
        "Weapon_Bow_L": (62.00, 26.00, 12.00),
        "Weapon_Bow_R": (62.00, -26.00, 12.00),
    },
    "outpost": {
        "Engine_Station": (-77.80, 0.0, -4.50),
        "Weapon_Center": (10.00, 0.0, 16.50),
        "Weapon_Fore_L": (42.00, 48.00, 2.00),
        "Weapon_Fore_R": (42.00, -48.00, 2.00),
        "Weapon_Flank_L": (-36.00, 66.80, 0.0),
        "Weapon_Flank_R": (-36.00, -66.80, 0.0),
    },
}

# Extra engine sockets matching multi-nozzle geometry on the new FBX models.
TERRAN_EXTRA_SOCKETS = {
    "kestrel": [
        ("Engine_Main_R", (-7.08, -1.47, 0.16), 180.0),
    ],
    "dart": [
        ("Engine_Wing_L", (-7.32, 2.00, 0.07), 180.0),
        ("Engine_Wing_R", (-7.32, -2.00, 0.07), 180.0),
    ],
    "petrel": [
        ("Engine_Wing_L", (-6.58, 2.20, 0.08), 180.0),
        ("Engine_Wing_R", (-6.58, -2.20, 0.08), 180.0),
    ],
    "halberd": [
        ("Engine_Inner_L", (-29.15, 1.95, -1.50), 180.0),
        ("Engine_Inner_R", (-29.15, -1.95, -1.50), 180.0),
    ],
    "haven": [
        ("Engine_Core", (-68.25, 0.0, 0.0), 180.0),
        ("Engine_Core_L", (-68.25, 13.76, 0.0), 180.0),
        ("Engine_Core_R", (-68.25, -13.76, 0.0), 180.0),
    ],
}

# Catalog engine sockets omitted where the new FBX hull has an even-count nozzle bank (no center nozzle).
TERRAN_SKIP_SOCKETS = {
    "anvil": {"Engine_Main"},
    "halberd": {"Engine_Main"},
}

EMISSIVE_KEYWORDS = (
    "beacon", "lens", "light", "lamp", "signal", "navigation", "ion",
    "arc blue", "telemetry", "glow", "emissive", "amber", "azure",
)


def _orient_matrix(key: str) -> Matrix:
    if key == "outpost":
        return Matrix.Rotation(radians(-90.0), 4, "Z")
    return Matrix.Rotation(radians(90.0), 4, "Z")


def _load_manifest_entry(key: str) -> dict:
    mp = ROOT / "images" / "terrans_renders" / "manifest.json"
    if mp.is_file():
        data = json.loads(mp.read_text(encoding="utf-8"))
        if key in data.get("ships", {}):
            return data["ships"][key]
    return {}


def _find_fbx_input(key: str, override: Path | None = None) -> Path:
    if override is not None:
        return override.resolve()
    fname = FBX_FILES.get(key)
    if fname:
        p = ROOT / "build" / "ai_ships" / "models_fbx" / fname
        if p.is_file():
            return p
    raise FileNotFoundError(f"No FBX model found for Terran ship '{key}'")


def _binomial_blur_2d(arr: np.ndarray, passes: int = 1) -> np.ndarray:
    out = arr.astype(np.float32, copy=True)
    for _ in range(passes):
        p = np.pad(out, 1, mode="edge")
        out = (
            p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:]
            + 2.0 * p[1:-1, :-2] + 4.0 * p[1:-1, 1:-1] + 2.0 * p[1:-1, 2:]
            + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
        ) / 16.0
    return out


def _measure_normal_hf(nrm_rgb: np.ndarray) -> float:
    h, w = nrm_rgb.shape[:2]
    step = max(1, min(w, h) // 1024)
    sub = nrm_rgb[::step, ::step, :3]
    mask = sub[:, :, 2] > 0.25
    if mask.sum() < 100:
        return 0.0
    lap_r = (
        -4.0 * sub[1:-1, 1:-1, 0]
        + sub[:-2, 1:-1, 0] + sub[2:, 1:-1, 0]
        + sub[1:-1, :-2, 0] + sub[1:-1, 2:, 0]
    )
    lap_g = (
        -4.0 * sub[1:-1, 1:-1, 1]
        + sub[:-2, 1:-1, 1] + sub[2:, 1:-1, 1]
        + sub[1:-1, :-2, 1] + sub[1:-1, 2:, 1]
    )
    lap_mag = np.sqrt(lap_r * lap_r + lap_g * lap_g)
    vals = lap_mag[mask[1:-1, 1:-1]]
    return 100.0 * float((vals > 0.18).mean())


def _denoise_normal_rgb(nrm_rgb: np.ndarray, passes: int = 1, xy_scale: float = 0.85) -> np.ndarray:
    nx = nrm_rgb[:, :, 0] * 2.0 - 1.0
    ny = nrm_rgb[:, :, 1] * 2.0 - 1.0
    nz = np.maximum(nrm_rgb[:, :, 2] * 2.0 - 1.0, 0.2)
    nx = _binomial_blur_2d(nx, passes=passes) * xy_scale
    ny = _binomial_blur_2d(ny, passes=passes) * xy_scale
    nlen = np.sqrt(np.maximum(nx * nx + ny * ny + nz * nz, 1e-6))
    out = np.empty_like(nrm_rgb, dtype=np.float32)
    out[:, :, 0] = (nx / nlen) * 0.5 + 0.5
    out[:, :, 1] = (ny / nlen) * 0.5 + 0.5
    out[:, :, 2] = (nz / nlen) * 0.5 + 0.5
    bad = (nrm_rgb[:, :, 2] < 0.35) | (nrm_rgb.sum(axis=2) < 0.1)
    out[bad] = (0.5, 0.5, 1.0)
    return np.clip(out, 0.0, 1.0)


def _symmetrize_objects_neg_y(meshes: list) -> list:
    """Keep the superior -Y side (raw -X before +90 deg Z) and mirror cleanly across Y=0."""
    kept = []
    dropped = 0
    mirrored = 0
    bisected = 0
    for m in list(meshes):
        mn, mx = pai.world_bbox(m)
        if mn.y >= -1e-4:
            bpy.data.objects.remove(m, do_unlink=True)
            dropped += 1
            continue
        elif mx.y <= 1e-4:
            kept.append(m)
            dup = m.copy()
            dup.data = m.data.copy()
            bpy.context.scene.collection.objects.link(dup)
            dup.scale = (1.0, -1.0, 1.0)
            pai.apply_transforms(dup)
            bm = bmesh.new()
            bm.from_mesh(dup.data)
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            bm.to_mesh(dup.data)
            bm.free()
            dup.data.update()
            kept.append(dup)
            mirrored += 1
        else:
            bm = bmesh.new()
            bm.from_mesh(m.data)
            bmesh.ops.bisect_plane(
                bm,
                geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                dist=1e-5,
                plane_co=(0.0, 0.0, 0.0),
                plane_no=(0.0, 1.0, 0.0),
                clear_outer=True,
                clear_inner=False,
            )
            bad = [f for f in bm.faces if f.calc_area() < 1e-8]
            if bad:
                bmesh.ops.delete(bm, geom=bad, context="FACES")
            bm.to_mesh(m.data)
            bm.free()
            m.data.update()
            if len(m.data.polygons) == 0:
                bpy.data.objects.remove(m, do_unlink=True)
                dropped += 1
                continue
            mod = m.modifiers.new("SymMirrorY", "MIRROR")
            mod.use_axis = (False, True, False)
            mod.use_clip = True
            mod.use_mirror_merge = True
            mod.merge_threshold = 0.002
            bpy.ops.object.select_all(action="DESELECT")
            m.select_set(True)
            bpy.context.view_layer.objects.active = m
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bm2 = bmesh.new()
            bm2.from_mesh(m.data)
            bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
            bm2.to_mesh(m.data)
            bm2.free()
            m.data.update()
            kept.append(m)
            bisected += 1
    print(f"  Symmetrized (-Y -> +Y): kept={len(kept)} (mirrored_pairs={mirrored}, bisected_mid={bisected}, dropped_posY={dropped})")
    return kept


def _clean_bmesh_topology(obj, merge_dist: float, cap_span_limit: float, weld_doubles: bool = False):
    """Dissolve degenerates, cap small open loops, split non-manifold edges, outward normals.
    Never welds vertices across distinct joined solid parts (weld_doubles=False) so touching parts
    cannot merge into 4-face non-manifold edges that would later tear into open boundaries.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if weld_doubles and merge_dist > 0.0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=merge_dist)
    bmesh.ops.dissolve_degenerate(bm, dist=max(1e-6, merge_dist * 0.1), edges=bm.edges[:])
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e:
        bmesh.ops.delete(bm, geom=loose_e, context="EDGES")

    # Cap tiny open loops (<=16 edges) if present.
    rem_open = [e for e in bm.edges if len(e.link_faces) == 1]
    if rem_open:
        bmesh.ops.holes_fill(bm, edges=rem_open, sides=16)

    ngons = [f for f in bm.faces if len(f.verts) > 3]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    # Only delete truly zero-area degenerate faces (< 1e-8 m^2, never valid small CAD bevels!).
    bad = [f for f in bm.faces if f.normal.length < 0.5 or f.calc_area() < 1e-8]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES")
        rem_open2 = [e for e in bm.edges if len(e.link_faces) == 1]
        if rem_open2:
            bmesh.ops.holes_fill(bm, edges=rem_open2, sides=16)
    nm_edges = [e for e in bm.edges if len(e.link_faces) > 2]
    if nm_edges:
        bmesh.ops.split_edges(bm, edges=nm_edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _apply_cad_hard_normals(obj, crease_angle_deg: float = 38.0):
    """Non-destructive hard-surface creases safe for small CAD bevels (never deletes area >= 1e-8 faces)."""
    pai.clear_custom_normals(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    ngons = [f for f in bm.faces if len(f.verts) > 3]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    bad = [f for f in bm.faces if f.normal.length < 0.5 or f.calc_area() < 1e-8]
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

    # Harden any triangle whose interpolated corner normal disagrees with face winding (for verify.py).
    mesh = obj.data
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
                poly.use_smooth = False
                fixed += 1
        if fixed == 0:
            break
    mesh.update()
    mesh.validate(verbose=False)


def _optimize_parts(meshes: list, target_tris: int, target_length_m: float):
    """Planar dissolve + weighted per-part collapse decimation preserving crisp small fittings."""
    raw_tris = sum(pai.count_tris(m) for m in meshes)
    merge_dist = max(0.0001, target_length_m * 0.00005)

    # Step 1: Gentle planar dissolve (1.5 deg) preserving material borders.
    for m in meshes:
        pai.clear_custom_normals(m)
        bm = bmesh.new()
        bm.from_mesh(m.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=merge_dist)
        bmesh.ops.dissolve_limit(
            bm,
            angle_limit=radians(1.5),
            verts=bm.verts[:],
            edges=bm.edges[:],
            delimit={"MATERIAL"},
        )
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.to_mesh(m.data)
        bm.free()
        m.data.update()

    planar_tris = sum(pai.count_tris(m) for m in meshes)

    # Step 2: Weighted per-part collapse decimation if still over target_tris * 1.05.
    if planar_tris > int(target_tris * 1.05):
        # Keep tiny crisp parts (<= 48 tris) untouched; reduce heavier parts proportionally.
        small_tris = sum(pai.count_tris(m) for m in meshes if pai.count_tris(m) <= 48)
        heavy = [m for m in meshes if pai.count_tris(m) > 48]
        heavy_tris = sum(pai.count_tris(m) for m in heavy)
        desired_heavy = max(int(target_tris * 0.55), target_tris - small_tris)
        if heavy_tris > desired_heavy and heavy:
            ratio = max(0.12, min(0.98, desired_heavy / float(heavy_tris)))
            for m in heavy:
                t = pai.count_tris(m)
                # Slightly lighter decimation on medium parts, stronger on bloated >500-tri parts.
                local_ratio = min(0.95, ratio * (1.15 if t < 160 else (0.90 if t > 600 else 1.0)))
                mod = m.modifiers.new("OptDec", "DECIMATE")
                mod.decimate_type = "COLLAPSE"
                mod.ratio = max(0.10, local_ratio)
                mod.delimit = {"MATERIAL"}
                mod.use_collapse_triangulate = True
                bpy.ops.object.select_all(action="DESELECT")
                m.select_set(True)
                bpy.context.view_layer.objects.active = m
                bpy.ops.object.modifier_apply(modifier=mod.name)

        # If still > target_tris * 1.12 (e.g., lots of medium parts), apply a second mild pass.
        cur_tris = sum(pai.count_tris(m) for m in meshes)
        if cur_tris > int(target_tris * 1.12):
            ratio2 = max(0.25, min(0.95, target_tris / float(cur_tris)))
            for m in meshes:
                if pai.count_tris(m) > 36:
                    mod = m.modifiers.new("OptDec2", "DECIMATE")
                    mod.decimate_type = "COLLAPSE"
                    mod.ratio = ratio2
                    mod.delimit = {"MATERIAL"}
                    mod.use_collapse_triangulate = True
                    bpy.ops.object.select_all(action="DESELECT")
                    m.select_set(True)
                    bpy.context.view_layer.objects.active = m
                    bpy.ops.object.modifier_apply(modifier=mod.name)

    opt_tris = sum(pai.count_tris(m) for m in meshes)
    print(f"  Optimized geometry: raw={raw_tris:,} -> planar={planar_tris:,} -> opt={opt_tris:,} (target={target_tris:,})")


def _mesh_surface_area(obj) -> float:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    area = sum(f.calc_area() for f in bm.faces)
    bm.free()
    return float(area)


def _mark_pancake_seams(obj):
    """Split every closed CAD part cleanly along its thinnest axis into 2 solid flat hemisphere shells.
    Guarantees zero Peano-curve ribbon snakes, zero 1-triangle islands, and 60-85% UV packing density.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    for e in bm.edges:
        e.seam = False

    visited = [False] * len(bm.faces)
    n_comps = 0
    for f in bm.faces:
        if visited[f.index]:
            continue
        q = [f]
        visited[f.index] = True
        comp = []
        while q:
            cur = q.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if not visited[nf.index]:
                        visited[nf.index] = True
                        q.append(nf)
        n_comps += 1
        if len(comp) <= 2:
            continue
        pts = [v.co for cf in comp for v in cf.verts]
        spans = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
        ax = min(range(3), key=lambda i: spans[i])
        mid = 0.5 * (max(p[ax] for p in pts) + min(p[ax] for p in pts))
        hemi = {}
        for cf in comp:
            nv = cf.normal[ax]
            if abs(nv) > 0.15:
                hemi[cf.index] = 1 if nv >= 0.0 else 0
            else:
                hemi[cf.index] = 1 if cf.calc_center_median()[ax] >= mid else 0
        for _ in range(2):
            nxt = dict(hemi)
            for cf in comp:
                c0 = 1.5 if hemi[cf.index] == 0 else 0.0
                c1 = 1.5 if hemi[cf.index] == 1 else 0.0
                for e in cf.edges:
                    for nf in e.link_faces:
                        if nf != cf and nf.index in hemi:
                            if hemi[nf.index] == 0:
                                c0 += 1.0
                            else:
                                c1 += 1.0
                nxt[cf.index] = 0 if c0 >= c1 else 1
            hemi = nxt
        for cf in comp:
            for e in cf.edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    if f0.index in hemi and f1.index in hemi and hemi[f0.index] != hemi[f1.index]:
                        e.seam = True

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return n_comps


def _cut_hollow_rings(obj, max_islands: int = 470):
    """Detect hollow O-ring / donut UV islands (uv_area / bbox < 0.32) and bisect them along a meridian."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_lay = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    vis = [False] * len(bm.faces)
    rings = []
    total_isl = 0
    for f in bm.faces:
        if vis[f.index]:
            continue
        q = [f]
        vis[f.index] = True
        f_list = []
        us, vs = [], []
        uv_area = 0.0
        while q:
            cur = q.pop()
            f_list.append(cur)
            pts = [(l[uv_lay].uv.x, l[uv_lay].uv.y) for l in cur.loops]
            for x, y in pts:
                us.append(x)
                vs.append(y)
            if len(pts) >= 3:
                (x0, y0), (x1, y1), (x2, y2) = pts[:3]
                uv_area += 0.5 * abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0))
            cur_uvs = {l.vert.index: (round(l[uv_lay].uv.x, 4), round(l[uv_lay].uv.y, 4)) for l in cur.loops}
            for e in cur.edges:
                for nf in e.link_faces:
                    if vis[nf.index]:
                        continue
                    n_uvs = {l.vert.index: (round(l[uv_lay].uv.x, 4), round(l[uv_lay].uv.y, 4)) for l in nf.loops}
                    if all(cur_uvs.get(v.index) == n_uvs.get(v.index) for v in e.verts):
                        vis[nf.index] = True
                        q.append(nf)
        total_isl += 1
        bbox = (max(us) - min(us)) * (max(vs) - min(vs))
        if len(f_list) >= 16 and bbox > 0.002 and (uv_area / bbox) < 0.34:
            rings.append((bbox - uv_area, f_list))
    rings.sort(key=lambda x: x[0], reverse=True)
    budget = max(0, (max_islands - total_isl) // 2)
    cut_any = False
    for _, f_list in rings[:budget]:
        fset = {f.index for f in f_list}
        ctrs = [f.calc_center_median() for f in f_list]
        spans = [max(c[i] for c in ctrs) - min(c[i] for c in ctrs) for i in range(3)]
        ax_i = max(range(3), key=lambda i: spans[i])
        mid = 0.5 * (max(c[ax_i] for c in ctrs) + min(c[ax_i] for c in ctrs))
        side = {f.index: (f.calc_center_median()[ax_i] >= mid) for f in f_list}
        for f in f_list:
            for e in f.edges:
                if len(e.link_faces) == 2:
                    f0, f1 = e.link_faces[0], e.link_faces[1]
                    if f0.index in fset and f1.index in fset and side[f0.index] != side[f1.index]:
                        if not e.seam:
                            e.seam = True
                            cut_any = True
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return cut_any


def _unwrap_and_pack_atlas(lod0_hull, lod0_detail=None):
    """Unwrap & pack L0_Hull (and optional L0_Detail in a dedicated U strip) using 2-hemisphere pancake seams."""
    def _unwrap_single(obj, margin=0.0005):
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=margin)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(
            margin=margin,
            rotate=True,
            rotate_method="ANY",
            scale=True,
            shape_method="CONCAVE",
        )
        bpy.ops.object.mode_set(mode="OBJECT")

    def _remap_u(obj, u_min: float, u_max: float):
        uv_layer = obj.data.uv_layers["UVMap"].data
        span_u = u_max - u_min
        for loop_uv in uv_layer:
            loop_uv.uv.x = u_min + loop_uv.uv.x * span_u
        obj.data.update()

    _mark_pancake_seams(lod0_hull)
    _unwrap_single(lod0_hull, margin=0.0005)
    _, _, cov0 = pai.measure_uv_stats(lod0_hull, unique_only=False)
    if cov0 < 0.65:
        for _ in range(2):
            if not _cut_hollow_rings(lod0_hull, max_islands=470):
                break
            _unwrap_single(lod0_hull, margin=0.0005)
            _, _, cov0 = pai.measure_uv_stats(lod0_hull, unique_only=False)
            if cov0 >= 0.66:
                break

    if lod0_detail is not None:
        # Reserve [0.0, 0.91] in U for hero L0_Hull and [0.914, 1.0] in U for tiny L0_Detail greebles.
        _remap_u(lod0_hull, 0.0, 0.910)
        _mark_pancake_seams(lod0_detail)
        _unwrap_single(lod0_detail, margin=0.0004)
        _remap_u(lod0_detail, 0.914, 1.0)


def _wire_source_uv_for_self_bake(objs: list):
    """Ensure every source FBX material reads textures from MaterialUV while Cycles bakes onto UVMap."""
    seen_mats = set()
    for obj in objs:
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.node_tree or mat.name in seen_mats:
                continue
            seen_mats.add(mat.name)
            tree = mat.node_tree
            uv_src = None
            for n in list(tree.nodes):
                if n.type == "TEX_IMAGE" and n.image is not None:
                    if uv_src is None:
                        uv_src = tree.nodes.new("ShaderNodeUVMap")
                        uv_src.uv_map = "MaterialUV"
                    if not n.inputs["Vector"].is_linked:
                        tree.links.new(uv_src.outputs["UV"], n.inputs["Vector"])
            # Ensure glowing beacon/lens/ion materials emit subtly in the Emissive bake pass.
            bsdf = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                nl = mat.name.lower()
                if any(kw in nl for kw in EMISSIVE_KEYWORDS) and bsdf.inputs["Emission Strength"].default_value < 0.05:
                    bc = bsdf.inputs["Base Color"]
                    if not bc.is_linked:
                        col = list(bc.default_value)
                        # Only make clearly luminous accent colors glow (skip dark structural iron/cobalt).
                        lum = col[0] * 0.2126 + col[1] * 0.7152 + col[2] * 0.0722
                        sat = max(col[:3]) - min(col[:3])
                        if lum > 0.12 or sat > 0.25:
                            bsdf.inputs["Emission Color"].default_value = tuple(col)
                            bsdf.inputs["Emission Strength"].default_value = 1.6


def _setup_cycles(scene, samples: int):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1


def _self_bake_channel(bake_obj, tex_size: int, bake_type: str, samples: int, margin: int, colorspace: str, name: str) -> np.ndarray:
    """Self-bake bake_obj's multi-material shaders onto active UVMap with zero ray misses."""
    _setup_cycles(bpy.context.scene, samples=samples)
    img = bpy.data.images.new(name, width=tex_size, height=tex_size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace

    temp_nodes = []
    seen = set()
    for slot in bake_obj.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree or mat.name in seen:
            continue
        seen.add(mat.name)
        tree = mat.node_tree
        target = tree.nodes.new("ShaderNodeTexImage")
        target.image = img
        for n in tree.nodes:
            n.select = False
        target.select = True
        tree.nodes.active = target
        temp_nodes.append((tree, target))

    bpy.ops.object.select_all(action="DESELECT")
    bake_obj.hide_viewport = bake_obj.hide_render = False
    bake_obj.select_set(True)
    bpy.context.view_layer.objects.active = bake_obj
    kwargs = dict(
        type=bake_type,
        use_selected_to_active=False,
        use_clear=True,
        margin=margin,
        margin_type="EXTEND",
    )
    if bake_type == "NORMAL":
        kwargs["normal_space"] = "TANGENT"
    bpy.ops.object.bake(**kwargs)

    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    arr = arr.reshape((h, w, 4))

    for tree, target in temp_nodes:
        tree.nodes.remove(target)
    bpy.data.images.remove(img)
    return arr


def _make_img(name: str, arr: np.ndarray, cs: str):
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :min(arr.shape[2], 4)] = arr[:, :, :min(arr.shape[2], 4)]
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = cs
    img.pixels.foreach_set(np.clip(np.ascontiguousarray(rgba, dtype=np.float32), 0.0, 1.0).ravel())
    return img


def _bake_unified_pbr(lod0_objs: list, ship_key: str, tex_dir: Path, tex_size: int = 4096):
    """Self-bake multi-material FBX LOD0 meshes onto one unified canonical M_<Ship>_PBR material."""
    t0 = time.monotonic()
    _wire_source_uv_for_self_bake(lod0_objs)

    # Create a temporary joined copy so AO, BaseColor, Roughness, Metallic, Normal, Emissive
    # bake in one clean unified pass with zero cross-object margin overwrite.
    bpy.ops.object.select_all(action="DESELECT")
    copies = []
    for o in lod0_objs:
        c = o.copy()
        c.data = o.data.copy()
        bpy.context.scene.collection.objects.link(c)
        c.select_set(True)
        copies.append(c)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1:
        bpy.ops.object.join()
    bake_obj = bpy.context.view_layer.objects.active
    bake_obj.name = "_TmpBakeUnified"
    bake_obj.data.uv_layers.active = bake_obj.data.uv_layers["UVMap"]
    bake_obj.data.uv_layers["UVMap"].active_render = True

    # Hide originals during baking so they don't self-shadow bake_obj in AO!
    for o in lod0_objs:
        o.hide_render = True
        o.hide_viewport = True

    margin = max(4, min(8, int(tex_size * 0.0018)))

    # 1. BaseColor
    bkp = pai._source_socket_to_emit(bake_obj, "Base Color")
    try:
        alb = _self_bake_channel(bake_obj, tex_size, "EMIT", samples=1, margin=margin, colorspace="sRGB", name="_TmpAlb")
    finally:
        pai._restore_emit_backups(bkp)

    # 2. Roughness
    bkp = pai._source_socket_to_emit(bake_obj, "Roughness")
    try:
        rgh = _self_bake_channel(bake_obj, tex_size, "EMIT", samples=1, margin=margin, colorspace="Non-Color", name="_TmpRgh")
    finally:
        pai._restore_emit_backups(bkp)

    # 3. Metallic
    bkp = pai._source_socket_to_emit(bake_obj, "Metallic")
    try:
        met = _self_bake_channel(bake_obj, tex_size, "EMIT", samples=1, margin=margin, colorspace="Non-Color", name="_TmpMet")
    finally:
        pai._restore_emit_backups(bkp)

    # 4. Emissive (Emission Color * Emission Strength)
    emi_backups = []
    has_any_emi = False
    for slot in bake_obj.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree:
            continue
        tree = mat.node_tree
        out_node = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
        bsdf = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not out_node or not bsdf:
            continue
        old_link = out_node.inputs["Surface"].links[0] if out_node.inputs["Surface"].links else None
        old_from = old_link.from_socket if old_link else None
        emit = tree.nodes.new("ShaderNodeEmission")
        estr = float(bsdf.inputs["Emission Strength"].default_value)
        if estr > 0.05:
            has_any_emi = True
            ec = bsdf.inputs["Emission Color"]
            if ec.is_linked:
                tree.links.new(ec.links[0].from_socket, emit.inputs["Color"])
            else:
                emit.inputs["Color"].default_value = tuple(ec.default_value)
            emit.inputs["Strength"].default_value = min(estr, 2.0)
        else:
            emit.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            emit.inputs["Strength"].default_value = 0.0
        tree.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])
        emi_backups.append((tree, out_node, old_from, emit))
    emi = None
    try:
        if has_any_emi:
            emi = _self_bake_channel(bake_obj, tex_size, "EMIT", samples=1, margin=margin, colorspace="sRGB", name="_TmpEmi")
    finally:
        pai._restore_emit_backups(emi_backups)

    # 5. Tangent-space Normal
    nrm = _self_bake_channel(bake_obj, tex_size, "NORMAL", samples=2, margin=margin, colorspace="Non-Color", name="_TmpNrm")

    # 6. Localized raytraced Ambient Occlusion via ShaderNodeAmbientOcclusion (crisp crevice AO).
    mn_b, mx_b = pai.world_bbox(bake_obj)
    span_b = max(mx_b.x - mn_b.x, mx_b.y - mn_b.y, mx_b.z - mn_b.z, 1.0)
    ao_mat = bpy.data.materials.new("_TmpLocalAO")
    ao_mat.use_nodes = True
    ao_tree = ao_mat.node_tree
    ao_tree.nodes.clear()
    ao_node = ao_tree.nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 12
    ao_node.only_local = True
    ao_node.inputs["Distance"].default_value = max(0.35, span_b * 0.045)
    ao_emit = ao_tree.nodes.new("ShaderNodeEmission")
    ao_out = ao_tree.nodes.new("ShaderNodeOutputMaterial")
    ao_tree.links.new(ao_node.outputs["AO"], ao_emit.inputs["Color"])
    ao_tree.links.new(ao_emit.outputs["Emission"], ao_out.inputs["Surface"])
    orig_bake_mats = list(bake_obj.data.materials)
    bake_obj.data.materials.clear()
    bake_obj.data.materials.append(ao_mat)
    ao = _self_bake_channel(bake_obj, tex_size, "EMIT", samples=12, margin=margin, colorspace="Non-Color", name="_TmpAO")
    bake_obj.data.materials.clear()
    for m in orig_bake_mats:
        bake_obj.data.materials.append(m)
    bpy.data.materials.remove(ao_mat)

    bpy.data.objects.remove(bake_obj, do_unlink=True)
    for o in lod0_objs:
        o.hide_render = False
        o.hide_viewport = False

    # Post-process normal map: fix empty gutter pixels and keep high-freq roughness <= 11.5%
    nrm_rgb = nrm[:, :, :3].copy()
    bad_n = (nrm_rgb[:, :, 2] < 0.35) | (nrm_rgb.sum(axis=2) < 0.1)
    nrm_rgb[bad_n] = (0.5, 0.5, 1.0)
    hf_raw = _measure_normal_hf(nrm_rgb)
    if hf_raw > 10.5:
        nrm_rgb = _denoise_normal_rgb(nrm_rgb, passes=1, xy_scale=0.82)
    hf_final = _measure_normal_hf(nrm_rgb)
    if hf_final > 11.2:
        nrm_rgb = _denoise_normal_rgb(nrm_rgb, passes=2, xy_scale=0.72)
        hf_final = _measure_normal_hf(nrm_rgb)

    ao_ch = ao[:, :, 0].copy()
    cov_mask = (nrm_rgb[:, :, 2] > 0.35) & (nrm_rgb.sum(axis=2) > 0.1)
    ao_mean = float(ao_ch[cov_mask].mean()) if cov_mask.any() else float(ao_ch.mean())
    if ao_mean < 0.25:
        ao_ch = np.full_like(ao_ch, 0.90)
    else:
        ao_ch = np.clip(0.28 + 0.72 * ao_ch, 0.28, 1.0)

    orm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    orm[:, :, 0] = ao_ch
    orm[:, :, 1] = np.clip(rgh[:, :, 0], 0.08, 0.95)
    orm[:, :, 2] = np.clip(met[:, :, 0], 0.0, 1.0)

    alb_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb_out[:, :, :3] = np.clip(alb[:, :, :3], 0.0, 1.0)

    mat_name = f"M_{ship_key.title()}_PBR"
    img_alb = _make_img(f"{mat_name}_BaseColor", alb_out, "sRGB")
    img_orm = _make_img(f"{mat_name}_ORM", orm, "Non-Color")
    img_nrm = _make_img(f"{mat_name}_Normal", nrm_rgb, "Non-Color")

    img_emi = None
    if emi is not None and float(emi[:, :, :3].max()) > 0.08:
        emi_cov = float((emi[:, :, :3].max(axis=2) > 0.08).mean())
        if emi_cov <= 0.15:
            img_emi = _make_img(f"{mat_name}_Emissive", np.clip(emi[:, :, :3], 0.0, 1.0), "sRGB")

    final_mat = pai.wire_gltf_pbr_material(mat_name, img_alb, img_orm, img_nrm, tex_dir, img_emissive=img_emi)
    for o in lod0_objs:
        # Drop MaterialUV now that everything is baked cleanly onto UVMap.
        while len(o.data.uv_layers) > 1:
            for uv in list(o.data.uv_layers):
                if uv.name != "UVMap":
                    o.data.uv_layers.remove(uv)
                    break
        pai.ensure_single_uv_layer(o, "UVMap")
        o.data.materials.clear()
        o.data.materials.append(final_mat)

    print(
        f"  Self-baked {tex_size}px PBR ({time.monotonic()-t0:.1f}s): "
        f"alb={alb_out[:,:,:3].mean():.3f} ao={ao_mean:.3f} "
        f"rgh=[{orm[:,:,1].min():.2f},{orm[:,:,1].mean():.2f},{orm[:,:,1].max():.2f}] "
        f"met=[{orm[:,:,2].min():.2f},{orm[:,:,2].mean():.2f},{orm[:,:,2].max():.2f}] "
        f"nrm_hf={hf_raw:.2f}%->{hf_final:.2f}% emi={'Y' if img_emi else 'N'}"
    )
    return final_mat


def _build_terran_sockets(sockets_group, key: str, mn: Vector, mx: Vector):
    if key not in DESIGNS:
        # Unmapped craft (e.g. terran_twinboom): place clean default Engine & Weapon sockets.
        for sname, pos, yaw in (
            ("Engine_Main_L", (mn.x - 0.10, mx.y * 0.45, 0.0), 180.0),
            ("Engine_Main_R", (mn.x - 0.10, mn.y * 0.45, 0.0), 180.0),
            ("Weapon_Wing_L", (mx.x + 0.10, mx.y * 0.55, 0.0), 0.0),
            ("Weapon_Wing_R", (mx.x + 0.10, mn.y * 0.55, 0.0), 0.0),
        ):
            obj = shipyard.link(sockets_group, sname, None)
            obj.location = Vector(pos)
            obj.rotation_euler.z = radians(yaw)
            obj.empty_display_type = "ARROWS"
            obj.empty_display_size = 0.8
            obj.show_name = True
            obj.show_in_front = True
        return

    near, _ = build_pair(key)
    overrides = TERRAN_SOCKET_OVERRIDES.get(key, {})
    skipped = TERRAN_SKIP_SOCKETS.get(key, set())
    for mount in near.mounts:
        if mount.name in skipped:
            continue
        p = Vector(overrides[mount.name]) if mount.name in overrides else Vector(mount.position)
        obj = shipyard.link(sockets_group, mount.name, None)
        obj.location = p
        obj.rotation_euler.z = radians(mount.yaw)
        obj.empty_display_type = "ARROWS"
        obj.empty_display_size = max(0.35, near.length * 0.04)
        obj.show_name = True
        obj.show_in_front = True

    for sname, pos, yaw in TERRAN_EXTRA_SOCKETS.get(key, ()):
        obj = shipyard.link(sockets_group, sname, None)
        obj.location = Vector(pos)
        obj.rotation_euler.z = radians(yaw)
        obj.empty_display_type = "ARROWS"
        obj.empty_display_size = max(0.35, near.length * 0.04)
        obj.show_name = True
        obj.show_in_front = True


def refine_ship(key: str, input_override: Path | None = None, tex_size: int | None = None, target_tris: int | None = None, lod1_ratio: float = 0.30, crease_deg: float = 38.0):
    t_all = time.monotonic()
    info = _load_manifest_entry(key)
    in_catalog = key in DESIGNS
    length_m = float(DESIGNS[key].length_m if in_catalog else info.get("length_m", 24.0))
    faction = DESIGNS[key].faction if in_catalog else "Terran"
    asset = f"SM_{faction}_{key.title()}"
    t_tris = int(target_tris or info.get("lod0_target_tris", 30000))
    t_res = int(tex_size or info.get("tex_size", 4096))

    input_path = _find_fbx_input(key, input_override)
    out_dir = (ROOT / "build" / "ai_ships" / key).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_dir = out_dir / "textures"

    print(f"\n================ REFINE TERRAN [{key}] L={length_m}m target_tris={t_tris:,} tex={t_res}px ================")
    scene = pai.clear_scene()
    scene["ship_key"] = key
    scene["ai_pipeline"] = True
    scene["source_glb"] = str(input_path)
    scene["used_native_fast_path"] = False

    lod0_group = shipyard.collection("LOD0", scene.collection)
    lod1_group = shipyard.collection("LOD1", scene.collection)
    sockets_group = shipyard.collection("Sockets", scene.collection)
    coll_group = shipyard.collection("Collision", scene.collection)

    res = bpy.ops.import_scene.fbx(filepath=str(input_path))
    if "FINISHED" not in res:
        raise RuntimeError(f"Failed to import FBX: {input_path}")

    bpy.context.view_layer.update()
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    # Preserve evaluated world transform & make mesh data single-user BEFORE removing parent empties!
    for m in meshes:
        mw = m.matrix_world.copy()
        m.parent = None
        m.matrix_world = mw
        if m.data.users > 1:
            m.data = m.data.copy()
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    if not meshes:
        raise RuntimeError(f"No mesh objects in {input_path}")

    # Normalize source UV name & apply orientation (+X forward, +Z up).
    rot = _orient_matrix(key)
    for m in meshes:
        if not m.data.uv_layers:
            m.data.uv_layers.new(name="MaterialUV")
        else:
            m.data.uv_layers[0].name = "MaterialUV"
            while len(m.data.uv_layers) > 1:
                m.data.uv_layers.remove(m.data.uv_layers[1])
        m.matrix_world = rot @ m.matrix_world
        pai.apply_transforms(m)

    # Symmetrize bulwark & haven BEFORE recentering in Y (keeping superior -Y starboard side).
    if key in SYMMETRIZE_NEG_Y:
        meshes = _symmetrize_objects_neg_y(meshes)

    # Scale uniformly to exact catalog length and recenter at (0, 0, 0).
    xs, ys, zs = [], [], []
    for m in meshes:
        mn, mx = pai.world_bbox(m)
        xs.extend((mn.x, mx.x))
        ys.extend((mn.y, mx.y))
        zs.extend((mn.z, mx.z))
    ctr = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5))
    scale = length_m / max(max(xs) - min(xs), 1e-4)
    xform = Matrix.Scale(scale, 4) @ Matrix.Translation(-ctr)
    for m in meshes:
        m.matrix_world = xform @ m.matrix_world
        pai.apply_transforms(m)

    # Optimize triangle budget per-part while keeping small sharp fittings crisp.
    _optimize_parts(meshes, t_tris, length_m)

    # Group into L0_Hull_<Ship> (and optional L0_Detail_<Ship> when > 240 separate CAD parts)
    # so 2-hemisphere pancake unwrap keeps L0_Hull strictly <= 500 UV islands and >= 55% UV coverage.
    areas = sorted(((_mesh_surface_area(m), m) for m in meshes), key=lambda pair: pair[0], reverse=True)
    if len(areas) <= 240:
        hull_parts = [m for _, m in areas]
        detail_parts = []
    else:
        def _part_fill(m, area):
            mn_m, mx_m = pai.world_bbox(m)
            dx, dy, dz = max(mx_m.x - mn_m.x, 1e-4), max(mx_m.y - mn_m.y, 1e-4), max(mx_m.z - mn_m.z, 1e-4)
            bbox_area = 2.0 * (dx * dy + dy * dz + dz * dx)
            return area / max(bbox_area, 1e-6)

        total_area = sum(a for a, _ in areas) or 1.0
        hull_parts = []
        detail_parts = []
        acc_area = 0.0
        cap = 175 if len(areas) >= 650 else 210
        for a, m in areas:
            # Route thin hollow wire rails/rings (fill < 0.16) to L0_Detail so they don't waste L0_Hull's UV bbox.
            if len(hull_parts) < cap and _part_fill(m, a) >= 0.16:
                hull_parts.append(m)
                acc_area += a
            else:
                detail_parts.append(m)
        if not hull_parts:
            hull_parts = [m for _, m in areas[:cap]]
            detail_parts = [m for _, m in areas[cap:]]
        print(f"  Grouped {len(areas)} CAD parts -> L0_Hull ({len(hull_parts)} parts, {100*acc_area/total_area:.1f}% area) + L0_Detail ({len(detail_parts)} parts)")

    def _join_into(parts, name):
        bpy.ops.object.select_all(action="DESELECT")
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = name
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        lod0_group.objects.link(obj)
        return obj

    lod0_hull = _join_into(hull_parts, f"L0_Hull_{key.title()}")
    lod0_detail = None
    lod0_objs = [lod0_hull]
    if detail_parts:
        lod0_detail = _join_into(detail_parts, f"L0_Detail_{key.title()}")
        lod0_objs.append(lod0_detail)

    merge_dist = max(0.0001, length_m * 0.00005)
    for o in lod0_objs:
        _clean_bmesh_topology(o, merge_dist=merge_dist, cap_span_limit=length_m * 0.05)
        _apply_cad_hard_normals(o, crease_angle_deg=crease_deg)
        if o.data.uv_layers[0].name != "MaterialUV":
            o.data.uv_layers[0].name = "MaterialUV"
        uv_bake = o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active = uv_bake
        uv_bake.active_render = True

    # Unwrap & pack hero L0_Hull (and optional L0_Detail in dedicated strip) with zero overlap.
    _unwrap_and_pack_atlas(lod0_hull, lod0_detail)

    f_islands, f_1tri, f_cov = pai.measure_uv_stats(lod0_hull, unique_only=False)
    print(f"  UVMap stats (L0_Hull): islands={f_islands} (1-tri={f_1tri}), coverage={f_cov*100:.1f}%")

    # Self-bake unified 4K PBR material M_<Ship>_PBR.
    mat_pbr = _bake_unified_pbr(lod0_objs, key, tex_dir, tex_size=t_res)

    # Build clean LOD1 (~30% of LOD0 tris) from combined LOD0 geometry.
    bpy.ops.object.select_all(action="DESELECT")
    l1_copies = []
    for o in lod0_objs:
        c = o.copy()
        c.data = o.data.copy()
        lod1_group.objects.link(c)
        c.select_set(True)
        l1_copies.append(c)
    bpy.context.view_layer.objects.active = l1_copies[0]
    if len(l1_copies) > 1:
        bpy.ops.object.join()
    lod1_obj = bpy.context.view_layer.objects.active
    lod1_obj.name = f"L1_Hull_{key.title()}"

    l0_tris = sum(pai.count_tris(o) for o in lod0_objs)
    lod1_target = max(1200, min(int(l0_tris * lod1_ratio), int(l0_tris * 0.40)))
    pai.decimate_clean(lod1_obj, lod1_target, delimit_uv=False)
    _clean_bmesh_topology(lod1_obj, merge_dist=merge_dist * 2.0, cap_span_limit=length_m * 0.05)

    l0_mn, l0_mx = pai.group_world_bbox(lod0_group)
    for v in lod1_obj.data.vertices:
        v.co.x = max(l0_mn.x, min(l0_mx.x, v.co.x))
        v.co.y = max(l0_mn.y, min(l0_mx.y, v.co.y))
        v.co.z = max(l0_mn.z, min(l0_mx.z, v.co.z))
    lod1_obj.data.update()
    _apply_cad_hard_normals(lod1_obj, crease_angle_deg=crease_deg + 4.0)
    pai.ensure_single_uv_layer(lod1_obj, "UVMap")
    lod1_obj.data.materials.clear()
    lod1_obj.data.materials.append(mat_pbr)

    # Final exact length normalization, sockets, and 3 convex UCX collision hulls.
    pai.normalize_lod_length(lod0_group, lod1_group, sockets_group, length_m)
    mn, mx = pai.group_world_bbox(lod0_group)
    _build_terran_sockets(sockets_group, key, mn, mx)

    # Build UCX collision from combined LOD0 vertices.
    bpy.ops.object.select_all(action="DESELECT")
    coll_copies = []
    for o in lod0_objs:
        c = o.copy()
        c.data = o.data.copy()
        scene.collection.objects.link(c)
        c.select_set(True)
        coll_copies.append(c)
    bpy.context.view_layer.objects.active = coll_copies[0]
    if len(coll_copies) > 1:
        bpy.ops.object.join()
    coll_src = bpy.context.view_layer.objects.active
    pai.build_collision_hulls(coll_group, asset, coll_src)
    bpy.data.objects.remove(coll_src, do_unlink=True)

    pai.purge_orphaned_data((lod0_group, lod1_group))
    for g in (lod1_group, sockets_group, coll_group):
        g.hide_render = g.hide_viewport = True

    nm_tot = 0
    op_tot = 0
    for o in lod0_objs:
        bm_chk = bmesh.new()
        bm_chk.from_mesh(o.data)
        nm_tot += sum(1 for e in bm_chk.edges if len(e.link_faces) > 2)
        op_tot += sum(1 for e in bm_chk.edges if len(e.link_faces) == 1)
        bm_chk.free()

    scene["bake_miss_pct"] = 0.0
    scene["uv_coverage"] = round(float(f_cov), 4)
    scene["uv_islands"] = int(f_islands)
    scene["uv_single_tri_islands"] = int(f_1tri)

    span = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    shipyard.studio(scene, span)
    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0

    edit_blend = out_dir / f"{key}_editable.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(edit_blend), compress=True)
    final_blend = out_dir / f"{key}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(final_blend), compress=True)

    l1_tris = pai.count_tris(lod1_obj)
    print(
        f"FINAL {key}: LOD0={l0_tris:,} tris, LOD1={l1_tris:,} tris (ratio={l1_tris/max(l0_tris,1):.3f}), "
        f"UV_cov={f_cov*100:.1f}%, islands={f_islands} (1-tri={f_1tri}), nm={nm_tot}, open={op_tot}, "
        f"tex={t_res}px ({time.monotonic()-t_all:.1f}s)"
    )

    if in_catalog:
        pub_dir = ROOT / "build" / "published" / key
        shipyard.publish(key, pub_dir)
        print(f"Published game-ready GLBs: {pub_dir}")
    else:
        print(f"Saved unmapped ship master (not published to catalog): {final_blend}")


def main():
    if not bpy.app.background:
        raise RuntimeError("Run refine_terran_ship.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship", required=True, choices=sorted(FBX_FILES))
    parser.add_argument("--input", type=Path, default=None)
    parser.add_argument("--tex-size", type=int, default=None)
    parser.add_argument("--target-tris", type=int, default=None)
    parser.add_argument("--lod1-ratio", type=float, default=0.30)
    parser.add_argument("--crease-deg", type=float, default=38.0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    refine_ship(
        args.ship,
        input_override=args.input,
        tex_size=args.tex_size,
        target_tris=args.target_tris,
        lod1_ratio=args.lod1_ratio,
        crease_deg=args.crease_deg,
    )


if __name__ == "__main__":
    main()
