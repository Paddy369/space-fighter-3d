"""Aurean hulls. Flat-sided blades, rings and stepped pyramids in gold over black glass."""

from math import cos, pi, radians, sin, tau

from .geometry import block, loft, plate, spindle, sweep, vertical


def gem(s, name, mat, stations, n=8):
    """Faceted body from (x, y, z, half beam, half height) rows, with flats up, down and to each side."""
    s.put(name, mat, loft(stations, n=n, smooth=False, phase=.5))


def blade(s, name, mat, path, trim=None):
    """Knife-edged limb along (x, y, z, half width, half height) points. `trim` adds a raised spine."""
    s.put(name, mat, sweep(path, n=4, smooth=False))
    if trim and s.fine:
        rail = [(x, y, z + h * .72, w * .16, h * .42) for x, y, z, w, h in path]
        s.put(name + "_Spine", trim, sweep(rail, n=6, smooth=False))


def curve(cx, radius, width, height, a0, a1, steps, z=0.):
    """Path of a flat ring or crescent. `width` and `height` are numbers or functions of the angle."""
    at = lambda q, a: q(a) if callable(q) else q
    return [(cx + radius * cos(radians(a)), radius * sin(radians(a)), z, at(width, a), at(height, a))
            for a in (a0 + (a1 - a0) * i / steps for i in range(steps + 1))]


def crystal(s, name, x, y, z, length, r, upright=False):
    def grow(mat, k, label):
        rows = [(-.5 * length * k, .08 * r), (-.28 * length * k, r * k), (.2 * length * k, .9 * r * k), (.5 * length * k, .05 * r)]
        mesh = spindle(rows, n=6, smooth=False)
        mesh = vertical(mesh) if upright else mesh
        s.put(label, mat, mesh.transform(lambda a, b, c: (a + x, b + y, c + z)))

    grow("Amethyst", 1., name)
    if s.fine:
        for i in range(6):
            a = (i + .5) * tau / 6
            rod = spindle([(-.3 * length, .07 * r), (.22 * length, .07 * r)], .9 * r * cos(a), .9 * r * sin(a), n=6)
            rod = vertical(rod) if upright else rod
            s.put(f"{name}_Cage_{i}", "Brass", rod.transform(lambda a, b, c: (a + x, b + y, c + z)))


def drive(s, label, x, y, z, r, length=3.):
    """Obsidian casing with its exit at `x`, a violet throat and a crown of gold petals."""
    gem(s, f"Drive/{label}_Casing", "Obsidian", [(x + .5 * r, y, z, 1.1 * r, 1.1 * r), (x + .8 * length * r, y, z, 1.2 * r, 1.2 * r), (x + length * r, y, z, .9 * r, .9 * r)])
    n = 20 if s.fine else 10
    s.put(f"Drive/{label}_Bell", "Brass", spindle([(x, .95 * r), (x + .7 * r, .8 * r)], y, z, n=n))
    s.put(f"Drive/{label}_Glow", "Violet", spindle([(x - .06 * r, .74 * r), (x + .3 * r, .7 * r)], y, z, n=n))
    if s.fine:
        for i in range(6):
            a = (i + .5) * tau / 6
            path = [(x + u * r, y + q * r * cos(a), z + q * r * sin(a), w * r, .07 * r) for u, q, w in ((-.2, .98, .06), (.5, 1.12, .34), (1.4, 1.22, .30))]
            s.put(f"Drive/{label}_Petal_{i}", "Aurum", sweep(path, n=6, smooth=False))
    s.mount("Engine_" + label, (x - .12 * r, y, z), 180)


def gun(s, label, x, y, z, length, r):
    """Lance whose muzzle ends at `x`."""
    s.put(f"Gun/{label}_Barrel", "Obsidian", spindle([(x - length, 1.3 * r), (x - .7 * length, r), (x - .25 * length, .9 * r)], y, z, n=12 if s.fine else 6))
    s.put(f"Gun/{label}_Rod", "Violet", spindle([(x - .3 * length, .45 * r), (x, .2 * r)], y, z, n=8 if s.fine else 5))
    if s.fine:
        for k in (-1, 1):
            path = [(x - .4 * length, y + k * r, z, .22 * r, .7 * r), (x - .1 * length, y + k * r, z, .18 * r, .5 * r), (x - .02 * length, y + .8 * k * r, z, .03 * r, .05 * r)]
            s.put(f"Gun/{label}_Prong_{k + 1}", "Aurum", sweep(path, n=6, smooth=False))
    s.mount("Weapon_" + label, (x + .2 * r, y, z))


