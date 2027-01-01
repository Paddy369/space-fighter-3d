"""Terran Dart: follows the concept sheet closely and sets the surface style for the fleet.

The hull is a handful of continuous skins. Panel lines are hairline seams engraved by the
painter, and only parts that overlap in the concept (hood, side rails, amber saddles, fins)
are separate geometry. Port half in metres, +X forward, +Z up.
"""

from math import cos, pi, sin, tau

from hardsurface import Body, Frame, Kit, ccw, facet, inset, ngon, rect, rounded, vec

FUS = Body({-1.6: (1.60, 1.02, -1.05, 0, 2.6, 2.6), .2: (1.72, 1.12, -1.14, 0, 2.5, 2.5), 2.: (1.70, 1.02, -1.10, -.03, 2.5, 2.5), 3.6: (1.52, .84, -.99, -.07, 2.5, 2.4),
            5.: (1.20, .56, -.83, -.13, 2.5, 2.4), 6.42: (.84, .25, -.63, -.19, 2.5, 2.5)})
CAN = Body({.3: (.98, 1.36, .70, .96, 2.6, 2.), 1.1: (1.03, 1.52, .68, .94, 2.6, 2.), 2.3: (.97, 1.47, .62, .88, 2.6, 2.), 3.5: (.74, 1.16, .48, .74, 2.5, 2.),
            4.3: (.52, .86, .34, .60, 2.4, 2.), 4.78: (.38, .665, .26, .50, 2.3, 2.)})
HOOD = Body({-2.3: (1.30, 1.30, -.5, .0, 2.5, 2.4), -1.4: (1.66, 1.52, -.6, .0, 2.4, 2.4), -.2: (1.88, 1.60, -.7, .0, 2.4, 2.4), .8: (1.88, 1.50, -.7, 0, 2.5, 2.5), 1.6: (1.84, 1.32, -.7, 0, 2.5, 2.5)})
BLOCK = Body({-3.75: (2.10, .98, -.98, 0, 7., 6.), -2.2: (2.18, 1.05, -1.04, 0, 7., 6.), -.5: (2.16, 1.05, -1.04, 0, 7., 6.)})
SPON = Body({-3.35: (.78, .60, -.66, -.02, 3.4, 3.2, 0.), -1.4: (.87, .69, -.75, -.02, 3.4, 3.2, .03), .8: (.86, .64, -.71, -.02, 3.3, 3.1, .01), 2.6: (.72, .48, -.60, -.05, 3.2, 3., -.12),
             4.05: (.46, .28, -.46, -.08, 3., 2.8, -.42)}, y=2.84)
AXIS, LEVEL = 2.0, .07
SADDLE = Body({-6.05: (.91, .93, -.91, 0, 2.15, 2.1), -5.2: (.97, 1.0, -.97, 0, 2.2, 2.1), -4.35: (.93, .96, -.93, 0, 2.2, 2.1)}, y=AXIS)
BARREL = Body({-6.72: (.74, .74, -.74, 0, 2., 2.), -6.4: (.80, .80, -.80, 0, 2., 2.), -5.9: (.82, .82, -.82, 0, 2., 2.)}, y=AXIS)
for _b in (SADDLE, BARREL):
    _b.rows[:, 1:4] += LEVEL

STEEL = "hull_skin"


