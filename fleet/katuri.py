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


def nymph(s):
    """Ref 100 / U: Bulbous bio-courier with luminous dorsal dome and swept flank fins."""
    seed(s, "Body/Core", "Wine", (-.65, 0, -.06), (3.25, 1.92, 1.18))
    seed(s, "Body/Carapace", "Carapace", (.45, 0, .04), (2.95, 2.02, 1.16))
    seed(s, "Body/Belly", "Tendon", (-.35, 0, -.68), (2.85, 1.56, .68))
    # Prominent luminous cyan-teal dorsal capsule dome.
    seed(s, "Crown/Dome", "Ocellus", (.65, 0, .72), (1.68, 1.38, .82))
    seed(s, "Crown/Pearl", "Pearl", (.78, 0, 1.05), (.92, .74, .46))
    eye(s, 2.35, .48, .72)
    limb(s, "Body/Crest", "Vermilion", [
        (-3.55, 0, .28, .48, .54), (-2.15, 0, .72, .86, .76),
        (-.85, 0, .86, .72, .68), (.15, 0, .72, .42, .46)])
    drive(s, "Core", -4.45, 0, -.02, .94)
    s.mount("Sensor_Bow", (4.35, 0, .06))
    with s.pair():
        limb(s, "Body/Fin", "Indigo", [
            (-2.65, 1.45, -.04, .68, .74), (-1.25, 2.48, -.08, .86, .78),
            (.55, 2.95, -.08, .74, .58), (2.25, 2.35, -.1, .38, .34)])
        limb(s, "Mantle/Rim", "Vermilion", [
            (-1.95, 2.42, .22, .44, .46), (-.25, 3.12, .16, .62, .54),
            (1.45, 2.95, .04, .44, .38), (2.85, 2.02, -.08, .18, .22)])
        limb(s, "Mantle/Feeler", "Gold", [
            (2.25, 1.08, .06, .16, .18), (3.15, 1.24, .06, .13, .14),
            (3.98, .92, .06, .06, .08)])
        limb(s, "Mantle/Vein", "Gold", [
            (-2.15, 1.85, .72, .09, .1), (-.55, 2.38, .64, .11, .12),
            (.95, 2.42, .48, .08, .09)], detail=True)
        for i in range(3):
            seed(s, f"Body/Node_{i}", "Pearl", (-1.45 + i * .72, 2.55, .42),
                 (.14, .16, .16), detail=True)
        s.hulls.append(oval((.15, 2.35, -.02), (2.55, 1.05, .86), n=8, steps=4))
    s.hulls.append(spindle([(-4.52, .85, .92), (-.65, 2.15, 1.52), (2.35, 1.65, 1.18),
                            (4.05, .42, .46)], n=8))


def mite(s):
    """Ref 101 / V: Compact stubby scout interceptor with swept-back indigo crescent wings."""
    seed(s, "Body/Core", "Carapace", (-.35, 0, -.04), (3.05, 1.88, 1.26))
    seed(s, "Body/Shell", "Vermilion", (.45, 0, .28), (2.42, 1.54, .98))
    seed(s, "Body/Belly", "Tendon", (-.15, 0, -.64), (2.35, 1.48, .68))
    eye(s, 1.08, .78, 1.02)
    drive(s, "Core", -4.25, 0, 0, .92)
    emitter(s, "Spinal", 3.62, 0, -.08, .34)
    with s.pair():
        limb(s, "Body/Wing", "Indigo", [
            (-3.45, 2.18, -.08, .12, .18), (-2.65, 2.82, -.06, .68, .72),
            (-1.25, 3.38, -.02, .94, .84), (.55, 3.12, -.02, .78, .68),
            (1.95, 2.15, -.06, .34, .34), (2.48, 1.48, -.08, .09, .12)])
        limb(s, "Mantle/WingEdge", "Tendon", [
            (-3.42, 2.38, -.16, .08, .12), (-2.25, 3.38, -.14, .48, .48),
            (-.35, 3.74, -.12, .52, .48), (1.15, 3.05, -.1, .34, .32),
            (2.05, 2.08, -.08, .09, .12)])
        limb(s, "Mantle/Ridge", "Gold", [
            (-2.05, 3.15, .64, .09, .1), (-.25, 3.45, .62, .11, .11),
            (1.15, 2.78, .44, .07, .08)], detail=True)
        limb(s, "Body/Plate", "Wine", [
            (-2.45, 1.28, .16, .16, .22), (-1.45, 1.58, .22, .68, .64),
            (-.05, 1.66, .22, .72, .64), (1.28, 1.28, .14, .18, .2)])
        for i in range(3):
            seed(s, f"Mantle/Glow_{i}", "Ocellus", (-1.15 + i * .78, 3.15, .44),
                 (.18, .22, .24), detail=True)
        s.hulls.append(oval((-.55, 2.85, -.04), (2.75, 1.25, .92), n=8, steps=4))
    s.hulls.append(spindle([(-4.35, .82, .88), (-.35, 2.02, 1.56), (2.45, 1.35, 1.15),
                            (4.05, .32, .36)], n=8))


