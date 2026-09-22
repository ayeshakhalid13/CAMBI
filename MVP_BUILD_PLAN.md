# CAMBI MVP Build Plan

## Overview

Build the minimum viable version of CAMBI: a single Planning + ReAct agent that investigates business questions, manages context, stores evidence, records telemetry, and evaluates itself. Multi-Agent is intentionally excluded from the MVP.

---

## Phase 1: Project Scaffolding (Day 1)

### Deliverables
- Python project with `pyproject.toml` or `requirements.txt`
- Directory structure matching the spec
- Configuration system (LLM model, API keys, database path, cost rates)
- Logging setup

### Tasks
```
1. Initialize project
   - Create app/ directory tree
   - Add __init__.py to all packages
   - Create requirements.txt (openai/anthropic, pydantic, sqlalchemy, rich, pytest)

2. Configuration
   - app/config.py — load model name, API key, DB path, cost-per-token rates
   - Support .env or environment variables

3. Database bootstrap
   - app/database.py — SQLAlchemy engine + session factory
   - Create all tables on first run
```

### Dependencies
None — this is the foundation.

---

## Phase 2: Data Models & Database (Days 2–3)

### Deliverables
- All database tables defined
- Pydantic schemas for internal data structures
- CRUD helpers for each table

### Tables to Create
```
tasks              — user investigation requests
executions         — one per full run of the system
plans              — high-level investigation plans
tool_calls         — every tool invocation with timing
evidence           — verified findings
context_events     — context size snapshots per iteration
evaluations        — quality/efficiency scores per execution
failure_signals    — detected anomalies
```

### Pydantic Schemas (app/context/schemas.py)
```
TaskDefinition      — goal, constraints, category
Plan                — list of steps, current_step
Hypothesis          — claim, status, confidence
Finding             — claim, evidence_ids, confidence, source
EvidenceItem        — fact, source, confidence, verified
ToolResult          — tool_name, raw_output, parsed_facts, latency_ms
ContextSnapshot     — iteration, token_count, compaction_occurred
```

### Dependencies
None — parallel with Phase 1.

---

## Phase 3: Tools (Days 3–5)

### Deliverables
5 tools, each with a consistent interface.

### Tool Interface
```python
class BaseTool:
    name: str
    description: str
    def run(self, query: str, context: dict) -> ToolResult
```

### Tools

| Tool | Purpose | Implementation |
|---|---|---|
| `database.py` | Query business data (SQL or simulated) | SQLite with sample business tables (sales, products, inventory, customers, expenses) |
| `search.py` | Web/market research | Mock or real web search API |
| `analysis.py` | Statistical analysis on data | pandas-based calculations |
| `calculator.py` | Mathematical computations | Python eval with safety |
| `files.py` | Read/write files | Standard file I/O |

### Sample Database Schema (for testing)
```sql
products (id, name, category, price, cost)
sales (id, product_id, date, quantity, revenue, region)
inventory (id, product_id, date, stock_level, stockouts)
customers (id, name, segment, join_date, churn_date)
expenses (id, department, category, amount, date)
monthly_targets (id, metric, target_value, actual_value, period)
```

### Dependencies
Phase 2 (needs database tables for data tool).

---

## Phase 4: Planner (Days 5–6)

### Deliverables
- Planner that takes a task and produces a structured plan
- Plan stored in database

### Planner Logic
```
Input: TaskDefinition
  → LLM call: "Create an investigation plan for: {goal}"
  → Parse response into structured steps
  → Store in plans table
  → Return Plan object
```

### Plan Output Format
```json
{
  "steps": [
    {"id": 1, "description": "Compare current vs previous period", "tool_hint": "database"},
    {"id": 2, "description": "Identify biggest change factors", "tool_hint": "analysis"},
    {"id": 3, "description": "Investigate top factor", "tool_hint": "database"},
    {"id": 4, "description": "Research external causes", "tool_hint": "search"},
    {"id": 5, "description": "Synthesize findings into conclusion", "tool_hint": "none"}
  ],
  "estimated_iterations": 8
}
```

### Dependencies
Phase 2 (needs database to store plans).

---

## Phase 5: ReAct Executor (Days 6–9)

### Deliverables
- Core ReAct loop
- Tool routing
- Observation parsing
- Hypothesis tracking
- Stopping logic

