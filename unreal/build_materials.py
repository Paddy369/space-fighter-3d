"""Author 17 cinematic UE 5.9 materials under /Game/Materials/ for Space Fighter 3D."""

import os
from pathlib import Path

import unreal as ue

MEL = ue.MaterialEditingLibrary
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
DEST = "/Game/Materials"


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


def const2(mat, r, g, x, y):
    c = expr(mat, ue.MaterialExpressionConstant2Vector, x, y)
    c.set_editor_property("r", float(r))
    c.set_editor_property("g", float(g))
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


def radial_dist(mat, x, y):
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, x, y)
    sub = expr(mat, ue.MaterialExpressionSubtract, x + 180, y)
    connect(uv, "", sub, "A")
    connect(const2(mat, 0.5, 0.5, x, y + 100), "", sub, "B")
    dot = expr(mat, ue.MaterialExpressionDotProduct, x + 360, y)
    connect(sub, "", dot, "A")
    connect(sub, "", dot, "B")
    dist = expr(mat, ue.MaterialExpressionSquareRoot, x + 520, y)
    connect(dot, "", dist, "")
    return uv, dist


SHADERS = Path(__file__).with_name("shaders")
OPAQUE = ue.BlendMode.BLEND_OPAQUE
BLEND = ue.BlendMode.BLEND_TRANSLUCENT
ADD = ue.BlendMode.BLEND_ADDITIVE


def shader_material(name, shader, inputs, blend=OPAQUE, two_sided=False):
    """Embed the HLSL in a regular material asset. No run-time source file dependency."""
    mat = make_material(name, blend, two_sided=two_sided)
    if name == "M_StarPoint":
        mat.set_editor_property("used_with_instanced_static_meshes", True)
    node = expr(mat, ue.MaterialExpressionCustom, -400, 0)
    node.set_editor_property("description", shader)
    code = (SHADERS / f"{shader}.ush").read_text(encoding="utf-8")
    if '#include "Orbit.ush"' in code:
        code = code.replace('#include "Orbit.ush"', (SHADERS / "Orbit.ush").read_text(encoding="utf-8"))
    node.set_editor_property("code", code)
    node.set_editor_property("output_type", ue.CustomMaterialOutputType.CMOT_FLOAT4)

    custom_inputs = []
    for key in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", key)
        custom_inputs.append(pin)
    node.set_editor_property("inputs", custom_inputs)

    for i, (key, value) in enumerate(inputs.items()):
        x, y = -900, i*200
        if isinstance(value, tuple):
            source = vec_param(mat, key, *value, x, y)
        elif isinstance(value, (int, float)):
            source = scalar_param(mat, key, value, x, y)
        elif isinstance(value, str):
            source = expr(mat, ue.MaterialExpressionTextureObjectParameter, x, y)
            source.set_editor_property("texture", load_tex(value))
            source.set_editor_property("parameter_name", key)
            if value.endswith("_Normal"):
                sampler = ue.MaterialSamplerType.SAMPLERTYPE_NORMAL
            elif value.endswith(("_Clouds", "_Night")) or value in ("T_HexShield", "T_PlasmaNoise"):
                sampler = ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
            else:
                sampler = ue.MaterialSamplerType.SAMPLERTYPE_COLOR
            source.set_editor_property("sampler_type", sampler)
        else:
            source = expr(mat, value, x, y)
            if value == ue.MaterialExpressionSubtract:
                connect(expr(mat, ue.MaterialExpressionWorldPosition, x-400, y), "", source, "A")
                connect(expr(mat, ue.MaterialExpressionObjectPositionWS, x-400, y+150), "", source, "B")
        if not MEL.connect_material_expressions(source, "", node, key):
            raise RuntimeError(f"Unable to connect {key} in {name}")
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


