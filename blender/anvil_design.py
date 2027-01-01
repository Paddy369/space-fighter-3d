"""Terran Anvil: a slab-sided heavy bomber with a domed command disc and two long guns.

Port half in metres, +X forward, +Z up. Drives sit at Y 3.51, gun muzzles at Y 7.38.
"""

from math import cos, radians, sin, sqrt, tau

from hardsurface import Body, Frame, Kit, flat, ngon, rect, rounded, vec

DRIVE, GUN = (3.51, .63), (7.38, .90)
CX, R = 6.35, 4.62


def _disc():
    keys = {}
    for a in (-4.0, -3., -1.8, 0, 1.4, 2.6, 3.4, 3.95, 4.3, 4.5, 4.59):
        w = sqrt(R * R - a * a)
        q = (w / R) ** .75
        keys[CX + a] = (w, .25 + 1.25 * q, -.25 - 1.15 * q, 0., 2.1, 2.3)
    return Body(keys)


DISC = _disc()
WEAR = ("shade", "light", "light")


def disc(k):
    k.prefix = "Disc_"
    k.core(DISC, CX - 3.9, CX + 4.52, .06)
    rings = tuple(DISC.arc(CX, r, 0, 180, 10) for r in (1.35, 2.35, 3.25))
    spokes = tuple((DISC.arc(CX, r0, a, a + .1)[0], DISC.arc(CX, r1, a, a + .1)[0]) for r0, r1, n, o in ((1.35, 2.35, 6, 12), (2.35, 3.25, 8, 0), (3.25, 4.35, 9, 8)) for a in (o + i * 180 / n for i in range(n)))
    edge = DISC.t_of(CX, z=.28)
    k.sheet(DISC, CX - 3.9, CX + 4.59, 0., edge, .014, .005, "hull_skin", "Dome", seams=rings + spokes, decals=(
        ("field", *DISC.arc(CX, 2.8, 30, 31)[0], .6, .8, "shade"), ("field", *DISC.arc(CX, 1.8, 100, 101)[0], .8, .6, "light"), ("field", *DISC.arc(CX, 3.7, 70, 71)[0], .9, .6, "shade"), ("field", *DISC.arc(CX, 2.8, 120, 121)[0], .7, .7, "light"),
        ("slots", *DISC.arc(CX, 1.0, 60, 61)[0], 5, .34, .14), ("print", *DISC.arc(CX, 3.7, 20, 21)[0], .3, .1), ("hatch", *DISC.arc(CX, 2.8, 75, 76)[0], .5, .4, .06), ("mark", *DISC.arc(CX, 3.6, 95, 96)[0], .2, .05, "red")))
    k.cover(DISC, CX - 3.9, CX + 4.59, edge + .035, 1., "hull_iron", (1.6, 1.1), name="Under", decals=(("slots", CX, .85, 9, 1.6, .9),))
    # Lit gallery runs round the rim between the shells.
    t = edge + .0175
    k.band(DISC, [(CX + x, t) for x in (-3.6, -2.4, -1.2, 0, 1.2, 2.4, 3.3, 3.9, 4.3, 4.5)], .17, -.02, .06, "black", "Gallery", c=.004)
    for a in range(18, 108, 9):
        x = CX + R * cos(radians(a)) * .99
        k.plate(DISC.frame(min(x, CX + 4.3), t, -.03), rounded(0, 0, .34, .055, .01), .03, .006, "blue_glow" if a % 27 else "lamp_amber", "GalleryLight", far=False)
    # Curved bridge window across the brow.
    nodes, panes = {}, []
    angles = (0, 16, 32, 48, 62)
    for i, a in enumerate(angles):
        for j, r in enumerate((2.62, 3.10)):
            x, y = CX + r * cos(radians(a)), r * sin(radians(a))
            nodes[f"{j}{i}"] = vec(x, y, DISC.at(x, DISC.t_of(x, y=y))[2] + .035) if i else vec(x, 0, DISC.at(x, 0)[2] + .035)
    for i in range(len(angles) - 1):
        panes.append((f"0{i}", f"0{i + 1}", f"1{i + 1}", f"1{i}"))
    k.canopy(nodes, panes, vec(CX, 0, -2), .055, h=.04, tint=(.01, .13, .14), lights=True)
    for a, r, s in ((52, 3.45, 1.), (150, 2.1, 0), (95, 2.0, 0), (75, 3.9, 0), (118, 3.75, 0)):
        x, y = CX + r * cos(radians(a)), r * sin(radians(a))
        g = DISC.frame(x, DISC.t_of(x, y=y), .014)
        if s:
            k.pod(g, 0, 0, .34, .26, .06, .02, "hull_iron", .04)
            k.lamp(g.moved(0, 0, .06), 0, 0, .16, .12, .01, "lamp_blue")
            for i in range(4):
                k.pod(g, -.30 - i * .11, 0, .07, .26, .04, .012, "hull_bronze", .02)
        else:
            k.lathe(g.o, g.n, [(0, 0), (0, .24), (.05, .25), (.07, .20), (.05, .17), (.10, .15), (.13, .10), (.13, 0)], "hull_iron", "Port", 28)
    f = Frame((CX + 4.59, 0, 0), (0, 1, 0), (1, 0, 0))
    k.panel(f, [f.local(DISC.at(CX + 4.59, i / 12)) for i in range(13)], "gun", (2, 2), busy=.3)


