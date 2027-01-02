"""Aurean Corona: a cruiser whose crystal dome throws a sunburst of swept blades.

Port half in metres, +X forward, +Z up. Long gold rays and short obsidian ones fan out from the
dome, and a needle prow carries the forward guns.
"""

from math import cos, radians, sin

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, arc, blade, keel
from hardsurface import Frame, vec

HULL = keel([(-32.0, 4.0, 3.0, 6.4, .2, .5, 3.4, -4.6), (-27.0, 5.4, 3.4, 8.2, .2, .5, 4.2, -5.8), (-14.0, 6.0, 3.6, 9.4, .1, .45, 4.8, -6.2), (-12.2, 6.0, 3.6, 9.4, .1, .45, 4.8, -6.2), (4.0, 5.4, 3.2, 8.6, 0, .4, 4.4, -5.6),
             (14.0, 4.2, 2.4, 6.2, -.1, .35, 3.2, -4.2), (15.6, 4.0, 2.3, 5.9, -.1, .35, 3.1, -4.0), (30.0, 2.1, 1.3, 3.1, -.2, .22, 1.6, -2.2), (43.1, .10, .08, .2, -.3, .06, .1, -.6)])
CX = -6.0
RAYS = ((52, 27., 1), (74, 24., 0), (94, 34.5, 1), (113, 27., 0), (130, 37.5, 1), (147, 29., 0))


def spot(a, r, z=0.):
    return vec(CX + r * cos(radians(a)), r * sin(radians(a)), z)


def hull(k):
    k.prefix = "Hull_"
    mats = {3: DARK, 4: DARK, 2: BRASS} | {(r, i): DARK for r in (2, 5) for i in range(5)} | {(7, 0): IVORY, (7, 1): IVORY, (7, 2): IVORY}
    k.skin(HULL, GOLD, mats, ends={0: "gun"}, busy=1.3, inlay=((1, 1), (0, 1), (4, 1), (6, 1), (7, 1)), decals=(
        ("hatch", 1.3, 1, .5, 2.8, 2.2, .3), ("slots", 4.4, 1, .6, 8, 2.2, .8), ("slots", 6.3, 1, .5, 8, 2., .7), ("field", 6.6, 1, .5, 3., 1.2, "bone"), ("slots", 3.5, 4, .5, 9, 3.4, 1.2), ("hatch", 1.5, 4, .5, 3.4, 2.4, .3), ("hatch", 6.5, 4, .5, 3., 1.8, .3)))
    k.crest(HULL, 1, .11, IVORY, 0, 7)
    at = lambda x, i, f=.5, h=None: HULL.frame(HULL.at_x(x, i, f), i, f, k.kw["h"] if h is None else h)
    for r, n in ((3, 16), (4, 11), (6, 15)):
        for f in (.35, .7):
            k.beads(HULL, 1, f, r + .08, r + .92, n, .42, .19, "lamp_amber", skip=5)
    k.beads(HULL, 2, .5, 1.1, 6.9, 34, .8, .2)
    k.trench(at(22.5, 0, 0), 11., 1.5, 40, solo=True)
    k.trench(at(-27.0, 0, 0), 7.6, 2.0, 30, solo=True)
    k.chevrons(at(35.0, 0, 0, .05), 4, 1.3, mat=BRASS)
    k.sigil(at(11.4, 0, 0, .03), 1.6, solo=True)
    k.battery((16.0, 0, 4.0), .95, solo=True)
    for x in (-29.5, 8.5, 18.5):
        k.vent(at(x, 1, .45, 0), 0, 0, 2.2, 1.3, 8, z=.14, mat=BRASS)
    for x, c in ((-30, "lamp_amber"), (12, "lamp_white"), (33, "lamp_white")):
        k.pill(at(x, 1, .85), 0, 0, 1., .3, c, BRASS)
    # Forked prow spurs.
    spur = blade([((13.0, 5.4, -.1), (24.0, 4.0, -.1), .7, .18), ((20.5, 8.2, -.2), (29.0, 6.6, -.2), .4, .12), ((32.5, 7.2, -.3), (35.5, 6.4, -.3), .1, .05)], deck=.5)
    k.skin(spur, GOLD, {7: IVORY, 3: BRASS, 4: DARK, 5: DARK, 6: DARK}, ends={2: IVORY}, size=(3., 1.6), name="Spur", inlay=((0, 1), (1, 1)))
    k.battery((21.0, 6.3, .35), .62)