def scarab(s):
    """Ref 102 / W: Muscular twin-mandible light fighter framing an open nose notch."""
    seed(s, "Body/Thorax", "Wine", (-1.25, 0, -.04), (2.68, 2.38, 1.38))
    seed(s, "Body/Back", "Carapace", (-1.35, 0, .28), (2.32, 2.12, 1.18))
    seed(s, "Body/Belly", "Tendon", (-1.15, 0, -.78), (2.15, 1.76, .74))
    eye(s, .42, .68, .98)
    limb(s, "Body/Crest", "Vermilion", [
        (-3.65, 0, .38, .14, .18), (-2.45, 0, .88, .88, .78),
        (-.85, 0, .96, .74, .68), (.15, 0, .78, .24, .26)])
    with s.pair():
        drive(s, "Main", -4.45, 1.32, -.02, .74)
        # Thick curving forward pincer mandibles around open centre notch.
        limb(s, "Mantle/Mandible", "Carapace", [
            (-3.85, 1.85, .02, .22, .28), (-2.85, 2.55, .04, .82, .92),
            (-1.15, 3.05, .06, 1.08, 1.06), (.85, 3.05, .04, 1.04, .94),
            (2.45, 2.65, -.04, .78, .7), (3.82, 2.12, -.1, .42, .4)])
        limb(s, "Mantle/ClawCap", "Vermilion", [
            (-2.55, 2.75, .52, .28, .32), (-.85, 3.16, .66, .76, .66),
            (1.65, 2.86, .48, .58, .48), (3.45, 2.18, .18, .22, .22)])
        limb(s, "Mantle/InnerJaw", "Wine", [
            (-.95, 2.12, -.18, .48, .54), (1.15, 2.18, -.22, .58, .58),
            (2.95, 1.98, -.16, .34, .34)])
        limb(s, "Mantle/Ridge", "Gold", [
            (-1.85, 3.2, 1.24, .1, .12), (.15, 3.38, 1.32, .12, .14),
            (2.15, 2.92, .94, .1, .1)], detail=True)
        emitter(s, "Claw", 4.18, 2.08, -.1, .28)
        for i in range(4):
            seed(s, f"Mantle/Pore_{i}", "Ocellus", (-1.15 + i * .82, 3.25, .36),
                 (.16, .22, .22), detail=True)
        s.hulls.append(spindle([(-4.52, .72, .78), (-1.25, 1.25, 1.28),
                                (1.85, 1.05, 1.04), (4.22, .32, .38)], 2.65, 0, n=8))
    s.hulls.append(spindle([(-4.15, 1.45, 1.02), (-1.25, 2.55, 1.65),
                            (1.15, 1.45, 1.15)], n=8))