def nose(k):
    k.prefix = "Nose_"
    k.core(FUS, -1.5, 6.40, .05)
    k.sheet(FUS, .9, 6.42, 0., 1., .012, .006, STEEL, "Skin", seams=(
        ((5.52, 0), (5.52, .385), (5.40, .42), (5.40, 1.)), ((3.05, .37), (3.05, .60), (3.15, .64), (3.15, 1.)), ((.9, .435), (3.05, .435), (3.35, .375), (5.52, .385)),
        ((5.40, .47), (6.42, .47)), ((3.15, .62), (5.40, .60), (6.42, .60)), ((.9, .86), (6.42, .84)),
        ((5.20, 0), (5.20, .13), (5.02, .17), (5.02, .245), (4.70, .29), (4.05, .30), (3.75, .375)), ((4.35, .375), (4.35, .30)),
        ((6.42, .15), (6.22, .15), (6.22, .22), (6.42, .22)), ((2.0, .435), (2.0, .62)), ((.9, .62), (3.1, .62)), ((3.35, .375), (3.35, .435), (3.6, .47), (5.40, .47)), ((1.0, .30), (2.1, .31), (2.25, .335)), ((3.0, .30), (3.0, .335))), decals=(
        ("slots", 5.06, .0, 7, .20, .36), ("print", 5.34, .09, .10, .30), ("print", 4.75, .42, .34, .05), ("mark", 5.9, .30, .05, .035, "dark"), ("mark", 5.98, .30, .05, .035, "dark"),
        ("field", 5.94, .30, .28, .12, "shade"), ("mark", 4.55, .335, .09, .03, "red"), ("mark", 3.3, .335, .06, .05, "red"), ("hatch", 4.35, .505, 1.5, .34, .05), ("hatch", 2.5, .525, .7, .34, .06),
        ("slots", 5.9, .535, 2, .62, .05), ("slots", 4.0, .505, 4, .24, .14), ("mark", 2.3, .48, .14, .025, "solar"), ("hatch", 2.2, .93, 1.5, .44, .08), ("hatch", 4.3, .93, 1.0, .36, .08), ("field", 1.6, .74, .8, .3, "shade"),
        ("slots", 5.0, .74, 6, .5, .16), ("mark", 5.65, .18, .03, .10, "red"), ("screw", 5.3, .31, .024), ("screw", 4.9, .33, .024)))
    k.sheet(FUS, -1.14, .89, .46, 1., .012, .006, STEEL, "Keel", seams=(((-.2, .46), (-.2, 1.)), ((-1.14, .70), (.89, .70)), ((-1.14, .86), (-.2, .86))), decals=(
        ("hatch", .35, .85, .7, .6, .08), ("slots", -.68, .93, 6, .5, .3), ("hatch", -.68, .78, .5, .3, .05), ("field", .35, .62, .5, .4, "shade"), ("mark", -.68, .66, .2, .03, "solar")))
    # Faceted bare-metal cone with a flat tip around the gun port.
    back = [(6.44, 0, .262), (6.44, .46, .262), (6.44, .855, -.02), (6.44, .855, -.37), (6.44, .48, -.64), (6.44, 0, -.64)]
    tip = [(7.44, 0, -.03), (7.44, .20, -.03), (7.44, .37, -.16), (7.44, .37, -.34), (7.44, .20, -.47), (7.44, 0, -.47)]
    k.loft([back, tip], "under", "ConeCore", closed=False)
    for i in range(5):
        f, poly = facet((back[i], tip[i], tip[i + 1], back[i + 1]), vec(6.8, 0, -.2))
        k.plate(f, poly, .014, .006, "hull_dark", "Cone", seams=(), decals=(("mark", -.2, .0, .10, .03, "dark"),) if i == 1 else ())
    f = Frame((7.44, 0, -.25), (0, 1, 0), (1, 0, 0))
    k.plate(f, ccw([f.local(p) for p in tip]), .03, .010, "hull_dark", "TipPlate", decals=())
    k.lathe((7.40, 0, -.25), (1, 0, 0), [(0, 0), (0, .15), (.08, .15), (.1, .135), (.1, .10), (.02, .09), (.02, 0)], "gun", "Muzzle", 28)
    k.lathe((7.42, 0, -.25), (1, 0, 0), [(0, 0), (0, .085), (.02, .06), (.03, 0)], "lamp_blue", "Emitter", 18)
    # Twin sensor eyes in teardrop recesses.
    f = FUS.frame(5.28, .235, .012)
    k.plate(f, [(-.24, -.05), (-.14, -.095), (.05, -.085), (.34, 0), (.05, .085), (-.14, .095), (-.24, .05)], .006, .002, "gun", "EyeWell", decals=())
    k.lathe(f.at(-.19, 0, .035), f.u, [(0, 0), (0, .045), (.03, .065), (.12, .068), (.13, .058), (.16, .058), (.17, .068), (.26, .066), (.28, .052), (.25, .04), (.25, 0)], "steel", "Eye", 20)
    k.lathe(f.at(.05, 0, .035), f.u, [(0, 0), (0, .042), (.015, .03), (.02, 0)], "glass", "EyeLens", 14, far=False)
    k.lathe(FUS.at(1.6, 1., -.02), (0, 0, -1), [(0, 0), (0, .26), (.05, .27), (.08, .2), (.16, .16), (.2, .08), (.21, 0)], "gun", "Ventral", 24)


def canopy(k):
    k.prefix = "Canopy_"
    k.core(CAN, .35, 4.74, .03, "black", "Tub")
    k.sheet(CAN, .5, 4.72, 0., .80, .004, .003, "glass", "Glass", bend=5., decals=(("ember", 2.1, .24, 1.1, .12), ("ember", 3.25, .20, .5, .09), ("ember", 2.1, .50, 1.1, .16), ("ember", 3.5, .52, .5, .12),
            ("seat", 2.0, .0, .50, .42), ("seat", 3.38, .0, .40, .34), ("hud", 3.72, .08, .15, .15), ("hud", 2.72, .10, .13, .15), ("hud", 2.75, .46, .18, .10))) 
    rail = [(.45, .32), (1.1, .33), (2.7, .33), (3.9, .36), (4.66, .44)]
    k.band(CAN, rail, .105, .030, .02, "frame", "Rail")
    k.band(CAN, [(.5, .78), (1.2, .78), (3.6, .80), (4.5, .80), (4.68, .62), (4.72, .34), (4.72, 0)], .19, .036, .05, "frame", "Sill")
    for pts, w in ((((1.16, 0), (1.16, .17), (1.06, .25), (1.06, .33), (1.22, .55), (1.30, .78)), .13), (((2.86, 0), (2.90, .33), (3.02, .55), (3.16, .78)), .135)):
        k.band(CAN, pts, w, .033, .02, "frame", "Hoop")
    k.band(CAN, [(.5, .0), (.5, .4), (.5, .78)], .22, .034, .05, "frame", "Arch")
    # Access block between canopy and hood.
    f = CAN.frame(.62, .0, .02)
    k.plate(f.moved(0, .0), rounded(0, .155, .30, .28, .03), .035, .008, "frame", "Latch", decals=(("hatch", 0, .155, .18, .17, .02),))
    # Dark sill where the canopy meets the fuselage skin.
    sill = lambda x: FUS.t_of(x, y=CAN.keys(x)[0] + .07)
    k.band(FUS, [(x, sill(x)) for x in (1.0, 1.6, 2.3, 3.0, 3.6, 4.2, 4.6)] + [(4.86, .13), (4.90, .0)], .16, .020, .03, "frame", "Apron")
    f = FUS.frame(4.93, .0, .012)
    k.plate(f, rounded(.02, .11, .12, .20, .02), .03, .006, "frame", "Hook", decals=())


