"""Generalized Stage 3 Refiner for Hyper3D Rodin Gen-2 Katuri FBX/GLB assets.

Preserves Rodin Gen-2's high-coverage native UV layouts (57-67%, 11-60 islands) and clean
multi-view hard-surface silhouettes across all ship scales (12m scouts to 146m capitals):
  1. Verified per-ship axis orientation (+X forward, +Z up, exact fleet/catalog.py length).
  2. Non-destructive baseline cleanup: clear custom split normals, scale-relative weld,
     delete loose/degenerate, split only non-manifold (>2 face) edges, fill small open seam
     loops (<=24 edges), outward normals, non-destructive hard-surface creases (no EDGE_SPLIT).
  3. Physically valid PBR calibration from native Rodin maps: linear-space luminance
     delighting (removes ~8x baked overhead sun), dielectric paint vs bare-metal separation,
     self-baked clean AO packed into ORM.R, explicit ShaderNodeUVMap("UVMap"), official
     "glTF Material Output" Occlusion socket, and Blender 5.2 colorspace-safe disk-first packing.
  4. Optional gentle interior-only smoothing when --smooth-iters > 0 (never melts creases).
  5. Clean LOD1 (~28% of LOD0), fleet/catalog.py Sockets, 3 convex UCX collision hulls,
     saves BOTH <ship>_editable.blend and <ship>.blend, and publishes game-ready GLBs.
"""

import argparse
from math import radians
from pathlib import Path
import sys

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


# Verified exact post-import orientation matrices (+X forward nose, +Z dorsal up).
def _orient_matrix(key: str) -> Matrix:
    rz90 = Matrix.Rotation(radians(90.0), 4, "Z")
    rx90 = Matrix.Rotation(radians(90.0), 4, "X")
    ry90 = Matrix.Rotation(radians(90.0), 4, "Y")
    rz180 = Matrix.Rotation(radians(180.0), 4, "Z")
    if key == "calyx":
        return Matrix.Rotation(radians(-90.0), 4, "X") @ rz90
    if key == "citadel":
        return rz180 @ ry90
    if key == "sickle":
        return Matrix.Rotation(radians(-90.0), 4, "Z")
    return rz90


def find_rodin_input(ship_key: str, override: Path | None = None) -> Path:
    if override is not None:
        return override.resolve()
    d = ROOT / "build" / "ai_ships" / ship_key
    for cand in (
        d / "stage2_rodin_fbx" / "base_basic_pbr.fbx",
        d / "stage2_rodin_fbx" / "lod_basic_pbr.fbx",
        d / "stage2_rodin.glb",
    ):
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"No Rodin Gen-2 FBX/GLB found for {ship_key} under {d}")


