#!/usr/bin/env python3
"""
Host-side circular vinyl center-label texture generator for the `turntable` Blender theme.
Renders crisp PIL RGBA PNGs showing real-time piece details:
  - Track title, artist/series, and active MIDI section cue
  - Real-time elapsed / remaining / total duration and perimeter progress arc
  - High-contrast end-of-side credits banner during the final seconds
"""

import math
import os
import re
from PIL import Image, ImageDraw, ImageFont

_BASE_CANVAS_CACHE = {}

_FONT_BOLD = [
    "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-ExtraBold.otf",
    "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Bold.otf",
    "/usr/share/fonts/redhat/RedHatDisplay-Bold.otf",
    "/usr/share/fonts/google-noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    r"C:\Windows\Fonts\arialbd.ttf",
]
_FONT_SEMI = [
    "/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-SemiBold.otf",
    "/usr/share/fonts/redhat/RedHatDisplay-SemiBold.otf",
    "/usr/share/fonts/google-noto/NotoSans-SemiBold.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    r"C:\Windows\Fonts\arialbd.ttf",
]
_FONT_MONO_BOLD = [
    "/usr/share/fonts/google-noto/NotoSansMono-Bold.ttf",
    "/usr/share/fonts/adobe-source-code-pro-fonts/SourceCodePro-Bold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-mono-fonts/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/google-droid-sans-mono-fonts/DroidSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    r"C:\Windows\Fonts\consolab.ttf",
]
_FONT_MONO_REG = [
    "/usr/share/fonts/google-noto/NotoSansMono-Medium.ttf",
    "/usr/share/fonts/adobe-source-code-pro-fonts/SourceCodePro-Medium.otf",
    "/usr/share/fonts/google-noto/NotoSansMono-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/dejavu-sans-mono-fonts/DejaVuSansMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    r"C:\Windows\Fonts\consola.ttf",
]


def _load_font(candidates, size):
    for p in candidates:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, max(8, int(size)))
            except Exception:
                pass
    return ImageFont.load_default()


def _fmt_mmss(sec):
    sec = max(0.0, float(sec))
    m = int(sec // 60)
    s = int(sec % 60)
    return f"{m:02d}:{s:02d}"


def _fmt_mmss_d(sec):
    sec = max(0.0, float(sec))
    m = int(sec // 60)
    s = sec % 60.0
    return f"{m:02d}:{s:04.1f}"


def _draw_centered(draw, y, text, font, fill, cx):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw / 2.0 - bbox[0], y - bbox[1]), text, font=font, fill=fill)
    return th


def _collapse_spaced_caps(line: str) -> str:
    """Collapses decorative 'O R B I T A L   D E C A Y' spacing into 'ORBITAL DECAY'."""
    stripped = line.strip()
    tokens = stripped.split()
    if len(tokens) >= 4 and all(len(t) == 1 for t in tokens):
        # Preserve multi-space word breaks if present
        words = re.split(r"\s{3,}", stripped)
        if len(words) > 1:
            return " ".join("".join(w.split()) for w in words)
        return "".join(tokens)
    return stripped


def extract_label_metadata(cfg: dict, audio_path: str = None, title_override: str = None) -> dict:
    """Extracts display title, artist, subtitle, and end-banner credits from config and audio path."""
    if title_override and str(title_override).strip():
        title = str(title_override).strip()
    elif audio_path:
        stem = os.path.splitext(os.path.basename(audio_path))[0]
        stem = re.sub(r"[-_]?master$", "", stem, flags=re.IGNORECASE)
        title = stem.replace("_", " ").strip() or "UNTITLED"
    else:
        title = "UNTITLED"

    term_cfg = (cfg or {}).get("terminal_credits", {})
    lead_sec = float(term_cfg.get("start_before_end_sec", 5.0) or 5.0)
    raw_text = str(term_cfg.get("text", "") or "")

    artist = "MUSICVID"
    subtitle = "PROCEDURAL BLENDER 3D"
    credits_lines = []

    if raw_text and "[[" not in raw_text:
        content_lines = []
        for raw_line in raw_text.splitlines():
            s = raw_line.strip()
            if not s or set(s) <= {"=", "-", "_"} or s.startswith("[ EOF"):
                continue
            content_lines.append(s)

        header_lines = [l for l in content_lines if "...." not in l and "github.com" not in l.lower()]
        detail_lines = [l for l in content_lines if l not in header_lines]

        if header_lines:
            artist = _collapse_spaced_caps(header_lines[0]).upper()
        if len(header_lines) >= 2:
            subtitle = header_lines[1].strip('"').strip("'").upper()
        credits_lines = [l.strip() for l in detail_lines[:3]]

    if not credits_lines:
        credits_lines = [
            f"ARTIST // {artist}",
            "VISUAL ENGINE .. MUSICVID BLENDER 3D",
            "github.com/jamesabravo/musicvid",
        ]

    return {
        "title": title,
        "artist": artist,
        "subtitle": subtitle,
        "end_banner_lead_sec": max(1.5, lead_sec),
        "credits_lines": credits_lines,
    }


