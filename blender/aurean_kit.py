"""Aurean additions to the hard-surface kit: cut-gem bodies, blades, halos, crystals and lances.

Aurean hulls keep the thin engraved skins of the other fleets. They differ in form (straight facets
that end in points and edges), in material (gold over obsidian, lit by violet crystal) and in their
slanted panel lines.
"""

from math import ceil, cos, pi, radians, sin, tau

import numpy as np

from hardsurface import Frame, Kit, area2, ccw, facet, inset, ngon, rect, rounded, unit, vec
from katuri_kit import KaturiKit

UP = (0, 0, 1)
GOLD, BRASS, IVORY, DARK = "hull_aurum", "hull_brass", "hull_bone", "hull_obsidian"
VIOLET = (.30, .075, .62)


def slant(rng, box, size, jog=.5, **_):
    """Lengthwise courses split by slanted joints that lean the other way in each course."""
    u0, u1, v0, v1 = box
    n = max(1, round((v1 - v0) / size[1]))
    rows = [v0 + (v1 - v0) * (i + (rng.uniform(-.14, .14) if 0 < i < n else 0)) / n for i in range(n + 1)]
    seams, cells = [((u0, v), (u1, v)) for v in rows[1:-1]], []
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        lean = (b - a) * .30 * (1 if i % 2 else -1)
        u, last = u0 + size[0] * rng.uniform(.35, 1.), u0
        while u < u1 - size[0] * .3:
            if u - abs(lean) > u0 and u + abs(lean) < u1:
                seams.append(((u - lean, a), (u + lean, b)))
                cells.append((last + abs(lean), u - abs(lean), a, b))
                last = u
            u += size[0] * rng.uniform(.75, 1.35)
        cells.append((last + abs(lean), u1 - abs(lean), a, b))
    return seams, [c for c in cells if c[1] > c[0]]


class Gem:
    """Flat-sided body through matching sections. `closed` sections form a loop, open ones start and end on Y=0."""

    def __init__(self, rows, closed):
        self.rows, self.closed = [[vec(p) for p in row] for row in rows], closed
        self.n = len(self.rows[0]) if closed else len(self.rows[0]) - 1

    def middle(self, r):
        m = sum(self.rows[r]) / len(self.rows[r])
        if not self.closed:
            m[1] = 0.
        return m

    def point(self, s, i, f):
        """Point at station `s` (a real row number) on facet `i`, a fraction `f` across it."""
        r = min(int(s), len(self.rows) - 2)
        t, j = s - r, (i + 1) % len(self.rows[0])
        side = [row[i] * (1 - f) + row[j] * f for row in self.rows[r:r + 2]]
        return side[0] * (1 - t) + side[1] * t

    def at_x(self, x, i, f=.5):
        """Station where facet `i` reaches a given X."""
        xs = [self.point(r, i, f)[0] for r in range(len(self.rows))]
        r = np.arange(len(xs))
        return float(np.interp(x, xs, r) if xs[-1] > xs[0] else np.interp(-x, [-v for v in xs], r))

    def frame(self, s, i, f=.5, h=0.):
        r = min(int(s), len(self.rows) - 2)
        t, j = s - r, (i + 1) % len(self.rows[0])
        a, b = (self.rows[r][k] * (1 - t) + self.rows[r + 1][k] * t for k in (i, j))
        e = 1e-3
        u = self.point(min(s + e, len(self.rows) - 1), i, f) - self.point(max(s - e, 0), i, f)
        p = self.point(s, i, f)
        n = unit(np.cross(u, b - a))
        if n @ (p - (self.middle(r) * (1 - t) + self.middle(r + 1) * t)) < 0:
            n = -n
        return Frame(p + n * h, u if u[0] >= -1e-9 else -u, n)


