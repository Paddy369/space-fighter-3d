# Space Fighter 3D

Eight original ships for a future 3D space game, built around two visual
traditions from Realspace 2. Open the **[Blender masters](art/ships/)** to
start modelling, or build a local 3D hangar in two commands.

[![Four silver Terran ships above four red Katuri ships, with roles and lengths](docs/fleet.jpg)](docs/fleet.jpg)

## Inspect the fleet

Run from the repository root with Python 3.11 or newer. The portable builder
uses only the standard library.

```sh
python3 -m fleet
python3 tools/hangar.py
```

Open `build/Hangar.html` in a WebGL 2 browser. Drag to orbit, scroll to zoom
and use the arrow keys to change ships. Toggle **Sockets**, **Collision** or
**LOD 1** to inspect gameplay attachments, hulls and distant silhouettes.
The viewer runs offline. It frames each ship individually.

## Choose a master

The tracked Blender 5.2 scenes contain distinct parts, materials, both
detail levels, attachment points, collision proxies, lights and three cameras.
Each ship points along +X. Lengths are design choices in metres.

| Terran United Fleet | Length | Katuri Empire | Length |
| --- | ---: | --- | ---: |
| [Kestrel](art/ships/kestrel.blend) · interceptor | 14 | [Vesper](art/ships/vesper.blend) · pilot fighter | 16 |
| [Bulwark](art/ships/bulwark.blend) · heavy fighter | 23 | [Sickle](art/ships/sickle.blend) · heavy fighter | 25 |
| [Lancer](art/ships/lancer.blend) · destroyer | 74 | [Manta](art/ships/manta.blend) · battleship | 81 |
| [Bastion](art/ships/bastion.blend) · capital ship | 128 | [Chrysalis](art/ships/chrysalis.blend) · carrier | 146 |

## Publish a change

Edit a master in Blender, save it and publish the saved scene. This command
writes game assets into `build/published/vesper/` and leaves the master intact.

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/shipyard.py -- --from-blend art/ships/vesper.blend
python3 -m unittest discover -s tests -v
```

To regenerate a design from Python, use `--ship vesper --publish` instead
of `--from-blend art/ships/vesper.blend`. Regeneration writes a separate
scene under `build/blender/`. See the [Blender pipeline](docs/pipeline.md)
for the full fleet, rendering, validation and adding ships.

## Unreal Engine

The [UE 5.9 project](unreal/SpaceFighter/SpaceFighter.uproject) is a
content-only starting point. After building the portable fleet, run
`python3 tools/import_unreal.py` with that project closed, or execute
`unreal/import_fleet.py` inside the editor. Follow the [Unreal guide](docs/unreal.md)
to create a lit, true-scale review level. The project opens on an empty
entry map until you load the review level.

Flight controls, combat, AI and missions are future work. See the
[game plan](docs/game-plan.md), [art direction and source notes](docs/art-direction.md)
and [contributor guidelines](AGENTS.md). The reference checkout is optional.
