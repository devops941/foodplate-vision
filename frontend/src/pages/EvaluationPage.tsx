import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { BarChart3, Play, Upload, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import {
  runEvaluationUpload,
  runSampleEvaluation,
  type BlandAltmanData,
  type EvaluationReport,
} from '@/api/evaluation';
import { Button } from '@/components/ui/button';

function BlandAltmanPlot({ data }: { data: BlandAltmanData }) {
  const w = 440;
  const h = 220;
  const pad = 36;
  const pts = data.points;
  if (pts.length === 0) return null;

  const xs = pts.map((p) => p.mean_grams);
  const ys = [
    ...pts.map((p) => p.diff_grams),
    data.loa_upper_g,
    data.loa_lower_g,
    0,
  ];
  const minX = Math.min(...xs) * 0.85;
  const maxX = Math.max(...xs) * 1.15 || 100;
  const minY = Math.min(...ys) - 10;
  const maxY = Math.max(...ys) + 10;

  const mapX = (x: number) =>
    pad + ((x - minX) / Math.max(1, maxX - minX)) * (w - pad * 2);
  const mapY = (y: number) =>
    h - pad - ((y - minY) / Math.max(1, maxY - minY)) * (h - pad * 2);

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full max-w-lg border border-border rounded-lg bg-card">
      {/* Zero line */}
      <line
        x1={pad}
        y1={mapY(0)}
        x2={w - pad}
        y2={mapY(0)}
        stroke="#94A3B8"
        strokeWidth={1}
      />
      {/* Bias */}
      <line
        x1={pad}
        y1={mapY(data.bias_g)}
        x2={w - pad}
        y2={mapY(data.bias_g)}
        stroke="#0D9488"
        strokeWidth={1.5}
        strokeDasharray="4 3"
      />
      {/* Upper / Lower LoA */}
      <line
        x1={pad}
        y1={mapY(data.loa_upper_g)}
        x2={w - pad}
        y2={mapY(data.loa_upper_g)}
        stroke="#EF4444"
        strokeWidth={1}
        strokeDasharray="3 3"
      />
      <line
        x1={pad}
        y1={mapY(data.loa_lower_g)}
        x2={w - pad}
        y2={mapY(data.loa_lower_g)}
        stroke="#EF4444"
        strokeWidth={1}
        strokeDasharray="3 3"
      />
      {pts.map((p, idx) => (
        <g key={idx}>
          <circle
            cx={mapX(p.mean_grams)}
            cy={mapY(p.diff_grams)}
            r={4.5}
            fill="#3B82F6"
            opacity={0.85}
          >
            <title>
              {p.food} ({p.image_id}): true {p.true_grams} g, pred {p.pred_grams} g
            </title>
          </circle>
        </g>
      ))}
      <text x={w / 2} y={h - 8} textAnchor="middle" fontSize="9" className="fill-muted-foreground">
        Mean of True &amp; Predicted Grams
      </text>
      <text x={pad + 4} y={16} fontSize="9" fill="#0D9488">
        Bias: {data.bias_g} g | LoA: [{data.loa_lower_g}, {data.loa_upper_g}] g
      </text>
    </svg>
  );
}

