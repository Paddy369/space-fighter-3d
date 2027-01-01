"""Regression tests for AI ship pipeline QA gates (Stage 1 border & glTF texCoord/Occlusion)."""

import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from prep_stage1_views import validate_stage1_border


def _make_glb_bytes(gltf_dict: dict) -> bytes:
    payload = json.dumps(gltf_dict).encode("utf-8")
    pad = (4 - (len(payload) % 4)) % 4
    payload += b" " * pad
    total = 12 + 8 + len(payload)
    header = struct.pack("<III", 0x46546C67, 2, total)
    chunk_hdr = struct.pack("<II", len(payload), 0x4E4F534A)
    return header + chunk_hdr + payload


def _check_glb_textures(glb_bytes: bytes):
    chunk_len = struct.unpack("<I", glb_bytes[12:16])[0]
    gltf = json.loads(glb_bytes[20:20 + chunk_len].decode("utf-8"))
    mats = gltf.get("materials") or []
    bad = []
    has_occ = False
    for i, m in enumerate(mats):
        pbr = m.get("pbrMetallicRoughness") or {}
        for k, info in (
            ("baseColorTexture", pbr.get("baseColorTexture")),
            ("metallicRoughnessTexture", pbr.get("metallicRoughnessTexture")),
            ("normalTexture", m.get("normalTexture")),
            ("occlusionTexture", m.get("occlusionTexture")),
            ("emissiveTexture", m.get("emissiveTexture")),
        ):
            if info is None:
                continue
            if k == "occlusionTexture":
                has_occ = True
            tc = info.get("texCoord", 0)
            if tc is not None and tc < 0:
                bad.append((i, k, tc))
    return len(bad) == 0, has_occ, bad


