# CAMBI — How to Test Without Frontend

## Quick Start

```bash
# 1. Initialize databases (run once)
python3 -m app.api.main init-db

# 2. Run an investigation
python3 -m app.api.main investigate "Why did revenue decline?"

# 3. Run the evaluation test suite
python3 -m pytest evaluation/ -v
```

---

## Testing Methods

### Method 1: CLI Investigation (Interactive)

The main way to test. Ask any business question from the terminal:

```bash
# Basic usage
python3 -m app.api.main investigate "your question here"

# With category hint
python3 -m app.api.main investigate "Why are customers churning?" --category customers

# Verbose (shows plan)
python3 -m app.api.main investigate "Which products are most profitable?" --verbose
```

### Method 2: Python Script (Programmatic)

```python
from app.database import init_db
from app.domain.sample_data import init_sample_db
from app.agent.react_executor import ReActExecutor
from app.context.schemas import TaskDefinition, TaskCategory

# Initialize
init_db()
init_sample_db()

# Run investigation
executor = ReActExecutor()
task = TaskDefinition(
    question="Why did total revenue decline in August?",
    category=TaskCategory.REVENUE,
)
result = executor.execute(task)

# Inspect results
print(f"Answer: {result['answer']}")
print(f"Confidence: {result['confidence']}")
print(f"Evidence: {len(result['evidence'])} items")
print(f"Quality: {result['evaluation']['quality_score']:.1%}")
print(f"Cost: ${result['cost_usd']:.4f}")
print(f"Latency: {result['latency_ms']:.0f}ms")
```

### Method 3: Test Individual Components

```python
# Test tools
from app.tools.registry import ToolRegistry
registry = ToolRegistry()
result = registry.run("database", "SELECT * FROM products")
print(result.parsed_facts)

# Test context manager
from app.context.manager import ContextManager
ctx = ContextManager("test_exec")
ctx.set_task("Why did sales drop?")
ctx.add_observation("Revenue decreased 18%")
print(ctx.build_prompt("Why did sales drop?"))

# Test evidence store
from app.context.evidence_store import EvidenceStore
store = EvidenceStore("test_exec")
store.add("Revenue dropped 18%", "database", 0.9)
print(store.get_summary())

# Test planner
from app.agent.planner import Planner
from app.context.schemas import TaskDefinition
planner = Planner()
task = TaskDefinition(question="Why did revenue decline?")
plan = planner.create_plan(task, "exec_123")
for step in plan.steps:
    print(f"  {step.id}. {step.description} (tool: {step.tool_hint})")
```

### Method 4: Run Evaluation Suite

```bash
# Run all 96 tests
python3 -m pytest evaluation/ -v

# Run only latency tests
python3 -m pytest evaluation/test_latency.py -v

# Run only cost tests
python3 -m pytest evaluation/test_cost.py -v

# Run only correctness tests
python3 -m pytest evaluation/test_correctness.py -v

# Run only accuracy/surity tests
python3 -m pytest evaluation/test_accuracy.py -v

# Run only context efficiency tests
python3 -m pytest evaluation/test_context.py -v
```

### Method 5: Benchmark Runner

```bash
# Run full benchmark (30 tasks)
python3 -m evaluation.runner

# Run specific category
python3 -m evaluation.runner --category revenue

# Run single task
python3 -m evaluation.runner --task bench_001

# Save report to custom file
python3 -m evaluation.runner --output my_report.json
```

### Method 6: Direct Database Inspection

```bash
# Check CAMBI database
sqlite3 cambi.db "SELECT * FROM executions"
sqlite3 cambi.db "SELECT * FROM evidence"
sqlite3 cambi.db "SELECT * FROM evaluations"

# Check sample business database
sqlite3 sample_business.db "SELECT * FROM sales"
sqlite3 sample_business.db "SELECT * FROM products"
```

---

## What Each Test Validates

| Test Suite | What It Checks | Pass Criteria |
|---|---|---|
| `test_latency.py` | Total time, per-iteration, planner, tool calls | < 60s total, < 10s per iteration |
| `test_cost.py` | Per-task budget, average, efficiency | < $0.50 per task, < $15 total |
| `test_correctness.py` | Fact coverage, evidence backing, answer structure | ≥ 80% fact coverage, ≥ 2 evidence items |
| `test_accuracy.py` | Confidence calibration, over/underconfidence | ≤ 15% overconfident, ≥ 75% confidence on correct answers |
| `test_context.py` | Growth rate, compaction, budget compliance | ≤ 32k tokens peak, evidence preserved |

---

## Sample Questions to Test

```bash
# Revenue
python3 -m app.api.main investigate "Why did total revenue decline in August compared to July?"
python3 -m app.api.main investigate "Which product line is driving the most revenue growth?"

# Profitability
python3 -m app.api.main investigate "Why did profit margins shrink this quarter?"
python3 -m app.api.main investigate "Are we making a profit after all costs?"

# Customers
python3 -m app.api.main investigate "Why is customer churn increasing?"
python3 -m app.api.main investigate "Which customer segments are most valuable?"

# Inventory
python3 -m app.api.main investigate "Why are products frequently going out of stock?"
python3 -m app.api.main investigate "Which products are overstocked?"

# Expenses
python3 -m app.api.main investigate "Why did operating expenses increase?"
python3 -m app.api.main investigate "Which departments are overspending?"

# Cross-domain
python3 -m app.api.main investigate "What is the overall health of the business?"
python3 -m app.api.main investigate "Which problem should management address first?"
```

---

## Viewing Raw Data

```bash
# List available tools
python3 -m app.api.main tools

# Inspect sample data
sqlite3 sample_business.db "SELECT name, price, cost FROM products"
sqlite3 sample_business.db "SELECT p.name, SUM(s.revenue) FROM sales s JOIN products p ON s.product_id = p.id GROUP BY p.name"
sqlite3 sample_business.db "SELECT name, segment, lifetime_value FROM customers"
```

---

## Architecture Without LLM

The current MVP uses **rule-based action selection** instead of an LLM. This means:

- The system follows a fixed plan and queries the database
- It collects raw data as evidence
- It does NOT analyze or reason about the data
- Answer quality will be low (it reports data, not insights)

To get meaningful answers, connect an LLM by:
1. Set `CAMBI_LLM_API_KEY` environment variable
2. Replace the `_decide_action` method in `app/agent/react_executor.py` with LLM calls
3. The planner, context manager, and evaluator are already LLM-agnostic
