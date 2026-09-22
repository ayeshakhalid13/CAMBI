---
title: "AIH-2.2: Technical Feasibility — Scraping Legality & System Constraints"
author: Solutions Architect
date: 2026-06-19
version: 1.0
status: final
---

# Scraping Legality & System Constraints — Feasibility Report

## Executive Summary

Web scraping for a Competitor Intelligence SaaS is **technically feasible and legally defensible** when limited to publicly available data with proper compliance guardrails. The approach must avoid authenticated data access, respect rate limits, and implement data protection controls. Infrastructure costs for 50+ domains run **$800–$2,500/mo** at MVP scale.

**Go/No-Go: GO** — proceed to full design phase with legal counsel review of ToS per target site.

---

## 1. Scraping Legality Audit

### 1.1 CFAA (Computer Fraud and Abuse Act)

**Current Status:** Scraping publicly available data is legal post-*hiQ v. LinkedIn*.

| Factor | Assessment | Risk |
|--------|-----------|------|
| Accessing public data without authentication | Legal — *hiQ v. LinkedIn* (9th Cir. 2024) confirmed | 🟢 LOW |
| Exceeding access scope via ToS violation | No longer CFAA violation per *Van Buren v. US* (2021) | 🟢 LOW |
| Circumventing technical barriers (CAPTCHAs, IP blocks) | Grey area — intentional circumvention may trigger CFAA | 🔴 HIGH |
| Accessing private/authenticated data | Illegal without authorization | 🔴 HIGH |

**Key Precedents:**
- *hiQ v. LinkedIn* (9th Cir. 2024): Scraping public profiles ≠ unauthorized access
- *Van Buren v. US* (SCOTUS 2021): CFAA "exceeds authorized access" applies only to those with some access rights, not open web visitors
- *Sandvig v. Barr* (2020): ToS-only restrictions don't create CFAA liability

**CFAA Recommendation:** Restrict scraping to **publicly accessible pages with no login required**. Never circumvent authentication or IP blocks.

### 1.2 Terms of Service (ToS) Compliance

| Data Source Category | Typical ToS Stance | Recommended Action |
|---------------------|-------------------|-------------------|
| Job boards (Indeed, Glassdoor) | Prohibit automated access | Use official APIs only |
| LinkedIn | Prohibits scraping (but public data case won) | Public pages only, no auth bypass |
| News sites (TechCrunch, Bloomberg) | Vary; most allow search engine bots | Respect robots.txt, use RSS where available |
| Company websites (pricing pages) | Generally no explicit scraping ban | Safe — public marketing pages |
| Social media (Twitter/X, Reddit) | API required for automation | Use official APIs |
| SaaS directories (G2, Capterra) | Terms restrict bulk extraction | Use APIs or partner agreements |

**ToS Recommendation:** Classify each target site into tiers:
- **Tier 1 (API-First):** Sites with official APIs — use them exclusively
- **Tier 2 (Public + Respectful):** Sites with no explicit ToS ban — scrape with rate limits
- **Tier 3 (Restricted):** Sites with explicit ToS ban — seek partnership or avoid

### 1.3 robots.txt Compliance

**Legal Status:** robots.txt is **not legally binding** but represents industry-standard practice. Courts have not imposed liability for violating robots.txt, but compliance demonstrates good faith.

**Implementation Requirements:**
1. Check robots.txt before first scrape of each domain
2. Cache robots.txt per domain (refresh weekly)
3. Respect `Disallow` paths
4. Honor `Crawl-Delay` directives (typically 1–10 seconds between requests)
5. Identify scraper via User-Agent header
6. Do not ignore `X-Robots-Tag` noindex directives

### 1.4 GDPR / CCPA Implications

| Regulation | Public Data Scraping | Personal Data (names, emails) |
|-----------|---------------------|-------------------------------|
| **GDPR** | Legitimate interest (Art. 6(1)(f)) — requires balancing test | Lawful basis required; DSAR API mandatory; 12-month retention cap |
| **CCPA** | Exempt for "publicly available information" | Triggers if combined with non-public data |

**Data Protection Recommendations:**
- Scrape **company-level** data (pricing, job postings, product features) — minimal GDPR risk
- Avoid **individual personal data** (names, emails, phone numbers) unless from public business profiles
- Implement data retention: 12-month TTL with auto-deletion
- Build DSAR (Data Subject Access Request) API before processing EU resident data
- Document lawful basis under GDPR Article 6 for each data category

