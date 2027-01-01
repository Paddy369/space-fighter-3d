"""Terran Twinboom: an armoured bridge slung between two laser booms.

Port half in metres, +X forward, +Z up. Proportions follow the concept in
images/terrans_renders/manifest.json. Muzzles sit at Y 6.57 and drives at
Y 5.47 and 7.67, which the game sockets depend on.
"""

from math import cos, sin, tau

from hardsurface import Frame, Kit, clip, facet, inset, ngon, rect, rounded, vec

ARM = 6.57
MUZZLE_Z = -.43
DRIVES = (5.47, 7.67)
DRIVE_Z = -.27

CALM = {"hull": 9, "hull_light": 4, "hull_dark": 2}
BLUED = {"hull": 7, "hull_light": 3, "hull_dark": 2, "hull_blue": 2}
DARK = {"gun": 5, "dark": 3}


def bevelled(x, yc, top_w, top, shoulder_w, shoulder, low_w, low, belly_w, belly):
    """Eight-sided box section centred on yc, listed from the outer top edge round the outside."""
    return [(x, yc + top_w, top), (x, yc + shoulder_w, shoulder), (x, yc + low_w, low), (x, yc + belly_w, belly),
            (x, yc - belly_w, belly), (x, yc - low_w, low), (x, yc - shoulder_w, shoulder), (x, yc - top_w, top)]


def skin(kit, rows, edges, toward, **kw):
    """Armour the named facets between consecutive sections."""
    for a, b in zip(rows, rows[1:]):
        for k in edges:
            j = (k + 1) % len(a)
            frame, outline = facet((a[k], b[k], b[j], a[j]), toward)
            kit.armour(frame, outline, **kw)


def flat(x0, x1, y0, y1, z, up=1):
    """Horizontal work surface. Returns a frame at its centre and its outline."""
    f = Frame(((x0 + x1) / 2, (y0 + y1) / 2, z), (1, 0, 0), (0, 0, up))
    return f, rect(0, 0, x1 - x0, y1 - y0)


def wall(x0, x1, z0, z1, y, out=1):
    f = Frame(((x0 + x1) / 2, y, (z0 + z1) / 2), (1, 0, 0), (0, out, 0))
    return f, rect(0, 0, x1 - x0, z1 - z0)


def forward_boom(k):
    k.prefix = "BoomFore_"
    x0, x1 = 1.35, 11.5
    top, hw = .66, 1.9
    row = lambda x: bevelled(x, ARM, 1.42, top, hw, .24, hw, -.18, 1.5, -.24)
    upper = [row(x0), row(x1)]
    k.loft(upper, "under", "UpperCore")
    lower = [bevelled(x, ARM, 1.44, -.2, 1.44, -.3, 1.44, -1.12, 1.16, -1.38) for x in (x0 + .05, x1)]
    k.loft(lower, "under", "LowerCore")
    mid = vec((x0 + x1) / 2, ARM, -.4)

    # Deck: three broad armour fields separated by expansion joints.
    fields = ((x0, 4.62), (4.68, 8.28), (8.34, x1))
    holes = {0: [(2.95, .55, .95, .74), (2.15, -.8, .5, .36)], 1: [(5.35, -.5, .7, .56), (7.15, .62, .5, .6)],
             2: [(10.55, -.55, .62, .6), (9.45, .5, 1.5, .5)]}
    for i, (a, b) in enumerate(fields):
        f, poly = flat(a, b, ARM - 1.42, ARM + 1.42, top)
        cut = [rect(x - f.o[0], y, w + (.16 if w < 1.5 else .02), h + (.16 if w < 1.5 else .02)) for x, y, w, h in holes[i]]
        k.armour(f, poly, (1.75, 1.05), gap=.024, h=.065, mats=BLUED if i == 0 else CALM, holes=cut)
        # Slim bright joint cover between fields.
        if i:
            k.box((a - .05, ARM - 1.4, top - .02), (a - .01, ARM + 1.4, top + .035), .008, "dark", "Joint")
    deck, _ = flat(x0, x1, ARM - 1.42, ARM + 1.42, top)
    at = lambda x, y: (x - deck.o[0], y)
    k.vent(deck, *at(2.95, .55), .95, .74, 7)
    k.hatch(deck, *at(2.15, -.8), .5, .36, r=.05, handle=False, mat="hull_dark")
    k.vent(deck, *at(5.35, -.5), .7, .56, 5)
    k.vent(deck, *at(7.15, .62), .5, .6, 4, across=False)
    k.pod(deck, *at(10.55, -.55), .6, .58, .05, .012, "black", .06)
    k.ring(deck.moved(*at(10.55, -.55)), rounded(0, 0, .56, .54, .07), rounded(0, 0, .34, .32, .05), .17, .02, "gun",
           "SensorWell", far=True)
    k.plate(deck.moved(*at(10.55, -.55)), rounded(0, 0, .3, .28, .05), .11, .03, "glass", "SensorEye")
    for x, y in ((4.2, -1.24), (8.0, 1.24), (11.1, 1.2), (1.62, 1.24)):
        k.lamp(deck, *at(x, y), .15, .075, color="lamp_green")
    for x, y, w, h in ((3.95, .95, .42, .2), (6.35, -1.05, .5, .18), (9.1, 1.1, .5, .16), (9.7, -1.1, .34, .2)):
        k.pod(deck, *at(x, y), w, h, .13, .02, "hull_dark", .03)
        k.bolt(deck, *at(x + w * .3, y), .02, z=.13)
    for i in range(3):
        k.pod(deck, *at(6.35 + i * .17, .1), .09, .42, .1, .012, "steel", .02)

    # Chamfered shoulders carry long calm plates.
    for side in (1, -1):
        for a, b in fields:
            f, poly = facet(((a, ARM + side * 1.42, top), (b, ARM + side * 1.42, top),
                             (b, ARM + side * hw, .24), (a, ARM + side * hw, .24)), mid)
            k.armour(f, poly, (1.9, .8), gap=.022, h=.055, mats=BLUED, notch=.05)
        f, poly = wall(x0, x1, -.18, .24, ARM + side * hw, side)
        k.armour(f, poly, (2.3, .6), gap=.022, h=.05, mats={"hull": 5, "hull_light": 2, "hull_dark": 2}, notch=0.)
        for x in (1.75, 5.1, 9.6):
            k.lamp(f, x - f.o[0], .02, .12, .06, .045, color="lamp_amber" if side < 0 else "lamp_green")
        # Undercut beneath the overhanging armour.
        f, poly = facet(((x0, ARM + side * hw, -.18), (x1, ARM + side * hw, -.18),
                         (x1, ARM + side * 1.44, -.24), (x0, ARM + side * 1.44, -.24)), vec(6, ARM, 2))
        k.armour(f, poly, (1.2, .6), h=.012, gap=.02, mats=DARK, notch=0., far=False)
        side_bay(k, side)

    # Keel: radiator bank between two armour ends.
    f, _ = flat(x0, x1, ARM - 1.16, ARM + 1.16, -1.38, -1)
    for a, b in ((x0 + .05, 4.3), (9.3, x1)):
        g, poly = flat(a, b, ARM - 1.14, ARM + 1.14, -1.38, -1)
        k.armour(g, poly, (1.5, 1.), h=.07, mats=CALM)
    for j in (-1, 1):
        g = Frame((6.8, ARM + j * .58, -1.38), (1, 0, 0), (0, 0, -1))
        k.plate(g, rounded(0, 0, 4.8, 1.04, .06), .03, .01, "black", "RadiatorTray")
        k.ring(g, rounded(0, 0, 4.9, 1.12, .1), rounded(0, 0, 4.72, .96, .06), .13, .02, "gun", "RadiatorFrame", far=True)
        for i in range(30):
            k.plate(g.moved(-2.27 + i * .1565, 0, .02), rect(0, 0, .05, .94), .1, .01, "copper", "Fin", far=i % 2 == 0,
                    density=.6)
    for side in (1, -1):
        f, poly = facet(((x0 + .05, ARM + side * 1.44, -1.12), (x1, ARM + side * 1.44, -1.12),
                         (x1, ARM + side * 1.16, -1.38), (x0 + .05, ARM + side * 1.16, -1.38)), mid)
        k.armour(f, poly, (1.7, .6), h=.05, mats=CALM, notch=0.)
    muzzle(k)


