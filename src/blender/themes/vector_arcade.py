#!/usr/bin/env python3
"""
Vector Arcade, Battlezone, Wireframe Tank, and CRT Phosphor theme
"""

def generate_scene(ctx: dict = None) -> str:
    return '''
scene.display.shading.light = 'FLAT'
scene.display.shading.background_color = (0.005, 0.02, 0.01)
va_mode = clip_idx % 6
va_rnd = random.Random(c_seed + 1337)

col_green = (0.12, 1.0, 0.32, 1.0)
col_dark_green = (0.03, 0.35, 0.12, 1.0)
col_bright_green = (0.35, 1.0, 0.55, 1.0)
col_amber = (1.0, 0.72, 0.08, 1.0)
col_cyan = (0.1, 0.95, 0.95, 1.0)
col_red = (1.0, 0.22, 0.22, 1.0)
col_white = (0.95, 0.98, 1.0, 1.0)
col_blue = (0.2, 0.55, 1.0, 1.0)
col_bullet_magenta = (1.0, 0.08, 0.92, 1.0)

def va_wire(obj, thickness=0.05):
    mod = obj.modifiers.new("Wire", "WIREFRAME")
    mod.thickness = thickness
    mod.use_replace = True
    return mod

def make_asterisk_bullet(name):
    b_mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    v_center = bm.verts.new((0.0, 0.0, 0.0))
    num_spikes = 6
    spike_len = 0.65
    for sp_i in range(num_spikes):
        ang = sp_i * (math.pi / 3.0) + (math.pi / 6.0)
        v_tip = bm.verts.new((spike_len * math.cos(ang), 0.0, spike_len * math.sin(ang)))
        bm.edges.new([v_center, v_tip])
        v_cross = bm.verts.new((spike_len * 0.45 * math.cos(ang), spike_len * 0.35 * (1 if sp_i % 2 == 0 else -1), spike_len * 0.45 * math.sin(ang)))
        bm.edges.new([v_center, v_cross])
    bm.to_mesh(b_mesh)
    bm.free()
    o_b = bpy.data.objects.new(name, b_mesh)
    foreground_col.objects.link(o_b)
    o_b.color = col_bullet_magenta
    va_wire(o_b, 0.07)
    return o_b

if va_mode == 0:
    # Mode 0: Tempest Tunnel Web / Vector Wormhole
    num_rings = 75
    ring_spacing = 4.0
    tunnel_verts = []
    num_pts = 8
    for r_i in range(num_rings):
        y = -20.0 + r_i * ring_spacing
        radius = 4.2 + 0.3 * math.sin(r_i * 0.18)
        r_verts = []
        for p in range(num_pts):
            ang = p * (2.0 * math.pi / num_pts) + (math.pi / 8.0)
            x = radius * math.cos(ang)
            z = radius * math.sin(ang) + 2.0
            r_verts.append((x, y, z))
        m_ring = bpy.data.meshes.new("Ring_" + str(r_i))
        edges = [(p, (p + 1) % num_pts) for p in range(num_pts)]
        m_ring.from_pydata(r_verts, edges, [])
        o_ring = bpy.data.objects.new("Ring_" + str(r_i), m_ring)
        foreground_col.objects.link(o_ring)
        o_ring.color = col_amber if (r_i % 6 == 0) else (col_cyan if (r_i % 2 == 0) else col_green)
        va_wire(o_ring, 0.055)
        tunnel_verts.append(r_verts)

    rails_mesh = bpy.data.meshes.new("TunnelRails")
    r_edges = []
    all_verts = []
    v_idx = 0
    for p in range(num_pts):
        for r_i in range(num_rings - 1):
            v1 = tunnel_verts[r_i][p]
            v2 = tunnel_verts[r_i + 1][p]
            all_verts.extend([v1, v2])
            r_edges.append((v_idx, v_idx + 1))
            v_idx += 2
    rails_mesh.from_pydata(all_verts, r_edges, [])
    o_rails = bpy.data.objects.new("TunnelRails", rails_mesh)
    foreground_col.objects.link(o_rails)
    o_rails.color = col_green
    va_wire(o_rails, 0.045)

    # Continuous enemy waves distributed along the entire length
    wave_ys = [25.0, 55.0, 85.0, 115.0, 145.0, 175.0, 205.0, 235.0]
    for w_i, wy in enumerate(wave_ys):
        w_type = w_i % 3
        if w_type == 0:
            # Flipper crawler pair
            for sign in (-1.0, 1.0):
                bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.2, radius2=0.3, depth=1.8, location=(sign * 3.2, wy, 2.0 + sign * 1.5))
                flipper = bpy.context.active_object
                link_to_foreground(flipper)
                flipper.rotation_euler = (math.radians(90), 0.0, math.radians(sign * 45.0))
                flipper.color = col_cyan
                va_wire(flipper, 0.07)
                for f in range(1, total_f + 1):
                    tau = (f - 1) / max(1, total_f - 1)
                    flipper.rotation_euler.z = math.radians(sign * 45.0 + math.sin(tau * math.pi * 4.0 + w_i) * 35.0)
                    flipper.keyframe_insert('rotation_euler', frame=f)
        elif w_type == 1:
            # Rotating Pulsar Star Barrier
            star_mesh = bpy.data.meshes.new("Pulsar_" + str(w_i))
            bm = bmesh.new()
            n_pts = 10
            r_outer = 3.6
            r_inner = 1.6
            s_verts = []
            for sp in range(n_pts):
                ang = sp * (2.0 * math.pi / n_pts)
                r = r_outer if (sp % 2 == 0) else r_inner
                s_verts.append(bm.verts.new((r * math.cos(ang), 0.0, r * math.sin(ang))))
            for sp in range(n_pts):
                bm.edges.new([s_verts[sp], s_verts[(sp + 1) % n_pts]])
            bm.to_mesh(star_mesh)
            bm.free()
            o_star = bpy.data.objects.new("Pulsar_" + str(w_i), star_mesh)
            foreground_col.objects.link(o_star)
            o_star.location = (0.0, wy, 2.0)
            o_star.color = col_amber
            va_wire(o_star, 0.075)
            for f in range(1, total_f + 1):
                tau = (f - 1) / max(1, total_f - 1)
                o_star.rotation_euler = (0.0, tau * math.pi * 3.0, 0.0)
                o_star.keyframe_insert('rotation_euler', frame=f)
        else:
            # Drone swarm
            for d_idx, ang_d in enumerate([0.0, 2.094, 4.188]):
                dx = 2.8 * math.cos(ang_d)
                dz = 2.0 + 2.8 * math.sin(ang_d)
                bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.9, depth=1.5, location=(dx, wy, dz))
                drone = bpy.context.active_object
                link_to_foreground(drone)
                drone.rotation_euler = (math.radians(-90), 0.0, ang_d)
                drone.color = col_bright_green
                va_wire(drone, 0.065)

    # Tempest Player Blaster Craft
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.4, radius2=0.0, depth=3.0, location=(0.0, 10.0, 1.2))
    ship = bpy.context.active_object
    link_to_foreground(ship)
    ship.rotation_euler = (math.radians(-90), 0.0, 0.0)
    ship.color = col_bright_green
    va_wire(ship, 0.09)

    # Camera flight spanning the populated tunnel
    start_y = -8.0
    end_y = 170.0 + 35.0 * speed_factor
    cam_data.lens = 26.0
    roll_dir = 1 if (clip_idx % 2 == 0) else -1
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * (tau ** 1.1)
        cam.location = (0.0, y_val, 2.2)
        cam.rotation_euler = (math.radians(90), 0.0, 0.0)
        cam_lens.rotation_euler = (0.0, 0.0, math.radians((120.0 + 60.0 * speed_factor) * roll_dir * tau))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)
        cam_lens.keyframe_insert('rotation_euler', frame=f)
        ship.location = (1.8 * math.sin(tau * math.pi * 3.0), y_val + 14.0, 1.4)
        ship.rotation_euler = (math.radians(-90), 0.0, math.sin(tau * math.pi * 3.0) * 0.35)
        ship.keyframe_insert('location', frame=f)
        ship.keyframe_insert('rotation_euler', frame=f)

elif va_mode == 1:
    # Mode 1: Battlezone Ground Assault (Platoon of moving tanks + extended ground)
    # Clean, sparse vector grid with subtle dark green lines to prevent horizon blinding glare
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=16, y_subdivisions=24, size=1.0, location=(0.0, 155.0, 0.0))
    vg = bpy.context.active_object
    link_to_foreground(vg)
    vg.scale = (160.0, 390.0, 1.0)
    vg.color = col_dark_green
    va_wire(vg, 0.025)

    # Distant Volcano on Horizon (Y = 320)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=32.0, radius2=10.0, depth=22.0, location=(0.0, 320.0, 11.0))
    volcano = bpy.context.active_object
    link_to_foreground(volcano)
    volcano.color = col_green
    va_wire(volcano, 0.045)

    # Mountain ridges left and right
    for mx, my, mrad in [(-55.0, 280.0, 20.0), (55.0, 290.0, 22.0), (-35.0, 305.0, 16.0), (38.0, 310.0, 18.0)]:
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=mrad, depth=16.0, location=(mx, my, 8.0))
        mtn = bpy.context.active_object
        link_to_foreground(mtn)
        mtn.color = col_green
        va_wire(mtn, 0.035)

    # Randomly 2 or 3 tanks in platoon
    num_tanks = va_rnd.choice([2, 3])
    tank_offsets = [(0.0, 18.0), (-6.5, 11.0), (6.2, 12.5)]

    travel_dist = 42.0 + 15.0 * speed_factor

    for t_i in range(num_tanks):
        tx_base, ty_base = tank_offsets[t_i]
        t_root = bpy.data.objects.new("TankRoot_" + str(t_i), None)
        scene.collection.objects.link(t_root)

        # Hull (Lower chassis)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.55))
        hull = bpy.context.active_object
        link_to_foreground(hull)
        hull.scale = (2.4, 3.4, 0.65)
        hull.color = col_bright_green if t_i == 0 else (0.15, 0.85, 0.35, 1.0)
        va_wire(hull, 0.06)
        hull.parent = t_root

        # Upper deck / sloped glacis
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.1, 1.05))
        deck = bpy.context.active_object
        link_to_foreground(deck)
        deck.scale = (2.0, 2.6, 0.35)
        deck.color = col_bright_green if t_i == 0 else (0.15, 0.85, 0.35, 1.0)
        va_wire(deck, 0.055)
        deck.parent = t_root

        # Turret collar ring anchoring turret to deck (zero gap)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.95, depth=0.15, location=(0.0, 0.1, 1.25))
        collar = bpy.context.active_object
        link_to_foreground(collar)
        collar.color = col_amber
        va_wire(collar, 0.05)
        collar.parent = t_root

        # Left / Right treads
        for tr_side in (-1.35, 1.35):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tr_side, 0.0, 0.45))
            trd = bpy.context.active_object
            link_to_foreground(trd)
            trd.scale = (0.55, 3.8, 0.55)
            trd.color = col_bright_green
            va_wire(trd, 0.05)
            trd.parent = t_root

        # Turret (sits flush on collar & deck)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.82, depth=0.48, location=(0.0, 0.1, 1.50))
        turret = bpy.context.active_object
        link_to_foreground(turret)
        turret.color = col_amber
        va_wire(turret, 0.06)
        turret.parent = t_root

        # Mantlet (in turret local coordinates)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.82, 0.0))
        mantlet = bpy.context.active_object
        link_to_foreground(mantlet)
        mantlet.scale = (0.45, 0.35, 0.32)
        mantlet.color = col_amber
        va_wire(mantlet, 0.055)
        mantlet.parent = turret

        # Cannon barrel (in turret local coordinates, centered with turret at Z=1.50)
        bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=0.13, depth=2.6, location=(0.0, 2.1, 0.0))
        barrel = bpy.context.active_object
        link_to_foreground(barrel)
        barrel.rotation_euler = (math.radians(90), 0.0, 0.0)
        barrel.color = col_amber
        va_wire(barrel, 0.055)
        barrel.parent = turret

        # Muzzle brake (in turret local coordinates)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.20, depth=0.22, location=(0.0, 3.35, 0.0))
        muzzle = bpy.context.active_object
        link_to_foreground(muzzle)
        muzzle.rotation_euler = (math.radians(90), 0.0, 0.0)
        muzzle.color = col_amber
        va_wire(muzzle, 0.05)
        muzzle.parent = turret

        # Animate tank movement across frames
        for f in range(1, total_f + 1):
            tau = (f - 1) / max(1, total_f - 1)
            cur_y = ty_base + travel_dist * tau
            rock_pitch = math.sin(tau * 18.0 + t_i * 1.5) * 0.03
            rock_roll = math.cos(tau * 14.0 + t_i) * 0.02
            t_root.location = (tx_base + math.sin(tau * 2.5 + t_i) * 0.8, cur_y, 0.0)
            t_root.rotation_euler = (rock_pitch, rock_roll, 0.0)
            t_root.keyframe_insert('location', frame=f)
            t_root.keyframe_insert('rotation_euler', frame=f)

            # Turret horizon scanning
            scan_angle = math.sin(tau * math.pi * 3.0 + t_i * 2.0) * math.radians(24.0)
            turret.rotation_euler = (0.0, 0.0, scan_angle)
            turret.keyframe_insert('rotation_euler', frame=f)

    # Tank cannon laser fire (firing accurately in the direction of the turret)
    shot_spacing = max(16, int(total_f / 5))
    flight_dur = min(22, max(12, int(shot_spacing * 0.95)))
    bolt_speed = 3.2

    for t_i in range(num_tanks):
        tx_base, ty_base = tank_offsets[t_i]
        st_start = max(3, int(total_f * 0.08) + t_i * int(shot_spacing * 0.35))
        for f_fire in range(st_start, total_f - 4, shot_spacing):
            tau_f = (f_fire - 1) / max(1, total_f - 1)
            cur_y = ty_base + travel_dist * tau_f
            rp = math.sin(tau_f * 18.0 + t_i * 1.5) * 0.03
            rr = math.cos(tau_f * 14.0 + t_i) * 0.02
            r_loc = mathutils.Vector((tx_base + math.sin(tau_f * 2.5 + t_i) * 0.8, cur_y, 0.0))
            r_rot = mathutils.Euler((rp, rr, 0.0), 'XYZ')
            s_ang = math.sin(tau_f * math.pi * 3.0 + t_i * 2.0) * math.radians(24.0)

            m_root = mathutils.Matrix.Translation(r_loc) @ r_rot.to_matrix().to_4x4()
            m_turr = m_root @ (mathutils.Matrix.Translation(mathutils.Vector((0.0, 0.1, 1.50))) @ mathutils.Euler((0.0, 0.0, s_ang), 'XYZ').to_matrix().to_4x4())

            p_muzzle = m_turr @ mathutils.Vector((0.0, 3.46, 0.0))
            v_fire = (m_turr.to_3x3() @ mathutils.Vector((0.0, 1.0, 0.0))).normalized()
            q_rot = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(v_fire)
            fire_rot = q_rot.to_euler('XYZ')

            bpy.ops.mesh.primitive_cylinder_add(vertices=4, radius=0.08, depth=3.5, location=(0.0, 0.0, 0.0))
            bolt = bpy.context.active_object
            bolt.name = "TankLaser_" + str(t_i) + "_" + str(f_fire)
            link_to_foreground(bolt)
            bolt.color = col_amber
            va_wire(bolt, 0.04)

            for f in range(1, total_f + 1):
                if f < f_fire:
                    bolt.scale = (0.001, 0.001, 0.001)
                    bolt.location = p_muzzle
                elif f <= f_fire + flight_dur:
                    delta_f = f - f_fire
                    bolt.scale = (1.0, 1.0, 1.0)
                    bolt.location = p_muzzle + v_fire * (bolt_speed * delta_f + 1.75)
                else:
                    bolt.scale = (0.001, 0.001, 0.001)
                    bolt.location = p_muzzle + v_fire * (bolt_speed * flight_dur + 1.75)
                bolt.rotation_euler = fire_rot
                bolt.keyframe_insert('location', frame=f)
                bolt.keyframe_insert('rotation_euler', frame=f)
                bolt.keyframe_insert('scale', frame=f)

    # Battlefield obstacles
    obs_coords = [(-9.0, 32.0), (8.0, 48.0), (-14.0, 68.0), (12.0, 85.0), (-7.0, 110.0), (10.0, 135.0)]
    for ox, oy in obs_coords:
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.6, depth=4.2, location=(ox, oy, 2.1))
        pyr = bpy.context.active_object
        link_to_foreground(pyr)
        pyr.color = col_green
        va_wire(pyr, 0.045)

    # Camera tracks platoon smoothly across extended terrain
    cam_data.lens = 30.0
    start_y = 1.0
    end_y = start_y + 38.0 + 15.0 * speed_factor
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        y_val = start_y + (end_y - start_y) * tau
        cam.location = (2.0 * math.sin(tau * math.pi * 2.0), y_val, 3.2)
        cam.rotation_euler = (math.radians(82), 0.0, math.radians(-4.0 * math.sin(tau * math.pi * 2.0)))
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif va_mode == 2:
    # Mode 2: Asteroids Cosmic Field (tumbling wireframe asteroids, player delta ship, UFO saucer)
    num_asteroids = 28
    for a_i in range(num_asteroids):
        if a_i < 6:
            tier_r = va_rnd.uniform(2.4, 3.6)
        elif a_i < 16:
            tier_r = va_rnd.uniform(1.3, 2.1)
        else:
            tier_r = va_rnd.uniform(0.6, 1.1)

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=tier_r, location=(0.0, 0.0, 0.0))
        ast = bpy.context.active_object
        link_to_foreground(ast)
        for v in ast.data.vertices:
            jit = va_rnd.uniform(0.72, 1.28)
            v.co *= jit
        ast.data.update()

        # Stratify depth along the full camera corridor (y=10..66) so asteroids never thin out at clip end
        ay_base = 10.0 + (a_i / max(1, num_asteroids - 1)) * 56.0 + va_rnd.uniform(-1.5, 1.5)
        if a_i % 3 == 0:
            ax_base = va_rnd.uniform(-6.5, 6.5)
            az_base = va_rnd.uniform(-1.0, 4.5)
        else:
            ax_base = va_rnd.uniform(-12.5, 12.5)
            az_base = va_rnd.uniform(-3.0, 7.0)
        ast.location = (ax_base, ay_base, az_base)
        ast.color = col_white if (a_i % 3 == 0) else (col_cyan if (a_i % 2 == 0) else col_green)
        va_wire(ast, 0.055)

        spin_rx = va_rnd.uniform(1.5, 4.5) * (1 if va_rnd.random() > 0.5 else -1)
        spin_ry = va_rnd.uniform(1.5, 4.5) * (1 if va_rnd.random() > 0.5 else -1)
        spin_rz = va_rnd.uniform(1.5, 4.5) * (1 if va_rnd.random() > 0.5 else -1)
        drift_ax = va_rnd.uniform(0.6, 1.8) * (1 if va_rnd.random() > 0.5 else -1)
        drift_az = va_rnd.uniform(0.3, 1.0) * (1 if va_rnd.random() > 0.5 else -1)
        drift_ph = va_rnd.uniform(0.0, math.pi * 2.0)
        for f in range(1, total_f + 1):
            tau = (f - 1) / max(1, total_f - 1)
            ast.location = (
                ax_base + drift_ax * math.sin(tau * math.pi * 2.0 + drift_ph),
                ay_base,
                az_base + drift_az * math.cos(tau * math.pi * 2.0 + drift_ph),
            )
            ast.keyframe_insert('location', frame=f)
            ast.rotation_euler = (tau * spin_rx, tau * spin_ry, tau * spin_rz)
            ast.keyframe_insert('rotation_euler', frame=f)

    # Classic Asteroids Delta Ship
    ship_mesh = bpy.data.meshes.new("AsteroidsShip")
    s_bm = bmesh.new()
    v_nose = s_bm.verts.new((0.0, 1.8, 0.0))
    v_lwing = s_bm.verts.new((-1.1, -1.0, 0.0))
    v_notch = s_bm.verts.new((0.0, -0.4, 0.0))
    v_rwing = s_bm.verts.new((1.1, -1.0, 0.0))
    s_bm.edges.new([v_nose, v_lwing])
    s_bm.edges.new([v_lwing, v_notch])
    s_bm.edges.new([v_notch, v_rwing])
    s_bm.edges.new([v_rwing, v_nose])
    s_bm.edges.new([v_nose, v_notch])
    s_bm.to_mesh(ship_mesh)
    s_bm.free()
    o_ship = bpy.data.objects.new("AsteroidsShip", ship_mesh)
    foreground_col.objects.link(o_ship)
    o_ship.color = col_bright_green
    va_wire(o_ship, 0.08)

    # Pulsing Thruster Flame Cone
    flame_mesh = bpy.data.meshes.new("ThrusterFlame")
    f_bm = bmesh.new()
    fv1 = f_bm.verts.new((-0.45, -0.6, 0.0))
    fv2 = f_bm.verts.new((0.0, -1.6, 0.0))
    fv3 = f_bm.verts.new((0.45, -0.6, 0.0))
    f_bm.edges.new([fv1, fv2])
    f_bm.edges.new([fv2, fv3])
    f_bm.to_mesh(flame_mesh)
    f_bm.free()
    o_flame = bpy.data.objects.new("ThrusterFlame", flame_mesh)
    foreground_col.objects.link(o_flame)
    o_flame.parent = o_ship
    o_flame.color = col_amber
    va_wire(o_flame, 0.07)

    # Animate Player Ship drifting and banking
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        sx = 4.5 * math.sin(tau * math.pi * 2.2)
        sy = 12.0 + 26.0 * tau
        sz = 1.0 + 1.5 * math.cos(tau * math.pi * 2.0)
        o_ship.location = (sx, sy, sz)
        o_ship.rotation_euler = (math.radians(78), math.radians(-25.0 * math.cos(tau * math.pi * 2.2)), math.sin(tau * math.pi * 2.2) * 0.3)
        o_ship.keyframe_insert('location', frame=f)
        o_ship.keyframe_insert('rotation_euler', frame=f)
        flame_scale = 0.7 + 0.5 * math.sin(f * 2.2)
        o_flame.scale = (1.0, flame_scale, 1.0)
        o_flame.keyframe_insert('scale', frame=f)

    # Flying Saucer UFO
    ufo_root = bpy.data.objects.new("UFO_Root", None)
    scene.collection.objects.link(ufo_root)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=1.6, depth=0.3, location=(0.0, 0.0, 0.0))
    ufo_disc = bpy.context.active_object
    link_to_foreground(ufo_disc)
    ufo_disc.color = col_amber
    va_wire(ufo_disc, 0.065)
    ufo_disc.parent = ufo_root

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.8, location=(0.0, 0.0, 0.3))
    ufo_dome = bpy.context.active_object
    link_to_foreground(ufo_dome)
    ufo_dome.scale = (1.0, 1.0, 0.7)
    ufo_dome.color = col_red
    va_wire(ufo_dome, 0.06)
    ufo_dome.parent = ufo_root

    # Bullets firing at the viewer / camera (glowing magenta asterisks matching user Image 1)
    fire_at_viewer = (va_rnd.random() < 0.8)
    if fire_at_viewer:
        bullet_1 = make_asterisk_bullet("AsteriskBullet_1")
        bullet_2 = make_asterisk_bullet("AsteriskBullet_2")
        f_b1_start = int(total_f * 0.16)
        f_b1_end = int(total_f * 0.48)
        f_b2_start = int(total_f * 0.52)
        f_b2_end = int(total_f * 0.86)

    # Animate UFO flyby and Bullets firing at the viewer
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        ufo_x = -11.0 + 22.0 * tau
        ufo_y = 24.0 + 22.0 * tau + 3.0 * math.sin(tau * math.pi)
        ufo_z = 5.5 + 1.2 * math.sin(tau * math.pi * 3.0)
        ufo_root.location = (ufo_x, ufo_y, ufo_z)
        ufo_root.rotation_euler = (0.0, 0.0, tau * math.pi * 4.0)
        ufo_root.keyframe_insert('location', frame=f)
        ufo_root.keyframe_insert('rotation_euler', frame=f)

        cam_now_x = 2.5 * math.sin(tau * math.pi * 1.5)
        cam_now_y = 2.0 + 26.0 * tau
        cam_now_z = 4.5

        if fire_at_viewer:
            # Bullet 1
            if f < f_b1_start:
                bullet_1.scale = (0.001, 0.001, 0.001)
                bullet_1.location = (-10.0, 29.0, 5.5)
            elif f <= f_b1_end:
                u_b = (f - f_b1_start) / max(1, f_b1_end - f_b1_start)
                bx = -10.0 + (cam_now_x + 0.3 - (-10.0)) * u_b
                by = 29.0 + (cam_now_y - 1.5 - 29.0) * u_b
                bz = 5.5 + (cam_now_z - 0.2 - 5.5) * u_b
                bullet_1.location = (bx, by, bz)
                bullet_1.scale = (1.0, 1.0, 1.0)
                bullet_1.rotation_euler = (u_b * 16.0, u_b * 20.0, u_b * 24.0)
            else:
                bullet_1.scale = (0.001, 0.001, 0.001)
            bullet_1.keyframe_insert('location', frame=f)
            bullet_1.keyframe_insert('rotation_euler', frame=f)
            bullet_1.keyframe_insert('scale', frame=f)

            # Bullet 2
            if f < f_b2_start:
                bullet_2.scale = (0.001, 0.001, 0.001)
                bullet_2.location = (2.0, 31.0, 5.5)
            elif f <= f_b2_end:
                u_b2 = (f - f_b2_start) / max(1, f_b2_end - f_b2_start)
                bx2 = 2.0 + (cam_now_x - 0.4 - 2.0) * u_b2
                by2 = 31.0 + (cam_now_y - 1.5 - 31.0) * u_b2
                bz2 = 5.5 + (cam_now_z + 0.3 - 5.5) * u_b2
                bullet_2.location = (bx2, by2, bz2)
                bullet_2.scale = (1.0, 1.0, 1.0)
                bullet_2.rotation_euler = (u_b2 * -18.0, u_b2 * 22.0, u_b2 * 15.0)
            else:
                bullet_2.scale = (0.001, 0.001, 0.001)
            bullet_2.keyframe_insert('location', frame=f)
            bullet_2.keyframe_insert('rotation_euler', frame=f)
            bullet_2.keyframe_insert('scale', frame=f)

    # Chase Camera
    cam_data.lens = 28.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        cam.location = (2.5 * math.sin(tau * math.pi * 1.5), 2.0 + 26.0 * tau, 4.5)
        cam.rotation_euler = (math.radians(76), 0.0, 0.0)
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

elif va_mode == 3:
    # Mode 3: Atari Lunar Lander (craggy moonscape, 2X/3X/5X landing pads, 4-legged lander with thruster plume, HUD)
    terrain_mesh = bpy.data.meshes.new("LunarTerrain")
    t_bm = bmesh.new()
    profile_pts = [
        (-28.0, 18.0, 6.0), (-24.0, 18.0, 1.5), (-20.0, 18.0, -1.0),
        (-16.0, 18.0, -2.0), (-11.0, 18.0, -2.0),
        (-7.0, 18.0, 3.5), (-4.0, 18.0, -0.5),
        (-1.0, 18.0, -3.5), (4.0, 18.0, -3.5),
        (7.0, 18.0, 2.0), (10.0, 18.0, -4.5),
        (13.0, 18.0, -5.0), (16.0, 18.0, -5.0),
        (19.0, 18.0, 1.0), (24.0, 18.0, 4.5), (28.0, 18.0, 7.0)
    ]
    t_verts = [t_bm.verts.new(pt) for pt in profile_pts]
    for p_i in range(len(t_verts) - 1):
        t_bm.edges.new([t_verts[p_i], t_verts[p_i + 1]])
    b1 = t_bm.verts.new((-28.0, 18.0, -9.0))
    b2 = t_bm.verts.new((28.0, 18.0, -9.0))
    t_bm.edges.new([t_verts[0], b1])
    t_bm.edges.new([t_verts[-1], b2])
    t_bm.edges.new([b1, b2])
    t_bm.to_mesh(terrain_mesh)
    t_bm.free()
    o_terrain = bpy.data.objects.new("LunarTerrain", terrain_mesh)
    foreground_col.objects.link(o_terrain)
    o_terrain.color = col_green
    va_wire(o_terrain, 0.05)

    pads = [
        ("2X", -13.5, -2.0, -0.8),
        ("3X", 1.5, -3.5, -2.3),
        ("5X", 14.5, -5.0, -3.8)
    ]
    for pad_info in pads:
        p_name, px, pz, p_lz = pad_info
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, 18.0, pz - 0.5))
        pad_box = bpy.context.active_object
        link_to_foreground(pad_box)
        pad_box.scale = (2.4, 0.4, 0.6)
        pad_box.color = col_amber
        va_wire(pad_box, 0.06)

    # Pick RANDOM landing pad and RANDOM starting point for each clip
    chosen_pad = va_rnd.choice(pads)
    pad_name, target_lx, pad_base_z, target_lz = chosen_pad

    start_side = va_rnd.choice([-1, 1])
    start_lx = max(-22.0, min(22.0, target_lx + start_side * va_rnd.uniform(9.0, 15.0)))
    start_lz = va_rnd.uniform(7.0, 10.5)
    start_ly = 18.0

    # LEM Lunar Lander
    lander_root = bpy.data.objects.new("LanderRoot", None)
    scene.collection.objects.link(lander_root)

    # Descent Stage
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.4, depth=0.9, location=(0.0, 0.0, 0.0))
    descent = bpy.context.active_object
    link_to_foreground(descent)
    descent.color = col_amber
    va_wire(descent, 0.065)
    descent.parent = lander_root

    # Ascent Stage
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.9))
    ascent = bpy.context.active_object
    link_to_foreground(ascent)
    ascent.scale = (1.4, 1.3, 0.9)
    ascent.color = col_bright_green
    va_wire(ascent, 0.07)
    ascent.parent = lander_root

    # 4 Landing Struts & Footpads
    for ang in [math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4]:
        lx = 1.6 * math.cos(ang)
        ly = 1.6 * math.sin(ang)
        leg_mesh = bpy.data.meshes.new("Strut_" + str(round(ang, 2)))
        l_bm = bmesh.new()
        v_top = l_bm.verts.new((0.8 * math.cos(ang), 0.8 * math.sin(ang), 0.2))
        v_foot = l_bm.verts.new((lx, ly, -1.1))
        l_bm.edges.new([v_top, v_foot])
        l_bm.to_mesh(leg_mesh)
        l_bm.free()
        o_leg = bpy.data.objects.new("Strut_" + str(round(ang, 2)), leg_mesh)
        foreground_col.objects.link(o_leg)
        o_leg.color = col_cyan
        va_wire(o_leg, 0.06)
        o_leg.parent = lander_root

        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.35, depth=0.1, location=(lx, ly, -1.1))
        pad_obj = bpy.context.active_object
        link_to_foreground(pad_obj)
        pad_obj.color = col_cyan
        va_wire(pad_obj, 0.05)
        pad_obj.parent = lander_root

    # Rocket Thruster Plume
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.8, radius2=0.0, depth=1.8, location=(0.0, 0.0, -1.3))
    plume = bpy.context.active_object
    link_to_foreground(plume)
    plume.rotation_euler = (math.radians(180), 0.0, 0.0)
    plume.color = col_amber
    va_wire(plume, 0.065)
    plume.parent = lander_root

    # Keyframe Lander descent physics
    max_tilt = math.radians(-start_side * va_rnd.uniform(18.0, 26.0))
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        cur_x = start_lx + (target_lx - start_lx) * (tau ** 0.88)
        cur_z = start_lz + (target_lz - start_lz) * (1.0 - (1.0 - tau) ** 1.65)
        lander_root.location = (cur_x, 18.0, cur_z)

        # Counter-tilt attitude control easing to zero on touchdown
        tilt = max_tilt * math.sin(tau * math.pi) * (1.0 - tau * 0.5)
        lander_root.rotation_euler = (0.0, tilt, 0.0)
        lander_root.keyframe_insert('location', frame=f)
        lander_root.keyframe_insert('rotation_euler', frame=f)

        # Thruster pulse
        p_scale = (0.5 + 0.6 * abs(math.sin(f * 1.6))) if tau < 0.9 else (0.2 * (1.0 - tau) * 10.0)
        plume.scale = (1.0, 1.0, max(0.08, p_scale))
        plume.keyframe_insert('scale', frame=f)

    # Camera side-isometric tracking framing both start and target
    cam_data.lens = 30.0
    cam.location = (0.0, -11.0, 2.0)
    cam.rotation_euler = (math.radians(88), 0.0, 0.0)
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        cur_lander_x = start_lx + (target_lx - start_lx) * (tau ** 0.88)
        cam.location.x = cur_lander_x * 0.4
        cam.keyframe_insert('location', frame=f)

elif va_mode == 4:
    # Mode 4: Wireframe Geodesic Dogfight Dome
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=14.0, location=(0.0, 0.0, 0.0))
    dome = bpy.context.active_object
    link_to_foreground(dome)
    dome.color = col_green
    va_wire(dome, 0.04)

    for i, ic_col in enumerate([col_bright_green, col_amber, col_cyan]):
        ang_offset = i * (2.0 * math.pi / 3.0)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.2, depth=2.8, location=(0.0, 0.0, 0.0))
        craft = bpy.context.active_object
        link_to_foreground(craft)
        craft.color = ic_col
        va_wire(craft, 0.07)
        for f in range(1, total_f + 1):
            tau = (f - 1) / max(1, total_f - 1)
            ang = ang_offset + tau * (math.pi * 3.0 + speed_factor * math.pi * 1.5)
            cx = 7.0 * math.cos(ang)
            cy = 7.0 * math.sin(ang)
            cz = 2.5 * math.sin(ang * 2.0)
            craft.location = (cx, cy, cz)
            craft.rotation_euler = (math.radians(90), 0.0, ang + math.pi/2)
            craft.keyframe_insert('location', frame=f)
            craft.keyframe_insert('rotation_euler', frame=f)

    cam_data.lens = 28.0
    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        c_ang = tau * (math.pi * 2.2 * speed_factor)
        cam.location = (15.0 * math.cos(c_ang), 15.0 * math.sin(c_ang), 3.5 + 2.0 * math.sin(tau * math.pi * 3.0))
        cam.rotation_euler = (math.radians(76), 0.0, c_ang + math.pi/2)
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

else:
    # Mode 5: Retro 1980s Vector Space Dogfight (Original Vector Interceptors, Orbital Citadel, Starburst Fireballs)
    scene.display.shading.background_color = (0.0, 0.0, 0.0)

    def va_make_line_obj(name, pts_pairs, color, thickness=0.035, parent=None):
        c_data = bpy.data.curves.new(name + "_Curve", type='CURVE')
        c_data.dimensions = '3D'
        c_data.bevel_depth = thickness
        c_data.bevel_resolution = 0
        for p1, p2 in pts_pairs:
            sp = c_data.splines.new('POLY')
            sp.points.add(1)
            sp.points[0].co = (p1[0], p1[1], p1[2], 1.0)
            sp.points[1].co = (p2[0], p2[1], p2[2], 1.0)
        obj = bpy.data.objects.new(name, c_data)
        foreground_col.objects.link(obj)
        obj.color = color
        if parent is not None:
            obj.parent = parent
        return obj

    def va_make_circle_pairs(cx, cy, cz, radius, segs=16, axis='Y'):
        pairs = []
        pts = []
        for i in range(segs):
            a = i * (2.0 * math.pi / segs)
            if axis == 'Y':
                pts.append((cx + radius * math.cos(a), cy, cz + radius * math.sin(a)))
            elif axis == 'Z':
                pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a), cz))
            else:
                pts.append((cx, cy + radius * math.cos(a), cz + radius * math.sin(a)))
        for i in range(segs):
            pairs.append((pts[i], pts[(i + 1) % segs]))
        return pairs

    # 1. Sparse white vector starfield dots
    for st_i in range(55):
        sx = va_rnd.uniform(-42.0, 42.0)
        sy = va_rnd.uniform(25.0, 95.0)
        sz = va_rnd.uniform(-24.0, 26.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.055, location=(sx, sy, sz))
        st_obj = bpy.context.active_object
        link_to_foreground(st_obj)
        st_obj.color = col_white

    # 2. Distant Wireframe Orbital Citadel (octagonal core + tilted concentric rings)
    citadel_root = bpy.data.objects.new("OrbitalCitadelRoot", None)
    scene.collection.objects.link(citadel_root)
    citadel_root.location = (0.0, 72.0, 2.2)

    cit_pairs = []
    # Outer & inner octagonal station rings
    cit_pairs.extend(va_make_circle_pairs(0.0, 0.0, 0.0, 4.8, segs=8, axis='Y'))
    cit_pairs.extend(va_make_circle_pairs(0.0, 0.0, 0.0, 2.7, segs=8, axis='Y'))
    for sp in range(8):
        a = sp * (math.pi / 4.0)
        cit_pairs.append(((2.7 * math.cos(a), 0.0, 2.7 * math.sin(a)), (4.8 * math.cos(a), 0.0, 4.8 * math.sin(a))))
    va_make_line_obj("CitadelRings", cit_pairs, col_green, thickness=0.055, parent=citadel_root)

    # Central amber/red beacon diamond core
    core_pairs = []
    cr = 1.35
    c_pts = [(0.0, -cr, 0.0), (cr, 0.0, 0.0), (0.0, cr, 0.0), (-cr, 0.0, 0.0)]
    c_top = (0.0, 0.0, cr * 1.15)
    c_bot = (0.0, 0.0, -cr * 1.15)
    for ci in range(4):
        core_pairs.append((c_pts[ci], c_pts[(ci + 1) % 4]))
        core_pairs.append((c_top, c_pts[ci]))
        core_pairs.append((c_bot, c_pts[ci]))
    va_make_line_obj("CitadelCore", core_pairs, col_amber, thickness=0.05, parent=citadel_root)

    # 3. Original Swept Gull-Wing Vector Interceptor builder
    def make_vector_interceptor(name, scale_val=1.0, col=col_green):
        int_root = bpy.data.objects.new(name + "_Root", None)
        scene.collection.objects.link(int_root)
        int_root.scale = (scale_val, scale_val, scale_val)

        # Sleek diamond/wedge fuselage (nose pointing toward -Y)
        fuse_pairs = []
        nose = (0.0, -1.9, 0.0)
        tail = (0.0, 1.5, 0.0)
        mid_top = (0.0, -0.2, 0.55)
        mid_bot = (0.0, -0.2, -0.45)
        mid_l = (-0.75, -0.1, 0.0)
        mid_r = (0.75, -0.1, 0.0)
        for p in (mid_top, mid_bot, mid_l, mid_r):
            fuse_pairs.append((nose, p))
            fuse_pairs.append((tail, p))
        fuse_pairs.extend([
            (mid_top, mid_r), (mid_r, mid_bot), (mid_bot, mid_l), (mid_l, mid_top),
        ])
        va_make_line_obj(name + "_Fuselage", fuse_pairs, col, thickness=0.055, parent=int_root)

        # Swept gull-wings with angled wingtip fins
        wing_pairs = []
        for side in (-1.0, 1.0):
            w_root_f = (side * 0.65, -0.45, 0.0)
            w_root_b = (side * 0.65, 0.95, 0.0)
            w_knee = (side * 1.85, 0.25, 0.65)
            w_tip_f = (side * 2.95, -0.55, -0.35)
            w_tip_b = (side * 2.95, 1.15, -0.35)
            w_fin_top = (side * 2.95, 0.55, 0.75)
            w_fin_bot = (side * 2.95, 0.55, -1.15)
            wing_pairs.extend([
                (w_root_f, w_knee),
                (w_root_b, w_knee),
                (w_knee, w_tip_f),
                (w_knee, w_tip_b),
                (w_tip_f, w_tip_b),
                (w_root_f, w_tip_f),
                (w_fin_top, w_fin_bot),
                (w_tip_f, w_fin_top),
                (w_tip_b, w_fin_bot),
            ])
        va_make_line_obj(name + "_Wings", wing_pairs, col, thickness=0.05, parent=int_root)
        return int_root

    # Spawn 2 main flanking interceptors + 1 center distant interceptor
    tie_left = make_vector_interceptor("Interceptor_Left", scale_val=0.85, col=col_green)
    tie_right = make_vector_interceptor("Interceptor_Right", scale_val=0.85, col=col_green)
    tie_mid = make_vector_interceptor("Interceptor_Mid", scale_val=0.35, col=col_green)

    # 4. Star Wars Vector Fireballs (multi-colored starburst clusters coming from TIE fighters)
    def make_sw_fireball(name, include_satellites=True):
        fb_root = bpy.data.objects.new(name + "_Root", None)
        scene.collection.objects.link(fb_root)

        # Red outer core rays
        red_pairs = []
        for r_i in range(10):
            phi = math.acos(1.0 - 2.0 * (r_i + 0.5) / 10.0)
            theta = math.pi * (1.0 + 5.0 ** 0.5) * r_i
            dx = 1.05 * math.sin(phi) * math.cos(theta)
            dy = 1.05 * math.sin(phi) * math.sin(theta)
            dz = 1.05 * math.cos(phi)
            red_pairs.append(((-dx, -dy, -dz), (dx, dy, dz)))
        va_make_line_obj(name + "_CoreRed", red_pairs, col_red, thickness=0.028, parent=fb_root)

        # Yellow/amber inner core rays
        amb_pairs = []
        for a_i in range(6):
            ang = a_i * (math.pi / 3.0) + 0.25
            dx = 0.68 * math.cos(ang)
            dz = 0.68 * math.sin(ang)
            amb_pairs.append(((-dx, -0.25, -dz), (dx, 0.25, dz)))
        va_make_line_obj(name + "_CoreAmber", amb_pairs, col_amber, thickness=0.028, parent=fb_root)

        # Surrounding green & magenta 6-pointed vector asterisks
        sat_objs = []
        if include_satellites:
            sat_offsets = [
                (-1.05, -0.35, 0.85, col_green),
                (1.05, -0.25, 0.95, col_green),
                (-1.15, -0.5, -0.35, col_green),
                (1.10, -0.45, -0.55, col_green),
                (0.15, -0.6, -1.15, col_green),
                (-0.45, 0.45, 1.25, col_bullet_magenta),
                (0.85, 0.55, 0.25, col_bullet_magenta),
            ]
            for s_idx, (ox, oy, oz, scol) in enumerate(sat_offsets):
                ast_pairs = []
                s_len = 0.58 if scol == col_green else 0.42
                for sp in range(3):
                    ang = sp * (math.pi / 3.0) + (0.18 * s_idx)
                    px = s_len * math.cos(ang)
                    pz = s_len * math.sin(ang)
                    ast_pairs.append(((ox - px, oy, oz - pz), (ox + px, oy, oz + pz)))
                # Z-axis cross ray for 3D depth
                ast_pairs.append(((ox, oy - s_len * 0.6, oz), (ox, oy + s_len * 0.6, oz)))
                s_obj = va_make_line_obj(f"{name}_Sat_{s_idx}", ast_pairs, scol, thickness=0.024, parent=fb_root)
                sat_objs.append(s_obj)

        return fb_root, sat_objs

    fb_1, fb_1_sats = make_sw_fireball("SW_Fireball_1", include_satellites=True)
    fb_2, fb_2_sats = make_sw_fireball("SW_Fireball_2", include_satellites=True)
    fb_3, fb_3_sats = make_sw_fireball("SW_Fireball_3", include_satellites=False)

    # 5. Original Starfighter Cockpit Canopy, Twin Lower Blasters, & Scanner HUD (parented to cam_lens)
    # In cam_lens local space: +X right, +Y up, -Z forward into scene
    hud_z = -3.6

    cockpit_amber = []
    cockpit_cyan = []
    for sx in (-1.0, 1.0):
        # Diagonal upper & lower canopy struts framing the viewport
        cockpit_amber.extend([
            ((sx * 2.25, 0.95, hud_z), (sx * 1.45, 1.25, hud_z)),
            ((sx * 2.25, -0.55, hud_z), (sx * 1.55, -1.25, hud_z)),
        ])
        # Twin lower-mounted vector blaster cannons
        cockpit_amber.extend([
            ((sx * 1.68, -1.25, hud_z), (sx * 1.48, -0.88, hud_z)),
            ((sx * 1.48, -0.88, hud_z), (sx * 1.32, -0.88, hud_z)),
            ((sx * 1.32, -0.88, hud_z), (sx * 1.42, -1.25, hud_z)),
        ])
        cockpit_cyan.extend([
            ((sx * 1.44, -0.96, hud_z), (sx * 1.22, -0.78, hud_z)),
            ((sx * 1.38, -1.04, hud_z), (sx * 1.22, -0.78, hud_z)),
        ])

    # Bottom-center angular console dash
    cockpit_amber.extend([
        ((-0.55, -1.25, hud_z), (-0.32, -1.00, hud_z)),
        ((-0.32, -1.00, hud_z), (0.32, -1.00, hud_z)),
        ((0.32, -1.00, hud_z), (0.55, -1.25, hud_z)),
    ])
    va_make_line_obj("CockpitFrame", cockpit_amber, col_amber, thickness=0.008, parent=cam_lens)
    va_make_line_obj("CockpitBlasters", cockpit_cyan, col_cyan, thickness=0.008, parent=cam_lens)

    # Top-center octagonal tactical scanner arc (instead of Atari trapezoid)
    scanner_pairs = []
    for seg_i in range(6):
        a1 = math.radians(20.0 + seg_i * 23.33)
        a2 = math.radians(20.0 + (seg_i + 1) * 23.33)
        scanner_pairs.append(((0.48 * math.cos(a1), 0.78 + 0.30 * math.sin(a1), hud_z), (0.48 * math.cos(a2), 0.78 + 0.30 * math.sin(a2), hud_z)))
        scanner_pairs.append(((0.34 * math.cos(a1), 0.78 + 0.20 * math.sin(a1), hud_z), (0.34 * math.cos(a2), 0.78 + 0.20 * math.sin(a2), hud_z)))
    for tick_a in (35.0, 70.0, 110.0, 145.0):
        ta = math.radians(tick_a)
        scanner_pairs.append(((0.34 * math.cos(ta), 0.78 + 0.20 * math.sin(ta), hud_z), (0.48 * math.cos(ta), 0.78 + 0.30 * math.sin(ta), hud_z)))
    va_make_line_obj("ScannerHUD", scanner_pairs, col_green, thickness=0.007, parent=cam_lens)

    # Diamond & crosshair targeting reticle in center
    ret_pairs = [
        ((0.0, 0.14, hud_z), (0.14, 0.0, hud_z)),
        ((0.14, 0.0, hud_z), (0.0, -0.14, hud_z)),
        ((0.0, -0.14, hud_z), (-0.14, 0.0, hud_z)),
        ((-0.14, 0.0, hud_z), (0.0, 0.14, hud_z)),
        ((-0.22, 0.0, hud_z), (-0.08, 0.0, hud_z)),
        ((0.08, 0.0, hud_z), (0.22, 0.0, hud_z)),
    ]
    va_make_line_obj("TargetingReticle", ret_pairs, col_cyan, thickness=0.0075, parent=cam_lens)

    # Player laser beam firing from lower-left blaster toward reticle
    p_laser_1 = va_make_line_obj(
        "PlayerLaser_1",
        [((-1.22, -0.78, hud_z), (-0.12, -0.06, hud_z))],
        col_blue, thickness=0.0085, parent=cam_lens
    )
    p_laser_tip_1 = va_make_line_obj(
        "PlayerLaserTip_1",
        [((-0.48, -0.30, hud_z), (-0.12, -0.06, hud_z))],
        col_cyan, thickness=0.010, parent=cam_lens
    )

    # 6. Animation across frames
    cam_data.lens = 28.0
    cam.location = (0.0, 0.0, 0.0)
    cam.rotation_euler = (math.radians(90), 0.0, 0.0)

    for f in range(1, total_f + 1):
        tau = (f - 1) / max(1, total_f - 1)
        # Subtle cockpit sway
        cam.location = (0.35 * math.sin(tau * math.pi * 2.0), 0.0, 0.25 * math.cos(tau * math.pi * 1.5))
        cam.rotation_euler = (math.radians(90), math.radians(3.5 * math.sin(tau * math.pi * 2.0)), 0.0)
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)

        # Left TIE fighter swooping & banking
        lx = -5.2 + 1.2 * math.sin(tau * math.pi * 2.0)
        ly = 21.0 - 2.5 * math.sin(tau * math.pi)
        lz = 1.8 + 1.1 * math.cos(tau * math.pi * 2.5)
        tie_left.location = (lx, ly, lz)
        tie_left.rotation_euler = (0.12 * math.sin(tau * math.pi * 3.0), 0.25 * math.cos(tau * math.pi * 2.0), -0.35)
        tie_left.keyframe_insert('location', frame=f)
        tie_left.keyframe_insert('rotation_euler', frame=f)

        # Right TIE fighter swooping & banking
        rx = 5.2 - 1.2 * math.sin(tau * math.pi * 2.0 + 0.7)
        ry = 21.5 - 2.2 * math.cos(tau * math.pi)
        rz = 1.9 + 1.0 * math.sin(tau * math.pi * 2.0)
        tie_right.location = (rx, ry, rz)
        tie_right.rotation_euler = (-0.12 * math.cos(tau * math.pi * 3.0), -0.25 * math.sin(tau * math.pi * 2.0), 0.35)
        tie_right.keyframe_insert('location', frame=f)
        tie_right.keyframe_insert('rotation_euler', frame=f)

        # Mid distant TIE fighter
        tie_mid.location = (0.8 * math.sin(tau * math.pi * 1.5), 34.0 - 6.0 * tau, -0.8 + 0.6 * math.cos(tau * math.pi * 2.0))
        tie_mid.rotation_euler = (0.08, 0.15 * math.sin(tau * math.pi * 3.0), 0.0)
        tie_mid.keyframe_insert('location', frame=f)
        tie_mid.keyframe_insert('rotation_euler', frame=f)

        # Fireball 1: looping from Left TIE toward lower-center cockpit
        u1 = (tau * 1.6 + 0.25) % 1.0
        fb_1.location = (
            lx * (1.0 - u1) + (-0.65) * u1,
            ly * (1.0 - u1) + 7.5 * u1,
            lz * (1.0 - u1) + (-1.55) * u1,
        )
        s1 = 0.28 + 0.95 * (u1 ** 1.2)
        fb_1.scale = (s1, s1, s1)
        fb_1.rotation_euler = (u1 * 4.5, u1 * 7.0, u1 * 3.0)
        fb_1.keyframe_insert('location', frame=f)
        fb_1.keyframe_insert('scale', frame=f)
        fb_1.keyframe_insert('rotation_euler', frame=f)

        # Fireball 2: looping from Right TIE toward center-left
        u2 = (tau * 1.6 + 0.72) % 1.0
        fb_2.location = (
            rx * (1.0 - u2) + 0.45 * u2,
            ry * (1.0 - u2) + 8.5 * u2,
            rz * (1.0 - u2) + (-0.85) * u2,
        )
        s2 = 0.22 + 0.78 * (u2 ** 1.2)
        fb_2.scale = (s2, s2, s2)
        fb_2.rotation_euler = (-u2 * 5.0, u2 * 6.0, -u2 * 4.0)
        fb_2.keyframe_insert('location', frame=f)
        fb_2.keyframe_insert('scale', frame=f)
        fb_2.keyframe_insert('rotation_euler', frame=f)

        # Fireball 3: smaller core burst emerging from mid TIE
        u3 = (tau * 2.1 + 0.1) % 1.0
        fb_3.location = (
            0.3 * math.sin(u3 * 3.0),
            31.0 * (1.0 - u3) + 12.0 * u3,
            -0.6 * (1.0 - u3) + (-0.2) * u3,
        )
        s3 = 0.18 + 0.45 * u3
        fb_3.scale = (s3, s3, s3)
        fb_3.rotation_euler = (u3 * 8.0, -u3 * 6.0, u3 * 5.0)
        fb_3.keyframe_insert('location', frame=f)
        fb_3.keyframe_insert('scale', frame=f)
        fb_3.keyframe_insert('rotation_euler', frame=f)

        # Pulse player laser visibility
        laser_on = 1.0 if ((f % 18) < 10) else 0.001
        p_laser_1.scale = (laser_on, laser_on, 1.0)
        p_laser_tip_1.scale = (laser_on, laser_on, 1.0)
        p_laser_1.keyframe_insert('scale', frame=f)
        p_laser_tip_1.keyframe_insert('scale', frame=f)
'''
