from __future__ import annotations

import logging

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def compute_metrics(
    original: Image.Image,
    result: Image.Image,
    reference: Image.Image | None = None,
) -> dict[str, float | int | None]:
    """Compute basic image comparison metrics."""
    orig = np.array(original.convert("RGB"), dtype=np.float32)
    res = np.array(result.convert("RGB"), dtype=np.float32)
    if orig.shape != res.shape:
        res = cv2.resize(res, (orig.shape[1], orig.shape[0]))

    mae = float(np.mean(np.abs(orig - res)))
    mse = float(np.mean((orig - res) ** 2))
    color_diff = mae

    orig_gray = cv2.cvtColor(orig.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    res_gray = cv2.cvtColor(res.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    edges_orig = cv2.Canny(orig_gray, 50, 150)
    edges_res = cv2.Canny(res_gray, 50, 150)
    edge_overlap = float(np.sum(edges_orig & edges_res) / max(1, np.sum(edges_orig)))
    noise_level = float(np.std(res - orig))

    ref_diff = None
    if reference is not None:
        ref = np.array(reference.convert("RGB"), dtype=np.float32)
        if ref.shape != orig.shape:
            ref = cv2.resize(ref, (orig.shape[1], orig.shape[0]))
        ref_diff = float(np.mean(np.abs(ref - res)))

    return {
        "color_difference": round(color_diff, 2),
        "edge_fidelity": round(edge_overlap, 4),
        "noise_level": round(noise_level, 2),
        "detail_loss_mse": round(mse, 2),
        "reference_difference": round(ref_diff, 2) if ref_diff is not None else None,
    }
