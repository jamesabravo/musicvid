import unittest
from src.cli import parse_args
from src.config import get_config
from src.fx_compositor import build_flight_hud_enable_exprs, build_spaceship_hud_ass


class TestOverlayLayout(unittest.TestCase):

    def test_config_overlay_style_default(self):
        cfg = get_config()
        self.assertEqual(cfg.get("overlays", {}).get("style"), "cinematic_letterbox")

    def test_cli_overlay_style_args(self):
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
