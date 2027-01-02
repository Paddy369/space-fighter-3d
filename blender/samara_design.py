"""Syrrith Samara: a transport shaped like a winged seed. Cargo seeds hang on a stalk between its body and its two broad keys."""

from math import cos, radians, sin

from hardsurface import Frame, vec
from syrrith_kit import SyrrithKit

STALK = [(4.3, 1.5, .25), (.6, 3.15, .72), (-4.4, 4.5, .84), (-9.6, 5.5, .70), (-12.6, 6.6, .45)]
SEEDS = ((.3, 3.15, .60), (-4.4, 4.45, .76), (-9.5, 5.45, .68))  # (x, y, radius)


def wings(k):
    k.prefix = "Key_"
    sheet = k.blade([(6.4, 1.1, .3), (3.4, 4.0, .6), (-2.2, 7.5, .8), (-8.6, 10.5, .7), (-15., 12.5, .2)], [(0, .30), (.2, 1.15), (.45, 2.1), (.72, 2.80), (.90, 1.75), (1, .016)], [(0, .12), (.3, .42), (.7, .26), (1, .016)], "hull_jade",
                    edges=(False, True), rim=.030, bow=[(0, .1), (1, .30)], roll=[(0, 0), (1, 14)], skew=-.3, size=(4.2, .55), ribs=9, tip=(.93, "hull_ivory"), name="Sheet",
                    decals=(("gland", .66, .28, .30, .10), ("gland", .71, .29, .26, .09), ("gland", .76, .30, .22, .08), ("gills", .40, .24, 9, 1.2, .40)))
    spar = k.blade([(7.6, 1.2, .6), (4.4, 4.9, 1.1), (-1.6, 9.0, 1.30), (-8.4, 12.3, 1.0), (-13.2, 13.4, .5)], [(0, .05), (.3, .74), (.7, .52), (1, .016)], [(0, .05), (.3, .34), (1, .016)], "hull_emerald",
                   edges=(False, True), bow=.35, roll=-8, size=(3.0, .40), ridge="rib", ribs=6, tip=(.90, "hull_ivory"), name="Spar", decals=(("gills", .34, .1, 9, 1., .28), ("pores", .52, .1, 10, 1.4, .035)))
    under = k.blade([(5., 1.5, -.1), (.8, 3.9, -.35), (-5., 6.7, -.45), (-11.8, 8.7, -.45)], [(0, .1), (.45, 1.9), (.75, 2.), (1, .016)], [(0, .05), (.4, .20), (1, .016)], "hull_myrtle", bow=.3, roll=8, size=(3.6, .7), ribs=6, name="Under")
    brow = k.blade([(4.9, 3.2, 1.50), (1.2, 6.25, 1.92), (-3.6, 8.9, 1.86)], [(0, .016), (.4, .42), (1, .016)], [(0, .014), (.4, .12), (1, .014)], "hull_ivory", edges=(False, False), bow=.4, size=(2.4, .5), busy=.4, name="Brow")
    for f in (.2, .45, .72):
        p = brow.at(brow.length * f, 1.)
        k.strut(p, p - vec(0, .05, .55), .06)
    k.scale(spar, .06, .36, -.34, .34, "hull_jade", lift=.05, h=.02, reach=.5, size=(2.4, .4))
    k.scale(spar, .40, .70, -.34, .34, "hull_jade", lift=.05, h=.02, reach=.5, size=(2.4, .4))
    k.scale(sheet, .04, .30, -.36, .40, "hull_emerald", lift=.05, h=.02, reach=.5, size=(2.6, .5))
    k.scale(sheet, .02, .17, -.34, .38, "hull_myrtle", lift=.10, h=.02, reach=.5, size=(2., .5))
    # Raised veins fan out from the spar and bend towards the trailing edge.
    L = sheet.length
    for i in range(7):
        a = .27 + .085 * i
        k.stem([sheet.at(L * (a + .17 * q ** 1.4), -.10 + .52 * q, .006) for q in (0, .2, .4, .6, .8, 1.)], [(0, .055), (.5, .040), (1, .012)], "hull_bone", "Vein", n=6, flat=.7, steps=14, up=sheet.normal(L * (a + .1), .2))
    k.seeds(spar, .74, .88, 0, 4, .24, .07)
    for f in (.16, .34, .52, .70):  # Tie sheet, spar and underlayer together.
        p, r = sheet.at(L * f, .1), under.at(under.length * min(.9, f * 1.15), 0.)
        k.strut(p - vec(0, 0, .25), r - vec(0, 0, .04), .09)


