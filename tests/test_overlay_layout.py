import unittest
from unittest.mock import patch
from src.cli import parse_args, normalize_overlay_style
from src.config import get_config
from src.fx_compositor import FxCompositor, build_flight_hud_enable_exprs, build_spaceship_hud_ass


class TestOverlayLayout(unittest.TestCase):

    def test_config_overlay_style_default(self):
        cfg = get_config()
        self.assertEqual(cfg.get("overlays", {}).get("style"), "cinematic_letterbox")

    def test_cli_overlay_style_args(self):
        args_none = parse_args([
            "-inaudio", "/dev/null",
            "-inmidi", "/dev/null",
            "-outvideo", "/tmp/out.mp4",
            "-overlay-style", "none"
        ])
        self.assertEqual(args_none.overlay_style, "none")

        args_corners = parse_args([
            "-inaudio", "/dev/null",
            "-inmidi", "/dev/null",
            "-outvideo", "/tmp/out.mp4",
            "-overlay-style", "corners"
        ])
        self.assertEqual(args_corners.overlay_style, "corners")

        args_visor = parse_args([
            "-inaudio", "/dev/null",
            "-inmidi", "/dev/null",
            "-outvideo", "/tmp/out.mp4",
            "-overlay-style", "curved_visor"
        ])
        self.assertEqual(args_visor.overlay_style, "curved_visor")

        args_cine = parse_args([
            "-inaudio", "/dev/null",
            "-inmidi", "/dev/null",
            "-outvideo", "/tmp/out.mp4",
            "-overlay-style", "cinema"
        ])
        self.assertEqual(args_cine.overlay_style, "cinematic_letterbox")

    def test_normalize_overlay_style_none_aliases(self):
        self.assertEqual(normalize_overlay_style("none"), "none")
        self.assertEqual(normalize_overlay_style("NONE"), "none")
        self.assertEqual(normalize_overlay_style("off"), "none")
        self.assertEqual(normalize_overlay_style("clean"), "none")
        self.assertEqual(normalize_overlay_style(None), "none")

    def test_overlay_style_none_disables_borders_hud_and_visualizer(self):
        import os
        import tempfile
        from types import SimpleNamespace

        captured_filters = []

        class FakeProc:
            returncode = 0
            pid = 99999

            def communicate(self):
                return ("", "")

        def fake_popen(cmd, *args, **kwargs):
            if isinstance(cmd, list) and "-filter_complex" in cmd:
                idx = cmd.index("-filter_complex")
                if idx + 1 < len(cmd):
                    captured_filters.append(cmd[idx + 1])
            return FakeProc()

        with tempfile.TemporaryDirectory() as tmpdir:
            clip_path = os.path.join(tmpdir, "seg.mp4")
            audio_path = os.path.join(tmpdir, "audio.wav")
            out_path = os.path.join(tmpdir, "out.mp4")
            open(clip_path, "wb").close()
            open(audio_path, "wb").close()

            timeline = [{
                "clip": clip_path,
                "theme": "space",
                "start_time": 0.0,
                "end_time": 4.0,
                "duration": 4.0,
                "camera": "static",
                "flip_h": False,
                "speed": 1.0,
            }]
            midi_stub = SimpleNamespace(
                kicks=[],
                snares=[],
                hihats=[],
                bass_hits=[],
                crashes=[],
                notes=[],
                bpm=120.0,
            )
            comp = FxCompositor(width=320, height=200, fps=15)
            with patch("src.fx_compositor.subprocess.run", return_value=SimpleNamespace(returncode=0, stdout="", stderr="")), \
                 patch("src.fx_compositor.subprocess.Popen", side_effect=fake_popen):
                comp.render(
                    timeline=timeline,
                    audio_path=audio_path,
                    output_path=out_path,
                    midi_analysis=midi_stub,
                    enable_hud=True,
                    enable_visualizer=True,
                    enable_shake=False,
                    enable_glitch=False,
                    enable_flash=False,
                    preview_duration=4.0,
                    is_draft=True,
                    overlay_style="none",
                )

        self.assertEqual(len(captured_filters), 1)
        fg = captured_filters[0]
        self.assertNotIn("[v_letterbox]", fg)
        self.assertNotIn("[hud_debug]", fg)
        self.assertNotIn("spaceship_hud.ass", fg)
        self.assertNotIn("showfreqs", fg)
        self.assertNotIn("showwaves", fg)

    def test_curved_visor_flight_hud_enable(self):
        timeline = [{"theme": "space", "start_time": 0.0, "end_time": 4.0}]
        var_exprs, any_expr = build_flight_hud_enable_exprs(timeline, 4.0, max_overlay_time=3.5, overlay_style="curved_visor")
        self.assertIn(5, var_exprs)
        self.assertIn("lt(t,3.5)", var_exprs[5])

    def test_cinematic_letterbox_ass_generation(self):
        import tempfile
        import os

        timeline = [{
            "theme": "spectrum_city",
            "start_time": 0.0,
            "end_time": 4.0,
        }]
        with tempfile.NamedTemporaryFile(suffix=".ass", delete=False) as f:
            ass_path = f.name
        try:
            build_spaceship_hud_ass(timeline, 4.0, ass_path, overlay_style="cinematic_letterbox")
            with open(ass_path, "r") as f:
                content = f.read()
            self.assertIn("Style: Cine_TopL", content)
            self.assertIn("Style: Cine_TopC", content)
            self.assertIn("Style: Cine_BotL", content)
            self.assertNotIn("Dialogue:", content)
        finally:
            if os.path.exists(ass_path):
                os.remove(ass_path)


if __name__ == "__main__":
    unittest.main()
