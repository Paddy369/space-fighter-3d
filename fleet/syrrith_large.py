"""Stand-ins for the large Syrrith ships, drawn with the blades of `fleet/syrrith.py`."""

from math import cos, radians, sin

from .geometry import spindle
from .syrrith import blade, heart, slit, thorn_gun


def ray(b, r, z=0.):
    """Point at the plan angle `b`, 0 at the bow and 90 to port."""
    return r * cos(radians(b)), r * sin(radians(b)), z


def petal(s, name, mat, b, r0, r1, w, z0, z1, h, sweep=0.):
    """Pointed blade that runs outward at the plan angle `b` and drifts toward the stern."""
    blade(s, name, mat, [(*ray(b + sweep * t * t, r0 + (r1 - r0) * t, z0 + (z1 - z0) * t * t), w * k, h * k) for t, k in ((0, .5), (.3, .95), (.5, 1), (.75, .66), (1, .02))])


def willow(s):
    heart(s, 4., 9., 2., z=.7)
    with s.pair():
        blade(s, "Leaf/Main", "Emerald", [(-16, 4, .4, .8, .4), (-4, 7.2, .6, 3.2, .9), (10, 6.5, .6, 3., .9), (22, 3.4, .2, 1.6, .5), (31, .6, -.3, .1, .1)])
        blade(s, "Leaf/Under", "Night", [(-14, 5, -1.6, .8, .3), (0, 9.5, -1.8, 2.6, .5), (16, 7, -1.5, 1.8, .4), (25, 3.5, -1.2, .1, .1)])
        for i, (y, mat) in enumerate(((3, "Jade"), (7, "Emerald"), (12, "Night"))):
            blade(s, f"Frond/Blade_{i}", mat, [(-6 - i, 4 + i, .4, .7, .3), (-16, 3.5 + .6 * y, .8, .9, .3), (-31 + 3 * i, y, .3, .05, .05)])
        for x in (1., 10.):
            blade(s, f"Heart/Rib_{int(x)}", "Rib", [(6.5, 1.8, .7, .2, .2), (x, 4.6, 1., .2, .2)])
        slit(s, "Inner", -12.6, 3.4, -.7, 1.1, .3)
        slit(s, "Wing", -11.6, 7.2, -.9, 1.2, .3)
        thorn_gun(s, "Pod", 19.5, 9.4, -.5, 8., .35)
        s.hulls.append(spindle([(-16, 3., 1.4), (4, 3.6, 2.), (30, .8, .6)], 6.5, 0, n=8))


def yew(s):
    heart(s, -5., 1., 2.3, z=.5)
    blade(s, "Spine/Needle", "Rib", [(0, 0, .2, .9, .9), (14, 0, .2, .6, .6), (27, 0, .1, .3, .3)])
    thorn_gun(s, "Spine", 29., 0, .1, 4., .35)
    blade(s, "Spine/Crest", "Ivory", [(24, 0, 2.5, .2, .1), (30, 0, 2.9, 1.3, .4), (40, 0, .9, .1, .1)])
    blade(s, "Shaft/Core", "Night", [(-38, 0, 0, 1., .7), (-22, 0, .2, 2.4, 1.8), (-5, 0, .4, 1.4, 1.4)])
    blade(s, "Shaft/Fin", "Emerald", [(-11, 0, 2., .2, .6), (-26, 0, 7., .3, 1.8), (-42, 0, 9.2, .05, .1)])
    slit(s, "Main", -39.5, 0, 0, 1.7, .33)
    with s.pair():
        blade(s, "Sabre/Main", "Emerald", [(-10, 2.4, 0, .9, .4), (1, 7.2, .6, 2.6, .9), (13, 8, .8, 2.4, .9), (28, 5.1, .4, 1.3, .5), (42, .95, -.5, .1, .1)])
        blade(s, "Sabre/Under", "Night", [(-12, 3.4, -2, .9, .3), (6, 9, -1.6, 2.4, .5), (22, 7, -1.6, 1.6, .4), (35, 3, -2, .1, .1)])
        for x in (5, 13, 21):
            blade(s, f"Spine/Rib_{x}", "Rib", [(x - .5, .6, .2, .2, .2), (x, 7., .4, .2, .2)])
        blade(s, "Sabre/Strut", "Rib", [(-3, 6.5, .2, .3, .3), (0, 9.4, -1.6, .3, .3), (5, 11.6, 2.6, .3, .3)])
        for i in range(6):
            x, L = -5 - i * 4.4, 20 - i * 1.9
            blade(s, f"Shaft/Needle_{i}", ("Jade", "Emerald")[i % 2], [(x, 1.5, .4, .4, .3), (x - .35 * L, 1.5 + .36 * L, .6, 1.2, .3), (x - .72 * L, 1.5 + .68 * L, .5, .05, .05)])
        slit(s, "Wing", -36.5, 3.4, -.1, 1.25, .25)
        thorn_gun(s, "Battery", 14.5, 11.6, 2.9, 13., .42)
        s.hulls.append(spindle([(-9, 2., 1.5), (10, 3., 2.), (41, .6, .6)], 6.5, 0, n=8))
    s.hulls.append(spindle([(-39, 2., 1.5), (-22, 4., 3.), (-5, 2.5, 2.)], n=8))


