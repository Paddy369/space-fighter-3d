"""Syrrith stand-ins: thin pointed blades around an open void with a burning heart."""

from math import cos, pi, sin

from .geometry import spindle, sweep
from .katuri import curve


def blade(s, name, mat, path, *, detail=False):
    """Flat lens along (x, y, z, half width, half height) rows."""
    if detail and not s.fine:
        return
    s.put(name, mat, sweep(curve(path, 4 if s.fine else 1), n=12 if s.fine else 6, power=1.25))


def heart(s, x0, x1, r, y=0., z=0.):
    span = x1 - x0
    s.put("Heart/Fire", "Spring", spindle([(x0, .02 * r, .02 * r), (x0 + .35 * span, r, r), (x0 + .7 * span, .7 * r, .7 * r), (x1, .02 * r, .02 * r)], y, z, n=16 if s.fine else 8))


def slit(s, label, x, y, z, w, h):
    n = 20 if s.fine else 10
    s.put(f"Drive/{label}_Lip", "Rib", spindle([(x, w, h), (x + .5 * w, 1.15 * w, 1.5 * h), (x + 1.6 * w, .6 * w, h)], y, z, n=n))
    s.put(f"Drive/{label}_Fire", "Spring", spindle([(x - .05 * w, .7 * w, .5 * h), (x + .1 * w, .85 * w, .7 * h)], y, z, n=n))
    s.mount("Engine_" + label, (x - .1 * w, y, z), 180)


def thorn_gun(s, label, x, y, z, length, r):
    n = 10 if s.fine else 5
    s.put(f"Gun/{label}_Spine", "Rib", spindle([(x - length, .6 * r, .6 * r), (x - .8 * length, r, r), (x, .3 * r, .3 * r)], y, z, n=n))
    s.put(f"Gun/{label}_Crystal", "Spring", spindle([(x - r, .2 * r, .2 * r), (x, .5 * r, .5 * r), (x + 1.5 * r, .03 * r, .03 * r)], y, z, n=n))
    s.mount("Weapon_" + label, (x + 2 * r, y, z))


def thorn(s):
    heart(s, -2.9, -.5, .42)
    blade(s, "Needle/Crest", "Ivory", [(-.6, 0, .1, .05, .05), (1., 0, .16, .3, .16), (4.6, 0, .02, .07, .06)])
    slit(s, "Core", -5., 0, 0, .45, .12)
    thorn_gun(s, "Spinal", 5.4, 0, -.04, 1.4, .09)
    with s.pair():
        blade(s, "Needle/Half", "Emerald", [(-4.9, .2, 0, .12, .08), (-3.4, .78, .02, .3, .16), (-1.5, 1., .04, .34, .18), (.5, .45, .05, .28, .15), (5., .03, -.03, .05, .04)])
        blade(s, "Needle/Strut", "Rib", [(-1.7, .2, .05, .05, .05), (-1.7, 1.1, .05, .05, .05), (-1.5, 2.2, .1, .05, .05)])
        blade(s, "Hoop/Scythe", "Jade", [(-1.55 + 2. * cos(a), 2.35 * sin(a), 1.3 * cos(a), .02 + .3 * sin(a), .07) for a in [.15 + (pi - .3) * i / 6 for i in range(7)]])
        blade(s, "Tail/Barb", "Night", [(-3., .5, .1, .1, .05), (-4.2, .85, .25, .18, .06), (-5.5, 1.2, .4, .02, .02)])
        s.hulls.append(spindle([(-5., .2, .3), (-2., .6, .45), (.3, .35, .3)], .75, 0, n=8))
        s.hulls.append(spindle([(-3.6, .2, .9), (-1.5, .5, 1.1), (.5, .2, .9)], 2.1, 0, n=8))
    s.hulls.append(spindle([(-.5, .6, .35), (5.4, .08, .08)], n=8))


