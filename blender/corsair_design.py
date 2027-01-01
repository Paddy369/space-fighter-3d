"""Terran Corsair: a broad strike fighter with a domed bow and two blue-ribbed engine pods.

Port half in metres, +X forward, +Z up. Core drives sit at Y 1.81, pod drives at Y 5.46.
"""

from math import cos, sin, tau

from hardsurface import Body, Frame, Kit, facet, flat, ngon, rect, rounded, vec

POD, DRIVE_Z = 5.46, -.54
BOW = Body({3.7: (3.75, 1.30, -1.35, -.05, 4.5, 3.6), 6.2: (3.80, 1.30, -1.35, -.05, 4.2, 3.4), 7.6: (3.45, 1.18, -1.28, -.08, 3.4, 3.), 8.8: (2.60, .92, -1.08, -.12, 2.8, 2.7),
            9.5: (1.80, .66, -.90, -.16, 2.5, 2.5), 9.9: (1.15, .42, -.72, -.18, 2.4, 2.4)})
GOLD = ("shade", "light", "light")


def bow(k):
    k.prefix = "Bow_"
    k.core(BOW, 3.75, 9.84, .05)
    k.cover(BOW, 3.72, 9.9, 0., .52, size=(1.5, 1.1), tints=GOLD, decals=(
        ("hatch", 4.9, .07, 1.3, 1.1, .12), ("slots", 6.1, .22, 5, .34, .14), ("field", 4.5, .245, .5, .18, "light"), ("mark", 5.5, .11, .22, .05, "slate"), ("slots", 8.9, .10, 4, .3, .14), ("field", 9.1, .24, .35, .22, "shade")))
    k.cover(BOW, 3.72, 9.9, .52, 1., mat="hull_iron", name="Belly", size=(1.6, 1.2), decals=(("slots", 5.2, .86, 9, 1.2, .7),))
    # Name band owns its texture on each side.
    k.sheet(BOW, 4.0, 5.9, .262, .318, .0155, .002, "hull_skin", "Name", base=0., unique=True, far=False, decals=(("text", 4.95, .290, .24, "FLEET T-04"),))
    # Teal window lies across the brow in a slim armoured frame.
    half = BOW.t_of(7.0, y=1.75)
    k.sheet(BOW, [(0, 6.55), (half * .72, 6.55), (half, 6.85)], [(0, 7.55), (half * .72, 7.55), (half, 7.15)], 0., half, .03, .004, "glass", "Glass", base=.05, tint=(.02, .20, .22), decals=(("hud", 6.9, .04, .22, .16), ("hud", 7.1, .10, .2, .12)))
    k.band(BOW, [(6.50, 0), (6.50, half * .74), (6.80, half * 1.05), (7.20, half * 1.05), (7.60, half * .74), (7.60, 0)], .13, .055, .05, "hull_skin", "Frame")
    for t in (half * .36, half * .72):
        k.band(BOW, [(6.52, t), (7.05, t * .94), (7.58, t)], .06, .05, .03, "frame", "Mullion")
    # Broad brow plate wraps over the prow.
    k.sheet(BOW, 8.05, 9.88, 0., .18, .07, .018, "hull_skin", "Brow", base=.02, rimline=.07, seams=(((8.95, 0), (8.95, .18)), ((8.05, .09), (8.95, .09), (9.1, .07), (9.88, .07))), decals=(("field", 8.5, .05, .3, .26, "amber"), ("slots", 9.3, .04, 4, .3, .14), ("hatch", 8.45, .135, .4, .28, .04), ("mark", 9.4, .12, .2, .04, "slate")))
    for x, t, mat in ((6.45, .245, "hull_cobalt"), (5.85, .345, "hull_cobalt"), (7.85, .25, "hull_iron"), (7.5, .36, "hull_iron")):
        g = BOW.frame(x, t, .012)
        k.pod(g, 0, 0, .36, .30, .05, .018, mat, .07)
        k.pod(g.moved(0, 0, .05), 0, 0, .18, .16, .015, .004, "black", .03, far=False)
    for x, t, c in ((4.1, .335, "lamp_green"), (5.3, .36, "lamp_green"), (5.9, .385, "lamp_red"), (8.1, .29, "lamp_green"), (8.9, .32, "lamp_amber"), (4.3, .10, "lamp_green")):
        k.lamp(BOW.frame(x, t, .012), 0, 0, .18 if t > .33 else .1, .06, .01, c)
    for x, t in ((8.6, .36),):
        g = BOW.frame(x, t)
        k.lathe(g.o, vec(.75, .55, .25), [(0, 0), (0, .15), (.06, .17), (.12, .17), (.14, .11), (.30, .11), (.32, .07), (.62, .055), (.63, .03), (.5, 0)], "steel", "Gun", 20)
    k.lathe((9.68, 0, -.35), (1, 0, 0), [(0, 0), (0, .36), (.18, .36), (.22, .31), (.30, .29), (.32, .22), (.32, .15), (.2, .13), (.2, 0)], "hull_iron", "Muzzle", 32)
    k.lathe((9.9, 0, -.35), (1, 0, 0), [(0, 0), (0, .12), (.04, .09), (.05, 0)], "lamp_blue", "Emitter", 20)
    f = Frame((9.9, 0, -.2), (0, 1, 0), (1, 0, 0))
    k.panel(f, [f.local(BOW.at(9.9, i / 14)) for i in range(15)], "gun", (2, 2), busy=.3)
    f = Frame((3.7, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(f, [f.local(BOW.at(3.7, i / 16)) for i in range(17)], "hull_iron", (1.2, .9))


def neck(k):
    """Dark trunk of hose stacks and frames behind the bow."""
    k.prefix = "Neck_"
    k.box((2.0, 0, -.9), (3.75, 2.5, .72), .0, "under", "Trunk")
    f = Frame((3.15, 1.2, .72), (1, 0, 0), (0, 0, 1))
    k.clutter(f, rect(0, 0, .9, 2.3), 30, z=(.05, .28), size=(.08, .34))
    for y in (.35, .95, 1.6, 2.15):
        for i in range(3):
            k.tube(((2.75 + i * .2, y - .22, .7), (2.75 + i * .2, y - .16, 1.02), (2.75 + i * .2, y + .16, 1.02), (2.75 + i * .2, y + .22, .7)), .060, ("pipe", "gun", "steel")[i], "Hoop", 8, .12)
    for z in (-.5, 0, .45):
        k.tube(((2.3, 2.62, z), (3.0, 2.70, z), (3.75, 2.62, z)), .085, "pipe" if z else "copper", "Line", 10, .2)
    k.lathe((2.9, 3.35, -.1), (1, 0, 0), [(0, 0), (0, .34), (.1, .38), (.24, .38), (.26, .30), (.6, .30), (.62, .36), (.8, .36), (.82, 0)], "hull_cobalt", "Coupler", 28)
    k.box((2.6, 2.3, -.5), (3.9, 4.4, .3), .05, "gun", "Arm")


def block(k):
    """Engine block carrying one long raised deck."""
    k.prefix = "Block_"
    sec = lambda x: [(x, 0, 1.02), (x, 2.85, 1.02), (x, 3.25, .66), (x, 3.25, -.85), (x, 2.75, -1.35), (x, 0, -1.35)]
    k.facets([sec(-7.7), sec(2.25)], mats={4: "hull_iron"}, size=(1.7, .9), tints=GOLD, decals={
        1: tuple(("field", x, .84, 1.1, .2, "amber") for x in (-6.2, -3.4, -1.1)) + (("slots", -4.8, .84, 3, .2, .2),), 2: (("slots", 0, -.1, 7, .8, .5), ("hatch", -5., 0, 1.4, .8, .1))})
    for x in (-4.9, -4.3, .6):
        k.facets([[(x + d, 2.55, 1.05), (x + d, 2.87, 1.05), (x + d, 3.28, .68), (x + d, 3.28, .1)] for d in (0, .30)], (0, 1, 2), mat="hull_bronze", core=None, middle=vec(-2, 0, 0), h=.03, base=.06, size=(2, 2), busy=.4)
    z = 1.78
    plan = [(-7.35, 0), (3.05, 0), (3.05, 1.55), (2.55, 2.30), (-7.35, 2.42)]
    k.slab(plan, 1.0, z, .14, skip=(0,), size=(1.9, 1.15), belly=False, tints=GOLD, decals=(
        ("hatch", 1.2, .8, 1.7, 1.3, .2), ("field", -3.6, 1.6, .5, .28, "light"), ("mark", -4.0, .9, .34, .07, "slate"), ("mark", .7, 1.5, .34, .07, "slate"), ("mark", -1.6, .5, .34, .07, "slate"),
        ("field", -2.2, 1.85, .34, .28, "amber"), ("field", 1.9, 1.6, .22, .22, "red"), ("slots", -5.95, .1, 6, .34, 1.1), ("slots", -1.05, .1, 6, .34, 1.1), ("slots", 2.4, 1.1, 4, .2, .5), ("field", -5.6, 1.9, .3, .3, "amber")))
    f = Frame((0, 0, z), (1, 0, 0), (0, 0, 1))
    # Lit service hatches on the centre line.
    for x in (-5.0, -.2):
        k.slab([(x - .62, 0), (x + .62, 0), (x + .62, .46), (x + .46, .62), (x - .46, .62), (x - .62, .46)], z - .02, z + .09, .05, "hull_bronze", skip=(0,), size=(3, 3), busy=0, belly=False, name="Hatch")
        k.slab([(x - .44, 0), (x + .44, 0), (x + .44, .32), (x + .32, .44), (x - .32, .44), (x - .44, .32)], z + .05, z + .12, .03, "hull_amber", skip=(0,), size=(3, 3), busy=0, belly=False, name="Lid")
        k.strip(Frame((x, 0, z + .134), (1, 0, 0), (0, 0, 1)), [(-.34, .02), (-.34, .25), (-.25, .34), (.25, .34), (.34, .25), (.34, .02)], .05, .008, "lamp_amber", "LidGlow", c=.003, base=.0)
        for u in (.78, .98):
            k.pod(f, x + u, .22, .14, .5, .03, .01, "hull_bronze", .03)
    for x, y, c in ((-6.3, 1.9, "lamp_green"), (-2.9, 2.0, "lamp_green"), (-1.4, 1.5, "lamp_green"), (1.95, 1.95, "lamp_amber")):
        k.lamp(f, x, y, .09, .09, .018, c)
    for x in (-3.1, .9):
        k.pod(f, x, 1.86, .34, .30, .04, .012, "hull_bronze", .05)
    # Open equipment bay under the deck lip.
    g = Frame((3.05, .8, 1.38), (0, 1, 0), (1, 0, 0))
    k.pod(g, 0, 0, 1.4, .46, .02, .006, "black", .05)
    for i in range(5):
        k.pod(g, -.56 + i * .28, 0, .20, .36, .09, .025, "hull_iron" if i % 2 else "gun", .03)
    for y in (.5, 1.4, 2.3):
        k.vent(Frame((2.25, y, .2), (0, 1, 0), (1, 0, 0)), 0, 0, .6, .5, 5)
    g = Frame((-7.7, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(p) for p in sec(-7.7)], "hull_iron", (1., .8))
    k.clutter(g.moved(0, 0, .01), rect(g.local((0, 1.6, 0))[0], 0, 2.8, 2.0), 20, z=(.05, .2), size=(.1, .4))


def pod(k):
    k.prefix = "Pod_"
    sec = lambda x, s=1., dz=0., out=0.: [(x, POD + y * s + out, z * (.5 + .5 * s) + dz) for y, z in ((-.95, .86), (.72, .86), (1.28, .36), (1.28, -1.18), (.85, -1.58), (-.95, -1.58), (-1.28, -1.25), (-1.28, .52))]
    mid = vec(0, POD, -.35)
    rows = [sec(-8.75), sec(4.9), sec(7.3, .78, -.05, -.18)]
    k.facets(rows, closed=True, middle=mid, size=(1.8, .9), tints=GOLD, decals={0: (
        ("field", 5.0, 5.0, .2, .6, "solar"), ("slots", -8.2, 5.1, 4, .5, .2), ("hatch", 6.2, 5.1, .6, .5, .07), ("mark", -7.2, 5.9, .2, .2, "red"), ("mark", -1, 4.75, .2, .05, "red"), ("mark", 2, 4.75, .2, .05, "red"), ("print", -4., 4.8, .4, .07)),
        2: (("hatch", -7.9, -.5, .8, .7, .09), ("hatch", 6.1, -.5, .9, .6, .08), ("mark", 4.6, -.9, .2, .05, "red"))})
    for x, row, s in ((-8.75, rows[0], -1), (7.3, rows[2], 1)):
        g = Frame((x, POD, -.3), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(p) for p in row], "hull_iron", (1., .9))
        if s > 0:
            k.clutter(g, rect(0, 0, 1.4, 1.3), 10, z=(.03, .12))
    f, _ = flat(-8.75, 4.9, POD - .95, POD + .72, .86)
    at = lambda x, y: f.local((x, y, .86))
    # Open conduit slot beside the blue radiator armour.
    u, v = at(-1.6, 5.12)
    k.pod(f, u, v, 8.6, .24, .016, .004, "black", .04)
    for i, dv in enumerate((-.06, .05)):
        k.rod(f.at(u - 4.2, v + dv, .03), f.at(u + 4.2, v + dv, .03), .045, ("pipe", "gun")[i], "Conduit", 8)
    for x in (-5., -3.2, -1.4, .4, 2.0):
        k.pod(f, *at(x, 5.12), .16, .28, .07, .02, "hull_iron", .03)
    wrap = lambda x, g, y0=5.36, low=-.35: [(x, y0, .87 + g), (x, POD + .72 + g * .45, .87 + g), (x, POD + 1.28 + g, .36 + g * .45), (x, POD + 1.28 + g, low)]
    k.facets([wrap(-6.9, .05), wrap(3.7, .05)], (0, 1, 2), middle=mid, mat="hull_cobalt", core=None, h=.02, base=.08, size=(1.325, .8), busy=.8, jog=0.)
    for i in range(7):
        x = -6.25 + i * 1.45
        k.facets([wrap(x, .15, 5.52, -.55), wrap(x + .42, .15, 5.52, -.55)], (0, 1, 2), middle=mid, mat="hull_cobalt", core=None, h=.02, base=.14, size=(3, 3), busy=0)
        if i < 6:
            g = Frame((x + .93, POD + 1.29, -.72), (1, 0, 0), (0, 1, 0))
            k.pod(g, 0, 0, .62, .46, .05, .015, "hull_iron", .05)
            k.pod(g.moved(0, 0, .05), 0, 0, .46, .30, .02, .006, "black", .04, far=False)
    k.plate(f.moved(*at(4.35, 5.55)), rect(0, 0, .82, .86), .019, .003, "hull_skin", "Flag", unique=True, flag=True)
    for x, y, c in ((-7.6, 5.0, "lamp_green"), (3.9, 4.85, "lamp_red"), (4.6, 4.8, "lamp_amber"), (-8.3, 5.9, "lamp_amber"), (3.55, 5.02, "lamp_green")):
        k.lamp(f, *at(x, y), .18, .08, .018, c)
    for x, z, c in ((-8.2, .1, "lamp_red"), (-6.9, -.8, "lamp_blue"), (4.2, -.2, "lamp_blue"), (4.5, -1.0, "lamp_red")):
        k.lamp(Frame((x, POD + 1.28, z), (1, 0, 0), (0, 1, 0)), 0, 0, .12, .06, .018, c)
    k.facets([[(x, POD + y, z) for y, z in ((-1.0, .90), (.76, .90), (1.33, .38), (1.33, -1.2))] for x in (-8.72, -8.35)], (0, 1, 2), middle=mid, mat="hull_bronze", core=None, h=.02, size=(2, 2), busy=.5)
    # Forward tubes and a small cheek gun.
    k.lathe((6.9, POD + .42, -.45), (1, 0, 0), [(0, 0), (0, .42), (.3, .42), (.34, .47), (.50, .47), (.54, .42), (.82, .42), (.86, .46), (1.0, .46), (1.04, .40), (1.04, .30), (.7, .27), (.7, 0)], "hull_bronze", "Tube", 36)
    k.box((3.9, POD + 1.2, -1.35), (4.7, POD + 1.46, -1.0), .03, "hull_iron", "Mount", cut=.05)
    k.rod((4.5, POD + 1.36, -1.18), (6.0, POD + 1.36, -1.18), .045, "steel", "Barrel", 10)
    k.fluted((-10., POD, DRIVE_Z), .56, 1.05)
    k.box((-7.4, 3.1, -.7), (1.6, 4.4, .1), .0, "under", "Wing")
    for x in (-6.2, -3.6, -1.0, 1.2):
        k.box((x - .35, 3.1, -.9), (x + .35, 4.3, .32), .06, "gun", "Pylon", cut=.08)
        k.rod((x, 3.2, .42), (x, 4.25, .42), .08, "pipe", "Feed", 10)


def drives(k):
    k.prefix = "Drive_"
    k.fluted((-10., 1.81, DRIVE_Z), .72, 1.15, petals=20)
    k.lathe((-9.42, 1.81, DRIVE_Z), (1, 0, 0), [(0, .74), (0, .80), (.03, .82), (.36, .82), (.39, .80), (.39, .74)], "hull_cobalt", "Collar", 44, closed=True)


def build():
    k = Kit(seed=2024, g=1.3)
    for section in (bow, neck, block, pod, drives):
        section(k)
    return k.finish()


SOCKETS = (("Weapon_Spinal", (10.12, 0, -.35), 0.), ("Engine_Core_L", (-10.08, 1.81, DRIVE_Z), 180.), ("Engine_Core_R", (-10.08, -1.81, DRIVE_Z), 180.),
           ("Engine_Wing_L", (-10.08, POD, DRIVE_Z), 180.), ("Engine_Wing_R", (-10.08, -POD, DRIVE_Z), 180.))
COLLISION = (((-9.5, -3.3, -1.4), (9.9, 3.3, 1.8), .8), ((-9.8, 4.1, -1.6), (7.6, 6.8, 1.), .4), ((-9.8, -6.8, -1.6), (7.6, -4.1, 1.), .4))
LIVERY = {"soot": ((-8.6, -9.8, .6, .6, .25),), "rust": .3}
SHOTS = {"concept": ((2.4, -9.5, 26.5), (0, -.2, 0), 40), "nose": ((14., -7., 8.), (5., 0, 0), 42), "tail": ((-15., 8., 7.5), (-6., 1.6, 0), 42), "pod": ((6., 14., 7.), (.5, 4., 0), 38)}
