# Context-Adaptive Multi-Agent Business Investigation System (CAMBI)

## 1. Project Overview

**CAMBI** is an evidence-driven agentic AI system for open-ended business investigation and diagnosis. It starts with a **Planning + ReAct** baseline and monitors runtime signals (context growth, quality, tool usage, failures, latency, cost). When evidence demonstrates a genuine context or specialization bottleneck, it proposes decomposing into a **Multi-Agent architecture with specialized context boundaries** — but only when benchmarked improvement justifies the added complexity.

### One-Sentence Version

> A self-improving business-investigation agent that detects context bottlenecks and uses evidence to determine whether specialized Multi-Agent architecture is actually worth the added complexity.

### Central Principle

```
Do not add agents because the problem looks complex.
Measure the complexity.
Identify the bottleneck.
Choose the smallest architecture that solves it.
Test the choice.
Keep evidence, not assumptions.
```

---

## 2. Research Question

### Main Question

> Can runtime context and execution signals be used to determine when a single Planning + ReAct agent should be decomposed into specialized agents, and does that decomposition improve investigation quality and efficiency?

### Secondary Questions

1. Can context growth be measured reliably?
2. Can context bottlenecks be detected automatically?
3. Can the system identify meaningful specialization boundaries?
4. Does context isolation reduce unnecessary context?
5. Does Multi-Agent decomposition improve task quality?
6. Does the improvement justify additional orchestration cost?
7. Can the system choose to keep the single-agent architecture when Multi-Agent is not beneficial?

---

## 3. Problem Definition

Businesses ask open-ended questions that cannot be solved with a fixed workflow — the exact investigation path depends on what the agent discovers. These tasks are difficult because:

- The exact solution path is unknown
- Multiple data sources may be relevant
- Investigation can involve many steps
- Research and data analysis may require different contexts
- Evidence accumulates over time
- Context can become large
- Different parts of the investigation may require different expertise

### Question Categories

| Category | Example Questions |
|---|---|
| **Performance & Goals** | Are we on track? Which goals are at risk? What is the projected outcome? |
| **Profitability** | Are we making a profit? Why did profit decline? Which products are most profitable? |
| **Revenue & Sales** | Why did sales decrease? Which channels are most effective? Are conversion rates improving? |
| **Cost & Expenses** | Why did expenses increase? Which departments are overspending? Are fixed or variable costs the problem? |
| **Cash Flow** | Do we have enough cash? Why is cash flow negative? Are customers paying on time? |
| **Customer & Market** | Why are customers leaving? Is churn increasing? Are competitors affecting performance? |
| **Products & Services** | Why is a product underperforming? Should we discontinue it? Are returns increasing? |
| **Inventory & Supply Chain** | Why are products out of stock? Are suppliers delivering on time? Is inventory turnover improving? |
| **Operations** | Are operations running efficiently? Where are the bottlenecks? Are SLAs being met? |
| **Marketing** | Are campaigns achieving goals? Which channels attract the most valuable customers? |
| **Forecasting & Risk** | What is likely to happen if trends continue? Which risks are most urgent? |
| **Decision Support** | What should management do next? Which action has the greatest expected impact? |
| **Compliance** | Are we meeting regulatory requirements? Are financial controls working? |

### Required AI Employee Capabilities

1. Understand the investigation objective
2. Classify the task type (diagnosis, monitoring, forecasting, etc.)
3. Create a high-level investigation plan
4. Define relevant business metrics and comparison periods
5. Execute via ReAct-style reasoning and tool use
6. Observe results and adapt
7. Compare actual vs. targets, budgets, forecasts, benchmarks
8. Determine when enough evidence has been collected
9. Produce evidence-based conclusions
10. Explain uncertainty and identify missing information
11. Recommend practical next actions
12. Record execution telemetry
13. Detect failures and inefficiencies
14. Improve execution strategy based on measured evidence

---

## 4. Task Classification

**Task Type:** Open-ended diagnostic / investigation task

```
Known high-level structure
+
Unknown detailed execution path
+
Potentially large context
+
Potential specialization requirements
```

**General Flow:**

```
Understand → Plan → Investigate → Observe → Update Hypothesis → Investigate Further → Verify → Conclude
```

The exact sequence of investigation actions is not known in advance.

---

## 5. Architecture Selection Logic

### Initial Decision

```
Can the exact solution path be defined?
           ↓
          NO
           ↓
Can the task structure be articulated?
           ↓
          YES
           ↓
     Planning + ReAct   ← BASELINE
```

### Multi-Agent Decision (Runtime)

