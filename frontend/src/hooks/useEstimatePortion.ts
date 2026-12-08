import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  estimatePortion,
  type PortionEstimatePayload,
} from '../api/images';
import type { PortionEstimateResult } from '../types';

interface EstimateVariables {
  id: string;
  payload: PortionEstimatePayload;
}

export function useEstimatePortion() {
  const queryClient = useQueryClient();

  return useMutation<PortionEstimateResult, Error, EstimateVariables>({
    mutationFn: ({ id, payload }) => estimatePortion(id, payload),
    onSuccess: (_data, vars) => {
      void queryClient.invalidateQueries({ queryKey: ['images', vars.id] });
      void queryClient.invalidateQueries({ queryKey: ['images'] });
      toast.success('Portion estimates updated');
    },
    onError: (err) => {
      toast.error('Portion estimation failed', { description: err.message });
    },
  });
}
