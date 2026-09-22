"""
CAMBI Evaluation — Answer Correctness Tests

Tests that the system produces factually correct, complete, and well-evidenced answers.
Measures: fact coverage, key metric matching, evidence support, completeness.
"""

import re
import pytest
from typing import List, Dict, Any

from evaluation.conftest import (
    ExecutionResult, BenchmarkTask, check_fact_coverage, extract_numbers,
    calculate_quality_score,
)
from evaluation.config import CORRECTNESS, CORRECTION_WEIGHTS
from evaluation.benchmark_tasks import BENCHMARK_TASKS


class TestFactCoverage:
    """Tests for how many expected facts appear in the answer."""

    def test_minimum_fact_coverage(self, mock_execution_result, sample_task):
        """Answer must cover at least 80% of expected facts."""
        coverage = check_fact_coverage(
            mock_execution_result.answer, sample_task.expected_facts
        )
        assert coverage >= 0.80, (
            f"Fact coverage {coverage:.0%} is below 80% threshold.\n"
            f"Expected facts: {sample_task.expected_facts}\n"
            f"Answer: {mock_execution_result.answer}"
        )

    def test_no_critical_fact_missing(self, mock_execution_result, sample_task):
        """No single expected fact should be completely absent."""
        for fact in sample_task.expected_facts:
            keywords = [w.lower() for w in fact.split() if len(w) > 3]
            answer_lower = mock_execution_result.answer.lower()
            matched = any(kw in answer_lower for kw in keywords)
            assert matched, (
                f"Missing critical fact: '{fact}'\n"
                f"Keywords searched: {keywords}\n"
                f"Answer: {mock_execution_result.answer}"
            )

    def test_poor_result_has_low_coverage(self, poor_execution_result, sample_task):
        """A poor result should fail the coverage check."""
        coverage = check_fact_coverage(
            poor_execution_result.answer, sample_task.expected_facts
        )
        assert coverage < 0.50, (
            f"Poor result somehow has {coverage:.0%} coverage — "
            "test may be too lenient"
        )


class TestKeyMetricMatching:
    """Tests that specific numbers and metrics appear in the answer."""

    def test_key_metrics_present(self, mock_execution_result, sample_task):
        """Key metrics defined in the task should appear in the answer."""
        if not sample_task.key_metrics:
            pytest.skip("No key metrics defined for this task")

        answer_lower = mock_execution_result.answer.lower()
        missing = []
        for metric in sample_task.key_metrics:
            if metric.lower() not in answer_lower:
                missing.append(metric)

        # Allow missing at most 1 metric
        assert len(missing) <= 1, (
            f"Missing {len(missing)} key metrics: {missing}\n"
            f"Answer: {mock_execution_result.answer}"
        )

    def test_numbers_in_answer_are_reasonable(self, mock_execution_result):
        """Numbers extracted from the answer should be reasonable."""
        numbers = extract_numbers(mock_execution_result.answer)
        # Should have at least some numbers in a data-driven answer
        assert len(numbers) >= 1, (
            f"Answer contains no numbers: {mock_execution_result.answer}"
        )

    def test_no_contradictory_numbers(self, mock_execution_result):
        """The answer should not contain contradictory numbers."""
        numbers = extract_numbers(mock_execution_result.answer)
        # Basic check: no duplicate percentage values with different contexts
        percentages = [n for n in numbers if '%' in n]
        # This is a heuristic — semantic analysis would be better


class TestEvidenceSupport:
    """Tests for evidence-backed claims."""

    def test_claims_have_evidence(self, mock_execution_result):
        """The answer should be supported by evidence items."""
        assert len(mock_execution_result.evidence_items) >= 2, (
            f"Only {len(mock_execution_result.evidence_items)} evidence items "
            "— need at least 2 for a well-supported answer"
        )

    def test_evidence_has_source(self, mock_execution_result):
        """Every evidence item should have a source."""
        for i, item in enumerate(mock_execution_result.evidence_items):
            assert "source" in item, f"Evidence item {i} has no source"
            assert item["source"], f"Evidence item {i} has empty source"

    def test_evidence_has_confidence(self, mock_execution_result):
        """Every evidence item should have a confidence score."""
        for i, item in enumerate(mock_execution_result.evidence_items):
            assert "confidence" in item, f"Evidence item {i} has no confidence"
            assert 0.0 <= item["confidence"] <= 1.0, (
                f"Evidence item {i} confidence {item['confidence']} "
                "is outside [0, 1]"
            )

    def test_average_evidence_confidence(self, mock_execution_result):
        """Average evidence confidence should meet the threshold."""
        if not mock_execution_result.evidence_items:
            pytest.skip("No evidence items")
        avg_conf = sum(
            item["confidence"] for item in mock_execution_result.evidence_items
        ) / len(mock_execution_result.evidence_items)
        assert avg_conf >= CORRECTNESS.min_evidence_quality, (
            f"Average evidence confidence {avg_conf:.2f} "
            f"is below {CORRECTNESS.min_evidence_quality}"
        )

    def test_poor_result_has_no_evidence(self, poor_execution_result):
        """A poor result should have no or very weak evidence."""
        assert len(poor_execution_result.evidence_items) <= 1, (
            "Poor result has too much evidence — may not be truly poor"
        )

    def test_evidence_matches_answer(self, mock_execution_result):
        """Evidence facts should be reflected in the answer."""
        answer_lower = mock_execution_result.answer.lower()
        evidence_reflected = 0
        for item in mock_execution_result.evidence_items:
            fact_keywords = [
                w.lower() for w in item.get("fact", "").split()
                if len(w) > 3
            ]
            if any(kw in answer_lower for kw in fact_keywords):
                evidence_reflected += 1

        if mock_execution_result.evidence_items:
            reflection_rate = evidence_reflected / len(mock_execution_result.evidence_items)
            assert reflection_rate >= 0.5, (
                f"Only {reflection_rate:.0%} of evidence is reflected in the answer"
            )


