# AI + Blender Hard-Surface Ship Pipeline (Option A)

This document defines the rebuilt 4-stage pipeline for turning Gemini concept
renders (`images/alien_renders/*.jpeg`, `images/terrans_renders/`) and
multi-view AI FBX/GLB meshes into game-ready hard-surface spacecraft for
**Unreal Engine 5.9**.

> **Why we rebuilt this pipeline:** An independent forensic audit found that the previous single-view TRELLIS.2 + procedural Blender script pipeline suffered from:
> 1. `smart_project(55°)` shattering decimated hulls into 8k–13k UV islands (**2.1–7.5% UV coverage**, destroying 93–98% of texture pixels).
> 2. Single-view volumetric reconstruction hallucinating undersides, rears, and holes.
> 3. Untextured `bmesh` primitive overlays (`vesper_hero.py` / `katuri_hero.py`) clipping/Z-fighting at hardcoded coordinates.
> 4. Invalid PBR clamping (`Metallic ∈ [0.22, 0.50]`, `Roughness ∈ [0.38, 0.58]`) causing waxy toy shading, plus missing glTF `occlusionTexture` and invalid `texCoord: -1`.
> 5. Destructive `EDGE_SPLIT` (17k–47k ripped open edges) and `CORRECTIVE_SMOOTH` melting creases.
> 6. Rubber-stamp QA passing broken ships with tabletop-miniature softbox lighting.

---

## Stage 1 — Delighted 5-View Pack

Target location: `build/ai_ships/<ship>/stage1_views/` containing five `1024×1024` flat-neutral (`#EAEAEA`) PNGs:
- Default layout (all new ships): `three_quarter.png`, `top.png`, `bottom.png`, `side.png`, `front.png`
- Legacy layout (`vesper`, `nautilus`): `front.png`, `rear.png`, `top.png`, `bottom.png`, `side.png`

Rules:
- **True delighting:** Soft, even, shadowless diffuse lighting. Zero cast shadows, zero space glare, zero engine plumes, zero decals/text, zero backgrounds.
- **Remove fragile micro-parts** (small protruding gun barrels, thin antennae) in 2D prep so Stage 2 produces clean mounting pockets rather than melted sticks.
- **Automatic gutter-splitting & border gate:**
  ```bash
  build/tools/trellis-silicon/.venv/bin/python tools/prep_stage1_views.py --ship <key> --layout top_bottom_side_front --include-3q
  build/tools/trellis-silicon/.venv/bin/python tools/prep_stage1_views.py --ship <key> --three-quarter /path/to/3q.png
  build/tools/trellis-silicon/.venv/bin/python tools/prep_stage1_views.py --ship <key> --front /path/to/front.png
  python3 tools/prep_stage1_views.py --ship <key> --validate-only
  ```
  Every view's 12 px border strip must pass `mean >= 200`, `channel_spread <= 14`, and `std <= 18` before Stage 2 can run (preventing uncleaned space renders from ever entering reconstruction).

---

## Stage 2 — Multi-View Hard-Surface Generation (Hyper3D Rodin Gen-2)

Default backend is **Hyper3D Rodin Gen-2** (`--backend rodin`) using multi-view `condition_mode=concat`, `mesh_mode=Quad`, `material=PBR`, `geometry_file_format=glb`:

```bash
export HYPER3D_API_KEY=<your-key>
python3 tools/ship_pipeline.py --ship vesper --stage all --backend rodin
```

If generating manually in the Rodin web UI, upload all five `stage1_views/*.png` images with `Gen-2`, `Quad`, `PBR`, `GLB`, save the result to `build/ai_ships/<ship>/stage2_rodin.glb`, and continue at Stage 3:

```bash
python3 tools/ship_pipeline.py --ship vesper --stage stage3 --input build/ai_ships/vesper/stage2_rodin.glb
python3 tools/ship_pipeline.py --ship vesper --stage qa
python3 tools/ship_pipeline.py --ship vesper --stage verify
```

*(The legacy local single-view TRELLIS.2 backend remains available only via `--backend trellis` for regression comparisons.)*

---

## Stage 3 — Non-Destructive Blender 5.2 Game Prep (`blender/process_ai_ship.py`)

Key guarantees (no blind kitbashing, no `CORRECTIVE_SMOOTH`, no `EDGE_SPLIT`, no PBR clamping):

