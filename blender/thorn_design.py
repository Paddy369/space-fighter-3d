"""Syrrith Thorn: a scout needle that parts around its heart, run through a broken, tilted hoop."""

from math import cos, pi, sin

import numpy as np

from hardsurface import vec
from syrrith_kit import SyrrithKit

TILT, HOOP, HOOP_X = .98, 2.38, -1.55
AXIS = vec(-cos(TILT), 0, sin(TILT))


def hoop(a, r=HOOP, lift=0.):
    """Point on the tilted ring. Angle 0 is its high front, pi the low rear."""
    return vec(HOOP_X + r * cos(a) * sin(TILT), r * sin(a), r * cos(a) * cos(TILT)) + AXIS * lift


def needle(k):
    k.prefix = "Needle_"
    half = k.blade([(-4.45, .34, 0), (-3.35, .82, .02), (-1.55, 1.04, .04), (.5, .46, .05), (5.05, .035, -.03)], [(0, .07), (.2, .30), (.45, .34), (.7, .20), (.93, .050), (1, .014)], [(0, .05), (.3, .20), (.6, .16), (.93, .045), (1, .014)],
                   "hull_emerald", edges=(False, True), bow=.3, roll=-22, skew=.25, size=(1.5, .24), tip=(.86, "hull_ivory"), ridge="rib", decals=(("gland", .30, .2, .11, .035), ("gills", .42, .22, 6, .34, .11), ("pores", .55, -.1, 7, .5, .018)))
    k.scale(half, .05, .33, -.36, .40, "hull_jade", lift=.022, reach=.5)
    k.scale(half, .30, .60, -.10, .44, "hull_jade", lift=.022, reach=.6)
    k.scale(half, .20, .36, .02, .42, "hull_ivory", lift=.050, reach=.6, size=(9, 9))
    k.seeds(half, .60, .78, .22, 4, .10, .030)
    # Dark underlayer and a bright brow, each with a gap to the blade between.
    k.blade([(-4.5, .34, -.22), (-3.1, .74, -.36), (-.9, .84, -.32), (2.8, .12, -.20)], [(0, .03), (.4, .31), (1, .012)], [(0, .03), (.4, .10), (1, .012)], "hull_myrtle", bow=.3, roll=16, size=(1.4, .3), name="Keel")
    k.blade([(-4.55, .66, .27), (-3., 1.16, .32), (-1.2, 1.21, .30), (.9, .56, .21)], [(0, .012), (.35, .17), (.7, .12), (1, .012)], [(0, .012), (.4, .07), (1, .012)], "hull_jade", edges=(True, False), bow=.4, roll=-16, size=(1.1, .2), name="Brow")
    # Bow crest with the eye, over the joint of both halves.
    crest = k.blade([(.10, 0, .20), (1.1, 0, .27), (2.4, 0, .225), (4.7, 0, .045)], [(0, .02), (.2, .17), (.5, .13), (1, .016)], [(0, .02), (.25, .09), (1, .016)], "hull_ivory", edge="hull_jade", bow=.5, size=(1., .2), solo=True, name="Crest")
    k.eye(crest.f(.30, 0, .016), .62, .125, "hull_night", solo=True)


def heart(k):
    k.prefix = "Heart_"
    k.heart((-2.85, 0, .05), (-.55, 0, .08), .40)
    for x, y, r in ((-3.3, .58, .030), (-2.45, .84, .026), (-1.3, .86, .026), (-.45, .58, .030)):
        k.strut((x, y, .02), (x + .22, .30 if abs(x + 1.8) < 1 else .08, .08), r, (0, 0, .10))