def sketch(s):
    """Neutral blade pair for a ship whose own stand-in is not drawn yet."""
    heart(s, -1.6, 1., .5)
    slit(s, "Core", -5., 0, 0, .5, .15)
    thorn_gun(s, "Spinal", 4.8, 0, 0, 1.2, .1)
    blade(s, "Body/Crest", "Ivory", [(.5, 0, .1, .1, .05), (2., 0, .15, .3, .12), (4.5, 0, 0, .06, .05)])
    with s.pair():
        blade(s, "Body/Half", "Emerald", [(-5., .2, 0, .2, .1), (-1., 1.3, 0, .5, .2), (2., .4, 0, .4, .15), (4.5, .05, 0, .06, .05)])
        blade(s, "Body/Rib", "Rib", [(-.4, .3, 0, .06, .05), (-.4, 1.2, 0, .06, .05)])
        s.hulls.append(spindle([(-5., .2, .2), (-1., .7, .4), (2., .4, .3)], .9, 0, n=8))


def thistle(s):
    heart(s, -3.75, -.95, .6)
    s.put("Heart/Hoop", "Rib", spindle([(-3.3, .9, .9), (-3.1, 1.1, 1.1), (-2.9, .9, .9)], n=12 if s.fine else 6))
    blade(s, "Heart/Beak", "Ivory", [(-1.15, 0, .02, .12, .06), (.2, 0, .2, .4, .17), (1.95, 0, 0, .03, .03)])
    with s.pair():
        blade(s, "Pincer/Main", "Emerald", [(-4.1, .8, 0, .12, .15), (-1.2, 2.05, .05, .35, .75), (2.2, 2.68, .1, .32, .8), (5.6, 1.6, .04, .2, .4), (7.3, .7, -.05, .06, .08)])
        blade(s, "Pincer/Brow", "Jade", [(-3.2, 1.25, .5, .03, .03), (-.8, 2.12, .8, .25, .1), (4.6, 2., .3, .03, .03)], detail=True)
        blade(s, "Pincer/Strut", "Rib", [(-2.3, .2, .1, .06, .06), (-2., 1.8, .1, .06, .06)])
        for i, a in enumerate((.6, 1.5, 2.5)):
            blade(s, f"Bract/Barb_{i}", "Night" if i == 1 else "Jade", [(-3., 1.05 * sin(a), 1.05 * cos(a), .2, .1), (-4.8, 1.35 * sin(a), 1.35 * cos(a), .3, .1), (-7.8, 2.2 * sin(a), 2.2 * cos(a), .02, .02)])
        blade(s, "Drive/Feed", "Rib", [(-6., .85, .08, .2, .08), (-3.4, .2, .1, .15, .15)])
        slit(s, "Main", -6.45, .86, .08, .45, .1)
        thorn_gun(s, "Claw", 7.9, .56, -.06, 2.3, .1)
        s.hulls.append(spindle([(-4., .3, .7), (1.5, .6, 1.), (6., .3, .4)], 2.1, 0, n=8))
        s.hulls.append(spindle([(-7.8, .8, 1.5), (-4., .8, 1.1), (-1., .5, .7)], .8, 0, n=8))


