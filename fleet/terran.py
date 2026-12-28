"""United Fleet shipyard. Build the pressure hull, then fit plates and hardware."""

from math import cos, sin, tau

from .geometry import block, loft, oval, plate, shell, spindle, vertical


def band(x, end, width, height, y=0., z=0., n=16, power=1.):
    d = (end - x) * .18
    return spindle([(x, width * .92, height * .92), (x + d, width, height),
                    (end - d, width, height), (end, width * .92, height * .92)],
                   y, z, n=n, power=power)


def engine(s, label, x, y, z, r):
    # The hot face sits inside a stepped lip. The FX anchor clears the lip.
    def layer(name, mat, profile):
        s.put(f"Drive/{label}_{name}", mat,
              spindle([(x + dx * r, w * r) for dx, w in profile], y, z,
                      n=20 if s.fine else 10))

    layer("Bell", "Graphite", [(0, .85), (.12, .91), (.61, .8), (.9, 1.), (1.7, .83)])
    layer("Ion", "Flame", [(-.019, .62), (.04, .68)])
    layer("Rotor", "Titanium", [(-.04, .34), (.01, .4)])
    layer("Core", "Ice", [(-.045, .18), (-.03, .2)])
    if s.fine:
        layer("Clamp", "Alloy", [(.5, .84), (.57, .92), (.69, .92), (.76, .9)])
        for i in range(12):
            a = tau * i / 12
            mesh = block((x + r * .27, 0, 0), (r * .45, r * .15, r * .3), .025 * r)
            mesh = mesh.transform(lambda u, v, w: (u, y + (.87 * r + v) * cos(a) - w * sin(a),
                                                     z + (.87 * r + v) * sin(a) + w * cos(a)))
            s.put(f"Drive/{label}_Fin_{i:02}", "Titanium", mesh)
    s.mount("Engine_" + label, (x - .07 * r, y, z), False)


def gun(s, label, x, y, z, r, length):
    prefix = "Guns/" + label
    n = 12 if s.fine else 6
    s.put(prefix + "_Rail", "Graphite",
          spindle([(x - length, 1.4 * r), (x - length * .5, r), (x, .72 * r)], y, z, n=n))
    s.put(prefix + "_Brake", "Titanium", band(x - r * 2.4, x, r, r, y, z, n=n))
    s.put(prefix + "_Lens", "Ice", spindle([(x, r * .61), (x + .012, r * .53)], y, z, n=n))
    if s.fine:
        s.put(prefix + "_Breech", "Alloy",
              band(x - length, x - length * .56, r * 1.7, r * 1.7, y, z, n=n, power=.6))
        s.put(prefix + "_Stripe", "Solar", band(x - 2.3 * r, x - 1.8 * r, 1.04 * r, 1.04 * r, y, z, n))
    s.mount("Weapon_" + label, (x + .04, y, z))


def turret(s, name, x, y, z, r):
    def disc(a, b, d):
        return vertical(band(z + a * r, z + b * r, d * r, d * r, n=16 if s.fine else 8)
                        ).transform(lambda u, v, w: (u + x, v + y, w))

    s.put("Guns/" + name + "_Ring", "Graphite", disc(-.6, .35, 1.1))
    s.put("Guns/" + name + "_Deck", "Titanium", disc(.3, .64, .95))
    s.put("Guns/" + name + "_Shell", "Ceramic",
          block((x - .13 * r, y, z + .78 * r), (r * 1.65, r * 1.44, r * .84), .13 * r, .34 * r))
    gun(s, name, x + r * 3.2, y, z + .76 * r, r * .26, r * 2.8)


def vents(s, label, pos, size, count):
    if not s.fine:
        return
    x, y, z = pos
    a, b = size
    s.put("Cooling/" + label, "Graphite", block((x, y, z - .061), (a, b, .187), .02, .06))
    for i in range(count):
        xx = x - a / 2 + a * (i + .5) / count
        s.put(f"Cooling/{label}_{i}", "Titanium", block((xx, y, z + .05), (a / count * .47, b * .8, .065)))


