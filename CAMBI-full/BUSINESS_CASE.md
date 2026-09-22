---
name: Competitor Intelligence SaaS — Business Case
status: draft
created: 2026-06-19
version: 1.0
---

# Competitor Intelligence SaaS — Business Case

## Executive Summary

**Product:** An AI-powered SaaS platform that automatically monitors and analyzes competitor activity (pricing, products, hiring, news) and delivers actionable intelligence via dashboard and API.

**Target Market:** Mid-market SaaS companies (50–500 employees) in fast-moving verticals (fintech, logistics, martech, HR tech).

**Opportunity Size:** $180M SAM (serviceable addressable market) globally, $45M SOM (serviceable obtainable market) in US initially.

**Business Model:** Subscription SaaS with monthly recurring revenue (MRR), tiered pricing by competitor coverage and analysis depth.

**Unit Economics:** $180 COGS/customer/month → $800–$2,500 MRR by tier → 62–70% gross margin.

**Go-to-Market:** Sales-led (annual contracts, $10k–$30k ACV) targeting competitive product managers and strategy teams.

**Financial Projection (Year 1):** $500k MRR, 40 customers, $180k net retention (upsell/expansion).

---

## Market Opportunity

### Competitive Landscape

**Current state:** Market dominated by manual research + fragmented tools:
- Crunchbase: IPO/funding data only, not real-time
- Similarweb: traffic analysis, not pricing or product changes
- LinkedIn: hiring signals, not strategic analysis
- Internal tools: most competitors built ad-hoc scrapers, high maintenance cost

**Gap:** No single platform combines real-time competitor monitoring (pricing, products, hiring, news) with AI-driven analysis and board-ready reporting.

### Target Customer Profile

**Primary:** Product managers, strategy leads, competitive intelligence teams at mid-market SaaS.

**Key pain points:**
1. Spending 8–10 hours/week manually tracking competitor pricing, features, hiring
2. Missing strategic moves until weeks after competitors ship them
3. Struggling to justify pricing/feature decisions without hard competitive data
4. Manual reports take 2–3 days to assemble; stale by the time board sees them

**Budget:** Typical competitive intelligence spend: $20k–$50k/year (outsourced research or tools).

### Market Sizing

**TAM (Total Addressable Market):** 15,000 SaaS companies globally with $10m+ ARR → $300M/year spent on competitive intelligence.

**SAM (Serviceable Addressable Market):** 3,000 mid-market SaaS in US/EU with $10m–$100m ARR and in-house strategy teams → $180M addressable.

**SOM (Serviceable Obtainable Market):** Capture 5% of SAM in year 3 → $9M ARR.

---

## Product Positioning

### Core Value Proposition

**"Your competitors ship every day. Your competitive intel doesn't need to."**

Real-time competitor monitoring → AI analysis → board-ready insights, delivered weekly or on-demand.

### Key Features (MVP)

1. **Competitor monitoring:** Automated tracking of 20–50 competitors per customer
   - Pricing changes (web scraping + API monitoring)
   - Product launches (Changelog + API comparison)
   - Hiring trends (LinkedIn, job boards)
   - News & funding (news aggregation + LLM extraction)

2. **AI analysis:** Weekly report with:
   - Pricing trend analysis ("Your main competitor cut enterprise tier 15%")
   - Product roadmap inference ("Hiring signals suggest Q3 mobile launch")
   - Threat scoring ("Competitive risk: HIGH")

3. **Dashboard:** View competitors, historical trends, custom reports

4. **Integrations:** Slack (weekly summary), email digests, API for custom workflows

5. **Compliance:** GDPR/CCPA-compliant, legal ToS review included

---

## Pricing Model

### Tier Structure

| Feature | Starter | Professional | Enterprise |
|---------|---------|--------------|-----------|
| **Competitors tracked** | Up to 10 | Up to 50 | Unlimited |
| **Data sources** | Pricing, jobs | Pricing, jobs, news, product | Custom sources + custom analysis |
| **Report frequency** | Weekly | Daily + on-demand | Real-time + custom cadence |
| **AI analysis depth** | Basic (pricing trends) | Advanced (threats, roadmap inference) | Bespoke models + scenario analysis |
| **Team seats** | 3 | 10 | Unlimited |
| **API access** | 100 req/mo | 10k req/mo | Unlimited |
| **SLA** | 99.5% | 99.9% | 99.95% + priority support |
| **Support** | Email | Email + Slack | Dedicated CSM + Slack |
| **Price** | **$800/mo** | **$2,500/mo** | **$10,000+/mo** |
| **Annual commitment** | Month-to-month | 12 months (20% discount) | 12+ months (custom discount) |

### Pricing Rationale

- **Starter ($800/mo):** Captures solo PM or small strategy team with basic competitive tracking
- **Professional ($2,500/mo):** Targets mid-market product/strategy team with daily reporting + advanced analysis
- **Enterprise ($10k+/mo):** Custom data sources, dedicated support, multi-team rollout

**Price positioning:** 50–60% below outsourced competitive intelligence agencies ($15k–$20k/mo), 2–3x Similarweb ($300–$400/mo) due to depth + automation.

