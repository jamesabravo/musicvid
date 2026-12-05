#!/usr/bin/env python3
"""
Spectrum Monolith Cityscape Theme:
Endless cyberpunk metropolis canyon where skyscraper monoliths act as 3D frequency equalizer bars,
pulsing at rhythmic heights with glowing wireframe contours, neon reflections, and low-angle camera fly-throughs.
"""

def generate_scene(ctx: dict = None) -> str:
    return '''
scene.display.shading.light = 'FLAT'
scene.display.shading.background_color = (0.012, 0.006, 0.025)
sc_mode = clip_idx % 4
sc_rnd = random.Random(c_seed * 137 + 77)

# Cityscape Cyber Palettes (Cyan, Hot Magenta, Electric Purple, Acid Green)
col_cyan = (0.05, 0.95, 1.0, 1.0)
col_magenta = (1.0, 0.08, 0.65, 1.0)
col_purple = (0.55, 0.12, 1.0, 1.0)
col_amber = (1.0, 0.75, 0.1, 1.0)
col_green = (0.15, 1.0, 0.45, 1.0)
col_dark_bldg = (0.02, 0.02, 0.04, 1.0)

def sc_wire(obj, thickness=0.06):
    mod = obj.modifiers.new("Wire", "WIREFRAME")
    mod.thickness = thickness
    mod.use_replace = True
    return mod

# 1. Ground Grid / Reflective Wet Asphalt Highway Floor
grid_bm = bmesh.new()
road_len = 160.0
road_w = 40.0
gx_steps = 20
gy_steps = 40
dx = road_w / float(gx_steps)
dy = road_len / float(gy_steps)

g_verts = []
for j in range(gy_steps + 1):
    y = -20.0 + j * dy
    row = []
    for i in range(gx_steps + 1):
        x = -road_w * 0.5 + i * dx
        z = -0.1
        row.append(grid_bm.verts.new((x, y, z)))
    g_verts.append(row)

for j in range(gy_steps):
    for i in range(gx_steps):
        grid_bm.faces.new([g_verts[j][i], g_verts[j][i + 1], g_verts[j + 1][i + 1], g_verts[j + 1][i]])

grid_mesh = bpy.data.meshes.new("CityGridMesh")
grid_bm.to_mesh(grid_mesh)
grid_bm.free()
grid_obj = bpy.data.objects.new("CityGrid", grid_mesh)
foreground_col.objects.link(grid_obj)
grid_obj.color = (0.08, 0.03, 0.18, 1.0)
sc_wire(grid_obj, 0.035)

# Center Highway Light Ribbons (Dual glowing neon lane dividers)
ribbon_mesh = bpy.data.meshes.new("RoadRibbons")
r_bm = bmesh.new()
for rx in [-1.5, 1.5]:
    for rj in range(gy_steps + 1):
        r_bm.verts.new((rx, -20.0 + rj * dy, 0.02))
r_bm.to_mesh(ribbon_mesh)
r_bm.free()
ribbon_obj = bpy.data.objects.new("RoadRibbons", ribbon_mesh)
foreground_col.objects.link(ribbon_obj)
ribbon_obj.color = col_cyan
sc_wire(ribbon_obj, 0.075)

# 2. Equalizer Skyscraper Monoliths along the Boulevard Canyon
# Arranged in left and right banks, staggered like multi-band frequency analyzers
num_rows = 18
cols_per_side = 4
monolith_spacing_y = 6.8
monolith_spacing_x = 4.5
base_offset_x = 7.6  # Wide canyon boulevard to ensure wide camera clearances

monolith_objs = []
freq_bands = []

for side in [-1, 1]:
    for c_i in range(cols_per_side):
        x_base = side * (base_offset_x + c_i * monolith_spacing_x)
        for r_i in range(num_rows):
            y_base = -15.0 + r_i * monolith_spacing_y
            bw = sc_rnd.uniform(2.2, 3.4)
            bd = sc_rnd.uniform(2.8, 4.2)
            base_h = sc_rnd.uniform(3.0, 7.0)
            
            # Frequency tier: low bass near center road, mid/high frequencies moving outward
            band_idx = c_i * num_rows + r_i
            freq_speed = 1.8 + (band_idx % 7) * 0.95
            freq_amp = sc_rnd.uniform(3.5, 10.5)
            freq_phase = sc_rnd.uniform(0.0, math.pi * 2.0)
            freq_bands.append((freq_speed, freq_amp, freq_phase, base_h))
            
            # Solid inner core tower
            bpy.ops.mesh.primitive_cube_add(location=(x_base, y_base, base_h * 0.5))
            bldg = bpy.context.active_object
            link_to_foreground(bldg)
            bldg.name = f"Bldg_{side}_{c_i}_{r_i}"
            bldg.scale = (bw * 0.5, bd * 0.5, base_h * 0.5)
            bldg.color = col_dark_bldg
            
            # Wireframe glowing contour outer cage
            bpy.ops.mesh.primitive_cube_add(location=(x_base, y_base, base_h * 0.5))
            cage = bpy.context.active_object
            link_to_foreground(cage)
            cage.name = f"Cage_{side}_{c_i}_{r_i}"
            cage.scale = (bw * 0.51, bd * 0.51, base_h * 0.51)
            
            # Alternating cyber palette based on column/frequency band
            if c_i == 0:
                cage.color = col_cyan
            elif c_i == 1:
                cage.color = col_magenta
            elif c_i == 2:
                cage.color = col_purple
            else:
                cage.color = col_green if (r_i % 2 == 0) else col_amber
                
            sc_wire(cage, 0.055)
            monolith_objs.append((bldg, cage, x_base, y_base, bw, bd, base_h, len(freq_bands) - 1))

# 3. Animate Monolith Equalizer Bouncing across frames
for f in range(1, total_f + 1):
    t_sec = (f - 1) / float(max(1, scene.render.fps))
    for bldg, cage, bx, by, bw, bd, base_h, f_idx in monolith_objs:
        f_spd, f_amp, f_phs, b_h = freq_bands[f_idx]
        # Multi-harmonic audio equalizer bounce
        pulse = abs(math.sin(t_sec * f_spd * 3.5 + f_phs) * math.cos(t_sec * 2.1 + f_phs * 0.5))
        pulse_sub = 0.35 * abs(math.sin(t_sec * 8.2 + f_phs * 2.0))
        cur_h = max(1.8, b_h + (f_amp * (pulse + pulse_sub)))
        
        bldg.location = (bx, by, cur_h * 0.5)
        bldg.scale = (bw * 0.5, bd * 0.5, cur_h * 0.5)
        bldg.keyframe_insert('location', frame=f)
        bldg.keyframe_insert('scale', frame=f)
        
        cage.location = (bx, by, cur_h * 0.5)
        cage.scale = (bw * 0.51, bd * 0.51, cur_h * 0.51)
        cage.keyframe_insert('location', frame=f)
        cage.keyframe_insert('scale', frame=f)

# 4. Distant Horizon Equalizer Skyline Backdrop
sky_count = 22
sky_rnd = random.Random(c_seed * 43 + 99)
for s_i in range(sky_count):
    sx = (s_i - sky_count * 0.5) * 5.5
    sy = 125.0 + sky_rnd.uniform(-8.0, 15.0)
    sw = sky_rnd.uniform(3.0, 6.0)
    sh = sky_rnd.uniform(18.0, 38.0)
    bpy.ops.mesh.primitive_cube_add(location=(sx, sy, sh * 0.5))
    sb = bpy.context.active_object
    link_to_celestial(sb)
    sb.scale = (sw * 0.5, sw * 0.5, sh * 0.5)
    sb.color = (0.04, 0.08, 0.22, 1.0)
    sc_wire(sb, 0.04)

# 5. Dynamic Camera Fly-through
cam_data.lens_unit = 'MILLIMETERS'
fly_dist = 48.0 + 35.0 * speed_factor

if sc_mode == 0:
    # Mode 0: Canyon Boulevard Cruise (low-angle street fly-through looking up at pulsing towers)
    cam_data.lens = 19.0
    start_y = -10.0
    end_y = start_y + fly_dist
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        x_val = 1.4 * math.sin(tau * math.pi * 3.0)
        z_val = 2.4 + 0.5 * math.sin(tau * math.pi * 4.0)
        roll = -x_val * 4.0
        cam.location = (x_val, y_val, z_val)
        cam.rotation_euler = (math.radians(85), math.radians(roll), math.radians(-x_val * 3.5))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif sc_mode == 1:
    # Mode 1: Rooftop Skim (banking cleanly above the tops of pulsing monoliths)
    cam_data.lens = 24.0
    side = sc_rnd.choice([-1, 1])
    start_y = -5.0
    end_y = start_y + fly_dist * 1.15
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        x_val = side * (10.5 + 1.5 * math.sin(tau * math.pi * 2.5))
        z_val = 18.5 - 1.5 * tau
        cam.location = (x_val, y_val, z_val)
        cam.rotation_euler = (math.radians(68), math.radians(-side * 12.0), math.radians(-side * 15.0))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif sc_mode == 2:
    # Mode 2: Center Chasm Slalom (weaving smoothly through the wide canyon without clipping blocks)
    cam_data.lens = 20.0
    start_y = 0.0
    end_y = start_y + fly_dist * 1.15
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        # Bounded weave: max x is 2.2, well clear of building inner bounds (~5.9)
        x_val = 2.2 * math.sin(tau * math.pi * 3.0)
        roll = -x_val * 3.2
        cam.location = (x_val, y_val, 4.2 + 0.8 * math.cos(tau * math.pi * 4.0))
        cam.rotation_euler = (math.radians(83), math.radians(roll * 0.5), math.radians(-x_val * 2.2))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

else:
    # Mode 3: Dramatic Low-Angle Rise (ascending slowly as the megalopolis stretches into infinity)
    cam_data.lens = 17.0
    start_y = -8.0
    end_y = start_y + fly_dist * 0.85
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        z_val = 1.8 + 12.0 * (tau ** 1.3)
        cam.location = (0.0, y_val, z_val)
        cam.rotation_euler = (math.radians(88 - 14.0 * tau), 0.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

'''
