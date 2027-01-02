"""Syrrith Briar: a heavy lancer of two split canes that cross around the heart, with a beam thorn on both forward tips."""

from hardsurface import vec
from syrrith_kit import SyrrithKit


def cane(k, s, z, coat, scale, dark):
    """One cane from its aft tip on side `s` to the forward tip on the other side. Two strands part around the middle."""
    k.prefix = "Cane_"
    q = lambda *pts: [(x, y * s, h) for x, y, h in pts]
    kw = dict(solo=True)
    main = k.blade(q((-12.5, 8.1, z * .4), (-8.4, 6.5, z), (-4.2, 4.0, z), (-.2, 1.75, z), (3.2, -1.1, z), (6.6, -4.9, z), (9.4, -6.6, z * .7), (11.3, -6.72, .02)), [(0, .016), (.22, .95), (.46, .68), (.72, 1.12), (1, .05)], [(0, .016), (.3, .34), (.75, .38), (1, .05)], coat,
                   bow=.4, roll=10 * s, skew=.3 * s, size=(2.6, .44), ridge="rib", ribs=10, tip=(.90, "hull_ivory"), name="Main", decals=(("gills", .30, .1 * s, 8, .8, .24), ("gills", .62, .1 * s, 8, .8, .24), ("gland", .83, .2 * s, .22, .07), ("pores", .80, -.15 * s, 9, 1.0, .03)), **kw)
    low = k.blade(q((-11.2, 5.9, z * .5 - .25), (-6.6, 3.5, z - .28), (-3.0, .9, z - .28), (.4, -1.75, z - .28), (4.2, -4.0, z - .28), (8.8, -5.9, z * .7 - .3)), [(0, .016), (.3, .72), (.55, .58), (.75, .74), (1, .016)], [(0, .016), (.4, .24), (1, .016)], dark,
                  bow=.4, roll=-10 * s, skew=-.25 * s, size=(2.6, .44), ribs=7, name="Twin", density=.9, **kw)
    k.scale(main, .12, .40, -.34, .34, scale, lift=.045, h=.02, reach=.5, size=(2.0, .38), **kw)
    k.scale(main, .07, .25, -.30, .30, "hull_myrtle", lift=.085, h=.02, reach=.5, size=(1.8, .38), **kw)
    k.scale(main, .56, .84, -.34, .34, scale, lift=.045, h=.02, reach=.5, size=(2.0, .38), **kw)
    k.scale(main, .53, .70, -.26, .28, "hull_myrtle", lift=.085, h=.02, reach=.55, size=(1.8, .38), **kw)
    for pts, w, mat in ((((3.6, -2.3, z + .62), (6.4, -5.3, z + .72), (10.3, -6.85, z * .7 + .42)), .38, "hull_ivory"), (((-10.6, 7.5, z * .8 + .36), (-7.2, 5.9, z + .66), (-3.4, 3.5, z + .58)), .38, "hull_fern")):
        brow = k.blade(q(*pts), [(0, .016), (.38, w), (1, .014)], [(0, .014), (.4, .11), (1, .014)], mat, edges=(False, False), bow=.4, size=(2., .5), busy=.4, bend=9., name="Brow", **kw)
        for f in (.22, .48, .74):
            p = brow.at(brow.length * f, 1.)
            k.strut(p, p - vec(0, 0, .42), .05, **kw)
    for x in (-8.8, -6.2, -3.6):  # Strands stay tied from edge to edge, then lie on each other.
        k.strut(main.near(x, -.42 * s), low.near(x - .5, .42 * s), .085, (0, 0, -.10), **kw)
    for x in (4.6, 7.0):
        k.strut(main.near(x, 1.) + vec(0, 0, .08), low.near(x, 0.) - vec(0, 0, .10), .085, **kw)
    k.strut((-.3, .80 * s, .1), main.near(-.3, 1. if s < 0 else -.45), .09, (0, 0, .10 * s), **kw)  # Heart to strands.
    k.strut((-1.7, .55 * s, .1), low.near(-2.3, .38 * s), .08, (0, 0, .08 * s), **kw)
    k.strut((-3.3, .3 * s, .05), low.near(-4.1, -.40 * s), .09, **kw)
    k.seeds(main, .87, .895, 0, 2, .16, .05, **kw)
    # Prickles grow from the outer edges and bend aft.
    for x, y, dx, dy, ln, mat in ((-9.2, 7.35, -2., .9, 1., "hull_myrtle"), (-6.9, 6.2, -2., 1.3, 1.1, "hull_myrtle"), (-4.5, 4.75, -1.9, 1.5, 1., "hull_myrtle"), (4.7, -3.75, -2.1, -1.35, 1., "hull_ivory"), (6.8, -5.75, -2.1, -1.5, 1.1, "hull_ivory"), (8.9, -6.95, -1.9, -1.25, .9, "hull_ivory")):
        t, drop = -s if x > 0 else s, .72 if x > 8 else 1.
        k.blade(q((x + .6, y * .935, z * drop - .12), (x - .15, y + dy * .55 * ln, z * drop + .06), (x + dx * ln, y + dy * 1.15 * ln, z + .36)), [(0, .30), (.3, .25), (1, .014)], [(0, .12), (.3, .11), (1, .014)], mat, edges=(t > 0, t < 0), edge="hull_jade" if x > 0 else "hull_ivory", bow=.3, size=(1.2, .3), busy=.4,
                tip=None if x > 0 else (.66, "hull_ivory"), bend=10., name="Prickle", **kw)
    k.prefix = "Gun_"
    k.thorn(q((9.5, -6.55, -.06))[0], q((12.5, -6.75, -.04))[0], .27, solo=True)


