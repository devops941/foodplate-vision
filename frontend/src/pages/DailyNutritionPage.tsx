import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertCircle,
  AlertTriangle,
  ArrowUpCircle,
  Calendar,
  CheckCircle2,
  Download,
  Flame,
  Info,
  Lightbulb,
  ShieldAlert,
  TrendingDown,
  User,
} from 'lucide-react';
import { toast } from 'sonner';
import {
  dailyExportUrl,
  getDailyNutrition,
  getNutritionProfile,
  getWeeklyNutrition,
  updateNutritionProfile,
  weeklyExportUrl,
} from '@/api/nutrition';
import {
  CalorieRingChart,
  MealStackedBar,
  MicroRadarChart,
} from '@/components/DailyCharts';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import type { DailyStatus, ReferenceStandard, UserProfile } from '@/types';

const STATUS_META: Record<
  DailyStatus,
  { label: string; className: string; icon: typeof CheckCircle2 }
> = {
  deficient: {
    label: 'Deficient',
    className: 'bg-red-100 text-red-800 border-red-300 dark:bg-red-950/50 dark:text-red-300',
    icon: AlertCircle,
  },
  low: {
    label: 'Low',
    className: 'bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950/50 dark:text-amber-300',
    icon: TrendingDown,
  },
  adequate: {
    label: 'Adequate',
    className: 'bg-emerald-100 text-emerald-800 border-emerald-300 dark:bg-emerald-950/50 dark:text-emerald-300',
    icon: CheckCircle2,
  },
  high: {
    label: 'High',
    className: 'bg-sky-100 text-sky-800 border-sky-300 dark:bg-sky-950/50 dark:text-sky-300',
    icon: ArrowUpCircle,
  },
  excess: {
    label: 'Excess',
    className: 'bg-purple-100 text-purple-800 border-purple-300 dark:bg-purple-950/50 dark:text-purple-300',
    icon: ShieldAlert,
  },
};

function heatCellClass(pct: number): string {
  if (pct < 50) return 'bg-rose-100 text-rose-800';
  if (pct < 80) return 'bg-amber-100 text-amber-800';
  if (pct <= 120) return 'bg-emerald-100 text-emerald-800';
  return 'bg-sky-100 text-sky-800';
}

