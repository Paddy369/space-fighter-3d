"""Terran Haven: a crescent carrier ring wrapped round a barrel shaped launch core.

Port half in metres, +X forward, +Z up. The launch bay opens at the stern; wing drives sit on the ring tips.
"""

from math import cos, pi, radians, sin, tau

import numpy as np

from hardsurface import Body, Frame, Kit, rect, rounded, vec

CX, WORN = 1.5, ("shade", "light", "light")
PLATE = dict(h=.10, c=.035, tints=WORN)
STEPS = 21
ANGLES = [i * 152 / STEPS for i in range(STEPS + 1)]
CORE = Body({-58.: (20.5, 20., -20., 0, 2.2, 2.2), -34.: (21., 20.5, -20.5, 0, 2.2, 2.2), 4.: (20.6, 20., -20., 0, 2.2, 2.2), 20.: (19.6, 19., -19., 0, 2.2, 2.2)})


def ring_point(a, r, z):
    return vec(CX + r * cos(radians(a)), r * sin(radians(a)), z)


def shape(a):
    """Inner radius, outer radius and height scale of the crescent at an angle from the bow."""
    f = np.clip((a - 72) / 80, 0, 1)
    return 27. + 17.5 * f ** 1.5, 66.5 + 2.5 * sin(radians(min(a, 90))) - 5.5 * f ** 2.2, 1. - .48 * f ** 1.6


def section(a):
    inner, outer, s = shape(a)
    w = outer - inner
    z = lambda v: v * s
    return [ring_point(a, r, h) for r, h in ((inner, z(13.5)), (inner + .12 * w, z(16.)), (inner + .42 * w, z(15.)), (inner + .72 * w, z(10.5)), (inner + .92 * w, z(5.)), (outer, z(1.2)), (outer, z(-4.)), (inner + .86 * w, z(-9.)), (inner + .45 * w, z(-13.5)), (inner, z(-12.)))]


def deck(a, f, lift=.12):
    """Work frame on the top of the crescent; f runs from the inner to the outer rim. U points along the ring."""
    rows = section(a)
    i = min(3, max(0, next((i for i, lim in enumerate((.12, .42, .72, .92)) if f <= lim), 3)))
    lim = (0, .12, .42, .72, .92)
    p, q = rows[i], rows[i + 1]
    t = (f - lim[i]) / (lim[i + 1] - lim[i])
    along = vec(-sin(radians(a)), cos(radians(a)), 0)
    n = np.cross(along, q - p)
    n = n if n[2] > 0 else -n
    return Frame(p + (q - p) * t + n / np.linalg.norm(n) * lift, along, n)


