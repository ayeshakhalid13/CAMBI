# Competitor Intelligence SaaS — Tech Stack Reference

**Document Version:** 1.0
**Date:** 2026-06-19
**Owner:** Solutions Architect
**Status:** Draft for CTO/CEO Review
**Parent Issue:** AIH-16

---

## 1. Stack Overview

```
┌──────────────────────────────────────────────────────────┐
│                    FRONTEND                                │
│  React 18 · TypeScript · Vite · Tailwind · Shadcn/ui     │
└───────────────────────────┬──────────────────────────────┘
                            │ REST API + WebSocket
┌───────────────────────────▼──────────────────────────────┐
│                    BACKEND                                 │
│  Python 3.12 · FastAPI · Pydantic · Celery               │
└───────────────────────────┬──────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────┐
│                    DATA                                     │
│  PostgreSQL 15 · Redis 7 · S3 · Celery Broker            │
└──────────────────────────────────────────────────────────┘
```

---

## 2. Backend Stack

### 2.1 Language & Runtime

| Component | Choice | Version | Rationale |
|-----------|--------|---------|-----------|
| Language | Python | 3.12 | Async/await native, ML ecosystem, rapid dev |
| Runtime | CPython + uvicorn | — | ASGI server for FastAPI |

**Why Python over Node.js:**
- Superior async/concurrent libraries (asyncio, aiohttp)
- Native ML/AI ecosystem (anthropic SDK, pandas, numpy)
- Pydantic for validation (same quality as Zod, Python-native)
- Celery is Python-native (no interop needed)

---

### 2.2 API Framework

| Component | Choice | Version | Rationale |
|-----------|--------|---------|-----------|
| Framework | FastAPI | 0.110+ | Async, OpenAPI auto-gen, dependency injection |
| Validation | Pydantic | v2 | Type-safe request/response, serializer |
| Server | uvicorn | — | ASGI, hot reload, production-grade |
| Middleware | Starlette | — | CORS, GZip, sessions |

**Key Features Used:**
- `@app.get/post` decorators with automatic OpenAPI docs
- `Depends()` for auth, DB sessions, rate limiting
- Background tasks for async report generation
- WebSocket support for real-time dashboard updates

---

### 2.3 Task Queue

| Component | Choice | Version | Rationale |
|-----------|--------|---------|-----------|
| Queue | Celery | 5.3+ | Battle-tested, Python-native, Redis broker |
| Broker | Redis | 7.x | Same instance as cache, no extra infra |
| Result Backend | Redis | 7.x | Fast lookup for job status |

**Configuration:**
```python
CELERY_BROKER_URL = "redis://localhost:6379/0"
CELERY_RESULT_BACKEND = "redis://localhost:6379/1"
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_ROUTES = {
    "scraping.*": {"queue": "scrape"},
    "analysis.*": {"queue": "analysis"},
    "reports.*": {"queue": "reports"},
}
```

**Task Queues:**
| Queue | Workers | Purpose |
|-------|---------|---------|
| `scrape` | 10 | Daily scraping jobs |
| `analysis` | 5 | AI report generation |
| `reports` | 3 | Report assembly + export |
| `default` | 2 | Misc background tasks |

---

### 2.4 Scraping

| Component | Choice | Version | Rationale |
|-----------|--------|---------|-----------|
| HTTP Client | aiohttp | 3.9+ | Async, connection pooling, retry |
| Browser Automation | Playwright | 1.40+ | Dynamic pages, JS rendering |
| HTML Parsing | BeautifulSoup4 | — | Simple DOM parsing |
| Scheduling | Celery Beat | — | Cron-like scheduling via Redis |

**Scraping Strategy:**
- Tier 1 (APIs, RSS): aiohttp, direct fetch
- Tier 2 (static pages): aiohttp + BeautifulSoup
- Tier 3 (dynamic pages): Playwright headless browser
- Rate limiting: `aiolimiter` (token bucket per domain)
- Proxy rotation: residential proxy pool via API

---

## 3. Data Layer

### 3.1 Primary Database

| Component | Choice | Version | Rationale |
|-----------|--------|---------|-----------|
| Database | PostgreSQL | 15 | ACID, JSONB, full-text search, proven scale |
| ORM | SQLAlchemy | 2.0+ | Async support, mature, flexible |
| Migrations | Alembic | — | Schema versioning, rollback support |

**Configuration:**
```python
DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/competitor_intel"
```

**Key Features Used:**
- JSONB columns for flexible scraped data storage
- Full-text search for competitor names/descriptions
- Partial indexes for active records
- Connection pooling: 20 connections (API), 10 (workers)

---

### 3.2 Cache Layer

| Component | Choice | Version | Rationale |
|-----------|--------|---------|-----------|
| Cache | Redis | 7.x | Sub-ms latency, rich data structures |
| Client | redis-py (async) | 5.0+ | Native async, connection pooling |

**Cache Strategy:**
| Pattern | Use Case | TTL |
|---------|----------|-----|
| Cache-aside | API responses (competitor list, reports) | 5 min |
| Write-through | Session tokens | 1 hour |
| Write-behind | Usage counters | 1 min flush |
| Session store | User sessions | 24 hours |

**Key Namespaces:**
```
session:{session_id}           → User session (JSON)
competitor:{id}:profile        → Latest profile (JSON)
report:{id}                    → Generated report (JSON)
rate_limit:{tenant_id}         → Request counter (INT)
scrape:last_run:{source_id}    → Timestamp (STRING)
```

---

