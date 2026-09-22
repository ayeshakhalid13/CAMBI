"""
Pricing Analysis Agent — MVP implementation.

Analyzes competitor pricing data from the PricingScraper,
produces structured insights, and outputs actionable intelligence.

Input: PricingData (from scrapers.pricing)
Output: PricingInsight with structured analysis, threats, and recommendations.
"""

import json
import logging
import re
from typing import Any, Optional

from pydantic import BaseModel, Field

from .base import BaseAgent
from .claude_client import ClaudeClient
from .config import AgentConfig, ClaudeConfig
from .models import AgentInput, AgentOutput, AgentStatus, QualityGate
from .registry import AgentRegistry

logger = logging.getLogger(__name__)


# --- Structured output models ---

class TierAnalysis(BaseModel):
    """Analysis of a single pricing tier."""
    name: str
    price: Optional[float] = None
    currency: str = "USD"
    billing_period: str = "monthly"
    feature_count: int = 0
    positioning: str = ""  # e.g. "entry-level", "flagship", "enterprise"
    value_assessment: str = ""  # e.g. "aggressive", "premium", "market-rate"
    is_popular: bool = False


class PricingInsight(BaseModel):
    """Structured pricing intelligence output."""
    company: str
    url: str = ""
    tier_count: int = 0
    has_free_tier: bool = False
    enterprise_available: bool = False
    tiers: list[TierAnalysis] = Field(default_factory=list)
    price_range: str = ""  # e.g. "$0 - $99/mo"
    avg_monthly_price: Optional[float] = None
    positioning: str = ""  # "budget", "mid-market", "premium", "enterprise"
    pricing_strategy: str = ""  # "freemium", "usage-based", "flat-rate", "tiered"
    competitive_threats: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    confidence: float = 0.0  # 0-1, how confident in the analysis
    raw_analysis: str = ""  # free-form LLM analysis


# --- Agent implementation ---

