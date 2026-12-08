import { useQuery } from '@tanstack/react-query';
import { getHealthBenefits } from '../api/images';
import type { HealthBenefitsResponse } from '../types';

export function useHealthBenefits(id: string, enabled: boolean, revisionKey: string) {
  return useQuery<HealthBenefitsResponse, Error>({
    queryKey: ['images', id, 'health-benefits', revisionKey],
    queryFn: () => getHealthBenefits(id),
    enabled: Boolean(id) && enabled,
  });
}
