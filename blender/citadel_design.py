"""Katuri Citadel: a sphere with an iridescent dome between two lit crescent claws, after the concept sheet."""

from math import cos, pi, radians, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, unit, vec
from katuri_kit import KaturiKit, Limb

CX, R = -31.0, 28.0
ARC = [(-17., 39.5, 0), (-2., 55., 0), (14., 67., 0), (32., 72.5, 0), (47., 67., 0), (58., 54., 0), (64.3, 39., 0)]


def globe(x, r, flat=1., n=14):
    """Sphere with a vertical axis: station 0 at the keel, t = 0 to port, .5 forward, -.5 aft."""
    rows = {(1 - cos(pi * i / n)) / 2: (r * max(.02, sin(pi * i / n)),) * 2 + (-r * max(.02, sin(pi * i / n)), 0, 2., 2.) for i in range(n + 1)}
    return Limb(rows, [(x, 0, -r * flat), (x, 0, r * flat)], up=(0, 1, 0), side=(1, 0, 0))


BALL = globe(CX, R)
HUMP = Body({-58.5: (11.5, 20., -10., 4, 4., 4.), -54: (13.5, 24., -12., 4, 4., 4.), -44: (14.5, 26.5, -13., 4, 3.6, 3.6), -34: (13.5, 26., -13., 4, 3.2, 3.2)})


def spot(lat, lon):
    """Station and t on the globe for a latitude and a bearing from the bow, both in degrees."""
    return R * (1 + sin(radians(lat))), .5 - lon / 180