def side_bay(k, side):
    """Armoured ends around an open service bay with conduits."""
    y = ARM + side * 1.44
    for a, b in ((1.42, 4.9), (10.3, 11.48)):
        f, poly = wall(a, b, -1.1, -.27, y, side)
        k.plate(f, poly, .22, .03, "under", "Cheek")
        k.armour(f.moved(0, 0, .22), poly, (1.25, .8), h=.05, mats=CALM, margin=.025)
    f, _ = wall(1.42, 4.9, -1.1, -.27, y, side)
    k.hatch(f.moved(0, 0, .22), .5, 0, .8, .52, r=.07, mat="hull_dark")
    k.vent(f.moved(0, 0, .22), -1.05, 0, .62, .42, 5)
    f, poly = wall(4.95, 10.25, -1.1, -.27, y, side)
    k.plate(f, poly, .012, .004, "black", "BayWall")
    for i, (z, r, mat) in enumerate(((-.4, .07, "pipe"), (-.57, .095, "dark"), (-.77, .06, "copper"), (-.94, .085, "pipe"))):
        drop = y + side * (.13 + .02 * (i % 2))
        k.tube(((4.8, drop, z), (6.1 + i * .12, drop, z), (6.35 + i * .12, drop, z - .07 * (-1) ** i),
                (8.6, drop, z - .07 * (-1) ** i), (10.4, drop, z - .07 * (-1) ** i)), r, mat, "Conduit", 12)
    for x in (5.55, 6.75, 7.95, 9.15, 10.0):
        g = f.moved(x - f.o[0], 0, 0)
        k.pod(g, 0, 0, .13, .84, .27, .025, "gun", .03)
        for v in (-.3, 0, .3):
            k.bolt(g, 0, v, .028, z=.27)
    for x, w in ((7.35, .72), (8.55, .62)):
        g = f.moved(x - f.o[0], .02, 0)
        k.pod(g, 0, 0, w, .5, .3, .03, "dark", .05)
        k.pod(g.moved(0, 0, .3), -.05, 0, w * .6, .28, .03, .01, "gun", .03)
        k.bolts(g, rect(0, 0, w, .5), .06, z=.3)
        k.lamp(g.moved(0, 0, .27), w * .36, .1, .05, .05, .02, color="lamp_amber")


def muzzle(k):
    """Recessed twin-beam emitter on the end of the boom."""
    k.prefix = "Muzzle_"
    f = Frame((11.5, ARM, MUZZLE_Z), (0, 1, 0), (1, 0, 0))
    outer = [(1.84, .66), (1.42, 1.06), (-1.42, 1.06), (-1.84, .66), (-1.84, .2), (-1.42, -.94), (1.42, -.94), (1.84, .2)]
    inner = [(1.3, .44), (.98, .74), (-.98, .74), (-1.3, .44), (-1.3, .14), (-.98, -.62), (.98, -.62), (1.3, .14)]
    k.ring(f, outer, inner, .4, .05, "hull_dark", "Bumper", far=True, density=1.)
    k.plate(f, inner, .06, .01, "black", "FaceWell")
    # Turned barrel: glowing lens deep inside stepped cooling rings.
    barrel = [(.0, .0), (.0, .58), (.18, .58), (.2, .55), (.24, .55), (.26, .58), (.34, .58), (.36, .55), (.4, .55),
              (.42, .58), (.47, .58), (.5, .55), (.5, .46), (.47, .44), (.34, .41), (.33, .37), (.22, .34), (.21, .29),
              (.12, .27), (.12, .0)]
    k.lathe(f.o, (1, 0, 0), barrel, "gun", "Barrel", 40)
    k.lathe(f.at(0, 0, .1), (1, 0, 0), [(0, 0), (0, .262), (.05, .255), (.09, .17), (.105, 0)], "laser", "Lens", 28)
    for i in range(6):
        a = i * tau / 6 + tau / 12
        g = Frame(f.at(.36 * cos(a), .36 * sin(a), .36), (0, cos(a), sin(a)), (1, 0, 0))
        k.plate(g, rect(0, 0, .15, .05), .06, .01, "steel", "Vane", base=.1, far=False)
    for side in (1, -1):
        g = f.moved(side * .93, .0, .05)
        k.pod(g, 0, .2, .34, .36, .2, .03, "dark", .05)
        k.ring(g.moved(0, .2, .2), ngon(0, 0, .12, 12), ngon(0, 0, .085, 12), .05, .01, "steel", "Aimer", far=True)
        k.plate(g.moved(0, .2, .2), ngon(0, 0, .086, 12), .02, .006, "glass", "AimerLens")
        k.pod(g, -side * .02, -.26, .28, .3, .16, .03, "gun", .04)
        k.bolts(g, rect(-side * .02, -.26, .28, .3), .05, z=.16)
    edge = inset(outer, .2)
    for u, v in edge:
        k.bolt(f, u, v, .045, .02, z=.4)
    for u in (-.9, -.45, 0, .45, .9):
        k.pod(f, u, .9, .3, .12, .43, .015, "gun", .03)
    k.lamp(f, 1.6, .42, .07, .12, .39, "lamp_green")
    k.lamp(f, -1.6, .42, .07, .12, .39, "lamp_green")