def foxglove(s):
    heart(s, -6.9, -3.35, .8)
    blade(s, "Heart/Beak", "Ivory", [(-3.4, 0, .9, .15, .1), (-2.2, 0, 1.2, .5, .2), (.5, 0, 1.1, .04, .04)])
    blade(s, "Throat/Keelson", "Rib", [(-5.2, 0, -.9, .1, .1), (-1., 0, -1.3, .2, .2), (3.4, 0, -1.3, .1, .1)])
    blade(s, "Throat/Torpedo_Top", "Rib", [(-2.6, 0, .3, .12, .12), (1., 0, .3, .24, .24), (6.9, 0, .3, .05, .05)])
    with s.pair():
        blade(s, "Petal/Lower", "Emerald", [(-7.4, .75, -.75, .22, .1), (-3.5, 2.9, -1.05, 1.1, .3), (2., 4.15, -1.15, 1.3, .3), (6.6, 5.7, -.9, .8, .2), (9.1, 8., -.15, .05, .05)])
        blade(s, "Petal/Main", "Jade", [(-8., .85, .02, .22, .1), (-4.2, 2.5, .1, 1., .35), (.8, 3.25, .15, 1.2, .35), (5.2, 4.35, .2, .8, .3), (8.1, 6.35, .6, .05, .05)])
        blade(s, "Petal/Upper", "Emerald", [(-8.7, .75, .82, .16, .08), (-5.6, 1.95, 1.2, .8, .3), (-1.6, 2.45, 1.28, .8, .3), (4.7, 3.45, 1.1, .03, .03)])
        blade(s, "Petal/Brow", "Ivory", [(-7.2, 1.85, 1.5, .03, .03), (-4.4, 2.65, 1.8, .3, .1), (-1.2, 2.95, 1.6, .03, .03)], detail=True)
        blade(s, "Throat/Torpedo_Side", "Rib", [(-2.6, .86, 0, .12, .12), (1., .86, 0, .24, .24), (6.1, .86, 0, .05, .05)])
        for x in (-3., 1.):
            blade(s, f"Throat/Strut_{int(x)}", "Rib", [(x, -.1, -1.15, .09, .09), (x, 1.5, -.6, .09, .09), (x, 3., .8, .09, .09)])
        blade(s, "Tail/Barb", "Night", [(-7., 1.2, 0, .2, .1), (-8.7, 2.3, .4, .4, .12), (-10.3, 2.9, 1.3, .03, .03)])
        blade(s, "Drive/Feed", "Rib", [(-8.6, 1.18, .12, .25, .12), (-6.5, .4, .1, .3, .3)])
        slit(s, "Wing", -9.15, 1.18, .12, .6, .14)
        thorn_gun(s, "Wing", 10.3, 6.15, .3, 3.6, .15)
        s.hulls.append(spindle([(-10., .8, .8), (-4., 1.6, 1.8), (1., 1.5, 1.6)], 2.4, 0, n=8))
        s.hulls.append(spindle([(1., 1.8, 1.5), (9., 1.2, .8)], 4.8, 0, n=8))


def briar(s):
    heart(s, -2.5, 1.55, .9)
    slit(s, "Main", -5.3, 0, .05, .75, .16)
    blade(s, "Heart/Beak", "Ivory", [(1.2, 0, .3, .15, .15), (3.3, 0, 1., .6, .26), (6.7, 0, .22, .04, .04)])
    blade(s, "Drive/Feed", "Rib", [(-4.8, 0, .05, .4, .12), (-2.2, 0, .1, .3, .3)])
    for side, z, mat, low in ((1, .5, "Emerald", "Night"), (-1, -.4, "Jade", "Emerald")):
        label = "Port" if side > 0 else "Starboard"
        blade(s, f"Cane/{label}_Main", mat, [(x, side * y, z * k, w, h) for x, y, k, w, h in ((-12.2, 7.9, .4, .05, .05), (-8.4, 6.5, 1, .9, .34), (-.2, 1.75, 1, .7, .3), (3.2, -1.1, 1, .9, .36), (6.6, -4.9, 1, 1., .38), (11., -6.72, .1, .1, .1))])
        blade(s, f"Cane/{label}_Twin", low, [(x, side * y, z * k - .25, w, .24) for x, y, k, w in ((-11.2, 5.9, .5, .05), (-6.6, 3.5, 1, .7), (.4, -1.75, 1, .6), (4.2, -4., 1, .7), (8.8, -5.9, .7, .05))])
        for i, (x, y) in enumerate(((-7., 6.2), (-4.5, 4.75), (6.8, -5.75), (8.9, -6.95))):
            out = 1.5 if y > 0 else -1.5
            blade(s, f"Cane/{label}_Prickle_{i}", "Ivory", [(x + .7, side * y * .95, z, .3, .12), (x - .2, side * (y + .5 * out), z, .25, .1), (x - 2., side * (y + 1.1 * out), z + .3, .03, .03)], detail=i % 2 == 1)
    with s.pair():
        blade(s, "Heart/Rib", "Rib", [(-.5, .6, .1, .09, .09), (-.5, 2.4, .1, .09, .09)])
        blade(s, "Drive/Feed_Wing", "Rib", [(-11., 6.3, 0, .3, .1), (-8., 5.4, .1, .3, .12)])
        slit(s, "Wing", -11.3, 6.3, 0, .7, .16)
        thorn_gun(s, "Arm", 12.2, 6.75, -.04, 3., .26)
        s.hulls.append(spindle([(-12., 1.6, .8), (-5., 1.6, 1.)], 5.6, 0, n=8))
        s.hulls.append(spindle([(4.5, 1.8, 1.), (11.5, 1., .6)], 5.6, 0, n=8))
    s.hulls.append(spindle([(-5.5, 2., .7), (4.5, 2.6, 1.2)], n=8))


