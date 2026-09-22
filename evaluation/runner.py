"""
CAMBI Benchmark Runner — executes all tasks and produces evaluation reports.

Usage:
    python -m evaluation.runner                    # run all tasks
    python -m evaluation.runner --category revenue  # run specific category
    python -m evaluation.runner --task bench_001    # run single task
    python -m evaluation.runner --report            # generate report only
"""

import json
import time
import sqlite3
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from argparse import ArgumentParser

from evaluation.config import (
    LATENCY, COST, CORRECTNESS, CONTEXT, ACCURACY, PASS,
)
from evaluation.benchmark_tasks import (
    BENCHMARK_TASKS, BenchmarkTask,
    get_tasks_by_category, get_task_by_id,
)
from evaluation.conftest import (
    ExecutionResult, EvaluationResult, IterationMetrics,
    calculate_quality_score, check_fact_coverage,
)


# ── Scoring Functions ──────────────────────────────────────────────

def score_correctness(answer: str, task: BenchmarkTask) -> float:
    """Score factual correctness based on expected facts."""
    coverage = check_fact_coverage(answer, task.expected_facts)
    return coverage


def score_completeness(answer: str, task: BenchmarkTask) -> float:
    """Score completeness based on coverage of expected facts."""
    coverage = check_fact_coverage(answer, task.expected_facts)
    # Bonus for covering all facts
    if coverage >= 0.95:
        return min(1.0, coverage + 0.05)
    return coverage


def score_evidence_quality(evidence_items: List[Dict]) -> float:
    """Score evidence quality based on count and confidence."""
    if not evidence_items:
        return 0.0
    avg_conf = sum(e.get("confidence", 0) for e in evidence_items) / len(evidence_items)
    count_bonus = min(0.2, len(evidence_items) * 0.05)
    return min(1.0, avg_conf + count_bonus)


def score_answer_clarity(answer: str) -> float:
    """Score answer clarity based on structure and length."""
    score = 0.0
    word_count = len(answer.split())
    # Length
    if word_count >= 50:
        score += 0.3
    elif word_count >= 20:
        score += 0.2
    else:
        score += 0.1
    # Structure
    if '\n' in answer or '•' in answer:
        score += 0.2
    if any(f"{i}." in answer for i in range(1, 10)):
        score += 0.1
    # Contains numbers (data-driven)
    import re
    if re.search(r'\d', answer):
        score += 0.2
    # Contains causal language
    causal_words = ['because', 'due to', 'caused', 'result', 'impact', 'therefore']
    if any(w in answer.lower() for w in causal_words):
        score += 0.2
    return min(1.0, score)


def evaluate_execution(
    result: ExecutionResult,
    task: BenchmarkTask,
) -> EvaluationResult:
    """Produce a full evaluation of an execution result."""
    correctness = score_correctness(result.answer, task)
    completeness = score_completeness(result.answer, task)
    evidence_quality = score_evidence_quality(result.evidence_items)
    answer_clarity = score_answer_clarity(result.answer)

    quality_score = calculate_quality_score(
        correctness, completeness, evidence_quality, answer_clarity
    )

    latency_pass = (result.total_latency_ms / 1000) <= LATENCY.single_task_max
    cost_pass = result.total_cost_usd <= COST.single_task_max

    overall_pass = (
        quality_score >= CORRECTNESS.min_quality_score
        and latency_pass
        and cost_pass
    )

    return EvaluationResult(
        task_id=result.task_id,
        correctness=correctness,
        completeness=completeness,
        evidence_quality=evidence_quality,
        answer_clarity=answer_clarity,
        quality_score=quality_score,
        latency_pass=latency_pass,
        cost_pass=cost_pass,
        overall_pass=overall_pass,
        details={
            "total_iterations": result.total_iterations,
            "total_tool_calls": result.total_tool_calls,
            "total_latency_ms": result.total_latency_ms,
            "total_tokens": result.total_tokens,
            "total_cost_usd": result.total_cost_usd,
            "evidence_count": len(result.evidence_items),
            "confidence": result.confidence,
        },
    )


# ── Report Generation ──────────────────────────────────────────────

def generate_report(evaluations: List[EvaluationResult]) -> Dict[str, Any]:
    """Generate a summary report from evaluation results."""
    if not evaluations:
        return {"error": "No evaluations to report"}

    total = len(evaluations)
    passed = sum(1 for e in evaluations if e.overall_pass)
    latency_passed = sum(1 for e in evaluations if e.latency_pass)
    cost_passed = sum(1 for e in evaluations if e.cost_pass)

    avg_quality = sum(e.quality_score for e in evaluations) / total
    avg_correctness = sum(e.correctness for e in evaluations) / total
    avg_completeness = sum(e.completeness for e in evaluations) / total
    avg_evidence = sum(e.evidence_quality for e in evaluations) / total

    # Per-task details
    task_details = []
    for e in evaluations:
        task_details.append({
            "task_id": e.task_id,
            "quality_score": round(e.quality_score, 3),
            "correctness": round(e.correctness, 3),
            "completeness": round(e.completeness, 3),
            "evidence_quality": round(e.evidence_quality, 3),
            "latency_pass": e.latency_pass,
            "cost_pass": e.cost_pass,
            "overall_pass": e.overall_pass,
        })

    # Pass/fail assessment
    pass_rate = passed / total
    assessment = "PASS" if pass_rate >= PASS.min_pass_rate else "FAIL"

    return {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_tasks": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(pass_rate, 3),
            "assessment": assessment,
        },
        "metrics": {
            "avg_quality_score": round(avg_quality, 3),
            "avg_correctness": round(avg_correctness, 3),
            "avg_completeness": round(avg_completeness, 3),
            "avg_evidence_quality": round(avg_evidence, 3),
            "latency_pass_rate": round(latency_passed / total, 3),
            "cost_pass_rate": round(cost_passed / total, 3),
        },
        "thresholds": {
            "min_quality_score": CORRECTNESS.min_quality_score,
            "latency_max": LATENCY.single_task_max,
            "cost_max": COST.single_task_max,
            "min_pass_rate": PASS.min_pass_rate,
        },
        "task_details": task_details,
        "failures": [
            e.task_id for e in evaluations if not e.overall_pass
        ],
    }


