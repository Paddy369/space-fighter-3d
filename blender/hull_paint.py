"""Procedural PBR paint for hardsurface.Kit parts, evaluated per texel in numpy."""

from math import tau
from typing import NamedTuple

import numpy as np


class Finish(NamedTuple):
    rgb: tuple          # linear base colour
    metal: float
    rough: float
    glow: float = 0.
    wear: float = 1.    # edge chipping strength
    vary: float = .05   # brightness spread between separate parts


FINISHES = {
    "hull": Finish((.285, .293, .298), .30, .44, vary=.13),
    "hull_light": Finish((.385, .393, .398), .28, .41, vary=.09),
    "hull_dark": Finish((.145, .152, .160), .38, .45, vary=.14),
    "hull_blue": Finish((.150, .188, .232), .30, .42, vary=.12),
    "hull_tan": Finish((.365, .268, .142), .12, .50, vary=.10),
    "hull_rust": Finish((.205, .088, .046), .15, .50, vary=.10),
    "hull_amber": Finish((.50, .245, .030), .12, .46, vary=.07),
    "hull_navy": Finish((.098, .118, .165), .25, .44, vary=.10),
    "hull_slate": Finish((.100, .124, .178), .20, .44, vary=.03),
    "hull_skin": Finish((.215, .224, .235), .24, .47, vary=.03),
    "hull_sand": Finish((.335, .245, .130), .10, .50, vary=.03),
    "hull_brick": Finish((.200, .084, .046), .12, .50, vary=.04),
    "hull_white": Finish((.345, .350, .348), .16, .46, vary=.03),
    "hull_iron": Finish((.092, .096, .102), .42, .46, wear=.45, vary=.05),
    "hull_olive": Finish((.128, .126, .070), .14, .50, vary=.04),
    "hull_bronze": Finish((.190, .125, .058), .35, .44, vary=.05),
    "hull_cobalt": Finish((.080, .096, .150), .15, .42, vary=.03),
    "hull_violet": Finish((.096, .080, .152), .20, .42, vary=.04),
    # Katuri livery: saturated coats over the same worn metal.
    "hull_ember": Finish((.40, .066, .016), .10, .45, wear=.6, vary=.04),
    "hull_scarlet": Finish((.345, .050, .026), .10, .45, wear=.6, vary=.04),
    "hull_coral": Finish((.44, .100, .052), .10, .46, wear=.6, vary=.04),
    "hull_maroon": Finish((.200, .018, .026), .14, .44, wear=.6, vary=.05),
    "hull_magenta": Finish((.330, .034, .074), .10, .43, wear=.6, vary=.04),
    "hull_grape": Finish((.215, .045, .235), .12, .43, wear=.6, vary=.04),
    "hull_teal": Finish((.050, .185, .245), .14, .43, wear=.6, vary=.04),
    "hull_azure": Finish((.046, .130, .250), .16, .43, wear=.6, vary=.05),
    "hull_indigo": Finish((.055, .060, .230), .16, .42, wear=.6, vary=.04),
    "hull_leaf": Finish((.045, .175, .080), .12, .45, wear=.6, vary=.05),
    "hull_moss": Finish((.105, .170, .048), .12, .48, wear=.6, vary=.05),
    "hull_lime": Finish((.175, .215, .030), .10, .46, wear=.6, vary=.05),
    "hull_gold": Finish((.50, .235, .022), .10, .45, wear=.6, vary=.04),
    "hull_ochre": Finish((.47, .190, .020), .10, .46, wear=.6, vary=.04),
    "hull_ruby": Finish((.245, .020, .014), .05, .22, wear=.6, vary=.04),
    "hull_nebula": Finish((.105, .022, .190), .30, .24, wear=.6, vary=.0),
    # Aurean livery: satin gold over dark glassy frames.
    "hull_aurum": Finish((.60, .335, .060), .62, .33, wear=.45, vary=.05),
    "hull_brass": Finish((.265, .145, .036), .50, .38, wear=.5, vary=.07),
    "hull_bone": Finish((.56, .500, .385), .12, .42, wear=.5, vary=.03),
    "hull_obsidian": Finish((.030, .026, .040), .45, .24, wear=.22, vary=.08),
    "hull_amethyst": Finish((.120, .052, .225), .30, .32, wear=.5, vary=.05),
    "plum": Finish((.078, .062, .088), .60, .40, wear=.5, vary=.06),
    "frame": Finish((.118, .120, .122), .60, .38, wear=.8, vary=.05),
    "barrel": Finish((.060, .060, .063), .80, .36, wear=.5, vary=.10),
    "hull_green": Finish((.050, .098, .072), .25, .46, vary=.10),
    "hull_red": Finish((.33, .040, .025), .12, .46, vary=.08),
    "gun": Finish((.072, .074, .078), .55, .44, wear=.55, vary=.18),
    "dark": Finish((.044, .045, .048), .50, .50, wear=.45, vary=.2),
    "under": Finish((.022, .023, .025), .45, .62, wear=.3),
    "black": Finish((.010, .010, .011), .15, .72, wear=.1),
    "steel": Finish((.42, .41, .40), .95, .33, vary=.12),
    "chrome": Finish((.68, .68, .69), 1., .14, wear=0.),
    "copper": Finish((.36, .185, .095), .95, .40, vary=.15),
    "pipe": Finish((.115, .112, .108), .8, .40, vary=.25),
    "rubber": Finish((.018, .018, .019), 0., .74, wear=.1),
    "nozzle": Finish((.085, .075, .07), .9, .42, vary=.0),
    "glass": Finish((.012, .017, .021), .0, .06, wear=0., vary=0.),
    "laser": Finish((1., .045, .02), 0., .1, 3., wear=0., vary=0.),
    "blue_glow": Finish((.25, .60, 1.), 0., .4, 3., wear=0., vary=0.),
    "drive_glow": Finish((1., .36, .10), 0., .5, 3., wear=0., vary=0.),
    "violet_glow": Finish((.52, .16, 1.), 0., .3, 3., wear=0., vary=0.),
    "rose_glow": Finish((1., .36, .30), 0., .4, 3., wear=0., vary=0.),
    "lamp_green": Finish((.16, 1., .22), 0., .2, 2.5, wear=0., vary=0.),
    "lamp_amber": Finish((1., .42, .05), 0., .2, 2.5, wear=0., vary=0.),
    "lamp_red": Finish((1., .05, .03), 0., .2, 2.5, wear=0., vary=0.),
    "lamp_white": Finish((1., .78, .42), 0., .15, 2.5, wear=0., vary=0.),
    "lamp_blue": Finish((.30, .62, 1.), 0., .1, 1.6, wear=0., vary=0.),
}


# Faceted camouflage: two extra tones per coat, laid down in clustered polygons.
MOTTLE = {"hull_ember": ((.33, .034, .012), (.45, .112, .024)), "hull_scarlet": ((.41, .080, .018), (.26, .020, .014)), "hull_coral": ((.38, .066, .038), (.50, .155, .090)),
          "hull_magenta": ((.400, .070, .060), (.265, .024, .070)), "hull_leaf": ((.075, .225, .070), (.034, .135, .080)), "hull_moss": ((.150, .215, .060), (.060, .120, .045)), "hull_lime": ((.130, .185, .028), (.215, .235, .045)),
          "hull_azure": ((.065, .165, .275), (.050, .095, .235)), "hull_teal": ((.062, .215, .270), (.040, .150, .215)), "hull_gold": ((.47, .165, .020), (.56, .300, .040)),
          "hull_ochre": ((.43, .120, .020), (.54, .260, .030)), "hull_grape": ((.265, .060, .250), (.160, .036, .205)), "hull_nebula": ((.040, .035, .230), (.260, .030, .170))}
SOLAR = np.array((.62, .33, .035), dtype=np.float32)
BARE = np.array((.56, .55, .535), dtype=np.float32)
SOOT = np.array((.022, .019, .017), dtype=np.float32)
DUST = np.array((.085, .070, .055), dtype=np.float32)
RUST = np.array((.150, .052, .018), dtype=np.float32)
# Blue stays below 1.4 times red plus a little, or the hull shader reads paint as lit ports.
FLAG = np.array(((.36, .030, .022), (.56, .55, .52), (.100, .112, .165), (.100, .112, .165)), dtype=np.float32)
COLORS = {"solar": SOLAR, "amber": np.array((.50, .245, .030), dtype=np.float32), "green": np.array((.055, .120, .085), dtype=np.float32),
          "slate": np.array((.072, .092, .139), dtype=np.float32), "light": np.array((.40, .41, .415), dtype=np.float32), "shade": np.array((.19, .197, .205), dtype=np.float32), "red": np.array((.33, .04, .025), dtype=np.float32), "navy": np.array((.098, .118, .165), dtype=np.float32),
          "white": np.array((.50, .50, .49), dtype=np.float32), "dark": np.array((.05, .052, .056), dtype=np.float32), **{name[5:]: np.array(FINISHES[name].rgb, dtype=np.float32) for name in FINISHES if name.startswith("hull_") and name[5:] not in ("amber", "solar", "green", "slate", "light", "shade", "red", "navy", "white", "dark")}}
