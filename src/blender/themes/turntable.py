#!/usr/bin/env python3
"""
3D Turntable & Spinning Vinyl Record Theme (Blender EEVEE):
Renders a studio-lit direct-drive DJ turntable with:
  - Jet-black micro-grooved vinyl record spinning at 33 1/3 RPM
  - S-shaped chrome tonearm & Baerwald tangent-aligned pickup (-21.5 deg offset)
    tracking smoothly inward across the grooves
  - Real-time rotating center label updating per frame with track title,
    active MIDI section cue, live duration/progress ring, and end credits banner
  - Optional per-segment neon accent light strips:
      * under_base   : underglow strip around the turntable plinth base
      * under_record : glowing ring between the aluminum platter and spinning vinyl
      * under_arm    : glowing neon strip tracing the underside of the S-tonearm
  - Optional per-segment 3D starfield background (replacing the studio tabletop)
  - Randomized per-segment camera angles:
      * top           : Direct overhead view
      * angled_tilt   : Slight random tilted overhead angle
      * center_orbit  : Slow orbiting camera locked onto the center of the record
      * record_locked : Camera bolted to the spinning record (record stationary,
                        turntable deck & background rotating around it)
      * pickup_front  : Low macro shot directly in front of the cartridge & stylus
      * pickup_high   : Elevated front-3/4 pickup + full readable label shot
"""

import random

CAMERA_MODES = (
    "top",
    "angled_tilt",
    "center_orbit",
    "record_locked",
    "pickup_front",
    "pickup_high",
)

NEON_STRIP_LOCATIONS = (
    "under_base",
    "under_record",
    "under_arm",
)

NEON_PALETTE = (
    (0.02, 0.88, 1.00),   # Electric Cyan
    (1.00, 0.10, 0.62),   # Hot Neon Magenta
    (1.00, 0.62, 0.06),   # Synthwave Amber
    (0.10, 1.00, 0.48),   # Acid Emerald
    (0.58, 0.22, 1.00),   # Ultraviolet
    (1.00, 0.24, 0.16),   # Crimson Laser
)

# Weighted cycle ensuring rich variety without consecutive repeats
_CAMERA_WEIGHTS = [
    ("top", 2),
    ("angled_tilt", 2),
    ("center_orbit", 3),
    ("record_locked", 2),
    ("pickup_front", 2),
    ("pickup_high", 2),
]


def select_camera_mode(seed: int, clip_index: int, override: str = None) -> str:
    """Deterministically selects a camera mode for a segment while avoiding back-to-back repeats."""
    if override and override in CAMERA_MODES:
        return override
    pool = []
    for mode, w in _CAMERA_WEIGHTS:
        pool.extend([mode] * w)

    prev_mode = None
    chosen = "top"
    rng = random.Random(int(seed or 0) * 9187 + 313)
    for _ in range(max(1, int(clip_index or 1))):
        candidates = [m for m in pool if m != prev_mode] if prev_mode else pool
        chosen = rng.choice(candidates)
        prev_mode = chosen
    return chosen