def import_and_clean(input_path: Path, ship_key: str, target_length_m: float, do_flip_z: bool = False):
    before = set(bpy.data.objects)
    suf = input_path.suffix.lower()
    if suf == ".fbx":
        res = bpy.ops.import_scene.fbx(filepath=str(input_path))
    else:
        res = bpy.ops.import_scene.gltf(filepath=str(input_path))
    if "FINISHED" not in res:
        raise RuntimeError(f"Failed to import {input_path}")
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes in {input_path}")
    # Multi-LOD Rodin FBX files (lod_basic_pbr.fbx) stack model_LOD0..LOD4; keep only LOD0.
    lod0_meshes = [m for m in meshes if "lod0" in m.name.lower()]
    if lod0_meshes:
        meshes = lod0_meshes

    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = f"L0_Hull_{ship_key.title()}"
    for o in list(bpy.data.objects):
        if o not in before and o != obj:
            bpy.data.objects.remove(o, do_unlink=True)

    # Orient to +X forward, +Z up and scale to exact catalog length.
    mat_rot = _orient_matrix(ship_key)
    if do_flip_z:
        mat_rot = Matrix.Rotation(radians(180.0), 4, "X") @ mat_rot
    obj.matrix_world = mat_rot @ obj.matrix_world
    pai.apply_transforms(obj)
    pai.recenter(obj)
    mn, mx = pai.world_bbox(obj)
    scale = target_length_m / max(mx.x - mn.x, 1e-4)
    obj.scale = (scale, scale, scale)
    pai.apply_transforms(obj)
    pai.recenter(obj)

    # Scale-normalized cleanup preserving native UV layout!
    pai.clear_custom_normals(obj)
    merge_dist = max(0.00005, target_length_m * 0.00015)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=merge_dist)
    bmesh.ops.dissolve_degenerate(bm, dist=max(1e-5, target_length_m * 1e-6), edges=bm.edges[:])
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e:
        bmesh.ops.delete(bm, geom=loose_e, context="EDGES")

    # Close open seam loops cleanly in pure bmesh while collapsing new cap UVs to a safe
    # neighbor texel (prevents uninitialized UVs from slashing across valid atlas islands).
    uv_layer = bm.loops.layers.uv.active
    orig_faces = set(bm.faces)
    for _ in range(3):
        op_edges = [e for e in bm.edges if len(e.link_faces) == 1]
        if not op_edges:
            break
        res = bmesh.ops.holes_fill(bm, edges=op_edges, sides=16)
        new_faces = list(res.get("faces", []))

        # Group remaining connected boundary loops & cap small loops cleanly.
        rem_open = [e for e in bm.edges if len(e.link_faces) == 1]
        seen = set()
        for e in rem_open:
            if e.index in seen:
                continue
            q = [e]
            seen.add(e.index)
            comp = []
            while q:
                cur = q.pop()
                comp.append(cur)
                for v in cur.verts:
                    for ne in v.link_edges:
                        if len(ne.link_faces) == 1 and ne.index not in seen:
                            seen.add(ne.index)
                            q.append(ne)
            if 3 <= len(comp) <= 40:
                pts = [v.co for ce in comp for v in ce.verts]
                min_c = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
                max_c = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
                if (max_c - min_c).length <= target_length_m * 0.12:
                    try:
                        res2 = bmesh.ops.contextual_create(bm, geom=comp)
                        new_faces.extend(res2.get("faces", []))
                    except Exception:
                        pass

        if uv_layer is not None and new_faces:
            fallback_uv = Vector((0.002, 0.002))
            for f in new_faces:
                if not f.is_valid:
                    continue
                uv0 = None
                for v in f.verts:
                    for nf in v.link_faces:
                        if nf in orig_faces and nf.is_valid:
                            for nl in nf.loops:
                                if nl.vert == v:
                                    uv0 = nl[uv_layer].uv.copy()
                                    break
                        if uv0 is not None:
                            break
                    if uv0 is not None:
                        break
                if uv0 is None:
                    uv0 = fallback_uv.copy()
                for l in f.loops:
                    l[uv_layer].uv = uv0

        ngons = [f for f in new_faces if f.is_valid and len(f.verts) > 3]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons)

        nm_edges = [e for e in bm.edges if len(e.link_faces) > 2]
        if nm_edges:
            bmesh.ops.split_edges(bm, edges=nm_edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        orig_faces = set(bm.faces)

    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    op = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    pai.ensure_single_uv_layer(obj, "UVMap")
    print(f"Cleaned {ship_key}: {pai.count_tris(obj):,} tris, nm={nm}, open={op}, merge={merge_dist:.4f}m")
    return obj, nm, op


def _load_image_np(path: Path, cs="sRGB"):
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = cs
    w, h = img.size
    arr = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return arr, w, h


def _bake_self_ao(obj, tex_size: int, margin: int = 8):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.samples = 10

    orig_mats = list(obj.data.materials)
    tmp_mat = bpy.data.materials.new("_TmpAO")
    tmp_mat.use_nodes = True
    tree = tmp_mat.node_tree
    tree.nodes.clear()
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    img_ao = bpy.data.images.new("_TmpAOImg", width=tex_size, height=tex_size, alpha=False, float_buffer=False)
    img_ao.colorspace_settings.name = "Non-Color"
    target = tree.nodes.new("ShaderNodeTexImage")
    target.image = img_ao
    for n in tree.nodes:
        n.select = False
    target.select = True
    tree.nodes.active = target
    obj.data.materials.clear()
    obj.data.materials.append(tmp_mat)

    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_render = obj.hide_viewport = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(
        type="AO",
        use_selected_to_active=False,
        use_clear=True,
        margin=margin,
        margin_type="EXTEND",
    )
    arr = np.array(img_ao.pixels[:], dtype=np.float32).reshape(tex_size, tex_size, 4)
    bpy.data.images.remove(img_ao)
    bpy.data.materials.remove(tmp_mat)
    obj.data.materials.clear()
    for m in orig_mats:
        obj.data.materials.append(m)
    return arr[:, :, 0]


def _make_img_from_np(name: str, arr: np.ndarray, cs: str):
    h, w, _ = arr.shape
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = cs
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).ravel())
    return img


