"""Reusable Blender artifact inspector: clay orthos, 6-zone close-ups, and roughness audit.

Exposes lumps, spikes, melted sub-assemblies, and wavy baked normal maps that full-ship
textured renders hide. Outputs:
  - artifact_audit.json      (per-zone spike/wiggle/crease stats + normal-map roughness)
  - clay_sheet.png           (2x3 matte clay + AO/pointiness across top/bottom/side/front/rear/3q)
  - zones_clay_sheet.png     (2x3 960x720 close-up clay crops of 6 anatomical zones)
  - zones_textured_sheet.png (2x3 960x720 close-up textured crops using identical cameras)
"""

import argparse
import json
from math import degrees, radians
from pathlib import Path
import subprocess
import sys

import bpy
import bmesh
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fleet.catalog import DESIGNS

VENV_PY = ROOT / "build" / "tools" / "trellis-silicon" / ".venv" / "bin" / "python"


def _vesper_zones():
    """6 anatomical zones & close-up inspection cameras tuned for the 16m Vesper."""
    return [
        (
            "nose_and_blue_pod",
            lambda c: c.x > 0.0 and abs(c.y) < 1.85 and c.z < 1.15,
            (6.8, -2.4, 1.3),
            (3.3, 0.0, 0.25),
            3.6,
        ),
        (
            "cockpit_collar",
            lambda c: 0.3 < c.x < 3.1 and abs(c.y) < 1.5 and c.z >= 0.75,
            (4.0, -3.2, 3.0),
            (1.6, 0.0, 1.15),
            3.2,
        ),
        (
            "tusks_and_gun_pods",
            lambda c: c.x > 0.5 and 1.7 <= abs(c.y) < 5.1,
            (7.4, -5.6, 1.7),
            (4.1, -2.9, -0.25),
            4.8,
        ),
        (
            "main_wings_and_spine",
            lambda c: -6.2 <= c.x <= 0.5 and abs(c.y) < 5.6,
            (-0.8, -6.4, 5.2),
            (-2.8, -1.8, 0.9),
            6.8,
        ),
        (
            "wingtip_nacelles",
            lambda c: abs(c.y) >= 5.6,
            (-1.2, -9.8, 0.8),
            (-5.0, -7.0, -0.6),
            4.5,
        ),
        (
            "rear_engines_and_vents",
            lambda c: c.x < -6.1 and abs(c.y) < 5.6,
            (-11.8, -3.2, 1.4),
            (-6.8, 0.0, -0.1),
            5.6,
        ),
    ]


def _generic_zones(mn: Vector, mx: Vector):
    ctr = (mn + mx) * 0.5
    sz = mx - mn
    span = max(sz.x, sz.y, sz.z, 1.0)
    dx, dy, dz = sz.x, sz.y, sz.z
    return [
        (
            "nose",
            lambda c: c.x > ctr.x + dx * 0.2,
            (mx.x + span * 0.35, -span * 0.22, ctr.z + span * 0.14),
            (mx.x - dx * 0.15, 0.0, ctr.z),
            span * 0.45,
        ),
        (
            "dorsal_mid",
            lambda c: abs(c.x - ctr.x) <= dx * 0.25 and c.z >= ctr.z,
            (ctr.x + span * 0.22, -span * 0.36, mx.z + span * 0.32),
            (ctr.x, 0.0, ctr.z + dz * 0.15),
            span * 0.50,
        ),
        (
            "starboard_wing",
            lambda c: c.y < ctr.y - dy * 0.15,
            (ctr.x + span * 0.25, mn.y - span * 0.35, ctr.z + span * 0.22),
            (ctr.x, mn.y + dy * 0.22, ctr.z),
            span * 0.55,
        ),
        (
            "port_wing",
            lambda c: c.y > ctr.y + dy * 0.15,
            (ctr.x + span * 0.25, mx.y + span * 0.35, ctr.z + span * 0.22),
            (ctr.x, mx.y - dy * 0.22, ctr.z),
            span * 0.55,
        ),
        (
            "belly",
            lambda c: c.z < ctr.z - dz * 0.08,
            (ctr.x + span * 0.2, -span * 0.32, mn.z - span * 0.42),
            (ctr.x, 0.0, mn.z + dz * 0.18),
            span * 0.65,
        ),
        (
            "rear",
            lambda c: c.x < ctr.x - dx * 0.2,
            (mn.x - span * 0.42, -span * 0.20, ctr.z + span * 0.14),
            (mn.x + dx * 0.12, 0.0, ctr.z),
            span * 0.55,
        ),
    ]


