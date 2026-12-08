"""
FoodPlate Vision - Images Router (Beanie ODM backend)

Endpoints:
  POST   /api/images/analyze               Validate + analyse quality WITHOUT saving (precheck)
  POST   /api/images/upload                Upload + analyse an image, persist to DB
  GET    /api/images                       List all images (newest first)
  GET    /api/images/{id}                  Get single image record
  GET    /api/images/{id}/file             Stream original image bytes
  DELETE /api/images/{id}                 Delete image record + file from disk
  POST   /api/images/{id}/detect           Run food detection & segmentation
  GET    /api/images/{id}/detections       Get stored detection result
"""
from __future__ import annotations

import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from PIL import Image as PilImage
from pymongo import DESCENDING

from app.config import settings
from app.models import (
    DetectionResultModel,
    HiddenIngredientModel,
    ImageAsset,
    NutritionAnalysisResultModel,
    PortionEstimateResultModel,
    QualityReportModel,
    RegionModel,
)
from app.schemas import (
    DetectionResult,
    HealthBenefitsResponse,
    HiddenIngredient,
    ImageRecord,
    IngredientsConfirmationRequest,
    MealLogUpdateRequest,
    NutritionAnalysisResult,
    PortionEstimateRequest,
    PortionEstimateResult,
    QualityReport,
)
from app.services import daily_nutrition as daily_svc
from app.services import export as export_svc
from app.services import health_benefits as health_benefits_svc
from app.services import nutrition as nutrition_svc
from app.services import portion as portion_svc
from app.services import quality as quality_svc
from app.services import storage as storage_svc
from app.services.validation import allowed_extension, sniff_image_type
from app.vision import detector as detector_svc

