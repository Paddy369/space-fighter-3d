"""Syrrith additions to the hard-surface kit: thin grown blades, flowing seams, burning hearts, thorns and slit drives.

Syrrith hulls keep the thin engraved skins of the other fleets, but nothing in them is a box, a can or a pod.
Everything is a pointed blade with a sharp edge and a hollow underside, or a fluted stem.
"""

from math import cos, pi, sin, tau

import numpy as np

from hardsurface import HIDDEN, Frame, Shape, ccw, unit, vec
from katuri_kit import KaturiKit, Limb


def cross(a, b):
    return np.array((a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]))


def profile(rows):
    """Monotone cubic through (fraction, value) rows. A plain number stays constant."""
    if np.isscalar(rows):
        return lambda f: float(rows)
    x, y = (np.array([r[i] for r in rows], dtype=float) for i in (0, 1))
    if len(x) < 3:
        return lambda f: float(np.interp(f, x, y))
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.concatenate([d[:1], np.zeros(len(x) - 2), d[-1:]])
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def at(f):
        i = int(np.clip(np.searchsorted(x, f) - 1, 0, len(h) - 1))
        t = float(np.clip((f - x[i]) / h[i], 0, 1))
        return float((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return at


class Blade(Limb):
    """Sharp-edged leaf along a path: t = 0 is the crown, .5 the left edge, 1 the underside, 1.5 (or -.5) the right edge.

    `width` is the half width and `thick` the crown height. `bow` droops both edges by that share of the width, which
    hollows the underside. `roll` turns the section in degrees (positive lifts the left edge), `skew` moves the crown
    towards the left edge. All of them take a number or (fraction, value) rows. `up` may be [(fraction, vector), ...].
    """

    def __init__(self, path, width, thick, bow=.25, roll=0., skew=0., up=(0, 0, 1), belly=.35, sharp=1.4, stations=28):
        w, h, b, r, k = map(profile, (width, thick, bow, roll, skew))
        turning = np.ndim(up[0]) > 0 or isinstance(up[0], (tuple, list))
        self.ups = [(f, unit(u)) for f, u in up] if turning else None
        self.places = {}
        fs = np.linspace(0, 1, stations)
        super().__init__({f: (w(f), h(f), -belly * h(f), 0., sharp, sharp, 0., b(f), r(f), k(f)) for f in fs}, path, up=self.ups[0][1] if turning else up)

    def place(self, s):
        """Cached path point, axes and crown values. Skins ask for the same stations many times."""
        s = round(float(s), 6)
        if s not in self.places:
            keys = self.keys(s)
            self.places[s] = self.point(s), *self.axes(s), float(keys[0]), cos(np.radians(keys[8])), sin(np.radians(keys[8])), float(keys[9])
        return self.places[s]

    def axes(self, s):
        up = self.up
        if self.ups:
            f = s / self.length
            up = unit([np.interp(f, [q[0] for q in self.ups], [q[1][i] for q in self.ups]) for i in range(3)])
        side = unit(cross(up, self.heading(s)))
        return side, unit(cross(self.heading(s), side))

    def section(self, x):
        key = round(float(x), 5)
        if key not in self.cache:
            w, top, low, _, p, _, _, bow, *_ = self.keys(x)
            a = np.linspace(0, pi, 181)
            c, s = np.cos(a), np.sin(a)
            y = w * np.abs(s) ** (2 / p)
            z = np.where(c >= 0, top, low) * np.abs(c) ** (2 / p) - bow * w * (y / w) ** 2
            y[0] = y[-1] = 0.
            run = np.concatenate(([0.], np.cumsum(np.hypot(np.diff(y), np.diff(z)))))
            whole = run[-1]
            # The sharp edge always sits at t = .5, also when one face is hollow.
            run = np.concatenate((run[:91] / run[90] * .5, .5 + (run[91:] - run[90]) / (whole - run[90]) * .5))
            self.cache[key] = (y, z, run, whole)
        return self.cache[key]

    def on(self, s, t):
        y, z, run, _ = self.section(s)
        origin, side, up, w, c, q, skew = self.place(s)
        k = t % 2.
        sign = 1. if k <= 1. else -1.
        k = k if k <= 1. else 2. - k
        v, h = sign * np.interp(k, run, y), np.interp(k, run, z)
        v += skew * w * (1 - (v / w) ** 2)
        return origin + side * (v * c - h * q) + up * (v * q + h * c)

    def middle(self, s):
        return (self.on(s, 0.) + self.on(s, 1.)) / 2

    def normal(self, s, t):
        d = self.length * .004
        along = self.on(min(s + d, self.length), t) - self.on(max(s - d, 0.), t)
        return unit(cross(along, self.on(s, t + .012) - self.on(s, t - .012)))

    def at(self, s, t, h=0.):
        """Above the surface `h` follows the normal. Below it the point stays inside the blade, however thin."""
        if h >= 0:
            return self.on(s, t) + (self.normal(s, t) * h if h else 0.)
        k = (t + .5) % 2. - .5
        mid = 0. if k <= .5 else 1.
        k = mid + (k - mid) * (1 - min(.35, -h / self.place(s)[3]))
        p = self.on(s, k)
        q = self.on(s, 1. - k) - p
        return p + q * min(.42, -h / max(np.linalg.norm(q), 1e-6))

    def near(self, x, t, h=0.):
        """Point at t where the axis passes station x along the ship, for struts between blades."""
        m = min(np.linspace(0, self.length, 200), key=lambda m: abs((self.at(m, .5) + self.at(m, -.5))[0] / 2 - x))
        return self.at(m, t, h)

    def f(self, share, t, h=0.):
        """Work frame at a fraction of the length: u runs to the tip, n points out."""
        return self.frame(share * self.length, t, h)


def flow(rng, span, t0, t1, girth, size, wander=.10):
    """Panel lines that run from root to tip, joined by shallow growth arcs.

    Returns what the painter needs to tone each cell: lanes in t, their wander and the joints of every lane.
    """
    x0, x1 = span
    n = max(1, int(round((t1 - t0) * girth / size[1])))
    wide = (t1 - t0) / n
    lanes = [t0 + wide * (i + rng.uniform(-.16, .16)) for i in range(1, n)]
    joints = []
    for i in range(n):
        x, row = x0 + size[0] * rng.uniform(.25, 1.), []
        while x < x1 - size[0] * .3:
            row.append(x)
            x += size[0] * rng.uniform(.6, 1.5)
        joints.append(row)
    return dict(span=(x0, x1), t=(t0, t1), lanes=lanes, joints=joints, arc=min(size[0] * .22, wide * girth * .55), wave=(wide * wander, tau / max(x1 - x0, 1e-6) * rng.uniform(.5, 1.1), rng.uniform(0, tau)))


def flow_lines(net):
    """Polylines and clear cells (x0, x1, t0, t1) of a `flow` net."""
    (x0, x1), (t0, t1), (amp, k, phase) = net["span"], net["t"], net["wave"]
    bend = lambda x: amp * sin(k * x + phase)
    edges = [t0] + net["lanes"] + [t1]
    wave = lambda i, x: edges[i] + (bend(x) if 0 < i < len(edges) - 1 else 0.)
    m = 16
    lines = [tuple((x0 + (x1 - x0) * j / m, wave(i, x0 + (x1 - x0) * j / m)) for j in range(m + 1)) for i in range(1, len(edges) - 1)]
    cells = []
    for i, row in enumerate(net["joints"]):
        for x in row:
            lines.append(tuple((x + net["arc"] * (1 - (2 * q - 1) ** 2), wave(i, x) * (1 - q) + wave(i + 1, x) * q) for q in (0, .1, .22, .36, .5, .64, .78, .9, 1)))
        for a, b in zip([x0] + row, row + [x1]):
            m_ = (a + b) / 2
            cells.append((a + net["arc"], b, wave(i, m_), wave(i + 1, m_)))
    return lines, cells


def almond(w, h, n=7):
    """Pointed lens outline, w long and h high."""
    us = [-cos(pi * i / n) for i in range(n + 1)]
    return ccw([(u * w / 2, -(1 - u * u) * h / 2) for u in us] + [(u * w / 2, (1 - u * u) * h / 2) for u in us[-2:0:-1]])


class SyrrithKit(KaturiKit):
    def __init__(self, seed=7, g=1.):
        super().__init__(seed, g)
        self.follow = True

    # -- Skins -------------------------------------------------------------
    def cover(self, body, rear, front, t0, t1, mat="hull_emerald", size=(1.5, .42), h=.012, c=.005, name="Skin", decals=(), busy=1., **kw):
        """Curved skin with flowing seams, pores and a few gills instead of bolted panels."""
        g = self.g
        ends = [float(e) if np.isscalar(e) else pick(p[1] for p in e) for e, pick in ((rear, min), (front, max))]
        girth = float(np.mean([body.girth(x) for x in np.linspace(*ends, 7)]))
        net = flow(self.rng, ends, t0, t1, girth, size)
        lines, cells = flow_lines(net)
        marks = []
        for a, b, lo, hi in cells:
            w, v = b - a, (hi - lo) * body.girth((a + b) / 2)
            if w < .5 * g or v < .12 * g:
                continue
            roll, x, t = self.rng.random() / max(busy, 1e-3), a + w * self.rng.uniform(.3, .7), lo + (hi - lo) * self.rng.uniform(.35, .65)
            if roll < .20:
                marks.append(("pores", x, t, self.rng.choice((4, 5, 6, 7)), min(w * .5, .55 * g), .020 * g))
            elif roll < .34:
                marks.append(("gills", x, t, self.rng.choice((4, 5, 6)), min(w * .4, .32 * g), min(v * .5, .13 * g)))
            elif roll < .41:
                marks.append(("gland", x, t, .085 * g, .030 * g))
        return self.sheet(body, rear, front, t0, t1, h, c, mat, name, seams=tuple(lines), decals=tuple(marks) + tuple(decals), flow=net, organic=True, **{"bend": 6., **kw})

    def panel(self, frame, poly, mat="hull_emerald", *args, **kw):
        return super().panel(frame, poly, mat, *args, **{"busy": 0., "seams": (), "organic": True, **kw})

    def blade(self, path, width, thick, mat="hull_emerald", under="hull_night", edge="hull_ivory", edges=(True, True), rim=.055, tip=None,
              size=(1.6, .42), h=None, ridge=None, ribs=0, busy=1., decals=(), name="Blade", low=True, solo=False, density=1., bend=6., **shape):
        """A finished blade: crown skin, hollow underside and two sharp edge strips. Returns its `Blade` body.

        `edges` picks the (left, right) strips: True for `edge`, a finish name, or False for a bare sharp edge. `rim` is
        their width in t. `tip=(fraction, finish)` paints the point. `ridge` adds a raised midrib in that finish and
        `ribs` dark hoops under the hollow side. `decals` use (fraction of length, t). `bend` is the turn per facet in
        degrees: raise it to 9 to 13 on small or repeated blades. Other keywords shape the `Blade`.
        """
        g, b = self.g, Blade(path, width, thick, **shape)
        h, L = h or .012 * g, b.length
        style = dict(solo=True) if solo else {}
        left, right = (edge if e is True else e for e in edges)
        a0, a1 = rim if right else .003, rim if left else .003
        # Crown and belly may change finish towards the tip, along a pointed joint.
        cuts = [(0., L, mat, under)]
        if tip:
            j, reach = tip[0] * L, min(.06 * L, 1.2 * b.keys(tip[0] * L)[0])
            joint = lambda lo, hi, mid, gap: [(t, j + reach * (1 - (2 * (t - mid)) ** 2) + gap) for t in np.linspace(lo, hi, 7)]
            cuts = [(0., True, mat, under), (False, L, tip[1], tip[1])]
        for s0, s1, top, low_ in cuts:
            for lo, hi, mid, coat, label in ((-.5 + a0, .5 - a1, 0., top, "Skin"), (.5 + a1, 1.5 - a0, 1., low_, "Belly")):
                if label == "Belly" and not low:
                    continue
                own = tuple((d[0], d[1] * L, *d[2:]) for d in decals if label == "Skin" and (s0 is not False) == (not tip or d[1] < tip[0]))
                self.cover(b, joint(lo, hi, mid, .004 * g) if s0 is False else s0, joint(lo, hi, mid, 0.) if s1 is True else s1, lo, hi, coat, size if label == "Skin" else (size[0] * 1.3, size[1] * 1.4), h, h * .4,
                           name=name + label, busy=busy if label == "Skin" else busy * .4, decals=own, base=.04 * g, density=density * (1. if label == "Skin" else .6), bend=bend, **style)
        gap = .0035
        for coat, lo, hi in ((left, .5 - a1 + gap, .5 + a1 - gap), (right, 1.5 - a0 + gap, 1.5 + a0 - gap)):
            if coat:
                self.keen(b, lo, hi, coat, h * 1.5, name + "Edge", density=density * .8, **style)
        for s0, s1 in ((.004, .05), (.996, .95)):  # Dark plugs close the cut ends.
            if b.keys(s0 * L)[0] > .03 * g:
                self.sleeve([[b.at(s * L, 2 * i / 20 - .5 + .0, -.4 * h) for i in range(20)] for s in (s0, s1)], "rib_dark", name + "Plug", density=.5, **style)
        if ridge:
            fs = np.linspace(.02, .97, 12)
            self.stem([b.at(f * L, 0., h * .6) for f in fs], [(0, .004 * g), (.15, .030 * g), (.7, .020 * g), (1, .004 * g)], ridge, name + "Ridge", n=8, flat=.7, up=b.normal(L * .5, 0.), **style)
        for i in range(ribs):
            s, r = L * (.12 + .68 * (i + .5) / ribs), .026 * g
            self.stem([b.at(s + L * .018 * (1 - abs(q)), 1 + .40 * q, r * .4) for q in np.linspace(-1, 1, 9)], [(0, r * .3), (.5, r), (1, r * .3)], "rib", name + "Rib", n=6, steps=10, up=b.normal(s, 1.), **style)
        return b

    def keen(self, body, t0, t1, mat="hull_ivory", h=.018, name="Edge", s0=0., s1=None, limit=4.5, density=.8, **style):
        """Slim strip folded over the sharp edge of a blade, smooth along its length and crisp across it."""
        s1, tm = s1 or body.length, (t0 + t1) / 2
        mid, d = (s0 + s1) / 2, (t1 - t0) / 2
        line = np.array([body.on(x, tm) for x in np.linspace(s0, s1, 61)])
        way = np.diff(line, axis=0)
        way /= np.linalg.norm(way, axis=1)[:, None]
        turn = np.concatenate([[0.], np.cumsum(np.degrees(np.arccos(np.clip((way[1:] * way[:-1]).sum(1), -1, 1))) + .25), [0.]])
        turn[-1] = turn[-2] + .25
        girth = float(np.mean([body.girth(x) for x in np.linspace(s0, s1, 7)]))
        base = .04 * self.g

        def build(limit, across):
            n, s = max(4, int(np.ceil(turn[-1] / limit))), Shape()
            xs = np.interp(np.linspace(0, turn[-1], n + 1), turn, np.linspace(s0, s1, 61))
            lanes = [(tm + d * q, h * (1 if abs(q) < 1 else .6)) for q in across] + [(tm + d * .8, -base), (tm - d * .8, -base)]
            k = len(lanes)
            for x in xs:
                s.verts += [body.at(x, t, lift) for t, lift in lanes]
            uv = lambda i, j: (xs[i] - mid, (lanes[j][0] - tm) * girth)
            for i in range(n):
                for j in range(k):
                    m = (j + 1) % k
                    spot = ((i, j), (i, m), (i + 1, m), (i + 1, j))
                    seen = j < k - 3
                    s.face([a * k + b for a, b in spot], [uv(*q) for q in spot] if seen else ((0, 0), (1, 0), (1, 1), (0, 1)), 0 if seen else HIDDEN, seen)
            disc = [(cos(j * tau / k), sin(j * tau / k)) for j in range(k)]
            s.face(range(k), disc, HIDDEN)
            s.face([n * k + j for j in range(k)][::-1], disc, HIDDEN)
            s.orient()
            return s
        ends = [((x, t0), (x, t1)) for x in (s0, s1)]
        return self.add(name, mat, [build(limit, (-1, -.45, 0, .45, 1)), build(limit * 2.4, (-1, 0, 1))], kind="sheet", frame=body.frame(mid, tm), outline=[(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], height=h, chamfer=0.,
                        density=density, style={**style, "organic": True, "body": body, "origin": (mid, tm, girth), "rim": ends})

    def scale(self, body, f0, f1, t0, t1, mat="hull_jade", lift=.03, h=.016, reach=.35, size=(1.2, .4), name="Scale", rear=0., n=7, **kw):
        """Pointed plate floating `lift` above a blade with an open shadow gap. `reach` is the share of its length taken by the point."""
        L, g, mid = body.length, self.g, (t0 + t1) / 2
        arch = lambda a, k: [(t, (a + k * (1 - abs(2 * (t - mid) / (t1 - t0)) ** 1.6)) * L) for t in np.linspace(t0, t1, n)]
        span = f1 - f0
        kw = {"busy": .5, **kw}
        return self.cover(body, arch(f0, span * rear), arch(f1 - span * reach, span * reach), t0, t1, mat, size, (lift + h) * g, .006 * g, name=name, base=-lift * g, **kw)

    # -- Stems -------------------------------------------------------------
    def stem(self, path, r, mat="rib", name="Stem", n=10, flutes=0, depth=.3, twist=0., flat=1., steps=None, up=(0, 0, 1), density=.8, far=True, **style):
        """Tapered stem along a path. `r` is a radius or (fraction, radius) rows. `flutes` cuts sharp ridges, `flat` squashes it."""
        pts = [vec(p) for p in path]
        rail = Limb({0.: (1, 1, -1, 0, 2, 2), 1.: (1, 1, -1, 0, 2, 2)}, pts, up=up)
        L, size = rail.length, profile(r)
        if abs(rail.heading(L / 2) @ rail.up) > .95:
            rail.up = vec(1, 0, 0) if abs(rail.heading(L / 2)[0]) < .9 else vec(0, 1, 0)
        turn = sum(np.degrees(np.arccos(np.clip(rail.heading(a * L) @ rail.heading(b * L), -1, 1))) for a, b in zip(np.linspace(0, .95, 20), np.linspace(.05, 1, 20)))
        steps = steps or max(8, int(turn / 8) + 2, int(abs(twist) * 18))
        big = max(size(f) for f in np.linspace(0, 1, 21))

        def build(n, steps):
            s, rows, run = Shape(), [], 0.
            fs = (1 - np.cos(np.linspace(0, pi, steps + 1))) / 2 * .5 + np.linspace(0, 1, steps + 1) * .5
            for f in fs:
                p, (side, top), q = rail.point(f * L), rail.axes(f * L), max(size(f), .002 * self.g)
                rows.append([len(s.verts) + j for j in range(n)])
                for j in range(n):
                    a = j * tau / n + .0
                    k = 1 - depth * abs(sin(a * flutes / 2)) if flutes else 1.
                    c = a + twist * tau * f
                    s.verts.append(p + side * (cos(c) * q * k) + top * (sin(c) * q * k * flat))
            for i in range(steps):
                d = (fs[i + 1] - fs[i]) * L
                for j in range(n):
                    u0, u1, m = j * tau / n * big * .8, (j + 1) * tau / n * big * .8, (j + 1) % n
                    s.face((rows[i][j], rows[i][m], rows[i + 1][m], rows[i + 1][j]), ((u0, run), (u1, run), (u1, run + d), (u0, run + d)), 0, True)
                run += d
            ring = [(cos(j * tau / n), sin(j * tau / n)) for j in range(n)]
            s.face(rows[0][::-1], ring, HIDDEN)
            s.face(rows[-1], ring, HIDDEN)
            s.orient()
            return s
        if flutes:
            n = flutes * 4
        if all(abs(p[1]) < 1e-6 for p in pts):
            style["solo"] = True
        return self.add(name, mat, [build(n, steps), build(flutes * 2 if flutes else max(4, n // 2), max(4, steps // 2)) if far else None], kind="stem", density=density, style=style)

    def strut(self, p, q, r, sag=(0, 0, 0), mat="rib", name="Strut", **kw):
        """Dark fluted rib between two hull points, waisted in the middle and bent by `sag`."""
        p, q = vec(p), vec(q)
        return self.stem([p, (p + q) / 2 + vec(sag), q], [(0, r * 1.5), (.25, r), (.75, r * .9), (1, r * 1.5)], mat, name, **{"flutes": 4, **kw})

    def heart(self, a, b, r, cage=7, swell=1.42, glow="heart_glow", rib="rib", twist=.55, solo=None):
        """Burning twisted seed between two points, hung in a cage of thin ribs that meet beyond both ends."""
        a, b = vec(a), vec(b)
        ax, span = unit(b - a), np.linalg.norm(b - a)
        on_axis = abs(a[1]) < 1e-6 and abs(b[1]) < 1e-6
        self.stem([a, b], [(0, .02 * r), (.14, .55 * r), (.36, r), (.62, .80 * r), (.86, .34 * r), (1, .02 * r)], glow, "Heart", flutes=6, depth=.24, twist=twist, steps=26, heart=r, density=1.2, **(dict(solo=True) if solo else {}))
        side = unit(np.cross((0, 0, 1), ax) if abs(ax[2]) < .9 else np.cross((1, 0, 0), ax))
        up = np.cross(ax, side)
        for i in range(cage):
            k = pi / 2 + tau * i / cage
            d = side * cos(k) + up * sin(k)
            centre = abs(d[1]) < 1e-6
            if on_axis and not solo and d[1] < -1e-6:
                continue  # The mirror supplies this rib.
            at = lambda f, q: a + ax * (span * f) + d * (r * q)
            self.stem([at(-.16, .05), at(.02, .78), at(.20, swell * .96), at(.40, swell), at(.66, swell * .86), at(.92, .62), at(1.16, .05)],
                      [(0, .03 * r), (.3, .085 * r), (.6, .07 * r), (1, .03 * r)], rib, "Cage", n=6, steps=14, up=d, **(dict(solo=True) if solo or (on_axis and centre) else {}))
        for f, q in ((-.10, .30), (1.08, .26)):  # Knuckles where the ribs gather.
            self.stem([a + ax * span * (f - .07), a + ax * span * (f + .07)], [(0, .1 * r), (.5, q * r), (1, .1 * r)], rib, "Knuckle", flutes=5, steps=8, **(dict(solo=True) if solo else {}))

    def thorn(self, root, tip, r, glow="spring_glow", mat="rib_dark", collar="hull_ivory", flutes=5, **style):
        """Fluted weapon spine. Its crystal ends at `tip`, the place for the weapon socket."""
        root, tip = vec(root), vec(tip)
        d, L = unit(tip - root), np.linalg.norm(tip - root)
        self.stem([root, tip - d * 1.5 * r], [(0, r * .7), (.12, r), (.5, r * .72), (1, r * .34)], mat, "Thorn", flutes=flutes, depth=.34, twist=.22, **style)
        self.stem([tip - d * 2.3 * r, tip], [(0, .1 * r), (.35, .52 * r), (1, .02 * r)], glow, "Crystal", flutes=4, depth=.12, steps=5, **style)
        # Sepals clasp the root and the crystal.
        up = (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)
        side = unit(np.cross(up, d))
        top = np.cross(d, side)
        for s0, s1, k, n in ((.02, .30, 1.15, 5), (1 - 4.2 * r / L, 1 - 1.3 * r / L, .62, 3)):
            for i in range(n):
                a = pi / 2 + tau * i / n
                out = side * cos(a) + top * sin(a)
                if abs(root[1]) < 1e-6 and abs(tip[1]) < 1e-6 and not style.get("solo") and out[1] < -1e-6:
                    continue
                own = dict(style, solo=True) if abs(root[1]) < 1e-6 and abs(out[1]) < 1e-6 else style
                f = [root + d * L * (s0 + (s1 - s0) * q) + out * r * k * b for q, b in ((0, .70), (.35, 1.05), (1, .78))]
                self.stem(f, [(0, .12 * r), (.35, .42 * r * k), (1, .02 * r)], collar, "Sepal", n=8, flat=.28, steps=7, up=out, **own)

    # -- Drives and lights -------------------------------------------------
    def slit(self, exit_, w, h, depth=None, roll=0., mat="rib", lip="hull_bone", glow="spring_glow", vanes=5, sheath=None, name="Drive", **style):
        """Flat glowing drive between blade roots, facing -X. `exit_` is the centre of the mouth, w by h its full size.

        `sheath` lays pointed blades of that finish over and under its mantle.
        """
        o, g = vec(exit_), self.g
        depth = depth or 1.8 * h + .25 * w
        c, q = cos(np.radians(roll)), sin(np.radians(roll))
        solo = dict(style, solo=True) if abs(o[1]) < 1e-6 else style

        def ring(x, a, b, n=32):
            out = []
            for i in range(n):
                k = tau * i / n
                y, z = a / 2 * cos(k), b / 2 * np.sign(sin(k)) * abs(sin(k)) ** 1.25
                out.append(o + vec(x, y * c - z * q, y * q + z * c))
            return out
        rows = [(depth, .55, .5), (depth * .75, .92, 1.1), (depth * .30, 1.10, 1.5), (.05 * h, 1.08, 1.4), (0, 1.04, 1.2), (.06 * h, .97, .92), (depth * .45, .84, .66), (depth * .6, .78, .5)]
        self.sleeve([ring(x, w * a, h * b) for x, a, b in rows], mat, name + "Lip", **solo)
        self.sleeve([ring(x, w * a, h * b) for x, a, b in ((depth * .30, .90, .74), (depth * .30, .60, .45), (depth * .18, .40, .16), (depth * .12, .1, .05))][::-1], glow, name + "Fire", **solo)
        if sheath:
            own = {"edges": (False, False), "size": (1.1 * w, .4 * w), "busy": .3, "bow": .25, "bend": 13., **solo}
            for sign in (1, -1):
                lift = lambda x, z, v=0.: o + vec(x, -sign * z * h * q + v * w * c, sign * z * h * c + v * w * q)
                for v in (-.30, 0., .30):
                    if abs(o[1]) < 1e-6 and v < 0:
                        continue
                    wide, far = (.30, 1.) if v == 0 else (.20, .78)
                    one = own if v == 0 or abs(o[1]) > 1e-6 else {**own, "solo": False}
                    self.blade([lift(depth * 1.55 * far, .30, v * .5), lift(depth * .8, 1.15 - abs(v) * .9, v * .95), lift(-.3 * h * far, 1.55 - abs(v) * 1.3, v * 1.15)], [(0, .02 * w), (.45, wide * w), (.8, wide * .62 * w), (1, .012 * g)],
                               [(0, .05 * h), (.5, .24 * h), (1, .012 * g)], sheath if v == 0 else "hull_myrtle", low=False, tip=(.80, "hull_ivory") if v == 0 else None, up=(0, -sign * q, sign * c), name=name + "Sheath", density=.8, **one)
        for i in range(vanes):  # Dark vanes split the fire.
            v = (i - (vanes - 1) / 2) / vanes
            if abs(o[1]) < 1e-6 and v < 0:
                continue  # The mirror supplies this vane.
            y, t = v * w * .92, h * .46 * (1 - (2 * v) ** 2) ** .6
            p = [o + vec(depth * .10, y * c - z * q, y * q + z * c) for z in (-t, t)]
            self.stem(p, [(0, .05 * h), (.5, .035 * h), (1, .05 * h)], "rib_dark", name + "Vane", n=4, flat=3., steps=4, up=(0, 1, 0), far=False, **style)
        if lip:
            self.sleeve([ring(x, w * a, h * b) for x, a, b in ((.30 * h, 1.15, 1.62), (.26 * h, 1.24, 2.0), (-.02 * h, 1.14, 1.55), (-.05 * h, 1.07, 1.28), (.02 * h, 1.05, 1.22))], lip, name + "Rim", closed=True, **solo)

    def sleeve(self, rows, mat, name="Sleeve", closed=False, density=.8, **style):
        """Smooth skin over matching rings, capped at both ends or joined end to start."""
        def build(rows):
            n, s = len(rows[0]), Shape()
            s.verts = [vec(p) for row in rows for p in row]
            around = max(sum(np.linalg.norm(a - b) for a, b in zip(row, row[1:] + row[:1])) for row in rows)
            run = 0.
            for r in range(len(rows) if closed else len(rows) - 1):
                k = (r + 1) % len(rows)
                d = float(np.mean([np.linalg.norm(a - b) for a, b in zip(rows[r], rows[k])]))
                for j in range(n):
                    m = (j + 1) % n
                    s.face((r * n + j, r * n + m, k * n + m, k * n + j), ((around * j / n, run), (around * (j + 1) / n, run), (around * (j + 1) / n, run + d), (around * j / n, run + d)), 0, True)
                run += d
            if not closed:
                disc = [(cos(j * tau / n), sin(j * tau / n)) for j in range(n)]
                s.face([j for j in range(n)][::-1], disc, HIDDEN)
                s.face([(len(rows) - 1) * n + j for j in range(n)], disc, HIDDEN)
            s.orient()
            return s
        return self.add(name, mat, [build(rows), build([row[::3] if len(row) % 3 == 0 else row[::2] for row in rows])], kind="sleeve", density=density, style=style)

    def eye(self, frame, w=.5, h=.16, lid="hull_ivory", tilt=.0, **style):
        """Slim lidded slit eye of pale green glass. Put the frame on the hull with u along the slit."""
        f = Frame(frame.o, frame.u * cos(tilt) + frame.v * sin(tilt), frame.n)
        self.plate(f, almond(w * 1.28, h * 1.7), .10 * h, .03 * h, "rib_dark", "EyeWell", base=.5 * h, decals=(), **style)
        self.plate(f, almond(w, h), .20 * h, .07 * h, "spring_eye", "Eye", base=.1 * h, decals=(), **style)
        for s in (1, -1):
            pts = [(u * w * .62, s * (1 - u * u) * h * .40) for u in np.linspace(-1, 1, 9)]
            self.stem([f.at(a, b, .20 * h) for a, b in pts], [(0, .03 * h), (.5, .24 * h if s > 0 else .15 * h), (1, .03 * h)], lid, "Lid", n=8, flat=.8, steps=10, up=f.n, **style)

    def seed(self, frame, u=0., v=0., w=.16, h=.06, color="spring_glow", mat="rib_dark", **style):
        """Small almond light in a dark socket, long along u."""
        f = frame.moved(u, v)
        self.plate(f, almond(w * 1.5, h * 2.0, 5), .12 * h, .05 * h, mat, "SeedWell", base=.3 * h, decals=(), **style)
        self.plate(f, almond(w, h, 5), .34 * h, .14 * h, color, "Seed", base=0., decals=(), far=w > .12 * self.g, **style)

    def seeds(self, body, f0, f1, t, n=5, w=.14, h=.05, **kw):
        """Row of seed lights along a blade, fading in size towards its tip."""
        for i in range(n):
            q = 1 - .45 * i / max(1, n - 1)
            self.seed(body.f(f0 + (f1 - f0) * i / max(1, n - 1), t, .012 * self.g), 0, 0, w * self.g * q, h * self.g * q, **kw)
