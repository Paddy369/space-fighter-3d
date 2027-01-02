"""Syrrith Lotus: a carrier grown as an open flower. Two rings of petals surround one heart, and launch cradles run out between them."""

from math import cos, radians, sin

from hardsurface import vec
from syrrith_large import UP, LargeKit, bearing, pads

HEART = (0, 0, 4.)
CRADLES = (37.5, 72., 106., 138.)


def petal(k, b, r0, r1, w, z0, z1, mat, sag=0., sweep=0., **kw):
    """Petal at the plan angle `b` whose tip drifts toward the stern by `sweep` degrees."""
    def spot(t, r, z):
        a = radians(b + sweep * t * t)
        return r * cos(a), r * sin(a), z
    out, rise = bearing(b)[0], z1 - z0
    path = [spot(0, r0, z0), spot(.3, r0 + (r1 - r0) * .30, z0 + rise * .22 - sag), spot(.68, r0 + (r1 - r0) * .68, z0 + rise * .6 - sag), spot(1, r1, z1)]
    keys = [(0, w * .46, w * .46), (.25, w * .9, w * .9), (.48, w, w), (.76, w * .66, w * .66), (.92, w * .24, w * .24), (1, .14, .14)]
    return k.leaf(path, keys, mat, UP * (r1 - r0) - out * rise, **kw)


def flower(k):
    for i, (b, r1, sweep) in enumerate(((17, 78.5, 4), (52, 73, 8), (86, 68, 10), (119, 71, 8), (151, 82.6, 4))):
        k.prefix = f"Petal{'ABCDE'[i]}_"
        mat, bar = (("hull_lacquer", "hull_gem"), ("hull_gem", "hull_lacquer"))[i % 2]
        low = petal(k, b, 24, r1 * .955, 12.6, -8., -12.5, "hull_onyx", sweep=sweep, camber=.16, thick=.08, size=(9., 2.6), chevron=4.6, lit=2, edge="hull_bone", rim=.02, bend=13., name="Under")
        top = petal(k, b, 25, r1, 10.9, -2., -3.5, mat, sag=2.6, sweep=sweep, camber=.24, thick=.09, size=(9., 2.2), chevron=3.9, lit=2, rim=.045, tip=(.90, "hull_ivory"), ribs=8, bend=10., name="Main")
        k.keel(top, .03, .90, .36, n=24)
        k.vertebrae(top, .30, .80, 12, 3.0, bar)
        k.barbs(top, 3.9, .10, .84, .17, "hull_bone", 3, .045)
        for t0, t1 in ((.13, .43), (-.43, -.13)):  # Floating plates on both flanks near the root.
            k.scale(top, .15, .60, t0, t1, "hull_myrtle", lift=.06, reach=.55, rear=-.2, size=(7., 1.6))
        k.ribs_between(top, low, [.14 + .078 * j for j in range(9)], .30, .22, .34)
        k.ribs_between(top, low, [.14 + .078 * j for j in range(9)], -.30, -.22, .34)
        for side in (1, -1):
            k.comb(top, .28, .86, 11, side, 4., .27, .6)
    for i, b in enumerate((34.5, 69, 103, 135)):
        k.prefix = f"Crown{'ABCD'[i]}_"
        b = petal(k, b, 22.5, 47, 8.8, 1., 25, ("hull_gem", "hull_sage")[i % 2], sag=4.2, sweep=6, camber=.36, size=(7., 1.6), chevron=3., lit=2, rim=.045, tip=(.84, "hull_ivory"), ribs=6, bend=11., name="Crown")
        k.keel(b, .04, .84, .28, n=20)
        k.vertebrae(b, .28, .76, 9, 2.1, "hull_lacquer")
        k.barbs(b, 3., .10, .78, .15, ("hull_sage", "hull_gem")[i % 2], 2, .045)
    k.prefix = "Anther_"
    for b in (17, 52, 86, 119, 151):
        a = petal(k, b, 20, 35, 4.3, 5., 21, "hull_ivory", sag=2.6, camber=.5, size=(6., 1.2), chevron=2.4, lit=0, edge="hull_bone", bend=15., name="Anther")
        k.keel(a, .04, .9, .16, "hull_bone", n=14)
    k.prefix = "Calyx_"
    for i in range(7):  # Hanging sepals close the belly around the void.
        a = petal(k, 12 + i * 26, 20, 34, 6.6, -6, -27, "hull_onyx", camber=.3, size=(7., 1.8), chevron=3., lit=2, rim=.035, edge="hull_bone", under="hull_myrtle", bend=17., name="Calyx")
        k.keel(a, .04, .9, .2, "hull_gem", n=14)


