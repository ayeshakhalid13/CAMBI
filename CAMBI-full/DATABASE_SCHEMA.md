# Competitor Intelligence SaaS — Database Schema Design

**Document Version:** 1.0  
**Date:** 2026-06-19  
**Owner:** Backend Engineer  
**Status:** Draft  
**Parent Issue:** AIH-20  
**Tech Stack:** PostgreSQL 16 + pgvector

---

## 1. Overview

This document defines the database schema for the Competitor Intelligence SaaS platform. The design supports multi-tenant isolation, high-volume scraping data, AI-powered analysis with vector embeddings, and real-time analytics.

**Key Design Principles:**
- Multi-tenant isolation via `tenant_id` on all customer-facing tables
- JSONB for flexible scraped data storage
- pgvector extension for AI embeddings and semantic search
- Temporal tables for audit trail and historical analysis
- Partitioning for time-series data (metrics, logs)

---

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    TENANTS ||--o{ USERS : has
    TENANTS ||--o{ TEAMS : has
    TENANTS ||--o{ COMPETITORS : tracks
    TENANTS ||--o{ REPORTS : generates
    TENANTS ||--o{ ALERTS : configures
    TENANTS ||--o{ DATA_SOURCES : owns
    
    USERS ||--o{ TEAMS : belongs_to
    USERS ||--o{ REPORTS : creates
    USERS ||--o{ ALERTS : creates
    
    TEAMS ||--o{ TEAM_MEMBERS : has
    USERS ||--o{ TEAM_MEMBERS : is_member
    
    COMPETITORS ||--o{ COMPETITOR_DATA : has
    COMPETITORS ||--o{ COMPETITOR_FEATURES : has
    COMPETITORS ||--o{ COMPETITOR_EMBEDDINGS : has
    COMPETITORS ||--o{ ALERTS : triggers
    
    DATA_SOURCES ||--o{ SCRAPE_JOBS : runs
    SCRAPE_JOBS ||--o{ SCRAPE_RESULTS : produces
    
    REPORTS ||--o{ REPORT_SECTIONS : contains
    REPORTS ||--o{ REPORT_EMBEDDINGS : has
    
    METRICS ||--o{ METRIC_TIME_SERIES : stores
    ALERTS ||--o{ ALERT_HISTORY : logs
```

---

## 3. Core Tables

### 3.1 Tenants (Multi-tenant Isolation)

```sql
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    domain VARCHAR(255),
    plan VARCHAR(50) NOT NULL DEFAULT 'starter',
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_tenants_slug ON tenants(slug);
CREATE INDEX idx_tenants_status ON tenants(status) WHERE deleted_at IS NULL;
```

**Plan Tiers:** `starter`, `professional`, `enterprise`

---

### 3.2 Users

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) NOT NULL DEFAULT 'viewer',
    avatar_url VARCHAR(500),
    last_login_at TIMESTAMPTZ,
    email_verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,
    UNIQUE(tenant_id, email)
);

-- Indexes
CREATE INDEX idx_users_tenant ON users(tenant_id);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(tenant_id, role);

-- Roles: admin, manager, analyst, viewer
```

---

### 3.3 Teams

```sql
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE team_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL DEFAULT 'member',
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(team_id, user_id)
);

-- Indexes
CREATE INDEX idx_teams_tenant ON teams(tenant_id);
CREATE INDEX idx_team_members_team ON team_members(team_id);
CREATE INDEX idx_team_members_user ON team_members(user_id);
```

---

### 3.4 Competitors

```sql
CREATE TABLE competitors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(255),
    industry VARCHAR(100),
    description TEXT,
    logo_url VARCHAR(500),
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    tags JSONB DEFAULT '[]',
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

-- Indexes
CREATE INDEX idx_competitors_tenant ON competitors(tenant_id);
CREATE INDEX idx_competitors_domain ON competitors(tenant_id, domain);
CREATE INDEX idx_competitors_industry ON competitors(tenant_id, industry);
CREATE INDEX idx_competitors_status ON competitors(tenant_id, status) WHERE deleted_at IS NULL;
CREATE INDEX idx_competitors_search ON competitors USING gin(to_tsvector('english', name || ' ' || COALESCE(description, '')));
```

---

### 3.5 Data Sources

```sql
CREATE TABLE data_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    name VARCHAR(255) NOT NULL,
    source_type VARCHAR(50) NOT NULL, -- api, rss, website, social
    url VARCHAR(1000),
    config JSONB NOT NULL DEFAULT '{}',
    schedule VARCHAR(100), -- cron expression
    priority INTEGER DEFAULT 5, -- 1-10, higher = more important
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    last_sync_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_data_sources_tenant ON data_sources(tenant_id);
CREATE INDEX idx_data_sources_status ON data_sources(tenant_id, status);
CREATE INDEX idx_data_sources_schedule ON data_sources(schedule) WHERE status = 'active';
```

---

## 4. Scraping & Data Tables

### 4.1 Scrape Jobs

```sql
CREATE TABLE scrape_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    source_id UUID NOT NULL REFERENCES data_sources(id),
    competitor_id UUID REFERENCES competitors(id),
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Status: pending, running, completed, failed, cancelled

-- Indexes
CREATE INDEX idx_scrape_jobs_source ON scrape_jobs(source_id);
CREATE INDEX idx_scrape_jobs_status ON scrape_jobs(status);
CREATE INDEX idx_scrape_jobs_created ON scrape_jobs(created_at DESC);
```

---

### 4.2 Scrape Results (Partitioned by Month)

```sql
CREATE TABLE scrape_results (
    id UUID DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES scrape_jobs(id),
    tenant_id UUID NOT NULL,
    competitor_id UUID,
    source_id UUID NOT NULL,
    raw_data JSONB NOT NULL,
    normalized_data JSONB,
    data_hash VARCHAR(64), -- SHA-256 for dedup
    status VARCHAR(50) NOT NULL DEFAULT 'raw',
    scraped_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (id, scraped_at)
) PARTITION BY RANGE (scraped_at);

-- Create monthly partitions
CREATE TABLE scrape_results_2026_07 PARTITION OF scrape_results
    FOR VALUES FROM ('2026-07-01') TO ('2026-08-01');
CREATE TABLE scrape_results_2026_08 PARTITION OF scrape_results
    FOR VALUES FROM ('2026-08-01') TO ('2026-09-01');
-- ... auto-generate via pg_partman

-- Indexes
CREATE INDEX idx_scrape_results_job ON scrape_results(job_id);
CREATE INDEX idx_scrape_results_competitor ON scrape_results(competitor_id, scraped_at DESC);
CREATE INDEX idx_scrape_results_hash ON scrape_results(data_hash);
CREATE INDEX idx_scrape_results_status ON scrape_results(status);
```

---

### 4.3 Competitor Data (Latest Snapshot)

```sql
CREATE TABLE competitor_data (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    competitor_id UUID NOT NULL REFERENCES competitors(id),
    tenant_id UUID NOT NULL,
    data_type VARCHAR(100) NOT NULL, -- pricing, features, news, hiring, etc.
    data JSONB NOT NULL,
    confidence_score DECIMAL(3,2), -- 0.00-1.00
    source_id UUID REFERENCES data_sources(id),
    valid_from TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    valid_to TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_competitor_data_competitor ON competitor_data(competitor_id);
CREATE INDEX idx_competitor_data_type ON competitor_data(competitor_id, data_type);
CREATE INDEX idx_competitor_data_valid ON competitor_data(competitor_id, valid_from DESC) WHERE valid_to IS NULL;
```

---

### 4.4 Competitor Features

```sql
CREATE TABLE competitor_features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    competitor_id UUID NOT NULL REFERENCES competitors(id),
    tenant_id UUID NOT NULL,
    feature_name VARCHAR(255) NOT NULL,
    feature_category VARCHAR(100),
    description TEXT,
    status VARCHAR(50), -- available, beta, planned, deprecated
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_url VARCHAR(1000),
    metadata JSONB DEFAULT '{}'
);

-- Indexes
CREATE INDEX idx_competitor_features_competitor ON competitor_features(competitor_id);
CREATE INDEX idx_competitor_features_category ON competitor_features(competitor_id, feature_category);
CREATE INDEX idx_competitor_features_status ON competitor_features(competitor_id, status);
```

---

## 5. Reports & Analysis Tables

### 5.1 Reports

```sql
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    created_by UUID NOT NULL REFERENCES users(id),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    report_type VARCHAR(50) NOT NULL DEFAULT 'competitor_analysis',
    competitor_ids UUID[] NOT NULL,
    date_from DATE,
    date_to DATE,
    parameters JSONB DEFAULT '{}',
    result_summary JSONB,
    file_url VARCHAR(1000),
    token_count INTEGER,
    cost_cents INTEGER,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Status: pending, processing, completed, failed

-- Indexes
CREATE INDEX idx_reports_tenant ON reports(tenant_id);
CREATE INDEX idx_reports_created_by ON reports(created_by);
CREATE INDEX idx_reports_status ON reports(tenant_id, status);
CREATE INDEX idx_reports_created ON reports(tenant_id, created_at DESC);
CREATE INDEX idx_reports_type ON reports(tenant_id, report_type);
```

---

### 5.2 Report Sections

```sql
CREATE TABLE report_sections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id UUID NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL,
    section_type VARCHAR(100) NOT NULL, -- pricing_analysis, product_analysis, etc.
    competitor_id UUID REFERENCES competitors(id),
    content JSONB NOT NULL,
    confidence_score DECIMAL(3,2),
    agent_model VARCHAR(100),
    token_count INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_report_sections_report ON report_sections(report_id);
CREATE INDEX idx_report_sections_type ON report_sections(report_id, section_type);
```

---

## 6. Vector Embeddings (pgvector)

### 6.1 Enable pgvector Extension

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

---

### 6.2 Competitor Embeddings

```sql
CREATE TABLE competitor_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    competitor_id UUID NOT NULL REFERENCES competitors(id),
    tenant_id UUID NOT NULL,
    embedding_type VARCHAR(50) NOT NULL, -- profile, pricing, features, news
    embedding vector(1536), -- OpenAI text-embedding-3-small dimension
    content_hash VARCHAR(64),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for vector similarity search
CREATE INDEX idx_competitor_embeddings_competitor ON competitor_embeddings(competitor_id);
CREATE INDEX idx_competitor_embeddings_type ON competitor_embeddings(competitor_id, embedding_type);
CREATE INDEX idx_competitor_embeddings_vector ON competitor_embeddings USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100); -- Adjust based on data volume

-- Alternative: HNSW index for better query performance at scale
-- CREATE INDEX idx_competitor_embeddings_hnsw ON competitor_embeddings 
--     USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);
```

---

### 6.3 Report Embeddings

```sql
CREATE TABLE report_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id UUID NOT NULL REFERENCES reports(id),
    tenant_id UUID NOT NULL,
    section_id UUID REFERENCES report_sections(id),
    embedding vector(1536),
    content_text TEXT,
    content_hash VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_report_embeddings_report ON report_embeddings(report_id);
CREATE INDEX idx_report_embeddings_vector ON report_embeddings USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 50);
```

---

### 6.4 Semantic Search Function

```sql
-- Find similar competitors based on embedding
CREATE OR REPLACE FUNCTION find_similar_competitors(
    p_tenant_id UUID,
    p_embedding vector(1536),
    p_embedding_type VARCHAR(50),
    p_limit INTEGER DEFAULT 10
)
RETURNS TABLE (
    competitor_id UUID,
    similarity DECIMAL(3,4)
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        ce.competitor_id,
        (1 - (ce.embedding <=> p_embedding))::DECIMAL(3,4) AS similarity
    FROM competitor_embeddings ce
    WHERE ce.tenant_id = p_tenant_id
        AND ce.embedding_type = p_embedding_type
    ORDER BY ce.embedding <=> p_embedding
    LIMIT p_limit;
END;
$$;
```

---

## 7. Alerts & Notifications

### 7.1 Alerts Configuration

```sql
CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    created_by UUID NOT NULL REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    alert_type VARCHAR(50) NOT NULL, -- price_change, feature_update, news_mention, etc.
    competitor_id UUID REFERENCES competitors(id),
    conditions JSONB NOT NULL DEFAULT '{}',
    notification_channels JSONB NOT NULL DEFAULT '["email"]',
    is_active BOOLEAN NOT NULL DEFAULT true,
    last_triggered_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_alerts_tenant ON alerts(tenant_id);
CREATE INDEX idx_alerts_competitor ON alerts(competitor_id);
CREATE INDEX idx_alerts_active ON alerts(tenant_id, is_active) WHERE is_active = true;
```

---

### 7.2 Alert History

```sql
CREATE TABLE alert_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_id UUID NOT NULL REFERENCES alerts(id),
    tenant_id UUID NOT NULL,
    competitor_id UUID REFERENCES competitors(id),
    trigger_data JSONB NOT NULL,
    notification_status VARCHAR(50) NOT NULL DEFAULT 'pending',
    notified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_alert_history_alert ON alert_history(alert_id);
CREATE INDEX idx_alert_history_created ON alert_history(created_at DESC);
```

---

## 8. Analytics & Metrics Tables

### 8.1 Metrics Definitions

```sql
CREATE TABLE metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    metric_name VARCHAR(100) NOT NULL,
    metric_type VARCHAR(50) NOT NULL, -- counter, gauge, histogram
    unit VARCHAR(50),
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(tenant_id, metric_name)
);

-- Indexes
CREATE INDEX idx_metrics_tenant ON metrics(tenant_id);
```

---

### 8.2 Metric Time Series (Partitioned by Day)

```sql
CREATE TABLE metric_time_series (
    id UUID DEFAULT gen_random_uuid(),
    metric_id UUID NOT NULL REFERENCES metrics(id),
    tenant_id UUID NOT NULL,
    value DECIMAL(20,4) NOT NULL,
    tags JSONB DEFAULT '{}',
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (id, recorded_at)
) PARTITION BY RANGE (recorded_at);

-- Create daily partitions
CREATE TABLE metric_time_series_2026_07_01 PARTITION OF metric_time_series
    FOR VALUES FROM ('2026-07-01') TO ('2026-07-02');
-- ... auto-generate via pg_partman

-- Indexes
CREATE INDEX idx_metric_ts_metric ON metric_time_series(metric_id, recorded_at DESC);
CREATE INDEX idx_metric_ts_tenant ON metric_time_series(tenant_id, recorded_at DESC);
```

---

### 8.3 Usage Tracking

```sql
CREATE TABLE usage_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    user_id UUID REFERENCES users(id),
    action VARCHAR(100) NOT NULL, -- api_call, report_generated, etc.
    resource_type VARCHAR(100),
    resource_id UUID,
    metadata JSONB DEFAULT '{}',
    token_count INTEGER,
    cost_cents INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Partition by month
CREATE TABLE usage_tracking_2026_07 PARTITION OF usage_tracking
    FOR VALUES FROM ('2026-07-01') TO ('2026-08-01');

-- Indexes
CREATE INDEX idx_usage_tenant ON usage_tracking(tenant_id, created_at DESC);
CREATE INDEX idx_usage_action ON usage_tracking(tenant_id, action);
CREATE INDEX idx_usage_user ON usage_tracking(user_id, created_at DESC);
```

---

## 9. Redis Cache Key Patterns

### 9.1 Session Cache

```
session:{session_id}                    → JSON (user data, TTL: 24h)
session:{session_id}:permissions        → JSON (RBAC permissions, TTL: 1h)
```

### 9.2 Competitor Cache

```
competitor:{tenant_id}:{id}:profile     → JSON (competitor profile, TTL: 5min)
competitor:{tenant_id}:{id}:features    → JSON (feature list, TTL: 5min)
competitor:{tenant_id}:{id}:pricing     → JSON (pricing data, TTL: 5min)
competitor:{tenant_id}:list             → JSON (competitor list, TTL: 2min)
```

### 9.3 Report Cache

```
report:{tenant_id}:{id}:status         → String (status, TTL: 1min)
report:{tenant_id}:{id}:result         → JSON (report data, TTL: 1h)
report:{tenant_id}:recent              → JSON (recent reports list, TTL: 5min)
```

### 9.4 Rate Limiting

```
ratelimit:{tenant_id}:api              → Counter (requests per minute)
ratelimit:{tenant_id}:scrape           → Counter (scrape requests per hour)
ratelimit:{user_id}:login              → Counter (login attempts)
```

### 9.5 Real-time Data

```
realtime:{tenant_id}:competitor:{id}    → JSON (latest competitor update)
realtime:{tenant_id}:alerts             → List (pending alerts)
websocket:{tenant_id}:connections       → Set (connected WebSocket client IDs)
```

### 9.6 Job Queue (Celery)

```
celery:queue:scrape                     → List (scrape jobs)
celery:queue:analysis                   → List (analysis jobs)
celery:result:{task_id}                 → JSON (task result, TTL: 24h)
celery:beat:schedule                    → Sorted Set (scheduled tasks)
```

---

## 10. Migration Strategy

### 10.1 Versioning Scheme

Use Alembic with semantic versioning:

```
migrations/
├── versions/
│   ├── 001_initial_schema.py
│   ├── 002_add_pgvector.py
│   ├── 003_add_partitions.py
│   └── ...
└── env.py
```

### 10.2 Migration Template

```python
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

### 10.3 Migration Commands

```bash
# Generate new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# Show current version
alembic current

# Show migration history
alembic history
```

### 10.4 Partition Management

Use pg_partman for automatic partition creation:

```sql
-- Install pg_partman
CREATE EXTENSION pg_partman;

-- Create partitioned table
SELECT partman.create_parent(
    p_parent_table => 'public.scrape_results',
    p_control => 'scraped_at',
    p_type => 'native',
    p_interval => 'monthly'
);

-- Auto-create future partitions
SELECT partman.run_maintenance();
```

---

## 11. Indexing Strategy

### 11.1 Primary Indexes

| Table | Index Type | Columns | Purpose |
|-------|-----------|---------|---------|
| All core tables | B-tree | `id` | Primary key lookup |
| All core tables | B-tree | `tenant_id` | Multi-tenant isolation |
| competitors | GIN | `to_tsvector(name, description)` | Full-text search |
| competitor_embeddings | IVFFlat/HNSW | `embedding` | Vector similarity search |

### 11.2 Partial Indexes

```sql
-- Active competitors only
CREATE INDEX idx_competitors_active ON competitors(tenant_id) 
    WHERE deleted_at IS NULL AND status = 'active';

-- Pending scrape jobs
CREATE INDEX idx_scrape_jobs_pending ON scrape_jobs(source_id, created_at) 
    WHERE status = 'pending';

-- Active alerts
CREATE INDEX idx_alerts_active ON alerts(tenant_id) 
    WHERE is_active = true;
```

### 11.3 Covering Indexes

```sql
-- Competitor list query optimization
CREATE INDEX idx_competitors_list_cover ON competitors(tenant_id, created_at DESC) 
    INCLUDE (name, domain, industry, status);

-- Report list query optimization
CREATE INDEX idx_reports_list_cover ON reports(tenant_id, created_at DESC) 
    INCLUDE (title, status, report_type);
```

---

## 12. Query Optimization

### 12.1 Common Query Patterns

**Get competitor with latest data:**
```sql
-- Optimized with lateral join
SELECT c.*, cd.data, cd.confidence_score
FROM competitors c
LEFT JOIN LATERAL (
    SELECT data, confidence_score
    FROM competitor_data
    WHERE competitor_id = c.id
    ORDER BY valid_from DESC
    LIMIT 1
) cd ON true
WHERE c.tenant_id = $1
    AND c.deleted_at IS NULL
ORDER BY c.created_at DESC;
```

**Semantic search for similar competitors:**
```sql
-- Vector similarity search
SELECT 
    c.id,
    c.name,
    c.domain,
    (1 - (ce.embedding <=> $1)) AS similarity
FROM competitor_embeddings ce
JOIN competitors c ON c.id = ce.competitor_id
WHERE ce.tenant_id = $2
    AND ce.embedding_type = 'profile'
ORDER BY ce.embedding <=> $1
LIMIT 10;
```

**Aggregated metrics for dashboard:**
```sql
-- Use materialized view for dashboard metrics
CREATE MATERIALIZED VIEW mv_dashboard_metrics AS
SELECT 
    tenant_id,
    DATE_TRUNC('day', created_at) AS date,
    COUNT(*) AS reports_count,
    SUM(token_count) AS total_tokens,
    SUM(cost_cents) AS total_cost
FROM reports
WHERE status = 'completed'
GROUP BY tenant_id, DATE_TRUNC('day', created_at);

CREATE UNIQUE INDEX idx_mv_dashboard_metrics ON mv_dashboard_metrics(tenant_id, date);

-- Refresh daily
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_dashboard_metrics;
```

---

## 13. Seed Data Strategy

### 13.1 Development Seed Data

```sql
-- Create default tenant
INSERT INTO tenants (id, name, slug, plan, status)
VALUES ('00000000-0000-0000-0000-000000000001', 'Demo Tenant', 'demo', 'enterprise', 'active');

-- Create admin user (password: demo123)
INSERT INTO users (id, tenant_id, email, password_hash, full_name, role, email_verified_at)
VALUES (
    '00000000-0000-0000-0000-000000000002',
    '00000000-0000-0000-0000-000000000001',
    'admin@demo.com',
    '$2b$12$LJ3m4ys3Lz0wqV9rK5e5xuQJQr5z6y7u8i9o0p1a2s3d4f5g6h7',
    'Demo Admin',
    'admin',
    NOW()
);

-- Sample competitors
INSERT INTO competitors (id, tenant_id, name, domain, industry, description)
VALUES 
    ('00000000-0000-0000-0000-000000000010', '00000000-0000-0000-0000-000000000001', 'Acme Corp', 'acme.com', 'SaaS', 'Enterprise software company'),
    ('00000000-0000-0000-0000-000000000011', '00000000-0000-0000-0000-000000000001', 'TechStart', 'techstart.io', 'SaaS', 'Startup in AI space'),
    ('00000000-0000-0000-0000-000000000012', '00000000-0000-0000-0000-000000000001', 'DataFlow', 'dataflow.ai', 'Data', 'Data analytics platform');
```

### 13.2 Production Seed Data

```bash
# Run seed script
python -m app.seeds.run --env production

# Or via Alembic
alembic upgrade head
python -m app.seeds.admin_user
```

### 13.3 Test Data Generation

```python
# tests/fixtures/seed_data.py
import factory
from app.models import Competitor, Report

class CompetitorFactory(factory.Factory):
    class Meta:
        model = Competitor
    
    name = factory.Faker('company')
    domain = factory.Faker('domain_name')
    industry = factory.Faker('word')
    status = 'active'

class ReportFactory(factory.Factory):
    class Meta:
        model = Report
    
    title = factory.Faker('sentence')
    status = 'completed'
    token_count = factory.Faker('random_int', min=1000, max=10000)
    cost_cents = factory.Faker('random_int', min=10, max=100)
```

---

## 14. Performance Considerations

### 14.1 Connection Pooling

```python
# Database configuration
DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/competitor_intel"

# Connection pool settings
engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,          # API connections
    max_overflow=10,       # Burst capacity
    pool_timeout=30,       # Connection timeout
    pool_recycle=1800,     # Recycle connections every 30 min
    pool_pre_ping=True     # Verify connections before use
)
```

### 14.2 Read Replicas

```python
# Read replica for analytics queries
READ_REPLICA_URL = "postgresql+asyncpg://user:pass@replica/competitor_intel"

# Use for dashboard queries, report generation
# Use primary for writes, transactional reads
```

### 14.3 Query Monitoring

```sql
-- Enable query logging for slow queries
ALTER SYSTEM SET log_min_duration_statement = 1000; -- 1 second
ALTER SYSTEM SET log_statement = 'none';

-- Check slow queries
SELECT query, calls, mean_exec_time, total_exec_time
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 20;
```

---

## 15. Security Considerations

### 15.1 Row-Level Security (RLS)

```sql
-- Enable RLS on tenant-scoped tables
ALTER TABLE competitors ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;

-- Create policy for tenant isolation
CREATE POLICY tenant_isolation ON competitors
    USING (tenant_id = current_setting('app.current_tenant_id')::UUID);

CREATE POLICY tenant_isolation ON reports
    USING (tenant_id = current_setting('app.current_tenant_id')::UUID);
```

### 15.2 Data Encryption

```sql
-- Encrypt sensitive columns at rest
CREATE EXTENSION pgcrypto;

-- Example: encrypt API keys
UPDATE data_sources 
SET config = jsonb_set(
    config,
    '{api_key}',
    to_jsonb(encode(encrypt_text(config->>'api_key', 'secret_key'), 'base64'))
)
WHERE config ? 'api_key';
```

---

## 16. Backup & Recovery

### 16.1 Backup Strategy

```bash
# Daily full backup
pg_dump -Fc competitor_intel > backup_$(date +%Y%m%d).dump

# Point-in-time recovery with WAL archiving
archive_mode = on
archive_command = 'cp %p /backup/wal/%f'
```

### 16.2 Recovery Procedures

```bash
# Restore from backup
pg_restore -d competitor_intel backup_20260619.dump

# Point-in-time recovery
recovery_target_time = '2026-06-19 10:00:00'
```

---

## Appendix A: Table Summary

| Table | Purpose | Partitioned | Estimated Rows (Year 1) |
|-------|---------|-------------|------------------------|
| tenants | Multi-tenant isolation | No | 100 |
| users | User accounts | No | 1,000 |
| teams | Team organization | No | 500 |
| competitors | Tracked competitors | No | 50,000 |
| data_sources | Scraping sources | No | 5,000 |
| scrape_jobs | Scrape job tracking | No | 1,000,000 |
| scrape_results | Raw scraped data | Yes (monthly) | 10,000,000 |
| competitor_data | Structured data | No | 2,000,000 |
| competitor_features | Feature tracking | No | 500,000 |
| reports | Generated reports | No | 100,000 |
| report_sections | Report components | No | 500,000 |
| competitor_embeddings | Vector embeddings | No | 200,000 |
| report_embeddings | Report vectors | No | 500,000 |
| alerts | Alert configurations | No | 10,000 |
| alert_history | Alert triggers | Yes (monthly) | 1,000,000 |
| metrics | Metric definitions | No | 1,000 |
| metric_time_series | Time series data | Yes (daily) | 50,000,000 |
| usage_tracking | API usage logs | Yes (monthly) | 10,000,000 |

---

## Appendix B: ER Diagram (Simplified)

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   tenants   │────<│    users    │────<│    teams    │
└─────────────┘     └─────────────┘     └─────────────┘
       │                   │                   │
       │                   │                   │
       ▼                   ▼                   ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ competitors │────<│   reports   │────<│    alerts   │
└─────────────┘     └─────────────┘     └─────────────┘
       │                   │
       │                   │
       ▼                   ▼
┌─────────────┐     ┌─────────────┐
│competitor_  │     │  report_    │
│ embeddings  │     │ embeddings  │
└─────────────┘     └─────────────┘
```

---

**Document Owner:** Backend Engineer  
**Last Updated:** 2026-06-19  
**Next Review:** Upon implementation kickoff