def wasp(s):
    """Ref 103 / X: Stinger rammer with luminous warhead bulb and diverging lance blades."""
    # Segmented abdomen leading into luminous forward warhead.
    limb(s, "Body/Abdomen", "Wine", [
        (-4.15, 0, -.04, .68, .66), (-2.95, 0, 0, 1.18, 1.02),
        (-1.45, 0, .02, 1.56, 1.22), (.05, 0, .04, 1.48, 1.14),
        (1.35, 0, 0, 1.08, .88)])
    seed(s, "Body/Core", "Tendon", (-1.85, 0, -.42), (2.15, 1.32, .88))
    # Luminous bulbous warhead.
    seed(s, "Crown/Warhead", "Ocellus", (.65, 0, .28), (1.72, 1.26, 1.02))
    seed(s, "Crown/CoreGlow", "Pearl", (1.65, 0, .18), (.88, .72, .62))
    drive(s, "Core", -4.75, 0, -.02, .78)
    s.mount("Ram_Warhead", (2.75, 0, .18))
    with s.pair():
        # Stubby swept mid-body fins with sleek tapered tips.
        limb(s, "Body/Fin", "Carapace", [
            (-2.65, 1.08, -.08, .18, .22), (-1.95, 2.38, -.14, .74, .58),
            (-.85, 2.88, -.16, .46, .38), (.22, 2.32, -.12, .1, .12)])
        # Dramatic forward-swept lance blades diverging around clear centreline.
        limb(s, "Sting/Lance", "Vermilion", [
            (.15, 1.08, .08, .44, .48), (1.35, 1.72, .08, .46, .42),
            (2.95, 2.48, .04, .34, .32), (4.65, 3.08, 0, .12, .12)])
        limb(s, "Sting/Edge", "Gold", [
            (.75, 1.44, .44, .14, .14), (2.15, 2.18, .38, .15, .14),
            (3.75, 2.82, .22, .09, .09)], detail=True)
        limb(s, "Body/Band", "Gold", [
            (-3.25, .62, .74, .12, .14), (-2.15, .98, .92, .14, .16),
            (-1.05, 1.15, .8, .12, .14)], detail=True)
        s.hulls.append(oval((-.95, 2.15, -.1), (1.55, 1.02, .68), n=8, steps=4))
        s.hulls.append(spindle([(0., .45, .48), (2.25, .42, .38), (4.68, .14, .14)], 2.08, .04, n=8))
    s.hulls.append(spindle([(-4.82, .72, .74), (-1.45, 1.68, 1.38), (1.25, 1.38, 1.12),
                            (2.58, .52, .52)], n=8))


def talon(s):
    """Ref 112 / z: Dramatic swept-back V-wing delta striker with elongated beak."""
    # Elongated central beak and tapered tail spine.
    limb(s, "Body/Spine", "Carapace", [
        (-4.35, 0, -.06, .18, .22), (-3.15, 0, -.02, 1.06, .92),
        (-1.45, 0, .02, 1.52, 1.2), (.45, 0, .06, 1.56, 1.24),
        (2.35, 0, .04, 1.28, 1.02), (3.95, 0, -.04, .82, .68),
        (4.95, 0, -.12, .22, .24)])
    limb(s, "Body/Belly", "Tendon", [
        (-3.65, 0, -.44, .18, .22), (-1.65, 0, -.78, 1.16, .66),
        (1.65, 0, -.62, .98, .54), (3.85, 0, -.26, .34, .26)])
    limb(s, "Crown/Ridge", "Vermilion", [
        (-3.35, 0, .58, .18, .22), (-1.25, 0, 1.12, .84, .54),
        (1.25, 0, 1.02, .68, .44), (2.25, 0, .78, .2, .22)])
    eye(s, 3.05, .64, .76)
    with s.pair():
        # Swept-back V-wing blades with tapered hooks and gold ridges.
        limb(s, "Mantle/Wing", "Carapace", [
            (1.38, 1.08, .02, .24, .28), (.45, 1.72, .04, .84, .74),
            (-1.25, 2.78, .04, 1.04, .82), (-2.85, 3.72, .02, .86, .68),
            (-4.25, 4.25, -.02, .32, .32), (-4.52, 3.85, -.04, .12, .16)])
        limb(s, "Mantle/WingCap", "Vermilion", [
            (.78, 1.38, .42, .22, .24), (-1.15, 2.65, .52, .72, .48),
            (-3.15, 3.78, .42, .42, .34), (-3.95, 4.08, .24, .14, .14)])
        limb(s, "Mantle/GoldVein", "Gold", [
            (.65, 1.48, .76, .1, .11), (-1.15, 2.68, .92, .14, .14),
            (-3.05, 3.78, .72, .11, .11)], detail=True)
        limb(s, "Mantle/UnderWing", "Wine", [
            (.45, 1.48, -.32, .42, .36), (-1.35, 2.55, -.36, .74, .48),
            (-3.15, 3.42, -.28, .42, .32)])
        # Tucked indigo stern drives.
        limb(s, "Drive/Pod", "Indigo", [
            (-3.85, 2.38, -.04, .68, .72), (-2.35, 2.08, -.04, .78, .78),
            (-1.15, 1.52, -.04, .58, .62)])
        drive(s, "Wing", -4.45, 2.42, -.04, .62)
        # Forward shoulder weapon emitters.
        limb(s, "Sting/Mount", "Indigo", [
            (-.25, 1.72, .08, .44, .46), (1.15, 1.62, .08, .42, .44)])
        emitter(s, "Wing", 2.08, 1.58, .08, .28)
        if s.fine:
            for i in range(4):
                seed(s, f"Mantle/Node_{i}", "Ocellus", (-.35 - i * .82, 2.35 + i * .44, .56),
                     (.14, .18, .16), detail=True)
        s.hulls.append(spindle([(-4.48, .92, .86), (-2.15, 1.56, 1.05),
                                (.95, .72, .68)], 2.65, 0, n=8))
    s.hulls.append(spindle([(-3.75, .95, .92), (-.25, 1.68, 1.42), (3.15, 1.25, 1.06),
                            (4.95, .28, .32)], n=8))


