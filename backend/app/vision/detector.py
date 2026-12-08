"""
FoodPlate Vision - Unified Detector Entry Point

run_detection() selects the appropriate backend based on the 'backend' param:
  - "auto"     : try MaskRCNN, fall back to Demo on any failure
  - "maskrcnn" : force MaskRCNN; raise on failure (caller returns 503)
  - "demo"     : always use DemoDetector

Detector instances are cached at module level.
"""
from __future__ import annotations

import logging
import os
from typing import Any

import cv2
import numpy as np

from app.config import settings
from app.vision.demo import DemoDetector
from app.vision.gemini_detector import GeminiVisionDetector
from app.vision.maskrcnn import MaskRCNNDetector

logger = logging.getLogger(__name__)

# Module-level cached detector instances
_demo_detector: DemoDetector | None = None
_maskrcnn_detector: MaskRCNNDetector | None = None


def _get_demo() -> DemoDetector:
    global _demo_detector
    if _demo_detector is None:
        _demo_detector = DemoDetector()
    return _demo_detector


def _get_maskrcnn() -> MaskRCNNDetector:
    global _maskrcnn_detector
    if _maskrcnn_detector is None:
        _maskrcnn_detector = MaskRCNNDetector()
    return _maskrcnn_detector


def run_detection(image_bytes: bytes, threshold: float, backend: str) -> dict[str, Any]:
    """
    Decode image bytes and run detection with the specified backend.

    Args:
        image_bytes: Raw image bytes (JPEG/PNG/WEBP).
        threshold:   Confidence threshold for needs_review flag.
        backend:     One of "auto", "gemini", "maskrcnn", "demo".
    """
    # Decode bytes
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Could not decode image bytes — unsupported or corrupt image.")

    img_h, img_w = bgr.shape[:2]

    if backend == "demo":
        return _get_demo().detect(bgr, threshold)

    if backend == "gemini":
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        return GeminiVisionDetector(
            api_key=settings.gemini_api_key,
            model=settings.gemini_vision_model,
        ).detect(image_bytes, img_w, img_h, threshold)

    if backend == "maskrcnn":
        # Raises RuntimeError if torch unavailable — caller converts to 503
        return _get_maskrcnn().detect(bgr, threshold)

    # backend == "auto": try Gemini Vision first (when configured & not in pytest),
    # then MaskRCNN, then fall back to Demo
    if settings.gemini_api_key and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            res = GeminiVisionDetector(
                api_key=settings.gemini_api_key,
                model=settings.gemini_vision_model,
            ).detect(image_bytes, img_w, img_h, threshold)
            if res.get("regions"):
                return res
        except Exception as exc:
            logger.warning("Gemini Vision detection failed, falling back: %s", exc)

    try:
        return _get_maskrcnn().detect(bgr, threshold)
    except Exception:
        return _get_demo().detect(bgr, threshold)