def neck(k):
    """Articulated recoil joint behind the forward boom."""
    k.prefix = "Neck_"
    k.loft([bevelled(x, ARM, .72, .3, .98, .06, .98, -.84, .72, -1.1) for x in (-.5, 1.5)], "gun", "Spine")
    for x, w, grow, mat in ((-.38, .22, 1.58, "dark"), (-.08, .1, 1.42, "steel"), (1.18, .24, 1.62, "dark"), (.94, .09, 1.45, "steel")):
        g = grow
        rows = [bevelled(x + dx, ARM, g - .3 - t, .5 - t, g - t, .22 - t, g - t, -.94 + t, g - .3 - t, -1.22 + t)
                for dx, t in ((0, .04), (.04, 0), (w - .04, 0), (w, .04))]
        k.loft(rows, mat, "Flange", density=.55)
    for side in (1, -1):
        y = ARM + side * 1.2
        k.piston((-.2, y, .18), (1.2, y, .18), .135)
        k.piston((1.2, y, -.86), (-.2, y, -.86), .15)
        k.tube(((-.25, ARM + side * 1.24, -.2), (.3, ARM + side * 1.34, -.24), (.75, ARM + side * 1.34, -.46), (1.25, ARM + side * 1.24, -.5)),
               .075, "copper", "Feed", 12, .2)
        k.tube(((-.25, ARM + side * 1.2, -.48), (.2, ARM + side * 1.3, -.5), (.8, ARM + side * 1.3, -.22), (1.25, ARM + side * 1.2, -.2)),
               .06, "pipe", "Feed", 12, .2)
        f, poly = wall(.06, .9, -.8, .04, ARM + side * .98, side)
        k.clutter(f, poly, 7)
        k.tube(((-.25, ARM + side * .52, .5), (.1, ARM + side * .52, .52), (.9, ARM + side * .44, .44), (1.25, ARM + side * .44, .46)),
               .05, "pipe", "Feed", 10, .15)
    # Ribbed recoil hose under a hinged clamp.
    ribs = [(0., 0.), (0., .2)]
    for i in range(12):
        t = i * .1
        ribs += [(t + .02, .24), (t + .06, .24), (t + .08, .19), (t + .1, .19)]
    ribs += [(1.22, .2), (1.22, 0)]
    k.lathe((-.1, ARM, .42), (1, 0, 0), ribs, "rubber", "Bellows", 20)
    for x in (.22, .66):
        rows = []
        for dx, t in ((0, .02), (.02, 0), (.18, 0), (.2, .02)):
            rows.append([(x + dx, ARM + y * (1 - t), z * (1 - t * .3)) for y, z in
                         ((.44, .1), (.44, .55), (.24, .76), (-.24, .76), (-.44, .55), (-.44, .1))])
        k.loft(rows, "dark", "Clamp", density=.9)
        for side in (1, -1):
            k.bolt(Frame((x + .1, ARM + side * .13, .76), (1, 0, 0), (0, 0, 1)), 0, 0, .045, .03)
    f, poly = flat(.05, .92, ARM - .66, ARM + .66, -1.1, -1)
    k.clutter(f, poly, 9)


def end_face(k, section, facing):
    """Dress a boom end: bolted rim segments around a dark inner bulkhead."""
    yc, zc = ARM, -.31
    f = Frame((section[0][0], yc, zc), (0, 1, 0), (facing, 0, 0))
    outline = [f.local((section[0][0], y, z)) for _, y, z in section]
    n = len(outline)
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        rim = [tuple(c * .965 for c in p) for p in (a, b)] + [tuple(c * .80 for c in p) for p in (b, a)]
        for piece in k.split(inset(rim, .02), (1.3, 1.1), keep=0.):
            part = inset(piece, .012)
            k.plate(f, part, .05, .012, "hull_dark" if i % 2 else "gun", "RimPlate", seed=k.rng.random())
        mid = tuple((a[c] + b[c]) * .5 * .885 for c in (0, 1))
        k.pod(f.moved(0, 0, .05), *mid, .2, .2, .05, .012, "dark", .05)
        k.bolt(f, *mid, .045, .025, z=.1)


def mid_boom(k):
    """Faceted armour collar: three bands, twin louvres and status lamps."""
    k.prefix = "BoomMid_"
    x0, x1 = -4.55, -.4
    sec = lambda x, t=0.: bevelled(x, ARM, 1.38 - t, .98 - t, 2.02 - t, .36 - t, 2.02 - t, -.98 + t, 1.36 - t, -1.6 + t)
    k.loft([sec(x0, .03), sec(x1, .03)], "under", "Core")
    bands = ((x0 + .16, -3.2), (-3.12, -1.78), (-1.7, x1 - .16))
    mid = vec(-2.5, ARM, -.3)
    for i, (a, b) in enumerate(bands):
        rows = [sec(a), sec(b)]
        skin(k, rows, (0, 2, 4, 6), mid, size=(1.5, 1.1), h=.085, mats=CALM, c=.016, notch=.1)
        skin(k, rows, (1, 5), mid, size=(1.5, .9), h=.085, mats=CALM, c=.016, notch=.1)
        skin(k, rows, (3,), mid, size=(1.5, 1.2), h=.08, mats={"hull": 4, "hull_dark": 4}, c=.016)
        f, poly = flat(a, b, ARM - 1.38, ARM + 1.38, .98)
        cut = []
        if i in (0, 1):
            cut = [rect(.1 - .2 * i, .28, .66, .8)]
        k.armour(f, poly, (1.5, 1.), h=.085, mats=CALM, c=.016, holes=cut, notch=.1)
        if cut:
            k.vent(f, .1 - .2 * i, .28, .52, .66, 5, z=.08, across=False)
        for v in (-1.2, 1.2):
            if i != 1:
                k.lamp(f, .38 if i else -.42, v, .09, .2, .1, "lamp_green" if v > 0 else "lamp_amber")
    for x in (x0, -3.19, -1.77, x1 - .13):
        end = x in (x0, x1 - .13)
        w = .13 if end else .055
        g = -.07 if end else -.02
        rows = [sec(x, g + .03), sec(x + .02, g), sec(x + w - .02, g), sec(x + w, g + .03)]
        k.loft(rows, "hull_dark" if end else "gun", "Hoop", density=.7, caps=True if end else "hidden")
        if end:
            end_face(k, sec(x1 if x > -2 else x0, -.07), 1 if x > -2 else -1)
    # Side equipment doors.
    for side in (1, -1):
        f, _ = wall(x0, x1, -.98, .36, ARM + side * 2.02, side)
        k.hatch(f.moved(0, 0, .085), 1.35, -.1, .62, .7, z=.04, r=.07, mat="hull_dark")
        k.pod(f.moved(0, 0, .085), -1.25, -.25, .5, .26, .07, .015, "dark", .03)
        k.pod(f.moved(0, 0, .085), -1.25, .22, .16, .36, .05, .01, "hull_dark", .02)
        k.lamp(f.moved(0, 0, .085), -.02, .38, .1, .06, .018, "lamp_red" if side > 0 else "lamp_green")


