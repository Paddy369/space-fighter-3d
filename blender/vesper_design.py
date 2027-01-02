"""Katuri Vesper: a forked fighter around a teal cockpit pod, after the concept sheet.

Two ember lobes flank a glowing plasma spine and sweep forward into long magenta blades. Gun pods
hang inside the fork and a pair of fan nacelles ride on swept wings. Port half in metres, +X
forward, +Z up.
"""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, ccw, layout, rect, rounded, vec
from katuri_kit import KaturiKit, Limb, egg

LOBE = Body({-6.75: (.66, .60, -.58, 0, 2.5, 2.4, 1.02), -6.0: (.86, .82, -.76, 0, 2.5, 2.4, 1.20), -5.0: (1.06, .98, -.90, 0, 2.5, 2.4, 1.42), -4.0: (1.18, 1.02, -.94, 0, 2.5, 2.4, 1.56),
             -3.0: (1.12, .95, -.90, 0, 2.5, 2.4, 1.72), -2.0: (.92, .82, -.80, 0, 2.5, 2.4, 2.04), -1.0: (.76, .70, -.68, 0, 2.5, 2.4, 2.42), .3: (.66, .60, -.58, 0, 2.5, 2.4, 2.72)}, y=1e-6)
BLADE = Body({-1.0: (.62, .52, -.50, 0, 2.3, 2.2, 2.72), .3: (.80, .64, -.62, 0, 2.3, 2.2, 2.95), 1.5: (1.05, .74, -.72, -.02, 2.3, 2.2, 3.22), 3.0: (1.02, .70, -.68, -.04, 2.3, 2.2, 3.34), 4.6: (.78, .58, -.56, -.06, 2.25, 2.2, 3.34),
              6.2: (.50, .40, -.40, -.08, 2.2, 2.2, 3.20), 7.3: (.27, .22, -.26, -.10, 2.1, 2.1, 3.03), 8.0: (.05, -.05, -.14, -.10, 2., 2., 2.88)}, y=1e-6)
POD = Body({-2.75: (.50, .42, -.40, 0, 2.5, 2.5), -2.2: (.95, .72, -.62, 0, 2.5, 2.5), -1.2: (1.34, .96, -.84, 0, 2.5, 2.5), 0.: (1.40, 1.00, -.90, 0, 2.5, 2.5), 1.1: (1.24, .88, -.84, -.02, 2.4, 2.4),
            1.9: (.92, .62, -.68, -.04, 2.3, 2.3), 2.35: (.62, .40, -.48, -.05, 2.3, 2.3), 2.6: (.42, .24, -.32, -.05, 2.3, 2.3)})
GLASS = Body({-.10: (.10, .98, .70, .80, 2., 2.), .10: (.42, 1.16, .66, .78, 2., 2.), .5: (.66, 1.33, .60, .74, 2., 2.), .95: (.72, 1.33, .52, .68, 2., 2.), 1.4: (.62, 1.14, .44, .58, 2., 2.), 1.75: (.38, .86, .38, .48, 2., 2.), 1.92: (.10, .62, .36, .44, 2., 2.)})
WING = Limb({0.: (2.05, .50, -.48, 0, 2.3, 2.3), .35: (1.60, .40, -.39, 0, 2.3, 2.3), .7: (1.22, .31, -.31, 0, 2.3, 2.3), 1.: (1.16, .30, -.30, 0, 2.3, 2.3)},
            [(-2.75, 2.0, .02), (-3.55, 2.95, .03), (-4.95, 4.05, .02)], side=(1, 0, 0))
POD_Y, POD_X = 1.72, 3.95
GUNPOD = Limb(egg(.66, .58, .56, 2.3, blunt=(1., 1.3)), [(2.75, POD_Y, -.02), (4.85, POD_Y, -.02)])
FAN = (-7.35, -3.55, 4.94, .02, 1.02)


