# Space Fighter 3D

Fly the seventeen-mission campaign or inspect 28 ships in the offline hangar.

Hold **E** to climb or **Q** to dive up to 36 m away from the flight plane.
Vertical speed eases off on release, then you hold altitude. Set
`AutoReturnToPlane=1` in `SpaceFighterConfig.ini` for automatic return. True 3D hull collision lets you fly cleanly under or
over capital ships without phantom snags. Combine height, boost and a loop
to shake a Twinboom's tracking lasers. Watch for guided weapons that can follow you. The
[chase view](docs/renders/vertical-flight.png) shows nearby dust, drifting
asteroid clusters and the altitude gauge.

The new **Terran Twinboom** is a 24 m heavy interceptor with a laser on
each arm. A trigger pull starts two continuous beams for four seconds,
followed by two seconds of cooling. AI pilots try to stay 290–400 m away.
Their arms light up 0.6 seconds before the shot. The beams now bend toward
a dodging target at 14° per second, so a small climb no longer shakes them.
Get in close, boost across the nose or loop away, then attack during their breakaway. The first encounter is in
**System’s Edge**. To fly it yourself, cycle to the Twinboom in FlightRange
with **[ / ]** and press **Left Click** or **Space**.

[![Terran Twinboom firing its paired lasers in Unreal](docs/renders/twinboom.png)](art/ships/twinboom.blend)

The fleet includes 15 Terran and 13 Katuri vessels. Open the
[Blender masters](art/ships/) or use the [4K PBR pipeline](docs/ai-blender-pipeline.md),
which also covers the authored Twinboom, Kestrel, Hornet, Dart and Petrel hulls.
The [original fleet sheet](docs/fleet.jpg) shows 25 of the designs.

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

| Terran United Fleet (15) | Length | Katuri Empire (13) | Length |
| --- | ---: | --- | ---: |
| [Hornet](art/ships/hornet.blend) · assault fighter | 12 | [Mite](art/ships/mite.blend) · scout interceptor | 12 |
| [Petrel](art/ships/petrel.blend) · shuttle | 13 | [Nymph](art/ships/nymph.blend) · courier | 13 |
| [Kestrel](art/ships/kestrel.blend) · interceptor | 14 | [Wasp](art/ships/wasp.blend) · rammer | 15 |
| [Dart](art/ships/dart.blend) ([v2](art/ships/dart_v2.blend)) · light interceptor | 15 | [Vesper](art/ships/vesper.blend) · pilot fighter | 16 |
| [Corsair](art/ships/corsair.blend) · strike fighter | 20 | [Scarab](art/ships/scarab.blend) · light fighter | 17 |
| [Anvil](art/ships/anvil.blend) · heavy bomber | 22 | [Talon](art/ships/talon.blend) · heavy striker | 24 |
| [Bulwark](art/ships/bulwark.blend) · heavy fighter | 23 | [Sickle](art/ships/sickle.blend) · heavy fighter | 25 |
| [Twinboom](art/ships/twinboom.blend) · heavy laser interceptor | 24 | [Manta](art/ships/manta.blend) · battleship | 81 |
| [Atlas](art/ships/atlas.blend) · transport | 28 | [Nautilus](art/ships/nautilus.blend) · cruiser | 88 |
| [Halberd](art/ships/halberd.blend) · frigate | 58 | [Calyx](art/ships/calyx.blend) · escort carrier | 96 |
| [Lancer](art/ships/lancer.blend) · destroyer | 74 | [Citadel](art/ships/citadel.blend) · orbital defender | 140 |
| [Bastion](art/ships/bastion.blend) · capital ship | 128 | [Chrysalis](art/ships/chrysalis.blend) · carrier | 146 |
| [Haven](art/ships/haven.blend) · fleet carrier | 136 | [Starbase](art/ships/starbase.blend) · Starbase 69 | 195 |
| [Outpost](art/ships/outpost.blend) · orbital outpost | 155 | | |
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
and 57 [sounds and music stems](ASSETS_CREDITS.md) under `/Game/Audio/`. It opens
into the [mission chooser](docs/renders/mission-selection.png) in
`/Game/Maps/MissionOne` with the furthest saved mission highlighted. Click a
row to read the orders, tactical brief and fleet status. Click **Launch Mission** or
press **Enter** to start its briefing. Use **M** during play to browse without
losing the current battle. Green diamonds mark missions with a fleet save.
The [campaign guide](docs/game-plan.md) lists the seventeen operations.

