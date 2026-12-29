# Project checkpoint and next steps

## Where to resume

**Playtest `/Game/Maps/FlightRange` in UE 5.9.** Open
[SpaceFighter.uproject](../unreal/SpaceFighter/SpaceFighter.uproject) — it now
boots straight into `/Game/Maps/FlightRange` with `SpaceFighterGameMode`.
Press **Play** to fly the Terran Kestrel, toggle between **Overhead 2.5D** and
**Free 3D Chase** with **C** / **Tab**, fire at the Katuri Vesper target 100 m
ahead (**Space** / **Left Click**), cycle through all 23 ships (**[** / **]**),
and reset the arena (**R**).

## Last verified checkpoint

- **Full 23-ship fleet complete.** All 12 Terran and 11 Katuri mobile ships
  have original geometry, LOD0/LOD1, convex UCX hulls, named sockets, and
  editable [Blender masters](../art/ships/). The [fleet sheet](fleet.jpg)
  frames all 23 hulls individually. The [reference map](art-direction.md)
  links each ship to its Realspace 2 atlas coordinates.
- **Portable & Blender verification passed.** `python3 -m unittest discover -s tests -v`
  passes all 8 tests (closed meshes, connected parts, unobstructed firing /
  exhaust / bay rays, LOD ratios, material/triangle budgets, UCX hulls, carrier
  launch vectors). Blender 5.2.5 LTS built, saved, reopened and published all
  15 new masters alongside the original 8. Blender's glTF decoder
  (`blender/verify.py`) passed every file under `build/ships/` and
  `build/published/`.
- **UE 5.9 fleet import & showroom verified.** All 23 published packages
  imported cleanly into `/Game/Generated/Ships/` (`Fleet import complete for 23 ships`).
  `/Game/Generated/FleetReview` was rebuilt with both faction rows, three-point
  lighting and `PlayerStart`. `unreal/verify_fleet.py` checked bounds, origin
  centring, +X forward, LOD1 material slots, UCX hull counts, socket positions
  and yaws, and level actor references (`Fleet verification passed for 23 ships`).
- **Blender → Publish → Unreal round trip verified.** A working copy of Vesper
  (`build/roundtrip/vesper.blend`) had its iris Z scaled (`569.56` → `592.59 cm`),
  published, passed `blender/verify.py`, reimported into UE 5.9, and confirmed
  the new height, all 5 sockets, and unchanged `FleetReview` actor transform
  without touching the tracked master. Clean Vesper was restored and re-verified.
- **Playable C++ prototype built & verified.** The `SpaceFighter` runtime
  module compiles cleanly in UE 5.9 with `AFighterPawn` (toggleable Overhead 2.5D
  / Free 3D Chase flight, exponential frame-rate independent damping, dynamic
  `Engine_*` exhaust plumes & lights, `Weapon_*` firing, 23-ship cycling),
  `AFighterProjectile`, `ATargetShip`, `ASpaceFighterHUD`, and
  `ASpaceFighterGameMode`. `unreal/verify_prototype.py` verified `/Game/Maps/FlightRange`,
  game mode, sockets, simple collision, and weapon line-of-sight to the Vesper target.

## Next steps

1. **Interactive playtest & flight-model choice.** Fly both Overhead 2.5D and
   Free 3D Chase in PIE. Tune thrust, drag, turn rates, camera distance/lag,
   and decide which camera mode becomes the primary default.
2. **Visual review of `FleetReview` in the lit viewport.** Confirm lighting,
   underside fill, material sheen across LOD0/LOD1, and true-scale comparisons
   (Hornet/Kestrel vs Haven/Bastion, Mite/Vesper vs Chrysalis).
3. **Enemy AI & skirmish loop.** Add steering, pursuit, weapon firing and
   evasion on `ATargetShip` (or a new `AAIFighterPawn`), plus player health/shields
   and scoring.
4. **Formations, carrier launches & missions.** Spawn wings from `Bay_*` sockets
   on `Chrysalis`, `Calyx`, and `Haven` with verified outward launch vectors.
   Add wave progression and mission objectives inspired by Realspace 2.
5. **Art & audio polish.** Upgrade placeholder exhaust cones, bolts and burst
   spheres to Niagara VFX, add procedural/authored space backdrop and engine/weapon
   audio, and bake unique UV texture atlases for hero ships.
