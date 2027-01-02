"""Aurean Eclipse: a golden crescent, horns forward, around a dark disc with a burning rim.

Port half in metres, +X forward, +Z up. Two beam guns look out of the horns and a turret rides on
the disc.
"""

from math import cos, pi, radians, sin, tau

import numpy as np

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, Gem, arc, blade, keel
from hardsurface import Frame, rect, rounded, vec

CX, R = -1.0, 7.9
taper = lambda a: np.interp(a, (26, 60, 120, 180), (.10, 1.35, 2.35, 2.75))
MOON = arc(CX, lambda a: np.interp(a, (26, 60, 120, 180), (14.0, 10.1, 7.4, 6.6)), taper, lambda a: np.interp(a, (26, 60, 120, 180), (.08, .48, .78, .88)), 26, 180, 15, e=.20, deck=.42)
DX, DR = .3, 3.9
GY = 7.6


def spot(a, r, z=0.):
    return vec(DX + r * cos(radians(a)), r * sin(radians(a)), z)


def crescent(k):
    k.prefix = "Moon_"
    joint = (8, 9)
    mats = {7: DARK, 3: IVORY, 4: DARK, 5: DARK, 6: DARK} | {(r, i): IVORY for r in (0, 1) for i in (0, 1, 2, 7)} | {(joint[0], i): DARK for i in (0, 1, 2)}
    # Facet 3 looks inward. The blade edge outside stays gold on its chamfer.
    k.skin(MOON, GOLD, mats, ends={0: IVORY}, size=(1.9, 1.1), busy=1.2, unique=True, inlay=((4, 1), (6, 1), (11, 1), (13, 1), (3, 1)), decals=(
        ("text", 6.5, 1, .5, .42, "ECL-5", "dark"), ("hatch", 5.5, 1, .5, 1., .8, .1), ("slots", 4.5, 1, .5, 7, .7, .3), ("hatch", 10.5, 1, .45, 1.1, 1., .1), ("slots", 11.5, 1, .55, 8, .9, .36), ("hatch", 12.5, 1, .5, 1.1, .9, .1),
        ("slots", 3.5, 1, .5, 6, .6, .24), ("field", 7.5, 1, .6, .9, .5, "bone"), ("slots", 10.5, 5, .5, 9, 1.2, .5), ("slots", 6.5, 5, .5, 9, 1.2, .5)))
    k.crest(MOON, 1, .035, BRASS, 2, 15)
    at = lambda s, i, f=.5, h=.014: MOON.frame(s, i, f, h)
    k.beads(MOON, 3, .5, 3.1, 14.6, 30, .24, .07)
    k.beads(MOON, 0, .5, 3.2, 7.8, 9, .22, .07)
    for s in (5.0, 10.0, 13.0):
        k.vent(at(s, 1, .78, 0), 0, 0, .9, .5, 8, z=.03, mat=BRASS)
    k.trench(at(8.5, 1, .5, 0), 2.2, .7, 12)
    for s, c in ((2.6, "lamp_white"), (9.4, "lamp_amber"), (14.4, "lamp_amber")):
        k.lamp(at(s, 7, .5, 0), 0, 0, .3, .10, .012, c)
    for s in (3.6, 6.9, 12.0):
        k.crystal(at(s, 1, .2, .06).o, at(s, 1).u, 1.0, .17, 6)
    k.solo_start = len(k.parts)
    k.sigil(Frame((CX - 6.6, 0, .895), (1, 0, 0), UP), .85, solo=True)


