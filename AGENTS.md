# Repository Guidelines

## Project structure

`fleet/catalog.py` registers each ship, faction, role and length. Edit hulls
in `fleet/terran.py` or `fleet/katuri.py`. Keep reusable mesh operations in
`fleet/geometry.py` and finishes in `fleet/model.py`. Blender scripts live in
`blender/` (including `blender/shipyard.py`, `blender/process_ai_ship.py`,
`blender/refine_terran_ship.py`, and `blender/qa_render.py`). Authored
hulls use `blender/terran_hull.py` with the `hardsurface.py` kit, `hull_paint.py`
finishes and one `<ship>_design.py` each; Katuri designs
add `katuri_kit.py`. All 28 hulls are done; never rebuild them with
`refine_terran_ship.py` or `process_ai_ship.py`. Follow the design
philosophy in `docs/ai-blender-pipeline.md`: smooth thin skins, engraved hairline
seams, low fittings, and a `concept` shot checked beside the concept art. The Unreal
project and editor importer live in `unreal/`. Keep the mission chooser in
`MissionMenu.h/.cpp` aligned with `MissionOneDirector.cpp`. Twinboom uses
the `twinboom` key, paired `Weapon_Arm_L/R` sockets and `FlightCombat.cpp`. Keep the four-second beam duration aligned with the single shared audio cue.
`FleetCommand.cpp` forms attack wings and picks their targets. `FleetTactics.cpp` implements role steering, Twinboom phases, bay launches,
station thresholds and capital wrecks. Keep carrier defaults in `ShipCatalog.cpp`
and `SpaceFighterConfig.ini` aligned. Fortress uses four radial launch offsets.
Hull CPD 0–3 holds station geometry and 4–7 holds damage, hit, bay/coil and
warp state. Rebuild both hull shaders when editing `HullState.ush`, then use
`SF_CAPITAL_SHIP=painted` to rebind the shared material on painted meshes.

Cross-platform build, review,
and sync tools live in `tools/`. See `docs/art-direction.md` before designing
a new silhouette, `docs/ai-blender-pipeline.md` for refined 4K PBR ships, and
`docs/windows.md` for remote Windows builds.

## Build and inspect

Run commands from the repository root with Python 3.11 or newer.

- `python3 -m fleet` builds both detail levels, collision packages and socket
  manifests in `build/ships/`. Add `--ship vesper` for one model.
- `blender -b --factory-startup --python-exit-code 1 --python blender/shipyard.py -- --ship kestrel --publish`
  generates an editable scene and publishes a copy for engine import.
- Open `unreal/SpaceFighter/SpaceFighter.uproject` in UE 5.9. Run
  `unreal/import_fleet.py` from the editor's Python menu.

Generated files under `build/` and Unreal's `Content/Generated/` are
replaceable. Save hand-edited Blender masters elsewhere before regenerating.

## Coding and modelling conventions

Use four spaces, snake_case functions and PascalCase classes. No formatter
or linter is enforced. Keep `bpy` and `unreal` imports out of the portable
mesh code. Author with +X forward and +Z up. Use `Ship.pair()` for port and
starboard hardware. Name meshes `SM_<Faction>_<Name>` and give every socket
a stable, descriptive name such as `Engine_Wing_L`.

## Testing

Run `python3 -m unittest discover -s tests -v`. Put regression cases in
`tests/test_*.py` using `unittest`. `tests/test_hardsurface.py` needs
numpy and skips without it; `SF_HULLS=mite,wasp` limits it to some ships. Every catalogue entry must pass mesh,
scale, LOD and socket clearance checks. There is no percentage coverage gate.
Review the overhead silhouette, belly and rear at both detail levels.
Use the Unreal `flight` check for campaign changes. Run the `instruments`
and `effects` suites in `tools/self_review.py` for the chooser and twin lasers.
Review `core`, `fleet` and the fifteen `campaign` captures through M17. Run
`python3 tools/self_review.py --suite campaign --audio` after mixer edits. The bank contains 57 PCM sounds including
six loops. Keep music layers synchronized at zero gain and persist Music Volume
in `Saved/Config/SpaceFighterSettings.ini`.
The mouse alone owns yaw and aim. Keep `A`/`D` as pure slides, and chase climbs driven by `GetNosePitch`. Add
`-FlightFixtures` to a `flight` run to skip the campaign and test only the controls and AI fixtures.
Keep horizontal navigation independent of E/Q evasion (E/Q holds altitude on release when `AutoReturnToPlane=0`). Review the tactical
climb and chase dive in `instruments`. Check the 30 and 60 Hz `flight` runs
for both dodges, the X loop reversal, altitude hold, 3D fly-under collision clearance, Tab target cycling, the held-altitude control hit and the head-on duel.
`CombatRegistry.h/.cpp` provides `UCombatRegistrySubsystem` with per-faction ship/round/powerup lists and lazy 2D spatial hash grids.
`GameMenu.h/.cpp` owns the ESC pause menu, key bindings, user options, and hot-reloadable `RELOAD CONFIG`.
`FlightCombat.h` defines the altitude limits (`PilotAltitude` ±36 m, `FormationAltitude` ±24 m, `TwinLaserRange` 459 m) and 3D hull overlap (`HullsOverlap3D`), and `SpaceDebris.cpp` builds
batched non-colliding asteroids and dust for both maps. `FShipSpec::ModelScale` in
`ShipCatalog.h/.cpp` controls per-ship tactical scale multipliers (Halberd 0.70, Bastion 0.85, Nautilus 0.85).
`MissionMenu.h` and `MissionOneDirector.cpp` drive all 17 campaign missions (including M11–M12 large-scale fleet battles).
`LateMissions.cpp` holds the scripts for M13–M17: goals, timed events, warp beacons and the veteran reserve. Sample one
mission with `-FlightOnly=N`, set its returning fleet with `-FlightVeterans=N` and check both 0 and a full roster.
`GameConfig.h/.cpp` loads runtime balance overrides from `unreal/SpaceFighter/Config/SpaceFighterConfig.ini`
(staged as NonUFS and copied next to `SpaceFighter.exe`) on mission start, arena reset, and Options reload.

## Documentation

Keep documentation up to date after every change. Whenever you alter ship
pipelines, Blender/Unreal scripts, build or sync workflows, controls,
campaigns, test suites, or project milestones, update the affected docs
(`README.md`, `docs/*.md`, and `AGENTS.md`) in the same task before
committing. Remove or revise stale counts, obsolete workarounds, and
completed next-step items so the docs always reflect the current repository.

## Commits and pull requests

Follow the short imperative subjects in the project history. Keep one
milestone per commit. Always commit important changes once relevant checks
pass. In a pull request, describe the affected ships, link relevant issues
and report which checks ran. Include overhead and three-quarter views for
visual changes. Keep the adjacent reference checkout and its assets out of
commits.
