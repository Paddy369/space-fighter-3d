"""Helpers for the large Syrrith ships: leaves drawn from loose keys, vertebrae, thorn rows, ribs and rows of lights."""

from math import cos, pi, radians, sin

import numpy as np

import hull_paint
from hardsurface import unit, vec
from hull_paint import Finish
from syrrith_kit import SyrrithKit, flow_lines, profile

UP = vec(0, 0, 1)

# Glossy armour lacquers for the large hulls: calmer and harder than the coats of the small ships. Blue stays below 1.2 times red.
hull_paint.FINISHES.update({
    "hull_lacquer": Finish((.019, .098, .022), .34, .25, wear=.22, vary=.05),
    "hull_gem": Finish((.050, .190, .056), .30, .25, wear=.22, vary=.05),
    "hull_olivine": Finish((.088, .140, .034), .28, .27, wear=.22, vary=.05),
    "hull_onyx": Finish((.0085, .0250, .0095), .40, .28, wear=.18, vary=.06),
    "hull_sage": Finish((.170, .250, .118), .24, .28, wear=.20, vary=.05),
    "heart_core": Finish((.46, 1., .33), 0., .3, 3., wear=0., vary=0.),
})
COATS = {"hull_lacquer": ((.030, .142, .034), (.012, .066, .014)), "hull_gem": ((.082, .250, .086), (.032, .136, .037)),
         "hull_olivine": ((.130, .190, .054), (.056, .100, .023)), "hull_onyx": ((.014, .044, .0155), (.0055, .0150, .0060)),
         "hull_sage": ((.245, .330, .170), (.105, .180, .072))}
hull_paint.GROWN.update(COATS)
hull_paint.COLORS.update({name[5:]: np.array(hull_paint.FINISHES[name].rgb, dtype=np.float32) for name in COATS})


