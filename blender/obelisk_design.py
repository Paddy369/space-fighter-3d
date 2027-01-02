"""Aurean Obelisk: a frigate shaped like a fallen monolith, with a pyramid bow and a lit spine.

Port half in metres, +X forward, +Z up. Gold courses are parted by obsidian bands. Two turrets sit
on the deck and two on the flanks.
"""

from aurean_kit import BRASS, DARK, GOLD, IVORY, UP, AureanKit, blade, monolith
from hardsurface import Frame, vec

BODY = monolith([(-25.5, 5.4, 5.2, -5.2, 1.2), (-23.0, 6.9, 6.6, -6.4, 1.5), (-13.0, 7.1, 6.7, -6.6, 1.5), (-11.4, 7.1, 6.7, -6.6, 1.5), (2.0, 6.4, 6.0, -6.0, 1.35),
                 (3.6, 6.4, 6.0, -6.0, 1.35), (15.5, 5.6, 5.2, -5.2, 1.2), (17.0, 5.6, 5.2, -5.2, 1.2), (32.0, .22, .2, -.2, .05)])
BANDS = (2, 4, 6)


def monument(k):
    k.prefix = "Hull_"
    mats = {4: DARK, 3: BRASS, 1: GOLD} | {(r, i): DARK for r in BANDS for i in range(5)} | {(7, i): IVORY for i in range(5)} | {(0, i): DARK for i in range(5)}
    k.skin(BODY, GOLD, mats, ends={0: "gun"}, busy=1.3, inlay=((1, 2), (3, 2), (5, 2), (7, 2), (7, 0)), decals=(
        ("hatch", 1.3, 2, .3, 2.2, 1.8, .24), ("slots", 3.3, 2, .3, 8, 2.0, .7), ("hatch", 5.4, 2, .7, 2.2, 1.6, .2), ("field", 5.7, 2, .35, 2.6, 1., "bone"), ("slots", 5.25, 2, .3, 7, 1.6, .6), ("slots", 3.5, 4, .5, 9, 3., 1.), ("hatch", 1.5, 4, .5, 3., 2.2, .3)))
    at = lambda x, i, f=.5, h=None: BODY.frame(BODY.at_x(x, i, f), i, f, k.kw["h"] if h is None else h)
    for i in (1, 2):
        k.crest(BODY, i, .09, IVORY, 1, 7)
    for r in BANDS:  # Clasps stand over each dark band.
        for f in (.2, .5, .8):
            k.pod(BODY.frame(r + .5, 2, f, 0), 0, 0, 1.0, 1.5, .34, .08, GOLD, .3)
            k.lamp(BODY.frame(r + .5, 2, f, .34), 0, 0, .5, .14, .03, "violet_glow")
        k.pod(BODY.frame(r + .5, 0, .62, 0), 0, 0, 1.0, 2.2, .30, .08, GOLD, .3)
    for r, n in ((1, 12), (3, 16), (5, 14)):  # Crew decks.
        for f in (.38, .62) if r != 5 else (.5,):
            k.beads(BODY, 2, f, r + .1, r + .9, n, .36, .17, "lamp_amber", skip=5)
    k.beads(BODY, 3, .5, 1.05, 5.95, 26, .7, .16)
    # Lit spine from the bow pyramid to the citadel.
    k.trench(at(9.5, 0, 0), 10.0, 1.7, 40, solo=True)
    k.trench(at(-1.6, 0, 0), 5.6, 1.7, 26, solo=True)
    k.chevrons(at(20.5, 0, 0, .05), 4, 1.5, mat=BRASS)
    k.sigil(at(16.2, 0, 0, .03), 1.25, solo=True)
    for x in (13.0, 6.5, -1.0):
        k.vent(at(x, 0, .62, 0), 0, 0, 1.8, 1.1, 7, z=.12, mat=BRASS)
    for x, c in ((-20, "lamp_amber"), (8, "lamp_white"), (22, "lamp_white")):
        k.pill(at(x, 1), 0, 0, .9, .26, c, BRASS)
    k.crystal((26.5, 0, 3.0), (1, 0, -.36), 4.4, .5, 6, solo=True, cage=BRASS)


def citadel(k):
    k.prefix = "Citadel_"
    top = 6.5
    plan = lambda x0, x1, w, c: [(x1, 0), (x1, w - c), (x1 - c, w), (x0 + c, w), (x0, w - c), (x0, 0)]
    k.ziggurat([(plan(-21.5, -5.4, 4.9, 1.2), top, 8.6, .55), (plan(-20.0, -7.6, 3.6, .9), 8.6, 10.5, .5), (plan(-18.6, -10.4, 2.4, .7), 10.5, 12.2, .45)], (GOLD, DARK, GOLD), size=(3.2, 1.9))
    f = Frame((-10.9, 0, 11.55), (0, 1, 0), (1, 0, .27))  # Bridge window under the top cornice.
    k.plate(f, [(-1.5, -.34), (1.5, -.34), (1.35, .36), (-1.35, .36)], .07, .02, "glass", "Bridge", base=.1, tint=(.30, .14, .55), solo=True, decals=())
    k.battery((-8.9, 0, 10.5), .62, solo=True)
    k.lathe((-16.6, 0, 12.2), UP, [(0, 0), (0, .9), (.4, .9), (.7, .45), (4.6, .10), (4.6, 0)], BRASS, "Mast", 16)
    for z, w in ((13.6, 1.8), (14.7, 1.2)):
        k.rod((-16.6, 0, z), (-16.6, w, z), .07, "steel", "Yard", 8)
    k.lathe((-13.6, 0, 12.2), UP, [(0, 0), (0, .8), (.25, .8), (.25, 0)], DARK, "Socle", 20)
    k.crystal((-13.6, 0, 13.3), (0, 0, 1), 2.4, .42, 6, solo=True)


