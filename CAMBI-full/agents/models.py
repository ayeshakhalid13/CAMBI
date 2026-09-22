"""
Pydantic models for agent input/output contracts.

Every agent has a typed input and typed output.
Context window budgets are enforced at the model level.
"""

import time
import uuid
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class AgentStatus(str, Enum):
    """Agent execution status."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"
    RETRYING = "retrying"
    QUALITY_GATE_FAIL = "quality_gate_fail"


class QualityGate(BaseModel):
    """Quality gate result from validation."""
    passed: bool
    score: float = Field(ge=0, le=100, description="Composite quality score 0-100")
    checks: dict[str, bool] = Field(default_factory=dict, description="Individual check results")
    penalties: list[str] = Field(default_factory=list, description="Penalty descriptions")
    details: str = ""

    @property
    def check_summary(self) -> dict[str, str]:
        return {k: "PASS" if v else "FAIL" for k, v in self.checks.items()}


class AgentInput(BaseModel):
    """Standard input contract for all agents."""
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    target: str = Field(description="Target competitor or entity to analyze")
    data: dict[str, Any] = Field(default_factory=dict, description="Input data (scraped content, prior agent output)")
    criteria: dict[str, Any] = Field(default_factory=dict, description="Analysis criteria and constraints")
    context: dict[str, Any] = Field(default_factory=dict, description="Shared context (customer prefs, history)")
    max_tokens: int = Field(default=4096, description="Token budget for this agent")
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentOutput(BaseModel):
    """Standard output contract for all agents."""
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    input_id: str = ""
    agent_name: str = ""
    status: AgentStatus = AgentStatus.PENDING
    content: dict[str, Any] = Field(default_factory=dict, description="Structured analysis output")
    summary: str = ""
    quality_gate: Optional[QualityGate] = None
    token_usage: dict[str, int] = Field(default_factory=dict, description="Prompt/completion/total tokens")
    duration_ms: float = 0.0
    retry_count: int = 0
    error: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: float = Field(default_factory=time.time)

    @property
    def total_tokens(self) -> int:
        return self.token_usage.get("total", 0)

    @property
    def succeeded(self) -> bool:
        return self.status in (AgentStatus.SUCCESS, AgentStatus.PARTIAL)
