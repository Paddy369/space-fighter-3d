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
    s.mount("Engine_" + label, (x - .07 * r, y, z), 180)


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


def petrel(s):
    """Ref 200 / k: Broad forward shuttle cabin, narrow waist boom, wide T-stern."""
    # Rounded forward cargo/pilot cabin with Graphite core inset beneath clean Ceramic armour.
    s.put("Keel/CabinCore", "Graphite",
          loft([(-1.25, 0, -.06, 1.62, .92), (-.45, 0, -.04, 1.92, 1.06),
                (1.65, 0, -.04, 1.96, 1.06), (3.15, 0, -.08, 1.72, .92),
                (4.05, 0, -.12, 1.12, .64)], n=24 if s.fine else 12, power=.52))
    s.put("Plating/Deck", "Ceramic",
          loft([(-1.12, 0, .28, 1.66, .88), (.1, 0, .34, 2.02, 1.02),
                (1.8, 0, .32, 2.04, 1.0), (3.18, 0, .2, 1.78, .82),
                (3.92, 0, .06, 1.14, .5)], n=20 if s.fine else 10, power=.5))
    s.put("Plating/BowLip", "Alloy",
          loft([(3.05, 0, -.14, 1.82, .62), (3.85, 0, -.14, 1.4, .48),
                (4.36, 0, -.14, .82, .32)], n=16 if s.fine else 8, power=.55))
    s.put("Plating/NoseStripe", "Solar",
          block((2.78, 0, 1.16), (.46, 2.65, .14), .02))
    s.put("Bridge/Coaming", "Graphite",
          loft([(1.18, 0, 1.04, 1.16, .34), (2.25, 0, 1.06, 1.22, .38),
                (3.12, 0, .86, .98, .32)], n=14 if s.fine else 8, power=.58))
    s.put("Bridge/Glass", "Visor",
          loft([(1.48, 0, 1.16, .92, .31), (2.35, 0, 1.18, .96, .34),
                (3.02, 0, .94, .78, .26)], n=14 if s.fine else 8, power=.62))
    if s.fine:
        s.put("Plating/Spine", "Alloy", block((.25, 0, 1.32), (2.35, 1.12, .22), .05, .14))
        s.put("Plating/Beacon", "Ice", block((1.05, 0, 1.44), (.35, .58, .08)))
        vents(s, "Top", (-.25, 0, 1.42), (1.1, .76), 5)
    # Narrow tail boom connecting cabin to wide T-shaped aft crossbar.
    s.put("Keel/Boom", "Graphite", band(-3.75, -.85, .58, .54, power=.55))
    s.put("Keel/BoomCollar", "Titanium", band(-2.35, -1.75, .74, .66, power=.58))
    s.put("Keel/BoomSolar", "Solar", band(-2.16, -1.94, .77, .69, power=.58))
    # Wide aft crossbar.
    s.put("Plating/Crossbar", "Alloy", block((-4.05, 0, 0), (1.28, 4.15, 1.05), .14, .26))
    s.put("Plating/SternCap", "Ceramic", block((-3.85, 0, .38), (.92, 3.65, .48), .09, .18))
    s.put("Keel/Belly", "Titanium", block((1.15, 0, -.92), (3.4, 2.55, .46), .1, .28))
    s.put("Keel/Hatch", "Graphite", block((.85, 0, -1.16), (1.65, 1.25, .14), .04, .1))
    s.put("Plating/DockRing", "Titanium", band(4.15, 4.46, .52, .26, 0, -.12, n=12))
    s.put("Plating/DockPort", "Ice", band(4.42, 4.49, .32, .14, 0, -.12, n=12))
    engine(s, "Main", -4.78, 0, 0, .62)
    s.mount("Dock_Bow", (4.58, 0, -.12))
    with s.pair():
        s.put("Plating/SideBand", "Titanium", block((1.15, 2.04, -.04), (3.05, .28, .66), .06, .12))
        s.put("Plating/SideStripe", "Solar", block((1.45, 2.17, .06), (.65, .09, .36), .02))
        s.put("Keel/Conduit", "Alloy", band(-3.55, -1.05, .16, .16, .76, .08, n=10))
        s.put("Plating/SternPod", "Titanium", block((-4.05, 1.88, -.02), (1.62, .76, 1.08), .1, .16))
        s.put("Plating/SternTip", "Graphite", block((-4.52, 2.02, .02), (.68, .56, .76), .07, .1))
        s.put("Plating/SternLight", "Ice", block((-3.24, 1.92, .12), (.12, .32, .18)))
        if s.fine:
            s.put("Keel/Skid", "Graphite", block((1.05, 1.32, -1.16), (2.75, .26, .28), .05, .08))
            vents(s, "Cabin", (.55, 1.54, 1.2), (1.15, .44), 4)
            s.put("Plating/Nav", "Ice", block((3.42, 1.52, .06), (.22, .14, .12)))
    s.hulls.append(block((1.35, 0, .02), (5.55, 4.28, 2.38), .08, .35))
    s.hulls.append(block((-2.95, 0, 0), (3.65, 1.55, 1.35)))
    s.hulls.append(block((-4.1, 0, 0), (1.72, 4.48, 1.18)))