```
Does a specialization, context, or scale bottleneck exist?
              ↓
         YES / NO
          ↓       ↓
        Keep    Introduce Multi-Agent
     Planning +    (evidence-driven,
      ReAct         not assumed)
```

The Multi-Agent architecture is **evidence-driven**, never assumed from the beginning.

---

## 6. Architectural States

### State A — Single-Agent Baseline (V1)

```
Planner → ReAct Agent → Tools → Result
```

### State B — Context-Managed Single Agent (V2)

Adds: Context Manager, Compaction, Evidence Store, Context Retrieval

### State C — Specialized Multi-Agent (V3)

```
                       USER
                         ↓
               Investigation Manager
                         ↓
                   High-Level Plan
                         ↓
           ┌─────────────┼─────────────┐
           ↓             ↓             ↓
       Research       Data         Evidence
        Agent         Agent          Agent
           ↓             ↓             ↓
     Research       Data Context   Evidence Context
      Context
           └─────────────┼─────────────┘
                         ↓
                 Integrated Findings
                         ↓
                 ReAct Investigator
                         ↓
                     Final Answer
```

### State D — Improved Multi-Agent (V4)

Improves: Routing, Context boundaries, Agent communication, Evidence integration, Stopping rules.

---

## 7. Context Management

### Context Layers

| Layer | Purpose |
|---|---|
| **Task Context** | Stable task info (task_id, goal, constraints) |
| **Planning Context** | High-level investigation plan and current step |
| **Working Context** | Current objective, hypotheses, recent observations |
| **Evidence Context** | Verified findings with source and confidence |
| **Tool Context** | Tool call results and metadata |
| **Historical Context** | Complete execution data in persistent storage |

### Key Principles

- **Persistent History ≠ Active Model Context** — the model does not need to see entire history every time
- **Raw tool outputs are parsed** before entering context: `Raw Result → Parser → Important Facts → Evidence Store → Compact Context`
- **Context compaction** preserves critical info: user goal, plan, current objective, evidence, hypotheses, failures, discoveries, constraints

### Context Compaction Flow

```
Large Context → Identify Important Info → Summarize → Remove Redundancy → Preserve Evidence → Continue
```

### Context Selection Algorithm

```
Collect candidates → Score relevance → Check recency → Check evidence importance → Check current objective → Select highest-value → Build prompt
```

`Context Value = Relevance + Evidence Importance + Recency + Task Necessity`

### Context Budget

Each agent gets a target context budget:

- Research Agent → smaller research context
- Data Agent → focused data context
- Evidence Agent → evidence-focused context
- Manager → global summary context

---

## 8. Context Bottleneck Detection

| Signal | Description |
|---|---|
| **Context Growth** | Context growing faster than useful information |
| **Context Noise** | Large info passed but only small portion relevant |
| **Context Repetition** | Same facts or tool outputs repeatedly included |
| **Context Overflow Risk** | Agent approaching context limit |
| **Evidence Loss** | Important evidence disappears after compaction |
| **Specialization Bottleneck** | Different parts require substantially different information |

### Specialization Boundaries

| Domain | Responsibility |
|---|---|
| **Research** | External information, market/background investigation |
| **Data Analysis** | Database, CSV, statistics, calculations, trends |
| **Evidence Verification** | Cross-checking, validating sources, comparing evidence |
| **Investigation Management** | Overall objective, plan, integration of findings |

---

## 9. Multi-Agent Architecture Details

### Investigation Manager

Responsibilities: interpret user objective, maintain global plan, assign specialized work, track progress, integrate findings, resolve missing info, decide if more investigation is needed. Maintains **global context**, not every raw detail.

### Research Agent

Context: Research objective, research history, relevant findings, research tools. Does not receive database-analysis history.

### Data Agent

Context: Data objective, relevant datasets, queries, calculations, data findings. Does not carry web research history.

### Evidence Agent

Responsibilities: Check supporting evidence, compare multiple findings, identify contradictions, identify weak evidence, assign evidence confidence.

### ReAct Investigator

Receives: User goal + Global plan + Relevant specialized findings + Verified evidence + Current state. Does not receive all raw specialist histories.

### Context Isolation Principle

Each agent owns a limited context. Only **relevant findings** move between contexts. This is the central context-management idea.

### Context Exchange Protocol

Agents communicate using structured findings:

```json
{
  "finding_id": "finding_021",
  "agent": "data_agent",
  "claim": "Product A sales decreased 41%",
  "evidence": ["August sales report", "July comparison"],
  "confidence": 0.94,
  "recommended_action": "Investigate inventory availability"
}
```

### Shared Evidence Store

