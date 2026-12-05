#!/usr/bin/env python3
"""
Host-side diegetic music visualization asset generator for the `backrooms` Blender theme.
Extracts real segment audio waveform/FFT spectrum data (via FFmpeg + NumPy) and MIDI notes
to render authentic 1990s found-footage wall artifacts using PIL:
  1. Aged Async Acoustic Seismograph Poster (track metadata + real segment waveform)
  2. Aged Async Harmonic Resonance Poster (track metadata + real 28-band FFT spectrum)
  3. Transparent Charcoal/Marker 5-Line Musical Stave Decal (real MIDI notes scrawled on wallpaper)
  4. Live Animated 1990s CRT Oscilloscope + Spectrum Monitor Frames (real-time audio reactive)
"""

import math
import os
import random
import subprocess
import numpy as np
from PIL import Image, ImageDraw

from .turntable_label import (
    _FONT_BOLD,
    _FONT_MONO_BOLD,
    _FONT_MONO_REG,
    _FONT_SEMI,
    _fmt_mmss,
    _fmt_mmss_d,
    _load_font,
    resolve_active_section,
)


def _synthetic_audio_features(seed: int, n_wave: int, n_spec: int, n_crt: int):
    """Deterministic fallback audio features when no audio file is present (e.g. unit tests)."""
    rng = random.Random(int(seed or 42) * 7919 + 13)
    ph0 = rng.uniform(0.0, math.tau)
    wave_overview = []
    for i in range(n_wave):
        u = i / float(max(1, n_wave - 1))
        env = 0.25 + 0.65 * abs(math.sin(u * math.pi * 6.0 + ph0)) * (0.6 + 0.4 * rng.random())
        wave_overview.append((-env, env))

    spec_overview = []
    for b in range(n_spec):
        u = b / float(max(1, n_spec - 1))
        val = max(0.08, min(1.0, (1.0 - 0.65 * u) * (0.45 + 0.55 * rng.random())))
        spec_overview.append(val)

    crt_data = []
    for k in range(n_crt):
        t = k / float(max(1, n_crt))
        w_pts = [
            0.72 * math.sin(2.0 * math.pi * (j / 64.0) * (2.0 + 3.0 * math.sin(t * 7.0)) + t * 18.0 + ph0)
            * (0.55 + 0.45 * math.sin(j * 0.25 + t * 9.0))
            for j in range(64)
        ]
        s_bands = [
            max(0.06, min(1.0, (1.0 - 0.55 * (b / 15.0)) * (0.30 + 0.70 * abs(math.sin(t * 14.0 + b * 0.6 + ph0)))))
            for b in range(16)
        ]
        crt_data.append((w_pts, s_bands))
    return wave_overview, spec_overview, crt_data