def body(k):
    k.prefix = "Body_"
    sec = lambda x, g=0.: [(x, 0, 2.0 + g), (x, 4.55, 2.0 + g), (x, 7.35 + g * .5, 1.45 + g), (x, 7.95 + g, 1.02), (x, 7.95 + g, -.35), (x, 7.3, -1.0), (x, 6.6, -1.75), (x, 0, -1.75)]
    a, b = -7.0, 4.7
    k.facets([sec(a), sec(b)], mats={1: "hull_olive", 4: "hull_iron", 5: "hull_iron", 6: "hull_iron"}, size=(1.9, 1.15), tints=WEAR, decals={
        0: (("field", -3.6, 1.2, 1.1, 1.1, "shade"), ("slots", -2.1, 1.1, 5, .5, .6), ("field", -2.1, 2.2, .24, .2, "solar"), ("print", 2.7, 1.9, .9, .12), ("field", 1.9, 3.4, .5, .3, "light"), ("slots", 3.9, 4.2, 5, .4, .14), ("slots", -5.9, 4.1, 5, .4, .14)),
        1: (("field", 3.6, 5.9, .9, 1.8, "slate"), ("field", -5.9, 5.9, .9, 1.7, "slate"), ("mark", -2.9, 6.6, .3, .06, "red"), ("mark", 1.8, 6.7, .2, .05, "red"), ("field", -.9, 5.1, 2.4, .3, "shade")),
        3: (("hatch", -3.5, .3, 1.5, .8, .12), ("hatch", 0., .3, 1.7, .8, .12), ("print", -5.8, .7, .6, .1), ("slots", 3.2, .3, 6, .7, .5))})
    for x, s in ((a, -1), (b, 1)):
        g = Frame((x, 0, 0), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(p) for p in sec(x)], "hull_iron", (1.5, 1.))
        k.clutter(g.moved(0, 0, .012), rect(g.local((x, 5.3 if s > 0 else 6.0, 0))[0], 0, 1.6, 1.6), 14, z=(.05, .18), size=(.12, .5))
    # Stepped lower flank skirt.
    k.slab([(-5.6, 7.3), (2.9, 7.3), (2.9, 8.1), (2.5, 8.42), (-5.2, 8.42), (-5.6, 8.1)], -.95, .30, .14, "hull_skin", size=(1.5, .8), tints=WEAR, name="Skirt", rims={0: "gun"})
    for x in (-3.9, -1.4, 1.1):
        k.vent(Frame((x, 8.42, -.3), (1, 0, 0), (0, 1, 0)), 0, 0, 1.5, .44, 9)
    for x, z, c in ((-4.9, .62, "lamp_red"), (-3.7, .55, "lamp_red"), (-2.3, .8, "lamp_green"), (3.9, .2, "lamp_blue"), (4.3, .8, "lamp_red")):
        k.lamp(Frame((x, 7.95, z), (1, 0, 0), (0, 1, 0)), 0, 0, .14, .09, .02, c)
    deck(k, Frame((0, 0, 2.0), (1, 0, 0), (0, 0, 1)))
    flank(k, sec)


