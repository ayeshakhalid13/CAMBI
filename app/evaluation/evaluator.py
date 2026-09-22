"""
CAMBI Evaluator — scores answer quality, correctness, and efficiency.
"""

import re
import uuid
from typing import List, Dict
from app.context.schemas import EvidenceItem
from app.database import get_db


class Evaluator:
    def __init__(self, execution_id: str):
        self.execution_id = execution_id

    def evaluate(
        self,
        answer: str,
        expected_facts: List[str],
        evidence_items: List[Dict],
        metrics: dict,
    ) -> dict:
        correctness = self._score_correctness(answer, expected_facts)
        completeness = self._score_completeness(answer, expected_facts)
        evidence_quality = self._score_evidence_quality(evidence_items)
        answer_clarity = self._score_answer_clarity(answer)

        quality_score = (
            0.40 * correctness
            + 0.25 * completeness
            + 0.20 * evidence_quality
            + 0.15 * answer_clarity
        )

        latency_ms = metrics.get("total_latency_ms", 0)
        cost_usd = metrics.get("total_cost_usd", 0)

        latency_pass = latency_ms <= 60000
        cost_pass = cost_usd <= 0.50
        overall_pass = quality_score >= 0.70 and latency_pass and cost_pass

        result = {
            "execution_id": self.execution_id,
            "correctness": round(correctness, 3),
            "completeness": round(completeness, 3),
            "evidence_quality": round(evidence_quality, 3),
            "answer_clarity": round(answer_clarity, 3),
            "quality_score": round(quality_score, 3),
            "latency_pass": latency_pass,
            "cost_pass": cost_pass,
            "overall_pass": overall_pass,
        }

        self._save(result)
        return result

    def _score_correctness(self, answer: str, expected_facts: List[str]) -> float:
        if not expected_facts:
            return 0.5
        covered = 0
        answer_lower = answer.lower()
        for fact in expected_facts:
            keywords = [w.lower() for w in fact.split() if len(w) > 3]
            if any(kw in answer_lower for kw in keywords):
                covered += 1
        return covered / len(expected_facts)

    def _score_completeness(self, answer: str, expected_facts: List[str]) -> float:
        if not expected_facts:
            return 0.5
        coverage = self._score_correctness(answer, expected_facts)
        if coverage >= 0.95:
            return min(1.0, coverage + 0.05)
        return coverage

    def _score_evidence_quality(self, evidence_items: List[Dict]) -> float:
        if not evidence_items:
            return 0.0
        avg_conf = sum(e.get("confidence", 0) for e in evidence_items) / len(evidence_items)
        count_bonus = min(0.2, len(evidence_items) * 0.05)
        return min(1.0, avg_conf + count_bonus)

    def _score_answer_clarity(self, answer: str) -> float:
        score = 0.0
        word_count = len(answer.split())
        if word_count >= 50:
            score += 0.3
        elif word_count >= 20:
            score += 0.2
        else:
            score += 0.1
        if '\n' in answer or '•' in answer or '-' in answer:
            score += 0.2
        if re.search(r'\d', answer):
            score += 0.2
        causal = ['because', 'due to', 'caused', 'result', 'impact', 'therefore']
        if any(w in answer.lower() for w in causal):
            score += 0.2
        return min(1.0, score)

    def _save(self, result: dict):
        with get_db() as conn:
            conn.execute(
                "INSERT INTO evaluations "
                "(id, execution_id, correctness, completeness, evidence_quality, "
                "answer_clarity, quality_score, latency_pass, cost_pass, overall_pass) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    uuid.uuid4().hex[:12],
                    self.execution_id,
                    result["correctness"],
                    result["completeness"],
                    result["evidence_quality"],
                    result["answer_clarity"],
                    result["quality_score"],
                    int(result["latency_pass"]),
                    int(result["cost_pass"]),
                    int(result["overall_pass"]),
                ),
            )
