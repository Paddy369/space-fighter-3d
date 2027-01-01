"""Terran Halberd: a torpedo cruiser with a lifting-body hull, dark swept wings and plum twin-gun pods.

Port half in metres, +X forward, +Z up. Main drives sit at Y 5.86, inner drives at Y 1.95, gun pods at Y 12.58.
"""

from math import cos, pi, radians, sin, tau

from hardsurface import Body, Frame, Kit, rect, rounded, vec

DRIVES, GUN = (5.86, 1.95, -1.5), (12.58, 2.05)
HULL = Body({-19.: (8.7, 3.3, -3.9, -.5, 4.6, 3.8), -6: (9.1, 3.5, -4.0, -.5, 4.2, 3.6), 6.: (8.9, 3.4, -3.8, -.5, 3.6, 3.2), 14.: (7.6, 2.9, -3.3, -.5, 3., 2.8), 21.: (5.4, 2.0, -2.6, -.5, 2.6, 2.5),
             26.: (3.1, .9, -1.8, -.5, 2.3, 2.3), 28.4: (1.3, .1, -1.1, -.5, 2.1, 2.1), 28.85: (.6, -.2, -.8, -.5, 2., 2.)})
WORN = ("shade", "light", "light")


def hull(k):
    k.prefix = "Hull_"
    k.core(HULL, -18.9, 27.4, .24)
    k.cover(HULL, -19., 28.85, 0., .55, size=(3.6, 2.2), h=.05, c=.02, tints=WORN, decals=(
        ("field", 9.5, .20, 2.4, 1.2, "slate"), ("field", 11.2, .22, 1.2, 1.2, "red"), ("field", -9., .07, 1.6, 1.2, "slate"), ("hatch", 2., .30, 2.2, 1.4, .2), ("hatch", -5., .15, 3.0, 2.2, .3), ("slots", 5., .10, 6, 1.2, .5),
        ("slots", 14.5, .12, 6, 1.2, .5), ("flag", -15.1, .24, 2.1, 1.8), ("hatch", 15.8, .24, 1.6, 1.2, .2), ("print", -2, .31, 2, .3), ("mark", 22.5, .13, .5, .5, "dark"), ("slots", 21., .22, 5, 1., .4)))
    k.cover(HULL, -19., 28.85, .55, 1., "hull_iron", (4.2, 2.6), h=.05, c=.02, name="Belly", decals=(("slots", 0, .86, 11, 3.5, 2.), ("hatch", -10, .85, 4, 3, .4), ("hatch", 9, .88, 3, 2, .3)))
    # Overlapping shoulder collars.
    for x, w in ((-18.9, 2.6), (1.6, 3.0)):
        k.sheet(HULL, x, x + w, 0., .55, .22, .07, "hull_skin", "Collar", base=.08, rimline=.18, seams=(((x, .2), (x + w, .2)), ((x, .38), (x + w, .38))))
    f = Frame((28.85, 0, -.5), (0, 1, 0), (1, 0, 0))
    k.panel(f, [f.local(HULL.at(28.85, i / 12)) for i in range(13)], "gun", (9, 9), busy=0)
    k.lathe((28.7, 0, -.5), (1, 0, 0), [(0, 0), (0, .5), (.18, .46), (.28, .25), (.30, 0)], "steel", "Radome", 28)
    # Lit ports and oval vents follow the concept rows.
    for i in range(4):
        x = -12.2 + i * 2.2
        g = HULL.frame(x, HULL.t_of(x, y=6.5), .05)
        k.flood(g, 0, 0, .46)
        k.pod(g, 0, 1.0 if g.v[1] > 0 else -1.0, .34, .44, .14, .04, "hull_iron", .08)
    for x, y in ((6.2, 5.6), (10.6, 5.9)):
        k.vent(HULL.frame(x, HULL.t_of(x, y=y), .05), 0, 0, 2.1, .9, 7, z=.06)
    for x, t, c in ((24.0, .30, "lamp_green"), (24.9, .36, "lamp_green"), (3.1, .34, "lamp_amber"), (-17.5, .36, "lamp_red"), (19.5, .33, "lamp_white")):
        k.lamp(HULL.frame(x, t, .06), 0, 0, .55, .22, .06, c)
    k.pod(HULL.frame(12.5, HULL.t_of(12.5, y=6.6), .05), 0, 0, 3.8, .9, .35, .12, "hull_iron", .2)


