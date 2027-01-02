"""Bundle the exported GLBs, flight sockets and fallback stills into an offline viewer."""

import argparse
import base64
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fleet.catalog import DESIGNS


def embed(file):
    return base64.b64encode(file.read_bytes()).decode("ascii")


def build(source, dest):
    entries = []
    for path in source.glob("*/ship.json"):
        ship = json.loads(path.read_text(encoding="utf-8"))
        ship.pop("collision_cm")
        name, folder = ship["asset"], path.parent
        ship["close"] = embed(folder / "ue" / (name + ".glb"))
        ship["distant"] = embed(folder / (name + "_LOD1.glb"))
        still = ROOT / "docs" / "renders" / f"{folder.name}.png"
        ship["still"] = embed(still) if still.exists() else ""
        entries.append(ship)
    if not entries:
        raise SystemExit(f"No exports in {source}. Run python3 -m fleet first.")
    order = list(dict.fromkeys(d.faction for d in DESIGNS.values()))
    entries.sort(key=lambda s: (order.index(s["faction"]), s["size_cm"][0], s["name"]))
    template = Path(__file__).with_name("hangar.html").read_text(encoding="utf-8")
    bundle = json.dumps(entries, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(template.replace("/*FLEET*/[]", bundle), encoding="utf-8")
    print(f"{dest}   {len(entries)} ships   {dest.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "build/ships")
    parser.add_argument("--out", type=Path, default=ROOT / "build/Hangar.html")
    args = parser.parse_args()
    build(args.source, args.out)