INKS = {"dark": (.035, .038, .042), "red": (.42, .035, .02), "solar": tuple(SOLAR), "white": (.62, .63, .63)}

# -- Syrrith: grown lacquer. Blue stays below 1.2 times red in every coat, so no paint reads as lit ports.
FINISHES.update({
    "hull_emerald": Finish((.022, .112, .025), .12, .30, wear=.22, vary=.05),
    "hull_jade": Finish((.060, .205, .066), .10, .31, wear=.22, vary=.05),
    "hull_fern": Finish((.098, .165, .036), .08, .34, wear=.22, vary=.05),
    "hull_myrtle": Finish((.013, .052, .015), .16, .30, wear=.22, vary=.05),
    "hull_night": Finish((.0080, .0190, .0085), .25, .36, wear=.18, vary=.08),
    "hull_ivory": Finish((.50, .445, .300), .04, .36, wear=.12, vary=.04),
    "hull_bone": Finish((.335, .275, .170), .05, .42, wear=.12, vary=.05),
    "rib": Finish((.088, .068, .044), .78, .38, wear=.4, vary=.12),
    "rib_dark": Finish((.024, .022, .018), .65, .36, wear=.3, vary=.12),
    "spring_glow": Finish((.20, 1., .15), 0., .35, 3., wear=0., vary=0.),
    "heart_glow": Finish((.20, 1., .15), 0., .30, 3., wear=0., vary=0.),
    "spring_eye": Finish((.34, .80, .26), 0., .08, 1.4, wear=0., vary=0.),
})
# Tone each coat grows into at the tip, and the one that darkens its drifts.
GROWN = {"hull_emerald": ((.050, .175, .050), (.011, .056, .013)), "hull_jade": ((.120, .285, .105), (.030, .125, .034)), "hull_fern": ((.190, .250, .070), (.046, .098, .022)),
         "hull_myrtle": ((.022, .092, .024), (.0070, .024, .0080)), "hull_night": ((.016, .046, .017), (.0050, .0100, .0050)), "hull_ivory": ((.58, .530, .385), (.36, .310, .185)), "hull_bone": ((.44, .380, .250), (.20, .155, .090))}
COLORS.update({name[5:]: np.array(FINISHES[name].rgb, dtype=np.float32) for name in GROWN})
SPRING = np.array((.20, 1., .15), dtype=np.float32)


def grow_coat(mat, net, A, T, B, g, seed, cloud, broad):
    """Lacquer of a blade: growth cells with a lighter front edge, fibres along the blade and a brighter tip."""
    tip, deep = (np.array(c, dtype=np.float32) for c in GROWN[mat])
    base = np.array(FINISHES[mat].rgb, dtype=np.float32)
    lo, hi = net["span"] if net else (float(A.min()), float(A.max()))
    f = np.clip((A - lo) / max(hi - lo, 1e-6), 0, 1)
    tone, grown = np.full(A.shape, .5, dtype=np.float32), np.full(A.shape, .5, dtype=np.float32)
    if net:
        amp, k, phase = net["wave"]
        t0, t1 = net["t"]
        sway = amp * np.sin(k * A + phase)
        edges = [t0] + net["lanes"] + [t1]
        lane = np.searchsorted(np.array(net["lanes"], dtype=np.float32), T - sway) if net["lanes"] else np.zeros(A.shape, dtype=int)
        for i, row in enumerate(net["joints"]):
            m = np.flatnonzero(lane == i)
            a, b = (edges[j] + (sway[m] if 0 < j < len(edges) - 1 else 0.) for j in (i, i + 1))
            q = np.clip((T[m] - a) / np.maximum(b - a, 1e-6), 0, 1)
            u = A[m] - net["arc"] * (1 - (2 * q - 1) ** 2)
            cuts = np.array([lo - net["arc"]] + row + [hi], dtype=np.float32)
            cell = np.clip(np.searchsorted(cuts, u) - 1, 0, len(cuts) - 2)
            tone[m] = np.random.default_rng(seed * 97 + i).random(len(cuts))[cell]
            grown[m] = np.clip((u - cuts[cell]) / (cuts[cell + 1] - cuts[cell]), 0, 1)
    fibre = noise(np.stack((A * .9 / g, B * 21 / g, np.full_like(A, seed)), 1).astype(np.float32), 401) * .6 + noise(np.stack((A * 2.3 / g, B * 55 / g, np.full_like(A, seed)), 1).astype(np.float32), 402) * .4
    k = np.clip(f * 1.2 - .25 + (cloud - .5) * .9 + (tone - .5) * .35, 0, 1)[:, None]
    coat = base * (1 - k) + tip * k
    k = (step(.46, .68, broad * .5 + cloud * .5) * .68)[:, None]
    coat = coat * (1 - k) + deep * k
    return coat * ((.70 + .50 * tone) * (.86 + .30 * grown ** 2) * (.80 + .40 * fibre))[:, None]


def heart_fire(P, seed):
    """Filaments of a burning heart."""
    n = fbm(P, 1., 420, 2).astype(np.float32)
    ridge = (1 - abs(2 * n - 1)) ** 3
    return np.clip((.06 + .94 * ridge)[:, None] * np.array((.11, 1., .07), dtype=np.float32) + (ridge ** 4 * .45)[:, None] * np.array((.9, .3, .6), dtype=np.float32), 0, 1)


def spill_light(livery, P, N, shade):
    """Soft emissive light that hearts and drives throw on nearby surfaces: (point, reach, strength) per source."""
    glow = np.zeros(P.shape, dtype=np.float32)
    for (x, y, z), reach, power in livery.get("spill", ()):
        for side in (y, -y)[:1 + (abs(y) > 1e-6)]:
            ray = np.array((x, side, z), dtype=np.float32) - P
            far = np.linalg.norm(ray, axis=1)
            near = np.flatnonzero(far < reach)
            facing = np.clip((ray[near] * N[near]).sum(1) / np.maximum(far[near], 1e-3), 0, 1)
            glow[near] += (power * facing * (1 - far[near] / reach) ** 2 * shade[near])[:, None] * SPRING
    return glow
# -- End of the Syrrith block.


# Stroke lettering on a 4 by 6 grid. Pairs of points make bars.
GLYPHS = {
    "A": "0006 0626 2646 4640 0343", "B": "0006 0636 3645 4544 4433 3303 3342 4241 4130 3000", "C": "4606 0600 0040",
    "D": "0006 0636 3645 4541 4130 3000", "E": "0006 0646 0333 0040", "F": "0006 0646 0333", "G": "4606 0600 0040 4043 4323",
    "H": "0006 4046 0343", "I": "2026", "J": "4640 4000 0002", "K": "0006 0346 0340", "L": "0600 0040", "M": "0006 0623 2346 4640",
    "N": "0006 0640 4046", "O": "0006 0646 4640 4000", "P": "0006 0646 4643 4303", "R": "0006 0646 4643 4303 2340",
    "S": "4606 0603 0343 4340 4000", "T": "0646 2620", "U": "0600 0040 4046", "V": "0620 2046", "W": "0600 0023 2340 4046",
    "X": "0640 0046", "Y": "0623 2346 2320", "Z": "0646 4600 0040", "0": "0006 0646 4640 4000", "1": "2026 1626",
    "2": "0646 4643 4303 0300 0040", "3": "0646 4640 4000 0343", "4": "0603 0343 4640", "5": "4606 0603 0343 4340 4000",
    "6": "4606 0600 0040 4043 4303", "7": "0646 4620", "8": "0006 0646 4640 4000 0343", "9": "4303 0306 0646 4640 4000", "-": "0333", "/": "0046",
}

