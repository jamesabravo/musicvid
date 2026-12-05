#!/usr/bin/env python3
"""
story.py - Story-to-Config Parser, Compiler & Prompt Engine for Storymask Videos.

Translates natural language or structured YAML story outlines into fully validated
scene metadata for musicvid's storymask engine.

Handles:
  - Natural language line parsing ("scene: terminal overlay used to show...")
  - Structured YAML scene definitions
  - Camera directives (pull-out, push-in, Dutch angle, pan, shake, rack-focus)
  - Color mask mappings:
      * 0xFF0000 (Red): Windows / 3D space objects (planets, starfields, cruisers)
      * 0x00FFFF (Cyan): Main info / alert display (primary scene text only, e.g. "WARNING: SHIP DETECTED")
      * 0x00FF00 (Green): Aux terminals / live visualizers (spectrum, waveform, musical stave, scrolling debug)
      * 0xFFFF00 (Yellow): Beat-synced flashing LEDs / indicator lights
  - Audio duration and beat/measure timeline alignment
  - Export to .musicvid.json project format
"""

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple
import yaml


IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tga", ".tif", ".tiff")
VIDEO_EXTENSIONS = (".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v")
_DISABLED_BG_VALUES = {"none", "null", "blender", "3d", "starfield", "stars", ""}


def is_video_asset(path_or_name: Optional[str]) -> bool:
    """Returns True if the given filename or path has a supported video extension."""
    if not path_or_name:
        return False
    _, ext = os.path.splitext(str(path_or_name).strip().lower())
    return ext in VIDEO_EXTENSIONS


def is_background_disabled(raw_bg: Any) -> bool:
    """Returns True when a scene background explicitly disables 2D/video backdrops."""
    if raw_bg is None:
        return True
    if isinstance(raw_bg, str) and raw_bg.strip().lower() in _DISABLED_BG_VALUES:
        return True
    return False


def resolve_background_theme(raw_bg: Any = None, background_theme: Any = None) -> Optional[str]:
    """
    Resolves a 3D Blender theme name to render behind a storymask plate.
    Supports:
      - Explicit `background_theme: "spaceships"`
      - Prefixed `background: "theme:spaceships"`
      - Bare canonical theme name `background: "spaceships"`
    Returns the canonical theme name or None if not a 3D theme background.
    Raises ValueError if an explicit background_theme or theme: prefix is invalid.
    """
    from .blender.registry import THEME_GENERATORS

    valid_themes = {k for k in THEME_GENERATORS.keys() if k != "storymask"}

    if background_theme is not None:
        bt = str(background_theme).strip().lower()
        if bt and bt not in ("none", "null"):
            if bt.startswith("theme:"):
                bt = bt[len("theme:"):].strip()
            if bt not in valid_themes:
                raise ValueError(
                    f"Invalid background_theme {background_theme!r}. "
                    f"Valid 3D themes: {', '.join(sorted(valid_themes))}"
                )
            return bt

    if isinstance(raw_bg, str):
        bg_s = raw_bg.strip()
        bg_l = bg_s.lower()
        if bg_l.startswith("theme:"):
            bt = bg_l[len("theme:"):].strip()
            if bt not in valid_themes:
                raise ValueError(
                    f"Invalid background theme {raw_bg!r}. "
                    f"Valid 3D themes: {', '.join(sorted(valid_themes))}"
                )
            return bt
        if bg_l in valid_themes:
            return bg_l

    return None


def resolve_story_asset(name: Optional[str], art_dir: Optional[str] = None) -> Optional[str]:
    """
    Resolves a story artwork or video file path strictly from the story's own paths / art_dir.
    Never falls back to any hardcoded repository assets directory.
    """
    if not name:
        return None
    raw = os.path.expanduser(str(name).strip())
    if not raw:
        return None

    cands: List[str] = [raw]
    _, ext = os.path.splitext(raw)

    if art_dir:
        base = os.path.abspath(os.path.expanduser(str(art_dir).strip()))
        cands.append(os.path.join(base, raw))
        if not ext:
            cands.append(os.path.join(base, f"{raw}.png"))
        if os.path.isdir(base):
            targets = [raw] if ext else [f"{raw}.png", raw]
            for root, dirs, files in os.walk(base):
                dirs.sort()
                for fn in targets:
                    if fn in files:
                        cands.append(os.path.join(root, fn))

    for cand in cands:
        if os.path.exists(cand) and os.path.isfile(cand):
            return os.path.abspath(cand)
    return None


