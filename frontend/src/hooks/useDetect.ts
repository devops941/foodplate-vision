import { useMutation, useQueryClient } from '@tanstack/react-query';
import { detectImage } from '../api/images';
import { toast } from 'sonner';
import type { DetectionResult } from '../types';

interface DetectVariables {
  id: string;
  threshold?: number;
}

export function useDetect() {
  const queryClient = useQueryClient();

  return useMutation<DetectionResult, Error, DetectVariables>({
    mutationFn: ({ id, threshold }) => detectImage(id, threshold),
    onSuccess: (data, vars) => {
      void queryClient.invalidateQueries({ queryKey: ['images', vars.id] });
      void queryClient.invalidateQueries({ queryKey: ['images'] });
      toast.success(`Detected ${data.regions.length} region(s)`);
    },
    onError: (err) => {
      toast.error('Detection failed', { description: err.message });
    },
  });
}
