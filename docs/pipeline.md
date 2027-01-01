# Ship modelling pipeline

Start with [the fleet sheet](fleet.jpg) and [the reference map](art-direction.md).
All 27 [Blender masters](../art/ships/) are ready to edit. For the current
checkpoint and remaining work, see [next steps](game-plan.md). For converting
2D concept renders or Terran FBX models into refined 4K PBR hero ships
(Stage 1–4 AI + Blender modelling, `blender/refine_terran_ship.py`, PBR baking
and 7-view QA), see the [hybrid AI + Blender pipeline](ai-blender-pipeline.md).

Run the commands below from the repository root. The portable builder needs
Python 3.11 or newer and no additional packages. The native scenes were
created in Blender 5.2.5 LTS.

## How the ships were built

1. **Identify the silhouette.** In the adjacent `../Real-Space` checkout,
   match sprite groups in `src/gameapp.java` to ship IDs in
   `src/oSpaceship.java`. Compare the overhead view with the atlas coordinates
   in [art direction](art-direction.md). Thrust and firing offsets identify
   the stern and bow. The source checkout is optional for building the ships.
2. **Block out volume.** Sketch the top outline with the bow facing right.
   Use longitudinal sections in [geometry.py](../fleet/geometry.py) to give
   the keel depth. Build [Terran](../fleet/terran.py) armour from stepped
   lofts, shell panels, bevelled plates and exposed engine rings. Build
   [Katuri](../fleet/katuri.py) limbs with curved sweeps, layered carapaces
   and luminous sensory organs. Check the belly and rear in addition to the plan.
3. **Separate the parts.** Give each component a unique `Section/Part` name
   and a finish from [model.py](../fleet/model.py). Create the port assembly
   once inside `with s.pair():` to mirror its geometry, sockets and collision.
   The master retains individually editable, overlapping closed components.
4. **Build two detail levels.** Keep the outline, engines and weapon positions
   in both. Gate vents, ridges and small panels with `if s.fine:`. Use fewer
   sections on distant curves. Add simple convex collision volumes and level
   socket empties at muzzle exits, drives and carrier bays.
5. **Set scale.** Register the lowercase ship key, faction, role, length and
   recipe in [catalog.py](../fleet/catalog.py). `build_pair()` centres the
   near hull and uses the same transform for the distant hull and attachments.
   One Blender unit equals one metre. +X faces forward, +Y points to port
   and +Z points up. The exporter converts coordinates to Unreal centimetres
   as `100 × (X, -Y, Z)` and reverses lateral yaw.

## Edit an existing ship

Open [vesper.blend](../art/ships/vesper.blend) or another master in Blender.
Save a working copy before experimenting. Keep the scene's custom `ship_key`
and these top-level collections intact.

| Collection | Editing rules |
| --- | --- |
| `LOD0` | Near model. Keep a material and UV map on every mesh. |
| `LOD1` | Simplified model. Update the silhouette when LOD0 changes. |
| `Sockets` | Named empties. Local +X is the exit direction. Rotate around Z. |
| `Collision` | Closed convex wire meshes. Edit their vertices directly. |
| `Studio` | Area lights and orthographic Hero, Plan and Chase cameras. |

Enable the monitor restriction toggle in the Outliner filter to reveal hidden
collections. Show one LOD at a time. The initial UVs support tiling and can
overlap. Unwrap unique islands before painting a texture atlas.

Save the master, then publish the saved edits with this command.

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/shipyard.py -- --from-blend art/ships/vesper.blend
python3 tools/hangar.py --source build/published --out build/Published.html
```

Open `build/Published.html`. The publisher evaluates modifiers and joins
temporary copies for each LOD. It leaves the input scene unchanged.
Repeat for each edited ship. To publish all saved masters on macOS or Linux, run

```sh
for scene in art/ships/*.blend; do
  blender -b --factory-startup --python-exit-code 1 --python blender/shipyard.py -- --from-blend "$scene" || break
done
```

## Regenerate from the Python designs

Use this route for procedural changes or a new ship. **Regeneration uses
the Python recipes and cannot recover manual Blender edits.** It replaces
generated files under `build/`. Keep reviewed masters in `art/ships/`.

```sh
python3 -m unittest discover -s tests -v
python3 -m fleet
python3 tools/hangar.py
blender -b --factory-startup --python-exit-code 1 --python blender/shipyard.py -- --publish
```

The Blender command runs without a window. Look for one `Verified` line
per ship. It saves and reopens every generated scene before exporting.
Add `--ship vesper` after the final `--` to generate one ship, or add
`--render` for a transparent Cycles still. Use `--out build/trial` to
keep experiments separate. Open and inspect the generated scene before
copying a new design into `art/ships/`.

| Path | Contents |
| --- | --- |
| `build/ships/<key>/` | Portable GLBs, manifest and multipart `editor/<Name>.glb` |
| `build/Hangar.html` | Offline 3D viewer of the portable exports |
| `build/blender/<key>.blend` | Regenerated, disposable Blender scene |
| `build/published/<key>/` | Game exports from the last Blender publication |
| `build/renders/<key>.png` | Optional render from the active camera |

Each game package has a near GLB, a separate `_LOD1.glb`, a `ue/` GLB
with named UCX collision meshes and a `ship.json` manifest containing
dimensions, triangle counts, socket transforms and hull points.

## Check the result

- Run the unit tests after recipe changes. The current budgets are 30,000
  near triangles, at most eight near materials and fewer than 60% of the
  near triangles in LOD1. Tests also check closed parts and clear firing paths.
- Inspect the actual published meshes after manual edits. Use **Top**,
  **Side**, **Rear**, **LOD 1**, **Sockets** and **Collision** in the hangar.
  Check paired mounts, open weapon paths and the four carrier exits.
- For a binary geometry check, use Blender's bundled Python and glTF decoder.
  On the tested Mac installation, run

```sh
B=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
"$B" -B blender/verify.py --root build/ships
"$B" -B blender/verify.py --root build/published
```

Continue with [Unreal import and inspection](unreal.md). Commit intentional
source changes and reviewed masters. Generated files stay local.
