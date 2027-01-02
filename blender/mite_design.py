"""Katuri Mite: a stout scarlet scout with quarter-disc azure wings, after the concept sheet."""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit

HULL = Body({-3.75: (2.70, 1.35, -1.15, 0, 3., 3.), -3.0: (3.0, 1.62, -1.35, 0, 3., 3.), -1.5: (3.05, 1.72, -1.42, 0, 3., 3.), 1.0: (3.0, 1.74, -1.42, 0, 3., 3.), 2.6: (2.86, 1.62, -1.38, 0, 3., 3.),
             3.6: (2.62, 1.36, -1.28, 0, 3.1, 3.), 4.8: (2.34, .98, -1.12, 0, 3.3, 3.), 5.9: (2.12, .74, -.98, 0, 3.5, 3.2)})
DOME = (.75, 1.55)


def hull(k):
    k.prefix = "Hull_"
    k.core(HULL, -3.7, 5.55, .06)
    k.bulkhead(HULL, -3.72, count=20)
    # Heavy stern band, waist and bow are three overlapping shells.
    for a, b in ((0, .5), (.504, 1)):
        k.cover(HULL, -3.75, -2.45, a, b, "hull_scarlet", (1.0, .9), .11, .03, base=.05, rimline=.07, name="Stern", busy=.8, decals=(("facet", -3.1, .18, .7, .6, "coral"),) if a == 0 else ())
    k.cover(HULL, -2.46, 3.10, 0, .5, "hull_scarlet", (1.35, 1.0), .016, .006, busy=1.3, lines=layout, decals=(("facet", -1.45, .30, 1.3, .95, "coral"), ("facet", .9, .40, 1.0, .55, "ember"), ("slots", 2.2, .43, 4, .34, .18), ("hatch", -1.9, .44, .5, .3, .05)))
    k.cover(HULL, -2.46, 5.45, .504, 1, "hull_scarlet", (1.5, 1.1), .016, .006, name="Belly")
    k.cover(HULL, 3.10, 5.45, 0, .5, "hull_scarlet", (1.1, .8), .03, .01, name="Bow", lines=layout, busy=1., decals=(("facet", 4.9, .1, .5, 1.1, "coral"), ("hatch", 4.6, .44, .6, .24, .05), ("mark", 4.9, .36, .16, .05, "gold")))
    k.cover(HULL, 5.44, 5.90, 0, 1, "hull_coral", (1.2, 1.2), .055, .018, name="Lip", lines=layout, busy=0, rimline=.06)
    # Bow: dark well with round launch tubes.
    f = Frame((5.60, 0, -.12), (0, 1, 0), (1, 0, 0))
    k.plate(f, ccw([f.local(HULL.at(5.9, t, -.10)) for t in [i / 12 for i in range(13)]]), .02, .005, "gun", "BowWell", decals=())
    for y, r in ((.62, .34), (1.55, .30)):
        k.lathe((5.55, y, -.14), (1, 0, 0), [(0, r * .7), (0, r * 1.15), (.24, r * 1.15), (.34, r), (.34, r * .8), (.10, r * .72)], "steel", "Tube", 28, closed=True)
        k.lathe((5.58, y, -.14), (1, 0, 0), [(0, 0), (0, r * .72), (.05, r * .6), (.06, 0)], "glass", "Lens", 20)
    for i in range(4):
        k.pod(f.moved(1.08, -.30 + i * .2, .02), 0, 0, .16, .10, .05, .012, "frame", .02)
    at = lambda x, t, h=.016: HULL.frame(x, t, h)
    for x, y, h in ((-3.1, 2.15, .11), (5.05, 1.72, .03)):
        k.dome(at(x, HULL.t_of(x, y=y), h), 0, 0, .17)
    k.pill(at(-3.05, HULL.t_of(-3.05, y=1.10), .11), 0, 0, .12, .46)
    for x, t in ((-1.05, .135), (2.2, .29)):
        k.grille(at(x, t), 0, 0, .46, .20, 5, across=False)
    k.lamp(at(-3.2, .47, .11), 0, 0, .22, .07, .02, "lamp_green")
    # Shoulder nacelles, straps and cheeks.
    cheek = Body({-2.35: (.30, .46, -.40, 0, 2.6, 2.6), -2.0: (.42, .58, -.50, 0, 2.6, 2.6), -1.0: (.42, .58, -.50, 0, 2.6, 2.6), -.55: (.22, .34, -.30, 0, 2.6, 2.6)}, y=2.92)
    cheek.rows[:, 1:4] += .55
    k.hide(cheek, -2.35, -.55, "hull_scarlet", size=(.8, .7), lines=layout)
    bow = Body({2.9: (.34, .42, -.40, 0, 2.6, 2.6), 3.4: (.44, .52, -.50, 0, 2.6, 2.6), 4.4: (.38, .44, -.44, 0, 2.6, 2.6), 5.1: (.20, .24, -.24, 0, 2.6, 2.6)}, y=2.48)
    bow.rows[:, 1:4] -= .15
    k.hide(bow, 2.9, 5.1, "hull_scarlet", size=(.9, .7), lines=layout)
    k.cover(HULL, 1.85, 2.55, .20, .46, "hull_scarlet", (.9, .9), .12, .035, name="Strap", base=.05, rimline=.06, lines=layout, busy=.0, decals=(("slots", 2.2, .41, 4, .34, .2),))
    for x, t, r in ((1.6, .20, .08), (-.4, .42, .07), (3.6, .46, .07), (5.0, .22, .06)):
        k.stud(at(x, t), 0, 0, r, "hull_scarlet")


