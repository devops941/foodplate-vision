import { apiFetch, BASE } from './client';
import type {
  DailyNutritionResponse,
  UserProfile,
  WeeklyNutritionResponse,
} from '../types';

export async function getNutritionProfile(): Promise<UserProfile> {
  return apiFetch<UserProfile>(`${BASE}/nutrition/profile`);
}

export async function updateNutritionProfile(profile: UserProfile): Promise<UserProfile> {
  return apiFetch<UserProfile>(`${BASE}/nutrition/profile`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(profile),
  });
}

export async function getDailyNutrition(date: string): Promise<DailyNutritionResponse> {
  return apiFetch<DailyNutritionResponse>(
    `${BASE}/nutrition/daily?date=${encodeURIComponent(date)}`
  );
}

export async function getWeeklyNutrition(endDate: string): Promise<WeeklyNutritionResponse> {
  return apiFetch<WeeklyNutritionResponse>(
    `${BASE}/nutrition/weekly?end_date=${encodeURIComponent(endDate)}`
  );
}

export function dailyExportUrl(date: string, format: 'csv' | 'pdf'): string {
  return `${BASE}/nutrition/export/daily?date=${encodeURIComponent(date)}&format=${format}`;
}

export function weeklyExportUrl(endDate: string, format: 'csv' | 'pdf'): string {
  return `${BASE}/nutrition/export/weekly?end_date=${encodeURIComponent(endDate)}&format=${format}`;
}
