"""Geometry and atlas checks for hand-authored hulls. Needs numpy, which Blender's Python also bundles.

Set SF_HULLS=mite,wasp to check some ships only, so several processes can share the fleet.
"""

from collections import Counter
import importlib
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "blender")]

from fleet.catalog import DESIGNS

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "numpy is not installed for this Python")
class AuthoredHullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit = importlib.import_module("hardsurface")
        cls.hulls = {}
        chosen = set(filter(None, os.environ.get("SF_HULLS", "").split(",")))
        for path in sorted((ROOT / "blender").glob("*_design.py")):
            if chosen and path.stem.removesuffix("_design") not in chosen:
                continue
            design = importlib.import_module(path.stem)
            cls.hulls[path.stem.removesuffix("_design")] = (design, design.build().parts)

    def test_length_and_detail_levels(self):
        for key, (_, parts) in self.hulls.items():
            with self.subTest(key):
                points = np.array([v for p in parts for v in p.lods[0].verts])
                length = DESIGNS[key].length_m
                self.assertLess(abs(np.ptp(points[:, 0]) / length - 1), .01)
                # Ships turn around their origin, and unreal/verify_fleet.py allows one percent.
                self.assertLess(abs(points[:, 0].max() + points[:, 0].min()) / 2, .01 * length)
                near, far = (sum(len(f) - 2 for p in parts if p.lods[i] for f in p.lods[i].faces) for i in (0, 1))
                self.assertLess(far / near, .45)

    def test_curved_skins_cover_their_cores(self):
        """A skin made of flat cells must not dip below the core it wraps, at either detail level."""
        for key, (_, parts) in self.hulls.items():
            cores = {id(p.style["body"]): p.style["inset"] for p in parts if "inset" in p.style}
            for part in parts:
                for near, limit in zip(part.style.get("sag", ()), cores.get(id(part.style.get("body")), ())):
                    self.assertLess(near, limit, (key, part.name))

    def test_parts_are_closed(self):
        for key, (_, parts) in self.hulls.items():
            for part in parts:
                for shape in filter(None, part.lods):
                    edges = Counter(frozenset(e) for f in shape.faces for e in zip(f, f[1:] + f[:1]))
                    for edge, uses in edges.items():
                        self.assertEqual(len(edge), 2, (key, part.name))
                        if uses != 2:
                            # Only skins cut on the mirror plane may be open.
                            self.assertEqual(uses, 1, (key, part.name))
                            self.assertTrue(all(abs(shape.verts[i][1]) < 1e-5 for i in edge), (key, part.name))

    def test_plates_face_outward(self):
        """Unreal hides back faces, so an inverted plate leaves a hole that Blender does not show."""
        for key, (_, parts) in self.hulls.items():
            for part in parts:
                for shape in part.lods if part.kind in ("plate", "ring") else ():
                    if not shape:
                        continue
                    top = np.array([shape.verts[i] for i in shape.faces[0]])
                    area = sum(np.cross(p - top[0], q - top[0]) for p, q in zip(top[1:], top[2:]))
                    self.assertGreater(area @ part.frame.n, 0, f"{key} {part.name}")

    def test_faces_have_area(self):
        for key, (_, parts) in self.hulls.items():
            for part in parts:
                for shape in filter(None, part.lods):
                    verts = np.array(shape.verts)
                    for face in shape.faces:
                        q = verts[list(face)]
                        size = np.linalg.norm(sum(np.cross(a - q[0], b - q[0]) for a, b in zip(q[1:], q[2:])))
                        self.assertGreater(size, 1e-9, (key, part.name))

    def test_drives_surround_their_sockets(self):
        for key, (design, parts) in self.hulls.items():
            points = np.array([v for p in parts for v in p.lods[0].verts])
            points = np.concatenate((points, points * (1, -1, 1)))
            for name, (x, y, z), _ in design.SOCKETS:
                if not name.startswith("Engine"):
                    continue
                # Grow the search until it holds one whole nozzle ring, so neighbouring drives stay out.
                off = np.hypot(points[:, 1] - y, points[:, 2] - z)
                level = abs(points[:, 0] - x) < .2 * DESIGNS[key].length_m / 12
                reach = 1.1 * abs(x) / 12 + .2
                near = next((points[level & (off < r)] for r in np.linspace(.1, 1, 19) * reach if (level & (off < r)).sum() > 60), points[level & (off < reach)])
                self.assertGreater(len(near), 20, (key, name))
                self.assertLess(np.hypot(*(near[:, 1:].mean(0) - (y, z))), .06, (key, name))

    def test_blue_paint_does_not_light_up_as_ports(self):
        # Capital.ush turns saturated blue into lit ports, except on hulls with a baked emissive map.
        shader = (ROOT / "unreal/shaders/Capital.ush").read_text()
        binding = (ROOT / "unreal/apply_capital_detail.py").read_text()
        self.assertIn("HasWindows > 2 ? 0", shader)
        self.assertIn("glow = (5. if authored", binding)

    def test_paint_noise_takes_large_seeds(self):
        """Each part seeds its own paint, and the largest ships have thousands of parts."""
        paint = importlib.import_module("hull_paint")
        points = np.linspace(-40, 40, 300, dtype=np.float32).reshape(-1, 3)
        for values in (paint.noise(points, 9000), paint.polygons(points[:, 0], points[:, 1], .4, 9000)):
            self.assertTrue(((values >= 0) & (values <= 1)).all())
            self.assertGreater(np.ptp(values), .5)

    def test_atlas_islands_do_not_overlap(self):
        rng = np.random.default_rng(4)
        sizes = {i: tuple(rng.uniform(.05, .6, 2)) for i in range(300)}
        group = {i: "glow" if i < 20 else i % 2 for i in sizes}
        scale, spots = self.kit.pack(sizes, 1024, 2, group, moat=16)
        used = np.zeros((1024, 1024), dtype=int)
        glow = np.zeros((1024, 1024), dtype=bool)
        for key, (x, y, turned) in spots.items():
            w, h = (int(np.ceil(s * scale)) for s in (sizes[key][::-1] if turned else sizes[key]))
            used[y:y + h, x:x + w] += 1
            if group[key] == "glow":
                glow[max(0, y - 15):y + h + 15, max(0, x - 15):x + w + 15] = True
        self.assertEqual(used.max(), 1)
        for key, (x, y, _) in spots.items():
            if group[key] != "glow":
                self.assertFalse(glow[y, x], "a light sits too close to armour")


if __name__ == "__main__":
    unittest.main()