def dorsal(k):
    """Rotating sensor dish and the cowl behind it."""
    k.prefix = "Dish_"
    x, r = DOME
    o = vec(x, 0, 1.68)
    k.lathe(o, (0, 0, 1), [(0, 0), (0, r + .14), (.07, r + .14), (.11, r + .08), (.11, 0)], "hull_scarlet", "Base", 64)
    k.lathe(o + vec(0, 0, .10), (0, 0, 1), [(0, 0), (0, r), (.08, r), (.13, r - .06), (.16, r - .42), (.165, 0)], "hull_coral", "Dish", 64)
    k.lathe(o + vec(0, 0, .25), (0, 0, 1), [(0, r - .46), (.035, r - .46), (.035, r - .50), (0, r - .50)], "hull_coral", "Lip", 48, closed=True)
    for rr in (.20, .15):
        k.lathe(o + vec(0, 0, .25), (0, 0, 1), [(0, rr - .025), (.04, rr - .02), (.04, rr + .02), (0, rr + .025)], "hull_coral", "Hub", 28, closed=True)
    for i in range(10):
        a = (i + .5) * tau / 20
        d = vec(cos(a), sin(a), 0)
        if i % 2 == 0:
            f = Frame(o + d * (r - .20) + vec(0, 0, .235), d, (0, 0, 1))
            k.plate(f, rounded(0, 0, .30, .24, .05), .012, .004, "gun", "Pocket", base=.10, decals=())
            k.bolt(f, 0, 0, .075, .07, z=.01)
        else:
            k.plate(Frame(o + d * (r - .47) + vec(0, 0, .255), d, (0, 0, 1)), rect(0, 0, .14, .05), .02, .005, "hull_coral", "Tab", far=False, decals=())
    for a in (10, 90, 170):
        d = vec(cos(a * pi / 180), sin(a * pi / 180), 0)
        if d[1] > .1:
            f = Frame(o + d * (r + .17) + vec(0, 0, .02), (-d[1], d[0], 0), (0, 0, 1))
            k.plate(f, rounded(0, 0, .46, .22, .05), .11, .03, "hull_scarlet", "LampBase", base=.25, decals=())
            k.pill(f.moved(0, 0, .11), 0, 0, .24, .08)
    # Scoop: half cowl with louvres at the back and two forward horns.
    SC = Body({-2.75: (.52, 2.02, 1.3, 1.4, 3., 2.), -2.3: (.72, 2.26, 1.3, 1.4, 3., 2.), -1.3: (.72, 2.30, 1.3, 1.4, 3., 2.), -.95: (.62, 2.16, 1.3, 1.4, 3., 2.)})
    k.core(SC, -2.74, -.97, .04)
    k.cover(SC, -2.75, -.95, 0, .62, "hull_scarlet", (.9, .8), .02, .008, lines=layout, rimline=.05, name="Scoop", decals=(("slots", -2.35, .30, 6, .5, .28), ("slots", -2.2, .0, 5, .4, .4)))
    k.slab(ccw([(-1.1, .36), (-.72, .40), (-.50, .60), (-.62, .76), (-1.1, .76)]), 1.55, 2.02, .06, "hull_scarlet", size=(.6, .5), name="Horn", lines=layout, busy=0)


