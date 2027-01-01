"""Terran Atlas: a broad freighter with a rounded bow deck, a raised command spine and red drive blocks.

Port half in metres, +X forward, +Z up. Drives sit at Y 4.13, the docking port at the bow.
"""

from math import cos, pi, radians, sin, tau

from hardsurface import Body, Frame, Kit, rect, rounded, vec

DRIVE, TOP = (4.13, -.36), 1.25
SPINE = Body({-.75: (3.35, 2.45, -.4, .9, 5.5, 4), 4.4: (3.35, 2.45, -.4, .9, 5.5, 4), 6.2: (3.18, 2.34, -.4, .9, 4.4, 4), 7.8: (2.55, 2.08, -.4, .85, 3.5, 3.4), 8.8: (1.75, 1.78, -.3, .8, 3., 3.), 9.35: (1.10, 1.50, -.2, .7, 2.7, 2.7), 9.7: (.50, 1.22, 0, .6, 2.5, 2.5)})
WORN = ("shade", "light")
UP = Frame((0, 0, TOP), (1, 0, 0), (0, 0, 1))


def bow(k):
    k.prefix = "Bow_"
    corner = [(10.1 + 3.9 * cos(a), 3.3 + 3.9 * sin(a)) for a in (i * pi / 2 / 9 for i in range(10))]
    k.slab([(-.8, 0), (14., 0)] + corner + [(-.8, 7.2)], -1.9, TOP, .30, skip=(0,), size=(2.4, 1.4), under="hull_iron", name="Deck", tints=WORN, decals=(
        ("hatch", 10.9, 2.0, 1.5, 1.2, .2), ("field", 11.8, .9, .6, .4, "slate"), ("field", 10.2, 5.4, .8, .4, "light"), ("field", 11.2, 1.0, .5, .2, "amber"), ("slots", 12.9, 1.8, 5, .4, .2), ("print", 9.9, .8, .6, .1), ("field", 2.6, 4.3, .8, .3, "shade"), ("hatch", 1.0, 5.9, .9, .6, .08)))
    # Raised side cowl at the joint.
    sec = lambda x: [(x, 4.9, TOP + .02), (x, 5.15, TOP + .30), (x, 7.25, TOP + .30), (x, 7.72, TOP - .15), (x, 7.72, -1.3), (x, 7.2, -1.75)]
    k.facets([sec(-.78), sec(2.1)], range(5), middle=vec(0, 6, -.5), core="under", size=(1.7, 1.), tints=WORN, decals={1: (("hatch", .7, 6.0, .8, .6, .08),), 3: (("hatch", .6, -.3, 1.3, .7, .1),)})
    for x, s in ((2.1, 1), (-.78, -1)):
        g = Frame((x, 6.3, 0), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(p) for p in sec(x)] + [g.local((x, 4.9, -1.75))], "hull_iron", (2, 2), busy=.4)
    # Hooded floodlights.
    for x, y in ((3.3, 5.75), (4.55, 5.75), (5.8, 5.72), (7.05, 5.68), (8.5, 4.45)):
        k.pod(UP, x, y - .32, .62, 1.15, .05, .016, "black", .2)
        for i in range(4):
            k.pod(UP.moved(0, 0, .05), x, y - .78 + i * .15, .46, .07, .05, .014, "gun", .02, far=False)
        k.flood(UP.moved(0, 0, .05), x, y + .02, .25)
    for i, a in enumerate((8, 24, 40, 56, 72)):
        o = vec(10.1 + 3.25 * cos(radians(a)), 3.3 + 3.25 * sin(radians(a)), TOP)
        g = Frame(o, (-sin(radians(a)), cos(radians(a)), 0), (0, 0, 1))
        k.pod(g, 0, 0, .50, .28, .09, .03, "hull_cobalt", .05)
        k.pod(g.moved(0, 0, .09), 0, 0, .30, .12, .012, .004, "steel", .02, far=False)
    for x, y in ((13.3, 1.6), (.3, 4.45)):
        k.pod(UP, x, y, .28, .50, .09, .03, "hull_cobalt", .05)
    for x, y, c, w, h in ((10.5, 1.35, "lamp_green", .5, .12), (12.6, .55, "lamp_green", .16, .3), (2.55, 6.6, "lamp_green", .14, .5), (9.1, 3.1, "lamp_amber", .16, .16), (11.6, 4.7, "lamp_blue", .2, .1)):
        k.lamp(UP, x, y, w, h, .03, c)
    # Bow docking collar and side equipment.
    k.lathe((13.55, 0, -.3), (1, 0, 0), [(0, 0), (0, 1.0), (.3, 1.0), (.36, .92), (.45, .92), (.45, .66), (.3, .62), (.3, 0)], "hull_iron", "Dock", 44)
    for i in range(6):
        a = (i + .5) * pi / 6 - pi / 2
        r = vec(0, cos(a), sin(a))
        k.plate(Frame(vec(13.7, 0, -.3) + r * 1.0, (1, 0, 0), r), rect(0, 0, .24, .3), .07, .02, "steel", "Latch", far=False)
    for a in (20, 45, 70):
        n = vec(cos(radians(a)), sin(radians(a)), 0)
        g = Frame(vec(10.1, 3.3, -.5) + n * 3.9, (-n[1], n[0], 0), n)
        k.pod(g, 0, 0, .9, .6, .05, .016, "hull_iron", .08)
        k.lamp(g, .0, .55, .3, .08, .03, "lamp_amber" if a == 45 else "lamp_white")
    for x in (3.8, 6.2, 8.6):
        g = Frame((x, 7.2, -.45), (1, 0, 0), (0, 1, 0))
        k.vent(g, 0, 0, 1.6, .7, 8)
    k.lathe((11.9, 6.15, TOP), vec(.35, .9, .25), [(0, 0), (0, .26), (.18, .28), (.34, .28), (.38, .18), (.78, .18), (.80, .12), (.80, 0)], "steel", "Winch", 20)
    k.box((7.4, 7.15, -1.5), (9.2, 7.55, -1.05), .04, "hull_iron", "Rail", cut=.08)
    k.rod((8.9, 7.4, -1.28), (11.2, 7.4, -1.28), .06, "steel", "Boom", 10)