def dart(s):
    """Ref 201 / l: Sleek needle-nosed interceptor with oversized stern thruster."""
    panelled(s, "Fuselage",
             [(-2.55, 1.02, .88), (-1.65, 1.34, 1.06), (-.45, 1.36, 1.08),
              (.95, 1.14, .88), (2.65, .74, .58), (4.45, .18, .18)],
             ["Titanium", "Alloy", "Ceramic", "Ceramic", "Alloy"])
    cockpit(s, .45, .86, 1.15)
    gun(s, "Spinal", 4.78, 0, 0, .11, .95)
    # Oversized bulbous aft engine cowling bridged by twin struts.
    s.put("Drive/Neck", "Graphite", band(-3.75, -2.25, .64, .58, n=16))
    s.put("Drive/Housing", "Titanium",
          loft([(-4.75, 0, 0, 1.12, 1.02), (-4.25, 0, 0, 1.48, 1.24),
                (-3.45, 0, 0, 1.44, 1.18), (-2.9, 0, 0, .98, .86)],
               n=20 if s.fine else 10, power=.62))
    s.put("Drive/Belt", "Solar", band(-4.15, -3.88, 1.49, 1.26, n=20 if s.fine else 10, power=.62))
    s.put("Drive/Shroud", "Ceramic",
          loft([(-4.48, 0, .12, 1.26, .92), (-3.85, 0, .18, 1.38, 1.02),
                (-3.2, 0, .12, 1.12, .82)], n=16 if s.fine else 8, power=.58))
    engine(s, "Main", -5.22, 0, 0, .96)
    s.put("Keel/Spine", "Graphite", block((.25, 0, -.92), (3.4, .52, .42), .08, .18))
    with s.pair():
        s.put("Plating/Wing", "Alloy",
              plate([(-2.35, 2.52), (-2.1, .95), (1.35, .82), (-1.1, 2.48)], .02, .34, .07, .08))
        s.put("Plating/Edge", "Graphite",
              plate([(-2.42, 2.66), (-2.18, 2.28), (-.78, 2.22), (-1.18, 2.66)], .12, .3, .05))
        s.put("Plating/Trim", "Solar",
              plate([(-2.02, 2.16), (-1.85, 1.88), (-.45, 1.92), (-.92, 2.2)], .21, .04, slope=.08))
        s.put("Drive/Strut", "Graphite",
              plate([(-3.95, 1.18), (-3.3, .85), (-2.05, 1.05), (-2.4, 1.48)], 0, .42, .07))
        s.put("Drive/Fin", "Titanium",
              plate([(-4.55, 1.25), (-3.45, 1.28), (-3.95, 1.82), (-4.48, 1.72)], 0, .16, .04))
        s.put("Plating/Intake", "Titanium",
              loft([(-2.25, 1.38, .12, .34, .46), (-.75, 1.32, .08, .4, .52),
                    (.85, 1.08, .02, .26, .34)], n=10 if s.fine else 6, power=.52))
        if s.fine:
            vents(s, "Cowling", (-1.55, 1.28, .78), (.78, .36), 4)
            s.put("Drive/Light", "Ice", block((-2.02, 2.55, .24), (.36, .08, .08)))
            s.put("Plating/Sensor", "Graphite", band(1.4, 2.55, .075, .09, .62, .28, n=8))
            s.put("Plating/Position", "Ice", band(2.15, 2.42, .08, .1, .62, .28, n=8))
    s.hulls.append(spindle([(-2.65, 1.12, 1.02), (-.4, 1.45, 1.24), (2.4, .88, .75),
                            (4.78, .15, .16)], n=8))
    s.hulls.append(spindle([(-5.2, 1.05, 1.02), (-3.9, 1.54, 1.32), (-2.4, .85, .72)], n=8))
    s.hulls.append(plate([(-2.38, -2.62), (-1.12, -2.62), (1.28, -.88),
                          (1.28, .88), (-1.12, 2.62), (-2.38, 2.62)], .02, .38))


def hornet(s):
    """Ref 203 / n: Compact stubby wider-than-long armoured pill with ribbed side pods."""
    # Graphite pressure core tucked cleanly inside the Ceramic armoured shell.
    s.put("Core/Hull", "Graphite",
          loft([(-3.2, 0, -.06, 1.98, 1.06), (-1.85, 0, -.06, 2.58, 1.28),
                (.85, 0, -.06, 2.62, 1.26), (2.45, 0, -.1, 2.24, 1.08),
                (3.55, 0, -.14, 1.36, .68)], n=24 if s.fine else 12, power=.54))
    s.put("Core/Cap", "Ceramic",
          loft([(-3.02, 0, .28, 2.04, 1.16), (-1.25, 0, .34, 2.72, 1.38),
                (.95, 0, .3, 2.76, 1.36), (2.68, 0, .14, 2.26, 1.06),
                (3.58, 0, -.04, 1.32, .62)], n=24 if s.fine else 12, power=.52))
    s.put("Core/Spine", "Alloy", block((-.68, 0, 1.56), (3.35, 1.72, .38), .08, .22))
    s.put("Core/Crest", "Solar", block((-.38, 0, 1.76), (1.35, .64, .1), .02))
    # Prominent raised wrap-around panoramic visor on the broad nose.
    s.put("Bridge/Frame", "Graphite",
          loft([(1.18, 0, 1.24, 1.98, .42), (2.25, 0, 1.12, 1.88, .38),
                (3.02, 0, .86, 1.44, .28)], n=20 if s.fine else 10, power=.52))
    s.put("Bridge/Visor", "Visor",
          loft([(1.42, 0, 1.34, 1.78, .38), (2.38, 0, 1.18, 1.68, .34),
                (3.08, 0, .9, 1.24, .24)], n=20 if s.fine else 10, power=.56))
    s.put("Bridge/Glow", "Ice",
          block((2.75, 0, 1.32), (.2, 2.05, .1), .02))
    s.put("Keel/Belly", "Titanium", block((-.35, 0, -1.16), (4.65, 3.1, .52), .12, .38))
    gun(s, "Spinal", 4.18, 0, -.14, .16, 1.15)
    with s.pair():
        engine(s, "Main", -3.95, 1.22, 0, .82)
        # Thick ribbed solar/titanium flank pods creating the pill width.
        s.put("Pod/Core", "Titanium",
              loft([(-2.85, 2.85, 0, .88, 1.06), (-1.45, 3.32, 0, 1.12, 1.24),
                    (.85, 3.36, 0, 1.12, 1.22), (2.25, 2.72, -.04, .82, .96)],
                   n=16 if s.fine else 8, power=.54))
        s.put("Pod/Shield", "Solar",
              block((-.25, 4.18, .08), (3.85, .44, 1.08), .08, .14))
        if s.fine:
            for i in range(6):
                xx = -1.95 + i * .72
                s.put(f"Pod/Rib_{i}", "Graphite",
                      block((xx, 4.12, .08), (.22, .72, 1.54), .04, .12))
            vents(s, "Side", (-.55, 2.02, 1.54), (1.35, .56), 5)
            s.put("Pod/Light", "Ice", block((2.58, 2.68, .08), (.32, .22, .18)))
    s.hulls.append(block((-.12, 0, 0), (7.15, 5.65, 2.96), .12, .65))
    with s.pair():
        s.hulls.append(block((-.25, 3.22, 0), (5.25, 2.15, 2.24), .1, .35))


