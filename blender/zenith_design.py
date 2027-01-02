"""Aurean Zenith: a battleship that carries a stepped pyramid on an arrowhead hull.

Port half in metres, +X forward, +Z up. Two gold prongs frame the siege channel in the bow, and
crystal burns at the top of the pyramid.
"""

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, Gem, blade, keel
from hardsurface import Frame, vec

HULL = keel([(-50.0, 6.0, 7.0, 17.0, .2, .7, 8.0, -7.0), (-45.0, 7.6, 8.0, 22.0, .2, .7, 9.5, -8.6), (-30.0, 8.2, 8.4, 24.5, .1, .65, 10.0, -9.2), (-27.6, 8.2, 8.4, 24.2, .1, .65, 10.0, -9.2), (-4.0, 7.6, 7.6, 18.6, 0, .6, 8.6, -8.4),
             (12.0, 6.6, 6.4, 14.2, -.1, .55, 7.0, -7.2), (14.4, 6.4, 6.2, 13.6, -.1, .55, 6.8, -7.0), (24.0, 4.6, 5.4, 10.6, -.2, .5, 5.6, -5.4)])
PRONG = Gem([[(x, y + w, z + .35), (x, y + .5 * w, z + t), (x, y - .7 * w, z + t), (x, y - w, z + .6 * t), (x, y - w, z - .6 * t), (x, y - .6 * w, z - t), (x, y + .5 * w, z - t), (x, y + w, z - .35)]
             for x, y, w, t, z in ((16.0, 7.0, 4.6, 4.7, .2), (30.0, 6.4, 4.0, 3.9, 0), (32.0, 6.3, 3.9, 3.8, 0), (47.0, 5.0, 2.7, 2.5, -.1), (62.0, 2.6, .12, .12, -.2))], True)


def hull(k):
    k.prefix = "Hull_"
    mats = {3: DARK, 4: DARK, 2: BRASS} | {(r, i): DARK for r in (2, 5) for i in range(5)}
    k.skin(HULL, GOLD, mats, ends={0: "gun", 7: DARK}, busy=1.3, inlay=((0, 1), (1, 1), (3, 1), (4, 1), (6, 1)), decals=(
        ("hatch", 1.4, 1, .3, 4., 3.2, .4), ("slots", 3.3, 1, .7, 9, 3.4, 1.2), ("slots", 4.5, 1, .4, 8, 2.8, 1.), ("field", 3.7, 1, .35, 4.4, 1.8, "bone"), ("hatch", 1.6, 1, .75, 3.6, 2.8, .4), ("slots", 3.5, 4, .5, 9, 5., 1.8), ("hatch", 1.5, 4, .5, 5., 3.6, .5)))
    k.crest(HULL, 1, .15, IVORY, 0, 7)
    at = lambda x, i, f=.5, h=None: HULL.frame(HULL.at_x(x, i, f), i, f, k.kw["h"] if h is None else h)
    for r, n in ((1, 12), (3, 22), (4, 15), (6, 9)):
        for f in (.5, .62, .86) if r < 5 else (.6,):
            k.beads(HULL, 1, f, r + .06, r + .94, n, .5, .22, "lamp_amber", skip=4)
    k.beads(HULL, 2, .5, .2, 6.9, 48, 1.1, .28)
    k.trench(at(8.2, 0, 0), 14., 2.8, 60, solo=True)
    for x in (-47.5, -39.5, 2.0, 19.0):
        k.vent(at(x, 1, .42, 0), 0, 0, 3., 1.8, 9, z=.2, mat=BRASS)
    for x, f, s in ((-37.5, .62, 1.6), (-19.0, .58, 1.6), (-4.5, .55, 1.4)):  # Broadside guns on levelled plinths.
        p = at(x, 1, f, 0).o
        k.lathe(p - vec(0, 0, 2.2), UP, [(0, 0), (0, 2.7 * s), (2.4, 2.5 * s), (2.9, 2.1 * s), (2.9, 0)], DARK, "Plinth", 20)
        k.battery(p + vec(0, 0, .7), s)
    for x, c in ((-46, "lamp_amber"), (-12, "lamp_white"), (21, "lamp_white")):
        k.pill(at(x, 1, .93), 0, 0, 1.4, .42, c, BRASS)
    # Swept stern wings.
    wing = blade([((-47.0, 21.0, .2), (-22.0, 21.0, .1), 1.5, .36), ((-49.5, 30.0, .2), (-35.0, 30.0, .2), 1.0, .25), ((-56.5, 38.0, .3), (-52.5, 38.0, .3), .25, .1)], deck=.5)
    k.skin(wing, GOLD, {7: IVORY, 3: BRASS, 4: DARK, 5: DARK, 6: DARK}, ends={2: IVORY}, size=(4.6, 2.6), busy=1.2, name="Wing", inlay=((0, 1), (1, 1)), decals=(("slots", .5, 1, .5, 8, 2.8, 1.), ("hatch", 1.4, 1, .5, 2.6, 2., .3)))
    k.beads(wing, 7, .5, .1, 1.8, 18, .9, .18)
    k.beads(wing, 0, .5, .15, 1.5, 12, .5, .22, "lamp_amber", skip=4)
    k.battery((-37.0, 28.0, 1.2), 1.2)


