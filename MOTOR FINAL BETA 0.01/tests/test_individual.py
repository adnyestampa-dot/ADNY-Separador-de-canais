"""Chapas opcionais: seletividade, transparência, continuidade e detalhes pequenos."""
import unittest

import numpy as np
from PIL import Image

from packages.skills.fav8_plus.individual import INDIVIDUAL_TONES, separate_individual


class IndividualTests(unittest.TestCase):
    def test_each_requested_tone_is_captured_and_starts_hidden(self):
        for tone in INDIVIDUAL_TONES:
            with self.subTest(code=tone.code):
                pixels = np.array([[tone.rgb, (0, 0, 0), (0, 255, 0), (128, 128, 128), (255, 255, 255)]], np.uint8)
                channel = separate_individual(Image.fromarray(pixels), tone.code)
                self.assertEqual(channel.color_rgb, tone.rgb)
                self.assertEqual(channel.key, tone.key)
                self.assertFalse(channel.visible)
                self.assertGreater(float(channel.mask[0, 0]), .7)
                np.testing.assert_array_equal(channel.mask[0, 1:], 0)
                self.assertEqual(channel.spot_quantization, "nearest")

    def test_alpha_is_applied_once_and_tiny_details_survive(self):
        pixels = np.zeros((32, 32, 4), np.uint8)
        pixels[..., :3] = (238, 139, 0)
        pixels[16, 15:17, 3] = (128, 255)
        mask = separate_individual(Image.fromarray(pixels), "AM010").mask
        self.assertEqual(np.count_nonzero(mask), 2)
        self.assertGreater(float(mask[16, 16]), .9)
        self.assertAlmostEqual(float(mask[16, 15] / mask[16, 16]), 128 / 255, places=6)

    def test_fades_keep_low_density_and_do_not_blur_edges(self):
        for tone in INDIVIDUAL_TONES:
            with self.subTest(code=tone.code):
                pixels = np.rint(np.arange(256)[:, None] * np.array(tone.rgb) / 255).astype(np.uint8)[None]
                mask = separate_individual(Image.fromarray(pixels), tone.code).mask
                self.assertTrue(np.any((mask > 1 / 255) & (mask < .03)))
                self.assertLess(float(np.abs(np.diff(mask)).max()), .07)
        pixels = np.zeros((4, 8, 3), np.uint8)
        pixels[:, :4] = (44, 167, 255)
        mask = separate_individual(Image.fromarray(pixels), "AZ104").mask
        self.assertGreater(float(mask[1, 3]), .9)
        self.assertEqual(float(mask[1, 4]), 0)

    def test_blue_does_not_capture_orange_and_brown_does_not_capture_white(self):
        pixels = np.array([[(238, 139, 0), (255, 255, 255), (0, 18, 255)]], np.uint8)
        self.assertEqual(float(separate_individual(Image.fromarray(pixels), "AZ104").mask[0, 0]), 0)
        self.assertEqual(float(separate_individual(Image.fromarray(pixels), "LJ902").mask[0, 1]), 0)
        self.assertEqual(float(separate_individual(Image.fromarray(pixels), "LJ802").mask[0, 2]), 0)

    def test_unknown_code_is_rejected(self):
        with self.assertRaises(ValueError):
            separate_individual(Image.new("RGB", (1, 1)), "../unknown")


if __name__ == "__main__":
    unittest.main()
