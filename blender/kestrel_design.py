"""Terran Kestrel: a bullet-nosed interceptor between two sponsons and floating shield wings.

Port half in metres, +X forward, +Z up. The spinal gun sits in the nose at Z -.15 and
the two drives hang from a tail crossbar at Y 1.47, which the game sockets depend on.
"""

from math import cos, sin, tau

from hardsurface import Body, Frame, Kit, facet, flat, ngon, rect, rounded, vec

DRIVE_Y, DRIVE_Z = 1.47, .16
COOL = ("shade", "light", "light")

NOSE = Body({-.5: (1.22, 1.14, -1.02, -.02, 2.8, 2.8), .7: (1.58, 1.24, -1.14, -.05, 2.35, 2.4), 2.: (1.74, 1.22, -1.2, -.1, 2.1, 2.2),
             3.6: (1.56, 1.0, -1.1, -.12, 2., 2.1), 5.2: (1.20, .68, -.92, -.14, 2., 2.), 6.2: (.80, .38, -.69, -.15, 2., 2.),
             6.7: (.52, .22, -.52, -.15, 2., 2.), 6.9: (.34, .10, -.40, -.15, 2., 2.)})


def nose(k):
    k.prefix = "Nose_"
    k.core(NOSE, -.45, 6.86, .05)
    # Ribbed waist shows where the egg steps away from the deck.
    for i in range(6):
        x = -.44 + i * .145
        k.loft([[NOSE.at(x + d, j / 14, -s) for j in range(15)] for d, s in ((0, .07), (.02, .035), (.07, .035), (.09, .07))], "gun" if i % 2 else "dark", "Rib", closed=False, density=.7)
    deck = lambda x, y: NOSE.t_of(x, y=y)
    k.cover(NOSE, [(0, -.20), (.10, -.20), (.15, .12), (.24, .44), (1, .44)], 6.0, 0., 1., size=(1.5, 1.05), tints=COOL, decals=(
        ("hatch", .45, .07, .62, .46, .07), ("field", 1.35, .33, .5, .34, "green"), ("slots", 1.0, .30, 4, .26, .1), ("print", 1.95, .16, .10, .36), ("print", 1.6, .22, .24, .06),
        ("slots", 5.3, .22, 4, .2, .06), ("mark", 5.0, .12, .12, .03, "red"), ("hatch", 3.2, .85, 1.1, .6, .09), ("slots", 1.5, .88, 8, .7, .4)))
    k.cover(NOSE, 6.005, 6.9, 0., 1., size=(1.1, 1.3), busy=.3)
    k.lathe((6.80, 0, -.15), (1, 0, 0), [(0, 0), (0, .25), (.10, .245), (.15, .22), (.19, .17), (.20, .125), (.14, .115), (.05, .105), (.05, 0)], "hull_iron", "Muzzle", 36)
    k.lathe((6.83, 0, -.15), (1, 0, 0), [(0, 0), (0, .10), (.03, .08), (.05, 0)], "lamp_blue", "Emitter", 20)
    # Welded coaming follows the cockpit outline on the skin.
    outline = [(2.10, 0), (2.16, deck(2.16, .62)), (2.42, deck(2.42, 1.12)), (3.86, deck(3.86, 1.03)), (4.80, deck(4.8, .56)), (4.92, 0)]
    k.band(NOSE, outline, .22, .030, .05, "hull_skin", "Coaming", decals=())
    k.band(NOSE, [(2.28, 0), (2.33, deck(2.33, .60)), (2.52, deck(2.52, 1.0)), (3.80, deck(3.8, .92)), (4.66, deck(4.66, .50)), (4.76, 0)], .10, .05, .05, "frame", "Gasket")
    nodes = {"R0": (2.30, 0, 1.22), "R1": (2.34, .56, 1.15), "T0": (2.66, 0, 1.53), "T1": (2.66, .46, 1.48), "U0": (3.78, 0, 1.42), "U1": (3.74, .46, 1.36),
             "F0": (4.76, 0, .82), "F1": (4.66, .48, .78), "S0": (2.52, 1.0, .96), "S1": (3.80, .92, .76)}
    k.canopy(nodes, (("T0", "T1", "U1", "U0"), ("U0", "U1", "F1", "F0"), ("T1", "S0", "S1", "U1"), ("U1", "S1", "F1")), vec(3.4, 0, .5), .060,
             solid=(("R0", "R1", "T1", "T0"), ("R1", "S0", "T1")))
    # Small fittings in the skin.
    for x, t, w, h in ((1.95, .345, .30, .10), (5.15, .40, .34, .09), (4.3, .40, .3, .08)):
        k.pod(NOSE.frame(x, t, .012), 0, 0, w, h, .035, .010, "hull_iron", .03)
    for x, t, c in ((1.62, .24, "lamp_red"), (5.55, .33, "lamp_green"), (4.9, .46, "lamp_green"), (1.75, .385, "lamp_amber")):
        k.lamp(NOSE.frame(x, t, .012), 0, 0, .10, .045, .008, c)
    k.vent(NOSE.frame(3.0, .68, .0), 0, 0, .6, .24, 6, z=.02)
    k.lathe(NOSE.at(4.5, 1., -.05), (0, 0, -1), [(0, 0), (0, .24), (.08, .24), (.11, .19), (.16, .16), (.21, .08), (.22, 0)], "gun", "Ventral", 24)