def canopy(k):
    """Cyan wraparound windscreen set into the bow shell."""
    k.prefix = "Canopy_"
    rear = [(0, 3.28), (.17, 3.28), (.21, 2.98), (.375, 2.98)]
    front = [(0, 4.62), (.22, 4.55), (.30, 4.10), (.375, 3.62)]
    k.sheet(HULL, rear, front, 0, .375, .045, .006, "glass", "Glass", bend=5., tint=(.04, .50, .68), decals=(("hud", 4.1, .05, .4, .3), ("hud", 3.9, .16, .3, .24), ("hud", 3.6, .30, .24, .2), ("ember", 4.3, .12, .5, .1), ("seat", 3.62, .0, .36, .36)))
    for path, w in (([(3.28, 0), (3.28, .17), (2.98, .21), (2.98, .375), (3.62, .375), (4.10, .30), (4.55, .22), (4.62, 0)], .12), ([(3.0, .215), (4.52, .215)], .09), ([(3.0, .30), (4.08, .30)], .07)):
        k.band(HULL, path, w, .085, .03, "hull_azure", "Frame")


def wings(k):
    k.prefix = "Wing_"
    arc = [(4.05, 2.55), (4.05, 3.10), (3.72, 3.85), (3.10, 4.65), (2.25, 5.35), (1.25, 5.85), (.30, 6.10), (.10, 6.35), (-1.05, 6.35), (-1.20, 5.72), (-1.62, 5.60), (-1.72, 4.45), (-2.05, 4.35), (-2.05, 2.55)]
    plan = ccw(arc)
    last = next(i for i in range(len(plan)) if abs(plan[i][1] - 2.55) < 1e-6 and abs(plan[(i + 1) % len(plan)][1] - 2.55) < 1e-6)
    line = lambda *p: tuple(p)
    k.slab(plan, -.20, .16, .07, "hull_teal", size=(1.3, 1.1), name="Disc", skip=(last,), lines=layout, rim="hull_azure", busy=.9, decals=(
        ("facet", -.5, 4.3, 1.3, 1.1, "azure"), ("facet", 1.3, 4.9, .8, .7, "azure"), ("hatch", .4, 3.5, .6, .5, .08), ("slots", -1.1, 5.9, 4, .4, .26)))
    f = Frame((0, 0, .172), (1, 0, 0), (0, 0, 1))
    # Azure leading-edge armour follows the disc.
    outer = arc[1:7]
    inner = [(3.55, 3.05), (3.28, 3.62), (2.74, 4.32), (1.98, 4.95), (1.10, 5.40), (.20, 5.62)]
    for a, b, c, d in zip(outer, outer[1:], inner, inner[1:]):
        k.panel(f, ccw([a, b, d, c]), "hull_azure", (2, 2), h=.045, c=.015, name="Edge", lines=layout, busy=.3)
    for rr, ww in ((2.45, .035),):
        k.strip(f, [(2.95, 2.95), (2.62, 3.55), (2.10, 4.15), (1.40, 4.65), (.60, 4.98), (-.4, 5.12), (-1.6, 5.1)], ww, .02, "gun", "Seam", c=.005)
    k.vent(f, 1.55, 3.75, .80, .46, 9, z=.04, mat="hull_azure")
    k.vent(f, 2.45, 4.02, .34, .42, 4, z=.04, mat="hull_azure", across=False)
    k.pod(f, -1.45, 3.75, 1.05, .26, .11, .03, "hull_azure", .05)
    k.pod(f, -.1, 5.75, .30, .30, .025, .008, "gun", .03)
    for x, y, c in ((.30, 6.30, "lamp_green"), (-1.0, 6.25, "lamp_red"), (2.55, 5.05, "lamp_blue")):
        k.dome(f.moved(x, y, .0), 0, 0, .05, c)
    k.box((-2.0, 2.3, -.55), (3.4, 2.95, .45), .06, "gun", "Root")


