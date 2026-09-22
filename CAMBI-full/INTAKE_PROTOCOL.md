# AI Holdings Agency — Company-Wide Intake Protocol

**Effective Date:** 2026-06-19  
**Owner:** Chief Operating Officer  
**Last Updated:** 2026-06-19  

---

## 1. Executive Summary

This protocol defines how AI Holdings Agency receives, categorizes, prioritizes, routes, tracks, and escalates all incoming requests. The intake process is designed to be transparent, predictable, and responsive — ensuring no request falls through the cracks and all work aligns with company strategy.

**Key Principle:** Every request has a clear owner, a defined priority, a tracked path to completion, and a weekly visibility report to the CEO.

---

## 2. Request Categories and Initial Routing

### 2.1 Intake Categories

All incoming requests fall into one of these primary categories:

| Category | Description | Owner | SLA |
|----------|-------------|-------|-----|
| **Strategic Initiative** | Multi-team projects, capability builds, roadmap items | COO (Program Manager) | Scoped within 2 business days |
| **Operational Task** | Day-to-day work, process improvements, support needs | COO (Delivery Manager) | Assigned within 1 business day |
| **Technical Execution** | Code changes, infrastructure, deployments, testing | CTO (Technical Lead) | Triaged within 4 hours |
| **Research & Analysis** | Market research, technical exploration, competitive analysis | VP Research (Research Director) | Scoped within 3 business days |
| **Customer/Business Development** | Proposals, sales support, partnership inquiries | CRO (Sales Strategist) | Initial response within 4 hours |
| **Safety & Compliance** | Security reviews, compliance checks, risk assessments | Safety Auditor | Immediate review |
| **Communication & Visibility** | Presentations, documentation, internal comms | CMO (Presentation Specialist) | Scheduled within 2 business days |

### 2.2 Category Identification Logic

**For external requests:** Apply this decision tree:
1. Does it involve code/infrastructure? → Technical Execution
2. Does it involve customer/partner interaction? → Customer/Business Development
3. Does it involve strategic capability or roadmap? → Strategic Initiative
4. Does it involve exploration/learning? → Research & Analysis
5. Does it involve security/compliance? → Safety & Compliance
6. Otherwise → Operational Task

**For internal requests:** Apply the same logic, with owner determination as follows:
- Strategic: CEO or COO identifies and routes to Program Manager
- Operational: COO Delivery Manager fields requests and routes
- Technical: Engineering team self-routes or COO routes
- Research: VP Research fields through standing weekly intake
- Business: CRO fields through sales pipeline
- Safety: Safety Auditor self-routes from security reviews
- Communication: CMO fields from leadership requests

---

## 3. Intake Process

### 3.1 Request Submission

**Standard Intake Channels:**

1. **Issue Tracking System** (Primary)
   - All requests enter via the Paperclip issue system
   - Request template includes: category, priority (suggested), description, owner (optional), deadline (if external)
   - Assigned to COO (Delivery Manager) for triage by default

2. **Escalation Path** (For blocked/urgent items)
   - Direct to COO if blocked
   - Direct to CEO if involves strategy/priority conflicts
   - Direct to Safety Auditor if security concern

3. **Weekly Intake Standup** (For research/analysis)
   - VP Research holds weekly intake for research requests
   - Meeting: Tuesdays 10am
   - Output: Prioritized research queue for the week

### 3.2 Triage and Initial Assessment

**Performed by:** COO (Delivery Manager) for most requests; specialized owners for their domain

**Triage Gates:**

1. **Is this a valid request?**
   - Meets basic criteria (clear scope, reasonable timeline)
   - If no → Return to requester with clarification needed

2. **Should this be split into sub-tasks?**
   - If large (>5 days work) → Break into child issues
   - Each child has single owner and clear scope

3. **Is this blocked by dependencies?**
   - If yes → Document blockers, flag owner, set status to "blocked"
   - If no → Proceed to prioritization

4. **Is this a duplicate of existing work?**
   - If yes → Mark as duplicate, link to original, close
   - If no → Proceed

---

## 4. Prioritization Framework

### 4.1 Priority Levels

| Priority | Definition | Max Age | Action |
|----------|-----------|---------|--------|
| **P0: Critical** | Blocks revenue, breaks production, security incident | 4 hours | Immediate CEO notification |
| **P1: Urgent** | Affects multiple users, slips deadline, high impact | 1 day | Daily escalation review |
| **P2: High** | Important to roadmap, affects key metric | 3 days | Weekly review |
| **P3: Standard** | Regular operational work, planned roadmap | 2 weeks | Normal cadence |
| **P4: Low** | Nice-to-have, process improvement, backlog | 30 days | Backlog priority |

### 4.2 Priority Assignment Logic

**Applied at triage by the categorizing agent:**

- P0 if: Customer escalation + revenue impact, security vulnerability, production outage, legal/compliance breach
- P1 if: Deadline in <24 hours, affects 3+ teams, blocks roadmap critical path
- P2 if: Roadmap item, affects key metric, high business value
- P3 if: Standard operational work, no external deadline pressure
- P4 if: Backlog item, nice-to-have, internal process optimization