def validate_story_assets(story_data: Dict[str, Any]) -> None:
    """
    Validates that every storymask scene specifies a plate and that all referenced
    artwork/video files exist on disk (resolved against story/scene art_dir).
    Raises ValueError or FileNotFoundError on missing/invalid art specifications.
    """
    story_art_dir = story_data.get("art_dir")
    for idx, sc in enumerate(story_data.get("scenes", []), start=1):
        sc_theme = str(sc.get("theme") or "storymask").strip().lower() or "storymask"
        art_dir = sc.get("art_dir") or story_art_dir
        sc_id = sc.get("id", idx)

        if sc_theme not in ("storymask", "story_mask"):
            raw_bg = sc.get("background")
            if raw_bg is not None and not is_background_disabled(raw_bg):
                bg_theme = resolve_background_theme(raw_bg, sc.get("background_theme"))
                if not bg_theme and not resolve_story_asset(raw_bg, art_dir=art_dir):
                    raise FileNotFoundError(
                        f"Scene #{sc_id} background artwork not found: {raw_bg!r} (art_dir={art_dir!r})"
                    )
            continue

        raw_layers = sc.get("layers")
        plate = sc.get("plate")
        if raw_layers:
            if not isinstance(raw_layers, list):
                raise ValueError(f"Scene #{sc_id} 'layers' must be a list.")
            for l_idx, layer in enumerate(raw_layers, start=1):
                l_plate = layer.get("plate") if isinstance(layer, dict) else layer
                if not l_plate:
                    raise ValueError(
                        f"Scene #{sc_id} layer #{l_idx} is missing required 'plate' artwork."
                    )
                if not resolve_story_asset(l_plate, art_dir=art_dir):
                    raise FileNotFoundError(
                        f"Scene #{sc_id} layer #{l_idx} plate artwork not found: {l_plate!r} (art_dir={art_dir!r})"
                    )
        else:
            if not plate:
                raise ValueError(
                    f"Scene #{sc_id} is missing required 'plate' artwork. "
                    "All artwork must be specified in the story."
                )
            if not resolve_story_asset(plate, art_dir=art_dir):
                raise FileNotFoundError(
                    f"Scene #{sc_id} plate artwork not found: {plate!r} (art_dir={art_dir!r})"
                )

        raw_bg = sc.get("background")
        bg_theme = resolve_background_theme(raw_bg, sc.get("background_theme"))
        if not bg_theme and not is_background_disabled(raw_bg):
            if not resolve_story_asset(raw_bg, art_dir=art_dir):
                raise FileNotFoundError(
                    f"Scene #{sc_id} background artwork/video not found: {raw_bg!r} (art_dir={art_dir!r})"
                )

        raw_vid = sc.get("video")
        if raw_vid and not resolve_story_asset(raw_vid, art_dir=art_dir):
            raise FileNotFoundError(
                f"Scene #{sc_id} monitor video not found: {raw_vid!r} (art_dir={art_dir!r})"
            )


# Standard AI System Prompt Template for converting user story ideas into story.yaml
AI_DIRECTOR_SYSTEM_PROMPT = """You are a Cinematic Story Cinematographer and Visual Director for musicvid.
Your job is to convert the user's high-level story outline into a validated YAML config
that drives a 3D Blender pipeline utilizing color-coded 2D artwork masking overlays.

ARTWORK RULES:
- All artwork (plates, image backdrops, video backdrops, monitor videos) MUST be specified in the story.
- Set top-level `art_dir` when the user specifies an artwork directory, and use the exact filenames given by the user.
- `background` may be an image file (e.g. `background-dystopian.png`), a video file (e.g. `fire.mp4`, automatically sped up or slowed down to fit the scene duration without looping), or `"none"` / omitted for pure 3D Blender space/starfields.

COLOR MASK RULES:
- 0xFF0000 (Red): Cutout windows showing either the specified 2D/video backdrop or real 3D rendered space (dense starfields, gas giants, asteroid fields, approaching 3D warships).
- 0x00FFFF (Cyan): Main Information / Alert Display. Used ONLY for primary scene text (e.g. "WARNING: SHIP DETECTED"), never for spectrum/waveform/stave/debug.
- 0x00FF00 (Green): Aux Terminals & Live Visualizers (audio spectrum, waveform oscilloscope, musical stave, or scrolling debug telemetry).
- 0xFF00FF (Magenta): Video Monitor (external video file played inside the monitor mask, time-stretched to fit without looping).
- 0xFFFF00 (Yellow): Flashing LED indicator lights and status beacons.

CINEMATIC TECHNIQUES AVAILABLE:
Camera Movements:
- pull_out: Starts tight (e.g. on terminal screen or character detail at 2.2x-3.0x zoom) and retreats back to reveal full cockpit and windows.
- push_in: Dramatic dolly-in towards terminal or subject (1.0x -> 2.5x).
- dutch_angle: Canted frame roll (10° to 35°) to convey tension, unease, or combat alert.
- pan: Horizontal sweep across cockpit or alien skyline.
- shake: Procedural jitter ("ntsc_vhs", "heavy_footsteps", "explosion").
- rack_focus: Shifts depth of field from blurred foreground plate to sharp distant 3D space objects.

OUTPUT FORMAT:
Generate ONLY valid YAML matching this schema:

version: "1.0"
title: "Story Title"
art_dir: "/path/to/artwork/directory"
scenes:
  - id: 1
    segments: 2
    duration: 6.0
    plate: "terminal.png"          # Exact plate filename (resolved in art_dir or full path)
    background: "none"             # Image file, video file (e.g. "fire.mp4", no looping), or "none" for 3D space
    camera:
      motion: "pull_out"           # pull_out, push_in, dutch_angle, pan, static
      start_zoom: 2.2              # Starting zoom multiplier
      end_zoom: 1.0                # Ending zoom multiplier
      dutch_angle: 0.0             # Roll angle in degrees (e.g. 15.0 for tension)
      shake: "none"                # none, light, ntsc_vhs, heavy
    windows:
      stars: true
      space_objects:
        - type: "planet"           # planet, cruiser, fleet
          style: "ringed_gas_giant"# ringed_gas_giant, emerald_neon, celestial_alignment, dreadnought
    terminals:
      main:
        header: "RADAR TRACKING // AUTO-SWEEP"
        lines:
          - "TARGET DETECTED: SECTOR 7"
          - "RANGE: 3,420 km // CLOSING"
          - "ALERT: HOSTILE SIGNATURE"
      aux:
        lines:
          - "SYS: ACTIVE"
          - "COMMS: LOCKED"
      status:
        lines:
          - "DEFENSE: ONLINE"
    leds:
      pattern: "slow_pulse"        # slow_pulse, rapid_alarm, strobe, alternating
    cinematic_fx:
      speed_lines: false
      lightning: false
"""


