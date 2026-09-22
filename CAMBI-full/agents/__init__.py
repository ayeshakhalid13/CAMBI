"""
Competitor Intelligence SaaS — AI Agent Framework

Modular agent architecture for competitor analysis:
- BaseAgent: Abstract base class with typed I/O, retries, quality gates
- ClaudeClient: Anthropic Claude API integration with streaming, caching
- Pipeline: Sequential and parallel orchestration with feedback loops
- Registry: Plugin-style agent discovery and registration

Usage:
    from agents import BaseAgent, AgentInput, AgentOutput
    from agents.claude_client import ClaudeClient
    from agents.pipeline import SequentialPipeline
"""

from .base import BaseAgent
from .models import AgentInput, AgentOutput, AgentStatus, QualityGate
from .claude_client import ClaudeClient
from .config import AgentConfig, ClaudeConfig
from .pipeline import SequentialPipeline, ParallelExecutor
from .registry import AgentRegistry
from .pricing import PricingAnalystAgent, PricingInsight

__all__ = [
    "BaseAgent",
    "AgentInput",
    "AgentOutput",
    "AgentStatus",
    "QualityGate",
    "ClaudeClient",
    "AgentConfig",
    "ClaudeConfig",
    "SequentialPipeline",
    "ParallelExecutor",
    "AgentRegistry",
    "PricingAnalystAgent",
    "PricingInsight",
]
