#!/usr/bin/env python3
"""
story_camera.py - Cinematic Story Camera Solver for Blender.

Translates high-level directorial movements into Blender camera animations:
  - Pull-Out (Dolly Out): starts zoomed in tight on details, retreats smoothly.
  - Zoom / Push-In (Dolly In / Snap-Zoom): dramatic push into terminals or character eyes.
  - Pan / Tilt: horizontal/vertical sweeping camera moves.
  - Dutch Angle (Canted Frame): 10°–35° roll rotation for tension.
  - Orbit / Arc Shot: sweeping 3D rotation exhibiting parallax.
  - Handheld Shake: procedural high-frequency jitter (ntsc_vhs feel).
  - Rack Focus: animates camera depth of field between foreground plate and distant 3D objects.
  - Full-Bleed Overscan Protection: guarantees the plate is sized so camera never sees empty borders.
"""

import math
from typing import Any, Dict, Optional, Tuple


def calc_plate_overscan(
    render_w: int,
    render_h: int,
    camera_lens: float,
    sensor_w: float,
    plate_depth: float,
    motion_type: str = "static",
    start_zoom: float = 1.0,
    end_zoom: float = 1.0,
    dutch_angle_deg: float = 0.0,
    pan_delta: Tuple[float, float] = (0.0, 0.0),
) -> Tuple[float, float, float]:
    """
    Computes (plane_w, plane_h, scale_factor) required at plate_depth so that
    under all camera translation, zoom, tilt, and Dutch roll angles,
    the camera frame is 100% covered with ZERO empty borders.
    """
    sensor_h = sensor_w * (render_h / render_w)
    fov_y = 2.0 * math.atan((sensor_h * 0.5) / camera_lens)
    base_h = 2.0 * plate_depth * math.tan(fov_y * 0.5)
    base_w = base_h * (render_w / render_h)

    # Effective min zoom across the shot
    min_zoom = min(start_zoom, end_zoom)
    # If starting zoomed in and pulling out to 1.0, min_zoom is 1.0
    zoom_margin = max(1.0, 1.0 / max(0.2, min_zoom))

    # Margin for Dutch angle roll rotation
    rad_roll = math.radians(abs(dutch_angle_deg))
    roll_scale = math.cos(rad_roll) + (render_w / render_h) * math.sin(rad_roll) if render_h > 0 else 1.0
    roll_margin = max(1.0, roll_scale * 1.05)

    # Margin for pan translation
    pan_x_margin = 1.0 + (abs(pan_delta[0]) / max(0.1, base_w)) * 2.1
    pan_y_margin = 1.0 + (abs(pan_delta[1]) / max(0.1, base_h)) * 2.1

    total_scale = zoom_margin * roll_margin * max(pan_x_margin, pan_y_margin) * 1.08

    plane_w = base_w * total_scale
    plane_h = base_h * total_scale
    return plane_w, plane_h, total_scale


