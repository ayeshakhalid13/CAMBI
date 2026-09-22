import apiClient from './client';
import { Competitor, PaginatedResponse } from '../types';

export interface CompetitorFilters {
  search?: string;
  industry?: string;
  threatLevel?: string;
  status?: string;
  page?: number;
  pageSize?: number;
}

export async function getCompetitors(filters: CompetitorFilters = {}): Promise<PaginatedResponse<Competitor>> {
  const params = new URLSearchParams();
  if (filters.search) params.append('search', filters.search);
  if (filters.industry) params.append('industry', filters.industry);
  if (filters.threatLevel) params.append('threat_level', filters.threatLevel);
  if (filters.status) params.append('status', filters.status);
  if (filters.page) params.append('page', filters.page.toString());
  if (filters.pageSize) params.append('page_size', filters.pageSize.toString());

  const response = await apiClient.get<PaginatedResponse<Competitor>>('/competitors', { params });
  return response.data;
}

export async function getCompetitor(id: string): Promise<Competitor> {
  const response = await apiClient.get<Competitor>(`/competitors/${id}`);
  return response.data;
}

export async function createCompetitor(data: Partial<Competitor>): Promise<Competitor> {
  const response = await apiClient.post<Competitor>('/competitors', data);
  return response.data;
}

export async function updateCompetitor(id: string, data: Partial<Competitor>): Promise<Competitor> {
  const response = await apiClient.put<Competitor>(`/competitors/${id}`, data);
  return response.data;
}

export async function deleteCompetitor(id: string): Promise<void> {
  await apiClient.delete(`/competitors/${id}`);
}

export async function getCompetitorStats(): Promise<{
  total: number;
  byThreatLevel: { level: string; count: number }[];
  byIndustry: { industry: string; count: number }[];
}> {
  const response = await apiClient.get('/competitors/stats');
  return response.data;
}
