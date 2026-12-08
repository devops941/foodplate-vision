"""
FoodPlate Vision - Daily & Weekly Nutrition Gap Analysis Service (Module 3.7)

Computes:
  - Daily nutrition table combining Breakfast / Lunch / Snacks / Dinner
  - Status badges: Deficient (<50%), Low (50-79%), Adequate (80-120%),
    High (>120%), Excess (> upper limit)
  - Data Basis (% confirmed vs % estimated)
  - WHAT'S MISSING panel with diet-matched food suggestions from the DB
  - EXCESS items with swap suggestions
  - Daily food group checklist
  - 7-day Weekly View with heatmap and recurring gaps (low on 4+ of 7 days)
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from app.models import (
    FoodComposition,
    ImageAsset,
    NutritionAnalysisResultModel,
    PortionEstimateResultModel,
    RdaReferenceTable,
    UserProfile,
)
from app.services import nutrition as nutrition_svc
from app.services import portion as portion_svc
from app.services.nutrition import NUTRIENT_SPECS

_RDA_DB_PATH = (
    Path(__file__).resolve().parent.parent / "vision" / "rda_reference_tables.json"
)
_NUTRITION_DB_PATH = (
    Path(__file__).resolve().parent.parent / "vision" / "nutrition_db.json"
)

# Metadata for WHAT'S MISSING gap guidance (plain, non-diagnostic language)
_GAP_GUIDANCE: dict[str, dict[str, str]] = {
    "energy_kcal": {
        "why": "Fuels daily physical activity, brain function, and organ upkeep.",
        "signs": "feeling sluggish, low stamina, or difficulty concentrating",
        "tip": "Add a balanced serving of whole grains, pulses, or healthy fats.",
    },
    "protein_g": {
        "why": "Supports muscle maintenance, tissue repair, enzymes, and fullness.",
        "signs": "feeling hungry soon after meals, slow recovery, or muscle fatigue",
        "tip": "Include dal, paneer, curd, eggs, tofu, or nuts at each meal.",
    },
    "carbohydrate_g": {
        "why": "Primary energy source for muscles and the brain.",
        "signs": "mid-day tiredness or light-headedness during activity",
        "tip": "Choose whole grains like chapati, brown rice, poha, or millets.",
    },
    "total_fat_g": {
        "why": "Provides concentrated energy and helps absorb vitamins A and D.",
        "signs": "dry skin or feeling unsatisfied after low-fat meals",
        "tip": "Use modest amounts of cooking oil, ghee, nuts, or seeds.",
    },
    "fibre_g": {
        "why": "Supports smooth digestion, gut regularity, and steady fullness.",
        "signs": "irregular bowel habits or feeling hungry quickly after eating",
        "tip": "Add vegetables, whole fruits with peel, dal, or whole-wheat chapati.",
    },
    "calcium_mg": {
        "why": "Builds and maintains strong bones, teeth, and normal muscle contraction.",
        "signs": "muscle cramps or brittle nails over long periods of low intake",
        "tip": "Pair curd, milk, paneer, ragi, or sesame/green leafy vegetables daily.",
    },
    "iron_mg": {
        "why": "Carries oxygen in red blood cells and supports everyday energy.",
        "signs": "feeling unusually tired, low stamina, or pale skin",
        "tip": "Pair plant iron foods (rajma, spinach, poha) with vitamin C (lemon, orange).",
    },
    "magnesium_mg": {
        "why": "Supports muscle relaxation, nerve signalling, and energy production.",
        "signs": "occasional muscle twitches, tiredness, or restless sleep",
        "tip": "Include whole grains, spinach, almonds, pumpkin seeds, or dal.",
    },
    "potassium_mg": {
        "why": "Helps regulate fluid balance, blood pressure, and muscle function.",
        "signs": "muscle weakness or fatigue after warm weather or exercise",
        "tip": "Add banana, potato, coconut water, spinach, or tomatoes.",
    },
    "zinc_mg": {
        "why": "Supports immune function, skin repair, and normal taste.",
        "signs": "slow minor skin healing or reduced appetite",
        "tip": "Include chickpeas (chole), pumpkin seeds, cashews, dairy, or eggs.",
    },
    "vitamin_a_ug": {
        "why": "Supports normal vision, skin barrier health, and immunity.",
        "signs": "dry eyes or dry skin when intake is low over time",
        "tip": "Add carrots, spinach, mango, papaya, or a small amount of dairy/ghee.",
    },
    "vitamin_c_mg": {
        "why": "Supports immunity, collagen formation, and plant-iron absorption.",
        "signs": "easy bruising or dry, rough skin",
        "tip": "Add fresh guava, orange, bell pepper, tomato, or lemon juice on meals.",
    },
    "vitamin_d_ug": {
        "why": "Aids calcium absorption for bone strength and immune balance.",
        "signs": "general muscle aches or low energy",
        "tip": "Combine fortified milk/curd, eggs, or fish with safe morning sunlight.",
    },
    "vitamin_b12_ug": {
        "why": "Essential for red blood cell formation and nerve function.",
        "signs": "tiredness or tingling in hands/feet over prolonged low intake",
        "tip": "Include curd, milk, paneer, eggs, or fish (or fortified foods for vegans).",
    },
    "folate_ug": {
        "why": "Supports cell renewal and healthy red blood cell production.",
        "signs": "fatigue or low energy",
        "tip": "Add moong/masoor dal, spinach, okra, or rajma.",
    },
    "water_g": {
        "why": "Keeps the body hydrated and supports nutrient transport.",
        "signs": "thirst, dry mouth, dark urine, or mild afternoon headache",
        "tip": "Include water-rich fruits, buttermilk (chaas), soups, and plain water.",
    },
}

_EXCESS_SWAPS: dict[str, str] = {
    "sodium_mg": "Swap pickles, papad, and extra table salt for lemon juice, herbs, and roasted cumin.",
    "total_sugar_g": "Swap sweetened beverages or desserts for whole fresh fruit like guava, apple, or papaya.",
    "saturated_fat_g": "Swap heavy cream, butter, or deep-fried snacks for olive/mustard oil, curd, or roasted options.",
    "total_fat_g": "Reduce added frying oil/mayonnaise and prefer steamed, grilled, or lightly sautéed dishes.",
    "energy_kcal": "Balance calorie-dense items with high-fibre vegetables and salads to stay full on fewer calories.",
}

_ANIMAL_MEAT_FISH = {
    "chicken_curry", "fish_curry", "mutton_curry", "chicken_breast",
    "salmon", "tuna", "prawns", "rohu_fish", "burger",
}
_EGG_ITEMS = {"egg"}
_DAIRY_ITEMS = {
    "curd", "paneer", "paneer_curry", "palak_paneer", "milk", "skim_milk",
    "yogurt", "cheese", "mozzarella", "buttermilk", "lassi", "raita",
    "ghee", "butter", "cream", "ice_cream", "kheer", "rasgulla", "gulab_jamun",
}
_NUT_SEED_ITEMS = {
    "almonds", "walnuts", "peanuts", "pistachio", "chia_seeds",
    "flax_seeds", "pumpkin_seeds", "cashew_paste",
}
_PULSE_ITEMS = {
    "dal", "sambar", "rajma", "chole", "moong_dal", "masoor_dal",
    "urad_dal", "toor_dal", "chana_dal", "soybean", "tofu", "kadhi", "khichdi",
}

_MICRO_RADAR_KEYS = [
    "calcium_mg",
    "iron_mg",
    "magnesium_mg",
    "potassium_mg",
    "zinc_mg",
    "vitamin_a_ug",
    "vitamin_c_mg",
    "vitamin_d_ug",
    "vitamin_b12_ug",
    "folate_ug",
]


async def ensure_rda_tables_seeded() -> None:
    """Seed RDA reference tables into MongoDB if the collection is empty."""
    if await RdaReferenceTable.count() == 0:
        with _RDA_DB_PATH.open("r", encoding="utf-8") as f:
            tables = json.load(f)
        for tbl in tables:
            await RdaReferenceTable(**tbl).insert()


async def get_or_create_profile() -> UserProfile:
    """Fetch the default user profile or create one with ICMR-NIN 2020 defaults."""
    prof = await UserProfile.find_one(UserProfile.profile_key == "default")
    if prof is None:
        prof = UserProfile(profile_key="default")
        await prof.insert()
    return prof


async def resolve_daily_targets(
    profile: UserProfile,
) -> tuple[dict[str, float], dict[str, float], dict[str, str]]:
    """
    Load the user's selected RDA reference table from MongoDB and return
    (targets, upper_limits, reference_info).
    """
    await ensure_rda_tables_seeded()
    tbl = await RdaReferenceTable.find_one(
        RdaReferenceTable.code == profile.reference_standard
    )
    if tbl is None:
        tbl = await RdaReferenceTable.find_one(RdaReferenceTable.code == "ICMR_NIN_2020")
    assert tbl is not None

    profile_key = f"{profile.sex}_adult_{profile.activity_level}"
    targets = tbl.profiles.get(profile_key) or tbl.profiles.get("default") or next(
        iter(tbl.profiles.values())
    )
    # Slight age-group adjustment for teen/senior
    adjusted = dict(targets)
    if profile.age_group == "teen":
        adjusted["calcium_mg"] = max(adjusted.get("calcium_mg", 1000), 1300)
    elif profile.age_group == "senior":
        adjusted["vitamin_d_ug"] = max(adjusted.get("vitamin_d_ug", 15), 20)
        adjusted["energy_kcal"] = round(adjusted.get("energy_kcal", 2000) * 0.9)

    ref_info = {
        "code": tbl.code,
        "label": tbl.label,
        "profile_key": profile_key if profile_key in tbl.profiles else "default",
    }
    return adjusted, dict(tbl.upper_limits), ref_info


def _classify_daily_status(
    total: float,
    target: float,
    upper_limit: float | None,
) -> str:
    """
    Status = Deficient (<50%), Low (50–79%), Adequate (80–120%), High (>120%),
    Excess (above upper limit).
    """
    if upper_limit is not None and total > upper_limit:
        return "excess"
    pct = (total / target * 100.0) if target > 0 else 0.0
    if pct < 50.0:
        return "deficient"
    if pct < 80.0:
        return "low"
    if pct <= 120.0:
        return "adequate"
    return "high"


def _matches_diet(food_name: str, diet_type: str) -> bool:
    if diet_type == "non_veg":
        return True
    if food_name in _ANIMAL_MEAT_FISH:
        return False
    if diet_type == "eggetarian":
        return True
    if food_name in _EGG_ITEMS:
        return False
    if diet_type == "vegan" and food_name in _DAIRY_ITEMS:
        return False
    return True


async def _load_food_pool() -> list[dict[str, Any]]:
    try:
        if await FoodComposition.count() > 0:
            docs = await FoodComposition.find_all().to_list()
            return [
                {
                    "name": d.name,
                    "display": d.display,
                    "food_group": d.food_group,
                    "per_100g": d.per_100g,
                }
                for d in docs
            ]
    except Exception:
        pass
    with _NUTRITION_DB_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def _suggest_foods_for_gap(
    nutrient_key: str,
    nutrient_label: str,
    nutrient_unit: str,
    gap_amount: float,
    diet_type: str,
    food_pool: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return 3–5 diet-compatible food suggestions with serving amounts to fill the gap."""
    candidates: list[tuple[float, dict[str, Any]]] = []
    for food in food_pool:
        if not _matches_diet(food["name"], diet_type):
            continue
        if food.get("food_group") in ("condiment", "sweet"):
            continue
        per100 = float(food["per_100g"].get(nutrient_key, 0.0))
        if per100 <= 0:
            continue
        candidates.append((per100, food))

    candidates.sort(key=lambda x: x[0], reverse=True)
    suggestions: list[dict[str, Any]] = []
    for per100, food in candidates[:4]:
        # Typical serving 100-150 g (or 30 g for nuts/seeds)
        serving_g = 30.0 if food["name"] in _NUT_SEED_ITEMS else 150.0
        if food["food_group"] == "fat_oil":
            serving_g = 15.0
        amt_in_serving = round(per100 * (serving_g / 100.0), 1)
        if amt_in_serving <= 0:
            continue
        unit_label = (
            "1 tbsp (15 g)"
            if serving_g == 15.0
            else "1 handful (30 g)"
            if serving_g == 30.0
            else "1 serving (150 g)"
        )
        suggestions.append(
            {
                "food_name": food["name"],
                "display": food["display"],
                "serving_label": unit_label,
                "nutrient_amount": amt_in_serving,
                "unit": nutrient_unit,
                "summary": f"{unit_label} {food['display']} ≈ {amt_in_serving} {nutrient_unit} {nutrient_label.lower()}",
            }
        )
    return suggestions


