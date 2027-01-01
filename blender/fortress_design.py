"""Terran Fortress: a tiered starbase with a command dome, four armoured piers and four gun bastions.

Port half in metres, +X forward, +Z up. No concept painting exists, so it shares the Outpost's hull language.
"""

from math import cos, pi, radians, sin, tau

import numpy as np

from hardsurface import Frame, Kit, rect, rounded, vec

WORN = ("shade", "light", "light")
PLATE = dict(h=.14, c=.05, tints=WORN)
UP = (0, 0, 1)


def spot(a, r, z):
    return vec(r * cos(radians(a)), r * sin(radians(a)), z)


def wall(a, r, z):
    """Work frame on a vertical face that looks away from the axis."""
    return Frame(spot(a, r, z), (-sin(radians(a)), cos(radians(a)), 0), (cos(radians(a)), sin(radians(a)), 0))


def flat(a, r, z):
    return Frame(spot(a, r, z), (-sin(radians(a)), cos(radians(a)), 0), UP)


def windows(k, r, z, step=7.5, w=5., h=2.6, skip=()):
    """Band of dark equipment bays with lit galleries."""
    for i, a in enumerate(np.arange(step / 2, 180, step)):
        if any(lo < a < hi for lo, hi in skip):
            continue
        g = wall(a, r + .12, z)
        k.pod(g, 0, 0, w, h, .35, .1, "gun", .35)
        for d in (-.24, .24):
            k.lamp(g.moved(0, 0, .35), d * w, h * .08, w * .3, h * .2, .12, ("lamp_amber", "lamp_white", "lamp_amber", "lamp_blue")[(i * 3 + (d > 0)) % 4])


def core(k):
    k.prefix = "Core_"
    dark = "hull_iron"
    k.tier(0, lambda a: [(36., 19.), (50., 16.5), (60., 11.), (64., 4.), (64., -9.), (56., -18.), (36., -22.)], n=20, edges=range(6), mats={3: dark, 4: dark, 5: dark}, size=(10., 6.), busy=.8, **PLATE)
    k.tier(0, lambda a: [(24., 33.), (34., 31.), (40., 24.5), (41., 15.), (24., 15.)], n=16, edges=range(3), size=(9., 5.), busy=.8, **PLATE)
    k.tier(0, lambda a: [(9., 43.5), (17., 42.5), (23., 37.), (24., 29.), (9., 29.)], n=12, edges=range(3), size=(7., 5.), busy=.8, **PLATE)
    k.tier(0, lambda a: [(20., -21.), (45., -20.), (39., -30.), (26., -38.), (12., -40.)], n=16, edges=range(1, 4), mats={1: dark, 2: dark, 3: "gun"}, size=(9., 5.), busy=.7, **PLATE)
    windows(k, 64., -2.5, skip=((-1, 20), (70, 110), (160, 181)))
    windows(k, 40.6, 19.5, 9., 4.4, 2.6)
    windows(k, 23.7, 32.5, 15., 4., 2.4)
    # Command dome with a glazed observation ring.
    k.lathe((0, 0, 43.), UP, [(0, 0), (0, 11.), (.8, 11.3), (1.6, 11.), (1.6, 0)], "hull_iron", "Collar", 64)
    dome = [(1.6, 0), (1.6, 9.8), (3.4, 9.5)] + [(3.4 + 4.4 * sin(radians(t)), 9.5 * cos(radians(t))) for t in (15, 30, 45, 60, 75)] + [(7.9, 1.6), (7.9, 0)]
    k.lathe((0, 0, 43.), UP, dome, "hull_skin", "Dome", 64)
    for a in np.arange(9, 180, 18.):
        g = wall(a, 9.75, 45.6)
        k.pod(g, 0, 0, 2.7, 1.5, .2, .06, "hull_iron", .2)
        k.plate(g.moved(0, 0, .2), rounded(0, 0, 2.2, 1.05, .15), .08, .02, "glass", "Pane", tint=(.02, .11, .12))
    # Ribs and equipment on the decks.
    for a in np.arange(11.25, 180, 22.5):
        for r0, z0, r1, z1, w in ((36.5, 19.4, 49.5, 16.9, 2.6), (24.5, 33.4, 33.5, 31.5, 2.)):
            p, q = spot(a, r0, z0), spot(a, r1, z1)
            side = vec(-sin(radians(a)), cos(radians(a)), 0)
            g = Frame((p + q) / 2, q - p, np.cross(q - p, side) / np.linalg.norm(q - p))
            k.pod(g, 0, 0, float(np.linalg.norm(q - p)), w, .9, .28, "hull_skin", .4)
    for i, a in enumerate(np.arange(4, 180, 15.)):
        g = flat(a, 43.5, 18.05)
        k.pod(g, 0, 0, 3.4 - (i % 3) * .7, 2.6, .9 + .5 * (i % 2), .25, "hull_white" if i % 4 == 0 else "hull_skin", .4)
        k.pod(g.moved(0, 0, .9 + .5 * (i % 2)), 0, 0, 1.4, 1.1, .3, .08, "hull_iron", .2, far=False)
    for a in (34, 56, 124, 146):
        k.turret(spot(a, 54.5, 13.9), 2.8)
    for a in (45, 135):
        k.turret(spot(a, 29., 32.2), 2.2)
    for a in np.arange(3, 180, 12.):
        k.lamp(flat(a, 35.2, 31.0).moved(0, 0, -.6), 0, 0, 1.6, .7, .3, "lamp_amber")
    k.tube([spot(a, 42.2, 15.9) for a in range(0, 181, 12)], .55, "pipe", "Main", 10, .8)
    k.tube([spot(a, 25., 29.9) for a in range(0, 181, 15)], .45, "copper", "Main", 10, .8)
    # Masts.
    for x, y, h in ((-7., 3.4, 9.), (-4., 6.4, 5.), (-13., 2.4, 12.6), (-12., 9., 7.)):
        z = 43. if x < -9 else 47.
        k.lathe((x, y, z), UP, [(0, 0), (0, .8), (.6, .8), (1., .45), (3., .36), (3.2, .16), (h, .08), (h, 0)], "gun", "Mast", 12)
        k.lathe((x, y, z + h - .1), UP, [(0, 0), (0, .2), (.35, .2), (.4, 0)], "lamp_red", "Beacon", 10)
    # Reactor spindle under the belly.
    k.lathe((0, 0, -50.3), UP, [(0, 0), (0, 2.), (1., 3.4), (2., 3.6), (2.4, 5.), (4., 5.4), (4.4, 7.), (6.4, 7.4), (6.8, 9.6), (9.4, 10.4), (9.8, 12.4), (11.4, 12.4), (11.4, 0)], "hull_iron", "Spindle", 52)
    for a in np.arange(15, 180, 30.):
        k.pod(wall(a, 10.1, -42.), 0, 0, 2.4, 1.6, .3, .1, "blue_glow", .3)


