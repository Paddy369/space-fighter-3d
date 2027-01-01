"""Terran Hornet: a broad rounded assault fighter with a wraparound bridge and banded flank armour.

Port half in metres, +X forward, +Z up. Drives sit at Y 1.40 and the chin gun at Z -.25.
"""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, Kit, facet, flat, rect, rounded, vec

BOW = Body({-.85: (3.0, 1.10, -1.12, -.05, 4.2, 3.6), 1.2: (3.04, 1.10, -1.14, -.06, 4., 3.4), 3.: (2.84, 1.0, -1.05, -.1, 3.4, 3.),
            4.4: (2.36, .80, -.90, -.14, 2.9, 2.7), 5.3: (1.74, .54, -.74, -.18, 2.6, 2.5), 5.8: (1.14, .28, -.58, -.2, 2.4, 2.4)})
FLANK = Body({-4.95: (1.15, .66, -.70, 0, 3., 2.7), -3.6: (1.78, .88, -.88, 0, 3.2, 2.9), -.6: (2.04, .96, -.96, 0, 3.3, 3.),
              1.9: (1.82, .88, -.88, 0, 3.1, 2.8), 3.2: (1.20, .68, -.70, 0, 2.7, 2.5), 4.05: (.34, .36, -.4, 0, 2.2, 2.1)}, y=3.28)
TOP = 1.12


def bow(k):
    k.prefix = "Bow_"
    k.core(BOW, -.82, 5.74, .065)
    k.cover(BOW, -.85, 4.55, 0., .60, size=(1.5, 1.05), decals=(
        ("slots", .55, .335, 4, .24, .1), ("slots", -.25, .345, 4, .24, .1), ("hatch", .25, .275, .42, .38, .05), ("slots", 1.45, .30, 4, .28, .12), ("print", 2.6, .34, .3, .06),
        ("mark", -.5, .30, .05, .05, "dark"), ("field", 2.2, .42, .5, .4, "shade"), ("hatch", 1.6, .46, 1.1, .5, .07), ("mark", 3.7, .29, .05, .2, "red")))
    k.cover(BOW, -.85, 4.55, .60, 1., mat="hull_iron", name="Belly", size=(1.6, 1.2), decals=(("slots", .6, .88, 9, 1.0, .6), ("hatch", 2.4, .88, 1.1, .8, .1)))
    k.cover(BOW, 4.555, 5.8, 0., 1., name="Prow", size=(1.2, 1.3))
    # Raised bow shoe: a stepped saddle that hooks back over the prow.
    k.sheet(BOW, [(.0, 5.10), (.085, 5.10), (.105, 4.98), (.115, 4.42), (.13, 4.34), (.24, 4.34), (.262, 4.46), (.27, 4.9), (.29, 5.05), (.36, 5.05)], 5.79, 0., .36, .06, .016, "hull_skin", "Shoe", base=.02, rimline=.06,
            seams=(((4.34, .185), (5.05, .185), (5.15, .17), (5.79, .17)), ((5.42, 0), (5.42, .36)), ((5.10, .085), (5.42, .085))), decals=(("hatch", 5.25, .045, .16, .30, .03), ("mark", 4.75, .20, .05, .14, "dark"), ("slots", 5.62, .08, 3, .1, .2)))
    k.sheet(BOW, 5.16, 5.79, .64, 1., .05, .014, "hull_iron", "ShoeLow", base=.02, rimline=.05)
    f = Frame((5.80, 0, -.16), (0, 1, 0), (1, 0, 0))
    face = [f.local(BOW.at(5.80, i / 14)) for i in range(15)]
    k.panel(f, face, "gun", (2, 2), busy=.3)
    k.lathe((5.62, 0, -.25), (1, 0, 0), [(0, 0), (0, .25), (.22, .26), (.26, .23), (.30, .23), (.32, .25), (.37, .24), (.38, .19), (.38, .13), (.28, .11), (.28, 0)], "hull_iron", "Muzzle", 32)
    k.lathe((5.88, 0, -.25), (1, 0, 0), [(0, 0), (0, .105), (.04, .08), (.05, 0)], "lamp_blue", "Emitter", 20)
    k.vent(f, .58, -.06, .32, .18, 5, z=.02)
    for x, t, c in ((3.35, .385, "lamp_green"), (4.05, .395, "lamp_green"), (-.3, .40, "lamp_amber")):
        k.lamp(BOW.frame(x, t, .012), 0, 0, .14, .05, .01, c)
    for x, t, w, h in ((3.35, .265, .36, .12), (-.35, .225, .13, .44), (2.0, .40, .3, .1)):
        g = BOW.frame(x, t, .012)
        k.pod(g, 0, 0, w, h, .05, .016, "hull_iron", .05)
        k.pod(g.moved(0, 0, .05), 0, 0, w * .6, h * .55, .012, .004, "black", .02, far=False)
    k.pod(BOW.frame(.62, .345, .012), 0, 0, .12, .24, .06, .016, "gun", .03)
    k.lathe(BOW.at(4.1, 1., -.05), (0, 0, -1), [(0, 0), (0, .30), (.09, .30), (.13, .24), (.19, .2), (.26, .1), (.27, 0)], "gun", "Ventral", 28)