router = APIRouter()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_object_id(raw_id: str) -> PydanticObjectId:
    """
    Parse a hex string as a PydanticObjectId.

    Raises:
        HTTPException 400: if the string is not a valid 24-char ObjectId.
    """
    try:
        return PydanticObjectId(raw_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image id.")


async def _get_asset_or_404(raw_id: str) -> ImageAsset:
    """Fetch an ImageAsset by its string id, or raise 404."""
    oid = _parse_object_id(raw_id)
    asset = await ImageAsset.get(oid)
    if asset is None:
        raise HTTPException(status_code=404, detail=f"Image {raw_id} not found.")
    return asset


def _asset_to_record(asset: ImageAsset) -> ImageRecord:
    """Convert an ImageAsset document to an ImageRecord response model."""
    rd = asset.to_record()
    detection_obj: DetectionResult | None = None
    if rd.get("detection") is not None:
        detection_obj = DetectionResult(**rd["detection"])
    portion_obj: PortionEstimateResult | None = None
    if rd.get("portion_estimate") is not None:
        portion_obj = PortionEstimateResult(**rd["portion_estimate"])
    nutrition_obj: NutritionAnalysisResult | None = None
    if rd.get("nutrition_analysis") is not None:
        nutrition_obj = NutritionAnalysisResult(**rd["nutrition_analysis"])
    return ImageRecord(
        id=rd["id"],
        filename=rd["filename"],
        content_type=rd["content_type"],
        url=rd["url"],
        width=rd["width"],
        height=rd["height"],
        size_bytes=rd["size_bytes"],
        created_at=rd["created_at"],
        quality=QualityReport(**rd["quality"]),
        flagged=rd["flagged"],
        acknowledged=rd["acknowledged"],
        detection=detection_obj,
        hidden_ingredients=[
            HiddenIngredient(**h) for h in rd.get("hidden_ingredients", [])
        ],
        portion_estimate=portion_obj,
        nutrition_analysis=nutrition_obj,
        meal_type=rd.get("meal_type", "lunch"),
        logged_date=rd.get("logged_date"),
    )


def _sniffed_extension(sniffed_type: str) -> str:
    """Return the canonical file extension for a sniffed MIME type."""
    _MAP = {
        "image/jpeg": "jpg",
        "image/png": "png",
        "image/webp": "webp",
    }
    return _MAP.get(sniffed_type, "jpg")


# ---------------------------------------------------------------------------
# Shared validation logic
# ---------------------------------------------------------------------------

async def _validate_and_read(file: UploadFile) -> tuple[bytes, str]:
    """
    Validate a file upload and return (image_bytes, sniffed_content_type).

    Performs, in order:
      1. Extension check (allowed_extension)
      2. Read bytes
      3. Non-empty check
      4. Size check (<=10 MB)
      5. Magic-byte check (sniff_image_type)

    Raises HTTPException 400 on any failure.
    """
    filename = file.filename or ""

    # 1. Extension
    if not allowed_extension(filename):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file extension (allowed: .jpg, .jpeg, .png, .webp).",
        )

    # 2. Read
    image_bytes: bytes = await file.read()

    # 3. Non-empty
    if len(image_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 4. Size
    if len(image_bytes) > settings.max_upload_size:
        raise HTTPException(
            status_code=400,
            detail=(
                f"File exceeds maximum allowed size of "
                f"{settings.max_upload_size // (1024 * 1024)} MB."
            ),
        )

    # 5. Magic-byte
    sniffed = sniff_image_type(image_bytes)
    if sniffed is None:
        raise HTTPException(
            status_code=400,
            detail="File is not a valid JPG/PNG/WEBP image (failed magic-byte check).",
        )

    return image_bytes, sniffed


# ---------------------------------------------------------------------------
# POST /api/images/analyze
# ---------------------------------------------------------------------------

@router.post(
    "/analyze",
    response_model=QualityReport,
    status_code=200,
    summary="Analyse image quality without saving",
    description=(
        "Accepts a multipart/form-data upload (field name 'file'). "
        "Validates extension, magic bytes, and size, then runs quality analysis. "
        "Returns a QualityReport WITHOUT persisting anything to the database."
    ),
)
async def analyze_image(file: UploadFile) -> QualityReport:
    # Validate and read bytes
    image_bytes, _sniffed_type = await _validate_and_read(file)

    # Run quality analysis
    try:
        quality_dict = quality_svc.analyse_image(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Could not process image: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Image analysis failed: {exc}")

    return QualityReport(**quality_dict)


# ---------------------------------------------------------------------------
# POST /api/images/upload
# ---------------------------------------------------------------------------

@router.post(
    "/upload",
    response_model=ImageRecord,
    status_code=200,
    summary="Upload an image",
    description=(
        "Accepts a multipart/form-data upload (field name 'file') with an optional "
        "'acknowledged' boolean form field. "
        "Validates extension, magic bytes, size, and runs quality metrics. "
        "Persists the file and a DB document, then returns the full ImageRecord."
    ),
)
async def upload_image(
    file: UploadFile,
    acknowledged: bool = Form(False),
    meal_type: Optional[Literal["breakfast", "lunch", "snacks", "dinner"]] = Form(None),
    logged_date: Optional[str] = Form(None),
) -> ImageRecord:
    # --- 1. Validate and read bytes -------------------------------------------
    image_bytes, sniffed_type = await _validate_and_read(file)

    # --- 2. Run quality analysis -----------------------------------------------
    try:
        quality_dict = quality_svc.analyse_image(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Could not process image: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Image analysis failed: {exc}")

    # --- 3. Extract image dimensions via Pillow --------------------------------
    try:
        pil_img = PilImage.open(io.BytesIO(image_bytes))
        img_width, img_height = pil_img.size
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Could not read image dimensions: {exc}"
        )

    # --- 4. Compute flagged status --------------------------------------------
    flagged: bool = quality_dict["overall"] != "pass"

    # --- 5. Save file to disk using sniffed extension -------------------------
    extension = _sniffed_extension(sniffed_type)
    stored_filename = storage_svc.save_upload(image_bytes, extension)

    # --- 6. Build Beanie document and persist ---------------------------------
    if meal_type is None:
        hr = datetime.now().hour
        meal_type = (
            "breakfast" if hr < 11 else "lunch" if hr < 16 else "snacks" if hr < 19 else "dinner"
        )
    asset = ImageAsset(
        filename=file.filename or stored_filename,
        content_type=sniffed_type,
        stored_filename=stored_filename,
        width=img_width,
        height=img_height,
        size_bytes=len(image_bytes),
        quality=QualityReportModel(**quality_dict),
        flagged=flagged,
        acknowledged=acknowledged,
        meal_type=meal_type,
        logged_date=logged_date,
    )
    await asset.insert()

    # --- 7. Return ImageRecord -------------------------------------------------
    return _asset_to_record(asset)


# ---------------------------------------------------------------------------
# GET /api/images
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=list[ImageRecord],
    summary="List all uploaded images",
    description="Returns all image records sorted newest-first.",
)
async def list_images() -> list[ImageRecord]:
    assets = await ImageAsset.find_all().sort(-ImageAsset.created_at).to_list()
    return [_asset_to_record(a) for a in assets]


# ---------------------------------------------------------------------------
# GET /api/images/{id}
# ---------------------------------------------------------------------------

@router.get(
    "/{image_id}",
    response_model=ImageRecord,
    summary="Get a single image record",
    description="Returns the full ImageRecord for the given ObjectId, or 404.",
)
async def get_image(image_id: str) -> ImageRecord:
    asset = await _get_asset_or_404(image_id)
    return _asset_to_record(asset)


# ---------------------------------------------------------------------------
# GET /api/images/{id}/file
# ---------------------------------------------------------------------------

@router.get(
    "/{image_id}/file",
    summary="Stream original image bytes",
    description="Streams the raw image file with the correct Content-Type header.",
)
async def get_image_file(image_id: str) -> FileResponse:
    asset = await _get_asset_or_404(image_id)
    file_path: Path = storage_svc.get_upload_path(asset.stored_filename)

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"File for image {image_id} is missing from storage.",
        )

    return FileResponse(
        path=str(file_path),
        media_type=asset.content_type,
        filename=asset.filename,
    )