def sun(k):
    """Crystal dome in a stepped drum."""
    k.prefix = "Sun_"
    o = vec(CX, 0, 0)
    k.tier(CX, lambda a: [(11.6, 5.4), (12.6, 3.4), (12.6, 2.0), (6., 2.0), (6., 5.4)], n=14, edges=(0, 1, 4), mats={0: GOLD, 1: DARK, 4: GOLD}, size=(4., 2.6), h=.05, c=.016, busy=.9)
    k.tier(CX, lambda a: [(8.6, 7.6), (9.6, 5.4), (4., 5.3), (4., 7.6)], n=14, edges=(0, 3), mats={0: DARK, 3: GOLD}, size=(3.4, 2.2), h=.05, c=.016, busy=.8)
    k.lathe(o, UP, [(7.5, 7.0), (7.5, 7.9), (8.4, 7.7), (8.6, 7.1), (8.6, 6.5), (7.5, 6.4)], BRASS, "Collar", 72, closed=True)
    k.lathe(o, UP, [(7.4, 0), (7.4, 6.5), (8.9, 6.1), (10.3, 5.1), (11.3, 3.6), (11.9, 1.8), (12.1, 0)], "glass", "Dome", 14, veins=(.30, .075, .62))
    k.lathe(o, UP, [(7.4, 0), (7.4, 2.6), (10.2, 1.6), (11.4, 0)], "violet_glow", "Flame", 10)
    for i in range(7):  # Gold ribs meet over the crystal.
        a = radians(180 * (i + .5) / 7)
        n = vec(cos(a), sin(a), 0)
        k.tube([o + n * r + vec(0, 0, z) for r, z in ((6.75, 7.9), (6.25, 9.0), (5.25, 10.4), (3.7, 11.45), (1.0, 12.1))], .20, GOLD, "Rib", 8, .6)
    k.lathe(o + vec(0, 0, 11.8), UP, [(0, 0), (0, 1.3), (.35, 1.2), (.7, .5), (3.4, .08), (3.4, 0)], IVORY, "Finial", 20)
    for i in range(22):
        a = 180 * (i + .5) / 22
        n = vec(cos(radians(a)), sin(radians(a)), 0)
        k.plate(Frame(o + n * 9.12 + vec(0, 0, 6.5), UP, n * 2.2 + vec(0, 0, 1)), [(-.35, -.2), (.35, -.2), (.35, .2), (-.35, .2)], .09, .01, "lamp_amber" if i % 4 else "black", "Window", base=.03, far=False, decals=())
    k.lathe(o, (0, 0, -1), [(5.0, 0), (5.0, 7.2), (6.6, 6.2), (7.2, 5.0), (7.2, 0)], DARK, "Under", 32)
    k.crystal((CX, 0, -7.4), (1, 0, 0), 7.5, 1.3, 8, solo=True, cage=BRASS)


def rays(k):
    for q, (a, length, gold) in enumerate(RAYS):
        k.prefix = f"Ray{q}_"
        d, side = vec(cos(radians(a)), sin(radians(a)), 0), vec(sin(radians(a)), -cos(radians(a)), 0)
        w, t, z = (3.3, 1.15, 1.3) if gold else (1.9, .7, .6)
        lean = d * 1.0 - side * .16  # Tips bend aft.
        ribs = []
        for u, kw, kt in ((.24, .78, 1.), (.52, 1., .85), (.78, .70, .55), (1., .05, .10)):
            c = vec(CX, 0, z) + lean * (length * u)
            ribs.append((c - side * (w * kw), c + side * (w * kw), t * kt, t * kt * .24))
        b = blade(ribs, deck=.42)
        mats = {7: IVORY, 3: BRASS, 4: DARK, 5: DARK, 6: DARK, (2, 0): IVORY, (2, 1): IVORY, (2, 2): IVORY} if gold else {7: BRASS, 3: BRASS}
        k.skin(b, GOLD if gold else DARK, mats, ends={3: IVORY}, size=(3.4, 1.8), busy=1.1, name="Ray", inlay=((0, 1), (1, 1)) if gold else (), decals=(("slots", .5, 1, .5, 7, 1.8, .7), ("hatch", 1.4, 1, .5, 1.8, 1.2, .2)) if gold else ())
        if gold:
            k.beads(b, 7, .5, .3, 2.2, 14, .6, .13)
            k.beads(b, 0, .5, .2, 1.6, 9, .36, .17, "lamp_amber", skip=4)
            k.battery(b.point(1.25 if q == 0 else .72, 1, .5), .7 if q == 0 else .85)  # The short ray starts inside the drum.
        else:
            k.edge([b.point(s, 1, .5) + vec(0, 0, .05) for s in (.1, 1., 2., 2.8)], .12, "violet_glow", n=8, name="Feed")
        for s in (-1, 1):
            k.rod(vec(CX, 0, z - .9 * t) + lean * (length * .2) + side * (s * w * .5), vec(CX, 0, z - .7 * t) + lean * (length * .42) + side * (s * w * .5), .28, "steel", "Ram", 10)


