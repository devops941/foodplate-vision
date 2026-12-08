import { useEffect, useState } from 'react';
import {
  Apple,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  Loader2,
  Sparkles,
  XCircle,
} from 'lucide-react';
import { mealExportUrl } from '@/api/images';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ConfidenceBadge } from '@/components/ConfidenceBadge';
import { EstimatedValue } from '@/components/EstimatedValue';
import { MacroDonutChart } from '@/components/MacroDonutChart';
import { useAnalyzeNutrition } from '@/hooks/useAnalyzeNutrition';
import { cn } from '@/lib/utils';
import type {
  ImageRecord,
  NutrientEntry,
  NutritionAnalysisResult,
  NutritionLevel,
} from '@/types';

interface NutritionAnalysisPanelProps {
  record: ImageRecord;
  hasItems: boolean;
}

const LEVEL_STYLES: Record<NutritionLevel, { label: string; className: string }> = {
  low: {
    label: 'Low',
    className: 'bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950/50 dark:text-amber-300',
  },
  adequate: {
    label: 'Adequate',
    className: 'bg-emerald-100 text-emerald-800 border-emerald-300 dark:bg-emerald-950/50 dark:text-emerald-300',
  },
  high: {
    label: 'High',
    className: 'bg-sky-100 text-sky-800 border-sky-300 dark:bg-sky-950/50 dark:text-sky-300',
  },
  excess: {
    label: 'Excess',
    className: 'bg-purple-100 text-purple-800 border-purple-300 dark:bg-purple-950/50 dark:text-purple-300',
  },
};

