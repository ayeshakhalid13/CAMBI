"""
CAMBI Calculator Tool — mathematical computations.
"""

import time
from app.tools.base import BaseTool
from app.context.schemas import ToolResult


class CalculatorTool(BaseTool):
    name = "calculator"
    description = "Perform mathematical calculations: arithmetic, percentages, ratios, growth rates."

    def run(self, query: str, context: dict = None) -> ToolResult:
        start = time.time()
        try:
            result = self._calculate(query)
        except Exception as e:
            return ToolResult(
                tool_name=self.name, query=query, raw_output=f"Calculation error: {e}",
                parsed_facts=[], latency_ms=(time.time() - start) * 1000,
                success=False, error=str(e),
            )
        return result

    def _calculate(self, query: str) -> ToolResult:
        import re
        facts = []

        # Extract and evaluate math expressions
        expressions = re.findall(r'[\d\.\+\-\*\/\(\)\s]+', query)
        expressions = [e.strip() for e in expressions if e.strip() and len(e.strip()) > 2]

        for expr in expressions:
            try:
                result = eval(expr)
                facts.append(f"{expr.strip()} = {result}")
            except Exception:
                pass

        # Check for specific calculations
        query_lower = query.lower()

        if "percentage" in query_lower or "%" in query_lower:
            nums = self._parse_numbers(query)
            if len(nums) >= 2:
                try:
                    part = float(nums[0].replace("%", ""))
                    whole = float(nums[1].replace("%", ""))
                    if whole != 0:
                        pct = (part / whole) * 100
                        facts.append(f"{part} is {pct:.1f}% of {whole}")
                except ValueError:
                    pass

        if "ratio" in query_lower:
            nums = self._parse_numbers(query)
            if len(nums) >= 2:
                try:
                    a, b = float(nums[0]), float(nums[1])
                    if b != 0:
                        ratio = a / b
                        facts.append(f"Ratio: {ratio:.2f}:1")
                except ValueError:
                    pass

        if "compound" in query_lower or "cagr" in query_lower:
            nums = self._parse_numbers(query)
            if len(nums) >= 3:
                try:
                    start_val = float(nums[0])
                    end_val = float(nums[1])
                    years = float(nums[2])
                    if start_val > 0 and years > 0:
                        cagr = (end_val / start_val) ** (1 / years) - 1
                        facts.append(f"CAGR: {cagr * 100:.1f}% over {years} years")
                except ValueError:
                    pass

        if not facts:
            facts.append("No calculation could be performed on the given input")

        raw_output = "Calculation Results:\n" + "\n".join(f"  - {f}" for f in facts)
        return ToolResult(
            tool_name=self.name, query=query, raw_output=raw_output,
            parsed_facts=facts, latency_ms=0, success=True,
        )
