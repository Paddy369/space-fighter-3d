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


thistle = foxglove = briar = samara = sketch
willow = yew = hemlock = lotus = banyan = sketch
