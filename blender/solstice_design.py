"""Aurean Solstice: a carrier built from two nested crescents that close into a broken ring around a spine.

Port half in metres, +X forward, +Z up. The aft crescent opens forward and holds the hangars, the
fore crescent opens aft.
"""

from math import cos, radians, sin

import numpy as np

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, arc, blade, keel, monolith
from hardsurface import Frame, vec

SPINE = keel([(-58.0, 5.4, 5.0, 8.6, .2, .6, 5.6, -6.2), (-44.0, 7.0, 5.6, 10.8, .2, .6, 6.6, -7.6), (-20.0, 7.4, 5.8, 11.4, .1, .6, 6.8, -8.0), (-17.4, 7.4, 5.8, 11.4, .1, .6, 6.8, -8.0), (14.0, 6.8, 5.2, 10.4, 0, .55, 6.2, -7.4),
              (16.6, 6.8, 5.2, 10.4, 0, .55, 6.2, -7.4), (40.0, 5.2, 3.8, 8.0, -.1, .5, 4.6, -5.6), (42.4, 5.0, 3.7, 7.7, -.1, .5, 4.5, -5.4), (56.0, 3.2, 2.2, 4.8, -.2, .36, 2.6, -3.6), (74.0, .14, .12, .3, -.3, .09, .15, -.9)])
AX, AR, BX, BR = -4.0, 46.0, 10.0, 33.0
AFT = arc(AX, AR, lambda a: float(np.interp(a, (58, 90, 130, 180), (.25, 5.0, 8.6, 10.0))), lambda a: float(np.interp(a, (58, 90, 130, 180), (.2, 2.3, 3.6, 4.0))), 58, 180, 20, e=.22, deck=.46)
FORE = arc(BX, BR, lambda a: float(np.interp(a, (0, 50, 100), (7.4, 5.6, .25))), lambda a: float(np.interp(a, (0, 50, 100), (3.2, 2.4, .2))), 0, 100, 16, e=.22, deck=.46, z=.2)
HANGARS = ((-14.5, 57.0, 19.0), (-38.5, 50.0, 16.0))


def spine(k):
    k.prefix = "Spine_"
    mats = {3: DARK, 4: DARK, 2: BRASS} | {(r, i): DARK for r in (2, 4, 6) for i in range(5)} | {(8, i): IVORY for i in range(3)}
    k.skin(SPINE, GOLD, mats, ends={0: "gun"}, busy=1.3, inlay=((1, 1), (3, 1), (5, 1), (7, 1), (8, 1)), decals=(
        ("hatch", 1.3, 1, .5, 4., 3., .4), ("slots", 3.4, 1, .55, 9, 3., 1.1), ("field", 5.5, 1, .5, 4.4, 1.8, "bone"), ("slots", 3.5, 4, .5, 9, 5., 1.8), ("hatch", 1.5, 4, .5, 5., 3.4, .5), ("slots", 5.5, 4, .5, 8, 4., 1.5)))
    k.crest(SPINE, 1, .15, IVORY, 0, 8)
    at = lambda x, i, f=.5, h=None: SPINE.frame(SPINE.at_x(x, i, f), i, f, k.kw["h"] if h is None else h)
    for r, n in ((1, 15), (3, 20), (5, 15)):
        for f in (.28, .72):
            k.beads(SPINE, 1, f, r + .06, r + .94, n, .6, .26, "lamp_amber", skip=5)
    k.beads(SPINE, 2, .5, .2, 7.9, 52, 1.2, .3)
    k.trench(at(28.5, 0, 0), 18., 2.8, 60, solo=True)
    k.trench(at(-50.5, 0, 0), 10., 3., 40, solo=True)
    k.chevrons(at(49.0, 0, 0, .06), 5, 2.2, mat=BRASS)
    k.sigil(at(15.3, 0, 0, .04), 2.6, solo=True)
    for x in (-54.0, -46., 20.0, 36.5):
        k.vent(at(x, 1, .5, 0), 0, 0, 3.2, 2.0, 9, z=.2, mat=BRASS)
    k.crystal((62.5, 0, 2.6), (1, 0, -.19), 10., 1.1, 6, solo=True, cage=BRASS)
    k.slab([(-40, 0), (30, 0), (26, 3.6), (-37, 3.6)], -10.2, -7., .7, DARK, skip=(0,), name="Keel", size=(6., 3.), busy=.8, h=.06, c=.02)
    k.crystal((8.0, 0, -10.4), (1, 0, 0), 18., 1.8, 8, solo=True, cage=BRASS)


