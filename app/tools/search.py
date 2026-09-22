"""
CAMBI Search Tool — web/market research.
"""

import time
from app.tools.base import BaseTool
from app.context.schemas import ToolResult


class SearchTool(BaseTool):
    name = "search"
    description = "Search for external information, market data, industry benchmarks, or background research."

    def run(self, query: str, context: dict = None) -> ToolResult:
        start = time.time()
        try:
            result = self._search(query)
        except Exception as e:
            return ToolResult(
                tool_name=self.name, query=query, raw_output=f"Search error: {e}",
                parsed_facts=[], latency_ms=(time.time() - start) * 1000,
                success=False, error=str(e),
            )
        return result

    def _search(self, query: str) -> ToolResult:
        # Simulated search results — in production, call a real search API
        query_lower = query.lower()
        facts = []

        if "industry" in query_lower or "benchmark" in query_lower:
            facts.append("Industry average profit margin: 10-15%")
            facts.append("Average customer churn rate: 5-7% monthly")
            facts.append("Typical inventory turnover: 6-8x per year")

        elif "competitor" in query_lower or "market" in query_lower:
            facts.append("Market growth rate: 5-8% annually")
            facts.append("Top competitors hold 60% market share")
            facts.append("New entrants increasing by 15% year-over-year")

        elif "best practice" in query_lower or "recommendation" in query_lower:
            facts.append("Recommended pipeline coverage ratio: 3x")
            facts.append("Optimal inventory days: 30-45 days")
            facts.append("Target CLV/CAC ratio: 3:1 or higher")

        elif "economic" in query_lower or "macro" in query_lower:
            facts.append("Current inflation rate: 3.2%")
            facts.append("Interest rates: 5.25-5.50%")
            facts.append("Consumer confidence index: 102.3")

        else:
            facts.append(f"Search results for: {query}")
            facts.append("Multiple sources found — see raw output for details")

        raw_output = f"Search Results for '{query}':\n" + "\n".join(f"  - {f}" for f in facts)
        return ToolResult(
            tool_name=self.name, query=query, raw_output=raw_output,
            parsed_facts=facts, latency_ms=(time.time() - start) * 1000,
            success=True,
        )
