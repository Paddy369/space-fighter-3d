"""Author 24 cinematic UE 5.9 materials under /Game/Materials/ for Space Fighter 3D."""

import os
import re
import sys
from pathlib import Path

import unreal as ue

MEL = ue.MaterialEditingLibrary
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
DEST = "/Game/Materials"

# First float of each per-component input. The scars are the latest four broken ship parts.
CUSTOM_DATA = {"Station": 0, "ShipState": 4, "Scar0": 8, "Scar1": 12, "Scar2": 16, "Scar3": 20,
               "SkinHit": 24, "SkinHue": 28}
SCARS = {f"Scar{i}": (0., 0., 0.) for i in range(4)}

def make_material(name, blend_mode=ue.BlendMode.BLEND_OPAQUE, shading_model=ue.MaterialShadingModel.MSM_UNLIT, two_sided=False):
    path = f"{DEST}/{name}"
    if ASSETS.does_asset_exist(path):
        mat = ASSETS.load_asset(path)
        MEL.delete_all_material_expressions(mat)
    else:
        mat = TOOLS.create_asset(name, DEST, ue.Material, ue.MaterialFactoryNew())
    if not mat:
        raise RuntimeError(f"Failed to create {path}")
    mat.set_editor_property("blend_mode", blend_mode)
    mat.set_editor_property("shading_model", shading_model)
    mat.set_editor_property("two_sided", two_sided)
    return mat


def expr(mat, cls, x, y):
    return MEL.create_material_expression(mat, cls, x, y)


def finalize(mat):
    MEL.layout_material_expressions(mat)
    MEL.recompile_material(mat)
    if not ASSETS.save_loaded_asset(mat, only_if_is_dirty=False):
        raise RuntimeError(f"Failed to save {mat.get_name()}")
    ue.log(f"Built material /Game/Materials/{mat.get_name()}")


def const1(mat, val, x, y):
    c = expr(mat, ue.MaterialExpressionConstant, x, y)
    c.set_editor_property("r", float(val))
    return c


def const3(mat, r, g, b, x, y):
    c = expr(mat, ue.MaterialExpressionConstant3Vector, x, y)
    c.set_editor_property("constant", ue.LinearColor(r, g, b, 1.0))
    return c


