// React Query key factory
// Centralized cache keys for consistent invalidation.

import type {
  CompetitorListParams,
  CompetitorTrendsParams,
  ReportListParams,
} from "../types/api";

export const queryKeys = {
  // Auth
  auth: {
    all: ["auth"] as const,
    me: () => [...queryKeys.auth.all, "me"] as const,
  },

  // Competitors
  competitors: {
    all: ["competitors"] as const,
    lists: () => [...queryKeys.competitors.all, "list"] as const,
    list: (params?: CompetitorListParams) =>
      [...queryKeys.competitors.lists(), params] as const,
    details: () => [...queryKeys.competitors.all, "detail"] as const,
    detail: (id: string) => [...queryKeys.competitors.details(), id] as const,
  },

  // Reports
  reports: {
    all: ["reports"] as const,
    lists: () => [...queryKeys.reports.all, "list"] as const,
    list: (params?: ReportListParams) =>
      [...queryKeys.reports.lists(), params] as const,
    details: () => [...queryKeys.reports.all, "detail"] as const,
    detail: (id: string) => [...queryKeys.reports.details(), id] as const,
  },

  // Analytics
  analytics: {
    all: ["analytics"] as const,
    dashboard: () => [...queryKeys.analytics.all, "dashboard"] as const,
    trends: {
      all: () => [...queryKeys.analytics.all, "trends"] as const,
      detail: (params: CompetitorTrendsParams) =>
        [...queryKeys.analytics.trends.all(), params] as const,
    },
  },

  // Webhooks
  webhooks: {
    all: ["webhooks"] as const,
    lists: () => [...queryKeys.webhooks.all, "list"] as const,
  },

  // Account
  account: {
    all: ["account"] as const,
    detail: () => [...queryKeys.account.all, "detail"] as const,
    usage: () => [...queryKeys.account.all, "usage"] as const,
  },
} as const;