def lens(w, t, e, deck=.35, low=.8):
    """Blade section as (out, up) pairs: two thin edges joined by chamfers and a flat crest."""
    if deck < 1e-3:
        return [(w, e), (0, t), (-w, e), (-w, -e), (0, -t * low), (w, -e)]
    return [(w, e), (w * deck, t), (-w * deck, t), (-w, e), (-w, -e), (-w * deck, -t * low), (w * deck, -t * low), (w, -e)]


def blade(ribs, deck=.35, low=.8):
    """Blade from ribs of (trailing point, leading point, thickness, edge). Facet 1 is the top crest, 3 and 7 the edges (2 and 5 without a deck)."""
    rows = []
    for a, b, t, e in ribs:
        a, b = vec(a), vec(b)
        mid, out = (a + b) / 2, (b - a) / 2
        w = np.linalg.norm(out)
        rows.append([mid + out * (u / w) + vec(0, 0, v) for u, v in lens(w, t, e, deck, low)])
    return Gem(rows, True)


def arc(x, radius, half, thick, a0, a1, n, e=.3, deck=.4, low=.8, y=0., z=0., sy=1.):
    """Flat ring or crescent around (x, y). `radius`, `half` and `thick` are numbers or functions of the angle from +X."""
    val = lambda q, a: q(a) if callable(q) else q
    rows = []
    for a in np.linspace(a0, a1, n + 1):
        c, s = cos(radians(a)), sin(radians(a))
        if abs(s) < 1e-9:
            s = 0.
        w, t = val(half, a), val(thick, a)
        rows.append([vec(x + (val(radius, a) + u) * c, y + (val(radius, a) + u) * s * sy, z + v) for u, v in lens(w, t, t * e, deck, low)])
    return Gem(rows, True)


def keel(stations):
    """Open half hull from (x, crest z, crest half width, chine half width, chine z, chine edge, belly half width, belly z)."""
    return Gem([[(x, 0, top), (x, tw, top), (x, sw, sz + e), (x, sw, sz - e), (x, bw, low), (x, 0, low)] for x, top, tw, sw, sz, e, bw, low in stations], False)


def monolith(stations):
    """Open half hull with a square section and cut corners, from (x, half width, top z, bottom z, corner cut)."""
    return Gem([[(x, 0, top), (x, w - c, top), (x, w, top - c), (x, w, low + c), (x, w - c, low), (x, 0, low)] for x, w, top, low, c in stations], False)


def step(plan, z0, z1, lean):
    """Open half of a pyramid step. `plan` runs from the bow round port to the stern, both on Y=0. Facets follow its edges."""
    flat = [plan[0][0] == plan[1][0], plan[-1][0] == plan[-2][0]]  # Square ends have no corner on the centreline.
    half = [tuple(p) for p in plan[flat[0]:len(plan) - flat[1]]]
    whole = half + [(x, -y) for x, y in half[::-1] if y > 0]
    top = inset(whole, lean)[:len(half)]
    top = [(top[0][0], 0.)] * flat[0] + top + [(top[-1][0], 0.)] * flat[1]
    return Gem([[(*p, z0) for p in plan], [(*p, z1) for p in top]], False)


