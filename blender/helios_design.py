"""Aurean Helios: an orbital palace, a stepped pyramid under a captive crystal sun inside a great golden ring.

Port half in metres, +X forward, +Z up. Eight spokes carry the ring, and each ends in a ray pier
with a gun or a dock.
"""

from math import cos, pi, radians, sin, tau

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, arc, blade
from hardsurface import Frame, vec

RING = arc(0, 74.0, 6.4, 3.6, 0, 180, 32, e=.24, deck=.5)
STEPS = ((44.0, 4.0, 11.5, 5.0, GOLD), (36.0, 11.5, 18.0, 4.4, DARK), (28.5, 18.0, 24.5, 4.0, GOLD), (21.5, 24.5, 30.0, 3.4, DARK), (15.5, 30.0, 34.5, 2.6, GOLD))
UNDER = ((38.0, -4.0, -10.5, 7.0, DARK), (28.0, -10.5, -17.5, 7.5, GOLD), (17.5, -17.5, -25.0, 7.5, DARK))
SUN = 47.5


def turn(a, r, z=0.):
    return vec(r * cos(radians(a)), r * sin(radians(a)) if a not in (0, 180) else 0., z)


def palace(k):
    k.prefix = "Palace_"
    kw = dict(n=12, size=(8., 4.4), h=.10, c=.03)
    k.tier(0, lambda a: [(47.0, 3.4), (48.5, 1.2), (48.5, -1.6), (46.0, -4.2), (12., -4.2), (12., 4.1), (44.5, 4.1)], edges=(0, 1, 2, 3, 6, 5), mats={0: GOLD, 1: BRASS, 2: GOLD, 3: DARK, 6: IVORY, 5: GOLD}, busy=1., **kw)
    for q, (r, z0, z1, lean, mat) in enumerate(STEPS):
        k.tier(0, lambda a: [(r - lean, z1), (r, z0), (6., z0 - .6), (6., z1)], edges=(0, 3), mats={0: mat, 3: GOLD}, busy=1.2 - q * .1, **kw)
        k.edge([turn(a * 15., r - lean, z1 + .05) for a in range(13)], .26, IVORY, name="Cornice")
        rows = (.30, .58, .84) if q < 3 else (.35, .72)
        count = int(pi * r / 2.3)
        for f in rows:
            for i in range(count):
                a = 180 * (i + .5) / count
                if (a % 15) < 1.4 or (a % 15) > 13.6 or k.rng.random() < .22:
                    continue
                mid = (int(a // 15) + .5) * 15  # Windows lie in the flat face, not on the arc.
                n, t = turn(mid, 1.), turn(mid + 90, 1.) if mid else vec(0, 1, 0)
                R = (r - lean * f) * cos(radians(7.5))
                p = n * R + t * (R * sin(radians(a - mid)) / cos(radians(a - mid))) + vec(0, 0, z0 + (z1 - z0) * f)
                k.plate(Frame(p, t, n * (z1 - z0) + vec(0, 0, lean)), [(-.62, -.26), (.62, -.26), (.62, .26), (-.62, .26)], .16, .02, "lamp_amber", "Window", base=.05, far=i % 2 == 0, decals=())
        for a in range(0, 181, 45) if q < 4 else ():  # Processional stairs of light climb each axis.
            a_ = min(max(a, 0), 180)
            n = turn(a_ + (0 if a in (0, 180) else 7.5), 1.)
            if a in (0, 180):
                continue
            c = cos(radians(7.5))
            lo, hi = n * (r * c) + vec(0, 0, z0), n * ((r - lean) * c) + vec(0, 0, z1)
            f = Frame((lo + hi) / 2, hi - lo, n * (z1 - z0) + vec(0, 0, lean))
            L = float(((hi - lo) @ (hi - lo)) ** .5)
            k.plate(f, [(-L / 2, -1.7), (L / 2, -1.5), (L / 2, 1.5), (-L / 2, 1.7)], .55, .12, IVORY if mat == DARK else BRASS, "Stair", base=.2, decals=())
            k.plate(f.moved(0, 0, .5), [(-L * .47, -.35), (L * .47, -.35), (L * .47, .35), (-L * .47, .35)], .18, .03, "violet_glow", "StairLight", base=.05, decals=())
    for q, (r, z0, z1, lean, mat) in enumerate(UNDER):
        k.tier(0, lambda a: [(r, z0), (r - lean, z1), (6., z1), (6., z0 + .6)], edges=(0, 1), mats={0: mat, 1: DARK}, busy=1., **kw)
        k.edge([turn(a * 15., r - lean, z1 - .05) for a in range(13)], .26, BRASS, name="Cornice")
        for i in range(24):
            mid = (i // 2 + .5) * 15
            n, t = turn(mid, 1.), turn(mid + 90, 1.)
            R, f = (r - lean * .5) * cos(radians(7.5)), (-.24, .24)[i % 2]
            k.plate(Frame(n * R + t * (f * R * .26) + vec(0, 0, (z0 + z1) / 2), t, n * (z0 - z1) - vec(0, 0, lean)), [(-1., -.3), (1., -.3), (1., .3), (-1., .3)], .2, .03, "violet_glow", "Port", base=.05, decals=())
    k.lathe((0, 0, -25.0), (0, 0, -1), [(-.5, 0), (-.5, 8.0), (1.2, 8.0), (2.4, 6.0), (2.4, 0)], BRASS, "Root", 36)
    k.crystal((0, 0, -33.0), UP, 20., 4.2, 8, solo=True)
    for i in range(4):
        a = 22.5 + 45 * i
        k.tube([turn(a, 6.2, -26.5), turn(a, 6.6, -31.), turn(a, 5.2, -37.), turn(a, 2.4, -41.5)], .7, GOLD, "Claw", 8, 2.)
    # Machine clutter on the terraces.
    for a in range(6, 180, 12):
        k.pod(Frame(turn(a, 41.6 if a % 24 else 42.4, 4.1), turn(a, 1.), UP), 0, 0, 2.6, 3.0, 1.6 if a % 24 else 1., .3, ("frame", BRASS)[(a // 12) % 2], .5, far=a % 24 == 6)
        k.pill(Frame(turn(a + 6, 45.9, 3.95), turn(a + 96, 1.), UP), 0, 0, 2., .6, "lamp_white" if a % 36 == 6 else "lamp_amber", BRASS)
    for a in (30, 75, 105, 150):
        d = turn(a, 1.)
        k.battery(turn(a, 33.9, 11.5), 1.6, aim=d)


def sun(k):
    """A glowing crystal ball held by gold claws inside two slim rings."""
    k.prefix = "Sun_"
    o = vec(0, 0, SUN)
    k.lathe((0, 0, 34.5), UP, [(-.5, 0), (-.5, 11.0), (1.0, 11.0), (2.0, 9.4), (2.0, 7.4), (3.6, 6.0), (3.6, 0)], BRASS, "Socle", 48)
    R = 10.0
    k.lathe(o, UP, [(-R, 0)] + [(-R * cos(pi * i / 8), R * sin(pi * i / 8)) for i in range(1, 8)] + [(R, 0)], "glass", "Ball", 14, veins=(.36, .10, .74))
    k.lathe(o, UP, [(-R * .9, 0)] + [(-R * .9 * cos(pi * i / 6), R * .9 * sin(pi * i / 6)) for i in range(1, 6)] + [(R * .9, 0)], "violet_glow", "Flame", 12)
    for i in range(4):
        a = 22.5 + 45 * i
        k.tube([turn(a, 8.2, 35.5), turn(a, 11.2, 40.5), turn(a, 12.0, 47.0), turn(a, 9.2, 54.5), turn(a, 3.8, 59.0)], .62, GOLD, "Claw", 8, 2.5)
    for ax, r in (((.34, 0, 1.), 15.0), ((-.62, 0, 1.), 17.2)):
        k.lathe(o, ax, [(-.5, r - .6), (-.7, r), (-.5, r + .6), (.5, r + .6), (.7, r), (.5, r - .6)], GOLD if r < 16 else IVORY, "Orbit", 80, closed=True, solo=True)
    k.lathe(o + vec(0, 0, 9.8), UP, [(0, 0), (0, 3.2), (1.0, 2.8), (1.8, 1.2), (8.5, .12), (8.5, 0)], BRASS, "Finial", 20)


def ring(k):
    k.prefix = "Ring_"
    spokes = {0, 31, 7, 8, 15, 16, 23, 24}
    mats = {7: IVORY, 3: BRASS, 4: DARK, 5: DARK, 6: DARK} | {(r, i): DARK for r in spokes for i in (0, 1, 2)}
    free = [r for r in range(32) if r not in spokes]
    k.skin(RING, GOLD, mats, size=(6.6, 3.6), busy=1.2, inlay=tuple((r, 1) for r in free[::2]), decals=tuple(("slots", r + .5, 1, .5, 7, 3.2, 1.3) for r in free[1::4]) + tuple(("hatch", r + .5, 1, .5, 3.6, 3., .4) for r in free[3::4]))
    k.crest(RING, 1, .2, IVORY)
    k.crest(RING, 2, .2, IVORY)
    for i in (0, 2):
        for r in free:
            k.beads(RING, i, .5, r + .1, r + .9, 5, .95, .40, "lamp_amber", skip=4)
    k.beads(RING, 3, .5, 0, 32, 64, 1.6, .5)
    k.beads(RING, 7, .5, 0, 32, 64, 1.6, .5)
    for r in (3.5, 11.5, 20.5, 28.5):
        k.trench(RING.frame(r, 1, .5, 0), 5.0, 3.0, 20)
    for r in (5.5, 9.5, 13.5, 18.5, 22.5, 26.5):
        k.vent(RING.frame(r, 5, .5, 0), 0, 0, 4., 2.6, 8, z=.3, mat="frame")
    for a in (22.5, 67.5, 112.5, 157.5):
        k.battery(turn(a, 74.0, 3.5), 1.9, aim=turn(a, 1.))


def spokes(k):
    for q, a in enumerate((0, 45, 90, 135, 180)):
        k.prefix = f"Spoke{q}_"
        start, axis, side = len(k.parts), turn(a, 1.), turn(a + 90, 1.) if a not in (0, 180) else vec(0, 1 if a == 0 else -1, 0)
        k.strut(axis * 46.5, axis * 69.0, 9.0, 5.0, DARK, .82, h=.10, c=.03, size=(6., 3.4), inlay=(1,))
        k.edge([axis * 47. + vec(0, 0, 2.6), axis * 68.5 + vec(0, 0, 2.18)], .42, "violet_glow", n=8, name="Feed")
        for s in (-1, 1):
            k.edge([axis * 47. + side * (s * 1.5) + vec(0, 0, 2.5), axis * 68.5 + side * (s * 1.25) + vec(0, 0, 2.1)], .20, BRASS, n=6, name="Rail")
            k.rod(axis * 45. + side * (s * 3.) + vec(0, 0, -3.0), axis * 69. + side * (s * 2.5) + vec(0, 0, -2.4), .62, "steel", "Ram", 12)
            for i in range(6):
                k.plate(Frame(axis * (49.5 + i * 3.3) + side * (s * (4.5 - i * .125)) + vec(0, 0, 0), axis, side * s), [(-.8, -.4), (.8, -.4), (.8, .4), (-.8, .4)], .3, .03, "lamp_amber" if i % 3 else "violet_glow", "Window", base=.3, far=i % 2 == 0, decals=())
        # Ray pier beyond the ring.
        if a != 180:
            ribs = [(axis * u - side * w, axis * u + side * w, t, t * .25) for u, w, t in ((77.0, 6.4, 3.0), (84.0, 5.2, 2.5), (100.0, .3, .25))]
            pier = blade(ribs, deck=.45)
            k.skin(pier, GOLD, {7: BRASS, 3: BRASS, 4: DARK, 5: DARK, 6: DARK, (1, 0): IVORY, (1, 1): IVORY, (1, 2): IVORY}, ends={2: IVORY}, size=(5., 3.), name="Pier", inlay=((0, 1),))
            k.battery(axis * 82.5 + vec(0, 0, 2.35), 1.5, aim=axis)
            for s in (-1, 1):
                k.edge([axis * 78. + side * s * 6.3 + vec(0, 0, .2), axis * 84. + side * s * 5.35 + vec(0, 0, .2)], .30, "violet_glow", n=8, name="Feed")
        if a in (0, 180):
            k.solo(start)
    k.prefix = "Dock_"
    for a in (67.5, 112.5):  # Docks open in the palace rim.
        f = Frame(turn(a, 48.5 * cos(radians(7.5)) + .1, -.2), turn(a + 90, 1.), turn(a, 1.))
        k.bay(f, 9.6, 3.6, 1.8, lights=4)


def engine(k):
    k.prefix = "Drive_"
    k.thruster((-99.2, 0, 0), 5.6, 20.0, 8)
    for s in (1, -1):
        k.rod((-84., 3.6, s * 3.4), (-76., 3.6, s * 2.4), .7, "steel", "Feed", 12)
    for y, z in ((6.2, 0),):
        k.strut((-91., y - 1.5, z), (-76., y + 1.5, z), 2.0, 3.0, GOLD, 1.1, h=.08, c=.03, size=(5., 2.))


def build():
    k = AureanKit(seed=1111, g=6.4)
    for section in (palace, sun, ring, spokes, engine):
        section(k)
    return k.finish()


def _pier(a, r=82.5 + 4.4 * 1.5):
    return tuple(round(float(v), 2) for v in turn(a, r, 2.35 + .95 * 1.5))


LIVERY = {"soot": ((-84.0, -98.0, 0, .5, .12),), "rust": .03, "dust": .3}
SOCKETS = (("Engine_Station", (-99.25, 0, 0), 180), ("Weapon_Bow", _pier(0), 0)) + tuple((f"{n}_{side}", (p[0], s * p[1], p[2]), s * yaw) for n, p, yaw in (("Weapon_Fore", _pier(45), 45), ("Weapon_Flank", _pier(90), 90), ("Weapon_Aft", _pier(135), 135), ("Bay_Fore", (19.3, 46.6, -.2), 67.5), ("Bay_Aft", (-19.3, 46.6, -.2), 112.5)) for side, s in (("L", 1), ("R", -1)))
COLLISION = [((-46., -46., -10.), (46., 46., 11.5), 16.), ((-30., -30., 11.), (30., 30., 35.), 12.), ((-12., -12., 35.), (12., 12., 60.), 5.), ((-24., -24., -26.), (24., 24., -9.), 10.), ((-98., -6., -6.), (-44., 6., 6.), 1.5), ((44., -5., -3.), (94., 5., 3.5), 1.5), ((-5., -94., -3.), (5., 94., 3.5), 1.5)] + [
    ((x - 15., y - 15., -3.8), (x + 15., y + 15., 3.8), 9.) for x in (52., -52.) for y in (52., -52.)] + [((x - 9., y - 16., -3.8), (x + 9., y + 16., 3.8), 4.) for x in (70., -70.) for y in (24., -24.)] + [((x - 16., y - 9., -3.8), (x + 16., y + 9., 3.8), 4.) for x in (24., -24.) for y in (70., -70.)]
SHOTS = {"concept": ((-66.0, -209.0, 187.0), (-1., 0, 4), 42), "bow": ((190., -120., 100.), (2., -2., 8), 42), "tail": ((-200., -110., 96.), (-6., -2., 8), 42), "deck": ((74., -70., 74.), (4., -6., 20.), 42)}
