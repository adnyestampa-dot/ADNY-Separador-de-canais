from __future__ import annotations

import logging
from typing import Sequence

import numpy as np
from PIL import Image

from packages.core.models.channel_info import ChannelInfo

logger = logging.getLogger(__name__)


def quantize_colors(
    image_array: np.ndarray,
    num_colors: int = 5,
) -> list[tuple[tuple[int, int, int], np.ndarray]]:
    """
    Baseline color separation via PIL quantize.
    Returns list of (color_rgb, mask) where mask is float 0-1.
    """
    pil = Image.fromarray(image_array.astype(np.uint8), mode="RGB")
    num_colors = max(2, min(12, num_colors))

    quantized = pil.quantize(colors=num_colors, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette()
    if palette is None:
        palette = [0] * (num_colors * 3)

    indices = np.array(quantized)
    results: list[tuple[tuple[int, int, int], np.ndarray]] = []

    for i in range(num_colors):
        color = (
            int(palette[i * 3]),
            int(palette[i * 3 + 1]),
            int(palette[i * 3 + 2]),
        )
        mask = (indices == i).astype(np.float32)
        if mask.sum() == 0:
            continue
        results.append((color, mask))

    logger.info("Quantização baseline: %d canais gerados", len(results))
    return results


def simple_kmeans_channels(
    image_array: np.ndarray,
    num_colors: int = 5,
) -> list[tuple[tuple[int, int, int], np.ndarray]]:
    """Simple K-means color clustering baseline."""
    try:
        import cv2
    except ImportError:
        logger.warning("OpenCV não disponível, usando quantização")
        return quantize_colors(image_array, num_colors)

    h, w = image_array.shape[:2]
    pixels = image_array.reshape(-1, 3).astype(np.float32)
    num_colors = max(2, min(12, num_colors))

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _compactness, labels, centers = cv2.kmeans(
        pixels,
        num_colors,
        None,
        criteria,
        3,
        cv2.KMEANS_PP_CENTERS,
    )
    labels = labels.flatten().reshape(h, w)
    results: list[tuple[tuple[int, int, int], np.ndarray]] = []

    for i, center in enumerate(centers):
        color = (int(center[0]), int(center[1]), int(center[2]))
        mask = (labels == i).astype(np.float32)
        if mask.sum() == 0:
            continue
        results.append((color, mask))

    logger.info("K-means baseline: %d canais gerados", len(results))
    return results


def compose_separation_preview(
    channels: Sequence[ChannelInfo],
    shape: tuple[int, int],
) -> Image.Image:
    """Compose visible channels into RGB preview image."""
    h, w = shape
    composite = np.zeros((h, w, 3), dtype=np.float32)
    for ch in channels:
        if not ch.visible or ch.mask is None:
            continue
        mask = ch.mask.astype(np.float32)
        if mask.max() > 1:
            mask = mask / 255.0
        for c in range(3):
            composite[:, :, c] += mask * ch.color_rgb[c] * ch.opacity
    composite = np.clip(composite, 0, 255).astype(np.uint8)
    return Image.fromarray(composite, mode="RGB")


def compose_channel_preview(channel: ChannelInfo, shape: tuple[int, int]) -> Image.Image:
    """Render single channel as RGBA preview."""
    h, w = shape
    if channel.mask is None:
        return Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = channel.mask
    if mask.max() <= 1:
        mask = (mask * 255).astype(np.uint8)
    layer = np.zeros((h, w, 4), dtype=np.uint8)
    layer[:, :, 0] = channel.color_rgb[0]
    layer[:, :, 1] = channel.color_rgb[1]
    layer[:, :, 2] = channel.color_rgb[2]
    layer[:, :, 3] = (mask.astype(np.float32) * channel.opacity * 255).astype(np.uint8)
    return Image.fromarray(layer, mode="RGBA")
