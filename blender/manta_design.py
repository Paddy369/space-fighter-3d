"""Katuri Manta: an anchor-winged frigate with a round head on a long neck, after the concept sheet."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, ngon, rect, rounded, vec
from katuri_kit import KaturiKit, Limb, wing

WING, Y = wing([(0., -22.5, 1.0, 0, 5.2, 4.6), (6, -23.0, .5, 0, 4.9, 4.4), (11, -24.6, -6.0, 0, 4.3, 3.9), (17, -27.6, -11.3, 0, 3.8, 3.5), (24, -31.2, -13.0, 0, 3.7, 3.5), (30, -34.0, -10.8, 0, 4.1, 3.9), (35, -34.6, -6.2, 0, 4.4, 4.1), (39, -31.5, -6.6, 0, 3.9, 3.7), (42, -26.5, -11.5, 0, 2.6, 2.5), (43.1, -21.5, -17., 0, 1.0, 1.0)], 2.5)
NECK = Body({-10: (5.5, 4.4, -4.2, 0, 2.5, 2.5), -3: (5.9, 4.0, -4.0, 0, 2.5, 2.5), 3: (5.0, 3.6, -3.7, 0, 2.5, 2.5), 9: (4.5, 3.4, -3.5, 0, 2.5, 2.5), 13.5: (4.4, 3.3, -3.4, 0, 2.5, 2.5)})
COLLAR = Body({16.5: (4.3, 3.3, -3.4, 0, 2.5, 2.5), 19: (4.9, 3.7, -3.7, 0, 2.5, 2.5), 22.5: (6.4, 4.5, -4.3, 0, 2.5, 2.5)})
HEAD = Body({21.2: (6.3, 4.6, -4.4, 0, 2.3, 2.3), 23: (8.2, 5.8, -5.4, 0, 2.3, 2.3), 26: (9.7, 6.9, -6.2, 0, 2.3, 2.3), 29.5: (10.3, 7.3, -6.5, 0, 2.3, 2.3), 33: (9.5, 6.7, -6.0, 0, 2.3, 2.3), 36.5: (7.4, 5.1, -4.7, 0, 2.2, 2.2), 39: (4.6, 3.0, -2.9, 0, 2.2, 2.2), 40.4: (1.6, 1.0, -1.0, 0, 2.1, 2.1), 40.7: (.2, .15, -.15, 0, 2.1, 2.1)})
RIDGE = Body({-24.0: (5.6, 6.4, 2., 3., 3., 2.5), -22.6: (6.3, 7.1, 2., 3., 3., 2.5), -16: (4.8, 7.0, 2., 3., 2.8, 2.5), -9: (3.0, 6.3, 2., 3., 2.6, 2.5), -3: (2.0, 5.5, 2., 3., 2.5, 2.5), 6: (1.55, 4.8, 2., 3., 2.5, 2.5), 17: (1.35, 4.5, 2., 3., 2.5, 2.5), 22.2: (1.05, 5.4, 3., 4., 2.5, 2.5)})
E_Y, P_X, P_Y, G_Y = 20.5, 23.5, 18.2, 36.2


def wings(k):
    k.prefix = "Wing_"
    L = WING.length
    k.hide(WING, .0, L, "hull_scarlet", size=(4.2, 3.0), h=.035, lines=layout, busy=1.5, top=dict(decals=(
        ("facet", Y(13.5), .22, 3.2, 4.2, "gold"), ("facet", Y(17.0), -.02, 2.8, 4.6, "gold"), ("facet", Y(20.0), -.28, 2.4, 4.0, "gold"),
        ("facet", Y(33.5), -.22, 4.6, 4.0, "gold"), ("facet", Y(38.0), -.20, 3.0, 3.4, "ochre"), ("facet", Y(29.0), .30, 3.0, 2.6, "gold"), ("facet", Y(25.5), .12, 5.0, 5.2, "ember"), ("facet", Y(32.0), .05, 4.0, 4.0, "ember"),
        ("hatch", Y(23.5), -.12, 3.6, 4.0, .5), ("slots", Y(30.5), .10, 3, 1.4, .7), ("slots", Y(21.0), .28, 5, 1.6, .5), ("print", Y(36.5), -.3, 1.2, .3))))
    at = lambda y, t, h=.035: WING.frame(Y(y), t, h)
    for i, y in enumerate((8.3, 10.9, 13.5)):  # Gill intakes.
        f = at(y, .10 - i * .02)
        k.ring(f, rounded(0, 0, 1.7, 5.0, .55, 2), rounded(0, 0, 1.25, 4.5, .4, 2), .16, .05, "hull_scarlet", "GillRim", base=.3, far=True)
        k.plate(f, rounded(0, 0, 1.3, 4.55, .4, 2), .03, .01, "black", "GillWell", decals=())
        for j in range(8):
            k.plate(f.moved(0, -1.9 + j * .54), rect(0, 0, 1.2, .26), .10, .03, "hull_ochre", "GillFin", far=j % 2 == 0, decals=())
    k.grille(at(26.5, -.10), 0, 0, 1.2, 1.9, 5, "lamp_amber")
    for y in (15.8, 21.5, 23.6):  # Trailing edge bellows.
        for i in range(3):
            k.band(WING, [(Y(y) + i * .55, -.5 + t / 16) for t in range(-4, 5)], .34, .28, .1, "gun", "Bellows")
    for y, t in ((9, .5), (13, .5), (17, .5), (21, .5), (26, .5)):  # Lit works along the inner curve.
        f = at(y, t)
        k.plate(f, rounded(0, 0, 2.9, 1.5, .25), .04, .01, "gun", "Works", base=.3, decals=())
        k.vent(f, -.4, 0, 1.5, .9, 5, z=.15, mat="frame", across=False)
        k.lamp(f, .95, .2, .5, .16, .09, "lamp_green")
    for y, t, c in ((33, .46, "lamp_green"), (41, .05, "lamp_green"), (40.5, -.35, "lamp_green"), (37, -.46, "lamp_red")):
        k.pill(at(y, t), 0, 0, .8, .22, c, "gun")
    k.stud(at(19.5, -.2), 0, 0, .55, "hull_scarlet")
    # Wingtip cannon sunk in a dark trough.
    k.shell(-21., -2.6, G_Y, 0., 3.9, 4.75, "hull_scarlet", p=3., nose=.22, tail=.5, size=(4, 3), h=.035, lines=layout, busy=.8)
    g = Frame((0, G_Y, 4.75), (1, 0, 0), (0, 0, 1))
    k.plate(g, rounded(-9.2, 0, 11.4, 3.7, 1.6, 4), .03, .01, "black", "Trough", base=.7, decals=())
    ax, z = (1, 0, 0), 3.9
    k.lathe((-14.0, G_Y, z), ax, [(0, 0), (0, 1.35), (.5, 1.5), (3.0, 1.5), (3.1, 1.25), (4.0, 1.25), (4.1, 1.62), (9.6, 1.62), (9.7, 1.3), (10.4, 1.3), (10.5, 2.1), (11.0, 2.3), (14.6, 2.3), (15.0, 2.05), (15.0, 1.6), (12.4, 1.35), (12.4, 0)], "hull_azure", "Cannon", 44)
    k.lathe((-1.5, G_Y, z), ax, [(0, 0), (0, 1.3), (.5, .8), (.6, 0)], "blue_glow", "CannonBore", 28)
    for i in range(7):
        k.lathe((-13.4 + i * .42, G_Y, z), ax, [(0, 1.4), (0, 1.66), (.2, 1.66), (.2, 1.4)], "gun", "Coil", 30, closed=True)
    for a in (-.9, 0, .9):
        n = vec(0, sin(a), cos(a))
        b = Frame(vec(-7.2, G_Y, z) + n * 1.62, ax, n)
        k.pod(b, 0, 0, 3.8, .95, .10, .03, "gun", .15)
        k.pod(b.moved(0, 0, .10), 0, 0, 2.9, .5, .06, .02, "frame", .1)
        k.pod(Frame(vec(-1.3, G_Y, z) + n * 2.3, ax, n), 0, 0, 1.9, .9, .08, .03, "hull_indigo", .15)


def body(k):
    k.prefix = "Neck_"
    k.core(NECK, -9.9, 13.4, .1, step=.9)
    k.cover(NECK, -10, 13.5, 0, .5, "hull_scarlet", (3.8, 2.6), .035, .014, lines=layout, busy=1.3, decals=(("facet", 6, .36, 3.2, 1.8, "ember"), ("hatch", 1.5, .42, 3., 1.5, .3)))
    k.cover(NECK, -10, 13.5, .504, 1, "hull_scarlet", (4.2, 3.), .035, .014, name="Belly")
    a = lambda x, t, h=.035: NECK.frame(x, t, h)
    for x, t in ((2.2, .5), (7.5, .5)):
        k.plate(a(x, t), rounded(0, 0, 3.6, 1.5, .3), .04, .01, "gun", "Works", decals=())
        k.vent(a(x, t), 0, 0, 2.6, .9, 9, z=.15, mat="frame", across=False)
    k.stud(a(-1.2, .30), 0, 0, .5, "steel")
    k.stud(a(.4, .30), 0, 0, .5, "steel")
    # Exposed trunk between neck and head.
    k.lathe((13.2, 0, 0), (1, 0, 0), [(0, 0), (0, 3.0), (3.6, 3.0), (3.6, 0)], "under", "Trunk", 32)
    for i in range(9):
        an = pi * i / 8 - pi / 2
        n = vec(0, cos(an), sin(an))
        k.tube([vec(13.2, 0, 0) + n * 3.05, vec(16.8, 0, 0) + n * 3.05], .24 if i % 2 else .34, ("steel", "gun", "pipe")[i % 3], "Conduit", 12)
        k.lathe(vec(14.6, 0, 0) + n * 3.05, (1, 0, 0), [(0, 0), (0, .46), (.5, .46), (.5, 0)], "frame", "Union", 14, far=False)
    k.core(COLLAR, 16.6, 22.4, .1, step=.9)
    k.cover(COLLAR, 16.5, 22.5, 0, 1, "hull_scarlet", (3.2, 2.4), .035, .014, lines=layout, name="Collar", decals=(("facet", 19.7, .17, 2.8, 3.2, "gold"), ("hatch", 19.5, .42, 1.6, 1.2, .2)))
    # Dorsal ridge tapers forward into the head.
    k.prefix = "Ridge_"
    k.core(RIDGE, -23.9, 22.1, .1, step=.9)
    k.cover(RIDGE, -24.0, -4.0, 0, .62, "hull_ember", (4.2, 2.8), .035, .014, lines=layout, busy=1.4, decals=(("facet", -19, .2, 4., 2.6, "ember"), ("slots", -12., .22, 6, 2.0, .6)))
    k.cover(RIDGE, -3.9, 22.2, 0, .62, "hull_coral", (3.6, 2.), .05, .016, lines=layout, busy=.8, name="Spar", decals=(("facet", 20.8, 0, 1.5, 1.5, "gold"),))
    b = lambda x, t, h=.035: RIDGE.frame(x, t, h)
    s = Frame((-24.0, 0, 4.4), (0, 1, 0), (-1, 0, 0))  # Louvred stern.
    k.ring(s, rounded(0, 0, 9.0, 2.7, .9, 2), rounded(0, 0, 8.2, 1.9, .6, 2), .3, .1, "hull_ember", "Stern", base=.3, solo=True)
    for i in range(9):
        k.plate(s.moved(-3.6 + i * .9, 0), rect(0, 0, .5, 1.8), .18, .05, "frame", "SternFin", far=i % 2 == 0, solo=True, decals=())
    k.vent(b(-15.5, .0), 0, 0, 5.4, 1.1, 13, z=.12, mat="hull_ember", across=False)
    k.grille(b(-8.2, .12), 0, 0, .9, .7, 2)
    for x in (-1.5, 4.5, 9.5, 14.5):
        k.pod(b(x, .0, .05), 0, 0, 2.0, .7, .10, .03, "hull_coral", .15, solo=True)
        k.pod(b(x, .0, .15), 0, 0, 1.3, .22, .03, .01, "gun", .05, solo=True)
    for x in (-5.5, 1.5, 12):
        k.band(RIDGE, [(x, t / 8 * .6) for t in range(9)], .6, .12, .06, "hull_ember", "Hoop")


def head(k):
    k.prefix = "Head_"
    k.core(HEAD, 21.3, 40.3, .12, step=.9)
    k.cover(HEAD, 21.2, 32.2, 0, .5, "hull_scarlet", (3.6, 2.8), .035, .014, lines=layout, busy=1.4, decals=(("facet", 27.5, .32, 2.8, 2.2, "ember"), ("hatch", 30.3, .36, 2.0, 1.8, .3), ("slots", 24.6, .32, 4, 1.2, .5)))
    k.cover(HEAD, 21.2, 40.7, .504, 1, "hull_scarlet", (4., 3.), .035, .014, name="Belly")
    k.cover(HEAD, 32.25, 40.7, 0, .5, "hull_scarlet", (3.2, 2.4), .035, .014, lines=layout, busy=.6, name="Face", decals=(("mark", 35.5, .44, .8, .2, "gold"),))
    b = lambda x, t, h=.035: HEAD.frame(x, t, h)
    k.band(HEAD, [(21.6, t / 12) for t in range(13)], .8, .22, .1, "hull_ember", "Lip")
    k.lathe(b(27.2, 0, 0).o, (0, 0, 1), [(-.4, 0), (-.4, 2.9), (.20, 2.9), (.42, 2.6), (.42, 2.0), (.28, 1.9), (.28, 0)], "hull_scarlet", "Hub", 40)
    k.pod(b(27.2, 0, .28), 0, 0, 2.5, 2.1, .16, .06, "hull_coral", .5, solo=True)
    # Dark panes in raised frames.
    for rear, front, t0, t1, solo in ((33.6, 36.9, 0, .13, True), ([(.17, 32.9), (.37, 32.9)], [(.17, 36.5), (.30, 35.6), (.37, 34.4)], .17, .37, False)):
        k.cover(HEAD, rear, front, t0, t1, "glass", (9, 9), .09, .02, name="Pane", tint=(.05, .16, .21), lines=layout, busy=0, decals=(("hud", 35.2 if solo else 34.4, .06 if solo else .25, 1.0, .8), ("ember", 35.8, .06 if solo else .22, 1.4, .3)))
    for path in ([(33.45, 0), (33.45, .14), (37.05, .14), (37.05, 0)], [(32.75, .165), (32.75, .38), (34.4, .38), (35.7, .305), (36.65, .165), (32.75, .165)]):
        k.band(HEAD, path, .42, .20, .08, "hull_ember", "Frame")
    for x, t, c in ((29.2, .44, "lamp_green"), (37.6, .40, "lamp_green"), (34.5, .46, "lamp_amber"), (25.0, .24, "lamp_green")):
        k.pill(b(x, t), 0, 0, .8, .24, c, "gun")
    for x in (26, 32):
        k.plate(b(x, .56), rounded(0, 0, 3.6, .9, .2), .05, .015, "gun", "Slot", decals=())


def pods(k):
    k.prefix = "Pod_"
    # Lattice struts to the teal sensor pods.
    for dx in (-.9, .9):
        k.slab(ccw([(27.2 + dx - .5, 8.6), (27.2 + dx + .5, 8.6), (25.0 + dx + .5, 14.2), (25.0 + dx - .5, 14.2)]), -.75, .75, .16, "frame", size=(2, 1), name="Strut", lines=layout, busy=.5)
    for i in range(6):
        y = 9.4 + i * .75
        k.box((27.0 - i * .30 - .8, y - .14, -.45), (27.0 - i * .30 + .8, y + .14, .45), .05, "gun", "Rung")
    p = Limb({f: (6.2 * r, 2.5 * r ** .8, -2.3 * r ** .8, 0, 2.3, 2.3) for f, r in ((0., .25), (.05, .52), (.14, .78), (.3, .97), (.45, 1.), (.62, .95), (.78, .80), (.9, .58), (.97, .36), (1., .18))}, [(24.2, 11.9, 0), (23.0, 18.2, 0), (21.8, 24.6, 0)], side=(1, 0, 0))
    M = p.length
    k.hide(p, 0, M, "hull_teal", size=(3.2, 2.4), h=.035, lines=layout, busy=.8, top=dict(decals=(("facet", 3.4, -.2, 2.2, 1.6, "azure"), ("facet", 9.0, .2, 2., 1.6, "azure"), ("slots", 10., -.1, 4, 1.2, .5))))
    c = Frame((23.0, 18.2, 2.535), (1, 0, 0), (0, 0, 1))
    k.ring(c, rounded(0, 0, 5.6, 4.4, 1.5, 4), rounded(0, 0, 5.2, 4.0, 1.4, 4), .05, .02, "hull_azure", "Crown", base=.4)
    k.pod(c, 0, 0, 2.9, 1.8, .14, .05, "hull_teal", .5)
    for i in range(8):
        a = tau * i / 8 + .3
        k.pod(Frame(p.at(M * (.5 + .27 * sin(a)), cos(a) * .17, .03), (1, 0, 0), p.normal(M * (.5 + .27 * sin(a)), cos(a) * .17)), 0, 0, .7, .5, .08, .03, "gun", .08)
    for s, t in ((M * .35, -.47), (M * .8, -.44), (M * .72, .46)):
        k.pill(p.frame(s, t, .035), 0, 0, 1.3, .2, "lamp_blue", "gun")


def engines(k):
    k.prefix = "Engine_"
    k.jet((-40.5, E_Y, 0), 3.9, "barrel", 5.0, petals=14)
    b = Body({-36.4: (4.25, 4.25, -4.25, 0, 2.05, 2.05), -35.4: (4.6, 4.6, -4.6, 0, 2.05, 2.05), -26.2: (4.5, 4.5, -4.5, 0, 2.05, 2.05), -25.2: (4.0, 4.0, -4.0, 0, 2.05, 2.05)}, y=E_Y)
    k.hide(b, -36.4, -25.2, "hull_azure", size=(3., 2.2), h=.05, lines=layout, busy=1.5, top=dict(decals=(("facet", -30.5, .28, 2.6, 1.8, "teal"), ("slots", -28., .1, 4, 1.2, .5))))
    for x in (-35.6, -34.4, -27.0):
        k.band(b, [(x, t / 12 - .5) for t in range(25)], .5, .16, .08, "hull_azure", "Strap")
    k.pod(b.frame(-31., .12, .05), 0, 0, 4.4, 2.3, .28, .1, "hull_indigo", .4)
    k.pod(b.frame(-31., .12, .33), 1.5, 0, .5, .9, .06, .02, "gun", .1)
    k.lathe((-25.6, E_Y, 0), (1, 0, 0), [(0, 0), (0, 3.4), (1.0, 3.2), (1.0, 0)], "steel", "Gland", 36)
    for i in range(10):
        a = tau * i / 10
        k.rod((-25.2, E_Y + cos(a) * 2.5, sin(a) * 2.5), (-19.5, E_Y + cos(a) * 2.2, sin(a) * 2.2), .42, ("gun", "frame")[i % 2], "Ram", 14)
    # Hinged outrigger from the nacelle to the wing.
    k.slab(ccw([(-33.6, E_Y + 3.6), (-30.6, E_Y + 3.6), (-29.4, 27.5), (-30.2, 29.8), (-32.2, 29.8)]), -1.2, 1.1, .3, "hull_indigo", size=(2.2, 1.6), name="Arm", lines=layout, busy=1.2)
    k.stud(Frame((-31.2, 28.4, 1.12), (1, 0, 0), (0, 0, 1)), 0, 0, .8, "frame")
    k.stud(Frame((-31.9, E_Y + 5.2, 1.12), (1, 0, 0), (0, 0, 1)), 0, 0, .55, "frame")


def build():
    k = KaturiKit(seed=97, g=2.9)
    for section in (wings, body, head, pods, engines):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-36.5, -40.5, 0, .5, .12),), "rust": .3}
SOCKETS = (("Engine_Wing_L", (-40.6, E_Y, 0), 180), ("Engine_Wing_R", (-40.6, -E_Y, 0), 180), ("Weapon_Tip_L", (1.3, G_Y, 3.9), 0), ("Weapon_Tip_R", (1.3, -G_Y, 3.9), 0), ("Weapon_Pod_L", (29.4, P_Y, 0), 0), ("Weapon_Pod_R", (29.4, -P_Y, 0), 0))
COLLISION = [((-24.2, -7, -4.5), (0, 7, 7), 2.), ((0, -5, -3.8), (22, 5, 5), 1.5), ((21, -10, -6.3), (40.3, 10, 7.2), 4.), ((-30, 6, -3.8), (-9, 25, 4), 2.), ((-30, -25, -3.8), (-9, -6, 4), 2.), ((-34, 24, -4), (-4, 42.8, 5), 4.), ((-34, -42.8, -4), (-4, -24, 5), 4.),
             ((-40.5, 16, -4.5), (-25, 25, 4.5), 1.5), ((-40.5, -25, -4.5), (-25, -16, 4.5), 1.5), ((17, 12, -2.2), (29, 24.5, 2.4), 1.), ((17, -24.5, -2.2), (29, -12, 2.4), 1.)]
SHOTS = {"concept": ((-5., -44., 122.), (-1., -.5, 0), 45), "bow": ((72., -34., 30.), (8., -3., 0), 44), "tail": ((-76, -34, 32.), (-12., -2., 0), 44), "deck": ((26., -40., 30.), (-10., -12., 0), 42)}
