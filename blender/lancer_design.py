"""Terran Lancer: a long frigate of three hull sections joined by plum pivot collars.

Port half in metres, +X forward, +Z up. The main drive is on the centre line, wing drives sit at Y 11.32.
"""

from math import cos, pi, radians, sin, tau

from hardsurface import Body, Frame, Kit, rect, rounded, vec

WING_Y, DZ = 11.32, -.02
BOW = Body({-1.6: (7.3, 5.6, -5.4, 0, 3.2, 3.), 14.: (7.3, 5.6, -5.4, 0, 3.0, 2.9), 17.: (7.15, 5.5, -5.3, 0, 2.8, 2.7), 24.: (6.4, 4.8, -4.8, 0, 2.5, 2.5), 30.: (4.7, 3.4, -3.7, -.1, 2.3, 2.3), 34.5: (2.7, 1.8, -2.2, -.2, 2.2, 2.2), 36.3: (1.2, .7, -1.1, -.2, 2., 2.), 36.75: (.6, .25, -.65, -.2, 2., 2.)})
WORN = ("shade", "light", "light")


def octo(x, w, h, low, c=2.2, s=1.):
    """Half octagon section shared by the blocky hulls."""
    return [(x, 0, h * s), (x, (w - c) * s, h * s), (x, w * s, (h - c * .9) * s), (x, w * s, (low + c * .9) * s), (x, (w - c) * s, low * s), (x, 0, low * s)]


def bow(k):
    k.prefix = "Bow_"
    k.core(BOW, -1.5, 35., .32)
    k.cover(BOW, -1.6, 36.75, 0., .5, size=(4., 2.6), h=.05, c=.02, tints=WORN, decals=(
        ("field", 15.5, .05, 2.2, 1.6, "slate"), ("field", 9.5, .12, 1.6, 1.2, "amber"), ("field", 13.0, .14, 3., 1.6, "light"), ("hatch", 11., .28, 3., 2., .3), ("slots", 2., .31, 7, 2.2, .9), ("slots", 26., .10, 5, 1.2, .5), ("slots", 23.4, .22, 5, 1.2, .5),
        ("field", 13.2, .33, 2.2, .7, "red"), ("flag", 4.6, .27, 2.4, 2.), ("hatch", 30.5, .2, 1.8, 1.4, .2), ("mark", 27.8, .05, .6, .6, "dark"), ("slots", 20.5, .30, 5, 1.2, .5), ("field", 5.5, .22, 1.2, .9, "slate")))
    k.cover(BOW, -1.6, 36.75, .5, 1., "hull_iron", (4.6, 3.), h=.05, c=.02, name="Belly", decals=(("slots", 9., .86, 11, 4., 2.2), ("hatch", 20, .85, 4, 3, .4)))
    for x, w in ((15.6, .9), (18.2, .9), (21.0, .9)):
        k.sheet(BOW, x, x + w, 0., .62, .20, .07, "hull_skin", "Collar", base=.08, rimline=.15, seams=(((x, .16), (x + w, .16)), ((x, .36), (x + w, .36))))
    f = Frame((36.75, 0, -.2), (0, 1, 0), (1, 0, 0))
    k.panel(f, [f.local(BOW.at(36.75, i / 12)) for i in range(13)], "gun", (9, 9), busy=0)
    k.lathe((36.62, 0, -.2), (1, 0, 0), [(0, 0), (0, .46), (.18, .42), (.33, .22), (.38, 0)], "steel", "Radome", 28)
    g = Frame((-1.6, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(BOW.at(-1.6, i / 20)) for i in range(21)], "hull_iron", (3, 2), h=.05, c=.02)
    # Teardrop sensor hood behind the bridge.
    hood = Body({-1.4: (3.1, 7.0, 4., 5.2, 2.6, 2.4), 3.: (3.1, 7.1, 4., 5.2, 2.6, 2.4), 7.: (2.3, 6.8, 4., 5.1, 2.4, 2.4), 9.3: (1.2, 6.2, 4., 5., 2.2, 2.2), 10.: (.6, 5.8, 4.4, 5., 2., 2.)})
    k.core(hood, -1.3, 9.8, .1, name="HoodCore")
    k.cover(hood, -1.4, 10., 0., .62, size=(3., 2.), h=.05, c=.02, name="Hood", tints=WORN, decals=(("slots", 1.5, .22, 6, 1.4, .5), ("print", 4, .1, 1.5, .3)))
    k.vent(hood.frame(7.6, .22, .05), 0, 0, 1.2, .9, 5, z=.06)
    g = Frame((-1.4, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(hood.at(-1.4, i / 14)) for i in range(15)], "hull_iron", (2, 2), h=.05, c=.02)
    up = Frame((0, 0, BOW.at(9., 0)[2] + .03), (1, 0, 0), (0, 0, 1))
    k.pod(up, 9.6, 0.8, 1.6, 1.3, .35, .1, "hull_iron", .2)
    for i in range(3):
        x = 10.0 + i * 2.1
        k.flood(BOW.frame(x, BOW.t_of(x, y=4.5), .05), 0, 0, .46)
    for x, t, c in ((29.5, .30, "lamp_green"), (31., .36, "lamp_green"), (23., .36, "lamp_white"), (1., .18, "lamp_amber"), (14.6, .38, "lamp_red")):
        k.lamp(BOW.frame(x, t, .05), 0, 0, .6, .24, .07, c)
    bridge(k)