def atlas(s):
    """Ref 210 / o: Heavy boxy rounded-bow cargo transport with twin stern drives."""
    # Main freight hull inset slightly beneath proud Ceramic/Alloy armour.
    s.put("Core/Hull", "Graphite",
          loft([(-3.55, 0, -.04, 2.86, 1.32), (-2.15, 0, -.04, 3.12, 1.46),
                (2.25, 0, -.04, 3.12, 1.46), (3.85, 0, -.08, 2.72, 1.24),
                (4.62, 0, -.12, 1.82, .86)], n=24 if s.fine else 12, power=.46))
    # Forward rounded armoured shield.
    s.put("Plating/BowShield", "Alloy",
          loft([(1.25, 0, .08, 3.38, 1.66), (2.75, 0, .06, 3.3, 1.58),
                (3.98, 0, -.02, 2.88, 1.36), (4.68, 0, -.08, 1.82, .9)],
               n=24 if s.fine else 12, power=.48))
    s.put("Plating/BowCap", "Ceramic", block((2.55, 0, 1.02), (2.65, 4.45, .82), .14, .34))
    # Glowing dorsal conduit strip separating cargo deck and bridge bow.
    s.put("Plating/Conduit", "Ice", block((.88, 0, 1.72), (.28, 5.15, .14), .02))
    s.put("Plating/ConduitFrame", "Titanium", block((.88, 0, 1.58), (.58, 5.45, .28), .05))
    # Modular dorsal cargo bay deck cleanly proud.
    s.put("Cargo/Deck", "Ceramic", block((-1.35, 0, 1.18), (3.95, 4.55, .92), .14, .28))
    s.put("Cargo/ClampA", "Alloy", block((-2.55, 0, 1.58), (.85, 4.88, .34), .06, .12))
    s.put("Cargo/ClampB", "Alloy", block((-.15, 0, 1.58), (.85, 4.88, .34), .06, .12))
    s.put("Cargo/Latch", "Solar", block((-1.35, 0, 1.66), (1.15, 1.85, .14), .02))
    # Dual recessed forward visor slits.
    s.put("Bridge/Coaming", "Graphite", block((2.98, 0, 1.38), (1.28, 2.45, .42), .06, .14))
    s.put("Keel/Belly", "Titanium", block((0., 0, -1.42), (6.55, 4.35, .58), .14, .38))
    s.put("Keel/DockCollar", "Titanium", band(4.45, 4.82, .68, .34, 0, -.12, n=14))
    s.put("Keel/DockLight", "Ice", band(4.78, 4.86, .44, .18, 0, -.12, n=14))
    s.mount("Dock_Bow", (4.95, 0, -.12))
    with s.pair():
        engine(s, "Main", -4.78, 1.62, -.02, 1.04)
        s.put("Drive/Fairing", "Titanium", band(-4.15, -2.55, 1.12, 1.24, 1.62, -.02, power=.5))
        s.put("Drive/Belt", "Solar", band(-3.95, -3.68, 1.15, 1.27, 1.62, -.02, power=.5))
        s.put("Bridge/Slit", "Visor", block((3.32, .62, 1.48), (.76, .74, .28), .03, .05))
        s.put("Plating/SideRail", "Titanium", block((-.65, 3.24, -.04), (5.85, .44, 1.28), .09, .18))
        s.put("Plating/SideStripe", "Solar", block((2.25, 3.36, .12), (.45, .28, .66), .04))
        if s.fine:
            vents(s, "Cargo", (-1.35, 1.48, 1.68), (1.35, .64), 5)
            vents(s, "Bow", (2.05, 1.68, 1.42), (.88, .48), 4)
            for i in range(4):
                s.put(f"Plating/Marker_{i}", "Ice",
                      block((-2.35 + i * 1.18, 3.47, .24), (.22, .08, .12)))
            s.put("Keel/Runner", "Graphite", block((.15, 1.75, -1.72), (5.2, .42, .26), .05, .08))
    s.hulls.append(block((.58, 0, 0), (8.25, 6.72, 3.28), .14, .55))
    with s.pair():
        s.hulls.append(block((-3.85, 1.62, -.02), (2.25, 2.15, 2.28), .08, .22))


