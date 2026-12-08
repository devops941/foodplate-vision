"""
FoodPlate Vision - Beanie ODM Document Models

Defines the ``ImageAsset`` Beanie Document (stored in the "images" collection)
together with its embedded Pydantic sub-models for quality and detection data.

No SQLAlchemy, no Alembic — MongoDB is the only persistence layer.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from beanie import Document
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Embedded quality sub-models
# ---------------------------------------------------------------------------

class QualityMetricModel(BaseModel):
    """Mirrors schemas.QualityMetric — stored embedded inside QualityReportModel."""

    key: str
    label: str
    value: str
    raw: float
    score: int
    status: Literal["pass", "warn", "fail"]
    basis: Literal["measured"] = "measured"
    fix: str = ""
    detail: str


class QualityReportModel(BaseModel):
    """Mirrors schemas.QualityReport — stored embedded inside ImageAsset."""

    overall: Literal["pass", "warn", "fail"]
    score: int
    basis: Literal["measured"] = "measured"
    summary: str
    metrics: list[QualityMetricModel]
    messages: list[str]


# ---------------------------------------------------------------------------
# Embedded detection sub-models  (Phase 3, Module 3.2)
# ---------------------------------------------------------------------------

class AlternativeModel(BaseModel):
    """Mirrors schemas.Alternative — stored embedded inside RegionModel."""

    label: str
    confidence: float


class RegionModel(BaseModel):
    """Mirrors schemas.Region — stored embedded inside DetectionResultModel."""

    id: int
    label: str
    confidence: float
    needs_review: bool
    bbox: list[int]
    polygon: list[list[int]]
    area_px: int
    color: str
    alternatives: list[AlternativeModel] = Field(default_factory=list)
    source: Literal["detected", "corrected", "manually_added"] = "detected"


class HiddenIngredientModel(BaseModel):
    """Mirrors schemas.HiddenIngredient — stored embedded inside ImageAsset."""

    id: str
    name: str
    display: str
    quantity: float
    unit: Literal["tsp", "tbsp", "g", "ml"]
    source: Literal["detected", "corrected", "manually_added"] = "manually_added"


# ---------------------------------------------------------------------------
# Embedded portion estimation sub-models  (Phase 3, Module 3.4)
# ---------------------------------------------------------------------------

class CalibrationConfigModel(BaseModel):
    """Calibration settings used to convert pixels to physical dimensions."""

    mode: Literal["plate_diameter", "reference_object", "manual"] = "plate_diameter"
    plate_diameter_cm: float = 26.0
    plate_px_diameter: float | None = None
    reference_type: Literal["coin", "credit_card", "spoon"] | None = None
    reference_bbox: list[int] | None = None


class ManualQuantityOverrideModel(BaseModel):
    """User-entered manual quantity for a single region."""

    quantity: float
    unit: Literal["g", "ml", "pieces", "cups", "katori", "serving"]


class PortionItemEstimateModel(BaseModel):
    """Portion estimate for a single food region."""

    region_id: int
    label: str
    shape_category: str
    area_cm2: float | None = None
    volume_cm3: float | None = None
    density_g_per_cm3: float | None = None
    grams: float | None = None
    grams_min: float | None = None
    grams_max: float | None = None
    servings: float
    servings_min: float
    servings_max: float
    uncertainty_pct: int
    formula: str
    assumptions: dict[str, Any] = Field(default_factory=dict)
    manual_override: ManualQuantityOverrideModel | None = None


class PortionEstimateResultModel(BaseModel):
    """Full portion estimation result stored embedded inside ImageAsset."""

    calibration: CalibrationConfigModel
    px_per_cm: float | None = None
    items: list[PortionItemEstimateModel] = Field(default_factory=list)
    total_grams: float | None = None
    total_grams_min: float | None = None
    total_grams_max: float | None = None
    created_at: str


# ---------------------------------------------------------------------------
# Embedded nutrition analysis sub-models & FoodComposition Document (3.5)
# ---------------------------------------------------------------------------

class NutrientEntryModel(BaseModel):
    """Single nutrient value with uncertainty range, meal share %, and level badge."""

    key: str
    label: str
    unit: str
    value: float
    min_value: float
    max_value: float
    meal_share_target: float
    pct_of_meal_share: float
    level: Literal["low", "adequate", "high", "excess"]


class MacroSplitModel(BaseModel):
    """Percentage of calories from protein, carbohydrates, and fat."""

    protein_pct: float
    carb_pct: float
    fat_pct: float
    protein_kcal: float
    carb_kcal: float
    fat_kcal: float
    total_kcal: float


class PlateBalanceComponentModel(BaseModel):
    """Single component of the 0-100 plate balance score."""

    key: str
    label: str
    points: int
    max_points: int
    detail: str


class PlateBalanceScoreModel(BaseModel):
    """0-100 plate balance score and breakdown."""

    score: int
    breakdown: list[PlateBalanceComponentModel] = Field(default_factory=list)


class ItemNutritionModel(BaseModel):
    """Nutrition breakdown for one plate region or hidden ingredient."""

    item_id: str
    label: str
    kind: Literal["plate", "hidden"]
    food_code: str | None = None
    food_source: str | None = None
    grams_used: float | None = None
    uncertainty_pct: int
    confidence_label: Literal["CONFIRMED", "ESTIMATED", "UNCALIBRATED"]
    macro_split: MacroSplitModel
    nutrients: list[NutrientEntryModel] = Field(default_factory=list)


class MacroAvailabilityItemModel(BaseModel):
    """Availability check (Yes / Missing) for Protein, Carbs, or Fibre."""

    key: str
    label: str
    available: bool
    status: Literal["Yes", "Missing"]
    grams: float
    threshold_g: float


class NutritionAnalysisResultModel(BaseModel):
    """Full meal + per-item nutrition analysis stored embedded inside ImageAsset."""

    confidence_label: Literal["CONFIRMED", "ESTIMATED", "UNCALIBRATED"]
    total_grams: float | None = None
    macro_split: MacroSplitModel
    macro_availability: list[MacroAvailabilityItemModel] = Field(default_factory=list)
    missing_macros: list[str] = Field(default_factory=list)
    meal_nutrients: list[NutrientEntryModel] = Field(default_factory=list)
    plate_balance: PlateBalanceScoreModel
    items: list[ItemNutritionModel] = Field(default_factory=list)
    created_at: str


class FoodComposition(Document):
    """
    MongoDB document representing a food composition entry (per 100 g)
    seeded from IFCT 2017 (NIN) or USDA FoodData Central.
    """

    name: str
    display: str
    source: str
    food_code: str
    food_group: str
    per_100g: dict[str, float]

    class Settings:
        name = "food_composition"


class RdaReferenceTable(Document):
    """
    MongoDB document storing daily nutrient reference tables (ICMR-NIN 2020,
    WHO, US DV) so reference targets are stored in the DB, not hard-coded.
    """

    code: str
    label: str
    profiles: dict[str, dict[str, float]]
    upper_limits: dict[str, float]

    class Settings:
        name = "rda_reference_tables"


class UserProfile(Document):
    """Optional user profile for personalized daily nutrient targets and food suggestions."""

    profile_key: str = "default"
    age_group: Literal["teen", "adult", "senior"] = "adult"
    sex: Literal["male", "female"] = "male"
    activity_level: Literal["sedentary", "moderate", "heavy"] = "moderate"
    diet_type: Literal["vegetarian", "eggetarian", "non_veg", "vegan"] = "vegetarian"
    dietary_preferences: list[str] = Field(default_factory=list)
    reference_standard: Literal["ICMR_NIN_2020", "WHO", "US_DV"] = "ICMR_NIN_2020"

    class Settings:
        name = "user_profiles"


class EvaluationRun(Document):
    """Persisted evaluation benchmark run (COCO + weighed meals)."""

    created_at: str
    detection: dict[str, Any]
    portion_and_nutrition: dict[str, Any] | None = None

    class Settings:
        name = "evaluation_runs"


class DetectionResultModel(BaseModel):
    """Mirrors schemas.DetectionResult — stored embedded inside ImageAsset."""

    backend: str
    model: str
    threshold: float
    image_width: int
    image_height: int
    basis: str = "estimated"
    created_at: str
    regions: list[RegionModel]


# ---------------------------------------------------------------------------
# Beanie Document
# ---------------------------------------------------------------------------

class ImageAsset(Document):
    """
    MongoDB document representing an uploaded image with its quality report.

    Stored in the "images" collection.  The ``_id`` field is a Beanie-managed
    PydanticObjectId (24-char hex ObjectId).
    """

    filename: str
    content_type: str
    stored_filename: str
    width: int
    height: int
    size_bytes: int
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    quality: QualityReportModel
    flagged: bool = False
    acknowledged: bool = False
    detection: DetectionResultModel | None = None
    hidden_ingredients: list[HiddenIngredientModel] = Field(default_factory=list)
    portion_estimate: PortionEstimateResultModel | None = None
    nutrition_analysis: NutritionAnalysisResultModel | None = None
    meal_type: Literal["breakfast", "lunch", "snacks", "dinner"] = "lunch"
    logged_date: str | None = None

    class Settings:
        name = "images"

    # ------------------------------------------------------------------
    # Helper
    # ------------------------------------------------------------------

    def to_record(self) -> dict:
        """
        Convert this document to an ImageRecord-compatible plain dict.

        Returns:
            Dict with keys: id (str hex), filename, content_type, url,
            width, height, size_bytes, created_at (ISO str), quality (dict).
        """
        dt = self.created_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return {
            "id": str(self.id),
            "filename": self.filename,
            "content_type": self.content_type,
            "url": f"/api/images/{self.id}/file",
            "width": self.width,
            "height": self.height,
            "size_bytes": self.size_bytes,
            "created_at": dt.isoformat(),
            "quality": self.quality.model_dump(),
            "flagged": self.flagged,
            "acknowledged": self.acknowledged,
            "detection": self.detection.model_dump() if self.detection is not None else None,
            "hidden_ingredients": [h.model_dump() for h in self.hidden_ingredients],
            "portion_estimate": (
                self.portion_estimate.model_dump()
                if self.portion_estimate is not None
                else None
            ),
            "nutrition_analysis": (
                self.nutrition_analysis.model_dump()
                if self.nutrition_analysis is not None
                else None
            ),
            "meal_type": self.meal_type,
            "logged_date": self.logged_date or self.created_at.date().isoformat(),
        }
