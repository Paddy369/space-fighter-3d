"""Katuri Starbase: a layered carapace around a cyan reactor, with two mandibles and two wing claws.

No concept painting exists. The form extends the Citadel: the same claws, domes and joints at station scale.
"""

from math import cos, pi, radians, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, unit, vec
from katuri_kit import KaturiKit, Limb

CX = -12.0
SHELL = Limb({f: (r, r * 1.04, -r * 1.04, 0, 2.15, 2.15) for f, r in ((0., 14.), (.10, 30.), (.24, 43.), (.40, 50.), (.50, 51.), (.60, 49.), (.74, 41.), (.86, 30.), (.95, 20.), (1., 13.))}, [(CX, 0, -27.), (CX, 0, 27.)], up=(0, 1, 0), side=(1, 0, 0))
MANDIBLE = [(25., 30., -2), (44., 45., -2), (62., 50., -2), (80., 43., -2), (94., 27., -2)]
WING = [(-30., 42., 0), (-46., 70., 0), (-45., 97., 0), (-26., 113.5, 0), (1., 113., 0), (22., 98., 0)]


def carapace(k):
    k.prefix = "Shell_"
    o, up, L = vec(CX, 0, 0), (0, 0, 1), SHELL.length
    k.lathe(o, up, [(-26.8, 0), (-26.8, 13.6), (-21.6, 29.4), (-14.0, 42.4), (-5.4, 49.3), (0, 50.3), (5.4, 48.3), (13., 40.3), (19.4, 29.3), (24.3, 19.4), (26.8, 12.4), (26.8, 0)], "under", "Inner", 72)
    # Overlapping tiers, each proud of the one above.
    for a, b, mat, h, size in ((.02, .245, "hull_maroon", .10, (12., 9.)), (.25, .492, "hull_maroon", .10, (11., 9.)), (.508, .695, "hull_scarlet", .55, (10., 8.)), (.70, .862, "hull_magenta", .34, (9.5, 8.)), (.866, .985, "hull_nebula", .16, (9., 8.))):
        k.cover(SHELL, L * a, L * b, -.5, .5, mat, size, h, .09 if h > .2 else .03, base=.2, rimline=.3 if h > .2 else 0, name="Tier", bend=5., lines=layout if mat != "hull_nebula" else None, busy=1.5 if a > .5 else .5, decals=() if a < .5 else (
            ("facet", L * (a + b) / 2, .08, 8., 6., "coral" if mat != "hull_nebula" else "grape"), ("facet", L * (a + b) / 2, -.22, 9., 6., "ruby" if mat != "hull_nebula" else "grape"), ("slots", L * (a + b) / 2, .27, 5, 4., 1.3)))
    at = lambda f, bearing, h: SHELL.frame(L * f, .5 - bearing / 180, h)
    k.lathe(o, up, [(-1.6, 47.), (-1.6, 52.2), (-.9, 52.9), (.9, 52.9), (1.6, 52.2), (1.6, 47.)], "gun", "Belt", 96, closed=True)
    for i in range(22):  # Hangar lights around the equator.
        b = (i + .5) * 180 / 22
        d = vec(cos(radians(b)), sin(radians(b)) * 1.04, 0)
        f = Frame(o + d * 52.85, (-d[1], d[0], 0), d)
        if i % 3 == 1:
            k.pill(f, 0, 0, 3.0, .8, "lamp_amber", "gun")
        else:
            k.pod(f, 0, 0, 3.8, 2.2, .7, .2, ("gun", "frame")[i % 2], .3)
    # Raised ribs split the carapace like petals.
    for b in (18, 54, 90, 126, 162):
        k.band(SHELL, [(L * (.52 + .44 * i / 8), .5 - b / 180) for i in range(9)], 4.2, 1.15, .6, "hull_ruby", "Rib", c=.35)
        for f in (.57, .66, .76, .86):
            k.stud(at(f, b, 1.15), 0, 0, 1.1, "frame", "lamp_amber" if f in (.66,) else None)
    for b in (36, 72, 108, 144):  # Lit hangar mouths between ribs.
        f = at(.60, b, .55)
        g = Frame(f.o, f.v, f.n)
        k.ring(g, rounded(0, 0, 13., 6.2, 1.6, 3), rounded(0, 0, 11., 4.2, 1., 3), 1.0, .3, "hull_coral", "BayRim", base=1., far=True)
        k.plate(g, rounded(0, 0, 11.1, 4.3, 1., 3), .1, .02, "black", "BayWell", decals=())
        for i in range(7):
            k.plate(g.moved(-4.5 + i * 1.5, 0), rect(0, 0, .55, 3.9), .55, .12, "frame", "BayRib", far=i % 2 == 0, decals=())
        for i in range(6):
            k.plate(g.moved(-3.75 + i * 1.5, 0, .08), rounded(0, 0, .6, 2.6, .15), .14, .04, "lamp_amber", "BayLight", decals=())
        for c, t in (("lamp_green", 8.2), ("lamp_red", -8.2)):
            k.pill(g.moved(t, 0), 0, 0, .7, 2.2, c, "gun")
        k.pod(at(.785, b, .34), 0, 0, 5., 7., .5, .15, "hull_grape", .8)
        k.vent(at(.785, b, .84), 0, 0, 3.0, 4.6, 6, z=.3, mat="hull_grape")