def hemlock(s):
    for i, (x, z) in enumerate(((-28, 2.6), (-1, 3.9), (26, 5.2))):
        r = 3.9 - .45 * i
        s.put(f"Heart/Fire_{i}", "Spring", spindle([(x - 1.2 * r, .1, .1), (x - .2 * r, r, r), (x + .5 * r, .75 * r, .75 * r), (x + 1.2 * r, .1, .1)], 0, z, n=14 if s.fine else 7))
    blade(s, "Bow/Crest", "Ivory", [(33, 0, 5.6, .2, .1), (43, 0, 6.5, 2.6, .8), (57, 0, .9, .1, .1)])
    with s.pair():
        for i, (row, w, z, mat) in enumerate((([(-37, 6), (-41, 20), (-33, 35), (-12, 44), (15, 43)], 7.4, -3, "Emerald"), ([(-10, 6.5), (-10, 19), (1, 30), (21, 35), (43, 31)], 6.6, .5, "Jade"), ([(17, 5.5), (19, 14), (29, 21), (43, 22), (59, 15)], 5., 4.5, "Emerald"))):
            widths = (.45, .9, 1., .6, .02)
            blade(s, f"Scythe/Main_{i}", mat, [(x, y, z + d, w * k, .2 * w * k) for (x, y), k, d in zip(row, widths, (1.5, 3.6, 2.8, .6, -2.2))])
            blade(s, f"Scythe/Under_{i}", "Night", [(x - 6, y + 2.5, z + d - 3.6, w * k, .12 * w * k) for (x, y), k, d in zip(row, widths, (1.5, 3.6, 2.8, .6, -2.2))], detail=True)
        blade(s, "Spine/Rail", "Ivory", [(-50, 2.8, 1, 1.2, .7), (-28, 8.6, 2.6, 2., .9), (-14.5, 5, 3, 2., .9), (-1, 8.2, 3.3, 2., .9), (12.5, 4.6, 4, 1.9, .8), (26, 6.8, 4.6, 1.8, .8), (54, .9, .8, .1, .1)])
        for i, (x, z) in enumerate(((-28, 2.6), (-1, 3.9), (26, 5.2))):
            blade(s, f"Spine/Rib_{i}", "Rib", [(x, 3., z, .4, .4), (x, 7.5, z, .4, .4)])
        blade(s, "Stern/Tail", "Jade", [(-38, 8.9, 3.2, .3, .2), (-47, 9.2, 5, 1.9, .5), (-59, 10.2, 3.6, .1, .1)])
        blade(s, "Stern/Hood", "Night", [(-49, 5.4, -1.6, 2., .8), (-40, 5.4, -.6, 2.6, 1.2), (-30, 6., 1., .5, .4)])
        blade(s, "Stern/Hood_Side", "Night", [(-46.5, 12.4, -2.2, 2., .8), (-37, 11., -.8, 2.2, 1.)])
        slit(s, "Core", -49.3, 5.4, -1.6, 2.3, .48)
        slit(s, "Side", -46.8, 12.4, -2.2, 2.1, .48)
        for label, x, y, z in (("Aft", -20.6, 28.3, -3.9), ("Mid", 11.2, 23.5, -1.5), ("Fore", 38.6, 16.1, 7.1)):
            thorn_gun(s, label, x, y, z, 11., .5)
        s.hulls.append(spindle([(-46, 2., 2.), (-35, 11., 5.), (12, 4., 3.)], 32, 0, n=8))
        s.hulls.append(spindle([(-12, 2., 2.), (10, 10., 4.), (42, 3., 2.)], 24, 1, n=8))
    s.hulls.append(spindle([(-51, 8, 4), (26, 9, 6), (56, 2, 2)], 0, 3, n=8))


