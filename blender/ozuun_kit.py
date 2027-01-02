"""Ozuun additions to the hard-surface kit: convex cut stones, split planes, raw crystal and metal inlay.

Every hull starts as one convex `Stone`. Splitting it along planes gives floating pieces whose cut
faces carry broken crystal, with a sheet of violet light deep in the gap. Each outer facet is one
closed plate, and neighbours meet exactly on their ridge behind a small polished bevel.
"""

from dataclasses import dataclass
from itertools import combinations
from math import atan2, cos, hypot, pi, radians, sin, tau

import numpy as np

from hardsurface import HIDDEN, Frame, Kit, Part, Shape, area2, ccw, unit, vec

OPEN, CUT = "open", "cut"


class Stone:
    """Convex solid held as planes `n . x <= d`, each with a tag. All operations return new stones."""

    def __init__(self, planes, tags=None):
        self.planes, self.tags, self._faces = [], [], None
        for i, (n, d) in enumerate(planes):
            size = np.linalg.norm(n)
            n, d = vec(n) / size, float(d) / size
            if not any(n @ m > 1 - 1e-9 and abs(d - e) < 1e-6 for m, e in self.planes):
                self.planes.append((n, d))
                self.tags.append(tags[i] if tags else "skin")

    # -- Constructors --
    @classmethod
    def hull(cls, points):
        """Convex hull of up to about forty points."""
        P = np.array([vec(p) for p in points])
        mid, planes = P.mean(0), []
        for i, j, k in combinations(range(len(P)), 3):
            n = np.cross(P[j] - P[i], P[k] - P[i])
            size = np.linalg.norm(n)
            if size < 1e-7:
                continue
            n = n / size
            d = n @ P[i]
            if n @ mid > d:
                n, d = -n, -d
            if (P @ n).max() <= d + 1e-6:
                planes.append((n, d))
        return cls(planes)

    @classmethod
    def box(cls, lo, hi):
        return cls([((1, 0, 0), hi[0]), ((-1, 0, 0), -lo[0]), ((0, 1, 0), hi[1]), ((0, -1, 0), -lo[1]), ((0, 0, 1), hi[2]), ((0, 0, -1), -lo[2])])

    @classmethod
    def octahedron(cls, o, r):
        o, r = vec(o), (r,) * 3 if np.isscalar(r) else r
        return cls.hull([o + np.eye(3)[a] * r[a] * s for a in range(3) for s in (-1, 1)])

    @classmethod
    def column(cls, p, q, r, sides=6, tip=0., tail=0., phase=0., squash=1., up=(0, 0, 1), taper=1.):
        """Prism from p to q with optional pyramids at both ends. `tip` and `tail` are their lengths."""
        p, q = vec(p), vec(q)
        ax = unit(q - p)
        v = unit(vec(up) - ax * (vec(up) @ ax)) if abs(unit(up) @ ax) < .99 else vec(0, 1, 0)
        u = np.cross(v, ax)
        ring = lambda o, k: [o + (u * cos(a) + v * sin(a) * squash) * r * k for a in (phase + i * tau / sides for i in range(sides))]
        pts = ring(p + ax * tail, 1.) + ring(q - ax * tip, taper)
        return cls.hull(pts + ([q] if tip else []) + ([p] if tail else []))

    # -- Cuts and moves --
    def cut(self, p, n, tag=CUT):
        """Keep the side the normal points away from."""
        n = unit(n)
        return Stone(self.planes + [(n, float(n @ vec(p)))], self.tags + [tag])

    def split(self, p, n, gap=.2, tag=CUT):
        """Two pieces: behind the plane first, then the one its normal points to."""
        p, n = vec(p), unit(n)
        return self.cut(p - n * gap / 2, n, tag), self.cut(p + n * gap / 2, -n, tag)

    def shatter(self, cuts, tag=CUT):
        """Apply (point, normal, gap) cuts one after another to every piece."""
        pieces = [self]
        for p, n, gap in cuts:
            pieces = [half for s in pieces for half in s.split(p, n, gap, tag) if half.solid]
        return pieces

    def moved(self, v):
        return Stone([(n, d + n @ vec(v)) for n, d in self.planes], self.tags)

    def turned(self, axis, degrees, about=(0, 0, 0)):
        a, k, o = radians(degrees), unit(axis), vec(about)
        K = np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0)))
        R = np.eye(3) + sin(a) * K + (1 - cos(a)) * K @ K
        return Stone([(R @ n, d - n @ o + (R @ n) @ o) for n, d in self.planes], self.tags)

    def grown(self, d):
        """Move every plane outward by d, or inward for negative values. Mirror planes stay."""
        return Stone([(n, e + (0 if t == OPEN else d)) for (n, e), t in zip(self.planes, self.tags)], self.tags)

    def scaled(self, k, about=None):
        o = self.centre if about is None else vec(about)
        return Stone([(n, (d - n @ o) * k + n @ o) for n, d in self.planes], self.tags)

    def tagged(self, tag, test):
        """Rename the faces whose normal passes `test`."""
        return Stone(self.planes, [tag if t not in (OPEN,) and test(n) else t for (n, _), t in zip(self.planes, self.tags)])

    def half(self):
        """Port half of a stone that crosses Y=0. Other stones come back unchanged."""
        y = self.points[:, 1]
        return self.cut((0, 0, 0), (0, -1, 0), OPEN) if y.min() < -1e-6 and y.max() > 1e-6 else self

    # -- Measures --
    @property
    def faces(self):
        """{plane index: [(corner, neighbour plane along the edge that starts there), ...]}, counter-clockwise from outside."""
        if self._faces is None:
            self._faces = {}
            for i, (n, d) in enumerate(self.planes):
                f = Frame(n * d, (1, 0, 0) if abs(n[0]) < .9 else (0, 1, 0), n)
                loop = [(f.at(a * 1e4, b * 1e4), None) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for j, (m, e) in enumerate(self.planes):
                    if j == i or not loop:
                        continue
                    if n @ m > 1 - 1e-9:
                        loop = [] if e < d else loop
                        continue
                    out, far = [], [float(m @ p) - e for p, _ in loop]
                    for k, (p, label) in enumerate(loop):
                        q, a, b = loop[(k + 1) % len(loop)][0], far[k], far[(k + 1) % len(loop)]
                        if a <= 1e-7:
                            out.append((p, j if b > 1e-7 and a > -1e-7 else label))
                        if (a < -1e-7 and b > 1e-7) or (a > 1e-7 and b < -1e-7):
                            out.append((p + (q - p) * (a / (a - b)), j if a < 0 else label))
                    loop = [c for k, c in enumerate(out) if np.linalg.norm(c[0] - out[(k + 1) % len(out)][0]) > 1e-5]
                if len(loop) >= 3:
                    self._faces[i] = loop
        return self._faces

    @property
    def solid(self):
        return len(self.faces) >= 4

    @property
    def points(self):
        return np.array([p for loop in self.faces.values() for p, _ in loop])

    @property
    def centre(self):
        p = self.points
        return (p.min(0) + p.max(0)) / 2


def shrink(poly, widths):
    """Offset each edge of a convex counter-clockwise outline inward by its own width. None when it vanishes."""
    n, lines = len(poly), []
    for a, b, w in zip(poly, poly[1:] + poly[:1], widths):
        dx, dy = b[0] - a[0], b[1] - a[1]
        size = hypot(dx, dy)
        lines.append((-dy / size, dx / size, (-dy * a[0] + dx * a[1]) / size + w))
    out = []
    for i in range(n):
        (a, b, c), (e, f, g) = lines[i - 1], lines[i]
        det = a * f - b * e
        if abs(det) < 1e-6:
            return None
        out.append(((c * f - b * g) / det, (a * g - c * e) / det))
    for i in range(n):
        p, q, r, s = poly[i], poly[(i + 1) % n], out[i], out[(i + 1) % n]
        if (q[0] - p[0]) * (s[0] - r[0]) + (q[1] - p[1]) * (s[1] - r[1]) <= 1e-9:
            return None
    return out


def trim(line, poly):
    """Parts of a polyline inside a convex counter-clockwise outline."""
    out, run = [], []
    for p, q in zip(line, line[1:]):
        t0, t1 = 0., 1.
        for a, b in zip(poly, poly[1:] + poly[:1]):
            nx, ny = -(b[1] - a[1]), b[0] - a[0]
            dp, dq = nx * (p[0] - a[0]) + ny * (p[1] - a[1]), nx * (q[0] - a[0]) + ny * (q[1] - a[1])
            if dp < 0 and dq < 0:
                t0 = 2.
            elif dp < 0:
                t0 = max(t0, dp / (dp - dq))
            elif dq < 0:
                t1 = min(t1, dp / (dp - dq))
        if t0 >= t1:
            run = []
            continue
        at = lambda t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        if not run or t0 > 0:
            run = [at(t0)]
            out.append(run)
        run.append(at(t1))
        if t1 < 1:
            run = []
    return [tuple(r) for r in out if sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(r, r[1:])) > 1e-3]


