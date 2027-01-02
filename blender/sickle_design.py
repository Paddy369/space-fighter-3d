"""Katuri Sickle: an azure sensor turntable, two enclosing ember arms and a twin lance."""

from math import cos, pi, radians, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit, Limb

CX, R = -1.7, 3.95
ARC = [(-6.6, 8.3, 0), (-3.0, 10.4, 0), (1.2, 11.35, 0), (5.4, 10.8, 0), (8.9, 8.6, 0), (11.38, 5.2, 0)]
ARM = Limb({0.: (1.25, .95, -.95, 0, 2.5, 2.5), .2: (1.40, 1.10, -1.05, 0, 2.5, 2.5), .75: (1.36, 1.05, -1.0, 0, 2.5, 2.5), .87: (1.30, .96, -.95, 0, 2.6, 2.6), 1.: (1.12, .74, -.74, 0, 3., 3.)}, ARC)
LINER = Limb({0.: (.62, .42, -.55, 0, 3.6, 3.6), 1.: (.55, .36, -.5, 0, 3.6, 3.6)}, [(-4.2, 7.3, -.1), (-1.6, 8.45, -.1), (1.4, 9.05, -.1), (4.6, 8.6, -.1), (7.1, 7.1, -.1), (8.7, 5.0, -.1)])
BLOCK = Body({-11.2: (2.45, 1.55, -1.45, 0, 4.5, 4.), -10.7: (2.62, 1.75, -1.6, 0, 4.5, 4.), -6.6: (2.55, 1.70, -1.6, 0, 4.5, 4.), -4.4: (2.10, 1.35, -1.4, 0, 4.5, 4.)})


def disc(k):
    k.prefix = "Disc_"
    o, up = vec(CX, 0, 0), (0, 0, 1)
    k.lathe(o, up, [(-.95, 0), (-.95, R - .9), (-.55, R - .45), (.55, R - .45), (.55, 0)], "gun", "Drum", 64)
    k.lathe(o, up, [(.45, 0), (.45, R), (.75, R), (.98, R - .32), (1.28, R - 2.05), (1.28, 0)], "hull_azure", "Dome", 72)
    k.lathe(o, up, [(-1.15, 0), (-1.15, R - 1.1), (-.9, R - .85), (-.9, 0)], "hull_azure", "Keel", 56)
    k.lathe(o, up, [(1.1, 0), (1.1, 1.72), (1.42, 1.72), (1.50, 1.62), (1.50, 0)], "hull_indigo", "Collar", 48)
    k.lathe(o, up, [(1.4, 0), (1.4, 1.58), (1.62, 1.50), (1.95, 1.02), (1.95, 0)], "hull_azure", "Crown", 48)
    k.lathe(o, up, [(1.9, 0), (1.9, .78), (2.02, .72), (2.04, .0)], "hull_teal", "Hub", 40)
    polar = lambda a, r, z: o + vec(cos(a) * r, sin(a) * r, z)
    slope = vec(.30, 0, 1.73)
    for i in range(7):  # Clamps over the rim.
        a = radians(13 + i * 25.7)
        d, t = vec(cos(a), sin(a), 0), vec(-sin(a), cos(a), 0)
        n = d * .18 + vec(0, 0, 1)
        k.plate(Frame(polar(a, R - .58, 1.045), d, n), rounded(0, 0, .95, .34, .05), .10, .03, "hull_azure", "Clamp", base=.1, decals=())
        k.plate(Frame(polar(a, R - .02, .56), (0, 0, 1), d), rect(0, 0, .8, .34), .11, .03, "hull_azure", "ClampFace", base=.08, decals=())
        k.pod(Frame(polar(a, R - .80, 1.155), d, n), 0, 0, .22, .2, .05, .015, "hull_teal", .03)
        k.pod(Frame(polar(a + .224, R - .46, -.05), t, d), 0, 0, .72, .5, .08, .02, "frame", .05)
        if i % 2:
            k.lamp(Frame(polar(a + .224, R - .38, -.05), t, d), 0, 0, .2, .1, .02, "lamp_green")
    for i in range(7):  # Dark ports round the crown.
        a = radians(13 + i * 25.7)
        d, t = vec(cos(a), sin(a), 0), vec(-sin(a), cos(a), 0)
        k.plate(Frame(polar(a, 1.27, 1.79), t, d + vec(0, 0, 1.45)), rounded(0, 0, .40, .34, .05), .02, .006, "gun", "Port", decals=())
        k.plate(Frame(polar(a, 1.27, 1.815), t, d + vec(0, 0, 1.45)), rect(0, 0, .30, .06), .03, .01, "hull_teal", "PortBar", far=False, decals=())
    for i, a in enumerate((28, 62, 100, 148)):
        a = radians(a)
        d = vec(cos(a), sin(a), 0)
        f = Frame(polar(a, 2.55, 1.20), d, d * .17 + vec(0, 0, 1))
        k.pod(f, 0, 0, .62, .44, .035, .01, "hull_teal", .05)
        k.vent(f.moved(0, 0, .035), 0, 0, .44, .26, 4, z=.02, mat="hull_azure", across=bool(i % 2)) if i % 2 else k.pod(f.moved(0, 0, .03), 0, 0, .3, .2, .03, .008, "gun", .03)


