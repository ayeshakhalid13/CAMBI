"""
CAMBI Telemetry — records execution metrics.
"""

import json
import time
import sqlite3
from typing import List, Optional
from app.context.schemas import IterationMetrics, ExecutionMetrics, ContextSnapshot
from app.database import get_db


class TelemetryLogger:
    def __init__(self, execution_id: str, task_id: str):
        self.execution_id = execution_id
        self.task_id = task_id
        self.start_time = time.time()
        self.iterations: List[IterationMetrics] = []
        self.total_tool_calls = 0
        self.total_tokens = 0
        self.total_cost_usd = 0.0
        self._current_iteration: Optional[IterationMetrics] = None

    def start_iteration(self, iteration: int, context_tokens: int):
        self._current_iteration = IterationMetrics(
            iteration=iteration,
            context_tokens_before=context_tokens,
            context_tokens_after=context_tokens,
        )

    def record_tool_call(self, tool_name: str, latency_ms: float):
        if self._current_iteration:
            self._current_iteration.tool_name = tool_name
            self._current_iteration.tool_latency_ms = latency_ms
        self.total_tool_calls += 1

    def end_iteration(self, context_tokens: int, hypothesis_count: int, evidence_count: int):
        if self._current_iteration:
            self._current_iteration.context_tokens_after = context_tokens
            self._current_iteration.hypothesis_count = hypothesis_count
            self._current_iteration.evidence_count = evidence_count
            self.iterations.append(self._current_iteration)
            self._current_iteration = None

    def record_compaction(self, snapshot: ContextSnapshot):
        if self.iterations:
            self.iterations[-1].compaction_occurred = True

    def add_tokens(self, tokens: int):
        self.total_tokens += tokens

    def add_cost(self, cost: float):
        self.total_cost_usd += cost

    def record_context_event(self, event_type: str, snapshot: ContextSnapshot):
        with get_db() as conn:
            conn.execute(
                "INSERT INTO context_events "
                "(id, execution_id, iteration, event_type, tokens_before, tokens_after, compaction_occurred) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    f"ctx_{self.execution_id}_{snapshot.iteration}",
                    self.execution_id,
                    snapshot.iteration,
                    event_type,
                    snapshot.tokens_before,
                    snapshot.tokens_after,
                    int(snapshot.compaction_occurred),
                ),
            )

    def finalize(self, result: dict = None):
        elapsed_ms = (time.time() - self.start_time) * 1000
        with get_db() as conn:
            conn.execute(
                "UPDATE executions SET "
                "status = ?, total_iterations = ?, total_tool_calls = ?, "
                "total_latency_ms = ?, total_tokens = ?, total_cost_usd = ? "
                "WHERE id = ?",
                (
                    result.get("status", "completed"),
                    len(self.iterations),
                    self.total_tool_calls,
                    elapsed_ms,
                    self.total_tokens,
                    self.total_cost_usd,
                    self.execution_id,
                ),
            )

    def get_metrics(self) -> ExecutionMetrics:
        return ExecutionMetrics(
            task_id=self.task_id,
            execution_id=self.execution_id,
            total_iterations=len(self.iterations),
            total_tool_calls=self.total_tool_calls,
            total_latency_ms=(time.time() - self.start_time) * 1000,
            total_tokens=self.total_tokens,
            total_cost_usd=self.total_cost_usd,
            iterations=self.iterations,
        )

    def summary(self) -> str:
        metrics = self.get_metrics()
        return (
            f"Execution {self.execution_id}: "
            f"{metrics.total_iterations} iterations, "
            f"{metrics.total_tool_calls} tool calls, "
            f"{metrics.total_tokens} tokens, "
            f"${metrics.total_cost_usd:.4f}, "
            f"{metrics.total_latency_ms:.0f}ms"
        )
