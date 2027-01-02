"""Aurean Scepter: a lance bomber built around one siege cannon with a clawed crystal head.

Port half in metres, +X forward, +Z up. The cannon lies on the centreline, the crew sits behind it
on a stepped gold citadel between two heavy nacelles.
"""

from math import cos, pi, sin, tau

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, Gem, blade, keel
from hardsurface import Frame, ngon, rect, rounded, vec

BODY = keel([(-9.6, 1.0, .70, 1.70, .1, .2, .90, -1.0), (-7.4, 1.65, .80, 2.30, .1, .2, 1.20, -1.45), (-3.6, 1.75, .74, 2.35, .05, .18, 1.20, -1.5), (-.8, 1.35, .60, 1.85, 0, .14, .95, -1.2), (2.6, .78, .42, 1.05, 0, .10, .56, -.80)])
NY = 4.3
TIP = 13.45


def cannon(k):
    k.prefix = "Lance_"
    ax = (1, 0, 0)
    loop = lambda x, r: [(x, r * cos(a), r * sin(a)) for a in ((i + .5) * tau / 8 for i in range(8))]
    k.skin(Gem([loop(1.8, .78), loop(3.0, .74), loop(6.6, .60)], True), DARK, {1: BRASS, 2: BRASS}, ends={2: "gun"}, size=(1.6, .5), busy=1., name="Sleeve", solo=True)
    k.lathe((6.5, 0, 0), ax, [(0, 0), (0, .46), (1.0, .44), (1.0, .36), (1.3, .36), (1.3, .44), (2.0, .42), (2.1, .30), (2.9, .30), (2.9, 0)], "barrel", "Barrel", 28)
    for x, r in ((2.2, .92), (3.9, .82), (5.5, .74), (7.0, .62)):  # Octagonal focusing collars.
        k.skin(Gem([loop(x, r * .93), loop(x + .10, r), loop(x + .36, r), loop(x + .46, r * .93)], True), GOLD, ends={0: GOLD, 3: GOLD}, size=(2, 2), busy=0., name="Collar", solo=True)
    for s in (-1, 1):  # Conduits run down the top of the sleeve.
        k.edge([(2.7, .30, .76), (3.9, .30, .72), (6.5, .26, .62)], .045, "violet_glow", n=8, name="Feed") if s > 0 else None
    for i in range(7):
        k.pod(Frame((3.1 + i * .48, .74 - i * .02, 0), ax, (0, 1, 0)), 0, 0, .28, .34, .05, .015, ("gun", "frame")[i % 2], .04, far=i % 2 == 0)
    # Claw head: three prongs reach round the crystal.
    k.lathe((8.9, 0, 0), ax, [(0, 0), (0, .62), (.25, .80), (.75, .80), (.9, .66), (.9, .40), (.6, .34), (.6, 0)], DARK, "Hub", 30)
    for a in (pi / 2, pi / 2 - tau / 3):
        n, t = vec(0, cos(a), sin(a)), vec(0, -sin(a), cos(a))
        solo = abs(n[1]) < 1e-9
        rows = []
        for x, r, w, h in ((8.95, .70, .30, .16), (9.9, 1.02, .34, .20), (11.1, 1.12, .28, .18), (12.2, .84, .20, .14), (TIP, .36, .035, .03)):
            c = vec(x, 0, 0) + n * r
            rows.append([c + t * (u * w) + n * (v * h) for u, v in ((1, .1), (.35, 1), (-.35, 1), (-1, .1), (-.5, -.9), (.5, -.9))])
        prong = Gem(rows, True)
        k.skin(prong, GOLD, {4: DARK, 3: BRASS, 5: BRASS, (3, 0): IVORY, (3, 1): IVORY, (3, 2): IVORY}, ends={4: IVORY}, size=(1., .5), busy=.9, name="Prong", solo=solo)
        before = len(k.parts)
        k.beads(prong, 1, .5, .4, 2.6, 5, .14, .05)
        if solo:
            k.solo(before)
    k.crystal((10.9, 0, 0), ax, 3.0, .56, 8, solo=True)


