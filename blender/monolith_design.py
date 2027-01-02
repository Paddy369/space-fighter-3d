"""Ozuun Monolith: a split obelisk on a terraced star, inside one broken ring of great slabs.

Port half in metres, +X forward, +Z up. The ring stays open on the four diagonals, where ships launch.
"""

from ozuun_kit import OzuunKit, Stone, steps, vec
from ozuun_large import arrows, beads, border, polar, spikes

DARK, SMOKE, VIOLET, PALE = "stone_obsidian", "stone_smoke", "stone_royal", "stone_lilac"
# Star terraces: reach of the cardinal points, of the diagonal points, notch radius, bottom, top, finish.
TERRACES = ((56., 45., 31., -5., -1.2, DARK), (47., 37., 26.5, -.6, 2.8, SMOKE), (38., 30., 22.5, 3.4, 6.6, DARK), (30., 24., 18.8, 7.2, 10.2, VIOLET))
# Tower tiers: half width, bottom, top, size of the top, finish.
TIERS = ((18.5, 11.2, 20., .93, DARK), (15.6, 20.9, 46., .86, SMOKE), (12.3, 46.9, 66., .87, DARK), (9.6, 66.9, 77., .88, VIOLET))
KEEL = ((40., 32., 24., -6.2, -10., SMOKE), (30., 24., 18., -10.8, -15.5, DARK))


def prism(loop, z0, z1, top=1., low=1.):
    """Upright solid over a convex outline, each end scaled about the middle."""
    c = sum(loop) / len(loop)
    at = lambda s, z: [(*(c + (p - c) * s)[:2], z) for p in loop]
    return Stone.hull(at(low, z0) + at(top, z1))


def deck(f):
    """Terrace floors: a lit edge and arrows away from the tower."""
    out = f.nested(.10, 1, w=.014)
    if f.area > 40:
        x, y = (sum(p[i] for p in f.poly) / len(f.poly) for i in (0, 1))
        c = f.frame.at(x, y)
        out += beads(f, .19, .16, .018, .9) + arrows(f, tuple(vec(c[0], c[1], 0)), .26, .016, .5, 6, least=.2, most=.9)
    return out


def wall(f):
    """Steep faces: windows of light in rows, like a city seen from far away."""
    if f.area < 12:
        return f.nested(.08, 1, w=.012)
    out = f.nested(.10, 1, w=.014)
    for i, d in enumerate((.19, .29, .39)):
        out += beads(f, d, .12 + .04 * i, .014, (1., .6, .35)[i])
    return out


def under(f):
    """Undersides stay calm: one frame and one row of lights."""
    return f.nested(.10, 1, w=.014) + (beads(f, .20, .24, .016, 1.) if f.area > 40 else [])


def star(k, name, reach, diagonal, notch, z0, z1, mat, flip=False):
    """One terrace: eight kites round the tower with lit seams between them."""
    for a in range(0, 181, 45):
        tip = diagonal if a % 90 else reach
        k.prefix = f"{name}{a}_"
        loop = [polar(a, 9.), polar(a - 22.5, notch), polar(a, tip), polar(a + 22.5, notch)]
        c = sum(loop) / 4
        loop = [c + (p - c) * (1 - .9 / tip * 2) for p in loop]
        kite = prism(loop, z0, z1, *((1., .95) if flip else (.95, 1.)))
        kw = {"top": steps(2, .10, .035, .07), "side": steps(1, .05, .02)}
        k.stone(kite, mat if a % 90 == 0 else DARK if mat != DARK else SMOKE, "Terrace", c=.011, inlay={"top": deck, "side": wall, "bow": wall, "stern": wall, "belly": under}, relief=kw)


def base(k):
    for i, row in enumerate(TERRACES):
        star(k, f"Star{i}_", *row)
    for i, row in enumerate(KEEL):
        star(k, f"Keel{i}_", *row[:3], row[4], row[3], row[5], True)
    k.prefix = "Glow_"
    for r, z0, z1 in ((27., -6.3, -4.7), (24., -1.4, -.4), (20.5, 2.6, 3.6), (17.5, 6.4, 7.4), (16., 10., 11.4), (21., -11., -9.8)):
        k.gem(hexadecagon(r, z0, z1), "oz_glow", "Seam", density=.35)
    for a in (22.5, 67.5, 112.5, 157.5):  # Crystal groves in the notches of the star.
        spikes(k, polar(a, 32.5, -6.), 7, 4.2, 11., 1.25, .35, ("crystal_violet", "crystal_orchid")[a > 90])


def hexadecagon(r, z0, z1):
    return Stone.hull([polar(a, r, z) for a in range(0, 360, 45) for z in (z0, z1)])


