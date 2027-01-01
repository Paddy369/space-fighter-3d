"""Terran Dart: a needle interceptor with swept fins and amber afterburner cowls.

Port half in metres, +X forward, +Z up. The main drive is on the centreline and the
cowled drives at Y 2.0. The spinal gun fires from the nose at Z -.25.
"""

from math import cos, sin, tau

from hardsurface import Body, Frame, Kit, bulkhead, ccw, facet, flat, ngon, plating, rect, rounded, vec, wall

CALM = {"hull": 9, "hull_light": 4, "hull_dark": 2}
DARK = {"gun": 5, "dark": 3}
AMBER = {"hull_amber": 1}
NAVY = {"hull_navy": 1}

NOSE = Body({-2.4: (1.05, 1.15, -1.05, 0, 2.5, 2.5), -.6: (1.28, 1.34, -1.12, 0, 2.3, 2.4), 1.: (1.32, 1.2, -1.14, -.04, 2.2, 2.3), 3.: (1.14, .88, -1.04, -.1, 2.1, 2.2),
             5.: (.76, .46, -.82, -.18, 2., 2.), 6.5: (.42, .10, -.56, -.24, 2., 2.), 7.1: (.27, -.02, -.46, -.25, 2., 2.)})
POD = Body({-3.5: (.78, .74, -.78, 0, 2.9, 2.9), -1.5: (.86, .82, -.84, 0, 2.8, 2.8), 1.2: (.80, .72, -.78, -.02, 2.6, 2.6), 3.2: (.56, .46, -.60, -.08, 2.3, 2.3),
            4.4: (.34, .24, -.40, -.08, 2.1, 2.1)}, y=2.28)
COWL = Body({-6.9: (.72, .72, -.72, .07, 2.3, 2.3), -6.2: (.90, .94, -.84, .07, 2.5, 2.5), -4.9: (.98, 1.02, -.92, .07, 2.6, 2.6), -3.95: (.84, .88, -.76, .07, 2.4, 2.4)}, y=2.0)