def block(k):
    """Main deck housing behind the nose."""
    k.prefix = "Deck_"
    sec = lambda x: [(x, 0, 1.24), (x, .90, 1.24), (x, 1.24, .94), (x, 1.24, -.9), (x, .84, -1.2), (x, 0, -1.2)]
    k.facets([sec(-3.2), sec(-.46)], mats={4: "hull_iron"}, size=(1.35, .95), tints=COOL, decals={0: (
        ("hatch", -2.55, .46, .62, .56, .07), ("slots", -1.72, .66, 5, .34, .16), ("field", -1.6, .22, .7, .40, "light"), ("mark", -2.95, .78, .12, .12, "slate"), ("mark", -.80, .74, .14, .14, "slate"),
        ("hatch", -.92, .32, .5, .34, .05), ("print", -1.35, .8, .3, .05), ("mark", -2.1, .74, .06, .03, "red"))})
    f, _ = flat(-3.2, -.46, 0, .9, 1.24)
    at = lambda x, y: f.local((x, y, 1.24))
    k.pod(f, *at(-2.42, .76), .32, .15, .07, .02, "hull_iron", .04)
    k.pod(f.moved(*at(-2.42, .76), .07), 0, 0, .16, .07, .02, .006, "steel", .015)
    k.lamp(f, *at(-.66, .5), .07, .07, .012, "lamp_blue")
    # Hose stack between the housing and the tapered stern.
    for i in range(4):
        x = -3.27 - i * .07
        k.loft([[(x + d, y * s, z * s) for _, y, z in sec(0)] for d, s in ((0, .93), (-.012, .96), (-.042, .96), (-.054, .93))], ("pipe", "dark", "copper", "dark")[i], "Hoop", closed=False, density=.7)
    tail = lambda x, w, t: [(x, 0, t), (x, w - .34, t), (x, w, t - .34), (x, w, -t + .34), (x, w - .34, -t), (x, 0, -t)]
    k.facets([tail(-4.5, 1.02, .62), tail(-3.42, 2.56, .80)], mats={4: "hull_iron"}, size=(1.1, .8), decals={0: (("field", -3.85, 1.15, .28, .10, "amber"), ("hatch", -3.8, .9, .35, .3, .04))})
    f = Frame((-4.5, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(f, [f.local(p) for p in tail(-4.5, 1.02, .62)], "hull_iron")
    f = Frame((-3.42, 0, 0), (0, 1, 0), (1, 0, 0))
    k.panel(f, [f.local(p) for p in tail(-3.42, 2.56, .80)], "gun", (3, 3), busy=0)
    k.slab([(-4.72, 0), (-3.52, 0), (-3.52, .50), (-4.60, .50), (-4.72, .40)], .40, .92, .06, skip=(0,), size=(.9, .6), decals=(("hatch", -4.1, .24, .55, .34, .05),))
    k.lamp(Frame((-3.85, 2.01, .16), (.7, 1., 0), (-1., .7, 0)), 0, 0, .10, .06, .012, "lamp_amber")


def sponson(k):
    """Long side hulls carrying vents, hinge clamps and the service flag."""
    k.prefix = "Sponson_"
    x0, x1 = -3.15, 4.35
    sec = lambda x, g=0.: [(x, 1.2, .78 + g), (x, 2.38 + g, .78 + g), (x, 2.70 + g, .48 + g), (x, 2.70 + g, -.56 - g), (x, 2.38 + g, -.86 - g), (x, 1.2, -.86 - g)]
    mid = vec(.6, 1.9, 0)
    k.facets([sec(x0), sec(x1)], (0, 1, 2, 3, 4), middle=mid, mats={4: "hull_iron"}, size=(1.35, .8), tints=COOL, decals={0: (
        ("hatch", 2.95, 1.75, .3, .5, .04), ("slots", 1.2, 1.55, 4, .2, .1), ("mark", 1.45, 2.1, .2, .03, "dark"), ("print", -1.9, 2.15, .3, .06), ("mark", -2.15, 1.5, .22, .05, "red"), ("slots", 3.15, 2.2, 3, .14, .08)),
        2: (("hatch", -2.3, 0, 1.1, .6, .07), ("slots", 2.2, -.1, 7, .6, .3), ("hatch", 3.4, 0, .9, .6, .07), ("print", 1.3, .2, .4, .08))})
    f, _ = flat(x0, x1, 1.2, 2.38, .78)
    at = lambda x, y: f.local((x, y, .78))
    k.plate(f.moved(*at(-1.05, 1.80)), rect(0, 0, .86, .80), .019, .003, "hull_skin", "Flag", unique=True, flag=True)
    k.vent(f, *at(1.95, 1.84), 1.04, .26, 10, z=.018)
    # Sensor box, rocker switches and lights.
    k.pod(f, *at(3.62, 1.9), .50, .40, .12, .03, "hull_iron", .07)
    k.pod(f.moved(*at(3.68, 1.9), .12), 0, 0, .26, .22, .05, .016, "steel", .04)
    k.plate(f.moved(*at(3.50, 1.9), .12), rect(0, 0, .05, .24), .012, .003, "black", "Slit", far=False)
    for x, y, w, h in ((-2.82, 1.62, .17, .40), (-1.72, 2.12, .15, .36), (-1.72, 1.40, .17, .34)):
        g = f.moved(*at(x, y))
        k.pod(g, 0, 0, w, h, .055, .014, "hull_iron", .05)
        for s in (-.09, .09):
            k.pod(g.moved(0, s, .055), 0, 0, w * .55, .09, .022, .008, "steel", .02, far=False)
    for x, y, c in ((-2.42, 1.62, "lamp_green"), (2.78, 1.78, "lamp_green"), (3.5, 2.28, "lamp_amber")):
        k.lamp(f, *at(x, y), *((.085, .17) if c == "lamp_green" else (.14, .06)), .02, c)
    # Hinge saddle over the shoulder.
    sad = lambda x, g: [(x, 1.66, .78 + g), (x, 2.38 + g * .4, .78 + g), (x, 2.70 + g, .48 + g * .4), (x, 2.70 + g, -.34)]
    k.facets([sad(-.12, .06), sad(.86, .06)], (0, 1, 2), middle=mid, mat="hull_iron", core=None, h=.02, base=.12, size=(2, 2), busy=.4, decals={0: (("screw", .02, 1.9, .03), ("screw", .72, 1.9, .03), ("screw", .02, 2.25, .03), ("screw", .72, 2.25, .03))})
    k.facets([sad(.06, .11), sad(.68, .11)], (1, 2), middle=mid, mat="hull_iron", core=None, h=.02, base=.14, size=(2, 2), busy=.5)
    for a, b in ((-2.52, -2.20),):
        row = lambda x: [(x, 2.16, .795), (x, 2.387, .795), (x, 2.715, .487), (x, 2.715, .05)]
        k.facets([row(a), row(b)], (0, 1, 2), middle=mid, mat="hull_slate", core=None, h=.018, size=(3, 3), busy=.3)
    # Bow and stern faces.
    for x, s in ((x1, 1), (x0, -1)):
        g = Frame((x, 1.95, 0), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(p) for p in sec(x)], "hull_iron", (.7, .7))
        if s > 0:
            for u, v in ((-.3, .28), (.3, .28), (0, -.34)):
                k.lathe(g.at(u, v, 0), (1, 0, 0), [(0, 0), (0, .16), (.07, .16), (.09, .12), (.16, .12), (.18, .145), (.24, .145), (.24, .10), (.14, .09), (.14, 0)], "steel", "Buffer", 20)
            k.clutter(g, rect(0, 0, 1.2, 1.2), 9, z=(.03, .09), size=(.07, .25))
        else:
            k.vent(g, .05, -.1, .8, .5, 7, z=.03)


def wing(k):
    """Cream shield wing with a rust rim, carried on twin slide rails."""
    k.prefix = "Wing_"
    curve = [(3.98, 3.02), (3.62, 3.50), (3.06, 4.00), (2.30, 4.46), (1.40, 4.84)]
    plan = [(-1.98, 3.02)] + curve + [(-.52, 4.96), (-1.30, 4.66), (-1.98, 4.42)]
    top = k.slab(plan, -.32, .34, .07, "hull_sand", rims={0: "hull_iron", **{i: "hull_brick" for i in (1, 2, 3, 4)}}, size=(1.2, .8), tints=("light", "amber"), decals=(
        ("field", -1.3, 3.6, .25, .6, "amber"), ("slots", .55, 3.5, 2, .2, .08), ("mark", 2.2, 3.6, .1, .05, "red"), ("print", -.2, 3.3, .3, .05)))
    # Rim armour follows the curved leading edge in segments.
    rim = [(3.90, 3.06), (3.56, 3.47), (3.02, 3.95), (2.27, 4.39), (1.38, 4.77)]
    inner = [(3.20, 3.06), (3.02, 3.25), (2.68, 3.58), (2.05, 3.98), (1.38, 4.28)]
    for z, up in ((.34, 1), (-.32, -1)):
        f = Frame((2.4, 3.8, z), (1, 0, 0), (0, 0, up))
        at = lambda p: f.local((*p, z))
        for i in range(4):
            k.panel(f, [at(p) for p in (rim[i], rim[i + 1], inner[i + 1], inner[i])], "hull_brick", (2, 2), h=.030, c=.008, busy=.6, tints=("shade",))
    k.slab([(-.50, 4.52), (1.36, 4.52), (1.36, 5.26), (1.22, 5.34), (-.36, 5.34), (-.50, 5.26)], -.38, .41, .07, "hull_brick", size=(1., .7), tints=("shade",), decals=(("hatch", .4, 4.95, 1.2, .42, .05),))
    f = Frame((.45, 5.34, .02), (1, 0, 0), (0, 1, 0))
    k.vent(f, 0, 0, .46, .46, 5, z=.02)
    k.vent(Frame((.45, 5.02, .41), (1, 0, 0), (0, 0, 1)), 0, 0, .40, .34, 5, z=.02)
    t = lambda x, y: top.local((x, y, .34))
    k.pod(top, *t(-.75, 4.18), .42, .24, .10, .03, "hull_brick", .06)
    k.pod(top, *t(.92, 4.15), .09, .28, .05, .02, "steel", .03)
    k.lamp(top, *t(1.95, 4.32), .11, .10, .03, "lamp_amber")
    # Edge clamps grip the inner lip, above the slide rails.
    for x in (.02, .86):
        k.box((x - .13, 2.93, -.05), (x + .13, 3.42, .43), .03, "hull_iron", "Clip", cut=.05)
        g = Frame((x, 3.2, .43), (1, 0, 0), (0, 0, 1))
        k.pod(g, 0, 0, .15, .30, .03, .01, "steel", .04)
        k.pod(g.moved(0, .0, .03), 0, 0, .06, .18, .01, .003, "black", .02, far=False)
    f = Frame((.8, 3.02, 0), (1, 0, 0), (0, -1, 0))
    k.clutter(f.moved(0, 0, .014), rect(0, 0, 4.6, .36), 18, z=(.03, .09), size=(.10, .4))
    for a in (-.62, 1.55):
        k.box((a - .30, 2.62, -.22), (a + .30, 3.10, .16), .03, "dark", "Rail", cut=.04)
        for dx in (-.21, -.07, .07, .21):
            k.box((a + dx - .035, 2.66, .15), (a + dx + .035, 3.06, .23), .01, "gun" if dx < 0 else "steel", "Rib")
        k.rod((a, 2.66, -.28), (a, 3.06, -.28), .05, "chrome", "Ram", 12)


def tail(k):
    """Neck beam, crossbar and the two slung drives."""
    k.prefix = "Tail_"
    k.slab([(-6.05, 0), (-4.45, 0), (-4.45, .30), (-5.0, .36), (-6.05, .36)], .30, .66, .05, "hull_iron", skip=(0,), size=(.7, .5), decals=(("hatch", -5.75, .18, .36, .24, .03), ("hatch", -4.9, .16, .44, .2, .03)))
    k.box((-5.1, 0, -.30), (-4.4, .34, .36), .0, "under", "Neck")
    k.piston((-4.45, .62, -.12), (-5.0, .62, -.02), .08)
    plan = [(-6.42, 0), (-4.96, 0), (-4.96, .58), (-4.74, .92), (-4.74, 1.92), (-5.24, 2.56), (-6.20, 2.56), (-6.42, 2.34)]
    k.slab(plan, -.20, .40, .06, "hull_iron", skip=(0,), size=(.9, .7), tints=("dark", "shade"), decals=(("print", -5.5, 2.2, .3, .05), ("mark", -5.0, 1.0, .05, .05, "amber"), ("mark", -5.1, 2.1, .1, .04, "red")))
    f = Frame((-5.6, 1.2, .40), (1, 0, 0), (0, 0, 1))
    k.vent(f, *f.local((-6.12, .66, .4)), .24, .46, 6, z=.02, across=False)
    k.clutter(Frame((-5.55, 1.2, -.20), (1, 0, 0), (0, 0, -1)), rect(0, 0, 1.0, 1.8), 14, z=(.03, .10))
    ax, o = (1, 0, 0), vec(-7., DRIVE_Y, DRIVE_Z)
    k.drive(o, .38, .62, 0, ribs=0, n=40)
    for i in range(20):
        a = i * tau / 20
        r = vec(0, cos(a), sin(a))
        k.plate(Frame(o + vec(.30, 0, 0) + r * .362, ax, r), [(-.27, -.046), (.24, -.050), (.24, .050), (-.27, .046)], .030, .007, "barrel", "Petal", base=.03)
    k.lathe(o + vec(.58, 0, 0), ax, [(0, 0), (0, .36), (.02, .41), (.10, .41), (.12, .385), (.40, .385), (.42, .41), (.47, .41), (.49, .385), (.60, .385), (.62, .41), (.70, .41), (.72, .33), (.80, .33), (.80, 0)], "hull_iron", "Casing", 40)
    for x in (.69, .78, 1.04):
        k.lathe(o + vec(x, 0, 0), ax, [(0, .37), (0, .398), (.025, .398), (.025, .37)], "copper", "Band", 36, closed=True)
    # Faceted accumulator on the front of each drive.
    row = lambda x, r: [o + vec(x, r * cos(a), r * sin(a)) for a in (j * tau / 8 + tau / 16 for j in range(8))]
    k.facets([row(1.36, .30), row(1.42, .34), row(1.84, .34), row(2.14, .20)], closed=True, mat="hull_iron", size=(2, 2), busy=.5, middle=o + vec(1.7, 0, 0), core="dark")
    f = Frame(o + vec(2.14, 0, 0), (0, 1, 0), ax)
    k.plate(f, [f.local(p) for p in row(2.14, .20)], .02, .006, "gun", "Cap")
    k.plate(f.moved(0, 0, .02), ngon(0, 0, .10, 14), .02, .006, "black", "Port", far=False)
    for a in (.8, 2.4):
        r = vec(0, cos(a), sin(a))
        k.pod(Frame(o + vec(1.63, 0, 0) + r * .33, ax, r), 0, 0, .32, .10, .03, .008, "dark", .03)
    k.lamp(Frame((-4.95, 2.24, .1), (-.5, .64, 0), (.64, .5, 0)), 0, 0, .10, .06, .02, "lamp_red")


def markings(k):
    k.prefix = "Mark_"
    k.plate(Frame((-1.2, 2.70, .06), (1, 0, 0), (0, 1, 0)), rect(0, 0, .9, .22), .0165, .002, "hull_skin", "Fleet", unique=True, decals=(("text", 0, 0, .13, "KF-14"),))


def build():
    k = Kit(seed=1414)
    for section in (nose, block, sponson, wing, tail, markings):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Main", (-7.08, DRIVE_Y, DRIVE_Z), 180.), ("Engine_Main_R", (-7.08, -DRIVE_Y, DRIVE_Z), 180.), ("Weapon_Spinal", (7.12, 0, -.15), 0.))
COLLISION = (((-4.5, -2.75, -1.2), (6.9, 2.75, 1.5), .6), ((-7., -2.5, -.35), (-4.4, 2.5, .65), .15),
             ((-2., 2.7, -.6), (3.8, 5.4, .6), .3), ((-2., -5.4, -.6), (3.8, -2.7, .6), .3))
LIVERY = {"soot": ((-5.9, -6.8, .9, .6, .25),), "rust": .35}
SHOTS = {"concept": ((1.8, -7.2, 19.4), (0, -.1, 0), 40), "nose": ((9.5, -4.6, 5.4), (3.2, 0, .4), 42), "tail": ((-10.5, 5.4, 5.2), (-5., 1.0, .1), 42), "wing": ((3.5, 9.2, 5.4), (.3, 2.6, .1), 38)}
