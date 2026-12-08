#!/usr/bin/env python3
"""
Video Sourcing Engine for musicvid
Exclusively renders procedural 3D clips via headless Blender (no internet downloads).
Manages cache storage in ~/.cache/musicvid/ and exact segment duration rendering.
"""

import hashlib
import os
import re
import shutil
from .blender import render_blender_clip, is_blender_available

CLIP_CACHE_VERSION = "v20"

def clear_cache_directory(cache_dir):
    """Deletes all cached video clips and subdirectories in cache_dir, returning (num_files_removed, total_bytes_freed)."""
    cache_path = os.path.abspath(cache_dir)
    if not os.path.exists(cache_path):
        return 0, 0

    count = 0
    total_bytes = 0
    for root, dirs, files in os.walk(cache_path):
        for f in files:
            fp = os.path.join(root, f)
            try:
                total_bytes += os.path.getsize(fp)
                count += 1
            except OSError:
                pass

    try:
        shutil.rmtree(cache_path)
    except OSError as e:
        print(f"[!] Warning: Failed to remove cache directory {cache_path}: {e}")

    os.makedirs(cache_path, exist_ok=True)
    return count, total_bytes

def slugify(text):
    tl = text.strip().lower()
    if any(k in tl for k in ("backrooms", "backroom", "liminal", "vhs", "found_footage", "yellow_rooms")):
        return "backrooms"
    if any(k in tl for k in ("doom", "e1m1", "hell", "nukage", "idtech", "techbase", "demon")):
        return "doom"
    if any(k in tl for k in ("wipeout", "ag_racer", "antigrav", "maglev", "fzero", "circuit")):
        return "wipeout_circuit"
    if any(k in tl for k in ("glider_recon", "glider", "wireframe_city", "tactical_recon", "vector_recon", "nose_view", "recon")):
        return "glider_recon"
    if any(k in tl for k in ("mainframe_vault", "mainframe", "supercomputer", "server_vault", "datacenter", "cm2", "connection_machine")):
        return "mainframe_vault"
    if any(k in tl for k in ("modular_rack", "modular", "eurorack", "sampler", "patchbay", "synth_rack", "studio_rack")):
        return "modular_rack"
    if any(k in tl for k in ("dark_nebula", "storm_nebula", "thunder_nebula", "witch_space")):
        return "dark_nebula"
    if any(k in tl for k in ("dark_vortex", "eclipse_vortex", "black_hole", "event_horizon", "dark_wormhole")):
        return "dark_vortex"
    if any(k in tl for k in ("op_art", "opart", "grid_tunnel", "insanity", "geometry_insanity", "bw_grid", "optical", "grid")):
        return "op_art"
    if any(k in tl for k in ("note_highway", "highway", "synthwave_highway", "guitar_hero", "laser_track", "notetrack")):
        return "note_highway"
    if any(k in tl for k in ("turntable", "vinyl", "record_player", "record")):
        return "turntable"
    if any(k in tl for k in ("trippy", "psychedelic", "acid", "kaleidoscope", "mandala", "vortex")):
        return "trippy"
    if any(k in tl for k in ("synthwave", "outrun", "retrowave", "neon_grid", "cybergrid")):
        return "synthwave"
    if any(k in tl for k in ("arcade", "vector", "battlezone", "tempest", "crt", "phosphor")):
        return "vector_arcade"
    if any(k in tl for k in ("prismatic", "bismuth", "crystal", "quartz", "gem", "gemstone", "hopper")):
        return "prismatic"
    if any(k in tl for k in ("quantum", "collider", "particle", "subatomic", "atom", "lorentz")):
        return "quantum"
    if any(k in tl for k in ("ship", "fleet", "fighter", "craft", "vessel", "cruiser")):
        return "spaceships"
    if any(k in tl for k in ("warp", "hyperspace", "starfield")):
        return "starfield_warp"
    if any(k in tl for k in ("space", "wireframe", "model", "star", "galaxy", "cosmos", "nebula", "astro")):
        return "space"
    return re.sub(r'[^a-zA-Z0-9_-]', '_', tl)

