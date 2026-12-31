"""Create the playable /Game/Maps/MissionOne map (Realspace 2 — Missions 1–3)."""

from pathlib import Path

import unreal as ue

MAP = "/Game/Maps/MissionOne"
ROOT = Path(__file__).resolve().parent
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def add_light(name, pitch, yaw, intensity, rgb, priority=0):
    actor = ACTORS.spawn_actor_from_class(
        ue.DirectionalLight, ue.Vector(0, 0, 5000), ue.Rotator(pitch=pitch, yaw=yaw))
    actor.set_actor_label(name)
    actor.set_folder_path("Lighting")
    comp = actor.get_component_by_class(ue.DirectionalLightComponent)
    comp.set_mobility(ue.ComponentMobility.MOVABLE)
    comp.set_intensity(intensity)
    comp.set_light_color(ue.LinearColor(*rgb, 1.0), False)
    comp.set_editor_property("atmosphere_sun_light", False)
    comp.set_editor_property("forward_shading_priority", int(priority))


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
    env_class = ue.load_class(None, "/Script/SpaceFighter.SpaceEnvironment")
    dir_class = ue.load_class(None, "/Script/SpaceFighter.MissionOneDirector")
    if not (gm_class and env_class and dir_class):
        raise RuntimeError("MissionOne C++ classes not found. Compile SpaceFighterEditor first.")

    settings = world.get_world_settings()
    settings.set_editor_property("default_game_mode", gm_class)

    start = ACTORS.spawn_actor_from_class(ue.PlayerStart, ue.Vector(-1200, -1500, 0), ue.Rotator(0, 0, 0))
    start.set_actor_label("PlayerStart")

    env = ACTORS.spawn_actor_from_class(env_class, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
    env.set_actor_label("SpaceEnvironment")
    env.set_folder_path("Environment")

    director = ACTORS.spawn_actor_from_class(dir_class, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
    director.set_actor_label("MissionOneDirector")
    director.set_folder_path("Mission")

    ppv = ACTORS.spawn_actor_from_class(ue.PostProcessVolume, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
    ppv.set_actor_label("SpacePostProcess")
    ppv.set_folder_path("Environment")
    ppv.set_editor_property("unbound", True)
    pp = ppv.get_editor_property("settings")
    pp.set_editor_property("override_auto_exposure_method", True)
    pp.set_editor_property("auto_exposure_method", ue.AutoExposureMethod.AEM_HISTOGRAM)
    pp.set_editor_property("override_auto_exposure_min_brightness", True)
    pp.set_editor_property("auto_exposure_min_brightness", 1.0)
    pp.set_editor_property("override_auto_exposure_max_brightness", True)
    pp.set_editor_property("auto_exposure_max_brightness", 1.0)
    pp.set_editor_property("override_auto_exposure_bias", True)
    pp.set_editor_property("auto_exposure_bias", 0.0)
    pp.set_editor_property("override_motion_blur_amount", True)
    pp.set_editor_property("motion_blur_amount", 0.0)
    pp.set_editor_property("override_bloom_intensity", True)
    pp.set_editor_property("bloom_intensity", 0.78)
    pp.set_editor_property("override_bloom_threshold", True)
    pp.set_editor_property("bloom_threshold", 1.15)
    pp.set_editor_property("override_lens_flare_intensity", True)
    pp.set_editor_property("lens_flare_intensity", 0.25)
    pp.set_editor_property("override_vignette_intensity", True)
    pp.set_editor_property("vignette_intensity", 0.22)
    ppv.set_editor_property("settings", pp)

    # Dramatic orbital 4-point lighting so ships shine in both tactical 2.5D and chase cameras.
    add_light("Key", -38, 132, 6.2, (1.0, 0.94, 0.86), priority=3)
    add_light("Rim", -18, -42, 3.0, (0.38, 0.86, 1.0), priority=2)
    add_light("Chase fill", -16, 180, 1.9, (0.58, 0.72, 1.0), priority=1)
    add_light("Keel fill", 48, 35, 1.45, (0.54, 0.46, 0.78), priority=0)

    cam_loc = ue.Vector(-18000, -16000, 38000)
    cam_rot = ue.MathLibrary.find_look_at_rotation(cam_loc, ue.Vector(-16000, -8000, -1200))
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(cam_loc, cam_rot)
    ACTORS.set_selected_level_actors([])

    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP):
        raise RuntimeError(f"Could not save {MAP}")
    ue.log(f"Saved playable MissionOne at {MAP}")


if __name__ == "__main__":
    main()