# Ozuun stones: polished minerals painted in solid noise, so veins run on through neighbouring facets.
# Blue stays at most 1.22 times red in every tone, because the hull shader reads bluer paint as lit ports.
FINISHES.update({
    "stone_amethyst": Finish((.118, .046, .146), .05, .27, vary=.10),
    "stone_smoke": Finish((.084, .034, .104), .06, .18, vary=.12),
    "stone_lilac": Finish((.285, .178, .348), .02, .24, vary=.08),
    "stone_agate": Finish((.112, .043, .139), .03, .20, vary=.06),
    "stone_obsidian": Finish((.020, .011, .025), .05, .16, vary=.15),
    "stone_galena": Finish((.120, .072, .149), .70, .27, vary=.16),
    "stone_basalt": Finish((.062, .035, .077), .05, .46, vary=.14),
    "stone_royal": Finish((.088, .034, .109), .05, .19, vary=.10),
    "stone_onyx": Finish((.046, .026, .057), .05, .13, vary=.10),
    "crystal_violet": Finish((.300, .132, .372), .0, .13, vary=.04),
    "crystal_orchid": Finish((.470, .207, .583), .0, .13, vary=.04),
    "crystal_smoke": Finish((.170, .075, .211), .0, .14, vary=.04),
    "inlay_silver": Finish((.70, .67, .73), .45, .27, vary=.03),
    "inlay_gold": Finish((.74, .62, .52), .45, .27, vary=.03),
    "oz_glow": Finish((.58, .13, 1.), 0., .4, 3., wear=0., vary=0.),
    "oz_drive": Finish((.72, .34, 1.), 0., .3, 3., wear=0., vary=0.),
    "oz_lens": Finish((.120, .028, .140), 0., .05, wear=0., vary=0.),
})
# Dark tone, pale tone, vein strength, band strength and the colour of worn ridges.
STONES = {"stone_amethyst": ((.046, .018, .057), (.225, .115, .279), .55, .0, (.500, .380, .580)), "stone_smoke": ((.030, .012, .037), (.165, .084, .205), .50, .0, (.460, .350, .534)),
          "stone_lilac": ((.165, .098, .204), (.420, .310, .505), .30, .15, (.720, .547, .835)), "stone_agate": ((.034, .013, .042), (.170, .078, .211), .12, .85, (.600, .456, .696)),
          "stone_obsidian": ((.009, .005, .011), (.048, .033, .060), .22, .12, (.360, .274, .418)), "stone_galena": ((.045, .024, .056), (.240, .165, .297), .0, .25, (.700, .532, .812)),
          "stone_basalt": ((.028, .016, .035), (.110, .075, .136), .12, .0, (.340, .258, .394)), "stone_royal": ((.030, .011, .037), (.205, .102, .254), .60, .0, (.520, .395, .603)),
          "stone_onyx": ((.014, .008, .017), (.300, .204, .372), .10, .55, (.500, .380, .580)), "crystal_violet": ((.120, .055, .149), (.520, .239, .645), .0, .0, (.660, .370, .766)),
          "crystal_orchid": ((.230, .106, .285), (.680, .313, .843), .0, .0, (.780, .437, .905)), "crystal_smoke": ((.055, .025, .068), (.330, .152, .409), .0, .0, (.520, .291, .603)),
          "oz_lens": ((.050, .010, .058), (.300, .110, .350), .0, .0, (.55, .35, .62))}
VIOLET = np.array((.58, .13, 1.), dtype=np.float32)


def atlas_group(mat):
    """Rank finishes for packing: bright paint, then dark machinery. Lights stay apart."""
    fin = FINISHES[mat]
    return "glow" if fin.glow else 0 if fin.rgb[1] > .12 else 1


def step(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def wrapped(n):
    """Signed 32-bit value of a Python integer. Ships with thousands of parts reach large seeds."""
    return (n + 2 ** 31) % 2 ** 32 - 2 ** 31


def noise(p, seed):
    """Trilinear value noise in [0, 1] for float32 points."""
    cell = np.floor(p)
    f = (p - cell).astype(np.float32)
    f = f * f * (3 - 2 * f)
    c = cell.astype(np.int32)

    def corner(dx, dy, dz):
        h = ((c[:, 0] + dx) * 374761393 + (c[:, 1] + dy) * 668265263 + (c[:, 2] + dz) * 1274126177 + wrapped(seed * 974711))
        h = h.astype(np.uint32)
        h = (h ^ (h >> 13)) * np.uint32(1274126177)
        return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535
    x, y, z = f.T
    low = [corner(0, j, k) * (1 - x) + corner(1, j, k) * x for k in (0, 1) for j in (0, 1)]
    return (low[0] * (1 - y) + low[1] * y) * (1 - z) + (low[2] * (1 - y) + low[3] * y) * z


def fbm(p, freq, seed, octaves=3):
    total, amp, norm = 0., 1., 0.
    for o in range(octaves):
        total = total + noise(p * np.float32(freq * 2.03 ** o) + o * 17.3, seed + o) * amp
        norm += amp
        amp *= .55
    return total / norm


def polygons(u, v, size, seed):
    """Random value per jittered Voronoi cell, for crisp polygonal paint patches."""
    gu, gv = np.floor(u / size), np.floor(v / size)
    fu, fv = u / size - gu, v / size - gv
    gu, gv = gu.astype(np.int32), gv.astype(np.int32)
    best, pick = np.full(u.shape, 9., dtype=np.float32), np.zeros(u.shape, dtype=np.float32)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            h = ((gu + i) * 374761393 + (gv + j) * 668265263 + wrapped(seed * 974711)).astype(np.uint32)
            h = (h ^ (h >> 13)) * np.uint32(1274126177)
            h ^= h >> 16
            a, b, c = (((h >> k) & 1023).astype(np.float32) / 1023 for k in (0, 10, 20))
            d = (fu - i - a) ** 2 + (fv - j - b) ** 2
            near = d < best
            best, pick = np.where(near, d, best), np.where(near, c, pick)
    return pick


def edge_distance(u, v, outline):
    """Signed distance inside a convex outline, plus the coordinate along the nearest edge."""
    best = np.full(u.shape, 1e9, dtype=np.float32)
    along = np.zeros_like(best)
    length = np.ones_like(best)
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        size = float(np.hypot(bx - ax, by - ay))
        dx, dy = (bx - ax) / size, (by - ay) / size
        d = (u - ax) * -dy + (v - ay) * dx
        near = d < best
        best = np.where(near, d, best)
        along = np.where(near, (u - ax) * dx + (v - ay) * dy, along)
        length = np.where(near, size, length)
    return best, along, length


def ccw_(outline):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
    return list(outline) if area > 0 else list(outline)[::-1]


def lettering(x, y, text, height):
    """Coverage of stencil text centred on the origin."""
    unit = height / 6
    stroke = unit * .62
    advance = unit * 5.6
    left = -(len(text) * advance - unit * 1.6) / 2
    ink = np.full(x.shape, 1e9, dtype=np.float32)
    for i, char in enumerate(text):
        px, py = x - left - i * advance, y + height / 2
        for bar in GLYPHS.get(char, "").split():
            ax, ay, bx, by = (int(c) * unit for c in bar)
            dx, dy = bx - ax, by - ay
            t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0, 1)
            # Square caps read better than round ones in a stencil face.
            ink = np.minimum(ink, np.maximum(abs(px - ax - dx * t), abs(py - ay - dy * t)) - stroke)
    return ink


def unit_(a):
    return a / np.linalg.norm(a)


def box_distance(u, v, cu, cv, w, h):
    return np.maximum(abs(u - cu) - w / 2, abs(v - cv) - h / 2)


def segments_distance(a, b, lines, reach=.12):
    """Distance to polylines given per texel segment ends. Also returns distance to the nearest segment end."""
    best, tip = np.full(a.shape, 9., dtype=np.float32), np.full(a.shape, 9., dtype=np.float32)
    for (ax, ay), (bx, by) in lines:
        lo, hi = min(ax, bx) - reach, max(ax, bx) + reach
        near = np.flatnonzero((a > lo) & (a < hi))
        if not len(near):
            continue
        p = a[near]
        y0, y1 = (v[near] if isinstance(v, np.ndarray) else v for v in (ay, by))
        q, dx, dy = b[near] - y0, bx - ax, y1 - y0
        size = np.maximum(dx * dx + dy * dy, 1e-9)
        k = np.clip(((p - ax) * dx + q * dy) / size, 0, 1)
        d = np.hypot(p - ax - k * dx, q - k * dy)
        best[near] = np.minimum(best[near], d)
        run = np.sqrt(size)
        tip[near] = np.where(d < reach, np.minimum(tip[near], np.minimum(k, 1 - k) * run), tip[near])
    return best, tip