def samara(s):
    heart(s, -3.3, 2.3, .85, z=.2)
    blade(s, "Body/Crest", "Jade", [(3.9, 0, .45, .15, .1), (6.8, 0, .9, .6, .26), (12.6, 0, .2, .05, .05)])
    with s.pair():
        blade(s, "Body/Half", "Ivory", [(-9.3, .62, .2, .1, .08), (-5., 1.15, .2, .55, .4), (-.5, 1.62, .25, .7, .5), (5., 1.2, .25, .55, .4), (14.5, .1, -.08, .08, .07)])
        blade(s, "Key/Sheet", "Jade", [(6.4, 1.1, .3, .3, .12), (3.4, 4., .6, 1.1, .4), (-2.2, 7.5, .8, 2., .35), (-8.6, 10.5, .7, 2.6, .25), (-14.8, 12.5, .2, .1, .05)])
        blade(s, "Key/Spar", "Emerald", [(7.6, 1.2, .6, .1, .08), (4.4, 4.9, 1.1, .7, .34), (-1.6, 9., 1.3, .6, .25), (-13.2, 13.4, .5, .05, .05)])
        blade(s, "Key/Brow", "Ivory", [(4.9, 3.2, 1.1, .04, .04), (1.2, 6.2, 1.5, .4, .12), (-3.6, 8.9, 1.4, .04, .04)], detail=True)
        blade(s, "Cargo/Stalk", "Rib", [(4.3, 1.5, .25, .2, .2), (-4.4, 4.5, .84, .14, .14), (-12., 6.5, .5, .05, .05)])
        for i, (x, y, r) in enumerate(((.3, 3.15, .6), (-4.4, 4.45, .76), (-9.5, 5.45, .68))):
            s.put(f"Cargo/Seed_{i}", "Ivory", spindle([(x - 2.8 * r, .03, .03), (x, r, 1.2 * r), (x + 1.5 * r, .8 * r, .8 * r), (x + 2.8 * r, .03, .03)], y, -.05, n=12 if s.fine else 6))
        blade(s, "Cargo/Strut", "Rib", [(-3., 1.3, .3, .1, .1), (-3.4, 4.2, .8, .1, .1), (-3.8, 7., .7, .1, .1)])
        blade(s, "Drive/Feed", "Rib", [(-10., .98, .2, .3, .14), (-7., 1., .2, .3, .2)])
        slit(s, "Main", -10.5, .98, .2, .7, .17)
        s.hulls.append(spindle([(-11., .9, .8), (-.5, 1.1, 1.1), (6., .9, .8)], 1.1, 0, n=8))
        s.hulls.append(spindle([(-14., 2., .7), (-5., 3.2, 1.3), (3., 2.6, 1.3)], 8.5, .4, n=8))
    s.hulls.append(spindle([(6., 1.5, 1.), (15., .15, .15)], n=8))
    s.mount("Dock_Bow", (15., 0, -.08))


willow = yew = hemlock = lotus = banyan = sketch
