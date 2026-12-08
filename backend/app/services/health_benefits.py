"""
FoodPlate Vision - Health Benefits Service (Phase 3, Module 3.6)

Reads curated, source-referenced general-wellness notes and nutrient roles
from ``app/vision/health_benefits.json``.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.vision import labels as labels_mod

_BENEFITS_PATH = (
    Path(__file__).resolve().parent.parent / "vision" / "health_benefits.json"
)

with _BENEFITS_PATH.open("r", encoding="utf-8") as _f:
    _DATA: dict[str, Any] = json.load(_f)

_NUTRIENT_ROLES: list[dict[str, str]] = _DATA["nutrient_roles"]
_ROLE_BY_KEY: dict[str, dict[str, str]] = {r["key"]: r for r in _NUTRIENT_ROLES}
_FOOD_BENEFITS: dict[str, dict[str, Any]] = _DATA["foods"]


def _normalize_key(label: str) -> str:
    return label.strip().lower().replace(" ", "_")


def get_health_benefits_for_meal(
    regions: list[dict[str, Any]],
    hidden_ingredients: list[dict[str, Any]],
    nutrition_analysis: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    Build curated per-food benefit notes and the 'Nutrients in this meal and why
    they matter' list using general-wellness language only.
    """
    seen_foods: set[str] = set()
    food_benefits: list[dict[str, Any]] = []
    present_nutrient_keys: set[str] = set()

    # Collect unique recognised foods from plate regions and hidden ingredients
    candidates: list[tuple[str, str]] = []
    for r in regions:
        lbl = r.get("label", "")
        if lbl:
            candidates.append((_normalize_key(lbl), labels_mod.display_for(lbl)))
    for h in hidden_ingredients:
        name = h.get("name", "")
        disp = h.get("display", name)
        if name:
            candidates.append((_normalize_key(name), disp))

    for key, display in candidates:
        if key in seen_foods:
            continue
        seen_foods.add(key)

        entry = _FOOD_BENEFITS.get(key)
        if entry is not None:
            notes = entry["notes"]
            for n in notes:
                for nk in n.get("nutrients", []):
                    present_nutrient_keys.add(nk)
            food_benefits.append(
                {
                    "food_name": key,
                    "display": entry.get("display", display),
                    "notes": notes,
                }
            )

    # Build "Nutrients in this meal and why they matter"
    nutrients_in_meal: list[dict[str, Any]] = []
    if nutrition_analysis is not None:
        meal_nut_by_key = {
            n["key"]: n for n in nutrition_analysis.get("meal_nutrients", [])
        }
        for role_spec in _NUTRIENT_ROLES:
            k = role_spec["key"]
            n_entry = meal_nut_by_key.get(k)
            if n_entry is not None and n_entry.get("value", 0.0) > 0:
                nutrients_in_meal.append(
                    {
                        "key": k,
                        "label": role_spec["label"],
                        "value": n_entry["value"],
                        "unit": n_entry["unit"],
                        "role": role_spec["role"],
                    }
                )
    else:
        for role_spec in _NUTRIENT_ROLES:
            k = role_spec["key"]
            if k in present_nutrient_keys:
                nutrients_in_meal.append(
                    {
                        "key": k,
                        "label": role_spec["label"],
                        "value": None,
                        "unit": None,
                        "role": role_spec["role"],
                    }
                )

    return {
        "food_benefits": food_benefits,
        "nutrients_in_meal": nutrients_in_meal,
        "disclaimer": (
            "General wellness information only. Not intended to diagnose, treat, "
            "cure, or prevent any disease."
        ),
    }
