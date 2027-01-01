"""Terran Outpost: a broad armoured dish with two radiator arms, an open bow gallery and a stern tower.

Port half in metres, +X forward, +Z up. The station drive sits at the foot of the tower.
"""

from math import cos, pi, radians, sin, tau

import numpy as np

from hardsurface import Frame, Kit, rect, rounded, vec

CX, FRONT, WORN = 4., 36., ("shade", "light", "light")
PLATE = dict(h=.11, c=.04, tints=WORN)


def reach(a):
    return float(np.interp(a, (36, 60, 100, 125, 150, 180), (66, 64, 62, 60, 54, 48)))


def dome(a):
    """Dish profile behind the gallery: top decks, rim and belly."""
    r = reach(a)
    return [(11., 13.5), (.34 * r, 12.9), (.62 * r, 10.2), (.85 * r, 6.), (.98 * r, 1.8), (r, -.6), (r, -4.), (.86 * r, -8.), (11., -9.)]


def bow_dome(a):
    return [(11., 13.5), (22.4, 12.9), (38., 10.4), (46., 8.), (46., -6.), (40., -8.), (11., -9.)]


def spot(a, r, z):
    return vec(CX + r * cos(radians(a)), r * sin(radians(a)), z)


def deck(a, f, lift=.13):
    """Work frame on the dish. U runs along the ring, `f` is a fraction of the local radius."""
    pts = (dome if a > FRONT else bow_dome)(a)[:5]
    r = f * reach(a)
    i = next((i for i in range(len(pts) - 2) if r < pts[i + 1][0]), len(pts) - 2)
    (r0, z0), (r1, z1) = pts[i], pts[i + 1]
    t = (r - r0) / (r1 - r0)
    out = vec(cos(radians(a)), sin(radians(a)), 0)
    n = vec(0, 0, r1 - r0) + out * (z0 - z1)
    n = n / np.linalg.norm(n)
    return Frame(spot(a, r, z0 + (z1 - z0) * t) + n * lift, vec(-out[1], out[0], 0), n)


