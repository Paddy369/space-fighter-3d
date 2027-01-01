"""Terran Hornet: a broad rounded assault fighter with a wraparound bridge and banded flank armour.

Port half in metres, +X forward, +Z up. Drives sit at Y 1.40 and the chin gun at Z -.25.
"""

from math import cos, pi, sin

from hardsurface import Body, Frame, Kit, bulkhead, ccw, facet, flat, ngon, plating, rect, rounded, vec, wall

CALM = {"hull": 9, "hull_light": 4, "hull_dark": 2}
DARK = {"gun": 5, "dark": 3}
TAN = {"hull_tan": 1}
RUST = {"hull_rust": 1}

BOW = Body({-.85: (3.0, 1.10, -1.12, -.05, 4.2, 3.6), 1.2: (3.04, 1.10, -1.14, -.06, 4., 3.4), 3.: (2.84, 1.0, -1.05, -.1, 3.4, 3.),
            4.4: (2.36, .80, -.90, -.14, 2.9, 2.7), 5.3: (1.74, .54, -.74, -.18, 2.6, 2.5), 5.8: (1.14, .28, -.58, -.2, 2.4, 2.4)})
FLANK = Body({-4.95: (1.15, .68, -.72, 0, 2.7, 2.7), -3.6: (1.75, .90, -.9, 0, 2.8, 2.8), -.6: (2.02, .98, -.98, 0, 2.8, 2.8),
              1.9: (1.82, .90, -.90, 0, 2.7, 2.7), 3.2: (1.22, .70, -.72, 0, 2.4, 2.4), 4.05: (.34, .36, -.4, 0, 2.1, 2.1)}, y=3.28)


def bow(k):
    k.prefix = "Bow_"
    k.core(BOW, -.85, 5.78, .03)
    deck = BOW.t_of(1., y=2.25)
    k.skin(BOW, (-.8, 1.2, 2.9), (0., deck), size=(1.5, 1.2), mats=CALM, holes=((-.8, 2.9, 0., deck * .66),))
    k.skin(BOW, (-.8, 1.3, 3.1), (deck, .36, .62), size=(1.6, 1.1), mats=CALM)
    k.skin(BOW, (2.94, 4.3), (0., .26, .5, .66), size=(1.5, 1.5), mats=CALM, holes=((2.94, 3.3, 0., .1),))
    k.skin(BOW, (4.34, 5.22), (0., .34, .62), size=(1.4, 1.6), mats=CALM)
    k.skin(BOW, (-.8, 1.5, 3.1), (.64, .82, 1.), size=(1.5, 1.3), mats={"hull": 3, "hull_dark": 4, "gun": 1})
    k.skin(BOW, (3.14, 5.22), (.68, 1.), size=(1.4, 1.5), mats={"hull": 3, "hull_dark": 3})
    # Graphite bow shoe around the chin gun.
    k.skin(BOW, (5.26, 5.78), (0., .26, .74, 1.), size=(2, 2), mats={"gun": 1}, h=.09, c=.02)
    for t in (.13, .87):
        f = BOW.frame(5.5, t, .07)
        k.pod(f, 0, 0, .3, .5, .07, .02, "hull_dark", .05)
        k.bolts(f, rect(0, 0, .3, .5), .06, z=.07)
    f = Frame((5.78, 0, -.16), (0, 1, 0), (1, 0, 0))
    k.lathe((5.55, 0, -.25), (1, 0, 0), [(0, 0), (0, .27), (.24, .28), (.3, .25), (.34, .25), (.36, .28), (.42, .27), (.45, .2), (.45, .13), (.3, .11), (.3, 0)],
            "steel", "Muzzle", 32)
    k.lathe((5.84, 0, -.25), (1, 0, 0), [(0, 0), (0, .105), (.04, .08), (.05, 0)], "lamp_blue", "Emitter", 20)
    k.pod(f, .58, -.06, .34, .26, .07, .02, "dark", .05)
    k.vent(f, .58, -.06, .26, .16, 4, z=.08)
    for x, t, c in ((3.9, .30, "lamp_green"), (4.9, .30, "lamp_green"), (-.3, .36, "lamp_amber"), (2.2, .36, "lamp_green")):
        k.lamp(BOW.frame(x, t), 0, 0, .13, .07, .055, c)
    for x, t, w, h in ((.3, .20, .22, .5), (1.9, .21, .22, .42), (3.6, .22, .44, .18), (4.6, .2, .34, .16), (1.0, .46, .5, .3)):
        k.pod(BOW.frame(x, t, .03), 0, 0, w, h, .08, .02, "hull_dark", .05)
    k.vent(BOW.frame(2.4, .42, .045), 0, 0, .6, .36, 6)
    k.vent(BOW.frame(.6, .86, .045), 0, 0, .9, .5, 7)
    k.hatch(BOW.frame(2.4, .87, .03), 0, 0, 1.0, .6, r=.1, mat="hull_dark", z=.05)
    k.lathe(BOW.at(4.1, 1., -.05), (0, 0, -1), [(0, 0), (0, .34), (.1, .34), (.15, .27), (.22, .22), (.3, .1), (.31, 0)], "gun", "Ventral", 28)