def nautilus(s):
    """Ref 121 / b: Long twin-tailed cruiser with lateral turret pods and bulbous cephalon."""
    # Narrow waist connecting tapered aft tail arch to large bulbous forward cephalon.
    limb(s, "Body/Waist", "Tendon", [
        (-3.05, 0, -.06, .22, .24), (-2.15, 0, -.04, .96, .82),
        (-.85, 0, -.02, 1.24, .98), (.65, 0, .02, 1.08, .92),
        (2.25, 0, .06, 1.48, 1.18), (3.85, 0, .04, 1.88, 1.28),
        (4.85, 0, -.04, .96, .74)])
    # Large bulbous forward cephalon head.
    seed(s, "Crown/Cephalon", "Wine", (3.25, 0, .14), (2.02, 2.12, 1.42))
    seed(s, "Crown/Carapace", "Carapace", (2.95, 0, .34), (1.72, 1.86, 1.24))
    seed(s, "Crown/Belly", "Tendon", (3.15, 0, -.58), (1.65, 1.68, .76))
    eye(s, 3.65, 1.18, .92)
    limb(s, "Body/BridgeSpine", "Carapace", [
        (-2.25, 0, .42, .18, .2), (-.95, 0, .72, .94, .64),
        (1.15, 0, .86, .82, .58), (2.65, 0, .92, .62, .48)])
    limb(s, "Body/GoldLine", "Gold", [
        (-1.55, 0, 1.08, .12, .12), (.05, 0, 1.38, .16, .14),
        (1.65, 0, 1.42, .14, .12)], detail=True)
    with s.pair():
        # Long sweeping aft tail limbs carrying outboard drives.
        limb(s, "Body/TailArch", "Carapace", [
            (-4.25, 2.18, .02, .72, .78), (-2.65, 2.48, .04, 1.06, 1.04),
            (-1.05, 2.02, .06, 1.04, 1.02), (.15, 1.08, .04, .78, .82)])
        limb(s, "Mantle/TailCap", "Vermilion", [
            (-3.75, 2.28, .54, .54, .48), (-2.15, 2.58, .72, .78, .58),
            (-.55, 2.04, .6, .64, .52)])
        limb(s, "Mantle/TailRim", "Wine", [
            (-3.95, 2.68, -.16, .48, .52), (-2.15, 2.95, -.22, .68, .62),
            (-.55, 2.22, -.2, .54, .52)])
        drive(s, "Wing", -4.88, 2.18, .02, .78)
        # Paired lateral turret pods midship.
        limb(s, "Body/TurretArm", "Indigo", [
            (.55, .92, .04, .44, .48), (.58, 1.98, .04, .52, .52)])
        seed(s, "Sting/Pod", "Indigo", (.58, 2.42, .08), (.76, .74, .68))
        seed(s, "Sting/PodGem", "Ocellus", (.65, 2.44, .48), (.56, .54, .42))
        emitter(s, "Turret", 1.48, 2.42, .08, .28)
        if s.fine:
            for i in range(4):
                limb(s, f"Crown/Rib_{i}", "Gold" if i == 0 else "Vermilion", [
                    (2.25 + i * .58, .55, 1.46, .11, .12),
                    (2.25 + i * .58, 1.52, 1.04, .12, .13),
                    (2.25 + i * .58, 2.02, .16, .1, .11)], detail=True)
            for i in range(4):
                seed(s, f"Mantle/TailNode_{i}", "Ocellus", (-3.15 + i * .68, 2.62, .64),
                     (.15, .18, .18), detail=True)
        s.hulls.append(spindle([(-4.95, .78, .82), (-2.35, 1.24, 1.22),
                                (.15, .78, .84)], 2.22, 0, n=8))
        s.hulls.append(oval((.68, 2.38, .08), (1.02, .86, .78), n=8, steps=4))
    s.hulls.append(spindle([(-2.55, .95, .86), (.65, 1.38, 1.25), (3.35, 2.15, 1.56),
                            (5.05, .68, .66)], n=8))