def _group_bounds(group):
    xs, ys, zs = [], [], []
    for obj in group.all_objects:
        if obj.type != "MESH":
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            wc = mw @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
    if not xs:
        return Vector((-1, -1, -1)), Vector((1, 1, 1))
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def _measure_obj_zones(objs, zone_defs, span=16.0):
    spike_thresh = max(1e-4, span * 0.00156)
    wiggle_thresh = max(1e-4, span * 0.00050)
    results = {}
    for zname, pred, *_ in zone_defs:
        results[zname] = {
            "edges": 0,
            "sharp25": 0,
            "sharp45": 0,
            "verts": 0,
            "spike_verts": 0,
            "wiggle_verts": 0,
            "open_edges": 0,
            "non_manifold_edges": 0,
        }
    totals = {
        "triangles": 0,
        "edges": 0,
        "sharp25": 0,
        "sharp45": 0,
        "verts": 0,
        "spike_verts": 0,
        "wiggle_verts": 0,
        "open_edges": 0,
        "non_manifold_edges": 0,
    }
    for obj in objs:
        if obj.type != "MESH":
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.normal_update()
        mesh = obj.data
        mesh.calc_loop_triangles()
        totals["triangles"] += len(mesh.loop_triangles)

        for e in bm.edges:
            mid = (e.verts[0].co + e.verts[1].co) * 0.5
            is_open = len(e.link_faces) == 1
            is_nm = len(e.link_faces) > 2
            ang = degrees(e.calc_face_angle(0.0)) if len(e.link_faces) == 2 else 0.0
            totals["edges"] += 1
            if is_open:
                totals["open_edges"] += 1
            if is_nm:
                totals["non_manifold_edges"] += 1
            if ang > 25.0:
                totals["sharp25"] += 1
            if ang > 45.0:
                totals["sharp45"] += 1
            for zname, pred, *_ in zone_defs:
                if pred(mid):
                    r = results[zname]
                    r["edges"] += 1
                    if is_open:
                        r["open_edges"] += 1
                    if is_nm:
                        r["non_manifold_edges"] += 1
                    if ang > 25.0:
                        r["sharp25"] += 1
                    if ang > 45.0:
                        r["sharp45"] += 1

        for v in bm.verts:
            if len(v.link_edges) < 3:
                continue
            avg = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
            dev = abs((v.co - avg).dot(v.normal))
            is_spike = dev > spike_thresh
            is_wiggle = wiggle_thresh < dev <= spike_thresh
            totals["verts"] += 1
            if is_spike:
                totals["spike_verts"] += 1
            elif is_wiggle:
                totals["wiggle_verts"] += 1
            for zname, pred, *_ in zone_defs:
                if pred(v.co):
                    r = results[zname]
                    r["verts"] += 1
                    if is_spike:
                        r["spike_verts"] += 1
                    elif is_wiggle:
                        r["wiggle_verts"] += 1
        bm.free()

    formatted_zones = {}
    for zname, r in results.items():
        ec = max(r["edges"], 1)
        vc = max(r["verts"], 1)
        formatted_zones[zname] = {
            **r,
            "sharp25_pct": round(100.0 * r["sharp25"] / ec, 1),
            "sharp45_pct": round(100.0 * r["sharp45"] / ec, 1),
            "spike_pct": round(100.0 * r["spike_verts"] / vc, 1),
            "wiggle_pct": round(100.0 * r["wiggle_verts"] / vc, 1),
        }
    ec_t = max(totals["edges"], 1)
    vc_t = max(totals["verts"], 1)
    totals_fmt = {
        **totals,
        "sharp25_pct": round(100.0 * totals["sharp25"] / ec_t, 1),
        "sharp45_pct": round(100.0 * totals["sharp45"] / ec_t, 1),
        "spike_pct": round(100.0 * totals["spike_verts"] / vc_t, 1),
        "wiggle_pct": round(100.0 * totals["wiggle_verts"] / vc_t, 1),
    }
    return totals_fmt, formatted_zones


