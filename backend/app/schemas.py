"""
FoodPlate Vision - Pydantic v2 Response Schemas

These are the API-facing response shapes.  They are separate from the Beanie
Document models in models.py so the API contract stays independent of the
storage layer.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


SourceType = Literal["detected", "corrected", "manually_added"]
UnitType = Literal["tsp", "tbsp", "g", "ml"]
CalibrationMode = Literal["plate_diameter", "reference_object", "manual"]
ReferenceObjectType = Literal["coin", "credit_card", "spoon"]
ManualPortionUnit = Literal["g", "ml", "pieces", "cups", "katori", "serving"]


# ---------------------------------------------------------------------------
# Detection / segmentation schemas  (Phase 3, Module 3.2)
# ---------------------------------------------------------------------------

class Alternative(BaseModel):
    """An alternative food label suggestion with its confidence."""

    label: str
    confidence: float


class Region(BaseModel):
    """A detected food region in an image."""

    id: int
    label: str
    confidence: float
    needs_review: bool
    bbox: list[int]
    """[x1, y1, x2, y2] bounding box."""
    polygon: list[list[int]]
    """List of [x, y] point pairs describing the region outline."""
    area_px: int
    color: str
    """Hex colour string, e.g. '#F5F5DC'."""
    alternatives: list[Alternative] = Field(default_factory=list)
    source: SourceType = "detected"
    """Origin of this region: detected, corrected, or manually_added."""


class HiddenIngredient(BaseModel):
    """A hidden or recipe ingredient not visible in the plate photo."""

    id: str
    name: str
    display: str
    quantity: float = Field(..., gt=0)
    unit: UnitType
    source: SourceType = "manually_added"


class IngredientsConfirmationRequest(BaseModel):
    """Payload for PUT /api/images/{image_id}/ingredients."""

    regions: list[Region] = Field(default_factory=list)
    hidden_ingredients: list[HiddenIngredient] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Portion estimation & calibration schemas  (Phase 3, Module 3.4)
# ---------------------------------------------------------------------------

class CalibrationConfig(BaseModel):
    """Calibration settings used to convert image pixels to physical dimensions."""

    mode: CalibrationMode = "plate_diameter"
    plate_diameter_cm: float = Field(default=26.0, gt=0)
    plate_px_diameter: float | None = Field(default=None, gt=0)
    reference_type: ReferenceObjectType | None = None
    reference_bbox: list[int] | None = None


class ManualQuantityOverride(BaseModel):
    """Manual quantity override for a single food item."""

    quantity: float = Field(..., gt=0)
    unit: ManualPortionUnit


class PortionItemEstimate(BaseModel):
    """Portion estimate for one plate region with formula and uncertainty range."""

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
    manual_override: ManualQuantityOverride | None = None


class PortionEstimateRequest(BaseModel):
    """Payload for POST /api/images/{image_id}/portion."""

    calibration: CalibrationConfig = Field(default_factory=CalibrationConfig)
    manual_overrides: dict[int, ManualQuantityOverride] = Field(default_factory=dict)


class PortionEstimateResult(BaseModel):
    """Full portion estimation result for an image."""

    calibration: CalibrationConfig
    px_per_cm: float | None = None
    items: list[PortionItemEstimate] = Field(default_factory=list)
    total_grams: float | None = None
    total_grams_min: float | None = None
    total_grams_max: float | None = None
    created_at: str


# ---------------------------------------------------------------------------
# Nutrition analysis schemas  (Phase 3, Module 3.5)
# ---------------------------------------------------------------------------

NutritionLevel = Literal["low", "adequate", "high", "excess"]
ConfidenceLabel = Literal["CONFIRMED", "ESTIMATED", "UNCALIBRATED"]


class NutrientEntry(BaseModel):
    """Single nutrient value with uncertainty range and meal-share level badge."""

    key: str
    label: str
    unit: str
    value: float
    min_value: float
    max_value: float
    meal_share_target: float
    pct_of_meal_share: float
    level: NutritionLevel


class MacroSplit(BaseModel):
    """Percentage of calories from protein, carbohydrate, and fat."""

    protein_pct: float
    carb_pct: float
    fat_pct: float
    protein_kcal: float
    carb_kcal: float
    fat_kcal: float
    total_kcal: float


class PlateBalanceComponent(BaseModel):
    """Single component of the 0-100 plate balance score."""

    key: str
    label: str
    points: int
    max_points: int
    detail: str


class PlateBalanceScore(BaseModel):
    """0-100 plate balance score with breakdown."""

    score: int
    breakdown: list[PlateBalanceComponent] = Field(default_factory=list)


class ItemNutrition(BaseModel):
    """Nutrition analysis for a single plate region or hidden ingredient."""

    item_id: str
    label: str
    kind: Literal["plate", "hidden"]
    food_code: str | None = None
    food_source: str | None = None
    grams_used: float | None = None
    uncertainty_pct: int
    confidence_label: ConfidenceLabel
    macro_split: MacroSplit
    nutrients: list[NutrientEntry] = Field(default_factory=list)


class MacroAvailabilityItem(BaseModel):
    """Availability check (Yes / Missing) for Protein, Carbs, or Fibre."""

    key: str
    label: str
    available: bool
    status: Literal["Yes", "Missing"]
    grams: float
    threshold_g: float


class NutritionAnalysisResult(BaseModel):
    """Full meal + per-item nutrition analysis result."""

    confidence_label: ConfidenceLabel
    total_grams: float | None = None
    macro_split: MacroSplit
    macro_availability: list[MacroAvailabilityItem] = Field(default_factory=list)
    missing_macros: list[str] = Field(default_factory=list)
    meal_nutrients: list[NutrientEntry] = Field(default_factory=list)
    plate_balance: PlateBalanceScore
    items: list[ItemNutrition] = Field(default_factory=list)
    created_at: str


class FoodCompositionEntry(BaseModel):
    """Food composition record (per 100 g) from IFCT 2017 or USDA FDC."""

    name: str
    display: str
    source: str
    food_code: str
    food_group: str
    per_100g: dict[str, float]


class FoodCompositionListResponse(BaseModel):
    """Response wrapper for GET /api/foods/composition."""

    items: list[FoodCompositionEntry]


# ---------------------------------------------------------------------------
# Health benefits schemas  (Phase 3, Module 3.6)
# ---------------------------------------------------------------------------

class BenefitNote(BaseModel):
    """A single curated general-wellness note tied to nutrients and a source."""

    note: str
    nutrients: list[str]
    source: str


class FoodHealthBenefitsItem(BaseModel):
    """Curated health benefit notes for a single recognised food."""

    food_name: str
    display: str
    notes: list[BenefitNote]


class NutrientRoleItem(BaseModel):
    """One-line wellness role for a key nutrient present in the meal."""

    key: str
    label: str
    value: float | None = None
    unit: str | None = None
    role: str


class HealthBenefitsResponse(BaseModel):
    """Response for GET /api/images/{image_id}/health-benefits."""

    food_benefits: list[FoodHealthBenefitsItem] = Field(default_factory=list)
    nutrients_in_meal: list[NutrientRoleItem] = Field(default_factory=list)
    disclaimer: str


class DetectionResult(BaseModel):
    """Full detection / segmentation result for one image."""

    backend: str
    model: str
    threshold: float
    image_width: int
    image_height: int
    basis: str = "estimated"
    created_at: str
    """ISO 8601 UTC timestamp."""
    regions: list[Region]


class FoodClass(BaseModel):
    """A single food category definition."""

    name: str
    display: str
    color: str


class FoodClassList(BaseModel):
    """List wrapper for all food classes."""

    classes: list[FoodClass]


class FoodSearchItem(BaseModel):
    """A food database search result (plate food or hidden/recipe ingredient)."""

    name: str
    display: str
    color: str
    category: Literal["plate", "hidden"]
    default_unit: UnitType


class FoodSearchResponse(BaseModel):
    """Response wrapper for GET /api/foods/search."""

    items: list[FoodSearchItem]


# ---------------------------------------------------------------------------
# Quality analysis schemas
# ---------------------------------------------------------------------------

class QualityMetric(BaseModel):
    """Result for a single image quality dimension (e.g. sharpness, brightness)."""

    model_config = ConfigDict(from_attributes=True)

    key: str
    """Machine key: resolution | sharpness | brightness | contrast | exposure"""

    label: str
    """Human-readable label, e.g. 'Sharpness'."""

    value: str
    """Human-readable measurement, e.g. '1920 × 1080' or 'Laplacian var 142.3'."""

    raw: float
    """Raw numeric measurement used to compute the score."""

    score: int
    """0-100 quality score for this metric."""

    status: Literal["pass", "warn", "fail"]
    """Traffic-light status for this metric."""

    basis: Literal["measured"] = "measured"
    """Always 'measured' – these values come from pixel analysis."""

    fix: str = ""
    """Plain-language suggestion to improve this metric (empty string when status is 'pass')."""

    detail: str
    """Short explanation of what was measured and why it matters."""


class QualityReport(BaseModel):
    """Aggregated image quality report composed of individual metrics."""

    model_config = ConfigDict(from_attributes=True)

    overall: Literal["pass", "warn", "fail"]
    """Worst status across all metrics."""

    score: int
    """Weighted overall score 0-100."""

    basis: Literal["measured"] = "measured"
    """Always 'measured'."""

    summary: str
    """Single-sentence human summary of the analysis."""

    metrics: list[QualityMetric]
    """One entry per quality dimension."""

    messages: list[str]
    """Actionable tips for each non-pass metric."""


# ---------------------------------------------------------------------------
# Image record schema
# ---------------------------------------------------------------------------

class ImageRecord(BaseModel):
    """
    Full representation of an uploaded image including its quality report.
    Returned by upload and single-get endpoints.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    """24-character hex ObjectId string."""

    filename: str
    """Original filename as uploaded by the client."""

    content_type: str
    url: str
    """Endpoint that streams the original image bytes."""

    width: int
    height: int
    size_bytes: int

    created_at: str
    """ISO 8601 UTC timestamp."""

    quality: QualityReport

    flagged: bool
    """True when the image quality overall status is not 'pass'."""

    acknowledged: bool
    """True when the uploader explicitly acknowledged quality issues at upload time."""

    detection: DetectionResult | None = None
    """Food detection result, present after POST /api/images/{id}/detect."""

    hidden_ingredients: list[HiddenIngredient] = Field(default_factory=list)
    """Confirmed hidden/recipe ingredients (oil, ghee, sugar, butter, salt, sauces, etc.)."""

    portion_estimate: PortionEstimateResult | None = None
    """Portion estimation result, present after POST /api/images/{id}/portion."""

    nutrition_analysis: NutritionAnalysisResult | None = None
    """Nutrition analysis result, present after POST /api/images/{id}/nutrition."""

    meal_type: Literal["breakfast", "lunch", "snacks", "dinner"] = "lunch"
    logged_date: str | None = None


