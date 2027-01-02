"""Ozuun stand-ins: a few cut stones in formation around a violet core."""

from math import cos, sin, tau

from .geometry import rings


def stone(s, name, mat, rows, sides=4, phase=0., detail=False):
    """Faceted prism over (x, y, z, half width, half height) sections, in increasing X."""
    if detail and not s.fine:
        return
    s.put(name, mat, rings([[(x, y + w * cos(tau * (i + phase) / sides), z + h * sin(tau * (i + phase) / sides)) for i in range(sides)]
                            for x, y, z, w, h in rows], False))


def spine(s, x0, x1, r, field=None):
    """Light core on the axis, and an optional (x0, x1, half width) sheet of light that reaches the floating pieces."""
    stone(s, "Core/Light", "Violet", [(x0, 0, 0, r, r * .5), (x1, 0, 0, r, r * .5)], 6)
    if field:
        a, b, w = field
        stone(s, "Core/Field", "Violet", [(a, 0, 0, w, .03), (b, 0, 0, w, .03)])


def drive(s, label, x, y, z, r):
    """Three-sided housing with a cluster of glowing prisms."""
    stone(s, f"Drive/{label}_Cut", "Obsidian", [(x, y, z, r, r), (x + 1.4 * r, y, z, r * 1.15, r * 1.15)], 6, 0)
    stone(s, f"Drive/{label}_Crystal", "Violet", [(x - .5 * r, y, z, .12 * r, .12 * r), (x + .1 * r, y, z, .6 * r, .6 * r)], 6)
    if s.fine:
        for i in range(6):
            a = tau * i / 6
            stone(s, f"Drive/{label}_Prism_{i}", "Quartz", [(x - .3 * r, y + .8 * r * cos(a), z + .8 * r * sin(a), .05 * r, .05 * r), (x + .2 * r, y + .8 * r * cos(a), z + .8 * r * sin(a), .2 * r, .2 * r)], 6)
    s.mount("Engine_" + label, (x - .55 * r, y, z), 180)


def shard(s, label, x, y, z, length, r):
    """Gun splinter that ends at x."""
    stone(s, f"Shard/{label}", "Obsidian", [(x - length, y, z, .1 * r, .1 * r), (x - .4 * length, y, z, r, r), (x, y, z, .1 * r, .1 * r)])
    stone(s, f"Shard/{label}_Setting", "Inlay", [(x - .5 * length, y, z, r * 1.05, r * 1.05), (x - .4 * length, y, z, r * 1.12, r * 1.12)], detail=True)
    s.mount("Weapon_" + label, (x + .1 * r, y, z))


def box(s, lo, hi):
    """Collision hull from two corners."""
    (a, b, c), (d, e, f) = lo, hi
    s.hulls.append(rings([[(x, b, c), (x, e, c), (x, e, f), (x, b, f)] for x in (a, d)], False))


def block(s, name, mat, lo, hi, detail=False):
    if detail and not s.fine:
        return
    (a, b, c), (d, e, f) = lo, hi
    k = min(d - a, e - b, f - c) * .08
    rows = [(a, k), (a + k, 0), (d - k, 0), (d, k)]
    s.put(name, mat, rings([[(x, b + m, c + m), (x, e - m, c + m), (x, e - m, f - m), (x, b + m, f - m)] for x, m in rows], False))


def flint(s):
    spine(s, -2.5, 3.6, .5, (.4, .9, 2.1))
    with s.pair():
        stone(s, "Hull/Blade", "Amethyst", [(-2.2, .95, 0, .9, .75), (5, .1, 0, .05, .05)])
        stone(s, "Hull/Barb", "Amethyst", [(-5, 1.9, 0, .2, .1), (-2.3, .95, 0, .9, .75)])
        stone(s, "Hull/Inlay", "Inlay", [(-1.8, .9, .1, .55, .7), (1., .6, .1, .3, .5)], detail=True)
        shard(s, "Shard", 1.9, 2.1, 0, 2.3, .14)
        box(s, (-5, .1, -.6), (1., 2.1, .8))
    box(s, (1., -.9, -.4), (5., .9, .6))
    drive(s, "Core", -2.9, 0, 0, .45)


def beryl(s):
    spine(s, -5.5, 6, .6, (1.2, 2., 2.7))
    stone(s, "Hull/Prism", "Quartz", [(-6, 0, 0, 1.7, 1.6), (4, 0, 0, 1.7, 1.6), (7.5, 0, 0, .05, .05)], 6, 0)
    with s.pair():
        stone(s, "Hull/Wedge", "Amethyst", [(-7.5, 3.6, 0, 1.3, .7), (2.5, 2.4, 0, .1, .1)])
        stone(s, "Hull/Inlay", "Inlay", [(-6.5, 3.4, .1, .8, .7), (-2., 2.9, .1, .4, .4)], detail=True)
        shard(s, "Wing", 4.2, 2.6, 0, 3.4, .2)
        box(s, (-7.5, 1.8, -.7), (2., 4.8, .7))
    box(s, (-6., -1.7, -1.5), (6., 1.7, 1.5))
    drive(s, "Main", -6.1, 0, 0, .9)