def panelled(s, label, profile, colours, segments=8):
    """Lay individually editable, curved panels over a continuous dark pressure vessel."""
    core = [(x, y * .955, z * .955) for x, y, z in profile]
    s.put("Keel/" + label, "Graphite", spindle(core, n=32 if s.fine else 16))
    for k, ((a, w, h), (b, v, g)) in enumerate(zip(profile, profile[1:])):
        gap = min(.016, (b - a) * .08)
        rows = [(a + gap, w, h), (b - gap, v, g)]
        if not s.fine:
            s.put(f"Plating/{label}_{k}", colours[k], spindle(rows, n=16))
            continue
        for i in range(segments):
            alpha = 360 * (i - .5) / segments
            mat = colours[k]
            if mat == "Ceramic" and i in (0, segments // 2, 3 * segments // 4):
                mat = "Alloy"
            s.put(f"Plating/{label}_{k}_{i}", mat,
                  shell(rows, (alpha + .65, alpha + 360 / segments - .65), n=5, inset=.9))


def cockpit(s, x, z, r):
    def bubble(name, mat, rows, power):
        s.put("Bridge/" + name, mat,
              loft([(x + a * r, 0, z + b * r, w * r, h * r) for a, b, w, h in rows],
                   n=16 if s.fine else 8, power=power))

    bubble("Coaming", "Graphite", [(-1.35, -.15, .26, .21), (-.78, .02, .56, .34),
                                    (.12, 0, .64, .34), (1.52, -.11, .13, .14)], .57)
    bubble("Glass", "Visor", [(-.85, .09, .38, .25), (-.46, .22, .49, .5),
                              (.27, .19, .45, .47), (1.35, -.02, .08, .11)], .68)
    bubble("Cowl", "Alloy", [(-1.5, -.11, .19, .19), (-1.02, .13, .5, .35),
                              (-.6, .24, .52, .48), (-.48, .24, .47, .49)], .68)
    if s.fine:
        bubble("Arch", "Titanium", [(.14, .2, .479, .5), (.21, .2, .476, .49)], .68)


def kestrel(s):
    panelled(s, "Fuselage",
             [(-3.92, .91, .86), (-3.22, 1.32, 1.), (-1.97, 1.43, 1.14),
              (-1.72, 1.43, 1.14), (-.65, 1.4, 1.04), (1.27, 1.08, .76),
              (2.99, .79, .58), (4.72, .15, .17)],
             ["Titanium", "Alloy", "Solar", "Ceramic", "Ceramic", "Alloy", "Ceramic"])
    engine(s, "Main", -5., 0, 0, 1.04)
    cockpit(s, .64, .84, 1.19)
    gun(s, "Spinal", 5., 0, 0, .115, 1.03)
    s.put("Keel/Vane", "Titanium", block((-2.54, 0, -.99), (1.6, .53, .62), .1, .2))
    with s.pair():
        s.put("Plating/Swept", "Alloy", plate([(-4.33, 2.75), (-3.37, .82),
                                               (.87, .78), (-3.17, 2.85)], .03, .37, .09, .14))
        s.put("Plating/Tip", "Graphite", plate([(-4.43, 2.85), (-4.2, 2.48),
                                                (-2.61, 2.37), (-3.19, 2.85)], .18, .34, .06))
        s.put("Plating/Flash", "Solar", plate([(-4.09, 2.27), (-3.95, 2.02),
                                               (-1.87, 2.08), (-2.45, 2.37)], .279, .04, slope=.14))
        s.put("Plating/Shoulder", "Ceramic",
              loft([(-3.32, 1.5, .2, .31, .49), (-2.85, 1.53, .2, .46, .65),
                    (-.81, 1.27, .13, .48, .59), (1.21, 1.02, .04, .22, .28),
                    (2.22, .85, .01, .075, .14)], n=12 if s.fine else 6, power=.48))
        s.put("Drive/Feed", "Graphite", band(-3.86, -2.35, .29, .41, 1.48, .18, n=10))
        s.put("Drive/Strip", "Ice", block((-3.22, 2.73, .345), (.31, .092, .081)))
        if s.fine:
            vents(s, "Slats", (-2.33, 1.56, .81), (.82, .41), 5)
            s.put("Bridge/Brow", "Titanium", block((.15, .85, .78), (1.41, .105, .135), .034))
            s.put("Plating/Blade", "Titanium",
                  plate([(-3.48, .58), (-1.84, .89), (-3.32, 1.53), (-3.98, 1.53)], 0, .145, .045)
                  .transform(lambda x, y, z: (x, .48 + y * .21 - z, y)))
            s.put("Plating/Chevron", "Solar",
                  plate([(-3.84, 1.41), (-3.03, 1.41), (-3.26, 1.51), (-3.92, 1.51)], 0, .154)
                  .transform(lambda x, y, z: (x, .48 + y * .21 - z, y)))
            s.put("Plating/Sensor", "Graphite", band(2.22, 3.48, .081, .1, .58, .34, n=8))
            s.put("Plating/Position", "Ice", band(2.97, 3.26, .086, .11, .58, .34, n=8))
            s.put("Plating/Exhaust", "Titanium", band(-3.51, -3.32, .344, .443, 1.48, .18, n=10))
            s.put("Plating/Service", "Titanium", block((-1.34, 1.57, .723), (.7, .125, .11), .03))
            for i in range(3):
                s.put(f"Plating/Status_{i}", "Ice",
                      block((-1.53 + .15 * i, 1.57, .79), (.07, .069, .065)))
            s.put("Keel/Skid", "Graphite", band(-2., .15, .17, .24, .65, -.8, n=8))
    s.hulls.append(spindle([(-4.94, .94, .95), (-2., 1.69, 1.3), (1., 1.34, 1.33),
                            (4.96, .13, .14)], n=8))
    s.hulls.append(plate([(-4.25, -2.75), (-3., -2.75), (.85, -.9), (.85, .9),
                          (-3., 2.75), (-4.25, 2.75)], .1, .44))


def bulwark(s):
    # A shallow armoured saucer. Assemble the segmented rim from the keel out.
    def disc(mat, name, profile):
        mesh = vertical(spindle(profile, n=52 if s.fine else 24))
        s.put("Disc/" + name, mat, mesh.transform(lambda x, y, z: (x + .42, y, z)))

    disc("Graphite", "Waist", [(-.93, 2.9), (-.46, 4.12), (-.22, 4.39),
                                (.22, 4.39), (.53, 4.12), (1., 2.38)])
    disc("Titanium", "Belly", [(-1.28, 1.82), (-1.19, 2.94), (-.97, 3.77), (-.49, 4.09)])
    disc("Titanium", "Brow", [(.2, 4.3), (.72, 4.02), (1.13, 3.22), (1.31, 1.85)])
    if s.fine:
        for i in range(16):
            arc = (i * 22.5 + .43, (i + 1) * 22.5 - .43)
            mat = "Ceramic" if i % 4 in (0, 3) else "Alloy"
            for j, profile in enumerate((
                    [(.33, 4.28), (.8, 4.05), (.96, 3.8)],
                    [(.984, 3.76), (1.21, 3.11), (1.31, 2.54)])):
                mesh = vertical(shell([(z, r, r) for z, r in profile], arc, n=4))
                s.put(f"Disc/Plate_{i}_{j}", mat,
                      mesh.transform(lambda x, y, z: (x + .42, y, z)))
    else:
        disc("Ceramic", "Shield", [(.44, 4.25), (1.01, 3.76), (1.32, 2.55)])
    disc("Graphite", "Cap", [(1.26, 2.65), (1.41, 2.37)])
    disc("Alloy", "CapPlate", [(1.39, 2.31), (1.48, 2.13)])
    s.put("Keel/Housing", "Graphite", block((-.68, 0, .12), (6.2, 3.57, 2.65), .26, .76))
    s.put("Keel/Bow", "Ceramic", loft([(-2.88, 0, 1.04, 1.38, .56),
                                      (-1.82, 0, 1.15, 1.45, .68), (.23, 0, 1.21, 1.33, .71),
                                      (2.43, 0, 1.06, 1.18, .64), (4.39, 0, .46, .78, .36),
                                      (4.89, 0, .2, .47, .24)], power=.54))
    cockpit(s, .72, 1.77, 1.34)
    s.put("Keel/Skirt", "Alloy", block((-.97, 0, -1.11), (5.79, 2.21, .94), .13, .52))
    disc("Graphite", "Hatch", [(-1.75, .88), (-1.6, 1.05), (-1.48, 1.06)])
    disc("Ceramic", "Seal", [(-1.82, .72), (-1.71, .8)])
    s.put("Keel/Radar", "Visor", band(4.66, 4.93, .38, .18, 0, .185, n=10))
    s.put("Keel/Lens", "Ice", band(4.91, 4.96, .22, .066, 0, .185, n=10))
    with s.pair():
        engine(s, "Outboard", -5.36, 1.49, .04, .94)
        s.put("Drive/Pod", "Titanium", band(-4.52, -.65, 1.02, 1.07, 1.49, .08, power=.51))
        s.put("Drive/Fairing", "Alloy",
              loft([(-4.22, 1.6, .33, .84, .89), (-3.9, 1.6, .39, .87, .96),
                    (-2., 1.58, .48, .95, .96), (-1.17, 1.59, .54, .77, 1.)], power=.55))
        s.put("Drive/Belt", "Solar", band(-4.38, -4.18, .921, 1.04, 1.53, .2, power=.55))
        s.put("Plating/Outrigger", "Titanium",
              plate([(-4.06, 4.76), (-3.82, 1.67), (-.83, 2.45), (-2.03, 4.69)], -.09, .54, .11))
        s.put("Plating/Blade", "Alloy",
              plate([(-3.89, 4.54), (-3.59, 2.36), (-1.22, 3.08), (-2.11, 4.51)], .18, .29, .08))
        s.put("Plating/Flash", "Solar", block((-2.94, 4.26, .331), (1.42, .16, .046)))
        gun(s, "Gimbal", 1.29, 4.38, .09, .21, 4.18)
        s.put("Guns/Socket", "Graphite", band(-.84, .23, .36, .44, 4.21, .08, n=10))
        if s.fine:
            vents(s, "Port", (-3.27, 1.59, 1.39), (1.16, .91), 5)
            vents(s, "Console", (-1.82, .78, 1.844), (.95, .48), 4)
            s.put("Keel/Runner", "Alloy", block((-.72, 1.99, -1.14), (3.26, .53, .43), .07, .24))
            s.put("Keel/Clamp", "Graphite", block((-2.34, 1.99, -1.09), (.29, .61, .52), .07, .08))
            for i in range(3):
                s.put(f"Disc/Light_{i}", "Ice", block((4.57 - i * .112, 1.29 + i * .29, .03),
                                                       (.2, .175, .141)))
        s.hulls.append(block((-3.59, 1.46, 0), (3.4, 1.92, 1.88)))
    s.hulls.append(vertical(spindle([(-1.57, 2.37), (-.27, 4.44), (.47, 4.35),
                                     (1.38, 3.14), (2.43, .96)], n=12)
                            ).transform(lambda x, y, z: (x + .42, y, z)))


def bridge(s, x, z, scale):
    def cabin(name, mat, dx, dz, length, width, height):
        centre = (x + dx * scale, 0, z + dz * scale)
        size = (length * scale, width * scale, height * scale)
        s.put("Bridge/" + name, mat, block(centre, size, .04 * scale, .21 * scale))

    cabin("Base", "Titanium", 0, 0, 1.65, 1.08, .68)
    cabin("Neck", "Graphite", -.09, .29, 1.47, 1., .32)
    cabin("Band", "Ice", -.1, .41, 1.4, .94, .11)
    cabin("Roof", "Ceramic", -.13, .57, 1.48, 1.05, .26)
    cabin("Tower", "Alloy", -.35, .76, .71, .55, .28)
    if s.fine:
        for i, y in enumerate((-.24, .24)):
            s.put(f"Bridge/Mast_{i}", "Titanium",
                  block((x - .38 * scale, y * scale, z + .98 * scale),
                        (.072 * scale, .062 * scale, .64 * scale)))
        cabin("Beacon", "Solar", -.19, .93, .26, .23, .102)


def collar(s, x, w, h, length):
    """Raised transverse clamp with radial brackets and running lights."""
    s.put("Truss/Core", "Graphite", band(x - length * .53, x + length * .53, w, h))
    for k in (-1, 1):
        a = x + length * k * .36
        s.put(f"Truss/Hoop_{k}", "Alloy",
              band(a - .095 * length, a + .095 * length, w * 1.03, h * 1.03, n=24))
    if s.fine:
        for i in range(20):
            angle = i * 18
            for j, (mat, size, radius) in enumerate((
                    ("Titanium" if i % 2 else "Alloy", .46, 1.058),
                    ("Ice" if i % 3 else "Solar", .18, 1.075))):
                width = 6.7 if j == 0 else 4.2
                rows = [(x + dx * length * size, w * radius, h * radius) for dx in (-.5, .5)]
                s.put(f"Truss/Brace_{i}_{j}", mat,
                      shell(rows, (angle - width, angle + width), n=3, inset=.92))


def lancer(s):
    panelled(s, "Prow",
             [(-.98, 1.28, 1.07), (-.55, 1.3, 1.08), (.96, 1.19, .99),
              (1.21, 1.17, .98), (2.79, 1., .8), (3.03, .94, .76),
              (4.38, .53, .47), (4.89, .22, .23)],
             ["Titanium", "Ceramic", "Alloy", "Ceramic", "Solar", "Alloy", "Ceramic"])
    s.put("Keel/Ram", "Titanium", band(4.67, 5., .28, .23, n=8))
    panelled(s, "Reactor", [(-4.3, .97, .87), (-3.82, 1.49, 1.23),
                             (-3.39, 1.5, 1.24), (-2.2, 1.36, 1.1), (-1.6, 1.17, .98)],
             ["Titanium", "Alloy", "Ceramic", "Titanium"])
    collar(s, -1.32, 1.89, 1.55, 1.32)
    engine(s, "Main", -5.34, 0, 0, .88)
    bridge(s, -.04, 1.13, .68)
    s.put("Keel/Skeg", "Graphite", block((1.12, 0, -.92), (3.74, .57, .41), .09, .27))
    s.put("Keel/Radar", "Alloy", block((1.44, 0, -1.06), (1.88, .41, .32), .09, .16))
    with s.pair():
        s.put("Drive/Yoke", "Titanium", plate([(-4.34, .78), (-4.2, 2.49), (-3.4, 2.5),
                                                (-1.74, .98)], 0, .83, .14))
        s.put("Drive/Outboard", "Alloy",
              loft([(-4.07, 2.08, 0, .42, .61), (-3.83, 2.08, 0, .52, .68),
                    (-3., 1.93, 0, .46, .57), (-1.9, 1.33, 0, .21, .29)], power=.57))
        engine(s, "Wing", -4.85, 2.09, 0, .58)
        s.put("Drive/Sash", "Solar", band(-3.85, -3.58, .54, .71, 2.06, power=.58))
        s.put("Plating/Crown", "Graphite",
              block((-1.29, 1.46, 1.04), (1.08, .78, .5), .07, .19))
        turret(s, "Battery", -1.28, 1.45, 1.28, .37)
        s.put("Plating/Chine", "Titanium",
              loft([(-.63, 1.18, 0, .21, .31), (1.23, 1.08, 0, .15, .29),
                    (3.25, .79, 0, .14, .21), (4.35, .45, 0, .08, .08)], n=8, power=.55))
        if s.fine:
            for i in range(11):
                x = -.36 + .249 * i
                s.put(f"Plating/Light_{i}", "Ice", block((x, 1.37 - .022 * i - .014 * max(i - 6, 0), .06),
                                                          (.123, .088, .09)))
            s.put("Plating/Spine", "Alloy", block((1.52, .24, .938), (2.12, .23, .16), .04))
            vents(s, "Cycle", (-2.97, .54, 1.217), (1.1, .41), 7)
            vents(s, "Nacelle", (-3.34, 2., .594), (.52, .34), 4)
            s.put("Plating/Fin", "Titanium",
                  plate([(-4.39, .48), (-2.31, .45), (-3.73, 1.16), (-4.35, 1.16)], 0, .13, .039)
                  .transform(lambda x, y, z: (x, 2.01 + y * .21 - z, y)))
        s.hulls.append(block((-3.46, 1.92, 0), (2.75, 1.23, 1.21)))
    s.hulls.append(spindle([(-5.28, .77, .77), (-3.58, 1.53, 1.25), (-1.31, 1.91, 1.62),
                            (1.13, 1.34, 1.31), (5., .24, .24)], n=8))


def bastion(s):
    panelled(s, "Reactor", [(-4.38, 1.08, .79), (-3.96, 1.6, 1.06), (-3.56, 1.93, 1.21),
                             (-2.39, 1.97, 1.21), (-2.02, 1.9, 1.13), (-1.03, 1.28, .86)],
             ["Titanium", "Alloy", "Ceramic", "Alloy", "Ceramic"])
    s.put("Keel/Joint", "Graphite", band(-1.43, 3.9, .92, .91, power=.51))
    collar(s, 1.15, 1.81, 1.32, .91)
    s.put("Keel/Neck", "Titanium", block((2.61, 0, 0), (2.19, 1.71, 1.43), .18, .24))
    s.put("Plating/Hammer", "Titanium", loft([(3.25, 0, 0, 1.61, .8),
                                           (3.69, 0, 0, 2.36, 1.06), (4.37, 0, 0, 2.46, 1.11),
                                           (4.91, 0, 0, 1.98, .83)], n=20, power=.5))
    s.put("Plating/Bow", "Ceramic", block((4.3, 0, .04), (1.72, 1.44, 2.33), .16, .21))
    s.put("Plating/Shield", "Alloy", block((4.97, 0, .05), (.51, 1.09, 1.59), .09, .16))
    s.put("Plating/Emblem", "Solar", block((4.18, 0, 1.204), (1.25, .18, .042)))
    bridge(s, -2.63, 1.26, .75)
    s.put("Keel/Cap", "Ceramic", block((-2.62, 0, -1.12), (2.2, .88, .53), .09, .19))
    with s.pair():
        engine(s, "Core", -5., .755, 0, .67)
        engine(s, "Side", -4.45, 1.64, -.04, .45)
        s.put("Drive/Sidepod", "Titanium", band(-4.09, -2.45, .48, .57, 1.66, -.04, power=.54))
        s.put("Plating/SideRail", "Graphite",
              block((-2.95, 1.94, -.05), (2.45, .33, .71), .085, .15))
        s.put("Plating/Slab", "Alloy", block((-2.98, 2.05, .075), (1.85, .37, .54), .06, .16))
        s.put("Plating/Sash", "Solar", block((-3.36, 2.05, .08), (.24, .391, .56), .04))
        s.put("Keel/Beam", "Alloy", block((.09, .96, .18), (3.57, .4, .74), .09, .11))
        s.put("Keel/Yoke", "Graphite", block((1.71, 1.28, .28), (2.95, 1.01, .7), .09, .23))
        s.put("Keel/Rod", "Solar", band(1.58, 3.61, .114, .114, .86, -.72, n=10))
        s.put("Keel/Spur", "Titanium", block((.28, 1.59, .717), (1.01, .91, .857), .09, .17))
        turret(s, "Aft", .31, 1.61, 1.12, .32)
        s.put("Keel/Footing", "Titanium", block((2.08, 1.07, .815), (.98, .81, .525), .07, .11))
        turret(s, "Fore", 2.03, 1.05, 1.14, .36)
        s.put("Plating/Head", "Alloy",
              block((4.15, 1.54, .035), (1.38, 1.46, 2.13), .17, .24))
        s.put("Plating/Visor", "Graphite",
              block((4.83, 1.61, .08), (.214, 1.4, 1.06), .049, .08))
        s.put("Plating/Wall", "Ceramic", block((4.19, 2.33, 0), (1.16, .52, 1.6), .11, .13))
        s.put("Plating/OuterBand", "Solar", block((4.19, 2.38, .22), (1.18, .47, .24), .04))
        if s.fine:
            for i in range(7):
                s.put(f"Plating/Panel_{i}", "Ice", block((4.94, 1.05 + .184 * i, .23),
                                                          (.05, .105, .21)))
                s.put(f"Plating/Waist_{i}", "Titanium",
                      block((-1.26 + .26 * i, .55, .882), (.157, .74, .13), .026))
            for i in range(3):
                s.put(f"Plating/Grill_{i}", "Graphite",
                      block((-3.75 + .46 * i, 2.245, .08), (.245, .055, .32)))
            vents(s, "Intakes", (4.2, 1.49, 1.106), (.92, .72), 5)
            vents(s, "Heat", (-2.88, 1.28, .97), (1.44, .45), 7)
            s.put("Keel/Comms", "Alloy", block((2.54, .62, -.88), (1.15, .31, .73), .06))
            s.put("Keel/Light", "Ice", block((2.83, .62, -1.24), (.35, .22, .08)))
    s.hulls.extend([block((-2.97, 0, 0), (3.76, 3.96, 2.36)),
                    block((1.12, 0, 0), (4.4, 2.93, 1.92)),
                    block((4.26, 0, 0), (1.73, 4.95, 2.14))])
