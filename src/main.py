#!/usr/bin/env python3
"""
musicvid main entry point
Supports:
  - Draft mode (-draft): 320x200 ultrafast render + .musicvid.json project export
  - Final mode (-final / -project <file>): 1080p high-res render using exact same cuts
"""

import sys
import os
import atexit
from .process_cleanup import init_cleanup, cleanup_all_processes

def _restore_terminal():
    try:
        if sys.stdin.isatty():
            os.system("stty echo icanon 2>/dev/null")
    except Exception:
        pass

atexit.register(_restore_terminal)

def format_time_code(seconds):
    """Formats seconds into HH:MM:SS.d format (e.g. 00:00:11.7)."""
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60.0
    return f"{h:02d}:{m:02d}:{s:04.1f}"

from .cli import parse_args, normalize_overlay_style
from .bottom_visualizers import normalize_bottom_bar_mode
from .config import load_config, get_config
from .audio_info import get_audio_info
from .midi_analyzer import MidiAnalysis, slice_midi_notes_for_segment
from .video_source import VideoSourceManager, clear_cache_directory
from .cut_scheduler import CutScheduler
from .fx_compositor import FxCompositor
from .theme_profile import get_theme_profile
from .blender.registry import resolve_scene_type
from .blender.turntable_label import extract_label_metadata


def _segment_midi_notes(theme_name, midi_analysis, start_time, duration):
    """Returns sliced MIDI notes for MIDI-reactive themes, or None for other themes."""
    if resolve_scene_type(theme_name)[0] in (
        "note_highway",
        "wipeout_circuit",
        "glider_recon",
        "mainframe_vault",
        "modular_rack",
        "storymask",
        "dark_nebula",
        "dark_vortex",
    ):
        return slice_midi_notes_for_segment(midi_analysis, start_time, duration)
    return None


def _segment_turntable_meta(theme_name, args, midi_analysis, start_time, total_duration):
    """Returns piece & label metadata for turntable segments, or None for other themes."""
    if resolve_scene_type(theme_name)[0] != "turntable":
        return None
    cfg = getattr(args, "config_data", None) or get_config()
    label_info = extract_label_metadata(
        cfg=cfg,
        audio_path=getattr(args, "inaudio", None),
        title_override=getattr(args, "title", None),
    )
    return {
        "title": label_info["title"],
        "artist": label_info["artist"],
        "subtitle": label_info["subtitle"],
        "end_banner_lead_sec": label_info["end_banner_lead_sec"],
        "credits_lines": label_info["credits_lines"],
        "start_time": float(start_time),
        "total_duration": float(total_duration),
        "bpm": float(getattr(midi_analysis, "bpm", 120.0) or 120.0),
        "pitch": int(getattr(args, "pitch", 63) or 63),
        "section_markers": list(getattr(midi_analysis, "section_markers", []) or []),
    }


def _segment_backrooms_meta(theme_name, args, midi_analysis, loud_peaks, start_time, duration, section_label="", clip_index=1, seed=0):
    """Returns audio/MIDI telemetry metadata for diegetic Backrooms wall posters, staves, CRTs, and beat-synced rooms."""
    if resolve_scene_type(theme_name)[0] != "backrooms":
        return None
    cfg = getattr(args, "config_data", None) or get_config()
    audio_path = getattr(args, "inaudio", None)
    label_info = extract_label_metadata(
        cfg=cfg,
        audio_path=audio_path,
        title_override=getattr(args, "title", None),
    )
    t0 = float(start_time)
    t1 = t0 + float(duration)

    # Collect relative snare/crash/loud-peak timestamps for beat-synced fluorescent flicker & entity timing
    beat_hits = []
    for ev_list in (
        getattr(midi_analysis, "snares", None) or [],
        getattr(midi_analysis, "crashes", None) or [],
    ):
        for ev in ev_list:
            et = float(ev[0] if isinstance(ev, (tuple, list)) else ev)
            if t0 <= et <= t1:
                beat_hits.append(round(et - t0, 3))
    for lp in (loud_peaks or []):
        lt = float(lp)
        if t0 <= lt <= t1:
            beat_hits.append(round(lt - t0, 3))
    beat_hits = sorted(set(beat_hits))

    seg_notes = slice_midi_notes_for_segment(midi_analysis, t0, float(duration)) if midi_analysis else []
    return {
        "title": label_info["title"],
        "artist": label_info["artist"],
        "audio_path": os.path.abspath(audio_path) if audio_path and os.path.isfile(audio_path) else None,
        "start_time": t0,
        "duration": float(duration),
        "bpm": float(getattr(midi_analysis, "bpm", 120.0) or 120.0),
        "section_label": str(section_label or ""),
        "section_markers": list(getattr(midi_analysis, "section_markers", []) or []),
        "beat_hits": beat_hits,
        "midi_notes": seg_notes,
        "clip_index": int(clip_index),
        "seed": int(seed or 0),
    }


