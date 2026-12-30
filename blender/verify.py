"""Read the actual GLBs with Blender's bundled glTF decoder, without a graphics context."""

import argparse
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np


def load_decoder(addon):
    # The add-on entry point registers UI classes. Its standalone I/O modules
    # only need the package path and Blender's bundled NumPy for these meshes.
    spec = importlib.machinery.ModuleSpec("io_scene_gltf2", loader=None, is_package=True)
    spec.submodule_search_locations = [str(addon)]
    sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    from io_scene_gltf2.io.imp.gltf2_io_gltf import glTFImporter
    from io_scene_gltf2.io.imp.gltf2_io_binary import BinaryData

    return glTFImporter, BinaryData.decode_accessor


def check(path, metadata, lod, importer, decode):
    source = importer(str(path), {"import_user_extensions": []})
    source.read()
    source.checks()
    assert len(source.data.meshes) == 1, path
    assert len(source.data.nodes) == 1, path
    xyz, count = [], 0
    for part in source.data.meshes[0].primitives:
        def attribute(name, width):
            values = decode(source, part.attributes[name])
            assert values.shape[1] == width and np.isfinite(values).all(), (path, name)
            return values

        positions = attribute("POSITION", 3)
        normals = attribute("NORMAL", 3)
        uv = attribute("TEXCOORD_0", 2)
        assert len(positions) == len(normals) == len(uv), path
        assert np.allclose(np.linalg.norm(normals, axis=1), 1., atol=.001), path
        assert part.material is not None and 0 <= part.material < len(source.data.materials), path
        indices = decode(source, part.indices).reshape(-1, 3)
        assert indices.max() < len(positions), path
        triangles = positions[indices]
        raw = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        assert (np.linalg.norm(raw, axis=1) > 1e-10).all(), path
        assert ((normals[indices] * raw[:, None, :]).sum(axis=2) > 0).all(), path
        count += len(indices)
        xyz.append(positions)

    assert count == metadata["triangles"][lod], path
    # Ensure every exported glTF texture binding uses a valid non-negative texCoord index.
    for mat_idx, mat in enumerate(source.data.materials or []):
        tex_infos = []
        if mat.pbr_metallic_roughness is not None:
            tex_infos.append(("baseColorTexture", mat.pbr_metallic_roughness.base_color_texture))
            tex_infos.append(("metallicRoughnessTexture", mat.pbr_metallic_roughness.metallic_roughness_texture))
        tex_infos.append(("normalTexture", mat.normal_texture))
        tex_infos.append(("occlusionTexture", mat.occlusion_texture))
        tex_infos.append(("emissiveTexture", mat.emissive_texture))
        for label, tex_info in tex_infos:
            if tex_info is not None:
                tc = tex_info.tex_coord
                assert tc is None or tc >= 0, (path, f"material[{mat_idx}] {mat.name}.{label} has invalid texCoord={tc}")
    size_cm = np.ptp(np.concatenate(xyz), axis=0)[[0, 2, 1]] * 100
    tolerance = .20 if lod else .0001
    assert np.allclose(size_cm, metadata["size_cm"], rtol=tolerance, atol=.01), (path, size_cm)
    print(f"OK  {path.name}  {count:,} triangles")


def check_collision(path, metadata, importer, decode):
    source = importer(str(path), {"import_user_extensions": []})
    source.read()
    source.checks()
    shapes = metadata["collision_cm"]
    assert len(source.data.meshes) == len(shapes) + 1, path
    assert len(source.data.nodes) == len(shapes) + 1, path
    assert source.data.nodes[0].name == path.stem, path
    for i, shape in enumerate(shapes):
        mesh = source.data.meshes[i + 1]
        node = source.data.nodes[i + 1]
        assert node.name == mesh.name == f"UCX_{path.stem}_{i:02}", path
        assert node.mesh == i + 1 and len(mesh.primitives) == 1, path
        geom = mesh.primitives[0]
        positions = decode(source, geom.attributes["POSITION"])
        indices = decode(source, geom.indices)
        assert indices.max() < len(positions) and len(indices) % 3 == 0, path
        assert np.allclose(positions[:, [0, 2, 1]] * 100, shape, atol=.001), path
    print(f"OK  {path.name}  {len(shapes)} collision hulls")


def check_parts(path, info, importer, decode):
    source = importer(str(path), {"import_user_extensions": []})
    source.read()
    source.checks()
    items = [n for n in source.data.nodes if n.mesh is not None]
    assert len(items) == len(source.data.meshes) > 1, path
    assert len({n.name for n in items}) == len(items), path
    points, count = [], 0
    for node in items:
        part, = source.data.meshes[node.mesh].primitives
        points.append(decode(source, part.attributes["POSITION"]) + np.asarray(node.translation))
        count += len(decode(source, part.indices)) // 3
    assert count == info["triangles"][0], path
    sizes = np.ptp(np.concatenate(points), axis=0)[[0, 2, 1]] * 100
    assert np.allclose(sizes, info["size_cm"], atol=.01), path
    sockets = {n.name: n for n in source.data.nodes if n.rotation is not None}
    for spec in info["sockets"]:
        pt = np.asarray(sockets[spec["name"]].translation)
        assert np.allclose(pt[[0, 2, 1]] * 100, spec["position_cm"], atol=.001), path
    print(f"OK  {path.name}  {len(items)} editable parts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("build/ships"))
    parser.add_argument("--ship", action="append", default=None, help="Verify only specific ship folder name(s)")
    default = Path(sys.prefix).parent / "scripts/addons_core/io_scene_gltf2"
    parser.add_argument("--addon", type=Path, default=default)
    args = parser.parse_args()
    if not (args.addon / "io/imp/gltf2_io_gltf.py").is_file():
        parser.error("Use Blender's bundled Python or specify --addon /path/to/io_scene_gltf2")
    if not __debug__:
        parser.error("Run without Python optimization so that assertions execute")
    decoder = load_decoder(args.addon)
    records = sorted(args.root.glob("*/ship.json"))
    if args.ship:
        wanted = set(args.ship)
        records = [r for r in records if r.parent.name in wanted]
    if not records:
        parser.error(f"No matching ship.json files under {args.root}")
    for record in records:
        info = json.loads(record.read_text(encoding="utf-8"))
        for lod, suffix in enumerate(("", "_LOD1")):
            check(record.parent / (info["asset"] + suffix + ".glb"), info, lod, *decoder)
        check_collision(record.parent / "ue" / (info["asset"] + ".glb"), info, *decoder)
        parts = record.parent / "editor" / (info["name"] + ".glb")
        if parts.is_file():
            check_parts(parts, info, *decoder)


if __name__ == "__main__":
    main()