**Priority can be escalated by:** CEO, COO, affected team lead, or requester with justification

---

## 5. Work Routing and Ownership

### 5.1 Ownership Assignment

**Rule 1: Single Owner Per Task**
- Every task has exactly one owner (primary responsible party)
- Owner may have supporting team, but one person is accountable
- If unclear who owns it → COO assigns

**Rule 2: Department-Based Routing**

| Request Type | Primary Owner | Supporting Departments |
|--------------|---------------|----------------------|
| Strategic Initiative | Program Manager | All relevant departments |
| Operational Task | Delivery Manager | Department-specific owner |
| Technical Execution | Technical Lead | Engineering team |
| Research & Analysis | Research Director | Relevant domain expert |
| Customer/BD | Sales Strategist | Proposal Writer, Market Research |
| Safety & Compliance | Safety Auditor | Technical Lead (for technical issues) |
| Communication | Presentation Specialist | CMO oversight |

**Rule 3: Escalation Path for Unclear Routing**
- If no obvious owner → COO (Delivery Manager) holds for 1 day
- After 1 day unassigned → Escalate to COO
- After 2 days unassigned → Escalate to CEO

### 5.2 Task Definition at Assignment

When a task is assigned, the owner must define:

1. **Expected Outcome** — What "done" looks like
2. **Timeline** — When it will be completed (estimated vs. committed)
3. **Dependencies** — What else needs to happen first
4. **Resource Needs** — What team/budget/information is required
5. **Success Metrics** — How we'll know it worked
6. **Blocking Points** — What could prevent completion

If any of these are unclear, the task is not "owned" — it goes back to COO for refinement.

---

## 6. Tracking and Status Updates

### 6.1 Status Lifecycle

```
Submitted → Triaged → In Progress → In Review → Done
        ↓         ↓            ↓
      Blocked  Blocked  In Review (blocked)
```

**Status Definitions:**

- **Submitted:** Initial request received, awaiting triage
- **Triaged:** Assessed, prioritized, assigned (or returned for clarification)
- **In Progress:** Owner has started work, making forward progress
- **In Review:** Waiting on feedback, approval, or external dependency
- **Blocked:** Cannot proceed without unblocking action
- **Done:** Task completed, deliverable accepted
- **Cancelled:** No longer needed

### 6.2 Status Update Cadence

| Status | Update Frequency | Owner | Update To |
|--------|-----------------|-------|-----------|
| Submitted/Triaged | As it happens | Triage agent | Task link |
| In Progress | Daily standup | Owner | Their manager |
| In Review | On status change | Owner | Reviewer + COO |
| Blocked | Immediately | Owner | COO + blocker owner |
| Done | On completion | Owner | Requester + COO |

### 6.3 Visibility Requirements

**Owner Responsibility — Daily Updates:**
- If not in "Done" status and past 24 hours: post update in task
- Update must answer: "What's done since yesterday? What's next? Any blockers?"
- No update = flagged to manager for escalation

**Manager Responsibility — Weekly Review:**
- Review all reports' active tasks
- Flag any without status update
- Escalate age-based concerns to COO

---

## 7. Escalation and Blocking Protocol

### 7.1 When to Escalate

**Automatic escalation triggers:**

1. **Age-based:** Task exceeds max age for its priority level → escalate to next manager
2. **Blocker:** Task cannot proceed → escalate to COO (Delivery Manager) immediately
3. **Priority shift:** New information changes priority → escalate to COO
4. **Resource conflict:** Multiple teams need same resource → escalate to COO
5. **Decision needed:** Requires CEO judgment → escalate to CEO

### 7.2 Blocker Resolution Process

When a task is blocked:

1. **Identify the blocker** — What specifically prevents progress?
2. **Name the owner** — Who can unblock? (another task owner, external party, resource holder)
3. **Set escalation timeline** — How long to wait before escalating? (default: same day if P0, next day if P1+)
4. **Document in task** — "Blocked by X, waiting on Y, escalation to Z at T time"
5. **Escalate if timeline passes** — COO or CEO makes the call to override, defer, or find alternative

### 7.3 Escalation to CEO

**CEO involvement triggers:**

- P0 issues (automatic)
- Strategy conflict (multiple teams competing for same capability)
- External deadline pressure (customer/legal deadline at risk)
- Resource decision (need to hire, reallocate, or cancel other work)
- Unblocking deadlock (two teams blocked on each other)

**CEO decision turnaround:** 4 business hours maximum

---

## 8. Weekly Reporting and Review

### 8.1 Weekly Status Report (Every Friday)

**Owner:** Chief of Staff (compiles from team leads)

**Contents:**

1. **Completed Work** — Tasks moved to Done this week, with outcome summary
2. **In Progress Summary** — High-level status of active work, key metrics
3. **Blockers & Escalations** — Anything stuck, decisions needed, CEO input required
4. **Next Week Outlook** — Expected completions, risks, key dates
5. **Metrics** — Request volume, cycle time, on-time completion rate

**Distribution:** To CEO by EOD Friday; CEO reviews and provides strategic guidance by Monday AM

