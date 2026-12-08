import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { cn } from '@/lib/utils';

interface EstimatedValueProps {
  value: string;
  estimated?: boolean;
  basis?: string;
  className?: string;
}

export function EstimatedValue({
  value,
  estimated = true,
  basis = 'Estimated from calibrated plate geometry and food composition data',
  className,
}: EstimatedValueProps) {
  if (!estimated) {
    return <span className={cn('tabular-nums font-semibold', className)}>{value}</span>;
  }

  return (
    <TooltipProvider delayDuration={150}>
      <Tooltip>
        <TooltipTrigger asChild>
          <span
            tabIndex={0}
            className={cn(
              'italic tabular-nums underline decoration-dotted decoration-muted-foreground/60 cursor-help',
              className
            )}
          >
            {'\u2248'} {value}
          </span>
        </TooltipTrigger>
        <TooltipContent side="top" className="max-w-xs text-xs">
          <p>{basis}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

export default EstimatedValue;
