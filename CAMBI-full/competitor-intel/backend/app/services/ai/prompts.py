"""Prompt templates for AI analysis."""

PRICING_ANALYSIS_PROMPT = """You are a competitive intelligence analyst. Analyze the following competitor pricing data and provide actionable insights.

{context}

Provide:
1. Key pricing differences vs industry average
2. Pricing tier analysis (what each tier offers)
3. Opportunities for competitive pricing
4. Risks and threats from competitor pricing
5. Recommended pricing adjustments

Format as structured markdown with clear sections."""

MARKET_POSITION_PROMPT = """You are a market research analyst. Analyze the competitive landscape based on the following competitor data.

{competitors}

Provide:
1. Market positioning map (which players target which segments)
2. Key differentiators for each competitor
3. Market gaps and opportunities
4. Threats to our position
5. Strategic recommendations

Format as structured markdown."""

REPORT_GENERATION_PROMPT = """You are a senior competitive intelligence analyst. Generate a comprehensive {report_type} report based on the following competitor data.

{competitors}

The report should include:
1. Executive Summary
2. Methodology
3. Key Findings
4. Detailed Analysis
5. Strategic Implications
6. Recommendations
7. Appendix with data sources

Format as professional markdown suitable for executive review. Be specific and data-driven."""