def crescent(k):
    k.prefix = "Ring_"
    rows = [section(a) for a in ANGLES]
    k.loft([[p + (ring_point(a, sum(shape(a)[:2]) / 2, 0) - p) * .012 for p in row] for a, row in zip(ANGLES, rows)], "under", "Core", closed=True)
    for i, (a, b) in enumerate(zip(ANGLES, ANGLES[1:])):
        m = (a + b) / 2
        along = vec(-sin(radians(m)), cos(radians(m)), 0)
        mats = {0: "hull_skin", 5: "hull_iron", 6: "hull_iron", 7: "hull_iron", 8: "hull_iron", 9: "gun"}
        k.facets([rows[i], rows[i + 1]], closed=True, middle=ring_point(m, sum(shape(m)[:2]) / 2, 0), along=along, core=None, mats=mats, size=(9., 5.), busy=.8, **PLATE)
    # Inner wall machinery facing the launch core.
    for i, a in enumerate(np.arange(6, 148, 7.)):
        inner = shape(a)[0]
        h = 20 * shape(a)[2]
        g = Frame(ring_point(a, inner, .6), (-sin(radians(a)), cos(radians(a)), 0), (-cos(radians(a)), -sin(radians(a)), 0))
        k.pod(g, 0, 0, 2.6 + 1.2 * (i % 2), h * .8, .7, .2, "gun" if i % 2 else "hull_iron", .4)
        k.pod(g.moved(0, 0, .7), 0, h * .2, 1.4, h * .2, .4, .12, "dark", .2, far=False)
        k.lamp(g.moved(0, 0, .7), 0, -h * .15, 1.1, .5, .12, "lamp_amber" if i % 3 else "lamp_blue")
    tip = ANGLES[-1]
    n = vec(-sin(radians(tip)), cos(radians(tip)), 0)
    f = Frame(ring_point(tip, sum(shape(tip)[:2]) / 2, 0), (cos(radians(tip)), sin(radians(tip)), 0), n)
    k.panel(f, [f.local(p) for p in rows[-1]], "hull_iron", (5., 4.), h=.1, c=.035)
    # Rows of lit ports around the bow, cut into the outer shoulder.
    for a in (4., 17., 29., 35., 41., 47.):
        g = deck(a, .80)
        long = 5.4 if a < 20 else 3.
        k.pod(g, 0, 0, long, 1.9, .4, .12, "hull_bronze", .7)
        for d in ((-.24, .24) if long > 4 else (0,)):
            k.pod(g.moved(0, 0, .4), d * long, 0, long * (.36 if long > 4 else .62), .95, .1, .03, "lamp_amber", .4, far=False)
    # Raised saddle ribs on both flanks.
    for a in (66., 72.5, 79., 85.5, 92.):
        for f0, f1, q in ((.50, .71, 0), (.73, .91, 1)):
            p, r = deck(a, f0), deck(a, f1)
            mid = Frame((p.o + r.o) / 2, p.u, r.n if q else p.n)
            k.pod(mid, 0, 0, 2.7, float(np.linalg.norm(r.o - p.o)) + 1., .95, .3, "hull_skin", .3)
    # Equipment clusters either side of the centre line, with flak mounts.
    for a, f, w, h, z in ((13, .20, 4.2, 3.6, 1.1), (20.5, .22, 3.2, 3., .9), (24, .45, 4., 3.4, 1.1), (12, .47, 1.6, 1.6, .8), (15.5, .47, 1.6, 1.6, .8), (12, .38, 1.6, 1.6, .8), (15.5, .38, 1.6, 1.6, .8), (20, .55, 1.4, 3., .7)):
        g = deck(a, f)
        k.pod(g, 0, 0, w, h, z, .25, "hull_white" if w > 3 else "hull_skin", .4)
        k.pod(g.moved(0, 0, z), 0, 0, w * .55, h * .55, .25, .08, "hull_iron", .2, far=False)
    for a, f in ((26, .30), (8.5, .62), (56, .55)):
        g = deck(a, f)
        k.turret(g.o, 1.8)
    for a, f, c in ((58, .35, "lamp_blue"), (106, .5, "lamp_blue"), (30, .68, "lamp_green"), (120, .65, "lamp_blue"), (98, .9, "lamp_red"), (132, .5, "lamp_amber"), (50, .9, "lamp_blue"), (70, .95, "lamp_green")):
        k.lamp(deck(a, min(f, .91)), 0, 0, 1.5, .8, .2, c)
    for a in (34, 62, 110, 126):
        k.pod(deck(a, .28), 0, 0, 5., 3.2, .6, .18, "hull_skin", .5, base=.4)
    for off in (0., 1.1):
        k.tube([deck(a, .05 + off * .025).at(0, 0, .5) for a in (18, 24, 30, 36, 42)], .38, "steel" if off else "pipe", "Conduit", 10, .6)
    # Rim strip of small windows.
    for i, a in enumerate(np.arange(3, 146, 6.)):
        outer = shape(a)[1]
        g = Frame(ring_point(a, outer + .1, -1.4 * shape(a)[2]), (-sin(radians(a)), cos(radians(a)), 0), (cos(radians(a)), sin(radians(a)), 0))
        k.pod(g, 0, 0, 4.2, 2.6, .25, .08, "gun", .3)
        k.lamp(g.moved(0, 0, .25), 0, .2, 2.4, .6, .1, ("lamp_amber", "lamp_white", "lamp_blue")[i % 3])


