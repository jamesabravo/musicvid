import os
import subprocess
import tempfile
import unittest

import numpy as np

from src.bottom_visualizers import create_backrooms_vhs_osd_mov
from src.fx_compositor import FxCompositor
from src.midi_analyzer import MidiAnalysis
from src.ntsc_vhs import (
    DEFAULT_PRESET_PATH,
    NTSC_SETTING_TYPES,
    apply_ntsc_vhs_to_segment,
    ensure_ntsc_vhs_binary,
    load_ntsc_preset,
    preset_to_cli_args,
)


class TestNativeNtscVhsEngine(unittest.TestCase):

    def test_compile_and_preset_cli_mapping(self):
        """Verifies native C ntsc_vhs compiles cleanly and maps all 60 ntsc-rs v1 JSON keys."""
        bin_path = ensure_ntsc_vhs_binary(force_rebuild=True)
        self.assertIsNotNone(bin_path, "Expected gcc/clang to compile src/native/ntsc_vhs.c")
        self.assertTrue(os.path.isfile(bin_path) and os.access(bin_path, os.X_OK))

        preset = load_ntsc_preset(DEFAULT_PRESET_PATH, overrides={"tape_speed": "sp", "vhs_edge_wave": 0.9})
        self.assertEqual(preset["vhs_tape_speed"], 1)
        self.assertAlmostEqual(preset["vhs_edge_wave"], 0.9, places=4)
        for key in NTSC_SETTING_TYPES:
            self.assertIn(key, preset, f"Default preset missing ntsc-rs key: {key}")

        cli_args = preset_to_cli_args(preset, seed=1996)
        self.assertIn("--vhs_tape_speed", cli_args)
        self.assertIn("--random_seed", cli_args)

    def test_deterministic_signal_and_viewport_bounds(self):
        """Verifies deterministic RNG, chroma bleed, and strict cinema letterbox viewport isolation."""
        bin_path = ensure_ntsc_vhs_binary()
        self.assertIsNotNone(bin_path)

        w, h = 320, 200
        vp_top, vp_bot = 24, 176
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        # Fill active Backrooms yellow corridor viewport with a sharp vertical red/white pillar in the middle
        frame[vp_top:vp_bot, :, :] = (196, 172, 62)
        frame[vp_top + 10:vp_bot - 10, 140:170, :] = (240, 35, 35)
        frame[vp_top + 10:vp_bot - 10, 170:190, :] = (250, 250, 250)

        preset = load_ntsc_preset()
        cmd_a = [
            bin_path, "--width", str(w), "--height", str(h),
            "--vp-top", str(vp_top), "--vp-bottom", str(vp_bot),
            "--frame-offset", "10",
        ] + preset_to_cli_args(preset, seed=777)

        out_a1 = subprocess.check_output(cmd_a, input=frame.tobytes())
        out_a2 = subprocess.check_output(cmd_a, input=frame.tobytes())
        self.assertEqual(out_a1, out_a2, "Same seed and frame_offset must produce bit-identical output")

        cmd_b = [
            bin_path, "--width", str(w), "--height", str(h),
            "--vp-top", str(vp_top), "--vp-bottom", str(vp_bot),
            "--frame-offset", "11",
        ] + preset_to_cli_args(preset, seed=777)
        out_b = subprocess.check_output(cmd_b, input=frame.tobytes())
        self.assertNotEqual(out_a1, out_b, "Advancing frame_offset must advance NTSC subcarrier phase and tape noise")

        arr = np.frombuffer(out_a1, dtype=np.uint8).reshape((h, w, 3))
        # Cinema letterbox mattes outside [vp_top..vp_bot) must stay completely untouched black
        self.assertEqual(int(arr[:vp_top].max()), 0)
        self.assertEqual(int(arr[vp_bot:].max()), 0)
        # Viewport interior must show active analog signal variation (chroma bleed, ringing, head switching)
        diff = np.abs(arr[vp_top:vp_bot].astype(np.int16) - frame[vp_top:vp_bot].astype(np.int16))
        self.assertGreater(float(diff.mean()), 4.0)

    def test_streaming_segment_with_pretape_pixel_rom_osd_and_compositor(self):
        """Verifies FFmpeg -> ntsc_vhs -> FFmpeg segment streaming and full FxCompositor Backrooms render."""
        audio_path = os.path.abspath("examples/Skyline.wav")
        midi_path = os.path.abspath("examples/Skyline.mid")
        if not (os.path.isfile(audio_path) and os.path.isfile(midi_path)):
            self.skipTest("Example Skyline assets not present")

        with tempfile.TemporaryDirectory() as tmpdir:
            src_mp4 = os.path.join(tmpdir, "clean_br.mp4")
            # Generate a 2-second clean yellow test corridor clip
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", "testsrc2=s=320x200:r=15:d=2.0",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", src_mp4,
                ],
                check=True,
            )

            osd_mov = os.path.join(tmpdir, "osd_rom.mov")
            create_backrooms_vhs_osd_mov(
                320, 200, 2.0, osd_mov, [(0.0, 2.0)],
                top_inset=24, bot_inset=28, fps=2, seed=1996,
                pixel_rom=True, include_scanlines=False,
            )
            self.assertTrue(os.path.isfile(osd_mov) and os.path.getsize(osd_mov) > 500)

            vhs_seg = os.path.join(tmpdir, "vhs_seg.mp4")
            ok = apply_ntsc_vhs_to_segment(
                input_clip=src_mp4,
                output_clip=vhs_seg,
                width=320,
                height=200,
                fps=15,
                duration=2.0,
                vf_pre_filters=["hflip"],
                osd_mov_path=osd_mov,
                osd_start_time=0.0,
                osd_enable_expr="1",
                vp_top=24,
                vp_bottom=176,
                frame_offset=0,
                seed=1996,
                is_draft=True,
            )
            self.assertTrue(ok)
            self.assertTrue(os.path.isfile(vhs_seg) and os.path.getsize(vhs_seg) > 1000)

            # Full FxCompositor integration check on a Backrooms timeline
            midi = MidiAnalysis(midi_path)
            timeline = [{
                "clip": src_mp4,
                "theme": "backrooms",
                "start_time": 0.0,
                "end_time": 2.0,
                "duration": 2.0,
                "camera": "zoom_in",
                "flip_h": False,
                "speed": 1.0,
                "section_label": "LEVEL 0",
                "is_section_start": True,
            }]
            final_mp4 = os.path.join(tmpdir, "final_backrooms.mp4")
            comp = FxCompositor(width=320, height=200, fps=15)
            comp.render(
                timeline=timeline,
                audio_path=audio_path,
                output_path=final_mp4,
                midi_analysis=midi,
                preview_duration=2.0,
                is_draft=True,
                overlay_style="cinematic_letterbox",
            )
            self.assertTrue(os.path.isfile(final_mp4) and os.path.getsize(final_mp4) > 2000)


if __name__ == "__main__":
    unittest.main()
