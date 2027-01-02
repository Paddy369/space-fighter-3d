"""Katuri additions to the hard-surface kit: bent bodies, honeycomb seams, turbines and glowing trim.

Katuri hulls share the Terran philosophy of thin engraved skins. They differ in form (limbs,
pods and crescents that follow a path), in colour and in their honeycomb panel lines.
"""

from math import cos, degrees, pi, radians, sin, tau

import numpy as np

from hardsurface import Body, Frame, Kit, ccw, layout, rect, rounded, unit, vec


class Limb(Body):
    """A `Body` bent along a smooth path. Stations run in metres of arc length from 0 to `length`.

    `keys` maps fractions of that length to Body rows, with heights relative to the path. Around a
    section, t = 0 is up, .5 points to `side`, 1 is down. `side` fixes the section plane, for wings
    whose ribs stay parallel; by default sections stand square to the path, with .5 on its left.
    """

    def __init__(self, keys, path, up=(0, 0, 1), side=None):
        pts = [vec(p) for p in path]
        if len(pts) > 2:  # Centripetal feel from chord-length Catmull-Rom tangents.
            chord = np.concatenate([[0.], np.cumsum([np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])])])
            grid = np.linspace(0, chord[-1], 400)
            P = np.array(pts)
            m = np.gradient(P, chord, axis=0, edge_order=2)
            i = np.clip(np.searchsorted(chord, grid) - 1, 0, len(pts) - 2)
            h = (chord[i + 1] - chord[i])[:, None]
            t = ((grid - chord[i]) / h[:, 0])[:, None]
            line = ((1 + 2 * t) * (1 - t) ** 2 * P[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * P[i + 1] + t * t * (t - 1) * h * m[i + 1])
        else:
            line = np.linspace(pts[0], pts[-1], 60)
        self.line = line
        self.run = np.concatenate([[0.], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        self.length = float(self.run[-1])
        self.up, self.side = unit(vec(up)), None if side is None else unit(vec(side))
        # Any nonzero offset marks the body as closed instead of cut on the mirror plane.
        super().__init__({f * self.length: row for f, row in keys.items()}, y=1.)

    def point(self, s):
        return vec(*(np.interp(s, self.run, self.line[:, i]) for i in range(3)))

    def heading(self, s):
        d = self.length * .01
        return unit(self.point(min(s + d, self.length)) - self.point(max(s - d, 0)))

    def axes(self, s):
        if self.side is not None:
            return self.side, self.up
        side = unit(np.cross(self.up, self.heading(s)))
        return side, unit(np.cross(self.heading(s), side))

    def on(self, s, t):
        y, z, run, _ = self.section(s)
        k = t % 2.
        sign = 1. if k <= 1. else -1.
        k = k if k <= 1. else 2. - k
        side, up = self.axes(s)
        return self.point(s) + side * (sign * np.interp(k, run, y) + self.keys(s)[6]) + up * np.interp(k, run, z)

    def middle(self, s):
        row = self.keys(s)
        side, up = self.axes(s)
        return self.point(s) + side * row[6] + up * row[3]


def egg(w, top, low, p=2., n=10, tip=.05, blunt=(1., 1.)):
    """Body rows over fractions 0 to 1 for a closed ellipsoid. `blunt` above 1 squares off the rear or front."""
    rows = {}
    for i in range(n + 1):
        f = (1 - cos(pi * i / n)) / 2
        q = blunt[0] if f < .5 else blunt[1]
        r = max(tip, (1 - abs(2 * f - 1) ** (2 * q)) ** .5)
        rows[f] = (w * r, top * r, -low * r, 0, p, p)
    return rows


def honey(rng, box, size, jog=.5, **_):
    """Irregular honeycomb panel lines, with some edges left out so that plates merge."""
    u0, u1, v0, v1 = box
    a, b = size[0] / 1.5, size[1] / 2
    seams, cells, spots = [], [], {}
    ou, ov = rng.uniform(0, a), rng.uniform(0, b)

    def node(i, j):
        if (i, j) not in spots:
            spots[i, j] = (i * a / 2 + u0 - ou + rng.uniform(-.15, .15) * a, j * b + v0 - ov + rng.uniform(-.18, .18) * b)
        return spots[i, j]
    for col in range(-1, int((u1 - u0 + ou) / (a * 1.5)) + 2):
        for row in range(-1, int((v1 - v0 + ov) / (b * 2)) + 2):
            i, j = col * 3, row * 2 + col % 2
            ring = [node(i + di, j + dj) for di, dj in ((-1, 1), (1, 1), (2, 0), (1, -1))]
            for p, q in zip(ring, ring[1:]):
                clear = [u0 < p_[0] < u1 and v0 < p_[1] < v1 for p_ in (p, q)]
                if any(clear) and rng.random() > .13:
                    seams.append((p, q))
            cu, cv = i * a / 2 + u0 - ou, j * b + v0 - ov
            if u0 + a * .5 < cu < u1 - a * .5 and v0 + b * .5 < cv < v1 - b * .5:
                cells.append((cu - a * .55, cu + a * .55, cv - b * .6, cv + b * .6))
    return seams, cells


def wing(ribs, p=2.4):
    """Limb with ribs parallel to X, from (y, trailing x, leading x, z, top, low) per rib. Returns it and y -> station."""
    path = [((a + b) / 2, y, z) for y, a, b, z, _, _ in ribs]
    guide = Limb({0.: (1, 1, -1, 0, 2, 2), 1.: (1, 1, -1, 0, 2, 2)}, path, side=(1, 0, 0))
    run = [float(guide.run[np.argmin(np.abs(guide.line[:, 1] - r[0]))]) / guide.length for r in ribs]
    run[0], run[-1] = 0., 1.
    limb = Limb({f: ((b - a) / 2, top, -low, 0, p, p) for f, (_, a, b, _, top, low) in zip(run, ribs)}, path, side=(1, 0, 0))
    return limb, lambda y: float(np.interp(y, limb.line[:, 1], limb.run))


class KaturiKit(Kit):
    def __init__(self, seed=7, g=1., tints=("shade", "light"), lines=honey):
        super().__init__(seed, g, tints)
        self.lines = lines
        self.follow, self.cores = True, []

    def hide(self, body, s0, s1, mat, belly=None, inset_=None, split=.5, size=(1.2, .9), h=.014, top=None, low=None, core="under", ends=True, **kw):
        """Whole closed limb: a core, an upper skin and a lower skin that meet at mid height."""
        inset_ = inset_ or .05 * self.g
        if core:
            self.core(body, s0 + .01 * ends, s1 - .01 * ends, inset_, core, step=.34 * self.g)
        c = kw.pop("c", h * .4)
        self.cover(body, s0, s1, -split, split, mat, size, h, c, name="Skin", **(top or {}), **kw)
        if belly is not False:
            self.cover(body, s0, s1, split + .004, 2 - split - .004, belly or mat, size, h, c, name="Belly", **(low or {}), **kw)

    def core(self, body, x0, x1, inset_=.03, *args, **kw):
        part = super().core(body, x0, x1, inset_, *args, **kw)
        self.cores.append((part, body, x0, x1, inset_, args, kw))
        return part

    def finish(self):
        """Sink each core below the deepest flat cell of the skins that wrap it, then finish as usual."""
        for part, body, x0, x1, inset_, args, kw in self.cores:
            sags = [p.style["sag"] for p in self.parts if "sag" in p.style and p.style["body"] is body]
            need = 1.1 * max([max(s[0], s[1] / 2.2 if len(s) > 1 else 0) for s in sags] or [0])
            if need > inset_:
                fresh = super().core(body, x0, x1, need, *args, **kw)
                self.parts.pop()
                part.lods, part.style = fresh.lods, fresh.style
        return super().finish()

    def band(self, body, points, w=.09, h=.04, base=.04, mat="gun", name="Band", c=.01, every=None, **kw):
        return super().band(body, points, w, h, base, mat, name, c, every or .14 * self.g, **kw)

    def shell(self, x0, x1, y, z, ry, rz, mat, p=2.6, nose=.25, tail=.25, **kw):
        """Capsule along X with rounded ends, `nose` and `tail` given as fractions of its length."""
        L = x1 - x0
        rows = {}
        for f, k in ((0., .30), (.3, .78), (.65, .96), (1., 1.)):
            rows[x0 + tail * L * f] = (ry * k, rz * k, -rz * k, 0, p, p)
            rows[x1 - nose * L * f] = (ry * k, rz * k, -rz * k, 0, p, p)
        b = Body(dict(sorted(rows.items())), y=y or 1e-6)
        b.rows[:, 1:4] += z
        self.hide(b, x0, x1, mat, **kw)
        return b

    def bulkhead(self, body, x, face=-1, count=16):
        """Dress the open end of a body: a dark wall with pumps, valves and pipe stubs."""
        half = abs(body.y) < 1e-3
        n = 14 if half else 28
        f = Frame(vec(x, 0 if half else body.middle(x)[1], body.middle(x)[2]), (0, 1, 0), (face, 0, 0))
        ring = [f.local(body.at(x, i / 14, -.06 * self.g)) for i in range(n + half)]
        ring = ccw([(u * .97, v * .97) for u, v in ring])
        self.plate(f, ring, .03 * self.g, .008 * self.g, "gun", "Bulkhead", decals=())
        g = self.g
        small = [(u * .86, v * .86) for u, v in ring]
        self.clutter(f.moved(0, 0, .03 * g), small, count, (.06 * g, .28 * g), (.22 * g, .75 * g), ("gun", "frame", "dark"), .5)

    def stud(self, frame, u, v, r=.09, mat="hull_scarlet", eye=None):
        """Round sensor boss with a dished centre. `eye` lights the centre."""
        f = frame.moved(u, v)
        self.lathe(f.o, f.n, [(-.3 * r, 0), (-.3 * r, 1.25 * r), (.12 * r, 1.25 * r), (.2 * r, 1.05 * r), (.55 * r, r), (.62 * r, .78 * r), (.35 * r, .62 * r), (.35 * r, 0)], mat, "Stud", 24)
        self.lathe(f.at(0, 0, .3 * r), f.n, [(0, 0), (0, .5 * r), (.18 * r, .36 * r), (.26 * r, 0)], eye or "steel", "StudEye", 16)

    def dome(self, frame, u, v, r=.1, color="lamp_amber", mat="gun"):
        """Glowing bubble light in a slim ring."""
        f = frame.moved(u, v)
        self.lathe(f.o, f.n, [(-.3 * r, 0), (-.3 * r, 1.35 * r), (.16 * r, 1.35 * r), (.3 * r, 1.05 * r), (.1 * r, .95 * r), (.1 * r, 0)], mat, "DomeRing", 24)
        self.lathe(f.o, f.n, [(0, 0), (0, .98 * r), (.3 * r, .88 * r), (.55 * r, .6 * r), (.68 * r, .25 * r), (.7 * r, 0)], color, "DomeLight", 20)

    def clamp(self, frame, n=2, gap=.2, r=.07, size=.5, mat="steel"):
        """Short parallel pipe unions laid along u."""
        for i in range(n):
            o = frame.at(-size / 2, (i - (n - 1) / 2) * gap, r * .7)
            self.lathe(o, frame.u, [(0, 0), (0, .8 * r), (.12 * r, r), (size * .30, r), (size * .32, .8 * r), (size * .40, .8 * r), (size * .42, r), (size * .72, r), (size * .74, .82 * r), (size, .7 * r), (size, 0)], mat, "Clamp", 14)

    def jet(self, exit_, r, mat="hull_azure", length=None, petals=10, glow="blue_glow", name=""):
        """Blue-lit drive in a shroud of broad overlapping petals."""
        o, length = vec(exit_), length or 1.5 * r
        self.drive(o, r * .84, min(length, 1.2 * r), 0, glow, ribs=0, n=40, name=name)
        skin = Body({o[0]: (r * .88, r * .88, -r * .88, 0, 2., 2.), o[0] + length * .45: (r, r, -r, 0, 2., 2.), o[0] + length: (r * .93, r * .93, -r * .93, 0, 2., 2.)}, y=o[1])
        skin.rows[:, 1:4] += o[2]
        self.lathe(o + vec(length * .3, 0, 0), (1, 0, 0), [(0, r * .80), (0, r * .90), (length * .7, r * .88), (length * .7, r * .80)], "gun", name + "Sleeve", 36, closed=True)
        self.lathe(o + vec(.42 * r, 0, 0), (1, 0, 0), [(0, 0), (0, .52 * r), (.06 * r, .52 * r), (.06 * r, 0)], glow, name + "Burner", 28)
        for i in range(petals if o[1] else petals // 2):
            a, b = 2 * i / petals, 2 * (i + 1) / petals
            self.sheet(skin, o[0] + (.0 if i % 2 else .03 * r), o[0] + length, a + .010, b - .010, .035 * r, .012 * r, mat, name + "Petal", base=.10 * r, rimline=.07 * r if r > .5 else None, bend=10.,
                       seams=(((o[0] + length * .62, a), (o[0] + length * .62, b)),), decals=())
        self.lathe(o + vec(length * .72, 0, 0), (1, 0, 0), [(0, r * .9), (0, r * 1.03), (.04 * r, r * 1.06), (.13 * r, r * 1.06), (.17 * r, r * 1.03), (.17 * r, r * .9)], mat, name + "Hoop", 40, closed=True)

    def turbine(self, x0, x1, y, z, r, mat="hull_azure", sockets=None):
        """Nacelle with a blue-lit jet, a louvred waist and a fan intake facing forward."""
        ax, o = (1, 0, 0), vec(0, y, z)
        span = x1 - x0
        waist, cowl = x0 + .34 * span, x0 + .50 * span
        self.jet((x0, y, z), r, mat, waist - x0)
        self.lathe(o + vec(waist - .05, 0, 0), ax, [(0, 0), (0, .80 * r), (cowl - waist + .15, .80 * r), (cowl - waist + .15, 0)], "under", "Waist", 36)
        for i in range(26):
            a = (i + .5) * tau / 26
            n = vec(0, cos(a), sin(a))
            self.plate(Frame(o + vec((waist + cowl) / 2, 0, 0) + n * .80 * r, ax, n), rect(0, 0, cowl - waist + .02, .085 * r), .10 * r, .02 * r, "frame", "Fin", base=.04, decals=())
        shell = Body({cowl: (r * .97, r * .97, -r * .97, 0, 2., 2.), cowl + (x1 - cowl) * .45: (r * 1.04, r * 1.04, -r * 1.04, 0, 2., 2.), x1 - .18 * r: (r * .98, r * .98, -r * .98, 0, 2., 2.)}, y=y)
        shell.rows[:, 1:4] += z
        self.core(shell, cowl + .01, x1 - .75 * r, .06 * r, "gun")
        for a, b in ((-.50, .50), (.504, 1.496)):
            self.cover(shell, [(a, cowl), (a + .3, cowl), (a + .36, cowl - .12 * span), (a + .58, cowl - .12 * span), (a + .64, cowl), (b, cowl)], x1 - .2 * r, a, b, mat, (1.0 * r, .8 * r), .018, .007, rimline=.05, base=.06, lines=layout, name="Cowl")
        # Polished intake lip, throat, fan and spinner.
        self.lathe(o + vec(x1 - .2 * r, 0, 0), ax, [(-.6 * r, .80 * r), (-.02 * r, .80 * r), (-.02 * r, 1.0 * r), (.06 * r, .99 * r), (.16 * r, .95 * r), (.2 * r, .90 * r), (.17 * r, .85 * r), (.0, .80 * r)][1:] + [(-.6 * r, .78 * r), (-.6 * r, .80 * r)], "steel", "Lip", 44, closed=True)
        self.lathe(o + vec(x1 - .78 * r, 0, 0), ax, [(0, 0), (0, .80 * r), (.06 * r, .80 * r), (.06 * r, 0)], "under", "Throat", 36)
        for i in range(18):
            a = i * tau / 18
            n = vec(0, cos(a), sin(a))
            f = Frame(o + vec(x1 - .52 * r, 0, 0) + n * .50 * r, n, vec(.8, 0, 0) + np.cross(n, ax) * .6)
            self.plate(f, [(-.30 * r, -.07 * r), (.30 * r, -.10 * r), (.30 * r, .10 * r), (-.30 * r, .07 * r)], .012 * r, .004 * r, "gun", "Blade", base=.012 * r, decals=())
        self.lathe(o + vec(x1 - .72 * r, 0, 0), ax, [(0, 0), (0, .24 * r), (.35 * r, .23 * r), (.6 * r, .13 * r), (.78 * r, .03 * r), (.80 * r, 0)], "steel", "Spinner", 24)
        return shell

    def cannon(self, o, length, r, mat="hull_teal", glow="blue_glow"):
        """Slim barrel: steel stem, jacket with lit slots and a dark bore."""
        o, ax = vec(o), (1, 0, 0)
        self.lathe(o, ax, [(0, 0), (0, r * 1.15), (length * .06, r * 1.15), (length * .08, r * .8), (length * .5, r * .8), (length * .52, 0)], "steel", "Stem", 18)
        self.lathe(o + vec(length * .48, 0, 0), ax, [(0, 0), (0, r * 1.05), (length * .03, r * 1.25), (length * .44, r * 1.25), (length * .47, r * 1.05), (length * .52, r * 1.05), (length * .52, r * .6), (length * .44, r * .55), (length * .44, 0)], mat, "Jacket", 20)
        for a in (0, pi / 2, pi, -pi / 2):
            n = vec(0, cos(a), sin(a))
            self.plate(Frame(o + vec(length * .70, 0, 0) + n * r * 1.25, ax, n), rounded(0, 0, length * .20, r * .5, r * .2), .006, .002, glow if abs(n[2]) < .5 else "black", "Slot", base=.01, decals=())

    def grille(self, frame, u, v, w, h, n=4, color="lamp_amber", mat="hull_gold", across=True):
        """Warm strip lights behind a raised frame."""
        f, g = frame.moved(u, v), self.g
        self.ring(f, rounded(0, 0, w + .10 * g, h + .10 * g, .04 * g), rounded(0, 0, w, h, .025 * g), .06 * g, .015 * g, mat, "GrilleFrame", base=.05 * g, far=True)
        self.plate(f, rounded(0, 0, w + .01, h + .01, .025 * g), .012 * g, .004, "black", "GrilleWell", density=.4)
        for i in range(n):
            t = (i + .5) / n - .5
            a, b = (0, t * h) if across else (t * w, 0)
            self.plate(f.moved(a, b), rect(0, 0, w * .9 if across else w / n * .55, h / n * .55 if across else h * .9), .032 * g, .008 * g, color, "GrilleTube", base=.0, far=i % 2 == 0, decals=())

    def pill(self, frame, u, v, w=.22, h=.10, color="lamp_amber", mat="hull_gold"):
        """Long rounded lamp in a raised bezel."""
        f = frame.moved(u, v)
        r, g = min(w, h) * .48, self.g
        self.ring(f, rounded(0, 0, w + .08 * g, h + .08 * g, r + .035 * g, 3), rounded(0, 0, w, h, r, 3), .045 * g, .012 * g, mat, "PillRing", base=.04 * g, far=False)
        self.plate(f, rounded(0, 0, w + .006, h + .006, r, 3), .03 * g, .010 * g, color, "Pill", decals=())

    def bubble(self, body, x0, x1, t1, frame, tint, sill=None, hoops=(), w=.14, h=.045, decals=()):
        """Glazed canopy laid on a body: dark tub, tinted glass and slim frames along (x, t) paths."""
        self.core(body, x0 + .02, x1 - .02, .03, "black", "Tub")
        self.sheet(body, x0 + .01, x1 - .01, 0, t1, .004, .003, "glass", "Glass", bend=5., tint=tint, decals=decals)
        if sill:
            self.band(body, sill, w, h, .06, frame, "Sill")
        for pts, size in hoops:
            self.band(body, pts, size, h * .65, .02, frame, "Hoop")

    def cluster(self, x, r=.62, wide=.95, mat="hull_ochre", glow="drive_glow"):
        """Three-nozzle engine block in gold castings, feeding forward through steel pipes."""
        ax = (1, 0, 0)
        for y, s, z in ((0, 1., .0), (wide, .82, -.05)):
            o, q = vec(x + (0 if y == 0 else .12), y, z), r * s
            self.drive(o, q * .84, q * 1.1, 0, glow, ribs=0, n=36)
            self.lathe(o + vec(.36 * q, 0, 0), ax, [(0, 0), (0, .50 * q), (.06 * q, .50 * q), (.06 * q, 0)], glow, "Burner", 24)
            self.lathe(o + vec(.12 * q, 0, 0), ax, [(0, .80 * q), (.02, .92 * q), (.55 * q, .98 * q), (.60 * q, .80 * q)], "barrel", "Shroud", 32, closed=True)
            for i in range(16):
                a = (i + .5) * tau / 16
                n = vec(0, cos(a), sin(a))
                self.plate(Frame(o + vec(.36 * q, 0, 0) + n * .95 * q, ax, n), rect(0, 0, .40 * q, .24 * q), .05 * q, .015 * q, "barrel", "Tile", base=.03, far=i % 2 == 0, decals=())
            self.lathe(o + vec(.62 * q, 0, 0), ax, [(0, 0), (0, 1.02 * q), (.10 * q, 1.10 * q), (.75 * q, 1.10 * q), (.80 * q, 1.02 * q), (1.0 * q, 1.02 * q), (1.05 * q, 1.08 * q), (1.5 * q, 1.08 * q), (1.6 * q, .92 * q), (2.4 * q, .88 * q), (2.4 * q, 0)], mat, "Casting", 36)
        # Cast bridge over the three barrels, with a grille and bolted ears.
        x0, x1 = x + .75 * r, x + 2.35 * r
        plan = ccw([(x0, 0), (x1, 0), (x1, .42 * r), (x1 - .35 * r, .55 * r), (x1 - .35 * r, wide * .9), (x1 - .05 * r, wide), (x1 - .05 * r, wide + .5 * r), (x0 + .1 * r, wide + .5 * r), (x0, wide + .3 * r)])
        self.slab(plan, .55 * r, 1.22 * r, .07 * r, mat, size=(1.1, .8), name="Bridge", skip=(len(plan) - 1 if plan[0][1] == 0 and plan[-1][1] == 0 else 0,), lines=layout, busy=.7, h=.016, c=.006)
        f = Frame((x0 + .62 * r, 0, 1.22 * r + .012), ax, (0, 0, 1))
        for i in range(5):
            self.plate(f.moved((i - 2) * .11 * r, 0), rect(0, 0, .055 * r, .42 * r), .03, .008, "frame", "Rib", far=False, decals=(), solo=True)
        for y in (.18 * r, .52 * r, wide + .1 * r):
            self.tube([(x1 - .1 * r, y, .80 * r), (x1 + .45 * r, y, .92 * r), (x1 + 1.0 * r, y * .95, .80 * r), (x1 + 1.35 * r, y * .95, .62 * r)], .095 * r + .02, "frame", "Feed", 12, .2)
            for u in (.12, .95):
                self.lathe((x1 + u * r, y, .88 * r), ax, [(0, 0), (0, .15 * r + .01), (.10 * r, .15 * r + .01), (.10 * r, 0)], "steel", "Union", 14, far=False)

    def stern(self, x0, x1, w, top, mat, deep, accents="hull_coral"):
        """Stepped armour over the engine feed: central ridges, recessed grilles and chamfered side blocks."""
        L = x1 - x0
        self.slab(ccw([(x0 + .1 * L, 0), (x1, 0), (x1, w * .9), (x0 + .25 * L, w * .9), (x0 + .1 * L, w * .5)]), -top * .9, top * .55, .05, "gun", core="under", name="Chassis", skip=(0,), lines=layout, busy=1.2)
        # Side blocks.
        out = ccw([(x0, w * .52), (x0 + .62 * L, w * .46), (x1, w * .46), (x1, w), (x0 + .52 * L, w), (x0 + .42 * L, w * .86), (x0 + .18 * L, w * .86), (x0, w * .66)])
        self.slab(out, -top * .62, top * .66, .13 * top, deep, size=(1.0, .7), name="Side", lines=layout, busy=1.2)
        # Raised centre ridge, split by a grille trough.
        ridge = ccw([(x0 + .10 * L, w * .12), (x0 + .46 * L, w * .12), (x0 + .46 * L, w * .44), (x0 + .16 * L, w * .44), (x0 + .10 * L, w * .34)])
        self.slab(ridge, top * .4, top * 1.02, .11 * top, mat, size=(.9, .6), name="Ridge", lines=layout, busy=1.1)
        block = ccw([(x0 + .60 * L, 0), (x1, 0), (x1, w * .46), (x0 + .60 * L, w * .46)])
        self.slab(block, top * .3, top * .98, .09 * top, mat, size=(.9, .6), name="Block", skip=(0,), lines=layout, busy=1.3)
        for i in range(7):
            x = x0 + (.475 + .017 * i) * L
            self.plate(Frame((x, w * .22, top * .56), (1, 0, 0), (0, 0, 1)), rect(0, 0, .010 * L, w * .44), .16 * top, .01, "frame", "Louvre", far=i % 2 == 0, decals=())
        for i in range(6):
            self.plate(Frame((x0 + (.13 + .045 * i) * L, 0, top * .56), (1, 0, 0), (0, 0, 1)), rect(0, 0, .02 * L, w * .22), .12 * top, .01, "gun", "Trough", far=i % 2 == 0, decals=(), solo=True)
        return dict(side=top * .66 + .014, ridge=top * 1.02 + .014, block=top * .98 + .014)

    def crescent(self, frame, r, w, half=64, mat="hull_grape", n=3):
        """Segmented C-shaped armour plate bowed aft, centred on the frame origin. Built across the mirror plane."""
        g = self.g
        o = frame.moved(r, 0)
        polar = lambda q, a: (-q * cos(radians(a)), q * sin(radians(a)))
        mid = half * .32
        cuts = [mid + (half - mid) * i / (n - 1) for i in range(n)]
        arc = lambda q, a, b, m=4: [polar(q, a + (b - a) * i / m) for i in range(m + 1)]
        cap = lambda q, h: [polar(r + cos(pi * i / 8) * (w / 2 + h), half + degrees(sin(pi * i / 8) * (w / 2 + h) / r)) for i in range(9)]
        for a, b, solo in [(-mid, mid, True)] + [(p, q, False) for p, q in zip(cuts, cuts[1:])]:
            last = b == cuts[-1]
            for grow, h, name, tone in ((.10 * g, .03 * g, "CrescentRim", "gun"), (0., .10 * g, "Crescent", mat)):
                lo, hi = arc(r - w / 2 - grow, a, b), arc(r + w / 2 + grow, a, b)
                poly = ccw(hi + (cap(r, grow)[1:-1] if last else []) + lo[::-1])
                if name == "CrescentRim":
                    self.plate(o, poly, h, h * .3, tone, name, base=.1 * g, far=False, decals=(), solo=solo)
                else:
                    self.plate(o, poly, h, h * .3, tone, name, base=.1 * g, decals=(), solo=solo)
            if not solo:
                for q in (r - w * .32, r + w * .32):
                    self.bolt(o, *polar(q, b - 5), .07 * g, .03 * g, z=.1 * g)
        u, v = polar(r, mid * 1.6)
        self.pod(o.moved(u, v, .1 * g), 0, 0, .5 * g, .3 * g, .03 * g, .01 * g, "gun", .05 * g)

    def bulb(self, x, rx, rz, tip, hull="hull_leaf", band="hull_azure", arm="hull_grape", spots=(), y0=.10, z=0.):
        """Side tank: a panelled sphere with an end drum, held by jointed clamps above, below, fore and aft.

        `tip` is the Y of the clamp points; every other size follows from it and the radii.
        """
        g, Y = self.g, tip
        side = (1, 0, 0)
        prof = ((y0, .86), (.18, .95), (.28, 1.), (.40, .985), (.50, .93), (.60, .84), (.70, .715))
        ball = Limb({(f - y0) / (.70 - y0): (rx * r, rz * r, -rz * r, 0, 2., 2.) for f, r in prof}, [(x, y0 * Y, z), (x, .4 * Y, z), (x, .70 * Y, z)], side=side)
        L = ball.length
        size = (rx * .36, rx * .30)
        self.core(ball, .02, L - .02, .12, step=.4 * g)
        h = .013 * g
        self.cover(ball, 0, L, -.5, .5, hull, size, h, h * .4, name="Tank", lines=layout, busy=1.5, decals=tuple(spots))
        self.cover(ball, 0, L, .504, 1.496, hull, size, h, h * .4, name="TankLow", lines=layout)
        drum = Limb({f: (rx * r, rz * r, -rz * r, 0, 2., 2.) for f, r in ((0., .72), (.06, .765), (.60, .765), (.64, .765), (.80, .69), (1., .60))}, [(x, .675 * Y, z), (x, .845 * Y, z)], side=side)
        D = drum.length
        self.core(drum, .02, D - .02, .1, step=.4 * g)
        for a, b in ((-.5, .5), (.504, 1.496)):
            self.cover(drum, D * .02, D * .62, a, b, band, (rx * .34, 9.), .03 * g, .010 * g, base=.05 * g, name="Drum", lines=layout, busy=1.)
            self.cover(drum, D * .63, D, a, b, band, (rx * .34, 9.), .012 * g, .004 * g, name="DrumEdge", lines=layout, busy=0)
        f = Frame((x, .845 * Y, z), (1, 0, 0), (0, 1, 0))
        self.plate(f, [(rx * .58 * cos(i * tau / 32), rz * .58 * sin(i * tau / 32)) for i in range(32)], .02 * g, .006 * g, "gun", "Hatch", decals=())
        self.ring(f, [(rx * .50 * cos(i * tau / 32), rz * .50 * sin(i * tau / 32)) for i in range(32)], [(rx * .40 * cos(i * tau / 32), rz * .40 * sin(i * tau / 32)) for i in range(32)], .10 * g, .03 * g, band, "HatchRing")
        self.grille(f, 0, 0, rx * .34, rz * .34, 5)
        for i in range(10):  # Saddle clips where drum meets tank.
            t = -.45 + i * .1
            if abs(t) > .08:
                c = ball.frame(L * .955, t, h)
                self.plate(c, rounded(0, 0, .9 * g, .55 * g, .06 * g), .09 * g, .03 * g, "frame", "Clip", decals=())
                for d in (-.16, 0, .16):
                    self.plate(c.moved(d * g * 1.5, 0, .08 * g), rect(0, 0, .09 * g, .4 * g), .05 * g, .012 * g, "gun", "ClipRib", far=False, decals=())
        for t in (-.36, -.2, .22, .38):
            self.pod(ball.frame(L * (.35 + .8 * abs(t)), t, h), 0, 0, .55 * g, .30 * g, .05 * g, .015 * g, "gun", .05 * g)

        def at(f, r, lift, ax):  # Point over the tank in the vertical (ax=2) or horizontal (ax=0) plane.
            rad = np.interp(f, [p for p, _ in prof] + [.74, .80, .845, 1.], [q for _, q in prof] + [.79, .79, .76, .66])
            p = vec(x, f * Y, z)
            p[ax] += r * (rad * (rz if ax == 2 else rx) + lift)
            return p
        w, t = .085 * (rx + rz), .030 * (rx + rz)
        beam = lambda a, b, p=7.: {0.: (a * .92, t * .9, -t, 0, p, p), .04: (a, t, -t, 0, p, p), .96: (b, t, -t, 0, p, p), 1.: (b * .92, t * .9, -t, 0, p, p)}
        for sgn in (1, -1):
            up = (0, 0, sgn)
            for a, b, we in ((.24, .46, 1.), (.53, .88, 1.1)):
                steps = [a + (b - a) * i / 4 for i in range(5)]
                lim = Limb(beam(w * we, w * we), [at(s, sgn, t * 1.35, 2) for s in steps], up=up, side=(1, 0, 0))
                M = lim.length
                self.core(lim, .02, M - .02, .06, step=.5 * g)
                dec = (("hatch", M * .68, 0, M * .34, w * 1.1, .12 * g),) if a < .5 else (("hatch", M * .55, .0, M * .32, w * 1.1, .12 * g), ("slots", M * .14, .0, 4, w * .9, .3 * g))
                self.cover(lim, 0, M, -.5, .5, arm, (w * 2.4, w * 1.6), .016 * g, .006 * g, name="Clamp", lines=layout, busy=.8, decals=dec, bend=13.)
                self.cover(lim, 0, M, .504, 1.496, arm, (w * 2.4, w * 1.6), .016 * g, .006 * g, name="ClampLow", lines=layout, bend=24.)
                for s in (.10, .9):
                    for v in (-.14, .14):
                        self.bolt(lim.frame(M * s, v, .016 * g), 0, 0, .09 * g, .05 * g)
                if a < .5:
                    for s in (.3, .55):
                        self.slab(rect(x + w * 1.25, lim.point(M * s)[1], w * .7, .8 * g), *sorted((lim.point(M * s)[2] - t * .5, lim.point(M * s)[2] + t * .3)), .05 * g, "frame", size=(9, 9), name="Foot", busy=0, lines=layout)
                else:  # Folds over the drum.
                    p, q = at(.865, sgn, t * 1.35, 2), at(.865, sgn, -rz * .42, 2)
                    lo, hi = sorted((p[2], q[2]))
                    self.box((x - w * 1.05, .845 * Y, lo), (x + w * 1.05, .845 * Y + t * 2.2, hi), .05 * g, arm, "Hook")
            hinge = at(.495, sgn, t * 1.2, 2)
            for i in range(5):
                self.lathe(hinge + vec((i - 2.5) * w * .36, 0, 0), (1, 0, 0), [(0, 0), (0, t * 1.35), (w * .26, t * 1.35), (w * .26, 0)], ("frame", "gun")[i % 2], "Knuckle", 24)
            self.lathe(hinge + vec(w * .9, 0, 0), (1, 0, 0), [(0, 0), (0, t * 1.1), (w * .25, t * .95), (w * .28, t * .5), (w * .18, t * .4), (w * .18, 0)], "hull_gold", "Pin", 24)
            # Fore and aft arms hug the equator and end in lit claws.
            for a, b, c0, c1 in ((.26, .53, .9, 1.), (.56, .995, 1.25, .22)):
                steps = [a + (b - a) * i / 4 for i in range(5)]
                pts = [at(s, sgn, t * (1.3 if a < .5 else 1.1 + (s > .8) * .2), 0) for s in steps]
                q = w * .62
                rows = {0.: (t * c0 * .8, q * .9, -q * .9, 0, 6., 6.), .05: (t * c0 * 1.25, q, -q, 0, 6., 6.), .5: (t * 1.25, q, -q, 0, 6., 6.), 1.: (t * c1, q * (1 if c1 > .5 else .45), -q * (1 if c1 > .5 else .45), 0, 6., 6.)}
                lim = Limb(rows, pts, up=(0, 0, 1))
                M = lim.length
                self.hide(lim, 0, M, arm, size=(w * 2., w * 1.3), h=.016 * g, lines=layout, busy=.9, bend=14., top=dict(decals=(("slots", M * .3, 0, 3, t * 1.4, .3 * g),)))
                self.stud(lim.frame(M * (.12 if a > .5 else .85), 0, .016 * g), 0, 0, .16 * g, "frame")
            j = at(.545, sgn, t * 1.2, 0)
            self.lathe(j - vec(0, 0, w * .5), (0, 0, 1), [(0, 0), (0, t * .8), (w, t * .8), (w, 0)], "gun", "Elbow", 20)
            e = at(.995, sgn, t * 1.3, 0)
            self.lathe(e, (0, 1, 0), [(0, 0), (0, .17 * g), (.16 * g, .15 * g), (.24 * g, .06 * g), (.25 * g, 0)], "lamp_red" if sgn > 0 else "lamp_green", "Tip", 16)
            k = at(.34, sgn, t * 2.6, 0)
            self.lathe(k, (sgn, 0, 0), [(0, 0), (0, .17 * g), (.10 * g, .13 * g), (.16 * g, 0)], "lamp_green" if sgn > 0 else "lamp_red", "Tip", 16)
            for i in range(6):
                self.lathe(at(.30 + i * .03, sgn, t * 2.45, 0) - vec(0, 0, w * .4), (0, 0, 1), [(0, 0), (0, t * .28), (w * .8, t * .28), (w * .8, 0)], "gun", "Coil", 12, far=i % 2 == 0)

    def claw(self, path, width, thick, coats=("hull_scarlet", "hull_coral", "hull_magenta"), discs=((.10, 1.), (.50, .75), (.84, .55)), ports=(.13, .46, .80), end=.5, p=4.5):
        """Armoured arm with three painted lanes, a lit machinery track and recessed side drives. t = .5 faces left of the path."""
        g = self.g
        rows = {0.: (width, thick, -thick, 0, p, 4.), .45: (width, thick, -thick, 0, p, 4.), .8: (width * (.45 + end * .6), thick * .9, -thick * .9, 0, p, 4.), 1.: (width * end, thick * .74, -thick * .74, 0, p, 4.)}
        arm = Limb(rows, path)
        L, h = arm.length, .014 * g
        self.core(arm, .02, L - .02, .068 * width, "under", step=.3 * g)
        size = (width * .62, width * .5)
        outer, mid, inner = coats
        a = lambda s, t, lift=h: arm.frame(s, t, lift)
        # Lanes by band, leaving the track open.
        self.cover(arm, 0, L * .82, .215, .5, outer, size, h, h * .4, name="Outer", lines=layout, busy=1.2, decals=(("facet", L * .3, .3, width * .6, width * .3, "maroon"), ("facet", L * .62, .33, width * .6, width * .3, "ruby")))
        self.cover(arm, 0, L * .78, .030, .212, mid, size, h, h * .4, name="Lane", lines=layout, busy=.9, decals=(("facet", L * .25, .12, width * .5, width * .25, "ember"),))
        self.cover(arm, 0, L * .78, -.212, -.030, mid, size, h, h * .4, name="Lane", lines=layout, busy=.9, decals=(("facet", L * .55, -.12, width * .5, width * .25, "ember"),))
        self.cover(arm, 0, L * .82, -.5, -.215, inner, size, h, h * .4, name="Inner", lines=layout, busy=1.2, decals=(("facet", L * .35, -.3, width * .6, width * .3, "grape"), ("slots", L * .22, -.32, 3, width * .2, .35 * g)))
        self.cover(arm, L * .785, L, .030, .5, inner, size, h, h * .4, name="Hand", lines=layout, busy=.8)
        self.cover(arm, L * .785, L, -.5, -.030, inner, size, h, h * .4, name="Hand", lines=layout, busy=.8)
        self.cover(arm, 0, L, .504, 1.496, "hull_maroon", (width * .8, width * .6), h, h * .4, name="Belly", lines=layout, bend=10.)
        for t in (-.213, .213):
            self.band(arm, [(L * .01, t), (L * .80, t)], .16 * g, .035 * g, .03 * g, "hull_coral", "Trim", far=False)
        # Track: kerbs, machinery and beads of light.
        for t in (-.036, .036):
            self.band(arm, [(L * .02, t), (L * .97, t)], .22 * g, .10 * g, .05 * g, mid, "Kerb")
        n = int(L / (.95 * g))
        for i in range(n):
            s = L * (.03 + .93 * i / n)
            if any(abs(s - L * q) < 1.5 * g * r for q, r in discs):
                continue
            if s > L * .52 or i % 4 == 3:
                self.plate(a(s, 0, 0.), rounded(0, 0, .42 * g, .16 * g, .05 * g), .07 * g, .02 * g, "lamp_amber", "Bead", far=i % 2 == 0, decals=())
            elif i % 4 == 1:
                self.dome(a(s, 0, .02 * g), 0, 0, .26 * g, mat="steel")
            else:
                self.pod(a(s, 0, 0.), 0, 0, .7 * g, .42 * g, .09 * g, .03 * g, ("gun", "frame", "gun", "dark")[i % 4], .06 * g)
        for q, r in discs:
            f, R = a(L * q, 0, 0.), 1.15 * g * r
            self.lathe(f.o, f.n, [(-.1 * g, 0), (-.1 * g, R * 1.15), (.14 * g, R * 1.15), (.20 * g, R * 1.05), (.20 * g, R * .78), (.08 * g, R * .72), (.08 * g, 0)], "steel", "Disc", 40)
            self.lathe(f.at(0, 0, .06 * g), f.n, [(0, 0), (0, R * .70), (.06 * g, R * .68), (.06 * g, R * .5), (.0, R * .48), (0, 0)], "gun", "DiscWell", 32)
            self.lathe(f.at(0, 0, .06 * g), f.n, [(0, 0), (0, R * .46), (.10 * g, R * .40), (.18 * g, R * .22), (.20 * g, 0)], "lamp_amber", "DiscLight", 28)
        # Lamps and bosses down the lanes.
        for i in range(8):
            s = L * (.06 + .095 * i)
            self.pill(a(s, -.335), 0, 0, .28 * g, .62 * g, "lamp_amber", "gun")
            if i % 2 == 0:
                self.stud(a(s + .03 * L, .345), 0, 0, .28 * g, "frame")
            else:
                self.pod(a(s + .03 * L, .345), 0, 0, .7 * g, .5 * g, .05 * g, .015 * g, "gun", .06 * g)
        for s, t, c in ((.33, .48, "lamp_green"), (.58, .48, "lamp_red"), (.93, .46, "lamp_green")):
            self.pill(a(L * s, t), 0, 0, .6 * g, .16 * g, c, "gun")
        for i in range(int(L * .5 / (1.5 * g))):  # Works along the inner wall.
            self.pod(a(L * .08 + i * 1.5 * g, -.5), 0, 0, 1.25 * g, (1.2, .8, 1.4)[i % 3] * g, (.16, .30, .22)[i % 3] * g, .05 * g, ("gun", "frame", "dark")[i % 3], .1 * g, far=i % 2 == 0)
        for q in ports:  # Side drives under raised hoods.
            f = a(L * q, .47)
            self.ring(f, rounded(0, 0, 4.4 * g, 2.6 * g, 1.0 * g, 4), rounded(0, 0, 3.5 * g, 1.8 * g, .8 * g, 4), .34 * g, .10 * g, outer, "PortHood", base=.3 * g, far=True)
            self.plate(f, rounded(0, 0, 3.55 * g, 1.85 * g, .8 * g, 4), .05 * g, .01 * g, "black", "PortWell", decals=())
            for i in range(7):
                self.plate(f.moved((i - 3) * .46 * g, 0), rounded(0, 0, .30 * g, 1.6 * g, .08 * g), (.26 - .03 * abs(i - 3)) * g, .05 * g, "hull_teal" if i % 2 else "gun", "PortFin", far=i % 2 == 0, decals=())
        # Muzzle at the tip and a gear face at the root.
        f = Frame(arm.point(L - .02), arm.axes(L)[0], arm.heading(L))
        W, T = width * end, thick * .74
        self.ring(f, rounded(0, 0, W * 1.96, T * 1.96, T * .5, 2), rounded(0, 0, W * 1.4, T * 1.3, T * .35, 2), .3 * g, .1 * g, inner, "Muzzle", base=.3 * g)
        self.plate(f, rounded(0, 0, W * 1.42, T * 1.32, T * .35, 2), .04 * g, .01 * g, "gun", "MuzzleWell", decals=())
        for i in (-1, 0, 1):
            self.lathe(f.at(i * W * .42, 0, 0), f.n, [(0, 0), (0, T * .30), (.25 * g, T * .30), (.25 * g, T * .2), (.1 * g, T * .16), (.1 * g, 0)], "frame", "Barrel", 24)
        f = Frame(arm.point(.02), arm.axes(0)[0], -arm.heading(0))
        self.ring(f, rounded(0, 0, width * 1.94, thick * 1.94, thick * .4, 2), rounded(0, 0, width * 1.5, thick * 1.4, thick * .3, 2), .15 * g, .05 * g, outer, "Root", base=.3 * g)
        return arm

    def notched(self, x0, x1, wide, top, low, ys, r, deep, mat="hull_ember"):
        """Stern block with round bays cut from its aft edge for the drives at `ys`."""
        g = self.g
        pts = [(x1, wide * .86), (x0 + deep * .5, wide), (x0, wide)]
        for y in sorted(ys, reverse=True):
            arc = [(x0 + deep * sin(pi * i / 6) ** .7, y + r * cos(pi * i / 6)) for i in range(7)]
            if y < r:  # Bay on the centreline keeps its port half.
                arc = [(x0 + deep * sin(pi * i / 6) ** .7, r * cos(pi * i / 6)) for i in range(4)]
            arc[0] = (x0, arc[0][1])
            pts += arc
        if min(ys) > r:
            pts.append((x0, 0))
        plan = ccw(pts + [(x1, 0)])
        skip = lambda q: tuple(i for i in range(len(q)) if abs(q[i][1]) < 1e-6 and abs(q[(i + 1) % len(q)][1]) < 1e-6)
        kw = dict(size=(2.2 * g, 1.6 * g), h=.014 * g, c=.005 * g, lines=layout)
        # The roof carries the bays; a plain keel plate closes the hull below the drives.
        self.slab(plan, top - (top - low) * .36, top, .14 * g, mat, under="hull_maroon", name="Stern", skip=skip(plan), busy=1.4, **kw)
        keel = ccw([(x1, 0), (x1, wide * .86), (x0 + deep * .5, wide), (x0 + deep * .25, wide), (x0 + deep * .25, 0)])
        self.slab(keel, low, low + (top - low) * .17, .22 * g, mat, name="Keel", skip=skip(keel), busy=1., **kw)