def anvil(s):
    """Ref 211 / p: Broad wider-than-long heavy bomber slab with triple stern drives."""
    # Wide armoured rectangular-oval deck.
    s.put("Core/Body", "Graphite", block((-.35, 0, 0), (6.05, 7.65, 1.78), .22, .72))
    s.put("Core/Armor", "Titanium", block((-.55, 0, .38), (5.35, 7.25, 1.24), .18, .62))
    s.put("Core/Deck", "Ceramic", block((-.65, 0, .92), (4.45, 5.75, .52), .12, .42))
    # Rounded forward bridge dome joined cleanly ahead of Core/Armor.
    s.put("Bridge/Dome", "Alloy",
          loft([(1.25, 0, .14, 3.05, 1.08), (2.45, 0, .12, 2.86, .96),
                (3.45, 0, .06, 2.15, .72), (4.08, 0, 0, 1.18, .44)],
               n=24 if s.fine else 12, power=.5))
    s.put("Bridge/Brow", "Graphite",
          loft([(1.72, 0, .82, 2.48, .54), (2.68, 0, .7, 2.18, .44),
                (3.38, 0, .5, 1.56, .32)], n=20 if s.fine else 10, power=.52))
    s.put("Bridge/Visor", "Visor",
          loft([(1.96, 0, .88, 2.24, .52), (2.82, 0, .76, 1.94, .42),
                (3.45, 0, .54, 1.38, .3)], n=20 if s.fine else 10, power=.56))
    # Central dorsal conduit ribs and vents.
    s.put("Plating/CenterBay", "Alloy", block((-.65, 0, 1.16), (3.45, 2.45, .24), .06, .18))
    s.put("Plating/HatchSolar", "Solar", block((.78, 0, 1.28), (.42, 1.92, .08), .02))
    s.put("Keel/Belly", "Alloy", block((-.15, 0, -.98), (5.35, 5.45, .52), .14, .48))
    s.put("Keel/BombBay", "Graphite", block((-.25, 0, -1.25), (3.35, 2.85, .26), .06, .2))
    engine(s, "Main", -4.22, 0, 0, .86)
    with s.pair():
        engine(s, "Wing", -3.98, 2.45, -.02, .76)
        s.put("Drive/Pod", "Titanium", band(-3.55, -1.95, .86, .92, 2.45, -.02, power=.52))
        s.put("Drive/Trim", "Solar", band(-3.35, -3.1, .89, .95, 2.45, -.02, power=.52))
        # Wingtip forward cannon pods.
        s.put("Guns/Pod", "Graphite", block((1.45, 3.88, .08), (3.15, .86, .88), .1, .16))
        s.put("Guns/Shroud", "Alloy", block((1.85, 3.92, .16), (2.25, .64, .58), .08, .12))
        gun(s, "Wing", 4.18, 3.88, .08, .19, 1.45)
        s.put("Plating/Shoulder", "Alloy", block((-.55, 2.95, 1.02), (4.05, 1.25, .36), .08, .18))
        s.put("Plating/SideRib", "Solar", block((-.55, 3.65, .72), (3.45, .28, .22), .04))
        if s.fine:
            vents(s, "Deck", (-1.15, 2.02, 1.2), (1.85, .68), 6)
            vents(s, "Aft", (-2.65, .95, 1.18), (.85, .58), 4)
            s.put("Plating/Marker", "Ice", block((2.45, 3.22, .68), (.42, .22, .12)))
            s.put("Keel/Skid", "Graphite", block((-.15, 2.45, -1.24), (4.1, .34, .28), .05, .08))
    s.hulls.append(block((-.15, 0, 0), (6.85, 7.95, 2.24), .16, .68))
    s.hulls.append(block((2.85, 0, .06), (2.75, 4.95, 1.72), .12, .52))
    with s.pair():
        s.hulls.append(block((1.55, 3.88, .08), (4.1, 1.02, 1.02), .08, .12))


def corsair(s):
    """Ref 212 / q: Square-shouldered compact strike fighter with four drives and rail pods."""
    # Central stepped armoured fuselage inset below bright Ceramic deck.
    s.put("Core/Hull", "Graphite",
          loft([(-3.45, 0, -.06, 1.98, 1.06), (-1.45, 0, -.06, 2.26, 1.18),
                (1.65, 0, -.06, 2.26, 1.14), (3.25, 0, -.1, 1.88, .92),
                (4.02, 0, -.14, 1.06, .56)], n=20 if s.fine else 10, power=.48))
    s.put("Core/Deck", "Ceramic", block((-.58, 0, .86), (4.55, 3.55, 1.12), .16, .34))
    s.put("Core/Spine", "Alloy", block((-.45, 0, 1.44), (3.85, 1.85, .34), .08, .18))
    # Panoramic curved bow visor cap cleanly proud on nose.
    s.put("Bridge/Coaming", "Alloy",
          loft([(1.48, 0, .38, 2.34, 1.02), (2.85, 0, .28, 2.06, .88),
                (3.78, 0, .1, 1.32, .52)], n=20 if s.fine else 10, power=.48))
    s.put("Bridge/Frame", "Graphite",
          loft([(1.92, 0, .68, 2.12, .68), (2.92, 0, .54, 1.86, .56),
                (3.58, 0, .34, 1.32, .38)], n=20 if s.fine else 10, power=.52))
    s.put("Bridge/Visor", "Visor",
          loft([(2.15, 0, .78, 1.92, .64), (3.02, 0, .62, 1.68, .54),
                (3.62, 0, .38, 1.16, .36)], n=20 if s.fine else 10, power=.56))
    s.put("Bridge/Glow", "Ice", block((3.08, 0, .92), (.24, 2.15, .1), .02))
    s.put("Keel/Belly", "Titanium", block((-.35, 0, -1.04), (5.25, 3.15, .52), .12, .32))
    gun(s, "Spinal", 4.58, 0, -.16, .15, 1.25)
    with s.pair():
        # Twin inner + twin outer aft drives.
        engine(s, "Core", -4.45, .82, 0, .64)
        engine(s, "Wing", -4.22, 2.76, -.02, .62)
        # Chunky armoured flank rail-pods.
        s.put("Pod/Rail", "Titanium", block((-.28, 2.78, -.02), (6.15, 1.48, 1.42), .14, .24))
        s.put("Pod/Cap", "Alloy", block((-.18, 2.86, .62), (5.25, 1.12, .38), .08, .16))
        s.put("Pod/Stripe", "Ice", block((.25, 3.48, .12), (4.15, .14, .22), .02))
        s.put("Pod/Band", "Solar", block((-2.55, 2.82, .12), (.55, 1.54, .92), .05))
        s.put("Plating/VentBox", "Solar", block((-.25, .68, 1.6), (1.05, .48, .14), .03))
        if s.fine:
            vents(s, "Rail", (-1.15, 2.84, .84), (1.85, .62), 6)
            vents(s, "Core", (-1.85, .68, 1.58), (.95, .52), 4)
            s.put("Pod/NoseTip", "Graphite", block((2.82, 2.78, -.02), (.68, 1.18, .92), .08, .14))
            s.put("Pod/Nav", "Ice", block((2.98, 2.95, .36), (.28, .22, .14)))
            s.put("Keel/Skid", "Graphite", block((-.15, 2.15, -1.26), (4.15, .32, .26), .05, .08))
    s.hulls.append(block((.15, 0, 0), (8.25, 4.78, 2.68), .14, .48))
    with s.pair():
        s.hulls.append(block((-.65, 2.78, -.02), (7.15, 1.65, 1.58), .1, .2))


