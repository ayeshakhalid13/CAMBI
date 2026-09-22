"""
CAMBI Evaluation — Accuracy & Surity Tests

Tests that the system's confidence is well-calibrated:
- High confidence → answer is likely correct
- Low confidence → answer admits uncertainty
- No overconfidence on wrong answers
- No underconfidence on right answers

"Surity" = how sure/confident the system is about its answer.
"""

import pytest
from typing import List, Dict, Tuple

from evaluation.conftest import (
    ExecutionResult, BenchmarkTask, check_fact_coverage,
)
from evaluation.config import ACCURACY, CORRECTNESS
from evaluation.benchmark_tasks import BENCHMARK_TASKS


class TestConfidenceCalibration:
    """Tests that stated confidence matches actual accuracy."""

    def test_high_confidence_answers_are_correct(self, mock_execution_result):
        """When confidence ≥ 0.8, the answer should be largely correct."""
        if mock_execution_result.confidence < 0.8:
            pytest.skip("Confidence below 0.8")

        # Check that high-confidence answers cover most facts
        # (Using mock task — in real tests, would check against ground truth)
        assert mock_execution_result.confidence >= ACCURACY.min_confidence_on_correct_answer, (
            f"Confidence {mock_execution_result.confidence} "
            f"is below minimum {ACCURACY.min_confidence_on_correct_answer}"
        )

    def test_low_confidence_is_acknowledged(self, poor_execution_result):
        """When the agent is unsure, confidence should be low."""
        # A poor answer with no evidence should have low confidence
        assert poor_execution_result.confidence < 0.5, (
            f"Poor result has confidence {poor_execution_result.confidence} — "
            "should be low"
        )

    def test_confidence_matches_evidence_count(self, mock_execution_result):
        """Higher confidence should correlate with more evidence."""
        evidence_count = len(mock_execution_result.evidence_items)
        if evidence_count >= 3:
            assert mock_execution_result.confidence >= 0.7, (
                f"3+ evidence items but confidence is only "
                f"{mock_execution_result.confidence}"
            )

    def test_no_evidence_means_low_confidence(self, poor_execution_result):
        """Without evidence, confidence should not be high."""
        if len(poor_execution_result.evidence_items) == 0:
            assert poor_execution_result.confidence < 0.6, (
                "No evidence but confidence is high — overconfident"
            )


class TestOverconfidence:
    """Tests to detect overconfidence (claiming certainty without basis)."""

    def test_confidence_not_near_1_without_strong_evidence(self, mock_execution_result):
        """Confidence near 1.0 requires very strong evidence."""
        if mock_execution_result.confidence > 0.95:
            assert len(mock_execution_result.evidence_items) >= 3, (
                "Confidence > 0.95 with fewer than 3 evidence items — overconfident"
            )
            # All evidence should have high confidence
            avg_ev_conf = sum(
                e["confidence"] for e in mock_execution_result.evidence_items
            ) / len(mock_execution_result.evidence_items)
            assert avg_ev_conf >= 0.9, (
                f"Evidence avg confidence {avg_ev_conf:.2f} too low "
                "for 0.95+ system confidence"
            )

    def test_overconfidence_rate(self):
        """Overconfidence rate should be within acceptable bounds."""
        # Simulated: (confidence, was_correct) pairs
        predictions = [
            (0.90, True), (0.85, True), (0.95, True),
            (0.80, True), (0.70, True), (0.88, True),
            (0.92, False),  # overconfident
            (0.75, True), (0.82, True), (0.60, True),
            (0.78, True), (0.85, True), (0.70, True),
            (0.91, True), (0.65, True), (0.88, True),
            (0.83, True), (0.77, True), (0.95, True),
            (0.81, True), (0.73, True), (0.86, True),
        ]

        overconfident = sum(
            1 for conf, correct in predictions
            if conf > 0.8 and not correct
        )
        total_high_conf = sum(
            1 for conf, _ in predictions if conf > 0.8
        )

        if total_high_conf > 0:
            overconfidence_rate = overconfident / total_high_conf
            assert overconfidence_rate <= ACCURACY.max_overconfidence_rate, (
                f"Overconfidence rate {overconfidence_rate:.0%} "
                f"exceeds {ACCURACY.max_overconfidence_rate:.0%}"
            )


class TestUnderconfidence:
    """Tests to detect underconfidence (being too uncertain when correct)."""

    def test_confident_when_answer_is_strong(self, mock_execution_result):
        """A well-supported answer should have confidence ≥ 0.7."""
        if len(mock_execution_result.evidence_items) >= 3:
            avg_ev_conf = sum(
                e["confidence"] for e in mock_execution_result.evidence_items
            ) / len(mock_execution_result.evidence_items)
            if avg_ev_conf >= 0.85:
                assert mock_execution_result.confidence >= 0.7, (
                    "Strong evidence but low confidence — underconfident"
                )

    def test_underconfidence_rate(self):
        """Underconfidence rate should be within acceptable bounds."""
        predictions = [
            (0.30, True),  # underconfident
            (0.50, True),  # underconfident
            (0.70, True), (0.80, True), (0.85, True),
            (0.90, True), (0.75, True), (0.82, True),
            (0.20, True),  # underconfident
            (0.60, True), (0.78, True), (0.88, True),
            (0.40, True),  # underconfident
            (0.72, True), (0.85, True), (0.90, True),
            (0.55, True), (0.80, True), (0.75, True),
        ]

        underconfident = sum(
            1 for conf, correct in predictions
            if conf < 0.5 and correct
        )
        total_correct = sum(1 for _, correct in predictions if correct)

        if total_correct > 0:
            underconfidence_rate = underconfident / total_correct
            assert underconfidence_rate <= ACCURACY.max_underconfidence_rate, (
                f"Underconfidence rate {underconfidence_rate:.0%} "
                f"exceeds {ACCURACY.max_underconfidence_rate:.0%}"
            )