def hood(k):
    """Blue-grey dorsal shell with swallow-tail points and a stepped cut-out around the canopy."""
    k.prefix = "Hood_"
    k.core(HOOD, -1.1, .5, .14)
    k.sheet(HOOD, [(0, -1.22), (.075, -1.22), (.095, -1.40), (.125, -2.12), (.155, -2.02), (.30, -1.25), (.42, -.72), (.50, -.62)],
            [(0, .46), (.215, .46), (.24, .62), (.275, 1.10), (.30, 1.34), (.50, 1.40)], 0., .50, .035, .012, "hull_slate", "Shell", base=.11, rimline=.085, seams=(
        ((-1.22, .07), (-.92, .125), (-.05, .125), (.14, .09), (.46, .09)), ((-.92, .125), (-1.05, .20), (-1.5, .215)), ((-.05, .125), (.10, .20), (.10, .50)),
        ((-1.02, .285), (.10, .285)), ((-.45, .285), (-.45, .50)), ((.10, .36), (1.34, .36)), ((.72, .24), (.72, .36))), decals=(
        ("field", -.45, .40, 1.05, 1.1, "navy"), ("field", .75, .44, .9, .6, "navy"), ("mark", -.55, .055, .035, .14, "red"), ("mark", -.40, .075, .05, .03, "red"), ("slots", .28, .02, 2, .16, .05), ("mark", .9, .315, .07, .05, "red"),
        ("hatch", .24, .045, .15, .24, .03), ("print", -.9, .25, .3, .05), ("mark", -1.6, .165, .05, .03, "red"), ("hatch", .42, .32, .34, .26, .04), ("slots", -.15, .245, 3, .14, .05), ("screw", 1.15, .31, .028), ("screw", .9, .27, .028)))
    # Green side rails run forward along the cockpit, tipped in blue with a marker light.
    for a, b, mat, seams in ((1.34, 2.72, "hull_green", (((1.80, .335), (1.80, .485)), ((2.26, .335), (2.26, .485)))), (2.73, [(.335, 3.18), (.485, 3.50)], "hull_slate", ())):
        k.sheet(FUS, a, b, .335, .485, .145, .012, mat, "Rail", base=.0, seams=seams, decals=(("hatch", 2.5, .435, .10, .15, .02), ("mark", 1.6, .375, .34, .018, "solar"), ("screw", 1.5, .45, .02))
                if mat == "hull_green" else (("screw", 2.82, .45, .02),))
    k.lamp(FUS.frame(3.02, .415, .13), 0, 0, .17, .05, .02, "lamp_red")
    f = FUS.frame(1.62, .318, .05)
    k.lathe(f.at(-.16, 0, .04), f.u, [(0, 0), (0, .08), (.03, .095), (.12, .095), (.14, .08), (.20, .08), (.22, .1), (.30, .1), (.33, .07), (.28, .055), (.28, 0)], "steel", "Camera", 20)
    # Spine exhaust between the swallow tails.
    k.box((-1.98, 0, .98), (-1.20, .36, 1.47), .03, "gun", "Exhaust", cut=.08, bottom=True)
    f = Frame((-1.60, .18, 1.47), (1, 0, 0), (0, 0, 1))
    k.vent(f, -.12, .0, .34, .26, 5, z=.02, mat="frame")
    k.plate(f.moved(.24, 0), rounded(0, 0, .22, .27, .02), .03, .006, "frame", "Panel", decals=(("hatch", 0, 0, .13, .18, .02),))


