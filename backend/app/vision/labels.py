"""
FoodPlate Vision - Food Label Utilities

Loads food_classes.json once and exposes helpers for the vision pipeline.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Load class definitions once at module level
# ---------------------------------------------------------------------------

_JSON_PATH = Path(__file__).parent / "food_classes.json"
_INGREDIENTS_PATH = Path(__file__).parent / "ingredients_db.json"

with _JSON_PATH.open("r", encoding="utf-8") as _f:
    _CLASSES: list[dict[str, str]] = json.load(_f)

with _INGREDIENTS_PATH.open("r", encoding="utf-8") as _f:
    _HIDDEN_INGREDIENTS: list[dict[str, str]] = json.load(_f)

_NAME_TO_DISPLAY: dict[str, str] = {c["name"]: c["display"] for c in _CLASSES}
_NAME_TO_COLOR: dict[str, str] = {c["name"]: c["color"] for c in _CLASSES}

for _item in _HIDDEN_INGREDIENTS:
    _NAME_TO_DISPLAY.setdefault(_item["name"], _item["display"])
    _NAME_TO_COLOR.setdefault(_item["name"], _item["color"])

# Public set of all valid detection class names (40 visual classes)
CLASS_NAMES: set[str] = {c["name"] for c in _CLASSES}

_ALL_FOOD_DB: list[dict[str, str]] = [
    {
        "name": c["name"],
        "display": c["display"],
        "color": c["color"],
        "category": "plate",
        "default_unit": "g",
    }
    for c in _CLASSES
] + [
    {
        "name": item["name"],
        "display": item["display"],
        "color": item["color"],
        "category": item.get("category", "hidden"),
        "default_unit": item.get("default_unit", "tsp"),
    }
    for item in _HIDDEN_INGREDIENTS
]


def get_classes() -> list[dict[str, str]]:
    """Return a list of all food class dicts (name, display, color)."""
    return list(_CLASSES)


def search_food_database(
    query: str = "",
    kind: str = "all",
    limit: int = 20,
) -> list[dict[str, str]]:
    """
    Search the combined food database (40 plate foods + hidden/recipe ingredients).

    Args:
        query: Case-insensitive search string. Empty returns top items.
        kind:  'all', 'plate', or 'hidden'.
        limit: Max results to return.
    """
    pool = _ALL_FOOD_DB
    if kind in ("plate", "hidden"):
        pool = [item for item in pool if item["category"] == kind]

    q = query.strip().lower()
    if not q:
        return pool[:limit]

    q_underscore = q.replace(" ", "_")
    exact: list[dict[str, str]] = []
    prefix: list[dict[str, str]] = []
    substring: list[dict[str, str]] = []

    for item in pool:
        name_l = item["name"].lower()
        disp_l = item["display"].lower()
        if name_l == q_underscore or disp_l == q:
            exact.append(item)
        elif name_l.startswith(q_underscore) or disp_l.startswith(q):
            prefix.append(item)
        elif q_underscore in name_l or q in disp_l:
            substring.append(item)

    return (exact + prefix + substring)[:limit]


def display_for(name: str) -> str:
    """Return the human-readable display label for a class name."""
    return _NAME_TO_DISPLAY.get(name, name)


def color_for(name: str) -> str:
    """Return the hex color string for a class name, fallback '#888888'."""
    return _NAME_TO_COLOR.get(name, "#888888")


# ---------------------------------------------------------------------------
# Similar groups — used to generate plausible alternatives
# ---------------------------------------------------------------------------

SIMILAR_GROUPS: dict[str, list[str]] = {
    "white_grains": ["rice", "idli", "curd", "poha", "upma", "pongal", "khichdi"],
    "breads": ["chapati", "naan", "paratha", "dosa", "puri", "uttapam", "bread"],
    "curries": [
        "dal", "sambar", "chicken_curry", "paneer_curry", "vegetable_curry",
        "chole", "rajma", "fish_curry", "mutton_curry",
    ],
    "fruits": ["banana", "apple", "orange", "grapes", "mango"],
    "fried": ["samosa", "pakora", "vada", "puri", "french_fries"],
    "mains": ["biryani", "fried_rice", "pasta", "noodles", "pizza", "burger", "sandwich"],
    "sweets": ["cake", "donut", "ice_cream"],
    "misc": ["egg", "salad", "tomato"],
}

# Build reverse map: class_name -> group name
_CLASS_TO_GROUP: dict[str, str] = {}
for _grp, _members in SIMILAR_GROUPS.items():
    for _member in _members:
        _CLASS_TO_GROUP[_member] = _grp


def alternatives_for(name: str, score: float) -> list[dict[str, Any]]:
    """
    Return up to 3 alternatives: the class itself plus up to 2 same-group
    siblings with slightly lower confidence values.

    Args:
        name:  The detected class name.
        score: The confidence score (0.0 – 1.0).

    Returns:
        List of dicts with keys "label" and "confidence".
    """
    result: list[dict[str, Any]] = [{"label": name, "confidence": round(float(score), 4)}]

    group_name = _CLASS_TO_GROUP.get(name)
    if group_name is None:
        return result

    siblings = [m for m in SIMILAR_GROUPS[group_name] if m != name]
    # Assign deterministically decreasing confidences
    step = 0.07
    for i, sibling in enumerate(siblings[:2]):
        alt_conf = max(0.05, round(float(score) - step * (i + 1), 4))
        result.append({"label": sibling, "confidence": alt_conf})

    return result


# ---------------------------------------------------------------------------
# COCO → Food class mapping (for Mask R-CNN COCO detections)
# ---------------------------------------------------------------------------

COCO_TO_FOOD: dict[str, str] = {
    "banana": "banana",
    "apple": "apple",
    "orange": "orange",
    "pizza": "pizza",
    "sandwich": "sandwich",
    "donut": "donut",
    "cake": "cake",
    "carrot": "salad",
    "broccoli": "vegetable_curry",
    "hot dog": "sandwich",
}
