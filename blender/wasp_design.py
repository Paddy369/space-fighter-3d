"""Katuri Wasp: a rammer with a jade head and two hinged gold mandibles, after the concept sheet."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit, Limb

HEAD = Body({-2.15: (1.55, 1.10, -1.00, 0, 2.8, 2.8), -1.6: (2.02, 1.42, -1.25, 0, 2.7, 2.7), -.5: (2.20, 1.62, -1.38, 0, 2.6, 2.6), .7: (2.06, 1.56, -1.34, 0, 2.5, 2.5), 1.7: (1.66, 1.28, -1.16, -.02, 2.4, 2.4),
             2.5: (1.14, .84, -.86, -.05, 2.3, 2.3), 2.95: (.70, .44, -.56, -.07, 2.2, 2.2), 3.12: (.34, .14, -.30, -.08, 2.1, 2.1)})


def head(k):
    k.prefix = "Head_"
    k.core(HEAD, -2.12, 3.10, .06)
    k.cover(HEAD, -2.15, 1.30, 0, .5, "hull_leaf", (1.35, 1.15), .016, .006, busy=1.2, decals=(("slots", -.9, .36, 4, .3, .16), ("print", .5, .06, .4, .08), ("hatch", -.2, .40, .6, .34, .06)))
    k.cover(HEAD, -2.15, 1.30, .504, 1, "hull_leaf", (1.4, 1.1), .016, .006, name="Belly")
    k.cover(HEAD, 1.34, 3.12, .36, 1, "hull_leaf", (1.0, .8), .016, .006, name="Jaw", lines=layout, decals=(("mark", 2.0, .46, .2, .05, "gold"),))
    # Overlapping brow with swept horns beside the saddle.
    k.cover(HEAD, [(0, -1.75), (.14, -1.75), (.18, -1.95), (.30, -1.95), (.34, -1.2)], [(0, 1.05), (.20, 1.05), (.34, .35)], 0, .34, "hull_leaf", (1.5, 1.2), .07, .02, base=.05, rimline=.07, name="Brow", busy=1.)
    # Gold bezel and cyan windscreen.
    k.cover(HEAD, 1.10, 1.44, 0, .40, "hull_ochre", (1., 1.), .085, .02, base=.05, rimline=.05, lines=layout, name="Bezel", busy=.3)
    k.sheet(HEAD, 1.42, [(0, 2.98), (.22, 2.92), (.36, 2.45)], 0, .36, .04, .006, "glass", "Glass", bend=5., tint=(.04, .48, .66), decals=(("hud", 2.1, .07, .34, .3), ("hud", 1.85, .20, .3, .24), ("ember", 2.5, .12, .5, .12), ("seat", 1.75, 0, .32, .32)))
    for path, w in (([(1.44, .36), (2.45, .36), (2.92, .22), (2.98, 0)], .15), ([(2.15, 0), (2.10, .18), (1.9, .36)], .10), ([(1.44, .17), (2.12, .17), (2.94, .19)], .10)):
        k.band(HEAD, path, w, .075, .03, "hull_leaf" if w < .15 else "hull_ochre", "Frame")
    at = lambda x, t, h=.016: HEAD.frame(x, t, h)
    for x, y in ((-.95, 1.28),):
        k.grille(at(x, HEAD.t_of(x, y=y), .07), 0, 0, .44, .22, 3)
    # Teardrop eyes.
    f = at(.95, .40)
    k.lathe(f.at(-.42, 0, .02), f.u, [(0, 0), (.1, .06), (.3, .13), (.5, .16), (.62, .15), (.62, 0)], "hull_leaf", "Eye", 22)
    k.dome(type(f)(f.at(.20, 0, .02), f.v, f.u), 0, 0, .115, "lamp_amber")
    k.dome(at(2.7, .44), 0, 0, .05, "lamp_amber")
    for x, t, r in ((-1.6, .30, .08), (.2, .44, .07), (1.9, .46, .09), (-.1, .22, .06)):
        k.stud(at(x, t, .016 if t > .33 else .07), 0, 0, r, "hull_leaf")
    # Saddle block straddling the joint to the stern.
    k.slab(ccw([(-2.75, 0), (-1.45, 0), (-1.45, .42), (-1.6, .55), (-2.6, .55), (-2.75, .42)]), 1.05, 1.78, .09, "hull_leaf", size=(.7, .5), name="Saddle", skip=(0,), lines=layout, busy=1.)
    k.slab(ccw([(-.9, 1.9), (.3, 1.9), (.3, 2.35), (.1, 2.55), (-.7, 2.55), (-.9, 2.35)]), -.55, .25, .08, "hull_leaf", size=(.7, .5), name="Cheek", lines=layout, busy=.8)
    k.lathe((2.85, 0, -.55), (.8, 0, -.5), [(0, 0), (0, .20), (.12, .18), (.15, .10), (.15, 0)], "gun", "Sensor", 20)


def arms(k):
    """Short rose wings ending in hammer pods."""
    k.prefix = "Arm_"
    k.lathe((-1.95, 1.75, 0), (0, 1, 0), [(0, 0), (0, .52), (.12, .58), (.62, .58), (.72, .50), (.72, 0)], "hull_maroon", "Trunnion", 32)
    k.slab(ccw([(-2.25, 2.2), (-1.35, 2.2), (-.72, 2.95), (-.45, 3.6), (-.45, 4.7), (-2.20, 4.7)]), -.32, .34, .09, "hull_magenta", size=(1.1, .9), name="Wing", lines=layout, busy=1.2, decals=(("facet", -1.3, 3.6, .8, .8, "coral"), ("hatch", -1.9, 3.5, .18, .9, .03)))
    f = Frame((0, 0, .356), (1, 0, 0), (0, 0, 1))
    k.vent(f, -1.75, 4.25, .30, .55, 6, z=.04, mat="hull_maroon", across=False)
    for i in range(3):
        k.plate(f.moved(-.95, 3.95 + i * .19), rounded(0, 0, .5, .08, .035, 2), .05, .015, "hull_maroon", "Gill", far=i == 1, decals=())
    k.lathe((-.50, 3.55, -.02), (0, 1, 0), [(0, 0), (0, .24), (.06, .30), (1.0, .30), (1.0, 0)], "hull_magenta", "Spar", 24)
    k.pill(Frame((-.21, 4.05, .0), (0, 1, 0), (1, 0, 0)), 0, 0, .42, .12)
    pod = Limb({0.: (1.28, .56, -.56, 0, 3.4, 3.4, -.02), .12: (1.52, .66, -.66, 0, 3.4, 3.4), .50: (1.56, .66, -.66, 0, 3.4, 3.4), .62: (1.44, .56, -.56, 0, 3.2, 3.2), .85: (1.16, .44, -.44, 0, 3., 3.), 1.: (.72, .24, -.24, 0, 3., 3.)}, [(-.95, 4.55, 0), (-.95, 6.05, 0)], side=(1, 0, 0))
    k.hide(pod, 0, pod.length, "hull_magenta", size=(1.0, .9), lines=layout, busy=1.3, top=dict(decals=(("facet", .4, -.25, .5, .5, "shade"), ("slots", .45, .08, 4, .26, .4))))
    k.band(pod, [(.80, t) for t in [i / 12 - .5 for i in range(13)]], .10, .06, .03, "hull_maroon", "Strap")
    k.plate(pod.frame(.40, .5, .012), rounded(0, 0, .34, .42, .06), .02, .006, "gun", "Port", decals=())
    for s, t, c in ((1.3, .48, "lamp_red"), (.2, .02, "lamp_green"), (1.35, -.2, "lamp_blue")):
        k.dome(pod.frame(s, t, .014), 0, 0, .05, c)


def mandibles(k):
    """Steel shoulder, hydraulic link and a gold blade with a bevelled cutting edge."""
    k.prefix = "Blade_"
    k.lathe((1.50, 1.62, -.18), (0, 0, 1), [(-.28, 0), (-.28, .34), (-.2, .40), (.18, .40), (.26, .32), (.26, 0)], "gun", "Shoulder", 30)
    k.lathe((1.50, 1.62, .08), (0, 0, 1), [(0, 0), (0, .22), (.05, .20), (.06, .10), (.03, 0)], "steel", "Pin", 22)
    k.slab(ccw([(1.45, 1.75), (1.75, 1.42), (2.75, 1.95), (2.78, 2.42), (2.45, 2.62)]), -.30, .10, .05, "frame", size=(.6, .5), name="Link", lines=layout, busy=.8)
    spine = [(1.85, 2.35), (2.25, 2.10), (3.10, 2.62), (5.20, 2.98), (6.05, 2.72), (6.45, 2.82), (7.50, 3.34)]
    back = [(6.95, 3.62), (6.30, 3.80), (4.60, 3.72), (3.35, 3.40), (2.60, 3.00)]
    plan = ccw(spine + back)
    k.slab(plan, -.26, .10, .07, "hull_gold", size=(1.3, .9), name="Blade", lines=layout, busy=.8, decals=(("facet", 4.3, 3.3, 1.0, .42, "ochre"), ("print", 6.2, 3.4, .4, .08), ("slots", 6.15, 3.05, 4, .3, .14)))
    f = Frame((0, 0, .114), (1, 0, 0), (0, 0, 1))
    k.strip(f, back[::-1] + [(7.3, 3.40)], .07, .035, "hull_ochre", "Ridge")
    for x, y in ((4.95, 3.42), (5.75, 3.48)):
        k.pill(f, x, y, .24, .15, "lamp_green")
    k.pill(f, 2.25, 2.55, .22, .09, "lamp_green")
    # Hydraulics along the inner edge.
    k.piston((2.72, 2.16, -.10), (4.75, 2.72, -.10), .085, "gun", "chrome", .45)
    k.lathe((3.05, 2.50, -.32), (0, 0, 1), [(0, 0), (0, .24), (.50, .24), (.56, .18), (.56, 0)], "frame", "Elbow", 26)
    k.lathe((3.05, 2.50, .24), (0, 0, 1), [(0, 0), (0, .12), (.03, .10), (.03, 0)], "steel", "ElbowPin", 18)
    for x, y in ((3.9, 2.56), (4.8, 2.76)):
        k.slab(ccw([(x, y - .12), (x + .26, y - .08), (x + .36, y + .34), (x - .1, y + .30)]), -.20, .15, .03, "frame", size=(.5, .5), name="Clevis", lines=layout, busy=0)


def tail(k):
    k.prefix = "Tail_"
    z = k.stern(-6.15, -1.75, 2.55, 1.28, "hull_magenta", "hull_maroon")
    f = Frame((0, 0, z["side"]), (1, 0, 0), (0, 0, 1))
    for x, y in ((-5.0, 1.72), (-4.1, 1.72), (-2.85, 1.82)):
        k.pill(f, x, y, .15, .24)
    k.vent(f, -2.45, 2.15, .48, .40, 5, z=.04, mat="hull_maroon")
    b = f.moved(0, 0, z["block"] - z["side"])
    for x, y in ((-2.95, .75), (-3.15, .30)):
        k.stud(b, x, y, .10, "frame")
    k.cluster(-7.5, .64, .98)


def build():
    k = KaturiKit(seed=29)
    for section in (head, arms, mandibles, tail):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-6.4, -7.5, 0, .55, .12),), "rust": .3}
SOCKETS = (("Engine_Core", (-7.52, 0, 0), 180), ("Ram_Warhead", (3.20, 0, -.08), 0))
COLLISION = [((-2.2, -2.2, -1.35), (2.2, 2.2, 1.7), .6), ((1.9, -1.4, -.9), (3.1, 1.4, .9), .3), ((-6.2, -2.5, -1.1), (-1.8, 2.5, 1.3), .2), ((-7.5, -1.5, -.7), (-6.1, 1.5, .8), .2), ((-2.5, 2.2, -.6), (.6, 6.05, .65), .2), ((-2.5, -6.05, -.6), (.6, -2.2, .65), .2),
             ((1.8, 2.0, -.3), (7.5, 3.8, .2), .05), ((1.8, -3.8, -.3), (7.5, -2.0, .2), .05)]
SHOTS = {"concept": ((-1.5, -8.5, 21.5), (.0, -.15, 0), 44), "bow": ((12., -6., 5.5), (1.8, -.3, 0), 44), "tail": ((-14, -6, 6.5), (-3., -.2, 0), 44), "deck": ((5.8, -5.5, 5.5), (.6, -.3, .6), 42)}
