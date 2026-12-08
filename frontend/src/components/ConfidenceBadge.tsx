import { cn } from '@/lib/utils';
import type { ConfidenceKind } from '@/types';

interface ConfidenceBadgeProps {
  kind: ConfidenceKind;
  size?: 'sm' | 'md';
  className?: string;
}

const CONFIG: Record<ConfidenceKind, { label: string; classes: string }> = {
  CONFIRMED: {
    label: 'CONFIRMED',
    classes: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  },
  ESTIMATED: {
    label: 'ESTIMATED',
    classes: 'bg-amber-100 text-amber-800 border-amber-200',
  },
  UNCALIBRATED: {
    label: 'UNCALIBRATED',
    classes: 'bg-slate-100 text-slate-600 border-slate-200',
  },
};

const SIZE_MAP = {
  sm: 'text-[10px] px-1.5 py-0.5 tracking-wide',
  md: 'text-xs px-2 py-0.5 tracking-wider',
};

export function ConfidenceBadge({
  kind,
  size = 'md',
  className,
}: ConfidenceBadgeProps) {
  const { label, classes } = CONFIG[kind];
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border font-bold uppercase',
        classes,
        SIZE_MAP[size],
        className
      )}
    >
      {label}
    </span>
  );
}

// keep default export for backwards compat with existing pages
export default ConfidenceBadge;