def drive_frame(k):
    """Open truss holding the drives, a coolant accumulator and the wing knuckle."""
    k.prefix = "Frame_"
    x0, x1 = -8.95, -4.5
    for side in (1, -1):
        y = ARM + side * 1.66
        k.box((x0, y - .14, .12), (x1, y + .14, .42), .04, "gun", "Rail")
        k.box((x0 + .25, y - .14, -1.22), (x1, y + .14, -.92), .04, "gun", "Rail")
        xs = [x0 + .1, -7.75, -6.65, -5.55, x1 - .05]
        for i, x in enumerate(xs):
            k.box((x - .09, y - .11, -1.), (x + .09, y + .11, .2), .03, "dark", "Post")
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            p, q = ((a, y, -.95), (b, y, .15)) if i % 2 else ((a, y, .15), (b, y, -.95))
            k.rod(p, q, .065, "steel", "Brace", 10)
            f, _ = wall(a + .1, b - .1, -.9, .1, y - side * .16, side)
            k.clutter(f, rect(0, 0, b - a - .25, .9), 7, z=(.02, .1))
        f, poly = wall(x0 + .05, x1 - .05, .14, .4, y + side * .14, side)
        k.armour(f, poly, (1.1, .5), h=.03, mats={"hull_dark": 3, "gun": 3}, notch=0.)
        for x in (-8.1, -7.2, -6.1, -5.0):
            k.bolt(f, x - f.o[0], 0, .035, .02, z=.03)
    k.box((x0 + .15, ARM - 1.56, -.95), (x1, ARM + 1.56, -.05), .05, "under", "Tray", density=.3)
    f, poly = flat(x0 + .2, x1 - .05, ARM - 1.5, ARM + 1.5, -.05)
    k.armour(f, poly, (.9, .8), h=.03, mats=DARK, notch=.2, gap=.03)
    k.clutter(f.moved(0, 0, .03), rect(0, 0, 4, 2.9), 34, z=(.04, .2))
    f, poly = flat(x0 + .2, x1 - .05, ARM - 1.5, ARM + 1.5, -.95, -1)
    k.armour(f, poly, (1.3, .9), h=.05, mats={"gun": 4, "hull_dark": 3}, gap=.03)
    for x in (-7.9, -6.7, -5.5):
        k.pod(f, x - f.o[0], 0, .16, 2.9, .2, .03, "dark", .03)
    k.vent(f, .55, .7, .8, .6, 6)
    k.vent(f, .55, -.7, .8, .6, 6)

    # Bright accumulator case on shock mounts.
    k.box((-6.95, ARM - .5, .0), (-4.95, ARM + 1.3, .3), .05, "dark", "AccumulatorBed")
    top = [(1.0, .34), (1.0, .72), (.84, .94), (-.84, .94), (-1.0, .72), (-1.0, .34)]
    rows = []
    for dy, t in ((-.42, .1), (-.3, 0), (1.1, 0), (1.22, .1)):
        rows.append([(-5.95 + x * (1 - t), ARM + dy, .34 + (z - .34) * (1 - t)) for x, z in top])
    k.loft(rows, "hull_light", "Accumulator", density=1.)
    f = Frame((-5.95, ARM + .4, .94), (1, 0, 0), (0, 0, 1))
    k.armour(f, rect(0, 0, 1.6, 1.3), (1.0, .8), h=.03, mats={"hull_light": 3, "hull": 2}, margin=.03, holes=[rect(0, 0, .74, .64)])
    for u in (-.55, .55):
        k.box((-5.95 + u - .07, ARM - .48, .28), (-5.95 + u + .07, ARM + 1.28, 1.0), .03, "gun", "Strap")
        for v in (-.45, .45):
            k.bolt(f, u, v, .035, .02, z=.06)
    k.vent(f, 0, 0, .6, .5, 5, z=.03)
    for side, y in ((1, ARM + 1.36), (-1, ARM - .56)):
        k.tube(((-6.9, y, .2), (-6.5, y, .5), (-5.4, y, .5), (-5., y, .2)), .05, "copper", "Coolant", 10, .2)
    for i, y in enumerate((ARM + .1, ARM + .4, ARM + .7)):
        k.tube(((-6.8, y, .55), (-7.3, y, .55), (-7.6, y + .05 * (i - 1), .3), (-8.3, y + .08 * (i - 1), .25)), .06, "pipe", "Main", 10, .2)