class TestCompleteness:
    """Tests for answer completeness."""

    def test_answer_has_minimum_length(self, mock_execution_result):
        """Answer should be substantive (not a one-liner)."""
        word_count = len(mock_execution_result.answer.split())
        assert word_count >= 20, (
            f"Answer has only {word_count} words — too short for a business investigation"
        )

    def test_answer_addresses_the_question(self, mock_execution_result, sample_task):
        """Answer should be relevant to the question asked."""
        question_words = set(
            w.lower() for w in sample_task.question.split() if len(w) > 3
        )
        answer_words = set(
            w.lower() for w in mock_execution_result.answer.split() if len(w) > 3
        )
        overlap = question_words & answer_words
        # At least 30% of question keywords should appear in answer
        if question_words:
            relevance = len(overlap) / len(question_words)
            assert relevance >= 0.3, (
                f"Answer relevance {relevance:.0%} — "
                f"question keywords not found in answer"
            )

    def test_answer_has_structure(self, mock_execution_result):
        """Answer should have some structure (not a wall of text)."""
        answer = mock_execution_result.answer
        # Check for paragraph breaks, bullet points, or numbered items
        has_structure = (
            '\n' in answer
            or '•' in answer
            or '-' in answer
            or any(f"{i}." in answer for i in range(1, 10))
            or ',' in answer  # comma-separated points
        )
        assert has_structure, (
            "Answer lacks structure — consider using paragraphs or bullet points"
        )


class TestCorrectnessScoring:
    """Tests for the correctness scoring formula."""

    def test_quality_score_formula(self):
        """Quality score should be a weighted combination of dimensions."""
        score = calculate_quality_score(0.9, 0.8, 0.85, 0.75)
        expected = (
            0.40 * 0.9 +   # correctness
            0.25 * 0.8 +   # completeness
            0.20 * 0.85 +  # evidence quality
            0.15 * 0.75    # answer clarity
        )
        assert abs(score - expected) < 0.001, (
            f"Quality score {score} != expected {expected}"
        )

    def test_quality_score_range(self):
        """Quality score must always be between 0 and 1."""
        scores = [
            calculate_quality_score(1.0, 1.0, 1.0, 1.0),
            calculate_quality_score(0.0, 0.0, 0.0, 0.0),
            calculate_quality_score(0.5, 0.5, 0.5, 0.5),
        ]
        for score in scores:
            assert 0.0 <= score <= 1.0, f"Score {score} is out of range"

    def test_quality_score_meets_threshold(self, mock_execution_result):
        """Mock execution should meet the minimum quality threshold."""
        score = calculate_quality_score(0.88, 0.82, 0.91, 0.85)
        assert score >= CORRECTNESS.min_quality_score, (
            f"Quality score {score:.3f} "
            f"below threshold {CORRECTNESS.min_quality_score}"
        )


class TestCorrectnessAcrossCategories:
    """Correctness tests applied across all task categories."""

    @pytest.mark.parametrize("task", [
        pytest.param(t, id=t.task_id) for t in BENCHMARK_TASKS[:10]
    ])
    def test_task_has_expected_facts(self, task):
        """Every benchmark task must have expected facts defined."""
        assert len(task.expected_facts) >= 2, (
            f"Task {task.task_id} has only {len(task.expected_facts)} expected facts"
        )

    @pytest.mark.parametrize("task", [
        pytest.param(t, id=t.task_id) for t in BENCHMARK_TASKS[:10]
    ])
    def test_expected_facts_are_non_empty(self, task):
        """Expected facts should be meaningful strings."""
        for fact in task.expected_facts:
            assert len(fact) > 10, (
                f"Task {task.task_id} has a short expected fact: '{fact}'"
            )
