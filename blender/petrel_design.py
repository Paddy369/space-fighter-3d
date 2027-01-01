"""Terran Petrel: a cabin shuttle on a cream cargo collar, towed ahead of a drive crossbar.

Port half in metres, +X forward, +Z up. Three drives at Y 0 and 2.2, docking ring on the bow.
"""

from hardsurface import Body, Frame, Kit, bulkhead, ccw, facet, flat, ngon, plating, rect, rounded, vec, wall

CALM = {"hull_light": 6, "hull": 5, "hull_dark": 1}
GREY = {"hull": 5, "hull_dark": 3, "gun": 1}
DARK = {"gun": 5, "dark": 3}
TAN = {"hull_tan": 1}
RUST = {"hull_rust": 1}


def cabin(k):
    k.prefix = "Cabin_"
    sec = lambda x, g=0.: [(x, 0, 1.02 + g), (x, 1.05 + g, 1.02 + g), (x, 1.66 + g, .42 + g), (x, 1.66 + g, -.5), (x, 1.2 + g, -.98 - g), (x, 0, -.98 - g)]
    a, b = -.72, 3.95
    k.loft([sec(a), sec(b)], "under", "Core", closed=False)
    mid = vec(1.5, 0, 0)
    f, poly = flat(a, b, 0, 1.05, 1.02)
    at = lambda x, y: f.local((x, y, 1.02))
    k.armour(f, poly, (1.7, 1.), h=.06, mats=CALM, holes=[rect(*at(.95, .30), .42, .6), rect(*at(1.62, .30), .42, .6), rect(*at(3.0, .5), .96, .76)], notch=.06)
    for x in (.95, 1.62):
        k.vent(f, *at(x, .30), .28, .46, 6, across=False)
    k.hatch(f, *at(3.0, .5), .84, .64, r=.1, mat="hull_light")
    k.pod(f, *at(-.35, .5), .3, .3, .1, .02, "hull_dark", .06)
    for x, y, c in ((-.5, .88, "lamp_green"), (2.25, .9, "lamp_green")):
        k.lamp(f, *at(x, y), .1, .06, .065, c)
    for i, (x0, x1) in enumerate(((a, .84), (.88, 2.4), (2.44, b))):
        for j in (1, 2, 3):
            g, poly = facet((sec(x0)[j], sec(x1)[j], sec(x1)[j + 1], sec(x0)[j + 1]), mid)
            k.armour(g, poly, (1.7, 1.), h=.055, mats=CALM if j < 3 else GREY, notch=.06)
    # Floodlights along both shoulders.
    g, _ = facet((sec(a)[1], sec(b)[1], sec(b)[2], sec(a)[2]), mid)
    for x in (.55, 1.3, 2.05, 2.8):
        u, v = g.local((x, 1.36, .72))
        k.lathe(g.at(u, v, .03), g.n, [(0, 0), (0, .2), (.05, .21), (.1, .19), (.1, .15), (.05, .14), (.05, 0)], "gun", "Flood", 24)
        k.lathe(g.at(u, v, .07), g.n, [(0, 0), (0, .145), (.03, .12), (.055, .06), (.06, 0)], "lamp_white", "FloodLens", 20)
    f, poly = flat(a, b, 0, 1.2, -.98, -1)
    k.armour(f, poly, (1.6, 1.), h=.06, mats=GREY, holes=[rect(.2, 0, 1.6, .9)])
    k.hatch(f, .2, 0, 1.46, .76, r=.12, mat="hull_dark")
    g = bulkhead(k, sec(a), -1, size=(.9, .8), h=.05, mats=DARK, margin=.05)
    k.vent(g, *g.local((a, 1.15, -.1)), .5, .7, 6, z=.07, across=False)


