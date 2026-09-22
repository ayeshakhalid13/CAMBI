"""
CAMBI Context Manager — manages context layers, selection, and compaction.
"""

import json
from typing import List, Dict, Optional
from app.context.schemas import (
    PlanStep, Hypothesis, EvidenceItem, ToolResult, ContextSnapshot,
)
from app.config import get_config


class ContextManager:
    def __init__(self, execution_id: str):
        self.execution_id = execution_id
        cfg = get_config()
        self.budget_tokens = cfg.agent.context_budget_tokens
        self.compaction_threshold = cfg.agent.compaction_threshold_tokens

        # Context layers
        self.task_context: Dict = {}
        self.plan_context: Dict = {}
        self.working_context: Dict = {
            "current_objective": "",
            "hypotheses": [],
            "recent_observations": [],
        }
        self.evidence_context: List[Dict] = []
        self.tool_results: List[Dict] = []

        # Metrics
        self.total_tokens = 0
        self.compaction_count = 0
        self.context_snapshots: List[ContextSnapshot] = []
        self._iteration = 0

    def set_task(self, question: str, category: str = "", constraints: List[str] = None):
        self.task_context = {
            "question": question,
            "category": category,
            "constraints": constraints or [],
        }

    def set_plan(self, steps: List[PlanStep], current_step: int = 0):
        self.plan_context = {
            "steps": [s.description for s in steps],
            "current_step": current_step,
            "total_steps": len(steps),
        }

    def set_current_objective(self, objective: str):
        self.working_context["current_objective"] = objective

    def add_hypothesis(self, hypothesis: Hypothesis):
        self.working_context["hypotheses"].append({
            "claim": hypothesis.claim,
            "confidence": hypothesis.confidence,
            "status": hypothesis.status,
        })

    def add_observation(self, observation: str):
        self.working_context["recent_observations"].append(observation)
        # Keep only last 10 observations
        if len(self.working_context["recent_observations"]) > 10:
            self.working_context["recent_observations"] = (
                self.working_context["recent_observations"][-10:]
            )

    def add_tool_result(self, result: ToolResult):
        self.tool_results.append({
            "tool": result.tool_name,
            "query": result.query,
            "facts": result.parsed_facts,
            "success": result.success,
        })
        # Also add parsed facts as observations
        for fact in result.parsed_facts:
            self.add_observation(f"[{result.tool_name}] {fact}")

    def add_evidence(self, evidence: EvidenceItem):
        self.evidence_context.append({
            "fact": evidence.fact,
            "source": evidence.source,
            "confidence": evidence.confidence,
        })

    def get_context_size_estimate(self) -> int:
        """Estimate token count from context (rough: 1 token ≈ 4 chars)."""
        text = json.dumps(self.task_context) + json.dumps(self.plan_context)
        text += json.dumps(self.working_context) + json.dumps(self.evidence_context)
        text += json.dumps(self.tool_results[-5:] if self.tool_results else [])
        return len(text) // 4

    def snapshot(self, iteration: int) -> ContextSnapshot:
        size_before = self.total_tokens
        self._iteration = iteration
        self.total_tokens = self.get_context_size_estimate()
        return ContextSnapshot(
            iteration=iteration,
            tokens_before=size_before,
            tokens_after=self.total_tokens,
            compaction_occurred=False,
        )

    def needs_compaction(self) -> bool:
        return self.get_context_size_estimate() > self.compaction_threshold

    def compact(self) -> ContextSnapshot:
        """Compact context: keep evidence, summarize observations, remove redundancy."""
        size_before = self.total_tokens

        # Keep only recent observations (last 5)
        if len(self.working_context["recent_observations"]) > 5:
            self.working_context["recent_observations"] = (
                self.working_context["recent_observations"][-5:]
            )

        # Keep only top hypotheses (by confidence)
        self.working_context["hypotheses"] = sorted(
            self.working_context["hypotheses"],
            key=lambda h: h.get("confidence", 0),
            reverse=True,
        )[:5]

        # Keep only recent tool results (last 3)
        if len(self.tool_results) > 3:
            self.tool_results = self.tool_results[-3:]

        self.compaction_count += 1
        self.total_tokens = self.get_context_size_estimate()

        return ContextSnapshot(
            iteration=self._iteration,
            tokens_before=size_before,
            tokens_after=self.total_tokens,
            compaction_occurred=True,
        )

    def build_prompt(self, task_question: str) -> str:
        """Build the prompt from current context for the LLM."""
        parts = []

        # Task
        parts.append(f"INVESTIGATION TASK: {task_question}")

        # Plan
        if self.plan_context:
            steps = self.plan_context.get("steps", [])
            current = self.plan_context.get("current_step", 0)
            parts.append(f"\nPLAN (step {current + 1}/{len(steps)}):")
            for i, step in enumerate(steps):
                marker = ">>>" if i == current else "   "
                parts.append(f"  {marker} {i+1}. {step}")

        # Current objective
        obj = self.working_context.get("current_objective", "")
        if obj:
            parts.append(f"\nCURRENT OBJECTIVE: {obj}")

        # Hypotheses
        hypotheses = self.working_context.get("hypotheses", [])
        if hypotheses:
            parts.append("\nHYPOTHESES:")
            for h in hypotheses:
                parts.append(f"  - {h['claim']} (confidence: {h['confidence']:.0%})")

        # Recent observations
        observations = self.working_context.get("recent_observations", [])
        if observations:
            parts.append("\nRECENT OBSERVATIONS:")
            for obs in observations[-5:]:
                parts.append(f"  - {obs}")

        # Evidence
        if self.evidence_context:
            parts.append("\nEVIDENCE:")
            for ev in self.evidence_context[-5:]:
                parts.append(f"  - {ev['fact']} (source: {ev['source']}, confidence: {ev['confidence']:.0%})")

        return "\n".join(parts)

    def get_summary(self) -> str:
        """Get a summary of the current context state."""
        return (
            f"Context: {self.total_tokens} tokens, "
            f"{len(self.evidence_context)} evidence items, "
            f"{len(self.working_context.get('hypotheses', []))} hypotheses, "
            f"{self.compaction_count} compactions"
        )