# ---------------------------------------------------------------------------
# Module 3.7: User Profile, Daily Nutrition Table & Weekly Gap Analysis
# ---------------------------------------------------------------------------

MealType = Literal["breakfast", "lunch", "snacks", "dinner"]
DailyStatus = Literal["deficient", "low", "adequate", "high", "excess"]


class MealLogUpdateRequest(BaseModel):
    """Payload for PATCH /api/images/{image_id}/meal-log."""

    meal_type: MealType
    logged_date: str


class UserProfileSchema(BaseModel):
    """Optional user profile for daily target calculation and diet-filtered suggestions."""

    age_group: Literal["teen", "adult", "senior"] = "adult"
    sex: Literal["male", "female"] = "male"
    activity_level: Literal["sedentary", "moderate", "heavy"] = "moderate"
    diet_type: Literal["vegetarian", "eggetarian", "non_veg", "vegan"] = "vegetarian"
    dietary_preferences: list[str] = Field(default_factory=list)
    reference_standard: Literal["ICMR_NIN_2020", "WHO", "US_DV"] = "ICMR_NIN_2020"


class DailyNutrientRow(BaseModel):
    key: str
    label: str
    unit: str
    breakfast: float
    lunch: float
    snacks: float
    dinner: float
    total_today: float
    daily_target: float
    upper_limit: float | None = None
    pct_of_target: float
    status: DailyStatus
    confirmed_pct: float
    estimated_pct: float