def build_plasma_bolt():
    # Flashy arcade-cinema plasma bolt: white-hot incandescent core + saturated chromatic HDR aura + scrolling energy!
    mat = make_material("M_PlasmaBolt", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -900, 0)
    panner = expr(mat, ue.MaterialExpressionPanner, -700, -120)
    panner.set_editor_property("speed_x", 0.4)
    panner.set_editor_property("speed_y", 3.6)
    connect(uv, "", panner, "Coordinate")

    noise_tex = load_tex("T_PlasmaNoise")
    s_noise = expr(mat, ue.MaterialExpressionTextureSample, -500, -120)
    s_noise.set_editor_property("texture", noise_tex)
    s_noise.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(panner, "", s_noise, "UVs")

    col = vec_param(mat, "BoltColor", 0.14, 0.96, 1.0, -500, 160)
    intensity = scalar_param(mat, "Intensity", 3.6, -240, 320)

    # Center-facing core mask via inverted Fresnel
    fres = expr(mat, ue.MaterialExpressionFresnel, -500, 340)
    connect(const1(mat, 2.2, -700, 360), "", fres, "ExponentIn")
    center = expr(mat, ue.MaterialExpressionOneMinus, -300, 340)
    connect(fres, "", center, "")
    hot_mask = expr(mat, ue.MaterialExpressionPower, -120, 340)
    connect(center, "", hot_mask, "Base")
    connect(const1(mat, 4.2, -300, 460), "", hot_mask, "Exp")

    # Preserve rich saturated neon BoltColor with just a crisp subtle white filament inside
    core_col = expr(mat, ue.MaterialExpressionLinearInterpolate, 60, 140)
    connect(col, "", core_col, "A")
    connect(const3(mat, 1.0, 1.0, 1.0, -160, 200), "", core_col, "B")
    hot_s = expr(mat, ue.MaterialExpressionMultiply, 20, 260)
    connect(hot_mask, "", hot_s, "A")
    connect(const1(mat, 0.25, -140, 280), "", hot_s, "B")
    connect(hot_s, "", core_col, "Alpha")

    # Modulate energy with scrolling plasma noise (0.72 .. 1.38)
    n_mod = expr(mat, ue.MaterialExpressionAdd, -240, -120)
    connect(const1(mat, 0.72, -440, -240), "", n_mod, "A")
    n_amp = expr(mat, ue.MaterialExpressionMultiply, -320, -40)
    connect(s_noise, "G", n_amp, "A")
    connect(const1(mat, 0.66, -480, 40), "", n_amp, "B")
    connect(n_amp, "", n_mod, "B")

    falloff = expr(mat, ue.MaterialExpressionAdd, 60, 320)
    connect(center, "", falloff, "A")
    connect(const1(mat, 0.28, -120, 240), "", falloff, "B")

    m1 = expr(mat, ue.MaterialExpressionMultiply, 260, 140)
    connect(core_col, "", m1, "A")
    connect(falloff, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 420, 60)
    connect(m1, "", m2, "A")
    connect(n_mod, "", m2, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 580, 100)
    connect(m2, "", hdr, "A")
    connect(intensity, "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_energy_orb():
    # Dual-scrolling crackling plasma orb for seekers & powerup cores.
    mat = make_material("M_EnergyOrb", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -980, 0)
    noise_tex = load_tex("T_PlasmaNoise")

    p1 = expr(mat, ue.MaterialExpressionPanner, -760, -140)
    p1.set_editor_property("speed_x", 0.55)
    p1.set_editor_property("speed_y", 0.35)
    connect(uv, "", p1, "Coordinate")
    s1 = expr(mat, ue.MaterialExpressionTextureSample, -540, -140)
    s1.set_editor_property("texture", noise_tex)
    s1.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(p1, "", s1, "UVs")

    p2 = expr(mat, ue.MaterialExpressionPanner, -760, 120)
    p2.set_editor_property("speed_x", -0.42)
    p2.set_editor_property("speed_y", 0.62)
    connect(uv, "", p2, "Coordinate")
    s2 = expr(mat, ue.MaterialExpressionTextureSample, -540, 120)
    s2.set_editor_property("texture", noise_tex)
    s2.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(p2, "", s2, "UVs")

    arcs = expr(mat, ue.MaterialExpressionMultiply, -280, -20)
    connect(s1, "G", arcs, "A")
    connect(s2, "G", arcs, "B")
    arc_boost = expr(mat, ue.MaterialExpressionAdd, -100, -20)
    connect(const1(mat, 0.45, -280, -120), "", arc_boost, "A")
    a_mul = expr(mat, ue.MaterialExpressionMultiply, -280, 120)
    connect(arcs, "", a_mul, "A")
    connect(const1(mat, 2.2, -460, 240), "", a_mul, "B")
    connect(a_mul, "", arc_boost, "B")

    fres = expr(mat, ue.MaterialExpressionFresnel, -540, 360)
    connect(const1(mat, 2.0, -720, 380), "", fres, "ExponentIn")
    inv_f = expr(mat, ue.MaterialExpressionOneMinus, -320, 360)
    connect(fres, "", inv_f, "")
    hot = expr(mat, ue.MaterialExpressionPower, -120, 360)
    connect(inv_f, "", hot, "Base")
    connect(const1(mat, 2.4, -300, 480), "", hot, "Exp")

    col = vec_param(mat, "OrbColor", 1.0, 0.25, 0.85, -320, 220)
    intensity = scalar_param(mat, "Intensity", 8.5, 220, 300)

    blended = expr(mat, ue.MaterialExpressionLinearInterpolate, 80, 180)
    connect(col, "", blended, "A")
    connect(const3(mat, 1.0, 1.0, 1.0, -120, 220), "", blended, "B")
    connect(hot, "", blended, "Alpha")

    m1 = expr(mat, ue.MaterialExpressionMultiply, 280, 80)
    connect(blended, "", m1, "A")
    connect(arc_boost, "", m1, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 460, 120)
    connect(m1, "", hdr, "A")
    connect(intensity, "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_engine_plume():
    # Soft Fresnel-feathered flickering ionized plasma exhaust jet (no hard cone silhouette!).
    mat = make_material("M_EnginePlume", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -920, -40)
    mask = expr(mat, ue.MaterialExpressionComponentMask, -700, -160)
    mask.set_editor_property("r", False)
    mask.set_editor_property("g", True)
    connect(uv, "", mask, "")
    inv = expr(mat, ue.MaterialExpressionOneMinus, -520, -160)
    connect(mask, "", inv, "")
    grad = expr(mat, ue.MaterialExpressionPower, -340, -160)
    connect(inv, "", grad, "Base")
    connect(const1(mat, 1.85, -520, -60), "", grad, "Exp")

    # Soft Fresnel edge feather so the cone looks like pure glowing gas
    fres = expr(mat, ue.MaterialExpressionFresnel, -700, 180)
    connect(const1(mat, 1.6, -880, 200), "", fres, "ExponentIn")
    edge_soft = expr(mat, ue.MaterialExpressionOneMinus, -500, 180)
    connect(fres, "", edge_soft, "")
    edge_pwr = expr(mat, ue.MaterialExpressionPower, -320, 180)
    connect(edge_soft, "", edge_pwr, "Base")
    connect(const1(mat, 1.5, -500, 280), "", edge_pwr, "Exp")

    # Scrolling plasma turbulence flicker
    panner = expr(mat, ue.MaterialExpressionPanner, -700, 0)
    panner.set_editor_property("speed_x", 0.0)
    panner.set_editor_property("speed_y", -3.8)
    connect(uv, "", panner, "Coordinate")
    s_noise = expr(mat, ue.MaterialExpressionTextureSample, -500, 0)
    s_noise.set_editor_property("texture", load_tex("T_PlasmaNoise"))
    s_noise.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(panner, "", s_noise, "UVs")
    flick = expr(mat, ue.MaterialExpressionAdd, -280, 20)
    connect(const1(mat, 0.72, -440, -40), "", flick, "A")
    fl_s = expr(mat, ue.MaterialExpressionMultiply, -340, 80)
    connect(s_noise, "R", fl_s, "A")
    connect(const1(mat, 0.56, -480, 100), "", fl_s, "B")
    connect(fl_s, "", flick, "B")

    # Hot nozzle tip -> vivid FlameColor tail
    core_hot = expr(mat, ue.MaterialExpressionPower, -120, -240)
    connect(grad, "", core_hot, "Base")
    connect(const1(mat, 2.8, -280, -260), "", core_hot, "Exp")
    col = vec_param(mat, "FlameColor", 0.16, 0.96, 1.0, -340, 360)
    c_mix = expr(mat, ue.MaterialExpressionLinearInterpolate, 60, 160)
    connect(col, "", c_mix, "A")
    connect(const3(mat, 1.0, 1.0, 1.0, -140, 240), "", c_mix, "B")
    connect(core_hot, "", c_mix, "Alpha")

    shape = expr(mat, ue.MaterialExpressionMultiply, -80, -20)
    connect(grad, "", shape, "A")
    connect(edge_pwr, "", shape, "B")
    turb = expr(mat, ue.MaterialExpressionMultiply, 80, -20)
    connect(shape, "", turb, "A")
    connect(flick, "", turb, "B")
    mul = expr(mat, ue.MaterialExpressionMultiply, 260, 60)
    connect(c_mix, "", mul, "A")
    connect(turb, "", mul, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 440, 60)
    connect(mul, "", hdr, "A")
    connect(const1(mat, 7.2, 260, 200), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_warp_portal():
    # Swirling turbulent hyperspace vortex portal with crackling plasma arcs + smooth circular falloff.
    mat = make_material("M_WarpPortal", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv, dist = radial_dist(mat, -1100, 0)

    ring_pos = scalar_param(mat, "RingPos", 0.34, -440, 160)
    diff = expr(mat, ue.MaterialExpressionSubtract, -220, 40)
    connect(dist, "", diff, "A")
    connect(ring_pos, "", diff, "B")
    abs_d = expr(mat, ue.MaterialExpressionAbs, -40, 40)
    connect(diff, "", abs_d, "")
    band_mul = expr(mat, ue.MaterialExpressionMultiply, 140, 40)
    connect(abs_d, "", band_mul, "A")
    connect(const1(mat, 16.0, -40, 160), "", band_mul, "B")
    sat = expr(mat, ue.MaterialExpressionSaturate, 320, 40)
    connect(band_mul, "", sat, "")
    ring_raw = expr(mat, ue.MaterialExpressionOneMinus, 500, 40)
    connect(sat, "", ring_raw, "")
    ring = expr(mat, ue.MaterialExpressionPower, 660, 40)
    connect(ring_raw, "", ring, "Base")
    connect(const1(mat, 1.5, 480, 160), "", ring, "Exp")

    # Rotating energy texture overlay for swirling arcs
    rot = expr(mat, ue.MaterialExpressionRotator, -820, -240)
    rot.set_editor_property("speed", 1.8)
    connect(uv, "", rot, "Coordinate")
    s_noise = expr(mat, ue.MaterialExpressionTextureSample, -580, -240)
    s_noise.set_editor_property("texture", load_tex("T_PlasmaNoise"))
    s_noise.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(rot, "", s_noise, "UVs")

    vortex = expr(mat, ue.MaterialExpressionAdd, -280, -240)
    connect(const1(mat, 0.52, -460, -340), "", vortex, "A")
    v_s = expr(mat, ue.MaterialExpressionMultiply, -340, -140)
    connect(s_noise, "G", v_s, "A")
    connect(const1(mat, 1.15, -520, -100), "", v_s, "B")
    connect(v_s, "", vortex, "B")

    # Soft inner vortex glow modulated by swirling energy
    inner_m = expr(mat, ue.MaterialExpressionMultiply, -200, -120)
    connect(dist, "", inner_m, "A")
    connect(const1(mat, 2.3, -380, -60), "", inner_m, "B")
    inner_sat = expr(mat, ue.MaterialExpressionSaturate, -20, -120)
    connect(inner_m, "", inner_sat, "")
    inner = expr(mat, ue.MaterialExpressionOneMinus, 160, -120)
    connect(inner_sat, "", inner, "")
    inner_soft = expr(mat, ue.MaterialExpressionMultiply, 340, -120)
    connect(inner, "", inner_soft, "A")
    connect(const1(mat, 0.28, 160, -20), "", inner_soft, "B")

    shape = expr(mat, ue.MaterialExpressionAdd, 820, -40)
    connect(ring, "", shape, "A")
    connect(inner_soft, "", shape, "B")

    # Outer circular fade: saturate((0.49 - dist) * 12.0)
    edge_sub = expr(mat, ue.MaterialExpressionSubtract, 200, 280)
    connect(const1(mat, 0.49, 0, 280), "", edge_sub, "A")
    connect(dist, "", edge_sub, "B")
    edge_mul = expr(mat, ue.MaterialExpressionMultiply, 380, 280)
    connect(edge_sub, "", edge_mul, "A")
    connect(const1(mat, 12.0, 200, 380), "", edge_mul, "B")
    edge_mask = expr(mat, ue.MaterialExpressionSaturate, 560, 280)
    connect(edge_mul, "", edge_mask, "")

    masked = expr(mat, ue.MaterialExpressionMultiply, 980, 40)
    connect(shape, "", masked, "A")
    connect(edge_mask, "", masked, "B")
    swirled = expr(mat, ue.MaterialExpressionMultiply, 1120, -20)
    connect(masked, "", swirled, "A")
    connect(vortex, "", swirled, "B")

    col = vec_param(mat, "PortalColor", 0.22, 0.94, 1.0, 820, 200)
    intensity = scalar_param(mat, "Intensity", 1.0, 820, 340)
    ci = expr(mat, ue.MaterialExpressionMultiply, 1000, 240)
    connect(col, "", ci, "A")
    connect(intensity, "", ci, "B")

    out = expr(mat, ue.MaterialExpressionMultiply, 1260, 100)
    connect(swirled, "", out, "A")
    connect(ci, "", out, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 1420, 100)
    connect(out, "", hdr, "A")
    connect(const1(mat, 4.8, 1260, 240), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_explosion_core():
    # Animated turbulent black-body fireball (white-gold core -> fiery orange -> crimson embers).
    mat = make_material("M_ExplosionCore", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -940, -100)
    panner = expr(mat, ue.MaterialExpressionPanner, -740, -100)
    panner.set_editor_property("speed_x", 0.6)
    panner.set_editor_property("speed_y", -0.8)
    connect(uv, "", panner, "Coordinate")
    s_noise = expr(mat, ue.MaterialExpressionTextureSample, -540, -100)
    s_noise.set_editor_property("texture", load_tex("T_PlasmaNoise"))
    s_noise.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(panner, "", s_noise, "UVs")

    fres = expr(mat, ue.MaterialExpressionFresnel, -540, 180)
    connect(const1(mat, 2.2, -720, 200), "", fres, "ExponentIn")
    inv = expr(mat, ue.MaterialExpressionOneMinus, -340, 180)
    connect(fres, "", inv, "")
    falloff = expr(mat, ue.MaterialExpressionPower, -160, 180)
    connect(inv, "", falloff, "Base")
    connect(const1(mat, 1.9, -340, 300), "", falloff, "Exp")

    turb = expr(mat, ue.MaterialExpressionMultiply, -180, -40)
    connect(s_noise, "R", turb, "A")
    connect(falloff, "", turb, "B")

    # Crimson outer -> fiery orange -> incandescent white-gold core
    l1 = expr(mat, ue.MaterialExpressionLinearInterpolate, 20, -120)
    connect(const3(mat, 0.92, 0.08, 0.01, -200, -240), "", l1, "A")
    connect(const3(mat, 1.0, 0.56, 0.08, -200, -120), "", l1, "B")
    connect(turb, "", l1, "Alpha")

    hot = expr(mat, ue.MaterialExpressionPower, 20, 140)
    connect(turb, "", hot, "Base")
    connect(const1(mat, 2.2, -160, 260), "", hot, "Exp")
    l2 = expr(mat, ue.MaterialExpressionLinearInterpolate, 220, -40)
    connect(l1, "", l2, "A")
    connect(const3(mat, 1.0, 0.96, 0.72, 20, -240), "", l2, "B")
    connect(hot, "", l2, "Alpha")

    intensity = scalar_param(mat, "Intensity", 1.0, 220, 220)
    m1 = expr(mat, ue.MaterialExpressionMultiply, 400, 40)
    connect(l2, "", m1, "A")
    connect(falloff, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 560, 60)
    connect(m1, "", m2, "A")
    connect(intensity, "", m2, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 720, 60)
    connect(m2, "", hdr, "A")
    connect(const1(mat, 4.2, 560, 200), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_shockwave_ring():
    # Expanding blast-wave ring with fiery turbulent streaks for explosions & rocket impacts.
    mat = make_material("M_ShockwaveRing", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv, dist = radial_dist(mat, -1080, 0)
    ring_pos = scalar_param(mat, "RingPos", 0.34, -440, 140)
    diff = expr(mat, ue.MaterialExpressionSubtract, -220, 40)
    connect(dist, "", diff, "A")
    connect(ring_pos, "", diff, "B")
    abs_d = expr(mat, ue.MaterialExpressionAbs, -40, 40)
    connect(diff, "", abs_d, "")
    band = expr(mat, ue.MaterialExpressionMultiply, 140, 40)
    connect(abs_d, "", band, "A")
    connect(const1(mat, 18.0, -40, 160), "", band, "B")
    sat = expr(mat, ue.MaterialExpressionSaturate, 320, 40)
    connect(band, "", sat, "")
    ring = expr(mat, ue.MaterialExpressionOneMinus, 500, 40)
    connect(sat, "", ring, "")
    ring_p = expr(mat, ue.MaterialExpressionPower, 660, 40)
    connect(ring, "", ring_p, "Base")
    connect(const1(mat, 2.0, 480, 160), "", ring_p, "Exp")

    panner = expr(mat, ue.MaterialExpressionPanner, -740, -220)
    panner.set_editor_property("speed_x", 0.8)
    panner.set_editor_property("speed_y", 0.4)
    connect(uv, "", panner, "Coordinate")
    sn = expr(mat, ue.MaterialExpressionTextureSample, -520, -220)
    sn.set_editor_property("texture", load_tex("T_PlasmaNoise"))
    sn.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(panner, "", sn, "UVs")
    n_mod = expr(mat, ue.MaterialExpressionAdd, -240, -220)
    connect(const1(mat, 0.55, -420, -320), "", n_mod, "A")
    n_mul = expr(mat, ue.MaterialExpressionMultiply, -300, -140)
    connect(sn, "G", n_mul, "A")
    connect(const1(mat, 0.90, -460, -100), "", n_mul, "B")
    connect(n_mul, "", n_mod, "B")

    col = vec_param(mat, "RingColor", 1.0, 0.62, 0.22, 500, 280)
    intensity = scalar_param(mat, "Intensity", 1.0, 500, 420)
    m1 = expr(mat, ue.MaterialExpressionMultiply, 820, 40)
    connect(ring_p, "", m1, "A")
    connect(n_mod, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 960, 140)
    connect(m1, "", m2, "A")
    connect(col, "", m2, "B")
    m3 = expr(mat, ue.MaterialExpressionMultiply, 1100, 180)
    connect(m2, "", m3, "A")
    connect(intensity, "", m3, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 1240, 180)
    connect(m3, "", hdr, "A")
    connect(const1(mat, 3.6, 1100, 320), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_shield_hit():
    # Animated hexagonal honeycomb energy barrier grid + bright Fresnel rim!
    mat = make_material("M_ShieldHit", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -900, 0)
    tiled = expr(mat, ue.MaterialExpressionMultiply, -720, 0)
    connect(uv, "", tiled, "A")
    connect(const1(mat, 2.2, -900, 120), "", tiled, "B")
    panner = expr(mat, ue.MaterialExpressionPanner, -540, 0)
    panner.set_editor_property("speed_x", 0.14)
    panner.set_editor_property("speed_y", 0.08)
    connect(tiled, "", panner, "Coordinate")

    s_hex = expr(mat, ue.MaterialExpressionTextureSample, -340, 0)
    s_hex.set_editor_property("texture", load_tex("T_HexShield"))
    s_hex.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(panner, "", s_hex, "UVs")

    # Combine crisp hex lines (R) + soft hex glow (G) + ambient energy rim
    hex_mix = expr(mat, ue.MaterialExpressionAdd, -100, 0)
    connect(s_hex, "R", hex_mix, "A")
    h_glow = expr(mat, ue.MaterialExpressionMultiply, -180, 120)
    connect(s_hex, "G", h_glow, "A")
    connect(const1(mat, 0.45, -340, 200), "", h_glow, "B")
    connect(h_glow, "", hex_mix, "B")
    pattern = expr(mat, ue.MaterialExpressionAdd, 80, 0)
    connect(hex_mix, "", pattern, "A")
    connect(const1(mat, 0.25, -100, 220), "", pattern, "B")

    fres = expr(mat, ue.MaterialExpressionFresnel, -340, 320)
    connect(const1(mat, 2.2, -520, 340), "", fres, "ExponentIn")
    rim_boost = expr(mat, ue.MaterialExpressionAdd, -100, 320)
    connect(fres, "", rim_boost, "A")
    connect(const1(mat, 0.20, -280, 420), "", rim_boost, "B")

    col = vec_param(mat, "ShieldColor", 0.18, 0.90, 1.0, 60, 240)
    intensity = scalar_param(mat, "Intensity", 1.0, 60, 380)

    mask = expr(mat, ue.MaterialExpressionMultiply, 240, 120)
    connect(pattern, "", mask, "A")
    connect(rim_boost, "", mask, "B")
    m1 = expr(mat, ue.MaterialExpressionMultiply, 400, 180)
    connect(mask, "", m1, "A")
    connect(col, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 560, 220)
    connect(m1, "", m2, "A")
    connect(intensity, "", m2, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 720, 220)
    connect(m2, "", hdr, "A")
    connect(const1(mat, 7.0, 560, 360), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_capital_hull_master():
    """Macro PBR + seamless tiled hard-surface detail normal/roughness shader for capitals."""
    mat = make_material("M_CapitalHull_Master", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -1100, 0)

    detail_nrm_tex = load_tex("T_HullDetail_Normal")
    detail_rgh_tex = load_tex("T_HullDetail_Roughness")

    tiling = scalar_param(mat, "DetailTiling", 14.0, -1100, 180)
    nrm_strength = scalar_param(mat, "DetailNormalStrength", 0.65, -720, 420)
    rgh_strength = scalar_param(mat, "DetailRoughnessStrength", 0.25, -720, 560)
    emi_boost = scalar_param(mat, "EmissiveBoost", 0.0, -240, 620)

    uv_detail = expr(mat, ue.MaterialExpressionMultiply, -880, 120)
    connect(uv, "", uv_detail, "A")
    connect(tiling, "", uv_detail, "B")

    s_col = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, -340)
    s_col.set_editor_property("parameter_name", "MacroBaseColor")
    s_col.set_editor_property("texture", detail_rgh_tex)
    connect(uv, "", s_col, "UVs")
    MEL.connect_material_property(s_col, "RGB", ue.MaterialProperty.MP_BASE_COLOR)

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
    MEL.connect_material_property(rgh_sat, "", ue.MaterialProperty.MP_ROUGHNESS)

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

    emi = expr(mat, ue.MaterialExpressionMultiply, -20, 560)
    connect(s_col, "RGB", emi, "A")
    connect(emi_boost, "", emi, "B")
    MEL.connect_material_property(emi, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def main():
    authors = (
        build_space_backdrop,
        build_sirius_prime,
        build_planet_clouds,
        build_saturn_rings,
        build_moon,
        build_star_point,
        build_planet_atmosphere,
        build_nebula_cloud,
        build_star_corona,
        build_plasma_bolt,
        build_energy_orb,
        build_engine_plume,
        build_warp_portal,
        build_explosion_core,
        build_shockwave_ring,
        build_shield_hit,
        build_capital_hull_master,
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
