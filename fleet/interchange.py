"""Pack named collision meshes for Unreal without polluting preview geometry."""

import json
from pathlib import Path
from struct import pack, unpack_from

from .geometry import bounds
from .glb import pack_glb, y_up


def collision_file(base: Path, hulls):
    """Add UCX nodes to a single-mesh binary glTF produced here or by Blender."""
    raw = base.read_bytes()
    magic, version, length, size, kind = unpack_from("<4sIII4s", raw)
    if (magic, version, length, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError(f"{base} must be a binary glTF 2.0 file")
    doc = json.loads(raw[20:20 + size])
    payload_size, payload_kind = unpack_from("<I4s", raw, 20 + size)
    if payload_kind != b"BIN\0" or payload_size != length - 28 - size:
        raise ValueError(f"Expected one embedded buffer in {base}")
    data = bytearray(raw[28 + size:])
    if len(doc["nodes"]) != 1 or len(doc["meshes"]) != 1:
        raise ValueError(f"Expected a single render mesh in {base}")
    doc["nodes"][0]["name"] = doc["meshes"][0]["name"] = base.stem

    def append(values, vector):
        raw = (b"".join(pack("<3f", *p) for p in values) if vector else
               pack(f"<{len(values)}I", *values))
        views = doc["bufferViews"]
        accessor = {"bufferView": len(views), "count": len(values),
                    "type": "VEC3" if vector else "SCALAR", "componentType": 5126 if vector else 5125}
        if vector:
            accessor["min"], accessor["max"] = bounds(values)
        doc["accessors"].append(accessor)
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw),
                      "target": 34962 if vector else 34963})
        data.extend(raw)
        return len(doc["accessors"]) - 1

    for i, (points, triangles) in enumerate(hulls):
        name = f"UCX_{base.stem}_{i:02}"
        position = append([y_up(p) for p in points], True)
        indices = append([j for tri in triangles for j in tri], False)
        part = {"attributes": {"POSITION": position}, "indices": indices}
        doc["scenes"][doc.get("scene", 0)]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append({"name": name, "mesh": len(doc["meshes"])})
        doc["meshes"].append({"name": name, "primitives": [part]})

    doc["buffers"][0]["byteLength"] = len(data)
    output = base.parent / "ue" / base.name
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(pack_glb(doc, data))
