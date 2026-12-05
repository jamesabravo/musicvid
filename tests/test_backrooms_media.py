import ast
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from src.blender import build_scene_script
from src.blender.backrooms_media import (
    extract_segment_audio_features,
    generate_backrooms_assets,
)
from src.main import _segment_backrooms_meta
from src.video_source import VideoSourceManager


class TestBackroomsDiegeticMedia(unittest.TestCase):

    def test_generate_backrooms_assets_level0_and_async(self):
        """Verifies waveform poster, spectrum poster, transparent stave decal, and CRT frames are generated."""
        example_wav = os.path.abspath("examples/Skyline.wav")
        audio_arg = example_wav if os.path.isfile(example_wav) else None

        with tempfile.TemporaryDirectory() as tmpdir:
            meta = {
                "title": "Blood Money",
                "artist": "Orbital Decay",
                "audio_path": audio_arg,
                "start_time": 0.0,
                "duration": 4.0,
                "bpm": 172.0,
                "section_label": "DROP",
                "section_markers": [(0.0, "DROP")],
                "midi_notes": [
                    (0.2, 0.5, 0, 0.8, 64, 0),
                    (0.8, 1.6, 2, 0.75, 67, 0),
                    {"start": 2.0, "end": 2.3, "note": 71, "vel": 110},
                ],
                "clip_index": 0,
                "seed": 42,
            }
            assets = generate_backrooms_assets(tmpdir, total_frames=60, fps=15, backrooms_meta=meta, is_draft=True)

            self.assertTrue(os.path.isfile(assets["poster_waveform"]))
            self.assertTrue(os.path.isfile(assets["poster_spectrum"]))
            self.assertTrue(os.path.isfile(assets["graffiti_stave"]))
            self.assertTrue(os.path.isfile(assets["sign_plate"]))
            self.assertTrue(os.path.isfile(assets["exit_plate"]))
            self.assertTrue(os.path.isfile(assets["clock_face"]))
            self.assertEqual(len(assets["crt_frames"]), 60)
            self.assertTrue(os.path.isfile(assets["crt_frames"][1]))
            self.assertTrue(os.path.isfile(assets["crt_frames"][60]))

            # Stave decal must preserve alpha channel so yellow wallpaper shows through
            with Image.open(assets["graffiti_stave"]) as stave_img:
                self.assertEqual(stave_img.mode, "RGBA")
                self.assertEqual(stave_img.getpixel((0, 0))[3], 0)

            # Poolrooms (clip_index % 4 == 2) should skip paper posters/CRTs
            pool_meta = dict(meta, clip_index=2)
            pool_assets = generate_backrooms_assets(
                os.path.join(tmpdir, "pool"), total_frames=30, fps=15, backrooms_meta=pool_meta, is_draft=True
            )
            self.assertEqual(pool_assets["poster_waveform"], "")
            self.assertEqual(pool_assets["crt_frames"], {})

    def test_synthetic_audio_features_fallback(self):
        """Verifies audio feature extraction falls back cleanly when audio file is absent."""
        wave_ov, spec_ov, crt_steps = extract_segment_audio_features(
            audio_path=None, start_time=0.0, duration=3.0, total_frames=45, fps=15, seed=7
        )
        self.assertEqual(len(wave_ov), 220)
        self.assertEqual(len(spec_ov), 28)
        self.assertGreaterEqual(len(crt_steps), 2)

    def test_segment_backrooms_meta_and_cache_key(self):
        """Verifies _segment_backrooms_meta extracts BPM/hits/notes and updates clip cache key."""
        args = SimpleNamespace(inaudio=None, title="Blood Money", config_data={})
        midi_mock = SimpleNamespace(
            bpm=174.0,
            snares=[(1.0, 100), (2.5, 110), (20.0, 90)],
            crashes=[(0.5, 120)],
            section_markers=[(0.0, "INTRO")],
            note_spans=[(0.5, 1.0, 64, 100, 0), (1.5, 2.0, 67, 90, 0)],
        )
        self.assertIsNone(_segment_backrooms_meta("space", args, midi_mock, [3.0], 0.0, 8.0))

        br_meta = _segment_backrooms_meta("backrooms", args, midi_mock, [3.0], 0.0, 8.0, section_label="INTRO", clip_index=1, seed=42)
        self.assertIsNotNone(br_meta)
        self.assertEqual(br_meta["title"], "Blood Money")
        self.assertEqual(br_meta["bpm"], 174.0)
        self.assertIn(0.5, br_meta["beat_hits"])
        self.assertIn(1.0, br_meta["beat_hits"])
        self.assertIn(3.0, br_meta["beat_hits"])
        self.assertNotIn(20.0, br_meta["beat_hits"])

        with patch("src.video_source.render_blender_clip") as mock_render, patch("src.video_source.is_blender_available", return_value=["blender"]):
            mgr = VideoSourceManager(cache_dir=tempfile.gettempdir(), width=320, height=200, fps=15, seed=42)
            item = mgr.get_or_create_clip_item("backrooms", 1, duration=4.0, backrooms_meta=br_meta, fresh=True)
            self.assertIn("_br", item["path"])
            self.assertEqual(mock_render.call_args[1].get("backrooms_meta"), br_meta)

    def test_backrooms_script_with_diegetic_assets_valid_ast(self):
        """Verifies Backrooms Blender script with posters, stave graffiti, CRT handler, and BPM sync parses cleanly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            meta = {"title": "Skyline", "bpm": 170.0, "beat_hits": [0.5, 1.5, 2.5], "clip_index": 0, "seed": 42}
            assets = generate_backrooms_assets(tmpdir, total_frames=45, fps=15, backrooms_meta=meta, is_draft=True)
            script = build_scene_script(
                theme_name="backrooms",
                clip_index=0,
                width=640,
                height=360,
                fps=15,
                duration=3.0,
                frames_dir=tmpdir,
                seed=42,
                backrooms_meta=meta,
                backrooms_assets=assets,
            )
            tree = ast.parse(script)
            self.assertIsNotNone(tree)
            self.assertIn("_br_frame_crt_handler", script)
            self.assertIn("BackroomsPosterWaveMat", script)
            self.assertIn("BackroomsStaveGraffitiMat", script)
            self.assertIn("BackroomsCRTScreenMat", script)
            self.assertIn("br_bpm = 170.000", script)


if __name__ == "__main__":
    unittest.main()
