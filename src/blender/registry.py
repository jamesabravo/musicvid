#!/usr/bin/env python3
"""
Theme resolution, auto-FX routing, and scene script assembly.
"""

import os

from .common import build_prologue, build_epilogue
from .themes import (
    space,
    trippy,
    landscape,
    synthwave,
    vector_arcade,
    prismatic,
    quantum,
    backrooms,
    op_art,
    doom,
    spectrum_city,
    note_highway,
    turntable,
    wipeout_circuit,
    glider_recon,
    mainframe_vault,
    modular_rack,
    storymask,
    twist_tunnel,
    dark_nebula,
    dark_vortex,
)

THEME_GENERATORS = {
    "space": space.generate_scene,
    "planets": space.generate_scene,
    "spaceships": space.generate_scene,
    "starfield_warp": space.generate_scene,
    "trippy": trippy.generate_scene,
    "landscape": landscape.generate_scene,
    "synthwave": synthwave.generate_scene,
    "vector_arcade": vector_arcade.generate_scene,
    "prismatic": prismatic.generate_scene,
    "quantum": quantum.generate_scene,
    "backrooms": backrooms.generate_scene,
    "op_art": op_art.generate_scene,
    "doom": doom.generate_scene,
    "spectrum_city": spectrum_city.generate_scene,
    "note_highway": note_highway.generate_scene,
    "turntable": turntable.generate_scene,
    "wipeout_circuit": wipeout_circuit.generate_scene,
    "glider_recon": glider_recon.generate_scene,
    "mainframe_vault": mainframe_vault.generate_scene,
    "modular_rack": modular_rack.generate_scene,
    "storymask": storymask.generate_scene,
    "twist_tunnel": twist_tunnel.generate_scene,
    "dark_nebula": dark_nebula.generate_scene,
    "dark_vortex": dark_vortex.generate_scene,
}


def resolve_scene_type(theme_name: str) -> tuple[str, list[str]]:
    """Determines theme archetype from theme_name ('space' unifies space, wireframe, and starfields)."""
    tn = (theme_name or "").lower()
    if any(k in tn for k in ("storymask", "story_mask", "cockpit", "terminal_mask", "celestial_cockpit")):
        scene_type = "storymask"
    elif any(k in tn for k in ("backrooms", "backroom", "liminal", "vhs", "found_footage", "yellow_rooms")):
        scene_type = "backrooms"
    elif any(k in tn for k in ("doom", "e1m1", "hell", "nukage", "idtech", "techbase", "demon")):
        scene_type = "doom"
    elif any(k in tn for k in ("wipeout", "ag_racer", "antigrav", "maglev", "fzero", "circuit")):
        scene_type = "wipeout_circuit"
    elif any(k in tn for k in ("glider_recon", "glider", "wireframe_city", "tactical_recon", "vector_recon", "nose_view", "recon")):
        scene_type = "glider_recon"
    elif any(k in tn for k in ("mainframe_vault", "mainframe", "supercomputer", "server_vault", "datacenter", "cm2", "connection_machine")):
        scene_type = "mainframe_vault"
    elif any(k in tn for k in ("modular_rack", "modular", "eurorack", "sampler", "patchbay", "synth_rack", "studio_rack")):
        scene_type = "modular_rack"
    elif any(k in tn for k in ("op_art", "opart", "grid_tunnel", "insanity", "geometry_insanity", "bw_grid", "optical", "grid")):
        scene_type = "op_art"
    elif any(k in tn for k in ("dark_nebula", "storm_nebula", "thunder_nebula", "witch_space")):
        scene_type = "dark_nebula"
    elif any(k in tn for k in ("dark_vortex", "eclipse_vortex", "black_hole", "event_horizon", "dark_wormhole")):
        scene_type = "dark_vortex"
    elif any(k in tn for k in ("twist_tunnel", "twisty", "twist", "neon_tunnel", "tunnel", "serpent", "pipe_dream")):
        scene_type = "twist_tunnel"
    elif any(k in tn for k in ("spectrum_city", "cityscape", "monolith", "megalopolis", "equalizer_city")):
        scene_type = "spectrum_city"
    elif any(k in tn for k in ("note_highway", "highway", "synthwave_highway", "guitar_hero", "laser_track", "notetrack")):
        scene_type = "note_highway"
    elif any(k in tn for k in ("trippy", "psychedelic", "acid", "kaleidoscope", "mandala", "vortex")):
        scene_type = "trippy"
    elif any(k in tn for k in ("synthwave", "outrun", "retrowave", "neon_grid", "cybergrid")):
        scene_type = "synthwave"
    elif any(k in tn for k in ("arcade", "vector", "battlezone", "tempest", "crt", "phosphor", "retro")):
        scene_type = "vector_arcade"
    elif any(k in tn for k in ("prismatic", "bismuth", "crystal", "quartz", "gem", "gemstone", "hopper")):
        scene_type = "prismatic"
    elif any(k in tn for k in ("quantum", "collider", "particle", "subatomic", "atom", "lorentz")):
        scene_type = "quantum"
    elif any(k in tn for k in ("turntable", "vinyl", "record_player", "record")):
        scene_type = "turntable"
    elif any(k in tn for k in ("landscape", "terrain", "fractal", "canyon", "mountain", "valley", "svs")):
        scene_type = "landscape"
    elif any(k in tn for k in ("ship", "fleet", "fighter", "craft", "vessel", "cruiser")):
        scene_type = "spaceships"
    elif "warp" in tn or "starfield" in tn or "hyperspace" in tn:
        scene_type = "starfield_warp"
    elif any(k in tn for k in ("planet", "planets", "cosmic_planets")):
        scene_type = "planets"
    else:
        scene_type = "space"

    return scene_type, []


