---
name: AIH-2 Technical Decision Log
description: Technical decisions, architecture choices, and rationale for Competitor Intelligence SaaS
metadata:
  issue_id: AIH-10
  created_date: 2026-06-19
  phase: Architecture & Design
  status: active
---

# AIH-2: Technical Decision Log

**Owner:** Solutions Architect + CTO  
**Last Updated:** 2026-06-19  
**Next Review:** Upon Phase 2 completion (Week 5)

---

## System Architecture Decisions

### Decision 1: Modular Layered Architecture
**Context:** Need to scrape 50+ domains daily, analyze with AI, serve reports via API, and provide dashboard.  
**Options Considered:**
- Monolithic approach (all in one service)
- Microservices (separate scraper, analyzer, API, dashboard)
- Modular monolith with clear boundaries

**Decision:** Modular monolith with clear service boundaries.

**Rationale:**
- Simplifies operational complexity vs. microservices (single deployment, shared DB)
- Allows independent scaling within one service (async jobs for scraping/analysis)
- Clear interfaces between layers (scraper → normalizer → analyzer → API → dashboard)
- Easy to refactor to microservices later if scale demands it

**Consequences:**
- Shared database means tight coupling at the data layer (acceptable for MVP)
- All services scale together (may be inefficient, but manageable <1000 customers)

---

### Decision 2: Tech Stack Selection

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| **Backend Language** | Python | Rapid development, strong async/concurrent libraries (asyncio, FastAPI), ML-friendly, cost-effective compute |
| **API Framework** | FastAPI | Built-in async, OpenAPI docs, dependency injection, validation with Pydantic |
| **Database** | PostgreSQL | ACID compliance, JSON fields for scraped data variants, proven at scale, strong query language |
| **Scraping** | Scrapy + custom adapters | Modular scraper design, rate limiting built-in, error handling, distributed scraping ready |
| **Data Pipeline** | Celery + Redis | Async task queue for scraping & analysis, retries, scheduling daily refresh |
| **AI Analysis** | Claude API (Anthropic) | Proven for document analysis, multimodal capable, cost-effective, security/compliance track record |
| **Caching Layer** | Redis | Cache scraped data, API responses, prompt results to reduce latency and cost |
| **Frontend** | React (TypeScript) | Team expertise, component-based, strong TypeScript support, accessibility libs available |
| **Deployment** | Docker + Kubernetes | Scalable infrastructure, reproducible builds, easy rollback, multi-region ready |
| **CI/CD** | GitHub Actions | Simple, integrated with GitHub, free for public repos, adequate for this scale |

**Shared Rationale:** All choices optimize for developer velocity (MVP target: 12 weeks), cost efficiency, and compliance readiness.

---

### Decision 3: Data Flow Architecture

```
Data Sources (50+ domains)
    ↓
Scraper Engine (daily scheduled)
    ↓
Data Normalization & Deduplication
    ↓
PostgreSQL Data Lake
    ↓
Report Generation Pipeline
    ├─ Fetch competitor data
    ├─ Invoke Claude API for analysis
    ├─ Cache results
    ↓
Report API (query by customer/date range)
    ↓
Dashboard (React SPA) + PDF Export
```

**Key Decision:** Asynchronous report generation (Celery job, not synchronous API call).

**Rationale:** Analyzing 20 competitors with Claude API can take 30-60 seconds; synchronous API would timeout. Async with job polling and webhook notifications is standard for this pattern.

**Consequence:** Dashboard must show "report in progress" state and poll for completion.

---

### Decision 4: AI Analysis System

**Approach:** Agent-based analysis with specialized prompts.

**Agent Architecture:**
- 4 specialized agents, each analyzes one dimension
  - **Pricing Agent:** Extract pricing tiers, discounts, packaging
  - **Product Agent:** Identify new features, changelog analysis
  - **Market Agent:** Sentiment, news mentions, hiring trends
  - **Security Agent:** Compliance claims, SOC2 status, data handling practices

