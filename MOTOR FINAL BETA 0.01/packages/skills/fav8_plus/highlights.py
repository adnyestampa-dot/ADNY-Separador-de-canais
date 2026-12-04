"""Branco brilho RGB adaptativo e extração dos realces finos aprovados."""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image


def monochrome(rgb: np.ndarray, controls: dict[str, int]) -> np.ndarray:
    """Conversão numérica por seis famílias; aproxima o ajuste manual RGB.

    Não é uma chamada ao filtro nativo Preto e branco do Photoshop.
    """
    low = rgb.min(axis=2)
    high = rgb.max(axis=2)
    middle = np.clip(rgb.sum(axis=2) - low - high, low, high)
    primary = np.argmax(rgb, axis=2)
    secondary = np.argmin(rgb, axis=2)
    result = low.copy()
    for name, channel in (("red", 0), ("green", 1), ("blue", 2)):
        result += (high - middle) * (primary == channel) * (controls[name] / 100)
    for name, channel in (("cyan", 0), ("magenta", 1), ("yellow", 2)):
        result += (middle - low) * (secondary == channel) * (controls[name] / 100)
    return np.clip(result, 0, 1)


def highlight_recipe(rgb: np.ndarray, alpha: np.ndarray) -> tuple[dict[str, int], int]:
    """Estima os seis controles e o corte de Níveis para cada arte."""
    pixels = np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    pixels[alpha <= 0] = 0
    sample = Image.fromarray(pixels)
    sample.thumbnail((1000, 1000))
    rgb = np.asarray(sample, dtype=np.float32) / 255
    low = rgb.min(axis=2)
    high = rgb.max(axis=2)
    middle = np.clip(rgb.sum(axis=2) - low - high, low, high)
    chroma = high - low
    visible = high > 0.08
    potential = np.clip((low - 0.45) / 0.5, 0, 1) * np.clip(1 - chroma / 0.45, 0, 1)
    energy = float(potential[visible].mean()) if visible.any() else 0.0
    score = float(np.clip(np.sqrt(energy / 0.12), 0, 1))
    primary = np.argmax(rgb, axis=2)
    secondary = np.argmin(rgb, axis=2)
    controls = {}
    for name, selection, component in (
        ("red", primary == 0, high - middle),
        ("green", primary == 1, high - middle),
        ("blue", primary == 2, high - middle),
        ("cyan", secondary == 0, middle - low),
        ("magenta", secondary == 1, middle - low),
        ("yellow", secondary == 2, middle - low),
    ):
        weights = component * selection * visible
        local = float((potential * weights).sum() / max(float(weights.sum()), 1e-8))
        local_score = float(np.clip(np.sqrt(local / 0.12), 0, 1))
        controls[name] = int(round(-200 + 110 * (0.7 * score + 0.3 * local_score)))
    bw = monochrome(rgb, controls)
    positive = bw[(bw > 0) & visible]
    weak_fraction = float((positive < 45 / 255).mean()) if len(positive) else 1.0
    cut = int(np.clip(round(1 + 44 * (0.7 * (1 - score) + 0.3 * weak_fraction)), 1, 45))
    return controls, 255 - cut


def adaptive_highlight(
    rgb: np.ndarray, alpha: np.ndarray, *, relaxed: bool = False,
) -> tuple[np.ndarray, str]:
    controls, white_point = highlight_recipe(rgb, alpha)
    if relaxed:
        # Em artes com pouco brilho, o corte original chegava a retirar 45/255.
        # Reduz esse corte sem mudar a seleção das famílias de cor.
        cut = max(1, round((255 - white_point) * 0.55))
        white_point = 255 - cut
    mask = np.empty(alpha.shape, dtype=np.float32)
    # Limita a memória temporária sem reduzir a resolução da chapa.
    for first in range(0, len(rgb), 256):
        rows = slice(first, first + 256)
        bw = monochrome(rgb[rows], controls)
        bw = np.rint(bw * 255).astype(np.float32) / 255
        # Níveis em C=1-densidade: entrada 0 / 1 / white_point, saída 0 / 255.
        mask[rows] = np.clip((255 * bw - (255 - white_point)) / white_point, 0, 1)
    mask *= alpha
    setting = ", ".join(f"{key}={value}" for key, value in controls.items())
    return mask, f"Branco brilho RGB adaptativo: {setting}; Níveis 0/1/{white_point}."


def fine_highlight(mask: np.ndarray, *, relaxed: bool = False) -> np.ndarray:
    """Retira massas largas e preserva cristas, linhas e pequenos reflexos.

    Executado após a limpeza conjunta, como no PSD aprovado: a extração fina
    não altera a união usada para limpar a base, o cinza e as cores.
    """
    # A referência aprovada foi refinada a partir do canal spot exportado.
    density = 255 - (np.clip(1 - mask, 0, 1) * 255).astype(np.uint8)
    scale = max(mask.shape) / 4096
    radius_fine = max(2, round(4 * scale))
    radius_medium = max(radius_fine + 1, round((12 if relaxed else 9) * scale))
    differences = []
    for radius in (radius_fine, radius_medium):
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1,) * 2)
        broad = cv2.morphologyEx(density, cv2.MORPH_OPEN, kernel, borderType=cv2.BORDER_REPLICATE)
        differences.append(cv2.subtract(density, broad).astype(np.float32) / 255)
    original = density.astype(np.float32) / 255
    tone = np.clip((original - (0.05 if relaxed else 0.25)) / (0.4 if relaxed else 0.5), 0, 1)
    support = tone * tone * (3 - 2 * tone)
    result = np.maximum(differences[0], (0.7 if relaxed else 0.55) * differences[1]) * (1.3 if relaxed else 1.25) * support
    result = np.minimum(original, np.clip(result, 0, 0.8))
    result[result < (0.01 if relaxed else 0.03)] = 0
    refined = np.minimum(density, np.rint(result * 255).astype(np.uint8))
    # Evita um ponto extra de tinta na conversão float -> spot invertido 8 bits.
    result = np.nextafter(refined.astype(np.float32) / 255, np.float32(0))
    return np.minimum(result, mask)


def balanced_highlight(
    rgb: np.ndarray, alpha: np.ndarray, reference_mask: np.ndarray,
) -> tuple[np.ndarray, str]:
    """Acrescenta realces fracos sem reduzir o branco brilho já aprovado.

    A referência é a máscara anterior após a limpeza conjunta. O novo cálculo
    ocorre depois dessa limpeza, sem mudar sua união nem as outras chapas.
    """
    previous = fine_highlight(reference_mask)
    softer, note = adaptive_highlight(rgb, alpha, relaxed=True)
    extra = fine_highlight(softer, relaxed=True)
    mask = np.maximum(previous, extra)
    return mask, f"Branco brilho equilibrado: preserva o fino anterior, corte tonal suave e caudas desde 1%; limite 80%. {note}"
