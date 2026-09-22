# TECH_STACK_DECISIONS.md — Competitor Intelligence SaaS Platform

> **Issue:** [AIH-15](/AIH/issues/AIH-15) | **Date:** 2026-06-19 | **Status:** Final
> **Inherits:** [AIH-4](/AIH/issues/AIH-4) (Business Strategy) · [AIH-10](/AIH/issues/AIH-10) (Engineering Plan)

---

## 1. Executive Summary

Finalized technology stack for the Competitor Intelligence SaaS platform. All decisions optimized for:
- **Speed to market** — 12-week MVP timeline per [AIH-10](/AIH/issues/AIH-10) roadmap
- **Unit economics** — 70% gross margin target per [AIH-4](/AIH/issues/AIH-4) pricing model
- **AI-native architecture** — LangChain + OpenAI for automated competitor analysis
- **Scalability** — Start small, scale to $6M ARR (Year 1 target)

---

## 2. Stack Decisions

### 2.1 Backend Framework: **Python (FastAPI)**

| Factor | Decision |
|--------|----------|
| **Choice** | Python 3.12+ with FastAPI |
| **Rationale** | Native LangChain/OpenAI integration, async performance, auto-generated OpenAPI docs. Python dominates AI/ML ecosystem — no interop overhead. |
| **Alternatives rejected** | Node.js (weaker ML ecosystem), Go (poor AI library support, slower iteration) |
| **Key packages** | FastAPI, Uvicorn, Pydantic, LangChain, SQLAlchemy, Alembic |
| **Cost impact** | Zero licensing. Python dev talent abundant at competitive rates. |

### 2.2 Frontend Framework: **Next.js 14 (React)**

| Factor | Decision |
|--------|----------|
| **Choice** | Next.js 14 with App Router, React 18, TypeScript |
| **Rationale** | SSR/SSG for SEO (competitor pages), built-in API routes, Vercel deployment, rich dashboard ecosystem (Recharts, TanStack Table). |
| **Alternatives rejected** | Vue/Nuxt (smaller ecosystem for B2B SaaS dashboards), plain React (SSR overhead) |
| **Key packages** | Next.js 14, React Query, Tailwind CSS, shadcn/ui, Recharts, TanStack Table |
| **Cost impact** | Free. Vercel hobby tier for dev, Pro ($20/mo) for staging. |

### 2.3 Primary Database: **PostgreSQL 16**

| Factor | Decision |
|--------|----------|
| **Choice** | PostgreSQL 16 on AWS RDS |
| **Rationale** | ACID compliance, JSONB for flexible competitor data schemas, mature ecosystem, excellent pgvector extension for embeddings. |
| **Alternatives rejected** | MySQL (weaker JSON support), MongoDB (ACID concerns for billing/financials) |
| **Key packages** | SQLAlchemy, Alembic (migrations), asyncpg (connection pooling) |
| **Cost impact** | AWS RDS db.t4g.medium: ~$50/mo dev, ~$200/mo prod |

### 2.4 Cache & Queue: **Redis 7**

| Factor | Decision |
|--------|----------|
| **Choice** | Redis 7 on AWS ElastiCache |
| **Rationale** | Session management, API rate limiting, job queues (Celery), real-time competitor data caching, pub/sub for live alerts. |
| **Alternatives rejected** | Memcached (no persistence/queues), RabbitMQ (operational overhead) |
| **Key packages** | Redis (aioredis), Celery + Redis broker |
| **Cost impact** | AWS ElastiCache cache.t4g.micro: ~$15/mo dev, ~$75/mo prod |

### 2.5 Search & Analytics: **Elasticsearch 8**

| Factor | Decision |
|--------|----------|
| **Choice** | Elasticsearch 8 on AWS OpenSearch |
| **Rationale** | Full-text search across competitor content, analytics dashboards, log aggregation. Critical for the "search competitors" core feature. |
| **Alternatives rejected** | Algolia (cost at scale), Meilisearch (less mature for analytics) |
| **Key packages** | elasticsearch-py, opensearch-py |
| **Cost impact** | AWS OpenSearch t3.small: ~$30/mo dev, ~$150/mo prod |

### 2.6 Vector Database: **pgvector (PostgreSQL extension)**

