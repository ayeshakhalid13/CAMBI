# Pricing Analysis Agent MVP — AIH-37

**Issue:** [AIH-37](/AIH/issues/AIH-37)
**Agent:** AI Architect
**Date:** 2026-06-20
**Status:** MVP Complete

---

## Summary

Built a working Pricing Analysis Agent MVP that ingests competitor pricing data and outputs structured insights, positioning analysis, gap detection, and recommendations.

## Files Delivered

| File | Purpose |
|------|---------|
| `competitor-intel/app/agents/schemas.py` | Pydantic models: `CompetitorPricing`, `PricingTier`, `PricingAnalysisInput`, `PricingAnalysisOutput`, `PricingInsight` |
| `competitor-intel/app/agents/pricing_agent.py` | Core analysis engine — 4 analysis modules + positioning map + confidence scoring |
| `competitor-intel/app/agents/test_pricing_agent.py` | 10 test cases covering all analysis paths, edge cases, serialization |

## Architecture

Follows COMPETITOR_INTEL_ARCHITECTURE.md §3.3 (AI Analysis Engine):

```
Input (CompetitorPricing[]) → PricingAnalysisAgent.analyze() → PricingAnalysisOutput
```

**Analysis Modules:**
1. **Tier Analysis** — benchmarks tier count, free/enterprise tier coverage
2. **Positioning Analysis** — price vs market avg/median, identifies above/below-market
3. **Gap Analysis** — feature coverage gaps, free tier gaps
4. **Recommendations** — payment model alignment, trial benchmarks

**Output includes:**
- Structured `PricingInsight` list with category, severity, data points
- Positioning map (price-feature matrix across all entities)
- Confidence score (0-1) based on data completeness
- Human-readable market summary
- Actionable recommended actions

## Data Flow

```
Scraped competitor data (raw_competitor_data)
    ↓ (normalization layer)
CompetitorPricing objects
    ↓
PricingAnalysisAgent.analyze()
    ↓
PricingAnalysisOutput
    ↓
Report Synthesizer → Quality Gate → Dashboard / API
```

## Design Decisions

1. **Pure Python, no LLM dependency** — deterministic analysis, fast, cheap. LLM-based enrichment can layer on top.
2. **Pydantic schemas** — validates all input, serializes cleanly for API/DB storage.
3. **Modular analysis** — `analysis_focus` parameter controls which modules run, enabling selective analysis.
4. **Confidence scoring** — scales with data completeness (more competitors + features = higher confidence).
5. **Compatible with error handling framework** — follows AIH-28 retry/alert patterns.

## Usage

```python
from app.agents.pricing_agent import run_pricing_analysis

result = run_pricing_analysis({
    "our_product_name": "MyProduct",
    "competitors": [
        {
            "competitor_name": "CompA",
            "has_free_tier": True,
            "payment_model": "subscription",
            "tiers": [
                {"name": "Free", "price_monthly": 0, "features": ["Basic"]},
                {"name": "Pro", "price_monthly": 49, "features": ["Advanced", "API"]},
            ]
        }
    ]
})
```

## What's Next

- **Wire into FastAPI** — expose as `/api/v1/analysis/pricing` endpoint
- **Connect to scraper output** — pipe `raw_competitor_data` → `CompetitorPricing` normalization
- **Add LLM layer** — qualitative analysis on top of deterministic insights
- **Schedule daily runs** — Celery task for automated competitive pricing monitoring
- **Dashboard integration** — pricing positioning chart in the React SPA