def jasper(s):
    spine(s, -8, 8, 1.2, (3.4, 4.2, 5.5))
    stone(s, "Hull/Keel", "Amethyst", [(-9, 0, 0, 2.4, 2.2), (6, 0, 0, 1.8, 1.8), (11, 0, 0, 1., .2)])
    with s.pair():
        stone(s, "Hull/Slab", "Quartz", [(-9.5, 5., 0, 1.9, 1.7), (7., 3.6, 0, 1.1, .5)])
        stone(s, "Hull/Flank", "Amethyst", [(-10, 8.4, 0, 1.7, 1.3), (3, 6.4, 0, .9, .3)])
        stone(s, "Hull/Inlay", "Inlay", [(-8, 5., .15, 1.3, 1.6), (0, 4.5, .15, .9, 1.1)], detail=True)
        shard(s, "Bay_Inner", 9.5, 2.3, -.2, 7., .4)
        shard(s, "Bay_Outer", 7., 5.4, -.2, 6., .35)
        drive(s, "Main", -10., 2.4, 0, .9)
        box(s, (-10., 0., -1.7), (3., 9., 1.7))
    box(s, (3., -4.5, -1.3), (11., 4.5, 1.5))


def garnet(s):
    spine(s, -8, 4, 1.4, (-5, -4, 5))
    stone(s, "Hull/Heart", "Obsidian", [(-9, 0, 0, .6, .6), (-3, 0, 0, 4.6, 3.6), (4, 0, 0, .1, .1)], phase=0)
    stone(s, "Hull/Belt", "Violet", [(-4, 0, 0, 5., .3), (-2, 0, 0, 5., .3)])
    with s.pair():
        stone(s, "Prong/Obelisk", "Amethyst", [(-11, 5.6, 0, 1.3, 1.3), (10, 5.6, 0, .9, .9), (13, 5.6, 0, .05, .05)])
        stone(s, "Prong/Setting", "Inlay", [(4, 5.6, 0, 1.05, 1.05), (4.5, 5.6, 0, 1.05, 1.05)], detail=True)
        s.mount("Weapon_Arm", (13.1, 5.6, 0))
        drive(s, "Main", -11.2, 5.6, 0, .9)
        box(s, (-11., 4.4, -1.1), (12., 6.8, 1.1))
    box(s, (-7., -3.6, -2.4), (1., 3.6, 2.4))


def galena(s):
    spine(s, -14, 14, 1.)
    block(s, "Hull/Bow", "Amethyst", (8, -3, -2.6), (16, 3, 2.8))
    block(s, "Hull/Mid", "Obsidian", (-6, -3.4, -3), (8.3, 3.4, 3.4))
    block(s, "Hull/Aft", "Amethyst", (-15, -4, -3), (-5.7, 4, 3))
    with s.pair():
        block(s, "Hull/Port", "Quartz", (-2, 3., -2), (5, 8, 2.2))
        block(s, "Hull/Step", "Amethyst", (-11, 3.5, -2), (-3.5, 7, 1.6))
        block(s, "Hull/Inlay", "Inlay", (-1, 7.8, -1), (4, 8.2, 1.2), detail=True)
        drive(s, "Main", -15.1, 2.2, 0, 1.2)
        box(s, (-11, 3.4, -2), (5, 8, 2.2))
    box(s, (-15, -4, -3), (16, 4, 3.4))
    s.mount("Dock_Bow", (16.1, 0, 0))


def _slab(s):
    """Simple placeholder until the large hulls get their own stand-ins."""
    spine(s, -4, 4, .8, (1, 1.6, 3.2))
    with s.pair():
        stone(s, "Hull/Half", "Obsidian", [(-5, 1.6, 0, 1.3, 1.2), (5, .6, 0, .2, .2)])
        stone(s, "Hull/Inlay", "Inlay", [(-4, 1.5, .1, .9, 1.1), (0, 1.1, .1, .5, .7)], detail=True)
        shard(s, "Flank", 3., 3., 0, 3., .2)
        box(s, (-5, 0, -1), (5, 3, 1))
    drive(s, "Main", -5, 0, 0, .8)


obsidian = basalt = onyx = geode = monolith = _slab
