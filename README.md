# Space Fighter 3D

Fly the 21-mission campaign or inspect every ship in the offline hangar.

Hold **E** to climb or **Q** to dive up to 45 m away from the flight plane.
Vertical speed eases off on release, then you hold altitude. Set
`AutoReturnToPlane=1` in `SpaceFighterConfig.ini` for automatic return. True 3D hull collision lets you fly cleanly under or
over capital ships without phantom snags. Combine height, boost and a loop
to shake a Twinboom's tracking lasers. Watch for guided weapons that can follow you. The
[chase view](docs/renders/vertical-flight.png) shows nearby dust, drifting
asteroid clusters and the altitude gauge.

The **Terran Twinboom** is a 24 m heavy interceptor with a laser on
each arm. A trigger pull starts two continuous beams for four seconds,
followed by two seconds of cooling. AI pilots try to stay 290–400 m away.
Their arms light up 0.6 seconds before the shot. The beams bend toward
a dodging target at 14° per second, so a small climb does not shake them.
Get in close, boost across the nose or loop away, then attack during their breakaway. The first encounter is in
**System’s Edge**. To fly it yourself, cycle to the Twinboom in FlightRange
with **[ / ]** and press **Left Click** or **Space**.

[![Terran Twinboom firing its paired lasers in Unreal](docs/renders/twinboom.png)](art/ships/twinboom.blend)

[![All ships](docs/fleet.jpg)](docs/fleet.jpg)

The fleet has 15 Terran, 13 Katuri, 10 Syrrith, 10 Ozuun and 11 Aurean vessels, all modelled from concept art with 4K PBR
textures. Open the [Blender masters](art/ships/), or read how they are made in the
[ship pipeline](docs/ship-pipeline.md).

## Inspect the fleet

Publish a ship from its master, then build the offline viewer.

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/shipyard.py -- --from-blend art/ships/vesper.blend
python3 tools/hangar.py --source build/published --out build/Published.html
```

Open `build/Published.html` in a WebGL 2 browser. Drag to orbit, scroll to zoom
and use the arrow keys to change ships. Toggle **Sockets**, **Collision** or
**LOD 1** to inspect gameplay attachments, hulls and distant silhouettes.

## Choose a master

The masters are stored with [Git LFS](https://git-lfs.com). Run `git lfs install` once before cloning, or
`git lfs pull` in a clone that only has the small pointer files.

The tracked Blender 5.2 scenes contain both detail levels, the packed 4K
textures, attachment points and collision hulls.
Each ship points along +X. Lengths are design choices in metres.

| Terran United Fleet (15) | Length | Katuri Empire (13) | Length |
| --- | ---: | --- | ---: |
| [Hornet](art/ships/hornet.blend) · assault fighter | 12 | [Mite](art/ships/mite.blend) · scout interceptor | 12 |
| [Petrel](art/ships/petrel.blend) · shuttle | 13 | [Nymph](art/ships/nymph.blend) · courier | 13 |
| [Kestrel](art/ships/kestrel.blend) · interceptor | 14 | [Wasp](art/ships/wasp.blend) · rammer | 15 |
| [Dart](art/ships/dart.blend) · light interceptor | 15 | [Vesper](art/ships/vesper.blend) · pilot fighter | 16 |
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

| Syrrith Conclave (10) | Length | | Length |
| --- | ---: | --- | ---: |
| [Thorn](art/ships/thorn.blend) · scout interceptor | 11 | [Willow](art/ships/willow.blend) · frigate | 62 |
| [Thistle](art/ships/thistle.blend) · light fighter | 16 | [Yew](art/ships/yew.blend) · destroyer | 84 |
| [Foxglove](art/ships/foxglove.blend) · torpedo bomber | 21 | [Hemlock](art/ships/hemlock.blend) · battleship | 118 |
| [Briar](art/ships/briar.blend) · heavy lancer | 25 | [Lotus](art/ships/lotus.blend) · carrier | 150 |
| [Samara](art/ships/samara.blend) · transport | 30 | [Banyan](art/ships/banyan.blend) · orbital starbase | 190 |

| Ozuun Synod (10) | Length | | Length |
| --- | ---: | --- | ---: |
| [Flint](art/ships/flint.blend) · scout interceptor | 10 | [Obsidian](art/ships/obsidian.blend) · frigate | 60 |
| [Beryl](art/ships/beryl.blend) · light fighter | 15 | [Basalt](art/ships/basalt.blend) · destroyer | 90 |
| [Jasper](art/ships/jasper.blend) · torpedo bomber | 22 | [Onyx](art/ships/onyx.blend) · battleship | 124 |
| [Garnet](art/ships/garnet.blend) · heavy lancer | 26 | [Geode](art/ships/geode.blend) · carrier | 152 |
| [Galena](art/ships/galena.blend) · transport | 32 | [Monolith](art/ships/monolith.blend) · orbital starbase | 200 |

| Aurean Dominion (11) | Length | | Length |
| --- | ---: | --- | ---: |
| [Glint](art/ships/glint.blend) · scout interceptor | 12 | [Obelisk](art/ships/obelisk.blend) · frigate | 64 |
| [Shard](art/ships/shard.blend) · light fighter | 15 | [Corona](art/ships/corona.blend) · cruiser | 86 |
| [Lumen](art/ships/lumen.blend) · courier | 16 | [Zenith](art/ships/zenith.blend) · battleship | 124 |
| [Halo](art/ships/halo.blend) · strike fighter | 20 | [Solstice](art/ships/solstice.blend) · carrier | 148 |
| [Scepter](art/ships/scepter.blend) · lance bomber | 26 | [Helios](art/ships/helios.blend) · orbital starbase | 200 |
| [Eclipse](art/ships/eclipse.blend) · heavy fighter | 27 | | |

## Change a ship

Each design lives in `blender/<ship>_design.py`. This command bakes it, saves the master
and writes the game files to `build/published/vesper/`.

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- --ship vesper --publish
python3 -m unittest discover -s tests -v
```

