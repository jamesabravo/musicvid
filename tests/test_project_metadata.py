import os
import tempfile
import unittest
from types import SimpleNamespace

from src.cli import parse_args
from src.config import get_config, load_config
from src.cut_scheduler import CutScheduler
from src.main import apply_project_metadata, build_project_metadata


class TestProjectMetadataPersistence(unittest.TestCase):

    def tearDown(self):
        load_config(force_reload=True)

    def test_build_project_metadata_saves_overlay_style_and_config(self):
        args = parse_args([
            "-draft",
            "-inaudio", "/tmp/in.wav",
            "-inmidi", "/tmp/in.mid",
            "-outvideo", "/tmp/out.mp4",
            "-overlay-style", "corners",
            "-config", "orbital-decay-vibes-config.yaml",
        ])
        midi_analysis = SimpleNamespace(midi_hash="abc123", bpm=140.0)
        theme_profile = SimpleNamespace(id="vector_arcade", piano_direction="up")

        meta = build_project_metadata(
            args=args,
            midi_analysis=midi_analysis,
            theme_profile=theme_profile,
            seed=42,
            loud_peaks=[1.5],
        )

        self.assertEqual(meta["overlay_style"], "corners")
        self.assertEqual(
            meta["config"],
            os.path.abspath("orbital-decay-vibes-config.yaml"),
        )

    def test_build_project_metadata_omits_config_when_not_specified(self):
        args = parse_args([
            "-draft",
            "-inaudio", "/tmp/in.wav",
            "-inmidi", "/tmp/in.mid",
            "-outvideo", "/tmp/out.mp4",
        ])
        midi_analysis = SimpleNamespace(midi_hash="abc123", bpm=120.0)
        theme_profile = SimpleNamespace(id="space", piano_direction="down")

        meta = build_project_metadata(
            args=args,
            midi_analysis=midi_analysis,
            theme_profile=theme_profile,
            seed=7,
            loud_peaks=[],
        )

        self.assertEqual(meta["overlay_style"], "cinematic_letterbox")
        self.assertNotIn("config", meta)

    def test_final_restores_overlay_style_from_project_when_not_on_cli(self):
        args = parse_args([
            "-final", "/tmp/x.musicvid.json",
            "-outvideo", "/tmp/final.mp4",
        ])
        self.assertFalse(args.overlay_style_explicit)
        self.assertEqual(args.overlay_style, "cinematic_letterbox")

        apply_project_metadata(args, {
            "audio": "/tmp/in.wav",
            "midi": "/tmp/in.mid",
            "overlay_style": "corners",
        })

        self.assertEqual(args.overlay_style, "corners")

    def test_final_cli_overlay_style_overrides_project_metadata(self):
        args = parse_args([
            "-final", "/tmp/x.musicvid.json",
            "-overlay-style", "curved_visor",
            "-outvideo", "/tmp/final.mp4",
        ])
        self.assertTrue(args.overlay_style_explicit)

        apply_project_metadata(args, {
            "audio": "/tmp/in.wav",
            "midi": "/tmp/in.mid",
            "overlay_style": "corners",
        })

        self.assertEqual(args.overlay_style, "curved_visor")

    def test_final_cli_config_overrides_saved_project_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            saved_cfg = os.path.join(tmpdir, "saved.yaml")
            cli_cfg = os.path.join(tmpdir, "cli.yaml")
            with open(saved_cfg, "w", encoding="utf-8") as f:
                f.write("terminal_credits:\n  text: \"SAVED_CREDITS\"\n")
            with open(cli_cfg, "w", encoding="utf-8") as f:
                f.write("terminal_credits:\n  text: \"CLI_CREDITS\"\n")

            args = parse_args([
                "-final", "/tmp/x.musicvid.json",
                "-config", cli_cfg,
                "-outvideo", "/tmp/final.mp4",
            ])
            apply_project_metadata(args, {
                "audio": "/tmp/in.wav",
                "midi": "/tmp/in.mid",
                "config": saved_cfg,
            })

            self.assertEqual(args.config, cli_cfg)
            self.assertEqual(
                get_config().get("terminal_credits", {}).get("text"),
                "CLI_CREDITS",
            )

    def test_final_restores_config_and_updates_global_config_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "custom.yaml")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write(
                    "overlays:\n"
                    "  style: \"curved_visor\"\n"
                    "terminal_credits:\n"
                    "  text: \"CUSTOM_PROJECT_CREDITS\"\n"
                )

            proj_path = os.path.join(tmpdir, "x.musicvid.json")
            CutScheduler.save_project(
                project_path=proj_path,
                metadata={
                    "audio": "/tmp/in.wav",
                    "midi": "/tmp/in.mid",
                    "overlay_style": "corners",
                    "config": cfg_path,
                },
                timeline=[],
            )

            loaded = CutScheduler.load_project(proj_path)
            args = parse_args([
                "-final", proj_path,
                "-outvideo", os.path.join(tmpdir, "final.mp4"),
            ])
            apply_project_metadata(args, loaded["metadata"])

            self.assertEqual(args.config, cfg_path)
            self.assertEqual(args.overlay_style, "corners")
            self.assertEqual(
                get_config().get("terminal_credits", {}).get("text"),
                "CUSTOM_PROJECT_CREDITS",
            )

    def test_final_uses_restored_config_overlay_style_when_project_lacks_overlay_style(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "custom.yaml")
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write("overlays:\n  style: \"curved_visor\"\n")

            args = parse_args([
                "-final", "/tmp/legacy.musicvid.json",
                "-outvideo", "/tmp/final.mp4",
            ])
            apply_project_metadata(args, {
                "audio": "/tmp/in.wav",
                "midi": "/tmp/in.mid",
                "config": cfg_path,
            })

            self.assertEqual(args.overlay_style, "curved_visor")

    def test_cut_scheduler_cumulative_frame_sync(self):
        """Verifies CutScheduler locks segment boundaries cumulatively to 1/fps without drift."""
        from src.cut_scheduler import CutScheduler

        # 50 non-integer cut points at 15 fps (~300s total)
        cuts = [i * 6.043 for i in range(1, 50)]
        total_dur = 302.15
        sched = CutScheduler(["space"], cuts, total_dur, seed=7, fps=15)
        tl = sched.generate_timeline()

        self.assertGreater(len(tl), 10)
        for idx in range(len(tl) - 1):
            self.assertAlmostEqual(tl[idx]["end_time"], tl[idx + 1]["start_time"], places=9)
            self.assertAlmostEqual(tl[idx]["end_time"] - tl[idx]["start_time"], tl[idx]["duration"], places=9)
        self.assertAlmostEqual(tl[-1]["end_time"], total_dur, delta=1.0 / 15.0)


if __name__ == "__main__":
    unittest.main()
