#!/usr/bin/env python3
"""
Bottom-bar audio/MIDI visualizers for cinematic letterbox mode and
Backrooms VHS camcorder OSD overlay generator.

Bottom-bar modes (rotating by default on scene cuts):
  1. waveform       - Scrolling full-song amplitude waveform
  2. spectrum       - Live segmented logarithmic FFT spectrum bars + peak-hold caps
  3. piano_roll     - Horizontal scrolling MIDI piano roll + miniature vertical keyboard
  4. musical_score  - Scrolling 5-line musical stave with treble clef, notes, and stems
  5. stereo_vu      - Dual horizontal L/R segmented studio LED level meters + peak hold

Also provides the Backrooms VHS camcorder OSD overlay (PLAY, SP tape counter,
blinking red REC + battery, ticking 1996 VCR date/clock stamp, AUTO TRK, scanlines)
displayed inside the main viewport exclusively during backrooms segments.
"""

import glob
import math
import os
import subprocess
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from .process_cleanup import register_process, unregister_process

BOTTOM_BAR_MODES = (
    "waveform",
    "spectrum",
    "piano_roll",
    "musical_score",
    "stereo_vu",
)

BOTTOM_BAR_ALIASES = {
    "cycle": "cycle",
    "auto": "cycle",
    "rotate": "cycle",
    "all": "cycle",
    "waveform": "waveform",
    "wave": "waveform",
    "spectrum": "spectrum",
    "fft": "spectrum",
    "eq": "spectrum",
    "piano_roll": "piano_roll",
    "piano": "piano_roll",
    "pianoroll": "piano_roll",
    "musical_score": "musical_score",
    "score": "musical_score",
    "stave": "musical_score",
    "staff": "musical_score",
    "stereo_vu": "stereo_vu",
    "vu": "stereo_vu",
    "led": "stereo_vu",
    "meters": "stereo_vu",
}

BACKROOMS_THEME_KEYS = ("backrooms", "backroom", "liminal", "vhs", "found_footage", "yellow_rooms")

_CH_COLS = [
    (0, 235, 255),   # Cyan
    (55, 255, 145),  # Emerald
    (255, 195, 45),  # Amber
    (255, 90, 210),  # Magenta
    (135, 155, 255), # Periwinkle
    (255, 120, 70),  # Coral
]

_FONT_CACHE = {}


def normalize_bottom_bar_mode(mode) -> str:
    """Normalizes CLI/config bottom-bar mode name to canonical identifier."""
    key = str(mode or "cycle").strip().lower().replace("-", "_")
    return BOTTOM_BAR_ALIASES.get(key, "cycle")


def _find_mono_font_path(bold=True):
    cache_key = ("mono_bold" if bold else "mono_reg")
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]

    direct = [
        "/usr/share/fonts/google-noto/NotoSansMono-Bold.ttf" if bold else "/usr/share/fonts/google-noto/NotoSansMono-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "C:\\Windows\\Fonts\\consolab.ttf" if bold else "C:\\Windows\\Fonts\\consola.ttf",
    ]
    for p in direct:
        if os.path.exists(p):
            _FONT_CACHE[cache_key] = p
            return p

    # Fallback recursive search on Linux/macOS
    found = []
    for root in ("/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.local/share/fonts")):
        if os.path.isdir(root):
            found.extend(glob.glob(os.path.join(root, "**", "*.ttf"), recursive=True))
    kws = ("Mono-Bold", "MonoBold", "Mono-B", "Mono", "Bold") if bold else ("Mono-Regular", "Mono", "Sans")
    for kw in kws:
        for p in found:
            if kw.lower() in os.path.basename(p).lower():
                _FONT_CACHE[cache_key] = p
                return p

    _FONT_CACHE[cache_key] = None
    return None


def _load_font(size: int, bold: bool = True):
    size = max(8, int(size))
    p = _find_mono_font_path(bold=bold)
    if p:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def is_backrooms_theme(theme_name: str) -> bool:
    tn = str(theme_name or "").lower()
    return any(k in tn for k in BACKROOMS_THEME_KEYS)


def build_bottom_bar_schedule(timeline, total_dur: float, max_overlay_time=None, bottom_bar_mode: str = "cycle"):
    """
    Assigns active time windows [(t_start, t_end, mode), ...] for the bottom bar.
    In 'cycle' mode, rotates through all 5 visualizers across timeline segments
    (or every ~12s if a single long segment exceeds 18s).
    """
    mode_norm = normalize_bottom_bar_mode(bottom_bar_mode)
    t_cap = float(total_dur if max_overlay_time is None else min(total_dur, max_overlay_time))
    if t_cap <= 0.05:
        return []

    if mode_norm != "cycle":
        return [(0.0, t_cap, mode_norm)]

    segs = []
    for seg in (timeline or []):
        ts = max(0.0, float(seg.get("start_time", 0.0)))
        te = min(t_cap, float(seg.get("end_time", ts + float(seg.get("duration", 0.0)))))
        if te > ts + 0.15:
            segs.append((ts, te))

    if not segs:
        segs = [(0.0, t_cap)]

    # If a single segment is very long (e.g. no MIDI cuts), subdivide every ~12s so modes still rotate
    sub_segs = []
    for ts, te in segs:
        if len(segs) <= 2 and (te - ts) >= 18.0:
            cur = ts
            step = 12.0
            while cur < te - 0.2:
                nxt = min(te, cur + step)
                sub_segs.append((cur, nxt))
                cur = nxt
        else:
            sub_segs.append((ts, te))

    schedule = []
    for idx, (ts, te) in enumerate(sub_segs):
        m = BOTTOM_BAR_MODES[idx % len(BOTTOM_BAR_MODES)]
        schedule.append((round(ts, 3), round(te, 3), m))
    return schedule


