#!/usr/bin/env python3
"""
Procedural Landscape, Canyon, Terrain, and Mountains theme
"""

def generate_scene(ctx: dict) -> str:
    duration = ctx.get("duration", 16.0)
    return f'''
# Procedural Fractal Landscape Flythrough with Dynamic Banking S-Turns & Atmospheric Horizon Gradient
# 6 Curated Archetypes alternating Wireframe vs Solid, and Complete vs Partially Complete (Void Flanks / Scan Cutoff):
# Mode 0: Alpine Canyon Ridge (Solid Shaded, Complete, Sunlit)
# Mode 1: Cyber Vector Canyon (Pure Wireframe, Void Flanks / Incomplete)
# Mode 2: Alien Basalt Gorge (Hybrid Solid Poly + Wireframe Topo Cage, Complete)
# Mode 3: Matrix Recon Scan (Pure Wireframe, Far Distance Cutoff / Incomplete)
# Mode 4: Serpentine Red Rock Canyon (Solid Shaded, Complete)
# Mode 5: Floating Digital Mesa (Stepped/Ragged Void Flanks, Incomplete)
ls_mode = clip_idx % 6
is_wireframe_mode = ls_mode in (1, 3)
is_hybrid_mode = ls_mode in (2, 5)
is_solid_mode = ls_mode in (0, 4)
is_void_flanks = ls_mode in (1, 5)
is_dist_cutoff = False  # Continuous terrain to horizon - never terminates prematurely!

# Clean pitch-black void above the horizon line (or optional world-space stars/sky)
# Eliminates static screen-locked horizon bands so banking rolls tilt cleanly against space

# Dynamic Canyon Valley Meander Path: S-turns weaving through valleys (max 1/5 meander amplitude)
c_rnd = random.Random(c_seed * 191 + 107)
a1 = c_rnd.uniform(1.5, 2.2)   # 1/5 of previous 7.5 - 11.0
w1 = c_rnd.uniform(0.042, 0.068)
p1 = c_rnd.uniform(0.0, math.tau)
a2 = c_rnd.uniform(0.56, 0.96)  # 1/5 of previous 2.8 - 4.8
w2 = c_rnd.uniform(0.11, 0.17)
p2 = c_rnd.uniform(0.0, math.tau)

def canyon_x_at(y_pos):
    return a1 * math.sin(w1 * y_pos + p1) + a2 * math.sin(w2 * y_pos + p2)

def canyon_deriv_at(y_pos):
    return a1 * w1 * math.cos(w1 * y_pos + p1) + a2 * w2 * math.cos(w2 * y_pos + p2)

fly_dist = max(40.0, {duration} * 14.5 * speed_factor)
y_cam_start = 0.0
y_cam_end = fly_dist

# Terrain Mesh Grid Bounds: extends continuously far beyond camera travel distance so terrain never ends!
y_grid_min = -14.0
y_grid_max = fly_dist + 180.0
dx = 1.15
dy = 1.35
nx = 76
ny = int(math.ceil((y_grid_max - y_grid_min) / dy))
x_grid_min = -nx * dx * 0.5

bm = bmesh.new()
verts = []
for j in range(ny):
    y = y_grid_min + j * dy
    cx = canyon_x_at(y)
    row = []
    for i in range(nx):
        x = x_grid_min + i * dx
        d = abs(x - cx)

        # Deep canyon gorge: floor at -15.0m, walls climb to plateau/ridges at <= 0.0m
        canyon_floor_w = 4.8
        wall_factor = -15.0 + 13.5 * min(1.0, (max(0.0, d - canyon_floor_w) / 9.5) ** 1.6)

        # Multi-octave fractal noise on mountain ridges and canyon walls
        p_noise = (x * 0.065, y * 0.065, (c_seed % 100) * 0.12)
        if ls_mode in (0, 4):
            n_frac = (mathutils.noise.hetero_terrain(p_noise, 1.0, 2.0, 4, 1.0) - 1.5) * 2.2
        elif ls_mode in (1, 3):
            n_frac = (mathutils.noise.ridged_multi_fractal(p_noise, 1.0, 2.0, 4, 1.0, 1.0) - 0.5) * 2.6
        else:
            n_frac = (mathutils.noise.hybrid_multi_fractal(p_noise, 1.0, 2.0, 4, 1.0, 1.0) - 1.2) * 2.4

        z = wall_factor + n_frac * min(1.0, max(0.0, (d - 2.0) / 4.0))
        if d < canyon_floor_w:
            z += 0.35 * math.sin(y * 0.28) * math.cos(x * 0.35)
            z = min(-1.5, z)
        # Hard ceiling at 0.0m: Guarantees terrain NEVER exceeds eye level,
        # so horizontal landscape is strictly confined to the lower half of the screen!
        z = min(0.0, z)

        row.append(bm.verts.new((x, y, z)))
    verts.append(row)

bm.verts.ensure_lookup_table()

# Face Generation with Edge Culling (Void Flanks) - continuous forward, no distance cutoff
for j in range(ny - 1):
    y_mid = y_grid_min + (j + 0.5) * dy
    cx_mid = canyon_x_at(y_mid)

    for i in range(nx - 1):
        x_mid = x_grid_min + (i + 0.5) * dx
        d_mid = abs(x_mid - cx_mid)

        # Void Flanks: cull outer quads beyond a ragged fractal boundary
        if is_void_flanks:
            ragged_bound = 20.0 + 3.8 * math.sin(y_mid * 0.16 + c_seed)
            if d_mid > ragged_bound:
                continue

        v1, v2, v3, v4 = verts[j][i], verts[j][i+1], verts[j+1][i+1], verts[j+1][i]
        bm.faces.new((v1, v2, v3, v4))

mesh = bpy.data.meshes.new('LandscapeMesh')
bm.to_mesh(mesh)
bm.free()

for p in mesh.polygons:
    p.use_smooth = True

terrain_obj = bpy.data.objects.new('Landscape', mesh)
scene.collection.objects.link(terrain_obj)

# Apply Wireframe vs Solid Shading Styles
if is_wireframe_mode:
    # Create solid black occluder so foreground mountain geometry cleanly hides
    # background stars, giant planets, and sun behind the wireframe terrain!
    occluder_mesh = terrain_obj.data.copy()
    occluder_obj = bpy.data.objects.new("Landscape_Occluder", occluder_mesh)
    scene.collection.objects.link(occluder_obj)
    occluder_obj.color = (0.0, 0.0, 0.0, 1.0)

    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = terrain_obj
    terrain_obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.delete(type='ONLY_FACE')
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.convert(target='CURVE')
    terrain_obj.data.bevel_depth = 0.012
    terrain_obj.data.bevel_resolution = 1
    neon_wire_cols = [
        (0.0, 0.95, 1.0, 1.0),  # Electric Cyan
        (0.1, 1.0, 0.5, 1.0),   # Matrix Emerald
        (1.0, 0.18, 0.75, 1.0), # Neon Magenta
        (1.0, 0.78, 0.12, 1.0), # Amber Gold
        (0.72, 0.28, 1.0, 1.0), # Ultraviolet
    ]
    terrain_obj.color = neon_wire_cols[c_seed % len(neon_wire_cols)]
elif is_hybrid_mode:
    terrain_obj.color = (0.16, 0.20, 0.26, 1.0)
    wire_mesh = terrain_obj.data.copy()
    wire_obj = bpy.data.objects.new("Landscape_WireCage", wire_mesh)
    scene.collection.objects.link(wire_obj)
    wire_obj.parent = terrain_obj
    w_mod = wire_obj.modifiers.new('W_Overlay', 'WIREFRAME')
    w_mod.use_replace = True
    w_mod.thickness = 0.016
    wire_obj.color = (0.0, 0.95, 1.0, 1.0)
else:  # is_solid_mode
    solid_rock_cols = [
        (0.36, 0.40, 0.46, 1.0), # Alpine Slate
        (0.56, 0.30, 0.20, 1.0), # Terracotta Red Rock
        (0.22, 0.26, 0.34, 1.0), # Cobalt Basalt
        (0.46, 0.42, 0.34, 1.0), # Desert Sandstone
        (0.28, 0.35, 0.30, 1.0), # Mossy Highlands
    ]
    terrain_obj.color = solid_rock_cols[c_seed % len(solid_rock_cols)]

# Dynamic Camera Flight Path: Randomized Banking, Level Flight & View-Axis Rotation
# Camera altitude Z = 3.5m is strictly ABOVE all terrain (Z <= 0.0m).
# Camera pitch 90.0° looks horizontally forward, keeping the landscape
# strictly at or below 50% screen height when horizontal.
# Dynamic roll banks on Z (cam_lens local optical axis).
cam_data.lens = 28.0  # Wide cinematic FOV for dynamic canyon flythrough
cam_data.clip_end = 500.0

# Flight Motion & Banking Styles:
# 0: Gentle Dynamic Banking (max banking & lateral sway reduced to 1/5 of previous)
# 1: Pure Forward Level Motion (zero banking, min banking = 0.0, rock-solid level horizon)
# 2: View-Axis Axial Rotation (no banking into curves, smooth rotation on optical view axis, max 1/5)
# 3: Flat Steering (canyon meander tracking with flat 0.0 roll, zero banking tilt)
flight_style_idx = (clip_idx + (c_seed % 4)) % 4
if flight_style_idx == 0:
    flight_style = "gentle_banking"
    bank_scale = c_rnd.uniform(0.04, 0.16)  # Combined with 1/5 dx_dy, roll is exactly 1/5 of previous
elif flight_style_idx == 1:
    flight_style = "straight_forward"
    bank_scale = 0.0  # Min banking: zero banking at all, pure forward level motion
elif flight_style_idx == 2:
    flight_style = "view_axis_roll"
    bank_scale = 0.0  # No banking into curves, smooth rotation on view axis
    roll_dir = c_rnd.choice([-1.0, 1.0])
    roll_rot_total = c_rnd.choice([math.pi, math.tau * 0.5, math.tau]) * 0.2 * roll_dir
else:
    flight_style = "flat_canyon_steering"
    bank_scale = 0.0  # No banking, steers view heading through canyon with level horizon

for f in range(1, total_f + 1):
    tau = (f - 1) / max(1.0, float(total_f - 1))
    tau_eased = tau ** 1.35
    y_f = y_cam_start + (y_cam_end - y_cam_start) * tau_eased
    dx_dy = canyon_deriv_at(y_f)
    pitch_f = math.radians(90.0)  # Perfectly horizontal forward view
    z_f = 3.5 + 0.25 * math.sin(y_f * 0.2)

    if flight_style == "straight_forward":
        # Pure straight forward motion: zero banking, rock-solid level horizon
        x_f = 0.0
        yaw_f = 0.0
        roll_f = 0.0
    elif flight_style == "gentle_banking":
        # Gentle banking S-turns: max 1/5 banking roll and heading yaw
        x_f = canyon_x_at(y_f)
        yaw_f = -math.atan(dx_dy) * 0.66
        roll_f = -dx_dy * bank_scale
    elif flight_style == "view_axis_roll":
        # No banking into turns, but smooth rotation around optical view axis
        x_f = canyon_x_at(y_f)
        yaw_f = -math.atan(dx_dy) * 0.66
        roll_f = (tau ** 1.25) * roll_rot_total
    else:  # flat_canyon_steering
        # Canyon meander steering with zero roll (flat yaw only, no banking)
        x_f = canyon_x_at(y_f)
        yaw_f = -math.atan(dx_dy) * 0.66
        roll_f = 0.0

    cam.location = (x_f, y_f, z_f)
    cam.rotation_euler = (pitch_f, 0.0, yaw_f)
    cam_lens.rotation_euler = (0.0, 0.0, roll_f)

    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    cam_lens.keyframe_insert('rotation_euler', frame=f)

# -------------------------------------------------------------
# Procedural Sky System: 7 Curated Celestial & Atmospheric Components
# Sky Pivot: tracks camera location (X, Y, Z) so celestial objects remain
# positioned at horizon distance, but rotation stays locked to world coordinates
# (0, 0, 0) so banking S-turns tilt all celestial bodies in 1:1 sync with terrain!
# -------------------------------------------------------------
sky_pivot = bpy.data.objects.new("SkyPivot", None)
scene.collection.objects.link(sky_pivot)
con_loc = sky_pivot.constraints.new('COPY_LOCATION')
con_loc.target = cam

# Helper 1: Ringed Gas Giant (Distant celestial body, Saturn planar rings)
def add_ringed_gas_giant(pivot, loc=(8.0, 155.0, 18.0), radius=9.5, ring_in=12.5, ring_out=23.0, color=(0.78, 0.62, 0.45, 1.0)):
    bm_p = bmesh.new()
    bmesh.ops.create_uvsphere(bm_p, u_segments=48, v_segments=32, radius=radius)
    mesh_p = bpy.data.meshes.new('GasGiantMesh')
    bm_p.to_mesh(mesh_p)
    bm_p.free()
    p_obj = bpy.data.objects.new('GasGiant', mesh_p)
    scene.collection.objects.link(p_obj)
    p_obj.parent = pivot
    p_obj.location = loc
    p_obj.color = color

    bm_r = bmesh.new()
    steps = 64
    r_in_v = [bm_r.verts.new((ring_in * math.cos(t * math.tau / steps), ring_in * math.sin(t * math.tau / steps), 0.0)) for t in range(steps)]
    r_out_v = [bm_r.verts.new((ring_out * math.cos(t * math.tau / steps), ring_out * math.sin(t * math.tau / steps), 0.0)) for t in range(steps)]
    for t in range(steps):
        t_next = (t + 1) % steps
        bm_r.faces.new((r_in_v[t], r_out_v[t], r_out_v[t_next], r_in_v[t_next]))
    mesh_r = bpy.data.meshes.new('RingMesh')
    bm_r.to_mesh(mesh_r)
    bm_r.free()
    r_obj = bpy.data.objects.new('PlanetRing', mesh_r)
    scene.collection.objects.link(r_obj)
    r_obj.parent = p_obj
    r_obj.rotation_euler = (math.radians(52.0), math.radians(-24.0), math.radians(18.0))
    r_obj.color = (0.92, 0.85, 0.68, 0.85)
    return p_obj

# Helper 2: Distant Moon / Cratered Satellite
def add_cratered_moon(pivot, loc=(-14.0, 150.0, 14.0), radius=7.5, color=(0.62, 0.68, 0.78, 1.0)):
    bm_m = bmesh.new()
    bmesh.ops.create_icosphere(bm_m, subdivisions=3, radius=radius)
    for v in bm_m.verts:
        p_c = (v.co.x * 0.18, v.co.y * 0.18, v.co.z * 0.18)
        d_c = (mathutils.noise.ridged_multi_fractal(p_c, 1.0, 2.0, 4, 1.0, 1.0) - 0.5) * 1.5
        v.co += v.co.normalized() * d_c
    mesh_m = bpy.data.meshes.new('MoonMesh')
    bm_m.to_mesh(mesh_m)
    bm_m.free()
    m_obj = bpy.data.objects.new('Moon', mesh_m)
    scene.collection.objects.link(m_obj)
    m_obj.parent = pivot
    m_obj.location = loc
    m_obj.color = color
    return m_obj

# Helper 3: Retro Synthwave / Segmented Sun
def add_synthwave_sun(pivot, loc=(0.0, 150.0, 12.0), radius=9.5, color=(1.0, 0.22, 0.45, 1.0)):
    bm_sw = bmesh.new()
    num_slats = 20
    slat_h = (radius * 2.0) / num_slats
    for s_i in range(num_slats):
        z_bot = -radius + s_i * slat_h
        gap = 0.0 if s_i > 12 else (0.12 + (12 - s_i) * 0.035) * slat_h
        z_top = z_bot + (slat_h - gap)
        if z_top <= z_bot:
            continue
        w_bot = math.sqrt(max(0.01, radius * radius - z_bot * z_bot))
        w_top = math.sqrt(max(0.01, radius * radius - z_top * z_top))
        v1 = bm_sw.verts.new((-w_bot, 0.0, z_bot))
        v2 = bm_sw.verts.new((w_bot, 0.0, z_bot))
        v3 = bm_sw.verts.new((w_top, 0.0, z_top))
        v4 = bm_sw.verts.new((-w_top, 0.0, z_top))
        bm_sw.faces.new((v1, v2, v3, v4))
    mesh_sw = bpy.data.meshes.new('SynthSunMesh')
    bm_sw.to_mesh(mesh_sw)
    bm_sw.free()
    sw_obj = bpy.data.objects.new('SynthSun', mesh_sw)
    scene.collection.objects.link(sw_obj)
    sw_obj.parent = pivot
    sw_obj.location = loc
    sw_obj.color = color
    return sw_obj

# Helper 4: Atmospheric Horizon Mist (Depth Fade)
def add_horizon_mist(pivot, y_start=50.0, layers=8, color=(0.16, 0.25, 0.38, 0.22)):
    bm_m = bmesh.new()
    for layer_i in range(layers):
        y_dist = y_start + layer_i * 8.0
        width = 120.0
        z_h = 24.0
        v1 = bm_m.verts.new((-width, y_dist, -12.0))
        v2 = bm_m.verts.new((width, y_dist, -12.0))
        v3 = bm_m.verts.new((width, y_dist, z_h))
        v4 = bm_m.verts.new((-width, y_dist, z_h))
        bm_m.faces.new((v1, v2, v3, v4))
    mesh_m = bpy.data.meshes.new('MistMesh')
    bm_m.to_mesh(mesh_m)
    bm_m.free()
    mist_obj = bpy.data.objects.new('HorizonMist', mesh_m)
    scene.collection.objects.link(mist_obj)
    mist_obj.parent = pivot
    mist_obj.color = color
    return mist_obj

# Helper 5: Valley Cloud Inversion / Canyon Basin Fog
def add_valley_fog(canyon_fn, y_min, y_max, z_base=-8.5, color=(0.75, 0.85, 0.95, 0.70)):
    bm_f = bmesh.new()
    steps_y = 50
    for s in range(steps_y):
        y_c = y_min + s * (y_max - y_min) / steps_y
        cx = canyon_fn(y_c)
        w = 12.0
        z_c = z_base + 0.5 * math.sin(y_c * 0.15)
        v1 = bm_f.verts.new((cx - w, y_c, z_c))
        v2 = bm_f.verts.new((cx + w, y_c, z_c))
        v3 = bm_f.verts.new((cx + w, y_c + 2.0, z_c))
        v4 = bm_f.verts.new((cx - w, y_c + 2.0, z_c))
        bm_f.faces.new((v1, v2, v3, v4))
    mesh_f = bpy.data.meshes.new('ValleyFogMesh')
    bm_f.to_mesh(mesh_f)
    bm_f.free()
    fog_obj = bpy.data.objects.new('ValleyFog', mesh_f)
    scene.collection.objects.link(fog_obj)
    fog_obj.color = color
    return fog_obj

# Helper 6: 360° World-Locked Celestial Starfield (Full-Sphere Coverage Across All Quadrants)
def add_world_starfield(pivot, count=3200, seed=42):
    rnd = random.Random(seed)
    bm_st = bmesh.new()
    for _ in range(count):
        # Full 360° spherical distribution (covers upper and lower hemispheres across whole screen)
        phi = rnd.uniform(-math.pi * 0.48, math.pi * 0.48)
        theta = rnd.uniform(0.0, math.tau)
        r = rnd.uniform(70.0, 125.0)
        sx = r * math.cos(phi) * math.cos(theta)
        sy = r * math.cos(phi) * math.sin(theta)
        sz = r * math.sin(phi)
        sz_star = rnd.uniform(0.18, 0.45)
        v1 = bm_st.verts.new((sx - sz_star, sy, sz))
        v2 = bm_st.verts.new((sx + sz_star, sy, sz))
        v3 = bm_st.verts.new((sx, sy, sz + sz_star))
        v4 = bm_st.verts.new((sx, sy, sz - sz_star))
        bm_st.faces.new((v1, v3, v2))
        bm_st.faces.new((v1, v4, v2))
    mesh_st = bpy.data.meshes.new('StarsMesh')
    bm_st.to_mesh(mesh_st)
    bm_st.free()
    stars_obj = bpy.data.objects.new('Starfield', mesh_st)
    scene.collection.objects.link(stars_obj)
    stars_obj.parent = pivot
    stars_obj.color = (1.0, 1.0, 1.0, 1.0)
    return stars_obj

# Helper 7: Cybernetic Celestial Vector Dome (Full Spherical Vector Grid)
def add_cyber_vector_dome(pivot, radius=85.0, rings=12, lines=24, color=(0.0, 0.75, 1.0, 0.5)):
    bm_g = bmesh.new()
    grid_v = []
    for u_i in range(-rings, rings + 1):
        phi = (u_i / float(rings)) * (math.pi * 0.45)
        z_d = radius * math.sin(phi)
        r_ring = radius * math.cos(phi)
        ring = []
        for v_i in range(lines):
            theta = (v_i / float(lines)) * math.tau
            x_d = r_ring * math.cos(theta)
            y_d = r_ring * math.sin(theta)
            ring.append(bm_g.verts.new((x_d, y_d, z_d)))
        grid_v.append(ring)
    for u_i in range(len(grid_v) - 1):
        for v_i in range(lines):
            v_next = (v_i + 1) % lines
            bm_g.faces.new((grid_v[u_i][v_i], grid_v[u_i][v_next], grid_v[u_i+1][v_next], grid_v[u_i+1][v_i]))
    mesh_g = bpy.data.meshes.new('GridDomeMesh')
    bm_g.to_mesh(mesh_g)
    bm_g.free()
    grid_obj = bpy.data.objects.new('GridDome', mesh_g)
    scene.collection.objects.link(grid_obj)
    grid_obj.parent = pivot
    g_mod = grid_obj.modifiers.new('Grid_Wire', 'WIREFRAME')
    g_mod.use_replace = True
    g_mod.thickness = 0.08
    grid_obj.color = color
    return grid_obj

# Helper 8: 3D Radiant Celestial Sun (Emissive core, corona rings, radiant sunbeams, stationed deep at Y = 230-245)
def add_3d_sun(pivot, loc, radius=10.5, color=(1.0, 0.98, 0.92, 1.0), corona_color=(1.0, 0.88, 0.65, 0.45), num_rays=28):
    bm_s = bmesh.new()
    bmesh.ops.create_uvsphere(bm_s, u_segments=32, v_segments=20, radius=radius)
    mesh_s = bpy.data.meshes.new('SunCoreMesh')
    bm_s.to_mesh(mesh_s)
    bm_s.free()
    sun_obj = bpy.data.objects.new('SunCore', mesh_s)
    scene.collection.objects.link(sun_obj)
    sun_obj.parent = pivot
    sun_obj.location = loc
    sun_obj.color = color

    bm_c = bmesh.new()
    for ring_i in range(3):
        r_c = radius * (1.6 + ring_i * 0.8)
        bmesh.ops.create_circle(bm_c, cap_ends=True, radius=r_c, segments=36)
    mesh_c = bpy.data.meshes.new('CoronaMesh')
    bm_c.to_mesh(mesh_c)
    bm_c.free()
    corona_obj = bpy.data.objects.new('SunCorona', mesh_c)
    scene.collection.objects.link(corona_obj)
    corona_obj.parent = sun_obj
    corona_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    corona_obj.color = corona_color

    bm_b = bmesh.new()
    for ray_i in range(num_rays):
        angle = (ray_i / float(num_rays)) * math.tau
        ray_len = radius * (2.8 + 1.2 * math.sin(ray_i * 3.7))
        x1 = math.cos(angle - 0.035) * radius
        z1 = math.sin(angle - 0.035) * radius
        x2 = math.cos(angle + 0.035) * radius
        z2 = math.sin(angle + 0.035) * radius
        x3 = math.cos(angle) * ray_len
        z3 = math.sin(angle) * ray_len
        v1 = bm_b.verts.new((x1, 0.0, z1))
        v2 = bm_b.verts.new((x2, 0.0, z2))
        v3 = bm_b.verts.new((x3, 0.0, z3))
        bm_b.faces.new((v1, v2, v3))
    mesh_b = bpy.data.meshes.new('SunbeamMesh')
    bm_b.to_mesh(mesh_b)
    bm_b.free()
    beam_obj = bpy.data.objects.new('Sunbeams', mesh_b)
    scene.collection.objects.link(beam_obj)
    beam_obj.parent = sun_obj
    beam_obj.color = (corona_color[0], corona_color[1], corona_color[2], 0.40)
    return sun_obj

def add_celestial_suns(pivot, seed):
    rnd_sun = random.Random(seed)
    # Primary Sun stationed deep behind foreground planets (Y = 230.0)
    sun_x = rnd_sun.uniform(6.0, 16.0)
    sun_z = rnd_sun.uniform(30.0, 38.0)
    sun_r = rnd_sun.uniform(9.5, 11.5)
    add_3d_sun(pivot, loc=(sun_x, 230.0, sun_z), radius=sun_r, color=(1.0, 0.98, 0.92, 1.0), corona_color=(1.0, 0.88, 0.65, 0.45))

    # Binary Star System: 50% chance to add a companion secondary sun
    if rnd_sun.random() < 0.50:
        comp_x = rnd_sun.choice([-24.0, -20.0, 26.0])
        comp_z = rnd_sun.uniform(36.0, 44.0)
        comp_r = rnd_sun.uniform(5.5, 7.5)
        is_blue = rnd_sun.random() < 0.55
        comp_color = (0.75, 0.88, 1.0, 1.0) if is_blue else (1.0, 0.72, 0.45, 1.0)
        comp_corona = (0.50, 0.75, 1.0, 0.35) if is_blue else (1.0, 0.58, 0.30, 0.35)
        add_3d_sun(pivot, loc=(comp_x, 245.0, comp_z), radius=comp_r, color=comp_color, corona_color=comp_corona, num_rays=20)

# Assemble Curated Sky Archetypes per Landscape Mode
if ls_mode == 0:
    # Alpine Canyon Ridge: Valley Cloud Inversion + Distance Horizon Mist + Celestial Suns
    add_valley_fog(canyon_x_at, y_grid_min, y_grid_max, z_base=-8.5)
    add_horizon_mist(sky_pivot, y_start=45.0, layers=8)
    if (clip_idx // 6) % 2 == 1:
        add_cratered_moon(sky_pivot, loc=(-14.0, 150.0, 14.0), radius=7.5)
    add_celestial_suns(sky_pivot, c_seed * 47 + 31)
    add_world_starfield(sky_pivot, count=3200, seed=c_seed * 13 + 51)
elif ls_mode == 1:
    # Cyber Vector Canyon: Retro Synthwave Sun + 360° Starfield
    add_synthwave_sun(sky_pivot, loc=(0.0, 150.0, 12.0), radius=9.5)
    add_world_starfield(sky_pivot, count=3200, seed=c_seed * 17 + 83)
elif ls_mode == 2:
    # Alien Basalt Gorge: Distant Gas Giant + 3D Sun(s) Behind + Starfield + Horizon Mist
    add_ringed_gas_giant(sky_pivot, loc=(8.0, 155.0, 18.0), radius=9.5, ring_in=12.5, ring_out=23.0)
    add_celestial_suns(sky_pivot, c_seed * 53 + 73)
    add_world_starfield(sky_pivot, count=3200, seed=c_seed * 23 + 109)
    add_horizon_mist(sky_pivot, y_start=55.0, layers=6)
elif ls_mode == 3:
    # Matrix Recon Scan: Cybernetic Celestial Vector Dome + 360° Starfield
    add_cyber_vector_dome(sky_pivot, radius=85.0, rings=12, lines=24)
    add_world_starfield(sky_pivot, count=3200, seed=c_seed * 31 + 137)
elif ls_mode == 4:
    # Serpentine Red Rock Canyon: Distant Moon + 3D Sun(s) Behind + Horizon Mist + Starfield
    add_cratered_moon(sky_pivot, loc=(-14.0, 150.0, 14.0), radius=7.5)
    add_celestial_suns(sky_pivot, c_seed * 61 + 89)
    add_horizon_mist(sky_pivot, y_start=45.0, layers=8)
    add_world_starfield(sky_pivot, count=2800, seed=c_seed * 37 + 163)
else:  # ls_mode == 5
    # Floating Digital Mesa: Valley Cloud Inversion + Distant Planet/Sun + 3D Sun(s) Behind + Starfield
    add_valley_fog(canyon_x_at, y_grid_min, y_grid_max, z_base=-9.0)
    if (clip_idx // 6) % 2 == 0:
        add_ringed_gas_giant(sky_pivot, loc=(8.0, 155.0, 18.0), radius=9.0, ring_in=12.0, ring_out=22.0)
        add_celestial_suns(sky_pivot, c_seed * 67 + 97)
    else:
        add_synthwave_sun(sky_pivot, loc=(0.0, 150.0, 12.0), radius=9.5)
    add_world_starfield(sky_pivot, count=3200, seed=c_seed * 41 + 197)

'''