## Unreal Engine

The [UE 5.9 project](unreal/SpaceFighter/SpaceFighter.uproject) includes a
runtime C++ module (`SpaceFighter`), space materials and planetary textures,
and 99 [sounds and music stems](ASSETS_CREDITS.md) under `/Game/Audio/`. It opens
into the [mission chooser](docs/renders/mission-selection.png) in
`/Game/Maps/MissionOne` with the furthest saved mission highlighted. Its war map shows
the route from Sirius Prime to the Crown and beyond and your grade in every sector. Click a row or a sector to read the
orders, tactical brief and fleet status. Click **Launch** or press **Enter** to start the briefing. Use **M** during play to browse without
losing the current battle. Green diamonds mark missions with a fleet save.
The [campaign guide](docs/game-plan.md) lists all 21 operations.

After the war two alien peoples arrive: the quick green **Syrrith**, with strong shields and thin hulls,
and the slow violet **Ozuun**, whose hulls shrug off far more than their shields. They fight each other as
well as you. Missions 19–21 tell that story, and The Long Night sends them from wave six on.
The gold **Aurean Dominion** raids every fourth wave of it, with fast ships and strong shields over light hulls.

Missions 13–21 add a live objective list with bonus goals, timers and markers
on the screen and radar. Eight returning ships open each of these battles. The
rest wait in reserve and warp in as you reach key points. The Terrans call
reinforcements too, and bring more ships against a large veteran fleet.

Flight School, below the campaign in the mission list, teaches each control with your own key bindings
and ends with a small mock fight. Skip a lesson with Enter or leave through the mission list.

Custom Battle lets you choose the sector, the enemy faction (or all four at once), both fleets, the kind of enemy ships, one to five waves and
whether Lieutenant Rook joins. Your last setup is kept.

The Long Night, also below the campaign, is an endless battle. Waves keep
growing until your ship is destroyed, and your five best runs are kept.

The **Ships** page beside the war map (`Tab`, or `LB`/`RB`) turns the model of every ship and shows its size,
numbers, weapons and hangar. Turn it with the arrow keys, the right stick or by dragging.

The mission list keeps your best grade for each mission. Three missions with an A or S unlock
the fast, fragile **Mite**, six unlock the slow, heavy **Talon**. Press `H` there to change ship.

Some sectors are dangerous by themselves. Mines go off when you come close or when they are shot,
and hurt every ship around them. Ion storms take the shields of everyone inside. Use both against the Terrans.
Large rocks give cover. They stop shots and beams from both sides and hurt ships that touch them, but
you can fly over or under them. Medium rocks break under fire, and sometimes leave a pickup when you break them.

**Service Record** in the pause menu keeps your kills, duels and flight time, and shows 20 medals. New
medals appear on the debrief.

After each victory, press `1`, `2` or `3` to pick a refit for your ship. Each stacks up to
three times. Replaying a mission restores the refits you first took into it.

A Terran ace, Lieutenant Rook, hunts you in missions 5, 8, 11, 14 and 18. He fires violet
bursts, rolls out of your aim and comes back stronger.

From mission 6 on, some Terran ships are elites, marked in gold. A **Warden** protects the ships tied to it
by gold lines until you break its shield, so use the ion bolt on it first. A **Duelist** hunts you and rolls
away when hit. Each elite you shoot down pays extra and drops a pickup.

