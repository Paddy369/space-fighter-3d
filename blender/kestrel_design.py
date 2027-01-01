"""Terran Kestrel: a bullet-nosed interceptor between two sponsons and floating shield wings.

Port half in metres, +X forward, +Z up. The spinal gun sits in the nose at Z -.15 and
the two drives hang from a tail crossbar at Y 1.47, which the game sockets depend on.
"""

from hardsurface import Body, Frame, Kit, bulkhead, ccw, clip, facet, flat, ngon, plating, rect, rounded, vec, wall

CALM = {"hull": 9, "hull_light": 4, "hull_dark": 2}
MIXED = {"hull": 7, "hull_light": 3, "hull_dark": 3, "hull_navy": 1}
DARK = {"gun": 5, "dark": 3}
TAN = {"hull_tan": 1}
RUST = {"hull_rust": 1}
DRIVE_Y, DRIVE_Z = 1.47, .16

NOSE = Body({-.5: (1.22, 1.12, -1.02, -.02, 2.8, 2.8), .7: (1.56, 1.24, -1.14, -.05, 2.35, 2.4), 2.: (1.72, 1.22, -1.2, -.1, 2.1, 2.2),
             3.6: (1.50, 1.0, -1.1, -.12, 2., 2.1), 5.2: (1.16, .68, -.92, -.14, 2., 2.), 6.3: (.74, .37, -.69, -.15, 2., 2.),
             6.86: (.38, .20, -.50, -.15, 2., 2.)})
WING = Body({-2.05: (1.25, .42, -.42, 0, 2.3, 2.3), -1.: (1.75, .52, -.5, 0, 2.3, 2.3), .5: (2.14, .56, -.55, 0, 2.3, 2.3),
             1.8: (1.95, .54, -.53, 0, 2.2, 2.2), 2.9: (1.38, .45, -.44, 0, 2.1, 2.1), 3.55: (.80, .32, -.31, 0, 2., 2.),
             3.97: (.13, .12, -.12, 0, 2., 2.)}, y=3.2)