def bridge(k):
    k.prefix = "Bridge_"
    z = lambda x, y: BOW.at(x, BOW.t_of(x, y=y))[2]
    row = lambda x, w, b, h: [(x, 0, h), (x, w, h), (x, b, z(x, b) - .2), (x, b, z(x, b) - .8), (x, 0, z(x, b) - .8)]
    k.facets([row(16.6, .9, 2.0, 6.1), row(19.2, 1.3, 2.3, 6.9), row(20.0, 1.3, 2.3, 6.95)], (0, 1, 2), middle=vec(18, 0, 4), size=(2., 1.4), h=.05, c=.02, core="gun", tints=WORN)
    k.facets([row(24.2, .95, 1.9, 5.8), row(28.2, .6, 1.0, 4.55)], (0, 1, 2), middle=vec(26, 0, 3), size=(2., 1.4), h=.05, c=.02, core="gun", tints=WORN, decals={0: (("hatch", 26., .45, 1.5, .6, .12),)})
    n = {"a0": vec(20., 0, 7.1), "a1": vec(20., 1.2, 7.05), "b1": vec(20.2, 2.2, z(20.2, 2.2) + .15), "m0": vec(21.6, 0, 7.25), "m1": vec(21.7, .95, 7.1), "c1": vec(22.3, 2.1, z(22.3, 2.1) + .12), "d0": vec(24.2, 0, 6.0), "d1": vec(24.2, .95, 5.9), "d2": vec(24.2, 1.85, z(24.2, 1.85) + .1)}
    k.canopy(n, [("a0", "a1", "m1", "m0"), ("a1", "b1", "c1", "m1"), ("m0", "m1", "d1", "d0"), ("m1", "c1", "d2", "d1")], vec(22, 0, 4), .15, h=.08)


def collar(k, x0, x1, r):
    """Plum ring joint with exposed orange conduit."""
    ax = (1, 0, 0)
    k.lathe((x0, 0, 0), ax, [(0, 0), (0, r - .55), (x1 - x0, r - .55), (x1 - x0, 0)], "under", "Shaft", 44)
    for f in (.14, .62):
        x = x0 + (x1 - x0) * f
        k.lathe((x, 0, 0), ax, [(0, r - .6), (0, r - .1), (.1, r), (.55, r), (.65, r - .1), (.65, r - .6)], "hull_violet", "Ring", 52, closed=True)
    for i in range(13):
        a = pi / 2 - (i + .5) * pi / 13
        d = vec(0, cos(a), sin(a))
        m = ("copper", "pipe", "copper", "gun")[i % 4]
        k.tube([vec(x0, 0, 0) + d * (r - .45), vec((x0 + x1) / 2, 0, 0) + d * (r - .2), vec(x1, 0, 0) + d * (r - .45)], .11, m, "Conduit", 8, .4)
        if i % 3 == 1:
            k.pod(Frame(vec((x0 + x1) / 2, 0, 0) + d * (r - .3), ax, d), 0, 0, 1.0, .7, .5, .12, "hull_violet", .12)