---

## Unit Economics

### Cost Structure (per customer per month)

| Cost Item | Amount |
|-----------|--------|
| **Infrastructure (compute, storage)** | $40 |
| **API costs (job boards, news, LinkedIn)** | $30 |
| **Claude API calls (analysis)** | $60 |
| **Payment processing (3.5%)** | $35 |
| **Customer support (L1/L2, ticketing)** | $15 |
| ****Total COGS** | **$180** |

### Gross Margin by Tier

| Tier | MRR | COGS | Gross Margin | Margin % |
|------|-----|------|--------------|----------|
| Starter | $800 | $180 | $620 | 77.5% |
| Professional | $2,500 | $200 | $2,300 | 92% |
| Enterprise | $10,000 | $250 | $9,750 | 97.5% |

**Blended gross margin (Year 1 mix: 50% Starter, 35% Pro, 15% Enterprise):** 70%.

### Unit Economics Summary

- **CAC (Customer Acquisition Cost):** $5,000 (sales + marketing + onboarding)
- **LTV (Lifetime Value):** $144,000 (30-month average customer life, $2,000 blended MRR)
- **LTV:CAC Ratio:** 29:1 (very healthy; >3:1 is breakeven)
- **Payback Period:** 2.5 months

---

## Go-to-Market Strategy

### Sales Motion

**Sales-led approach** (not self-serve):
- Target: Director of Product, VP of Strategy at mid-market SaaS
- Outreach: LinkedIn, industry events, warm intros from angels
- Sales cycle: 60–90 days, contract negotiations on annual commitment
- Typical deal size: $15k–$30k ACV (annual)

### Launch Phases

**Phase 0 (Week 1):** Soft launch with 3 design partners (hand-picked, engaged during build)
- Goal: Validate product-market fit, gather feedback, get testimonials
- No outbound sales yet; focus on learning

**Phase 1 (Week 4–6):** Beta with 10 paying customers
- Goal: $40k MRR, refine pricing/positioning based on early feedback
- Outbound sales to warm leads and PLG signups

**Phase 2 (Month 3–4):** General availability (public landing page, sales outreach)
- Goal: Scale to 50+ customers, establish brand, hire first sales hire

### Marketing & Positioning

- **Brand:** "Competitive Intel, Automated"
- **Channels:** 
  - Product Hunt launch (early adoption, influencer reach)
  - LinkedIn thought leadership (weekly competitive insights newsletter)
  - SaaS event sponsorships (GrowthHackers, SaaStr, ProductSchool)
  - Case studies from design partners + beta customers
  - Content: "How to price against 5 competitors in 5 minutes" guides

### Key Partnerships

- **Integration partners:** Slack, Zapier, Mixpanel (to surface competitor data where customers work)
- **Distribution partners:** Sales consulting firms, growth agencies (they resell to their clients)
- **Content partners:** SaaS newsletters (Morning Brew, Lenny's, Product Hunt)

---

## Financial Projections (Year 1)

### Revenue Forecast

| Month | Customers | MRR | ARR | COGS/mo | Gross Profit |
|-------|-----------|-----|-----|---------|--------------|
| M1 (Jun) | 3 | $5k | $60k | $540 | $4.5k |
| M3 (Aug) | 10 | $18k | $216k | $1.8k | $16.2k |
| M6 (Nov) | 22 | $55k | $660k | $4.4k | $50.6k |
| M9 (Feb) | 35 | $90k | $1.08M | $7k | $83k |
| M12 (Jun) | 50 | $500k | $6M | $9k | $490k |

**Year 1 revenue:** $6M ARR (from $500k MRR at end of year).

### Profitability Path

- **Year 1 break-even:** Month 18 (at 75 customers, $150k MRR)
- **Year 2 target:** $20M ARR, 200+ customers, 65% gross margin, 20% net margin

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|-----------|
| **Scraping legality** | Medium | High | CFAA audit in Phase 2; prioritize APIs + ToS-compliant sources |
| **AI accuracy** | Medium | Medium | Evals framework + human review layer for critical reports |
| **Market adoption** | Low | High | Design partner validation early; pricing flexibility for early customers |
| **Churn** | Medium | Medium | Built-in NPS tracking; dedicated CSM for top-tier customers |
| **Data quality** | Medium | Medium | Invest in data validation; transparent accuracy guarantees |

---

## Recommendation

**Proceed to Phase 2** with focus on:
1. ✅ Lock pricing model ($800/$2.5k/$10k tiers)
2. ✅ Finalize GTM messaging ("Real-time competitive insights")
3. ✅ Secure design partner commitments (3–5 customers for July launch)
4. ⏳ Complete technical feasibility audit (parallel workstream)

**Next milestone:** Phase 1 complete → Phase 2 architecture design → Phase 3 development start (Week 5).

---

**Prepared by:** Sales Strategist  
**CFO Review Required:** Yes (unit economics sign-off, pricing approval)  
**Status:** Draft — awaiting CFO review and CEO sign-off