def nose(k):
    k.prefix = "Nose_"
    k.core(NOSE, -2.4, 7.08, .03)
    well = (.75, 4.35, 0., .22)
    k.skin(NOSE, (-.55, .75, 2.5, 4.35), (0., .30, .56, 1.), size=(1.6, 1.1), mats=CALM, holes=(well,))
    k.skin(NOSE, (4.38, 5.7), (0., .34, .64, 1.), size=(1.6, 1.1), mats=CALM)
    k.skin(NOSE, (5.73, 7.06), (0., .5, 1.), size=(3, 2), mats={"hull_dark": 1}, h=.055)
    # Blue dorsal hood flows from the deck to the cockpit.
    k.skin(NOSE, (-2.35, -.95, .72), (0., .26, .40), size=(1.9, 1.3), mats=NAVY, h=.12, c=.02)
    k.skin(NOSE, (.76, 2.7), (.225, .30), size=(1.1, 1.), mats={"hull_green": 2, "hull_navy": 1}, h=.085)
    k.lathe((6.95, 0, -.25), (1, 0, 0), [(0, 0), (0, .25), (.06, .26), (.16, .24), (.3, .2), (.36, .17), (.55, .15), (.55, .09), (.42, .08), (.42, 0)], "gun", "Muzzle", 28)
    k.lathe((7.35, 0, -.25), (1, 0, 0), [(0, 0), (0, .078), (.04, .05), (.05, 0)], "lamp_blue", "Emitter", 18)
    k.core(NOSE, .72, 4.4, -.004, "black", "Well")
    nodes = {"R0": (.66, 0, 1.36), "R1": (.66, .5, 1.28), "T0": (1.25, 0, 1.72), "T1": (1.25, .42, 1.67), "U0": (2.55, 0, 1.60), "U1": (2.5, .42, 1.53), "F0": (4.4, 0, .64),
             "F1": (4.15, .40, .68), "S0": (.95, .92, 1.0), "S1": (2.65, .86, .76)}
    k.glaze(nodes, (("T0", "T1", "U1", "U0"), ("U0", "U1", "F1", "F0"), ("T1", "S0", "S1", "U1"), ("U1", "S1", "F1")),
            (("T0", "T1"), ("U0", "U1"), ("T1", "U1"), ("U1", "F1"), ("U1", "S1"), ("T1", "S0"), ("S0", "S1"), ("S1", "F1"), ("F1", "F0"), ("R1", "T1"), ("R1", "S0"),
             ("T0", "U0"), ("U0", "F0")), vec(2.2, 0, .5), .046, ribs=((("T1", "S0"), ("U1", "S1")), (("U1", "F1"), ("U0", "F0")), (("T1", "U1"), ("S0", "S1"))))
    for names in (("R0", "R1", "T1", "T0"), ("R1", "S0", "T1")):
        f, poly = facet([nodes[n] for n in names], vec(2.2, 0, .5))
        k.armour(f, poly, (1, 1), h=.035, mats={"hull_navy": 1}, notch=0.)
    k.tube(((.6, -.02, 1.33), (.6, .56, 1.24), (.9, 1.0, .96), (2.66, .95, .70), (4.2, .48, .62), (4.52, -.02, .58)), .075, "gun", "Coaming", 10, .22, density=1.)
    for x, t, c in ((4.9, .38, "lamp_green"), (5.3, .3, "lamp_amber"), (3.4, .5, "lamp_red")):
        k.lamp(NOSE.frame(x, t), 0, 0, .1, .05, .055, c)
    # Recessed sensor pair ahead of the canopy.
    for x, t, rad in ((4.95, .2, .1), (5.35, .44, .075)):
        f = NOSE.frame(x, t, .04)
        k.ring(f, ngon(0, 0, rad * 1.5, 14), ngon(0, 0, rad, 14), .04, .01, "steel", "Sensor", far=True)
        k.plate(f, ngon(0, 0, rad * 1.01, 14), .02, .005, "glass", "SensorGlass")
    k.vent(NOSE.frame(2.0, .80, .045), 0, 0, .9, .34, 8)
    k.hatch(NOSE.frame(3.7, .82, .03), 0, 0, .8, .4, r=.08, z=.05, mat="hull_dark")
    k.lathe(NOSE.at(.2, 1., -.05), (0, 0, -1), [(0, 0), (0, .3), (.1, .3), (.14, .24), (.22, .2), (.28, .1), (.29, 0)], "gun", "Ventral", 24)


def pods(k):
    """Long flank nacelles with dark ram intakes."""
    k.prefix = "Pod_"
    k.core(POD, -3.5, 4.38, .03)
    k.skin(POD, (-3.45, -1.5), (-.25, .12, .36, .62), size=(1.5, 1.), mats=CALM, holes=((-2.95, -2.15, -.10, .12),))
    k.skin(POD, (-1.47, .9), (-.25, .12, .36, .62), size=(1.8, 1.), mats=CALM)
    k.skin(POD, (.93, 2.4, 3.9), (-.35, .0, .34, .66), size=(1.8, 1.), mats=CALM)
    k.skin(POD, (-3.45, -.6, 1.6, 3.9), (.64, .9, 1.25), size=(1.8, 1.), mats={"hull": 3, "hull_dark": 3, "gun": 1})
    k.skin(POD, (.93, 2.4, 3.9), (1.27, 1.65), size=(1.8, 1.), mats=CALM)
    k.skin(POD, (-3.45, -.6, .9), (1.27, 1.73), size=(1.6, 1.), mats=DARK, h=.03)
    k.skin(POD, (3.93, 4.36), (.0, .5, 1., 1.5, 2.), size=(2, 2), mats={"gun": 1}, h=.06)
    o = vec(4.3, 2.28, -.08)
    k.lathe(o, (1, 0, 0), [(0, 0), (0, .32), (.1, .33), (.16, .30), (.16, .24), (.05, .22), (.05, 0)], "steel", "Lip", 28)
    for i in range(3):
        k.box((4.3, 2.06, -.2 + i * .1), (4.43, 2.5, -.16 + i * .1), .005, "dark", "Grille")
    k.vent(POD.frame(-2.55, .01, .0), 0, 0, .66, .30, 6, z=.06)
    for x, t, c in ((-1.0, .2, "lamp_amber"), (1.6, .16, "lamp_green"), (3.4, .25, "lamp_red")):
        k.lamp(POD.frame(x, t), 0, 0, .11, .06, .055, c)
    for x, t, w, h in ((-.5, .05, .44, .2), (.6, .22, .3, .16), (2.5, .1, .4, .14), (-1.9, .4, .5, .26)):
        k.pod(POD.frame(x, t, .03), 0, 0, w, h, .08, .02, "hull_dark", .05)
    # Saddle between pod and fuselage.
    k.box((-3.4, .8, -.7), (1.9, 2.0, .44), .0, "under", "Saddle")
    f, poly = flat(-.9, 1.9, 1.1, 1.7, .44)
    k.clutter(f, poly, 12, z=(.04, .16))
    k.tube(((-.9, 1.52, .62), (.6, 1.5, .6), (1.9, 1.52, .5), (2.6, 1.3, .3)), .055, "copper", "Feed", 10, .2)
    k.tube(((-.9, 1.38, .7), (.5, 1.38, .66), (1.7, 1.42, .52), (2.3, 1.2, .4)), .045, "pipe", "Feed", 10, .2)