def heart(k):
    k.prefix = "Heart_"
    k.heart((-2.5, 0, .12), (1.55, 0, .14), .92)
    beak = k.blade([(1.9, 0, .42), (3.3, 0, 1.05), (6.7, 0, .22)], [(0, .12), (.35, .62), (1, .016)], [(0, .06), (.35, .26), (1, .016)], "hull_ivory", edge="hull_jade", bow=.35, size=(1.4, .5), solo=True, ribs=4, name="Beak")
    k.eye(beak.f(.36, 0, .018), 1.25, .25, "hull_myrtle", solo=True)
    k.scale(beak, .0, .30, -.34, .34, "hull_emerald", lift=.03, h=.02, reach=.5, size=(9, 9), solo=True)
    k.strut((3.3, 0, .85), (3.3, 1.2, .1), .09, (0, 0, .12))
    k.strut((2.4, 0, .60), (1.8, 0, .2), .09)


def tail(k):
    k.prefix = "Drive_"
    k.slit((-5.35, 0, .05), 1.70, .27, 1.3, vanes=7, sheath="hull_emerald")
    k.stem([(-4.3, .30, .05), (-3.6, .5, .05), (-3.0, .1, .1)], [(0, .2), (1, .24)], "rib_dark", "Feed", flutes=4, flat=.8)
    k.stem([(-3.9, 0, .05), (-3.1, 0, .1), (-2.6, 0, .12)], [(0, .2), (.5, .42), (1, .1)], "rib_dark", "Calyx", flutes=8, depth=.25, twist=.2)
    for z, roll, mat in ((.34, 24, "hull_emerald"), (-.26, -24, "hull_myrtle")):
        k.blade([(-3.1, .55, z), (-4.3, 1.05, z * 1.25), (-6.3, 1.25, z * 1.5)], [(0, .08), (.4, .36), (1, .014)], [(0, .04), (.35, .10), (1, .014)], mat, bow=.35, roll=-roll, size=(1.4, .3), tip=(.76, "hull_ivory"), bend=9., name="Sheath")
    # Outer drives sit between the strands of each cane.
    k.slit((-11.35, 6.30, .0), 1.55, .27, 1.3, sheath="hull_jade")
    for y, x in ((5.95, -9.0), (6.75, -9.4)):
        k.stem([(-10.3, y + .1, 0), (x + .6, y - .1, .05), (x + 1.8, y - .9, .1)], [(0, .2), (1, .1)], "rib_dark", "Feed", flutes=4)


def build():
    k = SyrrithKit(seed=73, g=1.6)
    cane(k, 1, .52, "hull_emerald", "hull_jade", "hull_myrtle")
    cane(k, -1, -.42, "hull_jade", "hull_emerald", "hull_night")
    heart(k)
    tail(k)
    return k.finish()


LIVERY = {"spill": (((-.5, 0, .12), 3.6, .10), ((-5.5, 0, .05), 1.3, .08), ((-11.5, 6.3, 0), 1.3, .08))}
SOCKETS = (("Engine_Main", (-5.37, 0, .05), 180), ("Engine_Wing_L", (-11.37, 6.30, 0), 180), ("Engine_Wing_R", (-11.37, -6.30, 0), 180), ("Weapon_Arm_L", (12.52, 6.75, -.04), 0), ("Weapon_Arm_R", (12.52, -6.75, -.04), 0))
COLLISION = [((-3.2, -1.0, -.9), (1.8, 1.0, 1.1), .3), ((-6.2, -1.5, -.7), (-2.8, 1.5, .8), .3), ((1.8, -2.6, -1.), (4.4, 2.6, 1.4), .4), ((-4.2, .9, -1.0), (1.8, 3.4, 1.2), .4), ((-4.2, -3.4, -1.0), (1.8, -.9, 1.2), .4)] + [
    ((x0, min(a * s, b * s), -1.0), (x1, max(a * s, b * s), 1.3), .4) for s in (1, -1) for x0, x1, a, b in ((-8.2, -4.2, 2.4, 6.6), (-12.4, -8.2, 5.0, 8.3), (4.4, 7.4, 2.6, 6.8), (7.4, 12.4, 5.2, 8.))]
SHOTS = {"concept": ((7., -19., 25.), (.4, -1., -.2), 35), "bow": ((21., -9., 7.5), (2.2, -.4, 0), 42), "tail": ((-22., -11., 10.), (-3.6, -.4, 0), 42), "deck": ((6., -10., 10.5), (.4, -.8, 0), 42), "lance": ((15.5, -11., 3.8), (9.6, -6.4, 0), 50)}
