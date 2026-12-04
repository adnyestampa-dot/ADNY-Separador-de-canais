from __future__ import annotations

import logging
from pathlib import Path

from PIL import Image

from packages.core.models.image_document import ImageDocument

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"}


def load_image(path: str | Path) -> ImageDocument:
    """Load image from disk and return normalized RGB ImageDocument."""
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Formato não suportado: {path.suffix}")

    logger.info("Abrindo imagem: %s", path)
    with Image.open(path) as img:
        doc = ImageDocument.from_pil(img, str(path.resolve()))
    logger.info("Imagem carregada: %dx%d dpi=%s", doc.width, doc.height, doc.dpi)
    return doc


def save_image(
    image: Image.Image,
    path: str | Path,
    dpi: tuple[float, float] = (300.0, 300.0),
) -> None:
    """Save PIL image to disk with optional DPI metadata."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = "PNG" if path.suffix.lower() == ".png" else None
    image.save(path, format=fmt, dpi=dpi)
    logger.info("Imagem exportada: %s (%dx%d @ %s DPI)", path, image.width, image.height, dpi[0])