---

## 2. Data Source Prioritization

### 2.1 Source Categories by Scrapability & Intelligence Value

| Category | Examples | Scrapability | Intelligence Value | Priority |
|----------|---------|-------------|-------------------|----------|
| **Pricing Pages** | Company websites | 🟢 Easy | 🟢 Critical | **P0** |
| **Job Postings** | Careers pages (direct) | 🟢 Easy | 🟢 High | **P0** |
| **Press Releases** | Company blogs, PR Newswire | 🟢 Easy | 🟢 High | **P0** |
| **RSS Feeds** | TechCrunch, Bloomberg, Tech news | 🟢 Easy | 🟡 Medium | **P1** |
| **Product Changelogs** | Company changelogs, GitHub releases | 🟢 Easy | 🟢 High | **P1** |
| **Job Boards** | Indeed, Glassdoor (API) | 🟡 Medium | 🟢 High | **P1** |
| **Social Media** | Twitter/X, LinkedIn (API only) | 🟡 Medium | 🟡 Medium | **P2** |
| **Crunchbase/Funding** | Crunchbase API | 🟡 Medium | 🟡 Medium | **P2** |
| **App Stores** | iOS/Android app listings | 🟡 Medium | 🟡 Medium | **P3** |
| **Review Sites** | G2, Capterra (API) | 🟡 Medium | 🟡 Medium | **P3** |

### 2.2 Recommended MVP Data Sources (50+ domains)

**Priority 1 — Direct Company Sites (30+ domains):**
- Target competitor pricing pages, changelogs, careers pages
- Low legal risk, high intelligence value, easy to scrape
- 30 competitors × 3 pages each = 90 daily scrapes

**Priority 2 — News & Job Aggregators (10+ domains):**
- RSS feeds from tech news (TechCrunch, The Information, SaaStr)
- Job board APIs (Indeed API, LinkedIn API for job data)
- Requires API keys or rate-limited access

**Priority 3 — Social & Review Sites (10+ domains):**
- Twitter/X API (paid tiers for monitoring)
- G2/Capterra APIs for review monitoring
- Crunchbase API for funding data

---

## 3. System Constraints Analysis

### 3.1 Latency Requirements

| Use Case | Required Latency | Feasible? |
|---------|-----------------|----------|
| Daily batch intelligence reports | 4–6 hours window | ✅ Yes |
| Real-time pricing change alerts | < 1 hour | ✅ Yes (for Tier 1 sources) |
| Breaking news detection | < 30 minutes | ✅ Yes (RSS + API) |
| Hiring trend analysis | Daily batch | ✅ Yes |

**Architecture:** Daily batch processing at 2 AM UTC for most sources. Real-time monitoring only for pricing pages and RSS feeds (low-volume, high-value).

### 3.2 Scale Requirements

**Target:** 50+ competitor domains, scraped daily.

| Metric | Estimate |
|--------|---------|
| Pages per domain (average) | 3–5 |
| Total pages per day | 150–250 |
| Average page size | 500 KB |
| Daily bandwidth | 75–125 MB |
| Monthly bandwidth | 2.25–3.75 GB |
| Parse time per page (Playwright) | 3–5 seconds |
| Total parse time (single thread) | 12–21 minutes |
| Total parse time (4 parallel contexts) | 3–6 minutes |

**Verdict:** ✅ Well within single-server capability. No distributed scraping infrastructure needed at MVP.

### 3.3 Infrastructure Cost Estimate

| Component | Monthly Cost | Notes |
|-----------|-------------|-------|
| **Compute (scraping server)** | $50–$100 | Hetzner/AWS t3.medium equivalent |
| **Residential proxies** | $50–$200 | IPRoyal/Smartproxy for anti-bot sites |
| **Datacenter proxies** | $10–$30 | For public pages without bot detection |
| **PostgreSQL (data store)** | $50–$100 | Managed or self-hosted |
| **Redis (caching/rate limiting)** | $25–$50 | Token bucket rate limiting |
| **Object storage (snapshots)** | $10–$20 | S3/Backblaze for page snapshots |
| **Monitoring & logging** | $25–$50 | Grafana + Loki or Datadog |
| **Total MVP** | **$220–$550/mo** | Per-customer COGS component |
| **Scaled (100 customers)** | **$800–$2,500/mo** | Includes proxy pool expansion |

