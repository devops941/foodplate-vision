import type { MacroSplit } from '@/types';

interface MacroDonutChartProps {
  macroSplit: MacroSplit;
  size?: number;
}

export function MacroDonutChart({ macroSplit, size = 108 }: MacroDonutChartProps) {
  const radius = 42;
  const circumference = 2 * Math.PI * radius;

  const segments = [
    { label: 'Protein', pct: macroSplit.protein_pct, kcal: macroSplit.protein_kcal, color: '#3B82F6' },
    { label: 'Carbs', pct: macroSplit.carb_pct, kcal: macroSplit.carb_kcal, color: '#10B981' },
    { label: 'Fat', pct: macroSplit.fat_pct, kcal: macroSplit.fat_kcal, color: '#F59E0B' },
  ];

  let offset = 0;

  return (
    <div className="flex flex-wrap items-center gap-3.5 min-w-0">
      <svg
        width={size}
        height={size}
        viewBox="0 0 110 110"
        className="shrink-0"
        role="img"
        aria-label={`Macro split: ${macroSplit.protein_pct}% protein, ${macroSplit.carb_pct}% carbs, ${macroSplit.fat_pct}% fat`}
      >
        <circle
          cx="55"
          cy="55"
          r={radius}
          fill="none"
          stroke="currentColor"
          className="text-muted/40"
          strokeWidth="14"
        />
        {macroSplit.total_kcal > 0 &&
          segments.map((seg) => {
            const dash = (seg.pct / 100) * circumference;
            const currentOffset = offset;
            offset += dash;
            return (
              <circle
                key={seg.label}
                cx="55"
                cy="55"
                r={radius}
                fill="none"
                stroke={seg.color}
                strokeWidth="14"
                strokeDasharray={`${dash} ${circumference - dash}`}
                strokeDashoffset={-currentOffset}
                transform="rotate(-90 55 55)"
              />
            );
          })}
        <text
          x="55"
          y="52"
          textAnchor="middle"
          className="fill-foreground text-sm font-bold"
          fontSize="14"
        >
          {Math.round(macroSplit.total_kcal)}
        </text>
        <text
          x="55"
          y="66"
          textAnchor="middle"
          className="fill-muted-foreground"
          fontSize="9"
        >
          kcal
        </text>
      </svg>

      <ul className="space-y-1.5 text-xs min-w-0 flex-1">
        {segments.map((seg) => (
          <li key={seg.label} className="flex items-center gap-1.5 flex-wrap">
            <span
              className="w-2.5 h-2.5 rounded-full shrink-0"
              style={{ backgroundColor: seg.color }}
              aria-hidden="true"
            />
            <span className="font-medium text-foreground">{seg.label}</span>
            <span className="tabular-nums text-foreground font-semibold">
              {seg.pct}%
            </span>
            <span className="tabular-nums text-muted-foreground">
              ({Math.round(seg.kcal)} kcal)
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default MacroDonutChart;