def turret(s, label, x, y, z, k, socket=True):
    """Twin turret standing on a deck at height `z`."""
    s.put(f"Turret/{label}_Race", "Obsidian", vertical(spindle([(-.3 * k, 1.3 * k), (.4 * k, 1.1 * k)], n=12 if s.fine else 6)).transform(lambda a, b, c: (a + x, b + y, c + z)))
    gem(s, f"Turret/{label}_Hood", "Aurum", [(x - 1.3 * k, y, z + .9 * k, .7 * k, .5 * k), (x - .3 * k, y, z + .95 * k, 1. * k, .7 * k), (x + 1. * k, y, z + .85 * k, .5 * k, .3 * k)])
    if s.fine:
        for v in (-.45, .45):
            s.put(f"Turret/{label}_Barrel_{int(v > 0)}", "Obsidian", spindle([(x + .4 * k, .2 * k), (x + 3.6 * k, .12 * k)], y + v * k, z + .9 * k, n=8))
            s.put(f"Turret/{label}_Coil_{int(v > 0)}", "Violet", spindle([(x + 3.0 * k, .22 * k), (x + 3.2 * k, .22 * k)], y + v * k, z + .9 * k, n=8))
    if socket:
        s.mount("Weapon_" + label, (x + 4.2 * k, y, z + .9 * k))


def pyramid(s, name, steps, lights=True):
    """Stacked steps from (x0, x1, half width, z0, z1, colour) with lit window bands."""
    for i, (x0, x1, w, z0, z1, mat) in enumerate(steps):
        c, h = min(w, x1 - x0) * .28, z1 - z0
        outline = [(x0, -w + c), (x0 + c, -w), (x1 - c, -w), (x1, -w + c), (x1, w - c), (x1 - c, w), (x0 + c, w), (x0, w - c)]
        s.put(f"{name}/Step_{i}", mat, plate(outline, (z0 + z1) / 2, h * 1.04, h * .22))
        if s.fine and lights:
            n = max(3, int((x1 - x0 - 2 * c) / (h * .8)))
            for k in range(n):
                x = x0 + c + (x1 - x0 - 2 * c) * (k + .5) / n
                for side in (-1, 1):
                    s.put(f"{name}/Window_{i}_{k}_{side + 1}", "Violet", block((x, side * w, (z0 + z1) / 2), (h * .36, h * .06, h * .16)))


def lamps(s, name, points, size):
    if s.fine:
        for i, p in enumerate(points):
            s.put(f"{name}_{i}", "Violet", block(p, size))


def canopy(s, x, z, length, w, h):
    gem(s, "Crown/Frame", "Brass", [(x - .55 * length, 0, z, .5 * w, .4 * h), (x, 0, z, 1.06 * w, .96 * h), (x + .55 * length, 0, z - .1 * h, .25 * w, .2 * h)])
    gem(s, "Crown/Glass", "Amethyst", [(x - .48 * length, 0, z + .06 * h, .45 * w, .4 * h), (x, 0, z + .08 * h, .98 * w, h), (x + .5 * length, 0, z - .06 * h, .2 * w, .2 * h)])


def hull(s, *stations):
    s.hulls.append(loft(stations, n=8, smooth=False, phase=.5))


def glint(s):
    gem(s, "Hull/Body", "Aurum", [(-4.4, 0, 0, .7, .6), (-2.5, 0, .05, 1., .8), (1., 0, 0, .8, .6), (3., 0, -.05, .5, .34)])
    gem(s, "Hull/Keel", "Obsidian", [(-4.2, 0, -.4, .5, .4), (-1., 0, -.45, .7, .5), (2.6, 0, -.3, .35, .25)])
    canopy(s, -.2, .5, 2.8, .48, .55)
    drive(s, "Main", -5.6, 0, 0, .7)
    gun(s, "Needle", 5.0, 0, -.1, 2.6, .16)
    with s.pair():
        blade(s, "Hull/Tine", "Aurum", [(1.8, .62, -.05, .24, .28), (3.6, .62, -.05, .2, .22), (6.4, .46, -.08, .02, .02)], "Bone")
        blade(s, "Hull/Fin", "Aurum", [(-2.4, .7, 0, 1.0, .16), (-3.4, 2., .15, .6, .10), (-4.7, 3.3, .35, .12, .03)], "Brass")
        lamps(s, "Hull/Port", [(-3.4 + i * .8, .84, .32) for i in range(5)], (.22, .2, .08))
        hull(s, (-4.6, 2.9, .3, .2, .1), (-1.6, .8, 0, .7, .3))
    hull(s, (-5.5, 0, 0, .9, .8), (0, 0, .1, 1., .9), (6.2, 0, -.1, .7, .3))