def _asset_date(asset: ImageAsset) -> str:
    return asset.logged_date or asset.created_at.date().isoformat()


async def compute_daily_nutrition(target_date: str) -> dict[str, Any]:
    """Build the full Daily Table, Visuals, What's Missing, Excess, and Checklist for target_date."""
    profile = await get_or_create_profile()
    targets, upper_limits, ref_info = await resolve_daily_targets(profile)
    food_pool = await _load_food_pool()
    food_group_by_name = {f["name"]: f.get("food_group", "") for f in food_pool}

    all_assets = await ImageAsset.find_all().to_list()
    day_assets = [a for a in all_assets if _asset_date(a) == target_date]

    meals_data: dict[str, dict[str, float]] = {
        m: {k: 0.0 for k, *_ in NUTRIENT_SPECS}
        for m in ("breakfast", "lunch", "snacks", "dinner")
    }
    confirmed_totals: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}
    all_totals: dict[str, float] = {k: 0.0 for k, *_ in NUTRIENT_SPECS}

    has_uncalibrated_meals = False
    logged_meals_count = 0

    # Food group checklist flags
    checklist_flags = {
        "vegetables": False,
        "fruits": False,
        "whole_grains": False,
        "pulses_legumes": False,
        "dairy_alternatives": False,
        "nuts_seeds": False,
        "water_intake": False,
    }

    for asset in day_assets:
        meal_slot = asset.meal_type if asset.meal_type in meals_data else "lunch"
        regions = (
            [r.model_dump() for r in asset.detection.regions]
            if asset.detection is not None
            else []
        )
        hidden = [h.model_dump() for h in asset.hidden_ingredients]

        # Auto-compute / re-sync portion & nutrition if meal has items but nutrition is missing or stale
        if regions or hidden:
            existing_ids = (
                {it.region_id: it.label for it in asset.portion_estimate.items}
                if asset.portion_estimate is not None
                else {}
            )
            current_ids = {int(r["id"]): r.get("label", "") for r in regions}
            needs_portion_sync = bool(regions) and existing_ids != current_ids

            if needs_portion_sync:
                cal_dict = (
                    asset.portion_estimate.calibration.model_dump()
                    if asset.portion_estimate is not None
                    else {"mode": "plate_diameter", "plate_diameter_cm": 26.0}
                )
                overrides = (
                    {
                        it.region_id: it.manual_override.model_dump()
                        for it in asset.portion_estimate.items
                        if it.manual_override is not None
                    }
                    if asset.portion_estimate is not None
                    else {}
                )
                synced_portion = portion_svc.estimate_portions(
                    regions=regions,
                    calibration=cal_dict,
                    manual_overrides=overrides,
                    image_width=asset.width,
                    image_height=asset.height,
                )
                asset.portion_estimate = PortionEstimateResultModel(**synced_portion)

            expected_item_count = len(regions) + len(hidden)
            if (
                asset.nutrition_analysis is None
                or needs_portion_sync
                or len(asset.nutrition_analysis.items) != expected_item_count
            ):
                portion_dict = (
                    asset.portion_estimate.model_dump()
                    if asset.portion_estimate is not None
                    else None
                )
                nut_dict = await nutrition_svc.analyze_meal_nutrition(
                    regions=regions,
                    portion_estimate=portion_dict,
                    hidden_ingredients=hidden,
                )
                asset.nutrition_analysis = NutritionAnalysisResultModel(**nut_dict)
                await asset.save()

        nut = asset.nutrition_analysis
        if nut is not None:
            logged_meals_count += 1
            if nut.confidence_label == "UNCALIBRATED":
                has_uncalibrated_meals = True

            for item in nut.items:
                is_conf = item.confidence_label == "CONFIRMED"
                for ne in item.nutrients:
                    val = float(ne.value)
                    meals_data[meal_slot][ne.key] += val
                    all_totals[ne.key] += val
                    if is_conf:
                        confirmed_totals[ne.key] += val

        # Check food groups from confirmed/detected regions + hidden ingredients
        region_names = (
            [r.label.strip().lower().replace(" ", "_") for r in asset.detection.regions]
            if asset.detection is not None
            else []
        )
        hidden_names = [h.name.strip().lower().replace(" ", "_") for h in asset.hidden_ingredients]
        for fname in region_names + hidden_names:
            fg = food_group_by_name.get(fname, "")
            if fg == "vegetable":
                checklist_flags["vegetables"] = True
            if fg == "fruit":
                checklist_flags["fruits"] = True
            if fg == "whole_grain":
                checklist_flags["whole_grains"] = True
            if fname in _PULSE_ITEMS:
                checklist_flags["pulses_legumes"] = True
            if fname in _DAIRY_ITEMS or fname in ("tofu", "soybean"):
                checklist_flags["dairy_alternatives"] = True
            if fname in _NUT_SEED_ITEMS:
                checklist_flags["nuts_seeds"] = True

    if all_totals.get("water_g", 0.0) >= 350.0:
        checklist_flags["water_intake"] = True

    # Build Daily Table rows
    rows: list[dict[str, Any]] = []
    whats_missing: list[dict[str, Any]] = []
    excess_items: list[dict[str, Any]] = []

    for key, label, unit, _default_daily, _default_ul in NUTRIENT_SPECS:
        target = float(targets.get(key, _default_daily))
        ul = upper_limits.get(key)
        total = round(all_totals[key], 2)
        pct = round((total / target * 100.0) if target > 0 else 0.0, 1)
        status = _classify_daily_status(total, target, ul)

        conf_val = confirmed_totals[key]
        conf_pct = round((conf_val / total * 100.0) if total > 0 else 0.0, 1)
        est_pct = round(max(0.0, 100.0 - conf_pct) if total > 0 else 0.0, 1)

        rows.append(
            {
                "key": key,
                "label": label,
                "unit": unit,
                "breakfast": round(meals_data["breakfast"][key], 1),
                "lunch": round(meals_data["lunch"][key], 1),
                "snacks": round(meals_data["snacks"][key], 1),
                "dinner": round(meals_data["dinner"][key], 1),
                "total_today": total,
                "daily_target": round(target, 1),
                "upper_limit": round(ul, 1) if ul is not None else None,
                "pct_of_target": pct,
                "status": status,
                "confirmed_pct": conf_pct,
                "estimated_pct": est_pct,
            }
        )

        # WHAT'S MISSING (<80% of target) — skip upper-limit-only items like sodium/sugar/sat_fat
        if pct < 80.0 and key not in ("sodium_mg", "total_sugar_g", "saturated_fat_g"):
            gap = round(max(0.0, target - total), 1)
            guidance = _GAP_GUIDANCE.get(
                key,
                {
                    "why": f"Supports general daily {label.lower()} needs.",
                    "signs": "mild fatigue or suboptimal daily energy",
                    "tip": f"Include varied whole foods rich in {label.lower()}.",
                },
            )
            whats_missing.append(
                {
                    "key": key,
                    "label": label,
                    "unit": unit,
                    "total_today": total,
                    "daily_target": round(target, 1),
                    "gap_amount": gap,
                    "pct_of_target": pct,
                    "gap_text": f"{label}: {total:g} {unit} of {target:g} {unit} → {gap:g} {unit} short",
                    "why_it_matters": guidance["why"],
                    "low_intake_signs": guidance["signs"],
                    "tip": guidance["tip"],
                    "suggestions": _suggest_foods_for_gap(
                        key, label, unit, gap, profile.diet_type, food_pool
                    ),
                }
            )

        if status == "excess" and ul is not None:
            excess_items.append(
                {
                    "key": key,
                    "label": label,
                    "unit": unit,
                    "total_today": total,
                    "upper_limit": round(ul, 1),
                    "over_by": round(total - ul, 1),
                    "swap_suggestion": _EXCESS_SWAPS.get(
                        key,
                        f"Moderate portion sizes of foods high in {label.lower()}.",
                    ),
                }
            )

    # Rank WHAT'S MISSING by largest relative gap (lowest % of target first)
    whats_missing.sort(key=lambda x: x["pct_of_target"])

    row_by_key = {r["key"]: r for r in rows}
    kcal_row = row_by_key["energy_kcal"]
    calorie_summary = {
        "total_kcal": kcal_row["total_today"],
        "target_kcal": kcal_row["daily_target"],
        "pct_of_target": kcal_row["pct_of_target"],
        "breakfast_kcal": kcal_row["breakfast"],
        "lunch_kcal": kcal_row["lunch"],
        "snacks_kcal": kcal_row["snacks"],
        "dinner_kcal": kcal_row["dinner"],
    }

    micro_radar = [
        {
            "key": k,
            "label": row_by_key[k]["label"],
            "pct_of_target": min(150.0, row_by_key[k]["pct_of_target"]),
        }
        for k in _MICRO_RADAR_KEYS
        if k in row_by_key
    ]

    food_group_checklist = [
        {"key": "vegetables", "label": "Vegetables", "present": checklist_flags["vegetables"]},
        {"key": "fruits", "label": "Fruits", "present": checklist_flags["fruits"]},
        {"key": "whole_grains", "label": "Whole grains", "present": checklist_flags["whole_grains"]},
        {"key": "pulses_legumes", "label": "Pulses / legumes", "present": checklist_flags["pulses_legumes"]},
        {"key": "dairy_alternatives", "label": "Dairy / alternatives", "present": checklist_flags["dairy_alternatives"]},
        {"key": "nuts_seeds", "label": "Nuts / seeds", "present": checklist_flags["nuts_seeds"]},
        {"key": "water_intake", "label": "Water / hydration", "present": checklist_flags["water_intake"]},
    ]

    return {
        "date": target_date,
        "logged_meals_count": logged_meals_count,
        "has_uncalibrated_meals": has_uncalibrated_meals,
        "reference_used": ref_info,
        "diet_type": profile.diet_type,
        "rows": rows,
        "calorie_summary": calorie_summary,
        "micro_radar": micro_radar,
        "whats_missing": whats_missing,
        "excess_items": excess_items,
        "food_group_checklist": food_group_checklist,
    }


