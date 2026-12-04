from __future__ import annotations

import numpy as np
from PIL import Image, ImageQt
from PySide6.QtGui import QPixmap


def pil_to_numpy(image: Image.Image) -> np.ndarray:
    """Convert PIL RGB/RGBA image to NumPy array (RGB order)."""
    rgb = image.convert("RGB")
    return np.array(rgb, dtype=np.uint8)


def numpy_to_pil(array: np.ndarray, mode: str = "RGB") -> Image.Image:
    """Convert NumPy array to PIL Image."""
    if array.dtype != np.uint8:
        array = np.clip(array, 0, 255).astype(np.uint8)
    return Image.fromarray(array, mode=mode)


def bgr_to_rgb(array: np.ndarray) -> np.ndarray:
    """Convert OpenCV BGR array to RGB."""
    if array.ndim == 3 and array.shape[2] == 3:
        return array[:, :, ::-1].copy()
    return array


def rgb_to_bgr(array: np.ndarray) -> np.ndarray:
    """Convert RGB array to OpenCV BGR."""
    if array.ndim == 3 and array.shape[2] == 3:
        return array[:, :, ::-1].copy()
    return array


def pil_to_qpixmap(image: Image.Image) -> QPixmap:
    """Convert PIL Image to QPixmap for Qt display."""
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA")
    qimage = ImageQt.ImageQt(image)
    return QPixmap.fromImage(qimage)