Missions 13–17 add a live objective list with bonus goals, timers and markers
on the screen and radar. Eight returning ships open each of these battles. The
rest wait in reserve and warp in as you reach key points. The Terrans call
reinforcements too, and bring more ships against a large veteran fleet.

Watch the glowing bays on Calyx, Chrysalis, Haven and Fortress. One
fighter defends its parent while the rest strike. Light craft gather into wings
of up to five and attack one target together from several sides. Launched
craft fly 25% faster and fire 20% faster than the same ship elsewhere.
Stations change tactics at 66% and 33% combined shield and hull strength.
The debrief grades fleet survival, objective integrity and time.

Use Beam to pierce a light ship, Ion Bolt to break shields and delay their
recharge, and guided Rockets against tight groups. Tactical view looks
ahead as you fly. Chase view banks and pulls back under boost. In **Esc →
Options**, **Music Volume** adjusts the adaptive score independently of
effects and defaults to 65%.

- **Mouse** turns the ship and aims the guns. In chase view, flying forward also climbs or dives toward the crosshair
- **A / D** slide left or right without moving your aim (they steer instead when mouse aim is off)
- **X** flies a half loop and leaves at full speed on the opposite heading (2.5 s cooldown, guns cold during the loop)
- **E / Q** hold to climb or dive, then coast to a stop
- **W / S** thrust & retro-brake
- **Shift** afterburner boost (FOV kick & plasma plumes)
- **Scroll** zoom in/out in `Tactical 2.5D` view, **N** cycle radar zoom (`Auto / 620 m / 1.2 km / 1.6 km`)
- **C** toggle camera (`Tactical 2.5D` vs `Action Chase`)
- **Left Click / Space** primary weapons (aim the cursor at the gold lead ring)
- **Right Click** overcharged twin salvo
- **F1–F4 / Z / F** select or cycle pilot weapon modes (Pulse, Beam, Bolt, Rockets)
- **Tab / T / Middle Click** lock the enemy you are looking at, favouring close ships ahead. Tap again for the next best
- **[ / ]** cycle all 28 hulls in FlightRange
- **M** open or close mission selection, including from pause and results
- **Up / Down**, **Page Up / Page Down**, wheel or click to select, **Enter** to launch
- **Esc / P** pause and open the in-game menu (Resume, Restart/Reset, Select Mission, Key Bindings, Options, Quit)
- **Space / Enter** skip intro cutscene or advance on victory, **R** retry on results screen

### Campaign progression

In Defilers, the first Darts arrive at least 445 m away. Slide with A / D
against the straight green pulses. A pink arrow warns when a seeker tracks your
ship. Boost across its path to break the lock. Orange rockets accelerate
in a straight line after launch. Destroying hostiles drops shield boosts,
Double Fire, and Beam/Bolt/Rocket ammunition pickups.

Winning a mission saves the surviving fleet for the next mission across
Missions 1–17 (`FleetForMission2` through `FleetForMission17`). In The
Gathering, only ships that reach the gate carry forward. Returning ships
are repaired and join the new reinforcements. Restarting restores that
mission's starting fleet. Replaying and winning replaces the next mission's
roster. Launching from the chooser starts a fresh score and uses the
selected mission’s checkpoint if available. Otherwise you start with local forces.

See the [Unreal guide](docs/unreal.md) to compile, import, verify
`FleetReview` and rebuild `MissionOne`. Edit
[SpaceFighterConfig.ini](unreal/SpaceFighter/Config/SpaceFighterConfig.ini)
(or the copy placed next to `SpaceFighter.exe`) to tune player speed,
weapons, elevation (`AutoReturnToPlane`), AI multipliers, mission spawn spacing,
thruster cues, and per-ship stats/scales without recompiling—use **RELOAD CONFIG**
in the Options menu or restart the mission to apply changes.
See the [game analysis & improvements log](docs/game-analysis-and-improvements.md)
for the architecture, gameplay, and performance audit.
See the [Windows 11 guide](docs/windows.md)
for syncing and building `SpaceFighter.exe` with `tools/build_windows.ps1`.
See the [Blender pipeline](docs/pipeline.md),
[AI + Blender 4K PBR pipeline](docs/ai-blender-pipeline.md),
[game plan](docs/game-plan.md), [RS2 gameplay audit](docs/rs2-gap-audit.md),
[audiovisual upgrade log](docs/av-upgrade-progress.md),
[art direction](docs/art-direction.md), and [contributor guidelines](AGENTS.md).
The reference checkout is optional.