def tower(k):
    """Four tiers, each split down the middle by a deep slit of light."""
    for i, (r, z0, z1, s, mat) in enumerate(TIERS):
        k.prefix = f"Tower{i}_"
        whole = prism([vec(r, r, 0), vec(-r, r, 0), vec(-r, -r, 0), vec(r, -r, 0)], z0, z1, s)
        tall = z1 - z0
        pieces = [whole]
        if i in (1, 2):
            pieces = list(k.split(whole, (0, 0, 0), ((1, 0, 0) if i == 1 else (0, 1, 0)), .20, .6, .04))
            if i == 2:
                pieces = [pieces[1]]
        for piece in pieces:
            k.stone(piece, mat, "Tier", c=.012, grit=.14, rough=.05, reach=.8, inlay={"side": tablet, "bow": tablet, "stern": tablet, "top": lambda f: border(f, .07, 1, step=.13)},
                    relief={"side": steps(2, .10, .05, .08), "bow": steps(2, .10, .05, .08), "stern": steps(2, .10, .05, .08), "top": steps(2, .12, .05, .1)})
        k.gem(prism([vec(x, y, 0) * r * .86 * s for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))], z1 - .6, z1 + 1.2), "oz_glow", "Collar", density=.4)
        if i < 3:  # Corner obelisks that stand free of the next tier.
            for x in (1, -1):
                q = r * .86 * s + (1.2 if i else 0)
                k.stone(Stone.column((x * q, q, z1 + .6), (x * q, q, z1 + tall * (.34 if i else .9)), 1.35 - .2 * i, 4, tip=2.6, tail=.8, phase=.5, up=(1, 0, 0)), PALE, "Needle", c=.01, inlay=lambda f: f.nested(.03, 1, w=.01))
    k.prefix = "Cap_"
    r, z = 6.2, 78.2
    k.gem(Stone.hull([(r * x, r * y, z) for x in (1, -1) for y in (1, -1)] + [(0, 0, z + 15.5)]), "crystal_orchid", "Flame")
    k.gem(Stone.hull([(r * .5 * x, r * .5 * y, z + .5) for x in (1.9, -1.9) for y in (1.9, -1.9)] + [(0, 0, z + 1.6)]), "oz_glow", "Ember")
    for x in (1, -1):  # Four pale claws hold the capstone.
        k.stone(Stone.hull([(x * (r + d), r + d, z - .4) for d in (-.4, 1.)] + [(x * r, r - 2.6, z - .4), (x * (r - 2.6), r, z - .4), (x * (r + .6), r - 2.6, z - .4), (x * (r - 2.6), r + .6, z - .4), (x * 1.9, 1.9, z + 11.)]), PALE, "Claw", c=.01)
    k.prefix = "Root_"
    for i, (r, z0, z1, s) in enumerate(((13.5, -16.4, -30., .86), (10.2, -31., -43., .8), (7., -44., -60., .04))):
        k.stone(prism([vec(x, y, 0) * r for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))], z1, z0, 1., s), (SMOKE, DARK, VIOLET)[i], "Root", c=.012, inlay=tablet, relief={"side": steps(2, .10, .05, .08)})
        k.gem(prism([vec(x, y, 0) * r * .8 for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))], z0 - .3, z0 + 1.2), "oz_glow", "Collar", density=.4)


def tablet(f):
    """Tall tower faces: rows of windows, key band and a chain of arrows upward."""
    if f.area < 30:
        return f.nested(.06, 1, w=.012)
    out = f.nested(.07, 1, w=.014) + beads(f, .155, .10, .013, 1.) + beads(f, .30, .13, .013, .45)
    return out + (arrows(f, (0, 0, 1), .30, .018, .46, 8, least=.15, most=.8) if f.area > 120 else f.meander(None, .22, .13, .011))


def ring(k):
    """Broken ring: three great slabs to each quarter, gates left open on the diagonals."""
    for a in (0, 90, 180):
        for d in (-20.5, 0, 20.5):
            angle = a + d
            if not -.1 < angle < 180.1:
                continue
            k.prefix = f"Ring{int(a)}{'ABC'[int(d / 20) + 1]}_"
            slab(k, angle, d == 0, 2.4 if d == 0 else 0., DARK if d == 0 else SMOKE if d < 0 else VIOLET)


