#!/usr/bin/env python3
"""
Glider Recon Theme (Tactical Vector Recon Flyover — Blender EEVEE):
Original non-real-world retro hidden-line phosphor vector megastructures with deep audio/MIDI integration.
Features:
  - 5 distinct procedural tactical sector archetypes per cut:
      0: RING CITADEL  — Concentric terraced ring city & spoke bridges around a deep reactor crater
      1: HYDRO CANYON  — Winding terraced gorge, monumental stepped dam, radar dishes & truss bridges
      2: ZIGGURAT GRID — Giant multi-tier brutalist pyramids, geodesic radar domes & elevated skyways
      3: SEA FORT RIG  — Offshore multi-deck wireframe sea-fortresses on ocean contour grid & cranes
      4: TRENCH RUN    — Fortified bunker canyon with tilted dish masts & fly-through waypoint gates
  - 4 rotating vintage CRT phosphor palettes (Emerald, Tactical Amber, Arctic Cyan, Thermal Red-Orange)
  - 5 diegetic 3D music visualizations built directly into the vector world:
      1. Radar Sweep Spectrum Extruder: Sweeping scan plane + 16 vector spire columns bouncing to real FFT
      2. Audio-Sculpted Contour Ridges: Flanking 3D terrain/sea contour lines rippling live with waveform
      3. MIDI Target-Lock Pings: 3D wireframe diamond brackets + skyward ping beams snapping on MIDI hits
      4. Acoustic Shockwave Rings: Concentric wireframe broadcast rings expanding from masts on kicks/snares
      5. Live 3D Vector Visor HUD: Camera-parented 14-segment header, 16-bar crosshair FFT spectrum,
         live 16-node 3D oscilloscope trace, active MIDI section cue, and real track BPM readout
"""


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    is_draft = bool(ctx.get("is_draft", False))
    samples = 2 if is_draft else 8
    header = (
        f"gr_is_draft = {repr(is_draft)}\n"
        f"gr_samples = {samples}\n"
        f"gr_midi = {repr(ctx.get('midi_notes'))} or []\n"
        f"gr_meta = {repr(ctx.get('scene_meta'))} or {{}}\n"
        f"gr_audio = {repr(ctx.get('audio_features'))} or {{}}\n"
    )

    body = r'''
# =========================================================================
# GLIDER RECON — MULTI-SECTOR VECTOR FLYOVER & DIEGETIC AUDIO HUD (EEVEE)
# =========================================================================
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene, 'eevee'):
    if hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = gr_samples
    if hasattr(scene.eevee, 'use_raytracing'):
        scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, 'use_shadows'):
        scene.eevee.use_shadows = False

try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
scene.view_settings.exposure = 0.03

gr_rng = random.Random(c_seed * 317 + 73)
gr_sector = (clip_idx + master_seed) % 5
gr_pal_idx = (clip_idx * 3 + master_seed) % 4
gr_fps = float(max(1, scene.render.fps))
gr_dur = max(0.5, float(total_f) / gr_fps)

# 4 Rotating Phosphor Palettes: (bg, primary_wire, scan_bright, alert_ping, hud_col)
gr_palettes = [
    ((0.002, 0.011, 0.005), (0.10, 1.00, 0.34), (0.55, 1.00, 0.72), (1.00, 0.14, 0.08), (0.24, 0.86, 1.00)),
    ((0.012, 0.006, 0.001), (1.00, 0.62, 0.06), (1.00, 0.88, 0.45), (1.00, 0.16, 0.12), (0.20, 0.92, 1.00)),
    ((0.002, 0.008, 0.014), (0.08, 0.88, 1.00), (0.65, 0.98, 1.00), (1.00, 0.58, 0.06), (1.00, 0.72, 0.12)),
    ((0.012, 0.003, 0.003), (1.00, 0.28, 0.08), (1.00, 0.72, 0.35), (0.15, 1.00, 0.55), (0.28, 1.00, 0.72)),
]
gr_bg, gr_c_wire, gr_c_scan, gr_c_ping, gr_c_hud = gr_palettes[gr_pal_idx]

gr_world = bpy.data.worlds.new("GliderReconWorld")
scene.world = gr_world
if not getattr(gr_world, 'node_tree', None):
    gr_world.use_nodes = True
if gr_world.node_tree and gr_world.node_tree.nodes.get("Background"):
    gr_world.node_tree.nodes["Background"].inputs["Color"].default_value = (*gr_bg, 1.0)
    gr_world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

def gr_emissive(name, color, strength=4.2):
    mat = bpy.data.materials.new(name)
    if not getattr(mat, 'node_tree', None):
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (color[0], color[1], color[2], 1.0)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    return mat, em

def gr_matte_black(name):
    mat = bpy.data.materials.new(name)
    if not getattr(mat, 'node_tree', None):
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (gr_bg[0] * 0.8, gr_bg[1] * 0.8, gr_bg[2] * 0.8, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 1.0
    return mat

def gr_link(name, bm, mat):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_foreground(obj)
    obj.data.materials.append(mat)
    return obj

mat_black = gr_matte_black("GR_MatteBlack")
mat_wire, em_wire = gr_emissive("GR_WireMain", gr_c_wire, strength=4.2)
mat_wire_dim, _ = gr_emissive("GR_WireDim", (gr_c_wire[0] * 0.5, gr_c_wire[1] * 0.5, gr_c_wire[2] * 0.5), strength=2.2)
mat_scan, em_scan = gr_emissive("GR_RadarScan", gr_c_scan, strength=8.5)
mat_hud, em_hud = gr_emissive("GR_HUDVisor", gr_c_hud, strength=4.8)
mat_hud_eq, _ = gr_emissive("GR_HUDEq", gr_c_scan, strength=5.4)

# Extract real audio steps (10 Hz) or synthesize clean rhythmic fallback
gr_steps = gr_audio.get("steps") or []
gr_hz = float(gr_audio.get("hz", 10.0) or 10.0)

def gr_sample_audio(t_sec):
    if gr_steps:
        idx = max(0, min(len(gr_steps) - 1, int(t_sec * gr_hz)))
        return gr_steps[idx][0], gr_steps[idx][1]
    w64 = [0.65 * math.sin(t_sec * 9.0 + j * 0.32) * math.cos(j * 0.11 - t_sec * 4.0) for j in range(64)]
    b16 = [0.20 + 0.78 * abs(math.sin(t_sec * (3.2 + b * 0.45) + b * 0.7)) for b in range(16)]
    return w64, b16

# Collect combined beat/MIDI transient timestamps for shockwave rings & target-lock pings
gr_transients = sorted(set(
    list(gr_meta.get("kicks") or []) +
    list(gr_meta.get("beat_hits") or []) +
    [round(float(ev[0]), 3) for ev in gr_midi if len(ev) > 3 and float(ev[3]) >= 0.65]
))
if not gr_transients:
    bpm_f = float(gr_meta.get("bpm", 172.0) or 172.0)
    beat_dt = 60.0 / max(80.0, bpm_f)
    t_cur = 0.0
    while t_cur < gr_dur:
        gr_transients.append(round(t_cur, 3))
        t_cur += beat_dt * 2.0

# Geometry builders for crisp hidden-line solid cores + wireframe cages
bm_cores = bmesh.new()
bm_wires = bmesh.new()
bm_accents = bmesh.new()
landmarks = []  # (x, y, z_top) for MIDI target locks & broadcast shockwaves

def gr_add_ribbon(bm, p0, p1, width=0.28, z0=None, z1=None):
    x0, y0 = p0[0], p0[1]
    x1, y1 = p1[0], p1[1]
    za = p0[2] if (len(p0) > 2 and z0 is None) else (z0 if z0 is not None else 0.06)
    zb = p1[2] if (len(p1) > 2 and z1 is None) else (z1 if z1 is not None else za)
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    if ln < 1e-5:
        return
    px, py = -dy / ln * (width * 0.5), dx / ln * (width * 0.5)
    bm.faces.new((
        bm.verts.new((x0 - px, y0 - py, za)),
        bm.verts.new((x0 + px, y0 + py, za)),
        bm.verts.new((x1 + px, y1 + py, zb)),
        bm.verts.new((x1 - px, y1 - py, zb)),
    ))

def gr_add_box(cx, cy, z_base, w, d, h, wt=0.085):
    iw, idp, ih = max(0.2, w - wt * 1.4), max(0.2, d - wt * 1.4), max(0.2, h - wt * 0.7)
    bmesh.ops.create_cube(
        bm_cores, size=1.0,
        matrix=mathutils.Matrix.Translation((cx, cy, z_base + ih * 0.5)) @ mathutils.Matrix.Diagonal((iw, idp, ih, 1.0))
    )
    hw, hd = w * 0.5, d * 0.5
    for sx in (-hw, hw):
        for sy in (-hd, hd):
            bmesh.ops.create_cube(
                bm_wires, size=1.0,
                matrix=mathutils.Matrix.Translation((cx + sx, cy + sy, z_base + h * 0.5)) @ mathutils.Matrix.Diagonal((wt, wt, h, 1.0))
            )
    for sy in (-hd, hd):
        bmesh.ops.create_cube(
            bm_wires, size=1.0,
            matrix=mathutils.Matrix.Translation((cx, cy + sy, z_base + h)) @ mathutils.Matrix.Diagonal((w + wt, wt, wt, 1.0))
        )
    for sx in (-hw, hw):
        bmesh.ops.create_cube(
            bm_wires, size=1.0,
            matrix=mathutils.Matrix.Translation((cx + sx, cy, z_base + h)) @ mathutils.Matrix.Diagonal((wt, d + wt, wt, 1.0))
        )

def gr_add_dome(cx, cy, z_base, radius, wt=0.075):
    bmesh.ops.create_icosphere(
        bm_cores, subdivisions=2, radius=radius * 0.94,
        matrix=mathutils.Matrix.Translation((cx, cy, z_base)) @ mathutils.Matrix.Diagonal((1.0, 1.0, 0.65, 1.0))
    )
    # Concentric latitude & longitude wireframe ribs
    for ring_i in range(1, 4):
        el = (ring_i / 4.0) * (math.pi * 0.5)
        rr = radius * math.cos(el)
        zz = z_base + radius * 0.68 * math.sin(el)
        segs = 14
        for s_i in range(segs):
            a0 = (s_i / float(segs)) * math.tau
            a1 = ((s_i + 1) / float(segs)) * math.tau
            gr_add_ribbon(bm_wires, (cx + rr * math.cos(a0), cy + rr * math.sin(a0), zz), (cx + rr * math.cos(a1), cy + rr * math.sin(a1), zz), width=wt)

# =========================================================================
# BUILD 1 OF 5 NON-REAL-WORLD PROCEDURAL VECTOR SECTORS
# =========================================================================
sector_titles = ["RING CITADEL", "HYDRO CANYON", "ZIGGURAT GRID", "SEA FORT RIG", "TRENCH RUN"]
hud_sector_title = sector_titles[gr_sector]

if gr_sector == 0:
    # SECTOR 0: RING CITADEL — Concentric terraced ring city around central reactor crater
    cy_center = 26.0
    for r_ring, n_bldg, h_min, h_max in [(12.5, 16, 4.5, 9.5), (21.5, 26, 3.0, 8.0), (31.0, 34, 2.0, 6.0)]:
        # Ring perimeter road
        for s_i in range(40):
            a0 = (s_i / 40.0) * math.tau
            a1 = ((s_i + 1) / 40.0) * math.tau
            gr_add_ribbon(bm_accents, (r_ring * math.cos(a0), cy_center + r_ring * math.sin(a0), 0.08),
                          (r_ring * math.cos(a1), cy_center + r_ring * math.sin(a1), 0.08), width=0.26)
        step_mod = 2 if gr_is_draft else 1
        for bi in range(0, n_bldg, step_mod):
            ang = (bi / float(n_bldg)) * math.tau + gr_rng.uniform(-0.04, 0.04)
            # Leave spoke bridge channels open at 4 cardinal angles
            if any(abs((ang % (math.pi * 0.5)) - d) < 0.14 for d in (0.0, math.pi * 0.5)):
                continue
            bx = r_ring * math.cos(ang)
            by = cy_center + r_ring * math.sin(ang)
            bh = gr_rng.uniform(h_min, h_max)
            bw = gr_rng.uniform(1.8, 3.1)
            gr_add_box(bx, by, 0.0, bw, bw, bh, wt=0.09)
            if bh > 7.5 and len(landmarks) < 8:
                landmarks.append((bx, by, bh))
    # 4 Radial spoke bridges into central reactor core
    for k in range(4):
        ang = k * (math.pi * 0.5)
        gr_add_ribbon(bm_wires, (4.5 * math.cos(ang), cy_center + 4.5 * math.sin(ang), 2.8),
                      (34.0 * math.cos(ang), cy_center + 34.0 * math.sin(ang), 2.8), width=0.45)
    # Central reactor spire + dome
    gr_add_dome(0.0, cy_center, 0.0, 5.2, wt=0.11)
    gr_add_box(0.0, cy_center, 3.2, 2.2, 2.2, 9.5, wt=0.12)
    landmarks.insert(0, (0.0, cy_center, 12.8))

elif gr_sector == 1:
    # SECTOR 1: HYDRO CANYON — Winding terraced gorge + monumental stepped dam + truss bridges
    def canyon_cx(y):
        return 6.5 * math.sin(y * 0.055)
    y_step = 4 if gr_is_draft else 3
    for gy in range(-26, 86, y_step):
        cx_r = canyon_cx(float(gy))
        # River shoreline ribbons
        gr_add_ribbon(bm_accents, (cx_r - 5.5, gy, 0.08), (canyon_cx(gy + y_step) - 5.5, gy + y_step, 0.08), width=0.30)
        gr_add_ribbon(bm_accents, (cx_r + 5.5, gy, 0.08), (canyon_cx(gy + y_step) + 5.5, gy + y_step, 0.08), width=0.30)
        # Stepped canyon cliff terraces on both sides
        for side in (-1, 1):
            for tier in range(3):
                tx = cx_r + side * (8.5 + tier * 5.2)
                th = 3.2 + tier * 3.8 + gr_rng.uniform(0.0, 2.2)
                gr_add_box(tx, float(gy), 0.0, 4.6, float(y_step) * 0.92, th, wt=0.085)
                if tier == 2 and gy % 12 == 0:
                    gr_add_dome(tx, float(gy), th, 1.8, wt=0.08)
                    landmarks.append((tx, float(gy), th + 1.4))
    # Monumental stepped hydroelectric dam spanning canyon at y = 58
    cx_dam = canyon_cx(58.0)
    for dt in range(4):
        gr_add_box(cx_dam, 58.0 + dt * 1.8, 0.0, 22.0 - dt * 2.0, 2.2, 4.5 + dt * 3.2, wt=0.12)
    landmarks.insert(0, (cx_dam, 62.0, 17.5))
    # Criss-crossing canyon truss bridges
    for by_b in (4.0, 30.0):
        cxb = canyon_cx(by_b)
        gr_add_ribbon(bm_wires, (cxb - 12.0, by_b - 0.8, 6.2), (cxb + 12.0, by_b - 0.8, 6.2), width=0.25)
        gr_add_ribbon(bm_wires, (cxb - 12.0, by_b + 0.8, 6.2), (cxb + 12.0, by_b + 0.8, 6.2), width=0.25)

elif gr_sector == 2:
    # SECTOR 2: ZIGGURAT GRID — Stepped brutalist pyramids, geodesic radar domes & skyways
    pts_grid = [(-14.0, -4.0), (14.0, -2.0), (0.0, 18.0), (-16.0, 38.0), (16.0, 40.0), (0.0, 62.0)]
    for idx_z, (zx, zy) in enumerate(pts_grid):
        if idx_z % 3 == 1:
            gr_add_dome(zx, zy, 0.0, 6.8, wt=0.10)
            gr_add_box(zx, zy, 4.4, 1.4, 1.4, 5.5, wt=0.09)
            landmarks.append((zx, zy, 10.0))
        else:
            tiers = 4 if gr_is_draft else 5
            cur_z = 0.0
            for ti in range(tiers):
                sz = 12.5 - ti * 2.2
                th = 2.6
                gr_add_box(zx, zy, cur_z, sz, sz, th, wt=0.10)
                cur_z += th
            landmarks.append((zx, zy, cur_z + 0.5))
    # Elevated skybridges linking ziggurats + surrounding low bunker grid
    for (ax, ay), (bx, by) in [(pts_grid[0], pts_grid[2]), (pts_grid[1], pts_grid[2]), (pts_grid[2], pts_grid[5]), (pts_grid[3], pts_grid[5]), (pts_grid[4], pts_grid[5])]:
        gr_add_ribbon(bm_wires, (ax, ay, 4.8), (bx, by, 4.8), width=0.42)
    step_g = 6 if gr_is_draft else 4
    for gx in range(-28, 30, step_g):
        for gy in range(-24, 78, step_g):
            if any(math.hypot(gx - px, gy - py) < 9.5 for px, py in pts_grid):
                continue
            if gr_rng.random() < 0.55:
                gr_add_box(float(gx), float(gy), 0.0, 2.4, 2.4, gr_rng.uniform(1.0, 3.0), wt=0.07)

elif gr_sector == 3:
    # SECTOR 3: SEA FORT RIG — Offshore multi-deck wireframe sea-fortresses, cranes & ocean grid
    rigs = [(-11.0, -6.0, 9.0), (12.0, 8.0, 10.5), (-9.5, 28.0, 11.5), (11.5, 46.0, 9.5), (0.0, 64.0, 13.5)]
    for rx, ry, deck_z in rigs:
        # 4 ocean support legs
        for lx in (-3.8, 3.8):
            for ly in (-3.8, 3.8):
                gr_add_box(rx + lx, ry + ly, 0.0, 0.9, 0.9, deck_z, wt=0.08)
        # Double platform deck + superstructure tower + crane boom
        gr_add_box(rx, ry, deck_z, 10.5, 10.5, 1.8, wt=0.10)
        gr_add_box(rx - 1.8, ry + 1.5, deck_z + 1.8, 3.6, 3.6, 5.2, wt=0.09)
        gr_add_dome(rx + 2.4, ry - 2.0, deck_z + 1.8, 2.1, wt=0.08)
        gr_add_ribbon(bm_wires, (rx + 2.5, ry + 2.5, deck_z + 2.2), (rx + 8.5, ry + 6.5, deck_z + 7.5), width=0.24)
        landmarks.append((rx - 1.8, ry + 1.5, deck_z + 7.2))
    # Inter-rig catwalk pipelines
    for i in range(len(rigs) - 1):
        gr_add_ribbon(bm_accents, (rigs[i][0], rigs[i][1], 4.2), (rigs[i + 1][0], rigs[i + 1][1], 4.2), width=0.35)

else:
    # SECTOR 4: TRENCH RUN — Fortified bunker canyon with fly-through waypoint gates
    t_step = 4 if gr_is_draft else 3
    for gy in range(-28, 92, t_step):
        # Trench floor guide rails
        gr_add_ribbon(bm_accents, (-4.8, gy, 0.08), (-4.8, gy + t_step, 0.08), width=0.22)
        gr_add_ribbon(bm_accents, (4.8, gy, 0.08), (4.8, gy + t_step, 0.08), width=0.22)
        for side in (-1, 1):
            wh = 7.5 + 3.5 * abs(math.sin(gy * 0.11 + side))
            gr_add_box(side * 8.2, float(gy), 0.0, 5.2, float(t_step) * 0.92, wh, wt=0.09)
            gr_add_box(side * 15.0, float(gy), 0.0, 6.8, float(t_step) * 0.92, wh + 4.2, wt=0.08)
            if gy % 15 == 0:
                gr_add_dome(side * 8.2, float(gy), wh, 1.9, wt=0.08)
                landmarks.append((side * 8.2, float(gy), wh + 1.5))
        # Fly-through overhead waypoint portal frames
        if gy in (-4, 20, 44, 68):
            gr_add_box(0.0, float(gy), 9.2, 13.5, 0.8, 0.9, wt=0.10)

gr_link("GR_SectorCores", bm_cores, mat_black)
gr_link("GR_SectorWires", bm_wires, mat_wire)
gr_link("GR_SectorAccents", bm_accents, mat_wire_dim)

bm_gnd = bmesh.new()
bmesh.ops.create_grid(bm_gnd, x_segments=1, y_segments=1, size=180.0, matrix=mathutils.Matrix.Translation((0.0, 26.0, -0.05)))
gr_link("GR_GroundPlane", bm_gnd, mat_black)

# =========================================================================
# DIEGETIC MUSIC INTEGRATION IN THE 3D VECTOR WORLD
# =========================================================================
# 1. Sweeping Radar Scan Plane + 16 Live FFT Spectrum Extruder Spires across the horizon/grid
bm_scan = bmesh.new()
gr_add_ribbon(bm_scan, (-36.0, 0.0, 0.35), (36.0, 0.0, 0.35), width=0.65)
scan_obj = gr_link("GR_RadarScanLine", bm_scan, mat_scan)

fft_spires = []
for bi in range(16):
    sx = -26.0 + bi * (52.0 / 15.0)
    sy = 34.0 + 8.0 * math.sin(bi * 0.45)
    mat_sp, em_sp = gr_emissive(f"GR_FFTSpireMat_{bi}", gr_c_scan, strength=5.0)
    bm_sp = bmesh.new()
    # Wireframe prism spire anchored at z = 0..1
    for ox in (-0.42, 0.42):
        for oy in (-0.42, 0.42):
            bmesh.ops.create_cube(bm_sp, size=1.0, matrix=mathutils.Matrix.Translation((ox, oy, 0.5)) @ mathutils.Matrix.Diagonal((0.09, 0.09, 1.0, 1.0)))
    bmesh.ops.create_cube(bm_sp, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 0.0, 1.0)) @ mathutils.Matrix.Diagonal((0.92, 0.92, 0.09, 1.0)))
    sp_obj = gr_link(f"GR_FFTSpire_{bi}", bm_sp, mat_sp)
    sp_obj.location = (sx, sy, 0.1)
    fft_spires.append((sp_obj, em_sp, bi, sy))

# 2. Audio-Sculpted Flanking Waveform Contour Ribbons (3D Bevel Curves rippling with real waveform!)
wave_curves = []
for side in (-1, 1):
    for r_i in range(2):
        c_data = bpy.data.curves.new(f"GR_WaveRidge_{side}_{r_i}", type='CURVE')
        c_data.dimensions = '3D'
        c_data.bevel_depth = 0.085
        c_data.bevel_resolution = 2
        spl = c_data.splines.new('POLY')
        n_pts = 32
        spl.points.add(n_pts - 1)
        wx = side * (29.0 + r_i * 6.5)
        for k in range(n_pts):
            wy = -26.0 + k * (112.0 / (n_pts - 1))
            spl.points[k].co = (wx, wy, 0.25, 1.0)
        c_obj = bpy.data.objects.new(f"GR_WaveRidge_{side}_{r_i}", c_data)
        link_to_foreground(c_obj)
        c_obj.data.materials.append(mat_wire if r_i == 0 else mat_wire_dim)
        wave_curves.append((spl, wx, r_i))

# 3. MIDI Target-Lock Diamond Brackets + Vertical Vector Ping Beams on Landmarks
if not landmarks:
    landmarks = [(-8.0, 10.0, 8.0), (8.0, 24.0, 9.0), (-6.0, 42.0, 10.0), (7.0, 56.0, 8.5)]
ping_targets = []
for pi in range(min(6, len(landmarks))):
    lx, ly, lz = landmarks[pi]
    mat_pt, em_pt = gr_emissive(f"GR_TargetPingMat_{pi}", gr_c_ping, strength=1.0)
    bm_pt = bmesh.new()
    # 3D Wireframe Diamond Target Reticle + Skyward Ping Laser
    rad_d = 1.9
    d_pts = [(rad_d, 0, 0), (0, rad_d, 0), (-rad_d, 0, 0), (0, -rad_d, 0)]
    for k in range(4):
        gr_add_ribbon(bm_pt, (*d_pts[k][:2], 0.0), (*d_pts[(k + 1) % 4][:2], 0.0), width=0.14)
    bmesh.ops.create_cube(bm_pt, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 0.0, 9.0)) @ mathutils.Matrix.Diagonal((0.10, 0.10, 18.0, 1.0)))
    pt_obj = gr_link(f"GR_TargetPing_{pi}", bm_pt, mat_pt)
    pt_obj.location = (lx, ly, lz + 0.8)
    ping_targets.append((pt_obj, em_pt, pi))

# 4. Acoustic Broadcast Shockwave Rings expanding from Primary Landmark on Kicks/Snares
shock_rings = []
origin_lm = landmarks[0]
for ri in range(3):
    mat_sr, em_sr = gr_emissive(f"GR_ShockRingMat_{ri}", gr_c_scan, strength=6.0)
    bm_sr = bmesh.new()
    segs = 28
    for s_i in range(segs):
        a0 = (s_i / float(segs)) * math.tau
        a1 = ((s_i + 1) / float(segs)) * math.tau
        gr_add_ribbon(bm_sr, (math.cos(a0), math.sin(a0), 0.0), (math.sin(a1) * 0.0 + math.cos(a1), math.sin(a1), 0.0), width=0.10)
    sr_obj = gr_link(f"GR_ShockRing_{ri}", bm_sr, mat_sr)
    sr_obj.location = (origin_lm[0], origin_lm[1], origin_lm[2] + 0.4)
    shock_rings.append((sr_obj, em_sr, ri))

# =========================================================================
# 5. UPGRADED CAMERA-PARENTED 3D VECTOR VISOR HUD (SPECTRUM + SCOPE + BPM)
# =========================================================================
hud_root = bpy.data.objects.new("GR_HudRoot", None)
link_to_foreground(hud_root)
hud_root.parent = cam_lens
hud_root.location = (0.0, 0.0, -1.5)

_SEGS = {
    'a': ((0.12, 0.94), (0.88, 0.94)),
    'b': ((0.90, 0.90), (0.84, 0.52)),
    'c': ((0.82, 0.48), (0.76, 0.08)),
    'd': ((0.08, 0.06), (0.74, 0.06)),
    'e': ((0.16, 0.48), (0.10, 0.08)),
    'f': ((0.22, 0.90), (0.16, 0.52)),
    'g': ((0.18, 0.50), (0.80, 0.50)),
}
_GLYPHS_7 = {
    '0': ['a', 'b', 'c', 'd', 'e', 'f'], '1': ['b', 'c'], '2': ['a', 'b', 'g', 'e', 'd'],
    '3': ['a', 'b', 'g', 'c', 'd'], '4': ['f', 'g', 'b', 'c'], '5': ['a', 'f', 'g', 'c', 'd'],
    '6': ['a', 'f', 'g', 'e', 'c', 'd'], '7': ['a', 'b', 'c'], '8': ['a', 'b', 'c', 'd', 'e', 'f', 'g'],
    '9': ['a', 'b', 'c', 'd', 'f', 'g'], 'A': ['a', 'b', 'c', 'e', 'f', 'g'], 'B': ['a', 'b', 'c', 'd', 'e', 'f', 'g'],
    'C': ['a', 'f', 'e', 'd'], 'E': ['a', 'f', 'g', 'e', 'd'], 'F': ['a', 'f', 'g', 'e'],
    'G': ['a', 'f', 'e', 'd', 'c', 'g'], 'H': ['f', 'e', 'g', 'b', 'c'], 'I': ['b', 'c'],
    'J': ['b', 'c', 'd', 'e'], 'L': ['f', 'e', 'd'], 'O': ['a', 'b', 'c', 'd', 'e', 'f'],
    'P': ['a', 'b', 'f', 'e', 'g'], 'S': ['a', 'f', 'g', 'c', 'd'], 'U': ['f', 'e', 'd', 'c', 'b'],
}
_CUSTOM_CH = {
    'D': [((0.14, 0.06), (0.22, 0.94)), ((0.22, 0.94), (0.76, 0.88)), ((0.76, 0.88), (0.86, 0.50)), ((0.86, 0.50), (0.72, 0.12)), ((0.72, 0.12), (0.14, 0.06))],
    'K': [((0.14, 0.06), (0.22, 0.94)), ((0.84, 0.92), (0.24, 0.50)), ((0.24, 0.50), (0.82, 0.06))],
    'M': [((0.08, 0.06), (0.18, 0.94)), ((0.18, 0.94), (0.50, 0.48)), ((0.50, 0.48), (0.84, 0.94)), ((0.84, 0.94), (0.90, 0.06))],
    'N': [((0.08, 0.06), (0.20, 0.94)), ((0.20, 0.94), (0.78, 0.06)), ((0.78, 0.06), (0.90, 0.94))],
    'Q': [((0.18, 0.94), (0.82, 0.94)), ((0.82, 0.94), (0.76, 0.06)), ((0.76, 0.06), (0.12, 0.06)), ((0.12, 0.06), (0.18, 0.94)), ((0.52, 0.32), (0.88, 0.02))],
    'R': [((0.08, 0.06), (0.20, 0.94)), ((0.20, 0.94), (0.84, 0.94)), ((0.84, 0.94), (0.78, 0.50)), ((0.78, 0.50), (0.16, 0.50)), ((0.46, 0.50), (0.78, 0.06))],
    'T': [((0.12, 0.94), (0.94, 0.94)), ((0.53, 0.94), (0.42, 0.06))],
    'V': [((0.16, 0.94), (0.46, 0.06)), ((0.46, 0.06), (0.88, 0.94))],
    'W': [((0.10, 0.94), (0.22, 0.06)), ((0.22, 0.06), (0.50, 0.48)), ((0.50, 0.48), (0.74, 0.06)), ((0.74, 0.06), (0.90, 0.94))],
    'X': [((0.14, 0.94), (0.82, 0.06)), ((0.86, 0.94), (0.12, 0.06))],
    'Y': [((0.16, 0.94), (0.50, 0.50)), ((0.88, 0.94), (0.50, 0.50)), ((0.50, 0.50), (0.44, 0.06))],
    'Z': [((0.16, 0.94), (0.88, 0.94)), ((0.88, 0.94), (0.12, 0.06)), ((0.12, 0.06), (0.84, 0.06))],
    '-': [((0.20, 0.50), (0.80, 0.50))],
    '.': [((0.40, 0.10), (0.52, 0.10))],
}

def gr_hud_stroke(bm, p0, p1, thick=0.008):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    if ln < 1e-6:
        return
    px, py = -dy / ln * (thick * 0.5), dx / ln * (thick * 0.5)
    bm.faces.new((
        bm.verts.new((p0[0] - px, p0[1] - py, 0.0)),
        bm.verts.new((p0[0] + px, p0[1] + py, 0.0)),
        bm.verts.new((p1[0] + px, p1[1] + py, 0.0)),
        bm.verts.new((p1[0] - px, p1[1] - py, 0.0)),
    ))

def gr_hud_text(bm, text, x0, y0, cw, ch, gap, thick=0.0085):
    x = x0
    clean = "".join(c if (c.isalnum() or c in " -.") else " " for c in text.upper())
    for ch_c in clean:
        if ch_c == ' ':
            x += cw * 0.62
            continue
        strokes = _CUSTOM_CH.get(ch_c)
        if strokes is None and ch_c in _GLYPHS_7:
            strokes = [_SEGS[s] for s in _GLYPHS_7[ch_c]]
        if strokes:
            for (ax, ay), (bx, by) in strokes:
                gr_hud_stroke(bm, (x + ax * cw, y0 + ay * ch), (x + bx * cw, y0 + by * ch), thick=thick)
        x += cw + gap

bm_hud_txt = bmesh.new()
cw_t, ch_t, gap_t = 0.046, 0.074, 0.014
tw_t = len(hud_sector_title) * (cw_t + gap_t) - gap_t
gr_hud_text(bm_hud_txt, hud_sector_title, -tw_t * 0.5, 0.40, cw_t, ch_t, gap_t, thick=0.0085)

sec_raw = str(gr_meta.get("section_label") or "ACTIVE").upper()[:10]
bpm_int = int(round(float(gr_meta.get("bpm", 172.0) or 172.0)))
gr_hud_text(bm_hud_txt, f"SEC {sec_raw}", -0.68, -0.47, 0.038, 0.062, 0.011, thick=0.0072)
gr_hud_text(bm_hud_txt, f"BPM {bpm_int}", 0.24, -0.47, 0.038, 0.062, 0.011, thick=0.0072)
hud_txt_obj = gr_link("GR_HudText", bm_hud_txt, mat_hud)
hud_txt_obj.parent = hud_root

# Banking Center Reticle + 16 Live Crosshair FFT Bars + Live 24-Point Oscilloscope Curve
hud_ret_root = bpy.data.objects.new("GR_HudReticleRoot", None)
link_to_foreground(hud_ret_root)
hud_ret_root.parent = hud_root

bm_ret = bmesh.new()
for ix in range(-12, 13):
    if ix == 0:
        continue
    xa = ix * 0.042
    gr_hud_stroke(bm_ret, (xa - 0.011, 0.0), (xa + 0.011, 0.0), thick=0.004)
for ex in (-0.54, 0.54):
    gr_hud_stroke(bm_ret, (ex, -0.09), (ex, 0.09), thick=0.004)
gr_hud_stroke(bm_ret, (0.0, -0.24), (0.0, 0.24), thick=0.004)
for dy_r in (-0.20, -0.12, 0.12, 0.20):
    gr_hud_stroke(bm_ret, (-0.045, dy_r), (0.045, dy_r), thick=0.004)
ret_obj = gr_link("GR_HudReticle", bm_ret, mat_hud)
ret_obj.parent = hud_ret_root

hud_eq_bars = []
for bi in range(16):
    bx = -0.34 + bi * (0.68 / 15.0)
    bm_hb = bmesh.new()
    bmesh.ops.create_cube(bm_hb, size=1.0, matrix=mathutils.Matrix.Translation((0.0, 0.5, 0.0)) @ mathutils.Matrix.Diagonal((0.024, 1.0, 0.002, 1.0)))
    hb_obj = gr_link(f"GR_HudEqBar_{bi}", bm_hb, mat_hud_eq)
    hb_obj.parent = hud_ret_root
    hb_obj.location = (bx, 0.012, 0.0)
    hud_eq_bars.append((hb_obj, bi))

scope_curve = bpy.data.curves.new("GR_HudScope", type='CURVE')
scope_curve.dimensions = '3D'
scope_curve.bevel_depth = 0.0032
scope_spl = scope_curve.splines.new('POLY')
n_scope = 24
scope_spl.points.add(n_scope - 1)
for k in range(n_scope):
    sx = -0.28 + k * (0.56 / (n_scope - 1))
    scope_spl.points[k].co = (sx, -0.31, 0.0, 1.0)
scope_obj = bpy.data.objects.new("GR_HudScope", scope_curve)
link_to_foreground(scope_obj)
scope_obj.data.materials.append(mat_hud_eq)
scope_obj.parent = hud_root

cam_data.lens = 26.0
cam_data.clip_start = 0.05
cam_data.clip_end = 550.0

# =========================================================================
# ANIMATE SECTOR FLIGHT PATHS + ALL 5 DIEGETIC AUDIO VISUALIZATIONS
# =========================================================================
kf_step = 2 if total_f > 90 else 1
for f in range(1, total_f + 1):
    u_t = (f - 1) / float(max(1, total_f - 1))
    t_sec = (f - 1) / gr_fps

    if gr_sector == 0:
        # Sweeping orbital dive around Ring Citadel toward central reactor core
        ang = -1.35 + 1.85 * u_t
        rad = 38.0 - 14.0 * u_t
        cam_pos = mathutils.Vector((rad * math.sin(ang), 26.0 - rad * math.cos(ang), 22.0 - 9.0 * u_t))
        cam_tgt = mathutils.Vector((0.0, 26.0, 4.5 - 1.5 * u_t))
        bank_deg = -14.0 * math.cos(u_t * math.pi)
    elif gr_sector == 1:
        # Winding Hydro Canyon skim diving under truss bridges toward stepped dam
        cy_c = -24.0 + 72.0 * u_t
        cx_c = 6.5 * math.sin(cy_c * 0.055)
        cx_n = 6.5 * math.sin((cy_c + 18.0) * 0.055)
        cam_pos = mathutils.Vector((cx_c, cy_c, 5.2 + 2.2 * math.cos(u_t * math.pi * 2.0)))
        cam_tgt = mathutils.Vector((cx_n, cy_c + 22.0, 4.8))
        bank_deg = -16.0 * math.cos(cy_c * 0.055)
    elif gr_sector == 2:
        # Diagonal tactical weave past stepped Ziggurats & geodesic domes
        cam_pos = mathutils.Vector((-18.0 + 36.0 * math.sin(u_t * math.pi * 0.85), -28.0 + 78.0 * u_t, 16.5 - 5.5 * math.sin(u_t * math.pi)))
        cam_tgt = mathutils.Vector((4.0 * math.cos(u_t * math.pi), 4.0 + 58.0 * u_t, 4.5))
        bank_deg = 11.0 * math.cos(u_t * math.pi * 0.85)
    elif gr_sector == 3:
        # Low skimming sea-fortress recon pass weaving between offshore rigs
        cam_pos = mathutils.Vector((15.0 * math.sin(u_t * math.pi * 1.4), -24.0 + 78.0 * u_t, 12.5 - 3.5 * math.sin(u_t * math.pi)))
        cam_tgt = mathutils.Vector((-4.0 * math.sin(u_t * math.pi), 6.0 + 60.0 * u_t, 8.5))
        bank_deg = -12.0 * math.cos(u_t * math.pi * 1.4)
    else:
        # High-speed Trench Run rocketing straight through overhead portal frames
        cam_pos = mathutils.Vector((2.4 * math.sin(u_t * math.pi * 2.0), -26.0 + 88.0 * u_t, 4.6 + 1.1 * math.sin(u_t * math.pi * 3.0)))
        cam_tgt = mathutils.Vector((-1.5 * math.sin(u_t * math.pi * 2.0), -2.0 + 88.0 * u_t, 4.4))
        bank_deg = -13.0 * math.cos(u_t * math.pi * 2.0)

    rq = (cam_tgt - cam_pos).to_track_quat('-Z', 'Y')
    lz = rq @ mathutils.Vector((0, 0, 1))
    rq = mathutils.Quaternion(lz, math.radians(bank_deg)) @ rq
    cam.location = cam_pos
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = rq
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)

    hud_ret_root.rotation_euler = (0.0, 0.0, math.radians(-bank_deg * 0.85))
    hud_ret_root.keyframe_insert('rotation_euler', frame=f)

    # Radar scan sweep Y position
    scan_y = -28.0 + ((t_sec * 0.34) % 1.0) * 112.0
    scan_obj.location = (0.0, scan_y, 0.0)
    scan_obj.keyframe_insert('location', frame=f)

    if (f == 1) or (f == total_f) or ((f - 1) % kf_step == 0):
        w64, b16 = gr_sample_audio(t_sec)

        # 1. FFT Spire Extruders + Radar Sweep Afterglow Boost
        for sp_obj, em_sp, bi, sy_sp in fft_spires:
            afterglow = max(0.0, 1.0 - abs(scan_y - sy_sp) / 14.0)
            h_sp = 0.8 + 11.5 * b16[bi] + 4.5 * afterglow * b16[bi]
            sp_obj.scale = (1.0, 1.0, h_sp)
            sp_obj.keyframe_insert('scale', frame=f)
            em_sp.inputs['Strength'].default_value = 2.8 + 9.5 * max(b16[bi] * 0.6, afterglow)
            em_sp.inputs['Strength'].keyframe_insert('default_value', frame=f)

        # 2. Audio-Sculpted Flanking Waveform Contour Ridges
        for spl, wx, r_i in wave_curves:
            for k in range(32):
                wv = w64[(k * 2 + r_i * 7) % len(w64)]
                wy = -26.0 + k * (112.0 / 31.0)
                wz = 0.3 + max(-0.2, (3.8 - r_i * 1.1) * wv + 1.8 * b16[k % 16])
                spl.points[k].co = (wx, wy, wz, 1.0)
                spl.points[k].keyframe_insert('co', frame=f)

        # 3. MIDI Target-Lock Diamond Pings
        for pt_obj, em_pt, pi in ping_targets:
            # Find nearest transient modulated across landmarks
            best_age = 99.0
            for idx_tr, tr_t in enumerate(gr_transients):
                if (idx_tr % len(ping_targets)) == pi and 0.0 <= (t_sec - tr_t) <= 0.42:
                    best_age = min(best_age, t_sec - tr_t)
            if best_age <= 0.42:
                k_f = 1.0 - (best_age / 0.42)
                em_pt.inputs['Strength'].default_value = 2.0 + 18.0 * k_f
                sc_p = 0.75 + 0.65 * (1.0 - k_f)
            else:
                em_pt.inputs['Strength'].default_value = 0.35
                sc_p = 0.65
            em_pt.inputs['Strength'].keyframe_insert('default_value', frame=f)
            pt_obj.scale = (sc_p, sc_p, 1.0 if best_age <= 0.42 else 0.08)
            pt_obj.keyframe_insert('scale', frame=f)

        # 4. Acoustic Shockwave Broadcast Rings
        for sr_obj, em_sr, ri in shock_rings:
            ph = (t_sec * 1.15 + ri * 0.333) % 1.0
            rad_s = 1.2 + ph * 16.5
            sr_obj.scale = (rad_s, rad_s, 1.0)
            sr_obj.keyframe_insert('scale', frame=f)
            em_sr.inputs['Strength'].default_value = (1.0 - ph) * (3.0 + 9.0 * b16[0])
            em_sr.inputs['Strength'].keyframe_insert('default_value', frame=f)

        # 5. Live 3D HUD Crosshair FFT Bars + 3D Oscilloscope Trace
        for hb_obj, bi in hud_eq_bars:
            hb_obj.scale.y = max(0.012, 0.14 * b16[bi])
            hb_obj.keyframe_insert('scale', index=1, frame=f)
        for k in range(n_scope):
            sx = -0.28 + k * (0.56 / (n_scope - 1))
            sy = -0.31 + 0.055 * w64[int(k * 63 / (n_scope - 1))]
            scope_spl.points[k].co = (sx, sy, 0.0, 1.0)
            scope_spl.points[k].keyframe_insert('co', frame=f)
'''
    return header + body