def paint(parts, maps, atlas, livery, log=print):
    """Turn bake maps into display-ready BaseColor, ORM, Normal and Emissive images.

    `livery` holds the ship's own rules: `bands` are (name prefix, x, |y|, z ranges, colour),
    `soot` is (x start, x full, least |y|, strength, noise bias) and `rust` scales brown bleeding, `dust` the run-off streaks.
    """
    from concurrent.futures import ThreadPoolExecutor
    scale, spots, boxes, _ = atlas
    size = maps["part"].shape[0]
    ids_img = np.rint(maps["part"][..., 0]).astype(np.int32)
    where = np.flatnonzero(ids_img.ravel())
    ids = ids_img.ravel()[where] - 1
    order = np.argsort(ids, kind="stable")
    where, ids = where[order], ids[order]
    take = lambda name, ch=slice(None): maps[name].reshape(-1, 3)[where][:, ch].astype(np.float32)
    P, N = take("pos"), take("nrm")
    ao, crevice = take("ao", 0), take("crevice", 0)
    bend = take("bevel") * 2 - 1
    count = len(where)
    log(f"Painting {count / size ** 2:.0%} of the atlas")

    flatness = step(.35, .8, abs(N[:, 2]))[:, None]
    drip = P * np.array((11., 11., .9), dtype=np.float32) * (1 - flatness) + P * np.array((.9, 11., 11.), dtype=np.float32) * flatness
    jobs = {"broad": (P, .8, 1, 3), "cloud": (P, 3.1, 11, 4), "fine": (P, 15., 23, 3), "grain": (P, 52., 31, 1),
            "streak": (drip, 1., 41, 3), "chips": (P, 11., 53, 4), "nick": (P, 34., 67, 2)}
    with ThreadPoolExecutor(6) as pool:
        field = dict(zip(jobs, pool.map(lambda a: fbm(*a).astype(np.float32), jobs.values())))
    broad, cloud, fine, grain, streak, chips, nick = (field[k] for k in jobs)
    log("Noise fields ready")

    rgb = np.zeros((count, 3), dtype=np.float32)
    metal, rough, wear = (np.zeros(count, dtype=np.float32) for _ in range(3))
    glow = np.zeros((count, 3), dtype=np.float32)
    height = np.zeros(count, dtype=np.float32)
    edge = np.zeros(count, dtype=np.float32)
    painted = np.zeros(count, dtype=np.float32)   # 1 where a paint film can chip
    density = np.ones(count, dtype=np.float32)
    heat = np.zeros(count, dtype=np.float32)
    px = 1. / scale
    starts = np.searchsorted(ids, np.arange(len(parts) + 1))

    def engrave(i, s, part, rng, aa):
        """Concept-style skin: hairline seams, corner screws and small markings on one continuous surface."""
        style = part.style
        hull = part.mat.startswith("hull")
        grown = part.mat in GROWN
        # Larger ships have fewer texels per metre, so engraved details grow with them.
        g = max(1., px / part.density / .0046)
        x0, y0, turned = spots[(i, 0)] if part.kind == "sheet" else (0, 0, False)
        if part.kind == "sheet":
            box, k = boxes[(i, 0)], scale * part.density
            col, row = where[s] % size + .5 - x0, where[s] // size + .5 - y0
            u, v = (row if turned else col) / k + box[0], (col if turned else row) / k + box[1]
            face = (u > box[0] - .01) & (u < box[2] + .01) & (v > box[1] - .01) & (v < box[3] + .01)
            mid, tm, mean = style["origin"]
            body = style["body"]
            A, T = (u + mid).astype(np.float32), (v / mean + tm).astype(np.float32)
            table = np.linspace(body.xs[0], body.xs[-1], 80)
            G = np.interp(A, table, [body.girth(x) for x in table]).astype(np.float32)
            B, place = T * G, lambda t: np.float32(t) * G
            rim, _ = segments_distance(A, B, [((p[0], place(p[1])), (q[0], place(q[1]))) for line in style["rim"] for p, q in zip(line, line[1:])])
        else:
            rel = P[s] - part.frame.o.astype(np.float32)
            A, B = rel @ part.frame.u.astype(np.float32), rel @ part.frame.v.astype(np.float32)
            face = (N[s] @ part.frame.n.astype(np.float32)) > .8
            place = lambda t: t
            # True distance to the outline, which also holds for notched plans.
            loop = [tuple(map(float, p)) for p in part.outline]
            rim, _ = segments_distance(A, B, list(zip(loop, loop[1:] + loop[:1])))
        if part.kind == "plate":  # Keep bevel noise from nearby geometry off flat faces.
            bend[s] = np.where(face[:, None], np.array((0, 0, 1), dtype=np.float32), bend[s])
        edge[s] = np.where(face, 1 - step(0, .016, rim - part.chamfer), .6 * (part.kind == "plate"))
        ink = lambda mask, color, amount=1.: rgb[s].__imul__(1 - (mask * amount)[:, None]).__iadd__(np.asarray(color, dtype=np.float32) * (mask * amount)[:, None])
        solid_ = lambda q: (1 - step(-aa * .7, aa * .7, q)) * face
        line, sheen = np.zeros(A.shape, dtype=np.float32), np.zeros(A.shape, dtype=np.float32)

        def groove(dist, width=.0115, depth=.0036):
            width *= g
            k_ = (1 - step(width * .5 - aa * .4, width * .5 + aa * .8, abs(dist))) * face
            np.maximum(line, k_, out=line)
            np.maximum(sheen, (1 - step(0, .011, abs(abs(dist) - width * .5 - .008 * g))) * face, out=sheen)
            height[s] -= k_ * depth

        def screw(q, r=.017):
            if grown:
                return
            r *= g
            ring = (1 - step(.0035, .0035 + aa * 1.2, abs(q - r))) * face
            slot = (1 - step(r * .32, r * .32 + aa, q)) * face
            np.maximum(line, np.maximum(ring * .8, slot * .6), out=line)
            height[s] += (1 - step(r * .7, r, q)) * .0016 * face
        if part.mat == "glass":
            # Cockpit glimpsed through the canopy: seat, warm instruments and a teal head-up frame.
            sweep = A * np.float32(.9) + B * np.float32(.55)
            sheen_ = step(.25, .5, np.mod(sweep * .62, 1.)) * (1 - step(.55, .9, np.mod(sweep * .62, 1.)))
            rgb[s] += np.array((.008, .013, .017), dtype=np.float32) * (.35 + sheen_)[:, None]
            if "tint" in style:  # Edge-lit glazing.
                lit = np.array(style["tint"], dtype=np.float32) * ((1 - step(.0, .16, rim)) * .8 + .2 * cloud[s])[:, None]
                rgb[s] += lit * .5
                glow[s] = lit * face[:, None]
        elif grown:
            rgb[s] *= grow_coat(part.mat, style.get("flow"), A, T if part.kind == "sheet" else A * 0, B, g, i, cloud[s], broad[s]) / np.array(FINISHES[part.mat].rgb, dtype=np.float32)
        else:
            # Repainted patches with crisp worn outlines, in the concept's muted two-tone.
            patch = step(.535, .55, cloud[s] * .62 + broad[s] * .38)
            other = step(.60, .612, cloud[s] * .35 + fbm(P[s] * np.float32(1.), 1.9, 131 + i, 3).astype(np.float32) * .65)
            tones, fin_rgb = MOTTLE.get(part.mat), FINISHES[part.mat].rgb
            soft = .45 if tones else 1.
            rgb[s] *= (1 + (patch * .12 - other * .17) * hull * soft)[:, None]
            if tones:
                # Two sizes of polygons, gathered into drifts by slow noise.
                for size_, seed_, reach in ((.42, 500, .62), (.20, 510, .50)):
                    pick_ = polygons(A / g, B / g, size_, seed_ + i)
                    drift = broad[s] * .55 + cloud[s] * .45
                    for tone_, mask in zip(tones, (pick_ * .55 + drift * .75 > .80, pick_ * .55 - drift * .75 > -.16)):
                        ink(mask.astype(np.float32) * face, tone_, reach)
        for item in style.get("decals", ()):
            kind, x, t, *rest = item
            du, dv = A - np.float32(x), B - place(t)
            if kind == "facet":
                # Panel in another coat, with cut corners and its own seam.
                w, h, color = rest
                q = np.maximum(np.maximum(abs(du) - w / 2, abs(dv) - h / 2), (abs(du + dv * .35) + abs(dv) - (w + h) * .40) * .7)
                other_ = COLORS[color] * (1 + .5 * (np.floor(polygons(A / g, B / g, .2, 610 + i) * 3)[:, None] / 3 - .33))
                ink(solid_(q), other_, .92)
                groove(q)
            elif kind == "field":
                # Coloured paint block with chipped borders.
                w, h, color, *cut = rest
                q = box_distance(A, B, x, place(t), w, h)
                if cut:
                    q = np.maximum(q, (du * cut[0] + dv * cut[1]) - cut[2])
                worn = step(.33, .42, chips[s] * .55 + nick[s] * .45 + np.clip(-q, 0, .05) * 2.4)
                if color in ("light", "shade"):  # Repainted patch in the panel's own colour.
                    rgb[s] *= (1 + solid_(q) * worn * (.20 if color == "light" else -.24))[:, None]
                else:
                    ink(solid_(q) * worn, COLORS[color] * (1 + .25 * (cloud[s][:, None] - .5)), .95)
            elif kind == "hatch":
                w, h, r = rest
                q = np.hypot(np.maximum(abs(du) - w / 2 + r, 0), np.maximum(abs(dv) - h / 2 + r, 0)) + np.minimum(np.maximum(abs(du) - w / 2, abs(dv) - h / 2) + r, 0) - r
                groove(q)
                rgb[s] *= (1 + solid_(q) * rng.uniform(-.10, .08))[:, None]
                if min(w, h) > .2 * g:
                    screw(np.hypot(abs(du) - w / 2 + .05 * g, abs(dv) - h / 2 + .05 * g), .014)
            elif kind == "slots":
                n, w, h = rest
                pitch = w / n
                cell = np.mod(du + w / 2, pitch) - pitch / 2
                q = np.maximum(np.maximum(abs(cell) - pitch * .25, abs(dv) - h / 2), abs(du) - w / 2)
                k_ = solid_(q)
                height[s] -= k_ * .005
                np.maximum(line, k_, out=line)
            elif kind == "pores":  # Row of small dark pits along a blade.
                n, w, r = rest
                cell = np.clip(np.floor((du / w + .5) * n), 0, n - 1)
                q = np.hypot(du - ((cell + .5) / n - .5) * w, dv) - r * (1 - .09 * cell)
                k_ = solid_(q)
                height[s] -= k_ * .004
                np.maximum(line, k_, out=line)
            elif kind == "gills":  # Curved breathing slits, shorter towards the tip.
                n, w, h = rest
                bow = du - h * .9 * (1 - (2 * dv / h) ** 2)
                cell = np.clip(np.floor((bow / w + .5) * n), 0, n - 1)
                q = np.maximum(abs(bow - ((cell + .5) / n - .5) * w) - w / n * .20, abs(dv) - h / 2 * (1 - .55 * cell / n))
                k_ = solid_(q)
                height[s] -= k_ * .006
                np.maximum(line, k_, out=line)
            elif kind == "gland":  # Pale green light in a dark almond rim.
                w, h = rest
                q = (abs(du) / w * 2 + (abs(dv) / h * 2) ** 2 - 1) * h * .5
                ink(solid_(q - .35 * h), (.006, .008, .006), .95)
                glow[s] = np.maximum(glow[s], solid_(q)[:, None] * SPRING * .8)
            elif kind == "speckle":  # Drift of ivory freckles with dark hearts, as in a foxglove throat.
                w, h, r, n, *tone_ = rest
                for a_, b_, c_ in np.random.default_rng(i * 7 + n).random((n, 3)):
                    q = np.hypot((du - (a_ - .5) * w) * .62, dv - (b_ - .5) * h * (1 - .5 * a_)) - r * (.45 + .75 * c_)
                    ink(solid_(q), COLORS[tone_[0] if tone_ else "ivory"], .85)
                    ink(solid_(q + r * (.45 + .75 * c_) * .55), COLORS["night"], .85)
            elif kind == "mark":
                w, h, color = rest
                ink(solid_(box_distance(A, B, x, place(t), w, h)) * step(.28, .36, chips[s]), COLORS[color], .9)
            elif kind in ("flag", "banner"):
                w, h = rest
                if kind == "flag":  # Quartered service flag with a roundel.
                    quad = FLAG[(dv > 0).astype(int) + 2 * (du < 0).astype(int)]
                    r = np.hypot(du, dv) / min(w, h)
                    quad = np.where((r < .17)[:, None], FLAG[1], quad)
                    quad = np.where((r < .11)[:, None], FLAG[2], quad)
                else:  # Stars over a blue field at the rear, stripes ahead.
                    stripe = (np.floor((dv / h + .5) * 6).astype(int) % 2)[:, None]
                    quad = np.where(stripe == 0, FLAG[0], FLAG[1])
                    star = np.zeros(A.shape, dtype=bool)
                    for sx, sy, sr in ((-.30, 0, .20), (-.42, .32, .09), (-.25, .34, .09), (-.12, .24, .10), (-.10, -.32, .08)):
                        q, a = np.hypot(du - sx * w, dv - sy * h) / (sr * h), np.arctan2(dv - sy * h, du - sx * w)
                        wedge = abs(np.mod(a, tau / 5) - tau / 10) / (tau / 10)
                        star |= q < .40 + .60 * np.clip(wedge, 0, 1) ** 1.8
                    quad = np.where((du < 0)[:, None], np.where(star[:, None], FLAG[1], FLAG[2]), quad)
                ink(solid_(box_distance(A, B, x, place(t), w, h)) * step(.22, .32, chips[s] * .6 + nick[s] * .4), quad)
            elif kind == "screw":
                screw(np.hypot(du, dv), *(rest or (.02,)))
            elif kind == "print":
                # Two rows of illegible service print.
                w, h = rest
                cell = np.stack((np.floor(du / (.016 * g)), np.floor(dv / (h * .5)), np.full_like(du, i)), 1)
                q = np.maximum(box_distance(A, B, x, place(t), w, h), abs(np.mod(dv, h * .5) - h * .25) - h * .15)
                ink(solid_(q) * (noise(cell, 9) > .38), (.045, .047, .05), .85)
            elif kind == "text":
                h, text, *tone_ = rest
                n = part.frame.n
                up = np.array((0, 1., 0)) if abs(n[2]) > .45 else np.array((0, 0, 1.))
                right = unit_(np.cross(up, n))
                up = np.cross(n, right)
                spot = part.frame.o.copy()
                if part.kind == "sheet":
                    spot = body.on(x, t) * np.array((1, -1 if spot[1] < 0 else 1, 1))
                here = P[s] - spot.astype(np.float32)
                cover = (1 - step(-aa * .6, aa * .6, lettering(here @ right.astype(np.float32), here @ up.astype(np.float32), text, h))) * face
                ink(cover * step(.14, .22, chips[s]), INKS[tone_[0] if tone_ else "dark"])
            elif kind == "seat":
                w, h = rest
                # Padded back, headrest and harness of a seat seen from above, softly lit in amber.
                back = np.maximum(np.maximum(abs(du) - w * .5, abs(dv) - h * .5), (abs(du) / w + abs(dv) / h - .82) * min(w, h))
                head = np.maximum(abs(du + w * .68) - w * .12, abs(dv) - h * .27)
                seat = 1 - step(-.012, .018, np.minimum(back, head))
                quilt = step(.0, .012, abs(np.mod(du, .085) - .0425)) * step(.0, .012, abs(abs(dv) - h * .24))
                ink(seat, np.array((.085, .050, .020), dtype=np.float32) * (.45 + .55 * quilt)[:, None], .9)
                ink(1 - step(.004, .014, abs(back + .02)), (.20, .115, .035), .55)
            elif kind == "ember":
                # Instrument panel: dark shelf with a few rows of tiny amber lights.
                w, h = rest
                shelf = 1 - step(-.01, .012, box_distance(A, B, x, place(t), w, h))
                ink(shelf, (.030, .027, .022), .9)
                cell = np.stack((np.floor(du / .042), np.floor(dv / .034), np.full_like(du, 3.)), 1)
                dot = np.maximum(abs(np.mod(du, .042) - .021) - .011, abs(np.mod(dv, .034) - .017) - .005)
                lit = (1 - step(-aa * .5, aa, dot)) * shelf * (noise(cell, 31) > .74)
                glow[s] = np.maximum(glow[s], lit[:, None] * np.array((.34, .14, .02), dtype=np.float32))
            elif kind == "inlay":
                # Metal let into the stone between two hairline edges.
                paths, w, tone_ = rest
                w = max(w, 2.2 * px / part.density)
                dist, _ = segments_distance(A, B, [(p, q) for path in paths for p, q in zip(path, path[1:])], .15 * g + w)
                k_, metal_ = (1 - step(w * .5 - aa * .6, w * .5 + aa * .6, dist)) * face, FINISHES["inlay_" + tone_]
                lip = (1 - step(aa * .5, aa * 1.6, abs(dist - w * .5 - aa))) * face
                rgb[s] *= (1 - lip * .55)[:, None]
                ink(k_, np.array(metal_.rgb) * (.82 + .30 * cloud[s])[:, None])
                metal[s] += (metal_.metal - metal[s]) * k_
                rough[s] += (metal_.rough + .12 * fine[s] - .06 - rough[s]) * k_
                height[s] -= lip * .0025 * g - k_ * .0012 * g
            elif kind == "gem":
                # Small lit diamond in a metal setting.
                r, = rest
                r = max(r, 2.5 * px / part.density)
                q = abs(du) + abs(dv)
                ink((1 - step(r * 1.45, r * 1.45 + aa, q)) * face, FINISHES["inlay_silver"].rgb)
                lit = (1 - step(r - aa * .5, r + aa * .5, q)) * face
                ink(lit, (.16, .05, .18))
                glow[s] = np.maximum(glow[s], lit[:, None] * VIOLET)
            elif kind == "honed":
                # Duller field inside an inset outline.
                outline, tone_, dull = rest
                inside = solid_(-edge_distance(A, B, list(outline))[0])
                rgb[s] *= (1 + inside * tone_)[:, None]
                rough[s] += inside * dull
            elif kind == "hud":
                w, h = rest
                q = box_distance(A, B, x, place(t), w, h)
                frame_ = 1 - step(.004, .004 + aa * 1.3, abs(q))
                cell = np.stack((np.floor(du / .05), np.floor(dv / .035), np.zeros_like(du)), 1)
                glyph = (q < -.03) & (noise(cell, 23) > .60) & (abs(np.mod(dv, .035) - .0175) < .006)
                ink((q < 0).astype(np.float32), (.012, .060, .064), .6)
                glow[s] = np.maximum(glow[s], (np.maximum(frame_ * .8, glyph * .9))[:, None] * np.array((.03, .34, .33), dtype=np.float32))
        if part.mat in STONES:  # Ridges stay thin and crisp, and the mirror plane is no ridge.
            outer = [(p, q) for p, q in zip(loop, loop[1:] + loop[:1]) if max(abs(part.frame.at(*c)[1]) for c in (p, q)) > 1e-4]
            rim, _ = segments_distance(A, B, outer)
            edge[s] = np.where(face, 1 - step(.0, max(.005 * g, 1.2 * aa), rim - part.chamfer), .55)
        if part.mat == "glass":
            return
        lines = [((p[0], place(p[1])), (q[0], place(q[1]))) for path in style.get("seams", ()) for p, q in zip(path, path[1:])]
        if lines:
            dist, tip = segments_distance(A, B, lines, .12 * g)
            groove(dist)
            # Screws pair up across a seam close to each corner.
            screw(np.hypot(dist - .050 * g, tip - .065 * g), .015)
        groove(rim - .0, .004, .0)
        if style.get("rimline"):
            groove(rim - style["rimline"], .007, .002)
            screw(np.hypot(rim - style["rimline"] * .5, np.mod(A * .7 + B * .7, .34) - .17), .012)
        # Sparse stains, scratches and coloured ticks keep the calm areas believable.
        if grown:
            if lines:  # Pale growth ridge just beside each dark seam.
                rgb[s] *= (1 + .30 * (step(.006 * g, .014 * g, dist) * (1 - step(.018 * g, .050 * g, dist)) * face) - .20 * (1 - step(0, .012 * g, dist)))[:, None]
            rgb[s] *= (1 - line * .80)[:, None]
            rough[s] += line * .2 + (cloud[s] - .5) * .10
            return
        if hull:
            ga, gb = np.float32(.34 * g), np.float32(.26 * g)
            cell = np.stack((np.floor(A / ga), np.floor(B / gb), np.full_like(A, i)), 1)
            pick, jx, jy, tone = (noise(cell + .0, 300 + j) for j in range(4))
            du, dv = np.mod(A, ga) / g - .17 - (jx - .5) * .16, np.mod(B, gb) / g - .13 - (jy - .5) * .12
            tick = solid_(np.maximum(abs(du) - .008 - .022 * tone, abs(dv) - .006)) * (pick > .80) * (rim > .06)
            ink(tick, COLORS["dark"] if i % 2 else COLORS["shade"], .8)
            hole = solid_(np.maximum(abs(du) - .018, abs(dv) - .010)) * (pick < .10) * (rim > .06)
            np.maximum(line, hole * .9, out=line)
            stain = step(.60, .67, fine[s] * .45 + fbm(P[s] * np.array((1.2, 7., 7.), dtype=np.float32), 1., 211, 3).astype(np.float32) * .55)
            ink(stain * face, np.array(fin_rgb) * .45 if tones else (.24, .175, .105) if part.mat not in ("hull_amber", "hull_sand") else (.15, .070, .025), .32 if part.mat != "hull_amber" else .5)
            # A narrow grimy halo makes each seam readable from afar without widening the groove.
            if lines:
                rgb[s] *= (1 - (1 - step(0, .055 * g, dist)) * (.10 + .22 * cloud[s]))[:, None]
        rub_ = sheen * step(.47, .60, chips[s] * .5 + nick[s] * .5)
        rgb[s] *= (1 - line * .78)[:, None]
        ink(rub_ * (1 - line), BARE * .85, .55 if hull else .3)
        rough[s] += line * .15

    def mineral(i, s, part, rng):
        """Solid stone: clouds, veins and agate bands continue from facet to facet. Cut crystal catches the gap light."""
        dark_, pale, veins, bands, _ = (np.asarray(c, dtype=np.float32) for c in STONES[part.mat])
        g = max(1., px / part.density / .0046)
        p = P[s] / np.float32(g ** .8)
        warp, drift = fbm(p, .75, 701, 4), fbm(p + 31, 1.3, 733, 4)
        k = lambda m: m.astype(np.float32)[:, None]
        rgb[s] += (dark_ - rgb[s]) * k((1 - step(.30, .50, warp)) * .75)
        rgb[s] += (pale - rgb[s]) * k(step(.52, .78, warp) * .50 + step(.66, .74, drift) * .12)
        if bands:
            # Agate: uneven parallel layers, bent a little by the slow noise.
            broad_ = part.mat == "stone_agate"
            d = p @ np.array((.03, .80, .60) if broad_ else (.28, .22, .93), dtype=np.float32) * (1.1 if broad_ else 2.6) + (warp - .5) * (.5 if broad_ else 3.2)
            line_ = np.stack((d * 2.2, np.full_like(d, 3.), np.full_like(d, 9.)), 1)
            n1, n2 = noise(line_, 751), noise(line_ * np.array((4.3, 1, 1), dtype=np.float32), 757)
            layer = n1 * .65 + n2 * .35
            rgb[s] += (pale - rgb[s]) * k(step(.60 if part.mat == "stone_agate" else .58, .68 if part.mat == "stone_agate" else .66, layer) * bands * .72)
            rgb[s] += (dark_ - rgb[s]) * k((1 - step(.34, .42, layer)) * bands * .80)
        if veins:
            ridge = 1 - abs(2 * fbm(p + 77, .62, 769, 5) - 1)
            thread = 1 - abs(2 * fbm(p + 11, 1.9, 787, 4) - 1)
            net = np.maximum(step(.955, .99, ridge), step(.968, .992, thread) * .55) * step(.34, .60, drift)
            rgb[s] += (pale * 1.35 - rgb[s]) * k(net * veins)
            rgb[s] *= 1 - k(step(.90, .955, ridge) * (1 - net) * veins * .25)
        if part.mat == "stone_galena":  # Cleavage flashes: tiny squares of slightly different metal.
            n = abs(N[s]).argmax(1)
            q = np.stack([np.where(n == a_, 0, P[s, a_]) for a_ in range(3)], 1) / np.float32(.11 * g)
            fleck = noise(np.floor(q) + np.floor(q / 3.7) * 13, 797)
            rgb[s] *= 1 + (k(fleck) - .5) * .30
            rough[s] += (fleck - .5) * .16
        rough[s] += (drift - .5) * .14
        if part.kind in ("druse", "gem"):  # Each broken face takes its own tone.
            q = np.floor(N[s] * 9.5 + 40)
            tone_ = noise(q, 811) * .6 + noise(q[:, ::-1] + 5, 823) * .4
            rgb[s] += (pale - rgb[s]) * k(step(.55, .85, tone_) * .75)
            rgb[s] += (dark_ - rgb[s]) * k((1 - step(.15, .45, tone_)) * .65)
        if part.kind == "druse":
            rel = P[s] - part.frame.o.astype(np.float32)
            rim, _, _ = edge_distance(rel @ part.frame.u.astype(np.float32), rel @ part.frame.v.astype(np.float32), ccw_(part.outline))
            depth = step(0, 1, np.clip(rim, 0, None) / part.style["reach"])
            glow[s] = (VIOLET * k((.02 + .42 * depth ** 1.5) * (.45 + tone_ * .9))).astype(np.float32)
        elif part.kind == "gem" and part.mat.startswith("crystal"):  # Loose and sprouting prisms burn from inside.
            glow[s] = VIOLET * k(.06 + .30 * tone_)
        elif part.kind == "gem" and part.mat == "oz_lens":
            glow[s] = VIOLET * k(.05 + .55 * step(.50, .80, tone_) + .12 * cloud[s])

    def one(i):
        a, b = starts[i], starts[i + 1]
        if a == b:
            return
        s = slice(a, b)
        part, fin = parts[i], FINISHES[parts[i].mat]
        rng = np.random.default_rng(9173 + i * 31)
        tone = 1 + rng.uniform(-1, 1) * fin.vary
        tint = 1 + np.array((1, .2, -1.), dtype=np.float32) * rng.uniform(-.022, .022)
        rgb[s] = np.array(fin.rgb, dtype=np.float32) * tone * tint
        metal[s], rough[s], wear[s] = fin.metal, fin.rough + rng.uniform(-.05, .05) * min(1, fin.vary * 10), fin.wear
        density[s] = part.density
        hull = part.mat.startswith("hull")
        painted[s] = 1. if hull or part.mat in ("gun", "dark") else 0.
        if fin.glow:
            glow[s] = heart_fire(P[s] * np.float32(1.15 / part.style["heart"]), i) if "heart" in part.style else np.minimum(1, np.array(fin.rgb) * 1.0)
            if part.mat == "oz_drive":  # Facets of the burning crystals stay readable.
                glow[s] *= (.28 + .72 * step(.25, .75, noise(np.floor(N[s] * 7.5 + 40), 839)))[:, None]
            rgb[s] = np.array(fin.rgb) * .25 if not part.mat.startswith("oz_") else (.20, .07, .23)
        if part.mat in STONES:
            mineral(i, s, part, rng)
        aa = px / part.density * .75
        if "heat" in part.style:
            exit_x, span = part.style["heat"]
            heat[s] = (exit_x + span - P[s, 0]) / span
        if part.frame is not None and ({"seams", "decals"} & set(part.style) or part.kind == "sheet"):
            engrave(i, s, part, rng, aa)
            return
        if "veins" in part.style:  # Curved crystal glows in veins.
            lit = .30 + .70 * step(.40, .62, cloud[s] * .6 + broad[s] * .4)
            rgb[s] += np.array(part.style["veins"], dtype=np.float32) * .25
            glow[s] = np.array(part.style["veins"], dtype=np.float32) * lit[:, None]
            return
        if part.frame is None or part.kind != "plate":
            return
        rel = P[s] - part.frame.o.astype(np.float32)
        u, v = rel @ part.frame.u.astype(np.float32), rel @ part.frame.v.astype(np.float32)
        tall = rel @ part.frame.n.astype(np.float32)
        outline = part.outline
        face = (N[s] @ part.frame.n.astype(np.float32)) > .85
        d, along, length = edge_distance(u, v, outline)
        edge[s] = np.where(face, 1 - step(.0, min(.022, min(part.height, .2) * .4), d - part.chamfer), step(part.height - part.chamfer - .022, part.height - part.chamfer, tall)) * (1 if min(part.height, .1) > .012 else .4)
        us, vs = [p[0] for p in outline], [p[1] for p in outline]
        w, h = max(us) - min(us), max(vs) - min(vs)
        if part.style.get("pane"):
            # Dim instrument glow low behind the glass.
            z = P[s, 2]
            z = (z - z.min()) / max(1e-3, z.max() - z.min())
            rgb[s] += np.array((.010, .024, .030), dtype=np.float32) * ((1 - z) ** 2 * (.5 + cloud[s]))[:, None]
            gu, gv = u / .052, v / .040
            cell = np.stack((np.floor(gu), np.floor(gv), np.full_like(gu, i)), 1) + .5
            lit = (noise(cell, 77) > .66) & (abs(gu - np.floor(gu) - .5) < .30) & (abs(gv - np.floor(gv) - .5) < .24) & face
            band = (z < .42) & (d > .05) & (cloud[s] > .47)
            hue = noise(cell, 91)[:, None]
            glow[s] = np.where((lit & band)[:, None], np.where(hue < .6, (.05, .42, .30), (.50, .22, .04)), glow[s])
            return
        ink = np.zeros(b - a, dtype=np.float32)
        line = np.zeros(b - a, dtype=np.float32)

        def groove(dist, width=.009, depth=.0035):
            k = 1 - step(width * .5 - aa * .5, width * .5 + aa, abs(dist))
            np.maximum(line, k, out=line)
            height[s] -= k * depth * face

        def rivets(dist, pos, span, spacing, r=.0125):
            n = np.maximum(1, np.rint(span / spacing))
            pitch = span / n
            t = (np.mod(pos, pitch) - pitch / 2)
            q = np.hypot(t, dist)
            dome = 1 - step(r - aa * .4, r + aa * .8, q)
            height[s] += dome * .0035 * face
            ring = (1 - step(r + aa, r + aa * 2.4, q)) * (1 - dome)
            np.maximum(line, ring * .55, out=line)
        if part.style.get("flag"):
            # Quartered service flag, worn back to the plate at its edges.
            n = part.frame.n
            up = np.array((1., 0, 0)) if abs(n[2]) > .7 else np.array((0, 0, 1.))
            right = np.cross(up, n)
            fx, fy = rel @ right.astype(np.float32), rel @ up.astype(np.float32)
            quad = FLAG[(fx > 0).astype(int) + 2 * (fy < 0).astype(int)]
            roundel = np.hypot(fx, fy) / min(w, h)
            quad = np.where((roundel < .17)[:, None], FLAG[1], quad)
            quad = np.where((roundel < .11)[:, None], FLAG[2], quad)
            cover = (1 - step(-aa * .6, aa * .6, box_distance(u, v, 0, 0, w - .06, h - .06))) * face * step(.24, .34, chips[s] * .6 + nick[s] * .4)
            rgb[s] = rgb[s] * (1 - cover[:, None]) + quad * tone * cover[:, None]
            return
        if text := part.style.get("text"):
            n = part.frame.n
            up = np.array((0, 1., 0)) if abs(n[2]) > .7 else np.array((0, 0, 1.))
            right = np.cross(up, n)
            size_ = min(h * .58, w * .9 / (len(text) * .95))
            cover = 1 - step(-aa * .6, aa * .6, lettering(rel @ right.astype(np.float32), rel @ up.astype(np.float32), text, size_))
            cover *= face * step(.30, .40, chips[s] + .12)
            rgb[s] = rgb[s] * (1 - cover[:, None]) + np.array(INKS[part.style["ink"]], dtype=np.float32) * cover[:, None]
            groove(d - .035, .007, .0015)
            return
        if part.name.split("_")[1] in ("Bolt", "Louvre", "Fin") or min(w, h) < .2 or not (hull or part.mat in ("gun", "dark")):
            return
        # Secondary detail scales with plate size. Lower-level marks stay sparse to keep armour calm.
        small = min(w, h)
        roll = rng.random(6)
        if part.style.get("hatch"):
            groove(d - .05, .008, .002)
        elif roll[0] < .50 and small > .3:
            rivets(d - .042, along, length, rng.choice((.11, .15, .2)))
        elif roll[0] < .72:
            rivets(d - .05, along, length, 9., .017)
        if roll[1] < .28 and small > .45:
            groove(d - .088, .008, .0025)
        elif roll[1] < .42 and w > .7 and small > .4:
            # Staggered joint: two parallel seams linked by a short step.
            k, j = rng.uniform(.3, .45), rng.uniform(.55, .7)
            a_, b_ = min(vs) + h * k, min(vs) + h * j
            turn = min(us) + w * rng.uniform(.3, .7)
            safe = d > .02
            groove(np.where(safe & (u < turn), v - a_, 1.), .008, .003)
            groove(np.where(safe & (u > turn), v - b_, 1.), .008, .003)
            groove(np.where(safe & (v > a_) & (v < b_), u - turn, 1.), .008, .003)
        elif roll[1] < .56 and small > .35:
            # Row of recessed cooling slots.
            count_ = int(rng.integers(3, 6))
            cu, cv = min(us) + w * rng.uniform(.35, .65), min(vs) + h * rng.uniform(.4, .6)
            for j in range(count_):
                q = box_distance(u, v, cu + (j - (count_ - 1) / 2) * .06, cv, .022, min(.2, h * .35))
                k = (1 - step(-aa * .6, aa * .6, q)) * face * (d > .06)
                height[s] -= k * .005
                np.maximum(line, k, out=line)
        elif roll[1] < .74 and small > .4:
            cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
            bw, bh = min(.55, w * rng.uniform(.22, .6)), min(.45, h * rng.uniform(.2, .45))
            cu, cv = cu + rng.choice((-1, 1)) * rng.uniform(.1, .2) * w, cv + rng.choice((-1, 1)) * rng.uniform(.06, .2) * h
            q = box_distance(u, v, cu, cv, bw, bh)
            safe = d > .07
            groove(np.where(safe, q, 1.), .010, .0035)
            inside = (1 - step(-aa, aa, q)) * safe * face
            rgb[s] *= (1 + inside * rng.uniform(-.16, .10))[:, None]
            q2 = np.maximum(abs(abs(u - cu) - bw / 2 + .035), abs(abs(v - cv) - bh / 2 + .035))
            height[s] += (1 - step(.011, .011 + aa, q2)) * .003 * face * safe
        if roll[2] < .3 and max(w, h) > .8:
            k = rng.uniform(.3, .7)
            groove(np.where(d > .01, u - (min(us) + w * k) if w > h else v - (min(vs) + h * k), 1.), .008, .003)
        if roll[3] < .10 and hull and small > .35:
            # Short service stencil: a coloured key square and two lines of fine print.
            cu, cv = min(us) + w * rng.uniform(.25, .6), min(vs) + h * rng.uniform(.25, .6)
            key = box_distance(u, v, cu, cv, .05, .05)
            rows = np.minimum(box_distance(u, v, cu + .13, cv + .014, .16, .012), box_distance(u, v, cu + .11, cv - .014, .12, .012))
            k = (1 - step(-aa * .5, aa * .5, key)) * face
            rgb[s] = rgb[s] * (1 - k[:, None]) + SOLAR * k[:, None]
            ink = (1 - step(-aa * .5, aa * .5, rows)) * face * .8
            rgb[s] *= (1 - ink * .8)[:, None]
        rgb[s] *= (1 - line * face * .62)[:, None]
        rough[s] += line * face * .15

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(one, range(len(parts))))
    log("Plate detail painted")

    mats = np.array([p.mat for p in parts])[ids]
    names = np.array([p.name for p in parts])[ids]
    hull = np.char.startswith(mats, "hull")
    yb = abs(P[:, 1])
    # Service colours from the ship's own livery.
    for prefix, xs, ys, zs, color in livery.get("bands", ()):
        mask = hull & np.char.startswith(names, prefix)
        for values, (lo, hi) in ((P[:, 0], xs), (yb, ys), (P[:, 2], zs)):
            mask &= (values > lo) & (values < hi)
        k = (mask * step(.30, .37, chips * .5 + nick * .5) * .95)[:, None].astype(np.float32)
        rgb = rgb * (1 - k) + COLORS[color] * k

    # Exposed metal on convex edges. Plates use their outline, everything else the rounded normal.
    bent = step(.10, .45, np.hypot(bend[:, 0], bend[:, 1]))
    convex = np.maximum(edge, bent * step(.55, .85, crevice))
    rub = convex * step(.56, .70, chips * .35 + nick * .65 + convex * .06) * wear
    pits = step(.70, .76, chips * .5 + nick * .5) * painted * hull * .55 * ~np.isin(mats, list(GROWN))
    bare = np.clip(np.maximum(rub, pits), 0, 1) * painted
    halo = convex * .10 * painted * wear
    rgb *= (1 + halo)[:, None]
    rgb = rgb * (1 - bare[:, None]) + BARE * (.8 + .3 * fine[:, None]) * bare[:, None]
    metal = metal * (1 - bare) + .72 * bare
    rough = rough * (1 - bare) + .38 * bare

    # Ozuun stone wears to pale polished ridges and hardly takes dirt.
    gems = np.isin(mats, list(STONES))
    if gems.any():
        ridges = np.zeros((count, 3), dtype=np.float32)
        for name in set(mats[gems]):
            ridges[mats == name] = STONES[name][4]
        k = (gems * convex * (.22 + .58 * step(.40, .62, chips * .5 + nick * .5)))[:, None].astype(np.float32)
        rgb = rgb * (1 - k) + ridges * k

    # Weather: broad fading, run-off streaks, packed grime in crevices, then soot by the hot ends.
    clean = np.isin(mats, ("glass", "chrome")) | np.char.startswith(mats, "lamp") | np.isin(mats, ("laser", "drive_glow"))
    dirty = (~clean).astype(np.float32)
    dirty[gems | np.char.startswith(mats, "inlay")] = .30
    dirty[np.char.startswith(mats, "oz_")] = 0.
    rgb *= (1 + dirty * ((broad - .5) * .26 + (cloud - .5) * .22 + (grain - .5) * .07))[:, None]
    runs = step(.54, .80, streak) * (.35 + .65 * step(.35, .65, broad)) * dirty * np.where(hull, 1., .4) * livery.get("dust", 1.)
    rgb = rgb * (1 - .42 * runs[:, None]) + DUST * .30 * runs[:, None]
    grime = np.clip((1 - crevice) * 1.35 - .12 + (cloud - .5) * .35, 0, 1) * step(.0, .25, 1 - crevice) * dirty
    rgb = rgb * (1 - .72 * grime[:, None]) + SOOT * .55 * grime[:, None]
    if livery.get("rust"):
        # Oxide bleeds out of seams and runs with the grain of the streaks.
        bleed = np.clip(step(.02, .5, 1 - crevice) * .7 + edge * .5 + step(.60, .78, streak) * .5, 0, 1)
        bleed *= step(.50, .68, cloud * .6 + chips * .4) * hull * (livery["rust"] * .8)
        rgb = rgb * (1 - bleed[:, None]) + RUST * (.7 + .6 * fine[:, None]) * bleed[:, None]
        rough += bleed * .2
        metal *= 1 - bleed * .7
    metal *= 1 - .6 * np.maximum(grime, runs * .5)
    hot = np.zeros(count, dtype=np.float32)
    for start, full, least, strength, bias in livery.get("soot", ()):
        zone = (yb > least) & ((P[:, 0] < start) if full < start else (P[:, 0] > start))
        hot[zone] = np.maximum(hot[zone], step(0, 1, (P[zone, 0] - start) / (full - start)) * step(.25, .72, cloud[zone] + bias) * strength)
    hot *= dirty
    rgb = rgb * (1 - .75 * hot[:, None]) + SOOT * hot[:, None] * .5
    # Heat tint on nozzle metal, straw through violet to blue toward the exit.
    nozzle = mats == "nozzle"
    t = np.clip(heat[nozzle] + (fine[nozzle] - .5) * .25, 0, 1)[:, None]
    straw, violet, blue = (np.array(c, dtype=np.float32) for c in ((.23, .135, .055), (.13, .060, .085), (.055, .068, .10)))
    temper = np.where(t < .5, straw * (1 - t * 2) + violet * t * 2, violet * (2 - t * 2) + blue * (t * 2 - 1))
    rgb[nozzle] = rgb[nozzle] * .45 + temper * .55
    rough += dirty * ((cloud - .5) * .22 + (fine - .5) * .12 + grime * .22 + runs * .16 + hot * .2)
    if livery.get("spill"):
        glow = np.minimum(1, glow + spill_light(livery, P, N, ao) * ~np.char.endswith(mats, "_glow")[:, None] * (.45 + 3. * rgb))
    smudge = (mats == "glass")
    rough[smudge] += step(.5, .8, cloud[smudge]) * .10

    def canvas(values, fill=0.):
        out = np.full((size * size,) + values.shape[1:], fill, dtype=np.float32)
        out[where] = values
        return out.reshape((size, size) + values.shape[1:])
    solid = ids_img > 0
    # Height to tangent slope, ignoring steps between neighbouring islands.
    hmap, rho = canvas(height), canvas(density * scale)
    slope = []
    for axis in (1, 0):
        fwd, back = np.roll(hmap, -1, axis), np.roll(hmap, 1, axis)
        same_f = np.roll(ids_img, -1, axis) == ids_img
        same_b = np.roll(ids_img, 1, axis) == ids_img
        rise = np.where(same_f, fwd - hmap, 0) + np.where(same_b, hmap - back, 0)
        slope.append(rise / np.maximum(1, same_f.astype(np.int8) + same_b) * rho)
    flat = canvas(bend, 0.)
    flat[~solid] = (0, 0, 1)
    z = np.maximum(flat[..., 2], .25)
    n = np.stack((flat[..., 0] / z - slope[0], flat[..., 1] / z - slope[1], np.ones_like(z)), -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    shade = np.clip(ao ** .9 * (.45 + .55 * crevice), .04, 1)
    orm = np.stack((shade, np.clip(rough, .05, .96), np.clip(metal, 0, 1)), 1)
    srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
    rgb = np.clip(rgb, .004, .85)
    out = {"BaseColor": fill(canvas(rgb), solid), "ORM": fill(canvas(orm), solid),
           "Normal": fill(n * .5 + .5, solid), "Emissive": canvas(glow)}
    # Buried faces share one swatch. Keep it dark and unlit in case one shows.
    hx, hy = (int(v) for v in spots["hidden"][:2])
    buried = ((.060, .024, .074), (.020, .004, .034)) if any(p.mat in STONES for p in parts) else ((.03, .031, .034), (0, 0, 0))
    for name, value in (("BaseColor", buried[0]), ("Emissive", buried[1]), ("ORM", (.5, .7, .3)), ("Normal", (.5, .5, 1))):
        out[name][max(0, hy - 3):hy + 6, max(0, hx - 3):hx + 6] = value
    for name in ("BaseColor", "Emissive"):
        out[name] = srgb(out[name])
    log("Maps composed")
    return {k: np.clip(v, 0, 1).astype(np.float32) for k, v in out.items()}


def fill(img, solid):
    """Push-pull fill of unused texels so mipmaps never bleed a background colour."""
    levels = [(img * solid[..., None], solid.astype(np.float32))]
    while levels[-1][1].shape[0] > 4:
        c, w = levels[-1]
        half = lambda a: a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]
        c, w = half(c), half(w)
        k = np.maximum(w, 1e-6)
        levels.append((c / k[..., None] * (w > 0)[..., None], (w > 0).astype(np.float32)))
    c, w = levels[-1]
    c = np.where(w[..., None] > 0, c, c.sum((0, 1)) / max(1, w.sum()))
    for fc, fw in levels[-2::-1]:
        up = c.repeat(2, 0).repeat(2, 1)
        c = np.where(fw[..., None] > 0, fc, up)
    return c