def block(k):
    """Broad reactor housing with grilles half hidden by the hood."""
    k.prefix = "Block_"
    k.core(BLOCK, -3.72, -.9, .05)
    corner = BLOCK.t_of(-2., y=1.82)
    k.sheet(BLOCK, -3.75, [(0, -.72), (corner * .84, -.72), (corner, -.78), (.36, -1.12), (.5, -1.16)], 0., .5, .012, .006, STEEL, "Skin", seams=(
        ((-2.72, 0), (-2.72, .10), (-2.86, .135), (-3.75, .135)), ((-2.72, .10), (-2.45, .135), (-1.9, .135)), ((-2.5, .135), (-2.5, .30), (-2.40, .33), (-2.40, .5)),
        ((-3.75, .285), (-2.5, .285)), ((-2.5, .30), (-1.0, .30)), ((-3.75, .40), (-1.1, .40))), decals=(
        ("hatch", -3.16, .045, .66, .76, .07), ("slots", -2.86, .045, 1, .05, .26), ("field", -3.48, .245, .17, .15, "amber"), ("hatch", -3.48, .245, .2, .18, .01), ("slots", -2.02, .272, 7, .36, .13),
        ("field", -3.3, .035, .28, .16, "amber"), ("mark", -3.05, .225, .03, .14, "red"), ("hatch", -2.55, .255, .24, .13, .03), ("mark", -3.55, .17, .14, .025, "navy"), ("mark", -3.55, .18, .10, .025, "navy"),
        ("hatch", -3.1, .345, .62, .20, .04), ("print", -3.3, .12, .12, .10), ("slots", -2.1, .12, 2, .2, .04)))
    k.sheet(BLOCK, -3.75, -1.16, .5, 1., .012, .006, STEEL, "Belly", seams=(((-2.5, .5), (-2.5, 1.)), ((-3.75, .69), (-1.16, .69)), ((-1.7, .69), (-1.7, 1.))), decals=(
        ("hatch", -3.1, .86, .9, .7, .08), ("slots", -2.1, .86, 8, .6, .4), ("field", -2.0, .60, .9, .3, "shade")))
    at = lambda x, y, h=.012: BLOCK.frame(x, BLOCK.t_of(x, y=y), h)
    k.vent(at(-1.52, 1.30, -.02), 0, 0, .96, .44, 13, z=.05, mat="frame")
    # Blue service switch and red beacon on each side.
    f = at(-3.05, 1.08)
    k.plate(f, rounded(0, 0, .74, .27, .10, 3), .05, .016, "hull_slate", "Switch", rimline=.03, decals=(("field", 0, 0, .7, .24, "navy"),))
    k.plate(f.moved(-.12, 0, .05), rounded(0, 0, .30, .13, .02), .012, .004, "black", "Slot", far=False)
    for i in range(4):
        k.plate(f.moved(-.21 + i * .06, 0, .05), rect(0, 0, .03, .11), .03, .006, "steel", "Key", far=False)
    k.lamp(f.moved(.24), 0, 0, .065, .11, .04, "lamp_blue")
    k.lamp(at(-2.92, 1.50), 0, 0, .15, .15, .05, "lamp_red")
    k.pod(at(-2.62, 1.50), 0, 0, .2, .12, .022, .006, "hull_skin", .03)
    # Chamfered corner intake.
    f = Frame((-.98, 1.90, .66), (.6, -.68, 0), (.66, .58, .46))
    k.plate(f, rounded(0, 0, .60, .44, .07), .05, .012, STEEL, "IntakeFrame", base=.40, rimline=.05, decals=())
    k.vent(f.moved(0, 0, .05), 0, 0, .44, .28, 6, z=.03, mat="frame")
    # Tie-down rack on the shoulder.
    f = BLOCK.frame(-2.0, .355, .012)
    k.plate(f, rounded(0, 0, .56, .26, .04), .03, .008, "frame", "Rack", decals=())
    for u in (-.16, 0, .16):
        k.plate(f.moved(u, 0, .03), rounded(0, 0, .055, .22, .015), .07, .012, "gun", "Hook", far=False)
    f = Frame((-3.75, 0, 0), (0, 1, 0), (-1, 0, 0))
    rim = [BLOCK.at(-3.75, t) for t in [i / 16 for i in range(17)]]
    k.plate(f, ccw([f.local(p) for p in rim]), .02, .008, "gun", "Rear", seams=())
    k.clutter(f.moved(0, 0, .02), rect(f.local((0, 1.1, 0))[0], 0, 1.7, 1.5), 16, z=(.04, .18), size=(.08, .34))


