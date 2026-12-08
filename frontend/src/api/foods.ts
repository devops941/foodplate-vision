import { apiFetch, BASE } from './client';
import type { FoodClass, FoodSearchItem } from '../types';

export interface FoodClassesResponse {
  classes: FoodClass[];
}

export interface FoodSearchResponse {
  items: FoodSearchItem[];
}

export async function getFoodClasses(): Promise<FoodClassesResponse> {
  return apiFetch<FoodClassesResponse>(`${BASE}/foods`);
}

export async function searchFoods(
  q: string,
  kind: 'all' | 'plate' | 'hidden' = 'all',
  limit = 20
): Promise<FoodSearchResponse> {
  const params = new URLSearchParams({
    q,
    kind,
    limit: String(limit),
  });
  return apiFetch<FoodSearchResponse>(`${BASE}/foods/search?${params.toString()}`);
}
