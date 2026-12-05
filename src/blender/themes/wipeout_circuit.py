#!/usr/bin/env python3
"""
Wipeout Circuit Theme (PS1-Era Anti-Gravity Maglev Track — Blender EEVEE):
High-speed banking elevated anti-gravity race circuit suspended above a dark brutalist megacity.
Features:
  - Continuous Frenet-banked 3D S-curve track deck with glowing dual edge rails,
    translucent barrier ribbons, dashed lane dividers, and abyss support pylons
  - Sleek angular low-poly anti-gravity racer craft with hover oscillation, corner banking,
    and twin glowing ion thruster ribbons
  - Embedded glowing chevron boost pads that fire sequentially and pulse on MIDI hits
  - Overhead industrial gantry bridges carrying live animated 12-band FFT equalizer arrays
  - 4 rotating cinematic camera modes per segment (chase, nose POV, side wing sweep, gantry flyby)
"""


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    is_draft = bool(ctx.get("is_draft", False))
    midi_notes_repr = repr(ctx.get("midi_notes"))
    samples = 4 if is_draft else 12

    return f'''
# =========================================================================
# WIPEOUT CIRCUIT — PS1 ANTI-GRAVITY MAGLEV TRACK THEME (EEVEE)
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
scene.view_settings.exposure = 0.06

wc_world = bpy.data.worlds.new("WipeoutWorld")
scene.world = wc_world
if not getattr(wc_world, 'node_tree', None):
    wc_world.use_nodes = True
if wc_world.node_tree and wc_world.node_tree.nodes.get("Background"):
    wc_world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.008, 0.012, 0.028, 1.0)
    wc_world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

wc_rng = random.Random(c_seed * 271 + 43)
wc_mode = clip_idx % 4
wc_midi = {midi_notes_repr} or []
wc_fps = float(max(1, scene.render.fps))
wc_dur = max(0.5, float(total_f) / wc_fps)

# Colorway variation per segment
wc_palettes = [
    ((0.05, 0.92, 1.0), (1.0, 0.36, 0.04), (1.0, 0.08, 0.58)),   # Cyan / Orange / Magenta (Wipeout 2097)
    ((0.12, 1.0, 0.48), (0.05, 0.85, 1.0), (1.0, 0.72, 0.06)),   # Acid Emerald / Cyan / Amber
    ((1.0, 0.14, 0.45), (0.05, 0.92, 1.0), (0.62, 0.22, 1.0)),   # Hot Crimson / Cyan / Ultraviolet
    ((1.0, 0.68, 0.06), (0.08, 0.90, 1.0), (1.0, 0.16, 0.28)),   # Solar Gold / Ice / Red
]
wc_c1, wc_c2, wc_c3 = wc_palettes[(clip_idx + master_seed) % len(wc_palettes)]

def wc_emissive(name, color, strength=5.5):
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

def wc_pbr(name, color, metallic=0.35, roughness=0.25, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    if not getattr(mat, 'node_tree', None):
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None and emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat

def wc_link(name, bm, mat):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_foreground(obj)
    obj.data.materials.append(mat)
    return obj

mat_track = wc_pbr("WC_TrackDeck", (0.04, 0.045, 0.065), metallic=0.38, roughness=0.22)
mat_concrete = wc_pbr("WC_Concrete", (0.06, 0.07, 0.095), metallic=0.12, roughness=0.62)
mat_tower = wc_pbr("WC_Tower", (0.025, 0.03, 0.05), metallic=0.22, roughness=0.48)
mat_c1, em_c1 = wc_emissive("WC_PrimaryGlow", wc_c1, strength=6.2)
mat_c2, em_c2 = wc_emissive("WC_SecondaryGlow", wc_c2, strength=5.8)
mat_c3, em_c3 = wc_emissive("WC_AccentGlow", wc_c3, strength=5.2)
mat_chev, em_chev = wc_emissive("WC_ChevronGlow", wc_c1, strength=7.0)
mat_barrier = wc_pbr("WC_Barrier", (wc_c1[0] * 0.3, wc_c1[1] * 0.5, wc_c1[2] * 0.7),
                     metallic=0.1, roughness=0.15, emission=wc_c1, emission_strength=1.35)
mat_hull = wc_pbr("WC_ShipHull", (0.88, 0.90, 0.95), metallic=0.65, roughness=0.22)
mat_hull_acc = wc_pbr("WC_ShipAccent", wc_c2, metallic=0.45, roughness=0.28)
mat_hull_dark = wc_pbr("WC_ShipDark", (0.04, 0.05, 0.08), metallic=0.72, roughness=0.18)

# Precompute MIDI energy envelope per frame for boost chevrons & gantry spectrum bars
wc_band_env = [[0.0] * 12 for _ in range(total_f)]
wc_hit_env = [0.0] * total_f
if wc_midi:
    for ev in wc_midi:
        t_on = float(ev[0])
        t_off = float(ev[1])
        vel = float(ev[3]) if len(ev) > 3 else 0.8
        pitch = int(ev[4]) if len(ev) > 4 else 60
        b_idx = max(0, min(11, (pitch - 36) // 4))
        f0 = max(0, int(round(t_on * wc_fps)))
        f1 = min(total_f - 1, max(f0 + 2, int(round(t_off * wc_fps))))
        for fi in range(f0, f1 + 1):
            decay = 1.0 - 0.55 * ((fi - f0) / float(max(1, f1 - f0 + 1)))
            wc_band_env[fi][b_idx] = min(1.0, max(wc_band_env[fi][b_idx], vel * decay))
            wc_hit_env[fi] = min(1.0, max(wc_hit_env[fi], vel * (1.0 if fi - f0 <= 2 else 0.45)))

# Procedural sweeping banked S-curve spline
wc_amp1 = wc_rng.uniform(16.0, 22.0) * (1.0 if clip_idx % 2 == 0 else -1.0)
wc_amp2 = wc_rng.uniform(4.0, 7.0)
wc_freq1 = 0.022
wc_freq2 = 0.051
wc_phase = wc_rng.uniform(0.0, math.pi * 2.0)

def wc_track_frame(s):
    y = s
    x = wc_amp1 * math.sin(s * wc_freq1 + wc_phase) + wc_amp2 * math.sin(s * wc_freq2)
    z = 4.2 * math.sin(s * 0.017 + wc_phase * 0.5) + 0.032 * s
    ds = 0.25
    x2 = wc_amp1 * math.sin((s + ds) * wc_freq1 + wc_phase) + wc_amp2 * math.sin((s + ds) * wc_freq2)
    z2 = 4.2 * math.sin((s + ds) * 0.017 + wc_phase * 0.5) + 0.032 * (s + ds)
    fwd = mathutils.Vector((x2 - x, ds, z2 - z)).normalized()
    bank = -0.021 * wc_amp1 * math.cos(s * wc_freq1 + wc_phase) - 0.028 * wc_amp2 * math.cos(s * wc_freq2)
    bank = max(-0.55, min(0.55, bank))
    world_up = mathutils.Vector((0.0, 0.0, 1.0))
    right = fwd.cross(world_up).normalized()
    up = right.cross(fwd).normalized()
    rq = mathutils.Quaternion(fwd, bank)
    return mathutils.Vector((x, y, z)), fwd, (rq @ right), (rq @ up)

# Speed along track: high-energy DnB velocity (~32 units/sec), bounded so track fits duration
wc_speed = 26.0
s_travel = wc_speed * wc_dur
s_min = -25.0
s_max = max(240.0, s_travel + 190.0)
n_seg = min(340, max(160, int((s_max - s_min) / 1.5)))
half_w = 5.2

bm_deck = bmesh.new()
bm_rail_l = bmesh.new()
bm_rail_r = bmesh.new()
bm_wall = bmesh.new()
bm_dash = bmesh.new()

deck_rings = []
rail_l_rings = []
rail_r_rings = []
wall_l_rings = []
wall_r_rings = []
ds_step = (s_max - s_min) / float(n_seg)

for i in range(n_seg + 1):
    s = s_min + i * ds_step
    p, fwd, r, u = wc_track_frame(s)
    deck_rings.append((
        bm_deck.verts.new(p - r * half_w),
        bm_deck.verts.new(p + r * half_w),
        bm_deck.verts.new(p + r * (half_w * 0.85) - u * 0.9),
        bm_deck.verts.new(p - r * (half_w * 0.85) - u * 0.9),
    ))
    rail_l_rings.append((
        bm_rail_l.verts.new(p - r * (half_w - 0.15) + u * 0.06),
        bm_rail_l.verts.new(p - r * (half_w + 0.12) + u * 0.18),
    ))
    rail_r_rings.append((
        bm_rail_r.verts.new(p + r * (half_w - 0.15) + u * 0.06),
        bm_rail_r.verts.new(p + r * (half_w + 0.12) + u * 0.18),
    ))
    wall_l_rings.append((
        bm_wall.verts.new(p - r * (half_w + 0.14) + u * 0.18),
        bm_wall.verts.new(p - r * (half_w + 0.34) + u * 1.12),
    ))
    wall_r_rings.append((
        bm_wall.verts.new(p + r * (half_w + 0.14) + u * 0.18),
        bm_wall.verts.new(p + r * (half_w + 0.34) + u * 1.12),
    ))
    if i % 4 in (0, 1) and i < n_seg:
        p_n, _, rn, un = wc_track_frame(s + ds_step)
        for lane_off in (-1.8, 1.8):
            a = bm_dash.verts.new(p + r * (lane_off - 0.06) + u * 0.04)
            b = bm_dash.verts.new(p + r * (lane_off + 0.06) + u * 0.04)
            c = bm_dash.verts.new(p_n + rn * (lane_off + 0.06) + un * 0.04)
            d = bm_dash.verts.new(p_n + rn * (lane_off - 0.06) + un * 0.04)
            bm_dash.faces.new((a, b, c, d))

for i in range(n_seg):
    a0, a1, a2, a3 = deck_rings[i]
    b0, b1, b2, b3 = deck_rings[i + 1]
    bm_deck.faces.new((a0, a1, b1, b0))
    bm_deck.faces.new((a1, a2, b2, b1))
    bm_deck.faces.new((a2, a3, b3, b2))
    bm_deck.faces.new((a3, a0, b0, b3))
    bm_rail_l.faces.new((rail_l_rings[i][0], rail_l_rings[i][1], rail_l_rings[i + 1][1], rail_l_rings[i + 1][0]))
    bm_rail_r.faces.new((rail_r_rings[i][0], rail_r_rings[i][1], rail_r_rings[i + 1][1], rail_r_rings[i + 1][0]))
    bm_wall.faces.new((wall_l_rings[i][0], wall_l_rings[i][1], wall_l_rings[i + 1][1], wall_l_rings[i + 1][0]))
    bm_wall.faces.new((wall_r_rings[i][0], wall_r_rings[i][1], wall_r_rings[i + 1][1], wall_r_rings[i + 1][0]))

wc_link("WC_TrackDeck", bm_deck, mat_track)
wc_link("WC_TrackRailL", bm_rail_l, mat_c1)
wc_link("WC_TrackRailR", bm_rail_r, mat_c2)
wc_link("WC_TrackWalls", bm_wall, mat_barrier)
wc_link("WC_TrackDashes", bm_dash, mat_c1)

# Boost chevron pads spaced regularly along the circuit
bm_chev = bmesh.new()
s_pad = 16.0
while s_pad < s_max - 20.0:
    for k in range(3):
        sp = s_pad + k * 2.1
        p, fwd, r, u = wc_track_frame(sp)
        tip = p + fwd * 1.15 + u * 0.06
        tip_b = p + fwd * 0.35 + u * 0.06
        lw = p - r * 1.85 - fwd * 0.55 + u * 0.06
        lw_b = p - r * 1.85 - fwd * 1.25 + u * 0.06
        rw = p + r * 1.85 - fwd * 0.55 + u * 0.06
        rw_b = p + r * 1.85 - fwd * 1.25 + u * 0.06
        bm_chev.faces.new((bm_chev.verts.new(tip), bm_chev.verts.new(lw), bm_chev.verts.new(lw_b), bm_chev.verts.new(tip_b)))
        bm_chev.faces.new((bm_chev.verts.new(tip), bm_chev.verts.new(tip_b), bm_chev.verts.new(rw_b), bm_chev.verts.new(rw)))
    s_pad += 34.0
wc_link("WC_BoostChevrons", bm_chev, mat_chev)

# Support pylons + brutalist dark megacity towers (merged for speed)
bm_pylons = bmesh.new()
s_py = 10.0
while s_py < s_max - 10.0:
    p, _, _, _ = wc_track_frame(s_py)
    bmesh.ops.create_cube(bm_pylons, size=1.0, matrix=mathutils.Matrix.Translation((p.x, p.y, p.z - 25.0)) @ mathutils.Matrix.Diagonal((1.6, 2.2, 48.0, 1.0)))
    s_py += 30.0
wc_link("WC_SupportPylons", bm_pylons, mat_concrete)

bm_towers = bmesh.new()
bm_trim1 = bmesh.new()
bm_trim2 = bmesh.new()
bm_trim3 = bmesh.new()
n_towers = min(160, max(80, int((s_max - s_min) * 0.38)))
for _ in range(n_towers):
    sy = wc_rng.uniform(10.0, s_max)
    p, _, _, _ = wc_track_frame(sy)
    side = wc_rng.choice([-1, 1])
    dist = wc_rng.uniform(15.0, 72.0)
    bx = p.x + side * dist
    bw = wc_rng.uniform(5.0, 14.5)
    bd = wc_rng.uniform(5.0, 14.5)
    bh = wc_rng.uniform(26.0, 98.0)
    bmesh.ops.create_cube(bm_towers, size=1.0, matrix=mathutils.Matrix.Translation((bx, sy, -35.0 + bh * 0.5)) @ mathutils.Matrix.Diagonal((bw, bd, bh, 1.0)))
    if wc_rng.random() < 0.55:
        t_bm = wc_rng.choice([bm_trim1, bm_trim2, bm_trim3])
        bmesh.ops.create_cube(t_bm, size=1.0, matrix=mathutils.Matrix.Translation((bx, sy, -35.0 + bh + 0.25)) @ mathutils.Matrix.Diagonal((bw * 0.96, bd * 0.96, 0.38, 1.0)))
wc_link("WC_CityTowers", bm_towers, mat_tower)
wc_link("WC_TowerTrim1", bm_trim1, mat_c1)
wc_link("WC_TowerTrim2", bm_trim2, mat_c2)
wc_link("WC_TowerTrim3", bm_trim3, mat_c3)

# Overhead Gantry Bridges + 12 Animated FFT Spectrum Bars per gantry
bm_gantries = bmesh.new()
gantry_bars = []
s_g = 48.0
while s_g < s_max - 30.0:
    p, fwd, r, u = wc_track_frame(s_g)
    rot_m = mathutils.Matrix((r, fwd, u)).transposed().to_4x4()
    for sx in (-6.2, 6.2):
        bmesh.ops.create_cube(bm_gantries, size=1.0, matrix=mathutils.Matrix.Translation(p + r * sx + u * 3.5) @ rot_m @ mathutils.Matrix.Diagonal((0.7, 1.1, 7.5, 1.0)))
    bmesh.ops.create_cube(bm_gantries, size=1.0, matrix=mathutils.Matrix.Translation(p + u * 7.2) @ rot_m @ mathutils.Matrix.Diagonal((13.4, 1.2, 1.3, 1.0)))

    # 12 animated equalizer bar objects mounted on front face of gantry
    for bi in range(12):
        bx = -4.4 + bi * (8.8 / 11.0)
        bm_bar = bmesh.new()
        bmesh.ops.create_cube(bm_bar, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 0.0, 0.5)) @ mathutils.Matrix.Diagonal((0.46, 0.16, 1.0, 1.0)))
        bar_obj = wc_link(f"WC_EqBar_{{int(s_g)}}_{{bi}}", bm_bar, mat_c3 if bi % 2 == 0 else mat_c1)
        bar_obj.matrix_world = mathutils.Matrix.Translation(p + r * bx - fwd * 0.68 + u * 6.2) @ rot_m
        gantry_bars.append((bar_obj, bi, s_g))
    s_g += 62.0
wc_link("WC_Gantries", bm_gantries, mat_concrete)

# Sleek Angular Low-Poly AG Racing Craft (Parent Empty + Hull + Canopy + Fins + Twin Ion Trails)
ship_root = bpy.data.objects.new("WC_AGCraftRoot", None)
link_to_foreground(ship_root)

bm_ship = bmesh.new()
pts = [
    (0.0, 3.2, -0.05), (-0.85, 0.8, 0.05), (0.85, 0.8, 0.05),
    (-1.45, -1.6, -0.10), (1.45, -1.6, -0.10), (-0.70, -1.9, 0.25),
    (0.70, -1.9, 0.25), (0.0, 0.2, 0.62), (0.0, -1.7, 0.42), (0.0, -0.4, -0.35),
]
vs = [bm_ship.verts.new(pt) for pt in pts]
for face_i in [
    (0, 2, 7), (0, 7, 1), (1, 7, 8, 5), (2, 6, 8, 7),
    (1, 5, 3), (2, 4, 6), (5, 8, 6),
    (0, 1, 9), (0, 9, 2), (1, 3, 9), (2, 9, 4), (3, 5, 9), (4, 9, 6), (5, 6, 9)
]:
    bm_ship.faces.new([vs[k] for k in face_i])
ship_hull = wc_link("WC_ShipHull", bm_ship, mat_hull)
ship_hull.parent = ship_root

bm_can = bmesh.new()
bmesh.ops.create_cube(bm_can, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 0.1, 0.44)) @ mathutils.Matrix.Diagonal((0.55, 1.35, 0.28, 1.0)))
ship_can = wc_link("WC_ShipCanopy", bm_can, mat_hull_dark)
ship_can.parent = ship_root

bm_fins = bmesh.new()
for wx in (-1.05, 1.05):
    bmesh.ops.create_cube(bm_fins, size=1.0, matrix=mathutils.Matrix.Translation((wx, -1.1, 0.12)) @ mathutils.Matrix.Diagonal((0.28, 1.4, 0.22, 1.0)))
ship_fins = wc_link("WC_ShipFins", bm_fins, mat_hull_acc)
ship_fins.parent = ship_root

bm_thr = bmesh.new()
for tx in (-0.38, 0.38):
    bmesh.ops.create_cone(
        bm_thr, cap_ends=True, cap_tris=False, segments=12, radius1=0.22, radius2=0.04, depth=9.5,
        matrix=mathutils.Matrix.Translation((tx, -6.5, -0.02)) @ mathutils.Matrix.Rotation(math.radians(-90), 4, 'X')
    )
ship_trails = wc_link("WC_ShipTrails", bm_thr, mat_c1)
ship_trails.parent = ship_root

# Attached dynamic ship thruster point light & overhead area rig moving with the craft
l_thr_data = bpy.data.lights.new("WC_ThrusterLight", type='POINT')
l_thr_data.energy = 600.0
l_thr_data.color = wc_c1
l_thr_data.shadow_soft_size = 0.9
l_thr = bpy.data.objects.new("WC_ThrusterLight", l_thr_data)
link_to_foreground(l_thr)
l_thr.parent = ship_root
l_thr.location = (0.0, -2.5, 0.5)

l_key_data = bpy.data.lights.new("WC_KeyLight", type='AREA')
l_key_data.energy = 4200.0
l_key_data.color = (0.60, 0.85, 1.0)
l_key_data.size = 14.0
l_key = bpy.data.objects.new("WC_KeyLight", l_key_data)
link_to_foreground(l_key)
l_key.parent = ship_root
l_key.location = (-10.0, -4.0, 18.0)

l_rim_data = bpy.data.lights.new("WC_RimLight", type='AREA')
l_rim_data.energy = 3200.0
l_rim_data.color = wc_c2
l_rim_data.size = 10.0
l_rim = bpy.data.objects.new("WC_RimLight", l_rim_data)
link_to_foreground(l_rim)
l_rim.parent = ship_root
l_rim.location = (12.0, 14.0, 11.0)

# Camera setup
cam_data.lens = 24.0 if wc_mode in (0, 1) else 28.0
cam_data.clip_start = 0.1
cam_data.clip_end = 900.0

# Animate AG craft, camera, gantry FFT spectrum bars, and boost chevron glow
kf_step = 2 if total_f > 90 else 1
for f in range(1, total_f + 1):
    t_sec = (f - 1) / wc_fps
    s_ship = 18.0 + t_sec * wc_speed
    ps, fwds, rs, us = wc_track_frame(s_ship)
    lane_sway = 1.65 * math.sin(t_sec * 1.15 + clip_idx)
    hover_z = 1.05 + 0.16 * math.sin(t_sec * 5.2)
    ship_pos = ps + rs * lane_sway + us * hover_z
    ship_rot = mathutils.Matrix((rs, fwds, us)).transposed().to_4x4()
    sway_roll = math.radians(-14.0 * math.cos(t_sec * 1.15 + clip_idx))
    ship_q = (ship_rot @ mathutils.Matrix.Rotation(sway_roll, 4, 'Y')).to_quaternion()

    ship_root.location = ship_pos
    ship_root.rotation_mode = 'QUATERNION'
    ship_root.rotation_quaternion = ship_q
    ship_root.keyframe_insert('location', frame=f)
    ship_root.keyframe_insert('rotation_quaternion', frame=f)

    # Camera modes
    if wc_mode == 0:
        # Banking rear chase cam
        pc, _, rc, uc = wc_track_frame(s_ship - 12.0)
        pt, _, _, ut = wc_track_frame(s_ship + 22.0)
        cam_pos = pc + rc * (lane_sway * 0.55) + uc * 3.1
        cam_tgt = pt + ut * 2.5
        c_roll = -10.0 * math.cos(s_ship * wc_freq1 + wc_phase)
    elif wc_mode == 1:
        # Ultra-low nose POV ahead of craft
        pc, _, rc, uc = wc_track_frame(s_ship + 4.5)
        pt, _, _, ut = wc_track_frame(s_ship + 36.0)
        cam_pos = pc + rc * (lane_sway * 0.7) + uc * 1.45
        cam_tgt = pt + ut * 1.6
        c_roll = -14.0 * math.cos(s_ship * wc_freq1 + wc_phase)
    elif wc_mode == 2:
        # Dynamic side-wing sweep around craft
        side_s = 1.0 if (clip_idx % 2 == 0) else -1.0
        pc, _, rc, uc = wc_track_frame(s_ship - 5.5 + 3.0 * math.sin(t_sec * 0.7))
        cam_pos = pc + rc * (side_s * 5.4) + uc * 2.5
        cam_tgt = ship_pos + fwds * 6.0
        c_roll = side_s * 7.0
    else:
        # Sweeping high trackside gantry flyby
        pc, _, rc, uc = wc_track_frame(s_ship - 16.0)
        pt, _, _, ut = wc_track_frame(s_ship + 16.0)
        cam_pos = pc + rc * (3.8 * math.sin(t_sec * 0.5)) + uc * 5.8
        cam_tgt = pt + ut * 1.8
        c_roll = -6.0 * math.sin(t_sec * 0.5)

    direction = cam_tgt - cam_pos
    rq_cam = direction.to_track_quat('-Z', 'Y')
    local_z = rq_cam @ mathutils.Vector((0, 0, 1))
    rq_cam = mathutils.Quaternion(local_z, math.radians(c_roll)) @ rq_cam
    cam.location = cam_pos
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = rq_cam
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)

    # Pulse chevrons & gantry FFT bars every kf_step frames
    if (f == 1) or (f == total_f) or ((f - 1) % kf_step == 0):
        fi = min(total_f - 1, f - 1)
        hit = wc_hit_env[fi] if wc_midi else (0.5 + 0.5 * abs(math.sin(t_sec * 6.2)))
        em_chev.inputs['Strength'].default_value = 5.0 + 7.0 * hit
        em_chev.inputs['Strength'].keyframe_insert('default_value', frame=f)

        for bar_obj, bi, sg_pos in gantry_bars:
            if wc_midi:
                amp = 0.25 + 2.35 * wc_band_env[fi][bi] + 0.35 * abs(math.sin(t_sec * (3.5 + bi * 0.4) + sg_pos))
            else:
                amp = 0.45 + 2.25 * abs(math.sin(t_sec * (2.6 + bi * 0.55) + bi * 0.7 + sg_pos * 0.05))
            bar_obj.scale.z = max(0.25, amp)
            bar_obj.keyframe_insert('scale', index=2, frame=f)
'''