def center_gun(k):
    k.prefix = "Center_"
    k.slab([(8., 0), (22., 0), (22., 4.4), (18.5, 7.), (8., 7.)], 38., 44.6, 1., skip=(0,), size=(6., 4.), belly=False, name="Plinth", **PLATE)
    s, o = 4., vec(17.6, 0, 44.5)
    k.lathe(o, UP, [(-.4, 0), (-.4, 4.9), (.9, 5.), (1.8, 4.2), (1.8, 0)], "gun", "Race", 44)
    k.slab([(13.6, 0), (22., 0), (22., 2.), (20.6, 3.5), (13.6, 3.5)], 46.1, 50.3, .9, "hull_skin", skip=(0,), size=(4., 3.), belly=False, name="House", **PLATE)
    k.lathe((21.6, 1.35, 48.3), (1, 0, 0), [(0, 0), (0, .95), (3.4, .95), (3.6, .6), (11.6, .55), (11.8, .85), (14.6, .85), (14.6, .45), (13.8, .4), (13.8, 0)], "gun", "Barrel", 24)


def pier(k, name, axis, start, end, wide=20.):
    """Armoured docking pier along an axis. `axis` is (1,0), (-1,0) or (0,1); only the last is a full section."""
    k.prefix = name + "_"
    ax, whole = vec(*axis, 0), axis[1] != 0
    side = vec(1, 0, 0) if whole else vec(0, 1, 0)
    top = [(0, 11.), (wide - 6., 11.), (wide, 6.), (wide, -8.), (wide - 6., -14.), (0, -14.)]
    loop = top if not whole else top[1:5] + [(-y, z) for y, z in top[4:0:-1]]

    def sec(d, s=1.):
        return [ax * d + side * (y * s) + vec(0, 0, z * s) for y, z in loop]
    rows = [sec(start), sec(end - 10.), sec(end, .82)]
    low = {2: "hull_iron", 3: "hull_iron", 4: "hull_iron"} if not whole else {1: "hull_iron", 2: "hull_iron", 3: "hull_iron", 4: "hull_iron", 5: "hull_iron"}
    k.facets(rows, closed=whole, along=ax, middle=ax * (start + end) / 2, mats=low, size=(10., 6.), **PLATE)
    g = Frame(ax * end, side, ax)
    k.panel(g, [g.local(p) for p in rows[-1]], "hull_iron", (8., 5.), h=.14, c=.05)
    f = Frame((0, 0, 11.14), ax, UP)
    L = end - 10. - start
    # Landing lane with raised kerbs and guide lights.
    for s in (1,) if not whole else (-1, 1):
        k.pod(f, start + L * .5, s * 8.6 * (1 if whole or f.v[1] > 0 else -1), L - 3., 1.5, 1.3, .35, "hull_skin", .3)
        for i in range(6):
            k.lamp(f, start + 4. + i * (L - 8.) / 5, s * 6.6 * (1 if whole or f.v[1] > 0 else -1), 1.9, .5, .25, "lamp_blue" if i % 2 else "lamp_white")
    for i in range(7):
        x = start + 4. + i * (L - 8.) / 6
        k.pod(f, x, 0 if whole else 2.9 * (1 if f.v[1] > 0 else -1), 1.2, 11.6 if whole else 5.8, .2, .06, "hull_amber" if i in (0, 6) else "hull_iron", .1)
    # Flank hangars.
    for s in (1,) if not whole else (-1, 1):
        for i in range(3):
            d = start + 12. + i * 12.5
            if d > end - 14.:
                break
            g = Frame(ax * d + side * (s * (wide + .14)) + vec(0, 0, -1.), ax, side * s)
            k.pod(g, 0, 0, 9.6, 7.6, .5, .15, "hull_skin", .9)
            k.pod(g.moved(0, 0, .5), 0, 0, 7.8, 5.8, .06, .02, "black", .6)
            k.lamp(g.moved(0, 0, .5), 0, 2.3 if g.v[2] > 0 else -2.3, 6., .4, .2, "lamp_amber")
            for u in (-2.4, 0, 2.4):
                k.pod(g.moved(0, 0, .56), u, 0, .35, 5., .25, .07, "hull_bronze", .05)
    return rows