def engine(k):
    k.prefix = "Drive_"
    k.thruster((-42.4, 2.9, .9), 2.7, 10.6, 8)
    k.thruster((-39.6, 8.1, -.5), 2.1, 9.4, 8)
    k.slab([(-33, 5.0), (-24, 5.0), (-24, 9.6), (-31, 9.8), (-33, 8.4)], -2.0, 1.6, .5, DARK, name="Yoke", size=(3.4, 2.), h=.05, c=.016)
    k.lathe((-38.0, 0, -2.0), (1, 0, 0), [(0, 0), (0, .8), (.4, 1.0), (7, 1.0), (7, 0)], "frame", "Pump", 20)
    tail = blade([((-34.0, 4.4, 3.4), (-22.5, 4.4, 4.6), .6, .16), ((-39.0, 7.4, 9.0), (-32.0, 7.4, 9.0), .36, .1), ((-42.5, 9.2, 13.5), (-39.8, 9.2, 13.5), .12, .05)], deck=.5)
    k.skin(tail, GOLD, {7: IVORY, 3: BRASS}, ends={2: IVORY}, size=(3., 1.7), name="Fin", inlay=((0, 1), (0, 5)))
    k.beads(tail, 7, .5, .2, 1.8, 11, .5, .1)


def build():
    k = AureanKit(seed=1108, g=3.2)
    for section in (hull, sun, rays, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-33.0, -42.0, 0, .5, .12),), "rust": .03, "dust": .3}


def _mount(q):
    a, length, _ = RAYS[q]
    d, side = vec(cos(radians(a)), sin(radians(a)), 0), vec(sin(radians(a)), -cos(radians(a)), 0)
    p = vec(CX, 0, 1.3) + (d - side * .16) * (length * (.24 + .28 * .72))
    return tuple(round(float(v), 2) for v in (p[0] + 4.4 * .85, p[1], p[2] + 1.05 + .95 * .85))


SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, (x, y, z), yaw in (("Engine_Inner", (-42.45, 2.9, .9), 180), ("Engine_Outer", (-39.65, 8.1, -.5), 180), ("Weapon_Ray_Fore", _mount(0), 0), ("Weapon_Ray_Mid", _mount(2), 0), ("Weapon_Ray_Aft", _mount(4), 0), ("Weapon_Spur", (23.75, 6.3, .95), 0)) for side, s in (("L", 1), ("R", -1))) + (("Weapon_Prow", (20.2, 0, 4.9), 0),)
COLLISION = [((-33, -9.2, -6.), (6., 9.2, 5.8), 3.), ((6., -6., -4.4), (28., 6., 4.4), 2.), ((28., -2.6, -2.2), (41., 2.6, 2.), 1.6), ((-18.5, -12.4, 2.), (6.5, 12.4, 10.5), 5.), ((-42.3, -10.3, -3.), (-32., 10.3, 3.8), 1.5)] + [(lo, hi, .6) for s in (1, -1) for lo, hi in (
    ((-2., min(s * 9., s * 19.), 0), (11., max(s * 9., s * 19.), 2.6)), ((-13., min(s * 11., s * 32.), 0), (-3., max(s * 11., s * 32.), 2.6)), ((-29., min(s * 9., s * 26.), 0), (-13., max(s * 9., s * 26.), 2.6)), ((12., min(s * 4., s * 8.), -.8), (33., max(s * 4., s * 8.), .8)))]
SHOTS = {"concept": ((-13.2, -81.4, 96.8), (-.5, 0, 0), 42), "bow": ((74., -44., 34.), (2., -2., 0), 42), "tail": ((-80., -44., 38.), (-4., -2., 1), 42), "deck": ((22., -32., 32.), (-5., -4., 3.), 42)}