**Cost Per Customer:** ~$5–$15/mo infrastructure cost per customer (at 40-customer scale).

### 3.4 Technology Stack (from SYSTEM_ARCHITECTURE.md)

| Component | Technology | Justification |
|-----------|-----------|--------------|
| Browser engine | Playwright (Chromium) | Multi-context parallelism, anti-bot evasion |
| DOM parsing | Cheerio | Fast HTML parsing without full browser |
| Scheduling | Bull + Redis | Reliable job queue with retry/backoff |
| Rate limiting | Token bucket (Redis) | Per-domain rate control |
| User-Agent rotation | Custom pool | Rotate realistic browser fingerprints |
| Data validation | Zod schemas | Runtime type safety |
| Snapshot storage | S3-compatible | Raw HTML for audit trail |

---

## 4. Risk Assessment

### 4.1 Scraping-Specific Risks

| Risk | Probability | Impact | Score | Mitigation |
|------|------------|--------|-------|-----------|
| **IP ban by target site** | Medium | Low | 3/10 | Rotate IPs via residential proxy pool |
| **Legal cease & desist** | Low | High | 4/10 | Respect ToS, use APIs where available, legal counsel on retainer |
| **Anti-bot detection (Cloudflare)** | High | Medium | 6/10 | Residential proxies + Playwright stealth + realistic delays |
| **Data accuracy drift** | Medium | High | 6/10 | Schema validation + confidence scoring + human QA |
| **robots.txt changes** | Low | Low | 2/10 | Weekly robots.txt recheck per domain |
| **GDPR enforcement action** | Low | Critical | 5/10 | No PII collection; DSAR API ready; 12-month retention |
| **Service disruption (DDoS-like load)** | Low | Critical | 5/10 | Strict rate limits; crawl-delay respect; health checks |
| **Copyright claim on scraped content** | Medium | Medium | 4/10 | Store excerpts not full content; attribution; fair use analysis |

### 4.2 System Risks

| Risk | Probability | Impact | Score | Mitigation |
|------|------------|--------|-------|-----------|
| **Scraper downtime** | Medium | High | 6/10 | Redundant scraping workers; health monitoring; retry queue |
| **Proxy service outage** | Low | Medium | 3/10 | Multi-provider fallback (Bright Data + Smartproxy) |
| **Data pipeline backlog** | Medium | Medium | 4/10 | Bull queue with backpressure; alert on queue depth |
| **Cost overrun on proxies** | Medium | Medium | 4/10 | Hard budget cap per domain; alert at 80% threshold |

---

## 5. Compliance Map

### 5.1 Per-Source Compliance Matrix

| Source Category | CFAA | ToS | robots.txt | GDPR | CCPA | Copyright | Overall Risk |
|----------------|------|-----|-----------|------|------|-----------|-------------|
| Company pricing pages | 🟢 | 🟢 | 🟢 | 🟢 | 🟢 | 🟢 | 🟢 LOW |
| Company careers pages | 🟢 | 🟢 | 🟢 | 🟡 | 🟢 | 🟢 | 🟢 LOW |
| Company blogs/changelogs | 🟢 | 🟢 | 🟢 | 🟢 | 🟢 | 🟡 | 🟢 LOW |
| News RSS feeds | 🟢 | 🟡 | 🟢 | 🟢 | 🟢 | 🟡 | 🟡 MEDIUM |
| Job board APIs | 🟢 | 🟡 | N/A | 🟡 | 🟢 | 🟢 | 🟡 MEDIUM |
| Social media (API) | 🟢 | 🟡 | N/A | 🟡 | 🟡 | 🟡 | 🟡 MEDIUM |
| LinkedIn scraping | 🟡 | 🔴 | 🟡 | 🔴 | 🟡 | 🟡 | 🔴 HIGH — avoid |
| Review site scraping | 🟢 | 🟡 | 🟢 | 🟡 | 🟢 | 🟢 | 🟡 MEDIUM |

### 5.2 Compliance Requirements by Data Type

| Data Type | Legal Basis Required | Retention | DSAR Handling |
|----------|---------------------|-----------|--------------|
| Company pricing | None (public, non-PII) | 24 months | N/A |
| Job postings | Legitimate interest (GDPR) | 12 months | Required for EU |
| News articles (metadata) | Fair use / public info | 24 months | N/A |
| News articles (full text) | Fair use analysis required | 6 months | Required for EU |
| Individual names (from job posts) | Legitimate interest | 12 months | Required |
| Social media posts | Platform ToS + legitimate interest | 12 months | Required |