def deck(k, f):
    """Inset armour fields outlined by raised trim, with yellow power conduits between them."""
    k.prefix = "Deck_"
    left = [(-5.9, .18), (-5.9, 1.7), (-5.2, 2.5), (-3.3, 2.5), (-2.75, 1.95), (-2.75, 1.0), (-2.2, .45), (-2.2, .18)]
    k.strip(f, left, .22, .07, "hull_iron", "Trim")
    k.strip(f, [(-5.55, .18), (-5.55, 1.55), (-5.05, 2.15), (-3.5, 2.15), (-3.1, 1.75), (-3.1, .18)], .06, .035, "steel", "TrimInner")
    right = [(.2, .25), (.2, .9), (.75, 1.35), (1.9, 1.35), (1.9, 3.1), (2.35, 3.55), (3.5, 3.55), (3.95, 3.1), (3.95, .18)]
    k.strip(f, right, .20, .07, "hull_iron", "Trim")
    for off in (0, .12):
        k.tube([f.at(u, v, .05) for u, v in ((-2.0 + off, .12), (-2.0 + off, .5), (-2.5 + off, 1.05), (-2.5 + off, 2.1), (-3.15 + off, 2.75 + off), (-5.0, 2.75 + off))], .035, "hull_amber", "Conduit", 8, .1)
        k.tube([f.at(u, v, .05) for u, v in ((-1.9, .55 + off), (-.9, .55 + off), (-.6, .9 + off), (-.6, 1.4), (.1, 1.6 + off), (1.55 + off, 1.6 + off), (1.55 + off, 3.3))], .030, "hull_amber", "Conduit", 8, .1)
        k.tube([f.at(u, v, .05) for u, v in ((-1.4 + off, .7), (-1.4 + off, 4.4))], .030, "hull_amber", "Conduit", 8, .1)
    for u, v in ((-2.5, 1.5), (-4.0, 2.8), (.9, 1.66), (1.6, 2.6), (-1.34, 2.4), (-1.34, 3.7)):
        k.pod(f, u, v, .16, .30 if abs(u + 4) > .1 else .3, .10, .02, "hull_iron", .03)
    # Square access turret and key panels.
    k.slab([(-.75, 1.95), (.95, 1.95), (1.15, 2.15), (1.15, 3.35), (.95, 3.55), (-.75, 3.55), (-.95, 3.35), (-.95, 2.15)], 1.98, 2.17, .1, "hull_iron", size=(3, 3), busy=.2, belly=False, name="TurretBase")
    k.slab([(-.45, 2.2), (.65, 2.2), (.85, 2.4), (.85, 3.1), (.65, 3.3), (-.45, 3.3), (-.65, 3.1), (-.65, 2.4)], 2.1, 2.34, .08, "hull_skin", size=(3, 3), belly=False, name="Turret", decals=(("screw", -.4, 2.45), ("screw", .6, 2.45), ("screw", -.4, 3.05), ("screw", .6, 3.05), ("print", .1, 2.5, .4, .1)))
    for i in range(4):
        k.pod(f, 2.95, .65 + i * .72, 1.3 if i < 1 else .62, .60, .035, .012, "hull_skin", .05)
    for v in (.25, .75, 1.3):
        k.pod(f, 2.95, v + .05, .1, .05, .06, .01, "steel", .01, far=False)
    for x, y, c in ((-1.9, 1.9, "lamp_green"), (-1.0, 1.7, "lamp_green"), (-.3, 1.2, "lamp_green"), (.3, .55, "lamp_green"), (-2.0, 3.2, "lamp_amber"), (-6.5, .9, "lamp_blue"), (3.0, 4.1, "lamp_amber")):
        k.lamp(f, x, y, .15, .09, .02, c)
    for u0, u1, v in ((-6.55, -6.35, 2.6),):
        k.pod(f, -6.45, 2.4, .26, 2.8, .05, .015, "hull_iron", .06)
        k.pod(f.moved(0, 0, .05), -6.45, 2.4, .10, 2.5, .01, .003, "black", .02)
    k.pod(f, -.9, 4.15, 5.6, .30, .05, .015, "hull_iron", .06)
    k.rod(f.at(-3.5, 4.15, .08), f.at(1.7, 4.15, .08), .05, "hull_bronze", "Rail", 10)
    for i in range(6):
        k.pod(f, -3.4 + i * 1.0, 4.15, .14, .34, .15, .03, "steel", .03)
    # Clamp joins deck and command disc.
    k.slab([(3.9, 0), (5.75, 0), (5.75, .55), (5.45, .85), (3.9, .95)], 1.72, 2.14, .08, "hull_skin", skip=(0,), size=(1., .8), belly=False, name="Clamp")
    for y in (.3, .68):
        k.pod(Frame((4.9, y, 2.14), (1, 0, 0), (0, 0, 1)), 0, 0, .9, .14, .05, .015, "gun", .03)