def spine(k):
    """Command house with two faceted windows, and the vented engine hood behind it."""
    k.prefix = "Spine_"
    k.core(SPINE, -.72, 9.4, .09)
    k.cover(SPINE, -.75, 9.7, 0., .60, size=(2., 1.3), tints=WORN, decals=(
        ("hatch", 1.3, .075, 1.9, 1.0, .25), ("field", 2.9, .17, .5, .4, "slate"), ("field", 3.1, .06, 1.0, .5, "light"), ("slots", 8.4, .07, 5, .5, .3), ("field", 7.2, .33, .3, .5, "amber"), ("print", .2, .20, .5, .1), ("slots", 4.0, .30, 4, .3, .2)))
    # Teal identification stripe.
    k.band(SPINE, [(4.35, t / 10 * .5) for t in range(11)], .55, .03, .05, "hull_slate", "Stripe")
    for x in (.35, 1.65, 2.95):
        g = SPINE.frame(x, SPINE.t_of(x, y=2.62), .01)
        k.pod(g, 0, .05 if g.v[1] > 0 else -.05, .68, .82, .04, .014, "hull_iron", .1)
        k.flood(g.moved(0, 0, .04), 0, 0, .25)
    on = lambda x, y, h: vec(x, y, SPINE.at(x, SPINE.t_of(x, y=y))[2] + h)
    nodes = {"a": on(5.1, .28, .04), "b": on(5.1, 1.55, .04), "c": on(5.45, 2.35, .05), "d": on(6.5, 2.28, .04), "e": on(7.35, 1.45, .04), "f": on(7.55, .28, .04), "m": on(6.05, 1.05, .14), "n": on(6.5, 1.55, .13)}
    k.canopy(nodes, [("a", "b", "n", "m"), ("b", "c", "d", "n"), ("n", "d", "e"), ("m", "n", "e", "f"), ("a", "m", "f")], vec(6.3, 1.2, 1), .085, h=.035)
    for x, t in ((8.15, .30), (8.5, .12)):
        g = SPINE.frame(x, t, .012)
        k.pod(g, 0, 0, .46, .40, .05, .016, "hull_iron", .05)
        k.pod(g.moved(0, 0, .05), 0, 0, .28, .22, .012, .004, "black", .03, far=False)
    for x, t, c in ((8.0, .22, "lamp_red"), (4.85, .36, "lamp_green"), (6.9, .40, "lamp_amber")):
        k.lamp(SPINE.frame(x, t, .012), 0, 0, .2, .1, .012, c)
    f = Frame((-.75, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(f, [f.local(SPINE.at(-.75, i / 16)) for i in range(17)], "hull_iron", (2, 1))
    k.prefix = "Hood_"
    sec = lambda x, s=1.: [(x, 0, 2.62), (x, 2.95, 2.62), (x, 3.72, 2.0), (x, 3.72, .9), (x, 0, .9)]
    k.facets([sec(-10.5), sec(-1.35)], mats={3: "hull_iron"}, size=(2.3, 1.4), tints=WORN, decals={
        0: (("hatch", -3.1, .9, 1.5, .9, .16), ("field", -2.4, 2.2, .3, .3, "slate"), ("field", -4.5, 2.4, .36, .3, "slate"), ("field", -9.0, 1.9, .5, .3, "light"), ("slots", -8.9, .9, 5, .4, .5), ("field", -8.2, 2.5, .3, .3, "slate"), ("screw", -7.9, 1.6), ("screw", -4.7, 1.6)),
        1: (("field", -8.3, 2.3, .4, .4, "amber"), ("field", -4.2, 2.3, .4, .4, "amber"), ("slots", -6.3, 2.3, 4, .3, .3)), 2: (("hatch", -8.4, 1.5, 1.1, .6, .1), ("slots", -2.5, 1.5, 6, .5, .4))})
    d = Frame((0, 0, 2.62), (1, 0, 0), (0, 0, 1))
    for x in (-7.5, -6.25, -5.0):
        k.vent(d, x, .72, .56, 1.3, 9, across=False)
    for x in (-10.5, -1.35):
        s = -1 if x < -5 else 1
        g = Frame((x, 0, 0), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(p) for p in sec(x)], "hull_iron", (1.5, 1.))
    for x in (-9.2, -8.1, -7.0):
        k.facets([[(x + q, 3.60, 2.13), (x + q, 3.78, 1.98), (x + q, 4.15, 1.25)] for q in (0, .24)], (0, 1), middle=vec(x, 0, 0), mat="hull_iron", core=None, h=.03, base=.12, size=(3, 3), busy=0)
        k.vent(Frame((x + .66, 4.1, TOP), (1, 0, 0), (0, 0, 1)), 0, 0, .7, .5, 5)


def joint(k):
    """Dark service trench between the halves, with the blue reactor light on the centre line."""
    k.prefix = "Joint_"
    k.box((-1.4, 0, -1.7), (-.7, 7.0, .85), .0, "under", "Trunk")
    for y, z, r in ((6.1, .98, .08), (5.3, 1.0, .10), (4.5, .98, .08)):
        k.pod(Frame((-1.05, y, .85), (1, 0, 0), (0, 0, 1)), 0, 0, .5, .34, .3, .04, "gun", .05)
    for dx in (-.16, 0, .16):
        k.tube([(-1.05 + dx, 7.1, .2), (-1.05 + dx, 6.95, 1.0), (-1.05 + dx, 3.9, 1.0)], .06, "pipe" if dx else "copper", "Line", 8, .2)
    k.box((-1.3, 0, .8), (-.8, 3.3, 2.18), .04, "dark", "Keel", cut=.0)
    f = Frame((-1.05, 0, 2.18), (1, 0, 0), (0, 0, 1))
    k.plate(f, rect(0, .55, .22, 1.1), .09, .03, "blue_glow", "Reactor")
    for y in (1.35, 1.8, 2.25):
        k.pod(f, 0, y, .34, .30, .12, .03, "steel" if y == 1.8 else "gun", .04)
    k.plate(f, rect(0, 2.75, .2, .5), .06, .02, "blue_glow", "ReactorEnd")


def stern(k):
    k.prefix = "Stern_"
    k.slab([(-10.2, 0), (-1.3, 0), (-1.3, 7.2), (-10.2, 7.2)], -1.95, TOP, .28, skip=(0,), rims={2: "hull_skin", 3: "hull_iron"}, size=(2.3, 1.4), under="hull_iron", name="Deck", tints=WORN, decals=(
        ("hatch", -2.7, 4.6, .9, 1.0, .1), ("field", -6.2, 4.6, .5, .3, "slate"), ("mark", -3.3, 6.2, .3, .08, "red"), ("field", -8.9, 5.0, .5, .2, "amber"), ("print", -5.9, 5.9, .5, .09), ("field", -7.2, 6.0, .7, .4, "shade")))
    k.plate(UP.moved(-4.75, 5.15), rect(0, 0, 1.25, 1.1), .019, .003, "hull_skin", "Flag", unique=True, flag=True)
    # Blue side armour with folded ribs.
    wrap = lambda x, g, y0=6.35, low=-.9: [(x, y0, TOP + g), (x, 6.92, TOP + g), (x, 7.2 + g, TOP - .28), (x, 7.2 + g, low)]
    k.facets([wrap(-8.3, .05), wrap(-1.75, .05)], (0, 1, 2), middle=vec(-5, 5, 0), mat="hull_cobalt", core=None, h=.02, base=.08, size=(2.2, 1.), busy=.7)
    for i in range(4):
        x = -7.7 + i * 1.5
        k.facets([wrap(x, .17, 6.5, -1.15), wrap(x + .7, .17, 6.5, -1.15)], (0, 1, 2), middle=vec(-5, 5, 0), mat="hull_cobalt", core=None, h=.02, base=.15, size=(3, 3), busy=0)
    for x in (-6.6, -5.2, -3.8, -2.4):
        k.pod(UP, x, 5.98, .28, .46, .09, .03, "hull_cobalt", .05)
        k.pod(UP.moved(0, 0, .09), x, 5.98, .12, .28, .012, .004, "steel", .02, far=False)
    # Twin recoil dampers.
    for x in (-8.9, -7.95):
        k.pod(UP, x, 5.25, .5, 1.15, .05, .016, "black", .1)
        k.tube([UP.at(x, 4.75, .12), UP.at(x, 5.4, .12)], .15, "gun", "Spring", 12, .1)
        for i in range(4):
            k.lathe(UP.at(x, 4.78 + i * .14, .12), (0, 1, 0), [(0, 0), (0, .19), (.06, .19), (.06, 0)], "dark", "Coil", 14, far=False)
        k.pod(UP.moved(0, 0, .05), x, 5.62, .36, .5, .22, .05, "steel", .08)
    for x, z, c in ((-9.5, -.2, "lamp_red"), (-9.0, -.5, "lamp_green"), (-1.6, .2, "lamp_blue")):
        k.lamp(Frame((x, 7.2, z), (1, 0, 0), (0, 1, 0)), 0, 0, .22, .1, .03, c)
    g = Frame((-10.2, 0, -.4), (0, 1, 0), (-1, 0, 0))
    k.vent(g, 1.1, .3, 1.5, 1.3, 9)
    k.clutter(g, rect(6.5, 0, .9, 1.8), 8, z=(.06, .2), size=(.15, .5))


def drives(k):
    k.prefix = "Drive_"
    y, z = DRIVE
    o, ax = vec(-14., y, z), (1, 0, 0)
    k.fluted(o, 1.32, .9, petals=22, n=56, bands=())
    k.lathe(o + vec(2.4, 0, 0), ax, [(0, 0), (0, 1.5), (1.8, 1.5), (1.8, 0)], "gun", "Barrel", 48)
    # Red armour staves with open bays between them.
    for i in range(8):
        a = (i + .5) * tau / 8
        r, t = vec(0, cos(a), sin(a)), vec(0, -sin(a), cos(a))
        f = Frame(o + vec(2.25, 0, 0) + r * 1.56, ax, r)
        w = .52
        k.panel(f, [(-1.25, -w), (1.3, -w), (1.3, w), (-1.25, w)], "hull_brick", (1.1, .7), h=.20, c=.05, base=.12, name="Stave", decals=(("hatch", .5, 0, .7, .5, .08),) if i % 2 else (("field", -.5, 0, .5, .4, "shade"),))
        g = f.moved(0, 0, .20)
        k.pod(g, -.55 if i % 2 else .55, 0, .44, .34, .05, .016, "hull_cobalt", .04)
        k.pod(g.moved(0, 0, .05), -.55 if i % 2 else .55, 0, .24, .16, .012, .004, "steel", .02, far=False)
        b = a + tau / 16
        q = vec(0, cos(b), sin(b))
        for dx in (-.8, -.2, .4):
            k.pod(Frame(o + vec(2.6 + dx, 0, 0) + q * 1.48, ax, q), 0, 0, .34, .24, .12, .03, "hull_iron" if dx > -.5 else "gun", .04)
        k.rod(o + vec(1.3, 0, 0) + q * 1.58, o + vec(3.9, 0, 0) + q * 1.58, .06, "pipe", "Line", 8)
    for x in (.95, 3.45):
        k.lathe(o + vec(x, 0, 0), ax, [(0, 1.3), (0, 1.66), (.04, 1.70), (.26, 1.70), (.30, 1.66), (.30, 1.3)], "hull_brick", "Hoop", 48, closed=True)


def build():
    k = Kit(seed=2807, g=1.7, tints=WORN)
    for section in (bow, spine, joint, stern, drives):
        section(k)
    return k.finish()


SOCKETS = (("Dock_Bow", (14.2, 0, -.3), 0.), ("Engine_Main_L", (-14.12, *DRIVE), 180.), ("Engine_Main_R", (-14.12, -DRIVE[0], DRIVE[1]), 180.))
COLLISION = (((-10.2, -7.7, -1.9), (2.2, 7.7, 1.5), .5), ((-1., -7.2, -1.9), (14., 7.2, 1.3), 2.4), ((-10.5, -3.6, .5), (9.2, 3.6, 2.6), .8), ((-13.9, -6., -2.2), (-9.5, 6., 1.5), .8))
LIVERY = {"soot": ((-11.6, -13.6, .6, .6, .25),), "rust": .4}
SHOTS = {"concept": ((2.4, -11., 37.), (0, -.3, 0), 40), "nose": ((20., -9., 11.), (7., 0, 0), 42), "tail": ((-21., 11., 11.), (-8., 2., 0), 42), "deck": ((3., 15., 12.), (1., 3.4, .5), 42)}
