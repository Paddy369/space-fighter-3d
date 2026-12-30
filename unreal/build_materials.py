"""Author 11 procedural/textured UE 5.9 materials under /Game/Materials/ for Space Fighter 3D."""

import unreal as ue

MEL = ue.MaterialEditingLibrary
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
DEST = "/Game/Materials"


def make_material(name, blend_mode=ue.BlendMode.BLEND_OPAQUE, shading_model=ue.MaterialShadingModel.MSM_UNLIT, two_sided=False):
    path = f"{DEST}/{name}"
    if ASSETS.does_asset_exist(path):
        ASSETS.delete_asset(path)
    factory = ue.MaterialFactoryNew()
    mat = TOOLS.create_asset(name, DEST, ue.Material, factory)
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


def local_unit_dir(mat, x, y):
    wpos = expr(mat, ue.MaterialExpressionWorldPosition, x, y - 60)
    opos = expr(mat, ue.MaterialExpressionObjectPositionWS, x, y + 60)
    rel = expr(mat, ue.MaterialExpressionSubtract, x + 220, y)
    connect(wpos, "", rel, "A")
    connect(opos, "", rel, "B")
    norm = expr(mat, ue.MaterialExpressionNormalize, x + 400, y)
    connect(rel, "", norm, "")
    return norm


def nebula_layer(mat, dir_node, scale, levels, exp_val, rgb, x, y):
    noise = expr(mat, ue.MaterialExpressionNoise, x, y)
    noise.set_editor_property("scale", float(scale))
    noise.set_editor_property("levels", int(levels))
    noise.set_editor_property("quality", 1)
    connect(dir_node, "", noise, "Position")

    sat = expr(mat, ue.MaterialExpressionSaturate, x + 200, y)
    connect(noise, "", sat, "")

    pwr = expr(mat, ue.MaterialExpressionPower, x + 360, y)
    connect(sat, "", pwr, "Base")
    connect(const1(mat, exp_val, x + 200, y + 100), "", pwr, "Exp")

    mul = expr(mat, ue.MaterialExpressionMultiply, x + 540, y)
    connect(pwr, "", mul, "A")
    connect(const3(mat, rgb[0], rgb[1], rgb[2], x + 360, y + 120), "", mul, "B")
    return mul