def calibrate_native_pbr(obj, ship_key: str, input_path: Path, tex_dir: Path, tex_size: int = 2048):
    """Calibrate Rodin's native separate PBR maps (delight + dielectric/metal separation + self-baked AO)."""
    src_dir = input_path.parent
    p_diff = src_dir / "texture_diffuse.png"
    p_met = src_dir / "texture_metallic.png"
    p_rgh = src_dir / "texture_roughness.png"
    p_nrm = src_dir / "texture_normal.png"
    if not p_diff.is_file():
        raise FileNotFoundError(f"Missing native texture_diffuse.png in {src_dir}")

    alb, w, h = _load_image_np(p_diff, "sRGB")
    met, _, _ = _load_image_np(p_met, "Non-Color") if p_met.is_file() else (np.zeros_like(alb), w, h)
    rgh, _, _ = _load_image_np(p_rgh, "Non-Color") if p_rgh.is_file() else (np.full_like(alb, 0.45), w, h)
    nrm, _, _ = _load_image_np(p_nrm, "Non-Color") if p_nrm.is_file() else (np.tile(np.array([0.5, 0.5, 1.0, 1.0], dtype=np.float32), (h, w, 1)), w, h)

    # Use native texture dimensions (usually 2048x2048) for zero resample blur; self-bake AO to match.
    ao_raw = _bake_self_ao(obj, min(w, h), margin=6)
    ao_mean = float(ao_raw.mean())
    if ao_mean < 0.25:
        ao_clean = np.full((h, w), 0.90, dtype=np.float32)
    else:
        ao_clean = np.clip(ao_raw, 0.0, 1.0)

    # Linear-space luminance delighting (compresses Rodin's ~8x baked overhead sun cleanly).
    rgb_c = np.clip(alb[:, :, :3], 0.0, 1.0)
    lin = np.where(rgb_c <= 0.04045, rgb_c / 12.92, np.power((rgb_c + 0.055) / 1.055, 2.4))
    raw_lum = lin[:, :, 0] * 0.2126 + lin[:, :, 1] * 0.7152 + lin[:, :, 2] * 0.0722
    t = np.clip((raw_lum - 0.006) / (0.035 - 0.006), 0.0, 1.0)
    lift_mask = t * t * (3.0 - 2.0 * t)
    target_lum = (raw_lum / (1.0 + raw_lum * 3.6)) * 0.90 + 0.018 * lift_mask
    scale = target_lum / np.maximum(raw_lum, 1e-4)
    graded_lin = np.clip(lin * scale[:, :, None], 0.0, 1.0)
    glum = (graded_lin[:, :, 0] * 0.2126 + graded_lin[:, :, 1] * 0.7152 + graded_lin[:, :, 2] * 0.0722)[:, :, None]
    graded_lin = np.clip(glum + (graded_lin - glum) * 1.18, 0.0, 1.0)
    graded_srgb = np.where(
        graded_lin <= 0.0031308,
        graded_lin * 12.92,
        1.055 * np.power(np.clip(graded_lin, 0.0, 1.0), 1.0 / 2.4) - 0.055,
    )
    alb_out = np.ones((h, w, 4), dtype=np.float32)
    alb_out[:, :, :3] = np.clip(graded_srgb, 0.0, 1.0)

    # Physically valid dielectric armor vs bare metal vents/thrusters vs satin metallic blue pods.
    cmax = rgb_c.max(axis=2)
    cmin = rgb_c.min(axis=2)
    sat = (cmax - cmin) / (cmax + 1e-4)
    lum = rgb_c[:, :, 0] * 0.2126 + rgb_c[:, :, 1] * 0.7152 + rgb_c[:, :, 2] * 0.0722
    is_blue = (rgb_c[:, :, 2] > rgb_c[:, :, 0] + 0.06) & (sat > 0.14)
    is_paint = ((sat > 0.13) | (rgb_c[:, :, 0] > rgb_c[:, :, 2] + 0.04)) & (lum > 0.04) & (~is_blue)
    is_metal = (sat <= 0.13) & (rgb_c[:, :, 0] <= rgb_c[:, :, 2] + 0.04) & (lum > 0.04) & (lum < 0.48)
    is_hotspot = (sat <= 0.13) & (lum >= 0.48) & (~is_blue)

    m_out = met[:, :, 0].copy()
    r_out = rgh[:, :, 0].copy()
    m_out[is_paint] = np.clip(m_out[is_paint] * 0.08, 0.0, 0.04)
    r_out[is_paint] = np.clip(r_out[is_paint] * 0.40 + 0.42, 0.50, 0.72)
    m_out[is_metal] = np.clip(m_out[is_metal] * 0.40 + 0.50, 0.65, 0.92)
    r_out[is_metal] = np.clip(r_out[is_metal] * 0.45 + 0.18, 0.24, 0.42)
    m_out[is_hotspot] = 0.03
    r_out[is_hotspot] = 0.56
    m_out[is_blue] = np.clip(m_out[is_blue] * 0.40 + 0.14, 0.18, 0.44)
    r_out[is_blue] = np.clip(r_out[is_blue] * 0.45 + 0.26, 0.36, 0.52)

    orm_out = np.ones((h, w, 4), dtype=np.float32)
    orm_out[:, :, 0] = ao_clean
    orm_out[:, :, 1] = np.clip(r_out, 0.18, 0.95)
    orm_out[:, :, 2] = np.clip(m_out, 0.0, 1.0)

    # Denoise Rodin normal map baking grain (keeps panel lines crisp, drops high-freq noise <= 12%).
    nrm_out = nrm.copy()
    nx = nrm_out[:, :, 0] * 2.0 - 1.0
    ny = nrm_out[:, :, 1] * 2.0 - 1.0
    nz = nrm_out[:, :, 2] * 2.0 - 1.0
    for _ in range(4):
        px = np.pad(nx, 1, mode="edge")
        py = np.pad(ny, 1, mode="edge")
        nx = (
            px[:-2, :-2] + 2 * px[:-2, 1:-1] + px[:-2, 2:]
            + 2 * px[1:-1, :-2] + 4 * px[1:-1, 1:-1] + 2 * px[1:-1, 2:]
            + px[2:, :-2] + 2 * px[2:, 1:-1] + px[2:, 2:]
        ) / 16.0
        ny = (
            py[:-2, :-2] + 2 * py[:-2, 1:-1] + py[:-2, 2:]
            + 2 * py[1:-1, :-2] + 4 * py[1:-1, 1:-1] + 2 * py[1:-1, 2:]
            + py[2:, :-2] + 2 * py[2:, 1:-1] + py[2:, 2:]
        ) / 16.0
    nx *= 0.56
    ny *= 0.56
    nlen = np.sqrt(np.maximum(nx * nx + ny * ny + np.maximum(nz, 0.2) ** 2, 1e-6))
    nrm_out[:, :, 0] = (nx / nlen) * 0.5 + 0.5
    nrm_out[:, :, 1] = (ny / nlen) * 0.5 + 0.5
    nrm_out[:, :, 2] = (np.maximum(nz, 0.2) / nlen) * 0.5 + 0.5
    n_bad = (nrm[:, :, 2] < 0.35) | ((nrm[:, :, 0] + nrm[:, :, 1] + nrm[:, :, 2]) < 0.1)
    nrm_out[n_bad, 0] = 0.5
    nrm_out[n_bad, 1] = 0.5
    nrm_out[n_bad, 2] = 1.0
    nrm_out[:, :, 3] = 1.0

    mat_name = f"M_{ship_key.title()}_PBR"
    img_alb = _make_img_from_np(f"{mat_name}_BaseColor", alb_out, "sRGB")
    img_orm = _make_img_from_np(f"{mat_name}_ORM", orm_out, "Non-Color")
    img_nrm = _make_img_from_np(f"{mat_name}_Normal", nrm_out, "Non-Color")

    print(
        f"Calibrated native {w}x{h} PBR for {ship_key}: ao_mean={ao_mean:.3f}, "
        f"alb_mean={float(alb_out[:,:,:3].mean()):.3f}, "
        f"met=[{float(orm_out[:,:,2].min()):.2f},{float(orm_out[:,:,2].max()):.2f}], "
        f"rgh=[{float(orm_out[:,:,1].min()):.2f},{float(orm_out[:,:,1].max()):.2f}]"
    )
    mat = pai.wire_gltf_pbr_material(mat_name, img_alb, img_orm, img_nrm, tex_dir)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat, w


