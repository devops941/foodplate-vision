import { apiFetch, BASE } from './client';
import type {
  HealthResponse,
  ImageRecord,
  DeleteResponse,
  QualityReport,
  DetectionResult,
  Region,
  HiddenIngredient,
  CalibrationConfig,
  ManualQuantityOverride,
  PortionEstimateResult,
  NutritionAnalysisResult,
  HealthBenefitsResponse,
  MealType,
} from '../types';

export type { QualityReport, DetectionResult };

export async function getHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>(`${BASE}/health`);
}

export async function analyzeImage(file: File): Promise<QualityReport> {
  const form = new FormData();
  form.append('file', file);
  return apiFetch<QualityReport>(`${BASE}/images/analyze`, {
    method: 'POST',
    body: form,
  });
}

export async function uploadImage(
  file: File,
  acknowledged: boolean,
  meal_type?: MealType,
  logged_date?: string
): Promise<ImageRecord> {
  const form = new FormData();
  form.append('file', file);
  form.append('acknowledged', String(acknowledged));
  if (meal_type) form.append('meal_type', meal_type);
  if (logged_date) form.append('logged_date', logged_date);
  return apiFetch<ImageRecord>(`${BASE}/images/upload`, {
    method: 'POST',
    body: form,
  });
}

export async function listImages(): Promise<ImageRecord[]> {
  return apiFetch<ImageRecord[]>(`${BASE}/images`);
}

export async function getImage(id: string): Promise<ImageRecord> {
  return apiFetch<ImageRecord>(`${BASE}/images/${id}`);
}

export async function deleteImage(id: string): Promise<DeleteResponse> {
  return apiFetch<DeleteResponse>(`${BASE}/images/${id}`, {
    method: 'DELETE',
  });
}

export function imageFileUrl(id: string): string {
  return `${BASE}/images/${id}/file`;
}

export async function detectImage(id: string, threshold?: number): Promise<DetectionResult> {
  const url = `${BASE}/images/${id}/detect${threshold != null ? `?threshold=${threshold}` : ''}`;
  return apiFetch<DetectionResult>(url, { method: 'POST' });
}

export async function getDetections(id: string): Promise<DetectionResult> {
  return apiFetch<DetectionResult>(`${BASE}/images/${id}/detections`);
}

export interface IngredientsConfirmationPayload {
  regions: Region[];
  hidden_ingredients: HiddenIngredient[];
}

export async function confirmIngredients(
  id: string,
  payload: IngredientsConfirmationPayload
): Promise<ImageRecord> {
  return apiFetch<ImageRecord>(`${BASE}/images/${id}/ingredients`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export interface PortionEstimatePayload {
  calibration: CalibrationConfig;
  manual_overrides: Record<number, ManualQuantityOverride>;
}

export async function estimatePortion(
  id: string,
  payload: PortionEstimatePayload
): Promise<PortionEstimateResult> {
  return apiFetch<PortionEstimateResult>(`${BASE}/images/${id}/portion`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function analyzeNutrition(id: string): Promise<NutritionAnalysisResult> {
  return apiFetch<NutritionAnalysisResult>(`${BASE}/images/${id}/nutrition`, {
    method: 'POST',
  });
}

export async function getHealthBenefits(id: string): Promise<HealthBenefitsResponse> {
  return apiFetch<HealthBenefitsResponse>(`${BASE}/images/${id}/health-benefits`);
}

export async function updateMealLog(
  id: string,
  meal_type: MealType,
  logged_date: string
): Promise<ImageRecord> {
  return apiFetch<ImageRecord>(`${BASE}/images/${id}/meal-log`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ meal_type, logged_date }),
  });
}

export function mealExportUrl(id: string, format: 'csv' | 'pdf'): string {
  return `${BASE}/images/${id}/export?format=${format}`;
}
