import os
import tempfile
import unittest
from src.cli import parse_args
from src.config import get_config
from src.midi_analyzer import MidiAnalysis
from src.bottom_visualizers import (
    BOTTOM_BAR_MODES,
    normalize_bottom_bar_mode,
    build_bottom_bar_enable_exprs,
    build_backrooms_vhs_enable_expr,
    create_bottom_fft_spectrum_mov,
    create_bottom_piano_roll_assets,
    create_bottom_musical_score_assets,
    create_bottom_stereo_vu_mov,
    create_backrooms_vhs_osd_mov,
)


class TestBottomVisualizersAndVhsOsd(unittest.TestCase):

    def test_config_and_cli_bottom_bar_defaults(self):
        cfg = get_config()
        self.assertEqual(cfg.get("overlays", {}).get("bottom_bar"), "cycle")

        args_def = parse_args(["-inaudio", "/dev/null", "-inmidi", "/dev/null", "-outvideo", "/tmp/out.mp4"])
        self.assertEqual(args_def.bottom_bar, "cycle")

        for mode in BOTTOM_BAR_MODES:
            args_m = parse_args([
                "-inaudio", "/dev/null", "-inmidi", "/dev/null", "-outvideo", "/tmp/out.mp4",
                "-bottom-bar", mode,
            ])
            self.assertEqual(args_m.bottom_bar, mode)

        self.assertEqual(normalize_bottom_bar_mode("fft"), "spectrum")
        self.assertEqual(normalize_bottom_bar_mode("stave"), "musical_score")
        self.assertEqual(normalize_bottom_bar_mode("vu"), "stereo_vu")

    def test_bottom_bar_cycles_across_all_five_modes(self):
        timeline = [
            {"theme": "backrooms", "start_time": i * 4.0, "end_time": (i + 1) * 4.0, "duration": 4.0}
            for i in range(5)
        ]
        exprs, ivs, sched = build_bottom_bar_enable_exprs(timeline, 20.0, max_overlay_time=19.0, bottom_bar_mode="cycle")
        self.assertEqual(len(sched), 5)
        for m in BOTTOM_BAR_MODES:
            self.assertNotEqual(exprs[m], "0", f"Expected mode {m} to be scheduled")
            self.assertEqual(len(ivs[m]), 1)

        # Locked mode should only enable that single mode
        exprs_vu, ivs_vu, _ = build_bottom_bar_enable_exprs(timeline, 20.0, max_overlay_time=19.0, bottom_bar_mode="stereo_vu")
        self.assertNotEqual(exprs_vu["stereo_vu"], "0")
        for m in BOTTOM_BAR_MODES:
            if m != "stereo_vu":
                self.assertEqual(exprs_vu[m], "0")

    def test_backrooms_vhs_enable_only_on_backrooms_segments(self):
        mixed_tl = [
            {"theme": "space", "start_time": 0.0, "end_time": 5.0},
            {"theme": "backrooms", "start_time": 5.0, "end_time": 10.0},
            {"theme": "synthwave", "start_time": 10.0, "end_time": 15.0},
            {"theme": "backrooms", "start_time": 15.0, "end_time": 20.0},
        ]
        expr, ivs = build_backrooms_vhs_enable_expr(mixed_tl, 20.0, max_overlay_time=18.0)
        self.assertEqual(ivs, [(5.0, 10.0), (15.0, 18.0)])
        self.assertIn("between(t,5.000,10.000)", expr)
        self.assertIn("between(t,15.000,18.000)", expr)

        non_br_tl = [{"theme": "space", "start_time": 0.0, "end_time": 10.0}]
        expr0, ivs0 = build_backrooms_vhs_enable_expr(non_br_tl, 10.0)
        self.assertEqual(expr0, "0")
        self.assertEqual(ivs0, [])

    def test_asset_generators_produce_valid_files(self):
        audio_path = "examples/Skyline.wav"
        midi_path = "examples/Skyline.mid"
        midi = MidiAnalysis(midi_path) if os.path.exists(midi_path) else None

        with tempfile.TemporaryDirectory() as tmpdir:
            # FFT spectrum mov
            spec_mov = os.path.join(tmpdir, "spec.mov")
            create_bottom_fft_spectrum_mov(640, 64, 2.0, audio_path, spec_mov, [(0.0, 2.0)], fps=10)
            self.assertTrue(os.path.exists(spec_mov) and os.path.getsize(spec_mov) > 500)

            # Piano roll PNG assets
            pr_st = os.path.join(tmpdir, "pr_st.png")
            pr_fr = os.path.join(tmpdir, "pr_fr.png")
            pps_pr, _ = create_bottom_piano_roll_assets(640, 64, 5.0, midi, pr_st, pr_fr)
            self.assertGreater(pps_pr, 0)
            self.assertTrue(os.path.exists(pr_st) and os.path.exists(pr_fr))

            # Musical score PNG assets
            sc_st = os.path.join(tmpdir, "sc_st.png")
            sc_fr = os.path.join(tmpdir, "sc_fr.png")
            pps_sc, _ = create_bottom_musical_score_assets(640, 64, 5.0, midi, sc_st, sc_fr)
            self.assertGreater(pps_sc, 0)
            self.assertTrue(os.path.exists(sc_st) and os.path.exists(sc_fr))

            # Stereo VU mov
            vu_mov = os.path.join(tmpdir, "vu.mov")
            create_bottom_stereo_vu_mov(640, 64, 2.0, audio_path, vu_mov, [(0.0, 2.0)], fps=10)
            self.assertTrue(os.path.exists(vu_mov) and os.path.getsize(vu_mov) > 500)

            # Backrooms VHS camcorder OSD mov
            vhs_mov = os.path.join(tmpdir, "vhs.mov")
            create_backrooms_vhs_osd_mov(640, 360, 2.0, vhs_mov, [(0.0, 2.0)], top_inset=40, bot_inset=40, fps=2)
            self.assertTrue(os.path.exists(vhs_mov) and os.path.getsize(vhs_mov) > 500)


if __name__ == "__main__":
    unittest.main()
