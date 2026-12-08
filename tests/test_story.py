#!/usr/bin/env python3
import ast
import os
import subprocess
import tempfile
import unittest

from PIL import Image

from src.storymask import extract_video_sequence_frames
from src.story import (
    compile_story_timeline,
    is_video_asset,
    load_story,
    parse_loose_story_prompt,
    resolve_story_asset,
    validate_story_assets,
)
from src.blender.story_camera import calc_plate_overscan
from src.blender.registry import resolve_scene_type
from src.blender.themes.storymask import generate_scene as generate_storymask_scene
from src.fx_compositor import _build_blurred_letterbox_strips


class TestStoryPipeline(unittest.TestCase):

    def test_resolve_scene_type(self):
        scene_type, _ = resolve_scene_type("storymask")
        self.assertEqual(scene_type, "storymask")
        scene_type_us, _ = resolve_scene_type("story_mask")
        self.assertEqual(scene_type_us, "storymask")

    def test_parse_loose_story_prompt(self):
        prompt = """
        scene: terminal overlay used to show text indicating a ship has been detected
        scene: window overlay used to show approaching 3d ship
        scene: ships overlay to show ships in an alien sky hovering
        """
        scenes = parse_loose_story_prompt(prompt)
        self.assertEqual(len(scenes), 3)

        # Scene 1: ship detected
        self.assertEqual(scenes[0]["id"], 1)
        self.assertIn("TARGET DETECTED", scenes[0]["terminals"]["main"]["lines"][1])
        self.assertEqual(scenes[0]["leds"]["pattern"], "rapid_alarm")

        # Scene 2: approaching 3D ship
        self.assertEqual(scenes[1]["id"], 2)
        self.assertEqual(scenes[1]["windows"]["space_objects"][0]["type"], "cruiser")

        # Scene 3: alien sky
        self.assertEqual(scenes[2]["id"], 3)
        self.assertEqual(scenes[2]["leds"]["pattern"], "alternating")

    def test_camera_overscan_calculation(self):
        w, h, scale = calc_plate_overscan(
            render_w=1920,
            render_h=1080,
            camera_lens=50.0,
            sensor_w=36.0,
            plate_depth=2.5,
            motion_type="dutch_angle",
            start_zoom=1.0,
            end_zoom=1.0,
            dutch_angle_deg=25.0,
        )
        self.assertGreater(scale, 1.0)
        self.assertGreater(w, 2.5)
        self.assertGreater(h, 1.4)

    def test_compile_story_timeline(self):
        story = {
            "scenes": [
                {"id": 1, "duration": 5.0, "plate": "terminal"},
                {"id": 2, "duration": 5.0, "plate": "terminal"},
            ]
        }
        # Tests cycling across total duration
        timeline = compile_story_timeline(story, total_duration=20.0)
        self.assertEqual(len(timeline), 4)
        self.assertEqual(timeline[0]["start_time"], 0.0)
        self.assertEqual(timeline[0]["duration"], 5.0)
        self.assertEqual(timeline[1]["start_time"], 5.0)
        self.assertEqual(timeline[1]["duration"], 5.0)
        self.assertEqual(timeline[2]["start_time"], 10.0)
        self.assertEqual(timeline[3]["start_time"], 15.0)

    def test_compile_story_timeline_multi_midi_segments(self):
        story = {
            "scenes": [
                {"id": 1, "segments": 2, "plate": "terminal"},
                {"id": 2, "segments": 3, "plate": "ships"},
                {"id": 3, "segments": 1, "plate": "female"},
            ]
        }
        cuts = [0.0, 6.0, 12.0, 18.0, 24.0, 30.0, 36.0]
        timeline = compile_story_timeline(story, total_duration=36.0, measure_cuts=cuts)
        self.assertEqual(len(timeline), 3)
        self.assertEqual((timeline[0]["start_time"], timeline[0]["duration"]), (0.0, 12.0))
        self.assertEqual((timeline[1]["start_time"], timeline[1]["duration"]), (12.0, 18.0))
        self.assertEqual((timeline[2]["start_time"], timeline[2]["duration"]), (30.0, 6.0))

    def test_parse_story_explicit_art_dir_segments_and_video_backdrop(self):
        prompt = """
        All scenes are 2 segments in length.
        All artwork in directory /path/to/art/story .
        scene: zoom out of slow moving female (female.png) overlaying faster moving dystopian backdrop (background-dystopian.png)
        scene: cockpit terminal (terminal.png) pulling out from a warning that a hostile ship has been detected with a fast moving 3D starfield in the windows
        scene: zoom out of slow moving female (female.png) fiend overlaying torched earth backdrop (fire.mp4)
        scene: control room (control-room.png) with main terminal showing video: /tmp/explosion.mp4
        """
        story = load_story(prompt)
        self.assertEqual(story.get("art_dir"), "/path/to/art/story")
        scenes = story["scenes"]
        self.assertEqual(len(scenes), 4)

        # Scene 1: explicit plate + image backdrop + 2 segments
        self.assertEqual(scenes[0]["segments"], 2)
        self.assertEqual(scenes[0]["plate"], "female.png")
        self.assertEqual(scenes[0]["background"], "background-dystopian.png")
        self.assertNotIn("video", scenes[0])

        # Scene 2: explicit plate + 3D starfield (no 2D background)
        self.assertEqual(scenes[1]["segments"], 2)
        self.assertEqual(scenes[1]["plate"], "terminal.png")
        self.assertIsNone(scenes[1]["background"])

        # Scene 3: explicit plate + video backdrop (fire.mp4)
        self.assertEqual(scenes[2]["segments"], 2)
        self.assertEqual(scenes[2]["plate"], "female.png")
        self.assertEqual(scenes[2]["background"], "fire.mp4")
        self.assertTrue(is_video_asset(scenes[2]["background"]))
        self.assertNotIn("video", scenes[2])

        # Scene 4: explicit plate + magenta monitor video
        self.assertEqual(scenes[3]["plate"], "control-room.png")
        self.assertIsNone(scenes[3]["background"])
        self.assertEqual(scenes[3]["video"], "/tmp/explosion.mp4")

    def test_validate_and_resolve_story_assets_strict(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sub = os.path.join(tmpdir, "space")
            os.makedirs(sub)
            plate_p = os.path.join(sub, "female.png")
            bg_p = os.path.join(tmpdir, "background-dystopian.png")
            Image.new("RGB", (64, 64), (20, 20, 20)).save(plate_p)
            Image.new("RGB", (64, 64), (40, 20, 60)).save(bg_p)

            # Resolves direct + art_dir + subdirectory inside art_dir
            self.assertEqual(resolve_story_asset("female.png", art_dir=tmpdir), os.path.abspath(plate_p))
            self.assertEqual(resolve_story_asset("background-dystopian.png", art_dir=tmpdir), os.path.abspath(bg_p))

            # Valid story passes
            validate_story_assets({
                "art_dir": tmpdir,
                "scenes": [{"id": 1, "plate": "female.png", "background": "background-dystopian.png"}],
            })

            # Missing plate fails
            with self.assertRaises(ValueError):
                validate_story_assets({"art_dir": tmpdir, "scenes": [{"id": 1}]})

            # Nonexistent plate fails (no assets/art fallback)
            with self.assertRaises(FileNotFoundError):
                validate_story_assets({"art_dir": tmpdir, "scenes": [{"id": 1, "plate": "missing.png"}]})

            # Nonexistent background fails
            with self.assertRaises(FileNotFoundError):
                validate_story_assets({
                    "art_dir": tmpdir,
                    "scenes": [{"id": 1, "plate": "female.png", "background": "missing-bg.png"}],
                })

            # Standalone 3D theme does not require a plate
            validate_story_assets({"art_dir": tmpdir, "scenes": [{"id": 1, "theme": "spaceships"}]})

    def test_video_backdrop_time_stretch_no_loop_and_blender_ast(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plate_p = os.path.join(tmpdir, "female.png")
            bg_img_p = os.path.join(tmpdir, "dystopian.png")
            bg_vid_p = os.path.join(tmpdir, "fire.mp4")

            # Create a minimal plate with a red cutout region and a still background
            plate_im = Image.new("RGB", (128, 72), (30, 30, 40))
            for y in range(10, 60):
                for x in range(10, 118):
                    plate_im.putpixel((x, y), (255, 0, 0))
            plate_im.save(plate_p)
            Image.new("RGB", (128, 72), (80, 20, 20)).save(bg_img_p)

            # Generate a 2.0s synthetic color-ramping video with ffmpeg
            res = subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=red:s=128x72:r=15:d=1.0",
                    "-f", "lavfi", "-i", "color=c=blue:s=128x72:r=15:d=1.0",
                    "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
                    "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    bg_vid_p,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.assertEqual(res.returncode, 0, "ffmpeg failed to create synthetic test video")

            # 1. Slowdown test: 2.0s video stretched to 4.0s @ 15fps = 60 frames (no looping)
            slow_dir = os.path.join(tmpdir, "slow_frames")
            slow_frames = extract_video_sequence_frames(
                video_path=bg_vid_p, out_dir=slow_dir, w=128, h=72,
                total_frames=60, fps=15, prefix="bg_",
            )
            self.assertEqual(len(slow_frames), 60)
            # First frame should be red (start of clip), last frame blue (end of clip — never looped back to red)
            r0, _, b0 = Image.open(slow_frames[0]).convert("RGB").getpixel((64, 36))
            r1, _, b1 = Image.open(slow_frames[-1]).convert("RGB").getpixel((64, 36))
            self.assertGreater(r0, b0 + 100)
            self.assertGreater(b1, r1 + 100)

            # 2. Speedup test: 2.0s video compressed to 1.0s @ 15fps = 15 frames (no looping)
            fast_dir = os.path.join(tmpdir, "fast_frames")
            fast_frames = extract_video_sequence_frames(
                video_path=bg_vid_p, out_dir=fast_dir, w=128, h=72,
                total_frames=15, fps=15, prefix="bg_",
            )
            self.assertEqual(len(fast_frames), 15)
            r0f, _, b0f = Image.open(fast_frames[0]).convert("RGB").getpixel((64, 36))
            r1f, _, b1f = Image.open(fast_frames[-1]).convert("RGB").getpixel((64, 36))
            self.assertGreater(r0f, b0f + 100)
            self.assertGreater(b1f, r1f + 100)

            # 3. Blender script generation with video backdrop -> valid Python AST & non-cyclic SEQUENCE
            script_vid = generate_storymask_scene({
                "duration": 4.0,
                "fps": 15,
                "total_frames": 60,
                "clip_index": 1,
                "seed": 7,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "plate": "female.png",
                    "background": "fire.mp4",
                    "camera": {"motion": "pull_out", "start_zoom": 1.3, "end_zoom": 1.0},
                },
            })
            ast.parse(script_vid)
            self.assertIn("bg_tex.image.source = 'SEQUENCE'", script_vid)
            self.assertIn("bg_tex.image_user.use_cyclic = False", script_vid)
            self.assertIn("bg_tex.image_user.frame_duration = 60", script_vid)

            # 4. Pure 3D backdrop (no background specified) -> no StorymaskBackgroundPlate
            script_3d = generate_storymask_scene({
                "duration": 2.0,
                "fps": 15,
                "total_frames": 30,
                "clip_index": 2,
                "seed": 7,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "plate": "female.png",
                    "windows": {"stars": True, "space_objects": []},
                },
            })
            ast.parse(script_3d)
            self.assertNotIn("StorymaskBackgroundPlate", script_3d)

            # 5. Blurred letterbox strips ignore video backgrounds and resolve image artwork via art_dir
            lb_dir = os.path.join(tmpdir, "lb")
            os.makedirs(lb_dir)
            top_p, bot_p, chosen = _build_blurred_letterbox_strips(
                timeline=[
                    {"scene_meta": {"art_dir": tmpdir, "plate": "female.png", "background": "fire.mp4"}},
                    {"scene_meta": {"art_dir": tmpdir, "plate": "female.png", "background": "dystopian.png"}},
                ],
                width=128, height=72, bar_h=12, tmpdir=lb_dir, seed=1,
            )
            self.assertIsNotNone(top_p)
            self.assertIsNotNone(bot_p)
            self.assertEqual(chosen, os.path.abspath(bg_img_p))

    def test_storymask_background_theme_validation_and_export(self):
        from src.story import export_to_musicvid_project, resolve_background_theme

        self.assertEqual(resolve_background_theme(None, "spaceships"), "spaceships")
        self.assertEqual(resolve_background_theme("theme:spaceships", None), "spaceships")
        self.assertEqual(resolve_background_theme("spaceships", None), "spaceships")
        self.assertIsNone(resolve_background_theme("background-space.png", None))
        self.assertIsNone(resolve_background_theme("none", None))

        with self.assertRaises(ValueError):
            resolve_background_theme(None, "nonexistent_theme")
        with self.assertRaises(ValueError):
            resolve_background_theme(None, "storymask")
        with self.assertRaises(ValueError):
            resolve_background_theme("theme:not_a_theme", None)

        with tempfile.TemporaryDirectory() as tmpdir:
            plate_p = os.path.join(tmpdir, "cockpit.png")
            Image.new("RGB", (64, 64), (255, 0, 0)).save(plate_p)

            story = {
                "art_dir": tmpdir,
                "scenes": [
                    {
                        "id": 1,
                        "theme": "storymask",
                        "plate": "cockpit.png",
                        "background_theme": "spaceships",
                        "duration": 6.0,
                    },
                    {
                        "id": 2,
                        "theme": "storymask",
                        "plate": "cockpit.png",
                        "background": "theme:synthwave",
                        "duration": 6.0,
                    },
                ],
            }
            validate_story_assets(story)

            proj_path = os.path.join(tmpdir, "proj.json")
            compiled = compile_story_timeline(story, total_duration=12.0)
            export_to_musicvid_project(compiled, proj_path)
            import json
            with open(proj_path, "r", encoding="utf-8") as f:
                proj = json.load(f)
            self.assertEqual(proj["timeline"][0]["scene_meta"]["background_theme"], "spaceships")
            self.assertEqual(proj["timeline"][1]["scene_meta"]["background"], "theme:synthwave")

    def test_space_scene_background_validation_and_export(self):
        from src.story import export_to_musicvid_project

        with tempfile.TemporaryDirectory() as tmpdir:
            bg_p = os.path.join(tmpdir, "nebula.png")
            Image.new("RGB", (64, 64), (10, 20, 40)).save(bg_p)

            story = {
                "art_dir": tmpdir,
                "scenes": [
                    {
                        "id": 1,
                        "theme": "planets",
                        "background": "nebula.png",
                        "space_mode": 2,
                        "duration": 5.0,
                    }
                ],
            }
            validate_story_assets(story)
            tl = compile_story_timeline(story, total_duration=5.0)
            proj_path = os.path.join(tmpdir, "space_bg.musicvid.json")
            export_to_musicvid_project(tl, proj_path)

            import json
            with open(proj_path, "r", encoding="utf-8") as f:
                proj = json.load(f)
            sc0 = proj["timeline"][0]
            self.assertEqual(sc0["theme"], "planets")
            self.assertEqual(sc0["scene_meta"]["background"], "nebula.png")
            self.assertEqual(sc0["scene_meta"]["art_dir"], tmpdir)
            self.assertEqual(sc0["scene_meta"]["space_mode"], 2)

            bad_story = {
                "art_dir": tmpdir,
                "scenes": [{"id": 1, "theme": "space", "background": "missing_nebula.png"}],
            }
            with self.assertRaises(FileNotFoundError):
                validate_story_assets(bad_story)

    def test_parallax_multi_mask_natural_language_and_blender_ast(self):
        prompt = """
        scene: multiple bulding masks (building.png & buildings2.png) moving slowly in opesite directions overlaying a dystoipien background (dyst.png)
        scene: foreground trees (trees.png) moving right and skyline (city.png) moving left seamless overlaying fire.mp4
        scene: parallax masks (a.png & b.png) moving fast left overlaying spaceships theme
        """
        story = load_story(prompt)
        scenes = story["scenes"]
        self.assertEqual(len(scenes), 3)

        # Scene 1: opposite directions, slow speed, image backdrop
        s0 = scenes[0]
        self.assertEqual(s0["plate"], "building.png")
        self.assertEqual(s0["background"], "dyst.png")
        self.assertEqual(len(s0["layers"]), 2)
        self.assertEqual(s0["layers"][0]["plate"], "building.png")
        self.assertEqual(s0["layers"][1]["plate"], "buildings2.png")
        self.assertLess(s0["layers"][0]["scroll_x"], 0.0)
        self.assertGreater(s0["layers"][1]["scroll_x"], 0.0)
        self.assertLess(s0["layers"][0]["depth"], s0["layers"][1]["depth"])
        self.assertFalse(s0["layers"][0]["tile_x"])

        # Scene 2: explicit per-layer directions + seamless UV tiling + video backdrop
        s1 = scenes[1]
        self.assertEqual(s1["background"], "fire.mp4")
        self.assertEqual(len(s1["layers"]), 2)
        self.assertGreater(s1["layers"][0]["scroll_x"], 0.0)
        self.assertLess(s1["layers"][1]["scroll_x"], 0.0)
        self.assertTrue(s1["layers"][0]["tile_x"])

        # Scene 3: both moving left + 3D theme background
        s2 = scenes[2]
        self.assertIsNone(s2["background"])
        self.assertEqual(s2["background_theme"], "spaceships")
        self.assertLess(s2["layers"][0]["scroll_x"], 0.0)
        self.assertLess(s2["layers"][1]["scroll_x"], 0.0)
        self.assertLess(s2["layers"][0]["scroll_x"], s2["layers"][1]["scroll_x"])  # front faster than back

        # Validation + Blender script AST generation (both translation and UV tile modes)
        with tempfile.TemporaryDirectory() as tmpdir:
            for fname, col in (("building.png", (40, 40, 50)), ("buildings2.png", (60, 60, 70)), ("dyst.png", (90, 30, 20))):
                im = Image.new("RGB", (128, 72), col)
                if fname != "dyst.png":
                    for y in range(10, 60):
                        for x in range(10, 118):
                            im.putpixel((x, y), (255, 0, 0))
                im.save(os.path.join(tmpdir, fname))

            validate_story_assets({
                "art_dir": tmpdir,
                "scenes": [{"id": 1, "layers": s0["layers"], "background": "dyst.png"}],
            })
            with self.assertRaises(FileNotFoundError):
                validate_story_assets({
                    "art_dir": tmpdir,
                    "scenes": [{"id": 1, "layers": [{"plate": "building.png"}, {"plate": "missing_mask.png"}]}],
                })

            script_trans = generate_storymask_scene({
                "duration": 4.0,
                "fps": 15,
                "total_frames": 60,
                "clip_index": 2,
                "seed": 11,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "layers": s0["layers"],
                    "background": "dyst.png",
                },
            })
            ast.parse(script_trans)
            self.assertIn("StorymaskForegroundPlate", script_trans)
            self.assertIn("StorymaskParallaxLayer_1", script_trans)
            self.assertIn("StorymaskBackgroundPlate", script_trans)
            self.assertIn("_obj_0.keyframe_insert(data_path=\"location\"", script_trans)
            self.assertIn("_obj_1.keyframe_insert(data_path=\"location\"", script_trans)

            tiled_layers = [dict(l, tile_x=True) for l in s0["layers"]]
            script_tile = generate_storymask_scene({
                "duration": 4.0,
                "fps": 15,
                "total_frames": 60,
                "clip_index": 3,
                "seed": 13,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "layers": tiled_layers,
                    "background": "dyst.png",
                },
            })
            ast.parse(script_tile)
            self.assertIn("ShaderNodeMapping", script_tile)
            self.assertIn("extension = 'REPEAT'", script_tile)

            # Per-layer animated scale & opacity (walk-through zoom)
            walkthrough_layers = [
                {"plate": "building.png", "depth": 2.5, "start_scale": 1.0, "end_scale": 2.5, "start_opacity": 1.0, "end_opacity": 0.0},
                {"plate": "buildings2.png", "depth": 3.7, "start_scale": 1.0, "end_scale": 1.75},
            ]
            script_wt = generate_storymask_scene({
                "duration": 6.0,
                "fps": 15,
                "total_frames": 90,
                "clip_index": 4,
                "seed": 17,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "layers": walkthrough_layers,
                    "background": "dyst.png",
                },
            })
            ast.parse(script_wt)
            self.assertIn('_obj_0.keyframe_insert(data_path="scale", frame=1)', script_wt)
            self.assertIn('_obj_0.keyframe_insert(data_path="scale", frame=90)', script_wt)
            self.assertIn('_obj_1.keyframe_insert(data_path="scale", frame=1)', script_wt)
            self.assertIn('_obj_1.keyframe_insert(data_path="scale", frame=90)', script_wt)
            self.assertIn('_op_0.inputs[1].keyframe_insert(data_path="default_value", frame=90)', script_wt)

    def test_background_lightning_fx_parsing_and_blender_ast(self):
        from src.blender.themes.storymask import _normalize_lightning_fx, _plan_lightning_events

        # Normalization helper
        self.assertIsNone(_normalize_lightning_fx(False))
        self.assertIsNone(_normalize_lightning_fx("none"))
        self.assertIsNone(_normalize_lightning_fx("off"))
        self.assertEqual(_normalize_lightning_fx(True), "normal")
        self.assertEqual(_normalize_lightning_fx("subtle"), "subtle")
        self.assertEqual(_normalize_lightning_fx("sheet"), "sheet")
        self.assertEqual(_normalize_lightning_fx("intense"), "intense")

        # Natural language inference in story.py
        nl = """
        scene: piano plate (piano.png) over stormy field (field.png) with lightning
        scene: calm cockpit (cockpit.png) over nebula (nebula.png)
        """
        story = load_story(nl)
        self.assertTrue(story["scenes"][0]["cinematic_fx"]["lightning"])
        self.assertFalse(story["scenes"][1]["cinematic_fx"]["lightning"])

        # Strike planner respects modes and frame bounds
        ev_normal = _plan_lightning_events(total_frames=90, fps=15, duration=6.0, mode="normal", seed=7)
        self.assertTrue(any(e["kind"] == "bolt" for e in ev_normal))
        self.assertTrue(all(1 <= e["frame"] <= 90 for e in ev_normal))
        ev_sheet = _plan_lightning_events(total_frames=90, fps=15, duration=6.0, mode="sheet", seed=7)
        self.assertTrue(len(ev_sheet) >= 2)
        self.assertTrue(all(e["kind"] == "sheet" for e in ev_sheet))

        with tempfile.TemporaryDirectory() as tmpdir:
            for fname, col in (("fg.png", (30, 30, 40)), ("mid.png", (50, 50, 60)), ("storm.png", (15, 20, 35))):
                im = Image.new("RGB", (128, 72), col)
                if fname != "storm.png":
                    for y in range(10, 60):
                        for x in range(10, 118):
                            im.putpixel((x, y), (255, 0, 0))
                im.save(os.path.join(tmpdir, fname))

            layers = [
                {"plate": "fg.png", "depth": 2.5},
                {"plate": "mid.png", "depth": 4.2},
            ]

            # 1) Normal lightning with 2D background + multiple layers
            script_on = generate_storymask_scene({
                "duration": 6.0,
                "fps": 15,
                "total_frames": 90,
                "clip_index": 1,
                "seed": 42,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "layers": layers,
                    "background": "storm.png",
                    "beat_events": {"crashes": [1.5, 4.2], "snares": [2.8], "kicks": [0.5]},
                    "cinematic_fx": {"lightning": True},
                },
            })
            ast.parse(script_on)
            self.assertIn("bg_lightning_emit", script_on)
            self.assertIn("BackgroundLightningBolt_", script_on)
            self.assertIn("BackgroundLightningGlow_", script_on)
            self.assertIn("_core_obj.location = (0.0, _ln_bolt_y, 0.0)", script_on)
            self.assertIn("_glow_obj.location = (0.0, _ln_glow_y, 0.0)", script_on)
            self.assertIn("_core_mat.blend_method = 'OPAQUE'", script_on)
            self.assertIn("_b_obj.hide_render = True", script_on)
            # Foreground & parallax layers must NOT be modified by lightning
            self.assertNotIn("_emit_0.inputs['Strength'].keyframe_insert", script_on)
            self.assertNotIn("_emit_1.inputs['Strength'].keyframe_insert", script_on)
            self.assertNotIn("sun_data.keyframe_insert", script_on)
            # Verify bolt_y is strictly behind max_layer_depth (4.2)
            import re
            m = re.search(r"_ln_bolt_y = ([0-9.]+)", script_on)
            self.assertIsNotNone(m)
            self.assertGreater(float(m.group(1)), 4.2)

            # 2) Sheet-only lightning: flashes background without bolt geometry
            script_sheet = generate_storymask_scene({
                "duration": 6.0,
                "fps": 15,
                "total_frames": 90,
                "clip_index": 2,
                "seed": 42,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "plate": "fg.png",
                    "background": "storm.png",
                    "cinematic_fx": {"lightning": "sheet"},
                },
            })
            ast.parse(script_sheet)
            self.assertIn("bg_lightning_emit", script_sheet)
            self.assertNotIn("BackgroundLightningBolt_", script_sheet)

            # 3) Pure 3D world background (background="none")
            script_world = generate_storymask_scene({
                "duration": 6.0,
                "fps": 15,
                "total_frames": 90,
                "clip_index": 3,
                "seed": 42,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "plate": "fg.png",
                    "background": "none",
                    "cinematic_fx": {"lightning": True},
                },
            })
            ast.parse(script_world)
            self.assertIn("_w_bg.inputs['Strength'].keyframe_insert", script_world)
            self.assertIn("BackgroundLightningBolt_", script_world)

            # 4) Disabled lightning emits no lightning code
            script_off = generate_storymask_scene({
                "duration": 6.0,
                "fps": 15,
                "total_frames": 90,
                "clip_index": 4,
                "seed": 42,
                "is_draft": True,
                "scene_meta": {
                    "art_dir": tmpdir,
                    "plate": "fg.png",
                    "background": "storm.png",
                    "cinematic_fx": {"lightning": False},
                },
            })
            ast.parse(script_off)
            self.assertNotIn("bg_lightning_emit", script_off)
            self.assertNotIn("BackgroundLightningBolt_", script_off)

    def test_blue_mask_transparent_window_with_hud(self):
        """Blue (0x0000FF) mask acts as transparent window cutout with holographic HUD overlay."""
        from PIL import Image
        import numpy as np
        from src.storymask import process_plate_sequence

        with tempfile.TemporaryDirectory() as tmpdir:
            plate_path = os.path.join(tmpdir, "cockpit.png")
            out_dir = os.path.join(tmpdir, "out")
            arr = np.zeros((240, 320, 4), dtype=np.uint8)
            arr[:, :, :3] = (30, 35, 42)
            arr[:, :, 3] = 255
            # Red window on left, Blue HUD window in center
            arr[20:100, 15:90, :3] = (255, 0, 0)
            arr[40:200, 100:240, :3] = (0, 0, 255)
            Image.fromarray(arr, mode="RGBA").save(plate_path)

            res = process_plate_sequence(
                input_path=plate_path,
                output_dir=out_dir,
                total_frames=2,
                fps=15,
                duration=0.2,
                glass_opacity=0.0,
            )
            self.assertGreater(res["window_pixels"], 0)
            self.assertEqual(len(res["terminals"]), 1)
            self.assertEqual(res["terminals"][0]["mask"], "blue")

            out_arr = np.array(Image.open(res["first_frame_path"]).convert("RGBA"))
            # Red window should be transparent
            self.assertEqual(int(out_arr[60, 50, 3]), 0)
            # Blue region should have both transparent background pixels and glowing HUD pixels
            blue_region_alpha = out_arr[45:195, 105:235, 3]
            self.assertTrue(np.any(blue_region_alpha == 0))
            self.assertTrue(np.any(blue_region_alpha > 100))

            # Also verify draft mode (downscaling >640px plate after pre-keying) preserves the blue HUD
            draft_plate = os.path.join(tmpdir, "cockpit_hd.png")
            draft_out = os.path.join(tmpdir, "out_draft")
            arr_hd = np.zeros((576, 1024, 4), dtype=np.uint8)
            arr_hd[:, :, :3] = (30, 35, 42)
            arr_hd[:, :, 3] = 255
            arr_hd[40:200, 40:250, :3] = (255, 0, 0)
            arr_hd[150:420, 360:660, :3] = (0, 0, 255)
            Image.fromarray(arr_hd, mode="RGBA").save(draft_plate)
            res_draft = process_plate_sequence(
                input_path=draft_plate,
                output_dir=draft_out,
                total_frames=2,
                fps=15,
                duration=0.2,
                glass_opacity=0.0,
                is_draft=True,
            )
            self.assertEqual(len(res_draft["terminals"]), 1)
            self.assertEqual(res_draft["terminals"][0]["mask"], "blue")
            draft_arr = np.array(Image.open(res_draft["first_frame_path"]).convert("RGBA"))
            self.assertTrue(np.any(draft_arr[:, :, 3] > 100))
            # Check inside the downscaled blue region (~62.5% of 1024x576 -> 640x360)
            self.assertTrue(np.any(draft_arr[100:250, 230:400, 3] > 100))
            self.assertTrue(np.any(draft_arr[100:250, 230:400, 3] == 0))


if __name__ == "__main__":
    unittest.main()
