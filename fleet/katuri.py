"""Katuri hulls. Sweep paired limbs around a central sensory and propulsion core."""

from math import cos, sin, tau

from .geometry import loft, oval, shell, spindle, sweep


def curve(points, samples):
    """Catmull-Rom through uneven cross-sections, including the two endpoints."""
    path = [points[0], *points, points[-1]]
    rows = []
    for i in range(len(points) - 1):
        for j in range(samples):
            t = j / samples
            row = []
            for a, b, c, d in zip(*path[i:i + 4]):
                tangent = (c - a) * .5
                q = a - 2.5 * b + 2 * c - .5 * d
                r = 1.5 * (b - c) + .5 * (d - a)
                row.append(b + t * (tangent + t * (q + t * r)))
            rows.append(tuple(row))
    return rows + [points[-1]]


def limb(s, name, mat, path, *, detail=False, power=1.):
    if detail and not s.fine:
        return
    n = (8 if detail else 14) if s.fine else 8
    s.put(name, mat, sweep(curve(path, 3 if s.fine else 1), n=n, power=power))


def seed(s, name, mat, centre, radii, *, detail=False):
    if detail and not s.fine:
        return
    n = (12 if detail else 20) if s.fine else 10
    s.put(name, mat, oval(centre, radii, n=n, steps=n // 2))


def drive(s, label, x, y, z, r):
    # Recessed, three-layer aperture with fluted blue petals.
    def ring(name, mat, rows):
        profile = [(x + a * r, b * r, c * r) for a, b, c in rows]
        s.put(f"Drive/{label}_{name}", mat, spindle(profile, y, z, n=20 if s.fine else 10))

    ring("Mantle", "Tendon", [(0, .8, .91), (.78, .97, 1.16), (1.87, .7, .74)])
    ring("Aperture", "Ocellus", [(-.14, .45, .62), (-.01, .69, .79), (.27, .73, .85)])
    ring("Source", "Pearl", [(-.18, .19, .45), (-.12, .32, .52)])
    ring("Sheath", "Indigo", [(.42, 1., 1.15), (.95, 1.09, 1.19), (1.42, .97, 1.)])
    if s.fine:
        for i in range(8):
            angle = i * tau / 8

            def petal(u, v, w):
                return x + u * r, y + r * (v * cos(angle) - w * sin(angle)), z + r * (
                    1.14 * v * sin(angle) + w * cos(angle))

            mesh = loft([(-.08, .74, 0, .09, .12), (.29, .89, 0, .19, .28),
                         (.91, .99, 0, .16, .33), (1.74, .82, 0, .06, .095)], n=8)
            s.put(f"Drive/{label}_Petal_{i}", "Indigo" if i % 2 else "Wine",
                  mesh.transform(petal))
    s.mount("Engine_" + label, (x - .21 * r, y, z), 180)


def eye(s, x, z, r):
    """A turquoise lens in an almond-shaped socket, tapering toward the nose."""
    def lens(name, mat, profile):
        stations = [(x + a * r, 0, z + b * r, w * r, h * r) for a, b, w, h in profile]
        s.put("Crown/" + name, mat, loft(curve(stations, 3 if s.fine else 1), n=20 if s.fine else 10))

    lens("Basin", "Tendon", [(-1.68, -.15, .12, .18), (-.78, .04, .94, .42),
                             (.22, -.04, 1., .54), (1.03, -.19, .68, .47), (1.48, -.35, .15, .19)])
    lens("Setting", "Gold", [(-1.43, -.03, .15, .15), (-.68, .16, .87, .41),
                              (.29, .09, .94, .49), (1.14, -.21, .53, .42), (1.4, -.31, .12, .18)])
    iris = [(-1.29, .11, .13, .11), (-.54, .33, .71, .59),
            (.31, .31, .84, .64), (1., .06, .51, .49), (1.35, -.27, .11, .17)]
    lens("Iris", "Ocellus", iris)
    if s.fine:
        # Project the two light pipes directly along the varying canopy surface.
        rows = curve(iris, 3)[1:-1]
        z_at = {x + a*r: z + b*r for a, b, _, _ in rows}
        track = [(x + a*r, w*r*1.017, h*r*1.017) for a, _, w, h in rows]
        with s.pair():
            strip = shell(track, (34, 39), n=2, inset=.88)
            s.put("Crown/Filament", "Pearl", strip.transform(lambda u, v, w: (u, v, w + z_at[u])))


def emitter(s, label, x, y, z, r):
    s.put("Sting/" + label + "_Throat", "Tendon",
          spindle([(x - 3*r, 1.21*r), (x - 1.6*r, 1.25*r), (x, .79*r)], y, z, n=12))
    s.put("Sting/" + label + "_Ring", "Gold",
          spindle([(x - 1.1*r, 1.2*r), (x - .55*r, 1.14*r), (x, .92*r)], y, z, n=12))
    s.put("Sting/" + label + "_Light", "Pearl",
          spindle([(x - .2*r, .78*r), (x + .16*r, .51*r)], y, z, n=12))
    s.mount("Weapon_" + label, (x + .24*r, y, z))


def vesper(s):
    # A shallow fork with a high sensory lens, broad at the engines.
    seed(s, "Body/Heart", "Wine", (-1.24, 0, -.05), (3.16, 1.94, 1.12))
    seed(s, "Body/Throat", "Carapace", (-.24, 0, -.19), (2.49, 1.66, 1.07))
    drive(s, "Core", -4.85, 0, -.02, .87)
    limb(s, "Body/Keel", "Tendon", [(-3.99, 0, -.24, .69, .48), (-1.21, 0, -.74, .82, .76),
                                      (.77, 0, -.82, .74, .64), (2.07, 0, -.55, .28, .36)])
    limb(s, "Body/Crest", "Vermilion", [(-3.74, 0, .21, .4, .58), (-2.67, 0, .68, .72, .76),
                                         (-1.83, 0, .79, .61, .8), (-.23, 0, .72, .23, .42)])
    eye(s, .76, .64, 1.31)
    with s.pair():
        drive(s, "Wing", -4.1, 3.03, .17, .7)
        limb(s, "Body/Strut", "Indigo", [
            (-3.65, 3.11, .2, .62, .68), (-2.57, 2.89, .22, .77, .77),
            (-1.38, 1.77, .07, .86, .83), (-.63, .8, 0, .54, .7)])
        limb(s, "Mantle/Claw", "Carapace", [
            (-3.53, 2.97, .23, .42, .61), (-2.26, 2.53, .26, .95, .97),
            (-.63, 1.92, .15, .99, 1.01), (1.63, 1.98, 0, .75, .7),
            (3.47, 2.41, -.16, .52, .47), (4.72, 2.34, -.22, .15, .15)])
        limb(s, "Mantle/Cheek", "Vermilion", [
            (-2.61, 2.44, .68, .21, .31), (-1.72, 2.08, .82, .63, .55),
            (-.59, 1.65, .71, .51, .52), (.63, 1.57, .41, .32, .37),
            (2.64, 2.13, .08, .041, .12)])
        limb(s, "Mantle/Inner", "Wine", [
            (-1.23, 1.36, -.24, .69, .73), (.48, 1.54, -.25, .65, .68),
            (2.1, 1.75, -.34, .54, .58), (3.31, 1.96, -.31, .36, .34),
            (4.17, 2.27, -.23, .11, .13)])
        emitter(s, "Tusk", 4.77, 2.34, -.22, .195)
        limb(s, "Mantle/Spur", "Carapace", [
            (-3.24, 3.26, .09, .41, .51), (-2.04, 3.41, .01, .59, .54),
            (-1.08, 3.44, -.09, .39, .35), (.82, 3.38, -.4, .036, .064)])
        limb(s, "Mantle/SpurLine", "Gold", [
            (-2.62, 3.64, .29, .08, .09), (-1.69, 3.74, .26, .11, .13),
            (-.57, 3.63, .042, .058, .07), (.74, 3.38, -.36, .02, .029)], detail=True)
        limb(s, "Mantle/Brow", "Gold", [
            (-1.43, 2.34, 1.21, .055, .061), (-.31, 1.82, 1.097, .08, .095),
            (1.34, 1.85, .72, .06, .06), (3.04, 2.23, .397, .012, .04)], detail=True)
        limb(s, "Body/Fin", "Vermilion", [
            (-3.11, 1.08, -.5, .25, .17), (-1.81, 1.28, -.81, .39, .51),
            (-.29, 1.22, -.8, .33, .42), (1.61, .84, -.83, .069, .091)])
        for i in range(4):
            seed(s, f"Body/Pore_{i}", "Ocellus", (-3.11 + .32*i, 1.19 + .025*i, .66 + .061*i),
                 (.115, .163, .19), detail=True)
        s.hulls.append(spindle([(-4.14, .68, .71), (-1.74, 1.12, 1.26),
                                (1.05, 1., .97), (4.75, .24, .38)], 2.39, .04, n=8))
    s.hulls.append(spindle([(-4.97, .72, .85), (-1.13, 1.81, 1.61), (.88, 1.67, 1.71),
                            (2.29, .52, .68)], n=8))


def sickle(s):
    # The recoil mass sits aft of the two converging crescents. Keep the centre open.
    drive(s, "Core", -5.06, 0, .05, 1.07)
    seed(s, "Body/Yolk", "Tendon", (-2.47, 0, .18), (2.43, 2.26, 1.45))
    seed(s, "Body/Breast", "Carapace", (-2.77, 0, -.33), (1.69, 2.42, 1.29))
    seed(s, "Body/Hood", "Wine", (-2.42, 0, .52), (1.68, 1.83, 1.14))
    eye(s, -1.75, .97, 1.11)
    limb(s, "Sting/Spine", "Indigo", [
        (-3.81, 0, -.43, .48, .53), (-2.13, 0, -1.03, .73, .86),
        (-.64, 0, -.77, .77, .76), (.61, 0, -.17, .53, .59), (1.23, 0, .07, .27, .33)])
    emitter(s, "Spine", 1.49, 0, .12, .39)
    with s.pair():
        limb(s, "Body/Hip", "Indigo", [
            (-3.79, 1.04, .16, .61, .85), (-3.22, 2.16, .01, .97, .98),
            (-2.04, 3.19, -.03, 1.01, 1.19), (-.33, 3.81, -.12, .73, .81)])
        limb(s, "Mantle/Crescent", "Carapace", [
            (-3.48, 1.71, .33, .71, .68), (-2.61, 3.01, .37, 1., 1.17),
            (-1.24, 3.87, .41, 1.12, 1.12), (.57, 4.12, .24, .93, .91),
            (2.08, 3.94, .08, .74, .79), (3.61, 3.16, -.2, .53, .56),
            (4.39, 2.22, -.51, .28, .34), (4.53, 1.66, -.86, .078, .094)])
        limb(s, "Mantle/Hook", "Wine", [
            (-.66, 3.58, -.1, .61, .76), (1.01, 3.73, -.13, .77, .71),
            (2.46, 3.31, -.33, .56, .51), (3.32, 2.45, -.61, .43, .36),
            (3.7, 1.44, -.87, .045, .062)])
        limb(s, "Mantle/Shield", "Vermilion", [
            (-3.39, 2.03, .61, .33, .54), (-2.34, 3.08, .89, .78, .84),
            (-.76, 3.74, .97, .71, .65), (1.08, 3.98, .83, .4, .44),
            (2.84, 3.51, .39, .027, .11)])
        limb(s, "Mantle/Serration", "Gold", [
            (-2.21, 3.02, 1.61, .084, .115), (-1.03, 3.59, 1.62, .106, .081),
            (.21, 3.86, 1.42, .103, .096), (1.19, 3.96, 1.19, .035, .061)], detail=True)
        limb(s, "Body/Frill", "Wine", [
            (-4.65, 1.93, .08, .046, .085), (-3.63, 2.68, .21, .59, .64),
            (-2.47, 3.04, .35, .59, .94), (-1.81, 3.44, .44, .17, .37)])
        limb(s, "Body/Fold", "Vermilion", [
            (-3.18, 1.13, -.81, .38, .56), (-2.08, 1.34, -.47, .57, .81),
            (-.35, 1.8, .03, .42, .55), (1.08, 2.11, .26, .07, .08)])
        seed(s, "Body/Gill", "Wine", (-2.08, 1.87, 1.06), (.68, .59, .43))
        seed(s, "Body/GillLight", "Ocellus", (-1.93, 1.83, 1.23), (.48, .37, .31))
        for i in range(5):
            x = -.58 + i * .58
            y = 3.01 + .05 * i - .038 * i * i
            limb(s, f"Mantle/Tooth_{i}", "Indigo", [
                (x - .37, y + .81, .34, .18, .34),
                (x, y + .23, .03, .19, .31), (x + .63, y - .35, -.31, .035, .052)], detail=True)
            seed(s, f"Mantle/Pore_{i}", "Pearl", (x, y + .13, .24),
                 (.107, .135, .12), detail=True)
        s.hulls.append(spindle([(-4., .41, .61), (-1.24, 1.18, 1.3), (2.36, .86, 1.),
                                (4.51, .24, .55)], 3.36, .16, n=8))
    s.hulls.append(spindle([(-5.11, .71, .82), (-2.33, 2.65, 1.93), (1.4, .43, .69)], n=8))


def manta(s):
    limb(s, "Body/Arch", "Wine", [
        (-2.06, 0, .14, .43, .59), (-1.41, 0, .09, 2.31, 1.1),
        (-.29, 0, .11, 2.73, 1.23), (1.09, 0, .27, 1.32, .91),
        (2.54, 0, .56, .93, .83), (4.45, 0, .73, .48, .62)])
    limb(s, "Body/Proboscis", "Carapace", [
        (-1.28, 0, .24, .74, .89), (.11, 0, .48, 1.32, 1.06),
        (1.75, 0, .65, .93, .79), (3.86, 0, .74, 1.13, 1.18),
        (4.71, 0, .63, .82, .97), (5.14, 0, .61, .36, .5)])
    seed(s, "Crown/Mask", "Tendon", (4.51, 0, .91), (.77, .93, .81))
    eye(s, 4.13, 1.43, .78)
    limb(s, "Body/Ridge", "Vermilion", [
        (-1.67, 0, .68, .09, .27), (-.43, 0, 1.22, .61, .64),
        (1.39, 0, 1.19, .51, .44), (3.58, 0, 1.61, .27, .21)])
    with s.pair():
        drive(s, "Wing", -5.02, 3.02, -.08, .75)
        limb(s, "Body/Wing", "Carapace", [
            (-4.34, 3.31, .04, .68, .71), (-3.12, 3.38, .03, 1.04, 1.12),
            (-1.62, 2.94, .06, 1.19, 1.27), (-.05, 1.84, .16, 1.11, 1.2),
            (1.58, .92, .48, .69, .79), (3.5, .47, .73, .43, .52)])
        limb(s, "Mantle/Scapula", "Vermilion", [
            (-3.38, 3.29, .75, .26, .44), (-2.03, 2.92, .82, .91, .78),
            (-.91, 2.22, .89, .81, .71), (.69, 1.1, 1.01, .36, .36),
            (2.19, .64, 1.06, .062, .16)])
        limb(s, "Mantle/Keel", "Tendon", [
            (-3.87, 3.68, -.29, .6, .61), (-2.06, 3.48, -.49, .85, .86),
            (-.19, 2.46, -.44, .74, .63), (.81, 1.06, -.22, .32, .42)])
        limb(s, "Mantle/Strake", "Wine", [
            (-4.15, 3.89, -.01, .5, .52), (-2.9, 4.36, .13, 1.07, .93),
            (-1.34, 4.55, .44, .81, .76), (.37, 4.63, .85, .29, .32)])
        limb(s, "Mantle/Horn", "Carapace", [
            (-3.91, 4.04, .13, .55, .53), (-2.79, 4.6, .29, .86, .91),
            (-1.27, 4.82, .57, .71, .81), (.49, 4.82, .94, .46, .5),
            (1.23, 4.74, 1.04, .24, .34)])
        emitter(s, "Tip", 1.43, 4.74, 1.08, .34)
        limb(s, "Mantle/Vein", "Gold", [
            (-3.42, 4.24, 1.01, .05, .09), (-2.27, 4.73, 1.23, .11, .126),
            (-.82, 4.89, 1.4, .091, .077), (.27, 4.85, 1.44, .032, .046)], detail=True)
        limb(s, "Body/Stem", "Indigo", [
            (1.23, .9, .55, .47, .47), (2.19, 1.37, .45, .36, .41),
            (3.01, 2.06, .17, .38, .51)])
        seed(s, "Sting/Pod", "Tendon", (3.12, 2.17, .29), (.69, .71, .71))
        seed(s, "Sting/Gem", "Ocellus", (3.23, 2.18, .49), (.59, .63, .66))
        emitter(s, "Pod", 3.99, 2.16, .21, .24)
        for i in range(5):
            x = -2.95 + i * .55
            y = 2.39 - i * .28
            limb(s, f"Mantle/Rib_{i}", "Gold" if i == 0 else "Carapace", [
                (x - .34, y + 1.22, 1.16, .052, .08), (x + .19, y + .62, 1.51, .113, .13),
                (x + .28, y, 1.35, .08, .14), (x + .15, y - .48, .8, .025, .04)], detail=True)
            seed(s, f"Mantle/Sensor_{i}", "Ocellus", (-3.15 + i*.43, 3.98, .74 + i*.023),
                 (.115, .151, .176), detail=True)
        s.hulls.append(spindle([(-5.09, .71, .66), (-2.91, 1.66, 1.11),
                                (-.92, 1.89, 1.31), (1.38, .42, .57)], 3.46, .21, n=8))
        s.hulls.append(oval((3.11, 2.13, .32), (.83, .72, .82), n=8, steps=4))
    s.hulls.append(spindle([(-1.91, 1.25, .75), (-.46, 2.98, 1.51), (4.34, 1.36, 1.52),
                            (5.2, .37, .59)], 0, .41, n=8))


def brood_chamber(s, label, x, r):
    """Canted, banded egg chambers with opposed launch apertures."""
    def barrel(name, mat, profile):
        mesh = spindle([(a*r, b*r, c*r) for a, b, c in profile], n=24 if s.fine else 12)
        s.put(f"Brood/{label}_{name}", mat,
              mesh.transform(lambda a, b, c: (x - b, a, c)))

    barrel("Heart", "Tendon", [(-.23, .79, .64), (.92, .99, .77),
                              (1.66, .87, .69), (1.96, .55, .52)])
    barrel("Cocoon", "Carapace", [(.2, .88, .75), (.45, 1.01, .81), (.82, 1.05, .86),
                                  (1.17, 1.03, .79), (1.53, .88, .64), (1.78, .65, .56)])
    barrel("Skirt", "Wine", [(1.26, 1., .78), (1.47, .96, .73), (1.87, .73, .58)])
    barrel("Gasket", "Indigo", [(1.72, .79, .65), (1.91, .76, .61), (2., .66, .54)])
    barrel("Port", "Tendon", [(1.94, .61, .47), (2.095, .55, .42)])
    barrel("Veil", "Ocellus", [(2.06, .48, .34), (2.116, .44, .29)])
    s.mount("Bay_" + label, (x, 2.19*r, 0), 90)
    for i, dx in enumerate((-.56, .56)):
        limb(s, f"Brood/{label}_Strap{i}", "Indigo", [
            (x + dx*r, .54*r, .32*r, .13*r, .19*r),
            (x + dx*r, .87*r, .72*r, .14*r, .23*r),
            (x + dx*r, 1.49*r, .57*r, .17*r, .18*r),
            (x + dx*r, 2.13*r, .19*r, .075*r, .12*r)])
    if not s.fine:
        return
    barrel("Collar", "Gold", [(1.24, 1.02, .8), (1.29, 1.02, .81), (1.33, 1., .79)])
    barrel("Base", "Wine", [(.55, 1.05, .85), (.68, 1.062, .86), (.72, 1.05, .84)])
    for i in range(-2, 3):
        dx = i * .193
        limb(s, f"Brood/{label}_Flute_{i}", "Vermilion" if i else "Gold", [
            (x + dx*r, .64*r, (.78 - abs(dx)*.14)*r, .049*r, .063*r),
            (x + dx*r, .9*r, (.86 - abs(dx)*.12)*r, .087*r, .094*r),
            (x + dx*r, 1.22*r, (.77 - abs(dx)*.16)*r, .061*r, .073*r)], detail=True)
        seed(s, f"Brood/{label}_Spot_{i}", "Pearl", (x + dx*r, 2.112*r, .05*r),
             (.041*r, .036*r, .149*r), detail=True)


def chrysalis(s):
    # A long central nervous system carries two pairs of unequal egg chambers.
    limb(s, "Body/Sheath", "Tendon", [
        (-4.65, 0, 0, 1., .78), (-3.82, 0, 0, 1.26, 1.),
        (-1.63, 0, .04, 1.21, 1.22), (.39, 0, -.09, .95, .97),
        (2.39, 0, .01, 1.14, 1.06), (4.11, 0, .05, .78, .84),
        (4.92, 0, .21, .22, .39)], power=.68)
    drive(s, "Core", -5.21, 0, 0, .47)
    seed(s, "Crown/Mask", "Carapace", (3.49, 0, .16), (1.61, 1.07, .96))
    eye(s, 4.12, .7, .69)
    with s.pair():
        drive(s, "Wing", -5.04, .85, -.05, .408)
        brood_chamber(s, "Aft", -2.29, 1.77)
        brood_chamber(s, "Fore", 1.9, 1.39)
        limb(s, "Mantle/Fibre", "Wine", [
            (-4.44, .66, .35, .59, .66), (-2.28, .74, .41, .61, .93),
            (-.63, .73, .35, .56, .84), (1.89, .64, .37, .49, .85),
            (4.76, .4, .25, .17, .27)])
        limb(s, "Mantle/Stripe", "Gold", [
            (-4.23, .83, .78, .072, .076), (-2.36, .86, 1.29, .094, .145),
            (.26, .79, 1.13, .065, .134), (1.94, .73, 1.27, .074, .1),
            (4.43, .64, .62, .036, .064)])
        limb(s, "Mantle/Spur", "Indigo", [
            (-3.62, 1.48, -.35, .27, .38), (-1.46, 1.03, -.56, .49, .62),
            (.43, .68, -.61, .26, .52), (2.91, .87, -.36, .14, .21)])
        for label, x, r in (("Aft", -2.29, 1.77), ("Fore", 1.9, 1.39)):
            s.hulls.append(spindle([(-.17*r, .72*r, .65*r), (.78*r, 1.03*r, .85*r),
                                    (1.73*r, .91*r, .71*r), (2.09*r, .54*r, .43*r)], n=8)
                           .transform(lambda a, b, c: (x - b, a, c)))
    for i, x in enumerate((-3.9, -2.49, -1.08, .33, 1.74, 3.15)):
        z = 1.21 if i in (1, 2, 4) else 1.03
        seed(s, f"Crown/Scale_{i}", "Carapace", (x, 0, z), (1.03, .79, .54))
        seed(s, f"Crown/Shield_{i}", "Vermilion", (x + .19, 0, z + .18), (.74, .46, .42),
             detail=True)
        seed(s, f"Crown/Line_{i}", "Gold", (x + .29, 0, z + .53), (.49, .077, .098),
             detail=True)
        seed(s, f"Body/Scale_{i}", "Wine", (x, 0, -.91), (.89, .88, .4))
    s.hulls.append(spindle([(-5.24, 1.07, .72), (-2.41, 1.25, 1.78),
                            (2.11, 1.21, 1.68), (5.03, .45, .5)], n=8))
