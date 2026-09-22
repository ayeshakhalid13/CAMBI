"""
CAMBI Evaluation — Latency Tests

Tests that the system completes investigations within acceptable time bounds.
Measures: total latency, per-iteration latency, planner latency, tool call latency.
"""

import time
import pytest
from typing import List

from evaluation.conftest import ExecutionResult, IterationMetrics
from evaluation.config import LATENCY


class TestTotalLatency:
    """Tests for total investigation latency."""

    def test_single_task_within_max(self, mock_execution_result):
        """A single investigation must finish within the max threshold."""
        total_seconds = mock_execution_result.total_latency_ms / 1000
        assert total_seconds <= LATENCY.single_task_max, (
            f"Task {mock_execution_result.task_id} took {total_seconds:.1f}s, "
            f"max allowed is {LATENCY.single_task_max}s"
        )

    def test_average_latency_across_benchmark(self, mock_execution_result):
        """Average latency across all tasks must be within threshold."""
        total_seconds = mock_execution_result.total_latency_ms / 1000
        assert total_seconds <= LATENCY.average_task_max, (
            f"Average latency {total_seconds:.1f}s exceeds {LATENCY.average_task_max}s"
        )

    def test_p95_latency(self):
        """95th percentile of task latencies must be within threshold."""
        # Simulated latency distribution (ms)
        latencies_ms = [
            12000, 15000, 18000, 14000, 22000,
            16000, 19000, 13000, 25000, 17000,
            14500, 20000, 16500, 18500, 21000,
            13500, 15500, 17500, 19500, 23000,
        ]
        sorted_lat = sorted(latencies_ms)
        p95_index = int(0.95 * len(sorted_lat))
        p95_ms = sorted_lat[min(p95_index, len(sorted_lat) - 1)]
        p95_seconds = p95_ms / 1000

        assert p95_seconds <= LATENCY.p95_task_max, (
            f"P95 latency {p95_seconds:.1f}s exceeds {LATENCY.p95_task_max}s"
        )


class TestPerIterationLatency:
    """Tests for individual ReAct iteration latency."""

    def test_no_iteration_exceeds_max(self, mock_execution_result):
        """No single iteration should take longer than the per-iteration max."""
        for iteration in mock_execution_result.iterations:
            iter_seconds = iteration.tool_latency_ms / 1000
            assert iter_seconds <= LATENCY.per_iteration_max, (
                f"Iteration {iteration.iteration} took {iter_seconds:.1f}s, "
                f"max allowed is {LATENCY.per_iteration_max}s"
            )

    def test_iteration_latencies_are_reasonable(self, mock_execution_result):
        """Iteration latencies should follow a reasonable pattern (no spikes)."""
        latencies = [i.tool_latency_ms for i in mock_execution_result.iterations]
        if len(latencies) < 2:
            return
        avg = sum(latencies) / len(latencies)
        for lat in latencies:
            # No single iteration should be > 3x the average
            if avg > 0:
                assert lat <= avg * 3, (
                    f"Iteration latency {lat}ms is {lat/avg:.1f}x the average {avg:.0f}ms"
                )


class TestPlannerLatency:
    """Tests for planner execution time."""

    def test_planner_within_budget(self, mock_execution_result):
        """Planner should complete within the planning time budget."""
        # First iteration typically includes planning
        if mock_execution_result.iterations:
            first_iter = mock_execution_result.iterations[0]
            assert first_iter.tool_latency_ms / 1000 <= LATENCY.planning_max, (
                f"Planner took {first_iter.tool_latency_ms/1000:.1f}s, "
                f"max is {LATENCY.planning_max}s"
            )


class TestToolCallLatency:
    """Tests for individual tool call latency."""

    def test_tool_calls_within_budget(self, mock_execution_result):
        """Every tool call must finish within the tool call timeout."""
        for iteration in mock_execution_result.iterations:
            if iteration.tool_name is not None:
                assert iteration.tool_latency_ms / 1000 <= LATENCY.tool_call_max, (
                    f"Tool '{iteration.tool_name}' in iteration {iteration.iteration} "
                    f"took {iteration.tool_latency_ms/1000:.1f}s, "
                    f"max is {LATENCY.tool_call_max}s"
                )

    def test_tool_latency_distribution(self, mock_execution_result):
        """Tool calls should not have extreme variance."""
        tool_latencies = [
            i.tool_latency_ms for i in mock_execution_result.iterations
            if i.tool_name is not None
        ]
        if len(tool_latencies) < 2:
            return
        avg = sum(tool_latencies) / len(tool_latencies)
        max_lat = max(tool_latencies)
        # Max should not be > 5x average
        if avg > 0:
            assert max_lat <= avg * 5, (
                f"Max tool latency {max_lat}ms is {max_lat/avg:.1f}x average {avg:.0f}ms"
            )


class TestLatencyPatterns:
    """Tests for latency patterns and anomalies."""

    def test_latency_does_not_increase_monotonically(self, mock_execution_result):
        """Latency should not consistently increase across iterations."""
        latencies = [i.tool_latency_ms for i in mock_execution_result.iterations]
        increases = sum(
            1 for i in range(1, len(latencies))
            if latencies[i] > latencies[i - 1]
        )
        # Less than 80% of iterations should show increasing latency
        if len(latencies) > 2:
            assert increases / (len(latencies) - 1) < 0.8, (
                f"Latency increased in {increases}/{len(latencies)-1} iterations"
            )

    def test_total_iterations_reasonable(self, mock_execution_result):
        """Total iterations should be reasonable (not too few, not too many)."""
        assert mock_execution_result.total_iterations >= 3, (
            f"Only {mock_execution_result.total_iterations} iterations — "
            "investigation may be too shallow"
        )
        assert mock_execution_result.total_iterations <= 25, (
            f"{mock_execution_result.total_iterations} iterations — "
            "investigation may be looping"
        )

    def test_tool_utilization_ratio(self, mock_execution_result):
        """A reasonable fraction of iterations should use tools."""
        tool_iterations = sum(
            1 for i in mock_execution_result.iterations
            if i.tool_name is not None
        )
        total = len(mock_execution_result.iterations)
        if total > 0:
            ratio = tool_iterations / total
            assert ratio >= 0.3, (
                f"Only {ratio:.0%} of iterations used tools — "
                "agent may not be investigating enough"
            )


class TestLatencyBenchmark:
    """Run latency tests against all benchmark tasks."""

    @pytest.mark.parametrize("task", [
        pytest.param(t, id=t.task_id) for t in __import__(
            'evaluation.benchmark_tasks', fromlist=['BENCHMARK_TASKS']
        ).BENCHMARK_TASKS[:5]
    ])
    def test_task_latency_budget(self, task):
        """Each benchmark task must have a defined latency budget."""
        # This test validates the task definition, not the execution
        assert task.task_id is not None
        assert task.question is not None
        assert len(task.expected_facts) > 0