# ---------------------------------------------------------------------------
# DELETE /api/images/{id}
# ---------------------------------------------------------------------------

@router.delete(
    "/{image_id}",
    summary="Delete an image",
    description=(
        "Removes the DB document and the file from disk. "
        "Returns {'deleted': true}."
    ),
)
async def delete_image(image_id: str) -> dict:
    asset = await _get_asset_or_404(image_id)

    # Remove from disk first (best-effort — silently ignores missing file)
    storage_svc.delete_upload(asset.stored_filename)

    # Remove Beanie document
    await asset.delete()

    return {"deleted": True}


# ---------------------------------------------------------------------------
# POST /api/images/{id}/detect
# ---------------------------------------------------------------------------

@router.post(
    "/{image_id}/detect",
    response_model=DetectionResult,
    summary="Run food detection & segmentation",
    description=(
        "Runs food region detection on the stored image. "
        "Persists the result to the DB and returns a DetectionResult. "
        "Optional 'threshold' query param overrides the global confidence threshold."
    ),
)
async def detect_image(
    image_id: str,
    threshold: Optional[float] = Query(default=None, ge=0.0, le=1.0),
) -> DetectionResult:
    asset = await _get_asset_or_404(image_id)

    # Resolve threshold
    effective_threshold = threshold if threshold is not None else settings.confidence_threshold
    backend = settings.detector_backend

    # Load image bytes from disk
    file_path: Path = storage_svc.get_upload_path(asset.stored_filename)
    if not file_path.exists():
        raise HTTPException(
            status_code=400,
            detail=f"Stored file for image {image_id} is missing from disk.",
        )

    image_bytes = file_path.read_bytes()

    # Run detection
    try:
        result_dict = detector_svc.run_detection(image_bytes, effective_threshold, backend)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Image decode failed: {exc}")
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Mask R-CNN backend unavailable: {exc}",
        )

    # Persist detection to the document
    detection_model = DetectionResultModel(**result_dict)
    asset.detection = detection_model
    await asset.save()

    return DetectionResult(**result_dict)


# ---------------------------------------------------------------------------
# GET /api/images/{id}/detections
# ---------------------------------------------------------------------------

@router.get(
    "/{image_id}/detections",
    response_model=DetectionResult,
    summary="Get stored detection result",
    description=(
        "Returns the most recent food detection result for the image. "
        "Returns 404 if the image does not exist or no detection has been run."
    ),
)
async def get_detections(image_id: str) -> DetectionResult:
    asset = await _get_asset_or_404(image_id)

    if asset.detection is None:
        raise HTTPException(
            status_code=404,
            detail=f"No detection result found for image {image_id}. "
                   "Run POST /api/images/{image_id}/detect first.",
        )

    return DetectionResult(**asset.detection.model_dump())


# ---------------------------------------------------------------------------
# PUT /api/images/{id}/ingredients
# ---------------------------------------------------------------------------

@router.put(
    "/{image_id}/ingredients",
    response_model=ImageRecord,
    summary="Save confirmed plate regions and hidden ingredients",
    description=(
        "Persists user-confirmed food regions (detected, corrected, or manually_added) "
        "and hidden/recipe ingredients with quantities and units."
    ),
)
async def confirm_ingredients(
    image_id: str,
    payload: IngredientsConfirmationRequest,
) -> ImageRecord:
    asset = await _get_asset_or_404(image_id)

    region_models = [RegionModel(**r.model_dump()) for r in payload.regions]
    if asset.detection is None:
        asset.detection = DetectionResultModel(
            backend="manual",
            model="manual",
            threshold=settings.confidence_threshold,
            image_width=asset.width,
            image_height=asset.height,
            basis="user_confirmed",
            created_at=datetime.now(timezone.utc).isoformat(),
            regions=region_models,
        )
    else:
        asset.detection.regions = region_models

    asset.hidden_ingredients = [
        HiddenIngredientModel(**h.model_dump()) for h in payload.hidden_ingredients
    ]
    await asset.save()

    return _asset_to_record(asset)


# ---------------------------------------------------------------------------
# POST /api/images/{id}/portion
# ---------------------------------------------------------------------------