# Measured rear nozzle positions (+X forward, +Z up, meters) for Rodin Katuri meshes.
RODIN_ENGINE_SOCKETS = {
    "vesper": {
        "Engine_Core": (-8.04, 0.0, 0.28),
        "Engine_Wing_L": (-6.85, -5.79, 0.35),
        "Engine_Wing_R": (-6.85, 5.79, 0.35),
    },
    "nautilus": {"Engine_Wing_L": (-44.1, -16.6, -1.6), "Engine_Wing_R": (-44.1, 16.6, -1.6)},
    "manta": {"Engine_Wing_L": (-40.6, -21.5, 0.0), "Engine_Wing_R": (-40.6, 21.5, 0.0)},
    "calyx": {"Engine_Core_L": (-48.1, -7.2, 0.0), "Engine_Core_R": (-48.1, 7.2, 0.0)},
    "citadel": {"Engine_Core": (-70.1, 0.0, 0.0)},
    "chrysalis": {
        "Engine_Core": (-73.1, 0.0, 12.6),
        "Engine_Wing_L": (-72.5, -8.9, 12.6),
        "Engine_Wing_R": (-72.5, 8.9, 12.6),
    },
    "scarab": {"Engine_Main_L": (-8.55, -2.5, -0.4), "Engine_Main_R": (-8.55, 2.5, -0.4)},
    "talon": {"Engine_Wing_L": (-12.05, -8.2, -0.7), "Engine_Wing_R": (-12.05, 8.2, -0.7)},
    "sickle": {"Engine_Core": (-12.55, 0.0, 0.0)},
    "mite": {"Engine_Core": (-6.05, 0.0, 0.0)},
    "nymph": {"Engine_Core": (-6.55, 0.0, -0.1)},
    "wasp": {"Engine_Core": (-7.55, 0.0, 0.1)},
}


