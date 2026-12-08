"""
FoodPlate Vision - Gemini Vision Detector

Uses Google's Gemini generateContent REST API (via httpx) to detect and
localize food items on a plate/banana leaf with bounding boxes and labels
mapped to FoodPlate Vision's food classes.
"""
from __future__ import annotations

import base64
import json
import re
from datetime import datetime, timezone
from typing import Any

import httpx

from app.services.validation import sniff_image_type
from app.vision import labels as labels_mod


def _extract_json_array(text: str) -> list[dict[str, Any]]:
    """Extract a JSON array from model text output (handling markdown code fences)."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    data = json.loads(cleaned)
    if isinstance(data, dict) and "items" in data:
        data = data["items"]
    if not isinstance(data, list):
        raise ValueError("Gemini response is not a JSON list.")
    return data


def _box_to_octagon(x1: int, y1: int, x2: int, y2: int) -> list[list[int]]:
    """Build a smooth 8-point octagonal polygon inside [x1, y1, x2, y2]."""
    w = max(1, x2 - x1)
    h = max(1, y2 - y1)
    dx = int(round(w * 0.22))
    dy = int(round(h * 0.22))
    return [
        [x1 + dx, y1],
        [x2 - dx, y1],
        [x2, y1 + dy],
        [x2, y2 - dy],
        [x2 - dx, y2],
        [x1 + dx, y2],
        [x1, y2 - dy],
        [x1, y1 + dy],
    ]


def parse_gemini_regions(
    raw_items: list[dict[str, Any]],
    image_width: int,
    image_height: int,
    threshold: float,
) -> list[dict[str, Any]]:
    """Convert Gemini normalized [ymin, xmin, ymax, xmax] (0-1000) items to Region dicts."""
    regions: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_items, start=1):
        raw_label = str(item.get("label", "unknown")).strip().lower().replace(" ", "_")
        conf = float(item.get("confidence", 0.85))
        conf = max(0.05, min(0.99, conf))

        box = item.get("box_2d") or item.get("bbox") or [200, 200, 800, 800]
        if len(box) != 4:
            box = [200, 200, 800, 800]
        ymin, xmin, ymax, xmax = [float(v) for v in box]

        x1 = max(0, min(image_width - 1, int(round((xmin / 1000.0) * image_width))))
        y1 = max(0, min(image_height - 1, int(round((ymin / 1000.0) * image_height))))
        x2 = max(x1 + 4, min(image_width, int(round((xmax / 1000.0) * image_width))))
        y2 = max(y1 + 4, min(image_height, int(round((ymax / 1000.0) * image_height))))

        polygon = _box_to_octagon(x1, y1, x2, y2)
        area_px = max(1, int((x2 - x1) * (y2 - y1) * 0.85))

        alts_raw = item.get("alternatives")
        if isinstance(alts_raw, list) and alts_raw:
            alts = [
                {
                    "label": str(a.get("label", raw_label)),
                    "confidence": round(float(a.get("confidence", 0.5)), 4),
                }
                for a in alts_raw[:3]
            ]
        else:
            alts = labels_mod.alternatives_for(raw_label, conf)

        regions.append(
            {
                "id": idx,
                "label": raw_label,
                "confidence": round(conf, 4),
                "needs_review": conf < threshold,
                "bbox": [x1, y1, x2, y2],
                "polygon": polygon,
                "area_px": area_px,
                "color": labels_mod.color_for(raw_label),
                "alternatives": alts,
                "source": "detected",
            }
        )
    return regions


class GeminiVisionDetector:
    """Food detector powered by Gemini Vision generateContent API."""

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.model = model

    def detect(
        self,
        image_bytes: bytes,
        image_width: int,
        image_height: int,
        threshold: float,
    ) -> dict[str, Any]:
        class_names = sorted(labels_mod.CLASS_NAMES)
        prompt = (
            "You are a food plate segmentation and recognition assistant. "
            "Identify every distinct food item or dish on the plate or banana leaf. "
            "Do NOT label the plate, banana leaf, steel bowls/katoris, spoons, or table background. "
            "For green vegetables, distinguish dry stir-fries/greens (use 'poriyal', 'spinach', "
            "'okra', 'cabbage', 'french_beans', 'broccoli', 'salad') instead of defaulting to 'vegetable_curry'. "
            f"Prefer these canonical class names when applicable: {', '.join(class_names)}. "
            "Return ONLY a JSON array of objects, each with:\n"
            '  "label": string (snake_case food name),\n'
            '  "confidence": number between 0.0 and 1.0,\n'
            '  "box_2d": [ymin, xmin, ymax, xmax] integers normalized to 0..1000.\n'
        )

        b64 = base64.b64encode(image_bytes).decode("ascii")
        mime_type = sniff_image_type(image_bytes) or "image/jpeg"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": mime_type, "data": b64}},
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        }

        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            body = resp.json()

        parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "[]"
        for part in parts:
            if not part.get("thought") and "text" in part:
                text = part["text"]
                break
        raw_items = _extract_json_array(text)
        regions = parse_gemini_regions(raw_items, image_width, image_height, threshold)

        return {
            "backend": "gemini",
            "model": self.model,
            "threshold": threshold,
            "image_width": image_width,
            "image_height": image_height,
            "basis": "estimated",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "regions": regions,
        }
