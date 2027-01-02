"""Stand-ins for the five large Ozuun hulls."""

from math import cos, radians, sin

from .geometry import rings
from .ozuun import block, box, drive, shard, spine, stone


def tier(s, name, mat, r, z0, z1, top=1., x=0., y=0., sides=4, phase=0., wide=1., detail=False):
    """Upright block: half width `r` at the foot, `r * top` at the top. `wide` stretches it along X."""
    if detail and not s.fine:
        return
    a = [radians(360 * (i + phase) / sides) for i in range(sides)]
    s.put(name, mat, rings([[(x + r * k * wide * cos(t), y + r * k * sin(t), z) for t in a] for z, k in ((z0, 1.), (z1, top))], False))


def tie(s, name, lo, hi):
    """Thread of light that holds a floating piece."""
    block(s, f"Tie/{name}", "Violet", lo, hi)


def obsidian(s):
    spine(s, -27, 20, 1., (-20, 12, 9))
    stone(s, "Hull/Spear", "Obsidian", [(6, 0, 0, 5.5, 3.4), (12, 0, 0, 4.8, 3), (30, 0, 0, .1, .1)])
    with s.pair():
        for i, (x, y) in enumerate(((5.5, 10.2), (-4.5, 11.6), (-14, 9.6), (-20.9, 6.8))):
            stone(s, f"Hull/Flake_{i}", ("Obsidian", "Amethyst")[i % 2], [(x - 10.5 + i, y * .55, 0, y * .42, 2.2), (x, y * .4, .3, y * .32, 3.)])
            stone(s, f"Hull/Inlay_{i}", "Inlay", [(x - 6, y * .5, .3, y * .3, 2.6), (x - 4, y * .5, .3, y * .3, 2.8)], detail=True)
        shard(s, "Pod", 21, 7.6, -.8, 14, .7)
        tie(s, "Pod", (13, 2, -.9), (13.4, 7.4, -.7))
        drive(s, "Inner", -28.2, 1.7, .25, 1.15)
        drive(s, "Wing", -28.4, 4.3, .1, .8)
        box(s, (-28, 0, -3), (6, 9, 3))
    box(s, (6, -4.5, -3), (28, 4.5, 3))


def basalt(s):
    spine(s, -40, 36, 1.5)
    tie(s, "Joint", (-20, -24, -10), (-19.6, 24, 10))
    for row, last in ((-2, 2), (-1, 3), (0, 4), (1, 3), (2, 2)):
        for j in range(last + 1):
            y, z = (j + row % 2 / 2) * 5.3, row * 4.59
            d = (y * y + z * z) ** .5 / 5.3
            if j + row % 2 / 2 > last or d == 0:
                continue
            put = lambda: stone(s, f"Pipe/{row + 2}_{j}", ("Obsidian", "Amethyst", "Quartz")[(row + 2 * j) % 3], [(-41 + 3.6 * abs(d - 1), y, z, 2.7, 2.7), (38 - 8.6 * d, y, z, 2.7, 2.7), (39.5 - 8.6 * d, y, z, 1.8, 1.8)], 6, .5)
            if y:
                with s.pair():
                    put()
            else:
                put()
            if y:
                with s.pair():
                    stone(s, f"Pipe/{row + 2}_{j}_Joint", "Violet", [(-4 - 2 * j, y, z, 2.8, 2.8), (-3.2 - 2 * j, y, z, 2.8, 2.8)], 6, .5, detail=True)
    stone(s, "Beam/Prong", "Quartz", [(8, 0, 0, 3.3, 3.3), (33, 0, 0, 3.2, 3.2), (45, 0, 0, .1, .1)], 3, .25)
    with s.pair():
        shard(s, "Battery", 21, 26.6, .6, 15, 1.)
        tie(s, "Battery", (9, 15, .5), (9.4, 26.5, .7))
        drive(s, "Wing", -39.6, 10.6, 0, 2.2)
        box(s, (-41, 0, -12), (14, 24, 12))
    box(s, (14, -9, -8), (44, 9, 8))
    drive(s, "Main", -43.4, 0, 0, 2.5)
    s.mount("Weapon_Spine", (45.4, 0, 0))


