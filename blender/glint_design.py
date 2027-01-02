"""Aurean Glint: a needle scout whose bow splits into two tines around a beam emitter.

Port half in metres, +X forward, +Z up.
"""

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, blade, keel
from hardsurface import Frame, rounded, vec

HULL = keel([(-4.35, .42, .30, .62, .02, .08, .34, -.40), (-3.2, .66, .36, .92, .03, .07, .48, -.56), (-1.2, .80, .34, 1.14, .02, .06, .52, -.62),
             (.6, .62, .30, 1.02, 0, .06, .46, -.54), (2.0, .36, .24, .78, -.02, .05, .36, -.40), (2.7, .20, .18, .60, -.03, .05, .28, -.30)])
TINE = blade([((1.2, .30, -.02), (1.2, .98, -.02), .34, .07), ((2.4, .34, -.03), (2.4, .90, -.03), .32, .06), ((4.2, .36, -.05), (4.2, .74, -.05), .22, .05), ((6.5, .34, -.08), (6.5, .42, -.08), .05, .025)])
FIN = blade([((-3.9, .80, .05), (-1.0, .95, .05), .17, .04), ((-4.25, 1.9, .10), (-2.45, 1.9, .10), .12, .03), ((-5.35, 3.15, .18), (-4.55, 3.15, .18), .05, .02)], deck=.45)


def hull(k):
    k.prefix = "Hull_"
    k.skin(HULL, GOLD, {3: DARK, 4: DARK, 2: BRASS}, ends={0: "gun", 5: DARK}, busy=1.3, inlay=((1, 1), (2, 1), (3, 1)), decals=(
        ("hatch", 1.4, 1, .5, .55, .36, .06), ("slots", .6, 1, .55, 5, .34, .14), ("field", 2.4, 1, .6, .5, .22, "bone"), ("hatch", .5, 0, .3, .5, .30, .05), ("slots", 1.5, 4, .5, 6, .5, .2)))
    k.crest(HULL, 1, .022, IVORY, 0, 3)
    top = lambda x, i, f, h=.014: HULL.frame(HULL.at_x(x, i, f), i, f, h)
    # Dorsal spine: a lit channel from the drive to the cockpit.
    k.trench(top(-3.0, 0, 0.).moved(0, 0), 1.9, .30, 14, solo=True)
    for x, f in ((-2.3, .55), (.95, .4)):
        k.vent(top(x, 1, f, 0), 0, 0, .42, .24, 5, z=.03, mat=BRASS)
    for x, c in ((-3.7, "lamp_amber"), (1.5, "violet_glow")):
        k.lamp(top(x, 2, .5), 0, 0, .14, .05, .01, c)
    k.pod(top(-3.55, 1, .45), 0, 0, .5, .26, .05, .015, DARK, .05)
    for u in (-.14, 0, .14):
        k.pod(top(-3.55, 1, .45, .064), u, 0, .05, .2, .02, .006, "steel", .01, far=False)
    k.clamp(Frame((-2.9, .56, -.47), (1, 0, 0), (0, .75, -.65)), 2, .12, .045, .5)
    # Cockpit wedge.
    n = {"a0": (-1.55, 0, .93), "a1": (-1.45, .30, .86), "a2": (-1.25, .52, .68), "b0": (-.55, 0, 1.20), "b1": (-.55, .27, 1.10), "b2": (-.35, .58, .66), "c0": (.85, 0, .78), "c1": (.80, .20, .74), "c2": (.72, .42, .52)}
    k.loft([[(-1.5, 0, .9), (-1.4, .28, .82), (-1.3, .46, .6), (-1.3, 0, .5)], [(-.55, 0, 1.13), (-.55, .24, 1.03), (-.4, .5, .6), (-.4, 0, .5)], [(.80, 0, .72), (.75, .16, .68), (.7, .34, .48), (.7, 0, .3)]], "black", "Tub", closed=False)
    k.bridge(n, [("a0", "a1", "b1", "b0"), ("a1", "a2", "b2", "b1"), ("b0", "b1", "c1", "c0"), ("b1", "b2", "c2", "c1")], (-.3, 0, .3), .05, .035)
    k.pod(top(1.35, 0, 0), 0, 0, .55, .26, .05, .015, IVORY, .06, solo=True)