def slab(k, a, main, lift, mat):
    """Thick segment in three layers, with a docking cut in its outer edge that is lit from within."""
    lo, hi = (59., 99.7) if main else (60., 95.)
    way, left = polar(a, 1.), polar(a + 90, 1.)
    at = lambda r, t: way * r + left * t
    wide = lambda r: r * .1763 - .9  # tan 10 degrees, less half the gap between slabs
    flat = lambda r: min(wide(r), 16.4)
    outline = [at(lo, wide(lo)), at(hi - 5, flat(hi - 5)), at(hi, flat(hi) - 5.), at(hi, 5. - flat(hi)), at(hi - 5, -flat(hi - 5)), at(lo, -wide(lo))]
    dock, notch = 4.4, hi - 13.
    for i, (z0, z1, s, coat) in enumerate(((-6.4, -3.1, .93, DARK), (-2.6, 1.6, 1., mat), (2.1, 5., .9, DARK if mat != DARK else SMOKE))):
        whole = prism([vec(*(at(lo, 0) * (1 - s) * .5 + at(hi, 0) * (1 - s) * .5 + p * s)) for p in outline], z0 + lift, z1 + lift, .97 if i == 2 else 1., .95 if i == 0 else 1.)
        rear = whole.cut(way * notch, way)
        pieces = [rear] + [whole.cut(way * (notch + .5), -way).cut(left * dock * m, -left * m) for m in (1, -1)]
        for piece in pieces:
            pts = piece.points
            if a in (0, 180) and max(p[1] for p in pts) < .01:
                continue  # The kit mirrors the other side.
            k.stone(piece, coat, "Slab", c=.011, grit=.15, rough=.055, reach=.7, inlay={"top": deck, "side": wall, "bow": wall, "stern": wall, "belly": under}, relief={"top": steps(3 if i == 2 else 1, .11, .04, .08), "side": steps(1, .05, .02)})
    for z in (-2.85, 1.85):  # Light between the layers.
        k.gem(prism([at((lo + hi) / 2, 0) * .1 + p * .9 for p in outline[:2] + outline[4:]], z - .5 + lift, z + .5 + lift), "oz_glow", "Seam", density=.35)
    k.gem(Stone.hull([at(r, t) + vec(0, 0, z + lift) for r in (notch - .3, notch + .6) for t in (-3.4, 3.4) for z in (-4.6, -2.2)]), "oz_glow", "Dock", density=.5)
    gun = lambda f: f.nested(.04, 1, w=.012)
    if main:  # A battery of three shards over each of the four great slabs.
        for t in ((0, 7.) if a in (0, 180) else (-7., 0, 7.)):
            k.shard(at(97. if t else 99., t) + vec(0, 0, 8.6 + lift + (0 if t else 1.3)), 24 if t else 29, 1.5, 1.8, PALE if t else DARK, axis=tuple(way), inlay=gun)
        k.stone(Stone.column(at(78, 0) + vec(0, 0, 4.9 + lift), at(78, 0) + vec(0, 0, 7.3 + lift), 6.2, 4, taper=.75, up=tuple(way)), DARK, "Mount", c=.011, inlay={"top": lambda f: border(f, .06, 1, step=.13), "side": wall})
    else:
        spikes(k, at(75, 0) + vec(0, 0, 4.4 + lift), 9, 5.5, 15., 1.7, .22, "crystal_orchid")
    spikes(k, at((lo + hi) / 2, 0) + vec(0, 0, -5.8 + lift), 5, 6., 15., 1.9, .2, "crystal_violet", way=(0, 0, -1))


def fittings(k):
    k.prefix = "Bow_"
    k.lens((52.3 - 6, 0, -.2), 1.6, .6, aim=(0, 0, 1), up=(1, 0, 0), sides=4, stretch=2.2)
    k.prefix = "Drive_"
    k.drive((-99.9, 0, .5), 3.9, 11., name="Main", spindle=1.2)
    k.prefix = "Bridge_"
    for a in (0, 90, 180):  # Stepping stones from the star to the ring.
        for i in range(3):
            o = polar(a, 56.2 + i * 1.5, 0)
            k.stone(Stone.column(o + vec(0, 0, -2.2), o + vec(0, 0, -1.), .9, 4, up=tuple(polar(a, 1.))), PALE, "Step", c=.01)


def build():
    k = OzuunKit(seed=20001, g=8., stone=DARK, crystal="crystal_violet")
    for section in (base, tower, ring, fittings):
        section(k)
    return k.finish()


LIVERY = {}
SOCKETS = (("Weapon_Center", (0, 0, 95.), 0), ("Engine_Main", (-100.3, 0, .5), 180)) + tuple((f"Weapon_{n}_{side}", p, yaw) for n, x, y, yaw in (("Bow", 97.4, 7., 0), ("Flank", 0, 99.4, 90), ("Aft", -97.4, 7., 180)) for side, p, yaw in (("L", (x, y, 11. if n != "Flank" else 12.3), yaw), ("R", (x, -y, 11. if n != "Flank" else 12.3), -yaw if n == "Flank" else yaw)))
COLLISION = [((-42, -14, -10), (42, 14, 8), 5.), ((-14, -42, -10), (14, 42, 8), 5.), ((-26, -26, -12), (26, 26, 9), 6.), ((-18, -18, 8), (18, 18, 21), 4.), ((-15, -15, 20), (15, 15, 46), 3.), ((-11.5, -11.5, 45), (11.5, 11.5, 78), 3.), ((-11, -11, -42), (11, 11, -11), 4.)]
COLLISION += [((62, -11, -4), (99, 11, 8), 3.), ((-99, -11, -4), (-62, 11, 8), 3.), ((-11, 62, -4), (11, 99, 8), 3.), ((-11, -99, -4), (11, -62, 8), 3.)]
SHOTS = {"concept": ((205., -142., 142.), (0, 0, 14.), 40), "bow": ((190., -50., 60.), (16., 0, 10.), 42), "tail": ((-180., -80., 76.), (-10., 0, 8.), 42), "deck": ((92., -76., 74.), (30., -26., 6.), 42), "under": ((120., -120., -90.), (0, 0, -4), 45), "plan": ((0, 0, 350.), (0, .01, 0), 42)}
