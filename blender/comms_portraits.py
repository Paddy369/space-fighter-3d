"""Model and render the speakers of the radio messages.

    blender -b --factory-startup --python-exit-code 1 --python blender/comms_portraits.py -- [speaker ...]

Each head is a signed distance field turned into a mesh, so skin, lips and crests blend
like one piece. Needs scikit-image on SF_PYTHONPATH. Every sheet in build/textures holds eight head poses across and five rows:
four mouth shapes, then a blink. The game flips through them in time with the voice.
"""

import math
import os
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.extend(filter(None, os.environ.get("SF_PYTHONPATH", "").split(":")))
from skimage import measure  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "textures"
CELL, POSES, ROWS = 288, 8, 5
GRID = int(os.environ.get("SF_GRID", "150"))


# ---- distance fields on arrays of points. The face looks along -Y and Z is up.
def ball(p, c, r):
    """Ellipsoid. Exact enough near the surface for blending."""
    q = (p - np.array(c)) / np.array(r)
    k = np.linalg.norm(q, axis=-1)
    g = np.linalg.norm(q / np.array(r), axis=-1) + 1e-9
    return k * (k - 1) / g


def rod(p, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)


def chain(p, points, radii):
    return np.min([rod(p, *points[i:i + 2], *radii[i:i + 2]) for i in range(len(points) - 1)], axis=0)


def box(p, c, half, r):
    q = np.abs(p - np.array(c)) - np.array(half) + r
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - r


