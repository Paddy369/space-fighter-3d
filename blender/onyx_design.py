"""Ozuun Onyx: a great black diamond, split by a cross of light, with four floating corner wedges and a stepped crown.

Port half in metres, +X forward, +Z up. The heart is cut from one octahedron and stacked from quiet, near-black layers.
"""

from ozuun_kit import OzuunKit, Stone, steps, vec
from ozuun_large import arrows, beads, border, grow, point

X, Y, ZT, ZB = 62., 47., 11.5, 15.
WHOLE = Stone.hull([(X, 0, 0), (-X, 0, 0), (0, Y, 0), (0, -Y, 0)] + [(a * X * f, b * Y * f, z) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for f, z in ((.42, ZT), (.34, -ZB))])
LAYERS = (-15.1, -11.6, -8.4, -5., -2.0, -.3, 1.6, 4.6, 7.8, 11.6)
COATS = ("stone_obsidian", "stone_smoke", "stone_obsidian", "stone_smoke", "stone_obsidian", "stone_royal", "stone_obsidian", "stone_smoke", "stone_obsidian")
DARK = "stone_obsidian"


def edge(f):
    """Slanted rims of the layers: lights in a row, keys on the tall ones."""
    if f.area < 8:
        return ()
    out = f.nested(.10, 1, w=.014)
    if f.area > 30:
        out += f.meander(None, .15, .16, .012) if int(f.frame.o[2] * 7) % 2 else beads(f, .17, .26, .024, .85)
    return out


def face(f):
    """Broad wedge faces: nested outline and arrows to the bow."""
    if f.area < 12:
        return f.nested(.10, 1, w=.014)
    return f.nested(.15, 1, w=.018) + f.nested(.24, 1, .05, .009) + beads(f, .36, .24, .024, .85) + (arrows(f, pitch=.30, w=.018, d=.62, n=8, least=.2, most=.9) if f.area > 60 else [])


def plateau(f):
    return beads(f, .12, .24, .03, .9) + arrows(f, (1 if f.frame.o[0] > 0 else -1, 0, 0), .34, .018, 1.1, 4, least=.2, most=.8)


def heart(k):
    core = WHOLE.cut((29, 0, 0), (1, 0, 0)).cut((-33, 0, 0), (-1, 0, 0)).cut((0, 25, 0), (0, 1, 0)).cut((0, -25, 0), (0, -1, 0))
    k.prefix = "Heart_"
    for n in ((1, 0, 0), (0, 1, 0)):
        k.light(core, (0, 0, 0), n, .42, .06)
    port = core.cut((0, .85, 0), (0, -1, 0))
    for name, quarter in (("Fore", port.cut((.85, 0, 0), (-1, 0, 0))), ("Aft", port.cut((-.85, 0, 0), (1, 0, 0)))):
        for i, (a, b) in enumerate(zip(LAYERS, LAYERS[1:])):
            k.prefix, top = f"{name}{i}_", i == len(COATS) - 1
            layer = quarter.cut((0, 0, b - .22), (0, 0, 1), "ledge").cut((0, 0, a), (0, 0, -1), "foot")
            if i % 2 == 0 and not top:
                layer = layer.scaled(.962)
            first = len(k.parts)
            k.stone(layer, COATS[i], "Layer", c=.012, mats={"ledge": DARK, "foot": DARK}, inlay={"top": edge, "side": edge, "belly": edge, "ledge": plateau if top else None}, grit=.17, rough=.085, reach=.34,
                    relief={"side": steps(1, .05, .014), "top": steps(1, .05, .014), "ledge": steps(3, .22, .05, .16) if top else ()})
            for part in k.parts[first:]:  # Floors between the layers hardly show.
                if abs(part.frame.n[2]) > .95 and not (top and part.frame.n[2] > 0):
                    part.density *= .15
            if i in (4, 7):
                grow(k, layer, 4, 1.7, .4)
        k.gem(quarter.grown(-2.6), "oz_glow", "Ember", density=.3)  # Light between the layers, far inside.


def wedges(k):
    """Four corners that float off the heart. The stern one is open for the drives."""
    for name, p, n, move, mat in (("Bow", (31.2, 0, 0), (-1, 0, 0), (0, 0, 0), DARK), ("Stern", (-35.2, 0, 0), (1, 0, 0), (0, 0, 0), "stone_smoke"), ("Flank", (0, 27, 0), (0, -1, 0), (0, 1.6, 0), "stone_smoke")):
        k.prefix = name + "_"
        whole = WHOLE.cut(p, n)
        if name == "Stern":
            whole = whole.cut((-50.5, 0, 0), (-1, 0, 0))
        low, high = k.split(whole.moved(move), (0, 0, .9), (0, 0, 1), .10, .45, .05)
        for part, piece in (("Low", low), ("High", high)):
            k.stone(piece, mat if part == "High" else DARK, part, c=.014, inlay={"top": face, "side": face, "belly": lambda f: f.nested(.15, 2, .06, .014)}, grit=.2, rough=.10, reach=.4,
                    relief={"top": steps(3, .10, .035, .08), "side": steps(2, .10, .03, .08), "belly": steps(2, .12, .03, .1)})
            grow(k, piece, 9, 2.6, .45, pick=lambda m, n=n: m @ vec(n) > .8, lit=.15)


