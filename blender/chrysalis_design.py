"""Katuri Chrysalis: a fleet carrier of two joined spines and four clamped tanks, after the concept sheet."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit

AFT = Body({-58: (15.6, 20.0, -11., 2, 4.8, 3.4), -30: (16.6, 20.6, -11., 2, 4.8, 3.4), -14: (16.2, 20.0, -11., 2, 4.8, 3.4), -6: (14.2, 18.0, -10., 2, 3.9, 3.2), -1.5: (11.8, 15.0, -8.6, 2, 3.6, 3.)})
FORE = Body({-4: (12.4, 14.2, -9.6, 1, 4.6, 3.2), 2: (14.4, 17.0, -10.4, 1, 4.6, 3.2), 24: (15.0, 17.6, -10.6, 1, 4.6, 3.2), 38: (14.2, 16.2, -10.2, 1, 3.4, 3.), 50: (11.8, 12.8, -9.0, .6, 2.9, 2.7), 60: (8.4, 8.6, -7.0, .2, 2.5, 2.5), 67: (5.3, 5.2, -4.8, 0, 2.3, 2.3), 71.5: (2.6, 2.4, -2.6, -.1, 2.2, 2.2), 72.8: (1.2, 1.0, -1.3, -.1, 2.2, 2.2)})


def rows(k, a, spots, coat):
    """Warm deck lights set into dark strips."""
    for x, t, n in spots:
        f = a(x, t)
        k.ring(f, rounded(0, 0, n * 2.2 + 1.0, 2.0, .5, 3), rounded(0, 0, n * 2.2 + .4, 1.4, .3, 3), .22, .07, coat, "LampRim", base=.3, far=True)
        k.plate(f, rounded(0, 0, n * 2.2 + .45, 1.45, .3, 3), .05, .015, "gun", "LampStrip", decals=())
        for i in range(n):
            k.dome(f.moved((i - (n - 1) / 2) * 2.2, 0, .05), 0, 0, .46)


def aft(k):
    k.prefix = "Aft_"
    k.core(AFT, -57.9, -1.6, .5, step=1.7)
    k.cover(AFT, -58, -1.5, 0, .5, "hull_ember", (6.4, 4.6), .06, .022, lines=layout, busy=1.7, decals=(
        ("facet", -50, .28, 6., 4., "scarlet"), ("facet", -40, .36, 6., 3.4, "scarlet"), ("facet", -12, .32, 5., 3.6, "scarlet"), ("hatch", -27, .10, 5.4, 5., .7), ("print", -47.5, .12, 3., .7), ("slots", -55, .2, 4, 2.2, .9), ("mark", -45, .07, 1.4, 1.1, "white"), ("facet", -22, .02, 4., 5., "scarlet")))
    k.cover(AFT, -58, -1.5, .504, 1, "hull_maroon", (6.6, 5.), .06, .022, name="Belly")
    a = lambda x, t, h=.06: AFT.frame(x, t, h)
    for x, r, w in ((-37., 12.0, 5.4), (-19.6, 9.8, 4.7), (-7.6, 7.6, 3.3)):
        k.crescent(Frame(a(x, 0).o, (1, 0, 0), (0, 0, 1)), r, w)
    k.vent(a(-42, 0), 0, 0, 2.4, 3.8, 6, z=.14, mat="hull_ember")
    k.vent(a(-13.5, 0), 0, 0, 2.2, 3.4, 6, z=.14, mat="hull_ember")
    for x, t in ((-25.3, .17), (-25.3, .05)):
        k.pod(a(x, t), 0, 0, 1.7, 2.5, .16, .05, "gun", .16)
        for d in (-.45, 0, .45):
            k.lathe(a(x, t, .2).at(d, -.95, 0), a(x, t).v, [(0, 0), (0, .22), (1.9, .22), (1.9, 0)], "steel", "Ram", 12, far=False)
    for x in (-15, ):
        f = a(x, .40)
        k.ring(f, rounded(0, 0, 8.4, 3.4, .7, 2), rounded(0, 0, 7.0, 2.2, .4, 2), .32, .1, "hull_ember", "BayRim", base=.5, far=True)
        k.plate(f, rounded(0, 0, 7.05, 2.25, .4, 2), .04, .01, "black", "BayWell", decals=())
        for i in range(5):
            k.plate(f.moved(0, -.84 + i * .42), rect(0, 0, 6.6, .27), .18, .05, "frame", "Shutter", far=i % 2 == 0, decals=())
    f = a(-3.4, .17)
    k.grille(f, 0, 0, 1.3, 5.0, 3, across=False)
    for x, t, c in ((-52, .36, "lamp_green"), (-32, .36, "lamp_amber"), (-9, .38, "lamp_amber")):
        k.pill(a(x, t), 0, 0, 1.3, .38, c, "gun")
    for x, t in ((-48, .24), (-29, .28), (-17, .24), (-10, .2)):
        k.pod(a(x, t), 0, 0, 3.0, .8, .16, .05, "hull_coral", .2)
    k.prefix = "Stern_"
    k.notched(-65.5, -56., 17.0, 18.0, -10., (0., 10.6), 4.4, 8.)
    b = k.shell(-66.0, -28., 16.8, 3.6, 4.4, 5.6, "hull_ember", tail=.07, nose=.45, size=(6., 4.), h=.06, lines=layout, busy=1.4)
    for x in (-56, -47):
        k.vent(b.frame(x, .28, .06), 0, 0, 3.2, 1.6, 4, z=.16, mat="hull_ochre", across=False)
    for y, x, r in ((0, -73., 4.5), (10.6, -71.5, 3.9)):
        z = 4.
        k.jet((x, y, z), r, "barrel", r * 1.25, petals=14)
        k.lathe((x + r * 1.05, y, z), (1, 0, 0), [(0, 0), (0, r * 1.02), (.3, r * 1.1), (2.6, r * 1.1), (2.9, r * 1.04), (5.4, r * 1.0), (6.0, r * .82), (6.0, 0)], "hull_azure", "Shroud", 44)
        for d in (.5, 2.0):
            k.lathe((x + r * 1.05 + d, y, z), (1, 0, 0), [(0, r * 1.05), (0, r * 1.15), (.5, r * 1.15), (.5, r * 1.05)], "gun", "Strap", 44, closed=True)
        for i in range(8):
            a_ = tau * i / 8 + (.0 if y else pi / 8)
            c, s = cos(a_) * r * .78, sin(a_) * r * .78
            if y or c > 0:
                k.tube([(x + 9.5, y + c * .8, z + s * .8), (x + 12., y + c * 1.1, z + s * 1.1), (x + 17., y + c * 1.1, z + s * 1.1)], .62, ("gun", "pipe")[i % 2], "Feed", 14)
    k.bulkhead(AFT, -58.6, count=40)
    k.box((-58.5, 0, -9.5), (-55., 15.0, 16.5), .4, "under", "Inner")


def fore(k):
    k.prefix = "Fore_"
    k.core(FORE, -3.9, 72.6, .45, step=1.7)
    k.cover(FORE, -4, 46.4, 0, .5, "hull_magenta", (6.2, 4.4), .06, .022, lines=layout, busy=1.9, decals=(
        ("facet", 9, .16, 5., 4., "coral"), ("hatch", 23.5, .10, 5., 4.6, .6), ("slots", 8, .05, 6, 3., 1.), ("slots", 4, .24, 5, 2.4, .9), ("facet", 33, .28, 5., 3.4, "maroon"), ("mark", 12.5, .09, .5, 4., "gold"), ("print", 15, .26, 2.4, .7), ("hatch", 41., .12, 3.2, 3., .45)))
    k.cover(FORE, 46.45, 72.8, 0, .5, "hull_magenta", (5.4, 4.), .06, .022, lines=layout, busy=1.4, name="Nose", decals=(("facet", 55, .36, 4.4, 3., "maroon"), ("hatch", 51, .30, 3., 2.6, .4), ("slots", 63, .40, 4, 1.8, .7)))
    k.cover(FORE, -4, 72.8, .504, 1, "hull_maroon", (6.4, 4.8), .06, .022, name="Belly")
    a = lambda x, t, h=.06: FORE.frame(x, t, h)
    for x, r, w in ((18., 10.4, 4.9), (30.6, 8.4, 3.9), (41.4, 6.8, 2.9)):
        k.crescent(Frame(a(x, 0).o, a(x, 0).u, a(x, 0).n), r, w)
    rows(k, a, ((6.5, .355, 5), (30.5, .355, 4)), "hull_magenta")
    k.vent(a(36.8, 0), 0, 0, 2.2, 2.8, 5, z=.14, mat="hull_magenta")
    for x, t in ((25.6, .19), (25.6, .06)):
        k.pod(a(x, t), 0, 0, 1.5, 2.2, .16, .05, "gun", .16)
    for x, t, w, h in ((3.2, .10, 1.0, 5.0), (5.6, .03, 4.0, 1.0), (7.5, .22, 3.6, 1.2), (1.5, .28, 1.2, 3.)):
        k.vent(a(x, t), 0, 0, w, h, 8 if max(w, h) > 4.4 else 5, z=.12, mat="hull_magenta", across=h > w)
    k.pod(a(47.5, 0, .06), 0, 0, 5.4, 1.1, .2, .06, "hull_maroon", .3, solo=True)
    # Dark panes: a hexagonal centre window and one on each cheek.
    k.cover(FORE, [(0, 54.0), (.10, 54.0), (.155, 56.6)], [(0, 61.5), (.10, 61.5), (.155, 59.0)], 0, .155, "glass", (20, 20), .12, .03, lines=layout, busy=0, name="Pane", tint=(.05, .20, .24), decals=(("hud", 57.4, .05, 2.2, 1.8), ("ember", 58.8, .07, 2., .6), ("hud", 59.6, .09, 1.2, 1.)))
    for pts, w in (([(53.9, 0), (53.9, .105), (56.6, .16), (59.1, .16), (61.7, .105), (61.7, 0)], .7), ([(57.2, 0), (57.2, .07), (56.6, .155)], .34), ([(57.2, .07), (61.5, .09)], .34)):
        k.band(FORE, pts, w, .30, .1, "hull_coral" if w > .5 else "frame", "PaneFrame")
    k.cover(FORE, [(.22, 53.2), (.33, 54.4)], [(.22, 58.4), (.33, 57.0)], .22, .33, "glass", (20, 20), .12, .03, lines=layout, busy=0, name="CheekPane", tint=(.05, .20, .24), decals=(("hud", 55.6, .27, 1.8, 1.4),))
    k.band(FORE, [(53.1, .215), (54.3, .335), (57.1, .335), (58.6, .215), (53.1, .215)], .6, .28, .1, "hull_coral", "CheekFrame")
    k.band(FORE, [(55.6, .22), (55.9, .33)], .3, .24, .1, "frame", "CheekBar")
    for x, t, c in ((64.5, .33, "lamp_green"), (67.5, .40, "lamp_amber"), (60, .44, "lamp_blue"), (44, .42, "lamp_green")):
        k.stud(a(x, t), 0, 0, .8, "hull_magenta", c)
    for x in (18, 47):
        k.plate(a(x, .47), rounded(0, 0, 6., 1.2, .3), .08, .02, "gun", "Slot", decals=())
    # Hinge collar between the two spines.
    k.prefix = "Joint_"
    k.slab(ccw([(-9, 0), (1.5, 0), (1.5, 13.), (-1.5, 15.2), (-9, 15.2)]), -9.4, 7.4, .6, "hull_ruby", size=(5, 4), name="Collar", skip=(0,), lines=layout, busy=1.2)
    for i in range(5):
        k.lathe((-4. + i * .9, 0, 2.2), (1, 0, 0), [(0, 9.), (0, 12.6 + .3 * (i % 2)), (.6, 12.6 + .3 * (i % 2)), (.6, 9.)], ("gun", "frame")[i % 2], "Bellows", 48, closed=True)


def tanks(k):
    k.prefix = "TankA_"
    k.bulb(-32.0, 25.0, 19.0, 54.2, "hull_scarlet", "hull_leaf", "hull_azure", z=-5.5, spots=(("facet", 12, .15, 7., 5., "ember"), ("facet", 20, -.25, 7., 5., "coral"), ("facet", 18, .3, 6., 5., "ruby")))
    k.prefix = "TankB_"
    k.bulb(25.5, 21.5, 16.5, 47.4, "hull_ruby", "hull_leaf", "hull_azure", z=-4.5, spots=(("facet", 10, .1, 5., 4., "coral"), ("facet", 17, -.2, 6., 4., "scarlet"), ("facet", 16, .28, 5., 4., "magenta")))


def build():
    k = KaturiKit(seed=139, g=4.2)
    for section in (aft, fore, tanks):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-68, -73, 0, .5, .12),), "rust": .45}
SOCKETS = (("Engine_Core", (-73.1, 0, 4.), 180), ("Engine_Wing_L", (-71.6, 10.6, 4.), 180), ("Engine_Wing_R", (-71.6, -10.6, 4.), 180), ("Bay_Aft_L", (-32., 48., 0), 90), ("Bay_Aft_R", (-32., -48., 0), -90), ("Bay_Fore_L", (25.5, 42., 0), 90), ("Bay_Fore_R", (25.5, -42., 0), -90))
COLLISION = [((-66, -21, -10), (0, 21, 17.5), 4.), ((-5, -14, -10.4), (52, 14, 15), 4.), ((50, -10.5, -8), (72.5, 10.5, 10), 6.), ((-73, -15, -1), (-65, 15, 9), 1.5), ((-59, 10, -23), (-5, 38, 23), 11.), ((-59, -38, -23), (-5, -10, 23), 11.), ((-54, 37, -19), (-10, 54, 19), 5.), ((-54, -54, -19), (-10, -37, 19), 5.),
             ((3, 10, -20), (48, 33, 20), 10.), ((3, -33, -20), (48, -10, 20), 10.), ((7, 32, -16), (44, 47, 16), 4.), ((7, -47, -16), (44, -32, 16), 4.)]
SHOTS = {"concept": ((-5., -62., 188.), (0., -1., 0), 45), "bow": ((130., -60., 56.), (12., -4., 0), 42), "tail": ((-130, -60, 60.), (-14., -4., 0), 42), "deck": ((62., -58., 48.), (4., -10., 6), 42)}