def flank(k, sec):
    k.prefix = "Flank_"
    p, q = vec(sec(0)[1]), vec(sec(0)[2])
    f = Frame((p + q) / 2, (1, 0, 0), vec(0, p[2] - q[2], q[1] - p[1]))
    s = 1 if f.v[1] > 0 else -1
    S = lambda pts: [(u, v * s) for u, v in pts]
    ring = S([(-4.9, .55), (-4.45, 1.05), (2.55, 1.05), (3.15, .5), (3.15, -.35), (2.6, -.95), (1.2, -.95)])
    k.strip(f, ring, .24, .09, "hull_iron", "Trim")
    k.strip(f, S([(-4.9, .55), (-4.9, -.45), (-4.4, -.95), (-2.4, -.95)]), .24, .09, "hull_iron", "Trim")
    for off in (0, .11, .22):
        k.tube([f.at(u, v * s, .05) for u, v in ((-4.6, -.66 + off), (-2.3, -.66 + off), (-1.6, -1.05 + off), (-.6, -1.05 + off))], .032, "hull_amber", "Conduit", 8, .1)
    for i in range(3):
        k.pod(f, 3.15, (.05 + i * .13) * s, .42, .07, .14, .02, "hull_amber", .01)
        k.pod(f, .5 + i * .13, 1.05 * s, .07, .42, .14, .02, "hull_amber", .01)
    g = f.moved(1.6, -.15 * s)
    k.plate(g, rect(0, 0, .95, .78), .019, .003, "hull_olive", "Flag", unique=True, flag=True)
    # Khaki service console with latches.
    k.pod(f, -2.1, .12 * s, 1.7, .92, .05, .015, "hull_bronze", .08)
    for u, v, w, h in ((-2.55, .25, .6, .5), (-1.85, .3, .5, .36), (-1.65, -.15, .42, .32), (-2.4, -.2, .4, .24)):
        k.pod(f.moved(0, 0, .05), u, v * s, w, h, .05, .018, "hull_bronze", .04)
    for u in (-3.2, .1):
        k.pod(f, u, .72 * s, .30, .95, .12, .03, "hull_iron", .05)
        k.lamp(f.moved(0, 0, .12), u, .5 * s, .12, .09, .01, "lamp_amber")
    for u, v, c in ((-3.4, -.25, "lamp_white"), (-.4, -.5, "lamp_amber"), (2.7, .15, "lamp_blue"), (-6.1, 0, "lamp_blue"), (-5.8, .5, "lamp_blue"), (3.9, .8, "lamp_red"), (2.9, -.5, "lamp_blue")):
        k.lamp(f, u, v * s, .11, .09, .02, c)
    k.vent(f, -5.9, -.4 * s, .30, 1.2, 9, across=False)
    k.pod(f, 3.95, .1 * s, .26, .30, .05, .016, "steel", .04)
    # Whip aerials and a sensor ball.
    for u, h in ((-3.9, 1.7), (.9, 1.4)):
        o = f.at(u, -.2 * s, 0)
        k.lathe(o, (0, 0, 1), [(0, 0), (0, .26), (.08, .26), (.14, .18), (.28, .15), (.32, .08), (.45, .07), (.47, .025), (h, .012), (h, 0)], "gun", "Aerial", 16)
        k.lathe(o + vec(0, 0, h - .02), (0, 0, 1), [(0, 0), (0, .035), (.06, .035), (.08, 0)], "lamp_red", "Beacon", 10)
    k.lathe(f.at(-3.1, -.62 * s, 0), f.n, [(0, 0), (0, .22), (.06, .22), (.08, .18), (.18, .16), (.26, .08), (.28, 0)], "steel", "Ball", 20)


def guns(k):
    k.prefix = "Gun_"
    ax, (y, z) = (1, 0, 0), GUN
    o = vec(4.4, y, z)
    k.lathe(o, ax, [(0, 0), (0, .66), (.45, .66), (.5, .60), (.72, .60), (.76, .70), (1.05, .70), (1.1, .46), (1.1, 0)], "hull_bronze", "Root", 36)
    k.facets([[o + vec(x, r * cos(a) * .9, r * sin(a)) for a in (i * tau / 8 + tau / 16 for i in range(8))] for x, r in ((1.0, .42), (2.5, .40), (2.9, .31))], closed=True, mat="hull_bronze", size=(.9, .6), middle=o + vec(2, 0, 0), core="gun")
    k.lathe(o + vec(2.8, 0, 0), ax, [(0, 0), (0, .29), (.1, .30), (.14, .26), (1.5, .26), (1.55, .32), (1.66, .32), (1.7, .27), (2.3, .27), (2.35, .33), (3.0, .33), (3.06, .29), (3.16, .29), (3.2, .25), (3.2, .17), (2.8, .15), (2.8, 0)], "hull_bronze", "Barrel", 32)
    for i in range(7):
        a = .35 + (i % 2) * .5
        for s in (1, -1):
            r = vec(0, cos(a) * s, sin(a))
            k.plate(Frame(o + vec(3.2 + i * .15, 0, 0) + r * .258, ax, r), rect(0, 0, .09, .05), .012, .003, "blue_glow", "Coil", far=False)
    for s in (1, -1):
        for x in (5.35, 5.5):
            r = vec(0, .5 * s, .866)
            k.plate(Frame(o + vec(x, 0, 0) + r * .328, ax, r), rect(0, 0, .05, .16), .012, .003, "blue_glow", "Port", far=False)
    k.lathe(o + vec(1.0, .10, -.46), ax, [(0, 0), (0, .17), (1.6, .17), (1.64, .13), (2.1, .13), (2.14, .17), (2.5, .15), (2.55, 0)], "hull_iron", "Recoil", 20)
    k.lathe(o + vec(1.0, -.44, -.10), ax, [(0, 0), (0, .12), (1.8, .12), (1.9, .07), (2.3, .06), (2.3, 0)], "steel", "Ram", 16)