def halberd(s):
    """Ref 221 / u: Heavy frigate with tapered prow, swept engine wings and shoulder gun pods."""
    panelled(s, "Prow",
             [(-2.45, 1.98, 1.48), (-1.1, 2.18, 1.58), (.75, 2.02, 1.44),
              (2.35, 1.52, 1.12), (3.85, .94, .74), (4.92, .34, .34)],
             ["Titanium", "Ceramic", "Ceramic", "Alloy", "Ceramic"])
    s.put("Keel/Ram", "Titanium", band(4.65, 5.15, .4, .34, n=10))
    panelled(s, "Reactor",
             [(-4.15, 1.48, 1.16), (-3.25, 2.02, 1.46), (-2.15, 2.08, 1.52)],
             ["Titanium", "Alloy"])
    bridge(s, -.25, 1.54, .82)
    collar(s, -1.65, 2.24, 1.68, .72)
    engine(s, "Main", -5.22, 0, 0, .96)
    s.put("Keel/Skeg", "Graphite", block((.85, 0, -1.32), (4.85, .92, .56), .12, .28))
    s.put("Keel/Radar", "Alloy", block((1.45, 0, -1.58), (2.45, .58, .38), .08, .18))
    with s.pair():
        # Broad swept-back rear engine wings.
        s.put("Drive/Wing", "Titanium",
              plate([(-4.35, 1.25), (-4.18, 3.65), (-2.95, 3.65), (-1.15, 1.55)], 0, .78, .14))
        s.put("Drive/WingPlate", "Alloy",
              plate([(-4.15, 3.35), (-3.15, 3.45), (-1.65, 1.85), (-2.45, 1.65)], .36, .28, .06))
        s.put("Drive/Nacelle", "Alloy",
              loft([(-4.15, 2.85, 0, .58, .74), (-3.45, 2.82, 0, .68, .82),
                    (-2.35, 2.35, 0, .56, .66), (-1.35, 1.82, 0, .32, .42)], power=.54))
        s.put("Drive/Sash", "Solar", band(-3.82, -3.52, .72, .85, 2.82, power=.54))
        engine(s, "Wing", -4.88, 2.85, 0, .68)
        # Forward shoulder weapon pods with heavy cannons.
        s.put("Guns/Pylon", "Graphite", block((1.55, 2.02, .22), (1.95, 1.15, .92), .1, .16))
        s.put("Guns/Housing", "Titanium", block((1.65, 2.78, .28), (2.35, 1.18, 1.04), .12, .2))
        s.put("Guns/Deck", "Alloy", block((1.65, 2.78, .82), (1.92, .94, .26), .06, .12))
        s.put("Guns/Stripe", "Solar", block((1.88, 3.38, .28), (.42, .12, .72), .02))
        gun(s, "Pod", 4.18, 2.78, .28, .24, 1.65)
        if s.fine:
            vents(s, "Hull", (-2.95, .92, 1.48), (1.15, .52), 5)
            vents(s, "Pod", (1.45, 2.78, .96), (1.12, .56), 4)
            for i in range(6):
                s.put(f"Plating/Light_{i}", "Ice",
                      block((.25 + i * .42, 1.98 - i * .16, .08), (.18, .12, .12)))
            s.put("Drive/Fin", "Titanium",
                  plate([(-4.35, .58), (-2.35, .52), (-3.75, 1.38), (-4.28, 1.38)], 0, .14, .04)
                  .transform(lambda x, y, z: (x, 2.78 + y * .18 - z, y)))
    s.hulls.append(spindle([(-5.18, .96, .96), (-2.9, 2.15, 1.62), (-1.1, 2.28, 1.72),
                            (1.3, 1.85, 1.44), (5.05, .28, .28)], n=8))
    with s.pair():
        s.hulls.append(block((-3.25, 2.68, 0), (3.15, 1.85, 1.56), .08, .18))
        s.hulls.append(block((2.05, 2.72, .28), (3.55, 1.38, 1.18), .08, .16))


