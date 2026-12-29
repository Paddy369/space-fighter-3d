"""Create the playable /Game/Maps/FlightRange map outside Content/Generated."""

from pathlib import Path

import unreal as ue

MAP = "/Game/Maps/FlightRange"
ROOT = Path(__file__).resolve().parent
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LEVELS = ue.get_editor_subsystem(ue.LevelEditorSubsystem)


def add_light(name, pitch, yaw, intensity, rgb):
    actor = ACTORS.spawn_actor_from_class(
        ue.DirectionalLight, ue.Vector(0, 0, 5000), ue.Rotator(pitch=pitch, yaw=yaw))
    actor.set_actor_label(name)
    actor.set_folder_path("Lighting")
    comp = actor.get_component_by_class(ue.DirectionalLightComponent)
    comp.set_mobility(ue.ComponentMobility.MOVABLE)
    comp.set_intensity(intensity)
    comp.set_light_color(ue.LinearColor(*rgb, 1.0), False)
    comp.set_editor_property("atmosphere_sun_light", False)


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
    if ASSETS.does_asset_exist(MAP):
        if not ASSETS.delete_asset(MAP):
            raise RuntimeError(f"Unable to replace existing {MAP}")

    if not LEVELS.new_level(MAP):
        raise RuntimeError(f"Could not create {MAP}")

    gm_class = ue.load_class(None, "/Script/SpaceFighter.SpaceFighterGameMode")
    if not gm_class:
        raise RuntimeError("SpaceFighterGameMode class not found. Compile the C++ module first.")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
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

    add_light("Key", -53, 141, 9.0, (1.0, 0.94, 0.84))
    add_light("Rim", -24, -45, 5.0, (0.45, 0.68, 1.0))
    add_light("Keel fill", 53, 37, 2.5, (0.52, 0.69, 1.0))

    cam_loc = ue.Vector(-2500, -8500, 6500)
    cam_rot = ue.MathLibrary.find_look_at_rotation(cam_loc, ue.Vector(5000, 0, 0))
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(cam_loc, cam_rot)
    ACTORS.set_selected_level_actors([])

    if not LEVELS.save_current_level():
        raise RuntimeError(f"Could not save {MAP}")
    ue.log(f"Saved playable FlightRange at {MAP}")


if __name__ == "__main__":
    main()