def resolve_active_section(section_markers, elapsed_sec: float) -> str:
    """Returns the active section/cue label at elapsed_sec from MIDI section_markers."""
    if not section_markers:
        return "MAIN GROOVE"
    active = None
    for t_sec, lbl in section_markers:
        if float(t_sec) <= elapsed_sec + 0.05:
            active = str(lbl).strip()
        else:
            break
    if not active:
        active = str(section_markers[0][1]).strip()
    if active.isdigit():
        return f"CUE {active}"
    return active.upper()


def _get_base_canvas(size: int) -> Image.Image:
    """Builds and caches the static circular vinyl label background at `size x size`."""
    cached = _BASE_CANVAS_CACHE.get(size)
    if cached is not None:
        return cached.copy()

    img = Image.new("RGBA", (size, size), (12, 15, 22, 255))
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2
    r_half = size // 2
    sc = size / 1536.0

    draw.ellipse([0, 0, size - 1, size - 1], fill=(15, 19, 28, 255))
    m1 = int(round(18 * sc))
    m2 = int(round(86 * sc))
    draw.ellipse(
        [m1, m1, size - 1 - m1, size - 1 - m1],
        fill=(19, 24, 36, 255),
        outline=(66, 82, 110, 255),
        width=max(2, int(round(3 * sc))),
    )
    draw.ellipse(
        [m2, m2, size - 1 - m2, size - 1 - m2],
        fill=(12, 16, 25, 255),
        outline=(44, 58, 82, 255),
        width=max(1, int(round(2 * sc))),
    )

    for k in range(60):
        ang = math.radians(k * 6 - 90)
        is_major = (k % 5 == 0)
        r_in = r_half - (34 if is_major else 24) * sc
        r_out = r_half - 14 * sc
        x1, y1 = cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)
        x2, y2 = cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)
        col = (130, 162, 198, 200) if is_major else (70, 88, 118, 145)
        draw.line([(x1, y1), (x2, y2)], fill=col, width=max(1, int(round((3 if is_major else 2) * sc))))

    # Center spindle rings
    r_sp_out = int(round(88 * sc))
    r_sp_in = int(round(56 * sc))
    draw.ellipse(
        [cx - r_sp_out, cy - r_sp_out, cx + r_sp_out, cy + r_sp_out],
        outline=(90, 112, 145, 195),
        width=max(2, int(round(3 * sc))),
    )
    draw.ellipse(
        [cx - r_sp_in, cy - r_sp_in, cx + r_sp_in, cy + r_sp_in],
        fill=(8, 10, 15, 255),
        outline=(150, 170, 200, 235),
        width=max(2, int(round(4 * sc))),
    )

    _BASE_CANVAS_CACHE[size] = img
    return img.copy()