def nose(k):
    k.prefix = "Nose_"
    k.core(NOSE, -.5, 6.84, .03)
    edge = NOSE.t_of(3., y=.92)
    well = (2.3, 4.72, 0., edge)
    k.skin(NOSE, (-.1, 1.15, 2.3, 4.75), (0., .30, .56, 1.), size=(1.5, 1.15), mats=CALM, holes=(well,), h=.05)
    k.skin(NOSE, (4.78, 6.0), (0., .38, .62, 1.), size=(1.4, 1.1), mats=CALM, h=.05)
    k.skin(NOSE, (6.03, 6.8), (0., .5, 1.), size=(2, 2), mats={"hull_light": 1}, h=.05)
    # Spinal gun set into a turned steel nose ring.
    k.lathe((6.74, 0, -.15), (1, 0, 0), [(0, 0), (0, .33), (.05, .37), (.12, .35), (.19, .27), (.26, .19), (.26, .135), (.2, .12), (.06, .11), (.06, 0)],
            "gun", "Muzzle", 36)
    k.lathe((6.8, 0, -.15), (1, 0, 0), [(0, 0), (0, .105), (.03, .09), (.05, 0)], "lamp_blue", "Emitter", 20)
    # Cockpit bed and canopy.
    k.core(NOSE, 2.25, 4.76, -.005, "black", "Well")
    nodes = {"R0": (2.28, 0, 1.25), "R1": (2.28, .56, 1.17), "T0": (2.72, 0, 1.56), "T1": (2.72, .44, 1.51), "U0": (3.72, 0, 1.42), "U1": (3.68, .44, 1.36),
             "F0": (4.78, 0, .80), "F1": (4.66, .46, .78), "S0": (2.46, 1.0, .96), "S1": (3.82, .90, .74)}
    k.glaze(nodes, (("T0", "T1", "U1", "U0"), ("U0", "U1", "F1", "F0"), ("T1", "S0", "S1", "U1"), ("U1", "S1", "F1")),
            (("T0", "T1"), ("U0", "U1"), ("T1", "U1"), ("U1", "F1"), ("U1", "S1"), ("T1", "S0"), ("S0", "S1"), ("S1", "F1"), ("F1", "F0"),
             ("R1", "T1"), ("R1", "S0"), ("T0", "U0"), ("U0", "F0")), vec(3.4, 0, .5), .046, ribs=((("T1", "S0"), ("U1", "S1")),))
    for names in (("R0", "R1", "T1", "T0"), ("R1", "S0", "T1")):
        f, poly = facet([nodes[n] for n in names], vec(3.4, 0, .5))
        k.armour(f, poly, (1, 1), h=.035, mats={"gun": 1, "hull_dark": 1}, notch=0.)
    k.tube(((2.2, -.02, 1.24), (2.2, .6, 1.13), (2.4, 1.08, .92), (3.84, .99, .68), (4.72, .54, .72), (4.88, -.02, .74)), .085, "hull_dark", "Coaming", 10,
           .22, density=1.)
    # Surface fittings follow the skin.
    for x, t, w, h in ((1.75, .16, .42, .2), (.9, .43, .46, .2), (5.35, .44, .3, .13)):
        k.pod(NOSE.frame(x, t, .03), 0, 0, w, h, .06, .014, "hull_dark", .05)
    for x, t, c in ((.3, .40, "lamp_green"), (5.6, .30, "lamp_green"), (4.9, .45, "lamp_amber"), (2.0, .47, "lamp_red")):
        k.lamp(NOSE.frame(x, t), 0, 0, .1, .05, .055, c)
    k.hatch(NOSE.frame(.55, .13, -.01), 0, 0, .66, .5, r=.08, mat="hull_light")
    k.shell(NOSE, 1.3, 1.78, .31, .40, .066, mat="hull_green", name="Panel", density=1.)
    # Ventral sensor fairing and louvres.
    k.vent(NOSE.frame(3.3, .82, .045), 0, 0, .7, .34, 6)
    k.vent(NOSE.frame(1.1, .80, .045), 0, 0, .6, .36, 5)
    k.lathe(NOSE.at(4.3, 1., -.05) + vec(0, 0, 0), (0, 0, -1), [(0, 0), (0, .3), (.1, .3), (.14, .24), (.2, .2), (.26, .1), (.27, 0)], "gun", "Ventral", 24)


