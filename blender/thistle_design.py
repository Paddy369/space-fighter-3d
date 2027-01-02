"""Syrrith Thistle: a light fighter with two long pincers, a heart at their root and a burst of swept barbs."""

from math import cos, radians, sin

from hardsurface import vec
from syrrith_kit import SyrrithKit


def pincers(k):
    """Scythes standing on edge: dark keel blade, emerald main blade, jade overlay and an ivory brow."""
    k.prefix = "Pincer_"
    main = k.blade([(-4.1, .80, 0), (-1.2, 2.05, .05), (2.2, 2.68, .1), (5.6, 1.80, .04), (7.55, .74, -.05)], [(0, .12), (.25, .80), (.5, .80), (.8, .42), (1, .05)], [(0, .08), (.3, .32), (.7, .20), (1, .04)], "hull_emerald",
                   edges=(True, True), bow=.3, roll=[(0, -44), (.5, -52), (1, -40)], skew=.3, size=(2.0, .32), tip=(.84, "hull_ivory"), ridge="rib", ribs=6,
                   decals=(("gills", .24, .20, 7, .50, .17), ("gland", .44, -.12, .16, .05), ("gland", .49, -.12, .13, .04), ("pores", .58, .18, 8, .7, .024), ("gills", .70, .1, 5, .32, .11)))
    k.scale(main, .10, .46, -.34, .30, "hull_jade", lift=.07, reach=.55, size=(1.5, .28))
    k.scale(main, .40, .74, -.20, .36, "hull_jade", lift=.035, reach=.60, size=(1.5, .28))
    k.scale(main, .05, .27, -.10, .38, "hull_myrtle", lift=.11, reach=.55, size=(1.2, .25))
    k.seeds(main, .76, .90, .10, 4, .13, .04)
    k.blade([(-3.2, 1.25, .66), (-.8, 2.12, .86), (2., 2.52, .78), (4.6, 2.05, .46)], [(0, .014), (.35, .30), (1, .012)], [(0, .012), (.4, .09), (1, .012)], "hull_jade", edges=(True, False), bow=.35, roll=-30, size=(1.4, .22), name="Brow")
    k.blade([(-3., .95, -.46), (.2, 1.95, -.72), (3.6, 1.90, -.52), (6.6, .92, -.24)], [(0, .05), (.4, .44), (1, .014)], [(0, .04), (.4, .14), (1, .014)], "hull_myrtle", edges=(True, True), bow=.3, roll=24, size=(1.6, .3), name="Keel", ribs=4)
    crest = k.blade([(-1.5, 1.70, 1.08), (.4, 2.22, 1.20), (2.3, 2.36, 1.02)], [(0, .012), (.35, .15), (1, .012)], [(0, .012), (.4, .06), (1, .012)], "hull_ivory", edges=(False, False), bow=.4, roll=-34, size=(1.2, .3), name="Crest", busy=.3, bend=10.)
    for s, p in ((.25, (-.7, 1.9, .7)), (.6, (.9, 2.3, .7))):
        k.strut(crest.at(crest.length * s, 1.), p, .035)
    for a, b in (((-1.3, 1.95, -.1), (-1.0, 1.55, -.62)), ((1.2, 2.5, -.05), (1.3, 1.95, -.62)), ((3.4, 2.3, 0.), (3.3, 1.9, -.5)), ((-1.9, 1.7, .35), (-1.7, 1.75, .72)), ((1.4, 2.6, .35), (1.5, 2.45, .74)), ((3.3, 2.4, .2), (3.2, 2.3, .58))):
        k.strut(a, b, .042, (-.08, -.05, 0))
    k.prefix = "Gun_"
    k.thorn((5.6, 1.36, -.04), (8., .56, -.06), .105)
    k.strut((6.4, 1.10, -.03), (6.5, 1.45, .02), .05)


def heart(k):
    k.prefix = "Heart_"
    k.heart((-3.75, 0, .12), (-.95, 0, .18), .68)
    for x, y, z, tx, ty in ((-3.2, 1.05, .1, -3.3, .45), (-2.1, 1.6, .1, -2.3, .88), (-1.0, 1.9, .1, -1.5, .80), (-3.0, 1.0, -.35, -2.9, .35)):
        k.strut((x, y, z), (tx, ty, .12 if z > 0 else -.55), .05, (0, 0, .14 if z > 0 else -.12))
    beak = k.blade([(-1.15, 0, .02), (.15, 0, .26), (1.95, 0, .00)], [(0, .12), (.35, .40), (1, .014)], [(0, .06), (.35, .17), (1, .014)], "hull_ivory", edge="hull_jade", bow=.3, size=(.8, .28), solo=True, name="Beak", ridge=None, ribs=3)
    k.eye(beak.f(.36, 0, .016), .80, .17, "hull_myrtle", solo=True)
    k.scale(beak, .0, .28, -.34, .34, "hull_emerald", lift=.02, reach=.5, size=(9, 9), solo=True)
    k.strut((.1, .36, .15), (.2, 1.95, -.70), .06, (0, 0, -.10))