### ReAct Loop
```python
def react_execute(task, plan, context_manager):
    iteration = 0
    max_iterations = 20

    while iteration < max_iterations:
        # 1. Build prompt from context
        prompt = context_manager.build_prompt(task, plan)

        # 2. LLM call — get Thought + Action
        response = llm_call(prompt)

        # 3. Parse action
        action = parse_action(response)

        # 4. Execute tool if needed
        if action.type == "tool_call":
            result = execute_tool(action.tool, action.query)
            context_manager.add_tool_result(result)

        # 5. Check if agent wants to conclude
        if action.type == "conclude":
            return action.conclusion

        # 6. Update hypotheses
        context_manager.update_hypotheses(action.thought, action.observations)

        # 7. Record telemetry
        telemetry.record_iteration(iteration, action, result)

        iteration += 1

    return context_manager.get_best_conclusion()
```

### Stopping Conditions
- Agent signals conclusion
- Max iterations reached
- Evidence confidence threshold met (e.g., ≥ 0.85)
- Loop detected (same action repeated 3+ times)

### Dependencies
Phase 3 (tools), Phase 4 (planner).

---

## Phase 6: Context Manager (Days 9–12)

### Deliverables
- Context state management
- Context selection/scoring
- Compaction logic
- Evidence store integration

### Context Manager Responsibilities
```
1. Maintain task_context, plan_context, working_context, evidence_context
2. Score context items by: relevance + recency + evidence_importance + task_necessity
3. Select top-K items for each LLM call
4. Detect when context exceeds budget
5. Compact: summarize old items, preserve evidence, remove noise
6. Track context size metrics for telemetry
```

### Compaction Algorithm
```
IF context_tokens > budget:
    1. Identify evidence items → ALWAYS keep
    2. Identify current-step items → keep
    3. Score remaining items by relevance
    4. Summarize low-score items into bullet points
    5. Remove truly redundant items
    6. Log compaction event
```

### Dependencies
Phase 2 (schemas), Phase 5 (needs context for ReAct).

---

## Phase 7: Evidence Store (Days 12–13)

### Deliverables
- Evidence CRUD operations
- Confidence scoring
- Evidence retrieval by relevance

### Evidence Store API
```python
class EvidenceStore:
    def add(self, finding: Finding) -> EvidenceItem
    def get_relevant(self, query: str, top_k: int) -> List[EvidenceItem]
    def update_confidence(self, evidence_id: str, new_confidence: float)
    def get_all_verified(self, min_confidence: float) -> List[EvidenceItem]
    def get_summary(self) -> str
```

### Dependencies
Phase 2 (database).

---

## Phase 8: Telemetry (Days 13–15)

### Deliverables
- Per-iteration metrics recording
- Per-execution summary
- Cost calculation
- Latency tracking

### Telemetry Data Points
```
Per iteration:
  - iteration number
  - tool called (if any)
  - tool latency (ms)
  - context tokens (before/after)
  - compaction occurred (bool)
  - hypothesis count
  - evidence count

Per execution:
  - total iterations
  - total tool calls
  - total latency (ms)
  - total tokens consumed
  - total cost ($)
  - evidence items created
  - final quality score
```

### Cost Calculation
```python
cost = (input_tokens * input_rate) + (output_tokens * output_rate)
```

### Dependencies
Phase 5 (ReAct loop generates events).

---

## Phase 9: Evaluator (Days 15–17)

### Deliverables
- Automated quality scoring
- Answer correctness checking
- Efficiency metrics

### Evaluation Dimensions
```
1. Correctness     — does the answer match expected facts?
2. Completeness    — does it address all parts of the question?
3. Evidence quality — are claims backed by evidence with confidence ≥ 0.8?
4. Efficiency      — iterations, tool calls, tokens used
5. Cost            — total dollar cost
6. Latency         — total wall-clock time
```

### Scoring Formula
```python
quality_score = (
    correctness_weight * correctness +
    completeness_weight * completeness +
    evidence_weight * evidence_quality
)
# weights sum to 1.0, configurable
```

### Dependencies
Phase 7 (evidence store), Phase 8 (telemetry).

---

## Phase 10: Benchmark Dataset (Days 17–19)

### Deliverables
- 30 business investigation tasks with expected answers
- Each task has: question, category, expected_facts, data_source

### Task Template
```json
{
  "task_id": "bench_001",
  "question": "Why did total revenue decline in August compared to July?",
  "category": "revenue",
  "expected_facts": [
    "Total revenue declined by approximately 18%",
    "Product A was responsible for the majority of the decline",
    "Product A had a 12-day stockout period"
  ],
  "data_context": "sales, inventory tables",
  "difficulty": "medium"
}
```

