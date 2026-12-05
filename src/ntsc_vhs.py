#!/usr/bin/env python3
"""
ntsc_vhs.py — Host builder, ntsc.rs JSON preset loader, and streaming pipe runner
for the standalone C port of ntsc-rs (`src/native/ntsc_vhs.c`).

Supports any `.json` preset exported from https://ntsc.rs or the ntsc-rs desktop GUI
(`"version": 1`), plus optional overrides in `config.yaml` under `effects.vhs`.
"""

import json
import os
import shutil
import subprocess
import threading

_BUILD_LOCK = threading.Lock()
_CACHED_BIN_PATH = None
_BUILD_ATTEMPTED = False

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NATIVE_SRC_PATH = os.path.join(os.path.dirname(__file__), "native", "ntsc_vhs.c")
DEFAULT_PRESET_PATH = os.path.join(REPO_ROOT, "assets", "ntsc_backrooms_vhs.json")

# All 60 ntsc-rs v1 JSON setting keys mapped to expected scalar types ("int", "float", "bool")
NTSC_SETTING_TYPES = {
    "random_seed": "int",
    "use_field": "int",
    "filter_type": "int",
    "input_luma_filter": "int",
    "chroma_lowpass_in": "int",
    "composite_preemphasis": "float",
    "composite_noise": "bool",
    "composite_noise_intensity": "float",
    "composite_noise_frequency": "float",
    "composite_noise_detail": "int",
    "snow_intensity": "float",
    "snow_anisotropy": "float",
    "chroma_demodulation": "int",
    "luma_smear": "float",
    "head_switching": "bool",
    "head_switching_height": "int",
    "head_switching_offset": "int",
    "head_switching_horizontal_shift": "float",
    "head_switching_start_mid_line": "bool",
    "head_switching_mid_line_position": "float",
    "head_switching_mid_line_jitter": "float",
    "tracking_noise": "bool",
    "tracking_noise_height": "int",
    "tracking_noise_wave_intensity": "float",
    "tracking_noise_snow_intensity": "float",
    "tracking_noise_snow_anisotropy": "float",
    "tracking_noise_noise_intensity": "float",
    "ringing": "bool",
    "ringing_frequency": "float",
    "ringing_power": "float",
    "ringing_scale": "float",
    "luma_noise": "bool",
    "luma_noise_intensity": "float",
    "luma_noise_frequency": "float",
    "luma_noise_detail": "int",
    "chroma_noise": "bool",
    "chroma_noise_intensity": "float",
    "chroma_noise_frequency": "float",
    "chroma_noise_detail": "int",
    "chroma_phase_error": "float",
    "chroma_phase_noise_intensity": "float",
    "chroma_delay_horizontal": "float",
    "chroma_delay_vertical": "int",
    "vhs_settings": "bool",
    "vhs_tape_speed": "int",
    "vhs_chroma_loss": "float",
    "vhs_sharpen_enabled": "bool",
    "vhs_sharpen": "float",
    "vhs_sharpen_frequency": "float",
    "vhs_edge_wave_enabled": "bool",
    "vhs_edge_wave": "float",
    "vhs_edge_wave_speed": "float",
    "vhs_edge_wave_frequency": "float",
    "vhs_edge_wave_detail": "int",
    "vhs_chroma_vert_blend": "bool",
    "chroma_lowpass_out": "int",
    "scale_settings": "bool",
    "bandwidth_scale": "float",
    "vertical_scale": "float",
    "scale_with_video_size": "bool",
}

_TAPE_SPEED_NAMES = {
    "none": 0,
    "sp": 1,
    "lp": 2,
    "ep": 3,
    "slp": 3,
}


def _candidate_bin_paths():
    exe_name = "ntsc_vhs.exe" if os.name == "nt" else "ntsc_vhs"
    return [
        os.path.join(REPO_ROOT, "bin", exe_name),
        os.path.join(os.path.expanduser("~/.cache/musicvid/bin"), exe_name),
    ]


def _is_binary_up_to_date(bin_path: str, src_path: str) -> bool:
    if not os.path.isfile(bin_path) or not os.access(bin_path, os.X_OK):
        return False
    if not os.path.isfile(src_path):
        return True
    try:
        return os.path.getmtime(bin_path) >= os.path.getmtime(src_path) - 0.5
    except OSError:
        return False