class VideoSourceManager:
    @staticmethod
    def clear_cache(cache_dir):
        """Deletes all cached clips in cache_dir."""
        return clear_cache_directory(cache_dir)

    def __init__(self, cache_dir, width=1920, height=1080, fps=30, fresh=False, seed=0):
        self.cache_dir = os.path.abspath(cache_dir)
        self.width = width
        self.height = height
        self.fps = fps
        self.fresh = fresh
        self.seed = int(seed or 0)
        os.makedirs(self.cache_dir, exist_ok=True)
        if not is_blender_available():
            raise RuntimeError(
                "Blender is required for 3D procedural rendering but was not found on your system.\n"
                "Please install Blender (https://www.blender.org/download/) or configure its path in config.yaml:\n"
                "  - macOS: brew install blender\n"
                "  - Windows: winget install BlenderFoundation.Blender\n"
                "  - Linux: sudo apt install blender (or flatpak install org.blender.Blender)"
            )

    def get_or_create_clip_item(self, theme, index, duration=16.0, blender_fx="none", seed=None, fresh=None, tau_start=0.0, tau_end=1.0, wireframe_flash=None, midi_notes=None, turntable_meta=None, backrooms_meta=None, scene_meta=None):
        """Renders or retrieves a unique Blender 3D clip for the exact segment duration, resolution, and Blender FX."""
        is_fresh = self.fresh if fresh is None else fresh
        active_seed = self.seed if seed is None else int(seed or 0)
        theme_slug = slugify(theme)
        theme_dir = os.path.join(self.cache_dir, "themes", theme_slug)
        os.makedirs(theme_dir, exist_ok=True)

        fx_tag = re.sub(r'[^a-zA-Z0-9_-]', '', str(blender_fx or "none").lower()) or "none"
        dur_tag = int(round(float(duration) * 10))
        wf_tag = f"_wf{int(wireframe_flash[0])}_{int(wireframe_flash[1])}" if wireframe_flash else ""
        mn_tag = ""
        if midi_notes is not None:
            mn_hash = hashlib.sha1(repr(midi_notes).encode("utf-8")).hexdigest()[:8]
            mn_tag = f"_mn{mn_hash}"
        tt_tag = ""
        if turntable_meta is not None:
            tt_items = tuple(sorted((str(k), repr(v)) for k, v in turntable_meta.items()))
            tt_hash = hashlib.sha1(repr(tt_items).encode("utf-8")).hexdigest()[:8]
            tt_tag = f"_tt{tt_hash}"
        br_tag = ""
        if backrooms_meta is not None:
            br_items = tuple(sorted((str(k), repr(v)) for k, v in backrooms_meta.items()))
            br_hash = hashlib.sha1(repr(br_items).encode("utf-8")).hexdigest()[:8]
            br_tag = f"_br{br_hash}"
        sm_tag = ""
        if scene_meta is not None:
            sm_items = tuple(sorted((str(k), repr(v)) for k, v in scene_meta.items()))
            sm_hash = hashlib.sha1(repr(sm_items).encode("utf-8")).hexdigest()[:8]
            sm_tag = f"_sm{sm_hash}"
        clip_name = f"clip_{CLIP_CACHE_VERSION}_{theme_slug}_s{active_seed}_{self.width}x{self.height}_{self.fps}fps_idx{index}_{dur_tag}ds_{fx_tag}{wf_tag}{mn_tag}{tt_tag}{br_tag}{sm_tag}.mp4"
        clip_path = os.path.join(theme_dir, clip_name)
        if is_fresh:
            # Also invalidate cached clips at other resolutions (e.g. 1920x1080 final clips when running -draft -fresh)
            prefix = f"clip_{CLIP_CACHE_VERSION}_{theme_slug}_s{active_seed}_"
            suffix_marker = f"_idx{index}_{dur_tag}ds_{fx_tag}{wf_tag}{mn_tag}{tt_tag}{br_tag}{sm_tag}.mp4"
            try:
                for fname in os.listdir(theme_dir):
                    if fname.startswith(prefix) and fname.endswith(suffix_marker):
                        try:
                            os.remove(os.path.join(theme_dir, fname))
                        except OSError:
                            pass
            except OSError:
                pass
        elif os.path.exists(clip_path) and os.path.getsize(clip_path) > 1024:
            return {
                "theme": theme_slug,
                "clip_index": index,
                "duration": float(duration),
                "blender_fx": fx_tag,
                "path": clip_path
            }

        render_blender_clip(
            theme_slug,
            index,
            clip_path,
            width=self.width,
            height=self.height,
            fps=self.fps,
            duration=float(duration),
            blender_fx=fx_tag,
            seed=active_seed,
            tau_start=float(tau_start),
            tau_end=float(tau_end),
            wireframe_flash=wireframe_flash,
            midi_notes=midi_notes,
            turntable_meta=turntable_meta,
            backrooms_meta=backrooms_meta,
            scene_meta=scene_meta,
        )
        return {
            "theme": theme_slug,
            "clip_index": index,
            "duration": float(duration),
            "blender_fx": fx_tag,
            "path": clip_path
        }
