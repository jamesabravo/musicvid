"""
CLI argument parser for musicvid.
"""

import argparse
import os
import sys
from .config import load_config
from .bottom_visualizers import normalize_bottom_bar_mode


def normalize_overlay_style(style):
    """Normalizes CLI or config overlay style aliases to canonical names."""
    if style is None:
        return "none"
    os_lower = str(style).lower()
    if os_lower in ("none", "off", "clean"):
        return "none"
    if os_lower in ("cinematic_letterbox", "letterbox", "cinema", "cinematic"):
        return "cinematic_letterbox"
    if os_lower in ("curved_visor", "visor"):
        return "curved_visor"
    return "corners"


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    parser = argparse.ArgumentParser(
        prog="musicvid",
        description="Generate beat-synchronized 3D music videos from Audio and MIDI files.",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    # Configuration file
    parser.add_argument(
        "-config", "--config",
        default=None,
        help="Path to YAML configuration file (default: auto-detects config.yaml)",
    )

    # Workflow mode flags
    parser.add_argument(
        "-draft", "--draft",
        action="store_true",
        help="Render low-res draft video (320x200, 15 FPS) and save project JSON",
    )
    parser.add_argument(
        "-final", "--final",
        default=None,
        help="Render high-res video from an existing .musicvid.json project file",
    )
    parser.add_argument(
        "-project", "--project",
        default=None,
        help="Path to .musicvid.json project file (load or save destination)",
    )
    parser.add_argument(
        "-story", "--story",
        default=None,
        help="Path to Story YAML file or story outline",
    )
    parser.add_argument(
        "-seed", "--seed",
        type=int,
        default=None,
        help="Deterministic random seed for clip shuffling (default: auto)",
    )

    # Input and output files
    parser.add_argument(
        "-inaudio", "--inaudio",
        default=None,
        help="Input audio file (.wav or .mp3)",
    )
    parser.add_argument(
        "-inmidi", "--inmidi",
        default=None,
        help="Input MIDI file (.mid)",
    )
    parser.add_argument(
        "-pitch", "--pitch",
        type=int,
        default=63,
        help="Pitch parameter used by DAW rendering (default: 63)",
    )
    parser.add_argument(
        "-outvideo", "--outvideo",
        default=None,
        help="Output video file (.mp4)",
    )

    # Themes and aesthetics
    parser.add_argument(
        "-title", "--title",
        default=None,
        help="Optional track title displayed on procedural labels (e.g. turntable record label)",
    )
    parser.add_argument(
        "-genre", "--genre",
        default=None,
        help="Music genre (e.g. dnb, synthwave, classical, rock, hiphop)",
    )
    parser.add_argument(
        "-themes", "--themes",
        default=None,
        help="Comma-separated list of visual themes (e.g. space, spaceships, dark_nebula, dark_vortex, trippy, synthwave, vector_arcade, prismatic, quantum, landscape, backrooms, op_art, doom, spectrum_city, note_highway, turntable, wipeout_circuit, glider_recon, mainframe_vault, modular_rack)",
    )
    parser.add_argument(
        "-palette", "--palette",
        default=None,
        help="Colorway palette (e.g. cyberpunk_neon, nostromo_amber, matrix_phosphor, solar_flare, doom, op_art, toxic_acid)",
    )
    parser.add_argument(
        "-piano-dir", "--piano-dir",
        default=None,
        choices=["up", "down", "left", "right"],
        help="Piano roll scroll direction (default: auto from MIDI hash)",
    )
    parser.add_argument(
        "-size", "--size",
        default=None,
        help="Video output resolution (e.g. 1920x1080, 1080x1920, 320x200)",
    )
    parser.add_argument(
        "-platform", "--platform",
        default=None,
        choices=["youtube", "tiktok", "shorts", "reels", "retro"],
        help="Platform preset: youtube (1920x1080), tiktok/shorts/reels (1080x1920), retro (320x200)",
    )

    # Visualizer and FX toggles
    parser.add_argument(
        "-preview", "--preview",
        type=float,
        default=None,
        help="Render only the first N seconds for rapid testing",
    )
    parser.add_argument(
        "-fps", "--fps",
        type=int,
        default=None,
        help="Video framerate (default: 15 for draft, 30 for final)",
    )
    parser.add_argument(
        "-novisualizer", "--novisualizer",
        action="store_true",
        help="Disable spectrum analyzer and waveform overlay",
    )
    parser.add_argument(
        "-noshake", "--noshake",
        action="store_true",
        help="Disable camera shake on kicks",
    )
    parser.add_argument(
        "-noglitch", "--noglitch",
        action="store_true",
        help="Disable RGB chromatic glitch on snares",
    )
    parser.add_argument(
        "-noflash", "--noflash",
        action="store_true",
        help="Disable brightness flash on loudness peaks",
    )
    parser.add_argument(
        "-nohud", "--nohud",
        action="store_true",
        help="Disable telemetry HUD and section marker overlays",
    )
    parser.add_argument(
        "-overlay-style", "--overlay-style",
        "-overlay-layout", "--overlay-layout",
        dest="overlay_style",
        default=None,
        choices=["none", "corners", "curved_visor", "cinematic_letterbox", "letterbox", "cinema", "cinematic"],
        help="Overlay layout style: 'none' (no letterbox borders, HUD, or visualizers), 'corners' (classic 4-corner HUD), 'curved_visor' (pilot helmet curved visor HUD), or 'cinematic_letterbox' (anamorphic cinema letterbox bars with telemetry outside 3D art)",
    )
    parser.add_argument(
        "-bottom-bar", "--bottom-bar",
        dest="bottom_bar",
        default=None,
        choices=["cycle", "waveform", "spectrum", "piano_roll", "musical_score", "stereo_vu"],
        help="Bottom letterbox visualizer mode: 'cycle' (default: rotates waveform, FFT spectrum, horizontal MIDI piano roll, scrolling musical score, and stereo LED/VU meters across cuts) or lock to a single mode",
    )
    parser.add_argument(
        "-cache-dir", "--cache-dir",
        default=None,
        help="Directory to cache rendered clips (default: ~/.cache/musicvid)",
    )
    parser.add_argument(
        "-fresh", "--fresh", "-nocache", "--nocache",
        action="store_true",
        dest="fresh",
        help="Bypass cache and force fresh Blender 3D rendering for all segments",
    )
    parser.add_argument(
        "-clearcache", "--clearcache",
        "-clear-cache", "--clear-cache",
        "-deletecache", "--deletecache",
        action="store_true",
        dest="clearcache",
        help="Delete all cached clips in cache directory and exit",
    )

    args = parser.parse_args(argv)

    # Load configuration
    cfg = load_config(args.config)
    args.config_data = cfg

    if args.clearcache and not args.outvideo:
        args.cache_dir = os.path.expanduser(
            args.cache_dir or cfg.get("paths", {}).get("cache_dir", "~/.cache/musicvid")
        )
        return args

    # Defaults from configuration
    video_cfg = cfg.get("video", {})
    if args.fps is None:
        args.fps = int(video_cfg.get("draft_fps", 15) if args.draft else video_cfg.get("default_fps", 30))

    if args.genre is None:
        args.genre = str(video_cfg.get("default_genre", "electronic"))

    if args.themes is None:
        default_th = video_cfg.get("default_themes", ["space"])
        args.themes = ",".join(default_th) if isinstance(default_th, list) else str(default_th)

    if args.cache_dir is None:
        args.cache_dir = os.path.expanduser(cfg.get("paths", {}).get("cache_dir", "~/.cache/musicvid"))
    else:
        args.cache_dir = os.path.expanduser(args.cache_dir)

    # Normalize project flag
    if args.final and not args.project:
        args.project = args.final

    if not args.outvideo:
        sys.exit("Error: -outvideo is required.")

    if not args.project and (not args.inaudio or not args.inmidi):
        sys.exit("Error: Both -inaudio and -inmidi are required unless rendering from an existing -project / -final file.")

    # Resolution resolution
    if not args.size:
        if args.draft:
            args.size = str(video_cfg.get("draft_resolution", "320x200"))
        else:
            args.size = str(video_cfg.get("default_resolution", "1920x1080"))

    if args.platform:
        plat = args.platform.lower()
        if plat in ("tiktok", "shorts", "reels"):
            args.size = "1080x1920"
        elif plat == "youtube":
            args.size = "1920x1080"
        elif plat == "retro":
            args.size = "320x200"

    if "x" in args.size.lower():
        parts = args.size.lower().split("x")
        try:
            args.width = int(parts[0])
            args.height = int(parts[1])
        except ValueError:
            sys.exit(f"Error: Invalid size '{args.size}'. Format should be WIDTHxHEIGHT, e.g. 1920x1080.")
    elif args.size.lower() == "tiktok":
        args.width, args.height = 1080, 1920
    elif args.size.lower() == "youtube":
        args.width, args.height = 1920, 1080
    elif args.size.lower() == "retro":
        args.width, args.height = 320, 200
    else:
        sys.exit(f"Error: Unknown size option '{args.size}'.")

    # Normalize theme aliases
    raw_themes = [t.strip() for t in args.themes.split(",") if t.strip()]
    normalized_themes = []
    for t in raw_themes:
        tl = t.lower()
        if any(k in tl for k in ("backrooms", "backroom", "liminal", "vhs", "found_footage", "yellow_rooms")):
            norm = "backrooms"
        elif any(k in tl for k in ("doom", "e1m1", "hell", "nukage", "idtech", "techbase", "demon")):
            norm = "doom"
        elif any(k in tl for k in ("wipeout", "ag_racer", "antigrav", "maglev", "fzero", "circuit")):
            norm = "wipeout_circuit"
        elif any(k in tl for k in ("glider_recon", "glider", "wireframe_city", "tactical_recon", "vector_recon", "nose_view", "recon")):
            norm = "glider_recon"
        elif any(k in tl for k in ("mainframe_vault", "mainframe", "supercomputer", "server_vault", "datacenter", "cm2", "connection_machine")):
            norm = "mainframe_vault"
        elif any(k in tl for k in ("modular_rack", "modular", "eurorack", "sampler", "patchbay", "synth_rack", "studio_rack")):
            norm = "modular_rack"
        elif any(k in tl for k in ("dark_nebula", "storm_nebula", "thunder_nebula", "witch_space")):
            norm = "dark_nebula"
        elif any(k in tl for k in ("dark_vortex", "eclipse_vortex", "black_hole", "event_horizon", "dark_wormhole")):
            norm = "dark_vortex"
        elif any(k in tl for k in ("op_art", "opart", "grid_tunnel", "insanity", "geometry_insanity", "bw_grid", "optical", "grid")):
            norm = "op_art"
        elif any(k in tl for k in ("trippy", "psychedelic", "acid", "kaleidoscope", "mandala", "vortex")):
            norm = "trippy"
        elif any(k in tl for k in ("synthwave", "outrun", "retrowave", "neon_grid", "cybergrid")):
            norm = "synthwave"
        elif any(k in tl for k in ("arcade", "vector", "battlezone", "tempest", "crt", "phosphor", "retro")):
            norm = "vector_arcade"
        elif any(k in tl for k in ("spectrum_city", "cityscape", "monolith", "megalopolis", "equalizer_city")):
            norm = "spectrum_city"
        elif any(k in tl for k in ("note_highway", "highway", "synthwave_highway", "guitar_hero", "laser_track", "notetrack")):
            norm = "note_highway"
        elif any(k in tl for k in ("turntable", "vinyl", "record_player", "record")):
            norm = "turntable"
        elif any(k in tl for k in ("prismatic", "bismuth", "crystal", "quartz", "gem", "gemstone", "hopper")):
            norm = "prismatic"
        elif any(k in tl for k in ("quantum", "collider", "particle", "subatomic", "atom", "lorentz")):
            norm = "quantum"
        elif any(k in tl for k in ("ship", "fleet", "fighter", "craft", "vessel", "cruiser")):
            norm = "spaceships"
        elif any(k in tl for k in ("warp", "hyperspace", "starfield")):
            norm = "starfield_warp"
        elif any(k in tl for k in ("landscape", "terrain", "fractal", "canyon", "mountain", "valley", "svs")):
            norm = "landscape"
        elif any(k in tl for k in ("space", "wireframe", "model", "star", "galaxy", "cosmos", "nebula", "astro")):
            norm = "space"
        else:
            norm = t
        if norm not in normalized_themes:
            normalized_themes.append(norm)

    args.theme_list = normalized_themes or ["space"]

    args.overlay_style_explicit = args.overlay_style is not None
    if args.overlay_style is None:
        cfg_style = cfg.get("overlays", {}).get("style", "corners")
        args.overlay_style = "none" if cfg_style is None else str(cfg_style)

    args.overlay_style = normalize_overlay_style(args.overlay_style)

    args.bottom_bar_explicit = args.bottom_bar is not None
    if args.bottom_bar is None:
        args.bottom_bar = str(cfg.get("overlays", {}).get("bottom_bar", "cycle"))
    args.bottom_bar = normalize_bottom_bar_mode(args.bottom_bar)

    return args