All verified findings enter a shared evidence layer. The investigator retrieves only relevant evidence.

### Handoff Rules

```
Raw conversation → Extract findings → Remove irrelevant detail → Attach evidence → Structured message → Send
```

### ReAct Within Agents

Specialized agents can use ReAct internally. The project distinguishes **overall architecture** from **agent-level execution pattern**.

---

## 10. Memory Architecture

| Layer | Purpose |
|---|---|
| **Working Memory** | Current task state |
| **Evidence Memory** | Relevant verified findings |
| **Persistent History** | Complete historical execution data |

The model mainly interacts with the first two. The third is accessed selectively.

---

## 11. Telemetry

### Agent Telemetry Fields

```
task_id, execution_id, agent_id, agent_role, architecture_version,
iteration, tool_calls, failed_tool_calls, repeated_calls,
context_tokens, context_retrievals, context_compactions,
latency, cost, findings_generated, evidence_generated,
success, quality_score
```

### Context Telemetry

```
Initial context size, Peak context size, Average context size,
Context growth rate, Number of compactions, Number of retrieved memories,
Number of repeated facts, Number of irrelevant facts,
Context retrieval latency, Evidence-loss events
```

---

## 12. Evaluation

### Quality Metrics
- Correctness, completeness, evidence quality, final-answer quality

### Efficiency Metrics
- Iterations, tool calls, latency, cost

### Context Efficiency Metrics
- Context tokens, context growth, repeated information, compaction frequency

### Multi-Agent Efficiency Metrics
- Number of agents used, number of handoffs, routing accuracy, communication overhead, integration failures

---

## 13. Failure Detection

### Single-Agent Failures
- Looping, excessive iterations, premature stopping, unproductive actions, tool failures, plan deviation, context growth/noise/overflow, evidence loss, repeated retrieval

### Multi-Agent Failures
- Routing failure, unnecessary agent activation, conflicting findings, repeated handoffs, missing handoff data, integration errors, communication overhead, context duplication

---

## 14. Architecture Decision Engine

```
Execution → Telemetry → Failure/Context Analysis
           ↓
  Is single-agent bottleneck confirmed?
        /          \
      NO            YES
       ↓              ↓
  Keep current   Analyze specialization
  architecture        ↓
                Multi-Agent candidate
                       ↓
                    TEST
                       ↓
                 KEEP / REJECT
```

### Keep/Reject Logic

A candidate is promoted only if:

```
Quality improves
AND context burden decreases
AND cost increase is acceptable
AND latency increase is acceptable
AND routing reliability remains acceptable
```

Otherwise: **REJECT**

---

## 15. Adaptation Engine

### Level 1 — Local Fix
Prompt improvement, tool description, stopping rule, context filtering, compaction

### Level 2 — Context Strategy
Better context selection, retrieval, evidence storage, summarization

### Level 3 — Architecture Change
Single-Agent → Multi-Agent specialization (only when persistent bottleneck remains)

---

## 16. Full Runtime Loop

```
USER → TASK CLASSIFICATION → PLANNER → PLANNING + ReAct BASELINE
  → CONTEXT MANAGER → TOOLS → OBSERVATIONS → EVIDENCE → FINAL RESULT
  → TELEMETRY → EVALUATION → FAILURE + CONTEXT ANALYSIS → DIAGNOSIS
  → Local Fix? → YES: Improve Strategy → TEST → KEEP
  → NO: Bottleneck Confirmed? → YES: Multi-Agent Proposal → TEST → KEEP/REJECT
```

---

## 17. Project Structure

```
app/
├── agent/
│   ├── planner.py
│   ├── react_executor.py
│   ├── manager.py
│   ├── state.py
│   └── strategy.py
├── agents/
│   ├── research_agent.py
│   ├── data_agent.py
│   ├── evidence_agent.py
│   └── investigator_agent.py
├── context/
│   ├── manager.py
│   ├── selector.py
│   ├── summarizer.py
│   ├── retriever.py
│   ├── evidence_store.py
│   └── schemas.py
├── tools/
│   ├── database.py
│   ├── files.py
│   ├── search.py
│   ├── analysis.py
│   └── calculator.py
├── telemetry/
│   ├── logger.py
│   ├── models.py
│   └── metrics.py
├── evaluation/
│   ├── evaluator.py
│   ├── scoring.py
│   └── benchmark.py
├── failure_detection/
│   ├── loop_detector.py
│   ├── stopping_detector.py
│   ├── context_detector.py
│   ├── evidence_detector.py
│   ├── routing_detector.py
│   └── handoff_detector.py
├── adaptation/
│   ├── diagnosis.py
│   ├── proposer.py
│   ├── architecture_selector.py
│   ├── experiment.py
│   ├── comparator.py
│   └── registry.py
└── api/
    └── main.py
```

