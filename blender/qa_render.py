"""Stage 4 automated QA renderer, real space/studio lookdev, hard GLB/UV/topology gates, & contact sheet."""

import argparse
import json
from math import radians
from pathlib import Path
import struct
import sys

import bpy
import bmesh
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fleet.catalog import DESIGNS

MANIFEST_PATHS = (
    ROOT / "images" / "alien_renders" / "manifest.json",
    ROOT / "images" / "terrans_renders" / "manifest.json",
)
VENV_PY = ROOT / "build" / "tools" / "trellis-silicon" / ".venv" / "bin" / "python"


def collection_stats(group):
    tris = 0
    verts = 0
    non_manifold = 0
    open_edges = 0
    degenerate = 0
    flat_faces = 0
    total_faces = 0
    xs, ys, zs = [], [], []
    for obj in group.all_objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        total_faces += len(mesh.polygons)
        flat_faces += sum(1 for p in mesh.polygons if not p.use_smooth)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.transform(obj.matrix_world)
        verts += len(bm.verts)
        for v in bm.verts:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)
        for e in bm.edges:
            if len(e.link_faces) == 1:
                open_edges += 1
            elif len(e.link_faces) > 2:
                non_manifold += 1
        for f in bm.faces:
            if f.calc_area() < 1e-7:
                degenerate += 1
        bm.free()
        mesh.calc_loop_triangles()
        tris += len(mesh.loop_triangles)
    size = [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)] if xs else [0, 0, 0]
    return {
        "triangles": tris,
        "vertices": verts,
        "size_m": size,
        "non_manifold_edges": non_manifold,
        "open_boundary_edges": open_edges,
        "degenerate_faces": degenerate,
        "flat_shaded_pct": round(100.0 * flat_faces / max(total_faces, 1), 2),
    }


def uv_stats_from_object(obj):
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
    seen = set()
    area = 0.0
    for tri in mesh.loop_triangles:
        pts = [(uv[li].uv.x, uv[li].uv.y) for li in tri.loops]
        sig = tuple(sorted((round(x, 4), round(y, 4)) for x, y in pts))
        if sig in seen:
            continue
        seen.add(sig)
        (x0, y0), (x1, y1), (x2, y2) = pts
        area += 0.5 * abs((x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0))
    return islands, single_tri, float(min(1.0, area))


def inspect_glb_materials(glb_path: Path):
    """Binary glTF 2.0 JSON chunk check for invalid texCoord < 0 and occlusionTexture."""
    if not glb_path or not glb_path.is_file():
        return {"exists": False, "texcoord_valid": False, "has_occlusion_texture": False, "material_count": 0}
    data = glb_path.read_bytes()
    if len(data) < 20:
        return {"exists": True, "texcoord_valid": False, "has_occlusion_texture": False, "material_count": 0}
    chunk_len = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + chunk_len].decode("utf-8"))
    mats = gltf.get("materials") or []
    tc_valid = True
    bad_tc = []
    has_occ = False
    for i, m in enumerate(mats):
        pbr = m.get("pbrMetallicRoughness") or {}
        for k, info in (
            ("baseColorTexture", pbr.get("baseColorTexture")),
            ("metallicRoughnessTexture", pbr.get("metallicRoughnessTexture")),
            ("normalTexture", m.get("normalTexture")),
            ("occlusionTexture", m.get("occlusionTexture")),
            ("emissiveTexture", m.get("emissiveTexture")),
        ):
            if info is None:
                continue
            if k == "occlusionTexture":
                has_occ = True
            tc = info.get("texCoord", 0)
            if tc is not None and tc < 0:
                tc_valid = False
                bad_tc.append(f"mat[{i}].{k}.texCoord={tc}")
    return {
        "exists": True,
        "material_count": len(mats),
        "texcoord_valid": tc_valid,
        "bad_texcoords": bad_tc,
        "has_occlusion_texture": has_occ,
    }


