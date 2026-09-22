// Competitor Intelligence SaaS — API Client
// Typed HTTP client with auth, error handling, and token refresh.

import type {
  ApiError,
  AuthTokens,
  RefreshTokenRequest,
  Competitor,
  CompetitorDetail,
  CompetitorListParams,
  CreateCompetitorRequest,
  UpdateCompetitorRequest,
  PaginatedResponse,
  Report,
  ReportDetail,
  ReportGenerationAccepted,
  ReportListParams,
  GenerateReportRequest,
  DashboardMetrics,
  CompetitorTrends,
  CompetitorTrendsParams,
  Webhook,
  CreateWebhookRequest,
  Account,
  AccountUsage,
  LoginRequest,
  RefreshTokenResponse,
} from "../types/api";

const DEFAULT_BASE_URL = "https://api.competitorintel.com/api/v1";

// ─── Token Storage ───────────────────────────────────────────────────────────

export interface TokenStorage {
  getAccessToken(): string | null;
  getRefreshToken(): string | null;
  setTokens(tokens: AuthTokens): void;
  clearTokens(): void;
}

export class LocalStorageTokens implements TokenStorage {
  private static ACCESS_KEY = "ci_access_token";
  private static REFRESH_KEY = "ci_refresh_token";

  getAccessToken(): string | null {
    return localStorage.getItem(LocalStorageTokens.ACCESS_KEY);
  }

  getRefreshToken(): string | null {
    return localStorage.getItem(LocalStorageTokens.REFRESH_KEY);
  }

  setTokens(tokens: AuthTokens): void {
    localStorage.setItem(LocalStorageTokens.ACCESS_KEY, tokens.access_token);
    localStorage.setItem(LocalStorageTokens.REFRESH_KEY, tokens.refresh_token);
  }

  clearTokens(): void {
    localStorage.removeItem(LocalStorageTokens.ACCESS_KEY);
    localStorage.removeItem(LocalStorageTokens.REFRESH_KEY);
  }
}

// ─── Client ──────────────────────────────────────────────────────────────────

export interface ApiClientConfig {
  baseUrl?: string;
  storage?: TokenStorage;
  fetch?: typeof globalThis.fetch;
}

export class ApiError extends Error {
  code: string;
  details?: Record<string, unknown>;
  request_id: string;
  status: number;

  constructor(apiError: ApiError, status: number) {
    super(apiError.error.message);
    this.name = "ApiError";
    this.code = apiError.error.code;
    this.details = apiError.error.details;
    this.request_id = apiError.error.request_id;
    this.status = status;
  }
}

export class ApiClient {
  private baseUrl: string;
  private storage: TokenStorage;
  private fetchFn: typeof globalThis.fetch;
  private refreshPromise: Promise<string> | null = null;

  constructor(config?: ApiClientConfig) {
    this.baseUrl = config?.baseUrl ?? DEFAULT_BASE_URL;
    this.storage = config?.storage ?? new LocalStorageTokens();
    this.fetchFn = config?.fetch ?? globalThis.fetch.bind(globalThis);
  }

  // ── Core request ─────────────────────────────────────────────────────────

  private async request<T>(
    method: string,
    path: string,
    options?: { body?: unknown; params?: Record<string, string | number | boolean | undefined> },
  ): Promise<T> {
    const url = new URL(path, this.baseUrl);

    // Append query params
    if (options?.params) {
      for (const [key, value] of Object.entries(options.params)) {
        if (value !== undefined && value !== null) {
          url.searchParams.set(key, String(value));
        }
      }
    }

    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };

    const token = this.storage.getAccessToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const init: RequestInit = {
      method,
      headers,
      body: options?.body ? JSON.stringify(options.body) : undefined,
    };

    const res = await this.fetchFn(url.toString(), init);

    // Handle 204 No Content
    if (res.status === 204) {
      return undefined as T;
    }

    const json = await res.json();

    if (!res.ok) {
      const apiErr = json as ApiError;

      // Attempt token refresh on 401
      if (res.status === 401 && this.storage.getRefreshToken()) {
        const newToken = await this.refreshToken();
        if (newToken) {
          headers["Authorization"] = `Bearer ${newToken}`;
          const retryRes = await this.fetchFn(url.toString(), { ...init, headers });
          if (retryRes.status === 204) return undefined as T;
          const retryJson = await retryRes.json();
          if (!retryRes.ok) throw new ApiError(retryJson as ApiError, retryRes.status);
          return retryJson as T;
        }
      }

      throw new ApiError(apiErr, res.status);
    }

