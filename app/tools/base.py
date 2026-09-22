"""
CAMBI Tools — Base tool interface.
"""

from abc import ABC, abstractmethod
from typing import List
from app.context.schemas import ToolResult


class BaseTool(ABC):
    name: str = "base"
    description: str = ""

    @abstractmethod
    def run(self, query: str, context: dict = None) -> ToolResult:
        pass

    def _parse_numbers(self, text: str) -> List[str]:
        import re
        return re.findall(r'\d+\.?\d*%?|\$[\d,]+\.?\d*[KMB]?|\d+[xX]', text)
