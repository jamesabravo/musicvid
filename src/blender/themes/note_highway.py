#!/usr/bin/env python3
"""
3D MIDI Note Highway Theme:
Retro-futuristic synthwave laser highway stretching into deep space.
Musical notes stream down multi-track lanes as 3D glowing neon crystal slabs and prisms,
crossing a glowing strike-line threshold with dynamic rhythm game camera perspectives.
Supports real MIDI note_spans synchronization and overhead, underneath, and 360° orbital views.
"""


def generate_scene(ctx: dict = None) -> str:
    midi_notes_repr = repr((ctx or {}).get("midi_notes"))
    return f'''
scene.display.shading.light = 'FLAT'
scene.display.shading.background_color = (0.015, 0.005, 0.032)
nh_mode_order = [3, 0, 4, 6, 5, 1, 7, 2]
nh_mode = nh_mode_order[clip_idx % len(nh_mode_order)]
nh_rnd = random.Random(c_seed * 191 + 53)
midi_notes_data = {midi_notes_repr}

# Vibrant 5-Lane Note Palettes (Cyan, Green, Amber/Yellow, Red/Magenta, Electric Violet)
lane_colors = [
    (0.08, 0.95, 1.0, 1.0),   # Lane 0: Electric Cyan
    (0.18, 1.0, 0.42, 1.0),   # Lane 1: Neon Lime Green
    (1.0, 0.85, 0.12, 1.0),   # Lane 2: Bright Amber Gold
    (1.0, 0.12, 0.58, 1.0),   # Lane 3: Hot Magenta / Crimson
    (0.68, 0.22, 1.0, 1.0),   # Lane 4: Royal Violet / Purple
]
col_rail = (0.25, 0.95, 1.0, 1.0)
col_strike = (1.0, 1.0, 1.0, 1.0)

def nh_wire(obj, thickness=0.055):
    mod = obj.modifiers.new("Wire", "WIREFRAME")
    mod.thickness = thickness
    mod.use_replace = True
    return mod

def nh_set_fcurve_interp(obj, data_path, interp_mode):
    if not (obj.animation_data and obj.animation_data.action):
        return
    for fc in _get_action_fcurves(obj.animation_data.action):
        if fc.data_path == data_path:
            for kp in fc.keyframe_points:
                kp.interpolation = interp_mode
            fc.update()

def nh_aim_cam_at(cam_pos, target_pt):
    direction = mathutils.Vector(target_pt) - mathutils.Vector(cam_pos)
    return direction.to_track_quat('-Z', 'Y').to_euler()

# 1. Multi-Track Laser Highway Road Surface (see-through wireframe grid for underneath/orbital views)
num_lanes = 5
lane_width = 2.2
road_width = num_lanes * lane_width
y_min_road = -20.0
y_max_road = 200.0
road_len = y_max_road - y_min_road
gy_count = 55
dy = road_len / float(gy_count)

road_bm = bmesh.new()
road_verts = []
for j in range(gy_count + 1):
    y = y_min_road + j * dy
    row = []
    for i in range(num_lanes + 1):
        x = -road_width * 0.5 + i * lane_width
        row.append(road_bm.verts.new((x, y, 0.0)))
    road_verts.append(row)

for j in range(gy_count):
    for i in range(num_lanes):
        road_bm.faces.new([road_verts[j][i], road_verts[j][i + 1], road_verts[j + 1][i + 1], road_verts[j + 1][i]])

road_mesh = bpy.data.meshes.new("HighwayRoadMesh")
road_bm.to_mesh(road_mesh)
road_bm.free()
road_obj = bpy.data.objects.new("HighwayRoad", road_mesh)
foreground_col.objects.link(road_obj)
road_obj.color = (0.06, 0.02, 0.12, 1.0)
nh_wire(road_obj, 0.03)

# Glowing Lane Divider Rails & Edge Barriers (quad strips so WIREFRAME modifier renders crisp rails)
rails_bm = bmesh.new()
for i in range(num_lanes + 1):
    rx = -road_width * 0.5 + i * lane_width
    half_r = 0.06 if (i == 0 or i == num_lanes) else 0.032
    prev_l = None
    prev_r = None
    for j in range(gy_count + 1):
        ry = y_min_road + j * dy
        vl = rails_bm.verts.new((rx - half_r, ry, 0.05))
        vr = rails_bm.verts.new((rx + half_r, ry, 0.05))
        if prev_l is not None:
            rails_bm.faces.new([prev_l, prev_r, vr, vl])
        prev_l, prev_r = vl, vr
rails_mesh = bpy.data.meshes.new("HighwayRailsMesh")
rails_bm.to_mesh(rails_mesh)
rails_bm.free()
rails_obj = bpy.data.objects.new("HighwayRails", rails_mesh)
foreground_col.objects.link(rails_obj)
rails_obj.color = col_rail
nh_wire(rails_obj, 0.055)

# Glowing Strike Line / Target Receptor Bar across the highway
bpy.ops.mesh.primitive_cube_add(location=(0.0, 0.0, 0.08))
strike_obj = bpy.context.active_object
link_to_foreground(strike_obj)
strike_obj.name = "StrikeBar"
strike_obj.scale = (road_width * 0.52, 0.22, 0.06)
strike_obj.color = (1.0, 0.95, 0.85, 1.0)
nh_wire(strike_obj, 0.08)

# Target Receptor Rings on each lane at the strike line
receptor_objs = []
for l_idx in range(num_lanes):
    lx = -road_width * 0.5 + (l_idx + 0.5) * lane_width
    bpy.ops.mesh.primitive_cylinder_add(radius=lane_width * 0.38, depth=0.1, location=(lx, 0.0, 0.06))
    rec = bpy.context.active_object
    link_to_foreground(rec)
    rec.name = f"Receptor_{{l_idx}}"
    rec.color = lane_colors[l_idx % len(lane_colors)]
    nh_wire(rec, 0.05)
    receptor_objs.append(rec)

# 2. Flanking Cyber Pylons / Light Towers along the highway flanks
pylon_count = 20
for side in [-1, 1]:
    px = side * (road_width * 0.5 + 4.5)
    for p_i in range(pylon_count):
        py = -15.0 + p_i * 11.0
        ph = 6.0 + 3.0 * math.sin(p_i * 0.7)
        bpy.ops.mesh.primitive_cube_add(location=(px, py, ph * 0.5))
        pylon = bpy.context.active_object
        link_to_foreground(pylon)
        pylon.scale = (0.5, 0.5, ph * 0.5)
        pylon.color = col_rail if (p_i % 2 == 0) else (1.0, 0.1, 0.7, 1.0)
        nh_wire(pylon, 0.06)

# 3. 3D Note Slabs Streaming Down the Lanes (Real MIDI notes when provided, else procedural)
fps_val = float(max(1, scene.render.fps))
clip_dur_sec = (total_f - 1) / fps_val
stream_speed = 32.0 + 24.0 * speed_factor

note_specs = []
if midi_notes_data is not None:
    for item in midi_notes_data:
        rel_s = float(item[0])
        rel_e = float(item[1])
        lane_i = int(item[2]) % num_lanes
        vel_f = float(item[3])
        note_specs.append((rel_s, rel_e, lane_i, vel_f))
else:
    num_note_waves = 48
    for w_i in range(num_note_waves):
        base_spawn_y = 10.0 + w_i * 4.2
        pattern_roll = nh_rnd.random()
        if pattern_roll < 0.40:
            active_lanes = [nh_rnd.randint(0, num_lanes - 1)]
        elif pattern_roll < 0.75:
            l1 = nh_rnd.randint(0, num_lanes - 1)
            l2 = (l1 + nh_rnd.choice([1, 2, 3])) % num_lanes
            active_lanes = [l1, l2]
        else:
            active_lanes = [0, 2, 4] if (w_i % 2 == 0) else [1, 2, 3]
        proc_len = 1.2 if (w_i % 4 != 0) else 3.2
        rel_s = (base_spawn_y - proc_len * 0.5) / stream_speed
        rel_e = rel_s + proc_len / stream_speed
        for lane_i in active_lanes:
            note_specs.append((rel_s, rel_e, lane_i, 0.85))

# Shared unit cube mesh for fast instancing without O(N^2) primitive_cube_add ops
_cube_bm = bmesh.new()
bmesh.ops.create_cube(_cube_bm, size=2.0)
base_cube_mesh = bpy.data.meshes.new("NoteUnitCube")
_cube_bm.to_mesh(base_cube_mesh)
_cube_bm.free()

y_vis_min = -22.0
y_vis_max = 205.0
lane_active_spans = [[] for _ in range(num_lanes)]

def nh_animate_note_slab(obj, lx, y_a, y_b, cur_z, f_a, f_b):
    obj.location = (lx, y_a, cur_z)
    obj.keyframe_insert('location', frame=f_a)
    if f_b != f_a:
        obj.location = (lx, y_b, cur_z)
        obj.keyframe_insert('location', frame=f_b)
        nh_set_fcurve_interp(obj, 'location', 'LINEAR')

    if f_a > 1 or f_b < total_f:
        for prop in ('hide_render', 'hide_viewport'):
            if f_a > 1:
                setattr(obj, prop, True)
                obj.keyframe_insert(prop, frame=1)
                setattr(obj, prop, False)
                obj.keyframe_insert(prop, frame=f_a)
            else:
                setattr(obj, prop, False)
                obj.keyframe_insert(prop, frame=1)
            if f_b < total_f:
                setattr(obj, prop, False)
                obj.keyframe_insert(prop, frame=f_b)
                setattr(obj, prop, True)
                obj.keyframe_insert(prop, frame=f_b + 1)
            nh_set_fcurve_interp(obj, prop, 'CONSTANT')

for n_idx, (rel_s, rel_e, lane, vel) in enumerate(note_specs):
    dur_s = max(0.08, rel_e - rel_s)
    lane_active_spans[lane].append((rel_s, rel_s + dur_s))

    note_len = max(0.75, dur_s * stream_speed)
    spawn_y = rel_s * stream_speed + note_len * 0.5

    t_enter = (spawn_y - note_len * 0.5 - y_vis_max) / stream_speed
    t_exit = (spawn_y + note_len * 0.5 - y_vis_min) / stream_speed
    if t_exit < 0.0 or t_enter > clip_dur_sec:
        continue

    f_a = max(1, int(math.floor(t_enter * fps_val)) + 1)
    f_b = min(total_f, int(math.ceil(t_exit * fps_val)) + 1)
    if f_b <= f_a and total_f >= 2:
        f_b = min(total_f, f_a + 1)
        if f_b == f_a:
            f_a = max(1, f_b - 1)

    t_a = (f_a - 1) / fps_val
    t_b = (f_b - 1) / fps_val
    y_a = spawn_y - t_a * stream_speed
    y_b = spawn_y - t_b * stream_speed

    lx = -road_width * 0.5 + (lane + 0.5) * lane_width
    vel_c = min(1.0, max(0.15, vel))
    z_half = 0.20 + 0.16 * vel_c
    cur_z = 0.14 + z_half
    bright = 0.68 + 0.32 * vel_c
    lc = lane_colors[lane % len(lane_colors)]

    n_core = bpy.data.objects.new(f"NoteCore_{{n_idx}}", base_cube_mesh)
    foreground_col.objects.link(n_core)
    n_core.scale = (lane_width * 0.40, note_len * 0.5, z_half)
    n_core.color = (0.05, 0.02, 0.08, 1.0)
    nh_animate_note_slab(n_core, lx, y_a, y_b, cur_z, f_a, f_b)

    n_cage = bpy.data.objects.new(f"NoteCage_{{n_idx}}", base_cube_mesh)
    foreground_col.objects.link(n_cage)
    n_cage.scale = (lane_width * 0.42, note_len * 0.52, z_half + 0.04)
    n_cage.color = (lc[0] * bright, lc[1] * bright, lc[2] * bright, 1.0)
    nh_wire(n_cage, 0.065)
    nh_animate_note_slab(n_cage, lx, y_a, y_b, cur_z, f_a, f_b)

# Pulse target receptor rings & strike bar when notes cross y = 0
for f in range(1, total_f + 1):
    t_sec = (f - 1) / fps_val
    any_hit = False
    for l_idx, rec in enumerate(receptor_objs):
        is_hit = any(st <= t_sec <= en for st, en in lane_active_spans[l_idx])
        if is_hit:
            any_hit = True
            rec.scale = (1.28, 1.28, 2.2)
        else:
            rec.scale = (1.0, 1.0, 1.0)
        rec.keyframe_insert('scale', frame=f)
    if any_hit:
        strike_obj.scale = (road_width * 0.52, 0.28, 0.09)
    else:
        strike_obj.scale = (road_width * 0.52, 0.22, 0.06)
    strike_obj.keyframe_insert('scale', frame=f)

# 4. Sliced Horizon Sun at the Vanishing Point
sun_dist = 175.0
sun_rad = 28.0
num_slices = 16
sun_root = bpy.data.objects.new("HighwaySunRoot", None)
celestial_col.objects.link(sun_root)
sun_root.location = (0.0, sun_dist, 16.0)

for s_i in range(num_slices):
    t0 = s_i / float(num_slices)
    t1 = (s_i + 0.72) / float(num_slices)
    z0 = -sun_rad + t0 * (sun_rad * 2.0)
    z1 = -sun_rad + t1 * (sun_rad * 2.0)
    if abs(z0) < sun_rad and abs(z1) < sun_rad:
        rx0 = math.sqrt(max(0.01, sun_rad**2 - z0**2))
        rx1 = math.sqrt(max(0.01, sun_rad**2 - z1**2))
        bm_s = bmesh.new()
        v1 = bm_s.verts.new((-rx0, 0.0, z0))
        v2 = bm_s.verts.new((rx0, 0.0, z0))
        v3 = bm_s.verts.new((rx1, 0.0, z1))
        v4 = bm_s.verts.new((-rx1, 0.0, z1))
        bm_s.faces.new([v1, v2, v3, v4])
        sm = bpy.data.meshes.new("HighwaySunSlice_" + str(s_i))
        bm_s.to_mesh(sm)
        bm_s.free()
        so = bpy.data.objects.new("HighwaySunSlice_" + str(s_i), sm)
        celestial_col.objects.link(so)
        so.parent = sun_root
        col_t = s_i / float(num_slices)
        so.color = (1.0, 0.88 * (1.0 - col_t) + 0.15 * col_t, 0.12 * (1.0 - col_t) + 0.72 * col_t, 1.0)

# 4b. Optional Random 3D Deep-Space Starfield (~55% of segments)
def nh_make_starfield(count=2200, seed_val=42):
    st_rnd = random.Random(seed_val)
    bm_st = bmesh.new()
    bmesh.ops.create_icosphere(bm_st, subdivisions=1, radius=1.0)
    u_verts = [(v.co.x, v.co.y, v.co.z) for v in bm_st.verts]
    u_faces = [tuple(v.index for v in f.verts) for f in bm_st.faces]
    bm_st.free()
    n_v = len(u_verts)

    batches = [
        ("HighwayStars_White", (0.94, 0.97, 1.0, 1.0), int(count * 0.68)),
        ("HighwayStars_Neon", (0.58, 0.88, 1.0, 1.0), int(count * 0.32)),
    ]
    star_root = bpy.data.objects.new("HighwayStarfieldRoot", None)
    celestial_col.objects.link(star_root)
    star_root.location = (0.0, 12.0, 0.0)

    for b_name, b_col, b_count in batches:
        verts, faces = [], []
        v_off = 0
        for i in range(b_count):
            if i < int(b_count * 0.28):
                # Outer-corridor parallax stars kept clear of the highway & sun disc
                ang = st_rnd.uniform(0.0, math.tau)
                rad_cyl = st_rnd.uniform(22.0, 68.0)
                sx = rad_cyl * math.cos(ang)
                sz = rad_cyl * math.sin(ang)
                sy = st_rnd.uniform(-40.0, 155.0)
                s_rad = st_rnd.uniform(0.08, 0.20)
            else:
                # 360-degree celestial sky dome placed behind the distant sun (y=175)
                u = st_rnd.uniform(-1.0, 1.0)
                theta = st_rnd.uniform(0.0, math.tau)
                sin_p = math.sqrt(max(0.0, 1.0 - u * u))
                r_dome = st_rnd.uniform(195.0, 265.0)
                sx = r_dome * sin_p * math.cos(theta)
                sy = r_dome * sin_p * math.sin(theta)
                sz = r_dome * u
                s_rad = st_rnd.uniform(0.20, 0.52)

            for ux, uy, uz in u_verts:
                verts.append((sx + ux * s_rad, sy + uy * s_rad, sz + uz * s_rad))
            for f in u_faces:
                faces.append((f[0] + v_off, f[1] + v_off, f[2] + v_off))
            v_off += n_v

        st_mesh = bpy.data.meshes.new(b_name + "_Mesh")
        st_mesh.from_pydata(verts, [], faces)
        st_mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        st_mesh.update()
        st_obj = bpy.data.objects.new(b_name, st_mesh)
        celestial_col.objects.link(st_obj)
        st_obj.parent = star_root
        st_obj.color = b_col

    star_drift = math.radians(nh_rnd.choice([-1.0, 1.0]) * nh_rnd.uniform(8.0, 18.0))
    star_root.rotation_euler = (0.0, 0.0, 0.0)
    star_root.keyframe_insert('rotation_euler', frame=1)
    star_root.rotation_euler = (0.0, star_drift * 0.4, star_drift)
    star_root.keyframe_insert('rotation_euler', frame=total_f)
    nh_set_fcurve_interp(star_root, 'rotation_euler', 'LINEAR')

if nh_rnd.random() < 0.55:
    nh_make_starfield(count=2200, seed_val=c_seed * 73 + 19)

# 5. Dynamic Rhythm-Game Camera Perspectives (including Top-Down, Underneath, and 360° Orbital)
cam_data.lens_unit = 'MILLIMETERS'
cam_data.clip_end = 600.0

if nh_mode == 0:
    # Mode 0: Strike Line Pilot (driver view looking down the highway toward the distant sun)
    cam_data.lens = 20.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        x_bob = 0.65 * math.sin(tau * math.pi * 4.0)
        z_bob = 3.2 + 0.25 * math.cos(tau * math.pi * 8.0)
        cam_pos = (x_bob, -8.0, z_bob)
        cam.location = cam_pos
        cam.rotation_euler = nh_aim_cam_at(cam_pos, (0.0, 45.0, 1.0))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif nh_mode == 1:
    # Mode 1: High Chase Tracking (gliding forward while tracking down the highway toward the sun)
    cam_data.lens = 24.0
    start_y = 12.0
    end_y = start_y + 40.0 * speed_factor
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        x_val = 3.5 * math.sin(tau * math.pi * 2.5)
        cam_pos = (x_val, y_val, 6.5)
        cam.location = cam_pos
        cam.rotation_euler = nh_aim_cam_at(cam_pos, (0.0, sun_dist, 6.0))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)
        cam_lens.rotation_euler = (0.0, 0.0, math.radians(-x_val * 2.5))
        cam_lens.keyframe_insert('rotation_euler', frame=f)

elif nh_mode == 2:
    # Mode 2: Angled Side-Bank Slalom (focused inward across the track toward the horizon sun)
    cam_data.lens = 21.0
    side = nh_rnd.choice([-1, 1])
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        x_val = side * (8.5 - 2.0 * math.cos(tau * math.pi * 3.0))
        y_val = -4.0 + 15.0 * tau
        cam_pos = (x_val, y_val, 4.2)
        cam.location = cam_pos
        cam.rotation_euler = nh_aim_cam_at(cam_pos, (0.0, y_val + 32.0, 2.0))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)
        cam_lens.rotation_euler = (0.0, 0.0, math.radians(side * 9.0))
        cam_lens.keyframe_insert('rotation_euler', frame=f)

elif nh_mode == 3:
    # Mode 3: Low-Angle Vanishing-Point Pullback (locked onto the highway & horizon sun)
    cam_data.lens = 19.0
    start_y = 20.0
    end_y = -10.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * (tau ** 1.2)
        cam_pos = (0.0, y_val, 2.4)
        cam.location = cam_pos
        cam.rotation_euler = nh_aim_cam_at(cam_pos, (0.0, sun_dist, 6.5))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif nh_mode == 4:
    # Mode 4: Top-Down Overhead Chart (overhead piano-roll / rhythm chart perspective)
    cam_data.lens = 20.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        cam_x = 1.4 * math.sin(tau * math.pi * 2.0)
        cam_y = 9.0 + 7.0 * tau
        cam_z = 27.0 - 2.0 * math.sin(tau * math.pi)
        cam_pos = (cam_x, cam_y, cam_z)
        cam.location = cam_pos
        cam.rotation_euler = nh_aim_cam_at(cam_pos, (0.0, cam_y + 4.5, 0.0))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif nh_mode == 5:
    # Mode 5: Underneath Sub-Fretboard (gliding below the wireframe fretboard looking up toward notes & sun)
    cam_data.lens = 21.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        cam_x = 2.6 * math.sin(tau * math.pi * 2.5)
        cam_y = -9.0 + 18.0 * tau
        cam_z = -4.6 + 0.6 * math.cos(tau * math.pi * 3.0)
        cam_pos = (cam_x, cam_y, cam_z)
        cam.location = cam_pos
        cam.rotation_euler = nh_aim_cam_at(cam_pos, (0.0, cam_y + 28.0, 2.2))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif nh_mode == 6:
    # Mode 6: 360° Fretboard Orbit (circling around the highway while dipping above & underneath)
    cam_data.lens = 22.0
    orbit_dir = nh_rnd.choice([-1.0, 1.0])
    theta_0 = nh_rnd.uniform(0.0, math.pi * 2.0)
    focus_y = 9.0
    orbit_rad = 15.5
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        theta = theta_0 + orbit_dir * (math.pi * 2.0) * tau
        cam_x = orbit_rad * math.sin(theta)
        cam_y = focus_y - orbit_rad * math.cos(theta)
        cam_z = 2.0 + 5.8 * math.cos(theta)
        cam_pos = (cam_x, cam_y, cam_z)
        cam.location = cam_pos
        cam.rotation_euler = nh_aim_cam_at(cam_pos, (0.0, focus_y, 0.4))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

else:
    # Mode 7: 360° Barrel-Roll Corkscrew (spiraling around the fretboard axis aimed toward the sun corridor)
    cam_data.lens = 20.0
    cam.rotation_mode = 'QUATERNION'
    orbit_dir = nh_rnd.choice([-1.0, 1.0])
    barrel_rad = 6.2
    prev_q = None
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        theta = orbit_dir * (math.pi * 2.0) * tau
        cam_y = -6.0 + 18.0 * tau
        cam_x = barrel_rad * math.sin(theta)
        cam_z = 0.4 + barrel_rad * math.cos(theta)
        cam_pos = mathutils.Vector((cam_x, cam_y, cam_z))
        target_pt = mathutils.Vector((0.0, cam_y + 48.0, 3.5))
        fwd = (target_pt - cam_pos).normalized()
        up_vec = mathutils.Vector((math.sin(theta), 0.0, math.cos(theta))).normalized()
        cam_z_ax = -fwd
        cam_x_ax = up_vec.cross(cam_z_ax).normalized()
        cam_y_ax = cam_z_ax.cross(cam_x_ax).normalized()
        rot_mat = mathutils.Matrix((cam_x_ax, cam_y_ax, cam_z_ax)).transposed()
        q = rot_mat.to_quaternion()
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q = q
        cam.location = cam_pos
        cam.rotation_quaternion = q
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_quaternion', frame=f)
'''
