import { HeartHandshake, Sparkles, BookOpen } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { useHealthBenefits } from '@/hooks/useHealthBenefits';
import type { ImageRecord } from '@/types';

interface HealthBenefitsPanelProps {
  record: ImageRecord;
  hasItems: boolean;
  revisionKey: string;
}

export function HealthBenefitsPanel({
  record,
  hasItems,
  revisionKey,
}: HealthBenefitsPanelProps) {
  const { data, isLoading } = useHealthBenefits(record.id, hasItems, revisionKey);

  return (
    <div className="rounded-xl border border-border bg-muted/20 p-4 space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <HeartHandshake className="w-4 h-4 text-rose-500" aria-hidden="true" />
        <h3 className="text-sm font-semibold text-foreground">
          Health benefits &amp; nutrient roles
        </h3>
        <Badge variant="outline" className="text-[10px]">
          General wellness
        </Badge>
      </div>

      {!hasItems ? (
        <p className="text-xs text-muted-foreground">
          Add or detect foods above to view evidence-based wellness notes and key nutrient roles.
        </p>
      ) : isLoading ? (
        <p className="text-xs text-muted-foreground">Loading wellness notes…</p>
      ) : !data || (data.food_benefits.length === 0 && data.nutrients_in_meal.length === 0) ? (
        <p className="text-xs text-muted-foreground">
          No curated wellness notes matched the current items.
        </p>
      ) : (
        <div className="space-y-4">
          {/* Per-food benefit notes */}
          {data.food_benefits.length > 0 && (
            <div className="grid gap-3 md:grid-cols-2">
              {data.food_benefits.map((fb) => (
                <div
                  key={fb.food_name}
                  className="rounded-lg border border-border bg-card p-3 space-y-2"
                >
                  <div className="font-semibold text-sm text-foreground">
                    {fb.display}
                  </div>
                  <ul className="space-y-1.5 text-xs">
                    {fb.notes.map((n, idx) => (
                      <li key={idx} className="space-y-0.5">
                        <p className="text-foreground leading-snug">{n.note}</p>
                        <p className="flex items-center gap-1 text-[10px] text-muted-foreground">
                          <BookOpen className="w-3 h-3 shrink-0" aria-hidden="true" />
                          <span>Source: {n.source}</span>
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}

          {/* "Nutrients in this meal and why they matter" panel */}
          {data.nutrients_in_meal.length > 0 && (
            <div className="rounded-lg border border-border bg-card p-3.5 space-y-2.5">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
                <Sparkles className="w-3.5 h-3.5 text-primary" aria-hidden="true" />
                Nutrients in this meal and why they matter
              </div>
              <ul className="grid gap-1.5 sm:grid-cols-2 text-xs">
                {data.nutrients_in_meal.map((nr) => (
                  <li
                    key={nr.key}
                    className="flex items-start gap-1.5 rounded bg-muted/40 px-2.5 py-1.5"
                  >
                    <span className="font-semibold text-foreground shrink-0">
                      {nr.label}
                      {nr.value != null && nr.unit ? ` (${nr.value} ${nr.unit})` : ''}
                      &nbsp;&rarr;
                    </span>
                    <span className="text-muted-foreground">{nr.role}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <p className="text-[11px] text-muted-foreground italic">{data.disclaimer}</p>
        </div>
      )}
    </div>
  );
}

export default HealthBenefitsPanel;
