import { useMutation, useQueryClient } from '@tanstack/react-query';
import { uploadImage } from '../api/images';
import { toast } from 'sonner';
import type { ImageRecord, MealType } from '../types';

interface UploadVariables {
  file: File;
  acknowledged: boolean;
  meal_type?: MealType;
  logged_date?: string;
}

export function useUploadImage() {
  const queryClient = useQueryClient();

  return useMutation<ImageRecord, Error, UploadVariables>({
    mutationFn: (vars: UploadVariables) =>
      uploadImage(vars.file, vars.acknowledged, vars.meal_type, vars.logged_date),
    onSuccess: (data) => {
      void queryClient.invalidateQueries({ queryKey: ['images'] });
      toast.success('Image uploaded', {
        description: `${data.filename} analysed — score ${data.quality.score}/100`,
      });
    },
    onError: (err) => {
      toast.error('Upload failed', { description: err.message });
    },
  });
}
