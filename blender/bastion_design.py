"""Terran Bastion: a hammerhead battlecruiser with twin aft hulls, reactor spheres and a broad bow slab.

Port half in metres, +X forward, +Z up. Core drives sit at Y 12.25, side drives at Y 20.59.
"""

from math import cos, pi, radians, sin, sqrt, tau

from hardsurface import Body, Frame, Kit, rect, rounded, vec

DZ, WORN = -.35, ("shade", "light", "light")
PLATE = dict(h=.08, c=.03, tints=WORN)


def half(x, w, top, low, c=2.4, y0=0.):
    return [(x, y0, top), (x, w - c, top), (x, w, top - c * .7), (x, w, low + c * .7), (x, w - c, low), (x, y0, low)]


def port_light(k, frame, u, v, long=2.1, wide=.95):
    """Oval lit port in a raised yellow bezel."""
    k.pod(frame, u, v, long, wide, .22, .07, "hull_amber", wide * .34, far=False)
    for d in (-.24, .24):
        k.pod(frame.moved(0, 0, .22), u + d * long, v, long * .26, wide * .46, .06, .02, "lamp_amber", wide * .15, far=False)


def equipment(k, f, x, y, s=1.):
    """White service blocks with cyan status lights."""
    for dx, dy, w, h, lx, ly in ((0, 0, 3.2, 3.4, 0, -1.), (2.6, .6, 1.1, 2.4, 0, .5), (4., .4, 1.1, 2.4, 0, -.5), (6.4, -.1, 3.2, 2.6, .8, .6)):
        k.pod(f, x + dx * s, y + dy * s, w * s, h * s, .5, .14, "hull_white", .25 * s)
        k.lamp(f.moved(0, 0, .5), x + (dx + lx) * s, y + (dy + ly) * s, .75 * s, .7 * s, .07, "lamp_blue")


def bow(k):
    """Broad hammerhead slab with a curved leading edge."""
    k.prefix = "Bow_"
    top, low, w = 8.3, -6.3, 34.2
    edge = [(63.8 - 9.5 * (y / w) ** 2.4, y) for y in (0, 5, 10, 15, 20, 24.5, 28.5, 31.6, w)]
    plan = [(42.4, 0)] + edge + [(42.4, w)]
    k.slab(plan, low, top, 1.9, skip=(0,), size=(7., 4.6), under="hull_iron", name="Slab", **PLATE, decals=(
        ("hatch", 52., 11., 6., 5., .6), ("field", 48., 3., 3., 2.2, "slate"), ("slots", 54., 19.5, 7, 3., 1.4), ("slots", 56.5, 6., 6, 2.2, 1.), ("field", 57., 14., 2., 1.2, "slate"), ("print", 50., 31., 4., .8), ("field", 49.5, 28.3, 3.4, 2., "light"),
        ("banner", 51.5, 23.8, 9.5, 5.6), ("hatch", 57.5, 1.5, 3., 2., .3), ("mark", 59., 9., 1.2, 1.2, "dark")))
    f = Frame((0, 0, top + .1), (1, 0, 0), (0, 0, 1))
    for i in range(9):
        port_light(k, Frame((44.9, 2. + i * 3.6, top + .1), (1, 0, 0), (0, 0, 1)), 0, 0, 2.4, 1.05)
    equipment(k, Frame((49.6, 5.2, top + .1), (0, 1, 0), (0, 0, 1)), 0, 0, .95)
    # Twin faceted bridge windows look out over the bow.
    z = top + .12
    x, y = 58.2, 5.2
    n = {"a": vec(x - 1.9, y - 1.5, z), "b": vec(x - 2.1, y + .6, z), "c": vec(x - .8, y + 2.2, z), "d": vec(x + 1.6, y + 1.5, z), "e": vec(x + 1.8, y - .9, z), "m": vec(x - .6, y - .4, z + .6), "n": vec(x + .2, y + .8, z + .55)}
    k.canopy(n, [("a", "b", "m"), ("b", "c", "n", "m"), ("c", "d", "n"), ("n", "d", "e"), ("m", "n", "e", "a")], vec(x, y, 0), .22, h=.16)
    # Recessed trench of equipment around the leading edge.
    for (x0, y0), (x1, y1) in zip(edge, edge[1:]):
        t = vec(x1 - x0, y1 - y0, 0)
        n = vec(t[1], -t[0], 0) / sqrt(t @ t)
        g = Frame(vec((x0 + x1) / 2, (y0 + y1) / 2, 0.4) + n * .09, t, n)
        L = sqrt(t @ t)
        k.pod(g, 0, 0, L - .7, 2.6, .12, .04, "gun", .4)
        k.clutter(g.moved(0, 0, .12), rect(0, 0, L - 1.6, 1.7), 5, z=(.1, .4), size=(.35, 1.2))
        k.lamp(g, 0, -2.4, 1.4, .34, .12, "lamp_amber" if y0 % 10 else "lamp_blue")
    for x, y, c in ((60.5, 12.5, "lamp_blue"), (56.5, 25.5, "lamp_green"), (47.5, 32., "lamp_blue"), (61.5, 3., "lamp_green"), (54., 30., "lamp_amber")):
        k.lamp(f, x, y, 1.1, .5, .12, c)
    g = Frame((48.2, w + .09, .6), (1, 0, 0), (0, 1, 0))
    k.pod(g, 0, 0, 8.4, 5.4, .14, .05, "gun", .6)
    k.clutter(g.moved(0, 0, .14), rect(0, 0, 7., 4.), 12, z=(.1, .5), size=(.5, 1.9))
    # Second, narrower bar behind the slab.
    k.prefix = "Bar_"
    k.slab([(34.6, 0), (39.2, 0), (39.2, 20.4), (38., 21.6), (35.4, 21.6), (34.6, 20.8)], -4.6, 6.6, 1., skip=(0,), size=(5., 4.), under="hull_iron", name="Bar", **PLATE)
    for i in range(6):
        port_light(k, Frame((36.9, 1.8 + i * 3.5, 6.7), (0, 1, 0), (0, 0, 1)), 0, 0, 1.7, 1.)
    for y in (3.5, 9.5, 15.):
        k.box((38.6, y - 1.4, -3.), (43.2, y + 1.4, 3.6), .12, "gun", "Strut", cut=.4)
        for z in (-1.6, .6, 2.6):
            k.rod((38.8, y + 2., z), (42.9, y + 2., z), .32, "pipe" if z else "copper", "Line", 12)


