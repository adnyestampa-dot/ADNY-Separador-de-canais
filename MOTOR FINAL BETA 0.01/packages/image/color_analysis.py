"""Análise objetiva de cores e tons para perguntas da IA sobre imagens."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
from PIL import Image
from skimage.color import deltaE_cie76, rgb2lab

logger = logging.getLogger(__name__)

# Paleta de nomes em português (RGB 0-255) para descrição humana.
_NAMED_COLORS_PT: list[tuple[str, tuple[int, int, int]]] = [
    ("preto", (0, 0, 0)),
    ("branco", (255, 255, 255)),
    ("cinza escuro", (64, 64, 64)),
    ("cinza", (128, 128, 128)),
    ("cinza claro", (192, 192, 192)),
    ("vermelho", (220, 20, 60)),
    ("vermelho escuro", (139, 0, 0)),
    ("laranja", (255, 140, 0)),
    ("amarelo", (255, 215, 0)),
    ("amarelo claro", (255, 255, 102)),
    ("verde", (34, 139, 34)),
    ("verde claro", (144, 238, 144)),
    ("azul", (30, 144, 255)),
    ("azul escuro", (0, 0, 139)),
    ("azul claro", (135, 206, 250)),
    ("ciano", (0, 206, 209)),
    ("roxo", (128, 0, 128)),
    ("violeta", (148, 0, 211)),
    ("rosa", (255, 105, 180)),
    ("magenta", (255, 0, 255)),
    ("marrom", (139, 69, 19)),
    ("marrom claro", (210, 180, 140)),
    ("bege", (245, 245, 220)),
    ("ocre", (204, 119, 34)),
    ("dourado", (218, 165, 32)),
    ("vinho", (128, 0, 32)),
    ("turquesa", (64, 224, 208)),
    ("oliva", (107, 142, 35)),
    ("salmão", (250, 128, 114)),
]

_LAB_NAMED = np.array(
    [rgb2lab(np.array([[c]], dtype=np.float64) / 255.0)[0, 0] for _, c in _NAMED_COLORS_PT]
)


def rgb_to_color_name(rgb: tuple[int, int, int]) -> str:
    """Mapeia RGB para o nome de cor em português mais próximo (percepção LAB)."""
    lab = rgb2lab(np.array([[rgb]], dtype=np.float64) / 255.0)[0, 0]
    distances = [float(deltaE_cie76(lab, named)) for named in _LAB_NAMED]
    idx = int(np.argmin(distances))
    return _NAMED_COLORS_PT[idx][0]


def _crop_bbox(image: Image.Image, bbox: list[int] | None) -> Image.Image:
    if not bbox or len(bbox) < 4:
        return image
    x0, y0, x1, y1 = (int(v) for v in bbox[:4])
    w, h = image.size
    x0, x1 = max(0, min(x0, x1)), min(w, max(x0, x1))
    y0, y1 = max(0, min(y0, y1)), min(h, max(y0, y1))
    if x1 <= x0 or y1 <= y0:
        return image
    return image.crop((x0, y0, x1, y1))


def _resize_for_analysis(image: Image.Image, max_side: int = 320) -> Image.Image:
    w, h = image.size
    if max(w, h) <= max_side:
        return image
    scale = max_side / max(w, h)
    return image.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.BILINEAR)


def _kmeans_lab(pixels_lab: np.ndarray, k: int, max_iter: int = 25) -> tuple[np.ndarray, np.ndarray]:
    """K-means leve em LAB para agrupar cores dominantes."""
    n = pixels_lab.shape[0]
    if n == 0:
        return np.zeros((0, 3)), np.zeros(0, dtype=np.int32)
    k = min(k, n)
    rng = np.random.default_rng(42)
    idx = rng.choice(n, size=k, replace=False)
    centers = pixels_lab[idx].astype(np.float64).copy()
    labels = np.zeros(n, dtype=np.int32)
    for _ in range(max_iter):
        dists = np.linalg.norm(pixels_lab[:, None, :] - centers[None, :, :], axis=2)
        new_labels = np.argmin(dists, axis=1).astype(np.int32)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for ci in range(k):
            mask = labels == ci
            if np.any(mask):
                centers[ci] = pixels_lab[mask].mean(axis=0)
    return centers, labels


def analyze_dominant_colors(
    image: Image.Image,
    *,
    bbox: list[int] | None = None,
    top_n: int = 5,
    alpha_threshold: int = 12,
) -> list[dict[str, Any]]:
    """Retorna cores dominantes com nome humano, hex e percentual de área."""
    cropped = _crop_bbox(image.convert("RGBA"), bbox)
    small = _resize_for_analysis(cropped)
    arr = np.array(small, dtype=np.uint8)
    rgb = arr[:, :, :3].astype(np.float64) / 255.0
    alpha = arr[:, :, 3]
    valid = alpha > alpha_threshold
    if not np.any(valid):
        valid = np.ones(alpha.shape, dtype=bool)

    pixels_rgb = rgb[valid]
    pixels_lab = rgb2lab(pixels_rgb.reshape(-1, 1, 3)).reshape(-1, 3)
    k = min(top_n + 2, max(3, len(pixels_lab) // 500))
    centers_lab, labels = _kmeans_lab(pixels_lab, k)

    total = len(labels)
    clusters: list[dict[str, Any]] = []
    for ci in range(centers_lab.shape[0]):
        count = int(np.sum(labels == ci))
        if count == 0:
            continue
        pct = round(100.0 * count / total, 1)
        # Centro em RGB para nome e hex
        center_rgb = pixels_rgb[labels == ci].mean(axis=0)
        r, g, b = (int(np.clip(x * 255, 0, 255)) for x in center_rgb)
        name = rgb_to_color_name((r, g, b))
        clusters.append(
            {
                "name": name,
                "hex": f"#{r:02x}{g:02x}{b:02x}",
                "rgb": [r, g, b],
                "percentage": pct,
            }
        )

    clusters.sort(key=lambda c: c["percentage"], reverse=True)
    # Mesclar clusters com mesmo nome (ex.: dois tons de laranja)
    merged: dict[str, dict[str, Any]] = {}
    for c in clusters:
        key = c["name"]
        if key not in merged:
            merged[key] = dict(c)
        else:
            merged[key]["percentage"] = round(merged[key]["percentage"] + c["percentage"], 1)
    result = sorted(merged.values(), key=lambda c: c["percentage"], reverse=True)
    return result[:top_n]


def analyze_image_tones(image: Image.Image, *, bbox: list[int] | None = None) -> dict[str, Any]:
    """Estatísticas de luminosidade e transparência."""
    cropped = _crop_bbox(image.convert("RGBA"), bbox)
    small = _resize_for_analysis(cropped)
    arr = np.array(small, dtype=np.uint8)
    alpha = arr[:, :, 3]
    rgb = arr[:, :, :3].astype(np.float64) / 255.0
    valid = alpha > 12
    if not np.any(valid):
        valid = np.ones(alpha.shape, dtype=bool)

    luminance = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    lum_valid = luminance[valid]
    transparent_pct = round(100.0 * float(np.mean(alpha <= 12)), 1)

    return {
        "brightness_mean": round(float(np.mean(lum_valid)) * 100, 1),
        "brightness_label": _brightness_label(float(np.mean(lum_valid))),
        "contrast_spread": round(float(np.std(lum_valid)) * 100, 1),
        "transparent_area_pct": transparent_pct,
        "has_transparency": transparent_pct > 1.0,
    }


def _brightness_label(mean_lum: float) -> str:
    if mean_lum < 0.25:
        return "escura"
    if mean_lum < 0.45:
        return "média-escura"
    if mean_lum < 0.65:
        return "média"
    if mean_lum < 0.8:
        return "média-clara"
    return "clara"


def build_color_summary_pt(colors: list[dict[str, Any]], max_names: int = 3) -> str:
    """Frase pronta em português sobre cores predominantes."""
    if not colors:
        return "Não foi possível identificar cores dominantes na área analisada."
    top = colors[:max_names]
    names = [c["name"] for c in top]
    if len(names) == 1:
        return (
            f"A cor {names[0]} é a mais predominante na imagem "
            f"({top[0]['percentage']:.0f}% da área analisada)."
        )
    if len(names) == 2:
        return (
            f"As cores {names[0]} e {names[1]} são as mais predominantes na imagem "
            f"({top[0]['percentage']:.0f}% e {top[1]['percentage']:.0f}% da área)."
        )
    joined = ", ".join(names[:-1]) + f" e {names[-1]}"
    pcts = ", ".join(f"{c['percentage']:.0f}%" for c in top)
    return f"As cores {joined} são as mais predominantes na imagem ({pcts} da área)."
