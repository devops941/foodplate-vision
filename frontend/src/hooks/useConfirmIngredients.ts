import { useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  confirmIngredients,
  type IngredientsConfirmationPayload,
} from '../api/images';
import type { ImageRecord } from '../types';

interface ConfirmVariables {
  id: string;
  payload: IngredientsConfirmationPayload;
  silent?: boolean;
}

export function useConfirmIngredients() {
  const queryClient = useQueryClient();

  return useMutation<ImageRecord, Error, ConfirmVariables>({
    mutationFn: ({ id, payload }) => confirmIngredients(id, payload),
    onSuccess: (updated, vars) => {
      queryClient.setQueryData(['images', vars.id], updated);
      void queryClient.invalidateQueries({ queryKey: ['images'] });
      if (!vars.silent) {
        toast.success('Ingredients saved');
      }
    },
    onError: (err) => {
      toast.error('Failed to save ingredients', { description: err.message });
    },
  });
}
