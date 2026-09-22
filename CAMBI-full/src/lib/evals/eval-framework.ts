/**
 * Evals Framework for AI Analysis Quality Benchmarks
 *
 * Provides structured evaluation of agent outputs against ground truth.
 * Tracks accuracy, completeness, and actionability metrics.
 */

import { AgentOutput, AnalysisType, ValidationResult } from "../agents/orchestrator";

export interface EvalCase {
  id: string;
  analysisType: AnalysisType;
  name: string;
  description: string;
  inputData: Record<string, unknown>;
  expectedOutput: ExpectedOutput;
  tags: string[];
}

export interface ExpectedOutput {
  summary: string;
  keyFindings: string[];
  requiredSections: string[];
  minQualityScore: number;
  mustContainTerms: string[];
  mustNotContainTerms: string[];
}

export interface EvalResult {
  caseId: string;
  passed: boolean;
  score: number;
  metrics: EvalMetrics;
  details: EvalDetail[];
  latencyMs: number;
  tokensUsed: number;
}

export interface EvalMetrics {
  accuracy: number;
  completeness: number;
  actionability: number;
  formatCompliance: number;
  overallScore: number;
}

export interface EvalDetail {
  dimension: string;
  score: number;
  passed: boolean;
  message: string;
  evidence?: string;
}

export interface EvalSuiteResult {
  suiteName: string;
  totalCases: number;
  passedCases: number;
  failedCases: number;
  overallAccuracy: number;
  results: EvalResult[];
  timestamp: string;
  durationMs: number;
}

/**
 * Main evaluation framework
 */
export class EvalsFramework {
  private cases: EvalCase[] = [];
  private threshold: number;

  constructor(threshold: number = 0.95) {
    this.threshold = threshold;
  }

  /**
   * Register test cases for evaluation
   */
  addCase(evalCase: EvalCase): void {
    this.cases.push(evalCase);
  }

  /**
   * Load multiple test cases
   */
  loadCases(cases: EvalCase[]): void {
    this.cases.push(...cases);
  }

  /**
   * Run full evaluation suite
   */
  async runSuite(
    runner: (input: Record<string, unknown>) => Promise<AgentOutput>
  ): Promise<EvalSuiteResult> {
    const startTime = Date.now();
    const results: EvalResult[] = [];

    for (const evalCase of this.cases) {
      const result = await this.runCase(evalCase, runner);
      results.push(result);
    }

    const passedCases = results.filter((r) => r.passed).length;

    return {
      suiteName: "competitor_intel_evals",
      totalCases: this.cases.length,
      passedCases,
      failedCases: this.cases.length - passedCases,
      overallAccuracy: passedCases / this.cases.length,
      results,
      timestamp: new Date().toISOString(),
      durationMs: Date.now() - startTime,
    };
  }

  /**
   * Run a single evaluation case
   */
  async runCase(
    evalCase: EvalCase,
    runner: (input: Record<string, unknown>) => Promise<AgentOutput>
  ): Promise<EvalResult> {
    const startTime = Date.now();

    try {
      const output = await runner(evalCase.inputData);

      const metrics = this.calculateMetrics(output, evalCase.expectedOutput);
      const details = this.generateDetails(output, evalCase.expectedOutput);

      return {
        caseId: evalCase.id,
        passed: metrics.overallScore >= evalCase.expectedOutput.minQualityScore,
        score: metrics.overallScore,
        metrics,
        details,
        latencyMs: Date.now() - startTime,
        tokensUsed: output.metadata.tokensUsed,
      };
    } catch (error) {
      return {
        caseId: evalCase.id,
        passed: false,
        score: 0,
        metrics: {
          accuracy: 0,
          completeness: 0,
          actionability: 0,
          formatCompliance: 0,
          overallScore: 0,
        },
        details: [
          {
            dimension: "execution",
            score: 0,
            passed: false,
            message: `Execution failed: ${error instanceof Error ? error.message : String(error)}`,
          },
        ],
        latencyMs: Date.now() - startTime,
        tokensUsed: 0,
      };
    }
  }