def spline(us, rows, u):
    """Cubic through rows at `us`, evaluated at the fractions `u`."""
    us, rows = np.array(us, float), np.array(rows, float)
    if len(us) < 3:
        return np.array([np.interp(u, us, c) for c in rows.T]).T
    m = np.gradient(rows, us, axis=0)
    i = np.clip(np.searchsorted(us, u) - 1, 0, len(us) - 2)
    h = (us[i + 1] - us[i])[:, None]
    t = ((u - us[i]) / h[:, 0])[:, None]
    return (1 + 2 * t) * (1 - t) ** 2 * rows[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * rows[i + 1] + t * t * (t - 1) * h * m[i + 1]


def bearing(b):
    """Outward and tangent unit vectors for a plan angle in degrees, 0 at the bow and 90 to port."""
    a = radians(b)
    return vec(cos(a), sin(a), 0), vec(-sin(a), cos(a), 0)


def pads(*rows):
    """Collision boxes from rows (x, y, z, half sizes x y z, cut). Rows off the centreline count for both sides."""
    return [((x - a, s * y - b, z - c), (x + a, s * y + b, z + c), cut) for x, y, z, a, b, c, cut in rows for s in ((1, -1) if y else (1,))]


def vein(body, x, edge, q):
    """Station where the vein that leaves the crown at `x` has covered the share `q` of the way to the edge."""
    return x + (.72 * q + .30 * q * q) * edge * body.girth(x)


class LargeKit(SyrrithKit):
    chevron, lit, bend = None, 0, 6.  # Current leaf: pitch of its veins, one in `lit` veins carries lights, degrees per facet.

    def cover(self, body, rear, front, t0, t1, mat="hull_lacquer", size=(1.5, .42), *args, **kw):
        """Lacquer skin without cross joints. Swept double veins divide the crown of a `leaf` with `chevron`, and run on over its scales."""
        x0, x1 = (float(e) if np.isscalar(e) else pick(p[1] for p in e) for e, pick in ((rear, min), (front, max)))
        if x1 - x0 > 11 * self.g:  # Long skins break at a pointed joint, which also packs the atlas better.
            mid, tm = (x0 + x1) / 2, (t0 + t1) / 2
            joint = [[(t, mid + .5 * self.g * (1 - (2 * (t - tm) / (t1 - t0)) ** 2) + gap) for t in np.linspace(t0, t1, 7)] for gap in (0., .004 * self.g)]
            self.cover(body, rear, joint[0], t0, t1, mat, size, *args, **kw)
            return self.cover(body, joint[1], front, t0, t1, mat, size, *args, **kw)
        pitch, (near, edge) = self.chevron or getattr(body, "pitch", None), sorted((abs(t0), abs(t1)))
        crown = t0 < 0 < t1
        veined = pitch and edge <= .5 and (crown or t0 * t1 > 0)
        part = super().cover(body, rear, front, t0, t1, mat, size, *args, **{**kw, **({"busy": .25} if veined else {})})
        net = part.style["flow"]
        net["arc"] *= .12
        net["joints"] = [[] for _ in net["joints"]]
        lines, _ = flow_lines(net)
        if veined:
            (x0, x1), lights, g = net["span"], [], self.g
            edge, near = min(t1, -t0) if crown else edge, 0. if crown else near
            for i, x in enumerate(np.arange(.2 * pitch, body.length, pitch)):
                for side in (1, -1) if crown else (np.sign(t0 + t1),):
                    for shift in (0, .05 * g):
                        way = [(vein(body, x, .5, 2 * t) + shift, side * t) for t in np.linspace(max(near, .02), edge, 5)]
                        lines.append([p for p in way if x0 < p[0] < x1])
                    if crown and self.lit and (i + (side > 0)) % self.lit == 0:
                        for t in np.arange(.08, .36, .144 * g / body.girth(x)):
                            s = vein(body, x, .5, 2 * t) + .5 * pitch
                            if x0 + .05 * (x1 - x0) < s < x1 - .05 * (x1 - x0):
                                lights.append(("gland", s, side * t, .085 * g, .034 * g))
            part.style["decals"] += tuple(lights)
        part.style["seams"] = tuple(tuple(q) for q in lines if len(q) > 1)
        return part

    def keen(self, *args, **kw):
        return super().keen(*args, **{"limit": max(4.5, .7 * self.bend), **kw})

    def leaf(self, path, keys, mat="hull_emerald", up=UP, camber=.32, thick=.10, n=15, chevron=None, lit=4, bend=6., **kw):
        """Blade from keys (fraction, left half width, right half width). `up` may list (fraction, vector) rows."""
        path, keys = np.array(path, float), np.array(keys, float)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        u = np.linspace(0, 1, n)
        P = spline(d / d[-1], path, u)
        L, R = (np.array([max((.045 if f < .97 else .022) * self.g, profile(list(zip(keys[:, 0], keys[:, c])))(f)) for f in u]) for c in (1, 2))
        half = (L + R) / 2
        T = np.gradient(P, u, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        rows = up if isinstance(up[0], tuple) else None
        U = np.array([[np.interp(f, [q[0] for q in rows], [q[1][i] for q in rows]) for i in range(3)] for f in u]) if rows else np.tile(vec(up), (n, 1))
        S = np.cross(U, T)
        S /= np.linalg.norm(S, axis=1)[:, None]
        P = P + S * ((L - R) / 2)[:, None] + np.cross(T, S) * (camber * half)[:, None]
        fs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        fs /= fs[-1]
        self.chevron, self.lit, self.bend = chevron, lit, bend
        body = self.blade(P, list(zip(fs, half)), list(zip(fs, np.maximum(thick * half, .018 * self.g))), mat, up=[np.array([f, vec(d)], dtype=object) for f, d in rows] if rows else tuple(up), bow=camber, **{"rim": .035, "bend": bend, **kw})
        body.pitch, self.chevron, self.bend = chevron, None, 6.
        return body

    def keel(self, body, f0, f1, r, mat="rib", t=0., n=26):
        """Raised midrib that follows the crown closely."""
        self.stem([body.at(f * body.length, t, .25 * r) for f in np.linspace(f0, f1, n)], [(0, .1 * r), (.12, r), (.7, .7 * r), (1, .08 * r)], mat, "Keel", n=6, steps=int(1.3 * n), flat=.8, up=body.normal(body.length * (f0 + f1) / 2, t))

    def vertebrae(self, body, f0, f1, n, w, mat="hull_myrtle", t=0., lift=.0):
        """Overlapping keeled plates down the crown of a blade."""
        for i in range(n):
            k = 2 * i / max(1, n - 1) - 1
            s, q = (f0 + (f1 - f0) * i / max(1, n - 1)) * body.length, w * (1 - .45 * k * k)
            p, out = body.at(s, t, .01 * self.g + lift), body.normal(s, t)
            d = unit(body.at(min(s + q, body.length), t) - body.at(max(s - q, 0), t))
            self.stem([p + d * q * 1.1, p + out * q * .17, p - d * q * 1.3 + out * q * .30], [(0, .03 * q), (.40, .46 * q), (.66, .42 * q), (1, .02 * q)], mat, "Vertebra", n=6, steps=6, flat=.42, up=out, density=.9)

    def barbs(self, body, pitch, f0, f1, r, mat="hull_myrtle", every=3, rim=.045, reach=.9):
        """Raised bars on every few engraved veins of a leaf."""
        L = body.length
        for i, x in enumerate(np.arange(.2 * pitch, L, pitch)):
            if i % every or not f0 * L < x < f1 * L:
                continue
            for side in (1, -1):
                pts = [body.at(min(vein(body, x, .5, q * (1 - 2 * rim)), .985 * L), side * (.5 - rim) * q, .25 * r) for q in np.linspace(.03, reach, 7)]
                self.stem(pts, [(0, .9 * r), (.3, r), (.8, .5 * r), (1, .06 * r)], mat, "Barb", n=4, steps=8, far=i % (2 * every) == 0, flat=.6, up=body.normal(x, side * .25), density=.8)

    def comb(self, body, f0, f1, n, side, length, r, lean=.45, glow="spring_glow", fade=.35):
        """Row of weapon thorns along one edge: `side` is 1 for the left edge and -1 for the right."""
        for i in range(n):
            f = f0 + (f1 - f0) * i / max(1, n - 1)
            s, q = f * body.length, 1 - fade * i / max(1, n - 1)
            p = body.at(s, .5 * side)
            d = body.heading(s)
            out = unit(p - body.at(s, .3 * side))
            a = unit(d + out * lean)
            self.stem([p - a * length * .22 * q, p + a * length * .5 * q, p + a * length * q], [(0, .5 * r), (.2, 1.25 * r), (.34, .8 * r), (1, .28 * r)], "rib_dark", "Spine", n=6, steps=7)
            self.stem([p + a * length * .94 * q, p + a * length * 1.16 * q], [(0, .1 * r), (.4, .62 * r), (1, .03 * r)], glow, "Crystal", n=5, steps=4, far=i % 2 == 0)

    def ribs_between(self, body, other, fs, t, t2, r, sag=(0, 0, 0)):
        """Ribs from the hollow side of a blade down to the crown of the layer beneath."""
        for i, f in enumerate(fs):
            p = body.at(f * body.length, 1 - t, .0)
            s = np.linspace(.03, .97, 48) * other.length
            q = min((other.at(x, t2) for x in s), key=lambda c: np.linalg.norm(c - p))
            self.stem([p, (p + q) / 2 + vec(sag), q], [(0, 1.5 * r), (.25, r), (.75, .9 * r), (1, 1.5 * r)], "rib", "Rib", n=5, steps=6, far=i % 2 == 0)

    def reach(self, body, fs, side, centre, radius, r, lift=.16):
        """Bowed ribs that leave the hollow side of a blade near one edge and end on the hoop of a `core_heart`."""
        centre = vec(centre)
        for i, f in enumerate(fs):
            root, p = (body.at(f * body.length, t) for t in (1 - .36 * side, .5 * side))
            d = unit(p - centre)
            q, size = centre + unit(vec(d[0], d[1], 0)) * radius - UP * .185 * radius, np.linalg.norm(p - centre)
            self.stem([root, p * .86 + q * .14 - UP * r * 2, p * .5 + q * .5 + UP * size * lift * (1 if i % 2 == 0 else -1), q], [(0, 1.4 * r), (.3, r), (.8, .7 * r), (1, 1.2 * r)], "rib", "Reach", flutes=4, steps=10)

    def touch(self, body, x, t, f0=0., f1=1.):
        """Point of a blade at the plan position `x`, searched between two fractions of its length."""
        return min((body.at(f * body.length, t) for f in np.linspace(f0, f1, 200)), key=lambda p: abs(p[0] - x))

    def core_heart(self, centre, r, tall=1.25, cage=8, **kw):
        """Upright heart around a point: a white core shows between the twisted ridges of the burning seed."""
        c = vec(centre)
        a, b = c - UP * r * tall, c + UP * r * tall
        self.heart(a, b, r, cage, **{"swell": 1.3, **kw})
        self.stem([c - UP * .24 * r + bearing(q)[0] * 1.32 * r for q in range(0, 181, 15)], [(0, .075 * r), (1, .075 * r)], "rib_dark", "Hoop", n=6, steps=18)
        self.stem([a, b], [(0, .02 * r), (.14, .48 * r), (.36, .90 * r), (.62, .72 * r), (.86, .30 * r), (1, .02 * r)], "heart_core", "Core", n=28, steps=26, density=.3)
