# Project checkpoint and next steps

## Where to resume

**Start with an Unreal visual review.** On this workstation the fleet has
already been imported. Open [SpaceFighter.uproject](../unreal/SpaceFighter/SpaceFighter.uproject)
in UE 5.9, save any unsaved map and execute
[review_fleet.py](../unreal/review_fleet.py) from **Tools → Execute Python Script**.
An empty entry map on startup is expected. On a fresh checkout, follow the
[import instructions](unreal.md) first.

## Last verified checkpoint

- Four Terran and four Katuri static ships have editable
  [Blender masters](../art/ships/). The [fleet sheet](fleet.jpg) frames
  each ship separately. The [reference map](art-direction.md) records how
  each original design relates to the two sprite sheets.
- Blender 5.2.5 LTS saved, reopened and published all eight scenes. The
  portable and Blender builds agree on triangle counts at both detail levels.
  Blender's glTF decoder checked 32 portable and 24 published files.
- UE 5.9 imported all eight Blender packages. The importer checked size,
  collision counts, LOD1 and 39 named sockets. The source packages contain
  27 collision proxies. The local log ends the import with
  `Fleet import complete for 8 ships`.
- The review level has yet to be created and checked visually. The project
  has no playable pawn, controls, combat, AI or missions yet.

## Recommended sequence

1. **Review the fleet.** Check both rows at actual scale. Inspect Kestrel
   beside Bastion and Vesper beside Chrysalis. Verify the nose points along
   +X, lighting reveals the underside, material slots match across LODs and
   simple collision follows the hulls. Capture overhead and chase views.
2. **Prove one editing round trip.** In a copy of Vesper, adjust a shell,
   update LOD1 and check both `Weapon_Tusk` exits. Follow the
   [modelling pipeline](pipeline.md) to publish and reimport. Confirm the
   level picks up the change without losing actor placement or socket names.
   Commit the master only after accepting the change.
3. **Choose the flight model.** Compare an overhead, plane-constrained
   prototype with a chase camera and free 3D flight. Use the same two
   fighters and test range for both. Decide on movement and camera before
   tuning speeds, aiming or encounter distances.
4. **Build a small playable scene.** Put hand-authored content outside
   `Content/Generated/`. Start with a controllable Kestrel, thrust, braking,
   turn input and a reset action. Verify movement at different frame rates.
5. **Test a single engagement.** Add a Vesper target, attach exhaust at
   engine sockets and fire from `Weapon_Spinal`. Check that shots clear the
   firing ship and hit simple collision. Add damage, destruction and restart
   before expanding to formations or carrier launches.

Keep production textures, moving turrets and additional ships for a later
art pass. Test one fighter in motion before applying changes across the fleet.
