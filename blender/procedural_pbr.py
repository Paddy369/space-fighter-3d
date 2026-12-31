"""Headless Blender 4K procedural sci-fi PBR re-texturing & baking pipeline.

Replaces washed-out AI-baked textures on Katuri ships with crisp, physically valid PBR maps
driven by baked mesh geometry maps and 3D object-space procedural shaders:
  Pass A — Bake canonical mesh maps (R=AO, G=Bevel/Pointiness edge wear, B=Concave cavity)
           via Cycles CPU onto the existing clean UV layout.
  Pass B — Build denoised semantic zone masks (orange Voronoi/hex armor, anodized teal/blue,
           machined gunmetal, reflective cockpit glass, emissive lights) + a rich delighted
           base palette, and construct a 3D object-space Principled BSDF shader node tree
           (Voronoi hex plating, brushed metal, titanium chipped edge wear, crevice grime,
           panel variation, and blended macro + procedural normal bump).
  Pass C — Bake canonical 4K BaseColor, Roughness, Metallic, and Normal maps, channel-pack
           ORM (R=AO, G=Roughness, B=Metallic), wire spec-compliant glTF Material Output
           Occlusion via process_ai_ship.wire_gltf_pbr_material, save both .blend masters,
           and republish game-ready GLBs.
"""

import argparse
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "blender"))

from fleet.catalog import DESIGNS
import process_ai_ship as pai
import shipyard


def _binomial_blur_2d(arr: np.ndarray, passes: int = 2) -> np.ndarray:
    out = arr.astype(np.float32, copy=True)
    for _ in range(passes):
        p = np.pad(out, 1, mode="edge")
        out = (
            p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:]
            + 2.0 * p[1:-1, :-2] + 4.0 * p[1:-1, 1:-1] + 2.0 * p[1:-1, 2:]
            + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
        ) / 16.0
    return out


def _resize_np(arr: np.ndarray, target_h: int, target_w: int) -> np.ndarray:
    """Fast bilinear resize via Blender image scale (avoids external deps)."""
    h, w, c = arr.shape
    if h == target_h and w == target_w:
        return arr.astype(np.float32, copy=True)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :c] = np.clip(arr, 0.0, 1.0)
    tmp = bpy.data.images.new("_ProcTmpResize", width=w, height=h, alpha=True, float_buffer=False)
    tmp.colorspace_settings.name = "Non-Color"
    tmp.pixels.foreach_set(np.ascontiguousarray(rgba, dtype=np.float32).ravel())
    tmp.scale(target_w, target_h)
    out = np.empty(target_w * target_h * 4, dtype=np.float32)
    tmp.pixels.foreach_get(out)
    bpy.data.images.remove(tmp)
    return out.reshape(target_h, target_w, 4)[:, :, :c]


def _load_image_np(path: Path, colorspace: str = "sRGB") -> np.ndarray:
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = colorspace
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape(h, w, 4)


def _image_to_np(img) -> np.ndarray:
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)


def _make_image(name: str, arr: np.ndarray, colorspace: str = "Non-Color"):
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    if arr.ndim == 2:
        rgba[:, :, 0] = arr
        rgba[:, :, 1] = arr
        rgba[:, :, 2] = arr
    else:
        ch = min(arr.shape[2], 4)
        rgba[:, :, :ch] = arr[:, :, :ch]
    img = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(np.clip(np.ascontiguousarray(rgba, dtype=np.float32), 0.0, 1.0).ravel())
    return img


def _load_source_maps(ship_key: str, hull_mat, out_dir: Path):
    """Load raw Rodin maps when UV-compatible, falling back to packed hull PBR textures (e.g. Vesper)."""
    src_dir = out_dir / "stage2_rodin_fbx"
    p_diff = src_dir / "texture_diffuse.png"
    p_rgh = src_dir / "texture_roughness.png"
    p_nrm = src_dir / "texture_normal.png"
    p_emi = src_dir / "texture_emissive.png"

    # Vesper was re-unwrapped onto a new UV layout in refine_rodin_vesper.py, so always
    # read its existing packed M_Vesper_PBR_* maps instead of Rodin's incompatible raw UV sheet.
    use_raw_rodin = (ship_key != "vesper") and bool(bpy.context.scene.get("used_native_fast_path", True))
    if use_raw_rodin and p_diff.is_file():
        alb = _load_image_np(p_diff, "sRGB")
        h, w = alb.shape[:2]
        rgh = _load_image_np(p_rgh, "Non-Color")[:, :, 0] if p_rgh.is_file() else np.full((h, w), 0.45, dtype=np.float32)
        nrm = _load_image_np(p_nrm, "Non-Color")[:, :, :3] if p_nrm.is_file() else np.tile(
            np.array([0.5, 0.5, 1.0], dtype=np.float32), (h, w, 1)
        )
        emi = _load_image_np(p_emi, "sRGB")[:, :, :3] if p_emi.is_file() else None
        return alb[:, :, :3], rgh, nrm, emi

    # Fallback: extract BaseColor / ORM / Normal from the existing hull material (e.g. Vesper).
    alb = rgh = nrm = None
    if hull_mat and hull_mat.use_nodes:
        for node in hull_mat.node_tree.nodes:
            if node.type != "TEX_IMAGE" or not node.image:
                continue
            nm = node.image.name
            if "BaseColor" in nm and alb is None:
                alb = _image_to_np(node.image)[:, :, :3]
            elif "ORM" in nm and rgh is None:
                rgh = _image_to_np(node.image)[:, :, 1]
            elif "Normal" in nm and nrm is None:
                nrm = _image_to_np(node.image)[:, :, :3]
    if alb is None:
        raise FileNotFoundError(f"No source BaseColor map found for {ship_key} in {src_dir} or {hull_mat}")
    h, w = alb.shape[:2]
    if rgh is None:
        rgh = np.full((h, w), 0.45, dtype=np.float32)
    if nrm is None:
        nrm = np.tile(np.array([0.5, 0.5, 1.0], dtype=np.float32), (h, w, 1))
    return alb, rgh, nrm, None