1. **Orientation & gentle cleanup:** Unifies UV layer name to `UVMap` *before* joining objects, orients to `+X` forward / `+Z` up, scales to exact `fleet/catalog.py` length, welds near-coincident vertices, and keeps the main hull.
2. **Native-UV fast path:** When a Rodin Gen-2 `Quad+PBR` mesh is already within `target_tris × 1.15`, has `uv_coverage >= 55%`, and `uv_islands <= 500`, Stage 3 preserves its native UVs and PBR textures directly without destructive re-baking.
3. **Mirrored 2× texel density & chart-clustered unwrap (fallback bake path):**
   - Bisects symmetrical hulls cleanly at `Y = 0` (`--mirror-side none` disables mirroring for asymmetric designs).
   - Clusters faces into 6 cardinal normal charts (`±X, ±Y, ±Z`), runs 5 passes of weighted majority smoothing, absorbs islands `< 45` faces, marks only chart boundaries as seams, and runs `CONFORMAL` unwrap + `average_islands_scale` + `pack_islands(margin=0.004)`.
   - Offsets mirrored UVs to UDIM `[1, 2]` during Cycles baking to prevent cross-centerline ray collisions, then wraps them back to `[0, 1]` (**2× effective texel density**).
   - Bakes at `4096 px` for fighters/hero ships (`< 50 m`) or `2048 px` macro for capitals (`>= 50 m`), with tight `margin = 4–8 px` (never flooding island gutters).
4. **Non-destructive hard-surface normals:** Marks sharp creases with `edge.smooth = False` (`38°`) instead of physically splitting edges with `EDGE_SPLIT`. Passes `blender/verify.py` winding checks without creating tens of thousands of open boundary edges.
5. **Physically valid glTF 2.0 PBR export:**
   - Preserves full `Metallic [0, 1]` and `Roughness [0.04, 0.96]` contrast (zero clamping, zero Sobel blur).
   - Links an explicit `ShaderNodeUVMap("UVMap")` into every `ShaderNodeTexImage` (guarantees `texCoord: 0`, never `-1`).
   - Wires `ORM.Red` into the official `"glTF Material Output"` node group's `Occlusion` socket so `occlusionTexture` exports to GLB.
   - Purges all orphaned images/materials before `pack_all()`.
   - Also enforced in `blender/shipyard.py` (`active_render = True` after join).
6. **Legacy kitbashing off by default:** `vesper_hero.py` / `katuri_hero.py` untextured primitive overlays only run if `--legacy-kitbash` is explicitly passed.

---

## Stage 4 — Lookdev, Hard QA Gates & Contact Sheet (`blender/qa_render.py`)

- **Real reflection environments:** Procedural studio reflection ramp for the 6 orthographic views (`1280×960`, 48 samples) and a deep-space reflection gradient + tight directional `SUN` key (`1.8°` angular diameter) + cool rim `SUN` + subtle earthshine fill for `hero_space.png` (`1920×1080`, 64 samples, AgX).
- **Mandatory side-by-side contact sheet:** `qa/contact_sheet.png` compositing `Concept | Stage 1 | Hero Space` over `Top | Bottom | Rear`.
- **Hard failure gates (`checks_passed`, enforced strictly in both Stage 3 and Stage 4 unless `--allow-qa-fail`):**
  - `stage1_border_passed == True` (all `stage1_views/*.png` borders neutral `#EAEAEA`)
  - `length_error_pct < 2.0%`
  - `lod_ratio <= 0.45` (`lod0 > 1000`, `lod1 > 200`)
  - `degenerate_faces == 0`, `non_manifold_edges == 0`, `open_boundary_edges <= 50`
  - `uv_coverage >= 55%` and `uv_islands <= 500`
  - `bake_miss_pct <= 1.0%` and `albedo_mean_rgb > 0.02` (catches silent black-bake regressions)
  - `glb_texcoord_valid == True` (`texCoord >= 0` everywhere)
  - `glb_has_occlusion_texture == True` (when ORM texture exists)
  - `verify_glb_passed == True` (`blender/verify.py` runs automatically inside Stage 4)
  - `orphaned_packed_images == []`
  - `sockets > 0` and `collision_hulls > 0`

---

## Artifact Inspection & Hard-Surface Remediation Workflow

