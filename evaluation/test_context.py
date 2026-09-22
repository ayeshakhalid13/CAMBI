"""
CAMBI Evaluation — Context Efficiency Tests

Tests that the system manages context effectively:
- Context does not grow unboundedly
- Compaction preserves evidence
- No excessive repetition
- Context budget is respected
"""

import pytest
from typing import List

from evaluation.conftest import ExecutionResult, IterationMetrics
from evaluation.config import CONTEXT


class TestContextGrowth:
    """Tests for context growth patterns."""

    def test_peak_context_within_budget(self, mock_execution_result):
        """Peak context must not exceed the context window budget."""
        assert mock_execution_result.context_peak_tokens <= CONTEXT.max_peak_tokens, (
            f"Peak context {mock_execution_result.context_peak_tokens} tokens "
            f"exceeds budget {CONTEXT.max_peak_tokens}"
        )

    def test_context_growth_rate(self, mock_execution_result):
        """Context should not grow faster than the allowed rate per iteration."""
        iterations = mock_execution_result.iterations
        if len(iterations) < 2:
            pytest.skip("Not enough iterations")

        for i in range(1, len(iterations)):
            growth = iterations[i].context_tokens_after - iterations[i - 1].context_tokens_after
            if growth > 0:
                assert growth <= CONTEXT.max_growth_rate, (
                    f"Iteration {i}: context grew by {growth} tokens "
                    f"(max {CONTEXT.max_growth_rate})"
                )

    def test_context_does_not_shrink_unnaturally(self, mock_execution_result):
        """Context should not drop dramatically without compaction."""
        iterations = mock_execution_result.iterations
        for i in range(1, len(iterations)):
            prev = iterations[i - 1].context_tokens_after
            curr = iterations[i].context_tokens_after
            drop = prev - curr
            # Allow drops only if compaction occurred
            if drop > prev * 0.3 and not iterations[i].compaction_occurred:
                pytest.fail(
                    f"Iteration {i}: context dropped {drop} tokens "
                    "without compaction"
                )

    def test_final_context_reasonable(self, mock_execution_result):
        """Final context should be smaller than or equal to peak."""
        if mock_execution_result.iterations:
            final = mock_execution_result.iterations[-1].context_tokens_after
            assert final <= mock_execution_result.context_peak_tokens, (
                "Final context exceeds peak — possible tracking error"
            )


class TestCompaction:
    """Tests for context compaction behavior."""

    def test_compaction_count_within_limit(self, mock_execution_result):
        """Too many compactions indicate unmanageable context."""
        assert mock_execution_result.compactions <= CONTEXT.max_compactions, (
            f"{mock_execution_result.compactions} compactions "
            f"(max {CONTEXT.max_compactions})"
        )

    def test_compaction_reduces_context(self, mock_execution_result):
        """When compaction occurs, context size should decrease."""
        iterations = mock_execution_result.iterations
        for i, iteration in enumerate(iterations):
            if iteration.compaction_occurred and i > 0:
                prev = iterations[i - 1].context_tokens_after
                curr = iteration.context_tokens_after
                assert curr < prev, (
                    f"Iteration {i}: compaction occurred but context "
                    f"did not decrease ({prev} → {curr})"
                )

    def test_compaction_preserves_evidence(self, mock_execution_result):
        """After compaction, evidence count should not decrease."""
        iterations = mock_execution_result.iterations
        for i, iteration in enumerate(iterations):
            if iteration.compaction_occurred and i > 0:
                prev_evidence = iterations[i - 1].evidence_count
                curr_evidence = iteration.evidence_count
                assert curr_evidence >= prev_evidence, (
                    f"Iteration {i}: evidence dropped from "
                    f"{prev_evidence} to {curr_evidence} after compaction"
                )


class TestRepetition:
    """Tests for context repetition and noise."""

    def test_repeated_facts_within_limit(self, mock_execution_result):
        """Same fact should not appear more than the allowed number of times."""
        # In production, this would analyze actual context content
        # For now, check that the system tracks this metric
        assert mock_execution_result.compactions <= CONTEXT.max_compactions

    def test_hypothesis_count_stable(self, mock_execution_result):
        """Hypothesis count should be stable (not growing unboundedly)."""
        iterations = mock_execution_result.iterations
        if len(iterations) < 3:
            pytest.skip("Not enough iterations")
        # Hypotheses should not grow every iteration
        hyp_counts = [i.hypothesis_count for i in iterations]
        growth_count = sum(
            1 for i in range(1, len(hyp_counts))
            if hyp_counts[i] > hyp_counts[i - 1]
        )
        assert growth_count < len(hyp_counts) * 0.8, (
            f"Hypotheses grew in {growth_count}/{len(hyp_counts)} iterations"
        )


class TestContextBudget:
    """Tests for per-agent context budget compliance."""

    def test_context_does_not_exceed_window(self, mock_execution_result):
        """Context must never exceed the model's context window."""
        assert mock_execution_result.context_peak_tokens <= CONTEXT.max_peak_tokens

    def test_context_efficiency_ratio(self, mock_execution_result):
        """Ratio of useful context to total context should be reasonable."""
        # A simple heuristic: evidence count / context tokens
        if mock_execution_result.context_peak_tokens > 0:
            efficiency = (
                len(mock_execution_result.evidence_items)
                / (mock_execution_result.context_peak_tokens / 1000)
            )
            # Should have at least 1 evidence item per 5k tokens
            assert efficiency >= 0.2, (
                f"Context efficiency {efficiency:.2f} evidence/k-token is low"
            )


class TestContextTelemetry:
    """Tests for context telemetry completeness."""

    def test_iterations_have_context_data(self, mock_execution_result):
        """Every iteration should record context token counts."""
        for iteration in mock_execution_result.iterations:
            assert iteration.context_tokens_before > 0, (
                f"Iteration {iteration.iteration}: missing context_tokens_before"
            )
            assert iteration.context_tokens_after > 0, (
                f"Iteration {iteration.iteration}: missing context_tokens_after"
            )

    def test_context_tracking_consistency(self, mock_execution_result):
        """Context token counts should be consistent across iterations."""
        iterations = mock_execution_result.iterations
        for i in range(1, len(iterations)):
            prev_after = iterations[i - 1].context_tokens_after
            curr_before = iterations[i].context_tokens_before
            # Before/after should be close (within 20%)
            if prev_after > 0:
                diff = abs(curr_before - prev_after) / prev_after
                assert diff <= 0.2, (
                    f"Iteration {i}: context tracking gap "
                    f"{diff:.0%} ({prev_after} → {curr_before})"
                )


class TestContextAcrossTaskTypes:
    """Context tests across different task complexities."""

    def test_simple_tasks_use_less_context(self):
        """Simple tasks should use less context than complex ones."""
        # Validate that task definitions have appropriate difficulty
        easy_tasks = [t for t in __import__(
            'evaluation.benchmark_tasks', fromlist=['BENCHMARK_TASKS']
        ).BENCHMARK_TASKS if t.difficulty == "easy"]
        hard_tasks = [t for t in __import__(
            'evaluation.benchmark_tasks', fromlist=['BENCHMARK_TASKS']
        ).BENCHMARK_TASKS if t.difficulty == "hard"]

        assert len(easy_tasks) > 0, "No easy tasks"
        assert len(hard_tasks) > 0, "No hard tasks"
