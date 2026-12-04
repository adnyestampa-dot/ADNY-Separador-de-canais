"""Abrir, gerar e limpar são operações independentes, inclusive com trabalho pendente."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest import TestCase, main
from unittest.mock import patch
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import Api
from packages.core.models.channel_info import ChannelInfo


class WorkflowTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.first = self.root / "first.png"
        self.second = self.root / "second.png"
        Image.new("RGB", (8, 8), (255, 0, 0)).save(self.first)
        Image.new("RGB", (8, 8), (0, 18, 255)).save(self.second)
        self.api = Api(self.root)

    def test_open_loads_original_without_starting_worker(self):
        with patch("app.threading.Thread") as thread:
            result = self.api.abrir_caminho(str(self.first))
        self.assertTrue(result["ok"])
        thread.assert_not_called()
        self.assertFalse(self.api._ocupado)
        self.assertFalse(self.api._canais_motor)
        self.assertIsNone(self.api.pendente()["separacao"])
        self.assertTrue((self.root / result["original"]).exists())

    def test_generate_and_save_require_loaded_and_generated_work(self):
        self.assertFalse(self.api.gerar()["ok"])
        self.api.abrir_caminho(str(self.first))
        self.assertFalse(self.api.salvar_em(str(self.root / "empty.psd"))["ok"])
        with patch("app.threading.Thread") as thread:
            self.assertTrue(self.api.gerar()["ok"])
            thread.return_value.start.assert_called_once()
            self.assertFalse(self.api.gerar()["ok"])

    def test_clear_resets_work_and_allows_another_image(self):
        original = self.api.abrir_caminho(str(self.first))
        self.api._canais_motor = [object()]
        self.api._ultima_separacao = {"versao": original["versao"], "canais": []}
        self.api._ocupado = True
        cleared = self.api.limpar()
        self.assertGreater(cleared["versao"], original["versao"])
        self.assertIsNone(self.api._arte)
        self.assertIsNone(self.api._caminho)
        self.assertFalse(self.api._canais_motor)
        self.assertFalse(self.api._ocupado)
        self.assertEqual(self.api.pendente(), {"abertura": None, "separacao": None})
        self.assertTrue(self.api.abrir_caminho(str(self.second))["ok"])

    def test_old_generation_cannot_restore_cleared_work_or_unlock_new_job(self):
        started, release = Event(), Event()
        threads = []
        def make_thread(*args, **kwargs):
            thread = Thread(*args, **kwargs)
            threads.append(thread)
            return thread
        def process(*args):
            started.set()
            if not release.wait(3):
                raise TimeoutError("Test worker was not released")
            return object()
        self.api.abrir_caminho(str(self.first))
        with patch("app.threading.Thread", side_effect=make_thread), patch(
            "packages.skills.fav8_plus.adapters.ColorEngineFAV8PlusAdapter.process_result", side_effect=process,
        ):
            self.api.gerar()
            self.assertTrue(started.wait(2))
            self.api.limpar()
            self.api.abrir_caminho(str(self.second))
            self.api._ocupado = True  # representa um novo trabalho em andamento
            release.set()
            threads[0].join(3)
        self.assertFalse(threads[0].is_alive())
        self.assertTrue(self.api._ocupado)
        self.assertEqual(self.api._caminho, self.second)
        self.assertIsNone(self.api.pendente()["separacao"])
        self.assertFalse(self.api.eventos)

    def test_generation_after_clear_works_normally(self):
        self.api.abrir_caminho(str(self.first))
        self.api.limpar()
        self.api.abrir_caminho(str(self.second))
        channel = ChannelInfo.create("Azul médio", (0, 18, 255), np.ones((8, 8), np.float32), key="blue_300")
        self.api._ocupado = True
        with patch("packages.skills.fav8_plus.adapters.ColorEngineFAV8PlusAdapter.process_result", return_value=object()), patch(
            "packages.skills.fav8_plus.adapters.result_to_channel_infos", return_value=[channel],
        ):
            self.api._separar(self.api._arte, self.root / "sessao" / f"s{self.api._versao}", self.api._versao, (8, 8))
        self.assertFalse(self.api._ocupado)
        self.assertEqual(self.api._canais_motor, [channel])
        self.assertEqual(self.api.eventos[-1][0], "separacaoPronta")

    def test_failed_open_keeps_previous_work_usable(self):
        opened = self.api.abrir_caminho(str(self.first))
        self.assertFalse(self.api.abrir_caminho(str(self.root / "missing.png"))["ok"])
        self.assertEqual(self.api._versao, opened["versao"])
        self.assertEqual(self.api._caminho, self.first)
        self.assertFalse(self.api._ocupado)


if __name__ == "__main__":
    main()