def flanks(k):
    k.prefix = "Flank_"
    # Long buttress blades with a turret ledge each.
    fin = blade([((-20.5, 6.8, -.6), (10.5, 6.0, -.6), .95, .22), ((-19.0, 8.9, -.6), (3.5, 8.6, -.6), .55, .14), ((-17.6, 10.3, -.6), (-5.5, 10.2, -.6), .2, .07)], deck=.55)
    k.skin(fin, GOLD, {7: IVORY, 3: BRASS, 4: DARK, 5: DARK, 6: DARK}, ends={2: IVORY}, size=(3.4, 1.6), name="Buttress", inlay=((0, 1),), decals=(("slots", .5, 1, .3, 8, 1.8, .6), ("hatch", .5, 1, .75, 1.6, 1.1, .2)))
    k.battery((-2.0, 7.7, -.1), .72)
    for i in range(9):
        k.rod((-18. + i * 1.15, 7.0, -1.1), (-18. + i * 1.15, 8.6, -.9), .12, "steel", "Brace", 8, far=False)
    # Stern fins, above and below the drives.
    for s, tip in ((1, 15.6), (-1, -13.0)):
        tail = blade([((-25.0, 5.4, s * 5.2), (-15.5, 5.4, s * 5.6), .62, .16), ((-28.6, 7.6, s * 10.5), (-22.5, 7.6, s * 10.5), .4, .1), ((-31.3, 9.0, tip), (-28.8, 9.0, tip), .14, .05)], deck=.5)
        k.skin(tail, GOLD if s > 0 else DARK, {7: IVORY, 3: BRASS}, ends={2: IVORY}, size=(2.8, 1.6), name="Fin", inlay=((0, 1), (0, 5)), decals=(("slots", .5, 1, .5, 7, 1.6, .5),))
        k.beads(tail, 7, .5, .2, 1.8, 10, .45, .09)
    # Keel gun and belly works.
    k.slab([(-16, 0), (8, 0), (6, 2.2), (-14.5, 2.2)], -7.7, -6.0, .4, DARK, skip=(0,), name="Keel", size=(3.2, 1.6), busy=.8, h=.04, c=.012)
    k.crystal((2.0, 0, -7.8), (1, 0, 0), 5.0, .7, 8, solo=True, cage=BRASS)


def engine(k):
    k.prefix = "Drive_"
    for z in (2.9, -2.9):
        k.thruster((-31.6, 3.1, z), 2.35, 6.9, 8)
    k.lathe((-28.4, 0, 0), (1, 0, 0), [(0, 0), (0, 1.0), (.5, 1.25), (3.6, 1.25), (3.6, 0)], "frame", "Pump", 24)
    for z in (-1, 1):
        k.tube([(-28.0, .5, z * .5), (-27.4, 1.0, z * 3.), (-25.2, 1.2, z * 3.8)], .28, "pipe", "Feed", 12, .6)


def build():
    k = AureanKit(seed=1107, g=2.6)
    for section in (monument, citadel, flanks, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-25.0, -31.5, 0, .5, .12),), "rust": .03, "dust": .3}
SOCKETS = tuple((f"{n}_{side}", (x, s * y, z), yaw) for n, x, y, z, yaw in (("Engine_Upper", -31.65, 3.1, 2.9, 180), ("Engine_Lower", -31.65, 3.1, -2.9, 180), ("Weapon_Flank", 1.25, 7.7, .6, 0)) for side, s in (("L", 1), ("R", -1))) + (("Weapon_Deck", (-6.1, 0, 11.1), 0),)
COLLISION = [((-25.5, -7.2, -7.), (17., 7.2, 6.8), 1.5), ((17., -4.6, -4.2), (30., 4.6, 4.2), 3.), ((-31.5, -5.8, -5.6), (-25., 5.8, 5.6), 1.5), ((-21.5, -4.9, 6.2), (-5.2, 4.9, 12.4), 1.5), ((-20., 6.6, -1.6), (4., 9.8, 1.), .6), ((-20., -9.8, -1.6), (4., -6.6, 1.), .6),
             ((-30.5, 5.5, 5.), (-16., 9., 15.), 2.), ((-30.5, -9., 5.), (-16., -5.5, 15.), 2.)]
SHOTS = {"concept": ((-11.2, -65.0, 58.2), (.5, 0, 0), 42), "bow": ((56., -30., 21.), (3., -1., 0), 42), "tail": ((-58., -32., 25.), (-3., -1., 1), 42), "deck": ((12., -22., 24.), (-7., -1.5, 5.), 42)}
