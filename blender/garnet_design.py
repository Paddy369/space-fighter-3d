"""Ozuun Garnet: a dark octahedron burst into eight pieces between two long obelisks that fire the beams.

Port half in metres, +X forward, +Z up. The obelisks run at Y 7 and carry a beam tip and a drive each.
"""

from ozuun_kit import OzuunKit, Stone, steps, vec

HEART, RAIL = vec(-3.4, 0, 0), 7.0
OCTA = Stone.octahedron(HEART, (7.4, 5.1, 4.2))
OBELISK = Stone.hull([(x, RAIL + a * r, b * r) for x, r in ((-11.6, 1.15), (9.2, .74)) for a in (-1, 1) for b in (-1, 1)] + [(12.9, RAIL, 0)])
JOINTS = (((-5.2, RAIL, 0), vec(.866, .5, 0), .36), ((4.2, RAIL, 0), vec(.866, -.5, 0), .32))


def heart_lines(f):
    up = (0, 0, 1 if f.frame.o[2] > 0 else -1)
    return f.nested(.16, 2, .09, .030) + f.chevrons(up, .46, 7, 40, .30, .032, .30) + f.chevrons(up, .46, 7, 40, .318, .012, .30)


def rail_lines(f):
    if f.tag == "stern":
        return f.nested(.14, 1, w=.03)
    out = f.nested(.12, 2, .07, .022)
    if f.area > 9:
        return out + f.meander(None, .27, .42, .026)
    return out + f.chevrons((1, 0, 0), .46, 5, 45, .16, .028, .26)


def build():
    k = OzuunKit(seed=2604, g=1.5, stone="stone_obsidian", crystal="crystal_violet")
    gap = .46
    for piece in OCTA.shatter(((HEART, (1, 0, 0), gap), (HEART, (0, 0, 1), gap))):
        k.stone(piece.cut((0, .14, 0), (0, -1, 0)), name="Heart", relief=steps(2, .13, .035, .17), inlay=heart_lines, grit=.21, rough=.15, reach=.7, sprout=(9, .24))
    # The burning core shows through every cut.
    k.gem(Stone.octahedron(HEART, (4.6, 3.1, 2.6)).cut(HEART + (.09, 0, 0), (1, 0, 0)).cut(HEART - (.09, 0, 0), (-1, 0, 0)), "oz_glow", "CoreX")
    k.gem(Stone.octahedron(HEART, (5.0, 3.3, 2.6)).cut((0, 0, .09), (0, 0, 1)).cut((0, 0, -.09), (0, 0, -1)), "oz_glow", "CoreZ")
    k.gem(Stone.octahedron(HEART, (5.0, 3.1, 2.8)).cut((0, .045, 0), (0, 1, 0)).cut((0, -.045, 0), (0, -1, 0)), "oz_glow", "CoreY")
    for p, n, _ in JOINTS:
        k.light(OBELISK, p, n, .16, .08)
    for piece in OBELISK.shatter(JOINTS):
        k.stone(piece, "stone_royal", "Obelisk", relief=steps(1, .08, .02), inlay=rail_lines, grit=.17, rough=.11, reach=.4, sprout=(14, .12))
    k.gem(Stone.column((11.2, RAIL, 0), (13., RAIL, 0), .24, 4, tip=1.0, tail=.5, phase=.7854), "oz_glow", "BeamTip")
    # Black splinters ride above and below each obelisk.
    for s in (1, -1):
        fin = Stone.hull([(1.6, RAIL, s * 1.45), (-7.6, RAIL + .62, s * 1.62), (-8.9, RAIL, s * 2.5), (-7.6, RAIL - .62, s * 1.62), (-3.0, RAIL, s * 2.15)])
        k.stone(fin, name="Fin", inlay=lambda f: f.nested(.08, 1, w=.020), relief=steps(1, .06, .014))
    for z in (.95, -.95):
        k.shard((6.3, 2.9, z * .8), 6.6, .25, .30, mat="stone_lilac", lit=True, name="Lance", inlay=lambda f: f.nested(.05, 1, w=.014))
    k.gem(Stone.octahedron((4.75, 0, 0), (.95, .42, .36)), "oz_lens", "Lens", solo=True)
    k.drive((-12.95, RAIL, 0), .80, 1.35, spindle=0)
    k.drive((-11.9, 0, 0), .55, .95, spindle=1.2)
    k.debris(HEART + (0, 1.2, 4.1), HEART + (0, 4.6, .8), 7, .13, .28)
    k.debris(HEART + (-5.5, 1.8, .2), HEART + (5.5, 1.8, .2), 6, .10, .25)
    return k.finish()


LIVERY = {}
SOCKETS = (("Engine_Main_L", (-13., RAIL, 0), 180), ("Engine_Main_R", (-13., -RAIL, 0), 180), ("Engine_Core", (-11.95, 0, 0), 180), ("Weapon_Arm_L", (13.05, RAIL, 0), 0), ("Weapon_Arm_R", (13.05, -RAIL, 0), 0))
COLLISION = [((-9.3, -3.4, -2.3), (2.5, 3.4, 2.3), 1.6), ((-5.4, -4.7, -1.4), (-1.4, 4.7, 1.4), .9), ((-12.9, 5.8, -1.2), (9.3, 8.2, 1.2), .25), ((-12.9, -8.2, -1.2), (9.3, -5.8, 1.2), .25), ((9.2, 6.5, -.5), (12.8, 7.5, .5), .2), ((9.2, -7.5, -.5), (12.8, -6.5, .5), .2)]
SHOTS = {"concept": ((4.5, -28.5, 25.), (-.4, .2, 0), 40), "bow": ((23.5, -12., 9.), (2., -1., 0), 42), "tail": ((-25., -12., 10.), (-4., -1., 0), 42), "deck": ((4., -12., 9.5), (-3., -2.2, .4), 42)}