def block(k):
    """Main reactor deck behind the nose with a ribbed waist joint."""
    k.prefix = "Deck_"
    sec = lambda x, g=0.: [(x, 0, 1.24 + g), (x, .84 + g, 1.24 + g), (x, 1.16 + g, .92 + g), (x, 1.16 + g, -.9 - g), (x, .8 + g, -1.2 - g), (x, 0, -1.2 - g)]
    rows = [sec(-3.2), sec(-.42)]
    plating(k, rows, edges=(1, 2, 3), size=(1.5, 1.), h=.06, mats=MIXED)
    f, poly = flat(-3.2, -.42, 0, .84, 1.24)
    u = lambda x: x - f.o[0]
    v = lambda y: (vec(0, y, 1.24) - vec(0, f.o[1], 1.24)) @ f.v
    k.armour(f, poly, (1.35, .84), h=.065, mats=MIXED, holes=[rect(u(-1.1), v(.42), .9, .66), rect(u(-2.55), v(.42), .62, .5)])
    k.hatch(f, u(-1.1), v(.42), .78, .54, r=.09, mat="hull_light")
    k.vent(f, u(-2.55), v(.42), .5, .38, 5)
    for x, y in ((-3.0, .74), (-.6, .74)):
        k.lamp(f, u(x), v(y), .1, .06, .07, "lamp_blue")
    k.pod(f, u(-1.82), v(.62), .34, .16, .12, .02, "hull_dark", .05)
    g, poly = flat(-3.2, -.42, 0, .8, -1.2, -1)
    k.armour(g, poly, (1.3, .9), h=.06, mats={"hull_dark": 3, "hull": 2, "gun": 2}, holes=[rect(0, 0, 1.2, .6)])
    k.hatch(g, 0, 0, 1.08, .48, r=.08, mat="hull_dark")
    # Waist: dark spine with hoops, where nose and deck meet.
    for i in range(4):
        x = -.40 + i * .13
        rows = [[(x + dx, y * s, z * s) for _, y, z in sec(0, -.06)] for dx, s in ((0, .95), (.02, 1.), (.07, 1.), (.09, .95))]
        k.loft(rows, "gun" if i % 2 else "dark", "Waist", closed=False, density=.7)
    # Tapered transition toward the tail boom.
    tail = [[(x, 0, t), (x, w - .3, t), (x, w, t - .3), (x, w, -t + .3), (x, w - .3, -t), (x, 0, -t)] for x, w, t in
            ((-4.35, .62, .62), (-3.42, 2.2, .78))]
    fine = [[tuple(vec(a) + (vec(b) - vec(a)) * (i / 8)) for a, b in zip(*tail)] for i in range(9)]
    k.loft(fine, "under", "Tail", closed=False)
    for i in range(5):
        from_, to = tail[0], tail[1]
        f, poly = facet((from_[i], to[i], to[i + 1], from_[i + 1]), vec(-3.9, 0, 0))
        k.armour(f, poly, (1.2, 1.), h=.05, mats=CALM if i != 4 else {"hull_dark": 1, "gun": 1}, notch=.1)
    k.box((-3.44, 0, -.74), (-3.16, 2.35, .74), .0, "gun", "Collar")
    for i in range(3):
        k.tube(((-3.3, .1 + .0 * i, .86 + i * .11), (-3.3, 1.0, .86 + i * .11), (-3.3, 1.3 + i * .05, .5)), .045, "copper" if i == 1 else "pipe", "Loop", 10, .2)
    k.lamp(Frame((-3.9, 1.52, .0), (.5, .85, 0), (-.85, .5, 0)), 0, 0, .12, .07, .06, "lamp_amber")