def spine(k):
    """Plasma conduit in a rose frame between the lobes."""
    k.prefix = "Spine_"
    k.box((-6.9, 0, -.45), (-2.2, .62, .34), .0, "under", "Trough")
    k.lathe((-6.6, 0, .44), (1, 0, 0), [(0, 0), (0, .15), (4.0, .15), (4.1, .20), (4.3, .20), (4.3, 0)], "rose_glow", "Plasma", 20)
    for x0, x1 in ((-6.85, -5.55), (-5.35, -4.25), (-4.05, -2.95)):
        f = Frame(((x0 + x1) / 2, .36, .50), (1, 0, 0), (0, -.35, 1))
        w = x1 - x0
        k.plate(f, rounded(0, 0, w, .24, .05), .05, .015, "hull_coral", "Rail", base=.3, seams=(((w * .1, -.2), (w * .1, .2)),), decals=(("slots", -w * .25, 0, 4, .22, .08), ("mark", w * .3, .02, .12, .03, "dark")))
    for x in (-6.9, -5.45, -4.15, -2.9):
        k.lathe((x, 0, .44), (1, 0, 0), [(0, .13), (0, .24), (.04, .28), (.15, .28), (.19, .24), (.19, .13)], "hull_coral", "Collar", 24, closed=True)
    for x in (-6.3, -4.9):
        k.box((x, 0, .58), (x + .42, .17, .70), .03, "steel", "Saddle")
    # Flare around the pod's tail, where the conduit feeds it.
    f = Frame((-2.62, .0, .0), (0, 1, 0), (-1, 0, 0))
    for a in (22, 52):
        r = a * pi / 180
        p = POD.frame(-2.42, a / 180, .0)
        k.plate(Frame(p.o, p.v, p.n), rounded(0, 0, .30, .13, .04), .05, .01, "rose_glow", "Flare", base=.1, decals=())


def lobes(k):
    k.prefix = "Lobe_"
    k.hide(LOBE, -6.75, .3, "hull_ember", size=(1.25, 1.0), busy=1.3, top=dict(decals=(("hatch", -3.9, .12, .9, .55, .10), ("facet", -5.1, .20, .75, .60, "scarlet"), ("slots", -4.55, .30, 6, .44, .15),
                                                                                                ("facet", -2.0, .02, .8, .42, "scarlet"), ("hatch", -5.5, -.05, .45, .3, .05))))
    at = lambda x, t, h=.014: LOBE.frame(x, t, h)
    # Coolant box: two braided pipes run from a stern fitting to a ribbed heat sink.
    f = at(-5.05, -.16)
    k.plate(f.moved(.28, 0), rounded(0, 0, .62, .40, .06), .12, .03, "hull_scarlet", "Sink", base=.10, rimline=.05, decals=())
    for i in range(6):
        k.plate(f.moved(.05 + i * .09, 0, .12), rounded(0, 0, .04, .28, .015), .025, .008, "hull_scarlet", "SinkRib", far=False, decals=())
    k.plate(f.moved(-1.22, 0), rounded(0, 0, .46, .44, .06), .10, .03, "hull_scarlet", "Fitting", base=.14, rimline=.05, decals=(("hatch", -.03, 0, .22, .24, .03),))
    for v in (-.09, .09):
        k.tube([f.at(-1.02, v, .07), f.at(-.80, v, .11), f.at(-.35, v, .12), f.at(.02, v, .08)], .050, "rubber", "Hose", 12, .12)
        for u in (-.84, -.62, -.40, -.18):
            k.lathe(f.at(u, v, .115), f.u, [(0, 0), (0, .062), (.05, .062), (.05, 0)], "gun", "Band", 14, far=False)
    for x, t, m, e in ((-1.55, .22, "hull_scarlet", None), (-.75, .30, "hull_scarlet", "lamp_red"), (-2.55, .28, "steel", None), (-.55, -.05, "hull_coral", None)):
        k.stud(at(x, t), 0, 0, .10, m, e)
    for x, t in ((-6.1, .34), (-5.9, .46)):
        k.lamp(at(x, t), 0, 0, .12, .05, .02, "lamp_amber")
    k.vent(at(-1.5, .02, -.01), 0, 0, .40, .26, 5, z=.04, mat="frame")
    k.pod(at(-3.25, -.22), 0, 0, .26, .20, .05, .015, "gun", .04)
    # Keel plant: a long ventral housing with grilles.
    k.hide(Limb({0.: (.25, .1, -.16, 0, 3., 3.), .12: (.50, .1, -.26, 0, 3., 3.), .8: (.44, .1, -.24, 0, 3., 3.), 1.: (.2, .1, -.12, 0, 3., 3.)}, [(-5.9, 1.35, -.80), (-2.6, 1.75, -.80)]), 0, 3.32, "hull_maroon", size=(.9, .6), top=dict(busy=.0))
    for x in (-5.0, -3.6):
        k.vent(Frame((x, 1.52, -1.045), (1, 0, 0), (0, 0, -1)), 0, 0, .7, .42, 7, z=.04, mat="frame")
    # Rear wall around the twin drives.
    k.lathe((-6.78, 1.02, 0), (1, 0, 0), [(0, 0), (0, .60), (.3, .62), (.3, 0)], "under", "Bulkhead", 28)
    k.jet((-8.0, 1.02, 0), .68, "hull_teal", 1.05)
    for i in range(14):
        a = i * tau / 14
        n = vec(0, cos(a), sin(a))
        k.plate(Frame(vec(-6.86, 1.02, 0) + n * .58, (1, 0, 0), n), rect(0, 0, .26, .10), .05, .01, "frame", "Neck", base=.03, decals=())


