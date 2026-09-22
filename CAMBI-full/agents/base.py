"""
Base agent class with typed I/O, retries, and quality gates.

All analysis agents inherit from BaseAgent.
Implement `run()` for custom logic, or use `run_with_llm()` for Claude-powered agents.
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Optional

from .claude_client import ClaudeClient
from .config import AgentConfig
from .models import AgentInput, AgentOutput, AgentStatus, QualityGate

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all analysis agents."""

    name: str = "base_agent"
    description: str = ""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        claude: Optional[ClaudeClient] = None,
    ):
        self.config = config or AgentConfig(name=self.name)
        self.claude = claude
        self._stats = {"total": 0, "success": 0, "failed": 0, "retries": 0}

    @property
    def stats(self) -> dict:
        return {**self._stats, "success_rate": (
            f"{self._stats['success']/self._stats['total']*100:.1f}%"
            if self._stats["total"] > 0 else "N/A"
        )}

    def build_system_prompt(self, input_data: AgentInput) -> str:
        """Override to customize the system prompt per agent."""
        return (
            f"You are {self.name}, a specialized analysis agent.\n"
            f"Analyze the target: {input_data.target}\n"
            f"Provide structured, factual analysis with sources where possible."
        )

    def build_user_prompt(self, input_data: AgentInput) -> str:
        """Override to customize the user prompt per agent."""
        parts = [f"Target: {input_data.target}"]
        if input_data.data:
            parts.append(f"Data:\n{input_data.data}")
        if input_data.criteria:
            parts.append(f"Criteria:\n{input_data.criteria}")
        if input_data.context:
            parts.append(f"Context:\n{input_data.context}")
        return "\n\n".join(parts)

    def validate_input(self, input_data: AgentInput) -> Optional[str]:
        """Return error message if input is invalid, None otherwise."""
        if not input_data.target:
            return "Target is required"
        if input_data.max_tokens < 100:
            return "max_tokens must be >= 100"
        return None

    def parse_response(self, raw: dict[str, Any], input_data: AgentInput) -> dict[str, Any]:
        """Parse LLM response into structured output. Override for custom parsing."""
        return {"analysis": raw.get("text", "")}

    def evaluate_quality(self, output: AgentOutput, input_data: AgentInput) -> QualityGate:
        """Evaluate output quality. Override for agent-specific checks."""
        checks = {}
        text = output.content.get("analysis", "")

        # Structure check: has content
        checks["has_content"] = len(text) > 50

        # Length check: not too short, not truncated
        checks["length_ok"] = 100 < len(text) < 50000

        # Placeholder check
        checks["no_placeholders"] = "TBD" not in text and "TODO" not in text

        passed = all(checks.values())
        score = sum(100 for v in checks.values()) / len(checks) if checks else 0

        return QualityGate(
            passed=passed,
            score=score,
            checks=checks,
            details="Basic quality checks",
        )

    @abstractmethod
    async def run(self, input_data: AgentInput) -> AgentOutput:
        """Core execution logic. Must be implemented by subclasses."""
        ...

    async def execute(self, input_data: AgentInput) -> AgentOutput:
        """Full execution pipeline: validate -> run -> quality gate -> retry."""
        self._stats["total"] += 1

        # Validate
        err = self.validate_input(input_data)
        if err:
            self._stats["failed"] += 1
            return AgentOutput(
                input_id=input_data.id,
                agent_name=self.name,
                status=AgentStatus.FAILED,
                error=err,
            )

        # Execute with retries
        last_output = None
        for attempt in range(self.config.max_retries):
            start = time.monotonic()
            try:
                output = await self.run(input_data)
                output.input_id = input_data.id
                output.agent_name = self.name
                output.duration_ms = (time.monotonic() - start) * 1000
                output.retry_count = attempt

                # Quality gate
                if self.config.enable_quality_gate and output.status == AgentStatus.SUCCESS:
                    gate = self.evaluate_quality(output, input_data)
                    output.quality_gate = gate
                    if not gate.passed and attempt < self.config.max_retries - 1:
                        logger.warning(
                            f"{self.name} quality gate failed (score={gate.score:.0f}), "
                            f"retrying ({attempt+1}/{self.config.max_retries})"
                        )
                        self._stats["retries"] += 1
                        output.status = AgentStatus.QUALITY_GATE_FAIL
                        last_output = output
                        continue

                if output.succeeded:
                    self._stats["success"] += 1
                else:
                    self._stats["failed"] += 1
                return output

            except Exception as e:
                logger.error(f"{self.name} attempt {attempt+1} failed: {e}")
                if attempt < self.config.max_retries - 1:
                    wait = self.config.retry_delay_seconds * (attempt + 1)
                    await asyncio.sleep(wait)
                    self._stats["retries"] += 1

        # All retries exhausted
        self._stats["failed"] += 1
        if last_output:
            return last_output
        return AgentOutput(
            input_id=input_data.id,
            agent_name=self.name,
            status=AgentStatus.FAILED,
            error=f"All {self.config.max_retries} attempts failed",
        )

    async def run_with_llm(self, input_data: AgentInput) -> AgentOutput:
        """Convenience method for LLM-powered agents. Calls Claude and parses response."""
        if not self.claude:
            raise RuntimeError(f"{self.name} requires a ClaudeClient")

        system = self.build_system_prompt(input_data)
        user = self.build_user_prompt(input_data)

        raw = await self.claude.complete(
            messages=[{"role": "user", "content": user}],
            system=system,
            max_tokens=input_data.max_tokens,
        )

        content = self.parse_response(raw, input_data)
        return AgentOutput(
            input_id=input_data.id,
            agent_name=self.name,
            status=AgentStatus.SUCCESS,
            content=content,
            token_usage={
                "input": raw.get("input_tokens", 0),
                "output": raw.get("output_tokens", 0),
                "total": raw.get("input_tokens", 0) + raw.get("output_tokens", 0),
            },
            duration_ms=raw.get("duration_ms", 0),
        )
