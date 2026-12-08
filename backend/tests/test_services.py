"""
Unit tests for Phase 3 core services:
  - portion.py (plate diameter, reference object, manual overrides, density guard)
  - nutrition.py (19 nutrients, macro split, level badges, plate balance score)
  - health_benefits.py (curated notes + nutrient roles)
  - evaluation.py (COCO mAP@0.5, mask IoU, confusion matrix, Bland-Altman, kcal/protein error)
  - export.py (PDF 1.4 & CSV generation)
"""
from __future__ import annotations

import pytest

from app.services import evaluation as eval_svc
from app.services import export as export_svc
from app.services import health_benefits as hb_svc
from app.services import nutrition as nut_svc
from app.services import portion as portion_svc


def test_portion_shapes_and_calibration_modes():
    regions = [
        {"id": 1, "label": "rice", "area_px": 10000},
        {"id": 2, "label": "chapati", "area_px": 8000},
        {"id": 3, "label": "dal", "area_px": 7000},
        {"id": 4, "label": "idli", "area_px": 4000},
        {"id": 5, "label": "salad", "area_px": 6000},
    ]

    # Reference object: spoon
    res = portion_svc.estimate_portions(
        regions=regions,
        calibration={
            "mode": "reference_object",
            "reference_type": "spoon",
            "reference_bbox": [10, 10, 170, 45],
        },
        manual_overrides={
            1: {"quantity": 1, "unit": "cups"},
            5: {"quantity": 1, "unit": "serving"},
        },
        image_width=600,
        image_height=400,
    )
    by_id = {it["region_id"]: it for it in res["items"]}
    assert by_id[1]["grams"] is not None
    assert by_id[5]["grams"] is None  # salad has null density -> servings only
    assert by_id[2]["shape_category"] == "flat"
    assert by_id[3]["shape_category"] == "bowl_liquid"
    assert by_id[4]["shape_category"] == "discrete"

    # Manual overall mode without overrides
    res_manual = portion_svc.estimate_portions(
        regions=[{"id": 1, "label": "rice", "area_px": 1000}],
        calibration={"mode": "manual"},
        manual_overrides={},
        image_width=600,
        image_height=400,
    )
    assert res_manual["px_per_cm"] is None
    assert res_manual["items"][0]["grams"] is None


@pytest.mark.asyncio
async def test_nutrition_levels_macro_split_and_balance_score():
    regions = [
        {"id": 1, "label": "chapati"},
        {"id": 2, "label": "dal"},
        {"id": 3, "label": "salad"},
    ]
    portion_est = {
        "items": [
            {"region_id": 1, "grams": 120.0, "uncertainty_pct": 10, "manual_override": {"quantity": 120, "unit": "g"}},
            {"region_id": 2, "grams": 150.0, "uncertainty_pct": 25, "manual_override": None},
            {"region_id": 3, "grams": None, "uncertainty_pct": 25, "manual_override": None},
        ]
    }
    hidden = [
        {"id": "h1", "name": "ghee", "display": "Ghee", "quantity": 1.0, "unit": "tsp"},
    ]

    res = await nut_svc.analyze_meal_nutrition(regions, portion_est, hidden)
    assert res["confidence_label"] == "UNCALIBRATED"  # salad has grams=None
    assert res["plate_balance"]["score"] > 0
    assert len(res["meal_nutrients"]) == 19


def test_health_benefits_without_nutrition_fallback():
    res = hb_svc.get_health_benefits_for_meal(
        regions=[{"label": "dal"}, {"label": "chapati"}],
        hidden_ingredients=[{"name": "ghee", "display": "Ghee"}],
        nutrition_analysis=None,
    )
    assert len(res["food_benefits"]) == 3
    assert len(res["nutrients_in_meal"]) >= 3


def test_evaluation_and_export_helpers():
    coco, csv_txt = eval_svc.get_sample_evaluation_inputs()
    report = eval_svc.run_full_evaluation(coco, csv_txt)
    assert report["detection"]["map_50"] == 1.0
    assert report["portion_and_nutrition"]["matched_items"] == 4

    pdf_bytes = export_svc.render_lines_pdf("Test Report", ["Line 1", "Line 2 " * 20])
    assert pdf_bytes.startswith(b"%PDF-1.4")


