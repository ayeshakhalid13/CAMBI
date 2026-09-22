# Architecture Decision Records (ADRs) — Competitor Intelligence SaaS

**Date:** 2026-06-19  
**Author:** Solutions Architect (AIH-21)  
**Status:** All Accepted

---

## ADR-001: Modular Monolith over Microservices

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect, CTO  

### Context

Need architecture for a SaaS platform that scrapes competitor data, runs AI analysis, and serves reports via API + dashboard. Team size: 5–8 engineers. Target: 1,000 customers in Year 1.

### Decision

Adopt a **modular monolith** architecture — single deployable unit with strict internal module boundaries.

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| **Microservices** | Independent scaling/deployment, technology diversity, fault isolation | Operational overhead (service mesh, distributed tracing, saga patterns), team too small, over-engineering at this scale |
| **Modular Monolith** | Simple deployment, strong consistency, easy refactoring, low ops cost | Shared database coupling, all modules scale together, single point of failure |
| **Traditional Monolith** | Simplest to build | No enforceable boundaries, hard to extract services later |

### Rationale

1. **Team size:** 5–8 engineers cannot operate microservices responsibly. Service mesh, distributed tracing, and inter-service auth are full-time jobs.
2. **Data consistency:** Competitor data, reports, and billing require strong consistency. Distributed transactions across services add complexity for no benefit at this scale.
3. **Shared Python runtime:** All modules use FastAPI + Python. No polyglot benefit from service separation.
4. **Cost:** Single Fargate service costs 2–3x less than equivalent microservices deployment.
5. **Migration path:** Module boundaries (import-linter enforced) allow extraction to separate services when scale demands it.

### Consequences

- **Positive:** Single deployment, single database transaction scope, simple local development, fast CI/CD.
- **Negative:** All modules deploy together (mitigated by feature flags), shared database schema.
- **Risk:** If team grows past 15, may need to extract modules. Module boundaries are designed for this.

---

## ADR-002: AWS Fargate over ECS EC2 / Kubernetes

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect, CTO  

### Context

Need container orchestration for FastAPI workers, Celery workers, and scraping services. Stack: FastAPI + PostgreSQL + Redis.

### Decision

Use **AWS Fargate** for all container workloads.

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| **Fargate** | No server management, pay-per-task, auto-scaling built-in, Fargate Spot available | Higher per-task cost than EC2, no SSH access, 4 vCPU / 30GB memory limit |
| **ECS EC2** | Lower cost at steady state, full control | Must manage EC2 instances, patching, AMI updates, capacity planning |
| **Kubernetes (EKS)** | Industry standard, rich ecosystem | Massive operational overhead for 5–8 person team, 2–3x cost of Fargate, not worth it at < 1000 customers |
| **ECS Fargate + Karpenter** | Karpenter optimizes for cost | Adds Kubernetes-style complexity to ECS |

### Rationale

1. **No server management:** Team should focus on product, not OS patching, AMI updates, or EC2 capacity planning.
2. **Fargate Spot:** Scraper and analysis workers can use FARGATE_SPOT (60-70% savings) with graceful shutdown handling.
3. **Auto-scaling:** Native ECS service auto-scaling on CPU/queue depth. No custom infrastructure needed.
4. **Cost at target scale:** ~$340/mo for all Fargate tasks (vs ~$150 EC2). The $190 premium buys zero ops overhead.
5. **Fargate Spot for workers:** Reduces compute cost to near-EC2 levels for non-critical workloads.

### Consequences

- **Positive:** Zero server management, automatic patching, Fargate Spot savings, simple scaling.
- **Negative:** Higher per-task cost (mitigated by Spot), no SSH (mitigated by CloudWatch Logs), 4 vCPU limit per task (sufficient for all workloads).
- **Risk:** Fargate Spot interruption (mitigated by graceful shutdown, 2-minute warning).

---

## ADR-003: Celery + Redis over SQS / Step Functions

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

Need async task queue for daily scraping, AI analysis, report generation, and billing metering.

### Decision

