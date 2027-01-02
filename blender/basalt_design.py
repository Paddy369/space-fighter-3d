"""Ozuun Basalt: a bundle of hexagonal columns in stepped lengths, like an organ, round a spinal beam.

Port half in metres, +X forward, +Z up. Columns stand ridge up in a hexagonal grid and are split across at lit joints.
"""

from math import cos, hypot, radians, sin
import random

from ozuun_kit import OzuunKit, Stone, steps, vec
from ozuun_large import arrows, beads

PITCH, R = 5.3, 2.86
ROWS = {-2: 2, -1: 3, 0: 4, 1: 3, 2: 2}
AFT, BATTERY = -41.2, (21., 26.6, .6)


def shaft(f):
    """Long column faces: one thin border, arrows toward the bow and a few lights."""
    if f.area < 7:
        return f.nested(.09, 1, w=.012) if f.area > 3 else ()
    out = f.nested(.12, 1, w=.014)
    lot = int(abs(f.frame.o[0]) * 31 + abs(f.frame.o[1]) * 7) % 5
    if lot in (0, 2):
        out += f.nested(.17, 1, w=.007) + arrows(f, pitch=.30, w=.014, d=.20, n=9, least=.07, fill=.85)
    elif lot == 1:
        out += arrows(f, pitch=.30, w=.014, d=.16, n=4, least=.07, fill=.8) + (arrows(f, (-1, 0, 0), .30, .014, .16, 4, least=.07, fill=.8) if f.area > 52 else [])
    elif lot == 3:
        out += f.meander(None, .17, .17, .012)
    return out + (beads(f, .20, .42, .022, .9) if lot in (3, 4) else [])


def crowded(y, z):
    """True where a neighbouring column hides a face."""
    row = round(z / PITCH / .866)
    return row in ROWS and abs(y) / PITCH <= ROWS[row] + .1


def column(k, row, j, rng):
    y, z = (j + (.5 if row % 2 else 0)) * PITCH, row * PITCH * .866
    d = hypot(y, z) / PITCH
    lone = y == 0
    x1 = 39.5 - 8.6 * d - rng.uniform(0, 4) - (4 if row < 0 else 0)
    x0 = AFT + 3.6 * abs(d - 1) + rng.uniform(0, 5)
    if row == 0 and j == 2:
        x0 = AFT + 1.5
    ring = lambda x, s: [(x, *p) for p in ((y + R * s * a, z + R * s * b) for a, b in ((0, 1), (-.866, .5), (-.866, -.5), (0, -1), (.866, -.5), (.866, .5)))]
    whole = Stone.hull(ring(x0, .80) + ring(x0 + .7, 1) + ring(x1 - 1.3, 1) + ring(x1, .66))
    mat = rng.choice(("stone_basalt", "stone_smoke", "stone_obsidian", "stone_basalt", "stone_amethyst", "stone_lilac" if row == 2 else "stone_obsidian"))
    span, n = x1 - x0, 3 if d < 1.2 else 2 if d < 3 else 1
    pieces = [whole]
    for i in range(n):
        x = x0 + span * ((i + rng.uniform(.3, .75)) / (n + .25) + .06)
        pieces += k.split(pieces.pop(), (x, y, z), (1, 0, rng.uniform(-.25, .25)), gap=.13 if i % 2 else .18, deep=.13, thick=.04)
    first = len(k.parts)
    for piece in pieces:
        last = len(k.parts)
        k.stone(piece, mat, "Column", c=.012, inlay={"top": shaft, "side": shaft, "belly": lambda f: f.nested(.12, 1, w=.014) if f.area > 8 else ()}, grit=.17, rough=.06, reach=.30,
                relief={"top": steps(1, .055, .012), "side": steps(1, .055, .012), "bow": steps(2, .06, .05, .04), "stern": steps(1, .07, .05)}, mats={"bow": "stone_obsidian"})
    for part in k.parts[first:last]:  # Only the foremost length of a pipe shows its hidden sides.
        n = part.frame.n
        if abs(n[0]) < .1 and crowded(y + n[1] * PITCH, z + n[2] * PITCH):
            part.density *= .3
            part.style["decals"] = ()
    # Cut gem in the mouth of each pipe.
    kw = {"solo": lone}
    k.gem(Stone.hull(ring(x1 - .5, .42) + ring(x1 + .05, .40) + [(x1 + .95, y, z)]), "crystal_orchid", "Mouth", **kw)
    if not (row == 0 and j == 2):
        k.gem(Stone.column((x0 + .5, y, z), (x0 - 1.9, y, z), 1.35, 6, tip=1.5, phase=.3), "oz_drive" if d < 2.2 else "crystal_violet", "Ember", **kw)


