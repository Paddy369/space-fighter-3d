"""Ozuun Geode: a rough dark shell, cracked open toward the bow, with a bright crystal cavern for a hangar.

Port half in metres, +X forward, +Z up. Each half shell is a mosaic of thick facets in four mineral layers, turned open
about the stern. Two gates per side lead from the cavern to the flank.
"""

from collections import Counter
from math import cos, pi, sin, sqrt
import random

from ozuun_kit import CUT, OzuunKit, Stone, steps, vec
from ozuun_large import arrows, beads, grow, hexagon, point, polar

SIZE, EYE, HINGE, OPENING = vec(76, 44, 31), vec(-6, 0, 0), (-74, 0, 0), 7.5
GATES = {"Aft": -25., "Fore": 21.}
LAYERS = ((1., .93, None), (.93, .895, "stone_lilac"), (.895, .845, "stone_obsidian"), (.845, .74, "crystal_violet"))


def rock():
    """Facets of the port half as corner loops with outward normals."""
    rng, pts = random.Random(12), []
    for i in range(66):
        z = 1 - 2 * (i + .5) / 66
        a, q = i * 2.39996, sqrt(1 - z * z)
        if q * sin(a) < .07:
            continue
        d = vec(.9 * q * cos(a), q * sin(a), z) + vec(*(rng.uniform(-.1, .1) for _ in range(3)))
        p = d / sqrt(d @ d) * SIZE * rng.uniform(.94, 1.035)
        pts.append(vec(max(p[0], -69.5), p[1], p[2]))  # Room for the drives.
    pts += [vec(-64.5, 0, 3), vec(-56, 0, 20), vec(-30, 0, 31), vec(5, 0, 33), vec(36, 0, 26), vec(62, 0, 12), vec(70, 0, -6), vec(40, 0, -25), vec(0, 0, -32), vec(-45, 0, -25)]
    half = Stone.hull(pts + [p * vec(1, -1, 1) for p in pts]).half()
    return [([p for p, _ in loop], half.planes[i][0]) for i, loop in half.faces.items() if half.tags[i] == "skin"]


def pattern(o):
    return int(abs(o[0]) * 13 + abs(o[2]) * 5) % 4


def crust(f):
    """Nested triangles in low relief with lights; some facets stay plain."""
    lot = pattern(f.frame.o)
    if f.area < 40:
        return f.nested(.14, 1, w=.016)
    out = f.nested(.15, 1, w=.018)
    if lot == 0:
        out += beads(f, .24, .24, .026, .9) + arrows(f, pitch=.34, w=.018, d=.42, n=5, least=.2, most=.8)
    elif lot == 1:
        out += f.meander(None, .20, .17, .014) + f.nested(.60, 2, .10, .012)
    elif lot == 2:
        out += f.nested(.19, 1, w=.008)
    return out


