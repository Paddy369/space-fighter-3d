"""Terran Bulwark: a ringed escort with a raised spine, a bullet cabin and blue gimbal pods.

Port half in metres, +X forward, +Z up. Drives sit at Y 2.38, gimbal guns at Y 7.65.
"""

from math import cos, pi, radians, sin, tau

from hardsurface import Body, Frame, Kit, rect, rounded, vec

DRIVE, GUN = (2.38, -.76), (7.65, -.55)
CX, OUT, IN, DISC = .55, 6.15, 5.02, 4.45
HOUSE = Body({-3.1: (2.34, 2.02, -.6, .5, 5.5, 4), .6: (2.34, 2.02, -.6, .5, 5.5, 4), 2.2: (2.16, 1.92, -.6, .5, 4.6, 4), 3.3: (1.72, 1.70, -.6, .5, 3.6, 3.4), 4.0: (1.10, 1.40, -.5, .5, 3., 3.), 4.35: (.66, 1.16, -.4, .4, 2.6, 2.6), 4.6: (.30, .92, -.3, .3, 2.4, 2.4)})
CABIN = Body({5.0: (1.95, .84, -1.10, -.1, 3.6, 3.2), 6.3: (1.72, .90, -1.05, -.1, 2.9, 2.8), 8.2: (1.66, .88, -1.0, -.1, 2.6, 2.5), 9.8: (1.34, .66, -.84, -.1, 2.4, 2.4), 10.8: (.86, .36, -.60, -.12, 2.2, 2.2), 11.35: (.40, .08, -.36, -.14, 2.1, 2.1)})
RUST = ("shade", "light")


def polar(r, a, z):
    return vec(CX + r * cos(radians(a)), r * sin(radians(a)), z)