def drives(k):
    for n, y in enumerate(DRIVES):
        k.prefix = f"Drive{n + 1}_"
        o = vec(-12., y, DRIVE_Z)
        ax = (1, 0, 0)
        # Ribbed nozzle with a stepped throat.
        outer = [(.0, .70), (.02, .745), (.07, .76), (.1, .74)]
        for i in range(6):
            t = .12 + i * .115
            outer += [(t, .735), (t + .015, .775 + i * .006), (t + .075, .775 + i * .006), (t + .09, .735)]
        outer += [(.86, .76), (.9, .8), (1.08, .8), (1.1, .7)]
        inner = [(1.1, .3), (.94, .3), (.93, .42), (.72, .46), (.7, .5), (.46, .54), (.44, .58), (.22, .61), (.2, .65), (.0, .68)]
        k.lathe(o, ax, outer + inner, "nozzle", "Nozzle", 48, closed=True)
        k.lathe(o + vec(.86, 0, 0), ax, [(0, 0), (-.0, .40), (.05, .43), (.1, .43), (.1, 0)], "drive_glow", "Ignition", 32)
        k.lathe(o + vec(.5, 0, 0), ax, [(0, 0), (.05, .07), (.3, .15), (.4, .15), (.4, 0)], "nozzle", "Spike", 20)
        for i in range(12):
            a = i * tau / 12
            radial = vec(0, cos(a), sin(a))
            f = Frame(o + vec(.78, 0, 0) + radial * .285, radial, (-1, .0, .0))
            k.plate(f, rect(0, 0, .3, .035), .14, .008, "steel", "Stator", base=.0, far=False, density=.7)
        for i in range(16):
            a = (i + .5) * tau / 16
            radial = vec(0, cos(a), sin(a))
            f = Frame(o + vec(.42, 0, 0) + radial * .765, (1, 0, 0), radial)
            k.plate(f, [(-.36, -.07), (.34, -.09), (.34, .09), (-.36, .07)], .055, .014, "dark", "Petal", base=.03)
        # Faceted cowl in two armour stages, tapering to the feed manifold.
        def octo(x, r, sq=.42):
            b = r * sq * 1.35
            return [(x, y + dy, DRIVE_Z + dz) for dy, dz in ((b, r), (r, b), (r, -b), (b, -r), (-b, -r), (-r, -b), (-r, b), (-b, r))]
        k.lathe(o + vec(1.02, 0, 0), ax, [(0, .0), (0, .86), (.05, .9), (.16, .9), (.2, .84), (.2, 0)], "steel", "Gimbal", 40)
        rows = [octo(-10.84, .80), octo(-10.1, .86), octo(-9.5, .80), octo(-8.95, .52)]
        k.loft(rows, "under", "CowlCore")
        centre = vec(-10, y, DRIVE_Z)
        for (a, b), mats in zip(zip(rows, rows[1:]), ({"hull_light": 1}, {"hull": 1}, {"hull_light": 2, "hull": 1})):
            skin(k, [a, b], range(8), centre, size=(1.5, 1.), h=.07, c=.016, mats=mats, gap=.03, margin=.008, notch=0.)
        f = Frame((-10.45, y, DRIVE_Z + .9), (1, 0, 0), (0, 0, 1))
        k.vent(f, 0, 0, .42, .4, 4, z=.03)
        f = Frame((-10.45, y, DRIVE_Z - .9), (1, 0, 0), (0, 0, -1))
        k.vent(f, 0, 0, .42, .4, 4, z=.03)
        # Feed manifold.
        k.lathe((-9.05, y, DRIVE_Z), ax, [(0, 0), (0, .5), (.1, .5), (.12, .42), (.3, .42), (.32, .47), (.4, .47), (.42, 0)], "dark", "Manifold", 24)
        for i in range(6):
            a = i * tau / 6 + .26
            dy, dz = cos(a), sin(a)
            k.tube(((-9.35, y + dy * .6, DRIVE_Z + dz * .56), (-8.95, y + dy * .6, DRIVE_Z + dz * .56),
                    (-8.6, y + dy * .36, DRIVE_Z + dz * .3), (-8.1, y + dy * .36, DRIVE_Z + dz * .22)), .075, "pipe" if i % 2 else "dark",
                   "Feed", 12, .2)
            k.lathe((-8.98, y + dy * .6, DRIVE_Z + dz * .56), ax, [(0, 0), (0, .1), (.09, .1), (.09, 0)], "steel", "Union", 12, far=False)
        # Small trim jet under each cowl.
        z = DRIVE_Z - 1.0
        k.lathe((-11.35, y, z), ax, [(.25, 0), (.24, .1), (.05, .14), (.0, .17), (.03, .2), (.3, .2), (.32, .24), (.5, .24),
                                     (.52, .26), (1.5, .26), (1.7, .1), (1.7, 0)], "gun", "TrimJet", 20)
        k.box((-10.5, y - .1, z), (-10.1, y + .1, DRIVE_Z - .7), .03, "dark", "TrimMount")
    k.prefix = "Drive_"
    k.box((-10.9, 6.4, -.62), (-8.8, 6.74, .1), .05, "gun", "Cradle")
    for x in (-10.5, -9.7):
        k.box((x - .1, 6.2, -.5), (x + .1, 6.94, -.02), .03, "dark", "Saddle")
    f = Frame((-9.8, ARM, .1), (1, 0, 0), (0, 0, 1))
    k.clutter(f, rect(0, 0, 1.9, .3), 6, size=(.1, .28))


def wing_root(k):
    """Pinned link and torsion cylinders joining bridge and boom."""
    k.prefix = "Wing_"
    for x, r in ((-6.75, .36), (-5.35, .36)):
        rings = [(0, 0), (0, r * .8), (.3, r * .8)]
        for i in range(4):
            t = .32 + i * .11
            rings += [(t, r), (t + .07, r), (t + .09, r * .84)]
        rings += [(.85, r * .84), (.87, r * 1.12), (1.15, r * 1.12), (1.17, r * .8), (1.75, r * .8), (1.77, r * 1.16),
                  (2.05, r * 1.16), (2.07, r * .7), (2.55, r * .7), (2.55, 0)]
        k.lathe((x, 2.3, -.1), (0, 1, 0), rings, "gun", "Torsion", 32)
    # Link beam with plated top and bottom.
    k.box((-6.5, 2.5, -.42), (-5.6, 5.1, .2), .06, "dark", "Link")
    for up, z in ((1, .2), (-1, -.42)):
        f = Frame((-6.05, 3.95, z), (0, 1, 0), (0, 0, up))
        k.armour(f, rect(0, 0, 1.9, .84), (.9, .9), h=.06, mats={"gun": 3, "hull_dark": 2}, notch=.3)
        k.pod(f.moved(0, 0, .06), .1, 0, .8, .3, .05, .015, "dark", .05)
    for x in (-6.75, -5.35):
        k.box((x - .3, 4.5, -.5), (x + .3, 5.05, .3), .08, "gun", "Knuckle", cut=.1)
        for up, z in ((1, .3), (-1, -.5)):
            k.lathe((x, 4.78, z), (0, 0, up), [(0, 0), (0, .2), (.05, .2), (.07, .17), (.07, .1), (.1, .09), (.1, 0)], "steel", "Pin", 24)
    k.piston((-4.65, 2.6, .05), (-4.72, 4.9, -.1), .15)
    k.piston((-7.4, 2.6, -.2), (-7.3, 4.9, -.3), .13)
    for i, z in enumerate((-.5, -.62, -.38)):
        k.tube(((-7.1 + i * .12, 2.5, z), (-7.1 + i * .12, 3.3, z - .1), (-7.0 + i * .1, 4.2, z - .1), (-7.0 + i * .1, 4.9, z + .05)),
               .05, ("copper", "pipe", "rubber")[i], "Umbilical", 10, .3)
    f, poly = wall(-7.7, -4.35, -.55, .38, 2.62)
    k.clutter(f, poly, 26, z=(.04, .22), size=(.12, .5))