def sponsons(k):
    k.prefix = "Pod_"
    k.core(SPON, -3.3, 3.98, .05)
    seams = (
        ((-1.42, -.42), (-1.42, .30), (-1.30, .345), (-1.30, .98)), ((.10, -.42), (.10, .98)), ((1.52, -.05), (1.52, .98)), ((3.02, -.42), (3.02, .30), (3.12, .34), (3.12, .98)), ((3.72, -.42), (3.72, .98)),
        ((-3.35, .345), (-1.30, .345), (.10, .33), (1.52, .325), (3.02, .32)), ((.10, -.06), (1.10, -.06), (1.35, -.20), (2.1, -.20), (2.3, -.06), (3.02, -.06)), ((-3.35, .60), (3.12, .58)),
        ((-2.4, .02), (-2.4, .345)), ((-2.4, .02), (-1.42, .02)), ((-.6, .345), (-.6, .60)))
    decals = (
        ("field", .60, -.155, .92, .36, "navy", 1., 1., .42), ("field", -.34, -.15, .44, .26, "amber"), ("slots", -.28, -.15, 6, .22, .22), ("field", -.02, -.15, .10, .26, "amber"), 
        ("hatch", 2.5, .10, .30, .14, .04), ("slots", 2.5, .16, 2, .11, .24), ("slots", 3.38, -.14, 1, .44, .05), ("mark", 3.3, .12, .10, .10, "amber"), ("hatch", 3.3, .12, .14, .14, .01),
        ("field", -1.9, .18, .05, .34, "red"), ("field", -2.05, .24, .25, .03, "red"), ("hatch", -1.95, .19, .48, .44, .05), ("hatch", .95, .455, 1.05, .22, .05), ("hatch", 2.35, .455, 1.2, .18, .05),
        ("hatch", -.28, .47, .5, .30, .05), ("print", -2.0, .47, .4, .06), ("field", 3.42, .15, .58, 1.0, "shade"), ("field", -.9, .12, .6, .44, "light"), ("mark", 1.9, .22, .16, .03, "solar"), ("mark", -3.1, .10, .05, .09, "red"))
    # Split along two real panel lines so that the lettered bay gets its own texture on each side.
    for x0, x1, bay in ((-3.35, .10, False), (.10, 1.52, True), (1.52, 4.05, False)):
        k.sheet(SPON, x0, x1, -.42, .98, .012, .004, STEEL, "Skin", unique=bay, seams=seams, decals=decals + (("text", .81, .085, .078, "TERRAN NAVY / T-01"),) * bay)
    k.sheet(SPON, -3.35, 4.05, .99, 1.57, .010, .005, "hull_dark", "Under", seams=(((-1.3, .99), (-1.3, 1.57)), ((1.2, .99), (1.2, 1.57)), ((-3.35, 1.22), (4.05, 1.22))), decals=(("hatch", 0., 1.1, 1.2, .3, .06),))
    # Open square intake at the bow.
    k.loft([[SPON.at(x, i / 12, g) for i in range(24)] for x, g in ((3.96, .016), (4.10, .012))], "frame", "Lip", smooth=True, density=.8)
    f = Frame((4.10, 2.42, -.085), (0, 1, 0), (1, 0, 0))
    k.plate(f, rounded(0, 0, .76, .56, .12, 2), .004, .001, "black", "Throat", density=.5)
    for v in (-.15, 0, .15):
        k.plate(f.moved(0, v), rect(0, 0, .70, .03), .03, .006, "steel", "Grille", far=False)
    for u in (-.2, .22):
        k.lathe(f.at(u, .07, 0), (1, 0, 0), [(0, 0), (0, .075), (.05, .075), (.06, .055), (.12, .05), (.12, .03), (.05, 0)], "gun", "Probe", 16)
    k.lamp(f.moved(.25, -.15), 0, 0, .07, .05, .02, "lamp_amber")
    # Green collar and ribbed thruster at the stern.
    o = vec(-3.3, 2.84, -.03)
    k.lathe(o, (-1, 0, 0), [(0, 0), (0, .56), (.30, .55), (.33, .53), (.33, 0)], "hull_green", "Collar", 32)
    k.lathe(o + vec(-.3, 0, 0), (-1, 0, 0), [(0, 0), (0, .49), (.08, .49), (.1, .45), (.16, .45), (.18, .48), (.56, .44), (.58, .41), (.58, .33), (.3, .29), (.3, 0)], "barrel", "Thruster", 32)
    for i in range(14):
        a = i * tau / 14
        r = vec(0, cos(a), sin(a))
        k.plate(Frame(o + vec(-.69, 0, 0) + r * .445, (1, .0, .0), r), rect(0, 0, .30, .10), .035, .008, "dark", "Rib", base=.03)
    k.pod(Frame(o + vec(-.16, .0, .55), (1, 0, 0), (0, 0, 1)), 0, 0, .18, .2, .02, .005, "hull_green", .02)
    k.lamp(SPON.frame(-3.12, .02, .012), 0, 0, .16, .05, .03, "lamp_red")
    k.lamp(SPON.frame(-2.85, .12, .012), 0, 0, .09, .15, .035, "lamp_amber")
    k.lamp(SPON.frame(1.80, -.03, .012), 0, 0, .12, .08, .03, "lamp_amber")
    k.lamp(SPON.frame(1.55, .55, .012), 0, 0, .22, .045, .025, "lamp_red")
    k.pod(SPON.frame(.90, .36, .008), 0, 0, .14, .30, .02, .006, "gun", .02)
    # Pale blue hinge cover and roller over the fin root.
    k.sheet(SPON, -2.32, -1.44, .03, .31, .045, .012, "hull_slate", "Cover", rimline=.06, decals=(("slots", -2.1, .28, 1, .05, .12), ("slots", -1.66, .28, 1, .05, .12)))
    for x in (-2.36, -1.62):
        k.lathe((x, 3.76, .18), (1, 0, 0), [(0, 0), (0, .17), (.03, .20), (.10, .20), (.12, .175), (.16, .175), (.18, .20), (.24, .20), (.26, .17), (.26, 0)], "barrel", "Roller", 24)
    k.rod((-2.2, 3.76, .18), (-1.5, 3.76, .18), .12, "dark", "Axle", 18)
    for i in range(7):
        a = i * tau / 14 - .5
        r = vec(0, cos(a), sin(a))
        k.plate(Frame(vec(-1.86, 3.76, .18) + r * .12, (1, 0, 0), r), rect(0, 0, .46, .025), .03, .006, "steel", "Fluting", far=False)
    # Shadowed root between sponson and fuselage.
    k.box((-3.0, 1.4, -.6), (2.7, 2.25, .22), .0, "under", "Saddle")


