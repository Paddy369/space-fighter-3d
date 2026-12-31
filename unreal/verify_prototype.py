"""Verify /Game/Maps/FlightRange, C++ classes, sockets and line-of-sight to TargetShip."""

import unreal as ue

ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
LEVELS = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
MAP = "/Game/Maps/FlightRange"


def main():
    if not LEVELS.load_level(MAP):
        raise RuntimeError(f"Unable to open {MAP}")

    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    gm = world.get_world_settings().get_editor_property("default_game_mode")
    if not gm or gm.get_name() != "SpaceFighterGameMode":
        raise RuntimeError(f"Unexpected default_game_mode: {gm}")

    player_starts = []
    targets = []
    beacon_parts = 0
    classes = set()
    for actor in ACTORS.get_all_level_actors():
        classes.add(actor.get_class().get_name())
        if isinstance(actor, ue.StaticMeshActor) and actor.get_actor_label().startswith("Marker_"):
            comp = actor.get_component_by_class(ue.StaticMeshComponent)
            mat = comp.get_material(0)
            if mat and mat.get_name() == "M_RangeBeacon":
                if comp.get_collision_enabled() != ue.CollisionEnabled.NO_COLLISION:
                    raise RuntimeError(f"{actor.get_actor_label()} has collision {comp.get_collision_enabled()}")
                beacon_parts += 1
        if isinstance(actor, ue.PlayerStart):
            player_starts.append(actor)
        elif actor.get_class().get_name() == "TargetShip":
            targets.append(actor)

    if beacon_parts != 24:
        raise RuntimeError(f"Expected eight three-part range buoys, found {beacon_parts} parts")
    if len(player_starts) < 1:
        raise RuntimeError("FlightRange missing PlayerStart")
    if len(targets) < 1:
        raise RuntimeError("FlightRange missing TargetShip")
    if not {"PostProcessVolume", "SpaceEnvironment"} <= classes:
        raise RuntimeError("FlightRange missing space environment or post process volume")

    kestrel = ASSETS.load_asset("/Game/Generated/Ships/Terran_Kestrel/SM_Terran_Kestrel/StaticMeshes/SM_Terran_Kestrel")
    vesper = ASSETS.load_asset("/Game/Generated/Ships/Katuri_Vesper/SM_Katuri_Vesper/StaticMeshes/SM_Katuri_Vesper")
    if not isinstance(kestrel, ue.StaticMesh) or not isinstance(vesper, ue.StaticMesh):
        raise RuntimeError("Missing Kestrel or Vesper imported mesh")

    if MESHES.get_convex_collision_count(kestrel) < 2:
        raise RuntimeError("Kestrel missing convex collision")
    if MESHES.get_convex_collision_count(vesper) < 3:
        raise RuntimeError("Vesper missing convex collision")

    eng = kestrel.find_socket("Engine_Main")
    wpn = kestrel.find_socket("Weapon_Spinal")
    if not eng or not wpn:
        raise RuntimeError("Kestrel missing Engine_Main or Weapon_Spinal socket")

    # Confirm Weapon_Spinal lies clear ahead of Kestrel's hull bounds along +X and aims into Vesper's Y/Z box.
    k_box = kestrel.get_bounding_box()
    v_box = vesper.get_bounding_box()
    wpn_loc = wpn.get_editor_property("relative_location")
    if wpn_loc.x <= k_box.max.x:
        raise RuntimeError(f"Weapon_Spinal ({wpn_loc.x}) does not clear Kestrel bow ({k_box.max.x})")

    target_loc = targets[0].get_actor_location()
    if target_loc.x <= k_box.max.x:
        raise RuntimeError(f"TargetShip too close: {target_loc}")
    if not (v_box.min.y <= wpn_loc.y <= v_box.max.y and v_box.min.z <= wpn_loc.z <= v_box.max.z):
        raise RuntimeError(f"Weapon_Spinal ray ({wpn_loc}) misses Vesper box ({v_box.min}..{v_box.max})")

    # Verify Vesper's own engine/weapon sockets exist for target exhaust rendering.
    for sname in ("Engine_Core", "Engine_Wing_L", "Engine_Wing_R", "Weapon_Tusk_L", "Weapon_Tusk_R"):
        if not vesper.find_socket(sname):
            raise RuntimeError(f"Vesper missing socket {sname}")

    ue.log(f"FlightRange prototype verified (Kestrel->{targets[0].get_actor_label()} at {target_loc.x / 100.0:.0f} m)")


if __name__ == "__main__":
    main()
