import { Lightbulb, CheckCircle2 } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { ScoreRing } from '@/components/ScoreRing';
import { statusColors, statusLabel, statusToVariant } from '@/lib/format';
import { cn } from '@/lib/utils';
import type { ImageRecord } from '@/types';

interface QualityReportCardProps {
  record: ImageRecord;
}

export function QualityReportCard({ record }: QualityReportCardProps) {
  const { quality } = record;
  const colors = statusColors(quality.overall);
  const showFlaggedBadge = record.flagged && record.acknowledged;

  return (
    <Card className="overflow-hidden rounded-2xl animate-fade-in">
      <div className={cn('px-5 py-4 border-b', colors.bg, colors.border)}>
        <div className="flex flex-col sm:flex-row sm:items-center gap-4">
          <ScoreRing
            score={quality.score}
            status={quality.overall}
            size={80}
            strokeWidth={7}
            className="shrink-0 mx-auto sm:mx-0"
          />
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
              <Badge variant={statusToVariant(quality.overall)}>
                {statusLabel(quality.overall)}
              </Badge>
              <span className="text-[10px] font-semibold uppercase tracking-widest px-2 py-0.5 rounded bg-background/70 border border-border text-muted-foreground">
                {quality.basis}
              </span>
              {showFlaggedBadge && (
                <Badge variant="destructive" className="text-[10px]">
                  Flagged — saved with warnings
                </Badge>
              )}
            </div>
            <p className="text-sm text-foreground font-medium leading-snug">
              {quality.summary}
            </p>
            <p className="text-xs text-muted-foreground mt-1 truncate">
              {record.filename}&nbsp;&middot;&nbsp;{record.width}&nbsp;&times;&nbsp;{record.height}&nbsp;px
            </p>
          </div>
        </div>
      </div>

      {quality.messages.length > 0 && (
        <div className="p-4">
          <div className="rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 p-3">
            <div className="flex items-center gap-1.5 mb-1.5">
              <Lightbulb className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" aria-hidden="true" />
              <span className="text-xs font-semibold text-amber-800 dark:text-amber-200">
                Actionable Tips
              </span>
            </div>
            <ul className="space-y-1" role="list">
              {quality.messages.map((msg, i) => (
                <li key={i} className="flex items-start gap-1.5 text-xs text-amber-800 dark:text-amber-200">
                  <CheckCircle2
                    className="w-3.5 h-3.5 text-amber-500 mt-0.5 shrink-0"
                    aria-hidden="true"
                  />
                  <span>{msg}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </Card>
  );
}