def lotus(s):
    s.put("Heart/Fire", "Spring", spindle([(-8, .2, .2), (-2, 8, 9), (3, 7, 8), (8, .2, .2)], 0, 4, n=16 if s.fine else 8))
    blade(s, "Bow/Crest", "Ivory", [(33, 0, 12.5, .3, .2), (50, 0, 9, 3.6, 1.), (75, 0, -2.5, .1, .1)])
    slit(s, "Core", -59.6, 0, -5, 4.2, .75)
    blade(s, "Stern/Hood", "Jade", [(-59, 0, -4.6, 3.6, 1.6), (-44, 0, -3.4, 4.5, 2.4), (-24, 0, -2, 1., .8)])
    with s.pair():
        for i, (b, r1, sweep) in enumerate(((17, 78, 4), (52, 73, 8), (86, 68, 10), (119, 71, 8), (151, 82.4, 4))):
            petal(s, f"Petal/Main_{i}", ("Emerald", "Jade")[i % 2], b, 24, r1, 10.9, -3.5, -3.5, 1.3, sweep)
            petal(s, f"Petal/Under_{i}", "Night", b, 24, .95 * r1, 12., -8, -12, .8, sweep)
            blade(s, f"Petal/Strut_{i}", "Rib", [(*ray(b, 29, -10), .6, .6), (*ray(b, 35, -3), .6, .6)])
        for i, b in enumerate((34.5, 69, 103, 135)):
            petal(s, f"Crown/Petal_{i}", ("Jade", "Ivory")[i % 2], b, 23, 47, 7., 1, 25, 1.6, 6)
            x, y, _ = ray(b + 3, 1)
            blade(s, f"Bay/Floor_{i}", "Rib", [(x * r, y * r, -6.5, w, .5) for r, w in ((24, 3.5), (44, 4), (62, 2))])
        for i in range(0, 9, 1 if s.fine else 2):
            blade(s, f"Heart/Rib_{i}", "Rib", [(*ray(10 + 20 * i, 26, -3), .7, .7), (*ray(10 + 20 * i, 17, 8), .6, .6), (*ray(10 + 20 * i, 7, 4), .5, .5)])
        slit(s, "Wing", -55.7, 10.6, -5.4, 3.3, .75)
        blade(s, "Stern/Hood_Wing", "Night", [(-55, 10.6, -5, 3., 1.6), (-42, 10, -3.6, 3.4, 2.), (-24, 9, -2, 1., .8)])
        for label, b in (("Fore", 72), ("Aft", 106)):
            s.mount(f"Bay_{label}", ray(b, 60, -2.5), 90)
        s.hulls.append(spindle([(-76, 2, 2), (-45, 12, 6), (-20, 10, 6)], 30, -3, n=8))
        s.hulls.append(spindle([(-20, 6, 6), (8, 16, 8), (30, 10, 6)], 44, -3, n=8))
        s.hulls.append(spindle([(20, 8, 6), (50, 11, 6), (74, 2, 2)], 20, -3, n=8))