def wing(k):
    k.prefix = "Wing_"
    k.hide(WING, 0, WING.length, "hull_ember", split=.497, size=(1.05, .95), busy=1.2, inset_=.04, top=dict(decals=(("slots", 1.6, .30, 4, .34, .16), ("facet", 1.75, .05, .6, .7, "scarlet"))))
    at = lambda s, t, h=.014: WING.frame(s, t, h)
    k.clamp(Frame(WING.at(1.15, .13, .02), (-.35, 1, 0), (0, 0, 1)), 2, .22, .085, .60)
    # Armoured leading edge and two trailing serrations.
    k.sheet(WING, .55, WING.length - .05, .40, .60, .035, .012, "hull_ember", "Edge", base=.05, rimline=.05, seams=tuple((((s, .40), (s, .60))) for s in (1.05, 1.75, 2.3)), decals=())
    for y, s in ((2.95, 1.), (3.55, .8)):
        x = -5.02 - (y - 2.95) * .95
        plan = ccw([(x + .55, y - .32 * s), (x + .25, y + .42 * s), (x - .36, y + .36 * s), (x - .10, y - .02), (x + .05, y - .30 * s)])
        k.slab(plan, -.10, .14, .03, "hull_ember", size=(.9, .7), name="Serration", busy=.4)
    k.lamp(at(1.9, .5, .035), 0, 0, .05, .13, .02, "lamp_amber")


def nacelle(k):
    k.prefix = "Fan_"
    x0, x1, y, z, r = FAN
    shell = k.turbine(x0, x1, y, z, r, "hull_azure")
    at = lambda x, t, h=.018: shell.frame(x, t, h)
    # Dorsal gearbox, status window and ventral recuperator drum.
    f = at(-4.75, .02)
    k.plate(f, rounded(.05, 0, 1.15, .56, .12, 2), .15, .05, "hull_azure", "Gearbox", base=.18, rimline=.06, seams=(((-.15, -.3), (-.15, .3)),), decals=(("slots", .28, 0, 4, .3, .2),))
    k.clamp(Frame((-4.95, y - .93, .42), (0, -.8, -.55), (0, -.55, .8)), 3, .20, .075, .50)
    f = at(-4.72, .30)
    k.ring(f, rounded(0, 0, .66, .30, .05), rounded(0, 0, .54, .19, .03), .05, .012, "gun", "Window")
    for i in range(3):
        k.plate(f.moved(-.14 + .0 * i, -.055 + i * .055, .0), rect(0, 0, .22, .03), .02, .005, "blue_glow", "Bar", far=i == 1, decals=())
    k.dome(f, .15, 0, .05, "lamp_green")
    k.dome(at(-4.9, .47), 0, 0, .03, "lamp_green")
    k.lathe((-5.2, y + .42, z - 1.02), (1, 0, 0), [(0, 0), (0, .20), (.05, .24), (.35, .24), (.38, .21), (.46, .21), (.49, .24), (1.25, .24), (1.32, .18), (1.32, 0)], "hull_azure", "Drum", 24)
    k.box((-5.0, y + .25, z - 1.0), (-4.1, y + .55, z - .6), .02, "gun", "DrumMount")


