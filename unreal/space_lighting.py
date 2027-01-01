"""Shared orbital lighting, post processing and sky for both playable maps."""

import unreal as ue

ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def add_light(name, pitch, yaw, intensity, rgb, priority=0):
    actor = ACTORS.spawn_actor_from_class(
        ue.DirectionalLight, ue.Vector(0, 0, 5000), ue.Rotator(pitch=pitch, yaw=yaw))
    actor.set_actor_label(name)
    actor.set_editor_property("tags", [name])
    actor.set_folder_path("Lighting")
    comp = actor.get_component_by_class(ue.DirectionalLightComponent)
    comp.set_mobility(ue.ComponentMobility.MOVABLE)
    comp.set_intensity(intensity)
    comp.set_light_color(ue.LinearColor(*rgb, 1.0), False)
    comp.set_editor_property("atmosphere_sun_light", False)
    comp.set_editor_property("forward_shading_priority", int(priority))


def add_space_environment():
    env_class = ue.load_class(None, "/Script/SpaceFighter.SpaceEnvironment")
    if not env_class:
        raise RuntimeError("Compile SpaceFighterEditor before building the map.")
    env = ACTORS.spawn_actor_from_class(env_class, ue.Vector(0, 0, 0), ue.Rotator(0, 0, 0))
    env.set_actor_label("SpaceEnvironment")
    env.set_folder_path("Environment")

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
    pp.set_editor_property("bloom_intensity", 0.68)
    pp.set_editor_property("override_bloom_threshold", True)
    pp.set_editor_property("bloom_threshold", 1.08)
    pp.set_editor_property("override_lens_flare_intensity", True)
    pp.set_editor_property("lens_flare_intensity", 0.075)
    pp.set_editor_property("override_vignette_intensity", True)
    pp.set_editor_property("vignette_intensity", 0.26)
    ppv.set_editor_property("settings", pp)

    # Match the direction of the planets' key. Keep a cooler edge on the
    # opposite side of the hull and leave room for engine and weapon lights.
    add_light("Key", -32, 118, 4.65, (1.0, 0.94, 0.86), priority=3)
    add_light("Rim", -17, -42, 3.2, (0.26, 0.62, 1.0), priority=2)
    add_light("Chase fill", -21, 180, 1.14, (0.40, 0.62, 1.0), priority=1)
    add_light("Keel fill", 48, 35, 0.82, (0.48, 0.38, 0.72), priority=0)