def ring(k):
    """Armoured outer ring, a dark machinery trench and the raised inner disc."""
    k.prefix = "Ring_"
    n = 24
    sec = lambda a: [polar(r, a, z) for r, z in ((IN, .34), (IN + .16, .58), (OUT - .42, .50), (OUT, .10), (OUT, -.78), (OUT - .45, -1.2), (IN, -1.2))]
    k.loft([sec(i * 180 / n) for i in range(n + 1)], "under", "Core", closed=True)
    for i in range(n):
        a = (i + .5) * 180 / n
        u = vec(-sin(radians(a)), cos(radians(a)), 0)
        rust = i in (3, 4, 11, 12, 19)
        k.facets([sec(i * 180 / n), sec((i + 1) * 180 / n)], range(6), middle=polar((IN + OUT) / 2, a, -.3), along=u, core=None, mats={2: "hull_brick" if rust else "hull_skin", 3: "hull_iron", 4: "hull_iron", 5: "hull_iron", 0: "hull_iron"},
                 size=(2.2, 1.), busy=.7)
    for a in (28, 66, 128, 152):
        f = Frame(polar(OUT - .7, a, .545), (-sin(radians(a)), cos(radians(a)), 0), (0, 0, 1))
        k.pod(f, 0, 0, .42, .30, .09, .03, "hull_iron", .06)
    for a, c in ((20, "lamp_green"), (58, "lamp_amber"), (104, "lamp_red"), (140, "lamp_green")):
        k.lamp(Frame(polar(OUT, a, -.3), (-sin(radians(a)), cos(radians(a)), 0), (cos(radians(a)), sin(radians(a)), 0)), 0, 0, .18, .08, .02, c)
    # Trench floor with alternating clamps, ribs and lines.
    floor = [(polar(r, a, .02)[0], polar(r, a, 0)[1]) for r, seq in ((IN + .02, range(0, 181, 10)),) for a in seq]
    k.slab([(CX - IN - .02, 0)] + floor[:-1], -1.15, .0, .02, "black", skip=(0,), size=(9, 9), busy=0, belly=False, name="Floor")
    for i in range(36):
        a = (i + .5) * 5
        t = vec(-sin(radians(a)), cos(radians(a)), 0)
        f = Frame(polar((IN + DISC) / 2, a, -.0), t, (0, 0, 1))
        if i % 4 == 3:
            k.pod(f, 0, 0, .40, .56, .46, .05, "hull_iron", .07)
            k.pod(f.moved(0, 0, .46), 0, 0, .2, .3, .04, .012, "gun", .03, far=False)
        elif i % 2:
            k.pod(f, 0, 0, .30, .50, .30, .03, "gun", .05)
        else:
            for d in (-.11, 0, .11):
                k.pod(f, d, 0, .06, .54, .34, .015, "steel" if d else "dark", .01, far=False)
    for r, z in ((DISC + .12, .22), (IN - .10, .20)):
        k.tube([polar(r, a, z) for a in range(0, 181, 9)], .045, "pipe", "Line", 8, .1)
    # Inner disc.
    plan = [(CX - DISC, 0)] + [tuple(polar(DISC, a, 0)[:2]) for a in range(0, 180, 9)]
    k.slab(plan, -1.5, .78, .13, skip=(0,), size=(2.0, 1.3), under="hull_iron", name="Disc", tints=RUST, decals=(
        ("field", 2.3, 3.0, .9, .6, "shade"), ("hatch", 3.5, 1.4, .7, .6, .07), ("slots", -2.0, 3.3, 4, .3, .14), ("print", 1.6, 2.7, .5, .08), ("mark", 3.9, .9, .1, .2, "amber")))
    f = Frame((0, 0, .78), (1, 0, 0), (0, 0, 1))
    for a, w in ((92, 1.9), (8, 1.1)):
        g = Frame(polar(DISC - .32, a, .78), (-sin(radians(a)), cos(radians(a)), 0), (0, 0, 1))
        k.pod(g, 0, 0, w, .52, .10, .03, "hull_skin", .05)
        k.vent(g.moved(0, 0, .10), 0, 0, w - .2, .34, 13 if w > 1.5 else 8)
    # Side blisters on the disc.
    k.slab([(-.55, 2.62), (1.75, 2.62), (2.15, 2.95), (1.75, 3.55), (-.45, 3.55), (-.95, 2.95)], .7, 1.22, .20, "hull_skin", size=(1.3, .8), belly=False, name="Blister", tints=RUST, decals=(("hatch", .7, 3.05, 1.1, .42, .06),))
    k.plate(f.moved(-1.72, 2.95), rect(0, 0, .78, .70), .019, .003, "hull_skin", "Flag", unique=True, flag=True)
    k.lamp(f, -2.75, 2.72, .08, .2, .02, "lamp_green")
    k.lamp(f, 3.2, 2.5, .12, .12, .02, "lamp_amber")