def pod(k):
    """Teal cockpit egg with green bubble glazing and a violet sensor bow."""
    k.prefix = "Pod_"
    k.core(POD, -2.74, 2.58, .05)
    k.cover(POD, -2.75, 2.18, 0, .5, "hull_teal", (1.2, .9), .014, .005, lines=layout, busy=1.5, decals=(("slots", -2.0, .22, 3, .2, .24), ("hatch", -.75, .18, .7, .4, .08), ("slots", -1.1, .33, 5, .34, .13),
            ("mark", -.2, .36, .16, .03, "white"), ("hatch", 1.75, .32, .3, .2, .04), ("print", -1.3, .24, .3, .07)))
    k.cover(POD, -2.75, 2.18, .504, 1, "hull_teal", (1.3, 1.), .014, .005, name="Belly", lines=layout)
    k.cover(POD, 2.19, 2.60, 0, 1, "hull_grape", (.5, .5), .05, .015, name="Bow", lines=layout, busy=0, rimline=.05)
    f = Frame((2.61, 0, -.04), (0, 1, 0), (1, 0, 0))
    k.box((2.52, 0, -.20), (2.68, .34, .12), .03, "gun", "Visor", cut=.06)
    k.plate(f.moved(0, 0, .07), rounded(0, 0, .5, .12, .04), .02, .005, "blue_glow", "Slit", decals=())
    # Violet hinge blocks split the bow section from the body.
    for t, w in ((.5, .34), (.30, .16)):
        k.pod(POD.frame(1.12, t, .0), 0, 0, .20, w, .07, .02, "hull_grape", .03)
    k.band(POD, [(1.12, t) for t in (.33, .4, .5, .6, .8, 1.)], .10, .03, .04, "gun", "Gap")
    # Shoulder sensors look out sideways through green lenses.
    for x, t in ((-1.05, .42), (-1.05, .58)):
        f = POD.frame(x, t, .01)
        k.plate(f, rounded(0, 0, .46, .30, .11, 3), .06, .02, "gun", "EyeWell", decals=())
        k.dome(f.moved(0, 0, .06), 0, 0, .075, "lamp_green")
    k.stud(POD.frame(-1.85, .30, .012), 0, 0, .085, "hull_teal")
    k.stud(POD.frame(.05, .40, .012), 0, 0, .085, "steel")
    k.dome(POD.frame(1.55, .44, .012), 0, 0, .04, "lamp_green")
    k.dome(POD.frame(2.0, .2, .012), 0, 0, .03, "lamp_green")
    for t in (.16, .28):  # Louvred collar at the plasma end.
        k.pod(POD.frame(-2.30, t, .01), 0, 0, .34, .20, .05, .02, "hull_maroon", .04)
    # Glazing.
    k.core(GLASS, -.08, 1.90, .03, "black", "Tub")
    k.sheet(GLASS, -.09, 1.91, 0, .80, .004, .003, "glass", "Glass", bend=5., tint=(.02, .34, .06), decals=(("hud", 1.05, .12, .36, .30), ("hud", .45, .30, .26, .24), ("ember", 1.25, .40, .4, .12), ("hud", .55, .06, .18, .16), ("seat", .28, .0, .34, .34)))
    sill = [(-.04, 0), (-.02, .4), (.10, .72), (.45, .80), (.95, .80), (1.45, .80), (1.72, .74), (1.82, .4), (1.84, 0)]
    k.band(GLASS, sill, .15, .045, .06, "hull_teal", "Sill")
    for pts, w in (([(.34, 0), (.34, .4), (.34, .78)], .07), ([(1.16, 0), (1.16, .4), (1.16, .78)], .07), ([(-.05, .32), (.5, .36), (1.1, .36), (1.84, .32)], .065)):
        k.band(GLASS, pts, w, .026, .02, "hull_teal", "Hoop")


