"""
Configuration for AI agents and Claude API integration.

AgentConfig: per-agent settings (retries, timeouts, token budgets).
ClaudeConfig: Claude API connection and model parameters.
"""

from dataclasses import dataclass, field
import os


@dataclass
class AgentConfig:
    """Per-agent execution configuration."""
    name: str = "unnamed_agent"
    max_retries: int = 3
    retry_delay_seconds: float = 1.0
    timeout_seconds: float = 30.0
    max_tokens: int = 4096
    temperature: float = 0.3
    enable_quality_gate: bool = True
    quality_threshold: float = 70.0  # Minimum score to pass quality gate
    log_level: str = "INFO"


@dataclass
class ClaudeConfig:
    """Claude API configuration."""
    api_key: str = ""
    model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 8192
    temperature: float = 0.3
    timeout_seconds: float = 60.0
    max_retries: int = 3
    retry_base_delay: float = 1.0
    enable_caching: bool = True
    enable_streaming: bool = False

    def __post_init__(self):
        if not self.api_key:
            self.api_key = os.environ.get("ANTHROPIC_API_KEY", "")

    @property
    def available(self) -> bool:
        return bool(self.api_key)