async def compute_weekly_nutrition(end_date_str: str) -> dict[str, Any]:
    """
    Build 7-day weekly view ending on `end_date_str`.
    Only includes days with enough data (>= 100 kcal or >= 1 analysed meal).
    Marks days with uncalibrated meals, and flags recurring gaps (<80% on 4+ days).
    """
    end_d = date.fromisoformat(end_date_str)
    days_list: list[dict[str, Any]] = []
    low_day_counts: dict[str, int] = {k: 0 for k, *_ in NUTRIENT_SPECS}
    label_by_key = {k: lbl for k, lbl, *_ in NUTRIENT_SPECS}

    included_days = 0
    for offset in range(6, -1, -1):
        d_str = (end_d - timedelta(days=offset)).isoformat()
        daily = await compute_daily_nutrition(d_str)
        total_kcal = daily["calorie_summary"]["total_kcal"]
        enough_data = daily["logged_meals_count"] > 0 and total_kcal >= 100.0

        pcts = {r["key"]: r["pct_of_target"] for r in daily["rows"]}
        if enough_data:
            included_days += 1
            for k, pct in pcts.items():
                if pct < 80.0 and k not in ("sodium_mg", "total_sugar_g", "saturated_fat_g"):
                    low_day_counts[k] += 1

        days_list.append(
            {
                "date": d_str,
                "enough_data": enough_data,
                "logged_meals_count": daily["logged_meals_count"],
                "has_uncalibrated_meals": daily["has_uncalibrated_meals"],
                "total_kcal": total_kcal,
                "pct_by_nutrient": pcts if enough_data else {},
            }
        )

    recurring_gaps = [
        {
            "key": k,
            "label": label_by_key[k],
            "low_days": cnt,
            "included_days": included_days,
        }
        for k, cnt in low_day_counts.items()
        if cnt >= 4
    ]
    recurring_gaps.sort(key=lambda x: x["low_days"], reverse=True)

    return {
        "end_date": end_date_str,
        "included_days": included_days,
        "days": days_list,
        "recurring_gaps": recurring_gaps,
    }