Full-ship textured orthos hide subtle geometry lumps, jagged Boolean seams, and wavy baked normal maps. Before approving any refined hero ship, run the reusable Blender artifact inspector:

```bash
python3 tools/ship_pipeline.py --ship vesper --stage inspect
```

`blender/inspect_artifacts.py` writes `build/ai_ships/<ship>/inspect/` containing:
- **`artifact_audit.json`:** Per-zone edge dihedral stats (`>25°`, `>45°`), normal-projected local spike/wiggle vertex percentages, open/non-manifold counts, ranked `worst_zones`, and full-surface normal-map Laplacian roughness (`high_freq_pct <= 12%`). Passes when `hull_totals.spike_pct <= 15%`, `non_manifold_edges == 0`, and normal maps stay clean.
- **`clay_sheet.png`:** 2×3 untextured matte neutral-grey clay + AO/Pointiness orthos (`top`, `bottom`, `side`, `front`, `rear`, `hero_3q`) exposing lumps, dents, and seam gaps without texture camouflage.
- **`zones_clay_sheet.png` & `zones_textured_sheet.png`:** Identical 6-zone `960×720` close-up cameras rendered in matte clay and full PBR textures so every mechanical assembly and paint transition is inspected up close.

**Remediation playbook (`blender/refine_rodin_vesper.py`, run iteratively up to 3 passes):**
1. **Amputate melted mechanical assemblies** via watertight Boolean cuts (`EXACT`), keeping `nm=0, open=0`.
2. **Smooth the organic shell** with OpenVDB Voxel Remesh (`voxel_size=0.032m`) + unmasked multi-pass `SMOOTH` and volume-preserving `LAPLACIANSMOOTH` (masking only amputation planes — never freezing `>26°` AI wrinkles).
3. **Never bake raw lumpy Rodin normals.** Transfer only `Base Color` via a temporary `SHRINKWRAP(NEAREST_SURFACEPOINT)` proxy sitting flush on `high_obj`, run iterative neighbor dilation *before* bilateral denoising (plus an 8 px margin dilate to prevent mipmap/downsample bleed), apply linear-space luminance delighting, and self-bake a clean 4K MikkTSpace normal map from synthetic 3D `(x, |y|, z)` CAD-straight panel grooves + micro-grain. Record both `raw_bake_miss_pct` and post-dilation `bake_miss_pct` (the residual shipped in `BaseColor`).
4. **Replace mechanical sub-assemblies** with clean beveled CAD parts using live `BEVEL` and `ARRAY` modifiers in `<ship>_editable.blend` (turbines with radial blades & cooling ribs, stepped rear thrusters with recessed glowing cores & cones, louver vents, gun-pod cowls & barrels, stadium nose bezel & slats, flush cockpit collar/glass/HUD, quadratic-fitted dorsal spine).

---

## Terran FBX Refinement Pipeline (`blender/refine_terran_ship.py`)

Retired for the current fleet: all 28 hulls are authored (next section). Stages 1 to 3
above are kept for reference; running them would publish the old models again.
Keep it only for a future hull that starts from an AI mesh.

Terran AI-generated FBX models (`build/ai_ships/models_fbx/*.fbx`) follow a
dedicated non-destructive Blender 5.2 refinement and 4K PBR self-baking path
that enforces the exact same Stage 4 QA and binary glTF gates:

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/refine_terran_ship.py -- --ship <key>
blender -b --factory-startup --python-exit-code 1 --python blender/qa_render.py -- \
  --blend build/ai_ships/<key>/<key>.blend \
  --out build/ai_ships/<key>/qa \
  --published build/published/<key>