def fins(k):
    """Blade fins with a blue leading edge, an actuator rod and an underslung gun."""
    k.prefix = "Fin_"
    lead = ((.52, 3.42), (-1.38, 5.74))
    plan = [(-2.52, 3.42), (-2.72, 5.74), lead[1], lead[0]]
    half, level = .062, .0
    k.loft([[(-1.6 + (x + 1.6) * .99, 4.5 + (y - 4.5) * .995, level + z) for x, y in plan] for z in (-half, half)], "under", "Core")
    mix = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    inner = ((-.20, 3.42), (-1.66, 5.36))
    blade = [(-2.52, 3.42), (-2.69, 5.36), inner[1], inner[0]]
    edge = [inner[0], mix(*inner, 1.), lead[1], lead[0]]
    edge = [inner[0], inner[1], mix(lead[0], lead[1], .84), lead[0]]
    cap = [(-2.69, 5.37), (-2.72, 5.74), lead[1], mix(lead[0], lead[1], .845), (-1.66, 5.37)]
    for up in (1, -1):
        f = Frame((-1.6, 4.5, level + up * half), (1, 0, 0), (0, 0, up))
        L = lambda x, y: f.local((x, y, 0))
        P = lambda *pts: tuple(L(*p) for p in pts)
        d = lambda kind, x, y, *rest: (kind, *L(x, y), *rest)
        k.plate(f, ccw([L(*p) for p in blade]), .016, .006, STEEL, "Blade", seams=(P((-1.95, 3.42), (-2.02, 5.36)), P((-1.98, 4.45), (-.97, 4.45)), P((-2.52, 3.75), (-2.25, 3.95), (-2.28, 5.05), (-2.69, 5.15))),
                decals=(d("print", -1.45, 4.95, .16, .10), d("field", -1.35, 3.95, .42, .5, "light"), d("mark", -2.35, 4.9, .03, .14, "red"), d("mark", -2.45, 3.62, .12, .025, "red"), d("hatch", -1.2, 3.75, .3, .2, .03),
                        d("field", -1.45, 4.98, .20, .14, "amber"), d("mark", -2.5, 4.2, .05, .05, "dark"), d("screw", -1.75, 4.7, .026), d("screw", -1.62, 4.22, .026), d("screw", -1.0, 3.66, .026)))
        k.plate(f, ccw([L(*p) for p in edge]), .020, .008, "hull_slate", "Edge", seams=(P(mix(*inner, .30), mix(*lead, .25)), P(mix(*inner, .72), mix(*lead, .62))), decals=(("field", 0, 0, 6, 6, "navy"),))
        k.plate(f, ccw([L(*p) for p in cap]), .020, .008, "hull_slate", "Cap", seams=(P((-2.2, 5.2), (-2.2, 5.9)),), decals=(("field", 0, 0, 6, 6, "navy"),))
        if up > 0:
            g = f.moved(*L(-2.14, 4.42), .016)
            k.rod(g.at(-.02, -.62, .03), g.at(-.02, .62, .03), .012, "steel", "Actuator", 8, far=False)
            for v in (-.62, .62):
                k.pod(g, -.03, v, .13, .085, .05, .01, "frame", .02)
    # Closed blade edges.
    for a, b, mat in ((plan[0], plan[1], "hull_dark"), (plan[1], plan[2], "hull_slate"), (plan[2], plan[3], "hull_slate")):
        f, poly = facet(((*a, level - half), (*b, level - half), (*b, level + half), (*a, level + half)), vec(-1.6, 4.4, level), along=(-.4, 1, 0))
        k.plate(f, poly, .012, .005, mat, "Rim", decals=())
    k.lathe((-2.68, 5.66, level), (-1, 0, 0), [(0, 0), (0, .05), (.16, .045), (.17, .03), (.5, .022), (.52, .012), (.85, .006), (.85, 0)], "steel", "Probe", 12)
    for x, c in ((-1.52, "lamp_red"), (-2.3, "lamp_green")):
        k.lamp(Frame((x, 5.755, level), (1, 0, 0), (0, 1, 0)), 0, 0, .16, .045, .005, c)
    # Green-jacketed cannon beneath the leading edge.
    o = vec(-1.02, 4.50, -.17)
    k.lathe(o, (1, 0, 0), [(0, 0), (0, .09), (.05, .12), (.62, .12), (.65, .10), (.65, 0)], "hull_green", "Jacket", 20)
    k.lathe(o + vec(.62, 0, 0), (1, 0, 0), [(0, 0), (0, .105), (.07, .105), (.09, .085), (.16, .085), (.18, .10), (.30, .10), (.33, .062), (.72, .055), (.74, .072), (.92, .072), (.93, .04), (.8, .035), (.8, 0)], "barrel", "Cannon", 20)
    k.box((-1.0, 4.43, -.16), (-.75, 4.57, -.04), .01, "gun", "Mount")


