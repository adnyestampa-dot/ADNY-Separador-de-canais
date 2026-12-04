"""Inclusão, cancelamento, ordem e exportação dos canais opcionais."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest import TestCase, main
from unittest.mock import patch
import sys

import numpy as np
from PIL import Image
from psd_tools.psd import PSD
from psd_tools.constants import Resource

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import Api
from packages.core.models.channel_info import ChannelInfo
from packages.skills.fav8_plus.individual import INDIVIDUAL_TONES


class IndividualWorkflowTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.file = self.root / "art.png"
        Image.new("RGB", (8, 8), (155, 100, 45)).save(self.file)
        self.api = Api(self.root)
        self.api.abrir_caminho(str(self.file))
        self.folder = self.root / "sessao" / f"s{self.api._versao}"
        self.original = [ChannelInfo.create(k, (255, 255, 255), np.ones((8, 8), np.float32) * .4, key=k)
                         for k in ("underbase", "top_white")]
        self.api._canais_motor = self.original.copy()
        self.api._ultima_separacao = {"versao": self.api._versao, "canais": [
            {"key": "camiseta_preta"}, *[{"key": c.key} for c in self.original]]}

    def add(self, code):
        tone = next(t for t in INDIVIDUAL_TONES if t.code == code)
        channel = ChannelInfo.create(tone.name, tone.rgb, np.full((8, 8), .02, np.float32), key=tone.key, spot_quantization="nearest")
        channel.visible = False
        with patch("app.threading.Thread"):
            self.assertTrue(self.api.gerar_individual(code, self.api._versao)["ok"])
        with patch("packages.skills.fav8_plus.individual.separate_individual", return_value=channel):
            self.api._separar_individual(self.api._arte, code, self.folder, self.api._versao, (8, 8))
        return channel

    def test_add_one_hidden_below_white_without_changing_existing_channels(self):
        snapshots = [c.mask.copy() for c in self.original]
        new = self.add("LJ802")
        self.assertEqual(self.api._canais_motor, self.original + [new])
        for ch, before in zip(self.original, snapshots):
            np.testing.assert_array_equal(ch.mask, before)
        event, data = self.api.eventos[-1]
        self.assertEqual(event, "canalIndividualPronto")
        self.assertFalse(data["canal"]["visivel"])
        self.assertTrue((self.root / data["canal"]["camada"]).exists())
        self.assertFalse(self.api.gerar_individual("LJ802", self.api._versao)["ok"])

    def test_reorder_is_saved_to_psd_including_hidden_optional_channel(self):
        new = self.add("LJ802")
        keys = ["camiseta_preta", new.key, "top_white", "underbase"]
        self.assertTrue(self.api.reordenar_canais(keys, self.api._versao)["ok"])
        self.assertEqual([c.key for c in self.api._canais_motor], keys[1:])
        dest = self.root / "ordered.psd"
        with patch("app.threading.Thread") as worker:
            self.assertTrue(self.api.salvar_em(str(dest))["ok"])
            snapshot = worker.call_args.kwargs["args"]
        self.api._salvar(*snapshot)
        self.assertFalse(new.visible)
        with dest.open("rb") as f:
            psd = PSD.read(f)
        names = [n.rstrip("\x00") for n in psd.image_resources[Resource.ALPHA_NAMES_UNICODE].data]
        self.assertEqual(names, ["Camiseta preta", new.name, "Branco brilho", "Base branca"])
        self.assertEqual(psd.image_data.get_data(psd.header)[4][0], 250)  # 2% presente

    def test_new_tone_is_inserted_after_white_at_its_current_position(self):
        first = self.add("LJ802")
        self.api.reordenar_canais(["camiseta_preta", "top_white", first.key, "underbase"], self.api._versao)
        second = self.add("LJ902")
        self.assertEqual([c.key for c in self.api._canais_motor], ["top_white", second.key, first.key, "underbase"])

    def test_invalid_orders_and_stale_requests_are_rejected_without_mutation(self):
        before = self.api._canais_motor.copy()
        for keys in (["camiseta_preta", "top_white", "top_white"], ["underbase", "camiseta_preta", "top_white"], ["camiseta_preta"]):
            self.assertFalse(self.api.reordenar_canais(keys, self.api._versao)["ok"])
        self.assertFalse(self.api.gerar_individual("AZ104", self.api._versao - 1)["ok"])
        self.assertEqual(self.api._canais_motor, before)
        self.api.limpar()
        self.assertFalse(self.api.gerar_individual("AZ104", self.api._versao)["ok"])

    def test_clear_discards_individual_result_and_preserves_new_busy_state(self):
        started, release = Event(), Event()
        def separate(*args):
            started.set()
            if not release.wait(3):
                raise TimeoutError()
            return self.original[0]
        self.api._ocupado = True
        with patch("packages.skills.fav8_plus.individual.separate_individual", side_effect=separate):
            worker = Thread(target=self.api._separar_individual, args=(self.api._arte, "LJ802", self.folder, self.api._versao, (8, 8)))
            worker.start(); self.assertTrue(started.wait(2))
            self.api.limpar(); self.api._ocupado = True
            release.set(); worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertTrue(self.api._ocupado)
        self.assertFalse(self.api._canais_motor)
        self.assertFalse(self.api.eventos)


if __name__ == "__main__":
    main()