def calyx(s):
    """Ref 122 / d: Compact single-chambered Katuri escort carrier."""
    limb(s, "Body/Sheath", "Tendon", [
        (-4.15, 0, 0, 1.38, .92), (-2.65, 0, .02, 1.68, 1.22),
        (-.25, 0, .04, 1.62, 1.28), (2.25, 0, .04, 1.54, 1.18),
        (3.95, 0, .08, 1.04, .84), (4.85, 0, .14, .36, .42)], power=.66)
    seed(s, "Crown/Mask", "Carapace", (3.15, 0, .18), (1.72, 1.38, 1.08))
    eye(s, 3.65, .86, .82)
    for i, x in enumerate((-2.85, -1.35, .15, 1.65)):
        z = 1.18 if i in (1, 2) else 1.04
        seed(s, f"Crown/Scale_{i}", "Carapace", (x, 0, z), (1.08, 1.04, .58))
        seed(s, f"Crown/Shield_{i}", "Vermilion", (x + .14, 0, z + .2), (.78, .62, .46),
             detail=True)
        seed(s, f"Crown/Line_{i}", "Gold", (x + .22, 0, z + .54), (.46, .1, .11),
             detail=True)
        seed(s, f"Body/Scale_{i}", "Wine", (x, 0, -.92), (.96, 1.08, .44))
    with s.pair():
        drive(s, "Core", -4.78, .78, -.02, .56)
        brood_chamber(s, "Main", -.25, 2.02)
        limb(s, "Mantle/Fibre", "Wine", [
            (-3.85, .94, .38, .64, .72), (-1.45, 1.04, .44, .72, .92),
            (.95, .98, .42, .68, .88), (3.85, .64, .28, .28, .36)])
        limb(s, "Mantle/Stripe", "Gold", [
            (-3.55, 1.12, .86, .09, .1), (-.25, 1.18, 1.28, .12, .14),
            (3.45, .88, .72, .06, .08)])
        limb(s, "Mantle/Spur", "Indigo", [
            (-3.25, 1.48, -.38, .34, .42), (-.25, 1.38, -.58, .54, .64),
            (2.55, 1.18, -.38, .28, .34)])
        s.hulls.append(spindle([(-.22 * 2.02, .72 * 2.02, .65 * 2.02),
                                (.78 * 2.02, 1.03 * 2.02, .85 * 2.02),
                                (1.73 * 2.02, .91 * 2.02, .71 * 2.02),
                                (2.09 * 2.02, .54 * 2.02, .43 * 2.02)], n=8)
                       .transform(lambda a, b, c: (-.25 - b, a, c)))
    s.hulls.append(spindle([(-4.82, 1.42, .96), (-.25, 1.75, 1.82),
                            (3.15, 1.48, 1.48), (4.92, .48, .54)], n=8))