def main_drive(k):
    """Exposed centre engine: heavy banded barrel, pipes and a smooth ribbed exhaust."""
    k.prefix = "Main_"
    ax = (1, 0, 0)
    k.drive((-7.5, 0, 0), .62, 1.0, 0, ribs=0, n=48)
    for i in range(18):
        a = (i + .5) * tau / 36 - tau / 4 + tau / 36
        r = vec(0, cos(a), sin(a))
        k.plate(Frame(vec(-7.0, 0, 0) + r * .59, (1, 0, 0), r), [(-.44, -.047), (.36, -.054), (.36, .054), (-.44, .047)], .042, .008, "barrel", "Petal", base=.03)
    k.lathe((-6.62, 0, 0), ax, [(0, 0), (0, .60), (.03, .66), (.16, .66), (.18, .60), (.32, .60), (.34, .68), (.46, .68), (.48, .655), (1.42, .655), (1.44, .70), (1.56, .70), (1.58, .64), (1.84, .64), (1.86, .69), (1.98, .69), (2.0, .66),
                                (2.30, .66), (2.32, .76), (2.46, .78), (2.52, .74), (2.54, .62), (2.94, .62), (2.94, 0)], "barrel", "Barrel", 48)
    for i in range(10):
        a = (i + .5) * tau / 20 - tau / 4
        r = vec(0, cos(a), sin(a))
        k.pod(Frame(vec(-6.37, 0, 0) + r * .60, ax, r), 0, 0, .10, .12, .05, .01, "gun", .01, far=False)
        k.pod(Frame(vec(-3.93, 0, 0) + r * .62, ax, r), 0, 0, .28, .12, .08, .015, "gun", .02)
    for a, x, w, h in ((.62, -5.75, .50, .30), (1.05, -5.3, .36, .22), (.2, -5.2, .5, .26)):
        r = vec(0, cos(a), sin(a))
        k.pod(Frame(vec(x, 0, 0) + r * .65, ax, r), 0, 0, w, h, .028, .008, "gun", .03)
    # Junction box and two feed pipes on top.
    k.box((-4.95, 0, .56), (-4.42, .33, .82), .02, "frame", "Junction", bottom=True)
    f = Frame((-4.68, .165, .82), ax, (0, 0, 1))
    k.bolts(f, rect(0, 0, .5, .31), .05, r=.018)
    for u in (-.05, .07):
        k.plate(f.moved(.16, u), ngon(0, 0, .022, 8), .008, .002, "black", "Hole", far=False)
    k.tube(((-4.93, .17, .74), (-5.25, .17, .76), (-5.75, .17, .74), (-5.83, .17, .58)), .042, "gun", "Pipe", 12, .12)
    for x in (-5.12, -5.55):
        k.lathe((x, .17, .75), ax, [(0, 0), (0, .055), (.05, .055), (.05, 0)], "steel", "Union", 12, far=False)
    k.lathe((-5.83, .17, .62), (0, 0, 1), [(0, 0), (0, .075), (.03, .075), (.05, .05), (.05, 0)], "gun", "Flange", 14, far=False)
    # Blue-lit coupler between drive and cowl.
    o = vec(-6.02, .58, .68)
    k.lathe(o, ax, [(0, 0), (0, .13), (.03, .16), (.10, .16), (.12, .145), (.17, .145), (.19, .165), (.25, .165), (.26, .13), (.58, .13), (.59, .165), (.65, .165), (.67, .145), (.72, .145), (.74, .16), (.81, .16), (.84, .13), (.84, 0)], "barrel", "Coupler", 24)
    for i in range(5):
        a = i * tau / 10 - .1
        r = vec(0, cos(a + .5), sin(a + .5))
        k.plate(Frame(o + vec(.42, 0, 0) + r * .128, ax, r), rect(0, 0, .28, .030), .012, .003, "blue_glow" if i % 2 == 0 else "gun", "Tube", far=i % 2 == 0)


