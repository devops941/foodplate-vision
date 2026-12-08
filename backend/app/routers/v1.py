"""
FoodPlate Vision - Versioned API v1 Router (/api/v1)

Implements the complete v1 REST contract:
  POST /images/upload · POST /images/{id}/quality · POST /images/{id}/analyze
  GET/PUT /meals/{id}/items · POST /meals/{id}/hidden-ingredients
  POST /meals/{id}/calibrate · POST /meals/{id}/portions
  GET /meals/{id}/nutrition · GET /meals/{id}/benefits
  GET /daily/{date}/table · GET /daily/{date}/gaps · GET /weekly?end=date
  GET/PUT /profile · GET /foods/search?q= · GET /meals (filters)
  POST /evaluation/runs · GET /evaluation/runs/{id}
  GET /reports/meal/{id}.pdf · /reports/daily/{date}.pdf · .csv
"""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Body, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.config import settings
from app.models import (
    CalibrationConfigModel,
    EvaluationRun,
    HiddenIngredientModel,
    ImageAsset,
    NutritionAnalysisResultModel,
    PortionEstimateResultModel,
    QualityReportModel,
)
from app.routers.images import (
    _asset_to_record,
    _get_asset_or_404,
    confirm_ingredients,
    detect_image,
    upload_image,
)
from app.schemas import (
    CalibrationConfig,
    DetectionResult,
    FoodSearchItem,
    FoodSearchResponse,
    HealthBenefitsResponse,
    HiddenIngredient,
    ImageRecord,
    IngredientsConfirmationRequest,
    NutritionAnalysisResult,
    PortionEstimateRequest,
    PortionEstimateResult,
    QualityReport,
    UserProfileSchema,
    WeeklyNutritionResponse,
)
from app.services import daily_nutrition as daily_svc
from app.services import evaluation as eval_svc
from app.services import export as export_svc
from app.services import health_benefits as health_benefits_svc
from app.services import nutrition as nutrition_svc
from app.services import portion as portion_svc
from app.services import quality as quality_svc
from app.services import storage as storage_svc
from app.vision import labels as labels_mod

router = APIRouter()


# ---------------------------------------------------------------------------
# Images: upload, quality, analyze
# ---------------------------------------------------------------------------

@router.post("/images/upload", response_model=ImageRecord, tags=["v1-images"])
async def v1_upload_image(
    file: UploadFile,
    acknowledged: bool = Form(False),
    meal_type: Optional[Literal["breakfast", "lunch", "snacks", "dinner"]] = Form(None),
    logged_date: Optional[str] = Form(None),
) -> ImageRecord:
    return await upload_image(
        file=file,
        acknowledged=acknowledged,
        meal_type=meal_type,
        logged_date=logged_date,
    )


