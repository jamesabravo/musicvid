#!/usr/bin/env python3
"""
Timeline & Cut Scheduler for musicvid
Arranges unique, non-repeating 3D segments across the timeline aligned with MIDI
SysEx / section markers (full SysEx span or 1/2 SysEx span), with no reversing or looping.
"""

import os
import json
import math
import random
from .video_source import slugify

# 8 unique Blender 3D / Compositor / Camera / Volumetric effects (each used at most once per video)
BLENDER_FX_POOL = [
    "bloom_glare",        # Compositor: Bloom, Flares & Glow (CompositorNodeGlare)
    "lens_flare",         # Compositor: Cinematic Anamorphic Lens Flare & Ghost Reflections (Ghosts + Streaks + Fog Glow)
    "lens_distortion",    # Compositor: Lens Distortion & Dispersion (CompositorNodeLensdist)
    "color_grading",      # Compositor: Color Grading & Tone Mapping (CompositorNodeTonemap + ColorBalance)
    "film_grain",         # Compositor: Film Grain (CompositorNodeImageCoordinates + TexNoise + Mix)
    "fov_zoom",           # Camera: Focal Length & FOV Zoom (Camera.lens animated)
    "fog_mist",           # Volumetric/Atmospheric: Subtle Fog, Mist & Haze (Depth/Mist pass + soft Fog Glow)
    "volumetric_shafts",  # Volumetric/Atmospheric: Volumetric Light Shafts (CompositorNodeGlare Sun Beams)
]

