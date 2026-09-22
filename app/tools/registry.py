"""
CAMBI Tool Registry — central tool access.
"""

from typing import Dict, List, Optional
from app.tools.base import BaseTool
from app.tools.database import DatabaseTool
from app.tools.analysis import AnalysisTool
from app.tools.calculator import CalculatorTool
from app.tools.search import SearchTool
from app.tools.files import FilesTool
from app.context.schemas import ToolResult


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._register_default_tools()

    def _register_default_tools(self):
        tools = [
            DatabaseTool(),
            AnalysisTool(),
            CalculatorTool(),
            SearchTool(),
            FilesTool(),
        ]
        for tool in tools:
            self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def run(self, tool_name: str, query: str, context: dict = None) -> ToolResult:
        tool = self.get(tool_name)
        if not tool:
            return ToolResult(
                tool_name=tool_name, query=query,
                raw_output=f"Tool '{tool_name}' not found",
                parsed_facts=[f"Unknown tool: {tool_name}"],
                success=False, error=f"Tool not found: {tool_name}",
            )
        return tool.run(query, context)

    def list_tools(self) -> List[str]:
        return list(self._tools.keys())

    def describe_tools(self) -> str:
        lines = ["Available tools:"]
        for name, tool in self._tools.items():
            lines.append(f"  {name}: {tool.description}")
        return "\n".join(lines)
