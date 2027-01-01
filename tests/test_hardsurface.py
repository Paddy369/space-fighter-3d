"""Geometry and atlas checks for hand-authored hulls. Needs numpy, which Blender's Python also bundles."""

from collections import Counter
import importlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "numpy is not installed for this Python")
class AuthoredHullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit = importlib.import_module("hardsurface")
        cls.design = importlib.import_module("twinboom_design")
        cls.parts = cls.design.build().parts

    def test_length_and_detail_levels(self):
        points = np.array([v for p in self.parts for v in p.lods[0].verts])
        self.assertAlmostEqual(np.ptp(points[:, 0]), 24., places=3)
        near, far = (sum(len(f) - 2 for p in self.parts if p.lods[i] for f in p.lods[i].faces) for i in (0, 1))
        self.assertLess(far / near, .45)

    def test_parts_are_closed(self):
        for part in self.parts:
            for shape in filter(None, part.lods):
                edges = Counter(frozenset(e) for f in shape.faces for e in zip(f, f[1:] + f[:1]))
                for edge, uses in edges.items():
                    self.assertEqual(len(edge), 2, part.name)
                    if uses != 2:
                        # Only shells cut on the mirror plane may be open.
                        self.assertEqual(uses, 1, part.name)
                        self.assertTrue(all(abs(shape.verts[i][1]) < 1e-5 for i in edge), part.name)

    def test_drives_and_muzzles_surround_their_sockets(self):
        points = np.array([v for p in self.parts for v in p.lods[0].verts])
        for name, (x, y, z), _ in self.design.SOCKETS:
            near = points[(abs(points[:, 0] - x) < .15) & (np.hypot(points[:, 1] - y, points[:, 2] - z) < .8)] if y > 0 else None
            if near is not None:
                self.assertGreater(len(near), 20, name)
                self.assertLess(np.hypot(*(near[:, 1:].mean(0) - (y, z))), .05, name)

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
