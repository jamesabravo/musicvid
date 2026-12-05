import os
import signal
import subprocess
import sys
import time
import unittest

from src.process_cleanup import (
    register_process,
    unregister_process,
    cleanup_all_processes,
    init_cleanup,
    _active_processes,
    _kill_flatpak_blender,
    _kill_lingering_blender_processes,
)


class TestProcessCleanup(unittest.TestCase):

    def test_register_and_unregister(self):
        """Verifies process registration and unregistration."""
        cmd = [sys.executable, "-c", "import time; time.sleep(5)"]
        p = subprocess.Popen(cmd)
        try:
            register_process(p)
            self.assertIn(p, _active_processes)
            unregister_process(p)
            self.assertNotIn(p, _active_processes)
        finally:
            p.terminate()
            p.wait()

    def test_cleanup_all_processes_terminates_active_children(self):
        """Verifies cleanup_all_processes cleanly kills registered child processes."""
        popen_kwargs = {"start_new_session": True} if sys.platform != "win32" else {}
        cmd = [sys.executable, "-c", "import time; time.sleep(30)"]
        p1 = subprocess.Popen(cmd, **popen_kwargs)
        p2 = subprocess.Popen(cmd, **popen_kwargs)

        register_process(p1)
        register_process(p2)

        self.assertIn(p1, _active_processes)
        self.assertIn(p2, _active_processes)

        # Confirm both are running
        self.assertIsNone(p1.poll())
        self.assertIsNone(p2.poll())

        # Perform cleanup
        cleanup_all_processes()

        # Both should now be terminated
        time.sleep(0.2)
        self.assertIsNotNone(p1.poll())
        self.assertIsNotNone(p2.poll())
        self.assertEqual(len(_active_processes), 0)

    def test_cleanup_idempotent(self):
        """Verifies cleanup_all_processes can be called repeatedly without errors."""
        cleanup_all_processes()
        cleanup_all_processes()

    def test_kill_flatpak_blender_safe(self):
        """Verifies _kill_flatpak_blender runs without error even if Flatpak isn't running Blender."""
        _kill_flatpak_blender()

    def test_kill_lingering_blender_processes_safe(self):
        """Verifies _kill_lingering_blender_processes executes safely without throwing exceptions."""
        _kill_lingering_blender_processes()

    def test_init_cleanup_sets_signal_handlers(self):
        """Verifies signal handlers are configured by init_cleanup."""
        init_cleanup()
        sigint_handler = signal.getsignal(signal.SIGINT)
        sigterm_handler = signal.getsignal(signal.SIGTERM)
        self.assertTrue(callable(sigint_handler))
        self.assertTrue(callable(sigterm_handler))


if __name__ == "__main__":
    unittest.main()