def extract_segment_audio_features(
    audio_path: str,
    start_time: float,
    duration: float,
    total_frames: int,
    fps: int,
    seed: int = 0,
    crt_hz: float = 10.0,
):
    """
    Decodes only [start_time, start_time + duration] of audio_path at 8 kHz mono float32
    and computes:
      - wave_overview: list of 220 (min_amp, max_amp) tuples in [-1, 1]
      - spec_overview: list of 28 log-spaced FFT band levels in [0, 1]
      - crt_steps: list of (wave_64, fft_16) tuples sampled at crt_hz across the clip
    """
    dur = max(0.5, float(duration or 4.0))
    n_wave = 220
    n_spec = 28
    n_crt = max(2, int(math.ceil(dur * crt_hz)))

    samples = None
    sr = 8000
    if audio_path and os.path.isfile(audio_path):
        try:
            cmd = [
                "ffmpeg", "-nostdin", "-v", "quiet",
                "-ss", f"{max(0.0, float(start_time)):.3f}",
                "-t", f"{dur + 0.15:.3f}",
                "-i", os.path.abspath(audio_path),
                "-f", "f32le", "-ac", "1", "-ar", str(sr), "-",
            ]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            arr = np.frombuffer(proc.stdout, dtype=np.float32)
            if len(arr) >= 512:
                samples = arr
        except Exception:
            samples = None

    if samples is None or len(samples) < 512:
        return _synthetic_audio_features(seed, n_wave, n_spec, n_crt)

    # Normalize segment peak cleanly
    peak = float(np.max(np.abs(samples)))
    if peak < 1e-5:
        return _synthetic_audio_features(seed, n_wave, n_spec, n_crt)
    norm_s = samples / peak

    # 1. Segment waveform overview (min/max envelope bins)
    wave_overview = []
    n_len = len(norm_s)
    for i in range(n_wave):
        i0 = int(i * n_len / n_wave)
        i1 = max(i0 + 1, int((i + 1) * n_len / n_wave))
        chunk = norm_s[i0:i1]
        wave_overview.append((float(np.min(chunk)), float(np.max(chunk))))

    # 2. Segment 28-band log-spaced FFT spectrum overview
    win_n = 1024
    hop = max(256, (n_len - win_n) // 32) if n_len > win_n else win_n
    hann = np.hanning(win_n).astype(np.float32)
    freqs = np.fft.rfftfreq(win_n, d=1.0 / sr)
    edges_28 = np.geomspace(45.0, sr * 0.48, n_spec + 1)
    band_accum = np.zeros(n_spec, dtype=np.float64)
    n_wins = 0
    for pos in range(0, max(1, n_len - win_n + 1), hop):
        seg = norm_s[pos : pos + win_n]
        if len(seg) < win_n:
            seg = np.pad(seg, (0, win_n - len(seg)))
        mag = np.abs(np.fft.rfft(seg * hann))
        for b in range(n_spec):
            mask = (freqs >= edges_28[b]) & (freqs < edges_28[b + 1])
            if np.any(mask):
                band_accum[b] += float(np.mean(mag[mask]))
        n_wins += 1
    if n_wins > 0:
        band_accum /= float(n_wins)
    band_log = np.log1p(band_accum * 6.0)
    b_max = float(np.max(band_log)) or 1.0
    spec_overview = [float(min(1.0, max(0.05, v / b_max))) for v in band_log]

    # 3. Live CRT per-step oscilloscope waveform (64 pts) & 16-band FFT spectrum
    crt_win = 512
    crt_hann = np.hanning(crt_win).astype(np.float32)
    crt_freqs = np.fft.rfftfreq(crt_win, d=1.0 / sr)
    edges_16 = np.geomspace(50.0, sr * 0.48, 17)
    band_masks_16 = [(crt_freqs >= edges_16[b]) & (crt_freqs < edges_16[b + 1]) for b in range(16)]

    raw_crt_specs = []
    raw_crt_waves = []
    for k in range(n_crt):
        t_rel = (k / float(max(1, n_crt))) * dur
        center = int(t_rel * sr)
        c0 = max(0, min(n_len - crt_win, center - crt_win // 2))
        seg = norm_s[c0 : c0 + crt_win]
        if len(seg) < crt_win:
            seg = np.pad(seg, (0, crt_win - len(seg)))

        # Oscilloscope trace: find rising zero-crossing near start for clean stable trace
        zc = 0
        for j in range(1, min(160, len(seg) - 128)):
            if seg[j - 1] <= 0.0 and seg[j] > 0.0:
                zc = j
                break
        scope_slice = seg[zc : zc + 128]
        if len(scope_slice) < 128:
            scope_slice = np.pad(scope_slice, (0, 128 - len(scope_slice)))
        # Downsample 128 -> 64 points
        w_64 = [float(scope_slice[j * 2]) for j in range(64)]
        raw_crt_waves.append(w_64)

        mag = np.abs(np.fft.rfft(seg * crt_hann))
        bands = []
        for m in band_masks_16:
            bands.append(float(np.mean(mag[m])) if np.any(m) else 0.0)
        raw_crt_specs.append(bands)

    # Normalize CRT FFT across the whole clip so quieter vs louder bars visibly bounce
    spec_arr = np.log1p(np.array(raw_crt_specs, dtype=np.float64) * 5.0)
    s_p95 = float(np.percentile(spec_arr, 97)) if spec_arr.size else 1.0
    s_scale = max(1e-4, s_p95)
    crt_data = []
    for k in range(n_crt):
        bands_norm = [float(min(1.0, max(0.04, spec_arr[k, b] / s_scale))) for b in range(16)]
        crt_data.append((raw_crt_waves[k], bands_norm))

    return wave_overview, spec_overview, crt_data


def _add_aged_paper_base(w: int, h: int, seed: int, is_async: bool = False):
    """Creates a weathered 1990s yellowed office/lab paper sheet with subtle tape corners and grid."""
    rng = random.Random(seed)
    base_rgb = (224, 226, 218) if is_async else (232, 221, 186)
    img = Image.new("RGBA", (w, h), (*base_rgb, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle paper fiber & yellowing vignette
    for _ in range(int(w * h * 0.003)):
        px = rng.randint(0, w - 1)
        py = rng.randint(0, h - 1)
        delta = rng.randint(-18, 10)
        c = (
            max(0, min(255, base_rgb[0] + delta)),
            max(0, min(255, base_rgb[1] + delta)),
            max(0, min(255, base_rgb[2] + delta)),
            140,
        )
        draw.point((px, py), fill=c)

    # Subtle darkened edges (aged paper border)
    pad = max(6, w // 42)
    draw.rectangle([0, 0, w - 1, h - 1], outline=(110, 96, 68, 220), width=max(3, w // 140))
    draw.rectangle([pad, pad, w - pad, h - pad], outline=(50, 48, 42, 210), width=max(2, w // 240))

    # Masking-tape strips on top corners for found-footage realism
    tape_col = (212, 198, 148, 215) if not is_async else (196, 192, 168, 215)
    tw, th = w // 9, h // 16
    draw.polygon([(4, th), (tw, 4), (tw + 14, 18), (18, th + 14)], fill=tape_col)
    draw.polygon([(w - tw - 14, 18), (w - tw, 4), (w - 4, th), (w - 18, th + 14)], fill=tape_col)
    return img, draw


def render_waveform_poster(out_path: str, meta: dict, wave_overview: list, is_draft: bool = False, is_async: bool = False):
    """Renders an aged 1990s Async Acoustic Seismograph / Waveform Poster."""
    w, h = (512, 360) if is_draft else (768, 540)
    seed = int(meta.get("seed", 0) or 0) + int(meta.get("clip_index", 1) or 1) * 31
    img, draw = _add_aged_paper_base(w, h, seed, is_async=is_async)

    ink = (26, 26, 24, 255)
    ink_soft = (78, 72, 58, 230)
    red_ink = (176, 34, 28, 235)
    grid_col = (145, 134, 106, 130) if not is_async else (130, 142, 144, 135)

    f_hdr = _load_font(_FONT_MONO_BOLD, int(h * 0.046))
    f_title = _load_font(_FONT_BOLD, int(h * 0.080))
    f_meta = _load_font(_FONT_MONO_REG, int(h * 0.036))
    f_small = _load_font(_FONT_MONO_BOLD, int(h * 0.034))

    pad = int(w * 0.065)
    y_cur = int(h * 0.065)

    # Top header banner
    bar_h = int(h * 0.095)
    draw.rectangle([pad, y_cur, w - pad, y_cur + bar_h], fill=(32, 32, 30, 245))
    hdr_txt = "A-SYNC ACOUSTIC ANOMALY LOG // SECTOR 0" if not is_async else "ASYNC RESEARCH FACILITY // SIGNAL LOG"
    draw.text((pad + 12, y_cur + int(bar_h * 0.22)), hdr_txt, font=f_hdr, fill=(238, 228, 194, 255))
    y_cur += bar_h + int(h * 0.035)

    title = str(meta.get("title", "UNTITLED")).upper()[:26]
    artist = str(meta.get("artist", "MUSICVID")).upper()[:26]
    bpm = float(meta.get("bpm", 120.0) or 120.0)
    start_t = float(meta.get("start_time", 0.0) or 0.0)
    dur_t = float(meta.get("duration", 12.0) or 12.0)
    sec_lbl = str(meta.get("section_label") or resolve_active_section(meta.get("section_markers"), start_t) or "LEVEL 0").upper()[:16]

    draw.text((pad, y_cur), title, font=f_title, fill=ink)
    y_cur += int(h * 0.105)
    draw.text(
        (pad, y_cur),
        f"SRC: {artist}   |   {int(round(bpm))} BPM   |   SEC: {sec_lbl}",
        font=f_meta,
        fill=ink_soft,
    )
    y_cur += int(h * 0.070)

    # Waveform seismograph graph box
    gx0, gy0 = pad, y_cur
    gx1, gy1 = w - pad, int(h * 0.80)
    gw, gh = gx1 - gx0, gy1 - gy0
    gmid = (gy0 + gy1) * 0.5
    draw.rectangle([gx0, gy0, gx1, gy1], fill=(244, 236, 208, 235) if not is_async else (236, 240, 236, 240), outline=ink, width=2)

    # Graph grid lines
    for gi in range(1, 10):
        lx = gx0 + int(gw * gi / 10.0)
        draw.line([(lx, gy0), (lx, gy1)], fill=grid_col, width=1)
    for gj in range(1, 6):
        ly = gy0 + int(gh * gj / 6.0)
        draw.line([(gx0, ly), (gx1, ly)], fill=grid_col, width=1)
    draw.line([(gx0, int(gmid)), (gx1, int(gmid))], fill=(88, 78, 56, 190), width=2)

    # Plot real segment waveform envelope
    n_pts = len(wave_overview)
    if n_pts > 1:
        amp_scale = gh * 0.44
        for i, (mn_v, mx_v) in enumerate(wave_overview):
            x_p = gx0 + 4 + int((gw - 8) * (i / float(n_pts - 1)))
            y_hi = int(gmid - max(0.03, mx_v) * amp_scale)
            y_lo = int(gmid - min(-0.03, mn_v) * amp_scale)
            col = red_ink if max(abs(mn_v), abs(mx_v)) > 0.78 else ink
            draw.line([(x_p, y_hi), (x_p, y_lo)], fill=col, width=max(2, gw // max(1, n_pts)))

    # Red technical stamp box in upper right of graph
    st_w, st_h = int(gw * 0.30), int(gh * 0.18)
    draw.rectangle([gx1 - st_w - 8, gy0 + 8, gx1 - 8, gy0 + 8 + st_h], outline=red_ink, width=2)
    draw.text((gx1 - st_w, gy0 + 14), "SIGNAL LOGGED", font=f_small, fill=red_ink)

    # Footer telemetry line
    y_ft = gy1 + int(h * 0.035)
    draw.text(
        (pad, y_ft),
        f"WINDOW: {_fmt_mmss_d(start_t)} - {_fmt_mmss_d(start_t + dur_t)}   //   TAPE REF: VHS-SP",
        font=f_meta,
        fill=ink_soft,
    )
    img.convert("RGB").save(out_path, "PNG")
    return out_path


def render_spectrum_poster(out_path: str, meta: dict, spec_overview: list, is_draft: bool = False, is_async: bool = False):
    """Renders an aged 1990s Harmonic Resonance / 28-Band FFT Spectrum Diagram Poster."""
    w, h = (512, 360) if is_draft else (768, 540)
    seed = int(meta.get("seed", 0) or 0) + int(meta.get("clip_index", 1) or 1) * 97 + 5
    img, draw = _add_aged_paper_base(w, h, seed, is_async=is_async)

    ink = (26, 26, 24, 255)
    ink_soft = (76, 70, 56, 230)
    red_ink = (182, 38, 28, 240)
    bar_fill = (42, 42, 38, 235)
    grid_col = (145, 134, 106, 130) if not is_async else (130, 142, 144, 135)

    f_hdr = _load_font(_FONT_MONO_BOLD, int(h * 0.046))
    f_title = _load_font(_FONT_BOLD, int(h * 0.078))
    f_meta = _load_font(_FONT_MONO_REG, int(h * 0.034))
    f_axis = _load_font(_FONT_MONO_BOLD, int(h * 0.030))

    pad = int(w * 0.065)
    y_cur = int(h * 0.065)

    bar_h = int(h * 0.092)
    draw.rectangle([pad, y_cur, w - pad, y_cur + bar_h], fill=(32, 32, 30, 245))
    draw.text((pad + 12, y_cur + int(bar_h * 0.22)), "HARMONIC RESONANCE SPECTRUM // FFT-28", font=f_hdr, fill=(238, 228, 194, 255))
    y_cur += bar_h + int(h * 0.032)

    title = str(meta.get("title", "UNTITLED")).upper()[:26]
    bpm = float(meta.get("bpm", 120.0) or 120.0)
    start_t = float(meta.get("start_time", 0.0) or 0.0)
    sec_lbl = str(meta.get("section_label") or resolve_active_section(meta.get("section_markers"), start_t) or "LEVEL 0").upper()[:16]

    draw.text((pad, y_cur), title, font=f_title, fill=ink)
    y_cur += int(h * 0.098)
    draw.text((pad, y_cur), f"TEMPO: {bpm:.1f} BPM   |   REGION: {sec_lbl}   |   BAND: 45Hz-3.8kHz", font=f_meta, fill=ink_soft)
    y_cur += int(h * 0.065)

    # Spectrum chart box
    gx0, gy0 = pad, y_cur
    gx1, gy1 = w - pad, int(h * 0.78)
    gw, gh = gx1 - gx0, gy1 - gy0
    draw.rectangle([gx0, gy0, gx1, gy1], fill=(244, 236, 208, 235) if not is_async else (236, 240, 236, 240), outline=ink, width=2)

    for gj in range(1, 5):
        ly = gy0 + int(gh * gj / 5.0)
        draw.line([(gx0, ly), (gx1, ly)], fill=grid_col, width=1)

    n_b = max(1, len(spec_overview))
    step_w = (gw - 16) / float(n_b)
    for bi, val in enumerate(spec_overview):
        bx0 = int(gx0 + 8 + bi * step_w + 1)
        bx1 = int(gx0 + 8 + (bi + 1) * step_w - 2)
        bh = max(4, int(val * (gh - 18)))
        by0 = gy1 - 4 - bh
        col = red_ink if val > 0.74 else bar_fill
        draw.rectangle([bx0, by0, max(bx0 + 2, bx1), gy1 - 4], fill=col)
        # Peak cap tick
        draw.line([(bx0, by0 - 3), (max(bx0 + 2, bx1), by0 - 3)], fill=red_ink, width=2)

    # Frequency axis ticks
    tick_labels = ["60Hz", "150Hz", "400Hz", "1.0kHz", "2.4kHz", "3.8kHz"]
    for ti, tlbl in enumerate(tick_labels):
        tx = gx0 + int((gw - 42) * (ti / float(len(tick_labels) - 1)))
        draw.text((tx, gy1 + 8), tlbl, font=f_axis, fill=ink_soft)

    draw.text(
        (pad, int(h * 0.875)),
        f"MEASURED AT {_fmt_mmss(start_t)} // DO NOT LEAVE MONITORED CORRIDOR",
        font=f_meta,
        fill=red_ink,
    )
    img.convert("RGB").save(out_path, "PNG")
    return out_path


def render_stave_graffiti(out_path: str, meta: dict, midi_notes: list, is_draft: bool = False):
    """
    Renders a transparent RGBA charcoal/black-marker 5-line musical stave scrawled directly
    onto the yellow Level 0 wallpaper, populated with real MIDI notes from this segment.
    """
    w, h = (640, 240) if is_draft else (1024, 384)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    seed = int(meta.get("seed", 0) or 0) + int(meta.get("clip_index", 1) or 1) * 53
    rng = random.Random(seed)
    ink = (22, 20, 18, 222)
    ink_faint = (36, 32, 26, 175)

    pad_x = int(w * 0.05)
    stave_top = int(h * 0.34)
    line_sp = int(h * 0.105)
    stave_bot = stave_top + 4 * line_sp

    # Slightly hand-drawn jittery 5-line musical stave
    for li in range(5):
        y_base = stave_top + li * line_sp
        pts = []
        segs = 18
        for si in range(segs + 1):
            px = pad_x + int((w - 2 * pad_x) * (si / float(segs)))
            py = y_base + rng.randint(-2, 2)
            pts.append((px, py))
        draw.line(pts, fill=ink, width=max(2, h // 110))

    # Measure bar lines across the stave
    for bi in range(5):
        bx = pad_x + int((w - 2 * pad_x) * (bi / 4.0))
        draw.line([(bx, stave_top - 4), (bx, stave_bot + 4)], fill=ink, width=max(2, h // 95))

    # Hand-drawn G-clef loop on left end
    cx_clef = pad_x + int(w * 0.045)
    r_c = int(line_sp * 0.72)
    draw.ellipse([cx_clef - r_c, stave_top + line_sp * 2 - r_c, cx_clef + r_c, stave_top + line_sp * 2 + r_c], outline=ink, width=max(3, h // 85))
    draw.line([(cx_clef, stave_top - line_sp), (cx_clef - 4, stave_bot + line_sp)], fill=ink, width=max(3, h // 85))

    # Scrawled track title / section arrow above stave
    f_scrawl = _load_font(_FONT_MONO_BOLD, int(h * 0.11))
    title = str(meta.get("title", "SIGNAL")).upper()[:22]
    start_t = float(meta.get("start_time", 0.0) or 0.0)
    sec_lbl = str(meta.get("section_label") or resolve_active_section(meta.get("section_markers"), start_t) or "").upper()[:14]
    bpm = int(round(float(meta.get("bpm", 120.0) or 120.0)))
    top_txt = f"{title}  //  {bpm} BPM" + (f"  [{sec_lbl}]  --->" if sec_lbl else "  --->")
    draw.text((pad_x + 8, int(h * 0.07)), top_txt, font=f_scrawl, fill=ink_faint)

    # Populate actual MIDI notes onto the 5-line stave
    dur = max(1.0, float(meta.get("duration", 12.0) or 12.0))
    notes = list(midi_notes or [])
    # Deduplicate/subsample to ~24-36 legible notes spread across the stave width
    if len(notes) > 34:
        step = len(notes) / 34.0
        notes = [notes[int(i * step)] for i in range(34)]
    elif not notes:
        # Synthetic eerie motif fallback if segment has no melodic MIDI notes
        notes = [
            {"start": dur * (i / 14.0), "end": dur * ((i + 0.6) / 14.0), "note": 60 + ((i * 3 + seed) % 14), "vel": 95}
            for i in range(14)
        ]

    # Map semitone pitch (MIDI 48..84) onto vertical stave steps (middle C = 60 -> below bottom line)
    note_x0 = pad_x + int(w * 0.10)
    note_x1 = w - pad_x - int(w * 0.03)
    rx = max(5, int(line_sp * 0.46))
    ry = max(4, int(line_sp * 0.34))
    stem_h = int(line_sp * 2.4)

    for nd in notes:
        if isinstance(nd, dict):
            t_s = float(nd.get("start", 0.0))
            t_e = float(nd.get("end", t_s + 0.25))
            pitch = int(nd.get("note", 64))
        elif isinstance(nd, (tuple, list)) and len(nd) >= 5:
            t_s = float(nd[0])
            t_e = float(nd[1])
            pitch = int(nd[4])
        elif isinstance(nd, (tuple, list)) and len(nd) >= 3:
            t_s = float(nd[0])
            t_e = float(nd[1])
            pitch = int(nd[2])
        else:
            continue
        if t_s < -0.05 or t_s > dur + 0.05:
            continue
        u_x = max(0.0, min(1.0, t_s / dur))
        nx = int(note_x0 + u_x * (note_x1 - note_x0))
        # Fold pitch into legible 2-octave treble window [57..81] -> E4 (64) on bottom line
        while pitch < 57:
            pitch += 12
        while pitch > 81:
            pitch -= 12
        # Approximate diatonic steps above E4 (64): 12 semitones ~= 7 staff steps
        staff_step = (pitch - 64) * (7.0 / 12.0)
        ny = int(stave_bot - staff_step * (line_sp * 0.5))

        # Ledger line if outside stave
        if ny > stave_bot + line_sp * 0.4:
            draw.line([(nx - rx - 5, ny), (nx + rx + 5, ny)], fill=ink, width=max(2, h // 120))
        elif ny < stave_top - line_sp * 0.4:
            draw.line([(nx - rx - 5, ny), (nx + rx + 5, ny)], fill=ink, width=max(2, h // 120))

        # Hollow notehead for longer notes (>= 0.6s), solid filled for shorter notes
        if (t_e - t_s) >= 0.60:
            draw.ellipse([nx - rx, ny - ry, nx + rx, ny + ry], outline=ink, width=max(3, h // 90))
        else:
            draw.ellipse([nx - rx, ny - ry, nx + rx, ny + ry], fill=ink)

        # Stem up (below middle line) or down (above middle line)
        mid_y = stave_top + 2 * line_sp
        if ny >= mid_y:
            draw.line([(nx + rx - 1, ny), (nx + rx - 1, ny - stem_h)], fill=ink, width=max(2, h // 115))
        else:
            draw.line([(nx - rx + 1, ny), (nx - rx + 1, ny + stem_h)], fill=ink, width=max(2, h // 115))

    img.save(out_path, "PNG")
    return out_path


def render_crt_frame(
    out_path: str,
    w_pts: list,
    s_bands: list,
    meta: dict,
    abs_time: float,
    phosphor: str = "green",
    is_draft: bool = False,
):
    """Renders a single 1990s phosphor CRT oscilloscope + 16-band spectrum screen PNG."""
    w, h = (192, 144) if is_draft else (256, 192)
    if phosphor == "amber":
        bg = (12, 8, 2)
        fg = (255, 188, 42)
        fg_bright = (255, 232, 130)
        dim = (88, 56, 12)
        grid = (42, 28, 6)
    else:
        bg = (4, 14, 8)
        fg = (52, 245, 118)
        fg_bright = (182, 255, 205)
        dim = (18, 92, 44)
        grid = (10, 44, 22)

    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    # Outer phosphor bezel frame
    draw.rectangle([4, 4, w - 5, h - 5], outline=dim, width=1)
    f_sm = _load_font(_FONT_MONO_BOLD, max(9, int(h * 0.068)))
    bpm = int(round(float(meta.get("bpm", 120.0) or 120.0)))
    title_short = str(meta.get("title", "SIGNAL")).upper()[:11]
    draw.text((10, 7), f"SCOPE {title_short} {bpm}B {_fmt_mmss(abs_time)}", font=f_sm, fill=fg)

    # Top half: Live Oscilloscope Waveform
    ox0, oy0, ox1, oy1 = 10, int(h * 0.17), w - 10, int(h * 0.54)
    omid = (oy0 + oy1) * 0.5
    draw.rectangle([ox0, oy0, ox1, oy1], outline=dim, width=1)
    draw.line([(ox0, int(omid)), (ox1, int(omid))], fill=grid, width=1)
    for gx in range(1, 6):
        lx = ox0 + int((ox1 - ox0) * gx / 6.0)
        draw.line([(lx, oy0), (lx, oy1)], fill=grid, width=1)

    if w_pts and len(w_pts) > 1:
        pts = []
        amp = (oy1 - oy0) * 0.44
        for i, v in enumerate(w_pts):
            px = ox0 + 2 + int((ox1 - ox0 - 4) * (i / float(len(w_pts) - 1)))
            py = int(omid - max(-1.0, min(1.0, v)) * amp)
            pts.append((px, py))
        draw.line(pts, fill=fg, width=2)
        draw.line([(p[0], max(oy0 + 1, p[1] - 1)) for p in pts], fill=fg_bright, width=1)

    # Bottom half: Live 16-Band FFT Spectrum Analyzer
    sx0, sy0, sx1, sy1 = 10, int(h * 0.59), w - 10, h - 10
    draw.rectangle([sx0, sy0, sx1, sy1], outline=dim, width=1)
    nb = max(1, len(s_bands))
    sw = (sx1 - sx0 - 6) / float(nb)
    sh = sy1 - sy0 - 6
    for bi, val in enumerate(s_bands):
        bx0 = int(sx0 + 3 + bi * sw + 1)
        bx1 = int(sx0 + 3 + (bi + 1) * sw - 1)
        bh = max(2, int(max(0.0, min(1.0, val)) * sh))
        by0 = sy1 - 3 - bh
        draw.rectangle([bx0, by0, max(bx0 + 2, bx1), sy1 - 3], fill=fg)
        draw.rectangle([bx0, max(sy0 + 2, by0 - 2), max(bx0 + 2, bx1), by0], fill=fg_bright)

    # Subtle CRT horizontal scanlines
    for sy in range(0, h, 3):
        draw.line([(0, sy), (w, sy)], fill=(bg[0] // 2, bg[1] // 2, bg[2] // 2), width=1)

    img.save(out_path, "PNG")
    return out_path


def render_signpost_plate(out_path: str, meta: dict, is_draft: bool = False):
    """Renders a crisp institutional Backrooms floor-signpost plaque (yellow hazard or green exit sign)."""
    sz = 192 if is_draft else 320
    seed = int(meta.get("seed", 0) or 0) + int(meta.get("clip_index", 1) or 1) * 71
    rng = random.Random(seed)
    variant = rng.choice(["caution", "exit", "sector"])

    if variant == "exit":
        bg = (24, 112, 58)
        fg = (244, 246, 238)
        border = (232, 236, 224)
        top_txt = "EXIT"
        sub_txt = "CORRIDOR 0-A"
        arrow = "----->"
    elif variant == "sector":
        bg = (234, 230, 212)
        fg = (24, 24, 22)
        border = (178, 36, 28)
        top_txt = "SECTOR 0"
        sub_txt = "AUTHORIZED ONLY"
        arrow = "<-----"
    else:
        bg = (232, 184, 22)
        fg = (22, 20, 16)
        border = (22, 20, 16)
        top_txt = "CAUTION"
        sub_txt = "FLOOR HAZARD"
        arrow = "/!\\"

    img = Image.new("RGB", (sz, sz), bg)
    draw = ImageDraw.Draw(img)
    pad = max(8, sz // 22)
    draw.rectangle([pad, pad, sz - pad, sz - pad], outline=border, width=max(4, sz // 40))

    f_big = _load_font(_FONT_BOLD, int(sz * 0.175))
    f_mid = _load_font(_FONT_MONO_BOLD, int(sz * 0.105))
    f_arr = _load_font(_FONT_BOLD, int(sz * 0.21))

    # Header band
    bh = int(sz * 0.28)
    draw.rectangle([pad + 6, pad + 6, sz - pad - 6, pad + bh], fill=fg)
    tb = draw.textbbox((0, 0), top_txt, font=f_big)
    draw.text(((sz - (tb[2] - tb[0])) * 0.5 - tb[0], pad + 6 + (bh - (tb[3] - tb[1])) * 0.45 - tb[1]), top_txt, font=f_big, fill=bg)

    # Center arrow / warning emblem
    ab = draw.textbbox((0, 0), arrow, font=f_arr)
    draw.text(((sz - (ab[2] - ab[0])) * 0.5 - ab[0], int(sz * 0.43) - ab[1]), arrow, font=f_arr, fill=fg)

    # Bottom subtitle
    sb = draw.textbbox((0, 0), sub_txt, font=f_mid)
    draw.text(((sz - (sb[2] - sb[0])) * 0.5 - sb[0], int(sz * 0.74) - sb[1]), sub_txt, font=f_mid, fill=fg)

    img.save(out_path, "PNG")
    return out_path


def render_exit_sign_plate(out_path: str, is_draft: bool = False):
    """Renders a crisp 1990s backlit institutional red EXIT sign face."""
    w, h = (192, 72) if is_draft else (320, 120)
    img = Image.new("RGB", (w, h), (36, 6, 6))
    draw = ImageDraw.Draw(img)
    pad = max(5, h // 14)
    draw.rectangle([pad, pad, w - pad, h - pad], fill=(118, 12, 12), outline=(225, 215, 200), width=max(2, h // 28))
    f_exit = _load_font(_FONT_BOLD, int(h * 0.62))
    txt = "EXIT"
    tb = draw.textbbox((0, 0), txt, font=f_exit)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    cx, cy = (w - tw) * 0.5 - tb[0], (h - th) * 0.48 - tb[1]
    # Soft red-white glow halo + bright letters
    draw.text((cx, cy), txt, font=f_exit, fill=(255, 232, 224))
    # Subtle side directional chevron arrows
    ay = h // 2
    aw = max(8, w // 18)
    ah = max(8, h // 5)
    draw.polygon([(pad + 10, ay), (pad + 10 + aw, ay - ah), (pad + 10 + aw, ay + ah)], fill=(255, 210, 198))
    draw.polygon([(w - pad - 10, ay), (w - pad - 10 - aw, ay - ah), (w - pad - 10 - aw, ay + ah)], fill=(255, 210, 198))
    img.save(out_path, "PNG")
    return out_path


def render_clock_face(out_path: str, is_draft: bool = False):
    """Renders a crisp 1990s institutional round analog wall clock face (RGBA transparent outside circle)."""
    sz = 192 if is_draft else 320
    img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    cx, cy = sz * 0.5, sz * 0.5
    r = sz * 0.46
    # Dark plastic bezel ring + slightly yellowed off-white dial
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(32, 32, 30, 255))
    r_in = r * 0.90
    draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(238, 234, 218, 255), outline=(64, 62, 56, 255), width=max(2, sz // 110))

    # 60 minute ticks + bold 12 hour ticks
    for m_i in range(60):
        ang = math.radians(m_i * 6.0 - 90.0)
        is_hr = (m_i % 5 == 0)
        r0 = r_in * (0.78 if is_hr else 0.86)
        r1 = r_in * 0.94
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        draw.line([(x0, y0), (x1, y1)], fill=(24, 24, 22, 255), width=max(2, sz // (55 if is_hr else 140)))

    # Bold numerals 12, 3, 6, 9
    f_num = _load_font(_FONT_BOLD, int(sz * 0.125))
    for num_txt, deg in [("12", -90.0), ("3", 0.0), ("6", 90.0), ("9", 180.0)]:
        ang = math.radians(deg)
        nx = cx + math.cos(ang) * (r_in * 0.62)
        ny = cy + math.sin(ang) * (r_in * 0.62)
        nb = draw.textbbox((0, 0), num_txt, font=f_num)
        draw.text((nx - (nb[2] - nb[0]) * 0.5 - nb[0], ny - (nb[3] - nb[1]) * 0.5 - nb[1]), num_txt, font=f_num, fill=(22, 22, 20, 255))

    # Center pin dot
    r_pin = max(4, sz // 42)
    draw.ellipse([cx - r_pin, cy - r_pin, cx + r_pin, cy + r_pin], fill=(28, 26, 24, 255))
    img.save(out_path, "PNG")
    return out_path


def generate_backrooms_assets(
    assets_dir: str,
    total_frames: int,
    fps: int,
    backrooms_meta: dict,
    is_draft: bool = False,
) -> dict:
    """
    Generates all host-side PIL textures for a Backrooms clip:
      - poster_waveform: aged Async Acoustic Seismograph Poster PNG
      - poster_spectrum: aged Async 28-band FFT Spectrum Diagram PNG
      - graffiti_stave : transparent RGBA charcoal 5-line MIDI musical stave decal PNG
      - sign_plate     : institutional Backrooms standing signpost plaque PNG
      - exit_plate     : backlit red overhead EXIT sign face PNG
      - clock_face     : round institutional analog wall clock face RGBA PNG
      - crt_frames     : {frame_idx (1..total_frames): crt_png_path} for live CRT monitors
    """
    os.makedirs(assets_dir, exist_ok=True)
    meta = dict(backrooms_meta or {})
    clip_idx = int(meta.get("clip_index", 0) or 0)
    br_mode = clip_idx % 4
    is_async = (br_mode == 3)

    audio_path = meta.get("audio_path")
    start_time = float(meta.get("start_time", 0.0) or 0.0)
    duration = float(meta.get("duration", max(1.0, total_frames / float(max(1, fps)))) or 4.0)
    seed = int(meta.get("seed", 0) or 0)

    # Poolrooms (Mode 2) stays serene & clean without paper posters or CRT monitors
    if br_mode == 2:
        return {
            "poster_waveform": "", "poster_spectrum": "", "graffiti_stave": "",
            "sign_plate": "", "exit_plate": "", "clock_face": "", "crt_frames": {},
        }

    crt_hz = 8.0 if is_draft else 12.0
    wave_ov, spec_ov, crt_steps = extract_segment_audio_features(
        audio_path=audio_path,
        start_time=start_time,
        duration=duration,
        total_frames=total_frames,
        fps=fps,
        seed=seed + clip_idx * 17,
        crt_hz=crt_hz,
    )

    p_wave = os.path.join(assets_dir, "poster_waveform.png")
    p_spec = os.path.join(assets_dir, "poster_spectrum.png")
    p_stave = os.path.join(assets_dir, "graffiti_stave.png")
    p_sign = os.path.join(assets_dir, "sign_plate.png")
    p_exit = os.path.join(assets_dir, "exit_plate.png")
    p_clock = os.path.join(assets_dir, "clock_face.png")

    render_waveform_poster(p_wave, meta, wave_ov, is_draft=is_draft, is_async=is_async)
    render_spectrum_poster(p_spec, meta, spec_ov, is_draft=is_draft, is_async=is_async)
    render_stave_graffiti(p_stave, meta, meta.get("midi_notes") or [], is_draft=is_draft)
    render_signpost_plate(p_sign, meta, is_draft=is_draft)
    render_exit_sign_plate(p_exit, is_draft=is_draft)
    render_clock_face(p_clock, is_draft=is_draft)

    phosphor = "amber" if (br_mode == 3 or (clip_idx % 8 == 5)) else "green"
    n_steps = max(1, len(crt_steps))
    step_paths = []
    for k in range(n_steps):
        w_pts, s_bands = crt_steps[k]
        abs_t = start_time + (k / float(n_steps)) * duration
        cp = os.path.join(assets_dir, f"crt_{k:04d}.png")
        render_crt_frame(cp, w_pts, s_bands, meta, abs_t, phosphor=phosphor, is_draft=is_draft)
        step_paths.append(cp)

    crt_frames = {}
    for f in range(1, total_frames + 1):
        u = (f - 1) / float(max(1, total_frames - 1))
        idx_k = min(n_steps - 1, int(u * n_steps))
        crt_frames[f] = step_paths[idx_k]

    return {
        "poster_waveform": p_wave,
        "poster_spectrum": p_spec,
        "graffiti_stave": p_stave,
        "sign_plate": p_sign,
        "exit_plate": p_exit,
        "clock_face": p_clock,
        "crt_frames": crt_frames,
        "phosphor": phosphor,
    }
