import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

from fleet.catalog import DESIGNS, build_pair
from fleet.glb import encode, write_pair
from fleet.interchange import collision_file


def chunks(path):
    data = path.read_bytes()
    magic, version, length, size, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, length, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError(f"{path} has a bad header")
    doc = json.loads(data[20:20 + size])
    payload = data[28 + size:]
    if struct.unpack_from("<I4s", data, 20 + size) != (len(payload), b"BIN\0"):
        raise ValueError(f"{path} has a bad binary buffer")
    return doc, payload


class ExportTests(unittest.TestCase):
    def test_packages(self):
        for key in DESIGNS:
            with self.subTest(key=key), TemporaryDirectory() as work:
                out = Path(work)
                near, far = build_pair(key)
                info = write_pair(out, near, far)
                file = out / (near.asset + ".glb")
                collision_file(file, [(m.vertices, m.triangles()) for m in near.hulls])
                self.assertEqual(json.loads((out / "ship.json").read_text()), info)
                for lod, suffix in enumerate(("", "_LOD1")):
                    glb, data = chunks(out / (near.asset + suffix + ".glb"))
                    self.assertEqual(len(glb["meshes"]), 1)
                    self.assertEqual(len(data), glb["buffers"][0]["byteLength"])
                    counts = []
                    for prim in glb["meshes"][0]["primitives"]:
                        self.assertEqual(set(prim["attributes"]), {"POSITION", "NORMAL", "TEXCOORD_0"})
                        index = glb["accessors"][prim["indices"]]
                        counts.append(index["count"])
                    self.assertEqual(sum(counts), 3 * info["triangles"][lod])
                glb, data = chunks(file)
                packed, more_data = chunks(out / "ue" / file.name)
                self.assertTrue(more_data.startswith(data))
                self.assertEqual(packed["meshes"][0], glb["meshes"][0])
                self.assertEqual(len(packed["meshes"]), 1 + len(near.hulls))
                for i, node in enumerate(packed["nodes"][1:]):
                    self.assertEqual(node["name"], f"UCX_{near.asset}_{i:02}")
                self.assertEqual(info["size_cm"][0], near.length * 100)

    def test_editable_hierarchy(self):
        for key in DESIGNS:
            with self.subTest(key=key):
                ship, _ = build_pair(key)
                data = encode(ship, editable=True)
                size, = struct.unpack_from("<I", data, 12)
                doc = json.loads(data[20:20 + size])
                self.assertEqual(len(doc["meshes"]), len(ship.parts))
                nodes = doc["nodes"]
                roots = doc["scenes"][0]["nodes"]
                groups = {nodes[i]["name"]: nodes[i]["children"] for i in roots}
                names = {nodes[i]["name"] for i in groups["Sockets"]}
                self.assertEqual(names, {mount.name for mount in ship.mounts})
                children = [i for group in groups.values() for i in group]
                self.assertEqual(sorted(children + roots), list(range(len(nodes))))

    def test_rebuild_is_repeatable(self):
        self.assertEqual(encode(build_pair("vesper")[0]), encode(build_pair("vesper")[0]))

    def test_twinboom_arm_alignment(self):
        with TemporaryDirectory() as work:
            portable = write_pair(Path(work), *build_pair("twinboom"))
        packages = [portable]
        published = Path(__file__).resolve().parents[1] / "build/published/twinboom/ship.json"
        if published.exists():
            packages.append(json.loads(published.read_text()))
        for info in packages:
            self.assertEqual(info["asset"], "SM_Terran_Twinboom")
            self.assertEqual(info["size_cm"][0], 2400)
            mounts = {s["name"]: s for s in info["sockets"]}
            self.assertEqual(len(mounts), 6)
            for side, sign in (("L", -1), ("R", 1)):
                arm = mounts["Weapon_Arm_" + side]
                x, y, z = arm["position_cm"]
                self.assertEqual(arm["yaw_degrees"], 0)
                self.assertGreater(x, 1200)
                self.assertAlmostEqual(y, sign * 657, delta=5)
                for drive in ("Main", "Outer"):
                    engine = mounts[f"Engine_{drive}_{side}"]
                    self.assertLess(engine["position_cm"][0], -1200)
                    self.assertEqual(abs(engine["yaw_degrees"]), 180)

    def test_carrier_launch_vectors(self):
        with TemporaryDirectory() as work:
            info = write_pair(Path(work), *build_pair("chrysalis"))
            bays = [s for s in info["sockets"] if s["name"].startswith("Bay_")]
            self.assertEqual(len(bays), 4)
            for bay in bays:
                self.assertEqual(bay["yaw_degrees"], -90 if bay["name"].endswith("_L") else 90)
                self.assertGreater(bay["yaw_degrees"] * bay["position_cm"][1], 0)
        with TemporaryDirectory() as work:
            info = write_pair(Path(work), *build_pair("calyx"))
            bays = [s for s in info["sockets"] if s["name"].startswith("Bay_")]
            self.assertEqual(len(bays), 2)
            for bay in bays:
                self.assertEqual(bay["yaw_degrees"], -90 if bay["name"].endswith("_L") else 90)
                self.assertGreater(bay["yaw_degrees"] * bay["position_cm"][1], 0)
        with TemporaryDirectory() as work:
            info = write_pair(Path(work), *build_pair("haven"))
            bays = [s for s in info["sockets"] if s["name"] == "Bay_Stern"]
            self.assertEqual(len(bays), 1)
            self.assertEqual(bays[0]["yaw_degrees"], 180)
            weapons = [s for s in info["sockets"] if s["name"].startswith("Weapon_Bow_")]
            self.assertEqual(len(weapons), 2)
            for w in weapons:
                self.assertEqual(w["yaw_degrees"], 0)
