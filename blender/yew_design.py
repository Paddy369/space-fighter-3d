"""Syrrith Yew: a destroyer shaped as a spear. Two sabre blades close around a spinal beam, and ranks of needles fletch its shaft."""

from math import cos, radians, sin

from hardsurface import vec
from syrrith_large import LargeKit

HEART = (-2., 0, .5)
SABRE = [(-10, 2.4, 0), (1, 7.2, .6), (13, 8.0, .8), (28, 5.1, .4), (41.9, .95, -.5)]
MUZZLE = (29.5, 0, .1)


def sabres(k):
    k.prefix = "Sabre_"
    keys = [(0, .8, .8), (.16, 3.2, 2.1), (.5, 2.9, 1.6), (.8, 1.7, .9), (1, .1, .1)]
    low = k.leaf([(x - 3, y + 1., z - 2.1) for x, y, z in SABRE[:-1]] + [(35.5, 2.9, -2.)], keys, "hull_onyx", (0, .8, 1), .3, size=(4.4, 1.2), chevron=3., lit=2, edge="hull_bone", rim=.02, name="Under")
    top = k.leaf(SABRE, keys, "hull_lacquer", (0, .75, 1), .34, size=(5., 1.2), chevron=2.6, rim=.045, tip=(.91, "hull_ivory"), ribs=12, name="Main")
    k.keel(top, .04, .9, .17)
    k.vertebrae(top, .40, .87, 17, 1.05, "hull_onyx")
    k.barbs(top, 2.6, .10, .80, .10, "hull_onyx", 2)
    k.scale(top, .15, .46, .08, .42, "hull_gem", lift=.05, reach=.6, rear=-.2, size=(3.6, .9))
    k.scale(top, .50, .84, .12, .42, "hull_gem", lift=.05, reach=.6, rear=-.2, size=(3.6, .9))
    cap = k.leaf([(-14, 2.8, 2.2), (-4, 7.4, 3.3), (7, 9.5, 3.1), (18, 8.8, 1.9)], [(0, .1, .1), (.3, 2.2, 1.4), (.65, 1.6, 1.1), (1, .1, .1)], "hull_myrtle", (0, .8, 1), .36, size=(3.6, .9), chevron=1.9, rim=.05, ribs=5, name="Cap")
    k.keel(cap, .06, .92, .12)
    k.barbs(cap, 1.9, .12, .78, .07, "hull_gem", 2, .05)
    k.ribs_between(top, low, (.14, .25, .36, .47, .58, .69, .80), .3, .1, .2)
    k.ribs_between(cap, top, (.2, .4, .6, .8), 0., .16, .15)
    k.comb(top, .14, .80, 14, 1, 2.6, .16)
    k.reach(top, (.09, .15, .21, .27), -1, HEART, 2.9, .22)
    return top