HULL = {  # x: top, shoulder, lower side and belly as (y, z)
    -9.55: ((.95, .72), (1.55, .30), (1.55, -.42), (.95, -.84)),
    -8.05: ((1.55, 1.34), (3.05, .60), (3.05, -.62), (1.80, -1.36)),
    -7.70: ((1.62, 1.40), (3.36, .60), (3.36, -.66), (2.05, -1.46)),
    -3.50: ((1.62, 1.40), (3.36, .56), (3.36, -.66), (2.05, -1.50)),
    -1.20: ((1.36, 1.30), (2.72, .46), (2.72, -.62), (1.66, -1.34)),
    1.45: ((.92, .32), (1.50, .06), (1.50, -.56), (.90, -1.02)),
}


def half(x, pts, t=0.):
    """Half section, open on the centreline. t shrinks it under the armour."""
    (a, b), (c, d), (e, f), (g, h) = pts
    return [(x, 0, b - t), (x, a - t * .5, b - t), (x, c - t, d), (x, e - t, f), (x, g - t * .5, h + t), (x, 0, h + t)]


def bridge(k):
    k.prefix = "Bridge_"
    xs = sorted(HULL)
    # Dark pressure hull. The bay section is pulled in so the wing root sits in a real opening.
    rows = []
    for x in xs[:3]:
        rows.append(half(x, HULL[x], .03))
    k.loft(rows, "under", "AftCore", closed=False)
    fine = []
    for p, q in zip(xs[3:], xs[4:]):
        for i in range(6):
            t = i / 6
            fine.append(half(p + (q - p) * t, [(u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)
                                               for u, v in zip(HULL[p], HULL[q])], .035))
    k.loft(fine + [half(xs[-1], HULL[xs[-1]], .035)], "under", "ForeCore", closed=False)
    a, b = HULL[-7.70], HULL[-3.50]
    k.loft([half(x, [(1.6, p[0][1]), (2.6, .62), (2.6, -.7), (1.9, p[3][1])], .03) for x, p in ((-7.72, a), (-3.48, b))],
           "under", "BayCore", closed=False)
    mid = vec(-3.5, 0, 0)

    def patch(x0, x1, i, j):
        # Sub-ranges stay on the same facet by interpolating the two nearest stations.
        def point(x, m):
            lo = max(s for s in xs if s <= x + 1e-6)
            hi = min(s for s in xs if s >= x - 1e-6)
            t = 0 if hi == lo else (x - lo) / (hi - lo)
            p, q = HULL[lo], HULL[hi]
            full = lambda r: [(0, r[0][1]), *r, (0, r[3][1])]
            u, v = full(p)[m], full(q)[m]
            return (x, u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)
        return facet((point(x0, i), point(x1, i), point(x1, j), point(x0, j)), mid)

    # Aft cap in graphite armour, then light bands growing calmer toward the nose.
    for i in range(5):
        k.armour(*patch(-9.55, -8.1, i, i + 1), size=(1.3, .9), h=.06, mats={"gun": 5, "dark": 2, "hull_dark": 1}, gap=.03)
    for i in range(5):
        k.armour(*patch(-8.0, -7.72, i, i + 1), size=(1, 1.2), h=.1, mats={"hull_dark": 2, "hull": 2}, notch=0., margin=.01)
    deck, _ = patch(-7.66, -5.6, 0, 1)
    top1, poly1 = patch(-7.66, -5.3, 0, 1)
    hole = [rect(.15, *_v(top1, .78), 1.15, .86)]
    k.armour(top1, poly1, (1.3, .9), h=.07, mats=BLUED, holes=hole)
    k.hatch(top1, .15, _v(top1, .78)[0], .98, .7, r=.12, mat="hull_light")
    top2, poly2 = patch(-5.25, -3.5, 0, 1)
    k.armour(top2, poly2, (1.2, .9), h=.075, mats=BLUED, holes=[rect(.2, _v(top2, .72)[0], .66, .66)])
    k.pod(top2, .2, _v(top2, .72)[0], .56, .56, .06, .012, "hull_dark", .1)
    k.ring(top2.moved(.2, _v(top2, .72)[0], .06), rounded(0, 0, .46, .46, .1, 2), rounded(0, 0, .3, .3, .06, 2), .05, .012, "gun", "Port")
    k.plate(top2.moved(.2, _v(top2, .72)[0], .06), rounded(0, 0, .3, .3, .06, 2), .02, .006, "glass", "PortGlass")
    top3, poly3 = patch(-3.45, -1.35, 0, 1)
    k.armour(top3, poly3, (1.3, .9), h=.07, mats=BLUED, holes=[rect(-.3, _v(top3, .85)[0], .62, .5)])
    k.vent(top3, -.3, _v(top3, .85)[0], .5, .36, 5)
    # Shoulders.
    for x0, x1 in ((-7.66, -5.3), (-5.25, -3.5), (-3.45, -1.2), (-1.15, .1), (.15, 1.45)):
        f, poly = patch(x0, x1, 1, 2)
        k.armour(f, poly, (1.5, 1.05), h=.07, mats=BLUED, c=.012)
    f, _ = patch(-3.45, -1.2, 1, 2)
    k.hatch(f, .1, .05, .8, .5, r=.08, mat="hull_dark", z=.095)
    f, _ = patch(-7.66, -5.3, 1, 2)
    for u in (-.8, .8):
        k.pod(f, u, -.45, .36, .2, .13, .025, "hull_dark", .04)
        k.lamp(f, u, .5, .1, .07, .085, "lamp_green")
    # Overhanging eaves above and below the wing bay.
    for z0, z1, zi, sign in ((.56, .40, .62, 1), (-.66, -.50, -.7, -1)):
        rows = [[(x, 2.5, zi + sign * .2), (x, 3.0, z0 + sign * .17), (x, 3.38, z0), (x, 3.38, z1), (x, 2.5, z1)] for x in (-7.72, -4.45)]
        k.loft(rows, "gun", "Eave", density=.9)
        f, poly = wall(-7.66, -4.5, min(z0, z1), max(z0, z1), 3.38)
        k.armour(f, poly, (.9, .5), h=.03, mats={"hull_dark": 1, "hull": 1}, notch=0., margin=.008)
    # Forward cheek closes the bay with a raked leading edge.
    cheek = [[(x, 2.5, .6), (x, 3.3, .56), (x, 3.33, -.64), (x, 2.5, -.7)] for x in (-4.45, -3.45)]
    k.loft(cheek, "under", "CheekCore")
    f, poly = wall(-4.45, -3.5, -.6, .52, 3.34)
    poly = clip(poly, -.8, .6, .52)
    k.armour(f, poly, (1.1, 1.2), h=.08, mats=CALM, notch=0.)
    for i in (2,):
        for x0, x1 in ((-3.45, -1.2), (-1.15, .2), (.25, 1.4)):
            f, poly = patch(x0, x1, i, i + 1)
            k.armour(f, poly, (1.35, .8), h=.07, mats=CALM, holes=[rect(-.55, -.02, .86, .6)] if x0 < -3 else ())
    f, _ = patch(-3.45, -1.2, 2, 3)
    k.vent(f, -.55, -.02, .7, .44, 6)
    k.pod(f, .5, .05, .6, .4, .11, .02, "gun", .05)
    k.bolts(f, rect(.5, .05, .6, .4), .06, z=.11)
    f, _ = patch(-1.15, .2, 2, 3)
    k.pod(f, 0, 0, .5, .3, .1, .02, "hull_dark", .04)
    # Lower flanks and belly.
    for x0, x1 in ((-7.66, -5.5), (-5.45, -3.5), (-3.45, -1.2), (-1.15, 1.45)):
        k.armour(*patch(x0, x1, 3, 4), size=(1.5, .9), h=.06, mats={"hull": 4, "hull_dark": 4, "gun": 1})
        k.armour(*patch(x0, x1, 4, 5), size=(1.6, 1.1), h=.06, mats={"hull_dark": 4, "gun": 2, "hull": 2})
    belly(k)
    stern(k)
    nose(k)