```

Key behaviour:
- **Orientation & scale:** Rotates source FBXs to `+X` forward / `+Z` up and scales to exact `fleet/catalog.py` length.
- **Symmetry mirroring (`--mirror-side`):** Asymmetric source meshes (`bulwark`, `haven`) are bisected cleanly at `Y = 0` keeping the cleaner starboard (`-Y`) side and mirrored across `Y` before UV unwrap and baking.
- **4K PBR baking & LODs:** Cleans non-manifold geometry, generates `LOD0` + `LOD1` (`ratio <= 0.45`), chart-clusters UVs (`coverage >= 55%`, `islands <= 500`), bakes 4K `BaseColor`, `ORM`, and `Normal` maps with explicit `UVMap` links and glTF `occlusionTexture`, transfers catalog sockets and convex `UCX_*` hulls, and writes `build/published/<key>/`.
- **Automated regression gate:** `tests/test_ai_pipeline_gates.py` (`test_built_terran_ships_pass_qa_and_glb_gates`) validates every built Terran hull, whichever route made it.

---

## Authored hulls (`blender/terran_hull.py`)

All 15 Terran and 13 Katuri hulls use this route. It replaces decimated FBX meshes with modelled parts:

- `blender/hardsurface.py` is the modelling kit: thin engraved skins, slabs,
  canopies, vents, pipes, lofts and turned parts. Every part unfolds exactly,
  and both detail levels share one atlas.
- Curved hulls use `Body` (superellipse sections along X) with `core()` and
  `cover()`. `body.frame(x, t)` seats equipment on the curve; `t` runs from 0 at
  the top centre to 1 at the bottom. Faceted hulls use `facets()`, `slab()` and
  `panel()`. See the design philosophy below.
- `blender/<ship>_design.py` holds each ship. Model the port half; the kit
  mirrors it. Parts marked `unique` get starboard texture space for lettering.
- `blender/hull_paint.py` paints 4K BaseColor, ORM, Normal and Emissive maps
  from baked position, occlusion and part IDs. Edit `FINISHES` for colours.

```sh
# Shape review without baking (seconds)
blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- \
  --ship twinboom --preview build/hero/preview --shots hero,nose
# Bake, save art/ships/twinboom.blend and publish. Add --repaint after paint-only edits.
blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- --ship twinboom --publish
# Render the saved build. Several of these can run at once.
blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- \
  --ship twinboom --look build/hero/final --shots hero,rear
SF_CLEAN_IMPORT=1 SF_IMPORT_PUBLISHED=1 SF_IMPORT_SHIP=twinboom \
  python3 tools/run_unreal.py unreal/import_fleet.py --log build/ue-import.log
