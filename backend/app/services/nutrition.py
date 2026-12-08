"""
FoodPlate Vision - Nutrition Analysis Service (Phase 3, Module 3.5)

Computes per-item and per-meal nutrient tables, macro kcal splits,
colour-coded NUTRITION LEVEL badges, and a 0-100 Plate Balance Score.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.models import FoodComposition

_NUTRITION_DB_PATH = (
    Path(__file__).resolve().parent.parent / "vision" / "nutrition_db.json"
)

with _NUTRITION_DB_PATH.open("r", encoding="utf-8") as _f:
    _FALLBACK_ENTRIES: list[dict[str, Any]] = json.load(_f)

_FALLBACK_BY_NAME: dict[str, dict[str, Any]] = {
    e["name"]: e for e in _FALLBACK_ENTRIES
}

# 19 tracked nutrients: (key, label, unit, daily_target, upper_limit_meal_share_or_None)
# Meal share = daily_target / 3.
NUTRIENT_SPECS: list[tuple[str, str, str, float, float | None]] = [
    ("energy_kcal", "Energy", "kcal", 2000.0, 900.0),
    ("protein_g", "Protein", "g", 55.0, None),
    ("carbohydrate_g", "Carbohydrate", "g", 275.0, None),
    ("total_fat_g", "Total Fat", "g", 65.0, 30.0),
    ("saturated_fat_g", "Saturated Fat", "g", 20.0, 6.7),
    ("fibre_g", "Fibre", "g", 30.0, None),
    ("total_sugar_g", "Total Sugar", "g", 50.0, 16.7),
    ("calcium_mg", "Calcium", "mg", 1000.0, None),
    ("iron_mg", "Iron", "mg", 18.0, None),
    ("magnesium_mg", "Magnesium", "mg", 400.0, None),
    ("potassium_mg", "Potassium", "mg", 3500.0, None),
    ("sodium_mg", "Sodium", "mg", 2000.0, 667.0),
    ("zinc_mg", "Zinc", "mg", 11.0, None),
    ("vitamin_a_ug", "Vitamin A", "µg", 900.0, None),
    ("vitamin_c_mg", "Vitamin C", "mg", 90.0, None),
    ("vitamin_d_ug", "Vitamin D", "µg", 15.0, None),
    ("vitamin_b12_ug", "Vitamin B12", "µg", 2.4, None),
    ("folate_ug", "Folate", "µg", 400.0, None),
    ("water_g", "Water", "g", 2500.0, None),
]

# Approximate densities (g/ml) for converting hidden ingredient tsp/tbsp/ml to grams
_HIDDEN_DENSITY: dict[str, float] = {
    "cooking_oil": 0.92,
    "olive_oil": 0.92,
    "vegetable_oil": 0.92,
    "coconut_oil": 0.92,
    "mustard_oil": 0.92,
    "sesame_oil": 0.92,
    "ghee": 0.91,
    "butter": 0.91,
    "honey": 1.42,
    "maple_syrup": 1.33,
    "milk": 1.03,
    "coconut_milk": 1.01,
    "cream": 0.99,
}

_UNIT_TO_ML = {
    "tsp": 5.0,
    "tbsp": 15.0,
    "ml": 1.0,
}


_FOOD_ALIASES: dict[str, str] = {
    "coconut_chutney": "curd",
    "chutney": "green_chutney",
    "tomato_chutney": "tomato",
    "poriyal": "vegetable_curry",
    "mixed_vegetables": "vegetable_curry",
    "vegetables": "vegetable_curry",
    "kootu": "dal",
    "avial": "vegetable_curry",
    "rasam": "sambar",
    "papad": "chapati",
    "appalam": "chapati",
    "curd_rice": "rice",
    "masala_dosa": "dosa",
    "plain_dosa": "dosa",
    "medu_vada": "vada",
    "ven_pongal": "pongal",
    "dal_khichdi": "khichdi",
}


def _normalize_key(label: str) -> str:
    key = label.strip().lower().replace(" ", "_")
    return _FOOD_ALIASES.get(key, key)


def _classify_level(
    value: float,
    meal_share: float,
    upper_limit: float | None,
) -> str:
    """Return 'low', 'adequate', 'high', or 'excess'."""
    if upper_limit is not None and value > upper_limit:
        return "excess"
    pct = (value / meal_share * 100.0) if meal_share > 0 else 0.0
    if pct < 25.0:
        return "low"
    if pct >= 100.0:
        return "high"
    return "adequate"


def _build_macro_split(protein_g: float, carb_g: float, fat_g: float) -> dict[str, float]:
    p_kcal = round(protein_g * 4.0, 1)
    c_kcal = round(carb_g * 4.0, 1)
    f_kcal = round(fat_g * 9.0, 1)
    total = p_kcal + c_kcal + f_kcal
    if total <= 0:
        return {
            "protein_pct": 0.0,
            "carb_pct": 0.0,
            "fat_pct": 0.0,
            "protein_kcal": 0.0,
            "carb_kcal": 0.0,
            "fat_kcal": 0.0,
            "total_kcal": 0.0,
        }
    p_pct = round(p_kcal / total * 100.0, 1)
    c_pct = round(c_kcal / total * 100.0, 1)
    f_pct = round(max(0.0, 100.0 - p_pct - c_pct), 1)
    return {
        "protein_pct": p_pct,
        "carb_pct": c_pct,
        "fat_pct": f_pct,
        "protein_kcal": p_kcal,
        "carb_kcal": c_kcal,
        "fat_kcal": f_kcal,
        "total_kcal": round(total, 1),
    }


def _build_nutrient_entries(
    values: dict[str, float],
    mins: dict[str, float],
    maxs: dict[str, float],
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for key, label, unit, daily_target, upper_limit in NUTRIENT_SPECS:
        meal_share = round(daily_target / 3.0, 2)
        val = round(values.get(key, 0.0), 2)
        lo = round(mins.get(key, 0.0), 2)
        hi = round(maxs.get(key, 0.0), 2)
        pct = round((val / meal_share * 100.0) if meal_share > 0 else 0.0, 1)
        level = _classify_level(val, meal_share, upper_limit)
        entries.append(
            {
                "key": key,
                "label": label,
                "unit": unit,
                "value": val,
                "min_value": lo,
                "max_value": hi,
                "meal_share_target": meal_share,
                "pct_of_meal_share": pct,
                "level": level,
            }
        )
    return entries


def _compute_plate_balance(
    item_records: list[dict[str, Any]],
    meal_totals: dict[str, float],
) -> dict[str, Any]:
    """
    Compute 0-100 Plate Balance Score with breakdown:
      - Vegetables / fruit share (0-25)
      - Protein presence (0-25)
      - Whole grains (0-15)
      - Fibre (0-15)
      - Limits on sodium, sugar, saturated fat (0-20)
    """
    total_wt = sum(
        (it["grams_used"] or 0.0) for it in item_records if it["grams_used"] is not None
    )
    veg_fruit_wt = sum(
        (it["grams_used"] or 0.0)
        for it in item_records
        if it["grams_used"] is not None and it["food_group"] in ("vegetable", "fruit")
    )
    veg_share = (veg_fruit_wt / total_wt) if total_wt > 0 else 0.0
    # Target >= 35% of meal weight from vegetables/fruits
    veg_pts = min(25, round((veg_share / 0.35) * 25))

    protein_g = meal_totals.get("protein_g", 0.0)
    # Target >= 18 g protein in a meal
    prot_pts = min(25, round((protein_g / 18.0) * 25))

    has_whole_grain = any(it["food_group"] == "whole_grain" for it in item_records)
    has_refined_grain = any(it["food_group"] == "grain" for it in item_records)
    if has_whole_grain:
        grain_pts = 15
        grain_detail = "Whole grain present (+15)"
    elif has_refined_grain:
        grain_pts = 7
        grain_detail = "Refined grain only; swap for whole grain (+7)"
    else:
        grain_pts = 0
        grain_detail = "No whole grains detected (0)"

    fibre_g = meal_totals.get("fibre_g", 0.0)
    # Target >= 10 g fibre per meal
    fibre_pts = min(15, round((fibre_g / 10.0) * 15))

    # Limits on sodium (<=667 mg), sugar (<=16.7 g), saturated fat (<=6.7 g)
    deductions = 0
    limit_notes: list[str] = []
    if meal_totals.get("sodium_mg", 0.0) > 667.0:
        deductions += 7
        limit_notes.append("high sodium")
    if meal_totals.get("total_sugar_g", 0.0) > 16.7:
        deductions += 7
        limit_notes.append("high sugar")
    if meal_totals.get("saturated_fat_g", 0.0) > 6.7:
        deductions += 6
        limit_notes.append("high saturated fat")
    limits_pts = max(0, 20 - deductions)
    limits_detail = (
        "Within sodium, sugar & sat-fat limits"
        if not limit_notes
        else f"Penalized for: {', '.join(limit_notes)}"
    )

    score = max(0, min(100, veg_pts + prot_pts + grain_pts + fibre_pts + limits_pts))

    return {
        "score": score,
        "breakdown": [
            {
                "key": "vegetables_fruit_share",
                "label": "Vegetables & fruit share",
                "points": veg_pts,
                "max_points": 25,
                "detail": f"{round(veg_share * 100)}% of meal weight (target >= 35%)",
            },
            {
                "key": "protein_presence",
                "label": "Protein presence",
                "points": prot_pts,
                "max_points": 25,
                "detail": f"{round(protein_g, 1)} g protein (target >= 18 g)",
            },
            {
                "key": "whole_grains",
                "label": "Whole grains",
                "points": grain_pts,
                "max_points": 15,
                "detail": grain_detail,
            },
            {
                "key": "fibre",
                "label": "Dietary fibre",
                "points": fibre_pts,
                "max_points": 15,
                "detail": f"{round(fibre_g, 1)} g fibre (target >= 10 g)",
            },
            {
                "key": "limits",
                "label": "Sodium, sugar & sat-fat limits",
                "points": limits_pts,
                "max_points": 20,
                "detail": limits_detail,
            },
        ],
    }


async def _lookup_food(name: str) -> dict[str, Any] | None:
    """Look up food composition in MongoDB first, falling back to nutrition_db.json."""
    key = _normalize_key(name)
    try:
        doc = await FoodComposition.find_one(FoodComposition.name == key)
        if doc is not None:
            return {
                "name": doc.name,
                "display": doc.display,
                "source": doc.source,
                "food_code": doc.food_code,
                "food_group": doc.food_group,
                "per_100g": doc.per_100g,
            }
    except Exception:
        pass
    return _FALLBACK_BY_NAME.get(key)


async def search_composition_db(query: str = "", limit: int = 25) -> list[dict[str, Any]]:
    """Search food composition entries (MongoDB if seeded, else JSON fallback)."""
    q = query.strip().lower()
    try:
        count = await FoodComposition.count()
        if count > 0:
            docs = await FoodComposition.find_all().to_list()
            pool = [
                {
                    "name": d.name,
                    "display": d.display,
                    "source": d.source,
                    "food_code": d.food_code,
                    "food_group": d.food_group,
                    "per_100g": d.per_100g,
                }
                for d in docs
            ]
        else:
            pool = _FALLBACK_ENTRIES
    except Exception:
        pool = _FALLBACK_ENTRIES

    if not q:
        return pool[:limit]
    return [
        item
        for item in pool
        if q in item["name"].lower() or q in item["display"].lower() or q in item["food_code"].lower()
    ][:limit]


async def analyze_meal_nutrition(
    regions: list[dict[str, Any]],
    portion_estimate: dict[str, Any] | None,
    hidden_ingredients: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Compute full meal + per-item nutrition analysis from regions, portion
    estimates, and hidden ingredients.
    """
    portion_by_id: dict[int, dict[str, Any]] = {}
    if portion_estimate:
        for p in portion_estimate.get("items", []):
            portion_by_id[int(p["region_id"])] = p

    item_outputs: list[dict[str, Any]] = []
    item_meta_for_score: list[dict[str, Any]] = []

    meal_vals: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}
    meal_mins: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}
    meal_maxs: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}

    total_grams_sum = 0.0
    has_any_grams = False
    conf_labels: list[str] = []

    # 1. Plate regions
    for r in regions:
        rid = int(r["id"])
        label = r.get("label", "unknown")
        p_item = portion_by_id.get(rid)
        comp = await _lookup_food(label)

        grams_used: float | None = p_item.get("grams") if p_item else None
        unc_pct = int(p_item.get("uncertainty_pct", 25)) if p_item else 30

        if grams_used is None:
            conf_label = "UNCALIBRATED"
        elif p_item and p_item.get("manual_override") is not None:
            conf_label = "CONFIRMED"
        else:
            conf_label = "ESTIMATED"

        conf_labels.append(conf_label)

        vals: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}
        mins: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}
        maxs: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}

        if grams_used is not None and comp is not None:
            has_any_grams = True
            total_grams_sum += grams_used
            scale = grams_used / 100.0
            factor_lo = max(0.0, 1.0 - unc_pct / 100.0)
            factor_hi = 1.0 + unc_pct / 100.0
            per100 = comp["per_100g"]
            for k, *_ in NUTRIENT_SPECS:
                v = float(per100.get(k, 0.0)) * scale
                vals[k] = v
                mins[k] = v * factor_lo
                maxs[k] = v * factor_hi
                meal_vals[k] += v
                meal_mins[k] += v * factor_lo
                meal_maxs[k] += v * factor_hi

        item_outputs.append(
            {
                "item_id": f"region-{rid}",
                "label": comp["display"] if comp else label,
                "kind": "plate",
                "food_code": comp["food_code"] if comp else None,
                "food_source": comp["source"] if comp else None,
                "grams_used": round(grams_used, 1) if grams_used is not None else None,
                "uncertainty_pct": unc_pct,
                "confidence_label": conf_label,
                "macro_split": _build_macro_split(
                    vals["protein_g"], vals["carbohydrate_g"], vals["total_fat_g"]
                ),
                "nutrients": _build_nutrient_entries(vals, mins, maxs),
            }
        )
        item_meta_for_score.append(
            {
                "grams_used": grams_used,
                "food_group": comp["food_group"] if comp else "mixed_dish",
            }
        )

    # 2. Hidden ingredients
    for h in hidden_ingredients:
        h_name = h.get("name", "")
        h_display = h.get("display", h_name)
        qty = float(h.get("quantity", 0.0))
        unit = h.get("unit", "tsp")
        comp = await _lookup_food(h_name)

        if unit == "g":
            grams_used = qty
        else:
            ml = qty * _UNIT_TO_ML.get(unit, 5.0)
            density = _HIDDEN_DENSITY.get(_normalize_key(h_name), 1.0)
            grams_used = ml * density

        unc_pct = 10
        conf_label = "CONFIRMED"
        conf_labels.append(conf_label)

        vals = {k: 0.0 for k, *_ in NUTRIENT_SPECS}
        mins = {k: 0.0 for k, *_ in NUTRIENT_SPECS}
        maxs = {k: 0.0 for k, *_ in NUTRIENT_SPECS}

        if comp is not None and grams_used > 0:
            has_any_grams = True
            total_grams_sum += grams_used
            scale = grams_used / 100.0
            factor_lo = 1.0 - unc_pct / 100.0
            factor_hi = 1.0 + unc_pct / 100.0
            per100 = comp["per_100g"]
            for k, *_ in NUTRIENT_SPECS:
                v = float(per100.get(k, 0.0)) * scale
                vals[k] = v
                mins[k] = v * factor_lo
                maxs[k] = v * factor_hi
                meal_vals[k] += v
                meal_mins[k] += v * factor_lo
                meal_maxs[k] += v * factor_hi

        item_outputs.append(
            {
                "item_id": f"hidden-{h.get('id', h_name)}",
                "label": f"{h_display} ({qty:g} {unit})",
                "kind": "hidden",
                "food_code": comp["food_code"] if comp else None,
                "food_source": comp["source"] if comp else None,
                "grams_used": round(grams_used, 1),
                "uncertainty_pct": unc_pct,
                "confidence_label": conf_label,
                "macro_split": _build_macro_split(
                    vals["protein_g"], vals["carbohydrate_g"], vals["total_fat_g"]
                ),
                "nutrients": _build_nutrient_entries(vals, mins, maxs),
            }
        )
        item_meta_for_score.append(
            {
                "grams_used": grams_used,
                "food_group": comp["food_group"] if comp else "condiment",
            }
        )

    # Meal-level inherited confidence label
    if not conf_labels or "UNCALIBRATED" in conf_labels:
        meal_conf = "UNCALIBRATED"
    elif all(c == "CONFIRMED" for c in conf_labels):
        meal_conf = "CONFIRMED"
    else:
        meal_conf = "ESTIMATED"

    # Protein, Carbs, Fibre availability check (Yes / Missing)
    macro_specs = [
        ("protein_g", "Protein", 8.0),
        ("carbohydrate_g", "Carbs", 15.0),
        ("fibre_g", "Fibre", 3.0),
    ]
    macro_availability: list[dict[str, Any]] = []
    missing_macros: list[str] = []
    for m_key, m_label, thresh in macro_specs:
        g_val = round(meal_vals.get(m_key, 0.0), 1)
        is_avail = g_val >= thresh
        if not is_avail:
            missing_macros.append(m_label)
        macro_availability.append(
            {
                "key": m_key,
                "label": m_label,
                "available": is_avail,
                "status": "Yes" if is_avail else "Missing",
                "grams": g_val,
                "threshold_g": thresh,
            }
        )

    return {
        "confidence_label": meal_conf,
        "total_grams": round(total_grams_sum, 1) if has_any_grams else None,
        "macro_split": _build_macro_split(
            meal_vals["protein_g"],
            meal_vals["carbohydrate_g"],
            meal_vals["total_fat_g"],
        ),
        "macro_availability": macro_availability,
        "missing_macros": missing_macros,
        "meal_nutrients": _build_nutrient_entries(meal_vals, meal_mins, meal_maxs),
        "plate_balance": _compute_plate_balance(item_meta_for_score, meal_vals),
        "items": item_outputs,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
