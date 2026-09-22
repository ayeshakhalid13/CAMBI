# Competitor Intelligence SaaS — System Architecture

**Document Version:** 1.0
**Date:** 2026-06-19
**Owner:** Solutions Architect
**Status:** Draft for CTO/CEO Review
**Parent Issue:** AIH-16

---

## 1. System Overview

A multi-tenant SaaS platform that scrapes competitor data daily, runs AI-powered analysis, and delivers actionable intelligence reports via API and dashboard.

**Target Scale:**
- 1,000+ paying customers
- 50+ competitors tracked per customer (average)
- Daily automated data refresh
- Report generation P95 < 2 minutes
- Cost per customer < $1 (scraping + AI analysis)

---

## 2. Architecture Layers

```
┌──────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                 │
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐           │
│  │  Dashboard   │    │  REST API    │    │  Webhooks    │           │
│  │  (React SPA) │    │  (External)  │    │  (Push)      │           │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘           │
└─────────┼────────────────────┼────────────────────┼──────────────────┘
          │                    │                    │
          └────────────────────┼────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                      API GATEWAY LAYER                              │
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐           │
│  │  Rate Limiter│    │  Auth (JWT)  │    │  Request     │           │
│  │  (per-tenant)│    │  + RBAC      │    │  Router      │           │
│  └──────────────┘    └──────────────┘    └──────────────┘           │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                    APPLICATION LAYER                                │
│                                                                      │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐         │
│  │  Competitor    │  │  Report        │  │  Customer      │         │
│  │  Service       │  │  Service       │  │  Service       │         │
│  └───────┬────────┘  └───────┬────────┘  └───────┬────────┘         │
│          │                   │                   │                   │
│  ┌───────▼────────┐  ┌───────▼────────┐  ┌───────▼────────┐         │
│  │  Scraping      │  │  AI Analysis   │  │  Billing       │         │
│  │  Service       │  │  Service       │  │  Service       │         │
│  └───────┬────────┘  └───────┬────────┘  └───────┬────────┘         │
└──────────┼────────────────────┼────────────────────┼─────────────────┘
           │                    │                    │
           └────────────────────┼────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────────┐
│                    DATA LAYER                                       │
│                                                                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐            │
│  │PostgreSQL│  │  Redis   │  │  Celery  │  │  S3      │            │
│  │(Primary) │  │ (Cache)  │  │ (Queue)  │  │ (Files)  │            │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘            │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Layer Details

### 3.1 Scraping Engine

**Purpose:** Collect competitor data from 50+ sources daily.

**Components:**

| Component | Role |
|-----------|------|
| Scraper Orchestrator | Schedules scrape jobs, manages source priority |
| Source Adapters | Per-site scrapers (Playwright, API clients, RSS parsers) |
| Rate Limiter | Token bucket per source, respects robots.txt |
| Data Validator | Zod schemas validate all ingested data |
| Proxy Manager | Rotating residential proxies for blocked sites |

**Data Flow:**
```
Source Config (DB)
    ↓
Orchestrator (daily cron at 02:00 UTC)
    ↓
Source Adapters (parallel, 10 concurrent)
    ↓
Raw Data Queue (Redis)
    ↓
Validator + Normalizer
    ↓
PostgreSQL (raw_competitor_data)
```

**Key Decisions:**
- Centralized scraping (shared across customers) — not per-tenant
- Source priority: Tier 1 (APIs, public data) → Tier 2 (pricing pages, news) → Tier 3 (optional, high-cost)
- Rate limit: 1 req/sec per domain, exponential backoff
- Target: scrape 50+ sources in < 2 hours

---

### 3.2 Data Pipeline

**Purpose:** Transform raw scraped data into structured, analysis-ready format.

**Components:**

| Component | Role |
|-----------|------|
| Normalizer | Standardize formats (dates, currencies, names) |
| Deduplicator | Cross-source deduplication |
| Enricher | Add metadata (company size, industry, tech stack) |
| Feature Extractor | Compute derived fields (pricing tier, feature flags) |

**Data Flow:**
```
Raw Data (PostgreSQL)
    ↓
Normalizer (batch, every 30 min during scrape window)
    ↓
Deduplicator (entity resolution)
    ↓
Enricher (external lookups: Crunchbase, LinkedIn)
    ↓
Feature Extractor
    ↓
PostgreSQL (competitor_profiles, competitor_features)
```

**Processing Patterns:**
- Batch: Daily aggregation at 04:00 UTC (after scrape completes)
- Micro-batch: Real-time updates from API sources (< 30s latency)
- Dead letter queue: Failed records logged, retried 3x, then alert

---

### 3.3 AI Analysis Engine

**Purpose:** Generate intelligence reports from structured competitor data.

**Components:**

| Component | Role |
|-----------|------|
| Report Generator | Orchestrates 4 specialized analysis agents |
| Pricing Agent | Extracts pricing tiers, discounts, packaging |
| Product Agent | Identifies features, changelog, roadmap signals |
| Market Agent | Sentiment, news, hiring trends, funding |
| Security Agent | Compliance claims, SOC2, data handling |
| Prompt Manager | Version-controlled prompts, A/B testing |
| Cost Tracker | Token counting, per-customer cost attribution |

**Analysis Flow:**
```
Customer Request (competitor list + date range)
    ↓