def vec_param(mat, name, r, g, b, x, y):
    p = expr(mat, ue.MaterialExpressionVectorParameter, x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", ue.LinearColor(r, g, b, 1.0))
    return p


def scalar_param(mat, name, val, x, y):
    p = expr(mat, ue.MaterialExpressionScalarParameter, x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", float(val))
    return p


def connect(a, a_out, b, b_in):
    MEL.connect_material_expressions(a, a_out, b, b_in)


def load_tex(name):
    tex = ASSETS.load_asset(f"/Game/Textures/{name}")
    if not tex:
        raise RuntimeError(f"Missing /Game/Textures/{name}; run unreal/import_textures.py first")
    return tex


SHADERS = Path(__file__).with_name("shaders")
OPAQUE = ue.BlendMode.BLEND_OPAQUE
BLEND = ue.BlendMode.BLEND_TRANSLUCENT
ADD = ue.BlendMode.BLEND_ADDITIVE


def atmosphere():
    path = f"{DEST}/MPC_SectorAtmosphere"
    if ASSETS.does_asset_exist(path):
        return ASSETS.load_asset(path)
    collection = TOOLS.create_asset("MPC_SectorAtmosphere", DEST, ue.MaterialParameterCollection,
                                    ue.MaterialParameterCollectionFactoryNew())
    rim = ue.CollectionVectorParameter()
    rim.set_editor_property("parameter_name", "RimTint")
    rim.set_editor_property("default_value", ue.LinearColor(.26, .62, 1, 1))
    collection.set_editor_property("vector_parameters", [rim])
    ASSETS.save_loaded_asset(collection, only_if_is_dirty=False)
    return collection


def shader_code(shader):
    code = (SHADERS / f"{shader}.ush").read_text(encoding="utf-8")
    for name in ("HullState", "Orbit"):
        include = f'#include "{name}.ush"'
        if include in code:
            code = code.replace(include, (SHADERS / f"{name}.ush").read_text(encoding="utf-8"))
    return code


def component_data(mat, key, x, y):
    """A value that C++ sets per component, as FShipCatalog::ApplyFinishes does."""
    source = vec_param(mat, key, 0., 0., 0., x, y)
    source.set_editor_property("use_custom_primitive_data", True)
    source.set_editor_property("primitive_data_index", CUSTOM_DATA[key])
    if key == "Station":
        return source
    rgba = expr(mat, ue.MaterialExpressionAppendVector, x+200, y)
    connect(source, "", rgba, "A")
    connect(source, "A", rgba, "B")
    return rgba


def refresh_shaders():
    """Swap edited shader text into the existing graphs. UE 5.9 can crash when it clears a material that is in use."""
    wanted = set(filter(None, os.environ["SF_REFRESH_SHADERS"].split(",")))
    for path in ASSETS.list_assets(DEST, recursive=False):
        ASSETS.load_asset(path)
    done = set()
    for node in ue.ObjectIterator(ue.MaterialExpressionCustom):
        shader, mat = str(node.get_editor_property("description")), node.get_outer()
        if shader not in wanted or not isinstance(mat, ue.Material) or not mat.get_path_name().startswith(DEST):
            continue
        code = shader_code(shader)
        pins = list(node.get_editor_property("inputs"))
        have = {str(pin.get_editor_property("input_name")) for pin in pins}
        missing = [key for key in CUSTOM_DATA if key not in have and re.search(rf"\b{key}\b", code)]
        for key in missing:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", key)
            pins.append(pin)
        if missing:
            node.set_editor_property("inputs", pins)
        for i, key in enumerate(missing):
            if not MEL.connect_material_expressions(component_data(mat, key, -1300, 900+i*200), "", node, key):
                raise RuntimeError(f"Unable to link {shader}.{key}")
        node.set_editor_property("code", code)
        MEL.recompile_material(mat)
        if not ASSETS.save_loaded_asset(mat, only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {mat.get_name()}")
        done.add(shader)
    if done != wanted:
        raise RuntimeError(f"No material uses {wanted - done}")
    ue.log(f"Refreshed shaders: {','.join(sorted(done))}")


def custom_expression(mat, name, shader, inputs, extra=None):
    node = expr(mat, ue.MaterialExpressionCustom, -400, 0)
    node.set_editor_property("description", shader)
    node.set_editor_property("code", shader_code(shader))
    node.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT4)

    if extra:
        outputs = []
        for output, kind in extra.items():
            pin = ue.CustomOutput()
            pin.set_editor_property("output_name", output)
            pin.set_editor_property("output_type", kind)
            outputs.append(pin)
        node.set_editor_property("additional_outputs", outputs)
    custom_inputs = []
    for key in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", key)
        custom_inputs.append(pin)
    node.set_editor_property("inputs", custom_inputs)

    for i, (key, value) in enumerate(inputs.items()):
        x, y = -900, i*200
        if key == "RimTint":
            source = expr(mat, ue.MaterialExpressionCollectionParameter, x, y)
            source.set_editor_property("collection", atmosphere())
            source.set_editor_property("parameter_name", key)
        elif isinstance(value, list):
            source, output = value
            if not MEL.connect_material_expressions(source, output, node, key):
                raise RuntimeError(f"Unable to link {name}.{key}")
            continue
        elif isinstance(value, tuple):
            source = component_data(mat, key, x, y) if key in CUSTOM_DATA else vec_param(mat, key, *value, x, y)
        elif isinstance(value, (int, float)):
            source = scalar_param(mat, key, value, x, y)
        elif isinstance(value, str):
            source = expr(mat, ue.MaterialExpressionTextureObjectParameter, x, y)
            source.set_editor_property("texture", load_tex(value))
            source.set_editor_property("parameter_name", key)
            if value.endswith("_Normal"):
                sampler = ue.MaterialSamplerType.SAMPLERTYPE_NORMAL
            elif value.endswith(("_Clouds", "_Night", "_Roughness", "_Lights")) or value in ("T_HexShield", "T_PlasmaNoise", "T_BlastVolume"):
                sampler = ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
            else:
                sampler = ue.MaterialSamplerType.SAMPLERTYPE_COLOR
            source.set_editor_property("sampler_type", sampler)
        else:
            source = expr(mat, value, x, y)
            if key == "LocalNormal" or value == ue.MaterialExpressionVertexNormalWS:
                # Interpolate the original mesh normal without a dependency
                # on the graph's own pixel normal output.
                interp = expr(mat, ue.MaterialExpressionVertexInterpolator, x+210, y)
                if not MEL.connect_material_expressions(source, "", interp, ""):
                    raise RuntimeError("Unable to interpolate hull normals")
                source = interp
            if key == "Shape" and value == ue.MaterialExpressionTextureCoordinate:
                source.set_editor_property("coordinate_index", 1)
            if value == ue.MaterialExpressionSubtract:
                connect(expr(mat, ue.MaterialExpressionWorldPosition, x-400, y), "", source, "A")
                connect(expr(mat, ue.MaterialExpressionObjectPositionWS, x-400, y+150), "", source, "B")
        output = "Half Extents" if key == "HalfSize" else ""
        if not MEL.connect_material_expressions(source, output, node, key):
            raise RuntimeError(f"Unable to connect {key} in {name}")
    return node


def shader_material(name, shader, inputs, blend=OPAQUE, two_sided=False, inflate=0.):
    """Embed the HLSL in a regular material asset. No run-time source file dependency."""
    mat = make_material(name, blend, two_sided=two_sided)
    if blend == ADD or name == "M_PlasmaBolt":
        mat.set_editor_property("enable_responsive_aa", True)
    if name == "M_StarPoint":
        mat.set_editor_property("used_with_instanced_static_meshes", True)
    node = custom_expression(mat, name, shader, inputs)
    outputs = [(ue.MaterialProperty.MP_EMISSIVE_COLOR, "rgb")]
    if blend != OPAQUE:
        outputs.append((ue.MaterialProperty.MP_OPACITY, "a"))
    for dest, channels in outputs:
        split = expr(mat, ue.MaterialExpressionComponentMask, -120, 0 if channels == "rgb" else 260)
        for channel in "rgba":
            split.set_editor_property(channel, channel in channels)
        if not MEL.connect_material_expressions(node, "", split, ""):
            raise RuntimeError(f"Could not split shader output from {name}")
        if not MEL.connect_material_property(split, "", dest):
            raise RuntimeError(f"Could not connect {name} to {dest}")
    if inflate:
        # Lift the shell off the surface it covers.
        lift = expr(mat, ue.MaterialExpressionMultiply, -120, 500)
        connect(expr(mat, ue.MaterialExpressionVertexNormalWS, -400, 500), "", lift, "A")
        connect(const1(mat, inflate, -400, 600), "", lift, "B")
        MEL.connect_material_property(lift, "", ue.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    finalize(mat)


def build_space_backdrop():
    shader_material("M_SpaceBackdrop", "DeepSpace", {
        "ToEye": ue.MaterialExpressionCameraVectorWS,
        "Galaxy": "T_MilkyWay",
        "SkyTex": "T_Sky_SiriusNebula",
        "HorizonTex": "T_NebulaWisp",
        "SkyCentre": (0.46, 0.14, 0.64),
        "SkyRotation": (0.77, 0.64, 1.73),
        "SkyTint": (0.8, 0.9, 1.1),
        "SkyBrightness": 0.3,
        "HorizonTint": (0.22, 0.28, 0.48),
        "GalaxyPhase": 0.0,
    }, two_sided=True)


SUN = (0.44, -0.82, 0.35)
ORBIT = {
    "SurfaceNormal": ue.MaterialExpressionPixelNormalWS,
    "ToEye": ue.MaterialExpressionCameraVectorWS,
    "SunDirection": SUN,
    "PlanetNorth": (-0.87, 0.26, 0.42),
    "Clock": ue.MaterialExpressionTime,
    "DayPhase": 0.0,
    "RotationRate": 0.00026,
}
AIR = {
    "CloudTex": "T_SiriusPrime_Clouds",
    "CloudOpacity": 0.72,
    "AtmosphereColor": (0.072, 0.39, 1.0),
}


def build_sirius_prime():
    shader_material("M_SiriusPrime", "Planet", {
        **ORBIT, **AIR,
        "AlbedoTex": "T_SiriusPrime_Color",
        "TerrainTex": "T_Mars_Normal",
        "HeightScale": 0.7,
        "NightTex": "T_Earth_Night",
        "NightStrength": 0.0,
        "NightColor": (2.5, 1.31, .46),
        "OceanGloss": 0.55,
        "RingTex": "T_Saturn_Rings",
        "RingStrength": 0.0,
    })


def build_planet_clouds():
    shader_material("M_PlanetClouds", "Clouds", {**ORBIT, **AIR}, BLEND)


def build_saturn_rings():
    shader_material("M_SaturnRings", "Rings", {
        "RingTex": "T_Saturn_Rings",
        "SunDirection": SUN,
        "PlanetNorth": ORBIT["PlanetNorth"],
        "ToEye": ue.MaterialExpressionCameraVectorWS,
        "BodyRadius": 15000.0,
        "RingOffset": ue.MaterialExpressionSubtract,
    }, BLEND, two_sided=True)


def build_asteroid():
    shader_material("M_Asteroid", "Asteroid", {
        "LocalPoint": ue.MaterialExpressionLocalPosition,
        "WorldNormal": ue.MaterialExpressionVertexNormalWS,
        "WorldPoint": ue.MaterialExpressionWorldPosition,
        "ToEye": ue.MaterialExpressionCameraVectorWS,
        "RimTint": None, "SunDirection": (.44, -.82, .35),
        "AlbedoTex": "T_Moon_Color", "TerrainTex": "T_Moon_Normal",
        "DepthFade": 0.,
    })


def build_moon():
    shader_material("M_Moon", "Moon", {
        **ORBIT, "AlbedoTex": "T_Moon_Color", "TerrainTex": "T_Moon_Normal",
    })


def build_planet_atmosphere():
    shader_material("M_PlanetAtmosphere", "Atmosphere", {
        "SurfaceNormal": ue.MaterialExpressionPixelNormalWS,
        "ToEye": ue.MaterialExpressionCameraVectorWS,
        "SunDirection": SUN,
        "AtmosphereColor": AIR["AtmosphereColor"],
    }, ADD)


def build_star_point():
    shader_material("M_StarPoint", "Star", {
        "Coords": ue.MaterialExpressionTextureCoordinate,
        "Clock": ue.MaterialExpressionTime,
        "Seed": ue.MaterialExpressionPerInstanceRandom,
        "StarColor": (0.95, 0.97, 1.0),
    }, ADD, two_sided=True)


def build_nebula_cloud():
    shader_material("M_NebulaCloud", "Dust", {
        "Coords": ue.MaterialExpressionTextureCoordinate,
        "DustTex": "T_Sky_EmeraldVeil",
        "CloudColor": (0.23, 0.20, 0.38),
    }, ADD, two_sided=True)


def build_star_corona():
    shader_material("M_StarCorona", "Corona", {
        "Coords": ue.MaterialExpressionTextureCoordinate,
        "SunColor": (0.52, 0.68, 1.0),
    }, ADD, two_sided=True)


PARTICLE = {
    "Coords": ue.MaterialExpressionTextureCoordinate,
    "Shape": ue.MaterialExpressionTextureCoordinate,
    "Hue": ue.MaterialExpressionVertexColor,
    "Clock": ue.MaterialExpressionTime,
}


def build_plasma_bolt():
    shader_material("M_PlasmaBolt", "Projectile", {**PARTICLE, "NoiseMap": "T_PlasmaNoise"},
                    ue.BlendMode.BLEND_ALPHA_COMPOSITE, True)


def build_energy_orb():
    shader_material("M_EnergyOrb", "Flare", PARTICLE, ADD, True)


def build_engine_plume():
    shader_material("M_EnginePlume", "Thruster", {**PARTICLE, "NoiseMap": "T_PlasmaNoise"}, ADD, True)


def build_range_beacon():
    shader_material("M_RangeBeacon", "RangeBeacon", {
        "Clock": ue.MaterialExpressionTime,
        "LocalPoint": ue.MaterialExpressionSubtract,
        "SurfaceNormal": ue.MaterialExpressionPixelNormalWS,
        "ToEye": ue.MaterialExpressionCameraVectorWS,
    })


def build_missile():
    shader_material("M_Missile", "Missile", {
        "Shape": ue.MaterialExpressionTextureCoordinate,
        "Hue": ue.MaterialExpressionVertexColor,
        "SurfaceNormal": ue.MaterialExpressionPixelNormalWS,
        "ToEye": ue.MaterialExpressionCameraVectorWS,
    }, OPAQUE, True)


def build_pickup():
    shader_material("M_Pickup", "Pickup", {
        "Coords": ue.MaterialExpressionTextureCoordinate,
        "Clock": ue.MaterialExpressionTime,
        "Tint": (0.12, 1.0, 0.6),
        "Icon": 0.0,
    }, ue.BlendMode.BLEND_ALPHA_COMPOSITE, True)


def build_warp_portal():
    shader_material("M_WarpPortal", "Portal", {
        "Coords": ue.MaterialExpressionTextureCoordinate,
        "Clock": ue.MaterialExpressionTime,
        "PortalColor": (0.01, 0.74, 1.0),
        "Intensity": 1.0,
        "NoiseMap": "T_PlasmaNoise",
    }, ue.BlendMode.BLEND_ALPHA_COMPOSITE, True)


def build_explosion_core():
    shader_material("M_ExplosionCore", "Explosion", {
        "Coords": ue.MaterialExpressionTextureCoordinate,
        "VolumeTex": "T_BlastVolume",
        "Life": 0.12,
    }, ue.BlendMode.BLEND_ALPHA_COMPOSITE, True)


def build_shockwave_ring():
    shader_material("M_ShockwaveRing", "Pressure", {
        "RingTint": (1., .41, .035), "Gain": 1.,
        "Coords": ue.MaterialExpressionTextureCoordinate,
        "NoiseMap": "T_PlasmaNoise",
        "Life": 0.12,
    }, ADD, True)


def build_shield_hit():
    shader_material("M_ShieldHit", "Shield", {
        "SurfaceNormal": ue.MaterialExpressionPixelNormalWS,
        "ToEye": ue.MaterialExpressionCameraVectorWS,
        "GridTex": "T_HexShield",
        "Collapse": 0.0,
        "ShieldColor": (0.08,0.68,1.0),
        "Contact": (1.0,0.0,0.36),
        "Life": 0.15,
    }, ADD)


def build_shield_skin():
    shader_material("M_ShieldSkin", "ShieldSkin", {
        "LocalPoint": ue.MaterialExpressionLocalPosition,
        "LocalNormal": ue.MaterialExpressionPreSkinnedNormal,
        "HalfSize": ue.MaterialExpressionPreSkinnedLocalBounds,
        "WorldNormal": ue.MaterialExpressionVertexNormalWS,
        "ToEye": ue.MaterialExpressionCameraVectorWS,
        "Clock": ue.MaterialExpressionTime,
        "GridTex": "T_HexShield",
        "SkinHit": (0., 0., 0.), "SkinHue": (0., 0., 0.),
    }, ue.BlendMode.BLEND_ALPHA_COMPOSITE, inflate=36.)


def build_fleet_hull():
    """Light UV-free hulls with the same dynamic lights as painted ships."""
    mat = make_material("M_FleetHull", OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property("tangent_space_normal", False)
    f3 = ue.CustomMaterialOutputType.CMOT_FLOAT3
    f1 = ue.CustomMaterialOutputType.CMOT_FLOAT1
    node = custom_expression(mat, "M_FleetHull", "Hull", {
        "LocalPoint": ue.MaterialExpressionLocalPosition,
        "LocalNormal": ue.MaterialExpressionPreSkinnedNormal,
        "HalfSize": ue.MaterialExpressionPreSkinnedLocalBounds,
        "Clock": ue.MaterialExpressionTime,
        "Paint": (.69, .74, .82),
        "Finish": (.34, .34, 0.),
        "PanelType": 0.0,
        "Station": (0., 0., 0.),
        "ToEye": ue.MaterialExpressionCameraVectorWS,
        "WorldNormal": ue.MaterialExpressionVertexNormalWS,
        "RimTint": None, "ShipState": (0., 0., 0.), **SCARS,
        "PaintMap": "T_Hull_Panel_Color",
        "DetailMap": "T_Hull_Panel_Normal",
        "FinishMap": "T_Hull_Panel_Roughness",
        "LampMap": "T_Hull_Vent_Lights",
    }, {"HullNormal": f3, "HullGlow": f3, "HullMetal": f1, "HullRough": f1})
    normal = expr(mat, ue.MaterialExpressionTransform, -120, 310)
    normal.set_editor_property("transform_source_type", ue.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    normal.set_editor_property("transform_type", ue.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    if not MEL.connect_material_expressions(node, "HullNormal", normal, ""):
        raise RuntimeError("Failed to connect local hull normals")
    for result, pin, dest in (
        (node, "", ue.MaterialProperty.MP_BASE_COLOR),
        (node, "HullGlow", ue.MaterialProperty.MP_EMISSIVE_COLOR),
        (node, "HullMetal", ue.MaterialProperty.MP_METALLIC),
        (node, "HullRough", ue.MaterialProperty.MP_ROUGHNESS),
        (normal, "", ue.MaterialProperty.MP_NORMAL),
    ):
        if not MEL.connect_material_property(result, pin, dest):
            raise RuntimeError(f"Failed to connect hull output {pin}")
    finalize(mat)
    build_fleet_finishes(mat)


def build_fleet_finishes(parent):
    sys.path.insert(0, str(SHADERS.parent.parent))
    from fleet.model import FINISHES

    dest = f"{DEST}/Hull"
    ASSETS.make_directory(dest)
    for name, finish in FINISHES.items():
        kind = 0
        if name in ("Graphite", "Titanium", "Sable", "Brass"):
            kind = 1
        if name in ("Carapace", "Vermilion", "Wine", "Tendon", "Indigo", "Gold"):
            kind = 2
        if name in ("Ice", "Flame", "Visor", "Ocellus", "Pearl", "Spring", "Violet", "Prism", "Lilac"):
            kind = 3

        label = f"MI_{name}"
        path = f"{dest}/{label}"
        if ASSETS.does_asset_exist(path):
            instance = ASSETS.load_asset(path)
        else:
            instance = TOOLS.create_asset(label, dest, ue.MaterialInstanceConstant,
                                          ue.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(instance, parent)
        MEL.set_material_instance_vector_parameter_value(instance, "Paint", ue.LinearColor(*finish.linear, 1))
        MEL.set_material_instance_vector_parameter_value(
            instance, "Finish", ue.LinearColor(finish.metal, finish.rough, finish.glow, 1))
        MEL.set_material_instance_scalar_parameter_value(instance, "PanelType", float(kind))
        family = ("Panel", "Vent", "Scale", "Panel")[kind]
        for param, channel in (("PaintMap", "Color"), ("DetailMap", "Normal"),
                               ("FinishMap", "Roughness"), ("LampMap", "Lights")):
            texture = "T_Hull_Vent_Lights" if family == "Panel" and channel == "Lights" else f"T_Hull_{family}_{channel}"
            MEL.set_material_instance_texture_parameter_value(instance, param, load_tex(texture))
        MEL.update_material_instance(instance)
        if not ASSETS.save_loaded_asset(instance, only_if_is_dirty=False):
            raise RuntimeError(f"Unable to save hull finish {path}")
    ue.log(f"Saved {len(FINISHES)} fleet finishes")


def build_capital_hull_master():
    """Macro PBR + seamless tiled hard-surface detail normal/roughness shader for capitals."""
    mat = make_material("M_CapitalHull_Master", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -1100, 0)

    detail_nrm_tex = load_tex("T_HullDetail_Normal")
    detail_rgh_tex = load_tex("T_HullDetail_Roughness")

    tiling = scalar_param(mat, "DetailTiling", 14.0, -1100, 180)
    nrm_strength = scalar_param(mat, "DetailNormalStrength", 0.80, -720, 420)
    rgh_strength = scalar_param(mat, "DetailRoughnessStrength", 0.25, -720, 560)
    emi_boost = scalar_param(mat, "EmissiveBoost", 0.0, -240, 620)

    uv_detail = expr(mat, ue.MaterialExpressionMultiply, -880, 120)
    connect(uv, "", uv_detail, "A")
    connect(tiling, "", uv_detail, "B")

    s_col = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, -340)
    s_col.set_editor_property("parameter_name", "MacroBaseColor")
    s_col.set_editor_property("texture", load_tex("T_Hull_Panel_Color"))
    connect(uv, "", s_col, "UVs")

    s_orm = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, -80)
    s_orm.set_editor_property("parameter_name", "MacroORM")
    s_orm.set_editor_property("texture", detail_rgh_tex)
    s_orm.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(uv, "", s_orm, "UVs")
    MEL.connect_material_property(s_orm, "R", ue.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.connect_material_property(s_orm, "B", ue.MaterialProperty.MP_METALLIC)

    s_drgh = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, 440)
    s_drgh.set_editor_property("parameter_name", "DetailRoughness")
    s_drgh.set_editor_property("texture", detail_rgh_tex)
    s_drgh.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(uv_detail, "", s_drgh, "UVs")

    drgh_shift = expr(mat, ue.MaterialExpressionSubtract, -380, 440)
    connect(s_drgh, "R", drgh_shift, "A")
    connect(const1(mat, 0.5, -560, 560), "", drgh_shift, "B")
    drgh_scaled = expr(mat, ue.MaterialExpressionMultiply, -200, 440)
    connect(drgh_shift, "", drgh_scaled, "A")
    connect(rgh_strength, "", drgh_scaled, "B")
    rgh_add = expr(mat, ue.MaterialExpressionAdd, -20, 120)
    connect(s_orm, "G", rgh_add, "A")
    connect(drgh_scaled, "", rgh_add, "B")
    rgh_sat = expr(mat, ue.MaterialExpressionSaturate, 160, 120)
    connect(rgh_add, "", rgh_sat, "")

    s_mnrm = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, 160)
    s_mnrm.set_editor_property("parameter_name", "MacroNormal")
    s_mnrm.set_editor_property("texture", detail_nrm_tex)
    s_mnrm.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    connect(uv, "", s_mnrm, "UVs")

    s_dnrm = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, 300)
    s_dnrm.set_editor_property("parameter_name", "DetailNormal")
    s_dnrm.set_editor_property("texture", detail_nrm_tex)
    s_dnrm.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    connect(uv_detail, "", s_dnrm, "UVs")

    dnrm_xy = expr(mat, ue.MaterialExpressionMultiply, -340, 300)
    connect(s_dnrm, "RGB", dnrm_xy, "A")
    connect(const3(mat, 1.0, 1.0, 0.0, -520, 360), "", dnrm_xy, "B")
    dnrm_str = expr(mat, ue.MaterialExpressionMultiply, -160, 300)
    connect(dnrm_xy, "", dnrm_str, "A")
    connect(nrm_strength, "", dnrm_str, "B")
    nrm_sum = expr(mat, ue.MaterialExpressionAdd, 20, 240)
    connect(s_mnrm, "RGB", nrm_sum, "A")
    connect(dnrm_str, "", nrm_sum, "B")
    nrm_out = expr(mat, ue.MaterialExpressionNormalize, 200, 240)
    connect(nrm_sum, "", nrm_out, "")
    MEL.connect_material_property(nrm_out, "", ue.MaterialProperty.MP_NORMAL)

    s_windows = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, -620)
    s_windows.set_editor_property("parameter_name", "MacroEmissive")
    s_windows.set_editor_property("texture", load_tex("T_Hull_Panel_Color"))
    connect(uv, "", s_windows, "UVs")
    windows = scalar_param(mat, "HasEmissive", 0.0, -340, -600)
    surface = custom_expression(mat, "M_CapitalHull_Master", "Capital", {
        "Windows": [s_windows, "RGB"], "HasWindows": [windows, ""],
        "Albedo": [s_col, "RGB"], "Rough": [rgh_sat, ""], "Metal": [s_orm, "B"],
        "Boost": [emi_boost, ""], "ToEye": ue.MaterialExpressionCameraVectorWS,
        "WorldNormal": ue.MaterialExpressionPixelNormalWS,
        "LocalPoint": ue.MaterialExpressionLocalPosition,
        "HalfSize": ue.MaterialExpressionPreSkinnedLocalBounds,
        "Clock": ue.MaterialExpressionTime, "ShipState": (0., 0., 0.), "RimTint": None, **SCARS,
    }, {"Glow": ue.CustomMaterialOutputType.CMOT_FLOAT3, "Wear": ue.CustomMaterialOutputType.CMOT_FLOAT1})
    for pin, dest in (("", ue.MaterialProperty.MP_BASE_COLOR), ("Glow", ue.MaterialProperty.MP_EMISSIVE_COLOR),
                      ("Wear", ue.MaterialProperty.MP_ROUGHNESS)):
        if not MEL.connect_material_property(surface, pin, dest):
            raise RuntimeError(f"Failed to connect capital output {pin}")
    finalize(mat)


def build_wreck_hull():
    """Masked half of a painted hull. The game copies the ship's own maps in when it breaks."""
    mat = make_material("M_WreckHull", ue.BlendMode.BLEND_MASKED, ue.MaterialShadingModel.MSM_DEFAULT_LIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -1100, 0)
    maps = {}
    for row, (name, texture, kind) in enumerate((
            ("MacroBaseColor", "T_Hull_Panel_Color", None),
            ("MacroORM", "T_HullDetail_Roughness", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
            ("MacroNormal", "T_HullDetail_Normal", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL))):
        node = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -800, -300 + 260*row)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("texture", load_tex(texture))
        if kind is not None:
            node.set_editor_property("sampler_type", kind)
        connect(uv, "", node, "UVs")
        maps[name] = node
    node = custom_expression(mat, "M_WreckHull", "Wreck", {
        "Albedo": [maps["MacroBaseColor"], "RGB"],
        "LocalPoint": ue.MaterialExpressionLocalPosition,
        "HalfSize": ue.MaterialExpressionPreSkinnedLocalBounds,
        "Clock": ue.MaterialExpressionTime,
        "Cut": 0.0, "Side": 1.0, "Dissolve": 0.0, "Cooling": 0.0,
        "NoiseMap": "T_PlasmaNoise",
    }, {"Glow": ue.CustomMaterialOutputType.CMOT_FLOAT3, "Mask": ue.CustomMaterialOutputType.CMOT_FLOAT1})
    for source, pin, dest in ((node, "", ue.MaterialProperty.MP_BASE_COLOR), (node, "Glow", ue.MaterialProperty.MP_EMISSIVE_COLOR),
                              (node, "Mask", ue.MaterialProperty.MP_OPACITY_MASK),
                              (maps["MacroORM"], "G", ue.MaterialProperty.MP_ROUGHNESS),
                              (maps["MacroORM"], "B", ue.MaterialProperty.MP_METALLIC),
                              (maps["MacroNormal"], "RGB", ue.MaterialProperty.MP_NORMAL)):
        if not MEL.connect_material_property(source, pin, dest):
            raise RuntimeError(f"Failed to connect wreck output {pin}")
    finalize(mat)


def main():
    if os.environ.get("SF_REFRESH_SHADERS"):
        refresh_shaders()
        return
    authors = (
        build_space_backdrop,
        build_sirius_prime,
        build_planet_clouds,
        build_saturn_rings,
        build_moon,
        build_asteroid,
        build_star_point,
        build_planet_atmosphere,
        build_nebula_cloud,
        build_star_corona,
        build_plasma_bolt,
        build_energy_orb,
        build_engine_plume,
        build_missile,
        build_range_beacon,
        build_pickup,
        build_warp_portal,
        build_explosion_core,
        build_shockwave_ring,
        build_shield_hit,
        build_shield_skin,
        build_fleet_hull,
        build_capital_hull_master,
        build_wreck_hull,
    )
    selected = set(filter(None, os.environ.get("SF_MATERIALS", "").split(",")))
    available = {fn.__name__.removeprefix("build_") for fn in authors}
    if selected - available:
        raise ValueError(f"Unknown materials {selected - available}")
    for fn in authors:
        if not selected or fn.__name__.removeprefix("build_") in selected:
            fn()
    ue.log(f"Built {len(selected or available)} SpaceFighter materials")


if __name__ == "__main__":
    main()
