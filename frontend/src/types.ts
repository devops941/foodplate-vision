export type OverallStatus = 'pass' | 'warn' | 'fail';
export type MetricStatus = 'pass' | 'warn' | 'fail';
export type Basis = 'measured';
export type ConfidenceKind = 'CONFIRMED' | 'ESTIMATED' | 'UNCALIBRATED';
export type ItemSource = 'detected' | 'corrected' | 'manually_added';
export type IngredientUnit = 'tsp' | 'tbsp' | 'g' | 'ml';
export type CalibrationMode = 'plate_diameter' | 'reference_object' | 'manual';
export type ReferenceObjectType = 'coin' | 'credit_card' | 'spoon';
export type ManualPortionUnit = 'g' | 'ml' | 'pieces' | 'cups' | 'katori' | 'serving';

export interface CalibrationConfig {
  mode: CalibrationMode;
  plate_diameter_cm: number;
  plate_px_diameter?: number | null;
  reference_type?: ReferenceObjectType | null;
  reference_bbox?: [number, number, number, number] | null;
}

export interface ManualQuantityOverride {
  quantity: number;
  unit: ManualPortionUnit;
}

export interface PortionItemEstimate {
  region_id: number;
  label: string;
  shape_category: string;
  area_cm2: number | null;
  volume_cm3: number | null;
  density_g_per_cm3: number | null;
  grams: number | null;
  grams_min: number | null;
  grams_max: number | null;
  servings: number;
  servings_min: number;
  servings_max: number;
  uncertainty_pct: number;
  formula: string;
  assumptions: Record<string, unknown>;
  manual_override: ManualQuantityOverride | null;
}

export type NutritionLevel = 'low' | 'adequate' | 'high' | 'excess';

export interface NutrientEntry {
  key: string;
  label: string;
  unit: string;
  value: number;
  min_value: number;
  max_value: number;
  meal_share_target: number;
  pct_of_meal_share: number;
  level: NutritionLevel;
}

export interface MacroSplit {
  protein_pct: number;
  carb_pct: number;
  fat_pct: number;
  protein_kcal: number;
  carb_kcal: number;
  fat_kcal: number;
  total_kcal: number;
}

export interface PlateBalanceComponent {
  key: string;
  label: string;
  points: number;
  max_points: number;
  detail: string;
}

export interface PlateBalanceScore {
  score: number;
  breakdown: PlateBalanceComponent[];
}

export interface ItemNutrition {
  item_id: string;
  label: string;
  kind: 'plate' | 'hidden';
  food_code: string | null;
  food_source: string | null;
  grams_used: number | null;
  uncertainty_pct: number;
  confidence_label: ConfidenceKind;
  macro_split: MacroSplit;
  nutrients: NutrientEntry[];
}

export interface MacroAvailabilityItem {
  key: string;
  label: string;
  available: boolean;
  status: 'Yes' | 'Missing';
  grams: number;
  threshold_g: number;
}

export interface NutritionAnalysisResult {
  confidence_label: ConfidenceKind;
  total_grams: number | null;
  macro_split: MacroSplit;
  macro_availability?: MacroAvailabilityItem[];
  missing_macros?: string[];
  meal_nutrients: NutrientEntry[];
  plate_balance: PlateBalanceScore;
  items: ItemNutrition[];
  created_at: string;
}

export interface BenefitNote {
  note: string;
  nutrients: string[];
  source: string;
}

export interface FoodHealthBenefitsItem {
  food_name: string;
  display: string;
  notes: BenefitNote[];
}

export interface NutrientRoleItem {
  key: string;
  label: string;
  value: number | null;
  unit: string | null;
  role: string;
}

export interface HealthBenefitsResponse {
  food_benefits: FoodHealthBenefitsItem[];
  nutrients_in_meal: NutrientRoleItem[];
  disclaimer: string;
}

export type MealType = 'breakfast' | 'lunch' | 'snacks' | 'dinner';
export type DailyStatus = 'deficient' | 'low' | 'adequate' | 'high' | 'excess';
export type ReferenceStandard = 'ICMR_NIN_2020' | 'WHO' | 'US_DV';
export type DietType = 'vegetarian' | 'eggetarian' | 'non_veg' | 'vegan';

export interface UserProfile {
  age_group: 'teen' | 'adult' | 'senior';
  sex: 'male' | 'female';
  activity_level: 'sedentary' | 'moderate' | 'heavy';
  diet_type: DietType;
  dietary_preferences: string[];
  reference_standard: ReferenceStandard;
}