def spine(k):
    """Bronze keel carrying two reactor spheres, the cross tube and its copper guns."""
    k.prefix = "Spine_"
    k.facets([half(6., 5.4, 4.2, -3.6, 1.4), half(35., 5.4, 4.2, -3.6, 1.4)], mat="hull_bronze", size=(4.6, 3.), **PLATE, decals={0: (("slots", 12, 2., 9, 5., 1.), ("hatch", 20., 2., 4, 2.4, .4), ("hatch", 29., 2.2, 4, 2.2, .4), ("slots", 25, 2., 6, 2.4, 1.))})
    f = Frame((0, 0, 4.3), (1, 0, 0), (0, 0, 1))
    for x in (9.5, 14.5, 31.):
        k.lamp(f, x, 3., 2.4, .5, .12, "lamp_amber")
    for x in (23., 27.5, 32.):
        k.pod(f, x, 1.2, 1.8, 1.8, .6, .2, "hull_bronze", .4)
        k.lamp(f.moved(0, 0, .6), x, 1.2, .8, .8, .08, "lamp_amber")
    for x, y in ((18.5, 2.6), (25.5, 2.9)):
        k.turret((x, y, 4.3), .9, "hull_brick", "copper")
    R, c = 8.6, vec(21., 13.4, -.6)
    arc = [(-R * cos(a), R * sin(a)) for a in (i * pi / 16 for i in range(17))]
    k.lathe(c, (0, 1, 0), [(x, max(r, 0)) for x, r in arc], "hull_iron", "Sphere", 48)
    for a in (-38, 0, 38):
        x, r = R * sin(radians(a)), R * cos(radians(a))
        k.lathe(c + vec(0, x, 0), (0, 1, 0), [(-.45, r - .6), (-.45, r + .12), (-.25, r + .3), (.25, r + .3), (.45, r + .12), (.45, r - .6)], "dark", "Girdle", 56, closed=True)
    for i in range(12):
        a = (i + .5) * tau / 12
        for lat in (-18, 20):
            n = vec(cos(a) * cos(radians(lat)), sin(radians(lat)), sin(a) * cos(radians(lat)))
            g = Frame(c + n * (R + .02), (0, 1, 0), n)
            k.pod(g, 0, 0, 3.6, 3.1, .14, .05, "hull_iron", .5, base=.5)
            if (i + lat) % 3 == 0:
                k.pod(g.moved(0, 0, .14), 0, 0, 1.6, 1.2, .2, .07, "hull_bronze", .2, far=False)
    k.lathe(c + vec(0, R - .5, 0), (0, 1, 0), [(0, 0), (0, 3.4), (.5, 3.5), (.8, 3.2), (.8, 2.4), (.5, 2.3), (.5, 1.6), (.9, 1.5), (.9, .8), (1.1, .7), (1.1, 0)], "gun", "Pole", 40)
    k.box(c - vec(2., R + 1.5, 2.), c + vec(2., -R + 2.5, 2.), .2, "hull_bronze", "Mount", cut=.5)
    # Cross tube with banded skin and dark end caps.
    k.prefix = "Tube_"
    tube = lambda x, r, y: [(x + r * cos(radians(a)), y, r * sin(radians(a)) + .4) for a in range(0, 360, 30)]
    k.facets([tube(8.5, 4.3, 0.001), tube(8.5, 4.3, 20.5)], closed=True, middle=vec(8.5, 10, .4), along=(0, 1, 0), size=(4., 2.6), **PLATE)
    for y in (4., 9., 14., 19.6):
        k.lathe((8.5, y, .4), (0, 1, 0), [(0, 3.9), (0, 4.5), (.1, 4.62), (.7, 4.62), (.8, 4.5), (.8, 3.9)], "hull_skin" if y < 19 else "hull_iron", "Band", 48, closed=True)
    k.lathe((8.5, 20.2, .4), (0, 1, 0), [(0, 0), (0, 4.), (.3, 4.25), (5.2, 4.25), (5.8, 3.7), (7.4, 3.2), (7.8, 2.6), (7.8, 1.6), (7.4, 1.5), (7.4, 0)], "hull_iron", "Cap", 44)
    for i in range(10):
        a = (i + .5) * tau / 10
        n = vec(cos(a), 0, sin(a))
        k.pod(Frame(vec(8.5, 23., .4) + n * 4.25, (0, 1, 0), n), 0, 0, 3.6, 1.5, .2, .07, "gun", .25)
    for y in (6.6, 12.2):
        k.turret((8.5, y, 4.9), 1.25, "hull_brick", "copper")
    # Lattice arms tie the tube to the aft hulls.
    k.prefix = "Arm_"
    k.box((-10., 9.8, -2.4), (6., 15.4, 2.6), .2, "under", "Core")
    for s, z in ((1, 2.75), (-1, -2.55)):
        g = Frame((-2.2, 12.6, z), (1, 0, 0), (0, 0, s))
        for v in (-2.6, 2.6):
            k.pod(g, 0, v, 15.5, .7, .5, .12, "hull_bronze", .1)
        for i in range(4):
            x = -6. + i * 4.
            k.pod(g, x, 0, .7, 5., .42, .1, "hull_bronze", .1)
            k.rod(g.at(x + .3, -2.4, .25), g.at(x + 3.7, 2.4, .25), .2, "hull_bronze", "Brace", 8)
        k.lamp(g, .0, 1.1, 1.2, 1.2, .5, "lamp_blue")
        k.lamp(g, 4., 1.1, 1.2, 1.2, .5, "lamp_blue")
    for z in (-1., .9):
        k.rod((-9., 15.7, z), (5., 15.7, z), .42, "copper" if z > 0 else "pipe", "Line", 14)