def block(k):
    k.prefix = "Block_"
    k.core(BLOCK, -11.1, -4.45, .2)
    k.cover(BLOCK, -11.2, -6.5, 0, .5, "hull_coral", (1.6, 1.1), lines=layout, busy=1.5, name="Top", decals=(("facet", -7.4, .30, 1.2, .8, "ember"), ("print", -9.0, .32, .5, .1), ("slots", -7.0, .36, 4, .4, .2)))
    k.cover(BLOCK, -6.47, -4.4, 0, .5, "hull_maroon", (1.4, 1.0), lines=layout, busy=1.2, name="Neck", decals=(("hatch", -5.5, .25, .8, .6, .08),))
    k.cover(BLOCK, -11.2, -4.4, .504, 1, "hull_coral", (1.8, 1.2), lines=layout, name="Belly")
    k.cover(BLOCK, -10.95, -9.6, .0, .31, "hull_coral", (1.1, 1.), .12, .035, base=.05, rimline=.06, lines=layout, name="Cap", busy=.5, decals=(("slots", -10.3, .22, 5, .6, .3),))
    a = lambda x, t, h=.014: BLOCK.frame(x, t, h)
    for x in (-8.5,):
        f = a(x, .235)
        k.plate(f, rounded(0, 0, 1.35, .56, .22, 3), .08, .03, "gun", "LampBed", base=.05, decals=())
        for i in range(4):
            k.plate(f.moved(-.42 + i * .28, 0, .075), rounded(0, 0, .2, .36, .09, 3), .07, .025, "lamp_amber", "Cell", far=True, decals=())
    k.slab(ccw([(-9.3, 0), (-5.9, 0), (-5.6, .35), (-5.6, .62), (-6.1, .78), (-8.5, .66), (-9.3, .22)]), 1.55, 2.08, .09, "hull_scarlet", size=(1.1, .9), name="Hump", skip=(0,), lines=layout, busy=.5)
    f = Frame((0, 0, 2.095), (1, 0, 0), (0, 0, 1))
    for x in (-8.35, -7.5):
        k.grille(f, x, .32, .46, .46, 3)
    k.vent(f, -6.2, .36, .7, .5, 6, z=.05, mat="hull_scarlet")
    # Rounded reactor shoulders.
    b = Limb({0.: (.7, .5, -.6, 0, 2.6, 2.6), .12: (1.15, .95, -.95, 0, 2.6, 2.6), .88: (1.15, .95, -.95, 0, 2.6, 2.6), 1.: (.7, .5, -.6, 0, 2.6, 2.6)}, [(-10.2, 2.6, .1), (-9.3, 3.3, .1), (-7.2, 3.65, .1), (-5.1, 3.1, .1)])
    k.hide(b, 0, b.length, "hull_scarlet", size=(1.3, .9), lines=layout, busy=1.5, top=dict(decals=(("slots", 1.6, .1, 4, .5, .24), ("slots", 3.4, -.1, 3, .4, .2))))
    for y in (1.32,):
        k.jet((-12.5, y, 0), 1.0, "barrel", 1.3, petals=14, glow="drive_glow")
        k.lathe((-11.6, y, 0), (1, 0, 0), [(0, 0), (0, 1.05), (.5, 1.05), (.5, 0)], "hull_ochre", "JetRing", 36)


