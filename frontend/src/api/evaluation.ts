import { apiFetch, BASE } from './client';

export interface PerClassMetric {
  category_id: number;
  name: string;
  precision: number;
  recall: number;
  ap_50: number;
  support: number;
}

export interface ConfusionMatrixData {
  labels: string[];
  matrix: number[][];
}

export interface BlandAltmanPoint {
  image_id: string;
  food: string;
  true_grams: number;
  pred_grams: number;
  mean_grams: number;
  diff_grams: number;
}

export interface BlandAltmanData {
  bias_g: number;
  sd_g: number;
  loa_upper_g: number;
  loa_lower_g: number;
  points: BlandAltmanPoint[];
}

export interface EvaluationReport {
  created_at: string;
  detection: {
    map_50: number;
    mean_mask_iou: number;
    per_class: PerClassMetric[];
    confusion_matrix: ConfusionMatrixData;
  };
  portion_and_nutrition: {
    matched_items: number;
    portion_mae_g: number;
    portion_mape_pct: number;
    bland_altman: BlandAltmanData;
    nutrition_error: {
      kcal_mae: number;
      kcal_mape_pct: number;
      protein_mae_g: number;
      protein_mape_pct: number;
    };
  } | null;
}

export async function runSampleEvaluation(): Promise<EvaluationReport> {
  return apiFetch<EvaluationReport>(`${BASE}/evaluation/sample`, {
    method: 'POST',
  });
}

export async function runEvaluationUpload(
  cocoFile: File,
  weighedCsv?: File | null,
  predictionsFile?: File | null
): Promise<EvaluationReport> {
  const form = new FormData();
  form.append('coco_file', cocoFile);
  if (weighedCsv) form.append('weighed_csv', weighedCsv);
  if (predictionsFile) form.append('predictions_file', predictionsFile);

  return apiFetch<EvaluationReport>(`${BASE}/evaluation/run`, {
    method: 'POST',
    body: form,
  });
}