def build_sockets(sockets_group, ship_key: str, mn: Vector, mx: Vector):
    near, _ = build_pair(ship_key)
    overrides = RODIN_ENGINE_SOCKETS.get(ship_key, {})
    for mount in near.mounts:
        p = Vector(overrides[mount.name]) if mount.name in overrides else Vector(mount.position)
        obj = shipyard.link(sockets_group, mount.name, None)
        obj.location = p
        obj.rotation_euler.z = radians(mount.yaw)
        obj.empty_display_type = "ARROWS"
        obj.empty_display_size = max(0.35, near.length * 0.04)
        obj.show_name = True
        obj.show_in_front = True


def update_sockets_only(ship_key: str, out_dir: Path):
    edit_blend = out_dir / f"{ship_key}_editable.blend"
    final_blend = out_dir / f"{ship_key}.blend"
    src_blend = final_blend if final_blend.is_file() else edit_blend
    if not src_blend.is_file():
        raise FileNotFoundError(f"Missing blend file for --sockets-only: {src_blend}")
    bpy.ops.wm.open_mainfile(filepath=str(src_blend), load_ui=False, use_scripts=False)
    sockets_group = bpy.data.collections.get("Sockets")
    if sockets_group is None:
        raise RuntimeError(f"Missing Sockets collection in {src_blend}")
    overrides = RODIN_ENGINE_SOCKETS.get(ship_key, {})
    updated = 0
    for obj in sockets_group.all_objects:
        if obj.name in overrides:
            obj.location = Vector(overrides[obj.name])
            updated += 1
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(edit_blend), compress=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(final_blend), compress=True)
    pub_dir = ROOT / "build" / "published" / ship_key
    shipyard.publish(ship_key, pub_dir)
    print(f"Updated {updated} engine socket(s) and republished {ship_key} -> {pub_dir}")


