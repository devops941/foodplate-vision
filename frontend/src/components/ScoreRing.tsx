import { cn } from '@/lib/utils';
import { statusColors } from '@/lib/format';
import type { OverallStatus } from '@/types';

interface ScoreRingProps {
  score: number;
  status: OverallStatus;
  size?: number;
  strokeWidth?: number;
  className?: string;
}

export function ScoreRing({
  score,
  status,
  size = 96,
  strokeWidth = 8,
  className,
}: ScoreRingProps) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const pct = Math.min(100, Math.max(0, score));
  const offset = circumference - (pct / 100) * circumference;
  const colors = statusColors(status);

  return (
    <div
      className={cn('relative inline-flex items-center justify-center', className)}
      style={{ width: size, height: size }}
      role="img"
      aria-label={`Quality score ${score} out of 100 — ${status}`}
    >
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        fill="none"
        aria-hidden="true"
        className="-rotate-90"
      >
        {/* Track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          className="stroke-muted"
        />
        {/* Progress arc */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className={cn('transition-all duration-700', colors.ring)}
        />
      </svg>
      {/* Score label */}
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={cn('text-xl font-black leading-none', colors.text)}>
          {Math.round(score)}
        </span>
        <span className="text-[9px] font-semibold text-muted-foreground uppercase tracking-wider mt-0.5">
          /100
        </span>
      </div>
    </div>
  );
}
