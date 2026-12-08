#!/usr/bin/env python3
"""
storymask.py - Mask Processor for Color-Keyed 2D Artwork Plates.

Recognizes standard mask colors on story-specified artwork plates (e.g. terminal.png):
  - 0xFF0000 (Red): Windows / 3D Portals (alpha cutout for 3D worlds, planets, ships, starfields).
  - 0x00FF00 (Green): Aux Terminals / Live Visualizers (spectrum analysis, waveform, musical stave, scrolling debug).
  - 0x00FFFF (Cyan): Main Information / Alert Display (primary scene text only, e.g. "WARNING: SHIP DETECTED").
  - 0xFF00FF (Magenta): Video Monitor (perspective-mapped external video clip playback, e.g. /tmp/crowd.mp4).
  - 0xFFFF00 (Yellow): Indicator LEDs / Alarm Lights (beat-synced flashing lights).
  - 0x0000FF (Blue): Transparent HUD Window (alpha cutout showing background/theme behind it, with optional cockpit/tactical HUD overlay).
"""

from collections import deque
import math
import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


DEFAULT_FONT_PATH = "/usr/share/fonts/google-noto/NotoSansMono-Regular.ttf"
if not os.path.exists(DEFAULT_FONT_PATH):
    # Fallback to any monospace font if not present
    for fb in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "/usr/share/fonts/liberation-mono/LiberationMono-Regular.ttf",
    ):
        if os.path.exists(fb):
            DEFAULT_FONT_PATH = fb
            break


def detect_color_masks(arr: np.ndarray) -> Dict[str, np.ndarray]:
    """Extracts boolean masks for red, green, cyan, magenta, yellow, and blue functional zones."""
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    # Pure Red: high R, low G, low B
    is_red = (r > 180) & (g < 60) & (b < 60)
    # Pure Green: low R, high G, low B
    is_green = (r < 60) & (g > 180) & (b < 60)
    # Pure Cyan (0x00FFFF): strict threshold so natural cyan armor/glow on characters is preserved
    is_cyan = (r <= 5) & (g >= 250) & (b >= 250)
    # Pure Magenta (0xFF00FF): strict threshold for external video monitor playback
    is_magenta = (r >= 250) & (g <= 5) & (b >= 250)
    # Pure Yellow: high R, high G, low B
    is_yellow = (r > 180) & (g > 180) & (b < 60)
    # Pure Blue: low R, low G, high B
    is_blue = (r < 60) & (g < 60) & (b > 180)

    return {
        "red": is_red,
        "green": is_green,
        "cyan": is_cyan,
        "magenta": is_magenta,
        "yellow": is_yellow,
        "blue": is_blue,
    }


def _apply_channel_window_cutout(
    rgba: np.ndarray,
    is_mask: np.ndarray,
    channel_idx: int = 0,
    glass_opacity: float = 0.05,
) -> np.ndarray:
    """
    Converts a single primary-color mask (Red: channel 0, Blue: channel 2) into
    transparency while removing anti-aliased border fringes and despilling/clearing
    RGB channels so no color halo leaks through feathering or Blender bilinear filtering.
    """
    out = np.copy(rgba)
    if not np.any(is_mask):
        return out

    other_idxs = [i for i in range(3) if i != channel_idx]
    c_val = out[:, :, channel_idx].astype(np.float32)
    other_a = out[:, :, other_idxs[0]].astype(np.float32)
    other_b = out[:, :, other_idxs[1]].astype(np.float32)
    max_other = np.maximum(other_a, other_b)
    excess = np.maximum(0.0, c_val - max_other)
    ratio = excess / np.maximum(c_val, 1.0)

    # Dilate mask to isolate only the boundary region where anti-aliased or
    # feathered brush spill occurs (avoids touching legitimate artwork elsewhere).
    mask_u8 = (is_mask * 255).astype(np.uint8)
    mask_pil = Image.fromarray(mask_u8)
    dilated_inner = np.array(mask_pil.filter(ImageFilter.MaxFilter(9))) > 0
    dilated_outer = np.array(mask_pil.filter(ImageFilter.MaxFilter(17))) > 0
    near_ring = dilated_inner & (~is_mask)
    outer_ring = dilated_outer & (~dilated_inner)

    ring_matte = np.zeros(is_mask.shape, dtype=np.float32)
    is_fringe = (
        near_ring & (
            ((excess > 24.0) & (ratio > 0.32))
            | ((c_val > 22.0) & (ratio > 0.65))
        )
    ) | (
        outer_ring & (
            ((excess > 30.0) & (ratio > 0.52))
            | ((c_val > 28.0) & (ratio > 0.72))
        )
    )
    if np.any(is_fringe):
        matte_from_excess = np.clip((excess - 16.0) / 140.0, 0.0, 1.0)
        matte_from_dark = np.where(
            ratio > 0.65,
            np.clip((c_val - 18.0) / 60.0, 0.0, 1.0),
            0.0,
        )
        ring_matte[is_fringe] = np.maximum(
            matte_from_excess[is_fringe],
            matte_from_dark[is_fringe],
        )

    # Despill residual tint on dominant pixels in both rings
    despill_mask = (
        (near_ring & (excess > 8.0) & (ratio > 0.22))
        | (outer_ring & (excess > 14.0) & (ratio > 0.45))
    )
    if np.any(despill_mask):
        despill_strength = np.clip((ratio - 0.22) / 0.35, 0.0, 1.0)
        new_c = c_val - excess * despill_strength
        out[:, :, channel_idx] = np.where(despill_mask, np.clip(new_c, 0, 255), c_val).astype(np.uint8)

    # Combine hard mask + soft fringe matte and apply gentle feathering
    combined_matte = np.maximum(is_mask.astype(np.float32), ring_matte)
    matte_pil = Image.fromarray(np.clip(combined_matte * 255.0, 0, 255).astype(np.uint8))
    feather = np.array(matte_pil.filter(ImageFilter.GaussianBlur(radius=0.6)), dtype=np.float32) / 255.0
    feather = np.maximum(combined_matte, feather)

    # Replace masked RGB inside keyed-out areas BEFORE alpha is applied
    keyed_pixels = is_mask | (ring_matte >= 0.85)
    if glass_opacity > 1e-4:
        out[keyed_pixels, 0] = 14
        out[keyed_pixels, 1] = 22
        out[keyed_pixels, 2] = 30
    else:
        out[keyed_pixels, 0] = 0
        out[keyed_pixels, 1] = 0
        out[keyed_pixels, 2] = 0

    alpha_ch = 1.0 - feather * (1.0 - glass_opacity)
    out[:, :, 3] = np.clip(out[:, :, 3].astype(np.float32) * alpha_ch, 0, 255).astype(np.uint8)
    return out


def apply_red_window_cutout(
    rgba: np.ndarray,
    is_red: np.ndarray,
    glass_opacity: float = 0.05,
) -> np.ndarray:
    """Converts red-keyed (0xFF0000) window regions to transparency with fringe despill."""
    return _apply_channel_window_cutout(rgba, is_red, channel_idx=0, glass_opacity=glass_opacity)


def apply_blue_window_cutout(
    rgba: np.ndarray,
    is_blue: np.ndarray,
    glass_opacity: float = 0.05,
) -> np.ndarray:
    """Converts blue-keyed (0x0000FF) HUD window regions to transparency with fringe despill."""
    return _apply_channel_window_cutout(rgba, is_blue, channel_idx=2, glass_opacity=glass_opacity)


def extract_connected_components(mask: np.ndarray, min_pixels: int = 50) -> List[np.ndarray]:
    """Extracts pixel coordinates for distinct connected components."""
    h, w = mask.shape
    labeled = np.zeros((h, w), dtype=bool)
    components = []

    for y in range(h):
        for x in range(w):
            if mask[y, x] and not labeled[y, x]:
                labeled[y, x] = True
                q = deque([(y, x)])
                pts = []
                while q:
                    cy, cx = q.popleft()
                    pts.append((cx, cy))
                    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not labeled[ny, nx]:
                            labeled[ny, nx] = True
                            q.append((ny, nx))
                if len(pts) >= min_pixels:
                    components.append(np.array(pts))

    # Sort largest component first
    components.sort(key=lambda c: len(c), reverse=True)
    return components


