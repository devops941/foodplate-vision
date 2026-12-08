"""
FoodPlate Vision - Mask R-CNN Detector

Wraps torchvision's Mask R-CNN (COCO pre-trained).
Torch/torchvision are imported LAZILY inside methods — this module can be
imported even when neither package is installed.

If torch is not available, calling detect() raises RuntimeError.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import cv2
import numpy as np

from app.vision import labels as labels_mod
from app.vision.base import bbox_from_mask, mask_to_polygon

# Module-level cache (populated on first successful load)
_model_cache: Any = None
_weights_cache: Any = None


def _load_model() -> tuple[Any, Any]:
    """
    Lazily load the Mask R-CNN model and cache it.

    Returns:
        (model, weights) tuple.

    Raises:
        RuntimeError: if torch/torchvision is unavailable.
    """
    global _model_cache, _weights_cache
    if _model_cache is not None:
        return _model_cache, _weights_cache

    try:
        import torch  # noqa: F401 — intentional lazy import
        from torchvision.models.detection import (
            MaskRCNN_ResNet50_FPN_Weights,
            maskrcnn_resnet50_fpn,
        )
    except ImportError as exc:
        raise RuntimeError(
            f"torch/torchvision not installed: {exc}. "
            "Install requirements-ml.txt to enable Mask R-CNN."
        ) from exc

    weights = MaskRCNN_ResNet50_FPN_Weights.DEFAULT
    model = maskrcnn_resnet50_fpn(weights=weights)
    model.eval()

    _model_cache = model
    _weights_cache = weights
    return model, weights


class MaskRCNNDetector:
    """
    Mask R-CNN food detector.

    Maps COCO class names to our 40-class food vocabulary via COCO_TO_FOOD.
    Requires torch and torchvision — raises RuntimeError if not installed.
    """

    _SCORE_THRESHOLD = 0.3  # minimum model score to consider a detection

    def detect(self, bgr: np.ndarray, threshold: float) -> dict[str, Any]:
        """
        Run Mask R-CNN on a BGR image.

        Args:
            bgr:       OpenCV BGR image (uint8).
            threshold: Confidence threshold; regions below are flagged.

        Returns:
            Detection result dict matching DetectionResult schema.

        Raises:
            RuntimeError: if torch is not installed.
        """
        try:
            import torch
            from torchvision.transforms.functional import to_tensor
        except ImportError as exc:
            raise RuntimeError(
                f"torch/torchvision not installed: {exc}"
            ) from exc

        model, weights = _load_model()

        H, W = bgr.shape[:2]

        # Convert BGR -> RGB -> float tensor [0,1], shape (3, H, W)
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        tensor = to_tensor(rgb)  # already in [0,1]

        with torch.no_grad():
            outputs = model([tensor])

        out = outputs[0]
        scores: list[float] = out["scores"].tolist()
        pred_labels: list[int] = out["labels"].tolist()
        masks_raw = out["masks"]  # (N, 1, H, W) float

        # Category names from weights metadata
        categories: list[str] = weights.meta["categories"]

        regions: list[dict[str, Any]] = []
        region_id = 0

        for i, (score, label_idx) in enumerate(zip(scores, pred_labels)):
            if score < self._SCORE_THRESHOLD:
                continue

            # Map COCO label to food label
            coco_name = categories[label_idx]
            food_name = labels_mod.COCO_TO_FOOD.get(coco_name)
            if food_name is None:
                continue  # Unmapped COCO category — skip

            region_id += 1

            # Build binary mask
            mask_np = (masks_raw[i, 0].numpy() > 0.5).astype(np.uint8)

            area_px = int(np.sum(mask_np))
            polygon = mask_to_polygon(mask_np)
            bbox = bbox_from_mask(mask_np)

            confidence = round(float(score), 4)
            regions.append({
                "id": region_id,
                "label": food_name,
                "confidence": confidence,
                "needs_review": confidence < threshold,
                "bbox": bbox,
                "polygon": polygon,
                "area_px": area_px,
                "color": labels_mod.color_for(food_name),
                "alternatives": labels_mod.alternatives_for(food_name, confidence),
            })

        return {
            "backend": "maskrcnn",
            "model": "maskrcnn_resnet50_fpn (COCO)",
            "threshold": threshold,
            "image_width": W,
            "image_height": H,
            "basis": "estimated",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "regions": regions,
        }
