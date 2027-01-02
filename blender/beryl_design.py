"""Ozuun Beryl: a pale hexagonal prism cut twice, flanked by two detached amethyst wedges.

Port half in metres, +X forward, +Z up. Flat facets of the prism face up and down.
"""

from ozuun_kit import OzuunKit, Stone, steps, vec

PRISM = Stone.column((-6.55, 0, 0), (8.5, 0, 0), 1.9, 6, tip=3.6).cut((7.27, 0, 0), (1, 0, 0), "skin")
WEDGE = Stone.hull([(2.9, 3.0, 0), (.9, 5.5, 0), (-7.5, 3.4, 0), (-6.9, 3.0, 0), (.6, 3.05, 1.0), (.6, 3.05, -.8), (-5.0, 3.05, .55), (-5.0, 3.05, -.45)]).cut((-6.7, 0, 0), (-1, 0, 0), "skin")
CUTS = (((1.9, 0, 0), vec(.866, 0, .5), .30), ((-2.9, 0, 0), vec(.866, 0, -.5), .26))
NOTCH = ((-1.6, 3, 0), vec(.866, -.5, 0), .24)


def prism_lines(f):
    if f.tag in ("stern", "bow"):
        return f.nested(.10, 1, w=.018)
    out = f.nested(.12, 2, .06, .018)
    if f.area > 4:
        out += f.chevrons((1, 0, 0), .50, 4, 45, .10, .026, .26) + f.chevrons((1, 0, 0), .50, 4, 45, .118, .010, .26)
        lo = f.span(f.way((1, 0, 0)))[0]
        x = f.frame.o[0] + lo + .50
        y, z = f.frame.o[1:]
        out += f.lozenges((x, y, z), (x + 1.0, y, z), 2, .17, .016, lit=True)
    elif f.area > 1.5:
        out += f.chevrons((1, 0, 0), .34, 4, 45, .30, .020, .26)
    return out


def wedge_lines(f):
    out = f.nested(.11, 2, .055, .018)
    return out + f.chevrons((1, 0, 0), .44, 8, 30, .22, .024, .22) + f.chevrons((1, 0, 0), .44, 8, 30, .236, .010, .22) if f.area > 1.4 else out


def build():
    k = OzuunKit(seed=1502, g=1.1, stone="stone_lilac", crystal="crystal_orchid")
    for p, n, _ in CUTS:
        k.light(PRISM, p, n, .22, .07)
    for piece in PRISM.shatter(CUTS):
        k.stone(piece, name="Prism", relief={"": steps(1, .07, .014), "top": steps(2, .07, .014, .20)}, inlay=prism_lines, grit=.15, rough=.10, reach=.4, sprout=(12, .16))
    k.light(WEDGE, *NOTCH[:2], .14, .06)
    for piece in WEDGE.split(*NOTCH):
        k.stone(piece, "stone_amethyst", "Wedge", relief=steps(1, .06, .012), inlay=wedge_lines, grit=.13, rough=.08, mats={"cut": "crystal_violet"}, sprout=(22, .12))
    # Two dark keel crystals hang below the prism.
    for x, y, r in ((3.4, .62, .24), (1.2, 1.25, .18)):
        k.stone(Stone.column((x - 5.2, y, -2.02), (x, y, -2.02), r, 6, tip=1.1, tail=.5), "stone_obsidian", "Keel", inlay=lambda f: f.nested(.045, 1, w=.012), base=.05)
    for y, x, size in ((4.1, 5.0, 2.9), (4.78, 3.7, 2.2)):
        k.shard((x, y, 0), size, .18, .20, inlay=lambda f: f.nested(.04, 1, w=.012))
    k.lens((7.26, 0, 0), .40, .60)
    k.drive((-7.42, 0, 0), .80, .92, spindle=0)
    k.drive((-7.44, 3.18, .02), .20, .72, spindle=0)
    k.debris((-2.0, 2.45, .2), (2.6, 2.45, -.1), 7, .07, .12)
    return k.finish()


LIVERY = {}
SOCKETS = tuple((f"{name}_{side}", (x, s * y, z), yaw) for name, x, y, z, yaw in (("Engine_Wing", -7.46, 3.18, .02, 180), ("Weapon_Wing", 5.05, 4.1, 0, 0)) for side, s in (("L", 1), ("R", -1))) + (("Engine_Main", (-7.45, 0, 0), 180),)
COLLISION = [((-7.3, -1.9, -1.7), (4.9, 1.9, 1.7), .8), ((4.6, -1.5, -1.3), (7.4, 1.5, 1.3), .7), ((-7.3, 3., -.5), (-2.4, 4.6, .6), .2), ((-7.3, -4.6, -.5), (-2.4, -3., .6), .2), ((-2.6, 3., -.7), (2.4, 5.4, .9), .5), ((-2.6, -5.4, -.7), (2.4, -3., .9), .5)]
SHOTS = {"concept": ((6., -15., 14.5), (-.3, .1, 0), 42), "bow": ((13.5, -6.5, 5.), (2., -.3, 0), 42), "tail": ((-14.5, -6.5, 6.), (-3.2, -.3, 0), 42), "deck": ((3.5, -6.5, 6.5), (-.6, -.5, .6), 42)}
