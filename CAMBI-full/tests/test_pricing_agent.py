"""
Tests for the Pricing Analysis Agent MVP.

Tests the agent with mocked Claude client — no real API key needed.
Validates: input formatting, JSON parsing, quality gates, insight structure.
"""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from agents import AgentInput, AgentOutput, AgentStatus
from agents.pricing import PricingAnalystAgent, PricingInsight, TierAnalysis
from agents.config import AgentConfig


# --- Fixtures ---

def make_scraped_pricing_data():
    """Sample PricingData as returned by PricingScraper."""
    return {
        "company": "Acme Corp",
        "url": "https://acme.com/pricing",
        "tiers": [
            {
                "name": "Starter",
                "price": 29.0,
                "currency": "USD",
                "billing_period": "monthly",
                "features": ["5 projects", "10GB storage", "Email support"],
                "is_popular": False,
            },
            {
                "name": "Pro",
                "price": 79.0,
                "currency": "USD",
                "billing_period": "monthly",
                "features": ["Unlimited projects", "100GB storage", "Priority support", "API access"],
                "is_popular": True,
            },
            {
                "name": "Enterprise",
                "price": None,
                "currency": "USD",
                "billing_period": "monthly",
                "features": ["Custom limits", "Dedicated support", "SLA", "SSO"],
                "is_popular": False,
            },
        ],
        "has_free_tier": False,
        "enterprise_available": True,
    }


def make_raw_pricing_data():
    """Raw pricing text fallback (no structured tiers)."""
    return {
        "company": "RawCo",
        "url": "https://rawco.com/pricing",
        "tiers": [],
        "has_free_tier": False,
        "enterprise_available": False,
        "raw_text": "Plans from $19/mo to $199/mo. Free trial available. Enterprise custom pricing.",
    }


def make_mock_llm_response():
    """Mock Claude response with structured pricing analysis."""
    return {
        "text": json.dumps({
            "positioning": "mid-market",
            "pricing_strategy": "tiered",
            "tier_analyses": [
                {
                    "name": "Starter",
                    "positioning": "entry-level",
                    "value_assessment": "market-rate",
                    "key_differentiators": ["low entry point", "basic features"],
                },
                {
                    "name": "Pro",
                    "positioning": "mid",
                    "value_assessment": "aggressive",
                    "key_differentiators": ["API access", "priority support"],
                },
                {
                    "name": "Enterprise",
                    "positioning": "enterprise",
                    "value_assessment": "premium",
                    "key_differentiators": ["SLA", "SSO", "dedicated support"],
                },
            ],
            "competitive_threats": [
                "Aggressive Pro pricing undercuts our mid-tier",
                "Enterprise tier with SLA threatens our enterprise prospects",
            ],
            "opportunities": [
                "No free tier leaves gap for freemium positioning",
                "Limited storage could be a differentiator for us",
            ],
            "recommendations": [
                "Consider introducing a free tier to capture SMBs",
                "Emphasize unlimited storage as key differentiator",
            ],
            "confidence": 0.85,
            "summary": "Acme Corp uses a tiered pricing model with aggressive mid-market positioning. Their Pro tier is competitively priced with API access, making them a threat in the mid-market segment."
        }),
        "input_tokens": 1500,
        "output_tokens": 800,
        "model": "claude-sonnet-4-20250514",
        "stop_reason": "end_turn",
        "duration_ms": 3200.0,
        "cached": False,
    }


# --- Tests ---

class TestPricingInsight:
    """Test the PricingInsight data model."""

    def test_insight_from_dict(self):
        data = {
            "company": "TestCo",
            "tier_count": 3,
            "has_free_tier": False,
            "enterprise_available": True,
            "tiers": [],
            "positioning": "mid-market",
            "pricing_strategy": "tiered",
            "competitive_threats": ["threat 1"],
            "opportunities": ["opp 1"],
            "recommendations": ["rec 1"],
            "confidence": 0.8,
            "raw_analysis": "summary text",
        }
        insight = PricingInsight(**data)
        assert insight.company == "TestCo"
        assert insight.tier_count == 3
        assert insight.confidence == 0.8
        assert len(insight.competitive_threats) == 1

    def test_tier_analysis(self):
        tier = TierAnalysis(
            name="Pro",
            price=79.0,
            positioning="mid",
            value_assessment="aggressive",
            feature_count=4,
        )
        assert tier.name == "Pro"
        assert tier.price == 79.0


