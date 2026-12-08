#!/usr/bin/env python3
"""
Dark Nebula Theme (Dark Thunderhead Nebula / Witch-Space — Blender EEVEE AgX):
Brooding, high-speed flight through heavy obsidian & charcoal cosmic dust clouds:
  - 3 concentric rolling dark absorptive cloud shells using normalized Beer's-law
    silver-lining rims (`6.75 * d * (1 - d)^2`) in cold steel-blue, bruised deep-violet,
    and faint oxblood-ember while thick cloud cores cast stark black silhouettes
  - Periodic internal sheet-lightning bursts (1–2 flashes per 5-second window, snapped
    to the strongest MIDI hit with seeded timer fallback) that erupt in shifting 3D
    cloud pockets with cloud-to-cloud forked arcs behind foreground dark silhouettes
  - Seamless dual-conveyor dim pinpoint starfield rushing past gaps in the storm
"""


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    is_draft = bool(ctx.get("is_draft", False))
    midi_notes_repr = repr(ctx.get("midi_notes"))
    samples = 6 if is_draft else 12

    return f'''
# =========================================================================
# DARK NEBULA — BROODING OBSIDIAN THUNDERHEADS & SHEET LIGHTNING (EEVEE AgX)
# =========================================================================
scene.render.engine = 'BLENDER_EEVEE'
if hasattr(scene, 'eevee'):
    if hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = {samples}
    if hasattr(scene.eevee, 'use_raytracing'):
        scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, 'use_shadows'):
        scene.eevee.use_shadows = False

try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
scene.view_settings.exposure = 0.0

dn_world = bpy.data.worlds.new("DarkNebulaWorld")
scene.world = dn_world
if not getattr(dn_world, 'node_tree', None):
    dn_world.use_nodes = True
_dn_wn = dn_world.node_tree.nodes
_dn_wn.clear()
_dn_bg = _dn_wn.new('ShaderNodeBackground')
_dn_bg.inputs['Color'].default_value = (0.0004, 0.0008, 0.0025, 1.0)
_dn_bg.inputs['Strength'].default_value = 1.0
_dn_wout = _dn_wn.new('ShaderNodeOutputWorld')
dn_world.node_tree.links.new(_dn_bg.outputs['Background'], _dn_wout.inputs['Surface'])

if cam.constraints:
    for _c_old in list(cam.constraints):
        cam.constraints.remove(_c_old)

cam_data.lens_unit = 'MILLIMETERS'
cam_data.lens = 22.0
cam_data.clip_start = 0.05
cam_data.clip_end = 600.0
cam.location = (0.0, -4.0, 0.0)
cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)

dn_rng = random.Random(c_seed * 811 + 29)
dn_fps = float(max(1, scene.render.fps))
dn_dur = max(0.5, float(total_f) / dn_fps)
dn_midi_notes = {midi_notes_repr} or []
_dn_spin_dir = 1.0 if (clip_idx % 2 == 0) else -1.0


def _dn_set_interp(anim_carrier, mode='LINEAR', data_path_substr=None):
    ad = getattr(anim_carrier, 'animation_data', None)
    act = getattr(ad, 'action', None) if ad else None
    if not act:
        return
    fcurves = getattr(act, 'fcurves', None)
    if fcurves is None and hasattr(act, 'layers'):
        for lay in act.layers:
            for strip in getattr(lay, 'strips', []):
                for cb in getattr(strip, 'channelbags', []):
                    for fc in getattr(cb, 'fcurves', []):
                        if data_path_substr and data_path_substr not in getattr(fc, 'data_path', ''):
                            continue
                        for kp in fc.keyframe_points:
                            kp.interpolation = mode
        return
    for fc in (fcurves or []):
        if data_path_substr and data_path_substr not in getattr(fc, 'data_path', ''):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = mode


def _dn_make_blended_mat(name):
    m = bpy.data.materials.new(name)
    if not getattr(m, 'node_tree', None):
        m.use_nodes = True
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'BLENDED'
    elif hasattr(m, 'blend_method'):
        m.blend_method = 'BLEND'
    if hasattr(m, 'use_backface_culling'):
        m.use_backface_culling = False
    if hasattr(m, 'show_transparent_back'):
        m.show_transparent_back = True
    return m


def _dn_finish_additive(nt, color_sock, strength_sock_or_val):
    emit = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(color_sock, emit.inputs['Color'])
    if isinstance(strength_sock_or_val, (int, float)):
        emit.inputs['Strength'].default_value = float(strength_sock_or_val)
    else:
        nt.links.new(strength_sock_or_val, emit.inputs['Strength'])
    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    add_sh = nt.nodes.new('ShaderNodeAddShader')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(trans.outputs['BSDF'], add_sh.inputs[0])
    nt.links.new(emit.outputs['Emission'], add_sh.inputs[1])
    nt.links.new(add_sh.outputs['Shader'], out.inputs['Surface'])
    return emit


# Schedule 1-2 sheet-lightning flash events per 5.0s window, snapped to strongest MIDI hit
def _dn_schedule_flashes():
    events = []
    w0 = 0.0
    last_t = -2.0
    while w0 < dn_dur - 0.35:
        w1 = min(dn_dur, w0 + 5.0)
        w_len = w1 - w0
        n_fl = 1 if w_len < 3.0 else dn_rng.choice([1, 2])
        sub_w = w_len / float(n_fl)
        for k in range(n_fl):
            s0 = max(w0 + k * sub_w, last_t + 0.95)
            s1 = w0 + (k + 1) * sub_w
            if s1 - s0 < 0.45:
                continue
            lo = s0 + 0.12
            hi = s1 - 0.25
            if hi <= lo:
                lo, hi = s0 + 0.05, s1 - 0.05
            cands = [
                n for n in dn_midi_notes
                if isinstance(n, (list, tuple)) and len(n) >= 5 and lo <= float(n[0]) <= hi
            ]
            if cands:
                best = max(cands, key=lambda n: (float(n[3]), -float(n[4])))
                t_hit = float(best[0])
            else:
                t_hit = dn_rng.uniform(lo, hi)
            f_hit = max(2, min(total_f - 2, int(round(t_hit * dn_fps)) + 1))
            # Pick a 3D storm pocket around the canyon perimeter
            ang = dn_rng.uniform(0.0, math.tau)
            dist_y = dn_rng.uniform(17.0, 32.0)
            rad_p = dn_rng.uniform(5.2, 9.2)
            pos = (round(math.cos(ang) * rad_p, 2), round(dist_y, 2), round(math.sin(ang) * rad_p * 0.78, 2))
            restrike = dn_rng.random() < 0.55
            events.append((f_hit, pos, ang, restrike))
            last_t = t_hit
        w0 += 5.0
    return events


_dn_flash_events = _dn_schedule_flashes()

# 1. Subtle Distant Deep-Indigo Horizon Mist (no bright ball!)
bpy.ops.mesh.primitive_plane_add(size=44.0, location=(-1.8, 60.0, 1.0), rotation=(math.radians(90.0), 0.0, 0.0))
_bg_glow = bpy.context.active_object
_bg_glow.name = "DeepHorizonMist"
_bmat = _dn_make_blended_mat("DeepHorizonMistMat")
_bnt = _bmat.node_tree
_bnt.nodes.clear()
_btc = _bnt.nodes.new('ShaderNodeTexCoord')
_bsub = _bnt.nodes.new('ShaderNodeVectorMath')
_bsub.operation = 'SUBTRACT'
_bsub.inputs[1].default_value = (0.5, 0.5, 0.0)
_bnt.links.new(_btc.outputs['UV'], _bsub.inputs[0])
_blen = _bnt.nodes.new('ShaderNodeVectorMath')
_blen.operation = 'LENGTH'
_bnt.links.new(_bsub.outputs['Vector'], _blen.inputs[0])
_bmul = _bnt.nodes.new('ShaderNodeMath')
_bmul.operation = 'MULTIPLY'
_bmul.inputs[1].default_value = 2.0
_bnt.links.new(_blen.outputs['Value'], _bmul.inputs[0])
_binv = _bnt.nodes.new('ShaderNodeMath')
_binv.operation = 'SUBTRACT'
_binv.use_clamp = True
_binv.inputs[0].default_value = 1.0
_bnt.links.new(_bmul.outputs['Value'], _binv.inputs[1])
_bpw = _bnt.nodes.new('ShaderNodeMath')
_bpw.operation = 'POWER'
_bpw.inputs[1].default_value = 2.2
_bnt.links.new(_binv.outputs['Value'], _bpw.inputs[0])
_bstr = _bnt.nodes.new('ShaderNodeMath')
_bstr.operation = 'MULTIPLY'
_bstr.inputs[1].default_value = 1.45
_bnt.links.new(_bpw.outputs['Value'], _bstr.inputs[0])
_brgb = _bnt.nodes.new('ShaderNodeRGB')
_brgb.outputs[0].default_value = (0.10, 0.24, 0.58, 1.0)
_dn_finish_additive(_bnt, _brgb.outputs[0], _bstr.outputs['Value'])
_bg_glow.data.materials.append(_bmat)


# 2. Rolling Absorptive Obsidian Thunderhead Shells with Beer's-Law Silver-Linings & Flash Pocket
def _dn_add_thunderhead_shell(
    name, r_near, r_far, length, noise_scale, density_thresh, max_opacity,
    rim_color, rim_strength, flash_color, flash_mult, seed_off, rush_speed, spin_speed
):
    bpy.ops.mesh.primitive_cone_add(
        vertices=72 if {is_draft} else 96,
        radius1=r_near, radius2=r_far, depth=length,
        end_fill_type='NOTHING',
        location=(0.0, length * 0.5 - 3.0, 0.0),
        rotation=(math.radians(90.0), 0.0, 0.0),
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=2)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in obj.data.polygons:
        p.use_smooth = True

    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    obj.keyframe_insert('rotation_euler', frame=1)
    obj.rotation_euler = (math.radians(90.0), spin_speed * dn_dur, 0.0)
    obj.keyframe_insert('rotation_euler', frame=total_f)
    _dn_set_interp(obj, 'LINEAR')

    mat = _dn_make_blended_mat(name + "_Mat")
    nt = mat.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (seed_off, seed_off * 1.3, seed_off * 0.7)
    mp.inputs['Location'].keyframe_insert('default_value', frame=1)
    # Local +Z points to world -Y (towards camera), so scrolling -Z moves clouds forward past camera!
    mp.inputs['Location'].default_value = (seed_off, seed_off * 1.3, seed_off * 0.7 - rush_speed * dn_dur)
    mp.inputs['Location'].keyframe_insert('default_value', frame=total_f)
    mp.inputs['Scale'].default_value = (1.0, 1.0, 0.36)
    _dn_set_interp(nt, 'LINEAR')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = noise_scale
    noise.inputs['Detail'].default_value = 9.0
    noise.inputs['Roughness'].default_value = 0.62
    noise.inputs['Distortion'].default_value = 0.55
    nt.links.new(mp.outputs['Vector'], noise.inputs['Vector'])

    sub_d = nt.nodes.new('ShaderNodeMath')
    sub_d.operation = 'SUBTRACT'
    sub_d.inputs[1].default_value = density_thresh
    nt.links.new(noise.outputs['Fac'], sub_d.inputs[0])

    d = nt.nodes.new('ShaderNodeMath')
    d.operation = 'DIVIDE'
    d.use_clamp = True
    d.inputs[1].default_value = max(0.05, 1.0 - density_thresh)
    nt.links.new(sub_d.outputs['Value'], d.inputs[0])

    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    neg_z = nt.nodes.new('ShaderNodeMath')
    neg_z.operation = 'MULTIPLY'
    neg_z.inputs[1].default_value = -1.0
    nt.links.new(sep.outputs['Z'], neg_z.inputs[0])
    add_h = nt.nodes.new('ShaderNodeMath')
    add_h.operation = 'ADD'
    add_h.inputs[1].default_value = length * 0.5
    nt.links.new(neg_z.outputs['Value'], add_h.inputs[0])
    t_dep = nt.nodes.new('ShaderNodeMath')
    t_dep.operation = 'DIVIDE'
    t_dep.use_clamp = True
    t_dep.inputs[1].default_value = length
    nt.links.new(add_h.outputs['Value'], t_dep.inputs[0])

    fade_in = nt.nodes.new('ShaderNodeMath')
    fade_in.operation = 'DIVIDE'
    fade_in.use_clamp = True
    fade_in.inputs[1].default_value = 0.16
    nt.links.new(t_dep.outputs['Value'], fade_in.inputs[0])

    d_env = nt.nodes.new('ShaderNodeMath')
    d_env.operation = 'MULTIPLY'
    nt.links.new(d.outputs['Value'], d_env.inputs[0])
    nt.links.new(fade_in.outputs['Value'], d_env.inputs[1])

    alpha_mul = nt.nodes.new('ShaderNodeMath')
    alpha_mul.operation = 'MULTIPLY'
    alpha_mul.use_clamp = True
    alpha_mul.inputs[1].default_value = max_opacity
    nt.links.new(d_env.outputs['Value'], alpha_mul.inputs[0])

    omd = nt.nodes.new('ShaderNodeMath')
    omd.operation = 'SUBTRACT'
    omd.use_clamp = True
    omd.inputs[0].default_value = 1.0
    nt.links.new(d.outputs['Value'], omd.inputs[1])

    omd2 = nt.nodes.new('ShaderNodeMath')
    omd2.operation = 'POWER'
    omd2.inputs[1].default_value = 2.0
    nt.links.new(omd.outputs['Value'], omd2.inputs[0])

    rim_raw = nt.nodes.new('ShaderNodeMath')
    rim_raw.operation = 'MULTIPLY'
    nt.links.new(d_env.outputs['Value'], rim_raw.inputs[0])
    nt.links.new(omd2.outputs['Value'], rim_raw.inputs[1])

    rim_norm = nt.nodes.new('ShaderNodeMath')
    rim_norm.operation = 'MULTIPLY'
    rim_norm.inputs[1].default_value = 6.75
    nt.links.new(rim_raw.outputs['Value'], rim_norm.inputs[0])

    amb_str = nt.nodes.new('ShaderNodeMath')
    amb_str.operation = 'MULTIPLY'
    amb_str.inputs[1].default_value = rim_strength
    nt.links.new(rim_norm.outputs['Value'], amb_str.inputs[0])

    amb_body = nt.nodes.new('ShaderNodeMath')
    amb_body.operation = 'ADD'
    amb_body.inputs[1].default_value = 0.018
    nt.links.new(amb_str.outputs['Value'], amb_body.inputs[0])

    geom = nt.nodes.new('ShaderNodeNewGeometry')
    dist_n = nt.nodes.new('ShaderNodeVectorMath')
    dist_n.operation = 'DISTANCE'
    dist_n.inputs[1].default_value = (0.0, 22.0, 0.0)
    nt.links.new(geom.outputs['Position'], dist_n.inputs[0])

    fl_norm = nt.nodes.new('ShaderNodeMath')
    fl_norm.operation = 'DIVIDE'
    fl_norm.use_clamp = True
    fl_norm.inputs[1].default_value = 26.0
    nt.links.new(dist_n.outputs['Value'], fl_norm.inputs[0])

    fl_inv = nt.nodes.new('ShaderNodeMath')
    fl_inv.operation = 'SUBTRACT'
    fl_inv.use_clamp = True
    fl_inv.inputs[0].default_value = 1.0
    nt.links.new(fl_norm.outputs['Value'], fl_inv.inputs[1])

    fl_pow = nt.nodes.new('ShaderNodeMath')
    fl_pow.operation = 'POWER'
    fl_pow.inputs[1].default_value = 2.0
    nt.links.new(fl_inv.outputs['Value'], fl_pow.inputs[0])

    rim_plus = nt.nodes.new('ShaderNodeMath')
    rim_plus.operation = 'ADD'
    rim_plus.inputs[1].default_value = 0.14
    nt.links.new(rim_norm.outputs['Value'], rim_plus.inputs[0])

    fl_scat = nt.nodes.new('ShaderNodeMath')
    fl_scat.operation = 'MULTIPLY'
    nt.links.new(fl_pow.outputs['Value'], fl_scat.inputs[0])
    nt.links.new(rim_plus.outputs['Value'], fl_scat.inputs[1])

    fl_amp = nt.nodes.new('ShaderNodeMath')
    fl_amp.operation = 'MULTIPLY'
    fl_amp.inputs[1].default_value = 0.0
    nt.links.new(fl_scat.outputs['Value'], fl_amp.inputs[0])

    # Keyframe localized 3D flash pocket position & intensity for every scheduled sheet-lightning event
    fl_amp.inputs[1].keyframe_insert('default_value', frame=1)
    for _fh, _fpos, _, _restrike in _dn_flash_events:
        dist_n.inputs[1].default_value = _fpos
        dist_n.inputs[1].keyframe_insert('default_value', frame=max(1, _fh - 1))
        if _fh > 2:
            fl_amp.inputs[1].default_value = 0.0
            fl_amp.inputs[1].keyframe_insert('default_value', frame=_fh - 1)
        fl_amp.inputs[1].default_value = 14.5 * flash_mult
        fl_amp.inputs[1].keyframe_insert('default_value', frame=_fh)
        if _restrike and _fh + 3 <= total_f:
            fl_amp.inputs[1].default_value = 4.2 * flash_mult
            fl_amp.inputs[1].keyframe_insert('default_value', frame=_fh + 2)
            fl_amp.inputs[1].default_value = 11.5 * flash_mult
            fl_amp.inputs[1].keyframe_insert('default_value', frame=_fh + 3)
            _end_f = min(total_f, _fh + 11)
        else:
            _end_f = min(total_f, _fh + 8)
        fl_amp.inputs[1].default_value = 0.0
        fl_amp.inputs[1].keyframe_insert('default_value', frame=_end_f)
    _dn_set_interp(nt, 'CONSTANT', data_path_substr=f'nodes["{{dist_n.name}}"]')

    emit_amb = nt.nodes.new('ShaderNodeEmission')
    emit_amb.inputs['Color'].default_value = rim_color
    nt.links.new(amb_body.outputs['Value'], emit_amb.inputs['Strength'])

    emit_fl = nt.nodes.new('ShaderNodeEmission')
    emit_fl.inputs['Color'].default_value = flash_color
    nt.links.new(fl_amp.outputs['Value'], emit_fl.inputs['Strength'])

    add_em = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(emit_amb.outputs['Emission'], add_em.inputs[0])
    nt.links.new(emit_fl.outputs['Emission'], add_em.inputs[1])

    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(alpha_mul.outputs['Value'], mix_sh.inputs['Fac'])
    nt.links.new(trans.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(add_em.outputs['Shader'], mix_sh.inputs[2])

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    obj.data.materials.append(mat)
    return obj


_s_off = dn_rng.uniform(0.0, 20.0)
_dn_add_thunderhead_shell(
    "NebulaOuter", r_near=2.4, r_far=18.5, length=62.0,
    noise_scale=0.18, density_thresh=0.46, max_opacity=0.82,
    rim_color=(0.12, 0.34, 0.72, 1.0), rim_strength=1.55,
    flash_color=(0.35, 0.72, 1.0, 1.0), flash_mult=1.0,
    seed_off=_s_off + 2.1, rush_speed=2.4, spin_speed=0.26 * _dn_spin_dir,
)
_dn_add_thunderhead_shell(
    "NebulaMid", r_near=1.9, r_far=14.2, length=58.0,
    noise_scale=0.24, density_thresh=0.50, max_opacity=0.86,
    rim_color=(0.34, 0.10, 0.58, 1.0), rim_strength=1.35,
    flash_color=(0.58, 0.32, 1.0, 1.0), flash_mult=0.85,
    seed_off=_s_off + 8.4, rush_speed=3.3, spin_speed=-0.34 * _dn_spin_dir,
)
_dn_add_thunderhead_shell(
    "NebulaForegroundSilhouette", r_near=1.5, r_far=10.8, length=52.0,
    noise_scale=0.29, density_thresh=0.56, max_opacity=0.92,
    rim_color=(0.52, 0.12, 0.16, 1.0), rim_strength=0.65,
    flash_color=(0.30, 0.60, 1.0, 1.0), flash_mult=0.22,
    seed_off=_s_off + 15.7, rush_speed=4.5, spin_speed=0.42 * _dn_spin_dir,
)


# 3. Transient Internal Sheet-Lightning Bolts (only visible during their scheduled flash frames!)
def _dn_midpoint_displace(p0, p1, roughness, levels):
    pts = [p0, p1]
    disp = roughness
    for _ in range(levels):
        new_pts = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            mx = 0.5 * (a[0] + b[0]) + dn_rng.gauss(0.0, disp)
            my = 0.5 * (a[1] + b[1]) + dn_rng.gauss(0.0, disp * 0.35)
            mz = 0.5 * (a[2] + b[2]) + dn_rng.gauss(0.0, disp)
            new_pts.append((mx, my, mz))
            new_pts.append(b)
        pts = new_pts
        disp *= 0.52
    return pts


for _ev_i, (_fh, _fpos, _fang, _restrike) in enumerate(_dn_flash_events):
    _p0 = (_fpos[0] * 1.45, max(12.0, _fpos[1] - 4.0), _fpos[2] * 1.45)
    _p1 = (_fpos[0] * 0.35, _fpos[1] + 7.5, _fpos[2] * 0.25)
    _trunk = _dn_midpoint_displace(_p0, _p1, roughness=1.45, levels=4 if {is_draft} else 5)
    _bcol = (0.68, 0.90, 1.0, 1.0) if (_ev_i % 2 == 0) else (0.76, 0.48, 1.0, 1.0)
    for _sh_i, (_bev, _bstr) in enumerate(((0.038, 16.0), (0.24, 3.2))):
        _cd = bpy.data.curves.new(f"SheetBolt_{{_ev_i}}_{{_sh_i}}", type='CURVE')
        _cd.dimensions = '3D'
        _cd.bevel_depth = _bev
        _cd.bevel_resolution = 2
        _sp = _cd.splines.new('POLY')
        _sp.points.add(len(_trunk) - 1)
        for _k, (_x, _y, _z) in enumerate(_trunk):
            _tk = _k / max(1, len(_trunk) - 1)
            _sp.points[_k].co = (_x, _y, _z, 1.0)
            _sp.points[_k].radius = max(0.08, math.sin(_tk * math.pi))
        _bo = bpy.data.objects.new(f"SheetBolt_{{_ev_i}}_{{_sh_i}}", _cd)
        scene.collection.objects.link(_bo)
        _bm = _dn_make_blended_mat(f"SheetBoltMat_{{_ev_i}}_{{_sh_i}}")
        _nt = _bm.node_tree
        _nt.nodes.clear()
        _rgb = _nt.nodes.new('ShaderNodeRGB')
        _rgb.outputs[0].default_value = _bcol
        _em = _dn_finish_additive(_nt, _rgb.outputs[0], 0.0)
        _em.inputs['Strength'].keyframe_insert('default_value', frame=1)
        if _fh > 2:
            _em.inputs['Strength'].default_value = 0.0
            _em.inputs['Strength'].keyframe_insert('default_value', frame=_fh - 1)
        _em.inputs['Strength'].default_value = _bstr
        _em.inputs['Strength'].keyframe_insert('default_value', frame=_fh)
        if _restrike and _fh + 3 <= total_f:
            _em.inputs['Strength'].default_value = _bstr * 0.20
            _em.inputs['Strength'].keyframe_insert('default_value', frame=_fh + 2)
            _em.inputs['Strength'].default_value = _bstr * 0.85
            _em.inputs['Strength'].keyframe_insert('default_value', frame=_fh + 3)
            _ef = min(total_f, _fh + 7)
        else:
            _ef = min(total_f, _fh + 5)
        _em.inputs['Strength'].default_value = 0.0
        _em.inputs['Strength'].keyframe_insert('default_value', frame=_ef)
        _bo.data.materials.append(_bm)

# 4. Seamless Dual-Conveyor Dim Starfield Rushing Through Cloud Gaps
_st_span = 56.0
_st_speed = 18.0
_st_mesh = bpy.data.meshes.new("DnStarsMesh")
_bm = bmesh.new()
_n_dots = 900 if {is_draft} else 1600
_n_strk = 80 if {is_draft} else 140
for _ in range(_n_dots):
    _ang = dn_rng.uniform(0.0, math.tau)
    _rad = dn_rng.uniform(0.5, 26.0)
    _y = dn_rng.uniform(0.0, _st_span)
    _s = dn_rng.uniform(0.010, 0.026)
    _cx, _cz = math.cos(_ang) * _rad, math.sin(_ang) * _rad
    _v1 = _bm.verts.new((_cx - _s, _y, _cz))
    _v2 = _bm.verts.new((_cx, _y, _cz - _s))
    _v3 = _bm.verts.new((_cx + _s, _y, _cz))
    _v4 = _bm.verts.new((_cx, _y, _cz + _s))
    _bm.faces.new((_v1, _v2, _v3, _v4))

for _ in range(_n_strk):
    _ang = dn_rng.uniform(0.0, math.tau)
    _rad = dn_rng.uniform(3.0, 24.0)
    _y0 = dn_rng.uniform(0.0, _st_span - 5.0)
    _w = dn_rng.uniform(0.007, 0.015)
    _slen = dn_rng.uniform(1.5, 4.4)
    _ym = _y0 + _slen * 0.45
    _ye = _y0 + _slen
    _cx, _cz = math.cos(_ang), math.sin(_ang)
    _tx, _tz = -_cz * _w, _cx * _w
    _vs = _bm.verts.new((_cx * _rad, _y0, _cz * _rad))
    _vm1 = _bm.verts.new((_cx * (_rad * 0.96) - _tx, _ym, _cz * (_rad * 0.96) - _tz))
    _ve = _bm.verts.new((_cx * (_rad * 0.92), _ye, _cz * (_rad * 0.92)))
    _vm2 = _bm.verts.new((_cx * (_rad * 0.96) + _tx, _ym, _cz * (_rad * 0.96) + _tz))
    _bm.faces.new((_vs, _vm1, _ve, _vm2))
_bm.to_mesh(_st_mesh)
_bm.free()

_smat = _dn_make_blended_mat("DnStarMat")
_snt = _smat.node_tree
_snt.nodes.clear()
_srgb = _snt.nodes.new('ShaderNodeRGB')
_srgb.outputs[0].default_value = (0.58, 0.72, 0.94, 1.0)
_dn_finish_additive(_snt, _srgb.outputs[0], 1.85)
_st_mesh.materials.append(_smat)

for _blk in (0, 1):
    _sobj = bpy.data.objects.new(f"DnStarBlock_{{_blk}}", _st_mesh)
    scene.collection.objects.link(_sobj)
    for _f in range(1, total_f + 1):
        _t_sec = (_f - 1) / dn_fps
        _u = ((_t_sec * _st_speed) + _blk * _st_span) % (2.0 * _st_span)
        _sobj.location = (0.0, (_st_span - 4.0) - _u, 0.0)
        _sobj.keyframe_insert('location', frame=_f)

# 5. Subtle High-Speed Camera Sway & Banking
for _f in range(1, total_f + 1):
    _tau = (_f - 1) / max(1, total_f - 1)
    cam.location = (0.26 * math.sin(_tau * math.tau), -4.0, 0.18 * math.cos(_tau * math.tau * 0.8))
    cam.keyframe_insert('location', frame=_f)
    cam_lens.rotation_euler = (0.0, 0.0, math.radians(11.0 * math.sin(_tau * math.tau)) * _dn_spin_dir)
    cam_lens.keyframe_insert('rotation_euler', frame=_f)
'''