Nearby wings take orders: **1** attack my target, **2** cover me, **3** form up, **4** fight
freely. The panel beside the weapons shows how many ships will answer.

Large ships come apart. Once a shield is down, aim at a marked gun battery, drive or
launch bay: the ship fires slower, loses speed or stops launching fighters.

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
effects and defaults to 65%. The same page has the display mode, window resolution,
render scale (100% by default), flash intensity and separate effects and voice volume.
Full screen is always borderless at the desktop resolution.

Pick **Easy**, **Normal**, **Hard** or **Nightmare** in the mission chooser (left / right
arrows or a click) or under **Options → Difficulty**. Easy is the standard balance. Each
step up gives the Terrans tougher hulls, faster fire, more speed and more ships hunting
you. Hits on your ship hurt more, your shield recharges slower and pickups get rarer. A change
applies when a mission starts or restarts.

AI ships keep about 90 m between their hull and an enemy's. Only Wasps ram.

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
- The pulse gun heats up while you fire. Let go in the amber zone under the crosshair to vent it and charge your next shots. At full heat it fires slower until it has cooled
- **F1–F4 / Z / F** select or cycle pilot weapon modes (Pulse, Beam, Bolt, Rockets)
- **1–4** order nearby wings: attack my target, cover me, form up, fight freely
- **Tab / T / Middle Click** lock the enemy you are looking at, favouring close ships ahead. Tap again for the next best
- **[ / ]** cycle all hulls in FlightRange
- **M** open or close mission selection, including from pause and results
- **Up / Down**, **Page Up / Page Down**, wheel or click to select, **Left / Right** to change difficulty, **Enter** to launch
- **Esc / P** pause and open the in-game menu (Resume, Restart/Reset, Select Mission, Key Bindings, Options, Quit)
- The Options page also has a toggled boost key, larger HUD text, color-blind safe markers, flash strength and camera shake
- **Space / Enter** skip intro cutscene or advance on victory, **R** retry on results screen

A gamepad works at any time and the labels switch with it. The left stick thrusts and slides, the
right stick aims with some assistance. **RT** fires, **LT** boosts, **A** fires the salvo, **B** loops,
**X** locks a target, **Y** changes weapon, **RB / LB** climb and dive, the **D-pad** orders wings,
**R3** changes the camera, **L3** the radar, **View** opens the missions and **Menu** pauses.

### Campaign progression

In Defilers, the first Darts arrive at least 445 m away. Slide with A / D
against the straight green pulses. A pink arrow warns when a seeker tracks your
ship. Boost across its path to break the lock. Orange rockets accelerate
in a straight line after launch. Destroying hostiles drops shield boosts,
Double Fire, and Beam/Bolt/Rocket ammunition pickups.

Winning a mission saves the surviving fleet for the next mission across
Missions 1–21 (`FleetForMission2` through `FleetForMission21`). In The
Gathering, only ships that reach the gate carry forward. Returning ships
are repaired and join the new reinforcements. Restarting restores that
mission's starting fleet. Replaying and winning replaces the next mission's
roster. Launching from the chooser starts a fresh score and uses the
selected mission’s checkpoint if available. Otherwise you start with local forces.

See the [Unreal guide](docs/unreal.md) to compile, import, verify
`FleetReview` and rebuild `MissionOne`. Edit
[SpaceFighterConfig.ini](unreal/SpaceFighter/Config/SpaceFighterConfig.ini)
(or the copy placed next to `SpaceFighter.exe`) to tune player speed,
weapons, elevation (`AutoReturnToPlane`), AI multipliers and stand-off distance, difficulty levels, mission spawn spacing,
thruster cues, and per-ship stats/scales without recompiling—use **RELOAD CONFIG**
in the Options menu or restart the mission to apply changes.

## Documentation

| Guide | Contents |
| --- | --- |
| [Game plan](docs/game-plan.md) | Missions, grading and open work |
| [Improvement plan](docs/improvement-plan.md) | Prioritised visual, sound and gameplay work |
| [Art direction](docs/art-direction.md) | Look of each faction and ship |
| [Ship pipeline](docs/ship-pipeline.md) | Modelling, baking, publishing and QA |
| [Unreal guide](docs/unreal.md) | C++ module, tactics, import, review and packaging |
| [Windows guide](docs/windows.md) | Sync and build `SpaceFighter.exe` |
| [Asset credits](ASSETS_CREDITS.md) | Sources and licences of images, sounds and fonts |
| [Contributor guidelines](AGENTS.md) | Conventions and checks |
