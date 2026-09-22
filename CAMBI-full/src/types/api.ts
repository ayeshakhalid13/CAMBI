// Competitor Intelligence SaaS — API Types
// Generated from COMPETITOR_INTEL_API_SPEC.md v1.0

// ─── Pagination ──────────────────────────────────────────────────────────────

export interface PaginationParams {
  page?: number;
  per_page?: number;
}

export interface Pagination {
  page: number;
  per_page: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface PaginatedResponse<T> {
  data: T[];
  pagination: Pagination;
}

// ─── Error ───────────────────────────────────────────────────────────────────

export type ErrorCode =
  | "bad_request"
  | "unauthorized"
  | "forbidden"
  | "not_found"
  | "conflict"
  | "validation_error"
  | "rate_limited"
  | "internal_error"
  | "service_unavailable"
  | string;

export interface ApiError {
  error: {
    code: ErrorCode;
    message: string;
    details?: Record<string, unknown>;
    request_id: string;
  };
}

// ─── Auth ────────────────────────────────────────────────────────────────────

export interface LoginRequest {
  email: string;
  password: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

export interface RefreshTokenResponse {
  access_token: string;
  expires_in: number;
}

// ─── Competitors ─────────────────────────────────────────────────────────────

export interface Competitor {
  id: string;
  name: string;
  domain: string;
  industry: string;
  status: string;
  last_scraped_at?: string;
  created_at: string;
  notes?: string;
}

export interface CompetitorDetail extends Competitor {
  latest_profile?: {
    pricing: {
      tiers: string[];
      price_range: string;
      free_trial: boolean;
    };
    features: string[];
    sentiment: {
      score: number;
      trend: "improving" | "declining" | "stable";
      source_count: number;
    };
    analyzed_at: string;
  };
  snapshot_count?: number;
}

export interface CreateCompetitorRequest {
  name: string;
  domain: string;
  industry: string;
  notes?: string;
}

export interface UpdateCompetitorRequest {
  industry?: string;
  notes?: string;
}

export interface CompetitorListParams extends PaginationParams {
  industry?: string;
  search?: string;
  sort?: string;
  order?: "asc" | "desc";
}

// ─── Reports ─────────────────────────────────────────────────────────────────

export type ReportSection =
  | "pricing"
  | "product"
  | "market"
  | "security";

export type ReportStatus =
  | "processing"
  | "completed"
  | "failed";

export interface DateRange {
  start: string;
  end: string;
}

export interface GenerateReportRequest {
  competitor_ids: string[];
  date_range: DateRange;
  sections: ReportSection[];
  notify_webhook?: boolean;
}

export interface Report {
  id: string;
  status: ReportStatus;
  competitor_count: number;
  generated_at?: string;
}

export interface ReportSectionContent {
  content: string;
  confidence: number;
  generated_at: string;
}

export interface ReportDetail extends Report {
  competitors?: string[];
  date_range?: DateRange;
  sections?: Partial<Record<ReportSection, ReportSectionContent>>;
  progress?: number;
  current_agent?: string;
  started_at?: string;
  error?: string;
  message?: string;
  tokens_used?: number;
  cost?: number;
}

export interface ReportGenerationAccepted {
  id: string;
  status: "processing";
  estimated_completion: string;
  poll_url: string;
}

export interface ReportListParams extends PaginationParams {
  status?: ReportStatus;
  competitor_id?: string;
  from_date?: string;
  to_date?: string;
}

// ─── Analytics ───────────────────────────────────────────────────────────────

export interface PlanUsage {
  reports_remaining: number;
  reports_limit: number;
  competitors_remaining: number;
  competitors_limit: number;
}

export interface DashboardMetrics {
  competitors_tracked: number;
  reports_this_month: number;
  reports_this_month_cost: number;
  avg_confidence_score: number;
  scrape_success_rate: number;
  last_scrape_completed: string;
  plan_usage: PlanUsage;
}

export type TrendMetric = "pricing" | "features" | "sentiment";
export type TrendPeriod = "7d" | "30d" | "90d";

export interface TrendDataPoint {
  date: string;
  value: number;
}

export interface CompetitorTrends {
  competitor_id: string;
  metric: TrendMetric;
  period: TrendPeriod;
  data_points: TrendDataPoint[];
  trend: "improving" | "declining" | "stable";
  change_pct: number;
}

export interface CompetitorTrendsParams {
  competitor_id: string;
  metric: TrendMetric;
  period: TrendPeriod;
}

// ─── Webhooks ────────────────────────────────────────────────────────────────

export type WebhookEvent =
  | "report.completed"
  | "scrape.failed"
  | "competitor.updated"
  | string;

export interface Webhook {
  id: string;
  url: string;
  events: WebhookEvent[];
  active: boolean;
  created_at?: string;
  last_triggered_at?: string;
}

export interface CreateWebhookRequest {
  url: string;
  events: WebhookEvent[];
  secret: string;
}

export interface WebhookPayload {
  event: WebhookEvent;
  timestamp: string;
  customer_id: string;
  data: Record<string, unknown>;
  signature: string;
}

// ─── Account ─────────────────────────────────────────────────────────────────

export type PlanTier = "starter" | "professional" | "enterprise";

export interface AccountLimits {
  competitors: number;
  reports_per_month: number;
  team_members: number;
}

export interface Account {
  id: string;
  name: string;
  plan: PlanTier;
  status: string;
  created_at: string;
  limits: AccountLimits;
}

export interface UsagePeriod {
  start: string;
  end: string;
}

export interface UsageData {
  competitors_tracked: number;
  reports_generated: number;
  api_calls: number;
  ai_tokens_used: number;
  estimated_cost: number;
}

export interface UsageLimits {
  competitors: number;
  reports_per_month: number;
  api_calls_per_minute: number;
}

export interface AccountUsage {
  period: UsagePeriod;
  usage: UsageData;
  limits: UsageLimits;
}
