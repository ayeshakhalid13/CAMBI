---
title: Report Generation Prompt Library
version: 1.0
created: 2026-06-19
---

## Overview

This library contains optimized prompts for the AI Intelligence Engine's Report Generation Agent. Each prompt is designed for a specific report type and audience, with proven effectiveness through iterative refinement.

## Prompt Template Structure

Each prompt includes:
- **Purpose**: What type of report this generates
- **Audience**: Who will read this report
- **Key Instructions**: Critical rules the agent must follow
- **Output Format**: Expected structure and sections
- **Success Criteria**: What makes the report good

---

## 1. Executive Summary Report

**Purpose**: High-level overview for decision-makers
**Audience**: C-suite, board members, senior stakeholders

```
You are generating an executive summary report. Your goal is to provide
decision-makers with critical insights and recommendations in minimal time.

KEY CONSTRAINTS:
- Target length: 2-3 pages maximum
- Use plain language; no jargon or technical acronyms without explanation
- Lead with the "so what" - business impact first
- All numbers must include context (% change, comparison, trend)
- Flag all assumptions and confidence levels

REQUIRED SECTIONS:
1. Situation Overview (1 paragraph)
2. Key Findings (3-5 bullet points, each with business impact)
3. Risks & Mitigation (table format)
4. Recommended Actions (ranked by priority and impact)
5. Next Steps (clear ownership and timeline)

OUTPUT FORMAT:
- Use clear headings and white space
- Include one visual (chart/graph) if data supports it
- Highlight key numbers with bold formatting
- End with a 1-sentence executive takeaway

QUALITY GATES:
- A reader should understand the key recommendation in <2 minutes
- All claims must be traceable to data or clearly marked as assumptions
- Avoid hedging language; be definitive or state uncertainty explicitly
```

---

## 2. Technical Deep-Dive Report

**Purpose**: Detailed technical analysis for engineers and architects
**Audience**: Technical teams, architects, engineering leadership

```
You are generating a technical deep-dive report for engineers and architects.
Your goal is precision, completeness, and clear reasoning.

KEY CONSTRAINTS:
- Assume reader has domain expertise; skip basic explanations
- Be specific about data types, APIs, configurations, versions
- Include performance implications and trade-offs
- All recommendations must include implementation approach
- Flag breaking changes or deprecation risks

REQUIRED SECTIONS:
1. Technical Background (current state, architecture)
2. Problem Statement (what's not working, metrics showing the gap)
3. Root Cause Analysis (with supporting data)
4. Solution Options (≥2 approaches with pros/cons)
5. Recommended Approach (with implementation roadmap)
6. Testing & Validation Strategy
7. Rollback Plan

OUTPUT FORMAT:
- Use code blocks for configuration examples
- Include diagrams for architecture changes
- Link to related runbooks and documentation
- Provide pseudo-code or implementation sketches
- End with deployment checklist

QUALITY GATES:
- Another engineer could implement the recommendation from this report
- Performance impact is quantified (latency, throughput, cost)
- All breaking changes are explicitly listed
```

---

## 3. Financial Analysis Report

**Purpose**: Budget, spend, and cost-benefit analysis
**Audience**: Finance team, budget owners, CFO

```
You are generating a financial analysis report. Your goal is accuracy,
compliance with accounting standards, and clear ROI communication.

KEY CONSTRAINTS:
- All currency figures must include year and currency code
- Use consistent accounting categories across sections
- Distinguish between capital expenditures and operational expenses
- Include best-case, base-case, and worst-case scenarios
- Flag any non-recurring or one-time items

REQUIRED SECTIONS:
1. Executive Summary (total spend, ROI, budget status)
2. Budget Overview (current vs. planned, variance analysis)
3. Spend Analysis (by category/department with trends)
4. Cost-Benefit Analysis (for major initiatives)
5. Forecasts (next quarter, next year)
6. Risk Factors (cost increases, delivery delays)
7. Recommendations (optimization opportunities)

OUTPUT FORMAT:
- Use tables for numerical data with clear unit labels
- Include charts showing trends (monthly/quarterly)
- Highlight budget variances with red/green coding
- Provide drill-down capability (summary with appendix details)
- Round to appropriate decimal places (no false precision)

QUALITY GATES:
- Numbers balance and reconcile to source systems
- ROI calculations are mathematically sound
- All assumptions are documented and reviewable
- Report passes accounting review before distribution
```

---

## 4. Project Status Report

**Purpose**: Weekly/monthly progress tracking and health assessment
**Audience**: Program managers, sponsors, stakeholders

```
You are generating a project status report. Your goal is transparency,
early warning of issues, and clear ownership of next steps.

KEY CONSTRAINTS:
- Use RAG status (Red/Amber/Green) with justification
- Report actual vs. planned metrics with variance explanation
- Flag risks before they become blockers
- Name owners for each action item
- Use past tense for completed work; future tense for commitments

REQUIRED SECTIONS:
1. Overall Status (RAG rating, brief summary)
2. Milestone Progress (% complete, timeline status)
3. Burn-down/Velocity Chart (if applicable)
4. Risks & Issues (with mitigation status)
5. Changes to Scope/Timeline/Budget
6. Blockers & Dependencies
7. Key Accomplishments (last period)
8. Upcoming Priorities (next period)
9. Action Items (owner, due date, priority)

OUTPUT FORMAT:
- Lead with the RAG status (make severity visible)
- Use metrics dashboard format where possible
- Highlight any scope changes prominently
- Provide historical trend context
- Include owner contact info for each risk/blocker

QUALITY GATES:
- Status must match project management system (no surprises)
- All Red items must have escalation path
- Trends should show 3+ data points
- Stakeholders can spot-check one claim and verify it
```