def shard(s):
    gem(s, "Hull/Body", "Aurum", [(-5., 0, 0, .8, .6), (-2., 0, .1, 1.15, .9), (2.5, 0, 0, .8, .6), (7.4, 0, -.05, .05, .05)])
    gem(s, "Hull/Keel", "Obsidian", [(-4.8, 0, -.4, .6, .4), (-1., 0, -.5, .8, .6), (4., 0, -.2, .3, .25)])
    canopy(s, .6, .6, 3., .5, .6)
    with s.pair():
        drive(s, "Main", -6.9, .95, 0, .7)
        blade(s, "Wing/Blade", "Aurum", [(-5.6, 3.0, 0, .5, .14), (-2.6, 3.4, 0, 1.2, .3), (1., 4.6, .05, .7, .2), (5.4, 6.4, .1, .03, .03)], "Bone")
        blade(s, "Wing/Strut", "Obsidian", [(-2.4, .6, 0, .5, .2), (-2.8, 3.2, 0, .5, .2)])
        gun(s, "Wing", 5.2, 2.6, -.3, 6.6, .18)
        lamps(s, "Wing/Port", [(-3.2 + i * .7, 3.25 + i * .22, .3) for i in range(6)], (.2, .2, .1))
        hull(s, (-5.4, 2.8, 0, .6, .25), (-1., 3.6, 0, 1.4, .4), (5., 6.2, .1, .2, .1))
    hull(s, (-6.8, 0, 0, 1.8, .8), (-1., 0, 0, 1.3, 1.), (7., 0, 0, .2, .2))


def lumen(s):
    gem(s, "Hull/Head", "Aurum", [(2.6, 0, 0, 1., .9), (4., 0, 0, 1.2, .9), (7.6, 0, -.1, .2, .12)])
    canopy(s, 4.8, .6, 2.2, .6, .5)
    gem(s, "Hull/Stern", "Obsidian", [(-5.6, 0, 0, 1.6, 1.2), (-4., 0, 0, 1.7, 1.3), (-2.4, 0, 0, 1., .9)])
    gem(s, "Hull/Roof", "Aurum", [(-5.2, 0, .9, 1., .4), (-3.6, 0, 1., 1., .5), (-2.6, 0, .8, .5, .3)])
    crystal(s, "Cage/Heart", 0, 0, 0, 6.2, 1.15)
    for i in range(4):
        a = (i + .5) * tau / 4
        path = [(x, r * cos(a), r * sin(a), .2, .2) for x, r in ((-3.4, 1.2), (-1.6, 2.1), (1.2, 2.1), (3.2, 1.))]
        s.put(f"Cage/Rib_{i}", "Aurum", sweep(path, n=6 if s.fine else 4, smooth=False))
    drive(s, "Core", -7.9, 0, .5, .65, 4.5)
    s.mount("Cargo_Bow", (7.9, 0, -.1))
    with s.pair():
        drive(s, "Side", -7.6, 1.4, -.3, .55, 4.5)
        blade(s, "Hull/Fin", "Aurum", [(-4., 1.5, 0, 1., .14), (-5.4, 3.5, .4, .2, .05)], "Bone")
        lamps(s, "Hull/Port", [(-5.2 + i * .6, 1.5, .5) for i in range(4)], (.2, .3, .1))
    hull(s, (-7.8, 0, 0, 2., 1.2), (-2., 0, 0, 2., 1.9), (2., 0, 0, 2., 1.9), (7.4, 0, 0, .4, .3))


def halo(s):
    gem(s, "Hull/Body", "Aurum", [(-7., 0, .1, .8, .7), (-2., 0, .1, 1.3, 1.), (2., 0, 0, 1.1, .8), (10., 0, -.1, .05, .05)])
    gem(s, "Hull/Keel", "Obsidian", [(-6.8, 0, -.4, .6, .5), (-1., 0, -.6, .9, .7), (5., 0, -.3, .4, .3)])
    canopy(s, .8, .8, 4., .7, .7)
    with s.pair():
        s.put("Ring/Band", "Aurum", sweep(curve(-1., 5., .95, .32, 0, 180, 20 if s.fine else 10), n=6, smooth=False))
        for i, a in enumerate((45, 135)):
            c, d = cos(radians(a)), sin(radians(a))
            blade(s, f"Ring/Spoke_{i}", "Obsidian", [(-1. + 1.2 * c, 1.2 * d, 0, .4, .2), (-1. + 4.4 * c, 4.4 * d, 0, .35, .18)], "Violet")
        gun(s, "Ring", 7.9, 2.9, -.5, 6., .2)
        drive(s, "Main", -9.7, .92, 0, .78)
        blade(s, "Hull/Fin", "Aurum", [(-6.2, .8, .6, 1.2, .1), (-8.8, 1.9, 2.3, .5, .05)], "Bone")
        lamps(s, "Ring/Port", [(-1. + 5. * cos(pi * (i + .5) / 9), 5. * sin(pi * (i + .5) / 9), .3) for i in range(9)], (.3, .3, .14))
        hull(s, (-6.6, 1., 0, .9, .4), (-1., 4.6, 0, 1.3, .4), (4.6, 1., 0, .9, .4))
    hull(s, (-9.6, 0, 0, 1.7, .9), (0, 0, .1, 1.3, 1.3), (9.6, 0, -.1, .2, .2))


