"""Regressões do teste 09: transições, detalhes, alfa e caminho real de exportação."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image
from psd_tools.psd import PSD

from packages.core.models.channel_info import ChannelInfo
from packages.core.services.export_service import ExportService
from packages.prepress.models import JointCleanupConfig
from packages.skills.fav8_plus import Fav8Config, Fav8Engine, SimProcessConfig


class LinearRGBTests(unittest.TestCase):
    @staticmethod
    def separate(pixels, **settings):
        return Fav8Engine(Fav8Config(
            sim_process=SimProcessConfig(enabled=True, **settings),
            joint_cleanup=JointCleanupConfig(mode="auto", threshold=0.032, min_area_px=6),
        )).separate(Image.fromarray(pixels))

    def test_gradient_has_low_density_tails_without_abrupt_cut(self):
        ramp = np.zeros((8, 1024, 3), dtype=np.uint8)
        ramp[..., 0] = 255
        ramp[..., 1] = np.rint(np.linspace(198, 0, 1024)).astype(np.uint8)
        result = self.separate(ramp)
        for key in ("red_032", "gold_123"):
            density = result.channels[key][4]
            self.assertTrue(np.any((density > 1 / 255) & (density < .03)), key)
            self.assertLess(float(np.abs(np.diff(density)).max()), .025, key)

    def test_sharp_color_boundary_is_not_spatially_blurred(self):
        pixels = np.empty((8, 32, 3), dtype=np.uint8)
        pixels[:, :16] = (255, 0, 0)
        pixels[:, 16:] = (0, 18, 255)
        result = self.separate(pixels)
        red, blue = result.channels["red_032"], result.channels["blue_300"]
        self.assertGreater(float(red[4, 15]), .9)
        self.assertLess(float(red[4, 16]), 1 / 510)
        self.assertLess(float(blue[4, 15]), 1 / 510)
        self.assertGreater(float(blue[4, 16]), .9)

    def test_single_pixel_color_detail_survives_cleanup(self):
        pixels = np.zeros((32, 32, 3), dtype=np.uint8)
        pixels[16, 16] = (0, 18, 255)
        result = self.separate(pixels)
        self.assertGreater(float(result.channels["blue_300"][16, 16]), .9)
        self.assertEqual(np.count_nonzero(result.channels["blue_300"] > .01), 1)

    def test_alpha_scales_colors_once(self):
        pixels = np.full((8, 24, 4), (220, 100, 20, 255), dtype=np.uint8)
        pixels[:, :8, 3] = 0
        pixels[:, 8:16, 3] = 128
        result = self.separate(pixels)
        for plate in result.plates:
            if plate.role == "chromatic":
                np.testing.assert_array_equal(plate.mask[:, :8], 0)
                np.testing.assert_allclose(plate.mask[:, 8:16], plate.mask[:, 16:] * (128 / 255), atol=1e-7)

    def test_approved_white_and_gray_are_unchanged(self):
        pixels = np.random.default_rng(9).integers(0, 256, (32, 48, 3), dtype=np.uint8)
        linear = self.separate(pixels)
        previous = self.separate(pixels, color_method="srgb")
        for key in ("underbase", "gray_c8", "top_white"):
            np.testing.assert_array_equal(linear.channels[key], previous.channels[key])

    def test_configuration_round_trip_and_invalid_method(self):
        config = SimProcessConfig(enabled=True)
        self.assertEqual(config.color_method, "rgb_linear")
        self.assertEqual(SimProcessConfig.from_dict(config.to_dict()), config)
        with self.assertRaisesRegex(ValueError, "color_method"):
            replace(config, color_method="unknown")

    def test_export_service_preserves_rounding_and_real_low_density(self):
        # Um resíduo numérico não pode criar tinta; 1% e 2% devem permanecer.
        mask = np.array([[1e-6, .01, .02, 1]], dtype=np.float32)
        channel = ChannelInfo.create("Vermelho", (255, 0, 0), mask,
                                     key="red_032", role="chromatic", spot_quantization="nearest")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rounding.psd"
            ok, messages, warnings = ExportService().export_psd(
                [channel], path, composite=Image.new("RGB", (4, 1)), keep_channel_names=True,
            )
            self.assertTrue(ok, messages + warnings)
            with path.open("rb") as stream:
                psd = PSD.read(stream)
            self.assertEqual(list(psd.image_data.get_data(psd.header)[4]), [255, 252, 250, 0])


if __name__ == "__main__":
    unittest.main()