Use **Celery with Redis broker** for all async task processing.

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| **Celery + Redis** | Python-native, battle-tested, rich features (retry, rate limit, periodic tasks), single infrastructure dependency | Redis single point of failure for queue, Celery debugging can be complex |
| **SQS + Lambda** | Fully managed, no worker management | Lambda cold starts (bad for scraping), SQS message size limit, complex retry logic, no periodic tasks without EventBridge |
| **Step Functions** | Visual workflow, built-in retries | Expensive at scale ($0.025/1000 transitions), YAML hell, vendor lock-in |
| **RQ (Redis Queue)** | Simpler than Celery | Less features, smaller community, no rate limiting built-in |

### Rationale

1. **Python-native:** All backend code is Python. Celery integrates seamlessly — no adapter layers needed.
2. **Redis reuse:** Already using Redis for caching and sessions. One infrastructure dependency, not two.
3. **Rich feature set:** Built-in retry with backoff, rate limiting, periodic tasks (Celery Beat), task routing by queue.
4. **Celery Beat:** Replaces separate scheduler infrastructure. Daily scrape scheduling is a config entry.
5. **Cost:** $0 additional infrastructure (uses existing Redis ElastiCache).

### Consequences

- **Positive:** Single queue infrastructure, Python-native, rich retry/scheduling, low cost.
- **Negative:** Redis is single point of failure for queue (mitigated by ElastiCache Multi-AZ), Celery monitoring requires Flower or custom dashboard.
- **Risk:** Redis failure stops all task processing (mitigated by ElastiCache Multi-AZ + automated failover).

---

## ADR-004: PostgreSQL + pgvector over MongoDB / Dedicated Vector DB

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

Need primary database for multi-tenant data. Also need vector storage for AI embeddings (semantic search over competitor data).

### Decision

Use **PostgreSQL 16 with pgvector extension** for both relational data and vector storage.

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| **PostgreSQL + pgvector** | One database, ACID, relational + vector, JSONB for flexible schemas, pgvector sufficient for <1M vectors | pgvector slower than dedicated vector DB at scale, index limitations |
| **PostgreSQL + Pinecone** | Best-in-class vector search | Additional infrastructure, additional cost ($70/mo minimum), vendor lock-in |
| **MongoDB** | Flexible schema, Atlas vector search | Weaker ACID, complex joins, billing data requires relational guarantees |
| **PostgreSQL + Weaviate** | GraphQL-native vector DB | Operational overhead for small team, additional infra |

### Rationale

1. **Single database:** One connection pool, one backup strategy, one monitoring setup. No data sync between relational and vector stores.
2. **JSONB for flexible schemas:** Competitor data varies wildly by source. JSONB columns handle this without schema migrations.
3. **pgvector sufficient:** At < 1,000 customers × 50 competitors × 10 snapshots = 5M vectors max. pgvector handles this with HNSW index.
4. **Migration path:** If pgvector becomes bottleneck, can add Pinecone later. Embedding generation code is abstracted — swap storage backend only.

### Consequences

- **Positive:** Single database, ACID transactions across relational + vector data, lower infrastructure cost.
- **Negative:** pgvector slower than dedicated vector DB at > 10M vectors (mitigated by HNSW index, acceptable for <10M).
- **Risk:** Vector query performance at scale (mitigated by indexing strategy, monitored via pg_stat_statements).

---

## ADR-005: Modular Monolith with Import Boundary Enforcement

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

Modular monolith requires enforceable boundaries to prevent it from becoming a big ball of mud.

### Decision

Enforce module boundaries via `import-linter` in CI/CD. Cross-module imports are forbidden — modules communicate only through their service interfaces.

### Implementation

```python
# .importlinter
[importlinter]
root_package = app

[importlinter:contract:module_boundaries]
name = Module Boundaries
type = layers
layers =
    app.shared
    app.core
    app.modules.auth
    app.modules.competitors
    app.modules.scraping
    app.modules.analysis
    app.modules.reports
    app.modules.billing
    app.modules.webhooks
```

**Rules:**
1. Modules may import from `shared/` and `core/` only.
2. Modules may NOT import from other modules directly.
3. Cross-module communication happens via:
   - Celery tasks (async)
   - Service method calls (sync, within same process)
   - Events via Redis Pub/Sub (real-time)