def generate_label_png(
    out_path: str,
    *,
    title: str = "UNTITLED",
    artist: str = "MUSICVID",
    subtitle: str = "PROCEDURAL BLENDER 3D",
    section_cue: str = "CUE 100",
    elapsed_sec: float = 0.0,
    total_sec: float = 180.0,
    bpm: float = 120.0,
    rpm_label: str = "33⅓ RPM",
    pitch: int = 63,
    end_banner_lead_sec: float = 5.0,
    credits_lines=None,
    size: int = 1536,
):
    """Generates a circular vinyl center label texture PNG at `out_path`."""
    img = _get_base_canvas(size)
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2
    sc = size / 1536.0

    progress = max(0.0, min(1.0, float(elapsed_sec) / max(0.001, float(total_sec))))
    is_end_banner = (float(total_sec) - float(elapsed_sec)) <= float(end_banner_lead_sec)

    m_arc = int(round(46 * sc))
    arc_w = max(8, int(round(18 * sc)))
    arc_box = [m_arc, m_arc, size - 1 - m_arc, size - 1 - m_arc]
    draw.arc(arc_box, start=-90, end=270, fill=(36, 46, 64, 255), width=arc_w)

    arc_color = (255, 174, 38, 255) if is_end_banner else (0, 226, 255, 255)
    if progress > 0.001:
        end_deg = -90.0 + 360.0 * progress
        draw.arc(arc_box, start=-90.0, end=end_deg, fill=arc_color, width=arc_w)
        ph_rad = math.radians(end_deg)
        r_ring = (size - 1 - 2 * m_arc) / 2.0
        px = cx + r_ring * math.cos(ph_rad)
        py = cy + r_ring * math.sin(ph_rad)
        dot_r = max(6, int(round(14 * sc)))
        draw.ellipse(
            [px - dot_r, py - dot_r, px + dot_r, py + dot_r],
            fill=(255, 255, 255, 255),
            outline=arc_color,
            width=max(2, int(round(4 * sc))),
        )

    # Fit long titles gracefully
    title_upper = str(title or "UNTITLED").upper()
    title_font_sz = 136
    if len(title_upper) > 10:
        title_font_sz = max(68, int(136 * 10.0 / len(title_upper)))

    f_artist = _load_font(_FONT_SEMI, 42 * sc)
    f_sub = _load_font(_FONT_MONO_REG, 28 * sc)
    f_title = _load_font(_FONT_BOLD, title_font_sz * sc)
    f_cue = _load_font(_FONT_MONO_BOLD, 35 * sc)
    f_time_big = _load_font(_FONT_MONO_BOLD, 68 * sc)
    f_time_lbl = _load_font(_FONT_MONO_REG, 26 * sc)
    f_meta = _load_font(_FONT_MONO_BOLD, 28 * sc)
    f_banner_hdr = _load_font(_FONT_BOLD, 38 * sc)
    f_banner_body = _load_font(_FONT_MONO_BOLD, 25 * sc)
    f_banner_sub = _load_font(_FONT_MONO_REG, 23 * sc)

    _draw_centered(draw, int(round(148 * sc)), artist[:28], f_artist, (0, 228, 255, 255), cx=cx)
    _draw_centered(draw, int(round(206 * sc)), f'"{subtitle[:34]}"', f_sub, (182, 200, 225, 240), cx=cx)
    draw.line(
        [(cx - int(round(320 * sc)), int(round(262 * sc))), (cx + int(round(320 * sc)), int(round(262 * sc)))],
        fill=(0, 228, 255, 145),
        width=max(1, int(round(3 * sc))),
    )
    _draw_centered(draw, int(round(290 * sc)), title_upper, f_title, (250, 252, 255, 255), cx=cx)

    cue_text = f"NOW PLAYING  //  {str(section_cue).upper()}"
    cue_bbox = draw.textbbox((0, 0), cue_text, font=f_cue)
    cw = (cue_bbox[2] - cue_bbox[0]) + int(round(56 * sc))
    ch = int(round(56 * sc))
    cx0, cy0 = cx - cw // 2, int(round(466 * sc))
    pill_fill = (68, 42, 10, 245) if is_end_banner else (10, 44, 62, 240)
    pill_edge = (255, 178, 45, 255) if is_end_banner else (0, 226, 255, 255)
    draw.rounded_rectangle(
        [cx0, cy0, cx0 + cw, cy0 + ch],
        radius=max(8, ch // 2),
        fill=pill_fill,
        outline=pill_edge,
        width=max(2, int(round(3 * sc))),
    )
    _draw_centered(
        draw,
        cy0 + int(round(11 * sc)),
        cue_text,
        f_cue,
        (255, 246, 220, 255) if is_end_banner else (205, 250, 255, 255),
        cx=cx,
    )

    draw.text((int(round(208 * sc)), cy - int(round(18 * sc))), "SIDE A", font=f_meta, fill=(150, 175, 208, 225))
    draw.text((size - int(round(375 * sc)), cy - int(round(18 * sc))), rpm_label, font=f_meta, fill=(150, 175, 208, 225))

    rem_sec = max(0.0, float(total_sec) - float(elapsed_sec))
    pct = int(round(progress * 100))

    if not is_end_banner:
        dur_str = f"{_fmt_mmss_d(elapsed_sec)} / {_fmt_mmss_d(total_sec)}"
        _draw_centered(draw, int(round(910 * sc)), dur_str, f_time_big, (255, 255, 255, 255), cx=cx)

        sub_dur = f"REMAINING -{_fmt_mmss(rem_sec)}   •   PROGRESS {pct:02d}%"
        _draw_centered(draw, int(round(1002 * sc)), sub_dur, f_time_lbl, (0, 228, 255, 245), cx=cx)

        draw.line(
            [(cx - int(round(330 * sc)), int(round(1062 * sc))), (cx + int(round(330 * sc)), int(round(1062 * sc)))],
            fill=(70, 92, 125, 185),
            width=max(1, int(round(2 * sc))),
        )

        meta_line = f"{float(bpm):.1f} BPM   •   4/4   •   PITCH {int(pitch)}   •   STEREO"
        _draw_centered(draw, int(round(1090 * sc)), meta_line, f_meta, (200, 218, 240, 240), cx=cx)

        _draw_centered(draw, int(round(1168 * sc)), f"AUDIO: {artist[:32]}", f_banner_sub, (138, 158, 188, 225), cx=cx)
        _draw_centered(draw, int(round(1210 * sc)), "MUSICVID BLENDER 3D  •  33⅓ RPM", f_banner_sub, (110, 132, 162, 205), cx=cx)
    else:
        dur_str = f"{_fmt_mmss_d(elapsed_sec)} / {_fmt_mmss_d(total_sec)}"
        _draw_centered(draw, int(round(882 * sc)), dur_str, f_time_big, (255, 216, 125, 255), cx=cx)

        bx0, by0 = int(round(318 * sc)), int(round(968 * sc))
        bx1, by1 = size - bx0, int(round(1236 * sc))
        draw.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=max(8, int(round(22 * sc))),
            fill=(36, 21, 8, 248),
            outline=(255, 178, 45, 255),
            width=max(2, int(round(4 * sc))),
        )
        pad_in = max(3, int(round(6 * sc)))
        draw.rounded_rectangle(
            [bx0 + pad_in, by0 + pad_in, bx1 - pad_in, by0 + int(round(70 * sc))],
            radius=max(6, int(round(16 * sc))),
            fill=(255, 170, 36, 255),
        )
        _draw_centered(draw, by0 + int(round(16 * sc)), "END OF SIDE A  //  [ EOF / HALT ]", f_banner_hdr, (14, 12, 10, 255), cx=cx)

        lines = list(credits_lines or [])[:3]
        if not lines:
            lines = [
                f"AUDIO // {artist[:28]}",
                "VISUAL ENGINE .. MUSICVID BLENDER 3D",
                "github.com/jamesabravo/musicvid",
            ]
        ly = by0 + int(round(88 * sc))
        for idx, line in enumerate(lines):
            col = (255, 242, 212, 255) if idx < 2 else (0, 228, 255, 255)
            _draw_centered(draw, ly, line[:42], f_banner_body if idx < 2 else f_banner_sub, col, cx=cx)
            ly += int(round(44 * sc))

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def generate_segment_label_frames(
    labels_dir: str,
    total_frames: int,
    fps: int,
    turntable_meta: dict,
    is_draft: bool = False,
) -> dict:
    """
    Pre-renders per-tick (0.1s) circular record label PNGs for a segment and returns
    a {frame_idx (1-based): png_path} mapping.
    """
    os.makedirs(labels_dir, exist_ok=True)
    meta = turntable_meta or {}
    start_time = float(meta.get("start_time", 0.0) or 0.0)
    total_dur = float(meta.get("total_duration", 180.0) or 180.0)
    title = str(meta.get("title", "UNTITLED") or "UNTITLED")
    artist = str(meta.get("artist", "MUSICVID") or "MUSICVID")
    subtitle = str(meta.get("subtitle", "PROCEDURAL BLENDER 3D") or "PROCEDURAL BLENDER 3D")
    bpm = float(meta.get("bpm", 120.0) or 120.0)
    pitch = int(meta.get("pitch", 63) or 63)
    section_markers = meta.get("section_markers") or []
    end_lead = float(meta.get("end_banner_lead_sec", 5.0) or 5.0)
    credits_lines = meta.get("credits_lines")
    tex_size = 1024 if is_draft else 1536

    fps_val = float(max(1, fps))
    tick_cache = {}
    frame_map = {}

    for frame_idx in range(1, max(1, int(total_frames)) + 1):
        elapsed = start_time + (frame_idx - 1) / fps_val
        tick_ds = int(round(elapsed * 10.0))
        cue = resolve_active_section(section_markers, elapsed)
        is_end = (total_dur - elapsed) <= end_lead
        cache_key = (tick_ds, cue, is_end)
        png_path = tick_cache.get(cache_key)
        if png_path is None:
            png_path = os.path.join(labels_dir, f"lbl_{len(tick_cache):04d}.png")
            generate_label_png(
                png_path,
                title=title,
                artist=artist,
                subtitle=subtitle,
                section_cue=cue,
                elapsed_sec=tick_ds / 10.0,
                total_sec=total_dur,
                bpm=bpm,
                rpm_label="33⅓ RPM",
                pitch=pitch,
                end_banner_lead_sec=end_lead,
                credits_lines=credits_lines,
                size=tex_size,
            )
            tick_cache[cache_key] = png_path
        frame_map[frame_idx] = png_path

    return frame_map