def _measure_normal_roughness(lod0_group):
    seen = set()
    reports = []
    for obj in lod0_group.all_objects:
        if obj.type != "MESH":
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type != "TEX_IMAGE" or not node.image:
                    continue
                img = node.image
                if "Normal" not in img.name or img.name in seen:
                    continue
                seen.add(img.name)
                w, h = img.size
                if w < 16 or h < 16:
                    continue
                px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
                # Stride downsample if huge (4K -> 1K) so Laplacian executes fast in memory.
                step = max(1, min(w, h) // 1024)
                sub = px[::step, ::step, :3]
                rg_dev = np.abs(sub[:, :, 0] - 0.5) + np.abs(sub[:, :, 1] - 0.5)
                # Measure roughness across the FULL normal map surface (excluding blank zero gutters),
                # NOT just sloped groove pixels (otherwise crisp CAD panel seams self-penalize!).
                mask = (sub[:, :, 2] > 0.25)
                if mask.sum() < 100:
                    reports.append({
                        "image": img.name,
                        "size": [w, h],
                        "active_pct": 0.0,
                        "laplacian_std": 0.0,
                        "high_freq_pct": 0.0,
                    })
                    continue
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
                m_inner = mask[1:-1, 1:-1]
                vals = lap_mag[m_inner]
                reports.append({
                    "image": img.name,
                    "size": [w, h],
                    "sloped_pct": round(100.0 * float((rg_dev > 0.008).mean()), 2),
                    "laplacian_std": round(float(vals.std()), 5),
                    "laplacian_mean": round(float(vals.mean()), 5),
                    "high_freq_pct": round(100.0 * float((vals > 0.18).mean()), 2),
                })
    return reports


def _make_clay_material(span=16.0):
    """Matte neutral-grey clay + Pointiness & AO cavity shading to expose every lump and crooked line."""
    name = "M_Inspect_Clay"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.44
    ramp.color_ramp.elements[0].color = (0.14, 0.15, 0.17, 1.0)
    ramp.color_ramp.elements[1].position = 0.56
    ramp.color_ramp.elements[1].color = (0.82, 0.83, 0.85, 1.0)
    ao = tree.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = max(0.25, span * 0.034)
    ao.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.65
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    out = tree.nodes.new("ShaderNodeOutputMaterial")

    tree.links.new(geo.outputs["Pointiness"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], mix.inputs["A"])
    tree.links.new(ao.outputs["AO"], mix.inputs["B"])
    tree.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _setup_lighting(scene, insp_group, span, clay_mode=True):
    world = bpy.data.worlds.get("Inspect_World") or bpy.data.worlds.new("Inspect_World")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    bg = tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.20, 0.22, 0.26, 1.0) if clay_mode else (0.14, 0.16, 0.20, 1.0)
    bg.inputs["Strength"].default_value = 0.55 if clay_mode else 0.72
    out = tree.nodes.new("ShaderNodeOutputWorld")
    tree.links.new(bg.outputs["Background"], out.inputs["Surface"])

    for obj in list(insp_group.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    def add_sun(name, dir_from, energy, color, angle_deg):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = radians(angle_deg)
        lo = bpy.data.objects.new(name, ld)
        insp_group.objects.link(lo)
        lo.location = Vector(dir_from) * span * 2.0
        lo.rotation_euler = (-Vector(dir_from)).to_track_quat("-Z", "Y").to_euler()

    def add_area(name, pos, energy, color, size_mult):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "DISK"
        ld.size = span * size_mult
        ld.energy = energy * span * span
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        insp_group.objects.link(lo)
        lo.location = Vector(pos) * span
        lo.rotation_euler = (-lo.location).to_track_quat("-Z", "Y").to_euler()

    # Raking directional key light reveals subtle waviness & lumps dramatically in clay mode.
    add_sun("Insp_Key", (0.85, -0.75, 0.78), 3.4 if clay_mode else 2.8, (1.0, 0.97, 0.93), 2.5 if clay_mode else 5.0)
    add_area("Insp_Fill", (-1.1, 1.0, 0.65), 11.0 if clay_mode else 14.0, (0.84, 0.91, 1.0), 0.75)
    add_area("Insp_Under", (0.15, -0.25, -1.6), 12.0 if clay_mode else 14.0, (0.86, 0.91, 1.0), 0.90)
    add_area("Insp_Rim", (-1.5, -0.25, 0.35), 10.0 if clay_mode else 12.0, (1.0, 0.95, 0.88), 0.45)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"


def _make_cam(insp_group, name, pos, target, ortho_scale=None, lens_mm=50.0):
    cd = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    else:
        cd.type = "PERSP"
        cd.lens = lens_mm
    cd.clip_start = 0.05
    cd.clip_end = 500.0
    co = bpy.data.objects.new(name, cd)
    insp_group.objects.link(co)
    co.location = Vector(pos)
    direction = Vector(target) - co.location
    up = "Y"
    if abs(direction.normalized().z) > 0.98:
        co.rotation_euler = direction.to_track_quat("-Z", "X").to_euler()
    else:
        co.rotation_euler = direction.to_track_quat("-Z", up).to_euler()
    return co


def _render_cam(scene, cam_obj, out_path: Path):
    scene.camera = cam_obj
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def _compose_sheet(panels, dest: Path, title=""):
    if not VENV_PY.is_file():
        print(f"Warning: {VENV_PY} missing; skipping contact sheet {dest.name}")
        return None
    script = r"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

panels = json.loads(sys.argv[1])
dest = Path(sys.argv[2])
title = sys.argv[3]
tw, th = 640, 480
pad = 12
label_h = 26
top_h = 34 if title else 0
cw = 3 * tw + 4 * pad
ch = top_h + 2 * (th + label_h) + 3 * pad
canvas = Image.new("RGB", (cw, ch), (18, 22, 28))
draw = ImageDraw.Draw(canvas)
font = ImageFont.load_default()
if title:
    draw.text((pad, 10), title, fill=(240, 244, 250), font=font)
for idx, (label, path_str) in enumerate(panels):
    r, c = divmod(idx, 3)
    x0 = pad + c * (tw + pad)
    y0 = top_h + pad + r * (th + label_h + pad)
    draw.text((x0 + 4, y0 + 5), label, fill=(220, 228, 240), font=font)
    box_y = y0 + label_h
    draw.rectangle([x0, box_y, x0 + tw, box_y + th], fill=(10, 12, 16), outline=(52, 62, 76))
    p = Path(path_str)
    if p.is_file():
        im = Image.open(p).convert("RGB")
        im.thumbnail((tw - 2, th - 2), Image.Resampling.LANCZOS)
        ox = x0 + (tw - im.width) // 2
        oy = box_y + (th - im.height) // 2
        canvas.paste(im, (ox, oy))
canvas.save(dest, format="PNG")
"""
    res = subprocess.run([str(VENV_PY), "-c", script, json.dumps(panels), str(dest), title], capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Warning: sheet build failed ({dest.name}): {res.stderr.strip()}")
        return None
    return str(dest)


def main():
    if not bpy.app.background:
        raise RuntimeError("Run inspect_artifacts.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ship", default=None)
    parser.add_argument("--max-spike-pct", type=float, default=15.0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    out_dir = args.out.resolve()
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    key = args.ship or scene.get("ship_key") or "unknown"
    groups = scene.collection.children
    lod0 = groups["LOD0"]
    lod0.hide_render = lod0.hide_viewport = False
    for gname in ("LOD1", "Sockets", "Collision", "Studio"):
        if gname in groups:
            groups[gname].hide_render = True
            if gname != "Studio":
                groups[gname].hide_viewport = True

    mn, mx = _group_bounds(lod0)
    ctr = (mn + mx) * 0.5
    span = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z, 1.0)
    zone_defs = _vesper_zones() if key == "vesper" else _generic_zones(mn, mx)

    hull_objs = [o for o in lod0.all_objects if o.type == "MESH" and o.name.startswith("L0_Hull_")]
    all_objs = [o for o in lod0.all_objects if o.type == "MESH"]
    hull_totals, hull_zones = _measure_obj_zones(hull_objs or all_objs, zone_defs, span=span)
    lod0_totals, lod0_zones = _measure_obj_zones(all_objs, zone_defs, span=span)
    normal_reports = _measure_normal_roughness(lod0)

    worst = sorted(
        (
            {
                "zone": z,
                "hull_spike_pct": hull_zones[z]["spike_pct"],
                "hull_sharp25_pct": hull_zones[z]["sharp25_pct"],
                "lod0_spike_pct": lod0_zones[z]["spike_pct"],
                "hull_wiggle_verts": hull_zones[z]["wiggle_verts"],
            }
            for z in hull_zones
        ),
        key=lambda item: (item["hull_spike_pct"], item["hull_sharp25_pct"]),
        reverse=True,
    )

    # Render diagnostic sheets using a temporary collection & material override.
    insp_group = bpy.data.collections.new("InspectTmp")
    scene.collection.children.link(insp_group)
    clay_mat = _make_clay_material(span=span)
    _setup_lighting(scene, insp_group, span, clay_mode=True)

    ortho_views = [
        ("TOP", ctr + Vector((0.0, 0.0, span * 2.0)), ctr, span * 1.48),
        ("BOTTOM", ctr + Vector((0.0, 0.0, -span * 2.0)), ctr, span * 1.48),
        ("SIDE", ctr + Vector((0.0, -span * 2.0, 0.0)), ctr, span * 1.18),
        ("FRONT", ctr + Vector((span * 2.0, 0.0, 0.0)), ctr, span * 1.20),
        ("REAR", ctr + Vector((-span * 2.0, 0.0, 0.0)), ctr, span * 1.20),
        ("HERO 3/4", ctr + Vector((span * 1.05, -span * 1.05, span * 0.72)), ctr, None),
    ]

    # 1. Clay full-ship orthos + 3/4
    bpy.context.view_layer.material_override = clay_mat
    clay_panels = []
    for label, pos, tgt, o_scale in ortho_views:
        cam = _make_cam(insp_group, f"Cam_Clay_{label}", pos, tgt, ortho_scale=o_scale, lens_mm=50.0)
        p = frames_dir / f"clay_{label.lower().replace(' ', '_').replace('/', '')}.png"
        _render_cam(scene, cam, p)
        clay_panels.append((label, str(p)))

    # 2. Clay 6-zone close-ups
    zone_cams = []
    zones_clay_panels = []
    for zname, _, pos, tgt, o_scale in zone_defs:
        cam = _make_cam(insp_group, f"Cam_Zone_{zname}", pos, tgt, ortho_scale=None, lens_mm=52.0)
        # Frame tightly using orthographic scale when distance is close, or perspective lens tuned by zone scale.
        cam.data.lens = max(32.0, min(85.0, 50.0 * (4.6 / max(o_scale, 1.0))))
        zone_cams.append((zname, cam))
        p = frames_dir / f"zone_clay_{zname}.png"
        _render_cam(scene, cam, p)
        zh = hull_zones[zname]
        zones_clay_panels.append((f"{zname.upper()} (spk={zh['spike_pct']}% >25={zh['sharp25_pct']}%)", str(p)))

    # 3. Textured 6-zone close-ups (same exact cameras!)
    bpy.context.view_layer.material_override = None
    _setup_lighting(scene, insp_group, span, clay_mode=False)
    zones_tex_panels = []
    for zname, cam in zone_cams:
        p = frames_dir / f"zone_tex_{zname}.png"
        _render_cam(scene, cam, p)
        zones_tex_panels.append((zname.upper(), str(p)))

    clay_sheet = _compose_sheet(clay_panels, out_dir / "clay_sheet.png", title=f"{key.upper()} - CLAY DIAGNOSTIC ORTHOS (MATTE + AO/POINTINESS)")
    zones_clay_sheet = _compose_sheet(zones_clay_panels, out_dir / "zones_clay_sheet.png", title=f"{key.upper()} - 6-ZONE CLOSE-UP CLAY")
    zones_tex_sheet = _compose_sheet(zones_tex_panels, out_dir / "zones_textured_sheet.png", title=f"{key.upper()} - 6-ZONE CLOSE-UP TEXTURED")

    audit_passed = (
        hull_totals["spike_pct"] <= args.max_spike_pct
        and hull_totals["non_manifold_edges"] == 0
        and lod0_totals["non_manifold_edges"] == 0
        and all(n["high_freq_pct"] <= 12.0 for n in normal_reports)
    )
    report = {
        "ship_key": key,
        "blend": str(args.blend.resolve()),
        "max_spike_pct_threshold": args.max_spike_pct,
        "hull_totals": hull_totals,
        "lod0_totals": lod0_totals,
        "hull_zones": hull_zones,
        "lod0_zones": lod0_zones,
        "normal_maps": normal_reports,
        "worst_zones": worst,
        "sheets": {
            "clay_sheet": clay_sheet,
            "zones_clay_sheet": zones_clay_sheet,
            "zones_textured_sheet": zones_tex_sheet,
        },
        "audit_passed": audit_passed,
    }
    report_path = out_dir / "artifact_audit.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"Artifact audit written to {report_path} "
        f"(hull_spike={hull_totals['spike_pct']}%, hull_sharp25={hull_totals['sharp25_pct']}%, "
        f"nm={lod0_totals['non_manifold_edges']}, passed={audit_passed})"
    )


if __name__ == "__main__":
    main()