def ring(k):
    """Three overlapping scythes, struts and no closed circle."""
    k.prefix = "Hoop_"
    def scythe(a0, a1, r, lift, w, *args, **kw):
        return k.blade([hoop(a, r, lift) for a in np.linspace(a0, a1, 9)], [(0, .012), (.35, w), (.6, w * .82), (1, .012)], [(0, .03), (.3, .12), (.8, .07), (1, .012)], *args, bow=.3, up=AXIS, roll=10, **kw)
    fore = scythe(.16, 1.98, HOOP, 0., .36, "hull_emerald", edges=(False, True), skew=-.3, size=(1.3, .24), ridge="rib", ribs=4, name="Fore", decals=(("gills", .42, .1, 6, .36, .12),))
    aft = scythe(1.45, pi - .10, HOOP * .98, .12, .31, "hull_jade", edges=(False, True), skew=-.3, size=(1.3, .24), ribs=4, name="Aft")
    scythe(.50, 1.62, HOOP * 1.01, .20, .13, "hull_ivory", edges=(False, False), size=(9, 9), name="Brow")
    k.scale(aft, .18, .55, -.30, .30, "hull_emerald", lift=.022, reach=.5)
    k.seeds(fore, .70, .88, .12, 4, .09, .028)
    k.seeds(aft, .62, .84, .05, 4, .09, .028)
    for a, x, r in ((.86, -.35, .050), (1.34, -1.05, .055), (1.86, -2.0, .055), (2.42, -3.0, .050)):
        k.strut(hoop(a, HOOP * .95, -.02), (x, 1.02 if x > -2.5 else .92, .06), r, AXIS * .16 + vec(-.06, 0, 0))


def tail(k):
    k.prefix = "Tail_"
    for (a, b, c), roll, mat in ((((-3.1, .42, .16), (-4.2, .84, .30), (-5.5, 1.22, .44)), 30, "hull_night"), (((-3.1, .42, -.16), (-4.2, .74, -.34), (-5.25, 1.02, -.56)), -30, "hull_myrtle")):
        k.blade([a, b, c], [(0, .06), (.3, .18), (1, .010)], [(0, .03), (.3, .06), (1, .010)], mat, bow=.3, roll=roll, size=(1., .2), name="Barb")
    k.blade([(-3.0, 0, .30), (-4.0, 0, .46), (-5.1, 0, .86)], [(0, .03), (.35, .13), (1, .010)], [(0, .02), (.3, .05), (1, .010)], "hull_jade", bow=.4, size=(1., .2), solo=True, name="Fin")
    k.slit((-4.98, 0, .02), .74, .125, .62, sheath="hull_jade")
    k.stem([(-4.5, .18, .02), (-3.9, .40, .02), (-3.3, .62, .02)], [(0, .08), (1, .06)], "rib_dark", "Feed", flutes=4)
    k.stem([(-4.5, 0, .03), (-3.9, 0, .04), (-3.2, 0, .05)], [(0, .06), (.5, .13), (1, .05)], "rib_dark", "Calyx", flutes=6, twist=.2)


def build():
    k = SyrrithKit(seed=61)
    for section in (needle, heart, ring, tail):
        section(k)
    k.prefix = "Gun_"
    k.thorn((4.35, 0, -.04), (5.5, 0, -.05), .062)
    return k.finish()


LIVERY = {"spill": (((-1.7, 0, .06), 1.6, .10), ((-5.1, 0, .02), .7, .08))}
SOCKETS = (("Engine_Core", (-5.0, 0, .02), 180), ("Weapon_Spinal", (5.52, 0, -.05), 0))
COLLISION = [((-.6, -.55, -.35), (5.4, .55, .35), .15), ((-5.0, .25, -.45), (-.4, 1.35, .45), .15), ((-5.0, -1.35, -.45), (-.4, -.25, .45), .15), ((-3.6, 1.35, -1.3), (.5, 2.7, 1.3), .5), ((-3.6, -2.7, -1.3), (.5, -1.35, 1.3), .5)]
SHOTS = {"concept": ((5.2, -8.6, 9.), (-.1, 0, -.1), 44), "bow": ((8.6, -4.6, 3.4), (1., -.2, 0), 44), "tail": ((-9.6, -5.2, 5.0), (-2.2, 0, 0), 44), "drive": ((-7.6, -1.0, .8), (-4.6, 0, 0), 50), "deck": ((2.2, -4.4, 4.6), (-1.5, -.3, 0), 44)}
