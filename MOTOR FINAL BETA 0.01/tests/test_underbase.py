"""Regressões da base branca aprovada em 02/12/2026.

Rodar na pasta do motor: python -B -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms

from packages.skills.fav8_plus import Fav8Config, Fav8Engine, SimProcessConfig


class UnderbaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        colors = np.array([
            (0, 0, 0), (32, 32, 32), (128, 128, 128), (255, 255, 255),
            (255, 0, 0), (0, 255, 0), (0, 0, 255),
        ], dtype=np.uint8)
        cls.image = Image.fromarray(np.tile(np.repeat(colors, 8, axis=0)[None], (8, 1, 1)))
        cls.current = Fav8Engine(Fav8Config(sim_process=SimProcessConfig(enabled=True))).separate(cls.image)
        cls.previous = Fav8Engine(Fav8Config(sim_process=SimProcessConfig(
            enabled=True, underbase_method="rgb_curve",
        ))).separate(cls.image)

    def test_black_white_and_dark_detail(self) -> None:
        base = self.current.channels["underbase"]
        self.assertEqual(float(base[4, 4]), 0.0)
        self.assertEqual(float(base[4, 28]), 1.0)
        self.assertGreater(float(base[4, 12]), 0.0)
        self.assertLess(float(base[4, 12]), float(base[4, 20]))
        self.assertLess(float(base[4, 20]), float(base[4, 28]))

    def test_saturated_colors_follow_lightness(self) -> None:
        base = self.current.channels["underbase"]
        red, green, blue = (float(base[4, x]) for x in (36, 44, 52))
        self.assertGreater(green, red)
        self.assertGreater(red, blue)
        self.assertGreater(blue, 0.0)

    def test_other_plates_are_identical_before_joint_cleanup(self) -> None:
        self.assertEqual(tuple(self.current.channels), tuple(self.previous.channels))
        for key in self.current.channels:
            if key != "underbase":
                np.testing.assert_array_equal(self.current.channels[key], self.previous.channels[key])

    def test_previous_curve_remains_available_for_comparison(self) -> None:
        base = self.previous.channels["underbase"]
        self.assertEqual(float(base[4, 12]), 0.0)
        for x in (28, 36, 44, 52):
            self.assertAlmostEqual(float(base[4, x]), 0.75)

    def test_transparency_scales_density_once(self) -> None:
        rgba = np.full((8, 24, 4), 255, dtype=np.uint8)
        rgba[:, :8, 3] = 0
        rgba[:, 8:16, 3] = 128
        result = Fav8Engine(Fav8Config(sim_process=SimProcessConfig(enabled=True))).separate(Image.fromarray(rgba))
        base = result.channels["underbase"]
        np.testing.assert_array_equal(base[:, :8], 0.0)
        np.testing.assert_allclose(base[:, 8:16], 128 / 255, atol=1e-7)
        np.testing.assert_array_equal(base[:, 16:], 1.0)

    def test_path_and_pil_preserve_embedded_profile(self) -> None:
        image = self.image.copy()
        image.info["icc_profile"] = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        engine = Fav8Engine(Fav8Config(sim_process=SimProcessConfig(enabled=True)))
        expected = engine.separate(image).channels["underbase"]
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "art.png"
            image.save(source)
            np.testing.assert_array_equal(engine.separate(source).channels["underbase"], expected)

    def test_invalid_embedded_profile_is_reported(self) -> None:
        image = self.image.copy()
        image.info["icc_profile"] = b"invalid ICC profile"
        with self.assertRaisesRegex(ValueError, "perfil ICC"):
            Fav8Engine(Fav8Config(sim_process=SimProcessConfig(enabled=True))).separate(image)

    def test_configuration_round_trip(self) -> None:
        for method in ("lab_screen", "rgb_curve"):
            config = SimProcessConfig(enabled=True, underbase_method=method)
            self.assertEqual(SimProcessConfig.from_dict(config.to_dict()).underbase_method, method)
        with self.assertRaises(ValueError):
            SimProcessConfig(underbase_method="unknown")


if __name__ == "__main__":
    unittest.main()