class AureanKit(KaturiKit):
    def __init__(self, seed=7, g=1., tints=("shade", "light")):
        super().__init__(seed, g, tints, lines=slant)
        self.kw = dict(size=(1.5 * g, .85 * g), h=.014 * max(1., g * .95), c=.005 * max(1., g * .9))

    def solo(self, start):
        """Mark everything added since part `start` as sitting on the centreline, where it is drawn once."""
        for p in self.parts[start:]:
            p.style["solo"] = True

    # -- Bodies --------------------------------------------------------------
    def skin(self, gem, mat=GOLD, mats=None, decals=(), core="under", ends=None, skip=(), solo=False, name="Facet", inlay=(), studs=True, **kw):
        """One engraved panel per facet over a dark core. Decals are (kind, station, facet, fraction, ...); `ends` caps the body.

        `inlay` lists facets, or (row, facet) pairs, that carry a raised brass outline. `studs` rivets the larger panels.
        """
        start, kw = len(self.parts), {**self.kw, **kw}
        # Twisted facets fold along one diagonal or the other, so the core sinks below the deeper fold.
        sink = [0.] * len(gem.rows)
        for r, (a, b) in enumerate(zip(gem.rows, gem.rows[1:])):
            for i in range(gem.n):
                j = (i + 1) % len(a)
                p, q = b[j] - a[i], b[i] - a[j]
                size = np.linalg.norm(np.cross(p, q))
                fold = abs((a[j] - a[i]) @ np.cross(p, q)) / size if size > 1e-9 else 0.
                sink[r], sink[r + 1] = max(sink[r], fold), max(sink[r + 1], fold)
        rows = []
        for r, row in enumerate(gem.rows):
            m, depth = gem.middle(r), .004 * self.g + .9 * sink[r]
            thin = max(1e-6, min(np.linalg.norm(np.cross(unit(q - p), m - p)) for p, q in zip(row, row[1:] + row[:1] if gem.closed else row[1:]) if np.linalg.norm(q - p) > 1e-6))
            k = min(.6, depth / thin)
            rows.append([p + (m - p) * k * vec(1, 0 if not gem.closed and abs(p[1]) < 1e-9 else 1, 1) for p in row])
        self.loft(rows, core, "Core", closed=gem.closed)
        m = len(gem.rows[0])
        for r, (a, b) in enumerate(zip(gem.rows, gem.rows[1:])):
            inside = (gem.middle(r) + gem.middle(r + 1)) / 2
            run = gem.middle(r + 1) - gem.middle(r)
            for i in range(gem.n):
                if i in skip or (r, i) in skip:
                    continue
                j = (i + 1) % m
                quad = [a[i], b[i], b[j], a[j]]
                slim = []
                for p in quad:
                    if not any(np.linalg.norm(p - q) < 1e-4 for q in slim):
                        slim.append(p)
                if len(slim) < 3:
                    continue
                f, poly = facet(slim, inside, run if run[0] >= 0 else -run)
                own = [(kind, *f.local(gem.point(s, i, q)), *rest) for kind, s, k, q, *rest in decals if k == i and (r <= s < r + 1)]
                tone = (mats or {}).get((r, i), (mats or {}).get(i, mat))
                self.panel(f, poly, tone, decals=own, name=name, **kw)
                if studs:
                    self.rivets(f, poly, kw["h"])
                if i in inlay or (r, i) in inlay:
                    self.inlay(f, poly, kw["h"], IVORY if tone in (GOLD, BRASS) else BRASS)
        for r, tone in (ends or {}).items():
            row = gem.rows[r]
            if not gem.closed:
                row = row + [p * vec(1, -1, 1) for p in row[-2:0:-1]]
            centre = sum(row) / len(row)
            across = row[1] - row[0]
            f, poly = facet(row, centre + (gem.middle(1) - gem.middle(0) if r == 0 else gem.middle(-2) - gem.middle(-1)), across)
            before = len(self.parts)
            self.panel(f, poly, tone, name="Cap", **kw)
            if not gem.closed:
                self.solo(before)
        if solo:
            self.solo(start)
        return gem

    def rivets(self, frame, poly, z):
        """Domed rivets along the long edges of a large panel. The far level leaves them out."""
        g, poly = self.g, ccw(poly)
        line = inset(poly, .085 * g)
        if not line or area2(line) < .35 * g * g:
            return
        for a, b in zip(line, line[1:] + line[:1]):
            size = np.hypot(b[0] - a[0], b[1] - a[1])
            n = min(7, int(size / (.42 * g)))
            for k in range(n if size > .8 * g else 0):
                t = (k + .5) / n
                self.bolt(frame, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, .017 * g, .010 * g, "steel", z)

    def inlay(self, frame, poly, z, mat=BRASS, d=.20, w=.045):
        """Raised metal outline set in from the edge of a panel."""
        g = self.g
        out, hole = inset(ccw(poly), d * g), inset(ccw(poly), (d + w) * g)
        if out and hole and len(out) == len(hole) == len(poly) and area2(hole) > .1 * g * g:
            self.ring(frame.moved(0, 0, z), out, hole, .014 * g, .004 * g, mat, "Inlay", base=.01 * g)

    def chevrons(self, frame, n, w, gap=None, mat=IVORY):
        """Row of raised arrowheads pointing along u."""
        gap = gap or w * .55
        for i in range(n):
            u, t = (i - (n - 1) / 2) * gap, w * .17
            for s in (-1, 1):
                self.plate(frame.moved(u), ccw([(w * .25, 0), (w * .25 - t, 0), (-w * .25 - t, s * w / 2), (-w * .25, s * w / 2)]), .016 * self.g, .004 * self.g, mat, "Chevron", base=.01, far=False, decals=())

    def ports(self, gem, s, i, f0, f1, n, w, h, color="lamp_amber", skip=0, lift=None):
        """Row of lit windows across facet `i` at station `s`: the long way round a pyramid step."""
        for k in range(n):
            f = gem.frame(s, i, f0 + (f1 - f0) * (k + .5) / n, self.kw["h"] if lift is None else lift)
            dark = skip and self.rng.random() < 1 / skip
            self.plate(f, rect(0, 0, h, w), .012 * self.g, .003 * self.g, "black" if dark else color, "Window", base=.02, far=self.g > 2. and k % 2 == 0, decals=())

    def ziggurat(self, steps, mats=(GOLD,), lit="lamp_amber", top=GOLD, **kw):
        """Stacked pyramid steps from (plan, z0, z1, lean). Windows run round every flank."""
        out = []
        for q, (plan, z0, z1, lean) in enumerate(steps):
            gem = step(plan, z0, z1, lean)
            self.skin(gem, mats[q % len(mats)], ends={1: top}, name="Step", **kw)
            for i in range(gem.n):
                size = np.linalg.norm(gem.rows[0][i + 1] - gem.rows[0][i])
                n = int(size / (.62 * self.g))
                if n > 1:
                    for s in ((.36, .68) if z1 - z0 > 1.1 * self.g else (.5,)):
                        self.ports(gem, s, i, .10, .90, n, .26 * self.g, .10 * self.g, lit, skip=5)
            line = [p + vec(0, 0, .02 * self.g) for p in gem.rows[1]]
            self.edge(line, .05 * self.g, IVORY, name="Cornice")
            out.append(gem)
        return out

    def bay(self, frame, w, h, depth=None, lights=3, mat=BRASS):
        """Lit hangar mouth standing proud of a flank: a deep frame, a glowing back wall, deck stripes and guide lamps."""
        g, d = self.g, depth or .5 * self.g
        out, hole = rounded(0, 0, w + .5 * g, h + .5 * g, .3 * g), rounded(0, 0, w, h, .12 * g)
        self.ring(frame, out, hole, d, .05 * g, mat, "BayRim", base=.3 * g, far=True)
        self.plate(frame, rounded(0, 0, w + .02, h + .02, .12 * g), .03 * g, .005, "black", "BayWell", decals=())
        self.plate(frame, rect(0, -h * .06, w * .90, h * .58), .05 * g, .01, "violet_glow", "BayGlow", base=.01, decals=())
        for i in range(lights + 1):
            self.plate(frame.moved((i / lights - .5) * w * .92), rect(0, 0, .10 * g, h * .98), .12 * g, .02 * g, "frame", "BayRib", base=.02, far=i % 2 == 0, decals=())
        for i in range(lights * 2):
            self.plate(frame.moved(((i + .5) / lights / 2 - .5) * w, -h * .41), rect(0, 0, .16 * g, .07 * g), .16 * g, .01 * g, "lamp_amber", "Guide", base=.02, far=False, decals=())
        self.plate(frame.moved(0, h / 2 + .12 * g), rect(0, 0, w * .8, .10 * g), d + .03 * g, .01 * g, "lamp_white", "BayLamp", base=0., far=False, decals=())

    def finish(self, shift=0.):
        """Drop parts that are tiny beside the ship from the far level, then finish as usual.

        `shift` slides the finished ship along X, so its middle sits on the origin it turns around.
        """
        lows, highs = zip(*((np.min(p.lods[0].verts, axis=0), np.max(p.lods[0].verts, axis=0)) for p in self.parts))
        length = max(h[0] for h in highs) - min(l[0] for l in lows)
        for part, lo, hi in zip(self.parts, lows, highs):
            kind = part.name.split("_")[-2]
            if max(hi - lo) < (.013 if self.g > 2. else .022) * length and kind not in ("Facet", "Cap", "Core") and not (self.g > 2. and kind in ("Port", "Window")):
                part.lods[1] = None
        if shift:
            self.slide(vec(shift, 0, 0))
        return super().finish()

    def slide(self, by):
        """Move every part. Shapes and frames may be shared, so each one moves once."""
        shapes = {id(s): s for p in self.parts for s in p.lods if s}
        frames = {id(p.frame): p.frame for p in self.parts if p.frame is not None}
        for shape in shapes.values():
            shape.verts = [v + by for v in shape.verts]
        for frame in frames.values():
            frame.o = frame.o + by
        for part in self.parts:
            if "body" in part.style:
                raise ValueError(f"{part.name} follows a curved body and cannot slide")
            if "heat" in part.style:
                end, span = part.style["heat"]
                part.style["heat"] = (end + by[0], span)

    def edge(self, points, r, mat=IVORY, n=6, name="Edge", solo=False, **kw):
        """Slim bright moulding along a crease."""
        start = len(self.parts)
        self.tube(points, r, mat, name, n, bend=r, steps=1, **kw)
        if solo:
            self.solo(start)

    def crest(self, gem, i, r=None, mat=IVORY, s0=0, s1=None, lift=.4):
        """Moulding along corner line `i` of a body."""
        r = r or .035 * self.g
        rows = gem.rows[s0:None if s1 is None else s1 + 1]
        line = []
        for k, row in enumerate(rows):
            out = row[i] - sum(row) / len(row)
            if not gem.closed and abs(row[i][1]) < 1e-9:
                out[1] = 0.
            line.append(row[i] + unit(out) * r * lift)
        self.edge(line, r, mat)

    def crystal(self, o, axis, length, r, n=6, tint=VIOLET, nose=.30, tail=.22, waist=.9, up=None, solo=False, cage=None):
        """Edge-lit violet crystal with a point at both ends, centred on `o`. `cage` sets it in slim metal ribs."""
        start = len(self.parts)
        o, ax = vec(o), unit(vec(axis))
        side = unit(np.cross(up if up is not None else (UP if abs(ax[2]) < .9 else (1, 0, 0)), ax))
        top = np.cross(ax, side)
        loop = lambda t, q: [o + ax * (t * length) + (side * cos(a) + top * sin(a)) * (q * r) for a in ((i + .5) * tau / n for i in range(n))]
        stops = ((-.5, .10), (-.5 + tail, 1.), (.5 - nose, waist), (.5, .06))
        gem = Gem([loop(*s) for s in stops], True)
        self.loft([[p * .96 + o * .04 for p in row] for row in gem.rows], "black", "Heart")
        for a, b in zip(gem.rows, gem.rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                f, poly = facet([a[i], b[i], b[j], a[j]], o, ax)
                self.plate(f, poly, .012 * r, .03 * r if min(np.linalg.norm(a[i] - a[j]), np.linalg.norm(b[i] - b[j])) > .2 * r else .012 * r, "glass", "Crystal", base=.03 * r, tint=tint, decals=())
        if cage:
            for i in range(n):
                self.edge([row[i] + unit(row[i] - o) * r * .02 for row in gem.rows[1:3]], .045 * r, cage, name="Cage")
            for row in gem.rows[1:3]:
                self.edge(row + [row[0]], .045 * r, cage, name="Cage")
        if solo:
            self.solo(start)
        return gem

    # -- Propulsion ----------------------------------------------------------
    def thruster(self, exit_, r, length=None, sides=6, mat=GOLD, casing=DARK, petals=True):
        """Violet drive in a faceted obsidian casing behind a crown of pointed gold petals."""
        start = len(self.parts)
        o, L = vec(exit_), length or 2.6 * r
        x = (1, 0, 0)
        self.drive(o, r * .80, min(L * .7, 1.3 * r), 0, "violet_glow", ribs=3, n=36)
        self.lathe(o + vec(.34 * r, 0, 0), x, [(0, 0), (0, .46 * r), (.06 * r, .46 * r), (.06 * r, 0)], "violet_glow", "Burner", 24)
        loop = lambda u, q: [o + vec(u, q * cos(a), q * sin(a)) for a in ((i + .5) * tau / sides for i in range(sides))]
        k = 1 / cos(pi / sides)
        body = Gem([loop(.95 * r, 1.0 * r * k), loop(1.25 * r, 1.14 * r * k), (loop(L * .8, 1.14 * r * k)), loop(L, .9 * r * k)], True)
        self.skin(body, casing, ends={0: "gun", 3: "gun"}, size=(r, r), busy=.5, name="Casing")
        if petals:
            for i in range(sides):
                a = (i + 1) * tau / sides
                n = vec(0, cos(a), sin(a))
                f = Frame(o + vec(.75 * r, 0, 0) + n * (.96 * r), vec(1, 0, 0) + n * .16, n - vec(.16, 0, 0))
                w = r * sin(pi / sides)
                self.plate(f, [(-.95 * r, -.18 * w), (-.95 * r, .18 * w), (-.45 * r, .80 * w), (.50 * r, .92 * w), (.72 * r, .55 * w), (.72 * r, -.55 * w), (.50 * r, -.92 * w), (-.45 * r, -.80 * w)],
                           .06 * r, .02 * r, mat, "Petal", base=.05 * r, rimline=.07 * r if r > .5 else None, decals=())
        for i in range(sides):  # Feed lines and injector blocks stand between the petals.
            a = (i + .5) * tau / sides
            n, t = vec(0, cos(a), sin(a)), vec(0, -sin(a), cos(a))
            at = lambda u, q, w=0.: o + vec(u * r, 0, 0) + n * (q * r) + t * (w * r)
            for w in (-.10, .10):
                self.tube([at(1.3, 1.0, w), at(.95, .97, w), at(.45, .90, w)], .035 * r, ("steel", "pipe")[w > 0], "Injector", 8, .06 * r, far=False)
            self.pod(Frame(at(L / r * .55, 1.14 * k * cos(pi / sides) * .999), x, n), 0, 0, .62 * r, .34 * r, .07 * r, .02 * r, "frame", .05 * r, far=False)
            for w in (-.3, 0, .3):
                self.plate(Frame(at(L / r * .55 + w * .55, 1.14 * k * cos(pi / sides) * .999), x, n), rect(0, 0, .07 * r, .25 * r), .10 * r, .01 * r, "steel", "Fin", far=False, decals=())
        for q in (.86, .93):
            self.lathe(o + vec(.5 * r, 0, 0), x, [(0, q * r), (0, (q + .03) * r), (.05 * r, (q + .03) * r), (.05 * r, q * r)], "steel", "Hoop", 36, closed=True, far=False)
        if abs(o[1]) < 1e-6:
            self.solo(start)

    # -- Guns ----------------------------------------------------------------
    def lance(self, o, length, r, prongs=2, mat=GOLD, solo=False, up=0.):
        """Beam gun along +X: an obsidian barrel that ends between pointed gold prongs around a violet rod."""
        start = len(self.parts)
        o, x = vec(o), (1, 0, 0)
        self.lathe(o, x, [(0, 0), (0, 1.25 * r), (.10 * length, 1.25 * r), (.13 * length, .85 * r), (.30 * length, .85 * r), (.31 * length, 1.05 * r), (.36 * length, 1.05 * r), (.37 * length, .85 * r), (.60 * length, .80 * r), (.61 * length, 0)], "barrel", "Barrel", 16)
        self.lathe(o + vec(.58 * length, 0, 0), x, [(0, 0), (0, .46 * r), (.36 * length, .40 * r), (.40 * length, .18 * r), (.42 * length, 0)], "violet_glow", "Rod", 10)
        for i in range(prongs):
            a = up + i * tau / prongs
            n = vec(0, cos(a), sin(a))
            f = Frame(o + vec(.5 * length, 0, 0) + n * .95 * r, x, n)
            w = r * (.9 if prongs == 2 else .62)
            self.plate(f, [(-.08 * length, -w), (.32 * length, -w * .8), (.5 * length, -w * .12), (.5 * length, w * .12), (.32 * length, w * .8), (-.08 * length, w)], .42 * r, .12 * r, mat, "Prong", base=.18 * r, decals=())
        if solo:
            self.solo(start)

    def battery(self, o, s=1., aim=(1, 0, 0), mat=GOLD, solo=False):
        """Twin-gun turret under a cut-gem hood. Muzzles end 4.4 s ahead of `o` and .95 s above it."""
        start = len(self.parts)
        o, d = vec(o), unit(vec(aim))
        side = vec(-d[1], d[0], 0)
        at = lambda u, v, w: o + d * (u * s) + side * (v * s) + vec(0, 0, w * s)
        self.lathe(o, UP, [(-.3 * s, 0), (-.3 * s, 1.35 * s), (.22 * s, 1.35 * s), (.42 * s, 1.15 * s), (.42 * s, 0)], DARK, "Race", 24)
        loop = lambda q, w, nose: [at(u * q, v * q, w) for u, v in ((nose, .32), (.55, 1.), (-.85, 1.), (-1.45, .45), (-1.45, -.45), (-.85, -1.), (.55, -1.), (nose, -.32))]
        hood = Gem([loop(.92, .40, 1.15), loop(1., .80, 1.25), loop(.55, 1.65, .8)], True)
        self.skin(hood, mat, ends={2: mat}, size=(1.5 * s, .9 * s), busy=.4, h=.03 * s, c=.01 * s, name="Hood")
        self.crystal(at(-.25, 0, 1.72), d, 1.1 * s, .24 * s, 6)
        for v in (-.48, .48):
            self.lathe(at(.8, v, .95), d, [(0, 0), (0, .24 * s), (1.1 * s, .24 * s), (1.15 * s, .15 * s), (2.5 * s, .13 * s), (2.55 * s, .22 * s), (3.35 * s, .22 * s), (3.6 * s, .10 * s), (3.5 * s, .07 * s), (3.5 * s, 0)], "barrel", "Barrel", 12)
            self.lathe(at(3.42, v, .95), d, [(0, .22 * s), (0, .28 * s), (.14 * s, .28 * s), (.14 * s, .22 * s)], "violet_glow", "Coil", 12, closed=True)
        if solo:
            self.solo(start)

    # -- Details -------------------------------------------------------------
    def beads(self, gem, i, f, s0, s1, n, w, h, color="violet_glow", lift=None, skip=0):
        """Row of lit ports along a facet. Every `skip`-th one stays dark."""
        for k in range(n):
            s = s0 + (s1 - s0) * (k + .5) / n
            a = gem.frame(s, i, f, lift if lift is not None else self.kw["h"])
            dark = skip and k % skip == skip - 1
            self.plate(a, rounded(0, 0, w, h, min(w, h) * .3), .012 * self.g, .004 * self.g, "black" if dark else color, "Port", base=.02, far=k % 2 == 0 and w > .12 * self.g, decals=())

    def trench(self, frame, length, w, count=10, glow=True, solo=False, mat=BRASS):
        """Open works channel in a low frame: dark machinery either side of a violet conduit."""
        start, g = len(self.parts), self.g
        r = min(w * .45, .18 * g)
        out, hole = (rounded(0, 0, length + d, w + d, r + d / 2) for d in (.14 * g, 0.))
        self.ring(frame, out, hole, .07 * g, .02 * g, mat, "TrenchRim", base=.05 * g, far=True)
        self.plate(frame, rounded(0, 0, length + .01, w + .01, r), .014 * g, .004, "black", "TrenchFloor", density=.4, decals=())
        for v in (-1, 1):
            self.clutter(frame.moved(0, v * w * .31, .012 * g), rect(0, 0, length * .94, w * .32), count // 2, (.02 * g, .07 * g), (w * .14, w * .5), ("gun", "frame", "dark", "steel"), .3)
        if glow:
            self.plate(frame, rounded(0, 0, length * .92, w * .16, w * .07), .045 * g, .012 * g, "violet_glow", "Conduit", base=.02, decals=())
            n = max(2, int(length / (.8 * g)))
            for k in range(n):
                self.plate(frame.moved((k + .5) / n * length - length / 2, 0), rect(0, 0, .09 * g, w * .9), .075 * g, .02 * g, "frame", "Yoke", base=.02, far=False, decals=())
        if solo:
            self.solo(start)

    def sigil(self, frame, r, solo=False):
        """House mark: a violet lens in a disc with eight gold rays."""
        start = len(self.parts)
        self.lathe(frame.o, frame.n, [(-.2 * r, 0), (-.2 * r, 1.02 * r), (.05 * r, 1.02 * r), (.09 * r, .96 * r), (.09 * r, 0)], DARK, "Disc", 40)
        self.lathe(frame.at(0, 0, .07 * r), frame.n, [(0, 0), (0, .30 * r), (.09 * r, .26 * r), (.14 * r, .12 * r), (.15 * r, 0)], "violet_glow", "Lens", 24)
        self.lathe(frame.at(0, 0, .07 * r), frame.n, [(0, .31 * r), (.10 * r, .32 * r), (.10 * r, .38 * r), (0, .40 * r)], IVORY, "Bezel", 28, closed=True)
        for i in range(8):
            a = (i + .5) * tau / 8
            f = Frame(frame.at(0, 0, .08 * r), frame.u * cos(a) + frame.v * sin(a), frame.n)
            q = .92 if i % 2 else .80
            self.plate(f, [(.44 * r, -.10 * r), (q * r, -.012 * r), (q * r, .012 * r), (.44 * r, .10 * r)], .045 * r, .012 * r, GOLD, "Ray", base=.01 * r, far=i % 2 == 0, decals=())
        if solo:
            self.solo(start)

    def strut(self, p, q, w, t, mat=DARK, taper=.8, ends=True, **kw):
        """Faceted beam between two points, `w` wide across and `t` tall."""
        p, q = vec(p), vec(q)
        d = unit(q - p)
        side = unit(np.cross(UP, d))
        top = np.cross(d, side)
        loop = lambda o, k: [o + side * (u * w * k / 2) + top * (v * t * k / 2) for u, v in ((1, .35), (.5, 1), (-.5, 1), (-1, .35), (-1, -.35), (-.5, -1), (.5, -1), (1, -.35))]
        return self.skin(Gem([loop(p, 1.), loop(q, taper)], True), mat, name="Strut", **{"busy": .6, **kw})

    def bridge(self, nodes, panes, inside, w, h, tint=(.10, .05, .22), mat=BRASS):
        """Faceted cockpit glazing in brass frames over a dark tub."""
        self.canopy({n: vec(p) for n, p in nodes.items()}, panes, vec(inside), w, mat, h, tint=tint)