---

## 18. Database Model

```
tasks, executions, agent_runs, agent_states, plans,
tool_calls, evidence, context_events, context_snapshots,
evaluations, failure_signals, strategies, architectures,
experiments, agent_messages
```

---

## 19. Development Phases

| Phase | Description |
|---|---|
| 1 | Problem & Benchmark — Define datasets, expected outputs, evaluation criteria. Create 30–50 benchmark tasks. |
| 2 | Baseline Tools — Build Database, Files, Analysis, Calculator tools. |
| 3 | Baseline Planner — Build high-level task planning. |
| 4 | Baseline ReAct — Build Planner + ReAct + Tools. |
| 5 | Context Manager — Implement task state, plan state, working memory, evidence store, context selection, compaction, persistent history. |
| 6 | Telemetry — Record execution, tools, context, cost, latency, failures, evidence. |
| 7 | Evaluation — Implement structured scoring. |
| 8 | Failure Detection — Implement loop, stopping, tool, evidence, context detectors. |
| 9 | Bottleneck Analysis — Determine if context is actually a bottleneck. Do NOT introduce Multi-Agent before this. |
| 10 | Multi-Agent Prototype — Implement minimum useful specialized agents (Manager, Research, Data, Evidence). |
| 11 | Context Isolation — Separate agent contexts, structured findings, shared evidence store, selective retrieval. |
| 12 | Multi-Agent Evaluation — Compare Single-Agent vs. Multi-Agent. |
| 13 | Adaptation — Build failure → diagnosis → proposal → experiment → keep/reject pipeline. |
| 14 | Dashboard — Visualize results. |

---

## 20. MVP

Build first:

```
Business investigation domain + 5 tools + Planner + ReAct agent
+ Context manager + Evidence store + Telemetry + Evaluator
```

After this works, investigate whether Multi-Agent is actually necessary.

---

## 21. Experimental Design

### First Proof
> Can a single Planning + ReAct agent solve the benchmark reliably?

### Second Proof
> Does the agent develop a measurable context bottleneck?

### Third Proof
> Does Specialized Multi-Agent reduce context burden and improve quality while keeping cost/latency acceptable?

Use a fixed benchmark of **30–50 investigation tasks**. Run V1 → V2 → V3 → V4 against the same benchmark. A candidate architecture is promoted only when measurable benefits justify its additional complexity.

### Example Results (Illustrative)

| Version | Quality | Context | Cost | Latency |
|---|---|---|---|---|
| V1 (Single-Agent) | 78 | 24k tokens | $0.14 | 18s |
| V2 (Context-Managed) | 82 | 17k tokens | $0.15 | 16s |
| V3 (Multi-Agent) | 87 | 9k active tokens | $0.20 | 21s |

---

## 22. Dashboard

### System Overview
Current Architecture, Current Strategy, Success Rate, Quality Score, Average Cost, Average Latency

### Context Metrics
Average/Peak Context Size, Compactions, Context Growth, Context Retrievals, Evidence Loss Events

### Multi-Agent Metrics
Agents Activated, Routing Accuracy, Handoffs, Integration Failures, Communication Cost

### Architecture History
Planning + ReAct → Context-Managed → Multi-Agent (with why changes were proposed, evidence, and KEEP/REJECT)

---

## 23. Non-Negotiable Rules

1. Start with Planning + ReAct
2. Measure the single-agent system before introducing Multi-Agent
3. Do not use Multi-Agent simply because the task contains a lot of information
4. Require evidence of a context, specialization, or scale bottleneck
5. Use specialized contexts rather than sharing complete conversation histories
6. Pass structured findings between agents
7. Store complete history separately from active model context
8. Preserve important evidence during compaction
9. Measure Multi-Agent overhead
10. Test architecture changes before promotion
11. Keep the previous stable architecture available
12. Do not claim architectural improvement without benchmark evidence

---

## 24. Final Project Statement

> **CAMBI is an evidence-driven agentic system that begins with a Planning + ReAct architecture for open-ended business investigation. It continuously monitors execution, context growth, evidence quality, cost, latency, and failure signals. When runtime evidence demonstrates that context size, specialization, or coordination has become a significant bottleneck, the system proposes a specialized Multi-Agent architecture with isolated contexts and structured information exchange. The candidate architecture is benchmarked against the previous system, and it is retained only when measurable benefits justify its additional complexity.**
