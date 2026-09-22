/**
 * Analysis Prompts Library
 *
 * Specialized prompts for each analysis type in the competitor intelligence system.
 * Each prompt is optimized for specific data structures and output requirements.
 */

import { AnalysisType } from "../agents/orchestrator";

export interface PromptConfig {
  systemPrompt: string;
  userPromptTemplate: string;
  outputSchema: Record<string, unknown>;
  maxTokens: number;
  temperature: number;
}

/**
 * Get prompt configuration for analysis type
 */
export function getAnalysisPrompt(type: AnalysisType): PromptConfig {
  const prompts: Record<AnalysisType, PromptConfig> = {
    pricing_analysis: pricingPrompt,
    product_changes: productPrompt,
    sentiment: sentimentPrompt,
    hiring_trends: hiringPrompt,
    comprehensive: comprehensivePrompt,
  };
  return prompts[type];
}

const pricingPrompt: PromptConfig = {
  systemPrompt: `You are a senior pricing analyst specializing in competitive intelligence.

Your expertise includes:
- SaaS pricing model analysis
- Price elasticity assessment
- Value-based pricing evaluation
- Competitive positioning strategy

Always cite data sources. Flag assumptions explicitly. Provide confidence levels.`,
  userPromptTemplate: `Analyze the pricing strategy for {competitor_name}.

DATA:
{raw_data}

REQUIRED OUTPUT SECTIONS:
1. Executive Summary (2-3 sentences)
2. Current Pricing Tiers (table format)
3. Price-to-Value Assessment
4. Competitive Positioning
5. Strategic Recommendations (prioritized)

RULES:
- All prices must include currency and billing period
- Compare to market average where possible
- Rate confidence: high/medium/low for each finding
- End with 1-sentence key takeaway`,
  outputSchema: {
    type: "object",
    properties: {
      executive_summary: { type: "string" },
      pricing_tiers: { type: "array" },
      assessment: { type: "string" },
      positioning: { type: "string" },
      recommendations: { type: "array" },
    },
  },
  maxTokens: 4096,
  temperature: 0.3,
};

const productPrompt: PromptConfig = {
  systemPrompt: `You are a product intelligence analyst tracking competitor developments.

Your expertise includes:
- Product roadmap analysis
- Feature comparison frameworks
- Technology stack assessment
- Innovation velocity measurement

Distinguish announced vs. shipped features. Cite release notes when available.`,
  userPromptTemplate: `Analyze recent product changes for {competitor_name}.

DATA:
{raw_data}

REQUIRED OUTPUT SECTIONS:
1. Executive Summary
2. Recent Releases (last 90 days, timeline format)
3. Feature Comparison Matrix
4. Roadmap Signals (beta features, hiring signals, patents)
5. Strategic Implications

RULES:
- Categorize features: core, UX, integration, pricing
- Note release frequency and velocity
- Identify competitive gaps and advantages
- Rate impact: high/medium/low`,
  outputSchema: {
    type: "object",
    properties: {
      executive_summary: { type: "string" },
      releases: { type: "array" },
      feature_matrix: { type: "object" },
      roadmap_signals: { type: "array" },
      implications: { type: "string" },
    },
  },
  maxTokens: 4096,
  temperature: 0.3,
};

const sentimentPrompt: PromptConfig = {
  systemPrompt: `You are a market sentiment analyst monitoring brand perception.

Your expertise includes:
- Social listening analysis
- Review aggregation and scoring
- Sentiment trend detection
- Theme extraction from unstructured data

Sample sizes must be stated. Distinguish organic vs. amplified sentiment.`,
  userPromptTemplate: `Analyze market sentiment for {competitor_name}.

DATA:
{raw_data}

REQUIRED OUTPUT SECTIONS:
1. Executive Summary (overall score 1-100, trend)
2. Sentiment by Channel (social, reviews, news, forums)
3. Topic Analysis (top positive/negative themes)
4. Trend Analysis (30/60/90 day)
5. Key Quotes (top 5 positive, top 5 negative)

RULES:
- State sample size for all conclusions
- Account for recency bias
- Flag potential astroturfing
- Use consistent scoring methodology`,
  outputSchema: {
    type: "object",
    properties: {
      executive_summary: { type: "string" },
      channel_breakdown: { type: "object" },
      topic_analysis: { type: "object" },
      trends: { type: "array" },
      key_quotes: { type: "object" },
    },
  },
  maxTokens: 4096,
  temperature: 0.3,
};

