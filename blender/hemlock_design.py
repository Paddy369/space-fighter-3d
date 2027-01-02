"""Syrrith Hemlock: a battleship of three pairs of scythes that step forward along twin spines, with three hearts between them."""

from hardsurface import vec
from syrrith_large import UP, LargeKit

# Root to tip, half width, height and finishes of each scythe, aft to fore.
SCYTHES = ((((-37, 6), (-41, 20), (-33, 35), (-12, 44), (15, 43)), 7.4, -3., "hull_lacquer", "hull_olivine", "hull_gem"),
           (((-10, 6.5), (-10, 19), (1, 30), (21, 35), (43, 31)), 6.6, .5, "hull_lacquer", "hull_gem", "hull_gem"),
           (((17, 5.5), (19, 14), (29, 21), (43, 22), (58.9, 15)), 5.0, 4.5, "hull_gem", "hull_lacquer", "hull_olivine"))
HEARTS = ((-28, 0, 2.6), (-1, 0, 3.9), (26, 0, 5.2))
RAIL = [(-50, 2.8, 1), (-36, 8.2, 2), (-28, 8.6, 2.6), (-14.5, 5.0, 3), (-1, 8.2, 3.3), (12.5, 4.6, 4), (26, 6.8, 4.6), (40, 3.4, 4.2), (54, .9, .8)]


def scythes(k):
    for i, (pts, w, z, main, cape, bar) in enumerate(SCYTHES):
        k.prefix = f"Scythe{'ABC'[i]}_"
        P = [(*p, z + dz) for p, dz in zip(pts, (1.5, 3.6, 2.8, .6, -2.2))]
        keys = [(0, w * .45, w * .40), (.2, w * .98, w * .78), (.48, w * 1.02, w * .72), (.78, w * .62, w * .42), (1, .12, .12)]
        tip = P[-1]
        low = k.leaf([(x - 6, y + 2.5, h - 3.6) for x, y, h in P[:-1]] + [(tip[0] - 11, tip[1] + 4, z - 4)], keys, "hull_onyx", (0, .2, 1), .22, size=(7., 2.), chevron=3.6, lit=2, edge="hull_bone", rim=.02, bend=12.15, name="Under")
        top = k.leaf(P, keys, main, (0, .18, 1), .32, size=(8., 1.9), chevron=3.2, lit=3, rim=.034, tip=(.93, "hull_ivory"), ribs=14, bend=10.12, name="Main", n=19)
        k.keel(top, .03, .92, .26, n=34)
        k.vertebrae(top, .30, .86, 20 - 2 * i, w * .24, bar)
        k.barbs(top, 3.2, .10, .84, .15, bar, 2, .034)
        # Two floating plates on the outer flank, then a cape over the shoulder.
        k.scale(top, .16, .50, .15, .44, cape, lift=.06, reach=.55, rear=-.22, size=(5., 1.3))
        k.scale(top, .46, .78, .13, .43, cape, lift=.06, reach=.6, rear=-.22, size=(5., 1.3))
        half = [(x * .6 + q[0] * .4, y * .6 + q[1] * .4, h + 2.7) for (x, y, h), q in zip(P[:3], P[1:])]
        cap = k.leaf(half, [(0, .2, .2), (.4, w * .50, w * .36), (1, .12, .12)], cape, (0, .2, 1), .36, size=(5., 1.2), chevron=2.3, rim=.05, ribs=5, bend=13.5, name="Cape")
        k.keel(cap, .05, .92, .17)
        k.barbs(cap, 2.3, .12, .8, .10, bar, 2, .05)
        k.ribs_between(cap, top, (.2, .45, .7), 0., .05, .24)
        k.ribs_between(top, low, [.10 + .065 * j for j in range(12)], .30, .1, .27)
        k.ribs_between(top, low, [.13 + .08 * j for j in range(9)], -.30, -.15, .24)
        k.comb(top, .14, .90, 18 - i, -1, 4.2, .24, .6)
        # Long battery thorns under the leading edge.
        for f, L, r in ((.34, 11., .50), (.47, 10., .44)):
            p = top.at(f * top.length, -.44) - UP * (4.6, 5.8, 1.)[i]  # Below the scythe ahead.
            a = p + vec(1.2, -.6, -.5)
            k.thorn(a, a + vec(L, 0, 0), r)
            k.strut(top.at(f * top.length, 1.35), a + vec(1.5, 0, 0), .26)