def command(k):
    k.prefix = "Command_"
    plan = lambda x0, x1, w, c: [(x1, 0), (x1, w - c), (x1 - c, w), (x0 + c, w), (x0, w - c), (x0, 0)]
    k.ziggurat([(plan(-36., 11.0, 7.6, 2.2), 6.3, 10.2, 1.4), (plan(-31.5, 3.0, 5.6, 1.7), 10.2, 13.6, 1.3), (plan(-27.0, -7.0, 3.8, 1.3), 13.6, 16.8, 1.2)], (GOLD, DARK, GOLD), size=(5.2, 2.8))
    f = Frame((-7.55, 0, 15.6), (0, 1, 0), (1, 0, .38))
    k.plate(f, [(-2.3, -.5), (2.3, -.5), (2.05, .55), (-2.05, .55)], .12, .03, "glass", "Bridge", base=.2, tint=(.30, .14, .55), solo=True, decals=())
    k.trench(Frame((7.2, 0, 10.26), (1, 0, 0), UP), 4., 2., 14, solo=True)
    k.trench(Frame((-1.8, 0, 13.66), (1, 0, 0), UP), 4., 1.8, 14, solo=True)
    o = vec(-16.0, 0, 16.8)
    k.lathe(o, UP, [(-.3, 0), (-.3, 2.3), (.6, 2.3), (.9, 1.8), (.9, 0)], BRASS, "Socle", 28)
    k.crystal(o + vec(0, 0, 3.8), UP, 6.6, 1.25, 8, solo=True)
    # Sun ring stands upright behind the crystal.
    k.lathe(o + vec(-3.4, 0, 4.4), (1, 0, 0), [(-.35, 3.5), (-.35, 4.4), (.35, 4.4), (.35, 3.5)], GOLD, "Halo", 48, closed=True)
    k.lathe(o + vec(-3.4, 0, 4.4), (1, 0, 0), [(-.5, 3.3), (-.5, 3.55), (.5, 3.55), (.5, 3.3)], "violet_glow", "HaloLight", 48, closed=True)
    for h, y in ((7.0, 2.0), (5.0, 2.6)):
        x = -24.4 if h > 6 else -21.8
        k.lathe((x, y - .8, 16.8), UP, [(0, 0), (0, .55), (.5, .45), (.9, .2), (h, .07), (h, 0)], BRASS, "Mast", 10)
    k.battery((6.0, 4.0, 10.2), 1.0)
    k.battery((-33.6, 3.6, 10.2), 1.0, aim=(-1, 0, 0))


def crescent(k, gem, prefix, joints, tips, crew, clasp):
    k.prefix = prefix
    mats = {3: BRASS, 7: IVORY, 4: DARK, 5: DARK, 6: DARK} | {(r, i): DARK for r in joints for i in (0, 1, 2)} | {(r, i): IVORY for r in tips for i in (0, 1, 2)}
    rows = [r for r in range(len(gem.rows) - 1) if r not in joints and r not in tips]
    k.skin(gem, GOLD, mats, size=(4.8, 2.6), busy=1.2, inlay=tuple((r, 1) for r in rows[::2]), decals=tuple(("slots", r + .5, 1, .5, 7, 2.4, 1.) for r in rows[1::4]) + tuple(("hatch", r + .5, 1, .5, 2.6, 2.2, .3) for r in rows[3::4]))
    k.crest(gem, 1, .13, IVORY, 1, len(gem.rows) - 2)
    a, b = crew
    k.beads(gem, 0, .5, a, b, int((b - a) * 4), .6, .26, "lamp_amber", skip=5)
    k.beads(gem, 2, .5, a, b, int((b - a) * 4), .6, .26, "lamp_amber", skip=5)
    k.beads(gem, 3, .5, a, b, int((b - a) * 2), 1.2, .34)
    for r in joints:
        for f in (.25, .75):
            k.pod(gem.frame(r + .5, 1, f, 0), 0, 0, 2.2, 2.0, .5, .12, BRASS, .5)
            k.pill(gem.frame(r + .5, 1, f, .5), 0, 0, 1.1, .34, "violet_glow", "gun")
    for s in clasp:
        k.vent(gem.frame(s, 1, .5, 0), 0, 0, 3., 2., 8, z=.2, mat=BRASS)


