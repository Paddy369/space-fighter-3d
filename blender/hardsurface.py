"""Hard-surface modelling kit for hand-authored Terran hulls.

Every builder adds closed parts with exact, distortion-free UV islands measured
in metres. Both detail levels share those islands, so one texture set fits both.
Only the port half (+Y) is modelled. `unique` parts also get their own starboard
copy with separate texture space, which keeps lettering readable on both sides.
No bpy here: blender/terran_hull.py turns a Kit into meshes.
"""

from dataclasses import dataclass, field
from math import atan2, cos, hypot, pi, sin, sqrt, tau
import random

import numpy as np


def vec(*a):
    return np.array(a[0] if len(a) == 1 else a, dtype=float)


def unit(a):
    a = vec(a)
    size = np.linalg.norm(a)
    if not size > 1e-12:
        raise ValueError("Degenerate direction")
    return a / size


def area2(poly):
    return .5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))


def ccw(poly):
    poly = [(float(a), float(b)) for a, b in poly]
    return poly if area2(poly) > 0 else poly[::-1]


def inset(poly, d):
    """Offset each edge of a convex polygon inward by d. None when it vanishes."""
    poly = ccw(poly)
    n = len(poly)
    lines = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        size = hypot(dx, dy)
        nx, ny = -dy / size, dx / size
        lines.append((nx, ny, nx * a[0] + ny * a[1] + d))
    out = []
    for i in range(n):
        (a, b, c), (e, f, g) = lines[i - 1], lines[i]
        det = a * f - b * e
        if abs(det) < 1e-6:
            return None
        out.append(((c * f - b * g) / det, (a * g - c * e) / det))
    if d > 0:
        for i in range(n):
            p, q = poly[i], poly[(i + 1) % n]
            r, s = out[i], out[(i + 1) % n]
            if (q[0] - p[0]) * (s[0] - r[0]) + (q[1] - p[1]) * (s[1] - r[1]) <= 1e-9:
                return None
    return out


