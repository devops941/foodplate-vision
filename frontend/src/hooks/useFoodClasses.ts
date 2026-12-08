import { useQuery } from '@tanstack/react-query';
import { getFoodClasses } from '../api/foods';
import type { FoodClassesResponse } from '../api/foods';

export function useFoodClasses() {
  return useQuery<FoodClassesResponse, Error>({
    queryKey: ['foods'],
    queryFn: getFoodClasses,
    staleTime: Infinity,
  });
}
