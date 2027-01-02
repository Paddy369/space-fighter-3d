"""Syrrith Willow: a frigate grown as one long leaf split down the middle, trailing thin fronds behind its drives."""

from hardsurface import vec
from syrrith_large import LargeKit

HEART = (6.5, 0, .7)
LEAF = [(-12, 4.2, .8), (-2, 6.0, 1.2), (8, 6.0, 1.1), (20, 3.4, .2), (30.9, .16, -1.)]


def leaves(k):
    k.prefix = "Leaf_"
    keys = [(0, .5, .7), (.12, 2.2, 1.7), (.36, 4.3, 3.0), (.60, 3.7, 2.5), (.84, 1.5, 1.0), (1, .05, .05)]
    low = k.leaf([(max(x - 2.5, -11.), y * 1.25 + .6, z - 1.9) for x, y, z in LEAF[:-1]] + [(25.5, 2.3, -2.1)], [(a, b * 1.1, c * 1.1) for a, b, c in keys], "hull_onyx", (0, .34, 1), .22, size=(3., .9), edge="hull_bone", rim=.02, busy=2, name="Under", lit=3, chevron=2.6)
    top = k.leaf(LEAF, keys, "hull_lacquer", (0, .30, 1), .30, size=(4.2, 1.15), chevron=2.3, rim=.045, tip=(.90, "hull_ivory"), ribs=9, busy=2.4, name="Main")
    k.keel(top, .05, .88, .15)
    k.vertebrae(top, .36, .84, 15, .95, "hull_myrtle")
    k.barbs(top, 2.3, .10, .74, .09, "hull_onyx", 2)
    cap = k.leaf([(-15, 5.6, 2.3), (-7, 7.9, 3.1), (3, 8.6, 2.8), (13, 6.9, 1.9)], [(0, .25, .25), (.3, 1.9, 1.5), (.62, 1.5, 1.2), (1, .05, .05)], "hull_olivine", (0, .40, 1), .34, size=(3., .7), chevron=1.5, rim=.05, name="Cap", ribs=4, busy=2)
    k.keel(cap, .06, .92, .10)
    k.barbs(cap, 1.5, .12, .74, .06, "hull_onyx", 2, .05)
    k.scale(top, .14, .44, -.40, -.08, "hull_gem", lift=.05, reach=.6, rear=-.2, size=(3, .9))
    k.scale(top, .50, .80, .14, .42, "hull_gem", lift=.05, reach=.6, rear=-.2, size=(3, .9))
    k.ribs_between(top, low, (.16, .28, .40, .52, .64, .76), .25, .1, .16)
    k.ribs_between(cap, top, (.2, .4, .6, .78), 0., .12, .12)
    k.comb(top, .18, .76, 11, 1, 2.1, .13)
    k.reach(top, (.20, .32, .44, .56, .68, .78), -1, HEART, 2.5, .17)


def fronds(k):
    k.prefix = "Frond_"
    for pts, w, mat, up in ((((3, 4.2, -.1), (-8, 3.0, 1.1), (-20, 3.0, 2.4), (-30.7, 1.4, 1.1)), 1.0, "hull_gem", .2), (((-1, 5.6, .4), (-12, 8.6, 3.0), (-22, 8.6, 3.4), (-30.3, 5.4, 2.1)), 1.15, "hull_olivine", .3),
                            (((2, 7.6, -.2), (-10, 12.8, 1.4), (-20, 13.5, 1.0), (-29.3, 10.9, -.9)), 1.15, "hull_gem", .35), (((6, 8.8, -.9), (-6, 15.4, -.8), (-16, 18.2, -2.), (-26, 17.6, -4.)), 1.0, "hull_lacquer", .4),
                            (((-4, 7.0, -1.5), (-13, 11.0, -3.2), (-22, 11.4, -4.6), (-30.3, 7.2, -6.4)), 1.0, "hull_onyx", .3)):
        b = k.leaf(pts, [(0, .1, .1), (.2, w, w), (.7, w * .78, w * .78), (.88, w * .45, w * .45), (1, .1, .1)], mat, (0, up, 1), .45, thick=.18, size=(2.6, .5), chevron=1.7, busy=.6, tip=(.84, "hull_ivory"), rim=.075, name="Frond")
        k.keel(b, .08, .82, .07, n=18)
        k.seeds(b, .30, .76, .2, 10, .07, .03)


