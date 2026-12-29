# Space Fighter 3D

All 23 mobile ships from Realspace 2 — 12 Terran United Fleet and 11 Katuri
Empire — built from original geometry with two visual traditions. Open the
**[Blender masters](art/ships/)** to edit a hull, build the offline 3D hangar,
or launch the playable UE 5.9 flight and combat prototype.

[![Twelve silver Terran ships above eleven red Katuri ships, with roles and lengths](docs/fleet.jpg)](docs/fleet.jpg)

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

| Terran United Fleet (12) | Length | Katuri Empire (11) | Length |
| --- | ---: | --- | ---: |
| [Hornet](art/ships/hornet.blend) · assault fighter | 12 | [Mite](art/ships/mite.blend) · scout interceptor | 12 |
| [Petrel](art/ships/petrel.blend) · shuttle | 13 | [Nymph](art/ships/nymph.blend) · courier | 13 |
| [Kestrel](art/ships/kestrel.blend) · interceptor | 14 | [Wasp](art/ships/wasp.blend) · rammer | 15 |
| [Dart](art/ships/dart.blend) · light interceptor | 15 | [Vesper](art/ships/vesper.blend) · pilot fighter | 16 |
| [Corsair](art/ships/corsair.blend) · strike fighter | 20 | [Scarab](art/ships/scarab.blend) · light fighter | 17 |
| [Anvil](art/ships/anvil.blend) · heavy bomber | 22 | [Talon](art/ships/talon.blend) · heavy striker | 24 |
| [Bulwark](art/ships/bulwark.blend) · heavy fighter | 23 | [Sickle](art/ships/sickle.blend) · heavy fighter | 25 |
| [Atlas](art/ships/atlas.blend) · transport | 28 | [Manta](art/ships/manta.blend) · battleship | 81 |
| [Halberd](art/ships/halberd.blend) · frigate | 58 | [Nautilus](art/ships/nautilus.blend) · cruiser | 88 |
| [Lancer](art/ships/lancer.blend) · destroyer | 74 | [Calyx](art/ships/calyx.blend) · escort carrier | 96 |
| [Bastion](art/ships/bastion.blend) · capital ship | 128 | [Chrysalis](art/ships/chrysalis.blend) · carrier | 146 |
| [Haven](art/ships/haven.blend) · fleet carrier | 136 | | |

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

The [UE 5.9 project](unreal/SpaceFighter/SpaceFighter.uproject) includes a
runtime C++ module (`SpaceFighter`) and opens directly into the playable
`/Game/Maps/FlightRange` prototype (Terran Kestrel vs destructible Katuri
Vesper at 100 m).

- **W / S** thrust & brake, **A / D** turn (yaw)
- **Up / Down** pitch and **Q / E** roll in Free 3D Chase mode (mouse also steers in 3D)
- **C / Tab** toggle **Overhead 2.5D** vs **Free 3D Chase** flight/camera mode
- **Space / Left Click** fire from `Weapon_*` sockets
- **[ / ]** cycle player hull across all 23 imported ships
- **R** reset fighter and respawn targets

See the [Unreal guide](docs/unreal.md) to compile, import, verify
`FleetReview` and rebuild `FlightRange`. See the [game plan](docs/game-plan.md),
[art direction and source notes](docs/art-direction.md) and
[contributor guidelines](AGENTS.md). The reference checkout is optional.