def haven(s):
    """Ref 223 / w: Wide crescent C-shaped armoured bow carrier around open stern launch deck."""
    # Central forward bow spine and command deck.
    s.put("Bow/Center", "Ceramic", block((2.55, 0, .06), (3.65, 4.15, 1.88), .22, .45))
    s.put("Bow/Shield", "Alloy", block((4.15, 0, .04), (1.38, 3.65, 1.52), .18, .42))
    s.put("Bow/Rib", "Graphite", block((3.25, 0, 1.02), (1.85, 2.45, .36), .08, .18))
    s.put("Bow/Emblem", "Solar", block((3.65, 0, 1.18), (.82, 1.55, .12), .02))
    s.put("Bow/Belly", "Titanium", block((2.15, 0, -1.04), (3.95, 3.55, .52), .14, .34))
    # Recessed open stern launch deck nestled inside the C-curve.
    s.put("Bay/Floor", "Graphite", block((.15, 0, -.36), (3.95, 4.25, .64), .12, .22))
    s.put("Bay/Runway", "Titanium", block((-.15, 0, .01), (3.45, 2.35, .16), .04))
    s.put("Bay/Wall", "Alloy", block((1.45, 0, .18), (.65, 2.75, .92), .08))
    s.put("Bay/CoreGlow", "Ice", block((1.1, 0, .18), (.18, 1.95, .42)))
    s.put("Bay/CentreStripe", "Solar", block((-.25, 0, .1), (2.75, .18, .05)))
    s.mount("Bay_Stern", (-2.25, 0, .15), 180)
    with s.pair():
        # Swept crescent shoulders built from overlapping convex blocks/plates.
        s.put("Bow/Shoulder", "Ceramic",
              plate([(.85, 1.75), (4.48, 1.45), (3.15, 3.95), (-.25, 4.25)], .04, 1.76, .2))
        s.put("Bow/ShoulderArmor", "Alloy",
              plate([(1.15, 1.95), (3.95, 1.75), (2.88, 3.72), (.25, 3.92)], .84, .36, .08))
        s.put("Bow/ShoulderBelly", "Titanium",
              plate([(1.15, 1.95), (3.95, 1.75), (2.88, 3.72), (.25, 3.92)], -.82, .36, .08))
        s.put("Bow/Horn", "Ceramic",
              plate([(-3.55, 4.35), (.95, 3.45), (1.35, 5.15), (-3.85, 5.45)], .02, 1.62, .18))
        s.put("Bow/HornDeck", "Titanium",
              plate([(-3.35, 4.55), (.65, 3.75), (.98, 4.95), (-3.55, 5.18)], .78, .34, .08))
        s.put("Bow/HornBelt", "Solar",
              block((-.85, 4.95, .14), (2.65, .72, .42), .05))
        s.put("Bow/RimGuard", "Graphite",
              plate([(2.45, 3.55), (3.65, 2.35), (3.98, 2.75), (2.65, 4.18)], .06, 1.45, .14))
        # Paired forward command islands and bow defense turrets.
        s.put("Bridge/Island", "Titanium", block((1.45, 2.78, 1.02), (1.85, .86, .68), .08, .14))
        s.put("Bridge/IslandBand", "Ice", block((1.58, 2.78, 1.24), (1.42, .68, .12)))
        s.put("Bridge/IslandRoof", "Ceramic", block((1.42, 2.78, 1.42), (1.58, .78, .26), .05, .1))
        turret(s, "Bow", 3.22, 1.45, 1.02, .36)
        # Launch bay guide rails & lights.
        s.put("Bay/Guide", "Ice", block((-.15, 1.26, .08), (3.15, .16, .08)))
        s.put("Bay/Rail", "Graphite", block((-.25, 2.02, .12), (3.55, .48, .58), .06, .1))
        # Twin aft drives on each crescent horn (4 drives total).
        s.put("Drive/PodOuter", "Titanium", band(-4.25, -2.55, .62, .66, 4.92, .02, power=.54))
        s.put("Drive/PodInner", "Titanium", band(-3.95, -2.35, .56, .6, 3.98, .02, power=.54))
        engine(s, "Outer", -4.78, 4.92, .02, .56)
        engine(s, "Inner", -4.45, 3.98, .02, .5)
        if s.fine:
            vents(s, "Shoulder", (1.65, 3.25, 1.06), (1.55, .62), 6)
            vents(s, "Horn", (-1.85, 4.68, .98), (1.45, .54), 5)
            for i in range(5):
                s.put(f"Bay/Light_{i}", "Solar",
                      block((-1.45 + i * .68, 1.54, -.02), (.28, .12, .1)))
            s.put("Bow/Mast", "Titanium", block((1.22, 2.86, 1.72), (.12, .12, .68)))
    # Convex hull decomposition matching the C-shaped bow + recessed bay + horns.
    s.hulls.append(block((2.75, 0, .04), (4.25, 4.45, 2.15), .16, .45))
    s.hulls.append(block((.15, 0, -.36), (4.05, 4.35, .82)))
    with s.pair():
        s.hulls.append(block((1.95, 2.98, .04), (4.15, 2.45, 1.98), .12, .32))
        s.hulls.append(block((-1.85, 4.62, .02), (5.35, 1.95, 1.75), .12, .25))