def body(k):
    k.prefix = "Body_"
    k.skin(BODY, GOLD, {3: DARK, 4: DARK, 2: BRASS}, ends={0: "gun", 4: DARK}, size=(1.7, 1.0), busy=1.3, inlay=((1, 1), (2, 1), (0, 1)), decals=(
        ("hatch", 1.5, 1, .55, 1.2, .7, .1), ("slots", .5, 1, .55, 7, .7, .26), ("hatch", 2.5, 1, .5, 1., .6, .08), ("slots", 3.4, 1, .55, 6, .6, .2), ("field", 2.3, 1, .6, 1., .4, "bone"), ("slots", 1.5, 4, .5, 9, 1.2, .4), ("hatch", 2.5, 4, .5, 1.2, .7, .1)))
    k.crest(BODY, 1, .034, IVORY, 0, 3)
    top = lambda x, i, f, h=.014: BODY.frame(BODY.at_x(x, i, f), i, f, h)
    # Stepped citadel with the cockpit on its forward face.
    k.slab([(-7.0, 0), (-1.6, 0), (-1.9, .62), (-2.9, 1.12), (-6.5, 1.12), (-7.0, .74)], 1.45, 2.05, .18, GOLD, skip=(0,), size=(1.4, .8), name="Step", busy=1., belly=False, h=.014, c=.005)
    k.slab([(-6.5, 0), (-3.1, 0), (-3.4, .62), (-6.2, .78), (-6.5, .5)], 1.95, 2.55, .18, GOLD, skip=(0,), size=(1.4, .8), name="Step", busy=.8, belly=False, h=.014, c=.005)
    f = Frame((-4.9, 0, 2.57), (1, 0, 0), UP)
    k.trench(f, 1.9, .5, 14, solo=True)
    k.lathe((-6.0, 0, 2.5), UP, [(0, 0), (0, .2), (.1, .2), (.16, .08), (1.1, .03), (1.1, 0)], BRASS, "Mast", 12)
    n = {"a0": (-3.25, 0, 2.62), "a1": (-3.2, .48, 2.52), "a2": (-2.9, .86, 2.08), "b0": (-1.9, 0, 2.50), "b1": (-1.9, .42, 2.36), "b2": (-1.5, .78, 1.72), "c0": (-.4, 0, 1.56), "c1": (-.45, .34, 1.50), "c2": (-.5, .60, 1.34)}
    k.loft([[(-3.2, 0, 2.53), (-3.1, .4, 2.42), (-2.9, .72, 1.95), (-2.9, 0, 1.8)], [(-1.9, 0, 2.40), (-1.9, .36, 2.25), (-1.6, .66, 1.6), (-1.6, 0, 1.4)], [(-.5, 0, 1.47), (-.55, .27, 1.41), (-.6, .48, 1.25), (-.6, 0, 1.0)]], "black", "Tub", closed=False)
    k.bridge(n, [("a0", "a1", "b1", "b0"), ("a1", "a2", "b2", "b1"), ("b0", "b1", "c1", "c0"), ("b1", "b2", "c2", "c1")], (-1.9, 0, 1.3), .07, .05)
    for x in (-8.4, -1.5):
        k.vent(top(x, 1, .55, 0), 0, 0, .9, .44, 8, z=.03, mat=BRASS)
    k.sigil(top(.7, 0, 0, .012), .33, solo=True)
    for x, c in ((-8.8, "lamp_amber"), (-6.2, "violet_glow"), (-3.8, "lamp_white"), (-1.6, "violet_glow"), (1.2, "lamp_white")):
        k.lamp(top(x, 2, .5, 0), 0, 0, .26, .09, .012, c)
    # Bomb cells under the belly.
    b = Frame((-4.9, 0, -1.50), (1, 0, 0), (0, 0, -1))
    for i in range(4):
        k.hatch(b, -1.9 + i * 1.25, -.52 if b.v[1] < 0 else .52, 1.1, .82, mat=BRASS, r=.08, handle=False)


