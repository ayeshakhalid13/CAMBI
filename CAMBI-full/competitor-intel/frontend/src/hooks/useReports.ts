import { useQuery, useMutation, useQueryClient } from 'react-query';
import {
  getReports,
  getReport,
  createReport,
  updateReport,
  deleteReport,
  publishReport,
  ReportFilters,
} from '../api/reports';
import { Report } from '../types';

export function useReports(filters: ReportFilters = {}) {
  return useQuery(['reports', filters], () => getReports(filters), {
    keepPreviousData: true,
  });
}

export function useReport(id: string) {
  return useQuery(['report', id], () => getReport(id), {
    enabled: !!id,
  });
}

export function useCreateReport() {
  const queryClient = useQueryClient();

  return useMutation(createReport, {
    onSuccess: () => {
      queryClient.invalidateQueries('reports');
    },
  });
}

export function useUpdateReport() {
  const queryClient = useQueryClient();

  return useMutation(
    ({ id, data }: { id: string; data: Partial<Report> }) => updateReport(id, data),
    {
      onSuccess: (_, variables) => {
        queryClient.invalidateQueries('reports');
        queryClient.invalidateQueries(['report', variables.id]);
      },
    },
  );
}

export function useDeleteReport() {
  const queryClient = useQueryClient();

  return useMutation(deleteReport, {
    onSuccess: () => {
      queryClient.invalidateQueries('reports');
    },
  });
}

export function usePublishReport() {
  const queryClient = useQueryClient();

  return useMutation(publishReport, {
    onSuccess: (data) => {
      queryClient.invalidateQueries('reports');
      queryClient.invalidateQueries(['report', data.id]);
    },
  });
}
