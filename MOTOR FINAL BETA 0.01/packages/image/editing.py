from __future__ import annotations

import logging

import cv2
import numpy as np
from PIL import Image, ImageEnhance

logger = logging.getLogger(__name__)


def adjust_saturation(image: Image.Image, factor: float) -> Image.Image:
    """Adjust saturation. factor > 1 saturates, < 1 desaturates."""
    rgb = image.convert("RGB")
    enhancer = ImageEnhance.Color(rgb)
    result = enhancer.enhance(max(0.0, factor))
    logger.info("Saturação ajustada: factor=%.2f", factor)
    return result


def apply_eraser_to_mask(
    mask: np.ndarray,
    cx: int,
    cy: int,
    diameter: int,
    hardness: float = 0.5,
) -> np.ndarray:
    """Erase circular area from float mask 0-1."""
    h, w = mask.shape[:2]
    out = mask.copy().astype(np.float32)
    radius = max(1, diameter // 2)
    y, x = np.ogrid[:h, :w]
    dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    inner = radius * hardness
    falloff = np.clip((dist - inner) / max(1, radius - inner), 0, 1)
    brush = 1.0 - falloff
    brush[dist > radius] = 0
    out = np.clip(out - brush, 0, 1)
    return out


def apply_eraser_to_image(
    image: Image.Image,
    cx: int,
    cy: int,
    diameter: int,
    hardness: float = 0.5,
) -> Image.Image:
    """Paint eraser stroke on RGBA or RGB image."""
    rgba = image.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    alpha = arr[:, :, 3].astype(np.float32) / 255.0
    alpha = apply_eraser_to_mask(alpha, cx, cy, diameter, hardness)
    arr[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def sharpen_image(image: Image.Image, amount: float = 1.0) -> Image.Image:
    rgb = image.convert("RGB")
    arr = np.array(rgb)
    blurred = cv2.GaussianBlur(arr, (0, 0), 3)
    sharp = cv2.addWeighted(arr, 1.0 + amount, blurred, -amount, 0)
    return Image.fromarray(np.clip(sharp, 0, 255).astype(np.uint8))