def reactor(k):
    """Cyan heart in turned collars."""
    k.prefix = "Heart_"
    o, up = vec(CX, 0, 26.), (0, 0, 1)
    k.lathe(o, up, [(-3., 0), (-3., 18.4), (1.0, 18.4), (2.0, 17.4), (2.0, 15.6), (.8, 15.0), (.8, 0)], "hull_ruby", "Collar", 72)
    k.lathe(o, up, [(.6, 12.0), (3.0, 12.4), (3.6, 13.0), (3.6, 14.0), (3.0, 14.8), (.6, 15.2)], "steel", "Ring", 64, closed=True)
    k.lathe(o, up, [(.5, 0), (.5, 11.8), (1.6, 11.6), (1.6, 10.4), (.9, 10.2), (.9, 0)], "gun", "Well", 56)
    k.lathe(o, up, [(.8, 0), (.8, 9.8), (3.6, 9.0), (6.2, 7.0), (8.0, 4.0), (8.8, 0)], "blue_glow", "Heart", 48)
    for i in range(6):  # Cage over the core.
        a = radians(15 + i * 30)
        d = vec(cos(a), sin(a), 0)
        k.tube([o + d * 12.6 + vec(0, 0, 2.5), o + d * 11.0 + vec(0, 0, 6.5), o + d * 7.0 + vec(0, 0, 10.0), o + d * 3.0 + vec(0, 0, 11.4)], .62, "hull_gold", "Cage", 12, 2.)
    k.lathe(o + vec(0, 0, 10.5), up, [(0, 0), (0, 3.6), (.9, 3.8), (1.6, 3.0), (1.6, 0)], "hull_gold", "Crown", 36)
    for i in range(8):
        a = radians(11 + i * 22.5)
        d = vec(cos(a), sin(a), 0)
        k.pill(Frame(o + d * 16.5 + vec(0, 0, 2.0), (-d[1], d[0], 0), up), 0, 0, 2.2, .7, "lamp_blue", "gun")
    # Keel spindle.
    b = vec(CX, 0, -26.)
    k.lathe(b, (0, 0, -1), [(-3., 0), (-3., 17.), (1.5, 17.), (3.0, 15.0), (3.0, 11.0), (8.0, 10.0), (9.0, 11.4), (12.0, 11.4), (13.6, 9.0), (16.8, 6.0), (17.2, 0)], "hull_maroon", "Keel", 56)
    k.lathe(b + vec(0, 0, -17.), (0, 0, -1), [(0, 0), (0, 4.4), (.9, 3.4), (1.2, 0)], "blue_glow", "KeelLight", 36)


