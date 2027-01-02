"""Syrrith Banyan: an orbital starbase. Eight trunks stand around one great heart, split arms hold the docks and roots hang below."""

from math import pi, sin

import numpy as np

from hardsurface import vec
from syrrith_large import UP, LargeKit, bearing, pads

HEART = (0, 0, 9.)


def crown(k):
    for i, b in enumerate((22.5, 67.5, 112.5, 157.5)):
        k.prefix = f"Trunk{'ABCD'[i]}_"
        e, s = bearing(b)
        P = [e * 38 - UP * 16, e * 29 + UP * 2, e * 26 + UP * 20, e * 31 + UP * 42, e * 53 + UP * 60]
        keys = [(0, 5, 5), (.2, 6.8, 6.8), (.45, 4.6, 4.6), (.72, 4.3, 4.3), (1, .19, .19)]
        ups = [(0, e), (.25, e), (.5, e), (.75, e * .9 - UP * .5), (1, e * .4 - UP)]
        bark = k.leaf([p + e * 4.2 - UP * 2 for p in P[:-1]] + [e * 48 + UP * 51], [(a, l * 1.15, r * 1.15) for a, l, r in keys], ("hull_onyx", "hull_myrtle")[i % 2], ups, .3, size=(9., 2.2), chevron=4.2, lit=2, rim=.035, bend=12., name="Bark")
        k.keel(bark, .04, .92, .42, "hull_bone", n=26)
        k.barbs(bark, 4.2, .08, .86, .2, ("hull_lacquer", "hull_gem")[i % 2], 3, .035)
        k.vertebrae(bark, .10, .46, 8, 2.5, "hull_lacquer")
        for t0, t1 in ((.14, .42), (-.42, -.14)):
            k.scale(bark, .10, .40, t0, t1, ("hull_lacquer", "hull_gem")[i % 2], lift=.06, reach=.6, rear=-.2, size=(7., 1.7))
        heartwood = k.leaf(P, keys, ("hull_lacquer", "hull_gem")[i % 2], [(f, -u) for f, u in ups], -.28, size=(9., 2.), chevron=3.8, lit=2, rim=.045, tip=(.90, "hull_ivory"), bend=12., name="Heartwood")
        k.keel(heartwood, .04, .9, .36, n=26)
        k.vertebrae(heartwood, .12, .80, 13, 2.4, ("hull_gem", "hull_lacquer")[i % 2])
        k.ribs_between(bark, heartwood, (.12, .24, .36, .48, .6, .72), .3, .9, .4)
        k.ribs_between(bark, heartwood, (.12, .24, .36, .48, .6, .72), -.3, 1.1, .4)
        for side in (1, -1):  # Forked boughs at the top.
            t = bearing(b + side * 21)[0]
            bough = k.leaf([P[2] + s * side * 3 + e, P[3] + s * side * 5 + UP, t * 44 + UP * 51, t * (67 + 3 * (i % 2)) + UP * 52], [(0, 1.2, 1.2), (.35, 3.3, 3.3), (.7, 2.9, 2.9), (1, .19, .19)], ("hull_gem", "hull_sage")[i % 2], [(0, -e), (.4, UP - e * .5), (1, UP)], .34, size=(7., 1.5), chevron=3., lit=3, rim=.055, tip=(.84, "hull_ivory"), bend=15., name="Bough")
            k.keel(bough, .05, .84, .26, n=20)
            k.barbs(bough, 3., .30, .78, .14, "hull_lacquer", 2, .055)


