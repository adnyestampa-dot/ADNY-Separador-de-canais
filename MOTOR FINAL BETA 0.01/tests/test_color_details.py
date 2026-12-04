"""Cores de detalhes não podem desaparecer quando aumenta o fundo da arte."""
from __future__ import annotations

import unittest

import numpy as np
from PIL import Image

from packages.prepress.models import JointCleanupConfig
from packages.skills.fav8_plus import Fav8Config, Fav8Engine, SimProcessConfig


class ColorDetailTests(unittest.TestCase):
    @staticmethod
    def separate(size, legacy_coverage=0.0):
        pixels = np.zeros((size, size, 3), dtype=np.uint8)
        pixels[12:20, 12:20] = (0, 18, 255)
        pixels[28:36, 28:36] = (0, 167, 167)
        pixels[44:52, 44:52] = (255, 0, 200)
        config = Fav8Config(
            sim_process=SimProcessConfig(enabled=True, min_plate_coverage=legacy_coverage),
            joint_cleanup=JointCleanupConfig(mode="auto", threshold=0.032, min_area_px=6),
        )
        return Fav8Engine(config).separate(Image.fromarray(pixels))

    def test_small_blue_cyan_and_magenta_details_remain(self):
        result = self.separate(256)
        for key, position in (("blue_300", 16), ("turquoise_312", 32), ("purple_253", 48)):
            mask = result.channels[key]
            self.assertGreater(float(mask[position, position]), 0.3, key)
            self.assertLess(float((mask > 0.08).mean()), 0.004, key)

    def test_black_padding_does_not_change_detail_density(self):
        small = self.separate(64)
        padded = self.separate(256)
        for key, origin in (("blue_300", 12), ("turquoise_312", 28), ("purple_253", 44)):
            np.testing.assert_array_equal(
                small.channels[key][origin:origin + 8, origin:origin + 8],
                padded.channels[key][origin:origin + 8, origin:origin + 8],
            )

    def test_old_saved_area_limit_cannot_remove_details(self):
        result = self.separate(256, legacy_coverage=0.004)
        self.assertGreater(float(result.channels["blue_300"][16, 16]), 0.3)
        self.assertGreater(float(result.channels["turquoise_312"][32, 32]), 0.3)

    def test_colors_not_assigned_by_solver_stay_empty(self):
        config = Fav8Config(sim_process=SimProcessConfig(enabled=True))
        result = Fav8Engine(config).separate(Image.new("RGB", (32, 32), (255, 0, 0)))
        self.assertFalse(np.any(result.channels["blue_300"]))
        self.assertFalse(np.any(result.channels["turquoise_312"]))


if __name__ == "__main__":
    unittest.main()
