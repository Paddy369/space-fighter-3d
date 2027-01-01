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
    return a / np.linalg.norm(a)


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
    s.orient()
    return s


class Kit:
    def __init__(self, seed=7):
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
        s.orient()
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

    def armour(self, frame, poly, size=(1.6, .9), gap=.022, h=.06, margin=.02, mats=None, step=.012,
               c=.01, name="Armour", notch=.12, holes=(), keep=.15, far=True, density=1., **style):
        """Tile one facet with separate plates. Outlines in `holes` stay open for equipment."""
        mats = mats or {"hull": 8, "hull_light": 3, "hull_dark": 2}
        field_ = inset(poly, margin) if margin else ccw(poly)
        pieces = [field_]
        for hole in holes:
            # Cut around the bounding box of each hole so every remaining piece stays convex.
            u0, u1 = min(p[0] for p in hole), max(p[0] for p in hole)
            v0, v1 = min(p[1] for p in hole), max(p[1] for p in hole)
            rest = []
            for piece in pieces:
                left = clip(piece, 1, 0, u0)
                right = clip(piece, -1, 0, -u1)
                mid = clip(piece, -1, 0, -u0)
                mid = mid and clip(mid, 1, 0, u1)
                low = mid and clip(mid, 0, 1, v0)
                high = mid and clip(mid, 0, -1, -v1)
                rest += [p for p in (left, right, low, high) if p]
            pieces = rest
        made = []
        for piece in pieces:
            for panel in self.split(piece, size, keep):
                outline = inset(panel, gap / 2)
                if not outline or abs(area2(outline)) < .004:
                    continue
                if len(outline) == 4 and self.rng.random() < notch:
                    # Clip one corner so the layout does not read as a plain grid.
                    i = self.rng.randrange(4)
                    a, p, b = outline[i - 1], outline[i], outline[(i + 1) % 4]
                    la, lb = hypot(a[0] - p[0], a[1] - p[1]), hypot(b[0] - p[0], b[1] - p[1])
                    cut = min(.16, la * .3, lb * .3)
                    pa = tuple(p[k] + (a[k] - p[k]) * cut / la for k in (0, 1))
                    pb = tuple(p[k] + (b[k] - p[k]) * cut / lb for k in (0, 1))
                    outline = outline[:i] + [pa, pb] + outline[i + 1:]
                thin = min(hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(outline, outline[1:] + outline[:1]))
                mat = self.rng.choices(list(mats), list(mats.values()))[0]
                made.append(self.plate(frame, outline, h + self.rng.choice((0, 0, step, -step)),
                                       min(c, thin * .2), mat, name, far=far, density=density,
                                       seed=self.rng.random(), **style))
        return made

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
        return self.add(name, mat, [build(n), build(max(6, n // 2)) if far else None], kind="lathe",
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

    def vent(self, frame, u, v, w, h, n=6, z=.06, across=True, mat="dark"):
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

    def hatch(self, frame, u, v, w, h, z=.06, mat="hull", r=.09, handle=True, **style):
        """Access door: gasket groove, raised lid, corner fasteners and a grab bar."""
        f = frame.moved(u, v, 0)
        self.plate(f, rounded(0, 0, w + .07, h + .07, r + .02, 2), z - .025, .006, "black", "Gasket", density=.35)
        lid = rounded(0, 0, w, h, r, 2)
        self.plate(f, lid, z + .018, .014, mat, "Hatch", seed=self.rng.random(), hatch=True, **style)
        for su in (-1, 1):
            for sv in (-1, 1):
                self.bolt(f, su * (w / 2 - r * .95), sv * (h / 2 - r * .95), .024, z=z + .016)
        if handle and min(w, h) > .4:
            self.plate(f.moved(0, -h * .28, z + .016), rounded(0, 0, min(.3, w * .4), .11, .02), .008, .003,
                       "black", "HandleWell", far=False, density=.6)
            self.plate(f.moved(0, -h * .28, z + .022), rect(0, 0, min(.24, w * .34), .035), .03, .008, "steel",
                       "Handle", far=False, density=.6)

    def lamp(self, frame, u, v, w=.14, h=.08, z=.08, color="lamp_green"):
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


def share(parts):
    """Map each part to an earlier one with identical islands, so repeats reuse its texels."""
    first, owner = {}, []
    for i, p in enumerate(parts):
        key = None
        if not p.unique:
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
