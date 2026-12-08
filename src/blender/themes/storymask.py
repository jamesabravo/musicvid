#!/usr/bin/env python3
"""
storymask.py - Blender Scene Generator for Storymask Overlays and 3D Celestial Worlds.

Integrates color-keyed 2D artwork plates with:
  - Red (0xFF0000): Cutout for 3D worlds (dense starfields, gas giants, orbiting moons, 3D ships).
  - Green (0x00FF00): Planar perspective tactical telemetry on all detected terminals.
  - Yellow (0xFFFF00): Beat-synced flashing LED lights and emissive indicators.
  - Cinematic Story Camera: Pull-outs, push-ins, pans, Dutch angles, handheld shake, and rack focus.
"""

import math
import os
import random
from typing import Any, Dict, List, Optional, Tuple

from ..story_camera import calc_plate_overscan, generate_camera_script_block


def _normalize_lightning_fx(raw_val: Any) -> Optional[str]:
    """Normalizes cinematic_fx.lightning to None, 'subtle', 'sheet', 'normal', or 'intense'."""
    if raw_val is None or raw_val is False or raw_val == 0:
        return None
    if raw_val is True or raw_val == 1:
        return "normal"
    s = str(raw_val).strip().lower()
    if s in ("", "none", "false", "off", "0"):
        return None
    if s == "sheet":
        return "sheet"
    if s in ("subtle", "soft", "light", "distant"):
        return "subtle"
    if s in ("intense", "heavy", "strong", "wild"):
        return "intense"
    return "normal"