@AgentRegistry.register("pricing_analyst")
class PricingAnalystAgent(BaseAgent):
    """
    Analyzes competitor pricing strategies.

    Accepts PricingData (from scraper) or raw pricing context.
    Produces PricingInsight with structured analysis.

    Usage:
        agent = PricingAnalystAgent(claude=client)
        input_data = AgentInput(
            target="Acme Corp",
            data={"pricing_data": pricing_data.model_dump()},
        )
        result = await agent.execute(input_data)
        insight = PricingInsight(**result.content["insight"])
    """

    name = "pricing_analyst"
    description = "Analyzes pricing tiers, discounts, packaging strategies, and competitive positioning"

    SYSTEM_PROMPT = """You are a pricing strategy analyst for a competitor intelligence platform.

Your job: analyze competitor pricing data and produce actionable intelligence.

INPUT: You will receive pricing data including tiers, prices, features, and metadata.

OUTPUT: Return a JSON object with exactly these fields:
{
  "positioning": "budget|mid-market|premium|enterprise",
  "pricing_strategy": "freemium|usage-based|flat-rate|tiered|hybrid",
  "tier_analyses": [
    {
      "name": "tier name",
      "positioning": "entry-level|mid|flagship|enterprise",
      "value_assessment": "aggressive|market-rate|premium",
      "key_differentiators": ["feature1", "feature2"]
    }
  ],
  "competitive_threats": ["threat 1", "threat 2"],
  "opportunities": ["opportunity 1", "opportunity 2"],
  "recommendations": ["recommendation 1", "recommendation 2"],
  "confidence": 0.85,
  "summary": "2-3 sentence summary of pricing posture"
}

RULES:
- Base analysis ONLY on the data provided. Do not hallucinate prices or features.
- If data is incomplete (raw text fallback), lower confidence accordingly.
- Identify the pricing model (freemium, usage-based, etc.) from tier structure.
- Focus on threats to our positioning and actionable recommendations.
- Keep summary under 100 words."""

    def build_system_prompt(self, input_data: AgentInput) -> str:
        return self.SYSTEM_PROMPT

    def build_user_prompt(self, input_data: AgentInput) -> str:
        """Format pricing data for the LLM."""
        parts = [f"## Target: {input_data.target}"]

        # Check for structured PricingData
        pricing_data = input_data.data.get("pricing_data")
        if pricing_data:
            parts.append(self._format_pricing_data(pricing_data))
        elif input_data.data:
            # Raw data fallback
            parts.append("## Pricing Data (raw)")
            for key, val in input_data.data.items():
                if key != "pricing_data":
                    parts.append(f"**{key}:** {val}")

        # Add our product context if available
        our_pricing = input_data.context.get("our_pricing")
        if our_pricing:
            parts.append(f"## Our Pricing Context\n{json.dumps(our_pricing, indent=2)}")

        criteria = input_data.criteria
        if criteria:
            parts.append(f"## Analysis Criteria\n{json.dumps(criteria, indent=2)}")

        return "\n\n".join(parts)

    def _format_pricing_data(self, pricing_data: dict) -> str:
        """Format PricingData dict into readable prompt section."""
        parts = ["## Competitor Pricing Data"]

        company = pricing_data.get("company", "Unknown")
        url = pricing_data.get("url", "")
        parts.append(f"**Company:** {company}")
        if url:
            parts.append(f"**Source:** {url}")

        has_free = pricing_data.get("has_free_tier", False)
        has_enterprise = pricing_data.get("enterprise_available", False)
        parts.append(f"**Free tier:** {'Yes' if has_free else 'No'}")
        parts.append(f"**Enterprise tier:** {'Yes' if has_enterprise else 'No'}")

        tiers = pricing_data.get("tiers", [])
        if tiers:
            parts.append(f"\n**Tiers ({len(tiers)}):**")
            for tier in tiers:
                price = tier.get("price")
                currency = tier.get("currency", "USD")
                billing = tier.get("billing_period", "monthly")
                price_str = f"{currency} {price}/{billing}" if price else "Custom/Contact"
                features = tier.get("features", [])
                popular = " ⭐ POPULAR" if tier.get("is_popular") else ""
                parts.append(f"- **{tier['name']}**: {price_str}{popular}")
                if features:
                    for f in features[:5]:  # cap at 5 features per tier
                        parts.append(f"  - {f}")
        else:
            # Raw text fallback
            raw = pricing_data.get("raw_text", "")
            if raw:
                parts.append(f"\n**Raw pricing text:**\n{raw[:2000]}")
            else:
                parts.append("\n*No structured pricing data available*")

        return "\n".join(parts)

    def parse_response(self, raw: dict[str, Any], input_data: AgentInput) -> dict[str, Any]:
        """Parse LLM response into structured PricingInsight."""
        text = raw.get("text", "")

        # Try to extract JSON from response
        insight_data = self._extract_json(text)
        if not insight_data:
            # Fallback: wrap raw text
            insight_data = {
                "raw_analysis": text,
                "confidence": 0.3,
                "summary": text[:200],
            }

        # Merge scraped tier data with LLM analysis
        pricing_data = input_data.data.get("pricing_data", {})
        tiers_from_scrape = pricing_data.get("tiers", [])

        # Build TierAnalysis list
        tier_analyses = []
        tier_analyses_raw = insight_data.get("tier_analyses", [])
        for i, tier in enumerate(tiers_from_scrape):
            # Find matching LLM analysis
            llm_analysis = {}
            for ta in tier_analyses_raw:
                if ta.get("name", "").lower() == tier.get("name", "").lower():
                    llm_analysis = ta
                    break

            tier_analyses.append(TierAnalysis(
                name=tier.get("name", f"Tier {i+1}"),
                price=tier.get("price"),
                currency=tier.get("currency", "USD"),
                billing_period=tier.get("billing_period", "monthly"),
                feature_count=len(tier.get("features", [])),
                positioning=llm_analysis.get("positioning", ""),
                value_assessment=llm_analysis.get("value_assessment", ""),
                is_popular=tier.get("is_popular", False),
            ))

        # Compute price range
        prices = [t.price for t in tier_analyses if t.price is not None]
        if prices:
            insight_data["price_range"] = f"${min(prices):.0f} - ${max(prices):.0f}/{tier_analyses[0].billing_period}"
            insight_data["avg_monthly_price"] = sum(prices) / len(prices)

        # Build final insight
        insight = PricingInsight(
            company=input_data.target,
            url=pricing_data.get("url", ""),
            tier_count=len(tiers_from_scrape),
            has_free_tier=pricing_data.get("has_free_tier", False),
            enterprise_available=pricing_data.get("enterprise_available", False),
            tiers=tier_analyses,
            price_range=insight_data.get("price_range", ""),
            avg_monthly_price=insight_data.get("avg_monthly_price"),
            positioning=insight_data.get("positioning", ""),
            pricing_strategy=insight_data.get("pricing_strategy", ""),
            competitive_threats=insight_data.get("competitive_threats", []),
            opportunities=insight_data.get("opportunities", []),
            recommendations=insight_data.get("recommendations", []),
            confidence=insight_data.get("confidence", 0.5),
            raw_analysis=insight_data.get("summary", insight_data.get("raw_analysis", "")),
        )

        return {"insight": insight.model_dump(), "raw_llm": text}

    def _extract_json(self, text: str) -> Optional[dict]:
        """Extract JSON from LLM response, handling markdown code blocks."""
        # Try direct parse
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            pass

        # Try extracting from code block
        patterns = [
            r"```json\s*\n(.*?)\n```",
            r"```\s*\n(.*?)\n```",
            r"\{.*\}",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                try:
                    candidate = match.group(1) if match.lastindex else match.group(0)
                    return json.loads(candidate)
                except (json.JSONDecodeError, TypeError, IndexError):
                    continue

        return None

    def evaluate_quality(self, output: AgentOutput, input_data: AgentInput) -> QualityGate:
        """Quality gate for pricing analysis."""
        checks = {}
        insight = output.content.get("insight", {})

        # Check 1: Has insight data
        checks["has_insight"] = bool(insight)

        # Check 2: Has tier analyses
        tiers = insight.get("tiers", [])
        checks["has_tiers"] = len(tiers) > 0

        # Check 3: Has positioning
        checks["has_positioning"] = bool(insight.get("positioning"))

        # Check 4: Has threats or recommendations
        checks["has_actionable"] = (
            bool(insight.get("competitive_threats"))
            or bool(insight.get("recommendations"))
        )

        # Check 5: Confidence threshold
        confidence = insight.get("confidence", 0)
        checks["confidence_ok"] = confidence >= 0.3

        # Check 6: LLM produced analysis
        raw = output.content.get("raw_llm", "")
        checks["has_llm_analysis"] = len(raw) > 100

        passed = sum(checks.values()) >= 4  # need at least 4/6
        score = sum(100 for v in checks.values()) / len(checks) if checks else 0

        penalties = []
        if not checks["has_tiers"]:
            penalties.append("No tier data extracted")
        if not checks["has_positioning"]:
            penalties.append("No positioning identified")
        if confidence < 0.5:
            penalties.append(f"Low confidence: {confidence:.0%}")

        return QualityGate(
            passed=passed,
            score=score,
            checks=checks,
            penalties=penalties,
            details=f"Pricing analysis quality: {sum(checks.values())}/{len(checks)} checks passed",
        )
