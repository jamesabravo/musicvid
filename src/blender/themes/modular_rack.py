#!/usr/bin/env python3
"""
Modular Rack Theme (Twin-Wall Synth Canyon, Pass-Through Bays & Rear Wiring Maze — Blender EEVEE):
Colossal multi-row 1990s studio hardware labyrinth with open rack-bay portals, front-to-rear bay flythroughs,
6 distinct audio-reactive module archetypes, and high-contrast dark braided patch cables firing electric MIDI pulses:
  - Architectural Maze:
      * Twin-wall narrow 'Synth Canyon' with parallel deeper synth rows visible through hollow 2U/4U rack bays
      * Rear service wiring alley packed with backlit green/amber PCBs, copper heatsinks, capacitor banks & fans
      * 4 camera traversal modes:
          0: Twin-Wall Synth Canyon Glide (peering through hollow rack bays into contrasting deeper rows)
          1: Open-Bay Flythrough (pushes straight through a hollow 4U rack portal into the rear PCB wiring alley!)
          2: Hero Module Macro Pass (close-up dolly across CRT scope, glowing vacuum tubes, MPC pads & graphic EQ)
          3: Vertical Skyscraper Rack Ascent (climbing a multi-story modular tower with glowing open bay windows)
  - 6 Distinct Hardware Modules Mixed Deterministically:
      * Recessed Green CRT Oscilloscope Bay (live 3D audio waveform / Lissajous trace)
      * 4x4 MPC Drum-Machine Pad Matrix (individual pads flashing on MIDI notes & drum hits)
      * Warm Vacuum-Tube Preamp Stage (glass cylinders with glowing filaments breathing with sub-bass FFT)
      * 10-Band Illuminated Graphic EQ (physical lit sliders riding live segment FFT bands)
      * Akai-Style Backlit Sampler LCD + Jog Wheel + 16-Step Chasing Sequencer + Analog VU Meters
      * Hollow Open Rack-Bay Portals & Perforated Backlit Vent Panels
  - High-Contrast Patch-Cable Sync:
      * Dark matte braided charcoal sheaths at rest + bright colored electric pulses zipping on MIDI triggers
"""


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    is_draft = bool(ctx.get("is_draft", False))
    samples = 4 if is_draft else 14
    header = (
        f"mr_is_draft = {repr(is_draft)}\n"
        f"mr_samples = {samples}\n"
        f"mr_midi = {repr(ctx.get('midi_notes'))} or []\n"
        f"mr_meta = {repr(ctx.get('scene_meta'))} or {{}}\n"
        f"mr_audio = {repr(ctx.get('audio_features'))} or {{}}\n"
    )

    body = r'''
# =========================================================================
# MODULAR RACK — SYNTH CANYON MAZE, BAY FLYTHROUGH & HERO MODULES (EEVEE)
# =========================================================================
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene, 'eevee'):
    if hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = mr_samples
    if hasattr(scene.eevee, 'use_raytracing'):
        scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, 'use_shadows'):
        scene.eevee.use_shadows = True

try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
scene.view_settings.exposure = 0.10

mr_world = bpy.data.worlds.new("ModularRackWorld")
scene.world = mr_world
if not getattr(mr_world, 'node_tree', None):
    mr_world.use_nodes = True
if mr_world.node_tree and mr_world.node_tree.nodes.get("Background"):
    mr_world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.006, 0.008, 0.012, 1.0)
    mr_world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

mr_rng = random.Random(c_seed * 419 + 909)
mr_mode = (clip_idx + master_seed) % 4
mr_fps = float(max(1, scene.render.fps))
mr_dur = max(0.5, float(total_f) / mr_fps)
mr_steps = mr_audio.get("steps") or []
mr_hz = float(mr_audio.get("hz", 10.0) or 10.0)
mr_bpm = float(mr_meta.get("bpm", 172.0) or 172.0)

def mr_sample_audio(t_sec):
    if mr_steps:
        idx = max(0, min(len(mr_steps) - 1, int(t_sec * mr_hz)))
        return mr_steps[idx][0], mr_steps[idx][1]
    w64 = [0.70 * math.sin(t_sec * 10.0 + j * 0.28) * math.cos(j * 0.14 - t_sec * 5.0) for j in range(64)]
    b16 = [0.18 + 0.80 * abs(math.sin(t_sec * (3.0 + b * 0.48) + b * 0.65)) for b in range(16)]
    return w64, b16

# Collect MIDI / beat trigger times per channel/pad slot (8 slots)
mr_slot_hits = [[] for _ in range(8)]
for ev in mr_midi:
    t_on = float(ev[0])
    pitch = int(ev[4]) if len(ev) > 4 else 60
    mr_slot_hits[pitch % 8].append(round(t_on, 3))
for idx_h, ht in enumerate(list(mr_meta.get("kicks") or []) + list(mr_meta.get("beat_hits") or [])):
    mr_slot_hits[idx_h % 8].append(round(float(ht), 3))
if not any(mr_slot_hits):
    dt_b = 60.0 / max(90.0, mr_bpm)
    tc = 0.0
    si_c = 0
    while tc < mr_dur:
        mr_slot_hits[si_c % 8].append(round(tc, 3))
        tc += dt_b * 0.5
        si_c += 1

def mr_emissive(name, color, strength=6.5):
    mat = bpy.data.materials.new(name)
    if not getattr(mat, 'node_tree', None):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (color[0], color[1], color[2], 1.0)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return mat, em

def mr_pbr(name, color, metallic=0.78, roughness=0.28):
    mat = bpy.data.materials.new(name)
    if not getattr(mat, 'node_tree', None):
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat

def mr_link(name, bm, mat):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_foreground(obj)
    obj.data.materials.append(mat)
    return obj

mat_panel_d = mr_pbr("MR_PanelDark", (0.052, 0.058, 0.070), metallic=0.80, roughness=0.28)
mat_panel_s = mr_pbr("MR_PanelSilver", (0.26, 0.28, 0.32), metallic=0.85, roughness=0.26)
mat_rail = mr_pbr("MR_RackRail", (0.14, 0.15, 0.18), metallic=0.88, roughness=0.22)
mat_knob = mr_pbr("MR_KnobDark", (0.025, 0.028, 0.034), metallic=0.35, roughness=0.36)
mat_cap = mr_pbr("MR_CapMetal", (0.55, 0.58, 0.63), metallic=0.90, roughness=0.20)
mat_cable_dark = mr_pbr("MR_BraidedSheath", (0.028, 0.032, 0.040), metallic=0.18, roughness=0.58)
mat_copper = mr_pbr("MR_HeatsinkCopper", (0.72, 0.34, 0.14), metallic=0.92, roughness=0.24)
mat_pcb = mr_pbr("MR_PCBBoard", (0.02, 0.14, 0.06), metallic=0.25, roughness=0.35)
mat_glass = mr_pbr("MR_TubeGlass", (0.18, 0.20, 0.24), metallic=0.90, roughness=0.08)

mat_lcd_bg, _ = mr_emissive("MR_LCDBg", (0.03, 0.32, 0.72), strength=2.6)
mat_lcd_fg, _ = mr_emissive("MR_LCDFg", (0.55, 0.96, 1.0), strength=6.4)
mat_crt_bg, _ = mr_emissive("MR_CRTBg", (0.01, 0.06, 0.02), strength=1.2)
mat_crt_trace, _ = mr_emissive("MR_CRTTrace", (0.15, 1.0, 0.38), strength=8.5)
mat_vu_bg, _ = mr_emissive("MR_VUBg", (1.0, 0.52, 0.08), strength=3.2)
mat_tube_glow, em_tube = mr_emissive("MR_TubeFilament", (1.0, 0.38, 0.04), strength=9.0)
mat_pcb_trace, _ = mr_emissive("MR_PCBTrace", (0.12, 0.95, 0.42), strength=4.5)
mat_rear_mag, _ = mr_emissive("MR_RearMagenta", (1.0, 0.10, 0.58), strength=5.5)
mat_led_c, _ = mr_emissive("MR_LEDCyan", (0.06, 0.92, 1.0), strength=7.2)
mat_led_a, _ = mr_emissive("MR_LEDAmber", (1.0, 0.56, 0.05), strength=7.2)

# 8 MPC Pad / Electric Cable-Pulse materials triggered by MIDI notes!
pad_mats, pad_ems = [], []
pulse_colors = [
    (0.06, 0.95, 1.0), (1.0, 0.12, 0.60), (1.0, 0.62, 0.05), (0.15, 1.0, 0.45),
    (0.65, 0.22, 1.0), (1.0, 0.25, 0.12), (0.25, 0.85, 1.0), (1.0, 0.82, 0.15),
]
for pi in range(8):
    mp, ep = mr_emissive(f"MR_PadPulse_{pi}", pulse_colors[pi], strength=8.0)
    pad_mats.append(mp)
    pad_ems.append(ep)

seq_mats, seq_ems = [], []
for si in range(4):
    ms, es = mr_emissive(f"MR_Seq_{si}", (1.0, 0.55, 0.05) if si == 0 else (0.06, 0.92, 1.0), strength=6.5)
    seq_mats.append(ms)
    seq_ems.append(es)

bm_pd = bmesh.new()
bm_ps = bmesh.new()
bm_rails = bmesh.new()
bm_knobs = bmesh.new()
bm_caps = bmesh.new()
bm_lc = bmesh.new()
bm_la = bmesh.new()
bm_lcd_bg = bmesh.new()
bm_crt_bg = bmesh.new()
bm_vu = bmesh.new()
bm_tubes = bmesh.new()
bm_glass = bmesh.new()
bm_pcb = bmesh.new()
bm_pcb_tr = bmesh.new()
bm_copper = bmesh.new()
bm_rear_glow = bmesh.new()
bm_pads = [bmesh.new() for _ in range(8)]
bm_seq = [bmesh.new() for _ in range(4)]

eq_sliders = []     # (obj, x, y, base_z, band_idx)
lcd_bars = []       # (obj, band_idx)
vu_needles = []     # (obj, phase)
scope_splines = []  # (spline, cx, fy, cz)
rear_fans = []      # (obj, dir_sign)
jacks_left = []
jacks_right = []

# =========================================================================
# BUILD TWIN-WALL SYNTH CANYON + HOLLOW PORTAL BAYS + REAR PCB WIRING ALLEY
# =========================================================================
# Canyon runs along Y (rows along Z, columns along Y!):
#   Left Foreground Rack Wall  at x = -3.4 (faces +X into canyon)
#   Left Rear Parallel Wall    at x = -8.6 (glimpsed through hollow bays & visited in Mode 1!)
#   Right Foreground Rack Wall at x = +3.4 (faces -X into canyon)
#   Right Rear Parallel Wall   at x = +8.6
col_span_y = 5.4
row_h_z = 2.45
n_cols = 5 if mr_is_draft else 6
n_rows = 5

# Guarantee col=1, row=1 on Left Wall (-3.4) is a wide hollow 4U Fly-Through Portal Bay for Mode 1!
portal_col, portal_row = 1, 1
portal_y = portal_col * (col_span_y + 0.30)
portal_z = 1.35 + portal_row * (row_h_z + 0.16)

def mr_add_rear_pcb_bay(rx, cy, cz, normal_x):
    """Populates the rear service wiring alley with backlit PCBs, copper heatsinks & cooling fans."""
    bmesh.ops.create_cube(bm_pcb, size=1.0, matrix=mathutils.Matrix.Translation((rx, cy, cz)) @ mathutils.Matrix.Diagonal((0.12, col_span_y * 0.92, row_h_z * 0.88, 1.0)))
    # Glowing PCB circuit traces
    for ti in range(5):
        tz_t = cz - 0.75 + ti * 0.36
        bmesh.ops.create_cube(bm_pcb_tr, size=1.0, matrix=mathutils.Matrix.Translation((rx + normal_x * 0.08, cy, tz_t)) @ mathutils.Matrix.Diagonal((0.03, col_span_y * 0.78, 0.04, 1.0)))
    # Finned copper heatsinks
    for hi in range(4):
        hy = cy - 1.5 + hi * 1.0
        bmesh.ops.create_cube(bm_copper, size=1.0, matrix=mathutils.Matrix.Translation((rx + normal_x * 0.24, hy, cz + 0.25)) @ mathutils.Matrix.Diagonal((0.36, 0.55, 0.75, 1.0)))

for wall_x, face_nx, is_rear in [(-3.4, 1.0, False), (3.4, -1.0, False), (-8.6, 1.0, True), (8.6, -1.0, True)]:
    for col in range(n_cols):
        cy = col * (col_span_y + 0.30)
        # Vertical 19-inch rack rails
        for sy in (-1, 1):
            bmesh.ops.create_cube(bm_rails, size=1.0, matrix=mathutils.Matrix.Translation((wall_x, cy + sy * (col_span_y * 0.5 + 0.10), 6.2)) @ mathutils.Matrix.Diagonal((0.36, 0.20, 13.5, 1.0)))

        for row in range(n_rows):
            cz = 1.35 + row * (row_h_z + 0.16)

            if is_rear:
                # Deeper parallel synth & PCB wall glimpsed through hollow rack bays!
                mr_add_rear_pcb_bay(wall_x, cy, cz, face_nx)
                if (col + row) % 2 == 0:
                    bmesh.ops.create_cube(bm_rear_glow, size=1.0, matrix=mathutils.Matrix.Translation((wall_x + face_nx * 0.14, cy, cz - 0.5)) @ mathutils.Matrix.Diagonal((0.05, 3.2, 0.22, 1.0)))
                continue

            # Foreground Canyon Walls: check if this slot is a Hollow Pass-Through Rack Bay!
            is_fly_portal = (wall_x < 0 and col == portal_col and row == portal_row)
            is_open_bay = is_fly_portal or ((col * 3 + row * 5 + (0 if wall_x < 0 else 2) + clip_idx) % 5 == 0)

            if is_open_bay:
                # Hollow rack opening: top/bottom threaded ears + side depth rails looking straight into Rear Alley!
                for sz in (-row_h_z * 0.48, row_h_z * 0.48):
                    bmesh.ops.create_cube(bm_rails, size=1.0, matrix=mathutils.Matrix.Translation((wall_x - face_nx * 0.6, cy, cz + sz)) @ mathutils.Matrix.Diagonal((1.4, col_span_y, 0.12, 1.0)))
                for sy in (-col_span_y * 0.48, col_span_y * 0.48):
                    bmesh.ops.create_cube(bm_rails, size=1.0, matrix=mathutils.Matrix.Translation((wall_x - face_nx * 1.1, cy + sy, cz)) @ mathutils.Matrix.Diagonal((2.4, 0.14, row_h_z, 1.0)))
                # Spinning rear chassis cooling fan tucked just off to the side of non-flythrough bays
                if not is_fly_portal and not mr_is_draft:
                    bm_fn = bmesh.new()
                    for bl in range(5):
                        ba = bl * (math.tau / 5.0)
                        bmesh.ops.create_cube(bm_fn, size=1.0, matrix=mathutils.Matrix.Rotation(ba, 4, 'X') @ mathutils.Matrix.Translation((0.0, 0.42, 0.0)) @ mathutils.Matrix.Diagonal((0.06, 0.75, 0.22, 1.0)))
                    fn_obj = mr_link(f"MR_RearFan_{int(wall_x)}_{col}_{row}", bm_fn, mat_cap)
                    fn_obj.location = (wall_x - face_nx * 1.4, cy, cz)
                    rear_fans.append((fn_obj, face_nx))
                continue

            # Solid Brushed-Metal Module Faceplate + Rear Chassis PCB backing
            tp = bm_ps if (col + row) % 3 == 0 else bm_pd
            bmesh.ops.create_cube(tp, size=1.0, matrix=mathutils.Matrix.Translation((wall_x, cy, cz)) @ mathutils.Matrix.Diagonal((0.24, col_span_y, row_h_z, 1.0)))
            mr_add_rear_pcb_bay(wall_x - face_nx * 0.85, cy, cz, -face_nx)

            fx = wall_x + face_nx * 0.14
            jacks_target = jacks_left if wall_x < 0 else jacks_right

            # Deterministic mix of 5 distinct 90s Hardware Module Archetypes!
            mod_type = (col * 2 + row + (0 if wall_x < 0 else 3)) % 5

            if mod_type == 0:
                # MODULE A: Recessed Green CRT Oscilloscope + Live 3D Waveform/Lissajous Trace + Knobs
                bmesh.ops.create_cube(bm_crt_bg, size=1.0, matrix=mathutils.Matrix.Translation((fx, cy - 0.8, cz + 0.08)) @ mathutils.Matrix.Diagonal((0.06, 2.5, 1.45, 1.0)))
                bmesh.ops.create_cube(bm_rails, size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.06, cy - 0.8, cz + 0.84)) @ mathutils.Matrix.Diagonal((0.22, 2.65, 0.10, 1.0)))
                if len(scope_splines) < 6:
                    sc_data = bpy.data.curves.new(f"MR_CRTScope_{int(wall_x)}_{col}_{row}", type='CURVE')
                    sc_data.dimensions = '3D'
                    sc_data.bevel_depth = 0.022
                    spl = sc_data.splines.new('POLY')
                    spl.points.add(23)
                    for k in range(24):
                        spl.points[k].co = (fx + face_nx * 0.05, (cy - 1.9) + k * (2.2 / 23.0), cz + 0.08, 1.0)
                    sc_obj = bpy.data.objects.new(f"MR_CRTScope_{int(wall_x)}_{col}_{row}", sc_data)
                    link_to_foreground(sc_obj)
                    sc_obj.data.materials.append(mat_crt_trace)
                    scope_splines.append((spl, fx + face_nx * 0.05, cy - 1.9, cz + 0.08))
                for ki in range(4):
                    ky = cy + 0.95 + (ki % 2) * 0.85
                    kz = cz - 0.35 + (ki // 2) * 0.75
                    bmesh.ops.create_cone(bm_knobs, cap_ends=True, cap_tris=False, segments=12, radius1=0.22, radius2=0.18, depth=0.26,
                                          matrix=mathutils.Matrix.Translation((fx + face_nx * 0.12, ky, kz)) @ mathutils.Matrix.Rotation(math.radians(90 * face_nx), 4, 'Y'))
                    jacks_target.append((fx + face_nx * 0.10, ky, cz - 0.85))

            elif mod_type == 1:
                # MODULE B: 4x4 MPC / Drum-Machine Pad Matrix + Chasing 16-Step Sequencer
                for pr in range(4):
                    for pc in range(4):
                        py_p = cy - 1.85 + pc * 0.58
                        pz_p = cz - 0.55 + pr * 0.46
                        slot_i = (pr * 4 + pc) % 8
                        bmesh.ops.create_cube(bm_pads[slot_i], size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.05, py_p, pz_p)) @ mathutils.Matrix.Diagonal((0.10, 0.44, 0.34, 1.0)))
                for si in range(8):
                    bmesh.ops.create_cube(bm_seq[si % 4], size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.04, cy + 0.65 + (si % 4) * 0.42, cz + 0.35 - (si // 4) * 0.45)) @ mathutils.Matrix.Diagonal((0.06, 0.24, 0.20, 1.0)))
                for ji in range(4):
                    jacks_target.append((fx + face_nx * 0.10, cy + 0.65 + ji * 0.45, cz - 0.75))

            elif mod_type == 2:
                # MODULE C: Warm Vacuum-Tube Valve Preamp Bay + Dual Swinging Analog VU Meters
                for ti in range(4):
                    ty_t = cy - 1.85 + ti * 0.62
                    # Glowing inner filament + outer glass envelope cylinder
                    bmesh.ops.create_cone(bm_tubes, cap_ends=True, cap_tris=False, segments=10, radius1=0.10, radius2=0.08, depth=0.72,
                                          matrix=mathutils.Matrix.Translation((fx + face_nx * 0.22, ty_t, cz + 0.05)))
                    bmesh.ops.create_cone(bm_glass, cap_ends=True, cap_tris=False, segments=12, radius1=0.20, radius2=0.20, depth=0.92,
                                          matrix=mathutils.Matrix.Translation((fx + face_nx * 0.22, ty_t, cz + 0.08)))
                for vi, vy_off in enumerate((0.75, 1.85)):
                    bmesh.ops.create_cube(bm_vu, size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.03, cy + vy_off, cz + 0.22)) @ mathutils.Matrix.Diagonal((0.05, 0.92, 0.72, 1.0)))
                    if len(vu_needles) < 10:
                        bm_vn = bmesh.new()
                        bmesh.ops.create_cube(bm_vn, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 0.0, 0.28)) @ mathutils.Matrix.Diagonal((0.03, 0.03, 0.56, 1.0)))
                        vn_obj = mr_link(f"MR_VUNeedle_{int(wall_x)}_{col}_{row}_{vi}", bm_vn, mat_knob)
                        vn_obj.location = (fx + face_nx * 0.07, cy + vy_off, cz - 0.06)
                        vu_needles.append((vn_obj, col + vi * 0.8))
                for ji in range(3):
                    jacks_target.append((fx + face_nx * 0.10, cy - 1.6 + ji * 0.7, cz - 0.78))

            elif mod_type == 3:
                # MODULE D: 10-Band Illuminated Graphic EQ Slider Bank
                for bi in range(10):
                    sy_eq = cy - 2.05 + bi * 0.45
                    bmesh.ops.create_cube(bm_knobs, size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.02, sy_eq, cz + 0.12)) @ mathutils.Matrix.Diagonal((0.04, 0.06, 1.45, 1.0)))
                    if len(eq_sliders) < 30:
                        bm_sl = bmesh.new()
                        bmesh.ops.create_cube(bm_sl, size=1.0, matrix=mathutils.Matrix.Diagonal((0.18, 0.22, 0.14, 1.0)))
                        sl_obj = mr_link(f"MR_EQSlider_{int(wall_x)}_{col}_{row}_{bi}", bm_sl, mat_led_c if bi < 7 else mat_led_a)
                        sl_obj.location = (fx + face_nx * 0.10, sy_eq, cz + 0.12)
                        eq_sliders.append((sl_obj, fx + face_nx * 0.10, sy_eq, cz + 0.12, bi % 16))
                    else:
                        bmesh.ops.create_cube(bm_lc, size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.10, sy_eq, cz + 0.12)) @ mathutils.Matrix.Diagonal((0.18, 0.22, 0.14, 1.0)))
                jacks_target.append((fx + face_nx * 0.10, cy + 2.1, cz - 0.75))

            else:
                # MODULE E: Akai-Style Backlit Sampler LCD + Spectrum Bars + Rotary Jog Wheel
                bmesh.ops.create_cube(bm_lcd_bg, size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.03, cy - 0.65, cz + 0.15)) @ mathutils.Matrix.Diagonal((0.05, 2.7, 1.20, 1.0)))
                for bi in range(10):
                    by_l = (cy - 1.75) + bi * 0.24
                    if len(lcd_bars) < 30:
                        bm_lb = bmesh.new()
                        bmesh.ops.create_cube(bm_lb, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 0.0, 0.5)) @ mathutils.Matrix.Diagonal((0.04, 0.16, 1.0, 1.0)))
                        lb_obj = mr_link(f"MR_LCDBar_{int(wall_x)}_{col}_{row}_{bi}", bm_lb, mat_lcd_fg)
                        lb_obj.location = (fx + face_nx * 0.07, by_l, cz - 0.36)
                        lcd_bars.append((lb_obj, bi % 16))
                    else:
                        bmesh.ops.create_cube(bm_lc, size=1.0, matrix=mathutils.Matrix.Translation((fx + face_nx * 0.07, by_l, cz)) @ mathutils.Matrix.Diagonal((0.04, 0.16, 0.55, 1.0)))
                bmesh.ops.create_cone(bm_caps, cap_ends=True, cap_tris=False, segments=16, radius1=0.46, radius2=0.42, depth=0.28,
                                      matrix=mathutils.Matrix.Translation((fx + face_nx * 0.14, cy + 1.55, cz + 0.12)) @ mathutils.Matrix.Rotation(math.radians(90 * face_nx), 4, 'Y'))
                for ji in range(3):
                    jacks_target.append((fx + face_nx * 0.10, cy - 1.4 + ji * 0.8, cz - 0.78))

# Overhead cable-tray bridges spanning between the Left & Right Synth Canyon walls
for cy_br in range(0, n_cols * 6, 6):
    bmesh.ops.create_cube(bm_rails, size=1.0, matrix=mathutils.Matrix.Translation((0.0, float(cy_br), 13.4)) @ mathutils.Matrix.Diagonal((18.0, 0.35, 0.28, 1.0)))

mr_link("MR_PanelsDark", bm_pd, mat_panel_d)
mr_link("MR_PanelsSilver", bm_ps, mat_panel_s)
mr_link("MR_RackRails", bm_rails, mat_rail)
mr_link("MR_Knobs", bm_knobs, mat_knob)
mr_link("MR_Caps", bm_caps, mat_cap)
mr_link("MR_LEDCyan", bm_lc, mat_led_c)
mr_link("MR_LEDAmber", bm_la, mat_led_a)
mr_link("MR_LCDBg", bm_lcd_bg, mat_lcd_bg)
mr_link("MR_CRTBg", bm_crt_bg, mat_crt_bg)
mr_link("MR_VUMeters", bm_vu, mat_vu_bg)
mr_link("MR_TubeFilaments", bm_tubes, mat_tube_glow)
mr_link("MR_TubeGlass", bm_glass, mat_glass)
mr_link("MR_RearPCBs", bm_pcb, mat_pcb)
mr_link("MR_RearPCBTraces", bm_pcb_tr, mat_pcb_trace)
mr_link("MR_CopperHeatsinks", bm_copper, mat_copper)
mr_link("MR_RearGlowBars", bm_rear_glow, mat_rear_mag)
for pi in range(8):
    mr_link(f"MR_MPCPads_{pi}", bm_pads[pi], pad_mats[pi])
for si in range(4):
    mr_link(f"MR_SeqRow_{si}", bm_seq[si], seq_mats[si])

# =========================================================================
# DARK BRAIDED PATCH CABLES + ELECTRIC MIDI PULSE CAPSULES
# =========================================================================
cable_pulses = []
for jacks_bank, inward_nx in [(jacks_left, 1.0), (jacks_right, -1.0)]:
    mr_rng.shuffle(jacks_bank)
    n_cab = min(10, len(jacks_bank) // 2)
    for ci in range(n_cab):
        p0 = mathutils.Vector(jacks_bank[ci * 2])
        p1 = mathutils.Vector(jacks_bank[ci * 2 + 1])
        # Keep Mode 1 fly-through portal opening clear of blocking cables!
        if inward_nx > 0 and abs(p0.y - portal_y) < 3.0 and abs(p1.y - portal_y) < 3.0:
            continue
        dist = (p1 - p0).length
        sag = 0.55 + dist * 0.18
        bow = 0.42 + min(0.85, dist * 0.08)
        c_data = bpy.data.curves.new(f"MR_BraidedCable_{int(inward_nx)}_{ci}", type='CURVE')
        c_data.dimensions = '3D'
        c_data.bevel_depth = 0.048
        c_data.bevel_resolution = 3
        spl = c_data.splines.new('POLY')
        pts_n = 16
        spl.points.add(pts_n - 1)
        for k in range(pts_n):
            t = k / float(pts_n - 1)
            pos = p0.lerp(p1, t)
            pos.z -= sag * 4.0 * t * (1.0 - t)
            pos.x += inward_nx * bow * math.sin(math.pi * t)
            spl.points[k].co = (pos.x, pos.y, pos.z, 1.0)
        c_obj = bpy.data.objects.new(f"MR_BraidedCable_{int(inward_nx)}_{ci}", c_data)
        link_to_foreground(c_obj)
        c_obj.data.materials.append(mat_cable_dark)

        # Bright electric pulse capsule racing along the dark cable on MIDI hits!
        slot_id = len(cable_pulses) % 8
        bm_ep = bmesh.new()
        bmesh.ops.create_uvsphere(bm_ep, u_segments=10, v_segments=8, radius=0.105)
        ep_obj = mr_link(f"MR_ElectricPulse_{len(cable_pulses)}", bm_ep, pad_mats[slot_id])
        cable_pulses.append((ep_obj, p0, p1, sag, inward_nx * bow, slot_id))

# Canyon + Rear Wiring Alley Studio Lighting Rig
for ly in (3.0, 12.0, 22.0):
    for lx_l, col_l, en_l in [
        (0.0, (0.65, 0.85, 1.0), 1100.0),      # Canyon cool studio key
        (-6.0, (0.15, 1.0, 0.55), 850.0),      # Left Rear PCB Alley emerald/cyan glow
        (6.0, (1.0, 0.25, 0.65), 850.0),       # Right Rear PCB Alley magenta/amber glow
    ]:
        ld = bpy.data.lights.new(f"MR_Light_{int(lx_l)}_{int(ly)}", type='AREA')
        ld.energy = en_l
        ld.color = col_l
        ld.size = 4.5
        lo = bpy.data.objects.new(f"MR_Light_{int(lx_l)}_{int(ly)}", ld)
        link_to_foreground(lo)
        lo.location = (lx_l, ly, 8.5)

cam_data.lens = 25.0 if mr_mode != 2 else 34.0
cam_data.clip_start = 0.05
cam_data.clip_end = 180.0

# =========================================================================
# ANIMATE 4 CANYON/PORTAL CAMERA MODES + ALL 6 AUDIO-REACTIVE MODULES
# =========================================================================
kf_step = 2 if total_f > 90 else 1
for f in range(1, total_f + 1):
    u_t = (f - 1) / float(max(1, total_f - 1))
    t_sec = (f - 1) / mr_fps

    if mr_mode == 0:
        # MODE 0: Twin-Wall Synth Canyon Glide (peering sideways through hollow rack bays into deeper rows)
        yc = -1.5 + 21.0 * u_t
        cam_pos = mathutils.Vector((0.8 * math.sin(u_t * math.pi * 1.5), yc, 3.8 + 1.4 * math.sin(u_t * math.pi)))
        cam_tgt = mathutils.Vector((-3.2 if (clip_idx % 2 == 0) else 3.2, yc + 9.5, 4.2))
        roll_deg = -3.5 * math.cos(u_t * math.pi)
    elif mr_mode == 1:
        # MODE 1: Open-Bay Flythrough (Front Canyon -> straight through Hollow 4U Bay -> Rear PCB Wiring Alley!)
        if u_t < 0.42:
            k = u_t / 0.42
            cam_pos = mathutils.Vector((1.2 - 4.6 * (k * k * (3 - 2 * k)), portal_y - 4.5 + 4.5 * k, portal_z))
            cam_tgt = mathutils.Vector((-7.5, portal_y + 1.2 * k, portal_z))
            roll_deg = -4.0 * math.sin(k * math.pi)
        else:
            k = (u_t - 0.42) / 0.58
            s_k = k * k * (3 - 2 * k)
            cam_pos = mathutils.Vector((-3.4 - 2.6 * min(1.0, k * 2.2), portal_y + 16.5 * s_k, portal_z + 1.8 * s_k))
            cam_tgt = mathutils.Vector((-6.6, portal_y + 6.0 + 18.0 * s_k, portal_z + 1.6 * s_k))
            roll_deg = 3.0 * math.sin(k * math.pi)
    elif mr_mode == 2:
        # MODE 2: Hero Module Macro Pass (close-up dolly across CRT scope, glowing tubes, MPC pads & EQ)
        wall_s = -1.0 if (clip_idx % 2 == 0) else 1.0
        yc = 0.5 + 18.5 * u_t
        cam_pos = mathutils.Vector((wall_s * 0.35, yc, 3.6 + 2.2 * math.sin(u_t * math.pi)))
        cam_tgt = mathutils.Vector((wall_s * 3.35, yc + 3.8, 3.9 + 1.8 * math.sin(u_t * math.pi)))
        roll_deg = wall_s * 2.5
    else:
        # MODE 3: Vertical Skyscraper Rack Ascent inside the Twin-Wall Synth Canyon
        yc = 4.0 + 10.0 * u_t
        cam_pos = mathutils.Vector((0.0, yc, 1.4 + 9.2 * u_t))
        cam_tgt = mathutils.Vector((-2.6 * math.cos(u_t * math.pi), yc + 8.5, 3.2 + 8.8 * u_t))
        roll_deg = -4.0 * math.sin(u_t * math.pi)

    rq = (cam_tgt - cam_pos).to_track_quat('-Z', 'Y')
    if abs(roll_deg) > 1e-4:
        lz = rq @ mathutils.Vector((0, 0, 1))
        rq = mathutils.Quaternion(lz, math.radians(roll_deg)) @ rq
    cam.location = cam_pos
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = rq
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)

    # Rear chassis cooling fans
    for fn_obj, d_s in rear_fans:
        fn_obj.rotation_euler = (d_s * t_sec * 6.5, 0.0, 0.0)
        fn_obj.keyframe_insert('rotation_euler', frame=f)

    # High-contrast MIDI-triggered electric pulses zipping along dark braided patch cables
    for ep_obj, p0, p1, sag, bow_x, slot_id in cable_pulses:
        hits = mr_slot_hits[slot_id]
        prog = -1.0
        for ht in hits:
            dt = t_sec - ht
            if 0.0 <= dt <= 0.36:
                prog = dt / 0.36
                break
        if prog >= 0.0:
            pos = p0.lerp(p1, prog)
            pos.z -= sag * 4.0 * prog * (1.0 - prog)
            pos.x += bow_x * math.sin(math.pi * prog)
            ep_obj.location = pos
            ep_obj.scale = (1.0, 1.0, 1.0)
        else:
            ep_obj.location = p0
            ep_obj.scale = (0.01, 0.01, 0.01)
        ep_obj.keyframe_insert('location', frame=f)
        ep_obj.keyframe_insert('scale', frame=f)

    if (f == 1) or (f == total_f) or ((f - 1) % kf_step == 0):
        w64, b16 = mr_sample_audio(t_sec)

        # 1. Recessed Green CRT Oscilloscope 3D Trace
        for spl, sx_c, sy_0, sz_c in scope_splines:
            for k in range(24):
                wy = sy_0 + k * (2.2 / 23.0)
                wz = sz_c + 0.52 * w64[int(k * 63 / 23)]
                spl.points[k].co = (sx_c, wy, wz, 1.0)
                spl.points[k].keyframe_insert('co', frame=f)

        # 2. 4x4 MPC Drum Pads + Cable Pulse Brightness
        for pi in range(8):
            active_hit = any(0.0 <= (t_sec - ht) <= 0.22 for ht in mr_slot_hits[pi])
            pad_ems[pi].inputs['Strength'].default_value = 14.0 if active_hit else 0.55
            pad_ems[pi].inputs['Strength'].keyframe_insert('default_value', frame=f)

        # 3. Warm Vacuum-Tube Filaments breathing with Sub-Bass FFT (bands 0..2)
        sub_bass = (b16[0] + b16[1] + b16[2]) / 3.0
        em_tube.inputs['Strength'].default_value = 3.0 + 16.0 * sub_bass
        em_tube.inputs['Strength'].keyframe_insert('default_value', frame=f)

        # 4. 10-Band Illuminated Graphic EQ Sliders
        for sl_obj, sx_e, sy_e, base_z, bi in eq_sliders:
            sl_obj.location = (sx_e, sy_e, base_z - 0.55 + 1.15 * b16[bi])
            sl_obj.keyframe_insert('location', frame=f)

        # 5. Akai Sampler LCD Bars, 16-Step Sequencer Chase & Analog VU Needles
        for lb_obj, bi in lcd_bars:
            lb_obj.scale.z = max(0.08, 0.98 * b16[bi])
            lb_obj.keyframe_insert('scale', index=2, frame=f)

        active_step = int(t_sec * (mr_bpm / 60.0) * 2.0) % 4
        for si in range(4):
            seq_ems[si].inputs['Strength'].default_value = 11.5 if si == active_step else 0.8
            seq_ems[si].inputs['Strength'].keyframe_insert('default_value', frame=f)

        rms_est = sum(b16) / 16.0
        for vn_obj, ph in vu_needles:
            ang_v = -0.58 + 1.15 * min(1.0, rms_est * 1.25 + 0.15 * math.sin(t_sec * 7.0 + ph))
            vn_obj.rotation_euler = (ang_v, 0.0, 0.0)
            vn_obj.keyframe_insert('rotation_euler', frame=f)
'''
    return header + body