def dorsal(k):
    """Vented engine house aft and the command blister ahead of it."""
    k.prefix = "House_"
    k.slab([(-25.2, 0), (-18.8, 0), (-18.8, 3.5), (-24.2, 3.5), (-25.2, 2.5)], 1.5, 4.55, .5, skip=(0,), size=(2.8, 2.), h=.05, c=.02, belly=False, name="Aft", tints=WORN, decals=(("hatch", -22., 1.4, 3.4, 2., .3),))
    k.slab([(-19., 0), (-6.6, 0), (-6.6, 1.1), (-9.4, 3.6), (-11.0, 4.3), (-19., 4.3)], 2.6, 5.2, .7, skip=(0,), size=(3., 2.), h=.05, c=.02, belly=False, name="Mid", tints=WORN, decals=(("hatch", -9.3, 1.2, 2.2, 1.3, .2), ("field", -17.5, 2.6, 1.2, .8, "slate")))
    f = Frame((0, 0, 5.25), (1, 0, 0), (0, 0, 1))
    k.vent(f, -14.2, 1.35, 2.9, 1.1, 8, z=.08)
    k.vent(f, -14.2, 3.05, 2.1, .7, 7, z=.08)
    for i in range(5):
        k.pod(HULL.frame(-5.6, HULL.t_of(-5.6, y=.3 + i * .32), .05), 0, 0, 1.1, .16, .12, .04, "gun", .03, far=False)
    for x, y, c in ((-7.8, .6, "lamp_green"), (-18.3, 3.8, "lamp_red")):
        k.lamp(f, x, y, .4, .2, .05, c)
    k.prefix = "Bridge_"
    z = lambda x, y: HULL.at(x, HULL.t_of(x, y=y))[2]
    rows = [[(x, 0, h), (x, w, h), (x, b, z(x, b) - .2), (x, b, z(x, b) - .7), (x, 0, z(x, b) - .7)] for x, w, b, h in ((6.0, 1.2, 2.5, 3.8), (8.8, 1.7, 2.9, 4.55), (10.2, 1.7, 2.9, 4.6))]
    k.facets(rows, (0, 1, 2), middle=vec(9, 0, 2), size=(2.2, 1.4), h=.05, c=.02, core="gun", tints=WORN, decals={0: (("slots", 7.6, .6, 4, .5, .5),)})
    nose = [[(x, 0, h), (x, w, h), (x, b, z(x, b) - .2), (x, b, z(x, b) - .7), (x, 0, z(x, b) - .7)] for x, w, b, h in ((15.2, 1.25, 2.35, 3.75), (20.6, .7, 1.2, 2.45))]
    k.facets(nose, (0, 1, 2), middle=vec(17, 0, 1), size=(2.2, 1.4), h=.05, c=.02, core="gun", tints=WORN, decals={0: (("hatch", 17.2, .55, 1.6, .7, .15),)})
    n = {"a0": vec(10.3, 0, 4.75), "a1": vec(10.3, 1.5, 4.7), "b1": vec(10.5, 2.75, z(10.5, 2.75) + .15), "m0": vec(12., 0, 4.95), "m1": vec(12.1, 1.15, 4.85), "c1": vec(13., 2.6, z(13, 2.6) + .12),
         "d1": vec(15.2, 1.25, 3.85), "d2": vec(15.2, 2.3, z(15.2, 2.3) + .1), "d0": vec(15.2, 0, 3.95)}
    k.canopy(n, [("a0", "a1", "m1", "m0"), ("a1", "b1", "c1", "m1"), ("m0", "m1", "d1", "d0"), ("m1", "c1", "d2", "d1")], vec(12.8, 0, 2), .16, h=.08)
    k.vent(HULL.frame(21.9, .10, .05), 0, 0, 1.2, .7, 6, across=False, z=.06)


