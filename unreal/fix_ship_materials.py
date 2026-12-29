"""Disable Nanite on imported ship StaticMeshes so Blender PBR materials render cleanly in UE 5.9."""

import unreal as ue

ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)


def main():
    count = 0
    for path in sorted(ASSETS.list_assets("/Game/Generated/Ships", recursive=True)):
        if "/SourceLOD/" in path:
            continue
        mesh = ASSETS.load_asset(path)
        if not isinstance(mesh, ue.StaticMesh):
            continue
        ns = mesh.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", False)
        MESHES.set_nanite_settings(mesh, ns, apply_changes=True)
        if not ASSETS.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {path}")
        count += 1
    ue.log(f"Disabled Nanite on {count} ship meshes")


if __name__ == "__main__":
    main()
