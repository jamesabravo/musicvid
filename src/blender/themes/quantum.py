#!/usr/bin/env python3
"""
Quantum Collider, Particle Accelerator, and Atom theme
"""

def generate_scene(ctx: dict = None) -> str:
    return '''
scene.display.shading.background_color = (0.01, 0.005, 0.025)
qm_mode = clip_idx % 3

col_core = (0.90, 0.98, 1.0, 1.0)
col_cyan = (0.05, 0.95, 1.0, 1.0)
col_violet = (0.65, 0.15, 1.0, 1.0)
col_crimson = (1.0, 0.15, 0.45, 1.0)

n_rnd = random.Random(c_seed * 61 + 201)
for n_i in range(16):
    nx = n_rnd.uniform(-0.65, 0.65)
    ny = n_rnd.uniform(-0.65, 0.65)
    nz = n_rnd.uniform(-0.65, 0.65)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=n_rnd.uniform(0.35, 0.55), location=(nx, ny, nz))
    sp = bpy.context.active_object
    link_to_foreground(sp)
    sp.color = col_core if (n_i % 3 == 0) else (col_crimson if (n_i % 2 == 0) else col_cyan)
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        vib = 0.08 * math.sin(tau * math.pi * 12.0 + n_i)
        sp.location = (nx + vib, ny + vib, nz - vib)
        sp.keyframe_insert('location', frame=f)

for tor_i, tor_rot in enumerate([(0, 0, 0), (math.pi/3, 0, math.pi/4), (-math.pi/3, math.pi/4, -math.pi/3)]):
    bpy.ops.mesh.primitive_torus_add(major_radius=2.6 + tor_i * 0.4, minor_radius=0.08, major_segments=48, minor_segments=6)
    tor = bpy.context.active_object
    link_to_foreground(tor)
    tor.color = col_cyan if tor_i == 0 else (col_violet if tor_i == 1 else col_crimson)
    mod_t = tor.modifiers.new("Wire", "WIREFRAME")
    mod_t.thickness = 0.05
    mod_t.use_replace = True
    keyframe_ease_in(
        tor, 'rotation_euler',
        tor_rot,
        (tor_rot[0] + math.radians(180 * speed_factor), tor_rot[1] + math.radians(240 * speed_factor), tor_rot[2])
    )

tracks_mesh = bpy.data.meshes.new("SparkTracks")
bm_tr = bmesh.new()
tr_rnd = random.Random(c_seed * 71 + 301)
for tr_i in range(36):
    theta = tr_rnd.uniform(0, 2.0 * math.pi)
    phi = tr_rnd.uniform(-0.85, 0.85)
    charge = tr_rnd.choice([-1, 1])
    curvature = tr_rnd.uniform(0.12, 0.45) * charge
    speed = tr_rnd.uniform(0.4, 0.95)
    v_prev = None
    for step in range(24):
        s = step * 0.35
        r = s * speed + 0.8
        ang = theta + s * curvature
        x = r * math.cos(ang) * math.cos(phi)
        y = r * math.sin(ang) * math.cos(phi)
        z = r * math.sin(phi) + 0.15 * math.sin(s * 2.0)
        v_curr = bm_tr.verts.new((x, y, z))
        if v_prev:
            bm_tr.edges.new([v_prev, v_curr])
        v_prev = v_curr
bm_tr.to_mesh(tracks_mesh)
bm_tr.free()
o_tr = bpy.data.objects.new("SparkTracks", tracks_mesh)
foreground_col.objects.link(o_tr)
o_tr.color = col_core
mod_trm = o_tr.modifiers.new("Wire", "WIREFRAME")
mod_trm.thickness = 0.045
mod_trm.use_replace = True
keyframe_ease_in(o_tr, 'scale', (0.1, 0.1, 0.1), (1.5 + 0.5 * speed_factor, 1.5 + 0.5 * speed_factor, 1.5 + 0.5 * speed_factor))

bpy.ops.mesh.primitive_grid_add(x_subdivisions=32, y_subdivisions=32, size=48.0, location=(0.0, 0.0, -3.2))
lat = bpy.context.active_object
link_to_foreground(lat)
lat.color = (0.25, 0.1, 0.5, 1.0)
mod_l = lat.modifiers.new("Wire", "WIREFRAME")
mod_l.thickness = 0.03
mod_l.use_replace = True

make_starfield(count=2600, min_dist=24.0, max_dist=75.0, corridor_mode=True, seed=c_seed * 41 + 109)

cam_data.lens_unit = 'MILLIMETERS'
if qm_mode == 0:
    cam_data.lens = 30.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        dist = 14.0 - 5.0 * (tau ** 0.8)
        c_ang = tau * math.radians(85.0 * speed_factor)
        cam.location = (dist * math.sin(c_ang), -dist * math.cos(c_ang), 2.8)
        target.location = (0.0, 0.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)
elif qm_mode == 1:
    # Flythrough: sweeping cinematic flyby curve keeping the quantum core continuously centered
    cam_data.lens = 28.0
    fly_dist = 13.5 + 3.0 * speed_factor
    side_sign = 1.0 if (clip_idx % 2 == 0) else -1.0
    pass_r = 7.8
    approach_rot = (clip_idx * 1.05) % (math.pi * 2.0)
    cos_a = math.cos(approach_rot)
    sin_a = math.sin(approach_rot)

    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        forward_dist = (-1.0 + 2.0 * tau) * fly_dist
        lateral_dist = side_sign * (pass_r + 1.2 * math.cos(tau * math.pi * 2.0))
        x_val = forward_dist * sin_a + lateral_dist * cos_a
        y_val = forward_dist * cos_a - lateral_dist * sin_a
        z_val = 2.2 + 1.2 * math.sin(tau * math.pi * 2.0)
        cam.location = (x_val, y_val, z_val)
        target.location = (0.0, 0.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)
else:
    cam_data.lens = 32.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        c_ang = tau * math.radians(160.0 * speed_factor)
        cam.location = (9.5 * math.cos(c_ang), 9.5 * math.sin(c_ang), 3.2)
        target.location = (0.0, 0.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)

con = cam.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'

'''