def drives(k):
    k.prefix = "Drive_"
    y, z = DRIVE
    o, ax = vec(-11., y, z), (1, 0, 0)
    k.fluted(o, 1.16, .9, petals=20, n=52, bands=())
    k.lathe(o + vec(2.55, 0, 0), ax, [(0, 0), (0, 1.0), (.9, 1.0), (.9, 0)], "drive_glow", "Coil", 40)
    for i in range(12):
        a = (i + .5) * tau / 12
        r = vec(0, cos(a), sin(a))
        k.plate(Frame(o + vec(2.98, 0, 0) + r * 1.02, ax, r), rect(0, 0, .95, .17), .10, .02, "hull_iron", "Cage")
    for x in (2.5, 3.0, 3.42):
        k.lathe(o + vec(x, 0, 0), ax, [(0, 1.0), (0, 1.15), (.03, 1.18), (.10, 1.18), (.13, 1.15), (.13, 1.0)], "hull_iron", "Hoop", 44, closed=True)
    k.lathe(o + vec(3.5, 0, 0), ax, [(0, 0), (0, 1.18), (.3, 1.18), (.34, 1.05), (.6, 1.05), (.6, 0)], "gun", "Mount", 40)
    for a in (.35, 1.2, 1.95, 2.8, 4.1, 5.3):
        r = vec(0, cos(a), sin(a))
        k.tube([o + vec(1.5, 0, 0) + r * 1.16, o + vec(1.8, 0, 0) + r * 1.34, o + vec(3.5, 0, 0) + r * 1.34, o + vec(4.05, 0, 0) + r * 1.18], .11, "pipe", "Ram", 10, .2)
        for x in (2.1, 3.1):
            k.lathe(o + vec(x, 0, 0) + r * 1.34, ax, [(0, 0), (0, .15), (.14, .15), (.14, 0)], "steel", "Union", 12, far=False)
    # Centre auxiliary housing.
    k.slab([(-8.6, 0), (-6.9, 0), (-6.9, 1.3), (-7.9, 1.2), (-8.6, .75)], -.7, 1.1, .2, "hull_iron", skip=(0,), size=(1., .8))
    k.pod(Frame((-7.7, .55, 1.1), (1, 0, 0), (0, 0, 1)), 0, 0, .8, .6, .1, .03, "gun", .06)


def build():
    k = Kit(seed=2203, g=1.4, tints=WEAR)
    for section in (disc, body, guns, drives):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Wing_L", (-11.08, *DRIVE), 180.), ("Engine_Wing_R", (-11.08, -DRIVE[0], DRIVE[1]), 180.), ("Weapon_Wing_L", (10.5, *GUN), 0.), ("Weapon_Wing_R", (10.5, -GUN[0], GUN[1]), 0.))
COLLISION = (((-7., -8.3, -1.7), (4.8, 8.3, 2.1), .9), ((4., -4.5, -1.3), (10.9, 4.5, 1.5), .9), ((-10.9, -4.8, -.6), (-6.9, 4.8, 1.8), .4))
LIVERY = {"soot": ((-8.8, -10.6, .6, .6, .25),), "rust": .4}
SHOTS = {"concept": ((2.6, -10.5, 29.), (0, -.4, 0), 40), "nose": ((15.5, -8., 9.), (5.5, 0, 0), 42), "tail": ((-17., 9., 9.), (-6.5, 1.8, 0), 42), "flank": ((3., 16., 10.), (-.5, 4.6, .6), 40)}