def deck(k):
    """Reactor deck behind the hood with cooling stacks and status lights."""
    k.prefix = "Deck_"
    sec = lambda x, w=1.55, t=1.06: [(x, 0, t), (x, w - .3, t), (x, w, t - .32), (x, w, -.8), (x, w - .3, -1.1), (x, 0, -1.1)]
    a, b = -3.7, -.95
    plating(k, [sec(a), sec(b)], edges=(1,), size=(1.4, .8), h=.06, mats=CALM)
    f, poly = flat(a, b, 0, 1.25, 1.06)
    at = lambda x, y: f.local((x, y, 1.06))
    k.armour(f, poly, (1.2, .8), h=.06, mats=CALM, holes=[rect(*at(-1.55, 1.02), 1.0, .44), rect(*at(-3.05, .62), .8, .74)])
    k.vent(f, *at(-1.55, 1.02), .86, .3, 8, z=.1)
    k.pod(f, *at(-3.05, .62), .72, .66, .1, .02, "gun", .1)
    k.vent(f.moved(0, 0, .1), *at(-3.05, .62), .48, .42, 5, z=.05)
    for x, y, c in ((-2.5, 1.08, "lamp_blue"), (-3.5, 1.08, "lamp_red"), (-2.45, .2, "lamp_amber")):
        k.lamp(f, *at(x, y), .2, .07, .07, c)
    g, poly = flat(a, b, 0, 1.25, -1.1, -1)
    k.armour(g, poly, (1.3, .9), h=.06, mats={"hull_dark": 3, "hull": 2, "gun": 1}, holes=[rect(.1, 0, 1.1, .7)])
    k.vent(g, .1, 0, .95, .55, 8)
    g = bulkhead(k, sec(a), -1, size=(.8, .8), h=.05, mats=DARK, margin=.05)


