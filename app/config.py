"""
CAMBI Configuration — loads settings from environment or .env file.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass
class LLMConfig:
    provider: str = "openai"
    model: str = "gpt-4o-mini"
    api_key: str = ""
    temperature: float = 0.1
    max_tokens: int = 4096
    # Cost per 1K tokens (input, output)
    cost_input_per_1k: float = 0.00015
    cost_output_per_1k: float = 0.0006


@dataclass
class DatabaseConfig:
    path: str = "cambi.db"


@dataclass
class AgentConfig:
    max_iterations: int = 20
    max_tool_calls: int = 15
    stopping_confidence: float = 0.85
    loop_detection_threshold: int = 3
    context_budget_tokens: int = 16000
    compaction_threshold_tokens: int = 14000


@dataclass
class TelemetryConfig:
    enabled: bool = True
    log_dir: str = "logs"


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    telemetry: TelemetryConfig = field(default_factory=TelemetryConfig)
    project_root: Path = field(default_factory=lambda: Path(__file__).parent.parent)

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            llm=LLMConfig(
                provider=os.getenv("CAMBI_LLM_PROVIDER", "openai"),
                model=os.getenv("CAMBI_LLM_MODEL", "gpt-4o-mini"),
                api_key=os.getenv("CAMBI_LLM_API_KEY", os.getenv("OPENAI_API_KEY", "")),
                temperature=float(os.getenv("CAMBI_LLM_TEMPERATURE", "0.1")),
                max_tokens=int(os.getenv("CAMBI_LLM_MAX_TOKENS", "4096")),
            ),
            database=DatabaseConfig(
                path=os.getenv("CAMBI_DB_PATH", "cambi.db"),
            ),
            agent=AgentConfig(
                max_iterations=int(os.getenv("CAMBI_MAX_ITERATIONS", "20")),
                context_budget_tokens=int(os.getenv("CAMBI_CONTEXT_BUDGET", "16000")),
            ),
        )


_config: Optional[Config] = None


def get_config() -> Config:
    global _config
    if _config is None:
        _config = Config.from_env()
    return _config