class TestPricingAgentPromptBuilding:
    """Test prompt construction from input data."""

    def test_system_prompt_contains_rules(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        inp = AgentInput(target="TestCo")
        prompt = agent.build_system_prompt(inp)
        assert "JSON" in prompt
        assert "RULES" in prompt
        assert "confidence" in prompt

    def test_user_prompt_with_scraped_data(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        pricing_data = make_scraped_pricing_data()
        inp = AgentInput(
            target="Acme Corp",
            data={"pricing_data": pricing_data},
        )
        prompt = agent.build_user_prompt(inp)
        assert "Acme Corp" in prompt
        assert "Starter" in prompt
        assert "$29" in prompt or "29" in prompt
        assert "Pro" in prompt
        assert "Enterprise" in prompt

    def test_user_prompt_with_raw_data(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        pricing_data = make_raw_pricing_data()
        inp = AgentInput(
            target="RawCo",
            data={"pricing_data": pricing_data},
        )
        prompt = agent.build_user_prompt(inp)
        assert "RawCo" in prompt
        assert "$19" in prompt or "raw_text" in prompt.lower() or "Raw pricing text" in prompt

    def test_user_prompt_with_our_pricing_context(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        inp = AgentInput(
            target="TestCo",
            data={"pricing_data": make_scraped_pricing_data()},
            context={"our_pricing": {"starter": 39, "pro": 99}},
        )
        prompt = agent.build_user_prompt(inp)
        assert "Our Pricing" in prompt


class TestPricingAgentResponseParsing:
    """Test JSON extraction and insight construction."""

    def test_parse_valid_json(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        raw = make_mock_llm_response()
        inp = AgentInput(
            target="Acme Corp",
            data={"pricing_data": make_scraped_pricing_data()},
        )
        result = agent.parse_response(raw, inp)
        insight = PricingInsight(**result["insight"])
        assert insight.company == "Acme Corp"
        assert insight.positioning == "mid-market"
        assert insight.pricing_strategy == "tiered"
        assert len(insight.tiers) == 3
        assert len(insight.competitive_threats) == 2
        assert insight.confidence == 0.85

    def test_parse_json_in_code_block(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        analysis_json = json.dumps({
            "positioning": "budget",
            "pricing_strategy": "freemium",
            "tier_analyses": [],
            "competitive_threats": [],
            "opportunities": [],
            "recommendations": [],
            "confidence": 0.6,
            "summary": "Budget pricing.",
        })
        raw = {"text": f"Here's my analysis:\n\n```json\n{analysis_json}\n```"}
        inp = AgentInput(
            target="BudgetCo",
            data={"pricing_data": {"company": "BudgetCo", "url": "", "tiers": [], "has_free_tier": True, "enterprise_available": False}},
        )
        result = agent.parse_response(raw, inp)
        insight = PricingInsight(**result["insight"])
        assert insight.positioning == "budget"
        assert insight.pricing_strategy == "freemium"

    def test_parse_unstructured_response(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        raw = {"text": "This company has three tiers starting at $29/mo. Their pricing is competitive."}
        inp = AgentInput(target="FallbackCo", data={"pricing_data": make_scraped_pricing_data()})
        result = agent.parse_response(raw, inp)
        insight = PricingInsight(**result["insight"])
        assert insight.company == "FallbackCo"
        assert insight.confidence <= 0.5  # low confidence for unstructured


class TestPricingAgentQualityGate:
    """Test quality gate evaluation."""

    def test_quality_passes_with_good_data(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        output = AgentOutput(
            status=AgentStatus.SUCCESS,
            content={
                "insight": {
                    "company": "TestCo",
                    "tiers": [{"name": "Pro", "price": 79}],
                    "positioning": "mid-market",
                    "competitive_threats": ["threat 1"],
                    "recommendations": ["rec 1"],
                    "confidence": 0.8,
                },
                "raw_llm": "x" * 200,
            },
        )
        inp = AgentInput(target="TestCo")
        gate = agent.evaluate_quality(output, inp)
        assert gate.passed
        assert gate.score >= 60

    def test_quality_fails_without_tiers(self):
        agent = PricingAnalystAgent(config=AgentConfig(enable_quality_gate=False))
        output = AgentOutput(
            status=AgentStatus.SUCCESS,
            content={
                "insight": {
                    "company": "TestCo",
                    "tiers": [],
                    "positioning": "",
                    "competitive_threats": [],
                    "recommendations": [],
                    "confidence": 0.1,
                },
                "raw_llm": "short",
            },
        )
        inp = AgentInput(target="TestCo")
        gate = agent.evaluate_quality(output, inp)
        assert not gate.passed


class TestPricingAgentRegistry:
    """Test that pricing agent is registered."""

    def test_registered(self):
        from agents.registry import AgentRegistry
        agent = AgentRegistry.create("pricing_analyst")
        assert isinstance(agent, PricingAnalystAgent)
        assert agent.name == "pricing_analyst"

    def test_listed(self):
        from agents.registry import AgentRegistry
        agents = AgentRegistry.list_agents()
        assert "pricing_analyst" in agents
