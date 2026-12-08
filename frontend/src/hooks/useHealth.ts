import { useQuery } from '@tanstack/react-query';
import { getHealth } from '../api/images';
import type { HealthResponse } from '../types';

export function useHealth() {
  return useQuery<HealthResponse, Error>({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 15_000,
    retry: false,
  });
}