def build_bottom_bar_enable_exprs(timeline, total_dur: float, max_overlay_time=None, bottom_bar_mode: str = "cycle"):
    """
    Returns (enable_expr_by_mode, intervals_by_mode, schedule):
      - enable_expr_by_mode: dict mapping mode -> FFmpeg enable expression string (or "0")
      - intervals_by_mode: dict mapping mode -> list of (t_start, t_end)
      - schedule: list of (t_start, t_end, mode)
    """
    schedule = build_bottom_bar_schedule(timeline, total_dur, max_overlay_time=max_overlay_time, bottom_bar_mode=bottom_bar_mode)
    intervals_by_mode = {m: [] for m in BOTTOM_BAR_MODES}
    for ts, te, m in schedule:
        intervals_by_mode[m].append((ts, te))

    exprs = {}
    for m, ivs in intervals_by_mode.items():
        if not ivs:
            exprs[m] = "0"
        elif len(ivs) == 1 and ivs[0][0] <= 0.001:
            exprs[m] = f"lt(t,{ivs[0][1]:.3f})"
        else:
            parts = [f"between(t,{ts:.3f},{te:.3f})" for ts, te in ivs]
            exprs[m] = "+".join(parts)
    return exprs, intervals_by_mode, schedule


def build_backrooms_vhs_enable_expr(timeline, total_dur: float, max_overlay_time=None, theme_profile=None):
    """
    Builds an FFmpeg enable expression and active intervals for the Backrooms VHS
    camcorder OSD overlay so it appears ONLY on backrooms segments.
    """
    t_cap = float(total_dur if max_overlay_time is None else min(total_dur, max_overlay_time))
    if t_cap <= 0.05:
        return "0", []

    prof_is_br = is_backrooms_theme(getattr(theme_profile, "id", "")) if theme_profile else False
    intervals = []
    for seg in (timeline or []):
        seg_theme = seg.get("theme", seg.get("assigned_theme", ""))
        if is_backrooms_theme(seg_theme) or (not seg_theme and prof_is_br):
            ts = max(0.0, float(seg.get("start_time", 0.0)))
            te = min(t_cap, float(seg.get("end_time", ts + float(seg.get("duration", 0.0)))))
            if te > ts + 0.15:
                if intervals and abs(ts - intervals[-1][1]) < 0.05:
                    intervals[-1] = (intervals[-1][0], te)
                else:
                    intervals.append((ts, te))

    if not intervals:
        return "0", []
    if len(intervals) == 1 and intervals[0][0] <= 0.001:
        return f"lt(t,{intervals[0][1]:.3f})", intervals
    return "+".join(f"between(t,{ts:.3f},{te:.3f})" for ts, te in intervals), intervals


def _extract_melodic_midi_notes(midi_analysis, total_dur: float):
    """Extracts sorted list of (start, end, pitch, channel, velocity) excluding drum channel 9."""
    all_n = []
    if midi_analysis is None:
        return all_n
    raw = getattr(midi_analysis, "note_spans", None) or getattr(midi_analysis, "note_events", None) or []
    for ev in raw:
        if isinstance(ev, dict):
            ch = int(ev.get("channel", 0))
            ns = float(ev.get("start", ev.get("time", 0.0)))
            ne = float(ev.get("end", ns + 0.25))
            mp = int(ev.get("note", 60))
            vel = int(ev.get("velocity", 90))
        elif isinstance(ev, (tuple, list)) and len(ev) >= 4:
            if len(ev) >= 5 and float(ev[1]) >= float(ev[0]) - 1e-4 and float(ev[1]) <= total_dur + 10.0:
                ns, ne, mp, vel, ch = float(ev[0]), float(ev[1]), int(ev[2]), int(ev[3]), int(ev[4])
            else:
                ns, ch, mp, vel = float(ev[0]), int(ev[1]), int(ev[2]), int(ev[3])
                ne = ns + 0.28
        else:
            continue
        if ch == 9 or ns > total_dur + 1.0:
            continue
        all_n.append((max(0.0, ns), max(ns + 0.10, min(total_dur + 2.0, ne)), mp, ch, vel))
    all_n.sort(key=lambda x: x[0])
    return all_n


def _load_stereo_audio_float(audio_path: str, total_dur: float, target_sr: int = 22050):
    """
    Loads stereo float32 audio (L, R, sr) cleanly from .wav, .mp3, .flac, etc.
    Uses Python wave for standard PCM WAV when fast, otherwise decodes via FFmpeg pipe.
    """
    if not audio_path or not os.path.exists(audio_path):
        n = max(1, int(total_dur * target_sr))
        z = np.zeros(n, dtype=np.float32)
        return z, z, target_sr

    if audio_path.lower().endswith(".wav"):
        try:
            with wave.open(audio_path, "rb") as wf:
                sr = wf.getframerate()
                nch = wf.getnchannels()
                sw = wf.getsampwidth()
                if sw == 2:
                    n_read = min(wf.getnframes(), int(math.ceil((total_dur + 0.5) * sr)))
                    raw = wf.readframes(n_read)
                    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    if nch >= 2:
                        return arr[0::nch], arr[1::nch], sr
                    return arr, arr, sr
        except Exception:
            pass

    cmd = [
        "ffmpeg", "-nostdin", "-loglevel", "error",
        "-t", f"{total_dur + 0.5:.3f}",
        "-i", os.path.abspath(audio_path),
        "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "2", "-ar", str(target_sr),
        "pipe:1",
    ]
    res = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if res.returncode == 0 and len(res.stdout) >= 8:
        arr = np.frombuffer(res.stdout, dtype=np.float32)
        return arr[0::2], arr[1::2], target_sr

    n = max(1, int(total_dur * target_sr))
    z = np.zeros(n, dtype=np.float32)
    return z, z, target_sr


def _in_intervals(t: float, intervals) -> bool:
    for ts, te in intervals:
        if (ts - 0.15) <= t <= (te + 0.15):
            return True
    return False


def _open_rgba_mov_pipe(out_path: str, width: int, height: int, fps: int):
    cmd = [
        "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgba",
        "-s", f"{width}x{height}", "-r", str(fps),
        "-i", "pipe:0",
        "-c:v", "qtrle", "-pix_fmt", "argb",
        out_path,
    ]
    popen_kwargs = {"start_new_session": True} if os.name != "nt" else {}
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **popen_kwargs)
    register_process(proc)
    return proc


