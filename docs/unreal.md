# Unreal Engine handoff

The [content-only project](../unreal/SpaceFighter/SpaceFighter.uproject)
targets UE 5.9 with Interchange, Python and Editor Scripting Utilities.
Run shell commands from the repository root with this project closed.

## Import the ships

Use **one** of these sources. The launcher imports every directory containing
a `ship.json` in the selected build tree. Publishing one ship leaves previous
packages for other ships in that tree intact.

| Source | Preparation | Import command |
| --- | --- | --- |
| Saved Blender masters | [Publish the scenes](pipeline.md#edit-an-existing-ship) to `build/published/` | `python3 tools/import_unreal.py --published` |
| Python designs | `python3 -m fleet` creates `build/ships/` | `python3 tools/import_unreal.py` |

If Unreal is installed in a custom location, set `UE_EDITOR` to the full
path of the `UnrealEditor-Cmd` executable. The launcher starts the full
editor unattended with `-ExecutePythonScript`. The smaller
`-run=pythonscript` commandlet failed to initialize
`StaticMeshEditorSubsystem` on the tested Mac.

Expect one progress line per ship and `Fleet import complete for 8 ships`
for the full fleet. Check `build/ue-import.log` for details. In an open
editor, **Tools → Execute Python Script** with
[import_fleet.py](../unreal/import_fleet.py) imports the portable tree by default.

## What the importer creates

In the Content Browser, open `/Game/Generated/Ships/` and search for
`SM_Katuri_Vesper`. Choose the primary mesh outside `SourceLOD`.
Interchange reads the GLB with UCX collision at native scale. The script
checks bounds and convex hull counts, attaches the reduced mesh as LOD1,
adds named sockets and stores faction, name and role as metadata.
The helper meshes under `SourceLOD` support rebuilding.

The generated folder is ignored by Git. Reimport can replace its assets.
Keep hand-authored levels, Blueprints and material overrides elsewhere.

## Open the review level

1. Open the project. Its default map is the empty engine Entry level.
2. Save the current level if dirty. Execute
   [review_fleet.py](../unreal/review_fleet.py) from the editor's Python menu.
3. The script creates `/Game/Generated/FleetReview` with two faction rows,
   three lights and a player start. Later runs reopen the existing map and
   preserve placements. After adding ships, place them manually or move the
   old map to a separate path before generating a fresh comparison.
4. Select a ship and press **F** to frame it. In the Static Mesh Editor,
   compare LOD0 and LOD1, show simple collision and inspect socket axes.
   Kestrel should measure 1,400 cm long and Chrysalis 14,600 cm.
   Chrysalis has four lateral bay sockets pointing outwards.

The first import emitted warnings for untextured UCX primitives. These
are collision-only shapes. A visible UCX shape, missing hulls, incorrect
size or missing sockets requires investigation before gameplay work.
See [next steps](game-plan.md) for the visual checks and flight prototype.
