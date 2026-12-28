import json
from math import isclose
import struct
import unittest

from fleet.geometry import block, dot, oval, spindle, sweep
from fleet.glb import encode, unreal_cm, y_up
from fleet.model import Ship, check_mesh


class GeometryTests(unittest.TestCase):
    def test_closed_shapes(self):
        for mesh in (block((0, 0, 0), (1, 2, 3), .05, .1),
                     oval((5, 0, 0), (1, 2, 1)),
                     spindle([(-2, .5), (1, 2), (3, .5)]),
                     sweep([(0, 1, 1, 1, 1), (3, 2, 0, .6, .6)])):
            check_mesh(mesh, "test")
            for face in mesh.corners():
                for _, n, _ in face:
                    self.assertTrue(isclose(dot(n, n), 1.))

    def test_broken_mesh_detected(self):
        mesh = block((0, 0, 0), (1, 2, 3))
        mesh.faces[0] = mesh.faces[0][::-1]
        with self.assertRaisesRegex(ValueError, "winding"):
            check_mesh(mesh, "test")

    def test_pair(self):
        ship = Ship("Test", "Terran", "Test", 10.)
        with ship.pair():
            b = block((2, 1, 0), (2, 1, 1))
            ship.put("Body", "Alloy", b)
            ship.hulls.append(b)
            ship.mount("Gun", (3, 1, 0))
            ship.mount("Drive", (1, 1, 0), False)
        ship.fit()
        ship.validate()
        self.assertEqual(ship.mounts[0].name, "Gun_L")
        self.assertEqual(ship.mounts[2].name, "Gun_R")
        self.assertEqual(ship.mounts[2].position, (5, -5, 0))
        self.assertEqual(unreal_cm(ship.mounts[2].position), [500., 500., 0.])
        self.assertEqual(y_up((1, 2, 3)), (1, 3, -2))

        data = encode(ship)
        magic, version, length, size, kind = struct.unpack_from("<4sIII4s", data)
        self.assertEqual((magic, version, length, kind), (b"glTF", 2, len(data), b"JSON"))
        parsed = json.loads(data[20:20 + size])
        self.assertEqual(len(parsed["meshes"][0]["primitives"]), 1)
        self.assertEqual(parsed["accessors"][0]["max"], [5., 2.5, 7.5])