  /**
   * Calculate quality metrics
   */
  private calculateMetrics(
    output: AgentOutput,
    expected: ExpectedOutput
  ): EvalMetrics {
    const accuracy = this.calculateAccuracy(output, expected);
    const completeness = this.calculateCompleteness(output, expected);
    const actionability = this.calculateActionability(output, expected);
    const formatCompliance = this.calculateFormatCompliance(output, expected);

    const overallScore =
      accuracy * 0.35 +
      completeness * 0.3 +
      actionability * 0.2 +
      formatCompliance * 0.15;

    return {
      accuracy,
      completeness,
      actionability,
      formatCompliance,
      overallScore,
    };
  }

  /**
   * Accuracy: presence of required terms, absence of prohibited terms
   */
  private calculateAccuracy(
    output: AgentOutput,
    expected: ExpectedOutput
  ): number {
    const allContent = output.sections.map((s) => s.content).join(" ").toLowerCase();

    // Check required terms
    const requiredPresent = expected.mustContainTerms.filter((term) =>
      allContent.includes(term.toLowerCase())
    );
    const requiredScore =
      expected.mustContainTerms.length > 0
        ? requiredPresent.length / expected.mustContainTerms.length
        : 1;

    // Check prohibited terms
    const prohibitedPresent = expected.mustNotContainTerms.filter((term) =>
      allContent.includes(term.toLowerCase())
    );
    const prohibitedScore =
      expected.mustNotContainTerms.length > 0
        ? 1 - prohibitedPresent.length / expected.mustNotContainTerms.length
        : 1;

    return (requiredScore + prohibitedScore) / 2;
  }

  /**
   * Completeness: all required sections present with adequate content
   */
  private calculateCompleteness(
    output: AgentOutput,
    expected: ExpectedOutput
  ): number {
    const sectionTitles = output.sections.map((s) =>
      s.title.toLowerCase().replace(/\s+/g, "_")
    );

    const presentSections = expected.requiredSections.filter((section) =>
      sectionTitles.some((title) => title.includes(section.toLowerCase()))
    );

    const sectionScore =
      expected.requiredSections.length > 0
        ? presentSections.length / expected.requiredSections.length
        : 1;

    // Check section content length
    const adequateContent = output.sections.filter(
      (s) => s.content.length >= 100
    ).length;
    const contentScore =
      output.sections.length > 0
        ? adequateContent / output.sections.length
        : 0;

    return sectionScore * 0.7 + contentScore * 0.3;
  }

  /**
   * Actionability: presence of recommendations with specifics
   */
  private calculateActionability(
    output: AgentOutput,
    expected: ExpectedOutput
  ): number {
    const allContent = output.sections.map((s) => s.content).join(" ");

    // Check for recommendation indicators
    const hasRecommendations =
      allContent.toLowerCase().includes("recommend") ||
      allContent.toLowerCase().includes("should") ||
      allContent.toLowerCase().includes("action");

    // Check for specificity indicators
    const hasTimeline =
      allContent.toLowerCase().includes("month") ||
      allContent.toLowerCase().includes("quarter") ||
      allContent.toLowerCase().includes("week");

    const hasOwnership =
      allContent.toLowerCase().includes("team") ||
      allContent.toLowerCase().includes("owner") ||
      allContent.toLowerCase().includes("responsible");

    const score =
      (hasRecommendations ? 0.4 : 0) +
      (hasTimeline ? 0.3 : 0) +
      (hasOwnership ? 0.3 : 0);

    return Math.min(score, 1);
  }

  /**
   * Format compliance: structural requirements met
   */
  private calculateFormatCompliance(
    output: AgentOutput,
    expected: ExpectedOutput
  ): number {
    let score = 0;
    const checks = 3;

    // Has metadata
    if (output.metadata && output.metadata.generatedAt) {
      score += 1 / checks;
    }

    // Has sections
    if (output.sections.length > 0) {
      score += 1 / checks;
    }

    // Has validation results
    if (output.validationResults.length > 0) {
      score += 1 / checks;
    }

    return score;
  }