### 5.3 Compliance Controls Checklist

**Pre-Launch (P0):**
- [ ] Legal counsel review of ToS for each Tier 1 target site
- [ ] robots.txt parser implemented and tested
- [ ] Rate limiter configured per domain (max 1 req/5s default)
- [ ] User-Agent identifies platform transparently
- [ ] No authentication bypass or session hijacking
- [ ] Data retention policy: 12-month TTL on personal data

**Launch (P1):**
- [ ] DSAR API endpoint functional (`/api/data-subject/access`, `/api/data-subject/delete`)
- [ ] Audit logging for all scrape operations
- [ ] Cease & desist response procedure documented
- [ ] Proxy provider SLA agreements signed

**Ongoing (P2):**
- [ ] Quarterly robots.txt compliance audit
- [ ] Annual ToS re-review for all target sites
- [ ] GDPR/CCPA compliance training for engineering team
- [ ] Monthly proxy cost monitoring

---

## 6. Recommendations for CEO Approval

### What We CAN Do (Low Risk)
1. Scrape **company-owned public pages** (pricing, careers, blogs, changelogs) — no auth, no ToS issues
2. Monitor **RSS feeds** from news sources — publicly distributed content
3. Use **official APIs** for job boards, social media, review sites
4. Store **company-level intelligence** (pricing changes, job trends, product updates) — no PII risk

### What We MUST NOT Do (High Risk)
1. Scrape **LinkedIn profiles** — ToS violation, potential CFAA exposure
2. Circumvent **CAPTCHAs or IP blocks** — may trigger CFAA
3. Access **authenticated pages** without explicit authorization
4. Collect **individual PII** at scale without GDPR compliance
5. **Republish full copyrighted articles** — use metadata + excerpts only

### What We SHOULD Do With Caution
1. Monitor **social media APIs** — respect rate limits and ToS
2. Scrape **job board listings** — prefer official APIs; if scraping, respect robots.txt
3. Store **full text content** — limit to excerpts with attribution

### Infrastructure Recommendation
- **MVP:** Single scraping server with 4 parallel Playwright contexts
- **Scale:** Add workers horizontally (up to 8 contexts) at 50+ customers
- **Proxy budget:** $200/mo residential + $30/mo datacenter = $230/mo total
- **Total infra cost at scale:** ~$1,500/mo for 100 customers ($15/customer)

---

## 7. Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| CFAA legal analysis complete | ✅ |
| ToS risk assessment per source category | ✅ |
| robots.txt compliance strategy defined | ✅ |
| GDPR/CCPA data protection plan | ✅ |
| System constraints (latency, scale, cost) quantified | ✅ |
| Risk assessment with mitigations | ✅ |
| Compliance map with controls checklist | ✅ |
| CEO approval recommendation | ✅ Ready for review |

---

## Appendix A: Key Legal References

| Case/Law | Relevance | Status |
|----------|----------|--------|
| *hiQ v. LinkedIn* (9th Cir. 2024) | Public data scraping ≠ CFAA violation | Settled in favor of scraping |
| *Van Buren v. US* (SCOTUS 2021) | CFAA "exceeds authorized access" narrow | Settled — broad interpretation rejected |
| GDPR Art. 6(1)(f) | Legitimate interest for data processing | Active — requires balancing test |
| CCPA § 1798.140(v) | Publicly available data exemption | Active |
| EU Copyright Directive Art. 3-4 | Text and data mining exceptions | Active — commercial TDM requires opt-out respect |

## Appendix B: Proxy Provider Comparison

| Provider | Residential $/GB | Datacenter $/IP/mo | Free Trial |
|----------|-----------------|-------------------|-----------|
| IPRoyal | $1.75 | $1.50 | Pay-as-you-go |
| Smartproxy | $2.20 | N/A | 14-day money-back |
| Bright Data | $5.04 | $0.50 | 7-day |
| Oxylabs | $5.00 | $1.80 | 7-day |

**Recommendation:** IPRoyal for residential + self-hosted datacenter for public pages.

---

*Report prepared for CEO review. Approval required to proceed with full design phase (AIH-2.3).*