def ensure_ntsc_vhs_binary(force_rebuild: bool = False) -> str | None:
    """
    Locates or compiles `src/native/ntsc_vhs.c` into an optimized native binary.
    Tries OpenMP (`-fopenmp`) first and falls back cleanly to single-threaded C11
    when OpenMP runtime headers/libs are absent (e.g. stock macOS clang).
    Returns the executable path, or None if no C compiler is available.
    """
    global _CACHED_BIN_PATH, _BUILD_ATTEMPTED

    with _BUILD_LOCK:
        if not force_rebuild and _CACHED_BIN_PATH and os.path.isfile(_CACHED_BIN_PATH):
            if _is_binary_up_to_date(_CACHED_BIN_PATH, NATIVE_SRC_PATH):
                return _CACHED_BIN_PATH

        if not force_rebuild:
            for cand in _candidate_bin_paths():
                if _is_binary_up_to_date(cand, NATIVE_SRC_PATH):
                    _CACHED_BIN_PATH = cand
                    return cand

        if not os.path.isfile(NATIVE_SRC_PATH):
            return None

        if _BUILD_ATTEMPTED and not force_rebuild and _CACHED_BIN_PATH is None:
            return None
        _BUILD_ATTEMPTED = True

        compilers = []
        env_cc = os.environ.get("CC", "").strip()
        if env_cc:
            compilers.append(env_cc)
        for cc_name in ("gcc", "clang", "cc"):
            cc_bin = shutil.which(cc_name)
            if cc_bin and cc_bin not in compilers:
                compilers.append(cc_bin)

        if not compilers:
            return None

        for out_bin in _candidate_bin_paths():
            try:
                os.makedirs(os.path.dirname(out_bin), exist_ok=True)
            except OSError:
                continue

            for cc in compilers:
                # Attempt 1: Fast OpenMP multi-threaded build
                # Attempt 2: Portable standard C11 build (e.g. Apple clang without libomp)
                flag_variants = [
                    [cc, "-std=c11", "-O3", "-ffast-math", "-fopenmp", NATIVE_SRC_PATH, "-lm", "-o", out_bin],
                    [cc, "-std=c11", "-O3", "-ffast-math", NATIVE_SRC_PATH, "-lm", "-o", out_bin],
                ]
                for cmd in flag_variants:
                    try:
                        res = subprocess.run(
                            cmd,
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE,
                            text=True,
                            timeout=30,
                        )
                        if res.returncode == 0 and os.path.isfile(out_bin) and os.path.getsize(out_bin) > 0:
                            _CACHED_BIN_PATH = out_bin
                            return out_bin
                    except (OSError, subprocess.SubprocessError):
                        continue

        return None


def load_ntsc_preset(preset_path: str | None = None, overrides: dict | None = None) -> dict:
    """
    Loads an `ntsc-rs` v1 JSON preset file and merges optional dictionary overrides
    (such as `effects.vhs` settings from `config.yaml`).
    """
    path = preset_path or DEFAULT_PRESET_PATH
    if path and not os.path.isabs(path):
        repo_rel = os.path.join(REPO_ROOT, path)
        if os.path.isfile(repo_rel):
            path = repo_rel

    settings = {}
    if path and os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            ver = raw.get("version", 1)
            if ver != 1:
                raise ValueError(f"Unsupported ntsc-rs preset version: {ver} (expected 1)")
            for k, v in raw.items():
                if k in NTSC_SETTING_TYPES and v is not None:
                    settings[k] = v

    if overrides and isinstance(overrides, dict):
        # Friendly aliases from config.yaml alongside native ntsc-rs setting names
        alias_map = {
            "tape_speed": "vhs_tape_speed",
            "edge_wave": "vhs_edge_wave",
            "sharpen": "vhs_sharpen",
            "chroma_loss": "vhs_chroma_loss",
        }
        for raw_k, val in overrides.items():
            if val is None or raw_k in ("enabled", "preset", "preset_path"):
                continue
            key = alias_map.get(raw_k, raw_k)
            if key == "vhs_tape_speed" and isinstance(val, str):
                val = _TAPE_SPEED_NAMES.get(val.strip().lower(), 2)
            if key in NTSC_SETTING_TYPES:
                settings[key] = val

    return settings


def preset_to_cli_args(settings: dict, seed: int | None = None) -> list[str]:
    """Converts a loaded ntsc-rs settings dict into CLI arguments for `ntsc_vhs`."""
    merged = dict(settings or {})
    if seed is not None:
        # Fold seed cleanly into signed 32-bit int range expected by ntsc-rs SplitMix64
        s32 = int(seed) & 0xFFFFFFFF
        if s32 >= 0x80000000:
            s32 -= 0x100000000
        merged["random_seed"] = s32

    args = []
    for key, kind in NTSC_SETTING_TYPES.items():
        if key not in merged:
            continue
        val = merged[key]
        flag = f"--{key}"
        if kind == "bool":
            args.extend([flag, "1" if bool(val) else "0"])
        elif kind == "int":
            args.extend([flag, str(int(round(float(val))))])
        else:
            args.extend([flag, f"{float(val):.6g}"])
    return args


