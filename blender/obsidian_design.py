"""Ozuun Obsidian: a long knapped blade of black volcanic glass, a spear point followed by toothed flakes.

Port half in metres, +X forward, +Z up. Four flakes per side sit on a lit core; their outer corners make the serrated edge.
"""

from random import Random

from ozuun_kit import CUT, OzuunKit, Stone, steps
from ozuun_large import arrows, beads, fall, grow, knap, teeth

GAP = .16
SPEAR = Stone.hull([(31.2, 0, -.5), (17, 0, 3.3), (4.5, 0, 4.6), (9, 0, 4.7), (14, 0, -3.), (4, 0, -4.)] + [(x, s * y, z) for s in (1, -1) for x, y, z in ((11, 5.6, .2), (6.5, 4., .9), (22.1, 2.9, .1), (10, 4.2, -1.4))])
for way, depth in (((.30, .55, .8), .35), ((.1, .35, .9), .25), ((.5, .8, .35), .2), ((.25, .6, -.8), .3)):
    for side in (1, -1):
        SPEAR = fall(SPEAR, (way[0], way[1] * side, way[2]), depth)
CREST = lambda x: 4.6 * (1 - ((x + 10) / 42) ** 2)
CHIPS = (10, 11, 8, 17)  # Seeds of the flake scars, picked for broad facets.
TEETH = ((5.5, 10.2), (-4.5, 11.6), (-14., 9.6), (-19.9, 6.8))
LANCES = ((7.6, -.8, 14., 21.), (9.9, -1., 10.5, 13.5))


def deck(f):
    """Silver lines: a border with lights on the broad facets, arrows along the long ones, nothing on some small scars."""
    if f.area < 3:
        return f.nested(.09, 1, w=.010) if f.area > 1.4 and f.n[0] > 0 else ()
    out = f.nested(.13, 1, w=.014)
    if f.area > 9:
        out += f.nested(.19, 1, w=.006) + arrows(f, pitch=.20, w=.014, d=.34, n=5 if f.area < 20 else 9, least=.12, most=.42, angle=38)
        out += beads(f, .255, .20, .020, 1.) if f.area > 13 else []
    return out


def belly(f):
    return f.nested(.12, 1, w=.012) if f.area > 3 else ()


def blade(k):
    k.prefix = "Spear_"
    k.light(SPEAR, (0, 0, 0), (0, 1, 0), .30, .10)
    k.stone(SPEAR.cut((0, GAP, 0), (0, -1, 0)), name="Point", c=.013, relief={"top": steps(2, .07, .016, .05), "side": steps(2, .07, .016, .05)}, inlay={"top": deck, "side": deck, "bow": deck, "": belly}, rough=.05, grit=.20, reach=.5)
    k.gem(Stone.hull([(x, y, z) for x in (-23., 7.) for y, z in ((0, 2.), (3.6, 0), (0, -2.), (-3.6, 0))]), "oz_glow", "Heart", density=.4)
    for i, (x, w) in enumerate(TEETH):
        k.prefix, h, l = f"Flake{i}_", CREST(x - 4), 9.6 if i < 3 else 7.4
        up = Stone.hull([(x, .3, h), (x - l * .92, .3, h * .97), (x - .6, 2.6, h * .72), (x - l * .5, w * .52, h * .62), (x - l * .02, w * .60, .5), (x - l * 1.32, w, .35), (x - l * 1.03, w * .5, .3), (x - l * .94, .4, .4), (x - .2, .5, .4)])
        for way, depth in (((.1, .55, .8), .55), ((-.45, .3, .8), .5), ((.35, .5, .6), .25)):
            up = fall(up, way, depth)
        chips = Random(CHIPS[i])
        # Small scars along the cutting edge, from the shoulder to the trailing point.
        up = knap(up, (x - l * .05, w * .62, .7), (x - l * 1.25, w, .5), 6, (.25, .75, .55), .20, chips)
        up = knap(up, (x - l * .1, 2.6, h * .8), (x - l * .8, 1., h), 4, (.1, .3, .9), .16, chips)
        up = up.tagged(CUT, lambda n: abs(n[0]) > .72)
        k.stone(up, ("stone_obsidian", "stone_smoke", "stone_obsidian", "stone_smoke")[i], "Upper", c=.013, relief={"top": steps(3, .06, .016, .05), "side": steps(1, .06, .012)}, inlay={"top": deck, "side": deck, "": belly}, grit=.13, rough=.07, reach=.25)
        grow(k, up, 9, 1.25, .5, density=.4, pick=lambda m: m[0] < 0, lit=.12)  # Raw points on the struck stern faces.
        teeth(k, (x - l * .10, w * .64, -.05), (x - l * .92, w * .93, -.05), 7 if i < 3 else 5, 2.5, .24, taper=.35)
        low = Stone.hull([(x - 1, .3, -h * .95), (x - l * .8, .3, -h * .9), (x - l * .4, w * .55, -h * .5), (x - l * .15, w * .5, -.4), (x - l * 1.05, w * .86, -.35), (x - l * .9, .4, -.3), (x - 1, .5, -.3)])
        low = knap(low, (x - l * .15, w * .5, -.6), (x - l * 1.05, w * .86, -.5), 5, (.2, .6, -.7), .18, chips)
        k.stone(low, "stone_obsidian", "Lower", c=.013, relief={"belly": steps(1, .07, .014)}, inlay={"belly": deck, "": belly})
        # Raw edge where the flake was struck off.
        k.debris((x - .3, 1.2, h * .5), (x + .1, w * .52, .9), 7, .11, .10)