    return json as T;
  }

  // ── Token refresh (deduped) ──────────────────────────────────────────────

  private async refreshToken(): Promise<string | null> {
    const refresh = this.storage.getRefreshToken();
    if (!refresh) return null;

    // Deduplicate concurrent refresh calls
    if (!this.refreshPromise) {
      this.refreshPromise = (async () => {
        try {
          const res = await this.fetchFn(`${this.baseUrl}/auth/refresh`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh_token: refresh } satisfies RefreshTokenRequest),
          });

          if (!res.ok) {
            this.storage.clearTokens();
            return null;
          }

          const data = (await res.json()) as RefreshTokenResponse;
          this.storage.setTokens({
            access_token: data.access_token,
            refresh_token: refresh,
            token_type: "bearer",
            expires_in: data.expires_in,
          });
          return data.access_token;
        } catch {
          this.storage.clearTokens();
          return null;
        } finally {
          this.refreshPromise = null;
        }
      })();
    }

    return this.refreshPromise;
  }

  // ── Auth ──────────────────────────────────────────────────────────────────

  async login(data: LoginRequest): Promise<AuthTokens> {
    const tokens = await this.request<AuthTokens>("POST", "/auth/login", { body: data });
    this.storage.setTokens(tokens);
    return tokens;
  }

  async logout(): Promise<void> {
    await this.request<void>("POST", "/auth/logout");
    this.storage.clearTokens();
  }

  // ── Competitors ───────────────────────────────────────────────────────────

  async listCompetitors(params?: CompetitorListParams): Promise<PaginatedResponse<Competitor>> {
    return this.request("GET", "/competitors", { params });
  }

  async getCompetitor(id: string): Promise<CompetitorDetail> {
    return this.request("GET", `/competitors/${id}`);
  }

  async createCompetitor(data: CreateCompetitorRequest): Promise<Competitor> {
    return this.request("POST", "/competitors", { body: data });
  }

  async updateCompetitor(id: string, data: UpdateCompetitorRequest): Promise<Competitor> {
    return this.request("PATCH", `/competitors/${id}`, { body: data });
  }

  async deleteCompetitor(id: string): Promise<void> {
    return this.request("DELETE", `/competitors/${id}`);
  }

  // ── Reports ───────────────────────────────────────────────────────────────

  async generateReport(data: GenerateReportRequest): Promise<ReportGenerationAccepted> {
    return this.request("POST", "/reports/generate", { body: data });
  }

  async getReport(id: string): Promise<ReportDetail> {
    return this.request("GET", `/reports/${id}`);
  }

  async listReports(params?: ReportListParams): Promise<PaginatedResponse<Report>> {
    return this.request("GET", "/reports", { params });
  }

  async exportReport(id: string, format: "pdf" | "csv"): Promise<Blob> {
    const url = new URL(`/reports/${id}/export`, this.baseUrl);
    url.searchParams.set("format", format);

    const headers: Record<string, string> = {};
    const token = this.storage.getAccessToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;

    const res = await this.fetchFn(url.toString(), { headers });
    if (!res.ok) {
      const json = await res.json();
      throw new ApiError(json as ApiError, res.status);
    }
    return res.blob();
  }

  // ── Analytics ─────────────────────────────────────────────────────────────

  async getDashboard(): Promise<DashboardMetrics> {
    return this.request("GET", "/analytics/dashboard");
  }

  async getCompetitorTrends(params: CompetitorTrendsParams): Promise<CompetitorTrends> {
    return this.request("GET", "/analytics/competitor-trends", { params: params as Record<string, string> });
  }

  // ── Webhooks ──────────────────────────────────────────────────────────────

  async listWebhooks(): Promise<PaginatedResponse<Webhook>> {
    return this.request("GET", "/webhooks");
  }

  async createWebhook(data: CreateWebhookRequest): Promise<Webhook> {
    return this.request("POST", "/webhooks", { body: data });
  }

  async deleteWebhook(id: string): Promise<void> {
    return this.request("DELETE", `/webhooks/${id}`);
  }

  // ── Account ───────────────────────────────────────────────────────────────

  async getAccount(): Promise<Account> {
    return this.request("GET", "/account");
  }

  async getUsage(): Promise<AccountUsage> {
    return this.request("GET", "/account/usage");
  }
}

// ─── Singleton ───────────────────────────────────────────────────────────────

let _instance: ApiClient | null = null;

export function getApiClient(config?: ApiClientConfig): ApiClient {
  if (!_instance) {
    _instance = new ApiClient(config);
  }
  return _instance;
}