def house(k):
    k.prefix = "House_"
    k.core(HOUSE, -3.05, 4.4, .07)
    k.cover(HOUSE, -3.1, 4.6, 0., .62, size=(1.7, 1.1), tints=RUST, decals=(
        ("hatch", -.9, .09, 1.1, .9, .2), ("field", .9, .07, .45, .6, "slate"), ("slots", -.2, .19, 7, .6, .12), ("hatch", -.4, .345, .45, .3, .04), ("hatch", -1.9, .345, .35, .3, .04), ("slots", -2.3, .22, 6, .5, .12),
        ("mark", 3.0, .10, .16, .16, "dark"), ("mark", 2.8, .22, .16, .16, "dark"), ("mark", 1.3, .345, .14, .2, "amber")))
    f, top = HOUSE.frame(1.6, .06, .012), HOUSE.frame(1.6, .0, .012)
    k.vent(Frame((1.62, .36, HOUSE.at(1.62, 0)[2] + .005), (1, 0, 0), (0, 0, 1)), 0, 0, .58, .66, 5, across=False)
    k.vent(HOUSE.frame(1.5, HOUSE.t_of(1.5, y=1.42), .01), 0, 0, .56, .62, 5, across=False)
    k.vent(HOUSE.frame(1.1, .36, .01), 0, 0, .8, .24, 7)
    # Open cargo well behind the house, with stepped rails.
    sec = lambda x: [(x, 0, 1.38), (x, 1.30, 1.38), (x, 1.46, 2.02), (x, 2.0, 2.02), (x, 2.36, 1.64), (x, 2.36, -.6), (x, 0, -.6)]
    k.facets([sec(-8.5), sec(-3.05)], mats={0: "hull_slate", 5: "hull_iron"}, size=(1.7, 1.), tints=RUST, decals={0: (("hatch", -4.9, .5, 1.3, .8, .1),), 4: (("hatch", -4.6, .8, .5, .5, .06), ("field", -6.1, .8, .24, .36, "amber"), ("slots", -7.4, .8, 4, .3, .3)), 2: (("slots", -7.9, 1.7, 4, .3, .2),)})
    w = Frame((-3.08, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(w, [w.local(HOUSE.at(-3.08, i / 20)) for i in range(11)] + [w.local((0, 0, .6))], "hull_iron", (1, 1), busy=.4)
    k.slab([(-3.9, 0), (-3.05, 0), (-3.05, 1.35), (-3.45, 1.35), (-3.9, .9)], 1.3, 1.9, .08, "hull_skin", skip=(0,), size=(2, 2), belly=False, name="Step", decals=(("slots", -3.5, .6, 4, .2, .5),))
    f = Frame((0, 0, 1.395), (1, 0, 0), (0, 0, 1))
    k.vent(f, -6.6, 1.0, .5, .3, 5)
    k.vent(f, -4.35, 1.0, .5, .3, 5)
    k.pod(f, -7.5, .45, .8, .9, .06, .02, "hull_iron", .08)
    r = Frame((0, 1.73, 2.02), (1, 0, 0), (0, 0, 1))
    for x in (-8.05, -3.5):
        k.pod(r, x, 0, .5, .40, .05, .016, "hull_skin", .05)
    k.pod(r, -5.7, 0, .24, .18, .05, .016, "hull_iron", .03)
    g = Frame((-8.5, 0, 0), (0, 1, 0), (-1, 0, 0))
    k.panel(g, [g.local(p) for p in sec(-8.5)], "hull_iron", (1., .8))
    k.vent(g, .75, .5, 1.0, 1.0, 8)
    k.lamp(g, 1.9, 1.5, .16, .1, .02, "lamp_red")


def cabin(k):
    k.prefix = "Cabin_"
    k.core(CABIN, 5.05, 11.3, .05)
    k.cover(CABIN, 5.0, 11.35, 0., .55, size=(1.4, .95), tints=RUST, decals=(("hatch", 6.0, .44, .7, .4, .06), ("slots", 10.1, .15, 4, .24, .1), ("field", 9.9, .38, .3, .2, "amber"), ("print", 5.9, .06, .3, .1)))
    k.cover(CABIN, 5.0, 11.35, .55, 1., "hull_iron", (1.5, 1.), name="Belly", decals=(("slots", 7.2, .86, 9, 1.1, .6),))
    f = Frame((11.35, 0, -.14), (0, 1, 0), (1, 0, 0))
    k.panel(f, [f.local(CABIN.at(11.35, i / 12)) for i in range(13)], "gun", (2, 2), busy=0)
    k.lathe((11.2, 0, -.14), (1, 0, 0), [(0, 0), (0, .24), (.2, .24), (.27, .18), (.30, .08), (.30, 0)], "steel", "Radome", 24)
    on = lambda x, y, h: vec(x, y, CABIN.at(x, CABIN.t_of(x, y=y))[2] + h)
    nodes = {"a0": on(6.55, 0, .05), "a1": on(6.55, .62, .05), "b1": on(6.95, 1.12, .03), "c1": on(8.15, 1.18, .03), "d1": on(9.45, .80, .03), "d0": on(9.62, 0, .03),
             "m0": on(7.35, 0, .17), "m1": on(7.45, .58, .16), "n1": on(8.45, .62, .16), "n0": on(8.75, 0, .15)}
    k.canopy(nodes, [("a0", "a1", "m1", "m0"), ("a1", "b1", "c1", "m1"), ("m1", "c1", "n1"), ("m0", "m1", "n1", "n0"), ("n1", "c1", "d1"), ("n0", "n1", "d1", "d0")], vec(8., 0, 0), .065, h=.03)
    k.vent(CABIN.frame(5.75, .20, .01), 0, 0, .5, .24, 5)
    k.vent(CABIN.frame(5.75, .33, .01), 0, 0, .5, .22, 5)
    k.hatch(CABIN.frame(6.7, .41, .012), 0, 0, .5, .36)
    for x, t, c in ((9.3, .30, "lamp_green"), (10.0, .33, "lamp_green"), (9.7, .22, "lamp_green"), (6.2, .25, "lamp_amber"), (5.5, .44, "lamp_red")):
        k.lamp(CABIN.frame(x, t, .012), 0, 0, .16, .07, .01, c)
    # Chin equipment beside the cabin.
    k.lathe((7.4, 1.52, -.62), (1, 0, 0), [(0, 0), (0, .14), (.1, .19), (1.1, .19), (1.15, .14), (1.5, .14), (1.52, .08), (1.52, 0)], "hull_iron", "Probe", 18)
    # Neck fairing ties the cabin into the ring.
    k.slab([(4.3, 1.2), (5.6, 1.5), (5.6, 2.1), (4.7, 3.3), (4.1, 3.3)], -1.05, .5, .18, "hull_iron", size=(1.2, .8), name="Cheek")


def drives(k):
    k.prefix = "Drive_"
    y, z = DRIVE
    ax = (1, 0, 0)
    k.fluted((-11.5, y, z), .84, .9, petals=20, n=48, bands=())
    k.lathe((-9.7, y, z), ax, [(0, 0), (0, .95), (.1, 1.0), (.5, 1.0), (.55, .86), (1.0, .86), (1.05, .95), (1.25, .95), (1.3, .88), (2.4, .88), (2.45, .96), (2.7, .96), (2.75, .88), (4.9, .88), (4.9, 0)], "hull_iron", "Nacelle", 44)
    for x in (-8.2, -7.5, -6.6):
        k.lathe((x, y, z), ax, [(0, .86), (0, .97), (.02, .985), (.16, .985), (.18, .97), (.18, .86)], "hull_bronze", "Hoop", 44, closed=True)
    # Blue hood folded over the nozzle root.
    sec = lambda x, r: [(x, y + r * cos(radians(a)), z + r * sin(radians(a))) for a in (200, 155, 118, 62, 25, -20)]
    k.facets([sec(-10.75, 1.10), sec(-9.25, 1.14)], range(5), middle=vec(-10, y, z), mat="hull_cobalt", core="gun", closed=False, h=.05, c=.02, base=.05, size=(1.0, .8))
    for a, c in ((62, "lamp_green"), (118, "lamp_red")):
        r = vec(0, cos(radians(a - 15)), sin(radians(a - 15)))
        k.lamp(Frame(vec(-9.8, y, z) + r * 1.16, ax, r), 0, 0, .2, .08, .04, c)
    for a in (30, 90, 150):
        r = vec(0, cos(radians(a)), sin(radians(a)))
        k.rod(vec(-9.3, y, z) + r * .98, vec(-8.3, y, z) + r * .98, .07, "chrome", "Ram", 12)


def gimbal(k):
    k.prefix = "Pod_"
    y, z = GUN
    k.slab([(-3.3, 5.3), (-.2, 5.6), (-.35, 7.1), (-2.9, 7.1)], -.95, .0, .14, "hull_slate", size=(1.2, .8), name="Arm", tints=RUST)
    for x in (-2.5, -1.0):
        k.pod(Frame((x, 6.5, 0), (1, 0, 0), (0, 0, 1)), 0, 0, .5, .5, .12, .04, "hull_iron", .08)
    sec = lambda x, s=1.: [(x, y + a * s, z + b * s) for a, b in ((-.72, .42), (-.42, .74), (.42, .74), (.74, .42), (.74, -.42), (.42, -.74), (-.42, -.74), (-.72, -.42))]
    rows = [sec(-4.2, .92), sec(-3.9), sec(1.5), sec(1.9, .88)]
    k.facets(rows[1:3], closed=True, middle=vec(-1, y, z), mat="hull_cobalt", size=(1.8, .8), core="gun", decals={1: (("hatch", -2.9, y, 1.0, .5, .08), ("print", .6, y, .4, .08))})
    for a, b in (rows[:2], rows[2:]):
        k.facets([a, b], closed=True, middle=vec(-1, y, z), mat="hull_cobalt", size=(3, 3), busy=0, core="gun")
    for row, s in ((rows[0], -1), (rows[-1], 1)):
        g = Frame((row[0][0], y, z), (0, 1, 0), (s, 0, 0))
        k.panel(g, [g.local(p) for p in row], "hull_iron", (2, 2), busy=.4)
    for i in range(6):
        x = -3.5 + i * .82
        r = [[(x + d, y + a, z + b) for a, b in ((.36, .80), (.47, .80), (.80, .47), (.80, -.2))] for d in (0, .36)]
        k.facets(r, (0, 1, 2), middle=vec(-1, y, z), mat="hull_cobalt", core=None, h=.03, c=.012, base=.10, size=(3, 3), busy=0)
    k.lathe((1.7, y, z), (1, 0, 0), [(0, 0), (0, .50), (.22, .50), (.26, .44), (.44, .44), (.48, .36), (.48, .28), (.2, .26), (.2, 0)], "hull_iron", "Muzzle", 32)
    k.lathe((1.95, y, z), (1, 0, 0), [(0, 0), (0, .22), (.05, .16), (.07, 0)], "lamp_blue", "Emitter", 20)
    f = Frame((0, y, z + .74), (1, 0, 0), (0, 0, 1))
    k.lamp(f, 1.1, -.2, .24, .08, .02, "lamp_green")
    k.lamp(Frame((1.1, y + .74, z), (1, 0, 0), (0, 1, 0)), 0, 0, .2, .08, .02, "lamp_red")


def build():
    k = Kit(seed=2305, g=1.45, tints=RUST)
    for section in (ring, house, cabin, drives, gimbal):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Outboard_L", (-11.58, *DRIVE), 180.), ("Engine_Outboard_R", (-11.58, -DRIVE[0], DRIVE[1]), 180.), ("Weapon_Gimbal_L", (2.2, *GUN), 0.), ("Weapon_Gimbal_R", (2.2, -GUN[0], GUN[1]), 0.))
COLLISION = (((-5.6, -6.1, -1.4), (6.7, 6.1, .8), 1.8), ((-11.4, -3.4, -1.7), (-4.5, 3.4, 2.), .6), ((4.5, -1.9, -1.1), (11.4, 1.9, 1.), .5), ((-4.2, -8.4, -1.3), (2.1, 8.4, .2), .3))
LIVERY = {"soot": ((-9.6, -11.2, .5, .5, .2),), "rust": .45}
SHOTS = {"concept": ((1.2, -6.5, 31.), (0, -.2, 0), 40), "nose": ((16., -7., 8.5), (6., 0, 0), 42), "tail": ((-17., 8., 8.), (-6., 1.6, 0), 42), "deck": ((-4., 11., 11.), (.6, 1.5, .5), 42)}
