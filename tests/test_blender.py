import ast
import unittest

from src.blender import (
    build_scene_script,
    is_blender_available,
    render_blender_clip,
)
from src.blender.registry import resolve_scene_type, resolve_fx_mode


class TestBlenderModularRefactor(unittest.TestCase):

    def test_theme_resolution(self):
        """Verifies theme aliases resolve to the proper archetypes."""
        self.assertEqual(resolve_scene_type("doom")[0], "doom")
        self.assertEqual(resolve_scene_type("e1m1")[0], "doom")
        self.assertEqual(resolve_scene_type("backrooms")[0], "backrooms")
        self.assertEqual(resolve_scene_type("vhs")[0], "backrooms")
        self.assertEqual(resolve_scene_type("liminal")[0], "backrooms")
        self.assertEqual(resolve_scene_type("outrun")[0], "synthwave")
        self.assertEqual(resolve_scene_type("grid")[0], "op_art")
        self.assertEqual(resolve_scene_type("battlezone")[0], "vector_arcade")
        self.assertEqual(resolve_scene_type("bismuth")[0], "prismatic")
        self.assertEqual(resolve_scene_type("collider")[0], "quantum")
        self.assertEqual(resolve_scene_type("terrain")[0], "landscape")
        self.assertEqual(resolve_scene_type("cityscape")[0], "spectrum_city")
        self.assertEqual(resolve_scene_type("monolith")[0], "spectrum_city")
        self.assertEqual(resolve_scene_type("highway")[0], "note_highway")
        self.assertEqual(resolve_scene_type("laser_track")[0], "note_highway")
        self.assertEqual(resolve_scene_type("turntable")[0], "turntable")
        self.assertEqual(resolve_scene_type("vinyl")[0], "turntable")
        self.assertEqual(resolve_scene_type("wipeout_circuit")[0], "wipeout_circuit")
        self.assertEqual(resolve_scene_type("wipeout")[0], "wipeout_circuit")
        self.assertEqual(resolve_scene_type("glider_recon")[0], "glider_recon")
        self.assertEqual(resolve_scene_type("wireframe_city")[0], "glider_recon")
        self.assertEqual(resolve_scene_type("tactical_recon")[0], "glider_recon")
        self.assertEqual(resolve_scene_type("mainframe_vault")[0], "mainframe_vault")
        self.assertEqual(resolve_scene_type("supercomputer")[0], "mainframe_vault")
        self.assertEqual(resolve_scene_type("modular_rack")[0], "modular_rack")
        self.assertEqual(resolve_scene_type("eurorack")[0], "modular_rack")
        self.assertEqual(resolve_scene_type("fleet")[0], "spaceships")
        self.assertEqual(resolve_scene_type("warp")[0], "starfield_warp")
        self.assertEqual(resolve_scene_type("unknown_random")[0], "space")

    def test_auto_fx_mode_assignment(self):
        """Verifies automatic bloom glare for warp and procedural themes."""
        self.assertEqual(resolve_fx_mode("synthwave", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("spectrum_city", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("note_highway", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("wipeout_circuit", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("glider_recon", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("mainframe_vault", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("modular_rack", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("doom", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("backrooms", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("starfield_warp", 0, "none"), "bloom_glare")
        self.assertEqual(resolve_fx_mode("space", 5, "none"), "bloom_glare")
        # Explicit FX should be preserved
        self.assertEqual(resolve_fx_mode("synthwave", 0, "lens_distortion"), "lens_distortion")

    def test_all_themes_generate_valid_python_ast(self):
        """Ensures generated scripts for every archetype parse as valid Python AST."""
        themes = [
            "space",
            "spaceships",
            "starfield_warp",
            "trippy",
            "landscape",
            "synthwave",
            "vector_arcade",
            "prismatic",
            "quantum",
            "backrooms",
            "op_art",
            "doom",
            "spectrum_city",
            "note_highway",
            "turntable",
            "wipeout_circuit",
            "glider_recon",
            "mainframe_vault",
            "modular_rack",
            "fallback_custom",
        ]
        for t in themes:
            script = build_scene_script(
                theme_name=t,
                clip_index=1,
                width=640,
                height=480,
                fps=30,
                duration=4.0,
                frames_dir="/tmp/test_frames",
                blender_fx="none",
                seed=42,
            )
            # Must parse without syntax errors
            try:
                tree = ast.parse(script)
                self.assertIsNotNone(tree)
            except SyntaxError as e:
                self.fail(f"Theme '{t}' generated invalid Python AST: {e}")

            # Verify basic required constructs in script
            self.assertIn("bpy.ops.wm.read_factory_settings", script)
            self.assertIn("/tmp/test_frames/f_", script)
            self.assertIn("scene.render.resolution_x = 640", script)
            self.assertIn("scene.render.resolution_y = 480", script)

    def test_backrooms_modes_bright_maze_and_fast_motion(self):
        """Verifies all 4 Backrooms archetypes generate valid AST with bright area lighting, procedural textures, and real-time speed."""
        from src.blender.themes import backrooms as br_theme
        raw_br_code = br_theme.generate_scene({})
        self.assertNotIn("BackroomsFloorGrid", raw_br_code)
        self.assertNotIn("primitive_torus_add", raw_br_code)
        for clip_idx in range(4):
            script = build_scene_script(
                theme_name="backrooms",
                clip_index=clip_idx,
                width=640,
                height=480,
                fps=30,
                duration=12.0,
                frames_dir="/tmp/test_br",
                blender_fx="none",
                seed=101,
            )
            tree = ast.parse(script)
            self.assertIsNotNone(tree)
            self.assertIn("type='AREA'", script)
            self.assertIn("ShaderNodeTexBrick", script)
            self.assertIn("speed_mps", script)
            self.assertIn("BackroomsLightsOff", script)
            self.assertIn("_add_floor_with_pit", script)
            self.assertIn("corridor_cells", script)
            self.assertIn("_build_lone_chair", script)
            self.assertIn("_can_noclip_prop", script)
            self.assertIn("BackroomsPropCautionSigns", script)
            self.assertIn("BackroomsExitSignMat", script)
            self.assertIn("BackroomsStairsToNowhere", script)
            self.assertIn("glance_targets", script)
            self.assertIn("_junction_look_state", script)
            self.assertIn("BackroomsFinalAmbushEntity", script)
            self.assertIn("BackroomsPropFireAlarms", script)

    def test_new_eevee_themes_all_camera_modes_and_midi(self):
        """Verifies wipeout_circuit, glider_recon (5 sectors), mainframe_vault (4 maze rooms), and modular_rack (canyon + portal flythrough) with audio/MIDI sync."""
        from types import SimpleNamespace
        from src.cli import parse_args
        from src.main import _segment_scene_meta
        from src.video_source import slugify
        from src.blender.backrooms_media import extract_segment_audio_features

        sample_notes = [
            (0.0, 0.4, 0, 0.85, 42, 0),
            (0.5, 1.0, 2, 0.95, 60, 0),
            (1.1, 1.6, 4, 0.75, 76, 0),
        ]
        w_ov, s_ov, steps = extract_segment_audio_features(
            audio_path=None, start_time=0.0, duration=2.0, total_frames=30, fps=15, seed=99, crt_hz=10.0
        )
        audio_feat = {"wave_overview": w_ov, "spec_overview": s_ov, "steps": steps, "hz": 10.0}
        sc_meta = {
            "title": "Orbital Test",
            "bpm": 174.0,
            "section_label": "DROP",
            "kicks": [0.0, 0.7, 1.4],
            "beat_hits": [0.35, 1.05],
        }

        # Verify _segment_scene_meta gating
        args_mock = SimpleNamespace(inaudio=None, title="Orbital Test", config_data={})
        midi_mock = SimpleNamespace(bpm=174.0, kicks=[(0.2, 110)], snares=[(0.5, 100)], crashes=[], section_markers=[(0.0, "DROP")])
        self.assertIsNone(_segment_scene_meta("space", args_mock, midi_mock, [], 0.0, 4.0))
        self.assertIsNone(_segment_scene_meta("wipeout_circuit", args_mock, midi_mock, [], 0.0, 4.0))
        for th in ("glider_recon", "mainframe_vault", "modular_rack"):
            meta_out = _segment_scene_meta(th, args_mock, midi_mock, [1.2], 0.0, 4.0, section_label="DROP")
            self.assertIsNotNone(meta_out)
            self.assertEqual(meta_out["bpm"], 174.0)
            self.assertEqual(meta_out["section_label"], "DROP")

        for theme, alias, n_modes in [
            ("wipeout_circuit", "wipeout", 4),
            ("glider_recon", "wireframe_city", 5),
            ("mainframe_vault", "supercomputer", 4),
            ("modular_rack", "eurorack", 4),
        ]:
            self.assertEqual(slugify(alias), theme)
            args = parse_args([
                "-inaudio", "a.wav", "-inmidi", "a.mid", "-outvideo", "o.mp4",
                "-themes", alias,
            ])
            self.assertEqual(args.theme_list, [theme])

            for clip_idx in range(n_modes):
                for notes_arg in (sample_notes, None):
                    script = build_scene_script(
                        theme_name=theme,
                        clip_index=clip_idx,
                        width=320,
                        height=200,
                        fps=15,
                        duration=2.0,
                        frames_dir=f"/tmp/test_{theme}",
                        blender_fx="none",
                        seed=123,
                        midi_notes=notes_arg,
                        scene_meta=sc_meta if theme != "wipeout_circuit" else None,
                        audio_features=audio_feat if theme != "wipeout_circuit" else None,
                    )
                    tree = ast.parse(script)
                    self.assertIsNotNone(tree)
                    self.assertIn("scene.render.engine = 'BLENDER_EEVEE'", script)
                    if theme == "glider_recon":
                        self.assertNotIn("TwinBeacon", script)
                        self.assertIn("GR_HudScope", script)
                        self.assertIn("GR_FFTSpire_", script)
                    elif theme == "mainframe_vault":
                        self.assertIn("MV_OpenFrames", script)
                        self.assertIn("MV_LEDAlt_", script)
                    elif theme == "modular_rack":
                        self.assertIn("MR_BraidedSheath", script)
                        self.assertIn("MR_RearPCBs", script)
                        self.assertIn("MR_TubeFilaments", script)

    def test_space_and_planets_background_image_compositor(self):
        """Verifies space/planets themes resolve backdrop PNGs and wire Compositor AlphaOver."""
        import os
        import tempfile

        self.assertEqual(resolve_scene_type("planets")[0], "planets")
        self.assertEqual(resolve_scene_type("cosmic_planets")[0], "planets")

        with tempfile.TemporaryDirectory() as tmpdir:
            bg_png = os.path.join(tmpdir, "space_backdrop.png")
            with open(bg_png, "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n")

            for theme_name in ("space", "planets", "spaceships"):
                script = build_scene_script(
                    theme_name=theme_name,
                    clip_index=1,
                    width=320,
                    height=180,
                    fps=15,
                    duration=2.0,
                    frames_dir=tmpdir,
                    blender_fx="none",
                    seed=42,
                    scene_meta={"background": "space_backdrop.png", "art_dir": tmpdir, "space_mode": 1},
                )
                ast.parse(script)
                self.assertIn(f"bg_image_path = {os.path.abspath(bg_png)!r}", script)
                self.assertIn("CompositorNodeImage", script)
                self.assertIn("CompositorNodeScale", script)
                self.assertIn("CompositorNodeAlphaOver", script)
                self.assertIn("scene.render.film_transparent = True", script)
                self.assertIn("_forced_space_mode = 1", script)

    def test_dark_nebula_and_dark_vortex_themes(self):
        """Verifies dark_nebula and dark_vortex resolve cleanly as standalone and storymask background themes."""
        from src.blender.registry import resolve_fx_mode
        from src.story import resolve_background_theme
        from src.video_source import slugify

        for canonical, alias in (("dark_nebula", "witch_space"), ("dark_vortex", "eclipse_vortex")):
            self.assertEqual(resolve_scene_type(canonical)[0], canonical)
            self.assertEqual(resolve_scene_type(alias)[0], canonical)
            self.assertEqual(slugify(canonical), canonical)
            self.assertEqual(slugify(alias), canonical)
            self.assertEqual(resolve_fx_mode(canonical, 1, "none"), "bloom_glare")
            self.assertEqual(resolve_background_theme(f"theme:{canonical}", None), canonical)
            self.assertEqual(resolve_background_theme(None, canonical), canonical)

            script = build_scene_script(
                theme_name=canonical,
                clip_index=1,
                width=640,
                height=360,
                fps=15,
                duration=6.0,
                frames_dir="/tmp",
                blender_fx="none",
                seed=42,
                midi_notes=[(1.8, 2.0, 0, 120, 36, 0), (4.1, 4.3, 0, 115, 38, 0)],
            )
            ast.parse(script)
            self.assertIn("AgX - Punchy", script)
            self.assertIn("surface_render_method = 'BLENDED'", script)


if __name__ == "__main__":
    unittest.main()