def heart(k):
    k.prefix = "Heart_"
    k.core_heart(HEART, 7.9, 1.2, 10)
    c = vec(HEART)
    for i in range(9):  # Ribs from the petal roots across the void.
        e = bearing(10 + i * 20)[0]
        k.stem([e * 26.5 - UP * 2.4, e * 17.5 + UP * 5.5, c + e * 10.4 - UP * 1.9], [(0, 1.1), (.25, .62), (.8, .42), (1, .62)], "rib", "Filament", flutes=4, steps=9)
        if i % 2 == 0:
            k.stem([e * 26 - UP * 7.5, e * 16 - UP * 9.5, c + e * 4.6 - UP * 6.4], [(0, .9), (.25, .5), (.8, .36), (1, .5)], "rib_dark", "Filament", flutes=4, steps=8)
    k.prefix = "Ring_"
    for z, r, rad in ((-4.6, 24.6, 1.15), (.6, 23.4, .8)):  # Woven ring that carries the petals.
        pts = [bearing(a)[0] * r + UP * z for a in range(0, 181, 12)]
        k.stem(pts, [(0, rad), (.5, rad * 1.15), (1, rad)], "rib_dark", "Ring", n=10, flutes=5, twist=3.5, steps=52)


def cradles(k):
    """Open launch slots between the petals: a dark floor, two rails and a ladder of guide lights."""
    for i, b in enumerate(CRADLES):
        k.prefix = f"Bay{'ABCD'[i]}_"
        e, s = bearing(b)
        floor = k.leaf([e * 25 - UP * 6.4, e * 42 - UP * 7.2, e * 62 - UP * 8.], [(0, 4.6, 4.6), (.5, 5.2, 5.2), (1, 2.6, 2.6)], "hull_onyx", camber=.04, thick=.10, size=(6., 1.6), edge="hull_bone", rim=.05, bend=12., name="Floor")
        for j in range(9):
            p = e * (29.5 + j * 3.6) - UP * (5.35 + j * .2)
            w = 3.2 - .12 * j
            k.stem([p - s * w, p, p + s * w], [(0, .12), (.15, .36), (.85, .36), (1, .12)], "spring_glow", "Guide", n=6, steps=4, flat=.6, far=j % 2 == 0)
            if j % 2:
                k.stem([p - s * (w + 2.2) + UP * .6, p - UP * .9, p + s * (w + 2.2) + UP * .6], [(0, .2), (.5, .32), (1, .2)], "rib_dark", "Sleeper", n=6, steps=8)
        for side in (1, -1):
            k.stem([e * 26 + s * side * 4.6 - UP * 5.4, e * 45 + s * side * 4.9 - UP * 5.9, e * 64 + s * side * 2.6 - UP * 7.], [(0, .62), (.4, .5), (1, .16)], "rib", "Rail", flutes=4, steps=16)


def bow(k):
    k.prefix = "Bow_"
    c = k.leaf([(33, 0, 12.5), (47, 0, 9.5), (62, 0, 4.), (74.9, 0, -2.5)], [(0, .2, .2), (.35, 3.7, 3.7), (.7, 2.6, 2.6), (1, .14, .14)], "hull_ivory", camber=.45, size=(8., 1.5), edge="hull_bone", under="hull_onyx", solo=True, ribs=4, name="Crest")
    k.keel(c, .56, .95, .2, "hull_bone")
    k.eye(c.f(.40, 0, .1), 7.6, 1.15, "hull_lacquer", solo=True)
    k.stem([(27, 0, -1.5), (30, 0, 6.), (38, 0, 10.5)], [(0, 1.1), (.4, .7), (1, .5)], "rib", "Neck", flutes=5, steps=14)
    for x, f in ((45, .3), (56, .55)):
        p = k.touch(c, x, .8)
        k.stem([p, p + vec(-.5, 2., -2.2), (x - 1, 6.5, -4.6)], [(0, .32), (.5, .26), (1, .42)], "rib", "Stay", flutes=4, steps=10)