def sphere(k):
    k.prefix = "Core_"
    o, up = vec(CX, 0, 0), (0, 0, 1)
    k.lathe(o, up, [(-R + .3, 0)] + [(-(R - .3) * cos(pi * i / 24), (R - .3) * sin(pi * i / 24)) for i in range(1, 24)] + [(R - .3, 0)], "under", "Inner", 48)
    lat = lambda d: spot(d, 0)[0]
    k.cover(BALL, lat(-80), lat(-22), -.5, .5, "hull_maroon", (9., 7.), .07, .024, lines=layout, name="Keel")
    k.cover(BALL, lat(-21.6), lat(21.6), -.5, .5, "hull_scarlet", (7.4, 6.), .07, .024, lines=layout, busy=1.5, name="Belt", decals=(("facet", 24, .1, 7., 5., "coral"), ("facet", 32, -.28, 7., 5., "magenta"), ("hatch", 30, .05, 5., 4., .6), ("slots", 24, .30, 5, 3., 1.)))
    k.cover(BALL, lat(22), lat(87), -.5, .5, "hull_nebula", (13., 11.), .22, .07, base=.1, rimline=.2, name="Dome", busy=.5, decals=(("print", 42, .2, 3., .8),))
    k.lathe(o + vec(0, 0, R * sin(radians(85))), up, [(-.4, 0), (-.4, 3.1), (.42, 3.1), (.60, 2.8), (.60, 0)], "hull_nebula", "Pole", 40)
    a = lambda la, lo, h=.07: BALL.frame(*spot(la, lo), h)
    for i in range(7):
        k.dome(a(31, 72 + i * 13, .22), 0, 0, .62)
    # Crew lenses look forward from under the dome.
    for la, lo, r in ((30, 26, 5.0), (3, 30, 5.3)):
        f = a(la, lo, 0.)
        k.lathe(f.o, f.n, [(-2.2, 0), (-2.2, r * 1.10), (.5, r * 1.10), (1.0, r * 1.02), (1.5, r * 1.0), (1.9, r * .92), (1.9, r * .84), (1.2, r * .76), (.9, r * .72), (.9, 0)], "steel", "LensRing", 56)
        k.lathe(f.at(0, 0, .9), f.n, [(0, r * .60), (.25, r * .60), (.25, r * .72), (0, r * .72)], "gun", "LensStep", 48, closed=True)
        k.lathe(f.at(0, 0, .9), f.n, [(0, 0), (0, r * .60), (.9, r * .50), (1.5, r * .30), (1.75, 0)], "glass", "Lens", 40, tint=(.05, .16, .21))
        for i in range(12):
            an = i * tau / 12
            k.bolt(f, cos(an) * r * .96, sin(an) * r * .96, .24, .2, z=1.75)
    for la, lo, r, c in ((-6, 62, 3.0, "blue_glow"), (-8, 118, 3.0, "gun")):
        f = a(la, lo, 0.)
        k.lathe(f.o, f.n, [(-2., 0), (-2., r * 1.5), (1.6, r * 1.28), (2.0, r * 1.15), (2.0, r * .85), (.9, r * .75), (.9, 0)], "hull_scarlet", "Boss", 40)
        k.lathe(f.at(0, 0, .9), f.n, [(0, 0), (0, r * .7), (.4, r * .55), (.5, 0)], c, "BossCore", 28)
    for la, lo, col in ((-14, 10, "lamp_amber"), (-14, 46, "lamp_red"), (12, 150, "lamp_green"), (-16, 140, "lamp_red")):
        k.pill(a(la, lo), 0, 0, 1.6, .5, col, "gun")
    for la, lo in ((14, 80), (-15, 78), (14, 105), (-3, 92), (8, 130), (-12, 24)):
        k.stud(a(la, lo), 0, 0, .7, "frame")
    k.pod(a(14, 0), 0, 0, 2.0, 7., .5, .15, "hull_maroon", .5, solo=True)
    # Forward siege drum, pitched down between the claws.
    ax = unit(vec(.94, 0, -.34))
    d = o + ax * (R - 5.)
    k.lathe(d, ax, [(0, 0), (0, 15.2), (5.4, 15.2), (6.1, 14.4), (6.1, 13.0), (9.6, 13.0), (9.6, 14.3), (10.2, 14.8), (15.4, 14.8), (17.4, 12.4), (17.4, 9.8), (16.2, 9.2), (16.2, 0)], "hull_ruby", "Drum", 72)
    k.lathe(d + ax * 16.2, ax, [(0, 7.4), (.9, 7.2), (.9, 8.8), (0, 9.0)], "frame", "DrumRing", 56, closed=True)
    k.lathe(d + ax * 16.2, ax, [(0, 0), (0, 6.6), (.5, 6.3), (.5, 3.6), (.1, 3.4), (.1, 0)], "gun", "DrumFace", 48)
    k.lathe(d + ax * 16.3, ax, [(0, 0), (0, 3.0), (.7, 2.2), (.9, 0)], "lamp_amber", "DrumLight", 32)
    side, top = vec(0, 1, 0), unit(np_cross(ax))
    for i in range(20):
        an = (i + .5) * tau / 20
        n = side * sin(an) + top * cos(an)
        if n[1] <= 0:
            continue
        w = Frame(d + ax * 7.85 + n * 13.0, ax, n)
        k.pod(w, 0, 0, 2.6, 2.7, .7, .15, ("gun", "frame")[i % 2], .2)
        if i % 2:
            k.plate(Frame(d + ax * 11.2 + n * 14.7, ax, n), rounded(0, 0, 8.4, 2.3, .4), .75, .22, "hull_ruby", "Rib", base=1.6, decals=())
            k.pod(Frame(d + ax * 11.2 + n * 14.7, ax, n), 1.6, 0, 1.2, 1.2, .95, .1, "gun", .1)


def np_cross(ax):
    import numpy as np
    return np.cross(ax, (0, 1, 0))


def hump(k):
    k.prefix = "Hump_"
    k.core(HUMP, -58.4, -34.1, .5, step=1.9)
    k.cover(HUMP, -58.5, -34, 0, .5, "hull_scarlet", (8., 6.), .07, .024, lines=layout, busy=1.1, decals=(("facet", -50, .2, 7., 5., "coral"), ("hatch", -53, .36, 4., 4., .6), ("slots", -42, .32, 5, 3., 1.)))
    k.cover(HUMP, -58.5, -34, .504, 1, "hull_maroon", (8., 6.), .07, .024, name="Belly")
    a = lambda x, t, h=.07: HUMP.frame(x, t, h)
    k.dome(a(-57, .15), 0, 0, .7, "lamp_green")
    k.pill(a(-56, .42), 0, 0, 1.6, .5, "lamp_red", "gun")
    k.vent(a(-46, .05), 0, 0, 6., 2.6, 9, z=.25, mat="hull_scarlet", across=False)
    # Drives.
    b = Frame((-58.5, 0, 4.), (0, 1, 0), (-1, 0, 0))
    k.ring(b, rounded(0, 1.0, 23., 27., 5., 3), rounded(0, 1.0, 20., 24., 4., 3), .6, .2, "hull_scarlet", "Transom", base=.4, solo=True)
    for y, z, r in ((0, 1.5, 7.2), (7.6, 12.5, 3.2), (7.6, -6.0, 3.2)):
        k.jet((-70.4 if y == 0 else -65.5, y, z), r, "barrel", r * 1.2, petals=14)
        k.lathe((-62.5, y, z), (1, 0, 0), [(0, 0), (0, r * 1.06), (.5, r * 1.16), (3.2, r * 1.16), (4.6, r * 1.02), (4.6, 0)], "hull_azure", "Shroud", 48)


