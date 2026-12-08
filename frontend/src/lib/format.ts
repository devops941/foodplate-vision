import type { OverallStatus, MetricStatus } from '../types';

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function parseUtcDate(isoString: string): Date {
  // MongoDB may return naive ISO timestamps without 'Z' or offset; treat them as UTC.
  const hasTz = /([zZ]|[+-]\d{2}:\d{2})$/.test(isoString);
  return new Date(hasTz ? isoString : `${isoString}Z`);
}

export function relativeTime(isoString: string): string {
  const now = Date.now();
  const then = parseUtcDate(isoString).getTime();
  const diffMs = now - then;
  const diffSec = Math.floor(diffMs / 1000);
  const diffMin = Math.floor(diffSec / 60);
  const diffHr = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHr / 24);

  if (diffSec < 5) return 'just now';
  if (diffSec < 60) return `${diffSec}s ago`;
  if (diffMin < 60) return `${diffMin}m ago`;
  if (diffHr < 24) return `${diffHr}h ago`;
  if (diffDay < 7) return `${diffDay}d ago`;

  return parseUtcDate(isoString).toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export interface StatusColors {
  bg: string;
  text: string;
  border: string;
  bar: string;
  ring: string;
}

export function statusColors(status: OverallStatus | MetricStatus): StatusColors {
  switch (status) {
    case 'pass':
      return {
        bg: 'bg-emerald-50 dark:bg-emerald-950/30',
        text: 'text-emerald-700 dark:text-emerald-300',
        border: 'border-emerald-200 dark:border-emerald-800/60',
        bar: 'bg-emerald-500',
        ring: 'stroke-emerald-500',
      };
    case 'warn':
      return {
        bg: 'bg-amber-50 dark:bg-amber-950/30',
        text: 'text-amber-700 dark:text-amber-300',
        border: 'border-amber-200 dark:border-amber-800/60',
        bar: 'bg-amber-500',
        ring: 'stroke-amber-500',
      };
    case 'fail':
      return {
        bg: 'bg-red-50 dark:bg-red-950/30',
        text: 'text-red-700 dark:text-red-300',
        border: 'border-red-200 dark:border-red-800/60',
        bar: 'bg-red-500',
        ring: 'stroke-red-500',
      };
  }
}

/** Map pass/warn/fail to a shadcn Badge variant name */
export function statusToVariant(
  status: OverallStatus | MetricStatus
): 'default' | 'secondary' | 'destructive' | 'outline' {
  switch (status) {
    case 'pass':
      return 'default';
    case 'warn':
      return 'secondary';
    case 'fail':
      return 'destructive';
  }
}

export function statusLabel(status: OverallStatus | MetricStatus): string {
  switch (status) {
    case 'pass':
      return 'Pass';
    case 'warn':
      return 'Warning';
    case 'fail':
      return 'Fail';
  }
}
