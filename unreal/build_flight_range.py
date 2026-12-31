"""Create the playable /Game/Maps/FlightRange map outside Content/Generated."""

import sys
from pathlib import Path

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from space_lighting import add_space_environment

MAP = "/Game/Maps/FlightRange"
ROOT = Path(__file__).resolve().parent
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def add_range_marker(name, location, radius=250.0):
    cube_mesh = ue.load_asset("/Engine/BasicShapes/Cube.Cube")
    if not cube_mesh:
        return
    actor = ACTORS.spawn_actor_from_object(cube_mesh, location)
    actor.set_actor_label(name)
    actor.set_folder_path("RangeMarkers")
    scale = radius / 50.0
    actor.set_actor_scale3d(ue.Vector(scale * 0.4, scale * 0.4, scale * 1.4))


def main():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
    if project != (ROOT / "SpaceFighter").resolve():
        raise RuntimeError("Open the SpaceFighter project in this checkout first")
    if ue.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        raise RuntimeError("Save your current level before building FlightRange")
    world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if not world:
        raise RuntimeError(f"Could not create {MAP}")

    gm_class = ue.load_class(None, "/Script/SpaceFighter.SpaceFighterGameMode")
    if not gm_class:
        raise RuntimeError("SpaceFighterGameMode class not found. Compile the C++ module first.")
    settings = world.get_world_settings()
    settings.set_editor_property("default_game_mode", gm_class)

    # Player starts at origin facing +X (Kestrel spawned by SpaceFighterGameMode).
    start = ACTORS.spawn_actor_from_class(ue.PlayerStart, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
    start.set_actor_label("PlayerStart")

    # Destructible Katuri Vesper target 100 m ahead facing the player (-X).
    target_class = ue.load_class(None, "/Script/SpaceFighter.TargetShip")
    if not target_class:
        raise RuntimeError("TargetShip class not found. Compile the C++ module first.")
    target = ACTORS.spawn_actor_from_class(target_class, ue.Vector(10000, 0, 0), ue.Rotator(0, 180, 0))
    target.set_actor_label("Target Katuri Vesper")
    target.set_folder_path("Targets")

    # Off-axis range markers so speed and turning read clearly in Overhead 2.5D and 3D Chase.
    for idx, (x, y) in enumerate((
        (5000, -4500), (5000, 4500),
        (10000, -6500), (10000, 6500),
        (15000, -4500), (15000, 4500),
        (-4500, -4500), (-4500, 4500),
    )):
        add_range_marker(f"Marker_{idx:02}", ue.Vector(x, y, 0), 180.0)

    add_space_environment()

    cam_loc = ue.Vector(-2500, -8500, 6500)
    cam_rot = ue.MathLibrary.find_look_at_rotation(cam_loc, ue.Vector(5000, 0, 0))
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(cam_loc, cam_rot)
    ACTORS.set_selected_level_actors([])

    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP):
        raise RuntimeError(f"Could not save {MAP}")
    ue.log(f"Saved playable FlightRange at {MAP}")


if __name__ == "__main__":
    main()
