"""Cores ROANTONE de saída não podem mudar as separações nem os nomes."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from psd_tools.constants import Resource
from psd_tools.psd import PSD

from packages.core.services.export_service import ExportService
from packages.skills.fav8_plus import Fav8Config, Fav8Engine, SimProcessConfig
from packages.skills.fav8_plus.adapters import result_to_channel_infos
from packages.skills.fav8_plus.models import SS4_FIXED_PALETTE, spot_output_rgb


EXPECTED = {
    "underbase": (255, 255, 255), "red_032": (255, 30, 0),
    "blue_300": (0, 72, 255), "gold_123": (255, 217, 0),
    "purple_253": (255, 68, 140), "green_354": (21, 160, 6),
    "turquoise_312": (4, 158, 182), "gray_c8": (143, 148, 158),
    "top_white": (255, 255, 255),
}


class SpotOutputColorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = Image.fromarray(np.random.default_rng(15).integers(0, 256, (32, 32, 3), dtype=np.uint8))
        config = Fav8Config(sim_process=SimProcessConfig(enabled=True))
        with patch("packages.skills.fav8_plus.engine.spot_output_rgb", side_effect=lambda key, rgb: rgb):
            cls.previous = Fav8Engine(config).separate(cls.image)
        cls.current = Fav8Engine(config).separate(cls.image)

    def test_masks_names_and_print_order_are_unchanged(self):
        self.assertEqual(tuple(self.previous.channels), tuple(self.current.channels))
        for old, new in zip(self.previous.plates, self.current.plates, strict=True):
            np.testing.assert_array_equal(old.mask, new.mask, err_msg=new.key)
            self.assertEqual((old.key, old.label, old.export_name, old.role), (new.key, new.label, new.export_name, new.role))
            self.assertEqual(new.color_rgb, EXPECTED[new.key])

    def test_capture_palette_keeps_original_rgb_values(self):
        capture = {key: rgb for key, label, export, rgb, role in SS4_FIXED_PALETTE}
        self.assertEqual(capture['red_032'], (255, 0, 0))
        self.assertEqual(capture['gold_123'], (255, 198, 0))
        self.assertEqual(capture['blue_300'], (0, 18, 255))
        self.assertEqual(capture['purple_253'], (255, 0, 200))
        self.assertEqual(capture['gray_c8'], (150, 150, 150))
        self.assertEqual(spot_output_rgb('custom', (1, 2, 3)), (1, 2, 3))

    def test_editable_channels_and_layers_use_new_colors(self):
        channels = result_to_channel_infos(self.current)
        for channel in channels:
            self.assertEqual(channel.color_rgb, EXPECTED[channel.key])
            np.testing.assert_array_equal(np.asarray(channel.layer_image)[0, 0, :3], EXPECTED[channel.key])

    def test_psd_changes_only_display_colors_and_preserves_all_planes(self):
        with tempfile.TemporaryDirectory() as directory:
            records = []
            for name, result in [('before', self.previous), ('after', self.current)]:
                file = Path(directory) / f'{name}.psd'
                ok, messages, warnings = ExportService().export_psd(
                    result_to_channel_infos(result), file, composite=self.image, keep_channel_names=True,
                )
                self.assertTrue(ok, messages + warnings)
                with file.open('rb') as stream:
                    records.append(PSD.read(stream))
            old, new = records
            self.assertEqual(old.image_data.get_data(old.header), new.image_data.get_data(new.header))
            self.assertEqual(old.image_resources[Resource.ALPHA_NAMES_UNICODE].tobytes(), new.image_resources[Resource.ALPHA_NAMES_UNICODE].tobytes())
            self.assertNotEqual(old.image_resources[Resource.DISPLAY_INFO].tobytes(), new.image_resources[Resource.DISPLAY_INFO].tobytes())


if __name__ == '__main__':
    unittest.main()