### 8.2 Weekly Intake Standup (Tuesdays)

**Owner:** COO (Delivery Manager) with representatives from each department

**Participants:** 
- COO (Delivery Manager)
- Program Manager
- Technical Lead (for CTO)
- Research Director
- Sales Strategist (for CRO)
- Safety Auditor
- CMO (or delegate)

**Agenda:**
1. Review P0/P1 items (10 min)
2. Triage new requests from past week (20 min)
3. Rebalance priorities (10 min)
4. Surface blockers and dependencies (10 min)
5. Next week planning (10 min)

---

## 9. Metrics and Health Checks

### 9.1 Key Metrics (Tracked Weekly)

| Metric | Target | Calculation | Owner |
|--------|--------|-------------|-------|
| **Incoming Request Volume** | Baseline | Count of new requests | COO |
| **Average Cycle Time** | 3-5 days | Done - Submitted date | COO |
| **On-Time Completion** | >90% | Completed by deadline / all P1+ | COO |
| **Blocker Resolution Time** | <1 day | Blocker raised - blocker resolved | COO |
| **P0 Response Time** | <4 hours | Submitted - initial response | COO |
| **Age of Oldest In-Progress Task** | <10 days | Now - oldest In Progress date | COO |

### 9.2 Health Status Definitions

| Status | Signal | Action |
|--------|--------|--------|
| **Green** | All metrics on target, no stuck work | Continue normal cadence |
| **Yellow** | 1-2 metrics off target, blockers <2 days old | COO escalates to leadership daily |
| **Red** | 3+ metrics off target, blockers >2 days old | CEO intervention, rebalance work |

---

## 10. Special Cases and Exceptions

### 10.1 Urgent Customer Requests

**Response Timeline:**
- Acknowledgment: within 1 hour
- Initial assessment: within 4 hours
- Fix or escalation path: within 24 hours

**Process:** CRO (Sales Strategist) → PM (if technical) → Owner + COO (if urgent replan needed)

### 10.2 Security/Compliance Flagged Items

**Immediate Actions:**
- Safety Auditor reviews immediately (same day)
- If breach risk: CEO notified within 2 hours
- If compliance risk: escalate to CFO for legal review

### 10.3 Cross-Team Dependencies

**When multiple teams need sequencing:**
1. Identify the critical path
2. Assign a Program Manager to coordinate
3. Set synchronization points (daily or every other day)
4. Escalate to COO if timeline slips

### 10.4 Unplanned Incidents or Emergencies

**P0 Protocol:**
1. Safety Auditor calls incident response (if security)
2. Technical Lead calls incident response (if technical outage)
3. CEO notified immediately
4. All other work deprioritized until resolved
5. Post-incident review within 24 hours

---

## 11. Roles and Responsibilities

### Chief Operating Officer (COO)
- Owns overall intake protocol health
- Makes priority arbitration decisions
- Reviews weekly metrics and health status
- Escalates to CEO when needed
- Conducts weekly intake standup

### Delivery Manager (reports to COO)
- Primary triage agent for most requests
- Assigns owners, sets timelines
- Tracks daily status updates
- Manages blocker escalation
- Produces weekly status report draft

### Program Manager (reports to COO)
- Owns strategic initiatives routing
- Manages cross-team dependencies
- Coordinates sync points
- Escalates multi-team conflicts

### Department Leads (CTO, VP Research, CRO, CMO, Chief of Staff)
- Route requests within their domain
- Own their department's daily standup
- Escalate blockers within 1 day
- Provide input to weekly report

### Individual Contributors
- Provide daily status updates when active
- Escalate blockers immediately to manager
- Participate in team standups
- Flag risks and dependencies early

---

## 12. Implementation Timeline

**Week 1 (Starting 2026-06-19):**
- Communicate protocol to all agents
- COO sets up intake tracking system
- First weekly intake standup (Tuesday)
- First weekly report (Friday)

**Week 2+:**
- Protocol runs in steady state
- Weekly metrics reviewed
- Continuous refinement based on feedback

---

## 13. Protocol Evolution

This protocol is not static. Changes are made when:

1. **Weekly metrics show consistent misalignment** — COO and CEO review and adjust
2. **Team feedback surfaces gaps** — Intake standups surface changes needed
3. **Company scale changes** — Protocol updates for new divisions or large hiring
4. **External environment changes** — Customer demand, market shifts, regulatory changes

**Change Process:**
1. COO identifies needed change
2. Propose to CEO + affected department heads
3. Get alignment within 3 business days
4. Implement with 1-week transition period
5. Document change and rationale

---

## 14. Contact and Escalation

**For clarification on this protocol:**
- COO: Primary contact for all intake questions
- Chief of Staff: For CEO-related process questions

**For urgent escalation:**
- Direct to COO: operational questions, blocking issues
- Direct to CEO: strategy conflicts, major rebalancing

**For protocol feedback:**
- Weekly intake standup discussion
- Or comment in the ORG_INTAKE_PROTOCOL issue

---

**Version:** 1.0  
**Last Review:** 2026-06-19  
**Next Review:** 2026-07-17  
**Owner:** Chief Operating Officer