def bridge(k):
    """Two rows of glass sweep round the raised command house under a blue-lit rim."""
    k.prefix = "Bridge_"
    cx, n = 1.30, 3
    path = [(cx + cos(i / n * pi / 2), sin(i / n * pi / 2)) for i in range(n + 1)]

    def ring(R, lift, back):
        pts = [(cx + R * (x - cx), R * y) for x, y in path] + [(back, R)]
        return [vec(x, y, BOW.at(x, BOW.t_of(x, y=y))[2] + lift) for x, y in pts]
    rows = (ring(2.16, .03, .52), ring(1.66, .17, .78), ring(1.24, .33, .9))
    nodes = {f"{r}{i}": p for r, row in enumerate(rows) for i, p in enumerate(row)}
    for r in range(3):
        nodes[f"{r}0"] = vec(nodes[f"{r}0"][0], 0, nodes[f"{r}0"][2])
    panes = [(f"0{i}", f"0{i + 1}", f"1{i + 1}", f"1{i}") for i in range(n + 1)] + [(f"1{i}", f"1{i + 1}", f"2{i + 1}", f"2{i}") for i in range(n)]
    k.canopy(nodes, panes, vec(cx, 0, .2), .055, h=.025, tint=(.02, .11, .24), solid=((f"1{n}", f"1{n + 1}", f"2{n + 1}", f"2{n}"),))
    lift = lambda row, h, grow=1.: [(cx + (p[0] - cx) * grow, (p[1] if i else -.03) * grow, p[2] + h) for i, p in enumerate(row)]
    k.tube(lift(rows[0], .0, 1.025), .055, "hull_slate", "Rim", 10, .08, 2, density=1.)
    k.tube(lift(rows[0], .035, 1.0), .016, "lamp_blue", "RimLight", 8, .08, 2)
    k.tube(lift(rows[2], -.01, 1.0), .035, "frame", "Header", 8, .08, 1)
    # Blanking wedge at the ends of the glass.
    a, b, c = nodes[f"0{n + 1}"], nodes[f"1{n + 1}"], nodes[f"2{n + 1}"]
    f, poly = facet((a, vec(a[0] - .1, a[1], a[2] - .05), vec(c[0] - .1, c[1], a[2] - .05), c), vec(cx, 1.6, .9))
    k.panel(f, poly, "frame", (2, 2), busy=0)
    # Command house: a capsule with a dark stepped doorway at the back.
    R = 1.24
    front = [(cx + R * cos(i / 7 * pi / 2), R * sin(i / 7 * pi / 2)) for i in range(8)]
    plan = [(-.20, 0)] + front + [(-.72, 1.24), (-.82, 1.12), (-.82, .62), (-.42, .50), (-.20, .50)]
    k.slab(plan, .80, 1.50, .13, skip=(0, len(plan) - 1), size=(1.35, .95), belly=False, tints=("light", "shade"), decals=(
        ("hatch", .95, .36, .62, .56, .06), ("slots", .12, .72, 2, .12, .1), ("hatch", 2.05, .34, .22, .5, .03), ("print", 1.45, .86, .3, .06), ("mark", .2, .25, .05, .10, "red"), ("hatch", -.45, .88, .4, .4, .05)))
    f, _ = flat(-.82, -.2, 0, .6, 1.13)
    k.panel(f, rect(0, 0, .62, .64), "hull_iron", (.6, .5), base=.3)
    k.clutter(Frame((-.2, .25, 1.3), (0, 1, 0), (-1, 0, 0)), rect(0, 0, .42, .22), 4, z=(.02, .06))
    g = Frame((1.9, .78, 1.50), (.8, .6, 0), (0, 0, 1))
    k.pod(g, 0, 0, .22, .13, .05, .018, "hull_iron", .05)
    k.lamp(g.moved(.02, 0, .05), 0, 0, .07, .05, .005, "lamp_red")