def bridge(k):
    """Raised command deck with a faceted window band around its front."""
    k.prefix = "Bridge_"
    cx, n = 1.35, 6
    span = .5 * pi * .92
    ring = lambda R, z, sq=1.: [(cx + R * cos(i / n * span), R * sq * sin(i / n * span), z) for i in range(n + 1)]
    low, high = ring(2.08, .98), ring(1.56, 1.48)
    inside = vec(cx, 0, .9)
    # Dark drum beneath the glass, closed by the deck house behind it.
    tub = [[(cx - .05, 0, z)] + list(reversed(row)) for z, row in ((.7, ring(1.95, .7)), (1.0, ring(1.95, 1.0)), (1.46, ring(1.50, 1.46)))]
    k.loft(tub, "black", "Drum", closed=False)
    for i in range(n):
        f, poly = facet((low[i], low[i + 1], high[i + 1], high[i]), inside)
        k.plate(f.moved(0, 0, -.03) if f.warp is None else f, [tuple(c * .94 for c in p) for p in poly], .03, .01, "glass", "Pane", base=.05, pane=True)
    for i in range(n + 1):
        a, b = vec(low[i]), vec(high[i])
        if i == 0:
            a, b = a - vec(0, .02, 0), b - vec(0, .02, 0)
        k.rod(a, b, .05, "gun", "Frame", 8, c=.01)
    pull = lambda row, h, grow: [(cx + (x - cx) * grow, (y if i else -.03) * grow, z + h) for i, (x, y, z) in enumerate(row)]
    k.tube(pull(low, .0, 1.03), .085, "hull_dark", "Sill", 10, .05, 1, density=1.)
    k.tube(pull(low, .075, .99), .022, "lamp_blue", "SillLight", 8, .05, 1)
    k.tube(pull(high, .01, 1.), .07, "gun", "Header", 10, .05, 1, density=1.)
    # Roof plate, then the squared deck house with a stepped hatch.
    roof = [(-.72, 0), (cx + 1.5, 0)] + [(cx + 1.5 * cos(i / n * span), 1.5 * sin(i / n * span)) for i in range(1, n + 1)] + [(-.5, 1.48), (-.72, 1.26)]
    body = [[(x, y, z) for x, y in roof[:1] + roof[:1:-1] + roof[1:2]] for z in (.9, 1.5)]
    k.loft([[body[z][i] for i in range(len(roof))] for z in (0, 1)], "under", "House", closed=False)
    f = Frame((1.0, .7, 1.5), (1, 0, 0), (0, 0, 1))
    loc = lambda x, y: f.local((x, y, 1.5))
    hx, hy = loc(.35, .5)
    k.armour(f, ccw([loc(x, y) for x, y in roof]), (1.5, .9), h=.06, mats=CALM, holes=[rect(hx, hy, 1.1, .86), rect(*loc(1.9, .48), .6, .6)], notch=.1)
    k.hatch(f, hx, hy, .96, .7, r=.1, mat="hull_light")
    k.pod(f, *loc(1.9, .48), .54, .54, .06, .012, "gun", .1)
    k.ring(f.moved(*loc(1.9, .48), .06), ngon(0, 0, .2, 16), ngon(0, 0, .13, 16), .06, .012, "steel", "Port", far=True)
    k.plate(f.moved(*loc(1.9, .48), .06), ngon(0, 0, .132, 16), .025, .006, "glass", "PortGlass")
    g, poly = facet(((-.72, 1.26, 1.5), (-.72, 0, 1.5), (-.72, 0, 1.08), (-.72, 1.26, 1.08)), inside)
    k.armour(g, poly, (1., .5), h=.05, mats=DARK, notch=0.)
    g, poly = facet(((-.5, 1.48, 1.5), (1.45, 1.5, 1.5), (1.45, 1.5, 1.06), (-.5, 1.48, 1.06)), inside)
    k.armour(g, poly, (1.1, .5), h=.05, mats=CALM, notch=0.)
    k.vent(g, -.45, .0, .5, .24, 5, z=.08)
    # Shoulder rails beside the house.
    f = BOW.frame(.2, .17, .03)
    k.tube(((-.7, 1.85, 1.2), (.6, 1.85, 1.2), (1.1, 2.1, 1.14), (2.1, 2.1, 1.05)), .05, "pipe", "Rail", 10, .2)
    for x in (-.5, .5):
        k.box((x - .06, 1.76, 1.05), (x + .06, 1.94, 1.28), .02, "dark", "Clip")