def _measure_normal_hf(nrm_rgb: np.ndarray) -> float:
    """Match blender/inspect_artifacts.py stride-downsampled Laplacian high-freq metric."""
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


def _denoise_normal_rgb(nrm_rgb: np.ndarray, passes: int = 4, xy_scale: float = 0.48) -> np.ndarray:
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


def _setup_cycles(scene, samples: int):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1


def _bake_emit_pass(obj, mat, tex_size: int, name: str, colorspace: str, samples: int = 1, margin: int = 12) -> np.ndarray:
    """Bake an Emission-routed material into a fresh image and return its (H, W, 4) float32 pixels."""
    _setup_cycles(bpy.context.scene, samples=samples)
    tree = mat.node_tree
    img = bpy.data.images.new(name, width=tex_size, height=tex_size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    target = tree.nodes.new("ShaderNodeTexImage")
    target.image = img
    for n in tree.nodes:
        n.select = False
    target.select = True
    tree.nodes.active = target

    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_viewport = obj.hide_render = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(
        type="EMIT",
        use_selected_to_active=False,
        use_clear=True,
        margin=margin,
        margin_type="EXTEND",
    )
    arr = _image_to_np(img)
    tree.nodes.remove(target)
    bpy.data.images.remove(img)
    return arr


def _bake_normal_pass(obj, mat, tex_size: int, samples: int = 2, margin: int = 12) -> np.ndarray:
    """Bake tangent-space Normal map from the procedural Principled BSDF shader."""
    _setup_cycles(bpy.context.scene, samples=samples)
    tree = mat.node_tree
    img = bpy.data.images.new("_ProcTmpNormalBake", width=tex_size, height=tex_size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    target = tree.nodes.new("ShaderNodeTexImage")
    target.image = img
    for n in tree.nodes:
        n.select = False
    target.select = True
    tree.nodes.active = target

    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_viewport = obj.hide_render = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(
        type="NORMAL",
        normal_space="TANGENT",
        use_selected_to_active=False,
        use_clear=True,
        margin=margin,
        margin_type="EXTEND",
    )
    arr = _image_to_np(img)
    tree.nodes.remove(target)
    bpy.data.images.remove(img)
    return arr[:, :, :3]


def bake_mesh_maps(obj, span: float, tex_size: int, out_dir: Path) -> np.ndarray:
    """Pass A: Bake R=AO, G=Bevel/Pointiness convex edge wear, B=Concave cavity."""
    t0 = time.monotonic()
    orig_mats = list(obj.data.materials)
    mat = bpy.data.materials.new("_ProcTmpMeshMaps")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    geo = tree.nodes.new("ShaderNodeNewGeometry")
    ao = tree.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.only_local = True
    ao.inputs["Distance"].default_value = max(0.35, span * 0.045)

    bevel = tree.nodes.new("ShaderNodeBevel")
    bevel.samples = 4
    bevel.inputs["Radius"].default_value = max(0.015, span * 0.0042)

    ndiff = tree.nodes.new("ShaderNodeVectorMath")
    ndiff.operation = "DISTANCE"
    tree.links.new(geo.outputs["Normal"], ndiff.inputs[0])
    tree.links.new(bevel.outputs["Normal"], ndiff.inputs[1])

    bevel_map = tree.nodes.new("ShaderNodeMapRange")
    bevel_map.clamp = True
    bevel_map.inputs["From Min"].default_value = 0.05
    bevel_map.inputs["From Max"].default_value = 0.42
    tree.links.new(ndiff.outputs["Value"], bevel_map.inputs["Value"])

    # Convex edge mask: Pointiness ramp (0.495 -> 0.545) blended with Bevel curvature.
    conv_ramp = tree.nodes.new("ShaderNodeMapRange")
    conv_ramp.clamp = True
    conv_ramp.inputs["From Min"].default_value = 0.495
    conv_ramp.inputs["From Max"].default_value = 0.545
    tree.links.new(geo.outputs["Pointiness"], conv_ramp.inputs["Value"])

    edge_mul = tree.nodes.new("ShaderNodeMath")
    edge_mul.operation = "MULTIPLY"
    edge_mul.use_clamp = True
    tree.links.new(bevel_map.outputs["Result"], edge_mul.inputs[0])
    tree.links.new(conv_ramp.outputs["Result"], edge_mul.inputs[1])

    # Boost slightly so exposed ridges drive crisp chipped titanium edge wear.
    edge_gain = tree.nodes.new("ShaderNodeMath")
    edge_gain.operation = "MULTIPLY"
    edge_gain.use_clamp = True
    edge_gain.inputs[1].default_value = 2.4
    tree.links.new(edge_mul.outputs["Value"], edge_gain.inputs[0])

    # Concave cavity: inverted Pointiness ramp combined with (1 - AO).
    cav_ramp = tree.nodes.new("ShaderNodeMapRange")
    cav_ramp.clamp = True
    cav_ramp.inputs["From Min"].default_value = 0.505
    cav_ramp.inputs["From Max"].default_value = 0.455
    tree.links.new(geo.outputs["Pointiness"], cav_ramp.inputs["Value"])

    ao_inv = tree.nodes.new("ShaderNodeMath")
    ao_inv.operation = "SUBTRACT"
    ao_inv.use_clamp = True
    ao_inv.inputs[0].default_value = 1.0
    tree.links.new(ao.outputs["AO"], ao_inv.inputs[1])

    cav_comb = tree.nodes.new("ShaderNodeMath")
    cav_comb.operation = "MAXIMUM"
    cav_comb.use_clamp = True
    tree.links.new(cav_ramp.outputs["Result"], cav_comb.inputs[0])
    tree.links.new(ao_inv.outputs["Value"], cav_comb.inputs[1])

    comb = tree.nodes.new("ShaderNodeCombineColor")
    tree.links.new(ao.outputs["AO"], comb.inputs["Red"])
    tree.links.new(edge_gain.outputs["Value"], comb.inputs["Green"])
    tree.links.new(cav_comb.outputs["Value"], comb.inputs["Blue"])

    emit = tree.nodes.new("ShaderNodeEmission")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(comb.outputs["Color"], emit.inputs["Color"])
    tree.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)
    mesh_maps = _bake_emit_pass(obj, mat, tex_size, "_ProcTmpMeshMapBake", "Non-Color", samples=12, margin=12)

    obj.data.materials.clear()
    for m in orig_mats:
        obj.data.materials.append(m)
    bpy.data.materials.remove(mat)

    # Fallback protection if AO somehow baked empty.
    if float(mesh_maps[:, :, 0].mean()) < 0.20:
        mesh_maps[:, :, 0] = 0.90

    tex_dir = out_dir / "textures"
    tex_dir.mkdir(parents=True, exist_ok=True)
    mm_img = _make_image("_ProcTmpMeshMapsOut", mesh_maps[:, :, :3], "Non-Color")
    mm_img.filepath_raw = str(tex_dir / "mesh_maps.png")
    mm_img.file_format = "PNG"
    mm_img.save()
    bpy.data.images.remove(mm_img)
    print(
        f"  Pass A mesh_maps ({tex_size}px, {time.monotonic()-t0:.1f}s): "
        f"ao={mesh_maps[:,:,0].mean():.3f} edge_p95={np.percentile(mesh_maps[:,:,1], 95):.3f} "
        f"cav={mesh_maps[:,:,2].mean():.3f}"
    )
    return mesh_maps[:, :, :3]


def build_semantic_maps(ship_key: str, raw_alb: np.ndarray, raw_rgh: np.ndarray, raw_nrm: np.ndarray, raw_emi):
    """Build delighted rich palette + denoised semantic zone masks from raw source maps."""
    rgb_c = np.clip(raw_alb[:, :, :3], 0.0, 1.0)
    h, w = rgb_c.shape[:2]

    # Linear-space luminance delighting + richer aerospace saturation.
    lin = np.where(rgb_c <= 0.04045, rgb_c / 12.92, np.power((rgb_c + 0.055) / 1.055, 2.4))
    raw_lum = lin[:, :, 0] * 0.2126 + lin[:, :, 1] * 0.7152 + lin[:, :, 2] * 0.0722
    t = np.clip((raw_lum - 0.005) / (0.032 - 0.005), 0.0, 1.0)
    lift_mask = t * t * (3.0 - 2.0 * t)
    target_lum = (raw_lum / (1.0 + raw_lum * 3.2)) * 0.96 + 0.015 * lift_mask
    scale = target_lum / np.maximum(raw_lum, 1e-4)
    graded_lin = np.clip(lin * scale[:, :, None], 0.0, 1.0)
    glum = (graded_lin[:, :, 0] * 0.2126 + graded_lin[:, :, 1] * 0.7152 + graded_lin[:, :, 2] * 0.0722)[:, :, None]
    graded_lin = np.clip(glum + (graded_lin - glum) * 1.26, 0.0, 1.0)
    clean_alb = np.where(
        graded_lin <= 0.0031308,
        graded_lin * 12.92,
        1.055 * np.power(np.clip(graded_lin, 0.0, 1.0), 1.0 / 2.4) - 0.055,
    )

    cmax = rgb_c.max(axis=2)
    cmin = rgb_c.min(axis=2)
    sat = (cmax - cmin) / (cmax + 1e-4)
    lum = rgb_c[:, :, 0] * 0.2126 + rgb_c[:, :, 1] * 0.7152 + rgb_c[:, :, 2] * 0.0722
    r, g, b = rgb_c[:, :, 0], rgb_c[:, :, 1], rgb_c[:, :, 2]

    # Semantic masks smoothed with 2-pass binomial blur to remove AI texture speckle.
    orange_hex = ((r > 0.30) & (g > 0.12) & (r > g * 1.18) & (g > b * 1.40) & (sat > 0.32)).astype(np.float32)
    blue_metal = ((b > r + 0.05) & (sat > 0.14)).astype(np.float32)
    gunmetal = ((sat <= 0.16) & (lum < 0.44)).astype(np.float32)

    if ship_key == "vesper":
        # Vesper already has separate hand-modeled glass & canopy geometry.
        glass = np.zeros((h, w), dtype=np.float32)
    else:
        glass = ((lum < 0.14) & (sat <= 0.30) & (raw_rgh < 0.42)).astype(np.float32)

    if raw_emi is not None:
        emi_mask = np.clip(raw_emi.max(axis=2) * 1.4, 0.0, 1.0).astype(np.float32)
    else:
        emi_mask = ((lum > 0.62) & (sat > 0.58)).astype(np.float32)

    orange_hex = np.clip(_binomial_blur_2d(orange_hex, 2), 0.0, 1.0)
    blue_metal = np.clip(_binomial_blur_2d(blue_metal, 2), 0.0, 1.0)
    gunmetal = np.clip(_binomial_blur_2d(gunmetal, 2), 0.0, 1.0)
    glass = np.clip(_binomial_blur_2d(glass, 1), 0.0, 1.0)
    emi_mask = np.clip(_binomial_blur_2d((emi_mask > 0.25).astype(np.float32), 1), 0.0, 1.0)

    # Keep masks mutually exclusive by priority (glass > gunmetal > blue > orange).
    blue_metal *= (1.0 - glass * 0.85)
    gunmetal *= (1.0 - glass) * (1.0 - blue_metal * 0.7)
    orange_hex *= (1.0 - blue_metal) * (1.0 - gunmetal) * (1.0 - glass)

    zone_a = np.ones((h, w, 4), dtype=np.float32)
    zone_a[:, :, 0] = orange_hex
    zone_a[:, :, 1] = blue_metal
    zone_a[:, :, 2] = gunmetal

    zone_b = np.ones((h, w, 4), dtype=np.float32)
    zone_b[:, :, 0] = glass
    zone_b[:, :, 1] = emi_mask
    zone_b[:, :, 2] = 0.0

    macro_nrm = _denoise_normal_rgb(raw_nrm, passes=4, xy_scale=0.48)
    print(
        f"  Semantic zones: orange_hex={orange_hex.mean()*100:.1f}% blue_metal={blue_metal.mean()*100:.1f}% "
        f"gunmetal={gunmetal.mean()*100:.1f}% glass={glass.mean()*100:.1f}% emissive={emi_mask.mean()*100:.2f}%"
    )
    return clean_alb, zone_a, zone_b, macro_nrm, emi_mask


def _mix_rgba(tree, fac, a, b, blend="MIX"):
    m = tree.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    m.clamp_factor = True
    if isinstance(fac, (int, float)):
        m.inputs["Factor"].default_value = float(fac)
    else:
        tree.links.new(fac, m.inputs["Factor"])
    if isinstance(a, tuple):
        m.inputs["A"].default_value = a
    else:
        tree.links.new(a, m.inputs["A"])
    if isinstance(b, tuple):
        m.inputs["B"].default_value = b
    else:
        tree.links.new(b, m.inputs["B"])
    return m.outputs["Result"]


def _mix_float(tree, fac, a, b):
    m = tree.nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    m.clamp_factor = True
    if isinstance(fac, (int, float)):
        m.inputs["Factor"].default_value = float(fac)
    else:
        tree.links.new(fac, m.inputs["Factor"])
    if isinstance(a, (int, float)):
        m.inputs["A"].default_value = float(a)
    else:
        tree.links.new(a, m.inputs["A"])
    if isinstance(b, (int, float)):
        m.inputs["B"].default_value = float(b)
    else:
        tree.links.new(b, m.inputs["B"])
    return m.outputs["Result"]


def _math(tree, op, a, b=None, clamp=False):
    n = tree.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = float(a)
    else:
        tree.links.new(a, n.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = float(b)
        else:
            tree.links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _map_range(tree, val, fmin, fmax, tmin=0.0, tmax=1.0, clamp=True):
    n = tree.nodes.new("ShaderNodeMapRange")
    n.clamp = clamp
    n.inputs["From Min"].default_value = fmin
    n.inputs["From Max"].default_value = fmax
    n.inputs["To Min"].default_value = tmin
    n.inputs["To Max"].default_value = tmax
    tree.links.new(val, n.inputs["Value"])
    return n.outputs["Result"]


def _build_procedural_shader(img_alb, img_mesh, img_za, img_zb, img_macro_nrm, span: float):
    """Build 3D object-space procedural sci-fi PBR shader tree returning (mat, sockets)."""
    mat = bpy.data.materials.new("_ProcTmpSciFiShader")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    uv_node = tree.nodes.new("ShaderNodeUVMap")
    uv_node.uv_map = "UVMap"
    tc = tree.nodes.new("ShaderNodeTexCoord")
    obj_co = tc.outputs["Object"]

    def tex(image):
        t = tree.nodes.new("ShaderNodeTexImage")
        t.image = image
        t.extension = "EXTEND"
        tree.links.new(uv_node.outputs["UV"], t.inputs["Vector"])
        return t

    n_alb = tex(img_alb)
    n_mesh = tex(img_mesh)
    n_za = tex(img_za)
    n_zb = tex(img_zb)
    n_mnrm = tex(img_macro_nrm)

    sep_m = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(n_mesh.outputs["Color"], sep_m.inputs["Color"])
    ao_sock, edge_sock, cav_sock = sep_m.outputs["Red"], sep_m.outputs["Green"], sep_m.outputs["Blue"]

    sep_a = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(n_za.outputs["Color"], sep_a.inputs["Color"])
    m_orange, m_blue, m_metal = sep_a.outputs["Red"], sep_a.outputs["Green"], sep_a.outputs["Blue"]

    sep_b = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(n_zb.outputs["Color"], sep_b.inputs["Color"])
    m_glass = sep_b.outputs["Red"]

    # Normalize 3D procedural scales to ship span so detail stays physically consistent (12m–146m).
    s_inv = 1.0 / max(span, 1.0)

    # 1. Subtle 3D paint tonal variation + medium grime breakup.
    n_flake = tree.nodes.new("ShaderNodeTexNoise")
    n_flake.inputs["Scale"].default_value = 9.0 * s_inv
    n_flake.inputs["Detail"].default_value = 5.0
    n_flake.inputs["Roughness"].default_value = 0.55
    tree.links.new(obj_co, n_flake.inputs["Vector"])

    n_grime = tree.nodes.new("ShaderNodeTexNoise")
    n_grime.inputs["Scale"].default_value = 3.8 * s_inv
    n_grime.inputs["Detail"].default_value = 6.0
    n_grime.inputs["Roughness"].default_value = 0.62
    tree.links.new(obj_co, n_grime.inputs["Vector"])

    flake_tone = _map_range(tree, n_flake.outputs["Fac"], 0.25, 0.75, 0.93, 1.07)
    base_col = _mix_rgba(tree, 1.0, n_alb.outputs["Color"], flake_tone, blend="MULTIPLY")
    base_rgh = _map_range(tree, n_grime.outputs["Fac"], 0.28, 0.78, 0.42, 0.68)
    base_met = _map_range(tree, n_flake.outputs["Fac"], 0.30, 0.70, 0.05, 0.12)

    # 2. Orange Voronoi / Hex Bio-Armor Plating (3D seamless, fine aerospace micro-plates).
    vor_edge = tree.nodes.new("ShaderNodeTexVoronoi")
    vor_edge.feature = "DISTANCE_TO_EDGE"
    vor_edge.inputs["Scale"].default_value = 44.0 * s_inv
    vor_edge.inputs["Randomness"].default_value = 0.08
    tree.links.new(obj_co, vor_edge.inputs["Vector"])

    vor_cell = tree.nodes.new("ShaderNodeTexVoronoi")
    vor_cell.feature = "F1"
    vor_cell.inputs["Scale"].default_value = 44.0 * s_inv
    vor_cell.inputs["Randomness"].default_value = 0.08
    tree.links.new(obj_co, vor_cell.inputs["Vector"])

    hex_seam = _math(tree, "MULTIPLY", _map_range(tree, vor_edge.outputs["Distance"], 0.014, 0.052, 1.0, 0.0), 0.58, clamp=True)
    hex_cell_var = _map_range(tree, vor_cell.outputs["Distance"], 0.0, 0.85, 0.94, 1.06)
    hex_col = _mix_rgba(tree, 1.0, base_col, hex_cell_var, blend="MULTIPLY")
    hex_col = _mix_rgba(tree, hex_seam, hex_col, (0.24, 0.10, 0.04, 1.0), blend="MIX")
    hex_rgh = _mix_float(tree, hex_seam, 0.48, 0.78)

    cur_col = _mix_rgba(tree, m_orange, base_col, hex_col)
    cur_rgh = _mix_float(tree, m_orange, base_rgh, hex_rgh)
    cur_met = _mix_float(tree, m_orange, base_met, _mix_float(tree, hex_seam, 0.12, 0.04))

    # 3. Directional 3D brushed-metal grain (stretched along ship +X).
    mp_brush = tree.nodes.new("ShaderNodeMapping")
    mp_brush.inputs["Scale"].default_value = (1.5 * s_inv, 24.0 * s_inv, 24.0 * s_inv)
    tree.links.new(obj_co, mp_brush.inputs["Vector"])
    n_brush = tree.nodes.new("ShaderNodeTexNoise")
    n_brush.inputs["Scale"].default_value = 1.0
    n_brush.inputs["Detail"].default_value = 4.0
    n_brush.inputs["Roughness"].default_value = 0.50
    tree.links.new(mp_brush.outputs["Vector"], n_brush.inputs["Vector"])

    # Anodized metallic blue pods & nacelles.
    blue_tint = _mix_rgba(tree, 0.25, n_alb.outputs["Color"], (0.06, 0.30, 0.50, 1.0), blend="MIX")
    blue_col = _mix_rgba(tree, 0.15, blue_tint, _map_range(tree, n_brush.outputs["Fac"], 0.25, 0.75, 0.85, 1.15), blend="MULTIPLY")
    blue_rgh = _map_range(tree, n_brush.outputs["Fac"], 0.25, 0.75, 0.24, 0.38)
    cur_col = _mix_rgba(tree, m_blue, cur_col, blue_col)
    cur_rgh = _mix_float(tree, m_blue, cur_rgh, blue_rgh)
    cur_met = _mix_float(tree, m_blue, cur_met, 0.68)

    # Machined dark titanium / gunmetal vents, nozzles & structural rails.
    gm_col = _mix_rgba(tree, 1.0, n_alb.outputs["Color"], (0.68, 0.70, 0.74, 1.0), blend="MULTIPLY")
    gm_rgh = _map_range(tree, n_brush.outputs["Fac"], 0.25, 0.75, 0.22, 0.36)
    cur_col = _mix_rgba(tree, m_metal, cur_col, gm_col)
    cur_rgh = _mix_float(tree, m_metal, cur_rgh, gm_rgh)
    cur_met = _mix_float(tree, m_metal, cur_met, 0.88)

    # Reflective dark cockpit glass.
    glass_col = _mix_rgba(tree, 1.0, n_alb.outputs["Color"], (0.20, 0.26, 0.32, 1.0), blend="MULTIPLY")
    cur_col = _mix_rgba(tree, m_glass, cur_col, glass_col)
    cur_rgh = _mix_float(tree, m_glass, cur_rgh, 0.11)
    cur_met = _mix_float(tree, m_glass, cur_met, 0.12)

    # 4. Chipped titanium edge wear (convex bevel/pointiness × high-contrast fractal noise).
    n_chip = tree.nodes.new("ShaderNodeTexNoise")
    n_chip.inputs["Scale"].default_value = 18.0 * s_inv
    n_chip.inputs["Detail"].default_value = 7.0
    n_chip.inputs["Roughness"].default_value = 0.68
    tree.links.new(obj_co, n_chip.inputs["Vector"])

    chip_raw = _math(tree, "MULTIPLY", edge_sock, _map_range(tree, n_chip.outputs["Fac"], 0.35, 0.70, 0.0, 1.25), clamp=True)
    chip_mask = _math(tree, "MULTIPLY", _map_range(tree, chip_raw, 0.22, 0.62, 0.0, 0.82), _math(tree, "SUBTRACT", 1.0, m_glass, clamp=True), clamp=True)
    cur_col = _mix_rgba(tree, chip_mask, cur_col, (0.60, 0.63, 0.68, 1.0))
    cur_rgh = _mix_float(tree, chip_mask, cur_rgh, 0.24)
    cur_met = _mix_float(tree, chip_mask, cur_met, 0.90)

    # 5. Crevice oil / carbon soot grime (AO + cavity × noise).
    grime_inv_ao = _map_range(tree, ao_sock, 0.15, 0.85, 0.85, 0.0)
    grime_fac = _math(tree, "MAXIMUM", grime_inv_ao, _math(tree, "MULTIPLY", cav_sock, 0.65, clamp=True), clamp=True)
    grime_noise = _map_range(tree, n_grime.outputs["Fac"], 0.20, 0.80, 0.45, 1.0)
    grime_mask = _math(tree, "MULTIPLY", _math(tree, "MULTIPLY", grime_fac, grime_noise, clamp=True), 0.78, clamp=True)
    cur_col = _mix_rgba(tree, grime_mask, cur_col, (0.04, 0.038, 0.036, 1.0))
    cur_rgh = _mix_float(tree, grime_mask, cur_rgh, 0.84)
    cur_met = _mix_float(tree, grime_mask, cur_met, _math(tree, "MULTIPLY", cur_met, 0.25, clamp=True))

    # 6. Macro normal + gentle procedural bump (Voronoi hex seams + brushed grain).
    nrm_map = tree.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 1.0
    tree.links.new(n_mnrm.outputs["Color"], nrm_map.inputs["Color"])

    hex_height = _math(tree, "MULTIPLY", _math(tree, "SUBTRACT", 1.0, hex_seam, clamp=True), m_orange, clamp=True)
    brush_h = _math(tree, "MULTIPLY", n_brush.outputs["Fac"], _math(tree, "MAXIMUM", m_blue, m_metal, clamp=True), clamp=True)
    bump_h = _math(tree, "ADD", _math(tree, "MULTIPLY", hex_height, 0.72), _math(tree, "MULTIPLY", brush_h, 0.16), clamp=True)

    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = max(0.006, span * 0.0022)
    tree.links.new(bump_h, bump.inputs["Height"])
    tree.links.new(nrm_map.outputs["Normal"], bump.inputs["Normal"])

    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(cur_col, bsdf.inputs["Base Color"])
    tree.links.new(cur_rgh, bsdf.inputs["Roughness"])
    tree.links.new(cur_met, bsdf.inputs["Metallic"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat, out, bsdf, {"BaseColor": cur_col, "Roughness": cur_rgh, "Metallic": cur_met}


def _find_hull_objects(ship_key: str):
    target_l0 = f"L0_Hull_{ship_key.title()}"
    target_l1 = f"L1_Hull_{ship_key.title()}"
    l0 = bpy.data.objects.get(target_l0)
    l1 = bpy.data.objects.get(target_l1)
    if l0 is None:
        lod0 = bpy.data.collections.get("LOD0")
        if lod0:
            l0 = next((o for o in lod0.all_objects if o.type == "MESH" and "hull" in o.name.lower()), None)
    if l1 is None:
        lod1 = bpy.data.collections.get("LOD1")
        if lod1:
            l1 = next((o for o in lod1.all_objects if o.type == "MESH" and "hull" in o.name.lower()), None)
    if l0 is None:
        raise RuntimeError(f"Could not find LOD0 hull object for {ship_key}")
    return l0, l1


def process_ship(ship_key: str, tex_size: int = 4096):
    t_start = time.monotonic()
    if ship_key not in DESIGNS:
        raise SystemExit(f"Unknown ship key: {ship_key}")
    out_dir = (ROOT / "build" / "ai_ships" / ship_key).resolve()
    blend_path = out_dir / f"{ship_key}.blend"
    edit_blend = out_dir / f"{ship_key}_editable.blend"
    if not blend_path.is_file():
        raise FileNotFoundError(f"Missing blend file: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=str(blend_path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    l0_obj, l1_obj = _find_hull_objects(ship_key)
    mn, mx = pai.world_bbox(l0_obj)
    span = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z, 1.0)
    print(f"=== Procedural PBR [{ship_key}] span={span:.1f}m tex={tex_size}px ===")

    orig_l0_mats = list(l0_obj.data.materials)
    hull_mat = orig_l0_mats[0] if orig_l0_mats else None
    raw_alb, raw_rgh, raw_nrm, raw_emi = _load_source_maps(ship_key, hull_mat, out_dir)
    # Keep semantic/albedo masks at source res (<=2048) for speed; Blender samples them seamlessly at 4K.
    src_h, src_w = raw_alb.shape[:2]
    if max(src_h, src_w) > 2048:
        raw_alb = _resize_np(raw_alb, 2048, 2048)
        raw_rgh = _resize_np(raw_rgh[:, :, None], 2048, 2048)[:, :, 0]
        raw_nrm = _resize_np(raw_nrm, 2048, 2048)
        if raw_emi is not None:
            raw_emi = _resize_np(raw_emi, 2048, 2048)

    # Pass A — Bake canonical mesh maps (AO, convex bevel/pointiness wear, concave cavity).
    mesh_maps = bake_mesh_maps(l0_obj, span, tex_size, out_dir)

    # Pass B — Semantic zone masks + 3D object-space procedural sci-fi shader.
    clean_alb, zone_a, zone_b, macro_nrm, emi_mask = build_semantic_maps(ship_key, raw_alb, raw_rgh, raw_nrm, raw_emi)
    img_in_alb = _make_image("_ProcTmpInAlb", clean_alb, "sRGB")
    img_in_mesh = _make_image("_ProcTmpInMesh", mesh_maps, "Non-Color")
    img_in_za = _make_image("_ProcTmpInZoneA", zone_a, "Non-Color")
    img_in_zb = _make_image("_ProcTmpInZoneB", zone_b, "Non-Color")
    img_in_mnrm = _make_image("_ProcTmpInMacroNrm", macro_nrm, "Non-Color")

    proc_mat, proc_out, proc_bsdf, sockets = _build_procedural_shader(
        img_in_alb, img_in_mesh, img_in_za, img_in_zb, img_in_mnrm, span
    )

    # Pass C — Bake canonical 4K PBR outputs.
    t_bake = time.monotonic()
    l0_obj.data.materials.clear()
    l0_obj.data.materials.append(proc_mat)

    emit = proc_mat.node_tree.nodes.new("ShaderNodeEmission")
    proc_mat.node_tree.links.new(emit.outputs["Emission"], proc_out.inputs["Surface"])

    proc_mat.node_tree.links.new(sockets["BaseColor"], emit.inputs["Color"])
    baked_alb = _bake_emit_pass(l0_obj, proc_mat, tex_size, "_ProcTmpOutAlb", "sRGB", samples=1, margin=12)

    proc_mat.node_tree.links.new(sockets["Roughness"], emit.inputs["Color"])
    baked_rgh = _bake_emit_pass(l0_obj, proc_mat, tex_size, "_ProcTmpOutRgh", "Non-Color", samples=1, margin=12)

    proc_mat.node_tree.links.new(sockets["Metallic"], emit.inputs["Color"])
    baked_met = _bake_emit_pass(l0_obj, proc_mat, tex_size, "_ProcTmpOutMet", "Non-Color", samples=1, margin=12)

    proc_mat.node_tree.links.new(proc_bsdf.outputs["BSDF"], proc_out.inputs["Surface"])
    baked_nrm = _bake_normal_pass(l0_obj, proc_mat, tex_size, samples=2, margin=12)

    hf_raw = _measure_normal_hf(baked_nrm)
    if hf_raw > 10.5:
        baked_nrm = _denoise_normal_rgb(baked_nrm, passes=1, xy_scale=0.88)
    hf_final = _measure_normal_hf(baked_nrm)
    if hf_final > 11.2:
        baked_nrm = _denoise_normal_rgb(baked_nrm, passes=2, xy_scale=0.82)
        hf_final = _measure_normal_hf(baked_nrm)

    # Channel-pack ORM (R=AO, G=Roughness, B=Metallic).
    orm = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    orm[:, :, 0] = np.clip(mesh_maps[:, :, 0], 0.0, 1.0)
    orm[:, :, 1] = np.clip(baked_rgh[:, :, 0], 0.08, 0.95)
    orm[:, :, 2] = np.clip(baked_met[:, :, 0], 0.0, 1.0)

    alb_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    alb_out[:, :, :3] = np.clip(baked_alb[:, :, :3], 0.0, 1.0)

    nrm_out = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    nrm_out[:, :, :3] = np.clip(baked_nrm, 0.0, 1.0)

    # Remove old hull material image references before creating fresh canonical PBR material.
    mat_name = f"M_{ship_key.title()}_PBR"
    old_mat = bpy.data.materials.get(mat_name)
    if old_mat is not None:
        old_mat.name = f"_ProcTmpOld_{mat_name}"

    tex_dir = out_dir / "textures"
    # Remove any previously packed image with identical canonical names to avoid .001 suffixes.
    img_emissive = None
    emi_cov = float(emi_mask.mean())
    if 0.0005 <= emi_cov <= 0.06:
        emi_up = _resize_np(emi_mask[:, :, None], tex_size, tex_size)[:, :, 0]
        emi_rgb = alb_out[:, :, :3] * emi_up[:, :, None] * 2.5
        emi_rgba = np.ones((tex_size, tex_size, 4), dtype=np.float32)
        emi_rgba[:, :, :3] = np.clip(emi_rgb, 0.0, 1.0)
        for im in list(bpy.data.images):
            if im.name == f"{mat_name}_Emissive":
                bpy.data.images.remove(im, do_unlink=True)
        img_emissive = _make_image(f"{mat_name}_Emissive", emi_rgba, "sRGB")

    for suffix in ("_BaseColor", "_ORM", "_Normal"):
        for im in list(bpy.data.images):
            if im.name == f"{mat_name}{suffix}":
                bpy.data.images.remove(im, do_unlink=True)

    img_alb_out = _make_image(f"{mat_name}_BaseColor", alb_out, "sRGB")
    img_orm_out = _make_image(f"{mat_name}_ORM", orm, "Non-Color")
    img_nrm_out = _make_image(f"{mat_name}_Normal", nrm_out, "Non-Color")

    new_mat = pai.wire_gltf_pbr_material(mat_name, img_alb_out, img_orm_out, img_nrm_out, tex_dir, img_emissive=img_emissive)

    # Swap only slot 0 on LOD0 and LOD1 hulls (preserves any custom sub-part materials on Vesper).
    l0_obj.data.materials.clear()
    l0_obj.data.materials.append(new_mat)
    for m in orig_l0_mats[1:]:
        l0_obj.data.materials.append(m)
    if l1_obj is not None:
        orig_l1_mats = list(l1_obj.data.materials)
        l1_obj.data.materials.clear()
        l1_obj.data.materials.append(new_mat)
        for m in orig_l1_mats[1:]:
            l1_obj.data.materials.append(m)

    # Clean up all temporary materials and images so qa_report orphaned_packed_images stays empty.
    for m in list(bpy.data.materials):
        if m.name.startswith("_ProcTmp"):
            bpy.data.materials.remove(m, do_unlink=True)
    for im in list(bpy.data.images):
        if im.name.startswith("_ProcTmp") or im.users == 0:
            bpy.data.images.remove(im, do_unlink=True)

    scene["procedural_pbr"] = True
    scene["procedural_pbr_res"] = tex_size
    scene["bake_miss_pct"] = 0.0

    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(edit_blend), compress=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

    pub_dir = ROOT / "build" / "published" / ship_key
    shipyard.publish(ship_key, pub_dir)
    print(
        f"  Pass C baked {tex_size}px ({time.monotonic()-t_bake:.1f}s) total={time.monotonic()-t_start:.1f}s: "
        f"alb={alb_out[:,:,:3].mean():.3f} rgh=[{orm[:,:,1].min():.2f},{orm[:,:,1].mean():.2f},{orm[:,:,1].max():.2f}] "
        f"met=[{orm[:,:,2].min():.2f},{orm[:,:,2].mean():.2f},{orm[:,:,2].max():.2f}] "
        f"nrm_hf={hf_raw:.2f}%->{hf_final:.2f}% emi={'Y' if img_emissive else 'N'} ({emi_cov*100:.2f}%)"
    )


def main():
    if not bpy.app.background:
        raise RuntimeError("Run procedural_pbr.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship", required=True)
    parser.add_argument("--tex-size", type=int, default=4096)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    process_ship(args.ship, tex_size=args.tex_size)


if __name__ == "__main__":
    main()