def crown(k):
    """Turret towers either side of the bow."""
    k.prefix = "Crown_"
    o = vec(13., 29., 14.)
    k.lathe(o, (0, 0, 1), [(-6., 0), (-6., 9.6), (1.0, 8.6), (2.2, 7.6), (8.0, 6.9), (9.0, 7.7), (10.6, 7.7), (11.4, 6.8), (11.4, 0)], "hull_scarlet", "Tower", 48)
    for i in range(10):
        a = i * tau / 10
        d = vec(cos(a), sin(a), 0)
        f = Frame(o + d * 7.25 + vec(0, 0, 5.1), (-d[1], d[0], 0), d)
        k.pod(f, 0, 0, 2.3, 4., .5, .15, ("gun", "frame")[i % 2], .3)
        if i % 2:
            k.pill(f.moved(0, 0, .5), 0, 0, .7, 2.0, "lamp_amber", "gun")
    k.turret(o + vec(0, 0, 11.4), 2.6, "hull_iron", "gun")
    k.slab(ccw([(20., 8.), (33., 8.), (37., 14.), (37., 24.), (29., 34.), (20., 34.)]), -7., 9., 1., "hull_scarlet", size=(9, 7), name="Prow", lines=layout, busy=1.4, decals=(("facet", 28, 16, 8., 6., "coral"), ("slots", 30, 26, 5, 4., 1.4)))
    f = Frame((37.02, 19., 1.), (0, 1, 0), (1, 0, 0))
    k.vent(f, 0, 0, 7., 6., 8, z=.5, mat="hull_ruby")
    k.slab(ccw([(20, 0), (40, 0), (44, 3.), (44, 7.), (38, 11.), (20, 11.)]), -9., 5.5, 1.1, "hull_ruby", size=(9, 7), name="Beak", skip=(0,), lines=layout, busy=1.2)
    k.ring(Frame((44.0, 0, -1.7), (0, 1, 0), (1, 0, 0)), rounded(0, 0, 11., 9., 2., 2), rounded(0, 0, 8., 6., 1.4, 2), .8, .25, "hull_iron", "BeakRim", base=.5, solo=True)
    k.plate(Frame((44.0, 0, -1.7), (0, 1, 0), (1, 0, 0)), rounded(0, 0, 8.1, 6.1, 1.4, 2), .25, .08, "blue_glow", "BeakLight", decals=(), solo=True)


def claws(k):
    k.prefix = "Mandible_"
    k.claw(MANDIBLE, 11.0, 8.6, ("hull_scarlet", "hull_coral", "hull_magenta"), ((.12, .9), (.50, .7), (.80, .5)), (.24, .66), .46)
    k.prefix = "Wing_"
    # The path bears outboard first, so its left side faces the hull: swap the lanes.
    k.claw([(x, y, z) for x, y, z in WING], 12.4, 9.6, ("hull_magenta", "hull_coral", "hull_scarlet"), ((.10, 1.), (.46, .8), (.82, .55)), (.30, .58), .44)
    k.prefix = "Joint_"
    k.lathe((-27., 38., 0), (-.25, 1, 0), [(0, 0), (0, 16.), (7., 14.6), (9., 13.), (9., 0)], "hull_ruby", "Socket", 56)
    for z, d in ((7., -9), (7., 9), (-7., -9), (-7., 9), (0, 0)):
        k.piston((-28 + d, 43., z), (-35 + d * .8, 62., z * .8), 2.6, "hull_azure", "steel", .6)
    k.slab(ccw([(-44., 40.), (-16., 40.), (-25., 62.), (-45., 64.)]), 7.5, 11.2, .8, "hull_azure", size=(8, 6), name="Yoke", lines=layout, busy=1.4)
    k.slab(ccw([(-44., 40.), (-16., 40.), (-25., 62.), (-45., 64.)]), -11.2, -7.5, .8, "hull_azure", size=(8, 6), name="YokeLow", lines=layout, busy=1.)
    for z in (-5.5, 1.5):
        k.piston((22., 24., z), (34., 39., z), 2.6, "hull_azure", "steel", .6)


