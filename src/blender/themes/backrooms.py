#!/usr/bin/env python3
"""
The Backrooms & VHS Found-Footage Camcorder Theme
Authentic, brightly lit liminal architecture with procedural wallpaper/carpet/tile shaders,
grid-based interconnected rooms & 90-degree turns, brisk real-time handheld motion, and
rare distant matte-black corner silhouettes.
"""


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    wireframe_flash = ctx.get("wireframe_flash")
    backrooms_meta = dict(ctx.get("backrooms_meta") or {})
    backrooms_assets = dict(ctx.get("backrooms_assets") or {})
    br_bpm = float(backrooms_meta.get("bpm", 120.0) or 120.0)
    br_beat_hits = [float(t) for t in (backrooms_meta.get("beat_hits") or [])]
    br_poster_wave = str(backrooms_assets.get("poster_waveform") or "")
    br_poster_spec = str(backrooms_assets.get("poster_spectrum") or "")
    br_stave_decal = str(backrooms_assets.get("graffiti_stave") or "")
    br_sign_plate = str(backrooms_assets.get("sign_plate") or "")
    br_exit_plate = str(backrooms_assets.get("exit_plate") or "")
    br_clock_face = str(backrooms_assets.get("clock_face") or "")
    br_crt_frames = dict(backrooms_assets.get("crt_frames") or {})
    br_crt_phosphor = str(backrooms_assets.get("phosphor") or "green")
    if wireframe_flash:
        wf_s = int(wireframe_flash[0])
        wf_e = int(wireframe_flash[1])
        wf_attach_helper = '''
def _br_attach_surface(mat, shader_out, wire_color=(1.0, 0.88, 0.32, 1.0), wire_strength=16.0):
    nt = mat.node_tree
    out_n = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
    w_node = nt.nodes.new("ShaderNodeWireframe")
    w_node.inputs["Size"].default_value = 0.018
    w_emis = nt.nodes.new("ShaderNodeEmission")
    w_emis.inputs["Color"].default_value = wire_color
    w_emis.inputs["Strength"].default_value = wire_strength

    w_dark = nt.nodes.new("ShaderNodeEmission")
    w_dark.inputs["Color"].default_value = (0.01, 0.01, 0.01, 1.0)
    w_dark.inputs["Strength"].default_value = 0.0

    w_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(w_node.outputs["Fac"], w_mix.inputs["Fac"])
    nt.links.new(w_dark.outputs["Emission"], w_mix.inputs[1])
    nt.links.new(w_emis.outputs["Emission"], w_mix.inputs[2])

    main_mix = nt.nodes.new("ShaderNodeMixShader")
    main_mix.name = "WireframeSwitch"
    main_mix.inputs[0].default_value = 0.0
    nt.links.new(shader_out, main_mix.inputs[1])
    nt.links.new(w_mix.outputs["Shader"], main_mix.inputs[2])
    nt.links.new(main_mix.outputs["Shader"], out_n.inputs["Surface"])
    br_wf_switches.append((mat, main_mix))
'''
        wf_code = f'''
# Music-Synchronized ~1s Liminal Reality Glitch Wireframe Flash
for mat_obj, node_mix in br_wf_switches:
    dp = f'nodes["{{node_mix.name}}"].inputs[0].default_value'
    node_mix.inputs[0].default_value = 0.0
    mat_obj.node_tree.keyframe_insert(dp, frame=1)
    if {wf_s} > 1:
        node_mix.inputs[0].default_value = 0.0
        mat_obj.node_tree.keyframe_insert(dp, frame=max(1, {wf_s} - 1))
    node_mix.inputs[0].default_value = 1.0
    mat_obj.node_tree.keyframe_insert(dp, frame={wf_s})
    node_mix.inputs[0].default_value = 1.0
    mat_obj.node_tree.keyframe_insert(dp, frame={wf_e})
    if {wf_e} < total_f:
        node_mix.inputs[0].default_value = 0.0
        mat_obj.node_tree.keyframe_insert(dp, frame=min(total_f, {wf_e} + 1))

if scene.world and hasattr(scene.world, "node_tree") and scene.world.node_tree:
    bg_n = scene.world.node_tree.nodes.get("Background")
    if bg_n:
        orig_en = float(bg_n.inputs["Strength"].default_value)
        bg_dp = f'nodes["{{bg_n.name}}"].inputs["Strength"].default_value'
        bg_n.inputs["Strength"].default_value = orig_en
        scene.world.node_tree.keyframe_insert(bg_dp, frame=1)
        if {wf_s} > 1:
            bg_n.inputs["Strength"].default_value = orig_en
            scene.world.node_tree.keyframe_insert(bg_dp, frame=max(1, {wf_s} - 1))
        bg_n.inputs["Strength"].default_value = 0.0
        scene.world.node_tree.keyframe_insert(bg_dp, frame={wf_s})
        bg_n.inputs["Strength"].default_value = 0.0
        scene.world.node_tree.keyframe_insert(bg_dp, frame={wf_e})
        if {wf_e} < total_f:
            bg_n.inputs["Strength"].default_value = orig_en
            scene.world.node_tree.keyframe_insert(bg_dp, frame=min(total_f, {wf_e} + 1))

scene.display.shading.wireframe_color_type = 'OBJECT'
scene.display.shading.type = 'SOLID'
scene.display.shading.keyframe_insert('type', frame=1)
if {wf_s} > 1:
    scene.display.shading.type = 'SOLID'
    scene.display.shading.keyframe_insert('type', frame=max(1, {wf_s} - 1))
scene.display.shading.type = 'WIREFRAME'
scene.display.shading.keyframe_insert('type', frame={wf_s})
scene.display.shading.type = 'WIREFRAME'
scene.display.shading.keyframe_insert('type', frame={wf_e})
if {wf_e} < total_f:
    scene.display.shading.type = 'SOLID'
    scene.display.shading.keyframe_insert('type', frame=min(total_f, {wf_e} + 1))
'''
    else:
        wf_attach_helper = '''
def _br_attach_surface(mat, shader_out, wire_color=(1.0, 0.88, 0.32, 1.0), wire_strength=16.0):
    nt = mat.node_tree
    out_n = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(shader_out, out_n.inputs["Surface"])
'''
        wf_code = ""

    return f'''
# =========================================================================
# THE BACKROOMS & VHS FOUND-FOOTAGE CAMCORDER THEME
# 4 Bright, Authentic Liminal Space Archetypes:
#   Mode 0: Level 0 "The Lobby" — Classic Yellow Chevron Wallpaper, Damp Carpet & Drop Ceiling Maze
#   Mode 1: Level 0 "Endless Halls" — Fast Urgent Sprint Through Pillared Rooms & Doorless Partitions
#   Mode 2: "The Poolrooms" — Glossy White Ceramic Tiles, Arched Portals & Reflective Aqua Water
#   Mode 3: "Async Research Corridor" — Bright Institutional Concrete, Hazard Trim & Steel Bulkheads
# True-to-life 2.85m-3.45m ceiling proportions, procedural Blender node textures,
# grid-based interconnected rooms with 90-degree turns, smooth C1 Bezier handheld camera
# driven at brisk real-time speed (4.4 - 7.0 m/s), and rare distant matte-black silhouettes.
# =========================================================================
if cam.constraints:
    for c_old in list(cam.constraints):
        cam.constraints.remove(c_old)
con = cam.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'

try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

br_mode = clip_idx % 4
br_rng = random.Random(c_seed * 613 + 37)
br_wf_switches = []
br_bpm = {br_bpm:.3f}
br_beat_hits = {repr(br_beat_hits)}
br_poster_wave_path = {repr(br_poster_wave)}
br_poster_spec_path = {repr(br_poster_spec)}
br_stave_decal_path = {repr(br_stave_decal)}
br_sign_plate_path = {repr(br_sign_plate)}
br_exit_plate_path = {repr(br_exit_plate)}
br_clock_face_path = {repr(br_clock_face)}
br_crt_frames = {repr(br_crt_frames)}
br_crt_phosphor = {repr(br_crt_phosphor)}

# Exposure calibrated for crisp high-contrast fluorescent rooms + moody unlit pockets
scene.view_settings.exposure = 0.05 if br_mode == 2 else (0.18 if br_mode == 3 else 0.22)

# True-to-life office/liminal proportions (meters)
CELL = 5.0
WALL_T = 0.28
Z_FLR = 0.0
WALL_H = 3.45 if br_mode == 2 else (3.05 if br_mode == 3 else 2.85)
Z_CEIL = Z_FLR + WALL_H
EYE_Z = 1.60

# Wide camcorder optics for strong parallax and authentic Hi8/VHS feel
cam_data.clip_start = 0.10
cam_data.clip_end = 180.0
base_lens = 19.0 if br_mode == 1 else (20.5 if br_mode == 2 else 20.0)
cam_data.lens = base_lens

# Real-time forward speed scaled to clip duration (brisk human walking pace — NOT running)
clip_dur_sec = max(1.0, float(total_f) / float(max(1, scene.render.fps)))
if br_mode == 1:
    speed_mps = br_rng.uniform(2.5, 2.9)   # Purposeful fast walk in Level 0
elif br_mode == 2:
    speed_mps = br_rng.uniform(1.9, 2.3)   # Calm steady walk/wade through Poolrooms
elif br_mode == 3:
    speed_mps = br_rng.uniform(2.2, 2.6)   # Brisk facility walk in Async corridors
else:
    speed_mps = br_rng.uniform(2.1, 2.5)   # Brisk natural walk in Level 0

travel_dist = speed_mps * clip_dur_sec
lookahead_margin = 30.0
num_path_cells = max(10, int(math.ceil((travel_dist + lookahead_margin) / CELL)) + 2)

# -------------------------------------------------------------------------
# 1. Procedural Shader Helpers (Blender 3.x / 4.x / 5.x Safe)
# -------------------------------------------------------------------------
{wf_attach_helper}

def _br_mix_rgba(nt, fac_in, col_a, col_b):
    try:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = 'RGBA'
        mx.blend_type = 'MIX'
        if isinstance(fac_in, (int, float)):
            mx.inputs[0].default_value = float(fac_in)
        else:
            nt.links.new(fac_in, mx.inputs[0])
        if isinstance(col_a, tuple):
            mx.inputs[6].default_value = col_a
        else:
            nt.links.new(col_a, mx.inputs[6])
        if isinstance(col_b, tuple):
            mx.inputs[7].default_value = col_b
        else:
            nt.links.new(col_b, mx.inputs[7])
        return mx.outputs[2]
    except Exception:
        mx = nt.nodes.new("ShaderNodeMixRGB")
        if isinstance(fac_in, (int, float)):
            mx.inputs["Fac"].default_value = float(fac_in)
        else:
            nt.links.new(fac_in, mx.inputs["Fac"])
        if isinstance(col_a, tuple):
            mx.inputs[1].default_value = col_a
        else:
            nt.links.new(col_a, mx.inputs[1])
        if isinstance(col_b, tuple):
            mx.inputs[2].default_value = col_b
        else:
            nt.links.new(col_b, mx.inputs[2])
        return mx.outputs["Color"]

def _br_set_bsdf_emission(nt, bsdf, col_or_socket, strength):
    em_col = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    em_str = bsdf.inputs.get("Emission Strength")
    if em_col is not None:
        if isinstance(col_or_socket, tuple):
            em_col.default_value = col_or_socket
        else:
            nt.links.new(col_or_socket, em_col)
    if em_str is not None:
        em_str.default_value = float(strength)

def _br_new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree

# --- Build Archetype Materials ---
if br_mode in (0, 1):
    # Iconic Level 0: rich warm mono-yellow chevron wallpaper, damp ochre carpet, speckled 2x4 acoustic drop ceiling
    is_sickly = (br_mode == 1)
    wp_col_a = (0.68, 0.62, 0.14, 1.0) if is_sickly else (0.76, 0.62, 0.14, 1.0)
    wp_col_b = (0.48, 0.43, 0.08, 1.0) if is_sickly else (0.55, 0.43, 0.08, 1.0)
    wp_stain = (0.30, 0.24, 0.06, 1.0)

    br_wall_mat, w_nt = _br_new_mat("BackroomsWallpaperMat")
    w_tc = w_nt.nodes.new("ShaderNodeTexCoord")
    w_sep = w_nt.nodes.new("ShaderNodeSeparateXYZ")
    w_nt.links.new(w_tc.outputs["Object"], w_sep.inputs["Vector"])

    # Horizontal coordinate along axis-aligned walls (X + Y)
    w_add = w_nt.nodes.new("ShaderNodeMath")
    w_add.operation = 'ADD'
    w_nt.links.new(w_sep.outputs["X"], w_add.inputs[0])
    w_nt.links.new(w_sep.outputs["Y"], w_add.inputs[1])

    w_comb = w_nt.nodes.new("ShaderNodeCombineXYZ")
    w_nt.links.new(w_add.outputs["Value"], w_comb.inputs["X"])
    w_nt.links.new(w_sep.outputs["Z"], w_comb.inputs["Y"])

    # Vertical wallpaper stripes
    w_stripe = w_nt.nodes.new("ShaderNodeTexWave")
    w_stripe.wave_type = 'BANDS'
    w_stripe.bands_direction = 'X'
    w_stripe.wave_profile = 'SAW'
    w_stripe.inputs["Scale"].default_value = 3.6
    w_stripe.inputs["Distortion"].default_value = 0.0
    w_nt.links.new(w_comb.outputs["Vector"], w_stripe.inputs["Vector"])

    # Subtle chevron/arrow damask cross-wave
    w_chev = w_nt.nodes.new("ShaderNodeTexWave")
    w_chev.wave_type = 'BANDS'
    w_chev.bands_direction = 'DIAGONAL'
    w_chev.wave_profile = 'TRI'
    w_chev.inputs["Scale"].default_value = 4.2
    w_chev.inputs["Distortion"].default_value = 0.4
    w_nt.links.new(w_comb.outputs["Vector"], w_chev.inputs["Vector"])

    w_pat_mul = w_nt.nodes.new("ShaderNodeMath")
    w_pat_mul.operation = 'MULTIPLY'
    w_nt.links.new(w_stripe.outputs["Fac"], w_pat_mul.inputs[0])
    w_nt.links.new(w_chev.outputs["Fac"], w_pat_mul.inputs[1])

    w_base_col = _br_mix_rgba(w_nt, w_pat_mul.outputs["Value"], wp_col_a, wp_col_b)

    # Subtle damp water staining near bottom of wall + broad aged patina
    w_z_map = w_nt.nodes.new("ShaderNodeMapRange")
    w_z_map.clamp = True
    w_z_map.inputs["From Min"].default_value = 0.05
    w_z_map.inputs["From Max"].default_value = 0.72
    w_z_map.inputs["To Min"].default_value = 0.34
    w_z_map.inputs["To Max"].default_value = 0.0
    w_nt.links.new(w_sep.outputs["Z"], w_z_map.inputs["Value"])

    w_noise = w_nt.nodes.new("ShaderNodeTexNoise")
    w_noise.inputs["Scale"].default_value = 0.85
    w_noise.inputs["Detail"].default_value = 4.0
    w_nt.links.new(w_tc.outputs["Object"], w_noise.inputs["Vector"])

    w_stain_fac = w_nt.nodes.new("ShaderNodeMath")
    w_stain_fac.operation = 'MULTIPLY'
    w_nt.links.new(w_z_map.outputs["Result"], w_stain_fac.inputs[0])
    w_nt.links.new(w_noise.outputs["Fac"], w_stain_fac.inputs[1])

    w_final_col = _br_mix_rgba(w_nt, w_stain_fac.outputs["Value"], w_base_col, wp_stain)

    w_bsdf = w_nt.nodes.new("ShaderNodeBsdfPrincipled")
    w_bsdf.inputs["Roughness"].default_value = 0.80
    w_nt.links.new(w_final_col, w_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(w_nt, w_bsdf, w_final_col, 0.028)

    w_bump = w_nt.nodes.new("ShaderNodeBump")
    w_bump.inputs["Strength"].default_value = 0.08
    w_bump.inputs["Distance"].default_value = 0.010
    w_nt.links.new(w_pat_mul.outputs["Value"], w_bump.inputs["Height"])
    w_nt.links.new(w_bump.outputs["Normal"], w_bsdf.inputs["Normal"])
    _br_attach_surface(br_wall_mat, w_bsdf.outputs["BSDF"], wire_color=(1.0, 0.88, 0.32, 1.0))

    # Damp Office Carpet Floor (NO wireframe grid!)
    br_floor_mat, f_nt = _br_new_mat("BackroomsCarpetMat")
    f_tc = f_nt.nodes.new("ShaderNodeTexCoord")
    f_fine = f_nt.nodes.new("ShaderNodeTexNoise")
    f_fine.inputs["Scale"].default_value = 46.0
    f_fine.inputs["Detail"].default_value = 6.0
    f_fine.inputs["Roughness"].default_value = 0.85
    f_nt.links.new(f_tc.outputs["Object"], f_fine.inputs["Vector"])

    f_damp = f_nt.nodes.new("ShaderNodeTexNoise")
    f_damp.inputs["Scale"].default_value = 0.55
    f_damp.inputs["Detail"].default_value = 3.0
    f_nt.links.new(f_tc.outputs["Object"], f_damp.inputs["Vector"])

    f_col_1 = _br_mix_rgba(f_nt, f_fine.outputs["Fac"], (0.38, 0.30, 0.10, 1.0), (0.28, 0.21, 0.06, 1.0))
    f_col_2 = _br_mix_rgba(f_nt, f_damp.outputs["Fac"], f_col_1, (0.18, 0.13, 0.04, 1.0))

    f_bsdf = f_nt.nodes.new("ShaderNodeBsdfPrincipled")
    f_bsdf.inputs["Roughness"].default_value = 0.95
    f_nt.links.new(f_col_2, f_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(f_nt, f_bsdf, f_col_2, 0.022)

    f_bump = f_nt.nodes.new("ShaderNodeBump")
    f_bump.inputs["Strength"].default_value = 0.15
    f_bump.inputs["Distance"].default_value = 0.012
    f_nt.links.new(f_fine.outputs["Fac"], f_bump.inputs["Height"])
    f_nt.links.new(f_bump.outputs["Normal"], f_bsdf.inputs["Normal"])
    _br_attach_surface(br_floor_mat, f_bsdf.outputs["BSDF"], wire_color=(0.90, 0.72, 0.25, 1.0))

    # Acoustic Drop-Ceiling 2x4ft Tile Grid
    br_ceil_mat, c_nt = _br_new_mat("BackroomsCeilingMat")
    c_tc = c_nt.nodes.new("ShaderNodeTexCoord")
    c_brick = c_nt.nodes.new("ShaderNodeTexBrick")
    c_brick.offset = 0.0
    c_brick.inputs["Scale"].default_value = 1.0
    c_brick.inputs["Mortar Size"].default_value = 0.026
    c_brick.inputs["Mortar Smooth"].default_value = 0.05
    c_brick.inputs["Brick Width"].default_value = 1.25
    c_brick.inputs["Row Height"].default_value = 0.625
    c_brick.inputs["Color1"].default_value = (0.78, 0.75, 0.56, 1.0)
    c_brick.inputs["Color2"].default_value = (0.72, 0.69, 0.51, 1.0)
    c_brick.inputs["Mortar"].default_value = (0.30, 0.29, 0.23, 1.0)
    c_nt.links.new(c_tc.outputs["Object"], c_brick.inputs["Vector"])

    c_speck = c_nt.nodes.new("ShaderNodeTexNoise")
    c_speck.inputs["Scale"].default_value = 34.0
    c_speck.inputs["Detail"].default_value = 5.0
    c_nt.links.new(c_tc.outputs["Object"], c_speck.inputs["Vector"])

    c_col = _br_mix_rgba(c_nt, c_speck.outputs["Fac"], c_brick.outputs["Color"], (0.60, 0.58, 0.44, 1.0))
    c_final = _br_mix_rgba(c_nt, c_brick.outputs["Fac"], (0.30, 0.29, 0.23, 1.0), c_col)

    c_bsdf = c_nt.nodes.new("ShaderNodeBsdfPrincipled")
    c_bsdf.inputs["Roughness"].default_value = 0.88
    c_nt.links.new(c_final, c_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(c_nt, c_bsdf, c_final, 0.11)
    _br_attach_surface(br_ceil_mat, c_bsdf.outputs["BSDF"], wire_color=(1.0, 0.96, 0.75, 1.0))

    # Dark Brown Wood Baseboard Trim
    br_trim_mat, t_nt = _br_new_mat("BackroomsTrimMat")
    t_bsdf = t_nt.nodes.new("ShaderNodeBsdfPrincipled")
    t_col = (0.12, 0.075, 0.028, 1.0)
    t_bsdf.inputs["Base Color"].default_value = t_col
    t_bsdf.inputs["Roughness"].default_value = 0.58
    _br_set_bsdf_emission(t_nt, t_bsdf, t_col, 0.015)
    _br_attach_surface(br_trim_mat, t_bsdf.outputs["BSDF"], wire_color=(0.75, 0.55, 0.22, 1.0))

    # Wall Outlet / Vent Accent
    br_accent_mat, a_nt = _br_new_mat("BackroomsAccentMat")
    a_bsdf = a_nt.nodes.new("ShaderNodeBsdfPrincipled")
    a_col = (0.10, 0.10, 0.09, 1.0)
    a_bsdf.inputs["Base Color"].default_value = a_col
    a_bsdf.inputs["Roughness"].default_value = 0.50
    _br_set_bsdf_emission(a_nt, a_bsdf, a_col, 0.01)
    _br_attach_surface(br_accent_mat, a_bsdf.outputs["BSDF"], wire_color=(0.8, 0.8, 0.8, 1.0))

    light_panel_col = (0.98, 1.0, 0.86, 1.0) if is_sickly else (1.0, 0.98, 0.88, 1.0)
    area_light_col = (0.96, 1.0, 0.82) if is_sickly else (1.0, 0.95, 0.80)
    area_light_energy = 285.0

elif br_mode == 2:
    # The Poolrooms: bright glossy white ceramic tiles, arched portals, glowing turquoise water
    br_wall_mat, w_nt = _br_new_mat("PoolroomsTileWallMat")
    w_tc = w_nt.nodes.new("ShaderNodeTexCoord")
    w_sep = w_nt.nodes.new("ShaderNodeSeparateXYZ")
    w_nt.links.new(w_tc.outputs["Object"], w_sep.inputs["Vector"])
    w_add = w_nt.nodes.new("ShaderNodeMath")
    w_add.operation = 'ADD'
    w_nt.links.new(w_sep.outputs["X"], w_add.inputs[0])
    w_nt.links.new(w_sep.outputs["Y"], w_add.inputs[1])
    w_comb = w_nt.nodes.new("ShaderNodeCombineXYZ")
    w_nt.links.new(w_add.outputs["Value"], w_comb.inputs["X"])
    w_nt.links.new(w_sep.outputs["Z"], w_comb.inputs["Y"])

    w_brick = w_nt.nodes.new("ShaderNodeTexBrick")
    w_brick.offset = 0.0
    w_brick.inputs["Scale"].default_value = 1.0
    w_brick.inputs["Mortar Size"].default_value = 0.018
    w_brick.inputs["Mortar Smooth"].default_value = 0.05
    w_brick.inputs["Brick Width"].default_value = 0.36
    w_brick.inputs["Row Height"].default_value = 0.36
    w_brick.inputs["Color1"].default_value = (0.86, 0.94, 0.96, 1.0)
    w_brick.inputs["Color2"].default_value = (0.78, 0.89, 0.92, 1.0)
    w_brick.inputs["Mortar"].default_value = (0.36, 0.52, 0.58, 1.0)
    w_nt.links.new(w_comb.outputs["Vector"], w_brick.inputs["Vector"])

    w_bsdf = w_nt.nodes.new("ShaderNodeBsdfPrincipled")
    w_bsdf.inputs["Roughness"].default_value = 0.16
    if "Coat Weight" in w_bsdf.inputs:
        w_bsdf.inputs["Coat Weight"].default_value = 0.45
    w_nt.links.new(w_brick.outputs["Color"], w_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(w_nt, w_bsdf, w_brick.outputs["Color"], 0.04)

    w_bump = w_nt.nodes.new("ShaderNodeBump")
    w_bump.inputs["Strength"].default_value = 0.12
    w_bump.inputs["Distance"].default_value = 0.008
    w_nt.links.new(w_brick.outputs["Fac"], w_bump.inputs["Height"])
    w_nt.links.new(w_bump.outputs["Normal"], w_bsdf.inputs["Normal"])
    _br_attach_surface(br_wall_mat, w_bsdf.outputs["BSDF"], wire_color=(0.35, 0.95, 1.0, 1.0))

    # Rippled Turquoise Water Floor over submerged tiles
    br_floor_mat, f_nt = _br_new_mat("PoolroomsWaterMat")
    f_tc = f_nt.nodes.new("ShaderNodeTexCoord")
    f_brick = f_nt.nodes.new("ShaderNodeTexBrick")
    f_brick.offset = 0.0
    f_brick.inputs["Scale"].default_value = 1.0
    f_brick.inputs["Mortar Size"].default_value = 0.022
    f_brick.inputs["Brick Width"].default_value = 0.42
    f_brick.inputs["Row Height"].default_value = 0.42
    f_brick.inputs["Color1"].default_value = (0.04, 0.52, 0.64, 1.0)
    f_brick.inputs["Color2"].default_value = (0.02, 0.44, 0.56, 1.0)
    f_brick.inputs["Mortar"].default_value = (0.01, 0.26, 0.36, 1.0)
    f_nt.links.new(f_tc.outputs["Object"], f_brick.inputs["Vector"])

    f_rip = f_nt.nodes.new("ShaderNodeTexNoise")
    f_rip.inputs["Scale"].default_value = 3.2
    f_rip.inputs["Detail"].default_value = 4.0
    f_nt.links.new(f_tc.outputs["Object"], f_rip.inputs["Vector"])

    f_bsdf = f_nt.nodes.new("ShaderNodeBsdfPrincipled")
    f_bsdf.inputs["Roughness"].default_value = 0.06
    if "Coat Weight" in f_bsdf.inputs:
        f_bsdf.inputs["Coat Weight"].default_value = 0.75
    f_nt.links.new(f_brick.outputs["Color"], f_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(f_nt, f_bsdf, f_brick.outputs["Color"], 0.06)

    f_bump = f_nt.nodes.new("ShaderNodeBump")
    f_bump.inputs["Strength"].default_value = 0.07
    f_bump.inputs["Distance"].default_value = 0.015
    f_nt.links.new(f_rip.outputs["Fac"], f_bump.inputs["Height"])
    f_nt.links.new(f_bump.outputs["Normal"], f_bsdf.inputs["Normal"])
    _br_attach_surface(br_floor_mat, f_bsdf.outputs["BSDF"], wire_color=(0.18, 0.92, 1.0, 1.0))

    # Tiled Poolrooms Ceiling
    br_ceil_mat, c_nt = _br_new_mat("PoolroomsCeilMat")
    c_tc = c_nt.nodes.new("ShaderNodeTexCoord")
    c_brick = c_nt.nodes.new("ShaderNodeTexBrick")
    c_brick.offset = 0.0
    c_brick.inputs["Scale"].default_value = 1.0
    c_brick.inputs["Mortar Size"].default_value = 0.018
    c_brick.inputs["Brick Width"].default_value = 0.40
    c_brick.inputs["Row Height"].default_value = 0.40
    c_brick.inputs["Color1"].default_value = (0.84, 0.92, 0.95, 1.0)
    c_brick.inputs["Color2"].default_value = (0.78, 0.88, 0.92, 1.0)
    c_brick.inputs["Mortar"].default_value = (0.38, 0.54, 0.60, 1.0)
    c_nt.links.new(c_tc.outputs["Object"], c_brick.inputs["Vector"])

    c_bsdf = c_nt.nodes.new("ShaderNodeBsdfPrincipled")
    c_bsdf.inputs["Roughness"].default_value = 0.24
    c_nt.links.new(c_brick.outputs["Color"], c_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(c_nt, c_bsdf, c_brick.outputs["Color"], 0.08)
    _br_attach_surface(br_ceil_mat, c_bsdf.outputs["BSDF"], wire_color=(0.65, 0.98, 1.0, 1.0))

    # Pool Coping / Tile Step Trim
    br_trim_mat, t_nt = _br_new_mat("PoolroomsTrimMat")
    t_bsdf = t_nt.nodes.new("ShaderNodeBsdfPrincipled")
    t_col = (0.50, 0.74, 0.80, 1.0)
    t_bsdf.inputs["Base Color"].default_value = t_col
    t_bsdf.inputs["Roughness"].default_value = 0.18
    _br_set_bsdf_emission(t_nt, t_bsdf, t_col, 0.04)
    _br_attach_surface(br_trim_mat, t_bsdf.outputs["BSDF"], wire_color=(0.45, 0.95, 1.0, 1.0))

    br_accent_mat, a_nt = _br_new_mat("PoolroomsAccentMat")
    a_bsdf = a_nt.nodes.new("ShaderNodeBsdfPrincipled")
    a_col = (0.68, 0.78, 0.84, 1.0)
    a_bsdf.inputs["Base Color"].default_value = a_col
    a_bsdf.inputs["Metallic"].default_value = 0.75
    a_bsdf.inputs["Roughness"].default_value = 0.22
    _br_set_bsdf_emission(a_nt, a_bsdf, a_col, 0.03)
    _br_attach_surface(br_accent_mat, a_bsdf.outputs["BSDF"], wire_color=(0.8, 0.95, 1.0, 1.0))

    light_panel_col = (0.94, 0.99, 1.0, 1.0)
    area_light_col = (0.88, 0.97, 1.0)
    area_light_energy = 300.0

else:
    # Mode 3: Async Research Facility / Industrial Threshold Corridor (Bright institutional concrete & yellow caution trim)
    br_wall_mat, w_nt = _br_new_mat("AsyncWallMat")
    w_tc = w_nt.nodes.new("ShaderNodeTexCoord")
    w_sep = w_nt.nodes.new("ShaderNodeSeparateXYZ")
    w_nt.links.new(w_tc.outputs["Object"], w_sep.inputs["Vector"])
    w_add = w_nt.nodes.new("ShaderNodeMath")
    w_add.operation = 'ADD'
    w_nt.links.new(w_sep.outputs["X"], w_add.inputs[0])
    w_nt.links.new(w_sep.outputs["Y"], w_add.inputs[1])
    w_comb = w_nt.nodes.new("ShaderNodeCombineXYZ")
    w_nt.links.new(w_add.outputs["Value"], w_comb.inputs["X"])
    w_nt.links.new(w_sep.outputs["Z"], w_comb.inputs["Y"])

    w_brick = w_nt.nodes.new("ShaderNodeTexBrick")
    w_brick.offset = 0.5
    w_brick.inputs["Scale"].default_value = 1.0
    w_brick.inputs["Mortar Size"].default_value = 0.016
    w_brick.inputs["Brick Width"].default_value = 0.65
    w_brick.inputs["Row Height"].default_value = 0.30
    w_brick.inputs["Color1"].default_value = (0.58, 0.60, 0.55, 1.0)
    w_brick.inputs["Color2"].default_value = (0.52, 0.54, 0.49, 1.0)
    w_brick.inputs["Mortar"].default_value = (0.30, 0.32, 0.29, 1.0)
    w_nt.links.new(w_comb.outputs["Vector"], w_brick.inputs["Vector"])

    w_bsdf = w_nt.nodes.new("ShaderNodeBsdfPrincipled")
    w_bsdf.inputs["Roughness"].default_value = 0.74
    w_nt.links.new(w_brick.outputs["Color"], w_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(w_nt, w_bsdf, w_brick.outputs["Color"], 0.03)

    w_bump = w_nt.nodes.new("ShaderNodeBump")
    w_bump.inputs["Strength"].default_value = 0.09
    w_bump.inputs["Distance"].default_value = 0.008
    w_nt.links.new(w_brick.outputs["Fac"], w_bump.inputs["Height"])
    w_nt.links.new(w_bump.outputs["Normal"], w_bsdf.inputs["Normal"])
    _br_attach_surface(br_wall_mat, w_bsdf.outputs["BSDF"], wire_color=(0.95, 0.82, 0.18, 1.0))

    # Polished Concrete Institutional Floor
    br_floor_mat, f_nt = _br_new_mat("AsyncFloorMat")
    f_tc = f_nt.nodes.new("ShaderNodeTexCoord")
    f_noise = f_nt.nodes.new("ShaderNodeTexNoise")
    f_noise.inputs["Scale"].default_value = 3.2
    f_noise.inputs["Detail"].default_value = 5.0
    f_nt.links.new(f_tc.outputs["Object"], f_noise.inputs["Vector"])
    f_col = _br_mix_rgba(f_nt, f_noise.outputs["Fac"], (0.26, 0.28, 0.27, 1.0), (0.18, 0.20, 0.19, 1.0))

    f_bsdf = f_nt.nodes.new("ShaderNodeBsdfPrincipled")
    f_bsdf.inputs["Roughness"].default_value = 0.38
    f_nt.links.new(f_col, f_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(f_nt, f_bsdf, f_col, 0.025)
    _br_attach_surface(br_floor_mat, f_bsdf.outputs["BSDF"], wire_color=(0.70, 0.78, 0.80, 1.0))

    # Bright Industrial Utility Ceiling
    br_ceil_mat, c_nt = _br_new_mat("AsyncCeilMat")
    c_tc = c_nt.nodes.new("ShaderNodeTexCoord")
    c_brick = c_nt.nodes.new("ShaderNodeTexBrick")
    c_brick.offset = 0.0
    c_brick.inputs["Scale"].default_value = 1.0
    c_brick.inputs["Mortar Size"].default_value = 0.02
    c_brick.inputs["Brick Width"].default_value = 1.6
    c_brick.inputs["Row Height"].default_value = 1.6
    c_brick.inputs["Color1"].default_value = (0.64, 0.66, 0.64, 1.0)
    c_brick.inputs["Color2"].default_value = (0.58, 0.60, 0.58, 1.0)
    c_brick.inputs["Mortar"].default_value = (0.30, 0.32, 0.31, 1.0)
    c_nt.links.new(c_tc.outputs["Object"], c_brick.inputs["Vector"])

    c_bsdf = c_nt.nodes.new("ShaderNodeBsdfPrincipled")
    c_bsdf.inputs["Roughness"].default_value = 0.70
    c_nt.links.new(c_brick.outputs["Color"], c_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(c_nt, c_bsdf, c_brick.outputs["Color"], 0.065)
    _br_attach_surface(br_ceil_mat, c_bsdf.outputs["BSDF"], wire_color=(0.88, 0.92, 0.95, 1.0))

    # Heavy Steel Bulkhead Doorframes & Baseboards
    br_trim_mat, t_nt = _br_new_mat("AsyncSteelTrimMat")
    t_bsdf = t_nt.nodes.new("ShaderNodeBsdfPrincipled")
    t_col = (0.14, 0.16, 0.18, 1.0)
    t_bsdf.inputs["Base Color"].default_value = t_col
    t_bsdf.inputs["Metallic"].default_value = 0.68
    t_bsdf.inputs["Roughness"].default_value = 0.38
    _br_set_bsdf_emission(t_nt, t_bsdf, t_col, 0.015)
    _br_attach_surface(br_trim_mat, t_bsdf.outputs["BSDF"], wire_color=(0.95, 0.78, 0.12, 1.0))

    # Async Yellow Caution Rail & Overhead Conduit Accent
    br_accent_mat, a_nt = _br_new_mat("AsyncCautionMat")
    a_bsdf = a_nt.nodes.new("ShaderNodeBsdfPrincipled")
    a_col = (0.88, 0.62, 0.03, 1.0)
    a_bsdf.inputs["Base Color"].default_value = a_col
    a_bsdf.inputs["Roughness"].default_value = 0.38
    _br_set_bsdf_emission(a_nt, a_bsdf, a_col, 0.04)
    _br_attach_surface(br_accent_mat, a_bsdf.outputs["BSDF"], wire_color=(1.0, 0.85, 0.15, 1.0))

    light_panel_col = (0.96, 0.99, 1.0, 1.0)
    area_light_col = (0.94, 0.98, 1.0)
    area_light_energy = 285.0

# Fluorescent Light Panel Emission Material (ON)
br_emis_mat, e_nt = _br_new_mat("BackroomsFluorescentMat")
e_emis = e_nt.nodes.new("ShaderNodeEmission")
e_emis.inputs["Color"].default_value = light_panel_col
e_emis.inputs["Strength"].default_value = 14.0
_br_attach_surface(br_emis_mat, e_emis.outputs["Emission"], wire_color=light_panel_col, wire_strength=22.0)

# Unlit / Dead Fluorescent Light Panel Material (OFF — dark dull acrylic troffer)
br_light_off_mat, lo_nt = _br_new_mat("BackroomsFluorescentOffMat")
lo_bsdf = lo_nt.nodes.new("ShaderNodeBsdfPrincipled")
lo_bsdf.inputs["Base Color"].default_value = (0.14, 0.14, 0.12, 1.0)
lo_bsdf.inputs["Roughness"].default_value = 0.35
_br_attach_surface(br_light_off_mat, lo_bsdf.outputs["BSDF"], wire_color=(0.35, 0.35, 0.32, 1.0))

# Matte-Black Organic Silhouette Material (for rare distant entity glimpse)
br_entity_mat, ent_nt = _br_new_mat("BackroomsEntitySilhouetteMat")
ent_bsdf = ent_nt.nodes.new("ShaderNodeBsdfPrincipled")
ent_bsdf.inputs["Base Color"].default_value = (0.012, 0.012, 0.015, 1.0)
ent_bsdf.inputs["Roughness"].default_value = 0.94
_br_attach_surface(br_entity_mat, ent_bsdf.outputs["BSDF"], wire_color=(0.95, 0.20, 0.18, 1.0))

# -------------------------------------------------------------------------
# 2. Procedural Grid-Based Maze Generator (Long Corridor Runs + Sparser Openings)
# -------------------------------------------------------------------------
path_cells = [(0, 0), (0, 1)]
cur_x, cur_y = 0, 1
steps_since_turn = 1
target_straight = br_rng.randint(2, 4)
last_lat_dir = br_rng.choice([-1, 1])

while len(path_cells) < num_path_cells:
    # Alternate longer straight corridor stretches (2-4 cells) with 90-degree lateral turns (1-2 cells)
    if steps_since_turn >= target_straight:
        lat_dir = -last_lat_dir if (abs(cur_x + last_lat_dir) > 3 or br_rng.random() < 0.65) else last_lat_dir
        if abs(cur_x + lat_dir) > 3:
            lat_dir = -lat_dir
        turn_len = br_rng.randint(1, 2)
        for _ in range(turn_len):
            if len(path_cells) >= num_path_cells:
                break
            nx = cur_x + lat_dir
            if abs(nx) <= 4 and (nx, cur_y) not in path_cells:
                cur_x = nx
                path_cells.append((cur_x, cur_y))
            else:
                break
        last_lat_dir = lat_dir
        steps_since_turn = 0
        target_straight = br_rng.randint(2, 4)
    # Always advance forward (+Y) at least 1 cell after a lateral run so path never loops back
    if len(path_cells) < num_path_cells:
        cur_y += 1
        path_cells.append((cur_x, cur_y))
        steps_since_turn += 1

path_set = set(path_cells)
path_edges = set()
for k_p in range(len(path_cells) - 1):
    a_c, b_c = path_cells[k_p], path_cells[k_p + 1]
    path_edges.add((min(a_c, b_c), max(a_c, b_c)))

# Partition the path randomly into alternating ENCLOSED CORRIDOR RUNS (2-3 cells with solid walls & no side openings)
# and OPEN ROOM HUBS (1-2 cells with deliberate doorway openings & branching side rooms)
corridor_cells = set()
p_cursor = 1
is_corridor_phase = (br_rng.random() < 0.55)
while p_cursor < len(path_cells) - 1:
    if is_corridor_phase:
        run_len = br_rng.randint(2, 3)
        for j_c in range(run_len):
            if p_cursor + j_c < len(path_cells) - 1:
                corridor_cells.add(path_cells[p_cursor + j_c])
        p_cursor += run_len
    else:
        hub_len = br_rng.randint(1, 2)
        p_cursor += hub_len
    is_corridor_phase = not is_corridor_phase

# Expand sparse adjacent side rooms ONLY from non-corridor hub cells (dramatically reduces excessive openings!)
open_cells = set(path_cells)
side_cells = []
for idx_p, (px_g, py_g) in enumerate(path_cells[1:-1], start=1):
    if (px_g, py_g) in corridor_cells:
        continue
    dirs_shuf = [(-1, 0), (1, 0), (0, 1), (0, -1)]
    br_rng.shuffle(dirs_shuf)
    added_here = 0
    for ddx, ddy in dirs_shuf:
        if added_here >= 2:
            break
        nb = (px_g + ddx, py_g + ddy)
        # Never breach into the flank of a sealed corridor cell!
        touches_corridor = any((nb[0] + kx, nb[1] + ky) in corridor_cells for kx, ky in [(-1, 0), (1, 0), (0, 1), (0, -1)])
        if nb not in open_cells and (not touches_corridor) and br_rng.random() < 0.36:
            open_cells.add(nb)
            side_cells.append((nb, (px_g, py_g), idx_p))
            added_here += 1
            # Occasionally extend a side room into a deeper 2-cell cross-hallway
            if br_rng.random() < 0.35:
                nb2 = (nb[0] + ddx, nb[1] + ddy)
                t_corr2 = any((nb2[0] + kx, nb2[1] + ky) in corridor_cells for kx, ky in [(-1, 0), (1, 0), (0, 1), (0, -1)])
                if nb2 not in open_cells and (not t_corr2):
                    open_cells.add(nb2)

# -------------------------------------------------------------------------
# 3. Batched BMesh Architecture Builder (Fast, Zero-Void, World-Aligned)
# -------------------------------------------------------------------------
bm_flr = bmesh.new()
bm_ceil = bmesh.new()
bm_wall = bmesh.new()
bm_trim = bmesh.new()
bm_acc = bmesh.new()
bm_lights = bmesh.new()
bm_lights_off = bmesh.new()

def _add_box(bm, cx, cy, cz, sx, sy, sz):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    vs = [
        bm.verts.new((cx - hx, cy - hy, cz - hz)),
        bm.verts.new((cx + hx, cy - hy, cz - hz)),
        bm.verts.new((cx + hx, cy + hy, cz - hz)),
        bm.verts.new((cx - hx, cy + hy, cz - hz)),
        bm.verts.new((cx - hx, cy - hy, cz + hz)),
        bm.verts.new((cx + hx, cy - hy, cz + hz)),
        bm.verts.new((cx + hx, cy + hy, cz + hz)),
        bm.verts.new((cx - hx, cy + hy, cz + hz)),
    ]
    bm.faces.new((vs[0], vs[3], vs[2], vs[1]))
    bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
    bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
    bm.faces.new((vs[2], vs[3], vs[7], vs[6]))
    bm.faces.new((vs[0], vs[4], vs[7], vs[3]))
    bm.faces.new((vs[1], vs[2], vs[6], vs[5]))

def _add_quad_z(bm, x0, x1, y0, y1, z, flip=False):
    v0 = bm.verts.new((x0, y0, z))
    v1 = bm.verts.new((x1, y0, z))
    v2 = bm.verts.new((x1, y1, z))
    v3 = bm.verts.new((x0, y1, z))
    if flip:
        bm.faces.new((v0, v3, v2, v1))
    else:
        bm.faces.new((v0, v1, v2, v3))

def _add_wall_segment(cx, cy, is_ns, seg_len, z_bot, z_top, add_trim=True, add_detail=False, inner_sign=0.0):
    h = z_top - z_bot
    zm = 0.5 * (z_bot + z_top)
    sx = WALL_T if is_ns else seg_len
    sy = seg_len if is_ns else WALL_T
    _add_box(bm_wall, cx, cy, zm, sx, sy, h)
    if add_trim and z_bot <= Z_FLR + 0.05:
        if br_mode in (0, 1):
            # Classic Level 0 dark wooden baseboard wrapping cleanly around jamb ends
            _add_box(bm_trim, cx, cy, Z_FLR + 0.075, sx + 0.04, sy + 0.04, 0.15)
        elif br_mode == 2:
            # Poolrooms low tile coping curb
            _add_box(bm_trim, cx, cy, Z_FLR + 0.08, sx + 0.05, sy + 0.05, 0.16)
        else:
            # Async steel kickplate + yellow caution rail at waist height
            _add_box(bm_trim, cx, cy, Z_FLR + 0.09, sx + 0.04, sy + 0.04, 0.18)
            _add_box(bm_acc, cx, cy, Z_FLR + 1.08, sx + 0.03, sy + 0.03, 0.14)
    if add_detail and br_mode in (0, 1) and seg_len >= 2.5 and inner_sign != 0.0:
        # Subtle wall electrical outlet near baseboard
        off = inner_sign * (WALL_T * 0.5 + 0.015)
        ox = cx + (off if is_ns else 0.0)
        oy = cy + (0.0 if is_ns else off)
        _add_box(bm_acc, ox, oy, Z_FLR + 0.34, 0.025 if is_ns else 0.11, 0.11 if is_ns else 0.025, 0.16)

def _add_doorway_partition(mx, my, is_ns, open_w):
    # Centered doorless rectangular cutout of width open_w across CELL span
    open_w = max(2.35, min(CELL - 0.70, open_w))
    jamb_len = 0.5 * (CELL - open_w)
    lintel_h = 0.44 if br_mode != 2 else 0.62
    for sgn in (-1.0, 1.0):
        off = sgn * (0.5 * open_w + 0.5 * jamb_len)
        jx = mx if is_ns else (mx + off)
        jy = (my + off) if is_ns else my
        _add_wall_segment(jx, jy, is_ns, jamb_len + 0.04, Z_FLR, Z_CEIL, add_trim=True)
        if br_mode == 2:
            # Poolrooms stepped arch spandrels in upper corners of portal
            sp_off = sgn * (0.5 * open_w - 0.24)
            spx = mx if is_ns else (mx + sp_off)
            spy = (my + sp_off) if is_ns else my
            _add_wall_segment(spx, spy, is_ns, 0.50, Z_CEIL - lintel_h - 0.36, Z_CEIL - lintel_h + 0.02, add_trim=False)
        elif br_mode == 3:
            # Async heavy steel bulkhead vertical doorframe jamb
            f_off = sgn * (0.5 * open_w - 0.04)
            fx = mx if is_ns else (mx + f_off)
            fy = (my + f_off) if is_ns else my
            _add_box(bm_trim, fx, fy, Z_FLR + 0.5 * (WALL_H - lintel_h), WALL_T + 0.08 if is_ns else 0.12, 0.12 if is_ns else WALL_T + 0.08, WALL_H - lintel_h)

    # Upper header lintel spanning the doorway opening
    _add_wall_segment(mx, my, is_ns, open_w + 0.08, Z_CEIL - lintel_h, Z_CEIL, add_trim=False)
    if br_mode == 3:
        _add_box(bm_trim, mx, my, Z_CEIL - lintel_h + 0.04, WALL_T + 0.08 if is_ns else (open_w + 0.16), (open_w + 0.16) if is_ns else WALL_T + 0.08, 0.12)

# Select a few unlit/dead-light rooms (lights OFF like Kane Pixels dark-room contrast pockets)
# Keep first 2 path cells brightly lit so every clip opens clearly illuminated.
unlit_cells = set()
last_unlit_p = -10
for p_i in range(2, len(path_cells) - 2):
    if (p_i - last_unlit_p) >= 4 and br_rng.random() < 0.24:
        unlit_cells.add(path_cells[p_i])
        last_unlit_p = p_i
# Guarantee at least 1 unlit pocket along longer paths so every clip gets authentic light/dark rhythm
if not unlit_cells and len(path_cells) >= 6:
    unlit_cells.add(path_cells[min(len(path_cells) - 2, max(2, len(path_cells) // 3))])
for sc_cell, host_c, sc_pidx in side_cells:
    if (host_c in unlit_cells and br_rng.random() < 0.60) or (sc_pidx >= 2 and br_rng.random() < 0.28):
        unlit_cells.add(sc_cell)

# Select a few floor holes / pitfalls leading down to visible lower rooms below!
# Place 1-2 offset holes right beside the walkway in straight path cells + 1-2 larger pits in side rooms.
floor_holes = {{}}  # (gx, gy) -> (hx0, hx1, hy0, hy1) in world coordinates
pit_lights = []     # (lx, ly, lz) subtle lower-room lights shining up out of the pit

straight_path_cands = []
is_final_drop = (tau_end >= 0.985) and (clip_dur_sec >= 4.0)
pit_max_pidx = len(path_cells) - (4 if is_final_drop else 2)
for p_i in range(2, max(2, pit_max_pidx)):
    c_prev, c_cur, c_nxt = path_cells[p_i - 1], path_cells[p_i], path_cells[p_i + 1]
    dx1, dy1 = c_cur[0] - c_prev[0], c_cur[1] - c_prev[1]
    dx2, dy2 = c_nxt[0] - c_cur[0], c_nxt[1] - c_cur[1]
    if dx1 == dx2 and dy1 == dy2:
        straight_path_cands.append((p_i, c_cur, dx1, dy1))

# Pick 2 well-spaced path cells for walkway-adjacent floor holes
chosen_path_holes = []
for p_i, c_cur, ddx_p, ddy_p in straight_path_cands:
    if not chosen_path_holes or (p_i - chosen_path_holes[-1][0]) >= 3:
        if br_rng.random() < 0.55 or len(chosen_path_holes) == 0:
            chosen_path_holes.append((p_i, c_cur, ddx_p, ddy_p))
            if len(chosen_path_holes) >= 2:
                break

for _, (gx_h, gy_h), ddx_p, ddy_p in chosen_path_holes:
    cx_h, cy_h = gx_h * CELL, gy_h * CELL
    side_s = br_rng.choice([-1.0, 1.0])
    # Offset laterally from camera centerline (0.0) so camera walks right past the open pit edge!
    if ddy_p != 0:
        # Walking along Y: place pit on left or right side [0.58 .. 2.02] laterally
        hx_c = cx_h + side_s * 1.32
        hx0, hx1 = hx_c - 0.72, hx_c + 0.72
        hy0, hy1 = cy_h - 0.95, cy_h + 0.95
    else:
        # Walking along X: place pit on +Y or -Y side
        hy_c = cy_h + side_s * 1.32
        hx0, hx1 = cx_h - 0.95, cx_h + 0.95
        hy0, hy1 = hy_c - 0.72, hy_c + 0.72
    floor_holes[(gx_h, gy_h)] = (hx0, hx1, hy0, hy1)

# Pick up to 2 side rooms visible from the path for larger central drop-pits into lower rooms
br_side_hole_cands = [sc for sc in side_cells if 1 <= sc[2] <= max(2, len(path_cells) - 2)]
br_rng.shuffle(br_side_hole_cands)
for sc_cell, _, _ in br_side_hole_cands[:2]:
    if sc_cell not in floor_holes:
        cx_s, cy_s = sc_cell[0] * CELL, sc_cell[1] * CELL
        floor_holes[sc_cell] = (cx_s - 1.10, cx_s + 1.10, cy_s - 1.10, cy_s + 1.10)

def _add_floor_with_pit(x0, x1, y0, y1, hx0, hx1, hy0, hy1):
    # Split upper floor into 4 surrounding quads leaving a true geometric opening [hx0..hx1] x [hy0..hy1]
    _add_quad_z(bm_flr, x0, x1, y0, hy0, Z_FLR, flip=False)
    _add_quad_z(bm_flr, x0, x1, hy1, y1, Z_FLR, flip=False)
    _add_quad_z(bm_flr, x0, hx0, hy0, hy1, Z_FLR, flip=False)
    _add_quad_z(bm_flr, hx1, x1, hy0, hy1, Z_FLR, flip=False)

    # Structural floor-slab rim thickness (0.24m lip) around the cutout edge
    rim_h = 0.24
    rim_z = Z_FLR - rim_h * 0.5
    rim_t = 0.08
    hw = hx1 - hx0
    hd = hy1 - hy0
    hcx = 0.5 * (hx0 + hx1)
    hcy = 0.5 * (hy0 + hy1)
    rim_bm = bm_acc if br_mode == 3 else bm_trim
    _add_box(rim_bm, hcx, hy0 - rim_t * 0.5, rim_z, hw + rim_t * 2.0, rim_t, rim_h)
    _add_box(rim_bm, hcx, hy1 + rim_t * 0.5, rim_z, hw + rim_t * 2.0, rim_t, rim_h)
    _add_box(rim_bm, hx0 - rim_t * 0.5, hcy, rim_z, rim_t, hd, rim_h)
    _add_box(rim_bm, hx1 + rim_t * 0.5, hcy, rim_z, rim_t, hd, rim_h)

    # Lower room directly beneath the hole (Z_PIT_FLR to Z_PIT_CEIL) so looking down reveals a real room!
    z_pit_ceil = Z_FLR - rim_h
    z_pit_flr = z_pit_ceil - 2.75
    rx0, rx1 = hx0 - 1.35, hx1 + 1.35
    ry0, ry1 = hy0 - 1.35, hy1 + 1.35
    rcx, rcy = 0.5 * (rx0 + rx1), 0.5 * (ry0 + ry1)
    rw, rd = rx1 - rx0, ry1 - ry0
    pit_h = z_pit_ceil - z_pit_flr
    pit_mid_z = 0.5 * (z_pit_flr + z_pit_ceil)

    # Lower room floor & underside ceiling (with matching opening cut out)
    _add_quad_z(bm_flr, rx0, rx1, ry0, ry1, z_pit_flr, flip=False)
    _add_quad_z(bm_ceil, rx0, rx1, ry0, hy0, z_pit_ceil, flip=True)
    _add_quad_z(bm_ceil, rx0, rx1, hy1, ry1, z_pit_ceil, flip=True)
    _add_quad_z(bm_ceil, rx0, hx0, hy0, hy1, z_pit_ceil, flip=True)
    _add_quad_z(bm_ceil, hx1, rx1, hy0, hy1, z_pit_ceil, flip=True)

    # 4 perimeter walls + baseboards of the lower room below the hole
    wt = 0.20
    _add_box(bm_wall, rcx, ry0, pit_mid_z, rw + wt, wt, pit_h)
    _add_box(bm_wall, rcx, ry1, pit_mid_z, rw + wt, wt, pit_h)
    _add_box(bm_wall, rx0, rcy, pit_mid_z, wt, rd + wt, pit_h)
    _add_box(bm_wall, rx1, rcy, pit_mid_z, wt, rd + wt, pit_h)
    _add_box(bm_trim, rcx, ry0, z_pit_flr + 0.075, rw + 0.04, wt + 0.04, 0.15)
    _add_box(bm_trim, rcx, ry1, z_pit_flr + 0.075, rw + 0.04, wt + 0.04, 0.15)
    _add_box(bm_trim, rx0, rcy, z_pit_flr + 0.075, wt + 0.04, rd + 0.04, 0.15)
    _add_box(bm_trim, rx1, rcy, z_pit_flr + 0.075, wt + 0.04, rd + 0.04, 0.15)

    # Offset fluorescent panel tucked under the lower room ceiling so soft light glows up from the lower room
    _add_box(bm_lights, hx1 + 0.65, hcy, z_pit_ceil - 0.03, 0.75, 1.35, 0.04)
    pit_lights.append((hcx + 0.35, hcy, z_pit_ceil - 0.55))

# Build Floors (with floor holes!), Ceilings (with missing-tile plenum cutouts!), Lit/Unlit Panels & Conduits
flicker_lights = []
area_light_positions = []
path_index_map = {{c: i for i, c in enumerate(path_cells)}}
bm_plenum = bmesh.new()
missing_tile_spots = []  # (cx_t, cy_t) under missing ceiling tiles for dropped tiles / stepladder
glance_targets = []      # (gx_w, gy_w, gz_w, weight) notable landmarks for curious handheld camera glances

# Pick 1-2 path cells in Level 0 (Modes 0, 1) for a missing acoustic ceiling tile exposing the dark plenum above
missing_ceil_cells = set()
if br_mode in (0, 1):
    mc_cands = [path_cells[i] for i in range(2, len(path_cells) - 2) if path_cells[i] not in floor_holes]
    br_rng.shuffle(mc_cands)
    for mc_c in mc_cands[:2]:
        missing_ceil_cells.add(mc_c)

for (gx, gy) in open_cells:
    cx = gx * CELL
    cy = gy * CELL
    x0, x1 = cx - CELL * 0.5, cx + CELL * 0.5
    y0, y1 = cy - CELL * 0.5, cy + CELL * 0.5
    if (gx, gy) in floor_holes:
        hx0, hx1, hy0, hy1 = floor_holes[(gx, gy)]
        _add_floor_with_pit(x0, x1, y0, y1, hx0, hx1, hy0, hy1)
        if (gx, gy) in path_set:
            glance_targets.append((0.5 * (hx0 + hx1), 0.5 * (hy0 + hy1), -0.45, 0.36))
    else:
        _add_quad_z(bm_flr, x0, x1, y0, y1, Z_FLR, flip=False)

    if (gx, gy) in missing_ceil_cells:
        # Cut a crisp 1.25m x 0.625m acoustic tile gap revealing the dark overhead plenum & duct!
        mx0, mx1 = cx + 0.55, cx + 1.80
        my0, my1 = cy - 0.32, cy + 0.32
        _add_quad_z(bm_ceil, x0, x1, y0, my0, Z_CEIL, flip=True)
        _add_quad_z(bm_ceil, x0, x1, my1, y1, Z_CEIL, flip=True)
        _add_quad_z(bm_ceil, x0, mx0, my0, my1, Z_CEIL, flip=True)
        _add_quad_z(bm_ceil, mx1, x1, my0, my1, Z_CEIL, flip=True)
        # Dark recessed plenum shaft & dark metal duct pipe above the missing ceiling tile
        pl_h = 0.62
        pl_z = Z_CEIL + pl_h * 0.5
        _add_quad_z(bm_plenum, mx0 - 0.1, mx1 + 0.1, my0 - 0.1, my1 + 0.1, Z_CEIL + pl_h, flip=True)
        _add_box(bm_plenum, 0.5 * (mx0 + mx1), my0, pl_z, (mx1 - mx0) + 0.08, 0.05, pl_h)
        _add_box(bm_plenum, 0.5 * (mx0 + mx1), my1, pl_z, (mx1 - mx0) + 0.08, 0.05, pl_h)
        _add_box(bm_plenum, mx0, 0.5 * (my0 + my1), pl_z, 0.05, (my1 - my0) + 0.08, pl_h)
        _add_box(bm_plenum, mx1, 0.5 * (my0 + my1), pl_z, 0.05, (my1 - my0) + 0.08, pl_h)
        _add_box(bm_trim, 0.5 * (mx0 + mx1), 0.5 * (my0 + my1) + 0.08, Z_CEIL + 0.30, (mx1 - mx0) + 0.10, 0.22, 0.18)
        missing_tile_spots.append((0.5 * (mx0 + mx1), 0.5 * (my0 + my1)))
        # Broken fallen acoustic tile resting askew on the carpet beneath the ceiling hole
        _add_box(bm_ceil, 0.5 * (mx0 + mx1) + 0.12, 0.5 * (my0 + my1) - 0.18, Z_FLR + 0.015, 0.95, 0.56, 0.025)
    else:
        _add_quad_z(bm_ceil, x0, x1, y0, y1, Z_CEIL, flip=True)

    # Recessed fluorescent ceiling panels (ON vs OFF dead-light pockets)
    is_path_cell = (gx, gy) in path_set
    p_idx = path_index_map.get((gx, gy), -1)
    is_unlit = (gx, gy) in unlit_cells
    target_light_bm = bm_lights_off if is_unlit else bm_lights

    if br_mode == 2:
        # Poolrooms: wide skylight/recessed panel centered in each tiled cell
        _add_box(target_light_bm, cx, cy, Z_CEIL - 0.025, 1.90, 1.90, 0.05)
    elif br_mode == 3:
        # Async: twin linear industrial strip lights + overhead galvanized conduit pipe cleanly inside cell
        for lx_s in (-1.1, 1.1):
            _add_box(target_light_bm, cx + lx_s, cy, Z_CEIL - 0.05, 0.28, 2.50, 0.06)
        _add_box(bm_trim, cx, cy, Z_CEIL - 0.12, 0.14, CELL - WALL_T - 0.06, 0.08)
    else:
        # Classic Level 0: iconic 2x4ft recessed fluorescent troffer diffusers
        if (not is_unlit) and is_path_cell and p_idx in (4, max(6, len(path_cells) // 2)) and len(flicker_lights) < 2:
            is_dangling = (len(flicker_lights) == 0)
            fl_z = (Z_CEIL - 0.19) if is_dangling else (Z_CEIL - 0.025)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, fl_z))
            fl_p = bpy.context.active_object
            fl_p.name = "FlickerFluorescent_" + str(p_idx)
            fl_p.scale = (1.15, 2.25, 0.05)
            if is_dangling:
                # Unhinged fluorescent light panel dangling crooked from one corner wire!
                fl_p.rotation_euler = (0.24, -0.16, 0.08)
                _add_box(bm_acc, cx - 0.45, cy - 0.85, Z_CEIL - 0.12, 0.02, 0.02, 0.24)
                glance_targets.append((cx, cy, Z_CEIL - 0.25, 0.26))
            fl_p.data.materials.append(br_emis_mat)
            flicker_lights.append((fl_p, p_idx))
        else:
            _add_box(target_light_bm, cx, cy, Z_CEIL - 0.025, 1.15, 2.25, 0.05)
            # Secondary offset diffuser in larger lobby areas
            if (gx + gy) % 2 == 0 and (gx, gy) not in missing_ceil_cells:
                _add_box(target_light_bm, cx + 1.55, cy - 1.35, Z_CEIL - 0.025, 0.85, 1.65, 0.04)

    # Schedule AREA lights ONLY in lit cells so unlit rooms fall authentically into shadow!
    if not is_unlit:
        if is_path_cell:
            area_light_positions.append((cx, cy, True, p_idx))
        elif any((gx + dx, gy + dy) in path_set for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]):
            if (gx + gy) % 2 == 0:
                area_light_positions.append((cx, cy, False, -1))

# Build Boundary Walls, Doorless Partition Cutouts & Asymmetrical Columns
# Also record clean solid walls adjacent to path cells for diegetic posters, doors, clocks, CRTs & EXIT signs
path_wall_slots = []   # (priority, p_idx, mx, my, nx, ny, is_unlit_cell)
doorway_headers = []   # (p_idx, mx, my, nx, ny, leads_to_unlit)
processed_edges = set()
for (gx, gy) in open_cells:
    cx, cy = gx * CELL, gy * CELL
    for ddx, ddy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nb = (gx + ddx, gy + ddy)
        edge_key = (min((gx, gy), nb), max((gx, gy), nb))
        if edge_key in processed_edges:
            continue
        processed_edges.add(edge_key)

        mx = cx + ddx * (CELL * 0.5)
        my = cy + ddy * (CELL * 0.5)
        is_ns = (ddx != 0)  # Wall runs North-South (along Y) if cells differ in X

        if nb not in open_cells:
            # Solid outer boundary wall sealing the maze
            in_sgn = -ddx if is_ns else -ddy
            _add_wall_segment(mx, my, is_ns, CELL + WALL_T, Z_FLR, Z_CEIL, add_trim=True, add_detail=(br_rng.random() < 0.35), inner_sign=in_sgn)
            if (gx, gy) in path_index_map:
                p_i_w = path_index_map[(gx, gy)]
                if 1 <= p_i_w <= len(path_cells) - 2:
                    # Highest priority: wall directly straight ahead before a 90-degree turn!
                    c_prev = path_cells[p_i_w - 1]
                    in_dx, in_dy = gx - c_prev[0], gy - c_prev[1]
                    is_turn_ahead = (ddx == in_dx and ddy == in_dy)
                    prio = 0 if is_turn_ahead else 1
                    path_wall_slots.append((prio, p_i_w, mx, my, -ddx, -ddy, (gx, gy) in unlit_cells))
        elif edge_key in path_edges:
            # Edge crossed by the camera along the main path:
            # Keep enclosed corridor runs continuous (no partition choke between consecutive corridor cells!)
            both_corridor = ((gx, gy) in corridor_cells) and (nb in corridor_cells)
            if both_corridor:
                pass
            elif br_rng.random() < 0.42:
                open_w = br_rng.uniform(2.45, 3.05) if br_mode != 1 else br_rng.uniform(2.55, 3.10)
                _add_doorway_partition(mx, my, is_ns, open_w)
                ia = path_index_map.get((gx, gy), -1)
                ib = path_index_map.get(nb, -1)
                if ia >= 0 and ib >= 0:
                    p_lo = min(ia, ib)
                    c_from = path_cells[p_lo]
                    c_to = path_cells[p_lo + 1]
                    fnx_d = float(c_from[0] - c_to[0])
                    fny_d = float(c_from[1] - c_to[1])
                    doorway_headers.append((p_lo, mx, my, fnx_d, fny_d, c_to in unlit_cells))
            elif br_rng.random() < 0.48:
                # Open pillared lobby transition: place a square column well clear of the center path
                col_sgn = br_rng.choice([-1.0, 1.0])
                col_x = mx if is_ns else (mx + col_sgn * 1.98)
                col_y = (my + col_sgn * 1.98) if is_ns else my
                col_sz = 0.72 if br_mode == 2 else 0.64
                _add_box(bm_wall, col_x, col_y, Z_FLR + WALL_H * 0.5, col_sz, col_sz, WALL_H)
                if br_mode in (0, 1, 2):
                    _add_box(bm_trim, col_x, col_y, Z_FLR + 0.075, col_sz + 0.05, col_sz + 0.05, 0.15)
            elif br_mode in (0, 1) and br_rng.random() < 0.38:
                # Waist-high office half-partition wall (1.18m tall) jutting from one side so you see over it!
                hw_sgn = br_rng.choice([-1.0, 1.0])
                hw_len = 1.50
                hw_off = hw_sgn * (CELL * 0.5 - hw_len * 0.5)
                hwx = mx if is_ns else (mx + hw_off)
                hwy = (my + hw_off) if is_ns else my
                _add_wall_segment(hwx, hwy, is_ns, hw_len, Z_FLR, Z_FLR + 1.18, add_trim=True)
                _add_box(bm_trim, hwx, hwy, Z_FLR + 1.20, (WALL_T + 0.05) if is_ns else (hw_len + 0.04), (hw_len + 0.04) if is_ns else (WALL_T + 0.05), 0.045)
        else:
            # Interior edge into a side room / cross-corridor
            if br_rng.random() < 0.75:
                _add_doorway_partition(mx, my, is_ns, br_rng.uniform(2.10, 2.85))

def _finalize_bmesh(bm, name, mat):
    if len(bm.verts) == 0:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

_finalize_bmesh(bm_flr, "BackroomsFloor", br_floor_mat)
_finalize_bmesh(bm_ceil, "BackroomsCeiling", br_ceil_mat)
_finalize_bmesh(bm_wall, "BackroomsWalls", br_wall_mat)
_finalize_bmesh(bm_trim, "BackroomsTrim", br_trim_mat)
_finalize_bmesh(bm_acc, "BackroomsAccent", br_accent_mat)
_finalize_bmesh(bm_lights, "BackroomsLightsStatic", br_emis_mat)
_finalize_bmesh(bm_lights_off, "BackroomsLightsOff", br_light_off_mat)
_finalize_bmesh(bm_plenum, "BackroomsPlenumVoid", br_entity_mat)

# -------------------------------------------------------------------------
# 4. Bright Overhead Rectangular Fluorescent AREA Lights + Pit Room Lights
# -------------------------------------------------------------------------
# Cap total EEVEE area lights (~26 max) distributed evenly across LIT path + side halls
max_lights = 26
path_lights = [p for p in area_light_positions if p[2]]
side_lights = [p for p in area_light_positions if not p[2]]
step_p = max(1, len(path_lights) // 18) if len(path_lights) > 18 else 1
selected_lights = path_lights[::step_p]
rem_slots = max(0, max_lights - len(selected_lights))
if rem_slots > 0 and side_lights:
    step_s = max(1, len(side_lights) // rem_slots) if len(side_lights) > rem_slots else 1
    selected_lights.extend(side_lights[::step_s][:rem_slots])

flicker_area_lights = []
for l_idx, (lx, ly, is_p, p_idx_l) in enumerate(selected_lights):
    ldata = bpy.data.lights.new("FluorescentArea_" + str(l_idx), type='AREA')
    ldata.shape = 'RECTANGLE'
    ldata.size = 1.6 if br_mode == 2 else 1.25
    ldata.size_y = 1.6 if br_mode == 2 else 2.20
    ldata.energy = area_light_energy
    ldata.color = area_light_col
    ldata.use_custom_distance = True
    ldata.cutoff_distance = 10.5
    if hasattr(ldata, "use_shadow"):
        ldata.use_shadow = bool(is_p)
    lobj = bpy.data.objects.new(ldata.name, ldata)
    scene.collection.objects.link(lobj)
    lobj.location = (lx, ly, Z_CEIL - 0.14)
    lobj.rotation_euler = (0.0, 0.0, 0.0)  # Points straight down (-Z)

    for fl_p, fl_pidx in flicker_lights:
        if is_p and p_idx_l == fl_pidx:
            flicker_area_lights.append((fl_p, ldata, fl_pidx, area_light_energy))

# Subtle warm lights inside the lower rooms underneath each floor hole (alternating dim & moody)
for pit_i, (plx, ply, plz) in enumerate(pit_lights[:6]):
    pdata_pit = bpy.data.lights.new("PitLowerRoomLight_" + str(pit_i), type='POINT')
    pdata_pit.energy = 68.0 if (pit_i % 2 == 0) else 38.0
    pdata_pit.color = area_light_col
    pdata_pit.use_custom_distance = True
    pdata_pit.cutoff_distance = 7.5
    if hasattr(pdata_pit, "use_shadow"):
        pdata_pit.use_shadow = False
    pobj_pit = bpy.data.objects.new(pdata_pit.name, pdata_pit)
    scene.collection.objects.link(pobj_pit)
    pobj_pit.location = (plx, ply, plz)

# Gentle camcorder auto-gain fill light (subtle enough that unlit rooms stay dramatically dark)
cam_fill_data = bpy.data.lights.new("CamcorderSoftFill", type='POINT')
cam_fill_data.energy = 16.0
cam_fill_data.color = area_light_col
cam_fill_data.use_custom_distance = True
cam_fill_data.cutoff_distance = 7.5
if hasattr(cam_fill_data, "use_shadow"):
    cam_fill_data.use_shadow = False
cam_fill_obj = bpy.data.objects.new("CamcorderSoftFill", cam_fill_data)
scene.collection.objects.link(cam_fill_obj)
cam_fill_obj.parent = cam
cam_fill_obj.location = (0.0, 0.0, 0.15)

# -------------------------------------------------------------------------
# 4b. Diegetic Music Wall Artifacts: Async Posters, Musical Stave Graffiti & Live 1990s CRTs
# -------------------------------------------------------------------------
br_crt_tex_nodes = []
if br_mode != 2 and path_wall_slots:
    def _make_uv_wall_quad(name, wx, wy, wz, nx, ny, quad_w, quad_h, mat, tilt_rad=0.0):
        # Right vector looking at the wall face: forward=(-nx,-ny,0) x up=(0,0,1) = (-ny, nx, 0)
        rx, ry = float(-ny), float(nx)
        ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
        # Tilted basis vectors in wall plane
        ux, uy, uz = rx * ct, ry * ct, st
        vx, vy, vz = -rx * st, -ry * st, ct
        hw, hh = quad_w * 0.5, quad_h * 0.5

        bm_q = bmesh.new()
        uv_lay = bm_q.loops.layers.uv.new("UVMap")
        c0 = (wx - ux * hw - vx * hh, wy - uy * hw - vy * hh, wz - uz * hw - vz * hh)
        c1 = (wx + ux * hw - vx * hh, wy + uy * hw - vy * hh, wz + uz * hw - vz * hh)
        c2 = (wx + ux * hw + vx * hh, wy + uy * hw + vy * hh, wz + uz * hw + vz * hh)
        c3 = (wx - ux * hw + vx * hh, wy - uy * hw + vy * hh, wz - uz * hw + vz * hh)
        vs = [bm_q.verts.new(p) for p in (c0, c1, c2, c3)]
        face = bm_q.faces.new((vs[0], vs[1], vs[2], vs[3]))
        for lp, uv_pt in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            lp[uv_lay].uv = uv_pt
        mesh_q = bpy.data.meshes.new(name + "Mesh")
        bm_q.to_mesh(mesh_q)
        bm_q.free()
        obj_q = bpy.data.objects.new(name, mesh_q)
        scene.collection.objects.link(obj_q)
        obj_q.data.materials.append(mat)
        return obj_q

    def _make_img_mat(name, img_path, use_alpha=False, is_emis=False, emis_strength=2.8, roughness=0.86, bounce=0.05):
        mat, nt = _br_new_mat(name)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.extension = 'CLIP'
        try:
            tex.image = bpy.data.images.load(img_path, check_existing=True)
        except Exception:
            tex.image = None
        if is_emis:
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Strength"].default_value = float(emis_strength)
            nt.links.new(tex.outputs["Color"], em.inputs["Color"])
            _br_attach_surface(mat, em.outputs["Emission"], wire_color=(0.25, 1.0, 0.45, 1.0))
        else:
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Roughness"].default_value = float(roughness)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if use_alpha:
                nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
                if hasattr(mat, "blend_method"):
                    try:
                        mat.blend_method = 'BLEND'
                    except Exception:
                        pass
            else:
                _br_set_bsdf_emission(nt, bsdf, tex.outputs["Color"], bounce)
            _br_attach_surface(mat, bsdf.outputs["BSDF"], wire_color=(1.0, 0.88, 0.32, 1.0))
        return mat, tex

    # Sort wall slots: prioritize turn-ahead walls and space artifacts nicely along the path
    sorted_slots = sorted(path_wall_slots, key=lambda s: (s[0], s[1]))
    chosen_slots = []
    used_p_indices = set()
    # Keep slots spaced across distinct cells along the camera path (up to 6 diegetic wall artifacts)
    for slot in sorted_slots:
        p_i_s = slot[1]
        if p_i_s in used_p_indices:
            continue
        if any(abs(p_i_s - up) < 2 for up in used_p_indices) and len(chosen_slots) >= 2:
            continue
        chosen_slots.append(slot)
        used_p_indices.add(p_i_s)
        if len(chosen_slots) >= 6:
            break
    # Sort chosen slots along travel order so artifacts appear naturally as you explore
    chosen_slots.sort(key=lambda s: s[1])

    # Load shared poster / stave / CRT materials
    mat_poster_wave = None
    mat_poster_spec = None
    mat_stave_decal = None
    mat_crt_screen = None
    mat_crt_case = None
    mat_crt_led = None

    if br_poster_wave_path:
        mat_poster_wave, _ = _make_img_mat("BackroomsPosterWaveMat", br_poster_wave_path, use_alpha=False, is_emis=False, roughness=0.88, bounce=0.06)
    if br_poster_spec_path:
        mat_poster_spec, _ = _make_img_mat("BackroomsPosterSpecMat", br_poster_spec_path, use_alpha=False, is_emis=False, roughness=0.88, bounce=0.06)
    if br_stave_decal_path and br_mode in (0, 1):
        mat_stave_decal, _ = _make_img_mat("BackroomsStaveGraffitiMat", br_stave_decal_path, use_alpha=True, is_emis=False, roughness=0.90, bounce=0.0)

    first_crt_path = br_crt_frames.get(1) or (next(iter(br_crt_frames.values())) if br_crt_frames else "")
    if first_crt_path:
        mat_crt_screen, crt_tex_n = _make_img_mat("BackroomsCRTScreenMat", first_crt_path, use_alpha=False, is_emis=True, emis_strength=2.9)
        br_crt_tex_nodes.append(crt_tex_n)

        mat_crt_case, cc_nt = _br_new_mat("BackroomsCRTCaseMat")
        cc_bsdf = cc_nt.nodes.new("ShaderNodeBsdfPrincipled")
        cc_col = (0.18, 0.20, 0.21, 1.0) if br_mode == 3 else (0.58, 0.54, 0.42, 1.0)
        cc_bsdf.inputs["Base Color"].default_value = cc_col
        cc_bsdf.inputs["Roughness"].default_value = 0.52
        _br_set_bsdf_emission(cc_nt, cc_bsdf, cc_col, 0.03)
        _br_attach_surface(mat_crt_case, cc_bsdf.outputs["BSDF"], wire_color=(0.75, 0.72, 0.60, 1.0))

        mat_crt_led, cl_nt = _br_new_mat("BackroomsCRTLedMat")
        cl_em = cl_nt.nodes.new("ShaderNodeEmission")
        cl_em.inputs["Color"].default_value = (1.0, 0.14, 0.08, 1.0)
        cl_em.inputs["Strength"].default_value = 8.0
        _br_attach_surface(mat_crt_led, cl_em.outputs["Emission"], wire_color=(1.0, 0.2, 0.1, 1.0))

    # Build a balanced sequence of artifacts: Waveform Poster, CRT Monitor, Stave Graffiti, Spectrum Poster, CRT Monitor, Stave/Poster
    artifact_plan = (
        ["poster_wave", "crt", "poster_spec", "crt", "poster_wave", "poster_spec"]
        if br_mode == 3
        else ["poster_wave", "stave", "crt", "poster_spec", "stave", "crt"]
    )
    crt_glow_col = (1.0, 0.72, 0.16) if br_crt_phosphor == "amber" else (0.18, 0.96, 0.42)
    bm_crt_cases = bmesh.new()
    bm_crt_leds = bmesh.new()

    for idx_a, (prio_s, p_i_s, mx_w, my_w, nx_w, ny_w, is_unlit_w) in enumerate(chosen_slots):
        kind = artifact_plan[idx_a % len(artifact_plan)]
        # Prefer putting a CRT monitor in an unlit dark room whenever one lands there!
        if is_unlit_w and first_crt_path and kind != "crt":
            kind = "crt"

        wall_face_off = WALL_T * 0.5 + 0.012
        wx = mx_w + nx_w * wall_face_off
        wy = my_w + ny_w * wall_face_off

        if kind == "poster_wave" and mat_poster_wave is not None:
            tilt = br_rng.uniform(-0.028, 0.028)
            _make_uv_wall_quad("BackroomsPosterWave_" + str(idx_a), wx, wy, 1.62, nx_w, ny_w, 1.42, 1.00, mat_poster_wave, tilt_rad=tilt)
        elif kind == "poster_spec" and mat_poster_spec is not None:
            tilt = br_rng.uniform(-0.028, 0.028)
            _make_uv_wall_quad("BackroomsPosterSpec_" + str(idx_a), wx, wy, 1.62, nx_w, ny_w, 1.42, 1.00, mat_poster_spec, tilt_rad=tilt)
        elif kind == "stave" and mat_stave_decal is not None:
            # Wide charcoal 5-line musical stave scrawled right onto the yellow wallpaper
            _make_uv_wall_quad("BackroomsStaveGraffiti_" + str(idx_a), wx, wy, 1.56, nx_w, ny_w, 3.10, 1.16, mat_stave_decal, tilt_rad=br_rng.uniform(-0.018, 0.018))
        elif kind == "crt" and mat_crt_screen is not None:
            # 1990s chunky wall-mounted CRT oscilloscope / spectrum terminal
            crt_depth = 0.24
            crt_w = 0.88
            crt_h = 0.66
            crt_z = 1.54
            cx_m = mx_w + nx_w * (WALL_T * 0.5 + crt_depth * 0.5)
            cy_m = my_w + ny_w * (WALL_T * 0.5 + crt_depth * 0.5)
            is_ns_m = (nx_w != 0)
            sx_m = crt_depth if is_ns_m else crt_w
            sy_m = crt_w if is_ns_m else crt_depth
            _add_box(bm_crt_cases, cx_m, cy_m, crt_z, sx_m, sy_m, crt_h)
            # Wall mount bracket beneath CRT
            _add_box(bm_crt_cases, cx_m, cy_m, crt_z - crt_h * 0.5 - 0.04, sx_m * 0.72, sy_m * 0.72, 0.08)

            # Recessed live phosphor screen quad on the front face of the CRT housing
            scr_x = mx_w + nx_w * (WALL_T * 0.5 + crt_depth + 0.008)
            scr_y = my_w + ny_w * (WALL_T * 0.5 + crt_depth + 0.008)
            _make_uv_wall_quad("BackroomsCRTScreen_" + str(idx_a), scr_x, scr_y, crt_z + 0.02, nx_w, ny_w, 0.72, 0.52, mat_crt_screen, tilt_rad=0.0)

            # Tiny glowing red power LED in bottom-right bezel corner
            rx_m, ry_m = float(-ny_w), float(nx_w)
            led_x = scr_x + rx_m * 0.34
            led_y = scr_y + ry_m * 0.34
            _add_box(bm_crt_leds, led_x, led_y, crt_z - 0.28, 0.025, 0.025, 0.025)

            # Subtle eerie phosphor glow light spilling out from CRT screen onto nearby walls/carpet
            crt_lt = bpy.data.lights.new("CRTPhosphorGlow_" + str(idx_a), type='POINT')
            crt_lt.energy = 36.0 if is_unlit_w else 22.0
            crt_lt.color = crt_glow_col
            crt_lt.use_custom_distance = True
            crt_lt.cutoff_distance = 5.5
            if hasattr(crt_lt, "use_shadow"):
                crt_lt.use_shadow = False
            crt_lt_obj = bpy.data.objects.new(crt_lt.name, crt_lt)
            scene.collection.objects.link(crt_lt_obj)
            crt_lt_obj.location = (mx_w + nx_w * (WALL_T * 0.5 + crt_depth + 0.35), my_w + ny_w * (WALL_T * 0.5 + crt_depth + 0.35), crt_z)
            glance_targets.append((scr_x, scr_y, crt_z, 0.32))

    if mat_crt_case is not None:
        _finalize_bmesh(bm_crt_cases, "BackroomsCRTCases", mat_crt_case)
    else:
        bm_crt_cases.free()
    if mat_crt_led is not None:
        _finalize_bmesh(bm_crt_leds, "BackroomsCRTLeds", mat_crt_led)
    else:
        bm_crt_leds.free()

# -------------------------------------------------------------------------
# 4c. Liminal Floor Props: Lone Wooden/Office Chairs, Standing Sign Posts & Yellow Caution Signs
# -------------------------------------------------------------------------
def _add_rot_box(bm, ox, oy, oz, lx, ly, lz, sx, sy, sz, yaw_rad, pitch_rad=0.0, roll_rad=0.0):
    # Builds a box at local (lx, ly, lz) rotated by Euler(pitch, roll, yaw) around anchor (ox, oy, oz)
    rot_m = mathutils.Euler((pitch_rad, roll_rad, yaw_rad), 'XYZ').to_matrix()
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    local_corners = [
        (lx - hx, ly - hy, lz - hz),
        (lx + hx, ly - hy, lz - hz),
        (lx + hx, ly + hy, lz - hz),
        (lx - hx, ly + hy, lz - hz),
        (lx - hx, ly - hy, lz + hz),
        (lx + hx, ly - hy, lz + hz),
        (lx + hx, ly + hy, lz + hz),
        (lx - hx, ly + hy, lz + hz),
    ]
    anchor = mathutils.Vector((ox, oy, oz))
    vs = [bm.verts.new(anchor + (rot_m @ mathutils.Vector(c))) for c in local_corners]
    bm.faces.new((vs[0], vs[3], vs[2], vs[1]))
    bm.faces.new((vs[4], vs[5], vs[6], vs[7]))
    bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
    bm.faces.new((vs[2], vs[3], vs[7], vs[6]))
    bm.faces.new((vs[0], vs[4], vs[7], vs[3]))
    bm.faces.new((vs[1], vs[2], vs[6], vs[5]))

def _build_lone_chair(bm_wood, bm_metal, ox, oy, yaw_rad, sink_z=0.0, pitch_rad=0.0, roll_rad=0.0):
    # Classic misplaced Backrooms wooden/office chair (optionally no-clipped halfway into the floor!)
    oz = Z_FLR + sink_z
    seat_z = 0.45
    _add_rot_box(bm_wood, ox, oy, oz, 0.0, 0.0, seat_z, 0.48, 0.46, 0.045, yaw_rad, pitch_rad, roll_rad)
    # 4 legs + lower cross-stretchers
    for lx_l in (-0.20, 0.20):
        for ly_l in (-0.19, 0.19):
            _add_rot_box(bm_metal, ox, oy, oz, lx_l, ly_l, seat_z * 0.5, 0.036, 0.036, seat_z, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_metal, ox, oy, oz, 0.0, -0.19, 0.16, 0.40, 0.025, 0.025, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_metal, ox, oy, oz, 0.0, 0.19, 0.16, 0.40, 0.025, 0.025, yaw_rad, pitch_rad, roll_rad)
    # Backrest uprights (+Y local back) + horizontal slats
    for lx_b in (-0.20, 0.20):
        _add_rot_box(bm_metal, ox, oy, oz, lx_b, 0.20, seat_z + 0.24, 0.036, 0.036, 0.48, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_wood, ox, oy, oz, 0.0, 0.20, seat_z + 0.40, 0.46, 0.035, 0.14, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_wood, ox, oy, oz, 0.0, 0.20, seat_z + 0.22, 0.42, 0.030, 0.08, yaw_rad, pitch_rad, roll_rad)

def _build_aframe_caution(bm_yellow, bm_dark, ox, oy, yaw_rad, sink_z=0.0, pitch_rad=0.0, roll_rad=0.0):
    # Iconic yellow plastic A-frame "WET FLOOR / CAUTION" floor sign (optionally no-clipped into the carpet)
    oz = Z_FLR + sink_z
    rot_m = mathutils.Euler((pitch_rad, roll_rad, yaw_rad), 'XYZ').to_matrix()
    anchor = mathutils.Vector((ox, oy, oz))
    def _rot_pt(lx, ly, lz):
        return anchor + (rot_m @ mathutils.Vector((lx, ly, lz)))
    def _add_slanted_slab(bm, x_hw_bot, x_hw_top, y_bot, y_top, z_bot, z_top, thick, sgn):
        # Builds a crisp slanted thin slab tilted from (y_bot, z_bot) up to (y_top, z_top)
        dy, dz = (y_top - y_bot), (z_top - z_bot)
        l_n = max(1e-5, math.hypot(dy, dz))
        # Outward normal perpendicular to slab in Y-Z plane
        ny_o = sgn * (dz / l_n) * thick
        nz_o = -sgn * (dy / l_n) * thick
        b0 = bm.verts.new(_rot_pt(-x_hw_bot, y_bot, z_bot))
        b1 = bm.verts.new(_rot_pt(x_hw_bot, y_bot, z_bot))
        t1 = bm.verts.new(_rot_pt(x_hw_top, y_top, z_top))
        t0 = bm.verts.new(_rot_pt(-x_hw_top, y_top, z_top))
        ob0 = bm.verts.new(_rot_pt(-x_hw_bot, y_bot + ny_o, z_bot + nz_o))
        ob1 = bm.verts.new(_rot_pt(x_hw_bot, y_bot + ny_o, z_bot + nz_o))
        ot1 = bm.verts.new(_rot_pt(x_hw_top, y_top + ny_o, z_top + nz_o))
        ot0 = bm.verts.new(_rot_pt(-x_hw_top, y_top + ny_o, z_top + nz_o))
        bm.faces.new((b0, b1, t1, t0))
        bm.faces.new((ob0, ot0, ot1, ob1))
        bm.faces.new((b0, ob0, ob1, b1))
        bm.faces.new((t0, t1, ot1, ot0))
        bm.faces.new((b0, t0, ot0, ob0))
        bm.faces.new((b1, ob1, ot1, t1))

    for sgn in (-1.0, 1.0):
        _add_slanted_slab(bm_yellow, 0.17, 0.13, sgn * 0.21, sgn * 0.02, 0.0, 0.66, 0.022, sgn)
        # Dark hazard emblem patch on the outer slanted face
        _add_slanted_slab(bm_dark, 0.085, 0.075, sgn * 0.145, sgn * 0.085, 0.24, 0.45, 0.032, sgn)
    # Top hinge handle bar
    _add_rot_box(bm_yellow, ox, oy, oz, 0.0, 0.0, 0.67, 0.26, 0.05, 0.05, yaw_rad, pitch_rad, roll_rad)

def _build_filing_cabinet(bm_metal, bm_chrome, ox, oy, yaw_rad, sink_z=0.0, pitch_rad=0.0, roll_rad=0.0):
    # 1990s 4-drawer steel office filing cabinet (0.48 x 0.62 x 1.32m) with one drawer pulled half-open!
    oz = Z_FLR + sink_z
    _add_rot_box(bm_metal, ox, oy, oz, 0.0, 0.0, 0.66, 0.48, 0.62, 1.32, yaw_rad, pitch_rad, roll_rad)
    open_idx = 2  # Second drawer from top pulled out
    for di in range(4):
        dz = 0.19 + di * 0.31
        pull = 0.24 if di == open_idx else 0.015
        _add_rot_box(bm_metal, ox, oy, oz, 0.0, -0.31 - pull * 0.5, dz, 0.42, 0.03 + pull, 0.27, yaw_rad, pitch_rad, roll_rad)
        _add_rot_box(bm_chrome, ox, oy, oz, 0.0, -0.33 - pull, dz + 0.04, 0.14, 0.025, 0.025, yaw_rad, pitch_rad, roll_rad)

def _build_stepladder(bm_wood, bm_metal, ox, oy, yaw_rad):
    # Classic wooden A-frame maintenance step-ladder (~1.42m tall, placed near wall or missing ceiling tile)
    oz = Z_FLR
    rot_m = mathutils.Euler((0.0, 0.0, yaw_rad), 'XYZ').to_matrix()
    for sx_l in (-0.22, 0.22):
        # Front climbing rails (tilted back slightly) & rear support legs
        _add_rot_box(bm_wood, ox, oy, oz, sx_l, -0.18, 0.71, 0.04, 0.07, 1.44, yaw_rad, pitch_rad=-0.16)
        _add_rot_box(bm_wood, ox, oy, oz, sx_l, 0.22, 0.71, 0.04, 0.05, 1.44, yaw_rad, pitch_rad=0.16)
    for si in range(4):
        sz_s = 0.28 + si * 0.28
        sy_s = -0.26 + si * 0.055
        _add_rot_box(bm_wood, ox, oy, oz, 0.0, sy_s, sz_s, 0.44, 0.11, 0.03, yaw_rad)
    _add_rot_box(bm_wood, ox, oy, oz, 0.0, 0.02, 1.42, 0.48, 0.20, 0.035, yaw_rad)
    _add_rot_box(bm_metal, ox, oy, oz, 0.0, 0.02, 0.68, 0.44, 0.34, 0.02, yaw_rad)

def _build_cardboard_box(bm_box, ox, oy, yaw_rad, sink_z=0.0, pitch_rad=0.0, roll_rad=0.0):
    # Misplaced corrugated cardboard archive box with slightly ajar top flaps
    oz = Z_FLR + sink_z
    _add_rot_box(bm_box, ox, oy, oz, 0.0, 0.0, 0.21, 0.50, 0.42, 0.42, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_box, ox, oy, oz, 0.0, -0.21, 0.46, 0.50, 0.16, 0.015, yaw_rad, pitch_rad=pitch_rad - 0.55, roll_rad=roll_rad)
    _add_rot_box(bm_box, ox, oy, oz, 0.0, 0.21, 0.45, 0.50, 0.16, 0.015, yaw_rad, pitch_rad=pitch_rad + 0.45, roll_rad=roll_rad)

def _build_office_desk(bm_wood, bm_metal, ox, oy, yaw_rad, sink_z=0.0, pitch_rad=0.0, roll_rad=0.0):
    # 1990s institutional steel-and-laminate office desk (1.18 x 0.60 x 0.74m)
    oz = Z_FLR + sink_z
    _add_rot_box(bm_wood, ox, oy, oz, 0.0, 0.0, 0.73, 1.18, 0.60, 0.045, yaw_rad, pitch_rad, roll_rad)
    # Right side drawer pedestal + left steel legs
    _add_rot_box(bm_metal, ox, oy, oz, 0.36, 0.0, 0.36, 0.40, 0.54, 0.70, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_metal, ox, oy, oz, -0.52, -0.24, 0.36, 0.045, 0.045, 0.72, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_metal, ox, oy, oz, -0.52, 0.24, 0.36, 0.045, 0.045, 0.72, yaw_rad, pitch_rad, roll_rad)
    _add_rot_box(bm_metal, ox, oy, oz, -0.10, 0.25, 0.46, 0.80, 0.025, 0.44, yaw_rad, pitch_rad, roll_rad)

def _build_traffic_cone(bm_orange, bm_white, ox, oy):
    # Bright safety-orange Async traffic cone with white reflective collar band (~0.62m tall)
    _add_box(bm_orange, ox, oy, Z_FLR + 0.02, 0.32, 0.32, 0.04)
    for zi, (z0_c, z1_c, r0_c, r1_c, is_w) in enumerate([
        (0.04, 0.26, 0.125, 0.090, False),
        (0.26, 0.40, 0.090, 0.068, True),
        (0.40, 0.62, 0.068, 0.032, False),
    ]):
        bm_t = bm_white if is_w else bm_orange
        n_seg = 8
        ring0, ring1 = [], []
        for k_c in range(n_seg):
            ang = k_c * (math.tau / n_seg)
            ring0.append(bm_t.verts.new((ox + r0_c * math.cos(ang), oy + r0_c * math.sin(ang), Z_FLR + z0_c)))
            ring1.append(bm_t.verts.new((ox + r1_c * math.cos(ang), oy + r1_c * math.sin(ang), Z_FLR + z1_c)))
        for k_c in range(n_seg):
            kn = (k_c + 1) % n_seg
            bm_t.faces.new((ring0[k_c], ring0[kn], ring1[kn], ring1[k_c]))
        if zi == 2:
            bm_t.faces.new(tuple(ring1))

# Additional prop materials (orange cone, white reflective collar, cardboard, filing steel, brass, red EXIT glow)
mat_cone_orange, co_nt = _br_new_mat("BackroomsConeOrangeMat")
co_bsdf = co_nt.nodes.new("ShaderNodeBsdfPrincipled")
co_col = (0.96, 0.30, 0.03, 1.0)
co_bsdf.inputs["Base Color"].default_value = co_col
co_bsdf.inputs["Roughness"].default_value = 0.36
_br_set_bsdf_emission(co_nt, co_bsdf, co_col, 0.08)
_br_attach_surface(mat_cone_orange, co_bsdf.outputs["BSDF"], wire_color=(1.0, 0.45, 0.08, 1.0))

mat_cone_white, cwh_nt = _br_new_mat("BackroomsConeWhiteMat")
cwh_bsdf = cwh_nt.nodes.new("ShaderNodeBsdfPrincipled")
cwh_col = (0.94, 0.95, 0.94, 1.0)
cwh_bsdf.inputs["Base Color"].default_value = cwh_col
cwh_bsdf.inputs["Roughness"].default_value = 0.25
_br_set_bsdf_emission(cwh_nt, cwh_bsdf, cwh_col, 0.14)
_br_attach_surface(mat_cone_white, cwh_bsdf.outputs["BSDF"], wire_color=(1.0, 1.0, 1.0, 1.0))

mat_cardboard, cb_nt = _br_new_mat("BackroomsCardboardMat")
cb_bsdf = cb_nt.nodes.new("ShaderNodeBsdfPrincipled")
cb_col = (0.48, 0.34, 0.18, 1.0)
cb_bsdf.inputs["Base Color"].default_value = cb_col
cb_bsdf.inputs["Roughness"].default_value = 0.88
_br_set_bsdf_emission(cb_nt, cb_bsdf, cb_col, 0.02)
_br_attach_surface(mat_cardboard, cb_bsdf.outputs["BSDF"], wire_color=(0.75, 0.55, 0.30, 1.0))

mat_brass, brs_nt = _br_new_mat("BackroomsBrassMat")
brs_bsdf = brs_nt.nodes.new("ShaderNodeBsdfPrincipled")
brs_col = (0.82, 0.64, 0.22, 1.0)
brs_bsdf.inputs["Base Color"].default_value = brs_col
brs_bsdf.inputs["Metallic"].default_value = 0.90
brs_bsdf.inputs["Roughness"].default_value = 0.24
_br_attach_surface(mat_brass, brs_bsdf.outputs["BSDF"], wire_color=(1.0, 0.82, 0.32, 1.0))

def _build_boombox(bm_dark, bm_metal, bm_led, ox, oy, yaw_rad):
    # Retro 1990s portable cassette boombox sitting alone on the carpet (diegetic music source!)
    oz = Z_FLR
    _add_rot_box(bm_dark, ox, oy, oz, 0.0, 0.0, 0.125, 0.54, 0.16, 0.25, yaw_rad)
    # Top carrying handle uprights + grip bar
    _add_rot_box(bm_metal, ox, oy, oz, -0.18, 0.0, 0.28, 0.025, 0.025, 0.07, yaw_rad)
    _add_rot_box(bm_metal, ox, oy, oz, 0.18, 0.0, 0.28, 0.025, 0.025, 0.07, yaw_rad)
    _add_rot_box(bm_metal, ox, oy, oz, 0.0, 0.0, 0.315, 0.39, 0.028, 0.025, yaw_rad)
    # Twin front speaker grilles (-Y local front) + center cassette deck + glowing VU meter strip
    for sx_sp in (-0.17, 0.17):
        _add_rot_box(bm_metal, ox, oy, oz, sx_sp, -0.085, 0.12, 0.15, 0.015, 0.15, yaw_rad)
    _add_rot_box(bm_metal, ox, oy, oz, 0.0, -0.084, 0.10, 0.11, 0.012, 0.09, yaw_rad)
    _add_rot_box(bm_led, ox, oy, oz, 0.0, -0.086, 0.19, 0.14, 0.010, 0.022, yaw_rad)

mat_fire_red, fr_nt = _br_new_mat("BackroomsFireAlarmRedMat")
fr_bsdf = fr_nt.nodes.new("ShaderNodeBsdfPrincipled")
fr_col = (0.78, 0.04, 0.03, 1.0)
fr_bsdf.inputs["Base Color"].default_value = fr_col
fr_bsdf.inputs["Roughness"].default_value = 0.28
_br_set_bsdf_emission(fr_nt, fr_bsdf, fr_col, 0.05)
_br_attach_surface(mat_fire_red, fr_bsdf.outputs["BSDF"], wire_color=(1.0, 0.14, 0.10, 1.0))

mat_beacon_amber, bca_nt = _br_new_mat("BackroomsBeaconAmberMat")
bca_em = bca_nt.nodes.new("ShaderNodeEmission")
bca_em.inputs["Color"].default_value = (1.0, 0.56, 0.04, 1.0)
bca_em.inputs["Strength"].default_value = 12.0
_br_attach_surface(mat_beacon_amber, bca_em.outputs["Emission"], wire_color=(1.0, 0.62, 0.08, 1.0))

# Materials for floor props
mat_chair_wood, cw_nt = _br_new_mat("BackroomsChairWoodMat")
cw_bsdf = cw_nt.nodes.new("ShaderNodeBsdfPrincipled")
cw_col = (0.86, 0.90, 0.92, 1.0) if br_mode == 2 else (0.34, 0.19, 0.08, 1.0)
cw_bsdf.inputs["Base Color"].default_value = cw_col
cw_bsdf.inputs["Roughness"].default_value = 0.38 if br_mode == 2 else 0.56
_br_set_bsdf_emission(cw_nt, cw_bsdf, cw_col, 0.025)
_br_attach_surface(mat_chair_wood, cw_bsdf.outputs["BSDF"], wire_color=(0.85, 0.62, 0.25, 1.0))

mat_prop_metal, pm_nt = _br_new_mat("BackroomsPropMetalMat")
pm_bsdf = pm_nt.nodes.new("ShaderNodeBsdfPrincipled")
pm_col = (0.36, 0.38, 0.40, 1.0) if br_mode != 2 else (0.78, 0.84, 0.88, 1.0)
pm_bsdf.inputs["Base Color"].default_value = pm_col
pm_bsdf.inputs["Metallic"].default_value = 0.78
pm_bsdf.inputs["Roughness"].default_value = 0.34
_br_set_bsdf_emission(pm_nt, pm_bsdf, pm_col, 0.02)
_br_attach_surface(mat_prop_metal, pm_bsdf.outputs["BSDF"], wire_color=(0.80, 0.86, 0.90, 1.0))

mat_caution_yellow, cy_nt = _br_new_mat("BackroomsCautionSignMat")
cy_bsdf = cy_nt.nodes.new("ShaderNodeBsdfPrincipled")
cy_col = (0.94, 0.72, 0.04, 1.0)
cy_bsdf.inputs["Base Color"].default_value = cy_col
cy_bsdf.inputs["Roughness"].default_value = 0.34
_br_set_bsdf_emission(cy_nt, cy_bsdf, cy_col, 0.05)
_br_attach_surface(mat_caution_yellow, cy_bsdf.outputs["BSDF"], wire_color=(1.0, 0.85, 0.10, 1.0))

mat_sign_face = None
if br_sign_plate_path and br_mode != 2:
    mat_sign_face, sf_nt = _br_new_mat("BackroomsSignPostFaceMat")
    sf_tex = sf_nt.nodes.new("ShaderNodeTexImage")
    sf_tex.extension = 'CLIP'
    try:
        sf_tex.image = bpy.data.images.load(br_sign_plate_path, check_existing=True)
    except Exception:
        sf_tex.image = None
    sf_bsdf = sf_nt.nodes.new("ShaderNodeBsdfPrincipled")
    sf_bsdf.inputs["Roughness"].default_value = 0.38
    sf_nt.links.new(sf_tex.outputs["Color"], sf_bsdf.inputs["Base Color"])
    _br_set_bsdf_emission(sf_nt, sf_bsdf, sf_tex.outputs["Color"], 0.06)
    _br_attach_surface(mat_sign_face, sf_bsdf.outputs["BSDF"], wire_color=(1.0, 0.88, 0.25, 1.0))

bm_prop_wood = bmesh.new()
bm_prop_metal = bmesh.new()
bm_prop_yellow = bmesh.new()
bm_prop_orange = bmesh.new()
bm_prop_white = bmesh.new()
bm_prop_box = bmesh.new()
bm_prop_brass = bmesh.new()
bm_prop_dark = bmesh.new()
bm_prop_beacon = bmesh.new()
bm_prop_red = bmesh.new()

# Safety orange cones + yellow caution barrier tape beside walkway-adjacent floor pits!
if br_mode != 2:
    for (gx_ph, gy_ph), (hx0_p, hx1_p, hy0_p, hy1_p) in floor_holes.items():
        if (gx_ph, gy_ph) in path_set:
            # Place 1-2 traffic cones near the corners of the floor hole (keeping camera centerline clear!)
            cx_ph, cy_ph = gx_ph * CELL, gy_ph * CELL
            # Outer side of pit (away from cell center)
            cone_x = hx1_p + 0.26 if (0.5 * (hx0_p + hx1_p) >= cx_ph) else (hx0_p - 0.26)
            cone_y = hy0_p - 0.26
            if abs(cone_x - cx_ph) <= (CELL * 0.5 - 0.35) and abs(cone_y - cy_ph) <= (CELL * 0.5 - 0.35):
                _build_traffic_cone(bm_prop_orange, bm_prop_white, cone_x, cone_y)
            cone_x2 = hx0_p - 0.22 if abs(hx0_p - cx_ph) > 0.72 else (hx1_p + 0.22)
            cone_y2 = hy1_p + 0.24
            if abs(cone_x2 - cx_ph) <= (CELL * 0.5 - 0.35) and abs(cone_y2 - cy_ph) <= (CELL * 0.5 - 0.35):
                _build_traffic_cone(bm_prop_orange, bm_prop_white, cone_x2, cone_y2)
            # Yellow caution barrier tape strung between two thin stanchion posts along the pit's far edge
            post_x_a = hx1_p + 0.14 if (0.5 * (hx0_p + hx1_p) >= cx_ph) else (hx0_p - 0.14)
            if abs(post_x_a - cx_ph) <= (CELL * 0.5 - 0.25):
                _add_box(bm_prop_metal, post_x_a, hy0_p - 0.08, Z_FLR + 0.45, 0.04, 0.04, 0.90)
                _add_box(bm_prop_metal, post_x_a, hy1_p + 0.08, Z_FLR + 0.45, 0.04, 0.04, 0.90)
                _add_box(bm_prop_yellow, post_x_a, 0.5 * (hy0_p + hy1_p), Z_FLR + 0.80, 0.015, (hy1_p - hy0_p) + 0.18, 0.075)
                _add_box(bm_prop_yellow, post_x_a, 0.5 * (hy0_p + hy1_p), Z_FLR + 0.46, 0.015, (hy1_p - hy0_p) + 0.18, 0.065)

# Wooden step-ladder placed near the first missing ceiling tile (if clear of center walkway)
if missing_tile_spots and br_mode in (0, 1):
    mt_x, mt_y = missing_tile_spots[0]
    _build_stepladder(bm_prop_wood, bm_prop_metal, mt_x + 0.35, mt_y + 0.35, br_rng.uniform(0.0, math.tau))

# Choose 2-4 sparse, eerie floor prop locations along the path & visible side rooms (never blocking camera or pits!)
prop_cands = []
for p_i_pr in range(1, len(path_cells) - 2):
    c_prev_p = path_cells[p_i_pr - 1]
    c_cur_p = path_cells[p_i_pr]
    fwd_dx = c_cur_p[0] - c_prev_p[0]
    fwd_dy = c_cur_p[1] - c_prev_p[1]
    # Perpendicular right vector along path cell
    r_dx, r_dy = float(fwd_dy), float(-fwd_dx)
    cx_p, cy_p = c_cur_p[0] * CELL, c_cur_p[1] * CELL
    # Avoid colliding with any floor pit on the same side
    hole_box = floor_holes.get(c_cur_p)
    side_try = br_rng.choice([-1.0, 1.0])
    for s_pick in (side_try, -side_try):
        px_pr = cx_p + r_dx * s_pick * 1.62 + fwd_dx * br_rng.uniform(-0.7, 0.7)
        py_pr = cy_p + r_dy * s_pick * 1.62 + fwd_dy * br_rng.uniform(-0.7, 0.7)
        if hole_box is not None:
            hx0, hx1, hy0, hy1 = hole_box
            if (hx0 - 0.55) <= px_pr <= (hx1 + 0.55) and (hy0 - 0.55) <= py_pr <= (hy1 + 0.55):
                continue
        prop_cands.append((p_i_pr, px_pr, py_pr, -float(fwd_dx), -float(fwd_dy)))
        break

br_rng.shuffle(prop_cands)
chosen_props = []
for cand in prop_cands:
    if any(abs(cand[0] - cp[0]) < 3 for cp in chosen_props):
        continue
    chosen_props.append(cand)
    if len(chosen_props) >= 4:
        break

def _can_noclip_prop(px_c, py_c):
    # Ensure a prop sunk below the floor never pokes through the ceiling of a lower pit room
    for (hx0_c, hx1_c, hy0_c, hy1_c) in floor_holes.values():
        if (hx0_c - 1.75) <= px_c <= (hx1_c + 1.75) and (hy0_c - 1.75) <= py_c <= (hy1_c + 1.75):
            return False
    return True

# Add 1 lone chair in a visible side room if available (and no pit there)
for sc_c, _, _ in side_cells:
    if sc_c not in floor_holes:
        sc_x = sc_c[0] * CELL + br_rng.uniform(-0.6, 0.6)
        sc_y = sc_c[1] * CELL + br_rng.uniform(-0.6, 0.6)
        sc_clip = _can_noclip_prop(sc_x, sc_y) and (br_rng.random() < 0.50)
        sc_sink = -br_rng.uniform(0.24, 0.46) if sc_clip else 0.0
        sc_p = br_rng.uniform(-0.34, 0.34) if sc_clip else 0.0
        sc_r = br_rng.uniform(-0.34, 0.34) if sc_clip else 0.0
        _build_lone_chair(bm_prop_wood, bm_prop_metal, sc_x, sc_y, br_rng.uniform(0.0, math.tau), sink_z=sc_sink, pitch_rad=sc_p, roll_rad=sc_r)
        break

for pr_i, (p_i_pr, px_pr, py_pr, face_nx, face_ny) in enumerate(chosen_props):
    # ~50% of floor props are eerily "no-clipped" partly below the carpet at a subtle glitch tilt
    is_noclipped = _can_noclip_prop(px_pr, py_pr) and (br_rng.random() < 0.50)
    prop_roll = (pr_i + clip_idx) % 7
    if br_mode == 2:
        # Poolrooms: lone white plastic poolside chair (some sunk into shallow tiled floor)
        c_sink = -br_rng.uniform(0.22, 0.42) if is_noclipped else 0.0
        c_p = br_rng.uniform(-0.28, 0.28) if is_noclipped else 0.0
        c_r = br_rng.uniform(-0.28, 0.28) if is_noclipped else 0.0
        _build_lone_chair(bm_prop_wood, bm_prop_metal, px_pr, py_pr, br_rng.uniform(0.0, math.tau), sink_z=c_sink, pitch_rad=c_p, roll_rad=c_r)
    elif prop_roll == 6:
        # Retro 1990s Cassette Boombox sitting alone on the carpet playing the music!
        bb_yaw = math.atan2(face_ny, face_nx) + math.pi * 0.5 + br_rng.uniform(-0.4, 0.4)
        _build_boombox(bm_prop_dark, bm_prop_metal, bm_prop_beacon, px_pr, py_pr, bb_yaw)
    elif prop_roll == 0:
        # Lone misplaced wooden/office chair (normal or half-swallowed by the carpet at an eerie angle)
        c_sink = -br_rng.uniform(0.24, 0.46) if is_noclipped else 0.0
        c_p = br_rng.uniform(-0.36, 0.36) if is_noclipped else 0.0
        c_r = br_rng.uniform(-0.36, 0.36) if is_noclipped else 0.0
        _build_lone_chair(bm_prop_wood, bm_prop_metal, px_pr, py_pr, br_rng.uniform(0.0, math.tau), sink_z=c_sink, pitch_rad=c_p, roll_rad=c_r)
    elif prop_roll == 1:
        # Tall standing metal Backrooms signpost facing the approaching camera (or no-clipped straight out of the carpet!)
        sg_sink = -br_rng.uniform(0.42, 0.72) if is_noclipped else 0.0
        sg_yaw = math.atan2(face_ny, face_nx) + math.pi * 0.5  # Local -Y points along (face_nx, face_ny)
        sg_pitch = br_rng.uniform(-0.20, 0.20) if is_noclipped else 0.0
        sg_roll = br_rng.uniform(-0.20, 0.20) if is_noclipped else 0.0
        sg_oz = Z_FLR + sg_sink
        if not is_noclipped:
            _add_rot_box(bm_prop_metal, px_pr, py_pr, sg_oz, 0.0, 0.0, 0.025, 0.42, 0.42, 0.05, sg_yaw, sg_pitch, sg_roll)
        _add_rot_box(bm_prop_metal, px_pr, py_pr, sg_oz, 0.0, 0.0, 0.88, 0.055, 0.055, 1.76, sg_yaw, sg_pitch, sg_roll)
        board_w, board_h, board_t = 0.58, 0.58, 0.035
        board_z = 1.62
        _add_rot_box(bm_prop_metal, px_pr, py_pr, sg_oz, 0.0, 0.0, board_z, board_w, board_t, board_h, sg_yaw, sg_pitch, sg_roll)
        if mat_sign_face is not None:
            rot_sg = mathutils.Euler((sg_pitch, sg_roll, sg_yaw), 'XYZ').to_matrix()
            anc_sg = mathutils.Vector((px_pr, py_pr, sg_oz))
            hw_s, hh_s = 0.27, 0.27
            fy_s = -(board_t * 0.5 + 0.006)
            bm_sg = bmesh.new()
            uv_s = bm_sg.loops.layers.uv.new("UVMap")
            s_vs = [
                bm_sg.verts.new(anc_sg + (rot_sg @ mathutils.Vector((-hw_s, fy_s, board_z - hh_s)))),
                bm_sg.verts.new(anc_sg + (rot_sg @ mathutils.Vector((hw_s, fy_s, board_z - hh_s)))),
                bm_sg.verts.new(anc_sg + (rot_sg @ mathutils.Vector((hw_s, fy_s, board_z + hh_s)))),
                bm_sg.verts.new(anc_sg + (rot_sg @ mathutils.Vector((-hw_s, fy_s, board_z + hh_s)))),
            ]
            f_sg = bm_sg.faces.new((s_vs[0], s_vs[1], s_vs[2], s_vs[3]))
            for lp_s, uv_pt_s in zip(f_sg.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
                lp_s[uv_s].uv = uv_pt_s
            m_sg = bpy.data.meshes.new("BackroomsSignPlaqueMesh_" + str(pr_i))
            bm_sg.to_mesh(m_sg)
            bm_sg.free()
            o_sg = bpy.data.objects.new("BackroomsSignPlaque_" + str(pr_i), m_sg)
            scene.collection.objects.link(o_sg)
            o_sg.data.materials.append(mat_sign_face)
    elif prop_roll == 2:
        # Bright yellow A-frame floor caution sign (normal or partially swallowed by the floor)
        af_sink = -br_rng.uniform(0.15, 0.28) if is_noclipped else 0.0
        af_p = br_rng.uniform(-0.24, 0.24) if is_noclipped else 0.0
        af_r = br_rng.uniform(-0.24, 0.24) if is_noclipped else 0.0
        _build_aframe_caution(bm_prop_yellow, bm_prop_metal, px_pr, py_pr, math.atan2(face_ny, face_nx) + br_rng.uniform(-0.35, 0.35), sink_z=af_sink, pitch_rad=af_p, roll_rad=af_r)
    elif prop_roll == 3:
        # 1990s Steel Filing Cabinet with one drawer half-open (normal or half-sunk)
        fc_sink = -br_rng.uniform(0.28, 0.55) if is_noclipped else 0.0
        fc_yaw = math.atan2(face_ny, face_nx) + math.pi * 0.5 + br_rng.uniform(-0.35, 0.35)
        _build_filing_cabinet(bm_prop_metal, bm_prop_white, px_pr, py_pr, fc_yaw, sink_z=fc_sink, pitch_rad=(br_rng.uniform(-0.18, 0.18) if is_noclipped else 0.0))
    elif prop_roll == 4:
        # Corrugated Cardboard Moving Box (normal or no-clipped halfway into the carpet)
        bx_sink = -br_rng.uniform(0.12, 0.24) if is_noclipped else 0.0
        _build_cardboard_box(bm_prop_box, px_pr, py_pr, br_rng.uniform(0.0, math.tau), sink_z=bx_sink, pitch_rad=(br_rng.uniform(-0.26, 0.26) if is_noclipped else 0.0), roll_rad=(br_rng.uniform(-0.26, 0.26) if is_noclipped else 0.0))
    else:
        # 1990s Beige Office Desk (normal or eerily sunk/tilted into the carpet)
        dk_sink = -br_rng.uniform(0.24, 0.44) if is_noclipped else 0.0
        dk_yaw = math.atan2(face_ny, face_nx) + br_rng.uniform(-0.45, 0.45)
        _build_office_desk(bm_prop_wood, bm_prop_metal, px_pr, py_pr, dk_yaw, sink_z=dk_sink, pitch_rad=(br_rng.uniform(-0.20, 0.20) if is_noclipped else 0.0), roll_rad=(br_rng.uniform(-0.20, 0.20) if is_noclipped else 0.0))

# -------------------------------------------------------------------------
# 4d. Architectural Details: Red EXIT Signs, Ajar/Raised Wooden Doors,
#     Stairs to Nowhere, Poolrooms Ladders, BPM Analog Clock & Async Warning Beacon
# -------------------------------------------------------------------------
# 1. Glowing Red Overhead EXIT Signs above 1-2 path doorways (prioritizing dark unlit room entrances!)
if br_mode != 2 and doorway_headers and br_exit_plate_path:
    mat_exit_face, ex_nt = _br_new_mat("BackroomsExitSignMat")
    ex_tex = ex_nt.nodes.new("ShaderNodeTexImage")
    ex_tex.extension = 'CLIP'
    try:
        ex_tex.image = bpy.data.images.load(br_exit_plate_path, check_existing=True)
    except Exception:
        ex_tex.image = None
    ex_em = ex_nt.nodes.new("ShaderNodeEmission")
    ex_em.inputs["Strength"].default_value = 5.5
    ex_nt.links.new(ex_tex.outputs["Color"], ex_em.inputs["Color"])
    _br_attach_surface(mat_exit_face, ex_em.outputs["Emission"], wire_color=(1.0, 0.18, 0.12, 1.0))

    sorted_dh = sorted(doorway_headers, key=lambda d: (0 if d[5] else 1, d[0]))
    placed_exits = []
    for dh in sorted_dh:
        if any(abs(dh[0] - pe[0]) < 3 for pe in placed_exits):
            continue
        placed_exits.append(dh)
        if len(placed_exits) >= 2:
            break

    for ex_i, (_, dmx, dmy, dnx, dny, _) in enumerate(placed_exits):
        ex_z = Z_CEIL - 0.55
        is_ns_ex = (abs(dnx) > 0.5)
        _add_box(bm_prop_white, dmx, dmy, ex_z, 0.09 if is_ns_ex else 0.48, 0.48 if is_ns_ex else 0.09, 0.20)
        # Mounting stem up to doorway lintel
        _add_box(bm_prop_metal, dmx, dmy, Z_CEIL - 0.43, 0.04, 0.04, 0.08)
        # Glowing EXIT face quad facing approaching camera (dnx, dny)
        rx_e, ry_e = float(-dny), float(dnx)
        fx_e = dmx + dnx * 0.052
        fy_e = dmy + dny * 0.052
        bm_ef = bmesh.new()
        uv_ef = bm_ef.loops.layers.uv.new("UVMap")
        evs = [
            bm_ef.verts.new((fx_e - rx_e * 0.22, fy_e - ry_e * 0.22, ex_z - 0.085)),
            bm_ef.verts.new((fx_e + rx_e * 0.22, fy_e + ry_e * 0.22, ex_z - 0.085)),
            bm_ef.verts.new((fx_e + rx_e * 0.22, fy_e + ry_e * 0.22, ex_z + 0.085)),
            bm_ef.verts.new((fx_e - rx_e * 0.22, fy_e - ry_e * 0.22, ex_z + 0.085)),
        ]
        fef = bm_ef.faces.new((evs[0], evs[1], evs[2], evs[3]))
        for lpe, uve in zip(fef.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            lpe[uv_ef].uv = uve
        m_ef = bpy.data.meshes.new("BackroomsExitFaceMesh_" + str(ex_i))
        bm_ef.to_mesh(m_ef)
        bm_ef.free()
        o_ef = bpy.data.objects.new("BackroomsExitFace_" + str(ex_i), m_ef)
        scene.collection.objects.link(o_ef)
        o_ef.data.materials.append(mat_exit_face)

        # Subtle red EXIT glow casting onto doorway frame
        ex_lt = bpy.data.lights.new("ExitGlow_" + str(ex_i), type='POINT')
        ex_lt.energy = 12.0
        ex_lt.color = (1.0, 0.14, 0.08)
        ex_lt.use_custom_distance = True
        ex_lt.cutoff_distance = 4.2
        if hasattr(ex_lt, "use_shadow"):
            ex_lt.use_shadow = False
        ex_lt_obj = bpy.data.objects.new(ex_lt.name, ex_lt)
        scene.collection.objects.link(ex_lt_obj)
        ex_lt_obj.location = (dmx + dnx * 0.30, dmy + dny * 0.30, ex_z - 0.04)

# Gather unused solid corridor walls for Wooden Doors, BPM Wall Clock, Async Beacons & Poolrooms Ladders
used_wall_keys = set()
if br_mode != 2 and path_wall_slots:
    for sl_u in chosen_slots:
        used_wall_keys.add((round(sl_u[2], 2), round(sl_u[3], 2)))
unused_wall_slots = [s for s in path_wall_slots if (round(s[2], 2), round(s[3], 2)) not in used_wall_keys]
br_rng.shuffle(unused_wall_slots)

# 2. Wooden Office Doors (closed, cracked ajar into darkness, or impossibly raised 0.65m off the floor!)
if br_mode != 2 and unused_wall_slots:
    door_slots = []
    for ds in unused_wall_slots:
        if any(abs(ds[1] - pd[1]) < 3 for pd in door_slots):
            continue
        door_slots.append(ds)
        if len(door_slots) >= 2:
            break
    for d_i, (_, _, dmx, dmy, dnx, dny, _) in enumerate(door_slots):
        used_wall_keys.add((round(dmx, 2), round(dmy, 2)))
        door_variant = (d_i + clip_idx) % 3  # 0: ajar into dark void, 1: closed, 2: impossibly raised off floor!
        d_base_z = (Z_FLR + 0.64) if door_variant == 2 else Z_FLR
        d_w, d_h = 0.94, 2.08
        d_yaw = math.atan2(dny, dnx) + math.pi * 0.5  # Local -Y faces into room along (dnx, dny)
        wf_x = dmx + dnx * (WALL_T * 0.5 + 0.025)
        wf_y = dmy + dny * (WALL_T * 0.5 + 0.025)
        # Outer wood doorframe + pitch-black void backing inside frame
        _add_rot_box(bm_prop_dark, wf_x, wf_y, d_base_z, 0.0, 0.015, d_h * 0.5, d_w, 0.02, d_h, d_yaw)
        _add_rot_box(bm_prop_wood, wf_x, wf_y, d_base_z, -d_w * 0.5 - 0.035, 0.0, d_h * 0.5, 0.07, 0.08, d_h + 0.07, d_yaw)
        _add_rot_box(bm_prop_wood, wf_x, wf_y, d_base_z, d_w * 0.5 + 0.035, 0.0, d_h * 0.5, 0.07, 0.08, d_h + 0.07, d_yaw)
        _add_rot_box(bm_prop_wood, wf_x, wf_y, d_base_z, 0.0, 0.0, d_h + 0.035, d_w + 0.14, 0.08, 0.07, d_yaw)
        # Door leaf (pivoted open ~24 deg on hinge if ajar!)
        open_ang = 0.42 if door_variant == 0 else 0.0
        # Anchor at left hinge edge (-d_w/2 in local X)
        rx_d, ry_d = float(-dny), float(dnx)
        hinge_x = wf_x - rx_d * (d_w * 0.5)
        hinge_y = wf_y - ry_d * (d_w * 0.5)
        leaf_yaw = d_yaw - open_ang
        _add_rot_box(bm_prop_wood, hinge_x, hinge_y, d_base_z, d_w * 0.5, -0.02, d_h * 0.5, d_w, 0.045, d_h, leaf_yaw)
        # Brass doorknob on the room-facing side
        _add_rot_box(bm_prop_brass, hinge_x, hinge_y, d_base_z, d_w - 0.11, -0.065, 0.98, 0.055, 0.065, 0.055, leaf_yaw)

# 3. Institutional Round Analog Wall Clock (with BPM-synced ticking red second hand!)
clock_sec_hand = None
clock_min_hand = None
clock_hr_hand = None
clock_base_ang = 0.0
rem_walls = [s for s in unused_wall_slots if (round(s[2], 2), round(s[3], 2)) not in used_wall_keys]
if br_mode != 2 and rem_walls and br_clock_face_path:
    _, _, cmx, cmy, cnx, cny, _ = rem_walls[0]
    used_wall_keys.add((round(cmx, 2), round(cmy, 2)))
    clk_z = 2.26
    clk_x = cmx + cnx * (WALL_T * 0.5 + 0.035)
    clk_y = cmy + cny * (WALL_T * 0.5 + 0.035)
    clk_yaw = math.atan2(cny, cnx) + math.pi * 0.5  # Local -Y faces outward into room

    # Cylindrical dark casing backing + crisp RGBA clock dial quad
    _add_rot_box(bm_prop_metal, cmx + cnx * (WALL_T * 0.5 + 0.015), cmy + cny * (WALL_T * 0.5 + 0.015), clk_z, 0.0, 0.0, 0.0, 0.34, 0.035, 0.34, clk_yaw)
    mat_clk, clk_nt = _br_new_mat("BackroomsClockFaceMat")
    clk_tex = clk_nt.nodes.new("ShaderNodeTexImage")
    clk_tex.extension = 'CLIP'
    try:
        clk_tex.image = bpy.data.images.load(br_clock_face_path, check_existing=True)
    except Exception:
        clk_tex.image = None
    clk_bsdf = clk_nt.nodes.new("ShaderNodeBsdfPrincipled")
    clk_bsdf.inputs["Roughness"].default_value = 0.32
    clk_nt.links.new(clk_tex.outputs["Color"], clk_bsdf.inputs["Base Color"])
    clk_nt.links.new(clk_tex.outputs["Alpha"], clk_bsdf.inputs["Alpha"])
    if hasattr(mat_clk, "blend_method"):
        try:
            mat_clk.blend_method = 'BLEND'
        except Exception:
            pass
    _br_set_bsdf_emission(clk_nt, clk_bsdf, clk_tex.outputs["Color"], 0.08)
    _br_attach_surface(mat_clk, clk_bsdf.outputs["BSDF"], wire_color=(1.0, 0.96, 0.80, 1.0))
    _make_uv_wall_quad("BackroomsWallClockDial", clk_x, clk_y, clk_z, cnx, cny, 0.42, 0.42, mat_clk, tilt_rad=0.0)

    # Parent pivot at clock dial center with animated 3D hour, minute & red second hands
    clk_pivot = bpy.data.objects.new("BackroomsClockPivot", None)
    scene.collection.objects.link(clk_pivot)
    clk_pivot.location = (clk_x + cnx * 0.012, clk_y + cny * 0.012, clk_z)
    clk_pivot.rotation_euler = (0.0, 0.0, clk_yaw)

    def _make_clock_hand(h_name, length, width, y_off, mat_h):
        bm_h = bmesh.new()
        _add_box(bm_h, 0.0, y_off, length * 0.42, width, 0.008, length)
        m_h = bpy.data.meshes.new(h_name + "Mesh")
        bm_h.to_mesh(m_h)
        bm_h.free()
        o_h = bpy.data.objects.new(h_name, m_h)
        scene.collection.objects.link(o_h)
        o_h.parent = clk_pivot
        o_h.data.materials.append(mat_h)
        return o_h

    clock_hr_hand = _make_clock_hand("ClockHourHand", 0.105, 0.016, -0.004, br_entity_mat)
    clock_min_hand = _make_clock_hand("ClockMinHand", 0.145, 0.012, -0.008, br_entity_mat)
    clock_sec_hand = _make_clock_hand("ClockSecHand", 0.155, 0.007, -0.012, mat_cone_orange)
    clock_base_ang = br_rng.uniform(0.0, math.tau)
    clock_hr_hand.rotation_euler = (0.0, clock_base_ang * 0.3, 0.0)
    clock_min_hand.rotation_euler = (0.0, clock_base_ang, 0.0)

# 4. Stairs to Nowhere: 4 carpeted steps in 1 visible side room leading straight into a blank yellow wall!
if br_mode in (0, 1) and side_cells:
    for sc_st, host_st, _ in side_cells:
        if sc_st in floor_holes:
            continue
        sx_st, sy_st = sc_st[0] * CELL, sc_st[1] * CELL
        dx_st, dy_st = sc_st[0] - host_st[0], sc_st[1] - host_st[1]
        # Build 4 carpeted steps climbing away from the host doorway straight into the back wall
        st_yaw = math.atan2(dy_st, dx_st) - math.pi * 0.5
        bm_stairs = bmesh.new()
        for step_k in range(4):
            sh = 0.22 * (step_k + 1)
            sd = 0.36
            sy_loc = 0.65 + step_k * sd
            _add_rot_box(bm_stairs, sx_st, sy_st, Z_FLR, 0.0, sy_loc, sh * 0.5, 1.75, sd + 0.02, sh, st_yaw)
        _finalize_bmesh(bm_stairs, "BackroomsStairsToNowhere", br_floor_mat)
        break

# 5. Poolrooms Details (Mode 2): Chrome Swimming-Pool Ladders & Submerged Tiled Perimeter Ledges
if br_mode == 2 and path_wall_slots:
    pool_ladder_slots = []
    for ps in path_wall_slots:
        if any(abs(ps[1] - pl[1]) < 3 for pl in pool_ladder_slots):
            continue
        pool_ladder_slots.append(ps)
        if len(pool_ladder_slots) >= 3:
            break
    for _, _, pmx, pmy, pnx, pny, _ in pool_ladder_slots:
        pl_yaw = math.atan2(pny, pnx) + math.pi * 0.5  # Local -Y faces into pool along (pnx, pny)
        lx_p = pmx + pnx * (WALL_T * 0.5 + 0.14)
        ly_p = pmy + pny * (WALL_T * 0.5 + 0.14)
        # Twin vertical stainless steel handrails curving back into the tiled wall + 4 rungs
        for rx_l in (-0.24, 0.24):
            _add_rot_box(bm_prop_metal, lx_p, ly_p, Z_FLR, rx_l, 0.0, 0.85, 0.036, 0.036, 1.70, pl_yaw)
            _add_rot_box(bm_prop_metal, lx_p, ly_p, Z_FLR, rx_l, 0.08, 1.68, 0.036, 0.20, 0.036, pl_yaw)
            _add_rot_box(bm_prop_metal, lx_p, ly_p, Z_FLR, rx_l, 0.08, 0.28, 0.036, 0.18, 0.036, pl_yaw)
        for rk in range(4):
            _add_rot_box(bm_prop_metal, lx_p, ly_p, Z_FLR, 0.0, 0.0, 0.25 + rk * 0.30, 0.48, 0.042, 0.028, pl_yaw)
        # Submerged tiled perimeter step ledge beside the ladder
        _add_rot_box(bm_prop_white, pmx + pnx * (WALL_T * 0.5 + 0.26), pmy + pny * (WALL_T * 0.5 + 0.26), Z_FLR, 0.0, 0.0, 0.12, 2.2, 0.52, 0.24, pl_yaw)

# 6. Async Rotating Amber Warning Beacon (Mode 3): sweeping amber spotlight synced to BPM/2!
async_beacons = []
if br_mode == 3 and rem_walls:
    b_candidates = [s for s in rem_walls if (round(s[2], 2), round(s[3], 2)) not in used_wall_keys]
    for bi, (_, _, bmx, bmy, bnx, bny, _) in enumerate(b_candidates[:2]):
        bx = bmx + bnx * (WALL_T * 0.5 + 0.14)
        by = bmy + bny * (WALL_T * 0.5 + 0.14)
        bz = 2.42
        _add_box(bm_prop_metal, bmx + bnx * (WALL_T * 0.5 + 0.04), bmy + bny * (WALL_T * 0.5 + 0.04), bz, 0.12, 0.12, 0.16)
        _add_box(bm_prop_beacon, bx, by, bz + 0.06, 0.11, 0.11, 0.14)
        sp_d = bpy.data.lights.new("AsyncBeaconSpot_" + str(bi), type='SPOT')
        sp_d.energy = 155.0
        sp_d.color = (1.0, 0.56, 0.05)
        sp_d.spot_size = math.radians(72.0)
        sp_d.spot_blend = 0.45
        sp_d.use_custom_distance = True
        sp_d.cutoff_distance = 12.0
        if hasattr(sp_d, "use_shadow"):
            sp_d.use_shadow = False
        sp_o = bpy.data.objects.new(sp_d.name, sp_d)
        scene.collection.objects.link(sp_o)
        sp_o.location = (bx + bnx * 0.10, by + bny * 0.10, bz + 0.04)
        async_beacons.append((sp_o, bi))

# 7. Wall-Mounted Red Fire Alarm Pull-Boxes on 1-2 unused corridor walls
if br_mode != 2 and rem_walls:
    fa_cands = [s for s in rem_walls if (round(s[2], 2), round(s[3], 2)) not in used_wall_keys]
    for _, _, fmx, fmy, fnx, fny, _ in fa_cands[:2]:
        fa_yaw = math.atan2(fny, fnx) + math.pi * 0.5
        fax = fmx + fnx * (WALL_T * 0.5 + 0.03)
        fay = fmy + fny * (WALL_T * 0.5 + 0.03)
        _add_rot_box(bm_prop_red, fax, fay, Z_FLR + 1.32, 0.0, 0.0, 0.0, 0.13, 0.06, 0.19, fa_yaw)
        _add_rot_box(bm_prop_white, fax, fay, Z_FLR + 1.30, 0.0, -0.035, 0.0, 0.075, 0.02, 0.055, fa_yaw)

_finalize_bmesh(bm_prop_wood, "BackroomsPropChairsWood", mat_chair_wood)
_finalize_bmesh(bm_prop_metal, "BackroomsPropMetal", mat_prop_metal)
_finalize_bmesh(bm_prop_yellow, "BackroomsPropCautionSigns", mat_caution_yellow)
_finalize_bmesh(bm_prop_orange, "BackroomsPropConesOrange", mat_cone_orange)
_finalize_bmesh(bm_prop_white, "BackroomsPropWhiteAccent", mat_cone_white)
_finalize_bmesh(bm_prop_box, "BackroomsPropCardboard", mat_cardboard)
_finalize_bmesh(bm_prop_brass, "BackroomsPropBrass", mat_brass)
_finalize_bmesh(bm_prop_dark, "BackroomsPropDoorVoid", br_entity_mat)
_finalize_bmesh(bm_prop_beacon, "BackroomsPropBeaconDome", mat_beacon_amber)
_finalize_bmesh(bm_prop_red, "BackroomsPropFireAlarms", mat_fire_red)

# -------------------------------------------------------------------------
# 5. Rare, Distant Matte-Black Corner Silhouette ("Bacteria" Glimpse)
# -------------------------------------------------------------------------
entity_anim = None
if br_mode != 2 and side_cells and br_rng.random() < 0.65:
    # Pick a side room visible near 35%-70% of camera travel
    lo_idx = max(2, int(len(path_cells) * 0.28))
    hi_idx = max(lo_idx + 1, int(len(path_cells) * 0.62))
    cand_sides = [sc for sc in side_cells if lo_idx <= sc[2] <= hi_idx]
    if cand_sides:
        ent_cell, host_cell, _ = br_rng.choice(cand_sides)
        ex_c = ent_cell[0] * CELL
        ey_c = ent_cell[1] * CELL
        hx_c = host_cell[0] * CELL
        hy_c = host_cell[1] * CELL
        # Vector from host path cell into side room, plus perpendicular slip-away direction
        dx_e = ex_c - hx_c
        dy_e = ey_c - hy_c
        d_len = max(1e-4, math.hypot(dx_e, dy_e))
        ux_e, uy_e = dx_e / d_len, dy_e / d_len
        # Place slightly inside the side room so it is framed cleanly through the doorway
        ent_x = hx_c + ux_e * (CELL * 0.88)
        ent_y = hy_c + uy_e * (CELL * 0.88)
        # Slip direction perpendicular to sightline (ducking behind the doorway jamb wall)
        slip_sgn = br_rng.choice([-1.0, 1.0])
        slip_x = -uy_e * slip_sgn * 1.95
        slip_y = ux_e * slip_sgn * 1.95

        bm_ent = bmesh.new()
        # Tall slender matte-black organic humanoid silhouette (~2.45m tall, no wireframe, no red)
        _add_box(bm_ent, 0.0, 0.0, 1.48, 0.18, 0.14, 0.92)       # Gaunt torso
        _add_box(bm_ent, 0.02, 0.0, 2.14, 0.16, 0.18, 0.34)      # Crooked narrow head
        _add_box(bm_ent, -0.10, 0.0, 0.56, 0.065, 0.065, 1.12)   # Left stilt leg
        _add_box(bm_ent, 0.10, 0.02, 0.56, 0.065, 0.065, 1.12)   # Right stilt leg
        _add_box(bm_ent, -0.24, 0.02, 1.32, 0.055, 0.055, 1.18)  # Elongated left arm
        _add_box(bm_ent, 0.26, -0.02, 1.28, 0.055, 0.055, 1.24)  # Elongated right arm
        _add_box(bm_ent, -0.16, 0.0, 1.90, 0.28, 0.07, 0.07)     # Asymmetric upper shoulder
        _add_box(bm_ent, 0.18, 0.0, 1.88, 0.30, 0.07, 0.07)
        ent_obj = _finalize_bmesh(bm_ent, "BackroomsDistantEntity", br_entity_mat)
        if ent_obj:
            ent_obj.location = (ent_x, ent_y, Z_FLR)
            entity_anim = (ent_obj, ent_x, ent_y, slip_x, slip_y)

# -------------------------------------------------------------------------
# 6. Smooth C1 Quadratic Bezier Midpoint Spline Through Rooms & 90° Turns
# -------------------------------------------------------------------------
spline_pts = []
p0_c = (path_cells[0][0] * CELL, path_cells[0][1] * CELL)
p1_m = (0.5 * (path_cells[0][0] + path_cells[1][0]) * CELL, 0.5 * (path_cells[0][1] + path_cells[1][1]) * CELL)
for sub_i in range(12):
    t = sub_i / 12.0
    spline_pts.append((p0_c[0] + (p1_m[0] - p0_c[0]) * t, p0_c[1] + (p1_m[1] - p0_c[1]) * t))

for k_s in range(1, len(path_cells) - 1):
    c_prev = (path_cells[k_s - 1][0] * CELL, path_cells[k_s - 1][1] * CELL)
    c_curr = (path_cells[k_s][0] * CELL, path_cells[k_s][1] * CELL)
    c_next = (path_cells[k_s + 1][0] * CELL, path_cells[k_s + 1][1] * CELL)
    m_in = (0.5 * (c_prev[0] + c_curr[0]), 0.5 * (c_prev[1] + c_curr[1]))
    m_out = (0.5 * (c_curr[0] + c_next[0]), 0.5 * (c_curr[1] + c_next[1]))
    sub_n = 16
    for sub_i in range(sub_n):
        t = sub_i / float(sub_n)
        omt = 1.0 - t
        bx = omt * omt * m_in[0] + 2.0 * omt * t * c_curr[0] + t * t * m_out[0]
        by = omt * omt * m_in[1] + 2.0 * omt * t * c_curr[1] + t * t * m_out[1]
        spline_pts.append((bx, by))

p_last = (path_cells[-1][0] * CELL, path_cells[-1][1] * CELL)
spline_pts.append(p_last)

# Arc-length lookup table for constant real-time physical velocity
arc_s = [0.0]
for i_s in range(1, len(spline_pts)):
    ds = math.hypot(spline_pts[i_s][0] - spline_pts[i_s - 1][0], spline_pts[i_s][1] - spline_pts[i_s - 1][1])
    arc_s.append(arc_s[-1] + ds)
max_arc_s = arc_s[-1]

def _sample_spline(s_dist):
    s_clamped = max(0.0, min(max_arc_s - 0.01, s_dist))
    lo, hi = 0, len(arc_s) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if arc_s[mid] <= s_clamped:
            lo = mid
        else:
            hi = mid
    seg_len = max(1e-6, arc_s[hi] - arc_s[lo])
    u = (s_clamped - arc_s[lo]) / seg_len
    x = spline_pts[lo][0] + (spline_pts[hi][0] - spline_pts[lo][0]) * u
    y = spline_pts[lo][1] + (spline_pts[hi][1] - spline_pts[lo][1]) * u
    tx = (spline_pts[hi][0] - spline_pts[lo][0]) / seg_len
    ty = (spline_pts[hi][1] - spline_pts[lo][1]) / seg_len
    return x, y, tx, ty

# -------------------------------------------------------------------------
# 7. Brisk Handheld Camcorder Animation:
#    - BPM-Synced Stride & Beat-Synced Flicker
#    - Periodic Junction Look-Arounds (Left/Right Scans & Nervous Over-the-Shoulder Backwards Checks)
#    - Final Segment Ending: Caught by Entity & Camera Drops Sideways onto the Floor!
# -------------------------------------------------------------------------
# Lock footstep cadence to track BPM (calm, natural brisk-walk cadence — never bouncy running)
bpm_beat_hz = max(0.8, br_bpm / 60.0)
if br_mode == 1:
    stride_hz = bpm_beat_hz * 0.5 if bpm_beat_hz > 2.0 else bpm_beat_hz
    stride_hz = max(1.45, min(1.90, stride_hz))
elif br_mode == 2:
    stride_hz = bpm_beat_hz * 0.5 if bpm_beat_hz > 1.7 else bpm_beat_hz
    stride_hz = max(1.15, min(1.55, stride_hz))
else:
    stride_hz = bpm_beat_hz * 0.5 if bpm_beat_hz > 1.9 else bpm_beat_hz
    stride_hz = max(1.25, min(1.75, stride_hz))

bob_amp = 0.044 if br_mode == 1 else (0.028 if br_mode == 2 else 0.036)
sway_amp = 0.062 if br_mode == 1 else (0.042 if br_mode == 2 else 0.052)
look_dist = 5.4 if br_mode == 1 else 4.8
start_offset = 1.5
safe_travel = min(travel_dist, max(1.0, max_arc_s - start_offset - look_dist - 6.0))

# Schedule sparse, opening-aware junction look-arounds (~half as often as before):
# Only peeks left or right when an actual open doorway/corridor exists on that exact side
# (never staring into a blank wall!), plus rare over-the-shoulder checks straight down the corridor behind.
drop_dur = 3.0 if is_final_drop else 0.0
t_drop_start = max(1.0, clip_dur_sec - drop_dur) if is_final_drop else (clip_dur_sec + 99.0)
active_walk_dur = t_drop_start if is_final_drop else clip_dur_sec

def _signed_angle_2d(ax, ay, bx, by):
    la = max(1e-6, math.hypot(ax, ay))
    lb = max(1e-6, math.hypot(bx, by))
    ax, ay = ax / la, ay / la
    bx, by = bx / lb, by / lb
    return math.atan2(ax * by - ay * bx, ax * bx + ay * by)

def _closest_spline_s(wx, wy):
    best_i = 0
    best_d2 = 1e18
    for i_sp, (sx, sy) in enumerate(spline_pts):
        d2 = (sx - wx) ** 2 + (sy - wy) ** 2
        if d2 < best_d2:
            best_d2 = d2
            best_i = i_sp
    return arc_s[best_i]

junction_times = []  # (t_center, dur_ev, pat, ang_a, ang_b, s_j)
max_junction_looks = 2 if active_walk_dur >= 20.0 else 1
min_junction_gap = 9.0

# Collect all genuine opening candidates first, prioritizing real side openings over backwards glances
side_open_cands = []
back_open_cands = []
for p_j in range(2, len(path_cells) - 2):
    c_p, c_c, c_n = path_cells[p_j - 1], path_cells[p_j], path_cells[p_j + 1]
    in_dx, in_dy = c_c[0] - c_p[0], c_c[1] - c_p[1]
    c_left = (c_c[0] - in_dy, c_c[1] + in_dx)
    c_right = (c_c[0] + in_dy, c_c[1] - in_dx)
    c_straight = (c_c[0] + in_dx, c_c[1] + in_dy)
    c_back = c_p

    # True openings distinct from the next path cell we already look toward (left, right, or straight-ahead branch at a turn)
    has_left_open = (c_left in open_cells) and (c_left != c_n)
    has_right_open = (c_right in open_cells) and (c_right != c_n)
    has_straight_branch = (c_straight in open_cells) and (c_straight != c_n)
    is_turn_j = ((c_c[0] - c_p[0]) != (c_n[0] - c_c[0])) or ((c_c[1] - c_p[1]) != (c_n[1] - c_c[1]))

    s_j = _closest_spline_s(c_c[0] * CELL, c_c[1] * CELL)
    if not (start_offset + 1.5 <= s_j <= start_offset + safe_travel * 0.88):
        continue
    t_j = ((s_j - start_offset) / max(1.0, safe_travel)) * active_walk_dur
    if not (2.0 <= t_j <= (active_walk_dur - 2.0)):
        continue

    jx, jy, _, _ = _sample_spline(s_j)
    jlx, jly, _, _ = _sample_spline(s_j + look_dist)
    fwd_x, fwd_y = jlx - jx, jly - jy

    open_branch_angles = []
    if has_left_open:
        open_branch_angles.append(_signed_angle_2d(fwd_x, fwd_y, c_left[0] * CELL - jx, c_left[1] * CELL - jy))
    if has_right_open:
        open_branch_angles.append(_signed_angle_2d(fwd_x, fwd_y, c_right[0] * CELL - jx, c_right[1] * CELL - jy))
    if has_straight_branch:
        open_branch_angles.append(_signed_angle_2d(fwd_x, fwd_y, c_straight[0] * CELL - jx, c_straight[1] * CELL - jy))
    # Only include branch angles that are noticeably off our current forward sightline (>= 28 deg)
    open_branch_angles = [a for a in open_branch_angles if abs(a) >= math.radians(28.0)]

    if len(open_branch_angles) >= 2:
        first_a, second_a = open_branch_angles[0], open_branch_angles[1]
        if br_rng.random() < 0.5:
            first_a, second_a = second_a, first_a
        side_open_cands.append((t_j, 2.5, "left_right", first_a, second_a, s_j))
    elif len(open_branch_angles) == 1:
        side_open_cands.append((t_j, 1.9, "side_peek", open_branch_angles[0], 0.0, s_j))
    elif is_turn_j and (c_back in open_cells):
        ang_b = _signed_angle_2d(fwd_x, fwd_y, c_back[0] * CELL - jx, c_back[1] * CELL - jy)
        back_clamped = max(-math.radians(162.0), min(math.radians(162.0), ang_b))
        back_open_cands.append((t_j, 2.1, "look_back", back_clamped, 0.0, s_j))

# Pick ~1 genuine opening look-around per normal clip (up to 2 on >=20s clips), ~half as often as before
if br_rng.random() < 0.80:
    pool_j = list(side_open_cands)
    if not pool_j or (len(pool_j) < max_junction_looks and br_rng.random() < 0.35):
        pool_j.extend(back_open_cands)
    br_rng.shuffle(pool_j)
    # Prioritize side openings before backwards glances
    pool_j.sort(key=lambda item: 0 if item[2] != "look_back" else 1)
    for cand_j in pool_j:
        if all(abs(cand_j[0] - ex[0]) >= min_junction_gap for ex in junction_times):
            junction_times.append(cand_j)
            if len(junction_times) >= max_junction_looks:
                break
    junction_times.sort(key=lambda item: item[0])

def _junction_look_state(t_now):
    # Returns (extra_yaw_rad, speed_multiplier) during a junction hesitation/look-around
    for t_c, d_ev, pat, ang_a, ang_b, _ in junction_times:
        half_d = d_ev * 0.5
        if (t_c - half_d) <= t_now <= (t_c + half_d):
            u = (t_now - (t_c - half_d)) / max(1e-4, d_ev)  # 0..1 across event
            # Smooth walking slowdown at center of junction while looking into the opening
            bell = math.sin(u * math.pi)
            vel_m = 1.0 - 0.78 * (bell * bell)
            if pat == "left_right":
                # First half peaks smoothly into opening A (ang_a), second half into opening B (ang_b)
                if u < 0.5:
                    s_h = math.sin((u * 2.0) * math.pi)
                    yaw_r = ang_a * (s_h * s_h)
                else:
                    s_h = math.sin(((u - 0.5) * 2.0) * math.pi)
                    yaw_r = ang_b * (s_h * s_h)
            else:
                # Smoothly peek into the exact side opening or straight back down the corridor behind
                s_p = math.sin(u * math.pi)
                yaw_r = ang_a * (s_p * s_p)
            return yaw_r, vel_m
    return 0.0, 1.0

# Precompute smooth arc-length distance per frame (pausing gently at junctions & stopping on final drop!)
fps_f = float(max(1, scene.render.fps))
raw_prog = [0.0]
for f_i in range(2, total_f + 1):
    t_i = (f_i - 1) / fps_f
    if is_final_drop and t_i >= t_drop_start:
        v_m = 0.0
    else:
        _, v_m = _junction_look_state(t_i)
    raw_prog.append(raw_prog[-1] + v_m / fps_f)
max_prog = max(1e-4, raw_prog[-1])
dist_per_frame = [start_offset + (p / max_prog) * safe_travel for p in raw_prog]

# Snap each junction look-around center time to the EXACT frame where camera reaches cell center s_j!
if junction_times:
    snapped_jt = []
    for _, d_ev, pat, ang_a, ang_b, s_j in junction_times:
        best_fi = min(range(len(dist_per_frame)), key=lambda idx_f: abs(dist_per_frame[idx_f] - s_j))
        t_exact = best_fi / fps_f
        if 1.4 <= t_exact <= (active_walk_dur - 1.4):
            snapped_jt.append((t_exact, d_ev, pat, ang_a, ang_b, s_j))
    junction_times = snapped_jt

# Spawn Final Ambush Silhouette Entity for the very end of the video (tau_end >= 0.985)
final_entity_obj = None
drop_s = dist_per_frame[-1]
drop_px, drop_py, drop_tx, drop_ty = _sample_spline(drop_s)
drop_rx, drop_ry = drop_ty, -drop_tx
drop_roll_sgn = br_rng.choice([-1.0, 1.0])

# Aim fallen camera along the guaranteed-clear immediate spline corridor (no cutting across 90-deg corner jambs!)
_fwd_pt = _sample_spline(min(max_arc_s - 0.1, drop_s + 3.4))
_bwd_pt = _sample_spline(max(0.1, drop_s - 3.4))
_fwd_vx, _fwd_vy = _fwd_pt[0] - drop_px, _fwd_pt[1] - drop_py
_bwd_vx, _bwd_vy = _bwd_pt[0] - drop_px, _bwd_pt[1] - drop_py
_fwd_len = max(1e-4, math.hypot(_fwd_vx, _fwd_vy))
_bwd_len = max(1e-4, math.hypot(_bwd_vx, _bwd_vy))
_fwd_align = (_fwd_vx * drop_tx + _fwd_vy * drop_ty) / _fwd_len
_bwd_align = (_bwd_vx * (-drop_tx) + _bwd_vy * (-drop_ty)) / _bwd_len
if _fwd_len >= 2.5 and _fwd_align >= _bwd_align:
    rest_dx, rest_dy = _fwd_vx / _fwd_len, _fwd_vy / _fwd_len
else:
    rest_dx, rest_dy = _bwd_vx / _bwd_len, _bwd_vy / _bwd_len
ambush_dist = 3.1

if is_final_drop:
    bm_fent = bmesh.new()
    def _add_limb(bm_l, p0, p1, thick):
        v0 = mathutils.Vector(p0)
        v1 = mathutils.Vector(p1)
        dv = v1 - v0
        ln = dv.length
        if ln < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        q_rot = dv.normalized().to_track_quat('Z', 'Y').to_matrix()
        hx, hy, hz = thick * 0.5, thick * 0.5, ln * 0.5 + thick * 0.25
        loc_c = [(-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),(-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz)]
        vs_l = [bm_l.verts.new(mid + (q_rot @ mathutils.Vector(c))) for c in loc_c]
        for fi_l in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)):
            bm_l.faces.new(tuple(vs_l[k] for k in fi_l))

    # Gaunt, towering (~2.44m) "Bacteria" silhouette facing local -Y, every joint seamlessly connected!
    _add_box(bm_fent, 0.0, 0.0, 1.44, 0.24, 0.14, 0.94)                                  # Elongated narrow torso
    _add_limb(bm_fent, (0.0, 0.0, 1.88), (0.02, -0.02, 2.02), 0.09)                      # Neck
    _add_rot_box(bm_fent, 0.02, -0.02, 2.00, 0.0, 0.0, 0.16, 0.20, 0.22, 0.36, 0.0, 0.12, 0.20)  # Unnaturally tilted head
    _add_limb(bm_fent, (-0.11, 0.0, 1.00), (-0.13, 0.02, 0.0), 0.075)                    # Left stilt leg
    _add_limb(bm_fent, ( 0.11, 0.0, 1.00), ( 0.13, -0.02, 0.0), 0.075)                   # Right stilt leg
    _add_limb(bm_fent, (-0.36, 0.0, 1.86), ( 0.36, 0.0, 1.86), 0.09)                     # Wide gaunt shoulder bar
    # Left & right spindly arms: shoulder -> bent elbow -> outstretched forward clawing hand!
    _add_limb(bm_fent, (-0.36, 0.0, 1.86), (-0.48, -0.42, 1.66), 0.068)
    _add_limb(bm_fent, (-0.48, -0.42, 1.66), (-0.34, -0.92, 1.56), 0.052)
    _add_limb(bm_fent, ( 0.36, 0.0, 1.86), ( 0.50, -0.44, 1.62), 0.068)
    _add_limb(bm_fent, ( 0.50, -0.44, 1.62), ( 0.36, -0.94, 1.54), 0.052)
    # Thin creepy outstretched fingers on both reaching hands
    for f_off in (-0.07, 0.0, 0.07):
        _add_limb(bm_fent, (-0.34, -0.92, 1.56), (-0.34 + f_off, -1.16, 1.52 + abs(f_off) * 0.4), 0.020)
        _add_limb(bm_fent, ( 0.36, -0.94, 1.54), ( 0.36 + f_off, -1.18, 1.50 + abs(f_off) * 0.4), 0.020)
    final_entity_obj = _finalize_bmesh(bm_fent, "BackroomsFinalAmbushEntity", br_entity_mat)
    if final_entity_obj:
        final_entity_obj.location = (drop_px, drop_py, -25.0)

for f in range(1, total_f + 1):
    t_sec = (f - 1) / fps_f
    dist_now = dist_per_frame[f - 1]

    px, py, tx, ty = _sample_spline(dist_now)
    # Right-hand perpendicular vector for natural hip sway (safely clamped within doorway clearance)
    rx, ry = ty, -tx

    junc_yaw, vel_mult = _junction_look_state(t_sec)
    step_phase = t_sec * stride_hz * math.pi
    foot_bob_z = (abs(math.sin(step_phase)) - 0.5) * 2.0 * bob_amp * (0.25 + 0.75 * vel_mult)
    hip_sway = math.cos(step_phase * 0.5) * sway_amp * (0.25 + 0.75 * vel_mult)

    # Organic handheld camcorder wrist micro-tremor (subtle, never nauseating)
    n_slow = mathutils.noise.noise_vector(mathutils.Vector((t_sec * 0.65, clip_idx * 3.7, master_seed * 0.01)))
    n_fast = mathutils.noise.noise_vector(mathutils.Vector((t_sec * 3.2, clip_idx * 7.1, 1.3)))

    lat_off = max(-0.16, min(0.16, hip_sway + n_slow.x * 0.06))
    cam_x = px + rx * lat_off
    cam_y = py + ry * lat_off
    cam_z = EYE_Z + foot_bob_z + n_slow.z * 0.045 + n_fast.z * 0.012

    # Natural look-ahead along spline (smoothly peeks into each 90° corner before turning)
    lx, ly, ltx, lty = _sample_spline(dist_now + look_dist)
    lrx, lry = lty, -ltx
    glance_lat = n_slow.y * 0.85 + n_fast.x * 0.18
    tgt_x = lx + lrx * glance_lat
    tgt_y = ly + lry * glance_lat
    tgt_z = EYE_Z - 0.04 + n_slow.z * 0.28 + n_fast.z * 0.08

    # Curious handheld "glance" moments toward nearby floor pits, glowing CRTs & dangling lights
    if abs(junc_yaw) < 0.08:
        best_gw = 0.0
        best_gt = None
        for gx_t, gy_t, gz_t, max_w in glance_targets:
            vx_g, vy_g = gx_t - cam_x, gy_t - cam_y
            dist_g = math.hypot(vx_g, vy_g)
            if 1.8 <= dist_g <= 5.8:
                fwd_dot = (vx_g * tx + vy_g * ty) / max(1e-4, dist_g)
                if fwd_dot > 0.30:
                    u_g = math.sin(((dist_g - 1.8) / 4.0) * math.pi)
                    w_g = max_w * (u_g * u_g) * min(1.0, (fwd_dot - 0.30) / 0.45)
                    if w_g > best_gw:
                        best_gw = w_g
                        best_gt = (gx_t, gy_t, gz_t)
        if best_gt is not None and best_gw > 0.01:
            tgt_x = tgt_x + (best_gt[0] - tgt_x) * best_gw
            tgt_y = tgt_y + (best_gt[1] - tgt_y) * best_gw
            tgt_z = tgt_z + (best_gt[2] - tgt_z) * best_gw

    # Apply periodic junction look-around yaw (left/right scan or nervous look backwards!)
    if abs(junc_yaw) > 1e-4:
        vx_l, vy_l = tgt_x - cam_x, tgt_y - cam_y
        cj, sj = math.cos(junc_yaw), math.sin(junc_yaw)
        tgt_x = cam_x + vx_l * cj - vy_l * sj
        tgt_y = cam_y + vx_l * sj + vy_l * cj

    # Subtle handheld camcorder roll + stride lean
    cam_roll = math.sin(step_phase * 0.5) * (0.028 if br_mode == 1 else 0.016) * vel_mult + n_slow.x * 0.035 + n_fast.y * 0.010

    # Final Segment Ending: Caught by Entity & Camcorder Drops Sideways onto the Floor!
    in_final_ambush = is_final_drop and (t_sec >= t_drop_start)
    if in_final_ambush:
        dt_d = t_sec - t_drop_start
        # Entity spawns ahead along the corridor and lunges straight at the walker with arms outstretched
        ent_start_x = drop_px + drop_tx * ambush_dist + drop_rx * 0.18
        ent_start_y = drop_py + drop_ty * ambush_dist + drop_ry * 0.18
        ent_end_x = drop_px + drop_tx * 1.15
        ent_end_y = drop_py + drop_ty * 1.15
        if dt_d < 0.55:
            # Phase 1: Ambush shock — frantic handheld recoil as entity lunges forward facing camera (-Y local front)
            u_a = dt_d / 0.55
            u_as = u_a * u_a * (3.0 - 2.0 * u_a)
            cam_x = drop_px - drop_tx * (0.26 * u_as) + n_fast.x * 0.12
            cam_y = drop_py - drop_ty * (0.26 * u_as) + n_fast.y * 0.12
            cam_z = EYE_Z - 0.12 * u_as + n_fast.z * 0.09
            ex_f = ent_start_x + (ent_end_x - ent_start_x) * u_as
            ey_f = ent_start_y + (ent_end_y - ent_start_y) * u_as
            tgt_x = ex_f + n_fast.x * 0.25
            tgt_y = ey_f + n_fast.y * 0.25
            tgt_z = 1.62 + n_fast.z * 0.22
            cam_roll = drop_roll_sgn * (0.24 * u_as) + n_fast.x * 0.16
            if final_entity_obj:
                final_entity_obj.location = (ex_f, ey_f, Z_FLR)
                # Local -Y points toward camera: yaw = atan2(cam - ent) + pi/2
                ent_face_yaw = math.atan2(cam_y - ey_f, cam_x - ex_f) + math.pi * 0.5
                final_entity_obj.rotation_euler = (0.06 * math.sin(dt_d * 22.0), 0.05 * math.cos(dt_d * 18.0), ent_face_yaw)
        elif dt_d < 1.18:
            # Phase 2: Camera knocked from hand, falls under gravity & bounces onto its side on the carpet!
            u_f_fall = (dt_d - 0.55) / 0.63
            if u_f_fall < 0.68:
                uf_g = u_f_fall / 0.68
                cam_z = (EYE_Z - 0.12) * (1.0 - uf_g * uf_g) + 0.095
            else:
                # Crisp realistic impact micro-bounce on carpet before settling
                ub = (u_f_fall - 0.68) / 0.32
                cam_z = 0.095 + 0.095 * math.sin(ub * math.pi) * (1.0 - 0.55 * ub)
            skid = u_f_fall * (2.0 - u_f_fall)
            cam_x = drop_px - drop_tx * (0.26 + 0.34 * skid) + drop_rx * (drop_roll_sgn * 0.28 * skid)
            cam_y = drop_py - drop_ty * (0.26 + 0.34 * skid) + drop_ry * (drop_roll_sgn * 0.28 * skid)
            # Roll onto side (~86 degrees) and swivel cleanly to look low down the longest open corridor!
            cam_roll = drop_roll_sgn * (0.24 + (math.radians(86.0) - 0.24) * skid)
            # Smoothly interpolate target direction from ambush point toward open corridor sightline (rest_dx, rest_dy)
            aim_x = ent_end_x * (1.0 - skid) + (cam_x + rest_dx * 7.5) * skid
            aim_y = ent_end_y * (1.0 - skid) + (cam_y + rest_dy * 7.5) * skid
            tgt_x = aim_x
            tgt_y = aim_y
            tgt_z = 1.62 * (1.0 - skid) + 0.52 * skid
            if final_entity_obj:
                # Entity sweeps quickly past & behind the fallen lens out of close range
                ex_s = ent_end_x - rest_dx * (2.2 * skid) + drop_rx * (drop_roll_sgn * 1.15 * skid)
                ey_s = ent_end_y - rest_dy * (2.2 * skid) + drop_ry * (drop_roll_sgn * 1.15 * skid)
                final_entity_obj.location = (ex_s, ey_s, Z_FLR)
                final_entity_obj.rotation_euler = (0.0, 0.0, math.atan2(-rest_dy, -rest_dx) + math.pi * 0.5)
        else:
            # Phase 3: Lying motionless on its side on the carpet staring low down the endless fluorescent corridor
            u_rest = min(1.0, (dt_d - 1.18) / max(0.2, drop_dur - 1.18))
            cam_x = drop_px - drop_tx * 0.60 + drop_rx * (drop_roll_sgn * 0.28)
            cam_y = drop_py - drop_ty * 0.60 + drop_ry * (drop_roll_sgn * 0.28)
            cam_z = 0.11
            cam_roll = drop_roll_sgn * math.radians(86.0)
            tgt_x = cam_x + rest_dx * 7.5
            tgt_y = cam_y + rest_dy * 7.5
            tgt_z = 0.52
            if final_entity_obj:
                # Entity has moved off behind/past the fallen camera (leaving an eerie empty corridor ahead)
                final_entity_obj.location = (
                    ent_end_x - rest_dx * (2.6 + 3.5 * u_rest) + drop_rx * (drop_roll_sgn * 1.4),
                    ent_end_y - rest_dy * (2.6 + 3.5 * u_rest) + drop_ry * (drop_roll_sgn * 1.4),
                    Z_FLR,
                )
        if final_entity_obj:
            final_entity_obj.keyframe_insert('location', frame=f)
            final_entity_obj.keyframe_insert('rotation_euler', frame=f)
    elif final_entity_obj:
        final_entity_obj.location = (drop_px, drop_py, -25.0)
        final_entity_obj.keyframe_insert('location', frame=f)

    cam.location = (cam_x, cam_y, cam_z)
    target.location = (tgt_x, tgt_y, tgt_z)
    cam_lens.rotation_euler = (0.0, 0.0, cam_roll)

    cam.keyframe_insert('location', frame=f)
    target.keyframe_insert('location', frame=f)
    cam_lens.keyframe_insert('rotation_euler', frame=f)

    # BPM-synced ticking red second hand on institutional wall clock
    if clock_sec_hand is not None:
        sec_tick = math.floor(t_sec * bpm_beat_hz) * (math.tau / 60.0)
        clock_sec_hand.rotation_euler = (0.0, sec_tick, 0.0)
        clock_sec_hand.keyframe_insert('rotation_euler', frame=f)
    if clock_min_hand is not None:
        clock_min_hand.rotation_euler = (0.0, clock_base_ang + t_sec * (math.tau / 3600.0), 0.0)
        clock_min_hand.keyframe_insert('rotation_euler', frame=f)

    # Async Mode 3 rotating amber warning beacon sweeping smoothly at BPM / 2
    for sp_o, b_idx in async_beacons:
        sweep_ang = t_sec * (bpm_beat_hz * 0.5) * math.tau * 0.25 + b_idx * 1.9
        sp_o.rotation_euler = (math.radians(68.0), 0.0, sweep_ang)
        sp_o.keyframe_insert('rotation_euler', frame=f)

    # Beat-synced single-ballast fluorescent flicker (intensifies during final ambush!)
    is_beat_hit = any(abs(t_sec - bh) <= 0.085 for bh in br_beat_hits) if br_beat_hits else False
    for fl_p, fl_light, fl_i, base_en in flicker_area_lights:
        if in_final_ambush:
            is_on = (math.sin(t_sec * 42.0 + fl_i) > -0.15)
        elif br_beat_hits:
            is_on = not is_beat_hit
        else:
            flk = math.sin(t_sec * 29.0 + fl_i * 3.1) * math.cos(t_sec * 11.0 + fl_i)
            is_on = (flk > -0.58)
        fl_p.scale = (1.15, 2.25, 0.05 if is_on else 0.002)
        fl_p.keyframe_insert('scale', frame=f)
        fl_light.energy = base_en if is_on else (base_en * 0.22)
        fl_light.keyframe_insert('energy', frame=f)

    # Rare distant entity smoothly slips behind doorway corner as camera approaches (with beat-hit surge)
    if entity_anim is not None:
        ent_obj, ex_0, ey_0, sx_e, sy_e = entity_anim
        dist_e = math.hypot(ex_0 - cam_x, ey_0 - cam_y)
        if dist_e >= 14.5:
            prog = 0.0
        elif dist_e <= 7.5:
            prog = 1.0
        else:
            tt = (14.5 - dist_e) / 7.0
            prog = tt * tt * (3.0 - 2.0 * tt)
            if is_beat_hit:
                prog = min(1.0, prog + 0.14)
        sway_e = 0.03 * math.sin(t_sec * 1.4)
        ent_obj.location = (ex_0 + sx_e * prog, ey_0 + sy_e * prog, Z_FLR)
        ent_obj.rotation_euler = (sway_e, 0.025 * math.cos(t_sec * 1.1), prog * 0.45)
        ent_obj.keyframe_insert('location', frame=f)
        ent_obj.keyframe_insert('rotation_euler', frame=f)

# Live per-frame CRT oscilloscope / spectrum texture updater
if br_crt_frames and br_crt_tex_nodes:
    _br_last_crt = [""]
    def _br_frame_crt_handler(sc):
        tex_p = br_crt_frames.get(sc.frame_current)
        if tex_p and tex_p != _br_last_crt[0]:
            _br_last_crt[0] = tex_p
            for tn in br_crt_tex_nodes:
                if tn.image is not None:
                    tn.image.filepath = tex_p
                    tn.image.reload()
    bpy.app.handlers.frame_change_pre.append(_br_frame_crt_handler)

{wf_code}
'''