def spine(k):
    """Twin rails that part around each heart, over dark keels."""
    k.prefix = "Spine_"
    rail = k.leaf(RAIL, [(0, 1, 1), (.1, 2.2, 1.6), (.5, 2.3, 1.5), (.85, 1.8, 1.2), (1, .12, .12)], "hull_bone", (0, .3, 1), .5, size=(6., 1.1), chevron=2.4, lit=3, rim=.05, tip=(.94, "hull_ivory"), bend=10.8, name="Rail", n=27)
    k.keel(rail, .03, .92, .2, n=44)
    k.vertebrae(rail, .08, .88, 30, 1.25, "hull_lacquer")
    low = k.leaf([(x, y * 1.02, z - 4.4) for x, y, z in RAIL], [(0, .8, 1), (.1, 1.5, 2.6), (.5, 1.5, 2.6), (.85, 1.1, 2), (1, .12, .12)], "hull_onyx", (0, .3, -1), .5, size=(6., 1.4), chevron=3., edge="hull_bone", rim=.03, bend=14.85, name="Keel", n=27)
    k.ribs_between(rail, low, [.07 + .05 * j for j in range(17)], .2, .3, .26)
    for i, c in enumerate(HEARTS):
        k.prefix = f"Heart{'ABC'[i]}_"
        r = 3.9 - .45 * i
        k.core_heart(c, r, 1.15, 9)
        for dx in (-8.2, -4.2, 0., 4.2, 8.2):
            p = k.touch(rail, c[0] + dx, -.42)
            d = vec(dx * .36, p[1] * .45, 0)
            d = d / (d @ d) ** .5
            k.stem([p + vec(0, .8, -.3), p * .55 + (vec(c) + d * r * 1.32) * .45 + UP * (2.2 if abs(dx) % 8.2 else 1.2), vec(c) + d * r * 1.32 - UP * .24 * r], [(0, .42), (.3, .30), (.8, .22), (1, .36)], "rib", "Reach", flutes=4, steps=10)
    # Bridges where the rails draw together, each with a thorned crest.
    for i, (x, z, L) in enumerate(((-14.5, 3.6, 11), (12.5, 4.6, 10), (-43, 2.4, 9))):
        k.prefix = "Bridge_"
        b = k.leaf([(x - L * .55, 0, z + .2), (x, 0, z + 1.6), (x + L * .5, 0, z + .2)], [(0, .2, .2), (.5, 3.4, 3.4), (1, .2, .2)], "hull_lacquer", camber=.35, size=(4., 1.), chevron=2., rim=.05, solo=True, bend=13.5, name="Bridge")
        f = k.leaf([(x + 2.5, 0, z + 2.2), (x - 1.5, 0, z + 5.6), (x - 9., 0, z + 9.)], [(0, .2, .2), (.35, 1.7, 1.5), (1, .12, .12)], "hull_myrtle", (0, 1, 0), 0., .14, under="hull_myrtle", size=(4., 1.), chevron=1.8, rim=.06, tip=(.78, "hull_ivory"), solo=True, bend=12.15, name="Fin")
        k.keel(f, .06, .76, .14)


def bow(k):
    k.prefix = "Bow_"
    c = k.leaf([(33, 0, 5.6), (42, 0, 6.6), (51, 0, 4.4), (57, 0, .9)], [(0, .2, .2), (.35, 2.6, 2.6), (.7, 1.9, 1.9), (1, .12, .12)], "hull_ivory", camber=.55, size=(5., 1.1), edge="hull_bone", solo=True, name="Crest")
    k.eye(c.f(.44, 0, .07), 6.0, .95, "hull_lacquer", solo=True)
    k.leaf([(36, 2.0, 5.4), (43, 3.6, 5.4), (52, 2.6, 2.6)], [(0, .12, .12), (.4, 1.1, .9), (1, .12, .12)], "hull_lacquer", (0, .6, 1), .4, size=(4., .9), name="Cheek")