def pyramid(k):
    k.prefix = "Pyramid_"
    plan = lambda x0, x1, w, c: [(x1, 0), (x1, w - c), (x1 - c, w), (x0 + c, w), (x0, w - c), (x0, 0)]
    k.ziggurat([(plan(-43.0, -1.0, 13.0, 3.2), 7.4, 11.2, 1.7), (plan(-39.5, -6.6, 9.8, 2.5), 11.2, 14.8, 1.6), (plan(-36.0, -12.0, 7.2, 1.9), 14.8, 18.2, 1.5), (plan(-32.6, -16.6, 4.9, 1.4), 18.2, 21.4, 1.3)],
               (GOLD, DARK, GOLD, DARK), size=(5., 2.8), inlay=())
    # Processional channel down the forward face.
    for x, z, n in ((-3.6, 11.2, 3.), (-9.1, 14.8, 3.2), (-14.3, 18.2, 2.6)):
        k.trench(Frame((x, 0, z + .06), (1, 0, 0), UP), n, 2.0, 12, solo=True)
    f = Frame((-17.15, 0, 20.1), (0, 1, 0), (1, 0, .42))
    k.plate(f, [(-3.0, -.55), (3.0, -.55), (2.7, .60), (-2.7, .60)], .12, .03, "glass", "Bridge", base=.2, tint=(.30, .14, .55), solo=True, decals=())
    # Crown: four gold claws hold the sun crystal.
    o = vec(-24.6, 0, 21.4)
    k.lathe(o, UP, [(-.3, 0), (-.3, 3.0), (.7, 3.0), (1.1, 2.4), (1.1, 0)], BRASS, "Socle", 32)
    k.crystal(o + vec(0, 0, 4.9), UP, 8.6, 1.75, 8, solo=True)
    for x in (1, -1):
        k.tube([o + vec(x * 1.9, 1.9, .5), o + vec(x * 2.1, 2.1, 3.), o + vec(x * 1.7, 1.7, 5.4), o + vec(x * .7, .7, 7.8)], .32, GOLD, "Claw", 8, .9)
    for x, y, h in ((-31.0, 2.4, 7.5), (-34.8, 4.8, 6.0)):
        z = 21.4 if x > -32 else 18.2
        k.lathe((x, y, z), UP, [(0, 0), (0, .6), (.5, .5), (.9, .22), (h, .07), (h, 0)], BRASS, "Mast", 10)
        k.rod((x, y - .9, z + h * .6), (x, y + .9, z + h * .6), .08, "steel", "Yard", 8, far=False)
    k.battery((-9.3, 4.9, 14.8), 1.1)
    k.battery((-3.9, 8.2, 11.2), 1.2)
    k.battery((-41.2, 7.0, 11.2), 1.1, aim=(-1, 0, 0))


