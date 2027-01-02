"""Katuri Calyx: a light carrier with two clamped spore tanks under a long ember spine."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit

SPINE = Body({-35: (12.4, 15.4, -9., 2, 4.8, 3.4), -12: (13.2, 16.0, -9., 2, 4.8, 3.4), 5: (13.8, 16.0, -9., 2, 4.8, 3.4), 15: (12.9, 15.2, -8.6, 2, 4.5, 3.4), 23: (10.8, 13.6, -7.8, 2, 4.1, 3.2), 29.5: (8.6, 11.4, -6.8, 2, 3.5, 3.)})
NOSE = Body({20: (11.0, 7.4, -8.6, 0, 2.6, 2.6), 28: (12.0, 8.2, -8.8, 0, 2.5, 2.5), 35: (11.2, 7.6, -8.2, 0, 2.4, 2.4), 41: (8.8, 5.8, -6.6, 0, 2.3, 2.3), 45: (5.9, 3.7, -4.6, 0, 2.3, 2.3), 47: (3.4, 2.0, -2.8, 0, 2.3, 2.3), 47.5: (2.2, 1.2, -2., 0, 2.3, 2.3)})
GLASS = Body({30.2: (4.6, 11.2, 5., 7., 2.8, 2.), 32.5: (5.9, 11.9, 4., 6., 2.7, 2.), 36: (5.9, 11.0, 3., 5., 2.5, 2.), 39.5: (4.6, 8.6, 2., 4., 2.4, 2.), 42.3: (2.4, 5.6, 2., 3., 2.3, 2.)})


def spine(k):
    k.prefix = "Spine_"
    k.core(SPINE, -34.9, 29.4, .4, step=1.2)
    k.cover(SPINE, -35, 20.4, 0, .5, "hull_scarlet", (4.8, 3.4), .045, .016, lines=layout, busy=1.7, decals=(
        ("facet", -27, .30, 4., 3., "coral"), ("facet", 1, .34, 4.4, 2.6, "ember"), ("hatch", -7.5, .11, 4.2, 4., .5), ("facet", 15, .30, 3.4, 2.4, "coral"), ("print", -25, .12, 2.2, .5), ("slots", 12.5, .22, 4, 1.4, .6), ("slots", -32, .2, 4, 1.6, .7), ("mark", -22.5, .08, 1., .8, "white")))
    k.cover(SPINE, 20.45, 29.5, 0, .5, "hull_ember", (4., 3.), .07, .02, lines=layout, busy=1.2, name="Hood", base=.1, rimline=.12, decals=(("hatch", 25.5, .15, 2.4, 2.6, .35), ("slots", 23, .30, 3, 1.4, .6)))
    k.cover(SPINE, -35, 29.5, .504, 1, "hull_maroon", (5., 3.6), .045, .016, name="Belly")
    a = lambda x, t, h=.045: SPINE.frame(x, t, h)
    for x, r, w in ((-15.5, 9.2, 4.3), (1.2, 7.4, 3.7), (13.6, 5.8, 2.7)):
        f = a(x, 0)
        k.crescent(Frame(f.o, (1, 0, 0), (0, 0, 1)), r, w)
    # Recessed machinery between the crescents.
    for x, t, w in ((-19.8, .0, 2.6), (8.0, .0, 3.0)):
        k.vent(a(x, t), 0, 0, 1.8, w, 5, z=.10, mat="hull_scarlet")
    for v in (.16, .05):
        k.pod(a(-5.2, v), 0, 0, 1.3, 1.9, .12, .04, "gun", .12)
        for d in (-.35, 0, .35):
            k.lathe(a(-5.2, v, .15).at(d, -.7, 0), a(-5.2, v).v, [(0, 0), (0, .17), (1.4, .17), (1.4, 0)], "steel", "Ram", 12, far=False)
    for x in (4.0, 18.0):  # Side bays and their shutters.
        f = a(x, .40)
        k.ring(f, rounded(0, 0, 6.0, 2.6, .5, 2), rounded(0, 0, 5.0, 1.7, .3, 2), .24, .08, "hull_scarlet", "BayRim", base=.4, far=True)
        k.plate(f, rounded(0, 0, 5.05, 1.75, .3, 2), .03, .01, "black", "BayWell", decals=())
        for i in range(4):
            k.plate(f.moved(0, -.6 + i * .4), rect(0, 0, 4.7, .26), .14, .04, "frame", "Shutter", far=i % 2 == 0, decals=())
    for x, t, c in ((-29, .18, "lamp_amber"), (-30, .36, "lamp_green"), (10.5, .30, "lamp_amber"), (24, .36, "lamp_amber")):
        k.pill(a(x, t), 0, 0, .9, .26, c, "gun")
    for x, t in ((-24.5, .26), (-9, .3), (17.2, .18), (9.5, .17)):
        k.pod(a(x, t), 0, 0, 2.2, .6, .12, .04, "hull_coral", .15)
    for x, t in ((-28, .05), (-12, .24), (6, .22), (19, .1), (26.5, .08)):
        k.stud(a(x, t, .07 if x > 20 else .045), 0, 0, .3, "frame")


def stern(k):
    k.prefix = "Stern_"
    k.notched(-41.5, -33.0, 13.6, 13.8, -8.2, (6.5,), 4.5, 7.)
    b = k.shell(-42.0, -13.5, 13.0, 3.0, 3.6, 4.6, "hull_ember", tail=.08, nose=.45, size=(4.4, 3.), h=.045, lines=layout, busy=1.4)
    k.vent(b.frame(-33, .22, .045), 0, 0, 2.6, 1.3, 4, z=.12, mat="hull_ochre", across=False)
    k.vent(b.frame(-27, .32, .045), 0, 0, 2.0, 1.1, 4, z=.12, mat="hull_ochre", across=False)
    for y in (6.5,):
        k.jet((-48.0, y, 2.6), 3.7, "barrel", 4.6, petals=14)
        n = Body({-44.2: (3.9, 3.9, -3.9, 0, 2.05, 2.05), -43.5: (4.15, 4.15, -4.15, 0, 2.05, 2.05), -39.8: (4.0, 4.0, -4.0, 0, 2.05, 2.05), -38.6: (3.3, 3.3, -3.3, 0, 2.05, 2.05)}, y=y)
        n.rows[:, 1:4] += 2.6
        k.hide(n, -44.2, -38.6, "hull_azure", size=(2.6, 2.), h=.06, lines=layout, busy=1.4)
        for x in (-43.4, -41.2):
            k.band(n, [(x, t / 12 - .5) for t in range(25)], .35, .12, .06, "gun", "Strap")
        for i in range(8):
            a = tau * i / 8
            k.tube([(-39.0, y + cos(a) * 2.5, 2.6 + sin(a) * 2.5), (-36.8, y + cos(a) * 2.9, 2.6 + sin(a) * 2.9), (-34., y + cos(a) * 2.9, 2.6 + sin(a) * 2.9)], .5, ("gun", "pipe")[i % 2], "Feed", 14)
    k.bulkhead(SPINE, -35.3, count=34)
    k.box((-35.2, 0, -7.5), (-32.5, 12.0, 12.5), .3, "under", "Inner")


def nose(k):
    k.prefix = "Nose_"
    k.core(NOSE, 20.1, 47.4, .14, step=1.2)
    k.cover(NOSE, 20, 47.5, 0, .5, "hull_ruby", (4.0, 3.), .045, .016, lines=layout, busy=1.5, decals=(("hatch", 40.5, .36, 2., 1.6, .25), ("facet", 33, .40, 3.6, 2.2, "maroon"), ("slots", 27, .42, 4, 1.4, .6)))
    k.cover(NOSE, 20, 47.5, .504, 1, "hull_maroon", (4.6, 3.4), .045, .016, name="Belly")
    a = lambda x, t, h=.045: NOSE.frame(x, t, h)
    for x, t, c in ((36.5, .36, "lamp_amber"), (41.5, .44, "lamp_green"), (34.0, .46, "lamp_amber"), (44, .30, "lamp_green")):
        k.pill(a(x, t), 0, 0, 1.0, .5, c, "gun")
    k.slab(ccw([(46.2, 0), (48.0, 0), (48.0, 2.9), (47.0, 3.9), (46.2, 3.9)]), -2.6, 1.9, .3, "hull_iron", size=(3, 2), name="Bumper", skip=(0,), lines=layout, busy=.3)
    for i in range(4):
        k.plate(Frame((48.01, .45 + i * .72, -.3), (0, 1, 0), (1, 0, 0)), rect(0, 0, .36, 2.8), .08, .02, "gun", "BumperSlot", far=i % 2 == 0, decals=())
    # Crew dome.
    k.core(GLASS, 30.25, 42.2, .1, "black", step=1.)
    k.cover(GLASS, 30.2, 32.3, 0, .9, "hull_ruby", (3., 2.4), .09, .03, lines=layout, name="Cowl", busy=.8, base=.1, rimline=.1)
    k.cover(GLASS, 32.3, 42.3, 0, .9, "glass", (20, 20), .04, .012, lines=layout, busy=0, name="Glass", tint=(.05, .20, .28), decals=(("hud", 36.5, .07, 1.5, 1.2), ("hud", 35., .32, 1.5, 1.3), ("hud", 39.4, .12, 1.3, 1.), ("ember", 38, .25, 2., .5), ("seat", 34.4, 0, 1.5, 1.5)))
    for pts, w in (([(32.4, t / 10 * .9) for t in range(11)], .7), ([(35.6, 0), (35.6, .22), (33.0, .42)], .42), ([(35.6, .22), (38.6, .30), (38.2, .9)], .42), ([(38.6, .30), (39.6, .14), (39.6, 0)], .42), ([(39.6, .14), (41.9, .20)], .42), ([(33.0, .42), (34.5, .62), (38.2, .62)], .42), ([(42.0, t / 8 * .9) for t in range(9)], .5)):
        k.band(GLASS, pts, w, .16, .08, "hull_ruby", "Frame")
    k.slab(ccw([(28.8, 0), (31.4, 0), (31.4, 1.6), (30.6, 2.3), (28.8, 2.3)]), 9., 12.2, .3, "hull_ruby", size=(2, 2), name="Sill", skip=(0,), lines=layout, busy=.6)


def tanks(k):
    k.prefix = "Tank_"
    k.bulb(-3.0, 27.0, 15.5, 43.3, "hull_moss", z=-4.5, spots=(("facet", 9, .12, 6., 4.6, "lime"), ("facet", 17, -.2, 6., 4.4, "lime"), ("facet", 15, .30, 5., 4., "lime"), ("facet", 7, -.32, 5., 4., "lime")))


def build():
    k = KaturiKit(seed=127, g=3.2)
    for section in (spine, stern, nose, tanks):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-44, -48, 0, .5, .12),), "rust": .45}
SOCKETS = (("Engine_Core_L", (-48.1, 6.5, 2.6), 180), ("Engine_Core_R", (-48.1, -6.5, 2.6), 180), ("Bay_Main_L", (-3., 38.5, 0), 90), ("Bay_Main_R", (-3., -38.5, 0), -90))
COLLISION = [((-42, -16, -8.5), (28, 16, 13.5), 3.), ((24, -11.5, -8.5), (47.8, 11.5, 9.), 4.), ((-48, -11, -1.5), (-41, 11, 6.7), 1.), ((-32, 8, -21), (26, 31, 13), 9.), ((-32, -31, -21), (26, -8, 13), 9.), ((-27, 30, -15), (21, 43, 15), 4.), ((-27, -43, -15), (21, -30, 15), 4.)]
SHOTS = {"concept": ((-3., -42., 128.), (0., -.5, 0), 45), "bow": ((88., -44., 40.), (8., -3., 0), 42), "tail": ((-88, -44, 42.), (-8., -3., 0), 42), "deck": ((34., -42., 36.), (-3., -10., 4), 42)}
