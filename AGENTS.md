# Repository Guidelines

## Project structure

`fleet/catalog.py` registers each ship, faction, role and length. All ships are
authored in `blender/<ship>_design.py` and built by `blender/terran_hull.py` with the
`hardsurface.py` kit and the `hull_paint.py` finishes. Katuri designs add `katuri_kit.py`, Syrrith designs `syrrith_kit.py` and `syrrith_large.py`, Ozuun designs `ozuun_kit.py` and `ozuun_large.py`, Aurean designs `aurean_kit.py`.
Follow `docs/ship-pipeline.md`: smooth thin skins, engraved hairline seams, low
fittings, and a `concept` shot checked beside the concept art. `fleet/terran.py`, `fleet/katuri.py`, `fleet/syrrith.py`, `fleet/ozuun.py`, `fleet/aurean.py`,
`geometry.py` and `model.py` build only the portable stand-ins for tests. The Unreal
project and editor importer live in `unreal/`. Keep the mission chooser in
`MissionMenu.h/.cpp` aligned with `MissionOneDirector.cpp`. Twinboom uses
the `twinboom` key, paired `Weapon_Arm_L/R` sockets and `FlightCombat.cpp`. Keep the four-second beam duration aligned with the single shared audio cue.
`FleetCommand.cpp` forms attack wings, picks their targets and carries out the pilot's wing orders (keys 1–4). `FleetTactics.cpp` implements role steering, Twinboom phases, bay launches,
station thresholds and capital wrecks. Keep carrier defaults in `ShipCatalog.cpp`
and `SpaceFighterConfig.ini` aligned. Fortress uses four radial launch offsets.
Hull CPD 0–3 holds station geometry, 4–7 holds damage, hit, bay/coil and
warp state, 8–23 the wounds of broken ship parts (`ShipParts.cpp`) and 24–31 the shield overlay. Rebuild both hull shaders when editing `HullState.ush`, then use
`SF_CAPITAL_SHIP=painted` to rebind the shared material on painted meshes.

Cross-platform build, review,
and sync tools live in `tools/`. See `docs/art-direction.md` before designing
a new silhouette and `docs/windows.md` for remote Windows builds.

## Build and inspect

Run commands from the repository root with Python 3.11 or newer.

- `blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- --ship kestrel --publish`
  bakes one ship, saves its master in `art/ships/` and writes `build/published/kestrel/`.
- `python3 -m fleet` builds the portable stand-ins in `build/ships/`.
- Open `unreal/SpaceFighter/SpaceFighter.uproject` in UE 5.9. Run
  `unreal/import_fleet.py` from the editor's Python menu.

Generated files under `build/` and Unreal's `Content/Generated/` are
replaceable. Publishing overwrites `art/ships/<ship>.blend`, so keep hand edits in a copy.
Git LFS stores every `.blend`. Run `git lfs install` once per machine, and after merging a branch from before
LFS run `git add --renormalize art/ships` so its masters move there too.

## Coding and modelling conventions

Use four spaces, snake_case functions and PascalCase classes. No formatter
or linter is enforced. Keep `bpy` and `unreal` imports out of the portable
mesh code. Author with +X forward and +Z up. Model the port half of a
hull; the kit mirrors it. Name meshes `SM_<Faction>_<Name>` and give every socket
a stable, descriptive name such as `Engine_Wing_L`.

## Testing

