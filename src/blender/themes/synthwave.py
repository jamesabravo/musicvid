#!/usr/bin/env python3
"""
Synthwave, Retrowave, Neon Grid, and Horizon Sun theme
"""

def generate_scene(ctx: dict = None) -> str:
    return '''
scene.display.shading.background_color = (0.015, 0.005, 0.035)
sw_mode = clip_idx % 4

# Procedural terrain grid
bm = bmesh.new()
gx_count = 36
gy_count = 55
dx = 1.6
dy = 1.5
verts = []
for j in range(gy_count):
    y = j * dy
    row = []
    for i in range(gx_count):
        x = (i - gx_count / 2.0) * dx
        dist_x = abs(x)
        z = 0.0
        if dist_x > 8.0:
            z = (dist_x - 8.0) * 0.45 * (math.sin(x * 0.35) * math.cos(y * 0.2) + 0.8)
        row.append(bm.verts.new((x, y, z)))
    verts.append(row)
for j in range(gy_count - 1):
    for i in range(gx_count - 1):
        bm.faces.new([verts[j][i], verts[j][i+1], verts[j+1][i+1], verts[j+1][i]])
grid_mesh = bpy.data.meshes.new("SynthGrid")
bm.to_mesh(grid_mesh)
bm.free()
grid_obj = bpy.data.objects.new("SynthGrid", grid_mesh)
foreground_col.objects.link(grid_obj)
grid_obj.color = (1.0, 0.05, 0.58, 1.0)
mod_w = grid_obj.modifiers.new("Wire", "WIREFRAME")
mod_w.thickness = 0.045
mod_w.use_replace = True

# Central Neon Highway Lines
road_mesh = bpy.data.meshes.new("RoadLines")
bm_r = bmesh.new()
for rx in [-0.9, 0.9]:
    for rj in range(gy_count):
        bm_r.verts.new((rx, rj * dy, 0.04))
bm_r.to_mesh(road_mesh)
bm_r.free()
road_obj = bpy.data.objects.new("RoadLines", road_mesh)
foreground_col.objects.link(road_obj)
road_obj.color = (0.0, 0.95, 1.0, 1.0)
mod_rw = road_obj.modifiers.new("Skin", "WIREFRAME")
mod_rw.thickness = 0.08

# Sliced Synthwave Sun at Horizon
sun_y = 65.0
sun_z = 13.5
sun_r = 11.5
num_slices = 18
sun_root = bpy.data.objects.new("SunRoot", None)
celestial_col.objects.link(sun_root)
sun_root.location = (0.0, sun_y, sun_z)
for s_i in range(num_slices):
    t0 = s_i / float(num_slices)
    t1 = (s_i + 0.72) / float(num_slices)
    z0 = -sun_r + t0 * (sun_r * 2.0)
    z1 = -sun_r + t1 * (sun_r * 2.0)
    if abs(z0) < sun_r and abs(z1) < sun_r:
        rx0 = math.sqrt(max(0.01, sun_r**2 - z0**2))
        rx1 = math.sqrt(max(0.01, sun_r**2 - z1**2))
        bm_s = bmesh.new()
        v1 = bm_s.verts.new((-rx0, 0.0, z0))
        v2 = bm_s.verts.new((rx0, 0.0, z0))
        v3 = bm_s.verts.new((rx1, 0.0, z1))
        v4 = bm_s.verts.new((-rx1, 0.0, z1))
        bm_s.faces.new([v1, v2, v3, v4])
        sm = bpy.data.meshes.new("SunSlice_" + str(s_i))
        bm_s.to_mesh(sm)
        bm_s.free()
        so = bpy.data.objects.new("SunSlice_" + str(s_i), sm)
        celestial_col.objects.link(so)
        so.parent = sun_root
        col_t = s_i / float(num_slices)
        so.color = (1.0, 0.90 * (1.0 - col_t) + 0.12 * col_t, 0.10 * (1.0 - col_t) + 0.65 * col_t, 1.0)

# Skyline Towers along the Horizon
rnd = random.Random(c_seed * 47 + 101)
for b_i in range(26):
    bx = rnd.choice([-1, 1]) * rnd.uniform(9.0, 26.0)
    by = rnd.uniform(42.0, 62.0)
    bw = rnd.uniform(1.8, 3.4)
    bh = rnd.uniform(4.0, 15.0)
    bpy.ops.mesh.primitive_cube_add(location=(bx, by, bh * 0.5))
    tower = bpy.context.active_object
    link_to_foreground(tower)
    tower.scale = (bw * 0.5, bw * 0.5, bh * 0.5)
    tower.color = (0.05, 0.85, 1.0, 1.0)
    mod_tw = tower.modifiers.new("Wire", "WIREFRAME")
    mod_tw.thickness = 0.08
    mod_tw.use_replace = True

# Camera Animation across 4 Archetypes:
drive_dist = 24.0 + 20.0 * speed_factor
cam_data.lens_unit = 'MILLIMETERS'

if sw_mode == 0:
    # Mode 0: Highway Cruise
    cam_data.lens = 22.0
    start_y = -6.0
    end_y = start_y + drive_dist
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        x_sway = 0.6 * math.sin(tau * math.pi * 3.0)
        cam.location = (x_sway, y_val, 2.2)
        cam.rotation_euler = (math.radians(82), 0.0, math.radians(-x_sway * 4.0))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif sw_mode == 1:
    # Mode 1: Mountain Ridge Bank
    cam_data.lens = 26.0
    side = rnd.choice([-1, 1])
    start_y = 2.0
    end_y = start_y + drive_dist * 1.15
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        cam.location = (side * (12.0 - 3.0 * tau), y_val, 5.5 - 1.5 * tau)
        cam.rotation_euler = (math.radians(78), math.radians(-side * 18.0), math.radians(-side * 22.0 * (1.0 - tau * 0.5)))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif sw_mode == 2:
    # Mode 2: Cityscape Slalom
    cam_data.lens = 20.0
    start_y = 12.0
    end_y = start_y + drive_dist * 1.1
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        x_val = 6.5 * math.sin(tau * math.pi * 2.5)
        roll_val = -x_val * 2.8
        cam.location = (x_val, y_val, 2.8 + 0.8 * math.cos(tau * math.pi * 4.0))
        cam.rotation_euler = (math.radians(80), math.radians(roll_val * 0.5), math.radians(-x_val * 2.2))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

else:
    # Mode 3: Sunset Pullback
    cam_data.lens = 18.0
    start_y = 38.0
    end_y = 0.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * (tau ** 1.3)
        cam.location = (0.0, y_val, 4.2 - 1.8 * tau)
        cam.rotation_euler = (math.radians(84 - 2.0 * tau), 0.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

'''