class AiPipelineGateTests(unittest.TestCase):
    def test_vesper_stage1_views_pass_border_gate(self):
        vdir = ROOT / "build" / "ai_ships" / "vesper" / "stage1_views"
        expected = ("front.png", "rear.png", "top.png", "bottom.png", "side.png")
        for name in expected:
            p = vdir / name
            self.assertTrue(p.is_file(), f"Missing {p}")
            res = validate_stage1_border(p)
            self.assertTrue(res["ok"], f"{name} failed border gate: {res}")

    def test_dark_space_concept_fails_border_gate(self):
        raw_citadel = ROOT / "images" / "alien_renders" / "Gemini_Generated_Image_89bd88b8ff5c1abe.jpeg"
        self.assertTrue(raw_citadel.is_file())
        res = validate_stage1_border(raw_citadel)
        self.assertFalse(res["ok"], f"Dark space image unexpectedly passed border gate: {res}")

    def test_glb_gate_rejects_negative_texcoord(self):
        bad_glb = _make_glb_bytes({
            "asset": {"version": "2.0"},
            "materials": [{
                "name": "BadMat",
                "pbrMetallicRoughness": {"baseColorTexture": {"index": 0, "texCoord": -1}},
            }],
        })
        ok, has_occ, bad = _check_glb_textures(bad_glb)
        self.assertFalse(ok)
        self.assertFalse(has_occ)
        self.assertEqual(bad, [(0, "baseColorTexture", -1)])

    def test_glb_gate_accepts_valid_pbr_with_occlusion(self):
        good_glb = _make_glb_bytes({
            "asset": {"version": "2.0"},
            "materials": [{
                "name": "GoodMat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0, "texCoord": 0},
                    "metallicRoughnessTexture": {"index": 1, "texCoord": 0},
                },
                "normalTexture": {"index": 2, "texCoord": 0},
                "occlusionTexture": {"index": 1, "texCoord": 0},
            }],
        })
        ok, has_occ, bad = _check_glb_textures(good_glb)
        self.assertTrue(ok)
        self.assertTrue(has_occ)
        self.assertEqual(bad, [])

    def test_published_vesper_glb_passes_texcoord_and_occlusion(self):
        glb = ROOT / "build" / "published" / "vesper" / "SM_Katuri_Vesper.glb"
        if not glb.is_file():
            self.skipTest("Vesper GLB not built yet")
        ok, has_occ, bad = _check_glb_textures(glb.read_bytes())
        self.assertTrue(ok, f"Invalid texCoords in {glb}: {bad}")
        self.assertTrue(has_occ, f"Missing occlusionTexture in {glb}")

    def test_vesper_artifact_audit_passes(self):
        insp_dir = ROOT / "build" / "ai_ships" / "vesper" / "inspect"
        audit_path = insp_dir / "artifact_audit.json"
        if not audit_path.is_file():
            self.skipTest("Vesper artifact_audit.json not built yet")
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        self.assertTrue(audit["audit_passed"], f"Artifact audit failed: {audit}")
        self.assertLessEqual(audit["hull_totals"]["spike_pct"], 15.0)
        self.assertEqual(audit["lod0_totals"]["non_manifold_edges"], 0)
        for sheet_name in ("clay_sheet.png", "zones_clay_sheet.png", "zones_textured_sheet.png"):
            self.assertTrue((insp_dir / sheet_name).is_file(), f"Missing {sheet_name}")

    def test_built_katuri_ships_pass_qa_and_artifact_audits(self):
        ships = (
            "vesper", "nautilus", "mite", "nymph", "wasp",
            "scarab", "talon", "sickle", "manta", "calyx",
            "citadel", "chrysalis",
        )
        checked = 0
        for ship in ships:
            qa_path = ROOT / "build" / "ai_ships" / ship / "qa" / "qa_report.json"
            audit_path = ROOT / "build" / "ai_ships" / ship / "inspect" / "artifact_audit.json"
            if not qa_path.is_file() or not audit_path.is_file():
                continue
            checked += 1
            qa = json.loads(qa_path.read_text(encoding="utf-8"))
            audit = json.loads(audit_path.read_text(encoding="utf-8"))
            self.assertTrue(qa["checks_passed"], f"{ship} QA failed: {qa.get('failures')}")
            self.assertTrue(qa["verify_glb_passed"], f"{ship} verify.py failed")
            self.assertTrue(audit["audit_passed"], f"{ship} artifact audit failed")
            self.assertLessEqual(audit["hull_totals"]["spike_pct"], 15.0, f"{ship} spike_pct > 15%")
            self.assertEqual(audit["lod0_totals"]["non_manifold_edges"], 0, f"{ship} nm != 0")
            for nm in audit.get("normal_maps", []):
                self.assertLessEqual(nm["high_freq_pct"], 12.0, f"{ship} {nm['image']} high_freq_pct > 12%")
        if checked == 0:
            self.skipTest("No built Katuri ships found under build/ai_ships/")

    def test_built_terran_ships_pass_qa_and_glb_gates(self):
        ships = (
            "hornet", "petrel", "kestrel", "dart", "corsair",
            "anvil", "bulwark", "twinboom", "atlas", "halberd", "lancer",
            "bastion", "haven", "outpost", "fortress",
        )
        checked = 0
        for ship in ships:
            qa_path = ROOT / "build" / "ai_ships" / ship / "qa" / "qa_report.json"
            if not qa_path.is_file():
                continue
            checked += 1
            qa = json.loads(qa_path.read_text(encoding="utf-8"))
            self.assertTrue(qa["checks_passed"], f"{ship} QA failed: {qa.get('failures')}")
            self.assertTrue(qa["verify_glb_passed"], f"{ship} verify.py failed")
            self.assertEqual(qa["lod0"]["non_manifold_edges"], 0, f"{ship} nm != 0")
            self.assertLessEqual(qa["lod0"]["open_boundary_edges"], 50, f"{ship} open > 50")
            self.assertTrue(qa["glb_checks"]["texcoord_valid"], f"{ship} invalid texCoord")
            self.assertTrue(qa["glb_checks"]["has_occlusion_texture"], f"{ship} missing occlusionTexture")
        if checked == 0:
            self.skipTest("No built Terran ships found under build/ai_ships/")


if __name__ == "__main__":
    unittest.main()