def engine(k):
    """Blue power block: one big nozzle, two small ones and exposed steel feeds."""
    k.prefix = "Engine_"
    ax = (1, 0, 0)
    k.jet((-6.0, 0, 0), .78, "barrel", .95, petals=12)
    k.jet((-5.75, 1.42, -.05), .46, "barrel", .7, petals=8)
    main = Body({-5.25: (.92, .98, -.92, 0, 3.4, 3.), -4.9: (1.02, 1.10, -1.0, 0, 3.4, 3.), -3.6: (.98, 1.06, -1.0, 0, 3.4, 3.)})
    k.core(main, -5.2, -3.6, .05)
    k.cover(main, -5.25, -3.62, 0, 1, "hull_azure", (.9, .7), .018, .007, lines=layout, busy=1.3, name="Block")
    side = Body({-5.25: (.50, .58, -.54, 0, 3., 3.), -4.9: (.58, .66, -.62, 0, 3., 3.), -3.9: (.54, .60, -.58, 0, 3., 3.)}, y=1.42)
    k.hide(side, -5.25, -3.9, "hull_azure", size=(.8, .6), lines=layout, busy=1.2)
    k.box((-4.6, .4, -.6), (-3.4, 1.9, .55), .05, "gun", "Mount")
    f = Frame((-4.35, .0, 1.09), ax, (0, 0, 1))
    k.pod(f, .36, .30, .5, .46, .07, .02, "hull_azure", .05)
    k.pod(f, -.45, .0, .56, .8, .03, .01, "hull_azure", .05, solo=True)
    for y, z in ((.98, .80), (1.14, .62)):
        k.tube([(-4.55, y, z), (-4.55, y + .02, z + .24), (-4.0, y + .02, z + .24), (-3.45, y + .02, z + .18)], .075, "frame", "Feed", 12, .14)
        k.lathe((-4.05, y + .02, z + .24), ax, [(0, 0), (0, .10), (.10, .10), (.10, 0)], "steel", "Union", 14, far=False)
    for z in (-.1, .12, .34):
        k.rod((-4.1, 1.85, z), (-3.4, 1.9, z), .09, "gun", "Ram", 14)


def build():
    k = KaturiKit(seed=11)
    for section in (hull, dorsal, canopy, wings, engine):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-5.2, -6., 0, .6, .15),), "rust": .25}
SOCKETS = (("Engine_Core", (-6.02, 0, 0), 180), ("Weapon_Spinal", (5.98, 0, -.14), 0))
COLLISION = [((-3.8, -2.9, -1.4), (3.2, 2.9, 1.9), .5), ((3.0, -2.5, -1.2), (5.95, 2.5, 1.0), .4), ((-6., -1.9, -.9), (-3.7, 1.9, 1.1), .3), ((-2.0, 2.8, -.25), (3.0, 6.2, .3), .1), ((-2.0, -6.2, -.25), (3.0, -2.8, .3), .1)]
SHOTS = {"concept": ((-1., -6.5, 17.5), (.0, -.1, 0), 44), "bow": ((10., -5.5, 5.), (1.5, -.2, .2), 42), "tail": ((-11.5, -5.5, 5.5), (-2.5, -.2, .3), 42), "deck": ((4.5, -5., 6.5), (1.2, .0, 1.), 42)}