def piers(k):
    pier(k, "Bow", (1, 0), 56., 101.)
    g = Frame((101.1, 0, -1.), (0, 1, 0), (1, 0, 0))
    k.lathe((100.8, 0, -1.), (1, 0, 0), [(0, 0), (0, 8.6), (2.6, 8.6), (3.2, 8.), (4.5, 8.), (4.5, 6.2), (1.6, 5.8), (1.6, 0)], "hull_iron", "Dock", 56)
    for i in range(6):
        a = (i + .5) * pi / 6 - pi / 2
        r = vec(0, cos(a), sin(a))
        k.pod(Frame(vec(102.2, 0, -1.) + r * 8.5, (1, 0, 0), r), 0, 0, 2.2, 2.2, .7, .2, "hull_amber" if i % 2 else "steel", .2)
    k.lathe((102.2, 0, -1.), (1, 0, 0), [(0, 0), (0, 4.6), (.3, 4.4), (.4, 0)], "blue_glow", "DockGlow", 40)
    k.clutter(g, rect(12.6, 0, 5., 14.), 10, z=(.3, 1.2), size=(1., 3.4))
    pier(k, "Aft", (-1, 0), 56., 93.)
    k.prefix = "Drive_"
    k.lathe((-97.4, 0, -8.8), (1, 0, 0), [(0, 0), (0, 10.4), (.8, 11.), (5., 11.), (5., 0)], "hull_iron", "Mount", 60)
    k.fluted((-104.7, 0, -8.8), 8., .8, petals=34, bands=(), n=72)
    pier(k, "Flank", (0, 1), 56., 98.)
    k.prefix = "FlankGun_"
    k.slab([(-12., 88.), (14., 88.), (14., 97.5), (10., 101.), (-8., 101.), (-12., 97.5)], -18., -9.6, 1.6, size=(8., 5.), under="hull_iron", name="Shelf", **PLATE)
    k.turret((.9, 97.6, -9.6), 2.6, aim=(0, 1, 0))


