"""Katuri Scarab: two gun-tipped scarlet mandibles joined behind a coral cockpit, after the concept sheet."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit, Limb, egg

ARM = Body({-5.1: (1.95, 1.50, -1.35, 0, 3., 3., 3.35), -4.3: (2.25, 1.80, -1.55, 0, 3., 3., 3.80), -2.6: (2.45, 1.95, -1.70, 0, 2.9, 2.9, 4.45), -.5: (2.45, 2.02, -1.75, 0, 2.8, 2.8, 4.95), 1.8: (2.30, 1.95, -1.70, 0, 2.8, 2.8, 4.95),
            3.8: (2.10, 1.78, -1.58, 0, 2.8, 2.8, 4.55), 5.4: (1.88, 1.60, -1.45, 0, 2.8, 2.8, 4.15), 6.35: (1.74, 1.48, -1.36, 0, 2.8, 2.8, 4.01)}, y=1e-6)
PILOT = Body({-5.0: (1.05, 1.60, -.6, .55, 2.6, 2.6), -4.3: (1.50, 2.10, -.8, .55, 2.5, 2.5), -3.0: (1.72, 2.36, -.9, .55, 2.5, 2.5), -1.4: (1.72, 2.36, -.9, .55, 2.5, 2.5), -.45: (1.62, 2.20, -.8, .52, 2.5, 2.5)})
NODES = {"a0": (-.50, 0, 2.16), "a1": (-.50, .78, 2.02), "a2": (-.50, 1.44, 1.38), "a3": (-.50, 1.58, .60), "b0": (.62, 0, 2.20), "b1": (.62, .70, 2.02), "b2": (.70, 1.42, 1.16), "c0": (1.52, 0, 1.62), "c1": (1.50, .62, 1.48), "d0": (2.10, 0, .74), "d1": (1.98, .80, .72), "b3": (.80, 1.50, .58), "c3": (1.55, 1.22, .64)}


def arms(k):
    k.prefix = "Arm_"
    k.core(ARM, -5.05, 6.30, .06)
    k.bulkhead(ARM, -5.07, count=22)
    lamps = ((3.4, 5.55), (4.35, 5.05), (5.05, 4.35))
    k.cover(ARM, -2.35, 5.35, -.5, .5, "hull_scarlet", (1.5, 1.2), .016, .006, busy=1.3, decals=(("facet", -1.3, .18, .8, .6, "gold"), ("facet", .2, .28, 1.5, .9, "coral"), ("facet", 3.0, -.12, 1.0, .7, "ember"), ("facet", 1.5, .05, 1.1, .8, "ember"), ("hatch", -.6, .05, .6, .5, .07), ("slots", 4.4, .36, 5, .4, .2), ("slots", -2.0, -.15, 5, .4, .2)))
    k.cover(ARM, -2.35, 5.35, .504, 1.496, "hull_scarlet", (1.7, 1.3), .016, .006, name="Belly")
    for a, b in ((-.5, .5), (.504, 1.496)):  # Stern collar, neck ring and gun ring stand proud.
        k.cover(ARM, -5.1, -3.05, a, b, "hull_scarlet", (1.3, 1.1), .10, .03, base=.05, rimline=.07, name="Collar", busy=1., decals=(("facet", -4.0, .2, .8, .8, "ember"),) if a < 0 else ())
        k.cover(ARM, -3.0, -2.40, a, b, "hull_coral", (1.2, 1.0), .05, .016, base=.05, name="Neck", lines=layout, busy=.7)
        k.cover(ARM, 5.36, 6.36, a, b, "hull_scarlet", (1.1, .9), .13, .035, base=.06, rimline=.07, lines=layout, name="Ring", busy=1.)
    at = lambda x, t, h=.016: ARM.frame(x, t, h)
    for x, y in lamps:
        k.dome(at(x, ARM.t_of(x, y=y)), 0, 0, .20, mat="hull_gold")
    k.dome(at(-4.55, ARM.t_of(-4.55, y=3.0), .10), 0, 0, .20, mat="hull_gold")
    # Gunport scoop and lit grilles along the inner shoulder.
    k.vent(at(.55, .06, -.01), 0, 0, .75, .48, 3, z=.03, mat="hull_scarlet")
    for x in (1.35, 2.25):
        k.grille(at(x, -.24, .03), 0, 0, .42, 1.0, 3, across=False)
    k.slab(ccw([(.6, 6.9), (3.3, 6.55), (3.5, 6.75), (3.2, 7.05), (.9, 7.45), (.55, 7.25)]), -.45, .35, .12, "hull_scarlet", size=(1., .7), name="Blister", lines=layout, busy=.8)
    for x, t, r in ((-.9, .34, .11), (2.7, .15, .09), (4.9, -.05, .09), (-3.9, .42, .10)):
        k.stud(at(x, t, .10 if x < -3 else .016), 0, 0, r, "steel" if r > .1 else "hull_scarlet")
    k.lamp(at(-4.2, .47, .10), 0, 0, .30, .09, .02, "lamp_green")
    k.lamp(at(4.6, .50), 0, 0, .18, .07, .02, "lamp_red")
    # Gun: dark breech cluster and a maroon barrel sleeve.
    o, ax = vec(5.84, 4.01, 0), (1, 0, 0)
    f = Frame((6.30, 4.01, 0), (0, 1, 0), ax)
    k.lathe(o, ax, [(0, 0), (0, 1.25), (.3, 1.25), (.3, 0)], "under", "Breech", 32)
    for i in range(7):
        a = i * tau / 7 + .3
        k.lathe(o + vec(.1, cos(a) * 1.12, sin(a) * .98), ax, [(0, 0), (0, .24), (.45, .24), (.5, .18), (.62, .18), (.66, .1), (.66, 0)], ("gun", "frame")[i % 2], "Ram", 18)
    k.lathe(o + vec(.2, 0, 0), ax, [(0, .58), (0, .74), (.5, .74), (.55, .66), (.8, .66), (.85, .80), (2.25, .80), (2.36, .76), (2.5, .76), (2.5, .60), (1.2, .54)], "hull_maroon", "Barrel", 40, closed=True)
    k.lathe(o + vec(.9, 0, 0), ax, [(0, 0), (0, .56), (.1, .5), (.12, 0)], "under", "Bore", 28)
    k.lathe(o + vec(1.0, 0, 0), ax, [(0, 0), (0, .24), (.5, .20), (.9, .16), (.92, 0)], "steel", "Core", 20)
    for a in (pi / 2, pi / 2 + tau / 3, pi / 2 - tau / 3):
        n = vec(0, cos(a), sin(a))
        b = Frame(o + vec(1.55, 0, 0) + n * .80, ax, n)
        k.plate(b, rounded(0, 0, .8, .36, .06), .01, .003, "black", "Slot", decals=())
        for i in range(5):
            k.plate(b.moved(-.28 + i * .14, 0, .008), rect(0, 0, .08, .30), .03, .008, "frame", "Coil", far=i % 2 == 0, decals=())


def centre(k):
    """Coral crew capsule between ribbed reactors, on a deck that ends in a notched bow."""
    k.prefix = "Pilot_"
    deck = ccw([(-5.0, 0), (2.55, 0), (3.0, 1.0), (4.2, 1.75), (4.2, 2.7), (-3.2, 2.7), (-4.6, 1.9), (-5.0, 1.4)])
    k.slab(deck, -.95, .62, .12, "hull_scarlet", size=(1.2, .9), name="Deck", skip=(0,), lines=layout, rim="gun", busy=1.)
    f = Frame((0, 0, .634), (1, 0, 0), (0, 0, 1))
    k.stud(f, 2.25, 1.35, .14, "hull_coral")
    k.stud(f, 3.2, 1.75, .10, "hull_scarlet")
    k.core(PILOT, -4.95, -.5, .05)
    k.bulkhead(PILOT, -4.97, count=10)
    k.cover(PILOT, -4.98, -.48, 0, .62, "hull_coral", (1.2, .95), .016, .006, lines=layout, busy=1.5, decals=(("slots", -3.6, .2, 5, .45, .3), ("slots", -3.5, .40, 5, .4, .3), ("hatch", -1.8, .10, .8, .5, .08)))
    k.cover(PILOT, [(.14, -4.6), (.26, -4.6), (.30, -4.2)], [(.14, -2.6), (.20, -2.3), (.30, -2.3)], .14, .30, "hull_scarlet", (.9, .8), .10, .03, base=.05, rimline=.06, name="Rail", lines=layout, busy=.8, decals=(("slots", -3.6, .22, 6, .5, .26),))
    k.band(PILOT, [(-.62, t / 20) for t in range(13)], .30, .07, .05, "hull_coral", "Hoop")
    # Reactors.
    ball = Limb(egg(.92, .92, .92, 2.2), [(-4.6, 2.05, .62), (-2.5, 2.05, .62)])
    k.hide(ball, .05, ball.length - .05, "hull_scarlet", size=(.9, .8), lines=layout, busy=0, belly=False)
    for s in (.45, .75, 1.05, 1.35, 1.65):
        k.band(ball, [(s, t / 10 - .5) for t in range(11)], .10, .05, .03, "hull_coral", "Rib")
    # Cross braces grip the capsule.
    k.slab(ccw([(-1.95, 1.45), (-1.50, 1.45), (-1.42, 3.3), (-1.62, 4.3), (-1.92, 4.3), (-2.05, 3.3)]), 1.55, 2.16, .07, "hull_coral", size=(.8, .5), name="Brace", lines=layout, busy=.3)
    # Faceted cyan canopy.
    inside = (.3, 0, .3)
    k.box((-.45, 0, .5), (1.15, 1.2, 1.35), .1, "black", "Tub")
    k.canopy(NODES, [("a0", "a1", "b1", "b0"), ("a1", "a2", "b2", "b1"), ("b0", "b1", "c1", "c0"), ("b1", "b2", "c3", "c1"), ("c0", "c1", "d1", "d0"), ("c1", "c3", "d1"), ("a2", "a3", "b3", "b2"), ("b2", "b3", "c3")], inside, .075, "hull_azure", .05, tint=(.04, .50, .68))
    k.slab(ccw([(-.55, 0), (2.25, 0), (2.12, .9), (1.62, 1.36), (.8, 1.66), (-.55, 1.74)]), .40, .76, .08, "hull_scarlet", size=(1., .8), name="Coaming", skip=(0,), lines=layout, busy=.4)


def engines(k):
    """Three-drum azure packs around each drive, with steel coolant lines."""
    k.prefix = "Engine_"
    y, ax = 2.30, (1, 0, 0)
    k.jet((-8.5, y, 0), .86, "barrel", 1.15, petals=12)
    pack = Body({-7.5: (.98, .96, -.96, 0, 2.3, 2.3), -7.2: (1.08, 1.06, -1.06, 0, 2.3, 2.3), -6.3: (1.06, 1.04, -1.04, 0, 2.3, 2.3)}, y=y)
    k.hide(pack, -7.5, -6.3, "hull_azure", size=(.9, .8), lines=layout, busy=1.3, inset_=.07, h=.03)
    for dy, dz, x1 in ((-.95, .30, -5.2), (.98, .25, -4.9), (.0, -.95, -5.4)):
        d = Body({-7.35: (.42, .44, -.44, 0, 2.2, 2.2), -7.0: (.52, .54, -.54, 0, 2.2, 2.2), -5.9: (.52, .54, -.54, 0, 2.2, 2.2), x1: (.44, .46, -.46, 0, 2.2, 2.2)}, y=y + dy)
        d.rows[:, 1:4] += dz
        k.hide(d, -7.35, x1, "hull_azure", size=(.9, .8), lines=layout, busy=1., split=.5)
        k.band(d, [(-6.75, t / 10 - .5) for t in range(11)], .09, .04, .03, "gun", "Strap")
    k.lathe((-6.35, y, 0), ax, [(0, 0), (0, .62), (1.6, .62), (1.6, 0)], "under", "Shaft", 24)
    for i in range(6):
        a = .25 + i * .5
        n = vec(0, cos(a), sin(a))
        p = vec(-6.35, y, 0) + n * .78
        k.tube([p, p + vec(.5, 0, 0) + n * .05, p + vec(1.0, 0, 0), p + vec(1.6, 0, 0)], .11, "frame", "Line", 12, .2)
        for u in (.25, .75, 1.15):
            k.lathe(p + vec(u, 0, 0) + n * .02, ax, [(0, 0), (0, .145), (.09, .145), (.09, 0)], "steel", "Union", 14, far=False)
    k.stud(Frame((-5.6, y + .98, .80), ax, (0, 0, 1)), 0, 0, .16, "gun")


def build():
    k = KaturiKit(seed=61)
    for section in (arms, centre, engines):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-7.0, -8.5, 0, .6, .12),), "rust": .3}
SOCKETS = (("Engine_Main_L", (-8.52, 2.30, 0), 180), ("Engine_Main_R", (-8.52, -2.30, 0), 180), ("Weapon_Claw_L", (8.54, 4.01, 0), 0), ("Weapon_Claw_R", (8.54, -4.01, 0), 0))
COLLISION = [((-5.1, 1.5, -1.65), (1.5, 7.3, 2.0), .6), ((-5.1, -7.3, -1.65), (1.5, -1.5, 2.0), .6), ((1.5, 2.3, -1.5), (6.4, 6.9, 1.85), .6), ((1.5, -6.9, -1.5), (6.4, -2.3, 1.85), .6), ((6.3, 3.1, -.9), (8.5, 4.9, .9), .2), ((6.3, -4.9, -.9), (8.5, -3.1, .9), .2),
             ((-5., -1.9, -1.), (2.2, 1.9, 2.3), .4), ((-8.5, .9, -1.4), (-5., 3.8, 1.2), .3), ((-8.5, -3.8, -1.4), (-5., -.9, 1.2), .3)]
SHOTS = {"concept": ((-1.5, -9.5, 25.), (.0, -.15, 0), 45), "bow": ((15., -7., 6.5), (2., -.3, 0), 43), "tail": ((-16, -7.5, 7.5), (-3., -.3, 0), 43), "deck": ((6.5, -6., 7.), (-.3, -.3, 1.), 42)}
