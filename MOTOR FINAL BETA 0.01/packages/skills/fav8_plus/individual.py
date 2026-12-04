"""Tons ROANTONE opcionais: uma chapa por pedido, a partir da arte original.

Reutiliza o NNLS em RGB linear do motor, acrescentando somente a tinta solicitada
à base de referência. Uma janela perceptual contínua limita a captura ao tom:
sem ela uma tinta escura também poderia explicar laranjas e peles muito claros.
Os canais padrão e as outras chapas opcionais nunca são recalculados aqui.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
from scipy.ndimage import map_coordinates
from skimage.color import deltaE_ciede2000, rgb2lab

from packages.core.models.channel_info import ChannelInfo
from packages.skills.fav8_plus.engine import ENGINE_VERSION, Fav8Engine, _smoothstep
from packages.skills.fav8_plus.models import Fav8Config, ImageInput, SimProcessConfig


@dataclass(frozen=True, slots=True)
class IndividualTone:
    code: str
    group: str
    name: str
    rgb: tuple[int, int, int]

    @property
    def key(self) -> str:
        return "roantone_" + self.code.lower()


INDIVIDUAL_TONES = (
    IndividualTone("LJ802", "Marrons", "Marrom caramelo", (155, 100, 45)),
    IndividualTone("LJ902", "Marrons", "Marrom café", (98, 46, 0)),
    IndividualTone("AM010", "Laranjas", "Laranja dourado", (238, 139, 0)),
    IndividualTone("LJ700", "Laranjas", "Laranja avermelhado", (217, 76, 0)),
    IndividualTone("AZ104", "Azuis", "Azul cianado claro", (44, 167, 255)),
    IndividualTone("AZ700", "Azuis", "Azul profundo", (17, 36, 121)),
    IndividualTone("AMF404", "Pele", "Bege claro quente", (255, 206, 150)),
    IndividualTone("LJ703", "Pele", "Pele média quente", (222, 149, 100)),
)


def individual_tone(code: str) -> IndividualTone:
    for tone in INDIVIDUAL_TONES:
        if tone.code == code:
            return tone
    raise ValueError("Escolha um dos oito tons ROANTONE disponíveis.")


@lru_cache(maxsize=8)
def _individual_lut(code: str) -> np.ndarray:
    tone = individual_tone(code)
    base = SimProcessConfig(enabled=True)
    config = replace(
        base,
        palette=base.palette + ((tone.key, tone.name, tone.name, tone.rgb, "chromatic"),),
        # A coluna de uma tinta escura é menor no RGB linear: a penalidade padrão
        # apagaria o marrom café. O limite perceptual abaixo protege as outras cores.
        ink_lambdas=base.ink_lambdas + ((tone.key, 0.002),),
    )
    engine = Fav8Engine(Fav8Config(sim_process=config))
    colors = np.indices((33, 33, 33), dtype=np.float64).reshape(3, -1).T / 32
    colors = np.rint(colors * 255) / 255
    values, _ = engine._sim_color_model(colors, np.zeros(3), config, linear=True)
    lab = rgb2lab(colors.reshape(-1, 1, 3)).reshape(-1, 3)
    reference = rgb2lab(np.array(tone.rgb, dtype=float).reshape(1, 1, 3) / 255).reshape(1, 3)
    distance = deltaE_ciede2000(lab, reference)
    # Densidade plena na vizinhança do tom e queda suave entre ΔE00 8 e 38.
    # Não é um limiar de aprovação de cor impressa nem descarte por área.
    affinity = _smoothstep((38.0 - distance) / 30.0)
    lut = (values[tone.key] * affinity).reshape(33, 33, 33).astype(np.float32)
    lut.setflags(write=False)
    return lut


def separate_individual(image: ImageInput, code: str) -> ChannelInfo:
    """Extrai só o tom escolhido, sem piso de 3%, sem limpeza por área e sem retícula."""
    tone = individual_tone(code)
    rgb, alpha = Fav8Engine._read_input(image)
    lut = _individual_lut(code)
    config = SimProcessConfig(enabled=True)
    height, width = alpha.shape
    mask = np.empty((height, width), dtype=np.float32)
    for start in range(0, height, 160):
        stop = min(height, start + 160)
        block = rgb[start:stop]
        coords = np.moveaxis(np.rint(block * 255).astype(np.float32) * (32 / 255), -1, 0)
        density = map_coordinates(lut, coords, order=1, prefilter=False, mode="nearest")
        support = _smoothstep(np.linalg.norm(block, axis=-1) / config.knockout_tolerance)
        # Neutros pertencem ao cinza/brancos; o bege não deve pintar branco puro.
        # A queda é contínua nos pixels pouco cromáticos, sem um corte de densidade.
        chromatic = _smoothstep((block.max(axis=-1) - block.min(axis=-1)) / 0.10)
        mask[start:stop] = np.clip(density * support * chromatic * alpha[start:stop], 0, 1)
    name = f"{tone.name} · {tone.code}"
    channel = ChannelInfo.create(
        name, tone.rgb, mask, key=tone.key, export_name=name, role="chromatic",
        engine_version=ENGINE_VERSION, spot_quantization="nearest",
    )
    channel.visible = False
    return channel