def crescents(k):
    crescent(k, AFT, "Aft_", (4, 9, 15), (0, 1), (5.1, 19.4), (7.5, 12.5, 17.5))
    for s in (3.4, 13.):  # Clear of the hangar houses.
        k.battery(AFT.point(s, 1, .5) - vec(0, 0, .1), 1.15)
    crescent(k, FORE, "Fore_", (4, 9), (14, 15), (.6, 11.5), (2.5, 6.5))
    for s in (3.4, 7.5):
        k.battery(FORE.point(s, 1, .5) - vec(0, 0, .1), 1.0)
    k.prefix = "Spoke_"
    for p, q, w, t in (((-36, 9, 0), (-36.5, 25.5, 0), 6.0, 2.8), ((-10, 10, 0), (-16, 38.5, 0), 5.4, 2.6), ((28, 8.6, 0), (30.5, 19.5, .2), 4.6, 2.4), ((11, 9.6, 0), (13.5, 31.4, .2), 3.4, 1.8)):
        k.strut(p, q, w, t, DARK, .9, h=.06, c=.02, size=(4., 2.4))
        k.edge([vec(*p) + vec(0, 0, t / 2 + .06), vec(*q) + vec(0, 0, t * .45 + .06)], .24, "violet_glow", n=8, name="Feed")
        d = vec(*q) - vec(*p)
        side = vec(d[1], -d[0], 0) / np.hypot(d[0], d[1])
        for s in (-.36, .36):
            k.rod(vec(*p) + side * s * w + vec(0, 0, -t * .5), vec(*q) + side * s * w + vec(0, 0, -t * .5), .34, "steel", "Ram", 12)


def hangars(k):
    for q, (x, y, w) in enumerate(HANGARS):
        k.prefix = f"Hangar{q}_"
        plan = [(x - w / 2, y - 15), (x + w / 2, y - 15), (x + w / 2, y - 2), (x + w / 2 - 2, y), (x - w / 2 + 2, y), (x - w / 2, y - 2)]
        k.slab(plan, -5.0, 5.4, 1.1, GOLD, name="House", size=(5., 3.), busy=1.1, under=DARK, h=.06, c=.02)
        k.slab([(px * .86 + x * .14, (py - y + 8) * .8 + y - 8) for px, py in plan], 5.2, 6.8, .6, DARK, name="Roof", size=(4., 2.4), busy=.9, belly=False, h=.06, c=.02)
        f = Frame((x, y, .2), (1, 0, 0), (0, 1, 0))
        k.bay(f, w - 6.0, 6.2, 1.5, lights=5)
        top = Frame((x, y - 7.5, 6.86), (0, 1, 0), UP)
        k.chevrons(top.moved(1.5), 4, 3.4, 1.7, mat=IVORY)
        k.trench(top.moved(-3.4), 3.6, 2.2, 12)
        for s in (-1, 1):
            k.pill(Frame((x + s * (w / 2 - 1.4), y - 4, 5.46), (0, 1, 0), UP), 0, 0, 1.6, .45, "lamp_white", BRASS)
            if (q, s) == (1, 1):
                continue  # The crescent fills this wall.
            at = y - (3.9 if q == 0 else 8)  # Outboard of the crescent.
            k.pod(Frame((x + s * w / 2, at, .2), (0, 1, 0), (s, 0, 0)), 0, 0, 3.6, 4.4, .5, .12, DARK, .8)
            for i in range(4):
                k.plate(Frame((x + s * (w / 2 + .5), at - 1.05 + i * .7, .2), (0, 1, 0), (s, 0, 0)), [(-.22, -1.5), (.22, -1.5), (.22, 1.5), (-.22, 1.5)], .1, .02, "lamp_amber" if i != 1 else "black", "Window", base=.02, far=False, decals=())