class CutScheduler:
    def __init__(self, themes, measure_cuts, total_duration, seed=None, section_markers=None, fps=30):
        self.themes = [slugify(t) for t in (themes or ["space"])]
        if not self.themes:
            self.themes = ["space"]
        self.measure_cuts = sorted([t for t in measure_cuts if t < total_duration])
        self.total_duration = total_duration
        self.seed = seed if seed is not None else random.randint(10000, 99999)
        self.rng = random.Random(self.seed)
        self.section_markers = sorted([m for m in (section_markers or []) if m[0] < total_duration], key=lambda x: x[0])
        self.fps = fps or 30

    def generate_timeline(self):
        # 1. Determine segment transition times:
        # Priority 1: SysEx markers, DAW timeline section markers, trigger tracks
        subdivided_markers = []
        if self.section_markers:
            if self.section_markers[0][0] > 3.0:
                subdivided_markers.append((0.0, "INTRO"))
            for s_i in range(len(self.section_markers)):
                m_time, m_label = self.section_markers[s_i]
                subdivided_markers.append((round(m_time, 3), m_label))
        else:
            # Priority 2: Fallback for raw DAW MIDI lacking explicit markers.
            # Snap cuts to 8-bar / 16-bar musical phrase downbeats from measure_cuts
            # instead of arbitrary seconds!
            if self.measure_cuts and len(self.measure_cuts) > 1:
                p_idx = 1
                last_t = 0.0
                subdivided_markers.append((0.0, "INTRO"))
                for mc in self.measure_cuts:
                    if (mc - last_t) >= 10.0 and (self.total_duration - mc) >= 6.0:
                        subdivided_markers.append((round(mc, 3), f"SEC-{p_idx}"))
                        last_t = mc
                        p_idx += 1
            else:
                t = 0.0
                p_idx = 1
                while t < self.total_duration - 8.0:
                    dur = self.rng.choice([16.0, 24.0, 32.0])
                    subdivided_markers.append((round(t, 3), f"SEC-{p_idx}"))
                    t += dur
                    p_idx += 1

        # 2. Build cut points directly from subdivided_markers so segments last the full duration
        points = [0.0]
        marker_map = {}
        for sm_time, sm_lbl in subdivided_markers:
            tt = round(sm_time, 3)
            if 0.5 < tt < self.total_duration - 1.5:
                if not any(abs(tt - pt) < 0.5 for pt in points):
                    points.append(tt)
                    marker_map[tt] = sm_lbl
            elif tt <= 0.5:
                marker_map[0.0] = sm_lbl

        points = sorted(list(set(points)))
        if points[-1] < self.total_duration:
            points.append(round(self.total_duration, 3))

        real_marker_times = [round(sm[0], 3) for sm in (self.section_markers or [])]
        n_segs = max(1, len(points) - 1)

        # Randomly assign each Blender effect from BLENDER_FX_POOL at most once across the video
        fx_candidates = list(BLENDER_FX_POOL)
        self.rng.shuffle(fx_candidates)
        max_fx_count = min(n_segs, len(fx_candidates))
        chosen_seg_indices = set(self.rng.sample(range(n_segs), k=max_fx_count))

        timeline = []
        cum_frame = 0
        for i in range(len(points) - 1):
            start_frame = cum_frame
            target_end_frame = int(round(points[i + 1] * self.fps))
            seg_frames = max(15, target_end_frame - start_frame)
            end_frame = start_frame + seg_frames
            cum_frame = end_frame
            t_start = start_frame / float(self.fps)
            t_end = end_frame / float(self.fps)
            seg_dur = seg_frames / float(self.fps)

            orig_pt = points[i]
            section_label = marker_map.get(orig_pt, "")
            if not section_label:
                for r_time, r_lbl in (self.section_markers or []):
                    if abs(t_start - r_time) < 0.25 or (i == 0 and r_time <= 0.5):
                        section_label = r_lbl
                        break

            is_section_start = bool(section_label)
            tau_start = round(t_start / max(0.001, self.total_duration), 6)
            tau_end = min(1.0, round(t_end / max(0.001, self.total_duration), 6))

            # Assign theme and a unique clip_index per segment so no segment is ever repeated
            unique_clip_index = i + 1
            assigned_theme = self.themes[i % len(self.themes)]
            # Segments with the starfield warp acceleration clip, backrooms VHS, doom, op_art, or EEVEE neon themes explicitly use bloom_glare FX
            is_warp_clip = (assigned_theme in ("starfield_warp", "dark_nebula", "dark_vortex", "backrooms", "doom", "op_art", "wipeout_circuit", "glider_recon", "mainframe_vault", "modular_rack")) or (assigned_theme == "space" and (unique_clip_index % 6 == 5))
            if is_warp_clip:
                assigned_blender_fx = "bloom_glare"
                if "bloom_glare" in fx_candidates:
                    fx_candidates.remove("bloom_glare")
            elif assigned_theme == "turntable":
                assigned_blender_fx = "none"
            else:
                assigned_blender_fx = fx_candidates.pop() if (i in chosen_seg_indices and fx_candidates) else "none"
            should_jump = (self.rng.random() < 0.30)

            camera = "static"
            speed = 1.0
            flip_h = False
            reverse = False

            # Subdivide overlays into 1/2, 1/4, or 1/8 of the clip length so HUD, MIDI Monitor,
            # Spectrum, Waveform, Piano Roll, and Center Flight HUD change more frequently than the 3D clips
            all_corners = ["TL", "TR", "BL", "BR"]
            corner_keys = ["hud_corner", "planet_corner", "midi_corner", "spec_corner", "wave_corner", "piano_corner"]
            subdiv = self.rng.choice([2, 4, 8])
            if seg_dur / subdiv < 1.2:
                subdiv = 2 if seg_dur >= 2.4 else 1
            sub_dur = seg_dur / float(subdiv)
            overlay_windows = []
            for w_k in range(subdiv):
                w_start = round(t_start + w_k * sub_dur, 3)
                w_end = round(t_end if w_k == subdiv - 1 else (t_start + (w_k + 1) * sub_dur), 3)
                avail_c = list(all_corners)
                self.rng.shuffle(avail_c)
                shuffled_keys = list(corner_keys)
                self.rng.shuffle(shuffled_keys)
                assigned_c = {k: "" for k in corner_keys}
                for ck in shuffled_keys:
                    if avail_c and self.rng.random() < 0.48:
                        assigned_c[ck] = avail_c.pop()
                # Randomly choose Centre HUD (1, 2, 3), Cross Hairs (4), or None (0)
                # Either cross hairs or centre HUD - not both!
                w_flight = self.rng.choice([1, 2, 3, 4]) if (self.rng.random() < 0.52) else 0
                overlay_windows.append({
                    "start_time": w_start,
                    "end_time": w_end,
                    "hud_corner": assigned_c["hud_corner"],
                    "planet_corner": assigned_c["planet_corner"],
                    "midi_corner": assigned_c["midi_corner"],
                    "spec_corner": assigned_c["spec_corner"],
                    "wave_corner": assigned_c["wave_corner"],
                    "piano_corner": assigned_c["piano_corner"],
                    "flight_hud": w_flight,
                })

            hud_corner = overlay_windows[0]["hud_corner"]
            planet_corner = overlay_windows[0]["planet_corner"]
            midi_corner = overlay_windows[0]["midi_corner"]
            spec_corner = overlay_windows[0]["spec_corner"]
            wave_corner = overlay_windows[0]["wave_corner"]
            piano_corner = overlay_windows[0]["piano_corner"]

            timeline.append({
                "theme": assigned_theme,
                "clip_index": unique_clip_index,
                "clip": "",
                "start_time": t_start,
                "end_time": t_end,
                "duration": seg_dur,
                "tau_start": tau_start,
                "tau_end": tau_end,
                "camera": camera,
                "jump": should_jump,
                "speed": speed,
                "flip_h": flip_h,
                "reverse": reverse,
                "section_label": section_label,
                "is_section_start": is_section_start,
                "hud_corner": hud_corner,
                "planet_corner": planet_corner,
                "midi_corner": midi_corner,
                "spec_corner": spec_corner,
                "wave_corner": wave_corner,
                "piano_corner": piano_corner,
                "overlay_windows": overlay_windows,
                "blender_fx": assigned_blender_fx,
            })

        return timeline

    @staticmethod
    def ensure_unique_blender_fx(timeline, seed=42):
        """Ensures each Blender FX in BLENDER_FX_POOL is used at most once across timeline."""
        rng_fx = random.Random(seed)
        used = set()
        need_assign = []
        for idx, seg in enumerate(timeline):
            fx = seg.get("blender_fx")
            if fx and fx != "none" and fx in BLENDER_FX_POOL and fx not in used:
                used.add(fx)
            elif fx and fx != "none":
                seg["blender_fx"] = "none"
            elif "blender_fx" not in seg:
                need_assign.append(idx)

        if need_assign:
            rem_pool = [f for f in BLENDER_FX_POOL if f not in used]
            rng_fx.shuffle(rem_pool)
            pick_indices = set(rng_fx.sample(need_assign, k=min(len(need_assign), len(rem_pool))))
            for idx in need_assign:
                timeline[idx]["blender_fx"] = rem_pool.pop() if (idx in pick_indices and rem_pool) else "none"
        return timeline

    @staticmethod
    def is_wireframe_flash_eligible(theme_str, section_label=""):
        """Checks if a theme is eligible for wireframe flashes ('doom' or 'backrooms')."""
        t = str(theme_str or "").lower()
        if any(k in t for k in ("doom", "e1m1", "hell", "nukage", "idtech", "techbase", "demon")):
            return True
        if any(k in t for k in ("backrooms", "backroom", "liminal", "vhs", "found_footage", "yellow_rooms")):
            return True
        return False

    @staticmethod
    def schedule_wireframe_flashes(timeline, midi_analysis=None, loud_peaks=None, fps=30, seed=42):
        """
        Assigns randomized, music-synchronized ~1-second wireframe flashes to eligible 'doom'
        and 'backrooms' segments, strictly rate-limited to at most once per minute (>= 60.0s cooldown).
        """
        rng = random.Random(int(seed or 42) * 54321 + 999)
        fps = max(1, int(fps or 30))

        # Collect candidate musical timestamps across the entire piece
        music_candidates = set()
        if midi_analysis:
            # Measure / phrase boundaries
            for mc in getattr(midi_analysis, "measure_cuts", []) or []:
                music_candidates.add(round(float(mc), 3))
            # Cymbal crashes
            for cr in getattr(midi_analysis, "crashes", []) or []:
                c_time = cr[0] if isinstance(cr, (tuple, list)) else cr
                music_candidates.add(round(float(c_time), 3))
            # Section markers
            for sm in getattr(midi_analysis, "section_markers", []) or []:
                sm_time = sm[0] if isinstance(sm, (tuple, list)) else sm
                music_candidates.add(round(float(sm_time), 3))
            # Major kicks
            for k in getattr(midi_analysis, "kicks", []) or []:
                k_time = k[0] if isinstance(k, (tuple, list)) else k
                music_candidates.add(round(float(k_time), 3))

        if loud_peaks:
            for lp in loud_peaks:
                music_candidates.add(round(float(lp), 3))

        sorted_music_times = sorted(list(music_candidates))

        last_flash_time = -999.0
        for seg in timeline:
            theme_str = seg.get("theme", "")
            sec_lbl = seg.get("section_label", "")
            if not CutScheduler.is_wireframe_flash_eligible(theme_str, sec_lbl):
                if "wireframe_flash" not in seg:
                    seg["wireframe_flash"] = None
                continue

            seg_start = float(seg["start_time"])
            seg_end = float(seg["end_time"])
            seg_dur = float(seg["duration"])
            total_f = max(15, int(round(seg_dur * fps)))

            # If the entire segment is within 60s of the previous flash, skip
            if seg_end - last_flash_time < 60.0:
                if "wireframe_flash" not in seg:
                    seg["wireframe_flash"] = None
                continue

            # Need at least 1.6s clip duration to fit ~1s flash cleanly
            if seg_dur < 1.6:
                if "wireframe_flash" not in seg:
                    seg["wireframe_flash"] = None
                continue

            # Earliest eligible time in this segment:
            earliest_t = max(seg_start + 0.4, last_flash_time + 60.0)
            latest_t = seg_end - 1.1

            if earliest_t > latest_t:
                if "wireframe_flash" not in seg:
                    seg["wireframe_flash"] = None
                continue

            # Find candidate musical hit times in [earliest_t, latest_t]
            seg_hits = [t for t in sorted_music_times if earliest_t <= t <= latest_t]

            # Trigger probability: ~85% when cooldown allows
            if rng.random() > 0.88:
                if "wireframe_flash" not in seg:
                    seg["wireframe_flash"] = None
                continue

            if seg_hits:
                # Pick a random candidate from musical hits (favoring crashes/peaks/downbeats)
                chosen_t = rng.choice(seg_hits)
            else:
                # Fallback: align to beat grid or mid-segment if no explicit midi events in range
                bpm = getattr(midi_analysis, "bpm", 120.0) or 120.0
                beat_sec = 60.0 / max(30.0, float(bpm))
                k_beats = math.ceil((earliest_t - seg_start) / beat_sec)
                candidate_t = seg_start + k_beats * beat_sec
                if candidate_t <= latest_t:
                    chosen_t = round(candidate_t, 3)
                else:
                    chosen_t = round(earliest_t, 3)

            rel_start = chosen_t - seg_start
            f_dur = max(15, int(round(fps * 1.0)))
            f_start = max(1, min(total_f - f_dur, int(round(rel_start * fps)) + 1))
            f_end = min(total_f, f_start + f_dur)

            seg["wireframe_flash"] = [f_start, f_end]
            last_flash_time = chosen_t

        return timeline

    @staticmethod
    def save_project(project_path, metadata, timeline):
        """Exports timeline and project settings to .musicvid.json."""
        os.makedirs(os.path.dirname(os.path.abspath(project_path)), exist_ok=True)
        clean_timeline = []
        for seg in timeline:
            entry = {
                "theme": seg["theme"],
                "clip_index": seg["clip_index"],
                "start_time": round(seg["start_time"], 3),
                "end_time": round(seg["end_time"], 3),
                "duration": round(seg["duration"], 3),
                "tau_start": round(float(seg.get("tau_start", 0.0)), 6),
                "tau_end": round(float(seg.get("tau_end", 1.0)), 6),
                "camera": seg.get("camera", "static"),
                "jump": bool(seg.get("jump", False)),
                "speed": float(seg.get("speed", 1.0)),
                "flip_h": bool(seg.get("flip_h", False)),
                "reverse": False,
                "section_label": seg.get("section_label", ""),
                "is_section_start": bool(seg.get("is_section_start", False)),
                "hud_corner": seg.get("hud_corner", ""),
                "planet_corner": seg.get("planet_corner", ""),
                "midi_corner": seg.get("midi_corner", ""),
                "spec_corner": seg.get("spec_corner", ""),
                "wave_corner": seg.get("wave_corner", ""),
                "piano_corner": seg.get("piano_corner", ""),
                "overlay_windows": seg.get("overlay_windows", []),
                "blender_fx": seg.get("blender_fx", "none"),
                "wireframe_flash": seg.get("wireframe_flash", None),
            }
            if seg.get("scene_meta") is not None:
                entry["scene_meta"] = seg["scene_meta"]
            clean_timeline.append(entry)

        data = {
            "version": "1.0",
            "metadata": metadata,
            "timeline": clean_timeline
        }
        with open(project_path, "w") as f:
            json.dump(data, f, indent=2)
        return project_path

    @staticmethod
    def load_project(project_path):
        """Loads timeline and project settings from .musicvid.json."""
        with open(project_path, "r") as f:
            return json.load(f)
