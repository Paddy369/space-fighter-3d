# Repository Guidelines

## Project structure

`fleet/catalog.py` registers each ship, faction, role and length. Edit hulls
in `fleet/terran.py` or `fleet/katuri.py`. Keep reusable mesh operations in
`fleet/geometry.py` and finishes in `fleet/model.py`. Blender scripts live in
`blender/`. The Unreal project and editor importer live in `unreal/`.
See `docs/art-direction.md` before designing a new silhouette.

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
`tests/test_*.py` using `unittest`. Every catalogue entry must pass mesh,
scale, LOD and socket clearance checks. There is no percentage coverage gate.
Review the overhead silhouette, belly and rear at both detail levels.

## Commits and pull requests

Follow the short imperative subjects in the project history. Keep one
milestone per commit. Always commit important changes once relevant checks
pass. In a pull request, describe the affected ships, link relevant issues
and report which checks ran. Include overhead and three-quarter views for
visual changes. Keep the adjacent reference checkout and its assets out of
commits.
