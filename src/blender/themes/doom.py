#!/usr/bin/env python3
"""
Retro 90s idTech / Doom Techbase and Demon Arena theme
"""

def generate_scene(ctx: dict) -> str:
    frames_dir = ctx.get("frames_dir", "/tmp")
    wf_code = ""
    wireframe_flash = ctx.get("wireframe_flash") if ctx else None
    if wireframe_flash:
        wf_s = int(wireframe_flash[0])
        wf_e = int(wireframe_flash[1])
        wf_code = f'''
# Music-Synchronized ~1s Retro Wireframe Glitch Flash
scene.display.shading.wireframe_color_type = 'OBJECT'
scene.display.shading.type = 'SOLID'
scene.display.shading.keyframe_insert('type', frame=1)
if {wf_s} > 1:
    scene.display.shading.type = 'SOLID'
    scene.display.shading.keyframe_insert('type', frame=max(1, {wf_s} - 1))
scene.display.shading.type = 'WIREFRAME'
scene.display.shading.keyframe_insert('type', frame={wf_s})
scene.display.shading.type = 'WIREFRAME'
scene.display.shading.keyframe_insert('type', frame={wf_e})
if {wf_e} < total_f:
    scene.display.shading.type = 'SOLID'
    scene.display.shading.keyframe_insert('type', frame=min(total_f, {wf_e} + 1))
'''
    return f'''
# =========================================================================
# 1993 RETRO DOOM (idTech 1) THEME
# 4 Authentic Hell & Techbase Archetypes:
#   Mode 0: E1M1 Phobos Techbase Courtyard & Radioactive Nukage Slime Trench
#           Overcast Phobos mountain sky, concrete walls with horizontal seams,
#           branching side corridors, toxic nukage barrels, hazard signs,
#           heavy hydraulic exit blast door bulkhead with red EXIT light.
#   Mode 1: Nukage Refinery & Cavernous Acid Vat
#           Massive bubbling green radioactive acid basin below, industrial
#           ceiling rafters and large overhead discharge pipes, elevated steel
#           catwalk with branching side platforms leading to pump stations.
#   Mode 2: Hell Citadel & Gothic Inferno (E3M1/E4M1 style)
#           Volcanic burning Hell sky with jagged obsidian peaks and rolling
#           fiery smoke clouds, blood-red veined stone floors, carved pentagrams,
#           flaming skull cauldrons on pedestals, branching gothic side crypts.
#   Mode 3: Deimos Computer Matrix & Teleporter Anomaly
#           High-tech modular circuit floors, overhead cable conduits and ceiling
#           panels, glowing cyan teleporter dais, towering mainframe server banks
#           with blinking status LEDs, branching computer terminal rooms.
# Smooth forward first-person movement bob (X sway and Z footstep bob).
# Corridor extends seamlessly to Y = 160.0; camera glides to Y = 48.0,
# smoothly approaching architectural bulkheads at Y = 78.0 without clipping or void.
# =========================================================================
if cam.constraints:
    for c_old in list(cam.constraints):
        cam.constraints.remove(c_old)
con = cam.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'

cam_data.clip_start = 0.12
cam_data.clip_end = 450.0
cam_data.lens = 20.0

doom_mode = clip_idx % 4
doom_rng = random.Random(c_seed * 666 + 13)
CORR_LEN = 160.0
Z_FLR = -1.8
Z_CEIL = 2.4
Z_SLIME = -2.5

flicker_lights = []

# Helper: Procedural Mountain Backdrop
def make_dm_backdrop(sky_col, mtn1_col, mtn2_col):
    scene.display.shading.background_color = sky_col
    span_x = 140.0
    n_pts = 60
    y_mtn1 = 125.0
    bm1 = bmesh.new()
    for i in range(n_pts):
        x0 = -span_x + i * (2.0 * span_x / float(n_pts))
        x1 = -span_x + (i + 1) * (2.0 * span_x / float(n_pts))
        h0 = 6.0 + 12.0 * (math.sin(i * 0.35)**2) + 6.0 * (math.cos(i * 0.72)**2)
        h1 = 6.0 + 12.0 * (math.sin((i+1) * 0.35)**2) + 6.0 * (math.cos((i+1) * 0.72)**2)
        v0 = bm1.verts.new((x0, y_mtn1, -2.0))
        v1 = bm1.verts.new((x1, y_mtn1, -2.0))
        v2 = bm1.verts.new((x1, y_mtn1, h1))
        v3 = bm1.verts.new((x0, y_mtn1, h0))
        bm1.faces.new((v0, v1, v2, v3))
    m1 = bpy.data.meshes.new("MtnFar")
    bm1.to_mesh(m1)
    bm1.free()
    o1 = bpy.data.objects.new("MtnFar", m1)
    foreground_col.objects.link(o1)
    o1.color = mtn1_col

    y_mtn2 = 105.0
    bm2 = bmesh.new()
    for i in range(n_pts):
        x0 = -span_x + i * (2.0 * span_x / float(n_pts))
        x1 = -span_x + (i + 1) * (2.0 * span_x / float(n_pts))
        h0 = 4.0 + 8.5 * (math.sin(i * 0.55 + 1.2)**2) + 4.5 * (math.cos(i * 0.95)**2)
        h1 = 4.0 + 8.5 * (math.sin((i+1) * 0.55 + 1.2)**2) + 4.5 * (math.cos((i+1) * 0.95)**2)
        v0 = bm2.verts.new((x0, y_mtn2, -2.0))
        v1 = bm2.verts.new((x1, y_mtn2, -2.0))
        v2 = bm2.verts.new((x1, y_mtn2, h1))
        v3 = bm2.verts.new((x0, y_mtn2, h0))
        bm2.faces.new((v0, v1, v2, v3))
    m2 = bpy.data.meshes.new("MtnMid")
    bm2.to_mesh(m2)
    bm2.free()
    o2 = bpy.data.objects.new("MtnMid", m2)
    foreground_col.objects.link(o2)
    o2.color = mtn2_col

# Helper: Radioactive Nukage Barrels
def make_dm_barrel(bx, by, bz=Z_FLR):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.42, depth=1.1, location=(bx, by, bz + 0.55))
    bar = bpy.context.active_object
    link_to_foreground(bar)
    bar.color = (0.24, 0.34, 0.18, 1.0)
    for rz in (0.35, 0.75):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.45, depth=0.08, location=(bx, by, bz + rz))
        rib = bpy.context.active_object
        link_to_foreground(rib)
        rib.color = (0.16, 0.18, 0.15, 1.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.36, depth=0.08, location=(bx, by, bz + 1.11))
    lid = bpy.context.active_object
    link_to_foreground(lid)
    lid.color = (0.15, 0.98, 0.05, 1.0)

# Helper: Inverted Yellow Triangular Hazard Signs
def make_dm_haz_sign(wx, wy, wz):
    bm = bmesh.new()
    h_sz = 0.55
    v0 = bm.verts.new((wx, wy - h_sz, wz + h_sz * 0.6))
    v1 = bm.verts.new((wx, wy + h_sz, wz + h_sz * 0.6))
    v2 = bm.verts.new((wx, wy, wz - h_sz * 0.8))
    bm.faces.new((v0, v1, v2))
    m = bpy.data.meshes.new("HazSignMesh")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new("HazSign", m)
    foreground_col.objects.link(o)
    o.color = (0.98, 0.82, 0.08, 1.0)
    bm_in = bmesh.new()
    s_in = 0.28
    off_x = 0.02 if wx > 0 else -0.02
    v0 = bm_in.verts.new((wx + off_x, wy - s_in, wz + s_in * 0.6))
    v1 = bm_in.verts.new((wx + off_x, wy + s_in, wz + s_in * 0.6))
    v2 = bm_in.verts.new((wx + off_x, wy, wz - s_in * 0.8))
    bm_in.faces.new((v0, v1, v2))
    m_in = bpy.data.meshes.new("HazSignInMesh")
    bm_in.to_mesh(m_in)
    bm_in.free()
    o_in = bpy.data.objects.new("HazSignIn", m_in)
    foreground_col.objects.link(o_in)
    o_in.color = (0.05, 0.05, 0.05, 1.0)

# Helper: Branching Side Corridor / Room
def make_dm_side_room(x0, x1, y0, y1, wall_col, flr_col, has_ceil=True, ceil_col=(0.18, 0.19, 0.22, 1.0)):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=((x0 + x1)/2.0, (y0 + y1)/2.0, Z_FLR))
    fl = bpy.context.active_object
    link_to_foreground(fl)
    fl.scale = (abs(x1 - x0), abs(y1 - y0), 1.0)
    fl.color = flr_col

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x1, (y0 + y1)/2.0, (Z_FLR + Z_CEIL)/2.0))
    bw = bpy.context.active_object
    link_to_foreground(bw)
    bw.scale = (0.4, abs(y1 - y0), (Z_CEIL - Z_FLR))
    bw.color = wall_col

    for sy in (y0, y1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=((x0 + x1)/2.0, sy, (Z_FLR + Z_CEIL)/2.0))
        sw = bpy.context.active_object
        link_to_foreground(sw)
        sw.scale = (abs(x1 - x0), 0.4, (Z_CEIL - Z_FLR))
        sw.color = wall_col

    if has_ceil:
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=((x0 + x1)/2.0, (y0 + y1)/2.0, Z_CEIL))
        cl = bpy.context.active_object
        link_to_foreground(cl)
        cl.scale = (abs(x1 - x0), abs(y1 - y0), 1.0)
        cl.color = ceil_col

if doom_mode == 0:
    # Mode 0: E1M1 Phobos Techbase Courtyard & Radioactive Nukage Slime Trench
    make_dm_backdrop(
        sky_col=(0.22, 0.23, 0.25),
        mtn1_col=(0.16, 0.17, 0.19, 1.0),
        mtn2_col=(0.10, 0.11, 0.13, 1.0)
    )

    # 1. Walkways with Tiled Floor Panels
    def make_paneled_walkway(name, x_min, x_max):
        bm = bmesh.new()
        ny = 45
        nx = 3
        dx = (x_max - x_min) / float(nx)
        dy = CORR_LEN / float(ny)
        for jy in range(ny):
            y0 = -10.0 + jy * dy
            y1 = y0 + dy
            for ix in range(nx):
                x0 = x_min + ix * dx
                x1 = x0 + dx
                v0 = bm.verts.new((x0, y0, Z_FLR))
                v1 = bm.verts.new((x1, y0, Z_FLR))
                v2 = bm.verts.new((x1, y1, Z_FLR))
                v3 = bm.verts.new((x0, y1, Z_FLR))
                bm.faces.new((v0, v1, v2, v3))
        m = bpy.data.meshes.new(name + "Mesh")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(name, m)
        foreground_col.objects.link(o)
        o.color = (0.34, 0.32, 0.30, 1.0)
        return o

    make_paneled_walkway("WalkLeft", -4.5, -1.4)
    make_paneled_walkway("WalkRight", 1.4, 4.5)

    # Recessed Trench Step Walls along the Nukage Channel
    for tx_s in (-1.4, 1.4):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx_s, 26.0, 0.5 * (Z_FLR + Z_SLIME)))
        tw = bpy.context.active_object
        tw.name = "TrenchStepWall"
        link_to_foreground(tw)
        tw.scale = (0.16, 72.0, abs(Z_FLR - Z_SLIME))
        tw.color = (0.20, 0.22, 0.18, 1.0)

    # Crossover Bridge across Slime Trench near exit (Y = 62 to 78)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 70.0, Z_FLR))
    bridge = bpy.context.active_object
    bridge.name = "WalkBridge"
    link_to_foreground(bridge)
    bridge.scale = (3.2, 16.0, 1.0)
    bridge.color = (0.32, 0.33, 0.36, 1.0)

    # 2. Central Nukage Slime Trench (ending at crossover bridge Y = 62.0)
    bm_slime = bmesh.new()
    ny_slime = 36
    y_slime_max = 62.0
    dy_slime = (y_slime_max - (-10.0)) / float(ny_slime)
    for jy in range(ny_slime):
        y0 = -10.0 + jy * dy_slime
        y1 = y0 + dy_slime
        v0 = bm_slime.verts.new((-1.4, y0, Z_SLIME))
        v1 = bm_slime.verts.new((1.4, y0, Z_SLIME))
        v2 = bm_slime.verts.new((1.4, y1, Z_SLIME))
        v3 = bm_slime.verts.new((-1.4, y1, Z_SLIME))
        bm_slime.faces.new((v0, v1, v2, v3))
    m_slime = bpy.data.meshes.new("NukageMesh")
    bm_slime.to_mesh(m_slime)
    bm_slime.free()
    o_slime = bpy.data.objects.new("NukageTrench", m_slime)
    foreground_col.objects.link(o_slime)
    o_slime.color = (0.16, 0.98, 0.05, 1.0)

    # Radioactive green point lights radiating upward from nukage trench
    for sy in [0.0, 18.0, 36.0, 54.0]:
        pdata = bpy.data.lights.new("NukageGlow_" + str(int(sy)), type='POINT')
        pdata.energy = 40.0
        pdata.color = (0.20, 1.0, 0.10)
        pdata.shadow_soft_size = 0.40
        pdata.use_custom_distance = True
        pdata.cutoff_distance = 12.0
        pobj = bpy.data.objects.new(pdata.name, pdata)
        scene.collection.objects.link(pobj)
        pobj.location = (0.0, sy, Z_SLIME + 0.35)

    # 3. Hazard Caution Stripes along Trench Curbs and Bridge Edges
    def make_dm_hazard_curbs(x_pos, y_end=62.0):
        bm_y = bmesh.new()
        bm_k = bmesh.new()
        n_tiles = 48
        t_len = (y_end - (-10.0)) / float(n_tiles)
        c_w = 0.28
        for i in range(n_tiles):
            y0 = -10.0 + i * t_len
            y1 = y0 + t_len
            target_bm = bm_y if (i % 2 == 0) else bm_k
            v0 = target_bm.verts.new((x_pos - c_w/2, y0, Z_FLR + 0.02))
            v1 = target_bm.verts.new((x_pos + c_w/2, y0, Z_FLR + 0.02))
            v2 = target_bm.verts.new((x_pos + c_w/2, y1, Z_FLR + 0.02))
            v3 = target_bm.verts.new((x_pos - c_w/2, y1, Z_FLR + 0.02))
            target_bm.faces.new((v0, v1, v2, v3))
        m_y = bpy.data.meshes.new("HazardYel_" + str(x_pos))
        bm_y.to_mesh(m_y)
        bm_y.free()
        o_y = bpy.data.objects.new("HazardYel_" + str(x_pos), m_y)
        foreground_col.objects.link(o_y)
        o_y.color = (1.0, 0.82, 0.05, 1.0)
        m_b = bpy.data.meshes.new("HazardBlk_" + str(x_pos))
        bm_k.to_mesh(m_b)
        bm_k.free()
        o_b = bpy.data.objects.new("HazardBlk_" + str(x_pos), m_b)
        foreground_col.objects.link(o_b)
        o_b.color = (0.05, 0.05, 0.06, 1.0)

    make_dm_hazard_curbs(-1.3, 62.0)
    make_dm_hazard_curbs(1.3, 62.0)

    # Bridge End Curb across trench at Y = 62.0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 62.0, Z_FLR + 0.04))
    curb_x = bpy.context.active_object
    curb_x.name = "HazardCurbBridge"
    link_to_foreground(curb_x)
    curb_x.scale = (2.8, 0.35, 0.08)
    curb_x.color = (1.0, 0.82, 0.05, 1.0)

    # 4. Segmented 3D Concrete Walls with Side Openings
    left_wall_intervals = [(-10.0, 14.0), (24.0, 48.0), (58.0, 95.0)]
    right_wall_intervals = [(-10.0, 28.0), (40.0, 95.0)]

    def build_dm_walls(name, intervals, wx):
        for idx_w, (y0, y1) in enumerate(intervals):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, 0.5 * (y0 + y1), 0.5 * (Z_FLR + Z_CEIL)))
            o = bpy.context.active_object
            o.name = f"{{name}}_{{idx_w}}"
            link_to_foreground(o)
            o.scale = (0.45, abs(y1 - y0), (Z_CEIL - Z_FLR))
            o.color = (0.44, 0.42, 0.38, 1.0)

    build_dm_walls("WallLeft", left_wall_intervals, -4.75)
    build_dm_walls("WallRight", right_wall_intervals, 4.75)

    # Horizontal Seam Ribs on Walls
    for h_z in [Z_FLR + 0.9, Z_FLR + 2.0, Z_CEIL - 0.05]:
        for wx, intervals in [(-4.48, left_wall_intervals), (4.48, right_wall_intervals)]:
            for y0, y1 in intervals:
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, (y0 + y1)/2.0, h_z))
                trim = bpy.context.active_object
                trim.name = "SupportTrim"
                link_to_foreground(trim)
                trim.scale = (0.16, (y1 - y0), 0.14)
                trim.color = (0.24, 0.26, 0.29, 1.0)

    # Buttress Columns & Overhead Courtyard Shadow-Casting Steel Cross-Beams
    for col_y in [0.0, 8.0, 16.0, 26.0, 34.0, 42.0, 50.0, 60.0, 68.0]:
        for wx in (-4.4, 4.4):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, col_y, (Z_FLR + Z_CEIL)/2.0))
            butt = bpy.context.active_object
            butt.name = "SupportButtress"
            link_to_foreground(butt)
            butt.scale = (0.65, 0.85, (Z_CEIL - Z_FLR) * 1.04)
            butt.color = (0.26, 0.28, 0.32, 1.0)
        # Overhead open courtyard cross-girder that casts diagonal shadow bars across floor & walls
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, col_y, Z_CEIL + 0.15))
        beam = bpy.context.active_object
        beam.name = "SupportBeam"
        link_to_foreground(beam)
        beam.scale = (9.6, 0.55, 0.45)
        beam.color = (0.22, 0.24, 0.28, 1.0)

        # Overhead halogen luminaire fixture under cross-beam
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, col_y, Z_CEIL - 0.08))
        blamp = bpy.context.active_object
        blamp.name = "EmissiveBeamLamp_" + str(int(col_y))
        link_to_foreground(blamp)
        blamp.scale = (2.4, 0.45, 0.10)
        blamp.color = (1.0, 0.98, 0.90, 1.0)

        pdata = bpy.data.lights.new("BeamLight_" + str(int(col_y)), type='POINT')
        pdata.energy = 60.0
        pdata.color = (1.0, 0.96, 0.86)
        pdata.shadow_soft_size = 0.25
        pdata.use_custom_distance = True
        pdata.cutoff_distance = 18.0
        pobj = bpy.data.objects.new(pdata.name, pdata)
        scene.collection.objects.link(pobj)
        pobj.location = (0.0, col_y, Z_CEIL - 0.24)
        if int(col_y) % 16 == 0:
            flicker_lights.append((blamp, pdata, int(col_y), (2.4, 0.45, 0.10), 60.0))

    # Arch Lintels over openings
    def build_dm_lintel(wx, y0, y1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, (y0 + y1)/2.0, Z_CEIL - 0.35))
        lin = bpy.context.active_object
        lin.name = "SupportLintel"
        link_to_foreground(lin)
        lin.scale = (0.55, (y1 - y0), 0.7)
        lin.color = (0.24, 0.25, 0.28, 1.0)

    build_dm_lintel(-4.6, 14.0, 24.0)
    build_dm_lintel(4.6, 28.0, 40.0)
    build_dm_lintel(-4.6, 48.0, 58.0)

    # 5. Branching Side Rooms
    make_dm_side_room(-4.6, -14.0, 14.0, 24.0, wall_col=(0.36, 0.35, 0.32, 1.0), flr_col=(0.28, 0.29, 0.32, 1.0))
    make_dm_side_room(4.6, 16.0, 28.0, 40.0, wall_col=(0.38, 0.36, 0.33, 1.0), flr_col=(0.28, 0.29, 0.32, 1.0))
    make_dm_side_room(-4.6, -13.0, 48.0, 58.0, wall_col=(0.36, 0.35, 0.32, 1.0), flr_col=(0.28, 0.29, 0.32, 1.0))

    # 6. Props: Nukage Barrels & Hazard Warning Signs
    make_dm_haz_sign(-4.35, 6.0, Z_FLR + 1.6)
    make_dm_haz_sign(4.35, 10.0, Z_FLR + 1.6)
    make_dm_haz_sign(-4.35, 25.5, Z_FLR + 1.6)
    make_dm_haz_sign(4.35, 26.5, Z_FLR + 1.6)
    make_dm_haz_sign(4.35, 41.5, Z_FLR + 1.6)

    make_dm_barrel(-7.5, 17.0)
    make_dm_barrel(-8.6, 18.2)
    make_dm_barrel(-7.2, 19.5)
    make_dm_barrel(-10.2, 18.0)
    make_dm_barrel(7.8, 32.0)
    make_dm_barrel(9.0, 33.5)
    make_dm_barrel(11.2, 35.0)
    make_dm_barrel(-3.8, 4.0)
    make_dm_barrel(3.8, 25.0)

    # Computer Terminal with glowing screen in Left Alcove
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-12.5, 19.0, Z_FLR + 1.1))
    term = bpy.context.active_object
    term.name = "CompTerm"
    link_to_foreground(term)
    term.scale = (0.5, 2.6, 1.5)
    term.color = (0.16, 0.18, 0.22, 1.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-12.2, 19.0, Z_FLR + 1.2))
    scr = bpy.context.active_object
    scr.name = "EmissiveScreen"
    link_to_foreground(scr)
    scr.scale = (0.1, 1.6, 0.8)
    scr.color = (0.08, 0.88, 0.95, 1.0)

    pdata_term = bpy.data.lights.new("TermGlow", type='POINT')
    pdata_term.energy = 30.0
    pdata_term.color = (0.10, 0.90, 1.0)
    pdata_term.shadow_soft_size = 0.30
    pdata_term.use_custom_distance = True
    pdata_term.cutoff_distance = 10.0
    pobj_term = bpy.data.objects.new(pdata_term.name, pdata_term)
    scene.collection.objects.link(pobj_term)
    pobj_term.location = (-12.0, 19.0, Z_FLR + 1.3)

    # 7. End Bulkhead & Hydraulic Blast Door at Y = 78.0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 78.0, (Z_FLR + Z_CEIL)/2.0))
    end_wall = bpy.context.active_object
    end_wall.name = "WallEndBulkhead"
    link_to_foreground(end_wall)
    end_wall.scale = (26.0, 1.2, (Z_CEIL - Z_FLR) * 1.6)
    end_wall.color = (0.34, 0.33, 0.30, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 77.4, (Z_FLR + Z_CEIL)/2.0))
    frame = bpy.context.active_object
    frame.name = "HazardDoorFrame"
    link_to_foreground(frame)
    frame.scale = (6.6, 0.5, (Z_CEIL - Z_FLR) * 0.98)
    frame.color = (0.95, 0.80, 0.05, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.35, 77.0, (Z_FLR + Z_CEIL)/2.0))
    door_l = bpy.context.active_object
    door_l.name = "SupportDoorL"
    link_to_foreground(door_l)
    door_l.scale = (2.5, 0.45, (Z_CEIL - Z_FLR) * 0.88)
    door_l.color = (0.36, 0.38, 0.42, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.35, 77.0, (Z_FLR + Z_CEIL)/2.0))
    door_r = bpy.context.active_object
    door_r.name = "SupportDoorR"
    link_to_foreground(door_r)
    door_r.scale = (2.5, 0.45, (Z_CEIL - Z_FLR) * 0.88)
    door_r.color = (0.36, 0.38, 0.42, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 76.5, Z_CEIL - 0.15))
    exit_box = bpy.context.active_object
    exit_box.name = "EmissiveExitSign"
    link_to_foreground(exit_box)
    exit_box.scale = (2.6, 0.4, 0.6)
    exit_box.color = (0.92, 0.10, 0.10, 1.0)

    pdata_exit = bpy.data.lights.new("ExitGlow", type='POINT')
    pdata_exit.energy = 50.0
    pdata_exit.color = (1.0, 0.15, 0.12)
    pdata_exit.shadow_soft_size = 0.30
    pdata_exit.use_custom_distance = True
    pdata_exit.cutoff_distance = 16.0
    pobj_exit = bpy.data.objects.new(pdata_exit.name, pdata_exit)
    scene.collection.objects.link(pobj_exit)
    pobj_exit.location = (0.0, 76.0, Z_CEIL - 0.25)
    flicker_lights.append((exit_box, pdata_exit, 99, (2.6, 0.4, 0.6), 50.0))

elif doom_mode == 1:
    # Mode 1: Nukage Refinery & Cavernous Acid Vat
    make_dm_backdrop(
        sky_col=(0.14, 0.18, 0.12),
        mtn1_col=(0.12, 0.14, 0.11, 1.0),
        mtn2_col=(0.08, 0.10, 0.07, 1.0)
    )

    # Massive radioactive acid basin
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, CORR_LEN * 0.4, Z_SLIME))
    vat = bpy.context.active_object
    vat.name = "NukageVat"
    link_to_foreground(vat)
    vat.scale = (60.0, CORR_LEN * 1.2, 1.0)
    vat.color = (0.12, 0.96, 0.05, 1.0)

    # Central Steel Grating Catwalk
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 35.0, Z_FLR))
    catwalk = bpy.context.active_object
    catwalk.name = "WalkCatwalk"
    link_to_foreground(catwalk)
    catwalk.scale = (3.4, 90.0, 0.25)
    catwalk.color = (0.34, 0.36, 0.40, 1.0)

    # Yellow Safety Handrails & Vertical Stanchion Posts along central catwalk
    for rx in (-1.65, 1.65):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, 35.0, Z_FLR + 0.8))
        rail = bpy.context.active_object
        rail.name = "HazardRail"
        link_to_foreground(rail)
        rail.scale = (0.1, 90.0, 0.1)
        rail.color = (1.0, 0.82, 0.05, 1.0)
        for p_y in range(0, 72, 6):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, float(p_y), Z_FLR + 0.4))
            post = bpy.context.active_object
            post.name = "SupportRailPost"
            link_to_foreground(post)
            post.scale = (0.14, 0.14, 0.85)
            post.color = (0.25, 0.27, 0.30, 1.0)

    # Overhead Industrial Refinery Rafters & Discharge Pipes (cast dramatic shadows on catwalk)
    for r_i in range(9):
        ry = 4.0 + r_i * 8.5
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, ry, Z_CEIL + 0.4))
        rafter = bpy.context.active_object
        rafter.name = "SupportRafter"
        link_to_foreground(rafter)
        rafter.scale = (22.0, 0.65, 0.5)
        rafter.color = (0.24, 0.26, 0.28, 1.0)

        # Hanging Industrial Lamp under rafter
        if r_i % 2 == 0:
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, ry, Z_CEIL + 0.05))
            hlamp = bpy.context.active_object
            hlamp.name = "EmissiveHangingLamp_" + str(r_i)
            link_to_foreground(hlamp)
            hlamp.scale = (2.0, 0.45, 0.12)
            hlamp.color = (1.0, 0.95, 0.88, 1.0)

            pdata = bpy.data.lights.new("CatwalkLight_" + str(r_i), type='POINT')
            pdata.energy = 55.0
            pdata.color = (1.0, 0.94, 0.82)
            pdata.shadow_soft_size = 0.28
            pdata.use_custom_distance = True
            pdata.cutoff_distance = 18.0
            pobj = bpy.data.objects.new(pdata.name, pdata)
            scene.collection.objects.link(pobj)
            pobj.location = (0.0, ry, Z_CEIL - 0.18)
            if r_i % 4 == 0:
                flicker_lights.append((hlamp, pdata, r_i, (2.0, 0.45, 0.12), 55.0))

    # Radioactive acid vat point lights radiating upwards
    for vy in [6.0, 24.0, 42.0, 60.0, 78.0]:
        pdata_vat = bpy.data.lights.new("VatAcidGlow_" + str(int(vy)), type='POINT')
        pdata_vat.energy = 50.0
        pdata_vat.color = (0.18, 1.0, 0.08)
        pdata_vat.shadow_soft_size = 0.50
        pdata_vat.use_custom_distance = True
        pdata_vat.cutoff_distance = 16.0
        pobj_vat = bpy.data.objects.new(pdata_vat.name, pdata_vat)
        scene.collection.objects.link(pobj_vat)
        pobj_vat.location = (0.0, vy, Z_SLIME + 0.4)

    # Branching Side Catwalk 1 (Left to Pump Station at Y = 20)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-7.5, 20.0, Z_FLR))
    cw_l = bpy.context.active_object
    cw_l.name = "WalkSideL"
    link_to_foreground(cw_l)
    cw_l.scale = (11.0, 2.8, 0.25)
    cw_l.color = (0.32, 0.34, 0.38, 1.0)

    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=3.2, depth=0.3, location=(-13.0, 20.0, Z_FLR))
    pump_plat = bpy.context.active_object
    pump_plat.name = "WalkPumpPlat"
    link_to_foreground(pump_plat)
    pump_plat.color = (0.28, 0.30, 0.34, 1.0)

    # Pump pipes and barrels on platform
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.8, depth=4.5, location=(-13.0, 20.0, Z_FLR + 2.25))
    pump = bpy.context.active_object
    pump.name = "SupportPumpPipe"
    link_to_foreground(pump)
    pump.color = (0.42, 0.22, 0.16, 1.0)
    make_dm_barrel(-11.5, 22.0)
    make_dm_barrel(-14.2, 18.5)

    # Branching Side Catwalk 2 (Right to Control Terminal at Y = 42)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(7.5, 42.0, Z_FLR))
    cw_r = bpy.context.active_object
    cw_r.name = "WalkSideR"
    link_to_foreground(cw_r)
    cw_r.scale = (11.0, 2.8, 0.25)
    cw_r.color = (0.32, 0.34, 0.38, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(13.0, 42.0, Z_FLR))
    ctrl_plat = bpy.context.active_object
    ctrl_plat.name = "WalkCtrlPlat"
    link_to_foreground(ctrl_plat)
    ctrl_plat.scale = (6.0, 6.0, 0.3)
    ctrl_plat.color = (0.28, 0.30, 0.34, 1.0)
    make_dm_barrel(14.0, 43.5)
    make_dm_barrel(12.2, 40.5)

    # Full-height Refinery Support Pylons rising from Acid Vat to Overhead Rafters
    for c_i in range(8):
        cy = 8.0 + c_i * 9.0
        for cx in (-6.8, 6.8):
            p_h = (Z_CEIL + 0.6) - Z_SLIME
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.85, depth=p_h, location=(cx, cy, Z_SLIME + p_h / 2.0))
            col = bpy.context.active_object
            col.name = "SupportPylon"
            link_to_foreground(col)
            col.color = (0.32, 0.28, 0.24, 1.0)

    # End Bulkhead at Y = 78.0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 78.0, (Z_FLR + Z_CEIL)/2.0))
    end_wall = bpy.context.active_object
    end_wall.name = "WallRefineryBulkhead"
    link_to_foreground(end_wall)
    end_wall.scale = (28.0, 1.4, (Z_CEIL - Z_FLR) * 1.8)
    end_wall.color = (0.34, 0.32, 0.28, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 77.4, (Z_FLR + Z_CEIL)/2.0))
    airlock = bpy.context.active_object
    airlock.name = "HazardAirlock"
    link_to_foreground(airlock)
    airlock.scale = (6.0, 0.5, (Z_CEIL - Z_FLR) * 0.95)
    airlock.color = (0.95, 0.78, 0.05, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 77.0, (Z_FLR + Z_CEIL)/2.0))
    door = bpy.context.active_object
    door.name = "SupportAirlockDoor"
    link_to_foreground(door)
    door.scale = (4.8, 0.45, (Z_CEIL - Z_FLR) * 0.88)
    door.color = (0.38, 0.40, 0.44, 1.0)

elif doom_mode == 2:
    # Mode 2: Hell Citadel & Gothic Inferno (E3M1/E4M1)
    make_dm_backdrop(
        sky_col=(0.18, 0.05, 0.04),
        mtn1_col=(0.14, 0.05, 0.04, 1.0),
        mtn2_col=(0.09, 0.03, 0.03, 1.0)
    )

    # Blood-veined Stone Floor
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, CORR_LEN * 0.4, Z_FLR))
    flr = bpy.context.active_object
    flr.name = "HellFloorMain"
    link_to_foreground(flr)
    flr.scale = (40.0, CORR_LEN * 1.2, 1.0)
    flr.color = (0.45, 0.10, 0.08, 1.0)

    # Carved Floor Pentagrams (solid quad ribbons)
    for p_i in range(4):
        py = 10.0 + p_i * 18.0
        bm_pent = bmesh.new()
        z_pent = Z_FLR + 0.02
        star_order = [0, 2, 4, 1, 3, 0]
        pts = []
        for sp in range(5):
            ang = sp * (2.0 * math.pi / 5.0) - (math.pi / 2.0)
            pts.append((3.2 * math.cos(ang), py + 3.2 * math.sin(ang), z_pent))
        w = 0.08
        for i in range(5):
            p0 = pts[star_order[i]]
            p1 = pts[star_order[i+1]]
            dx = p1[0] - p0[0]
            dy = p1[1] - p0[1]
            L = math.hypot(dx, dy)
            nx = -dy / L * w
            ny = dx / L * w
            v0 = bm_pent.verts.new((p0[0] + nx, p0[1] + ny, z_pent))
            v1 = bm_pent.verts.new((p0[0] - nx, p0[1] - ny, z_pent))
            v2 = bm_pent.verts.new((p1[0] - nx, p1[1] - ny, z_pent))
            v3 = bm_pent.verts.new((p1[0] + nx, p1[1] + ny, z_pent))
            bm_pent.faces.new((v0, v1, v2, v3))
        n_ring = 32
        r_out = 3.4
        r_in = 3.2
        ov = [bm_pent.verts.new((r_out * math.cos(k * 2.0 * math.pi / float(n_ring)), py + r_out * math.sin(k * 2.0 * math.pi / float(n_ring)), z_pent)) for k in range(n_ring)]
        iv = [bm_pent.verts.new((r_in * math.cos(k * 2.0 * math.pi / float(n_ring)), py + r_in * math.sin(k * 2.0 * math.pi / float(n_ring)), z_pent)) for k in range(n_ring)]
        for k in range(n_ring):
            nk = (k + 1) % n_ring
            bm_pent.faces.new((ov[k], ov[nk], iv[nk], iv[k]))
        m_pent = bpy.data.meshes.new("Pentagram_" + str(p_i))
        bm_pent.to_mesh(m_pent)
        bm_pent.free()
        o_pent = bpy.data.objects.new("Pentagram_" + str(p_i), m_pent)
        foreground_col.objects.link(o_pent)
        o_pent.color = (0.95, 0.15, 0.12, 1.0)

        pdata_pent = bpy.data.lights.new("PentagramGlow_" + str(p_i), type='POINT')
        pdata_pent.energy = 45.0
        pdata_pent.color = (1.0, 0.12, 0.10)
        pdata_pent.shadow_soft_size = 0.40
        pdata_pent.use_custom_distance = True
        pdata_pent.cutoff_distance = 12.0
        pobj_pent = bpy.data.objects.new(pdata_pent.name, pdata_pent)
        scene.collection.objects.link(pobj_pent)
        pobj_pent.location = (0.0, py, Z_FLR + 0.4)

    # Scorched Brick Citadel Walls with Openings
    h_left_intervals = [(-10.0, 16.0), (26.0, 50.0), (60.0, 95.0)]
    h_right_intervals = [(-10.0, 30.0), (42.0, 95.0)]

    def build_hell_walls(name, intervals, wx):
        for idx_w, (y0, y1) in enumerate(intervals):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(wx, 0.5 * (y0 + y1), 0.5 * (Z_FLR + Z_CEIL + 0.6)))
            o = bpy.context.active_object
            o.name = f"{{name}}_{{idx_w}}"
            link_to_foreground(o)
            o.scale = (0.55, abs(y1 - y0), (Z_CEIL + 0.6 - Z_FLR))
            o.color = (0.42, 0.12, 0.10, 1.0)

    build_hell_walls("HellWallLeft", h_left_intervals, -5.2)
    build_hell_walls("HellWallRight", h_right_intervals, 5.2)

    # Branching Gothic Crypts
    make_dm_side_room(-5.0, -14.0, 16.0, 26.0, wall_col=(0.34, 0.10, 0.09, 1.0), flr_col=(0.35, 0.08, 0.08, 1.0), has_ceil=False)
    make_dm_side_room(5.0, 15.0, 30.0, 42.0, wall_col=(0.34, 0.10, 0.09, 1.0), flr_col=(0.35, 0.08, 0.08, 1.0), has_ceil=False)

    # Flaming Cauldrons / Skull Braziers on Pedestals
    for b_i in range(8):
        by = 6.0 + b_i * 10.0
        bx = -3.8 if (b_i % 2 == 0) else 3.8
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, Z_FLR + 0.6))
        ped = bpy.context.active_object
        ped.name = "SupportPedestal"
        link_to_foreground(ped)
        ped.scale = (0.8, 0.8, 1.2)
        ped.color = (0.18, 0.14, 0.14, 1.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.45, location=(bx, by, Z_FLR + 1.45))
        flame = bpy.context.active_object
        flame.name = "EmissiveFlame"
        link_to_foreground(flame)
        flame.color = (1.0, 0.35, 0.05, 1.0)

        pdata_brz = bpy.data.lights.new("BrazierLight_" + str(b_i), type='POINT')
        pdata_brz.energy = 65.0
        pdata_brz.color = (1.0, 0.45, 0.08)
        pdata_brz.shadow_soft_size = 0.35
        pdata_brz.use_custom_distance = True
        pdata_brz.cutoff_distance = 18.0
        pobj_brz = bpy.data.objects.new(pdata_brz.name, pdata_brz)
        scene.collection.objects.link(pobj_brz)
        pobj_brz.location = (bx, by, Z_FLR + 1.7)
        flicker_lights.append((flame, pdata_brz, b_i, (1.0, 1.0, 1.0), 65.0))

    # Obsidian Columns & Overhead Gothic Flying Buttress Arches (cast dramatic rib shadows)
    for c_i in range(7):
        cy = 6.0 + c_i * 11.0
        for cx in (-4.7, 4.7):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.72, depth=(Z_CEIL - Z_FLR) + 1.2, location=(cx, cy, (Z_FLR + Z_CEIL)/2.0 + 0.2))
            col = bpy.context.active_object
            col.name = "SupportObsidianCol"
            link_to_foreground(col)
            col.color = (0.18, 0.12, 0.14, 1.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, cy, Z_CEIL + 0.55))
        rib = bpy.context.active_object
        rib.name = "SupportGothicRib"
        link_to_foreground(rib)
        rib.scale = (10.2, 0.65, 0.55)
        rib.color = (0.24, 0.09, 0.09, 1.0)

    # End Gateway at Y = 78.0: Demonic Fortress Arch & Portcullis
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 78.0, (Z_FLR + Z_CEIL)/2.0))
    end_wall = bpy.context.active_object
    end_wall.name = "HellWallEnd"
    link_to_foreground(end_wall)
    end_wall.scale = (26.0, 1.4, (Z_CEIL - Z_FLR) * 1.8)
    end_wall.color = (0.32, 0.09, 0.08, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 77.4, (Z_FLR + Z_CEIL)/2.0))
    arch = bpy.context.active_object
    arch.name = "SupportHellArch"
    link_to_foreground(arch)
    arch.scale = (6.4, 0.5, (Z_CEIL - Z_FLR) * 1.1)
    arch.color = (0.18, 0.12, 0.14, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 77.0, (Z_FLR + Z_FLR * 0.0 + Z_CEIL)/2.0))
    gate = bpy.context.active_object
    gate.name = "SupportHellGate"
    link_to_foreground(gate)
    gate.scale = (5.0, 0.45, (Z_CEIL - Z_FLR) * 0.90)
    gate.color = (0.55, 0.14, 0.10, 1.0)

    pdata_gate = bpy.data.lights.new("HellGateGlow", type='POINT')
    pdata_gate.energy = 65.0
    pdata_gate.color = (1.0, 0.20, 0.10)
    pdata_gate.shadow_soft_size = 0.35
    pdata_gate.use_custom_distance = True
    pdata_gate.cutoff_distance = 20.0
    pobj_gate = bpy.data.objects.new(pdata_gate.name, pdata_gate)
    scene.collection.objects.link(pobj_gate)
    pobj_gate.location = (0.0, 76.5, Z_CEIL - 0.2)

else:
    # Mode 3: Deimos Computer Matrix & Teleporter Gateway
    make_dm_backdrop(
        sky_col=(0.04, 0.06, 0.10),
        mtn1_col=(0.08, 0.11, 0.16, 1.0),
        mtn2_col=(0.05, 0.07, 0.11, 1.0)
    )

    # Outer Deimos Techbase Walls with Side Room Openings
    d_left_intervals = [(-10.0, 14.0), (24.0, 95.0)]
    d_right_intervals = [(-10.0, 36.0), (48.0, 95.0)]
    for idx_w, (y0, y1) in enumerate(d_left_intervals):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-5.0, 0.5 * (y0 + y1), 0.5 * (Z_FLR + Z_CEIL)))
        dw = bpy.context.active_object
        dw.name = f"CompOuterWallL_{{idx_w}}"
        link_to_foreground(dw)
        dw.scale = (0.45, abs(y1 - y0), (Z_CEIL - Z_FLR))
        dw.color = (0.20, 0.23, 0.29, 1.0)
    for idx_w, (y0, y1) in enumerate(d_right_intervals):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(5.0, 0.5 * (y0 + y1), 0.5 * (Z_FLR + Z_CEIL)))
        dw = bpy.context.active_object
        dw.name = f"CompOuterWallR_{{idx_w}}"
        link_to_foreground(dw)
        dw.scale = (0.45, abs(y1 - y0), (Z_CEIL - Z_FLR))
        dw.color = (0.20, 0.23, 0.29, 1.0)

    # Modular Tech Circuit Floor Tiles
    def make_circuit_floor():
        bm = bmesh.new()
        ny = 40
        nx = 8
        dx = 12.0 / float(nx)
        dy = CORR_LEN / float(ny)
        for jy in range(ny):
            y0 = -10.0 + jy * dy
            y1 = y0 + dy
            for ix in range(nx):
                x0 = -6.0 + ix * dx
                x1 = x0 + dx
                v0 = bm.verts.new((x0, y0, Z_FLR))
                v1 = bm.verts.new((x1, y0, Z_FLR))
                v2 = bm.verts.new((x1, y1, Z_FLR))
                v3 = bm.verts.new((x0, y1, Z_FLR))
                bm.faces.new((v0, v1, v2, v3))
        m = bpy.data.meshes.new("CircuitFloor")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new("CircuitFloor", m)
        foreground_col.objects.link(o)
        o.color = (0.20, 0.24, 0.30, 1.0)
        return o

    make_circuit_floor()

    # Raised Hexagonal Teleporter Dais
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=4.2, depth=0.4, location=(0.0, 32.0, Z_FLR + 0.2))
    pad = bpy.context.active_object
    pad.name = "EmissiveTeleporterPad"
    link_to_foreground(pad)
    pad.color = (0.10, 0.95, 1.0, 1.0)

    pdata_tel = bpy.data.lights.new("TeleporterPadGlow", type='POINT')
    pdata_tel.energy = 25.0
    pdata_tel.color = (0.10, 0.95, 1.0)
    pdata_tel.shadow_soft_size = 0.35
    pdata_tel.use_custom_distance = True
    pdata_tel.cutoff_distance = 14.0
    pobj_tel = bpy.data.objects.new(pdata_tel.name, pdata_tel)
    scene.collection.objects.link(pobj_tel)
    pobj_tel.location = (0.0, 32.0, Z_FLR + 0.6)

    # Branching Side Server Rooms
    make_dm_side_room(-4.6, -14.0, 14.0, 24.0, wall_col=(0.22, 0.25, 0.32, 1.0), flr_col=(0.18, 0.20, 0.26, 1.0), has_ceil=False)
    make_dm_side_room(4.6, 14.0, 36.0, 48.0, wall_col=(0.22, 0.25, 0.32, 1.0), flr_col=(0.18, 0.20, 0.26, 1.0), has_ceil=False)

    # Mainframe Computer Server Racks along main corridor
    for s_i in range(10):
        sy = 6.0 + s_i * 8.5
        if (14.0 <= sy <= 24.0) or (36.0 <= sy <= 48.0):
            continue
        for sx in (-4.2, 4.2):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, Z_FLR + 1.6))
            rack = bpy.context.active_object
            rack.name = "CompRack"
            link_to_foreground(rack)
            rack.scale = (0.8, 3.8, 3.2)
            rack.color = (0.24, 0.28, 0.34, 1.0)

            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 0.90, sy, Z_FLR + 1.6))
            led = bpy.context.active_object
            led.name = "EmissiveLED"
            link_to_foreground(led)
            led.scale = (0.06, 3.4, 2.6)
            led.color = (1.0, 0.20, 0.20, 1.0) if (s_i % 2 == 0) else (0.1, 0.95, 0.4, 1.0)

    # Server Racks inside side rooms
    for r_x, r_y in [(-10.0, 17.0), (-10.0, 21.0), (10.0, 39.0), (10.0, 44.0)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(r_x, r_y, Z_FLR + 1.6))
        s_rack = bpy.context.active_object
        s_rack.name = "CompSideRack"
        link_to_foreground(s_rack)
        s_rack.scale = (2.8, 0.8, 3.2)
        s_rack.color = (0.22, 0.26, 0.32, 1.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(r_x, r_y * 0.98, Z_FLR + 1.6))
        s_scr = bpy.context.active_object
        s_scr.name = "EmissiveSideScr"
        link_to_foreground(s_scr)
        s_scr.scale = (2.2, 0.06, 1.8)
        s_scr.color = (0.10, 0.95, 0.90, 1.0)

    for r_x, r_y in [(-10.0, 19.0), (10.0, 41.5)]:
        pdata_srv = bpy.data.lights.new("ServerRoomGlow_" + str(int(r_x)), type='POINT')
        pdata_srv.energy = 35.0
        pdata_srv.color = (0.10, 0.92, 1.0)
        pdata_srv.shadow_soft_size = 0.30
        pdata_srv.use_custom_distance = True
        pdata_srv.cutoff_distance = 12.0
        pobj_srv = bpy.data.objects.new(pdata_srv.name, pdata_srv)
        scene.collection.objects.link(pobj_srv)
        pobj_srv.location = (r_x, r_y, Z_FLR + 1.6)

    # Open Coffered Tech Ceiling Side Soffits (leaves central skylight channel so overhead trusses cast sharp shadows)
    for cx_s in (-6.2, 6.2):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx_s, 36.0, Z_CEIL + 0.15))
        soffit = bpy.context.active_object
        soffit.name = "SupportTechSoffit"
        link_to_foreground(soffit)
        soffit.scale = (5.2, 96.0, 0.35)
        soffit.color = (0.18, 0.21, 0.26, 1.0)

    # High-Tech Ceiling Cable Trusses & Light Panels
    for c_i in range(9):
        cy = 2.0 + c_i * 9.0
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, cy, Z_CEIL))
        truss = bpy.context.active_object
        truss.name = "SupportTechTruss"
        link_to_foreground(truss)
        truss.scale = (11.0, 0.65, 0.45)
        truss.color = (0.26, 0.30, 0.36, 1.0)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, cy, Z_CEIL - 0.18))
        c_light = bpy.context.active_object
        c_light.name = "EmissiveCeilLight"
        link_to_foreground(c_light)
        c_light.scale = (2.2, 1.4, 0.12)
        c_light.color = (0.85, 0.95, 1.0, 1.0)

        pdata_mtx = bpy.data.lights.new("MatrixCeilLight_" + str(c_i), type='POINT')
        pdata_mtx.energy = 55.0
        pdata_mtx.color = (0.88, 0.96, 1.0)
        pdata_mtx.shadow_soft_size = 0.25
        pdata_mtx.use_custom_distance = True
        pdata_mtx.cutoff_distance = 18.0
        pobj_mtx = bpy.data.objects.new(pdata_mtx.name, pdata_mtx)
        scene.collection.objects.link(pobj_mtx)
        pobj_mtx.location = (0.0, cy, Z_CEIL - 0.32)
        if c_i % 3 == 0:
            flicker_lights.append((c_light, pdata_mtx, c_i, (2.2, 1.4, 0.12), 55.0))

    # End Security Checkpoint Bulkhead at Y = 78.0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 78.0, (Z_FLR + Z_CEIL)/2.0))
    end_wall = bpy.context.active_object
    end_wall.name = "CompEndWall"
    link_to_foreground(end_wall)
    end_wall.scale = (26.0, 1.2, (Z_CEIL - Z_FLR) * 1.6)
    end_wall.color = (0.24, 0.28, 0.34, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 77.4, (Z_FLR + Z_CEIL)/2.0))
    gw = bpy.context.active_object
    gw.name = "EmissiveGateFrame"
    link_to_foreground(gw)
    gw.scale = (6.4, 0.5, (Z_CEIL - Z_FLR) * 0.95)
    gw.color = (0.10, 0.95, 1.0, 1.0)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 77.0, (Z_FLR + Z_CEIL)/2.0))
    door = bpy.context.active_object
    door.name = "SupportTechDoor"
    link_to_foreground(door)
    door.scale = (5.0, 0.45, (Z_CEIL - Z_FLR) * 0.88)
    door.color = (0.32, 0.36, 0.42, 1.0)

# =========================================================================
# 1993 idTech 1 LIGHTING, SHADOWS & PROCEDURAL PIXEL TEXTURES
# =========================================================================
# Directional Key Sun for Courtyard & Arch Rib Shadows in EEVEE
sun_data = bpy.data.lights.new("DoomSun", type='SUN')
sun_data.energy = 0.45
sun_data.color = (1.0, 0.94, 0.86) if doom_mode in (0, 1) else ((1.0, 0.72, 0.55) if doom_mode == 2 else (0.88, 0.94, 1.0))
sun_obj = bpy.data.objects.new("DoomSun", sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(52.0), math.radians(22.0), math.radians(-38.0))

# Procedural 64x64 idTech 1 Pixel-Art WAD Texture Generator & Material Cache
doom_mat_cache = dict()

def get_doom_textured_mat(pat_type, base_rgba):
    cr = round(float(base_rgba[0]), 2)
    cg = round(float(base_rgba[1]), 2)
    cb = round(float(base_rgba[2]), 2)
    key = (pat_type, cr, cg, cb)
    if key in doom_mat_cache:
        return doom_mat_cache[key]

    tw, th = 64, 64
    img_name = f"DoomTex_{{pat_type}}_{{int(cr*100)}}_{{int(cg*100)}}_{{int(cb*100)}}"
    img = bpy.data.images.new(img_name, width=tw, height=th)
    px = [1.0] * (tw * th * 4)

    for py in range(th):
        # Vertical ambient occlusion & grime gradient (darkens floor & ceiling junctions, brightens eye level)
        v_norm = py / float(th - 1)
        vert_ao = 0.58 + 0.54 * math.sin(v_norm * math.pi)
        if py < 7:
            vert_ao *= (0.55 + 0.06 * py)
        elif py > 57:
            vert_ao *= (0.62 + 0.05 * (63 - py))

        for px_i in range(tw):
            # Longitudinal sector light pool modulation across 64px span
            sec_pool = 0.76 + 0.28 * (0.5 + 0.5 * math.sin(px_i * 2.0 * math.pi / float(tw)))
            # Deterministic pixel-art dither grain
            h_noise = (((px_i * 374761393 + py * 668265263) ^ (px_i * 1274126177)) & 0xFF) / 255.0
            grain = 0.86 + 0.28 * h_noise

            r, g, b = cr, cg, cb

            if pat_type == "STARTAN":
                # Ribbed UAC Techbase Wall: 16px wide panels, horizontal recessed bands, bevels & steel rivets
                lx = px_i % 16
                sh = vert_ao * sec_pool * grain
                if lx == 0 or py in (0, 15, 31, 47, 63):
                    sh *= 0.34
                elif lx == 1 or py in (1, 16, 32, 48):
                    sh *= 1.32
                elif lx == 15 or py in (14, 30, 46, 62):
                    sh *= 0.58
                # Rivets in panel corners
                if lx in (3, 12) and (py % 16) in (3, 12):
                    sh *= 0.42
                elif lx in (3, 12) and (py % 16) in (4, 13):
                    sh *= 1.35
                # Recessed vertical grooves inside middle band (18 <= py <= 44)
                if 18 <= py <= 44 and (lx % 4 == 2):
                    sh *= 0.68
                # Rust/grime tint near floor
                if py < 12 and h_noise > 0.52:
                    r = r * 0.85 + 0.08
                    g = g * 0.72
                    b = b * 0.58
                r, g, b = r * sh, g * sh, b * sh

            elif pat_type == "HELL_BRICK":
                # Scorched Gothic Stone Courses with Chiseled Bevels & Glowing Lava Mortar Veins
                row = py // 8
                stag = (row % 2) * 8
                bx_m = (px_i + stag) % 16
                by_m = py % 8
                sh = vert_ao * sec_pool * grain
                if by_m == 0 or bx_m == 0:
                    # Mortar joint: deep char-black with glowing crimson ember fissures near bottom
                    if py < 20 and h_noise > 0.58:
                        r, g, b = 0.95, 0.28, 0.06
                    else:
                        r, g, b = r * 0.22, g * 0.18, b * 0.18
                else:
                    if by_m == 7 or bx_m == 1:
                        sh *= 1.32
                    elif by_m == 1 or bx_m == 15:
                        sh *= 0.55
                    # Per-brick color variation
                    b_var = 0.82 + 0.36 * ((((row * 31 + ((px_i + stag) // 16) * 17) & 7)) / 7.0)
                    r, g, b = r * sh * b_var, g * sh * b_var, b * sh * b_var

            elif pat_type == "COMP_WALL":
                # Deimos Mainframe Server Wall: Dark Chassis, Ventilation Slats & Blinking Status LEDs
                lx = px_i % 16
                ly = py % 16
                sh = vert_ao * sec_pool * grain
                if lx == 0 or ly == 0:
                    r, g, b = r * 0.30, g * 0.32, b * 0.36
                elif lx == 1 or ly == 15:
                    r, g, b = r * 1.35 * sh, g * 1.35 * sh, b * 1.35 * sh
                elif 4 <= lx <= 12 and (ly in (4, 8, 12)):
                    # Blinking LED & circuit trace pixels
                    if (px_i // 16 + py // 16 + lx) % 5 == 0 and h_noise > 0.35:
                        r, g, b = 0.12, 0.95, 0.88
                    elif (px_i // 16 + ly) % 7 == 0 and h_noise > 0.45:
                        r, g, b = 0.98, 0.22, 0.18
                    else:
                        r, g, b = r * 0.35, g * 0.38, b * 0.42
                else:
                    r, g, b = r * sh, g * sh, b * sh

            elif pat_type == "SUPPORT":
                # Heavy Fluted Structural Metal / Blast Door with Double Rivet Columns
                lx = px_i % 8
                sh = vert_ao * grain
                if lx in (0, 7) or py in (0, 31, 63):
                    sh *= 0.36
                elif lx in (1, 2) or py in (1, 32):
                    sh *= 1.34
                elif lx == 4:
                    sh *= 0.62
                if lx in (2, 5) and (py % 6 == 3):
                    sh *= 1.42 if (py % 12 == 3) else 0.40
                r, g, b = r * sh, g * sh, b * sh

            elif pat_type == "FLOOR_TILE":
                # Interlocking 16x16 Beveled Metal Floor Plates with Corner Bolts & Light Pools
                lx = px_i % 16
                ly = py % 16
                radial_pool = (0.74 + 0.30 * math.sin(px_i * math.pi / 32.0) * math.sin(py * math.pi / 32.0))
                sh = radial_pool * grain
                if lx == 0 or ly == 0:
                    sh *= 0.35
                elif lx == 1 or ly == 15:
                    sh *= 1.30
                elif lx == 15 or ly == 1:
                    sh *= 0.58
                if lx in (3, 12) and ly in (3, 12):
                    sh *= 0.45
                # Diagonal tread grip pattern inside plate
                if 4 <= lx <= 11 and 4 <= ly <= 11 and ((lx + ly) % 4 == 0):
                    sh *= 0.84
                r, g, b = r * sh, g * sh, b * sh

            elif pat_type == "HELL_FLOOR":
                # Cracked Bloodstone & Scorched Basalt Slabs with Magma Veins
                cx_f = (px_i + int(4.0 * math.sin(py * 0.25))) % 16
                cy_f = (py + int(4.0 * math.cos(px_i * 0.25))) % 16
                sh = (0.72 + 0.32 * math.sin(px_i * math.pi / 32.0)) * grain
                if cx_f == 0 or cy_f == 0:
                    r, g, b = 0.92, 0.18, 0.06
                elif cx_f == 1 or cy_f == 1:
                    r, g, b = r * 0.45, g * 0.25, b * 0.20
                else:
                    r, g, b = r * sh, g * sh, b * sh

            elif pat_type == "CIRCUIT_FLOOR":
                # Deimos Tech Matrix Floor with Copper/Cyan Circuit Traces
                lx = px_i % 16
                ly = py % 16
                sh = (0.78 + 0.26 * math.sin(px_i * math.pi / 32.0)) * grain
                if lx == 0 or ly == 0:
                    r, g, b = r * 0.38, g * 0.40, b * 0.45
                elif (lx == 8 and 3 <= ly <= 13) or (ly == 8 and 3 <= lx <= 13):
                    r, g, b = 0.08, 0.68, 0.78
                elif lx in (4, 12) and ly in (4, 12):
                    r, g, b = 0.72, 0.52, 0.20
                else:
                    r, g, b = r * sh, g * sh, b * sh

            elif pat_type == "NUKAGE":
                # Swirling Radioactive Nukage Acid with Bright Toxic Bubbles
                w1 = math.sin(px_i * 0.22 + py * 0.14) + math.cos(px_i * 0.15 - py * 0.26)
                w2 = math.sin((px_i - 20) * 0.31 + (py - 30) * 0.29)
                bub = (w1 + w2) * 0.33
                if bub > 0.52:
                    r, g, b = 0.48 * grain, 1.0, 0.18 * grain
                elif bub > 0.05:
                    r, g, b = 0.14 * grain, 0.82 * grain, 0.05 * grain
                else:
                    r, g, b = 0.05 * grain, 0.38 * grain, 0.02 * grain

            elif pat_type == "HAZARD":
                # 45-Degree Diagonal Yellow & Black Caution Stripes with Worn Metal Scuffs
                diag = (px_i + py) % 16
                if diag < 8:
                    r, g, b = 0.98 * grain, 0.78 * grain, 0.05 * grain
                else:
                    r, g, b = 0.08 * grain, 0.08 * grain, 0.09 * grain
                if py in (0, 63) or px_i in (0, 63):
                    r, g, b = r * 0.55, g * 0.55, b * 0.55

            elif pat_type == "BARREL":
                # Corrugated Olive-Drab Nukage Drum with Rust & Toxic Green Seepage
                sh = vert_ao * grain
                if (py % 16) in (0, 1, 15):
                    sh *= 0.38
                elif (py % 16) in (2, 3):
                    sh *= 1.32
                if 26 <= px_i <= 31 and py > 22:
                    r, g, b = 0.22 * grain, 0.96 * grain, 0.08 * grain
                else:
                    r, g, b = r * sh, g * sh, b * sh

            elif pat_type == "ROCK":
                # Craggy Stratified Phobos / Hell Horizon Cliffs
                strata = math.sin(py * 0.35 + 2.5 * math.sin(px_i * 0.18))
                crevice = math.cos(px_i * 0.42 + 1.8 * math.sin(py * 0.22))
                sh = (0.72 + 0.32 * strata + 0.24 * crevice) * grain
                r, g, b = r * sh, g * sh, b * sh

            else:
                # EMISSIVE_GRID: Scanline CRT / Glowing Light / Pentagram Texture
                lx = px_i % 8
                ly = py % 4
                sh = 1.08 if (ly != 0 and lx != 0) else 0.68
                r, g, b = min(1.0, r * sh), min(1.0, g * sh), min(1.0, b * sh)

            idx = (py * tw + px_i) * 4
            px[idx] = max(0.0, min(1.0, r))
            px[idx + 1] = max(0.0, min(1.0, g))
            px[idx + 2] = max(0.0, min(1.0, b))
            px[idx + 3] = 1.0

    img.pixels = px
    img.pack()

    mat = bpy.data.materials.new(img_name + "_Mat")
    mat.diffuse_color = (cr, cg, cb, 1.0)
    nt = mat.node_tree
    tex_node = nt.nodes.new('ShaderNodeTexImage')
    tex_node.image = img
    tex_node.interpolation = 'Closest'
    tex_node.extension = 'REPEAT'
    nt.nodes.active = tex_node
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf:
        nt.links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])
        emis_col = bsdf.inputs.get('Emission Color') or bsdf.inputs.get('Emission')
        emis_str = bsdf.inputs.get('Emission Strength')
        if emis_col and emis_str:
            if "TeleporterPad" in img_name:
                nt.links.new(tex_node.outputs['Color'], emis_col)
                emis_str.default_value = 1.0
            elif pat_type == "EMISSIVE_GRID" or "Emissive" in img_name:
                nt.links.new(tex_node.outputs['Color'], emis_col)
                emis_str.default_value = 1.8
            elif pat_type == "NUKAGE":
                nt.links.new(tex_node.outputs['Color'], emis_col)
                emis_str.default_value = 1.8

    doom_mat_cache[key] = mat
    return mat

# Apply World-Space Box-Projected UVs and Matched DOOM WAD Textures to all Foreground Meshes
for dm_obj in list(foreground_col.objects):
    if dm_obj.type != 'MESH' or not dm_obj.data or dm_obj.name.startswith("DoomSprite_"):
        continue
    me = dm_obj.data
    # Ensure unique mesh data if shared so world-space UVs match each object's transform
    if me.users > 1:
        me = me.copy()
        dm_obj.data = me

    nm = dm_obj.name
    c_r, c_g, c_b = dm_obj.color[0], dm_obj.color[1], dm_obj.color[2]

    # Classify object into authentic DOOM texture archetype
    if "Mtn" in nm:
        pat = "ROCK"
    elif "Nukage" in nm or (c_r < 0.25 and c_g > 0.85 and c_b < 0.20):
        pat = "NUKAGE"
    elif "Hazard" in nm or "HazSign" in nm or (c_r > 0.85 and c_g > 0.70 and c_b < 0.20):
        pat = "HAZARD"
    elif "Emissive" in nm or "Pentagram" in nm or (max(c_r, c_g, c_b) > 0.84):
        pat = "EMISSIVE_GRID"
    elif "Cylinder" in nm and (0.20 <= c_r <= 0.30 and 0.30 <= c_g <= 0.40):
        pat = "BARREL"
    elif any(k in nm for k in ("Walk", "Floor", "Plane", "Bridge", "Plat")):
        if doom_mode == 2:
            pat = "HELL_FLOOR"
        elif doom_mode == 3:
            pat = "CIRCUIT_FLOOR"
        else:
            pat = "FLOOR_TILE"
    elif any(k in nm for k in ("Support", "Door", "Buttress", "Beam", "Lintel", "Trim", "Col", "Arch", "Gate", "Truss", "Pylon", "Rafter", "Pedestal")):
        pat = "SUPPORT"
    else:
        if doom_mode == 2:
            pat = "HELL_BRICK"
        elif doom_mode == 3:
            pat = "COMP_WALL"
        else:
            pat = "STARTAN"

    if len(me.polygons) > 0:
        uv_layer = me.uv_layers.active.data if me.uv_layers.active else me.uv_layers.new(name="UVMap").data
        loc = dm_obj.location
        sc = dm_obj.scale
        sx = abs(sc.x) if abs(sc.x) > 1e-4 else 1.0
        sy = abs(sc.y) if abs(sc.y) > 1e-4 else 1.0
        sz = abs(sc.z) if abs(sc.z) > 1e-4 else 1.0
        u_scale = 0.22 if pat in ("FLOOR_TILE", "HELL_FLOOR", "CIRCUIT_FLOOR", "NUKAGE") else 0.18
        for poly in me.polygons:
            nx = abs(poly.normal.x) / sx
            ny = abs(poly.normal.y) / sy
            nz = abs(poly.normal.z) / sz
            for loop_idx in poly.loop_indices:
                v_co = me.vertices[me.loops[loop_idx].vertex_index].co
                wx = loc.x + v_co.x * sc.x
                wy = loc.y + v_co.y * sc.y
                wz = loc.z + v_co.z * sc.z
                if nz >= nx and nz >= ny:
                    u_val = wx * u_scale
                    v_val = wy * u_scale
                elif nx >= ny:
                    u_val = wy * u_scale
                    v_val = (wz - Z_FLR) / max(0.5, Z_CEIL - Z_FLR)
                else:
                    u_val = wx * u_scale
                    v_val = (wz - Z_FLR) / max(0.5, Z_CEIL - Z_FLR)
                uv_layer[loop_idx].uv = (u_val, v_val)

    dm_mat = get_doom_textured_mat(pat, (c_r, c_g, c_b))
    me.materials.clear()
    me.materials.append(dm_mat)

# =========================================================================
# 2.5D PIXEL-ART BILLBOARD SPRITES (Canisters, Power-Ups & Classic Enemies)
# Cutout silhouette bmesh quads with nearest-neighbor 64x64 pixel textures
# that enlarge in perspective and rotate around Z to face the viewer.
# =========================================================================
doom_sprite_cache = dict()
doom_billboards = []
bayer_4x4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

def get_doom_sprite_template(sp_type):
    if sp_type in doom_sprite_cache:
        return doom_sprite_cache[sp_type]

    tw, th = 64, 64
    px = [0.0] * (tw * th * 4)
    opaque = [[False] * tw for _ in range(th)]

    for py in range(th):
        img_y = (th - 1) - py
        for x in range(tw):
            dth = (bayer_4x4[py % 4][x % 4] / 16.0) - 0.5
            hit = False
            r, g, b = 0.0, 0.0, 0.0

            if sp_type == "BAR1":
                if 8 <= py < 60 and 16 <= x < 48:
                    nx = (x - 31.5) / 16.0
                    if abs(nx) <= 1.0:
                        cyl = math.sqrt(max(0.0, 1.0 - nx * nx))
                        spec = math.exp(-((nx + 0.35) ** 2) * 9.0) * 0.45
                        sh = 0.35 + 0.65 * cyl + spec + 0.08 * dth
                        if py < 14:
                            ry = (py - 10.5) / 3.5
                            if nx * nx + ry * ry <= 1.05:
                                hit = True
                                if math.sin(x * 0.7 + py * 1.1) > 0.35:
                                    r, g, b = 0.51, 1.0, 0.20
                                else:
                                    r, g, b = 0.18, 0.82, 0.08
                        else:
                            hit = True
                            if py in (14, 15, 28, 29, 43, 44, 58, 59):
                                r, g, b = 0.29 * sh, 0.32 * sh, 0.27 * sh
                            else:
                                r, g, b = 0.37 * sh, 0.50 * sh, 0.27 * sh
                                if (py % 7) == 0:
                                    r, g, b = r * 0.72, g * 0.72, b * 0.72
                            if 33 <= x <= 37 and 14 <= py <= 36 and (py < 28 or x in (34, 35)):
                                r, g, b = 0.27, 0.96, 0.12
                            if 31 <= py <= 41 and 26 <= x <= 37:
                                dx, dy = x - 31.5, py - 36.0
                                dist = math.hypot(dx, dy)
                                if dist <= 5.2:
                                    ang = (math.atan2(dy, dx) + math.pi) % (2.0 * math.pi / 3.0)
                                    if dist < 1.5 or (dist > 2.2 and ang < 1.05):
                                        r, g, b = 0.94 * sh, 0.78 * sh, 0.08 * sh
                                    else:
                                        r, g, b = 0.10, 0.10, 0.10

            elif sp_type == "MEDI":
                if 18 <= py < 56 and 10 <= x < 54:
                    if not ((x < 13 or x > 50) and (py < 21 or py > 52)):
                        if py < 24:
                            if 23 <= x <= 40 and (py >= 20 or 25 <= x <= 38) and not (27 <= x <= 36 and py >= 21):
                                hit = True
                                r, g, b = 0.35, 0.37, 0.40
                        else:
                            hit = True
                            nx = (x - 32.0) / 22.0
                            ny = (py - 39.0) / 16.0
                            bev = 1.22 if (x < 14 or py < 27) else (0.62 if (x > 49 or py > 51) else 1.0)
                            sh = bev * (0.92 - 0.15 * nx - 0.12 * ny + 0.06 * dth)
                            r, g, b = 0.84 * sh, 0.83 * sh, 0.79 * sh
                            if x in (13, 50) or py in (26, 52):
                                r, g, b = 0.33, 0.32, 0.31
                            cx, cy = abs(x - 32), abs(py - 39)
                            if (cx <= 3 and cy <= 9) or (cx <= 9 and cy <= 3):
                                c_sh = 1.15 if (x < 32 or py < 39) else 0.85
                                r, g, b = 0.88 * c_sh, 0.11 * c_sh, 0.09 * c_sh

            elif sp_type == "ARM1":
                if 12 <= py < 56 and 10 <= x < 54:
                    dx = abs(x - 31.5)
                    if (12 <= py <= 26 and dx <= 21 - (26 - py) * 0.4 and not (dx < 6 and py < 18)) or \
                       (27 <= py <= 44 and dx <= 15 - (py - 27) * 0.2) or \
                       (45 <= py <= 55 and 2 <= dx <= 13 - (py - 45) * 0.35):
                        hit = True
                        nx = (x - 31.5) / 18.0
                        cyl = math.sqrt(max(0.1, 1.0 - nx * nx))
                        spec = math.exp(-((nx + 0.25) ** 2) * 8.0) * 0.45
                        sh = 0.35 + 0.65 * cyl + spec + 0.07 * dth
                        if py in (26, 33, 40, 46) or int(dx) in (7, 14):
                            r, g, b = 0.12 * sh, 0.29 * sh, 0.11 * sh
                        else:
                            r, g, b = 0.25 * sh, 0.76 * sh, 0.22 * sh
                        if 28 <= py <= 32 and dx <= 3:
                            r, g, b = 0.90 * sh, 0.76 * sh, 0.18 * sh

            elif sp_type == "SOUL":
                nx = (x - 31.5) / 23.0
                ny = (py - 31.5) / 23.0
                r2 = nx * nx + ny * ny
                if r2 <= 1.0:
                    hit = True
                    rz = math.sqrt(1.0 - r2)
                    spec = math.exp(-((nx + 0.38) ** 2 + (ny + 0.38) ** 2) * 10.0)
                    rim = (1.0 - rz) ** 2
                    sh = 0.35 + 0.65 * rz + 0.08 * dth + 0.12 * math.sin(nx * 5.0 + ny * 4.0)
                    r = (0.14 + 0.55 * spec + 0.29 * rim) * sh
                    g = (0.37 + 0.59 * spec + 0.41 * rim) * sh
                    b = (0.92 + 0.16 * spec) * min(1.15, sh + 0.25)
                    fx = abs(x - 31.5)
                    ey_d = ((fx - 6.2) / 3.4) ** 2 + ((py - 27.5 - (fx - 6.2) * 0.25) / 2.4) ** 2
                    if ey_d <= 0.75:
                        r, g, b = 0.82, 0.98, 1.0
                    elif ey_d <= 1.35:
                        r, g, b = 0.06, 0.15, 0.41
                    if 29 <= py <= 34 and fx <= 2.2:
                        r, g, b = r * 0.65, g * 0.65, b * 0.75
                    m_d = (fx / 6.0) ** 2 + ((py - 40.5) / 4.2) ** 2
                    if m_d <= 1.0:
                        if py == 37 and int(fx) % 2 == 0:
                            r, g, b = 0.63, 0.84, 1.0
                        else:
                            r, g, b = 0.04, 0.09, 0.29

            elif sp_type == "MEGA":
                nx = (x - 31.5) / 23.0
                ny = (py - 31.5) / 23.0
                r2 = nx * nx + ny * ny
                if r2 <= 1.0:
                    hit = True
                    rz = math.sqrt(1.0 - r2)
                    spec = math.exp(-((nx + 0.35) ** 2 + (ny + 0.35) ** 2) * 9.0)
                    sh = 0.35 + 0.65 * rz + 0.08 * dth
                    r = (0.76 + 0.24 * spec) * sh
                    g = (0.67 + 0.31 * spec) * sh
                    b = (0.45 + 0.24 * spec) * sh
                    fx = abs(x - 31.5)
                    if 24 <= py <= 30 and 3.5 <= fx <= 9.5 and (py - 24) >= (9.5 - fx) * 0.4:
                        r, g, b = 0.18, 1.0, 0.29
                    if 36 <= py <= 44 and fx <= 11.0 - abs(py - 40) * 1.2:
                        if int(fx) % 3 == 0:
                            r, g, b = 0.96, 0.94, 0.86
                        else:
                            r, g, b = 0.18, 0.10, 0.08

            elif sp_type == "HEAD":
                nx = (x - 31.5) / 23.0
                ny = (py - 32.0) / 22.0
                r2 = nx * nx + ny * ny
                dx = abs(x - 31.5)
                is_top_horn = (6 <= py < 18 and 8 <= dx <= 16 and abs(dx - (18 - py) * 0.8 - 6) < 2.5)
                is_side_horn = (20 <= py <= 28 and 21 <= dx <= 26 and abs((py - 24) + (dx - 21) * 0.5) < 2.0)
                if r2 <= 1.0 or is_top_horn or is_side_horn:
                    hit = True
                    rz = math.sqrt(max(0.05, 1.0 - min(1.0, r2)))
                    sh = 0.32 + 0.68 * rz + 0.08 * dth
                    if is_top_horn or is_side_horn:
                        r, g, b = 0.82 * sh, 0.76 * sh, 0.65 * sh
                    else:
                        sc_p = 0.88 + 0.16 * math.sin(x * 1.1) * math.cos(py * 1.1)
                        r, g, b = 0.84 * sh * sc_p, 0.13 * sh * sc_p, 0.11 * sh * sc_p
                        ex = (x - 31.5) / 6.5
                        ey = (py - 21.5) / 5.5
                        if ex * ex + ey * ey <= 1.0:
                            if ex * ex + ey * ey <= 0.18:
                                r, g, b = 0.86, 1.0, 0.71
                            elif abs(ex) < 0.22 and ey < 0.7:
                                r, g, b = 0.06, 0.24, 0.06
                            else:
                                r, g, b = 0.18, 0.96, 0.22
                        mx = dx / 15.5
                        my = (py - 39.5) / 8.5
                        if mx * mx + my * my <= 1.0:
                            tx = int(dx) % 4
                            if (py <= 35 and tx in (0, 1)) or (py >= 45 and tx in (2, 3)):
                                r, g, b = 0.92, 0.90, 0.82
                            else:
                                thr = 1.0 - (mx * mx + my * my)
                                r, g, b = 0.10 + 0.16 * thr, 0.22 + 0.43 * thr, 0.57 + 0.39 * thr

            elif sp_type == "TROO":
                if 7 <= py < 59 and 8 <= x < 56:
                    dx = x - 29.0
                    adx = abs(dx)
                    fb_d = math.hypot(x - 48.0, py - 16.0)
                    if fb_d <= 6.2:
                        n_fb = 0.6 * math.sin(x * 1.3 - py * 1.1)
                        if fb_d + n_fb <= 5.8:
                            hit = True
                            if fb_d + n_fb <= 2.4:
                                r, g, b = 1.0, 0.99, 0.69
                            elif fb_d + n_fb <= 4.3:
                                r, g, b = 1.0, 0.65, 0.10
                            else:
                                r, g, b = 0.84, 0.20, 0.05
                    if not hit:
                        in_head = (((dx / 5.8) ** 2 + ((py - 13.5) / 5.8) ** 2) <= 1.0)
                        is_spike = (
                            (7 <= py <= 11 and 3.5 <= adx <= 6.5 and abs(adx - (12 - py)) <= 1.2) or
                            (16 <= py <= 21 and 9.5 <= adx <= 13.5 and abs(adx - 8.0 - (21 - py) * 0.9) <= 1.5)
                        )
                        torso_w = 10.5 - max(0.0, (py - 22) * 0.28) + 1.2 * math.sin((py - 18) * 0.35)
                        in_torso = (18 <= py <= 38 and adx <= torso_w)
                        l_arm_cx = -10.0 - (py - 20) * 0.32
                        in_l_arm = (20 <= py <= 35 and abs(dx - l_arm_cx) <= 3.0)
                        r_arm_cy = 23.0 - (dx - 9.0) * 0.55
                        in_r_arm = (9.0 <= dx <= 18.5 and abs(py - r_arm_cy) <= 3.0)
                        leg_cx = 4.8 + 1.2 * math.sin((py - 38) * 0.25)
                        in_legs = (38 <= py <= 58 and abs(adx - leg_cx) <= 3.2 - (py - 38) * 0.04)
                        if in_head or is_spike or in_torso or in_l_arm or in_r_arm or in_legs:
                            hit = True
                            if is_spike:
                                r, g, b = 0.92, 0.89, 0.80
                            else:
                                loc_nx = ((adx - leg_cx) / 3.2) if in_legs else (((dx - l_arm_cx) / 3.0) if in_l_arm else (dx / 11.0))
                                cyl = math.sqrt(max(0.15, 1.0 - min(1.0, loc_nx * loc_nx)))
                                sh = 0.36 + 0.68 * cyl + 0.08 * dth
                                if in_torso and ((py in (24, 29, 34) and adx < 6.5) or (adx < 1.0 and 20 <= py <= 35)):
                                    sh *= 0.62
                                r, g, b = 0.61 * sh, 0.38 * sh, 0.22 * sh
                                if in_head:
                                    if py in (12, 13) and 1.5 <= adx <= 4.0:
                                        r, g, b = 1.0, 0.14, 0.08
                                    elif py == 16 and adx <= 3.8:
                                        r, g, b = (0.92, 0.88, 0.78) if (int(x) % 2 == 0) else (0.14, 0.06, 0.05)

            else:  # SKUL (Lost Soul)
                if 6 <= py < 58 and 10 <= x < 54:
                    dx = x - 31.5
                    adx = abs(dx)
                    flame_w = 18.0 - (34 - py) * 0.35 + 2.5 * math.sin(py * 0.6 + x * 0.4)
                    in_flame = (6 <= py <= 46 and adx <= flame_w)
                    in_cranium = (((x - 31.5) / 11.0) ** 2 + ((py - 29.0) / 9.5) ** 2 <= 1.0)
                    in_jaw = (37 <= py <= 48 and adx <= 7.0 - (py - 37) * 0.25)
                    in_horn = (15 <= py <= 27 and 10 <= adx <= 18 and abs(adx - 10 - (27 - py) * 0.65) <= 2.2)
                    if in_cranium or in_jaw or in_horn:
                        hit = True
                        sh = 0.55 + 0.45 * math.cos(dx * 0.12) + 0.08 * dth
                        r, g, b = (0.69 * sh, 0.59 * sh, 0.45 * sh) if in_horn else (0.88 * sh, 0.80 * sh, 0.65 * sh)
                        if 28 <= py <= 34 and 2.5 <= adx <= 7.5:
                            r, g, b = (1.0, 0.47, 0.08) if (adx < 5.5 and 29 <= py <= 33) else (0.14, 0.06, 0.04)
                        if 35 <= py <= 38 and adx <= 2.0:
                            r, g, b = 0.12, 0.06, 0.04
                        if 41 <= py <= 45 and adx <= 5.5:
                            r, g, b = (0.16, 0.08, 0.06) if (py == 43 or int(x) % 2 == 0) else (0.96, 0.92, 0.78)
                    elif in_flame:
                        hit = True
                        fy = (46.0 - py) / 40.0
                        n_f = 0.5 + 0.5 * math.sin(x * 0.8 - py * 0.5)
                        if fy < 0.45 and adx < flame_w * 0.65:
                            r, g, b = 1.0, 0.94, 0.43
                        elif fy < 0.75 + 0.15 * n_f:
                            r, g, b = 1.0, 0.53, 0.08
                        else:
                            r, g, b = 0.80, 0.16, 0.05

            if hit:
                opaque[py][x] = True
                idx = (img_y * tw + x) * 4
                px[idx] = max(0.0, min(1.0, r))
                px[idx + 1] = max(0.0, min(1.0, g))
                px[idx + 2] = max(0.0, min(1.0, b))
                px[idx + 3] = 1.0

    img = bpy.data.images.new(f"DoomSpr_{{sp_type}}", width=tw, height=th)
    img.pixels = px
    img.pack()

    mat = bpy.data.materials.new(f"DoomSprMat_{{sp_type}}")
    nt = mat.node_tree
    tex_node = nt.nodes.new('ShaderNodeTexImage')
    tex_node.image = img
    tex_node.interpolation = 'Closest'
    tex_node.extension = 'CLIP'
    nt.nodes.active = tex_node
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf:
        nt.links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])
        emis_col = bsdf.inputs.get('Emission Color') or bsdf.inputs.get('Emission')
        emis_str = bsdf.inputs.get('Emission Strength')
        if emis_col and emis_str and sp_type == "SKUL":
            nt.links.new(tex_node.outputs['Color'], emis_col)
            emis_str.default_value = 4.0

    # Build scanline-merged 2.5D cutout silhouette mesh facing -Y
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    for py in range(th):
        img_y = (th - 1) - py
        v0 = img_y / float(th)
        v1 = (img_y + 1.0) / float(th)
        x_cur = 0
        while x_cur < tw:
            if not opaque[py][x_cur]:
                x_cur += 1
                continue
            x_end = x_cur + 1
            while x_end < tw and opaque[py][x_end]:
                x_end += 1
            u0 = x_cur / float(tw)
            u1 = x_end / float(tw)
            lx0 = u0 - 0.5
            lx1 = u1 - 0.5
            vt0 = bm.verts.new((lx0, 0.0, v0))
            vt1 = bm.verts.new((lx1, 0.0, v0))
            vt2 = bm.verts.new((lx1, 0.0, v1))
            vt3 = bm.verts.new((lx0, 0.0, v1))
            face = bm.faces.new((vt0, vt1, vt2, vt3))
            for lp, uv_pt in zip(face.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_lay].uv = uv_pt
            x_cur = x_end

    tmpl_mesh = bpy.data.meshes.new(f"DoomSprMesh_{{sp_type}}")
    bm.to_mesh(tmpl_mesh)
    bm.free()
    tmpl_mesh.materials.append(mat)
    doom_sprite_cache[sp_type] = tmpl_mesh
    return tmpl_mesh

def make_dm_sprite(sp_type, sx, sy, sz=Z_FLR, scale_h=1.55, hover_amp=0.0):
    tmpl_mesh = get_doom_sprite_template(sp_type)
    idx_s = len(doom_billboards)
    sp_obj = bpy.data.objects.new(f"DoomSprite_{{sp_type}}_{{idx_s}}", tmpl_mesh)
    foreground_col.objects.link(sp_obj)
    sp_obj.location = (sx, sy, sz)
    sp_obj.scale = (scale_h, scale_h, scale_h)
    doom_billboards.append((sp_obj, sx, sy, sz, hover_amp, idx_s * 1.7))

# Populate sparse (2 per clip, ~1/4 density) 2.5D Canisters, Power-Ups & Enemies strictly to the sides (|X| >= 2.7)
side_sign = -1.0 if (clip_idx % 2 == 0) else 1.0
if doom_mode == 0:
    sp_pair = [("BAR1", 0.0, 1.35, 0.0), ("TROO", 0.0, 1.75, 0.0)] if (clip_idx % 8 < 4) else [("MEDI", 0.0, 1.05, 0.0), ("HEAD", 0.85, 1.85, 0.22)]
    make_dm_sprite(sp_pair[0][0], side_sign * 2.85, 18.5, Z_FLR + sp_pair[0][1], scale_h=sp_pair[0][2], hover_amp=sp_pair[0][3])
    make_dm_sprite(sp_pair[1][0], -side_sign * 2.95, 42.0, Z_FLR + sp_pair[1][1], scale_h=sp_pair[1][2], hover_amp=sp_pair[1][3])
elif doom_mode == 1:
    sp_pair = [("HEAD", 0.80, 1.90, 0.24), ("ARM1", 0.0, 1.25, 0.0)] if (clip_idx % 8 < 4) else [("BAR1", 0.0, 1.35, 0.0), ("SKUL", 0.95, 1.45, 0.25)]
    make_dm_sprite(sp_pair[0][0], -3.25, 20.0, Z_FLR + sp_pair[0][1], scale_h=sp_pair[0][2], hover_amp=sp_pair[0][3])
    make_dm_sprite(sp_pair[1][0], 3.25, 42.0, Z_FLR + sp_pair[1][1], scale_h=sp_pair[1][2], hover_amp=sp_pair[1][3])
elif doom_mode == 2:
    sp_pair = [("SKUL", 0.95, 1.45, 0.26), ("TROO", 0.0, 1.80, 0.0)] if (clip_idx % 8 < 4) else [("SOUL", 0.50, 1.25, 0.16), ("HEAD", 0.85, 1.90, 0.22)]
    make_dm_sprite(sp_pair[0][0], side_sign * 2.95, 19.5, Z_FLR + sp_pair[0][1], scale_h=sp_pair[0][2], hover_amp=sp_pair[0][3])
    make_dm_sprite(sp_pair[1][0], -side_sign * 3.05, 43.5, Z_FLR + sp_pair[1][1], scale_h=sp_pair[1][2], hover_amp=sp_pair[1][3])
else:
    sp_pair = [("ARM1", 0.0, 1.25, 0.0), ("MEGA", 0.50, 1.25, 0.16)] if (clip_idx % 8 < 4) else [("MEDI", 0.0, 1.05, 0.0), ("TROO", 0.0, 1.75, 0.0)]
    make_dm_sprite(sp_pair[0][0], side_sign * 2.75, 18.0, Z_FLR + sp_pair[0][1], scale_h=sp_pair[0][2], hover_amp=sp_pair[0][3])
    make_dm_sprite(sp_pair[1][0], -side_sign * 2.85, 41.5, Z_FLR + sp_pair[1][1], scale_h=sp_pair[1][2], hover_amp=sp_pair[1][3])

# First-Person Tactical Movement Animation
# Camera travels smoothly from Y = 0.0 to Y = 48.0, approaching Y = 78.0 bulkheads,
# periodically rotating smoothly up to <= 10 degrees left/right and returning to center.
travel_y = 48.0
look_dist = 30.0
max_yaw_rad = math.radians(doom_rng.uniform(7.5, 9.8))
yaw_dir = -1.0 if (clip_idx % 2 == 0) else 1.0
for f in range(1, total_f + 1):
    u_f = (f - 1) / float(max(1, total_f - 1))
    wy = u_f * travel_y
    bob_z = 0.07 * math.sin(f * 2.2)
    bob_x = 0.04 * math.cos(f * 1.1)

    # Smooth periodic left/right glance (sin^3 dwells at center, peaks at <= 10 deg, returns to center)
    yaw_wave = math.sin(u_f * 2.0 * math.pi * 2.0)
    yaw_rad = yaw_dir * max_yaw_rad * (yaw_wave * yaw_wave * yaw_wave)

    cam_x = bob_x
    cam_y = wy
    cam.location = (cam_x, cam_y, Z_FLR + 1.6 + bob_z)
    target.location = (
        cam_x + look_dist * math.sin(yaw_rad),
        cam_y + look_dist * math.cos(yaw_rad),
        Z_FLR + 1.5 + bob_z * 0.35
    )
    cam.keyframe_insert('location', frame=f)
    target.keyframe_insert('location', frame=f)

    for l_obj, l_light, l_idx, base_sc, base_en in flicker_lights:
        flk = math.sin(f * 2.4 + l_idx * 4.1)
        if "Flame" in l_obj.name:
            l_obj.scale = (base_sc[0] * (0.90 + 0.16 * flk), base_sc[1] * (0.90 - 0.14 * flk), base_sc[2] * (0.85 + 0.35 * abs(flk)))
            if l_light:
                l_light.energy = base_en * (0.85 + 0.30 * flk)
        else:
            scale_z = base_sc[2] if flk > -0.20 else 0.001
            l_obj.scale = (base_sc[0], base_sc[1], scale_z)
            if l_light:
                l_light.energy = base_en if flk > -0.20 else 0.0
        l_obj.keyframe_insert('scale', frame=f)
        if l_light:
            l_light.keyframe_insert('energy', frame=f)

    for sp_obj, sp_x, sp_y, sp_z, h_amp, sp_phase in doom_billboards:
        rot_z = math.atan2(cam_x - sp_x, sp_y - cam_y)
        sp_obj.rotation_euler = (0.0, 0.0, rot_z)
        sp_obj.keyframe_insert('rotation_euler', frame=f)
        if h_amp > 0.0:
            sp_obj.location = (sp_x, sp_y, sp_z + h_amp * math.sin(f * 0.24 + sp_phase))
            sp_obj.keyframe_insert('location', frame=f)

{wf_code}
'''
