# Space Fighter 3D

All 27 vessels from Realspace 2 — 14 Terran United Fleet (including the
orbital Outpost and Earth Starbase) and 13 Katuri Empire (including the
Citadel defender and Starbase 69) — built from original geometry with two
visual traditions. Open the **[Blender masters](art/ships/)** to edit a hull,
refine 4K PBR ships via the **[AI + Blender pipeline](docs/ai-blender-pipeline.md)**,
build the offline 3D hangar, or launch the playable UE 5.9 **full 10-mission
Realspace 2 campaign** with 2.5D combat, 6 Webb skies, 7 textured worlds,
Saturn's rings, carrier launches, 40 spatialized audio cues, and live overhead
cutscenes.

[![Thirteen silver Terran vessels above twelve red Katuri vessels, with roles and lengths](docs/fleet.jpg)](docs/fleet.jpg)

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

| Terran United Fleet (14) | Length | Katuri Empire (13) | Length |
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
| [Bastion](art/ships/bastion.blend) · capital ship | 128 | [Citadel](art/ships/citadel.blend) · orbital defender | 140 |
| [Haven](art/ships/haven.blend) · fleet carrier | 136 | [Chrysalis](art/ships/chrysalis.blend) · carrier | 146 |
| [Outpost](art/ships/outpost.blend) · orbital outpost | 155 | [Starbase](art/ships/starbase.blend) · Starbase 69 | 195 |
| [Fortress](art/ships/fortress.blend) · Earth Starbase | 210 | | |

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
runtime C++ module (`SpaceFighter`), space materials and planetary textures,
and 40 [sample-based effects](ASSETS_CREDITS.md) under `/Game/Audio/`. It opens
directly into `/Game/Maps/MissionOne` — featuring **2.5D plane combat**,
corner **tactical radar**, overhead 2D-style warp-in cutscenes, carrier
fighter launches, transport convoy missions, and the **complete 10-mission
Realspace 2 campaign**: **Defilers** (1), **The Gathering** (2),
**System's Edge** (3), **Transport Alley** (4), **Siege Lines** (5),
**Desperate Times** (6), **Starbase 69** (7), **Carrier Battle** (8),
**God of War** (9), and **Apocalypse Now** (0) with its grand finale cutscene.
`/Game/Maps/FlightRange` remains available as a quick target-practice range.

- **Mouse / A / D** aim on the 2.5D flight plane or turn with visual bank
- **W / S** thrust & retro-brake, **Q / E** lateral strafe
- **Shift** afterburner boost (FOV kick & plasma plumes)
- **Scroll** zoom in/out in `Tactical 2.5D` view
- **C** toggle camera (`Tactical 2.5D` vs `Action Chase`)
- **Left Click / Space** primary weapons (aim the cursor at the gold lead ring)
- **Right Click / F** overcharged twin salvo
- **F1–F4 / Tab / Z / X** select or cycle pilot weapon modes (Pulse, Beam, Bolt, Rockets)
- **T / Middle Click** lock / cycle hostile target
- **[ / ]** cycle all 27 hulls in FlightRange
- **1–9, 0 / PageUp / PageDown** jump to Missions 1–10 anytime
- **P** pause and view controls & credits
- **Space / Enter** skip intro cutscene or advance on victory, **R** restart

### Campaign progression

In Defilers, the first Darts arrive at least 445 m away. Use Q/E against
the straight green pulses. A pink arrow warns when a seeker tracks your
ship. Boost across its path to break the lock. Orange rockets accelerate
in a straight line after launch. Destroying hostiles drops shield boosts,
Double Fire, and Beam/Bolt/Rocket ammunition pickups.

Winning a mission saves the surviving fleet for the next mission across
Missions 1–10 (`FleetForMission2` through `FleetForMission10`). In The
Gathering, only ships that reach the gate carry forward. Returning ships
are repaired and join the new reinforcements. Restarting restores that
mission's starting fleet. Replaying and winning replaces the next mission's
roster. A direct jump without a checkpoint gives you only the local
reinforcements.

See the [Unreal guide](docs/unreal.md) to compile, import, verify
`FleetReview` and rebuild `MissionOne`. See the [Windows 11 guide](docs/windows.md)
for syncing and building `SpaceFighter.exe` with `tools/build_windows.ps1`.
See the [Blender pipeline](docs/pipeline.md),
[AI + Blender 4K PBR pipeline](docs/ai-blender-pipeline.md),
[game plan](docs/game-plan.md), [RS2 gameplay audit](docs/rs2-gap-audit.md),
[audiovisual upgrade log](docs/av-upgrade-progress.md),
[art direction](docs/art-direction.md), and [contributor guidelines](AGENTS.md).
The reference checkout is optional.