function NutrientTable({
  nutrients,
  isEstimated,
}: {
  nutrients: NutrientEntry[];
  isEstimated: boolean;
}) {
  return (
    <div className="overflow-x-auto rounded-lg border border-border bg-card">
      <table className="w-full text-xs">
        <thead className="bg-muted/50 text-muted-foreground">
          <tr>
            <th className="text-left font-medium px-3 py-2">Nutrient</th>
            <th className="text-right font-medium px-3 py-2">Amount (&plusmn; range)</th>
            <th className="text-right font-medium px-3 py-2">Meal target</th>
            <th className="text-right font-medium px-3 py-2">Nutrition level</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {nutrients.map((n) => {
            const lvl = LEVEL_STYLES[n.level];
            return (
              <tr key={n.key} className="hover:bg-muted/20">
                <td className="px-3 py-2 font-medium text-foreground">{n.label}</td>
                <td className="px-3 py-2 text-right tabular-nums">
                  <span className="font-semibold text-foreground">
                    <EstimatedValue
                      value={`${n.value} ${n.unit}`}
                      estimated={isEstimated}
                      basis={`Derived from ${isEstimated ? 'estimated' : 'confirmed'} portion weights (± range: ${n.min_value}–${n.max_value} ${n.unit})`}
                    />
                  </span>
                  <span className="block text-[10px] text-muted-foreground">
                    {n.min_value}–{n.max_value} {n.unit}
                  </span>
                </td>
                <td className="px-3 py-2 text-right tabular-nums text-muted-foreground">
                  {n.pct_of_meal_share}% of {n.meal_share_target} {n.unit}
                </td>
                <td className="px-3 py-2 text-right">
                  <Badge variant="outline" className={cn('text-[10px] border', lvl.className)}>
                    {lvl.label}
                  </Badge>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function NutritionAnalysisPanel({
  record,
  hasItems,
}: NutritionAnalysisPanelProps) {
  const [localAnalysis, setLocalAnalysis] = useState<NutritionAnalysisResult | null>(
    record.nutrition_analysis ?? null
  );
  const [activeTab, setActiveTab] = useState<string>('meal');
  const [showFullTable, setShowFullTable] = useState<boolean>(false);

  useEffect(() => {
    if (record.nutrition_analysis) {
      setLocalAnalysis(record.nutrition_analysis);
    }
  }, [record.nutrition_analysis]);

  const mutation = useAnalyzeNutrition();
  const analysis = localAnalysis;

  function handleAnalyze() {
    mutation.mutate(record.id, {
      onSuccess: (res) => {
        setLocalAnalysis(res);
        setActiveTab('meal');
      },
    });
  }

  const activeItem =
    activeTab === 'meal'
      ? null
      : analysis?.items.find((it) => it.item_id === activeTab) ?? null;

  return (
    <div className="rounded-xl border border-border bg-muted/20 p-4 space-y-4">
      {/* Header */}
      <div className="flex flex-wrap items-center gap-2">
        <Apple className="w-4 h-4 text-emerald-600" aria-hidden="true" />
        <h3 className="text-sm font-semibold text-foreground">Nutrition analysis</h3>
        {analysis && <ConfidenceBadge kind={analysis.confidence_label} size="sm" />}
        <span className="ml-auto flex flex-wrap items-center gap-1.5">
          {analysis && (
            <>
              <Button variant="outline" size="sm" asChild className="h-8 gap-1 text-xs">
                <a href={mealExportUrl(record.id, 'csv')} download>
                  <Download className="w-3.5 h-3.5" />
                  CSV
                </a>
              </Button>
              <Button variant="outline" size="sm" asChild className="h-8 gap-1 text-xs">
                <a href={mealExportUrl(record.id, 'pdf')} download>
                  <Download className="w-3.5 h-3.5" />
                  PDF
                </a>
              </Button>
            </>
          )}
          <Button
            type="button"
            size="sm"
            onClick={handleAnalyze}
            disabled={mutation.isPending || !hasItems}
            className="h-8 gap-1.5"
          >
            {mutation.isPending ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Sparkles className="w-3.5 h-3.5" />
            )}
            {analysis ? 'Recalculate nutrition' : 'Analyze nutrition'}
          </Button>
        </span>
      </div>

      {!hasItems ? (
        <p className="text-xs text-muted-foreground">
          Add or detect plate items and hidden ingredients above to run nutrition analysis.
        </p>
      ) : !analysis ? (
        <p className="text-xs text-muted-foreground">
          Click <span className="font-medium text-foreground">Analyze nutrition</span> to
          compute the 19-nutrient breakdown, macro split, meal-share levels, and plate
          balance score.
        </p>
      ) : (
        <div className="space-y-4">
          {/* Protein / Carbs / Fibre Availability Check (Yes / Missing) */}
          {(() => {
            const nutMap = Object.fromEntries(
              (activeItem ? activeItem.nutrients : analysis.meal_nutrients).map((n) => [
                n.key,
                n.value,
              ])
            );
            const checks =
              !activeItem && analysis.macro_availability && analysis.macro_availability.length > 0
                ? analysis.macro_availability
                : [
                    {
                      key: 'protein_g',
                      label: 'Protein',
                      grams: Math.round((nutMap['protein_g'] ?? 0) * 10) / 10,
                      threshold_g: activeItem ? 2.0 : 8.0,
                      available: (nutMap['protein_g'] ?? 0) >= (activeItem ? 2.0 : 8.0),
                      status: (nutMap['protein_g'] ?? 0) >= (activeItem ? 2.0 : 8.0) ? 'Yes' : 'Missing',
                    },
                    {
                      key: 'carbohydrate_g',
                      label: 'Carbs',
                      grams: Math.round((nutMap['carbohydrate_g'] ?? 0) * 10) / 10,
                      threshold_g: activeItem ? 5.0 : 15.0,
                      available: (nutMap['carbohydrate_g'] ?? 0) >= (activeItem ? 5.0 : 15.0),
                      status:
                        (nutMap['carbohydrate_g'] ?? 0) >= (activeItem ? 5.0 : 15.0)
                          ? 'Yes'
                          : 'Missing',
                    },
                    {
                      key: 'fibre_g',
                      label: 'Fibre',
                      grams: Math.round((nutMap['fibre_g'] ?? 0) * 10) / 10,
                      threshold_g: activeItem ? 1.0 : 3.0,
                      available: (nutMap['fibre_g'] ?? 0) >= (activeItem ? 1.0 : 3.0),
                      status: (nutMap['fibre_g'] ?? 0) >= (activeItem ? 1.0 : 3.0) ? 'Yes' : 'Missing',
                    },
                  ];
            const missingList = checks.filter((c) => !c.available).map((c) => c.label);

            return (
              <div className="rounded-lg border border-border bg-card p-3.5 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-foreground">
                    Key Nutrients Check (Protein, Carbs, Fibre)
                  </span>
                  {missingList.length === 0 ? (
                    <Badge
                      variant="outline"
                      className="text-[11px] bg-emerald-100 text-emerald-800 border-emerald-300"
                    >
                      All 3 present: Yes
                    </Badge>
                  ) : (
                    <Badge
                      variant="outline"
                      className="text-[11px] bg-red-100 text-red-800 border-red-300"
                    >
                      Missing: {missingList.join(', ')}
                    </Badge>
                  )}
                </div>

                <div className="grid grid-cols-3 gap-2.5">
                  {checks.map((c) => (
                    <div
                      key={c.key}
                      className={cn(
                        'rounded-lg border px-3 py-2 flex items-center justify-between gap-1.5',
                        c.available
                          ? 'border-emerald-200 bg-emerald-50/70 dark:bg-emerald-950/30'
                          : 'border-red-200 bg-red-50/70 dark:bg-red-950/30'
                      )}
                    >
                      <div>
                        <p className="text-xs font-semibold text-foreground">{c.label}</p>
                        <p className="text-[11px] text-muted-foreground tabular-nums">
                          {c.grams} g
                        </p>
                      </div>
                      <span
                        className={cn(
                          'inline-flex items-center gap-1 text-xs font-bold',
                          c.available ? 'text-emerald-700' : 'text-red-700'
                        )}
                      >
                        {c.available ? (
                          <CheckCircle2 className="w-3.5 h-3.5" />
                        ) : (
                          <XCircle className="w-3.5 h-3.5" />
                        )}
                        {c.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })()}

          {/* Top summary grid: Macro Donut + Plate Balance Score */}
          <div className="grid gap-4 grid-cols-1">
            {/* Macro split donut */}
            <div className="rounded-lg border border-border bg-card p-3.5 space-y-2.5 overflow-hidden">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-foreground">
                  {activeItem ? `${activeItem.label} — Macro split` : 'Meal macro split (% kcal)'}
                </span>
                {activeItem ? (
                  <ConfidenceBadge kind={activeItem.confidence_label} size="sm" />
                ) : (
                  analysis.total_grams != null && (
                    <span className="text-xs text-muted-foreground tabular-nums">
                      Total: {analysis.total_grams} g
                    </span>
                  )
                )}
              </div>
              <MacroDonutChart
                macroSplit={activeItem ? activeItem.macro_split : analysis.macro_split}
              />
            </div>

            {/* Plate balance score */}
            <div className="rounded-lg border border-border bg-card p-3.5 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-foreground">
                  Plate balance score
                </span>
                <span className="text-base font-bold text-foreground tabular-nums">
                  {analysis.plate_balance.score}
                  <span className="text-xs font-normal text-muted-foreground"> / 100</span>
                </span>
              </div>
              <div className="h-2 w-full rounded-full bg-muted overflow-hidden">
                <div
                  className={cn(
                    'h-full rounded-full transition-all',
                    analysis.plate_balance.score >= 70
                      ? 'bg-emerald-500'
                      : analysis.plate_balance.score >= 45
                      ? 'bg-amber-500'
                      : 'bg-rose-500'
                  )}
                  style={{ width: `${analysis.plate_balance.score}%` }}
                />
              </div>
              <ul className="space-y-1 text-[11px]">
                {analysis.plate_balance.breakdown.map((b) => (
                  <li key={b.key} className="flex items-center justify-between gap-2">
                    <span className="text-foreground font-medium">{b.label}</span>
                    <span className="text-muted-foreground truncate flex-1 text-right">
                      {b.detail}
                    </span>
                    <span className="font-semibold text-foreground tabular-nums shrink-0">
                      {b.points}/{b.max_points}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Per-meal / per-item tabs */}
          <div className="flex flex-wrap items-center gap-1.5">
            <Button
              type="button"
              size="sm"
              variant={activeTab === 'meal' ? 'default' : 'outline'}
              onClick={() => setActiveTab('meal')}
              className="h-7 text-xs"
            >
              Meal total
            </Button>
            {analysis.items.map((it) => (
              <Button
                key={it.item_id}
                type="button"
                size="sm"
                variant={activeTab === it.item_id ? 'default' : 'outline'}
                onClick={() => setActiveTab(it.item_id)}
                className="h-7 text-xs gap-1"
              >
                <span>{it.label}</span>
                {it.grams_used != null && (
                  <span className="opacity-75 tabular-nums">({it.grams_used} g)</span>
                )}
              </Button>
            ))}
          </div>

          {/* Active item metadata */}
          {activeItem && (
            <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground px-1">
              <ConfidenceBadge kind={activeItem.confidence_label} size="sm" />
              {activeItem.food_source && activeItem.food_code && (
                <span>
                  Source: <strong className="text-foreground">{activeItem.food_source}</strong>{' '}
                  ({activeItem.food_code})
                </span>
              )}
              {activeItem.grams_used != null ? (
                <span>
                  Portion: <strong className="text-foreground">{activeItem.grams_used} g</strong>{' '}
                  (&plusmn;{activeItem.uncertainty_pct}%)
                </span>
              ) : (
                <span className="text-amber-700 font-medium">
                  Uncalibrated portion (no gram weight)
                </span>
              )}
            </div>
          )}

          {/* Collapsible 19-nutrient table (keeps view focused on Protein/Carbs/Fibre by default) */}
          <div className="pt-1">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setShowFullTable((v) => !v)}
              className="h-7 px-2 text-xs text-muted-foreground gap-1"
            >
              {showFullTable ? (
                <>
                  <ChevronUp className="w-3.5 h-3.5" />
                  Hide detailed 19-nutrient breakdown
                </>
              ) : (
                <>
                  <ChevronDown className="w-3.5 h-3.5" />
                  Show detailed 19-nutrient breakdown
                </>
              )}
            </Button>
          </div>

          {showFullTable && (
            <NutrientTable
              nutrients={activeItem ? activeItem.nutrients : analysis.meal_nutrients}
              isEstimated={
                (activeItem ? activeItem.confidence_label : analysis.confidence_label) !== 'CONFIRMED'
              }
            />
          )}
        </div>
      )}
    </div>
  );
}

export default NutritionAnalysisPanel;
