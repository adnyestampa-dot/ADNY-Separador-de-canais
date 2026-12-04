"""Realces finos: retirar preenchimento sem perder linhas nem alterar cores."""
from __future__ import annotations

from dataclasses import replace
import unittest

import numpy as np
from PIL import Image

from packages.prepress.models import JointCleanupConfig
from packages.skills.fav8_plus import Fav8Config, Fav8Engine, SimProcessConfig
from packages.skills.fav8_plus.highlights import adaptive_highlight, balanced_highlight, fine_highlight, highlight_recipe, monochrome


class HighlightTests(unittest.TestCase):
    @staticmethod
    def art():
        pixels = np.zeros((256, 256, 3), dtype=np.uint8)
        pixels[16:112, 16:112] = 255
        pixels[16:112, 160:163] = 255
        pixels[180:188, 20:28] = (0, 18, 255)
        pixels[180:188, 40:48] = (0, 167, 167)
        pixels[180:188, 60:68] = (255, 0, 200)
        return Image.fromarray(pixels)

    def test_flat_fill_removed_but_thin_line_remains(self):
        result = Fav8Engine(Fav8Config(sim_process=SimProcessConfig(enabled=True))).separate(self.art())
        mask = result.channels["top_white"]
        self.assertFalse(np.any(mask[32:96, 32:96]))
        self.assertGreater(float(mask[64, 161]), 0.7)
        self.assertLessEqual(float(mask.max()), 0.8)

    def test_small_bright_point_survives_refinement(self):
        mask = np.zeros((64, 64), dtype=np.float32)
        mask[32, 32] = 1
        refined = fine_highlight(mask)
        self.assertGreater(float(refined[32, 32]), 0.7)
        self.assertEqual(np.count_nonzero(refined), 1)

    def test_refinement_leaves_all_other_plates_identical_after_cleanup(self):
        config = Fav8Config(
            sim_process=SimProcessConfig(enabled=True),
            joint_cleanup=JointCleanupConfig(mode="auto", threshold=0.032, min_area_px=6),
        )
        fine = Fav8Engine(config).separate(self.art())
        broad = Fav8Engine(replace(config, sim_process=replace(
            config.sim_process, top_white_method="rgb_adaptive",
        ))).separate(self.art())
        for key in fine.channels:
            if key != "top_white":
                np.testing.assert_array_equal(fine.channels[key], broad.channels[key], err_msg=key)
        self.assertGreater(float(broad.channels["top_white"][64, 64]), 0.9)
        for key in ("blue_300", "turquoise_312", "purple_253"):
            self.assertGreater(float(fine.channels[key].max()), 0.3, key)

    def test_transparent_pixels_and_saturated_colors_do_not_receive_white(self):
        pixels = np.zeros((64, 64, 4), dtype=np.uint8)
        pixels[..., :3] = 255
        pixels[16:48, 16:19] = (255, 255, 255, 128)
        pixels[16:48, 40:43] = (255, 0, 0, 255)
        result = Fav8Engine(Fav8Config(sim_process=SimProcessConfig(enabled=True))).separate(Image.fromarray(pixels))
        mask = result.channels["top_white"]
        self.assertFalse(np.any(mask[pixels[..., 3] == 0]))
        self.assertFalse(np.any(mask[16:48, 40:43]))
        self.assertTrue(np.all(mask <= pixels[..., 3].astype(np.float32) / 255))
        self.assertGreater(float(mask[32, 17]), 0)

    def test_analysis_varies_controls_and_levels_with_art(self):
        alpha = np.ones((16, 16), dtype=np.float32)
        dark_controls, dark_white = highlight_recipe(np.full((16, 16, 3), 0.3, np.float32), alpha)
        bright_controls, bright_white = highlight_recipe(np.full((16, 16, 3), 0.95, np.float32), alpha)
        self.assertGreater(bright_controls["red"], dark_controls["red"])
        self.assertGreater(bright_white, dark_white)
        self.assertTrue(210 <= dark_white <= bright_white <= 254)
        self.assertEqual(float(monochrome(np.array([[[1, 0, 0]]], np.float32), bright_controls)[0, 0]), 0)

    def test_spot_export_retains_density_limit_without_extra_byte(self):
        mask = np.zeros((32, 32), dtype=np.float32)
        mask[16, 16] = 1
        refined = fine_highlight(mask)
        exported_density = 255 - (np.clip(1 - refined, 0, 1) * 255).astype(np.uint8)
        self.assertEqual(int(exported_density[16, 16]), 204)
        self.assertEqual(np.count_nonzero(exported_density), 1)

    def test_configuration_round_trip_and_invalid_method(self):
        for method in ("rgb_balanced", "rgb_fine", "rgb_adaptive", "nnls"):
            config = SimProcessConfig(enabled=True, top_white_method=method)
            self.assertEqual(SimProcessConfig.from_dict(config.to_dict()), config)
        with self.assertRaisesRegex(ValueError, "top_white_method"):
            SimProcessConfig(top_white_method="unknown")

    def test_weak_neutral_lines_are_captured_instead_of_cut(self):
        pixels = np.zeros((64, 64, 3), dtype=np.float32)
        pixels[8:56, 30:33] = 64 / 255
        alpha = np.ones((64, 64), dtype=np.float32)
        reference, _ = adaptive_highlight(pixels, alpha)
        old = fine_highlight(reference)
        balanced, _ = balanced_highlight(pixels, alpha, reference)
        self.assertEqual(float(old[32, 31]), 0)
        self.assertGreater(float(balanced[32, 31]), .02)

    def test_balanced_preserves_existing_highlights_and_density_ceiling(self):
        pixels = np.zeros((64, 64, 3), dtype=np.float32)
        pixels[8:56, 10:13] = .25
        pixels[8:56, 30:33] = .55
        pixels[8:56, 50:53] = 1
        alpha = np.ones((64, 64), dtype=np.float32)
        reference, _ = adaptive_highlight(pixels, alpha)
        old = fine_highlight(reference)
        balanced, _ = balanced_highlight(pixels, alpha, reference)
        self.assertTrue(np.all(balanced >= old))
        self.assertLessEqual(float(balanced.max()), .8)
        self.assertGreater(float(balanced[32, 51]), .7)

    def test_balancing_changes_only_highlight_after_joint_cleanup(self):
        config = Fav8Config(
            sim_process=SimProcessConfig(enabled=True),
            joint_cleanup=JointCleanupConfig(mode="auto", threshold=.032, min_area_px=6),
        )
        balanced = Fav8Engine(config).separate(self.art())
        old = Fav8Engine(replace(config, sim_process=replace(config.sim_process, top_white_method="rgb_fine"))).separate(self.art())
        for key in balanced.channels:
            if key != "top_white":
                np.testing.assert_array_equal(balanced.channels[key], old.channels[key], err_msg=key)
        self.assertTrue(np.all(balanced.channels["top_white"] >= old.channels["top_white"]))


if __name__ == "__main__":
    unittest.main()