def bracts(k):
    """Three whorls of pointed barbs flare aft. They leave the top open above the heart."""
    k.prefix = "Bract_"
    for x, r0, run, flare, wide, angles, coat, tip in (
            (-2.35, 1.22, 3.5, 1.25, .40, (32, 64, 100, 140), "hull_emerald", "hull_jade"), (-3.45, 1.02, 4.55, 1.62, .34, (46, 84, 122, 158), "hull_night", "hull_ivory"), (-4.7, .80, 2.9, 1.10, .27, (22, 60, 102, 142), "hull_jade", "hull_ivory")):
        for a in angles:
            d = vec(0, sin(radians(a)), cos(radians(a)))
            o = vec(x, 0, .05)
            k.blade([o + d * r0, o + vec(-.45 * run, 0, 0) + d * (r0 + .12 * flare), o + vec(-run, 0, 0) + d * (r0 + flare)], [(0, .12), (.3, wide), (.65, wide * .7), (1, .012)], [(0, .05), (.3, .11), (1, .012)], coat,
                    edges=(coat != "hull_jade",) * 2, up=d, bow=.35, size=(1.2, .24), tip=(.78, tip), busy=.7, density=.8, bend=9., name="Barb")
    for a in (34, 62, 90, 118, 146):  # Ribs that carry the whorls round the heart.
        d = vec(0, sin(radians(a)), cos(radians(a)))
        k.stem([vec(-5.2, 0, .05) + d * .35, vec(-4.4, 0, .05) + d * .84, vec(-3.2, 0, .05) + d * 1.02, vec(-1.9, 0, .08) + d * .95, vec(-.75, 0, .08) + d * .12], [(0, .09), (.5, .055), (1, .03)], "rib", "Hoop", flutes=4, steps=14, up=d)
    k.stem([(-6.0, 0, .05), (-4.7, 0, .05), (-3.9, 0, .1)], [(0, .30), (.4, .42), (1, .10)], "rib_dark", "Calyx", flutes=8, depth=.25, twist=.2)
    k.prefix = "Drive_"
    k.slit((-6.45, .86, .08), 1.10, .17, .95, sheath="hull_emerald")
    k.stem([(-5.7, .82, .07), (-5.1, .60, .06), (-4.6, .2, .06)], [(0, .12), (1, .2)], "rib_dark", "Feed", flutes=4, flat=.8)


def build():
    k = SyrrithKit(seed=67)
    for section in (pincers, heart, bracts):
        section(k)
    return k.finish()


LIVERY = {"spill": (((-2.4, 0, .15), 2.4, .10), ((-6.6, .86, .08), .9, .08))}
SOCKETS = (("Engine_Main_L", (-6.47, .86, .08), 180), ("Engine_Main_R", (-6.47, -.86, .08), 180), ("Weapon_Claw_L", (8.02, .56, -.06), 0), ("Weapon_Claw_R", (8.02, -.56, -.06), 0))
COLLISION = [((-7.9, -1.9, -1.6), (-4.2, 1.9, 1.7), .5), ((-4.2, .7, -1.2), (-.6, 2.6, 1.2), .4), ((-4.2, -2.6, -1.2), (-.6, -.7, 1.2), .4), ((-1.2, -.5, -.3), (1.9, .5, .5), .15),
             ((-.6, 1.6, -1.0), (4., 3.4, 1.2), .4), ((-.6, -3.4, -1.0), (4., -1.6, 1.2), .4), ((4., .5, -.6), (8., 2.4, .6), .3), ((4., -2.4, -.6), (8., -.5, .6), .3)]
SHOTS = {"concept": ((7.4, -11.6, 12.6), (.1, .2, .1), 38), "bow": ((12.6, -6.2, 4.6), (1.6, -.3, 0), 44), "tail": ((-13.6, -7.2, 6.6), (-2.6, -.3, 0), 44), "deck": ((2.8, -6.2, 6.4), (-1.6, -.6, 0), 42), "drive": ((-11., -2.2, 1.6), (-5.6, 0, 0), 48)}