def body(k):
    k.prefix = "Body_"
    half = k.blade([(-9.3, .62, .2), (-5., 1.15, .2), (-.5, 1.62, .25), (5., 1.2, .25), (10., .46, .1), (14.2, .10, -.08)], [(0, .05), (.3, .55), (.55, .76), (.8, .50), (1, .07)], [(0, .05), (.5, .50), (.8, .34), (1, .06)], "hull_ivory", edge="hull_jade",
                   bow=.35, roll=-20, skew=.2, size=(2.8, .40), ridge="rib", ribs=8, tip=(.84, "hull_jade"), name="Half", decals=(("gills", .58, .24, 9, 1.1, .30), ("speckle", .68, .05, 3.2, .7, .05, 16, "fern")))
    k.scale(half, .08, .40, -.34, .38, "hull_fern", lift=.05, h=.02, reach=.5, size=(2.2, .4))
    k.scale(half, .36, .58, -.06, .40, "hull_jade", lift=.05, h=.02, reach=.55, size=(2.2, .4))
    k.blade([(-8.5, .7, -.3), (-.5, 1.5, -.75), (9., .4, -.42)], [(0, .05), (.4, .80), (1, .016)], [(0, .04), (.4, .24), (1, .016)], "hull_myrtle", bow=.3, roll=20, size=(3., .6), name="Keel")
    crest = k.blade([(3.9, 0, .45), (6.8, 0, 1.02), (12.6, 0, .28)], [(0, .12), (.35, .62), (1, .016)], [(0, .06), (.35, .26), (1, .016)], "hull_jade", bow=.4, size=(1.8, .45), solo=True, ribs=4, tip=(.72, "hull_ivory"), name="Crest")
    k.eye(crest.f(.36, 0, .02), 1.4, .28, "hull_night", solo=True)
    k.scale(crest, .0, .28, -.34, .34, "hull_emerald", lift=.03, h=.02, reach=.5, size=(9, 9), solo=True)
    for x in (5.2, 8.0):
        k.strut((x, 0, .75), (x + .1, .75, .3), .08)
    # Mooring thorns at the bow.
    k.stem([(13.3, .10, -.08), (14.3, .20, -.08), (15., .07, -.08)], [(0, .06), (.4, .10), (1, .014)], "rib_dark", "Mooring", flutes=4)
    k.prefix = "Heart_"
    k.heart((-3.3, 0, .2), (2.3, 0, .25), .86, cage=7)
    for x, y, tx, ty in ((-3.4, .95, -3.5, .2), (-2.0, 1.25, -2.0, .95), (-.3, 1.3, -.3, 1.08), (1.4, 1.2, 1.5, .80), (2.9, 1.0, 3.0, .1)):
        k.strut((x, y, .2), (tx, ty, .22), .07, (0, 0, .14))