def _segment_scene_meta(theme_name, args, midi_analysis, loud_peaks, start_time, duration, section_label="", clip_index=1, seed=0):
    """Returns segment audio/MIDI telemetry (BPM, section cue, beat hits, audio slice) for audio-reactive 3D EEVEE themes."""
    if resolve_scene_type(theme_name)[0] not in ("glider_recon", "mainframe_vault", "modular_rack"):
        return None
    cfg = getattr(args, "config_data", None) or get_config()
    audio_path = getattr(args, "inaudio", None)
    label_info = extract_label_metadata(
        cfg=cfg,
        audio_path=audio_path,
        title_override=getattr(args, "title", None),
    )
    t0 = float(start_time)
    t1 = t0 + float(duration)

    beat_hits = []
    kicks = []
    for k_ev in (getattr(midi_analysis, "kicks", None) or []):
        kt = float(k_ev[0] if isinstance(k_ev, (tuple, list)) else k_ev)
        if t0 <= kt <= t1:
            kicks.append(round(kt - t0, 3))
    for ev_list in (
        getattr(midi_analysis, "snares", None) or [],
        getattr(midi_analysis, "crashes", None) or [],
    ):
        for ev in ev_list:
            et = float(ev[0] if isinstance(ev, (tuple, list)) else ev)
            if t0 <= et <= t1:
                beat_hits.append(round(et - t0, 3))
    for lp in (loud_peaks or []):
        lt = float(lp)
        if t0 <= lt <= t1:
            beat_hits.append(round(lt - t0, 3))

    active_sec = str(section_label or "").strip()
    if not active_sec:
        for m_t, m_lbl in (getattr(midi_analysis, "section_markers", None) or []):
            if float(m_t) <= t0 + 0.35:
                active_sec = str(m_lbl or "").strip()

    return {
        "title": label_info["title"],
        "audio_path": os.path.abspath(audio_path) if audio_path and os.path.isfile(audio_path) else None,
        "start_time": t0,
        "duration": float(duration),
        "bpm": float(getattr(midi_analysis, "bpm", 170.0) or 170.0),
        "section_label": active_sec or "ACTIVE",
        "kicks": sorted(set(kicks)),
        "beat_hits": sorted(set(beat_hits)),
        "clip_index": int(clip_index),
        "seed": int(seed or 0),
    }


