import { Link, useLocation } from 'react-router-dom';
import { Leaf } from 'lucide-react';
import { useHealth } from '@/hooks/useHealth';
import { ThemeToggle } from '@/components/ThemeToggle';
import { cn } from '@/lib/utils';

export function Navbar() {
  const { data, isError, isPending } = useHealth();
  const location = useLocation();

  const online = !isPending && !isError && data?.status === 'ok';
  const offline = isError;

  return (
    <header className="sticky top-0 z-40 w-full border-b border-white/15 bg-[#1F7A4D] shadow-md">
      <div className="mx-auto max-w-[1600px] px-4 sm:px-6 lg:px-8">
        <div className="flex h-16 items-center justify-between gap-4">
          {/* Brand */}
          <Link
            to="/"
            className="flex items-center gap-2.5 group focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/70 rounded-md"
            aria-label="FoodPlate Vision — home"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/20 ring-1 ring-white/30 group-hover:bg-white/30 transition-colors">
              <Leaf className="h-4 w-4 text-white" aria-hidden="true" />
            </span>
            <div className="hidden sm:block">
              <p className="text-sm font-bold text-white leading-tight">
                FoodPlate Vision
              </p>
              <p className="text-[10px] text-teal-100/80 leading-tight max-w-[260px] truncate">
                Meal Image Ingredient, Portion &amp; Nutrition Intelligence
              </p>
            </div>
            <span className="sm:hidden text-sm font-bold text-white">FPV</span>
          </Link>

          {/* Nav links + status */}
          <nav className="flex items-center gap-1 overflow-x-auto" aria-label="Main navigation">
            {[
              { to: '/', label: 'Dashboard' },
              { to: '/daily', label: 'Daily' },
              { to: '/history', label: 'History' },
              { to: '/evaluation', label: 'Evaluation' },
              { to: '/profile', label: 'Profile' },
            ].map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className={cn(
                  'rounded-md px-2.5 py-1.5 text-sm font-medium transition-colors whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#F4A261]',
                  location.pathname === item.to
                    ? 'bg-white/20 text-white border-b-2 border-[#F4A261]'
                    : 'text-emerald-100 hover:bg-white/10 hover:text-white'
                )}
              >
                {item.label}
              </Link>
            ))}

            <div className="ml-2">
              <ThemeToggle />
            </div>

            {/* Backend status dot */}
            <div
              className="ml-3 flex items-center gap-1.5 rounded-full bg-white/10 px-2.5 py-1"
              title={
                isPending
                  ? 'Connecting to backend…'
                  : online
                  ? `Backend online — ${data?.service} v${data?.version}`
                  : 'Backend offline'
              }
            >
              <span
                className={cn(
                  'h-2 w-2 rounded-full',
                  isPending
                    ? 'bg-amber-300 animate-pulse'
                    : online
                    ? 'bg-emerald-300'
                    : offline
                    ? 'bg-red-400'
                    : 'bg-slate-400'
                )}
                aria-hidden="true"
              />
              <span className="hidden sm:inline text-[11px] text-teal-100 font-medium">
                {isPending ? 'connecting' : online ? 'online' : 'offline'}
              </span>
            </div>
          </nav>
        </div>
      </div>
    </header>
  );
}