| Factor | Decision |
|--------|----------|
| **Choice** | pgvector extension on existing PostgreSQL |
| **Rationale** | Avoids additional infrastructure. Embeddings stored alongside relational data. Sufficient for <1M vectors. Scale to dedicated Pinecone/Qdrant later if needed. |
| **Alternatives rejected** | Pinecone (cost, vendor lock-in), Weaviate (operational overhead for MVP) |
| **Key packages** | pgvector, SQLAlchemy vector types |
| **Cost impact** | $0 incremental (extends existing PostgreSQL) |

### 2.7 AI/ML Pipeline: **LangChain + OpenAI GPT-4o**

| Factor | Decision |
|--------|----------|
| **Choice** | LangChain 0.2 orchestration, OpenAI GPT-4o for analysis, text-embedding-3-small for embeddings |
| **Rationale** | LangChain provides agent framework, RAG pipelines, tool integration. GPT-4o balances quality and cost for competitor analysis. |
| **Alternatives rejected** | Anthropic Claude (higher per-token cost at scale), self-hosted LLMs (operational complexity for MVP) |
| **Cost model** | GPT-4o: ~$5/1M input, ~$15/1M output tokens. Embeddings: ~$0.02/1M tokens. Budget: $2,000/mo at MVP scale (10K reports/mo). |
| **Scaling plan** | Add GPT-4o-mini for bulk/high-volume tasks. Consider fine-tuned models at 100K+ reports/mo. |

### 2.8 Scraping & Data Collection

| Factor | Decision |
|--------|----------|
| **Choice** | Playwright (headless browser) + httpx (async HTTP) + Selectolax (fast HTML parsing) |
| **Rationale** | Playwright handles JS-rendered pages. httpx for API scraping. Selectolax for 10x faster HTML parsing vs BeautifulSoup. |
| **Alternatives rejected** | Scrapy (overhead for targeted scraping), Puppeteer (Python ecosystem mismatch) |
| **Key packages** | playwright, httpx, selectolax, cssselect |
| **Cost impact** | $0. Scraping infrastructure on existing compute. |

### 2.9 Infrastructure & Hosting: **AWS (ECS Fargate)**

| Factor | Decision |
|--------|----------|
| **Choice** | AWS with ECS Fargate (serverless containers), S3, CloudFront |
| **Rationale** | No server management. Auto-scaling. Pay-per-use fits variable scraping workloads. S3 for report storage, CloudFront for global delivery. |
| **Alternatives rejected** | GCP (less mature ECS-equivalent), Kubernetes (operational overhead for MVP), Vercel-only (limited backend support) |
| **Key services** | ECS Fargate, RDS, ElastiCache, OpenSearch, S3, CloudFront, Secrets Manager, CloudWatch |
| **Cost model** | See §3 below |

### 2.10 CI/CD & DevOps

| Factor | Decision |
|--------|----------|
| **Choice** | GitHub Actions + Terraform + Docker |
| **Rationale** | GitHub Actions for CI/CD (already in use). Terraform for infrastructure-as-code. Docker for consistent dev/prod parity. |
| **Key packages** | Docker, docker-compose (local dev), Terraform, GitHub Actions |
| **Cost impact** | $0 (GitHub free tier for private repos, Terraform OSS) |

### 2.11 Third-Party Integrations

| Service | Choice | Cost/mo |
|---------|--------|---------|
| **Email** | AWS SES | ~$1 (10K emails) |
| **Payments** | Stripe | 2.9% + $0.30/txn |
| **Authentication** | Auth0 | $0 (free tier, 7K MAU) |
| **Error tracking** | Sentry | $0 (free tier, 5K events) |
| **Analytics** | PostHog | $0 (self-hosted or free cloud tier) |
| **Monitoring** | AWS CloudWatch + Grafana | ~$10/mo |

---

## 3. Monthly Cost Estimates

### Development Phase (Months 1–3)

| Component | Monthly Cost |
|-----------|-------------|
| AWS ECS Fargate (2 services) | $50 |
| RDS PostgreSQL (db.t4g.medium) | $50 |
| ElastiCache Redis | $15 |
| OpenSearch (t3.small) | $30 |
| S3 + CloudFront | $10 |
| OpenAI API (dev/testing) | $200 |
| Auth0 (free tier) | $0 |
| Sentry (free tier) | $0 |
| GitHub Actions | $0 |
| Domain + SSL | $15 |
| **Total Dev** | **~$370/mo** |