  /**
   * Generate detailed evaluation results
   */
  private generateDetails(
    output: AgentOutput,
    expected: ExpectedOutput
  ): EvalDetail[] {
    const details: EvalDetail[] = [];

    // Accuracy details
    const allContent = output.sections.map((s) => s.content).join(" ");

    expected.mustContainTerms.forEach((term) => {
      const found = allContent.toLowerCase().includes(term.toLowerCase());
      details.push({
        dimension: "accuracy",
        score: found ? 1 : 0,
        passed: found,
        message: found
          ? `Found required term: "${term}"`
          : `Missing required term: "${term}"`,
      });
    });

    expected.mustNotContainTerms.forEach((term) => {
      const found = allContent.toLowerCase().includes(term.toLowerCase());
      details.push({
        dimension: "accuracy",
        score: found ? 0 : 1,
        passed: !found,
        message: found
          ? `Found prohibited term: "${term}"`
          : `Correctly excluded term: "${term}"`,
      });
    });

    // Completeness details
    expected.requiredSections.forEach((section) => {
      const found = output.sections.some((s) =>
        s.title.toLowerCase().includes(section.toLowerCase())
      );
      details.push({
        dimension: "completeness",
        score: found ? 1 : 0,
        passed: found,
        message: found
          ? `Section present: "${section}"`
          : `Missing section: "${section}"`,
      });
    });

    // Quality score details
    details.push({
      dimension: "quality",
      score: output.qualityScore,
      passed: output.qualityScore >= expected.minQualityScore,
      message: `Quality score: ${output.qualityScore.toFixed(2)} (threshold: ${expected.minQualityScore})`,
    });

    return details;
  }

  /**
   * Generate summary report
   */
  generateReport(result: EvalSuiteResult): string {
    const passed = result.overallAccuracy >= this.threshold;

    let report = `# Evaluation Report\n\n`;
    report += `**Status:** ${passed ? "✅ PASSED" : "❌ FAILED"}\n`;
    report += `**Accuracy:** ${(result.overallAccuracy * 100).toFixed(1)}% (threshold: ${(this.threshold * 100).toFixed(0)}%)\n`;
    report += `**Cases:** ${result.passedCases}/${result.totalCases} passed\n`;
    report += `**Duration:** ${(result.durationMs / 1000).toFixed(1)}s\n\n`;

    if (!passed) {
      report += `## Failed Cases\n\n`;
      result.results
        .filter((r) => !r.passed)
        .forEach((r) => {
          report += `### ${r.caseId}\n`;
          report += `- Score: ${(r.score * 100).toFixed(1)}%\n`;
          report += `- Latency: ${r.latencyMs}ms\n`;
          r.details
            .filter((d) => !d.passed)
            .forEach((d) => {
              report += `- ❌ ${d.message}\n`;
            });
          report += `\n`;
        });
    }

    return report;
  }
}

/**
 * Pre-built evaluation cases for competitor intelligence
 */
