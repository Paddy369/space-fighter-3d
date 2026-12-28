"""Write material-batched game meshes or individual parts to self-contained GLBs."""

from collections import defaultdict
import json
from math import cos, radians, sin
from struct import pack

from .geometry import bounds, sub
from .model import FINISHES


def y_up(p):
    # Right-handed Z-up to right-handed Y-up. Unreal then swaps Y and Z.
    return p[0], p[2], -p[1]


def unreal_cm(p):
    return [round(100 * v, 4) for v in (p[0], -p[1], p[2])]


def material(name):
    finish = FINISHES[name]
    return {
        "name": f"M_{name}",
        "pbrMetallicRoughness": {
            "baseColorFactor": [*finish.linear, 1.],
            "metallicFactor": finish.metal,
            "roughnessFactor": finish.rough,
        },
        "emissiveFactor": [c * finish.glow for c in finish.linear],
    }


def batches(ship, editable):
    groups = defaultdict(list)
    for part in ship.parts:
        groups[part.material, part.name if editable else ""].append(part.mesh)
    for (finish, label), meshes in sorted(groups.items()):
        centre = (0., 0., 0.)
        if editable:
            low, high = bounds(meshes[0].vertices)
            centre = tuple((a + b) / 2 for a, b in zip(low, high))
        vertices, indices = {}, []
        for mesh in meshes:
            for polygon in mesh.corners():
                face = []
                for p, n, uv in polygon:
                    vertex = (*y_up(sub(p, centre)), *y_up(n), uv[0], 1 - uv[1])
                    face.append(vertices.setdefault(vertex, len(vertices)))
                for i in range(1, len(face) - 1):
                    indices.extend((face[0], face[i], face[i + 1]))
        yield finish, label, y_up(centre), list(vertices), indices


def encode(ship, editable=False):
    data = bytearray()
    accessors, views, primitives, materials = [], [], [], []
    nodes, meshes, sections, finishes = [], [], defaultdict(list), {}

    def add_child(section, node):
        sections[section].append(len(nodes))
        nodes.append(node)

    def store(payload, count, kind, component, limits=None):
        target = 34963 if kind == "SCALAR" else 34962
        accessor = {"bufferView": len(views), "componentType": component, "count": count, "type": kind}
        if limits:
            accessor["min"], accessor["max"] = limits
        accessors.append(accessor)
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(payload), "target": target})
        data.extend(payload)
        data.extend(bytes(-len(data) % 4))
        return len(accessors) - 1

    for finish, name, centre, vertices, indices in batches(ship, editable):
        attributes = {}
        for label, start, size in (("POSITION", 0, 3), ("NORMAL", 3, 3), ("TEXCOORD_0", 6, 2)):
            rows = [v[start:start + size] for v in vertices]
            limits = bounds(rows) if label == "POSITION" else None
            raw = b"".join(pack(f"<{size}f", *v) for v in rows)
            attributes[label] = store(raw, len(rows), f"VEC{size}", 5126, limits)
        small = len(vertices) < 65535
        raw = pack(f"<{len(indices)}{'H' if small else 'I'}", *indices)
        index = store(raw, len(indices), "SCALAR", 5123 if small else 5125)
        if finish not in finishes:
            finishes[finish] = len(materials)
            materials.append(material(finish))
        primitive = {"attributes": attributes, "indices": index, "material": finishes[finish]}
        if editable:
            section, label = name.split("/", 1)
            label = f"{section}_{label}"
            add_child(section, {"name": label, "translation": centre, "mesh": len(meshes)})
            meshes.append({"name": label, "primitives": [primitive]})
        else:
            primitives.append(primitive)

    if editable:
        for mount in ship.mounts:
            angle = radians(mount.yaw) / 2
            add_child("Sockets", {"name": mount.name, "translation": y_up(mount.position),
                                  "rotation": [0., sin(angle), 0., cos(angle)]})
        roots = []
        for label, children in sorted(sections.items()):
            roots.append(len(nodes))
            nodes.append({"name": label, "children": children})
    else:
        mesh_name = ship.asset if ship.fine else ship.asset + "_LOD1"
        nodes.append({"mesh": 0, "name": mesh_name})
        meshes.append({"name": mesh_name, "primitives": primitives})
        roots = [0]
    doc = {
        "asset": {"version": "2.0", "generator": "Space Fighter 3D"},
        "scene": 0, "scenes": [{"nodes": roots}],
        "nodes": nodes, "meshes": meshes,
        "materials": materials, "accessors": accessors, "bufferViews": views,
        "buffers": [{"byteLength": len(data)}],
    }
    return pack_glb(doc, data)


def pack_glb(doc, data):
    text = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    text += b" " * (-len(text) % 4)
    header = pack("<4sII", b"glTF", 2, 28 + len(text) + len(data))
    return header + pack("<I4s", len(text), b"JSON") + text + pack("<I4s", len(data), b"BIN\0") + data


def write_pair(directory, ship, distant):
    """Output UE-local centimetre mounts and simple collision bounds alongside each pair."""
    directory.mkdir(parents=True, exist_ok=True)
    for model, suffix in ((ship, ""), (distant, "_LOD1")):
        model.validate()
        (directory / (ship.asset + suffix + ".glb")).write_bytes(encode(model))
    editor = directory / "editor"
    editor.mkdir(exist_ok=True)
    (editor / f"{ship.name}.glb").write_bytes(encode(ship, editable=True))
    low, high = ship.extent
    info = {
        "asset": ship.asset, "name": ship.name, "faction": ship.faction, "role": ship.role,
        "size_cm": [round((b - a) * 100, 3) for a, b in zip(low, high)],
        "triangles": [ship.triangles, distant.triangles],
        "sockets": [{"name": m.name, "position_cm": unreal_cm(m.position),
                     "yaw_degrees": -m.yaw if abs(m.yaw) == 90 else m.yaw} for m in ship.mounts],
        "collision_cm": [[unreal_cm(p) for p in mesh.vertices] for mesh in ship.hulls],
    }
    (directory / "ship.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    return info