def dish(k):
    k.prefix = "Dish_"
    k.tier(CX, dome, FRONT, 180., 17, range(8), mats={5: "hull_iron", 6: "hull_iron", 7: "hull_iron"}, size=(8., 5.), busy=.8, **PLATE)
    k.tier(CX, bow_dome, 0., FRONT, 4, range(6), mats={3: "gun", 4: "hull_iron", 5: "hull_iron"}, size=(8., 5.), busy=.8, **PLATE)
    # Central hatch in stepped rings.
    up = (0, 0, 1)
    k.lathe((CX, 0, 13.), up, [(0, 9.), (0, 12.4), (.9, 12.4), (1.2, 12.), (1.2, 9.4), (.9, 9.)], "hull_skin", "Ring", 64, closed=True)
    k.lathe((CX, 0, 13.), up, [(0, 7.4), (0, 9.), (1.6, 9.), (1.9, 8.7), (1.9, 7.8), (1.5, 7.4)], "hull_iron", "Coaming", 64, closed=True)
    k.lathe((CX, 0, 12.6), up, [(0, 0), (0, 7.6), (.9, 7.6), (.9, 0)], "black", "Well", 48)
    f = Frame((CX, 0, 13.5), (1, 0, 0), up)
    for i in range(9):
        x = -6.4 + i * 1.6
        w = (7.3 ** 2 - x * x) ** .5
        if abs(x) < 1.2:
            k.pod(f, x, w / 2, 1.3, w, .2, .05, "lamp_white", .1, base=.1)
        else:
            k.pod(f, x, w / 2, 1.1, w, .7, .2, "hull_iron", .1)
    k.tube([spot(a, 24., 13.3) for a in range(0, 181, 12)], .35, "black", "Groove", 8, .5)
    for a in range(4, 34, 5):
        k.lamp(Frame(spot(a, 23.6, 13.05), (-sin(radians(a)), cos(radians(a)), 0), up), 0, 0, 1.3, .35, .12, "lamp_white")
    # Banner on the port shoulder, number on both.
    g = deck(140., .47)
    k.panel(g, rect(0, 0, 15., 8.6), "hull_skin", (20, 20), busy=0, h=.06, c=.02, seams=(), name="Banner", decals=(("banner", 0, 0, 14.2, 7.8),))
    for a, f in ((104, .42), (112, .52), (120, .62), (9, .5), (24, .48)):
        k.turret(deck(a, f).o, 2.1 if a > 36 else 1.8)
    for a, f, c in ((70, .9, "lamp_amber"), (96, .92, "lamp_green"), (130, .9, "lamp_amber"), (150, .8, "lamp_blue"), (88, .5, "lamp_white"), (160, .9, "lamp_red")):
        k.lamp(deck(a, f), 0, 0, 1.3, .6, .18, c)
    for a, f, w, h in ((84, .72, 5., 3.), (150, .66, 4., 3.), (164, .5, 3., 2.4), (76, .48, 2.4, 2.4), (14, .31, 2., 1.4)):
        k.pod(deck(a, f), 0, 0, w, h, .5, .15, "hull_skin", .5)
        k.pod(deck(a, f, .63), 0, 0, w * .5, h * .5, .2, .06, "hull_iron", .2, far=False)
    # Rim equipment bays and windows.
    for i, a in enumerate(np.arange(64, 176, 7.)):
        out = vec(cos(radians(a)), sin(radians(a)), 0)
        g = Frame(spot(a, reach(a) + .1, -2.3), (-out[1], out[0], 0), out)
        k.pod(g, 0, 0, 4.6, 2.6, .25, .08, "gun", .3)
        k.lamp(g.moved(0, 0, .25), .6, .3, 2.2, .5, .1, ("lamp_amber", "lamp_white", "lamp_amber", "lamp_blue")[i % 4])
    # Long docking bay let into the outer deck.
    g = deck(127., .76)
    k.pod(g, 0, 0, 19., 8.4, .1, .03, "black", 2.4)
    k.strip(g, rounded(0, 0, 20., 9.4, 3.), 1.5, .9, "hull_skin", "BayRim", c=.25, closed=True)
    for u in (-5., 0., 5.):
        k.pod(g, u, 0, .6, 8., .7, .1, "hull_bronze", .05)
    for v in (-2.6, 2.6):
        k.lamp(g, 0, v, 13., .3, .4, "lamp_white")
    k.clutter(g, rect(0, 0, 13., 4.), 12, z=(.2, .6), size=(.6, 2.2))


def gallery(k):
    """Open bow gallery: dark wall, trussed floor and a heavy front beam."""
    k.prefix = "Gallery_"
    k.tier(CX, lambda a: [(45., -4.4), (67., -4.4), (67., -7.2), (45., -7.2)], 0., FRONT, 4, (0, 2), mats={0: "hull_iron", 2: "hull_iron"}, size=(6., 4.), **PLATE)
    k.tier(CX, lambda a: [(65., .9), (69., .4), (71.2, -1.6), (71.2, -6.2), (68., -8.2), (65., -7.4)], 0., FRONT + 2, 5, (0, 1, 2, 3, 5), mats={3: "hull_iron", 5: "gun"}, size=(6., 3.), **PLATE)
    up = (0, 0, 1)
    for i, a in enumerate((3., 9., 15., 21., 27., 33.)):
        out = vec(cos(radians(a)), sin(radians(a)), 0)
        g = Frame(spot(a, 46.15, 1.), (-out[1], out[0], 0), out)
        k.pod(g, 0, 0, 3.9, 10.5, .5, .15, "hull_iron" if i % 2 else "gun", .4)
        k.clutter(g.moved(0, 0, .5), rect(0, 1., 3., 7.), 5, z=(.2, .9), size=(.5, 2.))
        k.lamp(g.moved(0, 0, .5), 0, -3.6, 1.6, .4, .12, "lamp_amber")
        b = Frame(spot(a, 71.3, -3.9), (-out[1], out[0], 0), out)
        k.pod(b, 0, 0, 5.6, 3., .25, .08, "gun", .3)
        for d in (-1.2, 1.2):
            k.lamp(b.moved(0, 0, .25), d, .5, 1.1, .4, .1, "lamp_amber" if i % 2 else "lamp_white")
        if i % 2 == 0:
            for dz in (-3.6, -1.):
                k.rod(spot(a, 46., dz), spot(a, 65.5, dz), .36, "hull_bronze", "Truss", 10)
            for j in range(4):
                k.rod(spot(a, 46. + j * 4.9, -3.6 if j % 2 else -1.), spot(a, 50.9 + j * 4.9, -1. if j % 2 else -3.6), .24, "hull_bronze", "Brace", 8)
    k.tube([spot(a, 64.2, 2.) for a in (0, 7, 14, 21, 28, 35)], .22, "hull_bronze", "Rail", 8, .8)
    for a in (3.5, 10.5, 17.5, 24.5, 31.5):
        k.rod(spot(a, 64.2, -4.), spot(a, 64.2, 2.), .16, "hull_bronze", "Post", 8)
    # Gun clamp across the beam.
    a = 14.
    out = vec(cos(radians(a)), sin(radians(a)), 0)
    f = Frame(spot(a, 67.8, 1.), out, up)
    k.pod(f, 0, 0, 7.6, 4.6, .9, .3, "hull_skin", .8, base=1.5)
    k.pod(Frame(spot(a, 71.3, -3.), (-out[1], out[0], 0), out), 0, 0, 4.4, 8.4, .8, .25, "hull_skin", .8)
    for d in (-.8, .8):
        k.rod(spot(a, 71.5, -5.) + vec(0, d, 0), vec(77.5, spot(a, 71.5, 0)[1] + d, -5.), .22, "steel", "Gun", 10)
    # Closing cheek between gallery and dish.
    k.slab([tuple(spot(b, r, 0)[:2]) for b, r in ((33.5, 45.), (33.5, 71.8), (40., 68.5), (42., 62.), (42., 45.))], -8., 4.6, 1.6, size=(6., 4.), under="hull_iron", name="Cheek", **PLATE)