def cargo(k):
    k.prefix = "Cargo_"
    k.stem(STALK, [(0, .22), (.4, .15), (1, .03)], "rib", "Stalk", flutes=5, twist=1.2)
    for x, y, r in SEEDS:
        L = r * 5.6
        a, b = vec(x + L / 2, y - .28, -.34), vec(x - L / 2, y + .28, -.40)
        k.stem([a, (a + b) / 2, b], [(0, .03), (.22, r * .78), (.48, r), (.80, r * .48), (1, .02)], "hull_bone", "Seed", flutes=9, depth=.20, twist=.14, steps=26, density=1.)
        for i in range(3):  # Husk of three sepals, open towards the tail.
            t = radians(90 + 120 * i)
            d = vec(0, cos(t), sin(t))
            k.blade([a + vec(.10, 0, 0) + d * .08, a + vec(-.24 * L, .1, 0) + d * r * .98, a + vec(-.66 * L, .35, 0) + d * r * 1.24], [(0, .06), (.45, r * .58), (1, .014)], [(0, .03), (.4, .07), (1, .014)], "hull_fern" if i else "hull_emerald", up=d, bow=.45, size=(1.4, .3), busy=.5, bend=9., name="Husk")
        for f in (-.17, .17):
            p = vec(x + f * L, y - f * .55, 0)
            k.strut(p + vec(0, 0, -.36 + r * 1.18), p + vec(-.05, .05, .74), .065)
        k.seed(Frame((x - .05 * L, y, -.36 + r * 1.22), (1, 0, 0), (0, 0, 1)), 0, 0, .30, .09)
    for x, y, z, tx, ty, tz in ((-1.9, 3.8, .8, -1.7, 1.75, .15), (-7.0, 5.0, .8, -6.2, 1.15, .1), (-2.4, 3.9, .8, -3.0, 5.7, .42), (-7.2, 5.05, .8, -8.2, 7.6, .30), (-11.2, 6.05, .57, -11.9, 8.9, .05), (2.3, 2.4, .52, 2.6, 1.6, .35)):
        k.strut((x, y, z), (tx, ty, tz), .10, (0, 0, .10 if ty > 2 else .24))


def tail(k):
    k.prefix = "Drive_"
    k.slit((-10.6, .98, .2), 1.60, .29, 1.5, sheath="hull_jade")
    k.stem([(-9.2, .95, .2), (-7.8, 1.0, .2), (-6.2, 1.1, .2)], [(0, .24), (1, .12)], "rib_dark", "Feed", flutes=4, flat=.8)
    for z, r in ((.5, 22), (-.3, -22)):
        k.blade([(-8.2, .5, z), (-10.2, 1.9, z * 1.5), (-12.6, 2.5, z * 2.2)], [(0, .08), (.35, .42), (1, .014)], [(0, .04), (.35, .10), (1, .014)], "hull_emerald" if z > 0 else "hull_myrtle", bow=.35, roll=r, size=(1.6, .3), tip=(.76, "hull_ivory"), bend=9., name="Barb")


def build():
    k = SyrrithKit(seed=79, g=1.8)
    for section in (wings, body, cargo, tail):
        section(k)
    return k.finish()


LIVERY = {"spill": (((-.5, 0, .22), 3.8, .10), ((-10.8, .98, .2), 1.4, .08))}
SOCKETS = (("Dock_Bow", (15.02, 0, -.08), 0), ("Engine_Main_L", (-10.62, .98, .2), 180), ("Engine_Main_R", (-10.62, -.98, .2), 180))
COLLISION = [((2.2, -1.9, -1.1), (9.5, 1.9, 1.5), .5), ((9.5, -.7, -.6), (15., .7, .7), .3), ((-12., -2.5, -.9), (-3.4, 2.5, 1.1), .5), ((-3.4, -2.3, -1.1), (2.2, 2.3, 1.1), .5)] + [
    ((x0, min(a * s, b * s), z0), (x1, max(a * s, b * s), z1), .5) for s in (1, -1) for x0, x1, a, b, z0, z1 in ((1., 7., 1.9, 7.2, -.6, 1.9), (-5., 1., 5.6, 11., -.8, 2.), (-11., -5., 7.4, 13.6, -.9, 1.8), (-15., -11., 9.6, 13.9, -.5, 1.3), (-11.6, 1.9, 2.5, 6.3, -1.3, 1.))]
SHOTS = {"concept": ((11., -26., 31.), (-.6, -.9, -.4), 38), "bow": ((26., -12., 10.), (2.6, -.4, 0), 42), "tail": ((-27., -13., 13.), (-4., -.4, 0), 42), "deck": ((8., -11., 11.), (-1.6, -1.6, 0), 42), "cargo": ((-14., -12., 7.), (-4., -4., 0), 48)}