def bundle(k):
    rng = random.Random(14)
    for row, last in ROWS.items():
        for j in range(last + 1):
            if (j + (.5 if row % 2 else 0)) <= last and not (row == 0 and j == 0):
                k.prefix = f"Pipe{row + 2}{j}_"
                column(k, row, j, rng)


def beam(k):
    """Three long obelisks round the beam core."""
    k.prefix = "Beam_"
    k.gem(Stone.column((-33, 0, 0), (37.5, 0, 0), 1.0, 6, tip=8.), "oz_glow", "Core", solo=True)
    face = lambda f: f.nested(.07, 1, w=.014) + arrows(f, pitch=.34, w=.014, d=.10, n=14, least=.05, fill=.55) if f.area > 6 else ()
    for a in (90, -30):  # Upper prong on the axis, lower pair mirrored.
        out, side = vec(0, cos(radians(a)), sin(radians(a))), vec(0, -sin(radians(a)), cos(radians(a)))
        row = lambda x, lo, hi, w: [vec(x, 0, 0) + out * r + side * (s * w * r / 2.6) for r, s in ((lo, 1), (lo, -1), (hi, 1), (hi, -1))]
        prong = Stone.hull(row(8., 1.5, 3.3, 1.5) + row(33., 1.5, 3.4, 1.5) + [out * 1.75 + vec(45., 0, 0)])
        k.stone(prong, "stone_lilac", "Prong", c=.014, inlay=face, relief={"": steps(1, .05, .012)}, raw=False)
        for x in (28.5, 30.2):
            k.gem(Stone.hull(row(x, 1.42, 3.5, 1.62) + row(x + .55, 1.42, 3.5, 1.62)), "inlay_silver", "Setting", far=False)
    k.lens((34.6, 0, 3.25), .8, .6, aim=(.16, 0, 1), up=(1, 0, 0), sides=4, stretch=2.6)
    k.prefix = "Drive_"
    k.drive((-44.9, 0, 0), 2.35, 4.2, name="Main", spindle=1.2)
    k.drive((-43.2, 2 * PITCH, 0), 2.2, 3.6, name="Wing", spindle=.0)


def batteries(k):
    """Two racks of floating needles beside the outermost pipes."""
    k.prefix = "Battery_"
    x, y, z = BATTERY
    for i in range(4):
        k.shard((x - i * 6.5, y + 1.3 * i, z - .9 * i), 15 - i * 1.5, .95 - .08 * i, 1.15 - .1 * i, ("stone_lilac", "stone_obsidian")[i % 2], inlay=lambda f: f.nested(.05, 1, w=.012) + arrows(f, pitch=.16, w=.012, d=.06, n=5, least=.05))
    for side in (1, -1):
        for i in range(4):
            k.shard((x - 7 - i * 7.4, 17.8, side * 8.4), 6., .5, None, "stone_obsidian")


def build():
    k = OzuunKit(seed=9001, g=4.2, stone="stone_smoke", crystal="crystal_violet")
    for section in (bundle, beam, batteries):
        section(k)
    return k.finish()


LIVERY = {}
SOCKETS = (("Engine_Main", (-45., 0, 0), 180), ("Engine_Wing_L", (-43.3, 10.6, 0), 180), ("Engine_Wing_R", (-43.3, -10.6, 0), 180), ("Weapon_Spine", (45.4, 0, 0), 0), ("Weapon_Battery_L", (21.3, 26.6, .6), 0), ("Weapon_Battery_R", (21.3, -26.6, .6), 0))
COLLISION = [((-42, -19, -12), (14, 19, 12), 6.), ((12, -12, -10.5), (28, 12, 11.5), 4.), ((26, -6.5, -6.5), (38, 6.5, 8), 3.), ((-38, 18, -3), (6, 24.2, 3), 1.2), ((-38, -24.2, -3), (6, -18, 3), 1.2), ((37, -3, -2), (45, 3, 3), .8)]
SHOTS = {"concept": ((70., -66., 47.), (-1., 0, -1.), 46), "bow": ((76., -26., 22.), (10., 0, 0), 42), "tail": ((-76., -34., 32.), (-14., 0, 0), 42), "deck": ((26., -30., 30.), (0, -3., 3.), 42), "plan": ((0, 0, 160.), (0, .01, 0), 50)}