def middle(k):
    k.prefix = "Mid_"
    collar(k, -4.6, -1.5, 4.9)
    sec = lambda x: octo(x, 7.9, 5.9, -5.6, 2.4)
    a, b = -15.2, -4.5
    k.facets([sec(a), sec(b)], mats={3: "hull_iron", 4: "hull_iron"}, size=(3.4, 2.2), h=.05, c=.02, tints=WORN, decals={0: (("hatch", -6.9, 2.2, 2.6, 2., .25), ("hatch", -12.8, 4.3, 2., 1.5, .2), ("slots", -7, 4.6, 6, 1.4, .6), ("field", -9.9, .9, 1.5, 1.2, "light"))})
    for x, s in ((a, -1), (b, 1)):
        g = Frame((x, 0, 0), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(p) for p in sec(x)], "hull_iron", (3, 2), h=.05, c=.02)
    f = Frame((0, 0, 5.95), (1, 0, 0), (0, 0, 1))
    for i in range(6):
        x = -14. + i * 1.7
        k.flood(f, x, 4.85, .42)
        k.pod(f, x, 4.05, .5, .28, .04, .012, "black", .06, far=False)
    # White equipment blocks with cyan status lights.
    for x, y, w, h, lx, ly in ((-12.6, 1.9, 2.5, 1.9, .6, .4), (-7.6, .95, 1.9, 1.7, -.4, .35), (-10.1, 1.4, .8, 1.5, 0, .35), (-11.3, 3.5, 1.5, .7, .3, 0)):
        k.pod(f, x, y, w, h, .35, .1, "hull_white", .15)
        k.lamp(f.moved(0, 0, .35), x + lx, y + ly, .5, .4, .05, "lamp_blue")
        k.pod(f.moved(0, 0, .35), x - lx * .8, y - ly * .8, w * .3, h * .3, .05, .015, "steel", .05, far=False)
    # Dark sponson with its battery turret.
    k.slab([(-14., 7.6), (-5.4, 7.6), (-5.2, 10.), (-6.7, 12.3), (-12.6, 12.3), (-14.2, 10.)], -2.7, 2.6, .8, "hull_iron", size=(2.8, 1.8), h=.05, c=.02, name="Sponson", tints=("shade", "slate"), decals=(("field", -12.9, 9.2, .9, .8, "slate"), ("slots", -6.6, 9.4, 5, .9, .5)))
    k.slab([(-12., 8.2), (-7.4, 8.2), (-7.9, 11.4), (-11.5, 11.4)], 2.5, 3.5, .35, "hull_iron", size=(2.4, 1.6), h=.04, c=.015, belly=False, name="Plinth")
    g = Frame((0, 0, 2.66), (1, 0, 0), (0, 0, 1))
    for x, y in ((-13., 9.8), (-6.5, 10.4), (-9.7, 11.85)):
        k.lathe(g.at(x, y), g.n, [(0, 0), (0, .5), (.25, .5), (.32, .4), (.32, 0)], "hull_violet", "Socket", 20)
    k.lathe((-9.6, 10.34, 3.5), (0, 0, 1), [(0, 0), (0, 1.1), (.3, 1.1), (.35, 1.), (.35, 0)], "gun", "Race", 32)
    k.slab([(-10.9, 9.5), (-8.2, 9.5), (-7.8, 9.9), (-7.8, 10.8), (-8.2, 11.2), (-10.9, 11.2)], 3.75, 4.75, .25, "hull_violet", size=(2, 2), h=.03, c=.01, belly=False, name="Turret", busy=.4)
    for dy in (-.4, .4):
        k.lathe((-8., 10.34 + dy, 4.2), (1, 0, 0), [(0, 0), (0, .28), (1.2, .28), (1.25, .16), (8.3, .14), (8.35, .24), (9.6, .24), (9.6, .12), (9., .1), (9., 0)], "gun", "Barrel", 18)
    for x, z, c in ((-6.9, 1., "lamp_red"), (-12.3, 1., "lamp_green")):
        k.lamp(Frame((x, 12.3, z - .6), (1, 0, 0), (0, 1, 0)), 0, 0, .6, .25, .06, c)
    for x in (-11.6, -7.6):
        k.vent(Frame((x, 12.35, -1.), (1, 0, 0), (0, 1, 0)), 0, 0, 2., 1., 7, z=.06)