def _plan_lightning_events(
    total_frames: int,
    fps: int,
    duration: float,
    mode: str,
    seed: int,
    beat_events: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Plans deterministic lightning strike and sheet-flash events across the clip.
    Each event is a dict: {"frame": int, "kind": "bolt"|"sheet", "intensity": float}.
    """
    if total_frames < 4:
        return []
    rng = random.Random(seed + 409)
    u = max(1, int(round(fps / 15.0)))
    min_gap = max(6 * u + 2, int(round(0.70 * fps)))
    margin_start = max(2, int(round(0.18 * fps)))
    margin_end = max(5 * u + 1, int(round(0.35 * fps)))
    usable_hi = max(margin_start + 1, total_frames - margin_end)

    if mode == "intense":
        n_bolts = max(2, min(6, int(round(duration / 1.45))))
        n_sheets = max(1, min(3, int(round(duration / 2.6))))
        base_int = 1.25
    elif mode == "subtle":
        n_bolts = max(1, min(3, int(round(duration / 3.0))))
        n_sheets = max(1, min(2, int(round(duration / 3.2))))
        base_int = 0.72
    elif mode == "sheet":
        n_bolts = 0
        n_sheets = max(2, min(5, int(round(duration / 1.8))))
        base_int = 0.85
    else:  # normal
        n_bolts = max(1, min(4, int(round(duration / 2.15))))
        n_sheets = max(1, min(2, int(round(duration / 3.1))))
        base_int = 1.0

    # Collect musical hit candidates (prefer crashes, then snares, then kicks)
    be = beat_events or {}
    beat_frames: List[int] = []
    for key in ("crashes", "snares", "kicks"):
        for ts in be.get(key, []) or []:
            if 0.0 <= ts < duration:
                fr = max(margin_start, min(usable_hi, int(round(ts * fps)) + 1))
                if fr not in beat_frames:
                    beat_frames.append(fr)

    total_events = n_bolts + n_sheets
    if total_events <= 0:
        return []

    # Divide timeline into slots and jitter each slot, optionally snapping to a nearby drum hit
    span = max(1, usable_hi - margin_start)
    chosen_frames: List[int] = []
    for i in range(total_events):
        slot_lo = margin_start + int(span * i / total_events)
        slot_hi = margin_start + int(span * (i + 1) / total_events)
        if slot_hi <= slot_lo:
            cand = min(usable_hi, slot_lo)
        else:
            cand = rng.randint(slot_lo, slot_hi)
        # Snap to a nearby musical hit if within ~0.35s and respecting min_gap
        snap_tol = max(3, int(round(0.35 * fps)))
        for bf in beat_frames:
            if abs(bf - cand) <= snap_tol and all(abs(bf - cf) >= min_gap for cf in chosen_frames):
                cand = bf
                break
        if all(abs(cand - cf) >= min_gap for cf in chosen_frames):
            chosen_frames.append(cand)

    if not chosen_frames:
        chosen_frames = [max(2, min(usable_hi, total_frames // 3))]

    chosen_frames.sort()
    # Assign bolt vs sheet kinds cleanly
    kinds: List[str] = ["bolt"] * min(n_bolts, len(chosen_frames))
    while len(kinds) < len(chosen_frames):
        kinds.append("sheet")
    if mode != "sheet" and len(kinds) > 1:
        # Interleave bolts and sheets rather than clumping all bolts first
        bolts = [k for k in kinds if k == "bolt"]
        sheets = [k for k in kinds if k == "sheet"]
        interleaved: List[str] = []
        while bolts or sheets:
            if bolts:
                interleaved.append(bolts.pop(0))
            if sheets:
                interleaved.append(sheets.pop(0))
        kinds = interleaved

    events: List[Dict[str, Any]] = []
    for fr, kind in zip(chosen_frames, kinds):
        jitter = rng.uniform(0.88, 1.15)
        events.append({
            "frame": int(fr),
            "kind": kind,
            "intensity": round(base_int * jitter, 3),
        })
    return events


def generate_scene(ctx: Dict[str, Any]) -> str:
    """Generates Blender Python script for the storymask overlay theme."""
    duration = ctx.get("duration", 6.0)
    clip_index = ctx.get("clip_index", 0)
    seed = ctx.get("seed", 42) + clip_index * 17
    scene_meta = ctx.get("scene_meta") or {}

    # 1. Resolve Plate & Story Artwork (strictly from story paths / art_dir; no hardcoded assets/art fallback)
    from src.story import is_background_disabled, is_video_asset, resolve_story_asset

    art_dir = scene_meta.get("art_dir")
    raw_layers = scene_meta.get("layers")
    layer_specs = []
    if raw_layers:
        if not isinstance(raw_layers, list):
            raise ValueError("Storymask scene 'layers' must be a list.")
        for l_idx, raw_l in enumerate(raw_layers):
            if isinstance(raw_l, dict):
                l_plate = raw_l.get("plate")
                l_cfg = dict(raw_l)
            else:
                l_plate = raw_l
                l_cfg = {"plate": raw_l}
            if not l_plate:
                raise ValueError(
                    f"Storymask scene layer #{l_idx + 1} is missing required 'plate' artwork."
                )
            l_path = resolve_story_asset(l_plate, art_dir=art_dir)
            if not l_path:
                raise FileNotFoundError(
                    f"Storymask scene layer #{l_idx + 1} plate artwork not found: {l_plate!r} (art_dir={art_dir!r})"
                )
            l_cfg["plate"] = l_plate
            l_cfg["plate_path"] = l_path
            layer_specs.append(l_cfg)
    else:
        plate_name = scene_meta.get("plate")
        if not plate_name:
            raise ValueError(
                "Storymask scene is missing required 'plate' artwork. "
                "All artwork must be specified in the story."
            )
        plate_path = resolve_story_asset(plate_name, art_dir=art_dir)
        if not plate_path:
            raise FileNotFoundError(
                f"Storymask scene plate artwork not found: {plate_name!r} (art_dir={art_dir!r})"
            )
        layer_specs.append({
            "plate": plate_name,
            "plate_path": plate_path,
            "depth": 2.5,
            "scroll_x": 0.0,
            "scroll_y": 0.0,
            "tile_x": False,
            "tile_y": False,
            "scale": 1.0,
            "opacity": 1.0,
        })

    is_multi_layer = len(layer_specs) > 1
    plate_name = layer_specs[0]["plate"]

    raw_video = scene_meta.get("video")
    resolved_video_path = None
    if raw_video:
        resolved_video_path = resolve_story_asset(raw_video, art_dir=art_dir)
        if not resolved_video_path:
            raise FileNotFoundError(
                f"Storymask scene monitor video not found: {raw_video!r} (art_dir={art_dir!r})"
            )

    terminals_config = dict(scene_meta.get("terminals", {}) or {})
    if isinstance(scene_meta.get("hud"), dict) and "hud" not in terminals_config and "blue" not in terminals_config:
        terminals_config["hud"] = scene_meta["hud"]
    # Format terminal lines dictionary: {0: [...], 1: [...], 2: [...]}
    formatted_terminals = {}
    if "main" in terminals_config:
        lines = []
        if "header" in terminals_config["main"]:
            lines.append((terminals_config["main"]["header"], (130, 255, 185, 255)))
        for l in terminals_config["main"].get("lines", []):
            col = (255, 205, 75, 255) if ("ALERT" in l or "WARN" in l or "LOCK" in l) else (110, 255, 175, 255)
            lines.append((l, col))
        formatted_terminals[0] = lines

    if "aux" in terminals_config:
        lines = [(l, (120, 255, 210, 255)) for l in terminals_config["aux"].get("lines", [])]
        formatted_terminals[1] = lines

    if "status" in terminals_config:
        lines = [(l, (140, 255, 190, 255)) for l in terminals_config["status"].get("lines", [])]
        formatted_terminals[2] = lines

    # 2. Process Plate with Mask Engine & Real-time Dynamic Visualizers
    from src.storymask import extract_video_sequence_frames, process_plate_sequence
    tmp_plate_dir = "/tmp/musicvid_storymask_plates"
    os.makedirs(tmp_plate_dir, exist_ok=True)
    seq_out_dir = os.path.join(tmp_plate_dir, f"seq_clip_{clip_index}_{seed}")

    _char_stems = (
        "female", "female-robot", "female-fiend",
        "man", "male", "male-fiend",
        "robot-knight", "ships",
    )
    base_plate_stem = os.path.splitext(os.path.basename(str(plate_name)))[0].lower()
    is_character_plate = base_plate_stem in _char_stems
    is_draft = ctx.get("is_draft", False)
    fps = int(ctx.get("fps") or (15 if is_draft else 30))
    total_frames = int(ctx.get("total_frames") or max(15, int(round(duration * fps))))

    for l_idx, l_cfg in enumerate(layer_specs):
        l_seq_dir = seq_out_dir if l_idx == 0 else f"{seq_out_dir}_L{l_idx}"
        l_stem = os.path.splitext(os.path.basename(str(l_cfg["plate"])))[0].lower()
        l_glass = 0.0 if (is_multi_layer or l_stem in _char_stems) else 0.05
        l_cfg["depth"] = float(l_cfg.get("depth", 2.5 + l_idx * 1.2))
        l_cfg["info"] = process_plate_sequence(
            input_path=l_cfg["plate_path"],
            output_dir=l_seq_dir,
            total_frames=total_frames,
            fps=fps,
            duration=duration,
            terminal_configs=terminals_config,
            audio_path=scene_meta.get("audio_path"),
            audio_start_time=float(scene_meta.get("audio_start_time", 0.0)),
            midi_notes=ctx.get("midi_notes"),
            video_path=resolved_video_path,
            video_start=float(scene_meta.get("video_start", 0.0) or 0.0),
            glass_opacity=l_glass,
            is_draft=is_draft,
        )

    plate_info = layer_specs[0]["info"]

    # Resolve Background Plate (image or video, strictly from story; omitted/"none" -> pure 3D Blender world)
    raw_bg = scene_meta.get("background")
    if raw_bg is None and "background" not in scene_meta:
        raw_bg = scene_meta.get("windows", {}).get("background")
    bg_disabled = is_background_disabled(raw_bg)
    bg_path = None
    bg_is_video = False
    bg_frames = []
    if not bg_disabled:
        bg_path = resolve_story_asset(raw_bg, art_dir=art_dir)
        if not bg_path:
            raise FileNotFoundError(
                f"Storymask scene background artwork/video not found: {raw_bg!r} (art_dir={art_dir!r})"
            )
        if is_video_asset(bg_path):
            bg_is_video = True
            bg_seq_dir = os.path.join(tmp_plate_dir, f"bg_clip_{clip_index}_{seed}")
            bg_vid_w = 688 if is_draft else 1376
            bg_vid_h = 384 if is_draft else 768
            bg_frames = extract_video_sequence_frames(
                video_path=bg_path,
                out_dir=bg_seq_dir,
                w=bg_vid_w,
                h=bg_vid_h,
                total_frames=total_frames,
                fps=fps,
                video_start=float(scene_meta.get("background_start", 0.0) or 0.0),
                prefix="bg_",
                quality=4 if is_draft else 2,
            )
            if not bg_frames:
                raise RuntimeError(f"Failed to extract video backdrop frames from: {bg_path}")

    # 3. Camera Directorial Setup
    cam_meta = scene_meta.get("camera", {})
    motion = cam_meta.get("motion", "static")
    start_zoom = float(cam_meta.get("start_zoom", 1.0))
    end_zoom = float(cam_meta.get("end_zoom", 1.0))
    dutch_angle = float(scene_meta.get("dutch_angle_deg", cam_meta.get("dutch_angle", 0.0)))
    shake = cam_meta.get("shake", "none")
    rack_focus = cam_meta.get("rack_focus")

    # If pulling out from terminal 1 (main screen)
    target_center = (0.0, 0.0)
    if motion in ("pull_out", "dolly_out") and len(plate_info.get("terminals", [])) > 0:
        target_center = (0.45, -0.1)

    cam_aspect = 1376.0 / 768.0
    layer_code_blocks = []

    for l_idx, l_cfg in enumerate(layer_specs):
        l_info = l_cfg["info"]
        l_depth = float(l_cfg["depth"])
        l_w, l_h, _ = calc_plate_overscan(
            render_w=1376,
            render_h=768,
            camera_lens=50.0,
            sensor_w=36.0,
            plate_depth=l_depth,
            motion_type=motion,
            start_zoom=start_zoom,
            end_zoom=end_zoom,
            dutch_angle_deg=dutch_angle,
        )
        l_w_px = l_info.get("width", 1376)
        l_h_px = l_info.get("height", 768)
        l_aspect = float(l_w_px) / max(1.0, float(l_h_px))
        if l_aspect >= cam_aspect:
            base_h = l_h
            base_w = l_h * l_aspect
        else:
            base_w = l_w
            base_h = l_w / l_aspect

        l_scale = float(l_cfg.get("scale", 1.0))
        start_scale = float(l_cfg.get("start_scale", l_scale))
        end_scale = float(l_cfg.get("end_scale", l_scale))
        has_scale_anim = abs(end_scale - start_scale) > 1e-5
        scroll_x = float(l_cfg.get("scroll_x", 0.0))
        scroll_y = float(l_cfg.get("scroll_y", 0.0))
        offset_x = float(l_cfg.get("offset_x", 0.0))
        offset_y = float(l_cfg.get("offset_y", 0.0))
        off_x = offset_x * base_w
        off_z = offset_y * base_h
        tile_x = bool(l_cfg.get("tile_x", False))
        tile_y = bool(l_cfg.get("tile_y", False))
        opacity = max(0.0, min(1.0, float(l_cfg.get("opacity", 1.0))))
        start_opacity = max(0.0, min(1.0, float(l_cfg.get("start_opacity", opacity))))
        end_opacity = max(0.0, min(1.0, float(l_cfg.get("end_opacity", opacity))))
        has_opacity_anim = abs(end_opacity - start_opacity) > 1e-5
        use_uv_scroll = tile_x or tile_y

        if (not use_uv_scroll) and (abs(scroll_x) > 1e-5 or abs(scroll_y) > 1e-5):
            scroll_pad = 1.0 + max(abs(scroll_x), abs(scroll_y))
            render_w = base_w * start_scale * scroll_pad
            render_h = base_h * start_scale * scroll_pad
            end_render_w = base_w * end_scale * scroll_pad
            end_render_h = base_h * end_scale * scroll_pad
            drift_x = 0.5 * scroll_x * base_w * start_scale
            drift_z = 0.5 * scroll_y * base_h * start_scale
        else:
            render_w = base_w * start_scale
            render_h = base_h * start_scale
            end_render_w = base_w * end_scale
            end_render_h = base_h * end_scale
            drift_x = 0.0
            drift_z = 0.0

        l_cfg["render_w"] = render_w
        l_cfg["render_h"] = render_h

        obj_name = "StorymaskForegroundPlate" if l_idx == 0 else f"StorymaskParallaxLayer_{l_idx}"
        mat_name = "CockpitMat" if l_idx == 0 else f"ParallaxLayerMat_{l_idx}"
        img_load_path = l_info.get("first_frame_path", l_info.get("plate_path"))
        is_seq = bool(l_info.get("is_sequence", False))

        uv_scroll_block = ""
        if use_uv_scroll:
            uv_scroll_block = f'''
_tc_{l_idx} = _nodes_{l_idx}.new('ShaderNodeTexCoord')
_mp_{l_idx} = _nodes_{l_idx}.new('ShaderNodeMapping')
_mat_{l_idx}.node_tree.links.new(_tc_{l_idx}.outputs['UV'], _mp_{l_idx}.inputs['Vector'])
_mat_{l_idx}.node_tree.links.new(_mp_{l_idx}.outputs['Vector'], _tex_{l_idx}.inputs['Vector'])
_tex_{l_idx}.extension = 'REPEAT'
_mp_{l_idx}.inputs['Location'].default_value = (0.0, 0.0, 0.0)
_mp_{l_idx}.inputs['Location'].keyframe_insert(data_path="default_value", frame=1)
_mp_{l_idx}.inputs['Location'].default_value = ({-scroll_x:.4f}, {-scroll_y:.4f}, 0.0)
_mp_{l_idx}.inputs['Location'].keyframe_insert(data_path="default_value", frame={total_frames})
if _mat_{l_idx}.node_tree.animation_data and _mat_{l_idx}.node_tree.animation_data.action:
    for _fc in getattr(_mat_{l_idx}.node_tree.animation_data.action, "fcurves", None) or []:
        for _kp in _fc.keyframe_points:
            _kp.interpolation = 'LINEAR'
'''

        alpha_link_block = f'''
_mat_{l_idx}.node_tree.links.new(_tex_{l_idx}.outputs['Alpha'], _mix_{l_idx}.inputs['Fac'])
'''
        if start_opacity < 0.999 or has_opacity_anim:
            op_anim_block = ""
            if has_opacity_anim:
                op_anim_block = f'''
_op_{l_idx}.inputs[1].default_value = {start_opacity:.4f}
_op_{l_idx}.inputs[1].keyframe_insert(data_path="default_value", frame=1)
_op_{l_idx}.inputs[1].default_value = {end_opacity:.4f}
_op_{l_idx}.inputs[1].keyframe_insert(data_path="default_value", frame={total_frames})
if _mat_{l_idx}.node_tree.animation_data and _mat_{l_idx}.node_tree.animation_data.action:
    for _fc in getattr(_mat_{l_idx}.node_tree.animation_data.action, "fcurves", None) or []:
        for _kp in _fc.keyframe_points:
            _kp.interpolation = 'LINEAR'
'''
            alpha_link_block = f'''
_op_{l_idx} = _nodes_{l_idx}.new('ShaderNodeMath')
_op_{l_idx}.operation = 'MULTIPLY'
_op_{l_idx}.inputs[1].default_value = {start_opacity:.4f}
_mat_{l_idx}.node_tree.links.new(_tex_{l_idx}.outputs['Alpha'], _op_{l_idx}.inputs[0])
_mat_{l_idx}.node_tree.links.new(_op_{l_idx}.outputs['Value'], _mix_{l_idx}.inputs['Fac']){op_anim_block}
'''

        has_loc_anim = (not use_uv_scroll) and (abs(drift_x) > 1e-5 or abs(drift_z) > 1e-5)
        loc_anim_block = ""
        if has_loc_anim or has_scale_anim:
            anim_lines = [f"_obj_{l_idx}.animation_data_clear()"]
            if has_loc_anim:
                anim_lines.extend([
                    f"_obj_{l_idx}.location = ({off_x - drift_x:.4f}, {l_depth:.4f}, {off_z - drift_z:.4f})",
                    f'_obj_{l_idx}.keyframe_insert(data_path="location", frame=1)',
                    f"_obj_{l_idx}.location = ({off_x + drift_x:.4f}, {l_depth:.4f}, {off_z + drift_z:.4f})",
                    f'_obj_{l_idx}.keyframe_insert(data_path="location", frame={total_frames})',
                ])
            if has_scale_anim:
                anim_lines.extend([
                    f"_obj_{l_idx}.scale = ({render_w:.4f}, {render_h:.4f}, 1.0)",
                    f'_obj_{l_idx}.keyframe_insert(data_path="scale", frame=1)',
                    f"_obj_{l_idx}.scale = ({end_render_w:.4f}, {end_render_h:.4f}, 1.0)",
                    f'_obj_{l_idx}.keyframe_insert(data_path="scale", frame={total_frames})',
                ])
            anim_lines.extend([
                f"if _obj_{l_idx}.animation_data and _obj_{l_idx}.animation_data.action:",
                f'    for _fc in getattr(_obj_{l_idx}.animation_data.action, "fcurves", None) or []:',
                "        for _kp in _fc.keyframe_points:",
                "            _kp.interpolation = 'LINEAR'",
            ])
            loc_anim_block = "\n" + "\n".join(anim_lines) + "\n"

        layer_code_blocks.append(f'''
# --- Layer {l_idx}: {obj_name} (depth={l_depth:.2f}, scroll=({scroll_x:+.3f}, {scroll_y:+.3f}), tile={use_uv_scroll}) ---
bpy.ops.mesh.primitive_plane_add(size=1.0, location=({off_x:.4f}, {l_depth:.4f}, {off_z:.4f}))
_obj_{l_idx} = bpy.context.active_object
_obj_{l_idx}.name = {obj_name!r}
_obj_{l_idx}.scale = ({render_w:.4f}, {render_h:.4f}, 1.0)
_obj_{l_idx}.rotation_euler = (math.radians(90.0), 0.0, 0.0)

_mat_{l_idx} = bpy.data.materials.new({mat_name!r})
_nodes_{l_idx} = _mat_{l_idx}.node_tree.nodes
_nodes_{l_idx}.clear()

_tex_{l_idx} = _nodes_{l_idx}.new('ShaderNodeTexImage')
_tex_{l_idx}.image = bpy.data.images.load({img_load_path!r})
if {is_seq}:
    _tex_{l_idx}.image.source = 'SEQUENCE'
    _tex_{l_idx}.image_user.frame_duration = {total_frames}
    _tex_{l_idx}.image_user.frame_start = 1
    _tex_{l_idx}.image_user.use_auto_refresh = True
{uv_scroll_block}
_emit_{l_idx} = _nodes_{l_idx}.new('ShaderNodeEmission')
_mat_{l_idx}.node_tree.links.new(_tex_{l_idx}.outputs['Color'], _emit_{l_idx}.inputs['Color'])
_emit_{l_idx}.inputs['Strength'].default_value = 1.0

_trans_{l_idx} = _nodes_{l_idx}.new('ShaderNodeBsdfTransparent')
_mix_{l_idx} = _nodes_{l_idx}.new('ShaderNodeMixShader')
{alpha_link_block}
_mat_{l_idx}.node_tree.links.new(_trans_{l_idx}.outputs['BSDF'], _mix_{l_idx}.inputs[1])
_mat_{l_idx}.node_tree.links.new(_emit_{l_idx}.outputs['Emission'], _mix_{l_idx}.inputs[2])

_out_{l_idx} = _nodes_{l_idx}.new('ShaderNodeOutputMaterial')
_mat_{l_idx}.node_tree.links.new(_mix_{l_idx}.outputs['Shader'], _out_{l_idx}.inputs['Surface'])
if hasattr(_mat_{l_idx}, 'blend_method'):
    _mat_{l_idx}.blend_method = 'BLEND'
_obj_{l_idx}.data.materials.append(_mat_{l_idx})
{loc_anim_block}''')

    plate_w_px = plate_info.get("width", 1376)
    plate_h_px = plate_info.get("height", 768)
    actual_plane_w = layer_specs[0]["render_w"]
    actual_plane_h = layer_specs[0]["render_h"]
    layers_code = "\n".join(layer_code_blocks)

    cam_script = generate_camera_script_block(
        camera_obj_name="Camera",
        motion=motion,
        start_zoom=start_zoom,
        end_zoom=end_zoom,
        dutch_angle_deg=dutch_angle,
        shake_level=shake,
        rack_focus=rack_focus,
        total_frames=total_frames,
        target_center=target_center,
    )

    # 4. Celestial World Configuration
    windows_cfg = scene_meta.get("windows", {})
    has_bg_theme = bool(scene_meta.get("background_theme"))
    has_stars = windows_cfg.get("stars", False if has_bg_theme else True)
    space_objects = windows_cfg.get("space_objects")
    if space_objects is None:
        # Default celestial planet only when space_objects was omitted on single non-character plates without a 3D theme backdrop
        space_objects = [] if (is_character_plate or is_multi_layer or has_bg_theme) else [{"type": "planet", "style": "ringed_gas_giant"}]

    led_pattern = scene_meta.get("leds", {}).get("pattern", "slow_pulse")
    cfx = scene_meta.get("cinematic_fx", {})
    lightning_mode = _normalize_lightning_fx(cfx.get("lightning", False))
    max_layer_depth = max(float(l["depth"]) for l in layer_specs)
    bg_depth = None

    # Generate Scenic Background Code if background image or video is present
    bg_code = ""
    if bg_path:
        base_bg_depth = 6.5 if (is_character_plate or is_multi_layer) else 22.0
        bg_depth = max(base_bg_depth, max_layer_depth + 2.5)
        bg_w, bg_h, _ = calc_plate_overscan(
            render_w=1376,
            render_h=768,
            camera_lens=50.0,
            sensor_w=36.0,
            plate_depth=bg_depth,
            motion_type=motion,
            start_zoom=start_zoom,
            end_zoom=end_zoom,
            dutch_angle_deg=dutch_angle,
        )
        bg_drift_x = bg_w * 0.22
        bg_drift_z = bg_h * 0.05
        bg_load_path = bg_frames[0] if (bg_is_video and bg_frames) else bg_path
        bg_seq_setup = ""
        if bg_is_video and bg_frames:
            bg_seq_setup = f'''
bg_tex.image.source = 'SEQUENCE'
bg_tex.image_user.frame_duration = {len(bg_frames)}
bg_tex.image_user.frame_start = 1
bg_tex.image_user.frame_offset = 0
bg_tex.image_user.use_cyclic = False
bg_tex.image_user.use_auto_refresh = True
'''
        if lightning_mode:
            bg_shader_wiring = '''
bg_lightning_emit = bg_nodes.new('ShaderNodeEmission')
bg_lightning_emit.inputs['Color'].default_value = (0.58, 0.78, 1.0, 1.0)
bg_lightning_emit.inputs['Strength'].default_value = 0.0

bg_lightning_add = bg_nodes.new('ShaderNodeAddShader')
bg_mat.node_tree.links.new(bg_emit.outputs['Emission'], bg_lightning_add.inputs[0])
bg_mat.node_tree.links.new(bg_lightning_emit.outputs['Emission'], bg_lightning_add.inputs[1])

bg_out = bg_nodes.new('ShaderNodeOutputMaterial')
bg_mat.node_tree.links.new(bg_lightning_add.outputs['Shader'], bg_out.inputs['Surface'])
'''
        else:
            bg_shader_wiring = '''
bg_out = bg_nodes.new('ShaderNodeOutputMaterial')
bg_mat.node_tree.links.new(bg_emit.outputs['Emission'], bg_out.inputs['Surface'])
'''
        bg_code = f'''
# --- 2b. Scenic Background Plate ({'Video Backdrop (time-stretched, no loop)' if bg_is_video else 'Image Backdrop'}) ---
bg_path = {bg_load_path!r}
bg_depth = {bg_depth:.2f}

bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, bg_depth, 0.0))
bg_obj = bpy.context.active_object
bg_obj.name = "StorymaskBackgroundPlate"
bg_obj.scale = ({bg_w * 1.75:.4f}, {bg_h * 1.45:.4f}, 1.0)
bg_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)

bg_mat = bpy.data.materials.new("BackgroundPlateMat")
bg_nodes = bg_mat.node_tree.nodes
bg_nodes.clear()

bg_tex = bg_nodes.new('ShaderNodeTexImage')
bg_tex.image = bpy.data.images.load(bg_path){bg_seq_setup}

bg_emit = bg_nodes.new('ShaderNodeEmission')
bg_mat.node_tree.links.new(bg_tex.outputs['Color'], bg_emit.inputs['Color'])
bg_emit.inputs['Strength'].default_value = 1.05
{bg_shader_wiring}
bg_obj.data.materials.append(bg_mat)

# Fast Multi-plane Parallax Sweep across X/Z (frame-accurate for active FPS)
bg_obj.animation_data_clear()
bg_obj.location = ({-bg_drift_x:.4f}, bg_depth, {-bg_drift_z:.4f})
bg_obj.keyframe_insert(data_path="location", frame=1)
bg_obj.location = ({bg_drift_x:.4f}, bg_depth, {bg_drift_z:.4f})
bg_obj.keyframe_insert(data_path="location", frame={total_frames})
'''

    # Build Blender Python Theme Code
    code = f'''
# ==============================================================================
# THEME: storymask (2D Masked Plate + Planar Terminals + 3D Celestial World)
# ==============================================================================
import bpy
import bmesh
import math
import random

scene = bpy.context.scene
scene.view_settings.view_transform = 'Standard'

# Deep dark space world background (critical when background="none" exposes pure 3D world)
if scene.world is None:
    scene.world = bpy.data.worlds.new("StorymaskSpaceWorld")
scene.world.use_nodes = True
_w_nodes = scene.world.node_tree.nodes
_w_bg = next((n for n in _w_nodes if n.type == 'BACKGROUND'), None)
if _w_bg is None:
    _w_nodes.clear()
    _w_bg = _w_nodes.new('ShaderNodeBackground')
    _w_out = _w_nodes.new('ShaderNodeOutputWorld')
    scene.world.node_tree.links.new(_w_bg.outputs['Background'], _w_out.inputs['Surface'])
_w_bg.inputs['Color'].default_value = (0.004, 0.006, 0.016, 1.0)
_w_bg.inputs['Strength'].default_value = 1.0

# --- 1. Camera Animation Rig ---
{cam_script}

# --- 2. Foreground & Parallax Mask Plate Setup ---
depth_y = {layer_specs[0]["depth"]:.4f}
{layers_code}
plate_obj = bpy.data.objects.get("StorymaskForegroundPlate")
{bg_code}

# --- 3. Directional Sun Rim Lighting ---
sun_data = bpy.data.lights.new('Sun', type='SUN')
sun_data.energy = 4.2
sun_data.color = (0.95, 0.98, 1.0)
sun_obj = bpy.data.objects.new('Sun', sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.location = (-1.0, 5.0, 8.0)
sun_obj.rotation_euler = (math.radians(38), math.radians(-25), math.radians(20))
'''

    # Add Dense Full-Frame 3D Starfield
    if has_stars:
        code += f'''
# --- 4. Dense Full-Frame 3D Starfield ---
star_mesh = bpy.data.meshes.new("StarfieldMesh")
bm_stars = bmesh.new()
rng_stars = random.Random({seed})

for _ in range(720):
    sx = rng_stars.uniform(-16.0, 16.0)
    sy = rng_stars.uniform(12.0, 42.0)
    sz = rng_stars.uniform(-9.0, 9.0)
    
    roll = rng_stars.random()
    if roll < 0.70:
        s_size = rng_stars.uniform(0.025, 0.050)
    elif roll < 0.92:
        s_size = rng_stars.uniform(0.060, 0.095)
    else:
        s_size = rng_stars.uniform(0.11, 0.17)
        
    v1 = bm_stars.verts.new((sx - s_size, sy, sz - s_size))
    v2 = bm_stars.verts.new((sx + s_size, sy, sz - s_size))
    v3 = bm_stars.verts.new((sx + s_size, sy, sz + s_size))
    v4 = bm_stars.verts.new((sx - s_size, sy, sz + s_size))
    bm_stars.faces.new((v1, v2, v3, v4))

bm_stars.to_mesh(star_mesh)
bm_stars.free()

star_obj = bpy.data.objects.new("Starfield", star_mesh)
scene.collection.objects.link(star_obj)

star_mat = bpy.data.materials.new("StarMat")
s_nodes = star_mat.node_tree.nodes
s_nodes.clear()
s_emit = s_nodes.new('ShaderNodeEmission')
s_emit.inputs['Color'].default_value = (0.94, 0.98, 1.0, 1.0)
s_emit.inputs['Strength'].default_value = 5.8
s_out = s_nodes.new('ShaderNodeOutputMaterial')
star_mat.node_tree.links.new(s_emit.outputs['Emission'], s_out.inputs['Surface'])
star_obj.data.materials.append(star_mat)

# Fast starfield sweep & forward warp drift
star_obj.animation_data_clear()
star_obj.location = (-3.6, 5.0, -0.6)
star_obj.keyframe_insert(data_path="location", frame=1)
star_obj.location = (3.6, -6.5, 0.6)
star_obj.keyframe_insert(data_path="location", frame={total_frames})
'''

    # Add 3D Space Objects (Planets, Rings, Ships)
    for obj_idx, s_obj in enumerate(space_objects):
        o_type = s_obj.get("type", "planet")
        o_style = s_obj.get("style", "ringed_gas_giant")
        o_motion = s_obj.get("motion", "orbit")

        if o_type == "planet":
            code += f'''
# --- 5.{obj_idx+1}. 3D Planet + Rings outside Windows ---
planet_loc = (-3.2, 16.0, 1.1)
planet_r = 1.8
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=36, radius=planet_r, location=planet_loc)
planet_obj = bpy.context.active_object
planet_obj.rotation_euler = (math.radians(22), math.radians(-15), math.radians(45))

planet_mat = bpy.data.materials.new("PlanetMat_{obj_idx}")
p_nodes = planet_mat.node_tree.nodes
p_nodes.clear()
p_bsdf = p_nodes.new('ShaderNodeBsdfPrincipled')
p_bsdf.inputs['Base Color'].default_value = (0.015, 0.035, 0.08, 1.0)
p_bsdf.inputs['Roughness'].default_value = 0.35
p_wire = p_nodes.new('ShaderNodeWireframe')
p_wire.inputs['Size'].default_value = 0.018
p_emit = p_nodes.new('ShaderNodeEmission')
p_emit.inputs['Color'].default_value = (0.1, 0.95, 1.0, 1.0)
p_emit.inputs['Strength'].default_value = 4.5
p_mix = p_nodes.new('ShaderNodeMixShader')
planet_mat.node_tree.links.new(p_wire.outputs['Fac'], p_mix.inputs['Fac'])
planet_mat.node_tree.links.new(p_bsdf.outputs['BSDF'], p_mix.inputs[1])
planet_mat.node_tree.links.new(p_emit.outputs['Emission'], p_mix.inputs[2])
p_out = p_nodes.new('ShaderNodeOutputMaterial')
planet_mat.node_tree.links.new(p_mix.outputs['Shader'], p_out.inputs['Surface'])
planet_obj.data.materials.append(planet_mat)

# Planetary Flat Rings
bm_r = bmesh.new()
n_segs = 84
r_steps = 3
bands = [(2.3, 3.3), (3.5, 4.6)]
for r_in, r_out in bands:
    r_step = (r_out - r_in) / r_steps
    ring_verts = []
    for s in range(r_steps + 1):
        curr_r = r_in + s * r_step
        row = [bm_r.verts.new((curr_r * math.cos(2.0 * math.pi * i / n_segs), curr_r * math.sin(2.0 * math.pi * i / n_segs), 0.0)) for i in range(n_segs)]
        ring_verts.append(row)
    for s in range(r_steps):
        for i in range(n_segs):
            i_next = (i + 1) % n_segs
            bm_r.faces.new((ring_verts[s][i], ring_verts[s+1][i], ring_verts[s+1][i_next], ring_verts[s][i_next]))

bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
ring_mesh = bpy.data.meshes.new("RingMesh_{obj_idx}")
bm_r.to_mesh(ring_mesh)
bm_r.free()

ring_obj = bpy.data.objects.new("PlanetRing_{obj_idx}", ring_mesh)
scene.collection.objects.link(ring_obj)
ring_obj.location = planet_loc
ring_obj.rotation_euler = (math.radians(68), math.radians(22), math.radians(-15))

w_mod = ring_obj.modifiers.new('W_Ring', 'WIREFRAME')
w_mod.use_replace = True
w_mod.thickness = 0.024

ring_mat = bpy.data.materials.new("RingMat_{obj_idx}")
r_nodes = ring_mat.node_tree.nodes
r_nodes.clear()
r_emit = r_nodes.new('ShaderNodeEmission')
r_emit.inputs['Color'].default_value = (1.0, 0.75, 0.2, 1.0)
r_emit.inputs['Strength'].default_value = 4.2
r_out = r_nodes.new('ShaderNodeOutputMaterial')
ring_mat.node_tree.links.new(r_emit.outputs['Emission'], r_out.inputs['Surface'])
ring_obj.data.materials.append(ring_mat)

# Dynamic planetary spin & orbital parallax sweep across the windows
planet_obj.animation_data_clear()
ring_obj.animation_data_clear()
planet_obj.location = (-4.6, 17.5, 0.7)
ring_obj.location = (-4.6, 17.5, 0.7)
planet_obj.keyframe_insert(data_path="location", frame=1)
planet_obj.keyframe_insert(data_path="rotation_euler", frame=1)
ring_obj.keyframe_insert(data_path="location", frame=1)
ring_obj.keyframe_insert(data_path="rotation_euler", frame=1)

planet_obj.location = (-1.4, 13.5, 1.5)
ring_obj.location = (-1.4, 13.5, 1.5)
planet_obj.rotation_euler = (math.radians(22), math.radians(-15), math.radians(155))
ring_obj.rotation_euler = (math.radians(68), math.radians(22), math.radians(75))
planet_obj.keyframe_insert(data_path="location", frame={total_frames})
planet_obj.keyframe_insert(data_path="rotation_euler", frame={total_frames})
ring_obj.keyframe_insert(data_path="location", frame={total_frames})
ring_obj.keyframe_insert(data_path="rotation_euler", frame={total_frames})
'''
        elif o_type in ("ship", "cruiser", "dreadnought"):
            # 3D Approaching Spaceship with cyan thrusters
            code += f'''
# --- 5.{obj_idx+1}. 3D Approaching Space Cruiser ---
# Main Hull: Wedge/arrowhead fuselage
bm_ship = bmesh.new()
# Forward nose
v_nose = bm_ship.verts.new((0.0, 2.2, 0.0))
# Wings/engines
v_wing_l = bm_ship.verts.new((-1.4, -1.2, 0.2))
v_wing_r = bm_ship.verts.new((1.4, -1.2, 0.2))
v_top_fin = bm_ship.verts.new((0.0, -0.8, 0.7))
v_bot_hull = bm_ship.verts.new((0.0, -1.0, -0.4))

bm_ship.faces.new((v_nose, v_wing_l, v_top_fin))
bm_ship.faces.new((v_nose, v_top_fin, v_wing_r))
bm_ship.faces.new((v_nose, v_bot_hull, v_wing_l))
bm_ship.faces.new((v_nose, v_wing_r, v_bot_hull))
bm_ship.faces.new((v_top_fin, v_wing_l, v_bot_hull))
bm_ship.faces.new((v_top_fin, v_bot_hull, v_wing_r))

bmesh.ops.recalc_face_normals(bm_ship, faces=bm_ship.faces)
ship_mesh = bpy.data.meshes.new("CruiserMesh_{obj_idx}")
bm_ship.to_mesh(ship_mesh)
bm_ship.free()

ship_obj = bpy.data.objects.new("Cruiser_{obj_idx}", ship_mesh)
scene.collection.objects.link(ship_obj)

# Fast sweeping flyby trajectory across the red-mask windows
ship_start_loc = (-6.2, 26.0, 2.2)
ship_end_loc = (2.6, 8.5, -0.5)

ship_obj.location = ship_start_loc
ship_obj.rotation_euler = (math.radians(-15.0), math.radians(28.0), math.radians(150.0))
ship_obj.scale = (1.3, 1.3, 1.3)

# Keyframe fast approach & banking trajectory
ship_obj.keyframe_insert(data_path="location", frame=1)
ship_obj.keyframe_insert(data_path="rotation_euler", frame=1)
ship_obj.location = ship_end_loc
ship_obj.rotation_euler = (math.radians(-5.0), math.radians(-18.0), math.radians(175.0))
ship_obj.keyframe_insert(data_path="location", frame={total_frames})
ship_obj.keyframe_insert(data_path="rotation_euler", frame={total_frames})

# Materials: Dark military armor + glowing cyan vector wireframe
ship_mat = bpy.data.materials.new("ShipMat_{obj_idx}")
s_nodes = ship_mat.node_tree.nodes
s_nodes.clear()
s_bsdf = s_nodes.new('ShaderNodeBsdfPrincipled')
s_bsdf.inputs['Base Color'].default_value = (0.04, 0.05, 0.07, 1.0)
s_bsdf.inputs['Metallic'].default_value = 0.8
s_bsdf.inputs['Roughness'].default_value = 0.3
s_wire = s_nodes.new('ShaderNodeWireframe')
s_wire.inputs['Size'].default_value = 0.02
s_emit = s_nodes.new('ShaderNodeEmission')
s_emit.inputs['Color'].default_value = (0.2, 1.0, 0.8, 1.0) # Bright neon cyan
s_emit.inputs['Strength'].default_value = 5.0
s_mix = s_nodes.new('ShaderNodeMixShader')
ship_mat.node_tree.links.new(s_wire.outputs['Fac'], s_mix.inputs['Fac'])
ship_mat.node_tree.links.new(s_bsdf.outputs['BSDF'], s_mix.inputs[1])
ship_mat.node_tree.links.new(s_emit.outputs['Emission'], s_mix.inputs[2])
s_out = s_nodes.new('ShaderNodeOutputMaterial')
ship_mat.node_tree.links.new(s_mix.outputs['Shader'], s_out.inputs['Surface'])
ship_obj.data.materials.append(ship_mat)

# Glowing Rocket Thruster Plumes
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.35, radius2=0.0, depth=1.8, location=(0.0, -1.8, 0.1))
cone = bpy.context.active_object
cone.parent = ship_obj
cone.rotation_euler = (math.radians(-90.0), 0.0, 0.0)

t_mat = bpy.data.materials.new("ThrusterMat_{obj_idx}")
t_nodes = t_mat.node_tree.nodes
t_nodes.clear()
t_emit = t_nodes.new('ShaderNodeEmission')
t_emit.inputs['Color'].default_value = (0.1, 0.95, 1.0, 1.0)
t_emit.inputs['Strength'].default_value = 8.0
t_out = t_nodes.new('ShaderNodeOutputMaterial')
t_mat.node_tree.links.new(t_emit.outputs['Emission'], t_out.inputs['Surface'])
cone.data.materials.append(t_mat)
'''

    # Yellow / Flashing Indicator Buttons & LEDs (Music-Synchronized to BPM, Kicks & Snares)
    if plate_info.get("leds"):
        bpm = max(40.0, min(260.0, float(scene_meta.get("bpm", 120.0) or 120.0)))
        beat_dur = 60.0 / bpm
        audio_start_t = float(scene_meta.get("audio_start_time", 0.0) or 0.0)
        beat_events = scene_meta.get("beat_events") or {}

        def _times_to_frames(times_sec):
            out = sorted({max(1, min(total_frames, int(round(ts * fps)) + 1)) for ts in times_sec if 0.0 <= ts < duration})
            return out

        kick_frames = _times_to_frames(beat_events.get("kicks", []))
        snare_frames = _times_to_frames(beat_events.get("snares", []))
        crash_frames = _times_to_frames(beat_events.get("crashes", []))

        # Exact BPM quarter-note & eighth-note grid aligned to audio_start_t
        first_beat_offset = (beat_dur - (audio_start_t % beat_dur)) % beat_dur
        quarter_times = []
        t_cur = first_beat_offset
        while t_cur < duration:
            quarter_times.append(t_cur)
            t_cur += beat_dur
        eighth_times = []
        t_cur = first_beat_offset
        while t_cur < duration:
            eighth_times.append(t_cur)
            t_cur += beat_dur * 0.5

        quarter_frames = _times_to_frames(quarter_times) or [1]
        eighth_frames = _times_to_frames(eighth_times) or [1]

        # Primary musical triggers: prefer real MIDI kicks/snares when present, else BPM grid
        primary_beats = kick_frames if len(kick_frames) >= 2 else quarter_frames
        off_beats = snare_frames if len(snare_frames) >= 2 else quarter_frames[1::2] or quarter_frames
        all_drum_hits = sorted(set(kick_frames + snare_frames + crash_frames))
        chase_beats = eighth_frames if bpm < 110.0 else quarter_frames
        decay_f = max(2, int(round(min(0.18, beat_dur * 0.45) * fps)))

        code += f'''
# --- 6. Music-Synchronized Flashing Indicator Buttons & LEDs ({led_pattern}, {bpm:.1f} BPM) ---
led_col = bpy.data.collections.new("LEDs")
scene.collection.children.link(led_col)

def _keyframe_led_beats(l_data, btn_emit, hit_frames, peak_energy=14.0, peak_emit=12.0, base_energy=0.25, base_emit=0.45, decay_frames={decay_f}, total_f={total_frames}):
    l_data.energy = base_energy
    l_data.keyframe_insert(data_path="energy", frame=1)
    btn_emit.inputs['Strength'].default_value = base_emit
    btn_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=1)
    for hf in hit_frames:
        if hf > 1:
            pre_f = max(1, hf - 1)
            l_data.energy = base_energy
            l_data.keyframe_insert(data_path="energy", frame=pre_f)
            btn_emit.inputs['Strength'].default_value = base_emit
            btn_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=pre_f)
        l_data.energy = peak_energy
        l_data.keyframe_insert(data_path="energy", frame=hf)
        btn_emit.inputs['Strength'].default_value = peak_emit
        btn_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=hf)
        off_f = min(total_f, hf + decay_frames)
        if off_f > hf:
            l_data.energy = base_energy
            l_data.keyframe_insert(data_path="energy", frame=off_f)
            btn_emit.inputs['Strength'].default_value = base_emit
            btn_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=off_f)
'''
        num_leds = len(plate_info["leds"])
        chase_groups = min(6, max(2, num_leds))

        for l_idx, led in enumerate(plate_info["leds"]):
            # Accurate NDC using actual plate width/height
            ndc_x = (led["x"] / float(plate_w_px) - 0.5) * 2.0
            ndc_y = (0.5 - led["y"] / float(plate_h_px)) * 2.0
            world_x = ndc_x * (actual_plane_w * 0.5)
            world_z = ndc_y * (actual_plane_h * 0.5)
            col_norm = led.get("norm_rgb", (1.0, 0.85, 0.1))

            # Determine exact beat frames for this LED based on pattern
            if led_pattern in ("rapid_alarm", "rapid_alarm_strobe"):
                led_hits = sorted(set(eighth_frames + all_drum_hits))
                peak_e, peak_em, dec = 16.0, 14.0, max(1, decay_f // 2)
            elif led_pattern in ("staggered", "chase"):
                grp = l_idx % chase_groups
                led_hits = [bf for b_i, bf in enumerate(chase_beats) if (b_i % chase_groups) == grp]
                if not led_hits:
                    led_hits = primary_beats
                peak_e, peak_em, dec = 14.0, 12.0, decay_f
            elif led_pattern == "alternating":
                led_hits = primary_beats if (l_idx % 2 == 0) else off_beats
                peak_e, peak_em, dec = 14.0, 12.0, decay_f
            else:  # slow_pulse (beat-synced pulse on kicks / quarter notes)
                led_hits = primary_beats if (l_idx % 3 != 2 or not off_beats) else off_beats
                peak_e, peak_em, dec = 12.0, 10.0, max(decay_f, int(round(beat_dur * 0.6 * fps)))

            code += f'''
# Button / LED {l_idx}
l_data = bpy.data.lights.new("LED_Light_{l_idx}", type='POINT')
l_data.color = ({col_norm[0]:.3f}, {col_norm[1]:.3f}, {col_norm[2]:.3f})
l_data.energy = 0.25
l_data.shadow_soft_size = 0.06
l_obj = bpy.data.objects.new("LED_{l_idx}", l_data)
led_col.objects.link(l_obj)
l_obj.location = ({world_x:.4f}, 2.45, {world_z:.4f})

# 3D Emissive Button Disc/Quad on plate surface
bpy.ops.mesh.primitive_plane_add(size=0.038, location=({world_x:.4f}, 2.485, {world_z:.4f}))
btn_mesh = bpy.context.active_object
btn_mesh.name = "ButtonQuad_{l_idx}"
btn_mesh.rotation_euler = (math.radians(90.0), 0.0, 0.0)

btn_mat = bpy.data.materials.new("ButtonMat_{l_idx}")
btn_nodes = btn_mat.node_tree.nodes
btn_nodes.clear()
btn_emit = btn_nodes.new('ShaderNodeEmission')
btn_emit.inputs['Color'].default_value = ({col_norm[0]:.3f}, {col_norm[1]:.3f}, {col_norm[2]:.3f}, 1.0)
btn_emit.inputs['Strength'].default_value = 0.45
btn_out = btn_nodes.new('ShaderNodeOutputMaterial')
btn_mat.node_tree.links.new(btn_emit.outputs['Emission'], btn_out.inputs['Surface'])
btn_mesh.data.materials.append(btn_mat)
led_col.objects.link(btn_mesh)

_keyframe_led_beats(l_data, btn_emit, {led_hits}, peak_energy={peak_e:.1f}, peak_emit={peak_em:.1f}, decay_frames={dec})
'''

    # --- 7. Radial Speed Lines Geometry Ribbons ---
    cfx = scene_meta.get("cinematic_fx", {})
    if cfx.get("speed_lines", False):
        code += f'''
# --- 7. Radial Speed Lines Geometry Ribbons ---
sl_mesh = bpy.data.meshes.new("SpeedLinesMesh")
bm_sl = bmesh.new()
rng_sl = random.Random({seed + 99})

for _ in range(40):
    angle = rng_sl.uniform(0.0, 2.0 * math.pi)
    r_in = rng_sl.uniform(2.8, 3.6)
    r_out = r_in + rng_sl.uniform(1.2, 2.5)
    width = 0.025
    
    ca = math.cos(angle)
    sa = math.sin(angle)
    nx = -sa * width
    nz = ca * width
    
    v1 = bm_sl.verts.new((ca * r_in + nx, 2.4, sa * r_in + nz))
    v2 = bm_sl.verts.new((ca * r_in - nx, 2.4, sa * r_in - nz))
    v3 = bm_sl.verts.new((ca * r_out - nx * 0.2, 2.4, sa * r_out - nz * 0.2))
    v4 = bm_sl.verts.new((ca * r_out + nx * 0.2, 2.4, sa * r_out + nz * 0.2))
    bm_sl.faces.new((v1, v2, v3, v4))

bm_sl.to_mesh(sl_mesh)
bm_sl.free()
sl_obj = bpy.data.objects.new("SpeedLines", sl_mesh)
scene.collection.objects.link(sl_obj)

sl_mat = bpy.data.materials.new("SpeedLinesMat")
sl_nodes = sl_mat.node_tree.nodes
sl_nodes.clear()
sl_emit = sl_nodes.new('ShaderNodeEmission')
sl_emit.inputs['Color'].default_value = (0.9, 0.95, 1.0, 1.0)
sl_emit.inputs['Strength'].default_value = 6.0
sl_out = sl_nodes.new('ShaderNodeOutputMaterial')
sl_mat.node_tree.links.new(sl_emit.outputs['Emission'], sl_out.inputs['Surface'])
sl_obj.data.materials.append(sl_mat)
'''

    # --- 8. Atmospheric Particles (Dust, Embers, Space Spores) ---
    part_type = cfx.get("particles", "none")
    if part_type in ("dust", "embers", "space_spores"):
        if part_type == "embers":
            p_col = (1.0, 0.45, 0.12, 1.0)
            p_str = 8.5
        elif part_type == "space_spores":
            p_col = (0.18, 1.0, 0.65, 1.0)
            p_str = 7.0
        else: # dust
            p_col = (0.92, 0.96, 1.0, 1.0)
            p_str = 3.5

        code += f'''
# --- 8. Atmospheric Particles ({part_type}) ---
part_mesh = bpy.data.meshes.new("StorymaskParticlesMesh")
bm_pt = bmesh.new()
rng_pt = random.Random({seed + 144})

for _ in range(70):
    px = rng_pt.uniform(-3.5, 3.5)
    py = rng_pt.uniform(0.6, 4.8)
    pz = rng_pt.uniform(-2.2, 2.2)
    sz = rng_pt.uniform(0.015, 0.045)
    v1 = bm_pt.verts.new((px - sz, py, pz))
    v2 = bm_pt.verts.new((px, py, pz + sz))
    v3 = bm_pt.verts.new((px + sz, py, pz))
    v4 = bm_pt.verts.new((px, py, pz - sz))
    bm_pt.faces.new((v1, v2, v3, v4))

bm_pt.to_mesh(part_mesh)
bm_pt.free()
part_obj = bpy.data.objects.new("StorymaskParticles", part_mesh)
scene.collection.objects.link(part_obj)

part_mat = bpy.data.materials.new("ParticlesMat")
pt_nodes = part_mat.node_tree.nodes
pt_nodes.clear()
pt_emit = pt_nodes.new('ShaderNodeEmission')
pt_emit.inputs['Color'].default_value = {p_col}
pt_emit.inputs['Strength'].default_value = {p_str}
pt_out = pt_nodes.new('ShaderNodeOutputMaterial')
part_mat.node_tree.links.new(pt_emit.outputs['Emission'], pt_out.inputs['Surface'])
part_obj.data.materials.append(part_mat)

part_obj.animation_data_clear()
part_obj.location = (-0.18, 0.0, -0.12)
part_obj.keyframe_insert(data_path="location", frame=1)
part_obj.location = (0.22, 0.0, 0.15)
part_obj.keyframe_insert(data_path="location", frame={total_frames})
'''

    # --- 9. High-Speed Energy Slashes ---
    if cfx.get("slashes", False):
        slash_f = min(20, max(5, total_frames // 3))
        slash_end_f = min(total_frames, slash_f + 7)
        code += f'''
# --- 9. High-Speed Energy Slashes ---
slash_mesh = bpy.data.meshes.new("EnergySlashMesh")
bm_slsh = bmesh.new()
s_w = 0.04
v1 = bm_slsh.verts.new((-3.2, 2.38, 2.1))
v2 = bm_slsh.verts.new((-3.2 + s_w, 2.38, 2.1 + s_w))
v3 = bm_slsh.verts.new((3.2 + s_w, 2.38, -1.8 + s_w))
v4 = bm_slsh.verts.new((3.2, 2.38, -1.8))
bm_slsh.faces.new((v1, v2, v3, v4))

v5 = bm_slsh.verts.new((2.8, 2.37, 1.9))
v6 = bm_slsh.verts.new((2.8 + s_w, 2.37, 1.9 + s_w))
v7 = bm_slsh.verts.new((-2.9 + s_w, 2.37, -1.5 + s_w))
v8 = bm_slsh.verts.new((-2.9, 2.37, -1.5))
bm_slsh.faces.new((v5, v6, v7, v8))

bm_slsh.to_mesh(slash_mesh)
bm_slsh.free()
slash_obj = bpy.data.objects.new("EnergySlashes", slash_mesh)
scene.collection.objects.link(slash_obj)

slash_mat = bpy.data.materials.new("EnergySlashMat")
slsh_nodes = slash_mat.node_tree.nodes
slsh_nodes.clear()
slsh_trans = slsh_nodes.new('ShaderNodeBsdfTransparent')
slsh_emit = slsh_nodes.new('ShaderNodeEmission')
slsh_emit.inputs['Color'].default_value = (0.3, 0.95, 1.0, 1.0)
slsh_emit.inputs['Strength'].default_value = 18.0
slsh_mix = slsh_nodes.new('ShaderNodeMixShader')
slsh_mix.inputs['Fac'].default_value = 0.0
slash_mat.node_tree.links.new(slsh_trans.outputs['BSDF'], slsh_mix.inputs[1])
slash_mat.node_tree.links.new(slsh_emit.outputs['Emission'], slsh_mix.inputs[2])
slsh_out = slsh_nodes.new('ShaderNodeOutputMaterial')
slash_mat.node_tree.links.new(slsh_mix.outputs['Shader'], slsh_out.inputs['Surface'])
if hasattr(slash_mat, 'blend_method'):
    slash_mat.blend_method = 'BLEND'
slash_obj.data.materials.append(slash_mat)

# Fade opacity cleanly to 0% AND hide mesh outside active frames (never leaves black lines)
slsh_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame=max(1, {slash_f} - 1))
slsh_mix.inputs['Fac'].default_value = 1.0
slsh_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame={slash_f})
slsh_mix.inputs['Fac'].default_value = 0.85
slsh_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame=min({total_frames}, {slash_f} + 2))
slsh_mix.inputs['Fac'].default_value = 0.0
slsh_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame={slash_end_f})

slash_obj.hide_render = True
slash_obj.keyframe_insert(data_path="hide_render", frame=1)
slash_obj.hide_render = False
slash_obj.keyframe_insert(data_path="hide_render", frame={slash_f})
slash_obj.hide_render = True
slash_obj.keyframe_insert(data_path="hide_render", frame={slash_end_f})
'''

    # --- 10. Impact Shockwave Ring & Debris Shards ---
    if cfx.get("shockwave", False):
        shock_f = min(15, max(4, total_frames // 4))
        shock_end_f = min(total_frames, shock_f + 12)
        debris_end_f = min(total_frames, shock_f + 13)
        code += f'''
# --- 10. Impact Shockwave Ring & Debris Shards ---
shock_mesh = bpy.data.meshes.new("ShockwaveMesh")
bm_sk = bmesh.new()
n_pts = 48
r_in, r_out = 0.88, 1.0
sk_verts = []
for i in range(n_pts):
    ang = 2.0 * math.pi * i / n_pts
    ca, sa = math.cos(ang), math.sin(ang)
    v_in = bm_sk.verts.new((ca * r_in, 2.36, sa * r_in))
    v_out = bm_sk.verts.new((ca * r_out, 2.36, sa * r_out))
    sk_verts.append((v_in, v_out))
for i in range(n_pts):
    i_next = (i + 1) % n_pts
    bm_sk.faces.new((sk_verts[i][0], sk_verts[i][1], sk_verts[i_next][1], sk_verts[i_next][0]))
bm_sk.to_mesh(shock_mesh)
bm_sk.free()

shock_obj = bpy.data.objects.new("ShockwaveRing", shock_mesh)
scene.collection.objects.link(shock_obj)

shock_mat = bpy.data.materials.new("ShockwaveMat")
sk_nodes = shock_mat.node_tree.nodes
sk_nodes.clear()
sk_trans = sk_nodes.new('ShaderNodeBsdfTransparent')
sk_emit = sk_nodes.new('ShaderNodeEmission')
sk_emit.inputs['Color'].default_value = (0.9, 0.98, 1.0, 1.0)
sk_emit.inputs['Strength'].default_value = 16.0
sk_mix = sk_nodes.new('ShaderNodeMixShader')
sk_mix.inputs['Fac'].default_value = 0.0
shock_mat.node_tree.links.new(sk_trans.outputs['BSDF'], sk_mix.inputs[1])
shock_mat.node_tree.links.new(sk_emit.outputs['Emission'], sk_mix.inputs[2])
sk_out = sk_nodes.new('ShaderNodeOutputMaterial')
shock_mat.node_tree.links.new(sk_mix.outputs['Shader'], sk_out.inputs['Surface'])
if hasattr(shock_mat, 'blend_method'):
    shock_mat.blend_method = 'BLEND'
shock_obj.data.materials.append(shock_mat)

shock_obj.scale = (0.05, 1.0, 0.05)
shock_obj.keyframe_insert(data_path="scale", frame=max(1, {shock_f} - 1))
sk_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame=max(1, {shock_f} - 1))

sk_mix.inputs['Fac'].default_value = 1.0
sk_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame={shock_f})
shock_obj.scale = (1.2, 1.0, 1.2)
shock_obj.keyframe_insert(data_path="scale", frame=min({total_frames}, {shock_f} + 4))

sk_mix.inputs['Fac'].default_value = 0.0
sk_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame={shock_end_f})
shock_obj.scale = (4.2, 1.0, 4.2)
shock_obj.keyframe_insert(data_path="scale", frame={shock_end_f})

shock_obj.hide_render = True
shock_obj.keyframe_insert(data_path="hide_render", frame=1)
shock_obj.hide_render = False
shock_obj.keyframe_insert(data_path="hide_render", frame={shock_f})
shock_obj.hide_render = True
shock_obj.keyframe_insert(data_path="hide_render", frame={shock_end_f})

# Bursting Debris Shards
debris_mesh = bpy.data.meshes.new("DebrisMesh")
bm_db = bmesh.new()
rng_db = random.Random({seed + 255})
for _ in range(28):
    ang = rng_db.uniform(0, 2.0 * math.pi)
    dist = rng_db.uniform(0.1, 0.3)
    dx = math.cos(ang) * dist
    dz = math.sin(ang) * dist
    sz = rng_db.uniform(0.02, 0.06)
    v1 = bm_db.verts.new((dx, 2.37, dz))
    v2 = bm_db.verts.new((dx + sz, 2.37, dz + sz * 0.7))
    v3 = bm_db.verts.new((dx - sz * 0.5, 2.37, dz + sz * 1.2))
    bm_db.faces.new((v1, v2, v3))
bm_db.to_mesh(debris_mesh)
bm_db.free()

debris_obj = bpy.data.objects.new("DebrisShards", debris_mesh)
scene.collection.objects.link(debris_obj)
debris_obj.data.materials.append(shock_mat)

debris_obj.scale = (0.1, 1.0, 0.1)
debris_obj.keyframe_insert(data_path="scale", frame={shock_f})
debris_obj.scale = (4.0, 1.0, 4.0)
debris_obj.keyframe_insert(data_path="scale", frame={debris_end_f})

debris_obj.hide_render = True
debris_obj.keyframe_insert(data_path="hide_render", frame=1)
debris_obj.hide_render = False
debris_obj.keyframe_insert(data_path="hide_render", frame={shock_f})
debris_obj.hide_render = True
debris_obj.keyframe_insert(data_path="hide_render", frame={debris_end_f})
'''

    # --- 11. Character Energy Aura & Power-Up ---
    aura_type = cfx.get("aura", "none")
    if aura_type in ("cyan", "gold", "crimson", "violet") and is_character_plate:
        aura_colors = {
            "gold": (1.0, 0.85, 0.15, 1.0),
            "cyan": (0.12, 0.95, 1.0, 1.0),
            "crimson": (1.0, 0.15, 0.25, 1.0),
            "violet": (0.82, 0.22, 1.0, 1.0),
        }
        au_col = aura_colors.get(aura_type, (0.12, 0.95, 1.0, 1.0))

        code += f'''
# --- 11. Character Energy Aura ({aura_type}) ---
aura_mesh = bpy.data.meshes.new("AuraMesh")
bm_au = bmesh.new()
n_au = 36
r_au_in, r_au_out = 1.0, 1.55
au_verts = []
for i in range(n_au):
    ang = 2.0 * math.pi * i / n_au
    ca, sa = math.cos(ang), math.sin(ang)
    v_in = bm_au.verts.new((ca * r_au_in * {actual_plane_w:.4f} * 0.52, 2.52, sa * r_au_in * {actual_plane_h:.4f} * 0.52))
    v_out = bm_au.verts.new((ca * r_au_out * {actual_plane_w:.4f} * 0.62, 2.52, sa * r_au_out * {actual_plane_h:.4f} * 0.62))
    au_verts.append((v_in, v_out))
for i in range(n_au):
    i_next = (i + 1) % n_au
    bm_au.faces.new((au_verts[i][0], au_verts[i][1], au_verts[i_next][1], au_verts[i_next][0]))
bm_au.to_mesh(aura_mesh)
bm_au.free()

aura_obj = bpy.data.objects.new("CharacterAura", aura_mesh)
scene.collection.objects.link(aura_obj)

aura_mat = bpy.data.materials.new("AuraMat")
au_nodes = aura_mat.node_tree.nodes
au_nodes.clear()
au_emit = au_nodes.new('ShaderNodeEmission')
au_emit.inputs['Color'].default_value = {au_col}
au_emit.inputs['Strength'].default_value = 4.0
au_out = au_nodes.new('ShaderNodeOutputMaterial')
aura_mat.node_tree.links.new(au_emit.outputs['Emission'], au_out.inputs['Surface'])
aura_obj.data.materials.append(aura_mat)

# Pulsating aura intensity
for f in range(1, {total_frames}, 12):
    au_emit.inputs['Strength'].default_value = 8.5
    au_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=f)
    au_emit.inputs['Strength'].default_value = 2.0
    au_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=min({total_frames}, f + 6))
'''

    # --- 12. Impact Frames Flash ---
    if cfx.get("impact_frames", False):
        imp_f = min(15, max(4, total_frames // 4))
        code += f'''
# --- 12. Impact Frames Flash ---
sun_data.keyframe_insert(data_path="energy", frame=max(1, {imp_f} - 1))
sun_data.energy = 45.0
sun_data.keyframe_insert(data_path="energy", frame={imp_f})
sun_data.energy = 4.2
sun_data.keyframe_insert(data_path="energy", frame={imp_f} + 2)
'''

    # --- 13. Background-Only Lightning FX (Strictly behind all foreground/parallax layers) ---
    if lightning_mode:
        lightning_events = _plan_lightning_events(
            total_frames=total_frames,
            fps=fps,
            duration=duration,
            mode=lightning_mode,
            seed=seed,
            beat_events=scene_meta.get("beat_events"),
        )
        if lightning_events:
            # Place all lightning bolts strictly behind every foreground/parallax layer
            bolt_y = (bg_depth - 0.12) if (bg_depth is not None) else (max_layer_depth + 4.0)
            glow_y = bolt_y + 0.03
            _sensor_h = 36.0 * (768.0 / 1376.0)
            _fov_y = 2.0 * math.atan((_sensor_h * 0.5) / 50.0)
            vis_h = 2.0 * bolt_y * math.tan(_fov_y * 0.5)
            vis_w = vis_h * (1376.0 / 768.0)
            u = max(1, int(round(fps / 15.0)))

            # Build strictly monotonic background flash keyframes
            bg_kf_map: Dict[int, Tuple[float, float]] = {1: (1.05, 0.0), total_frames: (1.05, 0.0)}
            for ev in lightning_events:
                f0 = ev["frame"]
                inten = ev["intensity"]
                if ev["kind"] == "bolt":
                    env = [
                        (f0 - 1, 1.05, 0.0),
                        (f0, 1.05 + 1.55 * inten, 0.36 * inten),
                        (f0 + u, 1.05 + 0.32 * inten, 0.07 * inten),
                        (f0 + 2 * u, 1.05 + 2.05 * inten, 0.52 * inten),
                        (f0 + 3 * u, 1.05 + 0.55 * inten, 0.12 * inten),
                        (f0 + 5 * u, 1.05 + 0.12 * inten, 0.02 * inten),
                        (f0 + 6 * u, 1.05, 0.0),
                    ]
                else:
                    env = [
                        (f0 - 1, 1.05, 0.0),
                        (f0, 1.05 + 0.85 * inten, 0.22 * inten),
                        (f0 + u, 1.05 + 0.22 * inten, 0.05 * inten),
                        (f0 + 2 * u, 1.05 + 0.65 * inten, 0.16 * inten),
                        (f0 + 4 * u, 1.05, 0.0),
                    ]
                for fr_raw, s_val, add_val in env:
                    fr = max(1, min(total_frames, fr_raw))
                    prev_s, prev_a = bg_kf_map.get(fr, (1.05, 0.0))
                    bg_kf_map[fr] = (max(prev_s, round(s_val, 4)), max(prev_a, round(add_val, 4)))

            bg_kf_sorted = sorted(bg_kf_map.items())

            code += f'''
# --- 13. Background-Only Lightning FX (mode={lightning_mode!r}, bolt_y={bolt_y:.3f} > max_layer_depth={max_layer_depth:.3f}) ---
_ln_bg_keyframes = {bg_kf_sorted!r}
'''
            if bg_path:
                code += '''
for _ln_f, (_ln_str, _ln_add) in _ln_bg_keyframes:
    bg_emit.inputs['Strength'].default_value = _ln_str
    bg_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=_ln_f)
    bg_lightning_emit.inputs['Strength'].default_value = _ln_add
    bg_lightning_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=_ln_f)
if bg_mat.node_tree.animation_data and bg_mat.node_tree.animation_data.action:
    for _fc in getattr(bg_mat.node_tree.animation_data.action, "fcurves", None) or []:
        for _kp in _fc.keyframe_points:
            _kp.interpolation = 'LINEAR'
'''
            else:
                # Pure 3D world background (no 2D background plate): flash only the world backdrop
                code += '''
for _ln_f, (_ln_str, _ln_add) in _ln_bg_keyframes:
    _w_flash = min(1.0, _ln_add * 1.35)
    _w_bg.inputs['Color'].default_value = (
        0.004 + 0.42 * _w_flash,
        0.006 + 0.56 * _w_flash,
        0.016 + 0.85 * _w_flash,
        1.0,
    )
    _w_bg.inputs['Color'].keyframe_insert(data_path="default_value", frame=_ln_f)
    _w_bg.inputs['Strength'].default_value = 1.0 + _ln_add * 2.2
    _w_bg.inputs['Strength'].keyframe_insert(data_path="default_value", frame=_ln_f)
if scene.world.node_tree.animation_data and scene.world.node_tree.animation_data.action:
    for _fc in getattr(scene.world.node_tree.animation_data.action, "fcurves", None) or []:
        for _kp in _fc.keyframe_points:
            _kp.interpolation = 'LINEAR'
'''

            bolt_events = [ev for ev in lightning_events if ev["kind"] == "bolt"]
            if bolt_events:
                code += f'''
def _add_lightning_ribbon(bm, pts, y_pos, half_w_start, half_w_end):
    n = len(pts)
    if n < 2:
        return
    for idx in range(n - 1):
        x0, z0 = pts[idx]
        x1, z1 = pts[idx + 1]
        dx = x1 - x0
        dz = z1 - z0
        seg_len = math.hypot(dx, dz)
        if seg_len < 1e-6:
            continue
        nx = -dz / seg_len
        nz = dx / seg_len
        t0 = idx / float(n - 1)
        t1 = (idx + 1) / float(n - 1)
        w0 = half_w_start * (1.0 - t0) + half_w_end * t0
        w1 = half_w_start * (1.0 - t1) + half_w_end * t1
        v1 = bm.verts.new((x0 + nx * w0, y_pos, z0 + nz * w0))
        v2 = bm.verts.new((x0 - nx * w0, y_pos, z0 - nz * w0))
        v3 = bm.verts.new((x1 - nx * w1, y_pos, z1 - nz * w1))
        v4 = bm.verts.new((x1 + nx * w1, y_pos, z1 + nz * w1))
        bm.faces.new((v1, v2, v3, v4))

_ln_col = bpy.data.collections.new("BackgroundLightning")
scene.collection.children.link(_ln_col)
_ln_rng = random.Random({seed + 733})
_ln_bolt_y = {bolt_y:.4f}
_ln_glow_y = {glow_y:.4f}
_ln_vis_w = {vis_w:.4f}
_ln_vis_h = {vis_h:.4f}
_ln_u = {u}
_ln_bolt_events = {bolt_events!r}

for _b_idx, _b_ev in enumerate(_ln_bolt_events):
    _f0 = _b_ev["frame"]
    _f_end = min({total_frames}, _f0 + 5 * _ln_u)
    _inten = _b_ev["intensity"]

    # Build jagged main trunk from upper sky downward
    _x_start = _ln_rng.uniform(-0.36 * _ln_vis_w, 0.36 * _ln_vis_w)
    _z_start = 0.54 * _ln_vis_h
    _x_end = _x_start + _ln_rng.uniform(-0.20 * _ln_vis_w, 0.20 * _ln_vis_w)
    _z_end = _ln_rng.uniform(-0.34 * _ln_vis_h, -0.02 * _ln_vis_h)
    _n_segs = 14
    _trunk = []
    for _si in range(_n_segs + 1):
        _t = _si / float(_n_segs)
        _bx = _x_start + (_x_end - _x_start) * _t
        _bz = _z_start + (_z_end - _z_start) * _t
        if 0 < _si < _n_segs:
            _jitter_amp = 0.048 * _ln_vis_w * (1.0 - 0.35 * abs(2.0 * _t - 1.0))
            _bx += _ln_rng.uniform(-_jitter_amp, _jitter_amp)
            _bz += _ln_rng.uniform(-0.015 * _ln_vis_h, 0.015 * _ln_vis_h)
        _trunk.append((_bx, _bz))

    # Build 2-3 forked branches off intermediate trunk vertices
    _branches = []
    _n_br = _ln_rng.randint(2, 3)
    _br_anchors = _ln_rng.sample(range(3, _n_segs - 2), _n_br)
    for _ai in _br_anchors:
        _ax, _az = _trunk[_ai]
        _dir_s = -1.0 if _ln_rng.random() < 0.5 else 1.0
        _br_len_x = _dir_s * _ln_rng.uniform(0.08, 0.22) * _ln_vis_w
        _br_len_z = -_ln_rng.uniform(0.12, 0.30) * _ln_vis_h
        _br_pts = [(_ax, _az)]
        _br_segs = 5
        for _bi in range(1, _br_segs + 1):
            _bt = _bi / float(_br_segs)
            _px = _ax + _br_len_x * _bt + _ln_rng.uniform(-0.024, 0.024) * _ln_vis_w
            _pz = _az + _br_len_z * _bt + _ln_rng.uniform(-0.012, 0.012) * _ln_vis_h
            _br_pts.append((_px, _pz))
        _branches.append(_br_pts)

    _core_w = 0.0042 * _ln_vis_h
    _glow_w = 0.0175 * _ln_vis_h

    # Core bright white-cyan bolt mesh (local y=0; object origin placed at _ln_bolt_y for EEVEE depth sorting)
    _core_mesh = bpy.data.meshes.new(f"LightningBoltCoreMesh_{{_b_idx}}")
    _bm_c = bmesh.new()
    _add_lightning_ribbon(_bm_c, _trunk, 0.0, _core_w * 1.25, _core_w * 0.35)
    for _br in _branches:
        _add_lightning_ribbon(_bm_c, _br, 0.0, _core_w * 0.65, _core_w * 0.12)
    _bm_c.to_mesh(_core_mesh)
    _bm_c.free()
    _core_obj = bpy.data.objects.new(f"BackgroundLightningBolt_{{_b_idx}}", _core_mesh)
    _core_obj.location = (0.0, _ln_bolt_y, 0.0)
    _ln_col.objects.link(_core_obj)

    # Opaque emission core (always renders in opaque pass strictly behind all alpha-blended layers)
    _core_mat = bpy.data.materials.new(f"LightningBoltCoreMat_{{_b_idx}}")
    _cn = _core_mat.node_tree.nodes
    _cn.clear()
    _c_emit = _cn.new('ShaderNodeEmission')
    _c_emit.inputs['Color'].default_value = (0.94, 0.98, 1.0, 1.0)
    _c_emit.inputs['Strength'].default_value = 0.0
    _c_out = _cn.new('ShaderNodeOutputMaterial')
    _core_mat.node_tree.links.new(_c_emit.outputs['Emission'], _c_out.inputs['Surface'])
    if hasattr(_core_mat, 'blend_method'):
        _core_mat.blend_method = 'OPAQUE'
    _core_obj.data.materials.append(_core_mat)

    # Outer electric blue halo mesh (local y=0; object origin placed at _ln_glow_y > max_layer_depth)
    _glow_mesh = bpy.data.meshes.new(f"LightningBoltGlowMesh_{{_b_idx}}")
    _bm_g = bmesh.new()
    _add_lightning_ribbon(_bm_g, _trunk, 0.0, _glow_w * 1.2, _glow_w * 0.45)
    for _br in _branches:
        _add_lightning_ribbon(_bm_g, _br, 0.0, _glow_w * 0.65, _glow_w * 0.18)
    _bm_g.to_mesh(_glow_mesh)
    _bm_g.free()
    _glow_obj = bpy.data.objects.new(f"BackgroundLightningGlow_{{_b_idx}}", _glow_mesh)
    _glow_obj.location = (0.0, _ln_glow_y, 0.0)
    _ln_col.objects.link(_glow_obj)

    _glow_mat = bpy.data.materials.new(f"LightningBoltGlowMat_{{_b_idx}}")
    _gn = _glow_mat.node_tree.nodes
    _gn.clear()
    _g_trans = _gn.new('ShaderNodeBsdfTransparent')
    _g_emit = _gn.new('ShaderNodeEmission')
    _g_emit.inputs['Color'].default_value = (0.38, 0.68, 1.0, 1.0)
    _g_emit.inputs['Strength'].default_value = 7.5 * _inten
    _g_mix = _gn.new('ShaderNodeMixShader')
    _g_mix.inputs['Fac'].default_value = 0.0
    _glow_mat.node_tree.links.new(_g_trans.outputs['BSDF'], _g_mix.inputs[1])
    _glow_mat.node_tree.links.new(_g_emit.outputs['Emission'], _g_mix.inputs[2])
    _g_out = _gn.new('ShaderNodeOutputMaterial')
    _glow_mat.node_tree.links.new(_g_mix.outputs['Shader'], _g_out.inputs['Surface'])
    if hasattr(_glow_mat, 'blend_method'):
        _glow_mat.blend_method = 'BLEND'
    if hasattr(_glow_mat, 'show_transparent_back'):
        _glow_mat.show_transparent_back = False
    _glow_obj.data.materials.append(_glow_mat)

    # Double-flicker visibility & opacity envelope (strictly hidden outside active frames)
    _bolt_env = [
        (max(1, _f0 - 1), 0.0),
        (_f0, 1.0),
        (min({total_frames}, _f0 + _ln_u), 0.25),
        (min({total_frames}, _f0 + 2 * _ln_u), 1.0),
        (min({total_frames}, _f0 + 3 * _ln_u), 0.35),
        (_f_end, 0.0),
    ]
    for _bf, _bfac in _bolt_env:
        _c_emit.inputs['Strength'].default_value = 22.0 * _inten * _bfac
        _c_emit.inputs['Strength'].keyframe_insert(data_path="default_value", frame=_bf)
        _g_mix.inputs['Fac'].default_value = _bfac * 0.42
        _g_mix.inputs['Fac'].keyframe_insert(data_path="default_value", frame=_bf)

    for _m_anim in (_core_mat, _glow_mat):
        if _m_anim.node_tree.animation_data and _m_anim.node_tree.animation_data.action:
            for _fc in getattr(_m_anim.node_tree.animation_data.action, "fcurves", None) or []:
                for _kp in _fc.keyframe_points:
                    _kp.interpolation = 'LINEAR'

    for _b_obj in (_core_obj, _glow_obj):
        _b_obj.hide_render = True
        _b_obj.keyframe_insert(data_path="hide_render", frame=1)
        _b_obj.hide_render = False
        _b_obj.keyframe_insert(data_path="hide_render", frame=_f0)
        _b_obj.hide_render = True
        _b_obj.keyframe_insert(data_path="hide_render", frame=_f_end)
'''

    return code + "\n"
