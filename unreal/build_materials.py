"""Author 17 cinematic UE 5.9 materials under /Game/Materials/ for Space Fighter 3D."""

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


def build_space_backdrop():
    # Parameterized 4K equirectangular deep-space skybox (Milky Way + JWST/Hubble nebulae).
    mat = make_material("M_SpaceBackdrop", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -780, 0)
    sky_tex = load_tex("T_Sky_SiriusNebula")

    s_sky = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -500, -60)
    s_sky.set_editor_property("parameter_name", "SkyTex")
    s_sky.set_editor_property("texture", sky_tex)
    connect(uv, "", s_sky, "UVs")

    tint = vec_param(mat, "SkyTint", 1.0, 1.0, 1.0, -480, 180)
    bright = scalar_param(mat, "SkyBrightness", 1.18, -480, 320)

    mul_t = expr(mat, ue.MaterialExpressionMultiply, -180, 20)
    connect(s_sky, "RGB", mul_t, "A")
    connect(tint, "", mul_t, "B")

    mul_b = expr(mat, ue.MaterialExpressionMultiply, 20, 60)
    connect(mul_t, "", mul_b, "A")
    connect(bright, "", mul_b, "B")

    # Subtle animated deep-space stardust shimmer
    noise_tex = load_tex("T_PlasmaNoise")
    panner = expr(mat, ue.MaterialExpressionPanner, -500, -280)
    panner.set_editor_property("speed_x", 0.004)
    panner.set_editor_property("speed_y", 0.002)
    connect(uv, "", panner, "Coordinate")
    s_noise = expr(mat, ue.MaterialExpressionTextureSample, -280, -280)
    s_noise.set_editor_property("texture", noise_tex)
    s_noise.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(panner, "", s_noise, "UVs")

    shimmer_amt = expr(mat, ue.MaterialExpressionAdd, -40, -220)
    connect(const1(mat, 0.90, -240, -160), "", shimmer_amt, "A")
    shimmer_s = expr(mat, ue.MaterialExpressionMultiply, -60, -320)
    connect(s_noise, "R", shimmer_s, "A")
    connect(const1(mat, 0.22, -260, -360), "", shimmer_s, "B")
    connect(shimmer_s, "", shimmer_amt, "B")

    out = expr(mat, ue.MaterialExpressionMultiply, 220, 0)
    connect(mul_b, "", out, "A")
    connect(shimmer_amt, "", out, "B")
    MEL.connect_material_property(out, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_sirius_prime():
    # High-detail planet shader with photographic albedo, Sobel normal relief, ocean specular glint,
    # night-side city lights & tight atmospheric rim glow.
    mat = make_material("M_SiriusPrime", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -980, 0)

    col_tex = load_tex("T_SiriusPrime_Color")
    nrm_tex = load_tex("T_Planet_Normal")
    night_tex = load_tex("T_Earth_Night")

    s_col = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, -240)
    s_col.set_editor_property("parameter_name", "SurfaceTex")
    s_col.set_editor_property("texture", col_tex)
    connect(uv, "", s_col, "UVs")
    MEL.connect_material_property(s_col, "RGB", ue.MaterialProperty.MP_BASE_COLOR)

    # Normal map relief
    s_nrm = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, 20)
    s_nrm.set_editor_property("parameter_name", "NormalTex")
    s_nrm.set_editor_property("texture", nrm_tex)
    s_nrm.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    connect(uv, "", s_nrm, "UVs")
    MEL.connect_material_property(s_nrm, "RGB", ue.MaterialProperty.MP_NORMAL)

    # Ocean specular contrast: bluer pixels get lower roughness (glinting sunlit oceans)
    b_mask = expr(mat, ue.MaterialExpressionComponentMask, -380, -100)
    b_mask.set_editor_property("r", False)
    b_mask.set_editor_property("g", False)
    b_mask.set_editor_property("b", True)
    connect(s_col, "RGB", b_mask, "")
    r_mask = expr(mat, ue.MaterialExpressionComponentMask, -380, -180)
    r_mask.set_editor_property("r", True)
    r_mask.set_editor_property("g", False)
    r_mask.set_editor_property("b", False)
    connect(s_col, "RGB", r_mask, "")
    br_sub = expr(mat, ue.MaterialExpressionSubtract, -200, -140)
    connect(b_mask, "", br_sub, "A")
    connect(r_mask, "", br_sub, "B")
    br_sat = expr(mat, ue.MaterialExpressionSaturate, -40, -140)
    connect(br_sub, "", br_sat, "")
    ocean_gloss = scalar_param(mat, "OceanGloss", 0.55, -200, -20)
    ocean_mask = expr(mat, ue.MaterialExpressionMultiply, 120, -100)
    connect(br_sat, "", ocean_mask, "A")
    connect(ocean_gloss, "", ocean_mask, "B")
    rgh = expr(mat, ue.MaterialExpressionLinearInterpolate, 280, -100)
    connect(const1(mat, 0.80, 120, -200), "", rgh, "A")
    connect(const1(mat, 0.24, 120, -10), "", rgh, "B")
    connect(ocean_mask, "", rgh, "Alpha")
    MEL.connect_material_property(rgh, "", ue.MaterialProperty.MP_ROUGHNESS)

    # Emissive = Fresnel atmospheric rim + warm night-side city lights
    s_night = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -640, 280)
    s_night.set_editor_property("parameter_name", "NightTex")
    s_night.set_editor_property("texture", night_tex)
    connect(uv, "", s_night, "UVs")
    night_str = scalar_param(mat, "NightStrength", 0.25, -420, 420)
    night_em = expr(mat, ue.MaterialExpressionMultiply, -180, 320)
    connect(s_night, "RGB", night_em, "A")
    connect(night_str, "", night_em, "B")

    fresnel = expr(mat, ue.MaterialExpressionFresnel, -420, 520)
    connect(const1(mat, 4.4, -620, 540), "", fresnel, "ExponentIn")
    rim_col = vec_param(mat, "RimColor", 0.18, 0.84, 1.0, -420, 640)
    rim = expr(mat, ue.MaterialExpressionMultiply, -160, 540)
    connect(fresnel, "", rim, "A")
    connect(rim_col, "", rim, "B")
    rim_hdr = expr(mat, ue.MaterialExpressionMultiply, 40, 540)
    connect(rim, "", rim_hdr, "A")
    connect(const1(mat, 0.90, -140, 660), "", rim_hdr, "B")

    em_add = expr(mat, ue.MaterialExpressionAdd, 240, 400)
    connect(night_em, "", em_add, "A")
    connect(rim_hdr, "", em_add, "B")
    MEL.connect_material_property(em_add, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_planet_clouds():
    # Separate rotating 3D cloud shell around planets (soft additive wisps + limb glow).
    mat = make_material("M_PlanetClouds", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -740, 0)
    panner = expr(mat, ue.MaterialExpressionPanner, -540, 0)
    panner.set_editor_property("speed_x", 0.0025)
    panner.set_editor_property("speed_y", 0.0)
    connect(uv, "", panner, "Coordinate")

    cld_tex = load_tex("T_Earth_Clouds")
    s_cld = expr(mat, ue.MaterialExpressionTextureSampleParameter2D, -340, 0)
    s_cld.set_editor_property("parameter_name", "CloudTex")
    s_cld.set_editor_property("texture", cld_tex)
    s_cld.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    connect(panner, "", s_cld, "UVs")

    op = scalar_param(mat, "CloudOpacity", 0.42, -320, 200)
    cc = vec_param(mat, "CloudColor", 0.88, 0.94, 1.0, -320, 320)

    c_amt = expr(mat, ue.MaterialExpressionMultiply, -80, 60)
    connect(s_cld, "R", c_amt, "A")
    connect(op, "", c_amt, "B")
    out = expr(mat, ue.MaterialExpressionMultiply, 120, 140)
    connect(c_amt, "", out, "A")
    connect(cc, "", out, "B")
    MEL.connect_material_property(out, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_saturn_rings():
    # Real Cassini radial Saturn ring strip (T_Saturn_Rings) mapped from r = 0.22..0.49.
    mat = make_material("M_SaturnRings", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    _, dist = radial_dist(mat, -1200, 0)

    # r_norm = saturate((dist - 0.22) / 0.27)
    r_sub = expr(mat, ue.MaterialExpressionSubtract, -460, 0)
    connect(dist, "", r_sub, "A")
    connect(const1(mat, 0.22, -640, 80), "", r_sub, "B")
    r_mul = expr(mat, ue.MaterialExpressionMultiply, -280, 0)
    connect(r_sub, "", r_mul, "A")
    connect(const1(mat, 3.70, -460, 120), "", r_mul, "B")
    r_norm = expr(mat, ue.MaterialExpressionSaturate, -100, 0)
    connect(r_mul, "", r_norm, "")

    # Sample 1D radial strip cleanly using AppendVector(r_norm, 0.5)
    ring_uv = expr(mat, ue.MaterialExpressionAppendVector, 80, 0)
    connect(r_norm, "", ring_uv, "A")
    connect(const1(mat, 0.5, -100, 120), "", ring_uv, "B")

    ring_tex = load_tex("T_Saturn_Rings")
    s_ring = expr(mat, ue.MaterialExpressionTextureSample, 260, 0)
    s_ring.set_editor_property("texture", ring_tex)
    connect(ring_uv, "", s_ring, "UVs")

    # Mask strictly inside annulus (dist > 0.22 && dist < 0.49)
    in_m = expr(mat, ue.MaterialExpressionSaturate, -100, 220)
    in_s = expr(mat, ue.MaterialExpressionMultiply, -280, 220)
    connect(r_sub, "", in_s, "A")
    connect(const1(mat, 40.0, -460, 240), "", in_s, "B")
    connect(in_s, "", in_m, "")

    out_sub = expr(mat, ue.MaterialExpressionSubtract, -460, 340)
    connect(const1(mat, 0.49, -640, 340), "", out_sub, "A")
    connect(dist, "", out_sub, "B")
    out_s = expr(mat, ue.MaterialExpressionMultiply, -280, 340)
    connect(out_sub, "", out_s, "A")
    connect(const1(mat, 40.0, -460, 440), "", out_s, "B")
    out_m = expr(mat, ue.MaterialExpressionSaturate, -100, 340)
    connect(out_s, "", out_m, "")

    ann = expr(mat, ue.MaterialExpressionMultiply, 100, 280)
    connect(in_m, "", ann, "A")
    connect(out_m, "", ann, "B")

    # Combine RGB * Alpha * Annulus * golden HDR boost
    ra = expr(mat, ue.MaterialExpressionMultiply, 500, 60)
    connect(s_ring, "RGB", ra, "A")
    connect(s_ring, "A", ra, "B")
    rm = expr(mat, ue.MaterialExpressionMultiply, 660, 120)
    connect(ra, "", rm, "A")
    connect(ann, "", rm, "B")
    tint = expr(mat, ue.MaterialExpressionMultiply, 820, 120)
    connect(rm, "", tint, "A")
    connect(const3(mat, 1.0, 0.88, 0.68, 660, 260), "", tint, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 980, 120)
    connect(tint, "", hdr, "A")
    connect(const1(mat, 1.05, 820, 260), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_moon():
    # Real NASA LRO Moon albedo + Sobel crater normal map.
    mat = make_material("M_Moon", ue.BlendMode.BLEND_OPAQUE, ue.MaterialShadingModel.MSM_DEFAULT_LIT)
    moon_tex = load_tex("T_Moon_Color")
    moon_nrm = load_tex("T_Moon_Normal")
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -640, 0)

    s_col = expr(mat, ue.MaterialExpressionTextureSample, -380, -100)
    s_col.set_editor_property("texture", moon_tex)
    connect(uv, "", s_col, "UVs")
    MEL.connect_material_property(s_col, "RGB", ue.MaterialProperty.MP_BASE_COLOR)

    s_nrm = expr(mat, ue.MaterialExpressionTextureSample, -380, 140)
    s_nrm.set_editor_property("texture", moon_nrm)
    s_nrm.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    connect(uv, "", s_nrm, "UVs")
    MEL.connect_material_property(s_nrm, "RGB", ue.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(const1(mat, 0.92, -100, 120), "", ue.MaterialProperty.MP_ROUGHNESS)

    fres = expr(mat, ue.MaterialExpressionFresnel, -240, 340)
    connect(const1(mat, 4.8, -440, 360), "", fres, "ExponentIn")
    rim = expr(mat, ue.MaterialExpressionMultiply, 0, 340)
    connect(fres, "", rim, "A")
    connect(const3(mat, 0.52, 0.64, 0.82, -220, 440), "", rim, "B")
    rim_hdr = expr(mat, ue.MaterialExpressionMultiply, 180, 340)
    connect(rim, "", rim_hdr, "A")
    connect(const1(mat, 0.12, 0, 440), "", rim_hdr, "B")
    MEL.connect_material_property(rim_hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_star_point():
    # Subtle twinkling pinpoint HDR star material.
    mat = make_material("M_StarPoint", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    time = expr(mat, ue.MaterialExpressionTime, -520, 160)
    wpos = expr(mat, ue.MaterialExpressionWorldPosition, -520, 260)
    wdot = expr(mat, ue.MaterialExpressionDotProduct, -340, 260)
    connect(wpos, "", wdot, "A")
    connect(const3(mat, 0.0017, 0.0029, 0.0013, -520, 360), "", wdot, "B")
    tmul = expr(mat, ue.MaterialExpressionMultiply, -340, 140)
    connect(time, "", tmul, "A")
    connect(const1(mat, 2.6, -520, 80), "", tmul, "B")
    ph = expr(mat, ue.MaterialExpressionAdd, -180, 200)
    connect(tmul, "", ph, "A")
    connect(wdot, "", ph, "B")
    sn = expr(mat, ue.MaterialExpressionSine, -20, 200)
    connect(ph, "", sn, "")
    tw = expr(mat, ue.MaterialExpressionAdd, 140, 200)
    connect(const1(mat, 0.72, -20, 320), "", tw, "A")
    tamp = expr(mat, ue.MaterialExpressionMultiply, -20, 100)
    connect(sn, "", tamp, "A")
    connect(const1(mat, 0.28, -180, 60), "", tamp, "B")
    connect(tamp, "", tw, "B")

    col = vec_param(mat, "StarColor", 0.95, 0.97, 1.0, -260, -40)
    hdr = expr(mat, ue.MaterialExpressionMultiply, 140, -20)
    connect(col, "", hdr, "A")
    connect(const1(mat, 7.2, -60, 0), "", hdr, "B")
    out = expr(mat, ue.MaterialExpressionMultiply, 320, 80)
    connect(hdr, "", out, "A")
    connect(tw, "", out, "B")
    MEL.connect_material_property(out, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_planet_atmosphere():
    # Crisp luminous Rayleigh atmospheric limb halo.
    mat = make_material("M_PlanetAtmosphere", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT)
    fresnel = expr(mat, ue.MaterialExpressionFresnel, -500, 0)
    connect(const1(mat, 5.2, -700, 40), "", fresnel, "ExponentIn")
    fpwr = expr(mat, ue.MaterialExpressionPower, -280, 0)
    connect(fresnel, "", fpwr, "Base")
    connect(const1(mat, 1.75, -460, 120), "", fpwr, "Exp")
    col = vec_param(mat, "AtmosphereColor", 0.18, 0.80, 1.0, -320, 220)
    mul = expr(mat, ue.MaterialExpressionMultiply, -40, 40)
    connect(fpwr, "", mul, "A")
    connect(col, "", mul, "B")
    hdr = expr(mat, ue.MaterialExpressionMultiply, 160, 40)
    connect(mul, "", hdr, "A")
    connect(const1(mat, 2.2, -20, 180), "", hdr, "B")
    MEL.connect_material_property(hdr, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_nebula_cloud():
    # Soft additive 3D parallax nebula cloud plane beneath the battle plane.
    mat = make_material("M_NebulaCloud", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    uv = expr(mat, ue.MaterialExpressionTextureCoordinate, -660, 0)
    tex = load_tex("T_NebulaWisp")
    s_wisp = expr(mat, ue.MaterialExpressionTextureSample, -420, 0)
    s_wisp.set_editor_property("texture", tex)
    connect(uv, "", s_wisp, "UVs")
    col = vec_param(mat, "CloudColor", 0.24, 0.58, 1.0, -420, 200)
    op = scalar_param(mat, "Opacity", 0.28, -420, 340)
    m1 = expr(mat, ue.MaterialExpressionMultiply, -120, 60)
    connect(s_wisp, "RGB", m1, "A")
    connect(col, "", m1, "B")
    m2 = expr(mat, ue.MaterialExpressionMultiply, 80, 120)
    connect(m1, "", m2, "A")
    connect(op, "", m2, "B")
    MEL.connect_material_property(m2, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


def build_star_corona():
    # Blazing distant sector star/sun disc with soft exponential corona halo.
    mat = make_material("M_StarCorona", ue.BlendMode.BLEND_ADDITIVE, ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    _, dist = radial_dist(mat, -1040, 0)
    # Core = pow(saturate(1 - dist * 5.0), 3.0) * 14.0
    c_m = expr(mat, ue.MaterialExpressionMultiply, -400, -140)
    connect(dist, "", c_m, "A")
    connect(const1(mat, 5.0, -560, -140), "", c_m, "B")
    c_s = expr(mat, ue.MaterialExpressionSaturate, -240, -140)
    connect(c_m, "", c_s, "")
    c_inv = expr(mat, ue.MaterialExpressionOneMinus, -80, -140)
    connect(c_s, "", c_inv, "")
    core = expr(mat, ue.MaterialExpressionPower, 80, -140)
    connect(c_inv, "", core, "Base")
    connect(const1(mat, 2.8, -80, -40), "", core, "Exp")
    core_hdr = expr(mat, ue.MaterialExpressionMultiply, 240, -140)
    connect(core, "", core_hdr, "A")
    connect(const1(mat, 14.0, 80, -20), "", core_hdr, "B")

    # Halo = pow(saturate(1 - dist * 2.05), 3.2) * 2.2
    h_m = expr(mat, ue.MaterialExpressionMultiply, -400, 120)
    connect(dist, "", h_m, "A")
    connect(const1(mat, 2.05, -560, 120), "", h_m, "B")
    h_s = expr(mat, ue.MaterialExpressionSaturate, -240, 120)
    connect(h_m, "", h_s, "")
    h_inv = expr(mat, ue.MaterialExpressionOneMinus, -80, 120)
    connect(h_s, "", h_inv, "")
    halo = expr(mat, ue.MaterialExpressionPower, 80, 120)
    connect(h_inv, "", halo, "Base")
    connect(const1(mat, 3.2, -80, 220), "", halo, "Exp")
    halo_hdr = expr(mat, ue.MaterialExpressionMultiply, 240, 120)
    connect(halo, "", halo_hdr, "A")
    connect(const1(mat, 2.2, 80, 240), "", halo_hdr, "B")

    col = vec_param(mat, "CoronaColor", 1.0, 0.86, 0.56, 200, 320)
    halo_c = expr(mat, ue.MaterialExpressionMultiply, 420, 160)
    connect(halo_hdr, "", halo_c, "A")
    connect(col, "", halo_c, "B")
    core_c = expr(mat, ue.MaterialExpressionMultiply, 420, -120)
    connect(core_hdr, "", core_c, "A")
    connect(const3(mat, 1.0, 0.96, 0.88, 240, -280), "", core_c, "B")
    sum_c = expr(mat, ue.MaterialExpressionAdd, 620, 20)
    connect(core_c, "", sum_c, "A")
    connect(halo_c, "", sum_c, "B")
    MEL.connect_material_property(sum_c, "", ue.MaterialProperty.MP_EMISSIVE_COLOR)
    finalize(mat)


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
    build_space_backdrop()
    build_sirius_prime()
    build_planet_clouds()
    build_saturn_rings()
    build_moon()
    build_star_point()
    build_planet_atmosphere()
    build_nebula_cloud()
    build_star_corona()
    build_plasma_bolt()
    build_energy_orb()
    build_engine_plume()
    build_warp_portal()
    build_explosion_core()
    build_shockwave_ring()
    build_shield_hit()
    build_capital_hull_master()
    ue.log("Built 17 SpaceFighter materials")


if __name__ == "__main__":
    main()