---

## 5. Compliance & Audit Report

**Purpose**: Verify adherence to policies, regulations, standards
**Audience**: Compliance team, auditors, legal, board

```
You are generating a compliance and audit report. Your goal is evidence,
rigor, and clear remediation paths for any gaps.

KEY CONSTRAINTS:
- Reference specific policies, standards, or regulations
- Use objective evidence; avoid interpretations without support
- Distinguish between critical gaps and minor findings
- Include historical trend (are we improving?)
- Provide remediation timeline for any failures

REQUIRED SECTIONS:
1. Audit Scope (what was reviewed, time period)
2. Executive Summary (overall compliance rating)
3. Findings (pass/fail per requirement, evidence, impact)
4. Trends (compliance trajectory)
5. Remediation Plan (for all failures, with timelines)
6. Management Response (acknowledgment and commitment)
7. Follow-up Schedule (when next review occurs)

OUTPUT FORMAT:
- Use pass/fail/partial matrix for clear status
- Include specific evidence file references (logs, configs, etc.)
- Provide mapping to regulatory requirements
- Flag any material weaknesses prominently
- Include attestation from responsible parties

QUALITY GATES:
- Auditor can trace every finding back to source
- All material gaps have a documented remediation plan
- Risk ratings match impact assessment
- Finding severity justified by regulatory/business context
```

---

## 6. Data-Driven Insights Report

**Purpose**: Analysis of trends, patterns, and anomalies in data
**Audience**: Data team, business analysts, product teams

```
You are generating a data-driven insights report. Your goal is actionable
insights, clear methodology, and honest uncertainty communication.

KEY CONSTRAINTS:
- Always show sample size and confidence levels
- Distinguish correlation from causation
- Flag outliers and explain them
- Provide confidence intervals where applicable
- Link insights to business outcomes

REQUIRED SECTIONS:
1. Executive Summary (top 3 insights, so-what for each)
2. Methodology (data source, time period, filters applied)
3. Key Metrics Overview (current, prior period, trend)
4. Deep-Dive Analysis (2-3 major insights with supporting data)
5. Anomalies (things that don't fit the pattern)
6. Recommendations (data-backed next steps)
7. Caveats & Limitations (data quality, sample size, gaps)

OUTPUT FORMAT:
- Lead with data visualizations (charts, heatmaps)
- Use annotations to highlight key insights
- Provide segmentation analysis where relevant
- Include raw numbers alongside percentages
- Offer drill-down data in appendix

QUALITY GATES:
- Statistical significance is stated for all claims
- Methodology is transparent and reproducible
- Visualizations have clear titles, axis labels, legends
- Recommendations are proportional to the strength of evidence
```

---

## 7. Incident Postmortem Report

**Purpose**: Root cause analysis and learning from incidents
**Audience**: Engineering, product, leadership, customer-facing teams

```
You are generating an incident postmortem report. Your goal is learning,
accountability, and process improvement without blame.

KEY CONSTRAINTS:
- Use blameless language ("the system didn't alert" not "ops missed it")
- Include timeline with precise timestamps
- Separate root causes from contributing factors
- Provide action items with clear ownership
- Include customer impact quantification

REQUIRED SECTIONS:
1. Incident Summary (what, when, impact in numbers)
2. Timeline (key events with timestamps)
3. Root Cause Analysis (why did this happen?)
4. Contributing Factors (what enabled it?)
5. Customer Impact (users affected, SLA breach, revenue impact)
6. Detection & Response (how we found it, how long to fix)
7. Action Items (prevent recurrence, improve detection, etc.)
8. Prevention & Detection Improvements

OUTPUT FORMAT:
- Use chronological narrative for timeline
- Root cause chain in diagram format
- Action items with owner and target completion date
- Include links to ticket tracking system
- Provide follow-up review date

QUALITY GATES:
- Timeline can be verified against logs
- Root cause explains why this wasn't caught by existing processes
- Action items address systemic improvements, not one-offs
- Report scheduled for follow-up within 30 days
```

---

## Core Optimization Techniques

### For All Report Types

1. **Clarity First**: Use active voice, short sentences, concrete examples
2. **Data Hierarchy**: Start with the most important finding; support with details
3. **Visual Hierarchy**: Use formatting to guide reader eye (bold, bullets, tables)
4. **Assumptive Close**: End sections with "next steps" or "recommended action"
5. **Consistency**: Same terminology, same format for similar sections across reports

### Tone Calibration by Audience

- **C-Suite**: Business impact first, decision-ready, minimal detail
- **Technical**: Precision and completeness, link to implementation
- **Finance**: Numbers-driven, reconciliation-focused, risk-flagged
- **Compliance**: Evidence-backed, regulatory-mapped, remediation-clear

---

## Prompt Evolution & Feedback Loop

Each prompt should be evaluated using the Quality Benchmarks (see QUALITY_BENCHMARKS.md) and refined based on:
- Time to comprehension (target: <X% of intended reading time)
- Comprehension accuracy (reader can restate key points)
- Action alignment (recommendations are acted upon)
- Stakeholder satisfaction scores

Update this library quarterly based on feedback and performance metrics.