def crown(k):
    """Stepped pyramid that hangs over the crossing, and a smaller keel below."""
    ring = lambda q, t: [(a * X * q, b * Y * q, t) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    k.prefix = "Crown_"
    for i, (s, z, h) in enumerate(((.33, 12.9, 2.0), (.26, 15.3, 1.9), (.195, 17.6, 1.8), (.135, 19.8, 1.7), (.075, 21.9, 6.2))):
        tier = Stone.hull(ring(s, z) + (ring(s * .90, z + h) if i < 4 else [(0, 0, z + h)]))
        k.stone(tier, (DARK, "stone_smoke", DARK, "stone_smoke", "stone_lilac")[i], "Tier", c=.012, inlay={"side": lambda f: f.nested(.07, 1, w=.014) + beads(f, .18, .22, .024, 1., edges=(0,)), "top": lambda f: f.nested(.07, 1, w=.014) + (beads(f, .19, .22, .022, .9) if f.area > 6 else [])},
                relief={"side": steps(1, .04, .014), "top": steps(1, .1, .03)})
        k.gem(Stone.hull(ring(s * .8, z - .45) + ring(s * .8, z + .2)), "oz_glow", "Seam", density=.4)
    for i, (s, z, h) in enumerate(((.25, -15.6, -2.4), (.17, -18.4, -2.2), (.09, -21., -5.))):
        k.stone(Stone.hull(ring(s, z) + (ring(s * .86, z + h) if i < 2 else [(0, 0, z + h)])), (DARK, "stone_smoke", "stone_lilac")[i], "Keel", c=.012, inlay=lambda f: f.nested(.07, 1, w=.014) + (beads(f, .17, .3, .026, .8) if f.area > 8 else []))
        k.gem(Stone.hull(ring(s * .8, z + .5) + ring(s * .8, z - .2)), "oz_glow", "KeelSeam", density=.4)


def batteries(k):
    """Shards in echelon along the forward edges and two heavy pairs on the heart."""
    k.prefix = "Battery_"
    mark = lambda f: f.nested(.05, 1, w=.014) + arrows(f, pitch=.17, w=.014, d=.07, n=5, least=.06)
    for i in range(7):
        t = .13 + i * .085
        k.shard((X * (1 - t) + 8., Y * t + 6.6, .3), 15., 1.25, 1.5, ("stone_amethyst", DARK)[i % 2], inlay=mark)
    for i in range(6):
        t = .2 + i * .085
        k.shard((X * (1 - t) + 1.5, Y * t + 4., -3.2), 7., .55, None, DARK)
    for x, y, z in ((28., 15.5, 9.6), (-9., 20., 13.4)):  # The rear pair fires over the heart.
        for d in (-1.5, 1.5):
            k.shard((x, y + d, z), 15., 1.0, 1.25, "stone_lilac", inlay=mark)
        k.stone(Stone.column((x - 9.5, y, z - 3.4), (x - 9.5, y, z - .4), 3.2, 4, taper=.8, up=(1, 0, 0)), DARK, "Mount", c=.012, inlay={"top": lambda f: border(f, .06, 1, step=.2)})
    k.prefix = "Bow_"
    k.lens((47.5, 0, 4.9), 1.5, .6, aim=(.32, 0, 1), up=(1, 0, 0), sides=4, stretch=2.2)


def drives(k):
    k.prefix = "Drive_"
    for name, x, y, z, r in (("Core", -60.8, 4.3, -.2, 2.9), ("Side", -53.6, 11.4, -.2, 2.1)):
        k.drive((x, y, z), r, name=name, spindle=1.8, length=r * (2.6 if name == "Core" else 1.8))
        for dz in (1.35, -1.35):
            point(k, (x + r * 2.3, y, z + dz * r), (-1, 0, .1 * dz), r * 1.9, r * .26, "crystal_orchid", "Spur")


    # Blade between the drives that closes the diamond at the stern.
    k.stone(Stone.hull([(-58.5, 0, 0), (-49, 0, 5.4), (-49, 0, -5.4), (-51, .75, 0), (-51, -.75, 0), (-55, .6, 0), (-55, -.6, 0)]), DARK, "Blade", c=.012, inlay=lambda f: f.nested(.06, 1, w=.012))


def build():
    k = OzuunKit(seed=12401, g=5.2, stone=DARK, crystal="crystal_violet")
    for section in (heart, wedges, crown, batteries, drives):
        section(k)
    return k.finish()


LIVERY = {}
SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, x, y, z, yaw in (("Engine_Core", -61., 4.3, -.2, 180), ("Engine_Side", -53.8, 11.4, -.2, 180), ("Weapon_Aft", -8.5, 20., 13.4, 0), ("Weapon_Fore", 28.5, 15.5, 9.6, 0)) for side, s in (("L", 1), ("R", -1)))
COLLISION = [((-33, -23, -11), (29, 23, 9), 9.), ((-14, -11, 8), (14, 11, 20), 4.), ((30, -14, -5.5), (46, 14, 5), 5.), ((45, -7, -2.5), (59, 7, 2.5), 2.4), ((-52, -14, -5), (-34, 14, 5), 4.5), ((-61, -8, -3.2), (-50, 8, 3.), 1.5),
             ((-17, 26, -5.5), (17, 39, 5), 5.), ((-17, -39, -5.5), (17, -26, 5), 5.), ((-7, 38, -2), (7, 47, 2.), 1.9), ((-7, -47, -2), (7, -38, 2.), 1.9)]
SHOTS = {"concept": ((103., -86., 75.), (0, 0, -3.), 45), "bow": ((108., -36., 36.), (16., 0, 0), 42), "tail": ((-106., -50., 46.), (-18., 0, 0), 42), "deck": ((40., -42., 42.), (4., -6., 6.), 42), "plan": ((0, 0, 215.), (0, .01, 0), 50)}