def shell(k):
    faces = []
    for loop, n in rock():
        c = sum(loop) / len(loop)
        if c[0] > 52 or c[0] < -60 or c[0] > 14 and c[2] > 16 and c[1] < 17:  # Broken bow, open stern, and a crack that widens forward.
            continue
        faces.append((loop, n, c, 0 if c[0] < -30 else 1 if c[0] < 12 else 2))
    for x in GATES.values():  # A gate takes the two facets nearest to it.
        for _ in range(2):
            faces.pop(min(range(len(faces)), key=lambda i: abs(faces[i][2][0] - x) + abs(faces[i][2][2]) * 1.3 + (44 - faces[i][2][1]) * .8))
    key = lambda p, q, band: (band, frozenset((tuple(p.round(2)), tuple(q.round(2)))))
    seen = Counter(key(a, b, band) for loop, _, _, band in faces for a, b in zip(loop, loop[1:] + loop[:1]))
    for m, (loop, n, c, band) in enumerate(faces):
        k.prefix = f"Shell{m}_"
        rim = [(a, b) for a, b in zip(loop, loop[1:] + loop[:1]) if seen[key(a, b, band)] == 1]
        coat = ("stone_basalt", "stone_smoke", "stone_basalt", "stone_obsidian")[int(abs(c[0]) * 7 + c[1] * 3) % 4]
        for outer, inner, mat in LAYERS:
            scaled = lambda q, s: EYE + (q - EYE) * s
            slab = Stone.hull([scaled(q, s) for s in (outer, inner) for q in loop])
            tags = []
            for pn, d in slab.planes:
                on = lambda q, s: abs(pn @ scaled(q, s) - d) < 1e-3
                tags.append("out" if pn @ n > .999 else "in" if pn @ n < -.999 else "rim" if any(on(a, outer) and on(b, outer) for a, b in rim) else "hidden")
            slab = Stone(slab.planes, tags)
            keep = {"rim"} | ({"out"} if outer == 1. else set()) | ({"in"} if mat == "crystal_violet" else set())
            order = [slab.tags[i] for i in slab.faces]
            first, raw = len(k.parts), mat == "crystal_violet"
            if raw:
                slab = slab.tagged(CUT, lambda _: True)
            moved = slab.moved(((-2.2, 0, 2.2)[band], 0, 0)).turned((0, 0, 1), OPENING, HINGE).moved((0, .9, 0))
            lift = steps(2 + m % 2, .24, -.11, .13) if pattern(k.facet_frame(moved, tags.index("out")).o) > 1 else steps(1, .10, .03)
            k.stone(moved, mat or coat, "Slab", c=.014, inlay={"out": crust}, relief={"out": lift}, mats={"out": coat}, grit=.34, rough=.17, reach=.75, base=.06)
            k.parts[first:] = [p for p, tag in zip(k.parts[first:], order) if tag in keep]
            if raw:
                whole = Stone(moved.planes, [CUT if t == "in" else "skin" for t in tags])
                grow(k, whole, 5 if c[2] > 0 else 8, k.rng.choice((4.5, 6., 9.)), .5, k.rng.choice((None, None, "crystal_orchid", "crystal_smoke")), lit=.10, density=.5)


def cavern(k):
    """Landing prisms on the axis and a thicket of great crystals at the back."""
    k.prefix = "Deck_"
    mark = lambda f: f.nested(.08, 1, w=.02) + beads(f, .17, .13, .030, 1.) + arrows(f, pitch=.24, w=.022, d=.3, n=4, least=.15, most=.5)
    for i in range(6):
        x, z = -40 + i * 15.5, -8.5 - i * .5
        pad = hexagon((x, 0, 0), 6.6 + .25 * i, z, z + 1.5, .95)
        k.stone(pad, "stone_lilac" if i % 2 else "stone_obsidian", "Pad", c=.014, inlay={"top": mark, "side": lambda f: beads(f, .1, .3, .028, 1.)}, relief={"top": steps(1, .12, .03)})
        k.gem(hexagon((x, 0, 0), 4.6, z - 1.4, z + .1), "oz_glow", "PadLight", density=.4)
        k.stone(hexagon((x, 0, 0), 4., z - 6., z - 1.5, 1.2, low=.2), "stone_obsidian", "Stem", c=.014)
    for name, x in GATES.items():
        k.prefix = f"Gate{name}_"
        c = vec(x + 2, 25 + (x + 74) * .10, 0)
        k.stone(hexagon(c, 7.2, -7.3, -5.8, .95), "stone_obsidian", "Pad", c=.014, inlay={"top": mark, "side": lambda f: beads(f, .1, .3, .028, 1.)}, relief={"top": steps(1, .12, .03)})
        k.gem(hexagon(c, 5., -8.5, -7.2), "oz_glow", "PadLight", density=.4)
        for i in range(5):
            point(k, c + polar(200 + i * 28, 9.5, -14), vec(k.rng.uniform(-.2, .2), k.rng.uniform(-.2, .2), 1), k.rng.uniform(9, 15), k.rng.uniform(1., 1.7), ("crystal_orchid", "crystal_violet")[i % 2], "Spire", density=.6)
    k.prefix = "Heart_"
    for i in range(13):
        y = k.rng.uniform(1.5, 15)
        foot = vec(-60, y * 1.25, k.rng.uniform(-15, 13))
        tip = vec(-30 + k.rng.uniform(-14, 14), y * .55, k.rng.uniform(-7, 8))
        z = float(sum((tip - foot) ** 2) ** .5)
        point(k, foot, tip - foot, z, k.rng.uniform(1.5, 2.9), ("oz_glow", "crystal_orchid", "crystal_violet")[i % 3], "Spire", density=.6, far=True)
    for x in range(-28, 48, 8):  # Hanging points beside the landing lane.
        y = 8.5 + k.rng.uniform(0, 5)
        point(k, (x, y, -21), (k.rng.uniform(-.25, .25), k.rng.uniform(-.1, .3), 1), k.rng.uniform(10, 17), k.rng.uniform(1.2, 2.2), k.rng.choice(("crystal_orchid", "crystal_violet")), "Spire", density=.6, far=True)


