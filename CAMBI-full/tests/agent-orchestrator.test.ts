/**
 * Agent Orchestrator Tests
 *
 * Verifies the agent orchestration system and evals framework.
 */

import { AgentOrchestrator, AgentInput, AnalysisType } from "../src/lib/agents/orchestrator";
import { EvalsFramework, COMPETITOR_INTEL_EVALS, runAcceptanceTests } from "../src/lib/evals/eval-framework";
import { getAnalysisPrompt } from "../src/lib/prompts/analysis-prompts";

describe("AgentOrchestrator", () => {
  let orchestrator: AgentOrchestrator;

  beforeEach(() => {
    orchestrator = new AgentOrchestrator({
      maxRetries: 2,
      qualityThreshold: 0.95,
      timeoutMs: 10000,
    });
  });

  test("creates with default config", () => {
    const defaultOrchestrator = new AgentOrchestrator();
    expect(defaultOrchestrator).toBeDefined();
  });

  test("handles basic analysis request", async () => {
    const input: AgentInput = {
      analysisType: "pricing_analysis",
      competitorName: "TestCorp",
      rawData: {
        competitors: [{ name: "CompA", price: 49 }],
      },
      userId: "user-123",
      reportId: "report-001",
    };

    const result = await orchestrator.analyze(input);

    expect(result).toBeDefined();
    expect(result.reportId).toBe("report-001");
    expect(result.analysisType).toBe("pricing_analysis");
    expect(result.sections.length).toBeGreaterThan(0);
    expect(result.metadata).toBeDefined();
  });

  test("handles all analysis types", async () => {
    const types: AnalysisType[] = [
      "pricing_analysis",
      "product_changes",
      "sentiment",
      "hiring_trends",
      "comprehensive",
    ];

    for (const type of types) {
      const input: AgentInput = {
        analysisType: type,
        competitorName: "TestCorp",
        rawData: { test: true },
        userId: "user-123",
        reportId: `report-${type}`,
      };

      const result = await orchestrator.analyze(input);
      expect(result.analysisType).toBe(type);
    }
  });
});

describe("EvalsFramework", () => {
  test("creates with default threshold", () => {
    const framework = new EvalsFramework();
    expect(framework).toBeDefined();
  });

  test("loads test cases", () => {
    const framework = new EvalsFramework();
    framework.loadCases(COMPETITOR_INTEL_EVALS);
    expect(COMPETITOR_INTEL_EVALS.length).toBe(5);
  });

  test("runs evaluation suite", async () => {
    const framework = new EvalsFramework(0.95);
    framework.loadCases(COMPETITOR_INTEL_EVALS);

    const mockRunner = async (input: Record<string, unknown>) => ({
      reportId: "test-report",
      analysisType: "pricing_analysis" as const,
      sections: [
        {
          id: "executive_summary",
          title: "Executive Summary",
          content: "This is a test executive summary with pricing analysis and competitor insights.",
          confidence: 0.95,
          sources: ["source_1"],
        },
      ],
      metadata: {
        generatedAt: new Date().toISOString(),
        model: "test-model",
        tokensUsed: 100,
        latencyMs: 50,
        version: "1.0.0",
      },
      qualityScore: 0.98,
      validationResults: [
        {
          check: "factual_accuracy",
          passed: true,
          score: 0.98,
          details: "All claims verified",
        },
      ],
    });

    const result = await framework.runSuite(mockRunner);

    expect(result).toBeDefined();
    expect(result.totalCases).toBe(5);
    expect(result.overallAccuracy).toBeGreaterThanOrEqual(0);
    expect(result.overallAccuracy).toBeLessThanOrEqual(1);
  });

  test("generates report", async () => {
    const framework = new EvalsFramework(0.95);
    framework.loadCases(COMPETITOR_INTEL_EVALS);

    const mockRunner = async () => ({
      reportId: "test",
      analysisType: "pricing_analysis" as const,
      sections: [],
      metadata: {
        generatedAt: new Date().toISOString(),
        model: "test",
        tokensUsed: 0,
        latencyMs: 0,
        version: "1.0.0",
      },
      qualityScore: 0.9,
      validationResults: [],
    });

    const result = await framework.runSuite(mockRunner);
    const report = framework.generateReport(result);

    expect(report).toContain("Evaluation Report");
    expect(report).toContain("Accuracy");
  });
});

describe("Prompts", () => {
  test("gets prompt for each analysis type", () => {
    const types: AnalysisType[] = [
      "pricing_analysis",
      "product_changes",
      "sentiment",
      "hiring_trends",
      "comprehensive",
    ];

    for (const type of types) {
      const prompt = getAnalysisPrompt(type);
      expect(prompt).toBeDefined();
      expect(prompt.systemPrompt).toBeDefined();
      expect(prompt.userPromptTemplate).toBeDefined();
      expect(prompt.maxTokens).toBeGreaterThan(0);
    }
  });

  test("prompts have required fields", () => {
    const pricing = getAnalysisPrompt("pricing_analysis");
    expect(pricing.systemPrompt).toContain("pricing");
    expect(pricing.userPromptTemplate).toContain("{competitor_name}");
    expect(pricing.userPromptTemplate).toContain("{raw_data}");
  });
});

describe("Acceptance Tests", () => {
  test("runAcceptanceTests returns result", async () => {
    const mockRunner = async () => ({
      reportId: "test",
      analysisType: "comprehensive" as const,
      sections: [
        {
          id: "executive_summary",
          title: "Executive Summary",
          content: "Competitor analysis with competitor insights and strategic recommendations.",
          confidence: 0.95,
          sources: ["source_1"],
        },
      ],
      metadata: {
        generatedAt: new Date().toISOString(),
        model: "test",
        tokensUsed: 100,
        latencyMs: 50,
        version: "1.0.0",
      },
      qualityScore: 0.98,
      validationResults: [],
    });

    const result = await runAcceptanceTests(mockRunner);

    expect(result).toBeDefined();
    expect(typeof result.passed).toBe("boolean");
    expect(typeof result.accuracy).toBe("number");
    expect(typeof result.report).toBe("string");
  });
});
