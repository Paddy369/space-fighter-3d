"""Ozuun Galena: a stepped cross of metallic cubes around a lit spine, the bow cube turned to a point.

Port half in metres, +X forward, +Z up. Hopper steps sink into the faces, as in natural galena.
"""

from ozuun_kit import OzuunKit, Stone, steps, vec


def cube(x, y, z, a, turn=0):
    s = Stone.box((x - a, y - a, z - a), (x + a, y + a, z + a))
    return s.turned((0, 0, 1), turn, (x, y, z)) if turn else s


SPINE = ((11.75, 2.45, 45, "stone_amethyst"), (5.42, 2.55, 0, "stone_galena"), (-1.55, 3.85, 0, "stone_obsidian"), (-9.3, 3.3, 0, "stone_galena"))  # x, half edge, turn
ARMS = ((-1.55, 7.0, 2.45, "stone_galena"), (-1.55, 11.55, 1.45, "stone_amethyst"), (4.35, 4.55, 1.35, "stone_amethyst"), (-7.75, 5.45, 1.5, "stone_amethyst"))
GAPS = ((8.13, 1.6), (2.58, 2.3), (-5.70, 2.9))  # x, half size


def lines(f):
    w = (f.area ** .5) / 2
    out = f.nested(.13, 2, .08, .030)
    if w > 2:
        out += f.nested((w - .62) / 1.7, 2, .12, .034) + f.chevrons((1, 0, 0) if abs(f.n[2]) > .5 else (0, 0, 1), .30, 2, 45, .5, .02) * 0
        m = f.inner((w * .62) )
        out += f.lights([(p[0] * .5, p[1] * .5) for p in f.poly], .055) if m is None else []
    elif w > 1.1:
        out += f.nested((w - .42) / 1.7, 1, w=.032)
    return out


def hopper(w):
    """Stair of square steps sinking into a face with half edge w."""
    return steps(4 if w > 3 else 3 if w > 2 else 2, .22 if w > 2 else .17, .075, .15)


def build():
    k = OzuunKit(seed=3205, g=1.7, stone="stone_galena", crystal="crystal_violet")
    for x, a, turn, mat in SPINE:
        box = cube(x, 0, 0, a, turn)
        if a > 3.5:  # The black heart cube is split on a slant.
            n = vec(.5, 0, .866)
            k.light(box, (x, 0, 0), n, .28, .10)
            for piece in box.split((x, 0, 0), n, .40):
                k.stone(piece, mat, "Cube", relief=hopper(a), inlay=lines, grit=.24, rough=.15, reach=.5, sprout=(7, .17))
        else:
            k.stone(box, mat, "Cube", relief=hopper(a), inlay=lines)
    for x, y, a, mat in ARMS:
        k.stone(cube(x, y, 0, a), mat, "Arm", relief=hopper(a), inlay=lines)
    for x, h in GAPS:
        k.gem(Stone.box((x - .10, -h, -h), (x + .10, h, h)), "oz_glow", "Gap")
    # Light also fills the gaps between heart cube, arms and corner cubes.
    for lo, hi in (((-3.3, 4.10, -1.8), (.2, 4.30, 1.8)), ((-2.5, 9.66, -1.0), (-.6, 9.86, 1.0)), ((3.5, 2.78, -.9), (5.2, 2.98, .9)), ((-8.7, 3.50, -1.1), (-6.8, 3.72, 1.1))):
        k.gem(Stone.box(lo, hi), "oz_glow", "Gap")
    k.gem(Stone.box((-10, -.5, -.5), (11, .5, .5)), "oz_glow", "Spine", far=False)
    for s in (1, -1):  # Stepped caps above and below the heart.
        lo, hi = sorted((s * 4.25, s * 5.75))
        k.stone(Stone.box((-3.5, -1.95, lo), (.4, 1.95, hi)), name="Cap", relief=hopper(1.9), inlay=lines)
        lo, hi = sorted((s * 6.05, s * 6.75))
        k.stone(Stone.box((-2.5, -.95, lo), (-.6, .95, hi)), "stone_amethyst", "Cap", relief=hopper(.9), inlay=lines)
        for z, h in ((4.05, 1.5), (5.90, .7)):
            k.gem(Stone.box((-1.55 - h, -h, s * z - .07), (-1.55 + h, h, s * z + .07)), "oz_glow", "Gap")
    k.gem(Stone.octahedron((15.5, 0, 0), (.5, .36, .46)), "oz_lens", "Lens", solo=True)
    for z in (0,):
        k.drive((-15.9, 1.68, z), 1.12, 2.9, sides=4, turn=.7854, spindle=0)
    for x, y, z, a in ((1.55, 8.4, 2.1, .42), (-4.9, 7.6, 2.6, .34), (8.3, 2.9, 1.6, .36), (-5.9, 2.2, 4.2, .38)):  # Loose cubes drift beside the steps.
        k.stone(cube(x, y, z, a), "stone_lilac", "Chip", inlay=lambda f: f.nested(.05, 1, w=.016), base=.05)
    return k.finish()


LIVERY = {}
SOCKETS = (("Dock_Bow", (16.1, 0, 0), 0), ("Engine_Main_L", (-15.95, 1.68, 0), 180), ("Engine_Main_R", (-15.95, -1.68, 0), 180))
COLLISION = [((-15.9, -3.3, -3.3), (-5.5, 3.3, 3.3), .4), ((-5.5, -3.9, -5.6), (2.4, 3.9, 5.6), 1.), ((2.3, -2.7, -2.6), (8.2, 2.7, 2.6), .3), ((8.2, -3.6, -2.6), (15.9, 3.6, 2.6), 2.5),
             ((-4., 3.9, -2.5), (.9, 13., 2.5), .4), ((-4., -13., -2.5), (.9, -3.9, 2.5), .4), ((-9.3, 3.3, -1.5), (-4., 7., 1.5), .2), ((-9.3, -7., -1.5), (-4., -3.3, 1.5), .2), ((.9, 2.6, -1.4), (5.7, 5.9, 1.4), .2), ((.9, -5.9, -1.4), (5.7, -2.6, 1.4), .2)]
SHOTS = {"concept": ((13., -33., 31.), (-.2, .2, 0), 40), "bow": ((31., -15., 13.), (4., -.5, 0), 42), "tail": ((-32., -15., 14.), (-5., -.5, 0), 42), "deck": ((9., -17., 14.), (-1., -3.5, 1.), 42)}