4. `import-linter` runs in CI on every PR. Violations fail the build.

### Rationale

1. **Enforced boundaries:** Without enforcement, imports creep. Linter catches violations before merge.
2. **Extraction-ready:** When modules need to become separate services, boundaries are clean.
3. **Team scaling:** New developers can work on one module without understanding others.

### Consequences

- **Positive:** Clean module boundaries, CI-enforced, extraction-ready.
- **Negative:** Slightly more ceremony for cross-module data access (must go through service methods).

---

## ADR-006: Celery Task Queues with Priority Routing

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

Multiple async workloads share infrastructure: scraping (bulk, slow), analysis (CPU-heavy, latency-sensitive), reports (customer-facing, high priority), billing (low volume, important).

### Decision

Separate Celery queues per workload with dedicated worker pools and priority routing.

### Configuration

| Queue | Workers | Task Priority | Time Limit |
|-------|---------|---------------|-----------|
| `scrape` | 2–15 (auto-scale) | Low (bulk, async) | 10 min hard |
| `analysis` | 1–8 (auto-scale) | Medium | 5 min soft, 10 min hard |
| `reports` | 1–5 (auto-scale) | High (customer-facing) | 5 min soft |
| `billing` | 1–2 | High | 5 min soft |
| `default` | 1–2 | Low | 5 min soft |

### Rationale

1. **Isolation:** Slow scraping jobs don't block customer-facing report generation.
2. **Scaling:** Each queue scales independently on its own metric (queue depth).
3. **Priority:** Customer requests (reports) get dedicated workers, never queued behind bulk scraping.
4. **Visibility:** Per-queue metrics enable targeted alerting.

### Consequences

- **Positive:** Workload isolation, independent scaling, customer-facing requests never blocked.
- **Negative:** More Fargate tasks running simultaneously (mitigated by auto-scaling, Spot for scrape workers).

---

## ADR-007: JWT + API Key Dual Authentication

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

Two access patterns: (1) Dashboard users interact via browser, (2) External integrations access via API.

### Decision

Support two authentication methods:
- **JWT tokens** for dashboard (browser) sessions
- **API keys** for programmatic access

### Implementation

**JWT Flow (Dashboard):**
- Login → access token (1 hour) + refresh token (30 days)
- Refresh token rotated on each use
- Token blacklist in Redis (for logout)
- RBAC roles: owner, admin, analyst, viewer

**API Key Flow (Programmatic):**
- Generated per-tenant, SHA-256 hashed before storage
- Passed as `X-API-Key` header
- Rate limited: 1000 req/min per key
- Scoped to single tenant

### Rationale

1. **Separation of concerns:** JWT for interactive sessions (short-lived, refreshable), API keys for service integrations (long-lived, revocable).
2. **Industry standard:** Both patterns are well-understood, well-supported by libraries.
3. **Security:** API keys hashed (never stored plaintext), JWT signed and verified on every request.

### Consequences

- **Positive:** Clean separation, industry standard, both patterns well-supported.
- **Negative:** Two auth code paths to maintain (mitigated by shared JWT verification middleware).

---

## ADR-008: Celery Beat for Scheduled Scraping

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

Need daily automated scraping of 50+ sources, with configurable schedules per source.

### Decision

Use **Celery Beat** (built into Celery) for scheduling, with per-source configuration in the database.

### Implementation

```python
# celery beat schedule
CELERY_BEAT_SCHEDULE = {
    "daily-scrape": {
        "task": "app.modules.scraping.tasks.scrape_all_sources",
        "schedule": crontab(hour=2, minute=0),  # 02:00 UTC daily
    },
    "hourly-data-processing": {
        "task": "app.modules.scraping.tasks.process_pending_data",
        "schedule": crontab(minute=0),  # Every hour during scrape window
    },
    "daily-cost-report": {
        "task": "app.modules.billing.tasks.daily_cost_summary",
        "schedule": crontab(hour=6, minute=0),  # 06:00 UTC daily
    },
}
```

Per-source overrides stored in `scrape_sources` table:
```sql
ALTER TABLE scrape_sources
ADD COLUMN schedule_override interval;
-- e.g., '4 hours' for high-frequency sources
```

