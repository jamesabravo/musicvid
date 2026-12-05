#!/usr/bin/env python3
"""
Host-side Blender execution and rendering pipeline for musicvid.
Manages headless process execution, GPU/software fallbacks, frame cleanup,
and video compilation with FFmpeg.
"""

import collections
import os
import re
import shutil
import subprocess
import sys
import time

from .registry import build_scene_script, resolve_scene_type
from .turntable_label import generate_segment_label_frames
from .backrooms_media import extract_segment_audio_features, generate_backrooms_assets
from ..process_cleanup import register_process, unregister_process, cleanup_all_processes

def is_blender_available():
    """Detects if Blender is available across Linux, macOS, and Windows."""
    # Check custom path from configuration
    try:
        from .config import get_config
        cfg = get_config()
        custom = cfg.get("blender", {}).get("custom_path", "").strip()
        if custom and (os.path.isfile(custom) or shutil.which(custom)):
            return [custom]
        search_paths = cfg.get("blender", {}).get("search_paths", [])
    except Exception:
        search_paths = []

    # Check system PATH
    if shutil.which("blender"):
        return ["blender"]

    # Candidate paths for macOS and Windows
    default_candidates = [
        "/Applications/Blender.app/Contents/MacOS/Blender",
        "/Applications/Blender.app/Contents/MacOS/blender",
        r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 3.6\blender.exe",
    ]
    for p in list(search_paths) + default_candidates:
        if p and os.path.isfile(p):
            return [p]

    # Linux Flatpak
    if shutil.which("flatpak"):
        res = subprocess.run(["flatpak", "info", "org.blender.Blender"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if res.returncode == 0:
            return ["flatpak", "run", "org.blender.Blender"]
    return None



def _clean_temp_frames(temp_dir):
    """Removes any partially rendered PNG frames from temp_dir."""
    if os.path.exists(temp_dir):
        for fname in os.listdir(temp_dir):
            if fname.startswith("f_") and fname.endswith(".png"):
                try:
                    os.remove(os.path.join(temp_dir, fname))
                except OSError:
                    pass

def _execute_blender_process(cmd, env, total_frames, phase_label="3D GPU"):
    """Runs Blender headlessly while streaming progress and capturing recent output."""
    start_time = time.time()
    recent_lines = collections.deque(maxlen=45)
    last_frame = 0
    last_report_time = 0.0
    is_tty = sys.stdout.isatty()
    has_traceback = False

    frame_re = re.compile(r"f_(\d+)\.png|Append frame (\d+)|Fra:(\d+)")

    popen_kwargs = {"start_new_session": True} if sys.platform != "win32" else {}
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
        bufsize=1,
        **popen_kwargs
    )
    register_process(proc)

    try:
        for line in iter(proc.stdout.readline, ""):
            stripped = line.rstrip()
            recent_lines.append(stripped)
            if any(err_kw in stripped for err_kw in ("Traceback (most recent call last):", "Error: Python:", "FATAL BLENDER")):
                has_traceback = True
            m = frame_re.search(stripped)
            if m:
                f_num = int(m.group(1) or m.group(2) or m.group(3))
                if f_num > last_frame:
                    last_frame = f_num
                    now = time.time()
                    pct = min(100, int(round(100.0 * last_frame / max(1, total_frames))))
                    if is_tty:
                        print(f"\r    [{phase_label}] Frame {last_frame}/{total_frames} ({pct}%)", end="", flush=True)
                    elif now - last_report_time >= 4.0 or last_frame == total_frames:
                        print(f"    [{phase_label}] Frame {last_frame}/{total_frames} ({pct}%)", flush=True)
                        last_report_time = now
        proc.wait()
    except KeyboardInterrupt:
        cleanup_all_processes(verbose=True)
        raise
    finally:
        unregister_process(proc)

    elapsed = time.time() - start_time
    is_success = (proc.returncode == 0) and not has_traceback and (last_frame >= total_frames)

    if is_success:
        if is_tty:
            print(f"\r    [{phase_label}] Finished {total_frames}/{total_frames} frames in {elapsed:.1f}s.        ", flush=True)
        else:
            print(f"    [{phase_label}] Finished {total_frames}/{total_frames} frames in {elapsed:.1f}s.", flush=True)
        return 0, "\n".join(recent_lines)
    else:
        if is_tty:
            print()
        exit_code = proc.returncode if proc.returncode != 0 else 1
        return exit_code, "\n".join(recent_lines)

def render_blender_clip(theme_name, clip_index, out_mp4_path, width=1920, height=1080, fps=30, duration=16.0, blender_fx="none", seed=0, tau_start=0.0, tau_end=1.0, wireframe_flash=None, midi_notes=None, turntable_meta=None, backrooms_meta=None, scene_meta=None):
    """Renders a procedural 3D clip using headless Blender and compiles to MP4."""
    blender_bin = is_blender_available()
    if not blender_bin:
        raise RuntimeError("Blender is not installed or available.")

    total_frames = max(15, int(round(duration * fps)))
    is_draft = (width <= 640 or height <= 480)
    aa_samples = '8' if is_draft else '16'

    os.makedirs(os.path.dirname(os.path.abspath(out_mp4_path)), exist_ok=True)
    temp_dir = os.path.join(os.path.dirname(out_mp4_path), f"b_tmp_{clip_index}_{os.getpid()}")
    os.makedirs(temp_dir, exist_ok=True)

    resolved_type = resolve_scene_type(theme_name)[0]
    label_frames = None
    if resolved_type == "turntable":
        labels_dir = os.path.join(temp_dir, "labels")
        label_frames = generate_segment_label_frames(
            labels_dir=labels_dir,
            total_frames=total_frames,
            fps=fps,
            turntable_meta=turntable_meta or {},
            is_draft=is_draft,
        )

    backrooms_assets = None
    if resolved_type == "backrooms":
        br_dir = os.path.join(temp_dir, "br_media")
        br_m = dict(backrooms_meta or {})
        br_m.setdefault("clip_index", clip_index)
        br_m.setdefault("seed", seed)
        br_m.setdefault("duration", float(duration))
        backrooms_assets = generate_backrooms_assets(
            assets_dir=br_dir,
            total_frames=total_frames,
            fps=fps,
            backrooms_meta=br_m,
            is_draft=is_draft,
        )

    audio_features = None
    if resolved_type in ("glider_recon", "mainframe_vault", "modular_rack"):
        sm = dict(scene_meta or {})
        w_ov, s_ov, crt_steps = extract_segment_audio_features(
            audio_path=sm.get("audio_path"),
            start_time=float(sm.get("start_time", 0.0) or 0.0),
            duration=float(duration),
            total_frames=total_frames,
            fps=fps,
            seed=int(seed or 0) * 131 + int(clip_index or 1),
            crt_hz=10.0,
        )
        audio_features = {
            "wave_overview": w_ov,
            "spec_overview": s_ov,
            "steps": crt_steps,
            "hz": 10.0,
        }

    script_path = os.path.join(temp_dir, "render_script.py")
    script_content = build_scene_script(
        theme_name, clip_index, width, height, fps, duration, temp_dir,
        blender_fx=blender_fx, seed=seed, aa_samples=aa_samples,
        tau_start=tau_start, tau_end=tau_end,
        wireframe_flash=wireframe_flash, midi_notes=midi_notes,
        turntable_meta=turntable_meta, label_frames=label_frames,
        backrooms_meta=backrooms_meta, backrooms_assets=backrooms_assets,
        scene_meta=scene_meta, audio_features=audio_features,
    )

    with open(script_path, "w") as f:
        f.write(script_content)

    # 1. Environment & base command: disable Mesa's background worker thread to prevent driver crashes
    env = os.environ.copy()
    env["MESA_GLTHREAD"] = "false"
    env["mesa_glthread"] = "false"

    base_cmd = list(blender_bin)
    if "flatpak" in base_cmd:
        run_idx = base_cmd.index("run") if "run" in base_cmd else -1
        if run_idx != -1:
            base_cmd.insert(run_idx + 1, "--filesystem=/tmp")
            base_cmd.insert(run_idx + 1, "--filesystem=host")
            base_cmd.insert(run_idx + 1, "--env=MESA_GLTHREAD=false")

    # Primary hardware execution (multi-threaded Blender)
    hw_cmd = base_cmd + ["-b", "-t", "4", "--python", script_path]
    res_code, out_tail = _execute_blender_process(hw_cmd, env, total_frames, phase_label="3D GPU")

    # If hardware failed, try a hardware retry with safe single-thread mode (-t 1)
    if res_code != 0:
        _clean_temp_frames(temp_dir)
        print(f"    [!] Blender hardware render interrupted (exit code {res_code}). Retrying hardware with safe single-thread mode...")
        hw_retry_cmd = base_cmd + ["-b", "-t", "1", "--python", script_path]
        res_code, out_tail = _execute_blender_process(hw_retry_cmd, env, total_frames, phase_label="3D GPU Retry")

    # If hardware retry also failed, fallback to software OpenGL (llvmpipe) with AA disabled for speed
    if res_code != 0:
        _clean_temp_frames(temp_dir)
        print(f"    [!] Blender hardware retry failed (exit code {res_code}), retrying with fast software OpenGL fallback...")
        sw_script_path = os.path.join(temp_dir, "render_script_sw.py")
        sw_script_content = build_scene_script(
            theme_name, clip_index, width, height, fps, duration, temp_dir,
            blender_fx=blender_fx, seed=seed, aa_samples='OFF',
            tau_start=tau_start, tau_end=tau_end,
            wireframe_flash=wireframe_flash, midi_notes=midi_notes,
            turntable_meta=turntable_meta, label_frames=label_frames,
            backrooms_meta=backrooms_meta, backrooms_assets=backrooms_assets,
            scene_meta=scene_meta, audio_features=audio_features,
        )
        with open(sw_script_path, "w") as f:
            f.write(sw_script_content)

        sw_env = env.copy()
        sw_env["LIBGL_ALWAYS_SOFTWARE"] = "1"
        sw_cmd = list(base_cmd)
        if "flatpak" in sw_cmd:
            run_idx = sw_cmd.index("run") if "run" in sw_cmd else -1
            if run_idx != -1:
                sw_cmd.insert(run_idx + 1, "--env=LIBGL_ALWAYS_SOFTWARE=1")
        sw_cmd += ["-b", "-t", "4", "--python", sw_script_path]
        res_code, out_tail = _execute_blender_process(sw_cmd, sw_env, total_frames, phase_label="3D Software Fallback")

    if res_code != 0:
        print(f"    [!] Debug render directory preserved: {temp_dir}")
        out_tail_tail = "\n".join(out_tail.splitlines()[-35:]) if out_tail else "No output"
        raise RuntimeError(f"Blender render failed (exit code {res_code}):\n{out_tail_tail}")

    # Verify that PNG frames were actually generated
    rendered_frames = [f for f in os.listdir(temp_dir) if f.startswith("f_") and f.endswith(".png")]
    if not rendered_frames:
        print(f"    [!] Debug render directory preserved: {temp_dir}")
        out_tail_tail = "\n".join(out_tail.splitlines()[-35:]) if out_tail else "No output"
        raise RuntimeError(
            f"Blender completed without generating frames in {temp_dir}.\n"
            f"Recent Blender log output:\n{out_tail_tail}"
        )

    # 2. Compile PNG frames to MP4 using FFmpeg
    ffmpeg_cmd = [
        "ffmpeg", "-nostdin", "-y",
        "-loglevel", "error",
        "-threads", "2",
        "-framerate", str(fps),
        "-start_number", "1",
        "-i", os.path.join(temp_dir, "f_%04d.png"),
        "-c:v", "libx264",
        "-r", str(fps),
        "-preset", "veryfast",
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        out_mp4_path
    ]
    popen_kwargs = {"start_new_session": True} if sys.platform != "win32" else {}
    fproc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, **popen_kwargs)
    register_process(fproc)
    try:
        _, stderr_text = fproc.communicate()
    except KeyboardInterrupt:
        cleanup_all_processes(verbose=True)
        raise
    finally:
        unregister_process(fproc)

    if fproc.returncode == 0 and os.path.exists(out_mp4_path) and os.path.getsize(out_mp4_path) > 0:
        shutil.rmtree(temp_dir, ignore_errors=True)
        return out_mp4_path

    # On failure, preserve temp_dir for inspection
    print(f"    [!] Preserved debug render directory: {temp_dir}")
    err_tail = stderr_text.strip() if stderr_text else "Unknown error"
    raise RuntimeError(f"FFmpeg failed to compile Blender frames to {out_mp4_path}:\n{err_tail}")

