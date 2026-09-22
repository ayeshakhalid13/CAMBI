// Analytics hooks — dashboard metrics, competitor trends.

import { useQuery } from "@tanstack/react-query";
import { getApiClient } from "../lib/api-client";
import { queryKeys } from "../lib/query-keys";
import type { DashboardMetrics, CompetitorTrends, CompetitorTrendsParams } from "../types/api";

export function useDashboard() {
  const client = getApiClient();

  return useQuery<DashboardMetrics, Error>({
    queryKey: queryKeys.analytics.dashboard(),
    queryFn: () => client.getDashboard(),
    staleTime: 5 * 60 * 1000, // 5 minutes — dashboard data is less volatile
  });
}

export function useCompetitorTrends(params: CompetitorTrendsParams) {
  const client = getApiClient();

  return useQuery<CompetitorTrends, Error>({
    queryKey: queryKeys.analytics.trends.detail(params),
    queryFn: () => client.getCompetitorTrends(params),
    enabled: !!params.competitor_id,
    staleTime: 5 * 60 * 1000,
  });
}
