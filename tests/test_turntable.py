#!/usr/bin/env python3
import ast
import math
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from src.blender import build_scene_script
from src.blender.registry import resolve_scene_type
from src.blender.themes.turntable import (
    CAMERA_MODES,
    NEON_STRIP_LOCATIONS,
    select_camera_mode,
    select_segment_effects,
)
from src.blender.turntable_label import (
    extract_label_metadata,
    generate_label_png,
    generate_segment_label_frames,
    resolve_active_section,
)
from src.cli import parse_args
from src.main import _segment_turntable_meta, apply_project_metadata, build_project_metadata
from src.video_source import VideoSourceManager


class TestTurntableTheme(unittest.TestCase):

    def test_theme_resolution_aliases(self):
        for alias in ("turntable", "vinyl", "record", "record_player"):
            self.assertEqual(resolve_scene_type(alias)[0], "turntable")

    def test_camera_mode_selection_avoids_consecutive_repeats(self):
        prev = None
        seen = set()
        for idx in range(1, 20):
            mode = select_camera_mode(seed=12345, clip_index=idx)
            self.assertIn(mode, CAMERA_MODES)
            self.assertNotEqual(mode, prev)
            prev = mode
            seen.add(mode)
        self.assertIn("center_orbit", seen)
        self.assertIn("record_locked", seen)
        self.assertEqual(select_camera_mode(12345, 1, override="record_locked"), "record_locked")

    def test_neon_strips_and_starfield_generation(self):
        seen_strips = set()
        seen_star = set()
        for idx in range(1, 30):
            fx = select_segment_effects(seed=99, clip_index=idx)
            for s in fx["neon_strips"]:
                self.assertIn(s, NEON_STRIP_LOCATIONS)
                seen_strips.add(s)
            seen_star.add(fx["starfield"])
        self.assertEqual(seen_strips, set(NEON_STRIP_LOCATIONS))
        self.assertEqual(seen_star, {True, False})

        script = build_scene_script(
            theme_name="turntable",
            clip_index=1,
            width=320,
            height=200,
            fps=15,
            duration=3.0,
            frames_dir="/tmp/tt_test",
            seed=42,
            turntable_meta={
                "camera_mode": "angled_tilt",
                "neon_strips": ["under_base", "under_record", "under_arm"],
                "neon_color": [0.02, 0.88, 1.0],
                "starfield": True,
            },
        )
        tree = ast.parse(script)
        self.assertIsNotNone(tree)
        self.assertIn("TT_NeonUnderBase", script)
        self.assertIn("TT_NeonUnderRecord", script)
        self.assertIn("TT_NeonUnderArm", script)
        self.assertIn("TT_Starfield", script)

    def test_all_six_camera_modes_generate_valid_ast(self):
        sample_frames = {1: "/tmp/tt_test/lbl_0000.png", 2: "/tmp/tt_test/lbl_0001.png"}
        for mode in CAMERA_MODES:
            script = build_scene_script(
                theme_name="turntable",
                clip_index=1,
                width=320,
                height=200,
                fps=15,
                duration=3.0,
                frames_dir="/tmp/tt_test",
                seed=42,
                turntable_meta={"camera_mode": mode, "start_time": 12.0},
                label_frames=sample_frames,
            )
            tree = ast.parse(script)
            self.assertIsNotNone(tree)
            self.assertIn(f"tt_cam_mode = {repr(mode)}", script)
            self.assertIn("_tt_frame_label_handler", script)
            if mode == "center_orbit":
                self.assertIn("TT_CenterOrbitPivot", script)
            elif mode == "record_locked":
                self.assertIn("cam.parent = platter_pivot", script)

    def test_baerwald_tonearm_groove_tangent_alignment(self):
        platter_x, platter_y = -0.34, 0.0
        arm_x, arm_y = 1.58, 0.88
        d_pivot = math.hypot(arm_x - platter_x, arm_y - platter_y)
        l_arm = 2.24
        offset_rad = math.radians(-21.5)
        base_bearing = math.atan2(platter_y - arm_y, platter_x - arm_x)

        for prog in (0.0, 0.25, 0.5, 0.75, 1.0):
            r_groove = 1.40 - prog * (1.40 - 0.74)
            cos_a = (d_pivot * d_pivot + l_arm * l_arm - r_groove * r_groove) / (2.0 * d_pivot * l_arm)
            arm_dir = base_bearing + math.acos(cos_a)
            sx = arm_x + l_arm * math.cos(arm_dir)
            sy = arm_y + l_arm * math.sin(arm_dir)
            r_chk = math.hypot(sx - platter_x, sy - platter_y)
            self.assertAlmostEqual(r_chk, r_groove, places=4)

            ux = (sx - platter_x) / r_chk
            uy = (sy - platter_y) / r_chk
            tan_ang = math.atan2(-ux, uy)
            cart_ang = arm_dir + offset_rad
            err_deg = abs(math.degrees((cart_ang - tan_ang + math.pi) % (2.0 * math.pi) - math.pi))
            self.assertLess(err_deg, 3.0)

    def test_label_generation_normal_and_end_banner(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            normal_png = os.path.join(tmpdir, "normal.png")
            banner_png = os.path.join(tmpdir, "banner.png")
            generate_label_png(
                normal_png,
                title="Detour",
                artist="ORBITAL DECAY VIBES",
                subtitle="THE DOWNBEAT CONFIGURATION",
                section_cue="CUE 300",
                elapsed_sec=45.2,
                total_sec=226.5,
                end_banner_lead_sec=5.0,
                size=512,
            )
            generate_label_png(
                banner_png,
                title="Detour",
                artist="ORBITAL DECAY VIBES",
                subtitle="THE DOWNBEAT CONFIGURATION",
                section_cue="CUE 250",
                elapsed_sec=223.5,
                total_sec=226.5,
                end_banner_lead_sec=5.0,
                size=512,
            )
            with Image.open(normal_png) as im_norm, Image.open(banner_png) as im_ban:
                self.assertEqual(im_norm.size, (512, 512))
                self.assertEqual(im_ban.size, (512, 512))
                self.assertNotEqual(im_norm.tobytes(), im_ban.tobytes())

            frame_map = generate_segment_label_frames(
                labels_dir=os.path.join(tmpdir, "seq"),
                total_frames=30,
                fps=15,
                turntable_meta={
                    "title": "Detour",
                    "start_time": 0.0,
                    "total_duration": 10.0,
                    "section_markers": [(0.0, "100"), (1.0, "200")],
                },
                is_draft=True,
            )
            self.assertEqual(len(frame_map), 30)
            self.assertTrue(os.path.isfile(frame_map[1]))
            self.assertTrue(os.path.isfile(frame_map[30]))

    def test_extract_label_metadata_and_section_resolution(self):
        cfg = {
            "terminal_credits": {
                "start_before_end_sec": 6.0,
                "text": (
                    "===============================================================\n"
                    "            O R B I T A L   D E C A Y   V I B E S\n"
                    '                 "The Downbeat Configuration"\n'
                    "===============================================================\n"
                    "AUDIO ARCHITECTURE ...... Orbital Decay\n"
                ),
            }
        }
        info = extract_label_metadata(cfg, audio_path="/tmp/Detour-master.wav")
        self.assertEqual(info["title"], "Detour")
        self.assertEqual(info["artist"], "ORBITAL DECAY VIBES")
        self.assertEqual(info["subtitle"], "THE DOWNBEAT CONFIGURATION")
        self.assertEqual(info["end_banner_lead_sec"], 6.0)
        self.assertEqual(resolve_active_section([(0.0, "100"), (8.0, "500")], 4.0), "CUE 100")
        self.assertEqual(resolve_active_section([(0.0, "100"), (8.0, "500")], 8.2), "CUE 500")

    def test_clip_cache_key_includes_turntable_meta_hash(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("src.video_source.is_blender_available", return_value=["blender"]), \
                 patch("src.video_source.render_blender_clip") as mock_render:
                mgr = VideoSourceManager(cache_dir=tmpdir, width=320, height=200, fps=15, seed=7)
                res_a = mgr.get_or_create_clip_item(
                    "turntable", 1, duration=4.0,
                    turntable_meta={"title": "Track A", "total_duration": 120.0},
                )
                res_b = mgr.get_or_create_clip_item(
                    "turntable", 1, duration=4.0,
                    turntable_meta={"title": "Track B", "total_duration": 120.0},
                )
                res_other = mgr.get_or_create_clip_item("space", 1, duration=4.0)

                self.assertIn("_tt", os.path.basename(res_a["path"]))
                self.assertNotEqual(res_a["path"], res_b["path"])
                self.assertNotIn("_tt", os.path.basename(res_other["path"]))
                self.assertEqual(mock_render.call_count, 3)

    def test_segment_turntable_meta_and_title_project_persistence(self):
        args = parse_args([
            "-draft",
            "-themes", "turntable",
            "-title", "Detour",
            "-inaudio", "/tmp/in.wav",
            "-inmidi", "/tmp/in.mid",
            "-outvideo", "/tmp/out.mp4",
        ])
        midi_mock = SimpleNamespace(midi_hash="h1", bpm=120.0, section_markers=[(0.0, "100")])
        theme_prof = SimpleNamespace(id="space", piano_direction="up")

        self.assertIsNotNone(_segment_turntable_meta("turntable", args, midi_mock, 0.0, 226.5))
        self.assertIsNone(_segment_turntable_meta("space", args, midi_mock, 0.0, 226.5))

        proj_meta = build_project_metadata(args, midi_mock, theme_prof, seed=9, loud_peaks=[])
        self.assertEqual(proj_meta["title"], "Detour")

        final_args = parse_args(["-final", "/tmp/x.musicvid.json", "-outvideo", "/tmp/f.mp4"])
        apply_project_metadata(final_args, proj_meta)
        self.assertEqual(final_args.title, "Detour")


if __name__ == "__main__":
    unittest.main()