def channel(k):
    """Open service trench between bow and engine block."""
    k.prefix = "Channel_"
    k.loft([[(x, 0, .78), (x, 2.5, .78), (x, 2.75, .5), (x, 2.75, -.6), (x, 2.5, -.85), (x, 0, -.85)] for x in (-1.62, -.8)], "under", "Spine", closed=False)
    f, _ = flat(-1.50, -.88, 0, 2.5, .78)
    k.clutter(f, rect(0, 0, .56, 2.4), 34, z=(.04, .24), size=(.06, .26))
    for i, (x, mat) in enumerate(((-1.40, "pipe"), (-1.31, "copper"), (-1.20, "dark"), (-1.06, "pipe"), (-.98, "rubber"))):
        h = 1.02 - .035 * (i % 3)
        w = .05 * (-1) ** i
        k.tube(((x, -.02, h), (x + w, .7, h), (x - w, 1.5, h), (x, 2.3, h - .05), (x, 2.82, .5), (x, 2.82, -.5), (x, 2.3, -.95), (x, -.02, -.97)), .030, mat, "Line", 8, .2)
    for y in (.30, .95, 1.6, 2.2):
        k.box((-1.48, y - .09, .8), (-.90, y + .09, 1.07), .02, "hull_iron", "Bridge", cut=.03)
        k.pod(Frame((-1.19, y, 1.07), (1, 0, 0), (0, 0, 1)), 0, 0, .2, .10, .02, .006, "steel", .02, far=False)
        k.box((-1.48, y - .07, -1.05), (-.90, y + .07, -.8), .02, "gun", "Bridge")