def engine(k):
    k.prefix = "Drive_"
    for y, x, r in ((5.2, -73.4, 4.0), (15.2, -72.0, 3.7), (24.6, -66.5, 3.1)):
        k.thruster((x, y, 0), r, 3.9 * r, 8)
    for y, z in ((10.2, 1.6), (10.2, -1.6), (19.8, 1.2), (19.8, -1.2)):
        k.rod((-64.0, y, z), (-55.0, y, z), .6, "steel", "Feed", 12)
    tail = blade([((-58.0, 12.0, 3.0), (-43.0, 12.0, 3.4), 1.0, .26), ((-64.0, 14.5, 11.0), (-54.0, 14.5, 11.0), .6, .16), ((-70.0, 16.4, 17.5), (-66.0, 16.4, 17.5), .2, .08)], deck=.5)
    k.skin(tail, GOLD, {7: IVORY, 3: BRASS}, ends={2: IVORY}, size=(4.4, 2.4), name="Fin", inlay=((0, 1), (0, 5)))
    k.beads(tail, 7, .5, .2, 1.8, 13, .8, .16)


def build():
    k = AureanKit(seed=1110, g=4.4)
    for section in (spine, command, crescents, hangars, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-62.0, -73.0, 0, .5, .12),), "rust": .03, "dust": .3}
SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw * (s if n.startswith("Bay") else 1)) for n, x, y, z, yaw in (("Engine_Inner", -73.45, 5.2, 0, 180), ("Engine_Mid", -72.05, 15.2, 0, 180), ("Engine_Outer", -66.55, 24.6, 0, 180), ("Bay_Fore", -14.5, 58.8, .2, 90), ("Bay_Aft", -38.5, 51.8, .2, 90), ("Weapon_Command", 10.45, 4.0, 11.15, 0)) for side, s in (("L", 1), ("R", -1)))
COLLISION = [((-58, -11., -9.), (16., 11., 7.), 3.), ((16., -9.6, -6.6), (52., 9.6, 6.), 3.), ((52., -3.6, -2.8), (71., 3.6, 2.6), 2.), ((-36., -7.6, 6.), (11., 7.6, 17.), 4.), ((-73., -28., -4.2), (-50., 28., 4.2), 3.)] + [(lo, hi, 2.) for s in (1, -1) for lo, hi in (
    ((-24., min(s * 38., s * 57.), -5.), (-5., max(s * 38., s * 57.), 6.8)), ((-46.5, min(s * 32., s * 50.), -5.), (-30.5, max(s * 32., s * 50.), 6.8)), ((-5., min(s * 38., s * 49.), -2.4), (12., max(s * 38., s * 49.), 2.6)), ((-58., min(s * 22., s * 38.), -3.6), (-38., max(s * 22., s * 38.), 4.)),
    ((36., min(s * 2., s * 24.), -2.8), (50., max(s * 2., s * 24.), 3.4)), ((22., min(s * 20., s * 36.), -2.2), (40., max(s * 20., s * 36.), 2.8)), ((6., min(s * 28., s * 37.), -1.6), (22., max(s * 28., s * 37.), 2.2)))]
SHOTS = {"concept": ((-17., -124., 175.), (-.5, 0, 0), 42), "bow": ((128., -74., 70.), (4., -2., 0), 42), "tail": ((-134., -74., 70.), (-7., -3., 0), 42), "deck": ((34., -62., 52.), (-9., -14., 4.), 42)}