def arm(k):
    """Raised trough of radiator slats running from the hub to the bow quarter."""
    k.prefix = "Arm_"
    a, b = vec(11.5, 9.5, 15.6), vec(51., 60., 5.4)
    u = b - a
    L = float(np.linalg.norm(u))
    up = np.cross(u, np.cross((0, 0, 1), u))
    f = Frame(a, u, up / np.linalg.norm(up))
    w = lambda x: 6.6 + 3.6 * x / L
    sec = lambda x: [f.at(x, -w(x), 0), f.at(x, w(x), 0), f.at(x, w(x) + .4, -3.4), f.at(x, w(x) - 1., -12.), f.at(x, -w(x) + 1., -12.), f.at(x, -w(x) - .4, -3.4)]
    k.facets([sec(0), sec(L)], closed=True, along=u, mats={0: "black", 2: "hull_iron", 3: "hull_iron", 4: "hull_iron"}, size=(8., 3.4), middle=f.at(L / 2, 0, -5), **PLATE)
    for x, s in ((0, -1), (L, 1)):
        g = Frame(f.at(x, 0, -3.), np.cross(f.n, f.u), f.u * s)
        k.panel(g, [g.local(p) for p in sec(x)], "hull_skin", (6., 4.), **PLATE)
    k.strip(f, [(1.4, -w(0) + 1.3), (L - 1.4, -w(L) + 1.3), (L - 1.4, w(L) - 1.3), (1.4, w(0) - 1.3)], 2.8, 1.5, "hull_skin", "Rim", c=.4, closed=True)
    n = 11
    for i in range(n):
        x = 5.2 + i * (L - 9.6) / (n - 1)
        half = w(x) - 2.9
        tilt = f.n * cos(.5) - f.u * sin(.5)
        g = Frame(f.at(x, 0, .9), np.cross(tilt, np.cross(f.u, tilt)), tilt)
        k.panel(g, rect(0, 0, 4.9, 2 * half), "hull_iron", (20, 20), busy=0, h=.12, c=.04, base=.35, name="Slat",
                seams=(((-1.2, -half), (-1.2, half)), ((0., -half), (0., half)), ((1.2, -half), (1.2, half)), ((-2.45, -half * .33), (2.45, -half * .33)), ((-2.45, half * .33), (2.45, half * .33))))
    for v in (-1, 1):
        for i in range(6):
            x = 6. + i * 11.
            g = Frame(f.at(x, v * (w(x) + .3), -2.), f.u, np.cross(f.u, f.n) * -v)
            k.lamp(g, 0, 0, 1.7, .5, .2, "lamp_amber" if i % 2 else "lamp_blue")
    k.pod(Frame(f.at(L + .1, 0, -5.), np.cross(f.n, f.u), f.u), 0, 0, 13., 4., .4, .12, "gun", .6)
    k.pod(f, 47.5, 0, 6.4, 2 * w(47.5) - 1., 2.1, .5, "hull_skin", .5)
    k.turret(f.at(46.5, 0, 2.1), 2.)


