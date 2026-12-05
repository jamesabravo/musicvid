#!/usr/bin/env python3
"""
Mainframe Vault Theme (Navigable 1980s Supercomputer Maze & Hardware Chambers — Blender EEVEE):
Multi-row cybernetic supercomputer labyrinth with open pass-through rack bays, contrasting adjacent aisles,
90-degree maze corner turns, and 4 distinct hardware room archetypes:
  0: CM-2 CUBE MAZE       — Multi-row obsidian supercomputer grid with hollow pass-through cabinet bays,
                            contrasting Cyan/Emerald neighboring aisles, and a smooth 90-degree corner turn
  1: CRAY-1 ROTUNDA       — Vaulted octagonal chamber around an iconic circular C-shaped Cray-1 core,
                            radial floor fiber spokes, and outer cabinet ring with open portal bays
  2: SPINNING TAPE HALL   — Vintage glass-bezel mainframe rows with open bays & twin 3D magnetic tape reels
                            visibly spinning, accelerating, and braking in sync with BPM & drum hits
  3: CRYO COOLING SHAFT   — Multi-tier vertical mezzanine shaft with open cross-corridor portals and giant
                            rotating backlit industrial cooling turbine fans casting rhythmic strobes
"""


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    is_draft = bool(ctx.get("is_draft", False))
    samples = 4 if is_draft else 14
    header = (
        f"mv_is_draft = {repr(is_draft)}\n"
        f"mv_samples = {samples}\n"
        f"mv_midi = {repr(ctx.get('midi_notes'))} or []\n"
        f"mv_meta = {repr(ctx.get('scene_meta'))} or {{}}\n"
        f"mv_audio = {repr(ctx.get('audio_features'))} or {{}}\n"
    )

    body = r'''
# =========================================================================
# MAINFRAME VAULT — SERVER MAZE & 4 SUPERCOMPUTER ROOM ARCHETYPES (EEVEE)
# =========================================================================
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene, 'eevee'):
    if hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = mv_samples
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

mv_world = bpy.data.worlds.new("MainframeWorld")
scene.world = mv_world
if not getattr(mv_world, 'node_tree', None):
    mv_world.use_nodes = True
if mv_world.node_tree and mv_world.node_tree.nodes.get("Background"):
    mv_world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.003, 0.005, 0.009, 1.0)
    mv_world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

mv_rng = random.Random(c_seed * 353 + 2049)
mv_room = (clip_idx + master_seed) % 4
mv_fps = float(max(1, scene.render.fps))
mv_dur = max(0.5, float(total_f) / mv_fps)
mv_steps = mv_audio.get("steps") or []
mv_hz = float(mv_audio.get("hz", 10.0) or 10.0)
mv_bpm = float(mv_meta.get("bpm", 172.0) or 172.0)

def mv_sample_fft(t_sec):
    if mv_steps:
        idx = max(0, min(len(mv_steps) - 1, int(t_sec * mv_hz)))
        return mv_steps[idx][1]
    return [0.22 + 0.76 * abs(math.sin(t_sec * (3.1 + b * 0.52) + b * 0.8)) for b in range(16)]

# Precompute MIDI note pitch-band envelope for wrapping 3D LED piano roll
mv_midi_env = [[0.0] * 16 for _ in range(total_f)]
for ev in mv_midi:
    t_on = float(ev[0])
    t_off = float(ev[1])
    vel = float(ev[3]) if len(ev) > 3 else 0.85
    pitch = int(ev[4]) if len(ev) > 4 else 60
    bi = max(0, min(15, (pitch - 36) // 3))
    f0 = max(0, int(round(t_on * mv_fps)))
    f1 = min(total_f - 1, max(f0 + 2, int(round(t_off * mv_fps))))
    for fi in range(f0, f1 + 1):
        mv_midi_env[fi][bi] = max(mv_midi_env[fi][bi], vel)

def mv_emissive(name, color, strength=7.0):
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

def mv_pbr(name, color, metallic=0.72, roughness=0.24):
    mat = bpy.data.materials.new(name)
    if not getattr(mat, 'node_tree', None):
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat

def mv_link(name, bm, mat):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_foreground(obj)
    obj.data.materials.append(mat)
    return obj

def mv_add_light(ltype, name, loc, energy, color=(1, 1, 1), size=3.5, radius=1.2):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'AREA':
        ld.size = size
    elif ltype == 'POINT':
        ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    link_to_foreground(lo)
    lo.location = loc
    return lo

mat_obsidian = mv_pbr("MV_Obsidian", (0.024, 0.027, 0.035), metallic=0.74, roughness=0.22)
mat_frame = mv_pbr("MV_SteelFrame", (0.08, 0.09, 0.11), metallic=0.82, roughness=0.30)
mat_bench = mv_pbr("MV_CrayBench", (0.45, 0.05, 0.06), metallic=0.15, roughness=0.42)
mat_floor = mv_pbr("MV_Floor", (0.032, 0.038, 0.048), metallic=0.68, roughness=0.25)
mat_reel_hub = mv_pbr("MV_ReelAluminum", (0.58, 0.62, 0.66), metallic=0.88, roughness=0.22)

mat_fiber_c, _ = mv_emissive("MV_FiberCyan", (0.04, 0.90, 1.0), strength=5.5)
mat_fiber_a, _ = mv_emissive("MV_FiberAmber", (1.0, 0.55, 0.05), strength=5.5)
mat_pulse, _ = mv_emissive("MV_FiberPulse", (0.85, 0.98, 1.0), strength=15.0)
mat_ceiling, _ = mv_emissive("MV_CeilingTeal", (0.08, 0.68, 0.82), strength=3.6)

# Primary Aisle 8 LED bands (Crimson / Amber) + Contrasting Adjacent Aisle 8 LED bands (Cyan / Emerald)
led_pri_mats, led_pri_ems = [], []
led_alt_mats, led_alt_ems = [], []
for bi in range(8):
    c_p = (1.0, 0.58, 0.05) if bi >= 6 else (1.0, 0.06 + bi * 0.02, 0.03)
    mp, ep = mv_emissive(f"MV_LEDPri_{bi}", c_p, strength=7.5)
    led_pri_mats.append(mp)
    led_pri_ems.append(ep)

    c_a = (0.12, 1.0, 0.52) if bi >= 5 else (0.04, 0.82 + bi * 0.03, 1.0)
    ma, ea = mv_emissive(f"MV_LEDAlt_{bi}", c_a, strength=7.5)
    led_alt_mats.append(ma)
    led_alt_ems.append(ea)

bm_racks = bmesh.new()
bm_frames = bmesh.new()
bm_fc = bmesh.new()
bm_fa = bmesh.new()
bm_clight = bmesh.new()
bm_bench = bmesh.new()
bm_pri_leds = [bmesh.new() for _ in range(8)]
bm_alt_leds = [bmesh.new() for _ in range(8)]

tape_reels = []     # (obj, dir_sign, phase)
cooling_fans = []   # (obj, speed_sign)
pulse_packets = []  # (obj, p_start, p_end, phase)

def mv_add_open_bay_frame(cx, cy, cz, w, d, h):
    """Builds a hollow pass-through steel rack frame with glowing horizontal power busbars so you see into the next row!"""
    hw, hd, hh = w * 0.48, d * 0.48, h * 0.48
    post = 0.14
    for sx in (-hw, hw):
        for sy in (-hd, hd):
            bmesh.ops.create_cube(bm_frames, size=1.0, matrix=mathutils.Matrix.Translation((cx + sx, cy + sy, cz)) @ mathutils.Matrix.Diagonal((post, post, h, 1.0)))
    for sz in (-hh, hh):
        bmesh.ops.create_cube(bm_frames, size=1.0, matrix=mathutils.Matrix.Translation((cx, cy, cz + sz)) @ mathutils.Matrix.Diagonal((w, d, post, 1.0)))
    # Exposed glowing busbar across top of hollow bay
    bmesh.ops.create_cube(bm_fc, size=1.0, matrix=mathutils.Matrix.Translation((cx, cy, cz + hh - 0.18)) @ mathutils.Matrix.Diagonal((0.08, d * 0.9, 0.06, 1.0)))

def mv_add_cabinet_leds(face_x, cy, cz, normal_x, led_bms_set, seed_idx):
    cols = 8 if mv_is_draft else 10
    rows = 7
    for ci in range(cols):
        ly = cy - 1.65 + ci * (3.3 / max(1, cols - 1))
        eq_h = int(2 + 5 * abs(math.sin(seed_idx * 1.3 + ci * 0.65)))
        for ri in range(rows):
            lz = cz - 1.0 + ri * (2.0 / (rows - 1))
            if ri < eq_h or ((ci + ri + seed_idx) % 5 == 0):
                b_idx = (ri + ci) % 8
                bmesh.ops.create_cube(
                    led_bms_set[b_idx], size=1.0,
                    matrix=mathutils.Matrix.Translation((face_x + normal_x * 0.04, ly, lz)) @ mathutils.Matrix.Diagonal((0.05, 0.17, 0.12, 1.0))
                )

# =========================================================================
# BUILD 1 OF 4 SUPERCOMPUTER MAZE / HARDWARE ROOM ARCHETYPES
# =========================================================================
bm_fl = bmesh.new()
bmesh.ops.create_cube(bm_fl, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 32.0, -0.5)) @ mathutils.Matrix.Diagonal((64.0, 130.0, 0.6, 1.0)))
mv_link("MV_FloorSlab", bm_fl, mat_floor)

turn_y = 34.0  # Cross-aisle T-junction coordinate for maze corner turns

if mv_room == 0:
    # ROOM 0: CM-2 CUBE MAZE — 4 Parallel Server Banks + Open Pass-Through Bays + 90-deg Cross-Aisle Turn
    bank_xs = [-13.2, -4.4, 4.4, 13.2]
    for b_i, bx in enumerate(bank_xs):
        is_outer = (abs(bx) > 8.0)
        leds_set = bm_alt_leds if is_outer else bm_pri_leds
        for r_idx in range(15):
            ry = -4.0 + r_idx * 5.6
            # Wide cross-aisle intersection around turn_y!
            if abs(ry - turn_y) < 4.6:
                continue
            for tier in range(2):
                tz = 1.65 + tier * 3.10
                # ~32% of inner lower/upper slots are hollow pass-through openings into adjacent cyan aisles!
                is_open = (not is_outer) and ((r_idx * 3 + tier * 5 + b_i + clip_idx) % 4 == 1)
                if is_open:
                    mv_add_open_bay_frame(bx, ry, tz, 2.6, 4.3, 2.9)
                else:
                    bmesh.ops.create_cube(bm_racks, size=1.0, matrix=mathutils.Matrix.Translation((bx, ry, tz)) @ mathutils.Matrix.Diagonal((2.6, 4.3, 2.9, 1.0)))
                    for nx in (-1.0, 1.0):
                        mv_add_cabinet_leds(bx + nx * 1.30, ry, tz, nx, leds_set, r_idx + tier * 7 + b_i)

    # Branching floor fiber conduits (Main Y aisle + perpendicular X cross-aisle at turn_y)
    for fx in (-0.8, 0.0, 0.8):
        bmesh.ops.create_cube(bm_fc if fx != 0 else bm_fa, size=1.0, matrix=mathutils.Matrix.Translation((fx, 32.0, -0.17)) @ mathutils.Matrix.Diagonal((0.07, 100.0, 0.03, 1.0)))
    for fy_off in (-0.8, 0.0, 0.8):
        bmesh.ops.create_cube(bm_fa if fy_off != 0 else bm_fc, size=1.0, matrix=mathutils.Matrix.Translation((0.0, turn_y + fy_off, -0.17)) @ mathutils.Matrix.Diagonal((56.0, 0.07, 0.03, 1.0)))
    # Secondary parallel aisle floor conduits visible through open rack bays!
    for ax in (-8.8, 8.8):
        bmesh.ops.create_cube(bm_fc, size=1.0, matrix=mathutils.Matrix.Translation((ax, 32.0, -0.17)) @ mathutils.Matrix.Diagonal((0.12, 100.0, 0.03, 1.0)))
        mv_add_light('POINT', f"MV_AltGlow_{int(ax)}", (ax, 18.0, 3.2), 260.0, color=(0.05, 0.90, 1.0))
        mv_add_light('POINT', f"MV_AltGlow2_{int(ax)}", (ax, 46.0, 3.2), 260.0, color=(0.08, 1.0, 0.55))

    for ty in range(-2, 74, 8):
        bmesh.ops.create_cube(bm_frames, size=1.0, matrix=mathutils.Matrix.Translation((0.0, float(ty), 7.8)) @ mathutils.Matrix.Diagonal((34.0, 0.42, 0.42, 1.0)))
        bmesh.ops.create_cube(bm_clight, size=1.0, matrix=mathutils.Matrix.Translation((0.0, float(ty) + 4.0, 8.4)) @ mathutils.Matrix.Diagonal((26.0, 0.50, 0.12, 1.0)))
    for ly in (8.0, 24.0, 34.0, 50.0):
        mv_add_light('AREA', f"MV_Top_{int(ly)}", (0.0, ly, 7.2), 950.0, color=(0.20, 0.82, 0.96), size=4.0)
    mv_add_light('AREA', "MV_CrossLight", (10.0, turn_y, 7.0), 1100.0, color=(0.12, 0.95, 0.85), size=4.5)

    for pi in range(6):
        bm_p = bmesh.new()
        bmesh.ops.create_cube(bm_p, size=1.0, matrix=mathutils.Matrix.Diagonal((0.14, 2.4, 0.07, 1.0)))
        po = mv_link(f"MV_Packet_{pi}", bm_p, mat_pulse)
        if pi < 3:
            pulse_packets.append((po, mathutils.Vector((-0.8 + pi * 0.8, -6.0, -0.15)), mathutils.Vector((-0.8 + pi * 0.8, 68.0, -0.15)), pi * 0.25))
        else:
            pulse_packets.append((po, mathutils.Vector((-22.0, turn_y + (pi - 4) * 0.8, -0.15)), mathutils.Vector((24.0, turn_y + (pi - 4) * 0.8, -0.15)), pi * 0.21))

elif mv_room == 1:
    # ROOM 1: CRAY-1 ROTUNDA — Circular C-Shaped Supercomputer Core + Outer Open-Bay Ring Maze
    cy_rot = 22.0
    # Iconic 12-wedge C-shaped Cray-1 tower (leaving front 60-degree walk-in entry gap)
    for wi in range(10):
        ang = math.radians(45.0 + wi * 30.0)
        wx, wy = 3.1 * math.cos(ang), cy_rot + 3.1 * math.sin(ang)
        rot_z = mathutils.Matrix.Rotation(ang, 4, 'Z')
        bmesh.ops.create_cube(bm_racks, size=1.0, matrix=mathutils.Matrix.Translation((wx, wy, 2.7)) @ rot_z @ mathutils.Matrix.Diagonal((1.35, 1.55, 5.4, 1.0)))
        # Padded crimson/obsidian lower Cray bench
        bx_b, by_b = 4.25 * math.cos(ang), cy_rot + 4.25 * math.sin(ang)
        bmesh.ops.create_cube(bm_bench, size=1.0, matrix=mathutils.Matrix.Translation((bx_b, by_b, 0.65)) @ rot_z @ mathutils.Matrix.Diagonal((1.1, 1.75, 1.3, 1.0)))
        # Vertical glowing LED strips on each wedge
        for ri in range(8):
            lx_l, ly_l = 3.82 * math.cos(ang), cy_rot + 3.82 * math.sin(ang)
            bmesh.ops.create_cube(bm_pri_leds[(wi + ri) % 8], size=1.0, matrix=mathutils.Matrix.Translation((lx_l, ly_l, 1.6 + ri * 0.45)) @ rot_z @ mathutils.Matrix.Diagonal((0.06, 0.95, 0.22, 1.0)))

    # Radial floor fiber-optic spokes + Outer octagonal cabinet ring with open pass-through portals into outer ring 2!
    for si in range(12):
        ang = (si / 12.0) * math.tau
        rot_z = mathutils.Matrix.Rotation(ang, 4, 'Z')
        bmesh.ops.create_cube(bm_fc if si % 2 == 0 else bm_fa, size=1.0,
                              matrix=mathutils.Matrix.Translation((11.0 * math.cos(ang), cy_rot + 11.0 * math.sin(ang), -0.16)) @ rot_z @ mathutils.Matrix.Diagonal((16.0, 0.09, 0.03, 1.0)))
        rx1, ry1 = 13.8 * math.cos(ang), cy_rot + 13.8 * math.sin(ang)
        rx2, ry2 = 21.5 * math.cos(ang), cy_rot + 21.5 * math.sin(ang)
        if si % 3 == 0:
            mv_add_open_bay_frame(rx1, ry1, 2.8, 2.4, 4.6, 5.6)
        else:
            bmesh.ops.create_cube(bm_racks, size=1.0, matrix=mathutils.Matrix.Translation((rx1, ry1, 2.8)) @ rot_z @ mathutils.Matrix.Diagonal((2.4, 4.6, 5.6, 1.0)))
            for ri in range(6):
                bmesh.ops.create_cube(bm_pri_leds[(si + ri) % 8], size=1.0, matrix=mathutils.Matrix.Translation((12.55 * math.cos(ang), cy_rot + 12.55 * math.sin(ang), 1.0 + ri * 0.72)) @ rot_z @ mathutils.Matrix.Diagonal((0.06, 3.2, 0.28, 1.0)))
        # Second deeper ring glimpsed through open portals in Cyan/Emerald!
        bmesh.ops.create_cube(bm_racks, size=1.0, matrix=mathutils.Matrix.Translation((rx2, ry2, 3.2)) @ rot_z @ mathutils.Matrix.Diagonal((2.6, 5.8, 6.4, 1.0)))
        for ri in range(6):
            bmesh.ops.create_cube(bm_alt_leds[(si + ri) % 8], size=1.0, matrix=mathutils.Matrix.Translation((20.1 * math.cos(ang), cy_rot + 20.1 * math.sin(ang), 1.0 + ri * 0.8)) @ rot_z @ mathutils.Matrix.Diagonal((0.06, 4.0, 0.32, 1.0)))

    # Overhead octagonal halo diffuser
    for si in range(12):
        ang = (si / 12.0) * math.tau
        bmesh.ops.create_cube(bm_clight, size=1.0, matrix=mathutils.Matrix.Translation((6.5 * math.cos(ang), cy_rot + 6.5 * math.sin(ang), 7.8)) @ mathutils.Matrix.Rotation(ang, 4, 'Z') @ mathutils.Matrix.Diagonal((0.6, 3.4, 0.15, 1.0)))
    mv_add_light('AREA', "MV_CrayTop", (0.0, cy_rot, 7.5), 1800.0, color=(0.22, 0.88, 1.0), size=6.0)
    mv_add_light('POINT', "MV_CrayCore", (0.0, cy_rot, 2.8), 450.0, color=(1.0, 0.18, 0.10), radius=1.8)

elif mv_room == 2:
    # ROOM 2: SPINNING TAPE-DRIVE HALL — Multi-Row Mainframe Cabinets with Open Bays & Twin Spinning Reels
    for bx in (-12.5, -4.2, 4.2, 12.5):
        is_outer = (abs(bx) > 8.0)
        for r_idx in range(13):
            ry = -2.0 + r_idx * 5.2
            if (not is_outer) and (r_idx % 4 == 2):
                mv_add_open_bay_frame(bx, ry, 2.7, 2.4, 4.1, 5.4)
                continue
            bmesh.ops.create_cube(bm_racks, size=1.0, matrix=mathutils.Matrix.Translation((bx, ry, 2.7)) @ mathutils.Matrix.Diagonal((2.4, 4.1, 5.4, 1.0)))
            face_sign = -1.0 if bx > 0 else 1.0
            fx = bx + face_sign * 1.23
            # Lower status LED bank
            mv_add_cabinet_leds(fx, ry, 1.25, face_sign, bm_alt_leds if is_outer else bm_pri_leds, r_idx)
            # Twin 3D Magnetic Tape Reels on foreground aisle cabinets!
            if not is_outer and (not mv_is_draft or r_idx % 2 == 0):
                for ti, dy_r in enumerate((-0.85, 0.85)):
                    bm_rl = bmesh.new()
                    bmesh.ops.create_cone(bm_rl, cap_ends=True, cap_tris=False, segments=16, radius1=0.72, radius2=0.72, depth=0.14,
                                          matrix=mathutils.Matrix.Rotation(math.radians(90), 4, 'Y'))
                    # 3 bright spoke cutouts / bars so rotation is super clear!
                    for sp_i in range(3):
                        sa = sp_i * (math.tau / 3.0)
                        bmesh.ops.create_cube(bm_rl, size=1.0, matrix=mathutils.Matrix.Rotation(sa, 4, 'X') @ mathutils.Matrix.Diagonal((0.18, 1.32, 0.12, 1.0)))
                    rl_obj = mv_link(f"MV_TapeReel_{int(bx)}_{r_idx}_{ti}", bm_rl, mat_reel_hub)
                    rl_obj.location = (fx + face_sign * 0.08, ry + dy_r, 3.85)
                    tape_reels.append((rl_obj, 1.0 if ti == 0 else -1.0, r_idx * 0.6 + ti))

    for fx in (-0.7, 0.7):
        bmesh.ops.create_cube(bm_fc, size=1.0, matrix=mathutils.Matrix.Translation((fx, 28.0, -0.17)) @ mathutils.Matrix.Diagonal((0.08, 84.0, 0.03, 1.0)))
    for ty in range(0, 64, 8):
        bmesh.ops.create_cube(bm_clight, size=1.0, matrix=mathutils.Matrix.Translation((0.0, float(ty), 7.8)) @ mathutils.Matrix.Diagonal((18.0, 0.45, 0.12, 1.0)))
        mv_add_light('AREA', f"MV_TapeTop_{ty}", (0.0, float(ty), 7.2), 950.0, color=(0.35, 0.85, 1.0), size=4.2)

else:
    # ROOM 3: CRYO COOLING SHAFT & MULTI-LEVEL MEZZANINE — Giant Rotating Turbine Fans + 3-Story Racks
    for bx in (-13.0, -5.0, 5.0, 13.0):
        is_outer = (abs(bx) > 8.0)
        leds_set = bm_alt_leds if is_outer else bm_pri_leds
        for r_idx in range(11):
            ry = 0.0 + r_idx * 5.8
            for tier in range(3):
                tz = 1.6 + tier * 3.1
                if (not is_outer) and ((r_idx + tier) % 3 == 1):
                    mv_add_open_bay_frame(bx, ry, tz, 2.5, 4.4, 2.9)
                else:
                    bmesh.ops.create_cube(bm_racks, size=1.0, matrix=mathutils.Matrix.Translation((bx, ry, tz)) @ mathutils.Matrix.Diagonal((2.5, 4.4, 2.9, 1.0)))
                    fs = -1.0 if bx > 0 else 1.0
                    mv_add_cabinet_leds(bx + fs * 1.28, ry, tz, fs, leds_set, r_idx + tier * 5)

    # Elevated mezzanine catwalk rails along z = 4.6
    for sx in (-2.2, 2.2):
        bmesh.ops.create_cube(bm_frames, size=1.0, matrix=mathutils.Matrix.Translation((sx, 28.0, 4.5)) @ mathutils.Matrix.Diagonal((0.35, 68.0, 0.18, 1.0)))
    for ry in range(0, 60, 3):
        bmesh.ops.create_cube(bm_frames, size=1.0, matrix=mathutils.Matrix.Translation((0.0, float(ry), 4.45)) @ mathutils.Matrix.Diagonal((4.4, 0.20, 0.08, 1.0)))

    # Giant Backlit Industrial Cooling Turbine Fans overhead & at shaft end!
    for fi_idx, fy in enumerate((12.0, 28.0, 44.0)):
        bm_fan = bmesh.new()
        for bl in range(6):
            ba = bl * (math.tau / 6.0)
            bmesh.ops.create_cube(bm_fan, size=1.0, matrix=mathutils.Matrix.Rotation(ba, 4, 'Z') @ mathutils.Matrix.Translation((1.8, 0.0, 0.0)) @ mathutils.Matrix.Rotation(math.radians(22), 4, 'X') @ mathutils.Matrix.Diagonal((3.2, 0.55, 0.10, 1.0)))
        f_obj = mv_link(f"MV_CryoFan_{fi_idx}", bm_fan, mat_frame)
        f_obj.location = (0.0, fy, 10.6)
        cooling_fans.append((f_obj, 1.0 if fi_idx % 2 == 0 else -1.0))
        bmesh.ops.create_cube(bm_clight, size=1.0, matrix=mathutils.Matrix.Translation((0.0, fy, 11.4)) @ mathutils.Matrix.Diagonal((6.5, 6.5, 0.12, 1.0)))
        mv_add_light('AREA', f"MV_CryoLight_{fi_idx}", (0.0, fy, 11.1), 1600.0, color=(0.10, 0.85, 1.0), size=5.0)

mv_link("MV_Cabinets", bm_racks, mat_obsidian)
mv_link("MV_OpenFrames", bm_frames, mat_frame)
mv_link("MV_CrayBench", bm_bench, mat_bench)
mv_link("MV_FiberCyan", bm_fc, mat_fiber_c)
mv_link("MV_FiberAmber", bm_fa, mat_fiber_a)
mv_link("MV_CeilingDiffusers", bm_clight, mat_ceiling)
for bi in range(8):
    mv_link(f"MV_LEDPri_{bi}", bm_pri_leds[bi], led_pri_mats[bi])
    mv_link(f"MV_LEDAlt_{bi}", bm_alt_leds[bi], led_alt_mats[bi])

cam_data.lens = 23.0
cam_data.clip_start = 0.08
cam_data.clip_end = 420.0

# =========================================================================
# ANIMATE MAZE NAVIGATION, CRAY ORBIT, TAPE REELS, FANS & 16-CH LED SYNC
# =========================================================================
kf_step = 2 if total_f > 90 else 1
for f in range(1, total_f + 1):
    u_t = (f - 1) / float(max(1, total_f - 1))
    t_sec = (f - 1) / mv_fps

    if mv_room == 0:
        # Smoothly glide down main crimson aisle, then bank 90 degrees right into the cross-aisle maze!
        turn_dir = 1.0 if (clip_idx % 2 == 0) else -1.0
        if u_t < 0.52:
            k_a = u_t / 0.52
            cam_pos = mathutils.Vector((0.0, -2.0 + k_a * (turn_y - 4.0), 2.35))
            cam_tgt = mathutils.Vector((turn_dir * 2.5 * (k_a ** 3), cam_pos.y + 14.0, 2.55))
            roll_deg = -turn_dir * 7.0 * (k_a ** 3)
        elif u_t < 0.72:
            # Smooth 90-degree Bezier corner turn at T-junction!
            k_b = (u_t - 0.52) / 0.20
            s_b = k_b * k_b * (3.0 - 2.0 * k_b)
            p0 = mathutils.Vector((0.0, turn_y - 6.0, 2.35))
            p1 = mathutils.Vector((0.0, turn_y, 2.35))
            p2 = mathutils.Vector((turn_dir * 6.5, turn_y, 2.35))
            cam_pos = (1 - s_b) ** 2 * p0 + 2 * (1 - s_b) * s_b * p1 + (s_b ** 2) * p2
            ang_look = s_b * (math.pi * 0.5) * turn_dir
            cam_tgt = cam_pos + mathutils.Vector((12.0 * math.sin(ang_look), 12.0 * math.cos(ang_look), 0.15))
            roll_deg = -turn_dir * 9.0 * math.sin(s_b * math.pi)
        else:
            k_c = (u_t - 0.72) / 0.28
            cx_m = turn_dir * (6.5 + k_c * 14.0)
            cam_pos = mathutils.Vector((cx_m, turn_y, 2.35))
            cam_tgt = mathutils.Vector((cx_m + turn_dir * 14.0, turn_y + 1.8 * math.sin(k_c * math.pi), 2.55))
            roll_deg = 0.0
    elif mv_room == 1:
        # Sweeping orbital tracking pass around the Cray-1 Rotunda peering through open outer portals
        ang = -1.4 + 2.5 * u_t
        rad = 9.2 - 1.6 * math.sin(u_t * math.pi)
        cam_pos = mathutils.Vector((rad * math.cos(ang), 22.0 + rad * math.sin(ang), 2.5 + 1.4 * math.sin(u_t * math.pi)))
        cam_tgt = mathutils.Vector((0.0, 22.0, 2.7))
        roll_deg = -4.5 * math.cos(u_t * math.pi)
    elif mv_room == 2:
        # Angled tracking dolly gliding past spinning magnetic tape reels & open side-row bays
        side_s = 1.0 if (clip_idx % 2 == 0) else -1.0
        yc = -1.0 + 42.0 * u_t
        cam_pos = mathutils.Vector((-side_s * 1.15, yc, 2.95 + 0.35 * math.sin(u_t * math.pi)))
        cam_tgt = mathutils.Vector((side_s * 3.8, yc + 11.5, 3.25))
        roll_deg = -side_s * 2.5
    else:
        # Rising mezzanine ascent inside the 3-story Cryo Cooling Shaft toward rotating overhead turbines
        yc = 2.0 + 34.0 * u_t
        cam_pos = mathutils.Vector((0.9 * math.sin(u_t * math.pi * 1.5), yc, 1.8 + 5.8 * u_t))
        cam_tgt = mathutils.Vector((0.0, yc + 18.0, 4.2 + 4.2 * u_t))
        roll_deg = 3.0 * math.cos(u_t * math.pi)

    rq = (cam_tgt - cam_pos).to_track_quat('-Z', 'Y')
    if abs(roll_deg) > 1e-4:
        lz = rq @ mathutils.Vector((0, 0, 1))
        rq = mathutils.Quaternion(lz, math.radians(roll_deg)) @ rq
    cam.location = cam_pos
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = rq
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)

    # Branching fiber-optic data packets
    for po, p0, p1, ph in pulse_packets:
        pt = (t_sec * 0.48 + ph) % 1.0
        po.location = p0.lerp(p1, pt)
        po.keyframe_insert('location', frame=f)

    # BPM-locked jerking/spinning magnetic tape reels
    for rl_obj, d_sign, ph in tape_reels:
        beat_ang = t_sec * (mv_bpm / 60.0) * 2.4 + 0.85 * math.sin(t_sec * 4.5 + ph)
        rl_obj.rotation_euler = (d_sign * beat_ang, 0.0, 0.0)
        rl_obj.keyframe_insert('rotation_euler', frame=f)

    # Rotating Cryo Cooling Turbine Fans
    for f_obj, s_sign in cooling_fans:
        f_obj.rotation_euler = (0.0, 0.0, s_sign * t_sec * 3.2)
        f_obj.keyframe_insert('rotation_euler', frame=f)

    # Live 16-channel FFT + MIDI LED Matrices across both primary & contrasting adjacent aisles
    if (f == 1) or (f == total_f) or ((f - 1) % kf_step == 0):
        b16 = mv_sample_fft(t_sec)
        fi = min(total_f - 1, f - 1)
        for bi in range(8):
            v_pri = max(b16[bi], mv_midi_env[fi][bi])
            v_alt = max(b16[bi + 8], mv_midi_env[fi][bi + 8])
            led_pri_ems[bi].inputs['Strength'].default_value = 0.7 + 12.5 * v_pri
            led_pri_ems[bi].inputs['Strength'].keyframe_insert('default_value', frame=f)
            led_alt_ems[bi].inputs['Strength'].default_value = 0.7 + 12.5 * v_alt
            led_alt_ems[bi].inputs['Strength'].keyframe_insert('default_value', frame=f)
'''
    return header + body