Fetch Competitor Data (PostgreSQL)
    ↓
┌──────────┬──────────┬──────────┬──────────┐
│ Pricing  │ Product  │ Market   │ Security │
│ Agent    │ Agent    │ Agent    │ Agent    │
└────┬─────┴────┬─────┴────┬─────┴────┬─────┘
     │          │          │          │
     └──────────┼──────────┼──────────┘
                ↓
        Report Synthesizer
                ↓
        Quality Gate (confidence > 0.8?)
                ├─ PASS → Cache + Return
                └─ FAIL → Retry with different prompt → Human review queue
```

**Model:** Claude 3.5 Sonnet (quality/cost tradeoff)
- Cost target: < $0.50 per report (average 20 competitors)
- Latency target: P95 < 2 minutes

---

### 3.4 API Layer

**Purpose:** Serve data to dashboard and external integrations.

**Components:**

| Component | Role |
|-----------|------|
| FastAPI Application | REST endpoints with auto-generated OpenAPI docs |
| Auth Middleware | JWT validation, tenant isolation |
| Rate Limiter | 1000 req/min per tenant |
| Response Cache | Redis cache for frequent queries |
| Webhook Dispatcher | Push notifications for report completion |

**Endpoint Categories:**
- `/api/v1/auth` — login, refresh, logout
- `/api/v1/competitors` — CRUD, list, search
- `/api/v1/reports` — generate, status, retrieve, export
- `/api/v1/customers` — tenant management, billing
- `/api/v1/analytics` — dashboards, metrics
- `/api/v1/webhooks` — event subscriptions

---

### 3.5 Dashboard

**Purpose:** Customer-facing UI for competitor intelligence.

**Components:**

| Component | Role |
|-----------|------|
| React SPA | Single-page application |
| Real-time Updates | WebSocket for report status |
| Chart Library | Recharts for data visualization |
| Export | PDF/CSV report export |

**Key Screens:**
1. **Competitor List** — tracked competitors, last update, health
2. **Report Builder** — select competitors, date range, generate
3. **Report Viewer** — structured report with tabs (pricing, product, market, security)
4. **Dashboard Overview** — trends, alerts, key metrics
5. **Settings** — competitors, billing, API keys, webhooks

---

## 4. Data Model

### 4.1 Core Tables

```sql
-- Multi-tenancy
customers (id, name, plan, api_key_hash, created_at, config)

-- Competitors
competitors (id, customer_id, name, domain, industry, created_at)
competitor_snapshots (id, competitor_id, scraped_at, raw_data, source)
competitor_profiles (id, competitor_id, snapshot_id, pricing, features, sentiment, analyzed_at)

-- Reports
reports (id, customer_id, status, competitor_ids, date_range, generated_at, result_json)
report_sections (id, report_id, agent_type, content, confidence_score)

-- Scraping
scrape_sources (id, name, url, tier, rate_limit, enabled, last_scraped)
scrape_jobs (id, source_id, status, started_at, completed_at, error)
scrape_logs (id, job_id, url, status_code, latency_ms, timestamp)