def apply_project_metadata(args, meta):
    """Restores project metadata onto parsed CLI args unless explicitly overridden."""
    if not args.config and meta.get("config"):
        meta_cfg_path = meta["config"]
        if os.path.isfile(meta_cfg_path):
            args.config = meta_cfg_path
            args.config_data = load_config(meta_cfg_path, force_reload=True)
            if not getattr(args, "overlay_style_explicit", False):
                args.overlay_style = normalize_overlay_style(
                    args.config_data.get("overlays", {}).get("style", "corners")
                )
            if not getattr(args, "bottom_bar_explicit", False):
                args.bottom_bar = normalize_bottom_bar_mode(
                    args.config_data.get("overlays", {}).get("bottom_bar", "cycle")
                )
        else:
            print(f"[!] Warning: Saved config file not found: {meta_cfg_path}")

    args.inaudio = args.inaudio or meta.get("audio")
    args.inmidi = args.inmidi or meta.get("midi")
    args.genre = meta.get("genre", args.genre)
    args.theme_list = meta.get("themes", args.theme_list)
    if args.seed is None and "seed" in meta:
        args.seed = int(meta["seed"])
    if not args.palette and "palette" in meta:
        args.palette = meta["palette"]
    if not args.piano_dir and "piano_dir" in meta:
        args.piano_dir = meta["piano_dir"]
    if args.pitch == 63 and "pitch" in meta:
        args.pitch = int(meta["pitch"])
    if not getattr(args, "title", None) and "title" in meta:
        args.title = meta["title"]
    if not getattr(args, "overlay_style_explicit", False) and "overlay_style" in meta:
        args.overlay_style = normalize_overlay_style(meta["overlay_style"])
    if not getattr(args, "bottom_bar_explicit", False) and "bottom_bar" in meta:
        args.bottom_bar = normalize_bottom_bar_mode(meta["bottom_bar"])


def build_project_metadata(args, midi_analysis, theme_profile, seed, loud_peaks):
    """Builds the metadata dictionary persisted to .musicvid.json."""
    metadata = {
        "audio": os.path.abspath(args.inaudio),
        "midi": os.path.abspath(args.inmidi),
        "genre": args.genre,
        "themes": args.theme_list,
        "seed": seed,
        "midi_hash": midi_analysis.midi_hash,
        "palette": theme_profile.id,
        "piano_dir": theme_profile.piano_direction,
        "bpm": midi_analysis.bpm,
        "fps": args.fps,
        "pitch": args.pitch,
        "overlay_style": args.overlay_style,
        "bottom_bar": getattr(args, "bottom_bar", "cycle"),
        "loud_peaks": loud_peaks,
    }
    if args.config:
        metadata["config"] = os.path.abspath(args.config)
    if getattr(args, "title", None):
        metadata["title"] = args.title
    return metadata


