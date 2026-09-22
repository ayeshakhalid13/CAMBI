// Report hooks — generate, poll, list, export.

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getApiClient } from "../lib/api-client";
import { queryKeys } from "../lib/query-keys";
import type {
  GenerateReportRequest,
  ReportDetail,
  ReportGenerationAccepted,
  PaginatedResponse,
  Report,
  ReportListParams,
} from "../types/api";

export function useGenerateReport() {
  const client = getApiClient();
  const qc = useQueryClient();

  return useMutation<ReportGenerationAccepted, Error, GenerateReportRequest>({
    mutationFn: (data) => client.generateReport(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.reports.lists() });
    },
  });
}

export function useReport(id: string) {
  const client = getApiClient();

  return useQuery<ReportDetail, Error>({
    queryKey: queryKeys.reports.detail(id),
    queryFn: () => client.getReport(id),
    enabled: !!id,
    // Poll while processing
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data?.status === "processing") return 3_000;
      return false;
    },
  });
}

export function useReports(params?: ReportListParams) {
  const client = getApiClient();

  return useQuery<PaginatedResponse<Report>, Error>({
    queryKey: queryKeys.reports.list(params),
    queryFn: () => client.listReports(params),
    staleTime: 2 * 60 * 1000,
  });
}

export function useExportReport() {
  const client = getApiClient();

  return useMutation<Blob, Error, { id: string; format: "pdf" | "csv" }>({
    mutationFn: ({ id, format }) => client.exportReport(id, format),
  });
}