def shoulders(k):
    k.prefix = "Shoulder_"
    plan = ccw([(-10.7, 4.1), (-11.1, 6.2), (-10.3, 7.5), (-8.0, 9.9), (-6.0, 9.9), (-3.0, 6.9), (-3.0, 4.9), (-4.5, 3.9), (-5.6, 4.2), (-7.0, 4.9), (-9.6, 4.1)])
    k.slab(plan, -1.0, 1.22, .2, "hull_azure", size=(1.5, 1.1), name="Plate", lines=layout, busy=1.8, decals=(
        ("facet", -5.0, 6.6, 1.4, 1.0, "indigo"), ("facet", -8.6, 7.2, 1.7, 1.2, "teal"), ("facet", -4.2, 5.8, .9, .7, "nebula"), ("slots", -9.5, 5.2, 5, .6, .26), ("slots", -6.9, 5.8, 4, .5, .24), ("slots", -10.2, 6.4, 4, .5, .22), ("hatch", -7.3, 8.2, .9, .7, .1)))
    f = Frame((0, 0, 1.234), (1, 0, 0), (0, 0, 1))
    k.pill(f, -6.3, 8.55, 1.0, .34, "lamp_red", "gun")
    k.stud(f, -5.9, 5.1, .27, "frame", "lamp_red")
    k.stud(f, -7.4, 6.6, .17, "frame")
    k.pod(f, -4.9, 5.9, 1.1, .5, .12, .04, "hull_azure", .12)
    k.pod(f, -8.4, 5.5, .9, .7, .08, .03, "hull_azure", .1)
    k.pod(f, -8.3, 8.7, .9, .5, .06, .02, "hull_azure", .1)
    for x, y, c in ((-7.3, 9.5, "lamp_green"), (-10.5, 6.9, "lamp_green"), (-4.0, 7.3, "lamp_green"), (-5.2, 7.5, "lamp_amber")):
        k.pill(f, x, y, .2, .08, c, "gun")
    k.vent(f, -7.9, 4.95, .9, .34, 8, z=.05, mat="frame", across=False)
    # Rams brace each shoulder against the turntable.
    for d in (0, .42):
        k.piston((-5.3 + d, 4.3 + d * .3, .95), (-3.7 + d, 2.9 + d * .3, .72), .17, "gun", "chrome", .55)
    k.slab(ccw([(-5.0, 3.0), (-3.4, 3.2), (-2.4, 4.3), (-2.4, 5.2), (-4.2, 5.2)]), -.8, .55, .08, "frame", size=(.9, .7), name="Joint", lines=layout, busy=1.)
    for x, y, r in ((-9.9, 7.5, .78), (-8.9, 8.6, .55)):
        k.jet((x - 1.35, y, -.15), r, "barrel", 1.2, petals=10, glow="drive_glow")
        k.lathe((x - .5, y, -.15), (1, 0, 0), [(0, 0), (0, r * 1.02), (1.2, r * 1.02), (1.2, 0)], "gun", "Shroud", 28)