def _build_env_world(scene, stops, strength=0.85, name="QA_EnvWorld"):
    """Procedural reflection environment so metals reflect a horizon/overhead light band instead of flat grey."""
    world = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    tc = tree.nodes.new("ShaderNodeTexCoord")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    bg = tree.nodes.new("ShaderNodeBackground")
    out = tree.nodes.new("ShaderNodeOutputWorld")

    elems = ramp.color_ramp.elements
    elems[0].position = stops[0][0]
    elems[0].color = stops[0][1]
    elems[1].position = stops[-1][0]
    elems[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        el = ramp.color_ramp.elements.new(pos)
        el.color = col

    bg.inputs["Strength"].default_value = strength
    tree.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    tree.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    tree.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _clear_qa_lights(qa_group):
    for obj in list(qa_group.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)


def setup_studio_lookdev(scene, qa_group, span):
    _build_env_world(
        scene,
        [
            (0.0, (0.09, 0.11, 0.14, 1.0)),
            (0.45, (0.16, 0.19, 0.24, 1.0)),
            (0.55, (0.28, 0.31, 0.36, 1.0)),
            (0.82, (0.62, 0.65, 0.70, 1.0)),
            (1.0, (0.34, 0.38, 0.44, 1.0)),
        ],
        strength=0.85,
        name="QA_StudioWorld",
    )
    _clear_qa_lights(qa_group)

    def add_sun(name, dir_from, energy, color, angle_deg):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = radians(angle_deg)
        lo = bpy.data.objects.new(name, ld)
        qa_group.objects.link(lo)
        lo.location = Vector(dir_from) * span * 2.0
        lo.rotation_euler = (-Vector(dir_from)).to_track_quat("-Z", "Y").to_euler()

    def add_area(name, pos, energy, color, size_mult):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "DISK"
        ld.size = span * size_mult
        ld.energy = energy * span * span
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        qa_group.objects.link(lo)
        lo.location = Vector(pos) * span
        lo.rotation_euler = (-lo.location).to_track_quat("-Z", "Y").to_euler()

    add_sun("Studio_KeySun", (0.7, -0.9, 1.1), 2.8, (1.0, 0.97, 0.93), 6.0)
    add_area("Studio_Fill", (-1.1, 1.0, 0.7), 16.0, (0.85, 0.92, 1.0), 0.75)
    add_area("Studio_Under", (0.1, -0.3, -1.6), 14.0, (0.88, 0.93, 1.0), 0.95)
    add_area("Studio_RearRim", (-1.6, -0.2, 0.25), 14.0, (1.0, 0.95, 0.88), 0.45)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"


def setup_space_lookdev(scene, qa_group, span):
    """True aerospace deep-space lighting: tight directional sunlight + subtle cool rim + reflection env."""
    _build_env_world(
        scene,
        [
            (0.0, (0.008, 0.012, 0.025, 1.0)),
            (0.42, (0.012, 0.020, 0.042, 1.0)),
            (0.52, (0.055, 0.085, 0.135, 1.0)),
            (0.68, (0.015, 0.022, 0.045, 1.0)),
            (1.0, (0.006, 0.009, 0.018, 1.0)),
        ],
        strength=0.32,
        name="QA_SpaceWorld",
    )
    _clear_qa_lights(qa_group)

    # Tight angular Sun key light (real distant star = crisp hard-surface shadow edges).
    sun_d = bpy.data.lights.new("Space_KeySun", "SUN")
    sun_d.energy = 6.2
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = radians(1.8)
    sun_o = bpy.data.objects.new("Space_KeySun", sun_d)
    qa_group.objects.link(sun_o)
    sun_o.location = Vector((1.2, -1.1, 1.35)) * span * 2.0
    sun_o.rotation_euler = (-sun_o.location).to_track_quat("-Z", "Y").to_euler()

    # Crisp cool rim Sun light to trace wings/mandibles against deep space.
    rim_d = bpy.data.lights.new("Space_RimSun", "SUN")
    rim_d.energy = 2.0
    rim_d.color = (0.42, 0.78, 1.0)
    rim_d.angle = radians(4.5)
    rim_o = bpy.data.objects.new("Space_RimSun", rim_d)
    qa_group.objects.link(rim_o)
    rim_o.location = Vector((-1.4, 1.2, 0.65)) * span * 2.0
    rim_o.rotation_euler = (-rim_o.location).to_track_quat("-Z", "Y").to_euler()

    # Subtle small bounce/earthshine fill so shadowed bellies still show surface shape without looking like a tent.
    fill_d = bpy.data.lights.new("Space_Earthshine", "AREA")
    fill_d.shape = "DISK"
    fill_d.size = span * 0.22
    fill_d.energy = 6.0 * span * span
    fill_d.color = (0.48, 0.66, 0.96)
    fill_o = bpy.data.objects.new("Space_Earthshine", fill_d)
    qa_group.objects.link(fill_o)
    fill_o.location = Vector((0.35, -0.5, -1.65)) * span
    fill_o.rotation_euler = (-fill_o.location).to_track_quat("-Z", "Y").to_euler()

    scene.cycles.samples = 64
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080


def build_contact_sheet(ship_key, out_dir: Path):
    """Build 2x3 visual comparison board: Concept | Stage 1 | Hero Space / Top | Bottom | Rear."""
    if not VENV_PY.is_file():
        return None
    concept = Path("")
    for mp in MANIFEST_PATHS:
        if not mp.is_file():
            continue
        manifest = json.loads(mp.read_text(encoding="utf-8"))
        if ship_key in manifest.get("ships", {}):
            info = manifest["ships"][ship_key]
            src_dir = ROOT / manifest.get("source_dir", mp.parent.relative_to(ROOT))
            concept = src_dir / info.get("image", "")
            break
    ai_dir = ROOT / "build" / "ai_ships" / ship_key
    stage1 = ai_dir / "stage1_turnaround.png"
    if not stage1.is_file():
        stage1 = ai_dir / "stage1_clean.png"
    panels = [
        ("CONCEPT", str(concept)),
        ("STAGE 1", str(stage1)),
        ("HERO SPACE", str(out_dir / "hero_space.png")),
        ("TOP", str(out_dir / "top.png")),
        ("BOTTOM", str(out_dir / "bottom.png")),
        ("REAR", str(out_dir / "rear.png")),
    ]
    dest = out_dir / "contact_sheet.png"
    script = r"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

panels = json.loads(sys.argv[1])
dest = Path(sys.argv[2])
tw, th = 640, 400
pad = 12
label_h = 26
cw = 3 * tw + 4 * pad
ch = 2 * (th + label_h) + 3 * pad
canvas = Image.new("RGB", (cw, ch), (18, 22, 28))
draw = ImageDraw.Draw(canvas)
font = ImageFont.load_default()
for idx, (label, path_str) in enumerate(panels):
    r, c = divmod(idx, 3)
    x0 = pad + c * (tw + pad)
    y0 = pad + r * (th + label_h + pad)
    draw.text((x0 + 4, y0 + 5), label, fill=(215, 225, 238), font=font)
    p = Path(path_str)
    box_y = y0 + label_h
    draw.rectangle([x0, box_y, x0 + tw, box_y + th], fill=(10, 12, 16), outline=(52, 62, 76))
    if p.is_file():
        im = Image.open(p).convert("RGB")
        im.thumbnail((tw - 4, th - 4), Image.Resampling.LANCZOS)
        ox = x0 + (tw - im.width) // 2
        oy = box_y + (th - im.height) // 2
        canvas.paste(im, (ox, oy))
canvas.save(dest, format="PNG")
print(dest)
"""
    import subprocess
    res = subprocess.run([str(VENV_PY), "-c", script, json.dumps(panels), str(dest)], capture_output=True, text=True)
    if res.returncode == 0:
        return str(dest)
    print(f"Warning: contact sheet generation failed: {res.stderr.strip()}")
    return None


def main():
    if not bpy.app.background:
        raise RuntimeError("Run qa_render.py in Blender background mode.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--published", type=Path, default=None)
    parser.add_argument("--allow-fail", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    key = scene.get("ship_key")
    if key not in DESIGNS:
        raise ValueError(f"Invalid ship_key in {args.blend}: {key}")
    design = DESIGNS[key]

    groups = scene.collection.children
    groups["LOD0"].hide_render = groups["LOD0"].hide_viewport = False
    groups["LOD1"].hide_render = groups["LOD1"].hide_viewport = True
    groups["Sockets"].hide_render = groups["Sockets"].hide_viewport = True
    groups["Collision"].hide_render = groups["Collision"].hide_viewport = True
    if "Studio" in groups:
        groups["Studio"].hide_render = True

    lod0 = collection_stats(groups["LOD0"])
    lod1 = collection_stats(groups["LOD1"])
    span = max(lod0["size_m"]) or design.length_m
    len_err = abs(lod0["size_m"][0] - design.length_m) / max(design.length_m, 1e-4)

    hull_objs = [o for o in groups["LOD0"].all_objects if o.type == "MESH"]
    primary_hull = next((o for o in hull_objs if o.name.startswith("L0_Hull_")), hull_objs[0] if hull_objs else None)
    uv_islands, uv_1tri, uv_cov = uv_stats_from_object(primary_hull) if primary_hull else (0, 0, 0.0)

    # Detect actual max texture resolution used by active hull materials.
    tex_res = 0
    for mat in bpy.data.materials:
        if mat.users > 0 and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    tex_res = max(tex_res, int(node.image.size[0]), int(node.image.size[1]))

    used_image_names = set()
    for mat in bpy.data.materials:
        if mat.users > 0 and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    used_image_names.add(node.image.name)
    packed_imgs = [img.name for img in bpy.data.images if img.packed_file is not None]
    orphaned_imgs = sorted(n for n in packed_imgs if n not in used_image_names)

    eff_tex_px = round((uv_cov ** 0.5) * tex_res, 1) if tex_res else 0.0
    texel_density = round(eff_tex_px / max(span, 1e-4), 1)
    bake_miss_pct = float(scene.get("bake_miss_pct", 0.0))

    pub_dir = args.published.resolve() if args.published else (ROOT / "build" / "published" / key)
    glb_path = pub_dir / f"SM_{design.faction}_{key.title()}.glb"
    glb_info = inspect_glb_materials(glb_path)

    qa_group = bpy.data.collections.new("QA_Temp")
    scene.collection.children.link(qa_group)
    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = span * 1.28
    cam_data.clip_start = 0.01
    cam_data.clip_end = span * 25.0
    cam = bpy.data.objects.new("QA_Cam", cam_data)
    qa_group.objects.link(cam)
    scene.camera = cam

    setup_studio_lookdev(scene, qa_group, span)
    views = {
        "top":     ((0.0, 0.0, 2.6), (0.0, 0.0, 0.0)),
        "bottom":  ((0.0, 0.0, -2.6), (0.0, 0.0, 0.0)),
        "side":    ((0.0, -2.6, 0.0), (0.0, 0.0, 0.0)),
        "front":   ((2.6, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "rear":    ((-2.6, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "hero_3q": ((1.3, -1.7, 1.35), (0.0, 0.0, 0.0)),
    }
    rendered = []
    for name, (pos, target) in views.items():
        cam.location = Vector(pos) * span
        cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        path = out_dir / f"{name}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        rendered.append(str(path))

    # 7th beauty shot: 1920x1080 deep-space directional sunlight hero render.
    setup_space_lookdev(scene, qa_group, span)
    cam.data.type = "PERSP"
    cam.data.lens = 50.0
    cam.location = Vector((1.42, -1.62, 0.98)) * span
    cam.rotation_euler = (Vector((0.0, 0.0, 0.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    space_path = out_dir / "hero_space.png"
    scene.render.filepath = str(space_path)
    bpy.ops.render.render(write_still=True)
    rendered.append(str(space_path))

    contact_sheet = build_contact_sheet(key, out_dir)
    if contact_sheet:
        rendered.append(contact_sheet)

    # Run Stage 1 border validation inside QA so uncleaned space renders can never pass silently.
    stage1_dir = ROOT / "build" / "ai_ships" / key / "stage1_views"
    stage1_files = sorted(stage1_dir.glob("*.png")) if stage1_dir.is_dir() else []
    if not stage1_files:
        clean_fallback = ROOT / "build" / "ai_ships" / key / "stage1_clean.png"
        if clean_fallback.is_file():
            stage1_files = [clean_fallback]
    stage1_checks = []
    # A hull designed without a concept painting has no Stage 1 views to clean.
    manifest = ROOT / "images" / "terrans_renders" / "manifest.json"
    painted = manifest.is_file() and key in json.loads(manifest.read_text(encoding="utf-8"))["ships"]
    authored = (ROOT / "blender" / f"{key}_design.py").is_file()
    stage1_passed = authored and not painted and not stage1_files
    if stage1_files and VENV_PY.is_file():
        import subprocess
        s1_out = subprocess.run(
            [
                str(VENV_PY), "-c",
                "import json, sys; sys.path.insert(0, sys.argv[1]); "
                "from pathlib import Path; from prep_stage1_views import validate_stage1_border; "
                "print(json.dumps([validate_stage1_border(Path(p)) for p in sys.argv[2:]]))",
                str(ROOT / "tools"),
                *[str(p) for p in stage1_files],
            ],
            capture_output=True, text=True,
        )
        if s1_out.returncode == 0 and s1_out.stdout.strip():
            stage1_checks = json.loads(s1_out.stdout.strip())
            stage1_passed = all(c.get("ok") for c in stage1_checks)

    # Measure active BaseColor texture brightness (catches silent all-black bake regressions).
    albedo_mean = 0.0
    for mat in bpy.data.materials:
        if mat.users > 0 and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None and "BaseColor" in node.image.name:
                    img = node.image
                    if img.size[0] > 0 and img.size[1] > 0:
                        arr = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
                        img.pixels.foreach_get(arr)
                        albedo_mean = float(arr.reshape((-1, 4))[:, :3].mean())
                    break

    # Execute blender/verify.py directly inside Stage 4 so verify_glb_passed is never skipped or None.
    import subprocess
    ver_res = subprocess.run(
        [sys.executable, str(ROOT / "blender" / "verify.py"), "--root", str(pub_dir.parent), "--ship", key],
        capture_output=True, text=True,
    )
    verify_glb_passed = (ver_res.returncode == 0)

    has_orm = any("_ORM" in n for n in packed_imgs)
    lod_ratio = round(lod1["triangles"] / max(lod0["triangles"], 1), 3)
    failures = []
    warnings = []
    if len_err >= 0.02:
        failures.append(f"length_error_pct={len_err*100:.2f}% >= 2.0%")
    if lod0["triangles"] <= 1000 or lod1["triangles"] <= 200:
        failures.append("triangle count below minimum floor")
    if lod_ratio > 0.45:
        failures.append(f"lod_ratio={lod_ratio:.3f} > 0.45")
    if lod0["degenerate_faces"] != 0:
        failures.append(f"degenerate_faces={lod0['degenerate_faces']}")
    if lod0["non_manifold_edges"] != 0:
        failures.append(f"non_manifold_edges={lod0['non_manifold_edges']}")
    if lod0["open_boundary_edges"] > 50:
        failures.append(f"open_boundary_edges={lod0['open_boundary_edges']} > 50")
    if uv_cov < 0.55:
        failures.append(f"uv_coverage={uv_cov*100:.1f}% < 55.0%")
    # Authored hulls give every modelled plate its own exact chart. The limit targets shattered AI unwraps.
    if uv_islands > 500 and not scene.get("authored_hull"):
        failures.append(f"uv_islands={uv_islands} > 500")
    if bake_miss_pct > 1.0:
        failures.append(f"bake_miss_pct={bake_miss_pct:.2f}% > 1.0%")
    if albedo_mean <= 0.02:
        failures.append(f"albedo_mean={albedo_mean:.4f} <= 0.02 (black/missing BaseColor texture)")
    if not glb_info["texcoord_valid"]:
        failures.append(f"invalid glTF texCoord: {glb_info.get('bad_texcoords')}")
    if has_orm and not glb_info["has_occlusion_texture"]:
        failures.append("missing glTF occlusionTexture despite ORM image")
    if not verify_glb_passed:
        tail = (ver_res.stderr or ver_res.stdout or "").strip().splitlines()
        failures.append(f"verify.py failed: {tail[-1] if tail else 'nonzero exit'}")
    if not stage1_passed:
        bad_s1 = [Path(c["path"]).name for c in stage1_checks if not c.get("ok")]
        failures.append(f"stage1_border_failed: {bad_s1 or 'missing Stage 1 images'}")
    if orphaned_imgs:
        failures.append(f"orphaned packed images: {orphaned_imgs}")
    if len(groups["Sockets"].all_objects) == 0 or len(groups["Collision"].all_objects) == 0:
        failures.append("missing sockets or collision hulls")

    report = {
        "ship_key": key,
        "source_glb": str(scene.get("source_glb", "")),
        "used_native_fast_path": bool(scene.get("used_native_fast_path", False)),
        "target_length_m": design.length_m,
        "length_error_pct": round(len_err * 100.0, 3),
        "lod0": lod0,
        "lod1": lod1,
        "lod_ratio": lod_ratio,
        "uv": {
            "coverage": round(uv_cov, 4),
            "islands": uv_islands,
            "single_tri_islands": uv_1tri,
            "texture_res": tex_res,
            "effective_tex_px": eff_tex_px,
            "texel_density_px_per_m": texel_density,
            "bake_miss_pct": round(bake_miss_pct, 3),
            "albedo_mean_rgb": round(albedo_mean, 4),
        },
        "stage1_border_passed": stage1_passed,
        "stage1_border_checks": stage1_checks,
        "glb_checks": glb_info,
        "verify_glb_passed": verify_glb_passed,
        "sockets": len(groups["Sockets"].all_objects),
        "collision_hulls": len(groups["Collision"].all_objects),
        "materials": [m.name for m in bpy.data.materials if m.users > 0],
        "packed_textures": packed_imgs,
        "orphaned_packed_images": orphaned_imgs,
        "renders": rendered,
        "contact_sheet": contact_sheet,
        "published_dir": str(pub_dir),
        "failures": failures,
        "warnings": warnings,
        "checks_passed": len(failures) == 0,
    }
    report_path = out_dir / "qa_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"QA report written to {report_path} (checks_passed={report['checks_passed']})")
    if warnings:
        print("QA WARNINGS:", "; ".join(warnings))
    if failures:
        print("QA FAILURES:", "; ".join(failures))
        if not args.allow_fail:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