def canopy(k):
    k.prefix = "Canopy_"
    nodes = {"T0": (3.98, 0, 1.06), "T1": (3.98, .92, 1.03), "U0": (4.75, 0, .84), "U1": (4.72, .62, .80), "F0": (5.55, 0, .12), "F1": (5.48, .50, .10),
             "S0": (3.98, 1.52, .42), "S1": (4.95, 1.02, .34), "D0": (3.98, 1.58, -.1), "D1": (5.1, 1.06, -.08)}
    inside = vec(4.2, 0, .2)
    k.loft([[(3.9, 0, .95), (3.9, .88, .94), (3.9, 1.45, .36), (3.9, 1.5, -.4), (3.9, 0, -.4)], [(4.7, 0, .74), (4.7, .58, .7), (4.72, 1.06, .32), (4.74, 1.1, -.4), (4.7, 0, -.4)],
            [(5.42, 0, .04), (5.4, .42, .03), (5.36, .5, -.05), (5.36, .5, -.4), (5.42, 0, -.4)]], "black", "Tub", closed=False)
    k.glaze(nodes, (("U0", "U1", "F1", "F0"), ("T1", "S0", "S1", "U1"), ("U1", "S1", "F1"), ("S1", "D1", "F1")),
            (("T0", "T1"), ("U0", "U1"), ("T1", "U1"), ("U1", "F1"), ("U1", "S1"), ("T1", "S0"), ("S0", "S1"), ("S1", "F1"), ("F1", "F0"), ("S0", "D0"), ("S1", "D1"), ("D0", "D1"),
             ("D1", "F1"), ("U0", "F0")), inside, .05, ribs=((("T1", "S0"), ("U1", "S1")), (("U1", "F1"), ("U0", "F0"))))
    for names in (("T0", "T1", "U1", "U0"), ("S0", "D0", "D1", "S1")):
        f, poly = facet([nodes[n] for n in names], inside)
        k.armour(f, poly, (1.2, 1.), h=.05, mats={"hull_dark": 2, "gun": 2}, notch=0.)
    # Chin from glass to the docking ring.
    chin = [[(3.9, 0, -.05), (3.9, 1.6, -.05), (3.9, 1.66, -.5), (3.9, 1.2, -.98), (3.9, 0, -.98)], [(5.05, 0, -.05), (5.05, 1.05, -.05), (5.05, 1.1, -.45), (5.05, .85, -.8), (5.05, 0, -.8)],
            [(5.75, 0, .02), (5.75, .56, .0), (5.75, .58, -.34), (5.75, .48, -.6), (5.75, 0, -.62)]]
    k.loft(chin, "under", "Chin", closed=False)
    for a, b in zip(chin, chin[1:]):
        for i in (0, 1, 2, 3):
            if i == 0 and a is chin[0]:
                continue
            f, poly = facet((a[i], b[i], b[i + 1], a[i + 1]), vec(4.6, 0, -.4))
            k.armour(f, poly, (1.3, .8), h=.05, mats=CALM if i < 3 else GREY, notch=0.)
    k.lathe((5.7, 0, -.2), (1, 0, 0), [(0, 0), (0, .42), (.1, .44), (.2, .42), (.22, .36), (.5, .36), (.53, .40), (.66, .42), (.76, .40), (.8, .36), (.8, .29), (.62, .27), (.6, .18), (.52, .16), (.52, 0)],
            "gun", "Dock", 40)
    k.lathe((6.26, 0, -.2), (1, 0, 0), [(0, 0), (0, .17), (.04, .15), (.06, 0)], "lamp_amber", "DockLight", 20)


