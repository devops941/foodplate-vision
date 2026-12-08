import { CheckCircle2, AlertTriangle, XCircle } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { ScoreRing } from '@/components/ScoreRing';
import { statusToVariant, statusLabel } from '@/lib/format';
import { cn } from '@/lib/utils';
import type { QualityReport, QualityMetric, MetricStatus } from '@/types';

interface QualityChecklistProps {
  report: QualityReport;
}

function StatusIcon({ status }: { status: MetricStatus }) {
  if (status === 'pass') {
    return <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" aria-hidden="true" />;
  }
  if (status === 'warn') {
    return <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" aria-hidden="true" />;
  }
  return <XCircle className="w-4 h-4 text-red-500 shrink-0" aria-hidden="true" />;
}

function MetricRow({ metric }: { metric: QualityMetric }) {
  const isIssue = metric.status !== 'pass';

  return (
    <li
      className={cn(
        'rounded-lg border px-3 py-2.5 transition-colors',
        metric.status === 'pass'
          ? 'bg-emerald-50/60 border-emerald-100'
          : metric.status === 'warn'
          ? 'bg-amber-50/60 border-amber-100'
          : 'bg-red-50/60 border-red-100'
      )}
    >
      <div className="flex items-center gap-2.5">
        <StatusIcon status={metric.status} />
        <div className="flex-1 min-w-0 flex items-center gap-2 flex-wrap">
          <span className="text-sm font-medium text-foreground leading-tight">
            {metric.label}
          </span>
          <span
            className={cn(
              'text-sm font-semibold leading-tight',
              metric.status === 'pass'
                ? 'text-emerald-700'
                : metric.status === 'warn'
                ? 'text-amber-700'
                : 'text-red-700'
            )}
          >
            {metric.value}
          </span>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 border border-slate-200">
            {metric.basis}
          </span>
          <Badge variant={statusToVariant(metric.status)} className="text-[10px] py-0">
            {statusLabel(metric.status)}
          </Badge>
        </div>
      </div>
      {isIssue && metric.fix && (
        <p className="mt-1.5 ml-6 text-xs text-amber-700 leading-relaxed">
          <span className="font-semibold">Fix:</span> {metric.fix}
        </p>
      )}
    </li>
  );
}

export function QualityChecklist({ report }: QualityChecklistProps) {
  return (
    <div className="space-y-4">
      {/* Overall summary header */}
      <div
        className={cn(
          'flex flex-col sm:flex-row sm:items-center gap-4 rounded-xl border p-4',
          report.overall === 'pass'
            ? 'bg-emerald-50 border-emerald-200'
            : report.overall === 'warn'
            ? 'bg-amber-50 border-amber-200'
            : 'bg-red-50 border-red-200'
        )}
      >
        <ScoreRing
          score={report.score}
          status={report.overall}
          size={72}
          strokeWidth={6}
          className="shrink-0 mx-auto sm:mx-0"
        />
        <div className="flex-1 min-w-0 text-center sm:text-left">
          <div className="flex items-center justify-center sm:justify-start gap-2 mb-1">
            <Badge variant={statusToVariant(report.overall)}>
              {statusLabel(report.overall)}
            </Badge>
            <span className="text-[10px] font-semibold uppercase tracking-widest px-1.5 py-0.5 rounded bg-white/60 border text-slate-500">
              {report.basis}
            </span>
          </div>
          <p
            className={cn(
              'text-sm font-medium leading-snug',
              report.overall === 'pass'
                ? 'text-emerald-800'
                : report.overall === 'warn'
                ? 'text-amber-800'
                : 'text-red-800'
            )}
          >
            {report.summary}
          </p>
        </div>
      </div>

      {/* Per-metric checklist */}
      <ul className="space-y-2" role="list" aria-label="Quality metric results">
        {report.metrics.map((m) => (
          <MetricRow key={m.key} metric={m} />
        ))}
      </ul>
    </div>
  );
}

export default QualityChecklist;