def stern(k):
    k.prefix = "Stern_"
    for (x, y, z, w), mat in (((-60, 0, -5, 8.4), "hull_sage"), ((-56, 10.6, -5.4, 6.6), "hull_lacquer")):
        k.slit((x, y, z), w, 1.5, 7.5, lip="hull_ivory", vanes=9)
        solo = {"solo": True} if y == 0 else {}
        for side, coat, edge in ((1, mat, "hull_ivory"), (-1, "hull_onyx", "hull_bone")):
            h = k.leaf([(x - 1.5, y, z + 1.8 * side), (x + 7, y, z + 3.9 * side), (x + 22, y * .95, z + 4.2 * side), (x + 36, y * .8, z + 2.2 * side)], [(0, w * .28, w * .28), (.22, w * .60, w * .60), (.6, w * .5, w * .5), (1, .2, .2)], coat, UP * side, .35, size=(6., 1.4), chevron=2.8, rim=.045, edge=edge, bend=12., name="Hood", **solo)
            k.keel(h, .03, .92, .2)
    for (a, b, c), mat in ((((-36, 5.3, .5), (-52, 6.6, 3.2), (-71, 7.6, 1.)), "hull_gem"), (((-38, 15.5, -.5), (-52, 17.2, 1.2), (-66, 18., -1.5)), "hull_ivory")):
        f = k.leaf([a, b, c], [(0, .2, .2), (.35, 2.7, 2.4), (1, .14, .14)], mat, camber=.4, size=(6., 1.3), chevron=2.6, rim=.05, tip=(.82, "hull_ivory"), ribs=3, bend=14., name="Tail")
        k.keel(f, .05, .8, .18)


def build():
    k = LargeKit(seed=229, g=5.6)
    for section in (flower, heart, cradles, bow, stern):
        section(k)
    return k.finish()


def bays():
    for name, i in (("Bay_Fore", 1), ("Bay_Aft", 2)):
        e = bearing(CRADLES[i])[0] * 60.
        yield name, e[0], e[1], -2.5


LIVERY = {"spill": ((HEART, 27., .30), ((-61, 0, -5), 6., .09), ((-57, 10.6, -5.4), 5., .09))}
SOCKETS = (("Engine_Core", (-60.1, 0, -5.), 180.), ("Engine_Wing_L", (-56.1, 10.6, -5.4), 180.), ("Engine_Wing_R", (-56.1, -10.6, -5.4), 180.)) + tuple((f"{n}_{side}", (x, s * y, z), 90. * s) for n, x, y, z in bays() for side, s in (("L", 1), ("R", -1)))
COLLISION = pads((0, 0, 4, 9, 9, 13, 5.), (54, 0, 4, 21, 4, 9, 2.), (-46, 0, -5, 15, 16, 6, 3.), (38, 12, -4, 12, 10, 6.5, 4.), (59, 20, -4, 13, 8, 6.5, 4.), (24, 32, -4, 11, 11, 6.5, 5.), (33, 50, -4, 9, 11, 6.5, 4.), (2, 40, -4, 11, 12, 6.5, 5.), (-1.5, 57, -4, 8, 11, 6.5, 4.),
                 (-20, 35, -4, 11, 11, 6.5, 5.), (-33, 50, -4, 9, 11, 6.5, 4.), (-37, 20, -4, 12, 11, 6.5, 5.), (-57, 29, -4, 13, 9, 6.5, 4.), (29, 21, 11, 8, 8, 9, 4.), (12, 34, 11, 8, 8, 9, 4.), (-9, 35, 11, 8, 8, 9, 4.), (-26, 25, 11, 8, 8, 9, 4.),
                 (25, 12, -15, 7, 7, 7, 3.), (12, 25, -15, 7, 7, 7, 3.), (-12, 25, -15, 7, 7, 7, 3.), (-25, 12, -15, 7, 7, 7, 3.))
SHOTS = {"concept": ((88, -128, 132), (0, 0, 0), 46), "bow": ((150, -60, 46), (6, 0, 0), 46), "tail": ((-142, -66, 62), (-6, 0, 0), 46), "deck": ((48, -52, 40), (4, -6, 2), 42)}