export const COMPETITOR_INTEL_EVALS: EvalCase[] = [
  {
    id: "pricing_basic",
    analysisType: "pricing_analysis",
    name: "Basic Pricing Analysis",
    description: "Simple pricing comparison with 3 competitors",
    inputData: {
      competitors: [
        { name: "CompA", tiers: [{ name: "Basic", price: 29 }] },
        { name: "CompB", tiers: [{ name: "Starter", price: 39 }] },
        { name: "CompC", tiers: [{ name: "Pro", price: 99 }] },
      ],
    },
    expectedOutput: {
      summary: "Competitive pricing analysis showing market positioning",
      keyFindings: ["price comparison", "market average", "recommendations"],
      requiredSections: ["executive_summary", "pricing", "recommendations"],
      minQualityScore: 0.95,
      mustContainTerms: ["price", "tier", "competitor"],
      mustNotContainTerms: [],
    },
    tags: ["pricing", "basic", "smoke"],
  },
  {
    id: "product_basic",
    analysisType: "product_changes",
    name: "Basic Product Changes Analysis",
    description: "Recent feature releases analysis",
    inputData: {
      releases: [
        { version: "2.0", date: "2026-06-01", features: ["AI assistant", "New dashboard"] },
        { version: "2.1", date: "2026-06-15", features: ["API v3", "Webhooks"] },
      ],
    },
    expectedOutput: {
      summary: "Product evolution showing feature velocity",
      keyFindings: ["release frequency", "feature categories", "strategic direction"],
      requiredSections: ["executive_summary", "releases", "implications"],
      minQualityScore: 0.95,
      mustContainTerms: ["release", "feature", "version"],
      mustNotContainTerms: [],
    },
    tags: ["product", "basic", "smoke"],
  },
  {
    id: "sentiment_basic",
    analysisType: "sentiment",
    name: "Basic Sentiment Analysis",
    description: "Overall market sentiment assessment",
    inputData: {
      reviews: [
        { source: "G2", rating: 4.5, text: "Great product" },
        { source: "Capterra", rating: 4.2, text: "Good support" },
        { source: "Twitter", sentiment: 0.8, text: "Love the new features" },
      ],
    },
    expectedOutput: {
      summary: "Positive market sentiment with strong support satisfaction",
      keyFindings: ["overall score", "top themes", "trend direction"],
      requiredSections: ["executive_summary", "sentiment", "themes"],
      minQualityScore: 0.95,
      mustContainTerms: ["sentiment", "score", "review"],
      mustNotContainTerms: [],
    },
    tags: ["sentiment", "basic", "smoke"],
  },
  {
    id: "hiring_basic",
    analysisType: "hiring_trends",
    name: "Basic Hiring Trends Analysis",
    description: "Workforce signals from job postings",
    inputData: {
      jobPostings: [
        { role: "Senior ML Engineer", department: "Engineering", location: "Remote" },
        { role: "Product Manager", department: "Product", location: "SF" },
        { role: "Sales Director", department: "Sales", location: "NYC" },
      ],
      historicalAvg: 15,
    },
    expectedOutput: {
      summary: "Hiring trends indicating AI investment and market expansion",
      keyFindings: ["hiring volume", "role distribution", "strategic signals"],
      requiredSections: ["executive_summary", "hiring_volume", "signals"],
      minQualityScore: 0.95,
      mustContainTerms: ["hiring", "engineer", "growth"],
      mustNotContainTerms: [],
    },
    tags: ["hiring", "basic", "smoke"],
  },
  {
    id: "comprehensive_full",
    analysisType: "comprehensive",
    name: "Full Comprehensive Analysis",
    description: "Complete competitor analysis across all dimensions",
    inputData: {
      competitor: "Acme Corp",
      pricing: { tiers: 3, avgPrice: 49 },
      products: { releases: 5, features: 20 },
      sentiment: { score: 72, trend: "improving" },
      hiring: { openRoles: 25, growth: "20%" },
    },
    expectedOutput: {
      summary: "Comprehensive competitor assessment with actionable recommendations",
      keyFindings: [
        "health assessment",
        "strategic moves",
        "threat level",
        "recommended actions",
      ],
      requiredSections: [
        "executive_summary",
        "pricing",
        "product",
        "sentiment",
        "hiring",
        "recommendations",
      ],
      minQualityScore: 0.95,
      mustContainTerms: ["competitor", "recommend", "strategic"],
      mustNotContainTerms: [],
    },
    tags: ["comprehensive", "full", "acceptance"],
  },
];

/**
 * Run the acceptance test suite
 */
export async function runAcceptanceTests(
  runner: (input: Record<string, unknown>) => Promise<AgentOutput>
): Promise<{ passed: boolean; accuracy: number; report: string }> {
  const framework = new EvalsFramework(0.95);
  framework.loadCases(COMPETITOR_INTEL_EVALS);

  const result = await framework.runSuite(runner);
  const report = framework.generateReport(result);

  return {
    passed: result.overallAccuracy >= 0.95,
    accuracy: result.overallAccuracy,
    report,
  };
}
