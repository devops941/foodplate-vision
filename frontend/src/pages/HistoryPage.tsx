import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { History, Search, Utensils, ArrowRight } from 'lucide-react';
import { useImages } from '@/hooks/useImages';
import { imageFileUrl, updateMealLog } from '@/api/images';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { relativeTime } from '@/lib/format';
import type { MealType } from '@/types';

export default function HistoryPage() {
  const { data: images, isLoading } = useImages();
  const [search, setSearch] = useState('');
  const [mealFilter, setMealFilter] = useState<'all' | MealType>('all');
  const queryClient = useQueryClient();

  const mealLogMutation = useMutation({
    mutationFn: ({ id, meal_type, logged_date }: { id: string; meal_type: MealType; logged_date: string }) =>
      updateMealLog(id, meal_type, logged_date),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['images'] });
      void queryClient.invalidateQueries({ queryKey: ['nutrition'] });
      toast.success('Meal slot updated');
    },
    onError: (err: Error) => toast.error('Update failed', { description: err.message }),
  });

  const filtered = (images ?? []).filter((img) => {
    if (mealFilter !== 'all' && (img.meal_type ?? 'lunch') !== mealFilter) {
      return false;
    }
    if (search.trim()) {
      const q = search.toLowerCase();
      return (
        img.filename.toLowerCase().includes(q) ||
        (img.logged_date ?? '').includes(q)
      );
    }
    return true;
  });

  return (
    <div className="mx-auto w-full max-w-[1600px] px-4 sm:px-6 lg:px-8 py-5 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
            <History className="w-6 h-6 text-primary" />
            Meal History
          </h1>
          <p className="text-sm text-muted-foreground">
            Browse logged plate photos, filter by meal slot, and reopen any analysis.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-muted-foreground absolute left-2.5 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search filename or date…"
              aria-label="Search meal history"
              className="h-9 pl-8 pr-3 text-sm rounded-lg border border-input bg-card text-foreground focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <select
            value={mealFilter}
            onChange={(e) => setMealFilter(e.target.value as 'all' | MealType)}
            aria-label="Filter by meal slot"
            className="h-9 px-2.5 text-sm rounded-lg border border-input bg-card text-foreground"
          >
            <option value="all">All meals</option>
            <option value="breakfast">Breakfast</option>
            <option value="lunch">Lunch</option>
            <option value="snacks">Snacks</option>
            <option value="dinner">Dinner</option>
          </select>
        </div>
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-56 rounded-2xl" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-border bg-card p-12 text-center space-y-3">
          <div className="mx-auto w-14 h-14 rounded-full bg-primary/10 flex items-center justify-center">
            <Utensils className="w-7 h-7 text-primary" />
          </div>
          <p className="font-semibold text-foreground">No meals match your filters</p>
          <p className="text-sm text-muted-foreground max-w-sm mx-auto">
            Upload a plate photo from the Dashboard to start tracking ingredients, portions, and daily nutrition.
          </p>
          <Button asChild size="sm">
            <Link to="/">Upload a meal</Link>
          </Button>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((img) => {
            const imgDate = img.logged_date ?? img.created_at.slice(0, 10);
            return (
              <div
                key={img.id}
                className="group rounded-2xl border border-border bg-card overflow-hidden shadow-sm hover:shadow-md transition-shadow flex flex-col"
              >
                <Link to={`/images/${img.id}`} className="aspect-video bg-muted overflow-hidden block">
                  <img
                    src={imageFileUrl(img.id)}
                    alt={img.filename}
                    className="w-full h-full object-cover group-hover:scale-[1.02] transition-transform"
                  />
                </Link>
                <div className="p-4 space-y-2 flex-1 flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <Link
                        to={`/images/${img.id}`}
                        className="font-semibold text-sm text-foreground truncate hover:text-primary"
                      >
                        {img.filename}
                      </Link>
                      <select
                        value={img.meal_type ?? 'lunch'}
                        onChange={(e) =>
                          mealLogMutation.mutate({
                            id: img.id,
                            meal_type: e.target.value as MealType,
                            logged_date: imgDate,
                          })
                        }
                        aria-label={`Meal slot for ${img.filename}`}
                        className="h-6 px-1.5 text-[11px] rounded border border-border bg-muted/50 text-foreground shrink-0"
                      >
                        <option value="breakfast">Breakfast</option>
                        <option value="lunch">Lunch</option>
                        <option value="snacks">Snacks</option>
                        <option value="dinner">Dinner</option>
                      </select>
                    </div>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {imgDate} &middot; {relativeTime(img.created_at)}
                    </p>
                  </div>
                  <div className="flex items-center justify-between text-xs pt-1 border-t border-border/60">
                    <span className="text-muted-foreground">
                      {img.nutrition_analysis
                        ? `${Math.round(img.nutrition_analysis.macro_split.total_kcal)} kcal`
                        : `${img.detection?.regions.length ?? 0} regions`}
                    </span>
                    <Link
                      to={`/images/${img.id}`}
                      className="inline-flex items-center gap-1 text-primary font-medium hover:underline"
                    >
                      Open <ArrowRight className="w-3 h-3" />
                    </Link>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
