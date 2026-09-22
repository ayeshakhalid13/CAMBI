"""
Tests for the AI agent framework.

Tests run without a real Claude API key — they mock the LLM client
and validate the framework plumbing (I/O contracts, pipelines, registry).
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agents import (
    BaseAgent, AgentInput, AgentOutput, AgentStatus,
    AgentConfig, AgentRegistry,
    SequentialPipeline, ParallelExecutor,
)
from agents.sample_agents import PricingAnalystAgent


# --- Base agent tests ---

class DummyAgent(BaseAgent):
    name = "dummy"

    async def run(self, input_data: AgentInput) -> AgentOutput:
        return AgentOutput(
            input_id=input_data.id,
            agent_name=self.name,
            status=AgentStatus.SUCCESS,
            content={"result": f"analyzed {input_data.target}"},
        )


def test_agent_input_output_contract():
    inp = AgentInput(target="Acme Corp", data={"revenue": 100})
    out = AgentOutput(
        input_id=inp.id,
        agent_name="test",
        status=AgentStatus.SUCCESS,
        content={"analysis": "test"},
    )
    assert out.input_id == inp.id
    assert out.succeeded
    assert out.total_tokens == 0


def test_agent_execute_success():
    agent = DummyAgent(config=AgentConfig(name="dummy", enable_quality_gate=False))
    inp = AgentInput(target="TestCo")
    result = asyncio.get_event_loop().run_until_complete(agent.execute(inp))
    assert result.status == AgentStatus.SUCCESS
    assert "TestCo" in result.content["result"]
    assert agent.stats["success"] == 1


def test_agent_execute_validation_failure():
    agent = DummyAgent(config=AgentConfig(name="dummy", enable_quality_gate=False))
    inp = AgentInput(target="")  # empty target
    result = asyncio.get_event_loop().run_until_complete(agent.execute(inp))
    assert result.status == AgentStatus.FAILED
    assert "required" in result.error.lower()


# --- Quality gate tests ---

class StrictAgent(BaseAgent):
    name = "strict"

    async def run(self, input_data: AgentInput) -> AgentOutput:
        # Returns short content that should fail quality gate
        return AgentOutput(
            input_id=input_data.id,
            agent_name=self.name,
            status=AgentStatus.SUCCESS,
            content={"analysis": "short"},
        )


def test_quality_gate_retry():
    agent = StrictAgent(
        config=AgentConfig(name="strict", enable_quality_gate=True, max_retries=2)
    )
    inp = AgentInput(target="TestCo")
    result = asyncio.get_event_loop().run_until_complete(agent.execute(inp))
    # Should fail quality gate (content too short) and eventually return
    assert result.status in (AgentStatus.QUALITY_GATE_FAIL, AgentStatus.FAILED)


# --- Pipeline tests ---

def test_sequential_pipeline():
    a1 = DummyAgent(config=AgentConfig(enable_quality_gate=False))
    a2 = DummyAgent(config=AgentConfig(enable_quality_gate=False))
    pipeline = SequentialPipeline([a1, a2], max_restarts=0)
    inp = AgentInput(target="PipelineCo")
    result = asyncio.get_event_loop().run_until_complete(pipeline.execute(inp))
    assert result.passed
    assert result.agent_count == 2
    assert result.total_tokens == 0


def test_parallel_executor():
    agents = [
        DummyAgent(config=AgentConfig(enable_quality_gate=False))
        for _ in range(3)
    ]
    executor = ParallelExecutor(agents)
    inp = AgentInput(target="ParallelCo")
    result = asyncio.get_event_loop().run_until_complete(executor.execute(inp))
    assert result.passed
    assert result.agent_count == 3


# --- Registry tests ---

def test_registry_register_and_list():
    AgentRegistry.clear()
    assert "pricing_analyst" in AgentRegistry.list_agents()

    agent = AgentRegistry.create("pricing_analyst")
    assert isinstance(agent, PricingAnalystAgent)
    assert agent.name == "pricing_analyst"


def test_registry_unknown_agent():
    with pytest.raises(KeyError, match="not registered"):
        AgentRegistry.create("nonexistent_agent")


# --- ClaudeClient config tests ---

def test_claude_config_defaults():
    from agents.config import ClaudeConfig
    cfg = ClaudeConfig(api_key="test-key")
    assert cfg.model == "claude-sonnet-4-20250514"
    assert cfg.available is True


def test_claude_config_no_key():
    from agents.config import ClaudeConfig
    import os
    with patch.dict(os.environ, {}, clear=True):
        cfg = ClaudeConfig()
        assert cfg.available is False