def fittings(k):
    k.prefix = "Bow_"
    k.stone(Stone.hull([(66, 0, -15), (40, 0, -18), (42, 4.5, -17), (42, -4.5, -17), (46, 0, -12.8), (46, 0, -21)]), "stone_obsidian", "Prow", c=.014, inlay=lambda f: f.nested(.08, 1, w=.016) + beads(f, .18, .3, .026))
    k.lens((52.5, 0, -12.9), 1.9, .6, aim=(.12, 0, 1), up=(1, 0, 0), sides=4, stretch=2.)
    k.prefix = "Shard_"
    for i in range(6):  # Splinters that broke off the bow and still hold formation.
        a = -52 + i * 21
        o = vec((64, 71.4)[i % 2], 40 * cos(a * pi / 180), 27 * sin(a * pi / 180))
        k.stone(Stone.hull([o + vec(*(k.rng.uniform(-1, 1) * s for s in (4.5, 2.6, 2.6))) for _ in range(8)]), ("stone_basalt", "stone_obsidian")[i % 2], "Splinter", c=.014)
    k.prefix = "Drive_"
    k.drive((-76.5, 0, 1.), 4.7, 9.5, name="Core", spindle=1.1)
    k.drive((-75.4, 11.6, 1.), 3.6, 11.6, name="Wing", spindle=1.2)
    for a in (8, 30, 150, 172):
        o = vec(-66, 0, 1) + vec(0, 1, 0) * 6.9 * sin(a * pi / 180) + vec(0, 0, 1) * 6.9 * cos(a * pi / 180)
        point(k, o, (-1, .12 * sin(a * pi / 180), .12 * cos(a * pi / 180)), 7.5, .85, "crystal_orchid", "Spur")


def build():
    k = OzuunKit(seed=15201, g=6.2, stone="stone_basalt", crystal="crystal_violet")
    for section in (shell, cavern, fittings):
        section(k)
    return k.finish()


LIVERY = {}
SOCKETS = (("Engine_Core", (-76.9, 0, 1.), 180), ("Engine_Wing_L", (-75.8, 11.6, 1.), 180), ("Engine_Wing_R", (-75.8, -11.6, 1.), 180)) + tuple((f"Bay_{n}_{side}", (x + 2, s * 52., -2.), 90 * s) for n, x in GATES.items() for side, s in (("L", 1), ("R", -1)))
# Keel, heart and drives; then the two shells around the cavern, with the gates and the bow left open.
COLLISION = [((-74, -14, -18), (-50, 14, 18), 6.)] + [(tuple(min(a, b) for a, b in zip(p, q)), tuple(max(a, b) for a, b in zip(p, q)), c) for s in (1, -1) for p, q, c in (
    ((-56, s * 6, 20), (10, s * 38, 31), 5.), ((-56, s * 6, -30), (42, s * 36, -20), 5.), ((-62, s * 14, -19), (-37, s * 40, 19), 6.), ((-13, s * 38, -18), (9, s * 50, 18), 5.), ((34, s * 36, -14), (54, s * 50, 16), 5.))]
SHOTS = {"concept": ((125., -64., 88.), (2., 0, -3.), 36), "bow": ((150., -20., 30.), (16., 0, 0), 42), "tail": ((-132., -66., 60.), (-18., 0, 0), 42), "deck": ((70., -34., 62.), (6., -4., -4.), 42), "gate": ((20., 120., 34.), (-2., 20., 0), 42), "plan": ((0, 0, 265.), (0, .01, 0), 50)}