def resolve_fx_mode(scene_type: str, clip_index: int, blender_fx: str = "none") -> str:
    """Assigns bloom_glare FX defaults for warp/spaceships and procedural themes."""
    fx_mode = str(blender_fx or "none").lower()
    if (scene_type in ("backrooms", "doom", "op_art", "trippy", "synthwave", "vector_arcade", "prismatic", "quantum", "starfield_warp", "spectrum_city", "note_highway", "wipeout_circuit", "glider_recon", "mainframe_vault", "modular_rack", "storymask", "twist_tunnel", "dark_nebula", "dark_vortex") or
        (scene_type == "space" and (clip_index % 9 == 5)) or
        (scene_type == "spaceships" and (clip_index % 3 == 1)) or
        (scene_type == "space" and (clip_index % 9 == 7))):
        if fx_mode in ("none", ""):
            fx_mode = "bloom_glare"
    return fx_mode


def build_scene_script(
    theme_name,
    clip_index,
    width,
    height,
    fps,
    duration,
    frames_dir,
    blender_fx="none",
    seed=0,
    aa_samples=None,
    tau_start=0.0,
    tau_end=1.0,
    wireframe_flash=None,
    midi_notes=None,
    turntable_meta=None,
    label_frames=None,
    backrooms_meta=None,
    backrooms_assets=None,
    scene_meta=None,
    audio_features=None,
) -> str:
    """Generates a self-contained Blender Python script for the specified 3D theme and unique Blender FX."""
    total_frames = max(15, int(round(duration * fps)))
    is_draft = (width <= 640 or height <= 480)
    if aa_samples is None:
        aa_samples = '8' if is_draft else '16'

    scene_type, _ = resolve_scene_type(theme_name)
    fx_mode = resolve_fx_mode(scene_type, clip_index, blender_fx)

    bg_image_path = ""
    if scene_type != "storymask" and isinstance(scene_meta, dict):
        raw_bg = scene_meta.get("background")
        if raw_bg:
            from ..story import is_background_disabled, is_video_asset, resolve_story_asset
            if not is_background_disabled(raw_bg) and not is_video_asset(str(raw_bg)):
                resolved_bg = resolve_story_asset(str(raw_bg), art_dir=scene_meta.get("art_dir"))
                if resolved_bg:
                    bg_image_path = resolved_bg
                elif os.path.isfile(str(raw_bg)):
                    bg_image_path = os.path.abspath(str(raw_bg))

    prologue = build_prologue(
        width=width,
        height=height,
        fps=fps,
        total_frames=total_frames,
        aa_samples=aa_samples,
        is_draft=is_draft,
        scene_type=scene_type,
        clip_index=clip_index,
        seed=seed,
        fx_mode=fx_mode,
        tau_start=tau_start,
        tau_end=tau_end,
        frames_dir=frames_dir,
        bg_image_path=bg_image_path,
    )

    theme_generator = THEME_GENERATORS.get(scene_type, space.generate_scene)
    ctx = {
        "duration": duration,
        "fps": fps,
        "total_frames": total_frames,
        "width": width,
        "height": height,
        "frames_dir": frames_dir,
        "clip_index": clip_index,
        "seed": seed,
        "scene_type": scene_type,
        "tau_start": tau_start,
        "tau_end": tau_end,
        "wireframe_flash": wireframe_flash,
        "midi_notes": midi_notes,
        "turntable_meta": turntable_meta,
        "label_frames": label_frames,
        "backrooms_meta": backrooms_meta,
        "backrooms_assets": backrooms_assets,
        "scene_meta": scene_meta,
        "audio_features": audio_features,
        "is_draft": is_draft,
    }
    theme_code = theme_generator(ctx)

    epilogue = build_epilogue(frames_dir=frames_dir)

    return "\n".join([prologue, theme_code, epilogue]) + "\n"
