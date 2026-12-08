import { useMutation, useQueryClient } from '@tanstack/react-query';
import { deleteImage } from '../api/images';
import { toast } from 'sonner';
import type { DeleteResponse } from '../types';

export function useDeleteImage() {
  const queryClient = useQueryClient();

  return useMutation<DeleteResponse, Error, string>({
    mutationFn: (id: string) => deleteImage(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['images'] });
      toast.success('Image deleted');
    },
    onError: (err) => {
      toast.error('Delete failed', { description: err.message });
    },
  });
}