def tower(k):
    """Stern tower: two armoured flanks around a slatted launch channel."""
    k.prefix = "Tower_"
    sec = lambda x, s=1.: [(x, 0, 6.2), (x, 7. * s, 6.2), (x, 7.4 * s, 14.6), (x, 13. * s, 14.6), (x, 17.2 * s, 10.), (x, 17.8 * s, -2.), (x, 14. * s, -9.4), (x, 0, -9.4)]
    rows = [sec(-75.4, .86), sec(-52., .95), sec(-32., 1.)]
    k.facets(rows, range(7), middle=vec(-52, 0, 2), mats={0: "hull_iron", 1: "hull_iron", 5: "hull_iron", 6: "hull_iron"}, size=(8., 4.6), **PLATE)
    g = Frame((-75.4, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(p) for p in rows[0]], "hull_iron", (6., 4.), h=.11, c=.04)
    k.clutter(g.moved(0, 0, .11), rect(10.5, 2., 5., 13.), 14, z=(.3, 1.), size=(.8, 3.))
    f = Frame((0, 0, 6.35), (1, 0, 0), (0, 0, 1))
    for x0, n in ((-73., 9), (-50.5, 9)):
        for i in range(n):
            k.pod(f, x0 + i * 1.9, 2.9, 1.3, 5.8, .35, .1, "hull_iron", .05, far=i % 2 == 0)
    for x in (-54., -33.6):
        k.pod(f, x, 2.9, 1.6, 5.8, .8, .2, "hull_skin", .2)
    k.slab([(-34., 0), (-27.5, 0), (-27.5, 8.6), (-34., 8.6)], 5., 12.9, .8, skip=(0,), rims={2: "gun"}, size=(5., 4.), belly=False, name="Gate", **PLATE)
    # Bronze catwalks bridge the channel.
    for x, z in ((-61., 13.4), (-51.5, 12.6), (-48.5, 12.6)):
        k.box((x - .9, 0, z), (x + .9, 8.4, z + .5), .05, "hull_bronze", "Deck", cut=.0)
        for s in (-.9, .9):
            k.rod((x + s, 0, z + 1.9), (x + s, 8.4, z + 1.9), .13, "hull_bronze", "Rail", 8)
            k.rod((x + s, 0, z - 1.6), (x + s, 7.2, z - 1.6), .18, "hull_bronze", "Chord", 8)
            for y in (1.4, 4.2, 7.):
                k.rod((x + s, y, z - 1.6), (x + s, y, z + 1.9), .1, "hull_bronze", "Post", 6)
    for s in (-.5, .5):
        k.rod((-45. + s, 6.6, 6.4), (-45. + s, 6.6, 15.4), .13, "hull_bronze", "Ladder", 8)
    for i in range(8):
        k.rod((-45.5, 6.6, 7.2 + i), (-44.5, 6.6, 7.2 + i), .09, "hull_bronze", "Rung", 6, far=False)
    top = Frame((0, 0, 14.72), (1, 0, 0), (0, 0, 1))
    for x, y, w, h, z in ((-56.5, 9.8, 4., 3., 1.4), (-66., 9.2, 3., 2.6, 1.2), (-40., 10.2, 5., 3.2, .8), (-71., 9., 2.4, 2.2, 2.)):
        k.pod(top, x, y, w, h, z, .25, "hull_skin", .4)
        k.pod(top.moved(0, 0, z), x, y, w * .55, h * .5, .3, .08, "hull_iron", .2, far=False)
    for x, y, h in ((-71., 9., 13.), (-68., 11., 7.), (-58.6, 11.4, 6.), (-37., 8.6, 5.)):
        k.lathe((x, y, 14.7), (0, 0, 1), [(0, 0), (0, .7), (.5, .7), (.9, .4), (2.4, .32), (2.6, .15), (h, .07), (h, 0)], "gun", "Mast", 12)
        k.lathe((x, y, 14.6 + h), (0, 0, 1), [(0, 0), (0, .16), (.3, .16), (.36, 0)], "lamp_red", "Beacon", 10)
    # Tracking dish.
    c, n = vec(-53., 10.4, 17.6), vec(.55, .25, .8)
    k.lathe((-53., 10.4, 14.7), (0, 0, 1), [(0, 0), (0, .9), (.6, .9), (.8, .5), (2.9, .4), (2.9, 0)], "hull_iron", "Stand", 20)
    k.lathe(c, n, [(0, 0), (-.0, .5), (.35, 1.5), (1.2, 2.9), (1.35, 2.9), (.55, 1.4), (.25, 0)], "hull_white", "Dish", 36)
    k.rod(c, c + n * 2.6, .1, "steel", "Feed", 8)
    for x, z, c in ((-70., 4., "lamp_red"), (-60., 6., "lamp_amber"), (-50., 4., "lamp_white"), (-42., 6., "lamp_amber")):
        g = Frame((x, 17.5, z), (1, 0, 0), (0, 1, 0))
        k.lamp(g.moved(0, 0, -.2 if x > -55 else -1.1), 0, 0, 1.5, .5, .35, c)
    for x in (-64., -46.):
        k.vent(Frame((x, 16.9 if x > -55 else 16.1, .8), (1, 0, 0), (0, 1, 0)), 0, 0, 6., 3.4, 9, z=.5)
    # Station drive below the channel.
    k.lathe((-74.9, 0, -4.5), (1, 0, 0), [(0, 0), (0, 4.4), (.4, 4.6), (1.4, 4.6), (1.4, 0)], "hull_iron", "Mount", 52)
    k.fluted((-77.5, 0, -4.5), 3.5, .8, petals=26, bands=(), n=56)