def apply_ntsc_vhs_to_segment(
    input_clip: str,
    output_clip: str,
    width: int,
    height: int,
    fps: float,
    duration: float,
    vf_pre_filters: list[str] | None = None,
    osd_mov_path: str | None = None,
    osd_start_time: float = 0.0,
    osd_enable_expr: str | None = None,
    vp_top: int = 0,
    vp_bottom: int | None = None,
    frame_offset: int = 0,
    seed: int = 1996,
    preset_path: str | None = None,
    preset_overrides: dict | None = None,
    is_draft: bool = False,
    threads: int = 2,
) -> bool:
    """
    Streams a video segment through FFmpeg -> `ntsc_vhs` -> FFmpeg with zero temporary
    disk frames. Optionally composites the camcorder OSD *before* the analog VHS pass
    so OSD characters suffer real composite dot-crawl, ringing halos, chroma bleed,
    and head-switching tear alongside the 3D scene.
    """
    ntsc_bin = ensure_ntsc_vhs_binary()
    if not ntsc_bin:
        return False

    vp_top = max(0, int(vp_top))
    vp_bot = int(height if vp_bottom is None else min(height, max(vp_top + 2, vp_bottom)))

    settings = load_ntsc_preset(preset_path=preset_path, overrides=preset_overrides)
    ntsc_cmd = [
        ntsc_bin,
        "--width", str(int(width)),
        "--height", str(int(height)),
        "--vp-top", str(vp_top),
        "--vp-bottom", str(vp_bot),
        "--frame-offset", str(max(0, int(frame_offset))),
        "--threads", str(max(1, int(threads))),
    ] + preset_to_cli_args(settings, seed=seed)

    # 1. Decoder + optional geometric transform + optional pre-tape camcorder OSD
    dec_cmd = [
        "ffmpeg", "-nostdin", "-y",
        "-loglevel", "error",
        "-threads", str(max(1, int(threads))),
        "-i", os.path.abspath(input_clip),
    ]

    use_osd = bool(osd_mov_path and os.path.isfile(osd_mov_path) and osd_enable_expr != "0")
    pre_chain = ",".join(vf_pre_filters) if vf_pre_filters else ""

    if use_osd:
        dec_cmd.extend([
            "-ss", f"{max(0.0, float(osd_start_time)):.3f}",
            "-i", os.path.abspath(osd_mov_path),
        ])
        base_lbl = "[v_pre]" if pre_chain else "[0:v]"
        fc_parts = []
        if pre_chain:
            fc_parts.append(f"[0:v]{pre_chain}[v_pre]")
        fc_parts.append("[1:v]format=rgba,setpts=PTS-STARTPTS[osd_src]")
        en_opt = f":enable='{osd_enable_expr}'" if osd_enable_expr and osd_enable_expr != "1" else ""
        fc_parts.append(f"{base_lbl}[osd_src]overlay=x=0:y=0:format=auto:eof_action=repeat{en_opt}[v_out]")
        dec_cmd.extend([
            "-filter_complex", ";".join(fc_parts),
            "-map", "[v_out]",
        ])
    elif pre_chain:
        dec_cmd.extend(["-vf", pre_chain])

    dec_cmd.extend([
        "-t", f"{max(0.1, float(duration)):.3f}",
        "-r", str(fps),
        "-an",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "pipe:1",
    ])

    # 2. Encoder receiving degraded RGB24 stream from ntsc_vhs
    v_preset = "ultrafast" if is_draft else "veryfast"
    v_crf = "26" if is_draft else "19"
    enc_cmd = [
        "ffmpeg", "-nostdin", "-y",
        "-loglevel", "error",
        "-threads", str(max(1, int(threads))),
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{int(width)}x{int(height)}",
        "-r", str(fps),
        "-i", "pipe:0",
        "-an",
        "-c:v", "libx264",
        "-preset", v_preset,
        "-crf", v_crf,
        "-pix_fmt", "yuv420p",
        os.path.abspath(output_clip),
    ]

    p_dec = None
    p_ntsc = None
    p_enc = None
    try:
        p_dec = subprocess.Popen(
            dec_cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        p_ntsc = subprocess.Popen(
            ntsc_cmd,
            stdin=p_dec.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        p_dec.stdout.close()  # Allow SIGPIPE propagation if downstream exits early

        p_enc = subprocess.Popen(
            enc_cmd,
            stdin=p_ntsc.stdout,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        p_ntsc.stdout.close()

        _, enc_err = p_enc.communicate()
        _, ntsc_err = p_ntsc.communicate()
        _, dec_err = p_dec.communicate()

        ok = (
            p_dec.returncode == 0
            and p_ntsc.returncode == 0
            and p_enc.returncode == 0
            and os.path.isfile(output_clip)
            and os.path.getsize(output_clip) > 0
        )
        if not ok:
            err_msg = (
                (dec_err or b"").decode("utf-8", errors="replace").strip()
                or (ntsc_err or b"").decode("utf-8", errors="replace").strip()
                or (enc_err or b"").decode("utf-8", errors="replace").strip()
            )
            if err_msg:
                print(f"[!] Warning: ntsc_vhs pipeline error: {err_msg}")
        return ok
    except Exception as exc:
        print(f"[!] Warning: ntsc_vhs execution failed ({exc})")
        for proc in (p_dec, p_ntsc, p_enc):
            if proc and proc.poll() is None:
                proc.kill()
        return False