```

| Ship | LOD0 | LOD1 | Atlas density |
| --- | --- | --- | --- |
| Twinboom | 135,408 | 50,920 | 139 px/m |
| Kestrel | 41,788 | 18,680 | 226 px/m |
| Hornet | 58,728 | 22,248 | 243 px/m |
| Dart | 70,752 | 28,164 | 218 px/m |
| Petrel | 58,904 | 25,476 | 248 px/m |
| Corsair | 54,676 | 22,136 | 141 px/m |
| Anvil | 60,624 | 23,544 | 143 px/m |
| Bulwark | 65,928 | 28,052 | 141 px/m |
| Atlas | 52,476 | 21,488 | 112 px/m |
| Halberd | 76,288 | 32,816 | 62 px/m |
| Lancer | 94,596 | 39,300 | 56 px/m |
| Bastion | 99,048 | 37,904 | 31 px/m |
| Haven | 112,836 | 47,680 | 20 px/m |
| Outpost | 85,636 | 37,872 | 21 px/m |
| Fortress | 130,624 | 52,736 | 15 px/m |
| Mite | 61,884 | 23,052 | 203 px/m |
| Nymph | 100,272 | 32,446 | 205 px/m |
| Wasp | 62,804 | 23,478 | 215 px/m |
| Vesper | 121,100 | 40,832 | 193 px/m |
| Scarab | 83,484 | 29,888 | 162 px/m |
| Talon | 141,572 | 45,660 | 93 px/m |
| Sickle | 109,716 | 41,068 | 101 px/m |
| Manta | 141,192 | 45,660 | 43 px/m |
| Nautilus | 131,344 | 43,248 | 36 px/m |
| Calyx | 151,576 | 48,544 | 33 px/m |
| Chrysalis | 220,212 | 71,748 | 22 px/m |
| Citadel | 126,396 | 47,436 | 20 px/m |
| Starbase 69 | 192,296 | 72,626 | 12 px/m |

QA skips the 500-island limit for these hulls, since each panel owns one clean
chart. It also skips the Stage 1 image check for the Fortress, which has no
concept painting; its design follows the Outpost and the catalogue silhouette.
`ship.json` marks them `authored`. The importer then keeps their textures
resident (about 55 MB per ship) and raises lamp brightness. Review memory
when adding more hulls. Clean imports also reject stale
textures. Do not run `refine_terran_ship.py` for a ship in `AUTHORED`: it would
publish the old FBX model over the authored one.

### Design philosophy: smooth skins, hairline seams

The Dart set this look. Every Terran ship follows it.

1. **The concept art is the brief.** Copy its proportions, overlaps, colours and
   the place of each vent, lamp and marking. Render a `concept` shot from the same
   camera and judge the two images side by side.
2. **Big calm skins, not a mosaic.** One facet or one curved surface is one thin
   plate, about 12 to 14 mm proud. Never tile a surface with separate thick slabs.
3. **Draw the panel lines.** Seams are engraved, about 11 mm wide on a fighter,
   with stepped corners and small screws beside the bends. They scale with texel
   size on larger ships. Wide black gaps make plates look massive.
4. **Model only what overlaps.** Hoods, rails, saddles, window frames, vents and
   lamps get real relief, kept low. A fitting should look small beside the hull.
5. **Contrast busy and calm.** Dense pipes and machinery sit in joints, trenches
   and drive necks. Broad skins carry sparse hatches, slots, print and ticks.
6. **Paint tells the age.** Soft tonal patches, thin stains and chipped edges.
   Patches stay in the panel's own colour; accents are few and come from the concept.
7. **Glass shows something.** Slim flat frames, dark panes, dim instruments.

The kit does most of this on its own:

| Call | Use |
| --- | --- |
| `cover(body, rear, front, t0, t1)` | Curved skin. `rear` and `front` may be stepped or forked profiles |
| `facets(rows, edges)` | Core plus one panel per facet between matching sections |
| `slab(plan, z0, z1, cut)` | Flat body from an outline, with chamfered rims |
| `panel(frame, poly)` | One flat panel |
| `canopy(nodes, panes, inside)` | Panes in flat frames. `tint` adds edge-lit glass |
| `band(body, points)`, `strip(frame, points)` | Slim strip laid over a curve or a flat deck |
| `fluted(exit, r)`, `flood(frame, u, v)` | Petalled drive nozzle; round floodlight |
| `turret(o, s, aim=...)` | Gun turret. Its muzzles end `4.4 * s` ahead and `.95 * s` up, so place it from the socket |
| `tier(x, profile)` | Ring of flat decks round a vertical axis, for dishes and stations |

These calls draw their own seams (`layout`) and service marks (`dress`). Add
`decals` for details the concept shows: `hatch`, `slots`, `field`, `mark`, `print`,
`screw`, `text`, `flag` and `banner`. Pass `busy` to change the amount and `Kit(g=...)` to scale the
marks on larger ships. Lettering needs `unique=True`.

Capital ships use the same rules with larger numbers: `h` of .05 to .14 m, panels
4 to 10 m long and `g` from 3 (Halberd) to 9 (Fortress). At `g >= 3` the kit gives
bellies and buried cores less atlas space, so decks stay sharp. A test checks that
no curved skin dips below its core at either detail level; if it fails, raise the
core inset or end the core earlier at a pointed bow.

### Katuri hulls (`blender/katuri_kit.py`)

The Katuri follow the same seven rules with different shapes: rounded limbs, pods
and tanks, saturated red, violet, blue and green paint, honeycomb seams, faceted
colour patches and small amber and green lamps. `KaturiKit` extends the Terran kit.

| Call | Use |
| --- | --- |
| `Limb`, `wing(ribs, p)` | Body that bends along a path; a wing built from ribs |
| `shell(x0, x1, y, z, ry, rz, mat)` | Skinned pod with a core, nose and tail |
| `honey` | Honeycomb seam layout, passed as `lines` |
| `bulb(...)` | Side tank held by clamps, on the Calyx and Chrysalis |
| `claw(path, width, thick, ...)` | Tracked arm with lamp discs and ports, on the Citadel and Starbase 69 |
| `stern(...)`, `notched(...)` | Stepped block stern; stern with open engine bays |
| `jet`, `turbine`, `cluster`, `cannon` | Drives and guns |
| `bulkhead(body, x, face, count)` | Dark machinery wall that closes an open end |

The kit sets `follow`, which subdivides skins where a limb bends, and sinks each core
below the deepest flat cell of its skins. Starbase 69 has no concept painting; its
design follows the Citadel. All shots are named `concept`, `bow`, `tail` and `deck`,
except on the Vesper.

### Workflow for the next ship

1. **Read the brief.** Open the concept at full size, the current QA contact
   sheet and the ship's sockets in `ship.json`. Note the silhouette, the large
   calm plates and the dark mechanical bands. Keep socket names and positions.
2. **Block out.** Place `Body` volumes, `facets()` and `slab()` on the concept's
   proportions. The cores and skins come together.
3. **Dress.** Add the overlapping parts, then vents, lamps and decals where the
   concept has them. Keep dense equipment in recessed joints.
4. **Preview** with `--preview` (about 5 s) until the shape is right from
   quarter, rear, belly and close views. Fix gaps, buried parts and shards here.
5. **Bake and look.** Run once without `--publish`, then start several `--look`
   renders in parallel. Use `--repaint` while only `hull_paint.py` changes.
6. **Check density.** The log prints px/m. Fighters should exceed 120. Raise it
   by lowering `density` on hidden parts and by reusing identical parts.
7. **Publish and gate.** Run `blender/verify.py`, `blender/qa_render.py`, the
   Unreal import and `tests/test_hardsurface.py` together. Fix the named part
   when a topology gate fails; do not loosen the gate.
8. **Judge in Unreal.** Run the `fleet` suite and a `flight` run with
   `-FlightFixtures` at 30 and 60 Hz when collision changed. Blender renders
   alone hide mip, streaming and rim-light problems.
9. **Compare** the `concept` shot with the concept art side by side, update the docs and commit
   one ship or one batch per milestone.

Problems already solved, worth recognising: glow on random plates means a stale
emissive map or lights packed beside armour. Missing stencils mean streamed
mips. Camouflage-like wear means the edge mask covers whole box sides. Open or
degenerate edges usually come from a turned profile that does not start and end
on the axis. Normals that oppose their face come from folded tips; `harden_folds()` gives
those triangles hard edges. Cyan glow on paint means its blue exceeds 1.4 times its red, which
the hull shader reads as lit ports.

Run the hull tests for a few ships with `SF_HULLS=mite,wasp`. One process per ship
checks the whole fleet much faster than a single run.

To add a ship, write `<ship>_design.py` with `build()`, `SOCKETS`, `COLLISION`,
`LIVERY` (bands, soot, rust) and optional close-up `SHOTS`, then register it in
`AUTHORED`. The tests pick up every `*_design.py` file. Keep muzzles at Y 6.57 m and the
four drives at Y 5.47 and 7.67 m on the Twinboom, where the game sockets sit.

## Painted hull material layering in UE 5.9

Never cram a 146 m carrier into a single unique 2K texture. Capitals combine their ship-specific macro `BaseColor`/`ORM`/`Normal` maps with seamless tileable `1024×1024` hard-surface detail maps (`T_HullDetail_Normal.png`, `T_HullDetail_Roughness.png` from `tools/make_hull_detail_textures.py`) via `/Game/Materials/M_CapitalHull_Master`.

The importer turns Nanite off, since it replaces the authored LODs with a reduced
mesh. It stops with an error if an authored hull misses the shared shader, which
carries damage, hit flashes, warp and lamp brightness. `self_review.py` must report
zero Nanite warnings. All authored hulls run the campaign captures at 60 FPS
(16.6 ms at 1600×900 on the Mac).

The published fleet importer binds `M_CapitalHull_Master` to painted hulls
with an ORM map, preserving emissive maps where present. The instance name
is `MI_<Ship>_CapitalHull`. Detail tiling scales as `max(8.0, length_m / 6.0)`
with reduced normal strength below 50 m and on every authored hull. The master shares `HullState.ush`
with `M_FleetHull` so small craft can display hit flashes and charge effects.
After a material rebuild, reapply all 28 instances with
`python3 tools/run_unreal.py unreal/apply_capital_detail.py --env SF_CAPITAL_SHIP=painted --log build/painted.log`.
The Windows published build runs the same pass.

---

## Vertical Slice Rule

Always complete and visually approve one representative hero ship end-to-end — side-by-side against the concept render in both Blender Cycles (`qa/contact_sheet.png`) and UE 5.9 — before running batch refinement on a new faction set. Both the 12 Katuri non-starbase ships and the 15 authored Terran hulls are complete and are published under `build/published/`.