def sponson(k):
    """Long side hulls carrying vents, hinge clamps and the service flag."""
    k.prefix = "Sponson_"
    x0, x1 = -3.15, 4.35
    sec = lambda x, g=0.: [(x, 1.2, .78 + g), (x, 2.35 + g, .78 + g), (x, 2.72 + g, .42 + g), (x, 2.72 + g, -.5 - g), (x, 2.35 + g, -.86 - g), (x, 1.2, -.86 - g)]
    rows = [sec(x0), sec(x1)]
    k.loft(rows, "under", "Core")
    mid = vec(.6, 1.9, 0)
    for a, b in ((x0, -.72), (-.66, 1.56), (1.62, x1)):
        for i in (1, 2, 3, 4):
            f, poly = facet((sec(a)[i], sec(b)[i], sec(b)[i + 1], sec(a)[i + 1]), mid)
            hole = ()
            if i == 2 and a > 1:
                hole = [rect(-.2, 0, 1.0, .5)]
            k.armour(f, poly, (1.6, 1.), h=.055, mats=CALM if i < 4 else {"hull": 2, "hull_dark": 3, "gun": 1}, holes=hole, notch=.1)
            if hole:
                k.vent(f, -.2, 0, .86, .36, 7)
    f, poly = flat(x0, x1, 1.2, 2.35, .78)
    u = lambda x: x - f.o[0]
    k.armour(f, poly, (1.6, .8), h=.06, mats=CALM, holes=[rect(u(2.35), 0, 1.26, .46), rect(u(-1.02), 0, .96, .86), rect(u(3.72), 0, .6, .5), rect(u(.35), .1, .94, 1.3)])
    k.vent(f, u(2.35), 0, 1.12, .32, 10)
    k.plate(f.moved(u(-1.02)), rect(0, 0, .9, .8), .06, .01, "hull_light", "Flag", unique=True, flag=True)
    # Sensor eye at the front.
    g = f.moved(u(3.72))
    k.pod(g, 0, 0, .54, .44, .09, .02, "gun", .07)
    k.ring(g.moved(0, 0, .09), ngon(0, 0, .17, 16), ngon(0, 0, .115, 16), .05, .01, "steel", "Eye", far=True)
    k.plate(g.moved(0, 0, .09), ngon(0, 0, .117, 16), .02, .005, "glass", "EyeGlass")
    for x, y, w, h in ((-2.55, .25, .2, .42), (-2.0, -.3, .2, .42), (1.4, -.3, .2, .44), (-2.95, -.25, .18, .3)):
        k.pod(f, u(x), y, w, h, .12, .025, "hull_dark", .06)
        k.pod(f.moved(u(x), y, .12), 0, .08, w * .5, .08, .012, .004, "black", .01, far=False)
    for x, y, c in ((-2.55, -.28, "lamp_green"), (3.16, .0, "lamp_green"), (4.1, .42, "lamp_amber")):
        k.lamp(f, u(x), y, .09, .16, .07, c)
    # Hinge clamp wraps the shoulder.
    for i, (a, b) in enumerate(((1, 2), (2, 3))):
        g, poly = facet((sec(-.12)[a], sec(.82)[a], sec(.82)[b], sec(-.12)[b]), mid)
        k.plate(g, poly, .15, .03, "gun", "Clamp")
        k.bolts(g, poly, .1, z=.15, r=.035)
    g, poly = flat(-.12, .82, 1.42, 2.36, .78)
    k.plate(g, poly, .16, .03, "gun", "Clamp")
    k.pod(g, 0, 0, .6, .5, .2, .02, "dark", .08)
    k.bolts(g, poly, .1, z=.16, r=.035)
    # Blue strap toward the tail.
    for a, b in ((1, 2), (2, 3), (3, 4)):
        g, poly = facet((sec(-2.42)[a], sec(-2.16)[a], sec(-2.16)[b], sec(-2.42)[b]), mid)
        k.plate(g, poly, .085, .012, "hull_navy", "Strap")
    # Front bulkhead: recoil buffers and twin sensor tubes.
    g = bulkhead(k, sec(x1), 1, size=(.8, .8), h=.05, mats=DARK, margin=.05, notch=.2)
    for dy, dz in ((-.28, .22), (.32, .22), (.0, -.34)):
        k.lathe(g.at(dy, dz, .03), (1, 0, 0), [(0, 0), (0, .17), (.08, .17), (.1, .14), (.2, .14), (.22, .16), (.28, .16), (.28, .11), (.16, .1), (.16, 0)], "steel", "Buffer", 20)
    g = bulkhead(k, sec(x0), -1, size=(.8, .8), h=.05, mats=DARK, margin=.05, notch=.2)
    k.vent(g, .05, 0, .8, .5, 7, z=.07)
    g, _ = flat(x0, x1, 1.2, 2.35, -.86, -1)
    k.hatch(g, .9, 0, 1.3, .7, z=.05, r=.1, mat="hull_dark")
    k.clutter(g.moved(-1.1, 0, .05), rect(0, 0, 1.5, .8), 9)


