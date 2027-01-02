"""Aurean Halo: a dagger fuselage through the middle of a flat golden ring.

Port half in metres, +X forward, +Z up. Obsidian spokes carry the ring, which holds the crystals
that feed the two beam guns.
"""

from math import cos, radians, sin

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, arc, blade, keel
from hardsurface import Frame, rounded, vec

HULL = keel([(-7.0, .50, .36, .86, .05, .10, .44, -.55), (-5.0, .90, .44, 1.26, .05, .10, .62, -.80), (-1.5, 1.05, .42, 1.40, .02, .08, .66, -.90),
             (2.0, .86, .36, 1.22, 0, .08, .58, -.74), (6.0, .46, .22, .76, -.06, .06, .36, -.44), (10.05, -.04, .03, .08, -.12, .02, .05, -.19)])
CX, R = -1.0, 5.0
RING = arc(CX, R, .95, lambda a: .30 + .05 * cos(radians(2 * a)), 0, 180, 20, e=.22, deck=.50)
GUN = (4.3, .0)


def spot(a, r, z=0.):
    return vec(CX + r * cos(radians(a)), r * sin(radians(a)), z)


def hull(k):
    k.prefix = "Hull_"
    k.skin(HULL, GOLD, {3: DARK, 4: DARK, 2: IVORY, (4, 0): IVORY, (4, 1): IVORY}, ends={0: "gun", 5: DARK}, busy=1.3, inlay=((1, 1), (2, 1), (3, 1)), decals=(
        ("hatch", 1.4, 1, .55, .9, .5, .08), ("slots", .5, 1, .55, 6, .5, .2), ("hatch", 2.5, 1, .5, .9, .4, .06), ("slots", 3.3, 1, .5, 5, .36, .14), ("field", 2.2, 1, .6, .8, .3, "bone"), ("slots", 1.5, 4, .5, 8, .9, .3), ("hatch", 2.4, 4, .5, .9, .5, .08),
        ("mark", 3.6, 1, .75, .26, .05, "amethyst")))
    k.crest(HULL, 1, .030, IVORY, 0, 2)
    top = lambda x, i, f, h=.014: HULL.frame(HULL.at_x(x, i, f), i, f, h)
    k.trench(top(-4.3, 0, 0), 2.6, .44, 20, solo=True)
    k.vent(top(-5.6, 1, .5, 0), 0, 0, .7, .36, 7, z=.03, mat=BRASS)
    k.vent(top(3.1, 1, .5, 0), 0, 0, .55, .26, 6, z=.03, mat=BRASS)
    k.sigil(top(-2.15, 0, 0, .012), .34, solo=True)
    for x, c in ((-6.4, "lamp_amber"), (1.4, "violet_glow"), (4.4, "lamp_white"), (6.8, "violet_glow")):
        k.lamp(top(x, 2, .5, 0), 0, 0, .18, .06, .01, c)
    for x in (-3.6, .6):
        k.vent(top(x, 4, .5, 0), 0, 0, .9, .36, 8, z=.03, mat="frame")
    n = {"a0": (-1.35, 0, 1.18), "a1": (-1.25, .36, 1.12), "a2": (-.95, .74, .84), "b0": (.1, 0, 1.56), "b1": (.1, .34, 1.44), "b2": (.4, .80, .78), "c0": (1.95, 0, 1.24), "c1": (1.90, .29, 1.15), "c2": (2.1, .62, .68), "d0": (3.5, 0, .76), "d1": (3.4, .20, .73)}
    k.loft([[(-1.3, 0, 1.1), (-1.2, .3, 1.02), (-1., .6, .7), (-1., 0, .6)], [(.1, 0, 1.47), (.1, .29, 1.34), (.3, .68, .66), (.3, 0, .5)], [(1.9, 0, 1.15), (1.85, .23, 1.06), (2., .5, .56), (2., 0, .4)], [(3.35, 0, .68), (3.3, .13, .66), (3.25, .17, .5), (3.25, 0, .3)]], "black", "Tub", closed=False)
    k.bridge(n, [("a0", "a1", "b1", "b0"), ("a1", "a2", "b2", "b1"), ("b0", "b1", "c1", "c0"), ("b1", "b2", "c2", "c1"), ("c0", "c1", "d1", "d0"), ("c1", "c2", "d1")], (.6, 0, .3), .06, .045)
    k.slab([(-5.4, 0), (1.6, 0), (.6, .26), (-4.8, .26)], -1.42, -.80, .11, BRASS, skip=(0,), name="Keel", busy=.6, size=(1.6, .7), h=.014, c=.005)
    k.crystal((1.5, 0, -1.08), (1, 0, 0), 1.1, .20, 6, solo=True)


