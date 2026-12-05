"""OpenCV based image analysis for complaint photos.

The helpers below perform quality checks (blur / darkness / resolution) and
produce assistive scene cues.  They are deliberately conservative: results are
presented as guidance to the citizen, never as a hard rejection.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import numpy as np

from . import config

try:  # pragma: no cover - import guard
    import cv2

    _CV2_AVAILABLE = True
except Exception:  # pragma: no cover
    cv2 = None
    _CV2_AVAILABLE = False


BLUR_THRESHOLD = 100.0        # variance of Laplacian
DARK_THRESHOLD = 50.0         # mean brightness
MIN_SHORT_SIDE = 300          # pixels


def cv2_available() -> bool:
    return _CV2_AVAILABLE


def save_upload(data: bytes, filename: str) -> Path:
    """Persist an uploaded image under ``data/uploads`` with a unique name."""
    suffix = Path(filename).suffix.lower() or ".jpg"
    target = config.UPLOADS_DIR / f"{uuid.uuid4().hex}{suffix}"
    target.write_bytes(data)
    return target


def _load(path: str | Path) -> "np.ndarray | None":
    if not _CV2_AVAILABLE:
        return None
    image = cv2.imread(str(path))
    return image


def assess_image(path: str | Path) -> dict[str, Any]:
    """Return quality metrics and advisory flags for an image."""
    result: dict[str, Any] = {
        "available": _CV2_AVAILABLE,
        "blurry": None,
        "dark": None,
        "low_resolution": None,
        "sharpness": None,
        "brightness": None,
        "width": None,
        "height": None,
        "tags": [],
        "notes": [],
        "score": None,
    }
    if not _CV2_AVAILABLE:
        result["notes"].append("OpenCV not installed - image checks skipped.")
        return result

    image = _load(path)
    if image is None:
        result["notes"].append("Image could not be read.")
        return result

    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))

    result.update(
        width=width,
        height=height,
        sharpness=round(sharpness, 2),
        brightness=round(brightness, 2),
    )
    result["blurry"] = sharpness < BLUR_THRESHOLD
    result["dark"] = brightness < DARK_THRESHOLD
    result["low_resolution"] = min(height, width) < MIN_SHORT_SIDE

    if result["blurry"]:
        result["notes"].append("Photo looks blurry - a sharper image improves verification.")
    if result["dark"]:
        result["notes"].append("Photo is quite dark - consider retaking in daylight.")
    if result["low_resolution"]:
        result["notes"].append("Low resolution - try a higher quality photo.")

    result["tags"] = _scene_tags(image)
    result["score"] = _quality_score(result)
    return result


def _quality_score(metrics: dict[str, Any]) -> int:
    score = 100
    if metrics.get("blurry"):
        score -= 35
    if metrics.get("dark"):
        score -= 25
    if metrics.get("low_resolution"):
        score -= 20
    return max(0, score)


def _scene_tags(image: "np.ndarray", top_n: int = 3) -> list[str]:
    """Very light-weight colour/edge heuristics used as assistive cues."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    mean_sat = float(np.mean(hsv[:, :, 1]))
    mean_val = float(np.mean(hsv[:, :, 2]))
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # green vegetation
    green_mask = cv2.inRange(hsv, (35, 40, 40), (85, 255, 255))
    green_ratio = float(np.count_nonzero(green_mask)) / gray.size

    # blue-ish water / sky
    blue_mask = cv2.inRange(hsv, (90, 40, 40), (130, 255, 255))
    blue_ratio = float(np.count_nonzero(blue_mask)) / gray.size

    # neutral grey (road surface / concrete)
    sat_low = mean_sat < 60
    edges = cv2.Canny(gray, 60, 180)
    edge_density = float(np.count_nonzero(edges)) / gray.size

    cues: list[tuple[str, float]] = []
    if green_ratio > 0.18:
        cues.append(("vegetation", green_ratio))
    if blue_ratio > 0.18:
        cues.append(("water-or-sky", blue_ratio))
    if sat_low and edge_density > 0.04:
        cues.append(("paved-surface", edge_density))
    if mean_val < 70:
        cues.append(("low-light", 1 - mean_val / 255))
    if edge_density > 0.12:
        cues.append(("cluttered-scene", edge_density))

    cues.sort(key=lambda item: item[1], reverse=True)
    return [tag for tag, _ in cues[:top_n]]


def summarize(metrics: dict[str, Any]) -> str:
    """One-line, human readable summary stored with the complaint."""
    if not metrics.get("available"):
        return "not analysed"
    bits = []
    if metrics.get("width") and metrics.get("height"):
        bits.append(f"{metrics['width']}x{metrics['height']}")
    bits.append("sharp" if not metrics.get("blurry") else "blurry")
    bits.append("well-lit" if not metrics.get("dark") else "dark")
    if metrics.get("tags"):
        bits.append("tags: " + ", ".join(metrics["tags"]))
    return "; ".join(bits)
