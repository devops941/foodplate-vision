import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { analyzeNutrition } from '../api/images';
import type { NutritionAnalysisResult } from '../types';

export function useAnalyzeNutrition() {
  const queryClient = useQueryClient();

  return useMutation<NutritionAnalysisResult, Error, string>({
    mutationFn: (id) => analyzeNutrition(id),
    onSuccess: (_data, id) => {
      void queryClient.invalidateQueries({ queryKey: ['images', id] });
      void queryClient.invalidateQueries({ queryKey: ['images'] });
      toast.success('Nutrition analysis updated');
    },
    onError: (err) => {
      toast.error('Nutrition analysis failed', { description: err.message });
    },
  });
}