def extract_trapezoid_corners(pts: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Given a cloud of points representing a perspective screen quadrilateral,
    extracts the 4 extremal corners: [Top-Left, Top-Right, Bottom-Right, Bottom-Left].
    """
    # Projections along diagonal directions
    tl_idx = np.argmin(pts[:, 0] + 1.2 * pts[:, 1])
    tr_idx = np.argmax(1.2 * pts[:, 0] - pts[:, 1])
    br_idx = np.argmax(pts[:, 0] + 1.2 * pts[:, 1])
    bl_idx = np.argmin(1.2 * pts[:, 0] - pts[:, 1])

    tl = pts[tl_idx].astype(np.float32)
    tr = pts[tr_idx].astype(np.float32)
    br = pts[br_idx].astype(np.float32)
    bl = pts[bl_idx].astype(np.float32)
    return tl, tr, br, bl


def compute_planar_homography(
    src_quad: np.ndarray,
    dst_quad: np.ndarray
) -> Tuple[np.ndarray, np.ndarray]:
    """Computes forward and inverse 3x3 homography matrices between two quadrilaterals."""
    a_matrix = []
    for i in range(4):
        sx, sy = src_quad[i]
        dx, dy = dst_quad[i]
        a_matrix.append([-sx, -sy, -1, 0, 0, 0, dx * sx, dx * sy, dx])
        a_matrix.append([0, 0, 0, -sx, -sy, -1, dy * sx, dy * sy, dy])
    a_arr = np.array(a_matrix, dtype=np.float64)
    _, _, vt = np.linalg.svd(a_arr)
    h_mat = vt[-1].reshape((3, 3))
    h_inv = np.linalg.inv(h_mat)
    return h_mat, h_inv


def render_terminal_scrolling_text(
    w: int,
    h: int,
    t: float,
    duration: float,
    lines: Optional[List[str]] = None,
    header: Optional[str] = None,
    font_path: str = DEFAULT_FONT_PATH,
) -> Image.Image:
    """Renders small updating and scrolling monospace tactical telemetry text."""
    im = Image.new("RGBA", (w, h), (8, 20, 16, 255))
    draw = ImageDraw.Draw(im)

    try:
        font_h = max(9, min(14, h // 16))
        font = ImageFont.truetype(font_path, font_h)
        font_hdr = ImageFont.truetype(font_path, font_h + 1)
    except Exception:
        font = font_hdr = ImageFont.load_default()
        font_h = 10

    # Header bar
    hdr_txt = header or "SYS_KERNEL v4.2 [ONLINE]"
    draw.rectangle([0, 0, w, font_h + 6], fill=(12, 38, 24, 255))
    draw.line([(0, font_h + 6), (w, font_h + 6)], fill=(40, 180, 100, 200), width=1)
    draw.text((6, 2), hdr_txt, font=font_hdr, fill=(120, 255, 180, 255))

    default_pool = [
        "SYS_BOOT::KERNEL_INIT ... OK",
        "QUANTUM BUS CLOCK: 4.80 THz // SYNC",
        "RADAR SWEEP: 042.8° FL -14.2°",
        "TARGET DETECTED: SECTOR 7",
        "RANGE: 3,420m ALT: +640m",
        "CARRIER LOCK: 142.65 MHz [ACQUIRED]",
        "DEFENSE MATRIX: ONLINE [100%]",
        "ALERT: UNIDENTIFIED VESSEL SIGNATURE",
        "IFF INTERROGATION: NEGATIVE // HOSTILE",
        "FIRE CONTROL: TRACKING LOCK ENGAGED",
        "COUNTERMEASURES: DISPENSER ARMED",
        "REACTOR CORE #1: 4.2e8 K // NOMINAL",
        "RCS MONOPROPELLANT: 184 BAR // PASS",
        "TELEMETRY STREAM: 4096-BIT QUANTUM LATTICE",
        "STATUS: COMBAT STATIONS READY",
    ]
    raw_lines = lines if (lines and len(lines) > 0) else default_pool

    # Scrolling calculation
    line_step = font_h + 3
    y_start = font_h + 9
    visible_count = max(2, (h - y_start) // line_step)
    total_l = len(raw_lines)

    # Scroll offset based on time t (advances line every ~0.65s)
    lines_scrolled = int(t * 1.6)
    start_idx = lines_scrolled % max(1, total_l)

    for i in range(visible_count):
        idx = (start_idx + i) % total_l
        raw_item = raw_lines[idx]
        if isinstance(raw_item, (tuple, list)) and len(raw_item) == 2:
            txt, col = str(raw_item[0]), raw_item[1]
        else:
            txt = str(raw_item)
            is_warn = any(k in txt for k in ("ALERT", "WARN", "HOSTILE", "LOCK", "CRITICAL"))
            col = (255, 210, 50, 255) if is_warn else (80, 250, 150, 230)
        draw.text((6, y_start + i * line_step), txt, font=font, fill=col)

    # Subtle CRT scanlines
    arr = np.array(im)
    arr[0::2, :, :3] = (arr[0::2, :, :3].astype(np.float32) * 0.82).astype(np.uint8)
    return Image.fromarray(arr)


def render_terminal_main_text(
    w: int,
    h: int,
    t: float,
    duration: float,
    lines: Optional[List[Any]] = None,
    header: Optional[str] = None,
    font_path: str = DEFAULT_FONT_PATH,
) -> Image.Image:
    """
    Renders prominent, crisp main display information on 0x00FFFF (Cyan) screens
    (e.g. 'WARNING: SHIP DETECTED'). Never scrolls away key info or renders visualizers.
    """
    raw_items = lines if (lines and len(lines) > 0) else [
        "SYSTEM READY",
        "AWAITING DIRECTIVE",
    ]

    # Normalize lines to strings & detect alert/warning mood
    str_lines: List[str] = []
    for item in raw_items:
        if isinstance(item, (tuple, list)) and len(item) >= 1:
            str_lines.append(str(item[0]))
        else:
            str_lines.append(str(item))

    all_text_upper = " ".join(str_lines + ([header] if header else [])).upper()
    is_alert = any(k in all_text_upper for k in ("WARN", "ALERT", "DANGER", "HOSTILE", "CRITICAL", "BREACH", "DETECTED", "LOCK"))

    # Subtle animated pulse (0.0 .. 1.0)
    pulse = 0.5 + 0.5 * math.sin(t * (7.5 if is_alert else 2.5))

    bg_col = (18, 10, 14, 255) if is_alert else (6, 18, 26, 255)
    border_col = (
        (int(210 + 45 * pulse), int(60 + 30 * pulse), 45, 255)
        if is_alert
        else (40, int(190 + 50 * pulse), 255, 255)
    )
    im = Image.new("RGBA", (w, h), bg_col)
    draw = ImageDraw.Draw(im)

    # Outer tactical frame
    pad = max(3, min(8, min(w, h) // 24))
    draw.rectangle([pad, pad, w - 1 - pad, h - 1 - pad], outline=border_col, width=max(1, pad // 3))

    # Optional header banner (auto-sized to strictly fit inside box width)
    inner_x_pad = pad + max(8, w // 28)
    y_cursor = pad + 4
    if header:
        hdr_str = str(header)
        hdr_avail_w = max(24, w - 2 * inner_x_pad)
        hdr_max_sz = max(10, min(20, h // 11))
        hdr_font = ImageFont.load_default()
        hdr_font_sz = 9
        for fsz in range(hdr_max_sz, 7, -1):
            try:
                cand_font = ImageFont.truetype(font_path, fsz)
            except Exception:
                cand_font = ImageFont.load_default()
            bbox = draw.textbbox((0, 0), hdr_str, font=cand_font)
            if (bbox[2] - bbox[0]) <= hdr_avail_w:
                hdr_font = cand_font
                hdr_font_sz = fsz
                break
        else:
            try:
                hdr_font = ImageFont.truetype(font_path, 8)
                hdr_font_sz = 8
            except Exception:
                pass
            # Truncate cleanly if still wider than box at minimum font size
            while len(hdr_str) > 3:
                bbox = draw.textbbox((0, 0), hdr_str + "..", font=hdr_font)
                if (bbox[2] - bbox[0]) <= hdr_avail_w:
                    hdr_str = hdr_str + ".."
                    break
                hdr_str = hdr_str[:-1]

        bbox = draw.textbbox((0, 0), hdr_str, font=hdr_font)
        hdr_tw = bbox[2] - bbox[0]
        hdr_th = bbox[3] - bbox[1]
        hdr_bar_h = max(hdr_font_sz + 8, hdr_th + 8)
        hdr_fill = (90, 22, 22, 255) if is_alert else (10, 48, 68, 255)
        draw.rectangle([pad + 2, pad + 2, w - 2 - pad, pad + 2 + hdr_bar_h], fill=hdr_fill)
        draw.line([(pad + 2, pad + 2 + hdr_bar_h), (w - 2 - pad, pad + 2 + hdr_bar_h)], fill=border_col, width=1)
        hdr_txt_col = (255, 215, 90, 255) if is_alert else (140, 245, 255, 255)
        hdr_x = inner_x_pad + max(0, (hdr_avail_w - hdr_tw) // 2)
        hdr_y = pad + 2 + max(1, (hdr_bar_h - hdr_th) // 2 - bbox[1])
        draw.text((hdr_x, hdr_y), hdr_str, font=hdr_font, fill=hdr_txt_col)
        y_cursor = pad + 2 + hdr_bar_h + 6

    # Wrap lines to fit width and choose largest readable font size
    avail_w = max(32, w - 2 * inner_x_pad)
    avail_h = max(24, h - y_cursor - pad - 10)

    def _wrap_lines(font_obj, raw_l):
        wrapped = []
        for ln in raw_l:
            words = ln.split()
            if not words:
                wrapped.append("")
                continue
            cur = words[0]
            for wd in words[1:]:
                cand = cur + " " + wd
                bbox = draw.textbbox((0, 0), cand, font=font_obj)
                if (bbox[2] - bbox[0]) <= avail_w:
                    cur = cand
                else:
                    wrapped.append(cur)
                    cur = wd
            wrapped.append(cur)
        return wrapped

    best_font = ImageFont.load_default()
    best_font_sz = 10
    best_wrapped = str_lines
    max_try = max(12, min(36, avail_h // max(1, len(str_lines))))

    for fsz in range(max_try, 8, -2):
        try:
            f_obj = ImageFont.truetype(font_path, fsz)
        except Exception:
            f_obj = ImageFont.load_default()
        wrapped = _wrap_lines(f_obj, str_lines)
        line_step = int(fsz * 1.32)
        total_h = len(wrapped) * line_step
        max_w = max(((b := draw.textbbox((0, 0), wl, font=f_obj))[2] - b[0] for wl in wrapped), default=0)
        if total_h <= avail_h and max_w <= avail_w:
            best_font = f_obj
            best_font_sz = fsz
            best_wrapped = wrapped
            break
    else:
        try:
            best_font = ImageFont.truetype(font_path, 9)
            best_font_sz = 9
            best_wrapped = _wrap_lines(best_font, str_lines)
        except Exception:
            pass

    line_step = int(best_font_sz * 1.32)
    block_h = len(best_wrapped) * line_step
    start_y = y_cursor + max(0, (avail_h - block_h) // 2)

    for idx, wl in enumerate(best_wrapped):
        cy = start_y + idx * line_step
        if cy + best_font_sz > h - pad:
            break
        u_wl = wl.upper()
        line_is_warn = any(k in u_wl for k in ("WARN", "ALERT", "DANGER", "HOSTILE", "CRITICAL", "BREACH", "DETECTED"))
        if line_is_warn:
            col = (255, int(185 + 65 * pulse), 55, 255)
        else:
            col = (160, 250, 255, 255)
        bbox = draw.textbbox((0, 0), wl, font=best_font)
        tw = bbox[2] - bbox[0]
        cx = inner_x_pad + max(0, (avail_w - tw) // 2)
        # Subtle glow shadow for legibility
        draw.text((cx + 1, cy + 1), wl, font=best_font, fill=(0, 0, 0, 180))
        draw.text((cx, cy), wl, font=best_font, fill=col)

    # Blinking status indicator dot in bottom-right corner
    if int(t * 2.5) % 2 == 0:
        dot_r = max(2, pad // 2)
        draw.ellipse(
            [w - pad - 6 - dot_r, h - pad - 6 - dot_r, w - pad - 6 + dot_r, h - pad - 6 + dot_r],
            fill=border_col,
        )

    # Subtle CRT scanlines
    arr = np.array(im)
    arr[0::2, :, :3] = (arr[0::2, :, :3].astype(np.float32) * 0.86).astype(np.uint8)
    return Image.fromarray(arr)


def render_terminal_spectrum(
    w: int,
    h: int,
    t: float,
    duration: float,
    audio_samples: Optional[np.ndarray] = None,
    sr: int = 22050,
) -> Image.Image:
    """Renders real-time segmented logarithmic audio FFT frequency spectrum analyzer."""
    im = Image.new("RGBA", (w, h), (4, 14, 18, 255))
    draw = ImageDraw.Draw(im)

    # Gridlines
    for frac in (0.25, 0.5, 0.75):
        gy = int(h * frac)
        draw.line([(0, gy), (w, gy)], fill=(0, 70, 70, 75), width=1)

    n_bars = max(16, min(48, w // 8))
    step = w / float(n_bars)
    bar_w = max(2, int(step * 0.75))

    amps = []
    if audio_samples is not None and len(audio_samples) > 2048:
        # Real audio FFT around time t
        center_samp = int(t * sr)
        n_fft = 2048
        s0 = max(0, center_samp - n_fft // 2)
        s1 = min(len(audio_samples), s0 + n_fft)
        chunk = audio_samples[s0:s1]
        if len(chunk) < n_fft:
            chunk = np.pad(chunk, (0, n_fft - len(chunk)))
        fft_vals = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
        freqs = np.fft.rfftfreq(len(chunk), 1.0 / float(sr))
        f_edges = np.geomspace(40.0, min(14000.0, sr * 0.48), n_bars + 1)
        for b in range(n_bars):
            m = (freqs >= f_edges[b]) & (freqs < f_edges[b + 1])
            if np.any(m):
                val = float(np.mean(fft_vals[m]))
            else:
                # Narrow low-frequency log bands can fall between discrete FFT bins; interpolate.
                f_center = math.sqrt(f_edges[b] * f_edges[b + 1])
                val = float(np.interp(f_center, freqs, fft_vals))
            norm_val = min(1.0, math.log10(1.0 + val * 12.0) / 2.2)
            amps.append(norm_val)
    else:
        # Procedural music-synchronized spectrum
        for b in range(n_bars):
            bass = max(0.0, 1.0 - (b / float(n_bars)) * 1.6) * (math.sin(t * 12.0) * 0.45 + 0.55)
            mid = math.sin(t * 8.0 + b * 0.5) * 0.4 + 0.5
            val = min(1.0, max(0.08, bass * 0.7 + mid * 0.5))
            amps.append(val)

    # Render segmented bars
    seg_h = 3
    for b, amp in enumerate(amps):
        bar_h = int(amp * (h - 10))
        bx = int(b * step + 1)
        by1 = h - 4
        by0 = by1 - bar_h

        for sy in range(by1, by0, -seg_h):
            col = (255, 65, 60, 240) if sy < h * 0.28 else ((255, 205, 40, 240) if sy < h * 0.58 else (40, 255, 175, 240))
            draw.rectangle([bx, sy - seg_h + 1, bx + bar_w, sy], fill=col)

        # Peak hold cap
        draw.rectangle([bx, by0 - 2, bx + bar_w, by0], fill=(255, 255, 255, 255))

    return im


def render_terminal_waveform(
    w: int,
    h: int,
    t: float,
    duration: float,
    audio_samples: Optional[np.ndarray] = None,
    sr: int = 22050,
) -> Image.Image:
    """Renders real-time scrolling audio waveform oscilloscope with phosphor trace."""
    im = Image.new("RGBA", (w, h), (4, 12, 16, 255))
    draw = ImageDraw.Draw(im)

    mid_y = h // 2
    draw.line([(0, mid_y), (w, mid_y)], fill=(0, 90, 90, 80), width=1)
    draw.line([(w // 2, 0), (w // 2, h)], fill=(0, 180, 180, 90), width=1)

    pts = []
    if audio_samples is not None and len(audio_samples) > 512:
        # Real scrolling waveform
        center_samp = int(t * sr)
        window_samps = int(0.08 * sr) # 80ms window across screen
        step_samp = max(1, window_samps // w)
        s_start = center_samp - window_samps // 2
        for x in range(w):
            idx = s_start + x * step_samp
            s_val = audio_samples[idx] if (0 <= idx < len(audio_samples)) else 0.0
            y = int(mid_y - s_val * (h * 0.45))
            pts.append((x, max(1, min(h - 2, y))))
    else:
        # Procedural oscillating harmonic wave
        for x in range(w):
            phase = (x - w // 2) * 0.09 + t * 14.0
            s_val = math.sin(phase) * 0.65 + math.sin(phase * 2.1) * 0.25 + math.sin(phase * 4.3) * 0.1
            y = int(mid_y + s_val * (h * 0.40))
            pts.append((x, max(1, min(h - 2, y))))

    if len(pts) > 1:
        draw.line(pts, fill=(50, 255, 205, 255), width=2)

    return im


def render_terminal_musical_score(
    w: int,
    h: int,
    t: float,
    duration: float,
    midi_notes: Optional[List[Any]] = None,
) -> Image.Image:
    """Renders real-time scrolling 5-line musical stave with treble clef and MIDI notes."""
    im = Image.new("RGBA", (w, h), (6, 16, 12, 255))
    draw = ImageDraw.Draw(im)

    mid_y = h // 2
    sp = max(3, min(8, h // 8))
    lines_y = [mid_y - 2 * sp, mid_y - sp, mid_y, mid_y + sp, mid_y + 2 * sp]

    # Stave 5 lines
    for ly in lines_y:
        draw.line([(0, ly), (w, ly)], fill=(70, 190, 130, 160), width=1)

    # Treble Clef Box on left
    clef_w = max(20, min(32, w // 8))
    draw.rectangle([0, 0, clef_w, h], fill=(8, 24, 18, 255))
    draw.line([(clef_w, 0), (clef_w, h)], fill=(60, 180, 120, 200), width=1)
    try:
        font_clef = ImageFont.truetype(DEFAULT_FONT_PATH, max(12, int(sp * 3.2)))
        draw.text((4, mid_y - sp * 2), "𝄞", font=font_clef, fill=(110, 255, 180, 255))
    except Exception:
        draw.text((4, mid_y - 6), "G", fill=(110, 255, 180, 255))

    # Playhead cursor
    ph_x = clef_w + int((w - clef_w) * 0.32)
    draw.line([(ph_x, 4), (ph_x, h - 4)], fill=(255, 215, 50, 220), width=1)

    # Scrolling notes
    pps = 45.0
    notes_list = midi_notes if (midi_notes and len(midi_notes) > 0) else [
        (60, 0.4, 0.4, 90), (64, 0.8, 0.4, 95), (67, 1.2, 0.5, 100),
        (71, 1.8, 0.4, 90), (69, 2.3, 0.4, 85), (67, 2.8, 0.5, 95),
        (65, 3.4, 0.4, 90), (64, 3.9, 0.4, 95), (62, 4.4, 0.6, 90),
        (60, 5.2, 0.8, 100),
    ]

    for n in notes_list:
        if isinstance(n, (tuple, list)) and len(n) >= 5:
            # Standard slice_midi_notes_for_segment format: (rel_start, rel_end, lane, velocity, midi_note, channel)
            nt = float(n[0])
            pitch = int(n[4])
        elif isinstance(n, (tuple, list)) and len(n) > 1:
            pitch = int(n[0])
            nt = float(n[1])
        else:
            pitch, nt = 60, 0.0
        # Diatonic mapping relative to center line B4 (pitch 71)
        semitone_diff = pitch - 71
        step_diff = int(round(semitone_diff * 0.58))
        ny = mid_y - step_diff * (sp // 2)

        nx = int(ph_x + (nt - t) * pps)
        if clef_w <= nx <= w + 10:
            is_active = abs(nx - ph_x) < 5
            head_col = (255, 255, 255, 255) if is_active else (70, 250, 160, 240)
            draw.ellipse([nx - 4, ny - 3, nx + 4, ny + 3], fill=head_col)
            draw.line([(nx + 4, ny), (nx + 4, ny - 14)], fill=head_col, width=1)

    return im


def _sample_audio_energy(
    t: float,
    audio_samples: Optional[np.ndarray] = None,
    sr: int = 22050,
) -> float:
    """Returns normalized [0.0, 1.0] RMS audio energy around time t."""
    if audio_samples is not None and len(audio_samples) > 512:
        center = int(t * sr)
        half_win = max(256, sr // 30)
        s0 = max(0, center - half_win)
        s1 = min(len(audio_samples), center + half_win)
        if s1 > s0:
            rms = float(np.sqrt(np.mean(np.square(audio_samples[s0:s1]))))
            return min(1.0, rms * 3.2)
    return 0.45 + 0.35 * math.sin(t * 3.1)


def render_hud_overlay(
    w: int,
    h: int,
    t: float,
    duration: float,
    audio_samples: Optional[np.ndarray] = None,
    sr: int = 22050,
    style: str = "cockpit",
    title: Optional[str] = None,
    lines: Optional[List[str]] = None,
) -> Image.Image:
    """
    Renders a transparent holographic cockpit / tactical HUD overlay for 0x0000FF
    blue-masked windows. The background remains transparent so the 3D scene or
    backdrop behind the window shows through cleanly.
    """
    im_fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im_fg)

    cyan = (75, 240, 255, 225)
    cyan_mid = (55, 210, 240, 155)
    cyan_dim = (40, 175, 215, 90)
    amber = (255, 190, 55, 225)
    amber_dim = (235, 160, 45, 140)

    energy = _sample_audio_energy(t, audio_samples, sr)
    cx = w * 0.5
    cy = h * 0.46
    min_dim = float(min(w, h))
    lw = max(1, int(round(min_dim / 180.0)))
    lw_bold = max(2, int(round(min_dim / 110.0)))

    try:
        f_sm = ImageFont.truetype(DEFAULT_FONT_PATH, max(7, int(min_dim * 0.036)))
        f_xs = ImageFont.truetype(DEFAULT_FONT_PATH, max(6, int(min_dim * 0.028)))
    except Exception:
        f_sm = ImageFont.load_default()
        f_xs = f_sm

    # 1. Top Heading / Compass Tape
    bar_y = int(h * 0.09)
    bar_x0 = int(w * 0.24)
    bar_x1 = int(w * 0.76)
    draw.line([(bar_x0, bar_y), (bar_x1, bar_y)], fill=amber_dim, width=lw)
    hdg_deg = (t * 8.0) % 360.0
    tick_span = bar_x1 - bar_x0
    for i in range(-8, 9):
        tx = int(cx + i * (tick_span / 16.0) - ((t * 14.0) % (tick_span / 16.0)))
        if bar_x0 <= tx <= bar_x1:
            th = int(min_dim * (0.026 if i % 4 == 0 else 0.014))
            draw.line([(tx, bar_y - th), (tx, bar_y)], fill=amber if i % 4 == 0 else cyan_mid, width=lw)
    # Center heading chevron & readout
    draw.polygon(
        [(cx, bar_y + 2), (cx - 4, bar_y + 7), (cx + 4, bar_y + 7)],
        fill=amber,
    )
    hdg_txt = f"{int(hdg_deg):03d}"
    draw.text((int(cx - 10), int(bar_y + 9)), hdg_txt, fill=amber, font=f_xs)
    if title:
        draw.text((int(cx - len(title) * 3), int(h * 0.025)), str(title)[:24], fill=cyan, font=f_xs)

    # 2. Side Telemetry Columns (left & right)
    left_lines = (lines[:4] if lines else [
        f"VEL {1200 + int(energy * 140):04d}",
        f"ALT {5000 + int(math.sin(t * 0.7) * 180):04d}",
        "TRK LOCKED",
        f"SYS {int(92 + energy * 7):02d}%",
    ])
    right_lines = (lines[4:8] if (lines and len(lines) > 4) else [
        "ORBITAL SYNC",
        f"VEC {math.degrees(math.sin(t * 0.5)) % 360:05.1f}",
        "NAV ONLINE",
        "SHIELD OK",
    ])
    for idx, txt in enumerate(left_lines):
        ty = int(h * 0.14 + idx * max(9, int(min_dim * 0.055)))
        draw.text((int(w * 0.04), ty), str(txt)[:18], fill=cyan_mid, font=f_xs)
    for idx, txt in enumerate(right_lines):
        ty = int(h * 0.14 + idx * max(9, int(min_dim * 0.055)))
        draw.text((int(w * 0.76), ty), str(txt)[:18], fill=cyan_mid if idx % 2 == 0 else amber_dim, font=f_xs)

    # 3. Central Orbital / Attitude Reticle
    r_outer = min_dim * 0.29
    r_inner = min_dim * 0.21
    # Left & Right curved attitude brackets
    box_out = [cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer]
    draw.arc(box_out, start=132, end=228, fill=amber, width=lw_bold)
    draw.arc(box_out, start=312, end=48, fill=amber, width=lw_bold)
    box_in = [cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner]
    draw.arc(box_in, start=142, end=218, fill=cyan, width=lw)
    draw.arc(box_in, start=322, end=38, fill=cyan, width=lw)
    draw.arc(box_in, start=235, end=305, fill=cyan_dim, width=lw)

    # Radial degree ticks along outer arcs
    for deg in range(-40, 45, 10):
        for side in (0.0, 180.0):
            ang = math.radians(deg + side)
            t_in = r_outer * 0.92
            t_out = r_outer * (1.06 if deg % 20 == 0 else 1.01)
            x0, y0 = cx + math.cos(ang) * t_in, cy + math.sin(ang) * t_in
            x1, y1 = cx + math.cos(ang) * t_out, cy + math.sin(ang) * t_out
            draw.line([(x0, y0), (x1, y1)], fill=amber_dim if deg % 20 == 0 else cyan_dim, width=lw)

    # Tilted orbital ellipses (animated precession)
    tilt1 = -0.35 + 0.08 * math.sin(t * 0.6)
    tilt2 = 0.42 + 0.06 * math.cos(t * 0.5)
    for tilt, rx, ry, col in (
        (tilt1, r_outer * 0.88, r_outer * 0.34, cyan),
        (tilt2, r_outer * 0.72, r_outer * 0.26, cyan_mid),
    ):
        pts = []
        cos_t, sin_t = math.cos(tilt), math.sin(tilt)
        for step in range(49):
            a = (step / 48.0) * math.tau
            ex, ey = math.cos(a) * rx, math.sin(a) * ry
            px = cx + ex * cos_t - ey * sin_t
            py = cy + ex * sin_t + ey * cos_t
            pts.append((px, py))
        draw.line(pts, fill=col, width=lw)

    # Diagonal vector line & moving orbital target dot
    vec_ang = math.radians(-38.0 + 6.0 * math.sin(t * 0.8))
    vx0, vy0 = cx - math.cos(vec_ang) * r_outer * 0.82, cy - math.sin(vec_ang) * r_outer * 0.82
    vx1, vy1 = cx + math.cos(vec_ang) * r_outer * 0.82, cy + math.sin(vec_ang) * r_outer * 0.82
    draw.line([(vx0, vy0), (vx1, vy1)], fill=amber_dim, width=lw)

    orb_a = t * 1.4
    ox_l, oy_l = math.cos(orb_a) * r_outer * 0.88, math.sin(orb_a) * r_outer * 0.34
    dot_x = cx + ox_l * math.cos(tilt1) - oy_l * math.sin(tilt1)
    dot_y = cy + ox_l * math.sin(tilt1) + oy_l * math.cos(tilt1)
    dot_r = max(2, int(min_dim * 0.015))
    draw.ellipse([dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r], fill=amber)

    # Center crosshair
    ch_g = min_dim * 0.025
    ch_l = min_dim * 0.065
    draw.line([(cx - ch_l, cy), (cx - ch_g, cy)], fill=cyan, width=lw)
    draw.line([(cx + ch_g, cy), (cx + ch_l, cy)], fill=cyan, width=lw)
    draw.line([(cx, cy - ch_l), (cx, cy - ch_g)], fill=cyan, width=lw)
    draw.line([(cx, cy + ch_g), (cx, cy + ch_l)], fill=cyan, width=lw)
    draw.ellipse([cx - ch_g * 0.4, cy - ch_g * 0.4, cx + ch_g * 0.4, cy + ch_g * 0.4], outline=amber, width=lw)

    # 4. Bottom 3-Gauge Cluster (Speed Dial, Attitude Sphere, Shield Emblem)
    g_y = h * 0.80
    g_r = min_dim * 0.095
    # 4a. Left Gauge: Speed / Thrust Dial
    g1_x = w * 0.25
    draw.arc([g1_x - g_r, g_y - g_r, g1_x + g_r, g_y + g_r], start=135, end=45, fill=cyan, width=lw_bold)
    draw.arc([g1_x - g_r * 0.72, g_y - g_r * 0.72, g1_x + g_r * 0.72, g_y + g_r * 0.72], start=150, end=30, fill=amber_dim, width=lw)
    needle_ang = math.radians(135.0 + 270.0 * (0.25 + 0.65 * energy))
    draw.line(
        [(g1_x, g_y), (g1_x + math.cos(needle_ang) * g_r * 0.82, g_y + math.sin(needle_ang) * g_r * 0.82)],
        fill=amber,
        width=lw_bold,
    )
    draw.text((int(g1_x - g_r * 0.7), int(g_y + g_r * 0.85)), f"{int(420 + energy * 380)} M/S", fill=cyan_mid, font=f_xs)

    # 4b. Center Gauge: Artificial Horizon / Attitude Sphere
    g2_x = cx
    draw.ellipse([g2_x - g_r, g_y - g_r, g2_x + g_r, g_y + g_r], outline=cyan, width=lw_bold)
    draw.arc([g2_x - g_r * 0.85, g_y - g_r * 0.85, g2_x + g_r * 0.85, g_y + g_r * 0.85], start=180, end=360, fill=cyan_mid, width=lw)
    draw.arc([g2_x - g_r * 0.85, g_y - g_r * 0.85, g2_x + g_r * 0.85, g_y + g_r * 0.85], start=0, end=180, fill=amber_dim, width=lw)
    roll = 0.22 * math.sin(t * 1.1)
    hr_dx = math.cos(roll) * g_r * 0.88
    hr_dy = math.sin(roll) * g_r * 0.88
    draw.line([(g2_x - hr_dx, g_y - hr_dy), (g2_x + hr_dx, g_y + hr_dy)], fill=amber, width=lw_bold)
    for p_off in (-0.42, 0.42):
        px_c = g2_x - math.sin(roll) * g_r * p_off
        py_c = g_y + math.cos(roll) * g_r * p_off
        draw.line([(px_c - hr_dx * 0.4, py_c - hr_dy * 0.4), (px_c + hr_dx * 0.4, py_c + hr_dy * 0.4)], fill=cyan_mid, width=lw)

    # 4c. Right Gauge: Shield / Hull Hex Emblem
    g3_x = w * 0.75
    draw.ellipse([g3_x - g_r, g_y - g_r, g3_x + g_r, g_y + g_r], outline=cyan_dim, width=lw)
    shield_pts = [
        (g3_x, g_y - g_r * 0.68),
        (g3_x + g_r * 0.56, g_y - g_r * 0.32),
        (g3_x + g_r * 0.46, g_y + g_r * 0.34),
        (g3_x, g_y + g_r * 0.70),
        (g3_x - g_r * 0.46, g_y + g_r * 0.34),
        (g3_x - g_r * 0.56, g_y - g_r * 0.32),
    ]
    draw.polygon(shield_pts, outline=cyan, width=lw_bold)
    draw.line([(g3_x, g_y - g_r * 0.45), (g3_x, g_y + g_r * 0.45)], fill=amber_dim, width=lw)
    draw.line([(g3_x - g_r * 0.32, g_y), (g3_x + g_r * 0.32, g_y)], fill=amber_dim, width=lw)

    # Soft holographic phosphor bloom behind crisp HUD lines
    im_glow = im_fg.filter(ImageFilter.GaussianBlur(radius=1.3))
    arr_glow = np.array(im_glow, dtype=np.float32)
    arr_glow[:, :, 3] *= 0.65
    im_glow = Image.fromarray(np.clip(arr_glow, 0, 255).astype(np.uint8), mode="RGBA")
    return Image.alpha_composite(im_glow, im_fg)


def find_perspective_coeffs(pb, pa):
    """
    Computes 8 perspective transform coefficients mapping target quad pa in destination image
    to rectangular coordinates pb in source image for PIL Image.PERSPECTIVE transform.
    """
    matrix = []
    for p1, p2 in zip(pa, pb):
        matrix.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0]*p1[0], -p2[0]*p1[1]])
        matrix.append([0, 0, 0, p1[0], p1[1], 1, -p2[1]*p1[0], -p2[1]*p1[1]])
    A = np.matrix(matrix, dtype=float)
    B = np.array(pb).reshape(8)
    res = np.dot(np.linalg.inv(A.T * A) * A.T, B)
    return np.array(res).reshape(8)


def _load_audio_segment_mono(
    audio_path: str,
    start_time: float,
    duration: float,
    target_sr: int = 22050,
) -> Tuple[Optional[np.ndarray], int]:
    """
    Loads the exact mono float32 audio slice [start_time, start_time + duration]
    from the track being played (fast wave seek for PCM WAV, FFmpeg seek otherwise).
    """
    if not audio_path or not os.path.exists(audio_path):
        return None, target_sr

    start_s = max(0.0, float(start_time))
    read_dur = max(0.5, float(duration) + 0.5)

    if audio_path.lower().endswith(".wav"):
        try:
            import wave
            with wave.open(audio_path, "rb") as wf:
                sr = wf.getframerate()
                nch = wf.getnchannels()
                sw = wf.getsampwidth()
                if sw == 2:
                    n_total = wf.getnframes()
                    start_frame = min(n_total, int(round(start_s * sr)))
                    wf.setpos(start_frame)
                    n_read = min(n_total - start_frame, int(math.ceil(read_dur * sr)))
                    if n_read > 0:
                        raw = wf.readframes(n_read)
                        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                        if nch >= 2:
                            ch_l = arr[0::nch]
                            ch_r = arr[1::nch]
                            m_len = min(len(ch_l), len(ch_r))
                            return 0.5 * (ch_l[:m_len] + ch_r[:m_len]), sr
                        return arr, sr
        except Exception:
            pass

    try:
        import subprocess
        cmd = [
            "ffmpeg", "-nostdin", "-loglevel", "error",
            "-ss", f"{start_s:.3f}",
            "-t", f"{read_dur:.3f}",
            "-i", os.path.abspath(audio_path),
            "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "1", "-ar", str(target_sr),
            "pipe:1",
        ]
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if res.returncode == 0 and len(res.stdout) >= 4:
            return np.frombuffer(res.stdout, dtype=np.float32), target_sr
    except Exception:
        pass

    return None, target_sr


def extract_video_sequence_frames(
    video_path: Optional[str],
    out_dir: str,
    w: int,
    h: int,
    total_frames: int,
    fps: int,
    video_start: float = 0.0,
    prefix: str = "vf_",
    quality: int = 4,
) -> List[str]:
    """
    Extracts and center-crops frames from an external video file into out_dir.
    Never loops: slows down or speeds up playback via setpts so the clip fills
    the exact segment duration from start to finish.
    Returns sorted list of extracted frame paths (or [] if unavailable).
    """
    if not video_path:
        return []
    resolved = os.path.abspath(os.path.expanduser(str(video_path)))
    if not os.path.exists(resolved) or not os.path.isfile(resolved):
        return []

    import shutil
    import subprocess

    os.makedirs(out_dir, exist_ok=True)
    # Remove any stale frames from prior runs in this directory
    for fn in os.listdir(out_dir):
        if fn.startswith(prefix) and fn.endswith(".jpg"):
            try:
                os.remove(os.path.join(out_dir, fn))
            except OSError:
                pass

    # Ensure even dimensions for FFmpeg scaling
    sw = max(16, (int(w) // 2) * 2)
    sh = max(16, (int(h) // 2) * 2)
    n_frames = max(1, int(total_frames))
    target_dur = max(0.1, float(n_frames) / float(max(1, fps)))
    start_s = max(0.0, float(video_start or 0.0))

    # Probe source video duration to compute exact time-stretch factor (no looping)
    src_dur = None
    for probe_args in (
        ["-show_entries", "format=duration"],
        ["-select_streams", "v:0", "-show_entries", "stream=duration"],
    ):
        try:
            pr = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    *probe_args,
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    resolved,
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            if pr.returncode == 0 and pr.stdout.strip():
                for line in pr.stdout.strip().splitlines():
                    try:
                        val = float(line.strip())
                        if val > 0.05:
                            src_dur = val
                            break
                    except ValueError:
                        continue
            if src_dur is not None:
                break
        except Exception:
            pass

    pts_filter = ""
    if src_dur is not None:
        if start_s >= src_dur - 0.1:
            start_s = 0.0
        avail_dur = max(0.1, src_dur - start_s)
        pts_scale = target_dur / avail_dur
        pts_filter = f"setpts={pts_scale:.6f}*(PTS-STARTPTS),"

    vf = f"{pts_filter}fps={fps},scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh}"
    pattern = os.path.join(out_dir, f"{prefix}%04d.jpg")
    cmd = [
        "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
        "-ss", f"{start_s:.3f}",
        "-i", resolved,
        "-vf", vf,
        "-vframes", str(n_frames),
        "-q:v", str(max(2, min(31, int(quality)))),
        pattern,
    ]
    res = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if res.returncode != 0:
        return []

    frames = sorted(
        os.path.join(out_dir, fn)
        for fn in os.listdir(out_dir)
        if fn.startswith(prefix) and fn.endswith(".jpg")
    )

    # Hold final frame (never loop) if FFmpeg emitted slightly fewer frames due to rounding
    if frames and len(frames) < n_frames:
        last_frame = frames[-1]
        for idx in range(len(frames) + 1, n_frames + 1):
            pad_path = os.path.join(out_dir, f"{prefix}{idx:04d}.jpg")
            shutil.copy2(last_frame, pad_path)
            frames.append(pad_path)

    return frames


def _extract_video_monitor_frames(
    video_path: Optional[str],
    out_dir: str,
    w: int,
    h: int,
    total_frames: int,
    fps: int,
    video_start: float = 0.0,
) -> List[str]:
    """
    Extracts and center-crops frames from an external video file into out_dir
    for playback on a 0xFF00FF (Magenta) monitor mask (time-stretched, never loops).
    """
    return extract_video_sequence_frames(
        video_path=video_path,
        out_dir=out_dir,
        w=w,
        h=h,
        total_frames=total_frames,
        fps=fps,
        video_start=video_start,
        prefix="vf_",
        quality=4,
    )


def process_plate_sequence(
    input_path: str,
    output_dir: str,
    total_frames: int = 1,
    fps: int = 30,
    duration: float = 6.0,
    terminal_configs: Optional[Dict[Any, Dict[str, Any]]] = None,
    audio_path: Optional[str] = None,
    audio_start_time: float = 0.0,
    midi_notes: Optional[List[Any]] = None,
    video_path: Optional[str] = None,
    video_start: float = 0.0,
    glass_opacity: float = 0.05,
    screen_base_color: Tuple[int, int, int, int] = (12, 22, 26, 255),
    is_draft: bool = False,
) -> Dict[str, Any]:
    """
    Processes a masked artwork plate into an animated real-time terminal sequence:
      - 0xFF0000: Window cutout with transparency
      - 0xFFFF00: Illuminated flashing colored buttons
      - 0x00FF00: Animated terminal screens:
          * scrolling_text: updating and scrolling monospace tactical telemetry
          * spectrum: live segmented FFT frequency analyzer
          * waveform: scrolling audio waveform oscilloscope
          * musical_score: scrolling 5-line musical stave with notes
    """
    # Fast cache check: if all frames already exist in output_dir, return immediately
    first_frame = os.path.join(output_dir, "f_0001.png")
    last_frame = os.path.join(output_dir, f"f_{total_frames:04d}.png")
    if os.path.exists(first_frame) and os.path.exists(last_frame) and os.path.getsize(first_frame) > 100:
        all_exist = True
        for f in range(1, min(total_frames + 1, 10)): # Quick probe of initial frames
            fp = os.path.join(output_dir, f"f_{f:04d}.png")
            if not os.path.exists(fp) or os.path.getsize(fp) == 0:
                all_exist = False
                break
        if all_exist:
            im_probe = Image.open(first_frame)
            return {
                "is_sequence": (total_frames > 1),
                "plate_path": first_frame,
                "first_frame_path": first_frame,
                "frame_pattern": os.path.join(output_dir, "f_%04d.png"),
                "total_frames": total_frames,
                "width": im_probe.size[0],
                "height": im_probe.size[1],
                "terminals": [],
                "leds": [],
                "window_pixels": 1000,
            }

    im_raw = Image.open(input_path).convert("RGBA")
    img_w, img_h = im_raw.size

    # In draft mode, key & despill red/blue window cutouts at full resolution BEFORE
    # bilinear downscaling so 0xFF0000 / 0x0000FF never smear into adjacent foreground pixels.
    pre_keyed_red_pixels = None
    pre_keyed_blue_pixels = None
    pre_keyed_blue_mask = None
    if is_draft and max(img_w, img_h) > 640:
        arr_full = np.array(im_raw)
        full_masks = detect_color_masks(arr_full)
        full_red = full_masks["red"]
        full_blue = full_masks["blue"]
        pre_keyed_red_pixels = int(np.sum(full_red))
        pre_keyed_blue_pixels = int(np.sum(full_blue))
        if pre_keyed_red_pixels > 0:
            arr_full = apply_red_window_cutout(arr_full, full_red, glass_opacity=glass_opacity)
        if pre_keyed_blue_pixels > 0:
            arr_full = apply_blue_window_cutout(arr_full, full_blue, glass_opacity=glass_opacity)
        if pre_keyed_red_pixels > 0 or pre_keyed_blue_pixels > 0:
            im_raw = Image.fromarray(arr_full, mode="RGBA")
        scale_factor = 640.0 / float(max(img_w, img_h))
        new_w = int(img_w * scale_factor)
        new_h = int(img_h * scale_factor)
        im_raw = im_raw.resize((new_w, new_h), Image.Resampling.BILINEAR)
        if pre_keyed_blue_pixels > 0:
            pre_keyed_blue_mask = (
                np.array(
                    Image.fromarray((full_blue * 255).astype(np.uint8)).resize(
                        (new_w, new_h), Image.Resampling.NEAREST
                    )
                ) > 127
            )

    arr_raw = np.array(im_raw)
    img_h, img_w, _ = arr_raw.shape

    masks = detect_color_masks(arr_raw)
    is_red = masks["red"]
    is_green = masks["green"]
    is_cyan = masks["cyan"]
    is_magenta = masks["magenta"]
    is_yellow = masks["yellow"]
    is_blue = pre_keyed_blue_mask if pre_keyed_blue_mask is not None else masks["blue"]

    # 1. Base Plate & Red/Blue Window Cutout (with edge fringe removal & despill)
    base_rgba = np.copy(arr_raw)
    base_rgba[is_green | is_cyan | is_magenta] = screen_base_color
    if pre_keyed_red_pixels is None or np.any(is_red):
        base_rgba = apply_red_window_cutout(base_rgba, is_red, glass_opacity=glass_opacity)
    if pre_keyed_blue_pixels is None or np.any(is_blue):
        base_rgba = apply_blue_window_cutout(base_rgba, is_blue, glass_opacity=glass_opacity)
    if np.any(is_red) and np.any(is_blue):
        # Clear anti-aliased Red<->Blue boundary seam pixels (purple blends from JPEG/brush edges)
        r_dil = np.array(Image.fromarray((is_red * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
        b_dil = np.array(Image.fromarray((is_blue * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
        rb_seam = r_dil & b_dil & (~is_red) & (~is_blue) & (arr_raw[:, :, 1] < 60)
        if np.any(rb_seam):
            base_rgba[rb_seam, :3] = (14, 22, 30) if glass_opacity > 1e-4 else (0, 0, 0)
            base_rgba[rb_seam, 3] = int(round(glass_opacity * 255.0))

    red_count = pre_keyed_red_pixels if pre_keyed_red_pixels is not None else int(np.sum(is_red))
    blue_count = pre_keyed_blue_pixels if pre_keyed_blue_pixels is not None else int(np.sum(is_blue))
    window_pixel_count = red_count + blue_count

    im_base = Image.fromarray(base_rgba, mode="RGBA")

    # 2. Extract and illuminate Yellow buttons
    yellow_pts = np.where(is_yellow)
    led_coords = []
    button_palette = [
        ((255, 205, 40), (1.0, 0.82, 0.15)),   # Amber / Gold
        ((255, 55, 50), (1.0, 0.20, 0.18)),    # Ruby Alert Red
        ((40, 220, 255), (0.15, 0.86, 1.0)),   # Cyan Sensor
        ((50, 255, 120), (0.18, 1.0, 0.45)),   # Emerald Active
        ((255, 160, 30), (1.0, 0.63, 0.12)),   # Warm Orange
        ((210, 80, 255), (0.82, 0.30, 1.0)),   # Neon Violet
    ]
    if len(yellow_pts[0]) > 0:
        y_comps = extract_connected_components(is_yellow, min_pixels=4)
        button_overlay = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        btn_draw = ImageDraw.Draw(button_overlay)

        for b_idx, y_pts in enumerate(y_comps):
            c_x = float(np.mean(y_pts[:, 0]))
            c_y = float(np.mean(y_pts[:, 1]))
            min_x, min_y = int(np.min(y_pts[:, 0])), int(np.min(y_pts[:, 1]))
            max_x, max_y = int(np.max(y_pts[:, 0])), int(np.max(y_pts[:, 1]))
            w = max_x - min_x + 1
            h = max_y - min_y + 1

            rgb, norm_rgb = button_palette[b_idx % len(button_palette)]
            led_coords.append({
                "x": c_x,
                "y": c_y,
                "w": w,
                "h": h,
                "count": len(y_pts),
                "rgb": rgb,
                "norm_rgb": norm_rgb,
            })
            btn_draw.rectangle([min_x, min_y, max_x, max_y], fill=(rgb[0], rgb[1], rgb[2], 255))
            if w > 3 and h > 3:
                btn_draw.rectangle([min_x + 1, min_y + 1, max_x - 1, max_y - 1], fill=(255, 255, 255, 200))

        btn_glow = button_overlay.filter(ImageFilter.GaussianBlur(radius=1.5))
        arr_bglow = np.array(btn_glow, dtype=np.float32)
        arr_bglow[:, :, 3] *= 0.6
        btn_glow = Image.fromarray(np.clip(arr_bglow, 0, 255).astype(np.uint8))
        im_base = Image.alpha_composite(im_base, btn_glow)
        im_base = Image.alpha_composite(im_base, button_overlay)

    # 3. Extract Cyan (0x00FFFF main text), Magenta (0xFF00FF video monitor),
    #    Green (0x00FF00 visualizers/debug), and Blue (0x0000FF transparent HUD windows)
    cyan_comps = extract_connected_components(is_cyan, min_pixels=80)
    magenta_comps = extract_connected_components(is_magenta, min_pixels=80)
    green_comps = extract_connected_components(is_green, min_pixels=80)
    blue_comps = extract_connected_components(is_blue, min_pixels=80)
    terminal_meta = []
    screen_targets = []

    # Load exact audio slice [audio_start_time, audio_start_time + duration] for this segment
    audio_samples, target_sr = _load_audio_segment_mono(audio_path, audio_start_time, duration) if audio_path else (None, 22050)

    # 3a. Cyan screens (0x00FFFF): ALWAYS main information / alert text only
    for c_idx, pts in enumerate(cyan_comps):
        tl, tr, br, bl = extract_trapezoid_corners(pts)
        term_idx = len(terminal_meta)
        terminal_meta.append({
            "index": term_idx,
            "mask": "cyan",
            "pixel_count": len(pts),
            "corners": {
                "tl": tl.tolist(),
                "tr": tr.tolist(),
                "br": br.tolist(),
                "bl": bl.tolist(),
            },
        })

        w_screen = max(64, int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))))
        h_screen = max(48, int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))))

        cfg = {}
        if terminal_configs:
            for k in ("cyan", "message", "alert", "main"):
                if k in terminal_configs and isinstance(terminal_configs[k], dict):
                    cfg = terminal_configs[k]
                    break
            if not cfg and c_idx in terminal_configs:
                cfg = terminal_configs[c_idx]

        pb = [(0, 0), (w_screen, 0), (w_screen, h_screen), (0, h_screen)]
        pa = [tuple(tl), tuple(tr), tuple(br), tuple(bl)]
        coeffs = find_perspective_coeffs(pb, pa)

        screen_targets.append({
            "index": term_idx,
            "mask": "cyan",
            "mode": "main_text",
            "w": w_screen,
            "h": h_screen,
            "coeffs": coeffs,
            "header": cfg.get("header"),
            "lines": cfg.get("lines"),
        })

    # 3b. Green screens (0x00FF00): spectrum, waveform, musical_score, or scrolling debug
    # If cyan screens exist on this plate, 'main' went to cyan, so green starts at 'aux', 'status', ...
    has_cyan = len(cyan_comps) > 0
    green_key_mapping = {"aux": 0, "status": 1} if has_cyan else {"main": 0, "aux": 1, "status": 2}
    green_default_modes = (
        ["spectrum", "waveform", "musical_score", "scrolling_text"]
        if has_cyan
        else ["scrolling_text", "spectrum", "waveform", "musical_score", "scrolling_text", "spectrum"]
    )

    for g_idx, pts in enumerate(green_comps):
        tl, tr, br, bl = extract_trapezoid_corners(pts)
        term_idx = len(terminal_meta)
        terminal_meta.append({
            "index": term_idx,
            "mask": "green",
            "pixel_count": len(pts),
            "corners": {
                "tl": tl.tolist(),
                "tr": tr.tolist(),
                "br": br.tolist(),
                "bl": bl.tolist(),
            },
        })

        w_screen = max(64, int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))))
        h_screen = max(48, int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))))

        cfg = {}
        if terminal_configs:
            if term_idx in terminal_configs:
                cfg = terminal_configs[term_idx]
            else:
                for k, v in terminal_configs.items():
                    if green_key_mapping.get(k) == g_idx:
                        cfg = v
                        break

        mode = (cfg.get("mode") or "").strip().lower()
        if not mode:
            if "lines" in cfg or "header" in cfg:
                mode = "scrolling_text"
            else:
                mode = green_default_modes[g_idx % len(green_default_modes)]

        pb = [(0, 0), (w_screen, 0), (w_screen, h_screen), (0, h_screen)]
        pa = [tuple(tl), tuple(tr), tuple(br), tuple(bl)]
        coeffs = find_perspective_coeffs(pb, pa)

        screen_targets.append({
            "index": term_idx,
            "mask": "green",
            "mode": mode,
            "w": w_screen,
            "h": h_screen,
            "coeffs": coeffs,
            "header": cfg.get("header"),
            "lines": cfg.get("lines"),
        })

    # 3c. Magenta screens (0xFF00FF): external video monitor playback
    os.makedirs(output_dir, exist_ok=True)
    for m_idx, pts in enumerate(magenta_comps):
        tl, tr, br, bl = extract_trapezoid_corners(pts)
        term_idx = len(terminal_meta)
        terminal_meta.append({
            "index": term_idx,
            "mask": "magenta",
            "pixel_count": len(pts),
            "corners": {
                "tl": tl.tolist(),
                "tr": tr.tolist(),
                "br": br.tolist(),
                "bl": bl.tolist(),
            },
        })

        w_screen = max(64, int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))))
        h_screen = max(48, int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))))

        # Resolve video path from explicit param or terminals.video / terminals.magenta
        mon_video_path = video_path
        mon_video_start = video_start
        if terminal_configs:
            for k in ("video", "magenta"):
                v_cfg = terminal_configs.get(k)
                if isinstance(v_cfg, dict):
                    mon_video_path = v_cfg.get("path") or v_cfg.get("video") or mon_video_path
                    if "start" in v_cfg:
                        mon_video_start = float(v_cfg["start"] or 0.0)
                    break
                elif isinstance(v_cfg, str) and v_cfg.strip():
                    mon_video_path = v_cfg.strip()
                    break

        vid_frames_dir = os.path.join(output_dir, f"_vid_mon_{m_idx}")
        vid_frames = _extract_video_monitor_frames(
            video_path=mon_video_path,
            out_dir=vid_frames_dir,
            w=w_screen,
            h=h_screen,
            total_frames=max(1, total_frames),
            fps=fps,
            video_start=mon_video_start,
        )

        pb = [(0, 0), (w_screen, 0), (w_screen, h_screen), (0, h_screen)]
        pa = [tuple(tl), tuple(tr), tuple(br), tuple(bl)]
        coeffs = find_perspective_coeffs(pb, pa)

        screen_targets.append({
            "index": term_idx,
            "mask": "magenta",
            "mode": "video",
            "w": w_screen,
            "h": h_screen,
            "coeffs": coeffs,
            "video_frames": vid_frames,
            "video_path": mon_video_path,
        })

    # 3d. Blue screens (0x0000FF): transparent HUD window (cockpit/tactical overlay)
    for b_idx, pts in enumerate(blue_comps):
        tl, tr, br, bl = extract_trapezoid_corners(pts)
        term_idx = len(terminal_meta)
        terminal_meta.append({
            "index": term_idx,
            "mask": "blue",
            "pixel_count": len(pts),
            "corners": {
                "tl": tl.tolist(),
                "tr": tr.tolist(),
                "br": br.tolist(),
                "bl": bl.tolist(),
            },
        })

        cfg = {}
        if terminal_configs:
            for k in ("blue", "hud"):
                if k in terminal_configs and isinstance(terminal_configs[k], dict):
                    cfg = terminal_configs[k]
                    break
            if not cfg and b_idx in terminal_configs:
                cfg = terminal_configs[b_idx]

        hud_mode = str(cfg.get("mode") or cfg.get("style") or "cockpit").strip().lower()
        if cfg.get("enabled", True) is False or hud_mode in ("none", "off", "disabled"):
            continue

        w_screen = max(96, int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))))
        h_screen = max(72, int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))))
        pb = [(0, 0), (w_screen, 0), (w_screen, h_screen), (0, h_screen)]
        pa = [tuple(tl), tuple(tr), tuple(br), tuple(bl)]
        coeffs = find_perspective_coeffs(pb, pa)

        screen_targets.append({
            "index": term_idx,
            "mask": "blue",
            "mode": "hud",
            "style": hud_mode,
            "w": w_screen,
            "h": h_screen,
            "coeffs": coeffs,
            "header": cfg.get("header") or cfg.get("title"),
            "lines": cfg.get("lines"),
        })

    def _render_screen_target(st: Dict[str, Any], t_sec: float, frame_idx: int = 0) -> Image.Image:
        m = st["mode"]
        if m == "hud":
            return render_hud_overlay(
                st["w"], st["h"], t_sec, duration,
                audio_samples=audio_samples, sr=target_sr,
                style=st.get("style", "cockpit"),
                title=st.get("header"),
                lines=st.get("lines"),
            )
        if m == "video":
            v_frames = st.get("video_frames") or []
            if v_frames:
                vf_path = v_frames[min(frame_idx, len(v_frames) - 1)]
                try:
                    im_v = Image.open(vf_path).convert("RGBA")
                    if im_v.size != (st["w"], st["h"]):
                        im_v = im_v.resize((st["w"], st["h"]), Image.Resampling.BILINEAR)
                    # Subtle CRT scanline sheen so video blends naturally into monitor display
                    arr_v = np.array(im_v)
                    arr_v[0::2, :, :3] = (arr_v[0::2, :, :3].astype(np.float32) * 0.90).astype(np.uint8)
                    return Image.fromarray(arr_v, mode="RGBA")
                except Exception:
                    pass
            return render_terminal_main_text(
                st["w"], st["h"], t_sec, duration,
                lines=["NO VIDEO SIGNAL", "FEED OFFLINE"],
                header="MONITOR // AUX-VID",
            )
        elif m == "main_text":
            return render_terminal_main_text(st["w"], st["h"], t_sec, duration, st["lines"], st["header"])
        elif m in ("spectrum", "fft", "eq"):
            return render_terminal_spectrum(st["w"], st["h"], t_sec, duration, audio_samples, target_sr)
        elif m in ("waveform", "wave", "oscilloscope"):
            return render_terminal_waveform(st["w"], st["h"], t_sec, duration, audio_samples, target_sr)
        elif m in ("musical_score", "stave", "staff", "score"):
            return render_terminal_musical_score(st["w"], st["h"], t_sec, duration, midi_notes)
        return render_terminal_scrolling_text(st["w"], st["h"], t_sec, duration, st["lines"], st["header"])

    # If no screens or single frame requested:
    if len(screen_targets) == 0 or total_frames <= 1:
        out_single = os.path.join(output_dir, "f_0001.png")
        if len(screen_targets) > 0:
            frame_im = im_base.copy()
            for st in screen_targets:
                im_v = _render_screen_target(st, 0.0, frame_idx=0)
                warped = im_v.transform((img_w, img_h), Image.PERSPECTIVE, st["coeffs"], resample=Image.BILINEAR)
                frame_im = Image.alpha_composite(frame_im, warped)
            frame_im.save(out_single)
        else:
            im_base.save(out_single)

        return {
            "is_sequence": False,
            "plate_path": out_single,
            "first_frame_path": out_single,
            "total_frames": 1,
            "width": img_w,
            "height": img_h,
            "terminals": terminal_meta,
            "leds": led_coords,
            "window_pixels": window_pixel_count,
        }

    # Render dynamic animated sequence across all frames
    for f in range(1, total_frames + 1):
        t = (f - 1) / float(fps)
        frame_im = im_base.copy()

        for st in screen_targets:
            im_v = _render_screen_target(st, t, frame_idx=f - 1)
            warped = im_v.transform((img_w, img_h), Image.PERSPECTIVE, st["coeffs"], resample=Image.BILINEAR)
            frame_im = Image.alpha_composite(frame_im, warped)

        frame_out_path = os.path.join(output_dir, f"f_{f:04d}.png")
        frame_im.save(frame_out_path)

    first_frame = os.path.join(output_dir, "f_0001.png")
    return {
        "is_sequence": True,
        "plate_path": first_frame,
        "first_frame_path": first_frame,
        "frame_pattern": os.path.join(output_dir, "f_%04d.png"),
        "total_frames": total_frames,
        "width": img_w,
        "height": img_h,
        "terminals": terminal_meta,
        "leds": led_coords,
        "window_pixels": window_pixel_count,
    }


def process_plate(
    input_path: str,
    output_plate_path: str,
    terminal_texts: Optional[Dict[int, List[Tuple[str, Tuple[int, int, int, int]]]]] = None,
    glass_opacity: float = 0.05,
    screen_base_color: Tuple[int, int, int, int] = (14, 24, 28, 255),
    bloom_radius: float = 1.6,
) -> Dict[str, any]:
    """
    Processes a 2D artwork plate containing color-coded masks:
      1. Converts Red (0xFF0000) into transparent alpha windows.
      2. Replaces Green (0x00FF00) with dark CRT screen and perspective-mapped text.
      3. Identifies Yellow (0xFFFF00) LED coordinates.
      4. Saves output RGBA plate ready for Blender.

    Returns metadata dictionary with extracted terminal trapezoids and LED locations.
    """
    im = Image.open(input_path).convert("RGBA")
    arr = np.array(im)
    img_h, img_w, _ = arr.shape

    masks = detect_color_masks(arr)
    is_red = masks["red"]
    is_green = masks["green"]
    is_yellow = masks["yellow"]
    is_blue = masks["blue"]

    # 1. Base Plate & Screen fill
    base_rgba = np.copy(arr)
    base_rgba[is_green] = screen_base_color
    im_base = Image.fromarray(base_rgba, mode="RGBA")

    # 2. Extract and render all Green terminals
    green_comps = extract_connected_components(is_green, min_pixels=80)
    terminal_meta = []
    all_overlays = np.zeros((img_h, img_w, 4), dtype=np.uint8)

    for term_idx, pts in enumerate(green_comps):
        tl, tr, br, bl = extract_trapezoid_corners(pts)
        terminal_meta.append({
            "index": term_idx,
            "pixel_count": len(pts),
            "corners": {
                "tl": tl.tolist(),
                "tr": tr.tolist(),
                "br": br.tolist(),
                "bl": bl.tolist(),
            },
        })

        lines = (terminal_texts or {}).get(term_idx)
        if not lines:
            # Default fallback lines if none provided for this terminal
            if term_idx == 0:
                lines = [
                    ("// CYBER-TACTICAL KERNEL v4.2 [ONLINE]", (130, 255, 185, 255)),
                    ("// CONSOLE: DECK-04 // AUTH: LEVEL-A", (100, 245, 165, 240)),
                    ("----------------------------------------", (80, 200, 140, 200)),
                    ("> RADAR SWEEP: 042.8° EL +14.2°", (110, 255, 175, 255)),
                    ("> TARGET DETECTED: SECTOR 7", (255, 205, 75, 255)),
                    ("> STATUS: TRACKING LOCK ACQUIRED", (255, 205, 75, 255)),
                ]
                font_pt = 10.0
                inset = 6.0
            elif term_idx == 1:
                lines = [
                    ("RADAR / NAV-SAT 01", (120, 255, 210, 255)),
                    ("------------------", (80, 210, 160, 200)),
                    ("SECTOR: ORBIT-ALPHA", (110, 250, 185, 255)),
                    ("TRAJECTORY: STABLE", (255, 215, 90, 255)),
                ]
                font_pt = 8.5
                inset = 4.0
            else:
                lines = [
                    ("SYS:OK // PWR:99%", (140, 255, 190, 255)),
                    ("LINK: ONLINE", (110, 245, 170, 240)),
                ]
                font_pt = 7.5
                inset = 3.0
        else:
            # Determine font size from average height
            h_avg = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2.0
            font_pt = max(6.0, min(12.0, h_avg / (len(lines) * 1.8)))
            inset = 4.0

        overlay = render_planar_text_overlay(
            img_size=(img_w, img_h),
            dst_quad=(tl, tr, br, bl),
            lines=lines,
            font_size_pt=font_pt,
            inset_px=inset,
        )
        all_overlays = np.clip(all_overlays.astype(int) + overlay.astype(int), 0, 255).astype(np.uint8)

    # Apply phosphor bloom to terminal text
    im_ov = Image.fromarray(all_overlays, mode="RGBA")
    im_glow = im_ov.filter(ImageFilter.GaussianBlur(radius=bloom_radius))
    arr_glow = np.array(im_glow, dtype=np.float32)
    arr_glow[:, :, 3] *= 0.50
    im_glow = Image.fromarray(np.clip(arr_glow, 0, 255).astype(np.uint8))

    im_base = Image.alpha_composite(im_base, im_glow)
    im_base = Image.alpha_composite(im_base, im_ov)

    # 3. Apply Window Cutout to Red & Blue Masks (with edge fringe removal & despill)
    arr_final = apply_red_window_cutout(np.array(im_base), is_red, glass_opacity=glass_opacity)
    arr_final = apply_blue_window_cutout(arr_final, is_blue, glass_opacity=glass_opacity)

    # 4. Extract Yellow LED / Button positions & render illuminated button glow
    yellow_pts = np.where(is_yellow)
    led_coords = []
    button_palette = [
        ((255, 205, 40), (1.0, 0.82, 0.15)),   # Amber / Gold
        ((255, 55, 50), (1.0, 0.20, 0.18)),    # Ruby Alert Red
        ((40, 220, 255), (0.15, 0.86, 1.0)),   # Cyan Sensor
        ((50, 255, 120), (0.18, 1.0, 0.45)),   # Emerald Active
        ((255, 160, 30), (1.0, 0.63, 0.12)),   # Warm Orange
        ((210, 80, 255), (0.82, 0.30, 1.0)),   # Neon Violet
    ]
    if len(yellow_pts[0]) > 0:
        y_comps = extract_connected_components(is_yellow, min_pixels=4)
        button_overlay = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        btn_draw = ImageDraw.Draw(button_overlay)

        for b_idx, y_pts in enumerate(y_comps):
            c_x = float(np.mean(y_pts[:, 0]))
            c_y = float(np.mean(y_pts[:, 1]))
            min_x, min_y = int(np.min(y_pts[:, 0])), int(np.min(y_pts[:, 1]))
            max_x, max_y = int(np.max(y_pts[:, 0])), int(np.max(y_pts[:, 1]))
            w = max_x - min_x + 1
            h = max_y - min_y + 1

            rgb, norm_rgb = button_palette[b_idx % len(button_palette)]
            led_coords.append({
                "x": c_x,
                "y": c_y,
                "w": w,
                "h": h,
                "count": len(y_pts),
                "rgb": rgb,
                "norm_rgb": norm_rgb,
            })

            # Draw glowing illuminated button over the flat yellow mask
            btn_draw.rectangle([min_x, min_y, max_x, max_y], fill=(rgb[0], rgb[1], rgb[2], 255))
            if w > 3 and h > 3:
                # Bright highlight core
                btn_draw.rectangle([min_x + 1, min_y + 1, max_x - 1, max_y - 1], fill=(255, 255, 255, 200))

        # Soft button glow
        btn_glow = button_overlay.filter(ImageFilter.GaussianBlur(radius=1.5))
        arr_bglow = np.array(btn_glow, dtype=np.float32)
        arr_bglow[:, :, 3] *= 0.6
        btn_glow = Image.fromarray(np.clip(arr_bglow, 0, 255).astype(np.uint8))
        im_base = Image.alpha_composite(im_base, btn_glow)
        im_base = Image.alpha_composite(im_base, button_overlay)

    # Save output plate
    os.makedirs(os.path.dirname(os.path.abspath(output_plate_path)), exist_ok=True)
    out_im = Image.fromarray(arr_final, mode="RGBA")
    out_im.save(output_plate_path)

    return {
        "plate_path": output_plate_path,
        "width": img_w,
        "height": img_h,
        "terminals": terminal_meta,
        "leds": led_coords,
        "window_pixels": int(np.sum(is_red | is_blue)),
    }
