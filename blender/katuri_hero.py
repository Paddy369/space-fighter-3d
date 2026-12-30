"""Shared Blender 5.2 hard-surface hero refinement module for the Katuri fleet (non-Vesper ships).

Reuses the proven satin-aerospace PBR enhancer and clean manifold/UV/normal helpers from
vesper_hero.py so every ship gets crisp machined engines, transparent glass canopies over
glowing 3D interiors, sharp weapons/emitters, antennae, and navigation beacons.
"""

from math import cos, pi, radians, sin, sqrt
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from vesper_hero import (
    _add_box,
    _add_cyl_x,
    _emit_obj,
    _make_mat,
    _revolve_x,
    _tube_along_points,
    enhance_vesper_hull_maps,
)


def _hull_top_z(hull_obj, x, y, fallback=0.55):
    """Raycast downward from well above the hull bounding box so capitals never start inside the mesh."""
    top_z = max((hull_obj.matrix_world @ Vector(c)).z for c in hull_obj.bound_box) + 10.0
    hit, loc, _, _ = hull_obj.ray_cast((x, y, top_z), (0.0, 0.0, -1.0))
    return loc.z if hit else fallback


# ---------------------------------------------------------------------------
# Shared Materials & Satin Aerospace PBR Enhancer
# ---------------------------------------------------------------------------

