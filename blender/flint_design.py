"""Ozuun Flint: a thin flint arrowhead split lengthwise, with both halves cut again by slanted gaps.

Port half in metres, +X forward, +Z up. The drive cluster hangs in the tail notch on the axis.
"""

from ozuun_kit import OzuunKit, Stone, steps, vec

GAP = .13
HALF = Stone.hull([(5, .02, .02), (4.9, 0, .09), (4.9, 0, -.07), (-2.4, 1.75, .0), (-5., 2.15, 0), (-5., 1.84, 0), (-2.9, 0, 0), (.9, 0, .80), (-2.7, 0, .92), (.9, 0, -.45), (-2.7, 0, -.6), (-3.2, 1.05, .52), (-3.2, 1.05, -.38)]).moved((0, GAP, 0))
SLANT = vec(.866, .5, 0)


def deck(f):
    """Silver inlay: a double border on every facet, arrow lines on the long ones."""
    out = f.nested(.085, 2, .045, .016)
    if f.area > 1.1:
        out += f.chevrons((1, 0, 0), .36, 9, 30, .28, .020, .19) + f.chevrons((1, 0, 0), .36, 9, 30, .292, .008, .19)
    elif f.area > .5:
        out += f.chevrons((-1, 0, 0), .22, 3, 30, .35, .014, .17)
    return out


def build():
    k = OzuunKit(seed=1001, g=1., stone="stone_smoke", crystal="crystal_violet")
    fore, rest = HALF.split((-.9, .8, 0), SLANT, .17)[::-1]
    mid, barb = rest.split((-2.9, 1.3, 0), SLANT, .12)[::-1]
    for p, n, g in (((-.9, .8, 0), SLANT, .17), ((-2.9, 1.3, 0), SLANT, .12)):
        k.light(HALF, p, n, .10, .05)
    for name, piece in (("Blade", fore), ("Waist", mid), ("Barb", barb)):
        k.stone(piece, name=name, relief={"top": steps(1, .06, .010), "belly": steps(1, .06, .010)}, inlay=deck, grit=.13, rough=.055, reach=.3, sprout=(26, .085))
    k.gem(Stone.hull([(4.1, 0, .03), (4.1, 0, -.03), (-2.5, .045, .62), (-2.5, .045, -.38), (.9, .045, .55), (.9, .045, -.26), (-2.5, -.045, .62), (-2.5, -.045, -.38), (.9, -.045, .55), (.9, -.045, -.26)]), "oz_glow", "Heart", density=.12)
    k.lens((2.75, 0, .42), .17, .5, aim=(.195, 0, 1), up=(1, 0, 0), sides=4, stretch=2.4)
    k.drive((-3.62, 0, .12), .33, .55, spindle=2.2)
    k.shard((1.95, 2.02, 0), 2.3, .13, inlay=lambda f: f.nested(.03, 1, w=.010))
    k.shard((.55, 2.45, 0), 1.5, .10, inlay=lambda f: f.nested(.03, 1, w=.010))
    hull = k.finish()
    for part in hull.parts if hasattr(hull, "parts") else hull:
        part.style["nest"] = True  # Nearly every facet is a triangle, so charts share atlas boxes in pairs.
    return hull


LIVERY = {}
SOCKETS = (("Engine_Core", (-3.64, 0, .12), 180), ("Weapon_Shard_L", (2.0, 2.02, 0), 0), ("Weapon_Shard_R", (2.0, -2.02, 0), 0))
COLLISION = [((-2.9, -1.9, -.5), (.4, 1.9, .85), .4), ((.4, -1.1, -.4), (4.9, 1.1, .7), .3), ((-5., .9, -.3), (-2.9, 2.3, .4), .1), ((-5., -2.3, -.3), (-2.9, -.9, .4), .1)]
SHOTS = {"concept": ((4.5, -11., 10.5), (-.2, .1, 0), 46), "bow": ((9., -5., 4.2), (1.4, 0, 0), 44), "tail": ((-9.5, -5., 4.2), (-2.4, 0, 0), 44), "deck": ((1.2, -3.8, 4.4), (-.6, .3, .2), 42)}