def flank(k):
    """Outrigger gun pier on each beam."""
    k.prefix = "Flank_"
    k.slab([(-43., 40.), (-29., 42.), (-30., 58.5), (-33., 61.5), (-40., 61.5), (-43., 58.5)], -6.4, -1., 1.1, size=(6., 4.), under="hull_iron", name="Pier", **PLATE)
    k.turret((-36., 57.4, -1.95), 2.05, aim=(0, 1, 0))
    for x in (-42., -31.):
        k.lamp(Frame((x, 52., -.9), (1, 0, 0), (0, 0, 1)), 0, 0, .8, 1.6, .2, "lamp_amber")


def build():
    k = Kit(seed=15500, g=7., tints=WORN)
    for section in (dish, gallery, arm, tower, flank):
        section(k)
    return k.finish()


SOCKETS = (("Weapon_Center", (10., 0, 16.5), 0.), ("Engine_Station", (-77.8, 0, -4.5), 180.)) + tuple((f"{n}_{side}", (x, s * y, z), s * yaw) for n, x, y, z, yaw in (
    ("Weapon_Fore", 46.9, 43.2, 12.6, 0.), ("Weapon_Flank", -36., 66.8, 0., 90.)) for side, s in (("L", 1), ("R", -1)))
COLLISION = (((-43., -60., -8.5), (62., 60., 13.), 24.), ((-76., -17., -9.), (-32., 17., 14.6), 4.), ((40., -40., -8.), (75., 40., 4.), 14.), ((8., -66., -4.), (56., 66., 9.), 26.), ((-43., -61.5, -6.5), (-29., 61.5, 0.), 2.))
LIVERY = {"soot": ((-70., -77., .4, .4, .2),), "rust": .5}
SHOTS = {"concept": ((150., 0., 150.), (4., 0, 0), 42), "nose": ((118., -62., 52.), (38., 4., 0), 42), "tail": ((-130., 66., 62.), (-34., 8., 4.), 42), "deck": ((86., 70., 66.), (26., 20., 6.), 42)}