def aft(k):
    """Blade shaped drive hull with its rows of lit ports."""
    k.prefix = "Aft_"
    top, low = 8.2, -7.
    outer = [(-61.5, 9.6), (-58., 13.4), (-52., 17.6), (-44., 21.2), (-34., 23.6), (-24., 24.4), (-15.5, 22.6), (-9.3, 16.2)]
    plan = [(-61.5, 3.4), (-8.6, 3.4), (-8.6, 12.)] + outer[::-1]
    k.slab(plan, low, top, 2., size=(6.6, 4.4), under="hull_iron", name="Hull", **PLATE, rims={0: "gun"}, decals=(
        ("hatch", -38., 9., 9., 6., .7), ("field", -30., 7., 5., 3., "light"), ("field", -46., 7., 4., 2.4, "light"), ("field", -22., 15.5, 5., 2.4, "slate"), ("slots", -50., 9., 7, 4., 1.6), ("field", -17., 8., 1.4, 4.2, "light"), ("flag", -13.6, 14., 3.6, 3.),
        ("print", -28., 18.6, 5., .8), ("hatch", -26., 11.5, 4., 3., .4), ("slots", -35., 5., 8, 3.6, 1.2)))
    f = Frame((0, 0, top + .1), (1, 0, 0), (0, 0, 1))
    way = [(x + .6, y - 3.1) for x, y in outer[1:]]
    for i in range(12):
        t = i / 11 * (len(way) - 1.001)
        j = int(t)
        (x0, y0), (x1, y1) = way[j], way[j + 1]
        u = vec(x1 - x0, y1 - y0, 0)
        g = Frame(vec(x0, y0, top + .1) + u * (t - j), vec(-u[1], u[0], 0), (0, 0, 1))
        port_light(k, g, 0, 0, 2.5 if i % 5 else 3.1, 1.1 if i % 5 else 1.5)
    equipment(k, f, -24.5, 9.5, 1.)
    for x, y, c in ((-10.6, 8.5, "lamp_blue"), (-20., 19.8, "lamp_blue"), (-42., 5., "lamp_green"), (-55., 11., "lamp_red")):
        k.lamp(f, x, y, 1.2, .6, .12, c)
    # Trench wall and machinery between the two hulls.
    g = Frame((-34., 3.3, .4), (1, 0, 0), (0, -1, 0))
    k.pod(g, 0, 0, 44., 8., .12, .04, "black", .5)
    k.clutter(g.moved(0, 0, .12), rect(0, 0, 42., 7.), 46, z=(.2, .9), size=(.7, 3.4), mats=("gun", "dark", "hull_iron"))
    for i in range(9):
        k.lamp(g.moved(0, 0, .6), -19 + i * 4.7, 2.6, 1.6, .3, .1, "lamp_blue" if i % 3 else "lamp_amber")
    k.box((-52., 0, -4.2), (-11., 3.6, -1.4), .2, "under", "Keel", cut=.0)
    for x in (-46., -30., -15.):
        k.box((x - 1.6, 0, -1.6), (x + 1.6, 3.6, 4.4), .2, "gun", "Bulkhead", cut=.0)
        k.rod((x + 2.6, 0, 2.6), (x + 2.6, 3.6, 2.6), .5, "pipe", "Feed", 14)
    # Outboard sponson over the side drives.
    k.slab([(-52., 16.), (-26., 21.), (-28., 24.6), (-33., 26.), (-48., 26.), (-52., 23.6)], -4.6, 4.2, 1.2, size=(5., 3.4), under="hull_iron", name="Sponson", **PLATE, decals=(("slots", -36., 24.9, 7, 4., .8), ("field", -46.5, 24.2, 2.4, 1.2, "red")))
    g = Frame((0, 0, 4.3), (1, 0, 0), (0, 0, 1))
    for i in range(3):
        k.lathe(g.at(-43.6 + i * 2.6, 24.4), g.n, [(0, 0), (0, .95), (.4, .95), (.5, .75), (.34, .55), (.34, 0)], "hull_cobalt", "Port", 26)
    g = Frame((-61.5, 6.5, .4), (0, 1, 0), (-1, 0, 0))
    k.clutter(g.moved(0, 0, .09), rect(0, 4.4, 5., 2.4), 8, z=(.2, .6), size=(.5, 1.6))