def wing(k):
    """Cream shield wing with a rust leading edge, carried on two hinge struts."""
    k.prefix = "Wing_"
    k.core(WING, -2.02, 3.94, .03, half=True)
    block_ = (-.42, 1.22, .32, .68)
    k.skin(WING, (-2.03, -.42, 1.22, 3.1), (.0, .30, .5, .70, 1.), size=(1.7, 1.1), mats=TAN, holes=(block_, (1.22, 4, .36, .64)), h=.05)
    k.skin(WING, (1.22, 2.4, 3.42, 3.94), (.36, .64), size=(3, 3), mats=RUST, h=.065)
    k.skin(WING, (3.1, 3.94), (.0, .36), size=(2, 2), mats=TAN, h=.05)
    k.skin(WING, (3.1, 3.94), (.64, 1.), size=(2, 2), mats=TAN, h=.05)
    for a, b in ((-.42, .16), (.64, 1.22)):
        k.shell(WING, a, b, .28, .72, .13, .03, mat="hull_rust", name="Armour")
    k.shell(WING, .16, .64, .30, .70, .05, .02, mat="black", name="Louvres")
    for i in range(4):
        k.shell(WING, .2 + i * .11, .26 + i * .11, .31, .69, .10, .012, mat="gun", name="Rib")
    # Rear face of the wing.
    row = [WING.at(-2.04, t, -.01) for t in [i / 10 for i in range(11)]]
    g = bulkhead(k, row, -1, size=(.9, .8), h=.05, mats={"hull_dark": 2, "gun": 2}, margin=.05, notch=0.)
    k.vent(g, 0, 0, .6, .3, 6, z=.07)
    bulkhead(k, [WING.at(3.94, t) for t in [i / 8 for i in range(9)]], 1, size=(2, 2), h=.05, mats=RUST, margin=.0, notch=0.)
    # Underside doors and top service boxes.
    for x, t, w, h, mat in ((-1.35, .20, .44, .24, "hull_rust"), (1.55, .16, .16, .36, "hull_dark"), (-1.2, .82, .7, .4, "hull_dark"), (1.6, .84, .6, .34, "hull_dark")):
        k.pod(WING.frame(x, t, .03), 0, 0, w, h, .07, .02, mat, .05)
    k.lamp(WING.frame(2.3, .30), 0, 0, .1, .08, .07, "lamp_amber")
    k.lamp(WING.frame(-1.9, .5), 0, 0, .1, .07, .05, "lamp_red")
    # Inner face: recessed rib structure.
    f = Frame((.3, 3.2, 0), (1, 0, 0), (0, -1, 0))
    outline = ccw([(u, v) for u, v in ((-2.25, .34), (1.9, .44), (2.9, .32), (3.4, .16), (3.4, -.16), (2.9, -.32), (1.9, -.44), (-2.25, -.34))])
    k.armour(f, outline, (1., .5), h=.04, mats=DARK, notch=.15)
    k.clutter(f.moved(0, 0, .04), rect(-.3, 0, 3.6, .5), 16)
    for a in (-.55, 1.55):
        # Strut pair, clevis and saddle straps over the wing root.
        k.box((a - .26, 2.6, -.2), (a + .26, 3.24, .2), .05, "gun", "Strut", cut=.05)
        for dx in (-.17, 0, .17):
            k.rod((a + dx, 2.66, .25), (a + dx, 3.22, .25), .05, "chrome" if dx else "dark", "Ram", 12)
        k.box((a - .32, 2.98, -.3), (a + .32, 3.16, .34), .04, "dark", "Clevis", cut=.06)
        g = WING.frame(a, .07, .03)
        k.pod(g, 0, .05, .3, .44, .1, .025, "hull_dark", .07)
        k.pod(g.moved(0, .08, .1), 0, 0, .14, .2, .012, .004, "black", .02, far=False)