class CalorieSummary(BaseModel):
    total_kcal: float
    target_kcal: float
    pct_of_target: float
    breakfast_kcal: float
    lunch_kcal: float
    snacks_kcal: float
    dinner_kcal: float


class MicroRadarPoint(BaseModel):
    key: str
    label: str
    pct_of_target: float


class GapFoodSuggestion(BaseModel):
    food_name: str
    display: str
    serving_label: str
    nutrient_amount: float
    unit: str
    summary: str


class MissingNutrientGap(BaseModel):
    key: str
    label: str
    unit: str
    total_today: float
    daily_target: float
    gap_amount: float
    pct_of_target: float
    gap_text: str
    why_it_matters: str
    low_intake_signs: str
    tip: str
    suggestions: list[GapFoodSuggestion] = Field(default_factory=list)


class ExcessNutrientItem(BaseModel):
    key: str
    label: str
    unit: str
    total_today: float
    upper_limit: float
    over_by: float
    swap_suggestion: str


class FoodGroupCheckItem(BaseModel):
    key: str
    label: str
    present: bool


class DailyNutritionResponse(BaseModel):
    date: str
    logged_meals_count: int
    has_uncalibrated_meals: bool
    reference_used: dict[str, str]
    diet_type: str
    rows: list[DailyNutrientRow]
    calorie_summary: CalorieSummary
    micro_radar: list[MicroRadarPoint]
    whats_missing: list[MissingNutrientGap]
    excess_items: list[ExcessNutrientItem]
    food_group_checklist: list[FoodGroupCheckItem]


class WeeklyDaySummary(BaseModel):
    date: str
    enough_data: bool
    logged_meals_count: int
    has_uncalibrated_meals: bool
    total_kcal: float
    pct_by_nutrient: dict[str, float]


class RecurringGapItem(BaseModel):
    key: str
    label: str
    low_days: int
    included_days: int


class WeeklyNutritionResponse(BaseModel):
    end_date: str
    included_days: int
    days: list[WeeklyDaySummary]
    recurring_gaps: list[RecurringGapItem]


# ---------------------------------------------------------------------------
# Health check schema
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    """Response body for GET /api/health."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
