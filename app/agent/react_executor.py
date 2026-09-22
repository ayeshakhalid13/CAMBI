"""
CAMBI ReAct Executor — core agent loop with tool use and hypothesis tracking.
"""

import re
import uuid
from typing import Optional, Tuple
from app.context.schemas import (
    TaskDefinition, Plan, PlanStep, ReActAction, Hypothesis,
    ActionType, ExecutionRecord,
)
from app.agent.planner import Planner
from app.context.manager import ContextManager
from app.context.evidence_store import EvidenceStore
from app.tools.registry import ToolRegistry
from app.telemetry.logger import TelemetryLogger
from app.evaluation.evaluator import Evaluator
from app.database import get_db
from app.config import get_config


class ReActExecutor:
    def __init__(self):
        self.planner = Planner()
        self.tools = ToolRegistry()
        self.config = get_config()

    def execute(self, task: TaskDefinition) -> dict:
        execution_id = uuid.uuid4().hex[:12]
        self._create_execution(execution_id, task.id, task.question)

        ctx = ContextManager(execution_id)
        ctx.set_task(task.question, task.category.value if task.category else "")
        evidence_store = EvidenceStore(execution_id)
        telemetry = TelemetryLogger(execution_id, task.id)

        # Plan
        plan = self.planner.create_plan(task, execution_id)
        ctx.set_plan(plan.steps, plan.current_step)

        hypotheses: list[Hypothesis] = []
        answer = ""
        confidence = 0.0

        try:
            for iteration in range(self.config.agent.max_iterations):
                current_step = self.planner.get_current_step(plan)
                step_objective = f"Step {plan.current_step + 1}: {current_step.description}"
                ctx.set_current_objective(step_objective)

                # Snapshot
                snapshot = ctx.snapshot(iteration)
                telemetry.start_iteration(iteration, snapshot.tokens_after)

                # Check compaction
                if ctx.needs_compaction():
                    compact_snap = ctx.compact()
                    telemetry.record_compaction(compact_snap)
                    telemetry.record_context_event("compaction", compact_snap)

                # Decide action
                action = self._decide_action(ctx, plan, hypotheses, iteration)

                # Execute action
                tool_latency = 0.0
                if action.action_type == ActionType.TOOL_CALL and action.tool_name:
                    import time
                    t0 = time.time()
                    result = self.tools.run(action.tool_name, action.tool_query or "", {
                        "previous_tool_results": [
                            r.get("facts", []) for r in ctx.tool_results[-3:]
                        ],
                    })
                    tool_latency = (time.time() - t0) * 1000

                    if result.success:
                        ctx.add_tool_result(result)
                        telemetry.record_tool_call(action.tool_name, tool_latency)
                        telemetry.add_tokens(result.raw_output.__len__() // 4)

                        # Auto-extract evidence from tool results
                        for fact in result.parsed_facts:
                            ev = evidence_store.add(fact, result.tool_name, 0.80)
                            ctx.add_evidence(ev)

                    telemetry.record_context_event("tool_call", ctx.snapshot(iteration))

                elif action.action_type == ActionType.HYPOTHESIS:
                    hyp = Hypothesis(
                        claim=action.thought,
                        confidence=0.5,
                        iteration_created=iteration,
                    )
                    hypotheses.append(hyp)
                    ctx.add_hypothesis(hyp)

                elif action.action_type == ActionType.CONCLUDE:
                    answer = action.conclusion or action.thought
                    confidence = action.confidence or 0.7
                    break

                # Record iteration
                telemetry.end_iteration(
                    ctx.get_context_size_estimate(),
                    len(hypotheses),
                    len(evidence_store.get_all()),
                )

                # Advance plan step if needed
                if action.action_type != ActionType.HYPOTHESIS:
                    plan = self.planner.advance_step(plan)
                    ctx.set_plan(plan.steps, plan.current_step)

            # If no conclusion reached, generate one
            if not answer:
                answer = self._generate_fallback_answer(ctx, evidence_store, hypotheses)
                confidence = 0.5

            # Finalize evidence
            evidence_items = [
                {"fact": e.fact, "source": e.source, "confidence": e.confidence}
                for e in evidence_store.get_all()
            ]

            # Calculate cost
            total_tokens = telemetry.total_tokens
            cost = self._calculate_cost(total_tokens)
            telemetry.add_cost(cost)

            # Save result
            with get_db() as conn:
                conn.execute(
                    "UPDATE executions SET final_answer = ?, final_confidence = ?, "
                    "architecture_version = 'V1' WHERE id = ?",
                    (answer, confidence, execution_id),
                )

            # Evaluate
            evaluator = Evaluator(execution_id)
            eval_result = evaluator.evaluate(
                answer, task.constraints or [], evidence_items,
                {"total_latency_ms": telemetry.get_metrics().total_latency_ms, "total_cost_usd": cost},
            )

            # Finalize telemetry
            telemetry.finalize({"status": "completed"})

            return {
                "execution_id": execution_id,
                "answer": answer,
                "confidence": confidence,
                "evidence": evidence_items,
                "plan": [s.description for s in plan.steps],
                "iterations": len(telemetry.iterations),
                "tool_calls": telemetry.total_tool_calls,
                "tokens": total_tokens,
                "cost_usd": cost,
                "latency_ms": telemetry.get_metrics().total_latency_ms,
                "evaluation": eval_result,
            }

        except Exception as e:
            telemetry.finalize({"status": "failed"})
            return {
                "execution_id": execution_id,
                "answer": f"Investigation failed: {e}",
                "confidence": 0.0,
                "evidence": [],
                "iterations": len(telemetry.iterations),
                "tool_calls": telemetry.total_tool_calls,
                "error": str(e),
            }

    def _decide_action(
        self, ctx: ContextManager, plan: Plan,
        hypotheses: list, iteration: int,
    ) -> ReActAction:
        """Rule-based action selection (no LLM dependency for MVP)."""
        current_step = plan.steps[plan.current_step] if plan.current_step < len(plan.steps) else None

        # If on the last step, conclude
        if current_step and "conclu" in current_step.description.lower():
            return self._build_conclusion(ctx, hypotheses)

        # If on a tool-using step, use the appropriate tool
        if current_step and current_step.tool_hint:
            tool_name = current_step.tool_hint
            query = self._build_tool_query(ctx, current_step, plan)
            return ReActAction(
                action_type=ActionType.TOOL_CALL,
                thought=f"Using {tool_name}: {current_step.description}",
                tool_name=tool_name,
                tool_query=query,
            )

        # If we have enough observations, form a hypothesis
        observations = ctx.working_context.get("recent_observations", [])
        if len(observations) >= 3 and len(hypotheses) < 3:
            summary = "; ".join(observations[-3:])
            return ReActAction(
                action_type=ActionType.HYPOTHESIS,
                thought=f"Based on observations: {summary}",
            )

        # Default: try database query
        return ReActAction(
            action_type=ActionType.TOOL_CALL,
            thought="Querying data for more information",
            tool_name="database",
            tool_query=self._build_default_query(ctx),
        )

    def _build_tool_query(self, ctx: ContextManager, step: PlanStep, plan: Plan) -> str:
        question = ctx.task_context.get("question", "")
        if step.tool_hint == "database":
            return self._sql_from_question(question)
        elif step.tool_hint == "analysis":
            return f"Analyze the data to answer: {question}"
        elif step.tool_hint == "calculator":
            return f"Calculate metrics for: {question}"
        elif step.tool_hint == "search":
            return f"Research: {question}"
        return question

    def _build_default_query(self, ctx: ContextManager) -> str:
        question = ctx.task_context.get("question", "")
        return self._sql_from_question(question)

    def _sql_from_question(self, question: str) -> str:
        q = question.lower()
        if any(w in q for w in ["revenue decline", "sales decline", "revenue decrease"]):
            return "SELECT p.name, s.date, s.revenue, s.quantity FROM sales s JOIN products p ON s.product_id = p.id ORDER BY s.date, p.name"
        elif any(w in q for w in ["revenue", "sales"]):
            return "SELECT p.name, SUM(s.revenue) as total_revenue, SUM(s.quantity) as total_qty FROM sales s JOIN products p ON s.product_id = p.id GROUP BY p.name ORDER BY total_revenue DESC"
        elif any(w in q for w in ["profit", "margin", "cost"]):
            return "SELECT p.name, p.price, p.cost, (p.price - p.cost) as margin_per_unit FROM products p"
        elif any(w in q for w in ["customer", "churn", "retention"]):
            return "SELECT name, segment, join_date, churn_date, lifetime_value FROM customers ORDER BY lifetime_value DESC"
        elif any(w in q for w in ["inventory", "stock", "supply"]):
            return "SELECT p.name, i.stock_level, i.stockout_days FROM inventory i JOIN products p ON i.product_id = p.id ORDER BY i.stockout_days DESC"
        elif any(w in q for w in ["expense", "spending", "budget"]):
            return "SELECT department, category, SUM(amount) as total FROM expenses GROUP BY department, category ORDER BY total DESC"
        else:
            return "SELECT p.name, p.price, p.cost FROM products p"

    def _build_conclusion(self, ctx: ContextManager, hypotheses: list) -> ReActAction:
        observations = ctx.working_context.get("recent_observations", [])
        evidence = ctx.evidence_context
        question = ctx.task_context.get("question", "")

        parts = []
        if observations:
            parts.append("Based on the investigation:")
            for obs in observations[-5:]:
                parts.append(f"- {obs}")

        if evidence:
            parts.append("\nKey evidence:")
            for ev in evidence[-5:]:
                parts.append(f"- {ev['fact']} (confidence: {ev['confidence']:.0%})")

        if hypotheses:
            best = max(hypotheses, key=lambda h: h.confidence)
            parts.append(f"\nConclusion: {best.claim}")

        if not parts:
            parts.append(f"Investigation of '{question}' completed with limited findings.")

        answer = "\n".join(parts)
        avg_conf = sum(e["confidence"] for e in evidence) / max(len(evidence), 1)

        return ReActAction(
            action_type=ActionType.CONCLUDE,
            thought=answer,
            conclusion=answer,
            confidence=avg_conf if evidence else 0.5,
        )

    def _generate_fallback_answer(self, ctx: ContextManager, evidence_store: EvidenceStore, hypotheses: list) -> str:
        evidence = evidence_store.get_all()
        if evidence:
            lines = ["Investigation results:"]
            for ev in evidence[:5]:
                lines.append(f"- {ev.fact}")
            return "\n".join(lines)
        return "Investigation completed but insufficient evidence was found to draw a conclusion."

    def _calculate_cost(self, tokens: int) -> float:
        cfg = self.config.llm
        input_tokens = tokens
        output_tokens = tokens // 5
        return (input_tokens / 1000 * cfg.cost_input_per_1k +
                output_tokens / 1000 * cfg.cost_output_per_1k)

    def _create_execution(self, execution_id: str, task_id: str, question: str = ""):
        with get_db() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO tasks (id, question, status) VALUES (?, ?, 'pending')",
                (task_id, question),
            )
            conn.execute(
                "INSERT INTO executions (id, task_id, architecture_version, status) VALUES (?, ?, 'V1', 'running')",
                (execution_id, task_id),
            )