export default function EvaluationPage() {
  const [cocoFile, setCocoFile] = useState<File | null>(null);
  const [weighedFile, setWeighedFile] = useState<File | null>(null);
  const [predsFile, setPredsFile] = useState<File | null>(null);
  const [report, setReport] = useState<EvaluationReport | null>(null);

  const sampleMutation = useMutation({
    mutationFn: runSampleEvaluation,
    onSuccess: (res) => {
      setReport(res);
      toast.success('Sample evaluation complete');
    },
    onError: (err: Error) => toast.error('Evaluation failed', { description: err.message }),
  });

  const uploadMutation = useMutation({
    mutationFn: () => {
      if (!cocoFile) throw new Error('Select a COCO JSON file first.');
      return runEvaluationUpload(cocoFile, weighedFile, predsFile);
    },
    onSuccess: (res) => {
      setReport(res);
      toast.success('Evaluation complete');
    },
    onError: (err: Error) => toast.error('Evaluation failed', { description: err.message }),
  });

  const busy = sampleMutation.isPending || uploadMutation.isPending;

  return (
    <div className="mx-auto w-full max-w-[1600px] px-4 sm:px-6 lg:px-8 py-5 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-primary" />
            Evaluation &amp; Benchmarking (Admin)
          </h1>
          <p className="text-sm text-muted-foreground">
            Upload a labelled COCO JSON set, optional predictions JSON, and weighed reference meals CSV.
          </p>
        </div>

        <Button
          type="button"
          variant="outline"
          onClick={() => sampleMutation.mutate()}
          disabled={busy}
          className="gap-1.5"
        >
          {sampleMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Play className="w-4 h-4" />
          )}
          Run sample evaluation
        </Button>
      </div>

      {/* Upload form */}
      <div className="rounded-2xl border border-border bg-card p-5 shadow-sm grid gap-4 sm:grid-cols-4 items-end">
        <div className="space-y-1">
          <label className="text-xs font-medium text-muted-foreground">
            COCO Ground Truth (.json) *
          </label>
          <input
            type="file"
            accept=".json,application/json"
            onChange={(e) => setCocoFile(e.target.files?.[0] ?? null)}
            className="block w-full text-xs text-foreground"
          />
        </div>
        <div className="space-y-1">
          <label className="text-xs font-medium text-muted-foreground">
            Weighed Meals (.csv)
          </label>
          <input
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => setWeighedFile(e.target.files?.[0] ?? null)}
            className="block w-full text-xs text-foreground"
          />
        </div>
        <div className="space-y-1">
          <label className="text-xs font-medium text-muted-foreground">
            Predictions (.json, optional)
          </label>
          <input
            type="file"
            accept=".json,application/json"
            onChange={(e) => setPredsFile(e.target.files?.[0] ?? null)}
            className="block w-full text-xs text-foreground"
          />
        </div>
        <Button
          type="button"
          disabled={!cocoFile || busy}
          onClick={() => uploadMutation.mutate()}
          className="gap-1.5"
        >
          {uploadMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Upload className="w-4 h-4" />
          )}
          Run evaluation
        </Button>
      </div>

      {report && (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-xl border border-border bg-card p-4">
              <p className="text-xs text-muted-foreground">mAP@0.5</p>
              <p className="text-2xl font-bold text-foreground tabular-nums">
                {report.detection.map_50}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-card p-4">
              <p className="text-xs text-muted-foreground">Mean Mask IoU</p>
              <p className="text-2xl font-bold text-foreground tabular-nums">
                {report.detection.mean_mask_iou}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-card p-4">
              <p className="text-xs text-muted-foreground">Portion MAE / MAPE</p>
              <p className="text-xl font-bold text-foreground tabular-nums">
                {report.portion_and_nutrition
                  ? `${report.portion_and_nutrition.portion_mae_g} g (${report.portion_and_nutrition.portion_mape_pct}%)`
                  : '—'}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-card p-4">
              <p className="text-xs text-muted-foreground">Energy (kcal) MAE</p>
              <p className="text-xl font-bold text-foreground tabular-nums">
                {report.portion_and_nutrition
                  ? `${report.portion_and_nutrition.nutrition_error.kcal_mae} kcal (${report.portion_and_nutrition.nutrition_error.kcal_mape_pct}%)`
                  : '—'}
              </p>
            </div>
            <div className="rounded-xl border border-border bg-card p-4">
              <p className="text-xs text-muted-foreground">Protein MAE</p>
              <p className="text-xl font-bold text-foreground tabular-nums">
                {report.portion_and_nutrition
                  ? `${report.portion_and_nutrition.nutrition_error.protein_mae_g} g (${report.portion_and_nutrition.nutrition_error.protein_mape_pct}%)`
                  : '—'}
              </p>
            </div>
          </div>

          {/* Per-class table & Confusion Matrix */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3">
              <h2 className="text-sm font-bold text-foreground">Per-class Precision / Recall</h2>
              <table className="w-full text-xs">
                <thead className="bg-muted/60 text-muted-foreground">
                  <tr>
                    <th className="text-left px-3 py-2">Class</th>
                    <th className="text-right px-2 py-2">Precision</th>
                    <th className="text-right px-2 py-2">Recall</th>
                    <th className="text-right px-2 py-2">AP@0.5</th>
                    <th className="text-right px-3 py-2">Support</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {report.detection.per_class.map((c) => (
                    <tr key={c.category_id}>
                      <td className="px-3 py-2 font-medium text-foreground">{c.name}</td>
                      <td className="px-2 py-2 text-right tabular-nums">{c.precision}</td>
                      <td className="px-2 py-2 text-right tabular-nums">{c.recall}</td>
                      <td className="px-2 py-2 text-right tabular-nums">{c.ap_50}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{c.support}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3 overflow-x-auto">
              <h2 className="text-sm font-bold text-foreground">Confusion Matrix</h2>
              <table className="w-full text-xs">
                <thead className="bg-muted/60 text-muted-foreground">
                  <tr>
                    <th className="text-left px-2 py-1.5">GT \ Pred</th>
                    {report.detection.confusion_matrix.labels.map((lbl) => (
                      <th key={lbl} className="text-center px-2 py-1.5">
                        {lbl}
                      </th>
                    ))}
                    <th className="text-center px-2 py-1.5">BG</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {report.detection.confusion_matrix.matrix.map((row, ri) => (
                    <tr key={ri}>
                      <td className="px-2 py-1.5 font-medium text-foreground">
                        {report.detection.confusion_matrix.labels[ri]}
                      </td>
                      {row.map((val, ci) => (
                        <td
                          key={ci}
                          className={`px-2 py-1.5 text-center tabular-nums ${
                            ri === ci && val > 0
                              ? 'bg-emerald-100 text-emerald-900 font-bold'
                              : val > 0
                              ? 'bg-rose-100 text-rose-900'
                              : 'text-muted-foreground'
                          }`}
                        >
                          {val}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Bland-Altman Plot */}
          {report.portion_and_nutrition && (
            <div className="rounded-2xl border border-border bg-card p-5 shadow-sm space-y-3">
              <h2 className="text-sm font-bold text-foreground">
                Bland–Altman Plot (Predicted vs Weighed Grams)
              </h2>
              <BlandAltmanPlot data={report.portion_and_nutrition.bland_altman} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
