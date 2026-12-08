import { Leaf } from 'lucide-react';
import { useHealth } from '@/hooks/useHealth';
import { cn } from '@/lib/utils';

export function Footer() {
  const { data, isError, isPending } = useHealth();

  const statusLabel = isPending ? 'connecting…' : isError ? 'offline' : 'online';
  const statusClass = isPending
    ? 'text-amber-500'
    : isError
    ? 'text-red-500'
    : 'text-emerald-600';

  return (
    <footer className="mt-auto border-t border-slate-200 bg-white/70 py-5">
      <div className="mx-auto max-w-6xl px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-400">
        <span className="flex items-center gap-1.5">
          <Leaf className="h-3.5 w-3.5 text-teal-500" aria-hidden="true" />
          FoodPlate Vision &mdash; Phase 1 &mdash; Image Quality Analysis
        </span>
        <span>
          API&nbsp;:8000&nbsp;&nbsp;&middot;&nbsp;&nbsp;
          <span className={cn('font-semibold', statusClass)}>{statusLabel}</span>
          {data && (
            <span className="text-slate-300 ml-1">
              &nbsp;{data.service}&nbsp;v{data.version}
            </span>
          )}
        </span>
      </div>
    </footer>
  );
}