def tail(k):
    """Neck beam, crossbar and the two hung drives."""
    k.prefix = "Tail_"
    k.box((-5.1, 0, -.34), (-4.2, .5, .5), .0, "under", "Neck")
    for z, up in ((.5, 1), (-.34, -1)):
        f, poly = flat(-5.1, -4.2, 0, .5, z, up)
        k.armour(f, poly, (.9, .6), h=.06, mats=CALM if up > 0 else DARK, notch=0.)
    f, poly = wall(-5.1, -4.2, -.34, .5, .5)
    k.armour(f, poly, (.9, .9), h=.06, mats=CALM, notch=.2)
    k.piston((-4.1, .78, -.15), (-5.0, .78, -.02), .1)
    plan = [(-6.45, 0), (-6.45, 1.95), (-6.2, 2.35), (-5.25, 2.35), (-4.72, 1.9), (-4.72, .9), (-4.95, .55), (-4.95, 0)]
    lo, hi = -.18, .42
    bar = [[(x, y, z) for x, y in plan] for z in (lo, hi)]
    k.loft(bar, "under", "Crossbar", closed=False)
    for z, up in ((hi, 1), (lo, -1)):
        f = Frame((-5.6, 1.1, z), (1, 0, 0), (0, 0, up))
        k.armour(f, ccw([f.local((x, y, z)) for x, y in plan]), (1.1, 1.), h=.05, mats={"hull_dark": 4, "gun": 3}, holes=[rect(f.local((-5.5, DRIVE_Y, z))[0], f.local((-5.5, DRIVE_Y, z))[1], 1.9, .62)])
        k.vent(f, *f.local((-6.0, .55, z)), .5, .5, 5, z=.07)
    for i, (a, b) in enumerate(zip(plan, plan[1:])):
        f, poly = facet(((*a, lo), (*b, lo), (*b, hi), (*a, hi)), vec(-5.6, .8, .1))
        k.armour(f, poly, (1.2, .7), h=.045, mats={"hull_dark": 3, "gun": 2}, notch=0.)
    f = Frame((-5.3, 0.28, hi), (1, 0, 0), (0, 0, 1))
    k.pod(f, 0, 0, .8, .4, .14, .03, "hull", .08)
    o = vec(-7., DRIVE_Y, DRIVE_Z)
    k.turbine(o, .40, .78, 1.6, 3)
    k.lamp(Frame((-5.0, 2.16, .42), (1, 0, 0), (0, 0, 1)), 0, -.1, .1, .07, .05, "lamp_red")


def markings(k):
    k.prefix = "Mark_"
    f = Frame((-1.9, 2.77, -.05), (1, 0, 0), (0, 1, 0))
    k.plate(f, rounded(0, 0, 1.0, .32, .03), .012, .003, "hull_light", "Fleet", unique=True, text="KF-14", ink="dark")
    f, _ = flat(-3.2, -.42, 0, .84, 1.24)
    k.plate(Frame(NOSE.at(.05, .33, .055), (1, 0, 0), NOSE.normal(.05, .33)), rect(0, 0, .5, .16), .012, .003, "hull_light", "Caution", unique=True, text="CAUTION", ink="red", density=1.4)


def build():
    k = Kit(seed=1414)
    for section in (nose, block, sponson, wing, tail, markings):
        section(k)
    return k.finish()


SOCKETS = (("Engine_Main", (-7.08, DRIVE_Y, DRIVE_Z), 180.), ("Engine_Main_R", (-7.08, -DRIVE_Y, DRIVE_Z), 180.), ("Weapon_Spinal", (7.12, 0, -.15), 0.))
COLLISION = (((-4.3, -2.75, -1.2), (6.9, 2.75, 1.5), .6), ((-7., -2.35, -.35), (-4.2, 2.35, .65), .15),
             ((-2., 2.7, -.6), (3.8, 5.4, .6), .3), ((-2., -5.4, -.6), (3.8, -2.7, .6), .3))
LIVERY = {"soot": ((-5.9, -6.8, .9, .6, .25),), "rust": .35,
          "bands": (("Nose", (5.95, 6.06), (-9, 9), (-9, 9), "solar"),)}
SHOTS = {"nose": ((9.5, -4.6, 3.6), (3.4, 0, .4), 42), "tail": ((-10.5, 5.4, 3.2), (-5.4, 1.0, .1), 42), "wing": ((3.5, 9.2, 3.4), (.3, 2.6, .1), 38)}
