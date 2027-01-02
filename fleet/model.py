"""The authoring contract shared by all ship recipes."""

from contextlib import contextmanager
from dataclasses import dataclass, field
from math import isfinite
from typing import NamedTuple

from .geometry import Mesh, Mount, Part, bounds, cross, dot, scale, sub


class Finish(NamedTuple):
    srgb: str
    metal: float
    rough: float
    glow: float = 0.

    @property
    def linear(self):
        def convert(c):
            return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
        return tuple(convert(c / 255) for c in bytes.fromhex(self.srgb))


FINISHES = {
    # Terran
    "Ceramic": Finish("D2DDE2", .34, .34),
    "Alloy": Finish("869CB0", .62, .32),
    "Graphite": Finish("243244", .65, .39),
    "Titanium": Finish("50647E", .76, .28),
    "Solar": Finish("FFB121", .33, .34),
    "Visor": Finish("15456B", .46, .14),
    "Ice": Finish("71EDFF", .1, .22, 1.),
    "Flame": Finish("FF773A", .1, .3, 1.),
    # Katuri
    "Carapace": Finish("B82C3D", .37, .31),
    "Vermilion": Finish("EC5836", .32, .28),
    "Wine": Finish("721D39", .48, .34),
    "Tendon": Finish("271534", .45, .36),
    "Indigo": Finish("463981", .52, .31),
    "Gold": Finish("F9A043", .61, .26),
    "Ocellus": Finish("087E92", .53, .16, .105),
    "Pearl": Finish("4CFCE5", .06, .20, 1.),
    # Syrrith
    "Emerald": Finish("2A6C2E", .20, .32),
    "Jade": Finish("468A4A", .18, .32),
    "Night": Finish("16251A", .35, .36),
    "Ivory": Finish("C6BC9C", .05, .38),
    "Rib": Finish("4B443A", .70, .38),
    "Spring": Finish("7CFF6C", .05, .25, 1.),
    # Ozuun
    "Amethyst": Finish("6E4A78", .05, .22),
    "Obsidian": Finish("2A2230", .05, .12),
    "Quartz": Finish("A878B4", .0, .15),
    "Inlay": Finish("D4CED8", 1., .24),
    "Violet": Finish("C66CFF", .0, .3, 1.),
    # Aurean
    "Aurum": Finish("CFA045", .62, .33),
    "Brass": Finish("8C6836", .50, .38),
    "Bone": Finish("C4BCA6", .12, .42),
    "Sable": Finish("332F39", .45, .27),
    "Prism": Finish("6B2FB8", .20, .12, .30),
    "Lilac": Finish("B98CFF", .06, .20, 1.),
}


@dataclass
class Ship:
    name: str
    faction: str
    role: str
    length: float
    lod: int = 0
    parts: list[Part] = field(default_factory=list)
    mounts: list[Mount] = field(default_factory=list)
    hulls: list[Mesh] = field(default_factory=list)

    @property
    def asset(self):
        return f"SM_{self.faction}_{self.name}"

    @property
    def fine(self):
        return self.lod == 0

    @property
    def extent(self):
        return bounds(v for p in self.parts for v in p.mesh.vertices)

    @property
    def triangles(self):
        return sum(len(f) - 2 for p in self.parts for f in p.mesh.faces)

    def put(self, name, material, mesh):
        self.parts.append(Part(name, material, mesh))

    def mount(self, name, position, yaw=0):
        self.mounts.append(Mount(name, position, yaw))

    @contextmanager
    def pair(self):
        """Draw the port assembly once. Mirror its winding, mounts and collision."""
        p, m, c = len(self.parts), len(self.mounts), len(self.hulls)
        yield

        def reflect(mesh):
            return mesh.transform(lambda x, y, z: (x, -y, z), flip=True)

        for i, (name, mat, mesh) in enumerate(self.parts[p:], start=p):
            self.parts[i] = Part(name + "_L", mat, mesh)
            self.put(name + "_R", mat, reflect(mesh))
        for i, (name, pos, yaw) in enumerate(self.mounts[m:], start=m):
            x, y, z = pos
            self.mounts[i] = Mount(name + "_L", pos, yaw)
            self.mount(name + "_R", (x, -y, z), -yaw if abs(yaw) == 90 else yaw)
        self.hulls.extend(reflect(h) for h in self.hulls[c:])

    def fit(self, reference_bounds=None):
        """Bake the same design-space transform into both LODs, hulls and sockets."""
        low, high = reference_bounds or self.extent
        origin = tuple((a + b) / 2 for a, b in zip(low, high))
        factor = self.length / (high[0] - low[0])

        def bake(*p):
            return scale(sub(p, origin), factor)

        self.parts = [Part(n, mat, mesh.transform(bake)) for n, mat, mesh in self.parts]
        self.hulls = [mesh.transform(bake) for mesh in self.hulls]
        self.mounts = [Mount(n, bake(*pos), f) for n, pos, f in self.mounts]
        return self

    def validate(self):
        if not (self.parts and self.hulls and self.length > 0):
            raise ValueError(f"{self.name} needs geometry, collision and a positive length")
        names = set()
        for name, material, mesh in self.parts:
            if name in names or material not in FINISHES:
                raise ValueError(f"Duplicate part or unknown finish: {name}, {material}")
            names.add(name)
            check_mesh(mesh, name)
        for i, hull in enumerate(self.hulls):
            check_mesh(hull, f"Collision {i}")
        for name, pos, yaw in self.mounts:
            if name in names or yaw not in (0, 90, -90, 180) or not all(map(isfinite, pos)):
                raise ValueError(f"Invalid mount {name}")
            names.add(name)
        if not any(m.yaw == 180 for m in self.mounts) or not any(m.yaw != 180 for m in self.mounts):
            raise ValueError(f"{self.name} needs both mission sockets and drives")


def check_mesh(mesh, label):
    """Check individual closed components before they are batched by finish."""
    edges = set()
    volume6 = 0.
    if not mesh.faces or len(mesh.faces) != len(mesh.smooth):
        raise ValueError(f"{label}: missing faces or smoothing flags")
    for a, b, c in mesh.triangles():
        p, q, r = (mesh.vertices[i] for i in (a, b, c))
        normal = cross(sub(q, p), sub(r, p))
        if not dot(normal, normal) > 1e-18:
            raise ValueError(f"{label}: degenerate triangle {a}, {b}, {c}")
        volume6 += dot(p, normal)
        for edge in ((a, b), (b, c), (c, a)):
            if edge in edges:
                raise ValueError(f"{label}: inconsistent winding at {edge}")
            edges.add(edge)
    if not isfinite(volume6) or volume6 <= 0 or any((b, a) not in edges for a, b in edges):
        raise ValueError(f"{label}: open, invalid or inside out")