def fins(k):
    """Thin swept wings with blue leading edges and underslung guns."""
    k.prefix = "Fin_"
    plan = [(-2.95, 3.0), (-3.3, 5.72), (-2.75, 5.8), (-.35, 3.95), (.35, 3.0)]
    z0, z1 = .02, .16
    half = .11
    core = []
    for z, s in ((-half, .985), (half, .985)):
        core.append([(-1.8 + (x + 1.8) * s, 4.1 + (y - 4.1) * s, .05 + z) for x, y in plan])
    k.loft(core, "under", "Core")
    for up in (1, -1):
        f = Frame((-1.8, 4.1, .05 + up * half), (1, 0, 0), (0, 0, up))
        loc = lambda p: f.local((*p, 0))
        lead = [(-2.75, 5.8), (-.35, 3.95), (.35, 3.0), (-.05, 3.0), (-.68, 3.82), (-2.95, 5.56)]
        body = [(-2.95, 3.0), (-3.27, 5.54), (-2.98, 5.54), (-.72, 3.82), (-.08, 3.0)]
        k.armour(f, ccw([loc(p) for p in body]), (1.3, 1.1), h=.05, mats=CALM, notch=.1)
        for quad in ((lead[0], lead[1], lead[4], lead[5]), (lead[1], lead[2], lead[3], lead[4])):
            k.armour(f, ccw([loc(p) for p in quad]), (1.9, 1.), h=.06, mats=NAVY, notch=0., margin=.01)
        if up > 0:
            k.pod(f, *loc((-2.2, 3.5)), .7, .3, .11, .025, "hull_dark", .05)
            k.pod(f, *loc((-2.5, 4.6)), .34, .14, .08, .02, "gun", .03)
    for (a, b) in zip(plan, plan[1:]):
        f, poly = facet(((*a, .05 - half), (*b, .05 - half), (*b, .05 + half), (*a, .05 + half)), vec(-1.8, 4.1, .05))
        k.plate(f, [(u * .99, v * .8) for u, v in poly], .025, .008, "hull_navy" if a[0] > -2.8 else "hull_dark", "Edge")
    # Root fairing and hinge drums.
    k.box((-2.9, 2.85, -.24), (-.1, 3.24, .36), .07, "gun", "Root", cut=.1)
    for x in (-2.45, -1.9, -.7):
        k.lathe((x - .18, 3.14, .33), (1, 0, 0), [(0, 0), (0, .12), (.03, .14), (.33, .14), (.36, .12), (.36, 0)], "steel", "Hinge", 18)
    # Gun faired into the leading edge.
    o = vec(-1.5, 4.55, .05)
    k.lathe(o, (1, 0, 0), [(0, 0), (0, .15), (.1, .2), (1.0, .2), (1.1, .15), (1.25, .13), (1.3, .15), (1.5, .15), (1.52, .1), (2.3, .085), (2.32, .12), (2.55, .12),
                           (2.56, .06), (2.4, .05), (2.4, 0)], "gun", "Cannon", 22)
    for x in (-1.25, -.75):
        k.box((x - .07, 4.3, -.12), (x + .07, 4.8, .29), .03, "dark", "Clamp", cut=.04)
    # Wingtip lamps and probe.
    k.lathe((-3.0, 5.78, .05), (-1, 0, 0), [(0, 0), (0, .07), (.5, .05), (1.1, .015), (1.1, 0)], "steel", "Probe", 12)
    k.lathe((-2.95, 5.72, .05), (1, 0, 0), [(0, 0), (0, .09), (.4, .09), (.5, .05), (.5, 0)], "lamp_green", "TipLight", 14)