def engines(k):
    k.prefix = "Engine_"
    k.slab(ccw([(-82., 0), (-50., 0), (-50., 27.), (-66., 27.), (-78., 20.), (-82., 14.)]), -14., 11., 1.6, "hull_scarlet", size=(10, 8), name="Block", skip=(0,), lines=layout, busy=1.6, decals=(("facet", -70, 9, 9., 7., "ember"), ("slots", -60, 20, 6, 5., 1.6), ("hatch", -73, 15, 6., 5., .8)))
    k.slab(ccw([(-78., 0), (-46., 0), (-46., 9.), (-72., 9.), (-78., 5.)]), 9., 17., 1.4, "hull_ruby", size=(9, 7), name="Ridge", skip=(0,), lines=layout, busy=1.2)
    k.vent(Frame((-63., 0, 17.1), (1, 0, 0), (0, 0, 1)), 0, 0, 14., 7., 10, z=.5, mat="hull_ruby", across=False)
    for x, y in ((-56., 19.), (-64., 19.)):
        k.grille(Frame((x, y, 11.1), (1, 0, 0), (0, 0, 1)), 0, 0, 4., 6., 4, across=False)
    for y, x, r in ((0, -97., 9.6), (17.5, -92., 6.4)):
        k.jet((x, y, -2.), r, "barrel", r * 1.2, petals=16)
        k.lathe((x + r * 1.05, y, -2.), (1, 0, 0), [(0, 0), (0, r * 1.05), (.8, r * 1.15), (3.4, r * 1.15), (4.4, r * 1.06), (11., r * 1.0), (11., 0)], "hull_azure", "Shroud", 52)
        k.lathe((x + r * 1.05 + 5.2, y, -2.), (1, 0, 0), [(0, r * .9), (0, r * 1.14), (1.4, r * 1.14), (1.4, r * .9)], "gun", "Strap", 52, closed=True)


def build():
    k = KaturiKit(seed=163, g=6.4)
    for section in (carapace, reactor, crown, claws, engines):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-88, -97, 0, .5, .12),), "rust": .4}
SOCKETS = (("Engine_Core", (-97.2, 0, -2.), 180), ("Engine_Wing_L", (-92.2, 17.5, -2.), 180), ("Engine_Wing_R", (-92.2, -17.5, -2.), 180), ("Weapon_Mandible_L", (97.5, 24., -2.), 0), ("Weapon_Mandible_R", (97.5, -24., -2.), 0),
           ("Weapon_Wing_L", (-13., 126.6, 0), 90), ("Weapon_Wing_R", (-13., -126.6, 0), -90), ("Weapon_Crown_L", (24.8, 29., 28.), 0), ("Weapon_Crown_R", (24.8, -29., 28.), 0))
COLLISION = [((-58, -48, -22), (34, 48, 24), 16.), ((-30, -18, -43), (6, 18, 38), 8.), ((-90, -26, -13), (-50, 26, 16), 4.), ((28, -24, -9), (46, 24, 9), 4.), ((28, 24, -10), (62, 61, 6.5), 12.), ((28, -61, -10), (62, -24, 6.5), 12.), ((58, 24, -9), (97, 60, 5.5), 12.), ((58, -60, -9), (97, -24, 5.5), 12.),
             ((-58, 44, -10), (-22, 92, 10), 6.), ((-58, -92, -10), (-22, -44, 10), 6.), ((-55, 88, -9), (-10, 126, 9), 14.), ((-55, -126, -9), (-10, -88, 9), 14.), ((-14, 92, -8.5), (30, 126, 8.5), 12.), ((-14, -126, -8.5), (30, -92, 8.5), 12.), ((3, 20, 10), (24, 38, 32), 4.), ((3, -38, 10), (24, -20, 32), 4.)]
SHOTS = {"concept": ((70., -60., 300.), (2., .0, 0), 44), "bow": ((240., -110., 105.), (6., -5., 0), 42), "tail": ((-235, -110, 110.), (-10., -5., 0), 42), "deck": ((75., -60., 75.), (-10., -10., 8), 42)}