def disc(k):
    k.prefix = "Disc_"
    o, up = vec(DX, 0, 0), vec(0, 0, 1)
    k.tier(DX, lambda a: [(2.3, 1.02), (3.55, .62), (DR, .22), (DR, -.22), (3.4, -.66), (2.2, -.95), (.4, -.95), (.4, 1.02)], n=14, edges=(0, 1, 2, 3, 4, 5), mats={0: DARK, 1: DARK, 2: "gun", 3: DARK, 4: DARK, 5: DARK}, size=(1.3, .9), h=.014, c=.005, busy=.9)
    k.lathe(o, up, [(-.10, DR - .05), (-.10, DR + .10), (.10, DR + .10), (.10, DR - .05)], "violet_glow", "Corona", 72, closed=True)
    for s in (-1, 1):
        k.lathe(o + up * (.20 * s), up * s, [(-.08, DR - .1), (-.08, DR + .15), (.06, DR + .15), (.12, DR + .06), (.12, DR - .1)], BRASS, "Rim", 72, closed=True)
    for i in range(14):  # Gold flares point outward over the dark disc.
        a = 180 * (i + .5) / 14
        n = vec(cos(radians(a)), sin(radians(a)), 0)
        slope = .32
        f = Frame(spot(a, 2.95, .83), n - vec(0, 0, slope), n * slope + vec(0, 0, 1))
        q = .52 if i % 2 else .38
        k.plate(f, [(-q, -.13), (q * .2, -.09), (q, -.012), (q, .012), (q * .2, .09), (-q, .13)], .05, .015, GOLD, "Flare", base=.03, decals=())
    for a in (20, 65, 110, 155):
        k.vent(Frame(spot(a, 2.75, -.80), (-sin(radians(a)), cos(radians(a)), 0), vec(cos(radians(a)) * .24, sin(radians(a)) * .24, -1)), 0, 0, .9, .5, 7, z=.03, mat="frame")
    # Cockpit bubble: a faceted half gem ahead of a turret.
    k.tier(DX, lambda a: [(.2, 1.30), (1.55, 1.30), (2.05, 1.02), (2.05, .8), (.2, .8)], n=12, edges=(0, 1, 2), mats={0: GOLD, 1: GOLD, 2: BRASS}, size=(1.2, .8), h=.014, c=.005, busy=.7, core="gun")
    n = {"a0": (DX + .15, 0, 2.02), "a1": (DX + .15, .52, 1.86), "a2": (DX + .20, .98, 1.34), "b0": (DX + 1.15, 0, 1.94), "b1": (DX + 1.10, .46, 1.78), "b2": (DX + 1.25, .84, 1.34), "c0": (DX + 1.95, 0, 1.36), "c1": (DX + 1.88, .42, 1.34)}
    k.loft([[(DX + .2, 0, 1.93), (DX + .2, .44, 1.76), (DX + .2, .84, 1.28), (DX + .2, 0, 1.1)], [(DX + 1.1, 0, 1.84), (DX + 1.05, .38, 1.68), (DX + 1.15, .70, 1.25), (DX + 1.15, 0, 1.1)], [(DX + 1.8, 0, 1.32), (DX + 1.75, .3, 1.30), (DX + 1.7, .36, 1.2), (DX + 1.7, 0, 1.1)]], "black", "Tub", closed=False)
    k.bridge(n, [("a0", "a1", "b1", "b0"), ("a1", "a2", "b2", "b1"), ("b0", "b1", "c1", "c0"), ("b1", "b2", "c1")], (DX + .8, 0, .9), .06, .045)
    k.slab([(DX - 1.3, 0), (DX + .2, 0), (DX + .2, .95), (DX - .9, .8), (DX - 1.3, .45)], 1.2, 1.85, .16, GOLD, skip=(0,), name="Cowl", busy=.8, belly=False, size=(1., .7), h=.014, c=.005)
    k.trench(Frame((DX - .55, 0, 1.865), (1, 0, 0), UP), .95, .4, 8, solo=True)
    # Ventral turret.
    k.lathe(o - up * .95, -up, [(-.1, 0), (-.1, 1.5), (.16, 1.5), (.34, 1.25), (.34, 0)], BRASS, "Race", 36)
    k.crystal((DX, 0, -1.42), (1, 0, 0), 1.5, .34, 8, solo=True)
    for a in (50, 130):
        p = vec(DX, 0, -1.25)
        n = vec(cos(radians(a)), sin(radians(a)), 0)
        k.strut(p + n * .2, p + n * 1.3, .3, .2, GOLD, .7)


def joints(k):
    k.prefix = "Joint_"
    for a, w in ((105, 1.0), (150, 1.2)):
        p, q = spot(a, DR - .1), spot(a, 6.1 if a > 120 else 8.2)
        k.strut(p, q, w, .56, DARK, 1.05, h=.014)
        k.edge([p + vec(0, 0, .32), q + vec(0, 0, .32)], .06, "violet_glow", n=8, name="Feed")
        side = vec(-sin(radians(a)), cos(radians(a)), 0)
        for s in (-.38, .38):
            k.rod(p + side * s * w + vec(0, 0, -.28), q + side * s * w + vec(0, 0, -.28), .08, "steel", "Ram", 12)


def guns(k):
    k.prefix = "Gun_"
    y = GY
    k.slab([(6.3, y - .35), (9.3, y - .35), (9.8, y - .15), (9.8, y + .15), (9.3, y + .35), (6.3, y + .35), (5.9, y)], -1.02, -.42, .12, DARK, size=(1.1, .6), name="Breech", h=.014, c=.005, busy=.8)
    k.box((6.7, y - .22, -.5), (8.7, y + .22, .02), .05, "gun", "Saddle", cut=.06)
    k.lance((9.5, y, -.72), 4.2, .23)


def engine(k):
    k.prefix = "Drive_"
    for y, x, r in ((0, -13.0, 1.15), (3.6, -11.9, .92)):
        k.thruster((x, y, 0), r, 3.4 * r, 8)
    k.box((-10.4, 1.1, -.4), (-8.6, 2.9, .4), .08, "gun", "Yoke", cut=.15)
    for z in (-.26, .26):
        k.rod((-10.8, 2.2, z), (-8.6, 2.0, z), .09, "steel", "Feed", 12)


def build():
    k = AureanKit(seed=1106, g=1.2)
    for section in (crescent, disc, joints, guns, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-10.2, -12.8, 0, .5, .1),), "rust": .03, "dust": .3}
SOCKETS = (("Engine_Core", (-13.03, 0, 0), 180), ("Engine_Side_L", (-11.93, 3.6, 0), 180), ("Engine_Side_R", (-11.93, -3.6, 0), 180), ("Weapon_Horn_L", (13.75, GY, -.72), 0), ("Weapon_Horn_R", (13.75, -GY, -.72), 0))
COLLISION = [((-3.7, -4., -1.5), (4.3, 4., 1.9), 1.), ((-12.8, -4.6, -1.1), (-5.2, 4.6, 1.1), .5)] + [(lo, hi, .15) for s in (1, -1) for lo, hi in (
    ((-8.6, min(s * 4.4, s * 9.6), -.85), (-1.2, max(s * 4.4, s * 9.6), .9)), ((-1.2, min(s * 6.2, s * 10.6), -.75), (5.5, max(s * 6.2, s * 10.6), .7)), ((5.5, min(s * 5.8, s * 8.8), -1.), (11.5, max(s * 5.8, s * 8.8), .4)))]
SHOTS = {"concept": ((-6.0, -24.0, 28.8), (-.2, 0, 0), 42), "bow": ((23., -13., 11.), (.2, -.5, 0), 40), "tail": ((-25., -13., 11.5), (-2., -.5, 0), 42), "deck": ((7., -9., 8.5), (-.8, -1.6, .2), 42)}