def _run_main():
    args = parse_args()

    if args.clearcache and not args.outvideo:
        mode_label = "CLEAR CACHE"
    else:
        mode_label = "DRAFT (320x200 Ultrafast)" if args.draft else "FINAL / HIGH-RES"
        if args.project:
            mode_label += f" [From Project: {os.path.basename(args.project)}]"

    print("=" * 60)
    print("  musicvid - Beat-Synchronized Music Video Generator")
    print(f"  Mode: {mode_label}")
    print("=" * 60)

    if args.clearcache:
        count, freed = clear_cache_directory(args.cache_dir)
        mb_str = f"{freed / (1024 * 1024):.2f} MB" if freed >= 1024 * 1024 else f"{freed / 1024:.1f} KB"
        print(f"[*] Cleared cache directory: {os.path.abspath(args.cache_dir)}")
        print(f"    --> Removed {count} cached files ({mb_str} freed).")
        if not args.outvideo:
            return
        print()

    # Load project timeline if provided
    project_timeline = None
    if args.project:
        if not os.path.exists(args.project):
            sys.exit(f"Error: Project file not found: {args.project}")
        print(f"[*] Loading project file: {args.project}")
        proj_data = CutScheduler.load_project(args.project)
        meta = proj_data.get("metadata", {})
        apply_project_metadata(args, meta)
        project_timeline = proj_data.get("timeline", [])
    elif getattr(args, "story", None):
        if not os.path.exists(args.story):
            sys.exit(f"Error: Story file not found: {args.story}")
        print(f"[*] Loading story file: {args.story}")
        from .story import load_story, validate_story_assets
        story_data = load_story(args.story)
        try:
            validate_story_assets(story_data)
        except (ValueError, FileNotFoundError) as e:
            sys.exit(f"Error: {e}")
        args._story_data = story_data

    if args.config:
        print(f"[*] Config      : {args.config}")
    print(f"[*] Audio Input : {args.inaudio}")
    print(f"[*] MIDI Input  : {args.inmidi}")
    if args.pitch != 63:
        tf = (128.0 - (args.pitch + 1)) / 64.0
        print(f"[*] Pitch       : {args.pitch} (time compensation factor: {round(tf, 6)}, {round(1.0/tf, 4)}x speed)")
    else:
        print(f"[*] Pitch       : {args.pitch} (default / 1.0x)")
    print(f"[*] Output MP4  : {args.outvideo}")
    print(f"[*] Resolution  : {args.width}x{args.height} ({args.fps} FPS)")
    print(f"[*] Genre       : {args.genre}")
    print(f"[*] Themes      : {', '.join(args.theme_list)}")
    print(f"[*] Overlay Layout: {args.overlay_style}")
    if args.fresh:
        print("[*] Fresh Mode   : Active (ignoring clip cache, forcing fresh 3D renders)")
        import shutil
        shutil.rmtree("/tmp/musicvid_storymask_plates", ignore_errors=True)

    # Audio analysis & peak detection
    try:
        audio_info = get_audio_info(args.inaudio, total_duration=args.preview)
        total_duration = audio_info["duration"]
        if args.preview:
            total_duration = min(total_duration, args.preview)
        print(f"[*] Audio length: {round(total_duration, 2)}s")
        loud_peaks = audio_info.get("loud_peaks", [])
        if args.preview:
            loud_peaks = [p for p in loud_peaks if p <= args.preview]
        if loud_peaks:
            peaks_summary = ", ".join(f"{round(p, 1)}s" for p in loud_peaks)
            print(f"[*] Detected Audio Peaks: {len(loud_peaks)} loud moments for drop flashing ({peaks_summary})")
    except Exception as e:
        sys.exit(f"Error analyzing audio: {e}")

    # MIDI analysis & event detection
    try:
        print(f"[*] Parsing MIDI events from {args.inmidi}...")
        midi_analysis = MidiAnalysis(args.inmidi, total_audio_duration=total_duration, pitch=args.pitch)
        print(f"[*] Detected BPM: ~{midi_analysis.bpm} (Time Sig: {midi_analysis.time_signature[0]}/{midi_analysis.time_signature[1]})")
        print(f"[*] Detected Events: {len(midi_analysis.kicks)} kicks, {len(midi_analysis.snares)} snares, {len(midi_analysis.crashes)} crashes")
        if midi_analysis.section_markers:
            marker_summary = ", ".join([f"{lbl}@{round(t, 1)}s" for t, lbl in midi_analysis.section_markers[:8]])
            print(f"[*] Detected Section Markers: {len(midi_analysis.section_markers)} sections ({marker_summary})")

        # Derive cohesive visual theme and deterministic master seed from MIDI
        master_seed = args.seed if args.seed is not None else midi_analysis.seed
        palette_override = args.palette
        active_themes = getattr(args, "theme_list", None) or ([t.strip() for t in args.themes.split(",") if t.strip()] if args.themes else [])
        if palette_override is None and len(active_themes) == 1:
            palette_override = active_themes[0]
        theme_profile = get_theme_profile(
            seed=master_seed,
            override_palette=palette_override,
            override_direction=args.piano_dir
        )
        print(f"[*] MIDI Fingerprint: {midi_analysis.midi_hash[:12]}... (Master Seed: {master_seed})")
        print(f"[*] Visual Theme    : {theme_profile.name} [Palette: {theme_profile.id}]")
        print(f"[*] UI Overlays     : Font: '{theme_profile.font_name}', Piano: {theme_profile.piano_direction.upper()} (solid keys), Spectrogram: {theme_profile.spectrum_lut_style}")
    except Exception as e:
        sys.exit(f"Error parsing MIDI: {e}")

    # Video source initialization
    try:
        print(f"[*] Sourcing and standardizing video clips to {args.width}x{args.height}...")
        src_mgr = VideoSourceManager(
            cache_dir=args.cache_dir,
            width=args.width,
            height=args.height,
            fps=args.fps,
            fresh=args.fresh,
            seed=master_seed
        )
    except Exception as e:
        sys.exit(f"Error initializing clip manager: {e}")

    # Build or reconstruct timeline
    timeline = []
    if getattr(args, "_story_data", None) and not project_timeline:
        from .story import compile_story_timeline
        measure_cuts = getattr(midi_analysis, "measure_cuts", None)
        compiled_scenes = compile_story_timeline(args._story_data, total_duration=total_duration, measure_cuts=measure_cuts)
        project_timeline = []
        for idx, sc in enumerate(compiled_scenes):
            sc_theme = str(sc.get("theme") or "storymask").strip() or "storymask"
            is_storymask_scene = sc_theme.lower() in ("storymask", "story_mask")
            entry = {
                "theme": sc_theme,
                "clip_index": idx + 1,
                "start_time": sc["start_time"],
                "duration": sc["duration"],
                "blender_fx": sc.get("blender_fx", "bloom_glare"),
                "section_label": sc.get("description", f"SCENE_{idx + 1}"),
            }
            if is_storymask_scene:
                entry["scene_meta"] = {
                    "plate": sc.get("plate"),
                    "background": sc.get("background") if "background" in sc else None,
                    "video": sc.get("video"),
                    "video_start": sc.get("video_start", 0.0),
                    "camera": sc.get("camera", {}),
                    "windows": sc.get("windows", {}),
                    "terminals": sc.get("terminals", {}),
                    "leds": sc.get("leds", {}),
                    "cinematic_fx": sc.get("cinematic_fx", {}),
                }
                if sc.get("layers"):
                    entry["scene_meta"]["layers"] = sc["layers"]
                if sc.get("art_dir"):
                    entry["scene_meta"]["art_dir"] = sc["art_dir"]
                if "background" not in sc:
                    entry["scene_meta"].pop("background", None)
                if sc.get("background_theme"):
                    entry["scene_meta"]["background_theme"] = sc["background_theme"]
                if "background_start" in sc:
                    entry["scene_meta"]["background_start"] = sc.get("background_start", 0.0)
                if sc.get("border_image"):
                    entry["scene_meta"]["border_image"] = sc["border_image"]
            else:
                non_sm_meta = {}
                if sc.get("background") is not None:
                    non_sm_meta["background"] = sc.get("background")
                if sc.get("art_dir"):
                    non_sm_meta["art_dir"] = sc["art_dir"]
                if sc.get("border_image"):
                    non_sm_meta["border_image"] = sc["border_image"]
                if sc.get("space_mode") is not None:
                    non_sm_meta["space_mode"] = sc["space_mode"]
                if non_sm_meta:
                    entry["scene_meta"] = non_sm_meta
            project_timeline.append(entry)

    if project_timeline:
        # Reconstruct exact cut sequence from project file at the current resolution
        CutScheduler.ensure_unique_blender_fx(project_timeline, seed=master_seed)
        if not any("wireframe_flash" in s for s in project_timeline):
            CutScheduler.schedule_wireframe_flashes(project_timeline, midi_analysis=midi_analysis, loud_peaks=loud_peaks, fps=args.fps, seed=master_seed)
        # Quantize segment boundaries cumulatively to args.fps to prevent per-cut A/V drift
        _cum_frames = 0
        for _seg in project_timeline:
            _target_end = float(_seg.get("start_time", 0.0)) + float(_seg.get("duration", 0.5))
            _target_cum = max(_cum_frames + 1, int(round(_target_end * args.fps)))
            _seg_frames = _target_cum - _cum_frames
            _seg["start_time"] = _cum_frames / float(args.fps)
            _seg["duration"] = _seg_frames / float(args.fps)
            _cum_frames = _target_cum

        print(f"[*] Rendering {len(project_timeline)} unique 3D timeline segments from project file...")
        for seg_i, seg in enumerate(project_timeline):
            if args.preview and seg["start_time"] >= args.preview:
                break
            dur = seg["duration"]
            if args.preview and (seg["start_time"] + dur) > args.preview:
                dur = args.preview - seg["start_time"]
            unique_idx = seg_i + 1
            seg_fx = seg.get("blender_fx", "none")
            seg_wf = seg.get("wireframe_flash")
            fx_lbl = f", FX: {seg_fx}" if seg_fx != "none" else ""
            if seg_wf:
                fx_lbl += f", Wireframe Glitch: frames {seg_wf[0]}-{seg_wf[1]}"
            t_start_str = format_time_code(seg["start_time"])
            t_end_str = format_time_code(seg["start_time"] + dur)
            dur_str = f"{round(dur, 1)}s"
            tau_s = float(seg.get("tau_start", round(seg["start_time"] / max(0.001, total_duration), 6)))
            tau_e = float(seg.get("tau_end", min(1.0, round((seg["start_time"] + dur) / max(0.001, total_duration), 6))))
            print(f"    -> Rendering 3D segment {seg_i + 1}/{len(project_timeline)} ({seg['theme']} #{unique_idx}, start {t_start_str} end {t_end_str} duration {dur_str}{fx_lbl})...")
            seg_midi_notes = _segment_midi_notes(seg["theme"], midi_analysis, seg["start_time"], dur)
            seg_tt_meta = _segment_turntable_meta(seg["theme"], args, midi_analysis, seg["start_time"], total_duration)
            seg_br_meta = _segment_backrooms_meta(seg["theme"], args, midi_analysis, loud_peaks, seg["start_time"], dur, section_label=seg.get("section_label", ""), clip_index=unique_idx, seed=master_seed)
            base_sc_meta = _segment_scene_meta(seg["theme"], args, midi_analysis, loud_peaks, seg["start_time"], dur, section_label=seg.get("section_label", ""), clip_index=unique_idx, seed=master_seed)
            if isinstance(seg.get("scene_meta"), dict):
                seg_sc_meta = dict(base_sc_meta or {})
                seg_sc_meta.update(seg["scene_meta"])
            else:
                seg_sc_meta = base_sc_meta
            if isinstance(seg_sc_meta, dict) and resolve_scene_type(seg["theme"])[0] == "storymask":
                seg_sc_meta = dict(seg_sc_meta)
                seg_start_t = float(seg.get("start_time", 0.0))
                seg_end_t = seg_start_t + float(dur)
                if args.inaudio and not seg_sc_meta.get("audio_path"):
                    seg_sc_meta["audio_path"] = os.path.abspath(args.inaudio)
                seg_sc_meta["audio_start_time"] = seg_start_t
                seg_sc_meta["bpm"] = float(getattr(midi_analysis, "bpm", 120.0) or 120.0)
                seg_sc_meta["beat_events"] = {
                    "kicks": [round(t - seg_start_t, 3) for t, _ in getattr(midi_analysis, "kicks", []) if seg_start_t <= t < seg_end_t],
                    "snares": [round(t - seg_start_t, 3) for t, _ in getattr(midi_analysis, "snares", []) if seg_start_t <= t < seg_end_t],
                    "crashes": [round(t - seg_start_t, 3) for t, _ in getattr(midi_analysis, "crashes", []) if seg_start_t <= t < seg_end_t],
                }
                from .story import resolve_background_theme
                bg_theme = resolve_background_theme(seg_sc_meta.get("background"), seg_sc_meta.get("background_theme"))
                if bg_theme:
                    print(f"       -> Pre-rendering 3D background theme '{bg_theme}' for storymask segment #{unique_idx}...")
                    bg_midi_notes = _segment_midi_notes(bg_theme, midi_analysis, seg["start_time"], dur)
                    bg_tt_meta = _segment_turntable_meta(bg_theme, args, midi_analysis, seg["start_time"], total_duration)
                    bg_br_meta = _segment_backrooms_meta(bg_theme, args, midi_analysis, loud_peaks, seg["start_time"], dur, section_label=seg.get("section_label", ""), clip_index=unique_idx, seed=master_seed)
                    bg_sc_meta = _segment_scene_meta(bg_theme, args, midi_analysis, loud_peaks, seg["start_time"], dur, section_label=seg.get("section_label", ""), clip_index=unique_idx, seed=master_seed)
                    bg_clip_item = src_mgr.get_or_create_clip_item(
                        bg_theme,
                        unique_idx,
                        duration=dur,
                        blender_fx=seg_fx,
                        seed=master_seed,
                        tau_start=tau_s,
                        tau_end=tau_e,
                        wireframe_flash=seg_wf,
                        midi_notes=bg_midi_notes,
                        turntable_meta=bg_tt_meta,
                        backrooms_meta=bg_br_meta,
                        scene_meta=bg_sc_meta,
                    )
                    seg_sc_meta["background"] = bg_clip_item["path"]
                    seg_sc_meta["background_theme"] = bg_theme
            clip_item = src_mgr.get_or_create_clip_item(seg["theme"], unique_idx, duration=dur, blender_fx=seg_fx, seed=master_seed, tau_start=tau_s, tau_end=tau_e, wireframe_flash=seg_wf, midi_notes=seg_midi_notes, turntable_meta=seg_tt_meta, backrooms_meta=seg_br_meta, scene_meta=seg_sc_meta)
            timeline.append({
                "theme": clip_item["theme"],
                "clip_index": unique_idx,
                "clip": clip_item["path"],
                "start_time": seg["start_time"],
                "end_time": seg["start_time"] + dur,
                "duration": dur,
                "tau_start": tau_s,
                "tau_end": tau_e,
                "camera": "static",
                "jump": seg.get("jump", False),
                "speed": 1.0,
                "flip_h": False,
                "reverse": False,
                "section_label": seg.get("section_label", ""),
                "is_section_start": seg.get("is_section_start", False),
                "hud_corner": seg.get("hud_corner", ""),
                "planet_corner": seg.get("planet_corner", ""),
                "midi_corner": seg.get("midi_corner", ""),
                "spec_corner": seg.get("spec_corner", ""),
                "wave_corner": seg.get("wave_corner", ""),
                "piano_corner": seg.get("piano_corner", ""),
                "overlay_windows": seg.get("overlay_windows", []),
                "blender_fx": seg_fx,
                "wireframe_flash": seg_wf,
                "scene_meta": seg_sc_meta,
            })

        # Save project file when running -draft with -story (so -final can be run directly)
        if args.draft and not args.project:
            proj_out = os.path.splitext(args.outvideo)[0] + ".musicvid.json"
            CutScheduler.save_project(
                project_path=proj_out,
                metadata=build_project_metadata(
                    args=args,
                    midi_analysis=midi_analysis,
                    theme_profile=theme_profile,
                    seed=master_seed,
                    loud_peaks=loud_peaks,
                ),
                timeline=timeline
            )
            print(f"[+] Saved project decision file: {proj_out}")
    else:
        # Generate fresh timeline cuts, then render each unique 3D segment for its exact duration
        try:
            print("[*] Scheduling timeline segments (SysEx, DAW markers, and phrase downbeats)...")
            scheduler = CutScheduler(
                themes=args.theme_list,
                measure_cuts=midi_analysis.measure_cuts,
                total_duration=total_duration,
                seed=master_seed,
                section_markers=midi_analysis.section_markers,
                fps=args.fps
            )
            timeline = scheduler.generate_timeline()
            CutScheduler.schedule_wireframe_flashes(timeline, midi_analysis=midi_analysis, loud_peaks=loud_peaks, fps=args.fps, seed=master_seed)
            flashes_scheduled = sum(1 for s in timeline if s.get("wireframe_flash"))
            if flashes_scheduled:
                print(f"[*] Wireframe Glitch: Scheduled {flashes_scheduled} music-synchronized ~1s wireframe flash(es) (>=60s cooldown)")
            print(f"[+] Timeline scheduled with {len(timeline)} unique segments (Seed: {scheduler.seed})")

            for seg_i, seg in enumerate(timeline):
                seg_fx = seg.get("blender_fx", "none")
                seg_wf = seg.get("wireframe_flash")
                fx_lbl = f", FX: {seg_fx}" if seg_fx != "none" else ""
                if seg_wf:
                    fx_lbl += f", Wireframe Glitch: frames {seg_wf[0]}-{seg_wf[1]}"
                t_start_str = format_time_code(seg.get("start_time", 0.0))
                t_end_str = format_time_code(seg.get("end_time", seg.get("start_time", 0.0) + seg["duration"]))
                dur_str = f"{round(seg['duration'], 1)}s"
                tau_s = float(seg.get("tau_start", 0.0))
                tau_e = float(seg.get("tau_end", 1.0))
                print(f"    -> Rendering 3D segment {seg_i + 1}/{len(timeline)} ({seg['theme']} #{seg['clip_index']}, start {t_start_str} end {t_end_str} duration {dur_str}{fx_lbl})...")
                seg_midi_notes = _segment_midi_notes(seg["theme"], midi_analysis, seg.get("start_time", 0.0), seg["duration"])
                seg_tt_meta = _segment_turntable_meta(seg["theme"], args, midi_analysis, seg.get("start_time", 0.0), total_duration)
                seg_br_meta = _segment_backrooms_meta(seg["theme"], args, midi_analysis, loud_peaks, seg.get("start_time", 0.0), seg["duration"], section_label=seg.get("section_label", ""), clip_index=seg["clip_index"], seed=master_seed)
                seg_sc_meta = _segment_scene_meta(seg["theme"], args, midi_analysis, loud_peaks, seg.get("start_time", 0.0), seg["duration"], section_label=seg.get("section_label", ""), clip_index=seg["clip_index"], seed=master_seed)
                clip_item = src_mgr.get_or_create_clip_item(seg["theme"], seg["clip_index"], duration=seg["duration"], blender_fx=seg_fx, seed=master_seed, tau_start=tau_s, tau_end=tau_e, wireframe_flash=seg_wf, midi_notes=seg_midi_notes, turntable_meta=seg_tt_meta, backrooms_meta=seg_br_meta, scene_meta=seg_sc_meta)
                seg["theme"] = clip_item["theme"]
                seg["clip"] = clip_item["path"]

            # Always save a project file in draft mode or when requested
            if args.draft or args.project:
                proj_out = args.project or (os.path.splitext(args.outvideo)[0] + ".musicvid.json")
                CutScheduler.save_project(
                    project_path=proj_out,
                    metadata=build_project_metadata(
                        args=args,
                        midi_analysis=midi_analysis,
                        theme_profile=theme_profile,
                        seed=scheduler.seed,
                        loud_peaks=loud_peaks,
                    ),
                    timeline=timeline
                )
                print(f"[+] Saved project decision file: {proj_out}")
        except Exception as e:
            sys.exit(f"Error scheduling/rendering 3D segments: {e}")

    # Final video composition
    try:
        compositor = FxCompositor(
            width=args.width,
            height=args.height,
            fps=args.fps
        )
        compositor.render(
            timeline=timeline,
            audio_path=args.inaudio,
            output_path=args.outvideo,
            midi_analysis=midi_analysis,
            enable_visualizer=(not args.novisualizer and args.overlay_style != "none"),
            enable_shake=(not args.noshake),
            enable_glitch=(not args.noglitch),
            enable_hud=(not args.nohud and args.overlay_style != "none"),
            enable_flash=(not args.noflash),
            audio_loud_peaks=loud_peaks,
            preview_duration=args.preview,
            is_draft=args.draft,
            theme_profile=theme_profile,
            overlay_style=args.overlay_style,
            bottom_bar=getattr(args, "bottom_bar", "cycle"),
        )
    except Exception as e:
        sys.exit(f"Error rendering video: {e}")

    print("=" * 60)
    print(f"  {mode_label} Render Complete!")
    if args.draft:
        proj_out = args.project or (os.path.splitext(args.outvideo)[0] + ".musicvid.json")
        print(f"  To render 1080p final, run:")
        print(f"  ./musicvid -final {proj_out} -outvideo final.mp4")
    print("=" * 60)


def main():
    init_cleanup()
    try:
        _run_main()
    except KeyboardInterrupt:
        cleanup_all_processes(verbose=True)
        sys.exit(130)


if __name__ == "__main__":
    main()
