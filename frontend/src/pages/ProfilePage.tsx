import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Settings, User, CheckCircle2 } from 'lucide-react';
import { toast } from 'sonner';
import { getNutritionProfile, updateNutritionProfile } from '@/api/nutrition';
import { ThemeToggle } from '@/components/ThemeToggle';
import { Skeleton } from '@/components/ui/skeleton';
import type { ReferenceStandard, UserProfile } from '@/types';

export default function ProfilePage() {
  const queryClient = useQueryClient();
  const { data: profile, isLoading } = useQuery({
    queryKey: ['nutrition', 'profile'],
    queryFn: getNutritionProfile,
  });

  const mutation = useMutation({
    mutationFn: updateNutritionProfile,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['nutrition'] });
      toast.success('Profile settings saved');
    },
    onError: (err: Error) => toast.error('Save failed', { description: err.message }),
  });

  function updateField<K extends keyof UserProfile>(key: K, value: UserProfile[K]) {
    if (!profile) return;
    mutation.mutate({ ...profile, [key]: value });
  }

  return (
    <div className="mx-auto w-full max-w-3xl px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
          <User className="w-6 h-6 text-primary" />
          Profile &amp; Settings
        </h1>
        <p className="text-sm text-muted-foreground">
          Configure your personal nutrition reference standard, diet type, and appearance.
        </p>
      </div>

      {isLoading || !profile ? (
        <Skeleton className="h-64 rounded-2xl" />
      ) : (
        <div className="rounded-2xl border border-border bg-card p-6 shadow-sm space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">
                Reference Standard
              </label>
              <select
                value={profile.reference_standard}
                onChange={(e) =>
                  updateField('reference_standard', e.target.value as ReferenceStandard)
                }
                className="w-full h-9 px-3 text-sm rounded-lg border border-input bg-background text-foreground"
              >
                <option value="ICMR_NIN_2020">ICMR-NIN 2020 RDA / EAR (India)</option>
                <option value="WHO">WHO / FAO Daily Reference</option>
                <option value="US_DV">US FDA Daily Values</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">Diet Type</label>
              <select
                value={profile.diet_type}
                onChange={(e) =>
                  updateField('diet_type', e.target.value as UserProfile['diet_type'])
                }
                className="w-full h-9 px-3 text-sm rounded-lg border border-input bg-background text-foreground"
              >
                <option value="vegetarian">Vegetarian</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="non_veg">Non-Vegetarian</option>
                <option value="vegan">Vegan</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">Age Group</label>
              <select
                value={profile.age_group}
                onChange={(e) =>
                  updateField('age_group', e.target.value as UserProfile['age_group'])
                }
                className="w-full h-9 px-3 text-sm rounded-lg border border-input bg-background text-foreground"
              >
                <option value="teen">Teen</option>
                <option value="adult">Adult</option>
                <option value="senior">Senior</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">Sex</label>
              <select
                value={profile.sex}
                onChange={(e) => updateField('sex', e.target.value as UserProfile['sex'])}
                className="w-full h-9 px-3 text-sm rounded-lg border border-input bg-background text-foreground"
              >
                <option value="male">Male</option>
                <option value="female">Female</option>
              </select>
            </div>

            <div className="space-y-1.5 sm:col-span-2">
              <label className="text-xs font-medium text-muted-foreground">
                Activity Level
              </label>
              <select
                value={profile.activity_level}
                onChange={(e) =>
                  updateField(
                    'activity_level',
                    e.target.value as UserProfile['activity_level']
                  )
                }
                className="w-full h-9 px-3 text-sm rounded-lg border border-input bg-background text-foreground"
              >
                <option value="sedentary">Sedentary</option>
                <option value="moderate">Moderate</option>
                <option value="heavy">Heavy</option>
              </select>
            </div>
          </div>

          <div className="flex items-center justify-between pt-4 border-t border-border">
            <div className="flex items-center gap-2 text-sm text-foreground">
              <Settings className="w-4 h-4 text-primary" />
              <span>Theme (Light / Dark mode)</span>
            </div>
            <div className="rounded-lg bg-primary p-0.5">
              <ThemeToggle />
            </div>
          </div>

          {mutation.isSuccess && (
            <p className="text-xs text-emerald-700 flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5" />
              All daily &amp; gap targets automatically reflect your saved profile.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
