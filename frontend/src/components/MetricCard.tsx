import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { statusColors, statusLabel, statusToVariant } from '@/lib/format';
import { cn } from '@/lib/utils';
import type { QualityMetric } from '@/types';

interface MetricCardProps {
  metric: QualityMetric;
}

export function MetricCard({ metric }: MetricCardProps) {
  const colors = statusColors(metric.status);
  const clamped = Math.min(100, Math.max(0, metric.score));

  return (
    <TooltipProvider delayDuration={150}>
      <Tooltip>
        <TooltipTrigger asChild>
          <Card
            className={cn(
              'border rounded-xl transition-shadow hover:shadow-sm cursor-default',
              colors.bg,
              colors.border
            )}
          >
            <CardContent className="p-3 flex flex-col gap-2">
              <div className="flex items-start justify-between gap-1.5">
                <div className="min-w-0">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground truncate">
                    {metric.label}
                  </p>
                  <p className={cn('text-sm font-bold leading-tight truncate mt-0.5', colors.text)}>
                    {metric.value}
                  </p>
                </div>
                <Badge variant={statusToVariant(metric.status)} className="text-[10px] px-1.5 py-0 shrink-0">
                  {statusLabel(metric.status)}
                </Badge>
              </div>

              <div className="space-y-1">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-muted-foreground">Score</span>
                  <span className={cn('font-bold tabular-nums', colors.text)}>{clamped}/100</span>
                </div>
                <Progress
                  value={clamped}
                  className="h-1.5 bg-background/60"
                  indicatorClassName={colors.bar}
                />
              </div>

              {metric.fix && (
                <p className="text-[10px] text-amber-700 dark:text-amber-300 truncate" title={metric.fix}>
                  Fix: {metric.fix}
                </p>
              )}
            </CardContent>
          </Card>
        </TooltipTrigger>
        <TooltipContent side="top" className="max-w-xs text-xs space-y-1">
          <p className="font-semibold">{metric.label} ({metric.basis})</p>
          <p>{metric.detail}</p>
          {metric.fix && <p className="text-amber-300">Fix: {metric.fix}</p>}
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

export default MetricCard;