def channel(k):
    """Open service trench between bow and engine block."""
    k.prefix = "Channel_"
    k.loft([[(x, 0, .78), (x, 2.5, .78), (x, 2.75, .5), (x, 2.75, -.6), (x, 2.5, -.85), (x, 0, -.85)] for x in (-1.6, -.8)], "under", "Spine", closed=False)
    f, poly = flat(-1.45, -.9, 0, 2.5, .78)
    k.clutter(f, rect(0, 0, .5, 2.4), 16, z=(.05, .22), size=(.08, .3))
    for i, (x, mat) in enumerate(((-1.36, "pipe"), (-1.18, "copper"), (-1.02, "dark"))):
        k.tube(((x, -.02, 1.0 - .03 * i), (x, 1.6, 1.0 - .03 * i), (x, 2.3, .95), (x, 2.82, .5), (x, 2.82, -.5), (x, 2.3, -.95), (x, -.02, -.97)), .05, mat, "Line", 10, .2)
    for y in (.35, 1.2, 2.05):
        k.box((-1.5, y - .07, .8), (-.84, y + .07, 1.1), .02, "gun", "Bridge")
        k.box((-1.5, y - .07, -1.05), (-.84, y + .07, -.8), .02, "gun", "Bridge")


def engine_block(k):
    k.prefix = "Block_"
    sec = lambda x, g=0.: [(x, 0, 1.12 + g), (x, 2.55 + g, 1.12 + g), (x, 2.98 + g, .72 + g), (x, 2.98 + g, -.72 - g), (x, 2.55 + g, -1.12 - g), (x, 0, -1.12 - g)]
    a, b = -4.55, -1.52
    plating(k, [sec(a), sec(b)], edges=(1, 2, 3, 4), size=(1.6, 1.1), h=.065, mats={"hull": 5, "hull_light": 2, "hull_dark": 3})
    f, poly = flat(a, b, 0, 2.55, 1.12)
    at = lambda x, y: f.local((x, y, 1.12))
    k.armour(f, poly, (1.6, 1.1), h=.07, mats=CALM, holes=[rect(*at(-2.35, 1.35), .8, .7), rect(*at(-3.75, 2.05), .8, .6), rect(*at(-3.5, .55), 1.0, .78)])
    # Lit service turret on each side of the deck.
    u, v = at(-2.35, 1.35)
    k.pod(f, u, v, .72, .62, .16, .03, "hull", .08)
    k.ring(f.moved(u, v, .16), rounded(0, 0, .42, .4, .05), rounded(0, 0, .28, .26, .03), .07, .015, "gun", "Lantern", far=True)
    k.plate(f.moved(u, v, .16), rounded(0, 0, .29, .27, .03), .04, .01, "lamp_amber", "LanternLight")
    k.vent(f, *at(-3.75, 2.05), .66, .46, 6)
    k.hatch(f, *at(-3.5, .55), .86, .64, r=.1, mat="hull_light")
    for x, y, c in ((-1.75, .5, "lamp_amber"), (-1.8, 2.3, "lamp_green"), (-4.35, 1.3, "lamp_green")):
        k.lamp(f, *at(x, y), .15, .08, .07, c)
    for x, y, w, h in ((-2.9, 2.3, .4, .18), (-2.0, 2.15, .2, .4), (-4.2, .9, .18, .42)):
        k.pod(f, *at(x, y), w, h, .13, .025, "hull_dark", .05)
    g = bulkhead(k, sec(a), -1, size=(1.1, .9), h=.06, mats={"gun": 3, "hull_dark": 3}, margin=.05)
    for y in (.5, 2.35):
        k.vent(g, *g.local((a, y, .0)), .5, 1.1, 6, z=.07, across=False)
    k.lamp(g, *g.local((a, 2.0, .9)), .14, .07, .05, "lamp_red")
    # Drive trunks run through the bulkhead.
    k.turbine((-6., 1.40, .09), .50, 1.05, .9, 5, 14)
    f, _ = flat(-5.1, -4.3, 1.1, 1.7, .62)
    k.box((-4.9, 1.1, .45), (-4.4, 1.7, .74), .05, "hull_dark", "Yoke", cut=.08)
    k.box((-4.9, 1.1, -.56), (-4.4, 1.7, -.27), .05, "gun", "Yoke", cut=.08)
    f, _ = flat(a, b, 0, 2.55, -1.12, -1)
    k.hatch(f, .3, 0, 1.4, .9, z=.05, r=.12, mat="hull_dark")


