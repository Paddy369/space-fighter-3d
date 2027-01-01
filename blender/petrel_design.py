"""Terran Petrel: a cabin shuttle on a cream cargo collar, towed ahead of a drive crossbar.

Port half in metres, +X forward, +Z up. Three drives at Y 0 and 2.2, docking ring on the bow.
"""

from math import cos, sin, tau

from hardsurface import Frame, Kit, facet, flat, ngon, rect, rounded, vec

WARM = ("light", "shade")


def cabin(k):
    k.prefix = "Cabin_"
    sec = lambda x: [(x, 0, 1.06), (x, 1.02, 1.06), (x, 1.66, .46), (x, 1.66, -.5), (x, 1.2, -.98), (x, 0, -.98)]
    a, b = -.72, 3.95
    k.facets([sec(a), sec(b)], mat="hull_white", mats={2: "hull_skin", 3: "hull_skin", 4: "hull_iron"}, size=(1.5, .9), tints=WARM, decals={
        0: (("hatch", .12, .55, .42, .46, .05), ("field", 2.35, .30, .7, .42, "navy"), ("field", 2.75, .70, .34, .36, "red"), ("field", 3.2, .25, .42, .4, "solar"), ("slots", 3.15, .55, 3, .2, .1), ("slots", 3.15, .25, 3, .2, .1),
            ("mark", -.42, .2, .18, .18, "light"), ("hatch", -.42, .8, .28, .22, .03), ("print", 1.6, .85, .3, .05)),
        1: tuple(("hatch", x, .76, .22, .34, .03) for x in (.18, .93, 1.68, 2.43, 3.18))})
    f, _ = flat(a, b, 0, 1.02, 1.06)
    at = lambda x, y: f.local((x, y, 1.06))
    # Paired roof louvres sit astride the centre line.
    for x in (1.02, 1.72):
        k.vent(f, *at(x, .0), .26, .78, 9, z=.02, across=False, mat="hull_iron")
    for y in (.38, .84):
        k.pod(f, *at(-.42, y), .18, .17, .03, .010, "hull_slate" if y > .5 else "hull_iron", .04)
    k.lamp(f, *at(-.56, .94), .08, .07, .012, "lamp_green")
    for x in (.6, 1.35, 2.1, 2.85):
        k.pod(f, *at(x, .98), .10, .10, .03, .010, "steel", .02)
    # Floodlights along both shoulders.
    g, _ = facet((sec(a)[1], sec(b)[1], sec(b)[2], sec(a)[2]), vec(1.5, 0, 0))
    for x in (.55, 1.3, 2.05, 2.8):
        u, v = g.local((x, 1.34, .76))
        k.plate(g.moved(u, v), ngon(0, 0, .225, 8, tau / 16), .022, .006, "hull_iron", "FloodSeat")
        k.lathe(g.at(u, v, .01), g.n, [(0, 0), (0, .185), (.04, .185), (.065, .165), (.065, .135), (.04, .13), (.04, 0)], "copper", "Flood", 28)
        k.lathe(g.at(u, v, .035), g.n, [(0, 0), (0, .13), (.03, .11), (.05, .06), (.055, 0)], "lamp_white", "FloodLens", 20)
    h = Frame((a, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(h, [h.local(p) for p in sec(a)], "hull_iron", (.8, .7))
    k.vent(h, *h.local((a, 1.15, -.1)), .46, .6, 6, z=.03, across=False)
    k.clutter(h.moved(0, 0, .01), rect(h.local((a, .55, 0))[0], 0, .8, 1.4), 12, z=(.03, .12))


def canopy(k):
    k.prefix = "Canopy_"
    nodes = {"T0": (4.14, 0, 1.06), "T1": (4.14, .84, 1.02), "U0": (4.86, 0, .86), "U1": (4.82, .56, .82), "F0": (5.58, 0, .14), "F1": (5.50, .48, .12),
             "S0": (4.02, 1.46, .44), "S1": (4.98, 1.00, .34)}
    inside = vec(4.2, 0, .1)
    k.loft([[(3.9, 0, 1.0), (3.9, .88, .98), (3.9, 1.55, .38), (3.9, 1.5, -.4), (3.9, 0, -.4)], [(4.7, 0, .78), (4.7, .50, .74), (4.72, 1.02, .32), (4.74, 1.06, -.4), (4.7, 0, -.4)],
            [(5.42, 0, .06), (5.4, .40, .05), (5.36, .5, -.05), (5.36, .5, -.4), (5.42, 0, -.4)]], "under", "Tub", closed=False)
    k.canopy(nodes, (("T0", "T1", "U1", "U0"), ("U0", "U1", "F1", "F0"), ("T1", "S0", "S1", "U1"), ("U1", "S1", "F1")), inside, .05)
    # Dark header box joins cabin roof and glass.
    k.slab([(3.72, 0), (4.16, 0), (4.16, .86), (3.98, 1.02), (3.72, 1.02)], .9, 1.13, .04, "hull_iron", skip=(0,), size=(.5, .5), belly=False, decals=(("hatch", 3.95, .55, .22, .5, .03),))
    k.tube(((4.0, -.02, 1.19), (4.0, .22, 1.19), (4.0, .28, 1.10)), .035, "steel", "Grab", 8, .05)
    # Grey cheeks run from the cabin shoulders to the chin.
    def facet_(names, mat="hull_skin", **kw):
        f, poly = facet(names, inside)
        k.panel(f, poly, mat, (1.1, .7), base=.12, **kw)
    s0, s1, f0, f1 = nodes["S0"], nodes["S1"], nodes["F0"], nodes["F1"]
    low = [(3.95, 1.66, -.5), (5.06, 1.10, -.42), (5.70, .54, -.34)]
    facet_(((3.95, 1.02, 1.06), (4.14, .84, 1.02), s0, (3.95, 1.66, .46)))
    facet_(((3.95, 1.66, .46), s0, (4.0, 1.64, -.5)))
    facet_((s0, s1, low[1], (4.0, 1.64, -.5)), decals=(("slots", .1, 0, 4, .2, .1),))
    facet_((s1, f1, low[2], low[1]))
    facet_((f0, f1, low[2], (5.74, 0, -.34)))
    belly = [(3.95, 1.2, -.98), (5.0, .84, -.80), (5.66, .46, -.62)]
    for i in range(2):
        facet_((low[i], low[i + 1], belly[i + 1], belly[i]), "hull_iron")
        facet_(((belly[i][0], 0, belly[i][2]), belly[i], belly[i + 1], (belly[i + 1][0], 0, belly[i + 1][2])), "hull_iron")
    facet_((low[2], (5.74, 0, -.34), (5.70, 0, -.62), belly[2]), "hull_iron")
    k.lathe((5.55, 0, -.2), (1, 0, 0), [(0, 0), (0, .40), (.16, .41), (.2, .37), (.44, .37), (.46, .40), (.56, .41), (.58, .36), (.66, .36), (.68, .41), (.84, .41), (.95, .37), (.95, .29), (.78, .27), (.76, .18), (.68, .16), (.68, 0)],
            "hull_iron", "Dock", 44)
    for i in range(8):
        t = (i + .5) * tau / 16
        r = vec(0, cos(t), sin(t))
        k.pod(Frame(vec(6.31, 0, -.2) + r * .40, (1, 0, 0), r), 0, 0, .12, .07, .03, .008, "steel", .02, far=False)
    k.lathe((6.23, 0, -.2), (1, 0, 0), [(0, 0), (0, .16), (.04, .14), (.06, 0)], "lamp_amber", "DockLight", 20)


def collar(k):
    """Cargo collar wrapping the bow, with raised side lockers."""
    k.prefix = "Collar_"
    top = .30
    # Split into convex bays so each deck stays a clean plate.
    k.slab([(3.6, 1.55), (3.9, 1.55), (5.0, 1.02), (5.35, 1.02), (5.35, 2.92), (3.6, 2.92)], -.56, top, .05, "hull_sand", rims={4: "hull_skin"}, size=(1.1, .8), tints=WARM, skip=(3, 5), decals=(
        ("slots", 3.95, 2.72, 5, .3, .14), ("hatch", 4.5, 1.9, .9, .6, .06)))
    k.slab([(5.35, .74), (5.62, .50), (5.98, .50), (5.98, 2.22), (5.35, 2.89)], -.56, top, .05, "hull_sand", rims={2: "hull_brick", 3: "hull_brick"}, size=(.8, .7), tints=WARM, skip=(4,))
    # Bow bumper in rust with bare grey straps.
    for p, q, mat in (((4.75, 2.97), (5.33, 2.97), "hull_brick"), ((5.37, 2.96), (6.04, 2.25), "hull_brick"), ((6.06, 2.20), (6.06, 1.42), "hull_brick"), ((6.06, 1.38), (6.06, .50), "hull_skin"), ((3.72, 2.97), (4.71, 2.97), "hull_skin")):
        d = vec(*q, 0) - vec(*p, 0)
        size = float((d @ d) ** .5)
        c = (vec(*p, 0) + vec(*q, 0)) / 2
        out = vec(-d[1], d[0], 0) / size
        sec = lambda end: [c + d * end + out * -.24 + vec(0, 0, .345), c + d * end + out * -.07 + vec(0, 0, .345), c + d * end + vec(0, 0, .25), c + d * end + vec(0, 0, -.50), c + d * end + out * -.07 + vec(0, 0, -.60), c + d * end + out * -.24 + vec(0, 0, -.60)]
        k.facets([sec(-.5), sec(.5)], (0, 1, 2, 3, 4), mat=mat, core=None, middle=c + out * -.3, along=d, size=(.8, .9), h=.02, base=.05, tints=("shade",), busy=.7)
    # Stepped bay armour between cabin and bumper.
    k.slab([(3.62, 1.58), (3.92, 1.58), (5.02, 1.06), (5.30, 1.06), (5.30, 2.28), (5.16, 2.42), (3.62, 2.42)], top - .05, top + .10, .04, "hull_sand", size=(.9, .7), belly=False, tints=WARM, decals=(("hatch", 4.95, 1.7, .4, .7, .05),))
    f = Frame((3.0, 2.2, top + .10), (1, 0, 0), (0, 0, 1))
    k.vent(f, *f.local((4.45, 2.12, 0)), .52, .17, 7, z=.016, mat="hull_iron")
    k.lamp(f, *f.local((4.95, 2.16, 0)), .12, .16, .015, "lamp_green")
    k.lamp(f.moved(0, 0, -.10), *f.local((5.18, 2.62, 0)), .14, .10, .015, "lamp_amber")
    # Raised locker along each flank.
    sec = lambda x, g=0.: [(x, 1.68, .78 + g), (x, 2.92 + g, .78 + g), (x, 3.30 + g, .42 + g), (x, 3.30 + g, -.55 - g), (x, 2.95 + g, -.86 - g), (x, 1.68, -.86 - g)]
    a, b = -.62, 3.7
    mid = vec(1.5, 2.4, 0)
    k.facets([sec(a), sec(b)], (0, 1, 2, 3, 4), mat="hull_sand", mats={4: "hull_iron"}, middle=mid, size=(1.2, .8), tints=WARM, decals={
        0: (("field", -.45, 2.3, .28, 1.1, "shade"), ("slots", 3.35, 2.4, 3, .2, .12), ("print", 1.5, 2.75, .3, .06)),
        1: (("field", 1.25, .6, .75, .5, "red"), ("field", 2.95, .6, .42, .6, "shade")),
        2: (("field", 1.25, .2, .75, .4, "red"), ("hatch", .2, -.1, .9, .6, .06), ("slots", 2.9, -.3, 5, .4, .2))})
    for x0, x1 in ((.02, .36), (2.50, 2.94)):
        k.facets([sec(x0, .016), sec(x1, .016)], (0, 1, 2, 3), middle=mid, mat="hull_brick" if x0 < 1 else "hull_sand", core=None, size=(2, 2), h=.016, tints=("shade",), busy=.5)
    f, _ = flat(a, b, 1.68, 2.92, .78)
    at = lambda x, y: f.local((x, y, .78))
    k.plate(f.moved(*at(.92, 2.38)), rect(0, 0, .84, .78), .019, .003, "hull_sand", "Flag", unique=True, flag=True)
    k.pod(f, *at(1.88, 2.40), .78, .22, .035, .012, "hull_sand", .04)
    k.pod(f.moved(*at(2.10, 2.40), .035), 0, 0, .20, .18, .06, .02, "hull_brick", .03)
    k.pod(f, *at(-.36, 2.62), .19, .17, .06, .02, "hull_brick", .03)
    k.lamp(f, *at(3.52, 1.84), .07, .11, .015, "lamp_green")
    g = Frame((1.4, 3.30, -.06), (1, 0, 0), (0, 1, 0))
    k.vent(g, .72, .1, .62, .38, 7, z=.03, mat="hull_iron")
    for x, s in ((a, -1), (b, 1)):
        h = Frame((x, 2.4, 0), (0, 1, 0), (s, 0, 0))
        k.panel(h, [h.local(p) for p in sec(x)], "hull_sand" if s > 0 else "hull_iron", (.8, .7), tints=WARM)
        k.vent(h, 0, 0, .6, .5, 6, z=.03)
    # Over-centre latches tie lockers to the cabin.
    for x in (.50, 1.52, 2.72):
        k.box((x - .09, 1.55, .5), (x + .09, 1.98, .85), .02, "hull_iron", "Latch", cut=.03)
        g = Frame((x, 1.80, .85), (1, 0, 0), (0, 0, 1))
        k.pod(g, 0, 0, .11, .24, .03, .010, "steel", .02)
        k.pod(g.moved(0, .03, .03), 0, 0, .05, .11, .008, .003, "black", .01, far=False)


def neck(k):
    """Tow joint: cream collars around glowing feed rods in a wire cage."""
    k.prefix = "Neck_"
    ax = (1, 0, 0)
    sec = lambda x, w, t, c: [(x, 0, t), (x, w - c, t), (x, w, t - c), (x, w, -t + c), (x, w - c, -t), (x, 0, -t)]
    k.facets([sec(-1.52, 1.10, .80, .22), sec(-1.22, 1.10, .80, .22)], mat="hull_sand", size=(.6, .8), tints=WARM, decals={0: (("hatch", -1.37, .7, .14, .12, .02),)})
    k.facets([sec(-1.18, 1.34, .74, .2), sec(-1.02, 1.34, .74, .2)], mat="hull_brick", size=(.6, .9), tints=("shade",))
    for x, s, row in ((-1.52, -1, (1.10, .80, .22)), (-1.22, 1, (1.10, .80, .22)), (-1.18, -1, (1.34, .74, .2)), (-1.02, 1, (1.34, .74, .2))):
        f = Frame((x, 0, 0), (0, 1, 0), (s, 0, 0))
        k.panel(f, [f.local(p) for p in sec(x, *row)], "hull_iron", (.7, .6), busy=.5)
    k.lamp(Frame((-1.10, .98, .754), (1, 0, 0), (0, 0, 1)), 0, 0, .05, .16, .012, "lamp_red")
    k.box((-1.04, 0, -.66), (-.70, 1.52, .66), .0, "gun", "Gasket")
    f = Frame((-.87, .8, .66), (1, 0, 0), (0, 0, 1))
    k.clutter(f, rect(0, 0, .30, 1.3), 10, z=(.04, .2))
    for i, y in enumerate((.42, .62, 1.3)):
        k.tube(((-1.04, y, .5), (-.95, y, .84), (-.78, y + .06, .86), (-.70, y + .06, .6)), .032, ("copper", "pipe", "rubber")[i], "Hose", 8, .1)
    # Feed rods.
    k.lathe((-2.95, 0, 0), ax, [(0, 0), (0, .20), (1.5, .20), (1.5, 0)], "under", "Spine", 16)
    for j, t in enumerate((1.25, .55, -.3, -1.1)):
        k.rod((-2.75, .30 * cos(t), .30 * sin(t)), (-1.50, .30 * cos(t), .30 * sin(t)), .055, "drive_glow" if j == 0 else "gun" if j % 2 else "copper", "Feed", 12)
    turns = 10
    for s in (1, -1):
        for lane in range(2):
            pts = [(-2.72 + i * 1.2 / turns, .44 * cos(s * i * .55 + lane * 3.1), .44 * sin(s * i * .55 + lane * 3.1)) for i in range(turns + 1)]
            k.tube([(x, max(y, 0.), z) for x, y, z in pts], .022, "steel", "Cage", 6, .05, 1)
    for x in (-2.68, -2.1, -1.58):
        k.lathe((x, 0, 0), ax, [(0, .40), (0, .47), (.05, .47), (.05, .40)], "gun", "Hoop", 32, closed=True)
    for z in (.42, -.42):
        k.rod((-2.75, .40, z), (-1.5, .40, z), .045, "pipe", "Strut", 10)
    # Hub block with two grey tanks.
    k.lathe((-3.02, 0, 0), ax, [(0, 0), (0, .60), (.10, .66), (.22, .66), (.26, .60), (.34, .60), (.36, .50), (.36, 0)], "hull_sand", "HubRing", 40)
    k.facets([sec(-3.75, .82, .66, .2), sec(-3.0, .74, .62, .2)], mat="hull_sand", size=(.7, .7), tints=WARM, decals={0: (("slots", -3.3, .55, 1, .1, .3), ("hatch", -3.3, .25, .3, .3, .03))})
    k.lathe((-3.85, .98, .18), ax, [(0, 0), (0, .26), (.05, .28), (.55, .28), (.57, .30), (.66, .30), (.68, .27), (.86, .25), (.92, .17), (.92, 0)], "hull_skin", "Tank", 32)
    for x in (-3.62, -3.34):
        k.lathe((x, .98, .18), ax, [(0, .27), (0, .292), (.025, .292), (.025, .27)], "gun", "Strap", 32, closed=True)
    k.lamp(Frame((-3.48, .98, .458), ax, (0, 0, 1)), 0, 0, .10, .14, .01, "lamp_amber")


def crossbar(k):
    k.prefix = "Bar_"
    z0, z1 = -.60, .56
    k.slab([(-4.92, -.0), (-3.86, 0), (-3.86, 3.3), (-4.62, 3.3), (-4.92, 3.04)], z0, z1, .15, "hull_sand", under="hull_iron", skip=(0,), rims={2: "hull_brick"}, size=(.95, .75), tints=WARM, decals=(
        ("field", -4.1, 2.95, .28, .42, "shade"), ("field", -4.2, 3.05, .36, .25, "red"), ("mark", -4.35, 1.15, .13, .13, "red"), ("slots", -4.5, 2.1, 3, .18, .1), ("print", -4.4, 1.5, .3, .05)))
    f = Frame((-4.35, 1.5, z1), (1, 0, 0), (0, 0, 1))
    at = lambda x, y: f.local((x, y, 0))
    u, v = at(-4.45, 2.42)
    k.plate(f.moved(u, v), [(-.20, -.10), (-.05, -.16), (.17, -.16), (.17, .16), (-.05, .16), (-.20, .10)], .03, .010, "hull_skin", "Shield", decals=(("screw", .08, .08), ("screw", .08, -.08)))
    k.pod(f, *at(-4.55, 1.85), .2, .32, .06, .02, "hull_sand", .03)
    k.pod(f, *at(-4.05, 2.78), .22, .36, .03, .010, "hull_skin", .04)
    k.pod(f.moved(*at(-4.05, 2.78), .03), 0, 0, .05, .2, .02, .006, "gun", .01, far=False)
    k.lamp(f, *at(-4.2, 1.55), .08, .15, .015, "lamp_green")
    # Dark saddle clamps the bar to the tow hub.
    k.slab([(-5.25, 0), (-3.35, 0), (-3.35, .30), (-3.5, .38), (-5.25, .38)], z1 - .12, z1 + .22, .05, "hull_iron", skip=(0,), size=(.7, .5), belly=False, decals=(("hatch", -4.35, .18, .5, .26, .03), ("slots", -3.6, .18, 3, .22, .24), ("print", -4.95, .2, .3, .12)))
    k.box((-5.25, 0, -.3), (-4.8, .36, z1), .02, "gun", "Saddle")
    # Open truss face toward the cargo section.
    g = Frame((-3.86, 1.9, -.02), (0, 1, 0), (1, 0, 0))
    k.panel(g.moved(0, 0, .005), rect(0, 0, 2.2, .62), "gun", (.5, .4), busy=1.2)
    for i in range(4):
        x0, x1 = 1.0 + i * .46, 1.46 + i * .46
        k.rod((-3.79, x0, -.30), (-3.79, x1, .26), .030, "hull_iron", "Truss", 8)
        k.rod((-3.79, x0, .26), (-3.79, x1, -.30), .030, "hull_iron", "Truss", 8)
    for z in (-.32, .28):
        k.box((-3.86, .85, z - .04), (-3.74, 2.95, z + .04), .01, "hull_iron", "Chord")
    # Attitude jets at both tips.
    k.lathe((-3.90, 2.86, .08), (1, 0, 0), [(0, 0), (0, .19), (.10, .19), (.12, .22), (.20, .22), (.22, .19), (.28, .19), (.30, .23), (.42, .24), (.44, .17), (.34, .14), (.28, 0)], "hull_iron", "Jet", 28)
    k.lathe((-3.60, 2.86, .08), (1, 0, 0), [(0, .19), (0, .205), (.02, .205), (.02, .19)], "copper", "JetBand", 24, closed=True)
    k.prefix = "Drive_"
    ax = (1, 0, 0)
    for y, z, body in ((0., -.1, 1.2), (2.2, .08, .9)):
        o = vec(-6.5, y, z)
        k.drive(o, .40, .62, 0, ribs=0, n=40)
        for i in range(18):
            a = i * tau / 18
            if y == 0 and cos(a) < -1e-6:
                continue
            r = vec(0, cos(a), sin(a))
            if y == 0 and abs(r[1]) < 1e-6:
                continue
            k.plate(Frame(o + vec(.32, 0, 0) + r * .383, ax, r), [(-.28, -.054), (.24, -.058), (.24, .058), (-.28, .054)], .034, .008, "barrel", "Petal", base=.03)
        k.lathe(o + vec(.60, 0, 0), ax, [(0, 0), (0, .38), (.02, .43), (.12, .43), (.14, .40), (.36, .40), (.38, .44), (.48, .44), (.50, .40), (.72, .40), (.74, .43), (.82, .43), (.84, .34), (body, .30), (body, 0)], "hull_iron", "Casing", 40)
        for x in (.76, .90, 1.16):
            k.lathe(o + vec(x, 0, 0), ax, [(0, .385), (0, .414), (.03, .414), (.03, .385)], "copper", "Band", 36, closed=True)
    # Outboard nacelles in cream, each with a small vernier.
    k.facets([[(x, y + 2.95, z) for y, z in ((-.24, .40 * s), (.10, .40 * s), (.26, .24 * s), (.26, -.2), (.10, -.34), (-.24, -.34))] for x, s in ((-5.6, .8), (-4.9, 1.))], closed=True, mat="hull_sand", size=(.6, .5), tints=WARM, middle=vec(-5.2, 2.95, 0),
             decals={0: (("mark", -5.25, 2.9, .5, .03, "red"), ("hatch", -5.25, 2.78, .4, .1, .02))})
    f = Frame((-5.6, 2.95, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(f, [f.local((-5.6, y + 2.95, z)) for y, z in ((-.24, .32), (.10, .32), (.26, .19), (.26, -.2), (.10, -.34), (-.24, -.34))], "gun", busy=0)
    k.lathe((-5.95, 2.95, 0), ax, [(0, .17), (0, .22), (.06, .23), (.22, .20), (.24, .23), (.36, .23), (.36, .10), (.24, .13)], "barrel", "Vernier", 28, closed=True)
    k.lathe((-5.72, 2.95, 0), ax, [(0, 0), (0, .14), (.1, .14), (.1, 0)], "drive_glow", "VernierGlow", 16)
    # Service bells and pipework between the drives.
    k.lathe((-5.66, 1.12, .0), ax, [(0, 0), (.02, .14), (.04, .22), (.10, .25), (.36, .25), (.38, .30), (.52, .30), (.54, .24), (.8, .24), (.8, 0)], "hull_iron", "Bell", 30)
    k.lathe((-5.34, 1.12, .30), (0, 0, 1), [(0, 0), (0, .13), (.05, .14), (.08, .11), (.09, .07), (.09, 0)], "hull_green", "Cap", 20)
    for i, y in enumerate((.58, .72, 1.52, 1.66)):
        k.tube(((-4.9, y, .30), (-5.25, y, .32), (-5.42, y, .16), (-5.42, y, -.26), (-4.9, y, -.32)), .036, ("copper", "pipe", "gun", "copper")[i], "Loop", 8, .12)
    f = Frame((-4.92, 1.5, 0), (0, 1, 0), (-1, 0, 0))
    k.clutter(f, rect(0, 0, 2.4, .7), 22, z=(.04, .25), size=(.08, .28))


def markings(k):
    k.prefix = "Mark_"
    k.plate(Frame((1.43, 3.30, .30), (1, 0, 0), (0, 1, 0)), rect(0, 0, .74, .18), .0165, .002, "hull_sand", "Fleet", unique=True, decals=(("text", 0, 0, .11, "PT-13"),))


def build():
    k = Kit(seed=1313)
    for section in (cabin, canopy, collar, neck, crossbar, markings):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Main", (-6.58, 0, -.1), 180.), ("Dock_Bow", (6.65, 0, -.2), 0.), ("Engine_Wing_L", (-6.58, 2.2, .08), 180.), ("Engine_Wing_R", (-6.58, -2.2, .08), 180.))
COLLISION = (((-.9, -3.35, -1.), (6.4, 3.35, 1.1), .6), ((-6.3, -3.35, -.65), (-3.6, 3.35, .65), .2), ((-3.8, -.9, -.8), (-.7, .9, .8), .2))
LIVERY = {"soot": ((-5.3, -6.4, -1, .6, .25),), "rust": .45}
SHOTS = {"concept": ((1.6, -5.6, 17.0), (0, -.1, 0), 40), "nose": ((9.2, -4.6, 6.0), (3.0, 0, .2), 42), "tail": ((-10.0, 5.2, 5.6), (-3.8, .8, .1), 42), "locker": ((4.5, 8.4, 5.6), (1.5, 1.8, .1), 38)}
