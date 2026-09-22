"""
CAMBI Evaluation Configuration — thresholds and scoring weights.

All thresholds are tunable. Run the benchmark, review results,
then adjust thresholds to match your acceptable performance envelope.
"""

from dataclasses import dataclass, field


@dataclass
class LatencyThresholds:
    """Maximum acceptable latency in seconds."""
    single_task_max: float = 60.0          # one investigation must finish within 60s
    average_task_max: float = 30.0          # average across benchmark ≤ 30s
    per_iteration_max: float = 10.0         # no single ReAct iteration > 10s
    p95_task_max: float = 90.0             # 95th percentile ≤ 90s
    planning_max: float = 5.0              # planner call ≤ 5s
    tool_call_max: float = 8.0             # any single tool call ≤ 8s


@dataclass
class CostThresholds:
    """Maximum acceptable cost in USD."""
    single_task_max: float = 0.50           # per investigation
    average_task_max: float = 0.25          # average across benchmark
    total_budget: float = 15.0              # entire 30-task benchmark run
    cost_per_quality_point_max: float = 0.25  # cost per 1-point quality gain


@dataclass
class CorrectnessWeights:
    """Weights for the quality score formula (must sum to 1.0)."""
    correctness: float = 0.40
    completeness: float = 0.25
    evidence_quality: float = 0.20
    answer_clarity: float = 0.15


@dataclass
class CorrectnessThresholds:
    """Minimum acceptable correctness scores."""
    min_quality_score: float = 0.70         # overall quality ≥ 70%
    min_correctness: float = 0.75           # factual correctness ≥ 75%
    min_completeness: float = 0.65          # addresses ≥ 65% of expected facts
    min_evidence_quality: float = 0.70      # evidence confidence ≥ 0.70 avg
    min_answer_clarity: float = 0.60        # answer is clear and structured


@dataclass
class ContextThresholds:
    """Context efficiency thresholds."""
    max_peak_tokens: int = 32000            # must not exceed context window
    max_growth_rate: float = 2000.0         # tokens per iteration
    max_compactions: int = 5                # per single investigation
    max_repeated_facts: int = 3             # same fact repeated > 3 times = noise
    min_evidence_retention: float = 0.90    # ≥ 90% of evidence survives compaction


@dataclass
class AccuracyThresholds:
    """Answer accuracy and surity (confidence) thresholds."""
    min_confidence_on_correct_answer: float = 0.75
    max_overconfidence_rate: float = 0.15   # ≤ 15% of answers are overconfident
    max_underconfidence_rate: float = 0.20  # ≤ 20% of answers are underconfident
    confidence_calibration_error: float = 0.25  # |stated_confidence - actual_accuracy| ≤ 25%
    min_fact_coverage: float = 0.80         # covers ≥ 80% of expected facts


@dataclass
class PassCriteria:
    """Overall pass/fail criteria for the benchmark suite."""
    min_pass_rate: float = 0.80             # ≥ 80% of tasks must pass
    latency_pass_rate: float = 0.90         # ≥ 90% of tasks within latency budget
    cost_pass_rate: float = 0.95            # ≥ 95% of tasks within cost budget
    correctness_pass_rate: float = 0.80     # ≥ 80% meet correctness threshold


# Global configuration instance
LATENCY = LatencyThresholds()
COST = CostThresholds()
CORRECTION_WEIGHTS = CorrectnessWeights()
CORRECTNESS = CorrectnessThresholds()
CONTEXT = ContextThresholds()
ACCURACY = AccuracyThresholds()
PASS = PassCriteria()
