#!/usr/bin/env python3
import ast
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.blender import build_scene_script
from src.main import _segment_midi_notes
from src.midi_analyzer import slice_midi_notes_for_segment
from src.video_source import VideoSourceManager


class TestNoteHighwayMidiSync(unittest.TestCase):

    def test_slice_midi_notes_maps_lanes_and_filters_triggers_and_drums(self):
        midi_mock = SimpleNamespace(
            note_spans=[
                (0.5, 1.0, 36, 0.8, 9),    # GM drum ch 9 -> skipped when melodic notes exist
                (1.0, 1.5, 48, 0.9, 15),   # Trigger ch 16 (0-idx 15) -> skipped
                (1.0, 1.5, 40, 0.75, 0),   # Melodic low note
                (1.005, 1.2, 40, 0.5, 0),  # Near-duplicate same lane -> deduplicated
                (1.0, 2.0, 76, 1.0, 0),    # Melodic high note (chord)
                (5.0, 6.0, 58, 0.85, 0),   # Mid note inside lookahead
                (25.0, 26.0, 60, 0.8, 0),  # Far outside segment window
            ]
        )

        sliced = slice_midi_notes_for_segment(
            midi_mock, start_time=1.0, duration=3.0, lookahead_sec=3.0, lookbehind_sec=1.0
        )
        self.assertIsNotNone(sliced)
        self.assertEqual(len(sliced), 3)

        # Relative timestamps to start_time=1.0
        self.assertEqual(sliced[0][0], 0.0)
        self.assertEqual(sliced[0][1], 0.5)
        self.assertEqual(sliced[0][2], 0)  # Lowest pitch -> lane 0

        self.assertEqual(sliced[1][0], 0.0)
        self.assertEqual(sliced[1][1], 1.0)
        self.assertEqual(sliced[1][2], 4)  # Highest pitch -> lane 4

        self.assertEqual(sliced[2][0], 4.0)
        self.assertEqual(sliced[2][1], 5.0)
        self.assertTrue(0 <= sliced[2][2] <= 4)

    def test_slice_midi_notes_drum_only_fallback_and_silent_window(self):
        drum_only = SimpleNamespace(
            note_spans=[
                (10.0, 10.2, 36, 0.9, 9),
                (10.5, 10.7, 38, 0.85, 9),
            ]
        )
        # Silent window returns [] (not None) so highway stays silent instead of procedural
        silent = slice_midi_notes_for_segment(drum_only, start_time=0.0, duration=2.0, lookahead_sec=2.0)
        self.assertEqual(silent, [])

        # Active window falls back to drum notes when no melodic tracks exist
        active = slice_midi_notes_for_segment(drum_only, start_time=9.5, duration=2.0, lookahead_sec=2.0)
        self.assertEqual(len(active), 2)

        # Missing note_spans returns None
        self.assertIsNone(slice_midi_notes_for_segment(SimpleNamespace(note_spans=[]), 0.0, 5.0))

    def test_all_eight_camera_modes_and_midi_notes_generate_valid_ast(self):
        sample_notes = [
            (0.0, 0.5, 0, 0.8, 40, 0),
            (0.5, 1.5, 2, 0.95, 55, 0),
            (1.2, 1.4, 4, 0.7, 72, 0),
        ]
        for clip_idx in range(8):
            for notes_arg in (sample_notes, [], None):
                script = build_scene_script(
                    theme_name="note_highway",
                    clip_index=clip_idx,
                    width=320,
                    height=200,
                    fps=15,
                    duration=3.0,
                    frames_dir="/tmp/nh_test",
                    seed=42,
                    midi_notes=notes_arg,
                )
                tree = ast.parse(script)
                self.assertIsNotNone(tree)
                self.assertIn("nh_mode_order = [3, 0, 4, 6, 5, 1, 7, 2]", script)
                self.assertIn("nh_make_starfield", script)
                self.assertIn("cam_data.clip_end = 600.0", script)

    def test_clip_cache_key_includes_midi_notes_hash(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("src.video_source.is_blender_available", return_value=["blender"]), \
                 patch("src.video_source.render_blender_clip") as mock_render:
                mgr = VideoSourceManager(cache_dir=tmpdir, width=320, height=200, fps=15, seed=7)

                res_a = mgr.get_or_create_clip_item(
                    "note_highway", 1, duration=4.0, midi_notes=[(0.0, 0.5, 0, 0.8, 40, 0)]
                )
                res_b = mgr.get_or_create_clip_item(
                    "note_highway", 1, duration=4.0, midi_notes=[(0.0, 0.5, 4, 0.8, 72, 0)]
                )
                res_none = mgr.get_or_create_clip_item("space", 1, duration=4.0)

                self.assertIn("_mn", os.path.basename(res_a["path"]))
                self.assertIn("_mn", os.path.basename(res_b["path"]))
                self.assertNotEqual(res_a["path"], res_b["path"])
                self.assertNotIn("_mn", os.path.basename(res_none["path"]))
                self.assertEqual(mock_render.call_count, 3)

    def test_segment_midi_notes_only_runs_for_note_highway(self):
        midi_mock = SimpleNamespace(note_spans=[(0.5, 1.0, 60, 0.9, 0)])
        self.assertIsNotNone(_segment_midi_notes("note_highway", midi_mock, 0.0, 4.0))
        self.assertIsNotNone(_segment_midi_notes("guitar_hero", midi_mock, 0.0, 4.0))
        self.assertIsNone(_segment_midi_notes("synthwave", midi_mock, 0.0, 4.0))


if __name__ == "__main__":
    unittest.main()