def stern(k):
    k.prefix = "Stern_"
    collar(k, -18.4, -15.1, 5.2)
    rows = [octo(-33.8, 7.0, 5.4, -5.2, 2.6, .92), octo(-31., 8.4, 5.9, -5.6, 2.7), octo(-22.2, 7.9, 5.9, -5.6, 2.7), octo(-18.2, 5.9, 5.2, -5., 2.2)]
    k.facets(rows, mats={3: "hull_iron", 4: "hull_iron"}, size=(4., 2.6), h=.05, c=.02, tints=WORN, decals={0: (("hatch", -26., 1.9, 5.2, 3., .5), ("field", -29.5, 2.6, .5, 3.2, "light"), ("field", -27.2, 1.1, 3., .5, "light"), ("field", -23.2, 2.9, 1.2, 1.2, "light"), ("slots", -24.5, 4.7, 9, 2.6, .6), ("hatch", -21., 3., 1.6, 1.6, .2)), 1: (("slots", -29, 7., 5, 1.3, .8), ("hatch", -21.8, 6.4, 1.8, 1.2, .2))})
    f = Frame((0, 0, 5.95), (1, 0, 0), (0, 0, 1))
    for i in range(3):
        k.lathe(f.at(-28.2 + i * 1.6, 4.9), f.n, [(0, 0), (0, .55), (.2, .55), (.26, .45), (.18, .32), (.18, 0)], "hull_violet", "Port", 24)
    k.plate(f.moved(-22.9, 4.3), rect(0, 0, 1.7, 1.5), .03, .006, "hull_skin", "Flag", unique=True, flag=True)
    g = Frame((-33.8, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(p) for p in rows[0]], "hull_iron", (3, 2), h=.05, c=.02)
    k.fluted((-37., 0, DZ), 2.5, .8, petals=28, bands=(), n=64)
    k.lathe((-34.3, 0, DZ), (1, 0, 0), [(0, 0), (0, 3.), (.15, 3.1), (.6, 3.1), (.7, 2.9), (.7, 0)], "hull_iron", "Mount", 56)
    k.fluted((-36.2, 4.5, DZ), 1.35, .8, petals=20, bands=(), n=44)
    k.fluted((-35.4, 2.7, 3.5), .6, .9, petals=12, bands=(), n=28)
    k.fluted((-35.4, 2.7, -3.5), .6, .9, petals=12, bands=(), n=28)
    k.prefix = "Wing_"
    plan = [(-30.8, 7.), (-18.6, 6.), (-17.9, 7.4), (-18.9, 9.1), (-27.5, 14.8), (-30.6, 15.6), (-31.4, 15.1), (-31.6, 9.)]
    k.slab(plan, -1.1, .55, .3, "hull_iron", size=(3.2, 2.1), h=.05, c=.02, tints=("shade", "slate", "light"), decals=(("slots", -29.4, 9.8, 6, 1.6, 1.), ("slots", -27.6, 10., 4, 1., .8), ("hatch", -25.6, 12.2, 2., 1.4, .2), ("field", -22., 10.2, 1.4, .8, "slate"), ("field", -28.8, 13.2, .9, .7, "slate"), ("field", -20.4, 8.4, .7, .6, "red")))
    w = Frame((0, 0, .6), (1, 0, 0), (0, 0, 1))
    k.strip(w, [(-19.2, 8.9), (-27.6, 14.45), (-30.5, 15.2)], .5, .16, "hull_slate", "Leading", c=.05)
    for i in range(4):
        x = -26.6 + i * 1.5
        k.slab([(x, 7.8), (x + .7, 7.8), (x + .7, 10.2), (x, 10.2)], .4, 1.4, .2, "hull_skin", size=(5, 5), busy=0, h=.03, c=.01, belly=False, name="Louvre")
        k.pod(Frame((x + .35, 9.1, 1.435), (1, 0, 0), (0, 0, 1)), 0, 0, .28, 1.8, .03, .01, "black", .08)
    for x, y, c in ((-29.6, 11.6, "lamp_blue"), (-23.5, 11., "lamp_blue"), (-18.7, 7.6, "lamp_green"), (-30.7, 14.6, "lamp_red")):
        k.lamp(w, x, y, .5, .3, .07, c)
    for y, x, r in ((WING_Y, -34., 1.0), (14.3, -33.2, .78)):
        o, q = vec(x, y, DZ - .25 if r < .9 else DZ), r / .95
        k.fluted(o, r, .7, petals=16, bands=(), flute="hull_violet", n=36)
        k.lathe(o + vec(.9 * q, 0, 0), (1, 0, 0), [(a * q, b * q) for a, b in ((0, .96), (0, 1.22), (.12, 1.3), (1.1, 1.3), (1.22, 1.22), (1.22, .96))], "hull_violet", "Shroud", 40, closed=True)
        k.box(o + vec(1.9 * q, -.7 * q, -.5 * q), o + vec(3.9 * q, .7 * q, .5 * q), .06, "gun", "Root", cut=.15)


def build():
    k = Kit(seed=7400, g=3.6, tints=WORN)
    for section in (bow, middle, stern):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Main", (-37.15, 0, DZ), 180.), ("Engine_Wing_L", (-34.15, WING_Y, DZ), 180.), ("Engine_Wing_R", (-34.15, -WING_Y, DZ), 180.), ("Weapon_Battery_L", (2., 10.34, 4.2), 0.), ("Weapon_Battery_R", (2., -10.34, 4.2), 0.))
COLLISION = (((-1.6, -7.3, -5.4), (36.5, 7.3, 6.8), 4.6), ((-36., -8.4, -5.6), (-1., 8.4, 6.), 2.), ((-31.5, -15.5, -1.2), (-18., 15.5, .7), 5.), ((-14.2, -12.3, -2.7), (-5.2, 12.3, 4.6), 1.5))
LIVERY = {"soot": ((-32., -36., .6, .6, .25),), "rust": .45}
SHOTS = {"concept": ((0., -18., 92.), (0, -1., 0), 40), "nose": ((54., -22., 26.), (16., 0, 0), 42), "tail": ((-54., 26., 24.), (-22., 4., 0), 42), "mid": ((4., 34., 26.), (-8., 4., 1.), 42)}
