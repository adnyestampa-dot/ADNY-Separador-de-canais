"""Cinza aprovado: médios neutros e desconto coerente com o piso de tinta."""
from __future__ import annotations

from dataclasses import replace
import unittest

import numpy as np

from packages.skills.fav8_plus import Fav8Config, Fav8Engine, SimProcessConfig


class GrayTests(unittest.TestCase):
    def test_white_skin_and_saturated_colors_are_not_gray(self):
        config = SimProcessConfig(enabled=True)
        engine = Fav8Engine(Fav8Config(sim_process=config))
        pixels = np.array([(0, 0, 0), (128, 128, 128), (255, 255, 255),
                           (220, 160, 110), (255, 0, 0)], dtype=np.int32)
        colors = ((pixels >> 2) * 4 + 1.5) / 255
        values, _ = engine._sim_color_model(colors, np.zeros(3), config)
        np.testing.assert_array_equal(values["gray_c8"][[0, 2, 3, 4]], 0)
        self.assertGreater(float(values["gray_c8"][1]), 0.4)
        self.assertLessEqual(float(values["gray_c8"].max()), 0.45)

    def test_gray_below_printable_floor_is_not_deducted_from_colors(self):
        config = SimProcessConfig(enabled=True)
        engine = Fav8Engine(Fav8Config(sim_process=config))
        colors = np.array([[0.05, 0.05, 0.05]], dtype=np.float64)
        with_gray, _ = engine._sim_color_model(colors, np.zeros(3), config)
        without_gray, _ = engine._sim_color_model(colors, np.zeros(3), replace(config, gray_gain=0))
        self.assertEqual(float(with_gray["gray_c8"][0]), 0)
        for key in with_gray:
            np.testing.assert_array_equal(with_gray[key], without_gray[key], err_msg=key)


if __name__ == "__main__":
    unittest.main()