def citadel(s):
    """Ref 130 / j: Katuri crescent orbital defender outpost with luminous eye core."""
    # Central bulbous carapace bastion dome.
    seed(s, "Station/Core", "Wine", (-.65, 0, -.06), (2.85, 2.65, 1.72))
    seed(s, "Station/Shell", "Carapace", (-.45, 0, .28), (2.52, 2.42, 1.56))
    seed(s, "Station/Belly", "Tendon", (-.65, 0, -.92), (2.35, 2.12, .88))
    # Prominent dorsal turquoise sensory core.
    seed(s, "Crown/EyeBasin", "Tendon", (-.25, 0, 1.32), (1.42, 1.38, .66))
    seed(s, "Crown/EyeGold", "Gold", (-.25, 0, 1.44), (1.28, 1.24, .62))
    seed(s, "Crown/EyeIris", "Ocellus", (-.22, 0, 1.58), (1.06, 1.02, .56))
    seed(s, "Crown/EyePearl", "Pearl", (-.18, 0, 1.86), (.56, .54, .34))
    # Forward defensive maw and stabilizing rear drive.
    seed(s, "Station/Maw", "Indigo", (1.65, 0, -.08), (.92, 1.18, .92))
    drive(s, "Core", -4.15, 0, -.08, .92)
    with s.pair():
        # Sweeping organic crescent arms curving forward around open defense bay.
        limb(s, "Arm/Strut", "Indigo", [
            (-2.35, 1.75, -.08, .68, .82), (-1.45, 2.75, -.06, .92, .94),
            (-.25, 3.25, -.04, .78, .82)])
        limb(s, "Arm/Crescent", "Carapace", [
            (-3.25, 2.35, -.08, .28, .36), (-1.85, 3.65, -.04, 1.02, 1.08),
            (.35, 4.42, -.02, 1.18, 1.16), (2.45, 4.18, -.04, .98, .96),
            (3.98, 2.95, -.06, .62, .68), (4.65, 1.78, -.08, .22, .26)])
        limb(s, "Arm/Ridge", "Vermilion", [
            (-2.25, 3.45, .64, .32, .38), (.25, 4.42, .84, .78, .62),
            (2.45, 4.12, .66, .58, .48), (3.85, 2.95, .36, .24, .24)])
        limb(s, "Arm/GoldBand", "Gold", [
            (-1.45, 3.92, 1.18, .12, .12), (.45, 4.62, 1.46, .14, .14),
            (2.35, 4.25, 1.22, .11, .11)], detail=True)
        limb(s, "Arm/Inner", "Wine", [
            (-.65, 3.35, -.38, .68, .68), (1.75, 3.32, -.38, .64, .62),
            (3.45, 2.48, -.28, .38, .38)])
        # Forward claw emitters + lateral broadside defensive sockets.
        emitter(s, "Inner", 4.88, 1.78, -.06, .34)
        seed(s, "Arm/SideNode", "Ocellus", (.65, 5.22, -.02), (.42, .38, .48))
        s.mount("Weapon_Arm", (.65, 5.72, -.02), 90)
        if s.fine:
            for i in range(5):
                a = -.85 + i * .72
                seed(s, f"Arm/Pore_{i}", "Ocellus", (a + .35, 4.58 - abs(a - .65) * .35, .42),
                     (.18, .22, .24), detail=True)
            for i in range(3):
                seed(s, f"Crown/Stud_{i}", "Pearl", (-1.55 + i * .95, 1.78, .92),
                     (.16, .18, .2), detail=True)
        s.hulls.append(spindle([(-3.2, .75, .85), (.35, 1.28, 1.22), (3.85, .78, .85),
                                (4.72, .28, .32)], 3.72, -.04, n=8))
    s.hulls.append(spindle([(-4.22, .95, .95), (-.55, 2.75, 1.95), (2.42, 1.22, 1.05)], n=8))