export interface DailyNutrientRow {
  key: string;
  label: string;
  unit: string;
  breakfast: number;
  lunch: number;
  snacks: number;
  dinner: number;
  total_today: number;
  daily_target: number;
  upper_limit: number | null;
  pct_of_target: number;
  status: DailyStatus;
  confirmed_pct: number;
  estimated_pct: number;
}

export interface CalorieSummary {
  total_kcal: number;
  target_kcal: number;
  pct_of_target: number;
  breakfast_kcal: number;
  lunch_kcal: number;
  snacks_kcal: number;
  dinner_kcal: number;
}

export interface MicroRadarPoint {
  key: string;
  label: string;
  pct_of_target: number;
}

export interface GapFoodSuggestion {
  food_name: string;
  display: string;
  serving_label: string;
  nutrient_amount: number;
  unit: string;
  summary: string;
}

export interface MissingNutrientGap {
  key: string;
  label: string;
  unit: string;
  total_today: number;
  daily_target: number;
  gap_amount: number;
  pct_of_target: number;
  gap_text: string;
  why_it_matters: string;
  low_intake_signs: string;
  tip: string;
  suggestions: GapFoodSuggestion[];
}

export interface ExcessNutrientItem {
  key: string;
  label: string;
  unit: string;
  total_today: number;
  upper_limit: number;
  over_by: number;
  swap_suggestion: string;
}

export interface FoodGroupCheckItem {
  key: string;
  label: string;
  present: boolean;
}

export interface DailyNutritionResponse {
  date: string;
  logged_meals_count: number;
  has_uncalibrated_meals: boolean;
  reference_used: {
    code: string;
    label: string;
    profile_key: string;
  };
  diet_type: string;
  rows: DailyNutrientRow[];
  calorie_summary: CalorieSummary;
  micro_radar: MicroRadarPoint[];
  whats_missing: MissingNutrientGap[];
  excess_items: ExcessNutrientItem[];
  food_group_checklist: FoodGroupCheckItem[];
}

export interface WeeklyDaySummary {
  date: string;
  enough_data: boolean;
  logged_meals_count: number;
  has_uncalibrated_meals: boolean;
  total_kcal: number;
  pct_by_nutrient: Record<string, number>;
}

export interface RecurringGapItem {
  key: string;
  label: string;
  low_days: number;
  included_days: number;
}

export interface WeeklyNutritionResponse {
  end_date: string;
  included_days: number;
  days: WeeklyDaySummary[];
  recurring_gaps: RecurringGapItem[];
}

export interface PortionEstimateResult {
  calibration: CalibrationConfig;
  px_per_cm: number | null;
  items: PortionItemEstimate[];
  total_grams: number | null;
  total_grams_min: number | null;
  total_grams_max: number | null;
  created_at: string;
}

export interface Alternative {
  label: string;
  confidence: number;
}

export interface Region {
  id: number;
  label: string;
  confidence: number;
  needs_review: boolean;
  bbox: [number, number, number, number];
  polygon: number[][];
  area_px: number;
  color: string;
  alternatives: Alternative[];
  source?: ItemSource;
}

export interface HiddenIngredient {
  id: string;
  name: string;
  display: string;
  quantity: number;
  unit: IngredientUnit;
  source: ItemSource;
}

export interface FoodSearchItem {
  name: string;
  display: string;
  color: string;
  category: 'plate' | 'hidden';
  default_unit: IngredientUnit;
}

export interface DetectionResult {
  backend: string;
  model: string;
  threshold: number;
  image_width: number;
  image_height: number;
  basis: string;
  created_at: string;
  regions: Region[];
}

export interface FoodClass {
  name: string;
  display: string;
  color: string;
}

export interface QualityMetric {
  key: string;
  label: string;
  value: string;
  raw: number;
  score: number;
  status: MetricStatus;
  basis: Basis;
  detail: string;
  fix: string;
}

export interface QualityReport {
  overall: OverallStatus;
  score: number;
  basis: Basis;
  summary: string;
  metrics: QualityMetric[];
  messages: string[];
}

export interface ImageRecord {
  id: string;
  filename: string;
  content_type: string;
  url: string;
  width: number;
  height: number;
  size_bytes: number;
  created_at: string;
  quality: QualityReport;
  flagged: boolean;
  acknowledged: boolean;
  detection: DetectionResult | null;
  hidden_ingredients?: HiddenIngredient[];
  portion_estimate?: PortionEstimateResult | null;
  nutrition_analysis?: NutritionAnalysisResult | null;
  meal_type?: MealType;
  logged_date?: string | null;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

export interface DeleteResponse {
  deleted: boolean;
}