### 3.3 Object Storage

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Storage | AWS S3 | Scalable, durable, cost-effective |
| Access | boto3 (async) | Python-native |

**Bucket Structure:**
```
competitor-intel-{env}/
├── reports/{customer_id}/{report_id}.pdf
├── reports/{customer_id}/{report_id}.csv
├── snapshots/{source_id}/{date}/raw/
└── exports/{customer_id}/{export_id}.zip
```

---

## 4. AI/ML Stack

### 4.1 LLM Integration

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Primary LLM | Claude API (Anthropic) | Quality analysis, compliance, cost |
| Model | claude-3.5-sonnet | Best quality/cost tradeoff |
| SDK | anthropic (Python) | Official SDK, async support |

**Cost Model:**
- Input: ~1500 tokens per competitor data chunk
- Output: ~800 tokens per analysis section
- 20 competitors × 4 agents = 80 API calls per report
- Cost per report: ~$0.40 (at current pricing)

**Prompt Management:**
- Version-controlled prompts in `/prompts/` directory
- Semantic versioning: `pricing_agent_v2.1.md`
- A/B testing: Compare prompt versions on eval set
- Rollback: Revert to previous version on quality drop

---

### 4.2 Evaluation Framework

| Component | Purpose |
|-----------|---------|
| Eval dataset | 20 manually-verified competitor profiles |
| Metrics | Accuracy per field (pricing tier, features, sentiment) |
| Target | 95%+ accuracy on holdout set |
| Automation | Weekly eval run, results logged to Grafana |

---

## 5. Frontend Stack

| Component | Choice | Version | Rationale |
|-----------|--------|---------|-----------|
| Framework | React | 18 | Industry standard, ecosystem |
| Language | TypeScript | 5.3+ | Type safety, fewer bugs |
| Build Tool | Vite | 5+ | Fast dev, instant HMR |
| Styling | Tailwind CSS | 3.4+ | Utility-first, consistent |
| UI Library | Shadcn/ui | — | Composable, accessible |
| State Mgmt | Zustand | — | Simple, performant |
| Data Fetching | TanStack Query | v5 | Caching, optimistic updates |
| Charts | Recharts | — | React-native, accessible |
| Forms | React Hook Form | — | Performance, validation |
| WebSocket | Socket.io client | — | Real-time dashboard updates |

---

## 6. Infrastructure & DevOps

### 6.1 Container & Orchestration

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Container | Docker | Standardization, reproducibility |
| Orchestration | AWS ECS (Fargate) | Serverless containers, no node management |
| Load Balancer | ALB | SSL termination, path routing |

**Why ECS over Kubernetes:**
- Simpler ops for < 20 services
- No cluster management overhead
- Fargate = no EC2 instances to manage
- Sufficient for 1000-customer scale
- Easy migration to EKS later if needed

---

### 6.2 CI/CD

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Pipeline | GitHub Actions | Integrated, simple, free for public |
| Registry | AWS ECR | Private Docker images |
| Deploy | AWS CDK | Infrastructure as code |
| Secrets | AWS Secrets Manager | Rotation, audit trail |

**Pipeline Stages:**
```
PR → Lint (ruff) → Type Check (mypy) → Unit Tests (pytest)
  → Build Docker → Push to ECR
  → Deploy to ECS (staging) → Smoke Tests
  → Manual Approval → Deploy to ECS (production)
```

---

### 6.3 Monitoring & Observability

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Metrics | Prometheus + Grafana | Industry standard, rich viz |
| Logs | CloudWatch Logs | AWS-native, no extra infra |
| Tracing | OpenTelemetry | Vendor-neutral, spans |
| Alerting | PagerDuty | On-call management |

**Key Dashboards:**
1. System Health (error rates, latency, uptime)
2. Business Metrics (customers, reports, revenue)
3. Cost Tracking (API costs, infra costs)
4. Scraping Status (source health, failures)

---

## 7. Development Tools

| Tool | Purpose |
|------|---------|
| ruff | Python linter + formatter (fast) |
| mypy | Static type checking |
| pytest | Unit + integration testing |
| pre-commit | Git hooks for lint/type check |
| Docker Compose | Local development environment |
| pgAdmin | Database management |
| Redis Insight | Cache inspection |

---

## 8. Version Summary

| Component | Version | EOL |
|-----------|---------|-----|
| Python | 3.12 | Oct 2028 |
| FastAPI | 0.110+ | Active |
| PostgreSQL | 15 | Nov 2027 |
| Redis | 7.x | Active |
| React | 18 | Active |
| Node.js (build) | 20 LTS | Apr 2026 |

---

## 9. Cost Estimate (Monthly at 1000 Customers)

| Category | Item | Cost |
|----------|------|------|
| Compute | ECS Fargate (API: 5 pods, Workers: 15) | $800 |
| Database | RDS PostgreSQL (db.r6g.large) | $300 |
| Cache | ElastiCache Redis (3-node, 16GB) | $200 |
| Storage | S3 (500GB) | $50 |
| AI | Claude API (100 reports/day) | $500 |
| Scraping | Residential proxies | $300 |
| CDN | CloudFront | $50 |
| Monitoring | CloudWatch + PagerDuty | $100 |
| Misc | Secrets Manager, Route53 | $50 |
| **Total** | | **~$2,350/mo** |

**Per-customer cost:** ~$2.35/mo
**Target margin:** 70%+ (at $800/mo Starter plan)

---

**Document Owner:** Solutions Architect
**Review Required:** CTO + CEO
**Status:** Draft → Review → Approved