def starbase(s):
    """Ref 131 / h: Grand Katuri Starbase 69 sanctuary with docking mandibles & crescent wings."""
    # Layered organic sanctuary dome.
    seed(s, "Station/Base", "Wine", (-.45, 0, -.12), (3.05, 2.95, 1.88))
    seed(s, "Station/Shell", "Carapace", (-.35, 0, .28), (2.68, 2.62, 1.66))
    seed(s, "Station/Mantle", "Vermilion", (-.25, 0, .58), (2.12, 2.08, 1.22))
    seed(s, "Station/Belly", "Tendon", (-.45, 0, -1.04), (2.48, 2.28, .92))
    # Huge luminous sanctuary eye core crowned by ceremonial gold ring.
    seed(s, "Crown/EyeBasin", "Tendon", (-.22, 0, 1.48), (1.58, 1.54, .74))
    seed(s, "Crown/EyeGold", "Gold", (-.22, 0, 1.62), (1.42, 1.38, .68))
    seed(s, "Crown/EyeIris", "Ocellus", (-.2, 0, 1.76), (1.18, 1.15, .62))
    seed(s, "Crown/EyePearl", "Pearl", (-.18, 0, 2.08), (.66, .64, .38))
    # Forward central docking bay maw (+X) and rear stabilizer drive.
    seed(s, "Station/Maw", "Indigo", (2.15, 0, -.06), (.96, 1.42, .92))
    seed(s, "Station/BayGlow", "Ocellus", (2.78, 0, -.08), (.42, .88, .44))
    drive(s, "Core", -4.25, 0, -.08, .96)
    with s.pair():
        # Forward resupply docking mandibles curving around open central landing bay.
        limb(s, "Mandible/Root", "Indigo", [
            (.55, 1.85, -.06, .74, .78), (1.65, 2.55, -.06, .88, .86),
            (2.85, 2.85, -.06, .72, .72)])
        limb(s, "Mandible/Outer", "Carapace", [
            (.15, 2.35, -.04, .36, .42), (1.55, 3.35, -.02, .96, .98),
            (3.15, 3.25, -.04, .88, .86), (4.45, 2.35, -.06, .56, .58),
            (5.12, 1.48, -.08, .22, .24)])
        limb(s, "Mandible/Ridge", "Vermilion", [
            (.95, 3.15, .58, .38, .4), (2.75, 3.25, .68, .66, .54),
            (4.15, 2.45, .42, .34, .32)])
        limb(s, "Mandible/Gold", "Gold", [
            (1.15, 3.38, 1.04, .12, .12), (2.85, 3.45, 1.24, .14, .14),
            (4.15, 2.58, .86, .11, .11)], detail=True)
        emitter(s, "Mandible", 5.28, 1.45, -.08, .32)

        # Sweeping aft crescent stabilizer wings with inner indigo struts.
        limb(s, "Wing/Strut", "Indigo", [
            (-2.15, 1.85, -.1, .68, .78), (-1.65, 3.05, -.08, .92, .92),
            (-.75, 3.65, -.06, .74, .78)])
        limb(s, "Wing/Crescent", "Carapace", [
            (-4.25, 2.75, -.12, .28, .32), (-3.15, 4.15, -.08, .98, 1.02),
            (-1.25, 4.95, -.04, 1.18, 1.14), (.55, 4.65, -.04, .88, .88),
            (1.45, 3.85, -.06, .34, .38)])
        limb(s, "Wing/Crest", "Vermilion", [
            (-3.25, 4.05, .58, .38, .38), (-1.25, 4.88, .82, .74, .58),
            (.35, 4.55, .54, .36, .34)])
        limb(s, "Wing/Gold", "Gold", [
            (-2.85, 4.32, 1.04, .12, .12), (-1.25, 5.12, 1.42, .14, .14),
            (.22, 4.68, .94, .11, .11)], detail=True)
        # Lateral wing emitter clearing outer wing contour.
        seed(s, "Wing/SideNode", "Ocellus", (-1.15, 5.88, -.04), (.44, .38, .48))
        s.mount("Weapon_Wing", (-1.15, 6.38, -.04), 90)
        # Elevated crown sanctuary defense emitter.
        seed(s, "Crown/Pod", "Indigo", (.95, 1.52, 1.65), (.44, .36, .36))
        s.mount("Weapon_Crown", (1.42, 1.52, 1.65))

        if s.fine:
            for i in range(6):
                a = -2.8 + i * .72
                seed(s, f"Wing/Pore_{i}", "Ocellus", (a, 4.92 - abs(a + 1.1) * .36, .42),
                     (.18, .22, .22), detail=True)
            for i in range(4):
                seed(s, f"Mandible/Beacon_{i}", "Pearl", (1.55 + i * .82, 2.38, .42),
                     (.16, .16, .18), detail=True)

        s.hulls.append(spindle([(0.2, .78, .88), (2.75, 1.18, 1.08), (4.95, .36, .38)], 2.85, -.05, n=8))
        s.hulls.append(spindle([(-4.2, .75, .78), (-1.35, 1.32, 1.24), (1.35, .62, .68)], 4.25, -.06, n=8))
    s.hulls.append(spindle([(-4.32, 1.02, 1.02), (-.45, 3.05, 2.15), (2.88, 1.48, 1.02)], n=8))