def banyan(s):
    s.put("Heart/Fire", "Spring", spindle([(-11, .3, .3), (-3, 11, 14), (4, 10, 12), (11, .3, .3)], 0, 9, n=16 if s.fine else 8))
    blade(s, "Bow/Crest", "Ivory", [(44, 0, 1, .5, .3), (62, 0, 4, 4.4, 1.4), (92, 0, -6, .2, .2)])
    slit(s, "Core", -55.4, 0, -9, 5.5, .95)
    blade(s, "Stern/Hood", "Jade", [(-55, 0, -8.5, 4.6, 2.), (-42, 0, -7.5, 6, 3.), (-30, 0, -8, 3., 2.)])
    with s.pair():
        for i in range(4):
            b = 22.5 + 45 * i
            blade(s, f"Trunk/Main_{i}", ("Emerald", "Night")[i % 2], [(*ray(b, r, z), w, w) for r, z, w in ((39, -16, 4), (30, 2, 5), (27, 20, 3.6), (32, 42, 3.4), (53, 60, .2))])
            for side in (1, -1):
                blade(s, f"Trunk/Bough_{i}{'ab'[side < 0]}", "Jade", [(*ray(b + side * a, r, z), w, .3 * w) for a, r, z, w in ((6, 29, 24, 1.2), (14, 36, 44, 3.), (21, 52, 51, 2.8), (21, 68, 52, .2))])
        for b, r1 in ((0, 95), (45, 88), (90, 84), (135, 88)):
            (ex, ey, _), (sx, sy, _) = ray(b, 1), ray(b + 90, 1)
            for side in (1,) if b == 0 else (1, -1):
                row = [(ex * r + sx * side * d, ey * r + sy * side * d, z, w, .3 * w) for r, d, z, w in ((34, 7, -7, 3.2), (50, 12.5, -4, 5), (70, 9.5, -4, 3.5), (r1, .8, -9, .2))]
                blade(s, f"Arm/Main_{b}{'ab'[side < 0]}", "Emerald" if b % 90 else "Jade", row)
                blade(s, f"Arm/Under_{b}{'ab'[side < 0]}", "Night", [(x, y, z - 3.6, w, h) for x, y, z, w, h in row], detail=True)
        for i, L in enumerate((64, 46, 58, 40, 62, 44, 58, 46, 66)):
            b, r = 8 + 20.5 * i, 32 if i % 2 else 24
            blade(s, f"Root/Root_{i}", ("Jade", "Night", "Emerald")[i % 3], [(*ray(b, r, -9), 2.4, 2.4), (*ray(b, r + 5, -13 - .28 * L), 2., 2.), (*ray(b + 9, .45 * r, -13 - L), .1, .1)], detail=i % 2 == 1)
            blade(s, f"Heart/Rib_{i}", "Rib", [(*ray(b, 36, -9), 1., 1.), (*ray(b, 25, 2), .8, .8), (*ray(b, 11, 8), .7, .7)])
        blade(s, "Stern/Tail", "Emerald", [(-34, 8, -4, 2., .8), (-56, 9, 3.5, 4.8, 1.3), (-95, 8.4, 1, .2, .2)])
        blade(s, "Stern/Hood_Wing", "Night", [(-51, 14.5, -8.5, 3.4, 2.), (-40, 14.5, -7.5, 4.2, 3.), (-28, 14, -8, 2., 2.)])
        slit(s, "Wing", -51.6, 14.5, -9, 4., .95)
        thorn_gun(s, "Mandible", 66.4, 21.5, -5, 19., .85)
        thorn_gun(s, "Crown", 54.4, 15.5, 34, 19., .85)
        blade(s, "Gun/Wing_Spine", "Rib", [(21.5, 47, -5, .7, .7), (21.5, 66, -5, .3, .3)])
        s.mount("Weapon_Wing", (21.5, 67.1, -5), 90)
        s.hulls.append(spindle([(-52, 10, 6), (0, 16, 6), (54, 10, 6)], 48, -7, n=8))
        s.hulls.append(spindle([(-33, 6, 30), (33, 6, 30)], 20, 20, n=8))
    s.hulls.append(spindle([(40, 14, 5), (94, 2, 2)], 0, -6, n=8))