def scepter(s):
    gem(s, "Hull/Body", "Aurum", [(-9.6, 0, .2, 1.7, 1.1), (-4., 0, .2, 2.4, 1.5), (-.6, 0, .1, 1.8, 1.2), (2.6, 0, 0, 1., .8)])
    gem(s, "Hull/Keel", "Obsidian", [(-9., 0, -.5, 1.2, .9), (-3., 0, -.6, 1.5, 1.1), (1.6, 0, -.4, .7, .5)])
    pyramid(s, "Citadel", [(-7., -2., 1.1, 1.4, 2.05, "Aurum"), (-6.4, -3., .8, 2., 2.6, "Brass")])
    canopy(s, -1.9, 1.7, 2.8, .8, .7)
    s.put("Lance/Sleeve", "Obsidian", spindle([(2., .75), (6.6, .6), (6.7, .42), (9.2, .36)], n=16 if s.fine else 8))
    gem(s, "Lance/Hub", "Brass", [(8.8, 0, 0, .7, .7), (9.3, 0, 0, .85, .85), (9.8, 0, 0, .6, .6)])
    crystal(s, "Lance/Eye", 11., 0, 0, 3., .55)
    for i in range(3):
        a = tau / 4 + i * tau / 3
        path = [(x, r * cos(a), r * sin(a), .2, .2) for x, r in ((9., .7), (10.5, 1.1), (12., .95), (13.3, .3))]
        s.put(f"Lance/Prong_{i}", "Aurum", sweep(path, n=6 if s.fine else 4, smooth=False))
    s.mount("Weapon_Lance", (13.5, 0, 0))
    drive(s, "Core", -12.2, 0, 0, 1.1)
    with s.pair():
        gem(s, "Nacelle/Pod", "Aurum", [(-9.3, 4.3, 0, .95, .95), (-4.4, 4.3, 0, 1.1, 1.1), (.9, 4.3, 0, .05, .05)])
        blade(s, "Nacelle/Wing", "Obsidian", [(-5.2, 1.6, .1, 2., .3), (-5.6, 4., .1, 1.8, .26)], "Brass")
        drive(s, "Pod", -11.9, 4.3, 0, .95)
        blade(s, "Nacelle/Fin", "Aurum", [(-7.4, 4.8, .8, 1.6, .14), (-10.4, 5.9, 3.1, .7, .05)], "Bone")
        gun(s, "Chin", .6, 4.3, -1.1, 4., .18)
        hull(s, (-11.8, 4.3, 0, 1.2, 1.2), (.4, 4.3, -.1, .5, .8))
    hull(s, (-12., 0, 0, 1.6, 1.3), (-4., 0, .4, 2.5, 2.2), (2.6, 0, 0, 1.1, 1.), (13., 0, 0, 1., 1.))