### Categories to Cover (3–4 tasks each)
```
Revenue decline, Revenue growth
Profit margin change
Expense increase
Inventory anomaly
Customer churn
Sales performance
Cash flow issue
Cross-domain (multi-factor)
```

### Dependencies
Phase 3 (needs sample database populated with data).

---

## Phase 11: Integration & Main API (Days 19–20)

### Deliverables
- FastAPI or CLI entry point
- Full pipeline: Task → Plan → ReAct → Evidence → Result → Evaluation

### API Endpoints
```
POST /investigate        — submit a new investigation
GET  /investigate/{id}   — get result of an investigation
GET  /evaluations/{id}   — get evaluation scores
GET  /telemetry/{id}     — get telemetry data
```

### Pipeline
```
1. Receive task
2. Classify task category
3. Create plan
4. Initialize context manager
5. Run ReAct executor
6. Collect evidence
7. Generate final answer
8. Record telemetry
9. Run evaluation
10. Return result + scores
```

### Dependencies
All previous phases.

---

## Phase 12: Custom Evaluation Tests (Days 20–23)

### Deliverables
- pytest test suite covering latency, cost, correctness, accuracy
- Benchmark runner that executes all tasks and produces reports
- Pass/fail criteria

**See `evaluation/` directory for full test suite.**

### Dependencies
Phase 11 (needs running system).

---

## Phase 13: Bottleneck Analysis (Days 23–25)

### Deliverables
- Analysis script that runs all benchmark tasks
- Context growth measurements
- Bottleneck detection report

### Analysis Output
```
Task ID | Iterations | Peak Context | Growth Rate | Bottleneck? | Reason
bench_001 | 8 | 12k tokens | 1.5k/iter | NO | —
bench_002 | 15 | 31k tokens | 2.8k/iter | YES | context noise
bench_003 | 12 | 22k tokens | 1.9k/iter | BORDERLINE | specialization needed
```

### Dependencies
Phase 12 (needs evaluation framework).

---

## Phase 14: Dashboard (Days 25–27)

### Deliverables
- Simple web dashboard (Streamlit or FastAPI + HTML)
- System overview, context metrics, evaluation results
- Architecture history visualization

### Dependencies
Phase 12 (needs evaluation data).

---

## Build Order Summary

```
Phase 1  (Scaffolding)      ←── Start here
Phase 2  (Data Models)      ←── Parallel with Phase 1
Phase 3  (Tools)            ←── After Phase 2
Phase 4  (Planner)          ←── After Phase 2
Phase 5  (ReAct Executor)   ←── After Phase 3 + 4
Phase 6  (Context Manager)  ←── After Phase 5
Phase 7  (Evidence Store)   ←── After Phase 2
Phase 8  (Telemetry)        ←── After Phase 5
Phase 9  (Evaluator)        ←── After Phase 7 + 8
Phase 10 (Benchmark)        ←── After Phase 3
Phase 11 (Integration)      ←── After all above
Phase 12 (Eval Tests)       ←── After Phase 11
Phase 13 (Bottleneck)       ←── After Phase 12
Phase 14 (Dashboard)        ←── After Phase 12
```

## Critical Path

```
Phase 1 → Phase 2 → Phase 3 → Phase 5 → Phase 6 → Phase 11 → Phase 12
```

## Estimated Timeline

| Milestone | Phases | Days |
|---|---|---|
| Foundation | 1–2 | 3 |
| Core Agent | 3–5 | 9 |
| Context + Evidence | 6–7 | 12 |
| Observability | 8–9 | 15 |
| Benchmark + Integration | 10–11 | 20 |
| Evaluation + Analysis | 12–13 | 25 |
| Dashboard | 14 | 27 |

## MVP Definition of Done

- [ ] User submits a business question via API
- [ ] System creates a plan and executes via ReAct
- [ ] Tools are called and results parsed into context
- [ ] Evidence is collected and stored
- [ ] Final answer is produced with confidence score
- [ ] Telemetry records latency, cost, tokens, iterations
- [ ] Evaluator scores correctness, completeness, evidence quality
- [ ] 30 benchmark tasks run and produce evaluation report
- [ ] Context bottleneck detection runs and produces analysis
- [ ] All custom evaluation tests pass
