import { useState, useEffect } from 'react';
import {
  Camera,
  Ruler,
  Sun,
  Maximize2,
  Focus,
  ChevronDown,
  ChevronUp,
  Lightbulb,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';

interface Tip {
  icon: React.ReactNode;
  title: string;
  detail: string;
}

const TIPS: Tip[] = [
  {
    icon: <Camera className="w-4 h-4 text-teal-600" aria-hidden="true" />,
    title: 'Shoot top-down',
    detail: 'Position the camera directly above the plate for the most accurate plate-visibility and portion measurements.',
  },
  {
    icon: <Ruler className="w-4 h-4 text-teal-600" aria-hidden="true" />,
    title: 'Include a reference object',
    detail: 'Place a coin, credit card, or spoon beside the plate so the system can estimate real-world portion sizes.',
  },
  {
    icon: <Sun className="w-4 h-4 text-amber-500" aria-hidden="true" />,
    title: 'Use good, even lighting',
    detail: 'Natural daylight or soft overhead lighting works best. Avoid direct flash — it causes glare and washes out colours.',
  },
  {
    icon: <Maximize2 className="w-4 h-4 text-teal-600" aria-hidden="true" />,
    title: 'Keep the whole plate in frame',
    detail: 'The entire plate edge should be visible. Cropped plates reduce ingredient-detection accuracy.',
  },
  {
    icon: <Focus className="w-4 h-4 text-teal-600" aria-hidden="true" />,
    title: 'Hold steady and tap to focus',
    detail: 'Tap the food on your screen before capturing to lock focus. Blurry images fail the sharpness check.',
  },
];

export function CaptureTipsPanel() {
  // Default expanded on desktop (>= 768 px), collapsed on mobile.
  const [expanded, setExpanded] = useState<boolean>(() => {
    if (typeof window !== 'undefined') {
      return window.innerWidth >= 768;
    }
    return true;
  });

  // Keep in sync if the window is resized across the breakpoint.
  useEffect(() => {
    function handleResize() {
      setExpanded(window.innerWidth >= 768);
    }
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  return (
    <Card className="border-teal-200 bg-teal-50/60 overflow-hidden">
      {/* Header / toggle */}
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        aria-expanded={expanded}
        aria-controls="capture-tips-body"
        className={cn(
          'w-full flex items-center justify-between gap-3 px-5 py-3.5',
          'text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-500 focus-visible:ring-offset-1',
          'transition-colors hover:bg-teal-100/60'
        )}
      >
        <div className="flex items-center gap-2.5">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-teal-100 ring-1 ring-teal-300">
            <Lightbulb className="w-4 h-4 text-teal-700" aria-hidden="true" />
          </span>
          <span className="text-sm font-semibold text-teal-900">
            Guided capture tips
          </span>
          <span className="hidden sm:inline text-xs text-teal-600 font-normal">
            — follow these for the best quality score
          </span>
        </div>
        <span className="shrink-0 text-teal-600">
          {expanded ? (
            <ChevronUp className="w-4 h-4" aria-hidden="true" />
          ) : (
            <ChevronDown className="w-4 h-4" aria-hidden="true" />
          )}
        </span>
      </button>

      {/* Body */}
      <div
        id="capture-tips-body"
        role="region"
        aria-label="Capture tips"
        className={cn(
          'transition-all duration-300 overflow-hidden',
          expanded ? 'max-h-[600px] opacity-100' : 'max-h-0 opacity-0'
        )}
      >
        <CardContent className="px-5 pb-4 pt-0">
          <ol className="space-y-3" role="list">
            {TIPS.map((tip, i) => (
              <li key={i} className="flex items-start gap-3">
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white ring-1 ring-teal-200">
                  {tip.icon}
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-teal-900 leading-snug">
                    {tip.title}
                  </p>
                  <p className="text-xs text-teal-700/80 leading-relaxed mt-0.5">
                    {tip.detail}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </CardContent>
      </div>
    </Card>
  );
}

export default CaptureTipsPanel;