### MVP Launch (Months 4–6, 100 customers)

| Component | Monthly Cost |
|-----------|-------------|
| AWS ECS Fargate (scaled) | $200 |
| RDS PostgreSQL (Multi-AZ) | $200 |
| ElastiCache Redis | $75 |
| OpenSearch (m5.large) | $150 |
| S3 + CloudFront | $30 |
| OpenAI API (production) | $800 |
| Stripe fees (~$50K rev) | $1,700 |
| Auth0 (free tier) | $0 |
| Sentry (team tier) | $26 |
| Monitoring + logging | $50 |
| **Total MVP** | **~$3,230/mo** |

### Scale Phase (Months 7–12, 500+ customers)

| Component | Monthly Cost |
|-----------|-------------|
| AWS (auto-scaled) | $1,500 |
| RDS (read replicas) | $500 |
| ElastiCache (cluster) | $200 |
| OpenSearch (3-node) | $450 |
| S3 + CloudFront | $100 |
| OpenAI API (optimized) | $3,000 |
| Stripe fees (~$200K rev) | $6,800 |
| Supporting services | $200 |
| **Total Scale** | **~$12,750/mo** |

**Gross margin check:** At $200K/mo revenue (500 customers × $400 avg), COGS = $12,750 → **gross margin = 93.6%** ✅ (target: 70%)

---

## 4. Migration & Upgrade Paths

### Database
- **Current:** PostgreSQL 16 on RDS
- **Upgrade path:** Zero-downtime minor version upgrades via RDS. Major versions: blue/green deployment.
- **Scale path:** Vertical → read replicas → Aurora PostgreSQL (if >10TB or >50K QPS)
- **pgvector:** Upgrade extension in-place. If >1M vectors, migrate embeddings to dedicated Qdrant/Pinecone cluster.

### AI/ML Pipeline
- **Current:** OpenAI GPT-4o via LangChain
- **Upgrade path:** Add GPT-4o-mini for bulk tasks (70% cost reduction). At scale, fine-tune domain-specific models.
- **Fallback:** LangChain abstracts LLM provider — switch to Anthropic Claude or open-source models with minimal code changes.

### Infrastructure
- **Current:** ECS Fargate
- **Upgrade path:** Fargate auto-scales. At >$5K/mo compute, evaluate ECS on EC2 (spot instances for 60% savings).
- **Kubernetes:** Reserved for post-$10M ARR if multi-cloud or custom orchestration needed.

### Search
- **Current:** Elasticsearch/OpenSearch single-node
- **Upgrade path:** Multi-node cluster → dedicated master nodes → managed service migration if needed.

---

## 5. Development Environment Setup

```bash
# Prerequisites
python --version  # 3.12+
node --version     # 20+
docker --version   # 24+

# Local setup
git clone <repo>
cp .env.example .env
docker-compose up -d          # PostgreSQL, Redis, Elasticsearch
pip install -r requirements.txt
playwright install            # Browser binaries
uvicorn app.main:app --reload # Backend
npm install && npm run dev    # Frontend
```

---

## 6. Decision Log

| # | Decision | Date | Rationale |
|---|----------|------|-----------|
| 1 | Python over Node.js | 2026-06-19 | Native AI/ML ecosystem, LangChain compatibility |
| 2 | FastAPI over Django | 2026-06-19 | Async performance, auto OpenAPI docs, lighter footprint |
| 3 | Next.js over Vue | 2026-06-19 | SSR for SEO, React ecosystem depth, Vercel deployment |
| 4 | PostgreSQL as primary | 2026-06-19 | ACID, JSONB flexibility, pgvector for embeddings |
| 5 | pgvector over dedicated VDB | 2026-06-19 | Zero additional infra, sufficient for MVP scale |
| 6 | ECS Fargate over K8s | 2026-06-19 | No cluster management, faster time-to-market |
| 7 | OpenAI over Claude | 2026-06-19 | Cost efficiency at scale, broader model options |
| 8 | LangChain orchestration | 2026-06-19 | Agent framework, RAG pipelines, provider abstraction |
| 9 | AWS over GCP | 2026-06-19 | Mature ecosystem, better cost tooling, broader service catalog |
