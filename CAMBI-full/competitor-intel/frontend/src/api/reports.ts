import apiClient from './client';
import { Report, PaginatedResponse } from '../types';

export interface ReportFilters {
  search?: string;
  type?: string;
  status?: string;
  page?: number;
  pageSize?: number;
}

export async function getReports(filters: ReportFilters = {}): Promise<PaginatedResponse<Report>> {
  const params = new URLSearchParams();
  if (filters.search) params.append('search', filters.search);
  if (filters.type) params.append('type', filters.type);
  if (filters.status) params.append('status', filters.status);
  if (filters.page) params.append('page', filters.page.toString());
  if (filters.pageSize) params.append('page_size', filters.pageSize.toString());

  const response = await apiClient.get<PaginatedResponse<Report>>('/reports', { params });
  return response.data;
}

export async function getReport(id: string): Promise<Report> {
  const response = await apiClient.get<Report>(`/reports/${id}`);
  return response.data;
}

export async function createReport(data: Partial<Report>): Promise<Report> {
  const response = await apiClient.post<Report>('/reports', data);
  return response.data;
}

export async function updateReport(id: string, data: Partial<Report>): Promise<Report> {
  const response = await apiClient.put<Report>(`/reports/${id}`, data);
  return response.data;
}

export async function deleteReport(id: string): Promise<void> {
  await apiClient.delete(`/reports/${id}`);
}

export async function publishReport(id: string): Promise<Report> {
  const response = await apiClient.post<Report>(`/reports/${id}/publish`);
  return response.data;
}

export async function generateReport(competitorIds: string[], type: string): Promise<Report> {
  const response = await apiClient.post<Report>('/reports/generate', { competitorIds, type });
  return response.data;
}
