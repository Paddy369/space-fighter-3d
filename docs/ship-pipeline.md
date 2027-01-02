# Ship pipeline

All ships are authored in Python from their concept art, baked in Blender 5.2 to
one 4K PBR atlas each, and published as glTF for Unreal. See [art direction](art-direction.md)
for the look of each faction and [the fleet sheet](fleet.jpg) for the current hulls.

Author with +X forward, +Y to port and +Z up, one Blender unit per metre. The exporter
converts to Unreal centimetres as `100 × (X, -Y, Z)` and reverses lateral yaw.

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
# Shape review without baking (seconds). Add --fast for small, quick renders.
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
| Thorn | 103,844 | 24,886 | 470 px/m |
| Thistle | 125,796 | 39,288 | 300 px/m |
| Foxglove | 114,220 | 32,976 | 197 px/m |
| Briar | 108,264 | 31,850 | 155 px/m |
| Samara | 159,720 | 45,488 | 136 px/m |
| Willow | 137,088 | 39,744 | 85 px/m |
| Yew | 165,342 | 51,830 | 70 px/m |
| Hemlock | 229,318 | 78,670 | 34 px/m |
| Lotus | 244,548 | 85,988 | 23 px/m |
| Banyan | 326,912 | 119,864 | 18 px/m |
| Flint | 10,794 | 2,186 | 457 px/m |
| Beryl | 21,846 | 3,522 | 230 px/m |
| Jasper | 77,584 | 5,800 | 124 px/m |
| Garnet | 27,682 | 2,726 | 124 px/m |
| Galena | 19,036 | 2,844 | 105 px/m |
| Obsidian | 32,880 | 14,164 | 74 px/m |
| Basalt | 57,532 | 22,156 | 37 px/m |
| Onyx | 59,966 | 11,740 | 27 px/m |
| Geode | 46,466 | 12,074 | 17 px/m |
| Monolith | 64,774 | 23,938 | 13 px/m |
| Glint | 23,456 | 6,932 | 306 px/m |
| Shard | 58,472 | 9,990 | 193 px/m |
| Lumen | 50,448 | 10,790 | 209 px/m |
| Halo | 68,272 | 15,746 | 195 px/m |
| Scepter | 87,672 | 14,286 | 138 px/m |
| Eclipse | 97,848 | 19,280 | 113 px/m |
| Obelisk | 121,692 | 19,668 | 52 px/m |
| Corona | 171,196 | 29,522 | 46 px/m |
| Zenith | 189,940 | 27,668 | 31 px/m |
| Solstice | 267,308 | 49,514 | 26 px/m |
| Helios | 248,640 | 58,000 | 17 px/m |

QA skips the 500-island limit for these hulls, since each panel owns one clean
chart. The Fortress has no concept painting; its design follows the Outpost and
the catalogue silhouette.
`ship.json` marks them `authored`. The importer then keeps their textures
resident (about 55 MB per ship) and raises lamp brightness. Review memory
when adding more hulls. Clean imports also reject stale
textures.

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

### Syrrith hulls (`blender/syrrith_kit.py`)

The Syrrith keep the thin skins and hairline seams but use one shape, the blade: a
long bowed leaf with two sharp edges and a hollow ribbed underside. `SyrrithKit` extends the Katuri kit.

| Call | Use |
| --- | --- |
| `Blade(path, width, thick, bow=, roll=, skew=)` | Body along a path. `t` is 0 on the crown, ±.5 at the edges, 1 underneath. `near(x, t)` finds a point for a strut |
| `blade(...)` | Finished blade with skins, edge strips, coloured `tip`, `ridge` and `ribs`. `bend` of 9 to 13 saves triangles on small ones |
| `scale(body, a, b, t0, t1)` | Pointed overlay skin that overlaps the blade like a scale |
| `heart`, `eye`, `seed`, `seeds` | Glowing heart in a cage of ribs; command eye; small light buds |
| `stem`, `strut`, `thorn` | Fluted stalks and arched struts; gun thorn with a crystal point |
| `slit(exit, w, h, sheath=)` | Flat glowing drive. `sheath` lays blades over its mantle |

Seams come from `flow()`, which runs lanes from root to tip and joins them with shallow arcs. Pass
`solo=True` for parts that cross the centreline. Struts must end inside a blade at both ends. `LIVERY["spill"]`
lights the inner skins around each heart.

Hulls from 60 m use `LargeKit` in `blender/syrrith_large.py`. `leaf` draws a blade from loose keys, with `chevron`
for the pitch of its swept veins and `lit` for rows of lights. `keel`, `vertebrae`, `barbs` and `comb` add the midrib,
spine plates, raised veins and thorn rows. `ribs_between` joins two layers, `reach` runs ribs to a `core_heart` and
`pads` writes mirrored collision boxes. It splits skins longer than 11 g to keep their atlas use high.

### Ozuun hulls (`blender/ozuun_kit.py`)