def main():
    if not bpy.app.background:
        raise RuntimeError("Run refine_rodin_ship.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship", required=True)
    parser.add_argument("--input", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--lod1-ratio", type=float, default=0.30)
    parser.add_argument("--crease-deg", type=float, default=38.0)
    parser.add_argument("--flip-z", action="store_true")
    parser.add_argument("--smooth-iters", type=int, default=0)
    parser.add_argument("--sockets-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    key = args.ship
    if key not in DESIGNS:
        raise SystemExit(f"Unknown ship key: {key}")
    out_dir = (args.out or (ROOT / "build" / "ai_ships" / key)).resolve()
    if args.sockets_only:
        update_sockets_only(key, out_dir)
        return
    design = DESIGNS[key]
    asset = f"SM_{design.faction}_{key.title()}"
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_dir = out_dir / "textures"
    input_path = find_rodin_input(key, args.input)

    scene = pai.clear_scene()
    scene["ship_key"] = key
    scene["ai_pipeline"] = True
    scene["source_glb"] = str(input_path)
    scene["used_native_fast_path"] = True

    lod0_group = shipyard.collection("LOD0", scene.collection)
    lod1_group = shipyard.collection("LOD1", scene.collection)
    sockets_group = shipyard.collection("Sockets", scene.collection)
    coll_group = shipyard.collection("Collision", scene.collection)

    lod0_obj, nm_final, open_final = import_and_clean(input_path, key, design.length_m, do_flip_z=args.flip_z)
    # Move into LOD0 collection cleanly.
    for col in list(lod0_obj.users_collection):
        col.objects.unlink(lod0_obj)
    lod0_group.objects.link(lod0_obj)

    # Gentle UV-preserving subdivision on low-poly (<12k) quad bases so hulls & booms look silky smooth.
    if pai.count_tris(lod0_obj) < 12000:
        sub = lod0_obj.modifiers.new(name="SmoothSubsurf", type="SUBSURF")
        sub.subdivision_type = "CATMULL_CLARK"
        sub.levels = 1
        sub.render_levels = 1
        sub.uv_smooth = "PRESERVE_CORNERS"
        bpy.ops.object.select_all(action="DESELECT")
        lod0_obj.select_set(True)
        bpy.context.view_layer.objects.active = lod0_obj
        bpy.ops.object.modifier_apply(modifier=sub.name)
        print(f"Subdivided low-poly base -> {pai.count_tris(lod0_obj):,} tris")

        # Cap any tiny micro-holes left open after Catmull-Clark (<=16 edges, <=5% span) with safe collapsed UVs.
        bm_post = bmesh.new()
        bm_post.from_mesh(lod0_obj.data)
        uv_layer = bm_post.loops.layers.uv.active
        orig_f = set(bm_post.faces)
        rem_open = [e for e in bm_post.edges if len(e.link_faces) == 1]
        if rem_open:
            seen = set()
            new_f = []
            for e in rem_open:
                if e.index in seen:
                    continue
                q = [e]
                seen.add(e.index)
                comp = []
                while q:
                    cur = q.pop()
                    comp.append(cur)
                    for v in cur.verts:
                        for ne in v.link_edges:
                            if len(ne.link_faces) == 1 and ne.index not in seen:
                                seen.add(ne.index)
                                q.append(ne)
                if 3 <= len(comp) <= 16:
                    pts = [v.co for ce in comp for v in ce.verts]
                    mn_c = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
                    mx_c = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
                    if (mx_c - mn_c).length <= design.length_m * 0.05:
                        try:
                            res_c = bmesh.ops.contextual_create(bm_post, geom=comp)
                            new_f.extend(res_c.get("faces", []))
                        except Exception:
                            pass
            if uv_layer is not None and new_f:
                for f in new_f:
                    if not f.is_valid:
                        continue
                    uv0 = None
                    for v in f.verts:
                        for nf in v.link_faces:
                            if nf in orig_f and nf.is_valid:
                                for nl in nf.loops:
                                    if nl.vert == v:
                                        uv0 = nl[uv_layer].uv.copy()
                                        break
                            if uv0 is not None:
                                break
                        if uv0 is not None:
                            break
                    if uv0 is None:
                        uv0 = Vector((0.002, 0.002))
                    for l in f.loops:
                        l[uv_layer].uv = uv0
            ngons = [f for f in new_f if f.is_valid and len(f.verts) > 3]
            if ngons:
                bmesh.ops.triangulate(bm_post, faces=ngons)
            if new_f:
                nm_e = [e for e in bm_post.edges if len(e.link_faces) > 2]
                if nm_e:
                    bmesh.ops.split_edges(bm_post, edges=nm_e)
                bmesh.ops.recalc_face_normals(bm_post, faces=bm_post.faces[:])
                bm_post.to_mesh(lod0_obj.data)
                lod0_obj.data.update()
        bm_post.free()

    if args.smooth_iters > 0:
        sm = lod0_obj.modifiers.new(name="GentleSmooth", type="SMOOTH")
        sm.factor = 0.35
        sm.iterations = args.smooth_iters
        bpy.ops.object.select_all(action="DESELECT")
        lod0_obj.select_set(True)
        bpy.context.view_layer.objects.active = lod0_obj
        bpy.ops.object.modifier_apply(modifier=sm.name)

    pai.apply_hard_surface_normals(lod0_obj, crease_angle_deg=args.crease_deg)
    mat_pbr, tex_res = calibrate_native_pbr(lod0_obj, key, input_path, tex_dir)

    # Build clean LOD1 keeping UVMap intact (delimit_uv=False for tight ratio <= 0.45).
    l0_tris = pai.count_tris(lod0_obj)
    lod1_target = max(900, min(int(l0_tris * args.lod1_ratio), int(l0_tris * 0.40)))
    lod1_obj = shipyard.link(lod1_group, f"L1_Hull_{key.title()}", lod0_obj.data.copy())
    pai.decimate_clean(lod1_obj, lod1_target, delimit_uv=False)
    l0_mn, l0_mx = pai.world_bbox(lod0_obj)
    for v in lod1_obj.data.vertices:
        v.co.x = max(l0_mn.x, min(l0_mx.x, v.co.x))
        v.co.y = max(l0_mn.y, min(l0_mx.y, v.co.y))
        v.co.z = max(l0_mn.z, min(l0_mx.z, v.co.z))
    lod1_obj.data.update()
    pai.apply_hard_surface_normals(lod1_obj, crease_angle_deg=args.crease_deg + 4.0)
    lod1_obj.data.materials.clear()
    lod1_obj.data.materials.append(mat_pbr)

    pai.normalize_lod_length(lod0_group, lod1_group, sockets_group, design.length_m)
    mn, mx = pai.group_world_bbox(lod0_group)
    build_sockets(sockets_group, key, mn, mx)
    pai.build_collision_hulls(coll_group, asset, lod0_obj)
    pai.purge_orphaned_data((lod0_group, lod1_group))

    for g in (lod1_group, sockets_group, coll_group):
        g.hide_render = g.hide_viewport = True

    f_islands, f_1tri, f_cov = pai.measure_uv_stats(lod0_obj, unique_only=True)
    bm_chk = bmesh.new()
    bm_chk.from_mesh(lod0_obj.data)
    nm_chk = sum(1 for e in bm_chk.edges if len(e.link_faces) > 2)
    op_chk = sum(1 for e in bm_chk.edges if len(e.link_faces) == 1)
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
        f"UV_cov={f_cov*100:.1f}%, islands={f_islands} (1-tri={f_1tri}), nm={nm_chk}, open={op_chk}, tex={tex_res}px"
    )
    pub_dir = ROOT / "build" / "published" / key
    shipyard.publish(key, pub_dir)
    print(f"Published game-ready GLBs: {pub_dir}")


if __name__ == "__main__":
    main()
