"""
Pipeline orchestration: sequential chains and parallel execution.

SequentialPipeline: agents run in order, each receiving prior output.
ParallelExecutor: multiple agents run concurrently on same input.
Both support feedback loops (quality gate failure routes back).
"""

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from .base import BaseAgent
from .models import AgentInput, AgentOutput, AgentStatus

logger = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    """Result of a full pipeline execution."""
    outputs: list[AgentOutput] = field(default_factory=list)
    final_output: Optional[AgentOutput] = None
    total_duration_ms: float = 0.0
    total_tokens: int = 0
    passed: bool = True

    @property
    def agent_count(self) -> int:
        return len(self.outputs)

    @property
    def summary(self) -> str:
        statuses = [o.status.value for o in self.outputs]
        return f"{' -> '.join(statuses)} ({self.total_duration_ms:.0f}ms, {self.total_tokens} tokens)"


class SequentialPipeline:
    """
    Run agents in sequence. Each agent receives prior output as input.
    Supports feedback loops: if quality gate fails, route back to an earlier agent.

    Example:
        pipeline = SequentialPipeline([generate, optimize, validate])
        result = await pipeline.execute(input_data)
    """

    def __init__(
        self,
        agents: list[BaseAgent],
        max_restarts: int = 2,
        feedback_agent_index: int = 0,
    ):
        self.agents = agents
        self.max_restarts = max_restarts
        self.feedback_agent_index = feedback_agent_index

    def _chain_input(self, original: AgentInput, prior_output: AgentOutput) -> AgentInput:
        """Build next agent's input from prior output."""
        chained_data = {**original.data}
        if prior_output.content:
            chained_data[f"prior_{prior_output.agent_name}"] = prior_output.content
        return AgentInput(
            target=original.target,
            data=chained_data,
            criteria=original.criteria,
            context=original.context,
            max_tokens=original.max_tokens,
            metadata={**original.metadata, "pipeline_step": True},
        )

    async def execute(self, input_data: AgentInput) -> PipelineResult:
        """Run the full pipeline."""
        result = PipelineResult()
        start = time.monotonic()
        current_input = input_data
        restarts = 0

        for agent in self.agents:
            logger.info(f"Pipeline: running {agent.name}")
            output = await agent.execute(current_input)
            result.outputs.append(output)

            # Check for quality gate failure -> feedback loop
            if (
                output.status == AgentStatus.QUALITY_GATE_FAIL
                and restarts < self.max_restarts
            ):
                logger.info(
                    f"Pipeline: quality gate failed at {agent.name}, "
                    f"routing back to {self.agents[self.feedback_agent_index].name}"
                )
                restarts += 1
                feedback_agent = self.agents[self.feedback_agent_index]
                feedback_input = self._chain_input(input_data, output)
                feedback_output = await feedback_agent.execute(feedback_input)
                result.outputs.append(feedback_output)
                current_input = self._chain_input(input_data, feedback_output)
                continue

            if output.status == AgentStatus.FAILED:
                result.passed = False
                result.final_output = output
                result.total_duration_ms = (time.monotonic() - start) * 1000
                return result

            current_input = self._chain_input(input_data, output)

        result.final_output = result.outputs[-1] if result.outputs else None
        result.total_duration_ms = (time.monotonic() - start) * 1000
        result.total_tokens = sum(o.total_tokens for o in result.outputs)
        return result


class ParallelExecutor:
    """
    Run multiple agents concurrently on the same input.
    Useful for domain-specific analysis (pricing, product, market, security).

    Example:
        executor = ParallelExecutor([pricing_agent, product_agent, market_agent])
        results = await executor.execute(input_data)
    """

    def __init__(self, agents: list[BaseAgent], max_concurrent: int = 4):
        self.agents = agents
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def _run_agent(self, agent: BaseAgent, input_data: AgentInput) -> AgentOutput:
        async with self.semaphore:
            return await agent.execute(input_data)

    async def execute(self, input_data: AgentInput) -> PipelineResult:
        """Run all agents concurrently."""
        result = PipelineResult()
        start = time.monotonic()

        outputs = await asyncio.gather(
            *[self._run_agent(a, input_data) for a in self.agents],
            return_exceptions=True,
        )

        for output in outputs:
            if isinstance(output, Exception):
                logger.error(f"Parallel agent failed: {output}")
                result.outputs.append(AgentOutput(
                    status=AgentStatus.FAILED,
                    error=str(output),
                ))
            else:
                result.outputs.append(output)

        result.final_output = result.outputs[-1] if result.outputs else None
        result.total_duration_ms = (time.monotonic() - start) * 1000
        result.total_tokens = sum(o.total_tokens for o in result.outputs)
        result.passed = all(o.succeeded for o in result.outputs)
        return result
