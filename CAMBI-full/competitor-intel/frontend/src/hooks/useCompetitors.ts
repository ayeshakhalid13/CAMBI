import { useQuery, useMutation, useQueryClient } from 'react-query';
import {
  getCompetitors,
  getCompetitor,
  createCompetitor,
  updateCompetitor,
  deleteCompetitor,
  CompetitorFilters,
} from '../api/competitors';
import { Competitor } from '../types';

export function useCompetitors(filters: CompetitorFilters = {}) {
  return useQuery(['competitors', filters], () => getCompetitors(filters), {
    keepPreviousData: true,
  });
}

export function useCompetitor(id: string) {
  return useQuery(['competitor', id], () => getCompetitor(id), {
    enabled: !!id,
  });
}

export function useCreateCompetitor() {
  const queryClient = useQueryClient();

  return useMutation(createCompetitor, {
    onSuccess: () => {
      queryClient.invalidateQueries('competitors');
    },
  });
}

export function useUpdateCompetitor() {
  const queryClient = useQueryClient();

  return useMutation(
    ({ id, data }: { id: string; data: Partial<Competitor> }) => updateCompetitor(id, data),
    {
      onSuccess: (_, variables) => {
        queryClient.invalidateQueries('competitors');
        queryClient.invalidateQueries(['competitor', variables.id]);
      },
    },
  );
}

export function useDeleteCompetitor() {
  const queryClient = useQueryClient();

  return useMutation(deleteCompetitor, {
    onSuccess: () => {
      queryClient.invalidateQueries('competitors');
    },
  });
}