def wing(k):
    k.prefix = "Wing_"
    plan = [(-24.6, 7.), (-3., 7.), (-3.0, 10.2), (-4.0, 11.6), (-15.8, 18.4), (-20.9, 18.9), (-21.9, 18.3), (-23.2, 10.5)]
    k.slab(plan, -1.5, -.15, .30, "hull_iron", size=(3.4, 2.2), h=.05, c=.02, tints=("shade", "slate", "light"), decals=(
        ("slots", -20.6, 11., 6, 2., 1.), ("slots", -18.2, 11.2, 5, 1.2, .8), ("field", -12., 12.8, 1.4, .8, "slate"), ("hatch", -16., 14.5, 2.2, 1.6, .2), ("field", -6.2, 9.2, .8, .6, "red"), ("field", -10., 11., 2., 1.2, "light"), ("print", -17, 16.5, 1.6, .25)))
    f = Frame((0, 0, -.1), (1, 0, 0), (0, 0, 1))
    k.strip(f, [(-4.3, 11.4), (-15.9, 18.0), (-20.8, 18.5)], .55, .16, "hull_slate", "Leading", c=.05)
    for i in range(4):
        x = -15.8 + i * 1.9
        k.slab([(x, 7.9), (x + .85, 7.9), (x + .85, 11.3), (x, 11.3)], -.3, .8, .22, "hull_skin", size=(5, 5), busy=0, h=.03, c=.01, belly=False, name="Louvre")
        k.pod(Frame((x + .425, 9.7, .835), (1, 0, 0), (0, 0, 1)), 0, 0, .34, 2.6, .03, .01, "black", .1)
    for x, y, c in ((-20., 13.5, "lamp_blue"), (-13.5, 14., "lamp_blue"), (-4.1, 9., "lamp_red"), (-20.9, 18., "lamp_green")):
        k.lamp(f, x, y, .5, .3, .07, c)
    # Plum booster pods on the trailing edge.
    for y, x in ((12.4, -25.4), (16.3, -24.4)):
        o = vec(x, y, -.8)
        k.fluted(o, .95, .7, petals=16, bands=(), flute="hull_violet", n=36)
        k.lathe(o + vec(.9, 0, 0), (1, 0, 0), [(0, .96), (0, 1.22), (.12, 1.3), (1.1, 1.3), (1.22, 1.22), (1.22, .96)], "hull_violet", "Shroud", 40, closed=True)
        k.box(o + vec(1.9, -.7, -.5), o + vec(4.0, .7, .5), .06, "gun", "Root", cut=.15)
        for d in (-.4, 0, .4):
            k.rod(o + vec(1.9, d, .55), o + vec(3.6, d, .55), .10, "steel", "Feed", 10)


def guns(k):
    k.prefix = "Gun_"
    y, z = GUN
    k.slab([(3.5, 7.), (17., 6.), (17.2, 9.5), (4.5, 9.5)], -2.6, .2, .4, "hull_iron", size=(3, 2), h=.05, c=.02, name="Root")
    corner = lambda cx, cy, r, a0: [(cx + r * cos(radians(a0 + a)), cy + r * sin(radians(a0 + a))) for a in (0, 30, 60, 90)]
    k.slab([(4., 8.4), (15.5, 8.4)] + corner(13.5, 13.3, 2.4, 0) + corner(6.2, 13.3, 2.6, 90), -2.3, 1.0, .5, "hull_violet", size=(3.2, 2.2), h=.05, c=.02, name="Pod", tints=("shade",), decals=(("hatch", 13.4, 10.2, 2.4, 1.6, .25), ("slots", 5.6, 11.2, 4, .6, 1.2), ("print", 9.5, 9.1, 1.6, .24)))
    k.lathe((9.4, y, .95), (0, 0, 1), [(0, 0), (0, 2.3), (.2, 2.3), (.25, 2.15), (.32, 2.15), (.32, 0)], "hull_iron", "Ring", 44)
    k.slab([(6.4, 11.2), (12.2, 11.2), (13., 11.8), (13., 13.4), (12.2, 14.), (6.4, 14.), (5.8, 13.4), (5.8, 11.8)], 1.2, 2.75, .35, "hull_violet", size=(2.4, 1.5), h=.04, c=.015, name="Turret", tints=("shade",))
    f = Frame((0, 0, 2.8), (1, 0, 0), (0, 0, 1))
    k.pod(f, 7.4, y, 1.6, 1.5, .22, .07, "hull_iron", .15)
    k.pod(f, 10.2, y, 1.9, 1.3, .16, .05, "gun", .15)
    k.pod(f.moved(0, 0, .16), 10.2, y, 1.2, .7, .06, .02, "hull_iron", .1, far=False)
    for dy in (-.72, .72):
        k.lathe((12.7, y + dy, z), (1, 0, 0), [(0, 0), (0, .46), (.9, .46), (1., .36)] + [p for i in range(6) for p in ((1.1 + i * .42, .36), (1.16 + i * .42, .42), (1.32 + i * .42, .42), (1.38 + i * .42, .36))] + [(3.7, .24), (8.9, .22), (8.95, .34), (10.5, .34), (10.55, .28), (10.55, .17), (9.8, .15), (9.8, 0)], "gun", "Barrel", 24)
        k.rod((13.2, y + dy, z - .52), (17.6, y + dy, z - .40), .13, "steel", "Recoil", 12)
    k.lamp(Frame((4.0 - .05, 11.4, -.4), (0, 1, 0), (-1, 0, 0)), 0, 0, .5, .25, .05, "lamp_red")
    for x in (7., 9.5, 12.):
        k.vent(Frame((x, 15.9, -.6), (1, 0, 0), (0, 1, 0)), 0, 0, 1.6, .9, 6, z=.06)


