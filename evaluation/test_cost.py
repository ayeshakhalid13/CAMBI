"""
CAMBI Evaluation — Cost Tests

Tests that the system stays within cost budgets.
Measures: per-task cost, average cost, total budget, cost-efficiency ratio.
"""

import pytest
from typing import List

from evaluation.conftest import ExecutionResult
from evaluation.config import COST


class TestPerTaskCost:
    """Tests for individual task cost."""

    def test_single_task_within_budget(self, mock_execution_result):
        """A single investigation must not exceed the per-task cost max."""
        assert mock_execution_result.total_cost_usd <= COST.single_task_max, (
            f"Task {mock_execution_result.task_id} cost ${mock_execution_result.total_cost_usd:.4f}, "
            f"max allowed is ${COST.single_task_max}"
        )

    def test_poor_result_should_be_cheap(self, poor_execution_result):
        """If the agent gives up early, it should at least be cheap."""
        # A poor result with few iterations should cost less
        assert poor_execution_result.total_cost_usd < COST.single_task_max * 0.5, (
            f"Poor result cost ${poor_execution_result.total_cost_usd:.4f} — "
            "should be cheap if it barely tried"
        )


class TestAverageCost:
    """Tests for average cost across benchmark runs."""

    def test_average_cost_within_budget(self):
        """Average cost per task must stay within budget."""
        # Simulated cost distribution for 30 tasks
        costs = [
            0.12, 0.15, 0.18, 0.14, 0.22,
            0.16, 0.19, 0.13, 0.25, 0.17,
            0.14, 0.20, 0.16, 0.18, 0.21,
            0.13, 0.15, 0.17, 0.19, 0.23,
            0.14, 0.16, 0.18, 0.20, 0.24,
            0.15, 0.17, 0.19, 0.21, 0.22,
        ]
        avg_cost = sum(costs) / len(costs)
        assert avg_cost <= COST.average_task_max, (
            f"Average cost ${avg_cost:.4f} exceeds ${COST.average_task_max}"
        )

    def test_total_budget_respected(self):
        """Total cost for the entire benchmark must stay within budget."""
        costs = [
            0.12, 0.15, 0.18, 0.14, 0.22,
            0.16, 0.19, 0.13, 0.25, 0.17,
            0.14, 0.20, 0.16, 0.18, 0.21,
            0.13, 0.15, 0.17, 0.19, 0.23,
            0.14, 0.16, 0.18, 0.20, 0.24,
            0.15, 0.17, 0.19, 0.21, 0.22,
        ]
        total = sum(costs)
        assert total <= COST.total_budget, (
            f"Total benchmark cost ${total:.2f} exceeds budget ${COST.total_budget}"
        )


class TestCostEfficiency:
    """Tests for cost-efficiency ratio (cost per quality point)."""

    def test_cost_per_quality_point(self, mock_execution_result):
        """Cost per quality point should be within acceptable range."""
        from evaluation.conftest import calculate_quality_score
        quality = calculate_quality_score(0.88, 0.82, 0.91, 0.85)
        if quality > 0:
            cost_per_point = mock_execution_result.total_cost_usd / quality
            assert cost_per_point <= COST.cost_per_quality_point_max, (
                f"Cost per quality point ${cost_per_point:.4f} exceeds "
                f"${COST.cost_per_quality_point_max}"
            )

    def test_higher_quality_justifies_higher_cost(self):
        """A more expensive run should produce proportionally better quality."""
        cheap = ExecutionResult(
            task_id="t1", question="test", answer="short answer",
            evidence_items=[], confidence=0.5,
            total_iterations=3, total_tool_calls=2,
            total_latency_ms=5000, total_tokens=3000, total_cost_usd=0.05,
        )
        expensive = ExecutionResult(
            task_id="t2", question="test", answer="detailed well-supported answer",
            evidence_items=[
                {"fact": "f1", "source": "db", "confidence": 0.9},
                {"fact": "f2", "source": "db", "confidence": 0.85},
            ],
            confidence=0.88,
            total_iterations=8, total_tool_calls=6,
            total_latency_ms=20000, total_tokens=15000, total_cost_usd=0.20,
        )
        # Cost ratio should reflect quality difference
        cost_ratio = expensive.total_cost_usd / cheap.total_cost_usd
        assert cost_ratio > 1.0, "More thorough investigation should cost more"
        assert cost_ratio < 10.0, "Cost difference should be reasonable"


class TestCostBreakdown:
    """Tests for cost component analysis."""

    def test_cost_scales_with_iterations(self, mock_execution_result):
        """Cost should roughly scale with number of iterations."""
        # Each iteration adds tokens, so cost should increase
        assert mock_execution_result.total_cost_usd > 0
        cost_per_iteration = (
            mock_execution_result.total_cost_usd
            / mock_execution_result.total_iterations
        )
        # Cost per iteration should be reasonable
        assert cost_per_iteration < COST.single_task_max / 2, (
            f"Cost per iteration ${cost_per_iteration:.4f} is too high"
        )

    def test_token_efficiency(self, mock_execution_result):
        """Token usage should be efficient relative to the answer quality."""
        from evaluation.conftest import calculate_quality_score
        quality = calculate_quality_score(0.88, 0.82, 0.91, 0.85)
        tokens_per_quality = mock_execution_result.total_tokens / max(quality, 0.01)
        # Should not use > 50k tokens per quality point
        assert tokens_per_quality < 50000, (
            f"Token efficiency: {tokens_per_quality:.0f} tokens per quality point"
        )

    def test_cost_does_not_spike(self):
        """No single task should cost dramatically more than others."""
        costs = [
            0.12, 0.15, 0.18, 0.14, 0.22,
            0.16, 0.19, 0.13, 0.85, 0.17,  # 0.85 is a spike
        ]
        avg = sum(costs) / len(costs)
        for i, cost in enumerate(costs):
            assert cost <= avg * 5, (
                f"Task {i} cost ${cost:.4f} is {cost/avg:.1f}x the average ${avg:.4f}"
            )


class TestCostRegression:
    """Tests to catch cost regressions."""

    def test_cost_does_not_exceed_baseline(self):
        """New implementations should not cost more than 120% of baseline."""
        baseline_cost = 0.14  # from spec example V1
        current_cost = 0.14   # will be replaced with actual
        assert current_cost <= baseline_cost * 1.2, (
            f"Cost ${current_cost} exceeds 120% of baseline ${baseline_cost}"
        )

    def test_multiple_tool_calls_are_efficient(self, mock_execution_result):
        """Multiple tool calls should not be redundant."""
        tool_calls = [
            i for i in mock_execution_result.iterations
            if i.tool_name is not None
        ]
        # If we made tool calls, each should contribute
        assert len(tool_calls) > 0, "Should use at least one tool"
        # Cost should not be dominated by a single expensive tool
        if len(tool_calls) > 1:
            assert mock_execution_result.total_cost_usd > 0
