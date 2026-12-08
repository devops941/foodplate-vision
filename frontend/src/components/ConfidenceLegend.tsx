import { ConfidenceBadge } from './ConfidenceBadge';
import type { ConfidenceKind } from '@/types';

const LEGEND_ITEMS: Array<{ kind: ConfidenceKind; meaning: string }> = [
  {
    kind: 'CONFIRMED',
    meaning: 'Entered or confirmed by you — treated as fact.',
  },
  {
    kind: 'ESTIMATED',
    meaning: 'Inferred from the image plus stated assumptions.',
  },
  {
    kind: 'UNCALIBRATED',
    meaning: 'No scale available — a manual quantity is needed.',
  },
];

export function ConfidenceLegend() {
  return (
    <section
      aria-label="Confidence framework legend"
      className="rounded-xl border border-teal-100 bg-teal-50/60 px-5 py-4"
    >
      <p className="text-xs font-semibold uppercase tracking-widest text-teal-700 mb-2">
        Confidence framework
      </p>
      <p className="text-sm text-slate-600 mb-4">
        Every number shows its basis and confidence.
      </p>
      <div className="flex flex-wrap gap-4">
        {LEGEND_ITEMS.map(({ kind, meaning }) => (
          <div key={kind} className="flex items-start gap-2 min-w-[200px] flex-1">
            <ConfidenceBadge kind={kind} size="sm" className="mt-0.5 shrink-0" />
            <span className="text-xs text-slate-600 leading-relaxed">{meaning}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

export default ConfidenceLegend;
