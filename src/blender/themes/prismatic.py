#!/usr/bin/env python3
"""
Prismatic, Bismuth, Quartz, and Crystal theme
"""

def generate_scene(ctx: dict = None) -> str:
    return '''
scene.display.shading.background_color = (0.015, 0.01, 0.025)
scene.display.shading.cavity_ridge_factor = 1.35
scene.display.shading.cavity_valley_factor = 1.25
pr_mode = clip_idx % 3

col_indigo = (0.35, 0.15, 0.95, 1.0)
col_teal = (0.10, 0.95, 0.85, 1.0)
col_gold = (1.0, 0.85, 0.15, 1.0)
col_magenta = (1.0, 0.12, 0.65, 1.0)
col_crystal = (0.92, 0.96, 1.0, 1.0)
c_list = [col_indigo, col_teal, col_gold, col_magenta]

pr_rnd = random.Random(c_seed * 53 + 101)

# Determine flight distance & corridor boundaries
if pr_mode == 2:
    start_y = -12.0
    travel_dist = max(32.0, 18.0 + 15.0 * speed_factor + (total_f / 30.0) * 4.0)
    end_y = start_y + travel_dist
    corridor_min_y = min(-25.0, start_y - 14.0)
    corridor_max_y = max(85.0, end_y + 45.0)
else:
    corridor_min_y = -25.0
    corridor_max_y = 55.0

# 1. Bismuth Hopper Crystal Terraces along entire corridor
cur_y = corridor_min_y + 4.0
h_idx = 0
while cur_y < corridor_max_y:
    side = -1.0 if (h_idx % 2 == 0) else 1.0
    hx = side * pr_rnd.uniform(3.0, 4.8)
    hy = cur_y + pr_rnd.uniform(-1.5, 1.5)
    hz = pr_rnd.uniform(-1.0, 0.4)
    hrot = pr_rnd.uniform(0.0, math.pi * 2.0)
    num_steps = pr_rnd.randint(6, 8)
    step_width = pr_rnd.uniform(1.8, 2.5)

    for s in range(num_steps):
        w = step_width * (1.0 - s * 0.11)
        h = 0.22
        z = hz + s * h
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx, hy, z))
        step = bpy.context.active_object
        link_to_foreground(step)
        step.scale = (w, w, h)
        step.rotation_euler = (0.0, 0.0, hrot + s * 0.04)
        step.color = c_list[(h_idx + s) % len(c_list)]
        mod = step.modifiers.new("Bevel", "BEVEL")
        mod.width = 0.04

    # Occasional central low stepped platform along corridor floor
    if pr_rnd.random() < 0.35 and abs(hy) > 3.0:
        cx_plat = pr_rnd.uniform(-0.8, 0.8)
        cz_plat = -1.6
        for s in range(4):
            w = 1.4 * (1.0 - s * 0.14)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx_plat, hy, cz_plat + s * 0.18))
            plat_s = bpy.context.active_object
            link_to_foreground(plat_s)
            plat_s.scale = (w, w, 0.18)
            plat_s.color = c_list[(h_idx + s + 2) % len(c_list)]
            mod = plat_s.modifiers.new("Bevel", "BEVEL")
            mod.width = 0.03

    cur_y += 8.0
    h_idx += 1

# 2. Gemstone Polyhedra with Counter-Rotating Wireframe Cages
gem_pairs = [
    (col_crystal, col_teal),
    (col_gold, col_magenta),
    (col_teal, col_indigo),
    (col_magenta, col_gold),
    (col_indigo, col_crystal),
    (col_crystal, col_gold),
]

# Mode 0 & 1 center at Y=0; Mode 2 encounters gems spaced along the flight corridor
if pr_mode == 2:
    gem_y_positions = []
    gy = corridor_min_y + 8.0
    while gy < corridor_max_y - 8.0:
        gem_y_positions.append(gy)
        gy += 18.0
else:
    gem_y_positions = [-16.0, 0.0, 18.0]

for g_i, gy in enumerate(gem_y_positions):
    c_core, c_wire = gem_pairs[g_i % len(gem_pairs)]
    is_center = (abs(gy) < 3.0)
    gx = 0.0 if is_center else pr_rnd.uniform(-1.2, 1.2)
    gz = 1.2 if is_center else pr_rnd.uniform(0.9, 1.8)
    g_radius = 2.1 if is_center else pr_rnd.uniform(1.4, 1.9)
    subd = 1 if (g_i % 2 == 0) else 0

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subd, radius=g_radius, location=(gx, gy, gz))
    gem = bpy.context.active_object
    link_to_foreground(gem)
    gem.color = c_core
    mod_g = gem.modifiers.new("Bevel", "BEVEL")
    mod_g.width = 0.06

    rot_speed_x = math.radians(120 * speed_factor) * (1 if g_i % 2 == 0 else -1)
    rot_speed_y = math.radians(180 * speed_factor)
    rot_speed_z = math.radians(90 * speed_factor)
    keyframe_ease_in(
        gem, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (rot_speed_x, rot_speed_y, rot_speed_z)
    )

    wire_gem = gem.copy()
    wire_gem.data = gem.data.copy()
    foreground_col.objects.link(wire_gem)
    wire_gem.color = c_wire
    wire_gem.scale = (1.14, 1.14, 1.14)
    mod_gw = wire_gem.modifiers.new("Wire", "WIREFRAME")
    mod_gw.thickness = 0.045
    mod_gw.use_replace = True
    keyframe_ease_in(
        wire_gem, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (-rot_speed_x, -rot_speed_y, -rot_speed_z)
    )

# 3. Amphitheater & Corridor Quartz Crystal Shards & Obelisks
# Central ring for Mode 0 & 1
for p_i in range(32):
    ang = p_i * (2.0 * math.pi / 32)
    dist = pr_rnd.uniform(3.5, 7.2)
    px = dist * math.cos(ang)
    py = dist * math.sin(ang)
    pz = pr_rnd.uniform(-1.5, 4.2)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=pr_rnd.uniform(0.18, 0.42), depth=pr_rnd.uniform(1.2, 2.4), location=(px, py, pz))
    shard = bpy.context.active_object
    link_to_foreground(shard)
    shard.color = pr_rnd.choice([col_indigo, col_teal, col_gold, col_magenta])
    rot_s = (pr_rnd.uniform(-1.0, 1.0), pr_rnd.uniform(-1.0, 1.0), pr_rnd.uniform(0, math.pi*2))
    keyframe_ease_in(
        shard, 'rotation_euler',
        rot_s,
        (rot_s[0] + math.radians(180 * speed_factor), rot_s[1] + math.radians(120 * speed_factor), rot_s[2])
    )

# Corridor crystal walls lining the flight path
num_corridor_shards = max(60, int((corridor_max_y - corridor_min_y) * 1.1))
for s_i in range(num_corridor_shards):
    c_side = -1.0 if (s_i % 2 == 0) else 1.0
    sx = c_side * pr_rnd.uniform(2.2, 6.8)
    sy = pr_rnd.uniform(corridor_min_y, corridor_max_y)
    sz = pr_rnd.uniform(-1.4, 4.0)
    s_depth = pr_rnd.uniform(1.6, 5.0)
    s_rad = pr_rnd.uniform(0.2, 0.48)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=s_rad, depth=s_depth, location=(sx, sy, sz))
    c_shard = bpy.context.active_object
    link_to_foreground(c_shard)
    c_shard.color = pr_rnd.choice([col_indigo, col_teal, col_gold, col_magenta, col_crystal])
    tilt_x = pr_rnd.uniform(-0.6, 0.6)
    tilt_y = pr_rnd.uniform(-0.5, 0.5)
    tilt_z = -c_side * pr_rnd.uniform(0.2, 0.8)
    keyframe_ease_in(
        c_shard, 'rotation_euler',
        (tilt_x, tilt_y, tilt_z),
        (tilt_x + math.radians(160 * speed_factor), tilt_y + math.radians(100 * speed_factor), tilt_z)
    )

# 4. Faceted crystal bedrock wireframe grid
c_len = (corridor_max_y - corridor_min_y) + 30.0
c_mid_y = (corridor_min_y + corridor_max_y) / 2.0
bpy.ops.mesh.primitive_grid_add(x_subdivisions=14, y_subdivisions=max(12, int(c_len / 3.0)), size=1.0, location=(0.0, c_mid_y, -1.8))
bedrock = bpy.context.active_object
link_to_foreground(bedrock)
bedrock.scale = (18.0, c_len, 1.0)
bedrock.color = (0.20, 0.10, 0.40, 1.0)
mod_br = bedrock.modifiers.new("Wire", "WIREFRAME")
mod_br.thickness = 0.035
mod_br.use_replace = True

# 5. Background Crystal Sparkle Starfield
make_starfield(count=2200, min_dist=24.0, max_dist=75.0, corridor_mode=True, seed=c_seed * 47 + 203)

cam_data.lens_unit = 'MILLIMETERS'
if pr_mode == 0:
    cam_data.lens = 32.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        c_ang = math.radians(35) + tau * math.radians(140.0 * speed_factor)
        dist = 9.5 - 3.5 * tau
        cam.location = (dist * math.cos(c_ang), dist * math.sin(c_ang), 5.5 - 2.8 * tau)
        target.location = (0.0, 0.0, 0.8)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)
elif pr_mode == 1:
    cam_data.lens = 38.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        c_ang = tau * math.radians(190.0 * speed_factor)
        cam.location = (7.5 * math.cos(c_ang), 7.5 * math.sin(c_ang), 2.2 + 1.5 * math.sin(tau * math.pi * 2.0))
        target.location = (0.0, 0.0, 1.2)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)
else:
    cam_data.lens = 28.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        cam.location = (2.2 * math.cos(tau * math.pi * 3.0), y_val, 1.8 + 0.9 * math.sin(tau * math.pi * 2.0))
        target.location = (0.0, y_val + 6.5, 1.2)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)

con = cam.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'

'''
