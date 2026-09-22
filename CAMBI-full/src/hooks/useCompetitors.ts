// Competitor hooks — CRUD + list with pagination.

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getApiClient } from "../lib/api-client";
import { queryKeys } from "../lib/query-keys";
import type {
  CompetitorListParams,
  CreateCompetitorRequest,
  UpdateCompetitorRequest,
  PaginatedResponse,
  Competitor,
  CompetitorDetail,
} from "../types/api";

export function useCompetitors(params?: CompetitorListParams) {
  const client = getApiClient();

  return useQuery<PaginatedResponse<Competitor>, Error>({
    queryKey: queryKeys.competitors.list(params),
    queryFn: () => client.listCompetitors(params),
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
}

export function useCompetitor(id: string) {
  const client = getApiClient();

  return useQuery<CompetitorDetail, Error>({
    queryKey: queryKeys.competitors.detail(id),
    queryFn: () => client.getCompetitor(id),
    enabled: !!id,
  });
}

export function useCreateCompetitor() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<Competitor, Error, CreateCompetitorRequest>({
    mutationFn: (data) => client.createCompetitor(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.competitors.lists() });
    },
  });
}

export function useUpdateCompetitor() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<Competitor, Error, { id: string; data: UpdateCompetitorRequest }>({
    mutationFn: ({ id, data }) => client.updateCompetitor(id, data),
    onSuccess: (_result, { id }) => {
      qc.invalidateQueries({ queryKey: queryKeys.competitors.detail(id) });
      qc.invalidateQueries({ queryKey: queryKeys.competitors.lists() });
    },
  });
}

export function useDeleteCompetitor() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<void, Error, string>({
    mutationFn: (id) => client.deleteCompetitor(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.competitors.all });
    },
  });
}