def arms(k):
    """Four kinds of split arm, each around an open docking void."""
    for b, r1, mat in ((0, 94.9, "hull_gem"), (45, 88, "hull_lacquer"), (90, 84, "hull_gem"), (135, 88, "hull_lacquer")):
        e, s = bearing(b)
        for side in (1,) if b == 0 else (1, -1):
            k.prefix = f"Arm{b}{'ab'[side < 0]}_"
            P = [e * 34 + s * side * 7 - UP * 7, e * 50 + s * side * 12.5 - UP * 4, e * 70 + s * side * 9.5 - UP * 4, e * r1 + s * side * .75 - UP * 9]
            keys = [(0, 3.4, 3.4), (.3, 5., 5.), (.65, 3.6, 3.6), (1, .19, .19)]
            low = k.leaf([p - UP * 3.6 - e * 2 for p in P], [(a, l * 1.15, r * 1.15) for a, l, r in keys], "hull_onyx", camber=.2, size=(8., 2.), chevron=3.8, lit=2, edge="hull_bone", rim=.03, bend=15., name="Under")
            top = k.leaf(P, keys, mat, camber=.36, size=(8., 1.7), chevron=3.2, lit=2, rim=.05, tip=(.89, "hull_ivory"), ribs=5, bend=12., name="Main")
            k.keel(top, .04, .88, .28, n=22)
            k.vertebrae(top, .18, .80, 10, 1.8, ("hull_lacquer", "hull_gem")[mat == "hull_lacquer"])
            k.barbs(top, 3.2, .10, .82, .16, "hull_lacquer" if mat == "hull_gem" else "hull_gem", 2, .05)
            k.ribs_between(top, low, [.14 + .1 * j for j in range(7)], .3, .2, .36)
            k.ribs_between(top, low, [.19 + .1 * j for j in range(7)], -.3, -.2, .36)
            k.comb(top, .26, .88, 9, -side, 4.4, .32, .8)
    k.prefix = "Wreath_"
    for i in range(7):  # Woven blades at the foot of the crown.
        b0 = -2 + i * 20.5
        pts = [bearing(b0 + 58 * t)[0] * (36 + 7 * t + 3 * sin(t * pi)) + UP * (-11 + (4 if i % 2 else -2) * sin(t * pi) - 2 * t) for t in np.linspace(0, 1, 6)]
        w = k.leaf(pts, [(0, .5, .5), (.3, 4.4, 4.4), (.7, 3.4, 3.4), (1, .19, .19)], ("hull_myrtle", "hull_olivine", "hull_lacquer")[i % 3], camber=.35, size=(8., 1.8), chevron=3.4, lit=2, rim=.045, bend=16., name="Wreath")
        k.keel(w, .05, .9, .24, n=22)
    k.stem([bearing(a)[0] * 35 - UP * 13 for a in range(0, 181, 12)], [(0, 1.7), (.5, 1.9), (1, 1.7)], "rib_dark", "Ring", n=10, flutes=5, twist=4., steps=52)


def heart(k):
    k.prefix = "Heart_"
    k.core_heart(HEART, 11., 1.3, 12)
    c = vec(HEART)
    for i in range(10):
        e = bearing(9 + i * 18)[0]
        k.stem([e * 36 - UP * 9, e * 26 + UP * 2, c + e * 14.5 - UP * 2.6], [(0, 1.5), (.25, .85), (.8, .55), (1, .85)], "rib", "Filament", flutes=4, steps=9)
        k.stem([e * 34 - UP * 12, e * 22 - UP * 17, c + e * 5. - UP * 16.5], [(0, 1.3), (.25, .75), (.8, .5), (1, .7)], "rib_dark", "Filament", flutes=4, steps=8)


def roots(k):
    k.prefix = "Root_"
    for i, L in enumerate((64, 46, 58, 40, 62, 44, 58, 46, 66)):
        e, s = bearing(8 + i * 20.5)
        r = 32 if i % 2 else 24
        a = k.leaf([e * r - UP * 13, e * (r + 5) - UP * (13 + L * .28), e * r * .9 + s * 3 - UP * (13 + L * .66), e * r * .45 + s * 5 - UP * (13 + L)], [(0, 2.8, 2.8), (.3, 2.8, 2.8), (.7, 1.5, 1.5), (1, .19, .19)], ("hull_olivine", "hull_myrtle", "hull_lacquer")[i % 3], e, .55, size=(7., 1.4), chevron=2.8, lit=2, rim=.055, bend=16., name="Root")
        k.keel(a, .05, .92, .22, n=18)
        for j in range(2):
            k.stem([e * (r - 3 - j * 3) + s * 4 - UP * 14, e * (r - 2) + s * (6 + j * 2) - UP * (14 + L * .3), e * r * .6 + s * 3 - UP * (14 + L * (.55 + .2 * j))], [(0, .75), (.5, .42), (1, .12)], "rib", "Tendril", n=5, steps=9)


def bow(k):
    k.prefix = "Bow_"
    c = k.leaf([(44, 0, 1.), (60, 0, 4.2), (78, 0, .5), (92.5, 0, -6.5)], [(0, .3, .3), (.35, 4.4, 4.4), (.7, 3., 3.), (1, .19, .19)], "hull_ivory", camber=.5, size=(9., 1.7), edge="hull_bone", under="hull_onyx", solo=True, ribs=4, name="Crest")
    k.keel(c, .6, .95, .24, "hull_bone")
    k.eye(c.f(.42, 0, .12), 9.5, 1.45, "hull_lacquer", solo=True)
    for x in (54, 66, 76):
        p = k.touch(c, x, .8)
        k.stem([p, p + vec(-1., 2.2, -1.2), (x + 1, 9. - .1 * (x - 54), -3.2)], [(0, .42), (.5, .32), (1, .5)], "rib", "Stay", flutes=4, steps=10)