_MEDIA_TOKEN_RE = re.compile(
    r'(?P<path>[^\s()\[\],;:\'"]+\.(?:png|jpe?g|webp|bmp|tga|tiff?|mp4|mov|mkv|webm|avi|m4v))',
    re.IGNORECASE,
)


def _extract_scene_media_refs_ex(
    desc: str,
) -> Tuple[List[Tuple[str, int, int]], Optional[str], Optional[str], Optional[str]]:
    """
    Extracts explicit (plate_matches, background, background_theme, monitor_video)
    from a natural-language scene line.

    Supports single-plate and multi-mask parallax scenes, e.g.:
      - "multiple building masks (building.png & buildings2.png) moving slowly in opposite directions overlaying a dystopian background (dyst.png)"
      - "foreground (fg.png) moving left and midground (mid.png) moving right overlaying torched earth backdrop (fire.mp4)"
      - "zoom out of slow moving female (female.png) overlaying faster moving dystopian backdrop (background-dystopian.png)"
      - "control room (control-room.png) with main terminal showing video: /tmp/clip.mp4"
    """
    plates: List[Tuple[str, int, int]] = []
    background: Optional[str] = None
    background_theme: Optional[str] = None
    monitor_video: Optional[str] = None

    matches = list(_MEDIA_TOKEN_RE.finditer(desc))
    image_matches = [m for m in matches if not is_video_asset(m.group("path"))]
    bg_cues = ("backdrop", "background", "overlaying", "behind", "over ")
    mon_cues = ("showing video", "video:", "monitor", "terminal", "screen", "vdu", "display")
    plate_cues = ("mask", "masks", "layer", "layers", "plate", "plates", "foreground", "midground")

    prev_end = 0
    for m in matches:
        raw_path = m.group("path").strip().rstrip(".,;")
        since_prev = desc[prev_end:m.start()].lower()
        near_before = desc[max(0, m.start() - 72):m.start()].lower()
        prev_end = m.end()

        if is_video_asset(raw_path):
            last_bg = max((near_before.rfind(c) for c in bg_cues), default=-1)
            last_mon = max((near_before.rfind(c) for c in mon_cues), default=-1)
            if last_bg >= 0 and last_bg >= last_mon and background is None:
                background = raw_path
            elif monitor_video is None:
                monitor_video = raw_path
            elif background is None:
                background = raw_path
        else:
            last_bg = max((since_prev.rfind(c) for c in bg_cues), default=-1)
            last_plate = max((since_prev.rfind(c) for c in plate_cues), default=-1)
            is_explicit_bg = last_bg >= 0 and last_bg >= last_plate
            if is_explicit_bg and background is None and (len(plates) > 0 or len(image_matches) > 1):
                background = raw_path
            else:
                plates.append((raw_path, m.start(), m.end()))

    # Legacy 2-image fallback: if 2 images appeared with no background cue and no multi-mask cue,
    # treat the second image as the background (preserving historical behavior).
    if len(plates) == 2 and background is None:
        between = desc[plates[0][2]:plates[1][1]].lower()
        desc_l = desc.lower()
        same_paren = "(" in desc[:plates[0][1]] and ")" not in between
        multi_cues = (
            same_paren
            or "&" in between
            or "+" in between
            or any(
                w in desc_l
                for w in (
                    "masks", "layers", "parallax", "multiple",
                    "opposite", "opesite", "opposing", "counter",
                    "moving left", "moving right", "scroll",
                )
            )
        )
        if not multi_cues:
            background = plates.pop()[0]

    # Optional 3D theme background in natural language when no image/video backdrop was given
    # e.g. "... overlaying spaceships theme" or "... overlaying theme:cyberpunk"
    if background is None:
        from .blender.registry import THEME_GENERATORS

        valid_themes = {k for k in THEME_GENERATORS.keys() if k != "storymask"}
        theme_m = re.search(
            r'(?:overlaying|behind|over|background|backdrop)[^()\n]{0,40}?\btheme\s*:\s*([a-z0-9_\-]+)',
            desc,
            re.IGNORECASE,
        )
        if theme_m:
            cand = theme_m.group(1).strip().lower()
            if cand in valid_themes:
                background_theme = cand
        else:
            theme_m2 = re.search(
                r'(?:overlaying|behind|over)\s+(?:a\s+|an\s+|the\s+)?([a-z0-9_\-]+)\s+(?:theme|3d\s+theme|backdrop|background)\b',
                desc,
                re.IGNORECASE,
            )
            if theme_m2:
                cand = theme_m2.group(1).strip().lower()
                if cand in valid_themes:
                    background_theme = cand

    return plates, background, background_theme, monitor_video