def drives(k):
    k.prefix = "Drive_"
    for x, y, r in ((-64., 12.25, 3.1), (-57.8, 20.59, 2.75)):
        o, q = vec(x, y, DZ), r / 2.9
        k.fluted(o, r, .85, petals=26, bands=(), n=60)
        k.lathe(o + vec(2.3 * q, 0, 0), (1, 0, 0), [(a * q, b * q) for a, b in ((0, 3.), (0, 3.5), (.2, 3.7), (4.6, 3.7), (4.8, 3.5), (4.8, 3.))], "hull_cobalt", "Shroud", 60, closed=True)
        for i in range(12):
            a = (i + .5) * tau / 12
            n = vec(0, cos(a), sin(a))
            k.pod(Frame(o + vec(4.6 * q, 0, 0) + n * 3.68 * q, (1, 0, 0), n), 0, 0, 3.4 * q, .7 * q, .25, .08, "hull_cobalt", .1)
        k.lathe(o + vec(6.4 * q, 0, 0), (1, 0, 0), [(0, 0), (0, 3.3 * q), (.3, 3.4 * q), (7.5, 3.4 * q), (7.5, 0)], "hull_iron", "Nacelle", 52)


def guns(k):
    """Main batteries on the bow slab and bar."""
    k.prefix = "Battery_"
    k.turret((36.5, 17.6, 6.7), 1.5)


def build():
    k = Kit(seed=12800, g=6., tints=WORN)
    for section in (bow, spine, aft, drives, guns):
        section(k)
    return k.finish()


SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, x, y, z, yaw in (("Engine_Core", -64.2, 12.25, DZ, 180.), ("Engine_Side", -58., 20.59, DZ, 180.), ("Weapon_Aft", 12., 18., 8., 0.), ("Weapon_Fore", 42., 16., 8.5, 0.)) for side, s in (("L", 1), ("R", -1)))
COLLISION = (((42.4, -34.2, -6.3), (63.5, 34.2, 8.4), 4.), ((34.6, -21.6, -4.6), (39.2, 21.6, 6.6), 1.), ((0., -22., -9.), (34.6, 22., 8.), 5.), ((-63., -26., -7.), (-8.6, 26., 8.3), 5.))
LIVERY = {"soot": ((-50., -62., .6, .6, .25),), "rust": .4}
SHOTS = {"concept": ((-6., -46., 156.), (0, -2., 0), 42), "nose": ((96., -46., 46.), (34., 0, 0), 42), "tail": ((-96., 46., 44.), (-38., 8., 0), 42), "spine": ((26., 52., 40.), (16., 8., 1.), 42)}
