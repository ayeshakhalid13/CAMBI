"""
CAMBI Evidence Store — manages verified findings.
"""

import sqlite3
import uuid
from typing import List, Optional
from app.context.schemas import EvidenceItem, Finding
from app.database import get_db


class EvidenceStore:
    def __init__(self, execution_id: str):
        self.execution_id = execution_id

    def add(self, fact: str, source: str, confidence: float) -> EvidenceItem:
        evidence = EvidenceItem(
            id=uuid.uuid4().hex[:12],
            fact=fact,
            source=source,
            confidence=confidence,
            verified=confidence >= 0.8,
        )
        with get_db() as conn:
            conn.execute(
                "INSERT INTO evidence (id, execution_id, fact, source, confidence, verified) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (evidence.id, self.execution_id, fact, source, confidence, int(evidence.verified)),
            )
        return evidence

    def get_all(self, min_confidence: float = 0.0) -> List[EvidenceItem]:
        with get_db() as conn:
            rows = conn.execute(
                "SELECT id, fact, source, confidence, verified FROM evidence "
                "WHERE execution_id = ? AND confidence >= ? ORDER BY confidence DESC",
                (self.execution_id, min_confidence),
            ).fetchall()
        return [
            EvidenceItem(id=r["id"], fact=r["fact"], source=r["source"],
                         confidence=r["confidence"], verified=bool(r["verified"]))
            for r in rows
        ]

    def get_relevant(self, keywords: List[str], top_k: int = 5) -> List[EvidenceItem]:
        all_evidence = self.get_all()
        if not keywords:
            return all_evidence[:top_k]
        scored = []
        for ev in all_evidence:
            score = sum(1 for kw in keywords if kw.lower() in ev.fact.lower())
            scored.append((score, ev))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [ev for _, ev in scored[:top_k]]

    def get_summary(self) -> str:
        evidence = self.get_all()
        if not evidence:
            return "No evidence collected yet."
        lines = [f"Evidence ({len(evidence)} items):"]
        for ev in evidence[:10]:
            lines.append(f"  - {ev.fact} (confidence: {ev.confidence:.0%}, source: {ev.source})")
        return "\n".join(lines)

    def average_confidence(self) -> float:
        evidence = self.get_all()
        if not evidence:
            return 0.0
        return sum(e.confidence for e in evidence) / len(evidence)