def blades(k):
    """Magenta fork: armoured outside, open machinery along the inner face."""
    k.prefix = "Blade_"
    k.core(BLADE, -.95, 7.96, .05)
    deco = (("text", 1.55, .08, .17, "KFS RS-2", "white"), ("facet", 3.5, .20, 1.35, .80, "ember"), ("facet", 5.15, .10, 1.1, .62, "scarlet"), ("slots", 1.25, .30, 5, .42, .20), ("slots", 6.2, .22, 5, .34, .14), ("hatch", 2.45, -.10, .5, .3, .05), ("print", 4.4, .30, .4, .08), ("mark", 5.9, .36, .10, .05, "red"))
    k.cover(BLADE, -.55, 2.6, -.36, .5, "hull_magenta", (1.5, 1.0), .016, .006, busy=1.2, unique=True, decals=deco, name="Skin", lines=layout)
    k.cover(BLADE, 2.604, 7.98, -.36, .5, "hull_magenta", (1.35, .9), .016, .006, busy=1.1, decals=deco, name="Skin", lines=layout)
    k.cover(BLADE, -.55, 7.98, .504, 1.36, "hull_magenta", (1.6, 1.1), .016, .006, name="Belly")
    # Recessed works between upper and lower skin on the inner face.
    for s0, s1 in ((.6, 2.55), (5.0, 7.2)):
        k.cover(BLADE, s0, s1, 1.38, 1.62, "gun", (.5, .2), .02, .006, name="Works", lines=layout, busy=2.)
    for i in range(10):
        x = .75 + i * .19
        k.pod(BLADE.frame(x, -.5 + .05 * (i % 3 - 1), .01), 0, 0, .13, .16 + .05 * (i % 2), .05 + .03 * (i % 3), .012, ("dark", "gun", "frame")[i % 3], .02)
    k.line(BLADE, [(.62, -.42), (1.5, -.42), (2.5, -.41)], .03, .05, "rubber", "Loom")
    k.cover(BLADE, 2.56, 5.0, 1.364, 1.636, "hull_maroon", (.8, .3), .016, .006, name="Inner", lines=layout)
    # Overlapping collar where the lobe grips the blade.
    k.cover(LOBE, [(-.5, -.35), (.0, -.75), (.5, -.35)], .34, -.5, .5, "hull_magenta", (.8, .6), .045, .014, name="Collar", base=.06, rimline=.07, lines=layout, busy=.5)
    k.cover(LOBE, -.35, .34, .504, 1.496, "hull_magenta", (.8, .6), .045, .014, name="Collar", base=.06, rimline=.07, lines=layout, busy=.5)
    k.hatch(LOBE.frame(.02, .10, .045), 0, 0, .46, .24, mat="hull_magenta", r=.04, handle=False)
    k.stud(BLADE.frame(1.9, .30, .014), 0, 0, .12, "hull_magenta")
    for x, t, c in ((1.0, .50, "lamp_green"), (4.6, .50, "lamp_amber"), (6.7, .47, "lamp_red")):
        k.dome(BLADE.frame(x, t, .014), 0, 0, .05, c)