def onyx(s):
    spine(s, -52, 50, 2., (-36, 32, 30))
    diamond = lambda name, mat, x, y, r, z0, z1, top: tier(s, name, mat, r, z0, z1, top, x, y, wide=62 / 47)
    diamond("Heart/Upper", "Obsidian", 0, 0, 33, .2, 11.5, .42)
    diamond("Heart/Lower", "Amethyst", 0, 0, 33, -14, -.2, 1.)
    tie(s, "Crown", (-1, -1, 2), (1, 1, 22))
    for i, (r, z) in enumerate(((15.5, 12), (12, 14.4), (9, 16.8), (6, 19))):
        diamond(f"Crown/Tier_{i}", ("Obsidian", "Amethyst")[i % 2], 0, 0, r, z - .2, z + 2.4, .9)
    diamond("Crown/Point", "Quartz", 0, 0, 3.6, 21, 28, .05)
    stone(s, "Wedge/Bow", "Obsidian", [(31, 0, 0, 23, 6), (62, 0, 0, .1, .1)])
    stone(s, "Wedge/Stern", "Amethyst", [(-51, 0, 0, 9, 2.5), (-35, 0, 0, 20, 6)])
    with s.pair():
        stone(s, "Wedge/Flank", "Amethyst", [(-24, 30, 0, .2, .2), (0, 37, 0, 10, 5), (24, 30, 0, .2, .2)])
        stone(s, "Wedge/Inlay", "Inlay", [(-12, 34, .3, 5, 2.7), (12, 34, .3, 5, 2.7)], detail=True)
        for i in range(5):
            stone(s, f"Battery/{i}", "Quartz", [(33 - 6 * i, 17 + 5 * i, .3, .2, .2), (40 - 6 * i, 17 + 5 * i, .3, 1.2, 1.4), (48 - 6 * i, 17 + 5 * i, .3, .1, .1)])
            stone(s, f"Battery/{i}_Setting", "Inlay", [(39 - 6 * i, 17 + 5 * i, .3, 1.3, 1.5), (40 - 6 * i, 17 + 5 * i, .3, 1.4, 1.6)], detail=True)
        shard(s, "Fore", 28.5, 15.5, 9.6, 15, 1.)
        shard(s, "Aft", -8.5, 20, 13.4, 15, 1.)
        for i in range(5):
            tie(s, f"Battery_{i}", (37 - 6 * i, 11 + 5 * i, .2), (37.4 - 6 * i, 17 + 5 * i, .4))
        for name, x, y, z in (("Fore", 20, 15.5, 9.5), ("Aft", -17, 20, 13.3)):
            tie(s, name, (x, y - .2, 2), (x + .4, y + .2, z))
        drive(s, "Core", -56, 4.3, -.2, 2.9)
        drive(s, "Side", -50, 11.4, -.2, 2.1)
        box(s, (-16, 24, -5), (16, 40, 5))
    box(s, (-50, -24, -10), (46, 24, 11))


def geode(s):
    spine(s, -60, 34, 4., (-40, 30, 30))
    with s.pair():
        rows = [(-70, 10, 9, 14), (-40, 24, 16, 26), (0, 31, 13, 29), (30, 32, 10, 24), (58, 30, 4, 10)]
        stone(s, "Shell/Crust", "Obsidian", [(x, y + 2, 0, w, h) for x, y, w, h in rows], 6)
        stone(s, "Shell/Lining", "Quartz", [(x, y - 1.5, 0, w * .8, h * .85) for x, y, w, h in rows], 6)
        stone(s, "Shell/Inlay", "Inlay", [(-30, 29, 1, 13, 25), (10, 34, 1, 11, 25)], detail=True)
        for i in range(5):
            stone(s, f"Cavern/Point_{i}", "Violet", [(-52, 3 + 2 * i, 5 - 3 * i, 2, 2), (-24 - 3 * i, 2 + 1.4 * i, 3 - 2 * i, .2, .2)], 6, detail=True)
        stone(s, "Shell/Splinter", "Obsidian", [(60, 20, 4, .5, .5), (68, 20, 4, 3, 3), (76, 20, 4, .2, .2)])
        tie(s, "Splinter", (50, 19.8, 3.9), (68, 20.2, 4.1))
        for name, x in (("Aft", -23), ("Fore", 23)):
            tier(s, f"Gate/{name}", "Amethyst", 7, -8, -6.5, .95, x, 36, 6)
            s.mount("Bay_" + name, (x, 52, -2), 90)
        drive(s, "Wing", -72, 10.4, 1, 3.6)
        box(s, (-70, 12, -22), (54, 44, 24))
    for i in range(6):
        tier(s, f"Deck/Pad_{i}", ("Obsidian", "Amethyst")[i % 2], 7, -10 - i * .5, -8.4 - i * .5, .95, -40 + 15.5 * i, 0, 6)
    box(s, (-74, -12, -14), (-50, 12, 16))
    drive(s, "Core", -73.5, 0, 1, 5)


