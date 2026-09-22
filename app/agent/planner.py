"""
CAMBI Planner — creates investigation plans using LLM or rule-based fallback.
"""

import json
import sqlite3
import uuid
from typing import List
from app.context.schemas import Plan, PlanStep, TaskDefinition
from app.database import get_db


class Planner:
    def __init__(self):
        pass

    def create_plan(self, task: TaskDefinition, execution_id: str) -> Plan:
        """Create an investigation plan for the task."""
        # Rule-based plan generation (no LLM dependency for MVP)
        steps = self._generate_plan_steps(task)
        plan = Plan(
            id=uuid.uuid4().hex[:12],
            execution_id=execution_id,
            steps=steps,
            current_step=0,
        )
        self._save_plan(plan)
        return plan

    def _generate_plan_steps(self, task: TaskDefinition) -> List[PlanStep]:
        question = task.question.lower()
        steps = []
        step_id = 1

        # Always start with understanding
        steps.append(PlanStep(id=step_id, description="Understand the investigation objective and classify the question type", tool_hint=""))
        step_id += 1

        # Data retrieval step
        if any(w in question for w in ["revenue", "sales", "profit", "cost", "expense", "financial"]):
            steps.append(PlanStep(id=step_id, description="Retrieve relevant financial and sales data from the database", tool_hint="database"))
            step_id += 1
        elif any(w in question for w in ["customer", "churn", "retention", "satisfaction"]):
            steps.append(PlanStep(id=step_id, description="Retrieve customer data and metrics", tool_hint="database"))
            step_id += 1
        elif any(w in question for w in ["inventory", "stock", "supply", "delivery"]):
            steps.append(PlanStep(id=step_id, description="Retrieve inventory and supply chain data", tool_hint="database"))
            step_id += 1
        elif any(w in question for w in ["operation", "productivity", "efficiency", "process"]):
            steps.append(PlanStep(id=step_id, description="Retrieve operational metrics and data", tool_hint="database"))
            step_id += 1
        else:
            steps.append(PlanStep(id=step_id, description="Retrieve relevant data from all available sources", tool_hint="database"))
            step_id += 1

        # Analysis step
        steps.append(PlanStep(id=step_id, description="Analyze the retrieved data for trends, comparisons, and anomalies", tool_hint="analysis"))
        step_id += 1

        # Specific investigation based on question type
        if "why" in question:
            steps.append(PlanStep(id=step_id, description="Investigate the root cause by examining contributing factors", tool_hint="database"))
            step_id += 1
            steps.append(PlanStep(id=step_id, description="Cross-reference findings with external data or benchmarks", tool_hint="search"))
            step_id += 1
        elif any(w in question for w in ["should we", "what should", "recommend", "decision"]):
            steps.append(PlanStep(id=step_id, description="Evaluate different options and their expected impact", tool_hint="calculator"))
            step_id += 1
            steps.append(PlanStep(id=step_id, description="Research best practices or benchmarks for this decision", tool_hint="search"))
            step_id += 1
        elif any(w in question for w in ["forecast", "predict", "likely", "projected"]):
            steps.append(PlanStep(id=step_id, description="Calculate projections based on current trends", tool_hint="calculator"))
            step_id += 1
        else:
            steps.append(PlanStep(id=step_id, description="Perform detailed analysis of the specific area", tool_hint="database"))
            step_id += 1

        # Verification step
        steps.append(PlanStep(id=step_id, description="Verify findings by cross-checking multiple data sources", tool_hint="database"))
        step_id += 1

        # Conclusion step
        steps.append(PlanStep(id=step_id, description="Synthesize all findings into an evidence-based conclusion", tool_hint=""))
        step_id += 1

        return steps

    def _save_plan(self, plan: Plan):
        with get_db() as conn:
            conn.execute(
                "INSERT INTO plans (id, execution_id, steps, current_step) VALUES (?, ?, ?, ?)",
                (plan.id, plan.execution_id, json.dumps([s.model_dump() for s in plan.steps]), plan.current_step),
            )

    def advance_step(self, plan: Plan) -> Plan:
        if plan.current_step < len(plan.steps) - 1:
            plan.current_step += 1
            with get_db() as conn:
                conn.execute(
                    "UPDATE plans SET current_step = ? WHERE id = ?",
                    (plan.current_step, plan.id),
                )
        return plan

    def get_current_step(self, plan: Plan) -> PlanStep:
        return plan.steps[plan.current_step]
