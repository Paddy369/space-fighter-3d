"""Aurean Lumen: a courier built as a lantern, with one great crystal in a cage of gold ribs.

Port half in metres, +X forward, +Z up. Cockpit wedge ahead, obsidian engine block astern. Unarmed;
the forward sockets carry its beacon lamps.
"""

from math import cos, pi, sin, tau

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, Gem, blade, keel
from hardsurface import Frame, rect, rounded, vec

HEAD = keel([(2.6, 1.25, .50, 1.55, 0, .16, .80, -1.15), (3.8, 1.10, .46, 1.60, -.05, .12, .74, -1.05), (5.6, .62, .32, 1.18, -.10, .08, .54, -.72), (7.6, .04, .12, .36, -.14, .05, .16, -.30)])
STERN = keel([(-6.1, .90, .50, 1.35, 0, .30, .70, -.95), (-5.2, 1.25, .62, 1.75, 0, .32, .86, -1.25), (-3.4, 1.35, .60, 1.70, 0, .28, .84, -1.25), (-2.5, 1.10, .46, 1.30, 0, .22, .66, -1.0)])
O, R = vec(.1, 0, 0), 1.42


def crystal(k):
    k.prefix = "Lantern_"
    k.crystal(O, (1, 0, 0), 5.3, R, 8, nose=.30, tail=.30, waist=1., solo=True)
    # Four cage ribs bow around the crystal; port pair modelled, mirror gives the rest.
    for a in (40, 140):
        n = vec(0, sin(a * pi / 180), cos(a * pi / 180))
        t = vec(0, n[2], -n[1])
        rows = []
        for x, r, w, h in ((-3.0, 1.10, .26, .20), (-2.0, 1.66, .34, .20), (-.9, 1.98, .40, .20), (.1, 2.06, .44, .22), (1.1, 1.98, .40, .20), (2.2, 1.66, .34, .20), (3.1, 1.20, .26, .20)):
            c = vec(x, 0, 0) + n * r
            rows.append([c + t * (u * w) + n * (v * h) for u, v in ((1, .2), (.45, 1), (-.45, 1), (-1, .2), (-.8, -.6), (.8, -.6))])
        rib = Gem(rows, True)
        k.skin(rib, GOLD, {4: DARK, 3: BRASS, 5: BRASS}, size=(1.1, .6), busy=.9, name="Rib", decals=(("slots", 2.5, 1, .5, 4, .3, .14), ("hatch", 4.4, 1, .5, .4, .22, .04)))
        k.beads(rib, 1, .5, 3.1, 4.2, 4, .10, .05)
        for s in (.35, 5.6):
            k.pod(rib.frame(s, 1, .5, .014), 0, 0, .30, .34, .06, .02, DARK, .05)
            for v in (-.1, .1):
                k.bolt(rib.frame(s, 1, .5, .07), 0, v, .03)
    # Equatorial hoops brace the ribs.
    for x, r in ((-.95, 1.78), (1.15, 1.78)):
        k.lathe((x - .07, 0, 0), (1, 0, 0), [(0, r - .05), (0, r + .07), (.14, r + .07), (.14, r - .05)], DARK, "Hoop", 48, closed=True)
        for i in range(12):
            a = (i + .5) * tau / 12
            n = vec(0, cos(a), sin(a))
            if n[1] > 0:
                k.pod(Frame(vec(x, 0, 0) + n * (r + .07), (1, 0, 0), n), 0, 0, .20, .26, .035, .01, ("frame", BRASS)[i % 2], .04, far=i % 2 == 0)
    for x, s in ((-2.75, 1), (2.85, -1)):
        k.lathe((x, 0, 0), (s, 0, 0), [(-.35, 0), (-.35, .98), (0, .98), (.16, .74), (.16, .50), (.04, .42), (.04, 0)], "gun", "Seat", 36)
        for i in range(10):
            a = (i + .5) * tau / 10
            k.lathe(vec(x + .1 * s, .62 * cos(a), .62 * sin(a)), (s, 0, 0), [(0, 0), (0, .06), (.14, .05), (.16, 0)], "violet_glow", "Spark", 8, far=False, solo=True)


