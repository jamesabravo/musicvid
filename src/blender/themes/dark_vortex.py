#!/usr/bin/env python3
"""
Dark Vortex Theme (Moody Dark-Eye Eclipse Singularity Vortex — Blender EEVEE AgX):
Brooding, high-contrast hyperspace eclipse vortex featuring:
  - Pitch-black spherical event-horizon void dead center (keeping foreground cockpit
    HUDs and silhouettes crystal clear) rimmed by a razor-thin smoldering photon ring
  - Sparse, razor-sharp counter-rotating azimuthal filaments (80% pitch-black void)
    in midnight-indigo, bruised-violet, and cold steel-teal on the outer walls,
    transitioning to oxblood-crimson and burnt rust-amber around the black eclipse eye
  - Periodic high-voltage energy surges (1–2 flashes per 5-second window, snapped to
    the strongest MIDI hit with seeded timer fallback) that shift the eclipse horizon
    to electric ice-blue and briefly ignite the dark vortex veins
"""


def generate_scene(ctx: dict = None) -> str:
    ctx = ctx or {}
    is_draft = bool(ctx.get("is_draft", False))
    midi_notes_repr = repr(ctx.get("midi_notes"))
    samples = 6 if is_draft else 12

    return f'''
# =========================================================================
# DARK VORTEX — MOODY DARK-EYE ECLIPSE SINGULARITY VORTEX (EEVEE AgX)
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
scene.view_settings.exposure = -0.08

dv_world = bpy.data.worlds.new("DarkVortexWorld")
scene.world = dv_world
if not getattr(dv_world, 'node_tree', None):
    dv_world.use_nodes = True
_dv_wn = dv_world.node_tree.nodes
_dv_wn.clear()
_dv_bg = _dv_wn.new('ShaderNodeBackground')
_dv_bg.inputs['Color'].default_value = (0.0004, 0.0008, 0.0025, 1.0)
_dv_bg.inputs['Strength'].default_value = 1.0
_dv_wout = _dv_wn.new('ShaderNodeOutputWorld')
dv_world.node_tree.links.new(_dv_bg.outputs['Background'], _dv_wout.inputs['Surface'])

if cam.constraints:
    for _c_old in list(cam.constraints):
        cam.constraints.remove(_c_old)

cam_data.lens_unit = 'MILLIMETERS'
cam_data.lens = 22.0
cam_data.clip_start = 0.05
cam_data.clip_end = 600.0
cam.location = (0.0, -4.0, 0.0)
cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)

dv_rng = random.Random(c_seed * 919 + 43)
dv_fps = float(max(1, scene.render.fps))
dv_dur = max(0.5, float(total_f) / dv_fps)
dv_midi_notes = {midi_notes_repr} or []
_dv_spin_dir = 1.0 if (clip_idx % 2 == 0) else -1.0


def _dv_linearize(anim_carrier):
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
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'LINEAR'
        return
    for fc in (fcurves or []):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def _dv_make_additive_mat(name):
    m = bpy.data.materials.new(name)
    if not getattr(m, 'node_tree', None):
        m.use_nodes = True
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'BLENDED'
    elif hasattr(m, 'blend_method'):
        m.blend_method = 'ADD'
    if hasattr(m, 'use_backface_culling'):
        m.use_backface_culling = False
    if hasattr(m, 'show_transparent_back'):
        m.show_transparent_back = True
    return m


def _dv_finish_additive(nt, color_sock, strength_sock_or_val):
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


# Schedule 1-2 periodic surge flashes per 5.0s window, snapped to strongest MIDI hit
def _dv_schedule_flashes():
    events = []
    w0 = 0.0
    last_t = -2.0
    while w0 < dv_dur - 0.35:
        w1 = min(dv_dur, w0 + 5.0)
        w_len = w1 - w0
        n_fl = 1 if w_len < 3.0 else dv_rng.choice([1, 2])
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
                n for n in dv_midi_notes
                if isinstance(n, (list, tuple)) and len(n) >= 5 and lo <= float(n[0]) <= hi
            ]
            if cands:
                best = max(cands, key=lambda n: (float(n[3]), -float(n[4])))
                t_hit = float(best[0])
            else:
                t_hit = dv_rng.uniform(lo, hi)
            f_hit = max(2, min(total_f - 2, int(round(t_hit * dv_fps)) + 1))
            events.append((f_hit, dn_restrike := (dv_rng.random() < 0.50)))
            last_t = t_hit
        w0 += 5.0
    return events


_dv_flash_events = _dv_schedule_flashes()


def _dv_keyframe_surge(input_socket, base_val, peak_val):
    input_socket.default_value = base_val
    input_socket.keyframe_insert('default_value', frame=1)
    for _fh, _restrike in _dv_flash_events:
        if _fh > 2:
            input_socket.default_value = base_val
            input_socket.keyframe_insert('default_value', frame=_fh - 1)
        input_socket.default_value = peak_val
        input_socket.keyframe_insert('default_value', frame=_fh)
        if _restrike and _fh + 3 <= total_f:
            input_socket.default_value = base_val + (peak_val - base_val) * 0.30
            input_socket.keyframe_insert('default_value', frame=_fh + 2)
            input_socket.default_value = base_val + (peak_val - base_val) * 0.82
            input_socket.keyframe_insert('default_value', frame=_fh + 3)
            _ef = min(total_f, _fh + 11)
        else:
            _ef = min(total_f, _fh + 8)
        input_socket.default_value = base_val
        input_socket.keyframe_insert('default_value', frame=_ef)


# 1. Hollow Pitch-Black Eclipse Singularity Eye (Opaque Black Center + Smoldering Rim Halo)
_eye_y = 60.0
_eye_r = 3.5
bpy.ops.mesh.primitive_plane_add(size=_eye_r * 5.4, location=(0.0, _eye_y + 0.5, 0.0), rotation=(math.radians(90.0), 0.0, 0.0))
_halo = bpy.context.active_object
_halo.name = "EclipseHalo"
_hmat = _dv_make_additive_mat("EclipseHaloMat")
_hnt = _hmat.node_tree
_hnt.nodes.clear()
_htc = _hnt.nodes.new('ShaderNodeTexCoord')
_hsub = _hnt.nodes.new('ShaderNodeVectorMath')
_hsub.operation = 'SUBTRACT'
_hsub.inputs[1].default_value = (0.5, 0.5, 0.0)
_hnt.links.new(_htc.outputs['UV'], _hsub.inputs[0])
_hsc = _hnt.nodes.new('ShaderNodeVectorMath')
_hsc.operation = 'SCALE'
_hsc.inputs['Scale'].default_value = 2.0
_hnt.links.new(_hsub.outputs['Vector'], _hsc.inputs[0])
_hln = _hnt.nodes.new('ShaderNodeVectorMath')
_hln.operation = 'LENGTH'
_hnt.links.new(_hsc.outputs['Vector'], _hln.inputs[0])
_hinv = _hnt.nodes.new('ShaderNodeMath')
_hinv.operation = 'SUBTRACT'
_hinv.use_clamp = True
_hinv.inputs[0].default_value = 1.0
_hnt.links.new(_hln.outputs['Value'], _hinv.inputs[1])
_hpw = _hnt.nodes.new('ShaderNodeMath')
_hpw.operation = 'POWER'
_hpw.inputs[1].default_value = 3.8
_hnt.links.new(_hinv.outputs['Value'], _hpw.inputs[0])
_hmul = _hnt.nodes.new('ShaderNodeMath')
_hmul.operation = 'MULTIPLY'
_hnt.links.new(_hpw.outputs['Value'], _hmul.inputs[0])
_dv_keyframe_surge(_hmul.inputs[1], 4.2, 11.0)

_hmix = _hnt.nodes.new('ShaderNodeMix')
_hmix.data_type = 'RGBA'
_hmix.inputs['A'].default_value = (0.88, 0.26, 0.08, 1.0)
_hmix.inputs['B'].default_value = (0.42, 0.78, 1.00, 1.0)
_dv_keyframe_surge(_hmix.inputs['Factor'], 0.0, 1.0)
_dv_finish_additive(_hnt, _hmix.outputs['Result'], _hmul.outputs['Value'])
_halo.data.materials.append(_hmat)

# Opaque Black Event Horizon Sphere blocking the center -> crisp dark backdrop behind HUD!
bpy.ops.mesh.primitive_uv_sphere_add(segments=48 if {is_draft} else 64, ring_count=24 if {is_draft} else 32, radius=_eye_r, location=(0.0, _eye_y, 0.0))
_void_sp = bpy.context.active_object
_void_sp.name = "BlackHoleVoid"
for _p in _void_sp.data.polygons:
    _p.use_smooth = True
_vmat = bpy.data.materials.new("BlackHoleVoidMat")
if not getattr(_vmat, 'node_tree', None):
    _vmat.use_nodes = True
_vnt = _vmat.node_tree
_vnt.nodes.clear()
_vlw = _vnt.nodes.new('ShaderNodeLayerWeight')
_vlw.inputs['Blend'].default_value = 0.25
_vpw = _vnt.nodes.new('ShaderNodeMath')
_vpw.operation = 'POWER'
_vpw.inputs[1].default_value = 5.5
_vnt.links.new(_vlw.outputs['Facing'], _vpw.inputs[0])
_vmul = _vnt.nodes.new('ShaderNodeMath')
_vmul.operation = 'MULTIPLY'
_vnt.links.new(_vpw.outputs['Value'], _vmul.inputs[0])
_dv_keyframe_surge(_vmul.inputs[1], 7.5, 19.5)

_vmix = _vnt.nodes.new('ShaderNodeMix')
_vmix.data_type = 'RGBA'
_vmix.inputs['A'].default_value = (0.88, 0.26, 0.08, 1.0)
_vmix.inputs['B'].default_value = (0.42, 0.78, 1.00, 1.0)
_dv_keyframe_surge(_vmix.inputs['Factor'], 0.0, 1.0)

_vemit = _vnt.nodes.new('ShaderNodeEmission')
_vnt.links.new(_vmix.outputs['Result'], _vemit.inputs['Color'])
_vnt.links.new(_vmul.outputs['Value'], _vemit.inputs['Strength'])
_vout = _vnt.nodes.new('ShaderNodeOutputMaterial')
_vnt.links.new(_vemit.outputs['Emission'], _vout.inputs['Surface'])
_void_sp.data.materials.append(_vmat)


# 2. Sparse Brooding Azimuthal Vortex Walls with Periodic Surge Keyframes
def _dv_add_dark_vortex_layer(
    name, r_near, r_far, length, twist_rad, ang_freq, depth_freq,
    base_thresh, flash_thresh, sharpness, base_strength, flash_strength,
    color_stops, depth_window, seed_offset, z_roll, spin_speed, rush_speed
):
    bpy.ops.mesh.primitive_cone_add(
        vertices=96 if {is_draft} else 128,
        radius1=r_near, radius2=r_far, depth=length,
        end_fill_type='NOTHING',
        location=(0.0, length * 0.5 - 3.5, 0.0),
        rotation=(math.radians(90.0), z_roll, 0.0),
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide(number_cuts=2)
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in obj.data.polygons:
        p.use_smooth = True

    obj.rotation_euler = (math.radians(90.0), z_roll, 0.0)
    obj.keyframe_insert('rotation_euler', frame=1)
    obj.rotation_euler = (math.radians(90.0), z_roll + spin_speed * dv_dur, 0.0)
    obj.keyframe_insert('rotation_euler', frame=total_f)
    _dv_linearize(obj)

    mat = _dv_make_additive_mat(name + "_Mat")
    nt = mat.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    neg_z = nt.nodes.new('ShaderNodeMath')
    neg_z.operation = 'MULTIPLY'
    neg_z.inputs[1].default_value = -1.0
    nt.links.new(sep.outputs['Z'], neg_z.inputs[0])

    add_half = nt.nodes.new('ShaderNodeMath')
    add_half.operation = 'ADD'
    add_half.inputs[1].default_value = length * 0.5
    nt.links.new(neg_z.outputs['Value'], add_half.inputs[0])

    t_depth = nt.nodes.new('ShaderNodeMath')
    t_depth.operation = 'DIVIDE'
    t_depth.use_clamp = True
    t_depth.inputs[1].default_value = length
    nt.links.new(add_half.outputs['Value'], t_depth.inputs[0])

    xy_vec = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['X'], xy_vec.inputs['X'])
    nt.links.new(sep.outputs['Y'], xy_vec.inputs['Y'])
    xy_norm = nt.nodes.new('ShaderNodeVectorMath')
    xy_norm.operation = 'NORMALIZE'
    nt.links.new(xy_vec.outputs['Vector'], xy_norm.inputs[0])

    tw_ang = nt.nodes.new('ShaderNodeMath')
    tw_ang.operation = 'MULTIPLY'
    tw_ang.inputs[1].default_value = twist_rad
    nt.links.new(t_depth.outputs['Value'], tw_ang.inputs[0])

    vrot = nt.nodes.new('ShaderNodeVectorRotate')
    vrot.rotation_type = 'Z_AXIS'
    nt.links.new(xy_norm.outputs['Vector'], vrot.inputs['Vector'])
    nt.links.new(tw_ang.outputs['Value'], vrot.inputs['Angle'])

    rot_sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(vrot.outputs['Vector'], rot_sep.inputs['Vector'])

    sx = nt.nodes.new('ShaderNodeMath')
    sx.operation = 'MULTIPLY'
    sx.inputs[1].default_value = ang_freq
    nt.links.new(rot_sep.outputs['X'], sx.inputs[0])

    sy = nt.nodes.new('ShaderNodeMath')
    sy.operation = 'MULTIPLY'
    sy.inputs[1].default_value = ang_freq
    nt.links.new(rot_sep.outputs['Y'], sy.inputs[0])

    td_pow = nt.nodes.new('ShaderNodeMath')
    td_pow.operation = 'POWER'
    td_pow.inputs[1].default_value = 0.65
    nt.links.new(t_depth.outputs['Value'], td_pow.inputs[0])

    sz = nt.nodes.new('ShaderNodeMath')
    sz.operation = 'MULTIPLY'
    sz.inputs[1].default_value = depth_freq
    nt.links.new(td_pow.outputs['Value'], sz.inputs[0])

    ncoord = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sx.outputs['Value'], ncoord.inputs['X'])
    nt.links.new(sy.outputs['Value'], ncoord.inputs['Y'])
    nt.links.new(sz.outputs['Value'], ncoord.inputs['Z'])

    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Location'].default_value = (seed_offset, seed_offset * 1.37, seed_offset * 2.1)
    mapping.inputs['Location'].keyframe_insert('default_value', frame=1)
    mapping.inputs['Location'].default_value = (seed_offset, seed_offset * 1.37, seed_offset * 2.1 + rush_speed * dv_dur)
    mapping.inputs['Location'].keyframe_insert('default_value', frame=total_f)
    _dv_linearize(nt)
    nt.links.new(ncoord.outputs['Vector'], mapping.inputs['Vector'])

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1.0
    noise.inputs['Detail'].default_value = 9.0
    noise.inputs['Roughness'].default_value = 0.58
    noise.inputs['Distortion'].default_value = 0.25
    nt.links.new(mapping.outputs['Vector'], noise.inputs['Vector'])

    sub_th = nt.nodes.new('ShaderNodeMath')
    sub_th.operation = 'SUBTRACT'
    nt.links.new(noise.outputs['Fac'], sub_th.inputs[0])
    _dv_keyframe_surge(sub_th.inputs[1], base_thresh, flash_thresh)

    div_th = nt.nodes.new('ShaderNodeMath')
    div_th.operation = 'DIVIDE'
    div_th.use_clamp = True
    div_th.inputs[1].default_value = max(0.05, 1.0 - base_thresh)
    nt.links.new(sub_th.outputs['Value'], div_th.inputs[0])

    sh_pow = nt.nodes.new('ShaderNodeMath')
    sh_pow.operation = 'POWER'
    sh_pow.inputs[1].default_value = sharpness
    nt.links.new(div_th.outputs['Value'], sh_pow.inputs[0])

    w0, w1, w2, w3 = depth_window
    fi_sub = nt.nodes.new('ShaderNodeMath')
    fi_sub.operation = 'SUBTRACT'
    fi_sub.inputs[1].default_value = w0
    nt.links.new(t_depth.outputs['Value'], fi_sub.inputs[0])

    fi_div = nt.nodes.new('ShaderNodeMath')
    fi_div.operation = 'DIVIDE'
    fi_div.use_clamp = True
    fi_div.inputs[1].default_value = max(0.01, w1 - w0)
    nt.links.new(fi_sub.outputs['Value'], fi_div.inputs[0])

    fo_sub = nt.nodes.new('ShaderNodeMath')
    fo_sub.operation = 'SUBTRACT'
    fo_sub.inputs[0].default_value = w3
    nt.links.new(t_depth.outputs['Value'], fo_sub.inputs[1])

    fo_div = nt.nodes.new('ShaderNodeMath')
    fo_div.operation = 'DIVIDE'
    fo_div.use_clamp = True
    fo_div.inputs[1].default_value = max(0.01, w3 - w2)
    nt.links.new(fo_sub.outputs['Value'], fo_div.inputs[0])

    win_mul = nt.nodes.new('ShaderNodeMath')
    win_mul.operation = 'MULTIPLY'
    nt.links.new(fi_div.outputs['Value'], win_mul.inputs[0])
    nt.links.new(fo_div.outputs['Value'], win_mul.inputs[1])

    env_mul = nt.nodes.new('ShaderNodeMath')
    env_mul.operation = 'MULTIPLY'
    nt.links.new(sh_pow.outputs['Value'], env_mul.inputs[0])
    nt.links.new(win_mul.outputs['Value'], env_mul.inputs[1])

    str_mul = nt.nodes.new('ShaderNodeMath')
    str_mul.operation = 'MULTIPLY'
    nt.links.new(env_mul.outputs['Value'], str_mul.inputs[0])
    _dv_keyframe_surge(str_mul.inputs[1], base_strength, flash_strength)

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.interpolation = 'EASE'
    cr.elements[0].position = color_stops[0][0]
    cr.elements[0].color = color_stops[0][1]
    cr.elements[1].position = color_stops[-1][0]
    cr.elements[1].color = color_stops[-1][1]
    for pos, col in color_stops[1:-1]:
        el = cr.elements.new(pos)
        el.color = col
    nt.links.new(t_depth.outputs['Value'], ramp.inputs['Fac'])

    _dv_finish_additive(nt, ramp.outputs['Color'], str_mul.outputs['Value'])
    obj.data.materials.append(mat)
    return obj


_s_off = dv_rng.uniform(0.0, 25.0)
_dv_add_dark_vortex_layer(
    "DarkVortex_Outer", r_near=3.6, r_far=17.0, length=63.0,
    twist_rad=4.8 * _dv_spin_dir, ang_freq=0.60, depth_freq=52.0,
    base_thresh=0.50, flash_thresh=0.45, sharpness=2.4,
    base_strength=3.4, flash_strength=9.0,
    color_stops=[
        (0.00, (0.24, 0.04, 0.52, 1.0)),
        (0.28, (0.03, 0.20, 0.58, 1.0)),
        (0.55, (0.06, 0.45, 0.72, 1.0)),
    ],
    depth_window=(0.00, 0.14, 0.55, 0.74),
    seed_offset=_s_off + 2.3, z_roll=0.0,
    spin_speed=2.2 * _dv_spin_dir, rush_speed=7.0,
)

_dv_add_dark_vortex_layer(
    "DarkVortex_InnerEmber", r_near=3.5, r_far=14.0, length=62.0,
    twist_rad=-4.2 * _dv_spin_dir, ang_freq=0.85, depth_freq=74.0,
    base_thresh=0.49, flash_thresh=0.44, sharpness=2.4,
    base_strength=3.9, flash_strength=10.2,
    color_stops=[
        (0.35, (0.52, 0.05, 0.16, 1.0)),
        (0.65, (0.88, 0.26, 0.06, 1.0)),
        (0.95, (1.00, 0.55, 0.18, 1.0)),
    ],
    depth_window=(0.32, 0.48, 0.90, 0.99),
    seed_offset=_s_off + 7.1, z_roll=0.7,
    spin_speed=-2.7 * _dv_spin_dir, rush_speed=9.0,
)

# 3. Seamless Dual-Conveyor Dim Starfield Outside the Black Eclipse Eye (min_rad = 3.9)
_st_span = 54.0
_st_speed = 16.0
_st_mesh = bpy.data.meshes.new("DvStarsMesh")
_bm = bmesh.new()
_n_dots = 850 if {is_draft} else 1450
_n_strk = 60 if {is_draft} else 100
for _ in range(_n_dots):
    _ang = dv_rng.uniform(0.0, math.tau)
    _rad = dv_rng.uniform(3.9, 26.0)
    _y = dv_rng.uniform(0.0, _st_span)
    _s = dn_s = dv_rng.uniform(0.010, 0.026)
    _cx, _cz = math.cos(_ang) * _rad, math.sin(_ang) * _rad
    _v1 = _bm.verts.new((_cx - _s, _y, _cz))
    _v2 = _bm.verts.new((_cx, _y, _cz - _s))
    _v3 = _bm.verts.new((_cx + _s, _y, _cz))
    _v4 = _bm.verts.new((_cx, _y, _cz + _s))
    _bm.faces.new((_v1, _v2, _v3, _v4))

for _ in range(_n_strk):
    _ang = dv_rng.uniform(0.0, math.tau)
    _rad = dv_rng.uniform(4.2, 24.0)
    _y0 = dv_rng.uniform(0.0, _st_span - 5.0)
    _w = dv_rng.uniform(0.007, 0.015)
    _slen = dv_rng.uniform(1.5, 4.2)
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

_smat = _dv_make_additive_mat("DvStarMat")
_snt = _smat.node_tree
_snt.nodes.clear()
_srgb = _snt.nodes.new('ShaderNodeRGB')
_srgb.outputs[0].default_value = (0.58, 0.72, 0.94, 1.0)
_sem = _dv_finish_additive(_snt, _srgb.outputs[0], 1.65)
_dv_keyframe_surge(_sem.inputs['Strength'], 1.65, 2.75)
_st_mesh.materials.append(_smat)

for _blk in (0, 1):
    _sobj = bpy.data.objects.new(f"DvStarBlock_{{_blk}}", _st_mesh)
    scene.collection.objects.link(_sobj)
    for _f in range(1, total_f + 1):
        _t_sec = (_f - 1) / dv_fps
        _u = ((_t_sec * _st_speed) + _blk * _st_span) % (2.0 * _st_span)
        _sobj.location = (0.0, (_st_span - 4.0) - _u, 0.0)
        _sobj.keyframe_insert('location', frame=_f)

# 4. Subtle High-Speed Camera Micro-Weave & Banking
for _f in range(1, total_f + 1):
    _tau = (_f - 1) / max(1, total_f - 1)
    cam.location = (0.22 * math.sin(_tau * math.tau), -4.0, 0.16 * math.cos(_tau * math.tau * 0.8))
    cam.keyframe_insert('location', frame=_f)
    cam_lens.rotation_euler = (0.0, 0.0, math.radians(12.0 * math.sin(_tau * math.tau)) * _dv_spin_dir)
    cam_lens.keyframe_insert('rotation_euler', frame=_f)
'''