def guns(k):
    """Crimson gun egg with a violet glow channel framing the breech and two teal barrels."""
    k.prefix = "Gun_"
    L = GUNPOD.length
    k.hide(GUNPOD, 0, L, "hull_ruby", size=(.9, .7), lines=layout, inset_=.045, busy=.7)
    f = Frame((POD_X + .15, POD_Y, .50), (1, 0, 0), (0, 0, 1))
    k.slab(ccw([(3.55, POD_Y - .24), (4.90, POD_Y - .24), (4.96, POD_Y - .16), (4.96, POD_Y + .16), (4.90, POD_Y + .24), (3.55, POD_Y + .24), (3.40, POD_Y + .10), (3.40, POD_Y - .10)]), .30, .70, .05, "hull_grape", size=(.6, .4), name="Breech", lines=layout, busy=.8, h=.012)
    path = [(4.72, -.37), (3.58, -.36), (3.24, -.15), (3.24, .15), (3.58, .36), (4.72, .37)]
    f = Frame((0, POD_Y, .50), (1, 0, 0), (0, 0, 1))
    k.strip(f, path, .13, .05, "gun", "Channel", base=.25)
    k.strip(f, path, .055, .075, "violet_glow", "Glow", base=.02)
    g = Frame((3.68, POD_Y, .71), (1, 0, 0), (0, 0, 1))
    k.stud(g, 0, 0, .13, "steel", "blue_glow")
    for v in (-.30, .30):
        k.cannon((4.55, POD_Y + v, .10), 1.55, .095)
    k.box((4.35, POD_Y - .48, -.12), (4.82, POD_Y + .48, .30), .04, "gun", "Mantlet", cut=.08)
    # Short pylon into the blade.
    k.slab(ccw([(3.1, 2.1), (4.6, 2.1), (4.4, 2.75), (3.2, 2.75)]), -.20, .18, .05, "hull_maroon", name="Pylon", lines=layout, busy=.3)
    k.dome(GUNPOD.frame(1.5, -.35, .014), 0, 0, .04, "lamp_green")


def build():
    k = KaturiKit(seed=53)
    for section in (spine, lobes, wing, nacelle, pod, blades, guns):
        section(k)
    return k.finish()


LIVERY = {"soot": ((-6.1, -7.9, 0, .5, .12),), "rust": .25}
SOCKETS = (("Engine_Main_L", (-8.02, 1.02, 0), 180), ("Engine_Main_R", (-8.02, -1.02, 0), 180), ("Engine_Wing_L", (-7.37, 4.94, .02), 180), ("Engine_Wing_R", (-7.37, -4.94, .02), 180),
           ("Weapon_Tusk_L", (6.15, POD_Y, .10), 0), ("Weapon_Tusk_R", (6.15, -POD_Y, .10), 0))
COLLISION = [((-7.4, .2, -.95), (-1.2, 2.7, 1.0), .35), ((-7.4, -2.7, -.95), (-1.2, -.2, 1.0), .35), ((-2.8, -1.4, -.9), (2.6, 1.4, 1.25), .4), ((-7.35, 3.9, -1.0), (-3.5, 6.0, 1.05), .4), ((-7.35, -6.0, -1.0), (-3.5, -3.9, 1.05), .4),
             ((-1.2, 1.9, -.7), (4.4, 4.3, .75), .3), ((-1.2, -4.3, -.7), (4.4, -1.9, .75), .3), ((4.4, 2.5, -.5), (8.0, 4.1, .5), .2), ((4.4, -4.1, -.5), (8.0, -2.5, .5), .2), ((2.8, 1.1, -.6), (6.1, 2.4, .7), .2), ((2.8, -2.4, -.6), (6.1, -1.1, .7), .2),
             ((-5.9, 2.4, -.4), (-2.0, 4.0, .4), .1), ((-5.9, -4.0, -.4), (-2.0, -2.4, .4), .1)]
SHOTS = {"concept": ((1.5, -9.5, 24.), (.3, -.1, 0), 46), "bow": ((10.5, -6.5, 5.), (2., -.6, 0), 42), "tail": ((-15, -7.5, 6.5), (-4.2, -.8, 0), 45), "cockpit": ((6.2, -4.8, 4.6), (.9, -.5, .4), 50), "fan": ((1.5, 11.5, 4.2), (-4.5, 4.4, 0), 50)}