def monolith(s):
    for i, (r, z0, z1, k) in enumerate(((56, -5, -1, .97), (47, -1.2, 3, .96), (38, 2.8, 7, .95), (30, 6.8, 11, .94))):
        for turn in (0, .5):
            tier(s, f"Star/{i}_{int(turn * 2)}", ("Obsidian", "Amethyst")[(i + int(turn * 2)) % 2], r if not turn else r * .8, z0, z1 - turn * .4, k, phase=turn)
    for i, (r, z0, z1, k) in enumerate(((26, 10.8, 20.5, .93), (22, 20.3, 46.5, .86), (17.4, 46.3, 66.5, .87), (13.6, 66.3, 78, .88))):
        tier(s, f"Tower/Tier_{i}", ("Obsidian", "Amethyst")[i % 2], r, z0, z1, k, phase=.5)
        tier(s, f"Tower/Seam_{i}", "Violet", r * k * .96, z1 - .8, z1 + .5, 1., phase=.5, detail=True)
    tier(s, "Tower/Cap", "Violet", 10, 77.8, 94, .03, phase=.5)
    tier(s, "Root/Upper", "Amethyst", 40, -16, -4.8, 1.)
    tier(s, "Root/Lower", "Obsidian", 4, -58, -15.8, 4.5, phase=.5)
    spine(s, -99, 99, 1.)
    tier(s, "Core/Ring", "Violet", 97, -.05, .05, 1., sides=24)
    for a in range(0, 360, 90):
        for d in (-20.5, 0, 20.5):
            slab(s, a, d)
    s.mount("Weapon_Center", (0, 0, 95))
    with s.pair():
        s.mount("Weapon_Bow", (97.4, 7, 11))
        s.mount("Weapon_Aft", (-97.4, 7, 11), 180)
        s.mount("Weapon_Flank", (0, 99.4, 12.3), 90)
    block(s, "Dock/Stern", "Obsidian", (-97, -4, -3), (-88, 4, 4))
    drive(s, "Main", -97.8, 0, .5, 3.9)
    box(s, (-30, -30, -14), (30, 30, 20))
    box(s, (-15, -15, 18), (15, 15, 78))


def slab(s, a, d):
    """Slab of the broken ring at `a` degrees plus `d`, with its crystals or guns."""
    t, lift, hi = radians(a + d), 0 if d else 2.4, 94 if d else 99
    at = lambda r, q, z: (r * cos(t) - q * sin(t), r * sin(t) + q * cos(t), z + lift)
    plan = ((60, -9.6), (hi - 5, -15.5), (hi, -11), (hi, 11), (hi - 5, 15.5), (60, 9.6))
    name = f"Ring/{a}_{int(d + 21)}"
    for i, (z0, z1, k) in enumerate(((-6.4, -2.8, .94), (-3, 1.9, 1.), (1.7, 5, .9))):
        if i == 0 and not s.fine:
            continue
        mid = (60 + hi) / 2
        s.put(f"{name}_{i}", ("Obsidian", "Amethyst")[(i + bool(d)) % 2], rings([[at(mid + (r - mid) * k, q * k, z) for r, q in plan] for z in (z0, z1)], False))
    if d:
        for i, (r, q) in enumerate(((75, 0), (71, 4), (79, 4), (71, -4), (79, -4))):
            x, y, z = at(r, q, 4.8)
            tier(s, f"{name}_Spire_{i}", "Quartz", 2.2, z, z + 15 - 2 * i, .2, x, y, 6, detail=True)
    else:
        x, y, _ = at(84, 0, 0)
        tier(s, name + "_Mount", "Obsidian", 5, 7, 9.2, .8, x, y)
        s.put(name + "_Gun", "Quartz", rings([[at(r, q * w, 8 + h * w) for q, h in ((-1, 0), (0, -1), (1, 0), (0, 1))] for r, w in ((72, .2), (84, 1.8), (99, .2))], False))
        lo, top = at(60, -12, -5), at(99, 12, 6)
        box(s, [min(p, q) for p, q in zip(lo, top)], [max(p, q) for p, q in zip(lo, top)])