def join(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def cut(a, b, k):
    return -join(-a, b, k)


def mirror(p):
    return np.stack((np.abs(p[..., 0]), p[..., 1], p[..., 2]), axis=-1)


def surface(name, field, low, high, material, grid=GRID):
    low, high = np.array(low, float), np.array(high, float)
    step = (high - low).max() / grid
    axes = [np.arange(l, h + step, step) for l, h in zip(low, high)]
    p = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
    points, faces, _, _ = measure.marching_cubes(field(p), 0, spacing=(step,) * 3)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((points + low).tolist(), [], faces[:, ::-1].tolist())
    mesh.shade_smooth()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# ---- materials
def paint(name, color, rough=.45, metal=0., glow=None, strength=0., second=None, scale=5., skin=0., coat=0., bump=.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Subsurface Weight"].default_value = skin
    shader.inputs["Subsurface Radius"].default_value = (.10, .035, .03)
    if glow:
        shader.inputs["Emission Color"].default_value = (*glow, 1)
        shader.inputs["Emission Strength"].default_value = strength
    coords = nodes.new("ShaderNodeTexCoord")
    if second:
        spots = nodes.new("ShaderNodeTexVoronoi")
        spots.inputs["Scale"].default_value = scale
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .22, .52
        ramp.color_ramp.elements[0].color = (*second, 1)
        ramp.color_ramp.elements[1].color = (*color, 1)
        links.new(coords.outputs["Object"], spots.inputs["Vector"])
        links.new(spots.outputs["Distance"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    if bump:
        pores = nodes.new("ShaderNodeTexNoise")
        pores.inputs["Scale"].default_value = 46
        height = nodes.new("ShaderNodeBump")
        height.inputs["Strength"].default_value = bump
        height.inputs["Distance"].default_value = .02
        links.new(coords.outputs["Object"], pores.inputs["Vector"])
        links.new(pores.outputs["Fac"], height.inputs["Height"])
        links.new(height.outputs["Normal"], shader.inputs["Normal"])
    return mat


KATURI = {
    "Veyra": dict(skin=(.40, .075, .13), spots=(.05, .25, .33), crest=(.03, .30, .36), eye=(.05, .9, 1.), jaw=.90, fins=3,
                  sweep=.95, rise=.34, armor=(.05, .22, .30), width=.94, brow=.055),
    "Oruun": dict(skin=(.30, .085, .035), spots=(.10, .035, .03), crest=(.42, .17, .03), eye=(1., .50, .05), jaw=1.16, fins=4,
                  sweep=.70, rise=.12, armor=(.30, .13, .03), width=1.08, brow=.012),
    "Tiko": dict(skin=(.46, .19, .045), spots=(.35, .045, .05), crest=(.42, .035, .09), eye=(.45, 1., .18), jaw=.86, fins=2,
                 sweep=.62, rise=.42, armor=(.16, .05, .14), width=.98, brow=.085),
}
TERRAN = {
    "Kane": dict(shell=(.035, .045, .062), trim=(.55, .05, .025), visor=(1., .13, .04), heavy=True),
    "Rook": dict(shell=(.055, .028, .085), trim=(.42, .06, .62), visor=(.62, .16, 1.), heavy=False),
    "Voss": dict(shell=(.42, .46, .52), trim=(.03, .13, .36), visor=(.16, .55, 1.), heavy=False),
}


def katuri(look, mouth, blink):
    """An amphibian face: wide eyes, a bony brow, a soft lipless mouth and a swept crest."""
    w, jaw = look["width"], look["jaw"]
    drop = .085 * mouth / 3

    def head(p):
        q = mirror(p)
        d = ball(p, (0, .16, .30), (.47 * w, .60, .50))
        d = join(d, ball(p, (0, -.18, .02), (.34 * w, .36, .36)), .20)
        d = join(d, ball(q, (.24 * w, -.22, .02), (.13, .18, .15)), .12)             # cheeks
        d = join(d, ball(p, (0, -.22, -.24 - drop), (.20 * jaw, .25, .15)), .13)      # jaw
        d = join(d, ball(p, (0, -.37, -.27 - drop), (.10 * jaw, .09, .07)), .08)      # chin
        d = join(d, rod(q, (.07, -.50, .31 + look["brow"]), (.38 * w, -.27, .42 - look["brow"] * .7), .050, .060), .07)   # brow
        d = join(d, rod(p, (0, -.44, .30), (0, -.53, .05), .045, .060), .09)          # nose ridge
        d = join(d, rod(q, (.30 * w, -.20, -.08), (.16 * jaw, -.34, -.27 - drop), .05, .03), .07)
        d = cut(d, ball(q, (.20 * w, -.50, .185), (.150, .14, .085)), .045)          # sockets
        d = cut(d, rod(q, (.030, -.62, .045), (.045, -.56, .085), .013, .010), .018)
        open_z = .010 + .050 * mouth / 3
        d = cut(d, ball(p, (0, -.50, -.125 - drop * .5), (.135 + .02 * (mouth == 1), .17, open_z)), .020)
        d = join(d, rod(p, (0, .10, -.10), (0, .18, -.80), .24, .27), .14)            # neck
        d = join(d, rod(q, (.19, -.05, -.25), (.10, -.10, -.85), .045, .06), .07)     # tendons
        for i in range(3):                                                           # gills
            d = cut(d, rod(q, (.27, -.02 + .09 * i, -.20 - .03 * i), (.25, .02 + .09 * i, -.44), .012, .012), .025)
        ripple = .006 * np.sin(p[..., 2] * 52) * np.clip(p[..., 2] - .35, 0, .3) * 3
        return d + ripple

    def lids(p):
        q = mirror(p)
        shell = np.abs(ball(q, (.195 * w, -.385, .185), (.135, .115, .098))) - .012
        gap = ball(q, (.20 * w, -.50, .178), (.165, .2, .006 if blink else .058))
        return cut(shell, gap, .012)

    def crest(p):
        q = mirror(p)
        d = np.full(p.shape[:-1], 9.)
        for i in range(look["fins"]):
            side = .06 + .15 * i
            lift = look["rise"] * (1 - .22 * i)
            points = [(side, -.30 + .12 * i, .68 - .09 * i), (side * 1.25, .12, .88 - .10 * i + lift * .3),
                      (side * 1.55 + .03, .50, .84 - .13 * i + lift * .7), (side * 1.9 + .06, .50 + look["sweep"] * .5, .70 - .17 * i + lift)]
            d = np.minimum(d, chain(q, points, (.035, .075, .055, .008)))
        return d

    def armor(p):
        q = mirror(p)
        d = np.abs(ball(p, (0, .12, -1.02), (.78, .50, .46))) - .035
        d = cut(d, ball(p, (0, .05, -.62), (.40, .44, .34)), .03)
        return join(d, chain(q, [(.34, -.22, -.68), (.60, -.02, -.66), (.84, .18, -.78)], (.05, .075, .05)), .04)

    skin = paint("Skin", look["skin"], .38, second=look["spots"], scale=7, skin=.25, coat=.35, bump=.25)
    lid = paint("Lid", tuple(.6 * c for c in look["skin"]), .35, skin=.2, coat=.4)
    parts = [surface("Head", head, (-.62, -.66, -.95), (.62, .80, .86), skin),
             surface("Lids", lids, (-.40, -.56, .04), (.40, -.22, .33), lid, GRID),
             surface("Crest", crest, (-.90, -.45, .20), (.90, 1.15, 1.55), paint("Crest", look["crest"], .3, coat=.6, second=tuple(.4*c for c in look["crest"]), scale=11), 130)]
    body = surface("Armor", armor, (-1.1, -.6, -1.3), (1.1, .9, -.5), paint("Armor", look["armor"], .3, .75, coat=.3), 130)
    eye = paint("Eye", tuple(.10 * c for c in look["eye"]), .03, glow=look["eye"], strength=.55, coat=1)
    pupil = paint("Pupil", (.002, .002, .003), .04, coat=1)
    for side in (-1, 1):
        for name, radius, mat, y in (("Eye", (.118, .100, .088), eye, -.385), ("Pupil", (.022, .02, .060), pupil, -.476)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(side * (.195 if name == "Eye" else .190) * w, y, .183))
            obj = bpy.context.object
            obj.scale = radius
            bpy.ops.object.shade_smooth()
            obj.data.materials.append(mat)
            parts.append(obj)
    throat = paint("Throat", (.06, .004, .01), .5)
    bpy.ops.mesh.primitive_uv_sphere_add(location=(0, -.27, -.13), scale=(.15, .15, .10))
    bpy.context.object.data.materials.append(throat)
    parts.append(bpy.context.object)
    return parts, [body]


def terran(look, mouth, _blink):
    """A sealed bridge helmet. The voice light in the breather follows the speech."""
    heavy = look["heavy"]

    def shell(p):
        q = mirror(p)
        d = ball(p, (0, .08, .22), (.47, .55, .52))
        d = join(d, box(p, (0, -.12, -.16), (.33 if heavy else .28, .34, .20), .11), .08)
        d = cut(d, visor_volume(p, .018), .012)
        d = np.minimum(d, box(p, (0, .05, .755 if heavy else .74), (.045, .42, .05), .03)) if heavy else d
        d = join(d, ball(q, (.47, .08, .12), (.07, .17, .19)), .02)                    # ear cups
        d = cut(d, rod(q, (.55, .08, .12), (.62, .08, .12), .07, .07), .008)
        d = cut(d, np.abs(box(p, (0, .16, .2), (.60, .012, .7), .002)) - .003, .004)  # seam
        for i in range(3):
            d = cut(d, box(q, (.235, -.43, -.10 - .065 * i), (.05, .09, .013), .008), .006)
        return d

    def visor_volume(p, grow):
        top = ball(p, (0, -.06, .25), (.43 + grow, .52 + grow, .25 + grow))
        return np.maximum(top, p[..., 1] + .03)

    def visor(p):
        return np.maximum(visor_volume(p, 0.), ball(p, (0, .08, .22), (.455, .535, .50)))

    def mask(p):
        q = mirror(p)
        d = box(p, (0, -.47, -.17), (.145, .11, .125), .05)
        d = cut(d, box(p, (0, -.60, -.17), (.095, .05, .060), .02), .01)
        d = np.minimum(d, chain(q, [(.16, -.47, -.24), (.33, -.38, -.40), (.36, -.05, -.62)], (.035, .032, .032)))
        return np.minimum(d, rod(q, (.19, -.47, -.17), (.25, -.44, -.17), .060, .048))

    def suit(p):
        q = mirror(p)
        d = np.abs(ball(p, (0, .12, -1.08), (.86, .50, .54))) - .03
        d = cut(d, ball(p, (0, .05, -.60), (.36, .42, .30)), .03)
        ring = np.hypot(np.hypot(p[..., 0], p[..., 1] - .05) - .37, p[..., 2] + .50) - .060
        d = np.minimum(d, ring)
        pads = box(q, (.70, .10, -.72), (.24 if heavy else .18, .30, .055), .04)
        return np.minimum(d, pads)

    white = paint("Shell", look["shell"], .28, .35, coat=.6, bump=.03)
    dark = paint("Dark", (.018, .02, .025), .45, .6)
    trim = paint("Trim", look["trim"], .32, .2, coat=.5)
    glass = paint("Visor", tuple(.035 * c for c in look["visor"]), .05, .55, glow=look["visor"], strength=.05, coat=1)
    light = paint("Voice", (.01, .01, .01), .4, glow=look["visor"], strength=(.25, 2.2, 5., 9.)[mouth])
    eyes = paint("Lamp", (.01, .01, .01), .3, glow=look["visor"], strength=3.2)
    parts = [surface("Shell", shell, (-.64, -.64, -.50), (.64, .74, .90), white),
             surface("Visor", visor, (-.50, -.62, -.05), (.50, .05, .55), glass),
             surface("Mask", mask, (-.45, -.65, -.70), (.45, .05, .02), dark)]

    def bar(at, size, mat, turn=0.):
        bpy.ops.mesh.primitive_cube_add(location=at, scale=size, rotation=(0, turn, 0))
        bpy.context.object.data.materials.append(mat)
        parts.append(bpy.context.object)
    for i in range(5):
        bar(((i - 2) * .037, -.555, -.17), (.010, .008, .018 + .030 * (mouth / 3) * (1 - .22 * abs(i - 2))), light)
    bar((0, -.10, .745 if not heavy else .815), (.030, .36, .012), trim)
    for side in (-1, 1):
        # Display light that the glass lets through: two narrow marks where the eyes would be.
        bar((side * .155, -.535, .255), (.060 if heavy else .050, .010, .010), eyes, side * (.20 if heavy else -.06))
        bar((side * .545, .08, .12), (.012, .045, .045), trim)
    body = surface("Suit", suit, (-1.15, -.6, -1.35), (1.15, .9, -.4), white, 130)
    return parts, [body]


ALIEN = {
    "Ysil": dict(eye=(.16, 1., .10)),
    "Choir": dict(eye=(.62, .16, 1.)),
}


def turned(p, at, pitch, yaw, roll):
    """Points in the frame of a part placed at `at`. Angles in degrees."""
    import mathutils
    m = mathutils.Euler([math.radians(a) for a in (pitch, yaw, roll)]).to_matrix()
    return (p - np.array(at)) @ np.array(m)


def syrrith(look, mouth, blink):
    """A bone mask under a hood of grown blades. Slanted eyes, and a seam of light that speaks."""
    eye_at, eye_turn = (.140, -.285, .215), (0, -24, 0)

    def mask(p):
        q = mirror(p)
        d = ball(p, (0, .02, .22), (.285, .36, .46))
        d = join(d, ball(p, (0, -.10, -.24), (.120, .24, .34)), .15)
        d = join(d, rod(q, (.03, -.38, .24), (.30, -.16, .50), .034, .012), .035)       # brow blades
        d = join(d, rod(q, (.20, -.24, .02), (.05, -.30, -.42), .030, .012), .05)       # cheek blades
        d = join(d, rod(p, (0, -.30, .62), (0, -.37, .24), .022, .030), .05)            # crest
        d = cut(d, ball(turned(q, (.140, -.38, .215), *eye_turn), (0, 0, 0), (.125, .16, .048)), .018)
        for i in range(3):                                                             # growth lines
            d = cut(d, rod(q, (.05 + .06 * i, -.33 + .05 * i, .36 + .02 * i), (.03 + .07 * i, -.22 + .06 * i, .66 - .05 * i), .007, .004), .012)
        slit = .012 + .030 * mouth / 3
        return cut(d, ball(p, (0, -.36, -.17), (slit, .14, .20 + .01 * mouth)), .010)

    def lids(p):
        q = turned(mirror(p), eye_at, *eye_turn)
        return cut(np.abs(ball(q, (0, 0, 0), (.118, .085, .062))) - .008, ball(q, (0, -.12, 0), (.14, .2, .004 if blink else .030)), .006)

    def blades(near):
        def field(p):
            q = mirror(p)
            d = np.full(p.shape[:-1], 9.)
            for i in range(4):
                if (i % 2 == 0) != near:
                    continue
                lean = 8 + 24 * i
                part = turned(q, (.12 + .07 * i, .10 + .07 * i, .42 - .19 * i), -4, lean, 12 + 5 * i)
                part = part - np.array((0, 0, .42))
                part = np.stack((part[..., 0] - .25 * part[..., 2] ** 2, part[..., 1] + .30 * part[..., 2] ** 2, part[..., 2]), -1)
                # Two arcs that meet in a point at the tip.
                half = (.15 - .010 * i) * np.clip(1 - np.abs(part[..., 2] / (.60 - .04 * i)) ** 1.7, 0, 1)
                leaf = np.maximum(np.maximum(np.abs(part[..., 0]) - half, (np.abs(part[..., 2]) - .60 + .04 * i)) * .8,
                                  np.abs(part[..., 1] - .5 * part[..., 0] ** 2) - .020)
                vein = np.abs(part[..., 0]) - .006
                d = np.minimum(d, cut(leaf, np.maximum(vein, np.abs(part[..., 1]) - .2) * .5 + .004, .012))
            return d
        return field

    def neck(p):
        q = mirror(p)
        d = chain(p, [(0, .10, -.20), (0, .16, -.62), (0, .14, -1.1)], (.085, .065, .10))
        for i in range(3):
            d = np.minimum(d, chain(q, [(.07 + .05 * i, .02 + .05 * i, -.24), (.12 + .05 * i, .10, -.60), (.20 + .16 * i, .12, -1.05)], (.022, .018, .03)))
        return d

    def collar(p):
        q = mirror(p)
        d = np.full(p.shape[:-1], 9.)
        for i in range(3):
            part = turned(q, (.34 + .17 * i, .10 + .05 * i, -.92 + .03 * i), 0, 30 + 16 * i, 10)
            d = np.minimum(d, ball(part, (0, 0, .05), (.13, .05, .40 - .05 * i)))
        return d

    bone = paint("Bone", (.44, .39, .26), .32, skin=.15, coat=.5, bump=.16)
    jade = paint("Jade", (.030, .20, .050), .20, second=(.012, .075, .024), scale=6, coat=1, bump=.05)
    night = paint("Night", (.010, .045, .018), .24, .2, second=(.03, .13, .03), scale=8, coat=1)
    rib = paint("Rib", (.035, .030, .022), .38, .7)
    light = paint("Heart", (.01, .03, .01), .4, glow=look["eye"], strength=(.5, 3., 6., 9.)[mouth])
    eye = paint("Eye", (.01, .05, .01), .05, glow=look["eye"], strength=1.5, coat=1)
    parts = [surface("Mask", mask, (-.42, -.56, -.62), (.42, .44, .74), bone),
             surface("Lids", lids, (-.30, -.42, .08), (.30, -.08, .36), night),
             surface("Blades", blades(True), (-1.05, -.6, -.5), (1.05, 1.0, 1.45), jade, 190),
             surface("Under", blades(False), (-1.05, -.6, -.5), (1.05, 1.0, 1.45), night, 190),
             surface("Neck", neck, (-.62, -.2, -1.2), (.62, .4, -.1), rib, 130)]
    ends = [(side * eye_at[0], eye_at[1], eye_at[2], side * math.radians(eye_turn[1]), (.104, .072, .050), eye) for side in (-1, 1)]
    for x, y, z, turn, size, mat in ends + [(0, -.25, -.17, 0, (.045, .055, .19), light)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(x, y, z), scale=size, rotation=(0, turn, 0))
        bpy.ops.object.shade_smooth()
        bpy.context.object.data.materials.append(mat)
        parts.append(bpy.context.object)
    body = surface("Collar", collar, (-1.2, -.5, -1.4), (1.2, .7, -.4), jade, 130)
    return parts, [body]


def ozuun(look, mouth, blink):
    """Cut stones that hold the shape of a face without touching. They part along the cuts to speak."""
    import bmesh
    part = .012 + .030 * mouth
    stone = paint("Stone", (.105, .040, .135), .16, second=(.035, .014, .050), scale=3.2, coat=1, bump=.02)
    dark = paint("Dark", (.016, .010, .022), .07, coat=1)
    raw = paint("Raw", (.36, .15, .46), .22, second=(.62, .34, .74), scale=14, coat=.6)
    inlay = paint("Inlay", (.72, .68, .74), .22, 1.)
    light = paint("Light", (.02, .004, .03), .4, glow=look["eye"], strength=(.5, 1.1, 1.9, 2.8)[mouth])
    lens = paint("Lens", (.03, .005, .05), .03, glow=look["eye"], strength=.25 if blink else 3., coat=1)
    parts = []

    def gem(points, mat, shift=(0, 0, 0), mirrored=True, edge=True):
        for side in (1, -1) if mirrored else (1,):
            bm = bmesh.new()
            for x, y, z in points:
                bm.verts.new(((x + shift[0]) * side * .9, y + shift[1], (z + shift[2]) * .88 - .04))
            bmesh.ops.convex_hull(bm, input=bm.verts)
            bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            mesh = bpy.data.meshes.new("Gem")
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(mat)
            obj = bpy.data.objects.new("Gem", mesh)
            bpy.context.collection.objects.link(obj)
            bevel = obj.modifiers.new("Edge", "BEVEL")
            bevel.width, bevel.segments = .008, 1
            parts.append(obj)
            if edge:  # A thin line of metal just inside each large facet.
                for face in mesh.polygons:
                    if face.area < .022:
                        continue
                    rim, n = [mesh.vertices[i].co for i in face.vertices], face.normal
                    for shrink, width in ((.80, .0045), (.62, .003)):
                        loop = [face.center + (c - face.center) * shrink + n * .002 for c in rim]
                        curve = bpy.data.curves.new("Inlay", "CURVE")
                        curve.dimensions, curve.bevel_depth = "3D", width
                        line = curve.splines.new("POLY")
                        line.points.add(len(loop) - 1)
                        line.use_cyclic_u = True
                        for point, co in zip(line.points, loop):
                            point.co = (*co, 1)
                        curve.materials.append(inlay)
                        rope = bpy.data.objects.new("Inlay", curve)
                        bpy.context.collection.objects.link(rope)
                        parts.append(rope)

    # Brow, two cheeks, jaw and a stepped crown around one lens.
    gem([(.00, -.50, .42), (.40, -.20, .40), (.34, .30, .52), (.00, .34, .56), (.00, -.20, .80), (.20, .05, .82), (.00, -.44, .33), (.36, -.16, .34)], stone, (part * .5, 0, part * .7))
    gem([(.05, -.50, .24), (.38, -.20, .28), (.40, .20, .26), (.08, -.40, -.12), (.30, -.10, -.22), (.30, .25, -.10), (.13, -.46, .06), (.05, -.10, .2)], stone, (part, -.2 * part, 0))
    gem([(.00, -.46, -.20), (.22, -.22, -.26), (.20, .12, -.24), (.00, -.34, -.56), (.07, -.12, -.58), (.00, .12, -.26)], dark, (0, 0, -part * 1.4))
    gem([(.00, -.14, .88), (.17, .02, .88), (.00, .22, .88), (.00, .02, 1.26)], raw, (0, 0, part), edge=False)
    for i, (x, z, size) in enumerate(((.52, .36, .17), (.56, .02, .13), (.48, -.28, .10))):
        drift = .02 * i + part * .9
        gem([(x, -.16, z + size), (x + size * .45, -.02, z), (x, .14, z), (x - size * .3, -.02, z), (x, -.16, z - size * 1.5), (x + .01, -.22, z)], (dark, raw, stone)[i], (drift, 0, 0), edge=False)
    # Light deep in the gaps.
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, location=(0, .10, .10), scale=(.13, .16, .40))
    bpy.context.object.data.materials.append(light)
    parts.append(bpy.context.object)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, location=(0, -.40, .265), scale=(.088, .08, .022 if blink else .075))
    bpy.context.object.data.materials.append(lens)
    parts.append(bpy.context.object)

    head = len(parts)
    gem([(.10, -.14, -.80), (.10, .24, -.80), (.52, -.22, -.90), (.86, .10, -.94), (.50, .36, -.86), (.10, -.30, -1.4), (.90, -.10, -1.4), (.60, .40, -1.4)], stone, (.03, 0, 0))
    gem([(.00, -.12, -.68), (.08, -.02, -.68), (.00, .10, -.68), (.00, -.14, -1.1), (.09, -.02, -1.1), (.0, .12, -1.1)], raw, edge=False)
    return parts[:head], parts[head:]


def lamp(name, at, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.size = energy, color, size
    obj = bpy.data.objects.new(name, data)
    obj.location = at
    bpy.context.collection.objects.link(obj)
    direction = -obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def stage(hostile, glow):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            break
        except TypeError:
            continue
    prefs.get_devices()
    for device in prefs.devices:
        device.use = True
    scene.cycles.device = "GPU"
    scene.cycles.samples = int(os.environ.get("SF_SAMPLES", "48"))
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = CELL
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Bridge")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.010, .016, .028, 1)
    key = (1., .78, .62) if hostile else (.80, .92, 1.)
    lamp("Key", (-1.6, -2.3, 1.5), 105, key, 1.1)
    lamp("Fill", (1.9, -1.7, .1), 26, glow, 1.6)
    lamp("Rim", (1.5, 1.7, 1.5), 210, glow, .8)
    lamp("RimB", (-1.8, 1.5, .6), 110, (.35, .55, 1.) if not hostile else (1., .25, .12), .8)
    # A soft lit wall behind the speaker, with a few bridge lights.
    wall = paint("Wall", (.012, .018, .028), .6, .2)
    bpy.ops.mesh.primitive_plane_add(size=9, location=(0, 2.6, 0), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(wall)
    strip = paint("Strip", (0, 0, 0), .5, glow=glow, strength=3.)
    for x, z, length in ((-1.25, .55, .50), (1.20, .15, .75), (-1.05, -.45, .22), (1.45, .95, .16)):
        bpy.ops.mesh.primitive_cube_add(location=(x, 2.4, z), scale=(.035, .02, length))
        bpy.context.object.data.materials.append(strip)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.location = (.42, -3.5, .16)
    camera.data.lens = 72
    camera.rotation_euler = (math.radians(89.3), 0, math.radians(6.8))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera


def render(name):
    friendly = name in KATURI
    look = {**KATURI, **TERRAN, **ALIEN}[name]
    build = katuri if friendly else terran if name in TERRAN else syrrith if name == "Ysil" else ozuun
    poses = int(os.environ.get("SF_POSES", POSES))
    sheet = np.zeros((CELL * ROWS, CELL * poses, 4), np.float32)
    for row in range(ROWS):
        mouth, blink = (row, False) if row < 4 else (0, True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        stage(name in TERRAN, look["visor"] if name in TERRAN else look["eye"])
        parts, _ = build(look, mouth, blink)
        pivot = bpy.data.objects.new("Neck", None)
        pivot.location = (0, .12, -.45)
        bpy.context.collection.objects.link(pivot)
        bpy.context.view_layer.update()
        for part in parts:
            part.parent = pivot
            part.matrix_parent_inverse = pivot.matrix_world.inverted()
        for pose in range(poses):
            turn = 2 * math.pi * pose / POSES
            pivot.rotation_euler = (math.radians(2.1 * math.sin(turn + .7)), math.radians(1.5 * math.cos(turn)),
                                    math.radians(4.2 * math.sin(turn)))
            path = ROOT / "build" / "portraits" / f"{name}_{row}_{pose}.png"
            bpy.context.scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(str(path))
            pixels = np.empty(CELL * CELL * 4, np.float32)
            image.pixels.foreach_get(pixels)
            top = (ROWS - 1 - row) * CELL
            sheet[top:top + CELL, pose * CELL:(pose + 1) * CELL] = pixels.reshape(CELL, CELL, 4)
            bpy.data.images.remove(image)
    OUT.mkdir(parents=True, exist_ok=True)
    image = bpy.data.images.new(name, CELL * poses, CELL * ROWS)
    image.pixels.foreach_set(sheet.ravel())
    image.filepath_raw = str(OUT / f"T_Comms_{name}.png")
    image.file_format = "PNG"
    image.save()
    print(f"Rendered T_Comms_{name}")


for speaker in sys.argv[sys.argv.index("--") + 1:] or [*KATURI, *TERRAN, *ALIEN]:
    render(speaker)
