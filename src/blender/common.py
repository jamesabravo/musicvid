#!/usr/bin/env python3
"""
Common Blender Python scaffolding, shared helper functions,
render settings, layer collections, and compositor post-processing nodes.
"""

def build_prologue(
    width: int,
    height: int,
    fps: int,
    total_frames: int,
    aa_samples: str,
    is_draft: bool,
    scene_type: str,
    clip_index: int,
    seed: int,
    fx_mode: str,
    tau_start: float,
    tau_end: float,
    frames_dir: str,
    bg_image_path: str = "",
) -> str:
    return f'''
import bpy
import bmesh
import math
import mathutils
import mathutils.noise
import os
import random
import sys
import traceback

def _unhandled_exception(exc_type, exc_value, exc_traceback):
    sys.stderr.write("FATAL BLENDER PYTHON ERROR:\\n")
    traceback.print_exception(exc_type, exc_value, exc_traceback, file=sys.stderr)
    sys.stderr.flush()
    sys.exit(1)

sys.excepthook = _unhandled_exception

bpy.ops.wm.read_factory_settings(use_empty=True)

# Scene setup
scene = bpy.context.scene
scene.render.resolution_x = {width}
scene.render.resolution_y = {height}
scene.render.fps = {fps}
scene.frame_start = 1
scene.frame_end = {total_frames}

# Workbench engine for high-speed stylish 3D render (default)
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'MATCAP'
scene.display.shading.color_type = 'OBJECT'
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = 'BOTH'
scene.display.shading.cavity_ridge_factor = 1.15
scene.display.shading.cavity_valley_factor = 1.10
scene.display.shading.show_object_outline = False
scene.display.shading.background_type = 'VIEWPORT'
scene.display.shading.background_color = (0.0, 0.0, 0.0)
# Multi-sample anti-aliasing (optimized for performance and hardware compatibility)
scene.display.render_aa = '{aa_samples}'
scene.display.viewport_aa = '{aa_samples}'

# Layer collections: background celestial bodies (planets, rings, moons, stars)
# are isolated into 'Celestial', and spaceships/foreground elements into 'Foreground',
# ensuring planets never receive unrealistic cast shadows from foreground aircraft.
celestial_col = bpy.data.collections.new("Celestial")
scene.collection.children.link(celestial_col)
foreground_col = bpy.data.collections.new("Foreground")
scene.collection.children.link(foreground_col)

def link_to_celestial(obj):
    if not obj:
        return
    if obj.name not in celestial_col.objects:
        celestial_col.objects.link(obj)
    for c in list(obj.users_collection):
        if c != celestial_col:
            c.objects.unlink(obj)

def link_to_foreground(obj):
    if not obj:
        return
    if obj.name not in foreground_col.objects:
        foreground_col.objects.link(obj)
    for c in list(obj.users_collection):
        if c != foreground_col:
            c.objects.unlink(obj)

def link_hierarchy_to_foreground(root_obj):
    if not root_obj:
        return
    link_to_foreground(root_obj)
    for child in root_obj.children_recursive:
        link_to_foreground(child)

def link_hierarchy_to_celestial(root_obj):
    if not root_obj:
        return
    link_to_celestial(root_obj)
    for child in root_obj.children_recursive:
        link_to_celestial(child)

scene_type = "{scene_type}"
clip_idx = {clip_index}
master_seed = {seed}
c_seed = int((master_seed * 1000003 + clip_idx * 999983) & 0x7FFFFFFF)
total_f = {total_frames}
fx_mode = "{fx_mode}"
tau_start = {float(tau_start):.6f}
tau_end = {float(tau_end):.6f}
space_mode = None
bg_image_path = {bg_image_path!r}

is_starfield_warp = (scene_type == "starfield_warp") or (scene_type == "space" and (clip_idx % 9 == 5))

if scene_type in ("backrooms", "doom", "storymask"):
    # Physically-based point lighting & authentic sector/liminal falloff
    try:
        scene.render.engine = 'BLENDER_EEVEE'
    except Exception:
        scene.render.engine = 'BLENDER_WORKBENCH'
    if hasattr(scene, 'eevee'):
        if hasattr(scene.eevee, 'taa_render_samples'):
            scene.eevee.taa_render_samples = 2 if {is_draft} else 4
        if hasattr(scene.eevee, 'use_raytracing'):
            scene.eevee.use_raytracing = False
        if hasattr(scene.eevee, 'use_shadows'):
            scene.eevee.use_shadows = True

    if scene_type == "doom":
        dm_world = bpy.data.worlds.new("DoomWorld")
        scene.world = dm_world
        if hasattr(dm_world, 'node_tree') and dm_world.node_tree:
            bg_n = dm_world.node_tree.nodes.get('Background')
            if bg_n:
                dm_m_quick = clip_idx % 4
                if dm_m_quick == 1:
                    bg_n.inputs['Color'].default_value = (0.34, 0.44, 0.28, 1.0)
                elif dm_m_quick == 2:
                    bg_n.inputs['Color'].default_value = (0.48, 0.24, 0.18, 1.0)
                elif dm_m_quick == 3:
                    bg_n.inputs['Color'].default_value = (0.34, 0.40, 0.48, 1.0)
                else:
                    bg_n.inputs['Color'].default_value = (0.44, 0.42, 0.38, 1.0)
                bg_n.inputs['Strength'].default_value = 0.15
    else:
        br_world = bpy.data.worlds.new("BackroomsWorld")
        scene.world = br_world
        br_world.use_nodes = True
        if hasattr(br_world, 'node_tree') and br_world.node_tree:
            bg_n = br_world.node_tree.nodes.get('Background')
            if bg_n:
                br_m_quick = clip_idx % 4
                if br_m_quick == 2:
                    bg_n.inputs['Color'].default_value = (0.48, 0.78, 0.86, 1.0)
                    bg_n.inputs['Strength'].default_value = 0.22
                elif br_m_quick == 3:
                    bg_n.inputs['Color'].default_value = (0.64, 0.68, 0.70, 1.0)
                    bg_n.inputs['Strength'].default_value = 0.18
                else:
                    bg_n.inputs['Color'].default_value = (0.82, 0.72, 0.36, 1.0)
                    bg_n.inputs['Strength'].default_value = 0.16

# Half of the renders are 100% full solid 3D renders lit by 1 or 2 simulated Sun light sources (unless pure starfield warp)
# doom, backrooms, turntable, and dedicated EEVEE themes manage their own lighting rigs
_custom_lit_themes = ("doom", "backrooms", "turntable", "wipeout_circuit", "glider_recon", "mainframe_vault", "modular_rack", "storymask", "twist_tunnel", "dark_nebula", "dark_vortex")
is_full_solid_clip = (clip_idx % 2 == 0) and not is_starfield_warp and scene_type not in _custom_lit_themes
num_suns = 1 if (clip_idx % 4 == 0) else 2

# Add Camera Rig (with TRACK_TO constraint) & Child Camera Lens (for forward-axis roll on flythroughs)
cam = bpy.data.objects.new('CameraRig', None)
scene.collection.objects.link(cam)

cam_data = bpy.data.cameras.new('Camera')
cam_lens = bpy.data.objects.new('Camera', cam_data)
scene.collection.objects.link(cam_lens)
cam_lens.parent = cam
cam_lens.location = (0.0, 0.0, 0.0)
scene.camera = cam_lens

# Asymmetrical framing offset and randomized planet positioning
random.seed(c_seed * 93 + 41)
clip_rng = random.Random(c_seed * 179 + 41)

# Diversify planet spatial quadrant: port (-), starboard (+), overhead, underbelly, or off-axis
quadrant_roll = clip_rng.choice(["port", "starboard", "overhead", "underbelly", "diagonal"])
if quadrant_roll == "port":
    offset_x = round(clip_rng.uniform(-11.5, -4.5), 3)
    offset_z = round(clip_rng.uniform(-3.5, 4.5), 3)
elif quadrant_roll == "starboard":
    offset_x = round(clip_rng.uniform(4.5, 11.5), 3)
    offset_z = round(clip_rng.uniform(-3.5, 4.5), 3)
elif quadrant_roll == "overhead":
    offset_x = round(clip_rng.uniform(-6.0, 6.0), 3)
    offset_z = round(clip_rng.uniform(4.5, 9.5), 3)
elif quadrant_roll == "underbelly":
    offset_x = round(clip_rng.uniform(-6.0, 6.0), 3)
    offset_z = round(clip_rng.uniform(-9.5, -4.5), 3)
else:
    offset_x = round(clip_rng.choice([-1, 1]) * clip_rng.uniform(5.0, 9.5), 3)
    offset_z = round(clip_rng.choice([-1, 1]) * clip_rng.uniform(3.0, 7.0), 3)

# Place the planetary system at randomized distance/depth
is_distant_segment = (clip_idx % 5 == 4) or (clip_idx % 4 == 2)
dist_scale = clip_rng.uniform(1.65, 2.45) if is_distant_segment else 1.0
offset_y = round(clip_rng.uniform(6.0, 22.0), 3) if is_distant_segment else round(clip_rng.uniform(-2.0, 8.0), 3)

target = bpy.data.objects.new("CamTarget", None)
scene.collection.objects.link(target)
# Framing target uses rule-of-thirds offset so planets are NOT locked dead-center in the screen
target.location = (offset_x * 0.42, offset_y, offset_z * 0.42)

orbit_pivot = bpy.data.objects.new("OrbitPivot", None)
scene.collection.objects.link(orbit_pivot)
orbit_pivot.location = (offset_x, offset_y, offset_z)

if scene_type not in ("landscape", "synthwave", "vector_arcade", "prismatic", "quantum", "spectrum_city", "note_highway", "turntable", "wipeout_circuit", "glider_recon", "mainframe_vault", "modular_rack", "storymask", "twist_tunnel", "dark_nebula", "dark_vortex"):
    con = cam.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'

# Configure 1 or 2 Simulated Sun Light Sources for Full Solid Renders (1/2 of all clips)
if is_full_solid_clip and scene_type not in _custom_lit_themes:
    random.seed(c_seed * 173 + 29)
    az1 = math.radians(random.choice([-65, -45, 42, 68]))
    el1 = math.radians(random.uniform(22, 46))
    vx1 = round(math.cos(el1) * math.sin(az1), 5)
    vy1 = round(-math.cos(el1) * math.cos(az1), 5)
    vz1 = round(math.sin(el1), 5)

    # Opposite / complementary angle for the second Sun in binary-sun scenes
    az2 = az1 + math.radians(random.uniform(125, 165))
    el2 = math.radians(random.uniform(-32, -14))
    vx2 = round(math.cos(el2) * math.sin(az2), 5)
    vy2 = round(-math.cos(el2) * math.cos(az2), 5)
    vz2 = round(math.sin(el2), 5)

    sun1_palettes = [
        (1.00, 0.93, 0.80),  # G-type Golden White Sun
        (1.00, 0.80, 0.55),  # K-type Amber Giant Sun
        (0.86, 0.94, 1.00),  # F-type Blue-White Sun
    ]
    sun2_palettes = [
        (0.32, 0.68, 1.00),  # B-type Blue Binary Companion Sun
        (1.00, 0.45, 0.28),  # M-type Red/Crimson Companion Sun
        (0.65, 0.45, 1.00),  # Ultraviolet Binary Companion Sun
    ]
    s1_col = random.choice(sun1_palettes)
    s2_col = random.choice(sun2_palettes)

    # Add actual Blender SUN light objects
    sun1_data = bpy.data.lights.new('SunLight_1', type='SUN')
    sun1_data.energy = 4.2
    sun1_data.color = s1_col
    sun1_obj = bpy.data.objects.new('SunLight_1', sun1_data)
    scene.collection.objects.link(sun1_obj)
    sun1_obj.location = (vx1 * 40.0, vy1 * 40.0, vz1 * 40.0)

    if num_suns == 2:
        sun2_data = bpy.data.lights.new('SunLight_2', type='SUN')
        sun2_data.energy = 2.4
        sun2_data.color = s2_col
        sun2_obj = bpy.data.objects.new('SunLight_2', sun2_data)
        scene.collection.objects.link(sun2_obj)
        sun2_obj.location = (vx2 * 40.0, vy2 * 40.0, vz2 * 40.0)

    # Write world-space 1-Sun or 2-Sun StudioLight definition for directional solar terminator & cast shadows
    s2_flag = 1 if num_suns == 2 else 0
    sl_path = "{frames_dir}/solar_rig.sl"
    sl_text = f"""version 1
light_ambient.x 0.045000
light_ambient.y 0.050000
light_ambient.z 0.068000
light[0].flag 1
light[0].smooth 0.065000
light[0].col.x {{s1_col[0]:.6f}}
light[0].col.y {{s1_col[1]:.6f}}
light[0].col.z {{s1_col[2]:.6f}}
light[0].spec.x {{min(1.0, s1_col[0] * 0.92):.6f}}
light[0].spec.y {{min(1.0, s1_col[1] * 0.92):.6f}}
light[0].spec.z {{min(1.0, s1_col[2] * 0.92):.6f}}
light[0].vec.x {{vx1:.6f}}
light[0].vec.y {{vy1:.6f}}
light[0].vec.z {{vz1:.6f}}
light[1].flag {{s2_flag}}
light[1].smooth 0.110000
light[1].col.x {{s2_col[0] * 0.78:.6f}}
light[1].col.y {{s2_col[1] * 0.78:.6f}}
light[1].col.z {{s2_col[2] * 0.78:.6f}}
light[1].spec.x {{s2_col[0] * 0.85:.6f}}
light[1].spec.y {{s2_col[1] * 0.85:.6f}}
light[1].spec.z {{s2_col[2] * 0.85:.6f}}
light[1].vec.x {{vx2:.6f}}
light[1].vec.y {{vy2:.6f}}
light[1].vec.z {{vz2:.6f}}
light[2].flag 0
light[2].smooth 0.200000
light[2].col.x 0.000000
light[2].col.y 0.000000
light[2].col.z 0.000000
light[2].spec.x 0.000000
light[2].spec.y 0.000000
light[2].spec.z 0.000000
light[2].vec.x 0.000000
light[2].vec.y 0.000000
light[2].vec.z 1.000000
light[3].flag 0
light[3].smooth 0.200000
light[3].col.x 0.000000
light[3].col.y 0.000000
light[3].col.z 0.000000
light[3].spec.x 0.000000
light[3].spec.y 0.000000
light[3].spec.z 0.000000
light[3].vec.x 0.000000
light[3].vec.y 0.000000
light[3].vec.z 1.000000
"""
    with open(sl_path, "w") as sl_f:
        sl_f.write(sl_text)
    sl_loaded = bpy.context.preferences.studio_lights.load(sl_path, type='STUDIO')
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.studio_light = sl_loaded.name
    scene.display.shading.use_world_space_lighting = True
    scene.display.shading.studiolight_intensity = 1.28
    scene.display.shading.show_specular_highlight = True
    scene.display.shading.show_shadows = True
    scene.display.shading.shadow_intensity = 0.82 if num_suns == 1 else 0.68
    scene.display.light_direction = (vx1, vy1, vz1)
    scene.display.shadow_focus = 0.90
    scene.display.shading.cavity_ridge_factor = 0.95
    scene.display.shading.cavity_valley_factor = 0.95
else:
    # Add Sun Light for hybrid wireframe + solid polygon clips (unless pure starfield warp or custom-lit EEVEE theme)
    if not is_starfield_warp and scene_type not in _custom_lit_themes:
        light_data = bpy.data.lights.new('Light', type='SUN')
        light_data.energy = 2.8
        light_obj = bpy.data.objects.new('Light', light_data)
        scene.collection.objects.link(light_obj)
        light_obj.location = (5, -6, 7)

palettes = [
    (0.0, 0.95, 1.0),   # Electric Cyan
    (1.0, 0.15, 0.7),   # Neon Magenta
    (1.0, 0.8, 0.15),   # Synthwave Amber
    (0.1, 1.0, 0.5),    # Matrix Emerald
    (0.75, 0.2, 1.0),   # Ultraviolet
    (0.9, 0.95, 1.0),   # Cyber White
]

# Random 3D Clip Speed Multipliers:
# Ranges from very slow (0.14x, 0.24x), medium-slow (0.38x, 0.52x, 0.68x), to normal/fast (0.85x, 1.0x max)
speed_multipliers = [0.14, 0.24, 0.38, 0.52, 0.68, 0.85, 1.0]
random.seed(c_seed * 131 + 17)
speed_factor = random.choice(speed_multipliers)

def get_random_color(seed_val):
    random.seed(seed_val)
    h = random.random()
    s = random.uniform(0.72, 1.0)
    v = random.uniform(0.88, 1.0)
    i = int(h * 6.0) % 6
    f = (h * 6.0) - int(h * 6.0)
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    if i == 0: r, g, b = v, t, p
    elif i == 1: r, g, b = q, v, p
    elif i == 2: r, g, b = p, v, t
    elif i == 3: r, g, b = p, q, v
    elif i == 4: r, g, b = t, p, v
    else: r, g, b = v, p, q
    return (round(r, 3), round(g, 3), round(b, 3), 1.0)

# Half of the renders (is_full_solid_clip) are 100% full solid renders;
# on the other half, mix rendered 3D polygons alongside wireframe objects
has_solid_poly_clip = is_full_solid_clip or (clip_idx % 3 != 0)

def apply_wireframe_style(obj, seed_val, force_pure_wire=False, force_solid_poly=False):
    """
    Applies one of three 3D styles to obj:
      1. Full Solid 3D Render (on 1/2 of all clips, `is_full_solid_clip == True`, every object is 100% solid
         lit by 1 or 2 Sun light sources with no wireframes at all; on hybrid clips, selected objects are
         rendered polygons optionally with a contrasting wireframe edge cage).
      2. Pure polygon-free edge-curve wireframe (converted to CURVE with bevel_depth).
      3. 3D Wireframe modifier cage.
    """
    random.seed(seed_val)
    if is_full_solid_clip:
        if obj.data and len(obj.data.polygons) > 0:
            obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
            obj.data.update()
        return "FULL_SOLID"

    is_solid_poly = force_solid_poly or (has_solid_poly_clip and not force_pure_wire and (random.random() < 0.38))
    if is_solid_poly:
        if obj.data and len(obj.data.polygons) > 0:
            obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
            obj.data.update()
        # On 50% of rendered-polygon objects in hybrid clips, add a subtle contrasting wireframe edge cage
        if random.random() < 0.50:
            wire_mesh = obj.data.copy()
            wire_obj = bpy.data.objects.new(obj.name + "_WireCage", wire_mesh)
            scene.collection.objects.link(wire_obj)
            wire_obj.parent = obj
            wire_obj.color = get_random_color(seed_val + 53)
            w_mod = wire_obj.modifiers.new('W_Overlay', 'WIREFRAME')
            w_mod.use_replace = True
            w_mod.use_even_offset = False
            w_mod.thickness = round(random.uniform(0.009, 0.016), 4)
        return "SOLID_POLY"

    is_pure_wire = force_pure_wire or (random.random() < 0.60)
    if is_pure_wire:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.delete(type='ONLY_FACE')
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.convert(target='CURVE')
        obj.data.bevel_depth = round(random.uniform(0.006, 0.011), 4)
        obj.data.bevel_resolution = 1
        obj.select_set(False)
        return None
    else:
        mod = obj.modifiers.new('W', 'WIREFRAME')
        mod.use_replace = True
        mod.use_even_offset = False
        mod.use_crease = False
        mod.thickness = round(random.uniform(0.014, 0.032), 4)
        if obj.data and len(obj.data.polygons) > 0:
            obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        return mod

def _get_action_fcurves(action):
    """Returns fcurves for both Blender 4.x (action.fcurves) and Blender 5.x (channelbags)."""
    if hasattr(action, "fcurves"):
        return action.fcurves
    if hasattr(action, "layers"):
        fcs = []
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    fcs.extend(getattr(cb, "fcurves", []))
        return fcs
    return []

def keyframe_ease_in(obj, data_path, start_val, end_val):
    """
    Animates obj.<data_path> starting off slowly from rest at frame 1 (flat horizontal Bezier tangent)
    and smoothly accelerating into a continuous forward motion through frame total_f (never reversing).
    """
    setattr(obj, data_path, start_val)
    obj.keyframe_insert(data_path, frame=1)
    setattr(obj, data_path, end_val)
    obj.keyframe_insert(data_path, frame=total_f)
    if obj.animation_data and obj.animation_data.action:
        for fc in _get_action_fcurves(obj.animation_data.action):
            if len(fc.keyframe_points) >= 2:
                kp0 = fc.keyframe_points[0]
                kp1 = fc.keyframe_points[-1]
                kp0.interpolation = 'BEZIER'
                kp0.handle_left_type = 'FREE'
                kp0.handle_right_type = 'FREE'
                # Gentle ease-in over the first 22% of frames so motion starts off smoothly and builds up clearly
                kp0.handle_left = (kp0.co.x - total_f * 0.1, kp0.co.y)
                kp0.handle_right = (kp0.co.x + total_f * 0.22, kp0.co.y)
                kp1.interpolation = 'BEZIER'
                kp1.handle_left_type = 'VECTOR'
                kp1.handle_right_type = 'VECTOR'
            fc.update()

def add_planet_or_moon(radius, location, seed_val, is_uv=False, subdivisions=2, force_pure_wire=False, force_solid_poly=False, spin_deg=140.0):
    """
    Creates a spherical planet or moon:
      - When viewed as solid polygons: uses high vertex density (64-96 segments UV sphere or subd 4-5 icosphere)
        and smooth shading so you never see polygonal faceting or jaggies.
      - When viewed as wireframe: uses clean geometric grid density for glowing vector lines.
    """
    random.seed(seed_val)
    will_be_solid = is_full_solid_clip or force_solid_poly or (has_solid_poly_clip and not force_pure_wire and (random.random() < 0.38))
    random.seed(seed_val)

    if will_be_solid:
        # High vertex resolution for solid polygon viewing: silky smooth curvature without polygonal jaggies
        if is_uv:
            segs = 96 if radius >= 1.4 else (64 if radius >= 0.7 else 48)
            rings = 48 if radius >= 1.4 else (32 if radius >= 0.7 else 24)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=location)
        else:
            subd = 5 if radius >= 1.4 else (4 if radius >= 0.7 else 3)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subd, radius=radius, location=location)
    else:
        # Wireframe mode: clean geometric grid density
        if is_uv:
            segs = 32 if radius >= 1.2 else 20
            rings = 16 if radius >= 1.2 else 10
            bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=location)
        else:
            subd = max(2, subdivisions) if radius >= 0.7 else max(1, subdivisions - 1)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subd, radius=radius, location=location)

    body = bpy.context.active_object
    body.rotation_mode = 'ZYX'
    apply_wireframe_style(body, seed_val, force_pure_wire=force_pure_wire, force_solid_poly=force_solid_poly)
    body.color = get_random_color(seed_val + 7)
    random.seed(seed_val + 19)
    tilt_x = math.radians(random.uniform(-28, 28))
    tilt_y = math.radians(random.uniform(-28, 28))
    spin_dir = 1 if (seed_val % 2 == 0) else -1
    keyframe_ease_in(
        body, 'rotation_euler',
        (tilt_x, tilt_y, 0.0),
        (tilt_x, tilt_y, math.radians(spin_deg * speed_factor * spin_dir))
    )
    link_hierarchy_to_celestial(body)
    return body

def add_flat_planetary_ring(inner_radius, outer_radius, location, tilt_deg, seed_val, bands=None, force_pure_wire=False, force_solid_poly=False, spin_deg=75.0, radial_steps=2):
    """
    Creates a realistic flat planetary ring system (like Saturn's planar rings):
      - Multi-band flat planar discs with division gaps (Cassini division)
      - Concentric radial track subdivisions for fine groove detail
      - Rotates smoothly on polar axis with keyframed ease-in
      - Full solid shaded or glowing vector wireframe
    """
    rnd = random.Random(seed_val)
    span = outer_radius - inner_radius
    if bands is None:
        if span < 0.6:
            bands = [(inner_radius, outer_radius)]
        elif rnd.random() < 0.5:
            # 2-band system with Cassini division
            b1_end = round(inner_radius + span * rnd.uniform(0.52, 0.62), 3)
            gap = round(span * rnd.uniform(0.07, 0.12), 3)
            b2_start = round(b1_end + gap, 3)
            bands = [(inner_radius, b1_end), (b2_start, outer_radius)]
        else:
            # 3-band system (inner C-ring, main B-ring, Cassini gap, outer A-ring, thin F-ring)
            b1_end = round(inner_radius + span * rnd.uniform(0.24, 0.32), 3)
            gap1 = round(span * rnd.uniform(0.04, 0.07), 3)
            b2_start = round(b1_end + gap1, 3)
            b2_end = round(b2_start + span * rnd.uniform(0.38, 0.46), 3)
            gap2 = round(span * rnd.uniform(0.06, 0.10), 3)
            b3_start = round(b2_end + gap2, 3)
            bands = [(inner_radius, b1_end), (b2_start, b2_end), (b3_start, outer_radius)]

    bm = bmesh.new()
    n_segs = 96 if outer_radius >= 3.5 else 72
    r_steps = max(2, radial_steps)

    for r_in, r_out in bands:
        r_step = (r_out - r_in) / r_steps
        ring_verts = []
        for s in range(r_steps + 1):
            curr_r = r_in + s * r_step
            row = [bm.verts.new((curr_r * math.cos(2.0 * math.pi * i / n_segs), curr_r * math.sin(2.0 * math.pi * i / n_segs), 0.0)) for i in range(n_segs)]
            ring_verts.append(row)
        for s in range(r_steps):
            for i in range(n_segs):
                i_next = (i + 1) % n_segs
                bm.faces.new((ring_verts[s][i], ring_verts[s+1][i], ring_verts[s+1][i_next], ring_verts[s][i_next]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("FlatRingMesh_" + str(seed_val))
    bm.to_mesh(mesh)
    bm.free()

    ring_obj = bpy.data.objects.new("FlatRing_" + str(seed_val), mesh)
    celestial_col.objects.link(ring_obj)
    ring_obj.location = location
    ring_obj.rotation_mode = 'ZYX'

    apply_wireframe_style(ring_obj, seed_val, force_pure_wire=force_pure_wire, force_solid_poly=force_solid_poly)
    ring_obj.color = get_random_color(seed_val + 13)

    rx = math.radians(tilt_deg[0])
    ry = math.radians(tilt_deg[1])
    spin_dir = 1 if (seed_val % 2 == 0) else -1
    keyframe_ease_in(
        ring_obj, 'rotation_euler',
        (rx, ry, 0.0),
        (rx, ry, math.radians(spin_deg * speed_factor * spin_dir))
    )
    link_hierarchy_to_celestial(ring_obj)
    return ring_obj

def add_planetary_ring(major_radius, minor_radius, location, tilt_deg, seed_val, force_pure_wire=True, force_solid_poly=False, spin_deg=110.0, ring_type="flat"):
    """Creates a planetary ring system around a planet. Defaults to realistic flat planar rings."""
    if ring_type == "flat":
        inner_r = max(0.4, round(major_radius - minor_radius * 3.5, 3))
        outer_r = round(major_radius + minor_radius * 6.5, 3)
        return add_flat_planetary_ring(
            inner_r, outer_r, location, tilt_deg, seed_val,
            force_pure_wire=force_pure_wire, force_solid_poly=force_solid_poly, spin_deg=spin_deg
        )
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_radius,
        minor_radius=minor_radius,
        major_segments=32,
        minor_segments=6,
        location=location
    )
    ring = bpy.context.active_object
    ring.rotation_mode = 'ZYX'
    apply_wireframe_style(ring, seed_val, force_pure_wire=force_pure_wire, force_solid_poly=force_solid_poly)
    ring.color = get_random_color(seed_val + 13)
    rx = math.radians(tilt_deg[0])
    ry = math.radians(tilt_deg[1])
    keyframe_ease_in(
        ring, 'rotation_euler',
        (rx, ry, 0.0),
        (rx, ry, math.radians(spin_deg * speed_factor))
    )
    link_hierarchy_to_celestial(ring)
    return ring

def make_starfield(count=5200, min_dist=28.0, max_dist=85.0, corridor_mode=False, seed=42):
    """
    Generates a multi-layered 360-degree 3D spherical starfield with:
      - Closer foreground/near-field stars for strong 3D depth parallax
      - Mid-range stars
      - Dense deep-background stars
    """
    random.seed(seed)
    if bg_image_path and not is_starfield_warp:
        count = max(120, int(count * 0.25))
    bm_hi = bmesh.new()
    bmesh.ops.create_icosphere(bm_hi, subdivisions=2, radius=1.0)
    hi_verts = [(v.co.x, v.co.y, v.co.z) for v in bm_hi.verts]
    hi_faces = [tuple(v.index for v in f.verts) for f in bm_hi.faces]
    bm_hi.free()

    bm_lo = bmesh.new()
    bmesh.ops.create_icosphere(bm_lo, subdivisions=1, radius=1.0)
    lo_verts = [(v.co.x, v.co.y, v.co.z) for v in bm_lo.verts]
    lo_faces = [tuple(v.index for v in f.verts) for f in bm_lo.faces]
    bm_lo.free()

    mesh = bpy.data.meshes.new('Starfield')
    stars_obj = bpy.data.objects.new('Starfield', mesh)
    celestial_col.objects.link(stars_obj)
    stars_obj.color = (0.96, 0.98, 1.0, 1.0)

    verts, faces = [], []
    v_offset = 0
    n_hi = len(hi_verts)
    n_lo = len(lo_verts)

    for i in range(count):
        if corridor_mode and i < count // 4:
            x = random.uniform(-20.0, 20.0)
            y = random.uniform(-22.0, 70.0)
            z = random.uniform(-14.0, 14.0)
            if (x - offset_x * 0.25)**2 + (z - offset_z * 0.25)**2 < 6.0:
                continue
            r = math.sqrt(x*x + y*y + z*z)
            s = random.uniform(0.018, 0.052)
            use_hi = True
        else:
            u = random.uniform(-1.0, 1.0)
            theta = random.uniform(0.0, 2.0 * math.pi)
            sin_p = math.sqrt(max(0.0, 1.0 - u * u))

            depth_roll = random.random()
            if depth_roll < 0.14:
                r = random.uniform(4.5, 14.0)
                s = random.uniform(0.015, 0.036)
                use_hi = True
            elif depth_roll < 0.36:
                r = random.uniform(14.0, min_dist)
                s = random.uniform(0.024, 0.058)
                use_hi = True
            else:
                r = random.uniform(min_dist, max_dist)
                s = random.uniform(0.032, 0.115) * ((r / 38.0) ** 0.62)
                use_hi = (r < 46.0 or s > 0.085)

            # Center starfield sphere around camera viewing origin so stars surround viewer in all 360° directions
            x = r * sin_p * math.cos(theta)
            y = (offset_y * 0.3) + r * sin_p * math.sin(theta)
            z = r * u

        u_verts = hi_verts if use_hi else lo_verts
        u_faces = hi_faces if use_hi else lo_faces
        n_v = n_hi if use_hi else n_lo

        for ux, uy, uz in u_verts:
            verts.append((x + ux * s, y + uy * s, z + uz * s))
        for f in u_faces:
            faces.append((f[0] + v_offset, f[1] + v_offset, f[2] + v_offset))
        v_offset += n_v

    mesh.from_pydata(verts, [], faces)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.update()
    return stars_obj

def make_warp_starfield(count=7200, travel_dist=260.0, seed=42):
    """
    Generates a dense, multi-colored forward travel star corridor specifically designed for
    high-speed starship acceleration, flythroughs, and barrel rolls.
    Batches stars into realistic white, ice cyan, and amber spectral types.
    """
    random.seed(seed)
    if bg_image_path and not is_starfield_warp:
        count = max(120, int(count * 0.25))
    bm_hi = bmesh.new()
    bmesh.ops.create_icosphere(bm_hi, subdivisions=2, radius=1.0)
    hi_verts = [(v.co.x, v.co.y, v.co.z) for v in bm_hi.verts]
    hi_faces = [tuple(v.index for v in f.verts) for f in bm_hi.faces]
    bm_hi.free()

    bm_lo = bmesh.new()
    bmesh.ops.create_icosphere(bm_lo, subdivisions=1, radius=1.0)
    lo_verts = [(v.co.x, v.co.y, v.co.z) for v in bm_lo.verts]
    lo_faces = [tuple(v.index for v in f.verts) for f in bm_lo.faces]
    bm_lo.free()

    star_batches = [
        ('Starfield_White', (1.0, 1.0, 1.0, 1.0), int(count * 0.68)),
        ('Starfield_Cyan', (0.82, 0.94, 1.0, 1.0), int(count * 0.22)),
        ('Starfield_Amber', (1.0, 0.88, 0.74, 1.0), int(count * 0.10)),
    ]

    created_objs = []
    for name, col, num_stars in star_batches:
        mesh = bpy.data.meshes.new(name)
        obj = bpy.data.objects.new(name, mesh)
        celestial_col.objects.link(obj)
        obj.color = col
        created_objs.append(obj)

        verts, faces = [], []
        v_offset = 0
        for _ in range(num_stars):
            roll = random.random()
            if roll < 0.36:
                # Near-field canopy flyby stars
                x = random.uniform(-14.5, 14.5)
                z = random.uniform(-10.0, 10.0)
                if x*x + z*z < 0.52:
                    continue
                y = random.uniform(-35.0, travel_dist + 120.0)
                s = random.uniform(0.024, 0.058)
                u_verts, u_faces = hi_verts, hi_faces
            elif roll < 0.75:
                # Mid-range corridor stars
                x = random.uniform(-45.0, 45.0)
                z = random.uniform(-32.0, 32.0)
                y = random.uniform(-35.0, travel_dist + 160.0)
                s = random.uniform(0.040, 0.095)
                u_verts, u_faces = hi_verts, hi_faces
            else:
                # Deep peripheral celestial backdrop stars
                x = random.uniform(-135.0, 135.0)
                z = random.uniform(-95.0, 95.0)
                y = random.uniform(-45.0, travel_dist + 220.0)
                s = random.uniform(0.075, 0.170)
                u_verts, u_faces = lo_verts, lo_faces

            n_v = len(u_verts)
            for vx, vy, vz in u_verts:
                verts.append((x + vx * s, y + vy * s, z + vz * s))
            for f in u_faces:
                faces.append((f[0] + v_offset, f[1] + v_offset, f[2] + v_offset))
            v_offset += n_v

        mesh.from_pydata(verts, [], faces)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        mesh.update()

    return created_objs

def make_trippy_starfield(count=6800, mode="spiral_corridor", travel_dist=300.0, seed=42):
    """
    Generates a dense multi-spectral psychedelic starfield with 6 vibrant neon colorways:
    Electric Magenta, Neon Cyan, Acid Lime, Solar Amber, Ultraviolet Violet, Pure Radiant White.
    Supports logarithmic spiral corridor, inward swirling vortex whirlpool, and 360-degree celestial sphere.
    """
    random.seed(seed)
    if bg_image_path and not is_starfield_warp:
        count = max(120, int(count * 0.25))
    star_palettes = [
        ("TrippyStar_Magenta", (1.0, 0.12, 0.65, 1.0), 0.22),
        ("TrippyStar_Cyan",    (0.05, 0.95, 1.0, 1.0),  0.25),
        ("TrippyStar_Lime",    (0.40, 1.0, 0.15, 1.0),  0.18),
        ("TrippyStar_Amber",   (1.0, 0.85, 0.15, 1.0),  0.15),
        ("TrippyStar_Violet",  (0.75, 0.20, 1.0, 1.0),  0.10),
        ("TrippyStar_White",   (1.0, 1.0, 1.0, 1.0),    0.10),
    ]

    bm_hi = bmesh.new()
    bmesh.ops.create_icosphere(bm_hi, subdivisions=1, radius=1.0)
    hi_verts = [(v.co.x, v.co.y, v.co.z) for v in bm_hi.verts]
    hi_faces = [tuple(v.index for v in f.verts) for f in bm_hi.faces]
    bm_hi.free()

    created_objs = []
    for name, col, frac in star_palettes:
        num_stars = int(count * frac)
        mesh = bpy.data.meshes.new(name)
        obj = bpy.data.objects.new(name, mesh)
        celestial_col.objects.link(obj)
        obj.color = col
        created_objs.append(obj)

        verts, faces = [], []
        v_offset = 0
        n_v = len(hi_verts)

        for _ in range(num_stars):
            if mode == "spiral_corridor":
                theta = random.uniform(0.0, 16.0 * math.pi)
                arm = random.choice([0, 1, 2, 3])
                theta_arm = theta + arm * (math.pi / 2.0)
                r_base = 3.5 + 0.85 * theta
                r = max(0.5, r_base + random.gauss(0, 2.0))
                x = r * math.cos(theta_arm)
                z = r * math.sin(theta_arm)
                y = random.uniform(-20.0, travel_dist)
                s = random.uniform(0.035, 0.095) * (1.0 + math.sqrt(r / 25.0))

            elif mode == "spherical_whirlpool":
                u = random.uniform(-1.0, 1.0)
                phi = math.asin(u)
                theta = random.uniform(0.0, 2.0 * math.pi)
                r = random.uniform(8.0, 85.0)
                twist = 4.5 * math.log(r + 1.0)
                x = r * math.cos(phi) * math.cos(theta + twist)
                y = r * math.cos(phi) * math.sin(theta + twist)
                z = r * math.sin(phi)
                s = random.uniform(0.030, 0.085) * ((r / 35.0)**0.6)

            else: # 360 degree chromatic sphere
                u = random.uniform(-1.0, 1.0)
                theta = random.uniform(0.0, 2.0 * math.pi)
                sin_p = math.sqrt(max(0.0, 1.0 - u * u))
                r = random.uniform(12.0, 95.0)
                x = r * sin_p * math.cos(theta)
                y = r * sin_p * math.sin(theta)
                z = r * u
                s = random.uniform(0.032, 0.110)

            for vx, vy, vz in hi_verts:
                verts.append((x + vx * s, y + vy * s, z + vz * s))
            for f in hi_faces:
                faces.append((f[0] + v_offset, f[1] + v_offset, f[2] + v_offset))
            v_offset += n_v

        mesh.from_pydata(verts, [], faces)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        mesh.update()

    return created_objs

def add_procedural_spaceship(name_prefix="Ship", location=(0,0,0), rotation=(0,0,0), scale=(1,1,1), seed_val=101, primary_col=None, accent_col=None, engine_col=None, is_wireframe=False):
    """
    Creates a detailed procedural sci-fi starfighter hierarchy:
      - Main Root Empty (for animation, stretch, and movement)
      - Sleek Delta-Wing Hull with angular chine edges and ventral keel
      - Cockpit Canopy with tinted canopy glass
      - Twin canted vertical stabilizer fins
      - Twin aft engine thruster bells with radiant aperture light emitters (no mesh plumes)
    Supports both full solid 3D shaded starfighters and glowing 3D vector wireframe starfighters.
    All child objects are parented to ship_root.
    Returns ship_root and list of engine light emitter objects.
    """
    ship_root = bpy.data.objects.new(name_prefix + "_Root", None)
    scene.collection.objects.link(ship_root)
    ship_root.location = location
    ship_root.rotation_euler = rotation
    ship_root.scale = scale

    prim_c = primary_col or get_random_color(seed_val + 5)
    acc_c = accent_col or get_random_color(seed_val + 17)
    eng_c = engine_col or (0.1, 0.95, 1.0, 1.0)

    # Main Hull
    bm = bmesh.new()
    v_nose = bm.verts.new((0.0, 3.2, 0.0))
    v_spine_front = bm.verts.new((0.0, 1.4, 0.52))
    v_spine_mid = bm.verts.new((0.0, -0.4, 0.58))
    v_spine_aft = bm.verts.new((0.0, -2.8, 0.22))
    v_keel_front = bm.verts.new((0.0, 1.0, -0.35))
    v_keel_mid = bm.verts.new((0.0, -0.8, -0.42))
    v_keel_aft = bm.verts.new((0.0, -2.8, -0.25))

    v_nose_sh_l = bm.verts.new((-0.45, 1.6, 0.18))
    v_sh_mid_l = bm.verts.new((-0.85, -0.4, 0.22))
    v_sh_aft_l = bm.verts.new((-0.80, -2.8, 0.15))
    v_belly_sh_l = bm.verts.new((-0.50, 1.2, -0.18))
    v_belly_mid_l = bm.verts.new((-0.80, -0.5, -0.20))
    v_belly_aft_l = bm.verts.new((-0.75, -2.8, -0.15))
    v_wing_tip_l = bm.verts.new((-2.85, -2.1, 0.15))
    v_wing_trail_l = bm.verts.new((-2.60, -2.75, 0.12))
    v_wing_root_trail_l = bm.verts.new((-0.95, -2.85, 0.10))

    v_nose_sh_r = bm.verts.new((0.45, 1.6, 0.18))
    v_sh_mid_r = bm.verts.new((0.85, -0.4, 0.22))
    v_sh_aft_r = bm.verts.new((0.80, -2.8, 0.15))
    v_belly_sh_r = bm.verts.new((0.50, 1.2, -0.18))
    v_belly_mid_r = bm.verts.new((0.80, -0.5, -0.20))
    v_belly_aft_r = bm.verts.new((0.75, -2.8, -0.15))
    v_wing_tip_r = bm.verts.new((2.85, -2.1, 0.15))
    v_wing_trail_r = bm.verts.new((2.60, -2.75, 0.12))
    v_wing_root_trail_r = bm.verts.new((0.95, -2.85, 0.10))

    def add_f(*verts):
        try: return bm.faces.new(verts)
        except ValueError: return None

    add_f(v_nose, v_nose_sh_l, v_spine_front)
    add_f(v_nose, v_spine_front, v_nose_sh_r)
    add_f(v_spine_front, v_nose_sh_l, v_sh_mid_l, v_spine_mid)
    add_f(v_spine_front, v_spine_mid, v_sh_mid_r, v_nose_sh_r)
    add_f(v_spine_mid, v_sh_mid_l, v_sh_aft_l, v_spine_aft)
    add_f(v_spine_mid, v_spine_aft, v_sh_aft_r, v_sh_mid_r)

    add_f(v_nose, v_keel_front, v_belly_sh_l)
    add_f(v_nose, v_belly_sh_r, v_keel_front)
    add_f(v_keel_front, v_keel_mid, v_belly_mid_l, v_belly_sh_l)
    add_f(v_keel_front, v_belly_sh_r, v_belly_mid_r, v_keel_mid)
    add_f(v_keel_mid, v_keel_aft, v_belly_aft_l, v_belly_mid_l)
    add_f(v_keel_mid, v_belly_mid_r, v_belly_aft_r, v_keel_aft)

    add_f(v_nose, v_belly_sh_l, v_nose_sh_l)
    add_f(v_nose, v_nose_sh_r, v_belly_sh_r)
    add_f(v_nose_sh_l, v_belly_sh_l, v_belly_mid_l, v_sh_mid_l)
    add_f(v_nose_sh_r, v_sh_mid_r, v_belly_mid_r, v_belly_sh_r)

    add_f(v_nose_sh_l, v_sh_mid_l, v_wing_tip_l)
    add_f(v_belly_sh_l, v_wing_tip_l, v_belly_mid_l)
    add_f(v_sh_mid_l, v_wing_root_trail_l, v_wing_trail_l, v_wing_tip_l)
    add_f(v_belly_mid_l, v_wing_tip_l, v_wing_trail_l, v_wing_root_trail_l)
    add_f(v_wing_trail_l, v_wing_root_trail_l, v_sh_aft_l)

    add_f(v_nose_sh_r, v_wing_tip_r, v_sh_mid_r)
    add_f(v_belly_sh_r, v_belly_mid_r, v_wing_tip_r)
    add_f(v_sh_mid_r, v_wing_tip_r, v_wing_trail_r, v_wing_root_trail_r)
    add_f(v_belly_mid_r, v_wing_root_trail_r, v_wing_trail_r, v_wing_tip_r)
    add_f(v_wing_trail_r, v_sh_aft_r, v_wing_root_trail_r)

    add_f(v_spine_aft, v_sh_aft_l, v_belly_aft_l, v_keel_aft)
    add_f(v_spine_aft, v_keel_aft, v_belly_aft_r, v_sh_aft_r)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hull_mesh = bpy.data.meshes.new(name_prefix + "_HullMesh")
    bm.to_mesh(hull_mesh)
    bm.free()

    hull_obj = bpy.data.objects.new(name_prefix + "_Hull", hull_mesh)
    scene.collection.objects.link(hull_obj)
    hull_obj.parent = ship_root
    hull_obj.color = prim_c
    if is_wireframe:
        hw_mod = hull_obj.modifiers.new('Wire', 'WIREFRAME')
        hw_mod.use_replace = True
        hw_mod.use_even_offset = True
        hw_mod.thickness = 0.032
    else:
        apply_wireframe_style(hull_obj, seed_val, force_solid_poly=True)

    # Canopy
    c_bm = bmesh.new()
    cv_front = c_bm.verts.new((0.0, 1.35, 0.54))
    cv_peak = c_bm.verts.new((0.0, 0.40, 0.78))
    cv_aft = c_bm.verts.new((0.0, -0.65, 0.62))
    cv_side_l = c_bm.verts.new((-0.26, 0.15, 0.52))
    cv_side_r = c_bm.verts.new((0.26, 0.15, 0.52))
    c_bm.faces.new((cv_front, cv_side_l, cv_peak))
    c_bm.faces.new((cv_front, cv_peak, cv_side_r))
    c_bm.faces.new((cv_peak, cv_side_l, cv_aft))
    c_bm.faces.new((cv_peak, cv_aft, cv_side_r))
    c_bm.faces.new((cv_front, cv_side_r, cv_aft, cv_side_l))
    bmesh.ops.recalc_face_normals(c_bm, faces=c_bm.faces)
    canopy_mesh = bpy.data.meshes.new(name_prefix + "_CanopyMesh")
    c_bm.to_mesh(canopy_mesh)
    c_bm.free()
    canopy_obj = bpy.data.objects.new(name_prefix + "_Canopy", canopy_mesh)
    scene.collection.objects.link(canopy_obj)
    canopy_obj.parent = ship_root
    canopy_obj.color = acc_c
    if is_wireframe:
        cw_mod = canopy_obj.modifiers.new('Wire', 'WIREFRAME')
        cw_mod.use_replace = True
        cw_mod.use_even_offset = True
        cw_mod.thickness = 0.026
    else:
        apply_wireframe_style(canopy_obj, seed_val + 3, force_solid_poly=True)

    # Twin canted vertical fins
    for side, x_sign in [("L", -1), ("R", 1)]:
        f_bm = bmesh.new()
        f_root_f = f_bm.verts.new((x_sign * 1.3, -1.2, 0.15))
        f_root_a = f_bm.verts.new((x_sign * 1.6, -2.6, 0.12))
        f_tip_f = f_bm.verts.new((x_sign * 1.8, -2.0, 0.85))
        f_tip_a = f_bm.verts.new((x_sign * 2.0, -2.7, 0.75))
        f_bm.faces.new((f_root_f, f_tip_f, f_tip_a, f_root_a))
        bmesh.ops.recalc_face_normals(f_bm, faces=f_bm.faces)
        fin_mesh = bpy.data.meshes.new(name_prefix + "_Fin_" + side + "Mesh")
        f_bm.to_mesh(fin_mesh)
        f_bm.free()
        fin_obj = bpy.data.objects.new(name_prefix + "_Fin_" + side, fin_mesh)
        scene.collection.objects.link(fin_obj)
        fin_obj.parent = ship_root
        fin_obj.color = prim_c
        if is_wireframe:
            fw_mod = fin_obj.modifiers.new('Wire', 'WIREFRAME')
            fw_mod.use_replace = True
            fw_mod.use_even_offset = True
            fw_mod.thickness = 0.026
        else:
            apply_wireframe_style(fin_obj, seed_val + 7, force_solid_poly=True)

    # Dual engines with radiant aft light emitters (no mesh plumes)
    light_objs = []
    for side, x_off in [("L", -0.42), ("R", 0.42)]:
        # Cylindrical engine nozzle bell
        bpy.ops.mesh.primitive_cylinder_add(radius=0.20, depth=0.55, location=(x_off, -2.85, 0.0))
        eng = bpy.context.active_object
        eng.name = name_prefix + "_Eng_" + side
        eng.parent = ship_root
        eng.rotation_euler = (math.radians(90), 0, 0)
        eng.color = (0.24, 0.28, 0.34, 1.0) if not is_wireframe else prim_c
        if is_wireframe:
            ew_mod = eng.modifiers.new('Wire', 'WIREFRAME')
            ew_mod.use_replace = True
            ew_mod.use_even_offset = True
            ew_mod.thickness = 0.024
        else:
            apply_wireframe_style(eng, seed_val + 9, force_solid_poly=True)

        # Engine Throat Glow Disc (intense white-hot core light right at the nozzle opening)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.08, location=(x_off, -3.10, 0.0))
        light_core = bpy.context.active_object
        light_core.name = name_prefix + "_LightCore_" + side
        light_core.parent = ship_root
        light_core.rotation_euler = (math.radians(90), 0, 0)
        light_core.color = (1.0, 1.0, 1.0, 1.0)
        if light_core.data and len(light_core.data.polygons) > 0:
            light_core.data.polygons.foreach_set("use_smooth", [True] * len(light_core.data.polygons))
            light_core.data.update()
        light_objs.append(light_core)

        # Engine Aperture Light Corona Lens (radiant cyan / theme color light halo)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.19, location=(x_off, -3.14, 0.0))
        light_halo = bpy.context.active_object
        light_halo.name = name_prefix + "_LightHalo_" + side
        light_halo.parent = ship_root
        light_halo.scale = (1.0, 0.45, 1.0)
        light_halo.color = eng_c
        if light_halo.data and len(light_halo.data.polygons) > 0:
            light_halo.data.polygons.foreach_set("use_smooth", [True] * len(light_halo.data.polygons))
            light_halo.data.update()
        light_objs.append(light_halo)

    link_hierarchy_to_foreground(ship_root)
    return ship_root, light_objs

'''