### Rationale

1. **No additional infrastructure:** Celery Beat runs as a single Fargate task alongside workers.
2. **Database-configurable:** Source schedules can be changed without deployment.
3. **Celery-native:** Retry, monitoring, and error handling integrated with existing Celery infrastructure.

### Consequences

- **Positive:** Simple scheduling, database-configurable, no extra infra.
- **Negative:** Single Beat instance (mitigated by Fargate health check, auto-restart on failure).

---

## ADR-009: Redis as Cache + Queue + Session Store

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

Need caching, message queuing, and session storage. All three are common Redis use cases.

### Decision

Use a **single Redis instance** (ElastiCache) for all three purposes, with logical database separation.

### Configuration

| Logical DB | Purpose | Data | Eviction Policy |
|-----------|---------|------|----------------|
| `db 0` | Celery broker | Task messages | noeviction |
| `db 1` | Celery results | Task results | allkeys-lru |
| `db 2` | Application cache | API responses, scrape data | allkeys-lru (volatile-lru for sessions) |
| `db 3` | Sessions + JWT blacklist | User sessions, revoked tokens | volatile-lru |

### Rationale

1. **Cost:** One ElastiCache instance ($45/mo) vs three separate instances ($135/mo).
2. **Operational simplicity:** One monitoring target, one backup strategy, one scaling decision.
3. **Performance:** Same AZ, sub-millisecond latency for all operations.
4. **Trade-off:** Single point of failure (mitigated by ElastiCache Multi-AZ).

### Consequences

- **Positive:** Cost savings, operational simplicity.
- **Negative:** Single Redis failure affects all subsystems (mitigated by Multi-AZ, < 1 min failover).

---

## ADR-010: Multi-Tenant Data Isolation via Tenant ID

**Status:** Accepted  
**Date:** 2026-06-19  
**Deciders:** Solutions Architect  

### Context

SaaS platform serving multiple customers. Need data isolation without per-tenant databases (too expensive at this scale).

### Decision

**Shared database with tenant_id column** on all tables. Enforced at application layer via SQLAlchemy middleware.

### Implementation

```python
# Tenant scope middleware
class TenantScope:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def apply(self, query):
        return query.filter(Model.tenant_id == self.tenant_id)

# All queries go through this
async def get_competitors(db: Session, tenant_id: str):
    return await db.execute(
        select(Competitor)
        .filter(Competitor.tenant_id == tenant_id)
    )
```

**Row-Level Security (RLS) as defense-in-depth:**
```sql
ALTER TABLE competitors ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON competitors
    USING (tenant_id = current_setting('app.tenant_id'));
```

### Rationale

1. **Cost:** Single database vs N databases. At 1,000 customers, one RDS instance is far cheaper.
2. **Simplicity:** One connection pool, one backup, one monitoring setup.
3. **Security:** RLS provides defense-in-depth. Even if application code has a bug, PostgreSQL enforces isolation.
4. **Audit:** All queries logged with tenant_id for compliance.

### Consequences

- **Positive:** Cost-effective, simple operations, defense-in-depth security.
- **Negative:** Noisy neighbor risk (mitigated by query timeouts, connection limits per tenant).
- **Risk:** Tenant data leakage from application bug (mitigated by RLS, code review, automated tests).

---

## Summary

| ADR | Decision | Key Trade-off |
|-----|----------|--------------|
| 001 | Modular Monolith | Simplicity over independent scaling |
| 002 | AWS Fargate | Cost over control |
| 003 | Celery + Redis | Simplicity over fully managed |
| 004 | PostgreSQL + pgvector | Single DB over best-of-breed vector |
| 005 | Import Boundary Enforcement | Ceremony over flexibility |
| 006 | Priority Task Queues | Infrastructure cost over isolation |
| 007 | JWT + API Key Auth | Two paths over single path |
| 008 | Celery Beat Scheduling | Simplicity over distributed scheduler |
| 009 | Single Redis Instance | Cost over fault isolation |
| 010 | Tenant ID Isolation | Shared DB over per-tenant DB |

---

**Document Owner:** Solutions Architect  
**Review Required:** CTO  
**Status:** All Accepted
