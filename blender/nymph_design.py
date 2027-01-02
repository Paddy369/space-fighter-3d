"""Katuri Nymph: a jade courier sheltered by two azure crescents, after the concept sheet."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit, Limb

DRUM = Body({-.75: (1.30, 1.02, -.95, 0, 2.5, 2.5), -.3: (1.58, 1.26, -1.15, 0, 2.5, 2.5), .7: (1.64, 1.32, -1.20, 0, 2.5, 2.5), 1.45: (1.42, 1.12, -1.05, 0, 2.5, 2.5)})
COCKPIT = Body({1.55: (1.36, 1.16, -1.02, 0, 3., 3.), 1.9: (1.52, 1.30, -1.12, 0, 3., 3.), 3.0: (1.48, 1.22, -1.08, 0, 2.9, 2.9), 4.2: (1.30, .92, -.94, -.03, 2.7, 2.7), 5.4: (.98, .56, -.72, -.06, 2.6, 2.6), 6.15: (.68, .30, -.50, -.08, 2.5, 2.5)})
GLASS = Body({3.15: (.34, 1.30, .9, 1.05, 2., 2.), 3.45: (.72, 1.56, .8, .98, 2., 2.), 4.1: (.94, 1.62, .62, .82, 2., 2.), 4.8: (.86, 1.34, .46, .62, 2., 2.), 5.35: (.58, .94, .36, .46, 2., 2.), 5.65: (.24, .58, .32, .40, 2., 2.)})
CRESCENT = Limb({0.: (.05, .05, -.05, 0, 2., 2.), .08: (.26, .16, -.14, 0, 2.2, 2.2), .22: (.66, .34, -.22, 0, 2.4, 2.4), .42: (.98, .46, -.28, 0, 2.5, 2.5), .62: (1.04, .46, -.28, 0, 2.5, 2.5), .80: (.98, .38, -.24, 0, 2.4, 2.4, .05), .93: (.70, .24, -.16, 0, 2.2, 2.2, -.02), 1.: (.30, .10, -.08, 0, 2., 2., -.20)},
                [(-2.6, 2.15, .45), (-1.0, 2.55, .58), (.7, 3.05, .66), (2.6, 3.35, .66), (4.5, 2.95, .56), (6.0, 2.10, .42)])


def body(k):
    k.prefix = "Body_"
    k.core(DRUM, -.72, 1.42, .05)
    k.cover(DRUM, -.75, 1.45, 0, 1, "hull_leaf", (1., .8), .016, .006, lines=layout, busy=1.4, decals=(("hatch", .6, .12, .3, .5, .05), ("hatch", .6, .32, .5, .4, .05)))
    k.band(DRUM, [(1.42, t / 10) for t in range(11)], .16, .05, .05, "gun", "Gap")
    k.core(COCKPIT, 1.57, 6.12, .05)
    k.cover(COCKPIT, 1.55, 2.95, 0, 1, "hull_leaf", (.95, .9), .05, .015, lines=layout, rimline=.06, name="Collar", busy=.9, decals=(("slots", 2.3, .10, 4, .4, .3), ("hatch", 2.2, .22, .8, .55, .09)))
    k.cover(COCKPIT, 2.96, 6.15, 0, .5, "hull_leaf", (1.1, .8), .016, .006, lines=layout, name="Bow", decals=(("mark", 3.6, .42, .2, .05, "gold"), ("slots", 4.6, .44, 3, .24, .12)))
    k.cover(COCKPIT, 2.96, 6.15, .504, 1, "hull_leaf", (1.2, .9), .016, .006, name="Belly")
    at = lambda x, t, h=.016: COCKPIT.frame(x, t, h)
    k.grille(at(2.2, .32, .05), 0, 0, .55, .14, 1, "lamp_amber", "hull_lime")
    k.stud(at(5.3, .28), 0, 0, .09, "steel")
    k.stud(at(3.4, .47), 0, 0, .08, "hull_leaf")
    # Handle block bridging drum and collar.
    k.slab(ccw([(1.0, 0), (1.95, 0), (1.95, .34), (1.0, .34)]), 1.05, 1.56, .06, "hull_leaf", size=(.6, .4), name="Handle", skip=(0,), lines=layout, busy=.4)
    # Lime bumpers and the grilled bow port.
    path = Limb({0.: (.10, .16, -.16, 0, 2.6, 2.6), .2: (.18, .24, -.24, 0, 2.6, 2.6), .8: (.18, .24, -.24, 0, 2.6, 2.6), 1.: (.12, .18, -.18, 0, 2.6, 2.6)}, [(5.05, 1.32, -.10), (5.75, 1.16, -.10), (6.28, .80, -.10), (6.45, .42, -.10)])
    k.hide(path, 0, path.length, "hull_lime", size=(.7, .5), lines=layout, inset_=.04, busy=.5)
    k.box((6.0, 0, -.38), (6.42, .30, .14), .04, "frame", "Port", cut=.08)
    f = Frame((6.42, 0, -.12), (0, 1, 0), (1, 0, 0))
    for i in range(3):
        k.plate(f.moved((i - 1) * .16, 0), rounded(0, 0, .07, .34, .02), .07, .015, "steel", "Bar", far=i == 1, decals=(), solo=True)
    # Side gun cylinders under the crescents.
    k.lathe((2.7, 1.82, .10), (1, 0, 0), [(0, 0), (0, .26), (.1, .30), (1.0, .30), (1.05, .26), (1.2, .26), (1.25, .31), (1.5, .31), (1.55, .24), (2.3, .22), (2.4, .17), (2.4, 0)], "barrel", "Canister", 26)
    for i in range(6):
        k.lathe((2.95 + i * .11, 1.82, .10), (1, 0, 0), [(0, .28), (.0, .325), (.05, .325), (.05, .28)], "frame", "Rib", 24, closed=True)
    k.lathe((2.25, 1.72, .30), (-.15, .25, 1), [(0, 0), (0, .30), (.3, .30), (.36, .24), (.36, .14), (.30, .10), (.30, 0)], "gun", "Roller", 26)


def canopy(k):
    """Rose bubble in hexagonal gold frames."""
    k.prefix = "Canopy_"
    k.bubble(GLASS, 3.16, 5.64, .84, "hull_gold", (.74, .03, .24), [(3.24, 0), (3.26, .4), (3.42, .78), (4.1, .84), (4.8, .84), (5.35, .80), (5.54, .4), (5.56, 0)],
             [([(3.30, .42), (3.95, .30), (3.95, 0)], .09), ([(3.95, .30), (4.10, .62), (4.1, .84)], .08), ([(5.50, .34), (5.05, .46), (4.9, .84)], .08)], .17, .06,
             (("hud", 4.55, .06, .32, .26), ("hud", 4.35, .34, .3, .26), ("ember", 4.9, .2, .5, .12), ("seat", 4.1, 0, .36, .36)))


def crescents(k):
    k.prefix = "Crescent_"
    L = CRESCENT.length
    k.hide(CRESCENT, 0, L, "hull_azure", size=(1.15, .95), busy=1.2, inset_=.04, top=dict(decals=(("facet", 3.0, .15, 1.1, .8, "teal"), ("facet", 5.6, -.1, 1.0, .7, "teal"), ("facet", 1.9, .0, .8, .6, "indigo"), ("slots", 4.6, .25, 4, .3, .22), ("slots", 6.9, .1, 3, .24, .2))))
    k.cover(CRESCENT, .25, L - .1, .36, .64, "hull_azure", (1.1, .6), .05, .015, name="Edge", base=.05, rimline=.05, lines=layout, busy=.3)
    at = lambda s, t, h=.016: CRESCENT.frame(s, t, h)
    k.stud(at(2.35, -.30), 0, 0, .15, "steel")
    for s, t, c in ((5.9, .25, "lamp_red"), (3.9, .05, "lamp_amber"), (6.1, .42, "lamp_green"), (8.2, .40, "lamp_red")):
        k.pill(at(s, t), 0, 0, .12, .08, c, "gun")
    # Machinery below the inner rim.
    k.cover(CRESCENT, 3.2, 7.4, 1.42, 1.60, "gun", (.5, .2), .03, .008, name="Works", lines=layout, busy=2.)
    # Azure hood joins both crescents over the spine, with a V-shaped prow.
    k.slab(ccw([(-3.3, .95), (-2.2, .95), (-2.0, .62), (-1.05, .62), (-.95, 0), (-.55, 0), (-.50, .55), (-.10, .95), (-.30, 1.35), (-.75, 1.6), (-1.3, 2.3), (-2.3, 2.25), (-3.3, 1.55)]), 1.18, 1.44, .06, "hull_azure", size=(1., .8), name="Hood", lines=layout, busy=1.,
           skip=(next(i for i, (a, b) in enumerate([((-.95, 0), (-.55, 0))])) + 4,))
    k.pill(Frame((-1.3, 1.02, 1.455), (1, 0, 0), (0, 0, 1)), 0, 0, .12, .34)


def pods(k):
    """Outrigger drums on ribbed necks and the long trailing masts."""
    k.prefix = "Pod_"
    for x in (.45, 1.15, 1.85):
        k.lathe((x, 3.6, .05), (0, 1, 0), [(0, 0), (0, .30), (1.0, .30), (1.0, 0)], "gun", "Neck", 22)
        for i in range(4):
            k.lathe((x, 3.98 + i * .13, .05), (0, 1, 0), [(0, .28), (0, .36), (.07, .36), (.07, .28)], "frame", "Rib", 24, closed=True)
    drum = Limb({0.: (1.18, .62, -.60, 0, 3.4, 3.4), .1: (1.36, .74, -.70, 0, 3.4, 3.4), .6: (1.40, .76, -.72, 0, 3.4, 3.4), .84: (1.22, .62, -.60, 0, 3.2, 3.2), 1.: (.86, .36, -.36, 0, 3., 3.)}, [(1.12, 4.45, .05), (1.12, 5.72, .05)], side=(1, 0, 0))
    k.hide(drum, 0, drum.length, "hull_leaf", size=(.9, .8), lines=layout, busy=1.3)
    k.band(drum, [(.66, t) for t in (.22, .3, .4, .5, .6, .7, .78)], .24, .05, .03, "gun", "Visor")
    k.stud(drum.frame(.66, .34, .05), 0, 0, .13, "steel")
    k.stud(drum.frame(.55, -.10, .014), 0, 0, .13, "steel")
    for i in range(5):
        k.plate(drum.frame(.22 + i * .15, -.40, .014), rect(0, 0, .07, .46), .05, .012, "gun", "Gill", far=i % 2 == 0, decals=())
    k.pill(drum.frame(1.16, .46, .01), 0, 0, .07, .26, "lamp_red", "gun")
    k.slab(ccw([(-.9, 3.2), (.3, 3.2), (.3, 4.1), (-.2, 4.4), (-.5, 4.4), (-.9, 4.0)]), -.25, .30, .07, "hull_leaf", size=(.8, .6), name="Bracket", lines=layout, busy=.7)
    y, z, ax = 3.55, .08, (-1, 0, 0)
    k.lathe((-.6, y, z), ax, [(0, 0), (0, .26), (.5, .26), (.55, .20), (.7, .20), (.75, .28), (1.25, .28), (1.3, .22), (1.5, .22), (1.55, .30), (2.5, .30), (2.6, .24), (2.75, .24), (3.0, .13), (3.8, .11), (3.85, .15), (4.0, .15), (4.05, .06), (4.9, .05), (4.9, 0)], "hull_leaf", "Mast", 24)
    for i in range(8):
        a = i * tau / 8
        n = vec(0, cos(a), sin(a))
        k.plate(Frame(vec(-2.65, y, z) + n * .30, ax, n), rect(0, 0, .8, .09), .03, .01, "hull_leaf", "Flute", far=i % 2 == 0, decals=())
    for d in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        k.lathe((-5.42, y, z), d, [(0, 0), (0, .09), (.1, .07), (.55, .035), (.55, 0)], "hull_leaf", "Prong", 12)
        k.lathe(vec(-5.42, y, z) + vec(d) * .55, d, [(0, 0), (0, .055), (.05, .05), (.09, .03), (.1, 0)], "lamp_green", "Tip", 12)
    k.lathe((-5.5, y, z), ax, [(0, 0), (0, .06), (.06, .05), (.1, 0)], "lamp_green", "Tip", 12)
    k.dome(Frame((-1.65, y, z + .28), (1, 0, 0), (0, 0, 1)), 0, 0, .09, "lamp_green")
    k.slab(ccw([(-2.9, 2.3), (-.9, 2.3), (-.9, 3.35), (-1.6, 3.35), (-2.9, 2.9)]), -.30, .22, .08, "hull_lime", size=(.8, .6), name="Shoulder", lines=layout, busy=1.)


def tail(k):
    k.prefix = "Tail_"
    z = k.stern(-5.25, -.62, 2.35, 1.22, "hull_leaf", "hull_leaf")
    f = Frame((0, 0, z["side"]), (1, 0, 0), (0, 0, 1))
    k.pod(f, -3.45, 1.50, .9, .5, .10, .03, "hull_lime", .1, decals=())
    k.pill(f.moved(0, 0, .10), -3.45, 1.50, .24, .15)
    k.vent(f, -2.35, 1.55, .5, .5, 6, z=.05, mat="hull_leaf")
    b = f.moved(0, 0, z["block"] - z["side"])
    for x, y in ((-2.3, .75), (-3.6, .7)):
        k.stud(b, x, y, .10, "frame")
    k.cluster(-6.5, .62, .95)


def build():
    k = KaturiKit(seed=37)
    for section in (body, canopy, crescents, pods, tail):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-5.4, -6.5, 0, .55, .12),), "rust": .2}
SOCKETS = (("Engine_Core", (-6.52, 0, 0), 180), ("Sensor_Bow", (6.55, 0, -.12), 0))
COLLISION = [((-5.3, -2.3, -1.1), (-.6, 2.3, 1.4), .2), ((-.8, -1.6, -1.15), (4., 1.6, 1.35), .4), ((3.8, -1.3, -.9), (6.5, 1.3, 1.2), .3), ((-6.5, -1.5, -.7), (-5.2, 1.5, .8), .2), ((-1.2, 2.2, .3), (5.2, 4.2, 1.1), .1), ((-1.2, -4.2, .3), (5.2, -2.2, 1.1), .1),
             ((-.3, 4.1, -.7), (2.5, 5.7, .8), .2), ((-.3, -5.7, -.7), (2.5, -4.1, .8), .2)]
SHOTS = {"concept": ((-1.2, -7.5, 18.8), (.0, -.15, 0), 44), "bow": ((11., -5.5, 5.), (1.5, -.3, 0), 44), "tail": ((-12, -5.5, 6.), (-2., -.2, 0), 44), "deck": ((5.5, -4.8, 5.), (1.4, -.3, .6), 42)}