def ring(k):
    k.prefix = "Ring_"
    # Alternating sectors: four calm gold arcs, parted by obsidian joints where the spokes land.
    joints = (4, 5, 14, 15)
    mats = {7: IVORY, 3: BRASS, 4: DARK, 5: DARK, 6: DARK} | {(r, i): DARK for r in joints for i in (0, 1, 2, 3, 7)}
    k.skin(RING, GOLD, mats, size=(1.3, .8), busy=1.1, inlay=((0, 1), (7, 1), (12, 1), (19, 1)), decals=tuple(("slots", s, 1, .5, 5, .4, .2) for s in (1.5, 8.5, 12.5, 17.5)) + tuple(("hatch", s, 1, .5, .5, .5, .07) for s in (2.5, 6.5, 10.5, 16.5)))
    at = lambda s, i, f=.5, h=.014: RING.frame(s, i, f, h)
    for s in (9.0, 11.0, 2.0, 18.0):  # Crystals ride in bezels on the crest.
        f = at(s, 1)
        k.lathe(f.o, UP, [(-.1, 0), (-.1, .30), (.05, .30), (.09, .25), (.09, .17), (.03, .15), (.03, 0)], DARK, "Bezel", 24)
        k.crystal(f.at(0, 0, .09), (1, 0, 0), .52, .11, 6)
    for r in range(20):
        if r not in joints:
            k.beads(RING, 0, .5, r + .2, r + .8, 2, .12, .05)
            k.beads(RING, 2, .5, r + .35, r + .65, 1, .20, .05, "lamp_white" if r % 5 == 0 else "violet_glow")
    for r in joints:
        k.pod(at(r + .5, 1, .5), 0, 0, .46, .62, .08, .025, BRASS, .08)
        for v in (-.2, .2):
            k.bolt(at(r + .5, 1, .5, .09), 0, v, .04)
    for a in (22, 58, 122, 158):
        k.vent(RING.frame(a / 9, 5, .5, 0), 0, 0, .7, .4, 7, z=.03, mat="frame")
    # Spokes.
    for a, x0 in ((45, 1.2), (135, -3.2)):
        k.strut((x0, 1.15, 0), spot(a, 4.25), .86, .36, DARK, .9, h=.012)
        k.edge([(x0, 1.2, .22), spot(a, 4.2, .20)], .05, "violet_glow", n=8, name="Feed")
        side = vec(-sin(radians(a)), cos(radians(a)), 0)
        for s in (-.3, .3):
            k.rod(vec(x0, 1.2, -.14) + side * s, spot(a, 4.25, -.16) + side * s, .05, "steel", "Ram", 10)
        for q in (.35, .65):
            k.pod(Frame(vec(x0, 1.15, 0) * (1 - q) + spot(a, 4.25) * q + vec(0, 0, .17), spot(a, 1) - vec(CX, 0, 0), UP), 0, .24, .34, .2, .04, .012, "frame", .03)


def guns(k):
    """Beam guns rest on the ring's forward quarter."""
    k.prefix = "Gun_"
    y = 2.9
    k.slab([(1.2, y - .36), (4.0, y - .36), (4.5, y - .16), (4.5, y + .16), (4.0, y + .36), (1.2, y + .36), (.7, y + .14), (.7, y - .14)], -.78, -.30, .10, DARK, size=(1., .5), name="Breech", h=.014, c=.005, busy=.8)
    k.box((1.6, y - .2, -.34), (3.4, y + .2, -.02), .04, "gun", "Saddle", cut=.06)
    k.lance((4.3, y, -.54), 3.6, .19)
    k.pod(Frame((2.4, y, -.79), (1, 0, 0), (0, 0, -1)), 0, 0, 1.2, .4, .05, .015, BRASS, .08)


def engine(k):
    k.prefix = "Drive_"
    k.thruster((-9.75, .92, 0), .80, 2.9, 6)
    k.box((-7.6, 0, -.42), (-6.6, 1.05, .46), .07, "gun", "Yoke", cut=.12)
    for z in (.52, -.52):
        k.rod((-8.2, .28, z * .8), (-6.9, .28, z), .08, "steel", "Feed", 10)
    k.lathe((-8.0, 0, 0), (1, 0, 0), [(0, 0), (0, .24), (.15, .30), (1.2, .30), (1.2, 0)], "frame", "Pump", 18)
    fin = blade([((-7.6, 1.0, .75), (-5.0, 1.0, .75), .12, .03), ((-9.4, 1.9, 2.3), (-8.2, 1.9, 2.3), .05, .02)], deck=.45)
    k.skin(fin, GOLD, {7: IVORY, 3: BRASS}, ends={1: BRASS}, size=(1.1, .7), name="Fin", decals=(("slots", .5, 1, .5, 5, .4, .16),))


def build():
    k = AureanKit(seed=1104)
    for section in (hull, ring, guns, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-7.6, -9.7, 0, .5, .1),), "rust": .03, "dust": .3}
SOCKETS = (("Engine_Main_L", (-9.78, .92, 0), 180), ("Engine_Main_R", (-9.78, -.92, 0), 180), ("Weapon_Ring_L", (7.95, 2.9, -.54), 0), ("Weapon_Ring_R", (7.95, -2.9, -.54), 0))
COLLISION = [((-9.7, -1.8, -1.0), (3., 1.8, 1.5), .4), ((3., -1., -.7), (10., 1., .9), .25)] + [(lo, hi, .1) for s in (1, -1) for lo, hi in (
    ((-3.5, min(s * 3.9, s * 6.), -.45), (1.5, max(s * 3.9, s * 6.), .45)), ((1.5, min(s * 2.2, s * 5.2), -.8), (4.4, max(s * 2.2, s * 5.2), .45)), ((-6.4, min(s * 2.2, s * 5.2), -.45), (-3.5, max(s * 2.2, s * 5.2), .45)))]
SHOTS = {"concept": ((-4.8, -18.0, 19.8), (-.1, 0, 0), 42), "bow": ((16., -9., 7.), (.4, -.3, 0), 42), "tail": ((-18., -10., 8.), (-1.6, -.3, 0), 42), "deck": ((5., -7.5, 6.4), (-.6, -1.4, .1), 42)}