def build_epilogue(frames_dir: str) -> str:
    return f'''
# Apply Unique Blender Camera, Volumetric & Compositor Post-Processing FX (each used at most once per video)
vl = bpy.context.view_layer
if fx_mode == "fog_mist":
    vl.use_pass_z = True
    vl.use_pass_mist = True
    if not scene.world:
        scene.world = bpy.data.worlds.new("SpaceWorld")
    if hasattr(scene.world, "mist_settings"):
        scene.world.mist_settings.use_mist = True
        scene.world.mist_settings.start = 10.0
        scene.world.mist_settings.depth = 55.0
        scene.world.mist_settings.falloff = 'QUADRATIC'
elif scene_type == "backrooms":
    # Subtle humid distance haze pass for long liminal corridors
    vl.use_pass_mist = True
    if scene.world and hasattr(scene.world, "mist_settings"):
        scene.world.mist_settings.use_mist = True
        scene.world.mist_settings.start = 14.0
        scene.world.mist_settings.depth = 38.0
        scene.world.mist_settings.falloff = 'QUADRATIC'

# 1. Camera & Optical FX (bpy.types.Camera)
if fx_mode == "fov_zoom":
    cam_data.lens_unit = 'MILLIMETERS'
    if clip_idx % 2 == 0:
        keyframe_ease_in(cam_data, 'lens', 15.0, 68.0)
    else:
        keyframe_ease_in(cam_data, 'lens', 68.0, 15.0)

# 2. Compositor Post-Processing Nodes (bpy.types.CompositorNode*) & Volumetric/Atmospheric FX
has_spaceship_scene = (scene_type == "spaceships") or (scene_type == "space" and space_mode in (6, 7, 8))
needs_engine_bloom = has_spaceship_scene or (fx_mode == "bloom_glare") or is_starfield_warp or (scene_type in ("trippy", "op_art", "doom", "backrooms", "wipeout_circuit", "glider_recon", "mainframe_vault", "modular_rack", "storymask", "twist_tunnel", "dark_nebula", "dark_vortex"))
needs_layer_comp = (len(celestial_col.objects) > 0 and len(foreground_col.objects) > 0)
has_bg_image = bool(bg_image_path) and os.path.isfile(bg_image_path)

if has_bg_image or needs_layer_comp or needs_engine_bloom or fx_mode in (
    "bloom_glare", "lens_flare", "lens_distortion", "color_grading",
    "film_grain", "fog_mist", "volumetric_shafts"
):
    try:
        if has_bg_image or needs_layer_comp:
            scene.render.film_transparent = True
        if needs_layer_comp:
            vl_bg = scene.view_layers[0]
            vl_bg.name = "VL_Background"
            vl_bg.use_pass_z = True
            for lc in vl_bg.layer_collection.children:
                if lc.name == "Foreground":
                    lc.exclude = True
            vl_fg = scene.view_layers.new(name="VL_Foreground")
            vl_fg.use_pass_z = True
            for lc in vl_fg.layer_collection.children:
                if lc.name == "Celestial":
                    lc.exclude = True

        scene.render.use_compositing = True
        ng = None
        out_n = None

        if hasattr(scene, "compositing_node_group"):
            try:
                ng = bpy.data.node_groups.new("CompFX_" + fx_mode, 'CompositorNodeTree')
                scene.compositing_node_group = ng
                if hasattr(ng, "interface"):
                    ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
                elif hasattr(ng, "outputs"):
                    ng.outputs.new('NodeSocketColor', 'Image')
                out_n = ng.nodes.new('NodeGroupOutput')
            except Exception:
                ng = None

        if ng is None:
            scene.use_nodes = True
            ng = scene.node_tree
            if ng:
                ng.nodes.clear()
                out_n = ng.nodes.new('CompositorNodeComposite')

        def _safe_glare(node, glare_type='FOG_GLOW', quality='HIGH', threshold=0.25, size=None, iterations=None, color_mod=None, strength=None):
            if 'Type' in node.inputs:
                try: node.inputs['Type'].default_value = glare_type
                except Exception: pass
            elif hasattr(node, 'glare_type'):
                type_map = dict([('Bloom', 'BLOOM'), ('Fog Glow', 'FOG_GLOW'), ('Streaks', 'STREAKS'), ('Ghosts', 'GHOSTS'), ('Simple Star', 'SIMPLE_STAR')])
                gt = type_map.get(glare_type, glare_type.upper().replace(' ', '_'))
                try:
                    enum_vals = [e.identifier for e in node.bl_rna.properties['glare_type'].enum_items]
                    node.glare_type = gt if gt in enum_vals else ('FOG_GLOW' if 'FOG_GLOW' in enum_vals else enum_vals[0])
                except Exception: pass

            if 'Quality' in node.inputs:
                try: node.inputs['Quality'].default_value = quality
                except Exception: pass
            elif hasattr(node, 'quality'):
                try: node.quality = quality.upper()
                except Exception: pass

            if 'Threshold' in node.inputs:
                try: node.inputs['Threshold'].default_value = threshold
                except Exception: pass
            elif hasattr(node, 'threshold'):
                try: node.threshold = threshold
                except Exception: pass

            if size is not None:
                if 'Size' in node.inputs:
                    try: node.inputs['Size'].default_value = size
                    except Exception: pass
                elif hasattr(node, 'size'):
                    try: node.size = int(round(size if size >= 6 else 6 + size * 3))
                    except Exception: pass

            if iterations is not None:
                if 'Iterations' in node.inputs:
                    try: node.inputs['Iterations'].default_value = iterations
                    except Exception: pass
                elif hasattr(node, 'iterations'):
                    try: node.iterations = int(iterations)
                    except Exception: pass

            if color_mod is not None:
                if 'Color Modulation' in node.inputs:
                    try: node.inputs['Color Modulation'].default_value = color_mod
                    except Exception: pass
                elif hasattr(node, 'color_modulation'):
                    try: node.color_modulation = color_mod
                    except Exception: pass

            if strength is not None:
                if 'Strength' in node.inputs:
                    try: node.inputs['Strength'].default_value = strength
                    except Exception: pass

        def _safe_lensdist(node, distortion=0.1, dispersion=0.1, fit=True, jitter=False):
            if 'Distortion' in node.inputs:
                try: node.inputs['Distortion'].default_value = distortion
                except Exception: pass
            elif 'Distort' in node.inputs:
                try: node.inputs['Distort'].default_value = distortion
                except Exception: pass

            if 'Dispersion' in node.inputs:
                try: node.inputs['Dispersion'].default_value = dispersion
                except Exception: pass

            if hasattr(node, 'use_fit'):
                try: node.use_fit = bool(fit)
                except Exception: pass
            elif 'Fit' in node.inputs:
                try: node.inputs['Fit'].default_value = bool(fit)
                except Exception: pass

            if hasattr(node, 'use_jitter'):
                try: node.use_jitter = bool(jitter)
                except Exception: pass
            elif 'Jitter' in node.inputs:
                try: node.inputs['Jitter'].default_value = bool(jitter)
                except Exception: pass

        def _create_mix(ng, blend_type='OVERLAY', fac=0.5):
            try:
                mx = ng.nodes.new('ShaderNodeMix')
                mx.data_type = 'RGBA'
                mx.blend_type = blend_type
                mx.inputs[0].default_value = fac
                return mx, 'shader'
            except Exception:
                try:
                    mx = ng.nodes.new('CompositorNodeMixRGB')
                    mx.blend_type = blend_type
                    mx.inputs['Fac'].default_value = fac
                    return mx, 'comp'
                except Exception:
                    return None, None

        def _link_mix(ng, mx, mx_type, img_a, img_b_or_col):
            if mx_type == 'shader':
                ng.links.new(img_a, mx.inputs[6])
                if isinstance(img_b_or_col, tuple):
                    mx.inputs[7].default_value = img_b_or_col
                else:
                    ng.links.new(img_b_or_col, mx.inputs[7])
                return mx.outputs[2]
            elif mx_type == 'comp':
                ng.links.new(img_a, mx.inputs[1])
                if isinstance(img_b_or_col, tuple):
                    mx.inputs[2].default_value = img_b_or_col
                else:
                    ng.links.new(img_b_or_col, mx.inputs[2])
                return mx.outputs['Image']
            return img_a

        def _load_bg_image_socket(ng, path):
            if not path or not os.path.isfile(path):
                return None
            try:
                bg_img = bpy.data.images.load(path, check_existing=True)
                img_n = ng.nodes.new('CompositorNodeImage')
                img_n.image = bg_img
                scale_n = ng.nodes.new('CompositorNodeScale')
                if hasattr(scale_n, 'space'):
                    try: scale_n.space = 'RENDER_SIZE'
                    except Exception: pass
                elif 'Type' in scale_n.inputs:
                    try: scale_n.inputs['Type'].default_value = 'Render Size'
                    except Exception: pass
                if hasattr(scale_n, 'frame_method'):
                    try: scale_n.frame_method = 'CROP'
                    except Exception: pass
                elif 'Frame Type' in scale_n.inputs:
                    try: scale_n.inputs['Frame Type'].default_value = 'Crop'
                    except Exception: pass
                ng.links.new(img_n.outputs['Image'], scale_n.inputs['Image'])
                return scale_n.outputs['Image']
            except Exception as _bg_exc:
                sys.stderr.write(f"WARNING: Failed to load compositor background image {{path!r}}: {{_bg_exc}}\\n")
                return None

        bg_sock = _load_bg_image_socket(ng, bg_image_path) if has_bg_image else None

        if needs_layer_comp:
            rl_bg = ng.nodes.new('CompositorNodeRLayers')
            rl_bg.layer = 'VL_Background'
            rl_fg = ng.nodes.new('CompositorNodeRLayers')
            rl_fg.layer = 'VL_Foreground'

            # Backdrop image or solid black void for deep space
            alpha_bg = ng.nodes.new('CompositorNodeAlphaOver')
            if 'Background' in alpha_bg.inputs:
                if bg_sock is not None:
                    ng.links.new(bg_sock, alpha_bg.inputs['Background'])
                else:
                    alpha_bg.inputs['Background'].default_value = (0.0, 0.0, 0.0, 1.0)
                ng.links.new(rl_bg.outputs['Image'], alpha_bg.inputs['Foreground'])
            else:
                if bg_sock is not None:
                    ng.links.new(bg_sock, alpha_bg.inputs[1])
                else:
                    alpha_bg.inputs[1].default_value = (0.0, 0.0, 0.0, 1.0)
                ng.links.new(rl_bg.outputs['Image'], alpha_bg.inputs[2])

            # Foreground craft rendered over celestial backdrop (eliminates cast shadows on planets)
            alpha_fg = ng.nodes.new('CompositorNodeAlphaOver')
            if 'Background' in alpha_fg.inputs:
                ng.links.new(alpha_bg.outputs['Image'], alpha_fg.inputs['Background'])
                ng.links.new(rl_fg.outputs['Image'], alpha_fg.inputs['Foreground'])
            else:
                ng.links.new(alpha_bg.outputs['Image'], alpha_fg.inputs[1])
                ng.links.new(rl_fg.outputs['Image'], alpha_fg.inputs[2])

            cur_img = alpha_fg.outputs['Image']
            rl = rl_fg
        else:
            rl = ng.nodes.new('CompositorNodeRLayers')
            if bg_sock is not None:
                alpha_bg = ng.nodes.new('CompositorNodeAlphaOver')
                if 'Background' in alpha_bg.inputs:
                    ng.links.new(bg_sock, alpha_bg.inputs['Background'])
                    ng.links.new(rl.outputs['Image'], alpha_bg.inputs['Foreground'])
                else:
                    ng.links.new(bg_sock, alpha_bg.inputs[1])
                    ng.links.new(rl.outputs['Image'], alpha_bg.inputs[2])
                cur_img = alpha_bg.outputs['Image']
            else:
                cur_img = rl.outputs['Image']

        # Cinematic Multi-Element Anamorphic Lens Flare (Ghosts + Horizontal Streak + Atmospheric Glow)
        if fx_mode == "lens_flare":
            g_ghost = ng.nodes.new('CompositorNodeGlare')
            _safe_glare(g_ghost, glare_type='Ghosts', quality='High', threshold=0.20, iterations=4, color_mod=0.60, strength=0.75)
            ng.links.new(cur_img, g_ghost.inputs['Image'])

            g_streak = ng.nodes.new('CompositorNodeGlare')
            _safe_glare(g_streak, glare_type='Streaks', quality='High', threshold=0.25, iterations=3, color_mod=0.40, strength=0.85)
            if 'Streaks' in g_streak.inputs:
                try: g_streak.inputs['Streaks'].default_value = 2
                except Exception: pass
            elif hasattr(g_streak, 'streaks'):
                try: g_streak.streaks = 2
                except Exception: pass
            ng.links.new(g_ghost.outputs['Image'], g_streak.inputs['Image'])

            g_glow = ng.nodes.new('CompositorNodeGlare')
            _safe_glare(g_glow, glare_type='Fog Glow', quality='High', threshold=0.18, strength=0.65, size=0.75)
            ng.links.new(g_streak.outputs['Image'], g_glow.inputs['Image'])
            cur_img = g_glow.outputs['Image']

        # Bloom, Flares & Glow (as demonstrated at point 1m 29s in x.musicvid.json)
        # Radiates brilliant plasma halos and 6-point lens flare streaks from bright thruster cores
        elif needs_engine_bloom or fx_mode == "bloom_glare":
            is_vhs_camcorder = (scene_type == "backrooms")
            if is_vhs_camcorder:
                # Authentic 1990s VHS / Hi8 Found-Footage Camcorder Stack:
                # 0. Subtle humid distance haze fading long corridors into liminal infinity
                try:
                    if 'Mist' in rl.outputs:
                        haze_m = clip_idx % 4
                        haze_col = (0.34, 0.58, 0.64, 1.0) if haze_m == 2 else ((0.32, 0.34, 0.33, 1.0) if haze_m == 3 else (0.44, 0.38, 0.19, 1.0))
                        haze_mul = ng.nodes.new('ShaderNodeMath')
                        haze_mul.operation = 'MULTIPLY'
                        haze_mul.inputs[1].default_value = 0.28 if haze_m == 2 else 0.22
                        ng.links.new(rl.outputs['Mist'], haze_mul.inputs[0])
                        mx_haze, mx_h_type = _create_mix(ng, 'MIX', 0.0)
                        if mx_haze:
                            fac_h = mx_haze.inputs[0] if mx_h_type == 'shader' else mx_haze.inputs['Fac']
                            ng.links.new(haze_mul.outputs['Value'], fac_h)
                            cur_img = _link_mix(ng, mx_haze, mx_h_type, cur_img, haze_col)
                except Exception:
                    pass

                # 1. Soft fluorescent ceiling halation glow
                g_glow = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_glow, glare_type='Fog Glow', quality='High', threshold=0.85, strength=0.42, size=0.65)
                ng.links.new(cur_img, g_glow.inputs['Image'])
                cur_img = g_glow.outputs['Image']

                # 2. Authentic VHS camcorder color balance (crisp shadows, warm fluorescent highlights)
                try:
                    cb = ng.nodes.new('CompositorNodeColorBalance')
                    if hasattr(cb, 'correction_method'):
                        cb.correction_method = 'LIFT_GAMMA_GAIN'
                    if hasattr(cb, 'lift') and hasattr(cb, 'gamma') and hasattr(cb, 'gain'):
                        cb.lift = (0.98, 0.98, 0.96)
                        cb.gamma = (1.00, 1.00, 0.97)
                        cb.gain = (1.05, 1.04, 1.00)
                    else:
                        for name, val in [
                            ('Lift', (0.98, 0.98, 0.96, 1.0)),
                            ('Gamma', (1.00, 1.00, 0.97, 1.0)),
                            ('Gain', (1.05, 1.04, 1.00, 1.0)),
                        ]:
                            if name in cb.inputs:
                                cb.inputs[name].default_value = val
                    ng.links.new(cur_img, cb.inputs['Image'])
                    cur_img = cb.outputs['Image']
                except Exception:
                    pass

                # 3. Subtle 1990s CCD vertical sensor smear on over-bright fluorescent ceiling tubes
                try:
                    g_ccd = ng.nodes.new('CompositorNodeGlare')
                    _safe_glare(g_ccd, glare_type='Streaks', quality='High', threshold=1.30, iterations=3, color_mod=0.18, strength=0.18)
                    if 'Streaks' in g_ccd.inputs:
                        try: g_ccd.inputs['Streaks'].default_value = 2
                        except Exception: pass
                    elif hasattr(g_ccd, 'streaks'):
                        try: g_ccd.streaks = 2
                        except Exception: pass
                    if 'Angle Offset' in g_ccd.inputs:
                        try: g_ccd.inputs['Angle Offset'].default_value = 1.5707963
                        except Exception: pass
                    elif hasattr(g_ccd, 'angle_offset'):
                        try: g_ccd.angle_offset = 1.5707963
                        except Exception: pass
                    ng.links.new(cur_img, g_ccd.inputs['Image'])
                    cur_img = g_ccd.outputs['Image']
                except Exception:
                    pass

                # 4. Gentle optical camcorder barrel curvature (analog YIQ/VHS tape degradation runs downstream via ntsc_vhs)
                ld = ng.nodes.new('CompositorNodeLensdist')
                _safe_lensdist(ld, distortion=0.042, dispersion=0.012, fit=True, jitter=False)
                ng.links.new(cur_img, ld.inputs['Image'])
                cur_img = ld.outputs['Image']

            elif scene_type == "vector_arcade":
                # CRT Vector Monitor: Gentle phosphor glow + CRT barrel lens curvature (no photographic 6-point glare)
                g_bloom = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_bloom, glare_type='Bloom', quality='High', threshold=0.35, strength=0.38, size=0.45)
                ng.links.new(cur_img, g_bloom.inputs['Image'])
                cur_img = g_bloom.outputs['Image']

                ld = ng.nodes.new('CompositorNodeLensdist')
                _safe_lensdist(ld, distortion=0.10, dispersion=0.03, fit=True)
                ng.links.new(cur_img, ld.inputs['Image'])
                cur_img = ld.outputs['Image']

            elif scene_type == "op_art":
                # Op-Art optical bloom / glow & crisp optical distortion
                g_bloom = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_bloom, glare_type='Bloom', quality='High', threshold=0.45, strength=0.40, size=0.50)
                ng.links.new(cur_img, g_bloom.inputs['Image'])
                cur_img = g_bloom.outputs['Image']

                ld = ng.nodes.new('CompositorNodeLensdist')
                _safe_lensdist(ld, distortion=0.05, dispersion=0.04, fit=True)
                ng.links.new(cur_img, ld.inputs['Image'])
                cur_img = ld.outputs['Image']

            elif scene_type == "doom":
                # Retro 90s idTech CRT gaming monitor styling
                g_bloom = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_bloom, glare_type='Bloom', quality='High', threshold=0.65, strength=0.20, size=0.50)
                ng.links.new(cur_img, g_bloom.inputs['Image'])
                cur_img = g_bloom.outputs['Image']

                ld = ng.nodes.new('CompositorNodeLensdist')
                _safe_lensdist(ld, distortion=0.08, dispersion=0.04, fit=True)
                ng.links.new(cur_img, ld.inputs['Image'])
                cur_img = ld.outputs['Image']

            elif scene_type == "glider_recon":
                # Crisp 1981 vector phosphor CRT glow without lens blur
                g_bloom = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_bloom, glare_type='Bloom', quality='High', threshold=0.55, strength=0.50, size=0.60)
                ng.links.new(cur_img, g_bloom.inputs['Image'])
                cur_img = g_bloom.outputs['Image']

            elif scene_type in ("dark_nebula", "dark_vortex"):
                # Calibrated low-key moody EEVEE AgX bloom (preserves pitch-black silhouettes & highlights sheet-lightning flashes)
                g_bloom = ng.nodes.new('CompositorNodeGlare')
                _dn_thr = 0.38 if scene_type == "dark_nebula" else 0.42
                _safe_glare(g_bloom, glare_type='Bloom', quality='High', threshold=_dn_thr, strength=0.30, size=0.68)
                if 'Saturation' in g_bloom.inputs:
                    try: g_bloom.inputs['Saturation'].default_value = 1.12
                    except Exception: pass
                ng.links.new(cur_img, g_bloom.inputs['Image'])
                cur_img = g_bloom.outputs['Image']

                ld = ng.nodes.new('CompositorNodeLensdist')
                _safe_lensdist(ld, distortion=-0.012, dispersion=0.008, fit=True)
                ng.links.new(cur_img, ld.inputs['Image'])
                cur_img = ld.outputs['Image']

            elif scene_type in ("wipeout_circuit", "mainframe_vault", "modular_rack"):
                # Calibrated EEVEE AgX neon bloom (+ subtle 4-point streaks for wipeout & mainframe)
                g_bloom = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_bloom, glare_type='Bloom', quality='High', threshold=0.80, strength=0.45, size=0.62)
                ng.links.new(cur_img, g_bloom.inputs['Image'])
                cur_img = g_bloom.outputs['Image']

                if scene_type in ("wipeout_circuit", "mainframe_vault"):
                    g_flare = ng.nodes.new('CompositorNodeGlare')
                    _safe_glare(g_flare, glare_type='Streaks', quality='High', threshold=1.25, strength=0.22, color_mod=0.25)
                    if 'Streaks' in g_flare.inputs:
                        try: g_flare.inputs['Streaks'].default_value = 4
                        except Exception: pass
                    elif hasattr(g_flare, 'streaks'):
                        try: g_flare.streaks = 4
                        except Exception: pass
                    ng.links.new(cur_img, g_flare.inputs['Image'])
                    cur_img = g_flare.outputs['Image']

            else:
                g_bloom = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_bloom, glare_type='Bloom', quality='High', threshold=0.15, strength=0.90, size=0.65)
                ng.links.new(cur_img, g_bloom.inputs['Image'])

                g_flare = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(g_flare, glare_type='Streaks', quality='High', threshold=0.32, strength=0.75, color_mod=0.35)
                if 'Streaks' in g_flare.inputs:
                    try: g_flare.inputs['Streaks'].default_value = 6
                    except Exception: pass
                elif hasattr(g_flare, 'streaks'):
                    try: g_flare.streaks = 6
                    except Exception: pass
                ng.links.new(g_bloom.outputs['Image'], g_flare.inputs['Image'])
                cur_img = g_flare.outputs['Image']

                if scene_type == "trippy":
                    ld = ng.nodes.new('CompositorNodeLensdist')
                    _safe_lensdist(ld, distortion=0.04, dispersion=0.09, fit=True)
                    ng.links.new(cur_img, ld.inputs['Image'])
                    cur_img = ld.outputs['Image']

        if fx_mode == "lens_distortion":
            # Lens Distortion & Dispersion
            ld = ng.nodes.new('CompositorNodeLensdist')
            _safe_lensdist(ld, distortion=0.26, dispersion=0.22, fit=True)
            ng.links.new(cur_img, ld.inputs['Image'])
            cur_img = ld.outputs['Image']

        elif fx_mode == "color_grading":
            # Color Grading & Tone Mapping
            try:
                tm = ng.nodes.new('CompositorNodeTonemap')
                if 'Type' in tm.inputs:
                    try: tm.inputs['Type'].default_value = 'R/D Photoreceptor'
                    except Exception: pass
                elif hasattr(tm, 'tonemap_type'):
                    try: tm.tonemap_type = 'RD_PHOTORECEPTOR'
                    except Exception: pass
                for name, val in [('Intensity', 0.35), ('Contrast', 0.38), ('Chromatic Adaptation', 0.55)]:
                    if name in tm.inputs:
                        try: tm.inputs[name].default_value = val
                        except Exception: pass
                ng.links.new(cur_img, tm.inputs['Image'])
                cur_img = tm.outputs['Image']
            except Exception:
                pass

            try:
                cb = ng.nodes.new('CompositorNodeColorBalance')
                if hasattr(cb, 'correction_method'):
                    cb.correction_method = 'LIFT_GAMMA_GAIN'
                for idx, val in [(4, (0.82, 0.95, 1.18, 1.0)), (6, (1.10, 0.96, 0.86, 1.0)), (8, (1.25, 1.06, 0.88, 1.0))]:
                    if idx < len(cb.inputs):
                        cb.inputs[idx].default_value = val
                ng.links.new(cur_img, cb.inputs['Image'])
                cur_img = cb.outputs['Image']
            except Exception:
                pass

        elif fx_mode == "film_grain":
            # Film Grain (animated 4D procedural noise + optical jitter)
            try:
                ic = ng.nodes.new('CompositorNodeImageCoordinates')
                tn = ng.nodes.new('ShaderNodeTexNoise')
                tn.noise_dimensions = '4D'
                tn.inputs['Scale'].default_value = 520.0
                tn.inputs['Detail'].default_value = 4.0
                tn.inputs['Roughness'].default_value = 0.90
                tn.inputs['W'].default_value = 0.0
                tn.inputs['W'].keyframe_insert('default_value', frame=1)
                tn.inputs['W'].default_value = 24.0
                tn.inputs['W'].keyframe_insert('default_value', frame=total_f)
                ng.links.new(ic.outputs['Uniform'], tn.inputs['Vector'])

                mx_node, mx_type = _create_mix(ng, 'OVERLAY', 0.36)
                if mx_node:
                    cur_img = _link_mix(ng, mx_node, mx_type, cur_img, tn.outputs['Color'])
            except Exception:
                pass

            ld = ng.nodes.new('CompositorNodeLensdist')
            _safe_lensdist(ld, distortion=0.015, dispersion=0.025, fit=True, jitter=True)
            ng.links.new(cur_img, ld.inputs['Image'])
            cur_img = ld.outputs['Image']

        elif fx_mode == "fog_mist":
            # Subtle Volumetric & Atmospheric Fog, Mist & Haze (gentle Z-depth haze + soft Fog Glow)
            try:
                mr = ng.nodes.new('CompositorNodeMapRange') if hasattr(bpy.types, 'CompositorNodeMapRange') else ng.nodes.new('ShaderNodeMapRange')
                if 'From Min' in mr.inputs: mr.inputs['From Min'].default_value = 10.0
                if 'From Max' in mr.inputs: mr.inputs['From Max'].default_value = 55.0
                if 'To Min' in mr.inputs: mr.inputs['To Min'].default_value = 0.0
                if 'To Max' in mr.inputs: mr.inputs['To Max'].default_value = 0.08
                if 'Depth' in rl.outputs:
                    ng.links.new(rl.outputs['Depth'], mr.inputs[0])

                fg = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(fg, glare_type='Fog Glow', quality='High', threshold=0.35, strength=0.28, size=0.50)
                ng.links.new(cur_img, fg.inputs['Image'])

                mx_node, mx_type = _create_mix(ng, 'SCREEN', 0.5)
                if mx_node:
                    cur_img = _link_mix(ng, mx_node, mx_type, fg.outputs['Image'], (0.015, 0.045, 0.09, 1.0))
            except Exception:
                pass

        elif fx_mode == "volumetric_shafts":
            if scene_type == "landscape":
                sb = ng.nodes.new('CompositorNodeGlare')
                _safe_glare(sb, glare_type='Streaks', quality='High', threshold=0.35, strength=0.38, size=0.50)
                ng.links.new(cur_img, sb.inputs['Image'])
                cur_img = sb.outputs['Image']
            else:
                try:
                    em = ng.nodes.new('CompositorNodeEllipseMask')
                    if 'Position' in em.inputs: em.inputs['Position'].default_value = (0.52, 0.82)
                    if 'Size' in em.inputs: em.inputs['Size'].default_value = (0.07, 0.07)
                    bl = ng.nodes.new('CompositorNodeBlur')
                    if 'Size' in bl.inputs: bl.inputs['Size'].default_value = (24.0, 24.0)
                    elif hasattr(bl, 'size_x'):
                        bl.size_x = 24
                        bl.size_y = 24
                    ng.links.new(em.outputs[0], bl.inputs['Image'])

                    mx_node, mx_type = _create_mix(ng, 'SCREEN', 0.0)
                    if mx_node:
                        fac_sock = mx_node.inputs[0] if mx_type == 'shader' else mx_node.inputs['Fac']
                        ng.links.new(bl.outputs[0], fac_sock)
                        cur_img = _link_mix(ng, mx_node, mx_type, cur_img, (0.35, 0.45, 0.55, 1.0))

                    sb = ng.nodes.new('CompositorNodeGlare')
                    _safe_glare(sb, glare_type='Streaks', quality='High', threshold=0.30, strength=0.35, size=0.55)
                    ng.links.new(cur_img, sb.inputs['Image'])
                    cur_img = sb.outputs['Image']
                except Exception:
                    pass

        if out_n and 'Image' in out_n.inputs:
            ng.links.new(cur_img, out_n.inputs['Image'])
    except Exception as comp_err:
        print("Warning: Compositing FX setup encountered an error:", str(comp_err), "falling back to direct render layer.")
        try:
            if ng is not None:
                ng.nodes.clear()
                rl_fb = ng.nodes.new('CompositorNodeRLayers')
                if hasattr(scene, "compositing_node_group") and out_n and getattr(out_n, 'type', '') == 'GROUP_OUTPUT':
                    out_n = ng.nodes.new('NodeGroupOutput')
                else:
                    out_n = ng.nodes.new('CompositorNodeComposite')
                ng.links.new(rl_fb.outputs['Image'], out_n.inputs['Image'])
        except Exception as comp_err2:
            print("Warning: Direct composite fallback also failed:", str(comp_err2), "Disabling compositing.")
            scene.render.use_compositing = False

# Fast uncompressed PNG output compiled by FFmpeg
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.compression = 0
scene.render.filepath = "{frames_dir}/f_"
try:
    bpy.ops.render.render(animation=True)
except Exception as e:
    sys.stderr.write("FATAL: bpy.ops.render.render failed: " + str(e) + "\\n")
    traceback.print_exc()
    sys.exit(1)
'''