def clip(poly, nx, ny, c):
    """Keep the part of a convex polygon where nx*x + ny*y <= c."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        dp, dq = nx * p[0] + ny * p[1] - c, nx * q[0] + ny * q[1] - c
        if dp <= 1e-9:
            out.append(p)
        if (dp < -1e-9 and dq > 1e-9) or (dp > 1e-9 and dq < -1e-9):
            t = dp / (dp - dq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    clean = []
    for p in out:
        if not clean or hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-4:
            clean.append(p)
    if len(clean) > 1 and hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-4:
        clean.pop()
    return clean if len(clean) >= 3 and abs(area2(clean)) > 1e-5 else None


def rect(u, v, w, h):
    return [(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)]


def rounded(u, v, w, h, r, n=1):
    """Rectangle with cut (n=1) or rounded (n>1) corners."""
    out = []
    for k, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        cx, cy = u + sx * (w / 2 - r), v + sy * (h / 2 - r)
        for i in range(n + 1):
            a = -pi / 2 + k * pi / 2 + i / n * pi / 2
            out.append((cx + r * cos(a), cy + r * sin(a)))
    return out


def ngon(u, v, r, n, phase=0.):
    return [(u + r * cos(phase + i * tau / n), v + r * sin(phase + i * tau / n)) for i in range(n)]


class Frame:
    """Local metric axes on a surface. Slightly twisted quads keep their bilinear height."""

    def __init__(self, origin, u, n, warp=None):
        self.o, self.n = vec(origin), unit(n)
        u = vec(u)
        self.u = unit(u - self.n * np.dot(u, self.n))
        self.v = np.cross(self.n, self.u)
        self.warp = warp

    def at(self, u, v, h=0.):
        if self.warp is not None:
            h = h + float(np.dot(self.warp, (1., u, v, u * v)))
        return self.o + self.u * u + self.v * v + self.n * h

    def local(self, p):
        d = vec(p) - self.o
        return float(d @ self.u), float(d @ self.v)

    def moved(self, u=0., v=0., h=0.):
        return Frame(self.at(u, v, h), self.u, self.n)


def facet(points, toward, along=(1, 0, 0)):
    """Frame and outline for three or four corner points, facing away from `toward`."""
    pts = [vec(p) for p in points]
    centre = sum(pts) / len(pts)
    n = np.zeros(3)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += np.cross(a - centre, b - centre)
    n = unit(n)
    if n @ (centre - vec(toward)) < 0:
        n = -n
    if abs(unit(along) @ n) > .99:
        along = (0, 1, 0)  # Faces across the ship have no forward direction.
    frame = Frame(centre, along, n)
    outline = [frame.local(p) for p in pts]
    if len(pts) == 4:
        rows = np.array([(1., u, v, u * v) for u, v in outline])
        height = np.array([(p - centre) @ n for p in pts])
        if np.abs(height).max() > 1e-4 and np.linalg.cond(rows) < 1e6:
            frame.warp = np.linalg.solve(rows, height)
    return frame, ccw(outline)


@dataclass
class Shape:
    """One detail level of a part: loops carry an island index and a UV in metres."""
    verts: list = field(default_factory=list)
    faces: list = field(default_factory=list)
    uvs: list = field(default_factory=list)
    island: list = field(default_factory=list)
    smooth: list = field(default_factory=list)

    def face(self, idx, uv, island, smooth=False):
        self.faces.append(tuple(idx))
        self.uvs.append([(float(a), float(b)) for a, b in uv])
        self.island.append(island)
        self.smooth.append(smooth)

    def orient(self):
        """Flip inward shells. Parts cut open on Y=0 still measure correctly from the origin."""
        v = np.array(self.verts)
        volume = 0.
        for f in self.faces:
            for i in range(1, len(f) - 1):
                volume += v[f[0]] @ np.cross(v[f[i]], v[f[i + 1]])
        if volume < 0:
            self.faces = [f[::-1] for f in self.faces]
            self.uvs = [u[::-1] for u in self.uvs]


@dataclass
class Part:
    name: str
    mat: str
    lods: list
    kind: str = "solid"
    frame: Frame = None
    outline: list = None
    height: float = 0.
    chamfer: float = 0.
    density: float = 1.
    unique: bool = False
    side: int = 1
    style: dict = field(default_factory=dict)

    def starboard(self):
        """Mirrored copy that owns its own texture space."""
        flip = vec(1, -1, 1)
        lods = []
        for s in self.lods:
            lods.append(s and Shape([p * flip for p in s.verts], [f[::-1] for f in s.faces],
                                    [u[::-1] for u in s.uvs], list(s.island), list(s.smooth)))
        frame, outline = None, None
        if self.frame:
            frame = Frame(self.frame.o * flip, self.frame.u * flip, self.frame.n * flip, self.frame.warp)
            frame.v = self.frame.v * flip
            outline = self.outline
        return Part(self.name + "_R", self.mat, lods, self.kind, frame, outline, self.height, self.chamfer,
                    self.density, True, -1, dict(self.style))


class Body:
    """Smooth streamlined volume given by superellipse sections along X.

    `keys` maps x to (half width, top z, bottom z, widest z, top power, bottom power).
    Power 2 is an ellipse and 5 is nearly a box. Around a section, t runs by arc
    length from 0 (top centre) through the outer side to 1 (bottom centre), then on to
    2 on the inner side. Bodies centred on Y=0 only use 0 to 1; the mirror does the rest.
    """

    def __init__(self, keys, y=0.):
        self.y = y
        self.xs = np.array(sorted(keys), dtype=float)
        # An optional seventh value shifts the section sideways, which bends the body in plan.
        self.rows = np.array([tuple(keys[x]) + (0.,) * (7 - len(keys[x])) for x in self.xs], dtype=float)
        # Monotone cubic slopes keep the profile free of overshoot.
        h = np.diff(self.xs)[:, None]
        d = np.diff(self.rows, axis=0) / h
        m = np.zeros_like(self.rows)
        m[0], m[-1] = d[0], d[-1]
        for i in range(1, len(self.xs) - 1):
            a, b = d[i - 1], d[i]
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            with np.errstate(divide="ignore", invalid="ignore"):
                m[i] = np.where(a * b > 0, (w1 + w2) / (w1 / a + w2 / b), 0.)
        self.slopes, self.cache = m, {}

    def keys(self, x):
        i = int(np.clip(np.searchsorted(self.xs, x) - 1, 0, len(self.xs) - 2))
        h = self.xs[i + 1] - self.xs[i]
        t = float(np.clip((x - self.xs[i]) / h, 0, 1))
        return ((1 + 2 * t) * (1 - t) ** 2 * self.rows[i] + t * (1 - t) ** 2 * h * self.slopes[i]
                + t * t * (3 - 2 * t) * self.rows[i + 1] + t * t * (t - 1) * h * self.slopes[i + 1])

    def section(self, x):
        """Outer half outline and its arc length table."""
        key = round(float(x), 5)
        if key not in self.cache:
            w, top, low, mid, p, q, _ = self.keys(x)
            a = np.linspace(0, pi, 181)
            c, s = np.cos(a), np.sin(a)
            power = np.where(c >= 0, p, q)
            y = w * np.abs(s) ** (2 / power)
            z = np.where(c >= 0, mid + (top - mid) * np.abs(c) ** (2 / power), mid + (low - mid) * np.abs(c) ** (2 / power))
            y[0] = y[-1] = 0.
            run = np.concatenate(([0.], np.cumsum(np.hypot(np.diff(y), np.diff(z)))))
            self.cache[key] = (y, z, run / run[-1], run[-1])
        return self.cache[key]

    def girth(self, x):
        return self.section(x)[3]

    def on(self, x, t):
        y, z, run, _ = self.section(x)
        k = t % 2.
        side = 1. if k <= 1. else -1.
        k = k if k <= 1. else 2. - k
        return vec(x, self.y + self.keys(x)[6] + side * np.interp(k, run, y), np.interp(k, run, z))

    def normal(self, x, t):
        dx, dt = .02, .012
        lo, hi = max(x - dx, self.xs[0]), min(x + dx, self.xs[-1])
        along = self.on(hi, t) - self.on(lo, t)
        around = self.on(x, t + dt) - self.on(x, t - dt)
        n = unit(np.cross(around, along))
        return n if n @ (self.on(x, t) - self.middle(x)) > 0 else -n

    def middle(self, x):
        row = self.keys(x)
        return vec(x, self.y + row[6], row[3])

    def at(self, x, t, h=0.):
        p = self.on(x, t) + self.normal(x, t) * h if h else self.on(x, t)
        if self.y == 0. and t in (0., 1.):
            p[1] = 0.
        return p

    def frame(self, x, t, h=0.):
        """Tangent frame for equipment: u forward along the surface, n outward."""
        lo, hi = max(x - .05, self.xs[0]), min(x + .05, self.xs[-1])
        return Frame(self.at(x, t, h), self.on(hi, t) - self.on(lo, t), self.normal(x, t))

    def arc(self, x, r, a0=0., a1=180., step_=12.):
        """Body coordinates of a plan-view circle around (x, 0), for ring seams on domes. Angles run from +X."""
        m = max(2, int(abs(a1 - a0) / step_) + 1)
        pts = []
        for a in np.radians(np.linspace(a0, a1, m)):
            px = float(np.clip(x + r * cos(a), self.xs[0], self.xs[-1]))
            pts.append((px, self.t_of(px, y=min(r * sin(a), self.keys(px)[0] * .999))))
        return tuple(pts)

    def t_of(self, x, y=None, z=None):
        """Section coordinate on the outer side nearest to a given Y (upper half) or Z."""
        ys, zs, run, _ = self.section(x)
        if z is not None:
            return float(run[np.argmin(abs(zs - z))])
        half = len(run) // 2
        return float(run[:half][np.argmin(abs(ys[:half] + self.y + self.keys(x)[6] - y))])


HIDDEN = -1  # Faces buried in another part share one tiny swatch.


def _plate_shape(frame, poly, h, c, base, bottom, chamfered):
    s = Shape()
    n = len(poly)
    top = inset(poly, c) if c else None
    if top is None:
        chamfered = False
        c = 0.
    low = [len(s.verts) + i for i in range(n)]
    s.verts += [frame.at(u, v, -base) for u, v in poly]
    if chamfered:
        rim = [len(s.verts) + i for i in range(n)]
        s.verts += [frame.at(u, v, h - c) for u, v in poly]
        cap = [len(s.verts) + i for i in range(n)]
        s.verts += [frame.at(u, v, h) for u, v in top]
        face = top
    else:
        rim = cap = [len(s.verts) + i for i in range(n)]
        s.verts += [frame.at(u, v, h) for u, v in poly]
        face = poly
    s.face(cap, face, 0)
    slope = c * sqrt(2) if c else 0.
    wall = h - c + base
    for i in range(n):
        j = (i + 1) % n
        a, b = poly[i], poly[j]
        ta, tb = (top or poly)[i], (top or poly)[j]
        dx, dy = b[0] - a[0], b[1] - a[1]
        size = hypot(dx, dy)
        ox, oy = dy / size, -dx / size

        def out(p, q, d):
            # Drop p on the line through the cap edge, then step outward by the unfolded depth.
            k = (q[0] - p[0]) * ox + (q[1] - p[1]) * oy
            return p[0] + ox * (k + d), p[1] + oy * (k + d)

        if chamfered:
            s.face((rim[i], rim[j], cap[j], cap[i]), (out(a, ta, slope), out(b, tb, slope), tb, ta), 0)
        ra, rb = (out(a, ta, slope), out(b, tb, slope)) if top else (a, b)
        s.face((low[i], low[j], rim[j], rim[i]),
               (out(a, ta, slope + wall), out(b, tb, slope + wall), ra, rb)[:2] + (rb, ra), 0)
    under = [(u, -v) for u, v in poly[::-1]]
    s.face(low[::-1], under, 1 if bottom else HIDDEN)
    return s  # Wound outward already. `orient()` misjudges thin twisted panels.


class Kit:
    def __init__(self, seed=7, g=1., tints=("shade", "light")):
        """`g` scales generated surface details for larger ships. `tints` colours their paint patches."""
        self.g, self.tints = g, tints
        self.follow = False  # Katuri limbs also subdivide along their path.
        self.lines = layout  # Panel-line generator for covers and panels.
        self.parts = []
        self.rng = random.Random(seed)
        self.counts = {}
        self.prefix = ""

    def add(self, name, mat, lods, **kw):
        label = self.prefix + name
        self.counts[label] = self.counts.get(label, 0) + 1
        part = Part(f"{label}_{self.counts[label]:03}", mat, lods, **kw)
        self.parts.append(part)
        return part

    # -- Flat work ---------------------------------------------------------
    def plate(self, frame, poly, h, c=.012, mat="hull", name="Plate", base=.02, far=True,
              bottom=False, density=1., unique=False, **style):
        poly = ccw(poly)
        lods = [_plate_shape(frame, poly, h, c, base, bottom, True),
                _plate_shape(frame, poly, h, c, base, bottom, False) if far else None]
        return self.add(name, mat, lods, kind="plate", frame=frame, outline=poly, height=h, chamfer=c,
                        density=density, unique=unique, style=style)

    def box(self, lo, hi, c=.03, mat="dark", name="Box", up=None, along=None, **kw):
        lo, hi = vec(lo), vec(hi)
        # Unfold around the thinnest axis, which keeps the net compact in the atlas.
        axes = np.argsort(abs(hi - lo))
        up = np.eye(3)[axes[0]] if up is None else up
        along = np.eye(3)[axes[2]] if along is None else along
        mid, half = (lo + hi) / 2, abs(hi - lo) / 2
        frame = Frame(mid, along, up)
        w, h, d = (abs(half @ abs(a)) for a in (frame.u, frame.v, frame.n))
        frame.o = mid - frame.n * d
        cut = kw.pop("cut", 0.)
        poly = rounded(0, 0, 2 * w, 2 * h, cut) if cut else rect(0, 0, 2 * w, 2 * h)
        return self.plate(frame, poly, 2 * d, c, mat, name, base=0., bottom=kw.pop("bottom", True), **kw)

    def ring(self, frame, outer, inner, h, c=.01, mat="dark", name="Bezel", base=.02, far=False, density=1., **style):
        """Raised frame between two outlines with matching corner counts."""
        outer, inner = ccw(outer), ccw(inner)
        n = len(outer)
        s = Shape()
        top_o, top_i = inset(outer, c), inset(inner, -c)

        def row(poly, z):
            start = len(s.verts)
            s.verts.extend(frame.at(u, v, z) for u, v in poly)
            return [start + i for i in range(n)]
        lo, ro, to = row(outer, -base), row(outer, h - c), row(top_o, h)
        ti, ri, li = row(top_i, h), row(inner, h - c), row(inner, -base)
        grow = c * sqrt(2)
        wide, wider = inset(top_o, -grow), inset(top_o, -(grow + h - c + base))
        tight = inset(top_i, min(grow, c)) or top_i
        for i in range(n):
            j = (i + 1) % n
            s.face((to[i], to[j], ti[j], ti[i]), (top_o[i], top_o[j], top_i[j], top_i[i]), 0)
            s.face((ro[i], ro[j], to[j], to[i]), (wide[i], wide[j], top_o[j], top_o[i]), 0)
            s.face((lo[i], lo[j], ro[j], ro[i]), (wider[i], wider[j], wide[j], wide[i]), 0)
            s.face((ti[i], ti[j], ri[j], ri[i]), (top_i[i], top_i[j], tight[j], tight[i]), 0)
            s.face((li[j], li[i], lo[i], lo[j]), ((0, 0), (1, 0), (1, 1), (0, 1)), HIDDEN)
        run = 0.
        depth = h - c + base
        for i in range(n):
            j = (i + 1) % n
            size = hypot(inner[j][0] - inner[i][0], inner[j][1] - inner[i][1])
            s.face((ri[i], ri[j], li[j], li[i]), ((run, 0), (run + size, 0), (run + size, depth), (run, depth)), 1)
            run += size
        return self.add(name, mat, [s, s if far else None], kind="ring", frame=frame, outline=outer, height=h,
                        chamfer=c, density=density, style=style)

    # -- Panel layouts -----------------------------------------------------
    def split(self, poly, size, keep=.15, ratios=(.36, .42, .5, .58, .64), depth=6):
        """Divide a convex outline into staggered convex panels no longer than `size`."""
        us, vs = [p[0] for p in poly], [p[1] for p in poly]
        w, h = max(us) - min(us), max(vs) - min(vs)
        su, sv = size
        ru, rv = w / su, h / sv
        if depth == 0 or max(ru, rv) < 1. or (max(ru, rv) < 1.7 and self.rng.random() < keep):
            return [poly]
        t = self.rng.choice(ratios)
        if ru >= rv:
            k = min(us) + w * t
            cut = clip(poly, 1, 0, k), clip(poly, -1, 0, -k)
        else:
            k = min(vs) + h * t
            cut = clip(poly, 0, 1, k), clip(poly, 0, -1, -k)
        out = []
        for piece in cut:
            if piece:
                out += self.split(piece, size, keep, ratios, depth - 1)
        return out

    def armour(self, frame, poly, size=(1.6, .9), mats=None, h=.014, **kw):
        """One engraved panel whose finish is drawn from weighted `mats`."""
        mats = mats or {"hull_skin": 1}
        mat = self.rng.choices(list(mats), list(mats.values()))[0]
        return self.panel(frame, poly, mat, size, h=h, **kw)

    # -- Fine skins --------------------------------------------------------
    def panel(self, frame, poly, mat="hull_skin", size=(1.25, .8), h=.014, c=.005, name="Panel", base=.05, seams=None, decals=(),
              busy=1., g=None, tints=None, jog=.5, lines=None, **kw):
        """One thin plate for a whole facet. Panel lines and service details are engraved by the painter."""
        g, tints = g or self.g, tints or self.tints
        poly = ccw(poly)
        us, vs = [p[0] for p in poly], [p[1] for p in poly]
        box = (min(us), max(us), min(vs), max(vs))
        edges = list(zip(poly, poly[1:] + poly[:1]))

        def fits(u, v):
            return all((b[0] - a[0]) * (v - a[1]) - (b[1] - a[1]) * (u - a[0]) > .05 * g * hypot(b[0] - a[0], b[1] - a[1]) for a, b in edges)
        lines, cells = (lines or self.lines)(self.rng, box, size, jog) if seams is None else (list(seams), [])
        small = min(hypot(q[0] - p[0], q[1] - p[1]) for p, q in edges)
        return self.plate(frame, poly, h, min(c, small * .2), mat, name, base=base, seams=tuple(lines),
                          decals=tuple(dress(self.rng, cells, g, busy, tints, fits)) + tuple(decals), **kw)

    def facets(self, rows, edges=None, mat="hull_skin", closed=False, core="under", mats=None, decals=None, middle=None, along=(1, 0, 0), **kw):
        """Core plus one panel per facet between matching sections. `mats` and `decals` override by edge.

        Decal positions are (x, y or z) in ship space: z on steep facets, y on level ones.
        """
        rows = [[vec(p) for p in row] for row in rows]
        if core:
            # Sections that do not start on the mirror plane need a closed core.
            self.loft(rows, core, "Core", closed=closed or rows[0][0][1] > 1e-6)
        n = len(rows[0])
        if middle is None:
            middle = sum(sum(row) / n for row in rows) / len(rows)
            if not closed:
                middle[1] = 0.
        made = []
        for a, b in zip(rows, rows[1:]):
            # The winding of the section tells outside from inside, also in notches and channels.
            turn = sum(np.cross(p - a[0], q - a[0]) for p, q in zip(a[1:], a[2:]))
            size_ = np.linalg.norm(turn)
            for i in edges if edges is not None else range(n if closed else n - 1):
                j = (i + 1) % n
                out = np.cross(a[j] - a[i], turn)
                solid = size_ > .02 * max(np.linalg.norm(p - a[0]) for p in a) ** 2 and np.linalg.norm(out) > 1e-9
                f, poly = facet((a[i], b[i], b[j], a[j]), (a[i] + b[i] + b[j] + a[j]) / 4 - unit(out) if solid else middle, along)
                own = []
                for kind, x, t, *rest in (decals or {}).get(i, ()):
                    if min(a[i][0], a[j][0]) <= x <= max(b[i][0], b[j][0]):
                        k = 2 if abs(f.n[2]) < .6 else 1
                        u = x - f.o[0]
                        v = (t - f.o[k] - u * f.u[k]) / f.v[k]
                        own.append((kind, u, v, *rest))
                made.append(self.panel(f, poly, (mats or {}).get(i, mat), decals=own, **kw))
        return made

    def cover(self, body, rear, front, t0, t1, mat="hull_skin", size=(1.3, .9), h=.012, c=.005, name="Skin", decals=(), seams=(), busy=1., g=None,
              tints=None, jog=.5, lines=None, **kw):
        """Curved `sheet` with generated panel lines. Decals use body coordinates (x, t)."""
        g, tints = g or self.g, tints or self.tints
        lo = lambda e, f: float(e) if np.isscalar(e) else f(p[1] for p in e)
        x0, x1 = lo(rear, min), lo(front, max)
        girth = float(np.mean([body.girth(x) for x in np.linspace(x0, x1, 7)]))
        lines, cells = (lines or self.lines)(self.rng, (x0, x1, t0 * girth, t1 * girth), size, jog)
        flat_ = lambda path: tuple((u, v / girth) for u, v in path)
        marks = tuple((kind, u, v / girth, *rest) for kind, u, v, *rest in dress(self.rng, cells, g, busy, tints))
        # Keep generated marks clear of lettering and repainted panels.
        busy_ = [(d[1], d[2], (len(d[4]) * .42 + .6) * d[3], 1.6 * d[3]) if d[0] == "text" else (d[1], d[2], d[3] * .6, d[4] * .6) for d in decals if d[0] in ("text", "facet")]
        marks = tuple(m for m in marks if not any(abs(m[1] - x) < w + .3 * g and abs(m[2] - t) * girth < v + .2 * g for x, t, w, v in busy_))
        return self.sheet(body, rear, front, t0, t1, h, c, mat, name, seams=tuple(map(flat_, lines)) + tuple(seams), decals=marks + tuple(decals), **kw)

    def slab(self, plan, z0, z1, cut=.1, mat="hull_skin", rim=None, under=None, skip=(), rims=None, core="under", name="Slab", size=(1.25, .8),
             decals=(), belly=True, **kw):
        """Flat body from an XY outline with chamfered upper and lower edges.

        `skip` lists plan edges without walls, `rims` overrides the finish per edge. Decals use (x, y).
        """
        if area2(plan) < 0:
            raise ValueError("Slab outlines run counter-clockwise")
        n = len(plan)
        # Skipped edges stay put, so halves cut on the mirror plane close without a dent.
        slim = inset(plan, cut)
        if slim is None:
            raise ValueError("Slab chamfer is too large")
        for i in skip:
            a, b = plan[i], plan[(i + 1) % n]
            d = hypot(b[0] - a[0], b[1] - a[1])
            nx, ny = (b[1] - a[1]) / d, -(b[0] - a[0]) / d
            for j in (i, (i + 1) % n):
                slim[j] = (slim[j][0] + nx * cut, slim[j][1] + ny * cut)
        mid = vec(sum(p[0] for p in plan) / n, sum(p[1] for p in plan) / n, (z0 + z1) / 2)
        if core:
            stack = [(slim, z0), (plan, z0 + cut), (plan, z1 - cut), (slim, z1)]
            self.loft([[(x, y, z) for x, y in row] for row, z in stack], core, name + "Core")
        for z, up in ((z1, 1), (z0, -1))[:2 if belly else 1]:
            f = Frame((mid[0], mid[1], z), (1, 0, 0), (0, 0, up))
            at = lambda p: f.local((*p, z))
            self.panel(f, [at(p) for p in slim], mat if up > 0 else under or mat, size, name=name,
                       decals=[(kind, *at((x, y)), *rest) for kind, x, y, *rest in decals] if up > 0 else (), **kw)
        for i in range(n):
            if i in skip:
                continue
            j = (i + 1) % n
            color = (rims or {}).get(i, rim or mat)
            p, q, a, b = plan[i], plan[j], slim[i], slim[j]
            quads = [((*p, z1 - cut), (*q, z1 - cut), (*b, z1), (*a, z1)), ((*p, z0 + cut), (*q, z0 + cut), (*q, z1 - cut), (*p, z1 - cut)),
                     ((*a, z0), (*b, z0), (*q, z0 + cut), (*p, z0 + cut))]
            for quad in quads:
                if abs(quad[0][2] - quad[2][2]) < 1e-4:
                    continue
                d = vec(*q, 0) - vec(*p, 0)
                f, poly = facet(quad, mid, along=d)
                self.panel(f, poly, color, size, name=name + "Rim", **kw)
        return Frame((mid[0], mid[1], z1), (1, 0, 0), (0, 0, 1))

    def canopy(self, nodes, panes, inside, w=.055, mat="frame", h=.03, solid=(), lights=True, tint=None):
        """Faceted cockpit: every pane sits in a flat welded frame. `solid` facets become frame plates."""
        for names in panes:
            f, poly = facet([nodes[n] for n in names], inside)
            hole = inset(poly, w)
            if hole is None:
                continue
            marks = ()
            if lights:
                us, vs = [p[0] for p in hole], [p[1] for p in hole]
                a, b = max(us) - min(us), max(vs) - min(vs)
                low = min(vs) if f.v[2] >= 0 else max(vs)
                sign = 1 if f.v[2] >= 0 else -1
                marks = (("ember", sum(us) / len(us), low + sign * b * .2, a * .55, b * .22),
                         ("hud", sum(us) / len(us) + a * self.rng.uniform(-.12, .12), sum(vs) / len(vs), min(.2, a * .25), min(.15, b * .25)))[:2 if self.rng.random() < .3 else 1]
            self.plate(f, inset(poly, w * .6), .006, .002, "glass", "Pane", base=.05, decals=marks, **({"tint": tint} if tint else {}))
            self.ring(f, poly, hole, h, .006, mat, "PaneFrame", base=.03, far=True)
        for names in solid:
            f, poly = facet([nodes[n] for n in names], inside)
            self.panel(f, poly, mat, (.9, .7), h=h, base=.05, name="Cowl")

    # -- Curved work -------------------------------------------------------
    def core(self, body, x0, x1, inset_=.03, mat="under", name="Core", n=18, step=.34, caps=True, half=False):
        """Closed inner volume under curved armour. `half` keeps the outer side and a flat inner wall."""
        xs = np.linspace(x0, x1, max(2, int(np.ceil((x1 - x0) / step)) + 1))
        whole = body.y != 0.
        ts = np.arange(2 * n) / n if whole and not half else np.linspace(0, 1, n + 1)
        rows = [[body.at(x, t, -inset_) for t in ts] for x in xs]
        part = self.loft(rows, mat, name, closed=whole, smooth=True, caps=caps)
        # The far level keeps the outline but only every third station. Armour hides the rest.
        # It also sits deeper, because the far skins cut their corners.
        rows = [[body.at(x, t, -2.2 * inset_) for t in ts] for x in xs]
        thin = rows[:-1][::3] + [rows[-1]]
        part.lods[1] = self.loft(thin, mat, name, closed=whole, smooth=True, caps=caps).lods[0]
        part.style.update(body=body, inset=(inset_, 2.2 * inset_))
        self.parts.pop()
        return part

    def sheet(self, body, rear, front, t0, t1, h=.03, c=.008, mat="hull", name="Sheet", base=.05, bend=7., density=1.,
              unique=False, far=True, **style):
        """One continuous curved skin. `rear` and `front` are X values or [(t, x), ...] edge profiles.

        Use this for concept-style hulls: few large sheets, with seams engraved by the painter
        from `seams` (polylines of (x, t)) and `decals`, instead of a mosaic of separate plates.
        """
        curve = lambda e: (lambda t: float(e)) if np.isscalar(e) else (lambda t: float(np.interp(t, [p[0] for p in e], [p[1] for p in e])))
        xr, xf = curve(rear), curve(front)
        breaks = {t0, t1} | {p[0] for e in (rear, front) if not np.isscalar(e) for p in e if t0 < p[0] < t1}
        breaks = sorted(breaks)
        mid = (min(xr(t) for t in breaks) + max(xf(t) for t in breaks)) / 2
        tm = (t0 + t1) / 2
        seam = (body.y == 0. and t0 <= 1e-6, body.y == 0. and t1 >= 1 - 1e-6)
        girth = float(np.mean([body.girth(x) for x in np.linspace(min(map(xr, breaks)), max(map(xf, breaks)), 7)]))

        def turn(points):
            ns = [body.normal(*p) for p in points]
            return sum(np.degrees(np.arccos(np.clip(a @ b, -1, 1))) for a, b in zip(ns, ns[1:]))

        def course(line):
            """Turn per step along the hull. Flat tops of bent limbs keep one normal, so `follow` also reads the heading."""
            steps = np.array([turn(line[i:i + 2]) for i in range(len(line) - 1)])
            if self.follow:
                d = np.diff([body.on(*p) for p in line], axis=0)
                d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
                veer = np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1)))
                steps = np.maximum(steps, (np.append(veer, 0) + np.insert(veer, 0, 0)) / 2)
            return steps

        def spread(lines, m, steps=None):
            """Fractions that share the turn of some sampled lines evenly over m cells, so tight curves stay round."""
            if steps is None:
                steps = sum(np.array([turn(line[i:i + 2]) for i in range(len(line) - 1)]) for line in lines)
            steps = steps + .35 * steps.mean() + 1e-6
            total = np.concatenate([[0.], np.cumsum(steps)])
            return np.interp(np.linspace(0, total[-1], m + 1), total, np.linspace(0, 1, len(total)))
        sag = []

        def build(limit):
            s = Shape()
            ts = [t0]
            for a, b in zip(breaks, breaks[1:]):
                worst = max(turn([(x, a + (b - a) * i / 8) for i in range(9)]) for x in (xr(tm), mid, xf(tm)))
                m = max(1, int(np.ceil(worst / limit)))
                ts += [float(a + (b - a) * f) for f in spread([[(x, a + (b - a) * i / 24) for i in range(25)] for x in (xr(tm), mid, xf(tm))], m)[1:]]
            paths = [course([(x, t) for x in np.linspace(xr(t), xf(t), 25)]) for t in (t0 + .01, tm, t1 - .01)]
            bow = max(p.sum() for p in paths) if self.follow else max(turn([(x, t) for x in np.linspace(xr(t), xf(t), 9)]) for t in (t0 + .01, tm, t1 - .01))
            nu, nv = max(2, int(np.ceil(bow / limit))), len(ts) - 1
            along = spread(None, nu, sum(paths))

            def grid(shrink, height):
                rows = []
                for i in range(nu + 1):
                    rows.append([])
                    for j, t in enumerate(ts):
                        a, b = xr(t) + shrink, xf(t) - shrink
                        x = a + (b - a) * along[i]
                        d = shrink / body.girth(x)
                        s_ = t + d if j == 0 and not seam[0] else t - d if j == nv and not seam[1] else t
                        p = body.at(x, s_, height)
                        if (j == 0 and seam[0]) or (j == nv and seam[1]):
                            p[1] = 0.
                        rows[-1].append(len(s.verts))
                        s.verts.append(p)
                        flat[len(s.verts) - 1] = (x - mid, (s_ - tm) * girth)
                return rows
            flat = {}
            deepest = 0.
            cap, rim, low = grid(c, h), grid(0., h - c), grid(0., -base)
            for i in range(nu):
                for j in range(nv):
                    q = (cap[i][j], cap[i + 1][j], cap[i + 1][j + 1], cap[i][j + 1])
                    s.face(q, [flat[k] for k in q], 0, True)
                    cu, cv = (sum(flat[k][n] for k in q) / 4 for n in (0, 1))
                    there = (cu + mid, cv / girth + tm)
                    deepest = max(deepest, (body.at(*there) - sum(s.verts[k] for k in q) / 4) @ body.normal(*there))
                    q = (low[i][j], low[i][j + 1], low[i + 1][j + 1], low[i + 1][j])
                    s.face((q[0], q[1], q[2]), ((0, 0), (1, 0), (0, 1)), HIDDEN)
                    s.face((q[0], q[2], q[3]), ((0, 0), (1, 0), (0, 1)), HIDDEN)
            slope, deep = c * sqrt(2), c * sqrt(2) + h - c + base
            loops = [([(k, 0) for k in range(nu + 1)], seam[0]), ([(nu, k) for k in range(nv + 1)], False),
                     ([(nu - k, nv) for k in range(nu + 1)], seam[1]), ([(0, nv - k) for k in range(nv + 1)], False)]
            for n, (path, skip) in enumerate(loops):
                run = 0.
                for a, b in zip(path, path[1:]):
                    size = float(np.linalg.norm(s.verts[rim[b[0]][b[1]]] - s.verts[rim[a[0]][a[1]]]))
                    if not skip:
                        for top, d0, bottom, d1 in ((cap, 0., rim, slope), (rim, slope, low, deep)):
                            s.face((bottom[a[0]][a[1]], bottom[b[0]][b[1]], top[b[0]][b[1]], top[a[0]][a[1]]),
                                   ((run, d1), (run + size, d1), (run + size, d0), (run, d0)), n + 1, True)
                    run += size
            s.orient()
            sag.append(deepest)
            return s
        ring = [(xr(t), t) for t in breaks]
        rim = [[(xr(t0), t0), (xf(t0), t0)]] * (not seam[0]) + [[(xr(t1), t1), (xf(t1), t1)]] * (not seam[1])
        rim += [ring, [(xf(t), t) for t in breaks]]
        return self.add(name, mat, [build(bend), build(bend * 2.6) if far else None], kind="sheet", frame=body.frame(mid, tm),
                        outline=rect(0, 0, 1, 1), height=h, chamfer=c, density=density, unique=unique,
                        style={**style, "sag": sag, "body": body, "origin": (mid, tm, girth), "rim": rim})

    def band(self, body, points, w=.09, h=.04, base=.04, mat="gun", name="Band", c=.01, every=.14, density=.8, **style):
        """Flat strip laid over a body through (x, t) points: canopy frames, straps and edge trims."""
        path = []
        for (x0, t0_), (x1, t1_) in zip(points, points[1:]):
            m = max(1, int(np.ceil(np.linalg.norm(body.on(x1, t1_) - body.on(x0, t0_)) / every)))
            path += [(x0 + (x1 - x0) * i / m, t0_ + (t1_ - t0_) * i / m) for i in range(m)]
        path.append(points[-1])
        spots = [body.at(*p) for p in path]
        rows = []
        for i, p in enumerate(path):
            n = body.normal(*p)
            a, b = spots[max(i - 1, 0)], spots[min(i + 1, len(spots) - 1)]
            side = unit(np.cross(n, b - a))
            into = unit(spots[i] - a) if i else unit(b - spots[i])
            k = w / 2 / max(.6, sqrt(max(0., 1 - (into @ side) ** 2)))
            o = spots[i]
            rows.append([o + side * u + n * z for u, z in ((-k, -base), (k, -base), (k, h - c), (k - c, h), (-k + c, h), (-k, h - c))])
        part = self.loft(rows, mat, name, density=density, caps="hidden", **style)
        thin = rows[:-1][::2] + [rows[-1]]
        part.lods[1] = self.loft(thin, mat, name, density=density, caps="hidden").lods[0]
        self.parts.pop()
        return part

    def line(self, body, points, r, h=0., mat="gun", name="Trim", n=8, every=.2, **kw):
        """Pipe or moulding laid along body coordinates (x, t)."""
        path = []
        for (x0, t0), (x1, t1) in zip(points, points[1:]):
            size = np.linalg.norm(body.on(x1, t1) - body.on(x0, t0))
            m = max(1, int(np.ceil(size / every)))
            path += [body.at(x0 + (x1 - x0) * i / m, t0 + (t1 - t0) * i / m, h) for i in range(m)]
        path.append(body.at(*points[-1], h))
        return self.tube(path, r, mat, name, n, bend=.04, steps=1, **kw)

    # -- Propulsion --------------------------------------------------------
    def drive(self, exit_, r=.45, length=1.2, petals=12, glow="drive_glow", ribs=5, name="", n=40):
        """Turned nozzle facing -X with throat glow, spike, stators and petals. exit_ is the rear centre."""
        o, ax, k = vec(exit_), (1, 0, 0), r / .8
        heat = (float(o[0]), length)
        outer = [(0, .70 * k), (.02 * k, .745 * k), (.07 * k, .76 * k), (.1 * k, .74 * k)]
        run = length - .34 * k
        for i in range(ribs):
            t, w = .12 * k + i * run / ribs, run / ribs
            outer += [(t, .735 * k), (t + w * .13, (.775 + i * .006) * k), (t + w * .65, (.775 + i * .006) * k), (t + w * .8, .735 * k)]
        outer += [(length - .2 * k, .76 * k), (length - .16 * k, .8 * k), (length - .02 * k, .8 * k), (length, .7 * k)]
        deep = min(length * .8, 1.0 * k)
        q = deep / .94
        inner = [(length, .3 * k), (.94 * q, .3 * k), (.93 * q, .42 * k), (.72 * q, .46 * k), (.7 * q, .5 * k), (.46 * q, .54 * k),
                 (.44 * q, .58 * k), (.22 * q, .61 * k), (.2 * q, .65 * k), (0, .68 * k)]
        self.lathe(o, ax, outer + inner, "nozzle", name + "Nozzle", n, closed=True, heat=heat)
        g = .86 * q
        self.lathe(o + vec(g, 0, 0), ax, [(0, 0), (0, .40 * k), (.05 * q, .43 * k), (.09 * q, .43 * k), (.09 * q, 0)], glow, name + "Ignition", 28)
        self.lathe(o + vec(g - .36 * q, 0, 0), ax, [(0, 0), (.05 * q, .07 * k), (.3 * q, .15 * k), (.4 * q, .15 * k), (.4 * q, 0)], "nozzle",
                   name + "Spike", 18, heat=heat)
        for i in range(petals):
            a = i * tau / petals
            radial = vec(0, cos(a), sin(a))
            f = Frame(o + vec(.78 * q, 0, 0) + radial * .285 * k, radial, (-1, 0, 0))
            self.plate(f, rect(0, 0, .3 * k, .035 * k), .14 * q, .008 * k, "steel", "Stator", base=0., far=False, density=.7)
            a = (i + .5) * tau / petals
            radial = vec(0, cos(a), sin(a))
            f = Frame(o + vec(length * .38, 0, 0) + radial * .765 * k, (1, 0, 0), radial)
            w = 1.1 * k / petals
            self.plate(f, [(-length * .33, -w), (length * .31, -w * 1.25), (length * .31, w * 1.25), (-length * .33, w)], .055 * k, .012 * k,
                       "dark", "Petal", base=.03 * k)

    def fluted(self, exit_, r=.4, body=1., petals=18, flute="barrel", casing="hull_iron", bands=(.76, .90), name="", n=40):
        """Drive with dark fluted nozzle petals and a banded casing. `body` and `bands` are in units of r / .4."""
        q, o, ax = r / .4, vec(exit_), (1, 0, 0)
        self.drive(o, r, .62 * q, 0, ribs=0, n=n, name=name)
        w = pi * .383 / petals * .84
        for i in range(petals):
            a = (i + .5) * tau / petals
            radial = vec(0, cos(a), sin(a))
            self.plate(Frame(o + vec(.32 * q, 0, 0) + radial * .383 * q, ax, radial), [(-.28 * q, -w * q), (.24 * q, -w * 1.07 * q), (.24 * q, w * 1.07 * q), (-.28 * q, w * q)],
                       .034 * q, .008 * q, flute, name + "Petal", base=.03 * q)
        rings = [(0, 0), (0, .38), (.02, .43), (.12, .43), (.14, .40), (.36, .40), (.38, .44), (.48, .44), (.50, .40), (.72, .40), (.74, .43), (.82, .43), (.84, .34), (max(body, .9), .32), (max(body, .9), 0)]
        self.lathe(o + vec(.60 * q, 0, 0), ax, [(x * q, y * q) for x, y in rings], casing, name + "Casing", n)
        for x in bands:
            self.lathe(o + vec(x * q, 0, 0), ax, [(a * q, b * q) for a, b in ((0, .385), (0, .414), (.03, .414), (.03, .385))], "copper", name + "Band", n - 4, closed=True)

    def strip(self, frame, pts, w=.1, h=.05, mat="hull_iron", name="Trim", c=.012, base=.03, density=.8, closed=False, **style):
        """Raised flat trim along a polyline on a work frame, mitred at its corners."""
        n, rows = len(pts), []
        way = lambda a, b: np.array((b[0] - a[0], b[1] - a[1])) / hypot(b[0] - a[0], b[1] - a[1])
        for i in range(n + closed):
            p = pts[i % n]
            d1 = way(pts[(i - 1) % n], p) if i or closed else None
            d2 = way(p, pts[(i + 1) % n]) if i < n - 1 or closed else None
            d1, d2 = d2 if d1 is None else d1, d1 if d2 is None else d2
            t = (d1 + d2) / np.linalg.norm(d1 + d2)
            k = w / 2 / max(.5, t @ d1)
            rows.append([frame.at(p[0] - t[1] * u, p[1] + t[0] * u, z) for u, z in ((-k, -base), (k, -base), (k, h - c), (k - c, h), (-k + c, h), (-k, h - c))])
        return self.loft(rows, mat, name, density=density, caps="hidden", **style)

    def flood(self, frame, u, v, r=.13, mat="steel"):
        """Round floodlight in a turned housing."""
        k = r / .13
        self.lathe(frame.at(u, v, 0), frame.n, [(0, 0), (0, .185 * k), (.04 * k, .185 * k), (.075 * k, .165 * k), (.075 * k, .135 * k), (.045 * k, .13 * k), (.045 * k, 0)], mat, "Flood", 28)
        self.lathe(frame.at(u, v, .035 * k), frame.n, [(0, 0), (0, .13 * k), (.03 * k, .11 * k), (.055 * k, .06 * k), (.06 * k, 0)], "lamp_amber", "FloodLens", 20)

    def turret(self, o, s=1., mat="hull_iron", barrel="gun", aim=(1, 0, 0), barrels=2):
        """Flat-topped gun turret on a race ring. Muzzles end 4.4 s ahead of `o` and .95 s above it."""
        o, d = vec(o), unit(vec(aim))
        side = vec(-d[1], d[0], 0)
        self.lathe(o, (0, 0, 1), [(-.2 * s, 0), (-.2 * s, 1.2 * s), (.25 * s, 1.25 * s), (.5 * s, 1.05 * s), (.5 * s, 0)], "gun", "Race", 28)
        plan = [tuple((o + d * (x * s) + side * (y * s))[:2]) for x, y in ((-1.1, -.8), (.7, -.8), (1., -.45), (1., .45), (.7, .8), (-1.1, .8))]
        self.slab(plan, o[2] + .45 * s, o[2] + 1.45 * s, .22 * s, mat, size=(1.2 * s, .9 * s), busy=.3, h=.04, c=.015, belly=False, name="Turret")
        for i in range(barrels):
            y = (i - (barrels - 1) / 2) * .62 * s
            self.lathe(o + d * (.9 * s) + side * y + vec(0, 0, .95 * s), d, [(0, 0), (0, .2 * s), (.9 * s, .2 * s), (.95 * s, .13 * s), (2.9 * s, .12 * s), (2.95 * s, .19 * s), (3.5 * s, .19 * s), (3.5 * s, .1 * s), (3.3 * s, .08 * s), (3.3 * s, 0)], barrel, "Barrel", 14)

    def tier(self, x, profile, a0=0., a1=180., n=16, edges=None, mats=None, core="under", **kw):
        """Ring of flat decks around a vertical axis at (x, 0). `profile(angle)` returns a closed loop of (radius, z)."""
        angles = np.linspace(a0, a1, n + 1)
        at = lambda a, r, z: vec(x + r * cos(np.radians(a)), r * sin(np.radians(a)), z)
        rows = [[at(a, r, z) for r, z in profile(a)] for a in angles]
        if core:
            self.loft([[p + (sum(row) / len(row) - p) * .015 for p in row] for row in rows], core, "Core", closed=True)
        for a, b, p, q in zip(angles, angles[1:], rows, rows[1:]):
            m = np.radians((a + b) / 2)
            self.facets([p, q], edges, closed=True, mats=mats, core=None, middle=sum(p + q) / (2 * len(p)), along=(-sin(m), cos(m), 0), **kw)

    def finish(self):
        """Give lettered and flagged parts their own starboard copy, then return the kit."""
        if self.g >= 3.:  # Capitals spend their texels on the decks, not on buried cores and bellies.
            for part in self.parts:
                if part.mat == "under":
                    part.density *= .4
                elif part.frame is not None and part.frame.n[2] < -.4:
                    part.density *= .55
        for p in self.parts:
            # Turned parts on the mirror plane are whole already, so their mirror image would only overlap them.
            if p.kind == "lathe" and abs(p.frame.o[1]) < 1e-6 and abs(p.frame.n[1]) < 1e-6:
                p.style["solo"] = True
        for p in [p for p in self.parts if p.unique]:
            self.parts.append(p.starboard())
        return self

    # -- Solids ------------------------------------------------------------
    def loft(self, stations, mat="dark", name="Core", closed=True, density=.28, far=True, caps=True,
             smooth=False, **style):
        """Skin matching cross sections. closed=False leaves the Y=0 side open for the mirror."""
        rows = [[vec(p) for p in row] for row in stations]
        n = len(rows[0])
        s = Shape()
        s.verts = [p for row in rows for p in row]
        island = 0
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            run = 0.
            for r in range(len(rows) - 1):
                a, b, d, e = rows[r][k], rows[r][j], rows[r + 1][j], rows[r + 1][k]
                axis = unit((d + e) - (a + b))
                side = (b - a) + (d - e)
                side = unit(side - axis * (side @ axis))
                if r == 0:
                    base = a
                    shift = 0.
                flat = [((p - a) @ side + shift, (p - a) @ axis + run) for p in (a, b, d, e)]
                s.face((r * n + k, r * n + j, (r + 1) * n + j, (r + 1) * n + k), flat, island, smooth)
                shift, run = flat[3]
            island += 1
        if caps:
            for r, flip in ((0, True), (len(rows) - 1, False)):
                pts = rows[r]
                _, outline = facet_any(pts)
                idx = [r * n + i for i in range(n)]
                s.face(idx[::-1] if flip else idx, outline[::-1] if flip else outline, HIDDEN if caps == "hidden" else island)
                island += 1
        s.orient()
        return self.add(name, mat, [s, s if far else None], kind="loft", density=density, style=style)

    def lathe(self, origin, axis, profile, mat="dark", name="Turned", n=24, closed=False, density=1.,
              far=True, phase=0., **style):
        """Revolve (distance, radius) pairs. Ends on the axis close themselves; `closed` joins a ring."""
        origin, axis = vec(origin), unit(axis)
        helper = vec(0, 0, 1) if abs(axis[2]) < .9 else vec(0, 1, 0)
        a = unit(np.cross(helper, axis))
        b = np.cross(axis, a)
        profile = [(float(x), float(r)) for x, r in profile]

        def build(count):
            s = Shape()
            rows = []
            for x, r in profile:
                if r < 1e-5:
                    rows.append([len(s.verts)] * count)
                    s.verts.append(origin + axis * x)
                    continue
                rows.append([len(s.verts) + i for i in range(count)])
                s.verts += [origin + axis * x + (a * cos(t) + b * sin(t)) * r
                            for t in (phase + i * tau / count for i in range(count))]
            pairs = list(zip(range(len(profile)), range(1, len(profile))))
            if closed:
                pairs.append((len(profile) - 1, 0))
            island, run, span = -1, 0., None
            for p, q in pairs:
                (x0, r0), (x1, r1) = profile[p], profile[q]
                length = hypot(x1 - x0, r1 - r0)
                flat = abs(r1 - r0) > .6 * length and length > .45 * max(r0, r1)
                if flat or span is None or not .6 < max(r0, r1) / span < 1.67:
                    island += 1
                    run = 0.
                    span = None if flat else max(r0, r1)
                for i in range(count):
                    j = (i + 1) % count
                    idx = (rows[p][i], rows[p][j], rows[q][j], rows[q][i])
                    if flat:
                        # Unroll discs and steep cones as true circles seen along the axis.
                        big, small = max(r0, r1), min(r0, r1)
                        k0 = small + length if r0 > r1 else small
                        k1 = small + length if r1 > r0 else small
                        if small < 1e-5:
                            k0, k1 = (length, 0) if r0 > r1 else (0, length)
                        ang = [i * tau / count, j * tau / count]
                        uv = [(k0 * cos(ang[0]), k0 * sin(ang[0])), (k0 * cos(ang[1]), k0 * sin(ang[1])),
                              (k1 * cos(ang[1]), k1 * sin(ang[1])), (k1 * cos(ang[0]), k1 * sin(ang[0]))]
                    else:
                        u0, u1 = i * tau / count * span, (i + 1) * tau / count * span
                        uv = [(u0, run), (u1, run), (u1, run + length), (u0, run + length)]
                    keep = [0, 1, 2, 3]
                    if idx[0] == idx[1]:
                        keep = [0, 2, 3]
                    elif idx[2] == idx[3]:
                        keep = [0, 1, 2]
                    s.face([idx[m] for m in keep], [uv[m] for m in keep], island, True)
                run += length
                if flat:
                    span = None
            s.orient()
            return s
        return self.add(name, mat, [build(n), build(max(6, int(n * .42))) if far else None], kind="lathe",
                        frame=Frame(origin, a, axis), density=density, style=style)

    def rod(self, p, q, r, mat="steel", name="Rod", n=14, c=None, **kw):
        p, q = vec(p), vec(q)
        size = np.linalg.norm(q - p)
        c = min(r * .25, .02) if c is None else c
        return self.lathe(p, q - p, [(0, 0), (0, r - c), (c, r), (size - c, r), (size, r - c), (size, 0)],
                          mat, name, n, **kw)

    def piston(self, p, q, r, mat="dark", rod="chrome", split=.58, name="Piston", n=16):
        """Hydraulic ram: barrel, gland collars and a bright exposed rod."""
        p, q = vec(p), vec(q)
        d = q - p
        size = np.linalg.norm(d)
        g = r * 1.22
        self.lathe(p, d, [(0, 0), (0, g), (r * .7, g), (r * .8, r), (size * split - r * .9, r),
                          (size * split - r * .8, g), (size * split, g), (size * split, 0)], mat, name, n)
        self.rod(p + d * (split - .02), q - d * .04, r * .56, rod, name + "Rod", max(8, n - 4))
        self.lathe(q, -d, [(0, 0), (0, g * .95), (r * 1.1, g * .95), (r * 1.3, r * .7), (r * 1.3, 0)], mat,
                   name + "Eye", n)

    def tube(self, path, r, mat="pipe", name="Pipe", n=10, bend=.18, steps=4, far=True, density=.6, **style):
        """Round pipe with filleted corners."""
        pts = [vec(p) for p in path]
        line = [pts[0]]
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
            k = min(bend, la * .45, lc * .45)
            p, q = b + (a - b) * k / la, b + (c - b) * k / lc
            for i in range(steps + 1):
                t = i / steps
                line.append(p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t)
        line.append(pts[-1])

        def build(count, line):
            s = Shape()
            tangent = unit(line[1] - line[0])
            side = unit(np.cross(tangent, (0, 0, 1) if abs(tangent[2]) < .9 else (0, 1, 0)))
            run = [0.]
            for i, p in enumerate(line):
                fore = line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]
                fore = unit(fore)
                side = unit(side - fore * (side @ fore))
                up = np.cross(fore, side)
                if i:
                    run.append(run[-1] + np.linalg.norm(p - line[i - 1]))
                s.verts += [p + (side * cos(t) + up * sin(t)) * r for t in (k * tau / count for k in range(count))]
            for i in range(len(line) - 1):
                for k in range(count):
                    m = (k + 1) % count
                    u0, u1 = k * tau / count * r, (k + 1) * tau / count * r
                    s.face((i * count + k, i * count + m, (i + 1) * count + m, (i + 1) * count + k),
                           ((u0, run[i]), (u1, run[i]), (u1, run[i + 1]), (u0, run[i + 1])), 0, True)
            last = (len(line) - 1) * count
            disc = ngon(0, 0, r, count)
            s.face(list(range(count))[::-1], disc[::-1], 1)
            s.face([last + k for k in range(count)], disc, 2)
            s.orient()
            return s
        thin = [line[0]] + line[1:-1][::2] + [line[-1]] if len(line) > 4 else line
        return self.add(name, mat, [build(n, line), build(max(5, n // 2), thin) if far else None], kind="tube",
                        density=density, style=style)

    # -- Fittings ----------------------------------------------------------
    def bolt(self, frame, u, v, r=.022, h=.014, mat="steel", z=0.):
        self.plate(frame.moved(u, v, z), ngon(0, 0, r, 6, self.rng.random()), h, r * .3, mat, "Bolt",
                   base=.004, far=False, density=.6)

    def bolts(self, frame, poly, d=.06, z=0., r=.022, mat="steel"):
        for u, v in inset(poly, d) or ():
            self.bolt(frame, u, v, r, z=z, mat=mat)

    def vent(self, frame, u, v, w, h, n=6, z=.02, across=True, mat="dark"):
        """Recess with a raised bezel and separate angled louvres."""
        f = frame.moved(u, v, 0)
        cut = min(w, h) * .12
        self.plate(f, rounded(0, 0, w, h, cut), .008, .004, "black", "VentWell", density=.35)
        self.ring(f, rounded(0, 0, w + .09, h + .09, cut + .03), rounded(0, 0, w - .01, h - .01, cut), z + .035,
                  .012, mat, "VentFrame", far=True)
        run, size = (w, h) if across else (h, w)
        for i in range(n):
            t = (i + .5) / n - .5
            pitch = (run - .05) / n
            at = f.moved(t * (run - .05), 0, .012) if across else f.moved(0, t * (run - .05), .012)
            lean = at.n * .8 + (at.u if across else at.v) * .6
            blade = Frame(at.o, at.v if across else at.u, lean)
            self.plate(blade, rect(0, 0, size - .03, pitch * .42), z * .95, .005, "steel", "Louvre",
                       base=0., far=False, density=.7)

    def hatch(self, frame, u, v, w, h, z=.012, mat="hull_skin", r=.09, handle=True, **style):
        """Access door: gasket groove, raised lid, corner fasteners and a grab bar."""
        f = frame.moved(u, v, 0)
        self.plate(f, rounded(0, 0, w + .07, h + .07, r + .02, 2), z + .004, .003, "black", "Gasket", density=.35)
        lid = rounded(0, 0, w, h, r, 2)
        self.plate(f, lid, z + .018, .006, mat, "Hatch", decals=(), rimline=.045, **style)
        for su in (-1, 1):
            for sv in (-1, 1):
                self.bolt(f, su * (w / 2 - r * .95), sv * (h / 2 - r * .95), .024, z=z + .016)
        if handle and min(w, h) > .4:
            self.plate(f.moved(0, -h * .28, z + .016), rounded(0, 0, min(.3, w * .4), .11, .02), .008, .003,
                       "black", "HandleWell", far=False, density=.6)
            self.plate(f.moved(0, -h * .28, z + .022), rect(0, 0, min(.24, w * .34), .035), .03, .008, "steel",
                       "Handle", far=False, density=.6)

    def lamp(self, frame, u, v, w=.14, h=.08, z=.015, color="lamp_green"):
        f = frame.moved(u, v, 0)
        self.ring(f, rounded(0, 0, w + .07, h + .07, .025), rounded(0, 0, w, h, .015), z + .034, .008, "dark",
                  "LampFrame")
        self.plate(f, rounded(0, 0, w + .004, h + .004, .015), z + .02, .006, color, "Lamp")

    def pod(self, frame, u, v, w, h, z, c=.03, mat="dark", cut=.05, far=True, **kw):
        """Generic raised equipment box."""
        return self.plate(frame.moved(u, v, 0), rounded(0, 0, w, h, min(cut, w * .3, h * .3)), z, c, mat, "Pod",
                          far=far, seed=self.rng.random(), **kw)

    def clutter(self, frame, poly, count, z=(.03, .12), size=(.08, .34), mats=("dark", "gun", "steel"), far=.35):
        """Seeded small equipment for recessed mechanical bands only."""
        us, vs = [p[0] for p in poly], [p[1] for p in poly]
        taken = []
        for _ in range(count * 6):
            if len(taken) >= count:
                break
            w, h = self.rng.uniform(*size), self.rng.uniform(*size) * .7
            if min(us) + w / 2 >= max(us) - w / 2 or min(vs) + h / 2 >= max(vs) - h / 2:
                continue
            u = self.rng.uniform(min(us) + w / 2, max(us) - w / 2)
            v = self.rng.uniform(min(vs) + h / 2, max(vs) - h / 2)
            if any(abs(u - a) < (w + c) / 2 + .015 and abs(v - b) < (h + d) / 2 + .015 for a, b, c, d in taken):
                continue
            taken.append((u, v, w, h))
            tall = self.rng.uniform(*z)
            keep = self.rng.random() < far
            self.pod(frame, u, v, w, h, tall, min(.014, tall * .3), self.rng.choice(mats),
                     cut=self.rng.choice((.01, .03)), far=keep, density=.65)
            if w > .2 and self.rng.random() < .4:
                self.bolt(frame, u + w * .32, v, .018, z=tall)


def facet_any(points):
    """Planar outline for a cap of any corner count, in the given winding."""
    pts = [vec(p) for p in points]
    centre = sum(pts) / len(pts)
    n = np.zeros(3)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += np.cross(a - centre, b - centre)
    n = unit(n)
    frame = Frame(centre, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0), n)
    return frame, [frame.local(p) for p in pts]


def layout(rng, box, size, jog=.5, keep=.15, depth=7):
    """Concept-style panel lines for a rectangle: staggered splits, many with a chamfered step.

    Returns seam polylines and the clear rectangle (u0, u1, v0, v1) inside every panel.
    """
    seams, cells = [], []

    def cut(left, right, low, high, area, depth):
        u0, u1, v0, v1 = area
        w, h = u1 - u0, v1 - v0
        ru, rv = w / size[0], h / size[1]
        if depth == 0 or min(w, h) <= 0 or max(ru, rv) < 1. or (max(ru, rv) < 1.6 and rng.random() < keep):
            cells.append(area)
            return
        across = ru < rv
        if across:  # Same work with the axes swapped.
            left, right, low, high, (u0, u1, v0, v1), w, h = low, high, left, right, (v0, v1, u0, u1), h, w
        x = u0 + w * rng.choice((.36, .42, .5, .58, .64))
        s = rng.choice((-1, 1)) * min(w * .16, h * .22, .22 * max(size)) if rng.random() < jog else 0.
        m, d = v0 + h * rng.uniform(.32, .68), abs(s) / 2
        path = [(x, low(x)), (x, m - d), (x + s, m + d), (x + s, high(x + s))] if s else [(x, low(x)), (x, high(x))]
        edge = (lambda v: float(np.interp(v, (m - d, m + d), (x, x + s)))) if s else (lambda v: x)
        seams.append(tuple((b, a) for a, b in path) if across else tuple(path))
        for l, r, a, b in ((left, edge, u0, x + min(s, 0)), (edge, right, x + max(s, 0), u1)):
            if across:
                cut(low, high, l, r, (v0, v1, a, b), depth - 1)
            else:
                cut(l, r, low, high, (a, b, v0, v1), depth - 1)
    u0, u1, v0, v1 = box
    cut(lambda v: u0, lambda v: u1, lambda u: v0, lambda u: v1, box, depth)
    return seams, cells


def dress(rng, cells, g=1., busy=1., tints=("shade", "light"), fits=lambda u, v: True):
    """Sparse service markings for the calm panels of `layout`. `g` scales them for larger ships."""
    out = []
    for u0, u1, v0, v1 in cells:
        w, h, u, v = u1 - u0, v1 - v0, (u0 + u1) / 2, (v0 + v1) / 2
        if min(w, h) < .16 * g:
            continue
        for k in range(2):
            kind = rng.random() / max(busy, 1e-3)
            if k:
                u, v = u0 + w * rng.uniform(.22, .78), v0 + h * rng.uniform(.25, .75)
            du, dv = (w * .31, h * .31) if kind < .2 and not k else (.13 * g, .05 * g)
            if not all(fits(u + a * du, v + b * dv) for a in (-1, 1) for b in (-1, 1)):
                continue
            if kind < .2 and not k and min(w, h) > .3 * g:
                out.append(("hatch", u, v, w * rng.uniform(.45, .64), h * rng.uniform(.45, .62), min(w, h) * .09))
            elif kind < .32:
                out.append(("slots", u, v, rng.choice((3, 4, 5, 6)), rng.uniform(.14, .24) * g, .09 * g))
            elif kind < .42:
                out.append(("print", u, v, rng.uniform(.14, .26) * g, .055 * g))
            elif kind < .54:
                out.append(("mark", u, v, rng.uniform(.03, .11) * g, rng.uniform(.022, .035) * g, rng.choice(("red", "solar", "dark", "dark"))))
            elif kind < .64:
                out.append(("field", u, v, min(w * .5, .55 * g), min(h * .5, .4 * g), rng.choice(tints)))
            elif kind < .72:
                out.append(("hatch", u, v, .13 * g, .09 * g, .02 * g))
    return out


# -- Section helpers -------------------------------------------------------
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


def share(parts):
    """Map each part to an earlier one with identical islands, so repeats reuse its texels."""
    first, owner = {}, []
    for i, p in enumerate(parts):
        key = None
        if not p.unique and p.kind != "sheet" and not ({"seams", "decals"} & set(p.style)):
            uv = tuple(tuple((round(a, 3), round(b, 3)) for a, b in f) for s in p.lods if s for f in s.uvs)
            key = (p.mat, p.density, len(p.lods[0].faces), hash(uv))
            if p.kind == "plate" and max(p.height, *(abs(a) for q in p.outline for a in q)) > .5 and "Drive" not in p.name:
                key = None  # Large plates always keep their own wear.
        owner.append(i if key is None else first.setdefault(key, i))
    return owner


# -- Atlas -----------------------------------------------------------------
def pack(islands, size, pad, group=None, moat=40):
    """Skyline packing for {key: (w, h)} in metres. Returns px/metre and {key: (x, y, turned)}.

    `group` ranks keys. Similar finishes stay together so distant mipmaps blend like
    with like. Keys ranked "glow" share one block behind a wide moat, which stops
    light leaking onto armour in those mipmaps.
    """
    group = group or {}
    glowing = [k for k in islands if group.get(k) == "glow"]
    order = sorted((k for k in islands if group.get(k) != "glow"), key=lambda k: (group.get(k, 0), -max(islands[k])))
    total = sum(w * h for w, h in islands.values())

    def place(sky, limit, key, a, b, out, pad):
        best = None
        for turned, (pw, ph) in ((False, (a, b)), (True, (b, a))):
            if pw > len(sky):
                continue
            # Rolling maximum of the skyline under a window of width pw.
            tops = _rolling_max(sky, pw)
            x = int(np.argmin(tops))
            y = int(tops[x])
            if y + ph <= limit and (best is None or y + ph < best[0]):
                best = (y + ph, x, y, turned, pw)
        if best is None:
            return False
        end, x, y, turned, pw = best
        sky[x:x + pw] = end
        out[key] = (x + pad, y + pad, turned)
        return True

    def attempt(scale):
        cells = {k: (int(np.ceil(w * scale)) + 2 * pad, int(np.ceil(h * scale)) + 2 * pad) for k, (w, h) in islands.items()}
        sky, out = np.zeros(size, dtype=np.int64), {}
        if glowing:
            # Corner block, so only two sides need the moat.
            side = int(max(max(max(cells[k]) for k in glowing), 1.15 * sqrt(sum(cells[k][0] * cells[k][1] for k in glowing))))
            inner = np.zeros(side, dtype=np.int64)
            for k in sorted(glowing, key=lambda k: -max(cells[k])):
                if not place(inner, size, k, *cells[k], out, pad):
                    return None
            sky[:side + moat] = int(inner.max()) + moat
        for k in order:
            if not place(sky, size, k, *cells[k], out, pad):
                return None
        return out
    lo, hi = 1., sqrt(size * size / total)
    found = None
    for _ in range(9):
        mid = (lo + hi) / 2
        got = attempt(mid)
        if got:
            lo, found = mid, (mid, got)
        else:
            hi = mid
    if not found:
        raise RuntimeError("Atlas does not fit")
    return found


def _rolling_max(a, w):
    """Sliding window maximum in O(n log w) using doubling."""
    out, span = a, 1
    while span * 2 <= w:
        out = np.maximum(out[:len(out) - span], out[span:])
        span *= 2
    if span < w:
        rest = w - span
        out = np.maximum(out[:len(out) - rest], out[rest:])
    return out