def cowls(k):
    """Amber outboard engines: slab deck, arched saddle and a glowing caged intake."""
    k.prefix = "Cowl_"
    ax = (1, 0, 0)
    centre = vec(0, AXIS, LEVEL)
    # Saddle arches over the outer side, ahead of a recessed rear drum.
    k.core(SADDLE, -6.0, -4.72, .07)
    k.sheet(SADDLE, [(-.20, -6.05), (1.12, -5.95)], [(-.20, -4.36), (.10, -4.36), (.24, -4.60), (.90, -4.62), (1.12, -4.36)], -.20, 1.12, .05, .014, "hull_amber", "Saddle", base=.08, rimline=.07, seams=(
        ((-5.02, -.2), (-5.02, 1.12)), ((-6.05, .22), (-5.02, .22)), ((-5.02, .44), (-4.6, .44)), ((-6.05, .60), (-5.02, .60)), ((-5.02, .78), (-4.6, .78))), decals=(
        ("field", -5.62, .46, .20, 9., "red"), ("mark", -5.62, .30, .10, .04, "dark"), ("screw", -5.3, .3, .024), ("screw", -5.3, .52, .024), ("print", -4.82, .6, .12, .12), ("hatch", -5.3, .70, .34, .3, .04)))
    k.sheet(SADDLE, -5.9, -4.5, 1.14, 1.78, .02, .008, "gun", "Inboard", seams=(((-5.2, 1.14), (-5.2, 1.78)),))
    k.core(BARREL, -6.7, -5.95, .05)
    k.sheet(BARREL, -6.72, -6.02, -.25, 1.25, .012, .006, "hull_amber", "Drum", seams=(((-6.52, -.25), (-6.52, 1.25)),), decals=(("hatch", -6.28, .18, .34, .34, .03), ("hatch", -6.28, .44, .34, .42, .03), ("hatch", -6.28, .74, .34, .42, .03)))
    for t in (.18, .44, .74):
        f = BARREL.frame(-6.28, t, .008)
        k.plate(f, rounded(0, 0, .32, .36, .03), .01, .003, "black", "Recess", density=.5)
        for v in (-.09, .09):
            k.plate(f.moved(0, v, .01), rounded(0, 0, .28, .12, .02), .035, .008, "hull_amber", "Rib", far=False, decals=())
    # Caged intake: glowing core behind tapered vanes.
    k.lathe((-4.66, AXIS, LEVEL), ax, [(0, 0), (0, .74), (.34, .60), (.66, .50), (.66, 0)], "laser", "Ember", 36)
    for i in range(30):
        a = i * tau / 30
        r = vec(0, cos(a), sin(a))
        p, q = centre + vec(-4.64, 0, 0) + r * .86, centre + vec(-3.98, 0, 0) + r * .63
        d = q - p
        n = vec(0.23, 0, 0) + r * .66
        f = Frame((p + q) / 2, d, n)
        size = float((d @ d) ** .5) / 2
        k.plate(f, [(-size, -.032), (size, -.020), (size, .020), (-size, .032)], .030, .008, "frame", "Vane", base=.035, decals=())
    k.lathe((-4.74, AXIS, LEVEL), ax, [(0, .70), (0, .885), (.10, .885), (.12, .86), (.12, .70)], "gun", "Hoop", 40, closed=True)
    k.lathe((-4.02, AXIS, LEVEL), ax, [(0, 0), (0, .655), (.05, .68), (.34, .66), (.40, .60), (.40, .46), (.36, .42), (.36, 0)], "hull_amber", "Mouth", 40)
    k.lathe((-3.68, AXIS, LEVEL), ax, [(0, 0), (0, .36), (.04, .40), (.10, .40), (.12, .32), (.18, .32), (.2, .37), (.27, .37), (.29, .27), (.45, .27), (.45, 0)], "barrel", "Joint", 32)
    # Slab deck over the inboard shoulder, tipped in scarlet.
    f = Frame((-5.35, 1.34, .93), (1, 0, .0), (0, -.13, 1.))
    deck = [(-1.72, -.56), (1.52, -.66), (1.60, -.58), (1.42, .02), (.86, .06), (.50, .30), (-.10, .36), (-.72, .36), (-1.00, .14), (-1.78, .06)]
    sign = 1 if f.v[1] > 0 else -1
    deck = [(u, v * sign) for u, v in deck]
    S = lambda *pts: tuple((u, v * sign) for u, v in pts)
    main = [p for p in S((-1.72, -.56), (1.14, -.648), (1.02, .05), (.86, .06), (-1.00, .14), (-1.78, .06))]
    k.plate(f, ccw(main), .085, .016, "hull_amber", "Deck", base=.13, seams=(S((-.95, -.58), (-.95, .2)), S((-.95, -.25), (-.25, -.25), (.0, -.05), (.0, .2)), S((.35, -.64), (.35, -.28), (.55, -.10), (1.05, -.10)), S((-.25, -.25), (.35, -.28)), S((-1.75, -.42), (1.14, -.52))),
            decals=(("hatch", -1.42, -.20 * sign, .28, .24, .03), ("hatch", -1.42, -.20 * sign, .19, .15, .02), ("slots", .80, -.26 * sign, 2, .14, .20), ("field", -.42, .1 * sign, .18, .5, "red"), ("mark", -.9, -.36 * sign, .2, .03, "dark"), ("screw", -.1, -.42 * sign, .024), ("screw", .6, -.42 * sign, .024)))
    k.plate(f, ccw(S((1.15, -.648), (1.52, -.66), (1.60, -.58), (1.42, .02), (1.03, .05))), .085, .016, "hull_amber", "Tip", base=.13, decals=(("field", 1.3, 0, 2., 3., "red"),))
    k.ring(f.moved(-1.42, -.20 * sign, .085), rounded(0, 0, .26, .22, .02), rounded(0, 0, .17, .13, .015), .025, .006, "hull_amber", "Frame")
    for v in (-.31, -.21):
        k.plate(f.moved(.80, v * sign, .085), rounded(0, 0, .17, .045, .02, 2), .022, .008, "hull_amber", "Rung", far=False, decals=())
    # Inboard skirt below the slab.
    k.box((-6.95, .92, .28), (-4.3, 1.06, .86), .02, "gun", "Skirt", cut=.05)
    for i in range(6):
        k.box((-6.7 + i * .42, .86, .34), (-6.5 + i * .42, .94, .70), .015, "dark", "SkirtRib")
    k.tube(((-4.62, AXIS + .86, LEVEL - .30), (-4.2, AXIS + .84, LEVEL - .32), (-3.86, AXIS + .84, LEVEL - .32)), .065, "hull_amber", "Spout", 14, .1)
    k.lathe((-3.90, AXIS + .84, LEVEL - .32), ax, [(0, 0), (0, .078), (.10, .078), (.11, .05), (.03, .045), (.03, 0)], "barrel", "SpoutLip", 16)
    # Rear exhaust.
    k.drive((-7.25, AXIS, LEVEL), .55, .70, 0, ribs=0, n=40)
    for i in range(26):
        a = i * tau / 26
        r = vec(0, cos(a), sin(a))
        k.plate(Frame(vec(-6.93, AXIS, LEVEL) + r * .525, ax, r), [(-.27, -.052), (.24, -.058), (.24, .058), (-.27, .052)], .04, .008, "barrel", "Petal", base=.03)


def build():
    k = Kit(seed=1508)
    for section in (nose, canopy, hood, block, sponsons, fins, main_drive, cowls):
        section(k)
    return k.finish()


SOCKETS = (("Weapon_Spinal", (7.6, 0, -.25), 0.), ("Engine_Main", (-7.58, 0, 0), 180.), ("Engine_Wing_L", (-7.32, 2.0, .07), 180.), ("Engine_Wing_R", (-7.32, -2.0, .07), 180.))
COLLISION = (((-7.3, -3.6, -1.1), (4.0, 3.6, 1.3), .5), ((1., -1.7, -1.1), (7.4, 1.7, 1.4), .5),
             ((-2.7, 3.4, -.25), (.4, 5.7, .2), .1), ((-2.7, -5.7, -.25), (.4, -3.4, .2), .1))
LIVERY = {"soot": ((-6.2, -7.4, -1, .6, .25),), "rust": .12}
SHOTS = {"concept": ((1.6, -7.2, 18.2), (-.1, -.15, 0), 40), "nose": ((9.4, -5.2, 5.4), (3.3, -.1, .3), 42), "deck": ((-1.0, -5.0, 7.4), (-1.1, .2, .6), 38),
         "tail": ((-10.6, 6.2, 5.2), (-5.0, 1.0, .1), 42), "fin": ((1.6, 9.0, 5.6), (-1.3, 3.3, .0), 38), "intake": ((-.6, 6.6, 3.0), (-4.8, 1.9, .1), 42)}