def eclipse(s):
    steps = 16 if s.fine else 8
    with s.pair():
        wide, tall = lambda a: 2.75 * min(1., (a - 20) / 100), lambda a: .88 * min(1., (a - 20) / 90)
        s.put("Moon/Crescent", "Aurum", sweep([(x + 5.5 * max(0., 1 - a / 90) ** 1.2, y * (1 + .25 * max(0., 1 - abs(a - 70) / 60)), z, w, h) for a, (x, y, z, w, h) in
                                               ((28 + 152 * i / steps, p) for i, p in enumerate(curve(-1., 7.2, wide, tall, 28, 180, steps)))], n=6, smooth=False))
        blade(s, "Moon/Strut", "Obsidian", [(-1.4, 2.8, 0, .6, .3), (-5., 6., 0, .6, .3)], "Violet")
        gun(s, "Horn", 12.6, 4.6, -.6, 5.4, .24)
        drive(s, "Side", -11.9, 3.6, 0, .92)
        lamps(s, "Moon/Port", [(-1. + 6.3 * cos(radians(a)), 6.3 * sin(radians(a)), .74) for a in range(70, 176, 15)], (.4, .4, .2))
        hull(s, (-9.4, 3., 0, 3., .9), (-3., 7.2, 0, 2.6, .8), (9., 5., -.2, 1.4, .6))
    s.put("Disc/Hull", "Obsidian", vertical(spindle([(-.95, 2.2), (-.25, 3.9), (.25, 3.9), (1., 2.3)], n=24 if s.fine else 12)).transform(lambda x, y, z: (x + .3, y, z)))
    s.put("Disc/Corona", "Violet", vertical(spindle([(-.1, 4.), (.1, 4.)], n=24 if s.fine else 12)).transform(lambda x, y, z: (x + .3, y, z)))
    s.put("Disc/Keel", "Obsidian", block((-3.9, 0, 0), (4.6, 1.6, .7), .1, .3))
    canopy(s, .8, 1.1, 2.8, .9, .9)
    drive(s, "Core", -13., 0, 0, 1.15)
    hull(s, (-3.6, 0, 0, 1.6, .8), (.3, 0, .3, 4., 1.5), (4.2, 0, 0, 1.4, .8))


def obelisk(s):
    gem(s, "Hull/Monolith", "Aurum", [(-25.4, 0, 0, 7., 6.8), (-23., 0, 0, 7.6, 7.2), (16., 0, 0, 6.2, 5.8), (17., 0, 0, 6.1, 5.7)])
    gem(s, "Hull/Point", "Bone", [(17., 0, 0, 5.9, 5.5), (32., 0, 0, .1, .1)])
    for i, (x, w) in enumerate(((-12., 7.3), (3., 6.9), (16.2, 6.3))):
        gem(s, f"Hull/Band_{i}", "Obsidian", [(x - .8, 0, 0, w, w * .96), (x + .8, 0, 0, w, w * .96)])
    pyramid(s, "Citadel", [(-21.5, -5.4, 4.9, 5.8, 8.6, "Aurum"), (-20., -7.6, 3.6, 8.5, 10.5, "Obsidian"), (-18.6, -10.4, 2.4, 10.4, 12.2, "Aurum")])
    crystal(s, "Citadel/Beacon", -14., 0, 13.4, 3., .5, True)
    s.put("Hull/Trench", "Violet", block((9.5, 0, 6.15), (10., 1., .9)))
    turret(s, "Deck", -3., 0, 6.4, .8)
    with s.pair():
        blade(s, "Hull/Buttress", "Aurum", [(-16., 7., -.6, 4., .6), (-3., 8.2, -.6, 1.6, .5), (10., 6.2, -.6, .2, .1)], "Bone")
        turret(s, "Flank", -3., 8., -.2, .8)
        blade(s, "Stern/Fin", "Aurum", [(-20., 5.4, 5., 4.6, .4), (-25.5, 7.6, 10.5, 2.8, .3), (-30., 9., 15.6, 1.1, .1)], "Bone")
        blade(s, "Stern/Skeg", "Obsidian", [(-20., 5.4, -5., 4.4, .4), (-29., 8.4, -12., 1.2, .1)])
        drive(s, "Upper", -31.6, 3.1, 2.9, 2.35)
        drive(s, "Lower", -31.6, 3.1, -2.9, 2.35)
        hull(s, (-29., 8., 10., 1.6, 5.), (-17., 5., 7., 2., 2.))
    hull(s, (-31.4, 0, 0, 6.2, 6.), (-22., 0, 0, 9., 7.4), (-1., 0, 0, 9., 7.), (17., 0, 0, 6., 5.8), (31., 0, 0, .6, .6))


