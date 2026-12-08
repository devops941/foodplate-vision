"""
FoodPlate Vision - Demo Color Segmenter

Pure OpenCV/NumPy detector — no torch dependency.
Uses k-means clustering in Lab color space to find color regions,
then maps mean HSV to plausible food labels via a heuristic table.

This is the fallback backend when torch/torchvision is not installed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import cv2
import numpy as np

from app.vision import labels as labels_mod
from app.vision.base import bbox_from_mask, mask_to_polygon

# Deterministic RNG seed for reproducibility
cv2.setRNGSeed(42)

# ---------------------------------------------------------------------------
# HSV heuristic table
# Each entry: (hue_low, hue_high, sat_low, sat_high, val_low, val_high, label)
# Hue in [0,180], Sat/Val in [0,255]
# Checked top-to-bottom; first match wins.
# ---------------------------------------------------------------------------
_HSV_RULES: list[tuple[int, int, int, int, int, int, str]] = [
    # Very bright, very low saturation → white grain / rice
    (  0, 180,   0,  40, 200, 255, "rice"),
    # Very pale (low sat, high val) → curd / idli
    (  0, 180,   0,  50, 170, 255, "curd"),
    # Green hues → salad (fresh greens / dry veg)
    ( 36,  85,  60, 255, 50, 255, "salad"),
    # Dark green → poriyal / dry green vegetable
    ( 36,  85,  30, 255, 30, 170, "poriyal"),
    # Yellow-green / lime → salad
    ( 25,  40,  80, 255, 100, 255, "salad"),
    # Pure yellow (narrow band) → dal / banana
    ( 22,  32, 100, 255, 150, 255, "dal"),
    # Broad yellow-orange → mango / banana
    ( 15,  30, 100, 255, 150, 255, "banana"),
    # Orange → orange / chicken_curry
    (  8,  18, 120, 255, 100, 255, "orange"),
    # Red/dark-red (wraps around 0 — handled via two bands)
    (  0,   8, 120, 255,  60, 255, "tomato"),
    (160, 180, 120, 255,  60, 255, "tomato"),
    # Deep red → apple / rajma
    (  0,  10, 150, 255,  40, 180, "apple"),
    (165, 180, 150, 255,  40, 180, "apple"),
    # Dark reddish-brown → sambar / chicken_curry
    (  0,  18,  80, 200,  30, 130, "sambar"),
    # Brown (medium sat, medium val) → chapati / bread
    ( 10,  25,  60, 180,  80, 200, "chapati"),
    # Warm tan / golden → fried_rice / dosa
    ( 20,  35,  50, 160, 100, 220, "fried_rice"),
    # Dark brown → biryani
    ( 10,  22,  60, 200,  30,  90, "biryani"),
    # Purple / violet → grapes
    (110, 150,  60, 255,  30, 200, "grapes"),
    # Pink-magenta → cake / donut
    (145, 165,  50, 255, 100, 255, "cake"),
    # Very pale yellow → poha / upma
    ( 20,  35,  10,  80, 170, 255, "poha"),
    # Low sat, medium val grey → bread / naan
    (  0, 180,   0,  60, 100, 180, "bread"),
    # Dark (low val, any sat) → coffee / chocolate-like → biryani fallback
    (  0, 180,   0, 255,   0,  50, "biryani"),
    # Catch-all → chicken_curry (warm-toned default)
    (  0, 180,   0, 255,   0, 255, "chicken_curry"),
]


def _region_shape_and_texture(
    mask_work: np.ndarray,
    gray_work: np.ndarray,
    total_px_work: int,
) -> dict[str, float]:
    """Compute shape (circularity, aspect_ratio, area_frac) and texture (Laplacian std)."""
    area = float(np.sum(mask_work > 0))
    area_frac = area / max(1, total_px_work)

    contours, _ = cv2.findContours(mask_work, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    circularity = 0.5
    aspect_ratio = 1.0
    if contours:
        largest = max(contours, key=cv2.contourArea)
        perim = float(cv2.arcLength(largest, True))
        if perim > 0:
            circularity = min(1.0, (4.0 * np.pi * area) / (perim * perim))
        _, _, bw, bh = cv2.boundingRect(largest)
        if min(bw, bh) > 0:
            aspect_ratio = max(bw, bh) / min(bw, bh)

    lap = cv2.Laplacian(gray_work, cv2.CV_32F)
    vals = lap[mask_work > 0]
    texture_std = float(np.std(vals)) if len(vals) > 0 else 0.0

    return {
        "area_frac": area_frac,
        "circularity": circularity,
        "aspect_ratio": aspect_ratio,
        "texture_std": texture_std,
    }


def _classify_region(
    h: float,
    s: float,
    v: float,
    feats: dict[str, float],
) -> str:
    """Map mean HSV + shape/texture features to a food label."""
    hi, si, vi = int(h), int(s), int(v)
    area_frac = feats["area_frac"]
    circ = feats["circularity"]
    ar = feats["aspect_ratio"]
    tex = feats["texture_std"]

    # 1. White / pale foods: idli vs curd vs rice
    if si < 50 and vi >= 170:
        if area_frac >= 0.08:
            return "rice"
        if circ >= 0.62 and tex < 18.0:
            return "idli" if vi >= 188 else "curd"
        return "rice" if tex >= 18.0 else "idli"

    # 2. Large or elongated golden-tan -> dosa
    if 14 <= hi <= 28 and 65 <= si <= 230 and 120 <= vi <= 255:
        if area_frac >= 0.08 or ar >= 1.55:
            return "dosa"
        # Round puffed bright golden-brown -> puri
        if circ >= 0.60 and vi >= 155 and 0.015 <= area_frac < 0.09:
            return "puri"

    # 3. Soft pale-yellow mound -> pongal
    if 18 <= hi <= 32 and 45 <= si <= 135 and 165 <= vi <= 255 and area_frac >= 0.03:
        return "pongal"

    # 4. Orange-red bowl -> sambar (before brown vada)
    if 4 <= hi <= 16 and 150 <= si <= 255 and 75 <= vi <= 215 and area_frac < 0.12 and tex < 13.0:
        return "sambar"

    # 5. Compact round medium/dark-brown -> vada
    if 10 <= hi <= 22 and 80 <= si <= 220 and 75 <= vi < 155 and circ >= 0.58 and area_frac < 0.06:
        return "vada"

    # 6. Green vegetables: distinguish fresh salad / dry poriyal vs gravy curry
    if 36 <= hi <= 85 and si >= 30:
        if vi >= 95 or si >= 90:
            return "salad"
        return "poriyal" if tex >= 12.0 else "spinach"
    for h_lo, h_hi, s_lo, s_hi, v_lo, v_hi, lbl in _HSV_RULES:
        if h_lo <= hi <= h_hi and s_lo <= si <= s_hi and v_lo <= vi <= v_hi:
            return lbl
    return "chicken_curry"


def _confidence_from_hsv_match(h: float, s: float, v: float, label: str) -> float:
    """
    Compute a deterministic confidence in [0.35, 0.95] by measuring how
    well the region's mean color matches the chosen label's prototype.

    Uses the Euclidean distance in normalized HSV space; closer = higher.
    """
    # Prototype HSV for each label (hue/180, sat/255, val/255)
    _PROTO: dict[str, tuple[float, float, float]] = {
        "rice":            (0.0,  0.03, 0.95),
        "curd":            (0.0,  0.02, 0.90),
        "salad":           (0.33, 0.70, 0.60),
        "vegetable_curry": (0.33, 0.50, 0.40),
        "dal":             (0.14, 0.60, 0.80),
        "banana":          (0.12, 0.70, 0.90),
        "orange":          (0.07, 0.80, 0.80),
        "tomato":          (0.00, 0.85, 0.75),
        "apple":           (0.01, 0.85, 0.65),
        "sambar":          (0.04, 0.70, 0.45),
        "chapati":         (0.09, 0.50, 0.70),
        "dosa":            (0.12, 0.60, 0.80),
        "idli":            (0.00, 0.03, 0.94),
        "puri":            (0.11, 0.62, 0.75),
        "pongal":          (0.14, 0.35, 0.85),
        "vada":            (0.08, 0.65, 0.52),
        "khichdi":         (0.14, 0.45, 0.78),
        "uttapam":         (0.11, 0.48, 0.75),
        "fried_rice":      (0.12, 0.40, 0.75),
        "biryani":         (0.07, 0.65, 0.35),
        "grapes":          (0.70, 0.60, 0.55),
        "cake":            (0.85, 0.50, 0.75),
        "poha":            (0.12, 0.15, 0.90),
        "bread":           (0.05, 0.20, 0.65),
        "chicken_curry":   (0.05, 0.60, 0.50),
    }
    proto = _PROTO.get(label, (0.1, 0.5, 0.5))
    hn = h / 180.0
    sn = s / 255.0
    vn = v / 255.0
    dist = float(np.sqrt((hn - proto[0]) ** 2 + (sn - proto[1]) ** 2 + (vn - proto[2]) ** 2))
    # max possible dist ≈ sqrt(3) ≈ 1.732; map to [0.35, 0.95]
    conf = 0.95 - (dist / 1.732) * 0.60
    return float(np.clip(conf, 0.35, 0.95))


class DemoDetector:
    """
    Pure OpenCV/NumPy food region detector.

    Algorithm:
      1. Optionally downscale the image to fit within 512 px.
      2. Convert to Lab; run k-means (K≤6).
      3. Per cluster: morphological clean-up, connected components.
      4. Keep regions >= 1.2% of image area; cap at 8 (largest first).
      5. Map mean HSV of each region to a food label via HSV rules.
    """

    _MAX_SIDE = 512
    _MIN_AREA_FRAC = 0.012   # 1.2 % of total image pixels
    _MAX_REGIONS = 8
    _K = 6

    def detect(self, bgr: np.ndarray, threshold: float) -> dict[str, Any]:
        """
        Run segmentation on a BGR image.

        Args:
            bgr:       OpenCV BGR image (uint8).
            threshold: Confidence threshold; regions below are flagged.

        Returns:
            Detection result dict matching DetectionResult schema.
        """
        H_full, W_full = bgr.shape[:2]

        # --- 1. Optionally downscale for speed --------------------------------
        scale = 1.0
        longest = max(H_full, W_full)
        if longest > self._MAX_SIDE:
            scale = self._MAX_SIDE / longest
            new_w = max(1, int(W_full * scale))
            new_h = max(1, int(H_full * scale))
            work = cv2.resize(bgr, (new_w, new_h), interpolation=cv2.INTER_AREA)
        else:
            work = bgr.copy()

        H_w, W_w = work.shape[:2]
        total_px_work = H_w * W_w

        # --- 2. Convert to Lab and run k-means --------------------------------
        lab = cv2.cvtColor(work, cv2.COLOR_BGR2Lab)
        pixels = lab.reshape(-1, 3).astype(np.float32)

        K = min(self._K, max(2, len(pixels) // 50))
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        try:
            _, labels_arr, _ = cv2.kmeans(
                pixels, K, None, criteria, 3, cv2.KMEANS_PP_CENTERS
            )
        except cv2.error:
            # Fallback: single whole-plate region
            return self._fallback_region(bgr, W_full, H_full, threshold)

        labels_arr = labels_arr.flatten()

        # --- 3. Build masks per cluster, clean, find components ---------------
        region_candidates: list[dict[str, Any]] = []
        min_area_work = max(1, int(total_px_work * self._MIN_AREA_FRAC))

        for k in range(K):
            cluster_mask = (labels_arr == k).reshape(H_w, W_w).astype(np.uint8) * 255

            # Morphological clean-up
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            opened = cv2.morphologyEx(cluster_mask, cv2.MORPH_OPEN, kernel, iterations=1)
            closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel, iterations=1)

            # Connected components
            n_comp, comp_labels, stats, _ = cv2.connectedComponentsWithStats(
                closed, connectivity=8
            )

            for comp_idx in range(1, n_comp):  # 0 = background
                area_work = int(stats[comp_idx, cv2.CC_STAT_AREA])
                if area_work < min_area_work:
                    continue
                comp_mask_work = (comp_labels == comp_idx).astype(np.uint8)
                region_candidates.append({
                    "_mask_work": comp_mask_work,
                    "_area_work": area_work,
                })

        # --- 4. Filter dark table background & cap at MAX_REGIONS --------------
        hsv_work = cv2.cvtColor(work, cv2.COLOR_BGR2HSV)
        border_margin_y = max(2, int(H_w * 0.04))
        border_margin_x = max(2, int(W_w * 0.04))
        border_mask = np.ones((H_w, W_w), dtype=np.uint8)
        border_mask[border_margin_y : H_w - border_margin_y, border_margin_x : W_w - border_margin_x] = 0

        filtered_candidates: list[dict[str, Any]] = []
        for cand in region_candidates:
            m = cand["_mask_work"]
            mean_hsv = cv2.mean(hsv_work, mask=m)
            h_mean, s_mean, v_mean = mean_hsv[0], mean_hsv[1], mean_hsv[2]
            border_px = int(np.sum(np.logical_and(m > 0, border_mask > 0)))
            border_frac = border_px / max(1, cand["_area_work"])
            area_frac = cand["_area_work"] / max(1, total_px_work)
            # Skip dark table/background or large banana-leaf background along outer borders
            if v_mean < 65 and border_frac > 0.22:
                continue
            if 34 <= h_mean <= 88 and area_frac > 0.28 and border_frac > 0.15:
                continue
            cand["_mean_hsv"] = mean_hsv
            filtered_candidates.append(cand)

        if filtered_candidates:
            region_candidates = filtered_candidates
        else:
            for cand in region_candidates:
                cand["_mean_hsv"] = cv2.mean(hsv_work, mask=cand["_mask_work"])

        region_candidates.sort(key=lambda r: r["_area_work"], reverse=True)
        region_candidates = region_candidates[: self._MAX_REGIONS]

        if not region_candidates:
            return self._fallback_region(bgr, W_full, H_full, threshold)

        # --- 5. Build Region dicts --------------------------------------------
        regions: list[dict[str, Any]] = []
        gray_work = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)

        for region_id, cand in enumerate(region_candidates, start=1):
            mask_work = cand["_mask_work"]

            # Mean HSV + shape/texture features in working image
            h_mean, s_mean, v_mean = cand["_mean_hsv"][:3]
            feats = _region_shape_and_texture(mask_work, gray_work, total_px_work)

            label = _classify_region(h_mean, s_mean, v_mean, feats)
            confidence = _confidence_from_hsv_match(h_mean, s_mean, v_mean, label)

            # Map mask back to full-resolution
            if scale < 1.0:
                mask_full = cv2.resize(
                    mask_work, (W_full, H_full), interpolation=cv2.INTER_NEAREST
                )
            else:
                mask_full = mask_work

            area_px = int(np.sum(mask_full > 0))
            polygon = mask_to_polygon(mask_full)
            bbox = bbox_from_mask(mask_full)

            regions.append({
                "id": region_id,
                "label": label,
                "confidence": round(confidence, 4),
                "needs_review": confidence < threshold,
                "bbox": bbox,
                "polygon": polygon,
                "area_px": area_px,
                "color": labels_mod.color_for(label),
                "alternatives": labels_mod.alternatives_for(label, confidence),
            })

        return {
            "backend": "demo",
            "model": "demo-color-segmenter",
            "threshold": threshold,
            "image_width": W_full,
            "image_height": H_full,
            "basis": "estimated",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "regions": regions,
        }

    def _fallback_region(
        self, bgr: np.ndarray, W: int, H: int, threshold: float
    ) -> dict[str, Any]:
        """Return a single whole-plate region with low confidence as fallback."""
        confidence = 0.35
        label = "chicken_curry"
        full_mask = np.ones((H, W), dtype=np.uint8)
        return {
            "backend": "demo",
            "model": "demo-color-segmenter",
            "threshold": threshold,
            "image_width": W,
            "image_height": H,
            "basis": "estimated",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "regions": [
                {
                    "id": 1,
                    "label": label,
                    "confidence": confidence,
                    "needs_review": confidence < threshold,
                    "bbox": [0, 0, W, H],
                    "polygon": mask_to_polygon(full_mask),
                    "area_px": W * H,
                    "color": labels_mod.color_for(label),
                    "alternatives": labels_mod.alternatives_for(label, confidence),
                }
            ],
        }