def katuri_materials():
    return {
        "steel_blue": _make_mat("M_Katuri_SteelBlue", (0.10, 0.28, 0.42, 1.0), metallic=0.72, roughness=0.34, coat=0.14),
        "bronze_gold": _make_mat("M_Katuri_BronzeGold", (0.58, 0.38, 0.14, 1.0), metallic=0.82, roughness=0.32, coat=0.12),
        "armor_crimson": _make_mat("M_Katuri_ArmorCrimson", (0.44, 0.10, 0.15, 1.0), metallic=0.40, roughness=0.36, coat=0.08),
        "armor_green": _make_mat("M_Katuri_ArmorGreen", (0.14, 0.40, 0.24, 1.0), metallic=0.42, roughness=0.36),
        "armor_purple": _make_mat("M_Katuri_ArmorPurple", (0.38, 0.16, 0.48, 1.0), metallic=0.52, roughness=0.32),
        "gunmetal": _make_mat("M_Katuri_Gunmetal", (0.09, 0.10, 0.13, 1.0), metallic=0.90, roughness=0.34),
        "chrome": _make_mat("M_Katuri_Chrome", (0.62, 0.66, 0.72, 1.0), metallic=0.96, roughness=0.20),
        "glass_cyan": _make_mat(
            "M_Katuri_GlassCyan", (0.04, 0.24, 0.34, 1.0),
            metallic=0.05, roughness=0.06, emission_rgba=(0.08, 0.52, 0.75, 1.0),
            emission_strength=0.22, alpha=0.42, coat=1.0,
        ),
        "glass_magenta": _make_mat(
            "M_Katuri_GlassMagenta", (0.34, 0.06, 0.22, 1.0),
            metallic=0.05, roughness=0.06, emission_rgba=(0.82, 0.14, 0.48, 1.0),
            emission_strength=0.25, alpha=0.44, coat=1.0,
        ),
        "glass_dark": _make_mat(
            "M_Katuri_GlassDark", (0.06, 0.09, 0.12, 1.0),
            metallic=0.10, roughness=0.06, emission_rgba=(0.85, 0.58, 0.22, 1.0),
            emission_strength=0.18, alpha=0.46, coat=1.0,
        ),
        "glow_cyan": _make_mat("M_Katuri_GlowCyan", (0.14, 0.82, 1.0, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.2),
        "glow_amber": _make_mat("M_Katuri_GlowAmber", (1.0, 0.62, 0.14, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.2),
        "glow_green": _make_mat("M_Katuri_GlowGreen", (0.14, 1.0, 0.38, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.5),
        "glow_red": _make_mat("M_Katuri_GlowRed", (1.0, 0.16, 0.14, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.5),
        "glow_rose": _make_mat("M_Katuri_GlowRose", (1.0, 0.30, 0.62, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.0),
        "glow_blue": _make_mat("M_Katuri_GlowBlue", (0.20, 0.48, 1.0, 1.0), metallic=0.1, roughness=0.2, emission_strength=4.0),
    }


def enhance_katuri_hull_maps(alb, orm, nrm, ao):
    """Apply the proven satin-aerospace color grade and seam-only normal sharpening."""
    return enhance_vesper_hull_maps(alb, orm, nrm, ao)


# ---------------------------------------------------------------------------
# Hull Fairing & Fragment Cleanup
# ---------------------------------------------------------------------------

def _drop_small_islands(bm, min_verts=500):
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    bm.verts.index_update()
    seen = set()
    drop = []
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
        if len(comp) < min_verts:
            drop.extend(comp)
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="VERTS")


def _apply_corrective_smooth(obj, factor=0.45, iterations=5):
    sm = obj.modifiers.new(name="HullFairing", type="CORRECTIVE_SMOOTH")
    sm.factor = factor
    sm.iterations = iterations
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


def _recess_ellipse_well(bm, cx, cy, rx, ry, z_thresh, z_target):
    for v in bm.verts:
        ex = (v.co.x - cx) / max(rx, 1e-4)
        ey = (v.co.y - cy) / max(ry, 1e-4)
        r2 = ex * ex + ey * ey
        if r2 < 1.0 and v.co.z > z_thresh:
            blend = max(0.0, min(1.0, (1.0 - r2) * 3.0))
            v.co.z = v.co.z * (1.0 - blend) + z_target * blend


# ---------------------------------------------------------------------------
# Reusable Hard-Surface Builders
# ---------------------------------------------------------------------------

def _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, x_back, y, z, radius, length, segs=24):
    """Add a beveled engine cowling, recessed dark liner, and glowing plasma core facing -X."""
    x_front = x_back + length
    prof = [
        (x_front, radius * 0.72),
        (x_front, radius * 1.02),
        (x_front - length * 0.18, radius * 1.04),
        (x_back + length * 0.14, radius * 0.90),
        (x_back, radius * 0.78),
        (x_back + length * 0.04, radius * 0.64),
        (x_back + length * 0.35, radius * 0.62),
        (x_front, radius * 0.65),
    ]
    _revolve_x(bm_body, prof, segments=segs, mat=Matrix.Translation((0.0, y, z)), close_ends=True)
    _add_cyl_x(bm_gun, (x_back + length * 0.28, y, z), radius * 0.60, radius * 0.64, length * 0.42, segments=max(16, segs - 4))
    _add_cyl_x(bm_glow, (x_back + length * 0.08, y, z), radius * 0.54, radius * 0.50, max(0.06, length * 0.08), segments=max(16, segs - 4))
    _add_cyl_x(bm_l1, (x_back + length * 0.5, y, z), radius * 0.78, radius * 1.0, length, segments=12)


def _add_canopy_dome(lod0_group, lod1_group, name, cx, cy, cz_base, rx, ry, rz, glass_mat, hud_mat, frame_mat, rib_fracs=(-0.35, 0.35)):
    """Build a dark tub, glowing HUD slab, glossy transparent dome, and beveled pane cage."""
    gun_mat = katuri_materials()["gunmetal"]
    bm_tub = bmesh.new()
    _add_box(bm_tub, (cx, cy, cz_base - rz * 0.18), (rx * 1.75, ry * 1.65, rz * 0.26), bevel_amt=min(rx, ry) * 0.06)
    _add_box(bm_tub, (cx - rx * 0.35, cy, cz_base + rz * 0.18), (rx * 0.24, ry * 0.62, rz * 0.58), rot_xyz=(0.0, radians(-14.0), 0.0))
    _emit_obj(lod0_group, f"L0_{name}_Tub", bm_tub, gun_mat, smooth=True, split_angle_deg=50.0)

    bm_hud = bmesh.new()
    _add_box(bm_hud, (cx + rx * 0.36, cy, cz_base + rz * 0.30), (rx * 0.05, ry * 0.66, rz * 0.34), rot_xyz=(0.0, radians(-22.0), 0.0))
    for sy in (-1.0, 1.0):
        _add_box(bm_hud, (cx + rx * 0.05, cy + sy * ry * 0.52, cz_base + rz * 0.18), (rx * 0.65, ry * 0.10, rz * 0.06))
    _emit_obj(lod0_group, f"L0_{name}_HUD", bm_hud, hud_mat, smooth=False)

    bm_glass = bmesh.new()
    u_segs, v_segs = 28, 10
    rings = []
    for iv in range(v_segs):
        phi = (pi * 0.49) * (iv / float(v_segs))
        ring = []
        for iu in range(u_segs):
            theta = 2.0 * pi * iu / u_segs
            ring.append(bm_glass.verts.new((
                cx + rx * cos(phi) * cos(theta),
                cy + ry * cos(phi) * sin(theta),
                cz_base + rz * sin(phi),
            )))
        rings.append(ring)
    apex = bm_glass.verts.new((cx, cy, cz_base + rz))
    for iv in range(v_segs - 1):
        r0, r1 = rings[iv], rings[iv + 1]
        for iu in range(u_segs):
            jn = (iu + 1) % u_segs
            bm_glass.faces.new((r0[iu], r0[jn], r1[jn], r1[iu]))
    for iu in range(u_segs):
        jn = (iu + 1) % u_segs
        bm_glass.faces.new((rings[-1][iu], rings[-1][jn], apex))
    bm_glass.faces.new(tuple(reversed(rings[0])))
    _emit_obj(lod0_group, f"L0_{name}_Glass", bm_glass, glass_mat, smooth=True, split_angle_deg=70.0)

    pad = max(0.018, rx * 0.025)
    thick = max(0.028, min(rx, ry) * 0.048)
    bm_cage = bmesh.new()
    sill = [
        Vector((cx + (rx + pad) * cos(2 * pi * i / 28), cy + (ry + pad) * sin(2 * pi * i / 28), cz_base + thick * 0.5))
        for i in range(29)
    ]
    _tube_along_points(bm_cage, sill, thick * 1.35, segments=8, cap=False)
    spine = [
        Vector((cx + (rx + pad) * cos(a), cy, cz_base + (rz + pad) * sin(a)))
        for a in [pi * (i / 18.0) for i in range(19)]
    ]
    _tube_along_points(bm_cage, spine, thick, segments=8, cap=True)
    for xf in rib_fracs:
        ax = cx + xf * rx
        syz = sqrt(max(0.05, 1.0 - xf * xf))
        arch = [
            Vector((ax, cy + (ry + pad) * syz * cos(a), cz_base + (rz + pad) * syz * sin(a)))
            for a in [pi * (i / 16.0) for i in range(17)]
        ]
        _tube_along_points(bm_cage, arch, thick * 0.95, segments=8, cap=True)
    _emit_obj(lod0_group, f"L0_{name}_Frame", bm_cage, frame_mat, smooth=True, split_angle_deg=55.0)

    bm_l1 = bmesh.new()
    _add_box(bm_l1, (cx, cy, cz_base + rz * 0.42), (rx * 1.85, ry * 1.80, rz * 0.92), bevel_amt=min(rx, ry) * 0.25)
    _emit_obj(lod1_group, f"L1_{name}", bm_l1, frame_mat, smooth=True, split_angle_deg=55.0)


def _add_deck_turret(bm_body, bm_gun, bm_glow, pos, scale):
    """Build a crisp modular twin-barrel deck turret pointing +X."""
    p = Vector(pos)
    _add_box(bm_body, p + Vector((0, 0, scale * 0.20)), (scale * 0.85, scale * 0.78, scale * 0.40), bevel_amt=scale * 0.08)
    _add_box(bm_gun, p + Vector((scale * 0.15, 0, scale * 0.44)), (scale * 0.56, scale * 0.52, scale * 0.26), bevel_amt=scale * 0.05)
    for dy in (-0.15, 0.15):
        _add_cyl_x(bm_gun, p + Vector((scale * 0.90, side := dy * scale, scale * 0.44)), scale * 0.068, scale * 0.050, scale * 1.15, segments=10)
        _add_cyl_x(bm_glow, p + Vector((scale * 1.50, side, scale * 0.44)), scale * 0.055, scale * 0.048, scale * 0.12, segments=10)


def _add_nav_box(bm, pos, size, rot=(0, 0, 0)):
    _add_box(bm, pos, size, rot_xyz=rot)


# ---------------------------------------------------------------------------
# Per-Ship Trim & Hero Assembly Dispatch
# ---------------------------------------------------------------------------

def trim_and_fair_ship(key, obj):
    """Per-ship surgical trimming (where blobby mechanicals are replaced) + gentle hull fairing."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)

    # Specific hull trim hooks populated per ship after inspecting each Stage 2 render.
    if key == "nymph":
        _recess_ellipse_well(bm, cx=3.15, cy=0.0, rx=1.10, ry=0.95, z_thresh=0.82, z_target=0.52)
    _drop_small_islands(bm, min_verts=500)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    _apply_corrective_smooth(obj, factor=0.45, iterations=5)
    print(f"Katuri hull [{key}] trimmed & faired: {len(obj.data.polygons):,} polys")


def build_ship_hero_parts(key, lod0_group, lod1_group, lod0_hull):
    """Build precision Blender hard-surface sub-assemblies matched to each ship's concept render.

    Returns (weapon_overrides, engine_overrides) dicts for exact socket placement.
    """
    mats = katuri_materials()
    weapon_overrides = {}
    engine_overrides = {}

    builder = SHIP_BUILDERS.get(key)
    if builder is not None:
        weapon_overrides, engine_overrides = builder(lod0_group, lod1_group, lod0_hull, mats)
    return weapon_overrides, engine_overrides


# ---------------------------------------------------------------------------
# Wave 1 Hero Builders: mite, nymph, wasp, scarab
# ---------------------------------------------------------------------------

def _build_mite_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Triple blue rear engine nozzles + cyan plasma cores (center large, flanking twins)
    _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -5.92, 0.0, -0.26, 0.68, 1.15, segs=24)
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -5.82, side * 1.34, -0.36, 0.44, 1.05, segs=20)
    _emit_obj(lod0_group, "L0_Mite_EnginesBody", bm_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Mite_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Mite_EnginesGlow", bm_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod1_group, "L1_Mite_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # Front twin recessed cannon muzzles + subtle cyan bore glow
    bm_fg, bm_fc = bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        _add_cyl_x(bm_fg, (5.82, side * 0.88, 0.02), 0.24, 0.21, 0.56, segments=16)
        _add_cyl_x(bm_fc, (6.08, side * 0.88, 0.02), 0.14, 0.12, 0.08, segments=16)
    _emit_obj(lod0_group, "L0_Mite_Cannons", bm_fg, mats["gunmetal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Mite_Muzzles", bm_fc, mats["glow_cyan"], smooth=False)

    # Wingtip red/green nav beacons + amber dorsal studs
    bm_grn, bm_red, bm_amb = bmesh.new(), bmesh.new(), bmesh.new()
    _add_nav_box(bm_grn, (-0.35, 6.72, 0.04), (0.55, 0.14, 0.12))
    _add_nav_box(bm_red, (-0.35, -6.72, 0.04), (0.55, 0.14, 0.12))
    for x, y in ((3.75, 1.85), (3.75, -1.85), (-2.15, 2.25), (-2.15, -2.25)):
        z = _hull_top_z(lod0_hull, x, y, fallback=0.85)
        _add_nav_box(bm_amb, (x, y, z + 0.04), (0.34, 0.24, 0.10))
    _emit_obj(lod0_group, "L0_Mite_NavGreen", bm_grn, mats["glow_green"], smooth=False)
    _emit_obj(lod0_group, "L0_Mite_NavRed", bm_red, mats["glow_red"], smooth=False)
    _emit_obj(lod0_group, "L0_Mite_AmberStuds", bm_amb, mats["glow_amber"], smooth=False)
    return {}, {"Engine_Center": Vector((-6.05, 0.0, -0.22))}


def _build_nymph_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Twin golden-bronze rear thrusters + warm amber cores
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -6.44, side * 0.72, -0.22, 0.52, 1.15, segs=22)
    _emit_obj(lod0_group, "L0_Nymph_EnginesBody", bm_body, mats["bronze_gold"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Nymph_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Nymph_EnginesGlow", bm_glow, mats["glow_amber"], smooth=False)
    _emit_obj(lod1_group, "L1_Nymph_Engines", bm_l1, mats["bronze_gold"], smooth=True, split_angle_deg=55.0)

    # Real glossy magenta-pink glass dome + glowing rose HUD + green frame cage
    _add_canopy_dome(
        lod0_group, lod1_group, "NymphCanopy",
        cx=3.15, cy=0.0, cz_base=0.68, rx=1.24, ry=1.06, rz=0.72,
        glass_mat=mats["glass_magenta"], hud_mat=mats["glow_rose"], frame_mat=mats["armor_green"],
        rib_fracs=(-0.32, 0.36),
    )

    # Crisp twin rear sensor antennae (removed in Stage 1 so they model cleanly here!) + green tips
    bm_ant, bm_tip = bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        _add_cyl_x(bm_ant, (-5.75, side * 2.52, -0.02), 0.045, 0.085, 2.25, segments=10)
        # Small vertical/horizontal sensor cross-bars near the tip
        _add_box(bm_ant, (-6.42, side * 2.52, -0.02), (0.06, 0.72, 0.045))
        _add_box(bm_ant, (-6.42, side * 2.52, -0.02), (0.06, 0.045, 0.56))
        _add_box(bm_tip, (-6.90, side * 2.52, -0.02), (0.14, 0.14, 0.14))
    _emit_obj(lod0_group, "L0_Nymph_Antennae", bm_ant, mats["gunmetal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Nymph_AntennaTips", bm_tip, mats["glow_green"], smooth=False)
    return {}, {"Engine_Center": Vector((-6.56, 0.0, -0.22))}


def _build_wasp_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Twin golden-bronze rear thrusters + warm amber cores
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -7.44, side * 0.72, -0.05, 0.54, 1.20, segs=22)
    _emit_obj(lod0_group, "L0_Wasp_EnginesBody", bm_body, mats["bronze_gold"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Wasp_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Wasp_EnginesGlow", bm_glow, mats["glow_amber"], smooth=False)
    _emit_obj(lod1_group, "L1_Wasp_Engines", bm_l1, mats["bronze_gold"], smooth=True, split_angle_deg=55.0)

    # 6 glowing green sensor pips along both amber forward rammer blades + wingtip blue emitters
    bm_grn, bm_blu = bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        for bx, by in ((3.75, 2.75), (5.05, 3.22), (6.15, 3.60)):
            bz = _hull_top_z(lod0_hull, bx, side * by, fallback=0.55)
            _add_nav_box(bm_grn, (bx, side * by, bz + 0.025), (0.18, 0.14, 0.08))
        _add_nav_box(bm_blu, (-0.42, side * 6.54, 0.08), (0.18, 0.10, 0.12))
    _emit_obj(lod0_group, "L0_Wasp_BladeNodes", bm_grn, mats["glow_green"], smooth=False)
    _emit_obj(lod0_group, "L0_Wasp_WingEmitters", bm_blu, mats["glow_blue"], smooth=False)
    return {}, {"Engine_Center": Vector((-7.56, 0.0, -0.05))}


def _build_scarab_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Twin machined steel-blue rear engine nacelles + cyan plasma cores
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -8.45, side * 3.05, -0.26, 0.96, 1.95, segs=26)
    _emit_obj(lod0_group, "L0_Scarab_EnginesBody", bm_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Scarab_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Scarab_EnginesGlow", bm_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod1_group, "L1_Scarab_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # Twin forward mandible gunmetal cannon muzzles + subtle cyan muzzle rings
    bm_fg, bm_fc, bm_amb = bmesh.new(), bmesh.new(), bmesh.new()
    wpos = {}
    for side in (1.0, -1.0):
        _add_cyl_x(bm_fg, (7.75, side * 4.35, -0.05), 0.72, 0.66, 1.35, segments=22)
        _add_cyl_x(bm_fg, (8.32, side * 4.35, -0.05), 0.42, 0.36, 0.45, segments=18)
        _add_cyl_x(bm_fc, (8.50, side * 4.35, -0.05), 0.30, 0.28, 0.12, segments=18)
        for sx, sy in ((2.65, 5.45), (3.85, 5.85), (5.05, 5.75)):
            sz = _hull_top_z(lod0_hull, sx, side * sy, fallback=1.10)
            _add_nav_box(bm_amb, (sx, side * sy, sz + 0.01), (0.26, 0.24, 0.09))
        wpos["Weapon_Port" if side > 0 else "Weapon_Starboard"] = Vector((8.56, side * 4.35, -0.05))
    _emit_obj(lod0_group, "L0_Scarab_Muzzles", bm_fg, mats["gunmetal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Scarab_MuzzleGlow", bm_fc, mats["glow_cyan"], smooth=False)
    _emit_obj(lod0_group, "L0_Scarab_AmberStuds", bm_amb, mats["glow_amber"], smooth=False)
    return wpos, {
        "Engine_Port": Vector((-8.56, 3.05, -0.26)),
        "Engine_Starboard": Vector((-8.56, -3.05, -0.26)),
    }


# ---------------------------------------------------------------------------
# Wave 2 Hero Builders: talon, sickle, manta, nautilus
# ---------------------------------------------------------------------------

def _build_talon_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # 4 machined blue rear engines (2 per wingtip) + cyan plasma cores
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -11.90, side * 9.05, -0.35, 0.88, 1.95, segs=24)
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -11.35, side * 6.50, -0.35, 0.88, 1.95, segs=24)
    _emit_obj(lod0_group, "L0_Talon_EnginesBody", bm_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Talon_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Talon_EnginesGlow", bm_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod1_group, "L1_Talon_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # Machined nose cannon barrel sleeve + subtle cyan bore glow
    bm_fg, bm_fc = bmesh.new(), bmesh.new()
    _add_cyl_x(bm_fg, (11.55, 0.0, 0.12), 0.72, 0.62, 1.25, segments=22)
    _add_cyl_x(bm_fc, (12.14, 0.0, 0.12), 0.42, 0.38, 0.12, segments=18)

    # Twin forward blue wing-pod plasma emitter recesses (centered inside dark hollow mouths)
    wpos = {"Weapon_Center": Vector((12.20, 0.0, 0.12))}
    for side in (1.0, -1.0):
        _add_nav_box(bm_fc, (1.85, side * 9.22, -0.32), (0.14, 0.96, 0.44))
        wpos["Weapon_Port" if side > 0 else "Weapon_Starboard"] = Vector((2.20, side * 9.22, -0.32))
    _emit_obj(lod0_group, "L0_Talon_NoseCannon", bm_fg, mats["gunmetal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Talon_Emitters", bm_fc, mats["glow_blue"], smooth=False)
    return wpos, {
        "Engine_Wing_L": Vector((-12.02, 9.05, -0.35)),
        "Engine_Wing_R": Vector((-12.02, -9.05, -0.35)),
    }


def _build_sickle_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    bm_b2, bm_g2, bm_gl2 = bmesh.new(), bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        # Twin main rear bronze-orange deck nozzles + warm golden-amber cores
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -12.42, side * 1.75, -0.22, 0.88, 1.90, segs=24)
        # Outer twin blue shoulder exhaust nozzles + warm golden-amber cores
        _add_engine_assembly(bm_b2, bm_g2, bm_gl2, bm_l1, -9.45, side * 6.72, -0.32, 0.54, 1.25, segs=18)
        _add_engine_assembly(bm_b2, bm_g2, bm_gl2, bm_l1, -8.85, side * 8.15, -0.32, 0.52, 1.20, segs=18)
    _emit_obj(lod0_group, "L0_Sickle_MainEngines", bm_body, mats["bronze_gold"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Sickle_MainCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Sickle_MainGlow", bm_glow, mats["glow_amber"], smooth=False)
    _emit_obj(lod0_group, "L0_Sickle_OuterEngines", bm_b2, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Sickle_OuterCore", bm_g2, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Sickle_OuterGlow", bm_gl2, mats["glow_amber"], smooth=False)
    _emit_obj(lod1_group, "L1_Sickle_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # Twin forward blue plasma emitter slots + glowing golden-amber blade lights
    bm_blu, bm_amb = bmesh.new(), bmesh.new()
    wpos = {}
    for side in (1.0, -1.0):
        _add_nav_box(bm_blu, (5.20, side * 2.28, -0.05), (2.40, 0.28, 0.22))
        wpos["Weapon_Port" if side > 0 else "Weapon_Starboard"] = Vector((6.55, side * 2.28, -0.05))
        for ax, ay in ((-0.55, 10.65), (1.75, 10.82), (3.85, 10.42)):
            az = _hull_top_z(lod0_hull, ax, side * ay, fallback=0.85)
            _add_nav_box(bm_amb, (ax, side * ay, az + 0.04), (0.58, 0.34, 0.14))
    _emit_obj(lod0_group, "L0_Sickle_PlasmaSlots", bm_blu, mats["glow_blue"], smooth=False)
    _emit_obj(lod0_group, "L0_Sickle_BladeLights", bm_amb, mats["glow_amber"], smooth=False)
    return wpos, {
        "Engine_Port": Vector((-12.54, 1.75, -0.22)),
        "Engine_Starboard": Vector((-12.54, -1.75, -0.22)),
    }


def _build_manta_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Twin large machined steel-blue rear main engines + cyan plasma cores
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -40.40, side * 21.23, -0.19, 3.35, 8.8, segs=28)

    # Forward wing-shoulder machined cannon/turbine cowlings facing +X
    bm_fc_body, bm_fc_gun, bm_fc_glow = bmesh.new(), bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        py = side * 34.48
        pz = -0.29
        prof = [
            (-5.2, 2.35),
            (-1.2, 2.55),
            (0.05, 2.35),
            (0.25, 1.95),
            (-0.15, 1.62),
            (-2.4, 1.55),
            (-5.2, 1.65),
        ]
        _revolve_x(bm_fc_body, prof, segments=24, mat=Matrix.Translation((0.0, py, pz)), close_ends=True)
        _add_cyl_x(bm_fc_gun, (-1.15, py, pz), 1.56, 1.62, 2.1, segments=20)
        _add_cyl_x(bm_fc_glow, (-0.18, py, pz), 1.28, 1.22, 0.36, segments=20)
        _add_cyl_x(bm_l1, (-2.5, py, pz), 2.35, 2.45, 5.2, segments=12)

    # Nose armored sensor band closing the front voxel slit
    _add_box(bm_fc_gun, (40.1, 0.0, 0.05), (1.8, 12.6, 1.9), bevel_amt=0.28)

    _emit_obj(lod0_group, "L0_Manta_EnginesBody", bm_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Manta_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Manta_EnginesGlow", bm_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod0_group, "L0_Manta_FwdPodsBody", bm_fc_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Manta_FwdPodsCore", bm_fc_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Manta_FwdPodsGlow", bm_fc_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod1_group, "L1_Manta_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # 3 glossy dark bridge window domes over warm amber interior backing on the crimson head
    win_specs = (
        ("MantaWin_L", 33.8, 2.8, 1.95, 1.30, 0.85),
        ("MantaWin_R", 33.8, -2.8, 1.95, 1.30, 0.85),
        ("MantaWin_C", 35.8, 0.0, 1.55, 2.15, 0.82),
    )
    for wname, wx, wy, rx, ry, rz in win_specs:
        wz = max(_hull_top_z(lod0_hull, wx, wy, fallback=4.6), 4.15) - 0.18
        _add_canopy_dome(
            lod0_group, lod1_group, wname,
            cx=wx, cy=wy, cz_base=wz, rx=rx, ry=ry, rz=rz,
            glass_mat=mats["glass_dark"], hud_mat=mats["glow_amber"], frame_mat=mats["armor_crimson"],
            rib_fracs=(0.0,),
        )

    # Green wingtip and nose cheek navigation beacons
    bm_grn = bmesh.new()
    for side in (1.0, -1.0):
        wz = _hull_top_z(lod0_hull, -14.0, side * 39.2, fallback=1.6)
        _add_nav_box(bm_grn, (-14.0, side * 39.2, wz + 0.12), (2.2, 0.55, 0.36))
        cz = _hull_top_z(lod0_hull, 31.5, side * 8.8, fallback=2.0)
        _add_nav_box(bm_grn, (31.5, side * 8.8, cz + 0.12), (1.3, 0.45, 0.32))
    _emit_obj(lod0_group, "L0_Manta_NavGreen", bm_grn, mats["glow_green"], smooth=False)

    return (
        {
            "Weapon_Tip_L": Vector((0.25, 34.48, -0.29)),
            "Weapon_Tip_R": Vector((0.25, -34.48, -0.29)),
            "Weapon_Pod_L": Vector((30.2, 17.2, -0.10)),
            "Weapon_Pod_R": Vector((30.2, -17.2, -0.10)),
        },
        {
            "Engine_Wing_L": Vector((-40.55, 21.23, -0.19)),
            "Engine_Wing_R": Vector((-40.55, -21.23, -0.19)),
        },
    )


def _build_nautilus_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Twin machined steel-blue rear main engines + cyan plasma cores
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -43.90, side * 19.84, -5.00, 3.50, 8.5, segs=28)
    _emit_obj(lod0_group, "L0_Nautilus_EnginesBody", bm_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Nautilus_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Nautilus_EnginesGlow", bm_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod1_group, "L1_Nautilus_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # Twin modular dorsal deck turrets seated flush on circular crimson bow pads
    bm_tb, bm_tg, bm_tgl = bmesh.new(), bmesh.new(), bmesh.new()
    wpos = {}
    for side in (1.0, -1.0):
        tz = _hull_top_z(lod0_hull, 28.2, side * 7.9, fallback=8.3) - 0.15
        _add_deck_turret(bm_tb, bm_tg, bm_tgl, (28.2, side * 7.9, tz), scale=2.9)
        wpos["Weapon_Turret_L" if side > 0 else "Weapon_Turret_R"] = Vector((32.9, side * 7.9, tz + 1.28))
    _emit_obj(lod0_group, "L0_Nautilus_TurretsBody", bm_tb, mats["armor_crimson"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Nautilus_TurretsGun", bm_tg, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Nautilus_TurretsGlow", bm_tgl, mats["glow_cyan"], smooth=False)

    # Forward glossy cyan bridge canopy over glowing cyan console
    bz = _hull_top_z(lod0_hull, 34.2, 0.0, fallback=8.4) - 0.35
    _add_canopy_dome(
        lod0_group, lod1_group, "NautilusBridge",
        cx=34.2, cy=0.0, cz_base=bz, rx=2.8, ry=3.4, rz=1.35,
        glass_mat=mats["glass_cyan"], hud_mat=mats["glow_cyan"], frame_mat=mats["armor_crimson"],
        rib_fracs=(-0.35, 0.35),
    )

    # Lateral blue pod circular cyan emitter cores + port/starboard tip beacons
    bm_bez, bm_cya, bm_grn, bm_red = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        pz = _hull_top_z(lod0_hull, -6.8, side * 22.5, fallback=1.8)
        bmesh.ops.create_cone(
            bm_bez, cap_ends=True, cap_tris=True, segments=20,
            radius1=1.45, radius2=1.25, depth=0.55,
            matrix=Matrix.Translation((-6.8, side * 22.5, pz + 0.12)),
        )
        bmesh.ops.create_cone(
            bm_cya, cap_ends=True, cap_tris=True, segments=20,
            radius1=0.92, radius2=0.88, depth=0.35,
            matrix=Matrix.Translation((-6.8, side * 22.5, pz + 0.28)),
        )
        tz = _hull_top_z(lod0_hull, -6.8, side * 28.3, fallback=0.5)
        if side > 0:
            _add_nav_box(bm_grn, (-6.8, side * 28.3, tz + 0.15), (0.95, 0.55, 0.38))
        else:
            _add_nav_box(bm_red, (-6.8, side * 28.3, tz + 0.15), (0.95, 0.55, 0.38))
    _emit_obj(lod0_group, "L0_Nautilus_PodBezels", bm_bez, mats["gunmetal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Nautilus_PodCores", bm_cya, mats["glow_cyan"], smooth=False)
    _emit_obj(lod0_group, "L0_Nautilus_NavGreen", bm_grn, mats["glow_green"], smooth=False)
    _emit_obj(lod0_group, "L0_Nautilus_NavRed", bm_red, mats["glow_red"], smooth=False)

    return wpos, {
        "Engine_Wing_L": Vector((-44.15, 19.84, -5.00)),
        "Engine_Wing_R": Vector((-44.15, -19.84, -5.00)),
    }


def _build_calyx_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Twin large machined steel-blue rear main engines + cyan plasma cores
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -47.90, side * 6.30, -0.21, 3.85, 8.8, segs=28)
    _emit_obj(lod0_group, "L0_Calyx_EnginesBody", bm_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Calyx_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Calyx_EnginesGlow", bm_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod1_group, "L1_Calyx_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # Glossy dark forward bridge canopy seated flush inside sculpted crimson windshield frame
    _add_canopy_dome(
        lod0_group, lod1_group, "CalyxBridge",
        cx=36.8, cy=0.0, cz_base=5.8, rx=4.8, ry=5.6, rz=4.2,
        glass_mat=mats["glass_dark"], hud_mat=mats["glow_amber"], frame_mat=mats["armor_crimson"],
        rib_fracs=(-0.32, 0.32),
    )

    # Port green / starboard red carrier bay approach beacons on both olive launch pod blue rims
    bm_grn, bm_red, bm_amb = bmesh.new(), bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        for bx in (-11.5, 6.5):
            bz = _hull_top_z(lod0_hull, bx, side * 39.8, fallback=4.6)
            target = bm_grn if side > 0 else bm_red
            _add_nav_box(target, (bx, side * 39.8, bz + 0.16), (2.4, 0.95, 0.42))
        _add_nav_box(bm_amb, (-2.8, side * 42.95, 0.30), (3.4, 0.55, 0.52))
    _emit_obj(lod0_group, "L0_Calyx_NavGreen", bm_grn, mats["glow_green"], smooth=False)
    _emit_obj(lod0_group, "L0_Calyx_NavRed", bm_red, mats["glow_red"], smooth=False)
    _emit_obj(lod0_group, "L0_Calyx_BayGuides", bm_amb, mats["glow_amber"], smooth=False)

    return {}, {
        "Engine_Core_L": Vector((-48.10, 6.30, -0.21)),
        "Engine_Core_R": Vector((-48.10, -6.30, -0.21)),
    }


def _build_citadel_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # Central rear core thruster + twin flanking nozzles at rear of the purple dome
    _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -69.4, 0.0, 4.0, 7.0, 10.5, segs=28)
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -69.8, side * 14.0, 2.0, 4.2, 7.0, segs=22)

    # Forward core aperture ring & emitter seated inside the crimson ribbed collar
    _add_cyl_x(bm_gun, (-0.5, 0.0, 2.5), 7.6, 7.2, 4.0, segments=28)
    _add_cyl_x(bm_glow, (1.3, 0.0, 2.5), 4.8, 4.4, 0.9, segments=24)

    # Recessed twin claw-tip emitter liners & amber cores seated inside angled hollow mouths
    for side in (1.0, -1.0):
        _add_cyl_x(bm_gun, (54.5, side * 34.2, -6.4), 2.3, 2.1, 2.4, segments=18)
        _add_cyl_x(bm_glow, (55.5, side * 34.2, -6.4), 1.5, 1.4, 0.8, segments=16)

    _emit_obj(lod0_group, "L0_Citadel_CoreBody", bm_body, mats["armor_crimson"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Citadel_CoreGun", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Citadel_CoreGlow", bm_glow, mats["glow_amber"], smooth=False)
    _emit_obj(lod1_group, "L1_Citadel_Core", bm_l1, mats["armor_crimson"], smooth=True, split_angle_deg=55.0)

    # Glowing amber energy nodes nested cleanly along the dark curved crescent arm trenches + nav beacons
    bm_bez, bm_amb, bm_grn, bm_red = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    arm_pts = ((-24.0, 50.0), (-14.0, 57.0), (0.0, 63.0), (14.0, 66.0), (28.0, 63.0), (42.0, 56.0), (54.0, 44.0))
    for side in (1.0, -1.0):
        for ax, ay in arm_pts:
            az = _hull_top_z(lod0_hull, ax, side * ay, fallback=1.0)
            bmesh.ops.create_cone(
                bm_bez, cap_ends=True, cap_tris=True, segments=16,
                radius1=2.4, radius2=2.0, depth=1.5,
                matrix=Matrix.Translation((ax, side * ay, az - 0.15)),
            )
            bmesh.ops.create_cone(
                bm_amb, cap_ends=True, cap_tris=True, segments=16,
                radius1=1.55, radius2=1.45, depth=1.0,
                matrix=Matrix.Translation((ax, side * ay, az + 0.35)),
            )
        target = bm_grn if side > 0 else bm_red
        tz = _hull_top_z(lod0_hull, 61.5, side * 37.5, fallback=-1.0)
        _add_nav_box(target, (61.5, side * 37.5, tz + 0.4), (3.0, 1.3, 0.85))
        oz = _hull_top_z(lod0_hull, 4.9, side * 76.5, fallback=-1.0)
        _add_nav_box(target, (4.9, side * 76.5, oz + 0.4), (3.4, 1.3, 0.85))
    _emit_obj(lod0_group, "L0_Citadel_NodeBezels", bm_bez, mats["gunmetal"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Citadel_EnergyNodes", bm_amb, mats["glow_amber"], smooth=False)
    _emit_obj(lod0_group, "L0_Citadel_NavGreen", bm_grn, mats["glow_green"], smooth=False)
    _emit_obj(lod0_group, "L0_Citadel_NavRed", bm_red, mats["glow_red"], smooth=False)

    return (
        {
            "Weapon_Inner_L": Vector((66.5, 37.5, -6.4)),
            "Weapon_Inner_R": Vector((66.5, -37.5, -6.4)),
            "Weapon_Arm_L": Vector((4.9, 83.8, -6.43)),
            "Weapon_Arm_R": Vector((4.9, -83.8, -6.43)),
        },
        {
            "Engine_Core": Vector((-69.8, 0.0, 4.0)),
        },
    )


def _build_chrysalis_hero(lod0_group, lod1_group, lod0_hull, mats):
    bm_body, bm_gun, bm_glow, bm_l1 = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    # 3 large machined steel-blue rear main engines + cyan plasma cores
    _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -72.9, 0.0, 2.8, 5.0, 10.5, segs=28)
    for side in (1.0, -1.0):
        _add_engine_assembly(bm_body, bm_gun, bm_glow, bm_l1, -72.9, side * 11.0, 2.4, 4.8, 10.2, segs=26)
    _emit_obj(lod0_group, "L0_Chrysalis_EnginesBody", bm_body, mats["steel_blue"], smooth=True, split_angle_deg=48.0)
    _emit_obj(lod0_group, "L0_Chrysalis_EnginesCore", bm_gun, mats["gunmetal"], smooth=True, split_angle_deg=44.0)
    _emit_obj(lod0_group, "L0_Chrysalis_EnginesGlow", bm_glow, mats["glow_cyan"], smooth=False)
    _emit_obj(lod1_group, "L1_Chrysalis_Engines", bm_l1, mats["steel_blue"], smooth=True, split_angle_deg=55.0)

    # Glossy dark forward bridge canopy seated flush inside sculpted crimson windshield frame
    _add_canopy_dome(
        lod0_group, lod1_group, "ChrysalisBridge",
        cx=58.0, cy=0.0, cz_base=17.4, rx=5.2, ry=6.0, rz=4.6,
        glass_mat=mats["glass_dark"], hud_mat=mats["glow_amber"], frame_mat=mats["armor_crimson"],
        rib_fracs=(-0.32, 0.32),
    )

    # Recessed amber spine side window strips + port/starboard beacons on all 4 lateral launch pods
    bm_amb, bm_grn, bm_red = bmesh.new(), bmesh.new(), bmesh.new()
    for side in (1.0, -1.0):
        _add_nav_box(bm_amb, (-12.0, side * 15.65, 16.5), (5.6, 0.55, 1.45))
        _add_nav_box(bm_amb, (16.0, side * 13.50, 16.5), (9.2, 0.55, 1.45))
        _add_nav_box(bm_amb, (36.0, side * 14.70, 16.5), (5.8, 0.55, 1.45))

        target = bm_grn if side > 0 else bm_red
        for bx, by in ((-38.0, 43.0), (-14.0, 43.0), (22.0, 36.5), (37.0, 36.5)):
            bz = _hull_top_z(lod0_hull, bx, side * by, fallback=7.5)
            _add_nav_box(target, (bx, side * by, bz + 0.32), (3.0, 1.3, 0.65))
    _emit_obj(lod0_group, "L0_Chrysalis_SpineWindows", bm_amb, mats["glow_amber"], smooth=False)
    _emit_obj(lod0_group, "L0_Chrysalis_NavGreen", bm_grn, mats["glow_green"], smooth=False)
    _emit_obj(lod0_group, "L0_Chrysalis_NavRed", bm_red, mats["glow_red"], smooth=False)

    return {}, {
        "Engine_Core": Vector((-73.1, 0.0, 2.8)),
        "Engine_Wing_L": Vector((-73.1, 11.0, 2.4)),
        "Engine_Wing_R": Vector((-73.1, -11.0, 2.4)),
    }


SHIP_BUILDERS = {
    "mite": _build_mite_hero,
    "nymph": _build_nymph_hero,
    "wasp": _build_wasp_hero,
    "scarab": _build_scarab_hero,
    "talon": _build_talon_hero,
    "sickle": _build_sickle_hero,
    "manta": _build_manta_hero,
    "nautilus": _build_nautilus_hero,
    "calyx": _build_calyx_hero,
    "citadel": _build_citadel_hero,
    "chrysalis": _build_chrysalis_hero,
}