def spine(k, top):
    """Fluted beam needle in the void, bound by collars and carried on bowed ribs."""
    k.prefix = "Spine_"
    k.stem([(0, 0, .2), (12, 0, .2), (26.5, 0, .1)], [(0, .9), (.1, .62), (.7, .40), (1, .30)], "rib_dark", "Needle", flutes=6, twist=.5, steps=40)
    for z in (1., -.6):
        k.stem([(.5, 0, .2 + .9 * z), (9, 0, .2 + 1.05 * z), (23, 0, .1 + .34 * z)], [(0, .16), (.3, .28), (1, .07)], "rib", "Rail", n=8)
    k.stem([(.5, .95, .2), (9, 1.05, .2), (23, .36, .1)], [(0, .16), (.3, .28), (1, .07)], "rib", "Rail", n=8)
    k.stem([(24.5, 0, .1), (27, 0, .1), MUZZLE], [(0, .05), (.4, .62), (1, .03)], "heart_core", "Lance", flutes=4, depth=.14, steps=10)
    for i in range(3):
        d = vec(0, *((1, 0), (0, 1), (0, -1))[i])
        k.stem([vec(23, 0, .1) + d * .35, vec(25.2, 0, .1) + d * .95, vec(28.2, 0, .1) + d * .42], [(0, .06), (.4, .17), (1, .03)], "hull_ivory", "Claw", n=8, flat=.5, up=d)
    for i, x in enumerate((4.5, 8.5, 12.5, 16.5, 20.)):
        q = 1.28 - .17 * i
        k.stem([(x, 0, .2 + q), (x - .2, .74 * q, .2 + .74 * q), (x - .2, q, .2), (x - .2, .74 * q, .2 - .74 * q), (x, 0, .2 - q)], [(0, .17), (.5, .24), (1, .17)], "rib_dark", "Collar", n=6, steps=12, up=(1, 0, 0))
        p = top.at((.32 + .095 * i) * top.length, 1.36)
        k.stem([p, p * .55 + vec(x, 0, 1.4) * .45, (x, q, .2)], [(0, .24), (.4, .15), (1, .20)], "rib", "Bow", flutes=4, steps=12)
    for x in (2.6, 6.5, 10.5, 14.5):
        k.stem([(x - 1.5, 0, 1.2 - .02 * x), (x, 0, 1.75 - .03 * x), (x + 1.5, 0, 1.2 - .03 * x)], [(0, .05), (.5, .46), (1, .05)], "hull_ivory", "Bud", n=10, steps=10, flat=.6)
        k.stem([(x - .5, 0, 1.95 - .03 * x), (x + .5, 0, 1.95 - .03 * x)], [(0, .03), (.5, .15), (1, .03)], "spring_glow", "BudLight", n=8, steps=6)


def shaft(k):
    k.prefix = "Shaft_"
    k.stem([(-5, 0, .2), (-22, 0, .1), (-38.5, 0, 0)], [(0, .7), (.12, 2.0), (.6, 1.7), (1, .9)], "rib_dark", "Core", flutes=9, depth=.16, steps=30)
    for i in range(9):  # Overlapping bracts, each proud of the one ahead.
        x, w = -7.5 - i * 3.45, 3.3 - i * .17
        k.leaf([(x + 4.5, .7, 2.0 - .1 * i), (x, 1.25, 2.9 - .13 * i), (x - 5, 1.35, 2.5 - .13 * i)], [(0, .1, .1), (.45, w * .78, w * .44), (1, .1, .1)], ("hull_lacquer", "hull_myrtle")[i % 2], (0, .5, 1), .55, size=(2.6, .7), chevron=1.7, rim=.05, edges=(True, False), bend=14., name="Bract")
        k.leaf([(x + 4.5, .7, -1.5), (x, 1.2, -2.2), (x - 5, 1.1, -1.8)], [(0, .1, .1), (.45, w * .6, w * .6), (1, .1, .1)], "hull_onyx", (0, .5, -1), .5, size=(2.6, .9), edge="hull_bone", bend=16., name="Sheath")
    for i in range(9):
        x, a, high = -4. - i * 3.0, radians(45 - i * 1.9), i % 2 == 0
        L, d = 21.5 - i * 1.45, vec(-cos(a), sin(a), .12 if high else -.15)
        p = vec(x, 1.7, .7 if high else -1.1)
        b = k.leaf([p, p + d * L * .35 + vec(0, .8, .5), p + d * L * .7 + vec(-.3, .6, .3), p + d * L - vec(1., 0, 0)], [(0, .25, .25), (.28, 1.3, 1.1), (.72, .95, .85), (1, .1, .1)], ("hull_gem", "hull_myrtle")[i % 2], camber=.4, thick=.14, size=(2.8, .6), chevron=1.5, lit=3, rim=.06, tip=(.80, "hull_ivory"), bend=10., name="Needle")
        k.keel(b, .08, .8, .08, n=14)
    fin = k.leaf([(-11, 0, 2.7), (-20, 0, 6.6), (-31, 0, 9.4), (-41.9, 0, 9.2)], [(0, .2, .2), (.3, 2.2, 1.9), (.7, 1.4, 1.3), (1, .1, .1)], "hull_lacquer", (0, 1, 0), 0., .13, size=(4, .9), chevron=2.2, rim=.05, tip=(.86, "hull_ivory"), under="hull_lacquer", solo=True, name="Fin")
    k.keel(fin, .06, .84, .12)


