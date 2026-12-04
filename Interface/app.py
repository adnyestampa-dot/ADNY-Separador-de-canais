"""Separador de canais — app de Windows com tela em HTML (WebView2 via pywebview).

A janela mostra `web/index.html`. O Python cuida de abrir/salvar arquivos, rodar o motor
de separação e preparar as camadas de cada canal (PNG com a cor da tinta e a chapa como
transparência), que a tela empilha na ordem de impressão para montar a imagem gerada.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

APP_NOME = "Separador ADNY"
CONGELADO = getattr(sys, "frozen", False)

# Em desenvolvimento o motor vem da pasta ao lado; no exe ele vai empacotado.
if not CONGELADO:
    _motor = Path(__file__).resolve().parent.parent / "MOTOR FINAL BETA 0.01"
    if str(_motor) not in sys.path:
        sys.path.insert(0, str(_motor))

Image.MAX_IMAGE_PIXELS = None

# Mesmo preset que o app anterior mandava ao motor (camiseta escura, Simulated Process).
PARAMETROS_MOTOR = {
    "engine": "fav8_plus",
    "mode": "default",
    "dark_fabric": True,
    "key_plate_enabled": True,
    "key_plate_mode": "auto",
    "key_plate_tonal_threshold": 0.36,
    "key_plate_gamma": 0.88,
    "key_plate_chroma_protection": 0.04,
    "key_plate_min_density": 0.0,
    "key_plate_max_density": 1.0,
    "key_plate_merge_compatible_dark": True,
    "joint_cleanup_mode": "auto",
    "joint_cleanup_threshold": 0.032,
    "joint_cleanup_min_area_px": 6,
    "physical_model": "disabled",
    "ss4_spot_process": True,
    "sim_process": {"enabled": True, "color_method": "rgb_linear", "top_white_method": "rgb_balanced"},
}

# A tela trabalha com no máximo este lado maior (ligar/desligar canais instantâneo).
# O PSD salvo usa sempre a resolução cheia e o dpi da arte.
PREVIEW_LADO_MAX = 2400
MINIATURA_ALTURA = 64
COR_CAMISETA = (0, 0, 0)
LIMIAR_COBERTURA = 0.08
TIPOS_IMAGEM = (
    "Imagens (*.png;*.jpg;*.jpeg;*.tif;*.tiff;*.bmp;*.webp)",
    "Todos os arquivos (*.*)",
)


def pasta_web() -> Path:
    base = Path(sys._MEIPASS) if CONGELADO else Path(__file__).resolve().parent  # type: ignore[attr-defined]
    return base / "web"


def cor_hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(int(v) for v in rgb))


def abrir_imagem(caminho: str) -> Image.Image:
    imagem = Image.open(caminho)
    imagem.load()
    if imagem.mode not in ("RGB", "RGBA"):
        tem_alfa = imagem.mode in ("LA", "PA") or "transparency" in imagem.info
        info = dict(imagem.info)
        imagem = imagem.convert("RGBA" if tem_alfa else "RGB")
        imagem.info.update(info)
    return imagem


def info_da_arte(caminho: Path, imagem: Image.Image) -> dict:
    largura, altura = imagem.size
    dpi = imagem.info.get("dpi")
    dpi_valor = round(float(dpi[0]), 2) if dpi else None
    cm = (
        [round(largura / dpi_valor * 2.54, 1), round(altura / dpi_valor * 2.54, 1)]
        if dpi_valor
        else None
    )
    return {
        "nome": caminho.name,
        "pasta": str(caminho.parent),
        "largura": largura,
        "altura": altura,
        "dpi": dpi_valor,
        "cm": cm,
        "bytes": caminho.stat().st_size,
    }


def dialogo_arquivo(janela, tipo, directory: str = "", save_filename: str = "", file_types=()):
    """Mostra a janela de Abrir/Salvar na linha de execução da interface do Windows.

    A ponte do pywebview chama as funções da tela numa linha de execução própria; a janela de
    arquivo do Windows criada ali trava sem aparecer. Por isso o diálogo é encaminhado para a
    linha da janela principal (Control.Invoke) e o resultado volta para quem chamou.
    """
    from System import Func, Object
    from webview.platforms import winforms

    formulario = winforms.BrowserView.instances.get(janela.uid)
    if formulario is None:
        return None
    resultado: dict = {}

    def mostrar():
        try:
            resultado["valor"] = winforms.create_file_dialog(
                tipo, directory, False, save_filename, tuple(file_types), janela.uid
            )
        except Exception as erro:  # noqa: BLE001
            resultado["erro"] = erro
        return None

    formulario.Invoke(Func[Object](mostrar))
    if "erro" in resultado:
        raise resultado["erro"]
    return resultado.get("valor")


def mascara_reduzida(mascara: np.ndarray, tamanho: tuple[int, int]) -> np.ndarray:
    m8 = Image.fromarray((np.clip(mascara, 0, 1) * 255 + 0.5).astype(np.uint8), mode="L")
    if m8.size != tamanho:
        m8 = m8.resize(tamanho, Image.Resampling.BOX)
    return np.asarray(m8)


class Api:
    """Funções chamadas pela tela (window.pywebview.api.*)."""

    def __init__(self, raiz: Path) -> None:
        self._raiz = raiz
        self._janela = None
        self._trava = threading.Lock()
        self._ocupado = False
        self._versao = 0
        self._caminho: Path | None = None
        self._arte: Image.Image | None = None
        self._canais_motor: list = []
        self._ultima_abertura: dict | None = None
        self._ultima_separacao: dict | None = None
        self.eventos: list[tuple[str, dict]] = []  # usado nos testes sem janela

    def pendente(self) -> dict:
        """A tela pergunta, ao carregar, se já existe arte aberta (ex.: pela linha de comando)."""
        return {"abertura": self._ultima_abertura, "separacao": self._ultima_separacao}

    # ------------------------------------------------------------ comunicação

    def _avisar(self, funcao: str, dados: dict) -> None:
        self.eventos.append((funcao, dados))
        if self._janela is not None:
            self._janela.evaluate_js(f"window.app && window.app.{funcao}({json.dumps(dados)})")

    # ------------------------------------------------------------ abrir

    def abrir(self) -> dict:
        if self._ocupado:
            return {"ok": False, "mensagem": "Aguarde terminar a tarefa atual."}
        import webview

        inicio = str(self._caminho.parent) if self._caminho else str(Path.home() / "Desktop")
        escolha = dialogo_arquivo(
            self._janela, webview.FileDialog.OPEN, directory=inicio, file_types=TIPOS_IMAGEM
        )
        if not escolha:
            return {"ok": False}
        return self.abrir_caminho(escolha[0])

    def abrir_caminho(self, caminho: str) -> dict:
        with self._trava:
            if self._ocupado:
                return {"ok": False, "mensagem": "Aguarde terminar a tarefa atual."}
            self._ocupado = True
            versao_anterior = self._versao
            self._versao += 1
            versao = self._versao
        try:
            arquivo = Path(caminho)
            imagem = abrir_imagem(caminho)
            pasta = self._raiz / "sessao" / f"s{versao}"
            pasta.mkdir(parents=True, exist_ok=True)
            largura, altura = imagem.size
            escala = min(1.0, PREVIEW_LADO_MAX / max(largura, altura))
            tamanho = (max(1, round(largura * escala)), max(1, round(altura * escala)))
            previa = imagem if imagem.size == tamanho else imagem.resize(tamanho, Image.Resampling.LANCZOS)
            if previa.mode == "RGBA":
                previa.save(pasta / "original.png", compress_level=1)
                original = "original.png"
            else:
                previa.convert("RGB").save(pasta / "original.jpg", quality=93)
                original = "original.jpg"
            resposta = {
                "ok": True,
                "versao": versao,
                "info": info_da_arte(arquivo, imagem),
                "original": f"sessao/s{self._versao}/{original}",
                "previa": list(tamanho),
            }
        except Exception as erro:  # noqa: BLE001
            with self._trava:
                if self._versao == versao:
                    self._versao = versao_anterior
                    self._ocupado = False
            return {"ok": False, "mensagem": f"Não foi possível abrir a imagem: {erro}"}
        with self._trava:
            if self._versao != versao:
                return {"ok": False, "cancelado": True}
            self._caminho, self._arte, self._canais_motor = arquivo, imagem, []
            self._ultima_abertura = resposta
            self._ultima_separacao = None
            self._ocupado = False
        return resposta

    def gerar(self) -> dict:
        with self._trava:
            if self._ocupado:
                return {"ok": False, "mensagem": "Aguarde terminar a tarefa atual."}
            if self._arte is None or self._ultima_abertura is None:
                return {"ok": False, "mensagem": "Abra uma arte antes de gerar a composição."}
            self._ocupado = True
            self._canais_motor = []
            self._ultima_separacao = None
            imagem = self._arte
            versao = self._versao
            pasta = self._raiz / "sessao" / f"s{versao}"
            tamanho = tuple(self._ultima_abertura["previa"])
        threading.Thread(
            target=self._separar, args=(imagem, pasta, versao, tamanho), daemon=True
        ).start()
        return {"ok": True, "versao": versao}

    def limpar(self) -> dict:
        # Invalida também uma geração em andamento: ela não pode repovoar a tela.
        with self._trava:
            self._versao += 1
            self._caminho = None
            self._arte = None
            self._canais_motor = []
            self._ultima_abertura = None
            self._ultima_separacao = None
            self._ocupado = False
            return {"ok": True, "versao": self._versao}

    def tons_individuais(self) -> list[dict]:
        from packages.skills.fav8_plus.individual import INDIVIDUAL_TONES

        return [
            {"codigo": tone.code, "key": tone.key, "grupo": tone.group,
             "nome": tone.name, "cor": cor_hex(tone.rgb)}
            for tone in INDIVIDUAL_TONES
        ]

    def gerar_individual(self, codigo: str, versao: int) -> dict:
        from packages.skills.fav8_plus.individual import individual_tone

        try:
            tone = individual_tone(codigo)
        except ValueError as erro:
            return {"ok": False, "mensagem": str(erro)}
        with self._trava:
            if versao != self._versao:
                return {"ok": False, "mensagem": "O trabalho foi alterado. Selecione o tom novamente."}
            if self._ocupado:
                return {"ok": False, "mensagem": "Aguarde terminar a tarefa atual."}
            if not self._canais_motor or self._arte is None or self._ultima_separacao is None:
                return {"ok": False, "mensagem": "Gere a composição antes de acrescentar um tom."}
            if any(c.key == tone.key for c in self._canais_motor):
                return {"ok": False, "mensagem": f"O tom {codigo} já está nos canais."}
            self._ocupado = True
            imagem = self._arte
            pasta = self._raiz / "sessao" / f"s{versao}"
            tamanho = tuple(self._ultima_abertura["previa"])
        threading.Thread(
            target=self._separar_individual,
            args=(imagem, codigo, pasta, versao, tamanho), daemon=True,
        ).start()
        return {"ok": True, "versao": versao}

    def _previa_canal(self, canal, pasta: Path, versao: int, tamanho: tuple[int, int]) -> dict:
        from packages.image.psd_spot_export import psd_channel_name

        m = mascara_reduzida(canal.mask, tamanho)
        tinta = np.asarray(canal.color_rgb, dtype=np.uint8)
        rgba = np.empty((tamanho[1], tamanho[0], 4), dtype=np.uint8)
        rgba[..., :3] = tinta
        rgba[..., 3] = m
        nome_arquivo = f"{canal.key}.png"
        Image.fromarray(rgba, "RGBA").save(pasta / nome_arquivo, compress_level=1)
        largura_mini = max(1, round(MINIATURA_ALTURA * tamanho[0] / tamanho[1]))
        mini = Image.fromarray(m, "L").resize((largura_mini, MINIATURA_ALTURA), Image.Resampling.BOX)
        mini_rgb = (np.asarray(mini, dtype=np.float32)[..., None] / 255.0 * tinta + 0.5).astype(np.uint8)
        Image.fromarray(mini_rgb, "RGB").save(pasta / f"mini_{nome_arquivo}")
        return {
            "key": canal.key, "nome": psd_channel_name(canal), "cor": cor_hex(canal.color_rgb),
            "camada": f"sessao/s{versao}/{nome_arquivo}",
            "miniatura": f"sessao/s{versao}/mini_{nome_arquivo}",
            "cobertura": round(float((canal.mask > LIMIAR_COBERTURA).mean()), 4),
            "visivel": canal.visible,
        }

    def _separar_individual(self, imagem, codigo, pasta, versao, tamanho) -> None:
        aviso = None
        try:
            from packages.skills.fav8_plus.individual import separate_individual

            canal = separate_individual(imagem, codigo)
            if versao != self._versao:
                return
            previa = self._previa_canal(canal, pasta, versao, tamanho)
            with self._trava:
                if versao != self._versao:
                    return
                # A posição inicial é sempre imediatamente abaixo do Branco brilho,
                # inclusive quando o usuário já moveu esse branco para outra posição.
                index = next((i + 1 for i, c in enumerate(self._canais_motor) if c.key == "top_white"), len(self._canais_motor))
                self._canais_motor.insert(index, canal)
                canais = list(self._ultima_separacao["canais"])
                canais.insert(index + 1, previa)  # +1: Camiseta preta não pertence ao solver
                self._ultima_separacao = {"versao": versao, "canais": canais}
                aviso = ("canalIndividualPronto", {"versao": versao, "codigo": codigo,
                         "canal": previa, "canais": canais})
        except Exception:
            if versao == self._versao:
                aviso = ("canalIndividualFalhou", {"versao": versao, "codigo": codigo,
                         "detalhes": traceback.format_exc()})
        finally:
            with self._trava:
                if versao == self._versao:
                    self._ocupado = False
        if aviso is not None:
            self._avisar(*aviso)

    def reordenar_canais(self, chaves: list[str], versao: int) -> dict:
        with self._trava:
            if self._ocupado or versao != self._versao or self._ultima_separacao is None:
                return {"ok": False, "mensagem": "Aguarde a tarefa atual antes de mover os canais."}
            atual = self._ultima_separacao["canais"]
            esperadas = {c["key"] for c in atual}
            if (not isinstance(chaves, list) or not all(isinstance(k, str) for k in chaves)
                    or len(chaves) != len(atual) or set(chaves) != esperadas
                    or chaves[0] != "camiseta_preta"):
                return {"ok": False, "mensagem": "A ordem dos canais é inválida."}
            motor = {c.key: c for c in self._canais_motor}
            previas = {c["key"]: c for c in atual}
            self._canais_motor = [motor[k] for k in chaves[1:]]
            self._ultima_separacao = {"versao": versao, "canais": [previas[k] for k in chaves]}
            return {"ok": True, "versao": versao, "chaves": chaves}

    def _separar(self, imagem: Image.Image, pasta: Path, versao: int, tamanho: tuple[int, int]) -> None:
        aviso = None
        try:
            from packages.image.psd_spot_export import PSD_GARMENT_CHANNEL_NAME
            from packages.skills.fav8_plus.adapters import (
                ColorEngineFAV8PlusAdapter,
                result_to_channel_infos,
            )

            resultado = ColorEngineFAV8PlusAdapter().process_result(imagem, dict(PARAMETROS_MOTOR))
            if versao != self._versao:
                return
            canais_motor = result_to_channel_infos(resultado)
            canais = [
                {
                    "key": "camiseta_preta",
                    "nome": PSD_GARMENT_CHANNEL_NAME,
                    "cor": cor_hex(COR_CAMISETA),
                    "camada": None,  # cheia: a tela pinta tudo de preto
                    "miniatura": None,
                    "cobertura": 1.0,
                }
            ]
            for canal in canais_motor:
                if versao != self._versao:
                    return
                canais.append(self._previa_canal(canal, pasta, versao, tamanho))
            with self._trava:
                if versao != self._versao:
                    return
                self._canais_motor = canais_motor
                self._ultima_separacao = {"versao": versao, "canais": canais}
                aviso = ("separacaoPronta", self._ultima_separacao)
        except Exception:  # noqa: BLE001
            if versao == self._versao:
                aviso = ("separacaoFalhou", {"versao": versao, "detalhes": traceback.format_exc()})
        finally:
            with self._trava:
                if versao == self._versao:
                    self._ocupado = False
        if aviso is not None:
            self._avisar(*aviso)

    # ------------------------------------------------------------ salvar

    def salvar(self) -> dict:
        if self._ocupado:
            return {"ok": False, "mensagem": "Aguarde terminar a tarefa atual."}
        if not self._canais_motor or self._caminho is None:
            return {"ok": False, "mensagem": "Abra uma arte e clique em Gerar composição antes de salvar."}
        import webview

        sugestao = f"{self._caminho.stem}_separacoes.psd"
        escolha = dialogo_arquivo(
            self._janela,
            webview.FileDialog.SAVE,
            directory=str(self._caminho.parent),
            save_filename=sugestao,
            file_types=("Photoshop (*.psd)",),
        )
        if not escolha:
            return {"ok": False}
        destino = escolha if isinstance(escolha, str) else escolha[0]
        return self.salvar_em(destino)

    def salvar_em(self, destino: str) -> dict:
        if not destino.lower().endswith(".psd"):
            destino += ".psd"
        with self._trava:
            if self._ocupado:
                return {"ok": False, "mensagem": "Aguarde terminar a tarefa atual."}
            if not self._canais_motor or self._arte is None:
                return {"ok": False, "mensagem": "Gere a composição antes de salvar o PSD."}
            self._ocupado = True
            from packages.core.services.channel_ops import clone_channel

            canais = [clone_channel(c) for c in self._canais_motor]
            arte, versao = self._arte, self._versao
        threading.Thread(target=self._salvar, args=(destino, canais, arte, versao), daemon=True).start()
        return {"ok": True, "arquivo": Path(destino).name}

    def _salvar(self, destino: str, canais: list, arte: Image.Image, versao: int) -> None:
        aviso = None
        try:
            from packages.core.services.export_service import ExportService

            for canal in canais:  # o PSD leva todas as chapas, mesmo ocultas na tela
                canal.visible = True
            ok, mensagens, avisos = ExportService().export_psd(
                canais,
                destino,
                composite=arte,
                ground_rgb=COR_CAMISETA,
                keep_channel_names=True,
            )
            if not ok:
                raise RuntimeError("\n".join(mensagens + avisos) or "Falha ao salvar o PSD.")
            aviso = (
                "salvo",
                {"versao": versao, "arquivo": Path(destino).name, "caminho": destino, "bytes": Path(destino).stat().st_size},
            )
        except Exception:  # noqa: BLE001
            aviso = ("salvarFalhou", {"versao": versao, "detalhes": traceback.format_exc()})
        finally:
            with self._trava:
                if versao == self._versao:
                    self._ocupado = False
        if aviso is not None and versao == self._versao:
            self._avisar(*aviso)


def preparar_raiz() -> Path:
    """Copia a tela para uma pasta temporária, que também guarda as camadas da sessão."""
    raiz = Path(tempfile.mkdtemp(prefix="separador_canais_"))
    shutil.copytree(pasta_web(), raiz, dirs_exist_ok=True, ignore=shutil.ignore_patterns("dev"))
    return raiz


def main() -> int:
    import webview

    raiz = preparar_raiz()
    api = Api(raiz)
    autoteste = bool(os.environ.get("SEPARADOR_AUTOTESTE_PSD"))
    janela = webview.create_window(
        APP_NOME,
        url=str(raiz / "index.html"),
        js_api=api,
        width=1600,
        height=950,
        min_size=(1100, 680),
        background_color="#121212",
        hidden=autoteste,
    )
    # A janela oculta do autoteste não dispara o evento "shown" do WebView2.
    # Sua API registra os eventos sem tentar avaliar JavaScript nessa janela.
    api._janela = None if autoteste else janela

    def ao_iniciar() -> None:
        # Autoteste (só com a variável de ambiente): abre a arte, separa, salva e fecha.
        destino = os.environ.get("SEPARADOR_AUTOTESTE_PSD")
        if destino and len(sys.argv) > 1:
            import time

            registro = Path(destino + ".log")

            def anotar(texto: str) -> None:
                with registro.open("a", encoding="utf-8") as f:
                    f.write(f"{time.strftime('%H:%M:%S')} {texto}\n")

            try:
                anotar("janela iniciada")
                from packages.skills.fav8_plus import ENGINE_VERSION
                anotar(f"motor: {ENGINE_VERSION}; cores: {PARAMETROS_MOTOR['sim_process']['color_method']}; branco brilho: {PARAMETROS_MOTOR['sim_process']['top_white_method']}")
                resposta = api.abrir_caminho(sys.argv[1])
                anotar(f"abrir: ok={resposta.get('ok')} {resposta.get('mensagem', '')}")
                if not resposta.get("ok"):
                    return
                assert not api._canais_motor and not api._ocupado, "Abrir não pode gerar automaticamente"
                anotar("abertura: sem geração automática")
                resposta_gerar = api.gerar()
                anotar(f"gerar: {resposta_gerar}")
                if not resposta_gerar.get("ok"):
                    return
                limite = time.time() + 240
                while (not api._canais_motor or api._ocupado) and time.time() < limite:
                    time.sleep(0.2)
                    falha = [e for e in api.eventos if e[0] == "separacaoFalhou"]
                    if falha:
                        anotar("separação falhou:\n" + falha[0][1]["detalhes"])
                        return
                anotar(f"separação: {len(api._canais_motor)} chapas")
                if not api._canais_motor or api._ocupado:
                    anotar("erro: separação não terminou dentro do prazo")
                    return
                # Ensaios opcionais do executável, sem alterar o fluxo da janela.
                tons_teste = [c.strip() for c in os.environ.get("SEPARADOR_AUTOTESTE_TONS", "").split(",") if c.strip()]
                extras = []
                for codigo in tons_teste:
                    anterior = list(api._canais_motor)
                    resposta_tom = api.gerar_individual(codigo, api._versao)
                    assert resposta_tom.get("ok"), resposta_tom
                    limite = time.time() + 240
                    while api._ocupado and time.time() < limite:
                        time.sleep(0.2)
                    novos = [c for c in api._canais_motor if c not in anterior]
                    assert not api._ocupado and len(novos) == 1, api.eventos[-1]
                    assert not novos[0].visible
                    extras.append(novos[0].key)
                    assert all(any(c is old for c in api._canais_motor) for old in anterior)
                    anotar(f"tom: {codigo}; oculto; anteriores preservados")
                if extras:
                    ordem = ["camiseta_preta", *extras, *[c.key for c in api._canais_motor if c.key not in extras]]
                    assert api.reordenar_canais(ordem, api._versao)["ok"]
                    anotar("ordem: " + ",".join(ordem))
                time.sleep(1.5)  # deixa a tela montar a imagem gerada
                resposta_salvar = api.salvar_em(destino)
                anotar(f"salvar: {resposta_salvar}")
                if not resposta_salvar.get("ok"):
                    return
                limite = time.time() + 240
                while api._ocupado and time.time() < limite:
                    time.sleep(0.2)
                if api._ocupado:
                    anotar("erro: salvamento não terminou dentro do prazo")
                    return
                anotar(f"fim: {api.eventos[-1][0]} " + str(api.eventos[-1][1].get('detalhes', '')))
                if api.eventos[-1][0] == "salvo":
                    resposta_limpar = api.limpar()
                    assert api._arte is None and api._caminho is None and not api._canais_motor
                    assert api.pendente() == {"abertura": None, "separacao": None}
                    anotar(f"limpar: ok={resposta_limpar['ok']}; trabalho vazio")
            except Exception:  # noqa: BLE001
                anotar("erro:\n" + traceback.format_exc())
            finally:
                janela.destroy()
        elif len(sys.argv) > 1 and Path(sys.argv[1]).is_file():
            api.abrir_caminho(sys.argv[1])  # a tela busca o resultado com pendente()

    try:
        webview.start(ao_iniciar, http_server=True, private_mode=True)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
