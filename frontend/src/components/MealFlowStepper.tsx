import { Check } from 'lucide-react';
import { cn } from '@/lib/utils';
import type { ImageRecord } from '@/types';

const STEPS = [
  'Upload',
  'Check',
  'Detect',
  'Confirm',
  'Portion',
  'Nutrition',
  'Save',
] as const;

export function MealFlowStepper({ record }: { record: ImageRecord }) {
  const hasDetect = Boolean(record.detection);
  const hasConfirm =
    (record.detection?.regions.some(
      (r) => r.source === 'corrected' || r.source === 'manually_added'
    ) ??
      false) ||
    (record.hidden_ingredients?.length ?? 0) > 0;
  const hasPortion = Boolean(record.portion_estimate);
  const hasNutrition = Boolean(record.nutrition_analysis);

  // Determine highest active step index (0..6)
  let completedCount = 2; // Upload & Check are done once record exists
  if (hasDetect) completedCount = 3;
  if (hasConfirm || (hasDetect && hasPortion)) completedCount = 4;
  if (hasPortion) completedCount = 5;
  if (hasNutrition) completedCount = 7; // Nutrition + Save

  return (
    <nav aria-label="Meal analysis progress" className="overflow-x-auto pb-1">
      <ol className="flex items-center gap-1.5 min-w-max">
        {STEPS.map((label, idx) => {
          const done = idx < completedCount;
          const active = idx === completedCount;
          return (
            <li key={label} className="flex items-center gap-1.5">
              <div
                className={cn(
                  'flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium border transition-colors',
                  done
                    ? 'bg-primary text-primary-foreground border-primary'
                    : active
                    ? 'bg-[#F4A261]/20 text-foreground border-[#F4A261]'
                    : 'bg-card text-muted-foreground border-border'
                )}
              >
                {done ? (
                  <Check className="w-3 h-3" aria-hidden="true" />
                ) : (
                  <span className="tabular-nums text-[10px] opacity-75">{idx + 1}</span>
                )}
                <span>{label}</span>
              </div>
              {idx < STEPS.length - 1 && (
                <span className="text-muted-foreground/50 text-xs" aria-hidden="true">
                  &rarr;
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

export default MealFlowStepper;