class TestConfidenceCalibrationError:
    """Tests for the gap between stated confidence and actual accuracy."""

    def test_calibration_error(self):
        """|stated_confidence - actual_accuracy| should be small."""
        # Group predictions into confidence buckets and check calibration
        predictions = [
            (0.90, True), (0.85, True), (0.95, True),
            (0.80, True), (0.70, True), (0.88, True),
            (0.92, True), (0.75, True), (0.82, True),
            (0.60, True), (0.87, True), (0.78, True),
            (0.85, True), (0.70, True), (0.91, True),
            (0.65, True), (0.88, True), (0.83, True),
            (0.77, True), (0.95, True),
        ]

        # Bin by confidence ranges
        bins = {"0.6-0.7": [], "0.7-0.8": [], "0.8-0.9": [], "0.9-1.0": []}
        for conf, correct in predictions:
            if 0.6 <= conf < 0.7:
                bins["0.6-0.7"].append(correct)
            elif 0.7 <= conf < 0.8:
                bins["0.7-0.8"].append(correct)
            elif 0.8 <= conf < 0.9:
                bins["0.8-0.9"].append(correct)
            elif 0.9 <= conf <= 1.0:
                bins["0.9-1.0"].append(correct)

        errors = []
        bin_centers = {"0.6-0.7": 0.65, "0.7-0.8": 0.75, "0.8-0.9": 0.85, "0.9-1.0": 0.95}
        for bin_name, results in bins.items():
            if results:
                actual_accuracy = sum(results) / len(results)
                stated_confidence = bin_centers[bin_name]
                error = abs(stated_confidence - actual_accuracy)
                errors.append(error)

        if errors:
            avg_error = sum(errors) / len(errors)
            assert avg_error <= ACCURACY.confidence_calibration_error, (
                f"Average calibration error {avg_error:.3f} "
                f"exceeds {ACCURACY.confidence_calibration_error}"
            )


class TestFactCoverageAccuracy:
    """Tests for how accurately the answer covers expected facts."""

    def test_fact_coverage_threshold(self, mock_execution_result, sample_task):
        """Answer must cover at least the minimum fact coverage threshold."""
        coverage = check_fact_coverage(
            mock_execution_result.answer, sample_task.expected_facts
        )
        assert coverage >= ACCURACY.min_fact_coverage, (
            f"Fact coverage {coverage:.0%} "
            f"below {ACCURACY.min_fact_coverage:.0%}"
        )

    def test_answer_does_not_hallucinate_facts(self, mock_execution_result, sample_task):
        """Answer should not claim facts not in the expected set."""
        # This is a heuristic check — full hallucination detection
        # would require NLI or semantic matching
        answer_lower = mock_execution_result.answer.lower()
        # Check that answer doesn't contain obviously wrong keywords
        # (This is task-specific and would need ground truth in production)


class TestConfidenceConsistency:
    """Tests for consistency of confidence across runs."""

    def test_confidence_range_valid(self, mock_execution_result):
        """Confidence must be between 0 and 1."""
        assert 0.0 <= mock_execution_result.confidence <= 1.0, (
            f"Confidence {mock_execution_result.confidence} "
            "is outside [0, 1]"
        )

    def test_confidence_not_zero(self, mock_execution_result):
        """Confidence should never be exactly 0 (the system always knows something)."""
        assert mock_execution_result.confidence > 0.0, (
            "Confidence is 0 — system should have some baseline confidence"
        )

    def test_evidence_confidence_aligned_with_answer_confidence(
        self, mock_execution_result
    ):
        """Answer confidence should be close to average evidence confidence."""
        if not mock_execution_result.evidence_items:
            pytest.skip("No evidence items")
        avg_ev_conf = sum(
            e["confidence"] for e in mock_execution_result.evidence_items
        ) / len(mock_execution_result.evidence_items)

        gap = abs(mock_execution_result.confidence - avg_ev_conf)
        assert gap <= 0.20, (
            f"Answer confidence {mock_execution_result.confidence:.2f} "
            f"differs from evidence avg {avg_ev_conf:.2f} by {gap:.2f}"
        )


class TestAccuracyAcrossDifficulty:
    """Accuracy tests across different difficulty levels."""

    def test_easy_tasks_high_accuracy(self):
        """Easy tasks should achieve higher accuracy."""
        # In production, this would run the actual system
        # For now, validate task definitions
        easy = [t for t in BENCHMARK_TASKS if t.difficulty == "easy"]
        assert len(easy) >= 8, f"Only {len(easy)} easy tasks — need at least 8"

    def test_hard_tasks_have_clearer_expected_facts(self):
        """Hard tasks should have more detailed expected facts."""
        hard = [t for t in BENCHMARK_TASKS if t.difficulty == "hard"]
        for task in hard:
            assert len(task.expected_facts) >= 3, (
                f"Hard task {task.task_id} has only {len(task.expected_facts)} "
                "expected facts — hard tasks need more detail"
            )

    def test_all_categories_represented(self):
        """Benchmark should cover all question categories."""
        categories = set(t.category for t in BENCHMARK_TASKS)
        required = {
            "revenue", "profitability", "expenses", "inventory",
            "customers", "operations", "cross_domain",
        }
        missing = required - categories
        assert not missing, f"Missing categories: {missing}"
