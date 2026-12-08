import { useMutation } from '@tanstack/react-query';
import { analyzeImage } from '../api/images';
import { toast } from 'sonner';
import type { QualityReport } from '../types';

export function useAnalyzeImage() {
  return useMutation<QualityReport, Error, File>({
    mutationFn: (file: File) => analyzeImage(file),
    onError: (err) => {
      toast.error('Quality check failed', { description: err.message });
    },
  });
}
