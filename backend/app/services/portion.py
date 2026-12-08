"""
FoodPlate Vision - Portion Estimation & Calibration Service (Phase 3, Module 3.4)

Reads shape assumptions, densities, reference object dimensions, and plate
presets from ``app/vision/portion_config.json``.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.vision import labels as labels_mod

_CONFIG_PATH = Path(__file__).resolve().parent.parent / "vision" / "portion_config.json"

with _CONFIG_PATH.open("r", encoding="utf-8") as _f:
    PORTION_CONFIG: dict[str, Any] = json.load(_f)


def get_portion_config() -> dict[str, Any]:
    """Return the loaded portion configuration dictionary."""
    return PORTION_CONFIG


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


def _normalize_food_key(label: str) -> str:
    """Normalize display labels (e.g. 'Paneer Curry') to config keys ('paneer_curry')."""
    key = label.strip().lower().replace(" ", "_")
    return _FOOD_ALIASES.get(key, key)


def _compute_px_per_cm(
    calibration: dict[str, Any],
    image_width: int,
    image_height: int,
) -> tuple[float | None, int]:
    """
    Compute pixels-per-centimeter scale factor and calibration uncertainty (%).

    Returns:
        (px_per_cm, extra_uncertainty_pct)
    """
    mode = calibration.get("mode", "plate_diameter")

    if mode == "manual":
        return None, 0

    if mode == "reference_object":
        ref_type = calibration.get("reference_type") or "coin"
        ref_cfg = PORTION_CONFIG["reference_objects"].get(ref_type)
        if ref_cfg is None:
            raise ValueError(f"Unknown reference object type: {ref_type}")

        bbox = calibration.get("reference_bbox")
        if bbox and len(bbox) == 4:
            x1, y1, x2, y2 = bbox
            px_span = max(abs(x2 - x1), abs(y2 - y1))
        else:
            # Fallback if user selected reference object without drawing box
            px_span = max(20.0, min(image_width, image_height) * 0.15)

        if px_span <= 0:
            raise ValueError("Reference object bounding box has zero size.")

        known_cm = ref_cfg["width_mm"] / 10.0
        px_per_cm = px_span / known_cm
        return px_per_cm, int(ref_cfg.get("uncertainty_pct", 12))

    # Default: plate_diameter
    plate_cm = float(
        calibration.get("plate_diameter_cm")
        or PORTION_CONFIG["default_plate_diameter_cm"]
    )
    if plate_cm <= 0:
        raise ValueError("Plate diameter must be positive.")

    plate_px = calibration.get("plate_px_diameter")
    if plate_px is None or float(plate_px) <= 0:
        # Sensible default when plate circle is not explicitly marked
        plate_px = min(image_width, image_height) * 0.80

    px_per_cm = float(plate_px) / plate_cm
    return px_per_cm, 5


def _range_pair(value: float, uncertainty_pct: int, decimals: int = 1) -> tuple[float, float]:
    """Compute (min, max) bounds around ``value`` given ±uncertainty_pct."""
    factor = uncertainty_pct / 100.0
    lo = max(0.0, round(value * (1.0 - factor), decimals))
    hi = round(value * (1.0 + factor), decimals)
    return lo, hi


def _estimate_manual_item(
    region: dict[str, Any],
    food_cfg: dict[str, Any],
    override: dict[str, Any],
) -> dict[str, Any]:
    """Compute estimate for an item with a manual quantity override."""
    label = region.get("label", "unknown")
    display = labels_mod.display_for(label)
    qty = float(override["quantity"])
    unit = override["unit"]
    density = food_cfg.get("density_g_per_cm3")
    serving_g = food_cfg.get("serving_size_g")
    uncertainty_pct = 10

    area_cm2 = None
    volume_cm3: float | None = None
    grams: float | None = None
    servings = 1.0

    if unit == "g":
        grams = round(qty, 1)
        servings = round(qty / serving_g, 2) if serving_g else 1.0
        formula = f"{display}: manual entry {qty:g} g → ~{grams:g} g ± {uncertainty_pct}%"
    elif unit in ("ml", "cups", "katori"):
        ml_per_unit = float(PORTION_CONFIG["manual_unit_volumes_ml"][unit])
        volume_cm3 = round(qty * ml_per_unit, 1)
        if density is not None:
            grams = round(volume_cm3 * float(density), 1)
            servings = round(grams / serving_g, 2) if serving_g else round(volume_cm3 / 150.0, 2)
            formula = (
                f"{display}: manual {qty:g} {unit} ({volume_cm3:g} ml) × "
                f"density {density} g/cm³ → ~{grams:g} g ± {uncertainty_pct}%"
            )
        else:
            servings = round(volume_cm3 / 150.0, 2)
            formula = (
                f"{display}: manual {qty:g} {unit} ({volume_cm3:g} ml), "
                f"no density data → ~{servings:g} serving(s) ± {uncertainty_pct}%"
            )
    elif unit == "pieces":
        unit_wt = food_cfg.get("unit_weight_g")
        if unit_wt is not None and density is not None:
            grams = round(qty * float(unit_wt), 1)
            servings = round(grams / serving_g, 2) if serving_g else qty
            formula = (
                f"{display}: {qty:g} piece(s) × unit weight {unit_wt:g} g "
                f"→ ~{grams:g} g ± {uncertainty_pct}%"
            )
        else:
            servings = round(qty, 2)
            formula = (
                f"{display}: {qty:g} piece(s), no density/weight data "
                f"→ ~{servings:g} serving(s) ± {uncertainty_pct}%"
            )
    else:  # "serving"
        servings = round(qty, 2)
        if serving_g and density is not None:
            grams = round(qty * float(serving_g), 1)
            formula = (
                f"{display}: {qty:g} serving(s) × {serving_g:g} g/serving "
                f"→ ~{grams:g} g ± {uncertainty_pct}%"
            )
        else:
            formula = f"{display}: {qty:g} serving(s) ± {uncertainty_pct}%"

    g_min, g_max = _range_pair(grams, uncertainty_pct, 1) if grams is not None else (None, None)
    s_min, s_max = _range_pair(servings, uncertainty_pct, 2)

    return {
        "region_id": region["id"],
        "label": label,
        "shape_category": "manual",
        "area_cm2": area_cm2,
        "volume_cm3": volume_cm3,
        "density_g_per_cm3": density,
        "grams": grams,
        "grams_min": g_min,
        "grams_max": g_max,
        "servings": servings,
        "servings_min": s_min,
        "servings_max": s_max,
        "uncertainty_pct": uncertainty_pct,
        "formula": formula,
        "assumptions": {"mode": "manual", "quantity": qty, "unit": unit},
        "manual_override": override,
    }


def estimate_portions(
    regions: list[dict[str, Any]],
    calibration: dict[str, Any],
    manual_overrides: dict[int, dict[str, Any]],
    image_width: int,
    image_height: int,
) -> dict[str, Any]:
    """
    Estimate portions for all plate regions using calibration + shape config.
    """
    px_per_cm, calib_unc = _compute_px_per_cm(calibration, image_width, image_height)
    shape_cats = PORTION_CONFIG["shape_categories"]
    foods_cfg = PORTION_CONFIG["foods"]

    items: list[dict[str, Any]] = []
    total_grams_sum = 0.0
    total_grams_min_sum = 0.0
    total_grams_max_sum = 0.0
    has_any_grams = False

    for region in regions:
        rid = int(region["id"])
        label = region.get("label", "unknown")
        display = labels_mod.display_for(label)
        food_key = _normalize_food_key(label)
        food_cfg = foods_cfg.get(food_key, {})

        override = manual_overrides.get(rid)
        if override is not None:
            est = _estimate_manual_item(region, food_cfg, override)
            items.append(est)
            if est["grams"] is not None:
                has_any_grams = True
                total_grams_sum += est["grams"]
                total_grams_min_sum += est["grams_min"]
                total_grams_max_sum += est["grams_max"]
            continue

        shape = food_cfg.get("shape", "mound")
        cat_cfg = shape_cats.get(shape, shape_cats["mound"])
        base_unc = int(cat_cfg.get("uncertainty_pct", 25))
        uncertainty_pct = min(50, base_unc + (calib_unc if px_per_cm else 0))

        density: float | None = food_cfg.get("density_g_per_cm3")
        serving_g: float | None = food_cfg.get("serving_size_g")

        area_px = max(1, int(region.get("area_px") or 1))
        area_cm2: float | None = (
            round(area_px / (px_per_cm ** 2), 1) if px_per_cm is not None else None
        )

        volume_cm3: float | None = None
        grams: float | None = None
        servings = 1.0
        assumptions: dict[str, Any] = {"shape": shape}

        if px_per_cm is None or area_cm2 is None:
            # Overall calibration mode is "manual" without per-item override
            servings = 1.0
            formula = f"{display}: manual mode (no quantity entered) → ~1.0 serving ± {uncertainty_pct}%"
        elif shape == "flat":
            thickness = float(
                food_cfg.get("thickness_cm", cat_cfg["default_thickness_cm"])
            )
            volume_cm3 = round(area_cm2 * thickness, 1)
            assumptions["thickness_cm"] = thickness
            if density is not None:
                grams = round(volume_cm3 * float(density), 1)
                servings = round(grams / serving_g, 2) if serving_g else 1.0
                formula = (
                    f"{display}: area {area_cm2:g} cm² × thickness {thickness:g} cm, "
                    f"flat, density {density} g/cm³ → ~{grams:g} g ± {uncertainty_pct}%"
                )
            else:
                servings = round(max(0.25, volume_cm3 / 35.0), 2)
                formula = (
                    f"{display}: area {area_cm2:g} cm² × thickness {thickness:g} cm, "
                    f"flat, no density data → ~{servings:g} serving(s) ± {uncertainty_pct}%"
                )
        elif shape == "mound":
            height = float(food_cfg.get("height_cm", cat_cfg["default_height_cm"]))
            # Spherical cap volume: V = (pi * h / 6) * (3*r^2 + h^2), where r^2 = A / pi
            # => V = (h / 6) * (3*A + pi*h^2)
            volume_cm3 = round((height / 6.0) * (3.0 * area_cm2 + math.pi * (height ** 2)), 1)
            assumptions["height_cm"] = height
            if density is not None:
                grams = round(volume_cm3 * float(density), 1)
                servings = round(grams / serving_g, 2) if serving_g else 1.0
                formula = (
                    f"{display}: area {area_cm2:g} cm² × assumed height {height:g} cm, "
                    f"spherical cap, density {density} g/cm³ → ~{grams:g} g ± {uncertainty_pct}%"
                )
            else:
                servings = round(max(0.25, area_cm2 / 75.0), 2)
                formula = (
                    f"{display}: area {area_cm2:g} cm² × assumed height {height:g} cm, "
                    f"spherical cap, no density data → ~{servings:g} serving(s) ± {uncertainty_pct}%"
                )
        elif shape == "bowl_liquid":
            bowl_vol = float(
                food_cfg.get("bowl_volume_ml", cat_cfg["default_bowl_volume_ml"])
            )
            fill = float(food_cfg.get("fill_level", cat_cfg["default_fill_level"]))
            volume_cm3 = round(bowl_vol * fill, 1)
            assumptions["bowl_volume_ml"] = bowl_vol
            assumptions["fill_level"] = fill
            if density is not None:
                grams = round(volume_cm3 * float(density), 1)
                servings = round(grams / serving_g, 2) if serving_g else 1.0
                formula = (
                    f"{display}: bowl {bowl_vol:g} ml × {int(fill * 100)}% fill level, "
                    f"density {density} g/cm³ → ~{grams:g} g ± {uncertainty_pct}%"
                )
            else:
                servings = round(fill, 2)
                formula = (
                    f"{display}: bowl {bowl_vol:g} ml × {int(fill * 100)}% fill level, "
                    f"no density data → ~{servings:g} serving(s) ± {uncertainty_pct}%"
                )
        else:  # discrete
            unit_wt = float(
                food_cfg.get("unit_weight_g", cat_cfg["default_unit_weight_g"])
            )
            count = 1
            assumptions["count"] = count
            assumptions["unit_weight_g"] = unit_wt
            if density is not None:
                grams = round(count * unit_wt, 1)
                servings = round(grams / serving_g, 2) if serving_g else float(count)
                formula = (
                    f"{display}: {count} piece × standard unit weight {unit_wt:g} g "
                    f"→ ~{grams:g} g ± {uncertainty_pct}%"
                )
            else:
                servings = float(count)
                formula = (
                    f"{display}: {count} piece, no density data "
                    f"→ ~{servings:g} serving(s) ± {uncertainty_pct}%"
                )

        g_min, g_max = _range_pair(grams, uncertainty_pct, 1) if grams is not None else (None, None)
        s_min, s_max = _range_pair(servings, uncertainty_pct, 2)

        if grams is not None:
            has_any_grams = True
            total_grams_sum += grams
            total_grams_min_sum += g_min  # type: ignore[operator]
            total_grams_max_sum += g_max  # type: ignore[operator]

        items.append(
            {
                "region_id": rid,
                "label": label,
                "shape_category": shape,
                "area_cm2": area_cm2,
                "volume_cm3": volume_cm3,
                "density_g_per_cm3": density,
                "grams": grams,
                "grams_min": g_min,
                "grams_max": g_max,
                "servings": servings,
                "servings_min": s_min,
                "servings_max": s_max,
                "uncertainty_pct": uncertainty_pct,
                "formula": formula,
                "assumptions": assumptions,
                "manual_override": None,
            }
        )

    return {
        "calibration": calibration,
        "px_per_cm": round(px_per_cm, 2) if px_per_cm is not None else None,
        "items": items,
        "total_grams": round(total_grams_sum, 1) if has_any_grams else None,
        "total_grams_min": round(total_grams_min_sum, 1) if has_any_grams else None,
        "total_grams_max": round(total_grams_max_sum, 1) if has_any_grams else None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
