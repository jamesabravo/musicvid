"""
Process lifecycle and cleanup management for musicvid.
Tracks active subprocesses (Blender, FFmpeg, Flatpak) and ensures clean
termination upon Ctrl+C (SIGINT), SIGTERM, or normal/abnormal exit.
"""

import atexit
import os
import shutil
import signal
import subprocess
import sys
import threading
import time

_lock = threading.Lock()
_active_processes = set()
_cleaned_up = False
_original_sigint_handler = None
_original_sigterm_handler = None


def _restore_terminal():
    """Restores standard terminal echo and canonical line buffering."""
    try:
        if sys.stdin.isatty():
            os.system("stty echo icanon 2>/dev/null")
    except Exception:
        pass


def register_process(proc):
    """Registers an active subprocess.Popen object for cleanup tracking."""
    if proc is None:
        return
    with _lock:
        _active_processes.add(proc)


def unregister_process(proc):
    """Removes a finished process from tracking."""
    if proc is None:
        return
    with _lock:
        _active_processes.discard(proc)


def _kill_flatpak_blender():
    """Explicitly stops sandboxed Flatpak Blender instances."""
    if shutil.which("flatpak"):
        try:
            subprocess.run(
                ["flatpak", "kill", "org.blender.Blender"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
        except Exception:
            pass


def _kill_lingering_blender_processes():
    """Scans Linux /proc for any orphaned blender process running musicvid render scripts."""
    if not sys.platform.startswith("linux"):
        return
    try:
        my_pid = os.getpid()
        for entry in os.listdir("/proc"):
            if not entry.isdigit():
                continue
            pid = int(entry)
            if pid == my_pid:
                continue
            try:
                cmdline_file = os.path.join("/proc", entry, "cmdline")
                if os.path.isfile(cmdline_file):
                    with open(cmdline_file, "rb") as f:
                        cmdline = f.read().decode("utf-8", errors="ignore").replace("\x00", " ")
                    if "blender" in cmdline.lower() and (
                        "render_script" in cmdline
                        or "/musicvid/" in cmdline
                        or "b_tmp_" in cmdline
                    ):
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except (ProcessLookupError, PermissionError):
                            pass
            except (OSError, ProcessLookupError, PermissionError):
                continue
    except Exception:
        pass


def cleanup_all_processes(verbose=False):
    """Terminates and kills all active tracked processes, Flatpak Blender, and orphans."""
    global _cleaned_up
    with _lock:
        procs_to_kill = list(_active_processes)
        _active_processes.clear()

    # Even if procs_to_kill is empty, run flatpak & orphan cleanup once
    # to catch sandboxed processes detached from flatpak CLI
    if not procs_to_kill and _cleaned_up:
        return

    _cleaned_up = True

    # 1. First send SIGTERM or taskkill
    for p in procs_to_kill:
        try:
            if sys.platform == "win32":
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(p.pid)],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=3,
                    )
                except Exception:
                    p.terminate()
            else:
                if hasattr(os, "killpg") and hasattr(p, "pid") and p.pid:
                    try:
                        os.killpg(p.pid, signal.SIGTERM)
                    except (ProcessLookupError, PermissionError):
                        pass
                p.terminate()
        except (ProcessLookupError, OSError):
            pass

    # 2. Stop Flatpak Blender sandbox if running
    _kill_flatpak_blender()

    # 3. Brief wait for graceful shutdown
    grace_start = time.time()
    for p in procs_to_kill:
        remaining = 0.5 - (time.time() - grace_start)
        if remaining > 0:
            try:
                p.wait(timeout=remaining)
            except (subprocess.TimeoutExpired, Exception):
                pass

    # 4. Force SIGKILL on anything still alive
    for p in procs_to_kill:
        try:
            if p.poll() is None:
                if hasattr(os, "killpg") and hasattr(p, "pid") and p.pid and sys.platform != "win32":
                    try:
                        os.killpg(p.pid, signal.SIGKILL)
                    except (ProcessLookupError, PermissionError):
                        pass
                p.kill()
        except (ProcessLookupError, OSError):
            pass

    # 5. Sweep any lingering Blender worker orphans on Linux
    _kill_lingering_blender_processes()

    # 6. Restore terminal settings
    _restore_terminal()


def _handle_signal(signum, frame):
    """Signal handler for SIGINT (Ctrl+C) and SIGTERM."""
    sig_name = "Ctrl+C" if signum == signal.SIGINT else f"signal {signum}"
    try:
        sys.stderr.write(f"\n[!] Interrupted by {sig_name}. Stopping rendering processes...\n")
        sys.stderr.flush()
    except Exception:
        pass

    cleanup_all_processes(verbose=True)

    # Standard exit code for SIGINT is 128 + signum (130 for SIGINT)
    exit_code = 128 + signum if signum else 1
    sys.exit(exit_code)


def init_cleanup():
    """Initializes global signal handlers and atexit hook."""
    global _original_sigint_handler, _original_sigterm_handler
    if threading.current_thread() is threading.main_thread():
        try:
            _original_sigint_handler = signal.signal(signal.SIGINT, _handle_signal)
        except (ValueError, OSError):
            pass
        try:
            _original_sigterm_handler = signal.signal(signal.SIGTERM, _handle_signal)
        except (ValueError, OSError):
            pass
    atexit.register(cleanup_all_processes)
