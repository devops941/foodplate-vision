import { useQuery } from '@tanstack/react-query';
import { listImages } from '../api/images';
import type { ImageRecord } from '../types';

export function useImages() {
  return useQuery<ImageRecord[], Error>({
    queryKey: ['images'],
    queryFn: listImages,
  });
}
