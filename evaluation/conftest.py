"""
CAMBI Evaluation — pytest fixtures and shared test infrastructure.
"""

import json
import time
import sqlite3
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from unittest.mock import MagicMock

import pytest

from evaluation.config import (
    LATENCY, COST, CORRECTNESS, CORRECTION_WEIGHTS,
    CONTEXT, ACCURACY, PASS,
    CorrectnessWeights,
)
from evaluation.benchmark_tasks import BENCHMARK_TASKS, BenchmarkTask


# ── Result Containers ──────────────────────────────────────────────

@dataclass
class IterationMetrics:
    iteration: int
    tool_name: Optional[str]
    tool_latency_ms: float
    context_tokens_before: int
    context_tokens_after: int
    compaction_occurred: bool
    hypothesis_count: int
    evidence_count: int


@dataclass
class ExecutionResult:
    task_id: str
    question: str
    answer: str
    evidence_items: List[Dict[str, Any]]
    confidence: float
    total_iterations: int
    total_tool_calls: int
    total_latency_ms: float
    total_tokens: int
    total_cost_usd: float
    iterations: List[IterationMetrics] = field(default_factory=list)
    plan_steps: List[str] = field(default_factory=list)
    compactions: int = 0
    context_peak_tokens: int = 0


@dataclass
class EvaluationResult:
    task_id: str
    correctness: float
    completeness: float
    evidence_quality: float
    answer_clarity: float
    quality_score: float
    latency_pass: bool
    cost_pass: bool
    overall_pass: bool
    details: Dict[str, Any] = field(default_factory=dict)


# ── Fixtures ───────────────────────────────────────────────────────

@pytest.fixture
def sample_task() -> BenchmarkTask:
    """A single medium-difficulty task for unit tests."""
    return BENCHMARK_TASKS[0]


@pytest.fixture
def all_tasks() -> List[BenchmarkTask]:
    """All 30 benchmark tasks."""
    return BENCHMARK_TASKS


@pytest.fixture
def easy_tasks() -> List[BenchmarkTask]:
    return [t for t in BENCHMARK_TASKS if t.difficulty == "easy"]


@pytest.fixture
def hard_tasks() -> List[BenchmarkTask]:
    return [t for t in BENCHMARK_TASKS if t.difficulty == "hard"]


@pytest.fixture
def latency_thresholds():
    return LATENCY


@pytest.fixture
def cost_thresholds():
    return COST


@pytest.fixture
def correctness_thresholds():
    return CORRECTNESS


@pytest.fixture
def context_thresholds():
    return CONTEXT


@pytest.fixture
def accuracy_thresholds():
    return ACCURACY


@pytest.fixture
def pass_criteria():
    return PASS


@pytest.fixture
def mock_execution_result(sample_task) -> ExecutionResult:
    """A mock execution result for testing the evaluator."""
    return ExecutionResult(
        task_id=sample_task.task_id,
        question=sample_task.question,
        answer=(
            "Total revenue declined by approximately 18% in August. "
            "Product A was responsible for the majority of the decline. "
            "Product A had a 12-day stockout period during August, "
            "which directly impacted sales volume."
        ),
        evidence_items=[
            {
                "fact": "August revenue was $820K vs $1M in July (18% decline)",
                "source": "sales_database",
                "confidence": 0.95,
            },
            {
                "fact": "Product A sales dropped 41% month-over-month",
                "source": "sales_database",
                "confidence": 0.93,
            },
            {
                "fact": "Product A was out of stock for 12 days in August",
                "source": "inventory_database",
                "confidence": 0.97,
            },
        ],
        confidence=0.91,
        total_iterations=7,
        total_tool_calls=5,
        total_latency_ms=18500.0,
        total_tokens=14200,
        total_cost_usd=0.14,
        iterations=[
            IterationMetrics(1, "database", 1200, 2000, 3500, False, 1, 0),
            IterationMetrics(2, "database", 980, 3500, 5100, False, 2, 1),
            IterationMetrics(3, "analysis", 2100, 5100, 6800, False, 3, 2),
            IterationMetrics(4, "database", 1100, 6800, 8200, False, 3, 3),
            IterationMetrics(5, "database", 890, 8200, 7500, True, 3, 3),
            IterationMetrics(6, None, 0, 7500, 8000, False, 3, 3),
            IterationMetrics(7, None, 0, 8000, 8200, False, 3, 3),
        ],
        plan_steps=[
            "Compare August vs July revenue",
            "Identify products with largest decline",
            "Investigate Product A specifically",
            "Check inventory data for Product A",
            "Synthesize findings into conclusion",
        ],
        compactions=1,
        context_peak_tokens=8200,
    )


@pytest.fixture
def poor_execution_result(sample_task) -> ExecutionResult:
    """A mock execution with poor results for negative testing."""
    return ExecutionResult(
        task_id=sample_task.task_id,
        question=sample_task.question,
        answer="Revenue went down.",
        evidence_items=[],
        confidence=0.30,
        total_iterations=2,
        total_tool_calls=1,
        total_latency_ms=5000.0,
        total_tokens=3000,
        total_cost_usd=0.03,
        iterations=[
            IterationMetrics(1, "database", 3000, 1000, 2500, False, 0, 0),
            IterationMetrics(2, None, 0, 2500, 2800, False, 0, 0),
        ],
        plan_steps=["Get revenue data"],
        compactions=0,
        context_peak_tokens=2800,
    )


@pytest.fixture
def mock_evaluation_result(sample_task) -> EvaluationResult:
    """A mock evaluation result."""
    return EvaluationResult(
        task_id=sample_task.task_id,
        correctness=0.88,
        completeness=0.82,
        evidence_quality=0.91,
        answer_clarity=0.85,
        quality_score=0.864,
        latency_pass=True,
        cost_pass=True,
        overall_pass=True,
    )


# ── Helpers ────────────────────────────────────────────────────────

def calculate_quality_score(
    correctness: float,
    completeness: float,
    evidence_quality: float,
    answer_clarity: float,
) -> float:
    """Calculate weighted quality score."""
    w = CORRECTION_WEIGHTS
    return (
        w.correctness * correctness
        + w.completeness * completeness
        + w.evidence_quality * evidence_quality
        + w.answer_clarity * answer_clarity
    )


def check_fact_coverage(answer: str, expected_facts: List[str]) -> float:
    """Check what fraction of expected facts are mentioned in the answer."""
    if not expected_facts:
        return 1.0
    covered = 0
    for fact in expected_facts:
        # Simple keyword matching — can be enhanced with semantic similarity
        keywords = [w.lower() for w in fact.split() if len(w) > 3]
        answer_lower = answer.lower()
        if any(kw in answer_lower for kw in keywords):
            covered += 1
    return covered / len(expected_facts)


def extract_numbers(text: str) -> List[str]:
    """Extract numbers and percentages from text."""
    import re
    return re.findall(r'\d+\.?\d*%?|\$[\d,]+\.?\d*[KMB]?|\d+[xX]', text)