@router.post("/images/{image_id}/quality", response_model=QualityReport, tags=["v1-images"])
async def v1_image_quality(image_id: str) -> QualityReport:
    asset = await _get_asset_or_404(image_id)
    file_path: Path = storage_svc.get_upload_path(asset.stored_filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Stored image file not found.")
    quality_dict = quality_svc.analyse_image(file_path.read_bytes())
    asset.quality = QualityReportModel(**quality_dict)
    asset.flagged = quality_dict["overall"] != "pass"
    await asset.save()
    return QualityReport(**quality_dict)


@router.post("/images/{image_id}/analyze", response_model=DetectionResult, tags=["v1-images"])
async def v1_analyze_image(
    image_id: str,
    threshold: Optional[float] = Query(default=None, ge=0.0, le=1.0),
) -> DetectionResult:
    return await detect_image(image_id=image_id, threshold=threshold)


# ---------------------------------------------------------------------------
# Meals: list (with filters), items, hidden ingredients, calibrate, portions
# ---------------------------------------------------------------------------

@router.get("/meals", response_model=list[ImageRecord], tags=["v1-meals"])
async def v1_list_meals(
    date_str: Optional[str] = Query(default=None, alias="date"),
    meal_type: Optional[Literal["breakfast", "lunch", "snacks", "dinner"]] = Query(default=None),
    has_uncalibrated: Optional[bool] = Query(default=None),
) -> list[ImageRecord]:
    assets = await ImageAsset.find_all().sort(-ImageAsset.created_at).to_list()
    results: list[ImageRecord] = []
    for a in assets:
        rec = _asset_to_record(a)
        eff_date = rec.logged_date or rec.created_at[:10]
        if date_str is not None and eff_date != date_str:
            continue
        if meal_type is not None and rec.meal_type != meal_type:
            continue
        if has_uncalibrated is not None:
            is_uncal = (
                rec.nutrition_analysis is not None
                and rec.nutrition_analysis.confidence_label == "UNCALIBRATED"
            )
            if is_uncal != has_uncalibrated:
                continue
        results.append(rec)
    return results


@router.get("/meals/{meal_id}/items", tags=["v1-meals"])
async def v1_get_meal_items(meal_id: str) -> dict[str, Any]:
    asset = await _get_asset_or_404(meal_id)
    rec = _asset_to_record(asset)
    return {
        "meal_id": rec.id,
        "regions": rec.detection.regions if rec.detection else [],
        "hidden_ingredients": rec.hidden_ingredients,
    }


@router.put("/meals/{meal_id}/items", response_model=ImageRecord, tags=["v1-meals"])
async def v1_put_meal_items(
    meal_id: str,
    payload: IngredientsConfirmationRequest,
) -> ImageRecord:
    return await confirm_ingredients(image_id=meal_id, payload=payload)


@router.post("/meals/{meal_id}/hidden-ingredients", response_model=ImageRecord, tags=["v1-meals"])
async def v1_add_hidden_ingredient(
    meal_id: str,
    item: HiddenIngredient,
) -> ImageRecord:
    asset = await _get_asset_or_404(meal_id)
    asset.hidden_ingredients.append(HiddenIngredientModel(**item.model_dump()))
    await asset.save()
    return _asset_to_record(asset)


@router.post("/meals/{meal_id}/calibrate", response_model=CalibrationConfig, tags=["v1-meals"])
async def v1_calibrate_meal(
    meal_id: str,
    calibration: CalibrationConfig,
) -> CalibrationConfig:
    asset = await _get_asset_or_404(meal_id)
    if asset.portion_estimate is None:
        asset.portion_estimate = PortionEstimateResultModel(
            calibration=CalibrationConfigModel(**calibration.model_dump()),
            px_per_cm=None,
            items=[],
            total_grams=None,
            total_grams_min=None,
            total_grams_max=None,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
    else:
        asset.portion_estimate.calibration = CalibrationConfigModel(**calibration.model_dump())
    await asset.save()
    return calibration


@router.post("/meals/{meal_id}/portions", response_model=PortionEstimateResult, tags=["v1-meals"])
async def v1_estimate_meal_portions(
    meal_id: str,
    payload: Optional[PortionEstimateRequest] = Body(default=None),
) -> PortionEstimateResult:
    asset = await _get_asset_or_404(meal_id)
    regions = [r.model_dump() for r in asset.detection.regions] if asset.detection else []

    if payload is not None:
        cal_dict = payload.calibration.model_dump()
        overrides = {int(k): v.model_dump() for k, v in payload.manual_overrides.items()}
    elif asset.portion_estimate is not None:
        cal_dict = asset.portion_estimate.calibration.model_dump()
        overrides = {}
    else:
        cal_dict = CalibrationConfig().model_dump()
        overrides = {}

    result_dict = portion_svc.estimate_portions(
        regions=regions,
        calibration=cal_dict,
        manual_overrides=overrides,
        image_width=asset.width,
        image_height=asset.height,
    )
    asset.portion_estimate = PortionEstimateResultModel(**result_dict)
    await asset.save()
    return PortionEstimateResult(**result_dict)


@router.get("/meals/{meal_id}/nutrition", response_model=NutritionAnalysisResult, tags=["v1-meals"])
async def v1_get_meal_nutrition(meal_id: str) -> NutritionAnalysisResult:
    asset = await _get_asset_or_404(meal_id)
    regions = [r.model_dump() for r in asset.detection.regions] if asset.detection else []
    hidden = [h.model_dump() for h in asset.hidden_ingredients]
    existing_ids = (
        {it.region_id: it.label for it in asset.portion_estimate.items}
        if asset.portion_estimate is not None
        else {}
    )
    current_ids = {int(r["id"]): r.get("label", "") for r in regions}
    if regions and existing_ids != current_ids:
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
    portion_dict = asset.portion_estimate.model_dump() if asset.portion_estimate else None

    result_dict = await nutrition_svc.analyze_meal_nutrition(
        regions=regions,
        portion_estimate=portion_dict,
        hidden_ingredients=hidden,
    )
    asset.nutrition_analysis = NutritionAnalysisResultModel(**result_dict)
    await asset.save()
    return NutritionAnalysisResult(**result_dict)


@router.get("/meals/{meal_id}/benefits", response_model=HealthBenefitsResponse, tags=["v1-meals"])
async def v1_get_meal_benefits(meal_id: str) -> HealthBenefitsResponse:
    asset = await _get_asset_or_404(meal_id)
    regions = [r.model_dump() for r in asset.detection.regions] if asset.detection else []
    hidden = [h.model_dump() for h in asset.hidden_ingredients]
    nut_dict = asset.nutrition_analysis.model_dump() if asset.nutrition_analysis else None
    result = health_benefits_svc.get_health_benefits_for_meal(
        regions=regions,
        hidden_ingredients=hidden,
        nutrition_analysis=nut_dict,
    )
    return HealthBenefitsResponse(**result)


# ---------------------------------------------------------------------------
# Daily, Gaps, Weekly, Profile, Foods Search
# ---------------------------------------------------------------------------

@router.get("/daily/{date_str}/table", tags=["v1-daily"])
async def v1_daily_table(date_str: str) -> dict[str, Any]:
    return await daily_svc.compute_daily_nutrition(date_str)


@router.get("/daily/{date_str}/gaps", tags=["v1-daily"])
async def v1_daily_gaps(date_str: str) -> dict[str, Any]:
    daily = await daily_svc.compute_daily_nutrition(date_str)
    return {
        "date": daily["date"],
        "reference_used": daily["reference_used"],
        "whats_missing": daily["whats_missing"],
        "excess_items": daily["excess_items"],
        "food_group_checklist": daily["food_group_checklist"],
    }


@router.get("/weekly", response_model=WeeklyNutritionResponse, tags=["v1-daily"])
async def v1_weekly(
    end: str = Query(default_factory=lambda: date.today().isoformat()),
) -> WeeklyNutritionResponse:
    result = await daily_svc.compute_weekly_nutrition(end)
    return WeeklyNutritionResponse(**result)


@router.get("/profile", response_model=UserProfileSchema, tags=["v1-profile"])
async def v1_get_profile() -> UserProfileSchema:
    prof = await daily_svc.get_or_create_profile()
    return UserProfileSchema(
        age_group=prof.age_group,
        sex=prof.sex,
        activity_level=prof.activity_level,
        diet_type=prof.diet_type,
        dietary_preferences=prof.dietary_preferences,
        reference_standard=prof.reference_standard,
    )


@router.put("/profile", response_model=UserProfileSchema, tags=["v1-profile"])
async def v1_put_profile(payload: UserProfileSchema) -> UserProfileSchema:
    prof = await daily_svc.get_or_create_profile()
    prof.age_group = payload.age_group
    prof.sex = payload.sex
    prof.activity_level = payload.activity_level
    prof.diet_type = payload.diet_type
    prof.dietary_preferences = payload.dietary_preferences
    prof.reference_standard = payload.reference_standard
    await prof.save()
    return payload


@router.get("/foods/search", response_model=FoodSearchResponse, tags=["v1-foods"])
async def v1_search_foods(
    q: str = Query(default="", max_length=100),
    kind: Literal["all", "plate", "hidden"] = Query(default="all"),
    limit: int = Query(default=20, ge=1, le=50),
) -> FoodSearchResponse:
    matches = labels_mod.search_food_database(query=q, kind=kind, limit=limit)
    return FoodSearchResponse(items=[FoodSearchItem(**m) for m in matches])


# ---------------------------------------------------------------------------
# Evaluation Runs
# ---------------------------------------------------------------------------

@router.post("/evaluation/runs", tags=["v1-evaluation"])
async def v1_create_evaluation_run(
    coco_file: UploadFile = File(...),
    weighed_csv: Optional[UploadFile] = File(default=None),
    predictions_file: Optional[UploadFile] = File(default=None),
) -> dict[str, Any]:
    try:
        coco_gt = json.loads((await coco_file.read()).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid COCO JSON: {exc}")

    preds = None
    if predictions_file is not None:
        preds = json.loads((await predictions_file.read()).decode("utf-8"))
    weighed_text = (await weighed_csv.read()).decode("utf-8") if weighed_csv else None

    report = eval_svc.run_full_evaluation(
        coco_gt=coco_gt,
        weighed_csv_text=weighed_text,
        predictions=preds,
    )
    doc = EvaluationRun(
        created_at=report["created_at"],
        detection=report["detection"],
        portion_and_nutrition=report["portion_and_nutrition"],
    )
    await doc.insert()
    return {"id": str(doc.id), **report}


@router.get("/evaluation/runs/{run_id}", tags=["v1-evaluation"])
async def v1_get_evaluation_run(run_id: str) -> dict[str, Any]:
    try:
        oid = PydanticObjectId(run_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid evaluation run id.")
    doc = await EvaluationRun.get(oid)
    if doc is None:
        raise HTTPException(status_code=404, detail=f"Evaluation run {run_id} not found.")
    return {
        "id": str(doc.id),
        "created_at": doc.created_at,
        "detection": doc.detection,
        "portion_and_nutrition": doc.portion_and_nutrition,
    }


# ---------------------------------------------------------------------------
# Reports (.pdf / .csv)
# ---------------------------------------------------------------------------

@router.get("/reports/meal/{meal_id}.pdf", tags=["v1-reports"])
async def v1_report_meal_pdf(meal_id: str) -> Response:
    asset = await _get_asset_or_404(meal_id)
    profile = await daily_svc.get_or_create_profile()
    _t, _ul, ref_info = await daily_svc.resolve_daily_targets(profile)
    pdf_bytes = export_svc.export_meal_pdf(asset.to_record(), ref_info["label"])
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="meal-{meal_id}.pdf"'},
    )


@router.get("/reports/meal/{meal_id}.csv", tags=["v1-reports"])
async def v1_report_meal_csv(meal_id: str) -> Response:
    asset = await _get_asset_or_404(meal_id)
    profile = await daily_svc.get_or_create_profile()
    _t, _ul, ref_info = await daily_svc.resolve_daily_targets(profile)
    csv_text = export_svc.export_meal_csv(asset.to_record(), ref_info["label"])
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="meal-{meal_id}.csv"'},
    )


@router.get("/reports/daily/{date_str}.pdf", tags=["v1-reports"])
async def v1_report_daily_pdf(date_str: str) -> Response:
    daily = await daily_svc.compute_daily_nutrition(date_str)
    return Response(
        content=export_svc.export_daily_pdf(daily),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="daily-{date_str}.pdf"'},
    )


@router.get("/reports/daily/{date_str}.csv", tags=["v1-reports"])
async def v1_report_daily_csv(date_str: str) -> Response:
    daily = await daily_svc.compute_daily_nutrition(date_str)
    return Response(
        content=export_svc.export_daily_csv(daily),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="daily-{date_str}.csv"'},
    )
