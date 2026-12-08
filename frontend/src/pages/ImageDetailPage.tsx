import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { ArrowLeft, AlertCircle, AlertTriangle, Utensils } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Alert, AlertTitle, AlertDescription } from '@/components/ui/alert';
import { QualityReportCard } from '@/components/QualityReportCard';
import { MetricCard } from '@/components/MetricCard';
import { FoodDetectionPanel } from '@/components/FoodDetectionPanel';
import { MealFlowStepper } from '@/components/MealFlowStepper';
import { useImage } from '@/hooks/useImage';
import { imageFileUrl, updateMealLog } from '@/api/images';
import { formatBytes, relativeTime } from '@/lib/format';
import type { ImageRecord, MealType } from '@/types';

export default function ImageDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data: record, isLoading, isError, error } = useImage(id ?? '');

  return (
    <div className="mx-auto w-full max-w-[1600px] px-4 sm:px-6 lg:px-8 py-4 space-y-4">
      {/* Compact top bar: Back link + Meal flow stepper */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button variant="ghost" size="sm" asChild className="h-8 px-2">
          <Link to="/" className="flex items-center gap-1.5 text-muted-foreground">
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            Back to Dashboard
          </Link>
        </Button>
        {record != null && !isLoading && <MealFlowStepper record={record} />}
      </div>

      {/* Loading skeleton */}
      {isLoading && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-3">
            <Skeleton className="aspect-video w-full rounded-2xl" />
            <Skeleton className="h-4 w-1/2" />
            <Skeleton className="h-3 w-1/3" />
          </div>
          <div className="space-y-4">
            <Skeleton className="h-32 w-full rounded-xl" />
            <div className="grid grid-cols-2 gap-3">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-28 rounded-xl" />
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Error / not found */}
      {isError && !isLoading && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Image not found</AlertTitle>
          <AlertDescription>
            {error?.message ?? 'Could not load this image.'}{' '}
            <Link to="/" className="underline font-medium">
              Return to Dashboard
            </Link>
          </AlertDescription>
        </Alert>
      )}

      {/* Detail view — only rendered once record is defined */}
      {record != null && !isLoading && (
        <DetailContent record={record} />
      )}
    </div>
  );
}

function DetailContent({ record }: { record: ImageRecord }) {
  const queryClient = useQueryClient();
  const [mealType, setMealType] = useState<MealType>(record.meal_type ?? 'lunch');
  const [loggedDate, setLoggedDate] = useState<string>(
    record.logged_date ?? record.created_at.slice(0, 10)
  );

  const mealLogMutation = useMutation({
    mutationFn: ({ mt, dt }: { mt: MealType; dt: string }) =>
      updateMealLog(record.id, mt, dt),
    onSuccess: (updated) => {
      queryClient.setQueryData(['images', record.id], updated);
      void queryClient.invalidateQueries({ queryKey: ['nutrition'] });
      toast.success('Meal slot & date updated');
    },
    onError: (err: Error) => {
      toast.error('Failed to update meal log', { description: err.message });
    },
  });

  return (
    <div className="space-y-4">
      {/* Two-column grid: compact image preview + quality summary */}
      <div className="grid gap-4 lg:grid-cols-12 lg:items-start">
        {/* Image panel */}
        <div className="lg:col-span-4 space-y-2">
          <div className="rounded-2xl overflow-hidden border border-border bg-muted max-h-52 flex items-center justify-center">
            <img
              src={imageFileUrl(record.id)}
              alt={record.filename}
              className="max-w-full max-h-52 object-contain"
            />
          </div>
          <div className="space-y-1">
            <p className="font-semibold text-sm text-foreground truncate" title={record.filename}>
              {record.filename}
            </p>
            <p className="text-xs text-muted-foreground">
              {record.width}&nbsp;&times;&nbsp;{record.height}&nbsp;px
              &nbsp;&middot;&nbsp;
              {formatBytes(record.size_bytes)}
              &nbsp;&middot;&nbsp;
              {record.content_type}
              &nbsp;&middot;&nbsp;
              Uploaded {relativeTime(record.created_at)}
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <Utensils className="w-3.5 h-3.5 text-muted-foreground" />
              <select
                value={mealType}
                onChange={(e) => {
                  const mt = e.target.value as MealType;
                  setMealType(mt);
                  mealLogMutation.mutate({ mt, dt: loggedDate });
                }}
                aria-label="Meal slot"
                className="h-7 px-2 text-xs rounded border border-input bg-card text-foreground"
              >
                <option value="breakfast">Breakfast</option>
                <option value="lunch">Lunch</option>
                <option value="snacks">Snacks</option>
                <option value="dinner">Dinner</option>
              </select>
              <input
                type="date"
                value={loggedDate}
                onChange={(e) => {
                  const dt = e.target.value;
                  setLoggedDate(dt);
                  if (dt) mealLogMutation.mutate({ mt: mealType, dt });
                }}
                aria-label="Logged date"
                className="h-7 px-2 text-xs rounded border border-input bg-card text-foreground"
              />
            </div>
          </div>
        </div>

        {/* Quality summary panel */}
        <div className="lg:col-span-8 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h1 className="text-base font-bold text-foreground">Quality Report</h1>
            {record.flagged && record.acknowledged && (
              <span className="inline-flex items-center gap-1.5 rounded-lg border border-amber-200 dark:border-amber-800/60 bg-amber-50 dark:bg-amber-950/30 px-2.5 py-1 text-[11px] text-amber-800 dark:text-amber-200">
                <AlertTriangle className="w-3.5 h-3.5 shrink-0 text-amber-600" aria-hidden="true" />
                Saved with quality warnings
              </span>
            )}
          </div>

          <QualityReportCard record={record} />
        </div>
      </div>

      {/* Small Quality Metric cards — 4 columns × 2 rows below the image */}
      {record.quality.metrics.length > 0 && (
        <div className="grid gap-2 grid-cols-2 sm:grid-cols-4">
          {record.quality.metrics.map((m) => (
            <MetricCard key={m.key} metric={m} />
          ))}
        </div>
      )}

      {/* Food Detection section — full width below the two-column grid */}
      <div className="rounded-2xl border border-border bg-card shadow-sm p-4">
        <FoodDetectionPanel record={record} />
      </div>
    </div>
  );
}
