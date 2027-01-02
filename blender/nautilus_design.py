"""Katuri Nautilus: a whale-headed cruiser on twin honeycomb tail limbs, after the concept sheet."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit, Limb

WHALE = Body({-5: (4.5, 5.0, -4.6, 0, 2.5, 2.5), 0: (7.6, 7.4, -6.8, 0, 2.5, 2.5), 8: (10.6, 9.2, -8.6, 0, 2.5, 2.5), 18: (12.3, 9.8, -9.4, 0, 2.4, 2.4), 27: (11.8, 9.3, -9.0, 0, 2.4, 2.4), 34: (9.8, 7.8, -7.7, 0, 2.4, 2.4), 39.5: (7.0, 5.5, -5.6, 0, 2.4, 2.4), 42.8: (4.2, 3.2, -3.4, 0, 2.4, 2.4), 43.9: (2.3, 1.7, -1.9, 0, 2.4, 2.4)})
CHEEK = Limb({f: (7.4 * r, 6.3 * r, -6.3 * r, 0, 2.3, 2.3) for f, r in ((0., .22), (.06, .50), (.16, .78), (.32, .98), (.5, 1.), (.7, .86), (.86, .58), (.96, .30), (1., .16))}, [(-3.0, 7.6, -.3), (4., 10.6, -.3), (12., 11.6, -.3), (20., 10.6, -.3), (28.5, 8.0, -.3)])
TAIL = Limb({0.: (4.0, 3.6, -3.4, 0, 3.2, 3.), .18: (4.3, 3.7, -3.5, 0, 3.2, 3.), .40: (5.6, 3.9, -3.7, 0, 3.4, 3.), .65: (6.6, 3.9, -3.7, 0, 3.4, 3.), .86: (6.2, 3.4, -3.2, 0, 3.4, 3.), 1.: (4.2, 2.4, -2.3, 0, 3.4, 3.)}, [(0., 2.6, 0), (-8., 3.8, 0), (-15., 7.3, 0), (-23., 11.2, 0), (-31.5, 12.0, 0), (-40.5, 8.2, 0)])
FIN = Limb({0.: (5.4, 3.2, -3.2, 0, 2.2, 2.2), .30: (5.6, 3.3, -3.3, 0, 2.2, 2.2), .55: (4.8, 2.9, -2.9, 0, 2.2, 2.2), .80: (3.1, 2.0, -2.0, 0, 2.2, 2.2), .94: (1.5, 1.0, -1.0, 0, 2.2, 2.2), 1.: (.4, .3, -.3, 0, 2.2, 2.2)}, [(-8., 6.5, -1.), (-9.6, 18., -1.), (-11.3, 29.6, -1.)], side=(1, 0, 0))
BACK = Body({-15.0: (4.3, 9.7, 5., 7.2, 4., 3.), -13.6: (4.8, 10.3, 5., 7.2, 4., 3.), -4: (5.7, 10.7, 5., 7.2, 4., 3.), 8: (7.0, 11.0, 5., 7.2, 4., 3.), 17: (7.3, 11.0, 5., 7.2, 4., 3.), 21.5: (6.7, 10.8, 5., 7.2, 3.8, 3.), 24.6: (4.9, 10.2, 5., 7.2, 3.4, 3.), 26.3: (2.7, 9.3, 5., 7.2, 3., 3.), 26.9: (.8, 8.4, 6., 7.2, 2.6, 2.6)})
J_Y = 21.3


def hull(k):
    k.prefix = "Hull_"
    k.core(WHALE, -4.9, 43.7, .3, step=.9)
    k.cover(WHALE, 21.5, 43.9, 0, .5, "hull_magenta", (4.2, 3.0), .04, .015, lines=layout, busy=1.4, name="Brow", decals=(("facet", 36.5, .40, 3.4, 2.4, "maroon"), ("hatch", 31, .42, 2.6, 2., .3), ("slots", 26, .36, 5, 1.6, .6)))
    k.cover(WHALE, -5, 21.4, 0, .5, "hull_magenta", (4.2, 3.0), .04, .015, lines=layout, busy=1.2)
    k.cover(WHALE, -5, 43.9, .504, 1, "hull_magenta", (4.6, 3.4), .04, .015, name="Belly")
    C = CHEEK.length
    k.hide(CHEEK, 0, C, "hull_magenta", size=(4., 3.), h=.04, lines=layout, busy=1.4, top=dict(decals=(("facet", 14, -.3, 4., 3., "maroon"), ("slots", 16, -.05, 5, 2., .9), ("hatch", 9.5, -.28, 2.6, 2.2, .3), ("facet", 21, -.25, 3., 2.4, "ruby"))))
    k.band(CHEEK, [(C * .70, t / 12 - .5) for t in range(7)], .55, .2, .1, "hull_maroon", "Seam")
    c = lambda s, t, h=.04: CHEEK.frame(s, t, h)
    k.stud(c(7.2, -.16), 0, 0, 1.45, "hull_magenta", "hull_ruby")
    k.slab(ccw([(9.5, 18.0), (14.5, 18.0), (14.0, 19.7), (10.2, 19.7)]), -2., 1.2, .4, "hull_magenta", size=(2., 1.5), name="Sponson", lines=layout, busy=.5)
    k.vent(Frame((12.1, 19.72, -.4), (1, 0, 0), (0, 1, 0)), 0, 0, 2.6, 1.6, 6, z=.15, mat="hull_maroon")
    for s, t, col in ((11, -.42, "lamp_blue"), (18, -.33, "lamp_blue"), (19.2, -.33, "lamp_blue"), (24.5, -.44, "lamp_amber"), (4.2, -.40, "lamp_amber"), (22, -.1, "lamp_green")):
        k.pill(c(s, t), 0, 0, 1.0, .28, col, "gun")
    a = lambda x, t, h=.04: WHALE.frame(x, t, h)
    for x, t, col in ((36.2, .47, "lamp_amber"), (31.0, .485, "lamp_blue"), (40.0, .36, "lamp_red"), (24.5, .30, "lamp_green")):
        k.pill(a(x, t), 0, 0, 1.1, .26, col, "gun")
    k.plate(a(31.5, .53), rounded(0, 0, 5.4, .8, .2), .06, .02, "gun", "Slot", decals=())
    k.ring(Frame((43.85, 0, -.1), (0, 1, 0), (1, 0, 0)), rounded(0, 0, 4.75, 3.7, 1.5, 3), rounded(0, 0, 2.9, 1.2, .3, 3), .3, .1, "hull_magenta", "Mouth", base=.5, solo=True)
    k.plate(Frame((43.85, 0, -.1), (0, 1, 0), (1, 0, 0)), rounded(0, 0, 3.0, 1.3, .3, 2), .1, .03, "glass", "Lens", tint=(.03, .2, .3), decals=(), solo=True)
    # Turrets on race rings and round sensor ports.
    f = a(28.6, .245)
    k.lathe(f.o, (0, 0, 1), [(-1.2, 0), (-1.2, 1.9), (.35, 1.9), (.5, 1.6), (.5, 0)], "hull_maroon", "Race", 36)
    k.turret(vec(f.o) + vec(0, 0, .5), .92, "frame", "gun")
    k.stud(a(36.6, .28), 0, 0, .62, "gun")
    # Crew dome: six cyan panes.
    X, W = lambda x, t: (x, t), (31.9, 38.0)
    k.cover(WHALE, [(0, 32.1), (.14, 32.1), (.235, 33.6)], [(0, 38.0), (.13, 37.7), (.235, 35.8)], 0, .235, "glass", (9, 9), .10, .03, lines=layout, busy=0, name="Glass", tint=(.03, .34, .46), decals=(("hud", 33.5, .07, 1.3, 1.1), ("hud", 36.2, .07, 1.4, 1.2), ("hud", 34.7, .17, 1.1, 1.0), ("ember", 35.6, .12, 1.6, .4)))
    for pts, w in (([(32.0, 0), (32.0, .145), (33.6, .245), (35.9, .245), (37.8, .135), (38.1, 0)], .55), ([(35.0, 0), (35.0, .12)], .26), ([(33.2, .12), (37.0, .12)], .26), ([(33.2, .12), (32.0, .145)], .26), ([(35.0, .12), (34.7, .245)], .26), ([(37.0, .12), (37.8, .135)], .26)):
        k.band(WHALE, pts, w, .24, .08, "hull_maroon" if w < .4 else "hull_magenta", "Frame")
    k.band(WHALE, [(31.9, .005), (38.0, .005)], .26, .22, .08, "hull_maroon", "Rail", solo=True)


def plate(k):
    """Long dorsal carapace with engraved armour and painted lettering."""
    k.prefix = "Dorsal_"
    k.core(BACK, -14.9, 26.4, .1, step=.9)
    k.cover(BACK, -15.0, 26.9, 0, .78, "hull_magenta", (4.6, 3.), .05, .016, lines=layout, busy=1.5, decals=(("facet", 15.8, .30, 4., 2.4, "maroon"), ("slots", 21.5, .15, 4, 1.8, .8), ("slots", 3., .27, 6, 1.8, .6), ("hatch", -11.2, .18, 3.4, 2.4, .4), ("mark", 24.2, .2, .3, 1.2, "gold"), ("facet", -4, .22, 3.6, 2., "ruby")))

    def f(x, y):
        return BACK.frame(x, BACK.t_of(x, y=y) if y else 0., .05)
    k.plate(f(5.5, 0), rounded(0, 0, 29., .7, .1), .05, .015, "gun", "Groove", solo=True, decals=(), base=.3)
    for i in range(24):
        k.plate(f(-8.2 + i * 1.19, 0).moved(0, 0, .04), rect(0, 0, .5, .5), .07, .02, "hull_maroon", "Tooth", far=i % 3 == 0, solo=True, decals=())
    for i in range(12):
        g = f(4.3 + i * .7, 3.9)
        k.plate(g, rect(0, 0, .74, .42), .05, .012, "gun", "Track", decals=(), base=.1)
        k.plate(g.moved(0, 0, .04), rect(0, 0, .3, .3), .07, .02, "hull_maroon", "Peg", far=i % 3 == 0, decals=())
    k.plate(f(10.2, 2.1), rect(0, 0, 12.6, 1.3), .02, .004, "hull_magenta", "Name", base=.06, unique=True, far=False, decals=(("text", 0, 0, .75, "KATURI FLEET", "white"),))
    k.plate(f(-3.5, 1.9), rect(0, 0, 6.5, 1.3), .02, .004, "hull_magenta", "Number", base=.06, unique=True, far=False, decals=(("text", 0, 0, .75, "RS-02", "white"),))
    k.stud(f(17.5, 1.3), 0, 0, .5, "steel")
    for x, y, c in ((-13.6, 2.6, "lamp_amber"), (19.8, 5.2, "lamp_green"), (24.8, 1.0, "lamp_amber")):
        k.pill(f(x, y), 0, 0, .8, .28, c, "gun")
    for x, y, w, h in ((19.8, 2.2, 2.0, 1.6), (-.8, 3.9, 2.4, 1.2), (20.6, 4.2, 1.6, 1.)):
        k.pod(f(x, y), 0, 0, w, h, .12, .04, "hull_magenta", .25)
    s = Frame((-14.95, 0, 7.4), (0, 1, 0), (-1, 0, 0))
    k.ring(s, rounded(0, 0, 6.2, 3.2, .7, 2), rounded(0, 0, 5.4, 2.4, .4, 2), .25, .08, "hull_magenta", "Stern", base=.4, solo=True)
    for i in range(6):
        k.plate(s.moved(-2.2 + i * .88, 0), rect(0, 0, .5, 2.3), .15, .05, "hull_maroon", "SternFin", far=i % 2 == 0, solo=True, decals=())


def tail(k):
    k.prefix = "Tail_"
    L = TAIL.length
    k.core(TAIL, .01, L - .01, .14, step=.9)
    k.cover(TAIL, 0, 17.5, -.5, .5, "hull_ember", (3.4, 2.6), .04, .015, lines=layout, busy=1.5, decals=(("facet", 11, .1, 3., 2.2, "scarlet"), ("print", 13.5, -.25, 1.4, .5), ("slots", 9, -.2, 4, 1.2, .6)))
    k.cover(TAIL, 17.55, L, -.5, .5, "hull_ember", (4.6, 4.2), .04, .015, busy=.8, name="Comb", decals=(("facet", 24, .0, 4.2, 4., "gold"), ("facet", 30.5, .08, 4., 3.6, "coral"), ("facet", 35.5, -.05, 3.8, 3.6, "gold"), ("facet", 20, -.2, 3., 2.4, "scarlet"), ("mark", L - 3.5, .1, .6, .5, "gold")))
    k.cover(TAIL, 0, L, .504, 1.496, "hull_ember", (4.6, 3.6), .04, .015, name="Belly")
    a = lambda s, t, h=.04: TAIL.frame(s, t, h)
    # Path runs aft, so t < 0 faces outboard and t > 0 the inner cut.
    k.cover(TAIL, L - 5.0, L, .30, .5, "hull_ochre", (2.5, 2.), .22, .07, base=.1, name="Tip", lines=layout, busy=.3)
    e = Frame(TAIL.point(L), TAIL.axes(L)[0], TAIL.heading(L))
    k.ring(e, rounded(0, 0, 8.3, 4.5, 1.2, 2), rounded(0, 0, 6.8, 2.9, .6, 2), .35, .1, "hull_ochre", "End", base=.5)
    for i in range(8):
        k.plate(e.moved(-2.8 + i * .8, 0), rect(0, 0, .45, 2.8), .2, .05, "gun", "EndFin", far=i % 2 == 0, decals=())
    for i in range(10):
        s = 20. + i * 1.75
        k.pod(a(s, .5), 0, .2, 1.45, 2.4 if i % 3 else 1.6, .25 + .12 * (i % 2), .08, ("gun", "frame")[i % 2], .2, far=i % 2 == 0)
    k.band(TAIL, [(19.0, .36), (L - 5.2, .36)], .5, .3, .1, "hull_ochre", "Gutter")
    for i in range(9):
        k.plate(a(24 + i * 1.05, .31), rect(0, 0, .45, .8), .09, .03, "hull_ochre", "Tally", far=i % 2 == 0, decals=())
        k.plate(a(L - 12.5 + i * 1.15, -.33), rect(0, 0, .55, 1.5), .10, .03, "hull_gold" if i % 2 else "gun", "Cleat", far=i % 2 == 0, decals=())
    k.stud(a(15.5, .0), 0, 0, 1.55, "hull_ember", "hull_scarlet")
    f = a(27.5, -.26)
    k.plate(f, rounded(0, 0, 6.0, 3.2, 1.0), .28, .09, "hull_ochre", "Patch", base=.4, decals=(("hatch", 0, 0, 4., 2.2, .5),))
    k.vent(f.moved(0, 0, .28), .2, .2, 1.8, 1.4, 6, z=.12, mat="hull_ochre", across=False)
    for s, t, c in ((L - 3.2, .22, "lamp_amber"), (L - 4.2, -.42, "lamp_red"), (5.8, .3, "lamp_red"), (12., -.42, "lamp_amber")):
        k.pill(a(s, t), 0, 0, .9, .26, c, "gun")
    for d in (-.85, .85):  # Coolant hoops into the engine boxes.
        x = -27.5 + d
        k.tube([(x, 15.2, 3.4), (x, 16.3, 4.9), (x, 18.3, 4.9), (x, 19.0, 3.4)], .46, "steel", "Hoop", 14, .6, steps=6)
        for y, z in ((15.55, 3.95), (18.72, 4.05)):
            k.lathe((x, y, z), (0, .5 if y < 17 else -.5, .8), [(0, 0), (0, .68), (.45, .68), (.45, 0)], "frame", "Union", 18)
    # Works below the joint to the head.
    k.box((-9, 0, -4.2), (2, 7.5, 2.8), .4, "under", "Joint")
    for i in range(5):
        k.tube([(-12 + i * 2.2, 5., -1.8 - .3 * (i % 2)), (-11 + i * 2.2, 8.8, -2.2), (-9 + i * 2.2, 10.2, -2.2)], .4, ("gun", "pipe", "frame")[i % 3], "Duct", 12, .5)


def fins(k):
    k.prefix = "Fin_"
    L = FIN.length
    k.core(FIN, .01, L - .01, .1, step=.9)
    k.cover(FIN, 0, L * .36, -.5, .5, "hull_teal", (3., 2.4), .18, .05, base=.1, rimline=.12, lines=layout, busy=1.4, name="Root", decals=(("facet", 5, .15, 2.4, 1.8, "azure"), ("slots", 6, -.2, 4, 1., .5)))
    k.cover(FIN, 0, L * .36, .504, 1.496, "hull_teal", (3., 2.4), .18, .05, base=.1, rimline=.12, lines=layout, name="RootLow")
    k.cover(FIN, L * .37, L, -.5, .5, "hull_teal", (3.4, 2.6), .04, .015, lines=layout, busy=1.2, decals=(("facet", 18, -.2, 2.6, 2., "azure"), ("print", 10.5, 0, 1.2, .4)))
    k.cover(FIN, L * .37, L, .504, 1.496, "hull_teal", (3.4, 2.6), .04, .015, name="Belly")
    a = lambda s, t, h=.04: FIN.frame(s, t, h)
    f = a(L * .56, 0)
    k.plate(f, rounded(0, 0, 4.4, 3.6, 1.1), .10, .035, "hull_teal", "EyePlate", base=.3, decals=())
    k.lathe(f.at(0, 0, .1), f.n, [(-.3, 0), (-.3, 1.45), (.18, 1.45), (.38, 1.25), (.38, .95), (.1, .9), (.1, 0)], "steel", "EyeRing", 32)
    k.lathe(f.at(0, 0, .1), f.n, [(0, 0), (0, .92), (.2, .8), (.42, .45), (.48, 0)], "blue_glow", "Eye", 26)
    for v in (-2.5, 2.5):
        for u in (-1.1, 0, 1.1):
            k.stud(a(L * .56 + u, v / 9.5), 0, 0, .28, "gun")
    for s, t, c in ((5.5, .1, "lamp_green"), (5.5, -.02, "lamp_green"), (L * .74, .12, "lamp_blue"), (L * .74, -.12, "lamp_blue"), (L * .88, 0, "lamp_green"), (13, .46, "lamp_green"), (18, -.46, "lamp_red"), (9.5, -.44, "lamp_green")):
        k.dome(a(s, t, .18 if s < L * .36 else .04), 0, 0, .28, c)


def engines(k):
    """Crimson radiator boxes with teal drives."""
    k.prefix = "Engine_"
    k.jet((-43.9, J_Y, -.6), 4.6, "hull_azure", 6.6, petals=12)
    k.lathe((-37.6, J_Y, -.6), (1, 0, 0), [(0, 0), (0, 4.3), (.3, 4.9), (1.3, 4.9), (1.6, 4.4), (1.6, 0)], "steel", "Gland", 44)
    plan = ccw([(-36.6, 16.6), (-19.5, 16.6), (-19.5, 27.6), (-22.0, 29.2), (-27.4, 29.2), (-28.4, 30.6), (-35.2, 30.6), (-36.6, 29.2)])
    k.slab(plan, -5.4, 1.6, .7, "hull_ruby", size=(3.2, 2.4), h=.04, c=.015, name="Box", lines=layout, busy=1.4, decals=(("hatch", -33.8, 27.8, 2., 2.4, .3), ("facet", -25, 27.6, 3., 1.8, "maroon")))
    k.slab(ccw([(-36.0, 17.4), (-29.2, 17.4), (-28.2, 19.), (-28.2, 25.6), (-29.4, 27.), (-36.0, 27.)]), 1.4, 3.9, .6, "hull_ruby", size=(2.8, 2.), h=.04, c=.015, name="Hump", lines=layout, busy=1.2, decals=(("slots", -31., 24.6, 5, 1.6, .7),))
    f = Frame((0, 0, 1.65), (1, 0, 0), (0, 0, 1))
    for i in range(7):  # Radiator fins on deck and flank.
        k.slab(rect(-23.8, 22.2 + i * .92, 7.6, .5), 1.2, 2.55, .12, "hull_ruby", size=(9, 9), name="Fin", busy=0, lines=layout, belly=False, core="hull_maroon")
    for i in range(6):
        k.plate(Frame((-24.4, 29.0, -4.4 + i * .95), (1, 0, 0), (0, 1, 0)), rect(0, 0, 4.9, .46), .8, .12, "hull_ruby", "SideFin", base=.3, decals=())
    front = Frame((-19.45, 22.2, -1.9), (0, 1, 0), (1, 0, 0))
    k.ring(front, rounded(0, 0, 9.6, 6.0, 1.2), rounded(0, 0, 8.3, 4.7, .8), .7, .2, "hull_ruby", "Intake", base=.4)
    k.plate(front, rounded(0, 0, 8.4, 4.8, .8), .05, .01, "black", "IntakeWell", decals=())
    for i in range(11):
        k.plate(front.moved(-3.7 + i * .74, 0), rect(0, 0, .28, 4.5), .45, .08, "gun", "Blade", far=i % 2 == 0, decals=())
    # Pipework between box and limb.
    for z, r, m, y in ((2.2, .62, "hull_ruby", 20.5), (2.35, .42, "gun", 19.2), (2.1, .5, "hull_scarlet", 17.9)):
        k.tube([(-28.6, y, z), (-21.4, y, z), (-20.6, y, 1.2)], r, m, "Main", 16, .5)
        for x in (-26.6, -23.4):
            k.lathe((x, y, z), (1, 0, 0), [(0, 0), (0, r * 1.3), (.5, r * 1.3), (.5, 0)], "steel", "Union", 20)
    for y in (18.6, 21.2):
        k.shell(-35.6, -30.2, y, 4.1, .6, .6, "hull_scarlet", size=(3, 2), lines=layout, busy=0, belly=False)
    for y in (28.0,):
        k.shell(-35.4, -30.0, y, 1.9, .62, .62, "hull_scarlet", size=(3, 2), lines=layout, busy=0, belly=False)
    k.vent(f.moved(0, 0, 2.3), -31.6, 23.2, 2.4, 1.6, 6, z=.14, mat="hull_ruby", across=False)
    k.slab(ccw([(-36, 12.), (-22, 12.), (-22, 17.), (-36, 17.)]), -3.2, .6, .3, "gun", size=(3, 2), name="Pylon", lines=layout, busy=1.)


def build():
    k = KaturiKit(seed=109, g=2.9)
    for section in (hull, plate, tail, fins, engines):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-38.5, -43.9, 0, .5, .12),), "rust": .3}
SOCKETS = (("Engine_Wing_L", (-44.0, J_Y, -.6), 180), ("Engine_Wing_R", (-44.0, -J_Y, -.6), 180), ("Weapon_Turret_L", (32.6, 7.6, 9.2), 0), ("Weapon_Turret_R", (32.6, -7.6, 9.2), 0))
COLLISION = [((-4, -12, -9), (34, 12, 9.5), 4.), ((34, -8, -6), (43.8, 8, 6.5), 2.5), ((-1, 8, -6), (24, 18.5, 6), 3.), ((-1, -18.5, -6), (24, -8, 6), 3.), ((-15, -6, 3), (26, 6, 11.2), 1.), ((-40, 4, -3.6), (-14, 18, 3.9), 2.), ((-40, -18, -3.6), (-14, -4, 3.9), 2.),
             ((-43.8, 16.5, -5.6), (-19.5, 30.5, 3.8), 1.5), ((-43.8, -30.5, -5.6), (-19.5, -16.5, 3.8), 1.5), ((-14.5, 7, -4), (-3.5, 27, 2.2), 1.5), ((-14.5, -27, -4), (-3.5, -7, 2.2), 1.5)]
SHOTS = {"concept": ((-3., -38., 110.), (0., -.5, 0), 45), "bow": ((74., -36., 30.), (10., -3., 0), 44), "tail": ((-74, -36, 32.), (-14., -3., 0), 44), "deck": ((8., -42., 30.), (-18., -10., 0), 42)}
