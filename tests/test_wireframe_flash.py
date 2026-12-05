#!/usr/bin/env python3
import ast
import unittest
from unittest.mock import MagicMock

from src.cut_scheduler import CutScheduler
from src.blender import build_scene_script
from src.video_source import VideoSourceManager


class TestWireframeFlash(unittest.TestCase):

    def test_is_wireframe_flash_eligible(self):
        """Verifies only doom and backrooms archetypes are eligible for wireframe flashes."""
        # Doom archetypes
        self.assertTrue(CutScheduler.is_wireframe_flash_eligible("doom"))
        self.assertTrue(CutScheduler.is_wireframe_flash_eligible("e1m1"))
        self.assertTrue(CutScheduler.is_wireframe_flash_eligible("hell"))
        self.assertTrue(CutScheduler.is_wireframe_flash_eligible("techbase"))

        # Backrooms archetypes
        self.assertTrue(CutScheduler.is_wireframe_flash_eligible("backrooms"))
        self.assertTrue(CutScheduler.is_wireframe_flash_eligible("liminal"))
        self.assertTrue(CutScheduler.is_wireframe_flash_eligible("vhs"))

        # Ineligible themes
        self.assertFalse(CutScheduler.is_wireframe_flash_eligible("space"))
        self.assertFalse(CutScheduler.is_wireframe_flash_eligible("synthwave"))
        self.assertFalse(CutScheduler.is_wireframe_flash_eligible("landscape"))
        self.assertFalse(CutScheduler.is_wireframe_flash_eligible("op_art"))
        self.assertFalse(CutScheduler.is_wireframe_flash_eligible("prismatic"))
        self.assertFalse(CutScheduler.is_wireframe_flash_eligible("quantum"))

    def test_schedule_wireframe_flashes_cooldown(self):
        """Verifies flashes are strictly separated by at least 60.0s."""
        # 16 segments of 10s each = 160s total, all 'doom'
        timeline = []
        for i in range(16):
            t_s = i * 10.0
            t_e = (i + 1) * 10.0
            timeline.append({
                "theme": "doom",
                "clip_index": i + 1,
                "start_time": t_s,
                "end_time": t_e,
                "duration": 10.0,
            })

        # Mock midi events every 4s
        midi_mock = MagicMock()
        midi_mock.measure_cuts = [i * 4.0 for i in range(40)]
        midi_mock.crashes = []
        midi_mock.section_markers = []
        midi_mock.kicks = []
        midi_mock.bpm = 120.0

        CutScheduler.schedule_wireframe_flashes(timeline, midi_analysis=midi_mock, fps=30, seed=42)

        flash_times = []
        for seg in timeline:
            if seg.get("wireframe_flash"):
                f_start, f_end = seg["wireframe_flash"]
                flash_sec = seg["start_time"] + (f_start - 1) / 30.0
                flash_times.append(flash_sec)

        self.assertGreater(len(flash_times), 0, "At least one flash should be scheduled over 160s")
        # Verify >= 60.0s cooldown between all consecutive flashes
        for j in range(1, len(flash_times)):
            diff = flash_times[j] - flash_times[j - 1]
            self.assertGreaterEqual(diff, 59.9, f"Flashes spaced too closely: {diff}s apart")

    def test_schedule_wireframe_flashes_non_eligible_themes(self):
        """Verifies non-eligible themes never receive wireframe flashes."""
        timeline = []
        for i in range(10):
            timeline.append({
                "theme": "synthwave" if i % 2 == 0 else "landscape",
                "clip_index": i + 1,
                "start_time": i * 15.0,
                "end_time": (i + 1) * 15.0,
                "duration": 15.0,
            })

        midi_mock = MagicMock()
        midi_mock.measure_cuts = [i * 4.0 for i in range(40)]
        midi_mock.crashes = []
        midi_mock.section_markers = []
        midi_mock.kicks = []
        midi_mock.bpm = 120.0

        CutScheduler.schedule_wireframe_flashes(timeline, midi_analysis=midi_mock, fps=30, seed=42)

        for seg in timeline:
            self.assertIsNone(seg.get("wireframe_flash"))

    def test_doom_and_backrooms_script_generation(self):
        """Verifies Doom and Backrooms scripts with wireframe_flash parse as valid Python AST and contain required keyframes."""
        # Doom with wireframe flash
        doom_script = build_scene_script(
            theme_name="doom",
            clip_index=1,
            width=640,
            height=480,
            fps=30,
            duration=4.0,
            frames_dir="/tmp/doom_test",
            wireframe_flash=(30, 60),
            seed=42,
        )
        tree_doom = ast.parse(doom_script)
        self.assertIsNotNone(tree_doom)
        self.assertIn("scene.display.shading.wireframe_color_type = 'OBJECT'", doom_script)
        self.assertIn("scene.display.shading.type = 'WIREFRAME'", doom_script)

        # Backrooms with wireframe flash
        br_script = build_scene_script(
            theme_name="backrooms",
            clip_index=1,
            width=640,
            height=480,
            fps=30,
            duration=4.0,
            frames_dir="/tmp/br_test",
            wireframe_flash=(30, 60),
            seed=42,
        )
        tree_br = ast.parse(br_script)
        self.assertIsNotNone(tree_br)
        self.assertIn("ShaderNodeWireframe", br_script)
        self.assertIn("WireframeSwitch", br_script)

        # Normal script without wireframe flash should not have WireframeSwitch
        br_normal = build_scene_script(
            theme_name="backrooms",
            clip_index=1,
            width=640,
            height=480,
            fps=30,
            duration=4.0,
            frames_dir="/tmp/br_test",
            wireframe_flash=None,
            seed=42,
        )
        tree_br_normal = ast.parse(br_normal)
        self.assertIsNotNone(tree_br_normal)
        self.assertNotIn("WireframeSwitch", br_normal)

    def test_clip_cache_key_wireframe_tag(self):
        """Verifies clip cache names incorporate wireframe flash tags when active."""
        from unittest.mock import patch
        with patch("src.video_source.render_blender_clip") as mock_render:
            src_mgr = VideoSourceManager(cache_dir="/tmp/test_mv_cache", width=640, height=480, fps=30, seed=42)

            # Wireframe flash clip name
            item_wf = src_mgr.get_or_create_clip_item("doom", 1, duration=4.0, wireframe_flash=(30, 60), fresh=True)
            self.assertIn("_wf30_60.mp4", item_wf["path"])
            mock_render.assert_called()
            self.assertEqual(mock_render.call_args[1].get("wireframe_flash"), (30, 60))

            mock_render.reset_mock()
            # Non-flashed clip name
            item_normal = src_mgr.get_or_create_clip_item("doom", 2, duration=4.0, wireframe_flash=None, fresh=True)
            self.assertNotIn("_wf", item_normal["path"])
            self.assertIsNone(mock_render.call_args[1].get("wireframe_flash"))


if __name__ == "__main__":
    unittest.main()