def head(k):
    k.prefix = "Head_"
    k.skin(HEAD, GOLD, {3: DARK, 4: DARK, 2: IVORY}, ends={0: "gun", 3: DARK}, busy=1.3, inlay=((0, 1), (1, 1)), decals=(("hatch", .5, 1, .5, .6, .5, .07), ("slots", 1.35, 1, .55, 5, .4, .18), ("slots", 1.3, 4, .5, 6, .6, .24), ("field", 1.75, 1, .5, .5, .24, "bone"), ("hatch", 2.4, 1, .5, .5, .26, .05)))
    k.crest(HEAD, 1, .026, IVORY, 0, 1)
    top = lambda x, i, f, h=.014: HEAD.frame(HEAD.at_x(x, i, f), i, f, h)
    n = {"a0": (3.35, 0, 1.27), "a1": (3.45, .44, 1.20), "a2": (3.65, .92, .76), "b0": (4.35, 0, 1.38), "b1": (4.35, .40, 1.27), "b2": (4.55, .94, .58), "c0": (5.75, 0, .74), "c1": (5.70, .30, .70), "c2": (5.55, .72, .40)}
    k.loft([[(3.4, 0, 1.2), (3.5, .38, 1.12), (3.65, .78, .6), (3.65, 0, .5)], [(4.35, 0, 1.3), (4.35, .34, 1.18), (4.5, .80, .5), (4.5, 0, .4)], [(5.65, 0, .66), (5.6, .24, .62), (5.5, .58, .34), (5.5, 0, .2)]], "black", "Tub", closed=False)
    k.bridge(n, [("a0", "a1", "b1", "b0"), ("a1", "a2", "b2", "b1"), ("b0", "b1", "c1", "c0"), ("b1", "b2", "c2", "c1")], (4.3, 0, .2), .06, .045)
    k.sigil(top(6.35, 0, 0, .012), .20, solo=True)
    for x in (4.3, 5.1, 5.9):
        k.lamp(top(x, 2, .5, 0), 0, 0, .18, .07, .01, "lamp_white" if x < 5.5 else "violet_glow")
    # Twin beacon lamps under the chin.
    k.box((4.6, .30, -1.12), (6.3, .72, -.62), .05, DARK, "Chin", cut=.1)
    k.lathe((6.2, .51, -.86), (1, 0, 0), [(0, 0), (0, .17), (.22, .19), (.34, .17), (.34, .13), (.28, .11), (.28, 0)], BRASS, "Beacon", 20)
    k.lathe((6.45, .51, -.86), (1, 0, 0), [(0, 0), (0, .12), (.06, .09), (.10, 0)], "violet_glow", "BeaconLens", 16)
    k.vent(top(3.4, 4, .5, 0), 0, 0, .8, .4, 7, z=.03, mat="frame")


def stern(k):
    k.prefix = "Stern_"
    k.skin(STERN, DARK, {1: GOLD, 0: GOLD, 2: BRASS}, ends={0: "gun", 3: "gun"}, busy=1.2, inlay=((0, 1), (1, 1)), decals=(("hatch", 1.5, 1, .5, .9, .6, .08), ("slots", .5, 1, .5, 5, .4, .2), ("slots", 1.6, 4, .5, 7, .8, .3)))
    top = lambda x, i, f, h=.014: STERN.frame(STERN.at_x(x, i, f), i, f, h)
    k.trench(top(-4.3, 0, 0), 1.5, .6, 16, solo=True)
    k.vent(top(-3.9, 2, .5, 0), 0, 0, .9, .36, 8, z=.03, mat=BRASS)
    for x, c in ((-5.4, "lamp_amber"), (-3.0, "lamp_white")):
        k.lamp(top(x, 1, .85, .014), 0, 0, .16, .07, .01, c)
    # Small swept fins steady the stern.
    fin = blade([((-5.6, 1.5, .05), (-3.2, 1.55, .05), .18, .04), ((-7.0, 3.5, .30), (-5.7, 3.5, .30), .05, .02)], deck=.45)
    k.skin(fin, GOLD, {3: BRASS, 7: IVORY, 4: DARK, 5: DARK, 6: DARK}, ends={1: BRASS}, size=(1.1, .7), unique=True, name="Fin", decals=(("text", .42, 1, .5, .20, "LUX", "dark"), ("slots", .72, 1, .5, 4, .26, .12)))
    k.beads(fin, 7, .5, .2, .9, 5, .13, .035)
    k.strut((-4.9, 1.45, .05), (-3.6, 1.50, .05), .38, .44, DARK, .8)
    # Three drives in a triangle.
    k.thruster((-8.2, 0, .50), .62, 2.3, 6)
    k.thruster((-8.05, 1.02, -.42), .62, 2.2, 6)
    k.box((-6.5, 0, -.5), (-5.9, .7, .1), .05, "gun", "Yoke", cut=.1)


def build():
    k = AureanKit(seed=1103)
    for section in (crystal, head, stern):
        section(k)
    return k.finish(shift=0.35)


LIVERY = {"soot": ((-6.05, -7.75, 0, .5, .1),), "rust": .03, "dust": .3}
SOCKETS = (("Engine_Core", (-7.88, 0, .50), 180), ("Engine_Low_L", (-7.73, 1.02, -.42), 180), ("Engine_Low_R", (-7.73, -1.02, -.42), 180), ("Weapon_Beacon_L", (6.95, .51, -.86), 0), ("Weapon_Beacon_R", (6.95, -.51, -.86), 0))
COLLISION = [((-7.75, -1.9, -1.3), (-2.15, 1.9, 1.4), .4), ((-2.65, -2.1, -2.1), (3.55, 2.1, 2.1), .8), ((2.95, -1.6, -1.15), (7.85, 1.6, 1.35), .4), ((-6.65, 1.5, -.1), (-2.85, 3.5, .5), .08), ((-6.65, -3.5, -.1), (-2.85, -1.5, .5), .08)]
SHOTS = {"concept": ((-4.35, -16.4, 12.5), (-0.45, 0, 0), 46), "bow": ((12.85, -7.5, 5.), (0.95, -.2, 0), 48), "tail": ((-14.15, -8., 5.4), (-1.25, -.2, 0), 48), "deck": ((3.95, -6.2, 5.), (0.55, -.2, 0), 42)}
