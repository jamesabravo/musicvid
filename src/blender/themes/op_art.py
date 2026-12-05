#!/usr/bin/env python3
"""
Op-Art, Optical Illusion, and Geometric Insanity theme
"""

def generate_scene(ctx: dict = None) -> str:
    return '''
# =========================================================================
# OP-ART, WIREFRAME LATTICE TUNNELS & PSYCHEDELIC GEOMETRY
# 4 Hypnotic Optical Illusion Archetypes:
#   Mode 0: "▲ Grid" B&W Geometric Lattice Tunnel (Homage to Roland vd Velden / Space is Green)
#           Diamond/rhombus wireframe fences, receding perspective floor/ceil grids,
#           nested polygonal gateway portals, rhythmic forward zoom.
#   Mode 1: "The Geometry of Insanity" Stepped Rainbow Corridor (Homage to Pai Lactobacillus)
#           Concentric stepped portal frames with saturated rainbow bands,
#           high-contrast black & white checkerboard floor & ceiling, optical glyph side walls.
#   Mode 2: Optical Moiré Vortex & Geodesic Stargate
#           Counter-rotating high-density spoke wheels creating dynamic moiré fringes.
#   Mode 3: Hexagonal Honeycomb Infinite Wormhole
#           Continuous 6-sided honeycomb corridor with diagonal lattice ribs and forward camera roll.
# =========================================================================
if cam.constraints:
    for c_old in list(cam.constraints):
        cam.constraints.remove(c_old)
con = cam.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'

cam_data.clip_start = 0.10
cam_data.clip_end = 450.0
cam_data.lens = 22.0

op_mode = clip_idx % 4
op_rng = random.Random(c_seed * 419 + 73)
CORR_LEN = 130.0

if op_mode == 0:
    # Mode 0: "▲ Grid" B&W Geometric Lattice Tunnel
    scene.display.shading.light = 'FLAT'
    scene.display.shading.background_color = (0.0, 0.0, 0.0)

    # 1. Floor & Ceiling Perspective Grids
    def make_op_flat_grid(name, z_pos, wx_span=4.6, x_steps=18, y_steps=65):
        bm = bmesh.new()
        rows = []
        for jy in range(y_steps + 1):
            wy = -10.0 + jy * (CORR_LEN / float(y_steps))
            r_v = []
            for ix in range(x_steps + 1):
                wx = -wx_span + ix * (2.0 * wx_span / float(x_steps))
                r_v.append(bm.verts.new((wx, wy, z_pos)))
            rows.append(r_v)
        for jy in range(y_steps):
            for ix in range(x_steps):
                bm.faces.new((rows[jy][ix], rows[jy][ix + 1], rows[jy + 1][ix + 1], rows[jy + 1][ix]))
        mesh = bpy.data.meshes.new(name + "Mesh")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        foreground_col.objects.link(obj)
        obj.color = (1.0, 1.0, 1.0, 1.0)
        mod = obj.modifiers.new("Wire", "WIREFRAME")
        mod.thickness = 0.04
        mod.use_replace = True
        return obj

    make_op_flat_grid("FloorGrid", -3.6)
    make_op_flat_grid("CeilGrid", 3.6)

    # 2. Left & Right Criss-Cross Diamond Lattice Walls (with center vertices for 4-way diagonal wireframe)
    def make_op_diamond_wall(name, wx_pos, y_steps=55, z_steps=12, z_min=-3.6, z_max=3.6):
        bm = bmesh.new()
        rows = []
        for jy in range(y_steps + 1):
            wy = -10.0 + jy * (CORR_LEN / float(y_steps))
            r_v = []
            for iz in range(z_steps + 1):
                wz = z_min + iz * ((z_max - z_min) / float(z_steps))
                r_v.append(bm.verts.new((wx_pos, wy, wz)))
            rows.append(r_v)
        for jy in range(y_steps):
            for iz in range(z_steps):
                v0 = rows[jy][iz]
                v1 = rows[jy][iz + 1]
                v2 = rows[jy + 1][iz + 1]
                v3 = rows[jy + 1][iz]
                my = (v0.co.y + v2.co.y) * 0.5
                mz = (v0.co.z + v2.co.z) * 0.5
                vm = bm.verts.new((wx_pos, my, mz))
                bm.faces.new((v0, v1, vm))
                bm.faces.new((v1, v2, vm))
                bm.faces.new((v2, v3, vm))
                bm.faces.new((v3, v0, vm))
        mesh = bpy.data.meshes.new(name + "Mesh")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        foreground_col.objects.link(obj)
        obj.color = (1.0, 1.0, 1.0, 1.0)
        mod = obj.modifiers.new("Wire", "WIREFRAME")
        mod.thickness = 0.045
        mod.use_replace = True
        return obj

    make_op_diamond_wall("WallLeft", -5.2)
    make_op_diamond_wall("WallRight", 5.2)

    # 3. Geometric Nested Portal Gates (Annular ribbon frames with quad faces)
    num_gates = 11
    gate_spacing = 10.5
    for g_i in range(num_gates):
        wy = 6.0 + g_i * gate_spacing
        num_pts = 8 if (g_i % 2 == 0) else 6
        bm_gate = bmesh.new()
        for ring_i in range(3):
            r_scale = (1.0 - ring_i * 0.28)
            r_out = 5.4 * r_scale
            r_in = r_out - 0.16
            ov = [bm_gate.verts.new((r_out * math.cos(p * (2.0 * math.pi / float(num_pts)) + math.pi / float(num_pts)), wy, r_out * math.sin(p * (2.0 * math.pi / float(num_pts)) + math.pi / float(num_pts)))) for p in range(num_pts)]
            iv = [bm_gate.verts.new((r_in * math.cos(p * (2.0 * math.pi / float(num_pts)) + math.pi / float(num_pts)), wy, r_in * math.sin(p * (2.0 * math.pi / float(num_pts)) + math.pi / float(num_pts)))) for p in range(num_pts)]
            for p in range(num_pts):
                np = (p + 1) % num_pts
                bm_gate.faces.new((ov[p], ov[np], iv[np], iv[p]))
        m_gate = bpy.data.meshes.new("OpGate_" + str(g_i))
        bm_gate.to_mesh(m_gate)
        bm_gate.free()
        o_gate = bpy.data.objects.new("OpGate_" + str(g_i), m_gate)
        foreground_col.objects.link(o_gate)
        o_gate.color = (1.0, 1.0, 1.0, 1.0)
        mod_s = o_gate.modifiers.new("Solid", "SOLIDIFY")
        mod_s.thickness = 0.35
        mod_s.offset = 1.0

    # Forward camera glide with rhythmic FOV zoom
    travel_y = 70.0
    for f in range(1, total_f + 1):
        u_f = (f - 1) / float(max(1, total_f - 1))
        wy = u_f * travel_y
        cam.location = (0.0, wy, 0.0)
        target.location = (0.0, wy + 35.0, 0.0)
        cam_data.lens = 22.0 + 4.0 * math.sin(u_f * math.pi * 4.0)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)
        cam_data.keyframe_insert('lens', frame=f)

elif op_mode == 1:
    # Mode 1: "The Geometry of Insanity" Stepped Rainbow Corridor with Checkerboard Floor
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.background_color = (0.01, 0.01, 0.02)

    # 1. Checkerboard Floor & Ceiling
    def make_op_checker_plane(name_prefix, z_pos, wx_span=6.5, nx=18, ny=55):
        bm_white = bmesh.new()
        bm_black = bmesh.new()
        for jy in range(ny):
            y0 = -10.0 + jy * (CORR_LEN / float(ny))
            y1 = -10.0 + (jy + 1) * (CORR_LEN / float(ny))
            for ix in range(nx):
                x0 = -wx_span + ix * (2.0 * wx_span / float(nx))
                x1 = -wx_span + (ix + 1) * (2.0 * wx_span / float(nx))
                target_bm = bm_white if ((ix + jy) % 2 == 0) else bm_black
                v0 = target_bm.verts.new((x0, y0, z_pos))
                v1 = target_bm.verts.new((x1, y0, z_pos))
                v2 = target_bm.verts.new((x1, y1, z_pos))
                v3 = target_bm.verts.new((x0, y1, z_pos))
                target_bm.faces.new((v0, v1, v2, v3))
        m_w = bpy.data.meshes.new(str(name_prefix) + "_White_Mesh")
        bm_white.to_mesh(m_w)
        bm_white.free()
        o_w = bpy.data.objects.new(str(name_prefix) + "_White", m_w)
        foreground_col.objects.link(o_w)
        o_w.color = (0.97, 0.97, 0.98, 1.0)
        m_b = bpy.data.meshes.new(str(name_prefix) + "_Black_Mesh")
        bm_black.to_mesh(m_b)
        bm_black.free()
        o_b = bpy.data.objects.new(str(name_prefix) + "_Black", m_b)
        foreground_col.objects.link(o_b)
        o_b.color = (0.03, 0.03, 0.04, 1.0)

    make_op_checker_plane("Floor", -3.2)
    make_op_checker_plane("Ceil", 3.2)

    # 2. Stepped Concentric Rainbow Portals
    rainbow_palette = [
        (1.0, 0.05, 0.70, 1.0),  # Electric Magenta
        (1.0, 0.15, 0.05, 1.0),  # Hot Orange
        (1.0, 0.92, 0.05, 1.0),  # Bright Yellow
        (0.1, 0.98, 0.25, 1.0),  # Acid Lime
        (0.0, 0.90, 1.0, 1.0),   # Electric Cyan
        (0.2, 0.35, 1.0, 1.0),   # Deep Blue
    ]
    num_portals = 8
    portal_gap = 14.0
    for p_i in range(num_portals):
        wy = 8.0 + p_i * portal_gap
        for b_i in range(len(rainbow_palette)):
            col = rainbow_palette[b_i]
            scale_fac = 1.0 - b_i * 0.075
            bw = 6.2 * scale_fac
            bh = 3.6 * scale_fac
            thickness = 0.22
            bm = bmesh.new()
            ov0 = bm.verts.new((-bw, wy, -bh))
            ov1 = bm.verts.new((bw, wy, -bh))
            ov2 = bm.verts.new((bw, wy, bh))
            ov3 = bm.verts.new((-bw, wy, bh))
            iw = bw - thickness
            ih = bh - thickness
            iv0 = bm.verts.new((-iw, wy, -ih))
            iv1 = bm.verts.new((iw, wy, -ih))
            iv2 = bm.verts.new((iw, wy, ih))
            iv3 = bm.verts.new((-iw, wy, ih))
            bm.faces.new((ov0, ov1, iv1, iv0))
            bm.faces.new((ov1, ov2, iv2, iv1))
            bm.faces.new((ov2, ov3, iv3, iv2))
            bm.faces.new((ov3, ov0, iv0, iv3))
            m_band = bpy.data.meshes.new("Portal_" + str(p_i) + "_Band_" + str(b_i))
            bm.to_mesh(m_band)
            bm.free()
            o_band = bpy.data.objects.new("Portal_" + str(p_i) + "_Band_" + str(b_i), m_band)
            foreground_col.objects.link(o_band)
            o_band.color = col
            mod_s = o_band.modifiers.new("Solid", "SOLIDIFY")
            mod_s.thickness = 0.55
            mod_s.offset = 1.0

    # Center recursive portal aperture
    center_bm = bmesh.new()
    c_verts = [
        center_bm.verts.new((-2.4, 45.0, -1.4)),
        center_bm.verts.new((2.4, 45.0, -1.4)),
        center_bm.verts.new((2.4, 45.0, 1.4)),
        center_bm.verts.new((-2.4, 45.0, 1.4)),
    ]
    center_bm.faces.new(c_verts)
    m_c = bpy.data.meshes.new("CenterAperture")
    center_bm.to_mesh(m_c)
    center_bm.free()
    o_c = bpy.data.objects.new("CenterAperture", m_c)
    foreground_col.objects.link(o_c)
    o_c.color = (0.02, 0.02, 0.03, 1.0)
    mod_w = o_c.modifiers.new("Wire", "WIREFRAME")
    mod_w.thickness = 0.08

    # Forward camera glide through recursive rainbow chambers
    travel_y = 65.0
    for f in range(1, total_f + 1):
        u_f = (f - 1) / float(max(1, total_f - 1))
        wy = u_f * travel_y
        cam.location = (0.0, wy, 0.0)
        target.location = (0.0, wy + 40.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)

elif op_mode == 2:
    # Mode 2: Optical Moiré Vortex & Geodesic Stargate
    scene.display.shading.light = 'FLAT'
    scene.display.shading.background_color = (0.005, 0.005, 0.01)
    num_wheels = 14
    wheel_spacing = 8.5
    for w_i in range(num_wheels):
        wy = 5.0 + w_i * wheel_spacing
        rot_dir = 1 if (w_i % 2 == 0) else -1
        num_spokes = 28 if (w_i % 2 == 0) else 36
        radius = 5.5
        w = 0.05
        bm_spokes = bmesh.new()
        # 1. Solid quad ribbon spokes
        for sp_i in range(num_spokes):
            ang = sp_i * (2.0 * math.pi / float(num_spokes))
            dx = -w * math.sin(ang)
            dz = w * math.cos(ang)
            v0 = bm_spokes.verts.new((dx, wy, dz))
            v1 = bm_spokes.verts.new((-dx, wy, -dz))
            v2 = bm_spokes.verts.new((radius * math.cos(ang) - dx, wy, radius * math.sin(ang) - dz))
            v3 = bm_spokes.verts.new((radius * math.cos(ang) + dx, wy, radius * math.sin(ang) + dz))
            bm_spokes.faces.new((v0, v1, v2, v3))
        # 2. Solid outer rim
        r_in = radius - 0.15
        ov = [bm_spokes.verts.new((radius * math.cos(p * 2.0 * math.pi / float(num_spokes)), wy, radius * math.sin(p * 2.0 * math.pi / float(num_spokes)))) for p in range(num_spokes)]
        iv = [bm_spokes.verts.new((r_in * math.cos(p * 2.0 * math.pi / float(num_spokes)), wy, r_in * math.sin(p * 2.0 * math.pi / float(num_spokes)))) for p in range(num_spokes)]
        for p in range(num_spokes):
            np = (p + 1) % num_spokes
            bm_spokes.faces.new((ov[p], ov[np], iv[np], iv[p]))
        m_sp = bpy.data.meshes.new("MoireSpokes_" + str(w_i))
        bm_spokes.to_mesh(m_sp)
        bm_spokes.free()
        o_sp = bpy.data.objects.new("MoireSpokes_" + str(w_i), m_sp)
        foreground_col.objects.link(o_sp)
        o_sp.color = (1.0, 1.0, 1.0, 1.0) if (w_i % 3 == 0) else ((0.0, 0.95, 1.0, 1.0) if (w_i % 3 == 1) else (1.0, 0.1, 0.65, 1.0))
        keyframe_ease_in(
            o_sp, 'rotation_euler',
            (0.0, 0.0, 0.0),
            (0.0, math.radians(rot_dir * 180.0 * speed_factor), 0.0)
        )

    travel_y = 65.0
    for f in range(1, total_f + 1):
        u_f = (f - 1) / float(max(1, total_f - 1))
        wy = u_f * travel_y
        cam.location = (0.0, wy, 0.0)
        target.location = (0.0, wy + 40.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        target.keyframe_insert('location', frame=f)

else:
    # Mode 3: Hexagonal Honeycomb Infinite Wormhole
    scene.display.shading.light = 'FLAT'
    scene.display.shading.background_color = (0.0, 0.0, 0.0)
    num_rings = 45
    r_spacing = 3.2
    bm_hex = bmesh.new()
    all_rings_ov = []

    for r_i in range(num_rings):
        wy = -5.0 + r_i * r_spacing
        num_pts = 6
        radius = 5.2 + 0.3 * math.sin(r_i * 0.4)
        r_in = radius - 0.22
        ov = [bm_hex.verts.new((radius * math.cos(p * (2.0 * math.pi / float(num_pts)) + math.pi / 6.0), wy, radius * math.sin(p * (2.0 * math.pi / float(num_pts)) + math.pi / 6.0))) for p in range(num_pts)]
        iv = [bm_hex.verts.new((r_in * math.cos(p * (2.0 * math.pi / float(num_pts)) + math.pi / 6.0), wy, r_in * math.sin(p * (2.0 * math.pi / float(num_pts)) + math.pi / 6.0))) for p in range(num_pts)]
        for p in range(num_pts):
            np = (p + 1) % num_pts
            bm_hex.faces.new((ov[p], ov[np], iv[np], iv[p]))
        all_rings_ov.append(ov)

    # Longitudinal rails and diagonal lattice between rings
    for r_i in range(num_rings - 1):
        r1 = all_rings_ov[r_i]
        r2 = all_rings_ov[r_i + 1]
        for p in range(6):
            np = (p + 1) % 6
            bm_hex.faces.new((r1[p], r1[np], r2[np], r2[p]))

    m_hex = bpy.data.meshes.new("HexHoneycomb")
    bm_hex.to_mesh(m_hex)
    bm_hex.free()
    o_hex = bpy.data.objects.new("HexHoneycomb", m_hex)
    foreground_col.objects.link(o_hex)
    o_hex.color = (1.0, 1.0, 1.0, 1.0)
    mod_w = o_hex.modifiers.new("Wire", "WIREFRAME")
    mod_w.thickness = 0.045
    mod_w.use_replace = True

    travel_y = 65.0
    for f in range(1, total_f + 1):
        u_f = (f - 1) / float(max(1, total_f - 1))
        wy = u_f * travel_y
        roll = u_f * math.radians(120.0)
        cam.location = (0.0, wy, 0.0)
        cam_lens.rotation_euler = (0.0, 0.0, roll)
        target.location = (0.0, wy + 35.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        cam_lens.keyframe_insert('rotation_euler', frame=f)
        target.keyframe_insert('location', frame=f)

'''
