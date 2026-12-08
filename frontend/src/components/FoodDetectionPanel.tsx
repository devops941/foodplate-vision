import { useEffect, useState } from 'react';
import {
  Loader2,
  ScanSearch,
  RefreshCw,
  MousePointer,
  Pentagon,
  Paintbrush,
  CheckCircle2,
  X,
  Download,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { ConfidenceBadge } from '@/components/ConfidenceBadge';
import { MaskOverlay, type DrawMode } from '@/components/MaskOverlay';
import { RegionList } from '@/components/RegionList';
import { HiddenIngredientsSection } from '@/components/HiddenIngredientsSection';
import { PortionEstimationPanel } from '@/components/PortionEstimationPanel';
import { NutritionAnalysisPanel } from '@/components/NutritionAnalysisPanel';
import { HealthBenefitsPanel } from '@/components/HealthBenefitsPanel';
import { FoodAutocomplete } from '@/components/FoodAutocomplete';
import { useDetect } from '@/hooks/useDetect';
import { useConfirmIngredients } from '@/hooks/useConfirmIngredients';
import { useAnalyzeNutrition } from '@/hooks/useAnalyzeNutrition';
import { imageFileUrl, mealExportUrl } from '@/api/images';
import { cn } from '@/lib/utils';
import { convexHull, polygonArea, polygonBbox, type Point } from '@/lib/geometry';
import type {
  DetectionResult,
  FoodSearchItem,
  HiddenIngredient,
  ImageRecord,
  Region,
} from '@/types';

interface FoodDetectionPanelProps {
  record: ImageRecord;
}

export function FoodDetectionPanel({ record }: FoodDetectionPanelProps) {
  const [hoveredId, setHoveredId] = useState<number | null>(null);
  const [workspaceTab, setWorkspaceTab] = useState<'items' | 'portions' | 'nutrition' | 'summary'>('items');
  const [drawMode, setDrawMode] = useState<DrawMode>('select');
  const [brushRadius, setBrushRadius] = useState<number>(24);
  const [pendingPolygon, setPendingPolygon] = useState<Point[] | null>(null);
  const [referenceBbox, setReferenceBbox] = useState<[number, number, number, number] | null>(
    record.portion_estimate?.calibration.reference_bbox ?? null
  );

  // Local state synced with record so edits feel instant and persist immediately
  const [localResult, setLocalResult] = useState<DetectionResult | null>(
    record.detection ?? null
  );
  const [hiddenIngredients, setHiddenIngredients] = useState<HiddenIngredient[]>(
    record.hidden_ingredients ?? []
  );

  useEffect(() => {
    setLocalResult(record.detection ?? null);
  }, [record.detection]);

  useEffect(() => {
    setHiddenIngredients(record.hidden_ingredients ?? []);
  }, [record.hidden_ingredients]);

  const detect = useDetect();
  const confirmMutation = useConfirmIngredients();
  const nutritionMutation = useAnalyzeNutrition();

  const det: DetectionResult | null = localResult ?? record.detection ?? null;
  const regions: Region[] = det?.regions ?? [];
  const imgW = det?.image_width ?? record.width;
  const imgH = det?.image_height ?? record.height;

  function persist(nextRegions: Region[], nextHidden: HiddenIngredient[], silent = true) {
    // Update local detection state immediately
    setLocalResult((prev) =>
      prev
        ? { ...prev, regions: nextRegions }
        : {
            backend: 'manual',
            model: 'manual',
            threshold: 0.5,
            image_width: record.width,
            image_height: record.height,
            basis: 'user_confirmed',
            created_at: new Date().toISOString(),
            regions: nextRegions,
          }
    );
    setHiddenIngredients(nextHidden);

    confirmMutation.mutate({
      id: record.id,
      payload: {
        regions: nextRegions,
        hidden_ingredients: nextHidden,
      },
      silent,
    });
  }

  function nextRegionId(current: Region[]): number {
    if (current.length === 0) return 1;
    return Math.max(...current.map((r) => r.id)) + 1;
  }

  function handleDetect() {
    setDrawMode('select');
    setPendingPolygon(null);
    detect.mutate(
      { id: record.id },
      {
        onSuccess: (result) => {
          setLocalResult(result);
        },
      }
    );
  }

  function handleRenameRegion(id: number, item: FoodSearchItem) {
    const nextRegions = regions.map((r) => {
      if (r.id !== id) return r;
      return {
        ...r,
        label: item.display || item.name,
        color: item.color || r.color,
        needs_review: false,
        source: r.source === 'manually_added' ? ('manually_added' as const) : ('corrected' as const),
      };
    });
    persist(nextRegions, hiddenIngredients);
  }

  function handleRemoveRegion(id: number) {
    const nextRegions = regions.filter((r) => r.id !== id);
    if (hoveredId === id) setHoveredId(null);
    persist(nextRegions, hiddenIngredients);
  }

  function handleMergeRegions(ids: number[]) {
    const toMerge = regions.filter((r) => ids.includes(r.id));
    if (toMerge.length < 2) return;

    const primary = toMerge[0];
    const allPts: Point[] = [];
    for (const r of toMerge) {
      if (r.polygon.length >= 3) {
        for (const pt of r.polygon) {
          if (pt.length >= 2) allPts.push([pt[0], pt[1]]);
        }
      } else {
        const [x1, y1, x2, y2] = r.bbox;
        allPts.push([x1, y1], [x2, y1], [x2, y2], [x1, y2]);
      }
    }

    const mergedPolygon = convexHull(allPts);
    const mergedBbox = polygonBbox(mergedPolygon);
    const mergedArea = toMerge.reduce((sum, r) => sum + r.area_px, 0);

    const mergedRegion: Region = {
      ...primary,
      polygon: mergedPolygon,
      bbox: mergedBbox,
      area_px: mergedArea,
      needs_review: false,
      source: 'corrected',
    };

    const idSet = new Set(ids);
    const nextRegions = regions
      .map((r) => (r.id === primary.id ? mergedRegion : r))
      .filter((r) => r.id === primary.id || !idSet.has(r.id));

    persist(nextRegions, hiddenIngredients);
  }

  function handleAddManualItem(item: FoodSearchItem, polygon?: Point[]) {
    const pts: Point[] =
      polygon && polygon.length >= 3
        ? polygon
        : [
            [Math.round(imgW * 0.25), Math.round(imgH * 0.25)],
            [Math.round(imgW * 0.75), Math.round(imgH * 0.25)],
            [Math.round(imgW * 0.75), Math.round(imgH * 0.75)],
            [Math.round(imgW * 0.25), Math.round(imgH * 0.75)],
          ];

    const newRegion: Region = {
      id: nextRegionId(regions),
      label: item.display || item.name,
      confidence: 1.0,
      needs_review: false,
      bbox: polygonBbox(pts),
      polygon: pts,
      area_px: polygonArea(pts),
      color: item.color || '#6366F1',
      alternatives: [],
      source: 'manually_added',
    };

    persist([...regions, newRegion], hiddenIngredients);
  }

  function handleAddHidden(item: HiddenIngredient) {
    persist(regions, [...hiddenIngredients, item]);
  }

  function handleUpdateHidden(id: string, patch: Partial<HiddenIngredient>) {
    const nextHidden = hiddenIngredients.map((h) =>
      h.id === id ? { ...h, ...patch } : h
    );
    persist(regions, nextHidden);
  }

  function handleRemoveHidden(id: string) {
    const nextHidden = hiddenIngredients.filter((h) => h.id !== id);
    persist(regions, nextHidden);
  }

  const hasAnyConfirmed =
    regions.some((r) => r.source === 'corrected' || r.source === 'manually_added') ||
    hiddenIngredients.length > 0;

  return (
    <section className="space-y-5">
      {/* Panel header */}
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-xl font-bold text-foreground flex items-center gap-2">
          <ScanSearch className="w-5 h-5 text-primary" aria-hidden="true" />
          Food detection &amp; ingredient confirmation
        </h2>
        <ConfidenceBadge kind={hasAnyConfirmed ? 'CONFIRMED' : 'ESTIMATED'} />

        <div className="ml-auto flex items-center gap-2">
          {confirmMutation.isPending ? (
            <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Saving…
            </span>
          ) : (
            hasAnyConfirmed && (
              <span className="inline-flex items-center gap-1 text-xs text-emerald-700 font-medium">
                <CheckCircle2 className="w-3.5 h-3.5" />
                Saved
              </span>
            )
          )}
          <Button
            variant={det ? 'outline' : 'default'}
            size="sm"
            onClick={handleDetect}
            disabled={detect.isPending}
            className="gap-1.5"
          >
            {det ? (
              <>
                <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
                Re-detect
              </>
            ) : (
              <>
                <ScanSearch className="w-3.5 h-3.5" aria-hidden="true" />
                Detect food
              </>
            )}
          </Button>
        </div>
      </div>

      {/* Pending / loading skeleton */}
      {detect.isPending && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-border bg-muted/40 overflow-hidden">
            <Skeleton className="w-full aspect-video" />
          </div>
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
            Running detection model…
          </div>
        </div>
      )}

      {/* Main split-pane Analysis Workspace: mask overlay on left; tabbed panels on right */}
      {!detect.isPending && (
        <div className="grid gap-6 lg:grid-cols-12 lg:items-start">
          {/* LEFT PANE: Drawing toolbar + image with mask overlay */}
          <div className="lg:col-span-6 lg:sticky lg:top-20 space-y-3">
            {/* Drawing toolbar */}
            <div className="flex flex-wrap items-center gap-1.5 rounded-2xl border border-border bg-muted/30 px-3 py-2">
              <span className="text-xs font-medium text-muted-foreground mr-1">Tool:</span>
              <Button
                type="button"
                size="sm"
                variant={drawMode === 'select' ? 'default' : 'ghost'}
                onClick={() => {
                  setDrawMode('select');
                  setPendingPolygon(null);
                }}
                className="h-7 gap-1.5 text-xs"
              >
                <MousePointer className="w-3.5 h-3.5" aria-hidden="true" />
                Select
              </Button>
              <Button
                type="button"
                size="sm"
                variant={drawMode === 'polygon' ? 'default' : 'ghost'}
                onClick={() => {
                  setDrawMode('polygon');
                  setPendingPolygon(null);
                }}
                className="h-7 gap-1.5 text-xs"
              >
                <Pentagon className="w-3.5 h-3.5" aria-hidden="true" />
                Polygon
              </Button>
              <Button
                type="button"
                size="sm"
                variant={drawMode === 'brush' ? 'default' : 'ghost'}
                onClick={() => {
                  setDrawMode('brush');
                  setPendingPolygon(null);
                }}
                className="h-7 gap-1.5 text-xs"
              >
                <Paintbrush className="w-3.5 h-3.5" aria-hidden="true" />
                Brush
              </Button>

              {drawMode === 'brush' && (
                <div className="flex items-center gap-2 ml-2 pl-2 border-l border-border">
                  <label
                    htmlFor="brush-size"
                    className="text-xs text-muted-foreground whitespace-nowrap"
                  >
                    {brushRadius}px
                  </label>
                  <input
                    id="brush-size"
                    type="range"
                    min={8}
                    max={64}
                    step={4}
                    value={brushRadius}
                    onChange={(e) => setBrushRadius(Number(e.target.value))}
                    className="w-20 accent-primary cursor-pointer"
                  />
                </div>
              )}

              {drawMode === 'reference' && (
                <span className="ml-auto text-xs text-cyan-700 font-medium">
                  Drag box over reference object &middot; Esc to cancel
                </span>
              )}
            </div>

            {/* Post-draw label prompt */}
            {pendingPolygon && (
              <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-primary/40 bg-primary/5 px-3 py-2.5">
                <span className="text-xs font-semibold text-foreground">Label new region:</span>
                <div className="flex-1 min-w-[180px]">
                  <FoodAutocomplete
                    kind="all"
                    placeholder="Search food database…"
                    autoFocus
                    onSelect={(item) => {
                      handleAddManualItem(item, pendingPolygon);
                      setPendingPolygon(null);
                      setDrawMode('select');
                    }}
                    onCancel={() => setPendingPolygon(null)}
                  />
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setPendingPolygon(null)}
                  className="h-8 px-2"
                  aria-label="Discard drawn region"
                >
                  <X className="w-4 h-4" />
                </Button>
              </div>
            )}

            {/* Image + mask overlay */}
            <div
              className="relative w-full rounded-2xl overflow-hidden border border-border bg-muted select-none shadow-sm"
              style={{ aspectRatio: `${imgW} / ${imgH}` }}
            >
              <img
                src={imageFileUrl(record.id)}
                alt={record.filename}
                draggable={false}
                className="absolute inset-0 w-full h-full object-contain pointer-events-none"
              />
              <MaskOverlay
                regions={regions}
                imageWidth={imgW}
                imageHeight={imgH}
                threshold={det?.threshold ?? 0.5}
                hoveredId={hoveredId}
                onHover={setHoveredId}
                drawMode={drawMode}
                brushRadius={brushRadius}
                referenceBbox={referenceBbox}
                onFinishDraw={(poly) => {
                  setPendingPolygon(poly);
                  setDrawMode('select');
                }}
                onFinishReferenceBox={(box) => {
                  setReferenceBbox(box);
                  setDrawMode('select');
                }}
                onCancelDraw={() => setDrawMode('select')}
              />
            </div>

            {det && (
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground px-1">
                <span>
                  {regions.length} region{regions.length !== 1 ? 's' : ''}
                </span>
                <span>threshold {det.threshold}</span>
              </div>
            )}
          </div>

          {/* RIGHT PANE: Tabbed Items / Portions / Nutrition / Summary */}
          <div className="lg:col-span-6 space-y-4">
            <div
              role="tablist"
              aria-label="Analysis workspace sections"
              className="flex flex-wrap gap-1.5 rounded-2xl border border-border bg-muted/40 p-1.5"
            >
              {(
                [
                  { id: 'items', label: `Items (${regions.length + hiddenIngredients.length})` },
                  { id: 'portions', label: 'Portions' },
                  { id: 'nutrition', label: 'Nutrition & Benefits' },
                  { id: 'summary', label: 'Meal Summary' },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  role="tab"
                  type="button"
                  aria-selected={workspaceTab === tab.id}
                  onClick={() => setWorkspaceTab(tab.id)}
                  className={cn(
                    'flex-1 rounded-xl px-3 py-1.5 text-xs font-semibold transition-colors',
                    workspaceTab === tab.id
                      ? 'bg-primary text-primary-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground hover:bg-card/60'
                  )}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {workspaceTab === 'items' && (
              <div className="space-y-4">
                <RegionList
                  regions={regions}
                  hoveredId={hoveredId}
                  onHover={setHoveredId}
                  onRename={handleRenameRegion}
                  onRemove={handleRemoveRegion}
                  onMerge={handleMergeRegions}
                  onAddItem={(item) => handleAddManualItem(item)}
                />
                <HiddenIngredientsSection
                  items={hiddenIngredients}
                  onAdd={handleAddHidden}
                  onUpdate={handleUpdateHidden}
                  onRemove={handleRemoveHidden}
                />
              </div>
            )}

            {workspaceTab === 'portions' && (
              <PortionEstimationPanel
                record={record}
                regions={regions}
                referenceBbox={referenceBbox}
                isMarkingReference={drawMode === 'reference'}
                onStartMarkReference={() =>
                  setDrawMode(drawMode === 'reference' ? 'select' : 'reference')
                }
                onClearReferenceBbox={() => setReferenceBbox(null)}
              />
            )}

            {workspaceTab === 'nutrition' && (
              <div className="space-y-4">
                <NutritionAnalysisPanel
                  record={record}
                  hasItems={regions.length > 0 || hiddenIngredients.length > 0}
                />
                <HealthBenefitsPanel
                  record={record}
                  hasItems={regions.length > 0 || hiddenIngredients.length > 0}
                  revisionKey={`${regions.map((r) => `${r.id}:${r.label}`).join(',')}|${hiddenIngredients.map((h) => h.id).join(',')}|${record.nutrition_analysis?.created_at ?? ''}`}
                />
              </div>
            )}

            {workspaceTab === 'summary' && (
              <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-base font-bold text-foreground">Meal Summary</h3>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Button
                      type="button"
                      size="sm"
                      onClick={() => nutritionMutation.mutate(record.id)}
                      disabled={
                        nutritionMutation.isPending ||
                        (regions.length === 0 && hiddenIngredients.length === 0)
                      }
                      className="h-7 gap-1 text-xs"
                    >
                      {nutritionMutation.isPending ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <RefreshCw className="w-3.5 h-3.5" />
                      )}
                      {record.nutrition_analysis ? 'Recalculate' : 'Calculate nutrition'}
                    </Button>
                    <Button variant="outline" size="sm" asChild className="h-7 gap-1 text-xs">
                      <a href={mealExportUrl(record.id, 'csv')} download>
                        <Download className="w-3.5 h-3.5" />
                        CSV
                      </a>
                    </Button>
                    <Button variant="outline" size="sm" asChild className="h-7 gap-1 text-xs">
                      <a href={mealExportUrl(record.id, 'pdf')} download>
                        <Download className="w-3.5 h-3.5" />
                        PDF
                      </a>
                    </Button>
                  </div>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                  <div className="rounded-xl border border-border bg-muted/30 p-3">
                    <p className="text-muted-foreground">Plate items</p>
                    <p className="text-lg font-bold text-foreground tabular-nums">{regions.length}</p>
                  </div>
                  <div className="rounded-xl border border-border bg-muted/30 p-3">
                    <p className="text-muted-foreground">Hidden ingredients</p>
                    <p className="text-lg font-bold text-foreground tabular-nums">
                      {hiddenIngredients.length}
                    </p>
                  </div>
                  <div className="rounded-xl border border-border bg-muted/30 p-3">
                    <p className="text-muted-foreground">Total portion</p>
                    <p className="text-lg font-bold text-foreground tabular-nums">
                      {record.nutrition_analysis?.total_grams != null
                        ? `${record.nutrition_analysis.total_grams} g`
                        : '—'}
                    </p>
                  </div>
                  <div className="rounded-xl border border-border bg-muted/30 p-3">
                    <p className="text-muted-foreground">Total calories</p>
                    <p className="text-lg font-bold text-foreground tabular-nums">
                      {record.nutrition_analysis
                        ? `${Math.round(
                            record.nutrition_analysis.meal_nutrients.find(
                              (n) => n.key === 'energy_kcal'
                            )?.value ?? record.nutrition_analysis.macro_split.total_kcal
                          )} kcal`
                        : 'Not analysed'}
                    </p>
                  </div>
                  <div className="rounded-xl border border-border bg-muted/30 p-3">
                    <p className="text-muted-foreground">Macros (P / C / F)</p>
                    <p className="text-sm font-bold text-foreground tabular-nums mt-0.5">
                      {record.nutrition_analysis
                        ? `${record.nutrition_analysis.macro_split.protein_pct}% / ${record.nutrition_analysis.macro_split.carb_pct}% / ${record.nutrition_analysis.macro_split.fat_pct}%`
                        : '—'}
                    </p>
                  </div>
                  <div className="rounded-xl border border-border bg-muted/30 p-3">
                    <p className="text-muted-foreground">Plate balance</p>
                    <p className="text-lg font-bold text-foreground tabular-nums">
                      {record.nutrition_analysis
                        ? `${record.nutrition_analysis.plate_balance.score} / 100`
                        : '—'}
                    </p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}

export default FoodDetectionPanel;