Run `python3 -m unittest discover -s tests -v`. Put regression cases in
`tests/test_*.py` using `unittest`. `tests/test_hardsurface.py` needs
numpy and skips without it; `SF_HULLS=mite,wasp` limits it to some ships. Every catalogue entry must pass mesh,
scale, LOD and socket clearance checks. There is no percentage coverage gate.
Review the overhead silhouette, belly and rear at both detail levels.
Use the Unreal `flight` check for campaign changes. Run the `instruments`
and `effects` suites in `tools/self_review.py` for the chooser and twin lasers.
Review `core`, `fleet` and the nineteen `campaign` captures through M21. Run
`python3 tools/self_review.py --suite campaign --audio` after mixer edits. The bank contains 99 PCM sounds including
ten loops, apart from the radio lines in `Audio/Voice`. Keep music layers synchronized at zero gain and persist Music Volume
in `Saved/Config/SpaceFighterSettings.ini`.
The mouse alone owns yaw and aim. Keep `A`/`D` as pure slides, and chase climbs driven by `GetNosePitch`. A `flight` campaign
may retry one lost mission. It logs `used the only retry`, and a second loss fails. Add
`-FlightFixtures` to a `flight` run to skip the campaign and test only the controls and AI fixtures.
Keep horizontal navigation independent of E/Q evasion (E/Q holds altitude on release when `AutoReturnToPlane=0`). Review the tactical
climb and chase dive in `instruments`. Check the 30 and 60 Hz `flight` runs
for both dodges, the X loop reversal, altitude hold, 3D fly-under collision clearance, Tab target cycling, the held-altitude control hit and the head-on duel.
`CombatRegistry.h/.cpp` provides `UCombatRegistrySubsystem` with per-faction ship/round/powerup lists and lazy 2D spatial hash grids. Every faction fights all others: use `GetEnemies`, and `Factions::IsFoe` for whoever fights the pilot, never a comparison with `Terran`. A new faction extends `EShipFaction`, `Factions::All`, every table sized `Factions::Count` and its own hull channel in `DefaultEngine.ini`.
`Comms.h/.cpp` plays the radio messages in `CommsScript.h` and `CommsPanel.cpp` draws the face cam. After editing a
line, run `tools/build_comms.py` and import with `SF_AUDIO=voice` (`SF_VOICE=M03_Exile` imports only the matching lines). Check it with the `comms` suite.
`WarMap.cpp` draws the mission chooser and `ShipArchive.cpp` its Ships page. Give a new ship an entry there.
`GameMenu.h/.cpp` owns the ESC pause menu, key bindings, user options, and hot-reloadable `RELOAD CONFIG`.
`FlightCombat.h` defines the altitude limits (`PilotAltitude` ±45 m, `FormationAltitude` ±30 m, `TwinLaserRange` 459 m) and 3D hull overlap (`HullsOverlap3D`), and `SpaceDebris.cpp` builds
batched non-colliding asteroids and dust for both maps. `SolidRocks.cpp` places the solid rocks that give cover. Keep its `Sites` clear of fixed spawns, lanes and beacons. `FShipSpec::ModelScale` in
`ShipCatalog.h/.cpp` controls per-ship tactical scale multipliers (Halberd 0.70, Bastion 0.85, Nautilus 0.85).
`MissionMenu.h` and `MissionOneDirector.cpp` drive all 21 campaign missions (including M11–M12 large-scale fleet battles).
`LateMissions.cpp` holds the scripts for M13–M18, except M17 in `SafePassage.cpp`. `FirstContact.cpp` has M19–M21. They share goals, timed events, warp beacons and the veteran reserve. Sample one
mission with `-FlightOnly=N` (22 is the endless mode in `EndlessMode.cpp`, 23 is flight school in `FlightSchool.cpp`, 24 the custom battle in `CustomBattle.cpp`), set its returning fleet with `-FlightVeterans=N` and check both 0 and a full roster. A returning fleet brings the refits picked on the way. `-FlightHits` logs every hit on the pilot.
`GameConfig.h/.cpp` loads runtime balance overrides from `unreal/SpaceFighter/Config/SpaceFighterConfig.ini`
(staged as NonUFS and copied next to `SpaceFighter.exe`) on mission start, arena reset, and Options reload.
It also applies the selected difficulty (`[Difficulty.<level>]`, Easy is the base balance). Keep the code defaults, the INI and the table in
`docs/game-plan.md` aligned, and set scripted ship health with `SetDurability`. `HoldStandoff` in `FleetTactics.cpp` keeps AI ships `StandoffDistance` from enemy hulls.

## Documentation

Keep documentation up to date after every change. Whenever you alter ship
pipelines, Blender/Unreal scripts, build or sync workflows, controls,
campaigns, test suites, or project milestones, update the affected docs
(`README.md`, `docs/*.md`, and `AGENTS.md`) in the same task before
committing. Remove or revise stale counts, obsolete workarounds, and
completed next-step items so the docs always reflect the current repository.
Do not add dated progress logs or audits. Git keeps the history.

## Commits and pull requests

Follow the short imperative subjects in the project history. Keep one
milestone per commit. Always commit important changes once relevant checks
pass. In a pull request, describe the affected ships, link relevant issues
and report which checks ran. Include overhead and three-quarter views for
visual changes. Keep the adjacent reference checkout and its assets out of
commits.
