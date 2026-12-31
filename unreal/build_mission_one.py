"""Build the shared playable map for all ten campaign missions."""

import sys
from pathlib import Path

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from space_lighting import add_space_environment

MAP = "/Game/Maps/MissionOne"
ROOT = Path(__file__).resolve().parent
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def main():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
    if project != (ROOT / "SpaceFighter").resolve():
        raise RuntimeError("Open the SpaceFighter project in this checkout first")
    if ue.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        raise RuntimeError("Save your current level before building MissionOne")
    world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    if not world:
        raise RuntimeError("Could not create blank map")

    gm_class = ue.load_class(None, "/Script/SpaceFighter.MissionOneGameMode")
    dir_class = ue.load_class(None, "/Script/SpaceFighter.MissionOneDirector")
    if not (gm_class and dir_class):
        raise RuntimeError("MissionOne C++ classes not found. Compile SpaceFighterEditor first.")

    settings = world.get_world_settings()
    settings.set_editor_property("default_game_mode", gm_class)

    start = ACTORS.spawn_actor_from_class(ue.PlayerStart, ue.Vector(-1200, -1500, 0), ue.Rotator(0, 0, 0))
    start.set_actor_label("PlayerStart")

    add_space_environment()

    director = ACTORS.spawn_actor_from_class(dir_class, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
    director.set_actor_label("MissionOneDirector")
    director.set_folder_path("Mission")

    cam_loc = ue.Vector(-18000, -16000, 38000)
    cam_rot = ue.MathLibrary.find_look_at_rotation(cam_loc, ue.Vector(-16000, -8000, -1200))
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(cam_loc, cam_rot)
    ACTORS.set_selected_level_actors([])

    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP):
        raise RuntimeError(f"Could not save {MAP}")
    ue.log(f"Saved playable MissionOne at {MAP}")


if __name__ == "__main__":
    main()