def outpost(s):
    """Ref 230 / II: Massive armored Terran orbital outpost with forward docking pier."""
    def disc(mat, name, profile, dx=0.):
        mesh = vertical(spindle(profile, n=40 if s.fine else 20))
        s.put("Station/" + name, mat, mesh.transform(lambda x, y, z: (x + dx, y, z)))

    # Heavy multi-tiered circular armored bastion core.
    disc("Graphite", "Core", [(-1.65, 2.25), (-1.15, 3.65), (-.45, 4.18), (.45, 4.18), (1.05, 3.45)], -.55)
    disc("Titanium", "Belly", [(-2.05, 1.65), (-1.75, 2.85), (-1.15, 3.72), (-.55, 4.02)], -.55)
    disc("Alloy", "Deck", [(.25, 4.12), (.78, 3.85), (1.28, 3.12), (1.58, 2.15)], -.55)
    disc("Ceramic", "Dome", [(1.12, 3.05), (1.48, 2.45), (1.76, 1.55)], -.55)
    disc("Graphite", "CrownRing", [(1.58, 1.48), (1.88, 1.24)], -.55)
    disc("Ice", "SensorCore", [(1.82, .86), (1.94, .68)], -.55)
    # Central elevated heavy turret.
    turret(s, "Center", -.55, 0, 1.88, .48)
    # Prominent forward docking pier (+X).
    s.put("Pier/Base", "Graphite", block((2.55, 0, -.12), (4.45, 2.28, 1.42), .18, .32))
    s.put("Pier/Armor", "Alloy", block((2.65, 0, .42), (4.15, 2.12, .64), .12, .24))
    s.put("Pier/Deck", "Ceramic", block((2.75, 0, .74), (3.65, 1.58, .28), .06, .14))
    s.put("Pier/Runway", "Titanium", block((2.85, 0, .89), (3.35, .86, .08)))
    s.put("Pier/Stripe", "Solar", block((2.85, 0, .94), (3.15, .14, .05)))
    s.put("Pier/DockCap", "Titanium", band(4.55, 4.92, .74, .42, 0, -.08, n=12))
    s.put("Pier/DockGlow", "Ice", band(4.86, 4.96, .48, .22, 0, -.08, n=12))
    # Rear station-keeping thruster.
    engine(s, "Station", -4.78, 0, -.18, .72)
    with s.pair():
        # Forward diagonal armored wing bastions.
        s.put("Bastion/ForeArm", "Alloy",
              plate([(.35, 2.45), (2.25, 2.15), (1.45, 4.55), (-1.15, 4.35)], -.06, 1.38, .18))
        s.put("Bastion/ForeCap", "Ceramic",
              plate([(.45, 2.65), (1.92, 2.42), (1.28, 4.25), (-.88, 4.08)], .68, .34, .08))
        s.put("Bastion/ForeGlow", "Ice", block((.85, 3.85, .28), (.92, .18, .24)))
        s.put("Bastion/ForeGunPod", "Titanium", block((1.48, 3.75, .12), (1.35, .74, .78), .08, .12))
        gun(s, "Fore", 2.95, 3.75, .12, .18, 1.25)
        # Aft swept broadside bastions with lateral defense guns.
        s.put("Bastion/AftArm", "Titanium",
              plate([(-3.85, 2.05), (-1.05, 2.85), (-1.65, 4.88), (-4.18, 3.65)], -.12, 1.28, .16))
        s.put("Bastion/AftCap", "Ceramic",
              plate([(-3.55, 2.35), (-1.35, 3.02), (-1.85, 4.58), (-3.85, 3.55)], .58, .3, .08))
        s.put("Bastion/AftStripe", "Solar", block((-2.75, 4.18, .18), (1.25, .22, .38), .03))
        s.put("Bastion/FlankBase", "Graphite", block((-2.45, 4.48, -.02), (.98, .78, .66), .08, .12))
        # Lateral emitter mount facing outward (+Y port / -Y starboard).
        s.mount("Weapon_Flank", (-2.45, 4.98, -.02), 90)
        # Guide lights along the forward docking pier.
        s.put("Pier/LightRail", "Ice", block((2.85, .58, .92), (3.15, .09, .06)))
        if s.fine:
            vents(s, "Core", (-.55, 2.38, 1.38), (1.65, .64), 6)
            vents(s, "Pier", (1.85, 1.04, .82), (1.35, .36), 5)
            for i in range(4):
                s.put(f"Station/Marker_{i}", "Solar",
                      block((-1.85 + i * .82, 3.25, .86), (.32, .22, .12)))
    # Convex hull decomposition for core, pier, and 4 wing bastions.
    s.hulls.append(vertical(spindle([(-1.95, 2.6), (-.45, 4.25), (1.25, 3.45), (1.92, 1.35)], n=10)
                            ).transform(lambda x, y, z: (x - .55, y, z)))
    s.hulls.append(block((2.75, 0, .06), (4.35, 2.35, 1.68), .14, .28))
    with s.pair():
        s.hulls.append(block((.55, 3.55, 0), (2.75, 2.15, 1.48), .12, .2))
        s.hulls.append(block((-2.65, 3.65, -.06), (2.95, 2.25, 1.38), .12, .2))