def print_report(report: Dict[str, Any]):
    """Print a human-readable report to stdout."""
    print("\n" + "=" * 70)
    print("  CAMBI BENCHMARK REPORT")
    print("=" * 70)

    s = report["summary"]
    m = report["metrics"]

    print(f"\n  Assessment:        {s['assessment']}")
    print(f"  Pass Rate:         {s['pass_rate']:.0%} ({s['passed']}/{s['total_tasks']})")
    print(f"  Avg Quality:       {m['avg_quality_score']:.1%}")
    print(f"  Avg Correctness:   {m['avg_correctness']:.1%}")
    print(f"  Avg Completeness:  {m['avg_completeness']:.1%}")
    print(f"  Avg Evidence:      {m['avg_evidence_quality']:.1%}")
    print(f"  Latency Pass:      {m['latency_pass_rate']:.0%}")
    print(f"  Cost Pass:         {m['cost_pass_rate']:.0%}")

    if report["failures"]:
        print(f"\n  Failed Tasks:      {', '.join(report['failures'])}")

    print("\n" + "-" * 70)
    print("  Task Details:")
    print("-" * 70)
    for task in report["task_details"]:
        status = "PASS" if task["overall_pass"] else "FAIL"
        print(
            f"  {task['task_id']:12s} | "
            f"Q: {task['quality_score']:.2f} | "
            f"C: {task['correctness']:.2f} | "
            f"E: {task['evidence_quality']:.2f} | "
            f"L: {'OK' if task['latency_pass'] else '!!'} | "
            f"${'OK' if task['cost_pass'] else '!!'} | "
            f"{status}"
        )

    print("\n" + "=" * 70)


# ── Runner ─────────────────────────────────────────────────────────

def run_benchmark(
    tasks: Optional[List[BenchmarkTask]] = None,
    execute_fn=None,
) -> List[EvaluationResult]:
    """Run the benchmark against provided or all tasks."""
    if tasks is None:
        tasks = BENCHMARK_TASKS

    results = []
    for task in tasks:
        start_time = time.time()
        # In production, this calls the actual CAMBI system
        # For testing, use the execute_fn callback or return mock
        if execute_fn:
            execution = execute_fn(task)
        else:
            # Mock execution for testing the eval framework itself
            execution = _mock_execute(task)
        elapsed = (time.time() - start_time) * 1000
        execution.total_latency_ms = elapsed

        evaluation = evaluate_execution(execution, task)
        results.append(evaluation)

    return results


def _mock_execute(task: BenchmarkTask) -> ExecutionResult:
    """Mock execution for testing the evaluation framework."""
    # Simulate a reasonable execution
    answer_parts = []
    for fact in task.expected_facts:
        answer_parts.append(fact + ".")
    answer = " ".join(answer_parts)

    evidence = []
    for i, fact in enumerate(task.expected_facts):
        evidence.append({
            "fact": fact,
            "source": task.data_hint or "database",
            "confidence": 0.85 + (i * 0.03),
        })

    return ExecutionResult(
        task_id=task.task_id,
        question=task.question,
        answer=answer,
        evidence_items=evidence,
        confidence=0.88,
        total_iterations=7,
        total_tool_calls=5,
        total_latency_ms=15000.0,
        total_tokens=12000,
        total_cost_usd=0.12,
        iterations=[],
        plan_steps=[],
        compactions=1,
        context_peak_tokens=9000,
    )


def save_report(report: Dict[str, Any], path: str = "benchmark_report.json"):
    """Save report to JSON file."""
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nReport saved to {path}")


# ── CLI ────────────────────────────────────────────────────────────

def main():
    parser = ArgumentParser(description="CAMBI Benchmark Runner")
    parser.add_argument("--category", type=str, help="Run tasks of a specific category")
    parser.add_argument("--task", type=str, help="Run a single task by ID")
    parser.add_argument("--report", action="store_true", help="Generate report only")
    parser.add_argument("--output", type=str, default="benchmark_report.json",
                        help="Output file for the report")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    args = parser.parse_args()

    # Select tasks
    if args.task:
        task = get_task_by_id(args.task)
        if not task:
            print(f"Task {args.task} not found")
            return
        tasks = [task]
    elif args.category:
        tasks = get_tasks_by_category(args.category)
        if not tasks:
            print(f"No tasks found for category '{args.category}'")
            return
    else:
        tasks = BENCHMARK_TASKS

    print(f"Running benchmark: {len(tasks)} tasks")

    # Run
    results = run_benchmark(tasks)
    report = generate_report(results)

    # Output
    print_report(report)
    save_report(report, args.output)

    # Exit code
    if report["summary"]["assessment"] == "FAIL":
        exit(1)


if __name__ == "__main__":
    main()