def joints(k):
    """Blue hydraulic shoulders between sphere and claws."""
    k.prefix = "Joint_"
    f = BALL.frame(*spot(0, 78), 0.)
    k.lathe((CX + 1, 22.5, 0), (.10, 1, 0), [(0, 0), (0, 14.5), (5.2, 13.2), (6.2, 12.2), (6.2, 0)], "hull_scarlet", "Socket", 56)
    for z, x0, x1, r in ((6.5, -38, -26, 2.2), (6.5, -27, -12, 2.4), (-6.5, -36, -22, 2.4), (-6.5, -24, -7, 2.2), (0, -30, -15, 3.0)):
        k.piston((x0, 26.5, z), (x1 + 2, 47. if x1 > -20 else 43., z * .7), r, "hull_azure" if z else "gun", "steel", .62)
    k.slab(ccw([(-40., 27.5), (-33., 27.5), (-21., 41.), (-17., 48.), (-22., 50.), (-31., 43.)]), 5.6, 10.0, .5, "hull_azure", size=(5, 4), name="Yoke", lines=layout, busy=1.5, decals=(("hatch", -30, 38, 4., 3.4, .5),))
    k.slab(ccw([(-22., 27.), (-15., 27.), (-5., 42.), (-5., 48.), (-11., 48.), (-20., 36.)]), 5.0, 8.4, .5, "hull_azure", size=(5, 4), name="Yoke", lines=layout, busy=1.5)
    k.slab(ccw([(-38., 27.), (-16., 27.), (-6., 44.), (-18., 48.), (-31., 40.)]), -10., -6.4, .5, "hull_azure", size=(6, 5), name="YokeLow", lines=layout, busy=1.)
    for i in range(5):
        k.tube([(-32 + i * 4.2, 27., 2.5 - i * .8), (-27 + i * 4.2, 35., 3.5 - i * .9), (-20 + i * 3.4, 46., 1.5 - i * .6)], .8, ("gun", "pipe", "frame")[i % 3], "Hose", 14, 1.)


def claws(k):
    k.prefix = "Claw_"
    k.claw(ARC, 11.9, 8.6)


def build():
    k = KaturiKit(seed=151, g=4.6)
    for section in (sphere, hump, joints, claws):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-63, -70, 0, .5, .12),), "rust": .4}
SOCKETS = (("Engine_Core", (-70.6, 0, 1.5), 180), ("Weapon_Inner_L", (69., 36.5, 0), -30), ("Weapon_Inner_R", (69., -36.5, 0), 30), ("Weapon_Arm_L", (24., 84.5, 0), 90), ("Weapon_Arm_R", (24., -84.5, 0), -90))
COLLISION = [((-57, -26, -26), (-5, 26, 27), 14.), ((-64, -14, -11), (-38, 14, 25), 3.), ((-10, -13, -19), (12, 13, 8), 4.), ((-38, 24, -10), (-5, 50, 10), 3.), ((-38, -50, -10), (-5, -24, 10), 3.),
             ((-16, 43, -8.6), (14, 76, 8.6), 9.), ((-16, -76, -8.6), (14, -43, 8.6), 9.), ((10, 60, -8.6), (48, 84, 8.6), 5.), ((10, -84, -8.6), (48, -60, 8.6), 5.), ((45, 36, -7.5), (70, 74, 7.5), 9.), ((45, -74, -7.5), (70, -36, 7.5), 9.)]
SHOTS = {"concept": ((62., -40., 205.), (6., .0, 0), 44), "bow": ((170., -80., 75.), (2., -4., 0), 42), "tail": ((-165, -80, 78.), (-8., -4., 0), 42), "deck": ((52., -28., 62.), (-26., -5., 4), 42)}