@router.post(
    "/{image_id}/portion",
    response_model=PortionEstimateResult,
    summary="Estimate portion weights and servings using calibration & shape config",
    description=(
        "Computes calibrated area, volume, and density-guarded gram estimates "
        "(or servings-only when no density exists) with uncertainty ranges and "
        "human-readable formulas for every plate region."
    ),
)
async def estimate_image_portion(
    image_id: str,
    payload: PortionEstimateRequest,
) -> PortionEstimateResult:
    asset = await _get_asset_or_404(image_id)
    regions = (
        [r.model_dump() for r in asset.detection.regions]
        if asset.detection is not None
        else []
    )
    overrides = {
        int(k): v.model_dump() for k, v in payload.manual_overrides.items()
    }

    try:
        result_dict = portion_svc.estimate_portions(
            regions=regions,
            calibration=payload.calibration.model_dump(),
            manual_overrides=overrides,
            image_width=asset.width,
            image_height=asset.height,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    asset.portion_estimate = PortionEstimateResultModel(**result_dict)
    await asset.save()

    return PortionEstimateResult(**result_dict)


# ---------------------------------------------------------------------------
# POST /api/images/{id}/nutrition
# ---------------------------------------------------------------------------

@router.post(
    "/{image_id}/nutrition",
    response_model=NutritionAnalysisResult,
    summary="Run per-item and per-meal nutrition analysis",
    description=(
        "Computes 19 nutrients, macro split (% kcal), meal-share level badges, "
        "0-100 plate balance score, and inherited portion confidence/uncertainty ranges."
    ),
)
async def analyze_image_nutrition(image_id: str) -> NutritionAnalysisResult:
    asset = await _get_asset_or_404(image_id)
    regions = (
        [r.model_dump() for r in asset.detection.regions]
        if asset.detection is not None
        else []
    )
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
    portion_dict = (
        asset.portion_estimate.model_dump()
        if asset.portion_estimate is not None
        else None
    )

    result_dict = await nutrition_svc.analyze_meal_nutrition(
        regions=regions,
        portion_estimate=portion_dict,
        hidden_ingredients=hidden,
    )
    asset.nutrition_analysis = NutritionAnalysisResultModel(**result_dict)
    await asset.save()

    return NutritionAnalysisResult(**result_dict)


# ---------------------------------------------------------------------------
# GET /api/images/{id}/health-benefits
# ---------------------------------------------------------------------------

@router.get(
    "/{image_id}/health-benefits",
    response_model=HealthBenefitsResponse,
    summary="Get curated wellness notes and meal nutrient roles",
    description=(
        "Returns 2-4 curated, source-referenced general-wellness notes per "
        "recognised food and a 'Nutrients in this meal and why they matter' list."
    ),
)
async def get_image_health_benefits(image_id: str) -> HealthBenefitsResponse:
    asset = await _get_asset_or_404(image_id)
    regions = (
        [r.model_dump() for r in asset.detection.regions]
        if asset.detection is not None
        else []
    )
    hidden = [h.model_dump() for h in asset.hidden_ingredients]
    nut_dict = (
        asset.nutrition_analysis.model_dump()
        if asset.nutrition_analysis is not None
        else None
    )

    result = health_benefits_svc.get_health_benefits_for_meal(
        regions=regions,
        hidden_ingredients=hidden,
        nutrition_analysis=nut_dict,
    )
    return HealthBenefitsResponse(**result)


# ---------------------------------------------------------------------------
# PATCH /api/images/{id}/meal-log
# ---------------------------------------------------------------------------

@router.patch(
    "/{image_id}/meal-log",
    response_model=ImageRecord,
    summary="Assign meal slot (breakfast/lunch/snacks/dinner) and logged date",
)
async def update_meal_log(
    image_id: str,
    payload: MealLogUpdateRequest,
) -> ImageRecord:
    asset = await _get_asset_or_404(image_id)
    asset.meal_type = payload.meal_type
    asset.logged_date = payload.logged_date
    await asset.save()
    return _asset_to_record(asset)


# ---------------------------------------------------------------------------
# GET /api/images/{id}/export
# ---------------------------------------------------------------------------

@router.get(
    "/{image_id}/export",
    summary="Export per-meal report as CSV or PDF",
)
async def export_meal_report(
    image_id: str,
    format: Literal["csv", "pdf"] = Query(default="csv"),
) -> Response:
    asset = await _get_asset_or_404(image_id)
    record = asset.to_record()
    profile = await daily_svc.get_or_create_profile()
    _targets, _ul, ref_info = await daily_svc.resolve_daily_targets(profile)
    ref_label = ref_info["label"]

    if format == "pdf":
        pdf_bytes = export_svc.export_meal_pdf(record, ref_label)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="meal-{image_id}.pdf"'},
        )

    csv_text = export_svc.export_meal_csv(record, ref_label)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="meal-{image_id}.csv"'},
    )