def generate_camera_script_block(
    camera_obj_name: str = "Camera",
    motion: str = "static",
    framing: str = "full",
    start_zoom: float = 1.0,
    end_zoom: float = 1.0,
    dutch_angle_deg: float = 0.0,
    pan_start: Tuple[float, float] = (0.0, 0.0),
    pan_end: Tuple[float, float] = (0.0, 0.0),
    shake_level: str = "none",
    rack_focus: Optional[Dict[str, Any]] = None,
    total_frames: int = 180,
    target_center: Tuple[float, float] = (0.0, 0.0),
) -> str:
    """
    Generates Blender Python code string that keyframes the camera's location,
    rotation_euler, and depth of field.
    """
    code_lines = [
        f"cam = bpy.data.objects['{camera_obj_name}']",
        f"cam.animation_data_clear()",
        f"cam.rotation_mode = 'XYZ'",
    ]

    # Handle Motion Types: pull_out, push_in, pan, snap_zoom, orbit, static
    m = (motion or "static").lower()
    roll_rad = math.radians(dutch_angle_deg)

    # Camera location and focal length keyframes
    if m in ("pull_out", "dolly_out"):
        # Start zoomed in tight (either via focal length or position), retreat backward
        code_lines.extend([
            f"# Camera Pull-Out (Dolly Out): Starts tight at zoom {start_zoom:.2f}x -> retreats to {end_zoom:.2f}x",
            f"cam.location = ({target_center[0] * (1.0 - 1.0/start_zoom):.4f}, 0.0, {target_center[1] * (1.0 - 1.0/start_zoom):.4f})",
            f"cam.data.lens = 50.0 * {start_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame=1)",
            f"cam.data.keyframe_insert(data_path='lens', frame=1)",
            f"cam.keyframe_insert(data_path='rotation_euler', frame=1)",
            f"",
            f"cam.location = ({target_center[0] * (1.0 - 1.0/end_zoom):.4f}, 0.0, {target_center[1] * (1.0 - 1.0/end_zoom):.4f})",
            f"cam.data.lens = 50.0 * {end_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad * 0.5:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame={total_frames})",
            f"cam.data.keyframe_insert(data_path='lens', frame={total_frames})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={total_frames})",
        ])
    elif m in ("push_in", "zoom", "dolly_in"):
        code_lines.extend([
            f"# Camera Push-In (Dolly In): {start_zoom:.2f}x -> {end_zoom:.2f}x",
            f"cam.location = (0.0, 0.0, 0.0)",
            f"cam.data.lens = 50.0 * {start_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame=1)",
            f"cam.data.keyframe_insert(data_path='lens', frame=1)",
            f"cam.keyframe_insert(data_path='rotation_euler', frame=1)",
            f"",
            f"cam.location = ({target_center[0] * (1.0 - 1.0/end_zoom):.4f}, 0.0, {target_center[1] * (1.0 - 1.0/end_zoom):.4f})",
            f"cam.data.lens = 50.0 * {end_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame={total_frames})",
            f"cam.data.keyframe_insert(data_path='lens', frame={total_frames})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={total_frames})",
        ])
    elif m in ("snap_zoom", "snap"):
        # Rapid 4-frame snap zoom, then holds with vibration
        snap_frame = min(15, max(4, total_frames // 8))
        code_lines.extend([
            f"# Snap-Zoom: Rapid jump at frame {snap_frame}",
            f"cam.data.lens = 50.0 * {start_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)",
            f"cam.data.keyframe_insert(data_path='lens', frame=1)",
            f"cam.keyframe_insert(data_path='rotation_euler', frame=1)",
            f"",
            f"cam.data.lens = 50.0 * {end_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad:.4f}, 0.0)",
            f"cam.data.keyframe_insert(data_path='lens', frame={snap_frame})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={snap_frame})",
            f"cam.data.keyframe_insert(data_path='lens', frame={total_frames})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={total_frames})",
        ])
    elif m in ("pan", "tilt", "sweep"):
        code_lines.extend([
            f"# Camera Pan/Tilt: Sweeps across the scene",
            f"cam.location = ({pan_start[0]:.4f}, 0.0, {pan_start[1]:.4f})",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame=1)",
            f"cam.keyframe_insert(data_path='rotation_euler', frame=1)",
            f"",
            f"cam.location = ({pan_end[0]:.4f}, 0.0, {pan_end[1]:.4f})",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame={total_frames})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={total_frames})",
        ])
    elif m in ("whip_pan", "swish_pan", "whip"):
        whip_frames = min(8, max(3, total_frames // 6))
        code_lines.extend([
            f"# Camera Whip Pan / Swish Pan: Rapid snap over {whip_frames} frames",
            f"cam.location = (-2.5, 0.0, 0.0)",
            f"cam.data.lens = 50.0 * {start_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), math.radians(16.0) + {roll_rad:.4f}, math.radians(-22.0))",
            f"cam.keyframe_insert(data_path='location', frame=1)",
            f"cam.data.keyframe_insert(data_path='lens', frame=1)",
            f"cam.keyframe_insert(data_path='rotation_euler', frame=1)",
            f"",
            f"cam.location = (0.0, 0.0, 0.0)",
            f"cam.data.lens = 50.0 * {end_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame={whip_frames})",
            f"cam.data.keyframe_insert(data_path='lens', frame={whip_frames})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={whip_frames})",
            f"",
            f"cam.location = (0.12, 0.0, 0.0)",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad * 0.8:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame={total_frames})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={total_frames})",
        ])
    elif m in ("orbit", "arc"):
        # Arcs slightly in X and rotates Y slightly
        code_lines.extend([
            f"# Camera Arc Shot: Sweeping parallax rotation",
            f"cam.location = (-0.6, 0.0, 0.0)",
            f"cam.rotation_euler = (math.radians(90.0), math.radians(-3.0) + {roll_rad:.4f}, math.radians(-4.0))",
            f"cam.keyframe_insert(data_path='location', frame=1)",
            f"cam.keyframe_insert(data_path='rotation_euler', frame=1)",
            f"",
            f"cam.location = (0.6, 0.0, 0.0)",
            f"cam.rotation_euler = (math.radians(90.0), math.radians(3.0) + {roll_rad:.4f}, math.radians(4.0))",
            f"cam.keyframe_insert(data_path='location', frame={total_frames})",
            f"cam.keyframe_insert(data_path='rotation_euler', frame={total_frames})",
        ])
    else:
        # Static or subtle drift
        code_lines.extend([
            f"# Static Shot with subtle cinematic Dutch roll ({dutch_angle_deg:.1f}°)",
            f"cam.location = (0.0, 0.0, 0.0)",
            f"cam.data.lens = 50.0 * {start_zoom:.3f}",
            f"cam.rotation_euler = (math.radians(90.0), {roll_rad:.4f}, 0.0)",
            f"cam.keyframe_insert(data_path='location', frame=1)",
            f"cam.data.keyframe_insert(data_path='lens', frame=1)",
            f"cam.keyframe_insert(data_path='rotation_euler', frame=1)",
            f"",
            f"cam.location = ({pan_end[0] * 0.1:.4f}, 0.0, {pan_end[1] * 0.1:.4f})",
            f"cam.keyframe_insert(data_path='location', frame={total_frames})",
        ])

    # Handheld / Shake jitter (ntsc_vhs feel)
    s = (shake_level or "none").lower()
    if s in ("subtle", "gentle", "handheld"):
        code_lines.extend([
            f"# Add subtle handheld camera noise f-curve modifier",
            f"if cam.animation_data and cam.animation_data.action:",
            f"    for fc in getattr(cam.animation_data.action, 'fcurves', []):",
            f"        if fc.data_path == 'location':",
            f"            mod = fc.modifiers.new('NOISE')",
            f"            mod.scale = 8.0",
            f"            mod.strength = 0.012",
        ])
    elif s in ("heavy", "heavy_alarm", "alarm", "explosion"):
        code_lines.extend([
            f"# Add intense alarm/explosion camera shake",
            f"if cam.animation_data and cam.animation_data.action:",
            f"    for fc in getattr(cam.animation_data.action, 'fcurves', []):",
            f"        if fc.data_path in ('location', 'rotation_euler'):",
            f"            mod = fc.modifiers.new('NOISE')",
            f"            mod.scale = 3.2",
            f"            mod.strength = 0.045",
        ])

    # Rack Focus / Depth of Field
    if rack_focus:
        start_dist = rack_focus.get("start_dist", 2.5) # 2.5m is foreground plate
        end_dist = rack_focus.get("end_dist", 16.0)     # 16.0m is 3D space outside
        f_stop = rack_focus.get("f_stop", 2.8)
        code_lines.extend([
            f"# Rack Focus: Depth-of-Field Shift from {start_dist:.1f}m to {end_dist:.1f}m",
            f"cam.data.dof.use_dof = True",
            f"cam.data.dof.aperture_fstop = {f_stop:.2f}",
            f"cam.data.dof.focus_distance = {start_dist:.2f}",
            f"cam.data.dof.keyframe_insert(data_path='focus_distance', frame=1)",
            f"",
            f"cam.data.dof.focus_distance = {end_dist:.2f}",
            f"cam.data.dof.keyframe_insert(data_path='focus_distance', frame={total_frames})",
        ])

    return "\n".join(code_lines) + "\n"
