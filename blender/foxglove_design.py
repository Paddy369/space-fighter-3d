"""Syrrith Foxglove: a torpedo bomber of three stacked petal pairs that open into a bell around its spines."""

from math import cos, radians, sin

from hardsurface import vec
from syrrith_kit import SyrrithKit

SPINES = ((0., .30, 6.9), (.86, .02, 6.1), (.46, -.66, 5.3))  # (y, z, tip x) of the torpedoes


def petals(k):
    k.prefix = "Petal_"
    low = k.blade([(-7.4, .75, -.75), (-3.5, 2.9, -1.05), (2., 4.15, -1.15), (6.6, 5.7, -.9), (9.1, 8.0, -.15)], [(0, .22), (.3, 1.25), (.6, 1.55), (.85, .95), (1, .016)], [(0, .08), (.4, .30), (1, .016)], "hull_myrtle",
                  bow=.35, roll=[(0, 10), (.6, -6), (1, -25)], skew=.2, size=(2.6, .55), ridge="rib", ribs=7, tip=(.88, "hull_jade"), name="Lower", decals=(("gills", .70, .25, 8, .9, .28), ("gills", .78, .22, 6, .6, .22)))
    main = k.blade([(-8.0, .85, .02), (-4.2, 2.5, .1), (.8, 3.25, .15), (5.2, 4.35, .2), (8.1, 6.35, .68)], [(0, .22), (.3, 1.15), (.55, 1.36), (.85, .80), (1, .016)], [(0, .08), (.4, .34), (1, .016)], "hull_fern",
                   bow=.4, roll=[(0, 0), (.6, -18), (1, -34)], skew=.25, size=(2.4, .50), ridge="rib", ribs=7, tip=(.90, "hull_ivory"), name="Main",
                   decals=(("speckle", .60, .03, 6.2, 1.15, .085, 30), ("speckle", .80, .05, 2.6, .8, .065, 14), ("pores", .42, .32, 9, 1.0, .034)))
    top = k.blade([(-8.7, .75, .82), (-5.6, 1.95, 1.2), (-1.6, 2.45, 1.28), (2.2, 2.65, 1.10), (4.7, 3.45, 1.1)], [(0, .16), (.35, .95), (.6, .92), (1, .014)], [(0, .06), (.4, .28), (1, .014)], "hull_emerald",
                  bow=.45, roll=[(0, -10), (1, -30)], skew=.2, size=(2.0, .42), ridge="rib", tip=(.86, "hull_ivory"), name="Upper", decals=(("gland", .62, .25, .20, .07), ("gland", .67, .24, .17, .06), ("gland", .72, .23, .14, .05)))
    for a, b, mat, lift in ((.06, .36, "hull_myrtle", .10), (.20, .54, "hull_jade", .055), (.42, .78, "hull_jade", .030)):  # Scales climb the hood.
        k.scale(top, a, b, -.36, .36, mat, lift=lift, h=.02, reach=.5, size=(1.8, .36))
    k.scale(main, .05, .34, -.34, .36, "hull_emerald", lift=.04, h=.02, reach=.5, size=(2., .45))
    k.scale(low, .08, .42, -.30, .40, "hull_emerald", lift=.04, h=.02, reach=.5, size=(2., .5))
    brow = k.blade([(-7.2, 1.85, 1.84), (-4.4, 2.65, 2.12), (-1.2, 2.95, 1.98)], [(0, .016), (.4, .32), (1, .014)], [(0, .014), (.4, .10), (1, .014)], "hull_ivory", edges=(False, False), bow=.4, roll=-30, size=(1.8, .5), busy=.4, name="Brow")
    for f, q in ((.25, (-5.6, 2.3, 1.3)), (.5, (-4.2, 2.5, 1.4)), (.75, (-2.6, 2.7, 1.35))):
        k.strut(brow.at(brow.length * f, 1.), q, .05)
    k.seeds(low, .50, .80, -.12, 5, .24, .075)
    k.seeds(top, .76, .92, .05, 3, .16, .05)
    # Struts between the three layers.
    for x in (-5.4, -3., -.5, 2., 4.9):
        k.strut(low.near(x, 0., -.06), main.near(x + .2, 1., .04), .085, (-.12, .15, 0))
        if x < 3:
            k.strut(main.near(x, 0., -.06), top.near(x + .1, 1., .04), .075, (-.10, .10, 0))
    return main, top


def throat(k, petal):
    """Ribbed magazine with five torpedo spines; the keel stays open below the heart."""
    k.prefix = "Spine_"
    for y, z, x1 in SPINES:
        k.stem([(-2.6, y, z), (x1, y, z)], [(0, .10), (.06, .22), (.55, .235), (.84, .15), (1, .05)], "rib_dark", "Torpedo", n=24, flutes=6, depth=.24, twist=.35)
        k.stem([(x1 - .55, y, z), (x1 + .32, y, z)], [(0, .04), (.35, .13), (1, .012)], "spring_glow", "Warhead", n=16, flutes=4, depth=.12, steps=8)
        for f, r in ((.10, .30), (.40, .315), (.70, .28)):
            x = -2.6 + (x1 + 2.6) * f
            k.stem([(x - .22, y, z), (x + .22, y, z)], [(0, .22), (.12, r), (.55, r * .96), (1, .20)], "hull_bone", "Collar", flutes=0, n=16, steps=8)
        for i in range(3):
            a = radians(90 + 120 * i)
            o = vec(0, cos(a), sin(a))
            if y == 0 and o[1] < -1e-6:
                continue
            p = [vec(x1 - 1.5, y, z) + o * .17, vec(x1 - .8, y, z) + o * .24, vec(x1 - .1, y, z) + o * .10]
            k.stem(p, [(0, .02), (.35, .10), (1, .01)], "hull_ivory", "Sepal", n=8, flat=.3, steps=8, up=o)
    k.prefix = "Throat_"
    for x in (-1.9, .6, 3.0):
        a = petal.near(x, 1.44, .0)
        k.stem([a, (x + .05, 1.55, -.55), (x + .15, .8, -1.12), (x + .15, 0, -1.25), (x + .15, -.8, -1.12), (x + .05, -1.55, -.55), a * (1, -1, 1)], [(0, .05), (.15, .10), (.5, .12), (.85, .10), (1, .05)], "rib", "Hoop", flutes=4, steps=30, solo=True)
        for y, z, x1 in SPINES:
            if x < x1:
                k.strut((x + .12, y, z - .2), (x + .15, y * 1.05, -1.2 + .18 * y), .045)
    k.stem([(-5.2, 0, -1.0), (-1., 0, -1.32), (3.4, 0, -1.30)], [(0, .06), (.4, .15), (1, .05)], "rib_dark", "Keelson", flutes=5)