def select_segment_effects(seed: int, clip_index: int, overrides: dict = None) -> dict:
    """
    Deterministically chooses optional per-segment neon light strips and starfield background.
    Respects explicit keys ('neon_strips', 'neon_color', 'starfield') when present in `overrides`.
    """
    overrides = overrides or {}
    rng = random.Random(int(seed or 0) * 6151 + int(clip_index or 1) * 7919 + 41)

    if "neon_strips" in overrides and overrides["neon_strips"] is not None:
        strips = tuple(s for s in overrides["neon_strips"] if s in NEON_STRIP_LOCATIONS)
    else:
        # ~75% of segments feature 1-3 neon strips; ~25% stay clean unlit hardware
        if rng.random() < 0.75:
            count = rng.choices([1, 2, 3], weights=[4, 4, 2])[0]
            strips = tuple(sorted(rng.sample(NEON_STRIP_LOCATIONS, k=count)))
        else:
            strips = ()

    if "neon_color" in overrides and overrides["neon_color"] is not None:
        raw_c = overrides["neon_color"]
        neon_color = (float(raw_c[0]), float(raw_c[1]), float(raw_c[2]))
    else:
        neon_color = rng.choice(NEON_PALETTE)

    if "starfield" in overrides and overrides["starfield"] is not None:
        starfield = bool(overrides["starfield"])
    else:
        starfield = (rng.random() < 0.45)

    return {
        "neon_strips": strips,
        "neon_color": neon_color,
        "starfield": starfield,
    }


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    seed = int(ctx.get("seed", 0) or 0)
    clip_index = int(ctx.get("clip_index", 1) or 1)
    tau_start = float(ctx.get("tau_start", 0.0) or 0.0)
    tau_end = float(ctx.get("tau_end", 1.0) or 1.0)
    turntable_meta = dict(ctx.get("turntable_meta") or {})
    label_frames = dict(ctx.get("label_frames") or {})
    is_draft = bool(ctx.get("is_draft", False))

    cam_mode = select_camera_mode(
        seed=seed,
        clip_index=clip_index,
        override=turntable_meta.get("camera_mode"),
    )
    fx_opts = select_segment_effects(seed=seed, clip_index=clip_index, overrides=turntable_meta)
    neon_strips = fx_opts["neon_strips"]
    neon_color = fx_opts["neon_color"]
    has_starfield = fx_opts["starfield"]

    start_time = float(turntable_meta.get("start_time", 0.0) or 0.0)
    samples = 12 if is_draft else 32

    return f'''
# =========================================================================
# TURNTABLE & REAL-TIME SPINNING VINYL RECORD THEME
# =========================================================================
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene, 'eevee'):
    if hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = {samples}
    if hasattr(scene.eevee, 'use_raytracing'):
        scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, 'use_shadows'):
        scene.eevee.use_shadows = True

try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
scene.view_settings.exposure = 0.08

tt_rng = random.Random(c_seed * 433 + 19)
tt_cam_mode = {repr(cam_mode)}
tt_start_time = {start_time:.6f}
tt_tau_start = {tau_start:.6f}
tt_tau_end = {tau_end:.6f}
tt_label_frames = {repr(label_frames)}
tt_neon_strips = {repr(neon_strips)}
tt_neon_color = {repr(neon_color)}
tt_has_starfield = {repr(has_starfield)}

tt_world = bpy.data.worlds.new("TurntableStudioWorld")
scene.world = tt_world
tt_world.use_nodes = True
tt_bg = tt_world.node_tree.nodes.get("Background")
if tt_bg:
    if tt_has_starfield:
        tt_bg.inputs["Color"].default_value = (0.002, 0.003, 0.007, 1.0)
        tt_bg.inputs["Strength"].default_value = 0.08
    else:
        tt_bg.inputs["Color"].default_value = (0.008, 0.010, 0.014, 1.0)
        tt_bg.inputs["Strength"].default_value = 0.22

def _tt_set_linear(obj, data_path_prefix=None):
    if not (obj.animation_data and obj.animation_data.action):
        return
    for fc in _get_action_fcurves(obj.animation_data.action):
        if data_path_prefix is None or fc.data_path.startswith(data_path_prefix):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
            fc.update()

def _tt_make_pbr(name, base_color, metallic=0.0, roughness=0.4, coat=0.0, coat_rough=0.1, emission_col=None, emission_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color[:3], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if emission_col and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission_col[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_str
    return mat

# --- MATERIALS ---
mat_plinth = _tt_make_pbr("TT_PlinthMat", (0.024, 0.026, 0.032), metallic=0.82, roughness=0.35, coat=0.08, coat_rough=0.28)
p_nt = mat_plinth.node_tree
p_bsdf = p_nt.nodes.get("Principled BSDF")
p_texc = p_nt.nodes.new("ShaderNodeTexCoord")
p_map = p_nt.nodes.new("ShaderNodeMapping")
p_map.inputs["Scale"].default_value = (2.0, 110.0, 2.0)
p_noise = p_nt.nodes.new("ShaderNodeTexNoise")
p_noise.inputs["Scale"].default_value = 20.0
p_noise.inputs["Detail"].default_value = 4.0
p_bump = p_nt.nodes.new("ShaderNodeBump")
p_bump.inputs["Strength"].default_value = 0.03
p_bump.inputs["Distance"].default_value = 0.004
p_nt.links.new(p_texc.outputs["Object"], p_map.inputs["Vector"])
p_nt.links.new(p_map.outputs["Vector"], p_noise.inputs["Vector"])
p_nt.links.new(p_noise.outputs["Fac"], p_bump.inputs["Height"])
p_nt.links.new(p_bump.outputs["Normal"], p_bsdf.inputs["Normal"])

mat_table = _tt_make_pbr("TT_TableMat", (0.008, 0.009, 0.013), metallic=0.05, roughness=0.68)
mat_well = _tt_make_pbr("TT_WellMat", (0.009, 0.010, 0.013), metallic=0.4, roughness=0.62)
mat_chrome = _tt_make_pbr("TT_ChromeMat", (0.88, 0.90, 0.94), metallic=1.0, roughness=0.12)
mat_aluminum = _tt_make_pbr("TT_AluminumMat", (0.50, 0.53, 0.58), metallic=0.95, roughness=0.26)
mat_dark_metal = _tt_make_pbr("TT_DarkMetalMat", (0.048, 0.052, 0.060), metallic=0.85, roughness=0.36)
mat_rubber = _tt_make_pbr("TT_RubberMat", (0.010, 0.010, 0.012), metallic=0.0, roughness=0.85)
mat_strobe_dot = _tt_make_pbr("TT_StrobeDotMat", (0.95, 0.96, 0.98), metallic=1.0, roughness=0.10)
mat_led_red = _tt_make_pbr("TT_LedRed", (1.0, 0.16, 0.03), emission_col=(1.0, 0.22, 0.03), emission_str=18.0)
mat_led_cyan = _tt_make_pbr("TT_LedCyan", (0.05, 0.90, 1.0), emission_col=(0.05, 0.90, 1.0), emission_str=12.0)
mat_led_green = _tt_make_pbr("TT_LedGreen", (0.15, 1.0, 0.35), emission_col=(0.15, 1.0, 0.35), emission_str=10.0)
mat_led_amber = _tt_make_pbr("TT_LedAmber", (1.0, 0.72, 0.18), emission_col=(1.0, 0.72, 0.18), emission_str=12.0)
mat_led_dim = _tt_make_pbr("TT_LedDim", (0.05, 0.06, 0.08), roughness=0.4)
mat_cartridge = _tt_make_pbr("TT_CartridgeMat", (0.09, 0.10, 0.13), metallic=0.68, roughness=0.28)
mat_cart_accent = _tt_make_pbr("TT_CartridgeAccent", (0.0, 0.75, 0.95), metallic=0.35, roughness=0.25)
mat_stylus_tip = _tt_make_pbr("TT_StylusTip", (0.0, 0.92, 1.0), emission_col=(0.0, 0.92, 1.0), emission_str=6.0)
mat_neon_strip = _tt_make_pbr("TT_NeonStripMat", tt_neon_color, metallic=0.0, roughness=0.15, emission_col=tt_neon_color, emission_str=5.2)

# Vinyl Record Shader (concentric micro-grooves + silent track bands + clearcoat sheen)
mat_vinyl = bpy.data.materials.new("TT_VinylMat")
mat_vinyl.use_nodes = True
v_nt = mat_vinyl.node_tree
v_bsdf = v_nt.nodes.get("Principled BSDF")
v_bsdf.inputs["Base Color"].default_value = (0.004, 0.004, 0.006, 1.0)
v_bsdf.inputs["Metallic"].default_value = 0.0
if "Specular IOR Level" in v_bsdf.inputs:
    v_bsdf.inputs["Specular IOR Level"].default_value = 0.45
if "Coat Weight" in v_bsdf.inputs:
    v_bsdf.inputs["Coat Weight"].default_value = 0.28
if "Coat Roughness" in v_bsdf.inputs:
    v_bsdf.inputs["Coat Roughness"].default_value = 0.11
if "Anisotropic" in v_bsdf.inputs:
    v_bsdf.inputs["Anisotropic"].default_value = 0.72

v_texc = v_nt.nodes.new("ShaderNodeTexCoord")
v_sep = v_nt.nodes.new("ShaderNodeSeparateXYZ")
v_nt.links.new(v_texc.outputs["Object"], v_sep.inputs["Vector"])

v_sqx = v_nt.nodes.new("ShaderNodeMath"); v_sqx.operation = 'MULTIPLY'
v_sqy = v_nt.nodes.new("ShaderNodeMath"); v_sqy.operation = 'MULTIPLY'
v_nt.links.new(v_sep.outputs["X"], v_sqx.inputs[0]); v_nt.links.new(v_sep.outputs["X"], v_sqx.inputs[1])
v_nt.links.new(v_sep.outputs["Y"], v_sqy.inputs[0]); v_nt.links.new(v_sep.outputs["Y"], v_sqy.inputs[1])
v_sum = v_nt.nodes.new("ShaderNodeMath"); v_sum.operation = 'ADD'
v_nt.links.new(v_sqx.outputs["Value"], v_sum.inputs[0]); v_nt.links.new(v_sqy.outputs["Value"], v_sum.inputs[1])
v_rad = v_nt.nodes.new("ShaderNodeMath"); v_rad.operation = 'SQRT'
v_nt.links.new(v_sum.outputs["Value"], v_rad.inputs[0])

v_mul_hi = v_nt.nodes.new("ShaderNodeMath"); v_mul_hi.operation = 'MULTIPLY'
v_mul_hi.inputs[1].default_value = 880.0
v_nt.links.new(v_rad.outputs["Value"], v_mul_hi.inputs[0])
v_sin_hi = v_nt.nodes.new("ShaderNodeMath"); v_sin_hi.operation = 'SINE'
v_nt.links.new(v_mul_hi.outputs["Value"], v_sin_hi.inputs[0])

v_mul_lo = v_nt.nodes.new("ShaderNodeMath"); v_mul_lo.operation = 'MULTIPLY'
v_mul_lo.inputs[1].default_value = 38.0
v_nt.links.new(v_rad.outputs["Value"], v_mul_lo.inputs[0])
v_sin_lo = v_nt.nodes.new("ShaderNodeMath"); v_sin_lo.operation = 'SINE'
v_nt.links.new(v_mul_lo.outputs["Value"], v_sin_lo.inputs[0])

v_mul_lo_w = v_nt.nodes.new("ShaderNodeMath"); v_mul_lo_w.operation = 'MULTIPLY'
v_mul_lo_w.inputs[1].default_value = 0.4
v_nt.links.new(v_sin_lo.outputs["Value"], v_mul_lo_w.inputs[0])

v_mix_g = v_nt.nodes.new("ShaderNodeMath"); v_mix_g.operation = 'ADD'
v_nt.links.new(v_sin_hi.outputs["Value"], v_mix_g.inputs[0])
v_nt.links.new(v_mul_lo_w.outputs["Value"], v_mix_g.inputs[1])

v_map_r = v_nt.nodes.new("ShaderNodeMapRange")
v_map_r.inputs["From Min"].default_value = -1.4
v_map_r.inputs["From Max"].default_value = 1.4
v_map_r.inputs["To Min"].default_value = 0.16
v_map_r.inputs["To Max"].default_value = 0.30
v_nt.links.new(v_mix_g.outputs["Value"], v_map_r.inputs["Value"])
v_nt.links.new(v_map_r.outputs["Result"], v_bsdf.inputs["Roughness"])

v_bump = v_nt.nodes.new("ShaderNodeBump")
v_bump.inputs["Strength"].default_value = 0.085
v_bump.inputs["Distance"].default_value = 0.002
v_nt.links.new(v_mix_g.outputs["Value"], v_bump.inputs["Height"])
v_nt.links.new(v_bump.outputs["Normal"], v_bsdf.inputs["Normal"])

# Label Material (Dynamic Image Texture)
mat_label = bpy.data.materials.new("TT_LabelMat")
mat_label.use_nodes = True
l_nt = mat_label.node_tree
l_nt.nodes.clear()
l_out = l_nt.nodes.new("ShaderNodeOutputMaterial")
l_bsdf = l_nt.nodes.new("ShaderNodeBsdfPrincipled")
l_bsdf.inputs["Roughness"].default_value = 0.56
if "Specular IOR Level" in l_bsdf.inputs:
    l_bsdf.inputs["Specular IOR Level"].default_value = 0.22
l_tex = l_nt.nodes.new("ShaderNodeTexImage")
l_tex.extension = 'CLIP'
l_uv = l_nt.nodes.new("ShaderNodeTexCoord")
l_nt.links.new(l_uv.outputs["UV"], l_tex.inputs["Vector"])
if tt_label_frames:
    first_lbl = tt_label_frames.get(1) or next(iter(tt_label_frames.values()))
    l_tex.image = bpy.data.images.load(first_lbl, check_existing=False)
    l_nt.links.new(l_tex.outputs["Color"], l_bsdf.inputs["Base Color"])
    if "Emission Color" in l_bsdf.inputs:
        l_nt.links.new(l_tex.outputs["Color"], l_bsdf.inputs["Emission Color"])
        l_bsdf.inputs["Emission Strength"].default_value = 0.65
else:
    l_bsdf.inputs["Base Color"].default_value = (0.06, 0.08, 0.12, 1.0)
l_nt.links.new(l_bsdf.outputs["BSDF"], l_out.inputs["Surface"])

# --- GEOMETRY ---
PLATTER_X = -0.34
PLATTER_Y = 0.0

def _tt_add_rounded_box(name, cx, cy, cz, sx, sy, sz, radius=0.14, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = (cx, cy, cz)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = radius
    bev.segments = 5
    bev.limit_method = 'ANGLE'
    if mat:
        obj.data.materials.append(mat)
    return obj

# Backdrop: either 3D Starfield Shell or Studio Tabletop
if tt_has_starfield:
    star_mats = [
        _tt_make_pbr("TT_StarWhite", (1.0, 1.0, 1.0), emission_col=(1.0, 0.99, 0.96), emission_str=5.5),
        _tt_make_pbr("TT_StarCyan", (0.45, 0.88, 1.0), emission_col=(0.45, 0.88, 1.0), emission_str=4.5),
        _tt_make_pbr("TT_StarAmber", (1.0, 0.76, 0.42), emission_col=(1.0, 0.76, 0.42), emission_str=4.5),
        _tt_make_pbr("TT_StarBlue", (0.50, 0.65, 1.0), emission_col=(0.50, 0.65, 1.0), emission_str=3.8),
    ]
    star_bm = bmesh.new()
    star_rng = random.Random(c_seed * 997 + 17)
    for _ in range(2600):
        # Place stars on a spherical shell strictly outside camera orbit (r >= 16.0)
        u = star_rng.uniform(-1.0, 1.0)
        phi = star_rng.uniform(0.0, 2.0 * math.pi)
        s_lat = math.sqrt(max(0.0, 1.0 - u * u))
        r_dist = star_rng.uniform(16.0, 44.0)
        sx = PLATTER_X + r_dist * s_lat * math.cos(phi)
        sy = PLATTER_Y + r_dist * s_lat * math.sin(phi)
        sz = r_dist * u
        rad = star_rng.choices([0.016, 0.026, 0.040, 0.062], weights=[55, 28, 13, 4])[0] * (r_dist / 22.0)
        m_idx = star_rng.choices([0, 1, 2, 3], weights=[52, 20, 14, 14])[0]
        res = bmesh.ops.create_icosphere(star_bm, subdivisions=2, radius=rad)
        bmesh.ops.translate(star_bm, vec=(sx, sy, sz), verts=res["verts"])
        for vert in res["verts"]:
            for f in vert.link_faces:
                f.material_index = m_idx
    star_mesh = bpy.data.meshes.new("TT_StarfieldMesh")
    star_bm.to_mesh(star_mesh)
    star_bm.free()
    star_obj = bpy.data.objects.new("TT_Starfield", star_mesh)
    scene.collection.objects.link(star_obj)
    for sm in star_mats:
        star_obj.data.materials.append(sm)
else:
    bpy.ops.mesh.primitive_plane_add(size=64.0, location=(0.0, 0.0, -0.40))
    tt_table = bpy.context.active_object
    tt_table.name = "TT_StudioTable"
    tt_table.data.materials.append(mat_table)

for fx, fy in [(-1.95, -1.45), (1.95, -1.45), (-1.95, 1.45), (1.95, 1.45)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.16, depth=0.06, location=(fx, fy, -0.37))
    bpy.context.active_object.data.materials.append(mat_rubber)

# Turntable Plinth & Well
_tt_add_rounded_box("TT_Plinth", 0.0, 0.0, -0.18, 4.66, 3.58, 0.34, radius=0.06, mat=mat_plinth)
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=1.60, depth=0.04, location=(PLATTER_X, PLATTER_Y, -0.02))
bpy.context.active_object.data.materials.append(mat_well)

# Neon Strip 1: Under the turntable plinth base perimeter
if "under_base" in tt_neon_strips:
    ub_curve = bpy.data.curves.new("TT_NeonUnderBaseCurve", type='CURVE')
    ub_curve.dimensions = '3D'
    ub_curve.bevel_depth = 0.026
    ub_curve.bevel_resolution = 6
    ub_sp = ub_curve.splines.new('POLY')
    bx_h, by_h, b_rad = 2.345, 1.805, 0.09
    corners = [
        (-bx_h + b_rad, -by_h), (bx_h - b_rad, -by_h), (bx_h, -by_h + b_rad),
        (bx_h, by_h - b_rad), (bx_h - b_rad, by_h), (-bx_h + b_rad, by_h),
        (-bx_h, by_h - b_rad), (-bx_h, -by_h + b_rad),
    ]
    ub_sp.points.add(len(corners) - 1)
    for idx, (cx_p, cy_p) in enumerate(corners):
        ub_sp.points[idx].co = (cx_p, cy_p, -0.345, 1.0)
    ub_sp.use_cyclic_u = True
    ub_obj = bpy.data.objects.new("TT_NeonUnderBase", ub_curve)
    scene.collection.objects.link(ub_obj)
    ub_obj.data.materials.append(mat_neon_strip)
    if not tt_has_starfield:
        for lx, ly in [(-2.36, 0.0), (2.36, 0.0), (0.0, -1.82), (0.0, 1.82)]:
            ub_lt = bpy.data.lights.new("TT_UnderBaseLight", type='POINT')
            ub_lt.energy = 28.0
            ub_lt.color = tt_neon_color
            ub_lt.shadow_soft_size = 0.35
            ub_lt_obj = bpy.data.objects.new("TT_UnderBaseLight", ub_lt)
            scene.collection.objects.link(ub_lt_obj)
            ub_lt_obj.location = (lx, ly, -0.33)

# Rotating Platter Pivot
platter_pivot = bpy.data.objects.new("TT_PlatterPivot", None)
scene.collection.objects.link(platter_pivot)
platter_pivot.location = (PLATTER_X, PLATTER_Y, 0.0)

bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=1.55, depth=0.075, location=(0.0, 0.0, 0.002))
platter = bpy.context.active_object
platter.parent = platter_pivot
platter.data.materials.append(mat_aluminum)

# Strobe dots (4 staggered rings)
strobe_bm = bmesh.new()
for row_i, (r_dot, z_dot, n_dots) in enumerate([
    (1.552, 0.024, 72),
    (1.556, 0.010, 72),
    (1.560, -0.004, 72),
    (1.564, -0.018, 36),
]):
    ang_off = (math.pi / n_dots) if (row_i % 2 == 1) else 0.0
    for d_i in range(n_dots):
        a = ang_off + 2.0 * math.pi * d_i / n_dots
        dx = r_dot * math.cos(a)
        dy = r_dot * math.sin(a)
        res = bmesh.ops.create_icosphere(strobe_bm, subdivisions=1, radius=0.010 if row_i < 3 else 0.014)
        bmesh.ops.translate(strobe_bm, vec=(dx, dy, z_dot), verts=res["verts"])
strobe_mesh = bpy.data.meshes.new("TT_StrobeDotsMesh")
strobe_bm.to_mesh(strobe_mesh)
strobe_bm.free()
strobe_obj = bpy.data.objects.new("TT_StrobeDots", strobe_mesh)
scene.collection.objects.link(strobe_obj)
strobe_obj.parent = platter_pivot
strobe_obj.data.materials.append(mat_strobe_dot)

bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=1.505, depth=0.014, location=(0.0, 0.0, 0.044))
slipmat = bpy.context.active_object
slipmat.parent = platter_pivot
slipmat.data.materials.append(mat_rubber)

# Neon Strip 2: Above the platter, below/framing the vinyl record rim
if "under_record" in tt_neon_strips:
    ur_curve = bpy.data.curves.new("TT_NeonUnderRecordCurve", type='CURVE')
    ur_curve.dimensions = '3D'
    ur_curve.bevel_depth = 0.011
    ur_curve.bevel_resolution = 6
    ur_sp = ur_curve.splines.new('POLY')
    n_ur = 128
    r_ur = 1.516
    ur_sp.points.add(n_ur - 1)
    for idx in range(n_ur):
        ang = 2.0 * math.pi * idx / n_ur
        ur_sp.points[idx].co = (r_ur * math.cos(ang), r_ur * math.sin(ang), 0.047, 1.0)
    ur_sp.use_cyclic_u = True
    ur_obj = bpy.data.objects.new("TT_NeonUnderRecord", ur_curve)
    scene.collection.objects.link(ur_obj)
    ur_obj.parent = platter_pivot
    ur_obj.data.materials.append(mat_neon_strip)
    for ang_deg in (45.0, 165.0, 285.0):
        ar = math.radians(ang_deg)
        ur_lt = bpy.data.lights.new("TT_UnderRecordLight", type='POINT')
        ur_lt.energy = 8.0
        ur_lt.color = tt_neon_color
        ur_lt.shadow_soft_size = 0.15
        ur_lt_obj = bpy.data.objects.new("TT_UnderRecordLight", ur_lt)
        scene.collection.objects.link(ur_lt_obj)
        ur_lt_obj.location = (PLATTER_X + 1.54 * math.cos(ar), PLATTER_Y + 1.54 * math.sin(ar), 0.068)

bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=1.485, depth=0.016, location=(0.0, 0.0, 0.056))
vinyl = bpy.context.active_object
vinyl.name = "TT_VinylRecord"
vinyl.parent = platter_pivot
vinyl.data.materials.append(mat_vinyl)

bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.685, depth=0.002, location=(0.0, 0.0, 0.0642))
deadwax = bpy.context.active_object
deadwax.parent = platter_pivot
deadwax.data.materials.append(_tt_make_pbr("TT_DeadwaxMat", (0.006, 0.006, 0.009), metallic=0.0, roughness=0.08, coat=0.5, coat_rough=0.05))

# Center Label Disc (planar UV-mapped 1:1)
R_LABEL = 0.625
lbl_bm = bmesh.new()
uv_layer = lbl_bm.loops.layers.uv.new("UVMap")
n_seg = 128
center_v = lbl_bm.verts.new((0.0, 0.0, 0.0))
ring_vs = [
    lbl_bm.verts.new((R_LABEL * math.cos(2.0 * math.pi * i / n_seg), R_LABEL * math.sin(2.0 * math.pi * i / n_seg), 0.0))
    for i in range(n_seg)
]
for i in range(n_seg):
    v1 = ring_vs[i]
    v2 = ring_vs[(i + 1) % n_seg]
    f = lbl_bm.faces.new([center_v, v1, v2])
    for loop in f.loops:
        vx, vy = loop.vert.co.x, loop.vert.co.y
        loop[uv_layer].uv = (0.5 + vx / (2.0 * R_LABEL), 0.5 + vy / (2.0 * R_LABEL))
lbl_mesh = bpy.data.meshes.new("TT_RecordLabelMesh")
lbl_bm.to_mesh(lbl_mesh)
lbl_bm.free()
label_obj = bpy.data.objects.new("TT_RecordLabel", lbl_mesh)
scene.collection.objects.link(label_obj)
label_obj.parent = platter_pivot
label_obj.location = (0.0, 0.0, 0.066)
label_obj.data.materials.append(mat_label)

# Center Chrome Spindle
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.036, depth=0.12, location=(PLATTER_X, PLATTER_Y, 0.07))
bpy.context.active_object.data.materials.append(mat_chrome)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.036, location=(PLATTER_X, PLATTER_Y, 0.13))
bpy.context.active_object.data.materials.append(mat_chrome)

# Turntable Controls
_tt_add_rounded_box("TT_StrobeHousing", -1.96, -1.16, 0.025, 0.24, 0.24, 0.09, radius=0.025, mat=mat_dark_metal)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.085, depth=0.08, location=(-1.96, -1.16, 0.075))
bpy.context.active_object.data.materials.append(mat_aluminum)
_tt_add_rounded_box("TT_StrobeLens", -1.83, -1.12, 0.035, 0.04, 0.12, 0.045, radius=0.008, mat=mat_led_red)

_tt_add_rounded_box("TT_StartStopBtn", -1.94, -1.48, 0.012, 0.34, 0.22, 0.045, radius=0.015, mat=mat_aluminum)
_tt_add_rounded_box("TT_Btn33", -1.59, -1.51, 0.010, 0.18, 0.14, 0.035, radius=0.012, mat=mat_dark_metal)
_tt_add_rounded_box("TT_Btn33Led", -1.59, -1.455, 0.029, 0.11, 0.018, 0.008, radius=0.002, mat=mat_led_cyan)
_tt_add_rounded_box("TT_Btn45", -1.36, -1.51, 0.010, 0.18, 0.14, 0.035, radius=0.012, mat=mat_dark_metal)
_tt_add_rounded_box("TT_Btn45Led", -1.36, -1.455, 0.029, 0.11, 0.018, 0.008, radius=0.002, mat=mat_led_dim)

bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.055, depth=0.14, location=(1.04, -1.48, 0.06))
bpy.context.active_object.data.materials.append(mat_dark_metal)
_tt_add_rounded_box("TT_StylusTargetLed", 1.00, -1.44, 0.11, 0.028, 0.028, 0.022, radius=0.004, mat=mat_led_amber)

_tt_add_rounded_box("TT_PitchPlate", 1.98, -0.78, -0.002, 0.36, 1.48, 0.02, radius=0.02, mat=mat_dark_metal)
_tt_add_rounded_box("TT_PitchSlot", 1.98, -0.78, 0.009, 0.035, 1.18, 0.012, radius=0.005, mat=mat_well)
for ti in range(-6, 7):
    ty = -0.78 + ti * 0.085
    tw = 0.08 if ti == 0 else (0.055 if ti % 3 == 0 else 0.035)
    _tt_add_rounded_box(f"TT_PitchTick_{{ti}}", 1.88, ty, 0.010, tw, 0.010, 0.005, radius=0.001, mat=mat_aluminum)
    _tt_add_rounded_box(f"TT_PitchTickR_{{ti}}", 2.08, ty, 0.010, tw, 0.010, 0.005, radius=0.001, mat=mat_aluminum)
_tt_add_rounded_box("TT_PitchKnob", 1.98, -0.78, 0.045, 0.17, 0.12, 0.055, radius=0.012, mat=mat_aluminum)
_tt_add_rounded_box("TT_PitchQuartzLed", 1.98, -0.78, 0.074, 0.14, 0.014, 0.006, radius=0.002, mat=mat_led_green)

bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.19, depth=0.04, location=(1.58, 1.44, 0.005))
bpy.context.active_object.data.materials.append(mat_aluminum)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.055, depth=0.05, location=(1.58, 1.44, 0.006))
bpy.context.active_object.data.materials.append(mat_well)
_tt_add_rounded_box("TT_ModelBadge", 1.44, -1.52, 0.003, 0.56, 0.16, 0.016, radius=0.012, mat=mat_dark_metal)

# Tonearm Assembly (Baerwald -21.5 deg tangent alignment)
ARM_PIVOT_X = 1.58
ARM_PIVOT_Y = 0.88
ARM_Z = 0.13
D_PIVOT = math.hypot(ARM_PIVOT_X - PLATTER_X, ARM_PIVOT_Y - PLATTER_Y)
L_ARM = 2.24
HEADSHELL_OFFSET_DEG = -21.5
OFFSET_RAD = math.radians(HEADSHELL_OFFSET_DEG)

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.44, depth=0.04, location=(ARM_PIVOT_X, ARM_PIVOT_Y, 0.008))
bpy.context.active_object.data.materials.append(mat_dark_metal)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.34, depth=0.05, location=(ARM_PIVOT_X, ARM_PIVOT_Y, 0.025))
bpy.context.active_object.data.materials.append(mat_aluminum)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.095, depth=0.055, location=(ARM_PIVOT_X + 0.28, ARM_PIVOT_Y - 0.16, 0.032))
bpy.context.active_object.data.materials.append(mat_aluminum)

arm_pivot = bpy.data.objects.new("TT_TonearmPivot", None)
scene.collection.objects.link(arm_pivot)
arm_pivot.location = (ARM_PIVOT_X, ARM_PIVOT_Y, ARM_Z)

_tt_add_rounded_box("TT_GimbalHousing", 0.0, 0.0, -0.01, 0.22, 0.24, 0.14, radius=0.02, mat=mat_aluminum).parent = arm_pivot
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.055, depth=0.08, location=(0.0, 0.0, -0.08))
gimbal_post = bpy.context.active_object
gimbal_post.parent = arm_pivot
gimbal_post.data.materials.append(mat_dark_metal)

bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.115, depth=0.22, location=(0.34, 0.0, 0.0), rotation=(0.0, math.pi / 2.0, 0.0))
cw = bpy.context.active_object
cw.parent = arm_pivot
cw.data.materials.append(mat_chrome)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.120, depth=0.05, location=(0.24, 0.0, 0.0), rotation=(0.0, math.pi / 2.0, 0.0))
cw_ring = bpy.context.active_object
cw_ring.parent = arm_pivot
cw_ring.data.materials.append(mat_dark_metal)

STYLUS_FWD = 0.33
hs_dir_x = -math.cos(OFFSET_RAD)
hs_dir_y = -math.sin(OFFSET_RAD)
HS_MOUNT_X = -L_ARM - STYLUS_FWD * hs_dir_x
HS_MOUNT_Y = 0.0 - STYLUS_FWD * hs_dir_y
HS_MOUNT_Z = -0.012

curve_data = bpy.data.curves.new("TT_S_TonearmCurve", type='CURVE')
curve_data.dimensions = '3D'
curve_data.bevel_depth = 0.023
curve_data.bevel_resolution = 8
spline = curve_data.splines.new('BEZIER')
pts = [
    ((0.20, 0.0, 0.0), (0.05, 0.0, 0.0), (0.32, 0.0, 0.0)),
    ((-0.68, -0.18, 0.0), (-0.35, -0.15, 0.0), (-1.05, -0.22, 0.0)),
    ((-1.48, -0.24, -0.006), (-1.28, -0.26, -0.004), (-1.70, -0.21, -0.009)),
    ((HS_MOUNT_X, HS_MOUNT_Y, HS_MOUNT_Z),
     (HS_MOUNT_X - 0.16 * hs_dir_x, HS_MOUNT_Y - 0.16 * hs_dir_y, HS_MOUNT_Z + 0.003),
     (HS_MOUNT_X + 0.06 * hs_dir_x, HS_MOUNT_Y + 0.06 * hs_dir_y, HS_MOUNT_Z)),
]
spline.bezier_points.add(len(pts) - 1)
for idx, (co, hl, hr) in enumerate(pts):
    bp = spline.bezier_points[idx]
    bp.co = co
    bp.handle_left = hl
    bp.handle_right = hr
    bp.handle_left_type = 'FREE'
    bp.handle_right_type = 'FREE'
arm_tube = bpy.data.objects.new("TT_TonearmTube", curve_data)
scene.collection.objects.link(arm_tube)
arm_tube.parent = arm_pivot
arm_tube.data.materials.append(mat_chrome)

# Neon Strip 3: Glowing neon strip running underneath the full length of the tonearm & headshell
if "under_arm" in tt_neon_strips:
    ua_curve = bpy.data.curves.new("TT_NeonUnderArmCurve", type='CURVE')
    ua_curve.dimensions = '3D'
    ua_curve.bevel_depth = 0.028
    ua_curve.bevel_resolution = 6
    ua_sp = ua_curve.splines.new('BEZIER')
    ua_z_off = -0.022
    ua_pts = [
        ((0.18, 0.0, ua_z_off), (0.04, 0.0, ua_z_off), (0.30, 0.0, ua_z_off)),
        ((-0.68, -0.18, ua_z_off), (-0.35, -0.15, ua_z_off), (-1.05, -0.22, ua_z_off)),
        ((-1.48, -0.24, ua_z_off - 0.006), (-1.28, -0.26, ua_z_off - 0.004), (-1.70, -0.21, ua_z_off - 0.009)),
        ((HS_MOUNT_X, HS_MOUNT_Y, HS_MOUNT_Z + ua_z_off),
         (HS_MOUNT_X - 0.16 * hs_dir_x, HS_MOUNT_Y - 0.16 * hs_dir_y, HS_MOUNT_Z + ua_z_off + 0.002),
         (HS_MOUNT_X + 0.10 * hs_dir_x, HS_MOUNT_Y + 0.10 * hs_dir_y, HS_MOUNT_Z + ua_z_off)),
        ((HS_MOUNT_X + 0.24 * hs_dir_x, HS_MOUNT_Y + 0.24 * hs_dir_y, HS_MOUNT_Z + ua_z_off - 0.004),
         (HS_MOUNT_X + 0.18 * hs_dir_x, HS_MOUNT_Y + 0.18 * hs_dir_y, HS_MOUNT_Z + ua_z_off - 0.002),
         (HS_MOUNT_X + 0.30 * hs_dir_x, HS_MOUNT_Y + 0.30 * hs_dir_y, HS_MOUNT_Z + ua_z_off - 0.005)),
    ]
    ua_sp.bezier_points.add(len(ua_pts) - 1)
    for idx, (co, hl, hr) in enumerate(ua_pts):
        bp = ua_sp.bezier_points[idx]
        bp.co = co
        bp.handle_left = hl
        bp.handle_right = hr
        bp.handle_left_type = 'FREE'
        bp.handle_right_type = 'FREE'
    ua_obj = bpy.data.objects.new("TT_NeonUnderArm", ua_curve)
    scene.collection.objects.link(ua_obj)
    ua_obj.parent = arm_pivot
    ua_obj.data.materials.append(mat_neon_strip)
    # Soft local lights under the arm casting neon glow onto the spinning vinyl grooves below
    for l_pos in [(-0.75, -0.18, -0.045), (-1.52, -0.24, -0.048), (-2.08, -0.06, -0.052)]:
        ua_lt = bpy.data.lights.new("TT_UnderArmLight", type='POINT')
        ua_lt.energy = 8.5
        ua_lt.color = tt_neon_color
        ua_lt.shadow_soft_size = 0.08
        ua_lt_obj = bpy.data.objects.new("TT_UnderArmLight", ua_lt)
        scene.collection.objects.link(ua_lt_obj)
        ua_lt_obj.parent = arm_pivot
        ua_lt_obj.location = l_pos

headshell_pivot = bpy.data.objects.new("TT_HeadshellMount", None)
scene.collection.objects.link(headshell_pivot)
headshell_pivot.parent = arm_pivot
headshell_pivot.location = (HS_MOUNT_X, HS_MOUNT_Y, HS_MOUNT_Z)
headshell_pivot.rotation_euler = (0.0, 0.0, OFFSET_RAD)

bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.034, depth=0.05, location=(-0.02, 0.0, 0.0), rotation=(0.0, math.pi / 2.0, 0.0))
collar = bpy.context.active_object
collar.parent = headshell_pivot
collar.data.materials.append(mat_chrome)

hs_body = _tt_add_rounded_box("TT_HeadshellBody", -0.15, 0.0, 0.0, 0.24, 0.092, 0.022, radius=0.005, mat=mat_dark_metal)
hs_body.parent = headshell_pivot
for sy_screw in (-0.024, 0.024):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.010, depth=0.012, location=(-0.19, sy_screw, 0.012))
    scr = bpy.context.active_object
    scr.parent = headshell_pivot
    scr.data.materials.append(mat_chrome)

hs_lift = _tt_add_rounded_box("TT_FingerLift", -0.19, -0.068, 0.004, 0.09, 0.055, 0.010, radius=0.003, mat=mat_aluminum)
hs_lift.parent = headshell_pivot
cart = _tt_add_rounded_box("TT_Cartridge", -0.23, 0.0, -0.024, 0.16, 0.074, 0.036, radius=0.005, mat=mat_cartridge)
cart.parent = headshell_pivot
cart_front = _tt_add_rounded_box("TT_CartridgeFront", -0.305, 0.0, -0.028, 0.045, 0.062, 0.028, radius=0.004, mat=mat_cart_accent)
cart_front.parent = headshell_pivot
tip_dot = _tt_add_rounded_box("TT_StylusLed", -0.27, 0.0, 0.012, 0.045, 0.014, 0.006, radius=0.002, mat=mat_stylus_tip)
tip_dot.parent = headshell_pivot

cant_bm = bmesh.new()
bmesh.ops.create_cone(cant_bm, cap_ends=True, segments=12, radius1=0.006, radius2=0.0025, depth=0.055)
cant_mesh = bpy.data.meshes.new("TT_CantileverMesh")
cant_bm.to_mesh(cant_mesh)
cant_bm.free()
cant_obj = bpy.data.objects.new("TT_Cantilever", cant_mesh)
scene.collection.objects.link(cant_obj)
cant_obj.parent = headshell_pivot
cant_obj.location = (-0.315, 0.0, -0.041)
cant_obj.rotation_euler = (0.0, math.radians(-58.0), 0.0)
cant_obj.data.materials.append(mat_chrome)

bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.006, radius2=0.001, depth=0.014, location=(-0.330, 0.0, -0.049), rotation=(math.pi, 0.0, 0.0))
needle = bpy.context.active_object
needle.parent = headshell_pivot
needle.data.materials.append(mat_chrome)

# --- STUDIO LIGHTING ---
key_data = bpy.data.lights.new("TT_KeyLight", type='AREA')
key_data.energy = 850.0
key_data.size = 1.8
key_data.color = (1.0, 0.96, 0.92)
key_obj = bpy.data.objects.new("TT_KeyLight", key_data)
scene.collection.objects.link(key_obj)
key_obj.location = (-4.6, 4.0, 3.2)
key_obj.rotation_euler = (mathutils.Vector((PLATTER_X, 0.0, 0.0)) - key_obj.location).to_track_quat('-Z', 'Y').to_euler()

rim_data = bpy.data.lights.new("TT_RimLight", type='AREA')
rim_data.energy = 720.0
rim_data.size = 2.0
rim_data.color = (0.68, 0.88, 1.0)
rim_obj = bpy.data.objects.new("TT_RimLight", rim_data)
scene.collection.objects.link(rim_obj)
rim_obj.location = (4.2, -3.8, 3.0)
rim_obj.rotation_euler = (mathutils.Vector((PLATTER_X, 0.0, 0.0)) - rim_obj.location).to_track_quat('-Z', 'Y').to_euler()

fill_data = bpy.data.lights.new("TT_TopFill", type='AREA')
fill_data.energy = 230.0
fill_data.size = 4.4
fill_data.color = (0.94, 0.96, 1.0)
fill_obj = bpy.data.objects.new("TT_TopFill", fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.location = (0.0, 0.0, 6.8)
fill_obj.rotation_euler = (0.0, 0.0, 0.0)

strobe_lt = bpy.data.lights.new("TT_StrobeLight", type='POINT')
strobe_lt.energy = 22.0
strobe_lt.color = (1.0, 0.22, 0.04)
strobe_lt.shadow_soft_size = 0.05
strobe_lt_obj = bpy.data.objects.new("TT_StrobeLight", strobe_lt)
scene.collection.objects.link(strobe_lt_obj)
strobe_lt_obj.location = (-1.73, -1.04, 0.14)

tgt_lt = bpy.data.lights.new("TT_TargetLight", type='POINT')
tgt_lt.energy = 8.0
tgt_lt.color = (1.0, 0.72, 0.22)
tgt_lt.shadow_soft_size = 0.03
tgt_lt_obj = bpy.data.objects.new("TT_TargetLight", tgt_lt)
scene.collection.objects.link(tgt_lt_obj)
tgt_lt_obj.location = (0.96, -1.36, 0.16)

# --- PLATTER 33 1/3 RPM ROTATION & TONEARM TRACKING ANIMATION ---
fps_val = float(max(1, scene.render.fps))
seg_dur = (total_f - 1) / fps_val
omega_rad_per_sec = math.radians(200.0)  # 33.333 RPM = 200 deg/sec clockwise (-Z)

platter_pivot.rotation_euler = (0.0, 0.0, -tt_start_time * omega_rad_per_sec)
platter_pivot.keyframe_insert('rotation_euler', frame=1)
platter_pivot.rotation_euler = (0.0, 0.0, -(tt_start_time + seg_dur) * omega_rad_per_sec)
platter_pivot.keyframe_insert('rotation_euler', frame=total_f)
_tt_set_linear(platter_pivot, 'rotation_euler')

base_arm_bearing = math.atan2(PLATTER_Y - ARM_PIVOT_Y, PLATTER_X - ARM_PIVOT_X)
def _tt_arm_dir_at_tau(tau_val):
    r_g = 1.40 - max(0.0, min(1.0, tau_val)) * (1.40 - 0.74)
    cos_a = max(-1.0, min(1.0, (D_PIVOT * D_PIVOT + L_ARM * L_ARM - r_g * r_g) / (2.0 * D_PIVOT * L_ARM)))
    return base_arm_bearing + math.acos(cos_a)

arm_dir_start = _tt_arm_dir_at_tau(tt_tau_start)
arm_dir_end = _tt_arm_dir_at_tau(tt_tau_end)
arm_pivot.rotation_euler = (0.0, 0.0, arm_dir_start - math.pi)
arm_pivot.keyframe_insert('rotation_euler', frame=1)
arm_pivot.rotation_euler = (0.0, 0.0, arm_dir_end - math.pi)
arm_pivot.keyframe_insert('rotation_euler', frame=total_f)
_tt_set_linear(arm_pivot, 'rotation_euler')

# --- CAMERA RIG & MODES ---
for c_old in list(cam.constraints):
    cam.constraints.remove(c_old)
cam_data.sensor_width = 36.0
cam_data.clip_start = 0.05
cam_data.clip_end = 100.0
platter_vec = mathutils.Vector((PLATTER_X, PLATTER_Y, 0.066))

def _tt_aim_world(pos, look_at, lens=65.0):
    cam_data.lens = lens
    cam.location = pos
    direction = mathutils.Vector(look_at) - mathutils.Vector(pos)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def _tt_stylus_vectors(arm_dir):
    sx = ARM_PIVOT_X + L_ARM * math.cos(arm_dir)
    sy = ARM_PIVOT_Y + L_ARM * math.sin(arm_dir)
    s_pos = mathutils.Vector((sx, sy, 0.064))
    c_ang = arm_dir + OFFSET_RAD
    fwd_tan = mathutils.Vector((math.cos(c_ang), math.sin(c_ang), 0.0))
    rad_out = s_pos - platter_vec
    rad_out.z = 0.0
    rad_out.normalize()
    return s_pos, fwd_tan, rad_out

if tt_cam_mode == "top":
    # Slightly wider framing when starfield is active so stars frame the floating turntable
    cam_data.lens = 62.0 if tt_has_starfield else 78.0
    cam.location = (0.0, 0.0, 11.4)
    cam.rotation_euler = (0.0, 0.0, 0.0)

elif tt_cam_mode == "angled_tilt":
    az = tt_rng.uniform(-math.pi * 0.85, math.pi * 0.25)
    tilt_deg = tt_rng.uniform(24.0, 38.0) if tt_has_starfield else tt_rng.uniform(22.0, 35.0)
    dist = tt_rng.uniform(8.2, 9.6) if tt_has_starfield else tt_rng.uniform(7.6, 8.8)
    tilt_rad = math.radians(tilt_deg)
    cam_pos = (
        PLATTER_X + 0.14 + dist * math.sin(tilt_rad) * math.cos(az),
        PLATTER_Y + dist * math.sin(tilt_rad) * math.sin(az),
        0.06 + dist * math.cos(tilt_rad),
    )
    _tt_aim_world(cam_pos, (PLATTER_X + 0.14, PLATTER_Y, 0.04), lens=54.0 if tt_has_starfield else 60.0)

elif tt_cam_mode == "center_orbit":
    tt_orbit_pivot = bpy.data.objects.new("TT_CenterOrbitPivot", None)
    scene.collection.objects.link(tt_orbit_pivot)
    tt_orbit_pivot.location = platter_vec

    target.location = platter_vec
    cam.parent = tt_orbit_pivot
    con = cam.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'

    cam_data.lens = tt_rng.uniform(50.0, 62.0) if tt_has_starfield else tt_rng.uniform(56.0, 68.0)
    az_start = tt_rng.uniform(-math.pi, math.pi)
    az_sweep = tt_rng.choice([-1.0, 1.0]) * math.radians(tt_rng.uniform(20.0, 42.0))
    r_horiz_0 = tt_rng.uniform(3.2, 4.8) if tt_has_starfield else tt_rng.uniform(2.8, 4.4)
    r_horiz_1 = tt_rng.uniform(3.0, 5.0) if tt_has_starfield else tt_rng.uniform(2.6, 4.6)
    z_elev_0 = tt_rng.uniform(4.8, 6.8)
    z_elev_1 = tt_rng.uniform(4.4, 7.0)

    tt_orbit_pivot.rotation_euler = (0.0, 0.0, az_start)
    tt_orbit_pivot.keyframe_insert('rotation_euler', frame=1)
    tt_orbit_pivot.rotation_euler = (0.0, 0.0, az_start + az_sweep)
    tt_orbit_pivot.keyframe_insert('rotation_euler', frame=total_f)
    _tt_set_linear(tt_orbit_pivot, 'rotation_euler')

    cam.location = (0.0, -r_horiz_0, z_elev_0)
    cam.keyframe_insert('location', frame=1)
    cam.location = (0.0, -r_horiz_1, z_elev_1)
    cam.keyframe_insert('location', frame=total_f)
    _tt_set_linear(cam, 'location')

elif tt_cam_mode == "record_locked":
    cam.parent = platter_pivot
    use_tilted = tt_rng.random() < 0.55
    if use_tilted:
        tilt_rad = math.radians(tt_rng.uniform(18.0, 28.0))
        dist = tt_rng.uniform(6.2, 7.2) if tt_has_starfield else tt_rng.uniform(5.8, 6.8)
        local_pos = mathutils.Vector((0.0, -dist * math.sin(tilt_rad), 0.066 + dist * math.cos(tilt_rad)))
        local_aim = mathutils.Vector((0.0, 0.0, 0.066)) - local_pos
        cam_data.lens = 52.0 if tt_has_starfield else 58.0
        cam.location = local_pos
        cam.rotation_euler = local_aim.to_track_quat('-Z', 'Y').to_euler()
    else:
        cam_data.lens = 58.0 if tt_has_starfield else 68.0
        cam.location = (0.0, 0.0, tt_rng.uniform(7.6, 8.8))
        cam.rotation_euler = (0.0, 0.0, 0.0)

elif tt_cam_mode == "pickup_front":
    cam_data.lens = 44.0
    for f_idx, a_dir in [(1, arm_dir_start), (total_f, arm_dir_end)]:
        s_pos, fwd_tan, rad_out = _tt_stylus_vectors(a_dir)
        c_pos = s_pos + fwd_tan * 0.78 + rad_out * 0.22 + mathutils.Vector((0.0, 0.0, 0.28))
        l_tgt = s_pos - fwd_tan * 0.18 + (platter_vec - s_pos) * 0.24 + mathutils.Vector((0.0, 0.0, 0.04))
        _tt_aim_world(c_pos, l_tgt, lens=44.0)
        cam.keyframe_insert('location', frame=f_idx)
        cam.keyframe_insert('rotation_euler', frame=f_idx)
    _tt_set_linear(cam)

elif tt_cam_mode == "pickup_high":
    cam_data.lens = 40.0
    for f_idx, a_dir in [(1, arm_dir_start), (total_f, arm_dir_end)]:
        s_pos, fwd_tan, rad_out = _tt_stylus_vectors(a_dir)
        c_pos = s_pos + fwd_tan * 1.56 + rad_out * 0.48 + mathutils.Vector((0.0, 0.0, 0.84))
        l_tgt = s_pos - fwd_tan * 0.12 + (platter_vec - s_pos) * 0.52 + mathutils.Vector((0.0, 0.0, 0.03))
        _tt_aim_world(c_pos, l_tgt, lens=40.0)
        cam.keyframe_insert('location', frame=f_idx)
        cam.keyframe_insert('rotation_euler', frame=f_idx)
    _tt_set_linear(cam)

# --- DYNAMIC PER-FRAME RECORD LABEL UPDATER ---
if tt_label_frames and l_tex.image is not None:
    _tt_last_lbl = [l_tex.image.filepath]
    def _tt_frame_label_handler(sc):
        tex_p = tt_label_frames.get(sc.frame_current)
        if tex_p and tex_p != _tt_last_lbl[0]:
            _tt_last_lbl[0] = tex_p
            l_tex.image.filepath = tex_p
            l_tex.image.reload()
    bpy.app.handlers.frame_change_pre.append(_tt_frame_label_handler)
'''