def arms(k):
    k.prefix = "Arm_"
    L = ARM.length
    k.hide(ARM, 0, L - 2.55, "hull_scarlet", size=(1.9, 1.3), lines=layout, busy=1.4, top=dict(decals=(
        ("facet", 6.3, .2, 1.6, 1.1, "ember"), ("facet", 11.2, -.15, 1.8, 1.2, "coral"), ("facet", 14.5, .2, 1.5, 1.0, "ember"), ("facet", 3.6, -.2, 1.2, .9, "ember"), ("slots", 9.7, .1, 3, .4, .2), ("hatch", 12.9, .0, .9, .6, .08))), core=None)
    k.core(ARM, .01, L - .01, .05, step=.5)
    k.cover(ARM, L - 2.5, L, -.5, .5, "hull_scarlet", (1.7, 1.3), .07, .02, base=.05, rimline=.06, lines=layout, name="Head", busy=.7)
    k.cover(ARM, L - 2.5, L, .504, 1.496, "hull_scarlet", (1.7, 1.3), .07, .02, base=.05, rimline=.06, lines=layout, name="HeadLow", busy=.3)
    f = Frame(ARM.at(L - .01, 0) * 1. + vec(0, 0, -.74), ARM.axes(L)[0], ARM.heading(L))
    k.plate(f, rounded(0, 0, 1.7, .9, .2), .05, .015, "gun", "Snout", base=.05, decals=())
    for i in (-1, 0, 1):
        k.plate(f.moved(i * .5, 0, .05), rounded(0, 0, .36, .5, .05), .03, .01, "frame", "SnoutPort", far=i == 0, decals=())
    at = lambda s, t, h=.014: ARM.frame(s, t, h)
    for s in (5.3, 6.9, 9.3):  # Amber capsules straddle the outer shoulder of the arm.
        fr = at(s, -.27)
        g = Frame(fr.o, fr.v, fr.n)
        k.plate(g, rounded(0, 0, 1.45, .62, .28, 4), .16, .06, "hull_scarlet", "CapsuleBed", base=.1, decals=())
        k.plate(g.moved(.0, 0, .155), rounded(0, 0, 1.08, .36, .17, 4), .11, .045, "lamp_amber", "Capsule", decals=())
        for u in (-.36, .36):
            k.band(ARM, [(s - .12 + (0 if u < 0 else .0), -.27 + u * .2), (s + .12, -.27 + u * .2)], .05, .02, .02, "gun", "CapsuleTie")
    for s, t, c in ((4.2, -.47, "lamp_red"), (10.9, -.45, "lamp_green"), (8.0, -.49, "lamp_red"), (15.2, -.40, "lamp_red"), (L - 1.0, -.38, "lamp_amber")):
        k.pill(at(s, t, .014 if s < L - 2.6 else .07), 0, 0, .3, .08, c, "gun")
    # Grey inner rail with conduit.
    M = LINER.length
    k.hide(LINER, 0, M, "hull_iron", size=(1.6, .9), lines=layout, busy=1.6, inset_=.04, top=dict(decals=(("slots", M - 2.6, 0, 4, .5, .24), ("mark", M - 4.4, 0, .3, .14, "red"))))
    for i in range(4):
        s0 = .8 + i * 3.3
        pts = [vec(ARM.point(s)) * (1 - w) + vec(LINER.point(s - 2.2)) * w + vec(0, 0, z) for s, w, z in ((s0 + 2.0, .78, .35), (s0 + 2.5, .58, .62), (s0 + 3.4, .57, .66), (s0 + 4.3, .57, .62), (s0 + 4.8, .78, .35))]
        k.tube(pts, .15, "gun", "Duct", 12, .3)
        for a, b in ((.25, .32), (.68, .75)):
            p, q = pts[1] + (pts[3] - pts[1]) * a, pts[1] + (pts[3] - pts[1]) * b
            mid = pts[2] * .7 + (p + q) * .15
            k.lathe(mid + (p - pts[2]) * .9, q - p, [(0, 0), (0, .24), (.5, .24), (.5, 0)], "frame", "Sleeve", 16)
        k.pod(LINER.frame(min(s0 + .8, M - .6), .5, .014), 0, 0, 1.1, .4, .16, .05, "gun", .1)
    k.plate(Frame(LINER.point(M) + vec(0, 0, -.05), LINER.axes(M)[0], LINER.heading(M)), rounded(0, 0, .42, .46, .06), .05, .015, "blue_glow", "RailLamp", decals=())