# =========================================================================
# 2. LIVE FFT SPECTRUM BARS (RGBA .mov for bottom letterbox bar)
# =========================================================================
def create_bottom_fft_spectrum_mov(
    width: int,
    height: int,
    total_dur: float,
    audio_path: str,
    out_path: str,
    active_intervals,
    fps: int = 15,
    audio_cache=None,
):
    """Generates a live segmented logarithmic FFT spectrum analyzer RGBA .mov."""
    width = max(64, (int(width) // 2) * 2)
    height = max(16, (int(height) // 2) * 2)
    fps = max(10, min(20, int(fps)))

    ch_l, ch_r, sr = audio_cache if audio_cache is not None else _load_stereo_audio_float(audio_path, total_dur)
    mono = 0.5 * (ch_l + ch_r) if len(ch_l) == len(ch_r) else ch_l
    n_samples = len(mono)

    show_scale = (height >= 42 and width >= 360)
    spec_y0 = 2
    spec_y1 = height - (14 if show_scale else 2)
    spec_h = max(8, spec_y1 - spec_y0)

    n_bars = max(24, min(76, width // 14))
    bar_step = width / float(n_bars)
    bar_w = max(2, int(bar_step * 0.72))

    n_fft = 2048
    win = np.hanning(n_fft).astype(np.float32)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / float(sr))
    f_edges = np.geomspace(36.0, min(16500.0, sr * 0.48), n_bars + 1)
    bin_masks = []
    for i in range(n_bars):
        idx = np.where((freqs >= f_edges[i]) & (freqs < f_edges[i + 1]))[0]
        if len(idx) == 0:
            nearest = int(np.argmin(np.abs(freqs - 0.5 * (f_edges[i] + f_edges[i + 1]))))
            idx = np.array([nearest], dtype=np.int64)
        bin_masks.append(idx)

    # Precompute static background (gridlines + Hz scale)
    bg_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    dbg = ImageDraw.Draw(bg_img, "RGBA")
    for frac in (0.33, 0.66):
        gy = int(spec_y1 - frac * spec_h)
        dbg.line([(0, gy), (width - 1, gy)], fill=(255, 255, 255, 18), width=1)
    if show_scale:
        f_scale = _load_font(max(9, min(11, int(height * 0.16))), bold=True)
        for lbl, f_hz in [("60Hz", 60), ("125Hz", 125), ("250Hz", 250), ("500Hz", 500), ("1kHz", 1000), ("2kHz", 2000), ("4kHz", 4000), ("8kHz", 8000), ("16kHz", 16000)]:
            if f_hz > f_edges[-1]:
                continue
            u_f = math.log(f_hz / 36.0) / math.log(f_edges[-1] / 36.0)
            fx = int(u_f * width)
            lw = dbg.textlength(lbl, font=f_scale)
            dbg.text((max(2, min(width - lw - 2, fx - lw / 2)), height - 12), lbl, font=f_scale, fill=(135, 160, 185, 210))

    # Precompute bar colors across frequency gradient
    bar_cols = []
    for i in range(n_bars):
        u = i / float(max(1, n_bars - 1))
        if u < 0.35:
            t = u / 0.35
            col = (0, int(215 + 40 * t), int(255 - 110 * t))
        elif u < 0.70:
            t = (u - 0.35) / 0.35
            col = (int(255 * t), int(255 - 40 * t), int(145 - 125 * t))
        else:
            t = (u - 0.70) / 0.30
            col = (255, int(215 - 165 * t), int(20 + 140 * t))
        bar_cols.append(col)

    seg_h = max(2, min(4, spec_h // 11))
    seg_gap = 1 if seg_h <= 2 else 2

    blank_bytes = bytes(width * height * 4)
    n_frames = max(1, int(math.ceil(total_dur * fps)))
    smooth = np.zeros(n_bars, dtype=np.float32)
    peaks = np.zeros(n_bars, dtype=np.float32)

    proc = _open_rgba_mov_pipe(out_path, width, height, fps)
    try:
        for fi in range(n_frames):
            t_sec = fi / float(fps)
            if not _in_intervals(t_sec, active_intervals):
                proc.stdin.write(blank_bytes)
                continue

            center = int(t_sec * sr)
            s0 = max(0, min(max(0, n_samples - n_fft), center - n_fft // 2))
            chunk = mono[s0:s0 + n_fft]
            if len(chunk) < n_fft:
                chunk = np.pad(chunk, (0, n_fft - len(chunk)))
            mag = np.abs(np.fft.rfft(chunk * win))

            for i in range(n_bars):
                v = float(np.max(mag[bin_masks[i]]))
                tilt = 1.0 + 1.15 * (i / float(n_bars))
                lv = min(1.0, ((v * tilt) / 120.0) ** 0.44)
                # Fast attack, smooth studio release
                if lv >= smooth[i]:
                    smooth[i] = 0.72 * lv + 0.28 * smooth[i]
                else:
                    smooth[i] = 0.25 * lv + 0.75 * smooth[i]
                if smooth[i] >= peaks[i]:
                    peaks[i] = smooth[i]
                else:
                    peaks[i] = max(smooth[i], peaks[i] - 0.022)

            frame = bg_img.copy()
            d = ImageDraw.Draw(frame, "RGBA")
            for i in range(n_bars):
                v = max(0.05, float(smooth[i]))
                bx0 = int(i * bar_step)
                bx1 = bx0 + bar_w
                bh = max(2, int(v * spec_h))
                col = bar_cols[i]
                y_cur = spec_y1
                while y_cur - seg_h >= spec_y1 - bh:
                    frac_h = (spec_y1 - y_cur) / float(max(1, spec_h))
                    alpha = int(175 + 75 * frac_h)
                    d.rectangle([bx0, y_cur - seg_h, bx1, y_cur - 1], fill=(col[0], col[1], col[2], alpha))
                    y_cur -= (seg_h + seg_gap)
                pk_y = max(spec_y0 + 1, int(spec_y1 - max(v, float(peaks[i])) * spec_h))
                d.rectangle([bx0, pk_y - 2, bx1, pk_y], fill=(245, 252, 255, 235))

            proc.stdin.write(frame.tobytes())
    finally:
        try:
            proc.stdin.close()
            proc.wait()
        finally:
            unregister_process(proc)
    return out_path, fps


# =========================================================================
# 3. HORIZONTAL MIDI PIANO ROLL (Ultra-fast scrolling strip + static frame)
# =========================================================================
def create_bottom_piano_roll_assets(
    width: int,
    height: int,
    total_dur: float,
    midi_analysis,
    strip_path: str,
    frame_path: str,
):
    """
    Pre-renders a wide horizontal scrolling MIDI piano-roll strip PNG plus a static
    foreground frame (mini vertical left keyboard + border + center playhead).
    Returns (pps, playhead_x_offset).
    """
    width = max(72, (int(width) // 2) * 2)
    height = max(18, (int(height) // 2) * 2)

    notes = _extract_melodic_midi_notes(midi_analysis, total_dur)
    bpm = max(40.0, float(getattr(midi_analysis, "bpm", 120.0) or 120.0)) if midi_analysis else 120.0
    beat_dur = 60.0 / bpm

    kb_w = max(10, min(26, int(width * 0.022)))
    pr_x0 = kb_w + 2
    pr_w = max(32, width - pr_x0)
    pr_y0, pr_y1 = 2, height - 2
    pr_h = max(12, pr_y1 - pr_y0)

    # Smooth scrolling speed capped so strip width stays fast and within PIL/FFmpeg limits
    win_sec = 8.0
    pps = max(18, min(int(pr_w / win_sec), int(26000 / max(1.0, total_dur))))
    ph_x = pr_x0 + pr_w // 2
    strip_w = max(width + 64, int(round(total_dur * pps)) + width + 64)

    pitches = [n[2] for n in notes] or [48, 72]
    p_min = max(24, min(pitches) - 2)
    p_max = min(108, max(pitches) + 2)
    if p_max - p_min < 24:
        mid_p = (p_min + p_max) // 2
        p_min, p_max = mid_p - 12, mid_p + 12
    n_keys = max(12, p_max - p_min + 1)
    key_h = pr_h / float(n_keys)

    # 1. Wide scrolling note strip (note at time t=0 aligns right under playhead ph_x)
    strip = Image.new("RGBA", (strip_w, height), (0, 0, 0, 0))
    ds = ImageDraw.Draw(strip, "RGBA")

    # Vertical beat / bar grid lines across full song
    bt = 0.0
    b_idx = 0
    while bt <= total_dur + win_sec:
        bx = int(round(ph_x + bt * pps))
        if 0 <= bx < strip_w:
            is_bar = (b_idx % 4 == 0)
            ds.line([(bx, pr_y0), (bx, pr_y1)], fill=(255, 255, 255, 36 if is_bar else 14), width=1)
        bt += beat_dur
        b_idx += 1

    # Horizontal MIDI note bars (color-varied by channel or octave if single-channel)
    uniq_chs = {n[3] for n in notes}
    use_octave_col = (len(uniq_chs) <= 1)
    for ns, ne, p, ch, vel in notes:
        nx0 = int(round(ph_x + ns * pps))
        nx1 = max(nx0 + 3, int(round(ph_x + ne * pps)))
        if nx0 >= strip_w or nx1 <= 0:
            continue
        ny1 = pr_y1 - (p - p_min) * key_h
        ny0 = ny1 - max(2.5, key_h * 0.90)
        col = _CH_COLS[((p // 12) if use_octave_col else ch) % len(_CH_COLS)]
        alpha = max(165, min(245, int(155 + (vel / 127.0) * 90)))
        if (ny1 - ny0) >= 4.0 and (nx1 - nx0) >= 5:
            ds.rounded_rectangle([nx0, ny0, nx1, ny1], radius=2, fill=(col[0], col[1], col[2], alpha), outline=(255, 255, 255, 90))
        else:
            ds.rectangle([nx0, ny0, nx1, ny1], fill=(col[0], col[1], col[2], alpha))

    strip.save(strip_path)

    # 2. Static foreground frame (mini vertical keyboard on left + octave rules + playhead + border)
    frame = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    df = ImageDraw.Draw(frame, "RGBA")
    # Opaque backing under left keyboard so scrolling notes cleanly disappear behind the keys
    df.rectangle([0, 0, pr_x0, height], fill=(10, 14, 22, 255))
    BLACK_PCS = {1, 3, 6, 8, 10}
    for p in range(p_min, p_max + 1):
        ky1 = pr_y1 - (p - p_min) * key_h
        ky0 = ky1 - key_h
        if (p % 12) in BLACK_PCS:
            df.rectangle([1, ky0, int(kb_w * 0.65), ky1], fill=(22, 26, 36, 255))
            df.rectangle([int(kb_w * 0.65), ky0, kb_w, ky1], fill=(180, 190, 205, 255))
        else:
            df.rectangle([1, ky0, kb_w, max(ky0, ky1 - 0.5)], fill=(228, 234, 245, 255))
        if (p % 12) == 0:
            df.line([(pr_x0, ky1), (width - 1, ky1)], fill=(0, 200, 255, 42), width=1)

    df.line([(ph_x, pr_y0), (ph_x, pr_y1)], fill=(255, 255, 255, 235), width=2)
    df.rectangle([0, 0, width - 1, height - 1], outline=(0, 200, 255, 85), width=1)
    frame.save(frame_path)
    return pps, ph_x


# =========================================================================
# 4. SCROLLING MUSICAL SCORE / STAVE (Ultra-fast scrolling strip + clef frame)
# =========================================================================
def create_bottom_musical_score_assets(
    width: int,
    height: int,
    total_dur: float,
    midi_analysis,
    strip_path: str,
    frame_path: str,
):
    """
    Pre-renders a wide scrolling 5-line musical stave note strip PNG plus a static
    foreground frame (5 staff lines, stylized treble clef, glowing playhead cursor).
    Returns (pps, playhead_x_offset).
    """
    width = max(72, (int(width) // 2) * 2)
    height = max(18, (int(height) // 2) * 2)

    notes = _extract_melodic_midi_notes(midi_analysis, total_dur)
    bpm = max(40.0, float(getattr(midi_analysis, "bpm", 120.0) or 120.0)) if midi_analysis else 120.0
    beat_dur = 60.0 / bpm
    bar_dur = beat_dur * 4.0

    clef_zone_w = max(20, min(46, int(width * 0.042)))
    score_w = max(32, width - clef_zone_w)
    ph_x = clef_zone_w + int(score_w * 0.35)

    win_sec = 6.5
    pps = max(20, min(int(score_w / win_sec), int(26000 / max(1.0, total_dur))))
    strip_w = max(width + 64, int(round(total_dur * pps)) + width + 64)

    st_mid = height // 2 + 1
    line_sp = max(3, min(9, int(height * 0.14)))

    DIATONIC = {0: 0, 1: 0, 2: 1, 3: 1, 4: 2, 5: 3, 6: 3, 7: 4, 8: 4, 9: 5, 10: 5, 11: 6}
    SHARPS = {1, 3, 6, 8, 10}
    ref_step = 4 * 7 + 6  # B4 (center line of treble clef)

    def _midi_to_diatonic(mp):
        while mp < 55:
            mp += 12
        while mp > 84:
            mp -= 12
        octv = mp // 12 - 1
        return octv * 7 + DIATONIC[mp % 12], (mp % 12) in SHARPS

    strip = Image.new("RGBA", (strip_w, height), (0, 0, 0, 0))
    ds = ImageDraw.Draw(strip, "RGBA")

    # Measure barlines across full song
    bt_m = 0.0
    while bt_m <= total_dur + win_sec:
        mx = int(round(ph_x + bt_m * pps))
        if 0 <= mx < strip_w:
            ds.line([(mx, st_mid - 2 * line_sp), (mx, st_mid + 2 * line_sp)], fill=(20, 20, 20, 210), width=1)
        bt_m += bar_dur

    rx = max(2.2, line_sp * 0.54)
    ry = max(1.8, line_sp * 0.40)
    stem_len = max(8, int(line_sp * 2.3))
    f_acc = _load_font(max(8, int(line_sp * 1.15)), bold=True) if line_sp >= 6 else None

    note_col = (0, 0, 0, 255)
    ledger_col = (20, 20, 20, 230)

    for ns, ne, p, ch, vel in notes:
        nx = ph_x + ns * pps
        if nx < 0 or nx >= strip_w - 8:
            continue
        step, is_sharp = _midi_to_diatonic(p)
        dy_steps = step - ref_step
        ny = st_mid - dy_steps * (line_sp * 0.5)
        ny = max(ry + 2, min(height - ry - 2, ny))
        dur_n = ne - ns

        # Ledger lines
        if dy_steps <= -6:
            for ls in range(-6, dy_steps - 1, -2):
                ly = st_mid - ls * (line_sp * 0.5)
                ds.line([(nx - rx - 2, ly), (nx + rx + 2, ly)], fill=ledger_col, width=1)
        elif dy_steps >= 6:
            for ls in range(6, dy_steps + 1, 2):
                ly = st_mid - ls * (line_sp * 0.5)
                ds.line([(nx - rx - 2, ly), (nx + rx + 2, ly)], fill=ledger_col, width=1)

        if dur_n >= beat_dur * 0.95:
            ds.ellipse([nx - rx, ny - ry, nx + rx, ny + ry], fill=(255, 255, 255, 255), outline=note_col, width=max(1, int(ry * 0.5)))
        else:
            ds.ellipse([nx - rx, ny - ry, nx + rx, ny + ry], fill=note_col)

        sw = 2 if line_sp >= 6 else 1
        if dy_steps < 0:
            ds.line([(nx + rx - 1, ny), (nx + rx - 1, max(2, ny - stem_len))], fill=note_col, width=sw)
            if dur_n < beat_dur * 0.65 and line_sp >= 5:
                ds.line([(nx + rx - 1, max(2, ny - stem_len)), (nx + rx + 5, max(4, ny - stem_len + 6))], fill=note_col, width=sw)
        else:
            ds.line([(nx - rx + 1, ny), (nx - rx + 1, min(height - 2, ny + stem_len))], fill=note_col, width=sw)
            if dur_n < beat_dur * 0.65 and line_sp >= 5:
                ds.line([(nx - rx + 1, min(height - 2, ny + stem_len)), (nx - rx + 7, min(height - 4, ny + stem_len - 6))], fill=note_col, width=sw)

        if is_sharp and f_acc is not None:
            ds.text((nx - rx - 8, ny - ry - 2), "#", font=f_acc, fill=note_col)

    strip.save(strip_path)

    # Static foreground frame: 5 horizontal staff lines, clef box mask, clef emblem, playhead
    frame = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    df = ImageDraw.Draw(frame, "RGBA")
    # Opaque white mask behind clef so scrolling notes cleanly exit at the clef divider
    df.rectangle([0, 0, clef_zone_w, height], fill=(255, 255, 255, 255))
    for li in range(-2, 3):
        ly = st_mid + li * line_sp
        df.line([(4, ly), (width - 4, ly)], fill=(20, 20, 20, 215), width=1)

    cx = clef_zone_w // 2
    s_c = line_sp / 9.0
    clef_col = (0, 0, 0, 255)
    df.line([(cx, int(st_mid - 26 * s_c)), (cx, int(st_mid + 24 * s_c))], fill=clef_col, width=2 if line_sp >= 5 else 1)
    df.arc([int(cx - 8 * s_c), int(st_mid - 25 * s_c), int(cx + 7 * s_c), int(st_mid - 4 * s_c)], 250, 95, fill=clef_col, width=2 if line_sp >= 5 else 1)
    df.arc([int(cx - 11 * s_c), int(st_mid - 6 * s_c), int(cx + 11 * s_c), int(st_mid + 16 * s_c)], 170, 410, fill=clef_col, width=2 if line_sp >= 5 else 1)
    df.ellipse([int(cx - 4 * s_c), int(st_mid + 20 * s_c), int(cx + 1 * s_c), int(st_mid + 25 * s_c)], fill=clef_col)
    df.line([(clef_zone_w, st_mid - 2 * line_sp), (clef_zone_w, st_mid + 2 * line_sp)], fill=(20, 20, 20, 220), width=1)

    df.rectangle([ph_x - 1, 2, ph_x + 1, height - 2], fill=(210, 35, 35, 215))
    df.rectangle([0, 0, width - 1, height - 1], outline=(40, 40, 40, 180), width=1)
    frame.save(frame_path)
    return pps, ph_x


# =========================================================================
# 5. STEREO LED / VU LEVEL METERS (RGBA .mov for bottom letterbox bar)
# =========================================================================
def create_bottom_stereo_vu_mov(
    width: int,
    height: int,
    total_dur: float,
    audio_path: str,
    out_path: str,
    active_intervals,
    fps: int = 15,
    audio_cache=None,
):
    """Generates dual horizontal L/R segmented studio LED level meters RGBA .mov."""
    width = max(64, (int(width) // 2) * 2)
    height = max(16, (int(height) // 2) * 2)
    fps = max(10, min(20, int(fps)))

    ch_l, ch_r, sr = audio_cache if audio_cache is not None else _load_stereo_audio_float(audio_path, total_dur)
    n_samples = min(len(ch_l), len(ch_r))
    win_n = max(128, int(sr * 0.065))

    show_scale = (height >= 42 and width >= 340)
    lbl_pad = max(18, min(32, int(width * 0.028)))
    vu_x0 = lbl_pad
    vu_x1 = width - 8
    vu_w = max(32, vu_x1 - vu_x0)

    n_leds = max(20, min(56, vu_w // 18))
    led_step = vu_w / float(n_leds)
    led_w = max(2, int(led_step * 0.74))

    if show_scale:
        led_h = max(6, int((height - 22) * 0.44))
        ly_top = 4
        ly_bot = height - 4 - led_h
    else:
        led_h = max(4, int((height - 8) * 0.46))
        ly_top = 2
        ly_bot = height - 2 - led_h

    # Static background: dark frame + L/R labels + center dB scale
    bg_img = Image.new("RGBA", (width, height), (10, 13, 20, 230))
    dbg = ImageDraw.Draw(bg_img, "RGBA")
    dbg.rectangle([0, 0, width - 1, height - 1], outline=(0, 200, 255, 70), width=1)
    f_lr = _load_font(max(9, min(15, led_h)), bold=True)
    dbg.text((max(4, lbl_pad // 3), ly_top + max(0, (led_h - 14) // 2)), "L", font=f_lr, fill=(0, 235, 255, 240))
    dbg.text((max(4, lbl_pad // 3), ly_bot + max(0, (led_h - 14) // 2)), "R", font=f_lr, fill=(0, 235, 255, 240))

    if show_scale:
        f_scale = _load_font(max(8, min(10, int(height * 0.15))), bold=True)
        scale_y = ly_top + led_h + max(1, (ly_bot - (ly_top + led_h) - 10) // 2)
        for db_mark in (-48, -36, -24, -18, -12, -9, -6, -3, 0):
            u_m = (db_mark + 48.0) / 48.0
            mx = int(vu_x0 + u_m * vu_w)
            lbl = "0dB" if db_mark == 0 else f"{db_mark}"
            lw = dbg.textlength(lbl, font=f_scale)
            col_m = (255, 85, 85, 235) if db_mark >= -3 else ((255, 210, 80, 220) if db_mark >= -9 else (145, 175, 200, 210))
            dbg.text((max(vu_x0, min(vu_x1 - lw, mx - lw / 2)), scale_y), lbl, font=f_scale, fill=col_m)

    # Precompute LED colors & geometry
    leds_meta = []
    for i in range(n_leds):
        u = i / float(max(1, n_leds - 1))
        led_db = -48.0 + u * 48.0
        lx0 = int(vu_x0 + i * led_step)
        lx1 = lx0 + led_w
        if led_db < -12.0:
            on_col = (25, 235, 135)
        elif led_db < -6.0:
            on_col = (195, 245, 45)
        elif led_db < -3.0:
            on_col = (255, 165, 20)
        else:
            on_col = (255, 45, 55)
        dim_col = (on_col[0] // 8 + 12, on_col[1] // 8 + 14, on_col[2] // 8 + 18, 200)
        leds_meta.append((led_db, lx0, lx1, on_col, dim_col))

    # Draw unlit LED housings onto static bg once
    for _, lx0, lx1, _, dim_col in leds_meta:
        dbg.rounded_rectangle([lx0, ly_top, lx1, ly_top + led_h], radius=2 if led_h >= 8 else 1, fill=dim_col)
        dbg.rounded_rectangle([lx0, ly_bot, lx1, ly_bot + led_h], radius=2 if led_h >= 8 else 1, fill=dim_col)

    blank_bytes = bytes(width * height * 4)
    n_frames = max(1, int(math.ceil(total_dur * fps)))
    sm_l, sm_r = -48.0, -48.0
    pk_l, pk_r = -48.0, -48.0
    db_step = 48.0 / float(max(1, n_leds))

    proc = _open_rgba_mov_pipe(out_path, width, height, fps)
    try:
        for fi in range(n_frames):
            t_sec = fi / float(fps)
            if not _in_intervals(t_sec, active_intervals):
                proc.stdin.write(blank_bytes)
                continue

            c_i = int(t_sec * sr)
            s0 = max(0, min(max(0, n_samples - win_n), c_i - win_n // 2))
            seg_l = ch_l[s0:s0 + win_n]
            seg_r = ch_r[s0:s0 + win_n]
            rms_l = float(np.sqrt(np.mean(seg_l ** 2) + 1e-10)) if len(seg_l) else 1e-5
            rms_r = float(np.sqrt(np.mean(seg_r ** 2) + 1e-10)) if len(seg_r) else 1e-5
            db_l = max(-48.0, min(0.0, 20.0 * math.log10(rms_l * 2.1 + 1e-9)))
            db_r = max(-48.0, min(0.0, 20.0 * math.log10(rms_r * 2.1 + 1e-9)))

            sm_l = (0.78 * db_l + 0.22 * sm_l) if db_l >= sm_l else (0.28 * db_l + 0.72 * sm_l)
            sm_r = (0.78 * db_r + 0.22 * sm_r) if db_r >= sm_r else (0.28 * db_r + 0.72 * sm_r)
            pk_l = sm_l if sm_l >= pk_l else max(sm_l, pk_l - 0.85)
            pk_r = sm_r if sm_r >= pk_r else max(sm_r, pk_r - 0.85)

            frame = bg_img.copy()
            d = ImageDraw.Draw(frame, "RGBA")
            rad = 2 if led_h >= 8 else 1
            for led_db, lx0, lx1, on_col, _ in leds_meta:
                if led_db <= sm_l:
                    d.rounded_rectangle([lx0, ly_top, lx1, ly_top + led_h], radius=rad, fill=(on_col[0], on_col[1], on_col[2], 245))
                elif pk_l > -46.0 and abs(led_db - pk_l) < db_step * 0.85:
                    d.rounded_rectangle([lx0, ly_top, lx1, ly_top + led_h], radius=rad, fill=(255, 255, 255, 240), outline=(on_col[0], on_col[1], on_col[2], 255))

                if led_db <= sm_r:
                    d.rounded_rectangle([lx0, ly_bot, lx1, ly_bot + led_h], radius=rad, fill=(on_col[0], on_col[1], on_col[2], 245))
                elif pk_r > -46.0 and abs(led_db - pk_r) < db_step * 0.85:
                    d.rounded_rectangle([lx0, ly_bot, lx1, ly_bot + led_h], radius=rad, fill=(255, 255, 255, 240), outline=(on_col[0], on_col[1], on_col[2], 255))

            proc.stdin.write(frame.tobytes())
    finally:
        try:
            proc.stdin.close()
            proc.wait()
        finally:
            unregister_process(proc)
    return out_path, fps


# =========================================================================
# 6. BACKROOMS VHS CAMCORDER STATUS OVERLAY (RGBA .mov over main viewport)
# =========================================================================
def create_backrooms_vhs_osd_mov(
    video_w: int,
    video_h: int,
    total_dur: float,
    out_path: str,
    active_intervals,
    top_inset: int = 0,
    bot_inset: int = 0,
    fps: int = 2,
    seed: int = 1996,
    pixel_rom: bool = False,
    include_scanlines: bool = True,
):
    """
    Renders a 2-fps transparent 1990s VHS camcorder status overlay (.mov) inside the
    main 3D viewport (between top_inset and video_h - bot_inset) for Backrooms segments.
    Includes PLAY + vector triangle, ticking SP tape counter, blinking red REC + battery,
    HI-FI CH1/2, ticking 1996 clock/date stamp, AUTO TRK, and optional scanlines.
    When `pixel_rom=True`, renders on a low-res thresholded character-ROM grid and
    nearest-neighbor upscales so downstream `ntsc_vhs` degrades authentic blocky OSD glyphs.
    """
    video_w = max(160, (int(video_w) // 2) * 2)
    video_h = max(100, (int(video_h) // 2) * 2)
    fps = max(1, min(4, int(fps)))

    rom_div = max(1, min(3, int(round(video_h / 360.0)))) if pixel_rom else 1
    draw_w = max(160, int(round(video_w / float(rom_div))))
    draw_h = max(100, int(round(video_h / float(rom_div))))

    scale = draw_h / 720.0
    sz_lg = max(9, int(round(30 * scale)))
    sz_md = max(8, int(round(22 * scale)))
    f_lg = _load_font(sz_lg, bold=True)
    f_md = _load_font(sz_md, bold=True)

    d_top_inset = int(round(top_inset / float(rom_div)))
    d_bot_inset = int(round(bot_inset / float(rom_div)))
    vp_top = d_top_inset + max(6, int(round(22 * scale)))
    vp_bot = (draw_h - d_bot_inset) - max(6, int(round(24 * scale)))
    vp_l = max(8, int(round(38 * scale)))
    vp_r = draw_w - vp_l
    out_px = max(1, int(round(2 * scale)))

    # Subtle VHS scanlines inside viewport (only when used without native ntsc_vhs)
    base_scan = Image.new("RGBA", (video_w, video_h), (0, 0, 0, 0))
    if include_scanlines and video_h >= 360:
        ds = ImageDraw.Draw(base_scan, "RGBA")
        step_s = max(3, int(round(4 * (video_h / 720.0))))
        for sy in range(int(top_inset) + 2, int(video_h - bot_inset), step_s):
            ds.line([(0, sy), (video_w, sy)], fill=(0, 0, 0, 24), width=1)

    # Deterministic 1990s camcorder start clock offset (02:14:xx AM, JUN 14 1996)
    base_clock_sec = 2 * 3600 + 14 * 60 + (abs(int(seed)) % 45)
    base_tape_sec = 60 + (abs(int(seed)) % 55)

    blank_bytes = bytes(video_w * video_h * 4)
    n_frames = max(1, int(math.ceil(total_dur * fps)))

    proc = _open_rgba_mov_pipe(out_path, video_w, video_h, fps)
    try:
        for fi in range(n_frames):
            t_sec = fi / float(fps)
            if not _in_intervals(t_sec, active_intervals):
                proc.stdin.write(blank_bytes)
                continue

            osd = Image.new("RGBA", (draw_w, draw_h), (0, 0, 0, 0))
            do = ImageDraw.Draw(osd, "RGBA")

            def _vhs_txt(xy, txt, font, fill=(244, 248, 244, 248)):
                x, y = xy
                for ox, oy in ((-out_px, 0), (out_px, 0), (0, -out_px), (0, out_px), (out_px, out_px)):
                    do.text((x + ox, y + oy), txt, font=font, fill=(8, 10, 8, 235))
                do.text((x, y), txt, font=font, fill=fill)

            # Top-left: PLAY + vector triangle + ticking SP tape counter
            _vhs_txt((vp_l, vp_top), "PLAY", f_lg)
            pw = do.textlength("PLAY", font=f_lg)
            tri_x = vp_l + pw + max(4, int(round(14 * scale)))
            tri_y = vp_top + max(1, int(round(4 * scale)))
            tri_w = max(6, int(round(20 * scale)))
            tri_h = max(7, int(round(24 * scale)))
            tri_pts = [(tri_x, tri_y), (tri_x + tri_w, tri_y + tri_h // 2), (tri_x, tri_y + tri_h)]
            do.polygon([(x + out_px, y + out_px) for x, y in tri_pts], fill=(8, 10, 8, 235))
            do.polygon(tri_pts, fill=(244, 248, 244, 248), outline=(8, 10, 8, 235))

            tape_s = int(base_tape_sec + t_sec)
            th, rem = divmod(tape_s, 3600)
            tm, ts = divmod(rem, 60)
            _vhs_txt((vp_l, vp_top + max(11, int(round(40 * scale)))), f"SP   {th}:{tm:02d}:{ts:02d}", f_md, fill=(235, 242, 235, 242))

            # Top-right: blinking red REC dot + REC + battery icon + HI-FI CH1/2
            bat_w = max(16, int(round(54 * scale)))
            bat_h = max(8, int(round(24 * scale)))
            bat_x1 = vp_r
            bat_x0 = bat_x1 - bat_w
            bat_y0 = vp_top + max(1, int(round(4 * scale)))
            bat_y1 = bat_y0 + bat_h
            bw_line = max(1, int(round(2 * scale)))
            do.rectangle([bat_x0 - bw_line, bat_y0 - bw_line, bat_x1 + bw_line, bat_y1 + bw_line], outline=(8, 10, 8, 235), width=bw_line + 1)
            do.rectangle([bat_x0, bat_y0, bat_x1, bat_y1], outline=(244, 248, 244, 248), width=bw_line)
            nub_w = max(2, int(round(6 * scale)))
            nub_pad = max(1, int(round(6 * scale)))
            do.rectangle([bat_x1, bat_y0 + nub_pad, bat_x1 + nub_w, bat_y1 - nub_pad], fill=(244, 248, 244, 248))
            # Battery drains smoothly from 3 bars -> 2 bars -> 1 bar near the final third
            bars_on = 3 if t_sec < total_dur * 0.55 else (2 if t_sec < total_dur * 0.85 else 1)
            for bi in range(bars_on):
                bx = bat_x0 + max(2, int(round(6 * scale))) + bi * max(4, int(round(15 * scale)))
                bw_seg = max(2, int(round(10 * scale)))
                pad_v = max(1, int(round(5 * scale)))
                do.rectangle([bx, bat_y0 + pad_v, min(bat_x1 - 1, bx + bw_seg), bat_y1 - pad_v], fill=(244, 248, 244, 248))

            rw = do.textlength("REC", font=f_lg)
            rec_x = bat_x0 - rw - max(6, int(round(22 * scale)))
            dot_d = max(6, int(round(18 * scale)))
            dot_x1 = rec_x - max(3, int(round(10 * scale)))
            dot_x0 = dot_x1 - dot_d
            dot_y0 = vp_top + max(2, int(round(7 * scale)))
            # Blinking red REC indicator at 1 Hz
            if (fi % 2) == 0:
                do.ellipse([dot_x0, dot_y0, dot_x1, dot_y0 + dot_d], fill=(245, 42, 42, 250), outline=(10, 10, 10, 235), width=bw_line)
            _vhs_txt((rec_x, vp_top), "REC", f_lg)

            hf_txt = "HI-FI  CH1/2"
            hfw = do.textlength(hf_txt, font=f_md)
            _vhs_txt((vp_r - hfw, vp_top + max(11, int(round(40 * scale)))), hf_txt, f_md, fill=(232, 238, 232, 238))

            # Bottom-left: ticking 1990s VCR clock + date stamp
            clk_s = int(base_clock_sec + t_sec)
            ch_h, rem_c = divmod(clk_s, 3600)
            cm_m, cs_s = divmod(rem_c, 60)
            _vhs_txt((vp_l, vp_bot - max(20, int(round(68 * scale)))), f"{ch_h:02d}:{cm_m:02d}:{cs_s:02d} AM", f_lg)
            _vhs_txt((vp_l, vp_bot - max(9, int(round(32 * scale)))), "JUN 14 1996", f_lg)

            # Bottom-right: AUTO TRK
            trk_txt = "AUTO TRK"
            tw_v = do.textlength(trk_txt, font=f_md)
            _vhs_txt((vp_r - tw_v, vp_bot - max(8, int(round(28 * scale)))), trk_txt, f_md, fill=(232, 238, 232, 238))

            if pixel_rom:
                # Snap alpha to crisp 1-bit character-ROM mask and upscale nearest-neighbor
                r_ch, g_ch, b_ch, a_ch = osd.split()
                a_bin = a_ch.point(lambda p: 248 if p >= 96 else 0)
                osd = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_bin))
                if (draw_w, draw_h) != (video_w, video_h):
                    osd = osd.resize((video_w, video_h), resample=Image.Resampling.NEAREST)

            if include_scanlines:
                if video_h >= 480 and not pixel_rom:
                    osd_glow = osd.filter(ImageFilter.GaussianBlur(radius=1.0))
                    frame = Image.alpha_composite(base_scan, osd_glow)
                    frame = Image.alpha_composite(frame, osd)
                else:
                    frame = Image.alpha_composite(base_scan, osd)
            else:
                frame = osd

            proc.stdin.write(frame.tobytes())
    finally:
        try:
            proc.stdin.close()
            proc.wait()
        finally:
            unregister_process(proc)
    return out_path, fps