def fittings(k):
    k.prefix = "Crest_"
    for x, l, h in ((3, 7.5, 1.6), (-6, 9, 2.1), (-15.5, 7.5, 1.5)):
        z = CREST(x) + .25
        k.stone(Stone.hull([(x + l * .5, 0, z - .2), (x - l * .1, .75, z + .1), (x - l * .1, -.75, z + .1), (x - l * .5, 0, z + h), (x - l * .38, 0, z - .1)]), "stone_lilac", "Splinter", c=.02, inlay=lambda f: f.nested(.05, 1, w=.012) if f.area > 1 else ())
    k.prefix = "Lance_"
    for y, z, l, x in LANCES:
        k.shard((x, y, z), l, .62, .72, "stone_lilac", inlay=lambda f: f.nested(.05, 1, w=.014) + f.chevrons((1, 0, 0), .3, 3, 30, .5, .012, .06))
        for d in (.42, .52):  # Metal settings round the waist.
            ring = Stone.column((x - l * (d + .012), y, z), (x - l * (d - .012), y, z), .74, 4, squash=1.16)
            k.gem(ring, "inlay_silver", "Setting", far=False)
    k.prefix = "Bow_"
    k.lens((24.6, 0, 1.62), .62, .5, aim=(.30, 0, 1), up=(1, 0, 0), sides=4, stretch=2.6)
    k.prefix = "Drive_"
    for name, x, y, z, r in (("Inner", -30.15, 1.5, .25, 1.15), ("Wing", -30.15, 4.1, .1, .8)):
        k.drive((x, y, z), r, name=name, spindle=2.4)


def build():
    k = OzuunKit(seed=6001, g=3.2, stone="stone_obsidian", crystal="crystal_violet")
    for section in (blade, fittings):
        section(k)
    return k.finish()


LIVERY = {}
SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, x, y, z, yaw in (("Engine_Inner", -30.25, 1.5, .25, 180), ("Engine_Wing", -30.25, 4.1, .1, 180), ("Weapon_Pod", 21.2, 7.6, -.8, 0)) for side, s in (("L", 1), ("R", -1)))
COLLISION = [((4, -5.2, -3.2), (21, 5.2, 4.), 2.), ((20, -2.4, -1.4), (30, 2.4, 1.6), 1.), ((-16, -6.5, -3.8), (5, 6.5, 4.5), 2.), ((-28, -5.5, -2.8), (-15, 5.5, 3.8), 1.5), ((-16, 5, -1.5), (5, 11, 2.), .7), ((-16, -11, -1.5), (5, -5, 2.), .7), ((-30.25, 4, -1.), (-15, 9, 1.4), .5), ((-30.25, -9, -1.), (-15, -4, 1.4), .5)]
SHOTS = {"concept": ((31., -41., 35.5), (0, 0, -1.), 44), "bow": ((42., -18., 15.), (9., 0, 0), 42), "tail": ((-44., -22., 20.), (-11., 0, 0), 42), "deck": ((12., -20., 20.), (-5., 0, 1.), 42), "plan": ((0, 0, 105.), (0, .01, 0), 50)}