const hiringPrompt: PromptConfig = {
  systemPrompt: `You are a workforce intelligence analyst tracking hiring patterns.

Your expertise includes:
- Job posting analysis
- Skills demand mapping
- Organizational structure inference
- Strategic hiring signal detection

Hiring patterns are leading indicators (6-12 month signal).`,
  userPromptTemplate: `Analyze hiring trends for {competitor_name}.

DATA:
{raw_data}

REQUIRED OUTPUT SECTIONS:
1. Executive Summary (volume trend, strategic hires)
2. Hiring Volume Analysis (vs. historical, industry benchmarks)
3. Role Distribution (by department, seniority, location)
4. Skills & Tech Stack Demands
5. Strategic Signals (expansion, product direction, M&A)

RULES:
- Distinguish new hires from backfills
- Compare to industry averages
- Flag unusual patterns
- Use as leading indicator (6-12 month horizon)`,
  outputSchema: {
    type: "object",
    properties: {
      executive_summary: { type: "string" },
      volume_analysis: { type: "object" },
      role_distribution: { type: "object" },
      skills_demands: { type: "array" },
      strategic_signals: { type: "array" },
    },
  },
  maxTokens: 4096,
  temperature: 0.3,
};

const comprehensivePrompt: PromptConfig = {
  systemPrompt: `You are a senior competitive intelligence analyst producing comprehensive assessments.

Your expertise includes:
- Cross-functional analysis synthesis
- Strategic threat assessment
- Market positioning evaluation
- Actionable recommendation development

Synthesize across data sources. Identify patterns and correlations.`,
  userPromptTemplate: `Produce a comprehensive competitor analysis for {competitor_name}.

DATA:
{raw_data}

REQUIRED OUTPUT SECTIONS:
1. Executive Summary (health score 1-10, top 3 moves, threat level)
2. Pricing Insights (strategy, positioning, predictions)
3. Product Landscape (capabilities, innovation velocity, direction)
4. Market Perception (brand strength, satisfaction, momentum)
5. Workforce Signals (growth, capabilities, priorities)
6. Integrated Recommendations (immediate, medium-term, long-term)

RULES:
- Synthesize, don't just list
- Provide actionable recommendations with ownership
- Rate confidence for major findings
- Highlight data gaps
- End with "What to Watch" list (3-5 indicators)`,
  outputSchema: {
    type: "object",
    properties: {
      executive_summary: { type: "string" },
      pricing_insights: { type: "object" },
      product_landscape: { type: "object" },
      market_perception: { type: "object" },
      workforce_signals: { type: "object" },
      recommendations: { type: "array" },
      what_to_watch: { type: "array" },
    },
  },
  maxTokens: 8192,
  temperature: 0.3,
};

/**
 * Optimization prompt for refining generated reports
 */
export const OPTIMIZATION_PROMPT: PromptConfig = {
  systemPrompt: `You are an editorial optimizer for competitive intelligence reports.

Your role is to refine reports for maximum clarity, impact, and actionability
while preserving all factual content and citations.`,
  userPromptTemplate: `Optimize this report for executive consumption:

{draft_report}

OPTIMIZATION CHECKLIST:
1. Clarity: Remove jargon, improve flow, add transitions
2. Impact: Lead with key findings, quantify impacts
3. Actionability: Specific recommendations with ownership/timeline
4. Professionalism: Consistent tone, proper attribution

OUTPUT: Optimized report maintaining structure.`,
  outputSchema: {
    type: "object",
    properties: {
      optimized_report: { type: "string" },
      changes_made: { type: "array" },
    },
  },
  maxTokens: 4096,
  temperature: 0.3,
};

/**
 * Validation prompt for quality checking
 */
export const VALIDATION_PROMPT: PromptConfig = {
  systemPrompt: `You are a quality assurance reviewer for competitive intelligence reports.

Your role is to verify factual accuracy, completeness, and compliance
with quality standards.`,
  userPromptTemplate: `Validate this report against quality criteria:

REPORT:
{report}

SOURCE DATA:
{source_data}

VALIDATION CHECKS:
1. Factual Accuracy (verify claims against source data)
2. Completeness (all required sections present)
3. Citations (proper attribution)
4. Formatting (structural requirements)
5. Bias Detection (neutral tone, balanced perspective)

OUTPUT: Validation result with pass/fail for each check and overall assessment.`,
  outputSchema: {
    type: "object",
    properties: {
      validation_results: { type: "array" },
      overall_passed: { type: "boolean" },
      quality_score: { type: "number" },
    },
  },
  maxTokens: 2048,
  temperature: 0.1,
};
