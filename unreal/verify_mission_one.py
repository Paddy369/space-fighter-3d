"""Verify the mission map, actors, materials, audio and all catalog vessels."""

import json
from pathlib import Path
import sys

import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fleet.catalog import DESIGNS

ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
LEVELS = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
MAP = "/Game/Maps/MissionOne"
MATERIALS = (
    "M_SpaceBackdrop",
    "M_SiriusPrime",
    "M_PlanetClouds",
    "M_SaturnRings",
    "M_Moon", "M_Asteroid",
    "M_StarPoint",
    "M_PlanetAtmosphere",
    "M_NebulaCloud",
    "M_StarCorona",
    "M_PlasmaBolt",
    "M_Missile",
    "M_Pickup",
    "M_RangeBeacon",
    "M_EnergyOrb",
    "M_EnginePlume",
    "M_WarpPortal",
    "M_ExplosionCore",
    "M_ShockwaveRing",
    "M_ShieldHit",
    "M_ShieldSkin",
    "M_WreckHull",
    "M_FleetHull",
    "M_CapitalHull_Master",
)


def main():
    if not LEVELS.load_level(MAP):
        raise RuntimeError(f"Unable to open {MAP}")

    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    gm = world.get_world_settings().get_editor_property("default_game_mode")
    if not gm or gm.get_name() != "MissionOneGameMode":
        raise RuntimeError(f"Unexpected default_game_mode: {gm}")

    found_classes = set()
    for actor in ACTORS.get_all_level_actors():
        found_classes.add(actor.get_class().get_name())

    for required in ("PlayerStart", "SpaceEnvironment", "MissionOneDirector", "PostProcessVolume"):
        if required not in found_classes:
            raise RuntimeError(f"MissionOne missing required actor class: {required} (found {sorted(found_classes)})")

    for mat_name in MATERIALS:
        path = f"/Game/Materials/{mat_name}"
        mat = ASSETS.load_asset(path)
        if not isinstance(mat, ue.Material):
            raise RuntimeError(f"Missing material: {path}")

    collection = ASSETS.load_asset("/Game/Materials/MPC_SectorAtmosphere")
    if not isinstance(collection, ue.MaterialParameterCollection):
        raise RuntimeError("Missing sector lighting collection")
    loops = {"SFX_AmbientSpace", "SFX_Engine", "SFX_Afterburner", "SFX_Music_Calm",
             "SFX_Music_Skirmish", "SFX_Music_Armada", "SFX_Music_Boss", "SFX_Heartbeat", "SFX_StormHum", "SFX_DistantBattle"}
    bank = ASSETS.list_assets("/Game/Audio", recursive=False)
    wanted = len(list((Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_content_dir())) / "Audio").glob("*.uasset")))
    if len(bank) != wanted or not loops <= {path.rsplit(".", 1)[-1] for path in bank}:
        raise RuntimeError(f"Expected {wanted} combat and flight sounds, found {len(bank)}")
    for path in bank:
        sound = ASSETS.load_asset(path)
        if not isinstance(sound, ue.SoundWave):
            raise RuntimeError(f"Expected SoundWave at {path}")
        if sound.get_editor_property("looping") != (sound.get_name() in loops):
            raise RuntimeError(f"Incorrect loop setting at {path}")
        if sound.get_name().startswith("SFX_Music_") and (
                sound.get_editor_property("virtualization_mode") != ue.VirtualizationMode.PLAY_WHEN_SILENT):
            raise RuntimeError(f"Muted music stem will lose synchronization at {path}")
        if sound.get_sound_asset_compression_type() != ue.SoundAssetCompressionType.PCM:
            raise RuntimeError(f"Expected PCM at {path}")
        if sound.get_editor_property("loading_behavior") != ue.SoundWaveLoadingBehavior.FORCE_INLINE:
            raise RuntimeError(f"Expected inline audio at {path}")
    ue.log(f"Verified {len(bank)} SoundWaves including {len(loops)} loops")

    records = sorted((ROOT / "build/published").glob("*/ship.json"))
    if not records:
        records = sorted((ROOT / "build/ships").glob("*/ship.json"))
    if len(records) != len(DESIGNS):
        raise RuntimeError(f"Expected {len(DESIGNS)} vessels, found {len(records)}")

    for record in records:
        info = json.loads(record.read_text(encoding="utf-8"))
        name = info["asset"]
        path = f"/Game/Generated/Ships/{name[3:]}/{name}/StaticMeshes/{name}"
        mesh = ASSETS.load_asset(path)
        if not isinstance(mesh, ue.StaticMesh):
            raise RuntimeError(f"Missing catalog mesh: {path}")
        if MESHES.get_convex_collision_count(mesh) < len(info["collision_cm"]):
            raise RuntimeError(f"{name} missing convex collision hulls")
        for spec in info["sockets"]:
            if not mesh.find_socket(spec["name"]):
                raise RuntimeError(f"{name} missing socket {spec['name']}")

    ue.log(f"MissionOne map, {len(MATERIALS)} materials and {len(records)}-vessel catalog verified")


if __name__ == "__main__":
    main()
