"""
CAMBI Database Tool — query business data from SQLite.
"""

import time
import sqlite3
from typing import List
from app.tools.base import BaseTool
from app.context.schemas import ToolResult
from app.domain.sample_data import get_sample_db_path


class DatabaseTool(BaseTool):
    name = "database"
    description = "Query business data from the database using SQL. Returns rows matching the query."

    def run(self, query: str, context: dict = None) -> ToolResult:
        start = time.time()
        try:
            db_path = get_sample_db_path()
            if not db_path.exists():
                return ToolResult(
                    tool_name=self.name, query=query,
                    raw_output="Database not found. Run init_sample_db() first.",
                    success=False, error="Database not found",
                )
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            try:
                cursor = conn.execute(query)
                rows = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                raw_lines = [", ".join(columns)] if columns else []
                for row in rows:
                    raw_lines.append(", ".join(str(v) for v in row))
                raw_output = "\n".join(raw_lines) if raw_lines else "No results found."
                parsed = []
                if rows:
                    parsed.append(f"{len(rows)} rows returned")
                    for row in rows:
                        # Build a descriptive string for each row
                        row_dict = dict(row)
                        parts = [f"{k}={v}" for k, v in row_dict.items() if v is not None]
                        parsed.append(", ".join(parts))
                else:
                    parsed = ["No results"]
            finally:
                conn.close()
        except Exception as e:
            raw_output = f"SQL Error: {e}"
            parsed = [f"Query failed: {e}"]
            return ToolResult(
                tool_name=self.name, query=query, raw_output=raw_output,
                parsed_facts=parsed, latency_ms=(time.time() - start) * 1000,
                success=False, error=str(e),
            )
        return ToolResult(
            tool_name=self.name, query=query, raw_output=raw_output,
            parsed_facts=parsed, latency_ms=(time.time() - start) * 1000,
            success=True,
        )