def stern(k):
    k.prefix = "Stern_"
    for x, y, w, mat in ((-56, 0, 11., "hull_gem"), (-52, 14.5, 8., "hull_lacquer")):
        solo = {"solo": True} if y == 0 else {}
        k.slit((x, y, -9), w, 1.9, 9., lip="hull_ivory", vanes=9)
        for side, coat, edge in ((1, mat, "hull_ivory"), (-1, "hull_onyx", "hull_bone")):
            h = k.leaf([(x - 1.5, y, -9 + 2.3 * side), (x + 8, y, -9 + 4.6 * side), (x + 20, y, -9 + 3.6 * side)], [(0, w * .30, w * .30), (.35, w * .62, w * .62), (1, w * .3, w * .3)], coat, UP * side, .35, size=(7., 1.6), chevron=3., rim=.05, edge=edge, bend=12., name="Hood", **solo)
            k.keel(h, .03, .95, .24)
    for y, x1, z, mat in ((8, -94.9, 1., "hull_lacquer"), (23, -74., -1., "hull_gem")):
        t = k.leaf([(-34, y, -4), (-52, y * 1.12, 3.5), (x1 + 16, y * 1.16, 4.5), (x1, y * 1.05, z)], [(0, 2.4, 2.4), (.35, 4.8, 4.8), (.7, 3., 3.), (1, .19, .19)], mat, camber=.35, size=(8., 1.7), chevron=3.2, lit=2, rim=.05, tip=(.86, "hull_ivory"), ribs=5, bend=13., name="Tail")
        k.keel(t, .05, .84, .28, n=20)
        k.vertebrae(t, .2, .76, 8, 1.9, "hull_olivine")
        k.barbs(t, 3.2, .1, .8, .16, "hull_gem" if y == 8 else "hull_lacquer", 2, .05)


def guns(k):
    k.prefix = "Gun_"
    for name, a, b in GUNS:
        a, b = vec(a), vec(b)
        k.thorn(a, b, .85)
        d = (b - a) / 20.
        side = {"Mandible": vec(-2, -3., -.3), "Wing": vec(-3., -2, -.3), "Crown": vec(-6., -1.5, 0)}[name]
        for s in (2., 6.5):
            k.stem([a + d * s, a + d * s + side * .5 + UP * .6, a + d * (s - 1) + side], [(0, .36), (.5, .28), (1, .45)], "rib", "Mount", flutes=4, steps=8)


GUNS = (("Mandible", (48, 21.5, -5), (68, 21.5, -5)), ("Wing", (21.5, 47, -5), (21.5, 67, -5)), ("Crown", (36, 15.5, 34), (56, 15.5, 34)))


def build():
    k = LargeKit(seed=233, g=6.6)
    for section in (crown, arms, heart, roots, bow, stern, guns):
        section(k)
    return k.finish()


LIVERY = {"spill": ((HEART, 40., .30), ((-58, 0, -9), 8., .09), ((-54, 14.5, -9), 6., .09))}
SOCKETS = (("Engine_Core", (-56.1, 0, -9.), 180.),) + tuple((f"Engine_Wing_{side}", (-52.1, 14.5 * s, -9.), 180.) for side, s in (("L", 1), ("R", -1))) + tuple(
    (f"Weapon_{n}_{side}", (x + .1 * (n != "Wing"), s * (y + .1 * (n == "Wing")), z), 90. * s if n == "Wing" else 0.) for n, _, (x, y, z) in GUNS for side, s in (("L", 1), ("R", -1)))
COLLISION = pads((0, 0, 9, 12, 12, 19, 7.), (0, 0, -32, 22, 22, 18, 10.), (-48, 0, -8, 12, 24, 7, 4.), (-68, 9, 2, 18, 6, 4, 2.), (-58, 24, 2, 14, 6, 4, 2.), (68, 0, 1, 18, 4, 5, 2.), (88, 0, -8, 7, 4, 4, 2.),
                 *((sx * x, y, 16, 6, 6, 32, 3.) for sx in (1, -1) for x, y in ((28.6, 12), (12, 28.6))), *((sx * x, y, 51, 12, 12, 7, 5.) for sx in (1, -1) for x, y in ((49, 13), (35, 35), (10, 49))),
                 (50, 12.5, -8, 11, 6, 6, 3.), (72, 9, -8, 12, 5, 5, 3.), *((sx * x, y, -8, a, b, 6, 4.) for sx in (1, -1) for x, y, a, b in ((44, 26, 9, 9), (26, 44, 9, 9), (56, 43, 9, 9), (43, 56, 9, 9), (12.5, 50, 6, 11), (7, 72, 6, 12))))
SHOTS = {"concept": ((142, -238, 102), (0, 0, -8), 42), "bow": ((262, -76, 90), (0, 0, -8), 42), "tail": ((-250, -110, 108), (0, 0, -8), 42), "deck": ((75, -62, 48), (10, -14, 6), 42)}