def nacelles(k):
    k.prefix = "Nacelle_"
    wing = blade([((-7.6, 2.1, .1), (-2.6, 2.1, .05), .34, .08), ((-7.9, 3.7, .1), (-3.6, 3.7, .08), .26, .06)], deck=.5)
    k.skin(wing, GOLD, {3: BRASS, 7: IVORY, 4: DARK, 5: DARK, 6: DARK}, size=(1.4, .8), name="Wing", decals=(("hatch", .5, 1, .4, .8, .6, .08), ("slots", .5, 1, .75, 6, .6, .24)))
    loop = lambda x, w, t, z=0.: [vec(x, NY + u * w, z + v * t) for u, v in ((.45, 1), (-.45, 1), (-1, .35), (-1, -.35), (-.45, -1), (.45, -1), (1, -.35), (1, .35))]
    pod = Gem([loop(-9.2, .95, .95), loop(-8.2, 1.12, 1.15), loop(-4.4, 1.08, 1.10), loop(-1.6, .66, .66), loop(.9, .05, .05)], True)
    k.skin(pod, GOLD, {3: DARK, 4: DARK, 5: DARK, 7: IVORY, 2: BRASS, 6: BRASS, (3, 0): IVORY, (3, 1): IVORY, (3, 7): IVORY}, ends={0: "gun", 4: IVORY}, size=(1.5, .8), busy=1.2, unique=True, name="Pod", inlay=((1, 0), (2, 0), (1, 7), (2, 1)),
           decals=(("text", 1.3, 0, .5, .34, "SCP-3", "dark"), ("slots", 2.3, 0, .5, 5, .5, .24), ("hatch", 1.7, 1, .5, .9, .5, .07), ("hatch", 1.6, 7, .5, .8, .5, .07)))
    at = lambda s, i, f=.5, h=.014: pod.frame(s, i, f, h)
    k.beads(pod, 6, .5, 1.1, 2.6, 7, .18, .06)
    k.vent(at(1.35, 2, .5, 0), 0, 0, .9, .4, 8, z=.03, mat="frame")
    k.trench(at(2.45, 7, .5, 0), 1.3, .30, 8)
    k.thruster((-11.9, NY, 0), .98, 3.0, 8)
    # Chin repeaters under each pod.
    k.box((-4.6, NY - .36, -1.42), (-2.3, NY + .36, -1.0), .06, DARK, "Mount", cut=.1)
    k.lance((-2.5, NY, -1.24), 3.0, .17)
    # Upswept fin.
    fin = blade([((-9.0, NY + .5, .9), (-5.6, NY + .5, .95), .16, .04), ((-11.2, NY + 1.6, 3.1), (-9.6, NY + 1.6, 3.1), .05, .02)], deck=.45)
    k.skin(fin, GOLD, {7: IVORY, 3: BRASS}, ends={1: BRASS}, size=(1.3, .8), name="Fin", decals=(("slots", .55, 1, .5, 6, .6, .2),))
    k.beads(fin, 7, .5, .2, .9, 5, .16, .03)


def engine(k):
    k.prefix = "Drive_"
    k.thruster((-12.2, 0, 0), 1.12, 3.2, 8)
    for y, z in ((.9, .8), (1.1, -.6)):
        k.rod((-10.6, y * .9, z), (-9.3, y, z), .10, "steel", "Feed", 12)
    for i in range(4):
        k.tube([(-7.6 + i * .7, 2.0, -.7), (-7.5 + i * .7, 2.7, -.95), (-7.4 + i * .7, 3.4, -.5)], .07, ("pipe", "rubber")[i % 2], "Loom", 10, .2)


def build():
    k = AureanKit(seed=1105, g=1.15)
    for section in (cannon, body, nacelles, engine):
        section(k)
    return k.finish(shift=-0.52)


LIVERY = {"soot": ((-10.32, -12.62, 0, .5, .1),), "rust": .03, "dust": .3}
SOCKETS = (("Engine_Core", (-12.75, 0, 0), 180), ("Engine_Pod_L", (-12.45, NY, 0), 180), ("Engine_Pod_R", (-12.45, -NY, 0), 180), ("Weapon_Lance", (12.98, 0, 0), 0), ("Weapon_Chin_L", (0.03, NY, -1.24), 0), ("Weapon_Chin_R", (0.03, -NY, -1.24), 0))
COLLISION = [((-12.52, -2.3, -1.6), (-0.92, 2.3, 2.6), .5), ((-0.92, -1.2, -1.), (8.38, 1.2, 1.3), .4), ((8.38, -1.3, -1.), (12.48, 1.3, 1.3), .4), ((-12.32, 3.1, -1.5), (-0.32, 5.5, 1.3), .4), ((-12.32, -5.5, -1.5), (-0.32, -3.1, 1.3), .4), ((-8.32, 2., -.3), (-3.32, 3.4, .5), .1), ((-8.32, -3.4, -.3), (-3.32, -2., .5), .1)]
SHOTS = {"concept": ((-5.32, -24.0, 22.2), (-0.12, 0, 0), 42), "bow": ((20.48, -11., 8.), (1.28, -.3, 0), 42), "tail": ((-23.52, -13., 10.), (-3.52, -.5, 0), 42), "deck": ((2.98, -8.5, 8.), (-4.12, -.8, .8), 42)}
