from configparser import ConfigParser
from math import isclose
from pathlib import Path
import re
import unittest

from fleet.catalog import DESIGNS, build_pair
from fleet.geometry import bounds


def hits(mesh, mount):
    """Project triangles onto the muzzle's YZ plane and test the X intercept."""
    if abs(mount.yaw) == 90:
        x, y, z = mount.position
        mount = mount._replace(position=(y, -x, z), yaw=0 if mount.yaw == 90 else 180)
        mesh = mesh.transform(lambda a, b, c: (b, -a, c))
    x, y, z = mount.position
    low, high = bounds(mesh.vertices)
    if not (low[1] <= y <= high[1] and low[2] <= z <= high[2]):
        return False
    for i, j, k in mesh.triangles():
        a, b, c = (mesh.vertices[idx] for idx in (i, j, k))
        dy, dz = y - a[1], z - a[2]
        uy, uz = b[1] - a[1], b[2] - a[2]
        vy, vz = c[1] - a[1], c[2] - a[2]
        det = uy * vz - uz * vy
        if abs(det) < 1e-12:
            continue
        u, v = (dy * vz - dz * vy) / det, (dz * uy - dy * uz) / det
        if min(u, v, 1 - u - v) > -1e-7:
            t = (1 - u - v) * a[0] + u * b[0] + v * c[0] - x
            if (t if mount.yaw == 0 else -t) > 1e-6:
                return True
    return False


def isolated_parts(parts):
    """Catch floating details using connected groups of intersecting part bounds."""
    boxes = {part.name: bounds(part.mesh.vertices) for part in parts}
    pending = [boxes.pop(parts[0].name)]
    while pending:
        low, high = pending.pop()
        for name, (a, b) in list(boxes.items()):
            if all(low[k] <= b[k] + 1e-6 and high[k] >= a[k] - 1e-6 for k in range(3)):
                pending.append(boxes.pop(name))
    return list(boxes)


class FleetTests(unittest.TestCase):
    def test_unreal_catalog_matches_portable_fleet(self):
        source = Path(__file__).resolve().parents[1] / "unreal/SpaceFighter/Source/SpaceFighter"
        catalog = (source / "ShipCatalog.cpp").read_text()
        entries = [re.findall(r'TEXT\("([^"]+)"\)', line) for line in catalog.splitlines()
                   if 'MakeSpec(TEXT(' in line]
        self.assertCountEqual([row[0] for row in entries], DESIGNS)
        for key, _, folder, asset in entries:
            self.assertEqual(folder, f"{DESIGNS[key].faction}_{key.title()}")
            self.assertEqual(asset, f"SM_{folder}")

    def test_ship_archive_lists_every_ship_by_faction(self):
        source = Path(__file__).resolve().parents[1] / "unreal/SpaceFighter/Source/SpaceFighter"
        keys = re.findall(r'^        \{TEXT\("(\w+)"\), TEXT\("[A-Z ]+"\),', (source / "ShipArchive.cpp").read_text(), re.M)
        self.assertCountEqual(keys, DESIGNS)
        first = re.search(r"FirstShip\[\] = \{([\d, ]+)", (source / "ShipArchive.h").read_text()).group(1)
        first = [int(n) for n in first.strip(", ").split(",")] + [len(keys)]
        groups = [{DESIGNS[k].faction for k in keys[a:b]} for a, b in zip(first, first[1:])]
        self.assertEqual(groups, [{"Katuri"}, {"Terran"}, {"Syrrith"}, {"Ozuun"}, {"Aurean"}])

    def test_runtime_game_config_ini(self):
        cfg_path = Path(__file__).resolve().parents[1] / "unreal/SpaceFighter/Config/SpaceFighterConfig.ini"
        self.assertTrue(cfg_path.is_file(), f"Missing {cfg_path}")
        parser = ConfigParser()
        parser.read(cfg_path, encoding="utf-8")
        for section in ("Player", "Elevation", "Weapons", "Scale", "AI", "Campaign", "Thrusters"):
            self.assertIn(section, parser, f"Missing [{section}] in SpaceFighterConfig.ini")
            self.assertGreater(len(parser[section]), 0)
            for key, val in parser[section].items():
                float(val)
        for section in parser.sections():
            if section.startswith("Ship."):
                ship_key = section.split(".", 1)[1].lower()
                self.assertIn(ship_key, DESIGNS, f"Unknown ship section [{section}] in SpaceFighterConfig.ini")
                for key, val in parser[section].items():
                    float(val)

    def test_designs(self):
        for key, design in DESIGNS.items():
            near, far = build_pair(key)
            with self.subTest(key=key):
                self.assertEqual(near.mounts, far.mounts)
                self.assertLess(far.triangles, near.triangles * .6)
                self.assertLessEqual(near.triangles, 30000)
                self.assertLessEqual(len({p.material for p in near.parts}), 8)
                for a, b in zip(*near.extent):
                    self.assertTrue(isclose(a, -b, abs_tol=1e-6))
                self.assertAlmostEqual(near.extent[1][0] * 2, design.length_m)
            for s in (near, far):
                with self.subTest(key=key, lod=s.lod):
                    s.validate()
                    self.assertEqual(isolated_parts(s.parts), [])
                with self.subTest(paths=key, lod=s.lod):
                    obstructions = [(m.name, p.name) for m in s.mounts for p in s.parts if hits(p.mesh, m)]
                    self.assertEqual(obstructions, [])