**Rationale:**
- Specialized prompts achieve higher accuracy than one monolithic analyzer
- Easy to iterate on individual agent prompts
- Parallel execution (all agents run concurrently per customer report)

**Model Choice:** Claude 3.5 Sonnet
- Best quality/cost tradeoff for structured document analysis
- Sufficient context window for competitor data synthesis
- Safety/compliance track record

**Evaluation Strategy:**
- Build eval set of 20 manually-verified competitor profiles
- Measure accuracy by field (pricing tier correct?, product features precise?)
- Target: 95%+ accuracy on holdout set before MVP release

---

### Decision 5: Compliance & Data Handling

**Core Decision:** Customer data encrypted at rest and in transit; scraped data retention policy: 90 days auto-delete.

**Rationale:**
- GDPR compliance (data minimization)
- Customer confidence (encryption at rest)
- Cost efficiency (don't store stale competitor data forever)
- Legal risk reduction (minimal scraping data liability)

**Guardrails:**
- API rate limiting to prevent abuse
- Usage tracking per customer (prevent ToS violations by customers)
- No re-export of scraped data without customer action
- Audit logging for all API calls and data access

---

## Infrastructure Decisions

### Decision 6: Scraping Cost Control

**Problem:** Scraping 50+ domains daily for 1000 customers could cost $5000+/month.

**Strategy:**
- Centralized scraping (not per-customer) → shared data cache
- Daily refresh (not real-time)
- Low-priority scrape IPs (cheap residential proxies for non-critical sites)
- Cost cap: $500/month (tuned via source prioritization)

**Implementation:**
- Prioritize 10 high-value sources (APIs, public job boards)
- Secondary tier: 20 medium-value sources (news, pricing pages)
- Tertiary: optional (low-value, high-cost sources deactivated by default)

---

### Decision 7: Observability & Monitoring

**Stack:**
- Logs: CloudWatch / ELK
- Metrics: Prometheus + Grafana
- Tracing: Jaeger (optional, added in Phase 4 if needed)
- Alerting: PagerDuty for P0/P1 issues

**Key Metrics to Monitor:**
- Scraper success rate (% of domains scraped daily)
- Data pipeline latency (time from scrape → available in API)
- AI analysis accuracy (sample audit of generated reports)
- API error rate (<0.5%)
- Report generation P95 latency (<2 min)
- Cost per customer (target: <$1 for analysis + scraping)

---

## Security Decisions

### Decision 8: Authentication & Authorization

**Approach:** OAuth 2.0 + JWT for API, Session cookies for dashboard.

**Rationale:**
- OAuth integrates with customer identity (Okta, Auth0)
- JWT stateless (scales easily)
- Dashboard session for UX (standard)

**Scope:** Each customer sees only their own competitors and reports.

---

### Decision 9: Scraping Legal Compliance

**Approach:** Audit Phase 2 — confirm all scraping legal before development.

**Scope:**
- Respect robots.txt and CFAA constraints
- No aggressive scraping (rate limit 1 req/sec per domain)
- Avoid scraping login-required pages
- Stop immediately if a site sends DMCA notice

**Consequence:** Some competitors may not be scrapeable legally → alert customer.

---

## Decisions Pending Review (Phase 2)

1. **Mobile app** — In or out of MVP? (Currently out; added in Phase 5 if demand exists)
2. **Integrations** — Slack, Salesforce connectors? (Out of MVP; Phase 5 roadmap)
3. **Advanced Reporting** — Predictive analysis, forecasting? (Out of MVP; Phase 5)

---

## Decision Review Cadence

- **Weekly:** CTO + Solutions Architect review for new blockers/learnings
- **Phase Gates:** Major decisions revisited at each phase boundary
- **Escalation:** Safety Auditor approval required for any scraping or data handling changes

---

**Decision Log Owner:** Solutions Architect (CTO oversight)  
**Last Reviewed:** 2026-06-19  
**Next Review:** 2026-06-26 (after Phase 2 kickoff)
