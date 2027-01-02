"""Aurean Shard: an arrowhead fighter of three separate blades on obsidian struts.

Port half in metres, +X forward, +Z up. The wing blades float clear of the fuselage and sweep
forward past the cockpit. One beam gun lies under each wing root.
"""

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, blade, keel
from hardsurface import Frame, rounded, vec

HULL = keel([(-5.0, .52, .34, .80, .05, .09, .40, -.50), (-3.4, .86, .40, 1.14, .04, .08, .56, -.70), (-1.0, .92, .36, 1.22, .02, .07, .58, -.72),
             (1.4, .70, .30, 1.02, 0, .07, .48, -.58), (4.2, .34, .18, .62, -.05, .05, .28, -.34), (7.43, -.02, .03, .07, -.09, .02, .04, -.15)])
WING = blade([((-4.3, 1.75, .02), (.6, 1.75, .02), .30, .05), ((-4.9, 2.9, .06), (1.2, 2.55, .05), .28, .05), ((-4.3, 4.3, .12), (.9, 4.0, .11), .20, .04), ((-2.6, 5.7, .18), (1.9, 5.25, .16), .13, .03), ((1.8, 6.75, .22), (4.4, 6.45, .22), .05, .018)], deck=.42)


def hull(k):
    k.prefix = "Hull_"
    k.skin(HULL, GOLD, {3: DARK, 4: DARK, 2: IVORY, (4, 0): IVORY, (4, 1): IVORY}, ends={0: "gun", 5: DARK}, busy=1.3, inlay=((1, 1), (2, 1), (3, 1)), decals=(
        ("hatch", 1.5, 1, .55, .8, .44, .07), ("slots", .5, 1, .6, 6, .44, .18), ("hatch", 3.4, 1, .5, .7, .30, .05), ("slots", 3.75, 1, .5, 4, .26, .10), ("field", 2.4, 1, .65, .7, .26, "bone"), ("slots", 1.4, 4, .5, 7, .7, .24),
        ("hatch", 2.5, 4, .5, .7, .4, .06), ("mark", 3.1, 1, .8, .2, .05, "amethyst")))
    k.crest(HULL, 1, .026, IVORY, 0, 2)
    top = lambda x, i, f, h=.014: HULL.frame(HULL.at_x(x, i, f), i, f, h)
    k.trench(top(-3.25, 0, 0), 2.3, .36, 18, solo=True)
    for x, f in ((-2.9, .6), (1.9, .5)):
        k.vent(top(x, 1, f, 0), 0, 0, .52, .28, 6, z=.03, mat=BRASS)
    k.pod(top(-4.2, 1, .5), 0, 0, .62, .34, .06, .02, DARK, .06)
    for u in range(4):
        k.pod(top(-4.2, 1, .5, .074), -.2 + u * .13, 0, .05, .26, .02, .006, "steel", .01, far=False)
    for x, i, c in ((-4.6, 2, "lamp_amber"), (.8, 2, "violet_glow"), (3.2, 2, "lamp_white")):
        k.lamp(top(x, i, .5, .0), 0, 0, .16, .05, .01, c)
    for x in (-2.2, .4):
        k.vent(top(x, 4, .5, 0), 0, 0, .7, .30, 7, z=.03, mat="frame")
    # Cockpit: long wedge with two side panes.
    n = {"a0": (-1.55, 0, 1.02), "a1": (-1.45, .32, .97), "a2": (-1.15, .62, .74), "b0": (-.35, 0, 1.36), "b1": (-.35, .30, 1.25), "b2": (-.10, .68, .70), "c0": (1.15, 0, 1.06), "c1": (1.10, .25, .98), "c2": (1.25, .52, .60), "d0": (2.35, 0, .62), "d1": (2.25, .16, .60)}
    k.loft([[(-1.5, 0, .97), (-1.4, .28, .9), (-1.2, .5, .6), (-1.2, 0, .5)], [(-.35, 0, 1.28), (-.35, .26, 1.16), (-.2, .58, .6), (-.2, 0, .5)], [(1.1, 0, .98), (1.05, .2, .9), (1.2, .42, .5), (1.2, 0, .3)], [(2.2, 0, .56), (2.15, .1, .54), (2.1, .14, .4), (2.1, 0, .3)]], "black", "Tub", closed=False)
    k.bridge(n, [("a0", "a1", "b1", "b0"), ("a1", "a2", "b2", "b1"), ("b0", "b1", "c1", "c0"), ("b1", "b2", "c2", "c1"), ("c0", "c1", "d1", "d0"), ("c1", "c2", "d1")], (.2, 0, .3), .055, .04)
    k.crystal((2.95, 0, .52), (1, 0, -.12), .8, .11, 6, solo=True)
    # Keel fin with a sensor crystal.
    k.slab([(-3.6, 0), (1.2, 0), (.4, .20), (-3.1, .20)], -1.18, -.62, .09, BRASS, skip=(0,), name="Keel", busy=.5, size=(1.4, .6), h=.014, c=.005)
    k.crystal((1.1, 0, -.86), (1, 0, 0), .9, .17, 6, solo=True)