def flank(k):
    """Cream shield pods crossed by three dark expansion bands."""
    k.prefix = "Flank_"
    k.core(FLANK, -4.93, 4.0, .05, half=True)
    gaps = ((-2.95, -2.62), (-1.16, -.72), (.72, 1.05))
    edges = (-4.92, *gaps[0], *gaps[1], *gaps[2], 3.0, 3.98)
    sides = (.0, .30, .70, 1.)
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        if i in (1, 3, 5):
            # Recessed rib stack between armour bands.
            for j in range(3):
                w = (b - a) / 3
                k.shell(FLANK, a + j * w, a + (j + 1) * w, .02, .98, .0 + .03 * (j % 2), .01, gap=.03, base=.04, mat="gun" if j % 2 else "dark", name="Rib")
            continue
        outer = i in (0, 6, 7)
        if outer:
            hole = {0: (-4.5, -3.35, .13, .30), 6: (1.5, 2.6, .13, .30)}.get(i)
            k.skin(FLANK, (a, b), (0., .36, .66, 1.), size=(1.8, 1.4), mats=RUST, h=.07, holes=(hole,) if hole else ())
        else:
            # Rust border plates frame a raised cream centre.
            m = .17
            for x0, x1 in ((a, a + m), (b - m, b)):
                k.shell(FLANK, x0, x1, .0, 1., .10, .02, mat="hull_rust", name="Border")
            k.skin(FLANK, (a + m, b - m), sides, size=(1.8, 1.6), mats=TAN, h=.07)
            g = FLANK.frame((a + b) / 2, .5, .05)
            k.vent(g, 0, 0, .6, .5, 5, z=.06)
            k.pod(FLANK.frame((a + b) / 2, .16, .05), 0, 0, .5, .3, .06, .02, "hull_rust", .06)
    for x, t in ((-3.92, .215), (2.05, .215)):
        f = FLANK.frame(x, t, .0)
        k.vent(f, 0, 0, .78, .32, 7, z=.06)
        k.lamp(f, .52 if x > 0 else -.50, 0, .07, .2, .06, "lamp_amber")
    for x, t, c in ((-4.7, .5, "lamp_red"), (3.3, .32, "lamp_amber"), (-3.2, .36, "lamp_amber")):
        k.lamp(FLANK.frame(x, t), 0, 0, .12, .07, .08, c)
    row = [FLANK.at(-4.93, i / 12, -.02) for i in range(13)]
    g = bulkhead(k, row, -1, size=(.9, .9), h=.05, mats=DARK, margin=.06)
    k.vent(g, 0, 0, .6, .7, 6, z=.07, across=False)
    bulkhead(k, [FLANK.at(3.99, i / 10, -.02) for i in range(11)], 1, size=(2, 2), h=.06, mats={"gun": 1}, margin=.02, notch=0.)
    # Mounting pylons into the hull.
    for a in (-3.8, -1.9, .1, 1.7):
        k.box((a - .3, 2.8, -.45), (a + .3, 3.36, .5), .06, "gun", "Pylon", cut=.08)
        k.pod(Frame((a, 3.05, .5), (1, 0, 0), (0, 0, 1)), 0, 0, .44, .36, .07, .02, "steel" if a > 0 else "dark", .05)


def markings(k):
    k.prefix = "Mark_"
    k.plate(Frame((-3.0, 3.045, -.1), (1, 0, 0), (0, 1, 0)), rounded(0, 0, 1.0, .3, .03), .01, .003, "hull_light", "Fleet", unique=True, text="HN-12", ink="dark")
    k.shell(BOW, 3.42, 4.16, .045, .15, .062, .006, mat="hull_light", name="Number", unique=True, text="12", ink="dark")


def build():
    k = Kit(seed=1212)
    for section in (bow, bridge, channel, engine_block, flank, markings):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Main_L", (-6.08, 1.40, .09), 180.), ("Engine_Main_R", (-6.08, -1.40, .09), 180.), ("Weapon_Spinal", (6.1, 0, -.25), 0.))
COLLISION = (((-5.8, -3.1, -1.2), (5.9, 3.1, 1.5), .9), ((-4.9, 3.1, -1.), (3.9, 5.3, 1.), .6), ((-4.9, -5.3, -1.), (3.9, -3.1, 1.), .6))
LIVERY = {"soot": ((-4.9, -5.9, .8, .6, .25),), "rust": .4}
SHOTS = {"nose": ((8.6, -4.6, 4.4), (2.2, 0, .5), 42), "tail": ((-9.4, 5.4, 3.6), (-4.2, 1.2, .1), 42), "flank": ((3.0, 9.0, 3.4), (-.6, 3.6, .1), 38)}