def lance(k):
    k.prefix = "Lance_"
    y = 1.68
    k.slab(ccw([(1.0, .55), (5.0, .55), (5.0, 2.7), (3.0, 2.95), (1.0, 2.95)]), -1.0, .35, .14, "hull_maroon", size=(1.3, 1.0), name="Cradle", lines=layout, busy=1.)
    k.slab(rect(3.0, y, 4.2, 1.85), -.55, 1.02, .16, "hull_maroon", size=(1.5, 1.0), name="Breech", lines=layout, busy=1.5, decals=(("hatch", 4.1, y, 1.1, .8, .1),))
    f = Frame((0, 0, 1.034), (1, 0, 0), (0, 0, 1))
    k.pod(f, 2.7, y + .3, 1.5, .5, .2, .06, "hull_maroon", .12)
    k.pod(f, 2.5, y - .45, 1.0, .35, .1, .03, "hull_scarlet", .08)
    k.stud(Frame((3.4, 2.97, -.35), (1, 0, 0), (0, 1, 0)), 0, 0, .3, "gun")
    k.pill(Frame((1.9, 2.97, -.4), (1, 0, 0), (0, 1, 0)), 0, 0, .4, .08, "lamp_blue", "gun")
    # Indigo accelerator: four rails around a lit core.
    k.lathe((5.0, y, .22), (1, 0, 0), [(0, 0), (0, .40), (3.0, .40), (3.05, .3), (3.05, 0)], "blue_glow", "Beam", 24)
    for sy in (-1, 1):
        for sz in (-1, 1):
            k.slab(rect(6.55, y + sy * .52, 3.3, .50), .22 + sz * .48 - .25, .22 + sz * .48 + .25, .08, "hull_indigo", size=(1.3, .8), name="Rail", lines=layout, busy=.5)
    for x, w in ((5.4, .7), (7.85, .55)):
        for sz in (-1, 1):
            k.slab(rect(x, y, w, 1.62), .22 + sz * .72 - .10, .22 + sz * .72 + .10, .05, "hull_indigo", size=(1., .9), name="Yoke", lines=layout, busy=.2)
        for sy in (-1, 1):
            k.slab(rect(x, y + sy * .74, w, .16), -.45, .9, .04, "hull_indigo", size=(1., .9), name="YokeSide", lines=layout, busy=0)
    k.ring(Frame((8.18, y, .22), (0, 1, 0), (1, 0, 0)), rounded(0, 0, 1.3, 1.1, .16), rounded(0, 0, .84, .7, .12), .1, .03, "gun", "Muzzle")


def build():
    k = KaturiKit(seed=83, g=1.3)
    for section in (disc, block, shoulders, arms, lance):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-10.9, -12.5, 0, .5, .12),), "rust": .3}
SOCKETS = (("Engine_Main_L", (-12.52, 1.32, 0), 180), ("Engine_Main_R", (-12.52, -1.32, 0), 180), ("Engine_Side_L", (-11.27, 7.5, -.15), 180), ("Engine_Side_R", (-11.27, -7.5, -.15), 180), ("Weapon_Lance_L", (8.35, 1.68, .22), 0), ("Weapon_Lance_R", (8.35, -1.68, .22), 0))
COLLISION = [((-5.6, -3.9, -1.1), (2.2, 3.9, 2.0), .8), ((-12., -3., -1.5), (-4.5, 3., 2.), .4), ((-11., 3.6, -1.), (-3., 9.9, 1.3), 1.), ((-11., -9.9, -1.), (-3., -3.6, 1.3), 1.), ((1., -2.9, -1.), (8.2, 2.9, 1.2), .3),
             ((-4., 8.2, -1.), (6., 12.6, 1.1), .6), ((-4., -12.6, -1.), (6., -8.2, 1.1), .6), ((6., 4.5, -.9), (12., 11., 1.), 1.5), ((6., -11., -.9), (12., -4.5, 1.), 1.5)]
SHOTS = {"concept": ((-1.5, -15., 37.), (-.2, -.2, 0), 45), "bow": ((21., -10., 9.5), (2., -1., 0), 44), "tail": ((-22, -10, 10.5), (-3.5, -.5, 0), 44), "deck": ((7., -12., 9.), (-2., -2., .3), 42)}