def _extract_scene_media_refs(desc: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Backwards-compatible wrapper returning (primary_plate, background, monitor_video).
    """
    plates, background, _bg_theme, monitor_video = _extract_scene_media_refs_ex(desc)
    primary_plate = plates[0][0] if plates else None
    return primary_plate, background, monitor_video


def _build_parallax_layers(
    plate_matches: List[Tuple[str, int, int]],
    desc: str,
) -> List[Dict[str, Any]]:
    """
    Builds ordered front-to-back parallax layer configs from multiple plate references
    and natural-language motion cues (speed, opposite/left/right directions, tiling).
    """
    desc_l = desc.lower()

    # Speed magnitude (fraction of plane width across clip)
    if any(w in desc_l for w in ("very slow", "barely", "creep", "creeping")):
        base_speed = 0.08
    elif any(w in desc_l for w in ("slow", "slowly", "gentle", "gently", "drifting", "drift")):
        base_speed = 0.16
    elif any(w in desc_l for w in ("fast", "rapid", "rapidly", "speeding", "racing", "quickly")):
        base_speed = 0.44
    else:
        base_speed = 0.26

    # Seamless UV tiling opt-in
    tile_x = any(
        w in desc_l
        for w in ("seamless", "tiling", "tiled", "tile", "repeating", "repeat", "endless", "infinite", "looping")
    )

    # Global direction mode
    is_opposite = any(
        w in desc_l
        for w in (
            "opposite", "opesite", "oppositte", "opposing", "counter",
            "criss-cross", "crisscross", "crossing",
            "left and right", "right and left", "both directions",
        )
    )
    starts_right = "right and left" in desc_l
    global_left = any(
        w in desc_l
        for w in ("moving left", "move left", "scroll left", "scrolling left", "panning left", "drifting left", "to the left", "leftward")
    )
    global_right = any(
        w in desc_l
        for w in ("moving right", "move right", "scroll right", "scrolling right", "panning right", "drifting right", "to the right", "rightward")
    )

    # Cut off per-layer local text scan before any background clause
    bg_cut = len(desc_l)
    for cue in ("overlaying", "backdrop", "background", "behind"):
        pos = desc_l.find(cue, plate_matches[-1][2])
        if pos != -1:
            bg_cut = min(bg_cut, pos)

    layers: List[Dict[str, Any]] = []
    n = len(plate_matches)
    for idx, (plate_path, start_pos, end_pos) in enumerate(plate_matches):
        next_start = plate_matches[idx + 1][1] if idx + 1 < n else bg_cut
        local_after = desc_l[end_pos:min(next_start, bg_cut)]

        # Depth parallax multiplier: front layers move slightly faster than deeper layers
        depth = round(2.5 + idx * 1.2, 2)
        depth_speed = round(base_speed * max(0.45, 1.0 - idx * 0.22), 4)

        local_left = bool(re.search(r'\bleft(?:ward)?\b', local_after))
        local_right = bool(re.search(r'\bright(?:ward)?\b', local_after))
        local_up = bool(re.search(r'\bup(?:ward)?\b', local_after))
        local_down = bool(re.search(r'\bdown(?:ward)?\b', local_after))

        scroll_x = 0.0
        scroll_y = 0.0

        if local_left and not local_right:
            scroll_x = -depth_speed
        elif local_right and not local_left:
            scroll_x = depth_speed
        elif is_opposite:
            sign = (1.0 if (idx % 2 == 0) else -1.0) if starts_right else (-1.0 if (idx % 2 == 0) else 1.0)
            scroll_x = round(sign * depth_speed, 4)
        elif global_left and not global_right:
            scroll_x = -depth_speed
        elif global_right and not global_left:
            scroll_x = depth_speed
        else:
            # Default subtle parallax drift in opposite directions for multi-mask scenes
            sign = -1.0 if (idx % 2 == 0) else 1.0
            scroll_x = round(sign * depth_speed, 4)

        if local_up and not local_down:
            scroll_y = round(depth_speed * 0.5, 4)
        elif local_down and not local_up:
            scroll_y = round(-depth_speed * 0.5, 4)

        layers.append({
            "plate": plate_path,
            "depth": depth,
            "scroll_x": scroll_x,
            "scroll_y": scroll_y,
            "tile_x": tile_x,
            "tile_y": False,
            "scale": 1.0,
            "opacity": 1.0,
        })

    return layers


def parse_loose_story_prompt(text: str) -> List[Dict[str, Any]]:
    """
    Parses natural language story outlines such as:
      All scenes are 2 segments in length.
      All artwork in directory /path/to/art/story .
      scene: zoom out of slow moving female (female.png) overlaying faster moving dystopian backdrop (background-dystopian.png)
      scene: cockpit terminal (terminal.png) pulling out from a warning that a hostile ship has been detected
      scene: zoom out of slow moving female (female.png) fiend overlaying torched earth backdrop (fire.mp4)
    and returns a structured list of scene dictionaries.
    """
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    scenes = []
    scene_idx = 1
    default_segments: Optional[int] = None
    story_art_dir: Optional[str] = None

    for line in lines:
        if line.startswith("#"):
            continue

        # Story-level directive: "All scenes are 2 segments in length."
        seg_dir_m = re.match(
            r'^(?:all\s+scenes\s+(?:are\s+)?(\d+)\s+segments?\b|(?:default\s+)?segments?\s*[:=]\s*(\d+)\b)',
            line,
            re.IGNORECASE,
        )
        if seg_dir_m:
            val = seg_dir_m.group(1) or seg_dir_m.group(2)
            default_segments = max(1, int(val))
            continue

        # Story-level directive: "All artwork in directory /path/to/dir ."
        art_dir_m = re.match(
            r'^(?:all\s+)?(?:art(?:work)?\s+(?:is\s+)?(?:in\s+)?(?:dir(?:ectory)?|folder|path)\s*[:=]?\s*|art_dir\s*[:=]\s*)(.+)$',
            line,
            re.IGNORECASE,
        )
        if art_dir_m:
            raw_dir = art_dir_m.group(1).strip().rstrip(",;").strip()
            if raw_dir.endswith(".") and not raw_dir.endswith("/.") and raw_dir != ".":
                raw_dir = raw_dir[:-1].strip()
            if raw_dir:
                story_art_dir = raw_dir
            continue

        # Strip optional leading 'scene:', 'scene 1:', '-', etc.
        m = re.match(r'^(?:scene\s*\d*\s*[:\-]?\s*|\-\s*)?(.*)$', line, re.IGNORECASE)
        desc = m.group(1).strip() if m else line.strip()
        if not desc:
            continue

        desc_lower = desc.lower()

        # Inferred scene components (all artwork must be explicitly specified in the story)
        plate_matches, background, background_theme, video_path = _extract_scene_media_refs_ex(desc)
        plate = plate_matches[0][0] if plate_matches else None
        parallax_layers = _build_parallax_layers(plate_matches, desc) if len(plate_matches) > 1 else None
        motion = "static"
        start_zoom = 1.0
        end_zoom = 1.0
        dutch_angle = 0.0
        shake = "none"
        led_pattern = "slow_pulse"
        speed_lines = False
        particles = "none"
        shockwave = False
        aura = "none"
        slashes = False
        impact_frames = False
        lightning = False
        space_objects = []

        main_text = []
        aux_text = []
        status_text = []

        # Terminal Visualizer Modes (scrolling_text, spectrum, waveform, musical_score)
        main_mode = "scrolling_text"
        aux_mode = "spectrum"
        status_mode = "waveform"

        if any(w in desc_lower for w in ("spectrum", "fft", "frequency", "equalizer")):
            main_mode = "spectrum"
            aux_mode = "waveform"
            status_mode = "scrolling_text"
        elif any(w in desc_lower for w in ("waveform", "oscilloscope", "audio wave")):
            main_mode = "waveform"
            aux_mode = "spectrum"
            status_mode = "musical_score"
        elif any(w in desc_lower for w in ("stave", "staff", "score", "notes")):
            main_mode = "musical_score"
            aux_mode = "waveform"
            status_mode = "spectrum"

        # Button / LED pattern inference
        if any(w in desc_lower for w in ("button", "strobe", "chase", "flash")):
            led_pattern = "rapid_alarm" if "alarm" in desc_lower else "staggered"

        # Motion & Framing inference
        if any(w in desc_lower for w in ("pull out", "pull away", "pull back", "zoom out", "retreat")):
            motion = "pull_out"
            start_zoom = 2.4
            end_zoom = 1.0
        elif any(w in desc_lower for w in ("zoom in", "push in", "dolly in", "tight")):
            motion = "push_in"
            start_zoom = 1.0
            end_zoom = 2.2
        elif any(w in desc_lower for w in ("dutch", "canted", "tilt", "roll")):
            motion = "dutch_angle"
            dutch_angle = 18.0
        elif any(w in desc_lower for w in ("whip", "swish")):
            motion = "whip_pan"
        elif any(w in desc_lower for w in ("pan", "sweep")):
            motion = "pan"

        if any(w in desc_lower for w in ("shake", "rumble", "vibration", "impact", "vhs")):
            shake = "ntsc_vhs"

        if any(w in desc_lower for w in ("speed line", "warp", "hyperspace", "velocity")):
            speed_lines = True

        if any(w in desc_lower for w in ("ember", "fire", "spark", "burning")):
            particles = "embers"
        elif any(w in desc_lower for w in ("spore", "bioluminescent", "alien spore")):
            particles = "space_spores"
        elif any(w in desc_lower for w in ("particle", "dust", "mote", "floating")):
            particles = "dust"

        if any(w in desc_lower for w in ("shockwave", "blast", "explosion", "impact ring", "detonation")):
            shockwave = True

        if any(w in desc_lower for w in ("gold aura", "golden aura", "super saiyan", "saiyan")):
            aura = "gold"
        elif any(w in desc_lower for w in ("crimson aura", "red aura", "demon aura", "berserk")):
            aura = "crimson"
        elif any(w in desc_lower for w in ("violet aura", "purple aura", "void aura", "dark magic")):
            aura = "violet"
        elif any(w in desc_lower for w in ("aura", "power up", "energy field", "ki", "glow")):
            aura = "cyan"

        if any(w in desc_lower for w in ("slash", "blade", "sword", "energy beam", "laser beam", "cutting")):
            slashes = True

        if any(w in desc_lower for w in ("impact frame", "smear frame", "impact flash", "stark flash")):
            impact_frames = True

        if any(w in desc_lower for w in ("lightning", "thunderstorm", "thunderbolt", "electric storm")):
            lightning = True

        # Content & Narrative inference (specific contexts first)
        if any(w in desc_lower for w in ("alien sky", "skyline", "hovering", "clouds", "formation")):
            space_objects.append({
                "type": "planet",
                "style": "celestial_alignment",
            })
            main_text = [
                "ATMOSPHERIC ENTRY: COMPLETED",
                "ALTITUDE: 12,400 M // CLOUD DECK",
                "OPTICAL RADAR: MULTI-VESSEL LOCK",
                "VESSELS IN FORMATION: 3 CRUISERS",
                "SIGNAL: SYNCHRONIZED CARRIER",
                "TACTICAL ADVISORY: HOLD FIRE",
            ]
            aux_text = ["SURVEY: RUNNING", "THERMAL: AMBIENT", "BARO: 104.2 kPa"]
            status_text = ["FORM: DELTA-3", "BEACON: ACTIVE"]
            led_pattern = "alternating"

        elif any(w in desc_lower for w in ("ship", "cruiser", "dreadnought", "hostile", "fleet")):
            space_objects.append({
                "type": "cruiser",
                "style": "dreadnought",
            })
            main_text = [
                "RADAR SWEEP: 042.8° FL -14.2°",
                "TARGET DETECTED: SECTOR 7",
                "RANGE: 3,420m ALT: +640m",
                "PROX: 142.65 MHz [CARRIER LOCKED]",
                "ALERT: HOSTILE SIGNATURE IDENTIFIED",
                "STATUS: TRACKING LOCK ACQUIRED",
                "AUTO: DEPLOY COUNTERMEASURES",
            ]
            aux_text = [
                "WEAPONS: CHARGED",
                "SHIELD: 98.4%",
                "VECTOR: CLOSING",
            ]
            status_text = ["COMBAT READY", "GRID: ACTIVE"]
            led_pattern = "rapid_alarm"
            if dutch_angle == 0.0 and motion == "static":
                dutch_angle = 15.0

        elif any(w in desc_lower for w in ("planet", "gas giant", "ring", "celestial")):
            space_objects.append({
                "type": "planet",
                "style": "ringed_gas_giant",
            })
            main_text = [
                "ORBITAL TRAJECTORY: SYNCHRONIZED",
                "TARGET: GAS GIANT AETHON-IV",
                "EQUATORIAL RADIUS: 68,400 KM",
                "ATMOSPHERE: H2 / HE / CH4 MESH",
                "RING SYSTEM: 3 SUB-DIVISIONS",
                "SURFACE SCAN: 4 MINING BEACONS",
                "STATUS: STABLE ORBITAL INSERTION",
            ]
            aux_text = ["SENSORS: NOMINAL", "DATA LINK: 4.8 GB/s", "GEO-LATTICE: LOCKED"]
            status_text = ["ORBIT: ESTABLISHED", "GRAV: 1.42 G"]
            led_pattern = "slow_pulse"

        elif any(w in desc_lower for w in ("alien sky", "skyline", "hovering", "clouds")):
            space_objects.append({
                "type": "planet",
                "style": "celestial_alignment",
            })
            main_text = [
                "ATMOSPHERIC ENTRY: COMPLETED",
                "ALTITUDE: 12,400 M // CLOUD DECK",
                "OPTICAL RADAR: MULTI-VESSEL LOCK",
                "VESSELS IN FORMATION: 3 CRUISERS",
                "SIGNAL: SYNCHRONIZED CARRIER",
                "TACTICAL ADVISORY: HOLD FIRE",
            ]
            aux_text = ["SURVEY: RUNNING", "THERMAL: AMBIENT", "BARO: 104.2 kPa"]
            status_text = ["FORM: DELTA-3", "BEACON: ACTIVE"]
            led_pattern = "alternating"

        else:
            # Default tactical terminal
            space_objects.append({
                "type": "planet",
                "style": "ringed_gas_giant",
            })
            main_text = [
                "TACTICAL KERNEL v4.2 [ONLINE]",
                "CONSOLE: DECK-24 // AUTH: LEVEL-A",
                "SUBSYSTEMS: ALL NODES SYNCHED",
                "DEEP SPACE RADAR: SCANNING...",
                "SECTOR: DEEP VOID ZONE 9",
                "STATUS: STANDBY MODE",
            ]
            aux_text = ["TELEMETRY: OK", "POWER: 100%"]
            status_text = ["SYSTEM: READY"]

        scene_dict = {
            "id": scene_idx,
            "description": desc,
            "plate": plate,
            "background": background,
            "duration": 6.0,
            "camera": {
                "motion": motion,
                "start_zoom": start_zoom,
                "end_zoom": end_zoom,
                "dutch_angle": dutch_angle,
                "shake": shake,
            },
            "windows": {
                "stars": True,
                "space_objects": space_objects,
            },
            "terminals": {
                "main": {
                    "mode": main_mode,
                    "header": "CONSOLE 01 // TACTICAL TELEMETRY",
                    "lines": main_text,
                },
                "aux": {
                    "mode": aux_mode,
                    "lines": aux_text,
                },
                "status": {
                    "mode": status_mode,
                    "lines": status_text,
                },
            },
            "leds": {
                "pattern": led_pattern,
            },
            "cinematic_fx": {
                "speed_lines": speed_lines,
                "particles": particles,
                "shockwave": shockwave,
                "aura": aura,
                "slashes": slashes,
                "impact_frames": impact_frames,
                "lightning": lightning,
            },
        }
        if parallax_layers:
            scene_dict["layers"] = parallax_layers
        if background_theme:
            scene_dict["background_theme"] = background_theme
        if video_path:
            scene_dict["video"] = video_path
        if default_segments is not None:
            scene_dict["segments"] = default_segments
        if story_art_dir:
            scene_dict["art_dir"] = story_art_dir
        scenes.append(scene_dict)
        scene_idx += 1

    return scenes


def load_story(source_path_or_text: str) -> Dict[str, Any]:
    """
    Loads story from a YAML file, JSON file, or plain text prompt string.
    Returns normalized story dict with 'title', optional 'art_dir', and 'scenes'.
    """
    if os.path.exists(source_path_or_text):
        with open(source_path_or_text, "r", encoding="utf-8") as f:
            content = f.read()
    else:
        content = source_path_or_text

    # Try YAML first
    try:
        data = yaml.safe_load(content)
        if isinstance(data, dict) and "scenes" in data:
            return data
    except Exception:
        pass

    # If YAML doesn't have scenes or is plain text, parse as prompt lines
    scenes = parse_loose_story_prompt(content)
    story: Dict[str, Any] = {
        "title": "Story Timeline",
        "scenes": scenes,
    }
    for sc in scenes:
        if sc.get("art_dir"):
            story["art_dir"] = sc["art_dir"]
            break
    return story


def compile_story_timeline(
    story_data: Dict[str, Any],
    total_duration: float = 60.0,
    measure_cuts: Optional[List[float]] = None,
) -> List[Dict[str, Any]]:
    """
    Compiles story scenes into a musicvid timeline with calculated start times
    and durations aligned to musical beats/measure cuts if provided.
    """
    scenes = story_data.get("scenes", [])
    if not scenes:
        return []

    num_scenes = len(scenes)
    story_art_dir = story_data.get("art_dir")
    story_border_image = story_data.get("border_image")
    story_default_segs = story_data.get(
        "segments", story_data.get("default_segments", story_data.get("midi_segments"))
    )

    def _finalize_scene(sc_orig: Dict[str, Any], idx_num: int, start_t: float, dur_val: float) -> Dict[str, Any]:
        sc_copy = dict(sc_orig)
        sc_copy["id"] = idx_num
        sc_copy["start_time"] = round(start_t, 3)
        sc_copy["duration"] = round(dur_val, 3)
        if story_art_dir and not sc_copy.get("art_dir"):
            sc_copy["art_dir"] = story_art_dir
        if story_border_image and not sc_copy.get("border_image"):
            sc_copy["border_image"] = story_border_image
        return sc_copy

    # Calculate scene durations
    # When total_duration exceeds the story duration, cycle scenes across musical downbeats
    timeline = []
    cur_t = 0.0
    scene_idx = 0

    if measure_cuts and len(measure_cuts) > 0:
        sorted_cuts = sorted(float(c) for c in measure_cuts if 0.0 < float(c) <= total_duration)
        m_idx = 0
        while cur_t < total_duration - 1.0 and scene_idx < 120:
            sc_orig = scenes[scene_idx % num_scenes]
            seg_span = sc_orig.get("segments", sc_orig.get("midi_segments", sc_orig.get("sections")))
            if seg_span is None and "duration" not in sc_orig and story_default_segs is not None:
                seg_span = story_default_segs

            if seg_span is not None:
                n_segs = max(1, int(seg_span))
                future_cuts = [c for c in sorted_cuts if c > cur_t + 0.25]
                if len(future_cuts) >= n_segs:
                    end_t = future_cuts[n_segs - 1]
                else:
                    end_t = total_duration
                # Keep m_idx in sync for subsequent duration-based scenes
                while m_idx < len(sorted_cuts) and sorted_cuts[m_idx] <= end_t + 0.05:
                    m_idx += 1
            else:
                target_dur = float(sc_orig.get("duration", 6.0))
                target_t = cur_t + target_dur

                # Find closest measure cut near target_t
                best_m = m_idx
                while best_m < len(sorted_cuts) and sorted_cuts[best_m] < target_t - 0.75:
                    best_m += 1

                if best_m < len(sorted_cuts) and sorted_cuts[best_m] <= total_duration:
                    end_t = sorted_cuts[best_m]
                    m_idx = best_m + 1
                else:
                    end_t = total_duration

            dur = max(2.5, end_t - cur_t)
            if dur <= 0.5:
                break

            timeline.append(_finalize_scene(sc_orig, len(timeline) + 1, cur_t, dur))
            cur_t = end_t
            scene_idx += 1
            if cur_t >= total_duration - 0.2:
                break
    else:
        # Step through scenes cycling until total_duration is reached
        while cur_t < total_duration - 0.5 and scene_idx < 120:
            sc_orig = scenes[scene_idx % num_scenes]
            seg_span = sc_orig.get("segments", sc_orig.get("midi_segments", sc_orig.get("sections")))
            if seg_span is None and "duration" not in sc_orig and story_default_segs is not None:
                seg_span = story_default_segs
            base_dur = float(sc_orig.get("duration", 6.0))
            target_dur = base_dur * max(1, int(seg_span)) if seg_span is not None else base_dur
            dur = min(target_dur, total_duration - cur_t)
            if dur <= 0.5:
                break

            timeline.append(_finalize_scene(sc_orig, len(timeline) + 1, cur_t, dur))
            cur_t += dur
            scene_idx += 1

    return timeline


def export_to_musicvid_project(
    timeline: List[Dict[str, Any]],
    output_path: str,
    audio_path: Optional[str] = None,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> str:
    """
    Converts compiled story timeline into a standard .musicvid.json project file.
    """
    total_duration = sum(s["duration"] for s in timeline) if timeline else 0.0
    project_timeline = []

    for idx, sc in enumerate(timeline):
        start_t = sc["start_time"]
        dur = sc["duration"]
        tau_s = round(start_t / max(0.001, total_duration), 6)
        tau_e = round((start_t + dur) / max(0.001, total_duration), 6)

        sc_theme = str(sc.get("theme") or "storymask").strip() or "storymask"
        is_storymask_scene = sc_theme.lower() in ("storymask", "story_mask")
        entry = {
            "theme": sc_theme,
            "clip_index": idx + 1,
            "start_time": start_t,
            "duration": dur,
            "tau_start": tau_s,
            "tau_end": tau_e,
            "blender_fx": sc.get("blender_fx", "bloom_glare"),
            "section_label": sc.get("description", f"SCENE_{idx + 1}"),
        }
        if is_storymask_scene:
            sm = {
                "plate": sc.get("plate"),
                "video": sc.get("video"),
                "video_start": sc.get("video_start", 0.0),
                "camera": sc.get("camera", {}),
                "windows": sc.get("windows", {}),
                "terminals": sc.get("terminals", {}),
                "leds": sc.get("leds", {}),
                "cinematic_fx": sc.get("cinematic_fx", {}),
            }
            if sc.get("layers"):
                sm["layers"] = sc.get("layers")
            if sc.get("art_dir"):
                sm["art_dir"] = sc.get("art_dir")
            if "background" in sc:
                sm["background"] = sc.get("background")
            if sc.get("background_theme"):
                sm["background_theme"] = sc.get("background_theme")
            if "background_start" in sc:
                sm["background_start"] = sc.get("background_start", 0.0)
            if sc.get("border_image"):
                sm["border_image"] = sc.get("border_image")
            entry["scene_meta"] = sm
        else:
            non_sm = {}
            if sc.get("background") is not None:
                non_sm["background"] = sc.get("background")
            if sc.get("art_dir"):
                non_sm["art_dir"] = sc.get("art_dir")
            if sc.get("border_image"):
                non_sm["border_image"] = sc.get("border_image")
            if sc.get("space_mode") is not None:
                non_sm["space_mode"] = sc.get("space_mode")
            if non_sm:
                entry["scene_meta"] = non_sm
        project_timeline.append(entry)

    project_data = {
        "metadata": {
            "generator": "musicvid_story",
            "version": "1.0",
            "audio": audio_path,
            "fps": fps,
            "width": width,
            "height": height,
            "total_duration": total_duration,
        },
        "timeline": project_timeline,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(project_data, f, indent=2)

    return output_path