-- Billing
subscriptions (id, customer_id, plan, status, started_at, expires_at)
usage_logs (id, customer_id, action, tokens_used, cost, timestamp)
```

### 4.2 Indexes

```sql
-- Hot queries
CREATE INDEX idx_competitors_customer ON competitors(customer_id);
CREATE INDEX idx_snapshots_competitor_date ON competitor_snapshots(competitor_id, scraped_at DESC);
CREATE INDEX idx_reports_customer_date ON reports(customer_id, generated_at DESC);
CREATE INDEX idx_scrape_logs_job ON scrape_logs(job_id);
CREATE INDEX idx_usage_customer_date ON usage_logs(customer_id, timestamp DESC);
```

---

## 5. Integration Points

### 5.1 External APIs

| Integration | Purpose | Auth | Rate Limit |
|-------------|---------|------|------------|
| Claude API | AI analysis | API key | 100 req/min |
| Stripe | Billing | Secret key | Standard |
| SendGrid | Email notifications | API key | 100/day free |
| Slack | Webhook notifications | OAuth | Standard |

### 5.2 Internal Service Communication

- **Synchronous:** FastAPI → PostgreSQL, Redis (direct connections)
- **Asynchronous:** Celery task queue (Redis broker) for scraping, analysis
- **Events:** Redis Pub/Sub for real-time dashboard updates

### 5.3 Webhooks (Outbound)

```json
{
  "event": "report.completed",
  "customer_id": "cus_abc123",
  "report_id": "rpt_xyz789",
  "timestamp": "2026-06-19T10:30:00Z",
  "url": "https://api.competitorintel.com/api/v1/reports/rpt_xyz789"
}
```

---

## 6. Scalability Design

### 6.1 Horizontal Scaling

| Component | Scaling Strategy |
|-----------|-----------------|
| API Server | Stateless pods, HPA (3-10 replicas) |
| Scraping Workers | Celery workers, auto-scale on queue depth |
| AI Analysis | Celery workers, scale on pending reports |
| PostgreSQL | Read replicas for analytics queries |
| Redis | Cluster mode for cache + session |
| Dashboard | CDN (static assets) |

### 6.2 Capacity Planning (1000 customers)

| Resource | Calculation | Provisioned |
|----------|-------------|-------------|
| API pods | 1000 cust × 10 req/min = 10k req/min | 5 pods × 2k req/min |
| Scraper workers | 50 sources × 1 req/sec × 2hr | 10 workers |
| AI workers | 100 reports/hr × 2 min each | 5 workers |
| PostgreSQL | 50GB data + 10GB indexes | db.r6g.large |
| Redis | Session + cache + queue | 3-node cluster, 16GB |
| Storage | Snapshots 90 days | 500GB S3 |

### 6.3 Cost Estimate (Monthly)

| Service | Cost |
|---------|------|
| ECS/EKS (API + Workers) | $800 |
| RDS PostgreSQL | $300 |
| ElastiCache Redis | $200 |
| S3 Storage | $50 |
| Claude API (1000 reports/day) | $500 |
| Proxies (scraping) | $300 |
| Misc (CDN, monitoring) | $150 |
| **Total** | **~$2,300/mo** |

---

## 7. Security Architecture

### 7.1 Authentication & Authorization

- **JWT tokens** with 1-hour expiry, refresh tokens with 30-day expiry
- **RBAC roles:** Admin (full access), Analyst (read + generate), Viewer (read-only)
- **API key authentication** for programmatic access
- **Tenant isolation:** All queries scoped to `customer_id`

### 7.2 Data Protection

- Encryption at rest: AES-256 (PostgreSQL, S3)
- Encryption in transit: TLS 1.3
- Scraped data retention: 90 days auto-delete
- PII handling: No PII collected from scraped sources
- Audit logging: All API calls logged with tenant, user, action, timestamp

### 7.3 Infrastructure Security

- VPC with private subnets for data layer
- Security groups: API public, DB/Redis private
- Secrets management: AWS Secrets Manager (rotated quarterly)
- Container scanning: Trivy in CI/CD pipeline

---

## 8. Observability

### 8.1 Metrics (Prometheus)

| Metric | Alert Threshold |
|--------|----------------|
| scraper_success_rate | < 90% |
| report_generation_p95_seconds | > 120 |
| api_error_rate | > 0.5% |
| celery_queue_depth | > 1000 |
| cost_per_customer | > $1.50 |

### 8.2 Logging (Structured JSON)

- Request ID tracing across all services
- Correlation IDs for scrape → analysis → report flow
- Error logs with stack traces + context

### 8.3 Dashboards (Grafana)

1. **System Health** — uptime, error rates, latency
2. **Business Metrics** — customers, reports generated, revenue
3. **Cost Tracking** — API costs, infrastructure costs, per-customer cost
4. **Scraping Status** — source health, scrape duration, failure rates

---

## 9. Deployment Architecture

```
┌─────────────────────────────────────────────────┐
│                  AWS Account                      │
│                                                   │
│  ┌──────────────────────────────────────────┐    │
│  │  VPC (10.0.0.0/16)                       │    │
│  │                                           │    │
│  │  ┌─────────────────────────────────┐     │    │
│  │  │  Public Subnet                   │     │    │
│  │  │  ALB → ECS (API + Workers)       │     │    │
│  │  └─────────────────────────────────┘     │    │
│  │                                           │    │
│  │  ┌─────────────────────────────────┐     │    │
│  │  │  Private Subnet                  │     │    │
│  │  │  RDS PostgreSQL                  │     │    │
│  │  │  ElastiCache Redis               │     │    │
│  │  └─────────────────────────────────┘     │    │
│  │                                           │    │
│  └──────────────────────────────────────────┘    │
│                                                   │
│  S3 (static assets, reports, snapshots)           │
│  CloudFront (CDN for dashboard)                   │
│  Route 53 (DNS)                                   │
│  Secrets Manager (credentials)                    │
└─────────────────────────────────────────────────┘
```

**CI/CD Pipeline:**
1. Push to main → GitHub Actions
2. Lint + Type Check + Unit Tests
3. Build Docker image → push to ECR
4. Deploy to ECS (rolling update, 0% downtime)
5. Smoke tests → health check
6. Rollback on failure

---

## 10. Acceptance Criteria

| Criterion | Target | Measurement |
|-----------|--------|-------------|
| Architecture diagram | Complete | All 5 layers documented |
| Tech stack | All decisions documented | TECH_DECISION_LOG + this doc |
| API spec | REST endpoints defined | OpenAPI/Swagger draft |
| Scalability | 1000+ customers supported | Capacity plan validated |
| Security | No unresolved gaps | Checklist complete |
| Technical debt | None for MVP | CTO review |
| CEO/CTO sign-off | Required | Comment on AIH-16 |

---

**Document Owner:** Solutions Architect
**Review Required:** CTO + CEO
**Status:** Draft → Review → Approved
