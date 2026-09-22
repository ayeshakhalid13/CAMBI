"""
CAMBI Files Tool — read/write files.
"""

import time
from pathlib import Path
from app.tools.base import BaseTool
from app.context.schemas import ToolResult


class FilesTool(BaseTool):
    name = "files"
    description = "Read from or write to files. Useful for loading datasets, saving reports, or reading configuration."

    def run(self, query: str, context: dict = None) -> ToolResult:
        start = time.time()
        try:
            result = self._handle_file(query, context or {})
        except Exception as e:
            return ToolResult(
                tool_name=self.name, query=query, raw_output=f"File error: {e}",
                parsed_facts=[], latency_ms=(time.time() - start) * 1000,
                success=False, error=str(e),
            )
        return result

    def _handle_file(self, query: str, context: dict) -> ToolResult:
        query_lower = query.lower()
        facts = []

        if query_lower.startswith("read "):
            filepath = query[5:].strip()
            path = Path(filepath)
            if path.exists():
                content = path.read_text()
                lines = content.split("\n")
                facts.append(f"File '{filepath}' has {len(lines)} lines")
                facts.append(f"File size: {path.stat().st_size} bytes")
                # Return first 20 lines as summary
                preview = "\n".join(lines[:20])
                raw = f"File preview ({filepath}):\n{preview}"
                if len(lines) > 20:
                    raw += f"\n... ({len(lines) - 20} more lines)"
            else:
                facts.append(f"File '{filepath}' not found")
                raw = f"File not found: {filepath}"

        elif query_lower.startswith("write "):
            parts = query[6:].split(":", 1)
            if len(parts) == 2:
                filepath = parts[0].strip()
                content = parts[1].strip()
                Path(filepath).parent.mkdir(parents=True, exist_ok=True)
                Path(filepath).write_text(content)
                facts.append(f"Written {len(content)} characters to '{filepath}'")
                raw = f"Successfully wrote to {filepath}"
            else:
                facts.append("Write format: write <filepath>:<content>")
                raw = "Invalid write format"

        elif query_lower.startswith("list "):
            dirpath = query[5:].strip() or "."
            path = Path(dirpath)
            if path.exists() and path.is_dir():
                items = list(path.iterdir())
                facts.append(f"Directory '{dirpath}' contains {len(items)} items")
                for item in items[:15]:
                    facts.append(f"  {'[DIR]' if item.is_dir() else '[FILE]'} {item.name}")
                raw = "\n".join(facts)
            else:
                facts.append(f"Directory '{dirpath}' not found")
                raw = f"Directory not found: {dirpath}"
        else:
            facts.append("File operations: read <path>, write <path>:<content>, list <path>")
            raw = "Specify an operation: read, write, or list"

        return ToolResult(
            tool_name=self.name, query=query, raw_output=raw,
            parsed_facts=facts, latency_ms=(time.time() - start) * 1000,
            success=True,
        )