def engine_block(k):
    k.prefix = "Block_"
    sec = lambda x: [(x, 0, TOP), (x, 2.62, TOP), (x, 2.98, .78), (x, 2.98, -.76), (x, 2.62, -TOP), (x, 0, -TOP)]
    a, b = -4.55, -1.52
    k.facets([sec(a), sec(b)], mats={4: "hull_iron"}, size=(1.5, 1.05), decals={0: (
        ("slots", -4.25, 2.3, 4, .3, .22), ("field", -3.2, 2.2, .6, .35, "light"), ("mark", -2.0, .3, .06, .24, "solar"), ("hatch", -1.95, .95, .25, .5, .04), ("print", -2.7, .5, .2, .3), ("hatch", -3.2, .3, .7, .4, .06)),
        4: (("slots", -3., .9, 9, 1.2, .6),)})
    f, _ = flat(a, b, 0, 2.62, TOP)
    at = lambda x, y: f.local((x, y, TOP))
    # Service lantern: louvred housing with a lit window between two prongs.
    y = 1.35
    k.slab([(-3.42, y - .26), (-2.82, y - .26), (-2.82, y + .26), (-3.42, y + .26)], TOP, TOP + .30, .06, size=(.6, .5), belly=False, name="Lantern", decals=(("hatch", -2.98, y, .18, .3, .03),))
    for s in (-1, 1):
        k.box((-2.90, y + s * .20 - .06, TOP), (-2.48, y + s * .20 + .06, TOP + .27), .03, "hull_skin", "Prong", cut=.04)
    k.box((-2.84, y - .15, TOP + .02), (-2.60, y + .15, TOP + .22), .03, "lamp_amber", "LanternLight")
    k.vent(Frame((-3.27, y, TOP + .30), (1, 0, 0), (0, 0, 1)), 0, 0, .22, .32, 5, z=.015)
    # Fairings taper from the deck down to the drives.
    k.loft([[(x, 1.4 - w, .5), (x, 1.4 - w, z - .08), (x, 1.4 - w + .09, z), (x, 1.4 + w - .09, z), (x, 1.4 + w, z - .08), (x, 1.4 + w, .5)] for x, w, z in ((-4.98, .27, .84), (-4.55, .34, 1.17), (-3.98, .36, 1.20))],
           "hull_skin", "Fairing", density=1.)
    k.pod(Frame((-4.28, 1.4, 1.192), (1, 0, .05), (0, 0, 1)), 0, 0, .34, .36, .02, .006, "hull_skin", .05)
    for x, y_, c in ((-1.85, .62, "lamp_amber"), (-2.05, 2.28, "lamp_green")):
        k.lamp(f, *at(x, y_), .17, .07, .012, c)
    g = Frame((a, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(p) for p in sec(a)], "hull_iron", (1., .8))
    k.vent(g, *g.local((a, .32, .35)), .46, .9, 7, z=.03, across=False)
    k.vent(g, *g.local((a, 2.45, .1)), .4, .9, 7, z=.03, across=False)
    k.lamp(g, *g.local((a, 2.05, .9)), .14, .06, .012, "lamp_red")
    # Fluted drives.
    ax, o = (1, 0, 0), vec(-6., 1.40, .09)
    k.drive(o, .50, .82, 0, ribs=0, n=44)
    for i in range(16):
        t = i * tau / 16
        r = vec(0, cos(t), sin(t))
        k.plate(Frame(o + vec(.47, 0, 0) + r * .475, ax, r), [(-.44, -.072), (.40, -.088), (.40, .088), (-.44, .072)], .045, .012, "plum", "Petal", base=.05)
    k.lathe(o + vec(.84, 0, 0), ax, [(0, 0), (0, .47), (.03, .52), (.11, .52), (.13, .44), (.20, .44), (.22, .49), (.30, .49), (.32, .42), (.40, .42), (.42, .47), (.7, .47), (.7, 0)], "gun", "Collar", 40)
    k.lathe(o + vec(1.00, 0, 0), ax, [(0, .42), (0, .455), (.03, .455), (.03, .42)], "copper", "Band", 36, closed=True)