def collar(k):
    """Cargo collar wrapping the bow, with raised side lockers."""
    k.prefix = "Collar_"
    outer = [(.1, 2.95), (5.35, 2.95), (6.05, 2.25), (6.05, .5)]
    inner = [(.1, 1.6), (4.0, 1.6), (5.1, 1.1), (5.74, .62)]
    top, low = .30, -.56
    quads = [(outer[i], outer[i + 1], inner[i + 1], inner[i]) for i in range(3)]
    plan = outer + inner[::-1]
    for i, q in enumerate(quads):
        k.loft([[(x, y, z) for x, y in q] for z in (low, top)], "under", "Core", density=.3)
        for z, up in ((top, 1), (low, -1)):
            f = Frame((sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4, z), (1, 0, 0), (0, 0, up))
            loc = lambda p: f.local((*p, z))
            poly = ccw([loc(p) for p in q])
            hole = [rect(*loc((4.3, 2.5)), .9, .42)] if i == 0 and up > 0 else ()
            k.armour(f, poly, (1.5, 1.), h=.06, mats=TAN if up > 0 else {"hull_tan": 2, "hull_dark": 2}, holes=hole, notch=.08)
            if hole:
                k.vent(f, *loc((4.3, 2.5)), .78, .3, 7)
    for i, (a, b) in enumerate(zip(outer, outer[1:])):
        f, poly = facet(((*a, low), (*b, low), (*b, top), (*a, top)), vec(3, 1, 0), along=(0, 1, 0) if i == 2 else (1, 0, 0))
        k.armour(f, poly, (1.8, 1.), h=.07, mats=RUST if i else {"hull_tan": 3, "hull_rust": 1}, notch=0., c=.016)
    # Bow bumper pieces in rust and bare grey.
    for a, b, mat in (((5.35, 2.95), (6.05, 2.25), "hull_rust"), ((6.05, 2.25), (6.05, 1.55), "hull_rust"), ((6.05, 1.5), (6.05, .54), "hull")):
        c = vec((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, top)
        d = vec(b[0] - a[0], b[1] - a[1], 0)
        f = Frame(c, d, (0, 0, 1))
        size = float((d @ d) ** .5)
        side = 1 if f.v[0] < 0 else -1
        k.plate(f, rect(0, side * .17, size - .03, .30), .09, .02, mat, "Bumper")
    f = Frame((3.0, 2.2, top), (1, 0, 0), (0, 0, 1))
    for x, y, c in ((5.05, 2.75, "lamp_green"), (5.7, 1.5, "lamp_amber"), (4.3, 2.78, "lamp_amber")):
        k.lamp(f, *f.local((x, y, 0)), .12, .07, .07, c)
    # Raised locker along each flank.
    sec = lambda x, g=0.: [(x, 1.75, .78 + g), (x, 2.9 + g, .78 + g), (x, 3.3 + g, .4 + g), (x, 3.3 + g, -.55 - g), (x, 2.95 + g, -.86 - g), (x, 1.75, -.86 - g)]
    a, b = -.62, 3.7
    k.loft([sec(a), sec(b)], "under", "Locker")
    mid = vec(1.5, 2.4, 0)
    bands = ((a, -.2, RUST), (-.16, 2.62, TAN), (2.66, 3.2, RUST), (3.24, b, TAN))
    for x0, x1, mats in bands:
        for j in (1, 2, 3):
            g, poly = facet((sec(x0)[j], sec(x1)[j], sec(x1)[j + 1], sec(x0)[j + 1]), mid)
            k.armour(g, poly, (1.6, 1.), h=.06 if mats is TAN else .085, mats=mats, notch=.05, c=.016, margin=.01)
        g, poly = flat(x0, x1, 1.75, 2.9, .78)
        at = lambda x, y: g.local((x, y, .78))
        hole = [rect(*at(.55, 2.28), 1.04, .94)] if x0 == -.16 else ()
        k.armour(g, poly, (1.6, 1.15), h=.06 if mats is TAN else .085, mats=mats, holes=hole, notch=.05, c=.016, margin=.01)
        if hole:
            k.plate(g.moved(*at(.55, 2.28)), rect(0, 0, .98, .88), .06, .01, "hull_light", "Flag", unique=True, flag=True)
            k.pod(g, *at(1.95, 2.3), .5, .32, .13, .025, "hull_rust", .05)
            k.pod(g, *at(2.35, 1.95), .2, .2, .1, .02, "hull_tan", .04)
        g, poly = flat(x0, x1, 1.75, 2.95, -.86, -1)
        k.armour(g, poly, (1.6, 1.2), h=.06, mats={"hull_dark": 2, "hull_tan": 1}, notch=.05)
    g = Frame((1.4, 3.36, -.08), (1, 0, 0), (0, 1, 0))
    k.vent(g, .7, 0, .66, .4, 6, z=.07)
    k.hatch(g, -.7, 0, .8, .6, z=.04, r=.08, mat="hull_tan")
    for x, f_ in ((a, -1), (b, 1)):
        g = bulkhead(k, sec(x), f_, size=(.9, .9), h=.05, mats={"hull_rust": 1, "gun": 1} if f_ > 0 else DARK, margin=.05)
        k.vent(g, 0, 0, .6, .5, 5, z=.07)
    for x in (.1, 1.5, 3.0):
        k.box((x - .12, 1.5, .5), (x + .12, 1.9, .9), .03, "hull_dark", "Latch", cut=.05)


def neck(k):
    """Tow joint: cream collars around glowing feed rods."""
    k.prefix = "Neck_"
    ax = (1, 0, 0)
    k.lathe((-2.75, 0, 0), ax, [(0, 0), (0, .34), (2.1, .34), (2.1, 0)], "under", "Spine", 20)
    sec = lambda x, w, t, c: [(x, 0, t), (x, w - c, t), (x, w, t - c), (x, w, -t + c), (x, w - c, -t), (x, 0, -t)]
    plating(k, [sec(-1.3, 1.25, .84, .3), sec(-.95, 1.25, .84, .3)], size=(.9, 1.), h=.05, mats=TAN, name="Flange", notch=0.)
    bulkhead(k, sec(-1.3, 1.25, .84, .3), -1, size=(.8, .8), h=.04, mats=DARK, margin=.05)
    plating(k, [sec(-3.7, 1.0, .78, .3), sec(-2.75, .84, .68, .26)], size=(1., 1.), h=.05, mats=TAN, name="Hub")
    bulkhead(k, sec(-2.75, .84, .68, .26), 1, size=(.8, .8), h=.04, mats=DARK, margin=.05)
    for y, z, mat in ((.0, .46, "drive_glow"), (.24, .40, "drive_glow"), (.42, .1, "steel"), (.42, -.2, "copper"), (.2, -.42, "pipe")):
        if y == 0:
            continue
        k.rod((-2.72, y, z), (-1.25, y, z), .06, mat, "Rod", 14)
    for x in (-2.35, -2.0, -1.65):
        k.lathe((x - .05, 0, 0), ax, [(0, 0), (0, .5), (.02, .54), (.08, .54), (.1, .5), (.1, 0)], "gun", "Hoop", 28)
    k.piston((-2.7, .62, .3), (-1.3, .78, .34), .085)
    k.piston((-2.7, .62, -.3), (-1.3, .78, -.34), .085)
    for i, z in enumerate((.62, .0, -.62)):
        k.tube(((-1.2, 1.36, z), (-.95, 1.42, z * .9), (-.66, 1.42, z * .8)), .06, ("copper", "pipe", "rubber")[i], "Hose", 10, .1)
    k.box((-.97, 0, -.7), (-.7, 1.3, .7), .0, "gun", "Gasket")
    f = Frame((-3.2, .3, .78), (1, 0, 0), (0, 0, 1))
    k.pod(f, 0, .1, .5, .4, .1, .025, "hull_dark", .07)
    k.lamp(Frame((-3.3, .98, 0), (1, 0, 0), (0, 1, 0)), 0, 0, .14, .1, .05, "lamp_amber")


def crossbar(k):
    k.prefix = "Bar_"
    sec = lambda y, g=0.: [(-4.95 - g, y, .34), (-4.75, y, .58 + g), (-3.95, y, .58 + g), (-3.7 + g, y, .34), (-3.7 + g, y, -.4), (-3.95, y, -.64 - g), (-4.75, y, -.64 - g), (-4.95 - g, y, -.4)]
    k.loft([sec(0), sec(3.3)], "under", "Core", caps=True)
    mid = vec(-4.3, 1.6, 0)
    for y0, y1, mats in ((.0, 1.0, TAN), (1.04, 2.72, TAN), (2.76, 3.3, RUST)):
        for j in range(8):
            q = (sec(y0)[j], sec(y1)[j], sec(y1)[(j + 1) % 8], sec(y0)[(j + 1) % 8])
            f, poly = facet(q, mid, along=(0, 1, 0))
            dark = j in (6, 7)
            hole = [rect(f.local((-4.35, 1.9, .58))[0], f.local((-4.35, 1.9, .58))[1], .8, .5)] if j == 1 and y0 == 1.04 else ()
            k.armour(f, poly, (1.5, .9), h=.055, mats=DARK if dark else mats, notch=.05, margin=.012, holes=hole)
            if hole:
                k.vent(f, *f.local((-4.35, 1.9, .58)), .66, .36, 6)
    f = Frame((-4.35, 3.3, -.03), (1, 0, 0), (0, 1, 0))
    k.armour(f, ccw([f.local(p) for p in sec(3.3)]), (1, 1), h=.05, mats=RUST, margin=.04)
    f = Frame((-4.35, 1.5, .58), (1, 0, 0), (0, 0, 1))
    for y, w, h in ((.45, .62, .5), (2.45, .3, .3)):
        k.pod(f, 0, f.local((0, y, 0))[1], w, h, .13, .03, "hull_dark", .08)
    k.lamp(f, .3, f.local((0, 1.2, 0))[1], .09, .12, .07, "lamp_green")
    k.lamp(f, .25, f.local((0, 2.95, 0))[1], .09, .12, .09, "lamp_red")
    # Attitude jets at both tips.
    k.lathe((-3.78, 2.95, .0), (1, 0, 0), [(0, 0), (0, .2), (.2, .2), (.24, .24), (.36, .24), (.38, .17), (.3, .14), (.24, .0)], "steel", "Jet", 22)
    # Three main drives and two dark coolant bells between them.
    k.prefix = "Drive_"
    for y, z, r in ((0., -.1, .44), (2.2, .08, .44)):
        k.turbine((-6.5, y, z), r, .95, .9, 4, 12)
    k.lathe((-5.9, 1.12, .0), (1, 0, 0), [(.3, 0), (.28, .16), (.06, .24), (0, .28), (.03, .32), (.5, .3), (.54, .36), (.8, .36), (.84, .28), (1.0, .28), (1.0, 0)], "gun", "Bell", 28)
    for y in (.62, 1.62):
        k.tube(((-4.9, y, .2), (-5.25, y, .24), (-5.4, y + .1, .1), (-5.4, y + .1, -.3), (-4.95, y, -.34)), .05, "copper" if y < 1 else "pipe", "Loop", 10, .15)
    f = Frame((-5.0, 1.6, 0), (0, 1, 0), (-1, 0, 0))
    k.clutter(f, rect(0, 0, 3.0, .6), 14, z=(.05, .2))


def markings(k):
    k.prefix = "Mark_"
    k.plate(Frame((1.43, 3.365, .24), (1, 0, 0), (0, 1, 0)), rounded(0, 0, .72, .2, .02), .012, .003, "hull_light", "Fleet", unique=True, text="PT-13", ink="dark")


def build():
    k = Kit(seed=1313)
    for section in (cabin, canopy, collar, neck, crossbar, markings):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Main", (-6.58, 0, -.1), 180.), ("Dock_Bow", (6.65, 0, -.2), 0.), ("Engine_Wing_L", (-6.58, 2.2, .08), 180.), ("Engine_Wing_R", (-6.58, -2.2, .08), 180.))
COLLISION = (((-.9, -3.35, -1.), (6.4, 3.35, 1.1), .6), ((-6.3, -3.35, -.65), (-3.6, 3.35, .65), .2), ((-3.8, -.9, -.8), (-.7, .9, .8), .2))
LIVERY = {"soot": ((-5.3, -6.4, -1, .6, .25),), "rust": .45}
SHOTS = {"nose": ((9.2, -4.6, 4.0), (3.4, 0, .2), 42), "tail": ((-10.0, 5.2, 4.0), (-3.8, .8, .1), 42), "locker": ((4.5, 8.4, 4.4), (1.5, 1.8, .1), 38)}
