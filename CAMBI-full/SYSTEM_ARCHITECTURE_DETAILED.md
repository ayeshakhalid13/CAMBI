# Competitor Intelligence SaaS — System Architecture Detailed Design

**Document Version:** 2.0  
**Date:** 2026-06-19  
**Author:** Solutions Architect (AIH-21)  
**Status:** Ready for CTO Review  
**Depends On:** AIH-15 (Tech Stack — Fargate + FastAPI + PostgreSQL finalized)

---

## Table of Contents

1. [Architecture Decision: Modular Monolith](#1-architecture-decision-modular-monolith)
2. [Service Boundaries](#2-service-boundaries)
3. [Communication Patterns](#3-communication-patterns)
4. [Data Flow Diagrams](#4-data-flow-diagrams)
5. [Scalability Architecture](#5-scalability-architecture)
6. [Security Architecture](#6-security-architecture)
7. [Deployment Architecture](#7-deployment-architecture)
8. [Observability](#8-observability)
9. [Cost Model](#9-cost-model)

---

## 1. Architecture Decision: Modular Monolith

### 1.1 Decision

**Modular monolith** — single deployable unit with internal module boundaries, deployed on AWS Fargate.

### 1.2 Rationale

| Factor | Modular Monolith | Microservices | Monolith |
|--------|-----------------|---------------|----------|
| Operational complexity | Low (1 deployment) | High (N deployments, service mesh) | Lowest |
| Data consistency | Strong (shared DB, transactions) | Eventual (saga patterns) | Strong |
| Module independence | Yes (import boundaries) | Yes (network boundaries) | No |
| Refactor-to-micro path | Trivial | Already there | Hard |
| Team size fit (5–8 devs) | ✓ | Overhead exceeds benefit | ✓ but risky |
| Cost at < 1000 customers | Lowest | 2–3x infra overhead | Lowest |

**Why not microservices at this stage:**
- Team of 5–8 engineers. Service mesh overhead (Istio/Linkerd) costs more dev time than it saves.
- Shared database for multi-tenant data. Splitting means distributed transactions or eventual consistency.
- All modules share the same Python/FastAPI runtime. No polyglot benefit.
- At < 1000 customers, single Fargate service scales to 20+ tasks easily.

**Migration path:** If scale exceeds 1000 customers or team exceeds 15, extract scraping + AI analysis into separate Fargate services. Module boundaries already support this.

### 1.3 Module Boundaries (Internal)

```
src/
├── app/
│   ├── main.py                    # FastAPI application factory
│   ├── config.py                  # Environment-based settings
│   │
│   ├── modules/
│   │   ├── auth/                  # Authentication & authorization
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── models.py
│   │   │   └── dependencies.py
│   │   │
│   │   ├── competitors/           # Competitor CRUD & search
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── models.py
│   │   │   └── schemas.py
│   │   │
│   │   ├── scraping/              # Data collection engine
│   │   │   ├── router.py          # Admin endpoints only
│   │   │   ├── service.py
│   │   │   ├── orchestrator.py
│   │   │   ├── adapters/
│   │   │   │   ├── base.py
│   │   │   │   ├── api_adapter.py
│   │   │   │   ├── web_adapter.py
│   │   │   │   └── rss_adapter.py
│   │   │   ├── models.py
│   │   │   └── tasks.py           # Celery tasks
│   │   │
│   │   ├── analysis/              # AI analysis engine
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── agents/
│   │   │   │   ├── pricing_agent.py
│   │   │   │   ├── product_agent.py
│   │   │   │   ├── market_agent.py
│   │   │   │   └── security_agent.py
│   │   │   ├── prompt_manager.py
│   │   │   ├── cost_tracker.py
│   │   │   └── tasks.py           # Celery tasks
│   │   │
│   │   ├── reports/               # Report generation & delivery
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── generator.py
│   │   │   ├── exporter.py        # PDF/CSV export
│   │   │   ├── models.py
│   │   │   └── tasks.py           # Celery tasks
│   │   │
│   │   ├── billing/               # Subscription & usage tracking
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── stripe_adapter.py
│   │   │   └── models.py
│   │   │
│   │   └── webhooks/              # Inbound & outbound webhooks
│   │       ├── router.py
│   │       ├── service.py
│   │       └── dispatcher.py
│   │
│   ├── shared/                    # Cross-module utilities
│   │   ├── database.py            # SQLAlchemy engine + session
│   │   ├── cache.py               # Redis client
│   │   ├── queue.py               # Celery app factory
│   │   ├── auth.py                # JWT utilities
│   │   ├── http.py                # Shared HTTP client (aiohttp)
│   │   └── exceptions.py         # Error hierarchy
│   │
│   └── core/                      # Infrastructure concerns
│       ├── logging.py
│       ├── metrics.py
│       └── middleware.py
│
├── alembic/                       # Database migrations
├── tests/
├── celery_worker.py               # Celery entrypoint
├── Dockerfile
└── docker-compose.yml             # Local dev
```

**Enforcement:** Modules import from `shared/` and `core/` only. Cross-module imports forbidden (enforced by `import-linter` in CI).

---

## 2. Service Boundaries

### 2.1 Module Responsibilities

| Module | Responsibility | Data Ownership | External Interfaces |
|--------|---------------|----------------|---------------------|
| **auth** | Login, JWT, RBAC, API keys, tenant isolation | `users`, `tenants`, `api_keys`, `sessions` | OAuth providers (future) |
| **competitors** | CRUD for tracked competitors, search, profiles | `competitors`, `competitor_profiles` | Elasticsearch (search) |
| **scraping** | Data collection, source adapters, rate limiting | `scrape_sources`, `scrape_jobs`, `scrape_logs`, `raw_data` | Proxy providers, target websites |
| **analysis** | AI-powered intelligence generation | `analysis_results`, `prompt_versions` | Claude API (Anthropic) |
| **reports** | Report assembly, caching, export | `reports`, `report_sections`, `report_cache` | S3 (PDF storage), SendGrid (email) |
| **billing** | Subscriptions, usage metering, invoicing | `subscriptions`, `usage_logs`, `invoices` | Stripe API |
| **webhooks** | Event dispatch, retry, delivery tracking | `webhook_subscriptions`, `webhook_deliveries` | Customer endpoints |

### 2.2 Data Ownership Rules

1. Each module owns its tables. No module writes to another module's tables directly.
2. Cross-module reads use service methods (not raw SQL).
3. Shared data (tenant_id, user_id) lives in `shared/` models.
4. Foreign keys cross module boundaries only for `tenant_id` (enforced by DB, not app).

### 2.3 Module Communication Matrix

```
auth ──────► competitors (verify tenant access)
competitors ──► scraping (trigger source refresh)
scraping ──► analysis (raw data ready)
analysis ──► reports (results ready)
reports ──► billing (usage metering)
reports ──► webhooks (report.completed event)
billing ──► auth (usage limits enforcement)
webhooks ──► [external] (event dispatch)
```

---

## 3. Communication Patterns

### 3.1 Synchronous (Request-Response)

| Caller | Callee | Protocol | Use Case |
|--------|--------|----------|----------|
| Dashboard | FastAPI | HTTP/REST | All UI interactions |
| FastAPI | PostgreSQL | asyncpg | CRUD queries, auth checks |
| FastAPI | Redis | aioredis | Cache reads, session validation |
| FastAPI | Elasticsearch | HTTP | Full-text search |
| External clients | FastAPI | HTTP/REST | API access, webhooks |

**Timeout:** 30s default, 120s for report generation endpoints.

### 3.2 Asynchronous (Task Queue)

| Producer | Queue | Consumer | Use Case |
|----------|-------|----------|----------|
| API / Scheduler | `scrape` | Celery Worker (×10) | Daily scraping jobs |
| Scrape completion | `analysis` | Celery Worker (×5) | AI report generation |
| Analysis completion | `reports` | Celery Worker (×3) | Report assembly + export |
| Billing events | `billing` | Celery Worker (×2) | Usage metering, invoicing |
| Any | `default` | Celery Worker (×2) | Misc (email, cleanup) |

**Queue Configuration:**
```python
# celery config
task_routes = {
    "app.modules.scraping.tasks.*": {"queue": "scrape"},
    "app.modules.analysis.tasks.*": {"queue": "analysis"},
    "app.modules.reports.tasks.*":  {"queue": "reports"},
    "app.modules.billing.tasks.*":  {"queue": "billing"},
}
task_acks_late = True
task_reject_on_worker_lost = True
task_soft_time_limit = 300      # 5 min soft kill
task_time_limit = 600           # 10 min hard kill
```

**Retry Policy:**
| Failure Type | Retries | Delay | Backoff |
|-------------|---------|-------|---------|
| Network timeout | 3 | 30s | Exponential (30s, 60s, 120s) |
| Rate limit (429) | 5 | 60s | Exponential (60s, 120s, 300s) |
| Transient error (5xx) | 3 | 15s | Linear (+15s each) |
| Permanent error (4xx) | 0 | — | Dead letter queue |
| AI model error | 2 | 30s | Exponential |

### 3.3 Event-Driven (Real-Time)

| Event | Channel | Consumers | Use Case |
|-------|---------|-----------|----------|
| `report.completed` | Redis Pub/Sub | Dashboard WebSocket, Webhook dispatcher | Live dashboard update |
| `scrape.failed` | Redis Pub/Sub | Monitoring, admin alerts | Source health alerting |
| `usage.threshold` | Redis Pub/Sub | Billing, auth | Usage limit enforcement |

**WebSocket Flow:**
```
Dashboard ──WS──► FastAPI /ws/events ──subscribe──► Redis Pub/Sub
                                                    │
Dashboard ◄──WS── FastAPI ◄──publish── Celery Worker (report completed)
```

---

## 4. Data Flow Diagrams

### 4.1 End-to-End: Scraping → Processing → Analysis → Presentation

```
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. SCHEDULING                                                          │
│                                                                         │
│  Cron (02:00 UTC daily)                                                 │
│       │                                                                 │
│       ▼                                                                 │
│  Celery Beat ──► scrape.scheduled_daily ──► Redis Queue (scrape)       │
└─────────────────────────────┬───────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────┐
│ 2. SCRAPING                                                             │
│                                                                         │
│  Celery Worker (×10)                                                    │
│       │                                                                 │
│       ├──► Source Adapter (API / Web / RSS)                             │
│       │         │                                                       │
│       │         ├── Rate limiter (1 req/sec/domain)                     │
│       │         ├── Proxy rotation (residential)                        │
│       │         └── Robots.txt compliance                               │
│       │                                                                 │
│       ▼                                                                 │
│  Raw Data ──► Redis Queue (validate)                                    │
│       │                                                                 │
│       ▼                                                                 │
│  Validator + Normalizer                                                 │
│       │                                                                 │
│       ▼                                                                 │
│  PostgreSQL: raw_scrape_data (partitioned by date)                     │
└─────────────────────────────┬───────────────────────────────────────────┘
                              │ (trigger: 04:00 UTC or queue depth)
┌─────────────────────────────▼───────────────────────────────────────────┐
│ 3. DATA PROCESSING                                                      │
│                                                                         │
│  Celery Worker ──► Normalizer                                           │
│       │                                                                 │
│       ├── Date/currency/name standardization                           │
│       ├── Deduplication (entity resolution)                             │
│       ├── Enrichment (Crunchbase, LinkedIn lookups)                     │
│       └── Feature extraction (pricing tiers, feature flags)            │
│       │                                                                 │
│       ▼                                                                 │
│  PostgreSQL: competitor_profiles, competitor_features                   │
│  Elasticsearch: competitor index (searchable)                          │
└─────────────────────────────┬───────────────────────────────────────────┘
                              │ (trigger: customer request or scheduled)
┌─────────────────────────────▼───────────────────────────────────────────┐
│ 4. AI ANALYSIS                                                          │
│                                                                         │
│  Customer Request ──► report.generate                                   │
│       │                                                                 │
│       ▼                                                                 │
│  Fetch Competitor Data (PostgreSQL)                                     │
│       │                                                                 │
│       ├──► Pricing Agent ──► Claude API ──► Pricing Analysis           │
│       ├──► Product Agent  ──► Claude API ──► Product Analysis          │
│       ├──► Market Agent   ──► Claude API ──► Market Analysis           │
│       └──► Security Agent ──► Claude API ──► Security Analysis         │
│       │                                                                 │
│       ▼                                                                 │
│  Report Synthesizer ──► Quality Gate (confidence > 0.8?)               │
│       │                          │                                      │
│       │ PASS                     │ FAIL (max 2 retries)                │
│       ▼                          ▼                                      │
│  Cache Result             Retry with adjusted prompt                    │
│  Store in DB              → Human review queue (after 3 fails)         │
└─────────────────────────────┬───────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────┐
│ 5. REPORT DELIVERY                                                      │
│                                                                         │
│  Report Ready ──► Assembly                                              │
│       │                                                                 │
│       ├── Markdown sections ──► PDF export (WeasyPrint)                │
│       ├── Raw data ──► CSV export                                       │
│       └── Cache in Redis (TTL: 1 hour)                                 │
│       │                                                                 │
│       ├──► PostgreSQL: reports, report_sections                         │
│       ├──► S3: report PDFs (signed URL, 24h expiry)                    │
│       ├──► Redis Pub/Sub: report.completed event                        │
│       └──► Webhook dispatcher (if configured)                          │
└─────────────────────────────┬───────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────┐
│ 6. PRESENTATION                                                         │
│                                                                         │
│  Dashboard (React SPA)                                                  │
│       │                                                                 │
│       ├── Report List ──► GET /api/v1/reports                           │
│       ├── Report Viewer ──► GET /api/v1/reports/{id}                   │
│       ├── WebSocket ──► /ws/events (live status updates)               │
│       ├── PDF Download ──► GET /api/v1/reports/{id}/export?format=pdf  │
│       └── Dashboard Overview ──► GET /api/v1/analytics/overview        │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Tenant Data Isolation Flow

```
Request arrives
    │
    ▼
Auth Middleware (JWT decode)
    │
    ├── Extract tenant_id from JWT
    ├── Validate token not expired
    └── Check RBAC role
    │
    ▼
Tenant Scope Filter
    │
    ├── All SQL queries include WHERE tenant_id = :tid
    ├── All cache keys prefixed with tenant:{tid}:
    ├── All S3 paths scoped to tenants/{tid}/
    └── WebSocket subscriptions filtered by tenant_id
    │
    ▼
Response (tenant data only)
```

---

## 5. Scalability Architecture

### 5.1 Horizontal Scaling Strategy

| Component | Scaling Trigger | Min → Max | Mechanism |
|-----------|----------------|-----------|-----------|
| API Server (Fargate) | CPU > 60% or req/min > 2000 | 2 → 10 tasks | Fargate Auto Scaling |
| Scraper Workers (Fargate) | Queue depth > 50 | 2 → 15 tasks | ECS Service Auto Scaling |
| Analysis Workers (Fargate) | Queue depth > 20 | 1 → 8 tasks | ECS Service Auto Scaling |
| Report Workers (Fargate) | Queue depth > 10 | 1 → 5 tasks | ECS Service Auto Scaling |
| PostgreSQL | CPU > 70% or connections > 80% | db.t4g.medium → db.r6g.large | RDS vertical, read replicas |
| Redis | Memory > 70% | cache.t4g.micro → cache.r6g.large | ElastiCache vertical |
| Elasticsearch | Storage > 80% | t3.small → m5.large | OpenSearch vertical |

### 5.2 Capacity Planning

**Target: 1,000 paying customers at $99/mo = ~$1M ARR**

| Resource | Calculation | Provisioned | Monthly Cost |
|----------|-------------|-------------|-------------|
| API tasks | 1K cust × 5 req/min avg = 5K req/min; each Fargate task handles ~2K req/min | 3 tasks (0.5 vCPU, 1GB) | $100 |
| Scraper tasks | 50 sources × 1 req/sec × 2hr window | 5 tasks (1 vCPU, 2GB) | $160 |
| Analysis tasks | 200 reports/day × 3 min avg = 10 hrs/day | 2 tasks (1 vCPU, 2GB) | $65 |
| Report tasks | 200 reports/day × 30 sec assembly | 1 task (0.25 vCPU, 512MB) | $15 |
| PostgreSQL | 50GB data + 10GB indexes, multi-AZ | db.t4g.medium (2 vCPU, 4GB) | $130 |
| Redis | Sessions + cache + queue broker | cache.t4g.small (1.3GB) | $45 |
| Elasticsearch | 10GB index, 3 nodes | t3.small × 3 | $90 |
| S3 | 500GB reports + snapshots | Standard tier | $12 |
| CloudFront | 5TB transfer/month | Standard | $45 |
| NAT Gateway | 100GB/month | Single NAT | $45 |
| **Total** | | | **~$707/mo** |

**Cost per customer:** $0.71/mo (well under $1 target at 70% gross margin)

### 5.3 Caching Strategy

| Cache Layer | Technology | TTL | Use Case |
|------------|-----------|-----|----------|
| API response cache | Redis | 5 min | Competitor list, search results |
| Report cache | Redis | 1 hour | Generated reports (by competitor+date hash) |
| Session cache | Redis | 30 min | User sessions, JWT blacklist |
| CDN cache | CloudFront | 15 min | Dashboard static assets |
| Database query cache | PostgreSQL | — | pg_stat_statements, prepared statements |
| Scrape data cache | Redis | 24 hours | Raw scrape results (avoid re-fetch same data) |

**Cache Invalidation:**
- Competitor update → invalidate `competitor:{id}:*` keys
- Report generation → invalidate `report:{customer_id}:*` keys
- Tenant config change → invalidate all `tenant:{id}:*` keys

### 5.4 Database Scaling

**Phase 1 (0–500 customers):**
- Single RDS instance (db.t4g.medium, 2 vCPU, 4GB)
- Read replica for analytics queries
- Connection pooling via PgBouncer (50 max connections)

**Phase 2 (500–2000 customers):**
- Upgrade to db.r6g.large (2 vCPU, 16GB)
- 2 read replicas
- Table partitioning: `raw_scrape_data` partitioned by month
- Archive old data to S3 (Glacier) after 90 days

**Phase 3 (2000+ customers):**
- Evaluate Citus for horizontal sharding
- Or extract to separate data warehouse (Redshift/BigQuery)

---

## 6. Security Architecture

### 6.1 Authentication & Authorization

```
┌────────────────────────────────────────────────────────┐
│                   AUTH FLOW                             │
│                                                        │
│  Client ──POST /auth/login──► FastAPI                  │
│       │                                                 │
│       ├── Validate credentials (bcrypt hash)           │
│       ├── Generate JWT (1 hour expiry)                 │
│       ├── Generate Refresh Token (30 days)             │
│       └── Store refresh token hash in DB               │
│       │                                                 │
│       ◄── { access_token, refresh_token }              │
│                                                        │
│  Client ──Authorization: Bearer <token>──► FastAPI    │
│       │                                                 │
│       ├── Decode JWT, verify signature (HS256)         │
│       ├── Check expiry                                 │
│       ├── Check token not in blacklist (Redis)         │
│       ├── Extract tenant_id + role                     │
│       └── Attach to request context                    │
└────────────────────────────────────────────────────────┘
```

**RBAC Roles:**

| Role | Permissions | Scope |
|------|------------|-------|
| `owner` | Full access, billing, user management | Tenant-wide |
| `admin` | Manage competitors, reports, team members | Tenant-wide |
| `analyst` | Create reports, view competitors | Tenant-wide |
| `viewer` | Read-only access | Tenant-wide |
| `api` | Programmatic access (API key) | Tenant-wide |

**API Key Authentication:**
- SHA-256 hashed, stored in `api_keys` table
- Rate limited: 1000 req/min per key
- Scoped to single tenant

### 6.2 Data Encryption

| Layer | Method | Details |
|-------|--------|---------|
| In transit | TLS 1.3 | All HTTP/HTTPS, internal service comms |
| At rest (DB) | AES-256 | RDS encryption enabled, KMS-managed key |
| At rest (cache) | AES-256 | ElastiCache encryption at rest |
| At rest (storage) | AES-256 | S3 SSE-S3 default, KMS for report PDFs |
| Secrets | AWS Secrets Manager | DB credentials, API keys, rotated quarterly |
| JWT signing | HS256 | Secret stored in Secrets Manager |
| API keys | SHA-256 | Plaintext never stored, only hash |

### 6.3 Network Security

```
┌──────────────────────────────────────────────────────────┐
│ VPC 10.0.0.0/16                                           │
│                                                           │
│  ┌─────────────────────────────────────────────────┐     │
│  │ Public Subnet (10.0.1.0/24, 10.0.2.0/24)        │     │
│  │                                                  │     │
│  │  ┌──────────┐    ┌──────────────────────────┐   │     │
│  │  │   ALB    │───►│ Fargate: API Tasks        │   │     │
│  │  │ (HTTPS)  │    │ (ingress from ALB only)   │   │     │
│  │  └──────────┘    └──────────────────────────┘   │     │
│  │                                                  │     │
│  │  ┌──────────┐                                   │     │
│  │  │   NAT    │    (outbound: scraping, Claude)   │     │
│  │  └──────────┘                                   │     │
│  └─────────────────────────────────────────────────┘     │
│                                                           │
│  ┌─────────────────────────────────────────────────┐     │
│  │ Private Subnet (10.0.10.0/24, 10.0.11.0/24)     │     │
│  │                                                  │     │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐      │     │
│  │  │ RDS      │  │ Redis    │  │ Elastic-  │      │     │
│  │  │ Postgres │  │ Elasti-  │  │ search    │      │     │
│  │  │          │  │ Cache    │  │           │      │     │
│  │  └──────────┘  └──────────┘  └──────────┘      │     │
│  │                                                  │     │
│  │  ┌──────────────────────────────────────────┐   │     │
│  │  │ Fargate: Worker Tasks (scrape/analysis)   │   │     │
│  │  │ (no public IP, NAT for outbound only)     │   │     │
│  │  └──────────────────────────────────────────┘   │     │
│  └─────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────┘
```

**Security Groups:**

| Group | Inbound | Outbound |
|-------|---------|----------|
| `sg-alb` | 443 from 0.0.0.0/0 | To `sg-api` on 8000 |
| `sg-api` | 8000 from `sg-alb` only | 443 to 0.0.0.0/0 (Claude, Stripe, proxies) |
| `sg-workers` | 443 from `sg-api` only | 443 to 0.0.0.0/0 (Claude, proxies) |
| `sg-rds` | 5432 from `sg-api`, `sg-workers` | None |
| `sg-redis` | 6379 from `sg-api`, `sg-workers` | None |
| `sg-es` | 9200 from `sg-api`, `sg-workers` | None |

### 6.4 Compliance Checklist

| Requirement | Implementation | Status |
|------------|----------------|--------|
| Data isolation | Tenant ID in all queries, no cross-tenant reads | ✓ |
| Encryption at rest | RDS, ElastiCache, S3 all encrypted | ✓ |
| Encryption in transit | TLS 1.3 everywhere | ✓ |
| Access logging | CloudTrail for AWS API, app-level audit logs | ✓ |
| Secret rotation | Secrets Manager, quarterly rotation | ✓ |
| Vulnerability scanning | Trivy in CI/CD, ECR image scanning | ✓ |
| Data retention | 90-day auto-delete for raw scrape data | ✓ |
| PII handling | No PII collected from scraped sources | ✓ |
| Backup & recovery | RDS automated backups (30 days), S3 versioning | ✓ |
| Incident response | CloudWatch alerts → PagerDuty | ✓ |

### 6.5 Scraping-Specific Security

| Concern | Mitigation |
|---------|-----------|
| Rate limiting / blocking | Rotating residential proxies, 1 req/sec/domain limit |
| IP reputation | Rotate proxy IPs, respect robots.txt |
| Legal compliance | Only public data, no scraping behind auth walls |
| Robots.txt | Parsed and enforced per-adapter |
| User-Agent rotation | Realistic browser UA strings, configurable per source |
| CAPTCHA handling | Skip and log, retry with different proxy |

---

## 7. Deployment Architecture

### 7.1 AWS Fargate Services

| Service | Fargate Config | Desired → Max Tasks | Auto Scaling |
|---------|---------------|---------------------|-------------|
| `api-service` | 0.5 vCPU, 1GB | 2 → 10 | CPU > 60%, req/min |
| `scrape-worker` | 1 vCPU, 2GB | 2 → 15 | Queue depth > 50 |
| `analysis-worker` | 1 vCPU, 2GB | 1 → 8 | Queue depth > 20 |
| `report-worker` | 0.25 vCPU, 512MB | 1 → 5 | Queue depth > 10 |
| `celery-beat` | 0.25 vCPU, 512MB | 1 (singleton) | None |

### 7.2 ECS Task Definitions

```json
{
  "family": "competitor-intel-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::role/ecsTaskRole",
  "containerDefinitions": [
    {
      "name": "api",
      "image": "123456789.dkr.ecr.us-east-1.amazonaws.com/competitor-intel:latest",
      "portMappings": [
        { "containerPort": 8000, "protocol": "tcp" }
      ],
      "environment": [
        { "name": "ENVIRONMENT", "value": "production" },
        { "name": "WORKERS", "value": "4" }
      ],
      "secrets": [
        { "name": "DATABASE_URL", "valueFrom": "arn:aws:secretsmanager:...:database-url" },
        { "name": "REDIS_URL", "valueFrom": "arn:aws:secretsmanager:...:redis-url" },
        { "name": "JWT_SECRET", "valueFrom": "arn:aws:secretsmanager:...:jwt-secret" },
        { "name": "ANTHROPIC_API_KEY", "valueFrom": "arn:aws:secretsmanager:...:anthropic-key" }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/competitor-intel-api",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "api"
        }
      },
      "healthCheck": {
        "command": ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 60
      }
    }
  ]
}
```

### 7.3 CI/CD Pipeline

```
┌──────────────────────────────────────────────────────────────┐
│                    CI/CD PIPELINE                              │
│                                                                │
│  Developer ──push──► GitHub                                   │
│       │                                                        │
│       ▼                                                        │
│  GitHub Actions: .github/workflows/ci.yml                     │
│       │                                                        │
│       ├── Stage 1: Validate (2 min)                           │
│       │   ├── Lint (ruff)                                     │
│       │   ├── Type check (mypy)                               │
│       │   ├── Unit tests (pytest)                             │
│       │   └── Import lint (import-linter)                     │
│       │                                                        │
│       ├── Stage 2: Build (5 min)                              │
│       │   ├── Docker build                                    │
│       │   ├── Trivy security scan                             │
│       │   └── Push to ECR (tagged with SHA)                   │
│       │                                                        │
│       ├── Stage 3: Deploy Staging (5 min)                     │
│       │   ├── Update ECS task definition                      │
│       │   ├── Rolling deploy (min 100% healthy)               │
│       │   ├── Run smoke tests                                 │
│       │   └── Run integration tests                           │
│       │                                                        │
│       └── Stage 4: Deploy Production (manual gate)            │
│           ├── Approval required                               │
│           ├── Blue/green deployment                           │
│           ├── Canary: 10% traffic for 5 min                   │
│           ├── Promote to 100%                                 │
│           ├── Health check validation                         │
│           └── Auto-rollback on failure                        │
└──────────────────────────────────────────────────────────────┘
```

### 7.4 Environment Configuration

| Environment | Purpose | Infra | Database | Cache |
|-------------|---------|-------|----------|-------|
| `local` | Development | Docker Compose | SQLite | Local Redis |
| `staging` | Pre-production testing | Fargate (1 task each) | RDS db.t4g.micro | ElastiCache micro |
| `production` | Live | Fargate (auto-scaled) | RDS db.t4g.medium | ElastiCache small |

### 7.5 Deployment Environments

```
┌─────────────────────────────────────────────────────────┐
│                    AWS ACCOUNTS                          │
│                                                           │
│  ┌─────────────────┐    ┌─────────────────┐              │
│  │  Staging Account │    │ Production Acct  │              │
│  │  (dev-team)      │    │ (ops-team)       │              │
│  │                   │    │                   │              │
│  │  Fargate: 1 task  │    │  Fargate: 2-15   │              │
│  │  RDS: t4g.micro  │    │  RDS: t4g.medium │              │
│  │  Redis: micro    │    │  Redis: small    │              │
│  │                   │    │                   │              │
│  │  Auto-deploy on  │    │  Manual approval  │              │
│  │  main branch     │    │  required         │              │
│  └─────────────────┘    └─────────────────┘              │
│                                                           │
│  Shared:                                                 │
│  - ECR (cross-account image replication)                  │
│  - Route 53 (DNS)                                        │
│  - CloudFront (CDN)                                      │
│  - GitHub Actions (CI/CD)                                │
└─────────────────────────────────────────────────────────┘
```

---

## 8. Observability

### 8.1 Metrics

**Application Metrics (Prometheus via cloudwatch_exporter):**

| Metric | Type | Labels | Alert Threshold |
|--------|------|--------|----------------|
| `api_requests_total` | Counter | method, path, status | Error rate > 0.5% |
| `api_request_duration_seconds` | Histogram | method, path | P95 > 2s |
| `scrape_jobs_total` | Counter | source, status | Success rate < 90% |
| `scrape_duration_seconds` | Histogram | source | P95 > 30s |
| `report_generation_duration_seconds` | Histogram | — | P95 > 120s |
| `ai_tokens_used_total` | Counter | agent_type, model | Cost/day > $50 |
| `celery_queue_depth` | Gauge | queue | > 1000 |
| `celery_task_duration_seconds` | Histogram | task_name | P95 > 60s |

**Infrastructure Metrics (AWS CloudWatch):**

| Metric | Source | Alert Threshold |
|--------|--------|----------------|
| CPU utilization | ECS/Fargate | > 80% sustained |
| Memory utilization | ECS/Fargate | > 85% sustained |
| Database connections | RDS | > 80% of max |
| Database CPU | RDS | > 70% sustained |
| Redis memory | ElastiCache | > 80% |
| Error count | ALB | > 5 in 5 min |

### 8.2 Logging

**Structured JSON logs:**
```json
{
  "timestamp": "2026-06-19T10:30:00.000Z",
  "level": "INFO",
  "service": "api",
  "trace_id": "abc-123-def",
  "tenant_id": "t_01HXYZ",
  "user_id": "u_01ABC",
  "method": "POST",
  "path": "/api/v1/reports/generate",
  "status": 202,
  "duration_ms": 45,
  "module": "reports",
  "action": "generate"
}
```

**Log Retention:**
- Application logs: 30 days (CloudWatch Logs)
- Audit logs: 1 year (CloudWatch Logs, different group)
- Scrape logs: 90 days (PostgreSQL, archived to S3)

### 8.3 Alerting

| Alert | Severity | Channel | Response |
|-------|----------|---------|----------|
| API error rate > 0.5% | Critical | PagerDuty | Immediate investigation |
| Scraper success < 90% | Warning | Slack #ops | Check source health |
| Report P95 > 120s | Warning | Slack #ops | Check worker capacity |
| Database CPU > 70% | Critical | PagerDuty | Scale up or optimize |
| Cost per customer > $1.50 | Warning | Slack #finance | Review AI token usage |
| Queue depth > 1000 | Warning | Slack #ops | Scale workers |
| Security scan failure | Critical | PagerDuty | Block deploy |

---

## 9. Cost Model

### 9.1 Monthly Cost Projection

| Scale | Customers | Revenue | Infra Cost | AI Cost | Gross Margin |
|-------|-----------|---------|------------|---------|-------------|
| MVP | 100 | $9,900 | $400 | $50 | 95% |
| Growth | 500 | $49,500 | $500 | $250 | 94% |
| Target | 1,000 | $99,000 | $707 | $500 | 99% |
| Scale | 5,000 | $495,000 | $3,500 | $2,500 | 99% |

### 9.2 Cost Optimization Levers

| Lever | Savings | Implementation |
|-------|---------|---------------|
| Fargate Spot for workers | 60-70% on compute | Use FARGATE_SPOT for scrape/analysis workers |
| Reserved DB instances | 30-40% on database | 1-year commitment after MVP |
| S3 Intelligent-Tiering | 20-30% on storage | Auto-tier old reports |
| Cache optimization | Reduce AI calls | Cache identical report requests |
| Scrape dedup | 15-20% on scraping | Skip sources unchanged since last fetch |

---

## Appendices

### A. Technology Version Pinning

| Technology | Version | Last Updated |
|-----------|---------|-------------|
| Python | 3.12+ | 2026-06-19 |
| FastAPI | 0.110+ | 2026-06-19 |
| PostgreSQL | 16 | 2026-06-19 |
| Redis | 7.x | 2026-06-19 |
| Celery | 5.3+ | 2026-06-19 |
| Elasticsearch | 8.x | 2026-06-19 |
| Docker | 24.x | 2026-06-19 |
| AWS Fargate | Latest | 2026-06-19 |
| React | 18.x | 2026-06-19 |
| Next.js | 14.x | 2026-06-19 |

### B. API Endpoint Summary

| Module | Method | Path | Description |
|--------|--------|------|-------------|
| auth | POST | /api/v1/auth/login | Login |
| auth | POST | /api/v1/auth/refresh | Refresh token |
| auth | POST | /api/v1/auth/logout | Logout |
| competitors | GET | /api/v1/competitors | List competitors |
| competitors | POST | /api/v1/competitors | Add competitor |
| competitors | GET | /api/v1/competitors/{id} | Get competitor |
| competitors | PUT | /api/v1/competitors/{id} | Update competitor |
| competitors | DELETE | /api/v1/competitors/{id} | Remove competitor |
| reports | POST | /api/v1/reports/generate | Generate report |
| reports | GET | /api/v1/reports | List reports |
| reports | GET | /api/v1/reports/{id} | Get report |
| reports | GET | /api/v1/reports/{id}/export | Export PDF/CSV |
| analytics | GET | /api/v1/analytics/overview | Dashboard data |
| billing | GET | /api/v1/billing/subscription | Get subscription |
| webhooks | POST | /api/v1/webhooks | Register webhook |
| admin | GET | /api/v1/admin/scrape-status | Scraper health |
| admin | POST | /api/v1/admin/scrape/trigger | Manual scrape |

### C. Related Documents

- `COMPETITOR_INTEL_ARCHITECTURE.md` — High-level overview (AIH-16)
- `COMPETITOR_INTEL_TECH_STACK.md` — Tech stack reference (AIH-15)
- `TECH_DECISION_LOG.md` — Decision rationale (AIH-10)
- `TECH_STACK_DECISIONS.md` — Stack decisions (AIH-15)
- `COMPETITOR_INTEL_API_SPEC.md` — API specification (AIH-17)
- `SYSTEM_ARCHITECTURE_DETAILED_ADRS.md` — Architecture Decision Records
- `INFRASTRUCTURE_DIAGRAMS.md` — Infrastructure diagram descriptions

---

**Document Owner:** Solutions Architect  
**Review Required:** CTO + CEO  
**Status:** Ready for Review