def _v(frame, y):
    """Local v coordinate for a world Y on a deck frame."""
    return (float((vec(frame.o[0], y, frame.o[2]) - frame.o) @ frame.v),)


def belly(k):
    k.prefix = "Belly_"
    f = Frame((-5.6, 0, -1.54), (1, 0, 0), (0, 0, -1))
    side = -1 if f.v[1] < 0 else 1
    for u in (-.95, .95):
        # Skid doors on both sides of the keel.
        k.hatch(f, u, side * .95, 1.5, .82, z=.03, r=.08, mat="hull_dark")
    k.box((-7.4, .0, -1.68), (-1.4, .2, -1.4), .0, "gun", "Keel", bottom=True)
    for x in (-6.9, -5.9, -4.9, -3.9, -2.9, -1.9):
        k.box((x - .1, .0, -1.73), (x + .1, .3, -1.45), .0, "dark", "KeelClamp", bottom=True)
    k.lathe((-.2, .55, -1.12), (0, 0, -1), [(0, 0), (0, .3), (.08, .32), (.14, .3), (.16, .26), (.26, .2), (.3, .1), (.31, 0)], "gun", "Ventral", 28)
    k.lathe((-2.6, .8, -1.42), (0, 0, -1), [(0, 0), (0, .24), (.1, .26), (.13, .2), (.13, .14), (.1, .13), (.1, 0)], "steel", "Dock", 24)


def stern(k):
    """Rear bulkhead with exhaust louvres and service ports."""
    k.prefix = "Stern_"
    f = Frame((-9.52, 0, -.06), (0, 1, 0), (-1, 0, 0))
    s = 1 if f.v[2] > 0 else -1
    u = lambda y: (vec(0, y, 0) @ f.u)
    k.plate(f, [(u(.02), -.74), (u(.9), -.74), (u(1.45), -.34), (u(1.45), .34), (u(.9), .74), (u(.02), .74)], .05, .012, "gun", "Bulkhead")
    k.vent(f.moved(0, 0, .05), u(.5), .0, .7, .62, 7, across=False)
    k.lathe(f.at(u(1.12), 0, .03), (-1, 0, 0), [(0, 0), (0, .2), (.12, .2), (.14, .17), (.06, .14), (.06, 0)], "steel", "Service", 24)
    for z in (-.5, .5):
        k.pod(f.moved(0, 0, .05), u(.55), z, .7, .16, .07, .015, "dark", .03)
        k.lamp(f.moved(0, 0, .0), u(1.15), z * .76, .1, .06, .05, "lamp_red")