export default function DailyNutritionPage() {
  const [selectedDate, setSelectedDate] = useState<string>(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [showProfile, setShowProfile] = useState(false);
  const queryClient = useQueryClient();

  const { data: profile } = useQuery({
    queryKey: ['nutrition', 'profile'],
    queryFn: getNutritionProfile,
  });

  const { data: daily, isLoading: dailyLoading } = useQuery({
    queryKey: ['nutrition', 'daily', selectedDate],
    queryFn: () => getDailyNutrition(selectedDate),
  });

  const { data: weekly, isLoading: weeklyLoading } = useQuery({
    queryKey: ['nutrition', 'weekly', selectedDate],
    queryFn: () => getWeeklyNutrition(selectedDate),
  });

  const profileMutation = useMutation({
    mutationFn: updateNutritionProfile,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['nutrition'] });
      toast.success('Profile & daily targets updated');
    },
    onError: (err: Error) => {
      toast.error('Failed to update profile', { description: err.message });
    },
  });

  function updateProfField<K extends keyof UserProfile>(key: K, value: UserProfile[K]) {
    if (!profile) return;
    profileMutation.mutate({ ...profile, [key]: value });
  }

  return (
    <div className="mx-auto w-full max-w-[1600px] px-4 sm:px-6 lg:px-8 py-5 space-y-5">
      {/* Header + Date & Reference controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">
            Daily Nutrition &amp; Gap Analysis
          </h1>
          <p className="text-sm text-muted-foreground">
            Reference:{' '}
            <span className="font-semibold text-foreground">
              {daily?.reference_used.label ?? 'ICMR-NIN 2020 RDA / EAR (India)'}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 rounded-lg border border-border bg-card px-2.5 py-1.5">
            <Calendar className="w-4 h-4 text-muted-foreground" />
            <input
              type="date"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              aria-label="Select date"
              className="text-sm bg-transparent text-foreground focus:outline-none"
            />
          </div>

          {profile && (
            <select
              value={profile.reference_standard}
              onChange={(e) =>
                updateProfField('reference_standard', e.target.value as ReferenceStandard)
              }
              aria-label="Reference standard"
              className="h-9 px-2.5 text-sm rounded-lg border border-border bg-card text-foreground"
            >
              <option value="ICMR_NIN_2020">ICMR-NIN 2020 (India)</option>
              <option value="WHO">WHO / FAO</option>
              <option value="US_DV">US FDA Daily Value</option>
            </select>
          )}

          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setShowProfile((v) => !v)}
            className="gap-1.5 h-9"
          >
            <User className="w-4 h-4" />
            Profile
          </Button>
          <Button variant="outline" size="sm" asChild className="h-9 gap-1">
            <a href={dailyExportUrl(selectedDate, 'csv')} download>
              <Download className="w-3.5 h-3.5" />
              Daily CSV
            </a>
          </Button>
          <Button variant="outline" size="sm" asChild className="h-9 gap-1">
            <a href={dailyExportUrl(selectedDate, 'pdf')} download>
              <Download className="w-3.5 h-3.5" />
              Daily PDF
            </a>
          </Button>
        </div>
      </div>

      {/* Optional User Profile Drawer */}
      {showProfile && profile && (
        <div className="rounded-2xl border border-border bg-card p-5 shadow-sm grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="space-y-1">
            <label className="text-xs font-medium text-muted-foreground">Age group</label>
            <select
              value={profile.age_group}
              onChange={(e) =>
                updateProfField('age_group', e.target.value as UserProfile['age_group'])
              }
              className="w-full h-9 px-2.5 text-sm rounded-md border border-input bg-background"
            >
              <option value="teen">Teen</option>
              <option value="adult">Adult</option>
              <option value="senior">Senior</option>
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-muted-foreground">Sex</label>
            <select
              value={profile.sex}
              onChange={(e) => updateProfField('sex', e.target.value as UserProfile['sex'])}
              className="w-full h-9 px-2.5 text-sm rounded-md border border-input bg-background"
            >
              <option value="male">Male</option>
              <option value="female">Female</option>
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-muted-foreground">Activity level</label>
            <select
              value={profile.activity_level}
              onChange={(e) =>
                updateProfField(
                  'activity_level',
                  e.target.value as UserProfile['activity_level']
                )
              }
              className="w-full h-9 px-2.5 text-sm rounded-md border border-input bg-background"
            >
              <option value="sedentary">Sedentary</option>
              <option value="moderate">Moderate</option>
              <option value="heavy">Heavy</option>
            </select>
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-muted-foreground">Diet type</label>
            <select
              value={profile.diet_type}
              onChange={(e) =>
                updateProfField('diet_type', e.target.value as UserProfile['diet_type'])
              }
              className="w-full h-9 px-2.5 text-sm rounded-md border border-input bg-background"
            >
              <option value="vegetarian">Vegetarian</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="non_veg">Non-Vegetarian</option>
              <option value="vegan">Vegan</option>
            </select>
          </div>
        </div>
      )}

      {daily?.has_uncalibrated_meals && (
        <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0 text-amber-600" />
          <span>
            One or more meals logged on {selectedDate} have <strong>uncalibrated</strong>{' '}
            portions. Calibrate or enter manual gram weights on those meals for complete totals.
          </span>
        </div>
      )}

      {dailyLoading ? (
        <div className="rounded-2xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">
          Loading daily nutrition…
        </div>
      ) : daily ? (
        <>
          {/* Visuals row: Calorie Ring, Stacked Meal Bar, Micro Radar */}
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3">
              <h2 className="text-sm font-semibold text-foreground flex items-center gap-1.5">
                <Flame className="w-4 h-4 text-teal-600" />
                Calorie ring
              </h2>
              <CalorieRingChart summary={daily.calorie_summary} />
            </div>

            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3">
              <h2 className="text-sm font-semibold text-foreground">
                Meals&apos; contribution
              </h2>
              <MealStackedBar summary={daily.calorie_summary} />
            </div>

            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-2">
              <h2 className="text-sm font-semibold text-foreground">
                Micronutrients (% of target)
              </h2>
              <MicroRadarChart points={daily.micro_radar} />
            </div>
          </div>

          {/* Food group checklist */}
          <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3">
            <h2 className="text-sm font-semibold text-foreground">
              Daily food group checklist
            </h2>
            <div className="flex flex-wrap gap-2">
              {daily.food_group_checklist.map((fg) => (
                <div
                  key={fg.key}
                  className={cn(
                    'inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium',
                    fg.present
                      ? 'border-emerald-300 bg-emerald-50 text-emerald-800'
                      : 'border-border bg-muted/40 text-muted-foreground'
                  )}
                >
                  <CheckCircle2
                    className={cn(
                      'w-3.5 h-3.5',
                      fg.present ? 'text-emerald-600' : 'text-muted-foreground/40'
                    )}
                  />
                  {fg.label}
                </div>
              ))}
            </div>
          </div>

          {/* DAILY TABLE */}
          <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-base font-bold text-foreground">
                Daily Nutrition Table ({daily.logged_meals_count} meal
                {daily.logged_meals_count !== 1 ? 's' : ''} logged)
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="bg-muted/60 text-muted-foreground">
                  <tr>
                    <th className="text-left px-3 py-2 font-medium">Nutrient</th>
                    <th className="text-right px-2 py-2 font-medium">Breakfast</th>
                    <th className="text-right px-2 py-2 font-medium">Lunch</th>
                    <th className="text-right px-2 py-2 font-medium">Snacks</th>
                    <th className="text-right px-2 py-2 font-medium">Dinner</th>
                    <th className="text-right px-2 py-2 font-medium">Total Today</th>
                    <th className="text-right px-2 py-2 font-medium">Daily Target</th>
                    <th className="text-left px-3 py-2 font-medium w-36">% of Target</th>
                    <th className="text-center px-2 py-2 font-medium">Status</th>
                    <th className="text-right px-3 py-2 font-medium">Data Basis</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {daily.rows.map((r) => {
                    const sm = STATUS_META[r.status];
                    const Icon = sm.icon;
                    return (
                      <tr key={r.key} className="hover:bg-muted/20">
                        <td className="px-3 py-2 font-medium text-foreground">
                          {r.label} ({r.unit})
                        </td>
                        <td className="px-2 py-2 text-right tabular-nums text-muted-foreground">
                          {r.breakfast}
                        </td>
                        <td className="px-2 py-2 text-right tabular-nums text-muted-foreground">
                          {r.lunch}
                        </td>
                        <td className="px-2 py-2 text-right tabular-nums text-muted-foreground">
                          {r.snacks}
                        </td>
                        <td className="px-2 py-2 text-right tabular-nums text-muted-foreground">
                          {r.dinner}
                        </td>
                        <td className="px-2 py-2 text-right tabular-nums font-semibold text-foreground">
                          {r.total_today}
                        </td>
                        <td className="px-2 py-2 text-right tabular-nums text-muted-foreground">
                          {r.daily_target}
                        </td>
                        <td className="px-3 py-2">
                          <div className="flex items-center gap-2">
                            <div className="flex-1 h-1.5 rounded-full bg-muted overflow-hidden">
                              <div
                                className="h-full rounded-full bg-teal-600"
                                style={{ width: `${Math.min(100, r.pct_of_target)}%` }}
                              />
                            </div>
                            <span className="tabular-nums w-10 text-right font-medium">
                              {r.pct_of_target}%
                            </span>
                          </div>
                        </td>
                        <td className="px-2 py-2 text-center">
                          <Badge
                            variant="outline"
                            className={cn(
                              'inline-flex items-center gap-1 text-[10px] border',
                              sm.className
                            )}
                          >
                            <Icon className="w-3 h-3" />
                            {sm.label}
                          </Badge>
                        </td>
                        <td className="px-3 py-2 text-right tabular-nums text-muted-foreground">
                          {r.total_today > 0
                            ? `${r.confirmed_pct}% conf / ${r.estimated_pct}% est`
                            : '—'}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* WHAT'S MISSING & EXCESS */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3">
              <h2 className="text-base font-bold text-foreground">
                What&apos;s Missing (&lt;80% of target)
              </h2>
              {daily.whats_missing.length === 0 ? (
                <p className="text-sm text-emerald-700">
                  All tracked nutrients are at or above 80% of today&apos;s target!
                </p>
              ) : (
                <ul className="space-y-3">
                  {daily.whats_missing.slice(0, 6).map((gap) => (
                    <li
                      key={gap.key}
                      className="rounded-xl border border-border bg-muted/20 p-3.5 space-y-2 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-sm text-foreground">
                          {gap.gap_text}
                        </span>
                        <Badge variant="outline" className="text-[10px]">
                          {gap.pct_of_target}%
                        </Badge>
                      </div>
                      <p className="text-foreground">
                        <Info className="w-3.5 h-3.5 inline mr-1 text-primary" />
                        {gap.why_it_matters}
                      </p>
                      <p className="text-muted-foreground">
                        <strong>Common signs of low intake:</strong> {gap.low_intake_signs}.
                      </p>
                      {gap.suggestions.length > 0 && (
                        <div className="space-y-1">
                          <p className="font-medium text-foreground">
                            Food suggestions ({daily.diet_type.replace('_', '-')}):
                          </p>
                          <ul className="list-disc list-inside text-muted-foreground space-y-0.5">
                            {gap.suggestions.map((s) => (
                              <li key={s.food_name}>{s.summary}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      <p className="text-emerald-800 bg-emerald-50 border border-emerald-200 rounded px-2.5 py-1.5">
                        <Lightbulb className="w-3.5 h-3.5 inline mr-1" />
                        {gap.tip}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* EXCESS ITEMS */}
            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3 h-fit">
              <h2 className="text-base font-bold text-foreground">
                Excess Intake Alerts
              </h2>
              {daily.excess_items.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No nutrients exceed the recommended upper limits for {selectedDate}.
                </p>
              ) : (
                <ul className="space-y-2.5">
                  {daily.excess_items.map((ex) => (
                    <li
                      key={ex.key}
                      className="rounded-xl border border-rose-200 bg-rose-50/70 p-3.5 space-y-1.5 text-xs"
                    >
                      <div className="font-bold text-rose-900">
                        {ex.label}: {ex.total_today} {ex.unit} (limit {ex.upper_limit} {ex.unit},
                        +{ex.over_by} {ex.unit} over)
                      </div>
                      <p className="text-rose-800">
                        <strong>Swap suggestion:</strong> {ex.swap_suggestion}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </>
      ) : null}

      {/* WEEKLY VIEW */}
      <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-foreground">
              7-Day Weekly View &amp; Recurring Gaps
            </h2>
            <p className="text-xs text-muted-foreground">
              Only days with enough logged data (&ge;100 kcal) are counted toward gaps.
            </p>
          </div>
          {weekly && (
            <div className="flex items-center gap-2">
              <Badge variant="outline" className="text-xs">
                {weekly.included_days} of 7 days included
              </Badge>
              <Button variant="outline" size="sm" asChild className="h-7 gap-1 text-xs">
                <a href={weeklyExportUrl(selectedDate, 'csv')} download>
                  <Download className="w-3 h-3" />
                  Weekly CSV
                </a>
              </Button>
              <Button variant="outline" size="sm" asChild className="h-7 gap-1 text-xs">
                <a href={weeklyExportUrl(selectedDate, 'pdf')} download>
                  <Download className="w-3 h-3" />
                  Weekly PDF
                </a>
              </Button>
            </div>
          )}
        </div>

        {weeklyLoading ? (
          <p className="text-xs text-muted-foreground">Loading weekly summary…</p>
        ) : weekly ? (
          <>
            {weekly.recurring_gaps.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 space-y-1.5">
                <p className="text-xs font-semibold text-amber-900">
                  Recurring gaps (low on 4+ of the last 7 days):
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {weekly.recurring_gaps.map((rg) => (
                    <Badge
                      key={rg.key}
                      variant="outline"
                      className="bg-white border-amber-300 text-amber-900 text-xs"
                    >
                      {rg.label} ({rg.low_days}/{rg.included_days} days)
                    </Badge>
                  ))}
                </div>
              </div>
            )}

            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="bg-muted/60 text-muted-foreground">
                  <tr>
                    <th className="text-left px-3 py-2 font-medium">Date</th>
                    <th className="text-right px-2 py-2 font-medium">Calories</th>
                    <th className="text-center px-2 py-2 font-medium">Protein</th>
                    <th className="text-center px-2 py-2 font-medium">Fibre</th>
                    <th className="text-center px-2 py-2 font-medium">Iron</th>
                    <th className="text-center px-2 py-2 font-medium">Calcium</th>
                    <th className="text-center px-2 py-2 font-medium">Vit C</th>
                    <th className="text-center px-2 py-2 font-medium">Vit D</th>
                    <th className="text-right px-3 py-2 font-medium">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {weekly.days.map((d) => (
                    <tr key={d.date}>
                      <td className="px-3 py-2 font-medium text-foreground">{d.date}</td>
                      <td className="px-2 py-2 text-right tabular-nums">
                        {d.enough_data ? `${Math.round(d.total_kcal)} kcal` : '—'}
                      </td>
                      {[
                        'protein_g',
                        'fibre_g',
                        'iron_mg',
                        'calcium_mg',
                        'vitamin_c_mg',
                        'vitamin_d_ug',
                      ].map((k) => {
                        const pct = d.pct_by_nutrient[k];
                        return (
                          <td key={k} className="px-2 py-2 text-center">
                            {d.enough_data && pct != null ? (
                              <span
                                className={cn(
                                  'inline-block rounded px-1.5 py-0.5 tabular-nums font-medium',
                                  heatCellClass(pct)
                                )}
                              >
                                {pct}%
                              </span>
                            ) : (
                              <span className="text-muted-foreground">—</span>
                            )}
                          </td>
                        );
                      })}
                      <td className="px-3 py-2 text-right">
                        {!d.enough_data ? (
                          <span className="text-muted-foreground">Insufficient data</span>
                        ) : d.has_uncalibrated_meals ? (
                          <Badge
                            variant="outline"
                            className="text-[10px] border-amber-300 bg-amber-50 text-amber-800"
                          >
                            Uncalibrated meal
                          </Badge>
                        ) : (
                          <span className="text-emerald-700">OK</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : null}
      </div>
    </div>
  );
}
