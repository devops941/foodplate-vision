"""
FoodPlate Vision - Vision Base Helpers

Shared utilities used by all detector backends:
  - mask_to_polygon: extract largest contour from a binary mask
  - bbox_from_mask: compute bounding box from a binary mask
  - Region: type alias dict (not a Pydantic model — kept as plain dict for speed)
"""
from __future__ import annotations

from typing import Any

import cv2
import numpy as np


def mask_to_polygon(mask: np.ndarray) -> list[list[int]]:
    """
    Convert a binary mask to a polygon (list of [x, y] int pairs).

    Uses the largest external contour, simplified with approxPolyDP
    (epsilon = 1% of perimeter).

    Args:
        mask: 2-D uint8 array where non-zero pixels are the foreground.

    Returns:
        List of [x, y] points, or [] if no contour is found.
    """
    # Ensure uint8
    mask_u8 = (mask > 0).astype(np.uint8) * 255

    contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []

    # Pick the largest contour by area
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) == 0:
        return []

    perimeter = cv2.arcLength(largest, closed=True)
    epsilon = 0.01 * perimeter
    approx = cv2.approxPolyDP(largest, epsilon, closed=True)

    # approx shape is (N, 1, 2) — squeeze to (N, 2) and convert to list
    return [[int(pt[0][0]), int(pt[0][1])] for pt in approx]


def bbox_from_mask(mask: np.ndarray) -> list[int]:
    """
    Compute axis-aligned bounding box from a binary mask.

    Args:
        mask: 2-D array where non-zero pixels are the foreground.

    Returns:
        [x1, y1, x2, y2] ints (top-left, bottom-right), or [0,0,0,0] if empty.
    """
    rows = np.any(mask > 0, axis=1)
    cols = np.any(mask > 0, axis=0)
    if not rows.any():
        return [0, 0, 0, 0]

    y1, y2 = int(np.argmax(rows)), int(len(rows) - 1 - np.argmax(rows[::-1]))
    x1, x2 = int(np.argmax(cols)), int(len(cols) - 1 - np.argmax(cols[::-1]))
    return [x1, y1, x2, y2]


# ---------------------------------------------------------------------------
# Region type documentation (plain dict, not Pydantic for performance)
# ---------------------------------------------------------------------------
# Keys:
#   id          : int — 1-based index
#   label       : str — food class name
#   confidence  : float
#   needs_review: bool
#   bbox        : list[int]  [x1,y1,x2,y2]
#   polygon     : list[list[int]]  [[x,y], ...]
#   area_px     : int
#   color       : str  "#RRGGBB"
#   alternatives: list[dict]  [{"label":..,"confidence":..}, ...]

Region = dict[str, Any]
