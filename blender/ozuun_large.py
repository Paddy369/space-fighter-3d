"""Helpers for the large Ozuun hulls: light rows, grown crystal and stepped slabs on top of `ozuun_kit`."""

from math import cos, hypot, pi, radians, sin, tau
import random

import numpy as np

from hardsurface import unit, vec
from ozuun_kit import CUT, Stone, trim

UP = (0, 0, 1)


def polar(a, r=1., z=0.):
    return vec(r * cos(radians(a)), r * sin(radians(a)), z)


def beads(f, d=.28, step=.6, r=.045, keep=.8, edges=None):
    """Tiny lights along the inset outline. They give a large facet its scale."""
    loop = f.inner(d * f.g)
    if not loop:
        return []
    rng, out = random.Random(int(f.area * 977)), []
    for i, (a, b) in enumerate(zip(loop, loop[1:] + loop[:1])):
        n = int(hypot(b[0] - a[0], b[1] - a[1]) / (step * f.g))
        if f.fixed[i] or edges is not None and i not in edges:
            continue
        out += [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(1, n) if rng.random() < keep]
    return f.lights(out, r)


def border(f, d=.14, n=2, gap=.07, w=.022, lit=True, **kw):
    """Metal lines round a facet, with a row of lights inside them."""
    return f.nested(d, n, gap, w) + (beads(f, d + n * gap + .08, **kw) if lit else [])


def arrows(f, toward=(1, 0, 0), pitch=.5, w=.03, d=.5, n=99, fill=.6, angle=45., least=.25, skip=0, most=1.2):
    """Chain of V lines down the middle of a facet. Each one is as wide as the facet allows there."""
    room = f.inner(d * f.g)
    if not room:
        return []
    a, out = f.way(toward), []
    b, t = (-a[1], a[0]), radians(angle)
    c = (sum(p[0] for p in room) / len(room), sum(p[1] for p in room) / len(room))
    put = lambda s, r: (c[0] + a[0] * s + b[0] * r, c[1] + a[1] * s + b[1] * r)
    lo, hi = (x - c[0] * a[0] - c[1] * a[1] for x in f.span(a))
    s, step = hi, pitch * f.g
    while s > lo and len(out) < n + skip:
        s -= step
        line = trim([put(s, -1e3), put(s, 1e3)], room)
        if not line:
            continue
        arm = [abs((p[0] - c[0]) * b[0] + (p[1] - c[1]) * b[1]) for p in (line[0][0], line[0][-1])]
        h = min(fill * min(arm), most * f.g)
        mark = [put(s - h / np.tan(t), -h), put(s, 0), put(s - h / np.tan(t), h)]
        whole = trim(mark, room)
        if h > least * f.g and len(whole) == 1 and len(whole[0]) == 3 and np.allclose(whole[0], mark):
            out.append(mark)
    return f.lines(out[skip:], w, d * .6)


def fall(stone, axis, depth):
    """Strike a flake: a plane with normal `axis`, `depth` below the outermost point."""
    axis = unit(axis)
    top = max(stone.points, key=lambda p: p @ axis)
    return stone.cut(top - axis * depth, axis, "skin")


def knap(stone, a, b, n, out, depth, rng, sway=.55):
    """Pressure flakes along an edge from a to b: a row of small struck planes that face `out`."""
    a, b = vec(a), vec(b)
    run = unit(b - a)
    for i in range(n):
        p = a + (b - a) * ((i + rng.uniform(.25, .75)) / n)
        way = unit(unit(out) + run * rng.uniform(-sway, sway) + np.cross(run, unit(out)) * rng.uniform(-.25, .25))
        # Strike where the edge itself would touch the plane.
        near = [q for q in stone.points if abs((q - p) @ run) < np.linalg.norm(b - a)]
        top = max(float(q @ way) for q in near)
        level = min(top, float(p @ way)) - depth * rng.uniform(.5, 1.2)
        if top - level < depth * 6:
            cut = stone.cut(way * level, way, "skin")
            stone = cut if cut.solid else stone
    return stone


def frustum(a, b):
    """Solid between two matching outlines given as 3D points."""
    return Stone.hull([*a, *b])


def grow(k, stone, count, size, lean=.35, mat=None, pick=None, name="Point", sides=6, slim=(.15, .25), lit=0., density=.7):
    """Crystal points on the cut faces of a stone. `pick(normal)` chooses faces; `lit` is the share that glows."""
    for i, loop in stone.faces.items():
        n = stone.planes[i][0]
        if stone.tags[i] != CUT or pick and not pick(n):
            continue
        f = k.facet_frame(stone, i)
        poly = [f.local(p) for p, _ in loop]
        us, vs = [p[0] for p in poly], [p[1] for p in poly]
        inside = lambda u, v, d: all((b[0] - a[0]) * (v - a[1]) - (b[1] - a[1]) * (u - a[0]) > d * hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(poly, poly[1:] + poly[:1]))
        done = tries = 0
        while done < count and tries < count * 9:
            tries += 1
            u, v, z = k.rng.uniform(min(us), max(us)), k.rng.uniform(min(vs), max(vs)), size * k.rng.uniform(.35, 1.)
            if not inside(u, v, z * .22):
                continue
            way = unit(f.n + f.u * k.rng.uniform(-lean, lean) + f.v * k.rng.uniform(-lean, lean))
            point(k, f.at(u, v, -z * .2), way, z, z * k.rng.uniform(*slim), "oz_glow" if k.rng.random() < lit else mat, name, sides, density)
            done += 1


def point(k, p, way, z, r, mat=None, name="Point", sides=6, density=.7, far=False, solo=False):
    """One crystal point rising `z` along `way`."""
    p, way = vec(p), unit(way)
    return k.gem(Stone.column(p, p + way * z, r, sides, tip=r * 2.2, phase=k.rng.random()), mat, name, far=far, density=density, solo=solo)


def teeth(k, a, b, n, length, r, way=(1, 0, 0), mat="stone_lilac", name="Tooth", taper=.0, lit=True):
    """Row of small floating splinters between two points, all aimed along `way`. `taper` shortens the last ones."""
    a, b = vec(a), vec(b)
    for i in range(n):
        t = i / max(1, n - 1)
        q = 1 - taper * t
        k.shard(a + (b - a) * t, length * q, r * q, None, mat, lit=lit, name=name)


def spikes(k, o, n, spread, tall, r, lean=.25, mat=None, way=UP, sides=6, name="Spire"):
    """Upright crystal group on a deck."""
    for i in range(n):
        a = k.rng.uniform(0, 360)
        p = vec(o) + polar(a, spread * (i / max(1, n - 1)) ** .7)
        point(k, p, vec(way) + polar(a, lean * k.rng.uniform(.2, 1.)), tall * k.rng.uniform(.45, 1.) if i else tall, r * k.rng.uniform(.6, 1.) if i else r, mat, name, sides, 1., True)


def hexagon(c, r, z0, z1, k=1., turn=0., low=1.):
    """Hexagonal slab round `c`, scaled by `low` at its foot and `k` at its top."""
    c = vec(c)
    ring = lambda s, z: [c + polar(turn + 60 * i, r * s, z) for i in range(6)]
    return frustum(ring(low, z0), ring(k, z1))
