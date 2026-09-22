"""
CAMBI Benchmark Tasks — 30 business investigation tasks with expected facts.

Each task has:
  - task_id: unique identifier
  - question: the business question
  - category: question category
  - difficulty: easy / medium / hard
  - expected_facts: list of facts the answer MUST contain
  - key_metrics: specific numbers or entities that should appear
  - data_hint: which data sources are relevant
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class BenchmarkTask:
    task_id: str
    question: str
    category: str
    difficulty: str
    expected_facts: List[str]
    key_metrics: List[str] = field(default_factory=list)
    data_hint: str = ""


BENCHMARK_TASKS: List[BenchmarkTask] = [
    # ── Revenue & Sales (5 tasks) ──────────────────────────────────
    BenchmarkTask(
        task_id="bench_001",
        question="Why did total revenue decline in August compared to July?",
        category="revenue",
        difficulty="medium",
        expected_facts=[
            "Total revenue declined by approximately 18%",
            "Product A was responsible for the majority of the decline",
            "Product A had a 12-day stockout period in August",
        ],
        key_metrics=["18%", "Product A", "12 days"],
        data_hint="sales, inventory",
    ),
    BenchmarkTask(
        task_id="bench_002",
        question="Which product line is driving the most revenue growth this quarter?",
        category="revenue",
        difficulty="easy",
        expected_facts=[
            "Product line X grew revenue by approximately 25%",
            "Growth was driven primarily by the North region",
            "Growth rate exceeded the quarterly forecast by 10 percentage points",
        ],
        key_metrics=["25%", "North region", "10 percentage points"],
        data_hint="sales",
    ),
    BenchmarkTask(
        task_id="bench_003",
        question="Are sales representatives meeting their individual targets?",
        category="sales",
        difficulty="medium",
        expected_facts=[
            "7 out of 12 reps are on track to meet targets",
            "3 reps are significantly behind (below 60% attainment)",
            "Top performer is at 145% attainment",
        ],
        key_metrics=["7 out of 12", "60%", "145%"],
        data_hint="sales, targets",
    ),
    BenchmarkTask(
        task_id="bench_004",
        question="Is our sales pipeline large enough to meet next quarter's revenue target?",
        category="sales",
        difficulty="hard",
        expected_facts=[
            "Pipeline value is $2.4M against a $3M target",
            "Pipeline coverage ratio is 0.8x (below the recommended 3x)",
            "Win rate would need to increase from 25% to 35% to close the gap",
        ],
        key_metrics=["$2.4M", "$3M", "0.8x", "25%", "35%"],
        data_hint="sales, pipeline",
    ),
    BenchmarkTask(
        task_id="bench_005",
        question="Why did conversion rates drop in September?",
        category="sales",
        difficulty="medium",
        expected_facts=[
            "Conversion rate fell from 12% to 8%",
            "The decline was concentrated in the online channel",
            "Lead quality from paid campaigns decreased after budget reallocation",
        ],
        key_metrics=["12%", "8%", "online channel"],
        data_hint="sales, marketing",
    ),

    # ── Profitability (5 tasks) ────────────────────────────────────
    BenchmarkTask(
        task_id="bench_006",
        question="Why did profit margins shrink this quarter?",
        category="profitability",
        difficulty="medium",
        expected_facts=[
            "Gross margin fell from 42% to 37%",
            "Cost of goods increased by 12% while revenue grew only 3%",
            "Raw material costs were the primary driver",
        ],
        key_metrics=["42%", "37%", "12%", "3%"],
        data_hint="financials, expenses",
    ),
    BenchmarkTask(
        task_id="bench_007",
        question="Which business units are profitable and which are loss-making?",
        category="profitability",
        difficulty="easy",
        expected_facts=[
            "Units A and B are profitable ( margins above 20%)",
            "Unit C is loss-making with a -5% margin",
            "Unit D is break-even",
        ],
        key_metrics=["20%", "-5%"],
        data_hint="financials",
    ),
    BenchmarkTask(
        task_id="bench_008",
        question="Is revenue growing faster than expenses?",
        category="profitability",
        difficulty="easy",
        expected_facts=[
            "Revenue grew 8% year-over-year",
            "Expenses grew 14% year-over-year",
            "Expense growth outpaced revenue growth by 6 percentage points",
        ],
        key_metrics=["8%", "14%", "6 percentage points"],
        data_hint="financials",
    ),
    BenchmarkTask(
        task_id="bench_009",
        question="Are customer acquisition costs justified by customer lifetime value?",
        category="profitability",
        difficulty="hard",
        expected_facts=[
            "Average CAC is $150",
            "Average CLV is $600",
            "CLV-to-CAC ratio is 4:1 (healthy)",
            "However, CAC increased 20% this year while CLV stayed flat",
        ],
        key_metrics=["$150", "$600", "4:1", "20%"],
        data_hint="customers, financials",
    ),
    BenchmarkTask(
        task_id="bench_010",
        question="Should we increase prices, reduce costs, or change the product mix to improve profitability?",
        category="profitability",
        difficulty="hard",
        expected_facts=[
            "Price elasticity analysis shows a 10% price increase would reduce volume by only 3%",
            "Product mix shift toward higher-margin products could improve margin by 4 percentage points",
            "Cost reduction opportunities exist in logistics (potential 8% savings)",
        ],
        key_metrics=["10%", "3%", "4 percentage points", "8%"],
        data_hint="financials, products, operations",
    ),

    # ── Cost & Expenses (4 tasks) ──────────────────────────────────
    BenchmarkTask(
        task_id="bench_011",
        question="Why did operating expenses increase by 20% this quarter?",
        category="expenses",
        difficulty="medium",
        expected_facts=[
            "Marketing spend increased 35% due to new campaign",
            "Headcount grew by 8 people adding $120K in salaries",
            "Software subscriptions increased $15K due to new tool adoption",
        ],
        key_metrics=["20%", "35%", "$120K", "$15K"],
        data_hint="expenses, HR",
    ),
    BenchmarkTask(
        task_id="bench_012",
        question="Which departments are overspending relative to budget?",
        category="expenses",
        difficulty="easy",
        expected_facts=[
            "Marketing is 25% over budget",
            "Operations is 12% over budget",
            "All other departments are within 5% of budget",
        ],
        key_metrics=["25%", "12%", "5%"],
        data_hint="expenses, budget",
    ),
    BenchmarkTask(
        task_id="bench_013",
        question="Are we paying for unused software or services?",
        category="expenses",
        difficulty="medium",
        expected_facts=[
            "3 software tools have utilization below 20%",
            "Total annual spend on underutilized tools is $45K",
            "One tool has zero active users in the last 90 days",
        ],
        key_metrics=["3 tools", "20%", "$45K", "zero users"],
        data_hint="expenses, operations",
    ),
    BenchmarkTask(
        task_id="bench_014",
        question="What is the expected cost trend if current spending behavior continues?",
        category="expenses",
        difficulty="hard",
        expected_facts=[
            "Monthly costs are growing at 3% compound rate",
            "At current rate, annual costs will exceed budget by $180K",
            "The growth is driven primarily by headcount and marketing",
        ],
        key_metrics=["3%", "$180K"],
        data_hint="expenses, forecasts",
    ),

    # ── Inventory & Supply Chain (4 tasks) ─────────────────────────
    BenchmarkTask(
        task_id="bench_015",
        question="Why are products frequently going out of stock?",
        category="inventory",
        difficulty="medium",
        expected_facts=[
            "Reorder points are set 20% below optimal levels",
            "Supplier lead times increased from 7 to 12 days",
            "Demand forecasting accuracy dropped to 65%",
        ],
        key_metrics=["20%", "7 to 12 days", "65%"],
        data_hint="inventory, supply chain",
    ),
    BenchmarkTask(
        task_id="bench_016",
        question="Which products are overstocked and tying up capital?",
        category="inventory",
        difficulty="easy",
        expected_facts=[
            "Product D has 90 days of inventory (target is 30 days)",
            "Overstocked inventory value is $230K",
            "Product D demand has declined 40% over 6 months",
        ],
        key_metrics=["90 days", "$230K", "40%"],
        data_hint="inventory, products",
    ),
    BenchmarkTask(
        task_id="bench_017",
        question="Are suppliers delivering on time?",
        category="supply_chain",
        difficulty="easy",
        expected_facts=[
            "Overall on-time delivery rate is 78%",
            "Supplier X has the worst rate at 55%",
            "Late deliveries caused 3 stockout events last month",
        ],
        key_metrics=["78%", "55%", "3 stockouts"],
        data_hint="supply chain, inventory",
    ),
    BenchmarkTask(
        task_id="bench_018",
        question="Is inventory turnover improving or declining?",
        category="inventory",
        difficulty="medium",
        expected_facts=[
            "Inventory turnover ratio dropped from 6.2 to 4.8 over 6 months",
            "The decline is concentrated in Category B products",
            "Slow-moving items increased by 30%",
        ],
        key_metrics=["6.2", "4.8", "30%"],
        data_hint="inventory",
    ),

    # ── Customer & Market (4 tasks) ────────────────────────────────
    BenchmarkTask(
        task_id="bench_019",
        question="Why is customer churn increasing?",
        category="customers",
        difficulty="medium",
        expected_facts=[
            "Monthly churn rate increased from 3% to 5%",
            "Churn is highest in the SMB segment",
            "Top complaint is response time (average 48 hours)",
        ],
        key_metrics=["3%", "5%", "SMB", "48 hours"],
        data_hint="customers, support",
    ),
    BenchmarkTask(
        task_id="bench_020",
        question="Which customer segments are most valuable?",
        category="customers",
        difficulty="easy",
        expected_facts=[
            "Enterprise segment has highest CLV at $2,400",
            "Enterprise represents 15% of customers but 45% of revenue",
            "SMB segment has lowest CLV at $320",
        ],
        key_metrics=["$2,400", "15%", "45%", "$320"],
        data_hint="customers, revenue",
    ),
    BenchmarkTask(
        task_id="bench_021",
        question="Is customer satisfaction improving or declining?",
        category="customers",
        difficulty="easy",
        expected_facts=[
            "NPS score dropped from 42 to 35 over two quarters",
            "Support satisfaction fell from 4.2 to 3.6 out of 5",
            "Product quality ratings remained stable at 4.0",
        ],
        key_metrics=["42", "35", "4.2", "3.6", "4.0"],
        data_hint="customers, support",
    ),
    BenchmarkTask(
        task_id="bench_022",
        question="Are we at risk of losing important accounts?",
        category="customers",
        difficulty="hard",
        expected_facts=[
            "3 enterprise accounts representing $800K ARR show renewal risk signals",
            "Common risk signals: declining usage, support ticket increase, missed QBRs",
            "Account health score dropped below threshold for 2 accounts",
        ],
        key_metrics=["3 accounts", "$800K"],
        data_hint="customers, revenue",
    ),

    # ── Operations (3 tasks) ───────────────────────────────────────
    BenchmarkTask(
        task_id="bench_023",
        question="Where are the main operational bottlenecks?",
        category="operations",
        difficulty="medium",
        expected_facts=[
            "Order fulfillment takes 4.5 days (target: 2 days)",
            "Manual data entry creates a 2-day delay in processing",
            "Approval workflow has 3 unnecessary steps",
        ],
        key_metrics=["4.5 days", "2 days", "3 steps"],
        data_hint="operations, processes",
    ),
    BenchmarkTask(
        task_id="bench_024",
        question="Are production targets being achieved?",
        category="operations",
        difficulty="easy",
        expected_facts=[
            "Production is at 82% of target capacity",
            "Downtime accounts for 12% of lost production",
            "Quality rejects account for 6% of lost production",
        ],
        key_metrics=["82%", "12%", "6%"],
        data_hint="operations, production",
    ),
    BenchmarkTask(
        task_id="bench_025",
        question="Are automation investments improving productivity?",
        category="operations",
        difficulty="hard",
        expected_facts=[
            "Automated processes show 35% throughput improvement",
            "Manual processes have not improved year-over-year",
            "ROI on automation is positive after 8 months",
        ],
        key_metrics=["35%", "8 months"],
        data_hint="operations, finance",
    ),

    # ── Cross-Domain / Multi-Factor (5 tasks) ──────────────────────
    BenchmarkTask(
        task_id="bench_026",
        question="What is the overall health of the business right now?",
        category="cross_domain",
        difficulty="hard",
        expected_facts=[
            "Revenue is growing but profitability is declining",
            "Cash flow is positive but decreasing quarter-over-quarter",
            "Customer retention is stable but acquisition costs are rising",
        ],
        key_metrics=[],
        data_hint="financials, customers, operations",
    ),
    BenchmarkTask(
        task_id="bench_027",
        question="If sales decrease by another 10%, what happens to profitability?",
        category="cross_domain",
        difficulty="hard",
        expected_facts=[
            "A 10% sales decline would push gross margin below 30%",
            "Fixed costs would remain unchanged, amplifying the margin impact",
            "The business would approach break-even or slight loss",
        ],
        key_metrics=["10%", "30%", "break-even"],
        data_hint="financials, sales, forecasts",
    ),
    BenchmarkTask(
        task_id="bench_028",
        question="Which problem should management address first and why?",
        category="cross_domain",
        difficulty="hard",
        expected_facts=[
            "Customer churn has the highest urgency due to revenue impact",
            "Churn costs $50K/month in lost recurring revenue",
            "Addressing churn has a higher expected ROI than cost reduction",
        ],
        key_metrics=["$50K/month"],
        data_hint="customers, financials, operations",
    ),
    BenchmarkTask(
        task_id="bench_029",
        question="What early warning signals should management monitor this quarter?",
        category="cross_domain",
        difficulty="medium",
        expected_facts=[
            "Cash conversion cycle is extending (from 45 to 58 days)",
            "Marketing ROI is declining quarter-over-quarter",
            "Supplier lead times are increasing",
        ],
        key_metrics=["45", "58 days"],
        data_hint="financials, supply chain, marketing",
    ),
    BenchmarkTask(
        task_id="bench_030",
        question="Is the business financially sustainable under current trends?",
        category="cross_domain",
        difficulty="hard",
        expected_facts=[
            "Current cash runway is 8 months at current burn rate",
            "Revenue growth (5%) is below cost growth (12%)",
            "The business needs to either increase revenue or reduce costs within 2 quarters",
        ],
        key_metrics=["8 months", "5%", "12%", "2 quarters"],
        data_hint="financials, forecasts",
    ),
]


def get_tasks_by_category(category: str) -> List[BenchmarkTask]:
    return [t for t in BENCHMARK_TASKS if t.category == category]


def get_tasks_by_difficulty(difficulty: str) -> List[BenchmarkTask]:
    return [t for t in BENCHMARK_TASKS if t.difficulty == difficulty]


def get_task_by_id(task_id: str) -> Optional[BenchmarkTask]:
    for t in BENCHMARK_TASKS:
        if t.task_id == task_id:
            return t
    return None


def get_all_categories() -> List[str]:
    return list(set(t.category for t in BENCHMARK_TASKS))