def barrel(k):
    """Launch core: a banded drum carrying the fleet colours."""
    k.prefix = "Core_"
    k.core(CORE, -57.6, 19.6, .4, n=28, step=6.)
    k.cover(CORE, -47., 16., 0., .5, size=(9., 6.), h=.10, c=.035, tints=WORN, decals=(
        ("banner", -12., .0, 34., 17.), ("hatch", -8., .30, 11., 6., .9), ("slots", -40., .27, 7, 4., 1.6), ("field", -34., .36, 6., 3., "shade"), ("hatch", 11.5, .2, 3.4, 2.4, .4), ("print", -12., .42, 7., 1.1)))
    k.cover(CORE, -47., 16., .5, 1., "hull_iron", (10., 7.), h=.10, c=.035, name="Belly", decals=(("slots", -24., .84, 11, 12., 5.),))
    k.sheet(CORE, -56.5, -47.3, 0., 1., .5, .16, "hull_cobalt", "Collar", base=.3, rimline=.4, seams=tuple(((-56.5, t), (-47.3, t)) for t in (.12, .25, .38, .5, .62, .75, .88)))
    k.lathe((-47.25, 0, 0), (1, 0, 0), [(0, 19.), (0, 20.6), (.5, 20.6), (.5, 19.)], "black", "Gap", 72, closed=True)
    k.sheet(CORE, 15.4, 19.8, 0., 1., .4, .14, "hull_skin", "Lip", base=.3, rimline=.3, seams=tuple(((15.4, t), (19.8, t)) for t in (.1, .25, .4, .6, .8)))
    # Glazed flight control wall looks into the ring.
    g = Frame((20.1, 0, 0), (0, 1, 0), (1, 0, 0))
    k.lathe((19.5, 0, 0), (1, 0, 0), [(0, 0), (0, 19.), (.6, 19.), (.8, 18.4), (.8, 0)], "gun", "Bulkhead", 64)
    for i in range(7):
        a = pi / 2 - (i + .5) * pi / 7
        n = vec(0, cos(a), sin(a))
        f = Frame(vec(20.3, 0, 0) + n * 14.4, (0, -sin(a), cos(a)), (1, 0, 0))
        k.pod(f, 0, 0, 5.2, 4.2, .4, .12, "hull_iron", .5)
        k.plate(f.moved(0, 0, .4), rounded(0, 0, 4.2, 3.1, .4), .12, .03, "glass", "Pane", tint=(.02, .11, .10))
    k.clutter(g.moved(0, 0, .25), rect(5., 0, 8., 14.), 26, z=(.3, 1.2), size=(.9, 3.2))
    # Bronze docking trusses join the drum and ring.
    for x, a in ((-38., 0), (-26., 0)):
        y0, y1 = 19.5, 46.
        o = vec(x, y0, 3.)
        k.lathe(o, (0, 1, 0), [(0, 0), (0, 3.6), (4., 3.6), (4.6, 2.8), (9., 2.8), (9.4, 3.3), (10.6, 3.3), (11., 2.6), (y1 - y0, 2.6), (y1 - y0, 0)], "hull_bronze", "Arm", 36)
        for i in range(8):
            q = (i + .5) * tau / 8
            n = vec(cos(q), 0, sin(q))
            k.pod(Frame(o + vec(0, 2.2, 0) + n * 3.55, (0, 1, 0), n), 0, 0, 3.4, 1.7, .35, .1, "hull_bronze", .2)
            k.rod(o + vec(0, 4.6, 0) + n * 3.1, o + vec(0, 9., 0) + n * 3.1, .3, "steel", "Ram", 10)
    for x, y in ((-4., 24.), (3., 26.)):
        k.tube([(x - 4, 18., 4.), (x, y, 5.), (x + 8., y + 9., 4.)], 1.5, "gun", "Duct", 14, 2.)
    for a, t, c in ((-44., .2, "lamp_green"), (12., .28, "lamp_green"), (-30., .42, "lamp_amber"), (-14., .22, "lamp_red")):
        k.lamp(CORE.frame(a, t, .12), 0, 0, 1.1, .5, .2, c)