def heart(k, top):
    k.prefix = "Heart_"
    k.core_heart(HEART, 2.35, 1.2, 9)
    k.prefix = "Crest_"
    c = k.leaf([(24, .0, 2.5), (29.5, 0, 2.9), (35.5, 0, 2.5), (40, 0, 1.9)], [(0, .1, .1), (.35, 1.25, 1.25), (.7, .95, .95), (1, .1, .1)], "hull_ivory", camber=.5, size=(3.2, .7), edge="hull_bone", under="hull_onyx", solo=True, name="Crest")
    k.eye(c.f(.46, 0, .05), 3.6, .6, "hull_lacquer", solo=True)
    for x, r in ((27., .2), (30.5, .18), (34., .16), (37., .14)):
        p, q = k.touch(c, x, .72), k.touch(top, x + 1.5, 1.4, .5)
        k.stem([p, (p + q) / 2 + vec(-.3, 0, .9), q], [(0, r), (.5, r * .8), (1, r * 1.3)], "rib", "Stay", flutes=4, steps=10)


def stern(k):
    k.prefix = "Stern_"
    k.slit((-39.7, 0, 0), 3.4, .66, 3.4, lip="hull_ivory")
    k.slit((-36.6, 3.4, -.1), 2.5, .5, 2.8, lip="hull_ivory", roll=10)
    k.leaf([(-37.2, 3.4, .7), (-33, 3.0, 1.3), (-27, 2.2, 1.0)], [(0, 1.0, 1.0), (.3, 1.6, 1.6), (1, .1, .1)], "hull_gem", camber=.35, size=(2., .6), name="Hood")
    k.leaf([(-37, 3.4, -.8), (-33, 3.0, -1.5), (-27, 2.2, -1.2)], [(0, .9, .9), (.3, 1.4, 1.4), (1, .1, .1)], "hull_onyx", (0, 0, -1), .35, size=(2., .7), edge="hull_bone", name="Chin")
    k.prefix = "Gun_"
    for y, z, x0, x1, r in ((11.6, 2.9, 1., 15., .42), (12.4, 1.5, -1., 11.5, .36)):
        k.thorn((x0, y, z), (x1, y, z), r)
        for s in (1.5, 5.):
            k.strut((x0 + s, y, z), (x0 + s - 1., y - 2.6, z - .3), .2, (0, 0, -.3))


def build():
    k = LargeKit(seed=223, g=3.8)
    top = sabres(k)
    spine(k, top)
    shaft(k)
    heart(k, top)
    stern(k)
    return k.finish()


LIVERY = {"spill": ((HEART, 10., .30), ((28, 0, .1), 6., .18), ((-40.6, 0, 0), 3.2, .09))}
SOCKETS = (("Engine_Main", (-39.8, 0, 0), 180.), ("Engine_Wing_L", (-36.7, 3.4, -.1), 180.), ("Engine_Wing_R", (-36.7, -3.4, -.1), 180.), ("Weapon_Battery_L", (15.05, 11.6, 2.9), 0.), ("Weapon_Battery_R", (15.05, -11.6, 2.9), 0.), ("Weapon_Spine", (29.6, 0, .1), 0.))
COLLISION = [((-39.5, -4.4, -3.4), (-4, 4.4, 4.2), 1.5), ((-42, -1., 4.), (-20, 1., 10.8), .4)] + [b for s in (1, -1) for b in (
    ((-10, min(s * 1.8, s * 10.8), -3.2), (8, max(s * 1.8, s * 10.8), 4.4), 1.5), ((8, min(s * 4.9, s * 11.2), -3.2), (22, max(s * 4.9, s * 11.2), 4.), 1.5), ((22, min(s * 1.2, s * 8.2), -2.8), (41.5, max(s * 1.2, s * 8.2), 2.6), 1.2), ((-36, min(s * 4., s * 15.), -3.2), (-10, max(s * 4., s * 15.), 3.4), 1.4))]
SHOTS = {"concept": ((42, -62, 66), (1, 0, 0), 43), "bow": ((72, -26, 20), (8, 0, 0), 46), "tail": ((-68, -32, 30), (-10, 0, 0), 46), "deck": ((20, -22, 19), (4, -1, .5), 42)}