def test_indian_traditional_food_shape_and_color_classification():
    from app.vision.demo import _classify_region

    # Elongated golden-tan -> dosa
    assert _classify_region(20, 150, 200, {"area_frac": 0.14, "circularity": 0.45, "aspect_ratio": 1.9, "texture_std": 15.0}) == "dosa"
    # Compact smooth white circle -> idli
    assert _classify_region(0, 10, 230, {"area_frac": 0.04, "circularity": 0.85, "aspect_ratio": 1.05, "texture_std": 6.0}) == "idli"
    # Round puffed golden-brown -> puri
    assert _classify_region(19, 140, 190, {"area_frac": 0.04, "circularity": 0.82, "aspect_ratio": 1.1, "texture_std": 10.0}) == "puri"
    # Pale yellow soft mound -> pongal
    assert _classify_region(24, 90, 210, {"area_frac": 0.06, "circularity": 0.55, "aspect_ratio": 1.2, "texture_std": 20.0}) == "pongal"
    # Compact brown circle -> vada
    assert _classify_region(15, 140, 130, {"area_frac": 0.03, "circularity": 0.80, "aspect_ratio": 1.05, "texture_std": 16.0}) == "vada"
    # Orange-red bowl -> sambar
    assert _classify_region(10, 190, 150, {"area_frac": 0.05, "circularity": 0.88, "aspect_ratio": 1.05, "texture_std": 8.0}) == "sambar"


def test_gemini_vision_response_parsing():
    from app.vision.gemini_detector import _extract_json_array, parse_gemini_regions

    raw = '```json\n[{"label": "dosa", "confidence": 0.94, "box_2d": [200, 100, 800, 750]}]\n```'
    items = _extract_json_array(raw)
    assert len(items) == 1
    regions = parse_gemini_regions(items, image_width=800, image_height=600, threshold=0.6)
    assert len(regions) == 1
    assert regions[0]["label"] == "dosa"
    assert regions[0]["bbox"] == [80, 120, 600, 480]
    assert len(regions[0]["polygon"]) == 8
    assert regions[0]["needs_review"] is False


@pytest.mark.asyncio
async def test_full_meal_rice_sambar_vegetables_macro_availability():
    # Full meal: rice + sambar + poriyal (vegetables) + coconut_chutney
    regions = [
        {"id": 1, "label": "rice", "area_px": 25000},
        {"id": 2, "label": "sambar", "area_px": 12000},
        {"id": 3, "label": "poriyal", "area_px": 14000},
        {"id": 4, "label": "coconut_chutney", "area_px": 6000},
    ]
    portion = portion_svc.estimate_portions(
        regions=regions,
        calibration={"mode": "plate_diameter", "plate_diameter_cm": 26.0},
        manual_overrides={},
        image_width=600,
        image_height=400,
    )
    assert all(it["grams"] is not None for it in portion["items"])

    nut = await nut_svc.analyze_meal_nutrition(regions, portion, [])
    avail = {m["label"]: m for m in nut["macro_availability"]}
    assert avail["Protein"]["status"] == "Yes"
    assert avail["Carbs"]["status"] == "Yes"
    assert avail["Fibre"]["status"] == "Yes"
    assert nut["missing_macros"] == []

    # Rice-only meal -> Carbs: Yes, Protein & Fibre: Missing
    rice_only_portion = portion_svc.estimate_portions(
        regions=[{"id": 1, "label": "rice", "area_px": 15000}],
        calibration={"mode": "plate_diameter", "plate_diameter_cm": 26.0},
        manual_overrides={1: {"quantity": 150, "unit": "g"}},
        image_width=600,
        image_height=400,
    )
    rice_nut = await nut_svc.analyze_meal_nutrition([{"id": 1, "label": "rice"}], rice_only_portion, [])
    assert set(rice_nut["missing_macros"]) == {"Protein", "Fibre"}