def build_space_backdrop():
    # Velvety obsidian deep space with 3 smooth low-frequency nebula layers (stars are crisp 3D instances).
    mat = make_material("M_SpaceBackdrop", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    dir_node = local_unit_dir(mat, -1350, 0)

    layer_indigo = nebula_layer(mat, dir_node, 2.0, 4, 2.1, (0.016, 0.026, 0.068), -760, -280)
    layer_teal = nebula_layer(mat, dir_node, 3.4, 3, 2.8, (0.008, 0.036, 0.056), -760, 0)
    layer_crimson = nebula_layer(mat, dir_node, 4.6, 3, 3.4, (0.042, 0.010, 0.022), -760, 280)

    sum_ab = expr(mat, ue.MaterialExpressionAdd, -40, -140)
    connect(layer_indigo, "", sum_ab, "A")
    connect(layer_teal, "", sum_ab, "B")

    sum_abc = expr(mat, ue.MaterialExpressionAdd, 120, 20)
    connect(sum_ab, "", sum_abc, "A")
    connect(layer_crimson, "", sum_abc, "B")

    final_add = expr(mat, ue.MaterialExpressionAdd, 300, 20)
    connect(const3(mat, 0.0015, 0.003, 0.009, 120, -180), "", final_add, "A")
    connect(sum_abc, "", final_add, "B")

    MEL.connect_material_property(final_add, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_sirius_prime():
    # Parameterized equirectangular planet shader supporting dynamic swapping across all 6 worlds.
    mat = make_material("M_SiriusPrime", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -820, 0)

    col_tex = ASSETS.load_asset("/Game/Textures/T_SiriusPrime_Color")
    cld_tex = ASSETS.load_asset("/Game/Textures/T_SiriusPrime_Clouds")
    if not (col_tex and cld_tex):
        raise RuntimeError("Missing Sirius Prime textures under /Game/Textures/; run unreal/import_textures.py first")

    s_col = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -520, -140)
    s_col.set_editor_property("parameter_name", "SurfaceTex")
    s_col.set_editor_property("texture", col_tex)
    connect(uv, "", s_col, "UVs")

    s_cld = expr(mat, ue.MaterialExpressionTextureSample, -520, 140)
    s_cld.set_editor_property("texture", cld_tex)
    s_cld.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(uv, "", s_cld, "UVs")

    cld_strength = scalar_param(mat, "CloudStrength", 0.65, -460, 260)
    cld_alpha = expr(mat, ue.MaterialExpressionMultiply, -240, 140)
    connect(s_cld, "R", cld_alpha, "A")
    connect(cld_strength, "", cld_alpha, "B")

    final_col = expr(mat, ue.MaterialExpressionLinearInterpolate, 20, -60)
    connect(s_col, "RGB", final_col, "A")
    connect(const3(mat, 0.84, 0.92, 0.98, -240, 20), "", final_col, "B")
    connect(cld_alpha, "", final_col, "Alpha")
    MEL.connect_material_property(final_col, "", ue.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(const1(mat, 0.55, 20, 120), "", ue.MaterialProperty.MP_ROUGHNESS)

    fresnel = expr(mat, ue.MaterialExpressionFresnel, -240, 360)
    connect(const1(mat, 5.0, -440, 380), "", fresnel, "ExponentIn")
    rim_col = vec_param(mat, "RimColor", 0.16, 0.82, 0.98, -240, 480)
    rim = expr(mat, ue.MaterialExpressionMultiply, 0, 360)
    connect(fresnel, "", rim, "A")
    connect(rim_col, "", rim, "B")
    rim_hdr = expr(mat, ue.MaterialExpressionMultiply, 180, 360)
    connect(rim, "", rim_hdr, "A")
    connect(const1(mat, 0.55, 0, 480), "", rim_hdr, "B")
    MEL.connect_material_property(rim_hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_saturn_rings():
    # Crisp concentric golden-cream rings with Cassini division gap (pure float2 UV math).
    mat = make_material("M_SaturnRings", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -1100, 0)
    center = const2(mat, 0.5, 0.5, -1100, 120)
    sub = expr(mat, ue.MaterialExpressionSubtract, -880, 0)
    connect(uv, "", sub, "A")
    connect(center, "", sub, "B")

    dot = expr(mat, ue.MaterialExpressionDotProduct, -680, 0)
    connect(sub, "", dot, "A")
    connect(sub, "", dot, "B")
    dist = expr(mat, ue.MaterialExpressionSquareRoot, -500, 0)
    connect(dot, "", dist, "")

    # Inner edge fade: saturate((dist - 0.24) * 28.0)
    in_sub = expr(mat, ue.MaterialExpressionSubtract, -280, -180)
    connect(dist, "", in_sub, "A")
    connect(const1(mat, 0.24, -460, -180), "", in_sub, "B")
    in_mul = expr(mat, ue.MaterialExpressionMultiply, -120, -180)
    connect(in_sub, "", in_mul, "A")
    connect(const1(mat, 28.0, -280, -80), "", in_mul, "B")
    in_mask = expr(mat, ue.MaterialExpressionSaturate, 40, -180)
    connect(in_mul, "", in_mask, "")

    # Outer edge fade: saturate((0.48 - dist) * 28.0)
    out_sub = expr(mat, ue.MaterialExpressionSubtract, -280, 40)
    connect(const1(mat, 0.48, -460, 40), "", out_sub, "A")
    connect(dist, "", out_sub, "B")
    out_mul = expr(mat, ue.MaterialExpressionMultiply, -120, 40)
    connect(out_sub, "", out_mul, "A")
    connect(const1(mat, 28.0, -280, 140), "", out_mul, "B")
    out_mask = expr(mat, ue.MaterialExpressionSaturate, 40, 40)
    connect(out_mul, "", out_mask, "")

    annulus = expr(mat, ue.MaterialExpressionMultiply, 220, -70)
    connect(in_mask, "", annulus, "A")
    connect(out_mask, "", annulus, "B")

    # Cassini division gap around r = 0.385 (half-width ~0.018)
    cas_sub = expr(mat, ue.MaterialExpressionSubtract, -280, 240)
    connect(dist, "", cas_sub, "A")
    connect(const1(mat, 0.385, -460, 240), "", cas_sub, "B")
    cas_abs = expr(mat, ue.MaterialExpressionAbs, -120, 240)
    connect(cas_sub, "", cas_abs, "")
    cas_mul = expr(mat, ue.MaterialExpressionMultiply, 40, 240)
    connect(cas_abs, "", cas_mul, "A")
    connect(const1(mat, 45.0, -120, 340), "", cas_mul, "B")
    cas_mask = expr(mat, ue.MaterialExpressionSaturate, 200, 240)
    connect(cas_mul, "", cas_mask, "")

    # Delicate concentric ringlet banding via Sine(dist * 58.0)
    band_freq = expr(mat, ue.MaterialExpressionMultiply, -280, 420)
    connect(dist, "", band_freq, "A")
    connect(const1(mat, 58.0, -460, 420), "", band_freq, "B")
    band_sin = expr(mat, ue.MaterialExpressionSine, -120, 420)
    connect(band_freq, "", band_sin, "")
    band_sat = expr(mat, ue.MaterialExpressionSaturate, 40, 420)
    connect(band_sin, "", band_sat, "")
    band_mod = expr(mat, ue.MaterialExpressionAdd, 200, 420)
    connect(const1(mat, 0.76, 40, 520), "", band_mod, "A")
    band_amp = expr(mat, ue.MaterialExpressionMultiply, 40, 480)
    connect(band_sat, "", band_amp, "A")
    connect(const1(mat, 0.24, -120, 520), "", band_amp, "B")
    connect(band_amp, "", band_mod, "B")

    m1 = expr(mat, ue.MaterialExpressionMultiply, 400, 60)
    connect(annulus, "", m1, "A")
    connect(cas_mask, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 560, 120)
    connect(m1, "", m2, "A")
    connect(band_mod, "", m2, "B")

    col = expr(mat, ue.MaterialExpressionMultiply, 740, 120)
    connect(m2, "", col, "A")
    connect(const3(mat, 0.78, 0.66, 0.46, 560, 260), "", col, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 920, 120)
    connect(col, "", hdr, "A")
    connect(const1(mat, 0.42, 740, 260), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_moon():
    # Authored 1024x512 lunar regolith texture with maria basins & impact craters.
    mat = make_material("M_Moon", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    moon_tex = ASSETS.load_asset("/Game/Textures/T_Moon_Color")
    if not moon_tex:
        raise RuntimeError("Missing /Game/Textures/T_Moon_Color; run unreal/import_textures.py first")

    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -640, 0)
    s_moon = expr(mat, ue.MaterialExpressionTextureSample, -380, -40)
    s_moon.set_editor_property("texture", moon_tex)
    connect(uv, "", s_moon, "UVs")
    MEL.connect_material_property(s_moon, "RGB", ue.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(const1(mat, 0.90, -100, 120), "", ue.MaterialProperty.MP_ROUGHNESS)

    fres = expr(mat, ue.MaterialExpressionFresnel, -240, 260)
    connect(const1(mat, 4.4, -440, 280), "", fres, "ExponentIn")
    rim = expr(mat, ue.MaterialExpressionMultiply, 0, 260)
    connect(fres, "", rim, "A")
    connect(const3(mat, 0.55, 0.65, 0.78, -220, 380), "", rim, "B")
    rim_hdr = expr(mat, ue.MaterialExpressionMultiply, 180, 260)
    connect(rim, "", rim_hdr, "A")
    connect(const1(mat, 0.06, 0, 380), "", rim_hdr, "B")
    MEL.connect_material_property(rim_hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_star_point():
    mat = make_material("M_StarPoint", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    col = vec_param(mat, "StarColor", 0.95, 0.97, 1.0, -260, 0)
    hdr = expr(mat, ue.MaterialExpressionMultiply, 0, 0)
    connect(col, "", hdr, "A")
    connect(const1(mat, 5.8, -180, 120), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_planet_atmosphere():
    # Limb-only atmospheric halo so the center of Sirius Prime stays razor clear.
    mat = make_material("M_PlanetAtmosphere", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT)
    fresnel = expr(mat, ue.MaterialExpressionFresnel, -500, 0)
    connect(const1(mat, 5.6, -700, 40), "", fresnel, "ExponentIn")
    fpwr = expr(mat, ue.MaterialExpressionPower, -280, 0)
    connect(fresnel, "", fpwr, "Base")
    connect(const1(mat, 1.6, -460, 120), "", fpwr, "Exp")
    col = vec_param(mat, "AtmosphereColor", 0.16, 0.78, 0.95, -320, 220)
    mul = expr(mat, ue.MaterialExpressionMultiply, -40, 40)
    connect(fpwr, "", mul, "A")
    connect(col, "", mul, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 160, 40)
    connect(mul, "", hdr, "A")
    connect(const1(mat, 1.15, -20, 180), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_plasma_bolt():
    mat = make_material("M_PlasmaBolt", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    col = vec_param(mat, "BoltColor", 0.28, 0.98, 0.88, -360, -80)
    fres = expr(mat, ue.MaterialExpressionFresnel, -380, 120)
    connect(const1(mat, 1.8, -560, 140), "", fres, "ExponentIn")
    inv = expr(mat, ue.MaterialExpressionOneMinus, -180, 120)
    connect(fres, "", inv, "")
    core = expr(mat, ue.MaterialExpressionAdd, 0, 20)
    connect(inv, "", core, "A")
    connect(const1(mat, 0.40, -180, 240), "", core, "B")
    mul = expr(mat, ue.MaterialExpressionMultiply, 180, -20)
    connect(col, "", mul, "A")
    connect(core, "", mul, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 360, -20)
    connect(mul, "", hdr, "A")
    connect(const1(mat, 5.5, 180, 140), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_engine_plume():
    mat = make_material("M_EnginePlume", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -720, -40)
    mask = expr(mat, ue.MaterialExpressionComponentMask, -520, -40)
    mask.set_editor_property("r", False)
    mask.set_editor_property("g", True)
    connect(uv, "", mask, "")
    inv = expr(mat, ue.MaterialExpressionOneMinus, -340, -40)
    connect(mask, "", inv, "")
    grad = expr(mat, ue.MaterialExpressionPower, -160, -40)
    connect(inv, "", grad, "Base")
    connect(const1(mat, 2.2, -340, 80), "", grad, "Exp")

    col = vec_param(mat, "FlameColor", 0.24, 0.96, 0.88, -340, 220)
    mul = expr(mat, ue.MaterialExpressionMultiply, 40, 40)
    connect(grad, "", mul, "A")
    connect(col, "", mul, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 240, 40)
    connect(mul, "", hdr, "A")
    connect(const1(mat, 4.8, 40, 180), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_warp_portal():
    # Pure float2 math (fixes SF_METAL_SM6 compile error) + smooth circular edge fade (zero square outline).
    mat = make_material("M_WarpPortal", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -980, 0)
    center = const2(mat, 0.5, 0.5, -980, 120)
    sub = expr(mat, ue.MaterialExpressionSubtract, -740, 0)
    connect(uv, "", sub, "A")
    connect(center, "", sub, "B")

    dot = expr(mat, ue.MaterialExpressionDotProduct, -540, 0)
    connect(sub, "", dot, "A")
    connect(sub, "", dot, "B")
    dist = expr(mat, ue.MaterialExpressionSquareRoot, -360, 0)
    connect(dot, "", dist, "")

    # Main glowing ring band
    ring_pos = scalar_param(mat, "RingPos", 0.34, -360, 140)
    diff = expr(mat, ue.MaterialExpressionSubtract, -160, 40)
    connect(dist, "", diff, "A")
    connect(ring_pos, "", diff, "B")
    abs_d = expr(mat, ue.MaterialExpressionAbs, 0, 40)
    connect(diff, "", abs_d, "")
    band_mul = expr(mat, ue.MaterialExpressionMultiply, 160, 40)
    connect(abs_d, "", band_mul, "A")
    connect(const1(mat, 18.0, 0, 160), "", band_mul, "B")
    sat = expr(mat, ue.MaterialExpressionSaturate, 320, 40)
    connect(band_mul, "", sat, "")
    ring_raw = expr(mat, ue.MaterialExpressionOneMinus, 480, 40)
    connect(sat, "", ring_raw, "")
    ring = expr(mat, ue.MaterialExpressionPower, 600, 40)
    connect(ring_raw, "", ring, "Base")
    connect(const1(mat, 1.6, 440, 140), "", ring, "Exp")

    # Soft inner vortex glow (subtle so the ring reads razor-sharp)
    inner_mul = expr(mat, ue.MaterialExpressionMultiply, -160, -140)
    connect(dist, "", inner_mul, "A")
    connect(const1(mat, 2.5, -340, -140), "", inner_mul, "B")
    inner_sat = expr(mat, ue.MaterialExpressionSaturate, 20, -140)
    connect(inner_mul, "", inner_sat, "")
    inner = expr(mat, ue.MaterialExpressionOneMinus, 180, -140)
    connect(inner_sat, "", inner, "")
    inner_soft = expr(mat, ue.MaterialExpressionMultiply, 360, -140)
    connect(inner, "", inner_soft, "A")
    connect(const1(mat, 0.10, 180, -40), "", inner_soft, "B")

    shape = expr(mat, ue.MaterialExpressionAdd, 760, -20)
    connect(ring, "", shape, "A")
    connect(inner_soft, "", shape, "B")

    # Smooth circular outer edge mask: saturate((0.49 - dist) * 14.0)
    edge_sub = expr(mat, ue.MaterialExpressionSubtract, 160, 260)
    connect(const1(mat, 0.49, -40, 260), "", edge_sub, "A")
    connect(dist, "", edge_sub, "B")
    edge_mul = expr(mat, ue.MaterialExpressionMultiply, 340, 260)
    connect(edge_sub, "", edge_mul, "A")
    connect(const1(mat, 14.0, 160, 360), "", edge_mul, "B")
    edge_mask = expr(mat, ue.MaterialExpressionSaturate, 500, 260)
    connect(edge_mul, "", edge_mask, "")

    masked = expr(mat, ue.MaterialExpressionMultiply, 900, 40)
    connect(shape, "", masked, "A")
    connect(edge_mask, "", masked, "B")

    col = vec_param(mat, "PortalColor", 0.24, 0.94, 1.0, 720, 180)
    intensity = scalar_param(mat, "Intensity", 1.0, 720, 320)
    ci = expr(mat, ue.MaterialExpressionMultiply, 900, 220)
    connect(col, "", ci, "A")
    connect(intensity, "", ci, "B")

    out = expr(mat, ue.MaterialExpressionMultiply, 1060, 100)
    connect(masked, "", out, "A")
    connect(ci, "", out, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 1220, 100)
    connect(out, "", hdr, "A")
    connect(const1(mat, 2.8, 1060, 240), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_explosion_core():
    # Smooth local-direction fiery plasma with deep crimson edges and bright golden core.
    mat = make_material("M_ExplosionCore", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT)
    dir_node = local_unit_dir(mat, -1240, -80)
    noise = expr(mat, ue.MaterialExpressionNoise, -640, -80)
    noise.set_editor_property("scale", 4.0)
    noise.set_editor_property("levels", 3)
    connect(dir_node, "", noise, "Position")
    sat = expr(mat, ue.MaterialExpressionSaturate, -420, -80)
    connect(noise, "", sat, "")

    fres = expr(mat, ue.MaterialExpressionFresnel, -640, 140)
    connect(const1(mat, 2.6, -820, 160), "", fres, "ExponentIn")
    inv = expr(mat, ue.MaterialExpressionOneMinus, -420, 140)
    connect(fres, "", inv, "")

    falloff = expr(mat, ue.MaterialExpressionPower, -220, 140)
    connect(inv, "", falloff, "Base")
    connect(const1(mat, 2.2, -400, 260), "", falloff, "Exp")

    n_mix = expr(mat, ue.MaterialExpressionMultiply, -40, -20)
    connect(sat, "", n_mix, "A")
    connect(falloff, "", n_mix, "B")

    lerp = expr(mat, ue.MaterialExpressionLinearInterpolate, 120, -20)
    connect(const3(mat, 0.95, 0.10, 0.01, -120, -220), "", lerp, "A")
    connect(const3(mat, 1.0, 0.78, 0.24, -120, 220), "", lerp, "B")
    connect(n_mix, "", lerp, "Alpha")

    intensity = scalar_param(mat, "Intensity", 1.0, 120, 200)
    m1 = expr(mat, ue.MaterialExpressionMultiply, 300, 40)
    connect(lerp, "", m1, "A")
    connect(falloff, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 460, 60)
    connect(m1, "", m2, "A")
    connect(intensity, "", m2, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 620, 60)
    connect(m2, "", hdr, "A")
    connect(const1(mat, 4.2, 460, 200), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_shield_hit():
    mat = make_material("M_ShieldHit", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    fres = expr(mat, ue.MaterialExpressionFresnel, -380, 0)
    connect(const1(mat, 2.4, -560, 40), "", fres, "ExponentIn")
    col = vec_param(mat, "ShieldColor", 0.24, 0.94, 1.0, -380, 140)
    intensity = scalar_param(mat, "Intensity", 1.0, -380, 280)
    m1 = expr(mat, ue.MaterialExpressionMultiply, -120, 40)
    connect(fres, "", m1, "A")
    connect(col, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 60, 80)
    connect(m1, "", m2, "A")
    connect(intensity, "", m2, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 240, 80)
    connect(m2, "", hdr, "A")
    connect(const1(mat, 5.5, 60, 220), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_capital_hull_master():
    """Macro PBR + seamless tiled hard-surface detail normal/roughness shader for 81-146m capitals."""
    mat = make_material("M_CapitalHull_Master", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -1100, 0)

    detail_nrm_tex = ASSETS.load_asset("/Game/Textures/T_HullDetail_Normal")
    detail_rgh_tex = ASSETS.load_asset("/Game/Textures/T_HullDetail_Roughness")
    if not (detail_nrm_tex and detail_rgh_tex):
        raise RuntimeError("Missing T_HullDetail_* textures under /Game/Textures/; run unreal/import_textures.py first")

    tiling = scalar_param(mat, "DetailTiling", 14.0, -1100, 180)
    nrm_strength = scalar_param(mat, "DetailNormalStrength", 0.65, -720, 420)
    rgh_strength = scalar_param(mat, "DetailRoughnessStrength", 0.25, -720, 560)
    emi_boost = scalar_param(mat, "EmissiveBoost", 0.0, -240, 620)

    uv_detail = expr(mat, ue.MaterialExpressionMultiply, -880, 120)
    connect(uv, "", uv_detail, "A")
    connect(tiling, "", uv_detail, "B")

    # Macro BaseColor (fallback solid neutral grey texture sample param)
    s_col = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, -340)
    s_col.set_editor_property("parameter_name", "MacroBaseColor")
    s_col.set_editor_property("texture", detail_rgh_tex)
    connect(uv, "", s_col, "UVs")
    MEL.connect_material_property(s_col, "RGB", ue.MaterialProperty.MP_BASE_COLOR)

    # Macro ORM (R=AO, G=Roughness, B=Metallic)
    s_orm = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, -80)
    s_orm.set_editor_property("parameter_name", "MacroORM")
    s_orm.set_editor_property("texture", detail_rgh_tex)
    s_orm.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(uv, "", s_orm, "UVs")
    MEL.connect_material_property(s_orm, "R", ue.MaterialProperty.MP_AMBIENT_OCCLUSION)
    MEL.connect_material_property(s_orm, "B", ue.MaterialProperty.MP_METALLIC)

    # Tiled Detail Roughness modulation centered at 0.5 -> macro_rgh + (detail - 0.5) * strength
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

    # Macro + Tiled Detail Normal blend (Metal SM6 safe tangent-space XY additive blend + Normalize)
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
    build_space_backdrop()
    build_sirius_prime()
    build_saturn_rings()
    build_moon()
    build_star_point()
    build_planet_atmosphere()
    build_plasma_bolt()
    build_engine_plume()
    build_warp_portal()
    build_explosion_core()
    build_shield_hit()
    build_capital_hull_master()
    ue.log("Built 12 SpaceFighter materials")


if __name__ == "__main__":
    main()
