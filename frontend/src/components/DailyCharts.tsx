import type { CalorieSummary, MicroRadarPoint } from '@/types';

export function CalorieRingChart({ summary }: { summary: CalorieSummary }) {
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const clampedPct = Math.min(100, Math.max(0, summary.pct_of_target));
  const dash = (clampedPct / 100) * circumference;

  return (
    <div className="flex items-center gap-4">
      <svg width={116} height={116} viewBox="0 0 110 110" className="shrink-0">
        <circle
          cx="55"
          cy="55"
          r={radius}
          fill="none"
          stroke="currentColor"
          className="text-muted/40"
          strokeWidth="12"
        />
        <circle
          cx="55"
          cy="55"
          r={radius}
          fill="none"
          stroke="#0D9488"
          strokeWidth="12"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circumference - dash}`}
          transform="rotate(-90 55 55)"
        />
        <text
          x="55"
          y="51"
          textAnchor="middle"
          className="fill-foreground font-bold"
          fontSize="14"
        >
          {Math.round(summary.total_kcal)}
        </text>
        <text
          x="55"
          y="65"
          textAnchor="middle"
          className="fill-muted-foreground"
          fontSize="9"
        >
          / {Math.round(summary.target_kcal)} kcal
        </text>
      </svg>

      <div className="space-y-1 text-xs">
        <p className="font-semibold text-foreground">
          {summary.pct_of_target}% of daily energy target
        </p>
        <p className="text-muted-foreground">
          {summary.total_kcal >= summary.target_kcal
            ? `${Math.round(summary.total_kcal - summary.target_kcal)} kcal above target`
            : `${Math.round(summary.target_kcal - summary.total_kcal)} kcal remaining`}
        </p>
      </div>
    </div>
  );
}

export function MealStackedBar({ summary }: { summary: CalorieSummary }) {
  const total = Math.max(
    1,
    summary.breakfast_kcal + summary.lunch_kcal + summary.snacks_kcal + summary.dinner_kcal
  );
  const meals = [
    { label: 'Breakfast', val: summary.breakfast_kcal, color: '#F59E0B' },
    { label: 'Lunch', val: summary.lunch_kcal, color: '#0D9488' },
    { label: 'Snacks', val: summary.snacks_kcal, color: '#8B5CF6' },
    { label: 'Dinner', val: summary.dinner_kcal, color: '#3B82F6' },
  ];

  return (
    <div className="space-y-2.5">
      <div className="h-5 w-full rounded-full overflow-hidden bg-muted flex">
        {meals.map((m) => {
          const pct = (m.val / total) * 100;
          if (pct <= 0) return null;
          return (
            <div
              key={m.label}
              style={{ width: `${pct}%`, backgroundColor: m.color }}
              title={`${m.label}: ${Math.round(m.val)} kcal`}
            />
          );
        })}
      </div>
      <div className="grid grid-cols-2 gap-1.5 text-xs">
        {meals.map((m) => (
          <div key={m.label} className="flex items-center gap-1.5">
            <span
              className="w-2.5 h-2.5 rounded-sm shrink-0"
              style={{ backgroundColor: m.color }}
            />
            <span className="text-muted-foreground">{m.label}:</span>
            <span className="font-medium text-foreground tabular-nums">
              {Math.round(m.val)} kcal
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function MicroRadarChart({ points }: { points: MicroRadarPoint[] }) {
  if (points.length < 3) return null;
  const cx = 135;
  const cy = 120;
  const maxR = 82;
  const n = points.length;

  const angleFor = (idx: number) => (Math.PI * 2 * idx) / n - Math.PI / 2;
  const ptAt = (idx: number, pct: number) => {
    const r = (Math.min(130, Math.max(0, pct)) / 130) * maxR;
    const a = angleFor(idx);
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)] as const;
  };

  const rings = [50, 80, 100];
  const polyCoords = points
    .map((p, i) => ptAt(i, p.pct_of_target).join(','))
    .join(' ');

  return (
    <svg viewBox="0 0 270 240" className="w-full max-w-[280px] mx-auto">
      {/* Reference rings */}
      {rings.map((ringPct) => {
        const ringPts = points
          .map((_, i) => ptAt(i, ringPct).join(','))
          .join(' ');
        return (
          <polygon
            key={ringPct}
            points={ringPts}
            fill="none"
            stroke="currentColor"
            className={ringPct === 100 ? 'text-emerald-400/70' : 'text-border'}
            strokeDasharray={ringPct === 80 ? '3 3' : undefined}
            strokeWidth={1}
          />
        );
      })}

      {/* Spokes + labels */}
      {points.map((p, i) => {
        const [x, y] = ptAt(i, 130);
        const [lx, ly] = ptAt(i, 148);
        return (
          <g key={p.key}>
            <line
              x1={cx}
              y1={cy}
              x2={x}
              y2={y}
              stroke="currentColor"
              className="text-border"
              strokeWidth={1}
            />
            <text
              x={lx}
              y={ly}
              textAnchor="middle"
              dominantBaseline="middle"
              fontSize="8.5"
              className="fill-muted-foreground font-medium"
            >
              {p.label.replace('Vitamin ', 'Vit ')}
            </text>
          </g>
        );
      })}

      {/* Data polygon */}
      <polygon
        points={polyCoords}
        fill="rgba(13, 148, 136, 0.25)"
        stroke="#0D9488"
        strokeWidth={2}
      />
    </svg>
  );
}
