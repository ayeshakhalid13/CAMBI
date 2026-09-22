"""
CAMBI Schemas — Pydantic models for internal data structures.
"""

from __future__ import annotations
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
import uuid
from datetime import datetime


def _id() -> str:
    return uuid.uuid4().hex[:12]


class TaskCategory(str, Enum):
    REVENUE = "revenue"
    PROFITABILITY = "profitability"
    EXPENSES = "expenses"
    INVENTORY = "inventory"
    SUPPLY_CHAIN = "supply_chain"
    CUSTOMERS = "customers"
    OPERATIONS = "operations"
    MARKETING = "marketing"
    CROSS_DOMAIN = "cross_domain"


class TaskStatus(str, Enum):
    PENDING = "pending"
    PLANNING = "planning"
    INVESTIGATING = "investigating"
    CONCLUDING = "concluding"
    COMPLETED = "completed"
    FAILED = "failed"


class ActionType(str, Enum):
    THOUGHT = "thought"
    TOOL_CALL = "tool_call"
    OBSERVATION = "observation"
    HYPOTHESIS = "hypothesis"
    CONCLUDE = "conclude"


# ── Task & Execution ──────────────────────────────────────────────

class TaskDefinition(BaseModel):
    id: str = Field(default_factory=_id)
    question: str
    category: Optional[TaskCategory] = None
    difficulty: str = "medium"
    constraints: List[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class ExecutionRecord(BaseModel):
    id: str = Field(default_factory=_id)
    task_id: str
    architecture_version: str = "V1"
    status: str = "running"
    final_answer: Optional[str] = None
    final_confidence: Optional[float] = None
    quality_score: Optional[float] = None
    total_iterations: int = 0
    total_tool_calls: int = 0
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0


# ── Plan ──────────────────────────────────────────────────────────

class PlanStep(BaseModel):
    id: int
    description: str
    tool_hint: str = ""
    status: str = "pending"


class Plan(BaseModel):
    id: str = Field(default_factory=_id)
    execution_id: str
    steps: List[PlanStep] = Field(default_factory=list)
    current_step: int = 0


# ── ReAct ─────────────────────────────────────────────────────────

class ReActAction(BaseModel):
    action_type: ActionType
    thought: str = ""
    tool_name: Optional[str] = None
    tool_query: Optional[str] = None
    observation: Optional[str] = None
    conclusion: Optional[str] = None
    confidence: Optional[float] = None


class Hypothesis(BaseModel):
    id: str = Field(default_factory=_id)
    claim: str
    status: str = "active"
    confidence: float = 0.5
    iteration_created: int = 0


# ── Tool ──────────────────────────────────────────────────────────

class ToolResult(BaseModel):
    tool_name: str
    query: str
    raw_output: str
    parsed_facts: List[str] = Field(default_factory=list)
    latency_ms: float = 0.0
    success: bool = True
    error: Optional[str] = None


# ── Evidence ──────────────────────────────────────────────────────

class Finding(BaseModel):
    finding_id: str = Field(default_factory=_id)
    agent: str = "react_agent"
    claim: str
    evidence_ids: List[str] = Field(default_factory=list)
    confidence: float = 0.0
    recommended_action: Optional[str] = None


class EvidenceItem(BaseModel):
    id: str = Field(default_factory=_id)
    fact: str
    source: str
    confidence: float
    verified: bool = False


# ── Context ───────────────────────────────────────────────────────

class ContextSnapshot(BaseModel):
    iteration: int
    tokens_before: int
    tokens_after: int
    compaction_occurred: bool = False
    event_type: str = "normal"


# ── Telemetry ─────────────────────────────────────────────────────

class IterationMetrics(BaseModel):
    iteration: int
    tool_name: Optional[str] = None
    tool_latency_ms: float = 0.0
    context_tokens_before: int = 0
    context_tokens_after: int = 0
    compaction_occurred: bool = False
    hypothesis_count: int = 0
    evidence_count: int = 0


class ExecutionMetrics(BaseModel):
    task_id: str
    execution_id: str
    total_iterations: int = 0
    total_tool_calls: int = 0
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    evidence_items_created: int = 0
    iterations: List[IterationMetrics] = Field(default_factory=list)
