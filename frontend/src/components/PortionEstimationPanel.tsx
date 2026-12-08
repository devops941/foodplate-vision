import { useEffect, useState } from 'react';
import {
  Scale,
  Ruler,
  Crosshair,
  Calculator,
  Loader2,
  Info,
  RotateCcw,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ConfidenceBadge } from '@/components/ConfidenceBadge';
import { EstimatedValue } from '@/components/EstimatedValue';
import { useEstimatePortion } from '@/hooks/useEstimatePortion';
import { cn } from '@/lib/utils';
import type {
  CalibrationConfig,
  CalibrationMode,
  ImageRecord,
  ManualPortionUnit,
  ManualQuantityOverride,
  PortionEstimateResult,
  ReferenceObjectType,
  Region,
} from '@/types';

interface PortionEstimationPanelProps {
  record: ImageRecord;
  regions: Region[];
  referenceBbox: [number, number, number, number] | null;
  isMarkingReference: boolean;
  onStartMarkReference: () => void;
  onClearReferenceBbox: () => void;
}

const PLATE_PRESETS = [24, 26, 28];
const MANUAL_UNITS: ManualPortionUnit[] = [
  'g',
  'ml',
  'pieces',
  'cups',
  'katori',
  'serving',
];

const REFERENCE_OPTIONS: {
  value: ReferenceObjectType;
  label: string;
  dims: string;
}[] = [
  { value: 'coin', label: 'Coin', dims: '25 mm diameter' },
  { value: 'credit_card', label: 'Credit Card', dims: '85.6 × 54 mm' },
  { value: 'spoon', label: 'Spoon', dims: '160 mm length' },
];