def heart(k, petal):
    k.prefix = "Heart_"
    k.heart((-6.9, 0, .1), (-3.35, 0, .15), .84)
    for x, y, tx, ty in ((-6.2, 1.5, -6.3, .55), (-5.2, 1.9, -5.3, 1.1), (-4.1, 2.1, -4.3, .98), (-3.3, 2.2, -3.2, .25)):
        k.strut((x, y, .15), (tx, ty, .18), .07, (0, 0, .22))
    beak = k.blade([(-3.4, 0, 1.15), (-2.2, 0, 1.50), (.5, 0, 1.12)], [(0, .12), (.35, .50), (1, .016)], [(0, .05), (.35, .20), (1, .014)], "hull_ivory", edge="hull_jade", bow=.4, size=(1.1, .4), solo=True, ribs=3, name="Beak")
    k.eye(beak.f(.36, 0, .018), 1.05, .22, "hull_myrtle", solo=True)
    for x, tx in ((-2.9, -3.2), (-1.8, -1.6)):
        k.stem([(x, 0, 1.30), (x - .05, 1.1, 1.62), petal.near(tx, -.40, -.04)], [(0, .07), (.5, .06), (1, .05)], "rib", "Yoke", flutes=4, steps=12)


def tail(k):
    k.prefix = "Tail_"
    for a, coat in ((-34, "hull_night"), (4, "hull_myrtle"), (42, "hull_emerald")):
        q = sin(radians(a))
        k.blade([(-7.0, 1.2, .3 * q), (-8.7, 2.25, 1.2 * q), (-10.5, 2.9 - .5 * abs(q), 2.6 * q)], [(0, .16), (.35, .42), (1, .014)], [(0, .06), (.35, .10), (1, .014)], coat, bow=.35, roll=a, size=(1.6, .3), tip=(.80, "hull_ivory"), bend=8., name="Barb")
    k.slit((-9.15, 1.18, .12), 1.45, .24, 1.3, sheath="hull_fern")
    k.stem([(-8.1, 1.15, .12), (-7.4, 1.0, .1), (-6.6, .3, .1)], [(0, .2), (1, .34)], "rib_dark", "Feed", flutes=4, flat=.8)
    k.stem([(-8.2, 0, .1), (-7.3, 0, .1), (-6.5, 0, .1)], [(0, .05), (.5, .34), (1, .12)], "rib_dark", "Calyx", flutes=8, depth=.25, twist=.2)
    k.strut((-7.5, 0, .1), (-8.3, 1.0, .12), .10)


def build():
    k = SyrrithKit(seed=71, g=1.4)
    main, top = petals(k)
    throat(k, main)
    heart(k, top)
    tail(k)
    k.prefix = "Gun_"
    k.thorn((6.9, 5.35, .28), (10.5, 6.15, .30), .15)
    k.strut((7.3, 5.45, .28), (7.1, 5.7, .50), .09)
    return k.finish()


LIVERY = {"spill": (((-5.1, 0, .15), 3.2, .10), ((-9.3, 1.18, .12), 1.2, .08))}
SOCKETS = (("Engine_Wing_L", (-9.17, 1.18, .12), 180), ("Engine_Wing_R", (-9.17, -1.18, .12), 180), ("Weapon_Wing_L", (10.52, 6.15, .30), 0), ("Weapon_Wing_R", (10.52, -6.15, .30), 0))
COLLISION = [((-10.4, .1, -1.6), (-6.6, 3., 1.9), .6), ((-10.4, -3., -1.6), (-6.6, -.1, 1.9), .6), ((-6.8, 1.2, -1.6), (-1., 4.4, 2.2), .6), ((-6.8, -4.4, -1.6), (-1., -1.2, 2.2), .6),
             ((-1., 1.9, -1.6), (4.6, 6., 1.7), .6), ((-1., -6., -1.6), (4.6, -1.9, 1.7), .6), ((4.6, 3.3, -1.3), (9.2, 8.2, 1.), .6), ((4.6, -8.2, -1.3), (9.2, -3.3, 1.), .6), ((-3.4, -1.2, -1.4), (6.6, 1.2, .6), .3)]
SHOTS = {"concept": ((9.5, -19., 21.), (.5, -1.3, -.2), 36), "bow": ((18., -7., 6.), (2., -.2, 0), 42), "tail": ((-18.5, -10., 9.), (-3.2, -.3, 0), 44), "deck": ((4.2, -9., 9.5), (-2.4, -.6, 0), 42), "throat": ((12.5, -2.5, 3.4), (1.5, 0, 0), 46)}