def nose(k):
    """Framed flight deck: armoured roof, faceted glazing and a chin turret."""
    k.prefix = "Canopy_"
    R0, R1 = vec(-1.35, .84, 1.42), vec(.5, .66, 1.40)
    r0, r1 = vec(-1.35, 0, 1.5), vec(.5, 0, 1.48)
    W, w = vec(2.16, .5, .42), vec(2.2, 0, .43)
    S, M, Q = vec(1.5, .98, .36), vec(.38, 1.2, .74), vec(-1.0, 1.42, 1.02)
    C, c = vec(2.56, .46, -.24), vec(2.62, 0, -.24)
    D = vec(1.62, 1.0, -.22)
    inner = vec(.4, 0, .2)
    # Closed shell under the plating, built as stacked half sections.
    shell = [[(-1.5, 0, 1.3), (-1.5, .8, 1.25), (-1.5, 1.3, 1.0), (-1.5, 1.3, .2), (-1.5, 0, .2)]]
    for x, rows in ((-1.3, ((1.45, .81), (1.0, 1.36))), (.45, ((1.43, .63), (.72, 1.15)))):
        (zt, yt), (zs, ys) = rows
        shell.append([(x, 0, zt), (x, yt, zt - .05), (x, ys, zs), (x, ys, -.1), (x, 0, -.1)])
    shell.append([(1.45, 0, .86), (1.45, .53, .84), (1.45, .93, .34), (1.45, .93, -.3), (1.45, 0, -.3)])
    shell.append([(2.12, 0, .4), (2.1, .45, .4), (2.05, .7, .1), (2.0, .7, -.3), (2.12, 0, -.3)])
    k.loft(shell, "black", "Tub", closed=False)
    glazing = dict(h=.03, c=.012)
    for name, pts in (("Windscreen", (r1, R1, W, w)), ("Quarter", (R1, W, S)), ("Side", (R1, S, M)),
                      ("Chin", (w, W, C, c)), ("ChinSide", (W, S, D, C))):
        f, poly = facet(pts, inner)
        pane = inset(poly, .045)
        k.plate(f.moved(0, 0, -.03) if f.warp is None else f, pane, .03, .012, "glass", name, base=.05, pane=True)
    f, poly = facet((R0, R1, M, Q), inner)
    k.armour(f, poly, (1.2, 1.), h=.07, mats={"gun": 3, "hull_dark": 1})
    k.hatch(f, -.1, 0, .6, .36, r=.06, mat="hull_dark", handle=False, z=.095)
    f, poly = facet((r0, R0, R1, r1), inner)
    k.armour(f, poly, (1.3, 1.), h=.07, mats={"gun": 3, "dark": 1}, holes=[rect(-.2, 0, .8, .5)])
    k.hatch(f, -.2, 0, .7, .42, r=.1, mat="hull_dark", handle=False)
    # Window frames with welded nodes.
    bars = ((r1, R1), (R1, W), (w, W), (R1, S), (W, S), (R1, M), (M, S), (W, C), (c, C), (C, D), (S, D), (R1, R0), (M, Q), (R0, Q))
    for p, q in bars:
        if p[1] == 0:
            p = p - vec(0, .02, 0)
        k.rod(p, q, .062, "gun", "Frame", 8, c=.012)
    for p in (R1, W, S, M, C, D, R0, Q):
        k.lathe(p - vec(0, 0, .065), (0, 0, 1), [(0, 0), (0, .05), (.03, .075), (.1, .075), (.13, .05), (.13, 0)], "gun", "Node", 12)
    # Slim mullions split the large panes.
    mix = lambda a, b, t: a + (b - a) * t
    centre = vec(0, .02, 0)
    ribs = [(r1 - centre, w - centre, .05), (mix(r1, w, .5) - centre, mix(R1, W, .5), .034), (w - centre, c - centre, .05),
            (mix(R1, S, .52), mix(R1, W, .5), .03), (mix(R1, M, .5), mix(S, M, .42), .03),
            (mix(w, W, .5), mix(c, C, .5), .03), (mix(W, C, .5), mix(S, D, .5), .03)]
    for p, q, radius in ribs:
        k.rod(p, q, radius, "gun", "Rib", 8, c=.008)
    # Coaming around the base of the canopy.
    k.tube(((-1.3, 1.43, 1.02), (.38, 1.25, .74), (1.5, 1.03, .34), (1.66, 1.06, -.22), (2.58, .52, -.27), (2.66, -.03, -.27)),
           .072, "hull_dark", "Coaming", 8, .14, density=1.)
    # Collar plates where the chin meets the shoulder bulkhead.
    f = Frame((1.42, 0, -.35), (0, 1, 0), (1, 0, 0))
    for v in (-.42, .2):
        k.pod(f, 1.3, v, .26, .2, .06, .015, "hull_dark", .04)
    # Chin below the glazing.
    chin = [[(1.2, 0, -.2), (1.2, 1.16, -.2), (1.2, 1.2, -.6), (1.2, .9, -.98), (1.2, 0, -1.0)],
            [(1.7, 0, -.26), (1.7, 1.02, -.26), (1.7, 1.06, -.6), (1.7, .84, -.92), (1.7, 0, -.94)],
            [(2.62, 0, -.28), (2.62, .5, -.28), (2.66, .5, -.56), (2.56, .44, -.78), (2.56, 0, -.8)]]
    k.loft(chin, "under", "ChinCore", closed=False)
    for a, b in zip(chin, chin[1:]):
        for i in (1, 2, 3):
            f, poly = facet((a[i], b[i], b[i + 1], a[i + 1]), vec(1.5, 0, -.5))
            k.armour(f, poly, (1., .6), h=.045, mats=CALM, notch=0.)
    f = Frame((2.64, 0, -.43), (0, 1, 0), (1, 0, 0))
    k.plate(f, [(.01, -.33), (.42, -.33), (.47, -.13), (.47, .12), (.01, .12)], .04, .01, "hull_dark", "NosePlate")
    k.vent(f.moved(0, 0, .04), .24, -.1, .3, .22, 4, z=.01)
    # Twin sensor barrels on each cheek.
    for z in (-.06, -.46):
        o = vec(1.3, 1.36, z)
        k.lathe(o, (1, 0, 0), [(0, 0), (0, .17), (.35, .17), (.37, .2), (.5, .2), (.52, .17), (.62, .17), (.64, .21), (.86, .21),
                               (.9, .18), (.9, .15), (.82, .13), (.82, 0)], "gun", "Sensor", 24)
        k.lathe(o + vec(.8, 0, 0), (1, 0, 0), [(0, 0), (0, .125), (.03, .12), (.06, .06), (.065, 0)], "lamp_blue", "SensorLens", 20)
    k.box((1.25, 1.1, -.62), (1.75, 1.42, .1), .04, "dark", "SensorMount")


def markings(k):
    """Stencil carriers with their own texture space on each side."""
    k.prefix = "Mark_"
    f = Frame((9.45, ARM + .5, .66), (1, 0, 0), (0, 0, 1))
    k.plate(f, rect(0, 0, 1.5, .5), .07, .012, "hull_light", "Number", unique=True, text="TB-07", ink="dark")
    f, _ = wall(1.42, 4.9, -1.1, -.27, ARM + 1.44, 1)
    k.plate(f.moved(-.33, .2, .28), rounded(0, 0, .74, .26, .02), .016, .004, "hull_light", "Warning", unique=True, text="LASER", ink="red")
    f = Frame((-2.45, ARM + 2.1, -.5), (1, 0, 0), (0, 1, 0))
    k.plate(f, rounded(0, 0, 1.1, .36, .03), .016, .004, "hull_light", "Fleet", unique=True, text="TUF-24", ink="dark")


def build():
    k = Kit(seed=2407)
    for section in (forward_boom, neck, mid_boom, drive_frame, drives, wing_root, bridge, markings):
        section(k)
    for p in [p for p in k.parts if p.unique]:
        k.parts.append(p.starboard())
    return k


SOCKETS = (
    ("Engine_Main_L", (-12.08, 5.47, -.27), 180.), ("Engine_Main_R", (-12.08, -5.47, -.27), 180.),
    ("Engine_Outer_L", (-12.08, 7.67, -.27), 180.), ("Engine_Outer_R", (-12.08, -7.67, -.27), 180.),
    ("Weapon_Arm_L", (12.06, 6.57, -.43), 0.), ("Weapon_Arm_R", (12.06, -6.57, -.43), 0.),
)

# Convex gameplay hulls as (min, max, corner cut).
COLLISION = (((-9.55, -3.3, -1.55), (2.65, 3.3, 1.5), .75), ((-12., 4.55, -1.6), (12., 8.6, 1.05), .4),
             ((-12., -8.6, -1.6), (12., -4.55, 1.05), .4))