def heart(k):
    k.prefix = "Heart_"
    k.core_heart(HEART, 1.95, 1.25, 8)
    k.prefix = "Crest_"
    c = k.leaf([(13.5, 0, .9), (20, 0, 1.7), (27.5, 0, .7), (30.9, 0, -.95)], [(0, .06, .06), (.3, 1.3, 1.3), (.7, .95, .95), (1, .05, .05)], "hull_ivory", camber=.55, size=(2.6, .6), edge="hull_bone", solo=True, name="Crest")
    k.eye(c.f(.44, 0, .04), 3.0, .50, "hull_lacquer", solo=True)
    for s in (.2, .28):
        k.seed(c.f(s, .22, .04), 0, 0, .42, .14)
    for x, z in ((15.5, .9), (18.5, 1.1)):
        k.strut((x, .0, z), (x + 1.5, 3.2, .6), .13, (0, 0, .5))


def stern(k):
    k.prefix = "Stern_"
    for y, x, z, w in ((3.4, -12.6, -.7, 2.3), (7.2, -11.6, -.9, 2.5)):
        k.slit((x, y, z), w, .46, 2.6, lip="hull_ivory")
        k.leaf([(x - .6, y, z + .75), (x + 3, y + .1, z + 1.3), (x + 9, y + .2, z + .9)], [(0, w * .35, w * .35), (.3, w * .62, w * .62), (1, .06, .06)], "hull_lacquer", camber=.35, size=(2., .6), name="Hood")
        k.leaf([(x - .3, y, z - .65), (x + 3, y + .1, z - 1.1), (x + 9, y + .2, z - .5)], [(0, w * .3, w * .3), (.3, w * .55, w * .55), (1, .06, .06)], "hull_onyx", (0, 0, -1), .35, size=(2., .7), edge="hull_bone", name="Chin")
    k.prefix = "Gun_"
    for y, z, x0, x1, r in ((9.4, -.5, 5.5, 20., .36), (10.5, -1.2, 3.5, 16.5, .30)):
        k.thorn((x0, y, z), (x1, y, z), r)
        k.strut((x0 + 1.5, y, z), (x0 + .5, y - 1.8, z + .5), .16)


def build():
    k = LargeKit(seed=211, g=3.)
    for section in (leaves, fronds, heart, stern):
        section(k)
    return k.finish()


LIVERY = {"spill": ((HEART, 8., .30), ((-13.2, 3.4, -.7), 2.6, .09), ((-12.2, 7.2, -.9), 2.6, .09))}
SOCKETS = tuple((f"{name}_{side}", (x, s * y, z), yaw) for name, x, y, z, yaw in (("Engine_Wing", -11.7, 7.2, -.9, 180.), ("Engine_Inner", -12.7, 3.4, -.7, 180.), ("Weapon_Pod", 20.05, 9.4, -.5, 0.)) for side, s in (("L", 1), ("R", -1)))
COLLISION = [((11, -4.2, -3.2), (31, 4.2, 2.4), 1.2)] + [b for s in (1, -1) for b in (((-14, min(s * 2.2, s * 12.2), -3.), (14, max(s * 2.2, s * 12.2), 4.), 1.2), ((-31, min(s * 1.2, s * 17.5), -5.), (-13, max(s * 1.2, s * 17.5), 3.6), 1.5))]
SHOTS = {"concept": ((33, -53, 54), (1.5, 0, -1), 46), "bow": ((52, -20, 15), (4, 0, 0), 46), "tail": ((-50, -24, 22), (-6, 0, 0), 46), "deck": ((16, -17, 14), (2, -1, .5), 42), "heart": ((15, -9, 8), (5, 0, 0), 46)}
