"""Ozuun Jasper: a broad trapezoid sawn into five agate slabs, with torpedo prisms lying in the cuts.

Port half in metres, +X forward, +Z up. All slabs come from one frustum, so their facets line up across the cuts.
"""

from math import pi

from hardsurface import Frame
from ozuun_kit import CUT, OzuunKit, Stone, steps, vec

WHOLE = Stone.hull([(x, s * y, z) for s in (1, -1) for x, y, z in ((11, 2.0, -.2), (-9.3, 9.6, -.3), (-10.6, 7.6, -.3), (6.6, 1.6, 2.3), (-8.4, 4.6, 2.5), (5.5, 1.5, -2.), (-8.4, 4.4, -2.1))])
SLABS = ((0., 1.72, 0.), (3.12, 5.30, .15), (6.72, 9.6, -.40))  # inner y, outer y, forward shift
SAW = vec(.866, 0, .5)
TORPEDOES = ((2.42, 9.0), (2.42, 1.9), (6.01, 4.7), (6.01, -2.3))


def lines(f):
    out = f.nested(.15, 2, .085, .028)
    if f.area > 5:
        out += f.chevrons((1, 0, 0), .8, 4, 45, .10, .038, .36) + f.chevrons((1, 0, 0), .8, 4, 45, .122, .014, .36)
        u = f.span()[0] + 1.1
        v = sum(p[1] for p in f.poly) / len(f.poly)
        out += f.lights([(u + i * .42, v) for i in range(3)], .05)
    return out


def build():
    k = OzuunKit(seed=2203, g=1.35, stone="stone_agate", crystal="crystal_violet")
    for i, (a, b, shift) in enumerate(SLABS):
        slab = WHOLE.cut((0, b, 0), (0, 1, 0), CUT) if b < 9 else WHOLE
        slab = (slab.cut((0, a, 0), (0, -1, 0), CUT) if a else slab.cut((0, -b, 0), (0, -1, 0), CUT)).moved((shift, 0, 0))
        k.light(slab, (-4.6 + shift, 0, 0), SAW, .30, .10)
        for piece in slab.split((-4.6 + shift, 0, 0), SAW, .36):
            k.stone(piece, name=("Keel", "Slab", "Flank")[i], relief={"": steps(2, .12, .03, .16), "stern": steps(1, .1, .03)},
                    inlay=lines, grit=.24, rough=.16, reach=.8, sprout=(13, .19))
    # A lit floor deep between the slabs carries broken crystal, under the torpedoes.
    for a, b, x0, x1 in ((1.80, 3.04, -8.6, 5.6), (5.38, 6.64, -9.2, .4)):
        y, w = (a + b) / 2, (b - a) / 2
        bed = Stone.hull([(x, y + s * w * t, z) for x, t in ((x0, 1.), (x1 - 1.2, 1.), (x1, .5)) for s in (1, -1) for z in (-.95, -.50)])
        k.stone(bed.cut((0, 0, -.52), (0, 0, 1), CUT), "stone_obsidian", "Bed", grit=.20, rough=.15, reach=.34, mats={"cut": "crystal_orchid"}, sprout=(11, .34))
        k.light(WHOLE, (0, y, 0), (0, 1, 0), 1.15, .06, name="Curtain")
    for y, x in TORPEDOES:
        body = Stone.column((x - 6.4, y, .62), (x, y, .62), .50, 6, tip=1.5, tail=.5)
        k.stone(body, "stone_lilac", "Torpedo", relief=steps(1, .05, .015), base=.08, inlay=lambda f: f.nested(.09, 1, w=.022) + (f.chevrons((1, 0, 0), .34, 3, 45, .10, .026, .13) + f.chevrons((-1, 0, 0), .34, 2, 45, .10, .020, .13) if f.area > 1. else []))
        k.gem(Stone.column((x - .42, y, .62), (x + .12, y, .62), .20, 6, tip=.42), "oz_glow", "Warhead")
        for dx in (1.9, 4.6):
            k.gem(Stone.column((x - dx - .09, y, .62), (x - dx + .09, y, .62), .535, 6), "inlay_silver", "Ring")
    k.lens((9.0, 0, .96), .34, .5, aim=(.55, 0, 1), up=(1, 0, 0), sides=4, stretch=1.9)
    for y, z, r in ((2.42, .1, .62), (6.01, .0, .58)):
        k.drive((-10.85, y, z), r, 1.35, spindle=1.1)
        # Silver clamp around the nozzle, like the rings on the torpedoes.
        k.ring(Frame(vec(-10.56, y, z), (0, 1, 0), (-1, 0, 0)), k.outline(r * 1.34, 6, pi / 6), k.outline(r * 1.20, 6, pi / 6), .11, .012, "inlay_silver", "Clamp", base=0., far=True)
    k.debris((3, 7.6, .2), (8, 5.2, .5), 5, .12, .3)
    return k.finish()


LIVERY = {}
SOCKETS = tuple((f"{name}_{side}", (x, s * y, z), yaw) for name, x, y, z, yaw in (("Engine_Main", -10.9, 2.42, .1, 180), ("Engine_Outer", -10.9, 6.01, 0, 180), ("Weapon_Bay_Inner", 9.2, 2.42, .62, 0), ("Weapon_Bay_Outer", 4.9, 6.01, .62, 0)) for side, s in (("L", 1), ("R", -1)))
COLLISION = [((-10.8, -5.4, -1.7), (3.5, 5.4, 2.2), .9), ((3.4, -3.2, -1.5), (10.8, 3.2, 1.9), 1.2), ((-10.8, 5.3, -1.1), (-.5, 9.1, 1.3), 1.), ((-10.8, -9.1, -1.1), (-.5, -5.3, 1.3), 1.)]
SHOTS = {"concept": ((9., -24., 23.), (-.4, .1, 0), 40), "bow": ((20., -10., 8.5), (3., -.5, 0), 42), "tail": ((-21.5, -10., 9.), (-4.6, -.5, 0), 42), "deck": ((6.5, -10.5, 9.), (-.2, -2., .6), 42)}