Ozuun hulls start from convex stones that are cut and pulled apart. `blender/ozuun_large.py` adds the
inlay, flakes, crystal growth and hexagons of the capital ships.

| Call | Makes |
| --- | --- |
| `Stone.hull/box/octahedron/column`, `.cut/.split/.shatter` | Convex solids and their pieces; a split leaves a gap and tags the new faces `cut` |
| `k.stone(stone, relief=, inlay=, mats=, sprout=)` | One plate per facet with stepped relief and silver inlay; raw crystal on cut faces, with small prisms from `sprout=(count, length)` |
| `Facet.nested/chevrons/meander/lozenges/lights` | Inlay patterns that follow the facet |
| `k.light`, `k.gem` | Glow sheet inside a split; plain faceted solid |
| `k.shard`, `k.lens`, `k.drive`, `k.debris` | Free splinter with lit tip, violet eye, crystal drive, loose chips |

Hulls made mostly of triangles can set `part.style["nest"] = True` on their parts. `terran_hull.layout` then lays pairs of charts head to tail in the atlas (Flint: 51% to 59% coverage). Other ships keep their layout.

### Aurean hulls (`blender/aurean_kit.py`)

Aurean hulls are cut like gems: flat facets, sharp edges and points, in gold over obsidian. `AureanKit`
extends the Katuri kit. A `Gem` is a flat-sided body through matching sections, and `skin()` covers each
facet with one engraved panel. `gem.frame(station, facet, fraction)` seats equipment on a facet.

| Call | Use |
| --- | --- |
| `blade(ribs)`, `arc(...)`, `keel(...)`, `monolith(...)` | Build a `Gem`: wing or fin, ring or crescent, open half hull, square hull |
| `skin(gem, mat, mats, inlay, ends)` | Panels over a dark core. `mats` recolours facets, `inlay` adds raised outlines, rivets come by themselves |
| `ziggurat(steps)` | Stepped pyramid with window rows and bone cornices |
| `crystal`, `sigil`, `trench`, `beads`, `chevrons` | Violet crystal, house mark, open conduit, lit ports, deck arrows |
| `thruster`, `lance`, `battery`, `bay` | Petalled violet drive, pronged beam gun, twin turret, lit hangar mouth |

Model parts on the centreline whole and pass `solo=True`, so they are not drawn twice. Pass `veins=(r, g, b)`
to make curved glass glow. `finish()` drops parts
that are tiny beside the ship from the far level.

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

## Hull material in Unreal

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
After a material rebuild, reapply all instances with
`python3 tools/run_unreal.py unreal/apply_capital_detail.py --env SF_CAPITAL_SHIP=painted --log build/painted.log`.
The Windows published build runs the same pass.

## Edit a saved master by hand

The scenes in [art/ships](../art/ships/) hold both detail levels, sockets, collision and
the packed textures. Save a copy, edit it, then publish that copy. The command leaves
the scene unchanged.

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/shipyard.py -- --from-blend path/to/vesper_edit.blend
python3 tools/hangar.py --source build/published --out build/Published.html
```

Keep the scene's `ship_key` and its collections (`LOD0`, `LOD1`, `Sockets`, `Collision`).
Socket empties point along local +X. **Running `terran_hull.py --publish` rebuilds the
master from Python and discards hand edits**, so put lasting changes in `<ship>_design.py`.

## QA gates

`blender/qa_render.py` writes a contact sheet and `qa_report.json` for a published ship:

```sh
blender -b --factory-startup --python-exit-code 1 --python blender/qa_render.py -- \
  --blend build/ai_ships/vesper/vesper.blend --out build/ai_ships/vesper/qa --published build/published/vesper
```

`checks_passed` needs length within 2% of the catalogue, LOD1 at most 45% of LOD0, no
degenerate or non-manifold faces, at most 50 open edges, valid UVs, an occlusion
texture, sockets and collision hulls. It also runs `blender/verify.py`, which checks
the binary files and that every normal faces outward. Unreal hides back faces and Blender does not,
so `test_plates_face_outward` checks every plate too. `tests/test_ship_gates.py`
reads the report of each built ship.

## Refresh the fleet sheet

Render the `sheet` shot of each ship, then compose the image (needs Pillow):

```sh
for ship in $(python3 -c "from fleet.catalog import DESIGNS; print(*DESIGNS)"); do
  blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- \
    --ship "$ship" --look "build/sheet/$ship" --shots sheet || break
done
python3 tools/fleet_sheet.py
```

## Catalogue and portable models

[catalog.py](../fleet/catalog.py) registers each ship's key, faction, role and length, which
the authored hulls must match. `python3 -m fleet` also builds simple untextured shapes
from `fleet/terran.py`, `fleet/katuri.py` and `fleet/aurean.py` in `build/ships/`. The unit tests use
them, and a fresh clone without Blender can build them as stand-ins. They are not the current ship designs.