def corona(s):
    gem(s, "Hull/Body", "Aurum", [(-32., 0, -.6, 6.6, 3.6), (-20., 0, -.9, 9.4, 4.8), (4., 0, -.9, 8.6, 4.4), (15., 0, -.7, 6., 3.2), (30., 0, -.4, 3.1, 1.8), (43., 0, -.3, .1, .1)])
    gem(s, "Hull/Keel", "Obsidian", [(-30., 0, -3.4, 4., 2.4), (-8., 0, -4.2, 5.4, 3.2), (18., 0, -2.4, 2.6, 1.6)])
    n = 28 if s.fine else 14
    for name, mat, rows in (("Drum", "Aurum", [(2., 12.6), (3.4, 12.6), (5.4, 11.4)]), ("Gallery", "Obsidian", [(5., 9.8), (7.6, 8.8)]), ("Dome", "Amethyst", [(7., 7.4), (8.9, 6.4), (10.6, 4.6), (11.8, 1.8), (12.1, .3)])):
        s.put("Sun/" + name, mat, vertical(spindle(rows, n=n)).transform(lambda x, y, z: (x - 6., y, z)))
    turret(s, "Prow", 16., 0, 2.3, .95)
    with s.pair():
        for i, (a, length, w, h, mat) in enumerate(((52, 27., 3.3, 1.15, "Aurum"), (74, 24., 1.9, .7, "Obsidian"), (94, 34.5, 3.3, 1.15, "Aurum"), (113, 27., 1.9, .7, "Obsidian"), (130, 37.5, 3.3, 1.15, "Aurum"), (147, 29., 1.9, .7, "Obsidian"))):
            c, d = cos(radians(a + 4)), sin(radians(a + 4))
            path = [(-6. + c * length * u, d * length * u, 1.1, w * k, h * k) for u, k in ((.24, .8), (.52, 1.), (.78, .7), (1., .05))]
            blade(s, f"Ray/Blade_{i}", mat, path, "Bone" if mat == "Aurum" else "Violet")
        turret(s, "Ray", -7.5, 17., 2.1, 1.)
        blade(s, "Hull/Spur", "Aurum", [(16., 4.6, -.1, 2.8, .6), (26., 7.4, -.2, 1.8, .4), (34.5, 6.8, -.3, .1, .05)], "Bone")
        drive(s, "Inner", -42.4, 2.95, .9, 2.6, 4.)
        drive(s, "Outer", -39.6, 8.6, -.5, 2.1, 4.4)
        blade(s, "Stern/Fin", "Aurum", [(-28., 4.4, 3.4, 5.6, .4), (-35.5, 7.4, 9., 3.4, .3), (-41., 9.2, 13.5, 1.2, .1)], "Bone")
        hull(s, (-28., 22., 1.1, 3., 1.2), (-6., 24., 1.1, 9., 1.6), (8., 16., 1.1, 3., 1.2))
    hull(s, (-42., 0, 0, 10., 3.), (-18., 0, 1., 12.4, 7.), (6., 0, 1., 11., 6.), (30., 0, -.4, 3.4, 2.), (42., 0, -.3, .4, .4))


def zenith(s):
    gem(s, "Hull/Arrow", "Aurum", [(-50., 0, 0, 17., 7.), (-44., 0, 0, 23., 8.6), (-28., 0, 0, 25., 9.), (-4., 0, 0, 19., 8.), (14., 0, -.2, 13.6, 6.6), (24., 0, -.2, 10.4, 5.)])
    gem(s, "Hull/Keel", "Obsidian", [(-48., 0, -5., 9., 4.), (-20., 0, -6., 11., 4.6), (16., 0, -4.6, 6., 3.)])
    pyramid(s, "Pyramid", [(-43., -1., 13., 7., 11.2, "Aurum"), (-39.5, -6.6, 9.8, 11., 14.8, "Obsidian"), (-36., -12., 7.2, 14.6, 18.2, "Aurum"), (-32.6, -16.6, 4.9, 18., 21.4, "Obsidian")])
    crystal(s, "Pyramid/Sun", -24.6, 0, 25.8, 9., 1.8, True)
    s.put("Prong/Beam", "Violet", spindle([(20., .7), (47., .4)], n=8, z=-.2))
    s.mount("Weapon_Siege", (52., 0, -.2))
    drive(s, "Core", -61.6, 0, -.4, 4.1)
    with s.pair():
        gem(s, "Prong/Blade", "Aurum", [(16., 7., .1, 4.6, 4.6), (47., 5., -.1, 2.7, 2.5)])
        gem(s, "Prong/Tip", "Bone", [(47., 5., -.1, 2.6, 2.4), (62., 2.8, -.2, .1, .1)])
        gem(s, "Prong/Band", "Obsidian", [(30., 6.1, 0, 3.8, 3.7), (32., 6., 0, 3.7, 3.6)])
        blade(s, "Wing/Stern", "Aurum", [(-34., 20., .2, 12., 1.5), (-42., 30., .2, 7., 1.), (-54., 38., .3, 2., .2)], "Bone")
        turret(s, "Prong", 22.5, 7., 4.2, 1.3)
        turret(s, "Pyramid", -4., 8.2, 11., 1.2)
        for i, (x, y, z, k) in enumerate(((-37.5, 16.8, 4.6, 1.5), (-19., 15., 4.8, 1.5), (-5., 11.6, 5.4, 1.3))):
            turret(s, f"Broadside_{i}", x, y, z, k, socket=False)
        blade(s, "Stern/Fin", "Aurum", [(-42., 9., 6., 7.4, .6), (-51.5, 13., 14., 4.6, .4), (-60., 15.6, 20.5, 1.6, .15)], "Bone")
        drive(s, "Inner", -60., 9.6, .2, 3.3, 3.8)
        drive(s, "Outer", -56.5, 17., .1, 2.5, 4.)
        hull(s, (20., 7.4, 0, 4.8, 4.8), (60., 3., -.2, .6, .6))
        hull(s, (-54., 34., .2, 2.4, 1.), (-26., 20., .2, 4., 1.8))
    hull(s, (-61., 0, 0, 16., 4.6), (-44., 0, 3., 23., 12.), (-20., 0, 3., 22., 12.), (22., 0, 0, 11., 5.6))


