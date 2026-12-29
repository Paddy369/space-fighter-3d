# Unreal Engine handoff

The [UE 5.9 project](../unreal/SpaceFighter/SpaceFighter.uproject) includes the
`SpaceFighter` runtime C++ module along with Interchange, Python and Editor
Scripting Utilities. Run shell commands from the repository root with the
editor closed.

## Compile the C++ module

On macOS:

```sh
"/Users/Shared/Epic Games/UE_5.9/Engine/Build/BatchFiles/Mac/Build.sh" SpaceFighterEditor Mac Development "$PWD/unreal/SpaceFighter/SpaceFighter.uproject" -waitmutex
```

The module lives under `unreal/SpaceFighter/Source/SpaceFighter/` and provides:

- `AFighterPawn` — playable fighter with toggleable **Overhead 2.5D** and
  **Free 3D Chase** flight/camera modes, frame-rate independent damping,
  socket-attached `Engine_*` exhaust plumes/lights, `Weapon_*` firing, and
  live hull cycling across all 23 ships.
- `AFighterProjectile` — collision-safe bolt spawning ahead of the firing
  socket and ignoring the firing ship.
- `ATargetShip` — destructible/respawnable ship defaulting to Katuri Vesper,
  hit via UCX simple collision with hit flash and destruction burst.
- `ASpaceFighterHUD` — minimal ship/mode/speed readout, target HP bar, reticle
  and controls hint.
- `ASpaceFighterGameMode` — spawns `AFighterPawn` and implements `ResetArena()`.

## Import & verify the ships

Use **one** of these sources. The launcher imports every directory containing
a `ship.json` in the selected build tree. Publishing one ship leaves previous
packages for other ships in that tree intact.

| Source | Preparation | Import command |
| --- | --- | --- |
| Saved Blender masters | [Publish the scenes](pipeline.md#edit-an-existing-ship) to `build/published/` | `python3 tools/import_unreal.py --published` |
| Python designs | `python3 -m fleet` creates `build/ships/` | `python3 tools/import_unreal.py` |
| Custom / single-ship round trip | Pass `--source <dir>` or set `SF_IMPORT_SHIP=<key>` | `python3 tools/import_unreal.py --source build/roundtrip/published` |

If Unreal is installed in a custom location, set `UE_EDITOR` to the full
path of the `UnrealEditor-Cmd` executable. `tools/run_unreal.py` runs any
editor Python script unattended with `-ExecutePythonScript`, verifies expected
log markers, and recovers cleanly if UE 5.9 stalls during Python interpreter
shutdown after saving.

```sh
python3 tools/run_unreal.py unreal/review_fleet.py --env SF_REBUILD_REVIEW=1 --log build/ue-review.log --expect "Saved true-scale fleet comparison"
python3 tools/run_unreal.py unreal/verify_fleet.py --log build/ue-verify.log --expect "Fleet verification passed for 23 ships"
python3 tools/run_unreal.py unreal/build_flight_range.py --log build/ue-range.log --expect "Saved playable FlightRange"
python3 tools/run_unreal.py unreal/verify_prototype.py --log build/ue-proto.log --expect "FlightRange prototype verified"
```

## Asset layout & levels

Interchange writes imported ships to `/Game/Generated/Ships/<Faction>_<Name>/SM_<Faction>_<Name>/StaticMeshes/SM_<Faction>_<Name>`,
with reduced meshes under `SourceLOD/.../StaticMeshes/..._LOD1`. The script
checks bounds, convex hull counts, LOD1 material slots, and all named sockets,
and stores faction, name and role as metadata. The `Content/Generated/` folder
is ignored by Git.

- **`/Game/Generated/FleetReview`** — true-scale showroom with all 23 ships in
  two faction rows, three lights and a `PlayerStart`. Re-running
  `review_fleet.py` without `SF_REBUILD_REVIEW=1` preserves existing actor
  placements.
- **`/Game/Maps/FlightRange`** — default startup map stored outside
  `Content/Generated/`. Spawns the player at `(0, 0, 0)` facing a destructible
  `Katuri Vesper` target at `(10000, 0, 0)` (100 m) with off-axis range markers.

## Flight & combat controls

| Input | Action |
| --- | --- |
| `W` / `S` | Thrust / Brake (`Up` / `Down` also thrust/brake in Overhead 2.5D) |
| `A` / `D` or `Left` / `Right` | Turn / Yaw (mouse also steers in Free 3D Chase) |
| `Up` / `Down` (Free 3D Chase) | Pitch |
| `Q` / `E` (Free 3D Chase) | Roll |
| `C` / `Tab` | Toggle Overhead 2.5D ↔ Free 3D Chase |
| `Space` / `Left Click` | Fire from `Weapon_*` sockets |
| `[` / `]` | Cycle player hull across all 23 ships |
| `R` | Reset fighter and respawn target ships |

See [next steps](game-plan.md) for the playtest checklist and follow-on milestones.