def wings(k):
    k.prefix = "Wing_"
    k.skin(WING, GOLD, {3: DARK, 7: IVORY, 4: DARK, 5: DARK, 6: DARK, (3, 1): IVORY, (3, 0): IVORY, (3, 2): IVORY}, ends={0: "gun", 4: IVORY}, size=(1.5, .9), busy=1.2, unique=True, inlay=(1,), decals=(
        ("text", 1.5, 1, .35, .26, "AUR-7", "dark"), ("slots", .5, 1, .3, 6, .5, .2), ("hatch", 2.4, 1, .55, .6, .5, .07), ("slots", 2.6, 0, .5, 4, .3, .12), ("hatch", .5, 1, .75, .6, .34, .05), ("slots", 1.5, 5, .5, 8, .8, .3)))
    k.crest(WING, 1, .020, BRASS, 0, 3)
    at = lambda s, i, f=.5, h=.014: WING.frame(s, i, f, h)
    k.beads(WING, 0, .5, .25, 2.8, 9, .15, .045)
    k.vent(at(1.15, 1, .78, 0), 0, 0, .62, .36, 6, z=.03, mat=BRASS)
    k.crystal(at(2.05, 1, .5, .02).o, (1, .15, 0), .9, .14, 6, cage=None)
    for s, c in ((.3, "lamp_amber"), (3.2, "violet_glow")):
        k.lamp(at(s, 3, .5, 0), 0, 0, .14, .05, .01, c)
    # Struts cross the gap between fuselage and blade.
    for x0, x1, w in ((-3.6, -3.5, .62), (-.9, -.7, .74)):
        k.strut((x0, .92, .02), (x1, 2.15, .05), w, .34, DARK, .9, h=.012)
        for d in (-.17, .17):
            k.rod((x0 + d, .95, .22), (x1 + d, 1.95, .24), .045, "steel", "Ram", 10)
        k.box((x0 - .42, 1.72, -.10), (x0 + .55, 1.98, .36), .03, BRASS, "Clasp", cut=.05)
    for z, c in ((.16, "pipe"), (-.02, "rubber")):
        k.tube([(-2.9, 1.0, z), (-2.5, 1.4, z + .05), (-1.9, 1.5, z + .05), (-1.5, 1.95, z + .02)], .05, c, "Loom", 10, .15)


def guns(k):
    k.prefix = "Gun_"
    k.box((-1.9, 1.95, -.52), (.5, 2.45, -.12), .06, DARK, "Breech", cut=.12)
    for i in range(5):
        k.pod(Frame((-1.6 + i * .36, 2.2, -.52), (1, 0, 0), (0, 0, -1)), 0, 0, .2, .34, .04, .012, "frame", .03, far=i % 2 == 0)
    k.lance((.3, 2.2, -.32), 2.9, .15)


def engine(k):
    k.prefix = "Drive_"
    k.thruster((-7.4, .78, 0), .68, 2.5, 6)
    k.box((-5.6, 0, -.35), (-4.6, .9, .40), .06, "gun", "Yoke", cut=.1)
    for z in (.48, -.48):
        k.rod((-6.2, .25, z * .8), (-4.9, .25, z), .07, "steel", "Feed", 10)
    k.lathe((-5.9, 0, 0), (1, 0, 0), [(0, 0), (0, .20), (.15, .26), (1.2, .26), (1.2, 0)], "frame", "Pump", 18)


def build():
    k = AureanKit(seed=1102)
    for section in (hull, wings, guns, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-5.4, -7.3, 0, .5, .1),), "rust": .03, "dust": .3}
SOCKETS = (("Engine_Main_L", (-7.43, .78, 0), 180), ("Engine_Main_R", (-7.43, -.78, 0), 180), ("Weapon_Root_L", (3.25, 2.2, -.32), 0), ("Weapon_Root_R", (3.25, -2.2, -.32), 0))
COLLISION = [((-7.4, -1.4, -1.0), (2.0, 1.4, 1.3), .3), ((2., -.8, -.5), (7.2, .8, .7), .2), ((-4.9, 1.6, -.5), (1.2, 4.3, .45), .1), ((-4.9, -4.3, -.5), (1.2, -1.6, .45), .1), ((-2.6, 4.3, -.1), (4.2, 6.7, .4), .08), ((-2.6, -6.7, -.1), (4.2, -4.3, .4), .08)]
SHOTS = {"concept": ((-3.8, -15.0, 15.0), (-.2, 0, 0), 40), "bow": ((12., -7.2, 5.4), (.8, -.3, 0), 42), "tail": ((-14., -8.2, 6.4), (-2.0, -.3, 0), 42), "deck": ((3.4, -5.2, 5.4), (-1.0, -.8, .2), 42)}