def solstice(s):
    steps = 18 if s.fine else 9
    gem(s, "Spine/Body", "Aurum", [(-58., 0, -.6, 8.8, 5.8), (-30., 0, -.8, 11.4, 6.8), (14., 0, -.8, 10.4, 6.2), (41., 0, -.6, 7.8, 4.6), (56., 0, -.5, 4.8, 2.9)])
    gem(s, "Spine/Prow", "Bone", [(56., 0, -.5, 4.6, 2.8), (74., 0, -.4, .2, .2)])
    gem(s, "Spine/Keel", "Obsidian", [(-50., 0, -5., 5., 3.6), (-10., 0, -5.6, 6., 4.), (36., 0, -3.6, 3.6, 2.4)])
    pyramid(s, "Command", [(-36., 11., 7.6, 4.6, 10.2, "Aurum"), (-31.5, 3., 5.6, 10., 13.6, "Obsidian"), (-27., -7., 3.8, 13.4, 16.8, "Aurum")])
    crystal(s, "Command/Sun", -16., 0, 20.0, 7., 1.3, True)
    with s.pair():
        aft_w, aft_h = lambda a: max(.25, 10. * min(1., (a - 55) / 90)), lambda a: max(.2, 4. * min(1., (a - 55) / 90))
        fore_w, fore_h = lambda a: max(.25, 7.4 * (1 - a / 105)), lambda a: max(.2, 3.2 * (1 - a / 105))
        s.put("Ring/Aft", "Aurum", sweep(curve(-4., 46., aft_w, aft_h, 58, 180, steps), n=6, smooth=False))
        s.put("Ring/Fore", "Aurum", sweep(curve(10., 33., fore_w, fore_h, 0, 100, steps, .2), n=6, smooth=False))
        for i, (p, q) in enumerate((((-36., 9.), (-36.5, 27.)), ((-10., 10.), (-16., 40.)), ((28., 8.6), (30.5, 21.)), ((11., 9.6), (13.5, 32.)))):
            blade(s, f"Ring/Spoke_{i}", "Obsidian", [(*p, 0, 2.6, 1.3), (*q, 0, 2.3, 1.1)], "Violet")
        for label, x, y, w in (("Fore", -14.5, 57., 19.), ("Aft", -38.5, 50., 16.)):
            s.put(f"Hangar/{label}", "Aurum", block((x, y - 7.5, .2), (w, 15., 10.4), 1., 2.))
            s.put(f"Hangar/{label}_Roof", "Obsidian", block((x, y - 7.5, 5.9), (w * .8, 11., 1.8), .4, 1.5))
            s.put(f"Hangar/{label}_Mouth", "Violet", block((x, y - .2, .2), (w - 7., 1., 5.)))
            s.mount("Bay_" + label, (x, y + 1.4, .2), 90)
            hull(s, (x - w / 2, y - 7.5, .4, 7.5, 6.), (x + w / 2, y - 7.5, .4, 7.5, 6.))
        turret(s, "Command", 6., 4., 10., 1.)
        for label, y, x, r in (("Inner", 5.2, -73.4, 3.9), ("Mid", 15.2, -72., 3.6), ("Outer", 24.6, -66.5, 3.1)):
            drive(s, label, x, y, 0, r, 3.9)
        blade(s, "Stern/Fin", "Aurum", [(-50., 12., 3., 7., .6), (-59., 14.5, 11., 4.6, .4), (-68., 16.4, 17.5, 1.8, .15)], "Bone")
        lamps(s, "Ring/Port", [(-4. + 46. * cos(radians(a)), 46. * sin(radians(a)), 3.4) for a in range(100, 176, 9)], (1.4, 1.4, 1.))
        hull(s, (-58., 14., 0, 14., 4.), (-36., 36., 0, 9., 3.6))
        hull(s, (12., 32., .2, 3., 1.6), (40., 14., .2, 9., 3.))
    hull(s, (-73., 0, 0, 18., 4.2), (-30., 0, 3., 11.6, 13.), (12., 0, 1., 10.6, 9.), (56., 0, -.5, 5., 3.), (73., 0, -.4, .5, .5))


