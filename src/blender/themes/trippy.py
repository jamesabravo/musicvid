#!/usr/bin/env python3
"""
Trippy, Psychedelic, Kaleidoscope, and Mandala themes
"""

def generate_scene(ctx: dict = None) -> str:
    return '''
# 10 Psychedelic & Sacred Geometry Archetypes featuring multi-spectral starfields and bloom glare
trippy_mode = clip_idx % 10

if trippy_mode == 0:
    # Mode 0: Kaleidoscopic Sacred Geometry Tunnel & Spiral Starfield
    # Concentric counter-rotating 8-point & 12-point star gates with twisting longitudinal beams
    make_trippy_starfield(count=6800, mode="spiral_corridor", travel_dist=320.0, seed=c_seed * 19 + 101)

    num_portals = 22
    portal_spacing = 8.5
    neon_colors = [
        (0.0, 0.95, 1.0, 1.0),   # Electric Cyan
        (1.0, 0.10, 0.65, 1.0),  # Hot Magenta
        (0.35, 1.0, 0.20, 1.0),  # Acid Lime
        (1.0, 0.85, 0.10, 1.0),  # Solar Gold
        (0.70, 0.15, 1.0, 1.0),  # Violet
    ]

    for p_i in range(num_portals):
        wy = p_i * portal_spacing
        col = neon_colors[p_i % len(neon_colors)]
        col_next = neon_colors[(p_i + 1) % len(neon_colors)]
        rot_dir = 1 if p_i % 2 == 0 else -1

        points = 8 if p_i % 2 == 0 else 12
        r_outer = 6.2 + 0.4 * math.sin(p_i * 0.7)
        r_inner = r_outer * (0.55 if points == 8 else 0.70)
        verts = []
        for p in range(points * 2):
            ang = p * (math.pi / points)
            r = r_outer if (p % 2 == 0) else r_inner
            verts.append((r * math.cos(ang), 0.0, r * math.sin(ang)))

        m_star = bpy.data.meshes.new("PortalStar_" + str(p_i))
        m_star.from_pydata(verts, [(j, (j+1) % len(verts)) for j in range(len(verts))], [])
        o_star = bpy.data.objects.new("PortalStar_" + str(p_i), m_star)
        foreground_col.objects.link(o_star)
        o_star.location = (0.0, wy, 0.0)
        o_star.color = col
        mod_s = o_star.modifiers.new("Wire", "WIREFRAME")
        mod_s.thickness = 0.08
        mod_s.use_replace = True

        keyframe_ease_in(
            o_star, 'rotation_euler',
            (0.0, 0.0, math.radians(p_i * 15.0 * rot_dir)),
            (0.0, 0.0, math.radians(p_i * 15.0 * rot_dir + 180.0 * speed_factor * rot_dir))
        )

        # Concentric inner torus
        bpy.ops.mesh.primitive_torus_add(
            major_radius=r_inner * 0.78, minor_radius=0.12,
            major_segments=points * 4, minor_segments=6,
            location=(0.0, wy, 0.0)
        )
        o_torus = bpy.context.active_object
        link_to_foreground(o_torus)
        o_torus.color = col_next
        mod_t = o_torus.modifiers.new("Wire", "WIREFRAME")
        mod_t.thickness = 0.05
        keyframe_ease_in(
            o_torus, 'rotation_euler',
            (math.radians(90), 0.0, -math.radians(p_i * 20.0 * rot_dir)),
            (math.radians(90), 0.0, -math.radians(p_i * 20.0 * rot_dir + 240.0 * speed_factor * rot_dir))
        )

    # Longitudinal twisting spiral beams
    for b_i in range(8):
        ang = b_i * (2.0 * math.pi / 8.0)
        b_verts = []
        b_edges = []
        for p_i in range(num_portals):
            wy = p_i * portal_spacing
            twist = p_i * 0.18
            bx = 5.8 * math.cos(ang + twist)
            bz = 5.8 * math.sin(ang + twist)
            b_verts.append((bx, wy, bz))
            if p_i > 0:
                b_edges.append((p_i - 1, p_i))
        m_beam = bpy.data.meshes.new("Beam_" + str(b_i))
        m_beam.from_pydata(b_verts, b_edges, [])
        o_beam = bpy.data.objects.new("Beam_" + str(b_i), m_beam)
        foreground_col.objects.link(o_beam)
        o_beam.color = neon_colors[b_i % len(neon_colors)]
        mod_b = o_beam.modifiers.new("Wire", "WIREFRAME")
        mod_b.thickness = 0.05

    # Camera flies through the portal tunnel with ease-in and rolling barrel motion
    start_y = -15.0
    end_y = (num_portals - 3) * portal_spacing
    target.location = (0.0, end_y + 1000.0, 0.0)
    roll_dir = 1 if (clip_idx % 2 == 0) else -1
    cam_data.lens_unit = 'MILLIMETERS'

    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * (tau ** 1.85)
        cam.location = (0.0, y_val, 0.0)
        cam.keyframe_insert('location', frame=f)

        roll_val = math.radians((140.0 + 80.0 * speed_factor) * roll_dir * (tau ** 1.2))
        cam_lens.rotation_euler = (0.0, 0.0, roll_val)
        cam_lens.keyframe_insert('rotation_euler', frame=f)

        lens_val = 26.0 - 6.0 * (tau ** 1.5)
        cam_data.lens = lens_val
        cam_data.keyframe_insert('lens', frame=f)

elif trippy_mode == 1:
    # Mode 1: Sacred 4D Tesseract & Rotating Merkaba with Armillary Gimbal Rings
    make_trippy_starfield(count=6500, mode="spherical", seed=c_seed * 23 + 202)

    # 4D Hypercube / Tesseract
    inner_scale = 1.6
    outer_scale = 3.6
    signs = [
        (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
        (-1, -1,  1), (1, -1,  1), (1, 1,  1), (-1, 1,  1)
    ]
    rot_4d = math.radians(35)
    cos_4d, sin_4d = math.cos(rot_4d), math.sin(rot_4d)
    tess_verts = []
    for sx, sy, sz in signs:
        ix, iy, iz = sx * inner_scale, sy * inner_scale, sz * inner_scale
        rx = ix * cos_4d - iy * sin_4d
        ry = ix * sin_4d + iy * cos_4d
        tess_verts.append((rx, ry, iz))
    for sx, sy, sz in signs:
        tess_verts.append((sx * outer_scale, sy * outer_scale, sz * outer_scale))

    cube_edges = [
        (0,1), (1,2), (2,3), (3,0),
        (4,5), (5,6), (6,7), (7,4),
        (0,4), (1,5), (2,6), (3,7)
    ]
    tess_edges = list(cube_edges)
    for u, v in cube_edges:
        tess_edges.append((u + 8, v + 8))
    for i in range(8):
        tess_edges.append((i, i + 8))

    m_tess = bpy.data.meshes.new("Tesseract")
    m_tess.from_pydata(tess_verts, tess_edges, [])
    o_tess = bpy.data.objects.new("Tesseract", m_tess)
    foreground_col.objects.link(o_tess)
    o_tess.color = (0.05, 0.95, 1.0, 1.0)
    mod_tess = o_tess.modifiers.new("Wire", "WIREFRAME")
    mod_tess.thickness = 0.055
    mod_tess.use_replace = True

    keyframe_ease_in(
        o_tess, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (math.radians(90 * speed_factor), math.radians(130 * speed_factor), math.radians(70 * speed_factor))
    )

    # Merkaba (Double Interpenetrating Tetrahedra)
    r_m = 1.35
    tet1_verts = [(r_m, r_m, r_m), (r_m, -r_m, -r_m), (-r_m, r_m, -r_m), (-r_m, -r_m, r_m)]
    tet1_edges = [(0,1), (0,2), (0,3), (1,2), (2,3), (3,1)]
    m_tet1 = bpy.data.meshes.new("Merkaba_Tet1")
    m_tet1.from_pydata(tet1_verts, tet1_edges, [])
    o_tet1 = bpy.data.objects.new("Merkaba_Tet1", m_tet1)
    foreground_col.objects.link(o_tet1)
    o_tet1.color = (1.0, 0.12, 0.65, 1.0)
    mod_m1 = o_tet1.modifiers.new("Wire", "WIREFRAME")
    mod_m1.thickness = 0.07

    tet2_verts = [(-x, -y, -z) for x, y, z in tet1_verts]
    m_tet2 = bpy.data.meshes.new("Merkaba_Tet2")
    m_tet2.from_pydata(tet2_verts, tet1_edges, [])
    o_tet2 = bpy.data.objects.new("Merkaba_Tet2", m_tet2)
    foreground_col.objects.link(o_tet2)
    o_tet2.color = (1.0, 0.85, 0.15, 1.0)
    mod_m2 = o_tet2.modifiers.new("Wire", "WIREFRAME")
    mod_m2.thickness = 0.07

    keyframe_ease_in(
        o_tet1, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (math.radians(140 * speed_factor), math.radians(180 * speed_factor), 0.0)
    )
    keyframe_ease_in(
        o_tet2, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (-math.radians(140 * speed_factor), -math.radians(180 * speed_factor), 0.0)
    )

    # Central Singularity Core
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.65, location=(0,0,0))
    core = bpy.context.active_object
    link_to_foreground(core)
    core.color = (0.45, 1.0, 0.25, 1.0)
    mod_c = core.modifiers.new("Wire", "WIREFRAME")
    mod_c.thickness = 0.05

    # Armillary Gimbal Rings
    gimbal_configs = [
        (5.2, (math.radians(90), 0, 0), (1.0, 0.12, 0.65, 1.0), (180, 0, 0)),
        (5.8, (0, math.radians(90), math.radians(45)), (0.05, 0.95, 1.0, 1.0), (0, 220, 0)),
        (6.4, (math.radians(45), math.radians(30), 0), (0.75, 0.20, 1.0, 1.0), (0, 0, 160)),
    ]
    for g_rad, g_rot, g_col, g_spin in gimbal_configs:
        bpy.ops.mesh.primitive_torus_add(major_radius=g_rad, minor_radius=0.08, major_segments=64, minor_segments=8)
        g_ring = bpy.context.active_object
        link_to_foreground(g_ring)
        g_ring.rotation_euler = g_rot
        g_ring.color = g_col
        mod_gr = g_ring.modifiers.new("Wire", "WIREFRAME")
        mod_gr.thickness = 0.04
        keyframe_ease_in(
            g_ring, 'rotation_euler',
            g_rot,
            (g_rot[0] + math.radians(g_spin[0] * speed_factor),
             g_rot[1] + math.radians(g_spin[1] * speed_factor),
             g_rot[2] + math.radians(g_spin[2] * speed_factor))
        )

    # Camera orbital motion around hypercube
    target.location = (0.0, 0.0, 0.0)
    cam_start = (8.5, -12.5, 6.2)
    cam_end = (-11.0, -9.0, 4.5)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

elif trippy_mode == 2:
    # Mode 2: Psychedelic Torus Knot (Möbius Infinity Coil) with Whirlpool Starfield
    make_trippy_starfield(count=6800, mode="spherical_whirlpool", seed=c_seed * 29 + 303)

    p, q = 3, 5
    R, r, h = 3.8, 1.45, 1.85
    num_steps = 380

    knot_centerline = []
    for i in range(num_steps):
        phi = (i / float(num_steps)) * 2.0 * math.pi
        r_curr = R + r * math.cos(q * phi)
        kx = r_curr * math.cos(p * phi)
        ky = r_curr * math.sin(p * phi)
        kz = -h * math.sin(q * phi)
        knot_centerline.append((kx, ky, kz))

    ribbon_offsets = [
        (0.35, 0.0, (0.05, 0.95, 1.0, 1.0)),   # Cyan
        (-0.35, 0.0, (1.0, 0.12, 0.65, 1.0)),  # Magenta
        (0.0, 0.35, (0.40, 1.0, 0.20, 1.0)),   # Lime
        (0.0, -0.35, (1.0, 0.85, 0.15, 1.0)),  # Gold
    ]

    knot_root = bpy.data.objects.new("TorusKnotRoot", None)
    foreground_col.objects.link(knot_root)

    for s_idx, (ox, oz, col) in enumerate(ribbon_offsets):
        s_verts = []
        s_edges = []
        for i in range(num_steps):
            phi = (i / float(num_steps)) * 2.0 * math.pi
            kx, ky, kz = knot_centerline[i]
            next_pt = knot_centerline[(i + 1) % num_steps]
            tx, ty, tz = next_pt[0] - kx, next_pt[1] - ky, next_pt[2] - kz
            tl = math.sqrt(tx*tx + ty*ty + tz*tz) or 1.0
            nx, ny, nz = -ty/tl, tx/tl, 0.0
            bx, by, bz = 0.0, 0.0, 1.0

            vx = kx + nx * ox + bx * oz
            vy = ky + ny * ox + by * oz
            vz = kz + nz * ox + bz * oz
            s_verts.append((vx, vy, vz))
            s_edges.append((i, (i + 1) % num_steps))

        m_strand = bpy.data.meshes.new("KnotStrand_" + str(s_idx))
        m_strand.from_pydata(s_verts, s_edges, [])
        o_strand = bpy.data.objects.new("KnotStrand_" + str(s_idx), m_strand)
        foreground_col.objects.link(o_strand)
        o_strand.parent = knot_root
        o_strand.color = col
        mod_s = o_strand.modifiers.new("Wire", "WIREFRAME")
        mod_s.thickness = 0.06

    # Central Pulsating Crystal Core
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.35, location=(0,0,0))
    core = bpy.context.active_object
    link_to_foreground(core)
    core.parent = knot_root
    core.color = (1.0, 0.15, 0.70, 1.0)
    mod_c = core.modifiers.new("Wire", "WIREFRAME")
    mod_c.thickness = 0.08

    # Spin Torus Knot
    keyframe_ease_in(
        knot_root, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (math.radians(80 * speed_factor), math.radians(150 * speed_factor), math.radians(60 * speed_factor))
    )

    target.location = (0.0, 0.0, 0.0)
    cam_start = (6.2, -9.5, 4.8)
    cam_end = (-8.5, -7.0, -3.5)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

elif trippy_mode == 3:
    # Mode 3: Cosmic Sacred Lotus / Mandala of Light
    make_trippy_starfield(count=6500, mode="spherical", seed=c_seed * 31 + 404)

    mandala_root = bpy.data.objects.new("MandalaRoot", None)
    foreground_col.objects.link(mandala_root)

    # Outer Mandala Tier (16 Curved Petals)
    num_petals_outer = 16
    for i in range(num_petals_outer):
        ang = i * (2.0 * math.pi / float(num_petals_outer))
        bpy.ops.mesh.primitive_torus_add(major_radius=4.8, minor_radius=0.18, major_segments=32, minor_segments=6)
        petal = bpy.context.active_object
        link_to_foreground(petal)
        petal.parent = mandala_root
        petal.scale = (0.35, 1.0, 0.45)
        petal.rotation_euler = (math.radians(52), math.radians(18), ang)
        petal.location = (3.2 * math.cos(ang), 3.2 * math.sin(ang), 0.4 * math.sin(ang * 4))
        petal.color = (0.75, 0.15, 1.0, 1.0) if (i % 2 == 0) else (0.05, 0.95, 1.0, 1.0)
        mod_p = petal.modifiers.new("Wire", "WIREFRAME")
        mod_p.thickness = 0.05

    # Middle Mandala Tier (12 Diamond Rosette Petals)
    num_petals_mid = 12
    for i in range(num_petals_mid):
        ang = i * (2.0 * math.pi / float(num_petals_mid)) + (math.pi / float(num_petals_mid))
        bpy.ops.mesh.primitive_torus_add(major_radius=2.8, minor_radius=0.14, major_segments=28, minor_segments=6)
        petal = bpy.context.active_object
        link_to_foreground(petal)
        petal.parent = mandala_root
        petal.scale = (0.42, 0.85, 0.42)
        petal.rotation_euler = (math.radians(-42), math.radians(12), ang)
        petal.location = (1.8 * math.cos(ang), 1.8 * math.sin(ang), -0.3)
        petal.color = (1.0, 0.12, 0.65, 1.0) if (i % 2 == 0) else (1.0, 0.85, 0.15, 1.0)
        mod_p = petal.modifiers.new("Wire", "WIREFRAME")
        mod_p.thickness = 0.05

    # Concentric Gear Rings
    gear_configs = [
        (6.2, 32, (0.35, 1.0, 0.20, 1.0), 0.04),
        (3.9, 24, (0.05, 0.95, 1.0, 1.0), 0.05),
        (1.5, 16, (1.0, 0.85, 0.15, 1.0), 0.06),
    ]
    for g_rad, g_pts, g_col, g_thick in gear_configs:
        g_verts, g_edges = [], []
        for p in range(g_pts * 2):
            theta = p * (math.pi / float(g_pts))
            r = g_rad * (1.06 if p % 2 == 0 else 0.94)
            g_verts.append((r * math.cos(theta), r * math.sin(theta), 0.0))
            g_edges.append((p, (p + 1) % (g_pts * 2)))
        m_gear = bpy.data.meshes.new("Gear_" + str(g_rad))
        m_gear.from_pydata(g_verts, g_edges, [])
        o_gear = bpy.data.objects.new("Gear_" + str(g_rad), m_gear)
        foreground_col.objects.link(o_gear)
        o_gear.parent = mandala_root
        o_gear.color = g_col
        mod_g = o_gear.modifiers.new("Wire", "WIREFRAME")
        mod_g.thickness = g_thick

    # Jewel Core & Satellite Diamonds
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.95, location=(0,0,0.2))
    core = bpy.context.active_object
    link_to_foreground(core)
    core.parent = mandala_root
    core.color = (1.0, 1.0, 1.0, 1.0)
    mod_c = core.modifiers.new("Wire", "WIREFRAME")
    mod_c.thickness = 0.08

    for s_i in range(8):
        s_ang = s_i * (2.0 * math.pi / 8.0)
        sx, sy = 5.2 * math.cos(s_ang), 5.2 * math.sin(s_ang)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.45, location=(sx, sy, 0.0))
        sat = bpy.context.active_object
        link_to_foreground(sat)
        sat.parent = mandala_root
        sat.color = (0.05, 0.95, 1.0, 1.0) if (s_i % 2 == 0) else (1.0, 0.12, 0.65, 1.0)
        mod_s = sat.modifiers.new("Wire", "WIREFRAME")
        mod_s.thickness = 0.05

    keyframe_ease_in(
        mandala_root, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (0.0, 0.0, math.radians(160 * speed_factor))
    )

    target.location = (0.0, 0.0, 0.2)
    cam_start = (0.0, -12.5, 4.2)
    cam_end = (0.0, -5.2, 1.5)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

elif trippy_mode == 4:
    # Mode 4: Gravitational Singularity & Accretion Vortex
    make_trippy_starfield(count=7000, mode="spherical_whirlpool", seed=c_seed * 37 + 505)

    # Central Event Horizon Void
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=2.1, location=(0,0,0))
    singularity = bpy.context.active_object
    link_to_foreground(singularity)
    singularity.color = (0.0, 0.0, 0.0, 1.0)
    if singularity.data and len(singularity.data.polygons) > 0:
        singularity.data.polygons.foreach_set("use_smooth", [True] * len(singularity.data.polygons))
        singularity.data.update()

    # Einstein Photon Corona Ring
    bpy.ops.mesh.primitive_torus_add(major_radius=2.25, minor_radius=0.08, major_segments=64, minor_segments=8)
    photon_ring = bpy.context.active_object
    link_to_foreground(photon_ring)
    photon_ring.rotation_euler = (math.radians(90), 0, 0)
    photon_ring.color = (0.05, 0.95, 1.0, 1.0)
    mod_pr = photon_ring.modifiers.new("Wire", "WIREFRAME")
    mod_pr.thickness = 0.04
    keyframe_ease_in(photon_ring, 'rotation_euler', (math.radians(90), 0, 0), (math.radians(90), 0, math.radians(280 * speed_factor)))

    # Warped Accretion Disk
    disk_root = bpy.data.objects.new("AccretionDiskRoot", None)
    foreground_col.objects.link(disk_root)
    disk_root.rotation_euler = (math.radians(72), math.radians(15), math.radians(28))

    c_cycle = [
        (1.0, 0.85, 0.12, 1.0),
        (1.0, 0.18, 0.60, 1.0),
        (0.35, 1.0, 0.20, 1.0),
        (0.05, 0.95, 1.0, 1.0),
    ]
    num_disk_rings = 14
    for d_i in range(num_disk_rings):
        r_val = 2.8 + d_i * 0.52
        bpy.ops.mesh.primitive_torus_add(
            major_radius=r_val, minor_radius=0.07,
            major_segments=64, minor_segments=6,
            location=(0, 0, 0.12 * math.sin(d_i * 0.8))
        )
        d_ring = bpy.context.active_object
        link_to_foreground(d_ring)
        d_ring.parent = disk_root
        d_ring.scale = (1.0, 1.0, 0.35 + 0.15 * math.cos(d_i * 0.6))
        d_ring.color = c_cycle[d_i % len(c_cycle)]
        mod_dr = d_ring.modifiers.new("Wire", "WIREFRAME")
        mod_dr.thickness = 0.045

        # Differential Keplerian rotation: inner rings rotate faster than outer rings
        spin_speed = (360.0 / ((d_i + 2) ** 0.65)) * speed_factor
        keyframe_ease_in(
            d_ring, 'rotation_euler',
            (0.0, 0.0, math.radians(d_i * 25)),
            (0.0, 0.0, math.radians(d_i * 25 + spin_speed))
        )

    # 6 Spiral Plasma Filaments
    for sp_i in range(6):
        sp_ang_base = sp_i * (2.0 * math.pi / 6.0)
        sp_verts, sp_edges = [], []
        for st in range(90):
            theta = sp_ang_base + st * 0.16
            r_sp = 2.4 + 0.085 * (st ** 1.15)
            sp_verts.append((r_sp * math.cos(theta), r_sp * math.sin(theta), 0.25 * math.sin(st * 0.3)))
            if st > 0:
                sp_edges.append((st - 1, st))
        m_sp = bpy.data.meshes.new("SpiralArm_" + str(sp_i))
        m_sp.from_pydata(sp_verts, sp_edges, [])
        o_sp = bpy.data.objects.new("SpiralArm_" + str(sp_i), m_sp)
        foreground_col.objects.link(o_sp)
        o_sp.parent = disk_root
        o_sp.color = (1.0, 1.0, 1.0, 1.0) if sp_i % 2 == 0 else (0.05, 0.95, 1.0, 1.0)
        mod_sp = o_sp.modifiers.new("Wire", "WIREFRAME")
        mod_sp.thickness = 0.06

    keyframe_ease_in(
        disk_root, 'rotation_euler',
        (math.radians(72), math.radians(15), math.radians(28)),
        (math.radians(72), math.radians(15), math.radians(28 + 120 * speed_factor))
    )

    target.location = (0.0, 0.0, 0.0)
    cam_start = (-4.5, -14.0, 3.8)
    cam_end = (4.5, -9.5, 2.2)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

elif trippy_mode == 5:
    # Mode 5: Metatron's Cube & Nested Platonic Solids
    make_trippy_starfield(count=6800, mode="spiral_corridor", travel_dist=200.0, seed=c_seed * 41 + 606)

    metatron_root = bpy.data.objects.new("MetatronRoot", None)
    foreground_col.objects.link(metatron_root)

    r_inner, r_outer = 2.4, 4.8
    node_coords = [(0.0, 0.0, 0.0)]
    for i in range(6):
        ang = i * (math.pi / 3.0)
        node_coords.append((r_inner * math.cos(ang), r_inner * math.sin(ang), 0.0))
    for i in range(6):
        ang = i * (math.pi / 3.0) + (math.pi / 6.0)
        node_coords.append((r_outer * math.cos(ang), r_outer * math.sin(ang), 0.0))

    for idx, (nx, ny, nz) in enumerate(node_coords):
        rad = 0.32 if idx == 0 else (0.24 if idx <= 6 else 0.20)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rad, location=(nx, ny, nz))
        node_obj = bpy.context.active_object
        link_to_foreground(node_obj)
        node_obj.parent = metatron_root
        node_obj.color = (1.0, 1.0, 1.0, 1.0) if idx == 0 else ((0.05, 0.95, 1.0, 1.0) if idx <= 6 else (1.0, 0.12, 0.65, 1.0))
        mod = node_obj.modifiers.new("Wire", "WIREFRAME")
        mod.thickness = 0.04

    strut_edges = []
    verts = list(node_coords)
    for i in range(len(node_coords)):
        for j in range(i + 1, len(node_coords)):
            dx = node_coords[i][0] - node_coords[j][0]
            dy = node_coords[i][1] - node_coords[j][1]
            if math.sqrt(dx*dx + dy*dy) < 5.8:
                strut_edges.append((i, j))

    m_struts = bpy.data.meshes.new("MetatronStruts")
    m_struts.from_pydata(verts, strut_edges, [])
    o_struts = bpy.data.objects.new("MetatronStruts", m_struts)
    foreground_col.objects.link(o_struts)
    o_struts.parent = metatron_root
    o_struts.color = (1.0, 0.85, 0.15, 1.0)
    mod_s = o_struts.modifiers.new("Wire", "WIREFRAME")
    mod_s.thickness = 0.035

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=4.4, location=(0,0,0))
    ico_outer = bpy.context.active_object
    link_to_foreground(ico_outer)
    ico_outer.parent = metatron_root
    ico_outer.rotation_euler = (math.radians(25), math.radians(45), 0)
    ico_outer.color = (0.05, 0.95, 1.0, 1.0)
    mod_io = ico_outer.modifiers.new("Wire", "WIREFRAME")
    mod_io.thickness = 0.05

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=2.6, location=(0,0,0))
    oct_mid = bpy.context.active_object
    link_to_foreground(oct_mid)
    oct_mid.parent = metatron_root
    oct_mid.rotation_euler = (math.radians(-35), 0, math.radians(45))
    oct_mid.color = (0.35, 1.0, 0.20, 1.0)
    mod_om = oct_mid.modifiers.new("Wire", "WIREFRAME")
    mod_om.thickness = 0.06

    bpy.ops.mesh.primitive_cube_add(size=1.6, location=(0,0,0))
    cube_inner = bpy.context.active_object
    link_to_foreground(cube_inner)
    cube_inner.parent = metatron_root
    cube_inner.rotation_euler = (math.radians(45), math.radians(35), math.radians(15))
    cube_inner.color = (1.0, 0.12, 0.65, 1.0)
    mod_ci = cube_inner.modifiers.new("Wire", "WIREFRAME")
    mod_ci.thickness = 0.06

    bpy.ops.mesh.primitive_torus_add(major_radius=5.4, minor_radius=0.08, major_segments=64, minor_segments=6)
    halo = bpy.context.active_object
    link_to_foreground(halo)
    halo.parent = metatron_root
    halo.color = (0.75, 0.20, 1.0, 1.0)
    mod_h = halo.modifiers.new("Wire", "WIREFRAME")
    mod_h.thickness = 0.04

    keyframe_ease_in(
        metatron_root, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (math.radians(80 * speed_factor), math.radians(140 * speed_factor), math.radians(60 * speed_factor))
    )

    target.location = (0.0, 0.0, 0.0)
    cam_start = (8.0, -12.0, 5.5)
    cam_end = (-10.5, -9.0, 4.0)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

elif trippy_mode == 6:
    # Mode 6: Psychedelic Double-Helix DNA Vortex
    make_trippy_starfield(count=7000, mode="spiral_corridor", travel_dist=280.0, seed=c_seed * 43 + 707)

    helix_radius = 4.2
    total_turns = 8.5
    total_steps = 300
    helix_length = 260.0
    step_dy = helix_length / float(total_steps)

    strand_a_verts, strand_b_verts = [], []
    strand_a_edges, strand_b_edges = [], []
    rung_verts, rung_edges = [], []
    r_vcount = 0

    for s in range(total_steps):
        theta = s * (total_turns * 2.0 * math.pi / float(total_steps))
        y = s * step_dy - 10.0
        ax = helix_radius * math.cos(theta)
        az = helix_radius * math.sin(theta)
        bx = helix_radius * math.cos(theta + math.pi)
        bz = helix_radius * math.sin(theta + math.pi)
        strand_a_verts.append((ax, y, az))
        strand_b_verts.append((bx, y, bz))
        if s > 0:
            strand_a_edges.append((s - 1, s))
            strand_b_edges.append((s - 1, s))
        if s % 4 == 0:
            rung_verts.append((ax, y, az))
            rung_verts.append((bx, y, bz))
            rung_edges.append((r_vcount, r_vcount + 1))
            mx, mz = (ax + bx) * 0.5, (az + bz) * 0.5
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.22, location=(mx, y, mz))
            bead = bpy.context.active_object
            link_to_foreground(bead)
            bead.color = (0.35, 1.0, 0.20, 1.0)
            mod_b = bead.modifiers.new("Wire", "WIREFRAME")
            mod_b.thickness = 0.04
            r_vcount += 2

    m_a = bpy.data.meshes.new("Helix_StrandA")
    m_a.from_pydata(strand_a_verts, strand_a_edges, [])
    o_a = bpy.data.objects.new("Helix_StrandA", m_a)
    foreground_col.objects.link(o_a)
    o_a.color = (0.05, 0.95, 1.0, 1.0)
    mod_a = o_a.modifiers.new("Wire", "WIREFRAME")
    mod_a.thickness = 0.07

    m_b = bpy.data.meshes.new("Helix_StrandB")
    m_b.from_pydata(strand_b_verts, strand_b_edges, [])
    o_b = bpy.data.objects.new("Helix_StrandB", m_b)
    foreground_col.objects.link(o_b)
    o_b.color = (1.0, 0.12, 0.65, 1.0)
    mod_b = o_b.modifiers.new("Wire", "WIREFRAME")
    mod_b.thickness = 0.07

    m_r = bpy.data.meshes.new("Helix_Rungs")
    m_r.from_pydata(rung_verts, rung_edges, [])
    o_r = bpy.data.objects.new("Helix_Rungs", m_r)
    foreground_col.objects.link(o_r)
    o_r.color = (1.0, 0.85, 0.15, 1.0)
    mod_r = o_r.modifiers.new("Wire", "WIREFRAME")
    mod_r.thickness = 0.045

    for i in range(12):
        y_ring = i * 20.0
        bpy.ops.mesh.primitive_torus_add(major_radius=helix_radius * 1.35, minor_radius=0.10, major_segments=48, minor_segments=6, location=(0, y_ring, 0))
        h_ring = bpy.context.active_object
        link_to_foreground(h_ring)
        h_ring.rotation_euler = (math.radians(90), 0, math.radians(i * 30))
        h_ring.color = (0.75, 0.20, 1.0, 1.0) if i % 2 == 0 else (0.05, 0.95, 1.0, 1.0)
        mod_hr = h_ring.modifiers.new("Wire", "WIREFRAME")
        mod_hr.thickness = 0.04

    start_y = -15.0
    end_y = helix_length - 40.0
    target.location = (0.0, end_y + 1000.0, 0.0)
    roll_dir = 1 if (clip_idx % 2 == 0) else -1
    cam_data.lens_unit = 'MILLIMETERS'

    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * (tau ** 1.85)
        cam.location = (0.0, y_val, 0.0)
        cam.keyframe_insert('location', frame=f)

        roll_val = math.radians((160.0 + 80.0 * speed_factor) * roll_dir * (tau ** 1.2))
        cam_lens.rotation_euler = (0.0, 0.0, roll_val)
        cam_lens.keyframe_insert('rotation_euler', frame=f)

        lens_val = 26.0 - 5.0 * (tau ** 1.5)
        cam_data.lens = lens_val
        cam_data.keyframe_insert('lens', frame=f)

elif trippy_mode == 7:
    # Mode 7: Cybernetic Astrolabe / Stargate Chronometer
    make_trippy_starfield(count=6800, mode="spherical", seed=c_seed * 47 + 808)

    astrolabe_root = bpy.data.objects.new("AstrolabeRoot", None)
    foreground_col.objects.link(astrolabe_root)

    astrolabe_configs = [
        (6.4, (math.radians(75), math.radians(12), 0), (0.05, 0.95, 1.0, 1.0), 48, 12, 120),
        (5.2, (math.radians(30), math.radians(85), math.radians(45)), (1.0, 0.12, 0.65, 1.0), 36, 8, -160),
        (4.1, (math.radians(-50), math.radians(20), math.radians(70)), (1.0, 0.85, 0.15, 1.0), 28, 6, 200),
        (3.0, (math.radians(80), math.radians(-40), math.radians(15)), (0.35, 1.0, 0.20, 1.0), 20, 4, -240),
        (2.0, (math.radians(10), math.radians(55), math.radians(-30)), (0.75, 0.20, 1.0, 1.0), 16, 4, 300),
    ]

    for idx, (rad, rot, col, teeth, spokes, spin_deg) in enumerate(astrolabe_configs):
        bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=0.075, major_segments=teeth * 2, minor_segments=6, location=(0,0,0))
        ring_obj = bpy.context.active_object
        link_to_foreground(ring_obj)
        ring_obj.parent = astrolabe_root
        ring_obj.rotation_euler = rot
        ring_obj.color = col
        mod_r = ring_obj.modifiers.new("Wire", "WIREFRAME")
        mod_r.thickness = 0.045

        spoke_verts, spoke_edges = [], []
        sv_idx = 0
        for sp in range(spokes):
            s_ang = sp * (2.0 * math.pi / float(spokes))
            spoke_verts.append((0.0, 0.0, 0.0))
            spoke_verts.append((rad * math.cos(s_ang), rad * math.sin(s_ang), 0.0))
            spoke_edges.append((sv_idx, sv_idx + 1))
            sv_idx += 2
        m_spokes = bpy.data.meshes.new("Astrolabe_Spokes_" + str(idx))
        m_spokes.from_pydata(spoke_verts, spoke_edges, [])
        o_spokes = bpy.data.objects.new("Astrolabe_Spokes_" + str(idx), m_spokes)
        foreground_col.objects.link(o_spokes)
        o_spokes.parent = ring_obj
        o_spokes.color = col
        mod_sp = o_spokes.modifiers.new("Wire", "WIREFRAME")
        mod_sp.thickness = 0.035

        keyframe_ease_in(
            ring_obj, 'rotation_euler',
            rot,
            (rot[0] + math.radians(spin_deg * speed_factor), rot[1], rot[2])
        )

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.05, location=(0,0,0))
    core = bpy.context.active_object
    link_to_foreground(core)
    core.parent = astrolabe_root
    core.color = (1.0, 1.0, 1.0, 1.0)
    mod_c = core.modifiers.new("Wire", "WIREFRAME")
    mod_c.thickness = 0.08

    for r_i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.35 + r_i * 0.35, minor_radius=0.04, major_segments=36, minor_segments=4)
        rip = bpy.context.active_object
        link_to_foreground(rip)
        rip.parent = astrolabe_root
        rip.rotation_euler = (math.radians(90), 0, math.radians(r_i * 45))
        rip.color = (0.05, 0.95, 1.0, 1.0)
        mod_rip = rip.modifiers.new("Wire", "WIREFRAME")
        mod_rip.thickness = 0.035

    target.location = (0.0, 0.0, 0.0)
    cam_start = (7.5, -11.5, 5.2)
    cam_end = (-9.0, -8.5, -3.8)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

elif trippy_mode == 8:
    # Mode 8: Infinite Crystalline Prism Palace
    make_trippy_starfield(count=6800, mode="spherical", seed=c_seed * 53 + 909)

    palace_root = bpy.data.objects.new("PrismPalaceRoot", None)
    foreground_col.objects.link(palace_root)

    crystal_palette = [
        (0.05, 0.95, 1.0, 1.0),  # Electric Cyan
        (0.75, 0.20, 1.0, 1.0),  # Violet
        (1.0, 0.12, 0.65, 1.0),  # Hot Magenta
        (0.35, 1.0, 0.20, 1.0),  # Acid Lime
        (1.0, 0.85, 0.15, 1.0),  # Solar Gold
    ]
    crystal_positions = [
        (0.0, 0.0, -1.0, 7.8, 1.25, 0.0, 0.0, 0),
        (-3.2, 1.2, -1.5, 6.2, 0.95, -12.0, 15.0, 1),
        (3.4, 0.8, -1.5, 6.5, 1.05, 14.0, -12.0, 2),
        (-1.8, -2.5, -2.0, 5.0, 0.80, -20.0, -10.0, 3),
        (2.0, -2.2, -2.0, 5.2, 0.85, 18.0, 14.0, 4),
        (-4.5, -1.0, -2.2, 4.6, 0.70, -25.0, 18.0, 2),
        (4.8, -0.5, -2.2, 4.8, 0.75, 22.0, -20.0, 0),
        (0.0, 3.8, -1.2, 7.0, 1.10, 8.0, 0.0, 1),
        (-2.5, 3.2, -1.5, 5.8, 0.85, -10.0, -14.0, 4),
        (2.6, 3.0, -1.5, 6.0, 0.90, 12.0, 12.0, 3),
    ]

    for idx, (cx, cy, cz, h, r, tx, ty, c_idx) in enumerate(crystal_positions):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r, depth=h * 0.75, location=(cx, cy, cz + (h * 0.75 * 0.5)))
        c_body = bpy.context.active_object
        link_to_foreground(c_body)
        c_body.parent = palace_root
        c_body.rotation_euler = (math.radians(tx), math.radians(ty), math.radians(idx * 30))
        c_body.color = crystal_palette[c_idx]
        mod_b = c_body.modifiers.new("Wire", "WIREFRAME")
        mod_b.thickness = 0.045

        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0.0, depth=h * 0.25, location=(cx, cy, cz + h * 0.75 + (h * 0.25 * 0.5)))
        c_cap = bpy.context.active_object
        link_to_foreground(c_cap)
        c_cap.parent = palace_root
        c_cap.rotation_euler = (math.radians(tx), math.radians(ty), math.radians(idx * 30))
        c_cap.color = (1.0, 1.0, 1.0, 1.0)
        mod_c = c_cap.modifiers.new("Wire", "WIREFRAME")
        mod_c.thickness = 0.05

    for g_i in range(8):
        g_ang = g_i * (2.0 * math.pi / 8.0)
        gx, gy = 4.2 * math.cos(g_ang), 4.2 * math.sin(g_ang)
        gz = 2.5 + 0.8 * math.sin(g_i * 2.1)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.38, location=(gx, gy, gz))
        gem = bpy.context.active_object
        link_to_foreground(gem)
        gem.parent = palace_root
        gem.color = crystal_palette[(g_i + 1) % len(crystal_palette)]
        mod_g = gem.modifiers.new("Wire", "WIREFRAME")
        mod_g.thickness = 0.04

    for r_i, rad in enumerate([3.5, 5.0, 6.5]):
        bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=0.035, major_segments=48, minor_segments=4, location=(0, 0, 1.8 + r_i * 1.2))
        plane_ring = bpy.context.active_object
        link_to_foreground(plane_ring)
        plane_ring.parent = palace_root
        plane_ring.rotation_euler = (math.radians(45 * (r_i + 1)), math.radians(30 * r_i), 0)
        plane_ring.color = (0.05, 0.95, 1.0, 1.0)
        mod_pr = plane_ring.modifiers.new("Wire", "WIREFRAME")
        mod_pr.thickness = 0.035

    keyframe_ease_in(
        palace_root, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (0.0, 0.0, math.radians(90 * speed_factor))
    )

    target.location = (0.0, 0.0, 2.5)
    cam_start = (0.0, -11.0, 2.2)
    cam_end = (0.0, -5.5, 4.8)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

elif trippy_mode == 9:
    # Mode 9: Hyper-Dimensional Klein Bottle / Möbius Vortex
    make_trippy_starfield(count=7000, mode="spherical_whirlpool", seed=c_seed * 59 + 1010)

    klein_root = bpy.data.objects.new("KleinRoot", None)
    foreground_col.objects.link(klein_root)

    u_steps, v_steps = 48, 24
    a_val = 3.2
    k_verts, k_faces = [], []
    for i in range(u_steps):
        u = (i / float(u_steps)) * 2.0 * math.pi
        cos_u, sin_u = math.cos(u), math.sin(u)
        cos_u2, sin_u2 = math.cos(u * 0.5), math.sin(u * 0.5)
        for j in range(v_steps):
            v = (j / float(v_steps)) * 2.0 * math.pi
            sin_v, sin_2v = math.sin(v), math.sin(2.0 * v)
            rad_term = a_val + cos_u2 * sin_v - sin_u2 * sin_2v
            kx = rad_term * cos_u
            ky = rad_term * sin_u
            kz = (sin_u2 * sin_v + cos_u2 * sin_2v) * 2.2
            k_verts.append((kx, ky, kz))

    for i in range(u_steps):
        next_i = (i + 1) % u_steps
        for j in range(v_steps):
            next_j = (j + 1) % v_steps
            k_faces.append((i * v_steps + j, next_i * v_steps + j, next_i * v_steps + next_j, i * v_steps + next_j))

    m_klein = bpy.data.meshes.new("KleinBottle")
    m_klein.from_pydata(k_verts, [], k_faces)
    o_klein = bpy.data.objects.new("KleinBottle", m_klein)
    foreground_col.objects.link(o_klein)
    o_klein.parent = klein_root
    o_klein.color = (1.0, 0.12, 0.65, 1.0)
    mod_k = o_klein.modifiers.new("Wire", "WIREFRAME")
    mod_k.thickness = 0.045

    pulse_palette = [(0.05, 0.95, 1.0, 1.0), (0.35, 1.0, 0.20, 1.0), (1.0, 0.85, 0.15, 1.0), (0.75, 0.20, 1.0, 1.0)]
    for p_idx in range(8):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.6 + 0.35 * (p_idx % 4), minor_radius=0.06, major_segments=36, minor_segments=4)
        p_ring = bpy.context.active_object
        link_to_foreground(p_ring)
        p_ring.parent = klein_root
        p_ring.rotation_euler = (math.radians(p_idx * 45), math.radians(p_idx * 25), 0)
        p_ring.color = pulse_palette[p_idx % len(pulse_palette)]
        mod_pr = p_ring.modifiers.new("Wire", "WIREFRAME")
        mod_pr.thickness = 0.04

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.95, location=(0,0,0))
    core = bpy.context.active_object
    link_to_foreground(core)
    core.parent = klein_root
    core.color = (0.35, 1.0, 0.20, 1.0)
    mod_c = core.modifiers.new("Wire", "WIREFRAME")
    mod_c.thickness = 0.07

    keyframe_ease_in(
        klein_root, 'rotation_euler',
        (0.0, 0.0, 0.0),
        (math.radians(90 * speed_factor), math.radians(160 * speed_factor), math.radians(70 * speed_factor))
    )

    target.location = (0.0, 0.0, 0.0)
    cam_start = (6.8, -10.5, 4.5)
    cam_end = (-8.0, -8.0, -3.2)
    keyframe_ease_in(cam, 'location', cam_start, cam_end)

'''