def engines(k):
    """Central drive trunk between two amber cowls with glowing ram louvres."""
    k.prefix = "Main_"
    k.turbine((-7.5, 0, 0), .66, 1.35, 1.7, 5, 16)
    k.lathe((-4.7, 0, 0), (1, 0, 0), [(0, 0), (0, .62), (.1, .7), (.3, .7), (.34, .6), (.56, .6), (.6, .7), (.85, .7), (.9, .8), (1.05, .8), (1.1, 0)], "dark", "Trunk", 36)
    for i in range(5):
        a = (i + .5) * tau / 10 - tau / 4
        y, z = cos(a), sin(a)
        k.tube(((-5.7, y * .78, z * .78), (-5.1, y * .86, z * .86), (-4.4, y * .86, z * .86), (-3.72, y * .95, z * .9)), .06, ("pipe", "copper", "dark")[i % 3], "Feed", 10, .2)
    k.prefix = "Cowl_"
    y, z = 2.0, .07
    k.core(COWL, -6.88, -3.97, .06)
    k.skin(COWL, (-6.86, -6.1, -4.75), (-.45, .0, .45, .90, 1.30), size=(1.5, 1.4), mats=AMBER, h=.08, c=.02, keep=.5)
    k.skin(COWL, (-4.72, -4.0), (-.45, .16), size=(2, 2), mats=AMBER, h=.08, c=.02)
    k.skin(COWL, (-6.86, -5.4, -4.0), (1.32, 1.53), size=(1.4, 1.), mats=DARK, h=.03)
    # Scarlet slots open along the outer forward shoulder.
    k.shell(COWL, -4.72, -4.0, .18, .98, .0, .0, mat="laser", name="Ember", base=.03)
    for i in range(7):
        t = .2 + i * .125
        k.shell(COWL, -4.72, -3.98, t - .03, t + .03, .09, .02, mat="gun", name="Vane", gap=.01)
    k.shell(COWL, -4.78, -4.66, .16, 1.0, .10, .02, mat="hull_amber", name="Lip")
    k.shell(COWL, -4.72, -4.0, 1.0, 1.30, .08, .02, mat="hull_amber", name="Chin")
    k.shell(COWL, -5.6, -5.38, -.35, .9, .095, .01, mat="hull_red", name="Stripe")
    k.pod(COWL.frame(-6.3, .25, .06), 0, 0, .36, .22, .07, .02, "hull_dark", .05)
    k.pod(COWL.frame(-5.0, .0, .06), 0, 0, .3, .24, .07, .02, "hull_dark", .05)
    k.turbine((-7.24, y, z), .50, .8, 1.4, 4, 14)
    k.lathe((-4.05, y, z), (1, 0, 0), [(0, 0), (0, .76), (.08, .8), (.16, .76), (.18, .6), (.3, .55), (.5, .5), (.6, .5), (.62, 0)], "gun", "Inlet", 32)
    k.lamp(COWL.frame(-5.9, 1.48, .0), 0, 0, .3, .08, .05, "lamp_blue")
    for x in (-5.9, -4.6):
        k.box((x - .14, .5, -.2), (x + .14, 1.2, .24), .04, "gun", "Mount", cut=.06)
        k.lathe((x - .2, 1.0, .36), (1, 0, 0), [(0, 0), (0, .09), (.4, .09), (.4, 0)], "chrome", "Damper", 16)


def markings(k):
    k.prefix = "Mark_"
    k.shell(POD, .98, 1.72, .38, .50, .062, .006, mat="hull_light", name="Fleet", unique=True, text="T-07", ink="dark")
    f = Frame((-2.6, 4.0, .05 + .11 + .05), (1, 0, 0), (0, 0, 1))
    k.plate(f, rect(0, 0, .9, .56), .012, .003, "hull_light", "Number", unique=True, text="07", ink="dark")


def build():
    k = Kit(seed=1507)
    for section in (nose, pods, deck, fins, engines, markings):
        section(k)
    return k.finish()


SOCKETS = (("Weapon_Spinal", (7.6, 0, -.25), 0.), ("Engine_Main", (-7.58, 0, 0), 180.), ("Engine_Wing_L", (-7.32, 2.0, .07), 180.), ("Engine_Wing_R", (-7.32, -2.0, .07), 180.))
COLLISION = (((-7.4, -3.1, -1.1), (4.4, 3.1, 1.2), .5), ((.4, -1.2, -1.1), (7.4, 1.2, 1.6), .5),
             ((-3.2, 3., -.2), (.3, 5.7, .3), .1), ((-3.2, -5.7, -.2), (.3, -3., .3), .1))
LIVERY = {"soot": ((-6.0, -7.3, -1, .65, .25),), "rust": .3, "bands": (("Pod", (3.2, 3.32), (-9, 9), (-9, 9), "red"),)}
SHOTS = {"nose": ((9.0, -5.0, 4.4), (2.6, -.3, .5), 40), "tail": ((-11.0, 6.0, 4.0), (-5.2, 1.0, .1), 42), "fin": ((2.5, 9.6, 4.6), (-1.5, 3.2, .0), 38)}