@dataclass
class Facet:
    """One outer face of a stone, handed to inlay functions. Pattern methods return decals in metres."""
    frame: Frame
    poly: list
    tag: str
    g: float
    metal: str
    fixed: list   # True for edges on the mirror plane

    @property
    def area(self):
        return area2(self.poly)

    @property
    def n(self):
        return self.frame.n

    def span(self, way=(1, 0)):
        t = [p[0] * way[0] + p[1] * way[1] for p in self.poly]
        return min(t), max(t)

    def inner(self, d):
        """Outline inset by d, keeping the mirror edge in place."""
        return shrink(self.poly, [0. if f else d for f in self.fixed])

    def way(self, toward):
        """Unit direction on this facet that points most along a ship direction."""
        t = vec(toward) - self.n * (vec(toward) @ self.n)
        u, v = t @ self.frame.u, t @ self.frame.v
        size = hypot(u, v)
        return (u / size, v / size) if size > 1e-6 else (1., 0.)

    def at(self, p):
        """Facet coordinates of a ship point."""
        return self.frame.local(p)

    def lines(self, paths, w=.02, d=.05, metal=None):
        """Free polylines, trimmed to the facet with margin d."""
        room = self.inner(d * self.g)
        cut = [c for path in paths for c in trim(path, room)] if room else []
        return [("inlay", 0., 0., tuple(cut), w * self.g, metal or self.metal)] if cut else []

    def nested(self, d=.10, n=1, step=.06, w=.02, metal=None):
        """Lines parallel to the whole outline."""
        out = []
        for i in range(n):
            loop = self.inner((d + i * step) * self.g)
            if loop:
                m = len(loop)
                out += [(loop[k], loop[(k + 1) % m]) for k in range(m) if not self.fixed[k]]
        return [("inlay", 0., 0., tuple(out), w * self.g, metal or self.metal)] if out else []

    def chevrons(self, toward=(1, 0, 0), pitch=.5, n=99, angle=45., start=.1, w=.02, d=.12, centre=None, metal=None, gap=None):
        """Nested V lines pointing `toward`. `centre` is a ship point on their axis, by default the middle, or the mirror plane on facets that cross it."""
        a = self.way(toward)
        b = (-a[1], a[0])
        lo, hi = self.span(a)
        seam = [(p, q) for p, q, f in zip(self.poly, self.poly[1:] + self.poly[:1], self.fixed) if f]
        side = self.at(centre) if centre is not None else seam[0][0] if seam else (sum(p[0] for p in self.poly) / len(self.poly), sum(p[1] for p in self.poly) / len(self.poly))
        c, reach, t = side[0] * b[0] + side[1] * b[1], hi - lo, radians(angle)
        out = []
        for i in range(n):
            top = hi - (start * (hi - lo)) - i * pitch * self.g
            if top < lo:
                break
            put = lambda s, r: (a[0] * s + b[0] * (c + r), a[1] * s + b[1] * (c + r))
            out.append([put(top - reach * cos(t), -reach * sin(t)), put(top, 0), put(top - reach * cos(t), reach * sin(t))])
        return self.lines(out, w, d, metal)

    def meander(self, edge=None, d=.16, size=.22, w=.016, metal=None, run=(.08, .92)):
        """Square key pattern along one edge, by default the longest."""
        m = len(self.poly)
        side = lambda i: (self.poly[i], self.poly[(i + 1) % m])
        if edge is None:
            edge = max((i for i in range(m) if not self.fixed[i]), key=lambda i: hypot(side(i)[1][0] - side(i)[0][0], side(i)[1][1] - side(i)[0][1]))
        p, q = side(edge)
        L = hypot(q[0] - p[0], q[1] - p[1])
        u, s, d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L), size * self.g, d * self.g
        n = max(1, int(L * (run[1] - run[0]) / s))
        x0 = L * (run[0] + run[1]) / 2 - n * s / 2
        line = []
        for i in range(n):
            x = x0 + i * s
            line += [(x, 0), (x, .8), (x + .72 * s, .8), (x + .72 * s, .3), (x + .36 * s, .3), (x + .36 * s, .52)], [(x + .72 * s, 0), (x + s, 0)]
        put = lambda x, h: (p[0] + u[0] * x - u[1] * (d + h * s), p[1] + u[1] * x + u[0] * (d + h * s))
        paths = [[put(*c) for c in part] for part in line]
        return self.lines(paths, w, .05, metal)

    def stairs(self, toward=(1, 0, 0), pitch=.45, rise=.25, n=3, step=.14, w=.018, offset=0., metal=None, d=.12):
        """Parallel stepped lines that climb across the facet."""
        a = self.way(toward)
        b = (-a[1], a[0])
        lo, hi = self.span(a)
        mid = (sum(p[0] for p in self.poly) / len(self.poly), sum(p[1] for p in self.poly) / len(self.poly))
        c = mid[0] * b[0] + mid[1] * b[1] + offset * self.g
        count = int((hi - lo) / (pitch * self.g)) + 2
        out = []
        for k in range(n):
            line = []
            for i in range(count):
                x = lo + i * pitch * self.g - k * step * self.g * .7
                y = c + (i - count / 2) * rise * self.g + k * step * self.g
                line += [(a[0] * s + b[0] * y, a[1] * s + b[1] * y) for s in (x, x + pitch * self.g)]
            out.append(line)
        return self.lines(out, w, d, metal)

    def lozenges(self, p, q, n=3, size=.16, w=.016, metal=None, lit=False, slim=.6):
        """Diamonds in a row between two ship points, each with an optional light."""
        (ax, ay), (bx, by) = self.at(p), self.at(q)
        L = hypot(bx - ax, by - ay)
        if L < 1e-6:
            return []
        u, v, s = (bx - ax) / L, (by - ay) / L, size * self.g
        out, lamps = [], []
        for i in range(n):
            x, y = ax + (bx - ax) * (i + .5) / n, ay + (by - ay) * (i + .5) / n
            loop = [(x + u * s * a - v * s * slim * b, y + v * s * a + u * s * slim * b) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 0))]
            out.append(loop)
            lamps.append((x, y))
        return self.lines(out, w, .03, metal) + (self.lights(lamps, size * .32) if lit else [])

    def lights(self, points, r=.035):
        """Tiny diamond light points, in facet coordinates."""
        return [("gem", u, v, r * self.g) for u, v in points]

    def field(self, d=.2, tone=-.2, rough=.18):
        """Honed inner field: a duller, darker zone inside the polished border."""
        loop = self.inner(d * self.g)
        return [("honed", 0., 0., tuple(loop), tone, rough)] if loop else []