def flank(k):
    """Rust shield pods crossed by two cream bands and dark expansion joints."""
    k.prefix = "Flank_"
    k.core(FLANK, -4.93, 4.0, .05, half=True)
    for a, b, mat in ((-4.94, -2.98, "hull_brick"), (1.10, 4.02, "hull_brick")):
        k.cover(FLANK, a, b, .0, .5, mat, (1.5, .95), h=.05, c=.014, base=.04, tints=("shade", "light"), rimline=.06)
        k.cover(FLANK, a, b, .5, 1., mat, (1.5, 1.1), h=.05, c=.014, base=.04, name="Lower", tints=("shade", "light"), rimline=.06)
    for a, b in ((-2.60, -1.10), (-.72, .74)):
        k.cover(FLANK, a, b, .0, 1., "hull_brick", (4, 1.3), h=.095, c=.025, base=.05, name="Band", busy=.4, tints=("shade",))
        m = (a + b) / 2
        k.cover(FLANK, a + .17, b - .17, .075, .46, "hull_sand", (1.4, 1.4), h=.112, c=.008, base=.02, name="Cream", tints=("light", "shade"), rimline=.05)
        k.cover(FLANK, a + .17, b - .17, .54, .93, "hull_sand", (1.4, 1.2), h=.112, c=.008, base=.02, name="CreamLow", tints=("light", "shade"), rimline=.05)
        k.vent(FLANK.frame(m, .045, .09), 0, 0, .52, .22, 6, z=.01)
        g = FLANK.frame(m, .405, .106)
        k.pod(g, 0, 0, .60, .40, .02, .006, "hull_brick", .09)
        for j in range(4):
            k.pod(g.moved(0, -.13 + j * .085, .02), 0, 0, .46 - j * .05, .04, .02, .007, "dark", .01, far=False)
    # Mechanical joints between the armour blocks.
    for a, b in ((-2.98, -2.60), (-1.10, -.72), (.74, 1.10)):
        for t in (.06, .15, .24, .33, .42, .51, .60, .70, .80, .90):
            f = FLANK.frame((a + b) / 2, t, -.045)
            w = k.rng.choice((.24, .28, .30))
            k.pod(f, 0, 0, w, .26, k.rng.uniform(.04, .09), .014, k.rng.choice(("hull_iron", "gun", "dark", "hull_iron")), .04)
            k.pod(f, 0, 0, w * .5, .12, .10, .01, k.rng.choice(("steel", "black", "dark")), .02, far=False)
        for dx in (-.14, .14):
            k.line(FLANK, [((a + b) / 2 + dx, t) for t in (.02, .2, .4, .6, .8, .98)], .022, .0, "copper" if dx > 0 else "pipe", "Hose", 6, .3)
    for x, s in ((-3.85, -1), (2.02, 1)):
        f = FLANK.frame(x, .20, .05)
        k.vent(f, 0, 0, .84, .26, 8, z=.016)
        k.lamp(f, -s * .36 if s > 0 else .36, 0, .09, .12, .03, "lamp_amber")
        k.cover(FLANK, x - .62, x + .62, .245, .40, "hull_sand", (3, 3), h=.060, c=.006, base=.02, name="Field", tints=("light",), busy=.4) if x > 0 else None
    for x, t, c in ((-4.75, .12, "lamp_red"), (3.1, .10, "lamp_amber"), (-4.0, .40, "lamp_amber")):
        k.lamp(FLANK.frame(x, t, .05), 0, 0, .10, .07, .01, c)
    k.pod(FLANK.frame(-3.3, .42, .05), 0, 0, .18, .28, .05, .016, "hull_brick", .04)
    for x, s in ((-4.93, -1), (4.01, 1)):
        g = Frame((x, 3.28 + .3, 0), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(FLANK.at(x, i / 12)) for i in range(13)], "gun", (.8, .6))
        if s < 0:
            k.vent(g, .1, 0, .6, .6, 6, z=.03, across=False)
    for a in (-3.8, -1.9, .1, 1.7):
        k.box((a - .3, 2.8, -.45), (a + .3, 3.36, .5), .04, "gun", "Pylon", cut=.06)


def markings(k):
    k.prefix = "Mark_"
    k.plate(Frame((-3.0, 2.98, .05), (1, 0, 0), (0, 1, 0)), rect(0, 0, .9, .24), .0165, .002, "hull_skin", "Fleet", unique=True, decals=(("text", 0, 0, .14, "HN-12"),))


def build():
    k = Kit(seed=1212)
    for section in (bow, bridge, channel, engine_block, flank, markings):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Main_L", (-6.08, 1.40, .09), 180.), ("Engine_Main_R", (-6.08, -1.40, .09), 180.), ("Weapon_Spinal", (6.1, 0, -.25), 0.))
COLLISION = (((-5.8, -3.1, -1.2), (5.9, 3.1, 1.5), .9), ((-4.9, 3.1, -1.), (3.9, 5.3, 1.), .6), ((-4.9, -5.3, -1.), (3.9, -3.1, 1.), .6))
LIVERY = {"soot": ((-4.9, -5.9, .8, .6, .25),), "rust": .4}
SHOTS = {"concept": ((1.6, -6.4, 19.0), (-.1, -.1, 0), 40), "nose": ((8.6, -4.6, 6.4), (2.2, 0, .5), 42), "tail": ((-9.4, 5.4, 5.6), (-3.8, 1.2, .1), 42), "flank": ((3.0, 9.0, 5.4), (-.6, 3.2, .1), 38)}