def stern(k):
    k.prefix = "Stern_"
    for (y, x, z, w), mat in zip(((5.4, -49.5, -1.6, 4.6), (12.4, -47., -2.2, 4.2)), ("hull_lacquer", "hull_gem")):
        k.slit((x, y, z), w, .95, 5., lip="hull_ivory", vanes=7)
        k.leaf([(x - 1.2, y, z + 1.3), (x + 4, y, z + 2.6), (x + 13, y * .95, z + 2.8)], [(0, w * .30, w * .30), (.3, w * .62, w * .62), (1, .12, .12)], mat, camber=.35, size=(4., 1.), chevron=2., rim=.05, bend=14.85, name="Hood")
        k.leaf([(x - .8, y, z - 1.2), (x + 4, y, z - 2.2), (x + 13, y * .95, z - 1.6)], [(0, w * .28, w * .28), (.3, w * .56, w * .56), (1, .12, .12)], "hull_onyx", (0, 0, -1), .35, size=(4., 1.3), edge="hull_bone", bend=16.2, name="Chin")
    for (a, b, c), mat in ((((-38, 8.9, 3.2), (-47, 9.2, 5.0), (-58.9, 10.2, 3.6)), "hull_gem"), (((-38, 2.2, 3.6), (-47, 1.6, 6.0), (-56.5, 2.0, 6.2)), "hull_myrtle"), (((-36, 15, .5), (-46, 17.2, 1.2), (-55.5, 18.5, -.4)), "hull_lacquer")):
        b = k.leaf([a, b, c], [(0, .2, .2), (.35, 1.9, 1.7), (1, .12, .12)], mat, (0, .2, 1), .4, size=(4., .9), chevron=2., rim=.055, tip=(.82, "hull_ivory"), ribs=3, bend=12.15, name="Tail")
        k.keel(b, .06, .8, .13)


def build():
    k = LargeKit(seed=227, g=4.4)
    for section in (scythes, spine, bow, stern):
        section(k)
    return k.finish()


LIVERY = {"spill": tuple((c, 15., .30) for c in HEARTS) + (((-51, 5.4, -1.6), 4.5, .09), ((-48.5, 12.4, -2.2), 4.5, .09))}
SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, x, y, z, yaw in (("Engine_Core", -49.6, 5.4, -1.6, 180.), ("Engine_Side", -47.1, 12.4, -2.2, 180.), ("Weapon_Aft", -19.6, 28.28, -3.89, 0.), ("Weapon_Mid", 12.25, 23.51, -1.5, 0.), ("Weapon_Fore", 39.5, 16.08, 7.14, 0.)) for side, s in (("L", 1), ("R", -1)))
COLLISION = [((-52, -9.8, -4.4), (-16, 9.8, 7.4), 3.), ((-16, -9.4, -3.), (12, 9.4, 8.8), 3.), ((12, -8., -2.), (56, 8., 9.6), 2.5)] + [b for s in (1, -1) for b in (
    ((-50, min(s * 9., s * 32.), -7.), (-27, max(s * 9., s * 32.), 4.6), 3.), ((-40, min(s * 30., s * 52.), -7.5), (-10, max(s * 30., s * 52.), 3.6), 4.), ((-10, min(s * 36., s * 51.), -7.5), (14, max(s * 36., s * 51.), 1.5), 2.5),
    ((-19, min(s * 9., s * 27.), -3.), (1, max(s * 9., s * 27.), 8.), 3.), ((-9, min(s * 24., s * 42.), -3.5), (22, max(s * 24., s * 42.), 7.), 4.), ((22, min(s * 27., s * 41.), -3.), (42, max(s * 27., s * 41.), 4.5), 2.),
    ((11, min(s * 7., s * 20.), 1.), (29, max(s * 7., s * 20.), 11.5), 2.5), ((21, min(s * 15., s * 28.), .5), (43, max(s * 15., s * 28.), 10.5), 3.), ((43, min(s * 13., s * 26.), .5), (58, max(s * 13., s * 26.), 7.5), 2.))]
SHOTS = {"concept": ((64, -108, 119), (1, 0, 0), 43), "bow": ((118, -46, 40), (8, 0, 0), 46), "tail": ((-112, -52, 52), (-8, 0, 0), 46), "deck": ((34, -36, 32), (4, -2, 1), 42)}