def bastion(k, name, sign, muzzle):
    """Low gun deck between two piers, carrying one heavy turret."""
    k.prefix = name + "_"
    plan = [(30., 22.), (54., 22.), (78., 38.), (84., 54.), (80., 70.), (64., 80.), (42., 76.), (22., 56.)]
    plan = plan if sign > 0 else [(-x, y) for x, y in plan[::-1]]
    k.slab(plan, -17., -7.6, 2.2, size=(10., 6.), under="hull_iron", name="Deck", **PLATE)
    x, y = muzzle
    o = vec(x - sign * 22., y, -7.5)
    k.lathe(o - vec(0, 0, .2), UP, [(0, 0), (0, 8.2), (.5, 8.4), (1., 8.), (1., 0)], "hull_iron", "Pad", 56)
    k.turret(o, 5., "hull_skin", aim=(sign, 0, 0))
    f = Frame((0, 0, -7.45), (1, 0, 0), UP)
    for px, py, w, h, z in ((50., 34., 8., 6., 3.), (42., 50., 6., 8., 2.2), (62., 74., 7., 4., 1.6), (74., 46., 4., 5., 1.4)):
        k.pod(f, sign * px, py, w, h, z, .6, "hull_skin", 1.)
        k.pod(f.moved(0, 0, z), sign * px, py, w * .5, h * .5, .6, .15, "hull_iron", .4)
    for i, (px, py) in enumerate(((79., 58.), (72., 72.), (52., 76.5), (34., 65.), (74., 40.))):
        k.lamp(f, sign * px, py, 1.9, .8, .3, "lamp_red" if i == 1 else "lamp_amber")
    for (x0, y0), (x1, y1) in zip(plan, plan[1:]):
        t = vec(x1 - x0, y1 - y0, 0)
        L = float(np.linalg.norm(t))
        mid = vec((x0 + x1) / 2, (y0 + y1) / 2, -12.6)
        if np.linalg.norm(mid[:2]) < 62:
            continue
        n = vec(t[1], -t[0], 0) / L
        g = Frame(mid + n * .14, t, n)
        k.pod(g, 0, 0, L - 5., 4., .4, .12, "gun", .5)
        for d in (-.25, .25):
            k.lamp(g.moved(0, 0, .4), d * L, .8 if g.v[2] > 0 else -.8, L * .22, .6, .14, "lamp_white" if d > 0 else "lamp_amber")


def build():
    k = Kit(seed=21000, g=9., tints=WORN)
    core(k)
    center_gun(k)
    piers(k)
    bastion(k, "Fore", 1, (92.4, 64.8))
    bastion(k, "Rear", -1, (-82.5, 62.8))
    return k.finish()


SOCKETS = (("Weapon_Center", (37.4, 0, 48.3), 0.), ("Engine_Main", (-105.3, 0, -8.8), 180.)) + tuple((f"{n}_{side}", (x, s * y, z), yaw * (s if n.endswith("Flank") else 1)) for n, x, y, z, yaw in (
    ("Weapon_Flank", .9, 112.7, -6.8, 90.), ("Weapon_Bow", 92.4, 64.8, -2.8, 0.), ("Weapon_Aft", -82.5, 62.8, -2.8, 180.)) for side, s in (("L", 1), ("R", -1)))
COLLISION = (((-64., -64., -38.), (64., 64., 19.), 26.), ((-41., -41., 15.), (41., 41., 46.), 18.), ((-103., -20., -18.), (104., 20., 12.), 5.), ((-20., -108., -18.), (20., 108., 12.), 5.)) + tuple(
    ((min(a, b), min(c, d), -17.), (max(a, b), max(c, d), 0.), 14.) for a, b in ((24., 84.), (-24., -84.)) for c, d in ((22., 80.), (-22., -80.)))
LIVERY = {"soot": ((-92., -104., .4, .4, .2),), "rust": .5}
SHOTS = {"hero": ((170., -130., 130.), (0, 0, 0), 42), "nose": ((190., -50., 70.), (40., 0, 0), 40), "tail": ((-170., 100., 90.), (-30., 10., 0), 42), "deck": ((96., 100., 80.), (20., 24., 10.), 42)}