def drives(k):
    k.prefix = "Drive_"
    g = Frame((-58., 0, 0), (0, 1, 0), (-1, 0, 0))
    k.lathe((-58.4, 0, 0), (1, 0, 0), [(0, 0), (0, 19.2), (.5, 20.), (1.4, 20.), (1.4, 0)], "hull_iron", "Plate", 72)
    k.clutter(g.moved(0, 0, .4), rect(8.6, 8., 9., 5.), 14, z=(.3, 1.4), size=(.8, 3.))
    k.clutter(g.moved(0, 0, .4), rect(8.6, -9., 9., 5.), 14, z=(.3, 1.4), size=(.8, 3.))
    def unit_(x, y, r, body, mat="hull_cobalt"):
        o, q = vec(x, y, 0), r / 4.
        k.fluted(o, r, .85, petals=28, bands=(), n=60)
        k.lathe(o + vec(3.3 * q, 0, 0), (1, 0, 0), [(a * q, b * q) for a, b in ((0, 4.2), (0, 4.8), (.3, 5.1), (5.6, 5.1), (5.9, 4.8), (5.9, 4.2))], mat, "Shroud", 56, closed=True)
        for i in range(10):
            a = (i + .5) * tau / 10
            n = vec(0, cos(a), sin(a))
            k.pod(Frame(o + vec(6.2 * q, 0, 0) + n * 5.05 * q, (1, 0, 0), n), 0, 0, 4.2 * q, 1.2 * q, .35, .1, mat, .15)
        if body:
            k.lathe(o + vec(8.6 * q, 0, 0), (1, 0, 0), [(0, 0), (0, 4.6 * q), (.4, 4.8 * q), (body * .55, 4.8 * q), (body, 2.2 * q), (body, 0)], "hull_iron", "Nacelle", 52)
    unit_(-68., 0., 3.4, 0, "hull_iron")
    unit_(-68., 13.76, 4.2, 0, "hull_iron")
    k.lathe((-62.6, 13.76, 0), (1, 0, 0), [(0, 0), (0, 5.2), (4.6, 5.6), (4.6, 0)], "gun", "Mount", 52)
    k.lathe((-62.6, 0, 0), (1, 0, 0), [(0, 0), (0, 4.4), (4.6, 4.8), (4.6, 0)], "gun", "Mount", 52)
    unit_(-61.7, 51.01, 3.6, 16., "hull_cobalt")
    unit_(-44.8, 61.92, 3.2, 16., "hull_cobalt")
    k.slab([(-52., 45.), (-34., 44.), (-26., 56.), (-26., 63.), (-34., 64.5), (-50., 55.5)], -4.6, 4.8, 1.8, size=(7., 5.), under="hull_iron", name="Shoulder", **PLATE)


def bay(k):
    """Stern launch bay below the drives."""
    k.prefix = "Bay_"
    k.slab([(-66., 0), (-50., 0), (-50., 10.), (-64., 10.), (-66., 8.)], -14.6, -7.4, 1., "hull_iron", skip=(0,), size=(6., 4.), name="Hood", h=.1, c=.035)
    f = Frame((-66.1, 0, -11.), (0, 1, 0), (-1, 0, 0))
    k.pod(f, 3.7, 0, 7., 4.6, .2, .06, "black", .4)
    for z in (-1.9, 1.9):
        k.lamp(f.moved(0, 0, .2), 3.7, z, 6., .35, .1, "lamp_amber")
    for i in range(3):
        k.lamp(f.moved(0, 0, .2), 1.5 + i * 2.2, 0, .5, 1.8, .1, "lamp_blue")


def build():
    k = Kit(seed=13600, g=6.5, tints=WORN)
    for section_ in (crescent, barrel, drives, bay):
        section_(k)
    return k.finish()


SOCKETS = (("Bay_Stern", (-69.5, 0, -4.), 180.), ("Engine_Core", (-68.25, 0, 0), 180.)) + tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, x, y, z, yaw in (
    ("Weapon_Bow", 62., 26., 12., 0.), ("Engine_Outer", -45., 61.92, 0., 180.), ("Engine_Inner", -61.95, 51.01, 0., 180.), ("Engine_Core", -68.25, 13.76, 0., 180.)) for side, s in (("L", 1), ("R", -1)))
COLLISION = (((-60., -21., -20.), (3., 21., 20.5), 7.), ((30., -45., -13.), (67., 45., 16.), 14.), ((-44., 34., -12.), (42., 68., 15.), 12.), ((-44., -68., -12.), (42., -34., 15.), 12.), ((-60., 44., -6.), (-26., 64., 8.), 3.), ((-60., -64., -6.), (-26., -44., 8.), 3.))
LIVERY = {"soot": ((-50., -66., .5, .5, .2),), "rust": .5}
SHOTS = {"concept": ((26., -60., 178.), (1., -2., 0), 42), "nose": ((116., -60., 62.), (26., 0, 0), 42), "tail": ((-120., 62., 58.), (-26., 12., 0), 42), "deck": ((78., 66., 62.), (30., 20., 6.), 42)}
