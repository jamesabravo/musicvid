#!/usr/bin/env python3
"""
Space, Spaceships, and Starfield Warp themes
"""

def generate_scene(ctx: dict = None) -> str:
    sm = (ctx or {}).get("scene_meta") or {}
    forced_mode = sm.get("space_mode")
    mode_override_expr = "None"
    if forced_mode is not None:
        try:
            mode_override_expr = str(int(forced_mode) % 9)
        except Exception:
            mode_override_expr = "None"
    return f'''
# 9 Space scene archetypes (modes 0-4 cosmic planets/wormholes, mode 5 pure warp, modes 6-8 procedural spaceships)
_forced_space_mode = {mode_override_expr}
if _forced_space_mode is not None:
    space_mode = _forced_space_mode
elif scene_type == "starfield_warp":
    space_mode = 5
elif scene_type == "spaceships":
    space_mode = 6 + (clip_idx % 3)
elif scene_type == "planet_flyby":
    space_mode = 9
elif scene_type == "planets":
    space_mode = clip_idx % 5
else:
    space_mode = clip_idx % 9
''' + '''

if space_mode == 0:
    # Mode 0: Huge Wormhole Tunnel Travel-Through toward an Off-Axis Ringed Planet & Moons
    clip_rnd = random.Random(c_seed * 11071 + 101)
    make_starfield(count=5400, min_dist=28.0, max_dist=85.0, corridor_mode=True, seed=c_seed * 17 + 101)

    # 12 Huge Wormhole Rings that curve gently through 3D space
    num_wormhole_rings = 12
    curve_amp_x = round(clip_rnd.uniform(-4.5, 4.5), 3)
    curve_amp_z = round(clip_rnd.uniform(-3.0, 3.0), 3)
    curve_freq = round(clip_rnd.uniform(0.28, 0.46), 3)

    for r_i in range(num_wormhole_rings):
        wy = offset_y - 10.0 + r_i * 5.2
        wx = round((r_i / 11.0) * curve_amp_x + math.sin(r_i * curve_freq) * 0.85, 3)
        wz = round((r_i / 11.0) * curve_amp_z + math.cos(r_i * curve_freq) * 0.65, 3)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=4.8,
            minor_radius=0.16,
            major_segments=32,
            minor_segments=8,
            location=(wx, wy, wz)
        )
        w_ring = bpy.context.active_object
        w_ring.rotation_mode = 'ZYX'
        is_poly_ring = has_solid_poly_clip and (r_i in (2, 7))
        apply_wireframe_style(w_ring, c_seed * 13 + r_i * 19, force_pure_wire=(r_i % 2 == 0 and not is_poly_ring), force_solid_poly=is_poly_ring)
        w_ring.color = get_random_color(c_seed * 13 + r_i * 19)
        spin_dir = 1 if (r_i % 2 == 0) else -1
        keyframe_ease_in(
            w_ring, 'rotation_euler',
            (math.radians(90), 0.0, math.radians(r_i * 30)),
            (math.radians(90), 0.0, math.radians(r_i * 30 + 180 * speed_factor * spin_dir))
        )

    # Destination Planet with Flat Planetary Rings beyond the wormhole exit (positioned off-center)
    exit_y = offset_y + 60.0
    dest_px = round(offset_x + clip_rnd.choice([-1, 1]) * clip_rnd.uniform(5.5, 13.0), 3)
    dest_pz = round(offset_z + clip_rnd.uniform(-5.0, 7.5), 3)
    dest_radius = round(clip_rnd.uniform(2.6, 3.6), 3)

    add_planet_or_moon(
        dest_radius, (dest_px, exit_y, dest_pz), c_seed * 23,
        is_uv=True, force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip, spin_deg=110
    )
    add_flat_planetary_ring(
        dest_radius * 1.35, dest_radius * 2.8, (dest_px, exit_y, dest_pz),
        (clip_rnd.uniform(48, 75), clip_rnd.uniform(-30, 30)), c_seed * 29,
        force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip
    )
    add_planet_or_moon(
        round(dest_radius * 0.28, 3), (dest_px - 5.5, exit_y - 4.0, dest_pz + 2.0), c_seed * 31,
        is_uv=False, subdivisions=2, force_pure_wire=False, force_solid_poly=has_solid_poly_clip
    )
    add_planet_or_moon(
        round(dest_radius * 0.20, 3), (dest_px + 6.0, exit_y - 2.5, dest_pz - 1.8), c_seed * 37,
        is_uv=True, force_pure_wire=True
    )

    # Camera starts slowly at the wormhole entrance, travels along the curved rings,
    # emerging into open space with the ringed planet looming off-axis
    target.location = (dest_px * 0.45, exit_y, dest_pz * 0.45)
    travel_end_y = offset_y - 10.0 + (28.0 + 22.0 * speed_factor)
    keyframe_ease_in(
        cam, 'location',
        (0.0, offset_y - 15.0, 0.3),
        (curve_amp_x * 0.65, travel_end_y, curve_amp_z * 0.65)
    )
    roll_dir = 1 if (clip_idx % 2 == 0) else -1
    keyframe_ease_in(
        cam_lens, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (0.0, 0.0, math.radians((150.0 + 70.0 * speed_factor) * roll_dir))
    )

elif space_mode == 1:
    # Mode 1: Ringed Gas Giant Planet & Orbiting Moons (Sweeping 3D Camera Orbit)
    clip_rnd = random.Random(c_seed * 13217 + 203)
    make_starfield(count=5400, min_dist=28.0, max_dist=85.0, seed=c_seed * 29 + 203)

    # Central Gas Giant Sphere (positioned dynamically across space, not just directly ahead)
    giant_poly = has_solid_poly_clip and (clip_idx % 2 == 1)
    giant_r = round(clip_rnd.uniform(2.2, 3.1), 3)
    add_planet_or_moon(
        giant_r, (offset_x, offset_y, offset_z), c_seed * 41,
        is_uv=(clip_idx % 2 == 0), subdivisions=3,
        force_pure_wire=not giant_poly, force_solid_poly=giant_poly, spin_deg=90
    )

    # Realistic Flat Multi-Band Planetary Rings (Saturn style with Cassini division)
    ring_tilt_x = round(clip_rnd.uniform(45.0, 75.0), 2)
    ring_tilt_y = round(clip_rnd.uniform(-35.0, 35.0), 2)
    add_flat_planetary_ring(
        giant_r * 1.35, giant_r * 2.85, (offset_x, offset_y, offset_z),
        (ring_tilt_x, ring_tilt_y), c_seed * 43,
        force_pure_wire=not giant_poly, force_solid_poly=giant_poly, spin_deg=80
    )
    # Optional outer whisper ring
    if clip_rnd.random() < 0.65:
        add_flat_planetary_ring(
            giant_r * 3.05, giant_r * 3.25, (offset_x, offset_y, offset_z),
            (ring_tilt_x, ring_tilt_y), c_seed * 47,
            force_pure_wire=True, spin_deg=-60
        )

    # 4 to 6 Spherical Moons procedurally positioned at varied radii, angles, and inclinations
    num_moons = clip_rnd.choice([4, 5, 6])
    for m_i in range(num_moons):
        m_seed = c_seed * 53 + m_i * 11
        m_rnd = random.Random(m_seed)
        m_ang = m_rnd.uniform(0, 2.0 * math.pi)
        m_dist = giant_r * m_rnd.uniform(2.4, 5.8)
        m_loc = (
            round(offset_x + m_dist * math.cos(m_ang), 3),
            round(offset_y + m_dist * math.sin(m_ang) * 0.7, 3),
            round(offset_z + m_rnd.uniform(-2.8, 2.8), 3)
        )
        m_rad = round(m_rnd.uniform(0.32, 0.68), 3)
        m_poly = has_solid_poly_clip and (m_i % 2 == 0)
        add_planet_or_moon(
            m_rad, m_loc, m_seed,
            is_uv=(m_i % 2 == 0), subdivisions=2,
            force_pure_wire=(not m_poly and m_i % 2 == 1),
            force_solid_poly=m_poly, spin_deg=140
        )

    # Distant background planet & moon in deep space
    bg_dx = round(clip_rnd.choice([-1, 1]) * clip_rnd.uniform(10.0, 18.0), 3)
    bg_dz = round(clip_rnd.uniform(-4.0, 7.0), 3)
    add_planet_or_moon(1.5, (offset_x + bg_dx, offset_y + 22.0, offset_z + bg_dz), c_seed * 59, is_uv=True, force_pure_wire=True, spin_deg=70)
    add_planet_or_moon(0.45, (offset_x + bg_dx - 3.0, offset_y + 19.5, offset_z + bg_dz - 1.2), c_seed * 61, is_uv=False, subdivisions=2, force_pure_wire=True, spin_deg=110)

    # Camera starts slowly and performs a 3D orbit around the planetary system (with randomized orbital inclination)
    cam.parent = orbit_pivot
    orbit_r = clip_rnd.uniform(9.5, 15.5) * dist_scale
    orbit_tilt_z = clip_rnd.uniform(0.8, 2.8)
    keyframe_ease_in(cam, 'location', (0.0, -orbit_r, orbit_tilt_z), (0.0, -orbit_r * 1.05, orbit_tilt_z))
    start_ang = math.radians(clip_rnd.uniform(0, 360))
    sweep_ang = math.radians((120 + 90 * speed_factor) * clip_rnd.choice([-1, 1]))
    keyframe_ease_in(
        orbit_pivot, 'rotation_euler',
        (0.0, 0.0, start_ang),
        (0.0, 0.0, start_ang + sweep_ang)
    )

elif space_mode == 2:
    # Mode 2: Deep-Space Planetary Alignment & Multi-Moon Flyby
    clip_rnd = random.Random(c_seed * 17449 + 307)
    make_starfield(count=5400, min_dist=28.0, max_dist=85.0, seed=c_seed * 43 + 307)

    # Procedural constellation of spherical planets and moons spread across deep space
    num_bodies = clip_rnd.choice([6, 7, 8])
    for b_i in range(num_bodies):
        b_seed = c_seed * 67 + b_i * 13
        b_rnd = random.Random(b_seed)
        b_rad = round(b_rnd.uniform(0.42, 2.4), 3)
        # Wide spread in X and Z so planets are not just directly ahead
        bx = round(offset_x + b_rnd.uniform(-13.0, 13.0), 3)
        by = round(offset_y - 6.0 + b_i * b_rnd.uniform(5.0, 7.5), 3)
        bz = round(offset_z + b_rnd.uniform(-7.5, 7.5), 3)
        b_loc = (bx, by, bz)

        is_poly = has_solid_poly_clip and (b_i % 2 == 1 or b_rad > 1.5)
        is_pure = not is_poly and (b_i % 2 == 0)
        add_planet_or_moon(b_rad, b_loc, b_seed, is_uv=(b_i % 2 == 0), subdivisions=2, force_pure_wire=is_pure, force_solid_poly=is_poly, spin_deg=110)

        # Multiple planets feature flat planetary rings
        if b_rad >= 1.0 or (b_i in (1, 4)):
            rt_x = b_rnd.uniform(42.0, 75.0)
            rt_y = b_rnd.uniform(-35.0, 35.0)
            add_flat_planetary_ring(
                b_rad * 1.35, b_rad * 2.7, b_loc, (rt_x, rt_y), c_seed * 71 + b_i * 17,
                force_pure_wire=not is_poly, force_solid_poly=is_poly
            )

    # Camera flies through the system along a randomized 3D trajectory
    cam_sx = round(clip_rnd.uniform(-6.0, 6.0), 3)
    cam_sz = round(clip_rnd.uniform(-4.0, 4.0), 3)
    cam_ex = round(cam_sx + clip_rnd.uniform(-5.0, 5.0), 3)
    cam_ez = round(cam_sz + clip_rnd.uniform(-3.5, 3.5), 3)
    cam_end_y = offset_y - 2.0 + (9.0 + 8.0 * speed_factor)
    keyframe_ease_in(
        cam, 'location',
        (cam_sx, offset_y - 13.0, cam_sz),
        (cam_ex, cam_end_y, cam_ez)
    )
    target.location = (offset_x * 0.45, offset_y + 14.0, offset_z * 0.45)
    roll_dir = 1 if (clip_idx % 2 == 0) else -1
    keyframe_ease_in(
        cam_lens, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (0.0, 0.0, math.radians((150.0 + 70.0 * speed_factor) * roll_dir))
    )

elif space_mode == 3:
    # Mode 3: Huge Wormhole Gate Emergence into Binary Planet & Moon System
    clip_rnd = random.Random(c_seed * 21911 + 409)
    make_starfield(count=5400, min_dist=28.0, max_dist=85.0, corridor_mode=True, seed=c_seed * 53 + 409)

    # 5 Huge Wormhole Gate Rings in foreground/midground that curve across space
    gate_bias_x = clip_rnd.uniform(-3.0, 3.0)
    gate_bias_z = clip_rnd.uniform(-2.0, 2.0)
    for g_i in range(5):
        gy = offset_y - 11.0 + g_i * 3.8
        gx = offset_x * 0.3 + (g_i / 4.0) * gate_bias_x
        gz = offset_z * 0.3 + (g_i / 4.0) * gate_bias_z
        bpy.ops.mesh.primitive_torus_add(
            major_radius=5.2,
            minor_radius=0.17,
            major_segments=32,
            minor_segments=8,
            location=(gx, gy, gz)
        )
        gate = bpy.context.active_object
        gate.rotation_mode = 'ZYX'
        gate_poly = has_solid_poly_clip and (g_i == 2)
        apply_wireframe_style(gate, c_seed * 73 + g_i * 15, force_pure_wire=(g_i % 2 == 0 and not gate_poly), force_solid_poly=gate_poly)
        gate.color = get_random_color(c_seed * 79 + g_i * 21)
        keyframe_ease_in(
            gate, 'rotation_euler',
            (math.radians(90), 0.0, math.radians(g_i * 36)),
            (math.radians(90), 0.0, math.radians(g_i * 36 + 160 * speed_factor * (-1 if g_i % 2 else 1)))
        )

    # Binary Planets placed across the sky (primary has flat rings)
    p1_x = round(offset_x + clip_rnd.uniform(-10.0, -3.2), 3)
    p1_z = round(offset_z + clip_rnd.uniform(-4.5, 6.0), 3)
    p1_y = round(offset_y + clip_rnd.uniform(14.0, 20.0), 3)
    p1_loc = (p1_x, p1_y, p1_z)

    p2_x = round(offset_x + clip_rnd.uniform(3.2, 10.0), 3)
    p2_z = round(offset_z + clip_rnd.uniform(-5.5, 4.5), 3)
    p2_y = round(offset_y + clip_rnd.uniform(16.0, 24.0), 3)
    p2_loc = (p2_x, p2_y, p2_z)

    add_planet_or_moon(2.2, p1_loc, c_seed * 83, is_uv=True, force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip, spin_deg=110)
    # Flat planetary ring on primary planet
    add_flat_planetary_ring(3.2, 6.0, p1_loc, (64, 20), c_seed * 89, force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip)

    add_planet_or_moon(1.6, p2_loc, c_seed * 97, is_uv=False, subdivisions=2, force_pure_wire=False, force_solid_poly=has_solid_poly_clip, spin_deg=-130)
    if clip_rnd.random() < 0.5:
        add_flat_planetary_ring(2.3, 4.2, p2_loc, (45, -28), c_seed * 99, force_pure_wire=True)

    # Moons orbiting around binary worlds
    add_planet_or_moon(0.48, (p1_x + 2.8, p1_y - 2.5, p1_z + 1.8), c_seed * 101, is_uv=True, force_pure_wire=False, force_solid_poly=has_solid_poly_clip)
    add_planet_or_moon(0.38, (p1_x - 3.2, p1_y + 1.5, p1_z - 1.6), c_seed * 103, is_uv=False, subdivisions=2, force_pure_wire=True)
    add_planet_or_moon(0.55, (p2_x + 2.5, p2_y - 2.0, p2_z + 1.4), c_seed * 107, is_uv=True, force_pure_wire=False)

    target.location = (offset_x * 0.45, offset_y + 16.0, offset_z * 0.45)
    keyframe_ease_in(
        cam, 'location',
        (offset_x * 0.3, offset_y - 14.0, offset_z * 0.3 + 0.5),
        (offset_x * 0.3 + gate_bias_x * 0.6, offset_y + 2.0 + 5.5 * speed_factor, offset_z * 0.3 + gate_bias_z * 0.6)
    )
    roll_dir = -1 if (clip_idx % 2 == 0) else 1
    keyframe_ease_in(
        cam_lens, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (0.0, 0.0, math.radians((155.0 + 65.0 * speed_factor) * roll_dir))
    )

elif space_mode == 4:
    # Mode 4: Distant Exoplanet System & Moons (Wide Deep-Space Orbit)
    clip_rnd = random.Random(c_seed * 25867 + 503)
    make_starfield(count=5400, min_dist=28.0, max_dist=85.0, seed=c_seed * 61 + 503)

    # Primary Exoplanet with flat planetary rings
    exo_rad = round(clip_rnd.uniform(2.0, 2.9), 3)
    add_planet_or_moon(exo_rad, (offset_x, offset_y, offset_z), c_seed * 109, is_uv=False, subdivisions=3, force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip, spin_deg=100)
    ring_rx = round(clip_rnd.uniform(50.0, 75.0), 2)
    ring_ry = round(clip_rnd.uniform(-35.0, 35.0), 2)
    add_flat_planetary_ring(
        exo_rad * 1.35, exo_rad * 2.8, (offset_x, offset_y, offset_z),
        (ring_rx, ring_ry), c_seed * 113,
        force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip
    )

    # Companion secondary spherical planet & moons spread out in 3D space
    num_comp = clip_rnd.choice([4, 5, 6])
    for c_i in range(num_comp):
        c_seed_moon = c_seed * 127 + c_i * 17
        c_rnd = random.Random(c_seed_moon)
        c_rad = round(c_rnd.uniform(0.38, 1.2), 3)
        c_dist = exo_rad * c_rnd.uniform(2.5, 6.5)
        c_ang = c_rnd.uniform(0, 2.0 * math.pi)
        c_loc = (
            round(offset_x + c_dist * math.cos(c_ang), 3),
            round(offset_y + c_dist * math.sin(c_ang) * 0.8, 3),
            round(offset_z + c_rnd.uniform(-3.5, 3.5), 3)
        )
        c_poly = has_solid_poly_clip and (c_i % 2 == 0)
        add_planet_or_moon(c_rad, c_loc, c_seed_moon, is_uv=(c_i % 2 == 0), subdivisions=2, force_pure_wire=not c_poly, force_solid_poly=c_poly, spin_deg=130)

    # Wide distant 3D camera orbit with randomized inclination
    cam.parent = orbit_pivot
    orbit_r = clip_rnd.uniform(14.5, 20.0) * (1.2 if is_distant_segment else 1.0)
    orbit_z_elev = clip_rnd.uniform(1.2, 3.5)
    keyframe_ease_in(cam, 'location', (0.0, -orbit_r, orbit_z_elev), (0.0, -orbit_r * 0.90, orbit_z_elev))
    start_ang = math.radians(clip_rnd.uniform(0, 360))
    sweep_ang = math.radians((130 + 90 * speed_factor) * clip_rnd.choice([-1, 1]))
    keyframe_ease_in(
        orbit_pivot, 'rotation_euler',
        (0.0, 0.0, start_ang),
        (0.0, 0.0, start_ang + sweep_ang)
    )

elif space_mode == 5:
    # Mode 5: Pure Starfield Warp Acceleration & Spinning Barrel Roll (Starship Forward View)
    # Features ONLY the multi-depth starfield corridor (no planets, moons, rings, or other 3D objects)
    # paired with bloom_glare FX. View starts off slowly then accelerates faster and faster while spinning.
    start_y = -15.0
    travel_dist = 220.0 + 130.0 * speed_factor
    make_warp_starfield(count=7200, travel_dist=travel_dist, seed=c_seed * 103 + 701)

    # Starship Cockpit Forward View: target placed directly ahead on +Y flight corridor
    target.location = (0.0, start_y + travel_dist + 10000.0, 0.0)

    # Power-law acceleration: starts slowly (near 0 velocity at frame 1) and accelerates monotonically faster and faster
    roll_dir = 1 if (clip_idx % 2 == 0) else -1
    total_rotations = 1.35 + 0.85 * speed_factor
    total_roll = total_rotations * 2.0 * math.pi * roll_dir
    cam_data.lens_unit = 'MILLIMETERS'

    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + travel_dist * (tau ** 2.65)
        roll_val = total_roll * (tau ** 2.1)
        lens_val = 52.0 - 18.0 * (tau ** 2.3)

        cam.location = (0.0, y_val, 0.0)
        cam.keyframe_insert('location', frame=f)

        cam_lens.rotation_euler = (0.0, 0.0, roll_val)
        cam_lens.keyframe_insert('rotation_euler', frame=f)

        cam_data.lens = lens_val
        cam_data.keyframe_insert('lens', frame=f)

elif space_mode == 6:
    # Mode 6: Tactical Fleet Cruising with Organic Drift
    # Randomizes squad start location, formation style, flight heading, and camera perspective
    clip_rnd = random.Random(c_seed * 29123 + 601)
    make_starfield(count=5400, min_dist=28.0, max_dist=85.0, seed=c_seed * 79 + 601)

    # Distant planet with flat rings and moon for celestial scale
    exit_y = offset_y + 90.0
    bg_planet_x = round(offset_x * 1.5 + clip_rnd.choice([-1, 1]) * clip_rnd.uniform(8.0, 18.0), 3)
    bg_planet_z = round(offset_z * 1.2 + clip_rnd.uniform(-4.0, 8.0), 3)
    bg_planet_r = round(clip_rnd.uniform(2.8, 3.8), 3)
    add_planet_or_moon(bg_planet_r, (bg_planet_x, exit_y, bg_planet_z), c_seed * 37, is_uv=True, force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip, spin_deg=65)
    add_flat_planetary_ring(bg_planet_r * 1.35, bg_planet_r * 2.8, (bg_planet_x, exit_y, bg_planet_z), (clip_rnd.uniform(45, 75), clip_rnd.uniform(-25, 25)), c_seed * 41, force_pure_wire=True)
    add_planet_or_moon(0.85, (bg_planet_x - 5.5, exit_y - 8.0, bg_planet_z - 2.5), c_seed * 43, is_uv=False, subdivisions=2, force_pure_wire=False, force_solid_poly=has_solid_poly_clip, spin_deg=90)

    # Randomized squad starting point in 3D space
    ships_lead_x = round(offset_x * 0.35 + clip_rnd.uniform(-7.0, 7.0), 3)
    ships_lead_z = round(offset_z * 0.35 + clip_rnd.uniform(-4.0, 5.0), 3)
    ships_lead_y = round(offset_y + clip_rnd.uniform(6.0, 16.0), 3)

    # Formations: V-formation, Echelon Port, Echelon Starboard, Diamond, Loose Patrol
    form_style = clip_rnd.choice(["v_formation", "echelon_port", "echelon_starboard", "diamond", "loose_patrol"])
    if form_style == "v_formation":
        v_offsets = [
            (0.0, 0.0, 0.0),       # Leader
            (-3.8, -4.8, 0.35),    # Inner Left
            (3.8, -4.8, -0.35),    # Inner Right
            (-7.6, -9.6, 0.70),    # Outer Left
            (7.6, -9.6, -0.70),    # Outer Right
        ]
    elif form_style == "echelon_port":
        v_offsets = [
            (0.0, 0.0, 0.0),
            (-3.6, -4.2, 0.30),
            (-7.2, -8.4, 0.60),
            (-10.8, -12.6, 0.90),
        ]
    elif form_style == "echelon_starboard":
        v_offsets = [
            (0.0, 0.0, 0.0),
            (3.6, -4.2, -0.30),
            (7.2, -8.4, -0.60),
            (10.8, -12.6, -0.90),
        ]
    elif form_style == "diamond":
        v_offsets = [
            (0.0, 0.0, 0.0),
            (-3.8, -4.5, 0.25),
            (3.8, -4.5, -0.25),
            (0.0, -9.0, 0.0),
        ]
    else: # loose_patrol
        v_offsets = [
            (0.0, 0.0, 0.0),
            (-4.2, -3.8, 0.45),
            (3.8, -5.2, -0.35),
            (-2.6, -8.2, -0.25),
            (4.6, -9.5, 0.40),
        ]

    cruise_dist = 45.0 + 35.0 * speed_factor
    heading_dx = round(clip_rnd.uniform(-6.0, 6.0), 3)
    heading_dz = round(clip_rnd.uniform(-3.5, 3.5), 3)
    is_wire_clip = (clip_idx % 2 == 1)

    for s_idx, (ox, oy, oz) in enumerate(v_offsets):
        ship_seed = c_seed * 67 + s_idx * 23
        prim_c = (0.22, 0.26, 0.34, 1.0) if is_full_solid_clip else get_random_color(ship_seed)
        acc_c = get_random_color(ship_seed + 11)
        eng_c = (0.05, 0.95, 1.0, 1.0) if s_idx % 2 == 0 else (1.0, 0.65, 0.15, 1.0)

        s_root, _ = add_procedural_spaceship(
            "Squad_" + str(s_idx),
            location=(ships_lead_x + ox, ships_lead_y + oy, ships_lead_z + oz),
            seed_val=ship_seed,
            primary_col=prim_c,
            accent_col=acc_c,
            engine_col=eng_c,
            is_wireframe=is_wire_clip
        )

        # Organic formation drift and angled cruise path
        for f in range(1, total_f + 1):
            tau = (f - 1) / max(1, total_f - 1)
            fwd_y = ships_lead_y + oy + cruise_dist * (tau ** 1.35)
            fwd_x = ships_lead_x + ox + heading_dx * tau + math.sin(tau * 3.8 + s_idx * 1.2) * 0.28
            fwd_z = ships_lead_z + oz + heading_dz * tau + math.cos(tau * 3.2 + s_idx * 1.5) * 0.20
            roll = math.radians(math.sin(tau * 3.4 + s_idx) * 4.2 + (heading_dx * -0.8))
            pitch = math.radians(math.sin(tau * 2.8 + s_idx * 0.7) * 1.8 + (heading_dz * 0.6))

            s_root.location = (fwd_x, fwd_y, fwd_z)
            s_root.rotation_euler = (pitch, roll, 0.0)
            s_root.keyframe_insert('location', frame=f)
            s_root.keyframe_insert('rotation_euler', frame=f)

    # Camera vantage style randomized: port flank, starboard flank, overhead, or low hero
    cam_vantage = clip_rnd.choice(["port", "starboard", "overhead", "low_hero"])
    if cam_vantage == "port":
        cam_start_x = ships_lead_x - 4.5
        cam_start_y = ships_lead_y - 2.8
        cam_start_z = ships_lead_z + 1.4
        cam_end_x = ships_lead_x + heading_dx * 0.8 - 11.5
        cam_end_y = ships_lead_y + cruise_dist * 0.78 - 14.0
        cam_end_z = ships_lead_z + heading_dz * 0.8 + 5.2
    elif cam_vantage == "starboard":
        cam_start_x = ships_lead_x + 4.5
        cam_start_y = ships_lead_y - 2.8
        cam_start_z = ships_lead_z + 1.4
        cam_end_x = ships_lead_x + heading_dx * 0.8 + 11.5
        cam_end_y = ships_lead_y + cruise_dist * 0.78 - 14.0
        cam_end_z = ships_lead_z + heading_dz * 0.8 + 5.2
    elif cam_vantage == "overhead":
        cam_start_x = ships_lead_x + clip_rnd.uniform(-2.0, 2.0)
        cam_start_y = ships_lead_y - 6.5
        cam_start_z = ships_lead_z + 6.0
        cam_end_x = ships_lead_x + heading_dx * 0.8
        cam_end_y = ships_lead_y + cruise_dist * 0.80 - 12.0
        cam_end_z = ships_lead_z + heading_dz * 0.8 + 10.5
    else: # low_hero
        cam_start_x = ships_lead_x + clip_rnd.uniform(-3.0, 3.0)
        cam_start_y = ships_lead_y - 5.0
        cam_start_z = ships_lead_z - 3.5
        cam_end_x = ships_lead_x + heading_dx * 0.8
        cam_end_y = ships_lead_y + cruise_dist * 0.75 - 15.0
        cam_end_z = ships_lead_z + heading_dz * 0.8 - 5.5

    keyframe_ease_in(cam, 'location', (cam_start_x, cam_start_y, cam_start_z), (cam_end_x, cam_end_y, cam_end_z))

    # Target tracks center of squadron
    target_start_y = ships_lead_y + 2.0
    target_end_y = ships_lead_y + cruise_dist * 0.90 + 2.0
    keyframe_ease_in(
        target, 'location',
        (ships_lead_x, target_start_y, ships_lead_z),
        (ships_lead_x + heading_dx, target_end_y, ships_lead_z + heading_dz)
    )

elif space_mode == 7:
    # Mode 7: Spaceships Hyperspace Jump (Cruise -> Engine Spool -> Axial Elongation Streak -> Shockwave -> Vanish)
    # Randomizes number of ships, spatial starting points, jump vector, and camera angle
    clip_rnd = random.Random(c_seed * 33199 + 701)
    make_warp_starfield(count=6400, travel_dist=260.0, seed=c_seed * 83 + 701)

    # Distant background planet with flat rings
    bg_px = round(clip_rnd.choice([-1, 1]) * clip_rnd.uniform(14.0, 26.0), 3)
    bg_pz = round(clip_rnd.uniform(-6.0, 12.0), 3)
    bg_py = round(clip_rnd.uniform(160.0, 240.0), 3)
    bg_rad = round(clip_rnd.uniform(3.2, 4.5), 3)
    add_planet_or_moon(bg_rad, (bg_px, bg_py, bg_pz), c_seed * 51, is_uv=True, force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip, spin_deg=60)
    add_flat_planetary_ring(bg_rad * 1.35, bg_rad * 2.8, (bg_px, bg_py, bg_pz), (clip_rnd.uniform(45, 75), clip_rnd.uniform(-30, 30)), c_seed * 57)

    f_spool = int(total_f * 0.52)
    f_jump = int(total_f * 0.76)
    f_vanish = int(total_f * 0.88)

    # Starting positions and jump vectors randomized
    lead_x = round(offset_x * 0.35 + clip_rnd.uniform(-5.0, 5.0), 3)
    lead_z = round(offset_z * 0.35 + clip_rnd.uniform(-3.5, 4.5), 3)
    lead_y = round(clip_rnd.uniform(-2.0, 6.0), 3)

    num_hyper = clip_rnd.choice([2, 3])
    if num_hyper == 2:
        ship_configs = [
            ("HyperLead", lead_x, lead_y, lead_z, c_seed * 97 + 1),
            ("HyperWing", lead_x - 3.6, lead_y - 4.5, lead_z + 0.6, c_seed * 97 + 19),
        ]
    else:
        ship_configs = [
            ("HyperLead", lead_x, lead_y, lead_z, c_seed * 97 + 1),
            ("HyperWing1", lead_x - 3.8, lead_y - 4.2, lead_z + 0.5, c_seed * 97 + 19),
            ("HyperWing2", lead_x + 3.8, lead_y - 4.2, lead_z - 0.5, c_seed * 97 + 37),
        ]

    is_wire_clip = (clip_idx % 2 == 1)
    ships_data = []
    for name, ox, oy, oz, s_seed in ship_configs:
        prim_c = (0.20, 0.25, 0.32, 1.0) if is_full_solid_clip else get_random_color(s_seed)
        acc_c = (0.0, 0.88, 1.0, 1.0)
        eng_c = (0.1, 0.95, 1.0, 1.0)
        s_root, exhs = add_procedural_spaceship(
            name,
            location=(ox, oy, oz),
            seed_val=s_seed,
            primary_col=prim_c,
            accent_col=acc_c,
            engine_col=eng_c,
            is_wireframe=is_wire_clip
        )
        ships_data.append((s_root, exhs, ox, oy, oz))

    # Expanding Hyperspace Shockwave Burst Ring at jump point
    jump_y = lead_y + 22.0
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.05, location=(lead_x, jump_y, lead_z))
    warp_ring = bpy.context.active_object
    link_to_foreground(warp_ring)
    warp_ring.rotation_euler = (math.radians(90), 0.0, 0.0)
    warp_ring.color = (0.6, 0.9, 1.0, 1.0)
    apply_wireframe_style(warp_ring, c_seed * 101, force_pure_wire=True)
    warp_ring.scale = (0.001, 0.001, 0.001)
    warp_ring.keyframe_insert('scale', frame=1)
    warp_ring.keyframe_insert('scale', frame=f_jump)
    warp_ring.scale = (18.0, 18.0, 18.0)
    warp_ring.keyframe_insert('scale', frame=total_f)

    for s_root, exhs, ox, oy, oz in ships_data:
        for f in range(1, total_f + 1):
            if f <= f_spool:
                tau = (f - 1) / max(1, f_spool)
                y = oy + 12.0 * (tau ** 1.2)
                s_root.location = (ox, y, oz)
                s_root.scale = (1.0, 1.0, 1.0)
                for exh in exhs:
                    exh.scale = (1.0, 1.0, 1.0)
                    exh.keyframe_insert('scale', frame=f)
            elif f <= f_jump:
                tau = (f - f_spool) / max(1, f_jump - f_spool)
                jitter = math.sin(f * 25.0) * 0.04
                y = oy + 12.0 + 8.0 * tau
                s_root.location = (ox + jitter, y, oz + jitter)
                s_root.scale = (1.0, 1.0 + tau * 0.4, 1.0)
                for exh in exhs:
                    exh.scale = (1.0 + tau * 0.9, 1.0 + tau * 0.9, 1.0 + tau * 2.2)
                    exh.keyframe_insert('scale', frame=f)
            elif f <= f_vanish:
                tau = (f - f_jump) / max(1, f_vanish - f_jump)
                y = oy + 20.0 + 190.0 * (tau ** 2.4)
                streak_y = 1.4 + 8.5 * tau
                squash_xz = max(0.25, 1.0 - 0.75 * tau)
                s_root.location = (ox, y, oz)
                s_root.scale = (squash_xz, streak_y, squash_xz)
                for exh in exhs:
                    exh.scale = (1.8, 1.8, 3.5 + 4.0 * tau)
                    exh.keyframe_insert('scale', frame=f)
            else:
                s_root.location = (ox, oy + 8000.0, oz)
                s_root.scale = (0.001, 0.001, 0.001)

            s_root.keyframe_insert('location', frame=f)
            s_root.keyframe_insert('scale', frame=f)

    # Camera tracks alongside cruising ships, witnessing the jump
    cam_side = clip_rnd.choice([1, -1])
    cam_start = (lead_x + cam_side * 3.5, lead_y - 6.5, lead_z + 1.8)
    cam_end = (lead_x + cam_side * 1.5, jump_y - 8.0, lead_z + 1.0)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

    target.location = (lead_x, jump_y + 10.0, lead_z)

elif space_mode == 8:
    # Mode 8: Spaceships Overtaking Viewer (Close Parallax Flybys roaring from behind camera)
    # Randomizes starting points, approach angles, passing distance, speed, banking, and trajectories
    clip_rnd = random.Random(c_seed * 37781 + 801)
    make_warp_starfield(count=6800, travel_dist=300.0, seed=c_seed * 89 + 801)

    # Distant celestial destination in the background: planet with flat multi-band rings
    bg_px = round(clip_rnd.choice([-1, 1]) * clip_rnd.uniform(16.0, 28.0), 3)
    bg_pz = round(clip_rnd.uniform(-7.0, 14.0), 3)
    bg_py = round(clip_rnd.uniform(190.0, 270.0), 3)
    bg_rad = round(clip_rnd.uniform(3.8, 5.2), 3)
    add_planet_or_moon(
        bg_rad, (bg_px, bg_py, bg_pz), c_seed * 131,
        is_uv=True, force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip, spin_deg=55
    )
    add_flat_planetary_ring(
        bg_rad * 1.35, bg_rad * 2.8, (bg_px, bg_py, bg_pz),
        (clip_rnd.uniform(46, 74), clip_rnd.uniform(-28, 28)), c_seed * 137,
        force_pure_wire=not has_solid_poly_clip, force_solid_poly=has_solid_poly_clip
    )
    add_planet_or_moon(
        round(bg_rad * 0.28, 3), (bg_px - 8.0, bg_py - 12.0, bg_pz + 4.0), c_seed * 141,
        is_uv=False, subdivisions=2, force_pure_wire=False, force_solid_poly=has_solid_poly_clip, spin_deg=90
    )

    # Viewer / Camera cruises forward through the starfield corridor with organic drift
    cam_cruise_dist = 28.0 + 22.0 * speed_factor
    cam_sx = round(clip_rnd.uniform(-1.8, 1.8), 3)
    cam_sz = round(clip_rnd.uniform(-1.2, 1.2), 3)
    cam_ex = round(cam_sx + clip_rnd.uniform(-2.5, 2.5), 3)
    cam_ez = round(cam_sz + clip_rnd.uniform(-1.5, 1.5), 3)
    keyframe_ease_in(cam, 'location', (cam_sx, -10.0, cam_sz), (cam_ex, -10.0 + cam_cruise_dist, cam_ez))
    target.location = (cam_ex * 0.5, 500.0, cam_ez * 0.5)

    # Randomize number of overtaking starfighters (3 to 5 ships)
    num_flybys = clip_rnd.choice([3, 4, 5])
    is_wire_clip = (clip_idx % 2 == 1)

    for i in range(num_flybys):
        s_seed = c_seed * 113 + i * 29 + 1
        ship_rnd = random.Random(s_seed)

        # Randomize approach angle around camera's rear hemisphere with stratified spacing
        base_ang = (2.0 * math.pi * i / num_flybys) + ship_rnd.uniform(-0.4, 0.4)
        start_dist = ship_rnd.uniform(5.5, 12.0)
        sx = round(math.cos(base_ang) * start_dist + ship_rnd.uniform(-1.2, 1.2), 3)
        sz = round(math.sin(base_ang) * (start_dist * 0.72) + ship_rnd.uniform(-0.9, 0.9), 3)
        # Staggered approach distance behind camera creates dynamic timing intervals
        sy = round(ship_rnd.uniform(-45.0, -100.0) - i * ship_rnd.uniform(16.0, 30.0), 3)

        # Close parallax flyby point around camera canopy (safely outside clipping radius)
        pass_ang = base_ang + ship_rnd.uniform(-0.55, 0.55)
        pass_dist = ship_rnd.uniform(1.3, 3.4)
        px = round(math.cos(pass_ang) * pass_dist, 3)
        pz = round(math.sin(pass_ang) * (pass_dist * 0.68), 3)

        # Outward banking exit trajectory into deep space
        turn_dir = ship_rnd.choice([-1, 1])
        exit_ang = pass_ang + turn_dir * ship_rnd.uniform(0.35, 1.1)
        exit_dist = ship_rnd.uniform(9.0, 24.0)
        ex = round(math.cos(exit_ang) * exit_dist, 3)
        ez = round(math.sin(exit_ang) * (exit_dist * 0.72), 3)
        ey = round(ship_rnd.uniform(220.0, 340.0), 3)

        # Dynamic bank angle according to turn direction and curvature
        bank_deg = ship_rnd.uniform(26.0, 52.0) * (-1 if ex > px else 1)
        bank_ang = math.radians(bank_deg)
        speed_curve = ship_rnd.uniform(1.80, 2.25)

        prim_c = (0.24, 0.28, 0.36, 1.0) if is_full_solid_clip else get_random_color(s_seed)
        acc_c = get_random_color(s_seed + 13)
        eng_c = (1.0, 0.45, 0.05, 1.0) if s_seed % 2 == 0 else (0.05, 0.95, 1.0, 1.0)

        s_root, _ = add_procedural_spaceship(
            "Flyby_" + str(i),
            location=(sx, sy, sz),
            seed_val=s_seed,
            primary_col=prim_c,
            accent_col=acc_c,
            engine_col=eng_c,
            is_wireframe=is_wire_clip
        )

        # High-speed pass keyframes: ship approaches from behind, screaming past camera with heavy parallax, banking
        for f in range(1, total_f + 1):
            tau = (f - 1) / max(1, total_f - 1)
            y = sy + (ey - sy) * (tau ** speed_curve)
            if tau < 0.5:
                sub_t = tau / 0.5
                x = sx + (px - sx) * sub_t
                z = sz + (pz - sz) * sub_t
            else:
                sub_t = (tau - 0.5) / 0.5
                x = px + (ex - px) * sub_t
                z = pz + (ez - pz) * sub_t

            roll = bank_ang * math.sin(tau * math.pi)
            pitch = math.radians(-3.5 + 7.5 * tau + ((ez - sz) / 15.0))

            s_root.location = (x, y, z)
            s_root.rotation_euler = (pitch, roll, 0.0)
            s_root.keyframe_insert('location', frame=f)
            s_root.keyframe_insert('rotation_euler', frame=f)

elif space_mode == 9:
    # Mode 9: High-Speed Wormhole Planetary Flyby (whipping past varied planets & moons at warp speed)
    # Mixes filled polygons, pure wireframes, and hybrid solid+wireframe bodies with at least one planet always visible.
    clip_rnd = random.Random(c_seed * 31337 + 907)
    start_y = offset_y - 18.0
    travel_dist = 180.0 + 80.0 * speed_factor
    make_warp_starfield(count=7200, travel_dist=travel_dist + 60.0, seed=c_seed * 73 + 907)

    cam_data.lens_unit = 'MILLIMETERS'
    cam_data.lens = 26.0
    target.location = (offset_x, start_y + travel_dist + 10000.0, offset_z)

    roll_dir = 1 if (clip_idx % 2 == 0) else -1
    total_roll_rad = math.radians((110.0 + 55.0 * speed_factor) * roll_dir)
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + travel_dist * tau
        x_val = offset_x + 1.35 * math.sin(tau * math.tau * 1.2)
        z_val = offset_z + 0.85 * math.cos(tau * math.tau * 0.9)
        cam.location = (x_val, y_val, z_val)
        cam.keyframe_insert('location', frame=f)

        cam_lens.rotation_euler = (0.0, 0.0, total_roll_rad * tau)
        cam_lens.keyframe_insert('rotation_euler', frame=f)

    style_cycle = ["solid", "wire", "hybrid"]
    clip_rnd.shuffle(style_cycle)

    num_planets = 18
    y_span = travel_dist + 45.0
    for b_i in range(num_planets):
        b_seed = c_seed * 89 + b_i * 23 + 907
        b_rnd = random.Random(b_seed)
        size_tier = b_i % 3
        if size_tier == 0:
            b_rad = round(b_rnd.uniform(0.55, 0.95), 3)   # Small moon / dwarf planet
        elif size_tier == 1:
            b_rad = round(b_rnd.uniform(1.30, 2.25), 3)   # Medium terrestrial / ice world
        else:
            b_rad = round(b_rnd.uniform(2.60, 4.10), 3)   # Large gas giant

        has_ring = (b_rad >= 1.35) and (b_i % 2 == 0 or b_rad >= 2.6)
        safe_clearance = b_rad * (2.65 if has_ring else 1.45) + 1.8

        tau_b = (b_i + 0.35) / float(num_planets)
        by = round(start_y + 12.0 + tau_b * y_span + b_rnd.uniform(-1.5, 1.5), 3)
        corridor_x = offset_x + 1.35 * math.sin(tau_b * math.tau * 1.2)
        corridor_z = offset_z + 0.85 * math.cos(tau_b * math.tau * 0.9)

        # Spread around the wormhole perimeter so planets streak past on all sides
        perim_ang = b_i * 2.15 + b_rnd.uniform(-0.35, 0.35)
        lat_dist = safe_clearance + b_rnd.uniform(0.6, 3.6)
        bx = round(corridor_x + math.cos(perim_ang) * lat_dist, 3)
        bz = round(corridor_z + math.sin(perim_ang) * lat_dist * 0.80, 3)
        b_loc = (bx, by, bz)

        style_kind = style_cycle[b_i % 3]
        is_uv = (b_i % 2 == 0)
        if style_kind == "wire":
            p_obj = add_planet_or_moon(
                b_rad, b_loc, b_seed, is_uv=is_uv, subdivisions=2,
                force_pure_wire=True, force_solid_poly=False, spin_deg=120.0
            )
        elif style_kind == "solid":
            p_obj = add_planet_or_moon(
                b_rad, b_loc, b_seed, is_uv=is_uv, subdivisions=3,
                force_pure_wire=False, force_solid_poly=True, spin_deg=110.0
            )
            for ch in list(p_obj.children):
                if ch.name.endswith("_WireCage"):
                    bpy.data.objects.remove(ch, do_unlink=True)
        else:
            p_obj = add_planet_or_moon(
                b_rad, b_loc, b_seed, is_uv=is_uv, subdivisions=2,
                force_pure_wire=False, force_solid_poly=True, spin_deg=130.0
            )
            if not any(ch.name.endswith("_WireCage") for ch in p_obj.children):
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=b_rad * 1.015, location=(0.0, 0.0, 0.0))
                cage_obj = bpy.context.active_object
                cage_obj.name = p_obj.name + "_WireCage"
                cage_obj.parent = p_obj
                cage_obj.color = get_random_color(b_seed + 53)
                w_mod = cage_obj.modifiers.new('W_Overlay', 'WIREFRAME')
                w_mod.use_replace = True
                w_mod.use_even_offset = False
                w_mod.thickness = 0.015
                link_hierarchy_to_celestial(cage_obj)

        if has_ring:
            rt_x = b_rnd.uniform(45.0, 74.0)
            rt_y = b_rnd.uniform(-34.0, 34.0)
            ring_pure_wire = (style_kind == "wire") or (style_kind == "hybrid")
            add_flat_planetary_ring(
                b_rad * 1.38, b_rad * 2.55, b_loc, (rt_x, rt_y), c_seed * 97 + b_i * 19,
                force_pure_wire=ring_pure_wire, force_solid_poly=(style_kind == "solid")
            )

        if b_rad >= 2.6:
            m_rad = round(b_rad * b_rnd.uniform(0.18, 0.28), 3)
            side_sign = 1.0 if math.cos(perim_ang) >= 0 else -1.0
            m_loc = (
                round(bx + side_sign * b_rad * 1.85, 3),
                round(by - b_rad * 0.9, 3),
                round(bz + b_rnd.uniform(-1.2, 1.2), 3),
            )
            add_planet_or_moon(
                m_rad, m_loc, b_seed + 41, is_uv=(not is_uv), subdivisions=2,
                force_pure_wire=(style_kind != "wire"), force_solid_poly=(style_kind == "wire"),
                spin_deg=150.0
            )

    # Distant giant anchor planets ahead so at least one planet is always visible at the end of the run
    for a_i, (a_dist, a_rad, a_ang, a_style) in enumerate((
        (travel_dist + 75.0, 5.2, 0.45, "hybrid"),
        (travel_dist + 110.0, 6.8, -2.35, "solid"),
    )):
        a_seed = c_seed * 131 + a_i * 37 + 907
        a_loc = (
            round(offset_x + math.cos(a_ang) * (a_rad * 1.8 + 4.0), 3),
            round(start_y + a_dist, 3),
            round(offset_z + math.sin(a_ang) * (a_rad * 1.4 + 2.5), 3),
        )
        add_planet_or_moon(
            a_rad, a_loc, a_seed, is_uv=(a_i == 0), subdivisions=3,
            force_pure_wire=False, force_solid_poly=True, spin_deg=80.0
        )
        add_flat_planetary_ring(
            a_rad * 1.4, a_rad * 2.5, a_loc, (58.0, -24.0 if a_i == 0 else 28.0), a_seed + 19,
            force_pure_wire=(a_style == "hybrid"), force_solid_poly=(a_style == "solid")
        )

'''