def helios(s):
    n = 24 if s.fine else 12

    def drum(name, mat, rows):
        s.put(name, mat, vertical(spindle(rows, n=n, smooth=False)))

    drum("Palace/Rim", "Aurum", [(-4.2, 46.), (-1.6, 48.5), (1.2, 48.5), (4.1, 46.)])
    for i, (r, z0, z1, lean, mat) in enumerate(((44., 4., 11.5, 5., "Aurum"), (36., 11.5, 18., 4.4, "Obsidian"), (28.5, 18., 24.5, 4., "Aurum"), (21.5, 24.5, 30., 3.4, "Obsidian"), (15.5, 30., 36., 2.6, "Aurum"))):
        drum(f"Palace/Step_{i}", mat, [(z0 - .3, r), (z1, r - lean)])
        if s.fine:
            for k in range(20):
                a = (k + .5) * tau / 20
                q = (r - lean * .5) * .995
                s.put(f"Palace/Window_{i}_{k}", "Violet", block((q * cos(a), q * sin(a), (z0 + z1) / 2), (1.4, 1.4, 1.)))
    for i, (r, z0, z1, lean, mat) in enumerate(((38., -4., -10.5, 7., "Obsidian"), (28., -10.5, -17.5, 7.5, "Aurum"), (17.5, -17.5, -25., 7.5, "Obsidian"))):
        drum(f"Palace/Root_{i}", mat, [(z1, r - lean), (z0 + .3, r)])
    crystal(s, "Palace/Drop", 0, 0, -33., 20., 4.2, True)
    drum("Sun/Ball", "Amethyst", [(47.5 - 10. * cos(pi * k / 8), max(.4, 10. * sin(pi * k / 8))) for k in range(9)])
    for i in range(8 if s.fine else 4):
        a = (i + .5) * tau / (8 if s.fine else 4)
        path = [(r * cos(a), r * sin(a), z, .6, .6) for r, z in ((8.2, 35.), (11.4, 41.), (12., 47.), (9., 54.5), (3.8, 59.))]
        s.put(f"Sun/Claw_{i}", "Aurum", sweep(path, n=5, smooth=False))
    drum("Sun/Finial", "Brass", [(57., 3.2), (59., 1.2), (66., .1)])
    for a, label in ((0, "Bow"), (180, "Stern")):
        c = 1 if a == 0 else -1
        s.put(f"Spoke/{label}", "Obsidian", block((c * 57.5, 0, 0), (24., 8., 4.6), .8))
    blade(s, "Pier/Bow", "Aurum", [(77., 0, 0, 6.4, 3.), (84., 0, 0, 5.2, 2.5), (100., 0, 0, .3, .25)], "Bone")
    turret(s, "Bow", 82.5, 0, 2.5, 1.5)
    drive(s, "Station", -99.2, 0, 0, 5.4, 3.6)
    with s.pair():
        s.put("Ring/Band", "Aurum", sweep(curve(0, 74., 6.4, 3.6, 0, 180, 30 if s.fine else 18), n=6, smooth=False))
        for i, a in enumerate((45, 90, 135)):
            c, d = cos(radians(a)), sin(radians(a))
            blade(s, f"Spoke/Side_{i}", "Obsidian", [(46. * c, 46. * d, 0, 4.4, 2.5), (69. * c, 69. * d, 0, 3.6, 2.1)], "Violet")
            blade(s, f"Pier/Side_{i}", "Aurum", [(77. * c, 77. * d, 0, 6.4, 3.), (84. * c, 84. * d, 0, 5.2, 2.5), (100. * c, 100. * d, 0, .3, .25)], "Bone")
        s.mount("Weapon_Flank", (0, 101., 0), 90)
        hull(s, (-66., 24., 0, 16., 3.8), (-24., 62., 0, 18., 3.8), (24., 62., 0, 18., 3.8), (66., 24., 0, 16., 3.8))
    hull(s, (-98., 0, 0, 6., 6.), (-46., 0, 0, 10., 8.), (0, 0, 0, 48., 24.), (46., 0, 0, 10., 8.), (98., 0, 0, 1., 1.))
    s.hulls.append(vertical(spindle([(10., 40.), (35., 15.), (60., 10.)], n=10, smooth=False)))