def steps(n=1, width=.10, drop=.012, tread=.10):
    """Relief for `stone`: n terraces from the edge inward. Positive `drop` sinks the middle, negative raises it."""
    rows, w, h = [], width, 0.
    for _ in range(n):
        rows += [(w, h), (w + abs(drop), h - drop)]
        w, h = w + abs(drop) + tread, h - drop
    return tuple(rows)


def _delaunay(P):
    """Bowyer-Watson triangulation of a few hundred points."""
    lo, hi = P.min(0), P.max(0)
    mid, r = (lo + hi) / 2, 1e4 * max(hi - lo)
    Q = np.vstack([P, mid + (0, 2 * r), mid + (-1.8 * r, -r), mid + (1.8 * r, -r)])
    n = len(P)

    def circle(t):
        (ax, ay), (bx, by), (cx, cy) = Q[list(t)]
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        a, b, c = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
        x, y = (a * (by - cy) + b * (cy - ay) + c * (ay - by)) / d, (a * (cx - bx) + b * (ax - cx) + c * (bx - ax)) / d
        return x, y, (x - ax) ** 2 + (y - ay) ** 2
    tris, rings = [(n, n + 1, n + 2)], [circle((n, n + 1, n + 2))]
    for i in range(n):
        x, y = P[i]
        C = np.array(rings)
        bad = np.flatnonzero((C[:, 0] - x) ** 2 + (C[:, 1] - y) ** 2 < C[:, 2] * (1 - 1e-12))
        edges = {}
        for b in bad:
            t = tris[b]
            for e in zip(t, t[1:] + t[:1]):
                if e[::-1] in edges:
                    del edges[e[::-1]]
                else:
                    edges[e] = 1
        for b in bad[::-1]:
            tris.pop(b), rings.pop(b)
        for a, b in edges:
            tris.append((a, b, i))
            rings.append(circle((a, b, i)))
    return [t for t in tris if max(t) < n]


