"""OpenCV underwater image enhancement (CLAHE & color compensation)."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import cv2
import numpy as np


ENHANCEMENT_DISCLAIMER = (
    "Visually enhanced using OpenCV CLAHE contrast enhancement"
    " for inspection only. Original raw photograph is preserved separately"
    " and enhanced output must not be treated as unaltered scientific evidence."
)


def enhance_underwater_image(
    source_path: Path,
    dest_path: Path,
    *,
    apply_color_correction: bool = True,
    clahe_clip_limit: float = 2.2,
) -> Tuple[Path, str]:
    """Apply underwater visibility enhancement while leaving source_path untouched."""
    img = cv2.imread(str(source_path), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"OpenCV could not read image at {source_path}")

    working = img.copy()

    if apply_color_correction:
        # Gentle underwater red-channel compensation + bounded gray-world balance
        b, g, r = cv2.split(working.astype(np.float32))
        mean_b, mean_g, mean_r = float(np.mean(b)), float(np.mean(g)), float(np.mean(r))
        avg_gray = (mean_b + mean_g + mean_r) / 3.0

        # Underwater imagery attenuates red first; cap gain strictly to avoid false color halos
        gain_r = min(max(avg_gray / max(mean_r, 1.0), 0.85), 1.45)
        gain_g = min(max(avg_gray / max(mean_g, 1.0), 0.85), 1.25)
        gain_b = min(max(avg_gray / max(mean_b, 1.0), 0.75), 1.20)

        r = np.clip(r * gain_r, 0, 255)
        g = np.clip(g * gain_g, 0, 255)
        b = np.clip(b * gain_b, 0, 255)
        working = cv2.merge([b, g, r]).astype(np.uint8)

    # CLAHE on L channel in CIELAB space to enhance local underwater contrast
    lab = cv2.cvtColor(working, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=float(clahe_clip_limit), tileGridSize=(8, 8))
    l_enhanced = clahe.apply(l_chan)
    enhanced = cv2.cvtColor(cv2.merge([l_enhanced, a_chan, b_chan]), cv2.COLOR_LAB2BGR)

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dest_path), enhanced)

    disclaimer = ENHANCEMENT_DISCLAIMER
    if apply_color_correction:
        disclaimer = (
            "Visually enhanced using OpenCV CLAHE contrast enhancement and bounded "
            "underwater color correction for inspection only. Original raw photograph "
            "is preserved separately; enhanced imagery is not unaltered scientific evidence."
        )
    return dest_path, disclaimer
