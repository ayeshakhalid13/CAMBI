"""
Sample agents demonstrating the framework.

These are concrete implementations that show how to build
domain-specific analysis agents on top of BaseAgent.
"""

from typing import Any, Optional

from .base import BaseAgent
from .claude_client import ClaudeClient
from .config import AgentConfig, ClaudeConfig
from .models import AgentInput, AgentOutput, AgentStatus, QualityGate
from .registry import AgentRegistry


@AgentRegistry.register("pricing_analyst")
class PricingAnalystAgent(BaseAgent):
    """Analyzes competitor pricing strategies."""

    name = "pricing_analyst"
    description = "Analyzes pricing tiers, discounts, packaging strategies"

    def build_system_prompt(self, input_data: AgentInput) -> str:
        return (
            "You are a pricing strategy analyst for a competitor intelligence platform.\n"
            "Analyze the target's pricing structure, tiers, and packaging.\n"
            "Output structured JSON with: tiers[], discounts, positioning, threats_to_us."
        )

    def evaluate_quality(self, output: AgentOutput, input_data: AgentInput) -> QualityGate:
        checks = {}
        content = output.content.get("analysis", "")
        checks["has_content"] = len(content) > 100
        checks["mentions_price"] = "$" in content or "price" in content.lower() or "tier" in content.lower()
        checks["structured"] = "{" in content  # expects JSON-ish output

        passed = sum(checks.values()) >= 2
        score = sum(100 for v in checks.values()) / len(checks) if checks else 0
        return QualityGate(passed=passed, score=score, checks=checks)


@AgentRegistry.register("product_analyst")
class ProductAnalystAgent(BaseAgent):
    """Analyzes competitor product features and changelogs."""

    name = "product_analyst"
    description = "Analyzes features, changelogs, product roadmap signals"

    def build_system_prompt(self, input_data: AgentInput) -> str:
        return (
            "You are a product intelligence analyst.\n"
            "Analyze the target's product features, recent changes, and roadmap signals.\n"
            "Output: features[], recent_changes[], roadmap_signals[], gaps relative to our product."
        )

    def evaluate_quality(self, output: AgentOutput, input_data: AgentInput) -> QualityGate:
        checks = {}
        content = output.content.get("analysis", "")
        checks["has_content"] = len(content) > 100
        checks["mentions_features"] = any(w in content.lower() for w in ["feature", "capability", "function"])
        passed = all(checks.values())
        score = sum(100 for v in checks.values()) / len(checks) if checks else 0
        return QualityGate(passed=passed, score=score, checks=checks)


@AgentRegistry.register("market_analyst")
class MarketAnalystAgent(BaseAgent):
    """Analyzes competitor market positioning and sentiment."""

    name = "market_analyst"
    description = "Analyzes sentiment, news, hiring trends, market position"

    def build_system_prompt(self, input_data: AgentInput) -> str:
        return (
            "You are a market intelligence analyst.\n"
            "Analyze the target's market positioning, recent news, and sentiment.\n"
            "Output: market_position, recent_news[], sentiment_score, hiring_signals[], threats."
        )


@AgentRegistry.register("security_analyst")
class SecurityAnalystAgent(BaseAgent):
    """Analyzes competitor security posture and compliance."""

    name = "security_analyst"
    description = "Analyzes compliance claims, SOC2, data handling practices"

    def build_system_prompt(self, input_data: AgentInput) -> str:
        return (
            "You are a security and compliance analyst.\n"
            "Analyze the target's security posture, certifications, and data handling.\n"
            "Output: compliance_certifications[], data_handling, security_strengths[], gaps[]."
        )