def drives(k):
    k.prefix = "Drive_"
    big, small, z = DRIVES
    # Dark engine block.
    sec = lambda x, s: [(x, 0, 2.5 * s), (x, 6.3 * s, 2.5 * s), (x, 8.2 * s, 1. * s), (x, 8.2 * s, -2.6 * s), (x, 6.6 * s, -3.8 * s), (x, 0, -3.8 * s)]
    k.facets([sec(-25.4, .93), sec(-18.8, 1.)], mat="hull_iron", size=(3., 2.), h=.05, c=.02, tints=("shade", "light"), decals={0: (("hatch", -21.5, 5., 3., 1.6, .25), ("field", -23.8, 4.4, .8, .7, "red")), 1: (("hatch", -22, 7.2, 3, 1.4, .2),)})
    g = Frame((-25.4, 0, -.5), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(p) for p in sec(-25.4, .93)], "hull_iron", (3, 2), h=.05, c=.02)
    k.clutter(g.moved(0, 0, .05), rect(g.local((0, 3.9, 0))[0], 1.4, 1.6, 2.2), 12, z=(.1, .4), size=(.25, .9))
    k.fluted((-29., big, z), 1.75, .85, petals=24, bands=(), n=56)
    k.fluted((-28.4, small, z), 1.05, .85, petals=18, bands=(), n=44)
    for y, r, x in ((big, 1.95, -26.), (small, 1.3, -25.9)):
        k.lathe((x, y, z), (1, 0, 0), [(0, 0), (0, r), (.1, r + .1), (.5, r + .1), (.6, r), (.8, r), (.8, 0)], "hull_iron", "Mount", 48)
    for y in (4.,):
        k.rod((-27.4, y, z + 1.2), (-25.3, y, z + 1.2), .2, "pipe", "Ram", 12)
        k.rod((-27.4, y, z - 1.2), (-25.3, y, z - 1.2), .2, "pipe", "Ram", 12)


def build():
    k = Kit(seed=5800, g=3., tints=WORN)
    for section in (hull, dorsal, wing, guns, drives):
        section(k)
    return k.finish()


SOCKETS = tuple((f"{name}_{side}", (x, s * y, z), yaw) for name, x, y, z, yaw in (("Engine_Wing", -29.15, 5.86, -1.5, 180.), ("Engine_Inner", -28.5, 1.95, -1.5, 180.), ("Weapon_Pod", 23.6, *GUN, 0.)) for side, s in (("L", 1), ("R", -1)))
COLLISION = (((-28., -8.6, -3.9), (6., 8.6, 4.9), 2.), ((6., -7.4, -3.4), (28.5, 7.4, 3.2), 5.), ((-24., -18.5, -1.6), (-3.2, 18.5, .3), 6.), ((3.8, -15.9, -2.4), (15.8, 15.9, 2.8), 2.))
LIVERY = {"soot": ((-22., -27.5, .6, .6, .25),), "rust": .45}
SHOTS = {"concept": ((3., -19., 78.), (0, -.4, 0), 40), "nose": ((40., -18., 20.), (12., 0, 0), 42), "tail": ((-44., 22., 20.), (-16., 4., 0), 42), "gun": ((26., 32., 16.), (4., 7., 0), 42)}
