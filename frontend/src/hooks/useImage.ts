import { useQuery } from '@tanstack/react-query';
import { getImage } from '../api/images';
import type { ImageRecord } from '../types';

export function useImage(id: string) {
  return useQuery<ImageRecord, Error>({
    queryKey: ['images', id],
    queryFn: () => getImage(id),
    enabled: Boolean(id),
  });
}