class OzuunKit(Kit):
    """Terran kit plus stones. `stone`, `crystal` and `metal` set the ship's own mix of finishes."""

    def __init__(self, seed=7, g=1., stone="stone_amethyst", crystal="crystal_violet", metal="silver"):
        super().__init__(seed, g, ())
        self.mat, self.crystal, self.metal = stone, crystal, metal

    # -- Stones --
    def stone(self, stone, mat=None, name="Stone", c=.011, base=.10, relief=None, inlay=None, mats=None, raw=None, grit=.16, rough=.06, reach=.35, density=1., solo=False, sprout=None):
        """Plate every facet of a stone. Pieces across Y=0 are cut there and mirrored.

        Facets are tagged top, belly, side, bow, stern, or cut for split faces. `mats`, `relief` and `inlay`
        take one value or a dict by tag ("" is the default). `inlay` is a function(Facet) -> decals.
        Cut faces get raw crystal with teeth `grit` apart and `rough` high; `raw=False` polishes them.
        `sprout=(count, length)` grows that many small prisms per square metre (times g) out of each cut face.
        """
        stone, g, first = stone if solo else stone.half(), self.g, len(self.parts)
        pick = lambda v, tag: v.get(tag, v.get("")) if isinstance(v, dict) else v
        for i, loop in stone.faces.items():
            tag = stone.tags[i]
            if tag == OPEN:
                continue
            n = stone.planes[i][0]
            if tag == "skin":
                tag = "top" if n[2] > .5 else "belly" if n[2] < -.5 else "bow" if n[0] > .7 else "stern" if n[0] < -.7 else "side"
            coat = pick(mats, tag) or (self.crystal if tag == CUT else mat or self.mat)
            if tag == CUT and raw is not False:
                self.druse(stone, i, coat, c * g, base * g, grit * g, rough * g, reach * g, name + "Raw", density * .8)
                if sprout:
                    self.sprouts(stone, i, coat, sprout[0] / g ** 2, sprout[1] * g, grit * g, name + "Sprout", solo)
                continue
            f = self.facet_frame(stone, i)
            view = Facet(f, [f.local(p) for p, _ in loop], tag, g, self.metal, [stone.tags[j] == OPEN for _, j in loop])
            marks = pick(inlay, tag)
            self.facet(stone, i, f, coat, c * g, base * g, [(w * g, h * g) for w, h in pick(relief, tag) or ()], tuple(marks(view) or ()) if marks else (), name, density)
        if solo:
            for part in self.parts[first:]:
                part.style["solo"] = True
        return stone

    def facet_frame(self, stone, i):
        loop, n = [p for p, _ in stone.faces[i]], stone.planes[i][0]
        return Frame(sum(loop) / len(loop), (1, 0, 0) if abs(n[0]) < .95 else (0, 1, 0), n)

    def rings(self, stone, i, c, base):
        """Corner rings of one plate: buried, shared ridge, and the scale that kept them valid."""
        loop, (n, d) = stone.faces[i], stone.planes[i]
        f, m = self.facet_frame(stone, i), len(loop)
        outline = [f.local(p) for p, _ in loop]

        def sunk(s):
            """Every corner moved inward past all facets that meet there, so neighbours share the same point."""
            out = []
            for p, _ in loop:
                meet = [(n_, e, t == OPEN) for (n_, e), t in zip(stone.planes, stone.tags) if abs(n_ @ p - e) < 1e-5]
                A = np.array([n_ * (1e3 if o else 1.) for n_, _, o in meet])
                way = np.linalg.lstsq(A, np.array([0. if o else -1. for *_, o in meet]), rcond=None)[0]
                if (np.array([n_ for n_, _, o in meet if not o]) @ way).max() > -.15:
                    way = unit(stone.centre - p)
                    way = way * (1, 0, 1) if any(o for *_, o in meet) else way
                q = p + way * s
                if any(o for *_, o in meet):
                    q[1] = 0.
                out.append(q)
            return out

        def valid(pts):
            q = [f.local(p) for p in pts]
            return all((b[0] - a[0]) * (v[0] - u[0]) + (b[1] - a[1]) * (v[1] - u[1]) > 1e-8 for a, b, u, v in zip(outline, outline[1:] + outline[:1], q, q[1:] + q[:1]))
        for _ in range(12):
            if valid(sunk(base)):
                break
            base *= .6
        ridge = min(c * .25, base * .5)
        return f, outline, sunk(base), sunk(ridge)

    @staticmethod
    def unfold(outline):
        """Turn an outline so its bounding box is smallest, which packs slim triangles well."""
        best = None
        for a, b in zip(outline, outline[1:] + outline[:1]):
            t = -atan2(b[1] - a[1], b[0] - a[0])
            q = [(p[0] * cos(t) - p[1] * sin(t), p[0] * sin(t) + p[1] * cos(t)) for p in outline]
            size = np.ptp([p[0] for p in q]) * np.ptp([p[1] for p in q])
            if best is None or size < best[0]:
                best = (size, t)
        t = best[1]
        return lambda p: (p[0] * cos(t) - p[1] * sin(t), p[0] * sin(t) + p[1] * cos(t))

    def facet(self, stone, i, f, mat, c, base, relief, marks, name, density):
        """One closed plate: buried ring, ridge shared with its neighbours, bevel, relief steps and cap."""
        loop = stone.faces[i]
        fixed = [stone.tags[j] == OPEN for _, j in loop]
        _, outline, low, ridge = self.rings(stone, i, c, max([base] + [.04 - 1.2 * h for _, h in relief]))
        floor = .85 * max((p - f.o) @ f.n for p in low)  # Relief stays above the buried side of the plate.
        m, flat = len(loop), self.unfold(outline)
        top = None
        while top is None:
            top = shrink(outline, [0. if x else c for x in fixed])
            c *= .6
        c /= .6
        levels = [(top, 0.)]
        for w, h in relief:
            q = shrink(outline, [0. if x else w for x in fixed])
            if w > c and q and abs(area2(q)) > .004 * area2(outline) and h > floor:
                levels.append((q, h))

        def build(fine):
            s = Shape()
            put = lambda pts: [s.verts.append(vec(p)) or len(s.verts) - 1 for p in pts]
            if fine:
                rows = [put(low), put(ridge)] + [put([f.at(u, v, h) for u, v in q]) for q, h in levels]
                wide = shrink(top, [0. if x else -c for x in fixed]) or outline
                maps = [None, [flat(p) for p in wide]] + [[flat(p) for p in q] for q, _ in levels]
            else:
                rows, maps = [put(low), put([p for p, _ in loop])], [None, [flat(p) for p in outline]]
            for r in range(len(rows) - 1):
                for k in range(m):
                    if fixed[k]:
                        continue
                    j = (k + 1) % m
                    idx = (rows[r][k], rows[r][j], rows[r + 1][j], rows[r + 1][k])
                    if maps[r] is None:
                        s.face(idx, ((0, 0), (1, 0), (1, 1), (0, 1)), HIDDEN)
                    else:
                        s.face(idx, (maps[r][k], maps[r][j], maps[r + 1][j], maps[r + 1][k]), 0)
            s.face(rows[-1], maps[-1], 0)
            s.face(rows[0][::-1], [(0, 0)] * m, HIDDEN)
            return s
        return self.add(name, mat, [build(True), build(False)], kind="plate", frame=f, outline=outline, height=c, chamfer=c, density=density, style={"decals": marks})

    def druse(self, stone, i, mat, c, base, grit, rough, reach, name, density):
        """Broken crystal on a cut face: a jagged triangle sheet that starts exactly on the shared ridge."""
        loop = stone.faces[i]
        fixed = [stone.tags[j] == OPEN for _, j in loop]
        f, outline, low, ridge = self.rings(stone, i, c, max(base, rough * 1.6))
        q, m = [f.local(p) for p in ridge], len(loop)
        depth, floor = (ridge[0] - f.o) @ f.n, .7 * min((a - b) @ f.n for a, b in zip(ridge, low))
        flat = self.unfold(q)
        area = area2(q)
        grit = max(grit, (area / 700) ** .5)
        rim, sides = [], []
        for k in range(m):
            a, b = q[k], q[(k + 1) % m]
            L = hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(round(L / (grit * 1.25))))
            for j in range(n):
                t = j / n
                rim.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, t * (1 - t) * L, (b[1] - a[1]) / L, -(b[0] - a[0]) / L))
                sides.append(k)
        inside, us, vs = [], [p[0] for p in q], [p[1] for p in q]
        row, v = 0, min(vs) + grit * .3
        while v < max(vs):
            u = min(us) + grit * (.25 + .5 * (row % 2))
            while u < max(us):
                p = (u + self.rng.uniform(-.34, .34) * grit, v + self.rng.uniform(-.30, .30) * grit)
                far = min(((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(q, q[1:] + q[:1]))
                if far > grit * .38:
                    inside.append((*p, far))
                u += grit
            v, row = v + grit * .87, row + 1
        r = len(rim)
        for bulge in (2e-3, 3e-4, .01, .04):  # A slight outward bow keeps rows of rim points on the hull.
            P = np.array([(a + d * bulge * nx, b + d * bulge * ny) for a, b, d, nx, ny in rim] + [(a, b) for a, b, _ in inside])
            tris = _delaunay(P)
            if len(tris) == 2 * len(inside) + r - 2:
                break
        else:
            inside, P = [], P[:r]
            tris = [(0, k, k + 1) for k in range(1, r - 1)]
        s = Shape()
        for a, b, *_ in rim:
            s.verts.append(f.at(a, b, depth))
        for a, b, far in inside:
            peak = self.rng.random()
            h = rough * (self.rng.uniform(.35, 1.) if peak > .55 else -self.rng.uniform(.3, 1.)) * min(1., far / grit)
            s.verts.append(f.at(a, b, depth + max(h, -floor)))
        uv = [flat((a, b)) for a, b, *_ in rim] + [flat((a, b)) for a, b, _ in inside]
        for t in tris:
            a, b, d = (P[k] for k in t)
            if (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]) < 0:
                t = t[::-1]
            s.face(t, [uv[k] for k in t], 0)
        close = lambda s, rim_, sides_: self._skirt(s, rim_, sides_, fixed, low)
        close(s, list(range(r)), sides)
        thin = Shape()
        thin.verts = [vec(p) for p in ridge]
        thin.face(range(m), [flat(p) for p in q], 0)
        close(thin, list(range(m)), list(range(m)))
        return self.add(name, mat, [s, thin], kind="druse", frame=f, outline=outline, density=density, style={"reach": reach})

    def sprouts(self, stone, i, mat, count, length, grit, name="Sprout", solo=False):
        """Small leaning prisms on a cut face, tallest away from its rim."""
        f = self.facet_frame(stone, i)
        q = [f.local(p) for p, _ in stone.faces[i]]
        us, vs = [p[0] for p in q], [p[1] for p in q]
        for _ in range(min(260, int(count * area2(q) * 1.6) + 1)):
            u, v = self.rng.uniform(min(us), max(us)), self.rng.uniform(min(vs), max(vs))
            far = min(((b[0] - a[0]) * (v - a[1]) - (b[1] - a[1]) * (u - a[0])) / hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(q, q[1:] + q[:1]))
            p = f.at(u, v, -.3 * length)
            if far < grit * .5 or abs(p[1]) < grit and not solo:
                continue
            tall = length * self.rng.uniform(.45, 1.) * min(1., .5 + far / (4 * grit))
            lean = unit(f.n + f.u * self.rng.uniform(-.4, .4) + f.v * self.rng.uniform(-.4, .4))
            r = tall * self.rng.uniform(.14, .26)
            self.gem(Stone.column(p, p + lean * (tall + .3 * length), r, self.rng.choice((5, 6)), tip=r * self.rng.uniform(1., 2.2), phase=self.rng.random()), mat, name, far=False, density=.55, solo=solo)

    @staticmethod
    def _skirt(s, rim, sides, fixed, low):
        """Close a sheet below its rim. Edges on the mirror plane stay open."""
        base = len(s.verts)
        s.verts += [vec(p) for p in low]
        m = len(low)
        hid = lambda idx: s.face(idx, [(0, 0)] * len(idx), HIDDEN)
        for k in range(m):
            line = [rim[j] for j in range(len(rim)) if sides[j] == k]
            line.append(rim[(rim.index(line[-1]) + 1) % len(rim)])
            a, b = base + k, base + (k + 1) % m
            if fixed[k]:
                # The chain on Y=0 stays open; its corners still meet the buried ring.
                continue
            hid((a, b, line[-1]))
            for p, q in zip(line, line[1:]):
                hid((a, q, p))
        hid(tuple(range(base, base + m))[::-1])

    def gem(self, stone, mat=None, name="Gem", far=True, density=1., solo=False, **style):
        """Whole stone as one simple part without plates: shards, lenses and light sheets. `solo` draws it once, for parts placed around Y=0."""
        stone = stone if solo else stone.half()
        s = Shape()

        def index(p):  # Corners within a tenth of a millimetre are one corner.
            for j, q in enumerate(s.verts):
                if np.abs(q - p).max() < 1e-4:
                    return j
            s.verts.append(vec(p))
            return len(s.verts) - 1
        island = 0
        for i, loop in stone.faces.items():
            if stone.tags[i] == OPEN:
                continue
            f = self.facet_frame(stone, i)
            q = [f.local(p) for p, _ in loop]
            flat = self.unfold(q)
            ids = [index(p) for p, _ in loop]
            keep = [j for j in range(len(ids)) if ids[j] != ids[j - 1]]
            if len(keep) > 2:
                s.face([ids[j] for j in keep], [flat(q[j]) for j in keep], island)
                island += 1
        if solo:
            style["solo"] = True
        return self.add(name, mat or self.crystal, [s, s if far else None], kind="gem", density=density, style=style)

    def light(self, whole, p, n, deep=.3, thick=.08, mat="oz_glow", name="Light"):
        """Sheet of light inside a split of the uncut stone `whole`, set back `deep` from its outline."""
        p, n, t = vec(p), unit(n), thick * self.g / 2
        sheet = whole.half().grown(-deep * self.g).cut(p + n * t, n).cut(p - n * t, -n)
        return self.gem(sheet, mat, name, density=.5) if sheet.solid else None

    def split(self, whole, p, n, gap=.2, deep=.3, thick=.08, **kw):
        """Cut `whole` with a lit gap. Returns both pieces for further cuts or for `stone`."""
        self.light(whole, p, n, deep, thick, **kw)
        return whole.split(p, n, gap * self.g)

    # -- Fittings --
    def shard(self, tip, length, w=.14, h=None, mat="stone_obsidian", lit=True, sides=4, waist=.38, name="Shard", axis=(1, 0, 0), **kw):
        """Free-floating splinter that points along `axis`, with a light in its tip. `tip` is the foremost point."""
        tip, ax, h = vec(tip), unit(axis), h or w * 1.3
        up = vec(0, 0, 1) if abs(ax[2]) < .9 else vec(1, 0, 0)
        side = unit(np.cross(up, ax))
        up = np.cross(ax, side)
        ring = lambda o, k, t=0.: [o + side * (cos(a) * w * k) + up * (sin(a) * h * k) for a in (t + i * tau / sides for i in range(sides))]
        mid = tip - ax * length * waist
        body = Stone.hull(ring(tip - ax * length * .10, .24) + ring(mid, 1.) + ring(tip - ax * length * .86, .62) + [tip - ax * length])
        self.stone(body, mat, name, c=min(.012, w * .1 / self.g), base=.03, **kw)
        if lit:
            self.gem(Stone.hull(ring(tip - ax * length * .115, .20) + [tip, tip - ax * length * .2]), "oz_glow", name + "Tip", density=.7)
        return tip

    def outline(self, r, sides, turn=0.):
        return [(r * cos(a), r * sin(a)) for a in (turn + i * tau / sides for i in range(sides))]

    def drive(self, exit_, r=.5, length=None, sides=6, turn=None, mat="stone_obsidian", metal=None, name="Drive", spindle=1.3):
        """Glowing crystal cluster recessed in a hexagonal or triangular cut. `exit_` is the rear centre.

        `spindle` is the length of the pointed stone ahead of the housing, in radii; 0 leaves it out.
        """
        o, length = vec(exit_), length or r * 1.5
        solo = {"solo": True} if abs(o[1]) < 1e-6 else {}
        turn = (pi / 6 if sides == 6 else pi / 2) if turn is None else turn
        f = Frame(o + vec(length, 0, 0), (0, 1, 0), (-1, 0, 0))
        mouth, throat, lip = self.outline(r * 1.22, sides, turn), self.outline(r, sides, turn), self.outline(r * 1.10, sides, turn)
        self.ring(f, mouth, self.outline(r * 1.04, sides, turn), length * .86, .05 * r, mat, name + "Mouth", base=0., far=True, **solo)
        self.ring(f, lip, throat, length, .03 * r, "inlay_" + (metal or self.metal), name + "Lip", base=0., far=True, **solo)
        self.plate(f, self.outline(r * 1.02, sides, turn), .06 * r, .01 * r, "crystal_violet", name + "Floor", base=.02, far=True, **solo)
        if spindle:
            # Cut stone that closes the housing toward the bow.
            back = [f.at(u, v, 0) for u, v in mouth]
            nose = o + vec(length + r * spindle, 0, 0)
            self.stone(Stone.hull(back + [nose + (p - f.o) * .10 for p in back]), mat, name + "Spindle", c=.02 * r / self.g, base=.06 * r / self.g, solo=bool(solo), inlay=lambda v: v.nested(.10 * r / self.g, 1, w=.012))
        # A tall middle prism with six shorter ones around it, each sharpened toward the exit.
        k = .30 if sides == 6 else .24
        spots = [(0., 0., 1., 1.)] + [(.60 * r * cos(a) * (1 if sides == 6 else .62), .60 * r * sin(a) * (1 if sides == 6 else .62), .80, .68) for a in (turn + i * tau / 6 for i in range(6))]
        for y, z, size, tall in spots:
            p = f.at(y, z, .03 * r)
            q = p + f.n * (length * 1.04 * tall)
            self.gem(Stone.column(p, q, r * k * size, 6, tip=r * .34 * size, phase=turn), "oz_drive", name + "Crystal", solo=bool(solo), density=.8)
        return o

    def lens(self, o, r=.3, depth=.5, aim=(1, 0, 0), sides=6, mat="oz_lens", metal=None, up=(0, 0, 1), bezel=True, stretch=1.):
        """Faceted violet eye: a cut gem in a thin metal setting, centred on `o`. `stretch` lengthens it along `up`."""
        o, ax = vec(o), unit(aim)
        solo = abs(o[1]) < 1e-6 and abs(ax[1]) < 1e-6
        v = unit(vec(up) - ax * (vec(up) @ ax))
        f = Frame(o, np.cross(v, ax), ax)
        turn = pi / 6 if sides == 6 else 0. if stretch != 1 else pi / 4
        form = lambda k: [(a, b * stretch) for a, b in self.outline(r * k, sides, turn)]
        ring = lambda k, h: [f.at(a, b, h) for a, b in form(k)]
        self.gem(Stone.hull(ring(.96, 0) + ring(.60, depth * r) + ring(.5, -.6 * r)), mat, "Lens", solo=solo)
        if bezel:
            kw = {"solo": True} if solo else {}
            self.ring(f, form(1.24), form(.98), .12 * r, .03 * r, "inlay_" + (metal or self.metal), "Bezel", base=.25 * r, far=True, **kw)
        return f

    def debris(self, p, q, n=6, size=.06, spread=.05, mat=None):
        """Small splinters hanging in a gap between two points."""
        p, q = vec(p), vec(q)
        for i in range(n):
            o = p + (q - p) * ((i + self.rng.uniform(.2, .8)) / n) + vec(*(self.rng.uniform(-spread, spread) for _ in range(3)))
            ax = unit(vec(*(self.rng.uniform(-1, 1) for _ in range(3))) + 1e-3)
            s = size * self.rng.uniform(.5, 1.2)
            self.gem(Stone.column(o - ax * s, o + ax * s * 1.3, s * .42, self.rng.choice((3, 4, 5)), tip=s * .9, tail=s * .5), mat or self.crystal, "Splinter", far=False, density=.6)
