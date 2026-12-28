"""Run from the repository root with python3 -m fleet."""

from argparse import ArgumentParser
from pathlib import Path

from .catalog import DESIGNS, build_pair
from .glb import write_pair
from .interchange import collision_file


def main():
    parser = ArgumentParser(description="Generate static ships, LODs and placement data.")
    parser.add_argument("--out", type=Path, default=Path("build/ships"))
    parser.add_argument("--ship", action="append", choices=DESIGNS, help="Limit build. Repeat for more ships.")
    args = parser.parse_args()
    for key in args.ship or DESIGNS:
        near, far = build_pair(key)
        info = write_pair(args.out / key, near, far)
        collision_file(args.out / key / (near.asset + ".glb"),
                       [(m.vertices, m.triangles()) for m in near.hulls])
        a, b = info["triangles"]
        print(f'{info["asset"]:<24} {a:>6} / {b:>5} triangles   {len(info["sockets"]):>2} sockets')


if __name__ == "__main__":
    main()
