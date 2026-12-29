"""Create a true-scale showroom in the active SpaceFighter editor after importing."""

import os
from pathlib import Path

import unreal as ue


MAP = "/Game/Generated/FleetReview"
ROOT = Path(__file__).resolve().parent
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LEVELS = ue.get_editor_subsystem(ue.LevelEditorSubsystem)


def roster():
    groups = {}
    for path in ASSETS.list_assets("/Game/Generated/Ships", recursive=True):
        if "/SourceLOD/" in path:
            continue
        mesh = ASSETS.load_asset(path)
        if not isinstance(mesh, ue.StaticMesh):
            continue
        faction = ASSETS.get_metadata_tag(mesh, "FleetFaction")
        label = ASSETS.get_metadata_tag(mesh, "FleetName")
        if not (label and faction):
            continue
        box = mesh.get_bounding_box()
        groups.setdefault(faction, []).append((label, mesh, box.max - box.min))
    if not groups:
        raise RuntimeError("Run unreal/import_fleet.py first")
    return groups


def light(name, pitch, yaw, intensity, rgb):
    actor = ACTORS.spawn_actor_from_class(
        ue.DirectionalLight, ue.Vector(0, 0, 5000), ue.Rotator(pitch=pitch, yaw=yaw))
    actor.set_actor_label(name)
    component = actor.get_component_by_class(ue.DirectionalLightComponent)
    component.set_mobility(ue.ComponentMobility.MOVABLE)
    component.set_intensity(intensity)
    component.set_light_color(ue.LinearColor(*rgb, 1.), False)
    component.set_editor_property("atmosphere_sun_light", False)


def main():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
    if project != (ROOT / "SpaceFighter").resolve():
        raise RuntimeError("Open the SpaceFighter project in this checkout first")
    if ue.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        raise RuntimeError("Save your current level before opening FleetReview")
    if ASSETS.does_asset_exist(MAP):
        if os.getenv("SF_REBUILD_REVIEW") == "1":
            if not ASSETS.delete_asset(MAP):
                raise RuntimeError(f"Unable to remove existing {MAP}")
            ue.log("Rebuilding FleetReview for updated fleet roster")
        else:
            if not LEVELS.load_level(MAP):
                raise RuntimeError(f"Unable to open {MAP}")
            ue.log("Reopened FleetReview without replacing existing actor placements")
            return

    groups = roster()
    if not LEVELS.new_level(MAP):
        raise RuntimeError(f"Could not create {MAP}")
    gap = 2000.
    depth = max(size.y for row in groups.values() for _, _, size in row) + gap * 1.6
    width = 0.
    for index, (faction, row) in enumerate(sorted(groups.items())):
        y = (index - (len(groups) - 1) / 2) * depth
        line = sum(size.x for _, _, size in row) + (len(row) - 1) * gap
        width = max(line, width)
        x = -line / 2
        for label, mesh, size in sorted(row, key=lambda item: -item[2].x):
            actor = ACTORS.spawn_actor_from_object(mesh, ue.Vector(x + size.x / 2, y, 0))
            actor.set_actor_label(f"{faction} {label}")
            actor.set_folder_path(f"Ships/{faction}")
            x += size.x + gap

    light("Key", -53, 141, 9., (1., .94, .84))
    light("Rim", -24, -45, 5., (.45, .68, 1.))
    light("Keel fill", 53, 37, 2.5, (.52, .69, 1.))
    span = max(width, depth * len(groups))
    location = ue.Vector(.24 * span, -.72 * span, .83 * span)
    rotation = ue.MathLibrary.find_look_at_rotation(location, ue.Vector(0, 0, 0))
    ACTORS.spawn_actor_from_class(ue.PlayerStart, location, rotation)
    ACTORS.set_selected_level_actors([])
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(location, rotation)
    if not LEVELS.save_current_level():
        raise RuntimeError("Could not save FleetReview")
    ue.log(f"Saved true-scale fleet comparison at {MAP}")


if __name__ == "__main__":
    main()