export function PortionEstimationPanel({
  record,
  regions,
  referenceBbox,
  isMarkingReference,
  onStartMarkReference,
  onClearReferenceBbox,
}: PortionEstimationPanelProps) {
  const saved = record.portion_estimate ?? null;

  const [mode, setMode] = useState<CalibrationMode>(
    saved?.calibration.mode ?? 'plate_diameter'
  );
  const [plateCm, setPlateCm] = useState<number>(
    saved?.calibration.plate_diameter_cm ?? 26
  );
  const [customPlateCm, setCustomPlateCm] = useState<string>(
    String(saved?.calibration.plate_diameter_cm ?? 26)
  );
  const [refType, setRefType] = useState<ReferenceObjectType>(
    saved?.calibration.reference_type ?? 'credit_card'
  );

  // Per-region manual overrides
  const [overrides, setOverrides] = useState<Record<number, ManualQuantityOverride>>(() => {
    const initial: Record<number, ManualQuantityOverride> = {};
    for (const it of saved?.items ?? []) {
      if (it.manual_override) {
        initial[it.region_id] = it.manual_override;
      }
    }
    return initial;
  });

  // Draft inputs for manual quantity per region
  const [draftQty, setDraftQty] = useState<Record<number, string>>({});
  const [draftUnit, setDraftUnit] = useState<Record<number, ManualPortionUnit>>({});

  const [localEstimate, setLocalEstimate] = useState<PortionEstimateResult | null>(saved);

  useEffect(() => {
    if (record.portion_estimate) {
      setLocalEstimate(record.portion_estimate);
    }
  }, [record.portion_estimate]);

  const estimateMutation = useEstimatePortion();

  function buildCalibration(): CalibrationConfig {
    return {
      mode,
      plate_diameter_cm: plateCm > 0 ? plateCm : 26,
      reference_type: mode === 'reference_object' ? refType : null,
      reference_bbox: mode === 'reference_object' ? referenceBbox : null,
    };
  }

  function handleEstimate(nextOverrides: Record<number, ManualQuantityOverride> = overrides) {
    estimateMutation.mutate(
      {
        id: record.id,
        payload: {
          calibration: buildCalibration(),
          manual_overrides: nextOverrides,
        },
      },
      {
        onSuccess: (res) => setLocalEstimate(res),
      }
    );
  }

  function applyManualOverride(regionId: number) {
    const raw = draftQty[regionId];
    const qty = parseFloat(raw ?? '');
    if (Number.isNaN(qty) || qty <= 0) return;
    const unit = draftUnit[regionId] ?? 'g';
    const next = { ...overrides, [regionId]: { quantity: qty, unit } };
    setOverrides(next);
    handleEstimate(next);
  }

  function clearManualOverride(regionId: number) {
    const next = { ...overrides };
    delete next[regionId];
    setOverrides(next);
    handleEstimate(next);
  }

  const estimate = localEstimate;

  return (
    <div className="rounded-xl border border-border bg-muted/20 p-4 space-y-4">
      {/* Header */}
      <div className="flex flex-wrap items-center gap-2">
        <Scale className="w-4 h-4 text-primary" aria-hidden="true" />
        <h3 className="text-sm font-semibold text-foreground">
          Portion estimation &amp; calibration
        </h3>
        <ConfidenceBadge kind="ESTIMATED" size="sm" />
        <span className="ml-auto">
          <Button
            type="button"
            size="sm"
            onClick={() => handleEstimate()}
            disabled={estimateMutation.isPending || regions.length === 0}
            className="h-8 gap-1.5"
          >
            {estimateMutation.isPending ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Calculator className="w-3.5 h-3.5" />
            )}
            {estimate ? 'Recalculate portions' : 'Estimate portions'}
          </Button>
        </span>
      </div>

      {/* Calibration mode selector */}
      <div className="grid gap-3 sm:grid-cols-3">
        <button
          type="button"
          onClick={() => setMode('plate_diameter')}
          className={cn(
            'rounded-lg border p-3 text-left transition-colors',
            mode === 'plate_diameter'
              ? 'border-primary bg-primary/5 ring-1 ring-primary'
              : 'border-border bg-card hover:bg-muted/40'
          )}
        >
          <div className="flex items-center gap-1.5 font-medium text-xs text-foreground">
            <Ruler className="w-3.5 h-3.5 text-primary" />
            Plate diameter
          </div>
          <p className="mt-1 text-[11px] text-muted-foreground">
            Preset 24 / 26 / 28 cm or custom
          </p>
        </button>

        <button
          type="button"
          onClick={() => setMode('reference_object')}
          className={cn(
            'rounded-lg border p-3 text-left transition-colors',
            mode === 'reference_object'
              ? 'border-primary bg-primary/5 ring-1 ring-primary'
              : 'border-border bg-card hover:bg-muted/40'
          )}
        >
          <div className="flex items-center gap-1.5 font-medium text-xs text-foreground">
            <Crosshair className="w-3.5 h-3.5 text-cyan-600" />
            Reference object
          </div>
          <p className="mt-1 text-[11px] text-muted-foreground">
            Coin, credit card (85.6×54 mm), spoon
          </p>
        </button>

        <button
          type="button"
          onClick={() => setMode('manual')}
          className={cn(
            'rounded-lg border p-3 text-left transition-colors',
            mode === 'manual'
              ? 'border-primary bg-primary/5 ring-1 ring-primary'
              : 'border-border bg-card hover:bg-muted/40'
          )}
        >
          <div className="flex items-center gap-1.5 font-medium text-xs text-foreground">
            <Calculator className="w-3.5 h-3.5 text-emerald-600" />
            Manual quantity
          </div>
          <p className="mt-1 text-[11px] text-muted-foreground">
            g, ml, pieces, cups, katori, serving
          </p>
        </button>
      </div>

      {/* Mode-specific calibration controls */}
      {mode === 'plate_diameter' && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border bg-card px-3 py-2.5">
          <span className="text-xs font-medium text-muted-foreground mr-1">
            Plate diameter:
          </span>
          {PLATE_PRESETS.map((preset) => (
            <Button
              key={preset}
              type="button"
              size="sm"
              variant={plateCm === preset ? 'default' : 'outline'}
              onClick={() => {
                setPlateCm(preset);
                setCustomPlateCm(String(preset));
              }}
              className="h-7 px-2.5 text-xs"
            >
              {preset} cm
            </Button>
          ))}
          <div className="flex items-center gap-1.5 ml-2">
            <label htmlFor="custom-plate-cm" className="text-xs text-muted-foreground">
              Custom:
            </label>
            <input
              id="custom-plate-cm"
              type="number"
              min="10"
              max="60"
              step="0.5"
              value={customPlateCm}
              onChange={(e) => {
                setCustomPlateCm(e.target.value);
                const val = parseFloat(e.target.value);
                if (val > 0) setPlateCm(val);
              }}
              className="w-16 h-7 px-2 text-xs rounded border border-input bg-background tabular-nums"
            />
            <span className="text-xs text-muted-foreground">cm</span>
          </div>
        </div>
      )}

      {mode === 'reference_object' && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-border bg-card px-3 py-2.5">
          <span className="text-xs font-medium text-muted-foreground">Object:</span>
          <select
            value={refType}
            onChange={(e) => setRefType(e.target.value as ReferenceObjectType)}
            aria-label="Reference object type"
            className="h-7 px-2 text-xs rounded border border-input bg-background text-foreground"
          >
            {REFERENCE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label} ({opt.dims})
              </option>
            ))}
          </select>

          <Button
            type="button"
            size="sm"
            variant={isMarkingReference ? 'default' : 'outline'}
            onClick={onStartMarkReference}
            className="h-7 gap-1.5 text-xs"
          >
            <Crosshair className="w-3.5 h-3.5" />
            {isMarkingReference
              ? 'Drag box on image…'
              : referenceBbox
              ? 'Re-mark on image'
              : 'Mark on image'}
          </Button>

          {referenceBbox && (
            <div className="flex items-center gap-1.5 text-xs text-cyan-700">
              <span>
                Box: {Math.abs(referenceBbox[2] - referenceBbox[0])}×
                {Math.abs(referenceBbox[3] - referenceBbox[1])} px
              </span>
              <button
                type="button"
                onClick={onClearReferenceBbox}
                className="text-muted-foreground hover:text-destructive underline"
              >
                Clear
              </button>
            </div>
          )}
        </div>
      )}

      {/* Results list */}
      {regions.length === 0 ? (
        <p className="text-xs text-muted-foreground">
          Add or detect plate regions above to estimate portion sizes.
        </p>
      ) : !estimate ? (
        <p className="text-xs text-muted-foreground">
          Click <span className="font-medium text-foreground">Estimate portions</span> to
          compute calibrated weights/servings, uncertainty ranges, and formulas.
        </p>
      ) : (
        <div className="space-y-3">
          {/* Summary bar */}
          <div className="flex flex-wrap items-center gap-3 rounded-lg border border-border bg-card px-3 py-2 text-xs">
            {estimate.px_per_cm != null && (
              <span className="text-muted-foreground">
                Scale: <strong className="text-foreground">{estimate.px_per_cm} px/cm</strong>
              </span>
            )}
            {estimate.total_grams != null && (
              <span className="text-muted-foreground">
                Total estimated weight:{' '}
                <strong className="text-foreground tabular-nums">
                  ~{estimate.total_grams} g
                </strong>{' '}
                <span className="tabular-nums">
                  ({estimate.total_grams_min}–{estimate.total_grams_max} g)
                </span>
              </span>
            )}
          </div>

          {/* Per-item estimates */}
          <ul className="space-y-2" role="list">
            {estimate.items.map((item) => {
              const hasOverride = Boolean(overrides[item.region_id]);
              return (
                <li
                  key={item.region_id}
                  className="rounded-lg border border-border bg-card p-3 space-y-2"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-sm text-foreground">
                      {item.label}
                    </span>
                    <Badge variant="outline" className="text-[10px] capitalize">
                      {item.shape_category.replace('_', ' ')}
                    </Badge>

                    {/* Primary value + uncertainty range */}
                    <div className="ml-auto flex items-center gap-2 text-sm">
                      {item.grams != null ? (
                        <span className="font-bold text-foreground tabular-nums">
                          <EstimatedValue
                            value={`${item.grams} g`}
                            estimated={!hasOverride}
                            basis={item.formula}
                          />{' '}
                          <span className="text-xs font-normal text-muted-foreground">
                            ({item.grams_min}–{item.grams_max} g, &plusmn;{item.uncertainty_pct}%)
                          </span>
                        </span>
                      ) : (
                        <span className="font-bold text-foreground tabular-nums">
                          <EstimatedValue
                            value={`${item.servings} serving${item.servings !== 1 ? 's' : ''}`}
                            estimated={!hasOverride}
                            basis={item.formula}
                          />{' '}
                          <span className="text-xs font-normal text-muted-foreground">
                            ({item.servings_min}–{item.servings_max}, &plusmn;{item.uncertainty_pct}%)
                          </span>
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Formula & assumptions */}
                  <div className="flex items-start gap-1.5 text-xs text-muted-foreground bg-muted/40 rounded px-2.5 py-1.5">
                    <Info className="w-3.5 h-3.5 mt-0.5 shrink-0 text-primary" />
                    <span>{item.formula}</span>
                  </div>

                  {/* Per-item manual quantity override */}
                  <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                    <span className="text-[11px] text-muted-foreground">
                      Manual override:
                    </span>
                    <input
                      type="number"
                      min="0.1"
                      step="0.5"
                      placeholder={
                        hasOverride
                          ? String(overrides[item.region_id].quantity)
                          : 'Qty'
                      }
                      value={draftQty[item.region_id] ?? ''}
                      onChange={(e) =>
                        setDraftQty((prev) => ({
                          ...prev,
                          [item.region_id]: e.target.value,
                        }))
                      }
                      aria-label={`Manual quantity for ${item.label}`}
                      className="w-16 h-7 px-1.5 text-xs rounded border border-input bg-background tabular-nums"
                    />
                    <select
                      value={
                        draftUnit[item.region_id] ??
                        overrides[item.region_id]?.unit ??
                        'g'
                      }
                      onChange={(e) =>
                        setDraftUnit((prev) => ({
                          ...prev,
                          [item.region_id]: e.target.value as ManualPortionUnit,
                        }))
                      }
                      aria-label={`Manual unit for ${item.label}`}
                      className="h-7 px-1.5 text-xs rounded border border-input bg-background"
                    >
                      {MANUAL_UNITS.map((u) => (
                        <option key={u} value={u}>
                          {u}
                        </option>
                      ))}
                    </select>
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      onClick={() => applyManualOverride(item.region_id)}
                      className="h-7 px-2 text-xs"
                    >
                      Apply
                    </Button>
                    {hasOverride && (
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        onClick={() => clearManualOverride(item.region_id)}
                        className="h-7 px-2 text-xs gap-1 text-muted-foreground"
                      >
                        <RotateCcw className="w-3 h-3" />
                        Reset
                      </Button>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}

export default PortionEstimationPanel;
