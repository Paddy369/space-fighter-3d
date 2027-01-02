"""Katuri Talon: a swept scarlet heavy fighter with inlaid gold spars and wingtip gun nacelles."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit, Limb

EDGE = Limb({0.: (.95, .95, -.95, 0, 2.3, 2.3), .5: (1.0, 1.0, -1.0, 0, 2.3, 2.3), 1.: (.95, .95, -.95, 0, 2.3, 2.3)},
            [(3.4, 1.9, 0), (2.0, 3.3, 0), (-1.7, 6.9, 0), (-4.9, 9.9, 0), (-6.6, 10.55, 0), (-8.6, 10.2, 0), (-9.5, 8.6, 0), (-7.3, 5.3, 0), (-4.0, .9, 0)])
SPINE = Body({-5.32: (.08, 1.68, 1.52, 1.6, 2.2, 2.2), -5.2: (.55, 2.1, 1.1, 1.6, 2.4, 2.4), -4.9: (1.15, 2.65, .7, 1.6, 2.4, 2.4), -4.2: (1.68, 3.05, .4, 1.6, 2.4, 2.4), -3.2: (1.88, 3.22, .3, 1.6, 2.4, 2.4), 5.4: (1.84, 3.16, .3, 1.6, 2.4, 2.4), 6.7: (1.66, 2.98, .4, 1.6, 2.4, 2.4), 7.7: (1.15, 2.55, .7, 1.58, 2.3, 2.3), 8.15: (.5, 2.0, 1.1, 1.55, 2.2, 2.2), 8.27: (.08, 1.63, 1.47, 1.55, 2.2, 2.2)})
LOBE = Body({-5.35: (.10, .1, -.1, 0, 2.4, 2.4), -5.2: (.75, .6, -.6, 0, 2.5, 2.5), -4.6: (1.45, 1.1, -1.2, 0, 2.6, 2.6), -3.6: (1.72, 1.35, -1.45, 0, 2.7, 2.7), 7.2: (1.72, 1.35, -1.45, 0, 2.7, 2.7), 8.7: (1.60, 1.22, -1.32, 0, 2.6, 2.6), 9.6: (1.22, .9, -1.0, 0, 2.5, 2.5), 10.05: (.55, .4, -.5, 0, 2.4, 2.4), 10.17: (.08, .06, -.06, 0, 2.4, 2.4)}, y=1.95)


def at(s, w):
    """Wing bay coordinates: s from root to tip, w from leading to trailing edge."""
    a, b = (1.9 - 6.6 * s, 3.4 + 6.5 * s), (-5.4 - 4.0 * s, 2.3 + 6.2 * s)
    return (a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w)


def quad(s0, s1, a0, a1, b0, b1):
    """Strip between w a0..b0 at s0 and a1..b1 at s1."""
    return ccw([at(s0, a0), at(s1, a1), at(s1, b1), at(s0, b0)])


def wing(k):
    k.prefix = "Wing_"
    L = EDGE.length
    k.hide(EDGE, 0, L, "hull_scarlet", size=(1.5, 1.1), lines=layout, busy=1.2, top=dict(decals=(("facet", 5.0, .2, 1.4, .9, "ember"), ("facet", 11.5, -.1, 1.8, 1.0, "ember"), ("facet", 17.5, .1, 1.5, 1.0, "ember"), ("print", 15.6, -.25, .5, .1))))
    k.slab(quad(-.12, 1.02, .02, .02, .98, .98), -.72, .38, .03, "under", size=(4, 4), rim="under", under="hull_scarlet", name="Bay", busy=0)
    f = Frame((0, 0, .39), (1, 0, 0), (0, 0, 1))
    # Inlaid gold spar beside the feed line.
    k.slab(quad(-.1, .90, .25, .30, .46, .40), .1, .96, .05, "hull_gold", size=(1.5, 1.2), name="Spar", lines=layout, busy=.9, decals=(("facet", *at(.35, .36), .8, .6, "ochre"), ("mark", *at(.06, .36), .34, .12, "coral")))
    g = f.moved(0, 0, .585)
    k.ring(g.moved(*at(.84, .345)), rounded(0, 0, .62, .46, .08), rounded(0, 0, .44, .28, .04), .05, .015, "hull_ochre", "SparEnd")
    pipe = [(*at(s, .195 + .012 * (i % 2)), .68) for i, s in enumerate((.02, .2, .4, .6, .80))]
    k.tube(pipe, .17, "gun", "Hose", 14, .3)
    for i in range(12):
        s = .06 + i * .063
        p, q = vec(*at(s, .2), .68), vec(*at(s + .02, .2), .68)
        k.lathe(p, q - p, [(0, 0), (0, .235), (.13 if i % 3 else .34, .235), (.13 if i % 3 else .34, 0)], "frame" if i % 3 else "steel", "Collar", 16, far=i % 2 == 0)
    # Scarlet slats over open machinery bays.
    for i, (a, b) in enumerate(((-.10, .13), (.25, .33), (.44, .52), (.63, .71), (.80, 1.06))):
        k.slab(quad(a, b, .475 - a * .06, .475 - b * .06, .92, .92), .3, 1.02, .09, "hull_scarlet", size=(1.1, .9), name="Slat", lines=layout, busy=1.1, decals=(("hatch", *at((a + b) / 2, .68), 1.0, .7, .08),) if i in (0,) else ())
        if i < 4:
            k.slab(quad(b + .004, (b + (.25, .44, .63, .80)[i]) / 2, .48 - b * .06, .48 - b * .06, .92, .92), .3, .84, .05, "hull_scarlet", size=(1.2, .9), name="Step", lines=layout, busy=.4)
    for i, s in enumerate((.212, .402, .592, .772)):
        for j in range(5):
            w = .52 + j * .075
            p, q = at(s - .018, w), at(s + .03, w)
            k.tube([(*p, .52), (*at(s, w + .01), .72), (*q, .52)], .085, ("steel", "hull_ochre", "frame")[(i + j) % 3], "Cable", 10, .1, far=j % 2 == 0)
    k.lamp(f.moved(0, 0, .2), *at(.19, .50), .14, .2, .05, "lamp_green")
    k.vent(f.moved(0, 0, .645), *at(.895, .70), .8, 1.5, 7, z=.05, mat="hull_scarlet", across=False)
    for s, t, c in ((5.1, .44, "lamp_red"), (10.6, -.35, "lamp_green"), (12.9, .5, "lamp_red"), (17.0, .42, "lamp_amber")):
        k.pill(EDGE.frame(s, t, .014), 0, 0, .28, .08, c, "gun")
    for s in (3.0, 7.6, 15.0, 19.6):
        k.band(EDGE, [(s, t / 10 - .6) for t in range(13)], .16, .05, .03, "hull_scarlet", "Hoop")


def spine(k):
    k.prefix = "Spine_"
    k.core(SPINE, -5.15, 8.1, .1)
    k.cover(SPINE, -5.32, -3.32, 0, 1, "hull_scarlet", (1.3, 1.1), lines=layout, name="Aft")
    k.cover(SPINE, -2.85, 8.27, .46, 1, "hull_scarlet", (1.7, 1.1), lines=layout, name="Low")
    k.cover(SPINE, 5.75, 8.27, 0, .457, "hull_scarlet", (1.4, 1.1), lines=layout, name="Fore", decals=(("mark", 7.1, .12, .12, .3, "gold"),))
    for i in range(3):
        k.band(SPINE, [(-3.22 + i * .15, t / 8) for t in range(8)], .09, .02, .06, "gun", "Rib")
    # Long rose saddle plate.
    k.cover(SPINE, [(0, -2.75), (.20, -2.75), (.26, -2.35), (.457, -2.35)], [(0, 5.7), (.30, 5.7), (.36, 5.1), (.457, 5.1)], 0, .457, "hull_coral", (1.5, 1.), .07, .02, base=.05, rimline=.05, name="Saddle", lines=layout, busy=1.8, decals=(
        ("slots", -.6, .13, 5, .7, .24), ("slots", 3.2, .40, 4, .6, .2), ("hatch", 1.4, .12, 1.3, .7, .1), ("facet", 2.6, .28, 1.0, .5, "scarlet"), ("hatch", -.2, .36, .8, .3, .05), ("slots", 2.4, .05, 3, .3, .16)))
    a = lambda x, t, h=.07: SPINE.frame(x, t, h)
    k.vent(a(4.75, .12), 0, 0, .8, .66, 6, z=.04, mat="hull_coral", across=False)
    k.stud(a(2.2, 0), 0, 0, .18, "hull_coral")
    k.pod(a(-1.95, .15), 0, 0, 1.3, .5, .12, .03, "hull_coral", .1)
    k.pod(a(-1.95, .15, .19), 0, 0, .5, .3, .05, .015, "hull_coral", .05)
    k.pod(a(-1.7, .62, .0), 0, 0, 1.5, .36, .26, .08, "hull_scarlet", .1)
    k.dome(a(4.0, .44), 0, 0, .07)
    # Lower hull lobes either side of the spinal gun.
    k.prefix = "Hull_"
    k.core(LOBE, -5.1, 10.0, .1)
    k.hide(LOBE, -5.35, 10.17, "hull_scarlet", core=None, size=(1.7, 1.1), lines=layout, busy=1.5, top=dict(decals=(("facet", 4.6, .28, 1.4, .9, "ember"), ("hatch", 2.9, .30, 1.3, .6, .09), ("print", 5.8, .30, .6, .12), ("slots", 8.3, .25, 3, .4, .2))))
    k.band(LOBE, [(7.35, t / 10 - .5) for t in range(16)], .26, .02, .06, "gun", "Joint")
    k.band(LOBE, [(7.75, t / 10 - .5) for t in range(16)], .34, .07, .04, "hull_scarlet", "Collar")
    b = lambda x, t, h=.014: LOBE.frame(x, t, h)
    for x, t, c in ((5.6, .42, "lamp_green"), (9.2, .36, "lamp_amber"), (9.4, .55, "lamp_amber")):
        k.pill(b(x, t), 0, 0, .24, .07, c, "gun")
    k.vent(b(2.6, .52), 0, 0, 1.0, .4, 8, z=.04, mat="gun", across=False)
    k.pod(b(4.6, .52), 0, 0, 1.4, .5, .12, .04, "hull_scarlet", .1)
    k.box((-3.9, 0, -1.3), (9.0, .9, .9), .08, "under", "Keel")
    k.slab(ccw([(-3.0, 0), (7.4, 0), (8.2, .55), (7.4, 1.1), (-2.2, 1.1), (-3.0, .7)]), -1.72, -1.0, .1, "under", under="hull_maroon", rim="hull_maroon", skip=(0,), size=(1.6, 1.), name="KeelPlate", lines=layout)
    k.lathe((7.8, 0, .1), (1, 0, 0), [(0, 0), (0, 1.0), (2.1, 1.0), (2.2, .92), (2.3, .74), (4.06, .74), (4.12, .70), (4.12, .52), (2.9, .46), (2.9, 0)], "hull_scarlet", "Gun", 44)
    k.lathe((10.72, 0, .1), (1, 0, 0), [(0, 0), (0, .45), (.5, .30), (.55, 0)], "blue_glow", "Bore", 24)
    for i in range(7):
        an = (i - 3) * .52 + pi / 2
        n = vec(0, cos(an), sin(an))
        k.plate(Frame(vec(10.9, 0, .1) + n * .74, (1, 0, 0), n), rounded(0, 0, 1.05, .15, .05), .03, .01, "hull_coral" if i % 2 else "gun", "Key", far=i % 2 == 0, decals=())


def nacelles(k):
    """Azure wingtip housings with square indigo guns, and two jets beneath each wing."""
    k.prefix = "Gun_"
    a = Body({-5.4: (1.1, .5, -.95, 0, 3.4, 3.2), -4.2: (1.45, 1.05, -1.3, 0, 3.4, 3.2), -1.6: (1.5, 1.12, -1.4, 0, 3.4, 3.2), -1.2: (1.42, 1.04, -1.3, 0, 3.4, 3.2)}, y=10.0)
    a.rows[:, 1:4] -= .15
    k.hide(a, -5.4, -1.2, "hull_azure", size=(1.3, 1.), lines=layout, busy=1.5, top=dict(decals=(("slots", -2.6, .0, 4, .5, .2), ("hatch", -3.2, .25, .9, .5, .07), ("facet", -2.5, -.25, .9, .6, "teal"))))
    k.band(a, [(-1.75, t / 12 - .5) for t in range(25)], .5, .07, .04, "hull_azure", "Collar")
    k.pill(a.frame(-4.4, .48, .014), 0, 0, .5, .09, "lamp_green", "gun")
    k.slab(rect(.05, 10.0, 2.7, 2.15), -.95, .55, .16, "hull_indigo", size=(1.3, .9), name="Block", lines=layout, busy=1.3)
    k.slab(rect(1.35, 10.0, 1.1, 1.85), -.82, .42, .12, "hull_indigo", size=(1.3, .9), name="Muzzle", lines=layout, busy=.5)
    f = Frame((0, 10.0, .564), (1, 0, 0), (0, 0, 1))
    k.pod(f, -.35, 0, 1.9, .52, .10, .03, "hull_azure", .12)
    k.pod(f.moved(0, 0, .10), -.55, 0, .8, .32, .05, .015, "hull_azure", .05)
    for v in (-.66, .66):
        k.vent(f, -.35, v, .66, .42, 5, z=.04, mat="hull_indigo", across=False)
        k.pod(f, .85, v, .5, .2, .06, .02, "hull_indigo", .05)
    k.pill(Frame((.5, 11.09, -.2), (1, 0, 0), (0, 1, 0)), 0, 0, .5, .09, "lamp_blue", "gun")
    k.ring(Frame((1.91, 10., -.2), (0, 1, 0), (1, 0, 0)), rounded(0, 0, 1.5, .96, .1), rounded(0, 0, 1.2, .66, .06), .08, .02, "gun", "Mouth")
    k.plate(Frame((1.90, 10., -.2), (0, 1, 0), (1, 0, 0)), rounded(0, 0, 1.2, .66, .06), .03, .01, "blue_glow", "MouthGlow", decals=())
    for i in range(3):
        x = -4.9 + i * .75
        k.slab(ccw([(x, 8.2 - i * .6), (x + .38, 8.0 - i * .6), (x + .75, 9.5), (x + .37, 9.6)]), .5, 1.08, .06, "hull_scarlet", size=(.8, .6), name="Lug", lines=layout, busy=.3)
    k.prefix = "Engine_"
    for x, y, r in ((-11.9, 8.9, 1.15), (-10.9, 6.0, 1.05)):
        k.jet((x, y, -.8), r, "barrel", 1.5 * r, petals=12)
        b = k.shell(x + 1.3 * r, x + 4.6, y, -.8, r * 1.02, r * 1.02, "hull_azure", tail=.06, nose=.4, size=(1.3, 1.0), lines=layout, busy=1.)
        for d in (.25, .55):
            k.band(b, [(x + 1.5 * r + d, t / 10 - .5) for t in range(21)], .12, .05, .03, "gun", "Strap")


def build():
    k = KaturiKit(seed=71, g=1.3)
    for section in (wing, spine, nacelles):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-10.4, -12., 0, .5, .12),), "rust": .3}
SOCKETS = (("Engine_Wing_L", (-11.92, 8.9, -.8), 180), ("Engine_Wing_R", (-11.92, -8.9, -.8), 180), ("Engine_Inner_L", (-10.92, 6.0, -.8), 180), ("Engine_Inner_R", (-10.92, -6.0, -.8), 180),
           ("Weapon_Wing_L", (2.0, 10.0, -.2), 0), ("Weapon_Wing_R", (2.0, -10.0, -.2), 0))
COLLISION = [((-5.2, -3.6, -1.7), (10., 3.6, 3.2), .8), ((9.9, -.8, -.7), (12., .8, .9), .2), ((-7.5, 2.5, -1.), (1.5, 7., 1.), .5), ((-7.5, -7., -1.), (1.5, -2.5, 1.), .5), ((-10.5, 6.5, -1.3), (-2.5, 11.5, 1.), .5), ((-10.5, -11.5, -1.3), (-2.5, -6.5, 1.), .5),
             ((-2.6, 8.5, -1.5), (1.9, 11.5, 1.), .2), ((-2.6, -11.5, -1.5), (1.9, -8.5, 1.), .2)]
SHOTS = {"concept": ((-2., -13.5, 35.), (-.3, -.2, 0), 45), "bow": ((20., -10., 9.), (2., -1., 0), 44), "tail": ((-22, -10, 10.), (-3., -.5, 0), 44), "deck": ((5., -12., 9.), (-3.5, -4., 0), 44)}