def prongs(k):
    k.prefix = "Prong_"
    mats = {5: DARK, 6: DARK, 3: DARK, 4: DARK, 7: BRASS} | {(1, i): DARK for i in range(8)} | {(3, i): IVORY for i in (0, 1, 2, 7)}
    k.skin(PRONG, GOLD, mats, ends={0: "gun", 4: IVORY}, busy=1.2, inlay=((0, 1), (2, 1), (3, 1), (2, 0), (0, 0)), decals=(("slots", .5, 1, .5, 8, 2.6, 1.), ("hatch", 2.4, 1, .5, 3., 2., .3), ("slots", 2.6, 0, .5, 7, 2., .8)))
    k.crest(PRONG, 2, .13, IVORY, 0, 4)
    k.beads(PRONG, 3, .5, .1, 3.3, 30, .9, .3)
    for r, n in ((0, 9), (2, 10)):
        k.beads(PRONG, 0, .5, r + .08, r + .92, n, .5, .22, "lamp_amber", skip=5)
    k.battery((22.5, 7.0, 4.75), 1.3)
    k.battery((36.5, 6.0, 3.4), 1.0)
    # Siege channel: coils along a burning rod.
    k.lathe((20.0, 0, -.2), (1, 0, 0), [(0, 0), (0, 2.1), (8, 1.9), (8.6, 1.2), (8.6, 0)], "barrel", "Breech", 28)
    k.lathe((28.0, 0, -.2), (1, 0, 0), [(0, 0), (0, .62), (17, .5), (19.5, .15), (19.5, 0)], "violet_glow", "Beam", 12)
    for i in range(6):
        x, r = 30.2 + i * 2.7, 1.85 - .12 * i
        k.lathe((x, 0, -.2), (1, 0, 0), [(0, r - .55), (0, r), (.7, r), (.7, r - .55)], BRASS if i % 2 else DARK, "Coil", 28, closed=True)
        k.rod((x + .35, r - .1, -.2), (x + .35, 3.3, -.2), .26, "steel", "Stay", 10)
    k.crystal((49.5, 0, -.2), (1, 0, 0), 6.5, .95, 8, solo=True)


def engine(k):
    k.prefix = "Drive_"
    k.thruster((-61.6, 0, -.4), 4.3, 13.5, 8)
    k.thruster((-60.0, 9.3, .2), 3.4, 12.0, 8)
    k.thruster((-56.5, 16.8, .1), 2.5, 9.6, 8)
    for y, z in ((3.6, 4.6), (4.6, -4.8), (13.0, 2.6), (13.2, -2.8)):
        k.rod((-54.0, y, z), (-48.0, y, z * 1.1), .5, "steel", "Feed", 12)
    tail = blade([((-50.0, 9.0, 6.0), (-35.0, 9.0, 7.6), 1.0, .26), ((-56.5, 13.0, 14.0), (-47.0, 13.0, 14.0), .6, .16), ((-62.0, 15.6, 20.5), (-58.5, 15.6, 20.5), .2, .08)], deck=.5)
    k.skin(tail, GOLD, {7: IVORY, 3: BRASS}, ends={2: IVORY}, size=(4.2, 2.3), name="Fin", inlay=((0, 1), (0, 5)))
    k.beads(tail, 7, .5, .2, 1.8, 13, .7, .15)


def build():
    k = AureanKit(seed=1109, g=4.2)
    for section in (hull, pyramid, prongs, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-50.0, -61.0, 0, .5, .12),), "rust": .03, "dust": .3}
SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, x, y, z, yaw in (("Engine_Inner", -60.05, 9.3, .2, 180), ("Engine_Outer", -56.55, 16.8, .1, 180), ("Weapon_Prong", 28.25, 7.0, 6.0, 0), ("Weapon_Pyramid", 1.4, 8.2, 12.35, 0), ("Weapon_Wing", -31.7, 28.0, 2.35, 0)) for side, s in (("L", 1), ("R", -1))) + (("Engine_Core", (-61.65, 0, -.4), 180), ("Weapon_Siege", (53.2, 0, -.2), 0))
COLLISION = [((-50., -22.5, -8.6), (-4., 22.5, 8.), 4.), ((-4., -15., -7.6), (22., 15., 7.2), 4.), ((-61.5, -19.4, -4.6), (-49., 19.4, 4.6), 2.), ((-43., -13., 7.), (-1., 13., 15.), 4.), ((-36., -7.2, 15.), (-12., 7.2, 22.), 3.), ((-28., -2.6, 21.), (-21., 2.6, 30.), 1.5), ((20., -11., -4.), (47., 11., 4.), 3.), ((47., -6.6, -2.), (60., 6.6, 2.), 2.),
             ((-50., 21., -1.3), (-27., 34., 1.8), 1.5), ((-50., -34., -1.3), (-27., -21., 1.8), 1.5)]
SHOTS = {"concept": ((-15.4, -116.6, 121.0), (-.5, 0, 2), 42), "bow": ((108., -58., 46.), (5., -2., 2), 42), "tail": ((-112., -62., 54.), (-7., -3., 3), 42), "deck": ((26., -44., 46.), (-15., -4., 9.), 42)}