def fortress(s):
    """Ref 231 / JI: Colossal armored Terran Earth starbase with four radial docking piers."""
    def disc(mat, name, profile):
        s.put("Station/" + name, mat, vertical(spindle(profile, n=48 if s.fine else 20)))

    # Massive octagonal-tiered central reactor core & citadel superstructure.
    disc("Graphite", "Core", [(-1.85, 2.45), (-1.25, 4.05), (-.45, 4.55), (.45, 4.55), (1.15, 3.85)])
    disc("Titanium", "Belly", [(-2.35, 1.85), (-1.92, 3.25), (-1.22, 4.12), (-.55, 4.42)])
    disc("Alloy", "MainDeck", [(.18, 4.48), (.78, 4.18), (1.32, 3.45), (1.62, 2.55)])
    disc("Ceramic", "ArmorRing", [(1.12, 3.42), (1.48, 2.88), (1.82, 2.02)])
    disc("Graphite", "CitadelBase", [(1.68, 1.98), (2.15, 1.62)])
    disc("Titanium", "CitadelCap", [(2.05, 1.66), (2.32, 1.24)])
    disc("Ice", "ObsRing", [(2.12, 1.32), (2.28, 1.12)])
    disc("Ice", "BeaconCore", [(2.28, .66), (2.42, .48)])
    # Elevated central heavy defense turret (clears bow pier cleanly).
    turret(s, "Center", 0., 0, 2.32, .56)

    # Forward (+X) & Aft (-X) armored radial docking piers.
    for sign, label in ((1., "Bow"), (-1., "Aft")):
        s.put(f"Pier/{label}_Base", "Graphite", block((sign * 3.15, 0, -.12), (3.85, 2.05, 1.34), .16, .28))
        s.put(f"Pier/{label}_Armor", "Alloy", block((sign * 3.25, 0, .42), (3.45, 1.86, .58), .1, .22))
        s.put(f"Pier/{label}_Deck", "Ceramic", block((sign * 3.32, 0, .72), (3.05, 1.38, .26), .05, .12))
        s.put(f"Pier/{label}_Stripe", "Solar", block((sign * 3.32, 0, .86), (2.65, .16, .06)))
        cap_x = (4.82, 5.18) if sign > 0 else (-5.18, -4.82)
        glow_x = (5.12, 5.22) if sign > 0 else (-5.22, -5.12)
        s.put(f"Pier/{label}_Cap", "Titanium", band(cap_x[0], cap_x[1], .68, .38, 0, -.06, n=12))
        s.put(f"Pier/{label}_Glow", "Ice", band(glow_x[0], glow_x[1], .44, .2, 0, -.06, n=12))
    # Rear station-keeping drive cluster on the stern pier.
    engine(s, "Main", -5.28, 0, -.12, .68)

    with s.pair():
        # Lateral (+Y / -Y) armored radial docking piers.
        s.put("Pier/FlankBase", "Graphite", block((0, 3.65, -.12), (1.92, 3.45, 1.28), .14, .24))
        s.put("Pier/FlankArmor", "Alloy", block((0, 3.72, .38), (1.72, 3.12, .56), .1, .2))
        s.put("Pier/FlankDeck", "Ceramic", block((0, 3.78, .68), (1.28, 2.75, .24), .05, .12))
        s.put("Pier/FlankStripe", "Solar", block((0, 3.78, .82), (.16, 2.35, .06)))
        s.put("Pier/FlankGlow", "Ice", block((0, 5.34, -.04), (.72, .12, .34)))
        s.mount("Weapon_Flank", (0, 5.65, -.02), 90)

        # Heavy diagonal broadside bastion decks bridging the radial piers.
        s.put("Bastion/ForeDeck", "Titanium",
              plate([(1.55, 1.45), (3.65, 1.45), (3.95, 3.65), (1.65, 4.15)], -.06, 1.24, .16))
        s.put("Bastion/ForeCap", "Ceramic",
              plate([(1.85, 1.72), (3.35, 1.72), (3.62, 3.38), (1.92, 3.82)], .62, .3, .08))
        s.put("Bastion/ForePod", "Graphite", block((3.25, 3.25, .18), (1.32, .86, .74), .08, .12))
        gun(s, "Bow", 4.55, 3.25, .18, .19, 1.35)

        s.put("Bastion/AftDeck", "Titanium",
              plate([(-3.75, 1.45), (-1.55, 1.45), (-1.65, 4.15), (-3.95, 3.55)], -.08, 1.2, .16))
        s.put("Bastion/AftCap", "Ceramic",
              plate([(-3.45, 1.72), (-1.85, 1.72), (-1.92, 3.82), (-3.62, 3.28)], .58, .28, .08))
        s.put("Bastion/AftPod", "Graphite", block((-3.25, 3.15, .18), (1.28, .82, .72), .08, .12))
        s.mount("Weapon_Aft", (-4.18, 3.15, .18), 180)

        if s.fine:
            vents(s, "Bow", (2.65, 2.75, .86), (1.2, .52), 5)
            vents(s, "Aft", (-2.65, 2.75, .82), (1.2, .52), 5)
            for i in range(4):
                s.put(f"Pier/Light_{i}", "Ice",
                      block((2.15 + i * .68, .72, .88), (.26, .09, .06)))
                s.put(f"Bastion/Mark_{i}", "Solar",
                      block((-2.3 + i * .58, 3.85, .82), (.26, .18, .09)))

    # Convex hull decomposition matching core, piers, and diagonal bastions.
    s.hulls.append(vertical(spindle([(-2.2, 2.65), (-.45, 4.62), (1.35, 3.62), (2.35, 1.45)], n=10)))
    s.hulls.append(block((3.25, 0, .06), (4.0, 2.15, 1.56), .14, .26))
    s.hulls.append(block((-3.25, 0, .04), (4.0, 2.15, 1.56), .14, .26))
    with s.pair():
        s.hulls.append(block((0, 3.72, .04), (2.05, 3.55, 1.5), .12, .22))
        s.hulls.append(block((2.75, 2.85, .04), (2.65, 2.65, 1.42), .12, .2))
        s.hulls.append(block((-2.75, 2.85, .02), (2.65, 2.65, 1.38), .12, .2))




def twinboom(s):
    """Short armoured bridge suspended between two full-length laser pods."""
    panelled(s, "Bridge", [(-9, 2, 1), (-7, 3.4, 1.4), (-3, 3.8, 1.55),
                           (0, 3.2, 1.3), (3, 1.5, .82), (4.2, .8, .45)],
             ["Titanium", "Ceramic", "Alloy", "Ceramic", "Titanium"])
    cockpit(s, .55, 1.06, 1.95)
    s.put("Keel/Spar", "Graphite", block((-3, 0, -.18), (6.2, 13, 1.38), .28, .64))
    s.put("Keel/Belly", "Alloy", block((-3, 0, -1.32), (7.4, 3.4, .91), .22, .55))
    s.hulls.append(block((-2.5, 0, 0), (13, 10, 3.1), .4, 1.2))
    with s.pair():
        engine(s, "Main", -12, 5.48, -.25, 1.04)
        engine(s, "Outer", -12, 7.66, -.25, 1.04)
        s.put("Drive/Shroud", "Titanium", band(-10.96, -6.6, 2.13, 1.22, 6.57, -.22, power=.56))
        s.put("Plating/Arm", "Ceramic", loft([
            (-9.3, 5.85, 0, 1.64, 1.22), (-6.5, 6.4, 0, 2.32, 1.47),
            (-1, 6.57, 0, 2.15, 1.3), (4, 6.57, -.14, 1.94, 1.14),
            (9.5, 6.57, -.28, 1.71, .91)], n=20 if s.fine else 8, power=.49))
        s.put("Guns/Collar", "Alloy", band(8.7, 11.32, 1.74, .89, 6.57, -.36, power=.45))
        s.put("Guns/Aperture", "Graphite", band(11, 11.8, 1.6, .69, 6.57, -.39, power=.45))
        gun(s, "Arm", 12, 6.57, -.39, .51, 2.5)
        s.put("Plating/Stripe", "Solar", band(9.32, 9.71, 1.79, .93, 6.57, -.36, power=.45))
        s.put("Plating/Brace", "Alloy", block((-3.4, 4, .58), (4.6, 3.4, .83), .18, .5))
        vents(s, "Radiator", (-4.2, 6.5, 1.43), (3.4, 1.9), 9)
        if s.fine:
            for i in range(5):
                s.put(f"Guns/Inductor_{i}", "Titanium",
                      band(4+i*.79, 4.33+i*.79, 1.97, 1.14, 6.57, -.2, power=.45))
        s.hulls.append(block((0, 6.24, -.22), (24, 4.24, 2.5), .32, .85))
