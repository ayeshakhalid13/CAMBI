"""
CAMBI Analysis Tool — statistical analysis on data.
"""

import time
import re
from typing import List
from app.tools.base import BaseTool
from app.context.schemas import ToolResult


class AnalysisTool(BaseTool):
    name = "analysis"
    description = "Perform statistical analysis: calculate percentages, averages, growth rates, trends, comparisons."

    def run(self, query: str, context: dict = None) -> ToolResult:
        start = time.time()
        try:
            result = self._analyze(query, context or {})
        except Exception as e:
            return ToolResult(
                tool_name=self.name, query=query, raw_output=f"Analysis error: {e}",
                parsed_facts=[], latency_ms=(time.time() - start) * 1000,
                success=False, error=str(e),
            )
        return result

    def _analyze(self, query: str, context: dict) -> ToolResult:
        query_lower = query.lower()
        previous_data = context.get("previous_tool_results", [])

        # Parse numbers from context data
        all_numbers = []
        for data in previous_data:
            if isinstance(data, str):
                nums = self._parse_numbers(data)
                all_numbers.extend([n.replace("$", "").replace(",", "").replace("%", "") for n in nums])

        facts = []

        if "percentage change" in query_lower or "% change" in query_lower or "growth rate" in query_lower:
            if len(all_numbers) >= 2:
                try:
                    old_val = float(all_numbers[0])
                    new_val = float(all_numbers[1])
                    if old_val != 0:
                        pct_change = ((new_val - old_val) / old_val) * 100
                        facts.append(f"Percentage change: {pct_change:.1f}%")
                        facts.append(f"From {old_val} to {new_val}")
                except ValueError:
                    facts.append("Could not parse numeric values for percentage calculation")

        elif "average" in query_lower or "mean" in query_lower:
            valid = [float(n) for n in all_numbers if n]
            if valid:
                avg = sum(valid) / len(valid)
                facts.append(f"Average: {avg:.2f}")
                facts.append(f"Based on {len(valid)} values")
                facts.append(f"Range: {min(valid):.2f} to {max(valid):.2f}")

        elif "total" in query_lower or "sum" in query_lower:
            valid = [float(n) for n in all_numbers if n]
            if valid:
                total = sum(valid)
                facts.append(f"Total: {total:.2f}")

        elif "compare" in query_lower or "vs" in query_lower:
            if len(all_numbers) >= 2:
                try:
                    val1 = float(all_numbers[0])
                    val2 = float(all_numbers[1])
                    diff = val2 - val1
                    facts.append(f"Value 1: {val1}")
                    facts.append(f"Value 2: {val2}")
                    facts.append(f"Difference: {diff:.2f}")
                    if val1 != 0:
                        facts.append(f"Relative change: {((diff) / val1 * 100):.1f}%")
                except ValueError:
                    facts.append("Could not compare values")

        elif "trend" in query_lower:
            valid = [float(n) for n in all_numbers if n]
            if len(valid) >= 2:
                increasing = all(valid[i] <= valid[i+1] for i in range(len(valid)-1))
                decreasing = all(valid[i] >= valid[i+1] for i in range(len(valid)-1))
                if increasing:
                    facts.append(f"Upward trend detected over {len(valid)} data points")
                elif decreasing:
                    facts.append(f"Downward trend detected over {len(valid)} data points")
                else:
                    facts.append(f"No clear trend over {len(valid)} data points")
                facts.append(f"Latest value: {valid[-1]}")

        else:
            # Generic analysis
            valid = [float(n) for n in all_numbers if n]
            if valid:
                facts.append(f"Analyzed {len(valid)} numeric values")
                facts.append(f"Values: {', '.join(f'{v:.2f}' for v in valid[:10])}")

        if not facts:
            facts.append("No analysis could be performed on the available data")

        raw_output = "Analysis Results:\n" + "\n".join(f"  - {f}" for f in facts)
        return ToolResult(
            tool_name=self.name, query=query, raw_output=raw_output,
            parsed_facts=facts, latency_ms=(time.time() - start) * 1000,
            success=True,
        )
