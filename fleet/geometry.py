"""Closed mesh primitives. Coordinates are Blender XYZ, with the bow on +X."""

from dataclasses import dataclass
from math import cos, sin, tau, sqrt
from typing import NamedTuple

Vec = tuple[float, float, float]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def add(a, b):
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def scale(a, k):
    return a[0] * k, a[1] * k, a[2] * k


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def unit(a):
    return scale(a, 1 / sqrt(dot(a, a)))


def bounds(vertices):
    axes = list(zip(*vertices))
    return tuple(map(min, axes)), tuple(map(max, axes))


@dataclass
class Mesh:
    vertices: list[Vec]
    faces: list[tuple[int, ...]]
    smooth: list[bool]

    def transform(self, fn, flip=False):
        faces = [f[::-1] for f in self.faces] if flip else self.faces
        return Mesh([fn(*v) for v in self.vertices], faces, self.smooth)

    def triangles(self):
        for face in self.faces:
            for i in range(1, len(face) - 1):
                yield face[0], face[i], face[i + 1]

    def corners(self):
        """Return position, split normal and a planar tile coordinate per face corner."""
        sums = [(0., 0., 0.)] * len(self.vertices)
        normals = []
        for face, smooth in zip(self.faces, self.smooth):
            p, q, r = (self.vertices[i] for i in face[:3])
            # Both diagonals contribute to the normal of a non-planar quad.
            n = unit(cross(sub(r, p), sub(self.vertices[face[-1]], q)))
            normals.append(n)
            if smooth:
                for i in face:
                    sums[i] = add(sums[i], n)
        for face, smooth, n in zip(self.faces, self.smooth, normals):
            plane = max(range(3), key=lambda i: abs(n[i]))
            a, b = (plane + 1) % 3, (plane + 2) % 3
            yield [(self.vertices[i], unit(sums[i]) if smooth else n,
                    (self.vertices[i][a], self.vertices[i][b])) for i in face]


def rings(rows, smooth=True):
    """Stitch equally sampled rings and cap both ends with flat fans."""
    n = len(rows[0])
    if len(rows) < 2 or n < 3 or any(len(r) != n for r in rows):
        raise ValueError("Inconsistent cross-sections")
    verts = [point for row in rows for point in row]
    faces = []
    for k in range(0, len(verts) - n, n):
        for i in range(n):
            a, b = k + i, k + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    flags = [smooth] * len(faces)
    for k in (0, len(verts) - n):
        centre = tuple(sum(axis) / n for axis in zip(*verts[k:k + n]))
        c = len(verts)
        verts.append(centre)
        for i in range(n):
            a, b = k + i, k + (i + 1) % n
            faces.append((c, b, a) if k == 0 else (c, a, b))
            flags.append(False)
    return Mesh(verts, faces, flags)


def signed_power(x, power):
    if abs(x) < 1e-10:
        return 0.
    return (1 if x > 0 else -1) * abs(x) ** power


def loft(stations, n=16, power=1., smooth=True, phase=0.):
    """Sections are (x, y, z, half_beam, half_height) in increasing X."""
    profile = [(signed_power(cos(tau * (i + phase) / n), power),
                signed_power(sin(tau * (i + phase) / n), power)) for i in range(n)]
    return rings([[(x, y + w * u, z + h * v) for u, v in profile]
                  for x, y, z, w, h in stations], smooth)


def spindle(profile, y=0., z=0., **kwargs):
    """Lathe about X. Each row gives X and the radius or both radii."""
    return loft([(p[0], y, z, p[1], p[-1]) for p in profile], **kwargs)


def oval(centre, radii, n=16, steps=10, power=1.):
    x, y, z = centre
    a, b, c = radii
    profile = []
    for i in range(steps + 1):
        angle = (i / steps - .5) * (tau / 2 - .18)
        r = signed_power(cos(angle), power)
        profile.append((x + a * signed_power(sin(angle), power), b * r, c * r))
    return spindle(profile, y, z, n=n, power=power)


def sweep(path, n=12, power=1., smooth=True):
    """Sweep elliptical cross-sections along a 3D rail. Width lies in the XY plane."""
    rows = []
    for i, point in enumerate(path):
        centre, w, h = point[:3], point[3], point[4]
        tangent = unit(sub(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)]))
        side = unit((-tangent[1], tangent[0], 0))
        up = cross(tangent, side)
        row = []
        for j in range(n):
            angle = tau * j / n
            u = scale(side, w * signed_power(cos(angle), power))
            v = scale(up, h * signed_power(sin(angle), power))
            row.append(add(centre, add(u, v)))
        rows.append(row)
    return rings(rows, smooth)


def plate(outline, z, height, bevel=0., slope=0.):
    """Extrude a convex plan, chamfer the upper and lower edges, then set dihedral."""
    x0 = sum(x for x, y in outline) / len(outline)
    y0 = sum(y for x, y in outline) / len(outline)
    area = sum(x * b - y * a for (x, y), (a, b) in zip(outline, outline[1:] + outline[:1]))
    if area < 0:
        outline = outline[::-1]
    low, high = z - height / 2, z + height / 2
    offsets = [(low, 1.), (high, 1.)]
    if bevel:
        inset = bevel / min(max(abs(x - x0), abs(y - y0)) for x, y in outline)
        rise = min(height * .4, bevel)
        offsets = [(low, 1 - inset), (low + rise, 1), (high - rise, 1), (high, 1 - inset)]
    rows = [[(x0 + (x - x0) * s, y0 + (y - y0) * s, h + slope * (y - y0) * s)
             for x, y in outline] for h, s in offsets]
    return rings(rows, False)


def block(centre, size, bevel=0., cut=0.):
    x, y, z = centre
    a, b = size[0] / 2, size[1] / 2
    c = min(cut, a * .8, b * .8)
    outline = [(-a, -b), (a, -b), (a, b), (-a, b)]
    if c:
        outline = [(-a, -b + c), (-a + c, -b), (a - c, -b), (a, -b + c),
                   (a, b - c), (a - c, b), (-a + c, b), (-a, b - c)]
    return plate([(x + u, y + v) for u, v in outline], z, size[2], bevel)


def vertical(mesh):
    """Rotate a longitudinal part so +X points up."""
    return mesh.transform(lambda x, y, z: (-z, y, x))


class Part(NamedTuple):
    name: str
    material: str
    mesh: Mesh


class Mount(NamedTuple):
    name: str
    position: Vec
    forward: bool


def shell(profile, arc, n=8, inset=.93, y=0., z=0.):
    """A closed longitudinal strip of armour, with circular angles in degrees."""
    a, b = (t / 360 * tau for t in arc)
    verts, faces, flags = [], [], []
    m = n + 1
    for x, w, h in profile:
        for i in range(m):
            t = a + (b - a) * i / n
            for r in (1., inset):
                verts.append((x, y + w * r * cos(t), z + h * r * sin(t)))

    def quad(face, smooth=False):
        faces.append(face)
        flags.append(smooth)

    for k in range(len(profile) - 1):
        for i in range(n):
            p = 2 * (k * m + i)
            q = p + 2 * m
            quad((p, p + 2, q + 2, q), True)
            quad((p + 1, q + 1, q + 3, p + 3), True)
            if i == 0:
                quad((p, q, q + 1, p + 1))
            if i == n - 1:
                quad((p + 2, p + 3, q + 3, q + 2))
            if k == 0:
                quad((p, p + 1, p + 3, p + 2))
            if k == len(profile) - 2:
                quad((q, q + 2, q + 3, q + 1))
    return Mesh(verts, faces, flags)