def tines(k):
    k.prefix = "Tine_"
    k.skin(TINE, GOLD, {2: BRASS, 3: BRASS, 7: IVORY, 4: DARK, 5: DARK, 6: DARK}, ends={0: "gun"}, size=(1.1, .5), busy=1.1, decals=(("slots", .7, 0, .5, 4, .24, .09), ("hatch", 1.4, 1, .5, .34, .10, .03)))
    at = lambda s, i, f=.5, h=.014: TINE.frame(s, i, f, h)
    for s in (.35, .75, 1.15, 1.5):
        k.pod(at(s, 3, .5, 0), 0, 0, .22, .10, .05, .012, ("gun", "frame")[int(s * 10) % 2], .02)
    k.beads(TINE, 7, .5, .9, 2.3, 5, .12, .035)
    # Emitter between the tines.
    k.lathe((2.55, 0, -.05), (1, 0, 0), [(0, 0), (0, .20), (.10, .24), (.40, .24), (.46, .17), (.80, .15), (.84, .20), (.98, .20), (1.02, .12), (1.02, 0)], "barrel", "Emitter", 20)
    k.crystal((3.95, 0, -.05), (1, 0, 0), 1.1, .15, 6, solo=True)
    for x in (2.8, 3.42):
        k.box((x, .12, -.12), (x + .12, .44, .02), .02, "frame", "Bridge")


def fins(k):
    k.prefix = "Fin_"
    k.skin(FIN, GOLD, {3: BRASS, 7: IVORY, 4: DARK, 5: DARK, 6: DARK}, ends={2: BRASS}, size=(1.1, .7), inlay=(0, 2), decals=(("slots", .55, 1, .35, 5, .36, .16), ("hatch", 1.35, 1, .5, .36, .26, .04), ("text", .6, 1, .78, .15, "A-01", "dark")), unique=True)
    k.beads(FIN, 1, .12, .25, 1.5, 6, .12, .04)
    # Hinge block and wingtip lamp.
    k.strut((-3.5, .75, .05), (-1.5, .95, .05), .34, .46, DARK, .8)
    for x in (-3.1, -2.5, -1.9):
        k.rod((x, .92, .22), (x - .06, 1.20, .19), .045, "steel", "Ram", 10)
    k.lathe((-5.3, 3.2, .18), (1, 0, 0), [(0, 0), (0, .05), (.7, .05), (.8, .02), (.8, 0)], BRASS, "Tip", 10)
    k.lathe((-5.40, 3.2, .18), (1, 0, 0), [(0, 0), (.02, .035), (.12, .045), (.12, 0)], "lamp_amber", "TipLamp", 10)


def engine(k):
    k.prefix = "Drive_"
    k.thruster((-5.35, 0, .0), .66, 1.5, 6)
    for y, z in ((.40, .50), (.60, -.38)):
        k.rod((-4.7, y * .9, z), (-4.0, y, z * .8), .055, "steel", "Feed", 10)
    # Ventral keel blade carries the sensor crystal.
    k.slab([(-3.1, 0), (.4, 0), (-.1, .16), (-2.7, .16)], -1.02, -.50, .07, BRASS, skip=(0,), name="Keel", busy=.3, size=(1.2, .6), h=.014, c=.005)
    k.crystal((.35, 0, -.74), (1, 0, 0), .7, .14, 6, solo=True)


def build():
    k = AureanKit(seed=1101)
    for section in (hull, tines, fins, engine):
        section(k)
    return k.finish(shift=-0.51)


LIVERY = {"soot": ((-4.51, -5.81, 0, .5, .1),), "rust": .03, "dust": .3}
SOCKETS = (("Engine_Core", (-5.89, 0, 0), 180), ("Weapon_Beam", (4.09, 0, -.05), 0))
COLLISION = [((-5.81, -1.1, -.9), (2.09, 1.1, 1.1), .25), ((0.69, -1., -.4), (5.49, 1., .35), .1), ((-5.81, 1., -.15), (-1.51, 3.2, .35), .06), ((-5.81, -3.2, -.15), (-1.51, -1., .35), .06)]
SHOTS = {"concept": ((-3.51, -10.6, 10.3), (-0.41, -.1, 0), 42), "bow": ((7.99, -4.6, 3.4), (0.39, -.2, 0), 46), "tail": ((-10.51, -5.2, 4.2), (-2.31, -.3, 0), 46), "deck": ((2.09, -3.4, 4.0), (-1.21, 0, .3), 46)}
